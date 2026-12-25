<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 迭代 5（任务第 1 轮，承接迭代 4；灵感词：移动操作 / 需求洞察 / 成功率）

> 检索日期：2026-12-25。承接迭代 4 的 E1/E2/E3、D1/D2、C1′/B2′/C2′/B1′ 主线，不推倒重来。本轮把三个词落成三个工作包：**F1★ 姿态-工作区重配置（移动操作）**、**F2★ 成功率缺口洞察与失败切片编排（需求洞察）**、**F3★ 校准的整任务成功置信度与最后一步守护（成功率，升级 B1′→B1″）**。F1 与 F3 都放进 E1 单模型/轻量辅助头与 E2 边界恢复之内；F2 只在离线运行，用来决定修哪类失败；E3 继续作为预算治理的条件组件，D3 进一步窄化，B6 仅作基座候选。

> **直觉解释。** 这次不该给桌面任务硬加一套导航底盘：官方 32 项是桌面操作，示范里的基座平移通道在已检查的初段与抽检偏移中都是 0；真正可迁移的「移动操作」是 G1 的**高度、腰部与姿态改变工作区/视角**，即准静态的「工作区移动」。所谓「需求洞察」，不是再堆一个功能，而是看清 31.6% 成功率与 52.1% 进度之间的 20.5pt 洞、以及大量「差最后一步」近失，把有限训练/真机预算投到最能转化为整任务成功的失败切片。所谓「成功率」，要求把「完成了一半」与「整任务成功」分开，并用**经过校准**的成功置信度守住最后一步，而不是让过度敏感的检测器把本来能成功的执行改坏。

> **本轮先核实六件事。** ①官方排行榜仍未发布：`leaderboard.html` 为 Coming Soon，`leaderboard_data.json` 仍由 `gen_leaderboard.py` 生成且含不在 32 项赛题中的占位任务（如 "Open Pill Bottle"），`runs.html` 也为占位；公开可核验的强自报基线仍是 TabTabTab 2026-12-18 博客引述的 2026-10-23 官方真机评测：**平均成功率 31.6%、平均任务进度 52.1%、19/32 任务至少成功一次**。这是自报参照，不是官方榜单，不能写成「榜首 <30%」。②官方数据与接口仍未变：32 项任务、每任务 10 次、单次 ≤180s、5 类泛化；动作接口含双臂、夹爪、`pivot`/lower-body 与 chunk，`control_space` 二选一 `joint`/`ee`；固定 `action_chunk_size`、chunk 顺序执行且不可中途撤回；无 F/T、触觉、电压/电流/SoC。③对 `unitreerobotics/G1_Dex1_PickOutBatteries` 的 `meta/info.json` 与 first-rows 检查确认：`action.pivot` 是 7 维 `[vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height]`，`action.base_command` 是 4 维 `[vx,vy,angle_z,height]`，`action.lower_body` 是 15 维（双腿 12 + `waist_yaw/roll/pitch`），另有 `action.waist_action_joint` 3 维与 `action.action_torso` 6 维；对 32 任务 first-rows 的扫描与 5 个任务的偏移抽样均见 `vx=vy=angle_z=0`，`height` 约 0.689–0.740，`pivot_4` 多数任务常值为 0.15、`FoldTowel`/`StorePaddle` 为 0；抽检 `FoldTowel` 可见 `pivot_4` 0→0.15、waist pitch 约 0.05→0.13，`OrganizeTools` 可见 `pivot_4` 约 0.109–0.189、waist pitch 约 0.190–0.202，故 `pivot_4` **疑似**与腰部俯仰相关，但语义仍未文档化（R8）。④第三方工程 `palontologist/unibot-muscle-memory`（found34，**非官方、单模型合规性未知**）的 `PROGRESS.md` 提供了可用失败证据：32/32 task bundle、每任务 3 阶段 engram、`T06 ColorArrangement` 真机单任务槽 7 条长 episode 中 2 条 100/100、4 条 60/100、1 条 30/100（最后一条 60/100）；32 任务 supervisor 审计记录 10 任务从未收到 close 命令、3 任务 verified 0 holds、6 任务标定尺度错、9 任务按轨迹百分位切阶段导致异常标签、13 任务 phase-1/2 仍为非视觉盲执行。它暴露的是**失败切片与监控可观测性**问题，不是官方基线。⑤2026 年新证据一致指向「姿态/工作区」与「校准/失败诊断」：HERO 报告腰部使双臂可达体积从 0.248→0.523 m³（约 2.1×），EE 跟踪误差降至 2.44cm；Semantic-3DGS 移动操作工作显示去掉 Base-RL 后长程成功率从 60% 降到 22%，75cm 高度偏移下满系统 75%、无 Base-RL 为 0%；VLAConf 证明 flow-matching VLA 可用两阶段表示级置信度（Coin-Flip + 低容量校准器）做任务成功置信度；VLA-FixBench 说明理想专家反馈可提升 LIBERO +13%、真机 +35%，但过度敏感的诊断会破坏原本成功的执行；ProTracer 把重点从二值失败检测推进到**失败发生时刻/onset 定位**，并用本体信号提供时序精度；PhaseDiag 指出单一成功率不解释「在哪一阶段、如何失败」。⑥成功率以全任务完成为 0/1，进度只是部分分；每任务 10 次时，若 p≈0.3，单任务二项标准误约 14.5pt，32 任务平均（若独立）约 2.6pt，因此后续验收必须带不确定度，不能用 1–2pt 的小波动下强结论。

## 一、三个词，三种接口约束下的翻译

- **移动操作 → 静态基座上的姿态/工作区重配置，而不是导航或盲目开基座。** 数据侧：初段与抽检中 `vx/vy/angle_z` 为 0，`height` 与 `pivot_4`/waist 姿态近似任务相关常量，说明示范主要是「固定底座 + 任务相关静态姿态」；抽检中的 `pivot_4` 与 waist pitch 同向变动又提示姿态并非完全无用，只是现有接口语义未明、数据覆盖有限。文献侧：HERO 的腰部自由度显著扩大可达体积；Semantic-3DGS 移动操作的 reachability-aware base posture 去掉后，长程 60→22%、高度偏移下 75→0%。这些不是 UniBot/G1 的官方证据（HERO 是其他 humanoid，Semantic-3DGS 是四足+单臂、离板 GPU、准静态），但共同指出一个可迁移的原则：**先让工作区可达/可见，再让手臂动作变强**。因此 F1 把 `height/waist/pivot` 当成慢变量：默认 `vx=vy=angle_z=0`，只在任务先验、目标高度/可达性、遮挡与 D1/C1′ 证据支持时，在技能边界做有界姿态切换；若 R8 只确认 `height` 或 `waist` 之一，就只用已确认通道，其余冻结。

- **需求洞察 → 从「功能清单」转向「成功率缺口/失败切片清单」。** 公开基线里成功 31.6% 而进度 52.1%，说明近一半任务进度发生在「已做不少但未成功」的区间；TabTabTab 又报告完成检测准确率从 17% 提到 90%、下一步技能选择 93.7%，而在线 agentic LLM 思考过慢——这表示真正卡住的是「最后一步何时确认、何时恢复」，不是再加一个在线大模型。found34 的审计把问题拆得更细：无 close 信号、零 hold、标定尺度错、百分位切阶段、盲阶段、启发式监控在 supervisor 失效时仍报 100/100，都是「看错失败」而非单纯「能力不够」。PhaseDiag 证明仅看总成功率会掩盖阶段差异；ProTracer 证明失败检测与失败发生时刻定位是两件事；VLA-FixBench 则警示误报干预会把好 trial 改坏。因此 F2 把每个失败切成可操作切片 \(s=(\text{任务},\text{泛化轴},\text{技能阶段},\text{失败类型},\text{发生时刻},\text{预算状态})\)，用**可修复的期望成功率增益 / 成本**排优先级，并输出近失集（near-miss）与误完成集供 F3/E2；它离线运行，不占在线调用、不碰单模型边界。

- **成功率 → 校准的整任务成功置信度 + 最后一步守护，而不是更激进的完成/进度头。** 现有 B1′ 的完成度/进度头主要回答「当前技能完成了吗、进度多少」；但比赛只按整任务成功率与步骤分。VLAConf 说明在 flow-matching 动作模型上，任务成功置信度可以脱离 action-token 概率，在冻结表示上用 step-conditioned Coin-Flip 与低容量校准器学到；VLA-FixBench 与 found34 则共同给出反面教材：未经校准的高召回检测会误判完成、误触发回滚/重试，甚至在 supervisor 失能时「假成功」。因此 F3 把 B1′ 升级为 **B1″**：在同一共享骨干上同时输出整任务成功概率、当前技能完成度、进度与边界概率，并在留出切片上校准；在 chunk 边界用置信区间选择 `continue / verify / retry / recover / stop`。原则是：**只要仍有合理的成功机会且预算可支撑，不因低置信进度而提前保分；只有在成功概率下界很低、或继续尝试会危及已存进度/预算时，才进入保分或停止**。不做在线 VLM、不做 best-of-N、不把外部恢复模型放进关键路径。

