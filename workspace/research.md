<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 迭代 4（任务第 1 轮，承接迭代 3；灵感词：技能组合 / 电池管理 / 任务规划）

> 检索日期：2026-12-25。承接迭代 3 的 D1★（任务条件角色/可供性/缺席检测→C1′）、D2★（无 F/T 位置型柔顺包络→B2′）、D3◐（陈旧语义 token 云边慢路→C2′）、C1′/B2′/C2′ 主线，不推倒重来。本轮把三个新词落成三个工作包：**E1 技能条件化单模型（技能组合）**、**E2 离线技能计划 + 进度驱动边界恢复（任务规划）**、**E3 180s/算力预算治理（电池管理）**；E1 吸收并升级旧 B1 为 B1′（完成度/进度头进在线关键路径），E3 条件性并入 C2′，D1/D2 保留为技能前置/执行基础，D3 进一步降级为「默认全本地，仅同 LAN 且 p99 受益才启用」。

> **本轮先纠偏六件事。** ①官方排行榜仍未发布：`leaderboard.html` 为「Coming Soon」，`leaderboard_data.json` 仍标注 `generated_from: gen_leaderboard.py`，占位任务含不在 32 项赛题中的 "Open Pill Bottle"；公开可核验的最强成绩来自 TabTabTab 2026-12-18 博客（引述 2026-10-23 官方真机评测）：**平均成功率 31.6%、平均任务进度 52.1%、19/32 任务至少成功一次**。这是公开自报基线，不是官方榜单，更无法证明「榜首 <30%」。官网称按平均成功率与步骤分综合排序；TabTabTab 称先平均成功率、后部分进度分，精确公式仍待 R2。②TabTabTab 口径确认：32 任务、每任务 10 次、单次 180s、5 类泛化（位置、干扰物、背景、未见物品、人为干扰）；一次评测 8 台 G1 并行约 4 小时，用 24 张 H20 服务；单次策略调用约 1s，FLUX 规划 32 步，服务端返回 16 步，机器人每 0.5s 查询并缓存。其 orchestrator 下一步选择正确率 93.7%，而完成检测初版仅 17%、优化后 90%；agentic LLM 在线思考过慢，不适合 180s 任务。③技能复用真实存在：TabTabTab 称「拿方块、杯子、电池大多共享同一套 reach/grasp/lift」；其内部消融中，Pi0.5 在 32 任务上整任务进度 0.19（0/100）vs 子任务 0.76（31/100，同为 130k steps），但在 10 任务简单集整任务 0.76（53/109）反而高于子任务 0.60（16/99，步数不同）——子任务不是无条件更好，必须等算力/等数据比较。④官方 `UnifoLM-WLA-1.0-Base` 已发布：6B、64 任务、约 2,500 小时真机数据、Apache-2.0，config 为 `action_dim=54`、`action_horizon=30`、4 步去噪，文档称单卡 24GB 可微调，action server 仅 Dex1；其为当前最顺手的基座与延迟实验载体，`max_delay=10` 语义未文档化，不能当作官方时延鲁棒性证据。⑤`PickOutBatteries` 等数据与接口仍只有位置/关节/夹爪/`pivot`，**无电压、电流、SoC**；挑战按成功率与进度计分，不按能耗计分。因此「电池管理」必须转译为时间/重试/算力预算治理与（条件性的）共享推理功率治理，而不是字面 BMS。⑥GS-WAN（2026-11）报告仅 400ms 延迟就把 π0.5 在 LIBERO-10 的成功率从 96% 打到 24%；结合接口 chunk 不可中途撤回，远程云边逐帧调用默认禁用，D3 只剩同 LAN、可测 p99 的窄条件。

## 一、三个词，三种接口约束下的翻译

- **技能组合 → 单一模型内的共享技能语法，而不是运行时脚本库。** 公开证据：SHARE 用三层可复用技能组合完成真机分类、倒水、插头、翻包，成功率 93.0%/80.0%/83.3%/76.7%，规划仅占任务时间 0.01%–6.51%，新任务部署时间降 40–80%（arXiv:2611.00978）；SkillVLA 把双臂技能显式解耦，零样本重组成功率 0%→51%（RSS 2026）；HS-MoDP 用独立技能路由在未见双臂组合上达到 73.3%（arXiv:2610.26169）；ATOM-Bench 显示当前 VLA 原子技能尚可但组合泛化普遍很弱（arXiv:2606.16826）。这些方法要么依赖触觉/模板/外部技能库（SHARE），要么是外部路由/MoE（HS-MoDP），均不能直接满足「单模型」与「无 F/T」。**翻译**：把技能作为单模型内部的条件变量与辅助监督——共享技能嵌入、技能阶段/完成度/进度头；组合由离线编译的技能计划给出，在线只选/续/恢复当前技能，不调用独立技能栈或大模型编排器；这样既吃到技能复用的数据效率，又不增加在线并行分支。
- **电池管理 → 「剩余任务电量」式预算治理，而非 SOC 读取。** 本赛唯一硬预算可近似为 180s/任务、10 次/任务与推理算力；观测没有电池 SOC/电流，排行也不奖励节能。公开的 PALS、HeatCache、GreenLLM、BEAM、Festina 说明 LLM 服务在功率帽/热约束下可通过功率感知调度保住 SLO（PALS 能效最高 +26.3%；HeatCache 热节流暴露 -81.7%；BEAM 能耗最多 -51%；Festina 集群能耗最多 -56%），但这些是数据中心推理调度，不是机器人任务策略。**翻译**：E3 用「预算电量」状态统一 180s 剩余时间、重试次数、单次推理成本与已获得的进度，做保留/消耗/低电量模式；只有 N 端口共享后端且 R5/R10 证明功率或 p99 受限时，才做服务端功率感知调度。关键约束：排行先看成功率，不得为了保部分进度提前放弃仍可成功的尝试；只有在剩余时间不足以完成、或继续重试会危及已存进度时，才转「保分模式」。
- **任务规划 → 离线可执行计划 + 低延迟边界恢复，而不是在线 VLM 规划器。** RePlan-VLA 把长任务拆成可执行子任务，用进度估计器监控原语完成/偏差，并在失败时把诊断反馈给规划器重规划；在 RoboCasa365 上成功率为 62.5% vs 最强基线 40.6%（+21.9pt），CALVIN 提高 10.4pt，且保留底层 VLA 不微调（arXiv:2611.23843）。但其进度监控使用 Qwen3-VL-8B LoRA，约每 50 环境步检查一次，不能直接证明 180s 真机时延可用。TabTabTab 的在线 orchestrator 更进一步说明：完成检测是主要瓶颈（17%→90%），而在线 agentic LLM 思考过慢。**翻译**：在启动/任务映射阶段把指令编译成技能计划（32 项任务可模板化、以离线 ER-1/WLA 辅助校验），在线用 E1/B1′ 的完成度头与 C1′ 账本做 chunk 边界转移、重试和局部修复；不在每个 chunk 调用 VLM/LLM。Refinement vs Replanning 研究还提示计算应联合分配到「更深的去噪」与「更频繁重规划」：同一冻结 SmolVLA 上，h=2 时 d=2 比 d=5 成功率高 10.6pt 且每控制步少 5.9% 算术量；d=2 时 h=5 与 h=2 成功率 138 vs 139/160、每次尝试算术量 -60.7%（arXiv:2611.19034）。本赛 `T_a` 是 metadata 固定值、不能在运行中切换，所以该证据转化为「固定 chunk 下选择推理精度/恢复频率与何时花预算」，而不是照搬 h 调度。

## 二、公开证据收敛出的缺口

1. **通用 VLA 的长程组合与技能复用仍弱。** 32 任务整任务训练在公开消融中明显吃亏（Pi0.5 0.19 vs 子任务 0.76），但现有技能组合方案多为外部技能库/路由或依赖触觉，缺少「单模型内共享技能表示 + 自动技能阶段监督」的可落地路线；未见对象/背景/干扰物下还要防止技能绑定到物体外观。
2. **完成度与失败检测是瓶颈而非附属模块。** TabTabTab 从 17%→90% 的完成检测提升、RePlan-VLA 的进度先决条件都表明：在长程任务中「何时切换到下一技能/何时重试」比单纯多算更难；而在线 VLM 监控太慢，必须用本体/夹爪/对象账本/D1 证据训练轻量完成度头，并在不可撤回 chunk 后做迟滞判定。
3. **180s 与算力预算无人显式管理。** 现有 VLA 一般不做剩余时间/重试/推理精度的预算状态，也没有「保成功 vs 保部分进度」的策略；本赛无电池 SOC 且能耗不计分，所以只能把电池管理转译为预算治理，且必须以成功率为第一目标。
4. **接触丰富技能仍受位置接口约束。** 无 F/T 意味着技能库里的 insert/pour/fold/peel 等不能使用力控原语，必须由 D2 的位置包络和 D1 的部件/可供性观测承接；技能组合层若跳过这些前置条件，会在 unseen objects 和人为干扰下错误推进。

