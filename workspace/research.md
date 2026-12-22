# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：抗干扰 / 语音识别）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）与 SLAM-ROBUST（实例分割、同步SLAM、三层碰撞势）的全部积累，提出 **SPEECH-SHIELD-ROL**：Interference-Resilient, Multi-hypothesis, Cross-modally Authenticated Speech-to-Action for Robust Locomotion。核心主张：此前所有轮次都把语音命令 $u^{cmd}$ 当作「可信真值」，而真实机器人面对强噪声、多人重叠语音、混响、重放与对抗扰动时，ASR 恰恰是最脆弱的入口——一个被误识别或被篡改的指令可以绕过后面所有精妙的安全机制。本轮把**抗干扰**做进「声学前端的干扰估计 + 语义后端的扰动鲁棒认证」两层，把**语音识别**从孤立模块升级为「带置信度、多假设、共形预测集、随机平滑证书」的一等观测流，接入 QUASAR-ROL 的质量向量 $q_t$ 与降级链路，形成「干扰可测 → 假设可分 → 认证可证 → 冲突可退」的指令安全防线。

**直觉解释（先给画面，再给定义）**：
- **抗干扰**：不是简单「把音量调大」，而是让机器人有一双「会分辨的耳朵」：它一边把麦克风阵列「定向听」向说话人（波束成形），一边实时估算「信噪比有多少分贝、信号里有没有刺耳的宽带噪声/重复回放/异常的相干扰动」；一旦判定「这声音不可信」，它不会假装听清，而是复述确认、要求澄清，或退回已确认的旧指令/停止。
- **语音识别（作为带不确定性的观测）**：机器人不把 ASR 的 Top-1 文本当圣旨，而是同时保留若干候选句（N-best），把候选句规整成「动作-对象-位置-数值」的语义槽，检查槽位之间是否自洽、候选之间是否一致；再拿这些句子与「眼睛看到的场景」对质（让我开门，可眼前根本没有门？），只有通过多重校验的意图才被送进规划器。
- **随机平滑证书**：把 ASR 的意图分类器想成一颗「稳定性的石子」：如果给音频加一点点有界扰动（幅度不超过 $\rho$），意图判定仍不变，我们就说它在半径 $\rho$ 内「抗干扰可证」；半径越大，系统越敢于在嘈杂/对抗环境下相信识别结果。

**本轮动机**：
- QUASAR-ROL / SLAM-ROBUST 的安全链全部依赖指令 $u^{cmd}$ 正确；但在强噪声（工厂、餐厅、多人同时说话）、混响、重放攻击、对抗音频扰动下，ASR 的 Top-1 词错率与「指令级误识别率」都会飙升，且误识别后果是「方向性/语义性」的（停 vs 走、开 vs 关），比感知噪声更危险。
- 现有 ASR 置信度（softmax 分数）在分布外噪声/对抗样本下严重过自信，不能直接当作安全信号；必须引入**干扰估计**、**多假设共识**、**共形覆盖**与**可证明鲁棒性**四类外部/内禀证据。
- 语音通道天然可以「冗余编码」：关键指令可通过复述、确认、槽位校验获得低成本纠错能力；这正对应通信中的抗干扰编码思想。
- 机器人拥有视觉/LiDAR 上下文，天然可对「语义上不可能/与场景冲突」的指令做跨模态认证，这是纯 ASR 系统做不到的第二道闸门。

**本轮核心判断**：
1. **干扰可测（声学前端的抗干扰）**：每帧音频经 STFT 后估计 $\gamma_{SINR,t}$ 与干扰指示 $J_t$（频谱平坦度、相位相干性、重放/回声特征、噪声骤升检测）；$\gamma_{SINR}$ 直接进入指令质量向量 $q^{cmd}_t$。
2. **多假设不盲信（语音识别的不确定性化）**：ASR 输出 N-best $\mathcal H_t=\{(\hat h_i, p_i)\}$；语义规范化 $\Phi(\hat h_i)$；构造意图共形预测集 $\mathcal C_t$ 保证真意图以 $\ge 1-\delta$ 覆盖；候选分歧度 $\Delta_H$ 触发澄清/复述。
3. **抗干扰可证（随机平滑认证）**：训练带高斯噪声增强的意图分类器，给出每个命令的认证半径 $r_{cert}$；若 $r_{cert} > \rho_{threat}$，标记「$\ell_2$-对抗鲁棒可证」，否则强制降级到确认流程。
4. **跨模态对质（语义层抗篡改）**：$\gamma_{auth}$ 衡量指令与当前视觉语义图/最近已确认指令的一致性；若指令要求「开某物」但场景无匹配实体，或与安全规章冲突，标记冲突并进入澄清/拒绝。
5. **语义冗余校验（指令级纠错码）**：对关键槽位（动作极性、方向、对象类别）附加奇偶/一致性约束，单槽翻转可被检出；对危险指令（停/急停/后退）启用更高冗余与更强认证门槛。
6. **链路打通（与 QUASAR-ROL / SLAM-ROBUST 闭环）**：$(\gamma_{SINR},\gamma_{ASR},\gamma_{auth})$ 并入 $q_t$ 与降级触发 $\Gamma$；新增 $G_{ASR}$ 降级模式（要求复述确认 / 执行最后已认证指令 / 安全停止），并与 $G_{SLAM}$、$G_2/G_4$ 组成统一的分层安全降级格。