## 二、公开证据收敛出的缺口

1. **「移动操作」在桌面赛里被误读。** 现有 VLA 基线与迭代 4 的 E1/E2 仍主要把动作当作手臂/夹爪序列；`height/waist/pivot` 的姿态与工作区变量没有被显式建模，也没有可达性/可见性约束。HERO 与 Semantic-3DGS 证明姿态/站位很值钱，但两者都不能直接搬到 UniBot：前者依赖重型 humanoid 全身控制，后者依赖可移动四足与离板 3DGS 重建，且本赛 API 的底座平移/姿态语义尚未确认。缺口是：**在固定底座、无 F/T、有限 180s 下，如何用可观测的姿态通道扩大可达工作区，并且不破坏稳定性与动作分布。**
2. **「需求洞察」缺少可复核的成功率误差预算。** 目前公开信息停留在总成功率、少数内部消融与第三方工程自述；没有按任务、泛化轴、技能阶段、失败类型、发生时刻分层后，估计「修这一刀能带来多少成功率、要花多少算力/真机次数」。TabTabTab 的 31.6% vs 52.1% 与 found34 的监控 bug 都指向同一事实：很多损失发生在「近失/误完成」而不是「不会做」。缺一个把失败变成可排序研究需求的离线流程。
3. **「成功率」检测器缺少校准与误干预约束。** B1′ 的完成/进度头是未校准的；found34 的 supervisor 在阈值错配下完全失能，启发式监控仍能报 100/100；VLA-FixBench 报告过敏感诊断在真机上可使成功率降到 0（诊断敏感性悖论）。现有长程恢复工作（如上下文感知恢复模型在 100 例上 87.0%、单样本 0.025s；MAGMA-GEN 用反事实重执行验证恢复监督）证明结构化失败恢复有潜力，但它们多依赖在线大模型或额外恢复模型，不符合本赛单模型、180s、chunk 不可撤回的约束。缺口是：**如何在单模型内把成功概率校准到可决策，并在 chunk 边界用验证代替猜测。**
4. **接口与统计约束仍在。** 无 F/T、无电池/SoC、chunk 固定且不可中途撤回、在线只有单模型口径未知、泛化轴和指令改写范围未知；每任务 10 次的统计噪声不容忽视。任何新头/姿态模块都必须证明：不增加在线 p99、不把好 trial 改坏、离线结论不被当作真机证明。

## 三、清单深化与修剪（v5）

| 编号 | 决策 | 本轮变化与一句话职责 |
|---|---|---|
| F1 ★ | 新增·进入 E1/E2/B2′ | 姿态-工作区重配置（Posture-Mobile Workspace）：把 `height/waist/pivot` 当慢变量，用可达性/遮挡证据在技能边界做有界姿态切换；默认基座平移 0 |
| F2 ★ | 新增·离线闭环 | 成功率缺口洞察（Success-Gap Triage）：按失败切片与近失集估计可修复增益/成本/不确定性，排实验优先级；不进入在线关键路径 |
| F3 ★ | 新增·升级 B1′→B1″ | 校准的整任务成功置信度 + 最后一步守护：在同一模型内输出校准成功概率，chunk 边界做 `continue/verify/retry/stop` |
| E1 ★ | 保留·升级 | 技能条件化单模型；条件加入 F1 姿态 token，辅助头采用 B1″ |
| E2 ★ | 保留·升级 | 离线技能计划 + 进度/失败驱动边界恢复；调度 F1 姿态段，采用 F3 的守门与 F2 的失败切片 |
| E3 ◐ | 保留·修剪 | 仅保留 180s/重试/算力预算与 deadline 保护；功率感知服务只在共享后端且 R5/R10 允许时启用；不为节能牺牲成功率 |
| D1 ★ | 保留·升级输入 | 角色/可供性/缺席检测 + 目标高度/可达性证据 → F1 姿态与 F3 postcondition |
| D2 ★ | 保留 | 无 F/T 位置型柔顺包络 → 接触类技能执行 |
| D3 ◐ | 保留·进一步窄化/可删 | 云边慢路默认禁用；仅同 LAN、token 化、可回退且 p99 不差时考虑；不达标即删 |
| C1′ ★ | 保留 | 持久 3D 对象账本 + 冲突门；给 F1/F3 提供目标高度、遮挡、位移与完成证据 |
| B2′ ★ | 保留·扩展 | 运动学接地 + 姿态安全投影（高度/腰部限幅、碰撞/自碰撞、速度约束） |
| C2′ ★ | 保留 | 低延迟反应栈、p99、多端口隔离；合并 E3 的预算/截止保护 |
| B1′→B1″ ★ | 升级 | 原完成/进度/边界头升级为**校准的整任务成功概率** + 完成度/进度/边界；不做在线 best-of-N |
| B3 | 保留·继续修剪 | 背景/干扰物/遮挡增广；为 D1 与技能阶段头造硬负样本 |
| B6 | 重新评估·仅基座候选 | WLA-1.0/FLUX 类动作模型作为初始化对照；不把在线 world-model rollout 放回关键路径 |
| B9 | 保留·升级 | 失败类型 + 失败发生时刻/onset 标签（ProTracer 类证据）；供 F2 排序、E2 恢复、F3 判别 |
| C3 | 保留·合规约束 | 原始帧零留存/默认不出主机；离线教师只落匿名标签/token |
| B5 | 归档·待 R1 | 多 adapter/MoE 是否算单模型未知；E1 先用共享嵌入 |
| B4/B7/B8/B10 | 并入既有项 | 干扰恢复→E2+C1′；快慢系统/时延/chunk→C2′+E3 |

**为什么这样合并：** F1 不是另起一个导航/控制模型，而是把已有动作中的慢姿态变量显式条件化，并把安全边界放进 B2′；F3 不是另加一个在线 VLM，而是把 B1′ 的辅助头校准成可决策的成功概率；F2 完全离线，不影响单模型口径。在线关键路径仍是「E1 一个策略 + B1″ 轻量头 + E2 本地技能/恢复表 + B2′ 安全投影」，不增加外部模型调用。D3/B5 继续归档，E3 不再承担「节能」叙事。

## 四、形式化小件（500–503）

500. **姿态-工作区重配置（F1）**：令慢姿态变量
\[
u_t=(h_t,\theta^{w}_t,\pi^{p}_t)\in\mathcal U_t,
\]
其中 \(h_t\) 为高度、\(\theta^{w}_t\) 为腰/躯干姿态、\(\pi^{p}_t\) 为已核实的 pivot 分量（未核实前视为不可用隐变量）；策略
\[
a_{t:t+T_a}\sim\pi_\theta\!\left(\cdot\mid o_t,\ell,s_k^p,\mathcal M_t,B_t,u_t\right),
\]
只在技能边界按需更新姿态；默认基座平移为零，约束为
\[
\|u_{t+\Delta}-u_t\|\le \Delta_{\max},\quad
\mathrm{Reach}(u_{t+\Delta},\mathcal M_t)\ge m_{\mathrm{reach}},\quad
u_{t+\Delta}\in\mathcal U_{\mathrm{kin}}\cap\mathcal U_{\mathrm{coll}} .
\]
若 R8 只确认高度/腰之一，则其余分量冻结；姿态更新不进入 chunk 内部。

501. **成功率缺口与需求洞察（F2）**：对切片 \(s=(\text{task},\text{gen},\text{phase},\text{failure},\text{onset})\)，记观测成功率 \(p_s\)、失败频率 \(f_s\)、可修复增量上界 \(g_s\)、成本 \(c_s\)。定义近失缺口与置信下界化的洞察分
\[
G=\hat P(\text{progress}\ge\tau)-\hat P(\text{success}),\qquad
\mathrm{IG}_s=\frac{\underline{\Delta \mathrm{SR}}_s}{\hat c_s},
\]
其中 \(\underline{\Delta\mathrm{SR}}_s\) 用分层 Beta/二项收缩与 bootstrap 下界估计。近失集 \(S_{\mathrm{near}}=\{e:\ \text{progress}\ge\tau,\ \text{success}=0\}\) 与误完成集 \(S_{\mathrm{false}}\) 一并输出给 F3/E2。F2 只产生优先级、标签 schema 与数据采集清单，不在线执行。

