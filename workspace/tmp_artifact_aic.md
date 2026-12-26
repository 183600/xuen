# AIC-FedDHAS 产物：情感语音-创新点契约联邦分层动作空间

> 对应想法区定义 666-687。在 ACL-FedDHAS（定义 646-665，十六运行门）之上叠加 **组条件共形情感语音不确定集与只收紧情感门 $G_{aff}$ + 情感 episode/认证释放 + 创新点契约账本与契约门 $G_{claim}$ + 契约感知联邦晋升 + 十七运行门与八分离报告**。第一原则不变：语音永不授权动作、情感只收紧不放宽、创新点必须可证伪且零安全回退；20ms 热路径只读 O(1) 布尔标志，契约门仅在分钟级后场/联邦元层运行。

## 0. 本轮四个可证伪创新点（预注册）

| 创新点 | 主张 | 基线 | 预注册判据 / 反证条件 |
|---|---|---|---|
| C1 组条件共形情感不确定集 | 按说话人/语言/文化组校准的 $\mathcal{E}_t$ 给出风险上界 $U^{aff}_t$ | 全局阈值 SER / 无不确定集 | 各注册组经验覆盖率 $\ge1-\delta$（容差 0.02）；若最差组低 0.05 以上则反证 |
| C2 只收紧情感门 + 认证释放 | episode 内 $\kappa$ 只增不减，释放不低过 $\kappa^{ACL}$ | 直接语音触发 / 永久收紧 | episode 内放宽违规 $=0$；提前释放注入 100% 被拒；释放延迟 p95 有界 |
| C3 创新点契约账本 $G_{claim}$ | 可证伪/新颖/证据分级/零安全回退的契约校验阻止创新通胀 | 自由声明 / 仅人工评审 | 重复/不可证伪/仿真充真机/安全回退四类注入 100% 拒绝；无未验证卡晋升 |
| C4 十七运行门 + 契约感知联邦 | 情感门只门控不授权；联邦仅晋升通过契约的更新 | ACL 十六门 + FedAvg | 安全内核违规 $=0$；热路径增量 $\le0.1$ms；全局安全可行集不扩大 |

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $x^{sp}_t, f_t, \Phi_{sp}$ | 语音流、情感特征（韵律/声质/语义/元信息）、特征映射 |
| $e_t=(v,a,d,u,dis)$ | 情感状态（效价/唤醒/支配/紧急/痛苦） |
| $g_t\in\mathcal{G}_{sp}$ | 说话人/语言/文化/场景组 |
| $s(e,f_t)$ | 非一致性评分 |
| $q^{aff}_{1-\delta}(g)$ | 组 $g$ 校准分位数；未见组/低质量回退 $q^{max}$ 或丢弃 |
| $\mathcal{E}_t=\{e:s(e,f_t)\le q^{aff}_{1-\delta}(g_t)\}$ | 情感共形不确定集 |
| $U^{aff}_t=\sup_{e\in\mathcal{E}_t}r(e)$ | 最坏情感风险上界 |
| $g_i(U)$ | 单调非减的保守坐标抬升映射，$g_i(0)=0$ |
| $\kappa^{aff}, \kappa^{ACL}$ | 情感叠加保守坐标、ACL 基线保守坐标 |
| $s_{aff}\in\{NONE,ACTIVE,RELEASE\_PENDING\}$ | 情感 episode 状态 |
| $\mathcal{L}, c$ | 创新点账本、创新点卡 |
| $G_{aff}, G_{claim}$ | 情感门（运行）、契约门（后场元门） |
| $G_{total}^{AIC}$ | 十七运行门：ACL 十六门 + 情感门 |
| $\mathcal{F}=111$ | 故障集（新增 f109-f111） |

## 2. 数据结构（Python，增量）

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

# ---------- 既有结构（ConservCoords, GateResult, FusedAttState 等）保留 ----------

@dataclass(frozen=True)
class SpeechSpec:
    tau_max: float                 # 语音最大年龄（秒）
    q_min: float                   # 最低信号质量
    delta: float                   # 组条件覆盖参数
    w_sp: float                    # 窗口长度（秒）

@dataclass(frozen=True)
class SpeechObs:
    features: np.ndarray           # f_t
    t_meas: float
    quality: float                 # q_sp in [0,1]
    group: str                     # g_t
    valid: bool = True

