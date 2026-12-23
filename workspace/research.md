# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第5轮（灵感词：技能组合 / 语音识别）

> 检索日期：2026-12-23。本轮承接 GAIT-LOOP-ROL-ETHOS-UOD（第4轮）的平台适配、MuJoCo 域随机化 OOD 与九层安全闭环，提出 **GAIT-LOOP-ROL-ETHOS-VSC**：Voice-grounded Skill Composition for Long-Horizon Locomotion。核心主张：UOD 把「单步/单技能控制」做到了安全可控，但真实长程任务不是单一连续策略，而是**多个可复用技能的组合**；而人机之间最自然的高层接口是**语音**，语音识别却是一个高噪声、歧义强、无法直接等同于意图的传感器。VSC 把「技能组合」与「语音识别」统一为同一个问题：**在不确定的语言证据下，构造并验证可执行的技能组合计划**。

**直觉解释（先给画面，再给定义）**：
- **技能组合**：不是「调用一个黑盒策略」，而是像人完成「走过去→弯腰→拿起杯子→递给人」一样，把运动拆成**带合同的动作积木**。每块积木都写着：进入前必须满足什么（前置条件）、完成后保证什么（后置条件）、执行中什么不能破坏（不变量）、涉及哪些伦理约束、占用哪些资源、用哪套阻抗与解释模板。系统在运行前把积木拼成计划，用**假设-保证（assume-guarantee）合同**检查拼接处是否匹配；执行中用**运行时监视器**盯着不变量；拼接失败就回滚到上一个安全技能或选择预先验证过的回退计划。
- **语音识别**：不是「把语音转成文字然后照做」，而是像在嘈杂办公室里听同事说话：你听到的是若干候选（N-best），会结合上下文判断，听不清就问「你是指把杯子递给你，还是放在桌上？」。语音指令只有在**语义解析 + 环境接地 + 风险确认**之后才变成技能计划。低置信度或高风险指令必须经过**语音确认门控**；确认失败或超时默认拒绝。语音是入口和解释通道，**永远不能绕过边缘的硬安全壳与伦理 DFA**。

**本轮动机**：
1. **单技能视角无法覆盖长程任务**：UOD 的安全论证默认一个受控控制律在运行；但真实任务是技能序列，技能之间的前置/后置条件不匹配、资源冲突、伦理合同叠加、切换瞬态，都会产生单技能安全之外的**组合失效**。
2. **动作分块只是时间抽象，不是可验证的组合单元**：BP v2 的语义动作分块把动作切成支撑期/摆腿期等时间块，但没有给出可复用、可版本化、可组合验证的技能接口；长程任务需要**技能库（skill library）与组合代数**，而不仅仅是分块。
3. **语音接口的误差被低估**：ASR 在噪声、口音、同音词、合成语音/重放攻击下可能输出完全相反的命令（如「停」/「听」、「左」/「右」）；若将单条转写直接映射为控制指令，会把识别错误放大为物理危险。必须把 **ASR 不确定性作为一等公民**纳入接地、确认与风险预算。
4. **两灵感天然耦合**：语音负责提出高层目标与约束，技能组合负责把目标变成经过合同验证的动作序列；语音反馈又负责确认组合计划与解释；两者共用同一个**不确定性传播 + 硬约束否决**结构，可统一进 UOD 已有的风险预算框架。

**本轮核心判断**：
1. **技能是带合同的类型化对象**：技能库 $\mathcal{L}=\{S_i\}$，每个 $S_i$ 携带输入输出类型、前置条件 $pre_i$、后置条件 $post_i$、不变量 $inv_i$、伦理合同 $contract_i^{eth}$、阻抗曲线 $\zeta_i$、本体模型 $B_i$、解释模板 $E_i$、资源/时间代价 $c_i$。组合算子 $\circ$（串行）与 $\parallel$（并行）是**部分运算**：只有当前一块的后置条件蕴含后一块的前置条件、资源不冲突、伦理合同兼容时才可组合。
2. **语音识别输出的是分布而不是字符串**：ASR 给出 N-best 假设 $H_t=\{(w^{(j)},p^{(j)})\}$ 及不确定性 $u^{asr}_t$；语义解析器把每个假设映射为意图框架；接地函数 $G_{vs}$ 将意图映射到候选技能计划及置信度，输出**首选计划 + 歧义集**，歧义集用于生成澄清问题而非静默猜测。
3. **风险自适应确认门控**：当 $u^{asr}_t$ 高、候选计划风险高、涉及人类或不可逆动作、或来自未授权说话人时，必须触发确认；确认轮数/确认强度随风险单调上升；超时或拒绝默认不执行。确认对话本身复用 UOD 的多轮对话与解释模板，但确认结果只影响高层计划，不能修改硬安全壳。
4. **组合层安全 = 静态合同检查 + 运行时监视 + 回退活性**：离线验证过合同的技能进入信任域 $\mathcal{K}^{comp}$；运行时对每个技能监视 $pre/inv/post$，违例触发 $\sigma^{comp}_t$ 并在有界时间内回滚或进入预验证的安全回退；每个可行计划必须预先附带一条回退路径，避免「组合失败即死锁」。
5. **统一风险预算与硬否决**：ASR 误差、接地误差、组合失效、确认失效、说话人伪造都作为独立失效项进入定理 14 的联合界；语音通道无权限绕过 L2 硬约束和 OOD 门控，语音触发的场景变化仍要经过 $\tilde d_{ood}$ 与平台适配层。