502. **校准的整任务成功置信度（F3 / B1″）**：共享表示 \(z_t=\phi(o_t,\mathcal M_t,B_t)\) 接轻量头
\[
(\hat y^{\mathrm{succ}}_t,\hat q_t,\hat p_t,\hat b_t)
=h_\psi(z_t),\qquad
\tilde y^{\mathrm{succ}}_t=\operatorname{Cal}_\kappa(\hat y^{\mathrm{succ}}_t,\text{slice}_t),
\]
用带整任务结局的成功/失败 rollout 训练并校准（如低容量温度/等渗/MLP 校准器，任务/切片分层留出），目标包含 Brier/ECE 与成功检测；F3 与 B1′ 的完成/进度/边界头共享骨干。若 R1 要求严格单 checkpoint，则把 Cal 并入同一 checkpoint 的轻量头；不调用任何在线外部模型。

503. **最后一步守护（chunk 边界决策）**：在 chunk 边界、依据校准成功概率的置信区间与预算 \(B_t=(T_{\mathrm{left}},C_{\mathrm{left}},R_{\mathrm{left}},\hat p_t)\)，在
\[
r_t\in\{\text{continue},\text{verify},\text{retry},\text{recover},\text{stop}\}
\]
中选择：
\[
r_t=\arg\max_r\ 
\left[\hat P(\text{success}\mid r,o_t,\mathcal M_t,B_t)-\lambda_t\hat t(r)-\lambda_c\hat c(r)\right],
\]
并加字典序护栏：只要 \(\underline{\hat y}^{\mathrm{succ}}_t\) 仍高于阈值且 \(T_{\mathrm{left}}\ge \hat t_{\mathrm{need}}\)，禁止因进度低而选择 `stop`；置信不确定但验证成本低时优先 `verify`（查 C1′ 对象位置/支撑/夹爪开合/稳定时间），不以单帧缺席判失败；`stop`/保分只在成功概率上界低或继续会危及已存进度/截止时启用。所有决策只在 chunk 边界生效，不中途撤回已发 chunk。

## 五、下轮迭代纪律

- **F1 顺序**：P0 用 32 任务 first-rows 与完整轨迹样本核实 `pivot`/`height`/`waist`/`base_command` 的对应关系，优先完成 R8 技术答疑；若无法确认 `pivot_3/4/5`，只保留 `height` 与 `lower_body` 中已确认的 waist 通道，基座平移置 0。P1 在 4–8 个高/低位、遮挡与接触任务上做姿态先验与可达性分析；P2 训练姿态条件化的 E1 小对照；P3 仅在离线与 R4 单任务 debug 通过后做真机 A/B。若姿态限位/碰撞违规或跨任务回退 >2pt，退回任务先验姿态或零姿态。
- **F2 顺序**：P0 建 32 任务 × 5 泛化轴 × 阶段 × 失败类型 × onset 的切片表；P1 用自有离线日志与公开 third-party 日志（found34 仅作假设来源，不作官方证据）标 100–200 条；P2 输出 top-k 需求与近失/误完成集；P3 只挑 2 个最高期望增益切片进入训练/真机，P4 用同一统计口径复盘。若切片排名在 bootstrap 下不稳定，退回任务级粗排，不追噪音。
- **F3 顺序**：P0 给离线/真机 rollout 打整任务成功、阶段完成与失败 onset 标签；P1 在共享骨干上训练 B1″ 轻量头；P2 任务/切片分层留出做校准与风险-覆盖率评估；P3 离线注入误完成/漏抓/遮挡/提前终止，检验误干预；P4 只在 E2 与单任务 debug 上验证「verify 而非猜」的效果。若 ECE 不达标、误干预 >5% 或不能提升最后一步转化，退回未校准头 + 规则 postcondition，不把花哨置信度上线。
- **E3/D3/B6 纪律**：E3 只做 180s/重试/算力/deadline 与（条件性）多端口 p99 保护，绝不为节能或保部分分提前放弃可成功尝试；D3 默认禁用，同 LAN 试验若 p99/成功率任一变差即删；B6 只比较 WLA-1.0/FLUX 作为基座初始化，不恢复在线世界模型 rollout。
- **统计与验收纪律**：每任务 10 次时必须报告 Wilson/二项区间与至少 2 个 seed（若允许）；32 任务平均的理论噪声约 2.6pt，任何 <2pt 的“提升”先视为不显著；真机 A/B 优先 paired、同场景同任务，不以单任务 debug 的一次视频当结论。所有新组件必须回答：提升整任务成功率，或降低超时/误切换/误完成，且不伤 p99 与合规。

**一句话押注**：最值得押的是 **F1+F3 的组合——在 E1 单模型内加入姿态/工作区 token，并用 B1″ 校准整任务成功率、守住最后一步**；F2 用于决定先修哪类失败切片，E2 是离线计划与边界恢复外壳。

**本轮最大风险（一句话）**：姿态/工作区变换叠加未校准的成功置信度，会在不可撤回 chunk 上触发错误完成判定、过早停止或危险姿态变化，反而把原本可成功的 trial 改坏。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · 迭代 5（移动操作 / 需求洞察 / 成功率）

> 检索日期：2026-12-25。本区整体覆盖上一版产物区，承接迭代 4 的主线（E1 技能条件化单模型、E2 离线技能计划与边界恢复、E3 预算治理、D1/D2/D3 与 C1′/B2′/C2′/B1′→B1″）。本轮新增 **F1 姿态-工作区重配置**、**F2 成功率缺口洞察**、**F3 校准的最后一步守护**。研究结论用于队内方案筛选，**不是**官方规则解释；赛制、得分、排行榜与部署约束以官方后续发布为准。所有链接于 2026-12-25 检索。

## 0.1 一页事实卡

| 项 | 已核实内容 | 来源（2026-12-25 检索） |
|---|---|---|
| 赛事与任务 | UniBot-V1：32 项真实桌面操作任务；每任务 10 次、每次 ≤180s；5 类泛化=位置/干扰物/背景/未见物品/人为干扰 | https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html |
| 排名口径 | 官网称按平均成功率与步骤分综合排序；TabTabTab 称先平均成功率、后部分进度分；精确公式/权重待 R2 | https://unibot.unitree.com/ ；https://tabtabtab.ai/blog/unibot-challenge |
| 榜单状态 | 官方真实榜单未发布：`leaderboard.html` 为 Coming Soon，`leaderboard_data.json` 仍由 `gen_leaderboard.py` 生成并含占位任务 "Open Pill Bottle"（不在 32 项中），`runs.html` 为占位；不能把占位数值当真实排名 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/leaderboard_data.json ；https://unibot.unitree.com/runs.html |
| 公开强自报基线 | TabTabTab 2026-12-18 博客：2026-10-23 官方真机评测平均成功率 **31.6%**、平均任务进度 **52.1%**、19/32 任务至少成功一次；**自报，非正式榜单** | https://tabtabtab.ai/blog/unibot-challenge |
| 数据 | 32,000 episodes / 约 169 小时（官网口径）；HF 数据集为 LeRobot v3.0、4 路 480×640@30fps AV1、Apache-2.0；`G1_Dex1_PickOutBatteries` 有 993 episodes、479,925 frames | https://unibot.unitree.com/challenges.html ；https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PickOutBatteries/raw/main/meta/info.json |
| 观测/动作字段 | `action.pivot` 7 维 `[vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height]`；`action.base_command` 4 维 `[vx,vy,angle_z,height]`；`action.lower_body` 15 维=双腿 12 + `waist_yaw/roll/pitch`；另有 `action.waist_action_joint` 3 维、`action.action_torso` 6 维；无 F/T、触觉、电压/电流/SoC | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PickOutBatteries/raw/main/meta/info.json |
| 示范中的底座/姿态 | 32 任务 first-rows 与 5 个任务偏移抽检见 `vx=vy=angle_z=0`、`base_command` 平移为 0；`height` 约 0.689–0.740；`pivot_4` 多数任务常值 0.15，`FoldTowel`/`StorePaddle` 为 0；`FoldTowel` 某 episode `pivot_4` 0→0.15 且 waist pitch 0.05→0.13；`OrganizeTools` `pivot_4` 0.109–0.189、waist pitch 0.190–0.202；`pivot_3/4/5` 语义未文档化 | HF first-rows（如 https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics/G1_Dex1_PickOutBatteries&config=default&split=train ）；本地 32 任务 first-rows 扫描与偏移抽检（2026-12-25） |
| 提交接口硬约束 | `control_space` 只能 `joint` 或 `ee`；固定 `action_chunk_size`，chunk 顺序执行且不可中途观察/撤回；`meta.token` 每步回报；N 个连续端口可多机/共享后端，须并发安全与逐端口状态隔离；没有 F/T 或电池观测 | https://github.com/unitreerobotics/unibot_submission |
| 官方基座 | `UnifoLM-WLA-1.0-Base`：6B、64 任务、约 2,500 小时真机数据、Apache-2.0；config `action_dim=54`、`action_horizon=30`、4 步去噪、`max_delay=10`（语义未文档化）；文档称单卡 24GB 可微调；action server 仅 Dex1 | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml |
| 单任务 debug | `profile.html` 搜索快照显示有「计分多任务」与「不计分单任务 debug」两种模式；页面动态 JS，具体规则/预约待确认 | https://unibot.unitree.com/profile.html （快照） |
| 规则缺口 | 得分点/权重、模型调用统计、单模型边界、时延与动作统计、隐私/外网、多机/共享后端、离线计划/额外头许可均未完全明确，列 R1–R11 | 见 0.9 |

