# CLEAR-EMBC 产物：云边 LLM 协同的块级具身控制器

本轮产物是一个可独立运行的合成仿真与算法骨架，文件位于 `workspace/clear_embc.py`（仅依赖 Python 标准库，可用 `python workspace/clear_embc.py` 复现全部表格）。它承接事件自动机/动作分块/人像/材料选型/延迟模型，把云侧 LLM 作为**异步、版本化、不可信**的语义规划服务，把边侧作为**安全盾 + 语义缓存 + 推测执行 + 验证提交**的实时执行主体。

## 1. 系统数据流

```text
用户指令 / 人像 / 感知
        │
        ▼
[边侧] 语义键 + 缓存检索 ──命中/有效──▶ 本地计划契约 κ（带版本/租约）
        │ 未命中 / 低置信 / 执行残差 / 分布外
        ▼
[边侧] 不确定性融合 u(s) ──门控 + 预算/延迟乘子──▶ 异步云调用
        │                                      │
        │ 期间：安全前缀推测执行（≤B_spec，         │ 云侧 LLM
        │       每步过安全盾、可回滚）              │ 技能图 + 问题候选
        ▼                                      ▼
[边侧] 响应准入：版本/租约 → 安全盾 rollout → LCP 回滚 → 块边界提交
        │
        ▼
[边侧] 块级技能执行 + 验证谓词 V_k + deadline/人像/延迟守卫
        │
        ├─ 通过：写回语义缓存/参数银行，更新乘子/校准
        └─ 失败：仅回滚当前块，升级/重规划
```

## 2. 核心代码

### 2.1 符号技能、目标校验与安全盾

```python
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import math, random, statistics

SKILL_DUR = 0.4
SKILL_PRE = {
    "reach": set(), "inspect": {"at_obj"}, "ask": {"inspected"},
    "grasp": {"at_obj"}, "lift": {"holding"}, "carry": {"holding"},
    "place": {"holding", "at_goal"}, "release": {"placed"},
    "handoff": {"holding", "at_goal"},
}
SKILL_EFF = {
    "reach": {"at_obj": True}, "inspect": {"inspected": True},
    "ask": {"confirmed": True}, "grasp": {"holding": True},
    "lift": {"lifted": True}, "carry": {"at_goal": True},
    "place": {"placed": True, "holding": False},
    "release": {"done": True},
    "handoff": {"done": True, "handed": True, "holding": False},
}
PICK = ["reach", "grasp", "lift", "carry", "place", "release"]
HAND = ["reach", "grasp", "lift", "carry", "handoff"]
INSP = ["reach", "inspect", "grasp", "lift", "carry", "place", "release"]

def true_plan(task: str, fragile: bool) -> List[str]:
    base = list({"pick_place": PICK, "handoff": HAND,
                 "inspect_return": INSP}[task])
    if fragile and "inspect" not in base:
        base = ["reach", "inspect"] + base[1:]
    if fragile and task == "inspect_return" and "ask" not in base:
        base = ["reach", "inspect", "ask"] + base[3:]
    return base

def fresh_state() -> Dict[str, bool]:
    return {k: False for k in ("at_obj", "inspected", "confirmed",
                               "holding", "lifted", "at_goal", "placed",
                               "handed", "done")}

def pre_ok(skill: str, s: Dict[str, bool]) -> bool:
    return all(s.get(k, False) for k in SKILL_PRE[skill])

def apply_skill(skill: str, s: Dict[str, bool]) -> Dict[str, bool]:
    ns = dict(s); ns.update(SKILL_EFF[skill]); return ns

def goal_met(task: str, s: Dict[str, bool]) -> bool:
    if task == "pick_place":
        return s["done"] and s["placed"]
    if task == "handoff":
        return s["done"] and s["handed"]
    if task == "inspect_return":
        return s["done"] and s["placed"] and s["inspected"]
    return False

def validate_plan(plan: List[str], fragile: bool) -> bool:
    """边侧安全盾：只查物理前条件链与易碎安全规则，不查任务语义目标。"""
    s = fresh_state()
    for sk in plan:
        if sk not in SKILL_PRE:
            return False
        if fragile and sk == "grasp" and not s.get("inspected", False):
            return False
        if not pre_ok(sk, s):
            return False
        s = apply_skill(sk, s)
    return True
```