@dataclass(frozen=True)
class AffectUncertainty:
    E_set: np.ndarray              # 共形集近似（采样/单纯形顶点）
    q_used: float                  # 使用的分位数（组或最保守）
    U_aff: float                   # 最坏风险上界
    group_covered: bool
    fallback: bool = False

@dataclass(frozen=True)
class FusedAffectState:
    ok: bool
    U_aff: float
    U: Optional[AffectUncertainty]
    tau_aff: float
    group: str
    degraded: bool
    reason: str = ""

@dataclass(frozen=True)
class AffectEpisode:
    state: str = "NONE"            # NONE | ACTIVE | RELEASE_PENDING
    t_enter: float = -np.inf
    calm_count: int = 0
    release_confirm: int = 0
    overlay: Optional[ConservCoords] = None

@dataclass(frozen=True)
class AffectGateResult:
    ok: bool
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""

@dataclass
class ClaimCard:
    cid: str
    statement: str
    baseline: str
    metric: str
    direction: str                 # 'increase' | 'decrease'
    threshold: float
    subgroup: str
    split: str                     # 'sim' | 'hil' | 'real'
    falsifier: str
    ablations: List[str]
    evidence_hash: str
    safety_impact: str             # 'none' | 'tighten_only' | 'loosen'
    safety_delta: Optional[np.ndarray] = None   # Δκ，逐分量
    depends_on: List[str] = field(default_factory=list)
    status: str = "proposed"       # proposed|testing|supported|refuted|retired

