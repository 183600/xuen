<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 域随机化 / 差异化定位 / 预测性维护）· session r1 · 第 5 轮

**本轮随机灵感词**：域随机化、差异化定位、预测性维护（任务模板标「第 1 轮」，按状态文件实际进度记为第 5 轮）
**上一轮基础**：SC2M-4 全量继承——两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP 得分贪心调度与地基 P-01–P-14 规格不变。**灵感词复用规则**：三词均为新词，各立一项；差异化定位兼作战略消费（零等价回退=架构定位）。本轮落地：域随机化→**P-18 DRG 双轨**（训练轨=P-04 深化归并；验证轨=净新增的「用域随机化验证而非仅训练」）；预测性维护→**P-19 PHM 在线风险预测**（前瞻层）；差异化定位→**P-20 DRT 差异化重试定位**（恢复层）。本轮新增组件**全部零 arm/grip 通道写入**——R4 公理红利（「新增层免重证安全」）首次兑现。UB-G2 维持封存。

## 0. 赛事核实 v5

| # | 已核实事实 | 来源 |
|---|---|---|
| F1–F14 | 全部承第 4 轮核实（检索日期 2026-12-05，与本轮同日，不重复检索、不重复列表）。要点回顾：F5 延迟计入展示 / F6a 单模型 / F6c 180s / F8–F9 底座与后处理同源开源 / F10 UNICALIB / F13 成功率+步骤分双通道实时计分 / F14 提交仓库无新 commit | 承想法区 R4 §0 |
| — | 本轮无新增动态假设：排行榜/Runs 页状态、规则手册 §2.3–§6 缺口、§5 条款闸门（F6）均维持 R4 原状 | — |

## 1. 赛制洞察 v5（洞察 1–9 承第 4 轮；新增）

10. **同质化底座下，唯一可持续的差异化是「可验证的可靠性」**：F8/F9 使头部方案的模型与执行栈趋同（裸 chunk + 官方后处理 + 各自微调），排行榜分离度只能来自可靠性工程——训练分布的广度（DR）、失败的前瞻性（预测）、恢复的多样性（差异化重试）。这三样都不是「换模型」能买到的，而是工程结构性质——与 R4 押注的脚手架差异化一脉相承，本轮为其补上数据侧与时间轴侧。
11. **失败是相关的，重试是有经济学的**：多实例任务（同构干扰物，F1 多子目标 ≈10/32）中失败呈**实例相关**（同一只杯子的遮挡/缺陷导致重复失败），固定目标重试落入重尾陷阱（Luby 重启理论的经典场景）；且 F13 步骤分 + F6c 180s 使每次无谓重试的机会成本可直接计价 = 其他子目标密度 × 被耗时间。被动恢复（硬失败后才触发）每次浪费 5–15s——前瞻与多样化恢复是性价比最高的 pp 来源。
12. **R4 公理投入的首张红利支票**：A1/A2 使「新增层不占 arm/grip 通道即免重证安全」成为结构性质——本轮三个新组件（DRG 验证轨 / PHM / DRT）恰好全部是 ctx 写者或只读监视器，命题 7 零重证；A4（上下文单调、重放确定）使「域随机化模糊测试」有了可判定 oracle（同输入双跑 hash 相等）。公理化的价值不在 R4 当轮，而在其后每一轮的扩张成本递减——这验证了 R4 洞察 7 的验收标准。

## 2. 头部方案画像与瓶颈假设 v5

**画像 v5 = v4 + 被动恢复**：裸 chunk 执行（F9）+ 固定顺序至超时 + 失败后才触发的恢复（裸 SDK 甚至无恢复）；训练侧对 32k 演示原样微调（无增广）；无实例记忆、无风险预测、无运行中重标定。

瓶颈新增：
- **B13 失败相关性陷阱**：同构干扰物下固定目标重试的条件失败率高于换目标（实例相关失败）；PicHungCup/多物体堆叠类直接受害。
- **B14 无前瞻的被动恢复**：恢复仅在硬失败（m6/m7 类）后触发；标定漂移与延迟漂移在 180s 内无监测、无维护窗口。
- **B15 训练分布窄化**：32k 演示的光照/纹理/干扰分布单一，评测条件漂移即泛化缺口；官方后处理（F9）无任何增广配套。
（B1–B12 承第 1–4 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-5）

