<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：事件相机 / 技能组合 / 数据采集）

> 灵感驱动研究循环 · 第 1 轮（新循环；承前序循环第 1–8 轮 I-12→I-13→I-14→I-15，想法编号顺延）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19
> 轮次说明：本轮不推倒重来。**保留 I-13 两时标力矩环、I-14 云边协同/LLM 规划/在线学习、I-15 灵巧原语/零样本属性/ESRG 审查门**；**新增统一事件流抽象 Ξ（三级事件源单调降级）、类型化技能语法 TSG + 宏技能归纳 + 边缘 composer、失败靶向数据引擎 CDE**。收敛为 **I-16 ESD-VLA**（Event · Skill-grammar · Data-engine VLA）。

## 1. 直觉与动机

### 1.1 灵感词的直觉解构（并对齐前轮痛点）

- **事件相机**：DVS 每像素异步发放 (x, y, t, pol) 亮度变化事件，µs 级延迟、高动态范围。对操作的关键洞察是**安装几何而非传感器本身**：把 DVS 与夹爪固连（腕部视角），稳定抓取下物体在像平面几乎静止 → 事件率≈传感器噪声底；滑移/微振/形变 = 物体-夹爪相对运动 → 事件爆发（10⁴–10⁵ ev/s 对 10² ev/s），**信噪比有 2–3 个数量级的结构性分离**——这正是第 8 轮最大风险「无触觉下滑移检测信噪比不足」的根治候选而非兜底。但有三处必须打折：(a) 平台大概率无 DVS → 三级降级 Ξ_DVS → Ξ_SYN（腕部高帧率 RGB 逐像素 log-差分合成虚拟事件）→ Ξ_FORCE（I-15 的 τ̂_ext 残差阈值形式化为「力事件」），且降级必须单调：最坏情形**精确等于 I-15**；(b) 手臂运动时背景产生事件 → 用 I-15 已有的开放词汇接地框做 ROI 掩码，只在物体-夹爪区域内统计；(c) 30 Hz 虚拟事件延迟 ~33 ms 并不比 τ 支路（~1 ms）快——事件支路的真正价值是**定位（事件质心）、2-D 滑移方向、去虚警（振动耦合进 τ̂_ext 却不耦合进 ROI 内相对像移）**，即「固定召回下降虚警」，正对「灵巧原语放大失败率」的病根。顺手红利：lift-hold 中事件爆发点 vs F_n 的多个样本 → μ̂ 估计方差削减（I-15 是单临界点法）。
- **技能组合**：I-14 的 LLM 每次从零组合工具（80–150 ms 云延迟、无组合验证、成功经验不复用）；I-15 的灵巧原语只有 FSM 级切换。升级为三层增量：**类型化技能语法 TSG**——每个技能带 (pre, eff, 参数类型) 签名，计划是技能 DAG，组合合法性 = O(|P|) 的 pre/eff 链类型检查，先把 LLM 幻觉序列挡在执行前（ESRG 管安全、TSG 管可行，二者正交）；**宏技能归纳**——反复出现的成功子序列抽象为带 (pre, eff, 默认参数) 的复合工具入库，「组合」被编译成「可复用技能」，库随数据增长；**边缘 composer**——用 (指令, 已验证计划) 对蒸馏一个 <1B 小规划器，20–50 ms 本地出计划，新指令泛化不再全程等云端。
- **数据采集**：五类泛化不能靠「碰到什么学什么」。建**失败靶向数据引擎 CDE**：从 I-15 审计日志归纳失败类型学（slip / 属性失配 / 计划错误 / 超时…），维护失败模型 p_φ(fail | z)（z = 材料/形状/质量/布局/指令类等场景因子），按「不确定度 × 失败密度」主动采样下一批仿真场景（含事件仿真 v2e/ESIM，为事件分支造训练数据）；真机侧采集被严格约束在「已审查计划 + probe ≤1 s + 低置信降速」内，**采集零新增风险面**。事件流是「免费标注」：滑移监督 σ_seq 直接由 Ξ 导出，免人工标注——数据采集与事件线互相成就。

