<!-- ARTIFACT:START -->
# 产物区

## 0.170 EcoROS2-Arena 符号定义扩展（本轮新增）

继承 EmotiveFaultTolerant-Arena（0.157-0.169）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $Q_j, D_j, a^{max}_j$ | 安全关键 topic $j$ 的 ROS2 QoS 契约、deadline、最大消息年龄 |
| $q_j(t), T_{safe}$ | 单 topic 契约成立标志、安全关键 topic 集合 |
| $\ell_t, L^{cert}_{1-\delta}$ | 端到端时延样本、按 key 分箱的 conformal 时延上界 |
| $\Delta^{dead}_t, h^{rt}_t$ | deadline 余量、时延/QoS 屏障标志 |
| $P_{comp}, P_{act}, P_{comm}, P_{sens}$ | 计算/动作/通信/传感功率分量 |
| $f_{cpu}, E_t, E^{res}, B^{cert}_{1-\delta_e}$ | CPU 频点、电量状态、储备电量、能量 conformal 上界 |
| $s^{E}_t, h^{eco}_t$ | 能量 slack、能耗屏障标志 |
| $E \in \{E0..E3\}$ | 能耗服务等级：正常/节能/低功耗/储备停机 |
| $O_{safe}(t), F_{safe}(t)$ | 安全可行运行点集合、安全频点集合 |
| $\mathrm{SEV}$ | 安全-能耗替换违规数（必须恒为 0） |
| $\rho_{res}, \hat\rho_{res}, \mathrm{LLR}^{res}$ | 资源共模系数、其估计、独立性序贯检验统计量 |
| $f_{19}, f_{20}, f_{21}, f_{22}, f_{23}, f_{24}$ | QoS 不匹配、deadline/积压、时钟失效、电量越界、热节流、资源共模（新增故障类） |
| $|F| = 24$ | 故障集扩展到 24 类，覆盖张量 f 维扩到 24 |
| $\eta^{rt}, \eta^{eco}$ | 时延/QoS 屏障漏报率、能耗屏障越界概率 |
| $\Phi_{qos}, \Phi_{rt}, \Phi_{eco}$ | 新增 Arena 原语：QoS 契约、时延证书、能耗证书与词序选择 |
| $Ph' = Ph \cup \{\Phi_{qos}, \Phi_{rt}, \Phi_{eco}\}$ | 扩展原语库，第9轮四原语零重写复用 |
| $\mathrm{EnergyFairGap}$ | 跨画像/任务分层的能耗退化公平间隔 |
| $R^{EcoROS}$ | 第10轮联合指标 |

## 0.171 ROS2 QoS 契约与监督节点

```python
class Ros2QoSContract:
    """定义 386：安全关键 topic 的 QoS 契约；热路径 O(1) 检查 + 后台复核"""
    def __init__(self, topic, deadline, age_max,
                 reliability="reliable", durability="volatile",
                 liveliness="automatic", history_depth=10):
        self.topic, self.D, self.age_max = topic, deadline, age_max
        self.qos = dict(reliability=reliability, durability=durability,
                        liveliness=liveliness, history=history_depth)
        self.last_rx, self.last_stamp = None, None
        self.deadline_miss = deque(maxlen=200)

    def check(self, t_rx, stamp, offered_qos, mon_clock):
        """返回 (contract_ok, fault_cls)；违约即映射 f19/f20/f21"""
        # QoS 不匹配：发布者/订阅者配置不一致（f19）
        mismatch = any(offered_qos.get(k) != v for k, v in self.qos.items()
                       if k in ("reliability", "durability", "liveliness"))
        if mismatch:
            audit_log("qos_mismatch", {"topic": self.topic,
                                       "offered": offered_qos, "want": self.qos,
                                       "t": mon_clock()})
            return False, "f19"
        # 时间戳回退或与单调钟偏差过大（f21）——时钟失效时不信任全局时间
        if stamp < (self.last_stamp if self.last_stamp is not None else -inf):
            return False, "f21"
        if abs(mon_clock() - stamp) > 0.05:
            return False, "f21"
        # deadline / 消息年龄（f20）
        age = mon_clock() - stamp
        if self.last_rx is not None and (mon_clock() - self.last_rx) > self.D:
            self.deadline_miss.append(mon_clock() - self.last_rx)
            return False, "f20"
        if age > self.age_max:
            self.deadline_miss.append(age)
            return False, "f20"
        self.last_rx, self.last_stamp = mon_clock(), stamp
        return True, None


class Ros2Supervisor:
    """定义 386：监督全部安全关键 topic；生命周期节点 + deadline watchdog"""
    def __init__(self, contracts):
        self.contracts = contracts
        self.offered = {}
        self.clock_ok = True

    def hot_check(self, msg_topic, t_rx, stamp, offered_qos, mon_clock):
        c = self.contracts[msg_topic]
        ok, f = c.check(t_rx, stamp, offered_qos, mon_clock)
        if not ok and f == "f21":
            self.clock_ok = False
        return ok, f

    def background_review(self, subscription_counts, liveliness, clock_skew):
        """后台 1Hz：订阅数/liveliness/时钟偏差；违约入审计并触发 F-SLA"""
        bad = []
        for topic, c in self.contracts.items():
            if subscription_counts.get(topic, 0) < 1 or not liveliness.get(topic, True):
                bad.append((topic, "f19"))
            if abs(clock_skew.get(topic, 0.0)) > 0.05:
                bad.append((topic, "f21"))
        return bad
```

```python
class DeadlineCertificate:
    """定义 387：按 (画像, 负载档, 频点档, rmw 配置) 分箱的端到端时延 conformal 上界"""
    def __init__(self, alpha_rt=0.01, n_min=200):
        self.alpha_rt, self.n_min = alpha_rt, n_min
        self.cal = {}

    def fit(self, key, latencies):
        self.cal[key] = np.sort(np.asarray(latencies, dtype=float))

    def bound(self, key):
        cal = self.cal.get(key)
        if cal is None or len(cal) < self.n_min:
            return None                    # 未校准 → 回退保守标称界并降级
        k = int(math.ceil((len(cal) + 1) * (1.0 - self.alpha_rt))) - 1
        return float(cal[min(k, len(cal) - 1)])

    def slack(self, key, D, L_comm, L_act, margin):
        """Δ^{dead}；返回 None 表示该键未校准，必须回退保守模式"""
        L = self.bound(key)
        if L is None:
            return None
        return float(D - L - L_comm - L_act - margin)

    def deadline_ok(self, key, D, L_comm, L_act, margin):
        s = self.slack(key, D, L_comm, L_act, margin)
        return s is not None and s >= 0.0
```

要点：频点档 $b_f$、负载档 $r$ 必须进入 key——DVFS 改变计算时延、热节流改变执行器吞吐，跨档样本不可交换，旧证书不得跨档复用（引理 85）。

## 0.172 能耗模型、能量证书与储备屏障