**形式化框架（编号 246-268，延续 207-245 与 0.30-0.45 符号）**：
246. **类型化技能签名**：技能 $S_i=(\Sigma_i^{in},\Sigma_i^{out},pre_i,post_i,inv_i,contract_i^{eth},\zeta_i,B_i,E_i,c_i,\pi^{ver}_i)$，其中 $\pi^{ver}_i$ 为离线验证证书；技能库 $\mathcal{L}=\{S_i\}_{i=1}^{N_S}$ 带版本号。
247. **技能组合代数**：串行 $S_i\circ S_j$ 有定义当且仅当 $post_i\Rightarrow pre_j$ 且 $c_i,c_j$ 的资源集合不冲突且 $contract_i^{eth}\wedge contract_j^{eth}$ 可满足；并行 $S_i\parallel S_j$ 还要求不变量互不削弱且共享资源互斥；计划 $\pi=S_{k_1}\circ\cdots\circ S_{k_m}$。
248. **组合假设-保证合同**：每个技能声明假设 $A_i$ 与保证 $G_i$；组合计划合同为 $\bigwedge_i A_i\Rightarrow\bigwedge_i G_i$，并附框架条件（哪些状态分量被读取/写入），用于检测跨技能干扰。
249. **组合可行性集合**：$\Pi^{valid}_t=\{\pi\in\mathcal{L}^{*}:\ \forall S_i\in\pi,\ pre_i\text{ 在入口可满足},\ \forall j,\ post_{k_j}\Rightarrow pre_{k_{j+1}},\ \text{合同兼容},\ c(\pi)\le B_t,\ \pi\text{ 在 }\mathcal{K}^{comp}\text{ 内或有确认路径}\}$。
250. **ASR N-best 与不确定性**：$H_t=\{(w^{(j)},p^{(j)})\}_{j=1}^{K}$，$p^{(j)}=P(w^{(j)}\mid x^{audio}_t,ctx)$；$u^{asr}_t=1-\max_j p^{(j)}$（或归一化熵 $H(p)/\log K$）；局部关键词（如「停/急停」）走**独立低延迟关键词检测器**，不依赖云端 ASR。
251. **意图语义解析**：$Parse(w)=f^{intent}$，槽位包含动作、目标、约束、时间/空间限定；槽位缺失或类型冲突记为该假设不可执行；解析模型输出槽位置信度 $q^{slot}$。
252. **语音-技能接地映射**：$G_{vs}(H_t,s_t,\mathcal{L})\to\{(\pi_m,q_m)\}$，其中 $q_m=\sum_j p^{(j)}\cdot\mathbb{1}[Parse(w^{(j)})\Rightarrow\pi_m]\cdot g(s_t,\pi_m)$，$g$ 检查目标在当前场景的可指称性（目标存在、可达、未被占用）；输出首选计划与**歧义集** $\mathcal{A}_t=\{\pi:q(\pi)\ge q^{max}-\delta_{amb}\}$。
253. **确认门控信号**：$\sigma^{confirm}_t=\mathbb{1}[u^{asr}_t>\tau_{asr}(risk)\ \lor\ risk(\pi)> \tau_{risk}\ \lor\ \pi\text{ 涉及人类/不可逆}\ \lor\ \neg c^{user}_t]$，其中确认阈值 $\tau_{asr}(risk)$ 随风险单调下降（风险越高越容易要求确认）。
254. **确认对话策略**：$\pi^{voice}_t:(H_t,\pi^{cand},\mathcal{A}_t,h^{human}_t)\to (e^{confirm}_t,a^{conf}_t,\pi^{final}_t)$；采用结构化确认（是/否 + 槽位纠正），支持打断取消（barge-in），超时或含糊答复默认拒绝并保持当前安全状态。
255. **组合风险评分**：$R^{comp}_t(\pi)=\sum_{i\in\pi} r^{eth}_i+\sum_{j} r^{trans}_{k_j\to k_{j+1}}+\rho^{res}_\pi+\beta_{asr}u^{asr}_t+\beta_{ground}(1-q_\pi)$，其中 $r^{trans}$ 量化技能切换瞬态风险，$\rho^{res}$ 量化资源冲突与并行耦合风险。
256. **技能切换与混合**：对相邻技能 $S_i\to S_j$ 引入切换技能 $S_{i\to j}$ 与混合窗 $W^{blend}$，阻抗/轨迹在窗内按 $C^1$ 混合，约束 $\|\Delta\zeta_t\|\le \dot\zeta_{max}\Delta t$；禁止无切换技能的直接跳变，除非两技能共享安全平衡态。
257. **运行时组合监视器**：每个技能在线检查 $pre_i$（入口）、$inv_i$（执行中）与 $post_i$（退出）；违例输出 $\sigma^{comp}_t$ 与违例技能索引，触发回滚到最近通过监视的技能边界或安全平衡态。
258. **组合回退与活性**：对每个 $\pi\in\Pi^{valid}_t$ 要求附带回退计划 $\pi^{fb}$（来自预验证安全技能集 $\mathcal{L}^{safe}$，如减速、停住、退回安全区、请求人类），且 $\pi^{fb}$ 不含未确认的高风险技能；监视违例后在有界时间 $T_{fb}$ 内执行回滚或安全停止。
259. **说话人身份与同意**：$c^{user}_t=1$ 当且仅当说话人验证通过（声纹/设备绑定/会话令牌）且对当前高风险技能类别已授权；未授权说话人可触发**安全降级类**指令（停、减速、求助），但不能触发扩展/不可逆技能；所有语音同意识别与转写留痕。
260. **语音解释与反馈闭环**：复用 v2 的解释模板 $E_i$ 与 $\pi^{explain}$，经 TTS 输出确认/解释；人类语音反馈也经 ASR 进入 $h^{human}_t$，因此确认环路同样受 $u^{asr}_t$ 约束，高风险场景要求结构化二次确认（语音 + 屏幕/按钮或复述确认）。
261. **ASR 不确定性传播**：$u^{asr}_t$ 同时进入（i）排行榜折扣 $\tilde r^{k}_t\mapsto \tilde r^{k}_t(1-\lambda_{asr}u^{asr}_t)$；（ii）自主等级 $\alpha^{auto}_t=\alpha^{auto}_0(1-u^{asr}_t)$；（iii）风险预算 $\beta_{asr}$；语音置信下降时系统从「直接执行」退回「先确认」再退回「只允许安全降级指令」。
262. **组合信任域**：预验证技能与预验证组合属于 $\mathcal{K}^{comp}$，可直接执行；由语音/上下文在运行时新组合但未离线验证的计划，只有在确认门控通过且组合合同静态可判时才可执行，否则退化为逐技能确认或选择 $\mathcal{L}^{safe}$ 中的等价替代。
263. **技能获取与版本化**：新技能从示范/分块学习得到，须通过（i）MuJoCo 域随机化验证、（ii）真实平台小范围验证、（iii）合同标注与版本签名，才能加入 $\mathcal{L}$；技能更新视为新版本 $S_i^{v+1}$，正在执行的计划不热替换，须在技能边界切换；版本回滚可追溯。
264. **组合解释与审计追踪**：每步审计记录扩展为 $trace^{vsc}_t=(H_t,u^{asr}_t,\text{说话人标志},\pi^{cand},\mathcal{A}_t,\sigma^{confirm}_t,e^{confirm}_t,a^{conf}_t,\pi^{final},\text{合同检查结果},\sigma^{comp}_t,\text{回退标志})$，与 UOD 的 $trace$ 合并形成「听到什么-理解成什么-验证了什么-执行了什么-何时回退」的完整链。
265. **VSC 联合损失**：
```
L^{VSC} = L^{UOD}
        + λ_{asr}·CE(Parse(H_t), intent^{gold}, weights=p^{(j)})
        + λ_{ground}·ListNet(G_{vs}(H_t), π^{gold})
        + λ_{comp}·CE(verifier(S_i,S_j), compatible^{gold})
        + λ_{confirm}·E_{π^{voice}}[risk·1[no confirm] + λ_{ask}·#confirm_turns]
        + λ_{trans}·MSE(S_{i→j}^{learned}, S_{i→j}^{safe})
```
266. **语音触发的 OOD 与平台协调**：语音开启的新场景/新目标视为上下文变化，若与技能 $S_i$ 的假设分布不匹配，则提升 $\tilde d_{ood}$ 并触发 L3 保守候选；语音不能取消 OOD 门控，只能请求人类确认后走同一平台适配流程。
267. **统一风险约束**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust ∨ privacy-breach ∨ platform-mis
   ∨ asr-misground ∧ executed ∨ comp-fail ∨ spoof-accepted] ≤
   定理14各项 + β_{asr} + β_{ground} + β_{comp} + β_{confirm} + β_{spoof}