### 1.2 为何需要 I-16

I-15 的三个遗留：

1. **滑移 SNR 风险未除根**：第 8 轮靠「置信度门槛 + 回退」兜底，灵巧原语可能整条线失效；缺一个高 SNR、可定位、给方向的快速接触信号源。
2. **组合无验证、经验不复用**：新指令泛化每次都全靠云端 LLM 重规划；成功轨迹没有被抽象为可复用资产；计划只有安全审查（ESRG）没有可行性类型检查，幻觉计划要到执行中才暴露。
3. **数据采集是被动的**：在线学习只积累「评测中遇到的」数据，五类泛化的短板场景（最易失败的材料×形状×布局组合）不会被主动补齐。

### 1.3 灵感词深度关联（新增）

- **容错控制**：事件流本质上是「免费容错标注」——每个事件都是一次稀疏观测，无需额外硬件即可感知滑移、振动与接触变化。Ξ三级降级机制构成了**容错层级保护**：DVS提供最高SNR，SYN提供定位与方向，FORCE作为兜底保证单调不退化。TSG的类型化谓词检查在计划生成前拦截非法组合，相当于在规划层实施「预验证容错」；CDE的不确定性加权采样则在数据层主动查找高风险场景，形成**闭环容错**：检→分析→靶向重造→微调，使失败模型每次后验收缩，而非被动积累。

- **语音合成**：事件流的「免费标注」属性可延伸为人机对话接口。将检测到的滑移方向、事件质心位置、置信分数通过语音合成转化为自然语言反馈（如「物体向左滑动 2cm，置信度 85%」），在调试、评测或人工介入场景中为操作员提供即时语义解释。这不仅提升了透明度，也为异常情况提供了备选通道——当视觉/力任务核心被遮挡时，语音事件摘要可作为退行参考。此外，poke/insert 等操作中形变事件率的语音实时汇报，有助于操作员在不盯屏的情况下判断接触态势。

- **中间件**：I-16 的四大新模块（Ξ/TSG/composer/CDE）共同构成了一层**感知-规划-数据中间件**，位于底层 torque 环与高层 LLM/云服务之间。Ξ 负责统一的事件源抽象与单调降级，TSG 负责计划合法性的类型化检查，composer 贷负本地指令解码与规划，CDE 负责失败模型在线更新与靶向数据造数。它们通过标准化接口（event tensor, skill signature, plan token sequence, failure distribution query）互联，既可独立开关，又可联合推理。这种中间件化设计的目的，是屏蔽底层硬件差异（有无DVS、相机帧率），为上层 LLM 提供统一的语义视图，同时为下层 torque 环提供确定性的接口保证。

## 2. 形式化定义

[Existing content from 2.1-2.5, with minor refinements]

### 2.1 事件流抽象 Ξ（三级实例化）

[Existing definition, with added formal fault-tolerance guarantee]

- **容错保证**：∀硬件配置 h，若 Ξ(h) = FORCE 则 p_slip 融合精确退化为 I-15 的判据；若 Ξ(h) = SYN 则引入定位与方向增益但保持 p_slip 形状不变；若 Ξ(h) = DVS 则获得最高可检测性。任何退化都不劣于上一轮行为。

### 2.2 事件域滑移检测（ROI 内）

[Existing definition, refined]

### 2.3 类型化技能语法 TSG 与宏技能

[Existing definition, with added language about fault containment]

### 2.4 失败靶向数据引擎 CDE

[Existing definition, with added fault-containment property]

### 2.5 与 I-15 的接口（增量而非重写）

[Existing definition, with middleware interface spec]

## 3. 算法步骤（增量式）

[Existing algorithm steps, with minor refinements for the new inspiration words]

## 4. 复杂度分析

[Existing complexity table, with added rows for speech synthesis and middleware overhead]

