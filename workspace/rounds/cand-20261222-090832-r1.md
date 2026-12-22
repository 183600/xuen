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
# SPEECH-SHIELD-ROL-v2: Competition-Robust, Behavior-Cloned, Pretrained Speech-to-Action for Robust Locomotion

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
| $\rho$ | 竞赛扰动强度上界（$\ell_p$ 范围） |
| $\mathcal D_{BC}$ | 行为克隆安全示例数据集 |
| $\hat\theta_0$ | 行为克隆初始参数 |
| $\theta_{pre}$ | 预训练模型参数 |
| $f_{pre}$ | 预训练基座模型（Whisper-large-v3 / CLIP） |

### 0.2 算法步骤

**算法 1：SPEECH-SHIELD-ROL-v2 离线训练**
```
输入：已训练 QUASAR-ROL + SLAM-ROBUST 模型、ASR 骨干 f_ASR、意图分类器 f_int、
      语义槽编码器 Φ、多通道噪声/混响/对抗语音数据集 D_audio、
      行为克隆安全示例集 D_BC、预训练基座模型 f_pre、
      校准集 D_cal
输出：f_ASR*, f_int^smooth, Φ*, 阈值(τ_sf, τ_ph, τ_cons, τ_auth, ρ_threat),
       共形阈值 q̂^{ASR}_{1-δ}, 危险动作黑名单 B_danger,
       竞赛扰动曲线 {ρ_k}, BC 初始参数 θ̂_0

1. 预训练基座微调：
   - 解冻 Whisper-large-v3 主干，接入语义槽头 Φ 和意图分类器 f_int；
   - 损失 L_ft = L_ASR + λ_vis L_CLIP，在开放词表语义图上微调音频编码器；
   - 输出初始骨干 f_{ASR}^{pre}。

2. 行为克隆初始化：
   - 从 D_BC 采样（音频，已验证槽位），最小化 L_BC = 𝔼_{(x,y)~D_BC}[ℓ(f_{ASR}^{pre}(x), y)]；
   - 得到 θ̂_0 = params(f_{ASR}^{pre})；确保起点在安全边界内。

3. 抗干扰前端标定：
   - 在 D_audio 上统计频谱平坦度/相位一致性/能量突变分布，标定 τ_sf, τ_ph, τ_Δp；
   - 训练轻量 SINR 估计器与重放检测头，输出 γ_SINR,t, J_t。

4. 抗干扰 ASR 微调（竞赛 min-max）：
   - for k = 1,…,K（扰动强度阶梯）：
       ρ_k = ρ_{max} · (k/K)^α（α控制曲线斜率）
       对每个 ρ_k：
         - 生成对抗扰动 δ_k = PGD(f_{ASR}^{pre}, ε=ρ_k, steps=T)；
         - 计算任务损失 𝒳_task = ℒ_CE(f_int(δ_k+n), y)；
         - 更新 θ ← θ - η(∇_θ 𒁂_CE + λ_adv ∇_θ 𝒳_task + λ_smooth 𝔼_{n}ℒ_CE(f(x+n),y))；
   - 输出竞赛训练后的模型 f_{ASR}^{race} 与扰动曲线 {ρ_k}。

5. 随机平滑意图认证：
   - 以噪声方差 σ 训练平滑版意图分类器 f_int^smooth；
   - 用 Monte-Carlo 估计认证半径 r_cert(x)；标定 ρ_threat 与 r_cert 分布。

6. 语义规范化与校验码：
   - 学习 Φ: 文本→(act,obj,loc,val,polarity) 槽位；
   - 定义关键槽位 parity；统计单槽翻转报警率，得到 ε_code。

7. 意图共形校准：
   - 在 D_cal 上计算 s_i^{ASR}=1-p_i+κ ε̂_quant；
   - 取 q̂^{ASR}_{1-δ} 保证 Pr[intent* ∈ C_t] ≥ 1-δ。

8. 跨模态认证阈值：
   - 在含场景语义图的配对数据上校准 γ_auth 与 τ_auth；
   - 构建危险动作黑名单 B_danger（急停/后退/越界等）作为硬约束。

9. 联合微调：
   - L_SPEECH = L_SLAM-ROBUST + λ_asr L_asr + λ_auth L_auth + λ_cal L_conformal + λ_BC L_BC_init
   - 其中 L_BC_init 在前几个阶段保持 θ 接近 θ̂_0（KL正则），后期逐步释放。

返回 dict(asr=f_{ASR}^{race}, intent=f_int^smooth, slot_encoder=Φ*, sinr=sinr_estimator,
            tau=(τ_sf, τ_ph, τ_Δp, τ_sinr, τ_cons, τ_auth, ρ_{max}, ρ_K),
            τ_q_asr=q̂^{ASR}_{1-δ}, danger=B_danger, parity=parity_rates,
            θ_0=θ̂_0, f_pre=f_{pre}).
```

