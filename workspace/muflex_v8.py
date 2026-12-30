#!/usr/bin/env python3
"""MUFLEX (Round 8): Multimodal LLM + User Testing on Geo-Flex-GNN

核心部件：
1. VLMInterface    : 场景图像 + 自然语言指令 -> 意图语义先验 + 解释
2. GeometricPolicy : 继承 Geo-Flex-GNN 的几何先验
3. TrustCalibrator : 按 VLM 熵分箱校准信任度 rho，并用用户纠正学习混淆矩阵
4. ActiveTester    : 以分歧度 + 熵 + 分箱覆盖度主动挑选用户测试样本
5. SafetyShield    : 低置信 / 高熵 / 模态冲突时退回保守几何规划
"""

import numpy as np

SEED = 20261230
K = 5
TASKS = [
    {"name": "抓取红杯放入左槽", "intent": 0, "ambiguity": 0.15},
    {"name": "绕过窄缝递送工具", "intent": 1, "ambiguity": 0.55},
    {"name": "双臂协同搬运箱子", "intent": 2, "ambiguity": 0.35},
    {"name": "软体手包覆易碎品", "intent": 3, "ambiguity": 0.65},
    {"name": "借力障碍物推开挡板", "intent": 4, "ambiguity": 0.80},
]
BIN_EDGES = [0.60, 1.10]  # VLM 熵分箱边界


def softmax(z):
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


def entropy(b):
    return float(-np.sum(b * np.log(b + 1e-12)))


def entropy_bin(b):
    e = entropy(b)
    if e < BIN_EDGES[0]:
        return 0
    if e < BIN_EDGES[1]:
        return 1
    return 2


class VLMInterface:
    def __init__(self, strength: float = 2.0, explain_base: float = 0.92, bias: bool = True):
        self.strength = strength
        self.explain_base = explain_base
        self.bias = bias

    def infer(self, task, rng):
        phi = task["intent"]
        amb = task["ambiguity"]
        logits = rng.normal(0, 1, K)
        logits[phi] += self.strength * (1.0 - 0.55 * amb)
        if self.bias and amb > 0.5:
            logits[(phi + 1) % K] += 1.1 * amb
        b = softmax(logits[None, :])[0]
        faithful = float(rng.random() < self.explain_base - 0.30 * amb)
        return b, faithful


class GeometricPolicy:
    def __init__(self, strength: float = 1.8):
        self.strength = strength

    def infer(self, task, rng):
        phi = task["intent"]
        amb = task["ambiguity"]
        logits = rng.normal(0, 1, K)
        logits[phi] += self.strength * (0.85 - 0.25 * amb)
        return softmax(logits[None, :])[0]


class UserModel:
    def __init__(self, noise: float = 0.05):
        self.noise = noise

    def label(self, task, rng):
        phi = task["intent"]
        if rng.random() < self.noise:
            return int((phi + 1) % K)
        return phi


class TrustCalibrator:
    """全局 rho 或熵分箱 rho；每箱用 Beta-Bernoulli 估计 VLM 可靠度。"""

    def __init__(self, binned: bool = False, use_confusion: bool = False,
                 rho_prior: float = 0.5):
        self.binned = binned
        self.use_confusion = use_confusion
        self.a = np.full(3, 2.0 * rho_prior)
        self.b = np.full(3, 2.0 * (1.0 - rho_prior))
        g = 2.0 * rho_prior
        self.ga = g
        self.gb = 2.0 - g
        self.confusion = np.ones((K, K)) * 0.1
        self.n_labels = 0
        self.bin_counts = np.zeros(3, dtype=int)

    def rho(self, b_vlm=None):
        if self.binned and b_vlm is not None:
            k = entropy_bin(b_vlm)
            return float(self.a[k] / (self.a[k] + self.b[k]))
        return float(self.ga / (self.ga + self.gb))

    def update(self, pred_vlm, label, b_vlm):
        ok = int(pred_vlm == label)
        k = entropy_bin(b_vlm)
        self.a[k] += ok
        self.b[k] += 1 - ok
        self.ga += ok
        self.gb += 1 - ok
        self.confusion[pred_vlm, label] += 1.0
        self.bin_counts[k] += 1
        self.n_labels += 1

    def _correct_vlm(self, b_vlm):
        if not self.use_confusion:
            return b_vlm
        rows = self.confusion.sum(axis=1, keepdims=True)
        M = self.confusion / rows
        # 只在某行样本足够时启用纠正，避免小样本噪声扩散
        sure = (rows[:, 0] >= 4).astype(float)[:, None]
        M = sure * M + (1 - sure) * np.eye(K)
        return b_vlm @ M

    def fuse(self, b_geo, b_vlm):
        q = self._correct_vlm(b_vlm)
        r = self.rho(b_vlm)
        logp = (1 - r) * np.log(b_geo + 1e-12) + r * np.log(q + 1e-12)
        return softmax(logp[None, :])[0]


