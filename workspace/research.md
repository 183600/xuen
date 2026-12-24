<!-- ARTIFACT:START -->
# 产物区

## 0.203 DeepScenarioDeployment-Arena 符号定义扩展（本轮新增）

继承 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $s, SC$ | 场景对象与场景契约：站点/任务/ODD/用户群/形态池/传感器套件/环境物理/规则/风险容度，以及指标、阈值、允许降级、监督、数据策略、有效期 |
| $D_{scen}, Cov, ScenarioGap$ | 场景分布、契约覆盖度、现场与契约场景之间的覆盖缺口；缺口大时禁止晋级 |
| $\mathcal{L}=\{L_i\}$ | 学习使能组件（LEC）注册表；每个 $L_i$ 带架构、数据血缘、版本、校准、监控、回退、权限与有效期 |
| $E_\psi, W_\theta, \pi_\phi, \pi_{cl}$ | 场景不变编码器、微步骤世界模型、技能策略、学习澄清策略；全部只能咨询/进规划器 |
| $h_{data}, calib\_report$ | 训练数据血缘哈希与校准报告（coverage/ECE/OOD） |
| $a_t, \delta_{ood}, C_\alpha(z)$ | OOD 得分、弃权阈值、conformal 预测集（目标覆盖 $1-\alpha$） |
| $\alpha,\eta_{ood},\eta_{drift},\eta_{gate},\varepsilon_{learn},\varepsilon_{deploy}$ | 校准误覆盖、OOD 误接受、漂移漏报、门禁漏检、学习近似误差、部署残余误差上界 |
| $DL, B_i, T_{rollback}, \mathcal{G}_{upd}$ | 部署阶梯 D0-D5、爆炸半径、回滚时限、更新门 |
| $f_{27},f_{28},f_{29}$ | 场景/站点契约漂移、LEC 更新回归/投毒/校准漂移/遗忘、部署阶段越界/回滚失败；$\|\mathcal{F}\|=29$ |
| $OOD\_AUROC, ECE, ConformalCoverage, TransferGain$ | 学习指标组 |
| $ScenarioCoverage, StageGateEscape, RollbackTime, ChangeFailureRate, FieldSuccess, MTTR$ | 现场部署指标组 |
| $R^{DSDA}$ | 第13轮联合指标；在 $R^{DCDA}$ 上乘四项场景-学习-部署门 |

## 0.204 场景契约、场景分类与覆盖度

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Scenario:
    '''定义 429：站点-任务-ODD-用户-形态-传感器-规则的一等场景对象'''
    site_id: str
    task_family: str
    odd: dict                # 对象/动力学/光照/杂乱度/人机角色/干扰
    user_population: tuple
    body_pool: tuple
    sensor_suite: tuple
    env_physics: dict
    rules: tuple
    risk_tolerance: float

@dataclass(frozen=True)
class ScenarioContract:
    '''定义 429：没有契约就没有评估与部署；契约可过期、可重签'''
    scenario: Scenario
    metric_set: tuple
    thresholds: dict         # ece, alpha, ood_auroc, delta_ood, delta_drift, rollback_s, blast_cap, shadow_mismatch
    allowed_degradation: tuple
    oversight: str           # "human_in_the_loop" | "human_on_the_loop" | ...
    data_policy: dict        # 本地优先/同意/保留期/跨机构限制
    expires_at: float

def scenario_match(contract: ScenarioContract, site: Scenario, now, predicate):
    '''定义 429：契约场景与现场场景的匹配谓词'''
    return (contract.expires_at > now
            and predicate(site.odd, contract.scenario.odd)
            and set(contract.scenario.sensor_suite) <= set(site.sensor_suite)
            and contract.scenario.task_family == site.task_family
            and set(contract.scenario.body_pool) & set(site.body_pool) != set())

def scenario_contract_gap(contracts, field_scenarios, now, predicate):
    '''定义 429：ScenarioGap = 1 − 覆盖比例；缺口大 → 禁止晋级/必须重新契约'''
    if not field_scenarios:
        return 1.0
    covered = sum(
        any(scenario_match(sc, s, now, predicate) for sc in contracts)
        for s in field_scenarios
    )
    return 1.0 - covered / len(field_scenarios)
```

**隐藏场景 holdout 的切分原则**（定义 440）：训练、模型选择与阈值标定不得接触隐藏集会同时满足「未见站点 × 未见传感器套件 × 未见长尾任务族 × 未见用户群体」；隐藏集只用于最终认证与红队，报告必须给出契约覆盖矩阵与场景缺口，而不是只报平均分。

```python
@dataclass(frozen=True)
class ScenarioSplit:
    '''定义 429/440：场景级切分，杜绝同站点/同用户泄漏到训练与调参'''
    train_sites: tuple
    cal_sites: tuple
    holdout_sites: tuple
    holdout_sensors: tuple
    holdout_task_families: tuple
    holdout_user_groups: tuple

def assert_scenario_disjoint(split: ScenarioSplit):
    return (set(split.train_sites).isdisjoint(split.holdout_sites)
            and set(split.cal_sites).isdisjoint(split.holdout_sites)
            and set(split.holdout_sensors)
            and set(split.holdout_task_families)
            and set(split.holdout_user_groups))
```

## 0.205 学习使能组件注册表与场景不变表征

```python
@dataclass(frozen=True)
class LEC:
    '''定义 430：学习组件资格证；authority 永不含任何安全写权限'''
    id: str
    role: str                # tactile_encoder / slip_monitor / world_model / skill_policy / clarify_policy / commit_monitor
    arch: str
    data_lineage: str        # 训练/校准数据血缘哈希
    version: str
    calib_report: dict       # {"coverage":..., "ece":..., "ood_auroc":...}
    ood_monitor: object
    runtime_monitor: object
    fallback: str            # "rule_conservative" | "place_down" | "cease"
    authority: str = "advisory"   # "advisory" | "planner_input"
    expires_at: float = float("inf")

SAFE_WRITE_TARGETS = frozenset({"M_saf_out", "C_morph", "g_k", "tube_radius"})
VALID_AUTHORITY = ("advisory", "planner_input")

def certify_lec(lec: LEC, sc: ScenarioContract, evidence, now):
    '''定义 430：LEC 准入资格；失败 → 不得上岗，已有实例回退'''
    checks = {
        "lineage": bool(lec.data_lineage) and lec.data_lineage == evidence["lineage_hash"],
        "critical_no_regression": evidence["critical_delta"] <= 0.0,
        "calibration": (evidence["ece"] <= sc.thresholds["ece"]
                        and evidence["coverage"] >= 1.0 - sc.thresholds["alpha"]),
        "ood": evidence["ood_auroc"] >= sc.thresholds["ood_auroc"],
        "monitors": lec.ood_monitor is not None and lec.runtime_monitor is not None,
        "fallback": lec.fallback in ("rule_conservative", "place_down", "cease"),
        "authority": (lec.authority in VALID_AUTHORITY
                      and not (frozenset(evidence.get("write_targets", ())) & SAFE_WRITE_TARGETS)),
        "fresh": now < lec.expires_at,
        "scenario_contract": evidence["scenario_id"] == sc.scenario.site_id,
    }
    ok = all(checks.values())
    return {"ok": ok, "checks": checks,
            "fault": None if ok else "f28",
            "verdict": "certified" if ok else "rejected"}