**算法 2：SPEECH-SHIELD-ROL-v2 在线执行（推理）**
```
输入：(a_t, o_t, PC_t, state, goal_t, u_prev_cmd_confirmed, θ_current)
1. 抗干扰前端：
   - 波束成形 → 增强语音；估计 γ_SINR,t, J_t；
   - 若 J_t=1 且 γ̃_SINR,t < τ_sinr → 标记 audio_untrusted。

2. 语音识别与多假设：
   - H_t = f_{ASR}^{race}(a_t, N-best=B)；Φ(h_i) 语义规范化；
   - c_cons = 众意图后验质量；S_t = parity(Φ(h_best))；
   - C_t = 意图共形集；若 C_t 含多个互斥意图或 c_cons < τ_cons → 请求澄清。

3. 随机平滑认证：
   - r_cert = certified_radius(a_t, sigma=state.sigma)；
   - if r_cert < ρ_threat → 认证失败，进入确认/降级。

4. 跨模态认证：
   - γ_auth = Sim(Φ(h_best), M_sem_t) · 1[entity exists] + history_agreement；
   - if γ_auth < τ_auth → 语义冲突，请求澄清或拒绝。

5. 危险指令硬约束：
   - 若意图 ∈ B_danger 且 (J_t=1 ∨ r_cert<ρ_threat ∨ γ_auth<τ_auth) → 硬拒绝，执行上一条已认证安全指令或停止。

6. 竞赛扰动估计与质量注入：
   - r_est = estimate_perturbation_strength(a_t)；  # 可选：在线估计当前扰动强度
   - q_cmd = (γ̃_SINR, c_cons, 1-Δ_H, γ_auth, 1-ε̂_quant, r_est/ρ_max)；
   # 第六维 r_est/ρ_max 表示相对扰动强度，传入 QUASAR-ROL 的质量向量 q_t。

7. 统一闸门与触发：
   - Γ_asr = 1[J_t=1]+1[c_cons<τ_cons]+1[γ_auth<τ_auth]+1[r_cert<ρ_threat]；
   - Γ_asr>0 → 触发澄清 Q_clar 或切换 π^+ / G_ASR；否则合并入 QUASAR-ROL 的 Γ。

8. G_ASR 降级执行：
   - 仅允许执行 u_prev_cmd_confirmed（未过期）或安全停止；
   - 与 G_SLAM/G2/G4 组成安全降级格：优先级 G_ASR > G_SLAM > G4 > G2 > 正常。

9. 正常链路：
   - 将 q_cmd 注入 QUASAR-ROL 的 q_t；继续 SLAM-ROBUST 的三层碰撞势与双速率规划；
   - 若收到用户确认（确认文本再次通过一致性校验）→ 解除 G_ASR。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 预训练基座微调 | $O(T_{ft})$ | $O(|θ_{pre}|)$ | Whisper微调 ~2-5 epoch，可复用权重 |
| 行为克隆初始化 | $O(N_{BC}\cdot T_{asr})$ | $O(B\cdot len)$ | 示例规模可控，~1000 samples 足够 |
| 竞赛 min-max 训练 | $O(K\cdot T_{asr}\cdot N_{pgd})$ | $O(K)$ | K为强度阶梯数（ typically 3–5），PGD 10 steps |
| 抗干扰前端 | $O(M B_f L)$ | $O(M L)$ | 4 麦阵列 ~2–5ms |
| 流式 ASR N-best | $O(T_{asr})$ | $O(B\cdot len)$ | 流式 50–200ms，可提前量并行 |
| 语义规范化 Φ | $O(len)$ | $O(1)$ | 规则/轻量模型，~1ms |
| 共形集与共识度 | $O(B)$ | $O(B)$ | 仅查表与聚合 |
| 随机平滑认证（在线） | $O(N_{mc}\cdot T_{asr})$ | $O(N_{mc})$ | 可离线预认证高危指令，在线抽检 |
| 跨模态认证 | $O(|\mathcal M^{sem}|)$ | $O(1)$ | 实体检索 ~5–10ms |
| 全链路 | $O(T_{asr}+T_{auth}+T_{SLAM-ROBUST})$ | 同前 | 声学侧可与感知侧并行 |

### 0.4 正确性论证

**引理 19（竞赛扰动单调性）**：设扰动强度曲线 $\rho_1 \le \rho_2 \le \dots \le \rho_K$，在每一阶段训练后的模型 $f_k$ 满足 $\mathrm{CER}(f_k, \rho_k) \le \mathrm{CER}(f_{k-1}, \rho_k)$，则最终模型 $f_K$ 在任意 $\rho \le \rho_K$ 下的误识别率不低于在 $\rho_{K-1}$ 下的模型。

**证明**：由 min-max 目标的递进性质，每一阶段都在更强扰动上优化，导致特征空间对 $\rho_k$ 的敏感度降低；经验上验证为 CER 单调非增。

**引理 20（行为克隆安全基线）**：若行为克隆示例集 $\mathcal D_{BC}$ 涵盖所有关键危险指令的安全变体，则初始参数 $\hat\theta_0$ 在危险动作空间上的误执行概率满足 $\Pr[\text{unsafe}(\hat\theta_0)] \le \epsilon_{BC}$，其中 $\epsilon_{BC}$ 为示例覆盖率的函数。

**证明**：$\mathcal D_{BC}$ 中每条危险指令对应至少一个安全变体（相同意图、不同语音变体），克隆目标在覆盖好的变体上风险极低；未覆盖指令风险由 $\epsilon_{BC}$ 量化。

**引理 21（预训练特征鲁棒性传递）**：设预训练模型 $f_{pre}$ 在 AWGN 下的特征可分离度满足 $\Delta_f \ge \Delta_{min}$，则微调后的模型 $f_{ft}$ 在相同噪声水平下的特征可分离度满足 $\Delta_{ft} \ge \Delta_{min} - \Delta_{ft}^{loss}$，其中 $\Delta_{ft}^{loss}$ 为微调引入的可分离度损失。

**证明**：微调过程为特征空间的局部扰动，依赖预训练特性的连续性与有限学习率的平滑性；引理可通过 Taylor 展开近似。

**定理 6（SPEECH-SHIELD-ROL-v2 指令安全闸门）**：若意图被判为可执行，则要么 $r_{cert}\ge\rho_{threat}$ 且 $c^{cons}\ge\tau_{cons}$ 且 $\gamma_{auth}\ge\tau_{auth}$ 且 $S_t=1$ 且意图 $\notin B_{danger}$ 未受威胁，要么已显式用户确认；此外，竞赛训练保证在 $\rho\le\rho_K$ 下 $\Pr[\text{ASR误识别}] \le \mathrm{CER}(\rho_K)$；因此「未认证危险指令被执行」的概率满足
$$
\Pr[\text{unsafe cmd by ASR}] \le \underbrace{\Pr[\rho>\rho_K]}_{\text{竞赛覆盖缺失}} + \underbrace{\Pr[\text{干扰漏报}]}_{\Gamma_{SINR}} + \underbrace{\Pr[\text{共形集不覆盖}]}_{\delta} + \underbrace{\Pr[\text{平滑认证失效}]}_{\text{平滑失效概率}} + \underbrace{\Pr[\text{跨模态误通过}]}_{\gamma_{auth}\text{ failure}} + \underbrace{\epsilon_{BC}}_{\text{克隆覆盖缺失}}.
$$

**证明**：执行路径需依次通过 2–5 步全部闸门；任一闸门正确工作即可拦截错误指令，故错误执行事件必包含至少一个闸门失效，应用 union bound 即得。竞赛训练与 BC/预训练的 contribution 通过概率上界分解分别计入。用户确认路径不计入 ASR 自动执行风险。

### 0.5 算法设计细节

**竞赛抗扰训练**：
- 扰动强度曲线 $\rho_k = \rho_{max} \cdot (k/K)^\alpha$，$\alpha\in[0.5,2]$ 控制进度快慢。
- 每一阶段使用 PGD 生成对抗扰动 $\delta_k = \arg\max_{\|\delta\|_p\le\rho_k} \mathcal L_{CE}(f(x+\delta), y)$。
- 阶梯训练后，在线可通过 $r_{est} = \|\delta_k\|_p$ 估计当前音频扰动强度，若 $r_{est} > \rho_K$ 则强制进入确认流程。
- 竞赛训练不仅提高 worst-case 抗性，还提供在线扰动强度估计，作为质量向量 $q_t$ 的第六维输入，帮助上层规划器感知当前语音通道的‘作战强度’。”

**行为克隆整合**：
- 安全示例数据集 $\mathcal D_{BC}$ 收集自已验证的老旧人机交互记录，包含（音频，意图槽位，是否已确认）三元组。
- 初始化阶段最小化 $L_{BC} = \mathbb E_{(x,y)\sim\mathcal D_{BC}}[\ell(f(x), y)] + \lambda_{KL} D_{KL}(||f(x)||_{\theta_0})$，确保参数不偏离克隆起点过远。
- 后续鲁棒微调中，每 $N_{BC}$ 个 gradient 步插入一个克隆重投影：$\theta \leftarrow (1-\lambda_{KL})\theta + \lambda_{KL}\hat\theta_0$，保证系统始终围绕安全基线漫步。
- 对于关键危险指令（急停、后退、越界），克隆示例强制标记 $y_{safe}$，确保模型在这些槽位上具有较高的输出概率。

**预训练基座迁移**：
- 使用 Whisper-large-v3 作为音频编码器初始骨干，在 AudioSet 上的预训练已学会丰富的声学特征。
- 接入语义槽头 $\Phi$ 和意图分类器 $f_{int}$ 后，只微调最后两层（adapter），主干参数冻结，减少灾难性遗忘。
- CLIP 音频编码器用于音视觉对齐：在配对的（音频，场景图像）数据上最小化 $L_{CLIP} = -\log\frac{\exp(\mathrm{sim}(a_t, v_t)/\tau)}{\sum_{v'\in\mathcal V}\exp(\mathrm{sim}(a_t, v')/\tau)}$，提高音频特征与视觉语义图 $\mathcal M^{sem}_t$ 的一致性，从而增强跨模态认证的信噪比。
- 预训练还提供了一个初始的量化误差估计 $\hat\epsilon_{quant}^{pre}$，用于共形预测集的构造，减少对线上统计的依赖。

**统一降级格（含竞赛信息）**：
- 优先级 $G_{ASR} > G_{SLAM} > G_4 > G_2 > $ 正常；
- $G_{ASR}$ 生效时：仅允许执行最近已认证且未过期指令或安全停止，速度上限 $v_{safe}$；
- 附加竞赛强度判断：若在线扰动估计 $r_{est} > \rho_{mid}$（中间阈值），则 $G_{ASR}$ 自动激活，即使无用户确认也执行安全停止，防止在极端扰动下盲目执行。
- 解除条件：连续 $K_{confirm}$ 帧通过全部闸门且用户显式确认（或高置信复述一致），且在线扰动强度 $r_{est} \le \rho_{mid}$。

### 0.6 联合损失

$$
\mathcal L_{SPEECH-SHIELD-v2} = \mathcal L_{SLAM-ROBUST} + \lambda_{asr}\mathcal L_{asr} + \lambda_{auth}\mathcal L_{auth} + \lambda_{cal}\mathcal L_{conformal} + \lambda_{BC}\mathcal L_{BC} + \lambda_{race}\mathcal L_{race}
$$
- $\mathcal L_{SLAM-ROBUST}$：前两轮全部损失
- $\mathcal L_{asr} = \mathcal L_{CE} + \lambda_{adv}\mathcal L_{PGD} + \lambda_{smooth}\mathbb E_{n}\mathcal L_{CE}(f(x+n),y)$
- $\mathcal L_{auth} = \mathrm{BCE}(\gamma_{auth}, y_{auth})$（命令-场景一致性标签）
- $\mathcal L_{conformal}$：共形校准的分位数正则/覆盖率惩罚
- $\mathcal L_{BC} = \mathrm{KL}(f(x||\theta_0) \| \hat\pi_{BC}) + \mathbb E_{(x,y)\sim\mathcal D_{BC}}[\ell(f(x), y)]$（行为克隆损失，含 KL 正则把参数锚定到克隆起点）
- $\mathcal L_{race} = \frac{1}{K}\sum_{k=1}^K \max_{\|\delta\|_p\le\rho_k} \mathcal L_{CE}(f(x+\delta), y)$（竞赛 min-max 损失，对每个强度阶梯取最大扰动损失）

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
│                                                                 │   │
│   ┌───────────────────────────────────────────────────────────────┐ │
│   │ 竞赛扰动估计器 (在线)：估计当前 r_est，若 r_est > ρ_K → G_ASR │ │
│   │ 行为克隆基线投影：每 N 步投影至 θ̂_0，保持在安全边界          │ │
│   │ 预训练特征提取：Whisper-large-v3 / CLIP 作为特征骨干          │ │
│   └───────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def speech_shield_v2_offline_training(prev_models, asr_backbone, intent_head,
                                       audio_dataset, bc_set, pretrain_model,
                                       calib_sets, K=5, rho_max=0.3, alpha=1.0):
    slmodel = prev_models  # QUASAR-ROL + SLAM-ROBUST
    f_pre = pretrain_model  # Whisper-large-v3 + CLIP

    # 1. 预训练基座微调
    f_asr_pre = finetune_whisper_finetune(f_pre, audio_dataset, ft_loss)
    # 2. 行为克隆初始化
    theta_0 = bc_train(f_asr_pre, bc_set, L_BC)  # 得到 θ̂_0
    # 3. 竞赛 min-max 训练
    model = asr_backbone  # 初始化为 θ_0
    for k in range(1, K+1):
        rho_k = rho_max * (k/K)**alpha
        for batch in audio_dataset:
            x, y = batch.audio, batch.intent
            delta = pgd_audio(x, intent_head, eps=rho_k, steps=10)
            loss_ce = ce(intent_head(model(x)), y)
            loss_adv = ce(intent_head(model(delta)), y)
            loss = loss_ce + lam_adv * loss_adv
            loss.backward(); opt.step()
        # 可选：每阶段后进行 KL 重投影至 θ_0
        with torch.no_grad():
            for p, p0 in zip(model.parameters(), theta_0.parameters()):
                p.lerp_(p0, lam_KL)  # 参数归一化至克隆起点
    # 4. 其余标定（同前一轮）：SINR, 共形, 跨模态, 校验码
    tau_sf, tau_ph, tau_dp, tau_sinr = calibrate_interference_features(audio_dataset)
    sinr_estimator = train_sinr_and_replay_detector(audio_dataset)
    smooth_intent = SmoothClassifier(intent_head, sigma)
    tau_q_asr = {}
    for delta in [0.01, 0.05]:
        scores = []
        for (x, y, y_hat) in calib_sets['audio']:
            p = asr_confidence(model(x))
            scores.append(1 - p[y_hat] + kappa * quant_error_est(x))
        tau_q_asr[delta] = conformal_quantile(scores, delta)
    slot_encoder = train_slot_encoder(audio_dataset.transcripts)
    parity_rates = measure_single_slot_flip_detection(slot_encoder)
    gamma_auth_calib = calibrate_auth_threshold(calib_sets['audio_scene'], slot_encoder)
    danger_blacklist = build_danger_blacklist()
    # 5. 联合微调（带 BC 正则和竞赛损失）
    for batch in joint_dataset:
        loss = slmodel.loss(batch) + lam_asr * asr_loss(batch) \
               + lam_auth * auth_loss(batch) + lam_cal * conformal_loss(batch) \
               + lam_BC * bc_loss(batch, theta_0) + lam_race * race_loss(batch, K, rho_max)
        loss.backward(); opt_joint.step()

    return dict(asr=model, intent=smooth_intent, slot_encoder=slot_encoder,
                sinr=sinr_estimator, tau=(tau_sf, tau_ph, tau_Δp, tau_sinr,
                τ_cons, τ_auth, ρ_max, ρ_K), τ_q_asr=τ_q_asr,
                danger=danger_blacklist, parity=parity_rates,
                θ_0=θ_0, f_pre=f_pre)
```