**形式化框架（全新编号 136–155）**：
136. **音频观测**：$a_t \in \mathbb R^{M\times L}$ 为 $M$ 麦克风、$L$ 采样点帧；STFT 得 $A_t(f,\tau)$。
137. **SINR 估计**：$\gamma_{SINR,t} = \frac{\hat P_{speech}}{\hat P_{noise}} \in[0,\infty)$（由波束输出与噪声子空间估计），归一化 $\tilde\gamma_{SINR,t}= \frac{\gamma_{SINR,t}}{1+\gamma_{SINR,t}}$。
138. **干扰指示**：$J_t = \mathbf 1[\text{SFlat}_t>\tau_{sf} \lor \text{PhaseIncoh}_t>\tau_{ph}\lor \Delta P_t> \tau_{\Delta p}]$，涵盖宽带噪声、重放/相位异常与突发干扰。
139. **N-best 假设**：$\mathcal H_t=\{(\hat h_{t,i}, p_{t,i})\}_{i=1}^{B}$，含 ASR 文本与置信。
140. **语义规范化**：$\Phi(h)=(\text{act},\text{obj},\text{loc},\text{val},\text{polarity})$，为槽位向量。
141. **候选共识度**：$c^{cons}_t = \max_{v} \sum_i p_{t,i}\mathbf 1[\Phi(\hat h_{t,i})_{intent}=v]$，即众意图后验质量。
142. **意图共形集**：以非一致性分数 $s^{ASR}_i = 1 - p_{t,i} + \kappa\hat\epsilon_{quant}$ 构造 $\mathcal C_t=\{v: s(v)\le \hat q^{ASR}_{1-\delta}\}$，满足 $\Pr[intent^* \in \mathcal C_t]\ge 1-\delta$。
143. **随机平滑意图分类器**：$g(x)=\arg\max_c \Pr_{n\sim\mathcal N(0,\sigma^2 I)}[f(x+n)=c]$，认证半径 $r_{cert}$ 满足对 $\| \delta\|_2\le r_{cert}$ 有 $g(x+\delta)=g(x)$。
144. **跨模态认证**：$\gamma_{auth,t}=\sigma(\mathrm{Sim}(\Phi(\hat h_t),\;\mathcal M^{sem}_t)\cdot \mathbf 1[\text{entity exists}] + \text{history agreement})$，衡量指令与场景/历史的一致性。
145. **指令质量向量**：$q^{cmd}_t=( \tilde\gamma_{SINR,t},\, c^{cons}_t,\, 1-\Delta_H,\, \gamma_{auth,t},\, 1-\hat\epsilon_{quant})$；$q_t$ 扩展合并该项。
146. **语义校验码**：$\mathrm{parity}(\Phi(h))$ 为关键槽位的冗余一致性位；$S_t=\mathbf 1[\mathrm{parity}\text{ 通过}]$，单槽翻转时以高概率 $1-\epsilon_{code}$ 报警。
147. **对抗扰动威胁模型**：$\|\delta\|_2\le \rho_{threat}$ 的音频扰动；若 $r_{cert}>\rho_{threat}$ 则意图认证通过。
148. **事件触发扩展**：$\Gamma_{asr}=\mathbf 1[J_t=1]+\mathbf 1[c^{cons}_t<\tau_{cons}]+\mathbf 1[\gamma_{auth,t}<\tau_{auth}]+\mathbf 1[r_{cert}<\rho_{threat}]$。
149. **澄清/复述请求**：$Q_t^{clar}= \text{Clarify}(\mathcal C_t,\mathcal H_t)$，向用户复述或要求确认，记录确认后方可执行。
150. **降级模式 $G_{ASR}$**：仅执行「最近已认证且未过期」的指令或安全停止；禁止从未认证的语音发新动作。
151. **抗干扰训练损失**：$\mathcal L_{asr}=\mathcal L_{CE}+\lambda_{adv}\mathcal L_{PGD}+\lambda_{smooth}\mathcal L_{noise}$，含对抗样本与高斯噪声增强。
152. **联合抗干扰损失**：$\mathcal L_{SPEECH}=\mathcal L_{SLAM-ROBUST}+\lambda_{asr}\mathcal L_{asr}+\lambda_{auth}\mathcal L_{auth}+\lambda_{cal}\mathcal L_{conformal}$。
153. **指令时延模型**：$T_{cmd}\approx T_{beamift}+T_{ASR}+T_{auth}$；波束成形 2–5ms，ASR 50–200ms（流式），跨模态认证 5–10ms。
154. **评测协议扩展**：噪声/混响/对抗/重放/多人重叠五类信道；危险指令误接受率（FAR_danger）为核心安全指标；认证半径分布为鲁棒性指标；澄清率/任务时延为可用性指标。
155. **风险界**：在多重闸门同时失效（干扰估计漏报 $\land$ 假设全错 $\land$ 跨模态认证误通过）时，系统退化为仅依赖 $G_{ASR}$ 的保守停止；概率被各闸门误判率之积上界控制，但对抗者若同时攻击声学与视觉则可能击穿单闸门，需异步多通道冗余。