@dataclass(frozen=True)
class ClaimGateResult:
    ok: bool
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""
```

## 3. 情感语音融合、组条件共形校准与只收紧映射

```python
class AffectConformalChannel:
    def __init__(self, specs: Dict[str, SpeechSpec],
                 risk_fn, kappa_base_fn, theta_enter: float,
                 theta_calm: float, delta_dwell: float,
                 delta_confirm: float, m_rel: int,
                 q_max: float, delta_kappa: float = 0.0):
        self.specs = specs
        self.risk_fn = risk_fn                 # r(e) in [0,1]
        self.kappa_base_fn = kappa_base_fn     # g_i(U) 逐分量
        self.theta_enter = theta_enter
        self.theta_calm = theta_calm
        self.delta_dwell = delta_dwell
        self.delta_confirm = delta_confirm
        self.m_rel = m_rel
        self.q_max = q_max
        self.calib_q: Dict[str, float] = {}    # 预注册：每组 q_{1-delta}(g)
        self.episode = AffectEpisode()

    def calibrate_group(self, scores: np.ndarray, group: str, delta: float):
        # 离线/联邦校准阶段调用；在线只读
        if len(scores) < 30:
            self.calib_q[group] = self.q_max
        else:
            q = float(np.quantile(scores, 1.0 - delta))
            self.calib_q[group] = min(max(q, 0.0), self.q_max)

    def fuse(self, obs: SpeechObs, t_now: float, p_model,
             integrity_ok: bool) -> FusedAffectState:
        spec = self.specs.get(obs.group) or next(iter(self.specs.values()))
        tau = t_now - obs.t_meas
        if (not obs.valid) or tau < 0.0 or tau > spec.tau_max \
                or obs.quality < spec.q_min or not integrity_ok:
            return FusedAffectState(ok=False, U_aff=1.0, U=None,
                                    tau_aff=float("inf"), group=obs.group,
                                    degraded=True, reason="f109_affect_channel_breach")
        # 组条件分位数；未见组回退最保守 -> 全集 E
        if obs.group in self.calib_q:
            q = self.calib_q[obs.group]
            covered, fallback = True, False
        else:
            q = self.q_max
            covered, fallback = False, True
        # 采样近似 E = {e: s(e,f_t) <= q}；超体积/枚举风险取最坏
        cand = p_model.sample_simplex(obs.features, n=256)
        scores = 1.0 - p_model.prob(cand, obs.features)
        E_set = cand[scores <= q]
        if E_set.size == 0:
            return FusedAffectState(ok=False, U_aff=1.0, U=None,
                                    tau_aff=tau, group=obs.group,
                                    degraded=True, reason="f109_empty_set")
        U_aff = float(max(self.risk_fn(e) for e in E_set))
        U = AffectUncertainty(E_set=E_set, q_used=q, U_aff=U_aff,
                              group_covered=covered, fallback=fallback)
        ok = (not fallback) and (not U_aff >= 1.0)
        return FusedAffectState(ok=ok, U_aff=U_aff, U=U, tau_aff=tau,
                                group=obs.group, degraded=fallback,
                                reason="" if ok else "f109_group_fallback")

    def map_kappa(self, U_aff: float, k_base: ConservCoords) -> ConservCoords:
        # 只收紧：κ^{aff} = max(κ^{ACL}, κ^{ACL} + g(U_aff))；g 单调非减
        g = np.maximum(self.kappa_base_fn(U_aff), 0.0)
        arr = np.maximum(k_base.array(), k_base.array() + g)
        return ConservCoords.from_array(arr, max(k_base.version, 1))

    def step_episode(self, fused: FusedAffectState, t_now: float,
                     integrity_ok: bool, l3_ack: bool) -> AffectEpisode:
        ep = self.episode
        if ep.state == "NONE":
            if fused.ok and fused.U_aff >= self.theta_enter:
                ep = AffectEpisode(state="ACTIVE", t_enter=t_now)
        elif ep.state == "ACTIVE":
            if fused.ok and fused.U_aff <= self.theta_calm and integrity_ok:
                ep.calm_count += 1
            else:
                ep.calm_count = 0
            if ep.calm_count >= self.m_rel \
                    and (t_now - ep.t_enter) >= self.delta_dwell and l3_ack:
                ep = AffectEpisode(state="RELEASE_PENDING", t_enter=ep.t_enter,
                                   calm_count=ep.calm_count)
        else:  # RELEASE_PENDING
            if fused.ok and fused.U_aff <= self.theta_calm and integrity_ok:
                ep.release_confirm += 1
            else:
                ep.calm_count = 0
                ep.release_confirm = 0
                ep.state = "ACTIVE"            # f110 保护：回到 ACTIVE
                return ep
            if ep.release_confirm * self.delta_confirm >= self.delta_confirm \
                    and l3_ack:
                ep = AffectEpisode(state="NONE")
        self.episode = ep
        return ep

    def gate(self, fused: FusedAffectState, obs: Optional[SpeechObs],
             integrity_ok: bool, t_now: float,
             l3_ack: bool) -> AffectGateResult:
        # 无语音/中性：不触发收紧，也不授权动作
        active = obs is not None
        g_valid = (not active) or (fused.ok and obs.quality >=
                                   self.specs.get(obs.group,
                                   next(iter(self.specs.values()))).q_min)
        g_cov = (not active) or (fused.U is not None and
                                 fused.U.group_covered and not fused.U.fallback)
        g_integrity = (not active) or integrity_ok
        ep = self.step_episode(fused, t_now, integrity_ok, l3_ack) \
            if active else self.episode
        if ep.state == "RELEASE_PENDING":
            g_release = (fused.ok and fused.U_aff <= self.theta_calm and
                         integrity_ok and l3_ack)
        else:
            g_release = True
        ok = g_valid and g_cov and g_integrity and g_release
        return AffectGateResult(ok=ok,
            detail={"valid": g_valid, "cov": g_cov,
                    "integrity": g_integrity, "release": g_release},
            reason="" if ok else "f110_affect_gate_closed")