class SafetyShield:
    def __init__(self, entropy_th: float = 1.30, conf_th: float = 0.42,
                 conflict_th: float = 0.45):
        self.entropy_th = entropy_th
        self.conf_th = conf_th
        self.conflict_th = conflict_th

    def intervene(self, belief, ambiguity, b_geo, b_vlm):
        conflict = 0.5 * float(np.sum(np.abs(b_geo - b_vlm)))
        return (entropy(belief) > self.entropy_th
                or belief.max() < self.conf_th
                or ambiguity > 0.78
                or conflict > self.conflict_th)


class ActiveTester:
    def acquisition(self, b_geo, b_vlm, belief, calib):
        disagree = 0.5 * float(np.sum(np.abs(b_geo - b_vlm)))
        k = entropy_bin(b_vlm)
        coverage_bonus = 1.0 / np.sqrt(calib.bin_counts[k] + 1.0)
        return entropy(belief) + 1.5 * disagree + 0.35 * coverage_bonus

    def select(self, candidates, budget, calib):
        scored = sorted(candidates, key=lambda x: -self.acquisition(*x[:3], calib))
        return scored[:budget]


def run_condition(mode, rng, tasks, geo, vlm, user, n_episodes=300):
    binned = mode == "B4_active_binned"
    use_conf = False
    calib = TrustCalibrator(binned=binned, use_confusion=use_conf)
    shield = SafetyShield()
    active = ActiveTester()

    pool = []
    for _ in range(n_episodes):
        task = tasks[rng.integers(len(tasks))]
        b_geo = geo.infer(task, rng)
        b_vlm, faithful = vlm.infer(task, rng)
        pool.append((b_geo, b_vlm, task, faithful))

    accs, nlls, unsafe, corr, faith, shields, new_corr = [], [], [], [], [], [], []

    if mode == "B1_geo":
        for b_geo, b_vlm, task, f in pool:
            b = b_geo
            wrong = int(np.argmax(b) != task["intent"])
            sh = int(shield.intervene(b, task["ambiguity"], b_geo, b_geo))
            accs.append(int(not wrong)); nlls.append(-np.log(b[task["intent"]] + 1e-12))
            unsafe.append(int(wrong and not sh)); shields.append(sh)
            corr.append(wrong); faith.append(0.0); new_corr.append(0)
        rho_used = 0.0
    elif mode == "B2_vlm_fixed":
        rho = 0.5
        for b_geo, b_vlm, task, f in pool:
            b = softmax((((1 - rho) * np.log(b_geo + 1e-12) + rho * np.log(b_vlm + 1e-12)))[None, :])[0]
            wrong = int(np.argmax(b) != task["intent"])
            sh = int(shield.intervene(b, task["ambiguity"], b_geo, b_vlm))
            accs.append(int(not wrong)); nlls.append(-np.log(b[task["intent"]] + 1e-12))
            unsafe.append(int(wrong and not sh)); shields.append(sh)
            corr.append(wrong); faith.append(f); new_corr.append(0)
        rho_used = rho
    else:
        budget = 60
        cand = [(p[0], p[1], calib.fuse(p[0], p[1]), i) for i, p in enumerate(pool)]
        if mode == "B3_random_global":
            idxs = set(rng.choice(len(pool), size=budget, replace=False).tolist())
        else:
            idxs = set(i for *_, i in active.select(cand, budget, calib))

        # 用户测试阶段：对抽中的 episoe 获得真实意图标签，并校准 VLM 信任度
        labels = {}
        for i in idxs:
            b_geo, b_vlm, task, f = pool[i]
            label = user.label(task, rng)
            labels[i] = label
            calib.update(int(np.argmax(b_vlm)), label, b_vlm)

        # 执行阶段：被用户测试过的 episode 用人类纠正覆盖；其余用融合信念
        for idx, (b_geo, b_vlm, task, f) in enumerate(pool):
            if idx in labels:
                b = np.zeros(K); b[labels[idx]] = 0.99; b += 0.01 / K
                b = b / b.sum()
            else:
                b = calib.fuse(b_geo, b_vlm)
            wrong = int(np.argmax(b) != task["intent"])
            sh = int(shield.intervene(b, task["ambiguity"], b_geo, b_vlm))
            accs.append(int(not wrong)); nlls.append(-np.log(b[task["intent"]] + 1e-12))
            unsafe.append(int(wrong and not sh)); shields.append(sh)
            corr.append(wrong); faith.append(f); new_corr.append(0)
        rho_used = calib.rho()

    acc = float(np.mean(accs)); faith_m = float(np.mean(faith))
    corr_m = float(np.mean(corr)); shield_m = float(np.mean(shields))
    sus = 100.0 * (0.50 * acc + 0.22 * faith_m + 0.13 * (1 - shield_m)
                   + 0.15 * np.exp(-2 * corr_m))
    return {
        "mode": mode, "acc": acc, "nll": float(np.mean(nlls)),
        "unsafe": float(np.mean(unsafe)), "shield": shield_m,
        "corr_per_100": 100.0 * corr_m, "faith": faith_m,
        "sus": float(sus), "rho": rho_used, "n_user": calib.n_labels,
        "rho_bins": (calib.a / (calib.a + calib.b)).tolist(),
        "queries": (60 if mode.startswith(("B3", "B4")) else 0),
    }


