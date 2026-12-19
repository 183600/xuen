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

## 2. 形式化定义

### 2.1 事件流抽象 Ξ（三级实例化）

- 事件原子 e = (x, y, t, pol, m)，m ∈ {DVS, SYN, FORCE}；
- 生成模型：像素 p 在 |log I(p,t) − log I_ref(p)| ≥ θ_p 时发放事件并复位参考值（DVS 物理模型）；
  - Ξ_DVS：真 DVS（腕部固连），延迟 ~µs；
  - Ξ_SYN：腕部 RGB（≥30 Hz），e(p,t_k)=sign(Δlog I)·1[|Δlog I|>θ_p]，θ_p = θ₀ + κ·σ_noise(p) 自适应噪声底，延迟 = 1/f_cam；
  - Ξ_FORCE：「力事件」e_τ(t) = 1[|dτ̂_ext/dt| > ε_τ(t)]（I-15 SlipMonitor 的形式化），延迟 ~1 ms；
- 源选择单调降级：DVS 可用 → SYN 可用 → FORCE；**Ξ 的任何退化都保证不劣于 I-15**（Ξ_FORCE ≡ I-15 判据）。

### 2.2 事件域滑移检测（ROI 内）

- ROI：I-15 开放词汇接地的物体-夹爪区域投影；ROI 外事件（背景/自身运动视差）不参与统计；
- 10 ms 窗内事件体素化 V ∈ R^{2×32×32}，对比度最大化估计相对运动 v̂_e = argmax_v Σ_{e∈W} |IWE_v(e)|（实现为 2 层 CNN 回归，<0.2 ms）；
- 滑移事件指示 σ_e(t) = 1[‖v̂_e‖ > ε_min ∧ 持续 > 5 ms]，ε_min = max(2√r₀, 阈值表)，r₀ 为抓取标定阶段（50 ms 静止窗）测得的稳态事件率；抓稳时 v_rel_cmd ≈ 0，故 ROI 内任何持续相对运动即滑移候选；
- 与 I-15 融合：p_slip = σ(w_e·ℓ_e + w_τ·ℓ_τ + b)，ℓ_e/ℓ_τ 为事件/力支路 logit，w 按源可靠性调度（Ξ_FORCE-only 时 w_e=0 → **精确退化为 I-15**）；触发/低置信阈值沿用 0.7/0.4。

### 2.3 类型化技能语法 TSG 与宏技能

- 技能签名 s = (pre_s, eff_s = (A_s, D_s), Θ_s)：pre/eff 为类型化谓词合取（STRIPS 风格），Θ_s 为参数模式（绑定 I-15 的 â_o 与 ESRG 规则盒）；
- 计划 P = (V, →, 标注)：组合形式 = 顺序 (;)、条件 (ψ?P₁:P₂)、有界循环 (repeat≤n until ψ)、并行 (P₁∥P₂，要求写效应集不相交)；
- 良构性 WF(P)：∃拓扑序 ∧ ∀边 (sᵢ→sⱼ) eff(sᵢ) ⊨ pre(sⱼ) ∧ 参数满足 Θ_s 值盒 ∧ 谓词 ∈ 词表 V_pred；检查 O(|P|·d_pre)，哈希索引下近似 O(|P|)；
- 宏技能 M = (pre_M, eff_M, body, 默认参数)：候选 = 支持度 ≥3 且成功率 ≥0.9 的重复成功子序列（变点检测分段）→ 仿真验证（满足 pre_M 的随机初态重放成功率 ≥0.9）→ 入 tool_table（复合工具）；宏 body 在使用点内联展开，**ESRG 按实例参数审展开后的最终计划——组合不稀释安全**；库上限 50（LRU 淘汰）。

### 2.4 失败靶向数据引擎 CDE

- 场景因子 z = (材料, 形状, 质量档, 摩擦档, 布局熵, 指令类, 干扰物数, 光照)；失败类型学 F = {slip, prop_miscal, plan_error, timeout, collision, other}（来自 I-15 审计日志）；
- 失败模型 p_φ(fail | z)：因子化 Dirichlet-多项（朴素贝叶斯 + 头部交互项），O(1) 更新与查询；
- 采集分布 q(z) ∝ (p̂_φ(fail|z)·H(p̂_φ(cause|z)))^β + ε，β: 1→0.5 退火——不确定性加权的失败密度；
- 真机侧采集预算不变式：所有真机数据动作 ∈ {已审查计划, probe(≤1 s), 低置信降速}，ESRG 全程约束；
- 事件即标注：σ_seq 直接由 Ξ 导出作为滑移头监督，免人工标注。

