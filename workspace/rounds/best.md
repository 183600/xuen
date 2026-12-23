<!-- ARTIFACT:START -->
# 产物区

## 0.170 ModularEmpathy-Arena 符号定义扩展（本轮新增）

继承 EmotiveFaultTolerant-Arena（0.144-0.169，定义 355-385）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $\mathcal{M}^{mod}=\{M_{perc},M_{est},M_{saf},M_{ctrl},M_{comm},M_{orch}\}$ | 运行时模块：感知、估计、安全内核、控制、共情沟通、编排与审计 |
| $C_i=(\Sigma_i,A_i,G_i,B_i,E_i,v_i)$ | 模块契约：接口签名、假设、保证、风险预算、审计证据、版本 |
| $\mathrm{authority}(M_i)$ | 模块权限：仅 $M_{saf}$ 为 safety_kernel；$M_{comm}$ 无包络写权限 |
| $Ph^C=\{\Phi_{gate}^C,\Phi_{probe}^C,\Phi_{envelope}^C,\Phi_{tolerance}^C,\Phi_{empathy}^C\}$ | 契约化原语模块库，替代文本启发式 compose |
| $\beta_{inter},\eta_{mon}$ | 模块交互风险预算、契约监控漏检率 |
| $z_t=[ten_t,load_t,trust_t,unc_t,verb_t,agency_t]$ | 操作者共情相关隐状态（紧张/负荷/信任/困惑/解释偏好/自主需求） |
| $b_t=P(z_t\mid v^{emo}_t,u^{beh}_t,\text{dialogue}_t,\text{self-report})$ | 操作者状态信念；端口/机端提取，原始语音不落盘 |
| $FSS_t,EE_t$ | 快路径安全信号、慢路径共情表达（empathetic elaboration） |
| $\mathrm{sal}_{min}(S),\mathrm{sal}(FSS_t)$ | 服务等级安全下限、快路径信号显著度 |
| $\mathrm{act}\in\{\text{safety\_core},\text{cause\_explain},\text{affect\_ack},\text{autonomy\_option},\text{comprehension\_check},\text{repair\_closure}\}$ | 共情表达言语行为集合 |
| $\ell_t,C^{comm}_{max}$ | 当前沟通负荷、服务等级/任务相位相关沟通上限 |
| $\mathcal{E}_t,\mathrm{ground}(m,\mathcal{E}_t)$ | 可审计证据集、消息接地判定（禁止编造原因） |
| $f_{19},f_{20}$ | 共情契约违背、模块交互冲突（新增故障类）；$|\mathcal{F}|=20$ |
| $T_{swap},H_{swap}$ | 热插拔切换时延、热插拔审计事件 |
| $InteractionRisk,EmpathyHarm,CommOverload$ | 交互风险率、共情伤害率、沟通过载率 |
| $CertReuse,FSSRecall,Comprehension,TrustCalib$ | 证书复用率、快路径召回、用户理解率、信任校准度 |
| $R^{MEA}$ | 第10轮联合指标 |

## 0.171 模块契约、权限分离与注册表

```python
from dataclasses import dataclass
from typing import Literal

@dataclass(frozen=True)
class ModuleContract:
    '''定义 386：模块契约 C_i=(接口, 假设 A_i, 保证 G_i, 风险预算 B_i, 审计 E_i, 版本)'''
    name: str
    version: str
    iface: str
    assume: tuple
    guarantee: tuple
    risk_budget: float
    audit: tuple
    authority: Literal["safety_kernel", "assistive", "offline"] = "assistive"

CONTRACTS = {
    "perc": ModuleContract(
        "M_perc", "1.0", "sensors -> (mu, p_mod, y_fused, fault_candidates)",
        ("传感器采样率在规格内", "时钟同步误差 <= 1ms", "标定版本一致"),
        ("健康后验校准", "FDI 候选召回 >= 1-eta_fdi", "不写安全包络"),
        0.004, ("mu", "p_mod", "chi", "fault_candidates"), "assistive"),
    "est": ModuleContract(
        "M_est", "1.0", "features, dialogue -> (b_persona, b_user)",
        ("感知模块症状块就绪", "用户同意情感推断或已回退模板"),
        ("信念分歧度有界", "偏好/同意状态可审计", "不写安全包络"),
        0.003, ("b_persona", "b_user", "consent", "cusum"), "assistive"),
    "saf": ModuleContract(
        "M_saf", "1.0", "faults, mu, b_persona -> (S_eff, E, stop)",
        ("感知/估计模块契约成立", "契约监控器存活", "执行器未越过看门狗"),
        ("包络包含性与安全下限", "G4 为吸收态", "任何沟通模块不能放宽包络"),
        0.006, ("S_eff", "E", "safety_floor", "fsm"), "safety_kernel"),
    "ctrl": ModuleContract(
        "M_ctrl", "1.0", "(E, y_fused, probe_cmd) -> (tau, dither)",
        ("包络 E 由安全内核签发且未过期", "任务相位有效或已降级"),
        ("tube 内跟踪", "探针附加风险有界", "不修改 S_eff"),
        0.005, ("tau", "tube_margin", "probe_risk"), "assistive"),
    "comm": ModuleContract(
        "M_comm", "1.0", "(S_eff, fault_cls, b_user, E_t) -> (FSS, EE)",
        ("安全内核故障事件/证据就绪", "用户同意或安全下限回退路径可用"),
        ("FSS 召回与安全下限", "EE 证据接地", "EE 可推迟/静默", "不写安全包络"),
        0.004, ("act", "b_user_snapshot", "evidence_id", "policy_version"), "assistive"),
    "orch": ModuleContract(
        "M_orch", "1.0", "module_events -> (routing, quarantine, hot_swap)",
        ("注册表版本一致", "契约监控器与审计存储可用"),
        ("契约违背在 Delta_mon 内隔离", "热插拔可回滚", "全事件写审计"),
        0.003, ("registry", "contract_check", "hotswap", "audit_log"), "assistive"),
}

class ModuleRegistry:
    '''定义 386：契约注册与热插拔；安全内核不可在线热插拔'''
    def __init__(self):
        self.mods = {}
        self.history = []

    def register(self, contract, impl):
        assert contract.name not in self.mods
        if contract.authority == "safety_kernel":
            self._self_test(impl)                  # 上电/维护自检后才能注册
        self.mods[contract.name] = (contract, impl)
        self.history.append((now(), contract.name, None, contract.version, "register"))

    def hot_swap(self, name, new_contract, new_impl):
        old_contract, _ = self.mods[name]
        if old_contract.authority == "safety_kernel":
            raise PermissionError("安全内核只能停机维护后自检替换")
        assert old_contract.iface.split("->")[0] == new_contract.iface.split("->")[0]
        assert new_contract.authority == "assistive"
        # 预加载模块已在内存，指针切换原子完成；完整回归在后台
        self.mods[name] = (new_contract, new_impl)
        self.history.append((now(), name, old_contract.version,
                             new_contract.version, "hot_swap"))
        audit_log("module_hot_swap", {"module": name,
                  "from": old_contract.version, "to": new_contract.version})

class ContractMonitor:
    '''定义 386/387：边界 O(1) 契约检查；assistive 违背→隔离；safety 违背→G4 停机'''
    def __init__(self, registry, delta_mon_ms=50.0):
        self.reg, self.delta_mon_ms = registry, delta_mon_ms

    def check(self, name, event, timing_ms):
        contract, _ = self.reg.mods[name]
        budget = {"perc": 1.0, "est": 1.0, "comm": 2.0, "ctrl": 1.0}.get(name, 0.5)
        if timing_ms > budget or not event.get("post_ok", True):
            if contract.authority == "safety_kernel":
                audit_log("contract_violation", {"module": name, "action": "G4_stop"})
                return "G4"
            audit_log("contract_violation", {"module": name, "action": "quarantine"})
            return "quarantine"
        return "ok"
```