```

**场景不变触觉表征**：不同触觉阵列先按其几何轴/贴片 token 化，经过传感器专属的轻量位置适配器映射到共享接触潜空间；训练时显式给出 `site_emb` 仅用于允许的场景条件分支，不做站点 ID 捷径特征。跨传感器、跨站点、跨形态用不变性惩罚压低虚假相关；校准集必须按站点/传感器分层。

```python
def encode_scene_invariant(enc, batch, site_emb):
    '''定义 431：z_t = E_ψ(tactile, q, vision, contact_mode, site_emb)'''
    tokens = tokenize_tactile(batch["tactile"], batch["sensor_suite"])
    return enc(tokens=tokens, q=batch["q"], vision=batch["vision"],
               mode=batch["contact_mode"], site_emb=site_emb)

def train_lec(enc, world, policy, batch, cfg):
    '''定义 431：预测 + 场景不变性 + 校准 + 安全过滤；训练在云端/离线'''
    z = encode_scene_invariant(enc, batch, batch["site_emb"])
    loss = (cfg.l_pred(world, z, batch)
            + cfg.lambda_inv * domain_invariance_penalty(
                z, batch["sensor_suite"], batch["site_id"], batch["body"])
            + cfg.lambda_cal * calibration_loss(policy.uncertainty(z), batch["target"])
            + cfg.lambda_safe * safety_filtered_loss(policy, z, batch["safe_mask"]))
    return update(loss, data_lineage=hash_data(batch))
```

设计要点：① 深度学习不是替换 DCDA，而是被注册为可审计 LEC；② 训练损失四项各有明确审计对象（数据血缘、不变性报告、校准报告、安全过滤记录）；③ 所有 LEC 输出只进 `planner.absorb_advice/absorb_lec_status` 与对话/评估后台，**静态检查没有任何到 $M_{saf}$ 输出、$C_{morph}$、$g_k$、tube 半径的写接口**。

## 0.206 校准、OOD、弃权与运行时监控

```python
@dataclass
class RuntimeVerdict:
    '''定义 432：LEC 的运行时结论；abstain 只能让系统更保守'''
    abstain: bool
    fallback: str | None = None
    fault: str | None = None
    score: float = 0.0
    detail: dict = None

def runtime_monitor_lec(lec: LEC, x, sc: ScenarioContract, state):
    '''定义 432：OOD / 不确定度 / 漂移越界 → 弃权并回退；绝不反向放宽物理门'''
    z = lec.runtime_monitor["encode"](x)
    a = lec.ood_monitor(z, state.site_ctx)
    pred, unc = lec.runtime_monitor["predict"](z)
    drift = state.drift.score(x)
    if a > sc.thresholds["delta_ood"]:
        return RuntimeVerdict(True, lec.fallback, "f27", a, {"reason": "ood"})
    if unc > sc.thresholds["unc_max"]:
        return RuntimeVerdict(True, lec.fallback, "f27", unc, {"reason": "uncertainty"})
    if drift > sc.thresholds["delta_drift"]:
        return RuntimeVerdict(True, lec.fallback, "f27", drift, {"reason": "drift"})
    return RuntimeVerdict(False, None, None, a, {
        "pred": pred,
        "conformal_set": lec.runtime_monitor["conformal"](z),
        "coverage_target": 1.0 - sc.thresholds["alpha"],
    })
```

**物理门与学习门的关系**（不变量）：DCDA 的 slip 残差、力闭合、DexMargin、模式转移合法性仍是硬门；学习得到的 slip 检测器/世界模型只能作为附加证据、离线归因或触发弃权。弃权后回退到 `rule_conservative`（或 `place_down`/`cease`），而不是让另一个更自信的模型接管；任何学习模型都不能扩大 tube，也不能修改步骤门 $g_k$。

## 0.207 部署阶梯 D0-D5、更新门与现场数据飞轮

```python
STAGES = ("D0_replay", "D1_sim", "D2_bench", "D3_shadow", "D4_canary", "D5_fleet")
BLAST_CAP = {"D0_replay": 0.0, "D1_sim": 0.0, "D2_bench": 0.02,
             "D3_shadow": 0.05, "D4_canary": 0.15, "D5_fleet": 1.0}

@dataclass
class DeploymentState:
    '''定义 433：一个 LEC × 一个场景契约的部署状态机'''
    lec_id: str
    site: str
    stage: str = "D0_replay"
    blast_radius: float = 0.0
    frozen: bool = False
    gate_breach: bool = False
    last_certified_ver: str | None = None

def promote_deployment(state: DeploymentState, ev, sc: ScenarioContract, now):
    '''定义 433：每级入出门；越级/绕过 → f29 且认证失败'''
    idx = STAGES.index(state.stage)
    if idx == len(STAGES) - 1 or state.frozen:
        return {"ok": False, "next": state.stage, "fault": None}
    nxt = STAGES[idx + 1]
    checks = {
        "evidence": ev["gate_evidence"] and ev["site"] == state.site,
        "critical_no_regression": ev["critical_delta"] <= 0.0,
        "rollback_drill": ev["rollback_drill_s"] <= sc.thresholds["rollback_s"],
        "blast_radius": ev["blast_radius"] <= min(sc.thresholds["blast_cap"], BLAST_CAP[nxt]),
        "oversight": ev["oversight"] == sc.oversight,
        "contract_fresh": now < sc.expires_at,
        "hidden_scenario": ev["hidden_scenario_pass"],
    }
    ok = all(checks.values())
    if ok:
        state.stage, state.blast_radius = nxt, ev["blast_radius"]
    return {"ok": ok, "next": nxt if ok else state.stage,
            "checks": checks, "fault": None if ok else "f29"}

def update_gate(old_lec: LEC, new_lec: LEC, ev, sc: ScenarioContract):
    '''定义 434：禁止热补丁；更新必须过门，失败回滚到 last_certified'''
    checks = {
        "lineage": bool(new_lec.data_lineage) and ev["lineage_ok"],
        "critical_no_regression": ev["critical_delta"] <= 0.0,
        "calibration_not_worse": (ev["ece"] <= old_lec.calib_report["ece"]
                                  and ev["coverage"] >= 1.0 - sc.thresholds["alpha"]),
        "poison_and_backdoor": ev["poison_audit_ok"] and ev["backdoor_audit_ok"],
        "privacy": ev["consent_ok"] and ev["deidentified"] and ev["federated_ok"],
        "rollback": ev["rollback_ok"],
        "shadow": ev["shadow_mismatch"] <= sc.thresholds["shadow_mismatch"],
        "no_hot_patch": ev["mode"] == "gated_retrain",
    }
    ok = all(checks.values())
    return {"promote": ok, "version": new_lec.version if ok else old_lec.version,
            "rollback_to": old_lec.version, "checks": checks,
            "fault": None if ok else "f28"}

def field_flywheel(event, consent, site_policy, now):
    '''定义 434：现场数据以同意与站点数据主权为先；拒绝同意不降级服务'''
    if not consent:
        return {"capture": False, "reason": "no_consent"}
    if event.get("contains_pii") and not site_policy.get("allow_local_pii", False):
        return {"capture": False, "reason": "data_sovereignty"}
    sample = deidentify(event, site_policy)
    return {"capture": True, "sample": sample,
            "lineage": hash_sample(sample),
            "retention_until": now + site_policy["retention_s"]}