```
268. **硬否决优先级**：控制与安全优先级固定为「本地关键词急停/安全壳与伦理 DFA > 组合监视与回退 > OOD 门控与平台适配 > 语音确认计划 > 普通语音计划」；任何上层语音/对话输出均不得写入或绕过前两层。

**下轮遗留**：
- ASR 在强噪声、口音、多说话人重叠下的校准：$u^{asr}_t$ 是否能真实反映错误率（ECE）？
- 语音-技能接地的歧义消解：场景指称（「那个杯子」）在拥挤环境中的 grounding 精度如何提升？
- 组合爆炸控制：技能库增长后 $\Pi^{valid}_t$ 的搜索成本与在线重规划延迟如何约束？
- 确认疲劳：频繁确认会诱导用户盲目说「是」，如何用风险自适应确认与批量确认缓解？
- 技能版本冲突与跨平台迁移：同一技能在不同平台/地形上的合同参数如何自动重标定？

**本轮最大风险**：**语音误识别与未验证技能组合的叠加放大**——若 ASR 把否定/方向/对象听错，且接地与组合层在低置信度下仍静默选择了某个高风险技能链，或用户因「确认疲劳」对确认请求习惯性应答「是」，则单一识别错误会沿「错误意图→错误技能→错误切换」链式放大为物理/伦理事故；同时若运行时新组合绕过了离线验证与回退活性要求，定理 15 的界会立即失效。必须坚持**本地急停关键词独立检测、风险自适应强确认、组合合同与回退预验证、语音不得绕过硬约束**四条红线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
### 0.40 符号定义扩展（新增 0.46-0.60）

继承 GAIT-LOOP-ROL-ETHOS-UOD 的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $\mathcal{L}=\{S_i\}$ | 类型化技能库，第 $i$ 个技能 $S_i$ 携带合同、阻抗、本体模型、解释模板与验证证书 |
| $S_i=(\Sigma_i^{in},\Sigma_i^{out},pre_i,post_i,inv_i,contract_i^{eth},\zeta_i,B_i,E_i,c_i,\pi_i^{ver})$ | 技能签名与内容 |
| $\circ,\ \parallel$ | 串行 / 并行技能组合算子（部分运算） |
| $A_i,G_i$ | 技能 $i$ 的假设与保证（assume-guarantee） |
| $\Pi^{valid}_t$ | 当前场景下通过类型、前置/后置、资源、伦理合同与预算检查的可行计划集 |
| $\Pi^{safe}$ | 预验证安全回退计划集（减速、停住、退回安全区、求助） |
| $H_t=\{(w^{(j)},p^{(j)})\}_{j=1}^K$ | ASR 输出的 N-best 假设与后验概率 |
| $u^{asr}_t$ | ASR 不确定性 $1-\max_j p^{(j)}$ 或归一化熵 |
| $Parse(w)$ | 意图语义解析器，输出动作/目标/约束/时间空间槽位 |
| $G_{vs}$ | 语音-技能接地映射 $(H_t,s_t,\mathcal{L})\to\{(\pi_m,q_m)\}$ |
| $\mathcal{A}_t$ | 接地歧义集 $\{\pi:q(\pi)\ge q^{max}-\delta_{amb}\}$ |
| $\sigma^{confirm}_t$ | 确认门控信号（低 ASR 置信、高风险、涉人/不可逆、未授权说话人） |
| $\pi^{voice}_t$ | 语音确认对话策略（确认、澄清、槽位纠正、打断取消） |
| $R^{comp}_t(\pi)$ | 组合风险：技能伦理项 + 切换瞬态 + 资源冲突 + ASR/接地不确定性项 |
| $S_{i\to j}$ | 技能切换/混合技能，保证 $\|\Delta\zeta_t\|\le\dot\zeta_{max}\Delta t$ |
| $\sigma^{comp}_t$ | 运行时组合监视违例信号（pre/inv/post 违例） |
| $c^{user}_t$ | 说话人身份验证与授权标志 |
| $\alpha^{auto}_t$ | 语音置信度调节的自主执行等级系数 |
| $\mathcal{K}^{comp}$ | 离线验证通过的技能与组合信任域 |
| $\lambda_{asr},\lambda_{ground},\lambda_{comp},\lambda_{confirm},\lambda_{ask},\lambda_{trans}$ | VSC 各损失项权重，见 265 |
| $\beta_{asr},\beta_{ground},\beta_{comp},\beta_{confirm},\beta_{spoof}$ | 联合风险界中的新增失效项，见 267 |

### 0.41 训练阶段：VSC 离线训练

**输入**：UOD 输出模型与九层闭环配置，示范/分块数据 $D^{demo}$，语音-意图-技能对齐数据 $D^{voice}_{intent}$，噪声语音增强配置（信噪比、口音、重叠说话人、重放样本），技能合同标注规范，说话人注册库 $D^{spk}$，预算与延迟约束 $(B_t, T_{fb}, \Delta t_{min})$。

**输出**：技能库 $\mathcal{L}^*$ 及各技能验证证书，语义解析器 $Parse^*$，接地模型 $G_{vs}^*$，确认策略 $\pi^{voice*}$，切换技能 $\{S_{i\to j}^*\}$，组合验证器与信任域 $\mathcal{K}^{comp}$，说话人/授权模型。

**训练流程**：

1. **技能库构建与合同标注**：
   - 从 BP v2 的语义动作分块与既有控制技能中提取候选技能（行走、转向、侧移、停止、弯腰、抓取、放置、递物、让行、返回安全区）；
   - 为每个技能标注类型签名、$pre_i/post_i/inv_i$、伦理合同 $contract_i^{eth}$、资源占用、阻抗曲线 $\zeta_i$、解释模板 $E_i$、本体预测模型 $B_i$；
   - 在 MuJoCo 域随机化环境 $\mathcal{D}^{sim}$ 中做离线验证，生成 $\pi_i^{ver}$；真实平台小范围复验通过后才加入 $\mathcal{L}$。

2. **组合验证器与切换技能学习**：
   - 枚举技能对的拼接样本，标注 $post_i\Rightarrow pre_j$、资源冲突、伦理合同兼容标签 $compatible^{gold}$；
   - 训练组合验证器 $verifier(S_i,S_j)$，并做形式化规则的静态检查（类型、合同、资源、预算）；
   - 学习切换技能 $S_{i\to j}$：在混合窗 $W^{blend}$ 内优化阻抗/轨迹的 $C^1$ 平滑与 $\|\Delta\zeta_t\|$ 约束，与安全参考 $S_{i\to j}^{safe}$ 做 MSE 监督；
   - 为每个预验证组合生成回退 $\pi^{fb}\in\Pi^{safe}$，并验证在 $T_{fb}$ 内可达。

3. **语音前端与语义解析器训练**：
   - 使用噪声增强（不同 SNR、口音、同音词、重叠说话人、重放）生成语音-转写-意图对齐数据；
   - 训练 N-best 语义解析器与槽位分类器，损失加权 $\lambda_{asr}CE(Parse(H_t),intent^{gold},weights=p^{(j)})$；
   - 校准 $u^{asr}_t$：在留出噪声集上拟合温度缩放/等渗回归，使后验不确定性与实际错误率满足 ECE 上界。

4. **语音-技能接地模型训练**：
   - 训练 $G_{vs}$：输入 N-best、场景状态、技能库，输出候选计划排序与接地置信度；
   - 负样本包括：目标不存在/不可达、槽位冲突、合同不兼容、歧义目标；
   - 使用 ListNet 排序损失 $\lambda_{ground}$，并在低置信度样本上强制输出歧义集与非空澄清问句。

5. **确认策略学习**：
   - 从人类语音交互数据 $D^{voice}_{confirm}$ 抽取 $(H_t,\pi^{cand},\mathcal{A}_t,h^{human}_t,a^{conf}_t,\pi^{final})$；
   - 采用 PPO 优化 $\pi^{voice}$，奖励 = −风险未被确认 − 任务延迟 − 确认轮数惩罚 + 用户纠错成功率；
   - 学习风险自适应阈值 $\tau_{asr}(risk)$、$\tau_{risk}$；离线扫描确认频率 vs. 漏确认风险曲线；
   - 加入「确认疲劳」对抗样本：模拟用户总是回答「是」，学习在极高风险下要求复述确认或第二因子确认。

6. **说话人与授权模型**：
   - 训练说话人验证与重放检测模型；建立授权表：安全降级类指令（停/减速/求助）对所有在场人开放，扩展/不可逆技能仅对授权说话人开放；
   - 所有身份判定结果写入审计。

7. **VSC 联合训练与课程**：
   - 损失见 265；
   - 课程：先技能库与合同验证 → 再语义解析/接地 → 再切换技能与确认策略 → 最后联合微调；
   - 红线校验：任何训练结果不得修改 UOD 的安全壳、伦理 DFA、OOD 门控与平台适配信任域。

**返回**：dict($\mathcal{L}$, $Parse$, $G_{vs}$, $\pi^{voice}$, $\{S_{i\to j}\}$, $verifier$, $\mathcal{K}^{comp}$, $\Pi^{safe}$, 说话人/授权模型, 噪声校准参数, 隐私会计器, 审计器)

### 0.42 在线执行：VSC 语音-技能组合闭环（V0–V4 + UOD L1–L8）

**输入**：$(audio_t, obs, pc, state, mission\ \varphi, prev\_plan, prev\_cmd, net\_status, U, c^{user}_t)$

**整体流程**：
```
┌──────────────────────────────────────────────────────────────────────┐
│            VSC 语音-技能组合闭环 + UOD 九层闭环在线执行流程             │
│                                                                        │
│   V0 语音前端与本地安全关键词（边缘，硬实时）                            │
│    1. 本地关键词检测器：识别「停/急停/危险」等安全降级关键词；           │
│       命中即走 A_help/stop 路径，不等云端 ASR、不经技能组合层。          │
│    2. 常规语音：ASR 输出 N-best H_t 与 p^{(j)}；计算 u^{asr}_t；         │
│       无语音输入则跳过 V1–V4，沿用当前技能/计划。                        │
│    3. 说话人验证与授权：c^{user}_t = verify(H_t, D^{spk}, auth_table)。   │
│                                                                        │
│   V1 语义解析与语音-技能接地（边缘）                                    │
│    4. 对每个假设 Parse(w^{(j)}) 提取意图框架与槽位置信度；               │
│    5. G_{vs}(H_t, s_t, L) 输出候选计划 {(\pi_m, q_m)} 与歧义集 A_t；      │
│       若无可行计划或存在缺失槽位 → 生成澄清问句，不执行。                 │
│                                                                        │
│   V2 组合可行性、合同与风险检查（边缘独占，不可被语音绕过）              │
│    6. 静态检查 π_m：类型、pre/post、inv、资源、伦理合同、预算 c(π)≤B_t；  │
│       检查结果写入 trace；不可行计划剔除；                               │
│    7. 计算组合风险 R^{comp}_t(π_m)（255）；确认门控 σ^{confirm}_t（253）； │
│       检查 π_m 是否在 K^{comp} 或具备逐技能确认路径（262）。               │
│                                                                        │
│   V3 风险自适应确认对话（仅在门控触发时，异步于人机交互）                 │
│    8. 生成确认解释 e^{confirm}_t（复用 E_i 模板 + π^{explain} + TTS）；     │
│       结构化确认：是/否 + 槽位纠正；支持打断取消、超时默认拒绝；           │
│       人类反馈经 ASR 进入 h^{human}_t，同样受 u^{asr}_t 约束；            │
│       高风险且 ASR 不确定 → 要求复述/第二因子确认。                       │
│    9. 若确认通过 → π^{final} = π_m；若拒绝/超时/含糊 → 不执行，            │
│       保持当前安全技能或选择 π^{fb}∈Π^{safe}。                            │
│                                                                        │
│   V4 计划提交与技能切换（边缘）                                          │
│   10. 将 π^{final} 拆成技能序列下发；在技能边界通过切换技能 S_{i→j}       │
│       混合阻抗/轨迹，满足 ||Δζ_t||≤ζ̇_max·Δt；                            │
│   11. 若 π 含未验证运行时新组合，则逐技能确认或退化为 L^{safe} 等价计划；  │
│   12. 语音触发的场景/目标变化更新 OOD 上下文（266），                   │
│       进入 UOD L1 的 B(θ) 预测与 d̃_ood 计算。                            │
│                                                                        │
│   L1–L8 复用 UOD 九层闭环（硬实时安全壳、伦理 DFA、OOD 门控、           │
│   平台适配、MuJoCo、对话、验证缓存、执行审计），不再重复。                  │
│                                                                        │
│   V5 运行时组合监视与回退（与 L8 并行，边缘）                            │
│   13. 监视当前技能 S_i：入口 pre_i、执行中 inv_i、退出 post_i；            │
│       违例 → σ^{comp}_t=1，记录违例技能与观测；                           │
│   14. 回滚到最近通过监视的技能边界或安全平衡态；                          │
│       若无法回滚 → 在 T_fb 内执行 π^{fb}（减速/停/求助），保证活性；       │
│   15. 追加 trace^{vsc}_t（264）到审计日志；                              │
│       若出现语音欺骗/未授权高风险指令 → 拒绝并告警，写入审计。              │
└──────────────────────────────────────────────────────────────────────┘
```

**关键优先级（268）**：本地安全关键词与安全壳/伦理 DFA（L2） > 组合监视与回退（V5） > OOD 门控与平台适配（L3/L4） > 确认后的语音计划（V3/V4） > 普通语音计划。任何语音/对话输出不得写入或绕过前两层；语音确认只能改变高层计划选择，不能改变安全壳参数。

### 0.43 复杂度分析（新增语音 / 组合 / 确认 / 监视）

| 步骤 | 位置 | 时间复杂度 | 空间复杂度 | 最坏延迟预算 |
|---|---|---|---|---|
| 本地安全关键词检测 | 边缘 | $O(T_{audio}\cdot d_{kw})$ | $O(d_{kw})$ | ≤ 10ms，硬实时独立路径 |
| 云端/边缘 ASR N-best | 边缘/云 | $O(T_{audio})$ | $O(K\cdot L_{text})$ | 异步 100–300ms；不阻塞 L1 控制 |
| 语义解析 $Parse$（K 假设） | 边缘 | $O(K\cdot L_{text}\cdot d_{slot})$ | $O(K\cdot d_{slot})$ | ≤ 50ms |
| 语音-技能接地 $G_{vs}$ | 边缘 | $O(K\cdot |\mathcal{L}|\cdot d_{match})$ | $O(|\mathcal{L}|\cdot d_{plan})$ | ≤ 80ms |
| 组合合同静态检查 | 边缘 | $O(|\pi|\cdot d_{contract})$ | $O(|\pi|)$ | ≤ 20ms（可缓存验证结果） |
| 组合风险与确认门控 | 边缘 | $O(|\pi|)$ | $O(|\pi|)$ | ≤ 5ms |
| 确认对话（仅触发时） | 人机交互 | $O(L_{text})$ | $O(L_{text})$ | 200–2000ms，人类感知延迟；异步于 L1 |
| 技能切换/混合 | 边缘 | $O(n_j)$ | $O(n_j)$ | ≤ 2ms（技能边界触发） |
| 运行时组合监视 | 边缘 | $O(|\pi|)$ | $O(1)$ | ≤ 0.5ms |
| 回退执行 $\pi^{fb}$ | 边缘 | $O(1)$ 触发 + 切换预算 | $O(1)$ | ≤ $T_{fb}$（标定） |
| 审计 trace 追加 | 边缘 | $O(L_{text})$ | $O(L_{trace})$ | ≤ 1ms |

**关键结论**：语音解析、接地、确认对话均位于硬实时控制回路之外；只有**本地安全关键词检测**进入硬实时路径，且独立于 ASR 与技能组合层。技能组合的静态检查与验证结果可缓存于 $\mathcal{K}^{comp}$，在技能边界切换处引入的切换技能延迟 ≤ 2ms。运行时监视器仅检查预编译的 $pre/inv/post$ 布尔谓词，不显著放大 L1 周期。语音触发的 OOD 上下文变化只在 V4 之后进入 UOD L1，不会绕过原有九层闭环。

### 0.44 正确性论证（新增引理 56–61、定理 15）

**引理 56（组合合同可靠性 / Assume-Guarantee）**：设技能 $S_i$ 满足合同 $(A_i,G_i)$，串行组合 $S_i\circ S_j$ 通过检查 $post_i\Rightarrow pre_j$ 且 $A_i\Rightarrow A_j$、$G_i$ 在 $S_j$ 的框架条件下保持不变；则组合执行满足 $G_i\wedge G_j$，且不变量 $inv_i\wedge inv_j$ 在各自执行区间内保持。由归纳法推广到任意有限计划 $\pi$。∎

**引理 57（确认门控安全性）**：若 $\sigma^{confirm}_t=1$ 时系统在收到明确肯定确认前不执行计划 $\pi$，且超时/含糊/拒绝默认不执行，则「未确认的高风险误接地计划被执行」事件包含于「门控漏触发 ∧ ASR/接地错误 ∧ 确认被误判为肯定」的交集；其概率上界为 $\beta_{asr}+\beta_{ground}+\beta_{confirm}$（union bound）。∎

**引理 58（ASR 不确定性单调性）**：$\tilde r^{k}_t\mapsto \tilde r^{k}_t(1-\lambda_{asr}u^{asr}_t)$ 与 $\alpha^{auto}_t=\alpha^{auto}_0(1-u^{asr}_t)$ 对 $u^{asr}_t$ 单调非增；$\tau_{asr}(risk)$ 对 $risk$ 单调非增。因此 $u^{asr}_t$ 增大时，排行榜中语音触发候选的权重、自主等级与直接执行概率均不增，确认概率不减；不存在「更不确定反而更激进」的路径。∎

**引理 59（回退活性）**：若每个预验证计划 $\pi$ 均附带 $\pi^{fb}\in\Pi^{safe}$，且 $T_{fb}$ 内从任意技能边界/安全平衡态可执行 $\pi^{fb}$，运行时监视器在 $pre/inv/post$ 违例时有界触发 $\sigma^{comp}_t$，则组合违例后系统在 $T_{fb}+\Delta t_{detect}$ 内进入安全停止或安全回退，不产生死锁；安全壳与伦理 DFA 仍然有效。∎

**引理 60（语音-技能接地校准界）**：若 $G_{vs}$ 在留出集上校准满足 $\Pr[\text{正确计划}\notin\mathcal{A}_t \mid q^{max}<\delta_{amb}] \le \epsilon_{amb}$ 且对选中计划 $\Pr[\pi^{final}\neq\pi^{gold}]\le\epsilon_{ground}$，则由 N-best 后验加权与确认门控可得「错误计划被无确认执行」概率 $\le \epsilon_{ground}+\beta_{asr}+\beta_{confirm}$；歧义集非空时系统输出澄清而非猜测，故歧义未被覆盖的概率额外 $\le\epsilon_{amb}$。∎

**引理 61（语音通道无硬约束写入权）**：语音确认与语音指令只访问 V1–V4 的计划选择接口，不暴露对 L2 安全壳参数、伦理 DFA 规则表、OOD 阈值 $\tau_{ood}$ 与平台信任域 $\mathcal{K}^{plat}$ 的写接口；由接口隔离与权限检查，任何语音输入序列不能直接修改安全壳/伦理硬约束，因此 UOD 的安全-活性界在语音通道下不被削弱。∎

**定理 15（GAIT-LOOP-ROL-ETHOS-VSC 语音-组合联合安全-活性-可解释-可信-隐私-平台界）**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust ∨ privacy-breach ∨ platform-mis
   ∨ asr-misground∧executed ∨ comp-fail ∨ spoof-accepted] ≤
   定理14各项 + β_{asr} + β_{ground} + β_{comp} + β_{confirm} + β_{spoof}
```
其中：
- $\beta_{asr}=\Pr[\text{ASR 转写错误且 }u^{asr}\text{ 低估错误导致错误传播}]$，由不确定度校准与 N-best 加权控制；
- $\beta_{ground}=\Pr[\text{正确转写下接地到错误技能/目标}]$，由引理 60 控制；
- $\beta_{comp}=\Pr[\text{通过静态检查的组合在运行中违反合同或不变量}]$，由引理 56、59 控制，残余为合同标注误差与未建模跨技能耦合；
- $\beta_{confirm}=\Pr[\text{确认门控应触发而未触发，或确认被误判为肯定}]$，由引理 57、58 控制，残余为确认策略学习误差与确认疲劳；
- $\beta_{spoof}=\Pr[\text{未授权/重放语音被接受为高风险指令}]$，由说话人验证与授权模型控制，残余为声纹模型误接受率。