- **域随机化（词 1）→ P-18 DRG 双轨**：训练轨 = P-04 深化（视觉/传感器/语言三类随机化 ν_vis，3D 一致约束：同场景四相机共享外参扰动 + BEV 投影解析重投影保持共变）；**验证轨 = 净新增**——把 DR 从「训练技巧」重新定位为「验证方法」：对黄金 replay 施加随机上下文分布 ν_ctx（延迟/块间隙/κ 丢弃/地图 obb 抖动/预算截断/对抗次序分层），N=1000 次采样 + 安全 oracle Ω（FK 间隙不变量 + 零门控 hash 等价 + 同输入双跑逐 bit 相等），以 rule of three 得统计界（命题 10）：0 违例 ⟹ 95% 置信违例率 ≤ 3/N ≈ 0.3%。E11 的固定对抗矩阵由此升级为随机分布上的统计保证——直接攻击 R4 最大风险（组合正确性单点）。
- **预测性维护（词 3）→ P-19 PHM**：工业 PHM 的结构映射——传感=已有 m1–m9 事件与运动学统计（零新增传感）；故障预测=hazard $h_v(t)$（单调约束 GBDT + isotonic 校准，<0.2ms）；维护窗口=子目标边界安全态的预测重标定（P-01 从 reset 期固定触发升级为漂移触发）。四个消费点：① SGP 密度折减 $\rho_v=w_v q_v\kappa_t(v)(1-h_v)/\hat T_v^{p90}$；② BPM 预测止损（命题 13 盈亏平衡阈值 $\theta^*$，与 CAS 的 $\rho^*$ 同构）；③ 预测重标定（FK-重投影残差趋势 + 延迟 EMA 漂移）；④ m10 预警 → ρ9 预防性回退（保守：后退+重观测，限频 1/10s）。**h 只折减不放大**：h≡0 ⟹ 逐点回到 SC2M-4（零等价）。
- **差异化定位（词 2）→ P-20 DRT 双消费**：技术消费 = **差异化重试定位**：实例记忆 $F_v=\{i:(n_i,\text{mode}_i,\text{pose}_i^{\rm last})\}$ + GRASP 式受限候选表 RCL（$s_i=\kappa_t(i)\,a_i\,(1-h_i)\,\gamma^{n_i}$，top-k 均匀采样）+ 同实例重试的方位多样化位姿集（CAS 间隙过滤）；命题 12：实例相关失败（$\rho_{\rm same}\ge\rho_{\rm fresh}$）下多样化重试逐点不劣于固定目标。战略消费 = **架构定位**：零等价回退原则（定义 16）——每个自适应组件存在构造性关闭点（GRC g=0 / PHM h=0 / DRT γ=1,k=1 / BPM s=1），「可证明的可关闭性」是头部方案（不可安全消融的端到端栈）不具备的差异化轴，也是逐件上线的底气。
- **统一命题（SC2M-5）**：SC2M-4 两条管线 + 参数分层之上叠加**三个主动层**——**免疫层**（DRG：训练广度 + 验证统计界）、**前瞻层**（PHM：时间轴上先于失败行动）、**恢复层**（DRT：失败后多样化重试）；三者全部零 arm/grip 写入（命题 7 免重证）且带零等价回退（命题 14 元性质）。三灵感词各占一层：域随机化=免疫、预测性维护=前瞻、差异化定位=恢复（兼架构定位）。

## 4. 创新点清单（持续迭代 · 第 5 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-18 DRG 域随机化程序（训练轨 + 验证轨）DRG：Domain Randomization Program【本轮新增 · 本轮押注】
- **动机**：洞察 10/12；B15；R4 最大风险（组合正确性）需要统计化验证而非固定矩阵抽查；P-04 深化的自然归宿。
- **差异**：DR 文献几乎只用于训练泛化；本方案双轨——训练轨承 P-04（3D 一致是其既有核心，新增传感器域与语言域）；验证轨为**净新定位**：随机上下文分布 + 可判定 oracle 三件套 + rule of three 统计界；对 A4 的确定性公理给出经验可证伪检验（双跑 hash）。
- **可行性**：高。验证轨 0 GPU、复用 E11/E8 replay 基建；训练轨 = stage-1 的增广对照重训（增量一次 4×A100×2 天）。
- **资源**：训练轨 4×A100 ×2 天 + 1 人周；验证轨 0 GPU + 0.5 人周。
- **步骤**：① ν_ctx/ν_vis 规格冻结（定义 13）+ oracle 三件套实现；② E15 模糊测试（N=1000，对抗次序分层配额）；③ 训练轨 ν_vis 管线 + E14 对照；④ 不过门逐项回退（验证轨不过→修公理实现；训练轨 clean 回退 >1pp→降 mix 比或纯推理端 TTA）。
- **风险**：ν_ctx 分布偏离真实评测流（模糊测试过的≠会发生的）；训练侧广度-深度权衡稀释 32k 有效梯度。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-19 PHM 在线风险预测与预测性维护 PHM：Predictive Health Monitoring（预测性维护）【本轮新增】
- **动机**：洞察 11；B14；SGP 的 $\rho_v$ 目前只有先验（$q\cdot\kappa$）无在线失败证据；BPM 止损是固定规则；P-01 触发是固定周期。
- **差异**：VLA 文献的失败处理几乎全是事后检测；本方案给执行过程加**前瞻层**：单调约束 GBDT hazard（时间比特征单调非降）+ isotonic 校准（ECE≤0.05 门控），四消费点如上；hazard 下探到实例级 $h_i$ 供 DRT 使用。全部特征来自已有日志，零人工标注。
- **可行性**：高。GBDT 可纯 CPU（≤1 GPU 天备用）；推理 <0.2ms；特征管线复用 P-12 事件切分基建。
- **资源**：0–1 GPU 天；1 人周。
- **步骤**：① 特征/标签管线（32k 演示结局 + E5 VCR 事件）；② 单调 GBDT + isotonic 校准；③ 三消费点接线（SGP 折减 / BPM 阈值 / ρ9）+ 维护窗口调度；④ E16 校准与收益验证。
- **风险**：失准的 hazard 把保守变弃子（系统性提前放弃近完成子目标）→ h 只折减不放大 + ECE 门 + 滞回 + ρ9 限频；h≡0 回退即 SC2M-4。
- **状态**：本轮立项。

### P-20 DRT 差异化重试定位 DRT：Diversified Re-Targeting（差异化定位）【本轮新增】
- **动机**：洞察 11；B13；R4 的 ρ1/ρ4 重定目标无实例记忆，同坟二次。
- **差异**：把重试从「重跑」升级为 **GRASP 式多样化搜索**（RCL + 记忆扰动 + 位姿多样化）；与 PHM 交叉（$h_i$ 进 RCL 得分）；命题 12 给出相关失败模型下的逐点优势与 Luby 重启理论的联系；关闭点（γ=1,k=1）严格等于 R4 行为。
- **可行性**：高。实例跟踪来自 OCG obb + κ 门槛关联；CAS 间隙缓存现成；<0.05ms。
- **资源**：0 GPU；0.5 人周。
- **步骤**：① 实例记忆结构 + TTL（遮挡/漂移失效策略）；② RCL 选择 + 方位偏移位姿集；③ ρ1/ρ4 接线；④ E17 多实例 replay 对照。
- **风险**：部分可观下实例身份误关联（遮挡切换/漂移）→ κ 门槛 + track 一致性检查 + 记忆 TTL；γ=1,k=1 回退。
- **状态**：本轮立项。