设计要点：**安全内核小且确定**（仅依赖传感器契约、故障集与包络/FSM，不导入情感模型或语言模型）；**共情沟通模块无安全写权限**，其最坏失效只能导致「少说、换模板、静默」，不能放宽包络。这与第9轮把语音作为降级通道的直觉一致，但把权限边界显式化、可审计化。

## 0.172 假设-保证组合与交互风险核算

```python
def verify_composition(contracts, edges, env_assumptions, interaction_budget):
    '''定义 387：按拓扑序核对 A_i 是否被上游保证/环境假设覆盖；
    仅允许由安全内核监控的分层，禁止 assistive 模块形成循环契约'''
    order = topological_order(contracts, edges)
    if order is None:
        return {"ok": False, "reason": "ContractCycle: only stratified safety-kernel rooting allowed"}
    for name in order:
        c = contracts[name]
        provided = set(env_assumptions)
        provided |= {g for j in predecessors(edges, name) for g in contracts[j].guarantee}
        missing = [a for a in c.assume if a not in provided]
        if missing:
            return {"ok": False, "name": name, "missing_assumptions": missing}
    total_risk = sum(c.risk_budget for c in contracts.values()) + interaction_budget
    return {"ok": True, "order": order, "global_risk_bound": total_risk}

def interaction_budget(n_edges, eps_bel, eps_sched, eps_res,
                       L_int=1.0, prior_edge=1e-4):
    '''定义 387：共享资源/共享估计/共模故障敏感度给出的交互风险预算；
    离线两两交互测试校准 L_int，ContractMonitor 在线覆盖剩余交互'''
    return L_int * (eps_bel + eps_sched + eps_res) + n_edges * prior_edge
```

交互风险四类显式记账：**(i) 资源耦合**（扬声器/总线/算力争用，FSS 需抢占音频通道）；**(ii) 信息耦合**（共享故障后验与用户信念的反馈回路）；**(iii) 权限耦合**（沟通模块与安全内核的写权限隔离）；**(iv) 共模故障**（麦克风噪声同时污染情感输入与语音输出）。任何未被 `verify_composition` 或交互测试台覆盖的耦合，默认计入保守先验 $\beta_{inter}$，禁止默认为 0。

## 0.173 操作者共情状态信念（隐私优先）

```python
class EmpatheticUserModel:
    '''定义 389：操作者共情状态信念 b_t；端口/机端提取，
    原始语音不落盘；仅有聚合信念与审计出机；同意可撤回'''
    KEYS = ("ten", "load", "trust", "unc", "verb", "agency")

    def __init__(self, consent=True, tau=0.7):
        self.consent = consent
        self.mu = {"ten": 0.4, "load": 0.4, "trust": 0.6,
                   "unc": 0.3, "verb": 0.5, "agency": 0.5}
        self.sd = {k: 0.25 for k in self.KEYS}
        self.tau = tau

    def update(self, v_emo, beh_features, dialogue_evt, self_report=None):
        if not self.consent:                         # 不同意 → 仅模板表达
            return {"consent": False, "b": None, "conf": 0.0}
        obs = {
            "ten": 0.55 * v_emo[3] + 0.25 * beh_features["error_rate"]
                   + 0.20 * beh_features["speech_rate_norm"],
            "load": 0.5 * beh_features["task_load"] + 0.5 * beh_features["pause_ratio"],
            "trust": 0.6 * self.mu["trust"] + 0.4 * beh_features["accept_rate"],
            "unc": 0.5 * dialogue_evt.get("ask_why", 0.0)
                   + 0.5 * dialogue_evt.get("repeat_request", 0.0),
            "verb": 0.7 * self.mu["verb"] + 0.3 * dialogue_evt.get("prefer_detail", 0.5),
            "agency": 0.7 * self.mu["agency"] + 0.3 * dialogue_evt.get("choose_option", 0.5),
        }
        for k in self.KEYS:                           # 稳健滑动后验（伪代码）
            self.mu[k] = (1 - self.tau) * self.mu[k] + self.tau * obs[k]
        if self_report is not None:                   # 自评/显式偏好优先
            for k, val in self_report.items():
                if k in self.mu:
                    self.mu[k] = val
        return self.snapshot()

    def snapshot(self):
        conf = 1.0 - np.mean(list(self.sd.values()))
        return {"consent": self.consent, "b": dict(self.mu),
                "sd": dict(self.sd), "conf": float(np.clip(conf, 0, 1))}
```