**下轮遗留**：
- 多说话人重叠（cocktail party）下的目标说话人提取与「指令归属」判定：谁在命令机器人？
- 随机平滑认证在流式 ASR 上的实时计算代价与 $\sigma$ 选择（鲁棒半径 vs 识别精度的权衡）。
- 跨模态认证的误拒率：场景遮挡/语义图漂移会让「正确指令」被误判为冲突，如何校准 $\tau_{auth}$？
- 危险指令集合与安全规章的形式化接入（是否可枚举「绝对禁止动作」白/黑名单做硬约束）？
- 语音确认的交互设计：复述次数、确认超时、以及多人环境下确认归属。
- 与 KWS 安全旁路的融合：低延迟关键词通道与高可靠 ASR 通道的仲裁规则。

**本轮最大风险**：多重安全闸门（干扰检测、多假设共识、随机平滑认证、跨模态认证）的**误拒/误检率叠加**可能导致「系统过度保守、频繁要求澄清甚至安全停止」，在真实噪声环境下严重损害任务完成率与可用性；更隐蔽的是对抗者可能「精心制造听起来清晰但语义篡改」的指令，使 $\gamma_{SINR}$ 高、$c^{cons}$ 高，从而绕过声学侧闸门，真正兜底的只剩跨模态认证与硬性危险指令黑名单——因此必须把「危险动作黑白名单 + 跨模态实体存在性检查」作为不可协商的最后一道硬约束。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SPEECH-SHIELD-ROL: Interference-Resilient, Multi-hypothesis, Cross-modally Authenticated Speech-to-Action for Robust Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）与 SLAM-ROBUST（实例分割、同步SLAM、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}$、动态障碍图 $\mathcal B^{dyn}_t$、降级 $G_{SLAM}$）的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $a_t\in\mathbb R^{M\times L}$ | $M$ 麦克风、$L$ 采样点的音频帧 |
| $\gamma_{SINR,t},\tilde\gamma_{SINR,t}$ | 估计信干噪比及其归一化 |
| $J_t$ | 干扰/重放/突发噪声指示位 |
| $\mathcal H_t=\{(\hat h_{t,i}, p_{t,i})\}_{i=1}^B$ | ASR 的 N-best 假设与置信度 |
| $\Phi(h)$ | 语音文本到语义槽向量的规范化映射 |
| $c^{cons}_t$ | 候选意图共识度（众意图后验质量） |
| $\Delta_H$ | 候选假设分歧度（$=1-c^{cons}_t$ 的熵/方差度量） |
| $\mathcal C_t$ | 意图共形预测集（覆盖 $1-\delta$） |
| $r_{cert}$ | 随机平滑意图分类器的 $\ell_2$ 认证半径 |
| $\rho_{threat}$ | 威胁模型允许的最大音频扰动半径 |
| $\gamma_{auth,t}$ | 跨模态命令认证一致度 |
| $q^{cmd}_t$ | 指令侧质量向量 |
| $S_t$ | 语义槽奇偶/一致性校验通过位 |
| $G_{ASR}$ | 语音通道降级模式 |
| $Q_t^{clar}$ | 澄清/复述请求 |
| $\Gamma_{asr}$ | 语音侧事件触发计数 |
| $\mathcal L_{asr},\mathcal L_{auth},\mathcal L_{conformal}$ | 抗干扰、跨模态认证、共形校准损失 |