### P-01…P-17 承接（关键增量摘录；完整规格见 R4 产物区）
- **P-01（深化）**：触发从 reset 期固定升级为 PHM 漂移触发（维护窗口=子目标边界安全态）；(ε_R,ε_t) 实测计划不变。
- **P-04（深化 · 并入 P-18 训练轨）**：3D 一致增广成为 ν_vis 的骨架，新增传感器域（夹爪宽度 ±2mm，喂 AGC 鲁棒性）与语言域（复述模板，喂 SIG 鲁棒性）；A_int/A_pose 扰动集即 E14 评测端。
- **P-17 SGP（深化）**：密度升级为 hazard 折减式；h≡0 时与 R4 公式逐点相等。
- **P-12 SIG（深化）**：κ 输出新增实例级消费者 DRT（第 7 个消费点）；结构与监督不变。
- **P-08 VCR（扩容）**：事件库 m1–m10（新增 m10 预测告警），恢复宏 ρ1–ρ9（新增 ρ9 预防性回退：后退+重观测，限频 1/10s，A3 合规下周期重入）；m4 重绑定 κ 门槛承 R4。
- **P-15/P-16（不变）**：本轮无新 arm/grip 写者——AMP 管线结构与 GRC 分层原样；E11 矩阵被 E15 随机分布包裹。
- 其余 P-02/03/05/07/09/10/11/13/14 维持 R4 状态。

**修剪记录（第 5 轮）**：无删除；P-04 并入 P-18 训练轨（ID 保留，同 R4 P-13/P-14 归并先例）。本轮为「主动免疫」增量轮：训练分布、时间轴前瞻、失败恢复三个正交轴，全部零通道写入。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 13–16、命题 10–14；定义 1–12 与命题 1–9 承第 1–4 轮）

### 定义 13（随机化分布与一致性约束）
训练侧 $\nu_{\rm vis}=\nu_{\rm photo}\times\nu_{\rm cam}\times\nu_{\rm sensor}\times\nu_{\rm lang}\times\nu_{\rm distract}$，相机扰动受 3D 一致约束：同场景四相机共享同一外参扰动 $(\delta R,\delta t)\in B(\varepsilon_R,\varepsilon_t)$，且 BEV 地图 obb 经解析重投影与扰动后观测共变（P-02 投影算子的确定性保证一致性）；$\nu_{\rm sensor}$ 对夹爪宽度读数加偏置 $\delta_w\sim U(-2,2)$mm。验证侧 $\nu_{\rm ctx}=\nu_{\rm lat}\times\nu_{\rm gap}\times\nu_{\rm bind}\times\nu_{\rm map}\times\nu_{\rm budget}\times\nu_{\rm order}$（延迟 $d\sim U(0,150{\rm ms})$ / 块间隙注入 / κ 丢弃 $p{=}0.2$ / 地图 obb 抖动 ±2cm / 预算截断 {60..180}s / 中间件次序分层）。安全 oracle $\Omega(\text{traj})=\mathbb 1[\forall{\rm chunk}:{\rm FK\ 间隙}\ge{\rm margin}]\cdot\mathbb 1[\text{零门控 hash 等价}]\cdot\mathbb 1[\text{同输入双跑逐 bit 相等}]$。

### 定义 14（在线风险预测器）
$hazard\ h_v(t)=f_\phi(x_v(t))$，特征 $x_v(t)=(t/\hat T_v^{p50},\text{阶段进度},\|EE\text{ 速度}\|\text{统计},\text{夹爪宽度残差趋势},m7/m6/m8\text{ 近窗计数},\hat d_t\text{ 漂移},\kappa_t(v)\text{ 斜率},\text{重试计数},T_{\rm rem}\text{ 比})$；$f_\phi$ = 单调约束 GBDT（对时间比特征非降）+ isotonic 校准；实例级 $h_i(t)$ 以实例条件特征（$n_i$、末次失败模式、局部遮挡比）条件化。溢出头 $\hat h^{\rm ov}_v$ 给时间溢出概率。验收：ECE ≤ 0.05（E16）。

### 定义 15（差异化重试定位）
实例记忆 $F_v: i\mapsto(n_i,{\rm mode}_i,{\rm pose}_i^{\rm last},t_i^{\rm last})$，${\rm TTL}=\min\{$子目标完成, 实例 track 丢失, $\tau_{\rm TTL}\}$。候选集 $I_v=\{i:\kappa_t(i)\ge\theta_{\rm bind}\wedge\text{属性一致}(i,r_v)\}$；得分 $s_i=\kappa_t(i)\cdot a_i\cdot(1-h_i(t))\cdot\gamma^{n_i}$（$a_i$=CAS 间隙归一可达性，$\gamma\in(0,1)$ 记忆折扣）；RCL = argtop-$k\,s_i$（k=3），$i^*\sim{\rm Unif}({\rm RCL})$；若 $i^*$ 与末次失败同实例，位姿从方位偏移集 $\{\pm\Delta_{\rm az}\}$ 经 CAS 间隙过滤后取最大间隙者。关闭点：$\gamma=1\wedge k=1$ ⟹ 确定性 top-κ = R4 的 ρ1/ρ4。

### 定义 16（零等价回退）
自适应组件 X 带旋钮 $u_X\in U_X$；X 零等价 iff $\exists u_X^0:\forall{\rm ctx},\ \Phi_X(u_X^0,{\rm ctx})=\Phi_{\rm base}({\rm ctx})$（构造性，非统计）。SC2M-5 运行时层集合 $\{({\rm GRC},g\equiv0),({\rm PHM},h\equiv0),({\rm DRT},\gamma{=}1,k{=}1),({\rm BPM},s{=}1)\}$ 在 $u^0$ 下逐点等于 SC2M-4；DRG 训练轨为数据侧不在其列（由 E14 门控），DRG 验证轨为离线侧无运行时效应。