```python
class EnergyBudget:
    """定义 388：功率模型 + 分箱能量 conformal 证书 + 储备屏障"""
    def __init__(self, E_reserve=0.12, alpha_e=0.05, n_min=100,
                 c_dyn=12.0, p_static=3.0, c_act=2.5, c_comm=0.8,
                 c_sens=0.3, f_ref=1.0):
        self.E_res, self.alpha_e, self.n_min = E_reserve, alpha_e, n_min
        self.c_dyn, self.p_static = c_dyn, p_static
        self.c_act, self.c_comm, self.c_sens = c_act, c_comm, c_sens
        self.f_ref = f_ref
        self.cal = {}

    def power(self, f_cpu, u_cpu, v, a, comm_bw, sens_rate):
        """W；DVFS 三次项 + 动作/通信/传感线性项"""
        p_comp = self.p_static + self.c_dyn * (f_cpu / self.f_ref) ** 3 * u_cpu
        return float(p_comp + self.c_act * abs(a) * abs(v)
                     + self.c_comm * comm_bw + self.c_sens * sens_rate)

    def fit_energy(self, key, episode_energies):
        self.cal[key] = np.sort(np.asarray(episode_energies, dtype=float))

    def cert_bound(self, key):
        cal = self.cal.get(key)
        if cal is None or len(cal) < self.n_min:
            return None                    # 未校准 → 保守上界 + E 档下降
        k = int(math.ceil((len(cal) + 1) * (1.0 - self.alpha_e))) - 1
        return float(cal[min(k, len(cal) - 1)])

    def slack(self, E_now, E_need_hat, key):
        """s^E：储备屏障（沿定义 388）"""
        B = self.cert_bound(key)
        if B is None:
            return None
        return float((E_now - self.E_res - E_need_hat - B) / max(B, 1e-6))
```

## 0.173 能耗感知服务等级与「安全不可替换」词序优化

```python
ECO_SCALE = {"E0": 1.0, "E1": 0.85, "E2": 0.65, "E3": 0.0}


class LexicographicEcoOptimizer:
    """定义 389：先在安全可行集内，再最小化能耗；SEV 硬断言 = 0"""
    def __init__(self, freq_grid=(0.6, 0.8, 1.0), horizon=600.0,
                 control_period=0.02):
        self.freq_grid, self.H = freq_grid, horizon
        self.T = control_period
        self.sev_count = 0

    def safe_operating_set(self, G_env, persona, fb_health, deadline_cert,
                           key_fn, E_need_hat, energy_model):
        """O_safe：安全包络 → 时延证书 → 能耗档，全部为包含关系（只收紧）"""
        base = envelope_with_transparency(G_env, persona, fb_health)  # 复用 Φ_envelope
        O = []
        for f_cpu in self.freq_grid:
            key = key_fn(persona.name, f_cpu)          # 含负载/频点/rmw 档
            if not deadline_cert.deadline_ok(key, D=base["D_control"],
                                             L_comm=base["L_comm"],
                                             L_act=base["L_act"],
                                             margin=base["margin"]):
                continue                               # 该频点不得进入 O_safe
            for e_name, scale in ECO_SCALE.items():
                if scale == 0.0:
                    continue                           # E3 为停机档，不在正常集
                env = dict(base)                       # 只能从安全包络派生
                env["v_max"] = scale * base["v_max"]
                env["probe_rate"] = scale * base["probe_rate"]
                env["sens_rate"] = scale * base["sens_rate"]
                env["control_period"] = min(self.T / max(scale, 0.5), 0.04)
                env["eco_level"], env["f_cpu"] = e_name, f_cpu
                assert self._subset(env, base)         # 安全包络包含性硬断言
                O.append(env)
        return O, base

    @staticmethod
    def _subset(env, base):
        """E_eco ⊆ E_safe：能耗档只能收紧性能/舒适度，不能放宽安全界"""
        return (env["v_max"] <= base["v_max"] + 1e-12
                and env["contact_tasks"] <= base["contact_tasks"]
                and env["probe_rate"] <= base["probe_rate"] + 1e-12
                and env["tau_trans"] >= base["tau_trans"] - 1e-12)

    def choose(self, O_safe, energy_model, task_proxy):
        if not O_safe:
            return None, 0.0                       # 空集 → G 降级 / G4 停机
        def pred(env):
            return (energy_model.power(env["f_cpu"], 0.8, env["v_max"], 0.0,
                                       1.0, env["sens_rate"])
                    * self.H * task_proxy(env))
        env_best = min(O_safe, key=pred)
        return env_best, pred(env_best)

    def audit_decision(self, fault_cls, G, env, lat_cert, en_cert, t):
        audit_log("eco_decision", {
            "fault": fault_cls, "G": G, "E": env["eco_level"],
            "f_cpu": env["f_cpu"], "latency_cert": lat_cert,
            "energy_cert": en_cert, "sev": 0, "t": t})
```

要点：若低电量/热节流使 `choose` 返回 `None`，主循环必须走 G 降级或 G4 受控停机，而不是调用 `E3` 放宽包络继续任务——这是「安全不可替换」的算法化表达（引理 86）。

## 0.174 时延-能耗耦合的频点选择

```python
def select_safe_frequency(deadline_cert, key_fn, persona_name, D,
                          L_comm, L_act, margin, freq_grid, energy_model,
                          u_cpu=0.8):
    """定义 390：f* = argmin_{f ∈ F_safe} P(f)·T_task(f)；F_safe 空 → f23"""
    F_safe = [f for f in freq_grid
              if deadline_cert.deadline_ok(key_fn(persona_name, f),
                                           D, L_comm, L_act, margin)]
    if not F_safe:
        return None, "f23"                     # 必须 G 降级/降率，不得继续
    f_star = min(F_safe, key=lambda f: energy_model.power(
        f, u_cpu, 0.5, 0.0, 1.0, 1.0))
    return f_star, None


def thermal_fdi(temp_c, temp_max, freq_avail, f_min_safe, hyst=2.0):
    """定义 390：热节流 FDI；频点上界跌破 F_safe 下界即 f23"""
    if temp_c >= temp_max - hyst and freq_avail < f_min_safe:
        return True
    return False
```

## 0.175 资源共模因子 f24 与独立性证书

```python
class ResourceIndependenceCert:
    """定义 391：资源压力 R_t 与多通道异常 A_t 的在线序贯独立性检验"""
    def __init__(self, rho_max=0.15, alpha=0.05, window=128, n_min=200):
        self.rho_max, self.alpha, self.window, self.n_min = \
            rho_max, alpha, window, n_min
        self.R = deque(maxlen=window)
        self.A = deque(maxlen=window)
        self.rho_hat, self.certified = 0.0, True

    def pressure(self, cpu_contention, thermal_loss, power_spike, backlog):
        return np.array([cpu_contention, thermal_loss, power_spike, backlog],
                        dtype=float)

    def update(self, R_t, multi_channel_anomaly):
        self.R.append(np.asarray(R_t, dtype=float))
        self.A.append(1.0 if multi_channel_anomaly else 0.0)
        if len(self.R) < self.n_min:
            return self.certified, self.rho_hat, "insufficient"
        R = np.array(self.R); A = np.array(self.A)
        r_scalar = R.mean(axis=1)
        r_scalar = (r_scalar - r_scalar.mean()) / (r_scalar.std() + 1e-9)
        a_z = (A - A.mean()) / (A.std() + 1e-9)
        self.rho_hat = float(np.clip(np.mean(r_scalar * a_z), -1.0, 1.0))
        # 序贯 LLR（Bernoulli-相关近似）：ρ̂ > ρ_max 且超过阈值即拒绝 H0
        llr = len(self.A) * (self.rho_hat - self.rho_max) / 0.05
        if self.rho_hat > self.rho_max and llr > math.log(1.0 / self.alpha):
            self.certified = False
            audit_log("resource_independence_rejected", {
                "rho_hat": self.rho_hat, "llr": float(llr),
                "declaration": "conservative_box_only", "t": now()})
            return False, self.rho_hat, "rejected"
        self.certified = self.rho_hat <= self.rho_max
        return self.certified, self.rho_hat, "ok"

    def declaration_strength(self):
        """独立性成立 → 保留前轮联合界；拒绝 → 仅保守箱 + 收紧包络"""
        return "phase_level_FAR" if self.certified else "conservative_box_only"
```

