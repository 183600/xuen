<!-- IDEA:START -->
# 灵感循环 · UniBot 赛道 · 迭代 3（灵感词：目标检测 / 柔顺控制 / 云边协同）

> 检索日期：2026-12-25。承接迭代 2 的 C1★/B2★/C2★ 主线，本轮不推倒重来：把三个灵感词落成三个可测工作包——D1（目标检测 → 任务条件角色/可供性/缺席前端，并入 C1，形成 C1′）、D2（柔顺控制 → 无 F/T 的位置型接触包络，并入 B2，形成 B2′）、D3（云边协同 → 陈旧语义 token 慢路 + 本地快路，并入 C2，形成 C2′）。保留 B1/B3/B6/B9/C3，B5 仍归档待 R1。研究对象仍是宇树 UniBot 世界挑战赛（Unitree G1、32 项桌面任务、5 类泛化 × 每任务 10 次、单次 ≤180s、单模型通才赛道；赛制口径沿用上一版，待官方手册 R2 复核）。

> **本轮先纠偏五件事。** ①榜单仍空：2026-12-25 `leaderboard.html` 仍为「Coming Soon」，`leaderboard_data.json` 仍写 `"generated_from": "gen_leaderboard.py"`，占位任务含不在 HF 32 任务中的 "Open Pill Bottle"，首页百分比与详情视频均为随机占位，不能当真实头部成绩。②官方开放生态已换代：`UnifoLM-WLA-1.0-Base`（6B、64 任务、约 2,500 小时真机数据、支持两指和多款五指手、Apache-2.0；config 含 `action_horizon=30`、`max_delay=10`、`action_dim=54`；文档称单卡 24GB 可微调；action server 仅覆盖 Dex1）与 `UnifoLM-ER-1`（4B Qwen3-VL、500 万样本，覆盖检测/点预测/2D 轨迹/3D 检测/多图空间推理，Apache-2.0）、`UnifoLM-ER-Flow` 已开源；`UNICALIB v0.3.0` 支持 G1 系列腕部 eye-in-hand 与头部 eye-to-hand 标定，但 README 明示 G1 的 eye-to-hand 尚未真机验证。R3 许可信息随之更新。③`profile.html` 的搜索快照显示存在「计分多任务」与「不计分单任务 debug」两种模式，部分缓解 R4；但页面是 JS，预约次数、反馈与端口规则仍待确认。④接口与数据中**没有 force/torque/tactile 通道**；动作是双臂位置/关节目标、双夹爪开合与 7 维 `pivot`，控制空间在 `joint|ee` 中二选一；因此柔顺控制必须在位置指令空间实现，不能假设力/导纳接口。⑤提交 README 明确允许 N 个端口部署在一台或多台机器、允许共享推理后端（须处理并发与逐端口状态隔离），为 D3 提供工程依据；但单模型边界、外网/数据流与实测 RTT 仍属 R1/R10。飞书参赛手册仍需登录，具体得分点与泛化定义不可读。

## 一、三个词，三种「接口约束下的翻译」

- **目标检测 → 任务条件的角色/可供性/缺席证据。** 通用开放词表检测器输出「瓶子/插头」还不够；本赛需要的是「哪个对象是 target、哪个是 destination、可抓/可插的部位在哪、何时被遮挡、是否已被挪走」，并在透明/反光物体（试管、注射器、插头）与 distractors 下可靠。公开证据：AnomNOVIC 用 MAE 异常提议 + 实时无提示开放词表分类器，已知工作区无候选类时 47.1 AP / 57.5 AP50、有候选类时 59.0 / 72.5 AP50，48 物体野外测试 82.6%（arXiv:2606.26829），对应「工作区里多了/少了东西」；OVAL-Grasp 用 LLM+VLM 选任务相关部件，部件选对 95%、抓对可供性区域 78.3%、杂乱遮挡下部件选择 80%（arXiv:2511.20841），但实现重、不能直接上在线关键路径；部分观测语言抓取在深度补全后 9/10 vs 3/10，失败仍来自出视野、VLM 语义与深度噪声/反光（arXiv:2603.07866）；OpenAfford 证明部件级开放词表 3D 可供性可行（arXiv:2603.17647）。**翻译**：离线用 ER-1 + 回合内夹爪闭合/物体运动/EE 轨迹自动挖掘角色、部件关键点与缺席标签，在线只跑轻量任务条件检测/跟踪头；检测只提供带不确定性的证据，由 C1 账本做时序裁决，避免单帧检测器直接把「看不见」写成「已消失」。
- **柔顺控制 → 无 F/T 的位置型柔顺包络。** 公开的接触丰富 VLA 几乎都自带力/触觉或低频阻抗接口：CompVLA 从 RGB+语言预测时变刚度矩阵与虚拟位移（arXiv:2609.23614）；HumanoidVLM 在 Unitree G1 上用第一视角 RGB 检索笛卡尔阻抗参数与夹爪配置，14 场景检索准确率 93%、z 轴误差约 1–3.5 cm（arXiv:2601.14874）；CompliantVLA-adaptor 用 VLM 调可变阻抗并以实时 F/T 限力（arXiv:2601.15541）；PaCo-VLA 把 VLA 输出当柔顺提议、由高频 passivity shield 守接触（arXiv:2606.00515）；CC-VLA 与 TAO-Force 都显式区分自由相慢位置与接触相干/快导纳，并依赖 F/T（arXiv:2609.05832、arXiv:2609.18497）；跨灵巧手工作同样需要校准后的 effort/torque 接口（arXiv:2606.15516）；CHIP 表明人形可通过自适应柔顺完成用力操作（arXiv:2512.14689）。**翻译**：UniBot 只有位置/开度与本体状态，所以把柔顺写成「chunk 级接触相估计 + 固定 chunk 内预置的安全动作管 + chunk 边界单边退让/微搜索」：用指令-实测残差、夹爪指令-开度差、EE 速度突变、物体相对位移作接触代理；自由相正常推进，接触相自动降速、微摆/微旋转找入位；残差持续或超限时，下一 chunk 沿进入轴退一小步、换角度或重夹，绝不硬顶；同时避免高频抖动触发官方对动作统计规律的异常判定。
- **云边协同 → 不阻塞快路的陈旧语义 token。** 公开证据：RoboECC 做模型-硬件协同切分与网络自适应，最高 3.28× 加速、开销约 2.55%–2.62%（arXiv:2603.20711）；ActECC 利用 action chunk 可用范围与延迟感知重规划，每动作时延最多 -27.4%、云端调用 -45.1%（arXiv:2603.07949）；CRC 让云端 VLM 只回少量压缩 latent token、端侧小 VLA 结合最新观测出动作，LIBERO-Long 每秒只查云端一次仍 91%（arXiv:2612.00984）；CloudEdgeVLA 训练时配对当前/随机延迟帧，40 步延迟窗口下仍 66.7%–79.7% 成功、基线最多 35.8%（arXiv:2608.00569）；ComVLA 用语言引导把视觉 token 从 512 压到 32，计算 -74%、时延 -22%，成功率仅 -1.5pt（arXiv:2609.07838）。**翻译**：默认全本地；只有规则允许且实测证明 p99/并发受益时，才在局域网放「慢语义云端」（共享 WLA-1.0/ER-1 骨干，低频输出角色、可供性、子目标/计划 token，带时间戳与年龄），每端口本地保留「快动作边」（小动作头/蒸馏策略 + D1 检测跟踪 + D2 包络 + C2 反应预算）；慢路异步、可丢、训练时即容忍陈旧，失效自动退化本地；原始帧不出边端主机，也不让跨网逐层切分进入每步关键路径。

## 二、公开证据收敛出的缺口

1. **检测缺「任务语义 + 缺席/遮挡 + 部件可供性」的统一输出**，而大 VLM/开放词表检测器推理过慢（OVAL-Grasp 类路线重，ER-1 4B 也不适合每帧在线）；需要用回合数据自动挖掘检测监督并把教师蒸馏到小头。
2. **柔顺方法默认有 F/T 或低频阻抗接口**，UniBot 只有位置目标与开度反馈；没有接触相与位置包络的适配，现有方法无法直接落地，硬编码力控又没有传感反馈。
3. **云边方法默认网络能承载逐帧切分或高频云端查询**；本赛记录每次响应时延与抖动，且 chunk 不可中途撤回；逐帧跨网同步会把不可控抖动塞进 p99。
4. **官方基座已强**：WLA-1.0 把 64 任务与约 2,500 小时真机数据压进 6B 单模型；队内边际收益不宜再重复造通用 VLA，而应集中在「检测/可供性前端 + 无 F/T 柔顺 + 时延预算」这些基座未直接解决、可独立消融的接口层。

## 三、清单深化与修剪（v3）