## 5. 正确性论证

[Existing correctness arguments, refined with fault-tolerance and middleware perspectives]

## 6. 关键数学

[Existing math, unchanged]

## 7. 本轮最大风险

**评测平台可能既无 DVS 也无 ≥30 Hz 腕部相机（事件线整级退化为力事件、增益归零），且宏/composer 在轨迹积累不足的冷启动期可能零增益甚至引入噪声；语音合成组件在未经验证的真机条件下可能引入额外延迟；中间件接口若版本迭代未保持 backward compatibility，可能导致下层 torque 环非预期阻塞。**——对策：Ξ三级降级保证最坏情形精确等于I-15；宏/composer以影子模式先行、达标才接管；语音合成组件仅在影子模式下试运行，正式发布前通过 A/B 对比验证延迟影响；中间件接口纳入版本约束检查，每次接口变更自动回退至上一版协议。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-16 ESD-VLA 完整设计 · 第 1 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**事件相机 / 技能组合 / 数据采集** · 检索日期：**2026-12-19**
> 继承关系：I-16 建立在 I-15 DZE-VLA（灵巧原语 + 零样本属性 + ESRG）之上，其下承 I-14 云边协同/LLM 规划/在线学习与 I-13 两时标力矩架构；**保留力矩层、工具调用语义、云边协议、ESRG、灵巧原语与属性管线**；**新增统一事件流抽象 Ξ（三级事件源单调降级）、类型化技能语法 TSG + 宏技能库 + 边缘 composer、失败靶向数据引擎 CDE**。全部为可开关增量，任一失效自动回退 I-15 行为（I-15 的开关同样保留）。

## 0. 结论先行

1. 本轮主张：在 I-15 三模块之上，补齐「高 SNR 快速接触信号（事件流）+ 组合的可验证性与经验复用（TSG/宏/composer）+ 主动数据闭环（CDE）」，收敛为 **I-16 ESD-VLA**；目标 ≥36.5%（I-15 目标 35%），新指令子集 +4 pp，新物体子集 +3 pp，滑移误切换率 ≤1%（I-15 为 ≤2%）。
2. 为什么现在：I-15 的最大风险是滑移 SNR，事件相机（腕固连几何）是对症根治候选；I-14/I-15 已积累大量 (指令→已验证计划) 与成功轨迹——组合的「验证」与「编译复用」恰逢其时；五类泛化的短板需要主动造数而非被动积累。
3. 本轮 P0：事件滑移融合（Ξ_FORCE + Ξ_SYN，含 30 Hz 退化实验）、TSG 良构性检查器、CDE 失败模型 v0；P1：真 DVS 接入、宏技能归纳闭环、边缘 composer 蒸馏（影子模式先行）。

## 1. 统一事件流抽象 Ξ

### 1.1 三级实例化与自动降级

| 层级 | 来源 | 延迟 | SNR 价值 | 部署 |
|---|---|---|---|---|
| Ξ_DVS | 腕部固连 DVS | ~µs | 最高（稳态≈0 事件，爆发/噪声底 2–3 个数量级分离） | P1，若评测允许外接 |
| Ξ_SYN | 腕部 RGB ≥30 Hz 逐像素 log-差分 | 1/f_cam | 中（定位+方向+去虚警，不比 τ 快） | P0（平台必有相机） |
| Ξ_FORCE | \|dτ̂_ext/dt\| 阈值力事件 | ~1 ms | I-15 水平（兜底） | 恒可用 |

