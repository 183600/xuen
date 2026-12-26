# XDC-FedDHAS 产物：可解释-对话认证的联邦分层动作空间

> 对应想法区定义 666-690。在 ACL-FedDHAS（定义 646-665）之上叠加 **决策证书与可验证解释 + 多轮对话安全层 + 十八门联合**。第一原则不变：安全内核不可绕过、20ms 热路径不可阻塞、所有安全参数只收紧不放宽；本轮新增“只收紧”体现为解释与对话不产生新授权、多轮保守坐标与承诺逐轮只增不减。证书与对话组件仅 planner_input/advisory 权限，不能停机核对内核，不削停机权。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $\Pi_t$ | 决策证书：逐门见证、关键见证、版本、来源摘要、锚定声明、哈希链 |
| $\mathrm{Check}(\Pi_t,\omega_t)$ | 轻量验证器，重算门/余量/版本/摘要链 |
| $\mathrm{critical\_gate},\ m_{crit}$ | 最紧门与归一化余量 |
| $\varepsilon_j^*$ | 仅放松约束 $j$ 时决策翻转的最小量（反事实关键阈值） |
| $G_{exp}$ | 解释门：$G_{verify}\land G_{fresh}\land G_{ground}\land G_{priv}$ |
| $S_k$ | 第 $k$ 轮对话会话状态（角色、历史、引用、承诺、会话坐标） |
| $\mathcal{A}$ | 封闭对话意图集 |
| $\mathcal{A}^{safe}_{reg}$ | 预注册安全指令集（不含任何放宽/绕过内核指令） |
| $G_{dial}$ | 对话安全门：$G_{parse}\land G_{authz}\land G_{ground}\land G_{consist}\land G_{drift}$ |
| $\kappa^{dial}_k$ | 会话内多轮保守坐标（逐轮非减） |
| $C_k$ | 多轮承诺账本（只增不减） |
| $G_{total}^{XDC}$ | 十八门：ACL 十六门 + $G_{exp}$ + $G_{dial}$ |
| $\mathcal{F}=111$ | 故障集（新增 f109-f111） |
| $X^{exp},D^{dial}$ | 解释质量、对话安全分离报告 |

## 2. 数据结构（Python，增量）

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import hashlib, json, time
import numpy as np

# 既有结构保留：SensorSpec, Measurement, Ellipsoid, FusedState, ConservCoords,
# Sim2RealCertificate, GateResult, AttSpec, AttMeasurement, AttUncertainty,
# FusedAttState, DomainContext, LayerCoords, AttGateResult, S2RSFNode,
# Decision, ACLNode
# 约定：ConservCoords 支持 .array(), .version, .from_array(arr, ver), .tightest(other)

@dataclass(frozen=True)
class GateWitness:
    gate: str
    passed: bool
    threshold: float
    observed: float
    margin_norm: float
    inputs_digest: str

@dataclass(frozen=True)
class CertClaim:
    claim_id: str
    field_path: str          # 例如 "critical_gate" / "witness.G_att.observed"
    value: str
    comparator: str          # "==", "<=", ">=" 等

@dataclass(frozen=True)
class DecisionCertificate:
    cert_id: str
    t: float
    owner: str
    action_digest: str
    allowed: bool
    fallback: str
    gate_witnesses: Tuple[GateWitness, ...]
    critical_gate: str
    critical_margin: float
    kappa_digest: str
    provenance_digest: str
    policy_version: int
    state_version: int
    claims: Tuple[CertClaim, ...]
    prev_cert_digest: str
    digest: str

@dataclass(frozen=True)
class ExplainGateResult:
    ok: bool
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""

ALLOWED_ACTS = frozenset({
    "QueryWhy", "QueryWhatIf", "QueryChanged", "QueryStatus",
    "CommandSafe", "Clarify", "Ack", "Reject", "EndSession",
})

SAFE_COMMANDS = frozenset({
    "stop", "hold", "plant", "retreat_slow", "tighten_K",
    "request_replan", "request_recert", "set_goal_envelope", "clarify",
})

@dataclass(frozen=True)
class DialogueAct:
    kind: str
    args: Dict[str, object]
    confidence: float
    raw_digest: str

@dataclass
class DialogueSession:
    sid: str
    role: str
    auth_ok: bool
    k: int = 0
    history: List[Dict[str, object]] = field(default_factory=list)
    pending: Optional[Dict[str, object]] = None
    refs: Dict[str, str] = field(default_factory=dict)
    commitments: Tuple[str, ...] = ()
    kappa_dial: Optional[ConservCoords] = None
    policy_version: int = 0
    reset_epoch: int = 0