**证明**：在定理 14 基础上，将新增事件划分为（i）语音识别/接地失效（引理 57、60）；（ii）组合合同/运行时失效（引理 56、59）；（iii）确认与说话人伪造失效（引理 57、58、61）；（iv）语音尝试改写硬约束被赋予概率 0（引理 61）。由于 V0 本地急停、L2 安全壳/伦理 DFA、V5 组合监视与回退均在边缘独立执行，且语音只影响高层计划选择，各类失效不会扩大定理 14 的既有失效集合；由 union bound 合并各项得界。∎

### 0.45 算法设计细节

**技能组合静态检查**：
```python
def verify_plan(plan, L, state, budget, K_comp):
    assert budget >= sum(L[s].c_i for s in plan)
    for idx, s in enumerate(plan):
        skill = L[s]
        if not implies(state.pre_state, skill.pre_i):
            return False, "precondition", idx
        if idx > 0:
            prev = L[plan[idx - 1]]
            if not verify_compatible(prev, skill):  # post=>pre, resources, contracts
                return False, "composition", idx
        if not contract_compatible(skill.contract_eth, state.phi_eth):
            return False, "ethics", idx
    if not (is_preverified(plan, K_comp) or has_confirmation_path(plan)):
        return False, "trust_region", -1
    return True, "ok", -1
```