### 0.2 算法步骤

**算法 1：SPEECH-SHIELD-ROL 离线训练**
```
输入：已训练 QUASAR-ROL + SLAM-ROBUST 模型、ASR 骨干 f_ASR、意图分类器 f_int、
      语义槽编码器 Φ、多通道噪声/混响/对抗语音数据集 D_audio、校准集 D_cal
输出：f_ASR*, f_int^smooth, Φ*, 阈值(τ_sf, τ_ph, τ_cons, τ_auth, ρ_threat),
      共形阈值 q̂^{ASR}_{1-δ}, 危险动作黑名单 B_danger
1. 抗干扰前端标定：
   - 在 D_audio 上统计频谱平坦度/相位一致性/能量突变分布，标定 τ_sf, τ_ph, τ_Δp；
   - 训练轻量 SINR 估计器与重放检测头，输出 γ_SINR,t, J_t。
2. 抗干扰 ASR 微调：
   - 损失 L_asr = L_CE + λ_adv L_PGD + λ_smooth L_noise；
   - L_PGD：对音频施加 ℓ2≤ρ 的 PGD 扰动推动意图分类不变；
   - L_noise：高斯/混响/重叠语音增强，覆盖五类信道。
3. 随机平滑意图认证：
   - 以噪声方差 σ 训练平滑版意图分类器 f_int^smooth；
   - 用 Monte-Carlo 估计认证半径 r_cert(x)；标定 ρ_threat 与 r_cert 分布。
4. 语义规范化与校验码：
   - 学习 Φ: 文本→(act,obj,loc,val,polarity) 槽位；
   - 定义关键槽位 parity；统计单槽翻转报警率，得到 ε_code。
5. 意图共形校准：
   - 在 D_cal 上计算 s_i^{ASR}=1-p_i+κ ε̂_quant；
   - 取 q̂^{ASR}_{1-δ} 保证 Pr[intent* ∈ C_t] ≥ 1-δ。
6. 跨模态认证阈值：
   - 在含场景语义图的配对数据上校准 γ_auth 与 τ_auth；
   - 构建危险动作黑名单 B_danger（急停/后退/越界等）作为硬约束。
7. 联合训练：
   - L_SPEECH = L_SLAM-ROBUST + λ_asr L_asr + λ_auth L_auth + λ_cal L_conformal。
```