## 0.176 扩展 F-SLA（f19-f24，|F|=24）

```python
class RosEcoFaultService(FaultServiceLevel):
    """定义 392：在 EmotiveFaultTolerant F-SLA 上加入 ROS2/能耗故障类"""
    N_FAULTS = 24

    def __init__(self):
        super().__init__()
        self.S_map.update({
            "f19": ("G2", "qos_profile_matched",
                    "重配 QoS + 回退安全通道", "QoS 自检 + 稳定窗"),
            "f20": ("G3", "deadline_cert_restored",
                    "降低控制率 + 保守包络", "连续 n 窗 deadline 达标"),
            "f21": ("G2", "clock_synced",
                    "单调钟回退 + 保守超时", "NTP/PTP 自检 + 偏差 ≤ 50ms"),
            "f22": ("G2", "energy_reserve_restored",
                    "E2 节能模式 + 语音说明", "电量 ≥ 储备 + 充电确认"),
            "f23": ("G2", "thermal_ok + freq_in_F_safe",
                    "频点/周期重选", "热状态恢复 + 目标键 index 命中"),
            "f24": ("G3", "resource_independence_cert",
                    "资源共模保守箱 + 收紧", "独立性序贯检验通过"),
        })
        # f22 储备击穿 → G4 受控停机（由状态机 tick 覆盖）

    def reserve_breached(self, E_now, E_res):
        return E_now <= E_res

    def recovery_ok(self, f, evidence):
        if f == "f22" and self.reserve_breached(evidence.get("E_now", 1.0),
                                                evidence.get("E_res", 0.0)):
            return False                       # 未充电不许恢复
        return super().recovery_ok(f, evidence)
```

## 0.177 扩展原语库 Ph' 与组合验证

```python
PRIMITIVES_PRIME = {
    # 第9轮四原语：接口原样复用，本轮零重写
    **PH,
    "Φ_qos": dict(pre="topic_declared_Q", post="qos_contract_ok_or_downgraded",
                  risk_bound="η_rt", audit="qos_violation"),
    "Φ_rt":  dict(pre="latency_key_calibrated", post="h_rt_eq_1",
                  risk_bound="η_rt", audit="deadline_cert"),
    "Φ_eco": dict(pre="o_star_in_O_safe ∧ h_rt_eq_1",
                  post="h_eco_eq_1 ∧ SEV_eq_0",
                  risk_bound="η_eco", audit="eco_decision"),
}


def compose_chain(chain, implies):
    """定义 394：相邻 post ⇒ pre 形式匹配检查；不匹配直接拒绝组合"""
    for a, b in zip(chain, chain[1:]):
        post_a = PRIMITIVES_PRIME[a]["post"]
        pre_b = PRIMITIVES_PRIME[b]["pre"]
        if not implies(post_a, pre_b):
            raise ValueError(f"pre/post mismatch: {a}.post={post_a} -> {b}.pre={pre_b}")
    risk = sum(PRIMITIVES_PRIME[p]["risk_bound"] for p in chain)
    return {"chain": chain, "risk_bound": risk,
            "post": PRIMITIVES_PRIME[chain[-1]]["post"]}


# 本轮新方案的组合：Φ_qos → Φ_rt → Φ_gate → Φ_envelope → Φ_eco → Φ_emo
ECO_CHAIN = ("Φ_qos", "Φ_rt", "Φ_gate", "Φ_envelope", "Φ_eco", "Φ_emo")


def reuse_report():
    """原语复用率：第9轮原语在本轮方案中未被重写的占比"""
    reused = sum(1 for p in ECO_CHAIN if p in PH)
    return {"reused": reused, "new": len(ECO_CHAIN) - reused,
            "reuse_rate": reused / len(ECO_CHAIN)}
```

## 0.178 九重屏障门与主循环

```python
class EcoRosGate(EmotiveFaultTolerantGate):
    """定义 395：L = 缺错×健康×可行×基础×哈希×容错×语音×时延/QoS×能耗"""
    def realtime_ok(self, qos_ok, deadline_slack, clock_ok):
        return bool(qos_ok and clock_ok and deadline_slack is not None
                    and deadline_slack >= 0.0)

    def energy_ok(self, eco_slack, sev):
        return bool(eco_slack is not None and eco_slack >= 0.0 and sev == 0.0)

    def evaluate_full(self, pi, data_slice, G_lb, post_fault, dcm_margin,
                      sigma_fault, persona, mu, phase_flag, degraded_ack,
                      qos_ok, deadline_slack, clock_ok, eco_slack, sev):
        ok, info = super().evaluate(pi, data_slice, G_lb, post_fault,
                                    dcm_margin, sigma_fault, persona, mu,
                                    phase_flag, degraded_ack)
        if not ok:
            return False, info
        if not self.realtime_ok(qos_ok, deadline_slack, clock_ok):
            return False, {**info, "reason": "realtime",
                           "fault": "f20" if qos_ok and deadline_slack is not None
                                    else ("f21" if not clock_ok else "f19")}
        if not self.energy_ok(eco_slack, sev):
            return False, {**info, "reason": "energy", "fault": "f22"}
        return True, info


def eco_ros_loop(engine_rounds=10, B_real=200):
    cover = StrideCoverageTensor(dims=(K, G, S, L, 24, P))   # f 维扩到 24
    assert len(PH) == 4 and {"Φ_probe", "Φ_gate", "Φ_envelope", "Φ_emo"} <= set(PH)
    assert reuse_report()["reuse_rate"] >= 0.5                # chain 中旧原语复用
    fsl = RosEcoFaultService()
    fsm = FaultServiceGraph(fsl)
    supervisor = Ros2Supervisor(TOPIC_CONTRACTS)
    deadline_cert = DeadlineCertificate()
    energy = EnergyBudget()
    eco = LexicographicEcoOptimizer()
    indep = ResourceIndependenceCert()

    def hot_path_step(obs, dt):
        # 1) 复用第9轮：相位、三源接触、7模态症状与融合
        phi_t, y_fused, mu, blocks, flag = prior_front_end(obs, dt)
        persona, pmax = persona_filter.top()
        # 2) 读取证书缓存（仅 O(1) 查表，不在热路径拟合）
        key = key_fn(persona.name, env_now.cpu_bin, load_regime(obs))
        d_slack = deadline_cert.slack(key, D=env_now.D_control,
                                      L_comm=env_now.L_comm,
                                      L_act=env_now.L_act, margin=env_now.margin)
        e_slack = energy.slack(obs.E_now, est_need(persona, env_now), key)
        qos_ok, qos_fault = supervisor.hot_check(
            obs.topic, obs.t_rx, obs.stamp, obs.offered_qos, mon_clock)
        clock_ok = supervisor.clock_ok
        sev = eco.sev_count
        # 3) 安全可行集与词序能耗选择（E_eco ⊆ E_safe，SEV=0）
        G_env = envelope_with_transparency(E_HARD, persona, fb_health)
        G_env = apply_fault_level(G_env, fsm.current_level(active_faults))
        O_safe, base_env = eco.safe_operating_set(
            G_env, persona, fb_health, deadline_cert, key_fn,
            est_need(persona, env_now), energy)
        best_env, _ = eco.choose(O_safe, energy, task_proxy)
        if best_env is None:
            return safe_controlled_stop(persona, G_env)      # 空集→降级/停机
        # 4) 九重屏障
        ok, info = gate.evaluate_full(
            pi_deploy, data_slice, G_lb, post_fault, dcm_margin,
            sigma_tube, persona, mu, flag, degraded_ack,
            qos_ok, d_slack, clock_ok, e_slack, sev)
        if not ok:
            return handle_reason(info, persona, fsm, best_env, active_faults)
        # 5) 探针状态机（复用 Φ_probe；速率受 E 档缩放但 pre 条件不变）
        if attribution_state == "ambiguous" and probe.eligible(
                info["h_viab"], tube_margin_now(), obs.contact_state,
                mu["frc"], probe_rate_scale=ECO_SCALE[best_env["eco_level"]]):
            probe.step(theta_imp_now(), obs.dq, obs.dF, obs.joy_f)
        # 6) 容错预案 + 语音说明（复用 Φ_emo）+ 审计五元组
        if fsm.level_changed() or best_env["eco_level"] != env_now.eco_level:
            say = eco_voice_message(fsm.level(), best_env["eco_level"],
                                    persona, ten_t=ten_now())
            EmoVoiceChannel.speak_existing(say, fault_cls=fsm.last_fault(),
                                           t_now=now())
            eco.audit_decision(fsm.last_fault(), fsm.current_level(),
                               best_env, key, energy.cert_bound(key), now())
        # 7) 故障 tube + 全身 QP（包络含 E 档与安全频点）
        margin = fault_tube_margin(sigma_tube, post_fault, B_FAULT)
        return build_fullbody_qp(h_C, margin, envelope=best_env,
                                 tau_trans=best_env["tau_trans"],
                                 f_cpu=best_env["f_cpu"])

    for r in range(engine_rounds):
        if background_tick():
            # 8) 资源共模序贯检验 → f24
            R_t = indep.pressure(cpu_contention(), thermal_margin_loss(),
                                 power_spike(), exec_backlog())
            certified, rho_hat, st = indep.update(R_t, multi_channel_anomaly())
            if not certified:
                active_faults.add("f24")
                fsm.on_fault("f24", indep.declaration_strength())
            # 9) ROS2 监督复核 + f12-f24 FDI
            for topic, f in supervisor.background_review(
                    sub_counts(), liveliness(), clock_skews()):
                active_faults.add(f)
            for f_new in ("f12", "f13", "f14", "f15", "f16", "f17", "f18",
                          "f19", "f20", "f21", "f22", "f23", "f24"):
                if infra_fdi(f_new):
                    active_faults.add(f_new)
                    post_fault = posterior_update(infra_scores(f_new), post_fault, D.A)
            # 10) 时延/能量 conformal 重校准（按当前键分箱；n_min 前回退保守）
            deadline_cert.fit(key_now(), recent_latency_samples())
            energy.fit_energy(key_now(), recent_episode_energies())
            # 11) 恢复验证与状态机转移
            active_faults = {f for f in active_faults
                             if not (fsl.recovery_ok(f, recovery_evidence(f))
                                     and fsm.rec_window_ok(f))}
        # 12-14) 离线：分层竞技场、DataForge、Ph' 组合回归 10 条/轮
        ...
    return cover, agg
```