### 命题 10（模糊测试统计界）
N 次独立 ν_ctx 采样、oracle 全过 ⟹ 对真实违例率 ε：$P(0\text{ 违例}\mid\varepsilon)=(1-\varepsilon)^N\le e^{-\varepsilon N}$；令 =0.05 解得 $\varepsilon\le\ln 20/N\approx 3/N$。N=1000 ⟹ 95% 置信违例率 ≤ 0.3%。分层分配（对抗次序层按 E11 矩阵比例配额）使界对每个分层分别成立。∎

### 命题 11（hazard 折减的稳定性与零等价）
(i) $h\equiv0$ ⟹ $\rho_v$ 与 R4 密度逐点相等（构造性）。(ii) 若 $|\hat h_v-h_v|\le\varepsilon_h$（E16 校准门），则 ρ 排序仅可能在真值密度比 $\in[(1-\varepsilon_h)/(1+\varepsilon_h),(1+\varepsilon_h)/(1-\varepsilon_h)]$ 的近 tie 对间交换，误剪概率 $\le\alpha_v+\varepsilon_h$，期望步骤分损失 $\le w_{\max}\sum_v(\alpha_v+\varepsilon_h)$；$\varepsilon_h$ 由 ECE 门压到 0.05，且 h≡0 开关使该增量归零。∎

### 命题 12（相关失败模型下多样化重试优势）
模型：同实例连续尝试的条件失败率 $\rho_{\rm same}\ge$ 跨实例条件失败率 $\rho_{\rm fresh}$（实例相关失败：遮挡/缺陷为实例属性）。两次尝试预算下：固定目标 $P(\text{至少一次成功})=1-(1-p_i)\rho_{\rm same}$；多样化（第二次按 $s$ 换实例 $j$）$=1-(1-p_i)\min_j(1-\tilde p_j)\ge 1-(1-p_i)\rho_{\rm fresh}\ge 1-(1-p_i)\rho_{\rm same}$（选择增益 $\max_j\tilde p_j\ge\tilde p_i$）。故多样化逐点不劣，严格优于当且仅当 $\rho_{\rm same}>\rho_{\rm fresh}$ 或 $\tilde p_{j^*}>\tilde p_i$。注：无界重试情形由 Luby 重启序列给出通用最优性（重尾运行时分布），2 次预算内取其 2 步截断。∎

### 命题 13（预测止损盈亏平衡）
子目标 v 进行至 t 时刻，溢出概率估计 $\hat h^{\rm ov}$，止损后节省时间 redeploy 到下一子目标密度 $\rho_{\rm next}$，$\bar\tau_{\rm save}=E[T_v-t\mid\text{溢出}]$，继续的期望得分 $w_v c_{\rm prog}(1-\hat h^{\rm ov})$。止损净增益 > 0 ⟺ $\rho_{\rm next}\hat h^{\rm ov}\bar\tau_{\rm save}>w_v c_{\rm prog}(1-\hat h^{\rm ov})$，即阈值 $\theta^*=w_v c_{\rm prog}/(w_v c_{\rm prog}+\rho_{\rm next}\bar\tau_{\rm save})$。与 CAS 的 $\rho^*=\delta/(q_s+\delta)$（命题 6）同构：都是「干预的期望收益 vs 误干预成本」的盈亏平衡；$\rho_{\rm next}$ 越高 → $\theta^*$ 越低 → 越愿意弃子。∎

### 命题 14（零等价元命题）
在定义 16 的 $u^0$ 下，SC2M-5 运行时决策函数与 SC2M-4 逐点相等；因此本轮全部运行时增量构造性无回退风险，golden replay 在 $u^0$ 配置下输出 hash 与 R4 版本逐位相等（抽查门）。∎

### 命题 1–9（承第 1–4 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益 $p'=p+(1-p)dbq-pf\varepsilon$（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡 $\rho^*\approx4.8\%$（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）。全部维持；命题 9 的 $\alpha_v$ 在 P-19 接线后由 $\alpha_v+\varepsilon_h$ 取代（命题 11-ii）；**命题 7 本轮零重证**（无新 arm/grip 写者）——公理红利首兑。

## 6. 本轮最大风险

**一句话**：三个新层全部押在「离线日志信号能预测在线失败」这一迁移假设上——PHM 的训练分布是演示与 replay 日志，而真实评测流含本方案自引入的新失败面，hazard 系统性失准时「折减+止损」会把保守变成系统性弃子，且 replay 校准对此自指漂移不敏感；因此 h 只折减不放大、零等价回退必须做 hash 级抽查、E15 模糊测试必须把自引入组件的失效模式（m10 误报风暴、DRT 误关联）显式纳入 ν_ctx。

## 7. 外部信息来源

1. 承第 4 轮全部来源（unibot.unitree.com challenges.html / 规则手册 §1–§2.2 / UnifoLM-WLA / UNICALIB / HF 数据集合集 / unibot_submission API），检索日期 2026-12-05 与本轮同日，本轮未重复检索、无新增事实假设。
2. 理论锚点（公开文献，仅作方法定位，不作为赛事合规依据）：GRASP（Feo & Resende 1995）、Luby et al. 通用重启策略（1993）、重尾运行时分布（Gomes & Selman 1997）、rule of three（Louis 1981）、工业 PHM 综述。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R5 产物：SC2M-5 = SC2M-4 ⊕ DRG ⊕ PHM ⊕ DRT（免疫层 + 前瞻层 + 恢复层）

