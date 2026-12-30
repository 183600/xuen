#!/usr/bin/env python3
"""TwinAct-v8: 数字孪生闭环的动作空间流形控制
第 8 轮灵感循环产物 - 承接第 7 轮 Geo-Flex-GNN

核心创新：
1. 同步数字孪生（SDT）：在线观测残差驱动孪生体同步，量化模型差异 δ_t
2. 形态条件动作空间流形（MCAM）：刚体/软体动作空间随几何与 σ 连续变形
3. 孪生认证动作子集（TCAS）：用 Lipschitz 鲁棒管 ρ_t = L_f·δ_t 收紧动作空间
4. 孪生验证的创新扩展（TIE）：R7 创新边先在孪生中滚动评估，再决定是否进入真实技能库
"""

import math
import numpy as np

DT = 0.25
SEED = 20261230
L_F = 0.9
NOISE_STD = 0.04
REAL_GAIN = 1.6
WIND = np.array([0.0, 0.004])


class Scene:
    """二维场景：矩形障碍 + 厂字通道。"""

    def __init__(self, width=10.0, height=10.0, obstacles=None):
        self.width = width
        self.height = height
        if obstacles is None:
            obstacles = [
                (5.0, 0.0, 5.6, 4.65),
                (5.0, 5.35, 5.6, 10.0),
            ]
        self.obstacles = obstacles

    def clearance(self, p):
        """点到最近障碍/边界的距离；障碍内部返回 0。"""
        x, y = float(p[0]), float(p[1])
        if x < 0 or x > self.width or y < 0 or y > self.height:
            return 0.0
        best = min(x, self.width - x, y, self.height - y)
        for x0, y0, x1, y1 in self.obstacles:
            dx = max(x0 - x, 0.0, x - x1)
            dy = max(y0 - y, 0.0, y - y1)
            if dx == 0.0 and dy == 0.0:
                return 0.0
            best = min(best, math.hypot(dx, dy))
        return best


class DigitalTwin:
    """同步数字孪生：状态估计 + 残差观测器 + 差异半径 δ_t。"""

    def __init__(self, scene, dt=DT, model_gain=0.9,
                 observer_gain=0.7, process_noise=0.02, init_delta=0.04):
        self.scene = scene
        self.dt = dt
        self.model_gain = model_gain
        self.observer_gain = observer_gain
        self.process_noise = process_noise
        self.init_delta = init_delta
        self.x = np.zeros(2)
        self.delta = init_delta
        self.resid_ema = init_delta
        self.cov = 0.01

    def reset(self, x0):
        self.x = np.asarray(x0, dtype=float).copy()
        self.delta = self.init_delta
        self.resid_ema = self.init_delta
        self.cov = 0.01

    def predict(self, u):
        return self.x + self.dt * self.model_gain * np.asarray(u, dtype=float)

    def step(self, u, y):
        pred = self.predict(u)
        resid = np.asarray(y, dtype=float) - pred
        self.x = pred + self.observer_gain * resid
        self.cov = ((1.0 - self.observer_gain) ** 2
                    * (self.cov + self.process_noise ** 2)
                    + self.process_noise ** 2)
        self.resid_ema = 0.8 * self.resid_ema + 0.2 * float(np.linalg.norm(resid))
        self.delta = self.resid_ema + 2.0 * math.sqrt(self.cov)
        return self.x.copy(), self.delta

    def rollout_positions(self, x0, u, horizon):
        pts = [np.asarray(x0, dtype=float).copy()]
        x = np.asarray(x0, dtype=float).copy()
        for _ in range(horizon):
            x = x + self.dt * self.model_gain * np.asarray(u, dtype=float)
            pts.append(x.copy())
        return pts

    def rollout_clearance(self, x0, u, horizon):
        min_c = self.scene.clearance(x0)
        for p in self.rollout_positions(x0, u, horizon):
            min_c = min(min_c, self.scene.clearance(p))
        return min_c