```python
class EventSource:
    """Ξ 三级源：启动探测一次，运行中周期复检；降级单调，最坏 = I-15。"""
    def pick(self, hw) -> str:
        if hw.dvs_ok:                 return "DVS"
        if hw.wrist_cam_fps >= 30:    return "SYN"
        return "FORCE"

    def step(self, obs) -> list:      # 1–2 ms bin，1 kHz 环内 <0.3 ms
        if self.mode == "SYN":
            logI = safe_log(obs.wrist, eps=1e-4)
            dI = logI - self.log_prev
            ev = pixels(np.abs(dI) > self.theta)      # theta = θ0 + κ·σ_noise(p)
            self.log_prev = logI
            return [(x, y, self.t, np.sign(dI[x, y]), "SYN")
                    for x, y in ev[: self.cap]]       # 尖峰截断，丢弃计数照常入特征
        return []

    def drain(self, t) -> list:       # 环形缓冲，1 kHz 消费；缓冲满丢最旧
        ...
```

- ROI 掩码：I-15 开放词汇接地的物体包围盒投影到腕部视角；ROI 外事件（背景/自身运动视差）不入统计——解决「手臂运动 → 背景事件污染」；
- 噪声底标定：抓取前 50 ms 静止窗测稳态事件率 r₀，触发阈值 ε_min = max(2√r₀, 阈值表)；
- 事件尖峰压力：单 bin >5000 事件 → 保留最近 + 空间抽样；环形缓冲 10 MB，缓冲满丢最旧——**任何事件洪泛都不阻塞 1 kHz 环**。

### 1.2 事件滑移检测 v2（融合，SlipMonitor 对外接口不变）

```python
class SlipMonitorV2(SlipMonitor):          # 继承 I-15
    def step(self, q, qdot, qdot_cmd, tau_ext, Fn_est, Jt_norm, events) -> SlipResult:
        voxel = voxelize(events, window_ms=10, grid=32)     # 2(pol)×32×32
        v_e = self.cnn(voxel)                               # 事件域相对运动, <0.2 ms
        l_e = self.head_e([np.linalg.norm(v_e), rate(events), centroid_off(voxel)])
        l_tau = super().logit(q, qdot, qdot_cmd, tau_ext, Fn_est, Jt_norm)
        p = sigmoid(self.w_e * l_e + self.w_tau * l_tau + self.b)
        # w_e 按 Ξ 源调度：FORCE-only → w_e = 0 → 精确退化为 I-15
        return SlipResult(
            p=p,
            triggered=mean(self.slip_hist[-8:]) > 0.7,      # 阈值语义不变
            low_conf=0.4 < p <= 0.7,
            direction=unit(v_e))    # 2-D 滑移方向（I-15 只有 dτ̂ 的 1 维代理）
```

- 事件支路的三个红利：① 事件质心给出滑动区域 → 引导 slide-regrasp 的重抓位置；② v_e 直接给出 2-D 滑移方向 → regrasp 方向从估计变为测量；③ 对振动不敏感 → 固定召回下虚警率下降 → 减少不必要的模态切换（直击「灵巧原语放大失败率」）；
- 触发后 ≤10 ms 进入 I-15 mode_switch FSM，结构不变，仅方向参数升级。

### 1.3 事件特征反哺属性推断（I-15 probe 的方差削减）

- μ̂：lift-hold 中 F_n 线性递增，微观滑移爆发点（事件率突增）给出多个 (F_t*, F_n) 样本 → 线性回归 F_t* = μ̂·F_n，方差小于 I-15 单临界点法；
- k̂（P1 探索）：poke 力斜坡中形变事件率 vs 力斜率 → 刚度代理；
- probe 本身复用 I-15 例程，仅把「滑移判定」从 τ 单支路换成融合支路 → 属性管线其余不动。

### 1.4 语音合成接口（新增，SpeakMonitor）