**算法 2：SPEECH-SHIELD-ROL 在线执行（推理）**
```
输入：(a_t, o_t, PC_t, state, goal_t, u_prev_cmd_confirmed)
1. 抗干扰前端：
   - 波束成形 → 增强语音；估计 γ_SINR,t, J_t；
   - 若 J_t=1 且 γ̃_SINR,t < τ_sinr → 标记 audio_untrusted。
2. 语音识别与多假设：
   - H_t = f_ASR^*(a_t, N-best=B)；Φ(h_i) 语义规范化；
   - c_cons = 众意图后验质量；S_t = parity(Φ(h_best))；
   - C_t = 意图共形集；若 C_t 含多个互斥意图或 c_cons < τ_cons → 请求澄清。
3. 随机平滑认证：
   - r_cert = certified_radius(a_t)；
   - if r_cert < ρ_threat → 认证失败，进入确认/降级。
4. 跨模态认证：
   - γ_auth = Sim(Φ(h_best), M_sem_t) · 1[entity exists] + history_agreement；
   - if γ_auth < τ_auth → 语义冲突，请求澄清或拒绝。
5. 危险指令硬约束：
   - 若意图 ∈ B_danger 且 (J_t=1 ∨ r_cert<ρ_threat ∨ γ_auth<τ_auth) → 硬拒绝，执行上一条已认证安全指令或停止。
6. 指令质量向量与统一触发：
   - q_cmd = (γ̃_SINR, c_cons, 1-Δ_H, γ_auth, 1-ε̂_quant)；
   - Γ_asr = 1[J_t=1]+1[c_cons<τ_cons]+1[γ_auth<τ_auth]+1[r_cert<ρ_threat]；
   - Γ_asr>0 → 触发澄清 Q_clar 或切换 π^+ / G_ASR；否则合并入 QUASAR-ROL 的 Γ。
7. G_ASR 降级执行：
   - 仅允许执行 u_prev_cmd_confirmed（未过期）或安全停止；
   - 与 G_SLAM/G2/G4 组成安全降级格：优先级 G_ASR > G_SLAM > G4 > G2 > 正常。
8. 正常链路：
   - 将 q_cmd 注入 QUASAR-ROL 的 q_t；继续 SLAM-ROBUST 的三层碰撞势与双速率规划；
   - 若收到用户确认（确认文本再次通过一致性校验）→ 解除 G_ASR。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 波束成形 + SINR 估计 | $O(M B_f L)$ | $O(M L)$ | 4 麦阵列 ~2–5ms |
| 流式 ASR N-best | $O(T_{asr})$ | $O(B\cdot \text{len})$ | 流式 50–200ms，可提前量并行 |
| 语义规范化 Φ | $O(\text{len})$ | $O(1)$ | 规则/轻量模型，~1ms |
| 共形集与共识度 | $O(B)$ | $O(B)$ | 仅查表与聚合 |
| 随机平滑认证（在线） | $O(N_{mc}\cdot T_{asr})$ | $O(N_{mc})$ | 可离线预认证/缓存高危指令，在线抽检 |
| 跨模态认证 | $O(|\mathcal M^{sem}|)$ | $O(1)$ | 实体检索 ~5–10ms |
| 全链路 | $O(T_{asr}+T_{auth}+T_{SLAM-ROBUST})$ | 同前 | 声学侧可与感知侧并行 |

### 0.4 正确性论证

**引理 15（SINR 单调界）**：设指令级误识别率为 $\mathrm{CER}(\gamma_{SINR})$，则存在常数 $C>0$ 使 $\mathrm{CER}(\gamma_{SINR}) \le C/\sqrt{\gamma_{SINR}}$（典型 AWGN 信道下语音识别错误率随 SINR 单调下降）。

**证明**：在加性高斯噪声下，特征可分离度随 $\sqrt{\gamma_{SINR}}$ 增长，Bayes 错误率指数/多项式下降；对一般模型作为经验单调假设，用于设定 $\tau_{sinr}$ 的保守阈值。

**引理 16（意图共形覆盖）**：若 $\mathcal C_t$ 由非一致性分数 $s^{ASR}_i$ 的 $(1-\delta)$ 分位数构造，且校准与测试可交换，则 $\Pr[intent^*\in \mathcal C_t]\ge 1-\delta$。

**证明**：标准 split conformal 覆盖定理；$\kappa\hat\epsilon_{quant}$ 为与量化误差耦合的单调追加项，不破坏可交换性假设（在固定 $\hat\epsilon_{quant}$ 条件下成立）。

**引理 17（随机平滑认证）**：对 $g(x)=\arg\max_c \Pr_{n\sim\mathcal N(0,\sigma^2 I)}[f(x+n)=c]$，若 $p_A=\Pr[f(x+n)=A]\ge \overline{p_A}$，则对 $\|\delta\|_2<r_{cert}=\frac{\sigma}{2}(\Phi^{-1}(\overline{p_A})-\Phi^{-1}(\overline{p_B}))$ ($B$ 为次优类) 有 $g(x+\delta)=g(x)$。

**证明**：Cohen et al. 随机平滑 $\ell_2$ 认证定理的直接应用；只需意图分类器满足平滑化定义。

**引理 18（语义校验检出率）**：若关键槽位采用 parity 约束，单槽翻转至少改变一个校验位，故以概率 $1-\epsilon_{code}$ 被检出。

**证明**：单比特/单槽翻转不可能保持所有校验位不变，除非信道同时伪造多个相关槽位；$\epsilon_{code}$ 来自编码器冲突概率。

**定理 5（SPEECH-SHIELD-ROL 指令安全闸门）**：若意图被判为可执行，则要么 $r_{cert}\ge\rho_{threat}$ 且 $c^{cons}\ge\tau_{cons}$ 且 $\gamma_{auth}\ge\tau_{auth}$ 且 $S_t=1$ 且意图 $\notin B_{danger}$ 未受威胁，要么已显式用户确认；因此「未认证危险指令被执行」的概率满足
$$
\Pr[\text{unsafe cmd by ASR}] \le \Pr[\text{干扰漏报}]+\Pr[\text{共形集不覆盖}]+\Pr[\text{平滑认证失效}]+\Pr[\text{跨模态误通过}],
$$
且由 $\mathcal C_t$ 与 $r_{cert}$ 的独立构造可进一步收紧为各失败事件概率之和（union bound）。

**证明**：执行路径需依次通过 2–5 步全部闸门；任一闸门正确工作即可拦截错误指令，故错误执行事件必包含至少一个闸门失效，应用 union bound 即得。用户确认路径不计入 ASR 自动执行风险。

### 0.5 算法设计细节

**抗干扰前端**：
- 采用 MVDR/几何固定波束成形 + 后置谱减；噪声子空间估计给出 $P_{noise}$，语音活动段给出 $P_{speech}$；
- 干扰特征：频谱平坦度（宽带噪声）、谐波噪声比（语音自然度）、相位相干性/互相关（重放与多径）、能量一阶差分（突发干扰）；
- 轻量重放检测头（CQT/LCNN 或 1D-CNN）作为附加 $J_t$ 证据，避免把「清晰重放」误判为可信。

**多假设与共形**：
- ASR 输出 $B=5$ 的 N-best；对每条候选用 $\Phi$ 抽槽位；用意图编号聚合得 $c^{cons}$；
- 互斥意图同时出现在 $\mathcal C_t$ 时强制澄清；共形阈值随量化误差与慢系统精度动态联动（继承 QUASAR-ROL 的 $\hat\epsilon_{quant}$）。

**随机平滑工程化**：
- 对高危指令（停/后退/转向/开门等），离线对每条候选做 $N_{mc}=100$ 采样估计 $r_{cert}$ 并缓存；在线只对低置信或高干扰样本抽检，避免拖慢流式响应；
- $\sigma$ 通过「认证半径—识别精度」帕累托曲线选取，报告 $\sigma\in\{0.1,0.25,0.5\}$ 的权衡。

**跨模态认证**：
- 从 $\mathcal M^{sem}_t$ 检索指令提及实体（obj/loc）；实体不存在或类别冲突则降低 $\gamma_{auth}$；
- 与最近已确认指令的语用一致性（如「再往前一点」需有前序移动指令上下文）；
- 对否定/极性词（开/关、停/走）加最高权重，防止极性翻转类危险误识别。

**统一降级格**：
- 优先级 $G_{ASR} > G_{SLAM} > G_4 > G_2 > $ 正常；
- $G_{ASR}$ 生效时：仅允许执行最近已认证且未过期指令或安全停止，速度上限 $v_{safe}$；
- 解除条件：连续 $K_{confirm}$ 帧通过全部闸门且用户显式确认（或高置信复述一致）。

### 0.6 联合损失

$$
\mathcal L_{SPEECH-SHIELD} = \mathcal L_{SLAM-ROBUST} + \lambda_{asr}\mathcal L_{asr} + \lambda_{auth}\mathcal L_{auth} + \lambda_{cal}\mathcal L_{conformal}
$$
- $\mathcal L_{SLAM-ROBUST}$：前两轮全部损失
- $\mathcal L_{asr} = \mathcal L_{CE} + \lambda_{adv}\mathcal L_{PGD} + \lambda_{smooth}\mathbb E_{n}\mathcal L_{CE}(f(x+n),y)$
- $\mathcal L_{auth} = \mathrm{BCE}(\gamma_{auth}, y_{auth})$（命令-场景一致性标签）
- $\mathcal L_{conformal}$：共形校准的分位数正则/覆盖率惩罚

### 0.7 系统架构

```
┌──────────────────────────────────────────────────────────────────────┐
│ 多麦克风音频 a_t ─→ [波束成形+谱减] ─→ [干扰估计 γ_SINR,J_t]          │
│                                    │                                 │
│                                    ↓                                 │
│                          [ASR N-best H_t] ─→ [Φ 语义槽] ─→ parity S_t │
│                                    │              │                  │
│                                    │              ↓                  │
│                                    │       [意图共形集 C_t] ─→ 共识 c_cons
│                                    │              │                  │
│                                    ↓              ↓                  │
│                         [随机平滑认证 r_cert]   [跨模态认证 γ_auth] ← M_sem
│                                    │              │                  │
│                                    └──────┬───────┘                  │
│                                           ↓                          │
│                              [危险黑名单 B_danger + 闸门仲裁]          │
│                                           │                          │
│              ┌────────────────────────────┼──────────────────────┐   │
│              ↓ 通过                        ↓ 未通过/冲突             │   │
│   [q_cmd 注入 QUASAR-ROL q_t]      [澄清 Q_clar / 复述确认]          │   │
│              │                            │                       │   │
│              ↓                            ↓                       │   │
│   [SLAM-ROBUST 三层碰撞势+双速率规划]   [G_ASR: 执行已认证旧指令/停止] │   │
│              │                                                  │   │
│              ↓                                                  │   │
│         [扩散去噪+共形验证] ─→ A_t ─→ 执行器                      │   │
└──────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def speech_shield_offline_training(prev_models, asr_backbone, intent_head,
                                   audio_dataset, calib_sets,
                                   sigma=0.25, rho_threat=0.1):
    slmodel = prev_models  # QUASAR-ROL + SLAM-ROBUST

    # 1. 干扰前端标定
    tau_sf, tau_ph, tau_dp, tau_sinr = calibrate_interference_features(audio_dataset)
    sinr_estimator = train_sinr_and_replay_detector(audio_dataset)

    # 2. 抗干扰 ASR 微调
    for batch in audio_dataset:
        x, y = batch.audio, batch.intent
        x_adv = pgd_audio(x, intent_head, eps=rho_threat, steps=10)
        x_aug = augment_noise_reverb_overlap(x)
        loss = ce(intent_head(asr_backbone(x)), y)
        loss += lam_adv * ce(intent_head(asr_backbone(x_adv)), y)
        loss += lam_smooth * ce(intent_head(asr_backbone(x_aug)), y)
        loss.backward(); opt_asr.step()

    # 3. 随机平滑认证
    smooth_intent = SmoothClassifier(intent_head, sigma)
    tau_q_asr = {}
    for delta in [0.01, 0.05]:
        scores = []
        for (x, y, y_hat) in calib_sets['audio']:
            p = asr_confidence(asr_backbone(x))
            scores.append(1 - p[y_hat] + kappa * quant_error_est(x))
        tau_q_asr[delta] = conformal_quantile(scores, delta)

    # 4. 语义规范化与校验码
    slot_encoder = train_slot_encoder(audio_dataset.transcripts)
    parity_rates = measure_single_slot_flip_detection(slot_encoder)

    # 5. 跨模态认证阈值
    gamma_auth_calib = calibrate_auth_threshold(calib_sets['audio_scene'], slot_encoder)
    danger_blacklist = build_danger_blacklist()  # 硬约束

    # 6. 联合微调
    for batch in joint_dataset:
        loss = slmodel.loss(batch) + lam_asr * asr_loss(batch) \
               + lam_auth * auth_loss(batch) + lam_cal * conformal_loss(batch)
        loss.backward(); opt_joint.step()

    return dict(asr=asr_backbone, intent=smooth_intent, slot_encoder=slot_encoder,
                sinr=sinr_estimator, tau=(tau_sf, tau_ph, tau_dp, tau_sinr,
                tau_cons, tau_auth, rho_threat), tau_q_asr=tau_q_asr,
                danger=danger_blacklist, parity=parity_rates)