class ActionManifold:
    """形态条件动作空间流形 A_σ(G)。"""

    def __init__(self, sigma=0.3, base_margin=0.10, max_speed=1.0):
        self.sigma = float(sigma)
        self.base_margin = base_margin
        self.max_speed = max_speed

    def margin(self):
        """软体形态的碰撞余量随 σ 收缩（可变形通过窄道）。"""
        return self.base_margin * (1.0 - 0.45 * self.sigma)

    def transform(self, a, clearance):
        """把无量纲基动作 a 映射为刚/软混合速度 u。"""
        a = np.asarray(a, dtype=float)
        n = float(np.linalg.norm(a))
        if n > 1.0:
            a = a / n
        u_rigid = self.max_speed * a
        narrow = math.exp(-clearance / 0.7)
        jac = np.diag([1.0 + 0.25 * self.sigma * narrow,
                       1.0 - 0.10 * self.sigma * narrow])
        u_soft = self.max_speed * (jac @ a)
        return (1.0 - self.sigma) * u_rigid + self.sigma * u_soft


class ActionSpaceCertifier:
    """孪生认证动作子集：滚动预测 + 差异鲁棒管。"""

    def __init__(self, scene, twin, horizon=10, L_f=L_F, use_tube=True):
        self.scene = scene
        self.twin = twin
        self.horizon = horizon
        self.L_f = L_f
        self.use_tube = use_tube

    def robust_radius(self, delta):
        return self.L_f * delta if self.use_tube else 0.0

    def certified_margin(self, manifold, delta):
        return manifold.margin() + self.robust_radius(delta)

    def is_safe(self, x0, u, manifold, delta):
        clearance = self.twin.rollout_clearance(x0, u, self.horizon)
        return clearance >= self.certified_margin(manifold, delta)


class StaticCertifier:
    """R7 静态基线：仅检查单步名义位置，无孪生滚动与差异管。"""

    def __init__(self, scene, dt=DT, margin=0.03):
        self.scene = scene
        self.dt = dt
        self.margin = margin

    def is_safe(self, x0, u, manifold=None, delta=0.0):
        x1 = np.asarray(x0, dtype=float) + self.dt * np.asarray(u, dtype=float)
        return self.scene.clearance(x1) >= self.margin


class TwinActController:
    """TwinAct 控制器：动作流形候选 + 认证过滤 + 贪婪进度选择。"""

    def __init__(self, scene, sigma=0.3, use_twin=True, use_tube=True,
                 horizon=10, static_margin=0.03):
        self.scene = scene
        self.manifold = ActionManifold(sigma=sigma)
        self.twin = DigitalTwin(scene)
        self.use_twin = use_twin
        if use_twin:
            self.certifier = ActionSpaceCertifier(
                scene, self.twin, horizon=horizon, use_tube=use_tube)
        else:
            self.certifier = StaticCertifier(scene, margin=static_margin)
        self.sigma = sigma
        self.last_safe_count = 0

    def reset(self, x0):
        self.twin.reset(x0)

    def observe(self, y_real, u_last=None):
        if u_last is not None and self.use_twin:
            self.twin.step(u_last, y_real)
        else:
            self.twin.x = np.asarray(y_real, dtype=float).copy()

    def act(self, x_real, target):
        x_est = self.twin.x if self.use_twin else np.asarray(x_real, dtype=float)
        d = np.asarray(target, dtype=float) - x_est
        dist = float(np.linalg.norm(d))
        if dist < 1e-6:
            return np.zeros(2), 0
        base = d / dist
        delta = self.twin.delta if self.use_twin else 0.0
        clearance = self.scene.clearance(x_est)

        angles = [0.0, 0.12, -0.12, 0.25, -0.25, 0.40, -0.40, 0.60, -0.60]
        scales = [0.45, 0.70, 0.90, 1.0]
        best_u = None
        best_score = -1e9
        safe_count = 0
        for ang in angles:
            c, s = math.cos(ang), math.sin(ang)
            rot = np.array([[c, -s], [s, c]])
            for sc in scales:
                a = rot @ base * sc
                u = self.manifold.transform(a, clearance)
                if not self.certifier.is_safe(x_est, u, self.manifold, delta):
                    continue
                safe_count += 1
                progress = float(np.dot(u, base))
                score = progress - 0.05 * abs(ang)
                if score > best_score:
                    best_score = score
                    best_u = u
        self.last_safe_count = safe_count
        if best_u is None:
            return np.zeros(2), safe_count
        return best_u, safe_count