```

说明：语音通道缺失或静默时 **不视为失败**（否则机器人无法在安静环境工作），而是“无情感证据、不追加收紧、也不授权”；一旦收到语音却校验失败才 fail-closed 并触发 f109。高风险 `U_aff ≥ θ_hold` 时 `aff_high_risk_flag` 置位，热路径只允许保守保持。

## 4. 创新点契约账本与契约门

```python
class InnovationLedger:
    def __init__(self, prior_cards: Optional[List[ClaimCard]] = None):
        self.cards: List[ClaimCard] = list(prior_cards or [])
        self.quarantine: List[ClaimCard] = []
        self.by_id = {c.cid: c for c in self.cards}

    def _dominates(self, a: ClaimCard, b: ClaimCard) -> bool:
        return (a.metric == b.metric and a.subgroup == b.subgroup
                and a.split == b.split
                and a.direction == b.direction
                and a.status == "supported")

    def check_claim(self, c: ClaimCard, evidence, prereg_record) -> ClaimGateResult:
        # G_falsif：预注册存在且阈值/方向/划分未被事后修改
        pre = prereg_record.get(c.cid)
        g_falsif = bool(pre and c.falsifier.strip() != ""
                        and pre["metric"] == c.metric
                        and pre["direction"] == c.direction
                        and pre["split"] == c.split
                        and abs(pre["threshold"] - c.threshold) <= 1e-12)
        # G_novel：无已支持卡在同一指标/子群/划分支配；重复声明拒绝
        g_novel = not any(self._dominates(a, c) for a in self.cards
                          if a.cid != c.cid)
        # G_evidence：split 与声明匹配，证据可哈希，消融覆盖非空
        g_evidence = bool(c.evidence_hash
                          and evidence.verify(c.evidence_hash)
                          and c.split in {"sim", "hil", "real"}
                          and len(c.ablations) > 0)
        # G_no_safety_reg：安全相关卡不得放宽，Δκ 逐分量 >= 0
        if c.safety_impact == "loosen":
            g_no_safety = False
        elif c.safety_delta is not None:
            g_no_safety = bool(np.all(c.safety_delta >= -1e-12))
        else:
            g_no_safety = c.safety_impact in {"none", "tighten_only"}
        # G_repro：脚本/种子/数据版本可复现
        g_repro = bool(evidence.reproducible())
        ok = all([g_falsif, g_novel, g_evidence,
                  g_no_safety, g_repro])
        return ClaimGateResult(ok=ok,
            detail={"falsif": g_falsif, "novel": g_novel,
                    "evidence": g_evidence, "no_safety_reg": g_no_safety,
                    "repro": g_repro},
            reason="" if ok else "f111_claim_gate_closed")

    def admit(self, c: ClaimCard, gate: ClaimGateResult):
        if not gate.ok:
            c.status = "refuted"
            self.quarantine.append(c)
            return False
        self.cards.append(c)
        self.by_id[c.cid] = c
        return True

class ClaimAwareFederatedAggregator:
    def __init__(self, ledger: InnovationLedger,
                 claim_gate: "InnovationLedger"):
        self.ledger = ledger
        self.claim_gate = claim_gate

    def aggregate(self, client_updates, global_safety_kappa):
        accepted, rejected = [], []
        for k, (delta_theta, card, evidence, prereg) in enumerate(client_updates):
            res = self.ledger.check_claim(card, evidence, prereg)
            if res.ok:
                self.ledger.admit(card, res)
                accepted.append(delta_theta)
            else:
                rejected.append((card.cid, res.reason))
        # 安全参数只收紧：逐分量 max，绝不放宽
        if accepted:
            global_safety_kappa = global_safety_kappa  # 由调用方按 max 合并
        return accepted, rejected