| 编号 | 决策 | 本轮变化 |
|---|---|---|
| D1 ★ | 新增·并入 C1 | 任务条件角色/可供性检测 + 缺席/遮挡证据；ER-1 离线教师 + 回合自动标签 + 端侧小检测/跟踪头（可蒸馏进共享视觉骨干）；C1 升级为 C1′ |
| D2 ★ | 新增·并入 B2 | chunk 级本体接触相估计 + 位置型安全动作管 + chunk 边界单边退让/微搜索；B2 升级为 B2′ |
| D3 ◐ | 新增·并入 C2（条件性） | 异步陈旧语义 token 云边慢路 + 本地快路 + 延迟训练/回退；C2 升级为 C2′；默认全本地 |
| C1 ★ | 保留·升级为 C1′ | 持久 3D 角色账本 + 冲突门；以 D1 的角色/可供性/缺席证据为前端，缓解透明/反光与角色歧义 |
| B2 ★ | 保留·升级为 B2′ | ee 意图 + IK/腰部/碰撞接地；加入 D2 接触包络、降速与退让，不再只是运动学派生 |
| C2 ★ | 保留·升级为 C2′ | 反应预算；本地优先服务与 D3 陈旧 token 接入规则（TTL、可丢弃、不阻塞） |
| B1 ◐ | 保留·收口 | 进度头 + 几何谓词；D1 部件/可供性关键点可作谓词标签，但在线 best-of-N 仍禁用 |
| B3 | 保留·修剪 | 背景/干扰物/光照/遮挡增广；为 D1 生成遮挡/缺席硬负样本，不做全场景合成 |
| B6 | 降级 | 世界模型只做离线反事实增广；不进在线关键路径 |
| B9 | 保留·低优先 | 失败归因新增「检测缺席误判/接触相误判/退让无效/陈旧 token」符号标签；不存原始帧 |
| C3 | 保留·合规约束 | 原始帧零留存、不出主机；D3 只传压缩 token 且默认关闭外网 |
| B5 | 归档·待 R1 | 多 adapter/MoE 合规未知；D3 的拆分/共享是否算单模型需先问清 |
| B4/B7 | 并入 C1 | 干扰恢复只在 chunk 边界；账本角色槽 + D1 缺席证据 |
| B8/B10 | 并入 C2 | 快慢系统与 chunk 长度仍属同一反应预算；D3 只改变慢路位置 |

**为什么把三词落成 D1/D2/D3 而不是另立三条主线**：C1/B2/C2 已是「状态→动作→时延」三段式，D1/D2/D3 分别补三段最痛的缺口（检测的角色/缺席语义、动作的接触柔顺、服务的延迟分层）。清单从迭代 2 的 9 项（含归档）扩为 12 项（含归档），但新增仅 3 项且都并入既有链路，不增加在线并行分支。

## 四、形式化小件（490–495）