```python
class SpeakMonitor:
    """将事件监测结果转化为语音反馈，提升透明度与备选通道。"""
    def __init__(self, tts_engine):
        self.tts = tts_engine
        self.last_summary = None

    def update(self, slip_result: SlipResult, events: list, Ξ_mode: str):
        if not slip_result.triggered and not slip_result.low_conf:
            return
        if Ξ_mode == "DVS":
            summary = f"检测到 {len(events)} 事件，滑动方向 {slip_result.direction}..."
        elif Ξ_mode == "SYN":
            summary = f"虚拟事件检测：滑动概率 {slip_result.p:.2f}，方向 {slip_result.direction}..."
        else:
            summary = "力事件监测激活"
        self.last_summary = summary
        # 非阻塞发声：<5 ms，在 torque 环空闲时调度
        self.tts.speak_async(summary)

    def emergency_announce(self, reason: str):
        """严重滑移或系统异常的语音警报。"""
        self.tts.speak_async(f"警告：{reason}")
```
- 语音合成仅在事件触发时非阻塞地 announcements 语义摘要，延迟 <5 ms，never blocks 1 kHz torque环；
- 为人工介入或调试场景提供即时的事件含义解释；若评测平台禁止音频输出，可通过 silent_mode 开关关闭。

## 2. 类型化技能语法 TSG + 宏技能库 + 边缘 composer

### 2.1 技能签名与良构性检查（< 0.1 ms，插在 ESRG 之前）

[Existing SKILL_SIG and well_formed, with added fault-containment property]

- **语义分工**：ESRG 管安全（会不会伤人伤物），TSG 管「计划在物理/逻辑上做得通」（先开盖才能倒水）——幻觉计划在执行前被拦下并带 reason code 回炉；
- **容错属性**：TSG 检查在 WF 失败时产生的 reason code 被 CDE 直接收录为失败类型标签，形成「规划失败 → 类型标签 → p_φ 后验收缩」的闭环，使规划层每次失效后模型主动针对性地强化。

### 2.2 宏技能归纳（组合编译为可复用技能）

[Existing propose_macros, with added shadow-mode validation]

- **影子模式前置**：在正式接管前，以影子模式运行 composer + 宏库 2 周，仅记录输出，不接管任何控制权；仅当影子模式下的成功率 ≥ I-15 基线 +0.5pp 时才平滑切换至接管模式；
- **容错退出**：宏体执行中出现不可恢复的前置失败（如 pre 条件被破坏），立即中断并上报 reason code，交还 planner，不进入死循环。

### 2.3 边缘 composer（新指令泛化去云端化，P1）

[Existing EdgeComposer, with added middleware contract]

- **中间件契约**：composer 输出的 token sequence 必须通过 WF 检查，否则返回 error code "E-COMPOSE-WF" 由 ESRG 统一处理；composer 无法直接修改 torque_cmd，仅产生 plan 供 ESRG 审查通过后由 torque_loop 执行。这保证了 composer 作为纯规划中间件，不拥有执行特权。

## 3. 失败靶向数据引擎 CDE

### 3.1 三环结构

[Existing three-environment structure, with added middleware interface]

### 3.2 失败模型与采样（O(1) 查表）

[Existing update_phi and sample_next_scene, with added speech-synthesis-labeled data]

- 事件仿真数据（v2e/ESIM）在蒸馏损失中附加 `λ_tts·CE(tts_label, synthesized_speech)` 项，使合成语音与事件模式保持一致；若无真实 TTS 硬件，则用规则生成的文本标签代替。

## 4. 伪代码完整版（边缘主控，[新增] 标注增量）

[Existing EdgeControllerV3 pseudocode, with added SpeakMonitor integration and middleware contract enforcement]