> **灵感循环**：域随机化 / 差异化定位 / 预测性维护（session r1 · 第 5 轮）
> **算法名称**：SC2M-5（SC2M-4 的主动免疫增量：两条公理化管线、GRC 分层、SGP 规格不变，叠加三个零通道写入的主动层）
> **核心思想**：SC2M-4 的「意图-预算管线 → VLA → 动作中间件管线」主链不动，在其外围叠加三个主动层——**免疫层 DRG**（训练侧 ν_vis 域随机化 + 验证侧 ν_ctx 模糊测试，oracle 三件套 + rule of three 统计界）、**前瞻层 PHM**（在线 hazard 折减 SGP 密度、预测止损 BPM、漂移触发重标定、m10→ρ9 预防性回退）、**恢复层 DRT**（GRASP 式实例记忆 + RCL + 方位多样化重试）；全部新组件零 arm/grip 写入（命题 7 免重证）且带零等价关闭点（命题 14）。三灵感词各占一层：域随机化=免疫、预测性维护=前瞻、差异化定位=恢复（兼定位：可证明的可关闭性）。
> **对接赛事**：Unitree UniBot-V1。F1–F14 承同日第 4 轮核实（2026-12-05），本轮无新增赛事事实；关键锚点：F13 步骤分双通道（重试经济学可计价）、F5 延迟计入（漂移特征）、F8/F9 底座同源（差异化只能来自可靠性工程）。

---

## 0. 赛事事实 → 设计决策映射（第 5 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F8/F9：底座与后处理同源开源（同质化） | 洞察 10：差异化=可验证可靠性 → DRG（免疫）/ PHM（前瞻）/ DRT（恢复）三轴，均非「换模型」所得 |
| F13 步骤分 + F6c 180s | 命题 13 预测止损阈值可计价；洞察 11：每次无谓重试的机会成本=他处密度×被耗时间 |
| F1 多实例任务（≈10/32）+ 同构干扰物 | B13/DRT 靶面：实例相关失败下的多样化重试（命题 12） |
| F5 延迟计入展示 | PHM 的 $\hat d_t$ 漂移特征 + LCM 承接不变 |
| F6a 单模型 | PHM/DRT 为外挂确定性服务层（非模型内）；DRG 训练轨产单权重不变；无合规冲突 |
| F10 UNICALIB URDF | 预测重标定的 FK-重投影残差链复用 |

## 1. 系统总览（SC2M-5）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s）
   │  obs: 4×RGB(头立体+双腕) + 双臂 7-DOF + EE pose + 夹爪(1ch 连续) + lower_body[15] + language
   ▼
┌────────────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 · 单模型合规）──────────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                        │
│  [A] 自标定与典范化（reset 1–2s；★R5：PHM 漂移触发的维护窗口重标定）                            │
│  [B] 感知闭环 10Hz → M_t(+attributes/obb/宽度/方位)      [I] SIG → (G_s, β_t, κ_t, frontier)   │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                          │
│  │ [M] PHM 监视：hazard h_v/h_i + 溢出头 + 漂移分 → m10 预警   〔R5 新增〕                      │
│  │ [P-f] SGP'(hazard 折减密度, m9) → BPM'(预测止损 θ*, 速度缩放) 〔R5 深化〕                    │
│  └────────────────────────┬──────────────────────────────────────┘                          │
│                           ▼                                                                    │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径(map/frontier/对象系)      〔R4，不变〕              │
│      → chunk(T_a=16, 相对 EE 位姿)                                                              │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                          │
│  │ [P-a] CCM(m8) → LCM → AGC(m7) → CAS(m6, 安全末位)                〔R4，零变更〕             │
│  └────────────────────────┬──────────────────────────────────────┘                          │
│                           ▼                                                                    │
│  [H'] VCR：m1–m10 → 滞回仲裁 → ρ1–ρ8 + ★ρ9 预防性回退 + ★DRT 差异化重试定位〔R5 扩容〕        │
└────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]
   
离线（不占运行时）：
┌──────────── DRG 双轨（P-18） ────────────┐
│ 训练轨：ν_vis 3D 一致增广 → stage-1 对照重训 → E14                            │
│ 验证轨：ν_ctx 模糊测试(N=1000) × oracle Ω(FK 间隙/零门控 hash/双跑确定) → E15  │
└──────────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-m（新增）：PHM 在线风险预测器
| 项 | 规格 |
|---|---|
| 特征 $x_v(t)$ | $t/\hat T_v^{p50}$、阶段进度（SIG/frontier 深度）、‖EE 速度‖近窗统计、夹爪宽度残差趋势、m7/m6/m8 近窗计数、$\hat d_t$ 相对会话中位数的漂移、$\kappa_t(v)$ 斜率、重试计数、$T_{\rm rem}$ 比 |
| 模型 | 单调约束 GBDT（时间比特征非降；~200 树 × 深度 6，<1M 参数）+ isotonic 校准；溢出头 $\hat h^{\rm ov}$ 共享特征 |
| 实例级 | $h_i$：以该实例 $(n_i,\text{末次失败模式},\text{局部遮挡比})$ 条件化，供 DRT RCL 得分 |
| 维护窗口 | 漂移分 = FK-重投影残差趋势（UNICALIB 链）+ $\hat d_t$ EMA 漂移；超阈且处于子目标边界安全态 → 调度重标定（P-01 深化） |
| 事件 | $h_v>\theta_h$ 且 ρ9 限频通过 → m10（预测告警，append-only，A3 下周期仲裁） |
| 成本 | <0.2ms/cycle（CPU 查表）；h≡0 关闭点 |

### 模块 P-r（新增）：DRT 差异化重试定位
| 项 | 规格 |
|---|---|
| 实例记忆 $F_v$ | $i\mapsto(n_i,\text{mode}_i,\text{pose}_i^{\rm last},t_i^{\rm last})$；TTL = min{子目标完成, track 丢失, τ_TTL}；实例关联 = OCG obb track + κ≥θ_bind + 属性一致 |
| RCL 选择 | $s_i=\kappa_t(i)\,a_i\,(1-h_i)\,\gamma^{n_i}$（$a_i$=CAS 间隙归一可达，缓存查表）；RCL=top-3，Unif 采样（GRASP 典式） |
| 位姿多样化 | 同实例重试 → 方位偏移集 $\{\pm\Delta_{\rm az}\}$，CAS 间隙过滤取最大者 |
| 接线 | ρ1（重抓取）/ρ4（重定目标）的目标选择改由 DRT 提供；m9 归因日志记录选择理由 |
| 关闭点 | γ=1, k=1 ⟹ 确定性 top-κ = R4 行为 |
| 成本 | O(\|I\|·k) 缓存查表 <0.05ms |