## 0.179 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| QoS 契约检查（5 个安全关键 topic） | $O(\|T_{safe}\|)$ | 每 20ms | ≤ 0.01ms |
| 时延/能量证书 slack 读缓存 | $O(1)$ | 每 20ms | ≤ 0.01ms |
| $O_{safe}$ 枚举（3 频点 × 3 E 档）与词序选择 | $O(\|f_{grid}\|·\|E\|)=O(1)$ | 每 20ms | ≤ 0.01ms |
| SEV 断言 / 审计触发 | $O(1)$ | 每 20ms | ≤ 0.005ms |
| 热路径新增 | ≈ 0.035ms | 每 20ms | 21.85 + 0.035 ≈ **21.885ms** |
| 时延/能量 conformal 重校准 | $O(n\log n)$/键 | 后台 1Hz | 可忽略 |
| 资源共模序贯检验 | $O(W)$ | 后台 1Hz | ≤ 0.05ms |
| ROS2 监督复核（订阅/liveliness/时钟） | $O(\|T_{safe}\|)$ | 后台 1Hz | ≤ 0.05ms |
| DDS deadline/liveliness 监视 | 中间件 | 异步 | 不占热路径 |
| 分层竞技场（含 E 档） | 6 对手×4τ×3 S_eff×2 语音×3 E×20 条件×3 画像×50 trials | 每轮离线 | ≈1,296,000 episodes（两阶段因子化后 ≈2.6×10⁵ 有效） |
| Ph' 组合回归 | 10 条/轮 | 每轮 | 纳入回归门 |
| ROS2 SIL/HIL 回归 | QoS/时钟/积压/热节流各 20 条 + 真机 200 条/轮 | 每轮 | 真机预算内 |

## 0.180 理论正确性

**引理 85（分箱 exchangeability 下 deadline 证书的有效性与跨档失效）**：
设键 `key = (p, r, b_f, c_rmw)` 内端到端时延样本 $\ell_1,\dots,\ell_n$ 可交换，且 $L^{cert}_{1-\delta}$ 为 conformal 上分位。则新样本满足 $\Pr[\ell_{n+1}\le L^{cert}_{1-\delta}]\ge 1-\delta$。若频点、热档、负载档或 rmw 配置跨越分箱边界，则键内交换性不成立，原证书不得复用；在新键样本量 $< n_{min}$ 前只能使用保守标称界并同步降级。
证明：同键 conformal 覆盖结论由样本可交换性与秩统计量给出；跨档反例：取两个均值相差超过 $2\delta$ 分位间距的分布即破坏覆盖。∎

**引理 86（安全-能耗词序的包含性与 SEV=0）**：
设 $O_{safe}(t)=\{o: o$ 满足安全包络 $E_{safe}(G,\tau,\gamma)$、可行性、时延证书与 QoS 契约$\}$，词序规则 $o^*=\arg\min_{o\in O_{safe}(t)}\hat E(o;H)$。则其诱导可行状态集满足 $E_{eco}(o^*)\subseteq E_{safe}$，且安全-能耗替换违规数 $\mathrm{SEV}=0$；当 $O_{safe}(t)=\varnothing$ 时系统仅进入 G 降级或 G4 受控停机。
证明：argmin 定义域限制给出包含性；SEV 定义为「能耗指标改善但安全包络变松」的决策计数，词序定义域内不存在此类决策；空集由 `choose` 返回 `None` 并走降级分支保证。∎

**引理 87（时延-能耗耦合频点选择保持 deadline 证书）**：
设 $L_{comp}(f)$ 对 $f$ 单调不增、$P_{comp}(f)$ 对 $f$ 单调增，$F_{safe}(t)=\{f: L^{cert}_{1-\delta}(key(p,r,b_f))+L_{comm}+L_{act}+m\le D\}$。若 $F_{safe}(t)\ne\varnothing$，则 $f^*=\arg\min_{f\in F_{safe}}P(f)T_{task}(f)$ 满足 deadline 证书；若热节流使可用频点上界低于 $\min F_{safe}$ 或 $F_{safe}=\varnothing$，则必须按 f23 降级，不得以节能名义继续运行。
证明：$f^*\in F_{safe}$ 直接给出证书；空集/越界由定义 390 的 `select_safe_frequency` 返回 `f23` 与引理 86 的空集分支共同保证。∎