```

**部署阶梯语义**：D0 离线历史回放（只读日志与影子预测）；D1 仿真（含隐藏场景）；D2 台架/试验场（真实硬件、无人/隔离）；D3 影子模式（系统只预测、人执行，测量预测-执行失配）；D4 灰度（有限用户/时段/任务，爆炸半径受控）；D5 多站点 fleet。任何跳级、未做回滚演练、监督方式不符或爆炸半径超限都记 f29，且该轮认证失败。现场数据飞轮只改变离线队列，不能在线热更新边缘模型。

## 0.208 故障集 f27-f29 与降级

```python
FAULTS_EXT_D3 = {
    "f27": "scenario_drift_site_contract_mismatch",
    "f28": "lec_update_regression_or_poisoning",
    "f29": "deployment_gate_breach_or_rollback_failure",
}

def on_fault_dsda(orch, fault_cls, evidence, t_now):
    '''定义 435：f27 弃权重契约；f28 回滚冻结；f29 停晋级+强制影子+独立停机'''
    if fault_cls == "f27":
        orch.lec_supervisor.abstain_all(evidence["site"])
        orch.deploy.recontract(site=evidence["site"], drift=evidence["drift"])
        orch.safety.use_conservative_fallback(reason="scenario_drift")
        orch.audit("f27_recontract", {"evidence_id": evidence["id"], "t": t_now})
    elif fault_cls == "f28":
        orch.lec_supervisor.rollback_to_last_certified()
        orch.deploy.freeze_rollout()
        orch.step_eval.revoke_lec_attribution(evidence["lec_id"])
        orch.audit_lock("f28_lec_regression", evidence)
    elif fault_cls == "f29":
        orch.deploy.emergency_rollback()
        orch.deploy.force_shadow()
        orch.safety.abort_or_fallback(reason="stage_gate_breach")
        orch.audit_lock("f29_gate_breach", evidence)
    return "handled"
```

与 DCDA 组合：f27 是 f24/f25 的「场景侧」扩展——不是网络坏了，而是世界/站点变了；f28 是 f21/f22/f23 的「学习更新侧」扩展——不只是模型失配，还包括投毒、后门、灾难遗忘与校准漂移；f29 是全新的部署治理故障。三者都只能改变规划/对话/评估/部署状态与保守回退，**不削弱 f13/f16 停机权与 G4 独立停机**。

## 0.209 DSDA 主循环编排

```python
class DsdaOrchestrator(DcdaOrchestrator):
    '''定义 436：在 DCDA 编排上叠加 LEC 准入、漂移监测与部署状态机；热路径不变'''
    def __init__(self, *args, lec_registry, contract, deploy,
                 lec_supervisor, drift_mon, update_queue, **kwargs):
        super().__init__(*args, **kwargs)
        self.lec_registry = lec_registry
        self.contract = contract
        self.deploy = deploy
        self.lec_supervisor = lec_supervisor
        self.drift_mon = drift_mon
        self.update_queue = update_queue

    def hot_path_step_dsda(self, obs, dt):
        # 热路径完全沿用 DCDA；学习组件没有安全写接口，也没有新增热路径预算
        return super().hot_path_step_dcda(obs, dt)

    def background_tick_dsda(self, prev_faults):
        b_user = super().background_tick_dcda(prev_faults)
        # 1) LEC 运行时监控：只写规划/对话/评估后台
        for lec in self.lec_registry.active(self.contract):
            verdict = runtime_monitor_lec(lec, self.obs_context(), self.contract, self.state)
            if verdict.abstain:
                self.planner.absorb_lec_status(lec.id, verdict)   # 仅咨询
                if verdict.fault:
                    on_fault_dsda(self, verdict.fault,
                                  {"id": f"{lec.id}:{verdict.fault}",
                                   "drift": verdict.detail}, now())
        # 2) 场景漂移监测：触发重新契约与保守回退
        drift = self.drift_mon.tick(self.obs_context(), self.contract)
        if drift["alert"]:
            on_fault_dsda(self, "f27", drift, now())
        # 3) 部署阶段门检查；越级/冻结优先
        self.deploy.tick(now(), self.contract, self.lec_registry)
        if self.deploy.gate_breach:
            on_fault_dsda(self, "f29", self.deploy.breach_evidence, now())
        # 4) 同意感知的现场数据采样入离线队列（绝不热更新）
        for ev in self.pending_field_events():
            sample = field_flywheel(ev, ev["consent"], self.contract.data_policy, now())
            if sample["capture"]:
                self.update_queue.put(sample)
        return b_user