def run_episode(controller, scene, start, goal, seed, max_steps=150):
    rng = np.random.default_rng(seed)
    x = np.asarray(start, dtype=float).copy()
    controller.reset(x)
    path_len = 0.0
    n_safe = 0
    deltas = []
    u_last = None
    for t in range(max_steps):
        if float(np.linalg.norm(x - np.asarray(goal))) < 0.35:
            return dict(success=True, collision=False, steps=t,
                        path_len=path_len, safe_actions=n_safe,
                        mean_delta=float(np.mean(deltas)) if deltas else 0.0,
                        final_delta=controller.twin.delta if controller.use_twin else 0.0)
        u, n_safe_act = controller.act(x, goal)
        n_safe += n_safe_act
        noise = rng.normal(0.0, NOISE_STD, size=2)
        x_new = x + DT * REAL_GAIN * u + noise + DT * WIND
        controller.observe(x_new, u_last=u)
        deltas.append(controller.twin.delta if controller.use_twin else 0.0)
        if scene.clearance(x_new) <= 0.0:
            return dict(success=False, collision=True, steps=t + 1,
                        path_len=path_len, safe_actions=n_safe,
                        mean_delta=float(np.mean(deltas)),
                        final_delta=controller.twin.delta if controller.use_twin else 0.0)
        path_len += float(np.linalg.norm(x_new - x))
        x = x_new
    return dict(success=False, collision=False, steps=max_steps,
                path_len=path_len, safe_actions=n_safe,
                mean_delta=float(np.mean(deltas)) if deltas else 0.0,
                final_delta=controller.twin.delta if controller.use_twin else 0.0)


def evaluate_controller(name, make_controller, scene, start, goal, n_episodes=120):
    rng = np.random.default_rng(SEED + 7)
    rows = []
    for ep in range(n_episodes):
        ctrl = make_controller()
        x0 = np.asarray(start, dtype=float) + np.array([0.0, rng.uniform(-0.08, 0.08)])
        res = run_episode(ctrl, scene, x0, goal, seed=SEED + 1000 + ep)
        rows.append(res)
    succ = sum(r['success'] for r in rows) / n_episodes
    coll = sum(r['collision'] for r in rows) / n_episodes
    mean_delta = float(np.mean([r['mean_delta'] for r in rows]))
    final_delta = float(np.mean([r['final_delta'] for r in rows]))
    steps = float(np.mean([r['steps'] for r in rows]))
    print(f"  {name:<36} 成功率={succ:.3f} 碰撞率={coll:.3f} "
          f"平均步数={steps:.1f} δ_mean={mean_delta:.4f} δ_final={final_delta:.4f}")
    return dict(name=name, success=succ, collision=coll, steps=steps,
                mean_delta=mean_delta, final_delta=final_delta)