```

### 0.9 在线执行伪代码

```python
def speech_shield_online_step(audio, obs, pc, state, goal, prev_confirmed):
    # 1. 抗干扰前端
    enhanced = beamform(audio)
    gamma_sinr, J = estimate_sinr_and_interference(audio, enhanced)

    # 2. ASR N-best + 语义规范化
    hyps = asr_nbest(enhanced, B=5)
    slots = [canonicalize_slot(h) for h, _ in hyps]
    c_cons = intent_consensus_confidence(hyps, slots)
    S = parity_check(slots[0])
    C = conformal_intent_set(hyps, state.tau_q_asr, state.eps_quant)

    # 3. 随机平滑认证
    r_cert = certified_radius(enhanced, sigma=state.sigma)
    cert_ok = r_cert >= state.rho_threat

    # 4. 跨模态认证
    gamma_auth = cross_modal_auth(slots[0], state.M_sem, prev_confirmed)
    auth_ok = gamma_auth >= state.tau_auth

    # 5. 危险指令硬约束
    intent = slots[0].intent
    if intent in state.danger_blacklist and not (cert_ok and auth_ok and not J):
        return safety_fallback(prev_confirmed)  # 硬拒绝

    # 6. 统一闸门与触发
    Gamma_asr = int(J) + int(c_cons < state.tau_cons) \
                + int(not auth_ok) + int(not cert_ok) + int(not S)
    state.q_cmd = (normalize_sinr(gamma_sinr), c_cons, 1 - (1 - c_cons),
                   gamma_auth, 1 - state.eps_quant)
    if Gamma_asr > 0 or len(C) > 1 and mutually_exclusive(C):
        state.request_clarification(C, hyps)
        if state.consecutive_untrusted >= K_ASR:
            state.degrade("G_ASR")
        return clarification_or_safe_hold()

    # 7. G_ASR 降级执行
    if state.g == "G_ASR":
        return execute_confirmed_or_stop(prev_confirmed)

    # 8. 正常链路（注入 q_cmd，继续 SLAM-ROBUST / QUASAR-ROL）
    state.q_t = merge_quality(state.q_t, state.q_cmd)
    return slamma_quasar_full_step(obs, pc, slots[0].intent, goal, state)