## 0.2 榜单、成绩与失败证据纠偏

1. **不能写「真实榜首 <30%」**：真实榜单为空，`leaderboard_data.json` 是占位；占位任务 "Open Pill Bottle" 不在 32 项赛题中。当前可公开核验的强自报参照是 TabTabTab 的 31.6%/52.1%，它和 19/32 均非官方榜单。
2. **31.6% 与 52.1% 的差是 20.5pt 的「最后一步缺口」**：这表示大量任务进度已经不错但未整任务成功，不能把进度当成成功。TabTabTab 还报告：下一步技能选择正确率 93.7%，而完成检测初版仅 17%、优化后 90%；在线 agentic LLM 思考过慢，不适合 180s。→ 直接支持 F2 的 near-miss 优先与 F3 的校准/守门。
3. **found34（`palontologist/unibot-muscle-memory`）是非官方、单模型合规性未知的第三方工程**，但它的审计有真实工程参考价值（均为自报）：

| found34 证据（`PROGRESS.md`, 2026-12-22） | 内容 | 对本轮的含义 |
|---|---|---|
| T06 ColorArrangement 真机单任务槽 7 条长 episode | 100/100 两次、60/100 四次、30/100 一次；最后一条 60/100 | 「能拿满分」与「稳定拿满分」之间有巨大近失区间；只看最好一次会高估 |
| 32 任务 supervisor 审计 | 10 任务从未看到 close 命令；3 任务 verified 0 holds；6 任务夹爪标定尺度错；9 任务按轨迹百分位切阶段；13 任务 phase-1/2 非视觉盲执行 | 失败切片必须包含「信号缺失/误标定/阶段错标/监控失能」，不能只按任务名归因 |
| supervisor 失效但仍报 100/100 | `close_cmd_max=0.5` 小于策略夹爪命令 1.15–4.75，`CONTACT_VERIFIED` 从不触发；初版启发式仍给出满分 | 未校准的完成/成功判定会制造「假成功」；F3 必须先校准，并保留独立 postcondition |
| 31 episodes 真机飞行数据 | HF `palontologist/found34-unibot-live-flights`：约 3.5k steps、阶段/子目标 | 可用于假设生成和近失挖掘；不能替代官方基线，也不能直接证明泛化 |

来源：https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md ；https://huggingface.co/palontologist/found34-muscle-memory ；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights

4. **2026 年新证据的可用部分与不可外推部分**：

| 工作 | 关键结果 | 本轮怎么用 | 不能怎样用 |
|---|---|---|---|
| VLAConf（arXiv:2605.29605） | flow-matching VLA 的两阶段表示级置信度：step-conditioned Coin-Flip 学无校准成功支持分数，低容量校准器映射到 task-success 概率；LIBERO 与真机选择性求助有效 | 支撑 B1″ 用冻结共享特征 + 轻量头/校准器，不依赖 action-token 概率 | 不是 UniBot 32 任务结果；校准器必须在我们的切片上重训/复核 |
| VLA-FixBench（PMLR v306, 2026） | 故障诊断数据集与 FaultEval；理想专家反馈上界使 LIBERO +13%、真机 +35%；检索摘录还报告过度敏感诊断的高误报可使真机成功率降到 0（检索摘录，待全文复核） | 支撑 F2 的失败类型/阶段/时间标注；警示 F3 误干预会把好 trial 改坏 | VLM 在线诊断不能直接进 180s；理想上界不是可实现增益 |
| ProTracer（arXiv:2609.21369） | 用视觉 VLM + 本体信号的训练-free 失败分析；强调失败检测与失败发生时刻（onset）定位不同，本体信号提供时间精度 | 支撑 B9 增加 onset 标签、F2 按发生时刻切片、F3 需做时序确认 | 它是 VLM 诊断，不是单模型内在线 head；数字来自其基准设置 |
| PhaseDiag（arXiv:2612.08042） | 仅看总成功率不能解释「在哪一阶段、如何失败」，需阶段化诊断 | F2 的切片必须显式含技能阶段 | 只在 robosuite Lift/Stack 上做，不证明 32 真机任务规律 |
| Context-Aware Failure Recovery（arXiv:2612.06597） | 100 例恢复评估 87.0% 准确、单样本 0.025s；真实移动操作臂跨 3 任务、含多层配送恢复 | 支撑 E2/B9 的结构化失败上下文与恢复标签；说明专用恢复头可很快 | 依赖在线 VLM 规划器/额外恢复模型；不能直接用于单模型/在线关键路径 |
| MAGMA-GEN（arXiv:2609.20056） | 用反事实重执行验证恢复监督，把模糊失败转为监督；CoRL 2026，交互长程任务上优于蒸馏/轨迹修复基线 | 支撑 E2 的离线恢复标签验证方法（只把验证通过的动作当标签） | 不是实机 32 任务，也不是在线推理收益 |
| HERO（arXiv:2602.16705） | humanoid 腰部使双臂可达体积 0.248→0.523 m³（≈2.1×）、单臂 0.166→0.426 m³；EE tracking error 2.44cm，优于最强先前的 5.5× | 支撑 F1 的「腰/姿态扩展工作区」而非导航；支持姿态 token 与安全可达性 | 其他 humanoid/全身控制与仿真训练，不是 G1 接口；本赛无 F/T 与完整全身力矩 |
| Semantic 3DGS Mobile Manipulation（arXiv:2608.10756） | Go2+6DoF 臂、四视角局部语义 3DGS、reachability-aware base posture；长程 60% vs PointVLA 40%/DexVLA 28%；去 Base-RL 降至 22%；75cm 高度偏移满系统 75%、去 Base-RL 0% | 支撑「站位/姿态先于抓取」与目标高度/可达性条件化 | 四足移动底盘、离板 GPU、准静态、3DGS 重建 3.7s 级开销；不能直接搬到桌面 180s 单模型 |

## 0.3 三个灵感词的落地定义

| 灵感词 | 不做什么 | 本轮做什么 | 接口/规则依据 |
|---|---|---|---|
| 移动操作 | 不假装 32 项是移动导航；不默认信任 `vx/vy/angle_z` 或 `pivot_3/4/5` 语义；不做全身动态平衡 | F1：把 `height/waist/pivot` 作为慢姿态变量，按任务先验、目标高度、可达性、遮挡做有界工作区重配置；基座平移默认 0；必要时才考虑小范围、可验证的底座动作 | first-rows/偏移抽检平移为 0；`lower_body` 含 waist 3 轴；R8 未确认 pivot 语义；HERO/Semantic-3DGS 提供姿态收益的间接证据 |
| 需求洞察 | 不把「多训一点」或「再加一个模块」当需求；不用未经验证的第三方数字替代官方基线 | F2：把失败切成任务×泛化轴×阶段×类型×onset×预算的切片；用可修复成功率增益/成本与 bootstrap 下界排序；产出 near-miss/误完成集与数据采集清单 | TabTabTab 31.6 vs 52.1、完成检测 17→90%；found34 审计；PhaseDiag；ProTracer |
| 成功率 | 不只优化进度/完成准确率；不做未校准的高召回误完成检测；不提前放弃可成功的尝试 | F3/B1″：共享骨干输出经校准的整任务成功概率 + 完成度/进度/边界；chunk 边界用置信区间在 continue/verify/retry/recover/stop 中选择；优先验证而非猜 | VLAConf 两阶段置信度；VLA-FixBench 误报危害；无 F/T/电池；固定 chunk；10 次/任务噪声 |

## 0.4 v5 决策总表