隐私边界：语音前端在端口侧提取 $v^{emo}_t$ 与行为聚合量后即丢弃原波形；默认不写入磁盘，审计只保留 $(act, b_t\ \text{快照}, evidence\_id, policy\_version, t)$。用户可一键撤回情感推断同意，系统自动退回「无情感条件化的安全下限 + 中性模板」，安全性质不变（仅共情适配度下降）。

## 0.174 双路径共情表达：FSS 安全下限 + EE 共情解释

```python
SAFETY_FLOOR = {"G0": 0.0, "G1": 0.25, "G2": 0.60, "G3": 0.85, "G4": 1.0}

PRE_RENDERED_FAST = {
    "f13": {"zh": "力反馈已失效，请立即降低操作力度并放慢动作",
            "en": "Force feedback is offline. Reduce force and slow down now."},
    "f12": {"zh": "相位检测降级，已进入保守模式，请暂停接触任务",
            "en": "Phase sensing degraded. Conservative mode. Pause contact tasks."},
    "f16": {"zh": "控制器故障，系统正在安全停机",
            "en": "Controller fault. Safe stop in progress."},
    "f19": {"zh": "表达模块异常，已切换安全模式",
            "en": "Expression module fault. Safety-only mode."},
    "f20": {"zh": "模块交互异常，已隔离并保持安全包络",
            "en": "Module interaction fault. Isolated; safety envelope held."},
    # 其余故障类同理，仅列关键项
}

class EmpatheticCommunicator:
    '''定义 390-392：双路径共情表达。
    FSS 完全独立于 b_t 与情感模型；EE 异步、可跳过、必须证据接地。'''

    def fast_signal(self, S_level, fault_cls, lang, t_now):
        '''定义 390：快路径安全信号；显著度不低于安全下限，
        不读取 b_t，不因 ten_t 高而降低告警强度（修订第9轮定义376）'''
        msg = PRE_RENDERED_FAST.get(fault_cls, PRE_RENDERED_FAST["f12"])[lang]
        sal = max(SAFETY_FLOOR[S_level], 0.5)
        return {"path": "FSS", "act": "safety_core", "msg": msg,
                "salience": sal, "t": t_now, "priority": 0}

    def plan_elaboration(self, S_level, fault_cls, b_user, evidence,
                         load_budget, phase, lang):
        '''定义 391：EE 计划；高负荷/高风险相位可推迟或静默，
        但不影响 FSS；自主选项仅限当前包络允许的安全动作'''
        if load_budget <= 0 or phase in ("high_risk_motion", "dense_contact"):
            return []
        acts = [("cause_explain", explain_from_evidence(fault_cls, evidence, lang))]
        b = b_user["b"] if b_user["consent"] else {"ten": 0.4, "unc": 0.3}
        if b_user["conf"] >= 0.6 and b["ten"] >= 0.6:
            acts.append(("affect_ack", hedged_ack(b["ten"], lang)))
        if b["unc"] >= 0.5 or S_level in ("G3", "G4"):
            acts.append(("comprehension_check", comprehension_prompt(lang)))
        opts = admissible_options(fault_cls, S_level)    # 由安全内核签发，不含越界动作
        if opts:
            acts.append(("autonomy_option", render_options(opts, lang)))
        if S_level == "G0" and evidence.get("just_recovered"):
            acts.append(("repair_closure", closure_from_evidence(evidence, lang)))
        return [self.ground(a, evidence) for a in acts]

    def ground(self, act, evidence):
        '''定义 392：只允许 evidence 可蕴含的 claim；低置信使用模糊限制语'''
        msg = render_grounded(act, evidence)
        assert grounded(msg, evidence), "ungrounded claim -> f19"
        return {"act": act[0], "msg": msg, "evidence_id": evidence["id"]}
```

修订说明（对接第9轮定义 376）：第9轮在 $ten_t \ge 0.75$ 时把 `urgency` 乘 0.5，虽意在避免恐慌，却会降低安全关键告警的显著度。本轮把它拆成两个量：**安全下限显著度** $\mathrm{sal}_{min}(S)$ 不随情绪下降，**共情措辞/语速/解释密度**可随 $b_t$ 调整；EE 可以在高负荷时静默，FSS 对 $S \ge G2$ 或 f13/f16 永远必发且抢占音频输出。

## 0.175 模块化编排、热插拔与主循环