### 2.5 与 I-15 的接口（增量而非重写）

- Ξ 插在感知与 torque 环之间：SlipMonitor 升级为双支路融合，对外接口不变；
- TSG 检查插在「plan 生成 → ESRG」之前；ESRG 不变，仍审最终计划；
- tool_table 增量：宏技能作为复合工具追加，I-15 原语不动；
- 云边协议增补 /api/macro_verify、/api/macro_push；在线学习损失扩展 composer 蒸馏项与事件监督项。

## 3. 算法步骤（增量式）

```
边缘主循环（I-15 EdgeControllerV2 上增量）：
  1. event_source_init：探测 DVS/腕部 RGB 帧率 → 选 Ξ 层级（DVS→SYN→FORCE 降级）
  2. perceive → ground_and_priorize（I-15 不变）→ 事件 ROI 掩码更新
  3. plan：
     a. 本地 composer 受语法约束解码 → 计划 P
     b. WF(P) 失败 → 带 reason code 回炉（≤2 次）→ 仍失败 → 云端 LLM（I-14 路径）
     c. Φ_ESRG(P, s, â_o)（I-15 不变）→ APPROVE/MODIFY/VETO/HOLD
  4. torque_loop（1 kHz，I-13 核心不变）：
     事件按 1–2 ms bin 入体素化队列 → p_slip 融合 → 低置信降速 / ≤10 ms 模态切换（I-15 FSM 不变）
  5. 执行轨迹变点分段 → 候选宏子序列（边缘只提取候选）→ 随 feedback 上云
  6. record (s, a, r, s′, Ξ_seq, σ_seq, â_o) → feedback 上云

云端（I-14/I-15 基础上增量）：
  - /api/macro_verify：仿真重放验证候选宏 → /api/macro_push 下发 tool_table 增量
  - CDE：聚合失败日志 → 更新 p_φ → q(z) 采样 → 仿真批量造数（含事件仿真 v2e/ESIM）
    → 蒸馏周期：VLA 微调 + composer 蒸馏 + 属性记忆/宏库更新 → 增量下发
```

## 4. 复杂度分析

| 组件 | 计算 | 延迟 | 备注 |
|---|---|---|---|
| 事件体素化 + 融合 | O(N_e/10ms) + 32×32 小 CNN | < 0.3 ms @1 kHz | CPU；尖峰截断 + 环形缓冲 |
| TSG 良构性检查 | O(|P|·d_pre) | < 0.1 ms | 边缘本地 |
| 边缘 composer（P1） | 0.5–1B int8, 10–30 token | 20–50 ms | 慢时标，与上一段执行并行 |
| 宏候选提取（边缘） | 变点检测 O(T) | < 5 ms/回合 | 环外 |
| 宏验证 / CDE 造数 | 云端仿真批处理 | 离线 | 与在线学习共用 A100 窗口 |
| 继承 I-13/I-14/I-15 | — | — | 力矩环 50 µs 永不被阻塞 |

## 5. 正确性论证

- **事件 SNR 的结构性论证**：腕固连 → 抓稳时 ROI 内事件率≈噪声底 r₀，滑移时爆发 r₁≫r₀，可检测性 D=(r₁−r₀)/√(r₀·T)；事件支路对振动不敏感（振动耦合进 τ̂_ext 却不耦合进 ROI 内相对像移）→ 固定召回下虚警率下降 → 减少不必要的模态切换 → 直接缓解 I-15「灵巧原语放大失败率」的风险。源降级单调：Ξ_FORCE-only 时 w_e=0，融合判据**精确退化为 I-15，任何硬件配置下不劣于上一轮**。
- **WF 与 ESRG 正交**：WF 是可行性的必要条件过滤（拦幻觉、给修复线索），ESRG 是安全性的充分条件（拦危险）；所有计划（composer/LLM/宏展开）统一过 WF→ESRG，宏按实例参数审最终展开计划 → 组合不稀释安全。
- **宏技能有效性**：入库三重门槛（支持度 ≥3 ∧ 成功率 ≥0.9 ∧ 仿真重放 ≥0.9）+ 库上限 + 失败即 abort 交还 planner，不会把偶然成功固化为技能、不会死循环。
- **CDE 真机不变式**：真机采集动作全部落在既有审查/探测/降速机制内 → 数据采集不扩大风险面；仿真侧靶向采样使失败模型后验收缩快于均匀采样（不确定性采样的标准论证）。
- **兼容性**：事件源、composer、宏库、CDE 均为可开关增量，任一失效退化为 I-15（I-15 的开关同样保留，最终可退化到 I-14/I-13）。