| ID | 决策 | 一句话 | 主要依据 |
|---|---|---|---|
| F1 ★ | 新增·进入 E1/E2/B2′ | 姿态-工作区重配置：用已确认的姿态慢变量与可达性/遮挡证据提升可达性；默认基座平移 0 | first-rows 平移 0；waist/height 字段；HERO 腰部 2.1×；Semantic-3DGS Base-RL 60→22% |
| F2 ★ | 新增·离线闭环 | 成功率缺口洞察：失败切片+near-miss 的期望增益排序；不进入在线路径 | 31.6 vs 52.1；found34 审计；PhaseDiag/ProTracer；VLA-FixBench |
| F3 ★ | 新增·升级 B1′→B1″ | 校准整任务成功概率 + 最后一步守护；chunk 边界 verify/retry/stop | VLAConf；VLA-FixBench；completion 17→90；found34 假成功 |
| E1 ★ | 保留·升级 | 技能条件化单模型；条件加入姿态 token，头采用 B1″ | 迭代 4 主线；单模型边界；WLA-1.0 可微调 |
| E2 ★ | 保留·升级 | 离线技能计划 + 进度/失败驱动恢复；调度 F1 姿态、用 F3 守门与 F2 切片 | RePlan-VLA；TabTabTab 完成检测瓶颈；Context-Aware Recovery/MAGMA-GEN |
| E3 ◐ | 保留·修剪 | 只做 180s/重试/算力预算与 deadline 保护；功率治理仅共享后端条件启用 | 无 SOC；成功率优先；多端口 p99 未明 |
| D1 ★ | 保留·升级输入 | 角色/可供性/缺席 + 目标高度/可达性证据 | 透明/反光/未见物体；为 F1 与 F3 提供条件 |
| D2 ★ | 保留 | 无 F/T 位置型柔顺包络 | 接触类技能仍需执行底座 |
| D3 ◐ | 保留·进一步窄化/可删 | 云边慢路默认禁；仅同 LAN、token 化、p99 不变差时考虑 | 400ms 延迟曾使 96→24%；GS-WAN |
| C1′ ★ | 保留 | 持久 3D 对象账本 + 冲突门 | 为 F1 提供高度/遮挡，为 F3 提供 postcondition |
| B2′ ★ | 保留·扩展 | 运动学接地 + 姿态安全投影（限幅/碰撞/自碰撞） | `ee/joint`、chunk 不可撤回；F1 需要安全壳 |
| C2′ ★ | 保留 | 反应栈、p99、多端口隔离；合并 E3 预算/截止 | 180s；N 端口共享后端 |
| B1′→B1″ ★ | 升级 | 完成/进度头升级为校准整任务成功概率 + 完成度/进度/边界 | VLAConf；VLA-FixBench；found34 假成功 |
| B3 | 保留·修剪 | 背景/遮挡/干扰物增广，为 D1/阶段/成功头造硬负样本 | 5 类泛化；不做高保真全场景合成 |
| B6 | 仅基座候选 | WLA-1.0/FLUX 初始化对照；不在线 world-model rollout | WLA-1.0 发布；TabTabTab FLUX |
| B9 | 保留·升级 | 失败类型 + onset 时间标签；供 F2/E2/F3 | ProTracer；Context-Aware Recovery |
| C3 | 保留 | 原始帧零留存；离线教师只落匿名标签 | 隐私/规则未明 |
| B5 | 归档·待 R1 | 多 adapter/MoE 是否算单模型未知；用共享嵌入 | 单模型边界未定 |
| B4/B7/B8/B10 | 并入 | 干扰恢复→E2+C1′；快慢/时延/chunk→C2′+E3 | 固定 chunk |

## 0.5 工作包细化

### F1 ★ 姿态-工作区重配置（Posture-Mobile Workspace, PMW）

- **动机与差异**：迭代 4 的 E1/E2 主要处理技能条件化与边界恢复，动作仍主要是手臂/夹爪；桌面任务中「手够不到、视线被挡、姿态不合适」导致的失败没有被显式建模。本赛没有台面外导航，示范初段平移为 0，但 G1 有 height、waist yaw/roll/pitch 等姿态通道，且 `pivot_4` 与 waist pitch 的抽检同向变化提示姿态与工作区/视角有关。HERO 报告腰部自由度使双臂可达体积约 2.1×，EE 跟踪误差 2.44cm；Semantic-3DGS 移动操作显示去 Base-RL 后长程成功率 60→22%、75cm 高度变化下 75→0%。F1 把「移动操作」翻译成**固定底座下的准静态姿态工作区重配置**，而不是导航或新控制栈。
- **数据与不确定性**：
  - 已确认字段：`action.pivot`、`action.base_command`、`action.lower_body`（含 `waist_yaw/roll/pitch`）、`action.waist_action_joint`、`action.action_torso`、`action.left/right_arm`、夹爪。
  - 已观察：32 任务 first-rows 平移为 0；`height` 约 0.689–0.740；`pivot_4` 多数任务常值 0.15；`FoldTowel`/`StorePaddle` 为 0；抽检 `FoldTowel` 有 `pivot_4` 与 waist pitch 同向变化。**语义未文档化**，不能把 `pivot_4` 直接等同于 waist pitch，也不能把 `height` 的数值直接映射为目标高度而不做 R8/运动学核验。
  - `pivot_3/4/5` 的 `pivot_3`、`pivot_5` 在目前抽检中为 0，可能未使用或为保留槽位；先按「不可用」处理。
- **方法**：
  1. **慢变量分解**：将 `u_t=(h_t, θ^w_t, π^p_t)` 在技能边界更新，动作 chunk 内部允许手臂/夹爪细动，但不把大姿态跳变塞进不可撤回 chunk。若 R8 只确认 `height`，则 `u_t` 退化为高度；若 waist 可通过 `lower_body` 控制，则启用腰 yaw/roll/pitch；其余冻结。
  2. **任务先验**：从示范统计每个任务/技能前的高度与腰姿态分布，形成任务先验与范围；对未见物体/干扰物只按目标相对高度与可达性调整，不按任务 ID 硬编码。D1/C1′ 提供目标高度、可见度、遮挡与位置；E2 的技能计划在相应阶段调用姿态。
  3. **可达性/安全壳**：用官方运动学/URDF（如 `uni_calib`，需 R8 核实）计算手臂可达域与碰撞/自碰撞近似；动作经 B2′ 投影到限位/速度/碰撞安全集合；保守地限制 `|Δh|, |Δθ^w|` 与每任务累计变化。
  4. **条件化策略**：E1 的输入 `s_k^p` 之外增加姿态 token `e(u_t)`；若完整重训资源不足，先在离线 WLA-1.0/ER-1 特征或轻量 LoRA 上做 5–8 任务 PoC；如果显式输出姿态会破坏动作分布，就回退到任务先验/规则姿态，不强行加入。
  5. **平移策略**：默认 `vx=vy=angle_z=0`；只有在 R8 验证了底座平移接口、且目标超出手臂+腰可达域时，才考虑极短、低速、开环限幅的底座动作；无里程计/IMU 时不在线闭环导航。
- **落地步骤**：
  - P0：对 32 任务 first-rows/完整轨迹做 `height/waist/pivot` 与任务成功/失败的相关统计；提交 R8 问题单，优先确认 `action.pivot` 各维在提交 API 中的映射与 `pivot_3/4/5` 语义。
  - P1：在 4–8 个代表任务（高/低目标、遮挡、接触、长程各至少 1）建立姿态-可达性分析，验证 `height/waist` 对可达域/遮挡的实际影响；确认没有明显底座平移收益。
  - P2：训练带姿态 token 的 E1 小对照 vs 无姿态/冻结姿态基线；等数据、等算力、等去噪步数。
  - P3：接 E2 离线计划回放，检查姿态切换是否在技能边界、是否造成分布外动作。
  - P4：R4 单任务 debug 通过后做 2–4 任务真机 A/B，记录姿态限位/碰撞/动作统计/p99/成功率。
- **可行性/资源**：姿态变量维度低，统计先验和规则/安全投影几乎零 GPU；主要成本是 E1 微调与真机 A/B。若只做先验/规则姿态，几乎不增加训练；若做姿态 token，和 E1 训练的增量相对小。
- **风险与止损**：`pivot` 语义误读、任务先验过拟合、腰/高度变化造成重心/碰撞或相机视角漂移、姿态 token 引起动作分布偏移、直接预测姿态在 chunk 内不可撤回。**止损**：若 R8 无法确认某通道，冻结该通道；若离线回放或真机 A/B 出现姿态相关限位/碰撞违规或跨任务成功率回退 >2pt，退回零姿态/任务先验静态姿态，只保留离线分析。
- **准入判据**：在 4–8 个 dev 任务上，姿态条件化相对无姿态基线等算力平均成功率 +≥2pt，或在高/低位/遮挡子集上 +≥5pt，且无 >2pt 跨任务回退；碰撞/限位违规不高于基线；p99 不升；不能证明时只作为任务先验姿态库，不进入在线学习。

### F2 ★ 成功率缺口洞察与失败切片编排（Success-Gap Triage, SGT）

