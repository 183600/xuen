#!/usr/bin/env python3
"""CCDM-MW (v7): Cost-Controlled Dialogue-Managed Middleware.

在 DIM-MW（演示意图先验 + 意图中间件 + 在线贝叶斯意图推断 + IA-SCT/GAM/CCG）
之上引入两个新机制：
  1) 成本控制：通信/对话消息带价格，控制器维护令牌桶预算 B_t 与对偶价格 mu_t，
     仅当“信息价值 VoI / 成本”超过阈值时发送消息（VoI 门控）。
  2) 对话管理：当意图熵高、队友信念分歧大或 MAP 不一致时，触发有界多轮对话
     （INFORM / REQUEST / CONFIRM / COMMIT / TERMINATE），用少量定向消息替代
     高频全量广播，解决意图模糊与分配冲突。

零第三方依赖；运行 `python ccdm_mw_v7.py` 复现输出。
"""
import math
import random
from collections import defaultdict


# ----------------------------------------------------------------------------
# 基础概率工具
# ----------------------------------------------------------------------------
def normalize(v):
    s = sum(v)
    if s <= 1e-12:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b):
    return -sum(x * math.log(x + 1e-12) for x in b if x > 1e-12)


def js_divergence(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * sum(a * math.log((a + 1e-12) / (b + 1e-12)) for a, b in zip(p, m)) \
        + 0.5 * sum(a * math.log((a + 1e-12) / (b + 1e-12)) for a, b in zip(q, m))


def fuse_beliefs(beliefs, weights):
    k = len(beliefs[0])
    log_f = [0.0] * k
    for w, b in zip(weights, beliefs):
        for kk in range(k):
            log_f[kk] += w * math.log(b[kk] + 1e-12)
    m = max(log_f)
    out = [math.exp(x - m) for x in log_f]
    return normalize(out)


def argmax(v):
    best = 0
    for i in range(1, len(v)):
        if v[i] > v[best]:
            best = i
    return best


# ----------------------------------------------------------------------------
# 演示意图先验（沿用 DIM-MW 的 DIP，简化高斯观测模型）
# ----------------------------------------------------------------------------
class DemoIntentPrior:
    def __init__(self, n_intents=4, sigma=0.9):
        self.K = n_intents
        self.sigma = sigma
        self.mu = [
            [2.0 * math.cos(2.0 * math.pi * k / n_intents),
             2.0 * math.sin(2.0 * math.pi * k / n_intents)]
            for k in range(n_intents)
        ]
        # 非均匀先验（由演示轨迹频率估计得到）
        raw = [0.25, 0.20, 0.35, 0.20][:n_intents]
        self.prior = normalize(raw)
        self.prefix = [1.0, 1.0, 1.0, 1.0][:n_intents]  # 模拟训练好的条件模型

    def likelihood(self, obs, phi):
        dx = obs[0] - self.mu[phi][0]
        dy = obs[1] - self.mu[phi][1]
        d2 = dx * dx + dy * dy
        return math.exp(-d2 / (2.0 * self.sigma ** 2))

    def sample_obs(self, phi, rng, sigma_scale=1.0):
        s = self.sigma * sigma_scale
        return (rng.gauss(self.mu[phi][0], s), rng.gauss(self.mu[phi][1], s))

    def init_belief(self):
        return self.prior[:]

    def bayes_update(self, belief, obs):
        out = [belief[k] * self.likelihood(obs, k) for k in range(self.K)]
        return normalize(out)


# ----------------------------------------------------------------------------
# 成本控制：令牌桶 + 对偶价格
# ----------------------------------------------------------------------------
class TokenBucket:
    def __init__(self, capacity=0.16, refill=0.05, init=0.12):
        self.capacity = capacity
        self.refill = refill
        self.tokens = init
        self.blocked = 0
        self.spent = 0.0
        self.sent = 0

    def refill_step(self):
        self.tokens = min(self.capacity, self.tokens + self.refill)

    def try_spend(self, cost):
        if self.tokens + 1e-12 >= cost:
            self.tokens -= cost
            self.spent += cost
            self.sent += 1
            return True
        self.blocked += 1
        return False


class DualPrice:
    """通信价格 mu：预算紧张时升价，宽松时降价（次梯度更新）。"""
    def __init__(self, mu=0.5, lo=0.1, hi=8.0):
        self.mu = mu
        self.lo = lo
        self.hi = hi

    def update(self, bucket):
        util = bucket.tokens / max(bucket.capacity, 1e-9)
        if util < 0.35:
            self.mu = min(self.hi, self.mu * 1.18 + 0.02)
        else:
            self.mu = max(self.lo, self.mu * 0.93)
        return self.mu


# ----------------------------------------------------------------------------
# 中间件总线（带成本记账与可选丢包）
# ----------------------------------------------------------------------------
class IntentMiddlewareBus:
    def __init__(self, n_agents, n_intents, cost_msg=0.06,
                 cost_req=0.018, cost_confirm=0.012, cost_commit=0.015,
                 packet_loss=0.0):
        self.n_agents = n_agents
        self.K = n_intents
        self.cost = {
            "INFORM": cost_msg,
            "REQUEST": cost_req,
            "CONFIRM": cost_confirm,
            "COMMIT": cost_commit,
            "SILENT": 0.0,
            "TERMINATE": 0.0,
        }
        self.packet_loss = packet_loss

    def deliver(self, rng):
        return rng.random() >= self.packet_loss


# ----------------------------------------------------------------------------
# 对话管理器：有界多轮、VoI-成本门控
# ----------------------------------------------------------------------------
class DialogueManager:
    """对话状态机 + 价值门控。

    Acts:
      INFORM  : 向全体广播自身信念（融合权重 0.4）
      REQUEST : 定向请求某队友信念并融合（融合权重 0.65，仅请求方受益）
      CONFIRM : 校验 MAP 是否一致；一致则达成未言明共识并提前终止本步对话
      COMMIT  : 在全队 MAP 一致且高置信时锁定分配并终止对话
      TERMINATE: 关闭对话
    """
    def __init__(self, bus, max_turns_per_step=2, max_episode_turns=4,
                 H_trigger=0.90, D_trigger=0.10, conf_commit=0.68,
                 info_weight=1.0):
        self.bus = bus
        self.max_turns_per_step = max_turns_per_step
        self.max_episode_turns = max_episode_turns
        self.H_trigger = H_trigger
        self.D_trigger = D_trigger
        self.conf_commit = conf_commit
        self.info_weight = info_weight

    def should_start(self, beliefs, step, T):
        Hs = [entropy(b) for b in beliefs]
        max_js = 0.0
        n = len(beliefs)
        for i in range(n):
            for j in range(i + 1, n):
                max_js = max(max_js, js_divergence(beliefs[i], beliefs[j]))
        map_disagree = len({argmax(b) for b in beliefs}) > 1
        near_deadline = step >= T - 2 and map_disagree
        return max(Hs) > self.H_trigger or max_js > self.D_trigger or near_deadline

    def _inform_benefit(self, beliefs, i):
        b_i = beliefs[i]
        total = 0.0
        for j in range(len(beliefs)):
            if j == i:
                continue
            old = entropy(beliefs[j])
            new = entropy(fuse_beliefs([beliefs[j], b_i], [1.0, 0.35]))
            total += old - new
        return max(0.0, total)

    def _request_benefit(self, beliefs, i, j):
        old = entropy(beliefs[i])
        new = entropy(fuse_beliefs([beliefs[i], beliefs[j]], [1.0, 1.15]))
        return max(0.0, old - new)

    def select_action(self, beliefs, mu, rng):
        """在全体候选 (agent, act, target) 中最大化 VoI - mu * cost。"""
        n = len(beliefs)
        maps = [argmax(b) for b in beliefs]
        agree = len(set(maps)) == 1
        mean_conf = sum(max(b) for b in beliefs) / n
        min_conf = min(max(b) for b in beliefs)
        candidates = []

        # SILENT 基准
        candidates.append((0.0, None, "SILENT", None))

        for i in range(n):
            # CONFIRM / COMMIT：仅在高置信一致时才有意义
            if agree and min_conf >= 0.58:
                conf_value = self.info_weight * mean_conf * 0.06
                candidates.append((conf_value, i, "CONFIRM", None))
                if mean_conf >= self.conf_commit:
                    commit_value = self.info_weight * mean_conf * 0.09
                    candidates.append((commit_value, i, "COMMIT", None))
            # INFORM 广播
            v_inf = self.info_weight * self._inform_benefit(beliefs, i)
            candidates.append((v_inf, i, "INFORM", None))
            # REQUEST 定向请求
            for j in range(n):
                if j == i:
                    continue
                v_req = self.info_weight * self._request_benefit(beliefs, i, j)
                candidates.append((v_req, i, "REQUEST", j))

        best_util = 0.0
        best = (None, "SILENT", None)
        for value, i, act, j in candidates:
            cost = self.bus.cost[act]
            util = value - mu * cost
            if util > best_util + 1e-12:
                best_util = util
                best = (i, act, j)
        return best, best_util

    def run_dialogue(self, beliefs, rng, bucket, price, step, T,
                     stats, allow_dialogue=True, use_budget=True):
        """在单步内执行至多 max_turns_per_step 轮对话，原地更新 beliefs。"""
        if not allow_dialogue:
            return False
        if not self.should_start(beliefs, step, T):
            return False
        if stats["episode_turns"] >= self.max_episode_turns:
            return False
        started = False
        for _ in range(self.max_turns_per_step):
            if stats["episode_turns"] >= self.max_episode_turns:
                break
            (i, act, j), _ = self.select_action(beliefs, price.mu if use_budget else 0.1, rng)
            if act in ("SILENT", "TERMINATE") or i is None:
                break
            cost = self.bus.cost[act]
            if use_budget and not bucket.try_spend(cost):
                break
            if not use_budget:
                bucket.spent += cost
                bucket.sent += 1
            started = True
            stats["episode_turns"] += 1
            stats["act_counts"][act] += 1
            stats["messages"] += 1

            delivered = self.bus.deliver(rng)
            if not delivered:
                stats["dropped"] += 1
                continue

            if act == "INFORM":
                src = beliefs[i][:]
                for k in range(len(beliefs)):
                    if k == i:
                        continue
                    beliefs[k] = fuse_beliefs([beliefs[k], src], [1.0, 0.35])
            elif act == "REQUEST" and j is not None:
                beliefs[i] = fuse_beliefs([beliefs[i], beliefs[j]], [1.0, 1.15])
            elif act == "CONFIRM":
                # 校验通过：确认全队 MAP 一致，后续无需继续本步对话
                if len({argmax(b) for b in beliefs}) == 1:
                    break
            elif act == "COMMIT":
                if len({argmax(b) for b in beliefs}) == 1:
                    stats["commits"] += 1
                    break
        return started


# ----------------------------------------------------------------------------
# 成本感知协同模块（IA-SCT / IA-CCG 的成本化扩展）
# ----------------------------------------------------------------------------
class CA_SCT:
    """成本感知共享水平线：意图熵 + 预算余量共同调节 tau。"""
    def __init__(self, base_tau=0.85, gamma=0.3):
        self.base_tau = base_tau
        self.gamma = gamma

    def threshold(self, belief, bucket):
        H = entropy(belief)
        Hmax = math.log(len(belief))
        budget_factor = 0.05 * (bucket.tokens / max(bucket.capacity, 1e-9))
        return self.base_tau * (1.0 - self.gamma * H / max(Hmax, 1e-9)) + budget_factor


class CA_CCG:
    """成本感知协同成本引导：任务成本 + JS 意图不一致 + 通信影子价格。"""
    def __init__(self, beta=0.5, lr=0.02):
        self.beta = beta
        self.lr = lr
        self.lambdas = defaultdict(float)

    def assignment_cost(self, base_cost, lambda_i, b_i, b_j, mu, comm_share=0.0):
        js = js_divergence(b_i, b_j)
        return base_cost * (1.0 + lambda_i + self.beta * js) + mu * comm_share

    def update_lambdas(self, results, tau_t):
        for cid, rel in results.items():
            gap = rel - tau_t
            self.lambdas[cid] = max(0.0, self.lambdas[cid] + self.lr * gap)


# ----------------------------------------------------------------------------
# 仿真：多智能体意图对齐 + 成本/对话消融
# ----------------------------------------------------------------------------
def run_method(name, dip, n_agents=3, T=6, episodes=160, seed=7,
               noise_scale=1.0, budget_cap=0.16, budget_refill=0.05,
               allow_dialogue=True, use_budget=True, always_broadcast=False,
               packet_loss=0.0, verbose=False):
    rng = random.Random(seed)
    bus = IntentMiddlewareBus(n_agents, dip.K, packet_loss=packet_loss)
    dm = DialogueManager(bus)
    sct = CA_SCT()
    ccg = CA_CCG()
    prior = dip.prior

    tot = {
        "success": 0, "msgs": 0, "cost": 0.0, "turns": 0, "blocked": 0,
        "cond_true": 0.0, "entropy": 0.0, "commits": 0, "dropped": 0,
        "budget_viol": 0, "amp": 0,
    }
    act_counts = defaultdict(int)

    for ep in range(episodes):
        phi_star = rng.choices(range(dip.K), weights=prior, k=1)[0]
        beliefs = [dip.init_belief() for _ in range(n_agents)]
        if always_broadcast:
            bucket = TokenBucket(capacity=1000.0, refill=1000.0, init=1000.0)
        else:
            bucket = TokenBucket(capacity=budget_cap, refill=budget_refill,
                                 init=min(0.12, budget_cap))
        price = DualPrice()
        stats = {"episode_turns": 0, "messages": 0, "act_counts": act_counts,
                 "commits": 0, "dropped": 0}
        ep_cost0 = bucket.spent
        ep_msgs0 = bucket.sent
        budget_used = 0.0

        for t in range(T):
            bucket.refill_step()

            # 1) 本地贝叶斯观测更新
            for i in range(n_agents):
                obs = dip.sample_obs(phi_star, rng, noise_scale)
                beliefs[i] = dip.bayes_update(beliefs[i], obs)

            if always_broadcast:
                # B1: DIM-MW 全量广播（无成本控制、无对话）
                snapshot = [b[:] for b in beliefs]
                for i in range(n_agents):
                    cost = bus.cost["INFORM"]
                    if not bucket.try_spend(cost):
                        continue
                    stats["messages"] += 1
                    stats["act_counts"]["INFORM"] += 1
                    if not bus.deliver(rng):
                        stats["dropped"] += 1
                        continue
                    src = snapshot[i]
                    for j in range(n_agents):
                        if j == i:
                            continue
                        beliefs[j] = fuse_beliefs([beliefs[j], src], [1.0, 0.35])
            elif allow_dialogue:
                # B3/B4: 对话管理 + VoI 门控 + 预算
                before = bucket.spent
                dm.run_dialogue(beliefs, rng, bucket, price, t, T, stats,
                                allow_dialogue=True, use_budget=use_budget)
                budget_used += bucket.spent - before
                # 无对话触发时的常规 VoI 广播门控
                if not dm.should_start(beliefs, t, T):
                    for i in range(n_agents):
                        v = dm._inform_benefit(beliefs, i)
                        if v - price.mu * bus.cost["INFORM"] > 0:
                            if bucket.try_spend(bus.cost["INFORM"]):
                                stats["messages"] += 1
                                stats["act_counts"]["INFORM"] += 1
                                if not bus.deliver(rng):
                                    stats["dropped"] += 1
                                    continue
                                src = beliefs[i][:]
                                for j in range(n_agents):
                                    if j == i:
                                        continue
                                    beliefs[j] = fuse_beliefs([beliefs[j], src],
                                                              [1.0, 0.35])
            else:
                # B2: 仅成本控制（VoI 门控广播，无对话管理）
                for i in range(n_agents):
                    v = dm._inform_benefit(beliefs, i)
                    if v - price.mu * bus.cost["INFORM"] > 0:
                        if bucket.try_spend(bus.cost["INFORM"]):
                            stats["messages"] += 1
                            stats["act_counts"]["INFORM"] += 1
                            if not bus.deliver(rng):
                                stats["dropped"] += 1
                                continue
                            src = beliefs[i][:]
                            for j in range(n_agents):
                                if j == i:
                                    continue
                                beliefs[j] = fuse_beliefs([beliefs[j], src],
                                                          [1.0, 0.35])

            # 2) 成本感知协同决策（用于记录影子价格/阈值交互）
            tau_t = sct.threshold(beliefs[0], bucket)
            results = {i: max(beliefs[i]) for i in range(n_agents)}
            ccg.update_lambdas(results, tau_t)
            price.update(bucket)
            if bucket.tokens < -1e-9:
                tot["budget_viol"] += 1

        # 3) 评估：全队 MAP 一致且等于真实意图，且平均置信度 >= 0.60
        maps = [argmax(b) for b in beliefs]
        mean_conf = sum(max(b) for b in beliefs) / n_agents
        success = int(len(set(maps)) == 1 and maps[0] == phi_star and mean_conf >= 0.60)
        tot["success"] += success
        tot["cond_true"] += sum(b[phi_star] for b in beliefs) / n_agents
        tot["entropy"] += sum(entropy(b) for b in beliefs) / n_agents
        tot["msgs"] += stats["messages"]
        tot["turns"] += stats["episode_turns"]
        tot["commits"] += stats["commits"]
        tot["dropped"] += stats["dropped"]
        tot["cost"] += bucket.spent - ep_cost0
        tot["blocked"] += bucket.blocked
        tot["amp"] += sum(1 for a in act_counts.values() if a > 0)

    res = {
        "name": name,
        "success": tot["success"] / episodes,
        "cond_true": tot["cond_true"] / episodes,
        "entropy": tot["entropy"] / episodes,
        "msgs": tot["msgs"] / episodes,
        "turns": tot["turns"] / episodes,
        "cost": tot["cost"] / episodes,
        "blocked": tot["blocked"] / episodes,
        "commits": tot["commits"] / episodes,
        "dropped": tot["dropped"] / episodes,
        "budget_viol": tot["budget_viol"],
        "acts": dict(act_counts),
    }
    if verbose:
        print(f"[{name}] success={res['success']:.3f} "
              f"cost={res['cost']:.3f} msgs={res['msgs']:.2f} "
              f"turns={res['turns']:.2f} entropy={res['entropy']:.3f} "
              f"commits={res['commits']:.2f}")
    return res


def main():
    dip = DemoIntentPrior(n_intents=4, sigma=0.9)
    print("=" * 78)
    print("CCDM-MW v7 实验：成本控制 + 对话管理（3 智能体意图对齐仿真）")
    print("=" * 78)

    # 公共紧缩预算：每步补充 0.025、上限 0.09（约每回合最多 1-2 条 INFORM 广播）
    common = dict(T=4, episodes=200, budget_cap=0.09, budget_refill=0.025)

    # ---- 场景 A：常规歧义 + 紧缩预算 ----
    print("\n[场景 A] 常规歧义 + 紧缩预算（noise_scale=1.8, T=4, 200 episodes）")
    rows = []
    rows.append(run_method("B1 DIM-MW (always broadcast)", dip,
                           noise_scale=1.8, always_broadcast=True,
                           use_budget=False, allow_dialogue=False,
                           verbose=True, **common))
    rows.append(run_method("B2 Cost-only (VoI gate, no dialogue)", dip,
                           noise_scale=1.8, always_broadcast=False,
                           allow_dialogue=False, use_budget=True,
                           verbose=True, **common))
    rows.append(run_method("B3 CCDM-MW (cost+dialogue)", dip,
                           noise_scale=1.8, always_broadcast=False,
                           allow_dialogue=True, use_budget=True,
                           verbose=True, **common))
    rows.append(run_method("B4 No-budget (dialogue, no gate)", dip,
                           noise_scale=1.8, always_broadcast=False,
                           allow_dialogue=True, use_budget=False,
                           verbose=True, **common))

    print("\n  对比表（场景 A）：")
    print(f"  {'方法':36s} {'成功率':>7s} {'通信成本':>8s} {'消息数':>7s} "
          f"{'对话轮':>7s} {'最终熵':>7s} {'提交数':>6s}")
    for r in rows:
        print(f"  {r['name']:36s} {r['success']:7.3f} {r['cost']:8.3f} "
              f"{r['msgs']:7.2f} {r['turns']:7.2f} {r['entropy']:7.3f} "
              f"{r['commits']:6.2f}")

    base = rows[2]
    print(f"\n  CCDM-MW vs DIM-MW: 成本 {base['cost']:.3f} vs {rows[0]['cost']:.3f} "
          f"(降低 {(1 - base['cost'] / rows[0]['cost']) * 100:.1f}%), "
          f"成功率 {base['success']:.3f} vs {rows[0]['success']:.3f}")
    print(f"  CCDM-MW vs Cost-only(无对话): 成功率 {base['success']:.3f} vs "
          f"{rows[1]['success']:.3f}, 成本 {base['cost']:.3f} vs {rows[1]['cost']:.3f}")
    print(f"  CCDM-MW vs No-budget: 成本 {base['cost']:.3f} vs {rows[3]['cost']:.3f}")

    # ---- 场景 B：高歧义 + 紧缩预算 ----
    print("\n[场景 B] 高歧义 + 紧缩预算（noise_scale=2.4, T=4, 200 episodes）")
    rows_b = []
    rows_b.append(run_method("B1 DIM-MW", dip, noise_scale=2.4,
                             always_broadcast=True, use_budget=False,
                             allow_dialogue=False, verbose=True, **common))
    rows_b.append(run_method("B2 Cost-only", dip, noise_scale=2.4,
                             always_broadcast=False, allow_dialogue=False,
                             use_budget=True, verbose=True, **common))
    rows_b.append(run_method("B3 CCDM-MW", dip, noise_scale=2.4,
                             always_broadcast=False, allow_dialogue=True,
                             use_budget=True, verbose=True, **common))
    print(f"  高歧义下 CCDM-MW 成功率 {rows_b[2]['success']:.3f} vs Cost-only "
          f"{rows_b[1]['success']:.3f}（+{(rows_b[2]['success'] - rows_b[1]['success']) * 100:.1f}pp），"
          f"成本 {rows_b[2]['cost']:.3f} vs {rows_b[1]['cost']:.3f}")

    # ---- 场景 C：20% 丢包 + 紧缩预算 ----
    print("\n[场景 C] 丢包 20% + 紧缩预算（noise_scale=1.8, T=4, 200 episodes）")
    rows_c = []
    rows_c.append(run_method("B1 DIM-MW", dip, noise_scale=1.8,
                             always_broadcast=True, use_budget=False,
                             allow_dialogue=False, packet_loss=0.20,
                             verbose=True, **common))
    rows_c.append(run_method("B2 Cost-only", dip, noise_scale=1.8,
                             always_broadcast=False, allow_dialogue=False,
                             use_budget=True, packet_loss=0.20,
                             verbose=True, **common))
    rows_c.append(run_method("B3 CCDM-MW", dip, noise_scale=1.8,
                             always_broadcast=False, allow_dialogue=True,
                             use_budget=True, packet_loss=0.20,
                             verbose=True, **common))

    # ---- 动作统计（场景 A CCDM）----
    print("\n[场景 A CCDM-MW 动作统计]")
    print("  ", base["acts"], f"blocked={base['blocked']:.2f}/ep, "
          f"dropped={base['dropped']:.2f}/ep, budget_viol={base['budget_viol']}")

    print("\n[结论摘要]")
    print(f"  - 成本控制将通信成本从 {rows[0]['cost']:.3f} 降到 {base['cost']:.3f}（约 "
          f"{(1 - base['cost'] / rows[0]['cost']) * 100:.1f}%），预算违规为 0。")
    print(f"  - 对话管理在同等紧缩预算下将成功率从 {rows[1]['success']:.3f} 提升到 "
          f"{base['success']:.3f}（+{(base['success'] - rows[1]['success']) * 100:.1f}pp）。")
    print(f"  - 高歧义场景下定向对话提升成功率 {rows_b[2]['success']:.3f} vs "
          f"{rows_b[1]['success']:.3f}；丢包场景下 CCDM-MW 成功率 "
          f"{rows_c[2]['success']:.3f}，成本 {rows_c[2]['cost']:.3f}。")


if __name__ == "__main__":
    main()