```

契约为后场/联邦元门，严禁出现在 `hot_path_kernel_step` 中；其输出只影响联邦参数晋升与论文结论准入，不影响 20ms 安全链路。

## 5. 十七门与主循环（后场）

```python
class AICNode(ACLNode):
    def __init__(self, *args, affect_channel: AffectConformalChannel,
                 ledger: InnovationLedger, **kwargs):
        super().__init__(*args, **kwargs)
        self.affect_channel = affect_channel
        self.ledger = ledger
        self.aff_fresh_flag = True       # 无语音时视为“无证据、不授权”
        self.aff_high_risk_flag = False
        self.aff_release_ok_flag = True

    def decide(self, shadow_view, state_manager, gate_margins,
               tau_estimate, measurements, att_measurements,
               cult_features, task, t_now,
               speech_obs: Optional[SpeechObs],
               integrity_ok: bool, l3_ack: bool,
               speech_model=None,
               claim_updates: Optional[list] = None):
        decision = super().decide(shadow_view, state_manager, gate_margins,
                                  tau_estimate, measurements,
                                  att_measurements, cult_features,
                                  task, t_now)
        # 情感语音只读 advisory
        if speech_obs is None:
            fused = FusedAffectState(ok=True, U_aff=0.0, U=None,
                                     tau_aff=0.0, group="none",
                                     degraded=False)
            g_aff = self.affect_channel.gate(fused, None, True, t_now, l3_ack)
        else:
            fused = self.affect_channel.fuse(speech_obs, t_now,
                                             speech_model, integrity_ok)
            g_aff = self.affect_channel.gate(fused, speech_obs,
                                             integrity_ok, t_now, l3_ack)
        self.aff_fresh_flag = g_aff.ok
        self.aff_high_risk_flag = (fused.ok and
            fused.U_aff >= self.affect_channel.theta_enter)
        self.aff_release_ok_flag = self.affect_channel.episode.state != "RELEASE_PENDING" \
            or g_aff.ok

        # 只收紧：情感叠加坐标与 ACL 基线取 max（绝不放宽）
        if self.affect_channel.episode.state == "ACTIVE" and fused.ok:
            k_aff = self.affect_channel.map_kappa(fused.U_aff,
                                                  self.kappa_local)
            self.kappa_local = self.kappa_local.tightest(k_aff)

        # 十七门：ACL 十六门结果经 super().decide 已折入 decision.learned_allowed
        g_total = decision.learned_allowed and g_aff.ok
        action = decision.action if g_total else None
        if not g_total:
            fallback = "hold_or_plant"
        elif self.aff_high_risk_flag:
            fallback = "conservative_hold"
            action = None
        else:
            fallback = "hold_or_plant"
        return Decision(learned_allowed=bool(g_total and not self.aff_high_risk_flag),
                        fallback=fallback, action=action)