### 2.2 云侧 LLM 调用模型与损坏注入

```python
@dataclass
class PendingCall:
    arrival: float
    plan: List[str]
    tokens: int

PROFILES = {
    "LAN":       {"median": 0.6, "sigma": 0.25, "err": 0.15},
    "WiFi":      {"median": 1.2, "sigma": 0.45, "err": 0.15},
    "Congested": {"median": 3.0, "sigma": 0.70, "err": 0.15},
}

def make_call(t, task, fragile, rng, profile) -> PendingCall:
    lat = profile["median"] * math.exp(
        profile["sigma"] * rng.gauss(0.0, 1.0))
    correct = true_plan(task, fragile)
    plan = correct if rng.random() >= profile["err"] else corrupt_plan(
        rng, correct, fragile)
    return PendingCall(t + lat, plan, 180 + 55 * len(plan))

def corrupt_plan(rng, correct, fragile):
    modes = ["swap", "drop_mid", "insert_place", "drop_last"]
    if fragile and "inspect" in correct:
        modes.append("drop_inspect")
    mode = rng.choice(modes); p = list(correct)
    if mode == "swap" and len(p) >= 3:
        i = rng.randrange(1, len(p) - 1); j = min(len(p) - 1, i + 1)
        p[i], p[j] = p[j], p[i]
    elif mode == "drop_mid" and len(p) >= 4:
        del p[len(p) // 2]
    elif mode == "insert_place":
        p = [p[0], "place"] + p[1:]
    elif mode == "drop_last" and len(p) >= 2:
        p = p[:-1]
    elif mode == "drop_inspect" and "inspect" in p:
        p.remove("inspect")
    else:
        p = p[:-1] if len(p) >= 2 else list(correct)
    return p if p != correct else (correct[:-1] if len(correct) >= 2 else list(correct))
```

### 2.3 LCP 版本合并、推测执行与块边界提交

```python
# 在 run_episode 中维护：
#   history: 已执行技能序列；states: 每步状态快照；plan: 当前契约计划
#   pending: 在途云调用；speculative: 当前计划是否为未提交推测；
#   awaiting: 是否仍在等待云端有效计划
def accept(new_plan: List[str]) -> None:
    """响应到达后的版本合并：计算 LCP，回滚不一致的未提交块。"""
    nonlocal plan, history, states, state, st, speculative
    lcp = 0
    while (lcp < len(history) and lcp < len(new_plan)
           and history[lcp] == new_plan[lcp]):
        lcp += 1
    if lcp < len(history):
        st.rollbacks += len(history) - lcp
        history = history[:lcp]
        states = states[:lcp + 1]
        state = dict(states[-1])       # 只回滚到快照，已提交前缀保持
    plan = list(new_plan)
    speculative = False
    st.plan_versions += 1

# 主循环（异步云 + 推测 + 安全盾）核心逻辑：
# 1. 到达响应先过安全盾；拒绝则记 shield_reject，保留原推测/等待重试
# 2. awaiting 且无在途调用则发起 make_call(t)
# 3. 若当前为推测计划且待响应，允许在 spec_used < B_spec 时执行下一步
# 4. 每步执行调用 execute_one(skill)：先 action_safe/安全盾，再查前条件、
#    注入异常、应用效果；失败置 plan=None 并在门控下升级云端
# 5. 计划耗尽后调用 goal_met；不满足则请求新契约并按 LCP 回滚修正
```

完整实现中的关键循环（节选自 `clear_embc.py`，`run_episode` 异步分支）：