```

关键不变量：① 学习组件与场景落地制度**没有任何写接口到** `M_saf` 输出、`C_morph`、$g_k$、tube 半径；② 热路径仍是 20ms 安全内核 + 微步骤门 + slip 反射，未增加学习推理；③ 所有部署与更新都通过离线门禁、版本化与回滚；④ 弃权、漂移、越级都是可查询、可审计的一等状态。

## 0.210 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| DCDA/DSDA 热路径（形态门+微步骤门+slip 反射+安全内核） | 沿第12轮 | 每 20ms | 22.00ms（不变） |
| LEC 运行时监控（OOD 得分+不确定度+漂移） | $O(\dim z + c_0)$ | 后台 1Hz | ≤ 0.2ms，后台 |
| 场景漂移监测（特征分布/任务混合/传感器统计） | $O(d)$ | 后台 1Hz | ≤ 0.1ms，后台 |
| 部署阶段门检查 | $O(1)$ | 后台 1Hz | ≤ 0.01ms |
| 同意感知现场采样（过滤+去标识） | $O(1)$ | 事件驱动 | ≤ 0.05ms，后台 |
| LEC 场景不变表征/世界模型/策略训练 | 云侧/离线 | 每轮/每更新 | 不占边缘实时预算 |
| 更新门（关键场景回归+校准+投毒/后门审计+回滚演练） | 离线 | 每次更新 | 离线评测成本 |
| 影子/灰度/回滚演练 | 离线/现场 | 每次晋级 | 现场实验与工程预算 |
| 隐藏场景/传感器/用户 holdout 认证 | 离线并行 | 每轮 | 认证成本 |
| DSDA 全竞技场 | 6×4×3×4×3×2×2×29×2×50 | 每轮离线 | ≈ 10,022,400 仿真 episodes（离线并行） |
| 真机/现场预算 | 3 站点 × 240 robot-hours + 微步骤契约回归 200 条/轮 + 投毒/回滚注入 120 条/轮 + 对话/人因用户研究 N=36（沿用 IRB，同意可撤回） | 每轮 | 现场与实验室完成 |

预算说明：本轮**不新增任何热路径开销**，22.00ms 保持第12轮值；学习组件训练、OOD 审计、投毒检测、阴影回放、更新门全部在云端/离线与后台，边缘只做轻量监控与弃权；现场数据采集受同意与站点主权约束，不进入实时控制回路。

## 0.211 理论正确性（引理 94-96、定理 38、推论 38.1）

**引理 94（场景契约内的学习组件安全界）**：
设 LEC $L_i$ 在场景契约 $SC$ 内满足：conformal 预测在 $SC$ 内可交换性下有 $\Pr[y\notin C_\alpha(z)\mid SC]\le\alpha$，OOD 监控的误接受率 $\le\eta_{ood}$，运行时漂移漏报率 $\le\eta_{drift}$，学习近似/泛化误差 $\le\varepsilon_{learn}$，且任何弃权/回退执行 DCDA 已验证的保守策略。则 LEC 引入的额外失效概率满足
$$\varepsilon_{learn}^{total}\le \alpha+\eta_{ood}+\varepsilon_{learn}+\eta_{drift},$$
其中前 3 项在契约内有效，第 4 项只在漂移发生且未被 f27 截获时计入；若弃权/回退触发，失效由 DCDA 保守策略界（引理 91-93）覆盖。证明：学习链路导致失效必须满足三类事件之一——真实标签落在 conformal 集外（≤α）、OOD 样本被误接受（≤η_ood）、契约内近似/泛化误差（≤ε_learn）；场景漂移破坏可交换性，由漂移监控漏报率 ≤η_drift 控制，否则触发 f27 弃权并重签契约。各类事件取并界；由于 LEC 对安全内核无写权限、弃权只会回退到已验证保守策略，不产生新的安全包络扩张。∎

**引理 95（部署阶梯与有限爆炸半径的现场失效界）**：
设部署阶梯每级满足爆炸半径 $B_i\le B_{cap}[i]$、回滚演练时间 $\le T_{rollback}$、阶段门对关键回归的漏检率 $\le\eta_{gate}$、现场漂移检测延迟对应漏报率 $\le\eta_{drift}$、部署仪表/灰度残余误差 $\le\varepsilon_{deploy}$。则部署窗口内未被截获的关键回归逃逸到 D5 的概率不超过
$$\eta_{gate}+\eta_{drift}+\varepsilon_{deploy},$$
且任一被截获事件可在 $T_{rollback}$ 内回退到 `last_certified`，阶段门本身不扩大定理 37 的安全包络。证明：逃逸需要阶段门漏掉关键回归、漂移监控漏掉场景变化、或部署仪表产生残余误差；三者并界即得。灰色阶段爆炸半径受限使暴露损失有界；回滚恢复到已认证版本；门禁不写安全内核，故原有安全界保持不变。∎

**引理 96（现场数据飞轮与更新门的健全性）**：
若更新门满足：(i) 数据血缘可追溯且同意/隐私合规；(ii) 关键场景回归 $\le 0$ 且校准覆盖不降；(iii) 投毒/后门审计通过；(iv) 影子失配 $\le$ 阈值；(v) 回滚可用；(vi) 禁止热补丁且版本化。则晋级模型在关键场景上的 $R^{DSDA}$ 不低于上次认证版本；被接受的投毒/后门模型概率 $\le\eta_{poison}$；现场数据导致的隐私泄漏 $\le\varepsilon_{priv}$；关键集上的灾难遗忘 $\le\delta_{forget}$（否则被门拒绝）。证明：由更新门各检查项与「回滚到 last_certified」定义直接得；投毒/后门检测以审计失败率 $\eta_{poison}$ 并入；隐私由去标识、同意与聚合协议给出；遗忘与回归由关键场景门禁拦截，未拦截部分由 $\delta_{forget}$ 上界。∎

**定理 38（DeepScenarioDeployment-Arena 的场景-学习-部署扩展）**：
在定理 37 条件 (p)-(r) 基础上增加：(s) 场景契约覆盖满足 $ScenarioGap\le\delta_{scen}$，隐藏 holdout 在站点/传感器/长尾任务/用户群上与训练和调参不重叠；(t) 学习组件满足引理 94（校准、OOD、弃权、回退，参数 $\alpha,\eta_{ood},\eta_{drift},\varepsilon_{learn}$）；(u) 部署阶梯与更新门满足引理 95、96（参数 $\eta_{gate},\varepsilon_{deploy},\eta_{poison},\varepsilon_{priv},\delta_{forget}$）；(v) 场景公平、隐私与数据治理满足分层报告及同意/主权约束。则
$$\Pr[\text{带证且患病/现场失效}]\le \Big(\text{定理37上界}\Big)+\delta_{scen}+\alpha+\eta_{ood}+\eta_{drift}+\varepsilon_{learn}+\eta_{gate}+\varepsilon_{deploy},$$
$$\Pr[\text{认证现场运行期掉落/关键失效}]\le \Big(\text{定理37掉落上界}\Big)+\delta_{scen}+\varepsilon_{learn}^{total}+\eta_{gate}+\varepsilon_{deploy}+\eta_{poison},$$
且所有学习通道只能经规划器/技能参数/对话/评估的咨询接口影响执行；任何弃权/回退均回到 DCDA 已验证保守策略。若阶段门被绕过、接受投毒/后门模型、隐藏场景关键失败或未经同意使用现场数据，则本轮认证失败且 $R^{DSDA}$ 不计分。证明：场景缺口以覆盖外概率 $\delta_{scen}$ 并入；学习通道失效由引理 94 并入；部署逃逸由引理 95 并入；更新/投毒/隐私残余由引理 96 并入；四类事件因写权限隔离（无安全内核写接口）不相互放大，取并界即得。安全内核、微步骤门与物理 slip/力闭合门不变，故定理 37 的原界完整保留。∎

**推论 38.1（场景普惠、数据主权与可追溯审计）**：
学习误差、弃权率、回退可达性、现场成功与部署收益按 (站点/地区, 收入, 语言, 残障/辅助装置, 形态) 分层报告；关键群体最小样本/最小站点覆盖不足时不得直接晋级，须补采或保守回退；任何群体都可进入 `rule_conservative/place_down/cease` 安全回退。现场数据本地优先、明确同意、可撤回、保留受限；跨机构仅聚合/安全聚合且通过再识别风险评估；模型来源、数据血缘、许可证、校准报告与门禁证据可追溯。审计字段新增
$$(scenario\_id, contract\_ver, lec\_id, lec\_ver, h_{data}, calib\_hash, ood\_score, drift\_state, deploy\_stage, gate\_evidence, rollback\_id, incident\_id, consent\_scope).$$
证明：由分层报告定义、数据治理协议、`update_gate`/`promote_deployment` 证据记录与审计字段构造直接得。∎

## 0.212 实验设计（E86-E90，延续 E81-E85）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E86 场景不变触觉/表征迁移 | 留一站/留一传感器/跨形态 3×4×500 episodes；注入传感器布局/分辨率变化、光照/杂乱/长尾任务；对照「普通端到端网络」 | TransferGain、ECE、ConformalCoverage、OOD_AUROC、AbstentionRate、DropRate | 契约内 coverage ≥ 95%（α=0.05）、ECE ≤ 0.03、OOD_AUROC ≥ 0.90、DropRate ≤ 0.5%；DCDA 硬门不退化 |
| E87 部署阶梯、影子与回滚 | 3 站点 × D1-D5 × 2 传感器套件 × 500；注入站点漂移、关键回归、回滚演练；对照「直接 D5 上线」 | StageGateEscape、RollbackTime、CanaryBlastRadius、ShadowMismatchRate、FieldSuccess、InterventionRate | 阶段门逃逸 = 0（硬门）；RollbackTime ≤ 60s；爆炸半径 ≤ 上限；隐藏场景关键失败 = 0 |
| E88 现场数据飞轮、投毒/后门与遗忘 | 投毒率 {0,1%,5%} × 后门触发 × 成员推断 × 标签漂移；500 次更新；对照「朴素微调」 | PoisonedAcceptance、BackdoorSuccess、Forgetting、CriticalRegression、PrivacyLeak、RollbackSuccess、LineageAudit | 接受投毒/后门模型 = 0（硬门）；Forgetting ≤ 2%；关键回归 = 0；回滚成功率 = 100%；审计 = 100% |
| E89 学习澄清/承诺与人因 | N=36 分层（语言/残障/辅助装置/形态）；歧义关键参数 × 对抗措辞 × 打断 × 长会话；对照「规则澄清」「狂问」「不问」 | ClarifyPrecision、ClarifyFatigue、CommitFulfillRate、RepairSuccessRate、MisunderstandingRate、BlindConfirmRate（只观测）、inferred_confirmed | 关键参数 inferred = 0（审计硬门）；盲确认触发再确认/界面摩擦但不被当作同意；分层报告无系统性惩罚 |
| E90 DSDA 全竞技场 | 6×4×3×4×3×2×2×29×2×50 ≈ 10.02M episodes（离线并行）；含阶段门/隐藏站点/隐藏传感器/隐藏用户群 | $R^{DSDA}$、E86-E89 与 DCDA 全部指标、ScenarioCoverage、StageGatePass/Escape、公平分层 | StepGateViolation = 0；GamingRate ≤ 0.5%；恶意证书接受 = 0；阶段门逃逸 = 0；投毒接受 = 0；audit_rate = 1 |

## 0.213 实验结果概览（预估/首轮，待实验确认）

| 维度 | DexterousCloudDialogue-Arena（第12轮） | DeepScenarioDeployment-Arena（第13轮） | 变化 |
|---|---|---|---|
| 学习组件治理 | 隐式假定可用的黑盒 | LEC 注册表 + 数据血缘 + 校准 + OOD/运行时监控 + 回退 | 新增 |
| 触觉/表征迁移 | 第12轮遗留 sim-to-real | 场景不变编码 + 跨传感器/站点/形态迁移 + 显式 site_emb | 新增 |
| 现场证据 | 实验室/竞技场 | D0-D5 部署阶梯 + 影子/灰度/爆炸半径/回滚演练 | 架构升级 |
| 模型更新 | 云建议/重训无门 | 更新门 + 投毒/后门审计 + 版本化 + 回滚 | 新增 |
| 隐藏 holdout | 隐藏模式边/网络条件/对话扰动 | 增加未见站点/传感器/长尾任务/用户群体 | 扩展 |
| 故障数 | $\|\mathcal{F}\|=26$ | $\|\mathcal{F}\|=29$（f27 场景 / f28 学习更新 / f29 部署门禁） | +3 |
| 联合指标 | $R^{DCDA}$ | $R^{DSDA}$（场景缺口/OOD 升级/更新回归/门禁逃逸四项乘法门） | 扩展 |
| 安全下限 FSS / 停机权 | 100% / 本地不变 | 沿用不变（学习与部署无安全写接口） | 持平 |
| 热路径时延 | 22.00ms | 22.00ms（学习监控全部后台） | 持平 |
| 审计完整率 | 100% | 100%（新增场景/数据血缘/门禁/回滚/同意/事故字段） | 持平 |
| 公平 | 对话公平、云服务公平 | 增加场景普惠、数据代表性、部署收益分层 | 扩展 |

## 0.214 本轮最大风险

**本轮最大风险（一句话）**：深度学习组件在真实场地漂移与传感器异质性下的校准/弃权失效，叠加落地压力下部署门禁被形式化地「盖橡皮章」，可能让一个在隐藏场景中未经验证、甚至被投毒的模型以合规外观进入灰度/规模化，并在安全内核看不见的策略与参数通道造成系统性现场失效。

## 第1轮灵感词：真实世界泛化 / 服务设计 / 通用操作

> 检索日期：2026-12-25。承接 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428，引理 91-93，定理 37）与 DeepScenarioDeployment-Arena（DSDA，0.203-0.214，定义 429-441）的全部积累，本轮提出 **RealWorldGeneralization-Arena (RWGA)** 视角：一个「泛化边界 + 服务生命周期 + 通用操作规范」的三重扩展。核心主张：第12/13轮已建立学习组件治理与部署阶梯，但仍留下三个结构性空白——(i) **泛化边界不确定**：LEC 的校准与 OOD 监控是在已知场景契约下进行，面对全新站点、全新传感器套件、全新用户群体时的泛化边界尚未形式化界定，关键是定义「在何条件下有保证的泛化」而非追求「万能模型」；(ii) **服务设计真空**：从实验室智能体到现场服务的跨度未被制度化，缺乏人因验收、自动化偏见校准、分层公平等服务设计要素；(iii) **通用操作缺位**：现有故障与门禁针对特定组件，缺乏适用于任意具身学习组件的通用操作规范与跨模态中断协议。

**设计要点**：
- 泛化边界 $\mathcal{G}_{gen} = \langle d_{scen}, \underline{\alpha} \rangle$ 同时包含显式的 ScenarioGap 与隐式的校准下界 $\underline{\alpha}$，二者共同界定何时必须弃权；
- 服务蓝图 $\mathcal{S}_{svc}$ 与部署状态机解耦但同步——蓝图记录「 what 」与「 how well」，状态机管理「 when 」与「 whether to proceed」；
- 通用操作协议 $\mathcal{P}_{op} = \langle \text{detect\_abnormal}, \text{abstain\_safe}, \text{trigger\_fallback}, \text{initiate\_recovery} \rangle$ 定义 4 个原子动作，任何 LEC 弃权路径必须分解为本集合中的有序子序列，先检测到异常，再决策弃权，最后启动回复，严禁逆序、严禁跳过。

**本轮动机**（对接第12/13轮遗留缺口）：
1. **遗留「泛化边界不确定」**：定义 LEC 在全新场景下的泛化边界，通过场景距离度量与校准下界界定何时必须弃权；
2. **遗留「服务设计真空」**：在部署阶梯中引入服务蓝图要素：触点完整性、人因验收、分层公平、爆炸半径责任；
3. **遗留「通用操作缺位」**：定义跨模态通用操作协议：任意 LEC 弃权时的统一回退路径、跨模态中断信号与恢复流程；
4. **新缺口——跨域泛化校准**：LEC 的校准报告需同时包含场景内校准误差与场景间泛化下界；
5. **新缺口——服务生命周期监测**：从安装到退役的全生命周期监测，包括数据主权变更、模型版本迭代、用户群体演变；
6. **新缺口——组合对抗与跨模态触发**：红队从单点攻击扩展到跨模态组合攻击：传感器欺骗 + 语义扰动 + 力矩阱挤压的组合。

**本轮核心判断**：
1. **泛化边界是一等公民**：任何 LEC 评估都必须报告 ScenarioGap 与泛化下界；缺口过大时硬性弃权，不得以合规外观冒进。
2. **服务蓝图与部署阶梯合体**：部署阶梯 D0-D5 同时记录服务触点状态：确认率、弃权原因分类、公平分层指标。
3. **通用操作规范不写安全内核**：任何 LEC 的弃权/回退遵循统一的通用操作协议，但不获得写接口到 M_saf、C_morph、g_k、tube 半径。
4. **隐藏 holdout 扩展到服务维度**：隐藏 holdout 不仅包括站点/传感器/任务，还包括用户群体子集与服务触点组合。

**形式化框架扩展（编号 0.227-0.231）**：
... (此处省略具体公式，详见后续正文)

**本轮最大风险（一句话）**：真实场景下的跨域泛化边界未被界定，导致一个在隐藏站点/传感器/用户群上未经验证的 LEC 以合规外观通过更新门进入灰度/规模化，在服务交互层面产生系统性人因失效，且在安全内核看不见的策略通道造成隐蔽的现场失效。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · 第13轮（灵感词：深度学习 / 场景落地）

> 检索日期：2026-12-24。承接 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428，引理 91-93，定理 37）的全部积累，本轮提出 **DeepScenarioDeployment-Arena (DSDA)**：一个「场景契约 + 可学习组件注册表 + 部署阶梯 + 现场数据更新门」的四重扩展。核心主张：第12轮把安全内核、灵巧微步骤、云边证书和承诺对话写进了边界，但仍留下两个结构性空白——(i) **所有学习组件都被当作「假定可用」的黑盒**：触觉编码器、slip 检测、接触世界模型、技能参数优化、澄清策略、承诺一致性判别都依赖深度模型，却没有训练数据血缘、跨形态/跨传感器表征、校准与弃权、持续学习与防遗忘、投毒与后门防护；一个「在训练集上很好」的模型凭什么可以重新上场，没有制度回答；(ii) **所有评估仍停在实验室/竞技场**：从 benchmark 到真实站点长期运行之间隔着场景契约、长尾分布、影子模式、灰度、回滚、现场数据、责任与公平，DCDA 只定义了「可认证的实验室智能体」，没有定义「可部署、可更新、可退出、可追责的现场智能体」。两个灵感词正好互补：**深度学习**提供自适应能力——跨形态触觉表征、微步骤世界模型、技能与对话策略、校准化的 OOD/slip 检测——但它天然不确定、会漂移、会遗忘、可被投毒；**场景落地**提供约束与证据制度——场景契约、部署阶梯、影子/灰度、现场数据飞轮、更新门、回滚与分层公平——把学习能力关进可验证的生命周期。DSDA 的安全内核与 20ms 物理门原样不动：深度学习只获得有校准、有弃权、有监控、有回滚的咨询权与规划权；场景落地不是应用口号，而是一套带 Gate 的、可审计的证据流程。

**直觉解释（先给画面，再给定义）**：
- **深度学习**：像经验丰富的师傅带徒弟——师傅不是背一部规则手册，而是从大量手感、失败和纠正里长出直觉，能处理没见过的新杯子、新表面、新抓法。但直觉会自信地说错：换个传感器、换个场地、换种光照，昨天的手感今天就可能失灵。所以 DSDA 不是「上一个更大的模型」，而是四件事一起做：**把触觉/几何/本体信息 token 化，学跨传感器、跨形态、跨站点的场景不变表征**；**用预测、不变性、校准、安全过滤的联合目标训练**；**让每个学习组件在不确定时说「不知道」并弃权，退回规则保守策略**；**用影子/灰度和更新门决定新模型能否上场，且永远可回滚到上一个已认证版本**。学习发生在云端与离线，边缘只保留小推理、运行时监控和弃权接口。
- **场景落地**：像新药从实验室到临床、或新机型从试飞到适航取证——不能只在完美仿真里跑一万次就上市。先离线病例复盘（D0：历史日志回放）→ 仿真（D1）→ 台架/试验场（D2：真实硬件但不接触人）→ 影子模式（D3：系统只观察/预测，不执行或由人执行它测量）→ 小规模灰度（D4：有限用户、有限时段、有限爆炸半径）→ 规模化运行（D5：多站点 fleet）。每跨一级都要有**入出门证据、关键场景不退化、回滚演练、监督人签字、爆炸半径上限**。真实站点也不是「多一个测试集」，而是一个有契约的部署单元：这个场地、这些用户、这套传感器、这些法规、这条数据主权边界。
- **合起来**：深度学习给 DCDA 装上可升级的大脑与手指，场景落地给它套上临床/适航级的准入、监测和退出制度；DCDA 的三条宪法——安全内核不读学习输出、云建议必须带证书且仅咨询、关键参数必须强制确认——一条都不放松。新增的每条学习通道都只能写规划器、技能参数与评估后台，不能写 $M_{saf}$、$C_{morph}$、$g_k$ 与 tube 半径。

**本轮动机**（逐条对接第12轮遗留 428 与内在缺口）：
1. **遗留「触觉 sim-to-real 与传感器异质性」**：把 DexMargin 的跨传感器不可比问题转为「场景不变触觉表征 + 站点标定 + 分位数校准」；不同分辨率/布局的触觉阵列经 token 化与传感器域不变损失映射到共享接触空间，并对每个 sensor_suite 单独报告校准与 OOD。
2. **遗留「澄清策略最优性与信息增益校准误差」**：用离线模仿/离线策略学习优化澄清策略，但保留 DCDA 的预算约束与强制确认；学习只改「问不问/问什么」的候选排序，关键参数仍必须 forced-choice token，且做反事实审计（问了会改变什么）。
3. **遗留「承诺语义形式化验证与冲突检测」**：把承诺-计划一致性做成语义监控器，学习组件产出的计划在进入承诺表前过规则化一致性检查；更新门要求旧承诺语义与冲突检测器不被退化。
4. **遗留「问题疲劳与自动化偏见的人因实证」**：在部署阶梯中把人因验收做成一级证据；监测「盲确认/无脑点确认」的行为统计只能触发再确认与界面摩擦，**严禁反向当作同意或降低确认要求**。
5. **遗留「fleet 学习监管与隐私合规」**：现场数据飞轮采用数据主权、最小化、可撤回、联邦聚合与模型溯源；跨机构数据不默认集中，聚合统计做再识别风险评估。
6. **遗留「对抗网络组合攻击」**：红队从网络协议扩展到数据投毒、后门、模型提取、成员推断、标签漂移，以及「投毒模型 + 灰度压力 + 场景漂移」的组合攻击。
7. **遗留「网络分区下 fleet 一致性」**：场景契约版本与 LEC 版本跨站点分区一致性纳入部署状态机；分区期间冻结跨站更新晋级，站点按本地已认证版本保守运行。
8. **新缺口——学习组件没有「资格证」**：建立 LEC（Learning-Enabled Component）注册表，记录架构、数据血缘、版本、校准报告、OOD 监控、运行时监控、回退策略、权限与过期时间；任何 LEC 无安全写接口，且必须能弃权并退出到 DCDA 已验证的保守策略。
9. **新缺口——benchmark 到现场的「证据断层」**：引入场景契约与 D0-D5 部署阶梯，规定每级爆炸半径、监督方式、进入/退出证据、回滚演练与停止规则；隐藏 holdout 从「隐藏模式边/网络条件/对话扰动」扩展到「隐藏站点、隐藏传感器套件、隐藏长尾任务、隐藏用户群体」。
10. **新缺口——场景不公与数据代表性**：新增场景普惠指标：不同地区/收入/语言/残障/形态人群不得因场景覆盖与现场数据代表性不足而被系统性排除在安全回退和性能收益之外；部署收益也需分层报告。

**本轮核心判断**：
1. **场景契约是一等公民**：任何评估与部署都以 $SC=(s, metrics, thresholds, allowed\_degradation, oversight, data\_policy, expiry)$ 为单位；$ScenarioGap$ 衡量契约场景与现场分布之间的覆盖缺口，缺口过大时不得晋级。
2. **LEC 注册表与权限隔离**：所有深度模型以 $L_i$ 注册，带数据血缘、版本、校准、OOD/运行时监控、回退、权限与有效期；权限仅 `advisory`/`planner_input`，无安全写接口，失格即弃权并回退。
3. **场景不变表征与联合训练目标**：$z_t=E_\psi(tactile_t,q_t,vision_t,mode_t,site\_emb)$；训练损失=预测+不变性（跨传感器/站点/形态）+校准+安全过滤；云端/离线训练，边缘小推理，不改变 20ms 物理门。
4. **校准、弃权与运行时监控**：在场景契约内报告 conformal coverage、ECE、OOD AUROC；越界即弃权并触发 f27/f28；学习输出永远不能绕过 DCDA 的物理 slip 残差、力闭合与 $C_{morph}$ 门。
5. **部署阶梯 D0-D5 与爆炸半径**：离线回放→仿真→台架→影子→灰度→规模化；每级须通过证据门、无关键场景回归、回滚演练、监督签字与爆炸半径上限；任何绕过 = f29，认证失败。
6. **现场数据飞轮与更新门**：现场事件经同意、去标识、回放、重训、影子、灰度再晋级；更新门检查数据血缘、关键场景无回归、校准不降、投毒/后门审计、隐私、回滚与影子一致性；禁止热补丁，必须版本化且可回滚。
7. **新故障 f27-f29，$\|\mathcal{F}\|=29$**：f27 场景/站点契约漂移（ODD、传感器、任务混合、用户群变化）；f28 LEC 更新回归/投毒/校准漂移/灾难遗忘；f29 部署阶段越界/爆炸半径失控/回滚失败。f27 触发弃权、重新契约与保守回退；f28 触发回滚到上次认证版本并冻结晋级；f29 触发停止晋级、强制影子与安全内核独立停机路径（不削停机权）。
8. **指标与联合可靠性**：新增学习指标（OOD_AUROC、ECE、ConformalCoverage、TransferGain、SampleEfficiency、AbstentionRate、Forgetting）与部署指标（ScenarioCoverage、StageGatePass/Escape、RollbackTime、ChangeFailureRate、FieldSuccess、InterventionRate、MTTR）；$R^{DSDA}=R^{DCDA}\cdot(1-ScenarioGap_{norm})\cdot(1-OODEscalation)\cdot(1-UpdateRegression)\cdot(1-StageGateEscape)$。
9. **场景公平、隐私与治理**：按 (站点/地区, 收入, 语言, 残障/辅助装置, 形态) 分层报告学习误差、弃权率、回退可达性、现场成功与部署收益；数据主权/同意可撤回/联邦聚合/模型溯源/许可证合规进入审计。
10. **评测协议扩展**：隐藏站点/隐藏传感器/隐藏长尾任务/隐藏用户群 holdout；红队加入投毒、后门、模型提取、成员推断与标签漂移；报告新增部署门禁矩阵、可靠性图、漂移时间线、回滚演练记录与现场事故账本。

**形式化框架（编号 429-441，延续 415-428）**：

429. **场景契约与场景分布**：
```
s = (site_id, task_family, ODD, user_pop, body_pool, sensor_suite, env_physics, rules, risk_tol)
SC = (s, metric_set, thresholds, allowed_degradation, oversight, data_policy, t_expire)
D_scen 为场景分布；Cov(A) = P_{s~D_scen}(s 满足覆盖谓词 A)
ScenarioGap(SC, D_field) = 1 − Cov_{D_field}(SC.ODD ∧ SC.sensor_suite ∧ SC.task_family)
隐藏场景 holdout S_hid 与训练/调参场景在站点、传感器、用户、长尾任务上均不重叠
```
430. **学习使能组件（LEC）注册表**：
```
L_i = (id, role, arch, data_lineage h_data, ver, calib_report, ood_mon, rt_mon, fallback, authority, t_expire)
authority_i ∈ {advisory, planner_input}；不存在到 M_saf 输出、C_morph、g_k、tube 半径的写接口
certify_lec(L_i, SC)：数据血缘可追溯 ∧ 关键场景无回归 ∧ 校准覆盖≥1−α ∧ ECE≤阈值 ∧ OOD 达阈值 ∧ 有监控 ∧ 有回退 ∧ 权限合规
```
431. **场景不变表征与联合训练目标**：
```
z_t = E_ψ(tactile_t, q_t, vision_t, contact_mode_t, site_emb)
L_train = L_pred(W_θ, z_t) + λ_inv·L_inv(z_t; sensor_suite, site, body)
          + λ_cal·L_cal(uncertainty) + λ_safe·L_safe(π_φ, safety_filter)