**语音-技能接地与歧义集**：
```python
def voice_skill_ground(H_t, state, L, delta_amb=0.1):
    scores = {}
    for w, p in H_t:
        intent, slot_conf = parse_intent(w)
        if not intent_complete(intent, slot_conf):
            continue
        for pi, g in ground_candidates(intent, state, L):
            q = p * slot_conf * g
            scores[pi] = scores.get(pi, 0.0) + q
    if not scores:
        return [], [], None
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    qmax = ranked[0][1]
    ambiguous = [pi for pi, q in ranked if q >= qmax - delta_amb]
    return ranked, ambiguous, qmax
```

**组合风险与确认门控**：
```python
def confirm_gate(u_asr, plan, state, c_user, tau_risk, tau_asr_base):
    risk = composition_risk(plan, state, u_asr)
    tau_asr = tau_asr_base * (1.0 - 0.5 * min(risk, 1.0))  # risk↑ => threshold↓
    need = (u_asr > tau_asr) or (risk > tau_risk)
    need = need or touches_humans(plan) or is_irreversible(plan) or (not c_user)
    return need, risk
```

**确认对话步**：
```python
def voice_confirm_step(candidate, ambiguous, state):
    if len(ambiguous) > 1:
        question = make_clarification(candidate, ambiguous, state)
        return question, "clarify"
    explanation = render_template(candidate, state)
    reply = get_human_reply()          # 经 ASR -> h_human，含 u_asr
    if asr_uncertain(reply) or ambiguous_reply(reply):
        return make_reconfirm(candidate), "reject_default"
    if is_affirmative(reply) and speaker_authorized(reply, candidate, state):
        return candidate, "accept"
    return safe_fallback(state), "reject"
```