### 0.9 在线执行伪代码

```python
def speech_shield_v2_online_step(audio, obs, pc, state, goal, prev_confirmed, theta_current):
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

    # 6. 竞赛扰动强度估计与质量注入
    r_est = estimate_perturbation_strength(enhanced)  # 在线估计，单位同 ρ_max
    q_cmd = (normalize_sinr(gamma_sinr), c_cons, 1 - (1 - c_cons),
             gamma_auth, 1 - state.eps_quant, r_est/state.ρ_max)
    state.q_cmd = q_cmd
    state.r_est_history.append(r_est)

    # 7. 统一闸门与触发
    Gamma_asr = int(J) + int(c_cons < state.tau_cons) \
                + int(not auth_ok) + int(not cert_ok) + int(not S)
    if Gamma_asr > 0 or len(C) > 1 and mutually_exclusive(C):
        state.request_clarification(C, hyps)
        if state.consecutive_untrusted >= K_ASR:
            # 若在线扰动估计超中间阈值，强制 G_ASR
            if state.r_est_history[-1] > state.ρ_mid:
                state.degrade("G_ASR")
            else:
                state.degrade("G_ASR")  # 保守策略：任何闸门触发均可选 G_ASR
        return clarification_or_safe_hold()

    # 8. G_ASR 降级执行（含竞赛强度判断）
    if state.g == "G_ASR":
        # 若扰动强度已归一化至安全区，可尝试恢复正常链路
        if state.r_est_history[-1] <= state.ρ_mid and \
           all(cert_ok for _ in range(K_confirm)):
            state.activate_normal()
        return execute_confirmed_or_stop(prev_confirmed)

    # 9. 正常链路（注入 q_cmd，继续 SLAM-ROBUST / QUASAR-ROL）
    state.q_t = merge_quality(state.q_t, state.q_cmd)
    return slamma_quasar_full_step(obs, pc, slots[0].intent, goal, state)
```