def main():
    rng = np.random.default_rng(SEED)
    geo = GeometricPolicy()
    vlm = VLMInterface()
    user = UserModel()

    print("=" * 76)
    print("MUFLEX (Round 8) - Multimodal LLM + User Testing on Geo-Flex-GNN")
    print("=" * 76)

    modes = ["B1_geo", "B2_vlm_fixed", "B3_random_global", "B4_active_binned"]
    results = []
    for i, mode in enumerate(modes):
        rng_local = np.random.default_rng(SEED + 7 * (i + 1))
        results.append(run_condition(mode, rng_local, TASKS, geo, vlm, user))

    header = (f"{'Condition':<20}{'Acc':>7}{'NLL':>7}{'Unsafe':>8}{'Shield':>8}"
              f"{'Corr/100':>10}{'Faith':>7}{'SUS':>7}{'Query':>7}")
    print(header)
    print("-" * len(header))
    for r in results:
        print(f"{r['mode']:<20}{r['acc']:>7.3f}{r['nll']:>7.3f}{r['unsafe']:>8.3f}"
              f"{r['shield']:>8.3f}{r['corr_per_100']:>10.1f}{r['faith']:>7.3f}"
              f"{r['sus']:>7.1f}{r['queries']:>7d}")
    b4 = results[-1]
    print("\n[B4 熵分箱信任度 rho_bin] " + "  ".join(
        f"bin{k}={v:.3f}" for k, v in enumerate(b4["rho_bins"])))

    print("\n[VLM 可靠性与熵分箱诊断]")
    rng_d = np.random.default_rng(SEED + 11)
    bin_ok = {0: [], 1: [], 2: []}
    bin_conf = {0: [], 1: [], 2: []}
    for _ in range(1000):
        t = TASKS[rng_d.integers(len(TASKS))]
        b, f = vlm.infer(t, rng_d)
        k = entropy_bin(b)
        bin_ok[k].append(int(np.argmax(b) == t["intent"]))
        bin_conf[k].append(float(b.max()))
    for k in range(3):
        if bin_ok[k]:
            print(f"  bin{k}: n={len(bin_ok[k]):4d}  VLM_acc={np.mean(bin_ok[k]):.3f}  "
                  f"mean_maxp={np.mean(bin_conf[k]):.3f}")
        else:
            print(f"  bin{k}: n=0")

    print("\n[软硬门控 sigma 消融：shield 阈值与 VLM 先验强度随 sigma 变化]")
    for sigma in [0.0, 0.15, 0.30]:
        rng_s = np.random.default_rng(SEED + 21)
        cal = TrustCalibrator(binned=True, use_confusion=True, rho_prior=0.35 + 0.5 * sigma)
        sh = SafetyShield(entropy_th=1.42 - 0.35 * sigma)
        ok, sh_rate, unsafe = [], [], []
        for _ in range(500):
            t = TASKS[rng_s.integers(len(TASKS))]
            bg = geo.infer(t, rng_s)
            bv, _ = vlm.infer(t, rng_s)
            b = cal.fuse(bg, bv)
            wrong = int(np.argmax(b) != t["intent"])
            sflag = int(sh.intervene(b, t["ambiguity"], bg, bv))
            ok.append(int(not wrong)); sh_rate.append(sflag)
            unsafe.append(int(wrong and not sflag))
        print(f"  sigma={sigma:.2f}  Acc={np.mean(ok):.3f}  Shield={np.mean(sh_rate):.3f}  "
              f"UnsafeExec={np.mean(unsafe):.3f}")


if __name__ == "__main__":
    main()