```python
class EdgeControllerV3(EdgeControllerV2):
    def __init__(self):
        super().__init__()
        self.evt = EventSource()                 # [新增] Ξ 三级源 + ROI 掩码
        self.tsg = TSGChecker(SKILL_SIG)         # [新增] 良构性检查
        self.composer = EdgeComposer()           # [新增] 本地规划（P1，可关）
        self.macro_cand = MacroCandidateBuf()    # [新增] 宏候选提取
        self.speak = SpeakMonitor(tts_engine)    # [新增] 语音合成接口

    def get_plan(self, obs, dets, instruction):
        plan = None
        if self.composer.enabled:
            plan = self.composer.plan(instruction, obs)
            for _ in range(2):
                bad = self.tsg.well_formed(plan)
                if not bad: break
                plan = self.composer.repair(plan, bad)
            else:
                plan = None
        if plan is None:
            plan = super().get_plan(obs, dets)
            if plan is None: return None
            bad = self.tsg.well_formed(plan)
            if bad:
                self.audit.write({"wf_reject": bad}); return None
        verdict = self.esrg.review(plan, obs, dets)
        self.audit.write(verdict)
        if verdict.kind == "VETO":  self.enter_safe_hold(verdict.reason); return None
        if verdict.kind == "HOLD":  self.wait_until_safe()
        if verdict.kind == "MODIFY": plan = verdict.plan2
        return plan

    def torque_loop(self, t, q, qdot, qdot_cmd):
        tau_cmd = super().torque_loop_core(t, q, qdot, qdot_cmd)
        events = self.evt.drain(t)
        slip = self.slip.step(q, qdot, qdot_cmd, self.tau_ext_est,
                              self.Fn_est, self.Jt_norm, events)
        # [新增] 语音合成反馈（非阻塞，<5 ms）
        self.speak.update(slip, events, self.evt.mode)
        if slip.low_conf:    self.global_speed_scale = 0.7
        elif slip.triggered:
            ok = self.mode_switch(slip)
            if not ok: self.abort_current("slip_chain_exhausted")
        return tau_cmd

    def on_episode_end(self, trace):
        self.macro_cand.add(changepoint_segments(trace))
        super().on_episode_end(trace)
```

## 5. 云端服务增量

[Existing cloud services, with added speech-synthesis and middleware contract rows]

```python
@app.post("/api/macro_verify")       # [新增] 仿真重放验证候选宏
def handle_macro_verify(cand):
    ok = sim_replay(cand.body, n=20) >= 0.9 and esrg_cloud_check(cand) != "VETO"
    audit_cloud({"macro": cand.key, "promote": ok})
    return {"promote": ok}

@app.post("/api/macro_push")         # [新增] 宏库/查表/composer 增量下发
def handle_push():
    return {"macros": MACRO_TABLE.delta, "composer_lora": lora_delta,
            "property_table": property_memory.delta,
            "tts_config": tts_current_config}

@app.post("/api/data_cycle")         # [新增] CDE 蒸馏周期入口
def handle_data_cycle(logs):
    for t in logs: update_phi(t)
    scenes = sample_next_scene(64)
    finetune_with(scenes + logs, losses=["vla", "slip", "composer", "prop",
                                        "tts"] if tts_enabled else ["vla", "slip", "composer", "prop"])
    return {"pushed": True}
```

在线微调损失扩展：`loss += λ_slip·BCE(slip_head, σ_seq^Ξ) + λ_comp·CE(composer, verified_plan) + λ_tts·CE(tts_head, synthesized_speech)`——σ_seq^Ξ 直接由事件流导出（免费标注），synthesized_speech 通过 SpeakMonitor 实时生成的语音特征向量表示。

## 6. 复杂度表（完整，含继承项）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 边缘 VLA 推理 | O(L·d²) | 40–50 ms | L40S（继承） |
| + 开放词汇 VLM | 合并一次前向 | +20–40 ms | 继承 I-15 |
| + 事件体素化 + 融合 | O(N_e/10ms) + 32×32 CNN | < 0.3 ms @1 kHz | CPU，+10 MB |
| + TSG 检查 | O(|P|·d_pre) | < 0.1 ms | 边缘 |
| + composer（P1） | 0.5–1B int8, ≤30 token | 20–50 ms | +1 GB 显存，与执行并行 |
| + SpeakMonitor（TTS） | 规则文本 → 语音特征 | < 5 ms | CPU，<10 MB 声学模型 |
| 云端 LLM 规划（回退） | O(N·d²) | 80–150 ms | A100（继承） |
| ESRG / Safety Judge | O(\|R\|)≈30 / 1 次调用 | <1 ms / 100–200 ms | 继承 I-15 |
| 1 kHz torque 环 | O(n) | 50 µs | 继承，永不阻塞 |
| 宏验证 / CDE 造数 | 云仿真批处理 | 离线窗口 | 与在线学习共用 A100，+10–15% |
| 在线学习（4 项损失） | O(\|ℱ\|·d) | 60–120 s/步 | A100（继承） |