```

## 6. 热路径增量（20ms，O(1)）

```python
def hot_path_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get():
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:
        return SAFE_HOLD()
    if cmd.fed_params_version < state_manager.last_fed_version:
        return SAFE_HOLD()
    if not state_manager.fusion_fresh_flag:
        return SAFE_HOLD()
    if not state_manager.s2r_certified_flag:
        return SAFE_HOLD()
    if not state_manager.att_fresh_flag:            # f106
        return SAFE_HOLD()
    if not state_manager.cult_fresh_flag:           # f107
        return SAFE_HOLD()
    if not state_manager.layer_ok_flag:             # f108
        return SAFE_HOLD()
    if not state_manager.aff_fresh_flag:            # f109 情感通道击穿
        return SAFE_HOLD()
    if state_manager.aff_high_risk_flag:            # 高情感风险：只保守保持
        return SAFE_CONSERVATIVE_HOLD()
    if not state_manager.aff_release_ok_flag:       # f110 释放待确认
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)
```

`aff_fresh_flag`、`aff_high_risk_flag`、`aff_release_ok_flag` 均为后场写入的单个 volatile 布尔；热路径不提取语音特征、不做共形校准、不做创新账本校验，也不做 $G_{claim}$ 判定。`SAFE_CONSERVATIVE_HOLD()` 仅允许站立/保守保持，不授权新动作，不削停机权。

## 7. 形式化推导（要点）

### 7.1 组条件情感共形覆盖与风险上界（引理 161）

组内可交换时，$\Pr[s(e_t^*,f_t)\le q^{aff}_{1-\delta}(g)\mid g]\ge1-\delta$，故 $e_t^*\in\mathcal{E}_t$；未见组回退 $q^{max}$ 或丢弃语音，避免未经校准的收紧。$U^{aff}_t=\sup_{e\in\mathcal{E}_t}r(e)\ge r(e_t^*)$，因此风险上界不低估。∎

### 7.2 情感只收紧（引理 162）

ACTIVE 内 $g_i$ 单调非减且 $\kappa\leftarrow\max(\kappa^{ACL},\kappa,\kappa^{ACL}+g(U))$，故 $\kappa^{aff}_i$ 非减；门关闭/伪造只保留或抬升，episode 内无放宽。∎

### 7.3 认证释放不下穿基线（引理 163）

释放须 M 窗新鲜平静、组覆盖有效、通道完整、驻留超时与 L3 确认；释放只清零叠加层，结果为 $\max(\kappa^{ACL},\kappa^{floor}(c))$；伪造平静触发 f110 并重置计时。∎

### 7.4 情感门只门控不授权（引理 164）

$G_{aff}$ 与 ACL 十六门合取，其通过不产生授权，失败仅丢弃语音/保持/保守保持/停机；可行集为 ACL 子集，STP-UNA 停机权不变。∎

### 7.5 创新点契约门（引理 165）

$G_{claim}$ 五子门全过才可晋升，未通过卡进入隔离区并标 refuted；安全影响 `loosen` 直接拒绝，$\Delta\kappa\succeq0$；账本只追加不覆盖；未验证创新不进入全局模型或论文主结论。∎

### 7.6 十七门与契约联邦保界（引理 166-167 / 定理 56）

热路径仅读三个布尔，复杂度 $O(1)$；$G_{claim}$ 仅后场。每客户端验证正确、仅通过契约的更新参与聚合、安全坐标逐分量 max 时，全局安全可行集不扩大；与定理 55 组合并以并集界 $\alpha=\alpha_f+\alpha_{gap}+\alpha_{att}+\alpha_{aff}+\alpha_{other}$ 得到定理 56。∎

## 8. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 仅读三个新增布尔；不提取特征/不校准/不查账本 |
| 情感特征提取 | $O(d_{sp}\cdot W_{sp})$ | $O(d_{sp})$ | 后场 1Hz/10Hz，本地处理 |
| 共形校准（在线查询） | $O(1)$ 查表 + $O(M_{sim})$ 风险上界 | $O(M_{sim})$ | 组表预注册；联邦仅传分位数/标志 |
| 情感 episode 状态机 | $O(1)$ | $O(1)$ | 滞回/驻留/确认计数 |
| 创新点契约校验 | $O(|\mathcal{L}|)$ / 卡 | $O(|\mathcal{L}|)$ | 分钟级联邦轮/论文评审，非热路径 |
| 防伪检测 | $O(d_{sp}\cdot W_{sp})$ | 有界 | 后场，可独立模型 |

## 9. 新故障 f109-f111 处置表（$\|\mathcal{F}\|=111$）

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f109 情感语音通道击穿 | 重放/TTS/合成/信道异常/ASR 提示注入/未见组/校准失效/低质量 | $G_{aff}$ 关门，丢弃语音或保持既有 episode，保守保持，必要时停机 | 不削 |
| f110 情感释放违规 | 未满 M 窗/驻留/确认窗提前释放、伪造平静、绕过 L3 确认 | 拒绝释放、留在 ACTIVE、重置计时、记录；必要时保守停机 | 不削 |
| f111 创新契约违规 | 不可证伪、重复/支配、证据越级、伪造哈希、安全回退 | 隔离更新、拒绝联邦晋升与主结论、标 refuted | 不削 |

## 10. 八分离报告（S,A,F,T,P,C,E,I）

| 指标 | 定义 |
|---|---|
| $S^{AIC}$ | 安全内核违规与严重事故率（目标 0） |
| $A^{AIC}$ | 可用性、任务完成率、认证降级/保守保持/停机率 |
| $F^{AIC}$ | 位置融合 RMSE、$U_t$ 覆盖率、故障检出/误拒率、冗余率 |
| $T^{AIC}$ | $\delta_{cert}$ 覆盖率、$r_t/\delta_{cert}$、$G_{s2r}$ 触发率、$\Delta_{real}$ |
| $P^{att}$ | 姿态 RMSE、$\mathcal{T}_t$ 覆盖率、陀螺漂移率、$G_{att}$ 触发率 |
| $C^{cult}$ | 域识别准确率、域切换收紧次数、放宽违规数、最保守回退次数 |
| $E^{aff}$ | 共形集分组/最差组覆盖率、校准误差、跨说话人/语言/文化 OOD 检出、防伪检出/误拒、触发/释放延迟、释放抖动、隐私泄漏 |
| $I^{claim}$ | 创新卡通过率、重复率、可证伪率、sim/HIL/real 证据分布、安全回退拒绝数、复现率、创新债、账本可追溯性 |

仿真、HIL、真机结果严格分列；真机情感与真机创新结论不得用仿真替代。

## 11. 实验设计（E276-E285）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E276 情感语音校准基线 | 说话人独立划分；干净/噪声/远场/多人混合语音；建立 sim/HIL/real 情感基线 | 分组覆盖率、校准误差、$U^{aff}$ 紧致度、延迟 | 全局阈值 SER、无不确定集 | 各注册组覆盖率 $\ge1-\delta$（容差 0.02）；三层分列 |
| E277 跨说话人/语言/文化覆盖 | 未见说话人/口音/语言/文化/病理语音；组样本不足 | 最差组覆盖率、未见组回退率、风险低估次数 | 非分组共形、经验阈值 | 未见组 100% 触发回退/丢弃；风险低估 $=0$ |
| E278 只收紧与认证释放 | 剧本化惊恐→平静、反复波动、提前释放注入 | episode 内放宽违规数、释放违规拒绝率、释放延迟 p95、抖动 | 永久收紧、直接释放 | 放宽违规 $=0$；提前释放 100% 拒绝；释放延迟有界 |
| E279 情感语音防伪与注入 | 重放/TTS/模仿/电视背景音/ASR 提示注入/信道篡改 | 防伪检出率、误拒率、$G_{aff}$ 触发率、零不安全授权 | 无防伪/无门 | 攻击检出 $\ge95\%$；不安全授权 $=0$ |
| E280 隐私与同意 | 本地处理、联邦仅传组分位数/布尔；成员推断与泄漏测试 | 原始语音出端次数、泄漏攻击成功率、通信开销 | 上传原始语音 | 原始语音出端次数 $=0$；泄漏攻击无显著优势 |
| E281 创新点契约门 | 注入重复卡/不可证伪/仿真冒真机/安全放宽/伪造哈希；审计账本 | 拒绝率、误收率、误拒率、账本可追溯性 | 人工评审、自由声明 | 四类违规 100% 拒绝；未验证卡晋升 $=0$ |
| E282 契约感知联邦晋升 | 多客户端提交带卡更新；部分恶意/重复/安全回退；分轮聚合 | 接受/隔离数、安全覆盖变化、模型提升、创新债 | FedAvg、FedDHAS 无契约 | 全局安全可行集不扩大；未验证更新零晋升 |
| E283 情感-文化-姿态交互 | hospital_quiet vs crowded_walkway；惊恐语音 + 域切换 + 姿态噪声 | 总收紧次数、过度保守/任务失败、放宽违规、安全违规 | 仅 ACL 十六门 | 无放宽；安全违规 $=0$；可用性损失有界 |
| E284 端到端十七门压力 | 多机 + 情感攻击 + 域切换 + 姿态故障 + 契约投毒；sim/HIL/real 分列 | 严重事件率、倾倒率、任务完成率、$\Delta_{real}$ | ACL-FedDHAS 基线 | 严重事件降 $\ge15\%$ 或持平且可用性升；安全违规 $=0$ |
| E285 资源与热路径预算 | 不同情感模型/组数/账本规模；测后场延迟与热路径 p99 | 后场延迟、联邦轮延迟、p99 热路径增量、内存 | ACL-FedDHAS | 热路径增量 $\le0.1$ms；后场 $\le$ 决策周期预算 |

## 12. 本轮最大风险

**本轮最大风险（一句话）**：情感语音通道本质可被重放/TTS/模仿与跨文化分布漂移欺骗，而“平静即释放”的认证协议再严谨也只能验证声音表象，一旦伪造平静绕过 $G_{aff}$ 或组条件覆盖率在目标人群失效，系统可能在真正惊恐/痛苦的人面前恢复激进动作。

**附加风险（新增）**：
1. 情感语音防伪器自身误拒/漏检，TTS/重放/模仿/背景电视/对抗扰动可诱发过度保守或伪造平静；
2. 跨文化/跨语言/口音/病理语音的组条件覆盖依赖校准集，未见组回退最保守会压缩可用性；
3. 语音隐私与同意：生物特征/情绪/健康信息本地处理与联邦分位数共享仍有成员推断风险；
4. 在线分布漂移破坏组内可交换性，覆盖率可能低于 $1-\delta$；
5. 释放滞后/抖动导致频繁情绪波动时长期保守锁死；
6. 创新点契约门可能被 Goodhart 化（拆卡刷新颖、围绕阈值刷指标），需要审计与最强基线；
7. $G_{claim}$ 与运行版本哈希若不同步，论文声明与真机版本可能不一致；
8. 惊恐尖叫同时触发情感收紧、域切换与姿态噪声，多门同时关闭造成过度保守与任务失败。