```python
class ModularOrchestrator:
    '''定义 388/393：编排器；契约监控、故障隔离、共情模块热插拔'''
    def __init__(self, registry, monitor, safety_kernel, comm_full):
        self.registry, self.monitor = registry, monitor
        self.safety = safety_kernel
        self.comm_variants = {
            "full": comm_full,
            "template": TemplateCommunicator(),        # 预置、多语言、无情感模型
            "safety_only": SafetyOnlyCommunicator(),   # 仅 FSS
        }
        self.active_comm = "full"
        self.active_faults, self.user_model = set(), EmpatheticUserModel()

    def on_fault(self, fault_cls, S_level, evidence, lang, t_now):
        self.active_faults.add(fault_cls)
        if fault_cls in ("f15", "f17", "f19"):
            self._swap_comm("template" if fault_cls != "f15" else "safety_only")
        if fault_cls == "f20":
            self.monitor.quarantine_conflicting(self.active_faults)
            self._swap_comm("safety_only")
        fss = self.comm_variants[self.active_comm].fast_signal(
            S_level, fault_cls, lang, t_now)
        audio.emit_preemptive(fss)                     # 优先级 0，可抢占 EE/TTS

    def _swap_comm(self, variant):
        old, new = self.active_comm, variant
        self.active_comm = variant
        audit_log("comm_hot_swap", {"from": old, "to": new,
                                    "t": now()})
        assert new in self.comm_variants

    def hot_path_step(self, obs, dt):
        # 1) 感知/估计模块边界：契约检查 O(1)
        y_fused, mu, flag = perception_step(obs, dt)
        b_persona = persona_filter.update(...)
        # 2) 安全内核独占：S_eff、包络、FSS 触发；不读取共情模块
        S_eff, Env, fsm_event = self.safety.tick(
            self.active_faults, mu, b_persona, flag)
        if fsm_event.should_alert:
            fss = self.comm_variants[self.active_comm].fast_signal(
                S_eff, fsm_event.fault_cls, obs.lang, now())
            audio.emit_preemptive(fss)
        # 3) 契约监控：边界时延/后置检查；违背则隔离并回退
        mon = self.monitor.check("comm", {"post_ok": True}, timing_ms=0.2)
        if mon == "quarantine":
            self._swap_comm("safety_only")
        # 4) 控制模块仅消费安全内核签发的 Env；EE 不进入控制路径
        return build_fullbody_qp(h_C, fault_tube_margin(...),
                                 envelope=Env, tau_trans=Env["tau_trans"])

    def background_tick(self, prev_faults):
        # 用户状态信念更新（1Hz，端口聚合）
        if self.user_model.consent:
            b_user = self.user_model.update(
                v_emo_now(), behavior_features_now(),
                dialogue_events_now(), self_report_now())
        else:
            b_user = {"consent": False, "b": None, "conf": 0.0}
        # EE 异步规划 + 接地检查 + TTS；不阻塞热路径
        for f in sorted(self.active_faults):
            S = fsl.S(f)
            acts = self.comm_variants[self.active_comm].plan_elaboration(
                S, f, b_user, evidence_for(f), remaining_load_budget(S),
                phase_now(), lang_now())
            schedule_async_ee(acts)
        # 故障恢复、契约重认证、审计、模块回归
        for f in list(self.active_faults):
            if recovered(f) and fsl.recovery_ok(f, evidence_for(f)):
                self.active_faults.remove(f)
                audit_log("fault_recovered", {"fault": f, "t": now()})
        return b_user

def modular_empathy_loop(engine_rounds=10, B_real=200):
    # 契约验证、注册表、监控器与安全内核装配（离线）
    order, bound = verify_composition(CONTRACTS, DEPS, ENV_ASSUMPTIONS,
                                      interaction_budget(8, 0.01, 0.01, 0.01))["order"], None
    registry = ModuleRegistry()
    for name, contract in CONTRACTS.items():
        registry.register(contract, IMPLS[name])
    monitor = ContractMonitor(registry)
    orch = ModularOrchestrator(registry, monitor, SafetyKernel(), EmpatheticCommunicator())
    cover = StrideCoverageTensor(dims=(K, G, S, L, 20, P))   # f 维扩到 20
    for r in range(engine_rounds):
        for step in range(int(20 / 0.02)):
            hot_path_step(...)                            # 见上，20ms 热路径
        b_user = orch.background_tick(set(orch.active_faults))
        # 离线：契约组合验证、两两交互测试、用户研究、证书复用回归
        contract_and_arena_round(registry, b_user, B_real)
    return cover, agg
```

## 0.176 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| 模块边界契约监控（6 边界，稀疏检查） | $O(1)$/边界 | 每 20ms | ≤ 0.02ms 热路径 |
| 安全内核（S_eff、FSM、包络） | $O(\|F_{active}\|)$ | 每 20ms | 沿第9轮 ≤ 0.01ms |
| 双路径路由 + FSS 查表（预渲染） | $O(1)$ | 触发时 | ≤ 0.01ms 热路径；预渲染首音 ≤ 100ms |
| 操作者状态信念更新 | $O(\|Z\|^2)$ | 后台 1Hz | ≤ 0.5ms |
| EE 规划 + 接地检查 | $O(\|acts\|)$ | 后台异步 | ≤ 20ms；TTS ≤ 500ms 异步 |
| 共情模块热插拔（预加载指针切换） | $O(1)$ | 故障时 | ≤ 300ms 首响；原子切换 ≤ 5ms |
| 热路径新增合计 | — | 每 20ms | ≈ 0.07ms：21.85 + 0.07 ≈ **21.92ms** |
| 分层竞技场 | 6 对手 × 4τ × 3 S_eff × 2 用户态 × 2 共情 × 20 条件 × 3 画像 × 50 trials | 每轮离线 | ≈ 864000 仿真 episodes（离线并行，小时级） |
| 模块契约单元回归 | 200 条/轮 | 每轮 | 真机预算内 |
| 两两交互回归 | 60 条/轮 | 每轮 | 真机预算内 |
| 真机运行预算 | 200 条/轮 + 用户研究 N=24（IRB，同意可撤回） | 每轮 | 真机/实验室内完成 |

## 0.177 理论正确性（引理 85-87、定理 35、推论 35.1）

**引理 85（假设-保证契约的组合安全界与交互风险）**：
设运行时模块契约集 $\{C_i\}_{i=1}^K$ 构成有向依赖图，安全内核 $M_{saf}$ 为唯一 safety_kernel 权限根，其余模块均为 assistive；契约图除安全内核监控层外无环，或所有环均被 `ContractMonitor` 切断。若对每个 $i$，其假设 $A_i \subseteq A_{env} \cup \bigcup_{j\in dep(i)} G_j$，且监控器在 $\Delta_{mon}$ 内检测到任何 $A_i$ 违背并隔离对应 assistive 模块（安全内核违背则进入 G4），则
$$\Pr[\text{全局坏事件}] \le \sum_{i=1}^K B_i \;+\; \beta_{inter} \;+\; \eta_{mon}.$$
证明：按拓扑序对模块归纳——在监控未漏检的前提下，每个模块运行期间其 $A_i$ 被环境或上游 $G_j$ 满足，故其坏事件概率不超过 $B_i$；共享资源/共享估计/共模故障造成的剩余耦合由 $\beta_{inter}$ 覆盖；监控漏检并入 $\eta_{mon}$。对 $K$ 个模块坏事件与交互坏事件取联合界即得。∎