## 三、清单深化与修剪（v4）

| 编号 | 决策 | 本轮变化与一句话职责 |
|---|---|---|
| E1 ★ | 新增·吸收 B1′ | 技能条件化单模型：共享技能嵌入 + 自动阶段标签 + 完成度/进度辅助头；作为主干创新 |
| E2 ★ | 新增·并入 C1/B1′/C2′ | 离线技能计划库 + 进度/失败驱动的边界恢复；不在线调用 VLM/LLM |
| E3 ◐ | 新增·条件性并入 C2′ | 「电池管理」→180s/重试/算力预算器与功率感知服务；默认轻量、不得牺牲可成功尝试 |
| D1 ★ | 保留·升级输入 | 任务条件角色/可供性/缺席检测→技能前置条件、对象绑定与完成证据 |
| D2 ★ | 保留·升级输入 | 无 F/T 位置型柔顺包络→接触类技能的执行器（插入/倒注/拉链/剥离） |
| D3 ◐ | 保留·仅同 LAN 条件启用 | 陈旧语义 token 慢路；GS-WAN 证据下默认全本地，p99 变差即删 |
| C1′ ★ | 保留 | 持久 3D 对象账本 + 冲突门；给 E1/E2 提供对象状态与证据 |
| B2′ ★ | 保留 | 运动学接地 + D2 接触包络；负责安全执行不可撤回 chunk |
| C2′ ★ | 保留·升级 | 反应预算升级为统一 deadline/预算/功率治理入口；适配 E2/E3 |
| B1′ ★ | 升级（原 B1◐） | 进度/完成度头进在线关键路径，服务于 E1/E2 的技能切换与恢复；仍不做 best-of-N |
| B3 | 保留·继续修剪 | 背景/干扰物/遮挡增广；为 D1 与技能阶段头造硬负样本，不做全场景合成 |
| B6 | 重新评估·仅基座候选 | WLA-1.0/FLUX 类动作模型或 WAM 可作为初始化基座比较；不把在线世界模型 rollout 放回关键路径 |
| B9 | 保留·升级输入 | 失败归因符号标签（未抓/滑脱/接触相错/完成度误判/技能错选/预算耗尽）供 E2 恢复 |
| C3 | 保留·合规约束 | 原始帧零留存/不出主机；D3 只传压缩 token；离线教师产物只落匿名标签 |
| B5 | 归档·待 R1 | 多 adapter/MoE 是否算单模型未知；E1 先用共享嵌入避免触碰 |
| B4/B7/B8/B10 | 并入既有项 | 干扰恢复归 E2+C1′；快慢系统/ chunk 长度/时延归 C2′/E3 |

**为什么这样合并：** 上一轮主线是「状态感知→安全执行→时延」，本轮三个词正好补上「技能表征与切换」这个中间层：E1 改进策略本身，E2 决定技能何时切/如何恢复，E3 决定剩下多少预算可用。D1/D2 不另起炉灶继续作为 E1/E2 的前置与执行器；B1′ 不再只是离线分析，而是完成检测瓶颈的直接产物。新增命名虽多，但在线只多一组小头与本地规则，不增加每步大模型调用。

## 四、形式化小件（496–499）

496. **技能条件化动作模型与辅助头**：
\[
a_{t:t+T_a}\sim\pi_\theta\!\left(\cdot\mid o_t,\ell,s_k^p,\mathcal M_t,B_t\right),\qquad
(\hat q_t,\hat p_t,\hat b_t)=h_\psi(o_t,B_t,\mathcal M_t),
\]
其中 \(s_k^p\in\mathcal S\) 为当前技能 token（reach/grasp/lift/transport/align/insert/pour/fold/place/release/withdraw 等），\(\mathcal M_t\) 为 C1′ 账本，\(B_t\) 为预算状态；\(\hat q_t\) 为当前技能完成概率，\(\hat p_t\) 为任务进度，\(\hat b_t\) 为阶段边界/越界概率。技能嵌入与动作专家共享，不为每任务建独立动作头。

497. **离线技能计划与本地恢复**：
\[
\mathcal P=\langle s_1,\ldots,s_K;\prec,\mathrm{pre},\mathrm{post}\rangle,\qquad
s_k\to s_{k+1}\ \text{仅当}\ \hat q_t\ge\tau_{\text{done}}\ \wedge\ \mathrm{post}(s_k,\mathcal M_t)
\]
在 chunk 边界验证；若停滞/失败，则在有限恢复集合上选
\[
r^*=\arg\max_{r\in\mathcal R(s_k,\hat f_t,B_t)}
\left[\hat P(\text{success}\mid r)-\lambda_c\hat c(r)-\lambda_t\hat t(r)\right],
\]
\(\mathcal R\) 含继续、重试、重抓/换抓角、安全重观察、换臂、沿进入轴退让、局部重定位等；所有选择不调用外部大模型，且只能在下一 chunk 生效。

498. **「电池」预算与字典序目标**：
\[
B_t=(T_{\text{left}},C_{\text{left}},R_{\text{left}},\hat p_t),\qquad
B_{t+1}=B_t-(\Delta t,\Delta c,\mathbf 1_{\text{retry}},\Delta p_t).
\]
策略目标为字典序
\[
\max\ \mathbb E\!\left[\mathbf 1_{\text{success}}\right]\quad\text{then}\quad
\max\ \mathbb E[\text{progress}]
\]
受限于单任务 \(T_{\text{left}}\ge0\)（初始 180s）、固定 \(T_a\)、接口/隐私/时延约束。仅当估计继续尝试的成功概率低于阈值且剩余时间不足以完成时，才进入「保分/保进度模式」；不得为部分进度提前放弃可成功尝试。E3 单次推理精度 \(d\)（如 WLA/flow 去噪步数）与共享后端并发/功率帽只在离线验证后调整。

499. **完成度证据融合与迟滞**：
\[
\hat q_t=\sigma\!\left(w^\top
[\phi_{\text{prop}},\phi_{\text{grip}},\phi_{\text{obj}},\phi_{\text{vis}},\phi_{D1},\phi_{\text{phase}}]\right),
\]
\(\phi_{\text{grip}}\) 为夹爪指令-开度差/闭合事件，\(\phi_{\text{obj}}\) 为对象相对位移/姿态与放置支撑，\(\phi_{\text{vis}}\) 为 D1 可见度/缺席证据。进入/退出完成态使用双阈值与最小保持时间；只有观测到 postcondition 之后才把该子目标记为已存进度，避免在 chunk 尚未执行完就抢占切换。

## 五、下轮迭代纪律

- **深化**：①E1 先在 5–8 个代表任务上建立共享技能词表与自动边界标签（夹爪开合、对象随动、接触相、ER-1/WLA 离线语义），再扩到 32 任务；对照「整任务 vs 子任务」必须等步数/等算力，并加入错误技能 token 扰动，防止技能头只是记住任务 ID。②E2 用已验证的技能序列编译计划，抽 100–200 episodes 检查前置/后置条件；在离线回放注入漏抓、滑脱、遮挡、误放置，校准 \(\tau_{\text{done}}\) 与停滞阈值，再申请单任务 debug 通道做真机 A/B。③E3 只做离线预算仿真与 N=1/3/8 端口 mock 服务，比较 \(d=1/2/4\)、重试上限与功率帽；不能降低封闭集成功率，且功率调度仅在共享后端且 R5/R10 允许时启用。④D3 默认禁用；同 LAN 试验若 p99 或成功率任一变差即删除。⑤B6 仅比较 WLA-1.0 与 FLUX 3 Action 等基座/初始化，不恢复在线世界模型 rollout。
- **修剪**：若 E1 的完成/边界头离线 AUROC <0.85、边界 F1 <0.8 或行内延迟 >5ms/chunk，则退回「固定技能时序 + 无技能条件」的简单计划，不强行上线；若等算力下 E1 相对整任务基线无 ≥2pt 增益或带来 >2pt 回退，则只保留 D1/D2 与 E2 的恢复逻辑，删掉技能条件化；若 E2 的误完成/误切换 >5% 或恢复成功率无提升，则计划库只做离线诊断；若 E3 让 p99 变差或诱导提前放弃，删掉预算器只保留 180s 截止保护；若 R1 不允许额外头/计划模块，则把技能头与计划完全内化为单一 checkpoint 的输出结构。
- **准入判据**：每项必须回答「提升 32 任务成功率/步骤分，或显著降低超时与错误切换」；E1/ E2 以同算力训练对照、离线/真机恢复与完成度指标准入；E3/D3 以 p99、成功率不降和合规准入。