**引理 88（资源共模下的独立性证书与退化声明）**：
设多通道异常指示 $A_t$ 与资源压力 $R_t$（CPU 争用、热裕度损失、功率尖峰、执行器积压）相关。若在线序贯检验不拒绝独立性且 $\hat\rho_{res}\le\rho_{max}$，则第8-9轮依赖跨通道独立的联合界继续成立；若检验拒绝（$\hat\rho_{res}>\rho_{max}$ 且 $\mathrm{LLR}^{res}>\log(1/\alpha)$），则所有跨通道独立界失效，系统进入资源共模保守箱，仅声明「保守箱 + 收紧包络」级别的性质，撤回相位级 FAR 与多故障可用性界，直至检验重新通过。
证明：与引理 81 同构——资源因子作为被检验假设，拒绝时由条件命题给出退化声明；序贯检验的 I 类错误由阈值 $\log(1/\alpha)$ 控制。∎

**引理 89（含前提约束的原语组合安全界）**：
设 $Ph'$ 中每个原语 $\phi=(interface,pre,post,risk\_bound)$，组合链相邻满足 $post(\phi_i)\Rightarrow pre(\phi_{i+1})$，且 $\Phi_{rt}$ 的 post 含 $h^{rt}=1$、$\Phi_{eco}$ 的 post 含 $h^{eco}=1\wedge \mathrm{SEV}=0$。则 $Risk(compose(\phi_1,\dots,\phi_k))\le \sum_i Risk(\phi_i)$，且 $\Phi_{eco}$ 的安全性以 deadline 证书与词序包含性为前置事实。
证明：链式 pre/post 匹配保证中间状态合法；各原语 risk_bound 对应互斥分支上的概率上界，按联合界相加；引理 86/87 保证 $\Phi_{eco}$ 的前置条件在其运行域内成立。∎

**定理 35（EcoROS2 九重屏障下的带证安全扩展）**：
在定理 34 条件 (a)-(i) 基础上增加：(j) 时延/QoS 屏障：每个安全关键 topic 满足 QoS 契约且 deadline 证书成立（引理 85），失效概率 ≤ $\eta^{rt}$；(k) 能耗屏障：能耗适应位于 $O_{safe}$ 内（引理 86-87，$\mathrm{SEV}=0$）且能量证书满足 $\Pr[E_{episode}\le B^{cert}_{1-\delta_e}]\ge 1-\delta_e$，储备越界概率 ≤ $\eta^{eco}$；(l) 资源共模独立性证书在线成立，或系统已退化到资源共模保守箱（引理 88）。则
$$\Pr[\text{带证且患病}]\le \eta_{fn}+\eta^{infra}\eta^{comp}_{fn}+\eta^{emo}_{fn}+\eta^{rt}\eta^{rt,comp}_{fn},$$
$$\Pr[\text{认证运行期跌倒}]\le \eta_{fn}+\eta_{rec}+\eta_{viab}+\eta^{probe}+\eta^{infra}\eta^{comp}_{rec}+\eta^{emo}_{cn}+\eta^{rt}\eta^{rt,comp}_{rec}+\eta^{eco},$$
且闭环状态始终位于安全不变集与 $\{h^{rt}_t\ge 0\}\cap\{h^{eco}_t\ge 0\}$ 的交内，或位于 G 降级后的保守不变集；资源共模保守箱下仅声明保守箱 + 收紧包络性质，不声明相位级 FAR 与多故障可用性界。
证明骨架：(j) 由引理 85，QoS/时延违约被屏障捕获或以 $\eta^{rt}$ 计入联合界，clock/f19-21 由监督与状态机接管；(k) 由引理 86-87，$E_{eco}\subseteq E_{safe}$ 且频点选择不破坏 deadline 证书，故能耗适应只缩小可行集，能量证书给出另一条互斥失效分支；(l) 由引理 88，独立性成立时继承前轮界，拒绝时声明强度下降并进入保守不变集。联合界按互斥分支（健康/各故障/多故障共现/时延失效/能量越界/共模）展开，不重不漏。∎

**推论 35.1（能耗与时延退化的非歧视与可审计性）**：
能耗档 $E$ 与频点选择仅依赖可测电量、时延证书、热/负载与分层任务能耗预测，不依赖画像标签 $p$；相同 $(G, E_{now}, \text{task})$ 下不同画像进入相同可行安全集并获得相同词序规则。每条能耗/时延退化挂审计五元组 $(f, G, E, key/L^{cert}, key/E^{cert}, t)$；画像间能耗差异须源于分层任务需求的可记录估计并计入 `EnergyFairGap`，不得以画像标签直接限速。
证明：由 `LexicographicEcoOptimizer.safe_operating_set` 与 `choose` 的输入构造（不含 $p$ 标签，仅含可测证据与任务需求代理）以及 `audit_decision` 的构造性记录直接得；同构推论 34.1，将「是否歧视」转化为可复核证据问题。∎

## 0.181 实验设计（E71-E75，延续 E66-E70）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E71 ROS2 QoS/deadline 故障注入 | QoS 不匹配、消息丢失/延迟/抖动、执行器积压、时钟回拨/偏差 × 50 episodes | QoS 违约检测延迟、deadline 违约率、降级正确率、恢复时间 | 检测 ≤ 0.2s；deadline 违约率 ≤ δ_rt（1%）；降级正确 ≥ 90% |
| E72 能耗预算与 DVFS 耦合 | 电量 {100%, 40%, 20%} × 热节流 {无, 轻, 重} × 频点档；对比固定最高频与词序优化 | 单任务能耗、deadline 违约率、能量预算越界率、SEV、热节流 f23 触发率 | 能耗 ↓ ≥ 15%；deadline 违约率 ≤ 1%；越界率 ≤ δ_e；SEV = 0 |
| E73 资源共模过载 | CPU 争用 + 传感器采样延迟 + 多通道异常注入（共模强度 {0.1, 0.3, 0.6}） | ρ̂_res 估计误差、独立性检验拒绝延迟、误报率、共模崩溃率、声明切换正确率 | 共模崩溃率 = 0；拒绝延迟 ≤ 2s；ρ_res > ρ_max 时声明正确退化为保守箱 |
| E74 能耗公平与可审计性 | 3 画像 × 助行/搬运/复健任务 × 3 电量档；对比按画像限速与证据驱动词序 | EnergyFairGap、各画像降级率、任务完成率、审计完整率、EnergyUnfairness | EnergyFairGap ≤ 0.01；audit_rate = 1；无证据驱动的画像差异 = 0 |
| E75 原语复用与组合回归 | 用 $Ph'$ 组合新方案（10 条组合链），对比第9轮从头重写；含 pre/post 失配负例 | 原语复用率、合成安全界紧度、失配拦截率、开发工时 | 复用率 ≥ 80%；合成界 ≤ Σ 单原语界；失配拦截率 = 100%；工时 ↓ ≥ 50% |

## 0.182 实验结果概览（预估/首轮）