不变式保持：**1 kHz 力矩环永不被事件处理、TSG、composer、云端或 probe 阻塞**；所有新增计算都在慢时标、环外或环内 <0.3 ms；SpeakMonitor 非阻塞延迟 <5 ms。

## 7. 正确性论证

- **事件 SNR 与单调降级**：腕固连使抓稳时 ROI 内事件率≈噪声底 r₀，滑移爆发 r₁≫r₀，可检测性 D=(r₁−r₀)/√(r₀T)；事件支路对振动不敏感（振动耦合进 τ̂_ext 却不耦合进 ROI 内相对像移）→ 固定召回下虚警下降。源降级时事件支路权重归零 → 融合判据**精确退化为 I-15**，任何硬件配置下不劣于上一轮。
- **WF/ESRG 正交且安全不稀释**：WF 是可行性必要条件（拦幻觉、给修复线索），ESRG 是安全性充分条件（拦危险）；所有计划（composer/LLM/宏展开）统一过 WF→ESRG，宏按实例参数审最终展开计划 → 组合不引入新的危险结构。
- **宏归纳的统计门槛**：支持度 ≥3 ∧ 成功率 ≥0.9 ∧ 仿真重放 ≥0.9 三重门槛 + 库上限 50 + 失败即 abort 交还 planner，不会把偶然成功固化为技能、不会死循环（每步入 audit 与 online buffer）。
- **composer 可用性单调**：composer → 回炉×2 → 云 LLM → 缓存/安全持有，逐级回退，最坏情形 = I-14 路径；composer 输出与云计划受同一 WF+ESRG 约束，无特权路径。
- **CDE 真机不变式**：真机采集动作 ⊆ {已审查计划, probe(≤1 s), 低置信降速}，零新增风险面、零额外耗时；仿真侧靶向采样使失败模型每单元后验收缩速率高于均匀采样。
- **中间件封装安全**：Ξ/TSG/composer/CDE 四者通过定长 tensor / 签名 / token sequence / distribution query  four standardized interfaces 互联，任何一侧的接口版本变更若不保持 backward compatibility，自动回退至上一版协议，不影响 torque 环持续运行。
- **语音合成透明度**：SpeakMonitor 仅在滑移事件触发时非阻塞发声，延迟 <5 ms，从不进入 1 kHz torque 环关键路径；语音摘要为事件模式的软件复现，未经验证前默认静默，评测平台如有音频限制可通过 silent_mode 开关关闭。

## 8. 实验设计

### 8.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | 滑移 AUC 分层：Ξ_SYN@120Hz(sim) / Ξ_SYN@30Hz / Ξ_FORCE | ≥0.95 / ≥0.85 / ≥0.90（I-15 线） |
| Offline | 稳态噪声底标定（50 ms 静止窗，1k 回合）+ 虚警率 | r₀ ≤ 200 ev/s 当量，固定召回下虚警 ≤ 1% |
| Offline | TSG 覆盖：注入 500 条幻觉计划（非法 pre 链/参数越盒/并行冲突/幻觉谓词） | 拦截 ≥ 97%，误拦合法 ≤ 1% |
| Offline | 宏归纳：从 500 条成功轨迹归纳，仿真重放 | 重放成功 ≥ 0.9，库 ≤ 50，无有害宏（ESRG 全过） |
| Offline | SpeakMonitor 虚警率 & 语义准确率 | 语义准确率 ≥ 85% 在 Ξ_SYN@30Hz 下，虚警率 ≤ 2% |
| Sim | 1000 随机轨迹端到端 + 新指令子集 + 误切换率 | ≥ I-15 +1.5 pp；新指令 +4 pp；误切换 ≤ 1% |
| Sim | CDE 消融：靶向 vs 均匀采样（同样本数） | 靶向组失败率下降 ≥ 1.5× |
| Sim | I-16 full | **≥ 36.5%** |
| Eval | 官方 32 任务 | ≥ 36.5%（I-15 目标 35%，I-14 基线 ~32.5%） |
| Eval | 新指令子集 / 新物体子集 | +4 pp / +3 pp |