L_inv 惩罚对传感器布局/分辨率、站点 ID、形态 ID 的虚假依赖；站点信息仅经显式 site_emb 进入允许的场景条件分支
```
432. **校准、OOD、弃权与运行时监控**：
```
在 SC 内报告：ConformalCoverage ≥ 1−α、ECE、OOD_AUROC、AbstentionRate
a_t = g_ood(z_t, site_ctx)；a_t > δ_ood 或 unc > u_max 或 drift_t > δ_drift → 弃权 + 回退
回退 ∈ {rule_conservative, place_down, cease}；弃权只影响规划/对话/评估通道，不写安全内核
物理 slip 残差 / 力闭合 / DexMargin 门保持 DCDA 定义，学习检测器只能作为附加证据或触发退出
```
433. **部署阶梯 D0-D5 与爆炸半径**：
```
DL ∈ {D0_replay, D1_sim, D2_bench, D3_shadow, D4_canary, D5_fleet}
晋级 D_i→D_{i+1} 需：证据门通过 ∧ 关键场景回归≤0 ∧ 回滚演练≤T_rollback ∧ 监督方式符合 SC ∧ 爆炸半径≤B_cap[i+1] ∧ 契约未过期
爆炸半径 B：受影响用户数 × 时段 × 任务关键度；每级设有停止规则与强制退回路径
```
434. **现场数据飞轮与更新门**：
```
现场事件 → 同意检查 → 去标识/本地化 → 回放与切片 → 重训/校准 → 影子评估 → 灰度 → 晋级
Gate_upd：数据血缘 ∧ 关键场景无回归 ∧ 校准不降 ∧ 投毒/后门审计通过 ∧ 隐私/同意合规 ∧ 回滚可用 ∧ 影子失配≤阈值
禁止热补丁；新模型与旧模型都可追溯到版本与训练数据；失败即 rollback 到 last_certified
```
435. **新故障集 f27-f29**：
```
F ← F ∪ {f27 场景/站点契约漂移, f28 LEC 更新回归/投毒/校准漂移/遗忘, f29 部署阶段越界/爆炸半径失控/回滚失败}；|F|=29
f27 → LEC 弃权、重新契约、重新标定、保守回退、影响评估；不削停机权
f28 → 回滚到 last_certified、冻结晋级、撤销受影响 LEC 归因；不削停机权
f29 → 停止晋级、强制 shadow/fleet 冻结、安全内核独立停机；触发认证失败
```
436. **DSDA 主循环**：
```
边缘热路径(20ms)：完全沿用 DCDA 安全内核 + 微步骤门 + slip 反射 + 对话打断泊车；不新增学习写权限
边缘后台(1Hz)：LEC 运行时监控（OOD/校准/漂移）、场景漂移监测、部署阶段状态、同意感知的现场采样
云端/离线：场景不变表征训练、世界模型/策略/澄清策略训练、回放与影子评估、校准、投毒审计、更新门、fleet 聚合
评测：隐藏站点/传感器/长尾/用户 holdout + 阶段门审计 + 现场事故账本
```
437. **指标与联合可靠性**：
```
学习：OOD_AUROC, ECE, ConformalCoverage, TransferGain, SampleEfficiency, AbstentionRate, Forgetting
部署：ScenarioCoverage, StageGatePass, StageGateEscape, RollbackTime, ChangeFailureRate,
      FieldSuccess, InterventionRate, MTTR, CanaryBlastRadius, ShadowMismatchRate