- **动机与差异**：公开基线 31.6% 成功率/52.1% 进度、完成检测 17→90%、found34 审计与 PhaseDiag 都表明：失败不是均匀分布，很多损失来自「近失」「误完成」「阶段错标」「信号缺失」；继续增加一个通用模块可能只改 DNS 不改成功率。F2 将「需求洞察」落成可复核的离线流程：**用有限证据估计哪一刀最能增加整任务成功率，并明确不确定性**。
- **核心定义**：
  - 切片 \(s=(t,g,\phi,k,\tau,b)\)：任务、泛化轴（位置/干扰物/背景/未见物品/人为干扰）、技能阶段、失败类型（未抓/滑脱/对位失败/放置未验证/遮挡/预算耗尽/误完成/信号缺失/标定错/阶段错标等）、失败 onset 时段、预算状态。
  - 证据来源：自有离线日志/仿真注入、公开演示数据统计、found34 公开日志（仅作假设，不作官方证据）、TabTabTab 等公开自报；每条记录保留来源/许可证/是否官方。
  - 指标：切片样本数、当前条件成功率、失败频率、可修复增益上界（由小规模干预或专家标注估）、单位成本（GPU 小时/真机 trial）、近失率、误完成率；用 Beta/分层收缩与 bootstrap 得到 \(\mathrm{IG}_s\) 的下界。
  - 输出：Top-k 需求清单（先修哪类切片）、数据采集/标注清单、失败类型与 onset schema（交 B9）、near-miss/误完成集（交 F3）、特征/组件 kill list（交 E1/E2）。
- **误差预算与统计**：
  - 每任务 10 次，单任务成功率 \(\hat p\) 在 p≈0.3 时二项 SE≈14.5pt；32 任务平均若独立 SE≈2.6pt；切片更小，必须收缩与报告区间。不能把一次 100/100 或一次 +1pt 当结论。
  - 近失定义应分档：进度阈值 \(\tau\)、离最终 postcondition 还差哪个对象/阶段、是否因误完成/提前停止而未成功；避免把「阶段预测错」误归因于能力。
- **落地步骤**：
  - P0：建 32 任务切片表与失败类型/onset 标签规范；记录三轴来源（官方/公开 third-party/自有）。
  - P1：抽 100–200 条离线/公开轨迹做失败标注，先人工抽审，再评估自动事件标签与 ER-1/WLA 离线教师（只产标签）。
  - P2：计算 \(\mathrm{IG}_s\) 与 bootstrap 排名；输出 top-3 需求；与团队当前路线对照，砍掉低期望增益项。
  - P3：把 top-2 需求分别映射到 F1/F3/E1/E2 的最小实验；P4 用相同统计口径复盘，决定保留/停止。
- **可行性/资源**：纯离线分析，几乎无 GPU；主要成本是标注与实验纪律。若公开日志许可证/接口不明，只用于生成假设，不入训练。
- **风险与止损**：10 次/任务的噪声、第三方自报偏差、found34 代表性问题、把相关性当因果、标签定义漂移、过度拟合少量切片。**止损**：若 top-k 切片在 bootstrap/换任务集下不稳定，退回任务级粗排；若某需求两轮小实验无 ≥5pt 切片增益或造成跨任务回退，停止该需求。
- **准入判据**：top-3 切片排序在 bootstrap 或留一任务下稳定；至少 2 个被选切片在对应小实验上达到 +≥5pt 切片成功率（或总成功率 +≥2pt）且无跨任务回退；所有结论可追溯到标签与样本数。

### F3 ★ 校准的最后一步守护（Calibrated Finish-line Guard, CFG / B1″）

- **动机与差异**：B1′ 的完成度/进度头解决「做到哪」，但没有校准「能否最终成功」；found34 在 supervisor 失能时仍报 100/100，VLA-FixBench 显示过度敏感的 VLM 诊断可把真机成功率降到 0（检索摘录），TabTabTab 的完成检测从 17%→90% 才可用。故 F3 把目标从「检测完成」升级为「校准的成功概率 + 有约束的最后一步决策」：用验证替代猜测，只有有把握时才提交完成/切换，置信不足时做低成本 verify，而不是盲目重试或回滚。
- **方法**：
  1. **共同表示与头**：在 E1 共享视觉语言/动作表示上接轻量辅助头，输出 \((\hat y^{\mathrm{succ}},\hat q,\hat p,\hat b)\)；其中 \(\hat y^{\mathrm{succ}}\) 为整任务成功概率，\(\hat q\) 为当前技能完成度，\(\hat p\) 为任务进度，\(\hat b\) 为技能边界/越界概率。输入可含 C1′ 对象状态、B_t 预算、D1 角色/可见度、夹爪开合/指令差（D2 代理）。
  2. **训练与校准**：用离线/真机 rollout 的整任务 0/1 结局训练成功头；类别不平衡用重采样/加权/焦点损失，但校准用原始分布和分层留出。可在冻结特征上用 VLAConf 式 step-conditioned 打分 + 低容量校准器；如果 R1 严格单 checkpoint，校准器并入模型内部。校准按任务/泛化轴/切片评估 ECE/Brier，不只报 AUROC。
  3. **最后一步规则**：chunk 边界根据校准概率下界/上界与预算（E3）选择 `continue/verify/retry/recover/stop`。`verify` 使用 C1′（对象位移/支撑/可见度）、D1（缺席/角色）、D2（接触相代理）、夹爪状态与短时稳定窗口；`stop` 只在成功概率上界低或继续会危及已存进度/截止时使用；`retry/recover` 只在剩余时间足够且期望成功高于成本时；不做 chunk 内回滚。
  4. **误干预护栏**：在离线重放中注入「本来会成功」的轨迹，测 false intervention；若验证/恢复动作会打断成功轨迹，就降低触发频率/提高阈值，宁可继续也不打断。
- **落地步骤**：P0 给 rollout 打整任务/阶段/onset 标签，建 near-miss/误完成集；P1 训练 B1″ 头并对齐 E1/E2；P2 分层校准与风险-覆盖率曲线；P3 在离线回放/仿真注入中测误干预、误完成、漏抓后是否提前停；P4 R4 单任务 debug 验证 `verify` 是否提高 near-miss 转化；P5 进入 2–4 任务真机 A/B。
- **可行性/资源**：轻量 MLP/GRU/Transformer 头，在线开销目标 ≤5ms/chunk；训练需要成功/失败混合的 rollout 标签，可离线由 E1/E2 回放与单任务 debug 产生；比新增一个在线 VLM 便宜得多。
- **风险与止损**：成功样本稀少、任务/泛化切片校准漂移、成功头过拟合任务 ID、过度保守导致漏做/提前 stop、过度敏感造成误干预、found34 类型假成功、与 E2 恢复循环互相触发。**止损**：ECE >0.05 或 Brier 未优于进度/完成基线、误干预 >5%、真机跨任务回退 >2pt 时，停用校准成功头，只保留 B1′ 的完成/进度 + 规则 postcondition；所有阈值只用校准下界，不裸用 softmax。
- **准入判据**：分层留出 ECE ≤0.05（初始目标）、AUROC ≥0.85、Brier 优于无校准/仅完成度基线；离线误干预 ≤5%；在 2–4 个真机任务的 A/B 中不降成功率，且 near-miss→success 转化 +≥5pt（或平均成功率 +≥2pt）。

### 其余保留项（压缩版，承接迭代 4）