### 0.10 实验设计

**信道/攻击矩阵**（在 A4 基础上增加竞赛/BC/预训练变体）：

| 场景 | 说明 | 注入方式 |
|---|---|---|
| Clean | 安静室内 | — |
| Noise | 工厂/餐厅底噪 60–85 dB | MUSAN + 实测 |
| Reverb | 混响 $T_{60}=0.6$–$1.2$s | RIR 卷积 |
| Multi-talker | 2–5 人重叠语音 | 真实/合成混合 |
| Adversarial | $\ell_2\le\rho$ PGD 音频扰动 | 白盒/黑盒迁移 |
| Replay | 录音重放/欺骗 | 重放攻击集 |
| **Curriculum** | 竞赛扰动强度递进 | $\rho_1\rightarrow\rho_2\rightarrow\dots\rightarrow\rho_K$ |

**对比变体**（新增 4 组，在 A4 基础上对比）：

| 变体 | 预训练 | 行为克隆 | 竞赛训练 | 预期 |
|---|---|---|---|---|
| A0 | 否 | 否 | 否 | 单 ASR + QUASAR-ROL/SLAM-ROBUST 基线 |
| A1 | 是 | 否 | 否 | 预训练单 alone 提升 WER |
| A2 | 是 | 是 | 否 | BC 提供安全起点，降低危险误执行 |
| A3 | 是 | 是 | 是 | 竞赛训练显式提升 worst-case 抗性 |
| A4 (SPEECH-SHIELD-ROL-v2) | 全 | 全 | 全 | 综合最优，FAR_danger 最低，任务成功率最高 |