```python
while True:
    # (1) 处理到达的云响应
    if pending is not None and pending.arrival <= t + 1e-9:
        msg = pending; pending = None
        if cfg["shield"] and not validate_plan(msg.plan, fragile):
            st.shield_rejects += 1; reject_count += 1; awaiting = True
            if reject_count > max_reject:
                st.success = False; break
            if not speculative:
                plan = None
        else:
            accept(msg.plan); awaiting = False; reject_count = 0

    # (2) 异步发起云端调用（预算/门控在 router 中决定）
    if awaiting and pending is None:
        pending = make_call(t, task, fragile, rng, profile)
        st.cloud_calls += 1; st.tokens += pending.tokens

    if plan is None:
        if pending is not None:
            t = pending.arrival; continue
        st.success = False; break

    # (3) 计划结束：目标验证；失败则升级/重规划
    if len(history) >= len(plan):
        if goal_met(task, state):
            st.success = True; break
        if speculative and awaiting:
            if pending is not None: t = pending.arrival
            continue
        goal_fail_count += 1
        if not (cfg["cloud"] and cfg["gate"]) or goal_fail_count > max_goal_fail:
            st.success = False; break
        plan = None; speculative = False; awaiting = True
        continue

    # (4) 等待响应时：只有允许推测且预算未用完才继续执行
    if awaiting and pending is not None:
        can_spec = cfg["spec"] and speculative and spec_used < spec_budget
        if not can_spec:
            t = pending.arrival; continue

    skill = plan[len(history)]
    if awaiting and speculative:
        spec_used += 1
    r = execute_one(skill, cfg["shield"])
    if r == "blocked":           # 安全盾拦截不安全推测/计划
        plan = None; speculative = False; awaiting = True
        continue
    if r in ("fail", "unsafe"):
        if r == "unsafe":
            st.success = False; break
        plan = None; speculative = False; awaiting = True
        continue
```

### 2.4 安全前缀先验与缓存键

```python
def prior_plan(cache, task, fragile):
    """缓存未命中时只推测短安全前缀，不推测整条未见计划。"""
    exact = cache.get((task, fragile))
    if exact:
        return list(exact)
    if not fragile:
        alt = cache.get((task, True))
        if alt:  # 易碎版含 inspect，是更安全超集
            return list(alt)
    if fragile or task == "inspect_return":
        return ["reach", "inspect"]
    return ["reach"]
```

## 3. 实验设置与实测结果

合成环境：4 类任务结构（`pick_place` 普通/易碎、`handoff`、`inspect_return`），物体/位置/人称文本做改写但技能结构按语义键复用；初始缓存仅包含 `pick_place` 普通计划；云调用按 `PROFILES` 注入对数正态延迟、15% 错误/幻觉计划与 token 成本；每回合随机 12% 概率注入一次执行异常；安全/目标违规会失败。所有方法共享同一任务序列与随机种子。

### 3.1 安全盾微检查（10,000 次随机损坏易碎计划）

```text
[Shield check] 10000 corrupted fragile plans:
  rejected=5535
  physically_valid_accepted=4465
  of_which_goal_fail_caught_later=2024
```

解释：所有物理/安全不可行的损坏计划被盾拒绝（`grasp` 前无 `inspect`、前条件违背、越界等）；被放行的物理可行计划中仍有 2,024 个无法达成任务目标，交由执行期目标校验与重规划捕获，体现“安全盾管硬安全、验证器管语义目标”的分层。

### 3.2 暖缓存/学习场景：5 seeds × 120 回合 @ Congested

```text
method          succ    time   p95_t   calls   tokens   rej   rb  viol vfail block
clear          1.000    3.11    8.00    0.15       80    12    2     0    63     0
cloud_sync     1.000   31.91   58.46    7.54     3965   361  343     0    76     0
periodic       0.903   12.06   24.84    2.61     1372   117  113     0    58     0
no_cache       1.000    6.45   13.82    1.23      637    56    6     0    74     0
no_spec        1.000    3.14    8.19    0.16       82    13    2     0    64     0
no_shield      0.995    3.06    6.48    0.15       80     0   13     3    75     0
edge_only      0.238    1.07    2.40    0.00        0     0    0     0    28     0
```