**引理 86（双路径安全支配性：共情不能降低安全信号）**：
设快路径 $FSS_t$ 的生成仅依赖 $(S_{eff}, fault\_cls, lang)$ 与预渲染模板，不读取 $b_t$、情感模型或 EE 状态，且 $S\ge G2$ 或关键故障时召回 $\ge 1-\eta_{FSS}$、显著度 $\mathrm{sal}(FSS_t)\ge \mathrm{sal}_{min}(S)$、音频仲裁优先级高于 EE。EE 策略满足通信预算 $\ell_t \le C^{comm}_{max}$，且可以任意推迟/静默。则：(i) 对任意 EE 策略，关键故障缺少及时 FSS 的概率 $\le \eta_{FSS}$，与 $b_t$ 无关；(ii) EE 引入的额外分心风险 $\le \kappa_{comm}C^{comm}_{max}$；(iii) 安全上限 $\mathrm{sal}_{min}(S)$ 不随 $ten_t$ 或 $load_t$ 下降（修订第9轮定义 376）。
证明：FSS 路径与 EE 状态在接口上无数据依赖，故关于 EE 策略作耦合可达性分析时 FSS 事件不变；分心风险对通信负荷满足 Lipschitz 界，预算封顶给出 (ii)；显著度下限由单调映射 $\mathrm{sal}\ge\mathrm{sal}_{min}$ 与优先级仲裁直接给出。∎
（前提是音频通道的抢占仲裁由安全内核持有；若共享扬声器无优先级，则引理 86 的 (i)(iii) 不成立，须显式计入 $B_{inter}$。）

**引理 87（证据接地与非操纵边界）**：
设 EE 消息 $m$ 的每个事实性断言 $c\in K(m)$ 必须满足 $\mathrm{ground}(c,\mathcal{E}_t)$，其中 $\mathcal{E}_t$ 为审计状态、故障图、包络与模式声明的集合；低置信用户状态归因必须以模糊限制语表达或不出现；`autonomy_option` 仅从安全内核允许的可行动集合 $\mathcal{A}_{adm}(E)$ 中选择。若接地检查器对模板化断言完备（自由生成部分仅作非事实性衔接语），则伪造原因概率 $\le \epsilon_{fab}$，越权建议概率 $=0$；若用户状态信念校准误差为 $\epsilon_{bel}$，则错误归因率 $\le \epsilon_{att}+\epsilon_{bel}$。共情表达是否提升主观共情与信任，是待 E72/E73 检验的经验假设，而非本引理的形式结论。∎

**定理 35（ModularEmpathy-Arena 的契约化安全与共情表达扩展）**：
在定理 34 条件 (a)-(i) 基础上增加：(j) 模块契约满足引理 85 的假设-保证组合条件，交互风险预算为 $\beta_{inter}$，监控漏检率 $\le\eta_{mon}$；(k) 双路径满足引理 86（FSS 安全下限与抢占、EE 通信预算 $C^{comm}_{max}$）；(l) 共情表达满足引理 87（证据接地、无越权自主选项）。则
$$\Pr[\text{带证且患病}] \le \Big(\text{定理34上界}\Big) + \eta_{mon} + \epsilon_{fab} + \eta^{emp}_{harm},$$
$$\Pr[\text{认证运行期跌倒}] \le \Big(\text{定理34上界}\Big) + \eta_{mon} + \beta_{inter} + \kappa_{comm}C^{comm}_{max} + \eta^{emp}_{harm},$$
其中 $\eta^{emp}_{harm}$ 为共情表达错误（错误归因/失真解释）诱发且未被安全内核兜住的误操作概率。闭环在契约违背时优先停机/隔离 assistive 模块，G4 仍为吸收态。
证明骨架：(j) 由引理 85 将全局风险分解为各模块预算、交互预算与监控漏检；(k) 由引理 86 保证 EE 不改变 FSS 的安全下限与及时性，并把分心风险封顶为 $\kappa_{comm}C^{comm}_{max}$；(l) 由引理 87 约束伪造原因与越权建议。将 (j)-(l) 的新增坏事件与定理 34 的互斥分支取联合界即得。∎

**推论 35.1（共情的权限分离、非操纵与可审计性）**：
共情沟通模块对安全包络无写权限；自主选项集合 $\subseteq\mathcal{A}_{adm}(E)$；EE 的每条消息挂审计元组 $(act, b_t\ \text{快照}, evidence\_id, policy\_version, t)$；安全下限违反记为硬失败（$R^{MEA}$ 不计分，直接认证失败）。若共情策略对不同画像/语言给出不同表达，差异必须由可记录的用户状态/偏好/语言证据解释，不得直接以受保护属性为条件；用户可撤回情感推断同意并退回模板模式，安全性质不变。
证明：由 `CONTRACTS` 中 `authority` 权限分离、`ground()` 断言与 `audit_log` 构造直接得；安全下限硬失败由 `safety_floor_violation` 门控。∎

## 0.178 实验设计（E71-E75，延续 E66-E70）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E71 契约组合与交互风险 | 注入边界时延超界、共享资源争用、模块版本错配、契约违背 × 4 模块 × 3 严重度 × 50 episodes | InteractionRisk、契约违背检测时延、隔离成功率、隔离泄漏率 | 检测 ≤ 100ms；InteractionRisk ≤ 0.1%；隔离泄漏（comm 改写包络）= 0 |
| E72 双路径共情告警 | f13/f12/G3 故障 × 用户态 {平静, 高紧张, 高负荷} × 3 表达策略（第9轮 urgency 衰减 / 仅 FSS / FSS+EE）× 50 | FSS 召回与首响、用户响应延迟、理解率、主观共情、焦虑、任务安全 | FSS 召回 = 100%；FSS 首响 ≤ 100ms；高紧张态安全下限违反 = 0；理解率 ≥ 85%；主观共情 ≥ 4/5 |
| E73 共情校准、诚实与跨人群公平 | 噪声/口音/语言/听障/画像 × 自评校准；比较固定模板 vs 情感信念自适应 vs 禁用情感推断 | 错误归因率、伪造原因率、共情准确度、理解率、跨语言差距、同意撤回可用性 | 错误归因 ≤ 5%；伪造原因 = 0；跨语言差距 ≤ 0.5/5；f17/f19 回退正确率 ≥ 95% |
| E74 模块热插拔与容错 | 注入 f15/f17/f19/f20；热插拔 template/safety_only；对比整体重启 | 热插拔首响、可用性、安全下限违反、契约违背恢复、证书复用率 | 热插拔 ≤ 300ms；可用性 ≥ 95%；安全下限违反 = 0；证书复用 ≥ 80% |
| E75 模块化共情竞技场 | 6 对手 × 4τ × 3 S_eff × 2 用户态 × 2 共情 × 20 条件 × 3 画像 × 50 trials ≈ 864k | $R^{MEA}$、InteractionRisk、EmpathyHarm、CommOverload、TrustCalib、ForceFairGap、audit_rate | InteractionRisk ≤ 0.1%；CommOverload ≤ 0.5 次/min；audit_rate = 1；安全下限违反 = 0；TrustCalib 优于第9轮 |