```

### 0.10 实验设计

**信道/攻击矩阵**：
| 场景 | 说明 | 注入方式 |
|---|---|---|
| Clean | 安静室内 | — |
| Noise | 工厂/餐厅底噪 60–85 dB | MUSAN + 实测 |
| Reverb | 混响 $T_{60}=0.6$–$1.2$s | RIR 卷积 |
| Multi-talker | 2–5 人重叠语音 | 真实/合成混合 |
| Adversarial | $\ell_2\le\rho$ PGD 音频扰动 | 白盒/黑盒迁移 |
| Replay | 录音重放/欺骗 | 重放攻击集 |

**对比变体**：
| 变体 | 抗干扰前端 | 多假设/共形 | 平滑认证 | 跨模态认证 | 预期 |
|---|---|---|---|---|---|
| A0 | 否 | 否 | 否 | 否 | 单 ASR + QUASAR-ROL/SLAM-ROBUST 基线 |
| A1 | 是 | 否 | 否 | 否 | 前端抗噪提升 WER |
| A2 | 是 | 是 | 否 | 否 | 不确定性与澄清降低危险误执行 |
| A3 | 是 | 是 | 是 | 否 | 认证半径抗对抗扰动 |
| A4 (SPEECH-SHIELD-ROL) | 全 | 全 | 全 | 全 | 综合最优，FAR_danger 最低 |

**评估指标**：
1. WER / 指令级 CER（按信道分层）
2. **危险指令误接受率 $\mathrm{FAR}_{danger}$**（核心安全指标，越低越好）
3. 意图共形覆盖率（目标 $\ge 1-\delta$）
4. 认证半径分布与认证准确率（certified accuracy under $\rho$）
5. 澄清率、平均任务时延、任务成功率（可用性—安全性权衡曲线）
6. 与 SLAM-ROBUST 联动：端到端碰撞率、$G_{ASR}$ 触发率与恢复时间

**实验协议**：
- 仿真：Isaac Gym + 带声学仿真（`pyroomacoustics`）的动态场景；
- 真机：Spot 加装 4 麦环形阵列，在办公/食堂噪声环境采集；
- 统计：10 种子 × 50 episodes，95% CI，Wilcoxon 检验；对对抗攻击报告 robust accuracy vs $\rho$ 曲线。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 过度保守 | 多重闸门误拒叠加，澄清/停止频繁 | 校准 $\tau$、缓存预认证高危指令、分级确认（简单指令免确认） | 强噪声下任务完成率下降 |
| 对抗绕过声学闸门 | 「清晰但语义篡改」的合成/重放指令 | 跨模态认证 + 危险动作硬黑名单 + 说话人验证 | 视觉同时被欺骗时击穿 |
| 平滑认证开销 | 在线 MC 采样拖慢流式响应 | 离线预认证高危指令 + 在线抽检 + $\sigma$ 帕累托选择 | 低算力边缘设备 |
| 跨模态误冲突 | 语义图漂移/遮挡导致正确指令被拒 | 不确定性加权 $\gamma_{auth}$、允许降级确认 | 长时地图退化 |
| 多说话人归属 | 无法判断谁在命令机器人 | 说话人分离+ID 绑定+显式唤醒确认 | 多人同时指令场景 |

**当前方案最大风险**：多重安全闸门（干扰检测、多假设共识、随机平滑认证、跨模态认证）的**误拒/误检率叠加**可能导致「系统过度保守、频繁要求澄清甚至安全停止」，在真实噪声环境下严重损害任务完成率与可用性；更隐蔽的是对抗者可能「精心制造听起来清晰但语义篡改」的指令，使 $\gamma_{SINR}$ 高、$c^{cons}$ 高，从而绕过声学侧闸门，真正兜底的只剩跨模态认证与硬性危险指令黑名单——因此必须把「危险动作黑白名单 + 跨模态实体存在性检查」作为不可协商的最后一道硬约束。
<!-- ARTIFACT:END -->