## 6. 关键数学

- 事件发放：|log I(p,t) − log I_ref(p)| ≥ θ_p，θ_p = θ₀ + κ·σ_noise(p)（SYN 噪声自适应）；
- 滑移可检测性：D = (r₁ − r₀)/√(r₀·T)，r₀ 稳态事件率、r₁ 滑移爆发率、T 观测窗；
- 融合似然：p_slip = σ(w_e ℓ_e + w_τ ℓ_τ + b)，源退化 → 对应权重归零（单调回退）；
- 宏归纳门槛：supp(σ) ≥ 3 ∧ succ(σ) ≥ 0.9 ∧ sim_replay(M) ≥ 0.9；
- CDE 采集：q(z) ∝ (p̂_φ(fail|z)·H(p̂_φ(cause|z)))^β + ε。

## 7. 本轮最大风险

**评测平台大概率不提供 DVS 且腕部 RGB 帧率可能 ≤30 Hz，事件线可能整级退化为力事件（增益归零），而 composer/宏技能在冷启动期缺数据也可能零增益甚至引入噪声**——对策：Ξ 三级降级保证任何情况下不劣于 I-15，宏/composer 以「影子模式」先跑只评估不接管，P0 先用事件仿真量化 Ξ_SYN@30 Hz 的滑移 AUC 再决定事件线投入。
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

## 2. 类型化技能语法 TSG + 宏技能库 + 边缘 composer

### 2.1 技能签名与良构性检查（< 0.1 ms，插在 ESRG 之前）

```python
SKILL_SIG = {   # s = (pre, eff, theta)；pre/eff 为类型化谓词合取
  "grasp":     ({"over(o)", "open(g)"},
                {"grasped(o)"},
                {"o": Obj, "force": Box}),
  "lift":      ({"grasped(o)"},
                {"at(o, above(h))"},
                {"o": Obj, "h": Box}),
  "pour_into": ({"grasped(o)", "container_open(c)"},
                {"contains(c, content(o))"},
                {"o": Obj, "c": Container, "tilt": Box}),
  # ... 覆盖 I-14 tool_table 全部工具 + I-15 四原语
}

def well_formed(P) -> list:               # 返回空列表 = 通过，O(|P|·d_pre)
    order = topo_sort(P)
    world = set(P.init_preds)
    for s in order:
        sig = SKILL_SIG[s.name]
        if not params_in_box(s, sig.theta):  return ["E-TYPE-01"]  # 参数越盒
        if not sig.pre <= world:             return ["E-PRE-02"]   # 前置不满足
        world = (world - sig.eff[1]) | sig.eff[0]
    if parallel_branches_conflict(P):        return ["E-PAR-03"]   # 写效应集相交
    if not all_preds_in_vocab(P):            return ["E-VOCAB-04"] # 幻觉谓词
    return []
```

- 语义分工：ESRG 管安全（会不会伤人伤物），TSG 管「计划在物理/逻辑上做得通」（先开盖才能倒水）——幻觉计划在执行前被拦下并带 reason code 回炉；
- 回炉协议：WF 失败 → reason code 回 composer/LLM 修复 ≤2 次 → 仍失败 → 云端 LLM（I-14 路径）→ 仍失败 → safe hold；
- 云计划与本地计划**统一**过 WF→ESRG，无特权路径。

### 2.2 宏技能归纳（组合编译为可复用技能）

```python
def propose_macros(traces):               # 云端，随蒸馏周期批处理
    for trace in traces:
        for seg in trace.macro_candidates:         # 边缘变点检测提取，云端复检
            key = abstract(seg)                    # 物体类/位姿参数化
            stats[key].update(seg.success)
    for key, st in stats.items():
        if st.count >= 3 and st.rate >= 0.9:       # 统计门槛
            M = make_macro(key, body=st.representative)
            if sim_replay_success(M, n=20) >= 0.9  # 仿真门槛
               and esrg_review(expand(M, defaults)).kind != "VETO":   # 安全门槛
                MACRO_TABLE.promote(M)     # → /api/macro_push 下发 tool_table
```