- **E1 ★ 技能条件化单模型**：保留共享技能嵌入 + 自动阶段标签 + 辅助头。本轮升级：输入可加 F1 姿态 token；辅助头采用 B1″（成功概率/完成度/进度/边界）。单 checkpoint、共享骨干；等数据/等算力/等去噪步数与整任务基线比较。止损：等算力无 ≥2pt 增益或 >2pt 回退则删技能/姿态条件化，只保留 D1/D2/E2。
- **E2 ★ 离线技能计划 + 边界恢复**：保留离线技能序列/前置后置/恢复表；只在 chunk 边界执行；本轮把 F1 的姿态段纳入计划，用 F3 守门与 F2 的切片优先恢复。不调用在线 VLM/LLM；若 R1/R11 不允许显式计划，则压缩为单模型内部技能 token/提示。
- **E3 ◐ 180s/重试/算力预算**：精确记录剩余时间、重试次数、推理精度/去噪步数与已存进度；成功优先、进度兜底；不允许为节能或保进度提前放弃可成功尝试。功率/并发治理只在 N 端口共享后端且 R5/R10 允许、p99/成功率不劣化时启用；默认不做。
- **D1 ★ 角色/可供性/缺席检测**：ER-1/WLA/ER-Flow 离线教师生成角色/部件/2D/3D 框/缺席伪标签；自动事件标签来自夹爪/对象随动/相位；训练轻量检测头或辅助头。输出给 F1 的目标高度/可达性、E1 的前置条件、F3 的 postcondition。止损：角色 F1 <0.7、缺席召回 <0.75、在线 >30ms 则只保留离线标签与任务先验。
- **D2 ★ 位置型柔顺包络**：继续用本体残差、夹爪指令-开度差、速度突变、对象位移做接触相代理；chunk 内预置降速/微搜索/夹爪斜坡，chunk 边界沿轴退让或重抓；不宣称力控。为 F3 提供「接触可信度」特征，为 E2 提供接触失败标签。
- **D3 ◐ 云边慢路**：默认全本地；仅同 LAN、报文 token 化、TTL 过期丢弃、本地可回退、p99 不升且 R10 允许时考虑；GS-WAN 的 400ms 延迟 96→24% 与 chunk 不可撤回叠加，使公网/远程逐 chunk 调用风险过高。不达标即删，不列为独立创新。
- **C1′ ★ 持久对象账本**：角色槽 + 3D/2.5D 均值/协方差 + 可见度/缺席证据 + 目标高度/支撑状态；遮挡不判完成，跨相机/本体冲突时下一 chunk 安全重观察；为 F1/F3 提供对象证据。
- **B2′ ★ 运动学接地 + 姿态安全投影**：`ee` 或 `joint` 目标经 IK/腰部零空间/限位/速度/碰撞/自碰撞投影；F1 的姿态变化先过安全壳再进 chunk；输出固定 \(T_a\) 的安全动作。
- **C2′ ★ 低延迟反应栈**：观测裁剪、分辨率/叠帧预算、TensorRT/量化、缓存、多端口隔离；记录 p50/p95/p99、队列、重试、超时；合并 E3 的截止/预算保护。
- **B3**：背景/遮挡/干扰物/光照/位置增广，为 D1/阶段/成功头造硬负样本与误完成样本；不做高保真全场景合成。
- **B6**：仅把 WLA-1.0/FLUX 类作为基座/初始化候选做对照；不做在线 world-model rollout。
- **B9**：只存事件级符号标签：失败类型、阶段、onset、是否误完成、是否由姿态/可达性/接触/预算造成；不存原始帧；供 F2/F3/E2。
- **C3**：原始帧零留存/默认不外传；离线教师只留匿名标签/token；多端口 reset 清状态。
- **B5**：多 adapter/MoE 合规未知，归档；E1 用共享嵌入，不做 per-task adapter。

## 0.6 形式化补充（500–503）

**500 · 姿态-工作区重配置（F1）**
\[
u_t=(h_t,\theta^{w}_t,\pi^{p}_t)\in\mathcal U_t,\qquad
a_{t:t+T_a}\sim\pi_\theta(\cdot\mid o_t,\ell,s_k^p,\mathcal M_t,B_t,u_t),
\]
只在技能边界更新姿态，默认基座平移 0；约束
\[
\|u_{t+\Delta}-u_t\|\le\Delta_{\max},\quad
\mathrm{Reach}(u_{t+\Delta},\mathcal M_t)\ge m_{\mathrm{reach}},\quad
u_{t+\Delta}\in\mathcal U_{\mathrm{kin}}\cap\mathcal U_{\mathrm{coll}}.
\]
未在 R8 核实的通道冻结；若只有 height 可用，\(\mathcal U_t\) 为高度区间。

**501 · 成功率缺口与需求洞察（F2）**
\[
G=\hat P(\text{progress}\ge\tau)-\hat P(\text{success}),\qquad
\mathrm{IG}_s=\frac{\underline{\Delta\mathrm{SR}}_s}{\hat c_s},
\]
其中 \(s=(\text{task},\text{gen},\text{phase},\text{failure},\text{onset},\text{budget})\)，\(\underline{\Delta\mathrm{SR}}_s\) 为分层收缩/bootstrap 的置信下界；near-miss 集与误完成集交 F3/E2。F2 仅离线。

**502 · 校准整任务成功置信度（F3 / B1″）**
\[
z_t=\phi(o_t,\mathcal M_t,B_t),\qquad
(\hat y^{\mathrm{succ}}_t,\hat q_t,\hat p_t,\hat b_t)=h_\psi(z_t),
\]
\[
\tilde y^{\mathrm{succ}}_t=\operatorname{Cal}_\kappa(\hat y^{\mathrm{succ}}_t,\text{slice}_t),
\]
用带整任务 0/1 结局的 rollouts 训练；校准器按任务/切片分层留出，指标为 Brier/ECE；若单 checkpoint 规则要求，校准器并入同一模型。

**503 · 最后一步守护**
\[
r_t=\arg\max_{r\in\{\text{continue},\text{verify},\text{retry},\text{recover},\text{stop}\}}
\left[\hat P(\text{success}\mid r,o_t,\mathcal M_t,B_t)-\lambda_t\hat t(r)-\lambda_c\hat c(r)\right].
\]
护栏：若 \(\underline{\hat y}^{\mathrm{succ}}_t\) 高于阈值且 \(T_{\mathrm{left}}\ge\hat t_{\mathrm{need}}\)，不得因进度低而 `stop`；不确定且验证便宜时优先 `verify`；只使用 C1′/D1/D2/夹爪/稳定窗口证据，不用单帧缺席判失败；决策只在 chunk 边界生效。

## 0.7 实验设计与验收（初始阈值，待 R5/R8 校准）

| 编号 | 验证问题 | 设计 | 通过线（初始） | 失败剪枝 |
|---|---|---|---|---|
| V1 | `pivot/height/waist` 到底能控什么 | 32 任务 first-rows + 完整轨迹抽样；R8 技术答疑；检查 `action.pivot` vs `lower_body`/`waist_action_joint`/`action_torso` 对应；统计平移是否为 0 | 至少确认一个姿态慢变量（优先 height/waist）；无不一致/无危险映射 | 只保留 height 或 waist 之一；其余冻结；若姿态通道不可验证则 F1 退化为任务先验/不做在线 |
| V2 | F1 姿态 token 是否提升工作区成功率 | 4–8 任务（高/低、遮挡、接触、长程各≥1）；等数据/算力/去噪，离线回放 + R4 真机 A/B；对照无姿态/静态姿态 | 平均成功率 +≥2pt，或目标子集 +≥5pt；无 >2pt 跨任务回退；碰撞/限位违规不升；p99 不升 | 退回零姿态/任务先验静态姿态；只留离线姿态分析 |
| V3 | F2 切片是否比粗颗粒更有用 | 100–200 条轨迹标注；切片 bootstrap 稳定性；top-k 需求映射到最小实验 | top-3 排序稳定；所选切片至少 2 个在对应小实验 +≥5pt（或总 +≥2pt） | 退回任务级粗排；停止低增益需求 |
| V4 | B1″ 是否校准且不误干预 | 分层留出离线/真机 rollouts；ECE/Brier/AUROC；注入本来成功轨迹测 false intervention；离线 near-miss | ECE ≤0.05、AUROC ≥0.85、Brier 优于进度/完成基线；误干预 ≤5% | 停用成功头校准，仅保留 B1′ + 规则 postcondition |
| V5 | F1+F3 接入 E1/E2 真机增益 | 2–4 任务、A/B、record success/progress/timeout/p99/动作统计/误完成 | 2 任务 +≥5pt 或 1 任务 +≥10pt；near-miss→success +≥5pt；无跨任务回退；p99 不升 | 只保留 E1/E2/D1/D2 基础；F1/F3 只留离线 |
| V6 | E3/D3/功率治理是否值得 | 180s 重放；N=1/3/8 mock 服务；比较 d/重试上限/功率帽；仅 R5/R10 允许时 | 超时/吞吐改善且成功率不降、p99 不劣化 | 只保留 180s 截止保护；删除功率治理/云边慢路 |
| V7 | 合规与单模型 | 模型调用图、checkpoint、离线教师、日志、原始帧、端口隔离、外网 | 在线单模型/自有头；无外部 VLM；原始帧 0 留存；逐端口隔离 | 不合规组件停用；F2 仍离线；E2 计划压缩为内部提示/token |

观测提示：V1/V3/V4/V6 可完全离线或 mock；V2/V5 依赖 R4 单任务 debug 与之后真机；任何离线结论不得当作真机成功率证明。统计上：10 次/任务的单任务成功率标准误约 14.5pt（p≈0.3），32 任务平均约 2.6pt（独立近似），因此 V2/V5 阈值需配合区间与多 seed，不把 <2pt 的噪声当收益。

## 0.8 风险与止损汇总