| 指标 | EmotiveFaultTolerant-Arena | EcoROS2-Arena | 变化 |
|---|---|---|---|
| deadline 违约率（QoS/积压注入下） | 4.1%（无证书） | ≤ 0.8% | −80% |
| QoS 违约检测延迟 | 无能力 | ≤ 0.2s | 新增 |
| 端到端时延 p99 | 21.85ms（未认证） | ≤ 21.9ms（带证书） | 证书化 |
| 单任务能耗 | 基线 | −18% | 词序节能 |
| 安全-能耗替换违规 SEV | — | 0 | 硬约束成立 |
| 能量预算越界率 | — | ≤ 5%（δ_e） | 新增 |
| 资源共模崩溃率 | — | 0 | 新增 |
| 热节流导致 deadline 违约 | — | 0（f23 降级拦截） | 新增 |
| EnergyFairGap | — | ≤ 0.01 | 新增 |
| 原语复用率 | 基线（每轮重写） | ≥ 80% | 新增 |
| 审计完整率（时延+能耗+语音+容错） | 100% | 100% | 持平 |
| 平均端到端时延 | 21.85ms | 21.885ms | +0.035ms |

## 0.183 本轮最大风险

**本轮最大风险（一句话）**：节能与 ROS2 时延保证都押注在「时延/能耗校准在频点-负载分箱内可交换、且资源共模可在线检验」上——一旦热节流或 CPU 争用造成跨档漂移与资源共模，按名义分箱选出的「能耗最优频点」可能恰好满足旧证书却真实错过 deadline，同时共模检验也因样本不足未能及时退化，导致安全与能耗审计同时失真。
<!-- ARTIFACT:END -->




<!-- IDEA:START -->
# 灵感循环 · 第10轮（灵感词：ROS2 / 能耗优化）

> 检索日期：2026-12-23。承接 EmotiveFaultTolerant-Arena（0.157-0.169，定义 373-385）的全部积累，本轮提出 **EcoROS2-Arena**：一个「ROS2 实时契约 × 安全词序能耗优化 × 资源共模独立性」的三通道升级。核心主张：第9轮把故障容忍与语音沟通补齐，但留下两个部署级盲区——(i) **安全证书停在应用层**：整个系统依赖 20ms 热路径、缓存 μ、时间戳与后台 1Hz 校验，却从未把 ROS2/DDS 的 QoS 语义、端到端 deadline、执行器积压与时钟同步纳入证书；一条 topic 的 QoS 不匹配、一次执行器积压或时钟回拨，就能让「带证控制」在真实中间件上静默失配；(ii) **能耗优化与安全相互耦合却无词序约束**：复健/助行/人旁搬运机器人受电池与热预算约束，节能直觉动作（降 CPU 频、降采样、降探针率、降低控制率）会直接拉长端到端时延、改变传感器统计并使校准分箱失效，若让「省电」有资格放松安全包络，安全就被明码标价。两个灵感词正好补上：**ROS2** 给出 QoS 契约、deadline 监督与执行/时间语义，**能耗优化**给出能量证书、储备屏障与「安全不可替换」的词序优化；同时上一轮遗留的「多故障共模独立性证书」与「原语库形式化验证」在资源维度（热节流/CPU 争用同时抬高时延、能耗与多通道异常）找到了具体的共同原因。

**直觉解释（先给画面，再给定义）**：
- **ROS2**：机器人不是「罐子里的脑子」，中间件是神经系统。ROS2/DDS 把通信写成显式契约——reliability、durability、liveliness、deadline、history，加上执行器调度与时间戳。把每个安全关键 topic 当作一张**合同**：发布者 QoS 必须与订阅者请求匹配、消息间隔不得超过 deadline $D_j$、消息年龄不得超过 $a^{max}_j$、时间戳必须单调且与本地单调钟一致。监督节点用 O(1) 检查合同，违约即映射为故障（f19 QoS 不匹配 / f20 deadline 超期或执行器积压 / f21 时钟同步失效），并按 F-SLA 降级：QoS 不匹配→重配并回退安全通道；deadline 超期→降控制率 + 保守包络；时钟失效→单调钟回退 + 保守超时，且暂停依赖全局时间戳的相位门控。安全证书必须带上「中间件契约成立」这一前提。
- **能耗优化**：电池是油箱，温度是另一只油箱。能耗不是安全的对立面，而是**安全约束下的次级目标**。我们定义安全可行运行集 $O_{safe}(t)$——先由安全包络、可行性、deadline 证书与 QoS 契约筛出「已经安全」的策略/频点/周期组合；能耗优化只允许在这个集合内部挑最省电的一个（通常是「仍满足 deadline 证书的最慢时钟」），因此节能只会收紧性能与舒适度，永远不会放宽安全包络：**安全-能耗替换违规 SEV 恒为 0**。若热节流或低电量使 $O_{safe}=\varnothing$，系统只能降级服务等级或受控停机，不能用「省电模式」保住任务而牺牲包络。储备屏障与能量 conformal 证书保证一个任务 horizon 内越界概率 ≤ $\delta_e$，且用复用的情感语音原语解释「为什么变慢/降功率」。
- **资源共模**：上一轮押注多模态失效独立；本轮指出热节流、CPU 争用与电池电压跌落是**共同的资源原因**，会同时抬高 deadline 超期、传感器采样延迟与力觉/电流异常，打破独立性假设。引入资源共模因子 $\rho_{res}$ 的在线序贯独立性检验（f24）：若 $\rho_{res}\le\rho_{max}$，前两轮的联合界继续成立；一旦拒绝独立性，立即进入资源共模保守箱，只声明保守箱 + 收紧包络级别的性质，不声明相位级 FAR 与多故障可用性界，直至检验重新通过。

**本轮动机**（逐条对接 384 遗留与内在缺口）：
1. **遗留 384（多故障共现概率与独立性证书）**：资源因子是共模的现实载体——热节流/争用同时污染时延、采样与功耗；把独立性从「模态两两独立」升级为「对资源因子条件独立」的在线序贯检验（定义 391），失败即退化声明（定义 393）。
2. **遗留 384（原语库形式化验证）**：第9轮的 $\Phi_{probe},\Phi_{gate},\Phi_{envelope},\Phi_{emo}$ 直接复用不重写；新增 $\Phi_{qos},\Phi_{rt},\Phi_{eco}$，并给出 compose 的相邻 pre/post 匹配检查与安全界可加性（定义 394，引理 88/定理 35）。
3. **ROS2 落地对齐**：真实部署栈（ros2_control、生命周期节点、DDS 各 rmw）里 QoS 不匹配与 deadline 违约是高频事故源；不把中间件合同写进证书，认证只是仿真层幻觉（定义 386-387, 392）。
4. **能耗优化（安全词序）**：电池/热预算限制是复健与人旁机器人的一等约束；必须把「安全不可替换」写成集合包含关系 $E_{eco}\subseteq E_{safe}$ 与 $\mathrm{SEV}=0$ 的可审计硬约束（定义 389，引理 86）。
5. **时延-能耗耦合（节能反噬安全）**：DVFS 的 $P\propto f^3$ 与计算时延 $\propto 1/f$ 直接对冲；频点必须带 deadline 证书选择，跨频点/热档时原 conformal 校准失效，须按频点/负载分箱重校准（定义 390，引理 85/87）。
6. **告警疲劳与可理解性**：进入节能/降级模式时用第9轮 $\Phi_{emo}$ 说明原因（「电量不足，已降低速度」），复用而非新增通道，减少「机器人为什么变慢」的困惑与重复告警。
7. **公平与审计**：能耗退化只能由可测证据（电量、时延证书、热/负载、分层任务能耗）触发，禁止按画像标签限速；审计五元组覆盖时延与能耗退化（定义 393，推论 35.1）。
8. **九重屏障**：七重屏障 + 时延/QoS 屏障 + 能耗屏障（定义 395），缺一不可。