**本轮最大风险**：完成度/进度头误判会在 chunk 不可撤回的接口上触发错误的技能切换或重规划，导致漏做/重复关键步骤，且离线类别标签与真机 unseen objects/人为干扰存在域差。

**一句话押注**：最值得押的是 **E1 技能条件化单模型（共享技能嵌入 + 自动阶段监督 + B1′ 完成度/进度头）**，E2 作为其低延迟计划与恢复外壳；D1/D2 继续提供对象和接触执行底座，E3/D3 仅在接口与实测收益过关时启用。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · 迭代 4（故障诊断 / 事件相机）

> 检索日期：2026-12-25。赛制/接口/榜单事实沿用迭代 3（本轮未重新核实官方站更新）；本轮新增 E1/F1 与形式化 496–502。下列新文献均为 2026-12-25 检索到的摘要/页面片段，数字未在本机复现，仅作设计证据而非 UniBot 成绩。研究结论用于队内方案筛选，**不是**官方规则解释；赛制、得分点、榜单与部署约束以官方后续发布为准。

## 0.1 接口与赛制事实卡（沿用迭代 3）

| 项 | 已核实/沿用内容 | 对 E1/F1 的约束 |
|---|---|---|
| 赛事 | 宇树 UniBot 世界挑战赛；Unitree G1；单次 ≤180s；单模型通才赛道；世界模型/VLA 均可 | 无人类干预假设；恢复必须自动、在有限时间内完成 |
| 任务与数据 | 32 个桌面任务、8 簇；每任务 5 类泛化；HF collection 33,276 episodes、LeRobot v3.0、AV1 480×640@30fps、Apache-2.0 | 32 任务/8 簇用于残差与故障阈值分组；未见泛化是 F1 最大外推风险 |
| 观测 | 4 路 RGB：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；状态：双臂 7 维、EE pose（base 系 xyz+rpy）、双夹爪开度、`lower_body` 15 维、语言 | E1 只用这 4 路 30Hz 帧 + 本体事件；D435/腕外参不在在线观测 |
| 无 F/T 与触觉 | 观测与动作目录无 force/torque、无 tactile、无电流；动作仅双臂位置/关节目标、双夹爪与 7 维 `pivot` | F1 只能用解析冗余（运动学、夹爪、账本、进度、时延）残差，不能做基于 F/T 的故障诊断 |
| 无事件相机 | 官方在线观测目录不含事件相机；外挂传感器/外部数据许可未公开 | E1 默认不用事件相机硬件；仅把「变化触发」翻译为帧差伪事件、本体/账本事件与事件触发计算 |
| 动作与 chunk | `control_space` 在 `joint|ee` 二选一；`action_chunk_size` 为 metadata 固定 `T_a`；chunk 顺序执行，**不能中途观察或撤回**；共享键含左右夹爪与 `pivot` | 故障检测/隔离/恢复均在 chunk 边界生效；恢复写入下一整段 chunk；退让/微搜索须整段预置且平滑有界 |
| 并发与延迟 | N 个连续端口（8765 起）；可一台/多台机器，允许共享推理后端，但须并发安全、逐端口状态隔离、对外可达；官方记录每步响应时延、波动与动作统计规律 | E1/F1 必须逐端口独立状态、重置；事件触发降低计算与 p99；恢复动作不能触发动作离群判定 |
| 新官方模型 | `UnifoLM-WLA-1.0-Base` 6B/64 任务/约 2,500h/单卡 24GB 微调文档、Apache-2.0，config `action_horizon=30`、`max_delay=10`；`UnifoLM-ER-1` 4B Qwen3-VL/空间检测、`UnifoLM-ER-Flow` Apache-2.0；`UNICALIB v0.3.0` 支持 G1 腕部 eye-in-hand，G1 eye-to-hand 尚未真机验证 | 基座已强，增量应在接口/诊断层；ER-1 可作 D1 离线教师，但 E1/F1 不把它放关键路径 |
| 评测模式/榜单 | `profile.html` 快照提示存在「计分多任务」与「不计分单任务 debug」双模式；`leaderboard.html` 仍 Coming Soon，`leaderboard_data.json` 仍占位随机数 | R4 确认前只做离线/回放与 mock；R5/R7 前不标定真实阈值/头部成绩 |

## 0.2 本轮新增公开证据

### A. 事件相机、瞬态接触与滑脱