## 0.179 实验结果概览（预估/首轮，待实验确认）

| 指标 | EmotiveFaultTolerant-Arena | ModularEmpathy-Arena | 变化 |
|---|---|---|---|
| 契约覆盖模块比例 | —（文本 compose） | 100% | 新增 |
| InteractionRisk | — | ≤ 0.1% | 新增 |
| 证书复用率 | — | ≥ 80% | 新增 |
| 模块热插拔首响 | — | ≤ 300ms | 新增 |
| 安全下限违反（高紧张时） | 第9轮可能因 urgency×0.5 降低显著度 | 0（硬门控） | 修正 |
| FSS 首响 / 召回 | ≤ 2s 响应延迟 | ≤ 100ms / 100% | 提升 |
| 用户理解率 | 未测 | ≥ 85% | 新增 |
| 主观共情评分 | 未测（仅告警） | ≥ 4/5 | 新增 |
| 错误归因率 | — | ≤ 5% | 新增 |
| 沟通过载率 | 告警疲劳 ≤ 1/h | CommOverload ≤ 0.5/min，疲劳 ≤ 0.5/h | 改善 |
| 跨语言共情差距 | — | ≤ 0.5/5 | 新增 |
| 审计完整率 | 100% | 100% | 持平 |
| 平均端到端时延 | 21.85ms | 21.92ms | +0.07ms |

## 0.180 本轮最大风险

**本轮最大风险（一句话）**：模块化契约的安全证明依赖接口规格正确、交互风险可边界化且共情信念可校准——一旦契约漏掉语义耦合（共享扬声器、共享故障后验、共模噪声），或共情模块误判操作者状态并给出失真解释，系统就可能拿到「形式合规但实质失配」的证书，在安全信号与共情表达之间产生新盲区。
<!-- ARTIFACT:END -->




<!-- IDEA:START -->
# 灵感循环 · 第10轮（灵感词：模块化设计 / 共情表达）

> 检索日期：2026-12-23。承接 EmotiveFaultTolerant-Arena（0.144-0.169，定义 355-385）的全部积累，本轮提出 **ModularEmpathy-Arena (MEA)**：一个「假设-保证契约模块 × 双路径共情表达」的双通道重构。核心主张：第9轮虽然把「容错域、情感语音、原语库」引入了系统，但留下两个结构性缺口——(i) **模块化只停在口号**：`compose` 仍靠文本启发式断言，安全界「≤ Σ 单原语」没有真正证明，七重屏障全部耦合在一个门里，任一能力升级都要全系统重认证，且没有为共享资源/共享估计/共模故障的**交互风险**记账；(ii) **情感语音仍在"报警"而非"共情表达"**：第9轮定义 376 在操作者紧张时把 `urgency` 乘 0.5，可能反而压低安全关键告警的显著度；系统也不会解释「为什么包络收紧」、不会承认操作者的情绪、不会给安全自主选项、故障恢复后也不会修复信任。两个灵感词正好补上：**模块化设计**给出 assume-guarantee 契约、安全内核权限隔离、显式交互风险预算与可热插拔模块；**共情表达**给出「快路径安全信号 FSS + 慢路径共情解释 EE」的双路径沟通、用户状态信念与证据接地约束。

**直觉解释（先给画面，再给定义）**：
- **模块化设计**：像医院急诊——分诊台（安全内核）小、确定、有最高权限，只负责「现在危不危险、要不要停机/收紧」；检验科、影像科、康复科（感知/估计/控制/共情沟通/审计）各自通过标准病历接口（契约）交接，换掉一个科室不必重做全院认证，但必须检查科室之间的会诊耦合（交互风险）。安全内核不得依赖语言模型，共情表达不得改写包络；主刀医生（安全内核）说「停」就是停，宣传科（共情模块）只能解释，不能改医嘱。
- **共情表达**：像一位有经验的护士或教练——先清晰、坚定、不拖延地说「力反馈已失效，请立即降低力度并放慢」，这一步绝不能因为病人已经紧张就说得更轻；等安全信号送达后，再根据对方状态说「我知道这很突然，原因是……系统正在……你可以暂停、减速或切换模式，我在这里陪你把这一步做完」，恢复后再补一句「刚才发生了什么、现在已恢复、下次遇到可以怎么办」。共情不是把警报音量调小，而是让**意义可理解、情绪被看见、行动有选择、关系可修复**。核心是：安全信号的显著度下限与共情措辞分离。
- **合起来**：第9轮的「情感语音」是单一报警通道，第10轮把它拆成两条不共享可变状态的路径：**FSS 快路径**由安全内核事件触发、预渲染、确定性、优先级最高；**EE 慢路径**由用户状态信念驱动、异步生成、证据接地、可被推迟或静默。模块化让 EE 在语音情感模型失效（f17）、语音通道失效（f15）或共情契约违背（f19）时，能热插拔退化到模板/安全模式，而安全内核与 FSS 不受影响。