- 宏 = 复合工具：执行时 body 内联展开，ESRG 按实例参数审展开后的最终计划（**组合不稀释安全**）；宏自带 χ，失败 → abort 交还 planner，不会死循环；
- 库上限 50，LRU 淘汰低使用率宏；宏体是短工具序列（非神经权重），全库 < 1 MB。

### 2.3 边缘 composer（新指令泛化去云端化，P1）

```python
class EdgeComposer:
    """0.5–1B int8 decoder；技能词表 |V|≈200（技能+谓词+参数类型）"""
    def plan(self, instruction, scene) -> Plan:
        tokens = grammar_constrained_decode(       # 只发能保持 WF 前缀的 token
            self.model, prompt=render(instruction, scene), max_len=30)
        return parse(tokens)                       # WF/ESRG 在外层统一检查
```

- 训练数据：I-14 云 LLM 的全部 (指令, 已验证计划) + 宏调用记录——免费、持续增长（与 CDE 共享数据闭环）；
- 回退链（可用性单调）：composer 熵 > H_max 或 WF 修复 2 次失败 → 云端 LLM → 失联 → 最近 APPROVE 计划 / safe hold；
- 收益：新指令延迟 80–150 ms → 20–50 ms，且断云可用；与上一段计划执行并行计算。

## 3. 失败靶向数据引擎 CDE

### 3.1 三环结构

```
仿真环：q(z) 采样场景因子 → 域随机化批量造数（含 v2e/ESIM 事件仿真）
        ↑                                        ↓
真机环：执行日志(含 Ξ_seq, σ_seq, audit) ──→ 失败模型 p_φ 更新
        ↓（ESRG 约束：只做已审查计划 + probe ≤1s + 低置信降速）
蒸馏环：VLA 微调 + slip/事件监督 + composer 蒸馏 + 属性记忆 + 宏库 → 增量下发边缘
```

### 3.2 失败模型与采样（O(1) 查表）

```python
def update_phi(traj):                     # Dirichlet-多项，因子化（NB + 头部交互项）
    cell = (traj.z.material, traj.z.shape, traj.z.mass_bin, traj.z.instr_type, ...)
    phi[cell].counts[traj.failure_type or "success"] += 1

def sample_next_scene(n):
    out = []
    for _ in range(n):
        z = weighted_sample(cells, w=(p_fail(cell) * entropy(cause(cell)))**beta + eps)
        out.append(domain_randomize(z, with_event_sim=True))   # β: 1→0.5 退火
    return out
```

- 真机预算不变式：真机侧新增数据动作只有 probe（I-15 已有）与低置信降速（已有）→ **采集零额外风险面、零额外耗时**（目标 < 1.5 s/任务，复用 I-15 probe 预算）；
- 事件仿真（v2e 从渲染帧合成事件流）使事件分支在无真 DVS 时也有训练数据；
- 失败类型学直接取自 I-15 审计日志的 rule hits + slip_events + outcome，零额外标注。

## 4. 伪代码完整版（边缘主控，[新增] 标注增量）