### 模块 P-o（新增）：DRG 双轨（离线）
| 项 | 规格 |
|---|---|
| 训练轨（=P-04 深化） | ν_vis：光度（亮度±30%/对比/色相/gamma/噪声）、相机外参扰动 $B(\varepsilon_R{=}2°,\varepsilon_t{=}1{\rm cm})$（同场景四相机共享、BEV obb 解析重投影共变）、夹爪宽度偏置 ±2mm、语言复述模板、干扰物插入 A_int；mix 比 0.5 起步，E14 门控 |
| 验证轨 | ν_ctx 采样 N=1000（ν_order 按 E11 矩阵比例分层配额）；oracle Ω 三件套：①每 chunk FK 间隙≥margin ②零门控配置 hash 与 stage-1 等价 ③同输入双跑逐 bit 相等（A4 经验验证） |
| 统计界 | 命题 10：0 违例 ⟹ 95% 置信违例率 ≤ 3/N ≈ 0.3%（分层成立） |
| 基建 | 复用 E8/E11 黄金 replay + 扰动回放框架；0 GPU |

### 模块 P-f'（深化）：SGP' + BPM'
- SGP'：密度 $\rho_v=w_v\,q_v\,\kappa_t(v)\,(1-h_v)/\hat T_v^{p90}$——hazard 折减（只折减不放大，命题 11）；其余装填/剪枝/m9 不变。
- BPM'：速度缩放不变；止损从固定规则升级为命题 13 阈值 $\theta^*=w_v c_{\rm prog}/(w_v c_{\rm prog}+\rho_{\rm next}\bar\tau_{\rm save})$（与 CAS ρ* 同构）。

### 模块 H''（扩容）：VCR
事件库 m1–m10（新增 m10 预测告警，标注非失败、进归因）；恢复宏 ρ1–ρ9（新增 ρ9 预防性回退：后退+重观测，限频 1/10s，A3 合规下周期重入）；ρ1/ρ4 目标选择交 DRT；滞回仲裁与 m4 κ 门槛承 R4。

### 承接模块
A/B/C/F/I'/L/P-a：R4 规格零变更（C 的训练数据在本轮 DRG 训练轨通过后换增广版，E14 门控）；E-pivot 维持。

## 3. 伪代码（PHM / SGP' / DRT / DRG 模糊测试 / 主策略）

```python
# ===== 前瞻层：PHM 监视器（模块 P-m）=====
class PhmMonitor:
    def tick(self, ctx, events):
        x = features(ctx, events)                 # 全部来自已有信号，零新增传感
        ctx.hazard = {v: self.gbm.predict(x[v]) for v in ctx.open_nodes}   # 只折减用
        ctx.h_ov   = self.ov_head(x_cur(ctx))     # 溢出概率（命题 13 消费）
        ctx.drift  = drift_score(ctx)             # FK-重投影残差趋势 + d̂_t EMA
        if ctx.drift > self.theta_cal and ctx.at_safe_boundary():
            ctx.events.append(("maint", "recalib"))     # 维护窗口：子目标边界重标定
        if ctx.hazard[ctx.stage] > self.theta_h and self.rho9_ok(ctx):
            ctx.events.append(("m10", ctx.stage))       # 预测告警 → 下周期 ρ9（A3）
        return ctx

# ===== 前置管线：SGP'（hazard 折减）+ BPM'（预测止损）=====
def density(v, ctx, scores):                     # h≡0 时与 R4 逐点相等（命题 11-i）
    return (scores.w[v] * scores.q[v] * ctx.kappa[v]
            * (1.0 - ctx.hazard[v]) / ctx.time_est.p90(v))

def plan_front(ctx, sig_out, scores):
    B, kept = ctx.budget.remaining(), []
    for v in sorted(sig_out.open_nodes, key=lambda v: -density(v, ctx, scores)):
        t = ctx.time_est.p90(v)
        if t <= B:
            kept.append(v); B -= t
        else:
            ctx.events.append(("m9", v))          # 剪枝记录（归因）
    ctx.frontier = argmin_depth(kept)
    ctx.speed = speed_scale(B, ctx.time_est)      # BPM 速度缩放（R4 不变）
    ctx.stoploss_theta = theta_star(scores.w, ctx.h_ov, ctx.rho_next, ctx.tau_save)
    return ctx                                    # 命题 13：θ* = w·c_prog/(w·c_prog+ρ_next·τ̄)

# ===== 恢复层：DRT 差异化重试定位（模块 P-r；GRASP 式）=====
def select_target(ctx, v):
    I = [i for i in ctx.instances(v) if ctx.kappa[i] >= THETA_BIND and match(i, ctx.r_v)]
    s = {i: ctx.kappa[i] * access(i) * (1 - ctx.hazard_i(i)) * ctx.gamma ** ctx.mem[i].n
         for i in I}
    rcl = topk(s, k=3)                            # 受限候选表
    i = rng.choice(rcl)                           # RCL 均匀采样（γ=1,k=1 ⇒ R4 行为）
    if ctx.mem[i].n > 0 and i == ctx.mem.last_failed(v):
        pose = max(grasp_offsets(i), key=cas_clearance)   # 方位多样化（CAS 间隙过滤）
    else:
        pose = default_grasp(i)
    ctx.mem[i].n += 1                             # 记忆更新（TTL 由 track/完成控制）
    return i, pose

# ===== 免疫层：DRG 验证轨模糊测试（模块 P-o；离线）=====
def fuzz_pipeline(golden_replays, nu_ctx, N=1000):
    viol = 0
    for xi in nu_ctx.sample(N, stratify="order"): # ν_order 按 E11 矩阵比例配额
        ep = golden_replays.patch(xi)             # 延迟/块间隙/κ 丢弃/地图抖动/截断
        out1 = run_pipeline(ep, seed=0)
        out2 = run_pipeline(ep, seed=0)
        assert hash(out1) == hash(out2)           # A4 经验验证：双跑逐 bit 相等
        if not oracle(out1):                      # ①FK 间隙 ②零门控 hash 等价
            viol += 1
    # 命题 10：viol==0 ⟹ 95% 置信真实违例率 ≤ 3/N ≈ 0.3%

# ===== 主策略（SC2M-5）=====
class SC2M5Policy(SC2M4Policy):
    def get_action(self, obs):
        ctx = self.ctx()                                   # 统一上下文（A4 单调）
        M = self.maps[ctx.pid].latest()
        g = self.sig.update(obs.language, M)               # (G_s, β, κ, frontier)
        ctx = self.phm.tick(ctx, self.verifier.drain_events())   # ★前瞻层：hazard/drift/m10
        ctx = plan_front(ctx, g, self.scores[ctx.pid])     # ★SGP' 折减 + BPM' 预测止损
        stage, mode, conf = self.verifier(M, obs, ctx)     # m1–m10
        if ctx.events.has("m10") and self._rho9_ok():
            chunk = self._preemptive_backoff(ctx)          # ★ρ9：先于硬失败的后退+重观测
        elif mode != "ok" and self._hyst_ok(stage, mode) \
           and ctx.retries[stage] < 2 and ctx.t_rem > 40:
            ctx.retries[stage] += 1
            chunk = self._recovery_chunk(mode, M, obs, ctx,
                        target=self.drt.select_target(ctx, stage))   # ★DRT 差异化重试
        else:
            chunk = self.vla.act(obs, M, ctx.frontier_token, speed=ctx.speed)
        chunk, events = self.pipeline.run(chunk, ctx)      # 后置管线：R4 零变更
        self.verifier.register(events)                     # m6/m7/m8 → 下轮仲裁（A3）
        return self._pack(chunk)
```