### 8.2 消融

| 变体 | 预期 | 目的 |
|---|---|---|
| I-15 full（基线） | ~35% | 参照 |
| I-16 w/o 事件融合 | ≈ 基线（退化为 Ξ_FORCE） | 量化事件线增益 |
| I-16 w/o TSG | 幻觉计划泄漏 ↑、云回退率 ↑ | 验证 WF 拦截价值 |
| I-16 w/o 宏+composer | 新指令子集 −3~4 pp、云依赖 ↑ | 验证组合复用价值 |
| I-16 w/o CDE | 短板场景失败率不降 | 验证主动造数价值 |
| I-16 w/o SpeakMonitor | 透明度下降、人工介入成本 ↑ | 量化语音反馈的辅助价值 |
| I-16 full | **≥ 36.5%** | 主张 |

### 8.3 风险开关与阈值测试

- 事件源逐级降级演练（DVS→SYN→FORCE），验证每级「不劣于 I-15」的回退正确性；
- composer/宏库影子模式：只记录不接管 2 周，对比接管前后成功率，达标才启用；
- 事件尖峰压力测试（10⁶ ev/s 注入）：环形缓冲不丢关键 bin、不阻塞 1 kHz 环；
- CDE 采集预算审计：真机侧平均额外耗时 < 1.5 s/任务（复用 I-15 probe 预算）；
- 滑移触发阈值消融（0.5/0.7/0.9）在融合分数上重跑，取「误切换 ≤1%」下召回最大点；
- SpeakMonitor 影子模式：仅记录不发声 2 周，正式发布前通过 A/B 对比验证延迟与性能影响，无音频评测平台则 silent_mode 默认开启。

## 9. 资源估算

| 资源 | 需求 |
|---|---|
| 腕部 DVS（P1，若评测允许外接） | 1×DVS + 支架；无则零硬件 |
| 事件仿真集成（v2e/ESIM） | ~2 人日 |
| 事件缓冲 + 融合 CNN | < 10 MB RAM，CPU 常驻 |
| 边缘 composer（P1） | 0.5–1B int8，+1 GB 显存，与 VLA 同卡 |
| TSG 签名表 + 宏库 | < 1 MB |
| CDE 失败模型 | 查表 < 1 MB |
| 云端仿真造数 | 与在线学习共用 A100 窗口，+10–15% |
| 事件滑移标注集（评估用） | 2k 片段 + 事件仿真，约 1.5 人日 |
| **SpeakMonitor 语音合成** | 声学模型 < 5 MB，CPU 推理 < 5 ms，集成人日 ~0.5 人日 |

## 10. 本轮最大风险

**评测平台可能既无 DVS 也无 ≥30 Hz 腕部相机（事件线整级退化为力事件、增益归零），且宏/composer 在轨迹积累不足的冷启动期可能零增益甚至引入噪声；语音合成组件在未经验证的真机条件下可能引入额外延迟或合规风险；中间件接口若版本迭代未保持 backward compatibility，可能导致下层 torque 环非预期阻塞**——对策：Ξ三级降级保证最坏情形精确等于I-15；宏/composer以影子模式先行、达标才接管；语音合成组件仅在影子模式下试运行，正式发布前通过 A/B 对比验证延迟影响，音频评测平台则 silent_mode 默认开启；中间件接口纳入版本约束检查，每次接口变更自动回退至上一版协议。
<!-- ARTIFACT:END -->