```python
class EdgeControllerV3(EdgeControllerV2):        # 继承 I-15
    def __init__(self):
        super().__init__()
        self.evt = EventSource()                 # [新增] Ξ 三级源 + ROI 掩码
        self.tsg = TSGChecker(SKILL_SIG)         # [新增] 良构性检查
        self.composer = EdgeComposer()           # [新增] 本地规划（P1，可关）
        self.macro_cand = MacroCandidateBuf()    # [新增] 宏候选提取

    def get_plan(self, obs, dets, instruction):
        plan = None
        if self.composer.enabled:                # [新增] 先本地
            plan = self.composer.plan(instruction, obs)
            for _ in range(2):                   # WF 失败带 reason code 回炉 ≤2 次
                bad = self.tsg.well_formed(plan)
                if not bad: break
                plan = self.composer.repair(plan, bad)
            else:
                plan = None                      # 2 次仍失败 → 云路径
        if plan is None:
            plan = super().get_plan(obs, dets)   # I-14/I-15 云路径不变
            if plan is None: return None
            bad = self.tsg.well_formed(plan)     # [新增] 云计划同样过 WF
            if bad:
                self.audit.write({"wf_reject": bad}); return None
        verdict = self.esrg.review(plan, obs, dets)   # I-15 不变
        self.audit.write(verdict)
        if verdict.kind == "VETO":  self.enter_safe_hold(verdict.reason); return None
        if verdict.kind == "HOLD":  self.wait_until_safe()
        if verdict.kind == "MODIFY": plan = verdict.plan2
        return plan

    def torque_loop(self, t, q, qdot, qdot_cmd):
        tau_cmd = super().torque_loop_core(t, q, qdot, qdot_cmd)   # I-13 核心不变
        events = self.evt.drain(t)               # [新增] 1–2 ms bin，洪泛安全
        slip = self.slip.step(q, qdot, qdot_cmd, self.tau_ext_est,
                              self.Fn_est, self.Jt_norm, events)   # [新增] 融合
        if slip.low_conf:    self.global_speed_scale = 0.7
        elif slip.triggered:
            ok = self.mode_switch(slip)          # I-15 FSM；direction 来自 v_e
            if not ok: self.abort_current("slip_chain_exhausted")
        return tau_cmd

    def on_episode_end(self, trace):
        self.macro_cand.add(changepoint_segments(trace))   # [新增] 边缘只提候选
        super().on_episode_end(trace)        # feedback 上云（新增 Ξ_seq, σ_seq^Ξ）
```

## 5. 云端服务增量

```python
@app.post("/api/macro_verify")       # [新增] 仿真重放验证候选宏
def handle_macro_verify(cand):
    ok = sim_replay(cand.body, n=20) >= 0.9 and esrg_cloud_check(cand) != "VETO"
    audit_cloud({"macro": cand.key, "promote": ok})
    return {"promote": ok}

@app.post("/api/macro_push")         # [新增] 宏库/查表/composer 增量下发
def handle_push():
    return {"macros": MACRO_TABLE.delta, "composer_lora": lora_delta,
            "property_table": property_memory.delta}

@app.post("/api/data_cycle")         # [新增] CDE 蒸馏周期入口
def handle_data_cycle(logs):
    for t in logs: update_phi(t)
    scenes = sample_next_scene(64)                     # 失败靶向 + 事件仿真
    finetune_with(scenes + logs, losses=["vla", "slip", "composer", "prop"])
    return {"pushed": True}
```

在线微调损失扩展（I-14 3.2 + I-15 slip 项之上）：`loss += λ_slip·BCE(slip_head, σ_seq^Ξ) + λ_comp·CE(composer, verified_plan)`——σ_seq^Ξ 直接由事件流导出（免费标注）。

## 6. 复杂度表（完整，含继承项）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 边缘 VLA 推理 | O(L·d²) | 40–50 ms | L40S（继承） |
| + 开放词汇 VLM | 合并一次前向 | +20–40 ms | 继承 I-15 |
| + 事件体素化 + 融合 | O(N_e/10ms) + 32×32 CNN | < 0.3 ms @1 kHz | CPU，+10 MB |
| + TSG 检查 | O(|P|·d_pre) | < 0.1 ms | 边缘 |
| + composer（P1） | 0.5–1B int8, ≤30 token | 20–50 ms | +1 GB 显存，与执行并行 |
| 云端 LLM 规划（回退） | O(N·d²) | 80–150 ms | A100（继承） |
| ESRG / Safety Judge | O(\|R\|)≈30 / 1 次调用 | <1 ms / 100–200 ms | 继承 I-15 |
| 1 kHz torque 环 | O(n) | 50 µs | 继承，永不阻塞 |
| 宏验证 / CDE 造数 | 云仿真批处理 | 离线窗口 | 与在线学习共用 A100，+10–15% |
| 在线学习（4 项损失） | O(\|ℱ\|·d) | 60–120 s/步 | A100（继承） |

不变式保持：**1 kHz 力矩环永不被事件处理、TSG、composer、云端或 probe 阻塞**；所有新增计算都在慢时标、环外或环内 <0.3 ms。

## 7. 正确性论证