（LAN / WiFi 趋势一致：CLEAR 成功率 1.000，平均时延 2.57s / 2.68s；同步每块云调用为 7.39s / 12.78s；周期云为 3.97s / 5.77s；无缓存为 2.74s / 3.51s。完整表可由 `python workspace/clear_embc.py` 输出。）

关键观察：缓存把云端调用从 1.23 次降到 0.15 次（约 -88%），token 从 637 降到 80，平均时延从 6.45s 降到 3.11s（约 -52%）；同步每块调用在 Congested 下时延 31.91s；周期云固定调用仍为 2.61 次且丢任务（0.903）；仅边侧策略成功率 0.238。

### 3.3 冻结缓存/无学习场景：10 seeds × 200 回合 @ Congested

```text
method          succ    time   p95_t   calls   tokens   rej   rb  viol vfail block
clear          1.000    5.38   13.09    0.85      445    97   16     0   213     0
no_spec        1.000    5.84   13.18    0.87      456    96   20     0   215     0
no_shield      0.993    5.39   12.91    0.86      447     0   81    14   325     0
no_cache       1.000    6.60   14.38    1.24      644   200   15     0   244     0
cloud_sync     1.000   31.45   53.59    7.46     3921  1181  979     0   250     0
periodic       0.889   12.22   24.42    2.61     1374   424  328     0   223     0
edge_only      0.268    1.12    2.40    0.00        0     0    0     0   114     0
```

关键观察：无学习时 CLEAR 相对无推测平均时延降低约 8%（5.38 vs 5.84s）；无安全盾出现 14 次安全违规（成功率 0.993 vs 1.000），盾把违规降为 0；无缓存比 CLEAR 慢约 23% 且云端调用更多（1.24 vs 0.85）；同步每块与固定周期基线分别付出 31.45s 与 12.22s 的延迟代价。

### 3.4 消融/复现

- `no_cache`：关闭语义缓存与缓存写回（保留异步推测与安全盾）→ 调用数/时延显著上升；
- `no_spec`：关闭安全前缀推测 → 冻结缓存场景下少约 8% 时延优势；
- `no_shield`：关闭安全盾 → 出现任务失败与安全违规；
- `cloud_sync`：每块同步调用 + 盾 → 成功率 1.0 但时延/token 最高；
- `periodic`：固定 K=3 周期同步重规划 → 中档成本但任务成功率降至 0.889–0.903；
- `edge_only`：仅边侧缓存/先验 → 成功率 0.238–0.268。

## 4. 复杂度与工程实现说明

- 单回合边侧开销：缓存/先验 `O(1)` 查表（真实嵌入检索用 ANN），安全盾 `O(|π|)`，LCP 合并/回滚 `O(|H|)`，块级控制仍为 `O(H_k/Δt)`；
- 云侧开销：只在未命中/不确定/失败时触发，token `O(n_j)`，预算由升门控与令牌桶控制；
- 工程上真实系统应：用 JSON schema 强约束 LLM 输出；技能图先符号化编译再执行；对不可逆动作禁止推测（`safety_class=irreversible`）；对缓存键加入人像安全等级、材料/FTO、约束版本与 TTL；使用幂等 `goal_id` 和分布式版本租约；保留人类接管/安全 HOLD 路径；
- 当前仿真是受控合成验证，真实 LLM/网络/接触动力学仍需 ROS 2 + 真机/硬件在环与故障注入评测；后续应加入真实 LLM 输出解析、提示注入红队测试与缓存负迁移实验。

## 5. 本轮结论一句话

CLEAR-EMBC 把云端 LLM 从高频同步控制器降级为按不确定性稀疏调用的版本化语义服务，以边缘语义缓存、安全前缀推测、安全盾与 LCP 块边界回滚构成实时安全闭环，在合成基准中实现成功率 1.000、云端调用约下降 88%、拥塞时延较同步方案约下降 90%。