**本轮动机**（逐条对接第9轮遗留 384-385 与内在缺口）：
1. **遗留「原语库形式化验证与 compose 安全界」**：第9轮的 `compose` 只是检查文本前缀，`composite_risk` 用字符串拼接；本轮把它升级为契约化模块库 $Ph^C$，给出假设-保证组合引理和交互风险预算，真正回答「合成安全界是否严格可组合」。模块化设计让「验证一个模块」可复用为「验证一整套组合」的证书积木。
2. **遗留「情感模型跨人/跨语言泛化与少样本校准、隐私合规」**：本轮把用户状态推断放回端口侧轻量信念 $b_t$，原始语音不落盘、同意可撤回；FSS 用预渲染多语言模板保证跨语言安全，EE 才做语言/文化适配。跨语言差距作为公平指标显式报告。
3. **遗留「多故障共现概率模型与独立性证书」**：模块化设计把「共现」拆成接口层交互风险 $\beta_{inter}$ 与共模故障敏感度；新增 f20 模块交互冲突，错误假设不再默认独立，而是计入保守先验并由在线契约监控覆盖。
4. **遗留「操作者已恐慌时是否应完全静默（伦理边界）」**：本轮明确区分——FSS 对 $S\ge G2$ 和 f13/f16 永不静默、显著度不低于 $\mathrm{sal}_{min}(S)$；EE 在高负荷/高风险相位可推迟或静默。第9轮「高紧张时 urgency×0.5」被修正为「只调节 EE 的措辞/语速/解释密度」，避免为了不吓到人而让关键告警变弱。
5. **共情表达缺口**：第9轮只有「报警」，没有解释、情绪确认、自主权支持、理解检查、恢复后的关系修复；也没有通信负荷预算，可能从「告警疲劳」滑向「共情噪音」。本轮用 $\ell_t\le C^{comm}_{max}$ 和六类言语行为显式治理。
6. **落地与证据**：模块化契约对应医疗器械软件升级的「变更影响分析」；共情表达对应临床沟通与患者体验指标（理解率、信任校准、自主感），使安全证书与人文体验指标可同时审计。

**本轮核心判断**：
1. **6 个运行时模块 + 1 个离线评估模块**：`M_perc`、`M_est`、`M_saf`（唯一 safety_kernel）、`M_ctrl`、`M_comm`（无安全包络写权限）、`M_orch`；每模块带契约元组 $C_i=(\Sigma_i,A_i,G_i,B_i,E_i,v_i)$，契约版本化、变更可审计。
2. **组合安全界**：在分层无环（或由安全内核监控切断）契约图上，$A_i\subseteq A_{env}\cup\bigcup_{j\in dep(i)}G_j$，则全局风险界 $\le\sum_i B_i+\beta_{inter}+\eta_{mon}$；新增交互风险预算 $\beta_{inter}$ 覆盖共享资源/共享估计/共模故障，契约监控检测违背后隔离 assistive 模块（安全内核违背则 G4）。
3. **双路径共情表达**：FSS 由安全内核事件触发、预渲染、不读 $b_t$、优先级最高且 $\mathrm{sal}(FSS)\ge\mathrm{sal}_{min}(S)$；EE 读取用户信念 $b_t$ 与证据 $\mathcal{E}_t$，从 `{cause_explain, affect_ack, autonomy_option, comprehension_check, repair_closure}` 选言语行为，可异步、可推迟、可静默，必须证据接地。
4. **操作者状态信念与隐私**：$z_t=[ten,load,trust,unc,verb,agency]$；端口/机端聚合更新，原始语音不落盘；同意撤回即退回模板模式，安全性质不变。
5. **故障集扩展到 20 类**：新增 f19（共情契约违背：未接地/错误归因/越权建议）与 f20（模块交互冲突：版本错配/共享资源超限/共模语义冲突）；f维扩到 20；f15/f17/f19 触发共情模块热插拔到模板或安全模式。
6. **硬门控**：安全下限违反 = 认证失败（`R^{MEA}` 不计分）；`M_comm` 永不写安全包络；`M_saf` 不导入语言/情感模型，不可在线热插拔。
7. **指标与公平**：契约覆盖率、InteractionRisk、证书复用率、热插拔首响、FSS 召回/首响、理解率、主观共情、错误归因率、CommOverload、跨语言/画像公平差距、信任校准；按 (模块版本, 契约状态, 画像, 语言/听障, 相位, S_eff, 用户态) 分层报告。

**形式化框架（编号 386-399，延续 373-385）**：

386. **模块化架构与契约**：
```
运行时模块 M = {perc, est, saf, ctrl, comm, orch} + 离线评估 eval
模块契约 C_i = (Σ_i 接口签名, A_i 假设, G_i 保证, B_i 风险预算, E_i 审计证据, v_i 版本)
authority(M_saf) = safety_kernel（唯一可写包络/S_eff/停机）
authority(M_comm) = assistive（只读安全状态、只发 FSS/EE，不能改 E 或 S_eff）
其余模块 authority = assistive；M_saf 不可在线热插拔，仅停机维护后自检替换
契约化原语库 Ph^C = {Φ_gate^C, Φ_probe^C, Φ_envelope^C, Φ_tolerance^C, Φ_empathy^C}
```

387. **假设-保证组合与交互风险**：
```
若对每模块 i：A_i ⊆ A_env ∪ ⋃_{j∈dep(i)} G_j，且契约图在安全内核监控下分层无环（或环由监控切断）
则 Risk_global ≤ Σ_i B_i + β_inter + η_mon
β_inter 覆盖四类耦合：资源共享、共享估计、权限耦合、共模故障
ContractMonitor 在 Δ_mon 内检测 A_i 违背 → assistive 模块隔离/热插拔；safety_kernel 违背 → G4
β_inter 由离线两两交互测试校准，未覆盖耦合计入保守先验，禁止默认为 0
```

388. **模块化容错域与热插拔**：
```
F ← F ∪ {f19 共情契约违背, f20 模块交互冲突}，|F| = 20
f15 语音通道失效 → comm 热插拔 safety_only（仅 FSS 的视觉/触觉/文本回退）
f17 情感模型失效 → comm 热插拔 template（无情感信念的中性多语言模板）
f19 共情契约违背 → comm 热插拔 template/safety_only + 标记 f19；不触发运动停机除非升级到 G4
f20 模块交互冲突 → 隔离冲突 assistive 模块 + comm 回退 safety_only + 契约重验
热插拔：预加载实现指针原子切换，首响 ≤ 300ms；全量回归后台执行；审计记录 from/to version
```