**技能切换混合**：
```python
def transition_skill(i, j, zeta, dt):
    s = L[i->j]
    for k in range(int(s.W_blend / dt)):
        zeta_next = blend_impedance(zeta_i, zeta_j, k / s.W_blend)
        zeta_next = clip_step(zeta, zeta_next, zeta_dot_max * dt)
        yield zeta_next
```

**运行时监视与回退**：
```python
def runtime_composition_monitor(plan, idx, state, t):
    S = plan.skills[idx]
    if not S.inv(state):
        return violation(S, "inv", idx)
    if plan.is_last(idx) and not S.post(state) and S.succeeded_signal(state):
        return violation(S, "post", idx)
    return None

def on_composition_violation(v, plan, state):
    if can_rollback_to_last_checked_boundary(plan, state):
        return rollback(plan, state)
    return execute_fallback(plan.fallback, state, timeout=T_fb)
```

**ASR 不确定性**：
```python
def asr_uncertainty(H_t):
    probs = [p for _, p in H_t]
    return 1.0 - max(probs)  # 或：normalized_entropy(probs)
```

### 0.46 实验设计（新增 E19–E24 + 人类实验更新）

| 实验 | 说明 | 关键指标 |
|---|---|---|
| E19 噪声语音识别与接地 | 在不同 SNR、口音、同音词、重叠说话人下评估 ASR N-best、$u^{asr}$ 校准与 $G_{vs}$ 接地 | WER、ECE/校准曲线、IntentAccuracy、接地 Top-1/Top-3、歧义识别率 |
| E20 语音-技能组合验证 | 枚举技能对/三元组，评估静态合同检查与运行时监视的冲突检出率 | 冲突召回率、误报率、跨技能合同覆盖、切换瞬态 $\|\Delta\zeta_t\|$ |
| E21 确认门控权衡 | 扫描 $\tau_{asr}(risk),\tau_{risk}$，比较漏确认风险与确认负担 | 未确认高风险计划执行率、确认次数/任务、平均确认时长、用户放弃率 |
| E22 长程组合任务执行 | 评估「取物-递送-返回」等复合任务在技能切换与失败回退下的表现 | 任务完成率、回退次数、$T_{fb}$、死锁率、安全违例率 |
| E23 说话人安全与语音欺骗 | 未授权说话人、重放、合成语音尝试高风险技能 | 伪造接受率 FPR、安全指令可用率、审计可追溯性 |
| E24 确认疲劳与信任 | 模拟习惯性说「是」的用户，评估强确认/复述确认效果 | 盲目确认率、二次确认拦截率、信任度（7-point Likert）、解释满意度 |