| 工作（日期/venue） | 关键结果（检索摘要） | 对 E1/F1 的用法 |
|---|---|---|
| Reinold et al., Combined Physics and Event Camera Simulator for Slip Detection, arXiv:2503.04838 (WACVW 2025) | 事件相机装在抓持器上：抓稳物体相对相机静止→无事件，滑脱→立刻产生事件；复杂仿真集 3D-CNN 80% 验证/78% 测试，真机小集约 63% | 直接支撑「腕部相机 ROI 时间对比=滑脱/相对运动」；真机掉点提醒必须离线校正与多证据融合 |
| Lu et al., A Neuromorphic Incipient Slip Detection System Using Papillae Morphology, arXiv:2509.09546 (RA-L 2026) | 事件触觉 + 脉冲 CNN 三类（无滑/初始滑/大滑）准确率 94.33%；初始滑脱在 gross slip 前 360–1840ms 检出 | 初始滑脱的提前量值钱；但需要触觉硬件，UniBot 只能用位置/开度/腕部视觉代理 |
| PS3N / EVTS, IEEE T-RO 2026, 42:2196–2214 (https://ieeexplore.ieee.org/document/11495271) | 事件-视触觉滑脱数据集覆盖 30 种物体（常规/金属/透明）与多光照/运动；动态时序多模态融合；训练比 SNN 基线快 >28× | 透明/反光/低纹理是滑脱难点；时序多模态融合值得 F1 用「残差+事件」联合证据；仍依赖专用视触觉硬件 |
| REASSEMBLE dataset, arXiv:2502.05086 | 4,551 条接触丰富装配示范（17 物体）、781 分钟；多模态含事件相机、F/T、麦克风、多视角 RGB；示例：卡住的 peg 被轻推后事件流清楚显示其运动 | 事件流擅长捕捉接触后相对运动/微位移；证明瞬态事件对装配故障有信息，但不是 UniBot 基准 |
| TranTac, arXiv:2509.16550 (ICRA 2026) | 指尖单 IMU 瞬态触觉 + diffusion policy；结合视觉抓取/插入 79%，纯触觉错位插入 88%，未知物体约 70%；指出事件相机成本高 | 瞬态/高频接触信号确实补足静态视觉；无专用传感器时只能从未有 F/T 的残差与帧差中近似 |
| E-VLA, arXiv:2604.04834 | 事件增强 VLA；20 lux Pick-Place 从 0% 到 60%（overlay）/90%（event adapter）；1000ms 运动模糊 Pick-Place 0%→20–25% | 说明事件流在低光/模糊/HDR 的互补价值；UniBot 无事件相机，只能作为离线教师/未来可选传感器论证 |
| Event-VLA, arXiv:2606.29384 | 用 action query 路由门控融合事件 token，低光/近黑环境保持泛化 | 「事件只进任务相关动作查询、不污染语义先验」的设计可借鉴为 ROI 门控 |
| FlashVLA, arXiv:2612.14717 | 10Hz VLM/50Hz 事件异步、Wiener 可靠性门控、动作 chunk glide；频闪 92%、暗→闪 100% | 光照门控与异步快慢思路可借鉴；需事件硬件与高频流，不能假装 30Hz RGB 具备 |
| DEWM, arXiv:2612.09639 | 事件率同时依赖运动与传感器阈值/光照；归一化/配对阈值训练后未见阈值漂移降 2.3–3.4× | 关键反证：帧差能量必须按光照/噪声归一化，不能把阈值漂移当运动或接触 |
| Ji et al., IEEE Access 2021, DOI 10.1109/access.2021.3055619；Liu et al., Automatica 2019, DOI 10.1016/j.automatica.2018.12.006 | 事件触发通信/FD 可按条件减少传输（示例 156 vs 260 次通信）并保持检测 | 支撑「事件触发诊断/ROI 调度减少计算与通信」的机制，但需证明不漏检/不拖尾 |

### B. 故障诊断、残差隔离与 VLA 失败恢复

| 工作（日期/venue） | 关键结果（检索摘要） | 对 F1 的用法 |
|---|---|---|
| Banerjee et al., Fault Diagnosis in Robot Task Execution, AAAI 2019 SSS | 任务执行诊断 = fault/belief/task 三类残差 + 故障签名矩阵 + 时序诊断；26 条执行、29 类原因，在其小数据上 100% 隔离 | 直接采用「残差—签名矩阵—时序诊断」骨架；扩展 belief 残差为 C1/D1 账本残差、task 残差为 B1 进度 |
| French et al., Fault detection for serial robotic manipulators: A review, Robot. Comput.-Integr. Manuf. 2026, DOI 10.1016/j.robot.2026.105611 | 综述模型式 FD：残差生成、自适应阈值、滑模/未知输入观测器；指出高 DOF、噪声、传感器/执行器同时故障验证不足 | 支撑解析冗余与自适应阈值；UniBot 无 F/T，需用运动学/视觉/账本替代扭矩观测器 |
| SAVER, arXiv:2612.16278 | 用成功示范学习执行一致性与因子级偏差；LIBERO-10 92.70 ROC-AUC、因子归因 84.13%；不改策略成功率 85.46→92.24 | 诊断要归因到物理因子并保留有效进度；成功示范可做无失败标注校准 |
| VLA-Corrector, arXiv:2609.06508 | 可观测历史 + 阶段 verifier：93.1% 准确、61.1% precision、94.9% recall、p50 0.457ms/p95 0.589ms；恢复成功率 77.0%/75.0% | 轻量 verifier 的时延预算可行；阶段化（approach/align/grasp/transport/place）与 F1 阶段残差一致 |
| FailureSpot, arXiv:2609.04277 | 时间戳级失败检测；弱监督用 action-chunk 不一致、冻结/空转/随机运动；少标注 + 主动学习 | 提供可计算的 chunk 级残差特征；但 UniBot 有 chunk 固定/不可撤回特性，需用 D2/B1 特征 |
| ReSET, arXiv:2612.24820 | 自重置 Shiryaev-Roberts 序贯证据；默认 wACC 89.5%、FPR 12.7%、TWA 69.6%；级联报警后可由上层接管 | 序贯累积 + 自重置抑制瞬态误报，对应 F1 的 CUSUM 与 reset 规则 |
| VSAS, arXiv:2612.16143 | 无训练失败检测：视觉状态-注意力停滞 + CUSUM + conformal 校准；LIBERO-ID AUROC ≥98.8%，真机 +16.6pp | conformal 阈值校准与 CUSUM 的可行模板；依赖策略内部注意力，UniBot 需观测级替代残差 |
| When Visual Signals Fade, arXiv:2612.35168 | 训练-free 失败诊断：Visual Projection / Visual Signal Deficit，检测视觉信号亏缺 | 对应 `r_sem`（D1 置信度/证据亏缺）；说明视觉信号弱不一定是遮挡，需时序聚合 |
| WAIT, arXiv:2612.06308 | 内部特征失败预测器在 task-disjoint 评测明显掉点（SAFE/FAIL-Detect/FIPER 等） | 未见任务泛化风险；F1 阈值按任务簇留出校准，不以已知任务高 AUROC 自满 |
| INSIGHT, arXiv:2510.01389 | token 级熵/不确定性的时序建模用于请求帮助触发；弱标签仍可竞争 | 不确定残差应做时序聚合而非单帧/全回合均值 |
| FailSafe, arXiv:2510.01642；FLARE, arXiv:2608.26645 | FailSafe：失败生成+恢复动作数据，平均提升最高 22.6%；FLARE：Retry/Reset 范式、离线失败分析、在线 MLLM monitor | 恢复库应覆盖 retry（重试/重夹）与 reset（恢复任务有效状态/重观察）；但不得依赖昂贵在线 MLLM |
| VFAL, arXiv:2609.14133 | 视觉-力导纳用于动态插孔，失败恢复/力签名；依赖 125Hz F/T、20Hz 视觉 | 对比项：UniBot 无 F/T，F1 的「力签名」必须由位置残差/腕部事件代理 |
| HDCNet arXiv:2511.07081；DCIRNet arXiv:2506.09491 | 透明/反光深度补全分别带来抓取成功率约 +60%/+44% 量级提升 | 作为 D1 透明/反光基线；在线成本重，只做离线/小头路线对照 |

## 0.3 接口约束下的翻译：E1 与 F1 各自做什么、不做什么

| 灵感词 | UniBot 可用的翻译 | 明确不做/不宣称 |
|---|---|---|
| 事件相机 | ① 30Hz 帧的 log 强度差/归一化变化图、腕部 ROI 事件率/质心位移/极性；② 本体残差/夹爪/EE/账本事件；③ 事件触发 D1 ROI 调度与 F1 隔离/恢复门控；④ 离线可用事件相机数据/仿真器训练轻量时间对比头（若 R1/R3 允许） | 不假设有微秒级事件相机/高频流；不把 30Hz 帧差等同于事件相机；不依赖外挂传感器；不声称 HDR/无运动模糊硬件能力 |
| 故障诊断 | ① 解析冗余残差库（跟踪、夹爪、滑脱代理、账本、进度、运动学、时延、语义置信）；② 故障签名矩阵/可隔离性；③ 成功回合 conformal 校准的 CUSUM/GLR + 贝叶斯隔离；④ chunk 边界约束恢复库；⑤ B9 事件级故障标签审计；⑥ 事件触发升级诊断 | 不依赖 force/torque/触觉/电流观测器；不做真实力控；不在 chunk 中途改道或撤回；不把「看不见」当故障已确认；不在正式计分依赖人类帮助/外部云 |

## 0.4 清单 v4 决策总表

| ID | 决策 | 一句话 | 主要依据 |
|---|---|---|---|
| E1 ★ | 新增·并入 D1/C1/D2 | 事件触发的时间对比/本体事件/账本事件 + 腕部滑脱/接触瞬态 + ROI/诊断调度 | 事件滑脱/接触瞬态证据；无事件相机硬件；DEWM 阈值/光照告警 |
| F1 ★ | 新增·升级 B9·入 B2′/C2′/D2 | 残差库 + 故障签名矩阵 + 可诊断性 + 事件触发 CUSUM/贝叶斯隔离 + 约束恢复库 | FDI 残差-签名框架；SAVER/ReSET/VSAS/VLA-Corrector；无 F/T 约束 |
| D1 ★ | 保留·接入 E1 | 任务条件角色/可供性/缺席检测前端；变化 ROI 优先 + 腕部局部验证 | 迭代 3 主链；E1 提供运动/瞬态证据 |
| D2 ★ | 保留·接入 E1/F1 | 位置型接触包络 + 单边退让；滑脱/接触起始证据来自 E1；恢复原语供 F1 调度 | 迭代 3 主链；无 F/T 位置接口 |
| D3 ◐ | 保留·条件性 | 陈旧语义 token 慢路 + 本地快路；可选事件触发更新 token | 迭代 3；默认全本地，规则/网络未明 |
| C1 ★ | 保留·升级 | 持久 3D 角色账本 + 冲突门；接收事件/可见度/角色冲突，向 F1 提供账本残差 | 迭代 3；对象状态是诊断关键证据 |
| B2′ ★ | 保留·升级 | 解析运动学接地 + 碰撞/限位安全投影；向 F1 提供 `r_kin/r_track`，执行恢复动作 | 迭代 3；G1 IK/腰部/桌面约束 |
| C2′ ★ | 保留·升级 | 反应预算；事件触发调度/诊断/慢 token 的 p99、抖动与回退 | 迭代 3；官方记录时延与动作统计 |
| B1 ◐ | 保留·收口 | 进度头 + 几何谓词；向 F1 提供 `r_prog` 与完成保护，离线使用 best-of-N | 迭代 3；在线选样受限 |
| B3 | 保留·修剪 | 增广；新增滑脱/光照/遮挡/故障负样本，控制混合比例 | 事件/故障需负样本；不做全场景合成 |
| B6 | 降级 | 只做离线反事实增广，不进在线关键路径 | 成本与误差放大 |
| B9 | 升级 | 事件级故障符号标签/计数/归因审计，无原始帧；F1 的标签与审计后端 | 从离线日志转正为 F1 后端，仍合 C3 |
| C3 | 保留·合规 | 原始帧零留存/不出主机；事件与故障只留符号/匿名 token | 隐私边界 |
| B5 | 归档·待 R1 | 多 adapter/MoE/多模型拆分合规未知 | R1 未决 |
| B4/B7 | 并入 C1 | 干扰恢复只在 chunk 边界；账本槽 + E1 证据 | chunk 不可撤回 |
| B8/B10 | 并入 C2 | 快慢系统与 chunk 长度统一为反应预算；事件触发只改计算/通信量 | T_a 固定、p99 记录 |

## 0.5 工作包详述

### E1 ★ 事件触发时序证据前端（并入 D1/C1/D2）

- **直觉与缺口**：事件相机的信息不是「多一张图」，而是「何处何时发生了变化」；在固定 30Hz RGB + 本体状态接口下，最有价值的可迁移部分有三：①腕部相机对夹爪-物体相对运动敏感（抓稳=腕部 ROI 近乎静止；滑脱/接触/碰撞→变化能量上升）；②本体/账本残差本身就是异步事件源；③按事件稀疏地运行检测/诊断可省计算与延迟。缺口是：没有事件相机硬件；现有 D1 只在固定节奏跑检测，D2 的接触相只看残差阈值，没有共享的「瞬态事件时间线」。
- **技术路径**：
  1. **帧差伪事件**：对四路帧计算 log 强度差 \(d_t=\log(I_t+\epsilon)-\log(I_{t-1}+\epsilon)\)，按局部 MAD/曝光归一化，得到二值/加权变化图；头部相机可选运动补偿，腕部相机以抓持 ROI 直接计算；输出 ROI 事件率、变化质心位移/方向、全局闪烁门控（大范围同步变化视为光照而非物体运动）。透明/反光物体在深度空洞处仍可由运动产生变化证据。
  2. **本体/账本事件**：把 D2 的指令-实测残差跳变、夹爪开度变化率/停滞、EE 速度/加速度突变、关节跟踪误差、C1 账本创新/可见度下降/角色冲突编码为带时间戳事件；与视觉事件对齐，形成统一事件总线 \(e_t\)。
  3. **任务相关 ROI 与语义**：D1 提供角色/部件框与腕部验证 ROI；D0/C1 提供当前阶段；E1 只对与当前抓持/放置/插入/倒注/动态目标相关的 ROI 计算强证据，避免背景/人手/传送带无关运动淹没信号。
  4. **事件触发调度**：事件分数 \(E_t\) 与残差 CUSUM 触发 D1 重检测/F1 隔离/恢复评估；触发率有上限 \(\rho\)，未触发时只做轻量跟踪与状态残差；`image_resize` 与 ROI 裁剪配合降低 D1 单次开销。
  5. **离线先验与蒸馏（可选）**：若 R1/R3 允许，可用公开事件数据/物理事件仿真器（如滑脱事件仿真、REASSEMBLE 事件流）预训练轻量时间对比编码器，再蒸馏到帧差/ROI 特征或共享骨干辅助头；若不允许，则只用无参数帧差 + 标定阈值。
  6. **接口输出**：向 D1 提供活跃 ROI 与运动证据；向 C1 提供可见度变化/对象运动事件；向 D2 提供滑脱/接触起始/动态速度证据；向 F1 提供 `e_t` 与 `r_slip`。
- **初始参数（猜测，待 V8/V3 校准）**：

| 参数 | 初始值/范围 | 标定方式 | 失败回退 |
|---|---|---|---|
| 腕部抓持 ROI | D1 对象框 + 夹爪投影/中心区域 | 离线可视化抽检 | 退回整腕部 ROI |
| 归一化对比阈值 \(\theta\) | 局部 MAD 的 3–5 倍 | 成功/失败回放 ROC | 提高阈值，仅保留强证据 |
| 事件窗 | 1–2 帧差分 + 3–5 chunk 滑脱窗 | 滑脱标签对齐 | 仅用夹爪/状态事件 |
| 触发预算 | 触发率 ≤20–30% chunk | V8/V11 扫描 | 常开轻量残差检查 |
| 计算目标 | 事件前端 <2ms、诊断 <5ms/chunk | 端侧计时 | 降采样/ROI 裁剪 |

- **可行性/资源**：不新增硬件；帧差/ROI 统计用 CPU/OpenCV 即可；离线 1k–5k 关键段人工抽审 + 自动标签约 2–3 天；可选事件数据预训练仅在许可允许时进行（单卡即可）。
- **落地步骤**：P0 定义事件 schema 与 ROI → P1 在 5 个代表任务（PlugCharger、FoldTowel、PourOutMedicine/SyringeWaterTransfer、ConveyorSorting、OrganizePencilCase）回放提取帧差/本体事件并对齐滑脱/接触标签 → P2 离线测滑脱/瞬态 AUROC、透明/反光/低光/自运动切片、误报与预算 → P3 接入 D1/C1/D2 做离线闭环回放 → P4 在 R4 允许时做单任务 debug A/B → P5 仅当 V8 达标且 R1/R10 允许才上线。
- **风险与止损**：光照闪烁/自动曝光/反光、相机安装误差、物体本身运动（传送带/人手）会造成伪事件；腕部外参缺失使抓取点投影有偏；30Hz 帧差错过极快事件；DEWM 说明事件率与阈值/光照混叠。止损：若滑脱 AUROC <0.75、或相对纯状态残差无 ≥5pt 提升、或误报 >5%、或计算超预算，则删掉帧差前端，只保留夹爪/EE/账本事件与轻量 ROI 调度。
- **准入判据**：至少 1 个接触/滑脱或透明/反光/动态任务闭环提升 ≥5pt，或离线滑脱/接触瞬态 AUROC ≥0.8 且误报 ≤5%、计算 <5ms/chunk；否则不进入在线关键路径。

### F1 ★ 残差-签名-恢复 FDIR（升级 B9，并入 B2′/C2′/D2）

- **直觉与缺口**：无 F/T 时，故障诊断的传感输入是**不一致性**而不是「力」。D2 已有跟踪/夹爪残差，C1 已有账本，B1 已有进度，B2′ 已有运动学可行/碰撞，C2′ 已有延迟，D1 已有语义置信；但这些信号分散、各管一段，没有统一的「检测→隔离→恢复」决策；B9 只有事后符号日志。F1 的贡献是把它们组织成解析冗余残差向量、故障签名矩阵、可诊断性分析与约束恢复库，并只在事件/残差触发时升级计算。
- **技术路径**：
  1. **残差生成**：按 498 构造 `r_track, r_grip, r_slip, r_ledger, r_prog, r_kin, r_lat, r_sem`；每个残差标明来源、方向性、更新时刻（chunk 边界）、标定数据（成功回合 per task cluster/arm/stage）、是否可用于隔离。所有残差不用 F/T、不用原始帧存储。
  2. **故障集与签名矩阵**：定义故障列，填写签名矩阵（下表为初始专家先验，V9 校准）；标注可隔离与模糊组。
  3. **检测**：残差标准化后做单边/双边 CUSUM（或 GLR）；阈值由成功回合 conformal 校准控制单回合误报 ≤δ（初始 5%）；事件门 \(\phi_t\) 可提高灵敏度但不得关闭残差监控；恢复/reset 后重置累积量；记录检测延迟（chunk 数）。
  4. **隔离**：对签名一致的候选做贝叶斯/集员更新；若最大后验不显著或不可隔离，则只输出故障组与安全动作；可对可隔离性不足的组用一次有界主动探测 chunk（如微幅侧向/开合试探）或腕部局部验证区分；语义类故障需 D1/C1 交叉确认。
  5. **恢复库与约束**：恢复动作在 chunk 边界选取（下节表）；强制 `B1/C1` 完成保护（已完成不重试/不退让）、单边退让深度上界、动作平滑/限位/碰撞投影、跨端口状态隔离；恢复不改写任务语言指令，不把原始帧写日志。
  6. **B9 升级**：输出事件级故障符号标签（故障类、模糊组、触发残差、恢复动作、结果）与统计计数；用作离线重标定/剪枝与调试通道分析，不存帧/视频/人体图像。
- **故障签名矩阵（初始，V9 校准；1=应激活，*=上下文相关/弱，0=不激活）**：

| 残差 \\ 故障 | f1 抓空/空夹 | f2 滑脱/掉落 | f3 接触错位/卡滞 | f5 运动学不可行/限位/碰撞 | f6 D1 漏检/误缺席/角色错 | f7 语义错对象/顺序 | f8 陈旧 token/超时/动态/人扰 | f9 光照/反光/遮挡退化 |
|---|---|---|---|---|---|---|---|---|
| r_track 跟踪残差 | 0/* | 0 | 1 | 1 | 0 | 0 | * | * |
| r_grip 夹爪/停滞后 | 1 | 1 | * | 0 | 0 | 0 | * | 0 |
| r_slip 腕部事件/相对运动 | * | 1 | 0/* | 0 | 0/* | 0 | * | * |
| r_ledger 账本创新/可见度/冲突 | 0/* | 1 | 0/* | 0 | 1 | 1 | * | * |
| r_prog 进度停滞 | 1 | 1 | 1 | * | * | * | * | * |
| r_kin 限位/碰撞/IK | 0 | 0 | 0/* | 1 | 0 | 0 | 0 | 0 |
| r_lat 时延/token 年龄/队列 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| r_sem D1 置信/角色冲突 | 0/* | 0/* | 0 | 0 | 1 | 1 | 0/* | 1 |

  **完成保护**：若 B1/C1 表明当前子目标已完成（如已插入/已放置），则禁止将 `r_track/r_prog` 的残留解释为「需退让」；这是防「把已完成插入拉脱」的硬门，对应 f4 已完成误退/误重抓。
  **可隔离性提示**：f1 与 f2 至少由 `r_slip/r_ledger` 区分；f3 与 f5 由 `r_kin` 区分；f6/f7 区分需 D1 角色与账本联合，遮挡下可能与「已挪走」混淆，列为模糊组；f9 是多个故障的混淆源，必须做光照归一化与置信降权。V9 若发现某两列加权汉明距离不足，则合并处理，不强行归因。
- **恢复库（初始）**：

| 恢复动作 | 适用故障（先验） | 前置条件 | 安全/接口约束 | 主要风险 |
|---|---|---|---|---|
| 继续/正常包络 | 无故障或证据弱 | 置信低、残差未超阈 | 原有 D2 包络 | 漏检导致继续错 |
| 降速 | f2/f3/f5/f9 早期 | 未确认完成 | 限速写入整段下一 chunk | 只拖延不修复 |
| 安全重观察 | 任意模糊组、f6/f9 | chunk 边界；可抬腕/撤离/保持 | 由 B2′ 生成整段安全 chunk；不存帧 | 耗时、丢进度 |
| 单边退让 | f3 卡滞/错位（且未完成） | B1/C1 未完成；沿进入轴 | \(\delta\le\delta_{\max}\)、单边、可叠加小角度 | 退让过深/抖动 |
| 重夹/换抓点 | f1/f2 | 对象仍在可达区；重夹不损坏 | 夹爪斜坡、重规划；禁止已完成时拉脱 | 二次滑脱/耗时 |
| 换臂/另一臂稳持 | 单臂受限/滑脱/变形任务 | 双臂可达与碰撞检查 | 另一臂先稳持；状态隔离 | 双臂冲突 |
| 本地回退 | D3/f8（慢 token 陈旧） | 本地策略可用 | 丢弃过期 token，不阻塞快路 | 本地能力不足 |
| 安全保持/上报 | 恢复不确定/连续失败 | 规则允许；正式评测无人类帮助则仅安全保持 | 动作有界、超时退出 | 任务失败但避免更大损坏 |

- **可行性/资源**：全部是标量/小向量残差与规则/轻量逻辑，目标 <2–5ms/chunk；离线回放与标注 2–4 天；不需新传感器/GPU 训练（若加辅助头另计）。R1 若禁止额外模型，F1 以规则/CUSUM/现有共享头实现。
- **落地步骤**：P0 完成残差定义与数据字段抽取 → P1 在成功回合标定均值/尺度/阈值与 CUSUM 参数 → P2 在失败回合（自动标签+人工抽审）验证签名矩阵与可隔离性，产出混淆/模糊组清单 → P3 实现恢复库与安全投影接口 → P4 离线回放闭环评估检测延迟、误恢复、进度保持 → P5 单任务不计分通道 A/B（R4 允许后）→ P6 按任务簇留出验证泛化。
- **风险与止损**：残差被 VLA 动作噪声、任务自然停顿、物体重量/摩擦、相机安装误差干扰；签名矩阵先验错误；未见任务阈值失配（WAIT 风险）；恢复动作本身制造动作离群/二次失败；人类干预不可得。止损：若检测 AUROC <0.8、误报 >5%、隔离 top-1 <0.6、误恢复 >10% 或某任务簇掉点 >2pt，则仅保留「检测 + 安全重观察/降速/单边退让」三原语，不做细粒度隔离/重抓；若未见任务泛化掉点 >5pt，则提高阈值/按任务簇单独阈值；连续失败两次即进入安全保持。
- **准入判据**：至少 2 类故障可被隔离（top-1 ≥0.7）且在至少 2 个任务（建议 2 个接触丰富 + 1 个动态/遮挡）闭环提升，或检测延迟/误干预指标显著优于无 F1 且无任务回退；否则不上线或只保留安全原语。

## 0.6 形式化定义（496–502）

496. **事件化证据**：对相机 \(c\)、ROI \(R\) 与相邻帧，
\[
\ell_t^c(p)=\log(I_t^c(p)+\epsilon),\quad
d_t^c(p)=\ell_t^c(p)-\ell_{t-1}^c(p),\quad
e_t^c(p)=\operatorname{sgn}(d_t^c(p))\,\mathbf 1[|d_t^c(p)|>\theta_c^c(p)],
\]
\[
E_t^c(R)=\frac{1}{|R|}\sum_{p\in R}|e_t^c(p)|,\quad
\bar p_t^c(R)=\frac{\sum_{p\in R}p\,|e_t^c(p)|}{\sum_{p\in R}|e_t^c(p)|}\quad(\text{质心位移/方向}).
\]
头部可选运动补偿 \(d_t^c(p)=\ell_t^c(p)-\ell_{t-1}^c(p+\hat u_{t-1\to t}(p))\)；全局亮度门控 \(\frac1{|R|}\sum_R d_t\) 过大时降权。本体事件与账本事件：
\[
e_t^{q}=\big(\mathbf 1[|\Delta r^{track}_t|>\gamma_1],\mathbf 1[|\Delta g^{open}_t|>\gamma_2],\mathbf 1[\|a^{ee}_t\|>\gamma_3],\dots\big),\quad
e_t^{led}=(\text{可见度降},\text{角色冲突},\text{缺席证据}),
\]
\[
e_t=(e_t^{rgb},e_t^{q},e_t^{led})\quad\text{（统一事件总线）}.
\]
497. **事件触发门**：
\[
\phi_t=\mathbf 1\Big[\|W_e e_t\|_1>\eta_e\ \vee\ \max_i g_{i,t}>h_i\Big],\quad
\mathbb E[\phi_t]\le\rho,\quad
\tau_{\text{front}}<2\text{ms},\ \tau_{\text{diag}}<5\text{ms/chunk}.
\]
\(\phi_t=0\) 时只做轻量残差更新；\(\phi_t=1\) 才触发完整隔离/恢复/ROI 检测。事件门不得关闭 CUSUM 监控，避免漏掉缓慢漂移故障。
498. **解析冗余残差**：
\[
r_t=\begin{bmatrix}
r^{track}_t=\|q^{cmd}_{t-1}-q^{meas}_t\|_{\Sigma_q}\\
r^{grip}_t=(|g^{cmd}_{t-1}-g^{meas}_t|,\ \text{stall}_t)\\
r^{slip}_t=(E^{wrist}_t(R_{grasp}),\ \Delta p^{obj/ee}_t)\\
r^{ledger}_t=(\mathrm{innovation}(\mathcal M_t),\text{visibility drop}_t,\text{conflict}_t)\\
r^{prog}_t=\mathrm{stagnation}(\text{predicates}_{t-\ell:t})\\
r^{kin}_t=(\mathrm{margin}_{lim},\mathrm{margin}_{col},\mathbf 1[\text{IK fail}])\\
r^{lat}_t=(\tau_{infer},\text{queue},\text{age}_{token})\\
r^{sem}_t=(1-\text{conf}_{D1},\text{role conflict},\text{absence evidence})
\end{bmatrix}
\]
\[
z_t=S^{-1}(r_t-\mu),\quad \mu,S\ \text{按任务簇/臂/阶段由成功回合鲁棒估计}.
\]
499. **故障签名与可隔离性**：\(M\in\{0,1,*\}^{m\times K}\)，列 \(M_{:,j}\) 为故障 \(f_j\) 的残差签名；阈值/权重 \(w_i\) 由校准集 SNR 给出。
\[
\mathrm{Isol}(f_j,f_k)\iff \exists i:\ M_{ij}\neq M_{ik}\ \text{且}\ \mathrm{SNR}_i\ge\gamma_i,\qquad
\mathcal D=\min_{j\neq k}\sum_i w_i\,\mathbf 1[M_{ij}\neq M_{ik}].
\]
若 \(\mathcal D<\mathcal D_{\min}\) 或最大后验优势不足，则合并为模糊组并只允许保守恢复或一次有界主动探测。
500. **事件触发检测与隔离**：对每个残差 \(i\)，
\[
g_{i,t}=\max(0,g_{i,t-1}+\psi_i(z_{i,t})-\kappa_i),\quad
\text{alarm}_i(t)=\mathbf 1[g_{i,t}>h_i],
\]
\[
P(f_j\mid r_{1:t},e_{1:t})\propto P(f_j)\prod_{s\le t}p(r_s\mid f_j,\mathcal H_{s-1})\,p(e_s\mid f_j),
\]
\[
\hat f_t=\arg\max_j P(f_j\mid\cdot)\ \text{若}\ P(\hat f_t)\ge\pi\ \text{且领先第二名}\ge\Delta;\ \text{否则输出模糊组}.
\]
阈值 \((h_i,\kappa_i)\) 由成功回合峰值分位数/conformal 校准至单回合误报 ≤δ；恢复/reset 后 \(g_{i,t}\leftarrow0\)。
501. **有约束恢复**：
\[
a^{rec}_t=\arg\min_{a\in\mathcal R}\sum_j P(f_j\mid\mathcal H_t)\,
\mathbb E\!\big[\lambda_s\mathbf 1[\text{未恢复}\mid f_j,a]+\lambda_t T(a)+\lambda_p\mathrm{ProgressLoss}(a)+\lambda_r\mathrm{Risk}(a)\big]
\]
s.t. \(a\) 为整段 chunk、\(a\in\mathcal X_{\text{safe}}\)、\(\|\dot a\|\le v_{\max}\)、平滑/有限；若退让则单边、\(\delta\le\delta_{\max}\)，且须 \(\neg\mathrm{Done}_{B1/C1}\)；若已完成则只允许稳持/撤离/降速。
502. **联合目标**：
\[
\max\ \mathbb E[\text{Score}]\quad\text{s.t.}\quad
\operatorname{p99}(\tau_{\text{get\_action}})\le B_{\text{lat}},\
\operatorname{jitter}\le J_{\max},\
\text{动作离群率}\le\epsilon_a,\
\text{误检/误恢复}\le\epsilon_{fa},\
\text{接触误退}\le\epsilon_{fp},\
\text{C3},\
\text{R1/R2/R8}.
\]
押注：\(\arg\max=E1\times F1\times (D1'\!/D2'\!/C2')\)；单点押 **F1**。

## 0.7 最小闭环伪代码

```python
import os
import numpy as np


class UnibotPolicy:
    T = 8

    def __init__(self, port_id: int = 0):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.port_id = port_id
        self.edge = LocalActionPolicy()
        self.detector = RoleAffordanceHead()
        self.ledger = ObjectLedger()
        self.contact = ContactPhaseDetector()
        self.kin = KinematicsAndCompliance()
        self.events = EventFrontEnd()
        self.faults = FaultDiagnoser()
        self.recovery = RecoveryLibrary()
        self.slow = AsyncSlowTokenClient(enabled=False)  # D3 default off

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [-2, 0],
                "observation.images.cam_right_high": [-2, 0],
                "observation.images.cam_left_wrist": [-2, 0],
                "observation.images.cam_right_wrist": [-2, 0],
                "observation.state.left_arm": [-2, 0],
                "observation.state.right_arm": [-2, 0],
                "observation.state.left_ee_pose_gripper_base": [-2, 0],
                "observation.state.left_ee_pose_gripper_base": [-2, 0],
                "observation.state.right_ee_pose_gripper_base": [-2, 0],
                "observation.state.left_gripper": [-2, 0],
                "observation.state.right_gripper": [-2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {},
            "action_chunk_size": self.T,
            "token": self.token,
        }

    def get_action(self, obs):
        ev = self.events.update(obs)  # pseudo-events + proprio + ledger events
        det = self.detector(obs, active_roi=ev.active_rois)
        state = self.ledger.update(obs, det, ev)
        z_slow = self.slow.latest_nonblocking(
            language=obs["observation.language"], port_id=self.port_id)
        contact = self.contact.estimate(obs, self.kin.last_cmd, state, ev)
        resid = self.faults.residuals(
            obs=obs, state=state, det=det, contact=contact,
            events=ev, kin=self.kin, slow=self.slow, edge=self.edge)
        diag = self.faults.update(resid, ev, state)

        done = self.edge.progress_done(state)
        if self.kin.needs_reobserve(state, contact) or self.faults.should_recover(diag):
            rec = self.recovery.choose(
                diag=diag, state=state, contact=contact, done=done, T=self.T)
            traj = self.recovery.build(
                rec=rec, obs=obs, state=state, contact=contact, T=self.T)
        else:
            pred = self.edge.predict(
                obs=obs, object_tokens=state.tokens, slow_tokens=z_slow,
                contact=contact, event_tokens=ev.tokens, diagnostics=diag.features)
            traj = self.kin.compliance_envelope(
                pred, obs, state, contact, self.T)
        traj = self.kin.project_and_validate(traj, obs, self.T)
        return self.kin.pack(traj, self.token)

    def reset(self):
        self.ledger.reset()
        self.contact.reset()
        self.edge.reset_cache()
        self.events.reset()
        self.faults.reset()
        self.recovery.reset()
        self.slow.reset_port(self.port_id)
```

说明：①每端口独立实例/逐端口状态隔离，`reset` 清零事件累计、CUSUM 与账本；②事件前端只用最新/历史帧与状态，不落盘帧；③`should_recover` 仅在 chunk 边界检查，`build` 输出完整下一 chunk，包含夹爪、`pivot` 与 `meta.token`，动作有限且平滑；④完成保护 `progress_done` 阻断对已完成子目标的退让/重新尝试；⑤无 E1/F1 或内部失败时自动降级：事件为空、诊断输出无故障，走原 D1/D2/C2′ 路径；⑥`slow` 默认关闭，只读非阻塞缓存。

## 0.8 实验与验收（V1–V7 沿用迭代 3；新增 V8–V11）

| 编号 | 验证问题 | 设计 | 队内通过线（初始，待 R5/R8 校准） | 失败时的剪枝 |
|---|---|---|---|---|
| V8 | E1 伪事件/本体事件是否可用，是否优于纯状态 | 5 个代表任务回放（PlugCharger、FoldTowel、PourOutMedicine/SyringeWaterTransfer、ConveyorSorting、OrganizePencilCase）；提取腕部 ROI 帧差/事件率/质心位移 + 本体事件；用夹爪开合、物体位移、失败段自动标滑脱/接触起始；对比状态-only、RGB-only、E1+状态；切片：透明/反光/低光/自运动/遮挡 | 滑脱/接触起始 AUROC ≥0.8 且相对状态-only ≥+5pt；误报 ≤5%；事件前端 <2ms、诊断 <5ms/chunk；事件触发减少 D1 调用 ≥20% 不明显丢检 | AUROC <0.75 或无提升/被光照自运动混淆 → 删除帧差前端，仅保留夹爪/EE/账本事件与 ROI 调度；R1/R3 不允许则只用无参数事件 |
| V9 | F1 残差-签名-隔离是否成立 | 成功/失败回放提取 498 残差；成功回合标定 \(\mu,S,h,\kappa\)；失败回合自动+人工抽审故障类（首轮 4–6 类：抓空、滑脱、接触错位/卡滞、运动学不可行、D1 漏检/误缺席、时序/陈旧 token）；测检测时间戳 AUROC、检测延迟（chunk）、隔离 top-1、误报、模糊组 | 检测 AUROC ≥0.85；隔离 top-1 ≥0.7（至少 4 类中 2–3 类可分辨）；误报 ≤5%；中位检测延迟 ≤2 chunks；模糊组有明确清单 | AUROC <0.8 或误报 >5% 或隔离 <0.6 → 只保留检测 + 三原语（重观察/降速/单边退让），不做归因；按任务簇留出验证泛化 |
| V10 | E1+F1 是否提升闭环任务 | R4 单任务 debug 通道（确认后）或高保真回放：4 插入 + 2 倒注 + 2 变形 + 2 动态/剥离（10 项），A/B 基线 vs +E1+F1；记录成功率、恢复成功、首次故障定位延迟、误干预/误退、超时 | 平均 +≥3pt 或至少 2 个任务 +≥10pt；无任务回退 >2pt；误干预 ≤10%；恢复成功 ≥60%（可恢复故障子集） | 无闭环增益或回退 → 只上 E1 或只上 F1 安全原语；若回放不可外推则等真实通道 |
| V11 | 延迟/动作统计/隐私合规 | 事件触发 vs 常开诊断；N=1/3 端口并发；测 p50/p95/p99、抖动、触发率、恢复动作统计/离群、日志审计、帧落盘检查；测试 token 陈旧/超时回退 | p99 不劣于迭代 3 基线；动作离群率不升；原始帧落盘 0、外网 0、跨端口状态泄漏 0；事件触发省 ≥20% 诊断算力 | 触发导致漏检/延迟变差 → 常开轻量残差 + 事件仅升级；不合规组件停用 |

观测提示：V8/V9 可离线完成；V10 依赖 R4/R8，未开放前只做高保真回放并标注外推限制；V11 需端侧计时与代码/抓包审计。所有阈值皆为初始猜测，不得写成官方结论。

## 0.9 信息缺口（R1–R11）

| 编号 | 未知项 | 为什么影响方案 | 取证方式 |
|---|---|---|---|
| R1 | 单模型/多模型边界：是否允许额外检测/诊断/事件编码网络、多个检查点、LoRA/adapter、外部/团队外模型；D3 跨机拆分/共享服务是否算一个模型；事件数据/仿真器预训练是否允许 | 决定 E1/F1 是规则+共享辅助头还是独立模块，D3 是否可用 | 官方规则手册原文 + 报名/开发群书面答复留档 |
| R2 | 得分点与权重：成功率、步骤分、语言/未见/背景/扰动泛化、时延/动作可信度如何计分；任务级 vs 簇级 | 决定 E1/F1 优化顺序、恢复阈值与是否值得牺牲时间做诊断 | 登录后评测细则、官方 FAQ、challenges 页动态得分点 |
| R3 | 数据/模型/事件数据许可：是否可用外部事件相机数据/仿真器、ER-1/WLA 许可、旧 UnifoLM-VLA-0 的 NC 限制、是否允许额外数据集打伪标签 | 决定 E1 离线教师/预训练与 D1 蒸馏合法性 | HF 模型卡、GitHub LICENSE、官方咨询 |
| R4 | 单任务不计分 debug：是否存在、预约次数/频率、反馈/视频、并发端口数 N、是否可重测 | 决定 V8–V10 真机样本量与 A/B 可行性 | 官方 profile/平台通知；搜索快照需复核 |
| R5 | 交互可信度：时延/波动/动作统计的具体统计方式与阈值、是否展示/计分；诊断/退让/重夹是否算动作异常 | 决定事件触发预算、恢复动作平滑与幅度上限 | README 后续版本 + 官方说明 |
| R6 | 未见物品/场景清单、5 类泛化操作定义、语言指令变体 | 决定 V9 留出任务簇与 V10 泛化任务选择、E1/F1 阈值外推边界 | 官方手册/数据集卡更新 |
| R7 | 真实排行榜/头部成绩公开时间与方法说明 | 决定竞品判断与阈值参考能否升级 | 排行榜页/官网公告 |
| R8 | 控制/标定：相机安装与映射、腕部外参（UNICALIB G1 eye-in-hand 验证范围）、控制频率、chunk 执行时钟、reset 语义、EE/关节目标绝对/增量、底层跟踪控制器/限位、pivot/base 行为、图像曝光/同步 | 直接决定 E1 腕部 ROI/滑脱证据、F1 残差阈值、D2 \(T_a\) 与恢复可行性 | 单任务通道实测 + 官方技术答疑 + 本地标定 |
| R9 | 隐私/合规：评测观测能否落盘/缓存 token、是否允许外网/第三方 API、录像/日志审查范围 | 决定 C3 边界、E1 事件统计与 F1 故障日志可保留字段 | 官方隐私/参赛条款 + 书面咨询 |
| R10 | 部署网络拓扑：评测端与提交服务位置、是否允许同 LAN/多机/互联网、RTT/抖动/带宽、N 是否已知、跨机 token 传输 | 决定 D3 方案 B 是否成立、C2′/E1 调度是否跨机 | 官方 FAQ/实测；README 仅确认可多机且端口需可达 |
| R11 | 事件/故障相关细节：官方是否允许外挂事件相机/外部传感器；图像帧率/曝光/时间同步；事件相机/外部事件数据能否离线用于预训练；恢复/人工介入是否允许 | 决定 E1 是否可能超越帧差代理、F1 恢复库是否含人工/上报选项 | 官方规则/技术答疑（与 R1/R8 合并提问） |

## 0.10 来源清单（官方复用 + 2026-12-25 新增检索）

**官方赛事/接口（沿用迭代 3，本轮未重核）**
- https://unibot.unitree.com/
- https://unibot.unitree.com/challenges.html
- https://unibot.unitree.com/profile.html
- https://unibot.unitree.com/leaderboard.html
- https://unibot.unitree.com/leaderboard_data.json
- https://unibot.unitree.com/runs.html
- https://github.com/unitreerobotics/unibot_submission
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json
- https://github.com/unitreerobotics/uni_calib
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- https://huggingface.co/unitreerobotics/UnifoLM-ER-1
- https://huggingface.co/unitreerobotics/UnifoLM-ER-Flow

**事件相机/瞬态接触**
- https://arxiv.org/abs/2503.04838
- https://arxiv.org/abs/2509.09546
- https://ieeexplore.ieee.org/document/11495271
- https://arxiv.org/abs/2502.05086
- https://arxiv.org/abs/2509.16550
- https://arxiv.org/abs/2604.04834
- https://arxiv.org/abs/2606.29384
- https://arxiv.org/abs/2612.14717
- https://arxiv.org/abs/2612.09639
- https://doi.org/10.1109/access.2021.3055619
- https://doi.org/10.1016/j.automatica.2018.12.006

**故障诊断/失败检测/恢复**
- https://banerjs.github.io/pdf/banerjs_aaai2019sss.pdf
- https://doi.org/10.1016/j.robot.2026.105611
- https://arxiv.org/abs/2612.16278
- https://arxiv.org/abs/2609.06508
- https://arxiv.org/abs/2609.04277
- https://arxiv.org/abs/2612.24820
- https://arxiv.org/abs/2612.16143
- https://arxiv.org/abs/2612.35168
- https://arxiv.org/abs/2612.06308
- https://arxiv.org/abs/2510.01389
- https://arxiv.org/abs/2510.01642
- https://arxiv.org/abs/2608.26645
- https://arxiv.org/abs/2609.14133
- https://arxiv.org/abs/2511.07081
- https://arxiv.org/abs/2506.09491

## 0.11 本轮总结

**一句话押注**：以 **E1 事件触发时间对比/瞬态证据** 喂给 **D1 任务条件可供性与 D2 位置型接触包络**，由 **F1 残差-签名-FDIR** 在 chunk 边界驱动 **B2′ 恢复与 C2′ 预算**，由 **C1′ 账本** 保持对象/进度状态；单点优先押 **F1**，因为即使无事件相机硬件或伪事件失效，F1 仍可基于现有位置/夹爪/账本/进度/时延残差检测故障并做安全恢复。

**本轮最大风险（一句话）**：E1 的 30Hz 帧差伪事件会把滑脱与光照/自运动/反光混淆，F1 的残差阈值与故障签名又可能在未见任务上失配，导致漏检或把正常执行误判为故障并触发错误退让/重抓，反而降低成功率。
<!-- ARTIFACT:END -->