490. **角色化检测证据**：\(\mathcal O_t=\{(\rho_k,b_k,p_k^a,\kappa_t^k,\pi_t^k,v_t^k,\alpha_t^k)\}_{k=1}^{K}\)，其中 \(\rho_k\in\{\text{target},\text{destination},\text{support},\text{distractor}\}\)，\(b_k\) 为框，\(p_k^a\) 为部件/可供性关键点，\(\kappa_t^k\) 为部件标签（抓/插/倒/拉/拉链），\(v_t^k\) 为可见度，\(\alpha_t^k\in[0,1]\) 为缺席证据；检测为任务条件 \(f_\theta(o_t,l,\mathcal M_{t-1})\to\mathcal O_t\)，只作 C1 观测，不直接覆盖账本。
491. **缺席/遮挡判定与账本更新**：分开估计 \(P(\text{removed}\mid \mathcal D_{t-m:t},o_t)\) 与 \(P(\text{occluded}\mid\mathcal D_{t-m:t},o_t)\)；需连续 \(m\) 个关键帧证据一致或腕相机本地验证后才把对象标为「被挪走/不在」，单帧丢失只降 \(v_t^k\)；账本按证据权重做协方差/置信度更新，冲突时保留槽并触发重观察。
492. **接触相估计（位置代理）**：\(r_t=\|q^{\text{cmd}}_{\text{last}}-q^{\text{meas}}_t\|_\Sigma+\lambda_g|g^{\text{cmd}}_{\text{last}}-g^{\text{meas}}_t|+\lambda_v\|\Delta v^{ee}_t\|+\lambda_o\|\Delta p^{obj}_t\|\)，接触指标 \(c_t=\mathbb 1[r_t>\tau_{\text{con}}\ \text{or}\ \text{gripper stall}]\)；用阶段状态机 \(z_t\in\{\text{free},\text{approach},\text{contact},\text{insert/deform},\text{withdraw}\}\) 平滑切换；阈值逐臂/逐任务离线标定，避免把 VLA 动作噪声误判为接触。
493. **位置型安全动作管**：名义 chunk \(u_{t:t+T_a}\) 在接触/插入阶段变换为
\[
a_s=\operatorname{Proj}_{\mathcal X_{\text{safe}}}\big(u_s+\Delta^{\text{probe}}_{s;\theta_c}\big),\quad
\|\dot a_s\|\le v_{\text{stage}}(z_s),\quad |\Delta^{\text{probe}}_s|\le\delta_p
\]
其中 \(\Delta^{\text{probe}}\) 为预置微搜索（小螺旋/小角度/夹爪开合斜坡）；因同一 chunk 内不能中途改道，限速与试探在发出前已写入整段 chunk，保证「即便接触也与预期偏差有界」；\(T_a\) 在 metadata 固定，不能按阶段切换。
494. **chunk 边界单边退让/重试**：若 \(c_t=1\) 且残差/进度条件不满足，则下一 chunk
\[
a_{t+1:t+1+T_a}=\operatorname{Proj}\big(\alpha u_{t+1:t+1+T_a}+(1-\alpha)\,\mathrm{Retreat}_{\hat n,\delta}\big)
\]
沿进入/插入轴退 \(\delta\in(0,\delta_{\max}]\)，可叠加小幅旋转、换抓或另一臂稳持；\(\alpha\) 由退让深度与阶段决定；约束误触率 \(\le\varepsilon_{fp}\)、退让距离上界 \(\delta_{\max}\)，防止把已完成插入拉脱。
495. **陈旧语义接口与联合押注**：云端慢路返回带时间戳的压缩语义 token \(z_\tau=f_\psi(o_\tau,l)\)，边端策略 \(\hat a_t=g_\phi(o_t,z_\tau,c_t,\mathcal M_t)\)，\(\Delta_t=t-\tau\)；训练时随机采样延迟 \(\Delta_t\) 并加 token dropout，在线若 \(\Delta_t>T_{\text{TTL}}\) 则丢弃并本地回退。联合目标：
\[
\max\ \mathbb E[\text{Score}]\quad\text{s.t.}\quad
\operatorname{p99}(\tau_{\text{get\_action}})\le B_{\text{lat}},\
\text{接触误退}\le\varepsilon_{fp},\
\text{C3 隐私边界},\
\text{R1/R2 合规}.
\]
本轮押注：\(\arg\max=\mathrm{D1}\times\mathrm{D2}\times\mathrm{C2'}\)——C1′ 承接 D1 状态，B2′ 执行 D2 包络，D3 仅在规则允许且实测 p99/并发确实受益时作为 C2′ 的部署选项；若只能押单点，押 **D2**。

## 五、下轮迭代纪律

- **深化**：①D1：用 ER-1 在 PlugCharger、ArrangeTestTubes、FoldTowel、ConveyorSorting、OrganizePencilCase 关键帧生成角色/部件/3D 框伪标签，与回合夹爪闭合/物体位移自动标签对账；训练端侧小检测/关键点头，单测透明/反光与缺席切片。②D2：从成功/失败回放提取「指令-实测残差、夹爪开合差、速度突变」分布，标定接触相阈值；先离线回放，再在单任务不计分通道（R4 确认后）做 4 插入 + 2 倒注 + 2 形变任务 A/B。③D3：本机/同 LAN 双进程模拟云端慢路，扫描延迟 0–10 个 chunk，对比本地 vs 陈旧 token vs fresh token，N=3 端口并发测 p99。④C2′：把 WLA-1.0 原生 `action_horizon=30` 纳入 T_a 扫描——可只回传其预测前缀以压缩盲区，但需测重复调用代价。
- **修剪**：若 D1 端侧检测在腕部小物体/透明物上角色 F1 <0.7 或耗时 >30ms/帧，则只保留 ER-1 离线伪标签训练 C1 的角色先验，不在线跑检测头；若接触代理离线 AUROC <0.75 或误退让 >10%，D2 退化为「固定降速 + 安全退出 + 重抓模板」，不宣称柔顺；若 D3 让 p99 上升或规则/网络不允许，C2′ 保持单机本地并删除慢路；若 R1 禁止额外检测网络或拆分模型，D1 改为共享骨干辅助头，D3 只做单机多进程。
- **准入判据**：每个点须回答「提高 32 任务成功率/步骤分，或降低时延抖动/合规风险」；D1 以检测/缺席指标与至少 1 个遮挡/未见任务的闭环增益准入；D2 以接触丰富任务 A/B 与安全指标准入；D3 只按 p99/并发/成本准入，且不得降低离线成功率或引入规则风险。

**本轮最大风险（一句话）**：D2 的无 F/T 位置代理可能分不清真实接触与 VLA 动作误差、夹爪间隙和摩擦，导致接触相误判与退让抖动；若离线区分度不足，柔顺包络会退化为保守降速而拿不到接触任务增量。

**一句话押注**：以 **D1 角色化可供性检测** 喂给 **C1′ 持久对象账本**，以 **D2 位置型柔顺包络** 驱动 **B2′ 执行**，以 **C2′ 本地优先、云边可选的延迟预算** 守住 p99；单点优先押 **D2**——它是官方基座与现有论文都未直接覆盖、且 UniBot 位置接口约束最迫切的缺口。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · 迭代 3（目标检测 / 柔顺控制 / 云边协同）

> 检索日期：2026-12-25。以下外部链接均于当日检索；本区整体覆盖上一版产物区，保留 B1–B10/C1–C3 编号脉络，新增 D1–D3，形式化编号续 490–495。研究结论用于队内方案筛选，**不是**官方规则解释；赛制、得分点、排行榜与部署约束以官方后续发布为准。

## 0.1 一页事实卡

| 项 | 已核实内容 | 来源（2026-12-25 检索） |
|---|---|---|
| 赛事 | 宇树 UniBot 世界挑战赛；Unitree G1；单次 ≤180s；通才单模型赛道；世界模型/VLA 均可 | https://unibot.unitree.com/ |
| 任务 | 32 个桌面操作任务，8 个自然簇；每任务 5 类泛化（口径沿用上一版，操作定义待 R6） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| 数据量 | HF collection 实时统计 33,276 episodes（官网口径 32,000 / 169 小时；约 969–1,533 episodes/任务）；LeRobot v3.0；AV1 480×640@30fps；Apache-2.0 | 同上；https://unibot.unitree.com/ |
| 观测 | 4 路 480×640 RGB：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；状态含双臂 7 维、EE pose（base 系 xyz+rpy）、双夹爪开度、`lower_body` 15 维、语言指令；D435 图像不在在线观测目录 | https://github.com/unitreerobotics/unibot_submission ；数据字段见 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json |
| 无 F/T | 在线观测与动作目录中无 force/torque、无 tactile、无电流；动作是目标位姿/关节、夹爪与 `pivot`（7 维） | 同上（README §2–§3） |
| 数据标定 | 头部双目已 rectified，`meta/info.json` 含 K/畸变/R/T；腕相机仅内参、无 wrist-to-EE 外参；UNICALIB v0.3.0 支持 G1 系列腕部 eye-in-hand 与头部 eye-to-hand，但 README 明示 G1 eye-to-hand 尚未真机验证 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json ；https://github.com/unitreerobotics/uni_calib |
| 动作接口 | `control_space` 二选一：`joint`（左右臂各 7 维）或 `ee`（左右 EE 目标位姿各 6 维）；共享键含左右夹爪 `[1]` 与 `pivot` `[7]`；每键形状 `(T_a, …)` | https://github.com/unitreerobotics/unibot_submission |
| 接口硬约束 | `obs_delta_indices` 同时选键和叠帧；`image_resize` 在评测端缩放；`action_chunk_size` 为 metadata 固定值；返回 chunk 顺序执行，**不能中途观察或撤回**；`meta.token` 每一步都要带回 | 同上 |
| 并发与部署 | 暴露 N 个连续端口（8765 起）；README 明确允许端口分布在一台或多台机器、允许共享推理后端，但必须并发安全、逐端口状态隔离、对外可达；官方记录每步响应时延、波动与动作统计规律 | 同上 |
| 新官方模型 | `UnifoLM-WLA-1.0-Base`：6B、64 任务、约 2,500 小时真机数据、两指+多款五指手；Apache-2.0；文档称单卡 24GB 可微调；config `action_horizon=30`、`max_delay=10`、`action_dim=54`；action server 仅 Dex1。`UnifoLM-ER-1`：4B Qwen3-VL、500 万样本，检测/点/2D 轨迹/3D 检测/空间推理（RefSpatial 61.7、Where2Place 82.0、Pixmo-Point 73.8、EmbSpatial 88.9、RoboSpatial 73.1）；Apache-2.0。`UnifoLM-ER-Flow` 同日开源 | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base ；https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-ER-1 ；https://huggingface.co/unitreerobotics/UnifoLM-ER-Flow |
| 评测模式 | `profile.html` 搜索快照显示存在「计分多任务」与「不计分单任务 debug」；页面为动态 JS，预约/反馈规则待确认（部分缓解 R4） | https://unibot.unitree.com/profile.html （快照；待复核） |
| 榜单 | 真实排行榜未发布；首页、`leaderboard_data.json`、详情视频仍为占位 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/leaderboard_data.json |
| 规则细节 | 得分点/权重、时延阈值、泛化定义、单模型边界、部署网络与隐私条款仍未知；列为 R1–R10 | 见 0.9 |

## 0.2 榜单纠偏：为什么不能写「榜首 <30%」

- `leaderboard.html` 仍覆盖「Coming Soon」；`runs.html` 的详情视频标注 "Placeholder video"；`details.html?...` 的说明写 "Placeholder text describing the model's approach..."。
- `leaderboard_data.json` 顶层仍有 `"generated_from": "gen_leaderboard.py"`；页面注释说明这是随机生成、仅为遮罩背景的占位榜单。
- 占位行包含真实模型名（MolmoAct2、DreamZero、π0.5、Wall-OSS-0.5 等），但数值随机，且占位任务名出现 "Open Pill Bottle"，不在 HF 32 任务中。
- 结论：这些数据只能说明「预计会有 VLA / WMA / 大模型基座参赛」的路线画像，不能用于推断真实 SOTA 或泛化差距；真实比较等 R7，当前以论文/模型卡为代理证据并标注任务集不同、不可直接横比。

## 0.3 接口给了哪些自由度，哪些是硬约束

| 接口项 | 机制 | 对 D1/D2/D3 与主线的约束/机会 |
|---|---|---|
| `control_space` | `joint` 或 `ee` 二选一，metadata 固定 | `ee` 便于跨任务与位置包络（D2 可直接读 EE 目标-实测残差）；`joint` 更利于关节限位/接触打磨；同一轮不能切换 |
| `obs_delta_indices` | 键决定「发什么」，值决定叠帧 | D1 只需低频关键帧；D2 需要状态至少 `[-2,0]` 算速度/残差；C2 用它做输入预算 |
| `image_resize` | 评测端预缩放 | 头部/腕部可分别降采样；透明小物体与插头需要保留腕部近景精度，按 V4/V5 扫描 |
| `action_chunk_size` | metadata 固定 `T_a`；评测端顺序执行完再调用 | 不能中途撤动作：D2 的试探/限速必须写入整段 chunk，退让只能在下一 chunk；C2 需要与 `T_a` 联合选型 |
| 共享键 `pivot` / 夹爪 | 双臂模式都必须返回左右夹爪与 7 维 pivot；夹爪开度可读回 | D2 用夹爪指令-实测开度差作接触/滑脱代理；pivot 可做姿态/撤离配合，但 base 行为受 R8 限制 |
| 无 F/T / 触觉 / 电流 | 数据与接口无力和触觉通道 | **D2 的核心约束**：只能用位置包络、残差/开度代理与边界退让，不能做真实力闭环；不得宣称力控保证 |
| 4 路相机 | 在线名为 `cam_*_high` / `cam_*_wrist`；数据名为 `head_stereo_*` / `wrist_*` | D1 用头部双目做 3D、腕部做局部验证；相机映射与同步待 R8；D435 不可依赖 |
| N 端口与多机 | 8765 起连续 N 端口；可多机/共享后端；须逐端口隔离且对外可达 | D3 的工程基础；但单模型规则（R1）与网络条件（R10）未明，默认仍单机本地 |
| 可信度记录 | 记录每步响应时延、波动、动作统计规律，可能展示 | C2 以 p99/抖动/动作离群率为约束；D2 的微搜索必须平滑、有界，避免被判动作异常 |
| policy 类 | `metadata`/`get_action`/`reset`；每步返回 `meta.token` | 仅首次/reset 可做初始化与清状态；多端口必须独立实例或显式隔离状态 |

## 0.4 真实 32 任务与 8 簇（标注本轮相关性）

| 簇 | 数量 | 任务（HF 仓库名后缀） | 主导技能 | 本轮相关性 |
|---|---:|---|---|---|
| 插入/连接 | 4 | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock | 6-DoF 对齐、接触、微调 | D1 部位/轴向；D2 最高优先 |
| 堆叠 | 2 | StackBowls, PaperCupStacking | 放置稳定、双臂协同、语义次序 | D1 角色/放置区；D2 缓放/抬离 |
| 排列/整理 | 9 | ArrangePlates, ArrangeTestTubes, ColorArrangement, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, PlacePhotoFrame, SpellRobot | 类别/属性排序、长程规划、细长物体 | D1 小物/多实例/角色；D2 抓取斜坡 |
| 收纳/抓放 | 7 | StoreCups, StoreEarphones, StorePaddle, PickOutBatteries, FruitCollection, FruitSorting, ToolboxStorage | 抓取多样性、容器约束、属性分组 | D1 未见/干扰物/缺席；D2 轻放 |
| 包装/装填 | 3 | PackDoll, PackBag, PackPhone | 多阶段放置、袋/盒形变、空间关系 | D1 形变容器/目标区；D2 双手协同 |
| 变形/悬挂 | 3 | FoldTowel, ZipUp, HangCup | 双手形变、拉链接触、挂钩对齐 | D1 部件关键点；D2 最高优先 |
| 倒注/液体 | 2 | PourOutMedicine, SyringeWaterTransfer | 透明/反光、倾倒、双手配合 | D1 透明/反光；D2 最高优先 |
| 动态/剥离 | 2 | ConveyorSorting, RemovePinnedNote | 传送带时变、剥离、扰动恢复 | D1 时变/缺席；D2 剥离/动态 |
| 合计 | **32** | 与 HF collection 一致；不含占位 "Open Pill Bottle" | — | — |

来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （2026-12-25 检索）。实际仓库统计 33,276 episodes 与官网口径 32,000 略有差异，以仓库实时元数据为准。D2 优先覆盖「4 插入 + 3 变形/悬挂 + 2 倒注 + 2 动态/剥离」共 11 项接触丰富任务；D1 覆盖全部 32 项并与 B3 的未见/遮挡测试配合。

## 0.5 v3 清单：决策总表

| ID | 决策 | 一句话 | 主要依据 |
|---|---|---|---|
| D1 ★ | 新增·并入 C1 | 任务条件角色/可供性/缺席检测前端，ER-1 离线教师 + 回合自动标签 + 端侧小头 | AnomNOVIC/OVAL-Grasp/OpenAfford；ER-1 空间能力；透明/反光痛点 |
| D2 ★ | 新增·并入 B2 | 无 F/T 的 chunk 级接触相 + 位置型安全动作管 + 边界单边退让 | 接触丰富任务占比高；现有柔顺 VLA 假设 F/T/阻抗；官方接口仅位置 |
| D3 ◐ | 新增·并入 C2（条件性） | 异步陈旧语义 token 慢路 + 本地快路；默认全本地 | RoboECC/ActECC/CRC/CloudEdgeVLA/ComVLA；N 端口与 p99 记录 |
| C1 ★ | 保留·升级 C1′ | 持久 3D 角色账本 + 冲突门，接入 D1 证据与缺席判定 | POT-VLA 真机证据；本赛四相机+本体；透明/反光 |
| B2 ★ | 保留·升级 B2′ | ee 意图 + IK/腰部/碰撞接地 + D2 接触包络 | 接口原生 ee 目标；G1 冗余关节；chunk 不可中断 |
| C2 ★ | 保留·升级 C2′ | 反应预算 + 本地优先服务 + D3 token TTL/回退 | 官方时延/抖动记录；WLA 原生 horizon 30 与固定 T_a 冲突 |
| B1 ◐ | 保留·收口 | 进度头 + 几何谓词；D1 关键点作标签；在线 best-of-N 禁用 | 得分点未知；在线选样放大时延 |
| B3 | 保留·修剪 | 背景/干扰物/光照/遮挡增广；为 D1 造硬负样本 | 数据背景/物体有限；预训练不解决细粒度 |
| B6 | 降级 | 世界模型只做离线反事实增广 | 视频误差→动作误差；在线成本高 |
| B9 | 保留·低优先 | 符号化失败归因（含接触/检测/陈旧 token 标签） | 与 C3 一致；成本低 |
| C3 | 保留·合规约束 | 零留存/不出主机/人类仅占据掩码；D3 只传 token | 隐私与规则约束；非提分项 |
| B5 | 归档·待 R1 | 多 adapter/MoE 合规未知 | 单模型边界未定 |
| B4/B7 | 并入 C1 | 干扰恢复在 chunk 边界；账本角色槽 + 缺席证据 | chunk 不可撤回 |
| B8/B10 | 并入 C2 | 快慢系统与 chunk 长度统一为反应预算；D3 只换慢路位置 | 官方固定 chunk 与时延记录 |

### D1 ★ 任务条件角色/可供性检测与缺席证据（并入 C1 → C1′）

- **动机与缺口**：VLA 与手写角色表容易在「哪个是目标/目的地」「透明或反光物体在哪」「遮挡后是否已被挪走」「干扰物」上出错；通用检测器的类别标签也不等于任务可供性（抓柄、插头端面、拉链头、瓶口、杯柄）。公开证据：AnomNOVIC 用 MAE 异常提议 + 实时无提示开放词表分类器实现已知工作区异常识别（无候选类 47.1 AP / 57.5 AP50，有候选类 59.0 / 72.5 AP50，48 物体野外 82.6%，arXiv:2606.26829）；OVAL-Grasp 用 LLM+VLM 做任务相关部件选择（部件 95%、可供性抓取 78.3%、杂乱遮挡部件选择 80%，arXiv:2511.20841）；部分观测语言抓取在深度补全后 9/10 vs 3/10，失败来自出视野、VLM 语义与深度噪声/反光（arXiv:2603.07866）；OpenAfford 验证部件级开放词表 3D 可供性（arXiv:2603.17647）；官方 ER-1 4B 在检测/点预测/3D 检测/空间基准上表现强（RefSpatial 61.7、Where2Place 82.0、Pixmo-Point 73.8、EmbSpatial 88.9、RoboSpatial 73.1），是天然的离线教师。
- **与已有方案差异**：不是再训一个通用检测器；是①用回合日志自动生成任务角色/部件/缺席监督；②用 ER-1 做语义教师、蒸馏到端侧小头；③输出「证据与不确定性」交 C1 做时序裁决；④缺席与遮挡分离判定；⑤优先把检测头蒸馏进策略共享视觉骨干，以规避 R1 的单模型边界。
- **技术路径**：
  1. **回合自动标签**：对每个 episode 读取夹爪开合事件、EE/关节轨迹、物体像素/特征运动（可用离线分割/跟踪器）与语言指令，自动标出：随夹爪移动的 target、最终放置区域 destination、未被触碰的 distractor、支撑面 support；夹爪闭合时的 EE 位置投影为抓取可供性点；插入/倒注/拉链等动作轨迹给出接近/操作轴。ER-1 在抽样关键帧上给出类别、框、点、3D 框与关系，二者对账后人工抽审小批（每任务约 100–200 帧）修正。
  2. **本体/角色定义**：\(\rho\in\{\text{target},\text{destination},\text{support},\text{distractor}\}\)；部件标签 \(\kappa\in\{\text{grasp},\text{insert},\text{pour},\text{pull},\text{zip},\text{handle},\text{rim}\}\)；输出框、2D 部件点、可见度与缺席证据；有立体匹配时再把框/点三角化为 base 系 3D 均值与粗略协方差；深度空洞时保留 2.5D 屏幕坐标 + 单目尺度先验，交 C1 与腕部验证。
  3. **端侧小头**：任务条件查询（语言嵌入 + 上一帧账本角色先验）→ 轻量开放词表检测/关键点/缺席头；若 R1 要求单模型，则作为策略视觉骨干的多任务辅助头（角色分类/框回归/关键点热图/缺席二分类），不额外加载独立网络。训练损失含角色 CE、框 L1/CIoU、关键点热图 MSE、缺席 BCE、遮挡判别；硬负样本来自 B3 的遮挡/删除/干扰物增广与真实错例。
  4. **在线调度**：只在 chunk 边界对最新帧（可每 1–2 个 chunk）运行检测头，中间用轻量跟踪；高不确定/透明/小物体区域用腕部局部裁剪验证；缺席判定进 C1 的时序门（连续证据或腕部确认），单帧丢失只降可见度。
  5. **可供性到控制**：向 D2 提供接近/插入轴与抓取点，向 B1 提供谓词标签（对齐、插入深度、抓持、放置）；向 C1 提供对象 token 的结构化角色/关键点/置信度。
- **可行性/资源**：ER-1 已开源（Apache-2.0，注意 R1/R3 是否允许离线伪标签与非商用/外部数据）；离线先做 5k–20k 关键帧抽样即可验证标签 schema，单卡 24–48GB 可完成教师推理；学生头训练约 1–2 GPU 天；在线目标每关键帧 ≤30ms（按目标硬件实测，或复用策略视觉特征后接近零额外成本）。原版 OVAL-Grasp/4B ER-1 不进入每步关键路径。
- **落地步骤**：P0 定义角色/部件/缺席标签规范与坐标 → P1 在 PlugCharger、ArrangeTestTubes、FoldTowel、ConveyorSorting、OrganizePencilCase 各抽 200–500 关键帧跑 ER-1 + 自动标签对账 → P2 训练学生头，测透明/反光/小物/遮挡/未见切片 → P3 接入 C1 做离线 replay → P4 与无 D1 的 C1/策略 A/B → P5 若 R1 允许再做独立/共享骨干与端口集成。
- **风险与止损**：ER-1 伪标签偏差与长尾部件漏标；透明/反光与微小物体；单帧缺席误报导致抖动；在线耗时或重复编码；R1 单模型/外部模型限制。止损：若角色 F1 <0.7、缺席召回 <0.75 或在线 >30ms/帧，则 D1 只保留离线标签/角色先验供 C1 与 B1 使用，不在线跑检测头；若双臂腕部外参不可得，腕部只做 2D 局部证据，不做 3D 融合。
- **准入判据**：至少 1 个遮挡/未见/透明任务闭环提升 ≥5pt，或离线检测/缺席指标达标且在线预算不超；否则不上线。

### D2 ★ 位置型柔顺包络与本体接触相（并入 B2 → B2′）

- **动机与约束**：接触丰富任务占 32 项中至少 11 项（插入 4、变形/悬挂 3、倒注 2、动态/剥离 2），而 UniBot 观测/动作无 F/T、无触觉、无电流，动作是绝对目标（EE 或关节）+夹爪+`pivot`；评测端顺序执行固定 `T_a` 后才会再次调用 `get_action`，chunk 内无法根据新观测改道。D2 因此不能做真实导纳/力控，只能把「柔顺」实现为**位置指令塑形 + 接触相估计 + chunk 边界恢复**。
- **公开证据**：CompVLA 用 RGB+语言预测刚度矩阵与虚拟位移，经几何阻抗执行，说明接触任务收益来自「何时让、让多少」而非纯运动（arXiv:2609.23614）；HumanoidVLM 在 G1 上用 RGB 检索笛卡尔阻抗参数，14 场景检索准确率 93%、z 轴误差约 1–3.5 cm（arXiv:2601.14874）；PaCo-VLA 把网络输出降为柔顺提议并由高频 passivity shield 保护，提示「慢 VLA 提议 + 快安全层」的分工（arXiv:2606.00515）；TAO-Force/CC-VLA 的接触门控快慢分支与 CompliantVLA-adaptor 的阻抗自适应证明接触相显式建模有价值（arXiv:2609.18497、arXiv:2609.05832、arXiv:2601.15541）；跨手工作强调接触/载荷信号需要校准后才能跨本体使用（arXiv:2606.15516）；CHIP 显示人形可用自适应柔顺完成用力任务（arXiv:2512.14689）。**但这些工作依赖 F/T、触觉或可设阻抗的底层控制器**，UniBot 需做位置接口下的近似。
- **技术路径**：
  1. **离线接触挖掘与阈值标定**：对训练 episodes 对齐命令动作与下一帧观测状态，计算 EE/关节跟踪残差、夹爪指令-开度差、EE 速度/加速度突变、物体相对 EE 位移；用夹爪闭合、物体随动、插入深度/倾倒角度变化等弱标签划分自由/接触阶段，人工抽审小批；分任务、分臂统计残差基线与方差，设接触阈值 \(\tau_{\text{con}}\)。若某任务残差与阶段无区分度，直接放弃该任务接触头。
  2. **在线接触相估计（chunk 级）**：输入最近 2–3 帧状态（`obs_delta_indices` 提供）、上一 chunk 末命令、夹爪开度、D1 对象/可供性点、语言任务嵌入；输出接触概率与阶段 \(z_t\in\{\text{free},\text{approach},\text{contact},\text{insert/deform},\text{withdraw}\}\)，带迟滞与最小保持时间；优先规则+逻辑回归/小 GRU，而非大模型，保证 <2ms。
  3. **阶段条件位置包络**：在发出整段 chunk 前，根据当前阶段选择/缩放 nominal 轨迹 \(u_{t:t+T_a}\)：
     - 自由/接近：正常限速，按 D1 关键点预对齐抓取/插入轴，夹爪张开；
     - 接触/插入：降低平移/旋转速度上限，插入步长变小；可在 chunk 内预置小幅侧向螺旋/微倾搜索（初始幅值约 2–4mm、角度 ≤3–5°，按 V3/V4 标定），夹爪开合用斜坡而非跳变；
     - 倒注：慢速倾角阶梯 + 保持停顿，另一臂稳持/接应，避免持续增大倾角；
     - 变形/拉链/折毛巾：双臂相对位姿渐进变化、夹爪闭合斜坡，检测滑脱（夹爪开度差持续偏大）则重夹；
     - 放置/堆叠：末期缓放、释放前停顿、抬离；剥离/动态：沿剥离/运动方向短拉-停顿，用 D1/C1 追踪物体速度。
  4. **chunk 边界单边退让/重试**：若上一 chunk 进入接触但残差持续超阈、进度谓词未推进或夹爪滑脱，则下一 chunk 沿进入/插入轴退 \(\delta\)（初始约 2–5mm，按任务标定）、降低下一推进步长，或绕轴小角度换姿态/换抓/换另一臂；退让必须**单边**（避免双臂同时撤导致物体掉落/已完成插入被拉脱），并在退让前参考 C1/进度头确认未完成；连续 2 次无效则 `SafeReobserve`（撤离/抬腕/保持）交下一 chunk 重新观察。
  5. **安全与可信度**：全程投影到关节限位、速度/加速度、工作空间和桌面/盒壁碰撞约束；动作必须平滑、有限；微搜索不能变成高频锯齿或大幅来回（官方会记录动作统计规律）；限制退让距离 \(\delta_{\max}\) 与搜索幅度 \(\delta_p\)；记录误触发率与残余峰值。
  6. **固定 T_a 的处理**：`T_a` 不能按阶段切换；选一个全任务折中值（初始候选 8，对应 30Hz 下 267ms 盲区，按 R8 实测控制频率校准），包络形状随 `T_a` 缩放；若用 WLA-1.0（原生 horizon 30），可只回传其前 \(T_a\) 步并更频繁调用，但需计入调用次数与 p99。
- **参数示意（初始猜测，必须 V3/V4 校准）**：

| 任务族 | 接触代理/弱标签 | chunk 内位置包络 | chunk 边界恢复 |
|---|---|---|---|
| 插入/连接 | 接近轴残差、插入深度停滞、夹爪滑脱 | 小步推进、侧向微搜索/小倾角、限速 | 沿轴退 2–5mm、换角度/重夹、再试 |
| 倒注/液体 | 倾角变化停滞、另一臂/物体位移、视觉液位/落点 | 慢倾角阶梯+停顿、稳持、夹爪斜坡 | 回正小角度、重新对准瓶口/容器 |
| 变形/悬挂 | 拉链/布料偶发卡滞、夹爪开度差、物体未随动 | 双臂相对位姿渐进、短拉-停顿、防滑闭合斜坡 | 松半档再夹、反向微退、换抓点 |
| 剥离/动态 | 剥离位移/速度、传送带视觉速度、滑脱残差 | 短拉-停顿、跟随传送带速度、限速 | 回退到抓持点、重抓或重新对齐 |
| 放置/堆叠 | 放置后残差、物体位移 | 缓放、释放前停顿、轻抬 | 重新对齐、夹爪重开/闭合 |

- **可行性/资源**：不需要新硬件或算子；离线回放与标定 2–3 天，规则/轻量分类器几乎不占 GPU；需要真机或高保真回放验证控制器跟踪特性（R8）；优先在 4 插入 + 2 倒注 + 2 变形任务做 A/B。若评测端底层已有阻抗/柔顺模式但接口未暴露，仍只能通过位置目标包络近似，需 R8 确认。
- **落地步骤**：P0 从训练数据提取残差/开度/速度统计与阶段弱标签 → P1 离线接触相 AUROC 与阈值标定 → P2 实现阶段包络与边界退让模板 → P3 离线动作回放/约束检查 → P4 单任务不计分通道 A/B（R4 确认后） → P5 接入 C1 进度与 D1 轴向。
- **主要风险与止损**：残差被 VLA 误差、重力、摩擦、夹爪空程、不同物体重量混淆；阈值跨任务泛化差；微搜索可能降低精度或触发动作异常判定；退让过深将已完成插入拉脱；位置接口无法真正限力。止损：若离线接触相 AUROC <0.75 或误退让 >10%，D2 退化为「固定降速 + 安全退出 + 重抓模板」，不宣称柔顺；若单任务 A/B 无增益或动作离群率超标，则只保留速度限制与平滑。
- **与 D1/C1/C2 的关系**：D1 提供插入轴/抓取点，C1 提供对象状态与进度，C2 决定 `T_a`/时延预算；D2 不修复语义错误（错对象仍需 C1/D1），C2 也无法弥补错误接触状态。

### D3 ◐ 云边协同：陈旧语义 token + 本地快路（并入 C2 → C2′）

- **动机**：WLA-1.0 6B 在单卡上是否满足 30Hz/多端口 p99 未知；N 端口同时评测时，若每端口独立加载 6B 显存/吞吐都吃紧，官方又记录每步响应时延与波动。云边协同可把大模型放共享慢路、把反应放本地快路；但本赛接口是 turn-based，每步推理时延直接计入交互记录，逐帧跨网同步会把抖动放大，故默认全本地，D3 仅在规则允许且实测有益时启用。
- **公开证据**：RoboECC 做模型-硬件协同切分与网络自适应，最高 3.28× 加速、开销约 2.55%–2.62%（arXiv:2603.20711）；ActECC 通过 action chunk 可用范围评估与延迟感知重规划，每动作时延最多 -27.4%、云端调用 -45.1%（arXiv:2603.07949）；CRC 用云端 VLM 返回少量压缩 latent token、端侧小 VLA 结合最新观测，LIBERO-Long 每秒查询一次仍 91%（arXiv:2612.00984）；CloudEdgeVLA 训练当前/延迟帧配对，40 步均匀延迟下保持 66.7%–79.7% 成功、基线最多 35.8%（arXiv:2608.00569）；ComVLA 用语言引导把 token 从 512 压到 32，计算 -74%、时延约 -22%，成功率仅 -1.5pt（arXiv:2609.07838）。这些不是 UniBot 基准，但共同证明「慢语义可压缩/可陈旧 + 快端观测修正」的方向；同时 CloudEdgeVLA 这类方案仍以视觉特征为主，接触/本体校正必须由本地 D2/C1 提供。
- **部署选项与取舍**：

| 方案 | 拓扑 | 关键路径 | 优点 | 主要风险/准入 |
|---|---|---|---|---|
| A 全本地（默认） | 每端口独立或共享本的推理服务同机 | 仅本地 edge 推理 | 最低 p99/规则/隐私风险；实现简单 | 6B 模型在 N 端口可能显存/延迟不足；需量化/蒸馏与共享批处理 |
| B 局域网慢快分离 | 每端口本地 worker（最新观测+D1/D2/C1+小动作头/蒸馏策略）+ 共享慢语义服务（WLA-1.0/ER-1 输出 token，1–5Hz 异步） | 快路不等待慢路；慢路 token 带年龄，过期 TTL 丢弃并本地回退 | 摊薄 6B 算力；多端口并发更好；官方 README 允许端口跨机/共享后端 | 单模型边界（R1）、跨机数据流（R10）、延迟训练与状态隔离复杂度；实测 p99 必须不升 |
| C 公网/第三方云逐步调用 | 每次或每 chunk 同步调用外部大模型 | 网络 RTT+排队进入每步预算 | 无需本地 GPU | 高抖动、隐私/合规/规则风险、依赖第三方；仅作对照，不作主线 |

- **技术路径（针对方案 B）**：
  1. **慢路输出不是动作，而是可陈旧语义**：结构化 token（对象角色/可供性点/当前子目标/下一阶段提示/不确定度）或 32–64 维压缩 latent；带时间戳 τ、任务/端口 ID；频率 1–5Hz 可调，不追求每帧。
  2. **边端快路**：小动作头或蒸馏策略吃最新 4 路图像/本体 + D1 检测 + D2 接触相 + C1 账本 + 最近有效慢 token；若无慢 token 或过期，使用本地 fallback（全本地 A 的能力）。
  3. **延迟训练**：离线随机采样 \(\Delta_t\in[0,\Delta_{\max}]\)（例如 0–10 个 chunk，对应 0–1s 量级，按 R8 校准），把当前/延迟慢 token 与当前动作配对；加入 token dropout/整段丢失，训练策略不依赖新鲜 token；用验证集确认无慢路时性能只小幅下降。
  4. **服务端调度**：每端口独立缓存与 reset；慢路按端口 batching/异步队列，设置 deadline，过期请求丢弃；绝不阻塞 `get_action` 主线程，超时返回本地结果；共享视觉编码若使用，需给 p99 设批大小上限；跨端口禁止共享账本/隐藏状态。
  5. **隐私与规则**：默认禁用外网；慢路只在受控局域网；只传压缩 token，不传原始帧/人物画面/可逆特征；若 R1 不允许额外模型或跨机拆分，退回方案 A 的单机多进程或共享单模型服务。
  6. **与 WLA-1.0 结合**：可将 WLA 的 VLM 侧作为慢语义/建议 backbone，动作 expert 放本地并做延迟感知微调；若改为 ER-1 慢路 + 小策略快路则更接近「两个模型」，必须先获 R1 许可。config 里 `action_horizon=30`、`max_delay=10` 可作为延迟/时序实验的参考配置，但不代表官方已验证延迟鲁棒性。
- **可行性/资源**：方案 A 只需本地 GPU；方案 B 需一台多卡/大显存慢路服务器 + 局域网；离线延迟仿真与 N=3 mock server 约 1–2 周；需要与官方确认 R1/R10。
- **落地步骤**：P0 单机基线测 p99 与 WLA/蒸馏模型吞吐（N=1/3） → P1 用 LoRA/小头/蒸馏建立本地快路 → P2 离线随机延迟/丢 token 训练 → P3 同 LAN 双进程测 p99、抖动、TTL、回退 → P4 规则/隐私审计 → P5 仅在指标与合规均通过时上线；否则保持方案 A。
- **风险与止损**：慢 token 过时引发错误计划（尤其动态/干扰任务）；模型/规则不允许拆分；共享队列让 p99 变差；跨端口状态泄漏；网络抖动；调试复杂度。止损：若 stale-token 版相对本地版成功率下降 >2–3pt、或 p99 变差、或规则不允许，则删除 B 方案，只保留单机共享后端与 A 方案；若必须依赖公网则不做。
- **准入判据**：N=3 端口 p99 与抖动不劣于全本地、显存/成本显著下降且离线成功不降；或全本地无法满足吞吐时作为必要条件；且通过 C3/R1/R10 审查。

### C1′ 跨相机-本体持久 3D 对象账本（保留并升级）

- **保留核心**：按角色索引的持久对象账本 \(\mathcal M_t\)（目标/目的地/支撑/干扰），融合头部双目几何、双腕局部证据、本体 FK/EE/夹爪一致性与时序；跨模态冲突门在下一 chunk 边界触发安全重感知；遮挡时保留槽但降权，不把「看不见」当「已完成」。依据仍是 POT-VLA 的 G1 真机证据（8 类任务 39/80→71/80，扰动 4/10→8/10，arXiv:2607.18016）与本赛四相机+本体接口。
- **升级**：前端从「双目几何 + 手写角色」改为 D1 的角色/可供性/缺席证据；立体深度只作几何证据之一，透明/反光深度空洞时退到 2.5D 角色槽 + 腕部验证；缺席由 D1 时序门与账本共同判定（491）；向 D2 输出插入/抓取轴与关键点；隐私上只保留匿名对象 token，原始帧不落盘。
- **可复用件与未决**：StereoVLA、StereoPolicy、EATR-Stereo 提供双目/视角融合证据；UNICALIB 提供腕手眼标定路径，但 G1 eye-to-hand 尚未真机验证，数据中腕外参仍缺失（R8）；D435 图像不在在线观测，不可依赖。
- **风险**：角色初始分配错、D1 伪标签偏、腕外参标定误差、透明物深度失败、频繁重观察拖慢任务。止损：若 3D 中位误差 >5cm 或冲突门误触 >10%，C1 退化为 2.5D 角色槽 + 腕部局部验证；D1 离线指标不达则 C1 前期不用在线检测。

### B2′ 解析运动学接地 + D2 位置柔顺（保留并升级）

- **保留核心**：以 `control_space="ee"` 为基线，将策略输出的双臂 6-DoF 目标与夹爪经 IK/腰部零空间/限位/速度加速度/桌面碰撞投影成安全命令；不可达或冲突时输出长度为 `T_a` 的安全重感知 chunk（撤离/抬腕/保持/利用腰部抬眼）；输出前做 NaN/Inf/幅度/连续性检查。G1 运动学与接口原生 `pivot`/EE 状态可支撑离线校验。
- **升级**：接触/插入/倒注/变形阶段不再只有运动学投影，而由 D2 做阶段识别、限速、微搜索、夹爪斜坡与 chunk 边界单边退让；`SafeReobserve` 与退让共用安全投影器；不修复语义目标（需 D1/C1）。
- **风险**：URDF/真机零位偏差、IK 局部解、腰部奇异、桌面碰撞假设、控制器跟踪误差、夹爪空程；需 R8 实测控制方式与限位。止损：D2 离线不达则 B2 回到纯运动学接地。

### C2′ 低延迟反应栈与反应预算（保留并升级）

- **保留核心**：\(R_{\text{worst}}=\tau_{\text{infer}}+T_a\Delta t\)；以数据 30Hz 假设 \(\Delta t=1/30\)s，`T_a=8/16` 盲区 267/533ms，另加推理时延；`T_a` 固定 metadata，初始在 \{4,8,16\} 扫描。优化观测预算（只发必要键、图像/叠帧扫描、语言缓存）、计算预算（TensorRT/FP8/INT8、动作头少步/缓存/蒸馏、避免在线 best-of-N/视频 rollout）、服务预算（每端口独立状态、有界锁、共享视觉批处理限 p99、预热、超时返回安全 chunk/保持）与可信度检查（有限值、幅度、平滑、离群统计）。
- **升级**：默认本地优先；若采用 D3，则慢路绝不进入关键路径，只接受带年龄/可丢弃的 token；给 token 设 TTL 与本地 fallback；N 端口并发压测必须覆盖；记录 p50/p95/p99、队列时间、token 年龄、回退比例。若直接用 WLA-1.0 的 30 步 horizon，可尝试只返回前 \(T_a\) 步以减小盲区，但需评估重复调用/缓存开销与 p99。
- **风险**：`T_a` 太小导致调用风暴/动作碎片化，太大失去反应性；量化/蒸馏掉点；共享批处理让尾延迟变差；官方动作统计异常判定。准入：p99/抖动或扰动恢复显著改善且成功率不降；否则只保留观测裁剪与缓存。

### 其余保留项（压缩版）

- **B1 ◐ 进度头 + 几何谓词**：用 C1 对象 token/本体状态/上一 chunk 与 D1 的部件关键点训练轻量进度头（2 层 MLP/GRU），预测 5–7 个几何谓词（接近/对齐/接触代理解析/插入深度/抓持/位移/放置稳定）与完成概率；只用于离线 checkpoint/阈值选择、失败筛选、训练加权与 C1 冲突门辅助，不在线 best-of-N。官方得分点仍未知（R2），谓词校准失败则只留离线分析。
- **B3 泛化增广**：背景替换、干扰物、光照/色温、位置/朝向、匿名人手/手臂遮挡、遮挡/缺席硬负样本；真实数据为主，增广约 20–30% 混合；不做高保真全场景合成或未见物品全集；按 V1/V3 真机结果修剪。
- **B6 世界模型（降级）**：仅离线反事实增广（物体被挪动/遮挡/滑动），可用 gated 的 WMA-0 或同类模型 + 几何/接触过滤器生成训练样本；不进在线关键路径；许可/精度/资源任一不满足则删除。
- **B9 失败归因（低优先）**：只记录事件级符号标签（未接触/抓错/滑落/遮挡/超时/IK 不可达/动作超限/人类干扰/检测缺席误判/接触相误判/退让无效/陈旧 token/输入输出异常）与对象槽统计；不保存原始帧/视频/人物图像。
- **C3 隐私边界**：原始帧内存驻留≈0、不落盘、不进日志；默认禁外网；跨进程只传匿名对象/压缩 token；人在画面只留运动/占据掩码；评测观测不进入训练；每端口 reset 清理；保留符号审计日志。隐私不是排行榜得分项，且 D3 若使用必须过 C3 审计。
- **B5**：仍归档；A 方案不涉及多 adapter/MoE，D3 若拆分/共享模型先问 R1。

## 0.6 形式化补充（490–495）

**490 · 任务条件检测证据**
\[
\mathcal O_t=\big\{(\rho_k,b_k,p_k^a,\kappa_t^k,\pi_t^k,v_t^k,\alpha_t^k)\big\}_{k=1}^{K}
\]
\(\rho_k\in\{\text{target},\text{destination},\text{support},\text{distractor}\}\)，\(b_k\) 为 2D/3D 框，\(p_k^a\) 为部件/可供性关键点，\(\kappa_t^k\) 为部件语义（抓/插/倒/拉/拉链/柄/口沿），\(v_t^k\in[0,1]\) 可见度，\(\alpha_t^k\in[0,1]\) 缺席证据；检测为 \(f_\theta(o_t,l,\mathcal M_{t-1})\to\mathcal O_t\)，只作 C1 观测，不直接覆盖账本。

**491 · 缺席/遮挡分离与账本更新**
\[
P(\text{removed}\mid \mathcal D_{t-m:t},o_t)\neq P(\text{occluded}\mid\mathcal D_{t-m:t},o_t)
\]
仅当连续 \(m\) 个关键帧证据一致或腕部局部验证确认后，才把角色槽标为「被挪走/不在」；单帧丢失只降 \(v_t^k\)。账本更新按证据权重与协方差融合：
\[
\hat p_t^k,\hat\Sigma_t^k \leftarrow \mathrm{Fuse}\big(\hat p_{t-1}^k,\hat\Sigma_{t-1}^k;\{b_k,p_k^a,\text{src}\}\big)
\]
冲突时保留槽并触发重观察，不把看不见写成已完成。

**492 · 位置代理的接触相**
\[
r_t=\|q^{\text{cmd}}_{\text{last}}-q^{\text{meas}}_t\|_\Sigma
+\lambda_g|g^{\text{cmd}}_{\text{last}}-g^{\text{meas}}_t|
+\lambda_v\|\Delta v^{ee}_t\|
+\lambda_o\|\Delta p^{obj}_t\|
\]
\[
c_t=\mathbb 1\!\left[r_t>\tau_{\text{con}}\ \text{or}\ \text{gripper stall}\right],\qquad
z_t=\mathrm{FSM}(z_{t-1},c_t,\text{progress})
\]
\(z_t\in\{\text{free},\text{approach},\text{contact},\text{insert/deform},\text{withdraw}\}\)；阈值逐臂/逐任务离线标定，带迟滞避免抖动；接触判断在 chunk 边界做一次（`get_action` 能拿到的最新状态），不是高频力传感。

**493 · 位置型安全动作管**
\[
a_s=\operatorname{Proj}_{\mathcal X_{\text{safe}}}\big(u_s+\Delta^{\text{probe}}_{s;\theta_c}\big),\quad
\|\dot a_s\|\le v_{\text{stage}}(z_s),\quad
|\Delta^{\text{probe}}_s|\le\delta_p
\]
\(u_{t:t+T_a}\) 为策略名义 chunk，\(\Delta^{\text{probe}}\) 为预置的微搜索/夹爪斜坡；因不能中途观察或撤回，试探与限速必须在发出整段 chunk 前写入；\(\mathcal X_{\text{safe}}\) 含关节限位、速度/加速度、工作空间与桌面/盒壁碰撞约束；\(T_a\) 固定，包络参数随阶段缩放。

**494 · chunk 边界单边退让/重试**
\[
a_{t+1:t+1+T_a}=\operatorname{Proj}\big(\alpha\,u_{t+1:t+1+T_a}+(1-\alpha)\,\mathrm{Retreat}_{\hat n,\delta}\big)
\]
条件为 \(c_t=1\) 且残差持续或进度谓词未推进；\(\hat n\) 为插入/进入轴，\(\delta\in(0,\delta_{\max}]\)，可叠加小角度旋转/换抓/另一臂稳持；约束误触发率 \(\le\varepsilon_{fp}\)，退让距离有上界，且退让前需用 C1/进度确认未完成。

**495 · 陈旧语义 token 与联合目标**
\[
z_\tau=f_\psi(o_\tau,l),\qquad
\hat a_t=g_\phi(o_t,z_\tau,c_t,\mathcal M_t),\qquad
\Delta_t=t-\tau
\]
训练时随机采样延迟 \(\Delta_t\) 并加入 token dropout；在线 \(\Delta_t>T_{\text{TTL}}\) 即丢弃并本地回退：
\[
\hat a_t=g_\phi(o_t,\varnothing,c_t,\mathcal M_t)\quad\text{if }\Delta_t>T_{\text{TTL}}\ \text{or slow path down}.
\]
联合目标（B3 增广与 B9 只作离线/合规辅助）：
\[
\max\ \mathbb E[\text{Score}]\quad
\text{s.t.}\quad
\operatorname{p99}(\tau_{\text{get\_action}})\le B_{\text{lat}},\ 
\operatorname{jitter}\le J_{\max},\ 
\text{动作离群率}\le\epsilon_a,\ 
\text{接触误退}\le\varepsilon_{fp},\ 
\text{C3 边界},\ 
\text{R1/R2 合规}.
\]
本轮押注：\(\arg\max=\mathrm{D1}\times\mathrm{D2}\times\mathrm{C2'}\)；D3 仅作为 C2′ 的条件性慢路方案，若只能押单点则押 D2。

## 0.7 最小闭环伪代码

```python
import os
import numpy as np


class UnibotPolicy:
    T = 8

    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.edge = LocalActionPolicy()
        self.detector = RoleAffordanceHead()
        self.ledger = ObjectLedger()
        self.contact = ContactPhaseDetector()
        self.kin = KinematicsAndCompliance()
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
                "observation.state.right_ee_pose_gripper_base": [-2, 0],
                "observation.state.left_gripper": [-2, 0],
                "observation.state.right_gripper": [-2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {},  # 由 V4/V5 扫描；{} 保持原分辨率
            "action_chunk_size": self.T,
            "token": self.token,
        }

    def get_action(self, obs):
        det = self.detector(obs)  # role / affordance / absence evidence
        state = self.ledger.update(obs, det)

        z_slow = self.slow.latest_nonblocking(
            language=obs["observation.language"], port_id=self.port_id)
        contact = self.contact.estimate(obs, self.kin.last_cmd, state)

        if self.kin.needs_reobserve(state, contact):
            traj = self.kin.safe_reobserve(obs, state, self.T)
        else:
            pred = self.edge.predict(
                obs=obs,
                object_tokens=state.tokens,
                slow_tokens=z_slow,   # None / stale -> local fallback
                contact=contact,
            )
            traj = self.kin.compliance_envelope(
                pred, obs, state, contact, self.T)
            traj = self.kin.project_and_validate(traj, obs, self.T)

        return self.kin.pack(traj, self.token)  # 含左右手、夹爪、pivot

    def reset(self):
        self.ledger.reset()
        self.contact.reset()
        self.edge.reset_cache()
        self.slow.reset_port(self.port_id)
```

说明：①每端口独立进程或显式隔离状态，禁止共享账本/隐藏状态；②`image_resize` 留空便于基线，分辨率按 V4/V5 扫描后写入 metadata；③`slow.latest_nonblocking` 只读缓存，不等待网络；过期/未启用时传 `None`，走本地回退；④`compliance_envelope` 只做 chunk 前塑形，退让只在下一 chunk 生效；⑤`pack` 必须返回 README 要求的 `meta.token`、左右夹爪、`pivot` 及当前 control_space 的臂键，形状为 `(T_a, …)` 且全部有限；⑥原始帧在返回后丢弃、不落盘；若 D1/D2 校验失败可降级：`detector` 返回空证据、`contact` 返回自由相。

## 0.8 实验与验收

| 编号 | 验证问题 | 设计 | 队内通过线（初始，待 R5/R8 校准） | 失败时的剪枝 |
|---|---|---|---|---|
| V1 | D1 检测/可供性/缺席是否可用 | 5 个代表任务抽关键帧：ER-1 教师 + 回合自动标签对账；人工抽审；单列透明/反光、小物、遮挡、干扰物切片；测端侧小头 mAP/角色 F1/关键点/缺席与时延 | 角色 F1 ≥0.8；部件关键点/可供性 top-1 ≥0.8；缺席召回 ≥0.8 且误报 ≤5%；在线 ≤30ms/关键帧 | 降到离线标签/角色先验，不跑在线检测头；或只保留共享骨干辅助头 |
| V2 | D1 是否改善 C1/闭环 | 离线/回放拼接：遮挡、挪走、干扰物、透明物任务；对比无 D1、纯双目、D1+C1；看首次恢复时间/正确性 | 至少 2 类场景提升 ≥5pt 或失败率显著下降；「误判消失」≤5%；无任务回退 >2pt | 保留缺席/角色最强信号；关掉低置信检测 |
| V3 | D2 接触相与包络离线是否成立 | 从成功/失败回放提取残差、开度差、速度突变；弱标签标接触阶段；测 AUROC、误触发与离线动作合法性（约束/平滑/离群） | 接触相 AUROC ≥0.8；正常误触发 ≤5%；动作离群率不高于基线阈值 | AUROC <0.75 则退回固定降速/安全退出/重抓模板 |
| V4 | D2 是否提升接触任务 | 单任务不计分通道（若可用）或高保真回放：4 插入 + 2 倒注 + 2 变形任务，A/B=基线 vs +D2；记录成功率、残差峰值、退让次数/误退、动作统计 | ≥2 个任务相对 +≥10pt，或 4 任务均值 +≥3pt；无任务回退 >2pt；误退 ≤10%；不触发异常判定 | 只保留速度限制/夹爪斜坡/安全退出；去掉微搜索或退让模板中的弱项 |
| V5 | D3 延迟与并发是否划算 | 本地 vs 同 LAN 双进程慢路；模拟慢 token 延迟 0/2/4/8 chunk；N=3 端口并发；测 p50/p95/p99、抖动、TTL 回退、成功率 | p99 ≤250ms（待 R5）且不劣于全本地；延迟 0–1s 下成功率相对新鲜 token 下降 ≤2–3pt；无跨端口泄漏/阻塞 | p99 变差或成功率下降超阈值则删除 D3，仅保留单机共享后端 |
| V6 | 云边训练是否真容忍陈旧 | 消融：无慢 token、末次有效 token、新鲜 token、延迟训练 token（0–10 chunk）、token dropout；比较各延迟下成功率与回退率 | 延迟训练版在 4–8 chunk 延迟下不低于本地版 >2pt，且在可用时优于无 token；回退正常 | 若无法优于本地，放弃慢路只用 A 方案 |
| V7 | 隐私/规则与官方通道 | 代码/文件/出网/抓包审计、日志抽样、多端口隔离；R1/R2/R4/R7 放开后用官方单任务/榜单校准 | 原始帧落盘 0、默认外网 0、跨端口泄露 0；D3 只传 token；官方成绩验证内部指标 | 不合规的组件停用；用真实榜单/通道修正 D1/D2/C2 权重与阈值 |

观测提示：V1/V3/V5/V6/V7 可完全离线或 mock；V4 优先等 R4 的单任务不计分通道，未开放前只做高保真回放并标注外推限制；V2/V4 的真实闭环结果不得由纯离线指标替代。

## 0.9 信息缺口（R1–R10）

| 编号 | 未知项 | 为什么影响方案 | 取证方式 |
|---|---|---|---|
| R1 | 单模型/多模型边界：提交是否允许额外检测/控制模块、多个检查点、LoRA/adapter、外部/团队外部模型；D3 的跨机拆分、共享骨干或慢语义服务是否算一个模型；submit/DLP 限制 | 决定 D1 是独立小头还是共享骨干辅助头、D2 规则层是否合规、D3 是否可做 | 官方规则手册原文 + 报名/开发者群书面答复留档 |
| R2 | 官方得分点与权重：成功率、步骤分、语言/未见/背景/扰动泛化、时延/可信度如何计分；任务级 vs 簇级 | 决定 B1 是否转正、D1/D2 的优化顺序与 C2 p99 预算 | 登录后的评测细则、官方 FAQ、challenges 页动态得分点 |
| R3 | 数据与模型许可/使用范围：挑战数据 Apache-2.0；WLA-1.0/ER-1/ER-Flow 与 UniBot 额外数据 Apache-2.0；旧 UnifoLM-VLA-0 为 CC BY-NC-SA 4.0；WMA-0 gated；是否允许用外部模型/额外数据集打伪标签或预训练 | 决定 ER-1 教师、WLA 初始化、额外 Dex1/WBT 数据能否合入训练与提交 | HF 模型卡、GitHub LICENSE、官方咨询 |
| R4 | 单任务不计分 debug：是否存在、预约次数/频率、是否给反馈/视频、是否可重测、并发端口数 N | 决定 D2/D1 真机 A/B 的样本量与迭代节奏 | 官方 profile/平台通知；搜索快照需复核 |
| R5 | 交互可信度：时延/波动/动作统计的具体统计方式与阈值、是否展示或计分；微搜索/退让是否会被视为动作异常 | 决定 C2 目标（均值 vs p99）、D2 动作形态与幅度上限 | README 后续版本 + 官方说明 |
| R6 | 未见物品/场景清单、5 类泛化的操作定义、语言指令变体 | 决定 D1 开放词表/缺席评测切片、B3 增广与 C1 角色先验是否过拟合 | 官方手册/数据集卡更新 |
| R7 | 真实排行榜/头部成绩公开时间、是否带方法说明 | 决定竞品判断能否从论文代理升级为真实反馈 | 排行榜页/官网公告 |
| R8 | 控制与标定细节：`cam_*` 与数据集相机映射；腕外参获取/标定流程（UNICALIB 对 G1 的验证范围）；评测控制频率、chunk 执行时钟、reset 语义；EE/关节目标是否绝对/增量、底层跟踪控制器与限位；pivot/base 行为 | 直接决定 C1 立体/腕融合、C2 的 \(T_a\) 数值、D2 的残差阈值与退让可行性 | 单任务通道实测 + 官方技术答疑 + 本地标定 |
| R9 | 隐私/合规：评测观测能否落盘/缓存 token、是否允许外网/第三方 API、官方录像与留存用途、日志审查 | 决定 C3 与 D3 的边界、哪些本地/跨机缓存合法 | 官方隐私/参赛条款 + 书面咨询 |
| R10 | 部署网络拓扑：评测端与提交服务的网络位置、是否允许同 LAN/多机/互联网、RTT/抖动/带宽上限、N 是否已知、跨机 token 传输是否允许 | 决定 D3 B 方案是否成立、p99 与并发预算能否达标 | 官方 FAQ/实测；README 仅确认可多机且端口需可达 |

补充：截至 2026-12-25，检索官方首页、排行榜、profile、提交仓库与 HF 集合，未获公开的时延阈值、泛化操作定义、单模型判定或隐私条款；上述问题不得用猜测填补。

## 0.10 来源清单（均于 2026-12-25 检索）

**官方赛事与接口**
- https://unibot.unitree.com/
- https://unibot.unitree.com/challenges.html （含规则飞书链接；手册正文需登录未读取）
- https://unibot.unitree.com/profile.html （动态页面；双模式信息来自搜索快照，待复核）
- https://unibot.unitree.com/leaderboard.html
- https://unibot.unitree.com/leaderboard_data.json
- https://unibot.unitree.com/runs.html
- https://unibot.unitree.com/details.html?model=MolmoAct2&task=Toolbox+Storage&user=DexHacker
- https://github.com/unitreerobotics/unibot_submission

**数据、模型与标定生态**
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/README.md
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json
- https://github.com/unitreerobotics/uni_calib
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml
- https://github.com/unitreerobotics/unifolm-wla
- https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md
- https://huggingface.co/unitreerobotics/UnifoLM-ER-1
- https://huggingface.co/unitreerobotics/UnifoLM-ER-Flow
- https://huggingface.co/unitreerobotics/UnifoLM-WMA-0 （gated）
- https://github.com/unitreerobotics/unifolm-vla

**目标检测、可供性与缺席**
- https://arxiv.org/abs/2606.26829 （AnomNOVIC）
- https://arxiv.org/abs/2511.20841 （OVAL-Grasp）
- https://arxiv.org/abs/2603.07866 （Language-Guided Grasping under Partial Observation）
- https://arxiv.org/abs/2603.17647 （OpenAfford / Part-Aware Open-Vocabulary 3D Affordance）
- https://arxiv.org/abs/2607.18016 （POT-VLA，上一轮保留）
- https://roboticsconference.org/2026/program/papers/88/ （StereoVLA，上一轮保留）
- https://arxiv.org/abs/2605.09989 （StereoPolicy，上一轮保留）
- https://arxiv.org/abs/2608.17453 （EATR-Stereo，上一轮保留）

**柔顺控制与接触操作**
- https://arxiv.org/abs/2609.23614 （CompVLA）
- https://arxiv.org/abs/2601.14874 （HumanoidVLM）
- https://arxiv.org/abs/2601.15541 （CompliantVLA-adaptor）
- https://arxiv.org/abs/2606.00515 （PaCo-VLA）
- https://arxiv.org/abs/2609.05832 （CC-VLA / CR-VLA-Force）
- https://arxiv.org/abs/2609.18497 （TAO-Force）
- https://arxiv.org/abs/2606.15516 （Transferring Contact, Not Just Motion）
- https://arxiv.org/abs/2512.14689 （CHIP）

**云边协同与延迟推理**
- https://arxiv.org/abs/2603.20711 （RoboECC）
- https://arxiv.org/abs/2603.07949 （ActECC）
- https://arxiv.org/abs/2612.00984 （CRC）
- https://arxiv.org/abs/2608.00569 （CloudEdgeVLA）
- https://arxiv.org/abs/2609.07838 （ComVLA）

**隐私与合规（上一轮保留）**
- https://arxiv.org/abs/2612.15873 （Showing Its Hand: Gradient Inversion Against VLA Models）
- https://proceedings.mlr.press/v306/fan26k.html （Position: Privacy in Embodied AI）
- https://openaccess.thecvf.com/content/ICCV2025/papers/Miao_FedVLA_Federated_Vision-Language-Action_Learning_with_Dual_Gating_Mixture-of-Experts_for_Robotic_ICCV_2025_paper.pdf （FedVLA）

## 0.11 本轮总结

**一句话押注**：以 **D1 角色化可供性检测** 喂给 **C1′ 持久对象账本**，以 **D2 位置型柔顺包络** 驱动 **B2′ 执行**，以 **C2′ 本地优先、云边可选的延迟预算** 守住 p99；单点优先押 **D2**，D3 仅在规则允许且实测 p99/并发受益时启用。

**最大风险**：D2 的无 F/T 位置代理可能分不清真实接触与 VLA 动作误差、夹爪间隙/摩擦，导致接触相误判与退让抖动；若离线重放区分度不足，D2 会退化为保守降速而拿不到接触任务增量。
<!-- ARTIFACT:END -->