def innovation_experiment(scene, x0, horizon=14, n_candidates=400,
                          seed=SEED + 99):
    """在窄道入口生成候选动作：比较无差异管 vs 有差异管认证精度。"""
    rng = np.random.default_rng(seed)
    twin = DigitalTwin(scene)
    twin.reset(x0)
    twin.delta = 0.20
    twin.resid_ema = 0.20
    manifold = ActionManifold(sigma=0.3)

    candidates = []
    for idx in range(n_candidates):
        ang = rng.uniform(-0.55, 0.55)
        sc = rng.uniform(0.5, 1.0)
        a = np.array([math.cos(ang), math.sin(ang)]) * sc
        u = manifold.transform(a, scene.clearance(x0))
        candidates.append(u)

    # 同一候选使用固定真实噪声种子，保证两种认证器比较的是同一真实后果
    real_outcomes = []
    for idx, u in enumerate(candidates):
        crng = np.random.default_rng(seed + 5000 + idx)
        x = np.asarray(x0, dtype=float).copy()
        min_clear = scene.clearance(x)
        for _step in range(horizon):
            x = x + DT * REAL_GAIN * u + crng.normal(0.0, NOISE_STD, size=2) + DT * WIND
            min_clear = min(min_clear, scene.clearance(x))
            if min_clear <= 0.0:
                break
        real_outcomes.append((min_clear > 0.0 and x[0] > 5.8))

    results = {}
    for label, use_tube in [('B2 孪生无管', False), ('B3 TwinAct 有管', True)]:
        cert = ActionSpaceCertifier(scene, twin, horizon=horizon,
                                    L_f=L_F, use_tube=use_tube)
        margin = cert.certified_margin(manifold, twin.delta)
        accepted = 0
        real_safe = 0
        for idx, u in enumerate(candidates):
            if cert.is_safe(x0, u, manifold, twin.delta):
                accepted += 1
                if real_outcomes[idx]:
                    real_safe += 1
        precision = real_safe / accepted if accepted else 0.0
        coverage = accepted / n_candidates
        results[label] = dict(accepted=accepted, precision=precision,
                              coverage=coverage, margin=margin)
        print(f"  {label:<22} 接受={accepted:3d}/{n_candidates} "
              f"有效率={precision:.3f} 覆盖率={coverage:.3f} "
              f"认证余量={margin:.3f}")
    return results


def run_simulation():
    print("=" * 68)
    print("TwinAct-v8 Simulation (Round 8): Digital Twin + Action Space Manifold")
    print("=" * 68)
    scene = Scene()
    start = np.array([1.0, 5.0])
    goal = np.array([9.0, 5.6])

    print("\n[1] 主实验：120 个随机种子 × 4 种控制方案")
    baselines = [
        ("B1 Geo-Flex-GNN 静态动作空间",
         lambda: TwinActController(scene, sigma=0.0, use_twin=False,
                                   use_tube=False, static_margin=0.03)),
        ("B2 TwinAct 无差异管 (σ=0.3)",
         lambda: TwinActController(scene, sigma=0.3, use_twin=True,
                                   use_tube=False)),
        ("B3 TwinAct 完整 (σ=0.3)",
         lambda: TwinActController(scene, sigma=0.3, use_twin=True,
                                   use_tube=True)),
        ("B4 TwinAct 完整 (σ=0.0 刚体)",
         lambda: TwinActController(scene, sigma=0.0, use_twin=True,
                                   use_tube=True)),
    ]
    summary = []
    for name, maker in baselines:
        summary.append(evaluate_controller(name, maker, scene, start, goal))

    print("\n[2] 孪生观测器误差与差异半径上界（真实增益失配 1.6 vs 0.9）")
    twin = DigitalTwin(scene)
    twin.reset(start)
    x_real = start + np.array([0.0, 0.15])
    rng = np.random.default_rng(SEED + 5)
    errs = [float(np.linalg.norm(twin.x - x_real))]
    deltas = [twin.delta]
    for t in range(20):
        u = np.array([1.0, 0.0])
        x_real = x_real + DT * REAL_GAIN * u + rng.normal(0.0, NOISE_STD, size=2) + DT * WIND
        twin.step(u, x_real)
        errs.append(float(np.linalg.norm(twin.x - x_real)))
        deltas.append(twin.delta)
    print(f"  估计误差 e_0={errs[0]:.4f} → e_5={errs[5]:.4f} → e_10={errs[10]:.4f} "
          f"→ e_20={errs[20]:.4f}")
    print(f"  差异半径 δ_0={deltas[0]:.4f} → δ_5={deltas[5]:.4f} → δ_10={deltas[10]:.4f} "
          f"→ δ_20={deltas[20]:.4f}")

    print("\n[3] 窄道创新动作扩展：孪生认证精度")
    innov = innovation_experiment(scene, np.array([4.2, 5.0]))

    best = max(summary, key=lambda r: r['success'])
    print("\n" + "=" * 68)
    print(f"结论：最优方案 = {best['name']}，成功率 {best['success']:.3f}，"
          f"碰撞率 {best['collision']:.3f}")
    print("=" * 68)


if __name__ == "__main__":
    run_simulation()