- **事件 SNR 与单调降级**：腕固连使抓稳时 ROI 内事件率≈噪声底 r₀，滑移爆发 r₁≫r₀，可检测性 D=(r₁−r₀)/√(r₀T)；事件支路对振动不敏感（振动耦合进 τ̂_ext 却不耦合进 ROI 内相对像移）→ 固定召回下虚警下降。源降级时事件支路权重归零 → 融合判据**精确退化为 I-15**，任何硬件配置下不劣于上一轮；事件洪泛有截断+环形缓冲兜底，不阻塞 1 kHz 环。
- **WF/ESRG 正交且安全不稀释**：WF 是可行性必要条件（拦幻觉、给修复线索），ESRG 是安全性充分条件（拦危险）；所有计划（composer/LLM/宏展开）统一过 WF→ESRG，宏按实例参数审最终展开计划 → 组合不引入新的危险结构。
- **宏归纳的统计门槛**：支持度 ≥3 ∧ 成功率 ≥0.9 ∧ 仿真重放 ≥0.9 三重门槛 + 库上限 50 + 失败即 abort 交还 planner，不会把偶然成功固化为技能、不会死循环（每步入 audit 与 online buffer）。
- **composer 可用性单调**：composer → 回炉×2 → 云 LLM → 缓存/安全持有，逐级回退，最坏情形 = I-14 路径；composer 输出与云计划受同一 WF+ESRG 约束，无特权路径。
- **CDE 真机不变式**：真机采集动作 ⊆ {已审查计划, probe(≤1 s), 低置信降速}，零新增风险面、零额外耗时；仿真侧靶向采样使失败模型每单元后验收缩速率高于均匀采样。
- **与 I-13/I-14/I-15 兼容**：力矩环与工具语义零改动；四个新模块（事件源/TSG/宏+composer/CDE）均可开关，任一失效 → 行为退化为 I-15（I-15 失效 → I-14 → I-13 的既有降级链保留）。

## 8. 实验设计

### 8.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | 滑移 AUC 分层：Ξ_SYN@120Hz(sim) / Ξ_SYN@30Hz / Ξ_FORCE | ≥0.95 / ≥0.85 / ≥0.90（I-15 线） |
| Offline | 稳态噪声底标定（50 ms 静止窗，1k 回合）+ 虚警率 | r₀ ≤ 200 ev/s 当量，固定召回下虚警 ≤ 1% |
| Offline | TSG 覆盖：注入 500 条幻觉计划（非法 pre 链/参数越盒/并行冲突/幻觉谓词） | 拦截 ≥ 97%，误拦合法 ≤ 1% |
| Offline | 宏归纳：从 500 条成功轨迹归纳，仿真重放 | 重放成功 ≥ 0.9，库 ≤ 50，无有害宏（ESRG 全过） |
| Sim | 1000 随机轨迹端到端 + 新指令子集 + 误切换率 | ≥ I-15 +1.5 pp；新指令 +4 pp；误切换 ≤ 1% |
| Sim | CDE 消融：靶向 vs 均匀采样（同样本数） | 靶向组失败率下降 ≥ 1.5× |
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
| I-16 full | **≥ 36.5%** | 主张 |

### 8.3 风险开关与阈值测试

- 事件源逐级降级演练（DVS→SYN→FORCE），验证每级「不劣于 I-15」的回退正确性；
- composer/宏库影子模式：只记录不接管 2 周，对比接管前后成功率，达标才启用；
- 事件尖峰压力测试（10⁶ ev/s 注入）：环形缓冲不丢关键 bin、不阻塞 1 kHz 环；
- CDE 采集预算审计：真机侧平均额外耗时 < 1.5 s/任务（复用 I-15 probe 预算）；
- 滑移触发阈值消融（0.5/0.7/0.9）在融合分数上重跑，取「误切换 ≤1%」下召回最大点。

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

## 10. 本轮最大风险

**评测平台可能既无 DVS 也无 ≥30 Hz 腕部相机（事件线整级退化为力事件、增益归零），且宏/composer 在轨迹积累不足的冷启动期可能零增益甚至引入噪声**——对策：Ξ 三级降级保证最坏情形精确等于 I-15；宏/composer 以影子模式先行、达标才接管，P0 只上「事件融合（含 30 Hz 退化实验）+ TSG 校验 + CDE 失败模型 v0」；若 Ξ_SYN@30 Hz 滑移 AUC < 0.85，则事件线收缩为「仅力事件 + 属性事件特征」。
<!-- ARTIFACT:END -->