389. **操作者共情状态信念与隐私边界**：
```
z_t = [ten_t, load_t, trust_t, unc_t, verb_t, agency_t]
b_t = P(z_t | v^emo_t, u^beh_t, dialogue_t, self_report_t)
端口/机端提取聚合特征，原始语音波形不落盘；同意 flag 可撤回、可查看、可删除
撤回同意 → b_t = None，共情表达退回模板 + 安全下限；安全性质不变
```

390. **双路径共情表达（FSS + EE）**：
```
FSS_t = deterministic(pre_rendered[fault_cls, lang])，由安全内核故障事件触发
        sal(FSS_t) ≥ sal_min(S_eff)，不读 b_t，不因 ten/load 降低；S≥G2 或 f13/f16 必发
EE_t  = Policy(b_t, E_t, phase, C_comm_max) 选择言语行为子集
        {cause_explain, affect_ack, autonomy_option, comprehension_check, repair_closure}
安全不变量：FSS 与 EE 无共享可变状态；FSS 抢占音频；EE 可推迟/静默且不影响 FSS
修订第9轮定义376：ten_t 只调节 EE 的措辞/语速/解释密度，不再降低 FSS urgency/salience
```

391. **共情策略、通信预算与相位门控**：
```
ℓ_t = Σ msg_cost(EE)；仅当 ℓ_t + cost(msg) ≤ C_comm_max(S_eff, phase) 才发 EE
高风险运动/密集接触相位：EE 推迟到相位结束后，仅保留 FSS
高负荷（load_t 高）：降低 EE 解释密度、缩短句长；不减少 FSS
cause_explain 在 G2/G3 且预算允许时必选；affect_ack 仅在信念置信度足够且 hedging；
autonomy_option 只列安全内核允许的安全动作；comprehension_check 在 G3/高 unc 时触发
```

392. **证据接地、诚实共情与非操纵**：
```
E_t = 审计状态 ∪ 故障图 ∪ 当前包络 ∪ 系统能力声明
每条事实性断言 c 必须满足 ground(c, E_t)；低置信归因使用模糊限制语或省略
禁止编造原因；禁止承诺系统做不到的事；禁止将共情用于操纵/诱导过度信任
EE 审计元组 (act, b_t 快照, evidence_id, policy_version, t)；安全下限违反 = 硬失败
```

393. **模块化主循环（ModularEmpathy）**：
```
热路径（每 20ms）：
  1) 模块边界（perc/est）契约检查 O(1)；症状块融合与画像/用户信念只读缓存
  2) 安全内核独占：S_eff = max S(f_active)、FSM、包络 E(S_eff)、安全下限 sal_min
  3) 故障/等级变化 → FSS 预渲染模板抢占音频输出；EE 永不进入控制路径
  4) ContractMonitor 边界检查：违背 → 隔离 assistive 模块/热插拔；安全内核违背 → G4
  5) 全身 QP：仅消费安全内核签发的 E 与 tube margin（含 τ^trans、γ^emo）
后台（1Hz）：
  6) 用户状态信念 b_t 更新（同意时）；EE 异步规划 + 接地检查 + TTS；通信预算与相位门控
  7) f12-f20 FDI、契约重验、热插拔、恢复预案验证、审计写入
离线（每引擎轮）：
  8) 契约组合验证（A/G、拓扑序、β_inter）；两两交互测试；模块单元回归
  9) 分层竞技场（含用户态×共情策略×语言）× 证书复用回归 × 用户研究（IRB）
```

394. **预算与时延**：见产物区 0.176。热路径新增 ≈ 0.07ms（21.85 + 0.07 ≈ **21.92ms**）；FSS 预渲染首音 ≤ 100ms 且抢占；EE 异步 ≤ 20ms 规划 + TTS ≤ 500ms，不占热路径；热插拔首响 ≤ 300ms；竞技场 ≈ 864000 仿真 episodes；真机预算 200 条/轮 + 契约单元回归 200 条/轮 + 两两交互回归 60 条/轮 + 用户研究 N=24（同意可撤回）。

395. **指标与联合可靠性**：
```
模块：ContractCoverage、InteractionRisk、CertReuse、HotSwapMTTR、IsolationBreach
共情：EmpathyAccuracy（校准）、PerceivedEmpathy、AutonomySupport、Comprehension、
      TrustCalib、OverAttribution、FabricatedCause、CommOverload、EmpathyHarm
安全：FSSRecall、FSSLatency、SafetyFloorViolation（硬门控）、R^{EFT} 各项
R^{MEA} = R^{EFT} · (1 − InteractionRisk) · (1 − EmpathyHarm) · (1 − CommOverload)
门控：SafetyFloorViolation > 0 或 FabricatedCause > 0 → 本轮认证失败
所有指标按 (模块版本, 契约状态, 画像, 语言/听障, 相位, S_eff, 用户态, 共情策略) 分层报告
```

396. **实验设计 E71-E75**：见产物区 0.178。

397. **下轮遗留**：
- 契约规格本身的正确性（形式验证只能证「实现满足规格」，不能证「规格捕捉了真实语义耦合」）需要独立审阅、场景追踪与对抗性交互测试；
- 自由文本 EE 的接地检查器可判定性与完备性：模板化部分可形式保证，自由生成部分需受限文法/语义解析与人工抽检；
- 共情用户建模的长期伦理：情绪依赖、过度信任、同意撤回后的行为一致性、跨文化共情规范差异；
- 安全内核的硬件/实时实现与形式化验证（WCET、抢占、看门狗、共享扬声器仲裁的物理实现）；
- 交互风险预算 $\beta_{inter}$ 的在线校准与分布漂移检测（模块版本升级后 β_inter 是否失效）；
- 共情表达对临床/复健长期结局（依从性、焦虑、信任）的纵向随机对照证据。

398. **本轮最大风险**：见下（一句话）。

**本轮最大风险（一句话）**：模块化契约的安全证明依赖接口规格正确、交互风险可边界化且共情信念可校准——一旦契约漏掉语义耦合（共享扬声器/共享故障后验/共模噪声），或共情模块误判操作者状态并给出失真解释，系统就可能拿到「形式合规但实质失配」的证书，在安全信号与共情表达之间产生新盲区。
<!-- IDEA:END -->