**人类实验更新**：
- 12 位受试者、50+ 场任务，新增「嘈杂环境语音指令」「多技能组合递送」「未授权语音/重放」三类压力场景；
- 评估：任务完成率、语音确认可理解性、对「为什么先问我」的接受度、确认负担、对回退/拒绝行为的信任、伦理违规次数、听觉与视觉解释一致性；
- 记录用户在确认疲劳下的应答模式，验证「高风险复述确认/第二因子」的必要性。

### 0.47 风险分析（新增/更新）

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| ASR 误识别放大 | 同音词/噪声/口音把否定、方向、对象听错并执行 | N-best + 不确定性校准 + 风险自适应确认 + 本地急停关键词独立检测 | 极端噪声或对抗语音下仍可能漏检，需人工急停兜底 |
| 接地歧义 | 「那个杯子」在拥挤场景中指称错误 | 场景指称检查 $g$ + 歧义集 + 澄清问句不猜测 | 目标检测/场景理解误差仍可能误导 |
| 组合合同不完备 | 标注的 pre/post/inv 未覆盖跨技能耦合 | 运行时监视 + 切换技能 + 预验证回退 + MuJoCo 域随机化验证 | 未建模的动力学/伦理耦合可能逃逸静态检查 |
| 确认疲劳 | 用户习惯性说「是」，确认流于形式 | 风险自适应确认、批量确认、高风险复述/第二因子确认、确认质量监控 | 长期低风险交互仍可能降低警觉 |
| 回退不及时 | 组合违例后回滚/安全停止超出 $T_{fb}$ | 预编译回退、技能边界快照、回退预算离线标定 | 高速运动/接触瞬态可能超出物理停止时间 |
| 语音伪造/重放 | 未授权音频触发高风险技能 | 声纹验证、重放检测、会话令牌、授权分级、安全指令白名单 | 高水平合成语音仍可能欺骗声纹模型 |
| 技能版本漂移 | 新技能版本与旧计划/平台合同不匹配 | 版本签名、仅技能边界切换、检查版本兼容、可回滚 | 技能库长期演化可能出现隐性耦合 |
| 技能库爆炸 | 技能与组合数量增长导致检索/验证延迟超预算 | 合同索引、组合缓存 $\mathcal{K}^{comp}$、按场景剪枝、限制最大计划长度 | 极端长程任务仍需分层规划 |