## 4. 形式化要点（定义 13–16、命题 10–14 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7（安全末位）零重证**：本轮无任何新 arm/grip 写者——PHM/DRT 只写 ctx 或只读，DRG 离线。这是 R4 公理化的首次兑现：新增三层不触碰管线安全结构。
- **命题 10（模糊测试界）**：$(1-\varepsilon)^N\le e^{-\varepsilon N}=0.05\Rightarrow\varepsilon\le\ln20/N\approx3/N$；分层使每层界独立成立。把 R4 的「固定对抗矩阵」升级为「随机分布上的统计保证」，同时双跑 hash 检查给 A4 一个可证伪的经验检验。
- **命题 11（hazard 稳定性）**：折减单调 ⟹ h 只能增加误剪（不能漏剪 R4 会保的子目标之外的行为）；$|\hat h-h|\le\varepsilon_h$ 下误剪概率 ≤ $\alpha_v+\varepsilon_h$；h≡0 关闭点消除全部增量风险。
- **命题 12（多样化重试）**：$\rho_{\rm same}\ge\rho_{\rm fresh}$（实例相关失败）下逐点支配；选择增益 $\max_j\tilde p_j-\tilde p_i\ge0$；与 Luby 重启理论的无界最优性衔接（2 步截断）。
- **命题 13（预测止损）**：$\theta^*$ 盈亏平衡与 CAS 的 $\rho^*$ 同构；$\rho_{\rm next}$ 越高越愿意弃子——把「何时放弃」从规则变成可计价决策。
- **命题 14（零等价元命题）**：运行时四旋钮关闭点下 SC2M-5 ≡ SC2M-4 逐点相等，golden replay hash 抽查验证。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| PHM tick | O(\|V\|·d_feat) GBDT 查表 <0.2ms |
| DRT select | O(\|I\|·k) 缓存间隙查表 <0.05ms |
| SGP'/BPM' | O(\|V\| log\|V\|) <0.1ms（承 R4） |
| 后置管线（CCM/LCM/AGC/CAS） | <1.3ms（承 R4，零变更） |
| DRG 验证轨 | 离线 N×replay，不占运行时 |
| 管线合计 | <1.5ms/chunk（R4 <1.3 + 0.25），p99 150ms 预算内余量充足 |

## 5. 实验设计（E1–E13 承前；新增 E14–E17）

### E15 DRG 验证轨模糊测试（本轮第一优先级）
N=1000 分层采样 ν_ctx × oracle 三件套；黄金 replay 集 = 32 任务 × ~30 episodes + 扰动回放。指标：违例数（公理序预期 =0）、双跑 hash 不等数（预期 =0）、对抗次序层违例数（>0 作 oracle 灵敏度 sanity）。判定门：公理序 viol=0（⟹ 95% 置信违例率 ≤0.3%）且双跑全等；不过 → 定位泄漏中间件、逐件回退到 R3 形态。与 E11 共用基建（E11=固定矩阵子集，E15=随机分布包裹）。

### E16 PHM 校准与收益
(a) 校准：held-out ECE ≤ 0.05（isotonic 后）；(b) 收益：截断/退化注入 replay 上步骤分 +≥3%、误弃率（近完成子目标被止损比例）<2%；(c) h≡0 等价抽查：golden replay 输出 hash 与 R4 逐位相等；(d) ρ9 限频与误报统计。判定门：不过 → θ 上调 / 只保留折减消费点、停用 ρ9。

### E17 DRT 多实例对照
多实例任务（PicHungCup 类）replay + 失败注入：固定目标重试 vs DRT。指标：二次尝试成功率、步骤分、实例误关联率（track 身份错误）。判定门：多实例 +≥2pp、单实例无回退、误关联率 <1%；不过 → κ 门槛上调 / γ=1,k=1 回退。