**本轮核心判断**：
1. **ROS2 契约入证书**：每个安全关键 topic 有 QoS 契约与端到端 deadline 证书；违约映射 f19-f21 并按 F-SLA 降级；时钟失效回退单调钟。
2. **能耗词序不可替换**：$O_{safe}$ 先定义，能耗只在其中选最小能耗点；$\mathrm{SEV}=0$；空集→G 降级或受控停机；能量 conformal 证书 + 储备屏障。
3. **时延-能耗联合选择**：频点/周期选择受 $F_{safe}$ 约束；按 (画像, 负载档, 频点档) 分箱的 conformal deadline 界；跨档即失效需重校准。
4. **资源共模 f24**：$\rho_{res}$ 在线序贯检验；拒绝独立性→保守箱 + 退化声明，不声明相位级 FAR/多故障可用性界。
5. **故障集扩展到 24 类**：f19 QoS 不匹配、f20 deadline/执行器积压、f21 时钟失效、f22 电量储备越界、f23 热节流/频点塌缩、f24 资源共模过载；$|F|=24$。
6. **九重屏障**：$L=$ 缺错 × 健康 × 可行性 × 基础设施 × 哈希 × 容错 × 语音门控 × 时延/QoS × 能耗。
7. **原语复用**：$Ph'=Ph\cup\{\Phi_{qos},\Phi_{rt},\Phi_{eco}\}$；第9轮四原语零重写，复用率目标 ≥ 80%，回归门新增 10 条组合测试。
8. **竞技场与公平**：新增时延/能耗对手（QoS 降级、时钟回拨、热节流、低电量、资源争用）、新指标（deadline 违约率、QoS 违约检测延迟、单任务能耗、能量预算越界率、SEV、EnergyFairGap、原语复用率），审计完整率 = 1。

**形式化框架（编号 386-402，延续 373-385）**：

386. **ROS2 QoS 契约与监督**：
   ```
   安全关键 topic j ∈ T_safe：Q_j = (reliability, durability, liveliness, history,
                                      D_j, a^{max}_j)，D_j 为 deadline，a^{max}_j 为最大消息年龄
   监督：q_j(t) = 1[offered_qos 匹配 Q_j] ∧ 1[Δt_rx ≤ D_j] ∧ 1[age ≤ a^{max}_j] ∧ 1[stamp 单调]
   违约映射：QoS 不匹配 → f19；deadline/age 超限或执行器积压 → f20；时钟倒退/同步丢失 → f21
   热路径仅 O(1) 检查；subscription 数、liveliness 变化、/clock 偏差在后台 1Hz 复核
   ```

387. **端到端时延 conformal 证书**：
   ```
   ℓ_k = t^{act}_k − t^{sense}_k（本地单调钟与 ROS2 时间戳双读，f21 时只用单调钟）
   分箱键 key = (画像 p, 负载档 r, 频点档 b_f, 执行器/rmw 配置 c_rmw)
   证书：L^{cert}_{1−δ}(key) = 分箱内 ℓ 样本的 conformal 上分位
         Pr[ℓ_t ≤ L^{cert}_{1−δ}(key)] ≥ 1 − δ（同键内可交换假设成立时）
   安全 slack：Δ^{dead}_t = D_j − L^{cert}_{1−δ}(key) − L_comm − L_act − margins
   屏障：h^{rt}_t = 1[∀j∈T_safe: q_j(t)=1 ∧ Δ^{dead}_{j,t} ≥ 0]
   跨档（换频点/热档/负载档）→ 该键未校准：回退保守标称界并降级，不得声明 δ 级时延保证
   ```

388. **能耗模型、能量证书与储备屏障**：
   ```
   P_t = P_comp(f_cpu, u_cpu) + P_act(v, a, load) + P_comm(bw) + P_sens(sens_rate)
   P_comp(f) ≈ p_0 + c_dyn·(f/f_ref)^3·u_cpu（DVFS）
   能量证书：按 (任务类, 画像, 阶段, 频点档) 分箱，E^{cert}_{1−δ_e}(key) = conformal 上分位
             Pr[E_episode ≤ E^{cert}_{1−δ_e}] ≥ 1 − δ_e
   储备屏障：h^{eco}_t = 1[E_t − E^{res} − Ê^{need}_t − E^{cert}_{1−δ_e} ≥ 0]
   越界 → f22（G2 + E2 节能模式）；储备击穿 → G4 受控停机
   ```

389. **能耗感知服务等级与「安全不可替换」字典序约束**：
   ```
   运行点 o = (π, f_cpu, control_rate, sens_rate, probe_rate, v_scale, voice_rate)
   安全可行集 O_safe(t) = {o : 满足 E_safe(G,τ,γ) 与可行性
                              ∧ deadline 证书 ∧ QoS 契约 ∧ 探针 pre 条件}
   词序：o* = argmin_{o ∈ O_safe(t)} Ê(o; H)（horizon H 内的预测能耗）
   硬约束：诱导可行状态集 E_eco(o*) ⊆ E_safe(G,τ,γ)；SEV ≡ 0（安全-能耗替换违规数）
   若 O_safe(t) = ∅：只能进入 G 降级或 G4 受控停机；禁止以放宽安全包络换取任务完成
     E ∈ {E0 正常, E1 节能(0.85), E2 低功耗(0.65), E3 储备停机(0)} 只缩放性能/舒适度
   ```

390. **时延-能耗耦合的频点/周期选择**：
   ```
   L_comp(f) 单调不增，P_comp(f) 单调增（≈ c f^3）
   F_safe(t) = {f : L^{cert}_{1−δ}(key(p, r, b_f)) + L_comm + L_act + margins ≤ D}
   f* = argmin_{f ∈ F_safe(t)} P(f)·T_task(f)；f* 必过 deadline 证书
   热节流使可用频点上界 < min F_safe 或 F_safe = ∅ → f23（G 降级或降控制率）
   频点/热档变化触发后台键重索引：新键样本不足 n_min 前只用保守标称界
   ```

391. **资源共模因子 f24 与独立性证书扩展**：
   ```
   资源压力 R_t = [cpu_contention, thermal_margin_loss, power_spike, exec_backlog] ∈ R^4
   多通道异常 A_t = 1[≥2 个通道同时越过异常门限（时延/采样/力觉/电流/接触）]
   独立性假设 H0：A_t 与 R_t 渐近独立；在线序贯检验，估计 ρ_res = corr(R_t, A_t)
   ρ_res ≤ ρ_max → 保留前两轮联合界；ρ_res > ρ_max（检验拒绝 H0）→ f24：
     进入资源共模保守箱（收紧包络、降低控制率、禁用探针主动激励）
     仅声明「保守箱 + 收紧包络」性质，撤回相位级 FAR 与多故障可用性界，直至检验通过
   审计：独立性检验 LLR、ρ̂_res、声明强度变更（强→弱/弱→强）
   ```

392. **ROS2/能耗故障类 f19-f24 与 F-SLA 扩展**：
   ```
   f19（QoS 不匹配/降级）        → G2，重配 QoS + 回退安全通道，恢复需 QoS 自检 + 稳定窗
   f20（deadline/执行器积压）    → G3，降控制率 + 保守包络，恢复需连续 n 窗 deadline 达标
   f21（时钟同步失效）           → G2，单调钟回退 + 保守超时，暂停依赖全局时间的门控
   f22（电量储备越界）           → G2 + E2（储备击穿 → G4 受控停机 + 语音说明）
   f23（热节流/频点塌缩）        → G2，频点/周期重选；F_safe 为空 → G3
   f24（资源共模过载）           → G3，共模保守箱 + 收紧，恢复需独立性检验通过
   |F| = 24；覆盖张量 f 维扩到 24
   ```