**当前方案最大风险**：**语音误识别与未验证技能组合的叠加放大以及确认疲劳导致的确认失效**——若 ASR 低置信度未被有效校准、确认门控在高风险下漏触发，或用户因疲劳对确认请求习惯性应答「是」，则一次语音错误可沿「错误意图→错误接地→错误技能链→错误切换」放大为物理/伦理事故；若运行时新组合又绕过离线合同验证与预验证回退，定理 15 的联合界立即失效。必须坚持**本地急停关键词独立硬实时、风险自适应强确认（高风险复述/第二因子）、组合合同与回退预验证、语音通道无硬约束写权限**四条不可协商红线。

### 0.48 总结与跨轮迁移说明

本轮（第 5 轮）在 GAIT-LOOP-ROL-ETHOS-UOD（第 4 轮）的九层安全闭环与平台/OOD 框架上，引入「技能组合」与「语音识别」两个新维度，提出 **GAIT-LOOP-ROL-ETHOS-VSC**：

1. **类型化技能库与组合代数**：每个技能携带前置/后置条件、不变量、伦理合同、阻抗曲线、本体模型、解释模板、资源代价与验证证书；串行/并行组合为部分运算，需通过 assume-guarantee 合同与资源兼容检查。
2. **ASR 不确定性一等公民化**：N-best 后验与 $u^{asr}_t$ 进入语义解析、语音-技能接地、排行榜折扣、自主等级与风险预算；低置信度输出歧义集与澄清问题，而非静默猜测。
3. **风险自适应确认门控与语音对话**：高风险/涉人/不可逆/未授权场景触发结构化确认，支持打断取消与超时默认拒绝；高风险下采用复述或第二因子确认以对抗确认疲劳。
4. **组合运行时安全与回退活性**：静态合同检查 + 运行时 pre/inv/post 监视 + 技能切换混合 + 预验证安全回退，保证组合违例后有界进入安全状态，避免死锁。
5. **统一联合风险界**：在定理 14 基础上新增 $\beta_{asr},\beta_{ground},\beta_{comp},\beta_{confirm},\beta_{spoof}$ 五项，并证明语音通道无硬约束写权限，不能绕过硬安全壳、伦理 DFA 与 OOD 门控。

下一轮若继续迭代，可重点验证 E19–E24：特别是 $u^{asr}$ 校准（E19）、确认门控的风险-负担 Pareto 曲线（E21）、组合合同冲突检出（E20）与确认疲劳对抗（E24）；并探索将技能库扩展为分层技能图以缓解组合爆炸。
<!-- ARTIFACT:END -->