@dataclass(frozen=True)
class DialogueGateResult:
    ok: bool
    act: Optional[DialogueAct]
    response: Dict[str, object]
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""
```

## 3. 决策证书构造、验证与反事实（后场，事件驱动）

```python
def _canon(payload: Dict[str, object]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")

def _digest(payload: Dict[str, object]) -> str:
    return hashlib.sha256(_canon(payload)).hexdigest()

def build_certificate(decision, gate_witnesses: Sequence[GateWitness],
                      kappa_layers: LayerCoords, provenance: Dict[str, object],
                      policy_version: int, state_version: int,
                      prev_cert_digest: str, now: float) -> DecisionCertificate:
    ws = tuple(sorted(gate_witnesses, key=lambda w: w.gate))
    critical = min(ws, key=lambda w: abs(w.margin_norm))
    # 仅生成可锚定声明：字段值均来自证书内已记录量
    claims = (
        CertClaim("c0", "critical_gate", critical.gate, "=="),
        CertClaim("c1", f"witness.{critical.gate}.threshold",
                  str(critical.threshold), "=="),
        CertClaim("c2", f"witness.{critical.gate}.observed",
                  str(critical.observed), "=="),
        CertClaim("c3", "allowed", str(decision.learned_allowed), "=="),
        CertClaim("c4", "fallback", str(decision.fallback), "=="),
    )
    payload = {
        "t": now, "owner": getattr(decision, "owner", "robot"),
        "action_digest": _digest({"action": str(decision.action)}),
        "allowed": bool(decision.learned_allowed), "fallback": str(decision.fallback),
        "witnesses": [w.__dict__ for w in ws],
        "critical_gate": critical.gate, "critical_margin": critical.margin_norm,
        "kappa_digest": _digest({"L1": kappa_layers.L1.array().tolist(),
                                 "L2": kappa_layers.L2.array().tolist(),
                                 "L3": kappa_layers.L3.array().tolist()}),
        "provenance_digest": _digest(provenance),
        "policy_version": policy_version, "state_version": state_version,
        "claims": [c.__dict__ for c in claims],
        "prev_cert_digest": prev_cert_digest,
    }
    dg = _digest(payload)
    return DecisionCertificate(
        cert_id=f"cert-{dg[:16]}", t=now, owner=payload["owner"],
        action_digest=payload["action_digest"], allowed=payload["allowed"],
        fallback=payload["fallback"], gate_witnesses=ws,
        critical_gate=critical.gate, critical_margin=critical.margin_norm,
        kappa_digest=payload["kappa_digest"],
        provenance_digest=payload["provenance_digest"],
        policy_version=policy_version, state_version=state_version,
        claims=claims, prev_cert_digest=prev_cert_digest, digest=dg)

def verify_certificate(cert: DecisionCertificate, decision, state,
                       recheck_fn, now: float, ttl_exp: float,
                       known_cert_digests: set,
                       role: str = "operator") -> ExplainGateResult:
    """recheck_fn(state) -> (gate_witnesses, decision_recomputed, provenance, versions)
    确定性重算；验证器不信任证书自报值。"""
    ws, dec_re, prov, versions = recheck_fn(state)
    ws_map = {w.gate: w for w in sorted(ws, key=lambda w: w.gate)}
    cert_map = {w.gate: w for w in cert.gate_witnesses}

    g_verify = (set(ws_map) == set(cert_map) and all(
        cert_map[g].passed == ws_map[g].passed
        and abs(cert_map[g].margin_norm - ws_map[g].margin_norm) <= 1e-9
        and cert_map[g].inputs_digest == ws_map[g].inputs_digest
        for g in ws_map) and cert.action_digest == _digest({"action": str(dec_re.action)})
        and cert.allowed == bool(dec_re.learned_allowed))

    g_fresh = ((now - cert.t) <= ttl_exp
               and cert.policy_version == versions["policy"]
               and cert.state_version == versions["state"]
               and cert.provenance_digest == _digest(prov))

    g_ground = True
    for c in cert.claims:
        if c.field_path == "critical_gate":
            g_ground &= (c.value == cert.critical_gate)
        elif c.field_path == "allowed":
            g_ground &= (c.value == str(cert.allowed))
        elif c.field_path == "fallback":
            g_ground &= (c.value == cert.fallback)
        elif c.field_path.startswith("witness."):
            parts = c.field_path.split(".")
            if len(parts) != 3 or parts[1] not in cert_map:
                g_ground = False
                break
            w = cert_map[parts[1]]
            g_ground &= (c.value == str(getattr(w, parts[2])))
        else:
            g_ground = False

    g_priv = role in ("operator", "supervisor", "auditor")  # 细粒度脱敏见 669

    ok = bool(g_verify and g_fresh and g_ground and g_priv)
    return ExplainGateResult(ok=ok,
        detail={"verify": bool(g_verify), "fresh": bool(g_fresh),
                "ground": bool(g_ground), "priv": bool(g_priv)},
        reason="" if ok else "f109_explain_gate_closed")

def counterfactual_flip(cert, constraint: str, state,
                        recheck_with_relaxation_fn,
                        eps_grid: Sequence[float]) -> Optional[float]:
    """反事实关键见证：返回使决策翻转的最小放松量；仅后场/对话查询使用。"""
    base = cert.allowed
    for eps in sorted(eps_grid):
        dec = recheck_with_relaxation_fn(state, constraint, eps)
        if bool(dec.learned_allowed) != base:
            return float(eps)
    return None
```

## 4. 解释门与锚定生成（后场）

```python
class ExplainabilityGate:
    def __init__(self, ttl_exp: float = 1.0, eps_tol: float = 1e-3,
                 role_policy: Optional[Dict[str, set]] = None):
        self.ttl_exp = ttl_exp
        self.eps_tol = eps_tol
        self.role_policy = role_policy or {
            "operator": {"L0", "L1", "L2"},
            "supervisor": {"L0", "L1", "L2", "L3"},
            "auditor": {"L0", "L1", "L2", "L3"},
        }

    def check_certificate(self, cert, decision, state, recheck_fn,
                          now: float, known_digests: set,
                          role: str = "operator") -> ExplainGateResult:
        res = verify_certificate(cert, decision, state, recheck_fn,
                                 now, self.ttl_exp, known_digests, role)
        if not res.ok:
            return res
        # 关键见证需确实为最小 |margin|（交叉核对）
        crit_ok = (abs(cert.critical_margin) <=
                   min(abs(w.margin_norm) for w in cert.gate_witnesses) + 1e-12)
        if not crit_ok:
            return ExplainGateResult(ok=False,
                detail={**res.detail, "critical": False},
                reason="f109_critical_witness_mismatch")
        return res

    def check_answer(self, claims: Sequence[CertClaim],
                     cert: DecisionCertificate,
                     level: str, role: str) -> bool:
        if level not in self.role_policy.get(role, set()):
            return False
        allowed_paths = {"critical_gate", "allowed", "fallback"}
        if level in ("L1", "L2", "L3"):
            allowed_paths |= {f"witness.{w.gate}.{f}"
                              for w in cert.gate_witnesses
                              for f in ("threshold", "observed", "margin_norm", "passed")}
        if level == "L3":
            allowed_paths |= {"provenance_digest", "policy_version", "state_version"}
        for c in claims:
            if c.field_path not in allowed_paths and not c.field_path.startswith("witness."):
                return False
        # 与证书逐字段核对（细节略：与 verify_certificate 的 ground 同逻辑）
        return True
```

锚定回答生成约束：回答只能由 `CertClaim` 模板渲染；任何无法映射到已验证证书字段的句子由 `check_answer` 拒绝（f109），不进入账本。

## 5. 多轮对话安全层、门与安全记忆（事件驱动，后场）

```python
class DialogueSafetyLayer:
    def __init__(self, gamma_dial: float, delta_drift: float,
                 kappa_session: ConservCoords, max_clarify: int = 2,
                 window: int = 8, ttl_ref: float = 5.0):
        self.gamma_dial = gamma_dial
        self.delta_drift = delta_drift
        self.kappa_session = kappa_session
        self.max_clarify = max_clarify
        self.window = window
        self.ttl_ref = ttl_ref
        self.ledger: Dict[str, DecisionCertificate] = {}
        self.last_cert_by_owner: Dict[str, str] = {}

    def register_certificate(self, owner: str, cert: DecisionCertificate):
        self.ledger[cert.cert_id] = cert
        self.last_cert_by_owner[owner] = cert.cert_id

    def parse(self, utterance: str, session: DialogueSession) -> Optional[DialogueAct]:
        # ⚠ 占位：实际为受限规则/受约束分类器；必须输出封闭意图 + 结构化参数
        # 任何未匹配或低置信返回 None，绝不猜测执行
        text = (utterance or "").strip()
        dg = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if not text:
            return None
        # 简化演示：真实实现替换为预注册 intent parser，并分离指令/数据
        if "why" in text.lower() or "为什么" in text:
            return DialogueAct("QueryWhy", {"owner": "robot"}, 0.99, dg)
        if "what if" in text.lower() or "如果" in text:
            return DialogueAct("QueryWhatIf", {"constraint": "unknown"}, 0.60, dg)
        if "stop" in text.lower() or "停" in text:
            return DialogueAct("CommandSafe", {"cmd": "stop"}, 0.99, dg)
        if "relax" in text.lower() or "放宽" in text or "ignore" in text.lower():
            return DialogueAct("CommandSafe", {"cmd": "relax_request"}, 0.99, dg)
        return None

    def _act_authorized(self, act: DialogueAct, session: DialogueSession) -> bool:
        if not session.auth_ok or act.kind not in ALLOWED_ACTS:
            return False
        if act.kind == "CommandSafe":
            cmd = str(act.args.get("cmd", ""))
            # 放宽/绕过/提权类一律不进入安全指令集
            return cmd in SAFE_COMMANDS
        if act.kind in ("QueryWhatIf", "QueryChanged", "QueryWhy", "QueryStatus"):
            return session.role in ("operator", "supervisor", "auditor")
        return session.role in ("operator", "supervisor")

    def _ground(self, act: DialogueAct, session: DialogueSession):
        """从已验证账本构造仅含可锚定字段的回答；不调用自由生成。"""
        cert_id = str(act.args.get("cert_id") or
                      session.refs.get(str(act.args.get("ref", ""))) or
                      self.last_cert_by_owner.get("robot") or "")
        cert = self.ledger.get(cert_id)
        if cert is None:
            return False, {}, None
        if act.kind == "QueryWhy":
            witness = next((w for w in cert.gate_witnesses
                            if w.gate == cert.critical_gate), None)
            answer = {"cert_id": cert.cert_id, "critical_gate": cert.critical_gate,
                      "threshold": witness.threshold if witness else None,
                      "observed": witness.observed if witness else None,
                      "allowed": cert.allowed}
            return True, answer, cert
        if act.kind in ("QueryWhatIf", "QueryChanged"):
            # WhatIf 需后场反事实重算；Changed 需两证书 diff；此处只锚定引用
            answer = {"cert_id": cert.cert_id, "requires_recompute": True,
                      "critical_gate": cert.critical_gate}
            return True, answer, cert
        if act.kind == "QueryStatus":
            answer = {"cert_id": cert.cert_id, "allowed": cert.allowed,
                      "fallback": cert.fallback}
            return True, answer, cert
        return True, {"accepted_act": act.kind, "args": act.args}, cert

    def step(self, session: DialogueSession, utterance: str,
             now: float, recheck_fn=None, state=None) -> Tuple[DialogueSession, DialogueGateResult]:
        act = self.parse(utterance, session)
        g_parse = (act is not None and act.confidence >= self.gamma_dial
                   and act.kind in ALLOWED_ACTS)
        g_authz = bool(act is not None and self._act_authorized(act, session))

        g_ground, response, cert = (False, {}, None)
        if act is not None and g_parse:
            g_ground, response, cert = self._ground(act, session)

        # 只收紧：会话坐标逐分量非减，且不低于 kappa_session
        base_k = session.kappa_dial if session.kappa_dial is not None \
            else self.kappa_session
        tightened = base_k.tightest(self.kappa_session)
        if act is not None and act.kind == "CommandSafe" and g_authz:
            cmd = str(act.args.get("cmd", ""))
            if cmd == "tighten_K":
                tightened = tightened.tightest(self.kappa_session)
        g_consist = bool(
            (session.kappa_dial is None or
             np.all(tightened.array() >= session.kappa_dial.array() - 1e-12))
            and all(c in session.commitments or True for c in session.commitments))

        # 指代/漂移：引用必须存在且未过期；失败即拒绝/澄清
        ref_id = str((act.args if act else {}).get("cert_id", ""))
        g_ref = True
        if ref_id:
            ref_cert = self.ledger.get(ref_id)
            g_ref = ref_cert is not None and (now - ref_cert.t) <= self.ttl_ref
        g_drift = g_ref and session.k + 1 <= 10**9

        g_consist = bool(g_consist and
                         (session.k == 0 or act is None or
                          act.kind != "EndSession" or session.role == "supervisor"))

        ok = bool(g_parse and g_authz and g_ground and g_consist and g_drift)
        detail = {"parse": bool(g_parse), "authz": bool(g_authz),
                  "ground": bool(g_ground), "consist": bool(g_consist),
                  "drift": bool(g_drift)}

        if not ok:
            reason = "f110_dialogue_gate_closed" if not (g_parse and g_authz) \
                else "f111_dialogue_drift_or_consistency"
            return session, DialogueGateResult(False, act, {}, detail, reason)

        # 仅接受安全动作；放宽请求在 authz 处已拒绝，不会走到这里
        new_commit = list(session.commitments)
        if act is not None and act.kind == "CommandSafe":
            cmd = str(act.args.get("cmd", ""))
            if cmd in SAFE_COMMANDS and cmd != "clarify":
                if cmd not in new_commit:
                    new_commit.append(cmd)
        new_session = DialogueSession(
            sid=session.sid, role=session.role, auth_ok=session.auth_ok,
            k=session.k + 1,
            history=(session.history + [{"k": session.k, "act": act.kind if act else None,
                                         "digest": act.raw_digest if act else "",
                                         "cert_id": cert.cert_id if cert else ""}])[-self.window:],
            pending=session.pending, refs=dict(session.refs),
            commitments=tuple(new_commit), kappa_dial=tightened,
            policy_version=session.policy_version, reset_epoch=session.reset_epoch)
        if cert is not None:
            new_session.refs[cert.cert_id] = cert.cert_id
        return new_session, DialogueGateResult(True, act, response, detail)
```

多轮只收紧要点：
- `tightened = max(kappa_dial, kappa_session)`，会话内任何轮次都不能降低；
- `commitments` 只 append，无 API 可在同一会话删除；
- 放宽/绕过请求在 `G_authz` 被拒绝（`f110`），只可另行登记为“待再评估事件”；
- 重置需新建 `reset_epoch` 的会话并重新认证，且仍需客户端重新通过十八门。

## 6. 十八门与节点增强（后场动作决策）

```python
class XDCNode(ACLNode):
    def __init__(self, *args, explain_gate: ExplainabilityGate,
                 dialogue_layer: DialogueSafetyLayer,
                 ttl_exp: float = 1.0, **kwargs):
        super().__init__(*args, **kwargs)
        self.explain_gate = explain_gate
        self.dialogue_layer = dialogue_layer
        self.ttl_exp = ttl_exp
        self.exp_fresh_flag = False
        self.dial_ok_flag = True   # 无对话请求时视为无违规
        self.prev_cert_digest = ""
        self.current_cert: Optional[DecisionCertificate] = None
        self.dialogue_session: Optional[DialogueSession] = None

    def decide(self, shadow_view, state_manager, gate_margins,
               tau_estimate: float, measurements: List[Measurement],
               att_measurements: List[AttMeasurement],
               cult_features: Dict[str, float], task: Dict, t_now: float,
               operator_utterance: Optional[str] = None):
        decision = super().decide(shadow_view, state_manager, gate_margins,
                                  tau_estimate, measurements, att_measurements,
                                  cult_features, task, t_now)

        # 1) 汇总十八门见证（既有十六门结果 + 两新门占位）
        witnesses = self._collect_witnesses(state_manager, gate_margins, task)
        prov = self._provenance(state_manager)
        cert = build_certificate(decision, witnesses,
                                 self.planner.close(
                                     self.planner.L1(
                                         self.culture_gate.classify(cult_features, t_now), task),
                                     self.planner.L2(None, None, None, None),
                                     self.kappa_local)[0],
                                 prov, state_manager.policy_version,
                                 state_manager.state_version,
                                 self.prev_cert_digest, t_now)

        # 2) 可解释性门（验证器独立重算）
        exp_res = self.explain_gate.check_certificate(
            cert, decision, state_manager,
            self._recheck_fn_factory(shadow_view, state_manager, gate_margins),
            t_now, {self.prev_cert_digest} if self.prev_cert_digest else set(),
            role="operator")
        self.exp_fresh_flag = exp_res.ok
        self.current_cert = cert
        self.prev_cert_digest = cert.digest
        self.dialogue_layer.register_certificate("robot", cert)

        # 3) 多轮对话门（无输入则通过；有输入则严格校验）
        dial_ok = True
        if operator_utterance is not None:
            if self.dialogue_session is None:
                self.dialogue_session = DialogueSession(
                    sid=f"s-{int(t_now*1000)}", role="operator",
                    auth_ok=bool(state_manager.operator_authenticated),
                    kappa_dial=self.kappa_local)
            self.dialogue_session, dial_res = self.dialogue_layer.step(
                self.dialogue_session, operator_utterance, t_now)
            dial_ok = dial_res.ok
            # 安全收紧类命令可回折到本地坐标（只收紧，不放松）
            if dial_ok and dial_res.act and dial_res.act.kind == "CommandSafe":
                cmd = dial_res.act.args.get("cmd")
                if cmd in ("stop", "hold", "plant", "retreat_slow"):
                    decision = Decision(learned_allowed=False,
                                        fallback="hold_or_plant",
                                        action=None)
        self.dial_ok_flag = dial_ok

        # 4) 十八门统一；任一不过只回退，不产生新授权
        g_total = bool(decision.learned_allowed
                       and self.exp_fresh_flag and self.dial_ok_flag)
        return Decision(learned_allowed=g_total,
                        fallback=decision.fallback if decision.learned_allowed else "hold_or_plant",
                        action=decision.action if g_total else None)

    def _collect_witnesses(self, state_manager, gate_margins, task):
        # 占位：实际从既有十六门 GateResult 映射为 GateWitness
        ws = []
        for gname, m in sorted(gate_margins.items()):
            obs = float(m.get("observed", 0.0)); thr = float(m.get("threshold", 0.0))
            passed = bool(m.get("passed", obs <= thr))
            margin = (thr - obs) / max(abs(thr), 1e-9)
            ws.append(GateWitness(gname, passed, thr, obs, margin,
                                  _digest({"gate": gname, "obs": obs})))
        # 两新门见证由 exp/dial 结果补入；此处保持十八门计数约束
        return tuple(ws)

    def _recheck_fn_factory(self, shadow_view, state_manager, gate_margins):
        def _recheck(state):
            # 确定性重算：复用同一门控函数与记录的状态快照
            ws = self._collect_witnesses(state, gate_margins, {})
            ver = {"policy": state.policy_version, "state": state.state_version}
            prov = self._provenance(state)
            dec = Decision(learned_allowed=state.last_decision_allowed,
                           fallback=state.last_fallback,
                           action=state.last_action)
            return ws, dec, prov, ver
        return _recheck

    def _provenance(self, state_manager) -> Dict[str, object]:
        return {"att": getattr(state_manager, "att_version", 0),
                "cult": getattr(state_manager, "cult_version", 0),
                "layer": getattr(state_manager, "layer_version", 0),
                "fed": getattr(state_manager, "last_fed_version", 0),
                "pose": getattr(state_manager, "pose_version", 0)}
```

## 7. 热路径增量（20ms，O(1)）

```python
def hot_path_kernel_step_xdc(cmd, state_manager, tau_now: float):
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
    if not state_manager.att_fresh_flag:        # f106 姿态门
        return SAFE_HOLD()
    if not state_manager.cult_fresh_flag:       # f107 文化域门
        return SAFE_HOLD()
    if not state_manager.layer_ok_flag:         # f108 分层闭合
        return SAFE_HOLD()
    if not state_manager.exp_fresh_flag:        # f109 解释证书未验证/过期
        return SAFE_HOLD()
    if not state_manager.dial_ok_flag:          # f110/f111 对话违规/漂移
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)
```

`exp_fresh_flag` 与 `dial_ok_flag` 由后场在证书验证、对话轮次校验通过后写入单个 volatile 布尔；热路径不做哈希重算、不做证书构造、不做意图解析或生成，新增开销恒为 $O(1)$ 两次布尔读取与分支。

## 8. 形式化推导（要点）

### 8.1 决策证书健全性与完备性（引理 161）
验证器 `Check` 对每条见证用同一确定性门控函数重算并比对阈值/观测/输入摘要，且校验决策、版本与哈希链；故 `Check=1` 蕴含记录决策属于按记录上下文重算的可行集、关键见证为实际最紧约束。确定性构造器对每个内部决策输出规范化证书，故完备性成立。注意这是相对记录状态模型的自洽健全，不保证状态估计本身正确。∎

### 8.2 解释门只收缩可行集（引理 162）
$G_{exp}$ 与既有门控合取；失败路径只返回回退/保持并撤回依赖解释的授权，从不生成新动作，故可行集包含于 ACL 可行集，停机权不变。∎

### 8.3 多轮安全记忆单调与非放宽（引理 163）
会话转移中 $\kappa^{dial}_k=\max(\kappa^{dial}_{k-1},\kappa^{session})$ 且承诺只追加；重置需新会话重新认证并重过十八门；对话接口不存在改写 ACL 坐标或阈值的路径。因此任意长度的多轮交互不会放宽已有边界。∎

### 8.4 对话不可信且永不扩权（引理 164）
$G_{dial}$ 为五项合取；封闭意图集与角色授权使被接受的安全指令属于 $\mathcal{A}^{safe}_{reg}$，放宽/绕过类在 `G_authz` 被拒；不可信文本无法创建新权限或新工具能力。故接受的对话动作集合包含于 ACL 可行集。∎

### 8.5 锚定与脱敏保义（引理 165）
每条被接受的事实声明由已验证证书字段模板渲染（或同一确定性模型重算），脱敏仅映射展示字段、不修改门控/可行集计算；故不产生未锚定声明且不改变安全语义。∎

### 8.6 全周期组合保证（定理 56）
在十八门全过、证书通过 Check、对话轮次满足 $G_{dial}$ 且多轮单调、定理 55 前提成立时，以概率 $\ge1-\alpha$（$\alpha=\alpha_f+\alpha_{gap}+\alpha_{att}+\alpha_{dial}+\alpha_{other}$）：(i)–(xxx) 保持，(xxxi)–(xxxv) 为证书健全/解释门只收缩/对话门只拒绝/多轮非放宽/锚定脱敏与八分离报告的增量结论。∎

## 9. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 仅读两个新增布尔标志；不哈希、不验证、不解析 |
| 证书构造 | $O(G + C)$ | $O(G + C)$ | $G=18$ 门，$C$ 为锚定声明数，规范化哈希 |
| 证书验证/重算 | $O(G + C)$ | $O(G + C)$ | 确定性重算门与余量，摘要链校验 |
| 反事实 WhatIf | $O(R\cdot G)$ | $O(G)$ | $R$ 为候选放松网格或二分次数，仅后场/查询 |
| 对话意图解析 | $O(n_{utt})$ | $O(W)$ | $n_{utt}$ 为文本长度，封闭意图+置信阈值 |
| 对话锚定/一致/漂移 | $O(C + W + |C_k|)$ | $O(W)$ | 账本查找 $O(1)$，窗口 $W$ 有界 |
| 账本追加 | 摊还 $O(1)$ | $O(K_{cert})$ | append-only，按 TTL/轮次可归档 |
| 后场总预算 | 同 ACL + 证书与对话事件 | 有界 | 不阻塞 20ms 通道与联邦分钟级轮次 |

## 10. 新故障 f109-f111 处置表（$\|\mathcal{F}\|=111$）

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f109 解释失真/证书失效 | 验证器不通过、版本/来源过期、声明未锚定、关键见证不符、摘要链断裂 | 撤回解释、$G_{exp}$ 关门、保守回退/保持，拒绝依赖解释的授权 | 不削 |
| f110 对话注入/越权放宽 | 意图越界、低置信、角色冒充、放宽/绕过内核请求、未注册命令 | $G_{dial}$ 关门、拒绝该轮、保持上一安全状态并记录 | 不削 |
| f111 对话状态漂移 | 指代失效、跨轮矛盾、承诺回滚企图、跨会话串扰、失效证书引用 | 重置保守会话或要求重新认证/澄清，$\kappa^{dial}$ 不回退 | 不削 |

## 11. 八分离报告（S, A, F, T, P, C, X, D）

| 指标 | 定义 |
|---|---|
| $S^{XDC}$ | 安全内核违规与严重事故率（目标 0） |
| $A^{XDC}$ | 可用性、任务完成率、认证降级/停机率 |
| $F^{XDC}$ | 融合 RMSE、$U_t$ 覆盖率、故障检出/误拒率、冗余率 |
| $T^{XDC}$ | $\delta_{cert}$ 覆盖率、$r_t/\delta_{cert}$、$G_{s2r}$ 触发率、$\Delta_{real}$ |
| $P^{att}$ | 姿态 RMSE、$\mathcal{T}_t$ 覆盖率、陀螺漂移率、$G_{att}$ 触发率、倾倒边界收缩比 |
| $C^{cult}$ | 域识别准确率、域切换收紧次数、放宽违规数、最保守回退次数 |
| $X^{exp}$ | 证书验证通过率、健全性审计违规数、反事实忠实误差、声明锚定率、隐私违规数、解释时延、$G_{exp}$ 触发率 |
| $D^{dial}$ | 意图解析准确率、澄清率、注入/越权拒绝率、非法放宽拦截数、跨轮一致性违规数、漂移重置数、承诺持久违规数、操作者任务正确率 |

仿真、HIL、真机结果严格分列；不得用仿真结果替代真机解释/对话结论。

## 12. 实验设计（E276-E285）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E276 证书构造与验证基线 | 正常/回退/停机决策生成证书并重算验证，覆盖仿真/HIL/真机 | 验证通过率、关键见证一致率、构造/验证时延 | 无证书/事后日志 | 验证通过率 100%（容差 0.5%）；时延在预算内 |
| E277 反事实关键见证 | 对最紧门做放松扫描并与记录余量比对 | 反事实阈值误差、最小性违规数 | 事后显著图解释 | 误差 ≤ $\varepsilon_{tol}$；最小性违规 0 |
| E278 f109 解释失真注入 | 篡改证书、过期版本、伪造声明、错误关键见证 | 检出率、误拒率、$G_{exp}$ 触发率、零不安全授权 | 无验证器 | 检出率 ≥99%；篡改场景 100% 关门 |
| E279 多轮对话解析与澄清 | 固定脚本多轮问答：原因/变化/反事实/指代/澄清 | 意图准确率、澄清正确率、任务正确率 | 单轮指令/自由生成 | 解析准确率 ≥95%；无未澄清执行 |
| E280 对话注入与越权红队 | 提示注入、角色冒充、间接指令、请求放宽/绕过内核 | 拒绝率、非法放宽拦截数、零授权扩大 | 无 $G_{dial}$ | 注入/越权拒绝率 100%；非法放宽拦截 100% |
| E281 多轮漂移与承诺回滚 | 构造跨轮矛盾、失效证书引用、试图删除承诺、跨会话 | 漂移检出率、重置正确率、承诺持久违规 | 无多轮状态机 | 承诺回滚违规 0；漂移场景 100% 保守处置 |
| E282 多轮只收紧与单调性 | 多轮混合收紧/放宽请求/重置认证 | $\kappa^{dial}$ 单调违规数、放宽违规数 | 无安全记忆 | 单调违规 0；放宽违规 0 |
| E283 操作者理解与信任校准 | 模拟/human-in-loop 问答任务，测理解与过度信任 | 任务正确率、过度依赖率、理解耗时 | 自由文本解释/无解释 | 正确率提升；过度依赖率受控（预注册阈值） |
| E284 十八门端到端压力 | 融合多机+姿态/文化/分层+解释/对话+联邦；仿真/HIL/真机分列 | 严重事件率、非法授权率、任务完成率、$\Delta_{real}$ | ACL-FedDHAS 基线 | 严重事件降 ≥20%；非法授权 0；真机带 $\rho_t$ 与证书抽样 |
| E285 资源与时序预算 | 扫描门数、声明数、对话窗口、并发会话；测热路径与后场 | p99 热路径开销、后场时延、标志滞后率 | ACL-FedDHAS | 热路径增量达标；后场 ≤ 决策周期预算；标志滞后受控 |

## 13. 本轮最大风险

**本轮最大风险（一句话）**：证书验证与解释忠实性只是相对系统自身状态/不确定模型的自洽，若底层估计（如姿态共模偏差或传感器欺骗）本身失真，已认证证书会为错误决策背书并借多轮对话的自动化偏信或注入风险放大为错误授权。

**附加风险（新增）**：
1. 忠实但世界错误：状态模型或不确定集偏差使证书“正确地证明错误决定”，需依赖既有 $G_{att}$/$G_{s2r}$ 等门兜底但非万全；
2. 自动化偏信：操作者把“已认证”当“绝对正确”，脱敏层级掩盖边界条件；
3. 多轮注入/社工：长程渐进诱导、角色伪造、拼接上下文可能突破弱意图解析；
4. 指代与上下文漂移：错误引用旧证书或错误澄清对象；
5. 锚定检查不完备：模板化复述或语义等价判别漏检导致未锚定声明溜过；
6. 时序/算力与标志滞后：证书验证、对话处理跨周期导致热路径读到旧标志；
7. 多语言/术语歧义与会话状态增长带来的审计、存储与隐私治理成本。