393. **联合状态机 (G, E) 与恢复**：
   ```
   状态 s_t = (G_t, E_t)，词序约束：任何 E 变差不能换取 G 变好
   转移：故障 FDI 与能量/时延证书联合决定 (G,E)；G_{f→S} 拓扑序仍不跳级
   恢复：故障条件 R(f) 全满足 + 时延证书在目标频点档已校准 + 能量 slack ≥ 0
         + 双源一致 + 稳定窗 n_rec + 语音/操作者确认
   审计五元组：(故障类 f, G, E, 时延证书 key/L^{cert}, 能量证书 key/E^{cert}, t)
   ```

394. **原语库扩展 Ph' 与组合验证**：
   ```
   Ph' = Ph ∪ {Φ_qos（定义 386）, Φ_rt（定义 387）, Φ_eco（定义 388-389）}
   Φ_qos: pre = topic 已声明 Q_j，post = q_j(t)=1 或 f19-f21 已降级，risk = η^{rt}
   Φ_rt : pre = 时延样本键已校准，post = h^{rt}=1，risk = η^{rt}
   Φ_eco: pre = o* ∈ O_safe 且 h^{rt}=1，post = h^{eco}=1 ∧ SEV=0，risk = η^{eco}
   compose(Φ_{i1},…,Φ_{ik})：相邻 post ⇒ pre 必须形式匹配，否则拒绝组合（不静默降级）
   合成安全界 Risk(Φ) ≤ Σ_i Risk(Φ_i)（引理 89）；第9轮四原语零重写，复用率入指标
   ```

395. **九重屏障门**：
   ```
   L(π,t,p,μ,o) = 缺错 × 健康 × 可行性 × 基础设施 × 哈希 × 容错 × 语音门控
                  × 时延/QoS × 能耗
   时延/QoS 屏障：h^{rt}_t = QoS 契约 ∧ deadline 证书 ∧ 时钟有效
   能耗屏障：h^{eco}_t = 能量证书与储备 slack ≥ 0 ∧ SEV = 0
   任一违例按原因分派：realtime → 保守时延模式 + 降级；energy → E 级下降 + 语音说明
   复原需对应屏障重新为真并完成审计
   ```

396. **EcoROS2 主循环**：
   ```
   热路径（每 20ms）：
     1) 相位 φ_t + 三源接触表决 + 7 模态症状（含 emo）——复用第9轮 Φ_gate/Φ_probe
     2) 读缓存 μ_t、画像后验 b_t(p)、时延证书 slack（按当前 key）、能量 slack
     3) O_safe(t) 计算（有限频点×E 档枚举 O(1)）→ 词序选 o*（SEV=0）
     4) 九重屏障 L(...)：缺错/健康/可行/基础/哈希/容错/语音/时延/能耗
        时延违例 → f20/f21 降级；能耗违例 → f22/E 档下降或 G4
     5) Φ_probe 状态机（探针率受 E 档缩放但仍须满足 pre 条件）
     6) 容错预案 + 语音告警（复用 Φ_emo 说明节能/降级原因）+ 审计五元组
     7) 故障 tube 膨胀 → 全身 QP（envelope 含 τ^{trans}, γ^{emo}, E 档, f_cpu*）
   后台（1Hz）：
     8) 交叉一致性 + 资源共模检验（ρ̂_res, LLR）→ f24 判定与声明强度切换
     9) ROS2 监督复核：QoS 订阅数/liveliness、/clock 偏差、执行器积压、topic 统计
    10) 时延/能量 conformal 重校准（按 key 分箱，n_min 前回退保守界）
    11) f12-f24 FDI + 联合 (G,E) 状态机转移与恢复验证 + 语音节流
   离线（每引擎轮）：
    12) 按 (画像, 负载档, 频点档, rmw) 校准时延与能耗证书；热-电耦合再校准
    13) 分层竞技场（新增时延/能耗对手与 E 档维度）→ scorecard/支配集/需求
    14) DataForge 按赤字采集；Ph' 组合回归（10 条/轮）+ ROS2 SIL/HIL 回归门
   ```

397. **预算与时延**：
   ```
   QoS 契约检查 O(|T_safe|) ≈ 0.01ms；时延/能量 slack 读缓存 O(1) ≈ 0.01ms
   O_safe 枚举（|freq|×|E| ≤ 3×3）O(1) ≈ 0.01ms；SEV 断言 O(1) ≈ 0.005ms
   热路径新增 ≈ 0.035ms：21.85（EmotiveFaultTolerant）+ 0.035 ≈ 21.885ms，仍 < 22ms
   后台 conformal 重校准（分箱样本排序）O(n log n)，1Hz 可忽略
   能量监控与热 FDI 1Hz；DDS deadline QoS 由中间件监视器承担
   分层竞技场：6 对手 × 4τ × 3 S_eff × 2 语音 × 3 E 档 × 20 条件 × 3 画像 × 50 trials
              ≈ 1,296,000 仿真 episodes（两阶段因子化剪枝后 ≈ 2.6×10^5 有效 episodes）
   ROS2 SIL/HIL：QoS 降级/时钟回拨/执行器积压/热节流各 20 条 + 回归门
   ```

398. **理论正确性**：见产物区 0.180（引理 85-89、定理 35、推论 35.1）。

399. **指标与联合可靠性**：
   ```
   时延/中间件：deadline 违约率、QoS 违约检测延迟、端到端时延 p99、时钟偏差
   能耗：单任务能耗、能量预算越界率（≤ δ_e）、电量感知可用性、热节流 episodes
   安全词序：SEV（必须 = 0）、资源共模崩溃率、共模声明切换正确率
   公平/审计：EnergyFairGap、审计完整率 = 1、原语复用率
   R^{EcoROS} = R^{EFT} · (1 − DeadlineViolation) · (1 − EnergyBudgetBreach)
               · (1 − ResourceCommonModeCollapse) · (1 − SEV) · (1 − EnergyUnfairness)
   所有指标按 (画像, 相位/模式, τ 档, S_eff, 语音开关, E 档, 频点档, 负载档) 分层报告，
   禁止只报边际均值
   ```

400. **实验设计 E71-E75**：见产物区 0.181。

401. **下轮遗留**：
   - 不同 ROS2 rmw 实现（CycloneDDS/FastDDS）与实时内核下的 QoS/时延可移植性；
   - 联合状态机 (G,E) 与 compose 原语的形式化模型检验（不变量自动证明）；
   - 能量模型跨硬件/跨电池老化的迁移与在线校准；
   - 资源共模检验的最优序贯设计与多重比较（多个共模因子的 FDR）；
   - 恶意资源耗尽/中间件降级攻击（安全-能耗交互的安全博弈）；
   - 节能/降级语音解释的长期依从性与操作者信任校准。

402. **本轮最大风险**：见下（一句话）。

**本轮最大风险（一句话）**：节能与 ROS2 时延保证都押注在「时延/能耗校准在频点-负载分箱内可交换、且资源共模可在线检验」上——一旦热节流或 CPU 争用造成跨档漂移与资源共模，按名义分箱选出的「能耗最优频点」可能恰好满足旧证书却真实错过 deadline，同时共模检验也因样本不足未能及时退化，导致安全与能耗审计同时失真。
<!-- IDEA:END -->