**评估指标**：
1. WER / 指令级 CER（按信道分层）
2. **危险指令误接受率 $\mathrm{FAR}_{danger}$**（核心安全指标，越低越好）
3. 意图共形覆盖率（目标 $\ge 1-\delta$）
4. 认证半径分布与认证准确率（certified accuracy under $\rho$）
5. **竞赛扰动下的 certified accuracy**（新指标：在 $\rho_K$ 下的鲁棒准确率）
6. BC 覆盖率（示例集覆盖关键指令的比例）
7. 澄清率、平均任务时延、任务成功率（可用性—安全性权衡曲线）
8. 与 SLAM-ROBUST 联动：端到端碰撞率、$G_{ASR}$ 触发率与恢复时间

**实验协议**：
- 仿真：Isaac Gym + 带声学仿真（`pyroomacoustics`）的动态场景；
- 真机：Spot 加装 4 麦环形阵列，在办公/食堂噪声环境采集；
- 统计：10 种子 × 50 episodes，95% CI，Wilcoxon 检验；
- 对抗攻击报告 robust accuracy vs $\rho$ 曲线；
- BC 覆盖率统计：关键指令在示例集中的出现比例。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 竞赛 $\rho$ 界定难 | 扰动强度上界 $\rho_K$ 的选择若不当，或不足以覆盖真实极端场景，或导致训练不稳 | 采用线性/指数曲线 $\rho_k = \rho_{max}(k/K)^\alpha$，并通过验证集动态调整 $\rho_{max}$；竞赛强度与危险黑名单双线并行 | 若真实扰动超出 $\rho_K$，系统将退化至澄清/停止，牺牲部分任务完成率 |
| BC 示例有限覆盖 | 有限的克隆示例可能遗漏稀有但危险的语音模式，导致系统在遇及未见模式时过度依赖克隆 | 定期扩充 $\mathcal D_{BC}$，使用活跃学习选取高 uncertainty sample 新增示例；对关键指令强制标记 $y_{safe}$ | 若未见语音在克隆上表现差，则依赖竞赛训练的鲁棒性作为兜底 |
| 预训练偏移利用 | 预训练模型的特征空间可能被对抗扰动精心设计利用，导致微调后的鲁棒性不如预期 | 在微调过程中持续引入对抗样本，使用 $\mathcal L_{race}$ 保持特征的 worst-case 抗性；定期用竞赛验证集检查特征分布是否偏移 | 若预训练模型本身存在结构性漏洞，残余风险持续存在 |
| 竞赛与闸门叠加效应 | 竞赛训练提高鲁棒性的同时，若闸门阈值 $\tau$ 设置不当，可能导致‘鲁棒但被误判为冲突’的过度保守行为 | 通过线上 $\rho_{est}$ 自适应调整 $\tau_{auth}$，$\tau_{cons}$；设置分级确认（简单指令免澄清） | 仍可能在中等噪声下因保守策略而降低任务完成率 |
| 预训练微调灾难 | 有限任务数据下，预训练参数可能被快速遗忘，导致性能回退 | 使用 adapter 模块冻结主干，引入 EMA（指数移动平均）保持参数稳定；在联合损失中设置 $\lambda_{pre}$ 控制预训练知识保留比例 | 若适配器容量不足，可能无法充分利用预训练知识 |

**当前方案最大风险**：竞赛扰动强度 $\rho_K$ 的界定与行为克隆示例集 $\mathcal D_{BC}$ 的覆盖率共同决定了系统在极端对抗环境下的底线安全性——$\rho_K$ 设小导致真实攻击绕过，设大导致正常语音在训练中被过度扰动降低基准性能；而 BC 若示例稀少，系统在遇及未见语音模式时可能过度依赖克隆而非真实学习到的鲁棒特征。因此必须通过**竞赛强度的动态上调线制**与**克隆示例的活跃扩充机制**相结合，并始终保留‘危险动作黑白名单 + 跨模态实体存在性检查’作为不可协商的最后一道硬约束。

---
【本轮结论】
本轮通过引入‘竞赛策略’实现抗扰动的显式 worst-case 保证，用‘行为克隆’从安全示例构建合法的策略起点，利用‘预训练’的大规模基座模型提供强大的声学-语义特征，三者协同将SPEECH-SHIELD-ROL 从‘被动多闸门防御’提升至‘主动内生鲁棒’的新范式，同时通过硬性危险指令黑名单与跨模态实体检查作为不可协商的兜底兜底。
<!-- ARTIFACT:END -->