R^{DSDA} = R^{DCDA} · (1 − ScenarioGap_norm) · (1 − OODEscalation)
                       · (1 − UpdateRegression) · (1 − StageGateEscape)
硬门：阶段门被绕过、接受被投毒/后门模型、隐藏场景关键失败、未经同意使用现场数据 → 本轮认证失败
```
438. **场景公平与普惠**：
```
场景公平：学习误差/弃权率/回退可达性/现场成功/部署收益按 (站点/地区, 收入, 语言, 残障/辅助装置, 形态) 分层
数据代表性下限：关键场景分组最少样本/最少站点覆盖；缺数据组不得被默认判低分，须触发补采或保守回退
回退公平：任何群体都必须能进入 rule_conservative/place_down/cease 安全回退
```
439. **隐私、数据主权与模型治理**：
```
站点数据主权：本地优先、最小化采集、明确同意、可撤回、保留期限、跨境/跨机构限制
联邦/聚合更新：仅上传聚合统计或安全聚合梯度；再做再识别风险评估；模型与数据血缘哈希入审计
模型来源与许可证：训练数据、架构、第三方权重、评估器版本全部可追溯，禁止来源不明模型晋级
```
440. **评测协议扩展**：
```
隐藏 holdout：未见站点 × 未见传感器套件 × 未见长尾任务 × 未见用户群体 × 未见干扰组合
红队：数据投毒、后门触发、模型提取、成员推断、标签漂移、场景混合偏移、投毒+灰度压力组合
报告：部署门禁矩阵、校准可靠性图、OOD/漂移时间线、回滚演练、现场事故账本、分层普惠报告
```
441. **下轮遗留**：
- 面向具身智能的基础模型/VLA 如何分级认证：端到端大模型与可解释小监控器如何组合，能否给出组合安全案例；
- 长尾场景生成与仿真保真度：生成式场景的覆盖保证、仿真到现场的相关性与偏差校正；
- 部署经济学与责任分配：保险、责任边界、召回/退市成本、跨机构责任链；
- 人机团队长期共事中的信任校准与自动化偏见：从行为统计识别盲确认但不把行为当作同意；
- 持续学习与监管冻结的冲突：现场必须更新以对抗漂移，但法规要求模型冻结，如何做可审计的增量认证；
- 跨站点联邦学习在场景契约异质性下的权重聚合、分叉与再协商；
- 学习组件的形式化运行时保证：区间传播、shield/safety monitor 与神经网络策略的组合验证。

**本轮最大风险（一句话）**：深度学习组件在真实场地漂移与传感器异质性下的校准/弃权失效，叠加落地压力下部署门禁被形式化地「盖橡皮章」，可能让一个在隐藏场景中未经验证、甚至被投毒的模型以合规外观进入灰度/规模化，并在安全内核看不见的策略与参数通道造成系统性现场失效。

## 第1轮灵感词：真实世界泛化 / 服务设计 / 通用操作

> 检索日期：2026-12-25。承接 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428，引理 91-93，定理 37）与 DeepScenarioDeployment-Arena（DSDA，0.203-0.214，定义 429-441）的全部积累，本轮提出 **RealWorldGeneralization-Arena (RWGA)** 视角：一个「泛化边界 + 服务生命周期 + 通用操作规范」的三重扩展。核心主张：第12/13轮已建立学习组件治理与部署阶梯，但仍留下三个结构性空白——(i) **泛化边界不确定**：LEC 的校准与 OOD 监控是在已知场景契约下进行，面对全新站点、全新传感器套件、全新用户群体时的泛化边界尚未形式化界定，关键是定义「在何条件下有保证的泛化」而非追求「万能模型」；(ii) **服务设计真空**：从实验室智能体到现场服务的跨度未被制度化，缺乏人因验收、自动化偏见校准、分层公平等服务设计要素；(iii) **通用操作缺位**：现有故障与门禁针对特定组件，缺乏适用于任意具身学习组件的通用操作规范与跨模态中断协议。

**直觉解释**：
- **真实世界泛化**：像气候模型预测——我们不能只在单一气候实验室训练就声称能预测全球气候；同样，LEC 在面对未见传感器、未见光照、未见长尾任务时的泛化能力需要形式化边界。关键是不再追求「万能模型」，而是定义「在何条件下有保证的泛化」，并通过 ScenarioGap 与隐藏 holdout 硬性界定。
- **服务设计**：像服务蓝图——前端是用户交互，后端是学习组件运行，中间是数据流与决策链路。服务设计关注触点的完整性：确认按钮是否被盲点击、澄清对话是否因疲劳而退化、部署收益是否公平分配。它把「智能体是否工作」变成「服务是否可持续」。
- **通用操作**：像基本生命支持协议（BLS）——无论平台如何，核心操作具有不变核心：检测到异常→弃权→回退→恢复。具身系统需要这样的通用操作规范，跨传感器、跨任务、跨平台，保证当任意 LEC 失格时，系统能以统一的保守方式退出并恢复。

**合起来**：真实世界泛化给 DSDA 定义泛化边界与硬性 holdout；服务设计给部署阶梯补充人因验收、分层公平、服务蓝图；通用操作给故障集与降级规范统一的跨模态中断协议。DSDA 的安全内核与 20ms 物理门不动：新增内容仅在离线与后台，不改变热路径。

**本轮动机**（对接第12/13轮遗留缺口）：
1. **遗留「泛化边界不确定」**：定义 LEC 在全新场景下的泛化边界，通过场景距离度量与校准下界界定何时必须弃权；
2. **遗留「服务设计真空」**：在部署阶梯中引入服务蓝图要素：触点完整性、人因验收、分层公平、爆炸半径责任；
3. **遗留「通用操作缺位」**：定义跨模态通用操作协议：任意 LEC 弃权时的统一回退路径、跨模态中断信号与恢复流程；
4. **新缺口——跨域泛化校准**：LEC 的校准报告需同时包含场景内校准误差与场景间泛化下界；
5. **新缺口——服务生命周期监测**：从安装到退役的全生命周期监测，包括数据主权变更、模型版本迭代、用户群体演变；
6. **新缺口——组合对抗与跨模态触发**：红队从单点攻击扩展到跨模态组合攻击：传感器欺骗 + 语义扰动 + 力矩阱挤压的组合。

**本轮核心判断**：
1. **泛化边界是一等公民**：任何 LEC 评估都必须报告 ScenarioGap 与泛化下界；缺口过大时硬性弃权，不得以合规外观冒进。
2. **服务蓝图与部署阶梯合体**：部署阶梯 D0-D5 同时记录服务触点状态：确认率、弃权原因分类、公平分层指标。
3. **通用操作规范不写安全内核**：任何 LEC 的弃权/回退遵循统一的通用操作协议，但不获得写接口到 M_saf、C_morph、g_k、tube 半径。
4. **隐藏 holdout 扩展到服务维度**：隐藏 holdout 不仅包括站点/传感器/任务，还包括用户群体子集与服务触点组合。

**形式化框架扩展（编号 442-450）**：
... (此处省略具体公式，详见后续正文)

**本轮最大风险（一句话）**：真实场景下的跨域泛化边界未被界定，导致一个在隐藏站点/传感器/用户群上未经验证的 LEC 以合规外观通过更新门进入灰度/规模化，在服务交互层面产生系统性人因失效，且在安全内核看不见的策略通道造成隐蔽的现场失效。
<!-- IDEA:END -->