- **最大风险**：姿态/工作区重配置叠加未校准成功置信度，会在不可撤回 chunk 上触发错误完成判定、过早停止、误恢复或危险姿态变化，把原本可成功的 trial 改坏。缓解：F1 只用已确认姿态通道 + B2′ 安全壳 + 技能边界更新；F3 必须校准并测误干预；found34/VLA-FixBench 的假成功/误干预案例作为硬负样本；任何 >2pt 回退或 >5% 误干预立即回退。
- **统计/证据风险**：每任务 10 次、切片样本少、found34 非官方且自报、TabTabTab 亦自报；公开证据可能混杂步数/任务集/基座。缓解：分层收缩、bootstrap 区间、来源标注、只用公开日志生成假设；等算力/等数据对照。
- **数据与域风险**：`pivot_3/4/5` 语义未明，`height` 数值映射未校验，完整轨迹与 first-rows 可能不同；未见物体/干扰物/人为干扰下姿态先验可能失效。缓解：R8 答疑、完整轨迹统计、冻结未核实通道、优先 D1/C1′ 证据。
- **规则风险**：单模型边界（额外头/校准器/离线计划/教师）、隐私与多端口规则未知。缓解：在线只用共享模型+轻量头+本地规则；F2 与教师离线；R1 要求时把校准器/计划压缩进单 checkpoint/内部 token。
- **服务/资源风险**：多端口 p99、GPU 功率/热、180s 截止、chunk 不可撤回；D3/功率治理默认关；E3 仅做保成功预算。真机资源稀缺，先离线/单任务 debug 后 A/B。

## 0.9 信息缺口（R1–R11）

| 编号 | 未知项 | 为什么影响本轮方案 | 取证方式 |
|---|---|---|---|
| R1 | 单模型边界：在线是否允许多 checkpoint/额外检测/成功校准头、离线教师、离线计划模板；校准器/技能 token 是否算额外模型 | 决定 F3 校准器能否独立、F1/F3 是否必须塞进同一 checkpoint、E2 计划如何存在 | 规则原文+官方书面答复 |
| R2 | 官方得分点/权重：成功率、步骤分/进度、5 类泛化如何计算；10 次/任务是否固定；最后一步/误完成如何计 | 决定 F2 目标与 F3 的 stop/verify 阈值、V5 验收 | 登录后的评测细则/FAQ |
| R3 | 模型/数据许可：WLA-1.0/ER-1/WLA/ER-Flow 预训练权重、额外真机数据、教师产物能否入库 | 决定 E1/F1 基座、D1 教师与训练数据范围 | HF 模型卡/LICENSE+官方咨询 |
| R4 | 单任务不计分 debug：是否存在、次数/频率、是否给视频/反馈、能否重测、N 端口数 | 决定 F1/F3 真机 A/B 与迭代速度 | 官方平台/通知 |
| R5 | 时延/动作统计/功率：记录哪些阈值、微搜索/姿态调整/verify 是否判异常、是否限制并发/GPU 功率 | 决定 F1/F3 在线预算与 E3 功率治理价值 | README 更新+官方 FAQ |
| R6 | 泛化定义与未见物品/指令范围：32 任务是否固定指令、是否可能新任务/新语言、5 类泛化精确定义 | 决定 F1 姿态先验/F2 切片覆盖/是否需通用 fallback | 官方手册/数据集卡 |
| R7 | 正式排行榜与头部成绩公开时间 | 决定真实竞品基线；当前只有 TabTabTab 自报 31.6% | leaderboard 页面/公告 |
| R8 | 控制细节：`action.pivot` 7 维在提交 API 中的语义（尤其 `pivot_3/4/5`）、与 `lower_body`/`waist_action_joint`/`action_torso`/`base_command` 的映射；相机/外参、控制频率、chunk 执行时钟、EE/关节目标绝对/增量、reset、`height` 映射 | **本轮 F1 的关键**；决定姿态能不能控、怎么控、何时更新 | 单任务通道实测+技术答疑；数据集字段对照 |
| R9 | 隐私/合规：观测能否缓存/token、是否允许外网/第三方、官方录像与日志留存 | 决定 C3 与 D3 边界 | 条款+书面咨询 |
| R10 | 部署网络/多机：评测端与提交服务位置、是否同 LAN、RTT/带宽/N、跨机 token、共享后端/功率帽 | 决定 D3 与 E3 是否可用 | FAQ/实测 |
| R11 | 离线任务计划/技能模板是否允许；评测指令是否绑定任务 ID、是否可能改写；技能/阶段标签能否显式存入提交包 | 决定 E2/F2 的产物能否进在线包、E1 技能词表如何部署 | 规则答复+单任务实测 |

## 0.10 来源清单（均于 2026-12-25 检索）

**官方赛事、接口与数据**
- https://unibot.unitree.com/
- https://unibot.unitree.com/challenges.html
- https://unibot.unitree.com/profile.html （动态快照）
- https://unibot.unitree.com/leaderboard.html
- https://unibot.unitree.com/leaderboard_data.json
- https://unibot.unitree.com/runs.html
- https://github.com/unitreerobotics/unibot_submission
- https://github.com/unitreerobotics/uni_calib
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PickOutBatteries/raw/main/meta/info.json
- https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics/G1_Dex1_PickOutBatteries&config=default&split=train
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml
- https://github.com/unitreerobotics/unifolm-wla
- https://huggingface.co/unitreerobotics/UnifoLM-ER-1
- https://huggingface.co/unitreerobotics/UnifoLM-ER-Flow

**公开基线、第三方工程与失败证据**
- https://tabtabtab.ai/blog/unibot-challenge （2026-12-18；自报 31.6%/52.1%、19/32、完成检测 17→90%、在线 LLM 过慢）
- https://github.com/palontologist/unibot-muscle-memory
- https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md （2026-12-22）
- https://huggingface.co/palontologist/found34-muscle-memory
- https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- found34 审计原始文档：`docs/supervisor-audit-20261222.md`（2026-12-25 访问 raw 时遇到 GitHub 503，未完整抓取；本稿只使用 `PROGRESS.md` 中已引用的审计汇总）

**本轮新检索的论文/会议页**
- https://arxiv.org/abs/2605.29605 （VLAConf：两阶段校准任务成功置信度；flow-matching；LIBERO + 真机）
- https://arxiv.org/abs/2602.16705 （HERO：腰部使双臂可达体积 0.248→0.523 m³、单臂 0.166→0.426 m³；EE tracking 2.44cm）
- https://arxiv.org/html/2608.10756v1 （Semantic-3DGS 移动操作：reachability-aware base posture；长程 60%/40%/28%；去 Base-RL 22%；高度偏移 75% vs 0%）
- https://arxiv.org/abs/2612.06597 （Context-Aware Failure Recovery：100 例 87.0%、0.025s/sample；真实移动操作臂）
- https://arxiv.org/abs/2609.20056 （MAGMA-GEN：反事实重执行验证恢复监督；CoRL 2026）
- https://proceedings.mlr.press/v306/yan26r.html （VLA-FixBench：故障诊断基准；理想专家反馈 LIBERO +13%、真机 +35%；检索摘录另见高误报/过度敏感警告）
- https://arxiv.org/abs/2609.21369 （ProTracer：本体信号引导失败诊断与 onset 定位）
- https://arxiv.org/abs/2612.08042 （PhaseDiag：成功率之外的分阶段诊断）

**上一轮保留项的关键参考（沿用迭代 4）**
- https://arxiv.org/abs/2611.23843 （RePlan-VLA；+21.9pt/+10.4pt）
- https://arxiv.org/abs/2611.19034 （Refinement vs. Replanning；计算分配）
- https://arxiv.org/abs/2611.00978 （SHARE：技能复用）
- https://roboticsproceedings.org/rss22/p082.pdf （SkillVLA：零样本重组 0%→51%）
- https://arxiv.org/html/2610.26169 （HS-MoDP：未见双臂组合 73.3%）
- https://arxiv.org/html/2606.16826v1 （ATOM-Bench：原子技能与组合泛化）
- https://arxiv.org/abs/2607.18016 （POT-VLA：真机对象账本）
- https://generalsequences.com/papers/scaling-robot-policies-over-wide-area-networks.pdf （GS-WAN：400ms 延迟 96%→24%）

## 0.11 本轮总结

**一句话押注**：最值得押的是 **F1+F3 的组合——在 E1 单模型内加入姿态/工作区 token，并用 B1″ 校准整任务成功概率、守住最后一步**；F2 用于离线排失败切片的优先级，E2 作为离线技能计划与边界恢复外壳。

**建议推进顺序**：R8 字段核实 + F2 切片审计 → F1 姿态/可达性离线回放（4–8 任务）→ F3/B1″ 校准与误干预离线评估 → E1/E2 集成 → R4 单任务 debug 的 2–4 任务真机 A/B；E3/D3 只作条件保护。

**本轮最大风险（一句话）**：姿态/工作区变换叠加未校准的成功置信度，会在不可撤回 chunk 上触发错误完成判定、过早停止或危险姿态变化，反而把原本可成功的 trial 改坏。
<!-- ARTIFACT:END -->