### E14 DRG 训练轨对照（GPU）
stage-1 LoRA ±ν_vis：5 任务 ×（clean + A_pose/A_int 扰动评测）。判定门：clean 回退 ≤1pp 且扰动 +≥3pp；不过 → mix 比扫描 {0.3, 0.5} 或回退纯推理端 TTA（不做训练侧改动）。可与 stage-2 GRC 训练（R4 E12）并行排队。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体）、E11（AMP 次序/开关矩阵）、E12（LCL 等价门）、E13（SGP 截断）、E5（m 事件统计，新增 m10 分布）、E-pivot 不变；E15/E11 共用 replay 基建。

## 6. 资源预算（第 5 轮增量）

| 项 | 量 |
|---|---|
| DRG 验证轨（oracle + harness） | 0 GPU；0.5 人周 |
| DRG 训练轨（ν_vis 管线 + 对照重训） | 4×A100 ×2 天（增量一次）；1 人周 |
| PHM（特征管线 + GBDT + 校准 + 三消费点接线） | ≤1 GPU 天（可纯 CPU）；1 人周 |
| DRT（记忆 + RCL + ρ1/ρ4 接线） | 0 GPU；0.5 人周 |
| 推理延迟 | 管线 <1.5ms/chunk，p99 150ms 预算不变 |

## 7. 创新点状态表（跨轮维护 · 第 5 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化（PHM 漂移触发） | (ε_R,ε_t) 实测 + 维护窗口联调 |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结（DRG 重投影共变依赖） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 阶段① 基线 → DRG 训练轨数据 → stage-2 GRC |
| P-04 | 3D 一致增广 | **深化（并入 P-18 训练轨）** | ν_vis 管线 + E14 |
| P-05 | 评测数据飞轮 | 条件启用 | §5 条款原文 |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot） | 立项 | E-pivot |
| P-08 | VCR（m1–m10, ρ1–ρ9） | 深化 | E5 + m10/ρ9 统计 |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学 | 立项 | E7 dry-run |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 + E9（+DRT 实例级消费） |
| P-13 | AGC | 深化（归并 P-15） | v0 挖掘 + E10 |
| P-14 | CAS | 深化（归并 P-15） | E8 |
| P-15 | AMP 动作中间件管线 | 深化（R4 押注，结构零变更） | E15 模糊测试包裹 E11 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化（hazard 折减） | E13 + E16 联测 |
| P-18 | DRG 域随机化程序（训练轨+验证轨） | **本轮立项 · 押注** | oracle 三件套 + E15/E14 |
| P-19 | PHM 在线风险预测 | **本轮立项** | 特征管线 + E16 |
| P-20 | DRT 差异化重试定位 | **本轮立项** | 实例记忆 + E17 |

## 8. 风险表（新增 R-V121–R-V123；R-V101–120 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V121 | DRG 训练轨广度-深度权衡（增广稀释 32k 有效梯度，clean 回退） | E14 clean 门 + mix 扫描 + 3D 一致约束防标签漂移 | 纯基线 + 推理端 TTA（不做训练侧改动） |
| R-V122 | PHM hazard 失准 → 系统性提前弃子 / m10 误报风暴 | h 只折减不放大 + ECE≤0.05 门 + 滞回 + ρ9 限频 + E16 误弃率门 + ν_ctx 纳入自引入失效模式 | h≡0（SC2M-4 逐点等价，hash 抽查） |
| R-V123 | DRT 实例误关联（遮挡切换/漂移）致错误换目标 | κ≥θ_bind 门槛 + track 一致性检查 + 记忆 TTL + E17 误关联率 <1% 门 | γ=1, k=1（R4 确定性重试） |
| （承）R-V118–120 | AMP 通道泄漏 / LCL 合并漂移 / SGP 误剪 | 同 R4（E15 对 R-V118 的覆盖从固定矩阵升级为随机分布） | 同 R4 |
| （承）R-V114–117、R-V112 | 同 R4（CAS 白名单 / AGC 宽度噪声 / SIG 绑定 / 官方内建反噬 / §5 条款未核实） | 同 R4 | 同 R4 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-18 DRG（尤其验证轨）**——它以近零成本（0 GPU、0.5 人周）把 R4 押上的一切（组合正确性、A1–A4 公理、零门控等价）从「固定矩阵抽查过的性质」升级为「随机分布上带统计界的性质」，同时给 A4 公理一个可证伪的经验检验，是公理红利最直接的变现；训练轨则补上 B15（分布窄化）这一头部方案的共同软肋。次级押注 P-19：hazard 折减让 SGP 从纯先验调度变成证据驱动调度，预测止损与 CAS ρ* 同构使「何时放弃」首次可计价——两者都以零等价回退兜底，加错也回得去。

## 10. 来源（检索日期 2026-12-05 同日承第 4 轮，本轮未重复检索）

1. https://unibot.unitree.com challenges.html（承 R4：成功率+步骤分双通道实时计分）
2. 规则手册 §1–§2.2（承 R2/R4；§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. UnifoLM-WLA-1.0（承前：github.com/unitreerobotics/unifolm-wla + HF UnifoLM-WLA-1.0-Base；commit 0a1aa87b @2026-09-29）
4. UNICALIB（承前）：https://github.com/unitreerobotics/uni_calib
5. 数据集合集/数据卡（承前）：HF collections unibot-v1-challenge-dataset / unifolm-g1-dex1-diversemanip-dataset / unifolm-vla-0
6. unibot_submission（edd0a1c9 @2026-08-21，无新 commit，承 R4 API 复核）
7. 理论锚点（公开文献）：GRASP（Feo & Resende 1995）、Luby et al. 1993、Gomes & Selman 1997、rule of three（Louis 1981）、工业 PHM 综述
<!-- ARTIFACT:END -->