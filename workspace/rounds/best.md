# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r9 · 承接 r8；新循环第 1 轮）

**本轮灵感词**：灵巧操作 / 视觉问答 / 传感器标定
**一句话结论**：三个词的字面版全部被平台剪掉——Dex1 不是多指灵巧手、评测没有交互式 VQA、现场没有标定板——但降维后不是三个孤立模块，而是同一条主线：**v6 让模型在行动前先完成三重对齐**。**STC** 对齐身体/相机/时间（机器人到底站在哪、看到的是几毫秒前、夹爪 TCP 在哪），**DEX** 对齐夹爪/物体（抓哪里、开多宽、有没有接触、滑了怎么重抓），**VAV** 对齐子目标/完成度（这一步到底做完没有、失败属于哪一类）。v5 解决“不制造失败”，v6 解决“知道自己在哪、抓到了什么、做到了哪一步”；并且以官方开源的 **UnifoLM-WLA-1.0-Base 6B** 为骨，而不是从零训练一个通用模型。

**与上一轮的关系**：v5 的 PRP/FSC/DSB/SKL/RAM-CX/LWA/MTR/S3P/PES/HTP/LAG/OCP/TFE/XPD/WBX/SLF/TSD/SPX/CAV 全部保留为“既有层”；本轮新增 **STC/DEX/VAV** 三模块（统称 **AAL 感知-行动对齐层**），新增事实 F41–F52，新增 **WLA 适配器**（54 维动作/60 维状态 → 挑战赛接口）。同时做三处修剪：**TSD-B 并入 VAV-F**（都做 VLM 失败诊断，保留一个即可）；**SPX 升级为 HIR**（官方“人为干扰”更可能是移动物体，不是手伸到机器人面前）；**FSC/RAM-CX/LWA/TFE 降为 P2**（先让 WLA 基座跑通，再决定是否加检索/仲裁/MoE，避免在强基座上叠床架屋）。

## 0. 先做减法：字面版为什么被剪

| 灵感词字面版 | 判定 | 依据（本轮核查 2026-12-08） |
|---|---|---|
| 多指灵巧手、手指级操作 | **剪（硬件/接口不匹配）** | Dex1 没有手指动作维：提交动作是左右 EE 6D + 左右夹爪 1D + 7 维 pivot；WLA 的 Dex1 配置也只启用 `left_gripper/right_gripper`，`left_fig6d/right_fig6d` 只在五指 WBT 配置里出现。没有手指自由度，就没有“手指级灵巧”这个动作空间。降维为**抓取端口**：抓取位姿、开合宽度、接触/滑移、重抓。 |
| 交互式 VQA、语音问答、用户提问 | **剪（无通道/无任务）** | 评测 obs 只有 4 路图像 + 7 组状态 + 一条固定 `language`，没有音频、没有用户输入、没有问答轮次；32 任务里也没有 VQA 任务。降维为**内部过程验证**：模型在技能边界问自己“抓到了吗/放对了吗/碰撞了吗”，用答案纠正动作，而不是对外答题。 |
| 标定板/棋盘格、专用标定流程 | **剪（无流程/无额外传感器）** | 评测不提供标定板，也不允许额外传感器；180 秒任务时间内不可能插入一套离线标定。降维为**在线自标定**：只用机器人运动学、深度、机器人模型和自然操作运动，估计相机外参、时延、TCP、桌面平面。 |
| 全身灵巧操作/移动操作 | **剪（固定站位）** | G1 在 UniBot 中固定站位，`lower_body[15]` 是腰+腿本体观测，不是移动底盘；32 任务全是桌面操作。 |
| 世界模型/视频生成主控 | **剪（算力/时延不划算）** | DreamZero 类 WAM 仍要 350ms/4 steps（Flash 150ms），在 180 秒多任务、N 路并发下会挤掉闭环频率；保留为 P2 观察，不作为 v6 主路径。 |

三问过滤器复核：STC ① 只用 obs+state，无额外传感器 ② 每 episode 后台一次，主前向不阻塞 ③ 重投影/时延/抓取成功率可验证；DEX ① 只用图像+状态+解析几何 ② 抓取相位 <5ms ③ 抓取成功率/残差幅值可验证；VAV ① 只用冻结 VLM+obs，不引入外部标签 ② 技能边界 4–8 次调用，异步 ③ 与人工标注/闭环增益可验证。全部通过。

## 1. 事实更新（检索日 2026-12-08）

| # | 更新 | 来源 |
|---|---|---|
| F41 | 官方规则核实：**单模型完成全部 32 任务**，不得混合多模型；每任务 **10 次**独立运行，5 类泛化（位置/干扰物/桌面背景/未见物品/人为干扰）各 2 次；单次 **180 秒**上限；总榜按 **32 任务平均成功率**，平局看平均步骤分，再平局看提交日期；模型自行部署，官方通过标准化远程 API 调用；单任务测试通道不计入排行榜；每队可获得 32 任务全部真机数据。 | 官方参赛手册/挑战页（检索 2026-12-08） |
| F42 | 官网 `leaderboard.html` 仍 Coming Soon；`runs.html` 虽显示 256 条（8 模型 × 32 任务），但源码注释明确为 **“randomly-generated” 占位样本**（`gen_leaderboard.py` 生成），详情视频为 Placeholder。占位平均成功率 20.5%–29.7%，**不能当作真实榜首**；真实榜单未公开，不能验证“榜首 <30%”。 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html) |
| F43 | 官方 32 任务清单与 HF 32 个 `G1_Dex1_*` 数据集一一对应；合计约 **33,276 episodes / 169 小时**，单任务如 HangCup 为 1043 episodes、194,564 frames、30fps。公开数据是完整数据集而非小子集；此前“HangCup 仅 44 episodes”的说法不成立。数据含头部双目、双腕相机、双臂/夹爪/腿/躯干状态、`state_d435`、动作。 | [HF unitreerobotics](https://huggingface.co/unitreerobotics)（API 直读） |
| F44 | 提交接口：`metadata` / `get_action(obs)` / `reset()`；`control_space` joint/ee 互斥；`obs_delta_indices` 同时决定“发哪些 obs”和“历史堆叠”；`image_resize` 由评测端服务端缩放；`action_chunk_size` 为返回 chunk 长度；必须暴露 **N 个连续端口**（从 8765 起，N 官方另行公布），每端口独立 episode、状态隔离；评测会记录每步延迟与动作统计规律。 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读） |
| F45 | 官方开源 **UnifoLM-WLA-1.0-Base**：6B，约 **2500 小时**真机数据、**64 任务**（其中 54 桌面任务），支持双指夹爪与五指灵巧手；训练数据包含 UniBot-V1 Challenge Dataset。不是“官方指定 baseline”，但它是与挑战赛最同源、最强的公开起点。 | [WLA README](https://github.com/unitreerobotics/unifolm-wla)、[HF](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base) |
| F46 | WLA 规范：**54 维动作 / 60 维状态 + 60 维 mask**；动作 `[0:6]/[13:19]` 左右 EE 相对 SE(3)，`[6:7]/[19:20]` 左右夹爪，`[26:29]` 腰，`[32:35]` base vx/vy/vw、`[41:42]` height，`[42:54]` 腿；状态 `[0:9]/[16:25]` EE 绝对位姿，`[9:10]/[25:26]` 夹爪，`[32:35]` 腰，`[48:60]` 腿。Dex1 配置只启用 **head_stereo_left + wrist_left + wrist_right** 三路图像；微调冻结 Qwen VLM，只训 DiT action expert + state projector，单张 24GB 可跑；支持 LoRA。 | [WLA 数据规范](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md)、[微调文档](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md) |
| F47 | **HERO**（[2602.16705](https://arxiv.org/abs/2602.16705)）：EE 跟踪误差 **2.44cm**，用 IK + 学习前向模型做精确末端控制。DEX 的“有界残差 + IK 校验”路线可行性背书。 | arXiv 摘要直读 |
| F48 | **DexVLG**（[2507.02747](https://arxiv.org/abs/2507.02747)）视觉-语言-抓取；**InDex**（[2606.12109](https://arxiv.org/abs/2606.12109)）意图条件化臂-手；**RoboPCA**（[2603.07691](https://arxiv.org/abs/2603.07691)）姿态中心可供性。前两者面向多指，Dex1 只能借“意图→抓取位姿”的思想；RoboPCA 的“姿态中心”可直接用于 DEX 候选排序。 | arXiv 摘要直读 |
| F49 | **Guardian**（[2512.01946](https://arxiv.org/abs/2512.01946)）用 VLM 做多视角失败检测与规划/执行验证，附 GuardianFail-36k；**ALVA**（[2608.08273](https://arxiv.org/abs/2608.08273)）动作/语言条件视频评估，保守、近零误报；**ProcVLM**（[2605.08774](https://arxiv.org/abs/2605.08774)）过程进度奖励；**RoboProcessBench**（[2606.13040](https://arxiv.org/abs/2606.13040)）12 类诊断问题；**e2RUA**（[2612.10501](https://arxiv.org/abs/2612.10501)）交错 VQA 显示“理解远强于执行”，2D pointing ≠ 3D grasp；**MG-VQA**（[2608.17129](https://arxiv.org/abs/2608.17129)）操作 grounded VQA 需要交互。VAV 的直接依据：VQA 适合做裁判，不适合直接输出动作。 | arXiv 摘要直读 |
| F50 | **HECK**（[2611.41721](https://arxiv.org/abs/2611.41721)）用运动学+深度+机器人模型做无标定板手眼标定，median <2cm（v2 已 withdraw，v1 仍可参考）；**SyncHeC**（[2611.02999](https://arxiv.org/abs/2611.02999)）无 marker 时空手眼标定，估计约 **87ms** 时延，1,800 对样本上 +8.1pp；**ActiveAlign**（[2610.36859](https://arxiv.org/abs/2610.36859)）在 G1 上用主动自视角+3DGS 做标定；另有 MEMS-HEC/AnchorHEC。STC 的可行性背书。 | arXiv 摘要直读 |
| F51 | **DiVeR**（[2610.04933](https://arxiv.org/abs/2610.04933)）verifier-guided VLA test-time scaling；**LIBERO-Plus**（CVPR 2026）显示策略在扰动下从 95% 掉到 <30%；**DreamZero**（[2602.15325](https://arxiv.org/abs/2602.15325)）WAM 在进度上 62.2% vs VLA 27.4% zero-shot，但 350ms/4 steps（Flash 150ms）。说明“验证/测试时选择”有上限，但世界模型暂不适合做主闭环。 | arXiv 摘要直读 |
| F52 | 未公开/不可得：真实榜单与运行成绩、逐任务步骤分公式、N 的具体值、评测 GPU、相机安装与标定方式、是否允许 episode 开始时做微小标定动作；Feishu 任务介绍表当前 CAPTCHA/懒加载不可渲染；WLA 模型卡 README 仅含 license，exact 输入键需从 repo config 推断；WLA 的 54 桌面任务与挑战赛 32 任务重叠度未实测。 | 官方页面/仓库（检索 2026-12-08） |

**事实边界不变**：真实榜单未开、步骤分权重未知、N/标定/GPU 未公布、跨 episode 持久记忆默认禁止。上述“占位榜”只能当难度参考，不能当真实 SOTA。

## 2. 三个灵感词的接口化转译

### 2.1 「灵巧操作」→ DEX：夹爪抓取端口，而不是多指灵巧手

Dex1 的动作空间决定了“灵巧”只能落在**抓取质量**上，而不是手指协调。DEX 做三件事：

1. **DEX-A 抓取位姿提议**：用语言 grounding + 轻量分割 + 头双目点云得到目标物体 3D；腕部 RGB 只做近景纹理/接触，不假设腕部有深度；采样反极点/力封闭候选，按接近方向、桌面碰撞、腕部可达性、任务语义排序；输出 6D 抓取位姿 + 开合宽度。解析几何为主，不训练大模型。
2. **DEX-B 有界残差**：只在 pre-grasp/grasp 相位，把候选与 WLA 预测的 EE 目标做差，限制在 **≤2cm / ≤5° / 宽度 ±20%**，叠加到 WLA 动作上；残差过大则不修正，保留 WLA 原动作。HERO（2.44cm）说明这个量级的末端校正在真机上是可行的。
3. **DEX-C 接触/滑移/重抓**：夹爪闭合时用宽度平台/腕部图像判断是否接触；抬起后用 EE 位姿与物体 mask 的相对位移判断滑移；失败则换 1–2 个候选（旋转 90°、平移 1cm、侧抓）重试，仍失败回退 WLA。

与 WLA 端到端策略的差异：WLA 是“整条动作 chunk 的生成器”，DEX 是“抓取相位的几何端口腔”，不改 WLA 的架构，不抢 WLA 的泛化能力；只在最需要精确度的瞬间加一个有界、可回退的修正。

### 2.2 「视觉问答」→ VAV：过程验证器，而不是对外问答

评测没有问答任务，但模型可以**问自己**。VAV 把 VQA 从“输出答案”改成“输出可执行的判断”，分三层：

1. **VAV-L 慢验证（冻结 VLM）**：只在技能边界（pre-grasp / post-grasp / pre-place / post-place / 受扰恢复后）取 2–4 个关键帧（头左 + 双腕）和结构化问题（物体在不在、抓没抓住、目标对不对、有没有碰撞、进度到哪、是否被遮挡/被人移动、任务是否完成），输出 JSON 置信度。问题集对齐 RoboProcessBench 的 12 类诊断；用 ALVA 的保守评估思想 + conformal calibration 控制误报。
2. **VAV-S 快验证（蒸馏小头）**：把 VAV-L 的伪标签 + 官方数据自动标签（EE 位移、夹爪宽度、物体 mask 变化）蒸馏到 WLA 视觉特征上的轻量头，每个 chunk 跑一次（<10ms），只在低置信时升级到 VAV-L。
3. **VAV-F 失败诊断与路由**：抓空→DEX 重抓；抓错物→OCP/SKL 重锚定；碰撞→CAV/DSB；遮挡/人移动物体→HIR；没做完→HTP 继续/重试。**TSD-B 的 VLM critique 合并到这里**，不再单独维护一套失败批判蒸馏。

关键边界（来自 e2RUA/MG-VQA）：VQA 的理解能力远强于执行能力，2D pointing ≠ 3D grasp。所以 VAV **不直接输出动作**，只做验证、诊断、路由；动作仍由 WLA 生成。这样既借了 VLM 的语义，又不把 VLM 的 2D 偏差带进 3D 控制。

### 2.3 「传感器标定」→ STC：在线时空自标定，而不是标定板

评测不提供标定板，STC 只用“机器人自己”：

1. **STC-E 手眼/头眼外参**：用已知关节角 + 机器人模型 + 深度，做机器人手臂/夹爪的 silhouette/depth 对齐（HECK 思路），估计头相机到基座 `T_BH`、腕相机到 EE `T_{E_L W_L}`；不依赖棋盘格。
2. **STC-T 时延**：动作指令与观测变化做互相关，估计相机/控制链路时延 `τ`（SyncHeC 约 87ms 量级）；把 obs 历史按 `τ` 对齐，避免“看到的是 100ms 前的世界”。
3. **STC-G 夹爪/TCP**：腕相机看夹爪手指与物体，结合已知指宽/开合命令，估计 TCP 偏移与“命令宽度→实际开口”的映射；闭合时用宽度平台/接触修正。
4. **STC-S 立体/桌面**：头双目做 SGBM 视差，FK 锚定尺度；拟合桌面平面与工作区高度；给 CAV 的净空场和 DEX 的抓取候选提供米制几何。

STC 每 episode 在后台跑一次，输出带置信度的标定；置信度低或与名义标定差异过大时**回退官方/数据集名义值**。它不直接改 WLA 的图像输入，只改几何模块（DEX/CAV/VAV 的空间判断）和 EE 目标的重投影校验，避免标定误差污染 WLA 的分布内输入。

## 3. 创新点清单（r9 增量：+STC/DEX/VAV/WLA 适配器；既有项保留/修剪）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 优先级 |
|---|---|---|---|---|---|---|---|---|
| **WLA-A**（新增） | 以官方 UnifoLM-WLA-1.0-Base 6B 为基座，做 54/60 维 → 挑战赛接口适配 + action expert 微调 | 从零训通用模型不现实；WLA 与挑战赛同源（UniBot-V1 数据、Dex1、G1），是现成最强先验 | 不是“再训一个 VLA”，而是“把官方基座接到比赛接口”；冻结 Qwen VLM，只训 DiT action expert + state projector | 高（官方 24GB 单卡可跑） | 1 人×1 周适配 + 8 卡×2–4 天微调（可 LoRA） | ① 拉权重/数据 ② 写 obs/action adapter ③ 零样本单 episode 对齐 ④ 32 任务微调 ⑤ E34 对比 | 32 任务重叠度未知→先零样本评测；动作相对/绝对语义错→adapter 单测；微调过拟合→混 sim/多任务、早停 | **P0** |
| **STC**（新增） | 在线时空自标定：头眼/腕眼外参、时延、TCP/夹爪宽度、立体尺度/桌面平面 | WLA 多相机+多源状态，任何外参/时延/TCP 偏差都会把好动作变成坏动作；CAV/DEX/VAV 的几何都依赖统一坐标系 | v5 的 CAV 只做 FK 锚定尺度；STC 是完整时空标定，且不依赖标定板/额外传感器 | 高（HECK/SyncHeC 已证 <2cm/87ms 量级） | 1 人×5 天 + 1 卡×2 天 | ① 定义坐标系/状态 ② 手眼+时延估计 ③ TCP/宽度 ④ 置信度/回退 ⑤ E28/E29 | 纹理弱/手臂不可见→回退名义值；标定错误→只影响几何模块，不污染 WLA 输入；时延估计不稳→滑动窗口+中位数 | **P0** |
| **DEX**（新增） | 夹爪抓取端口：抓取位姿提议 + ≤2cm/5° 有界残差 + 宽度/接触/滑移 + 重抓 | 32 任务大量是抓取-放置；WLA 的 chunk 生成对“最后一厘米”不够精确；Dex1 没有手指自由度，只能把精度做在抓取位姿/接触上 | WLA 端到端生成整段动作；DEX 只在抓取相位加解析端口，不改架构、不抢泛化 | 高（解析为主，HERO 2.44cm 背书） | 1 人×7 天 + 仿真/真机评测 | ① 物体 mask/点云 ② 反极点候选 ③ 有界残差 ④ 接触/滑移判断 ⑤ 重抓 ⑥ E30/E31 | 残差与 WLA 冲突→限幅+只在 grasp 相位；候选排序错→多候选重抓；Dex1 夹爪模型不准→STC-G 校准 | **P0** |
| **VAV**（新增） | VQA 过程验证：技能边界慢验证 + 蒸馏快验证 + 失败诊断路由 | 长程任务最大的失分不是“不会动”，而是“不知道自己没做成”；WLA 本身没有显式进度/失败判断 | v5 的 PRP/DSB 是信号级（接触/扰动）；VAV 是语义级（抓没抓住/放没放对）；TSD-B 合并进来 | 中高（冻结 VLM+conformal，ALVA 近零误报背书） | 1 人×7 天 + VLM 推理/标注 3 天 | ① 12 类问题集 ② 关键帧/JSON ③ conformal 校准 ④ 蒸馏快头 ⑤ 路由表 ⑥ E32/E33 | VLM 幻觉→保守阈值+多视角+只做裁判；延迟→只在边界异步；分布差→官方数据校准 | **P1** |
| **HIR**（升级 SPX） | 人为干扰重构为“人移动物体”：物体位移检测 + 重新锚定 + 可选人手让行 | 官方“人为干扰”更可能是人把物体挪走/换位，而非手伸到机器人面前；v5 SPX 的“让行”只覆盖子集 | HIR 主路径是“物体被移动后的重定位”，SPX 人手检测降为可选子模块；与 VAV-F 的遮挡/移动诊断合并 | 高（OCP/PRP 已有，零训练） | 1 人×3 天 | ① 物体位移检测 ② 重锚定 ③ 人手检测可选 ④ E25 改造 | 误报重定位→位移阈值+连续帧确认；让行停顿吃步骤分→上限 ≤3/episode | P1 |
| **MTS**（新增） | 多租户策略服务器：N 端口、会话隔离、共享 WLA 后端、动作队列 | 官方要求 N 个连续端口、状态隔离、并发调用；WLA 6B 不能每端口一份 | 不是算法创新，是部署必需；共享后端 + 每端口 session | 高 | 1 人×3 天 | ① session 表 ② 共享推理队列 ③ 超时/降级 ④ E35 | 并发下 p99 超 300ms→限制 VLM 并发、WLA 动态 batching；状态串扰→每端口独立 reset | P1 |
| CAV/PRP/DSB/HTP/SKL/PES/OCP（保留） | v5 的无碰执行/接触/扰动/技能图/感知 | 同 v5 | STC 提供更准的几何；VAV 提供语义验证；其余不变 | 同 v5 | 同 v5 | 同 v5 | 同 v5 | P0/P1 |
| FSC/RAM-CX/LWA/TFE（降级） | 检索/仲裁/MoE | WLA 6B 可能已覆盖；先验证基座再决定 | 从“必选”降为“E34 后按缺口开启” | 中 | 同 v5 | 仅在 WLA 零样本/微调出现明确缺口时启用 | 叠加过重→先关 | P2 |
| TSD-A/TSD-B（修剪） | 特权辅助头/失败批判 | TSD-B 与 VAV-F 重叠；TSD-A 在 WLA 微调里可选 | TSD-B 并入 VAV-F；TSD-A 只在 E34 显示接触/位姿估计不足时启用 | 中 | 同 v5 | 先 VAV，后 TSD-A | 仿真-真机差→掩码/回退 | P2 |

**剪除/合并记录**：多指灵巧手/手指级操作、交互式 VQA/语音问答、标定板/离线标定、全身移动操作、世界模型主控（本轮 §0）；TSD-B → VAV-F；SPX → HIR；FSC/RAM-CX/LWA/TFE 降 P2；InDex/DexVLG 的多指部分只保留思想，不设模块。

## 4. 交叉合成：WLA-AAL v6 一页图

```text
基座层   UnifoLM-WLA-1.0-Base 6B（冻结 Qwen VLM + 训练 DiT action expert）
            │  MTR 多任务重放 + S3P 仿真 DR（可选 TSD-A 特权头）
            │  WLA-Adapter：54/60 维 ↔ 挑战赛 obs/action
            ▼
对齐层   STC 时空自标定（T_BH/T_EE_W/τ/TCP/桌面/立体尺度）
            │  → DEX 抓取端口（候选 + ≤2cm/5° 残差 + 宽度/接触/重抓）
            │  → VAV 过程验证（边界 VLM + 快头 + 失败路由）
            ▼
既有层   PES/OCP/PRP/DSB/HTP/SKL/CAV/HIR（v5 保留）
            │  FSC/RAM-CX/LWA/TFE（P2，按缺口开启）
            ▼
部署层   MTS 多租户服务器（N 端口、会话隔离、p99 监控）
```

一句串联：**v3 让模型会做事，v4 让模型知道自己没做到，v5 让模型不制造失败，v6 让模型先对齐再行动——先知道自己站在哪、看到的是几毫秒前、夹爪在哪，再知道自己抓到了什么、做到了哪一步。**

## 5. 一句话押注

**本轮最值得押注的是 WLA-A 适配器 + STC 的组合**：WLA 6B 已经把“会不会做”解决到可用水平，真正的边际收益在“接口对齐”和“几何对齐”——把 54 维动作正确映射到挑战赛的 EE/夹爪/pivot，把相机外参、时延、TCP 用机器人自身运动标到 2cm/30ms 级；这两件事都是零大模型训练、可单卡验证、失败可回退。DEX 是第二优先（抓取相位的有界残差），VAV 是第三优先（长程任务的裁判）；三者都建立在 WLA 基座之上，而不是另起炉灶。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA v6（WLA-AAL）产物：感知-行动对齐层（STC × DEX × VAV）（r9）

## 0. 版本定位与一句话

**PRC-VLA v6 = UnifoLM-WLA-1.0-Base 6B（骨）+ WLA-Adapter（接口）+ AAL 感知-行动对齐层（STC/DEX/VAV）+ v5 既有层（PRP/FSC/DSB/SKL/RAM-CX/LWA/MTR/S3P/PES/HTP/LAG/OCP/TFE/XPD/WBX/SLF/TSD/SPX/CAV）**。

- **WLA-Adapter**：把 WLA 的 54 维动作 / 60 维状态接到挑战赛的 4 路图像、EE/夹爪/pivot 接口；把 WLA 的“相对 EE 动作”转成挑战赛的“绝对 EE 目标”。
- **STC**：在线估计头眼/腕眼外参、相机-控制时延、夹爪 TCP/宽度、立体尺度与桌面平面；只服务几何模块，不污染 WLA 的分布内输入。
- **DEX**：在抓取相位提供一个有界、可回退的几何端口：抓取候选、≤2cm/5° 残差、接触/滑移判断、重抓。
- **VAV**：用 WLA 自带的冻结 Qwen VLM 做技能边界的过程验证与失败诊断；蒸馏快头每个 chunk 跑；失败路由到 DEX/CAV/HIR/HTP。**不引入第二个大模型**，符合“单模型”规则。

一句话：**v5 让模型不撞、不让、不错放；v6 让模型先知道自己站在哪、看到的是几毫秒前、夹爪在哪，再知道自己抓到了什么、做到了哪一步。**

## 1. 事实依据（复核日 2026-12-08）

| 事实 | 对 v6 的影响 | 来源 |
|---|---|---|
| 官方规则：单模型完成 32 任务；每任务 10 次；5 类泛化各 2 次；180 秒；总榜按平均成功率，平局看平均步骤分，再平局看提交日期；N 端口远程 API；单任务测试不计榜；每队可获得全部 32 任务真机数据 | 决定了“一个通才模型 + 多端口服务”的架构；不能做任务专用策略集合；长程完成度比单步精度更值钱 | 官方参赛手册/挑战页（检索 2026-12-08） |
| 官网榜单 Coming Soon；`runs.html` 的 256 条为 `gen_leaderboard.py` 随机占位，详情视频 Placeholder；占位平均 20.5%–29.7% | 真实榜单不可用；不能把 30% 当真实上限；v6 的 baseline 必须自己跑 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html) |
| 32 任务与 HF 32 个 `G1_Dex1_*` 数据集对应；合计约 33,276 episodes / 169 小时；HangCup 1043 episodes / 194,564 frames / 30fps；含头双目、双腕、臂/夹爪/腿/躯干状态 | 数据量足够做 WLA 微调；官方数据就是最强的 in-domain 训练集；可用自动标签训练 VAV-S | [HF unitreerobotics](https://huggingface.co/unitreerobotics)（API 直读） |
| 提交接口：`metadata/get_action/reset`；joint/ee 互斥；`obs_delta_indices` 选 obs + 历史堆叠；`image_resize` 服务端缩放；N 个连续端口；每端口独立 episode；记录延迟与动作统计 | 必须做 obs/action adapter；必须做多租户 session 隔离；EE 模式优先（DEX/STC 闭式几何） | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读） |
| WLA-1.0-Base：6B，约 2500 小时、64 任务（54 桌面），支持双指/五指；Dex1 配置只启用 head_stereo_left + wrist_left + wrist_right；动作 54 维、状态 60 维+mask；EE 动作相对当前状态；base command 4 维（vx/vy/vw/height）；冻结 Qwen VLM，只训 DiT action expert + state projector，24GB 单卡可跑，支持 LoRA | v6 的基座与适配器直接依据；右头相机空闲，正好给 STC 立体；pivot 7 维最可能=腰 3+base 4 | [WLA 数据规范](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md)、[微调文档](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md)、[unitree.yaml](https://github.com/unitreerobotics/unifolm-wla/blob/main/unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml) |
| HERO（2602.16705）EE 跟踪 2.44cm；DexVLG（2507.02747）、InDex（2606.12109）、RoboPCA（2603.07691） | DEX 的有界残差/抓取候选可行性；多指部分不适用于 Dex1 | arXiv 摘要直读 |
| Guardian（2512.01946）、ALVA（2608.08273）、ProcVLM（2605.08774）、RoboProcessBench（2606.13040）、e2RUA（2612.10501）、MG-VQA（2608.17129） | VAV 的问题集/保守验证/进度/失败路由；VQA 只做裁判，不直接输出动作 | arXiv 摘要直读 |
| HECK（2611.41721）median <2cm；SyncHeC（2611.02999）约 87ms 时延、+8.1pp；ActiveAlign（2610.36859）G1 主动自标定 | STC 的无标定板/时空标定可行性；v2 withdraw 但 v1 可参考 | arXiv 摘要直读 |
| DiVeR（2610.04933）verifier-guided test-time scaling；LIBERO-Plus 95%→<30%；DreamZero（2602.15325）350ms/4 steps | VAV 可做候选选择但 P2；世界模型暂不做主闭环 | arXiv 摘要直读 |

**v5 保留证据（摘要，不重复展开）**：CoFreeVLA（2601.21712）双臂门控碰撞率 0.54→0.23、成功率 0.45→0.61（CAV-S）；HABIT（2606.31682）人在场数据教出 yielding（SPX/HIR）；CritiqueWheel（2612.02720）特权蒸馏/教师可蒸馏性（TSD-B→VAV-F）；Lee 2020（2010.11251）特权教师-学生（TSD-A）；DC-HIL（2612.05206）/VLPSA（2609.22462）可变权限/安全过滤（让行分级/CAV 投影）。v5 的 PRP/FSC/DSB/HTP/SKL 等模块结论继续有效，细节见历史轮次快照。

**未公开/不可得**：真实榜单、逐任务步骤分公式、N、评测 GPU、相机安装/标定方式、是否允许 episode 开始做微小标定动作；Feishu 任务介绍表 CAPTCHA 不可渲染；WLA 与 32 任务重叠度未实测。以下设计均给出回退路径。

## 2. WLA 基座与挑战赛适配器（P0）

### 2.1 基座规格与选择理由

- **模型**：UnifoLM-WLA-1.0-Base，6B；Qwen VLM backbone + DiT action expert + robot-state projector。
- **训练数据**：约 2500 小时真机、64 任务（54 桌面）；包含 UniBot-V1 Challenge Dataset，与挑战赛同源。
- **动作/状态**：54 维动作、60 维状态 + 60 维 mask；EE 动作是相对当前状态的 SE(3)；状态 EE 是绝对位姿（xyz + rotation-6D）。
- **Dex1 配置**：`unitree_base` 启用左右 EE、左右 gripper、腰、base command、左右腿；图像只用 `head_stereo_left`、`wrist_left`、`wrist_right`。`_ACTIVE_SLOT_SPECS` 明确 Dex1 没有 `left_fig6d/right_fig6d` 和 `base_pose`，所以不需要五指动作。
- **微调**：`trainer.freeze_modules: qwen_vl_interface`；只训 `action_model` + `robot_state_projector`；单张 24GB 可跑；支持 LoRA。**不重训 VLM，不从零训练**。
- **判断**：这是目前与挑战赛最同源、最强的公开起点；但不是官方指定 baseline，必须用 E34 实测零样本覆盖，不能假设 32 任务都见过。

### 2.2 观测适配器（challenge obs → WLA 输入）

WLA Dex1 配置的图像角色只有 3 路：head left、wrist left、wrist right。挑战赛提供 4 路：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`。**右头相机不喂 WLA，专门留给 STC 立体/CAV**——这是“白拿”的一路几何信息。

| 挑战赛 key | WLA key/role | 变换 |
|---|---|---|
| `observation.images.cam_left_high` | `observation.images.head_stereo_left`（`head_left`） | RGB；resize 到 `[336,448]`（WLA `image_size`）；`[0]` 当前帧 |
| `observation.images.cam_left_wrist` | `observation.images.wrist_left`（`cam_wrist_left`） | RGB；resize `[336,448]`；`[0]` |
| `observation.images.cam_right_wrist` | `observation.images.wrist_right`（`cam_wrist_right`） | RGB；resize `[336,448]`；`[0]` |
| `observation.images.cam_right_high` | **不喂 WLA** | 仅 STC 立体/CAV；resize `[336,448]`，与左头同分辨率；E34a 先确认左右头是否同源立体对 |
| `observation.state.left_ee_pose_gripper_base` | `observation.state.left_ee_pose_gripper_base` | `xyz+rpy` → `xyz+rotation-6D`（取 R 前两列） |
| `observation.state.right_ee_pose_gripper_base` | 同上（右） | 同上 |
| `observation.state.left_gripper` / `right_gripper` | 同名 | 用数据集统计归一化；保留原始值给 DEX |
| `observation.state.lower_body` [15] | 腰 `[32:35]` + 左腿 `[48:54]` + 右腿 `[54:60]` | 需用官方数据核对 15 维顺序；按 WLA 统计归一化 |
| `observation.state.left_arm/right_arm` [7] | **不喂 WLA** | 给 STC/IK/DEX 可达性检查 |
| `observation.language` | `observation.language` | 原样 |
| 缺失的 WLA 状态：torso `[35:38]`、base velocities `[38:41]`、base gravity/angular velocity `[41:47]`、height `[47:48]` | 补 0，mask=0 | 挑战赛 obs 没有这些通道；不要伪造物理量 |

**历史堆叠**：WLA Dex1 配置没有显式历史堆叠，先用 `[0]` 当前帧；E34 再对比 `[-2,0]`、`[-4,0]` 是否提升。`obs_delta_indices` 只声明 WLA 真正消费的 key，减少传输；右头相机只在 STC/CAV 开启时声明。

**metadata 草案**：

```python
META = {
    "control_space": "ee",          # WLA Dex1 是相对 EE；挑战赛 EE 是绝对目标；避免 joint IK
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high": [0],
        "observation.images.cam_right_high": [0],   # STC/CAV 用
        "observation.images.cam_left_wrist": [0],
        "observation.images.cam_right_wrist": [0],
        "observation.state.left_ee_pose_gripper_base": [0],
        "observation.state.right_ee_pose_gripper_base": [0],
        "observation.state.left_gripper": [0],
        "observation.state.right_gripper": [0],
        "observation.state.lower_body": [0],
        "observation.state.left_arm": [0],
        "observation.state.right_arm": [0],
    },
    "image_resize": {
        "observation.images.cam_left_high": [336, 448],
        "observation.images.cam_right_high": [336, 448],
        "observation.images.cam_left_wrist": [336, 448],
        "observation.images.cam_right_wrist": [336, 448],
    },
    "action_chunk_size": 10,        # 从 WLA 的 30 步 chunk 取前 10；E34 对比 8/15/30
}
```

### 2.3 动作适配器（WLA 54 维 → 挑战赛 EE/夹爪/pivot）

**关键语义差异**：WLA 的 EE 动作是“相对当前状态的 SE(3)”；挑战赛的 `action.*_ee_pose_gripper_base` 是“基座系下的绝对目标位姿”。必须做相对→绝对复合，不能直接透传。

| 挑战赛动作 | WLA 54 维切片 | 变换 |
|---|---|---|
| `action.left_ee_pose_gripper_base` [6] | `[0:6]`（左 EE 相对 xyz+rotvec） | `T_target = T_current_L @ exp_SE3(a[0:6])`；输出 xyz+rpy |
| `action.right_ee_pose_gripper_base` [6] | `[13:19]`（右 EE 相对） | 同上（右） |
| `action.left_gripper` [1] | `[6:7]` | 用统计反归一化；二值化则映射到最小/最大开口；STC-G 修正实际宽度 |
| `action.right_gripper` [1] | `[19:20]` | 同上 |
| `action.pivot` [7] | 腰 `[26:29]` + base `vx/vy/vw` `[32:35]` + height `[41:42]` | 最可能 = 腰 3 + `vx,vy,vw,height` 4；E34a 用官方示例/数据核对顺序与语义 |
| 不使用 | 左右手 `[7:13]/[20:26]`、torso `[29:32]`、base pose `[35:41]`、腿 `[42:54]` | mask 置 0 / 丢弃 |

**相对→绝对伪代码**：

```python
def wla_ee_to_challenge(a54, obs, cal):
    # WLA: translation in current EE frame, rotation vector; compose with current absolute pose
    T_cur_L = pose_xyz_rpy(obs["observation.state.left_ee_pose_gripper_base"])
    T_cur_R = pose_xyz_rpy(obs["observation.state.right_ee_pose_gripper_base"])
    T_tgt_L = T_cur_L @ se3_exp(a54[0:6])
    T_tgt_R = T_cur_R @ se3_exp(a54[13:19])
    out_L = xyz_rpy(T_tgt_L)
    out_R = xyz_rpy(T_tgt_R)
    pivot = np.concatenate([a54[26:29], a54[32:35], a54[41:42]])   # 腰3 + vx/vy/vw + height；E34a 核对
    return out_L, out_R, a54[6:7], a54[19:20], pivot
```

**pivot 不确定性**：挑战赛 README 只写“Lower-body / pivot target [7]”，没有展开。我们从 WLA 配置推断 `waist(3)+base_command(4)`；如果官方 pivot 实际是 7 个关节目标，则改用 WLA 腰+腿做 IK/裁剪。E34a 必须先跑通一个官方 episode 的 action 对齐，再谈学习。

### 2.4 微调方案

- **数据**：32 个 `G1_Dex1_*` 数据集按 WLA 的 `UnifoLM_G1_Dex1_Dataset` 目录组织；用官方 `dataset_statistics.json` 或重新统计；任务等权合并。
- **冻结**：`qwen_vl_interface` 冻结；只训 `action_model` + `robot_state_projector`；显存不够用 LoRA（官方 `mmdit_lora_frozen_vlm.yaml`）。
- **损失**：沿用仓库的 flow-matching/action-expert 损失与 mask；不另造目标函数；无效维度 mask=0。
- **课程**：先单任务过拟合 1 个 episode（E34a），再 8 任务，再 32 任务；每阶段留 holdout episode。
- **对照**：zero-shot WLA vs 全参 action expert vs LoRA；如果 zero-shot 已经可用，优先 zero-shot + AAL，把微调留给明确缺口。

```python
base = load_wla("UnifoLM-WLA-1.0-Base")
freeze(base.qwen_vl_interface)
trainable = [base.action_model, base.robot_state_projector]
for batch in mix(UnifoLM_G1_Dex1_Dataset, sim, weights="equal_task"):
    obs = wla_obs_adapter(batch)
    a54 = base(obs, batch.language)
    loss = action_expert_loss(a54, batch.action54, batch.action_mask)
    loss.backward(); optimizer.step()
```

## 3. STC：在线时空自标定（P0，零大模型训练）

### 3.1 坐标系与未知量

- `B` 基座，`H_L/H_R` 左右头相机，`W_L/W_R` 左右腕相机，`E_L/E_R` 左右 EE，`T` 桌面。
- 未知/待估：`T_BH_L`、`T_BH_R`、`T_E_L W_L`、`T_E_R W_R`、相机-控制时延 `τ`、左右 TCP 偏移、夹爪命令宽度→实际开口映射、双目基线/焦距、桌面平面 `(n,d)`。
- 初始值：官方数据/URDF 的名义标定；STC 只估计**小残差**，不重新发明大外参。

### 3.2 STC-E：头眼/腕眼外参（无标定板）

- **头眼**：用已知关节角 + 机器人模型 + 头双目深度，渲染机器人手臂/夹爪在候选 `T_BH` 下的 silhouette/depth，做 robust point-to-plane ICP / silhouette 对齐（HECK 思路）。目标：
  `T_BH* = argmin_T Σ ρ(|| depth_obs(u) - depth_render(T, q)(u) ||)`，`ρ` 为 Huber。
- **腕眼**：腕相机没有深度，用“自然运动 + 头双目深度 + 静态场景特征”做 AX=XB/特征 PnP；若场景纹理太弱，退化为“URDF 名义外参 + TCP 残差”，不强行估计。
- **桌面**：头双目点云 RANSAC 拟合平面；输出桌面高度、工作区范围；给 CAV/DEX 用。
- **无标定板**：不用 checkerboard/AprilTag；只用机器人自身模型、关节角、深度和自然运动。

### 3.3 STC-T：时延估计

- 记录高频 EE 速度/位置指令与图像特征位移（头/腕的稀疏光流或物体 mask 质心）。
- 在 `τ ∈ [0, 200ms]` 上最大化相关：
  `τ* = argmax_τ Σ_t < v_t, Δu_{t+τ} > / (||v_t|| ||Δu_{t+τ}|| + ε)`。
- 用滑动窗口 + 中位数抑制抖动；若接口时间戳可用，直接用时间戳，不估。
- 把 obs 历史按 `τ` 对齐后再送 WLA/STC；SyncHeC 的 ~87ms 量级作为先验，不假设固定值。

### 3.4 STC-G：夹爪 TCP 与宽度

- 腕相机看夹爪手指：用已知指宽/指厚 + 颜色分割 + 头双目深度（或 URDF 投影）估计指尖像素位置；结合 STC-E 的腕眼外参，得到 TCP 偏移。
- 夹爪命令宽度 `w_cmd` 与实际开口 `w_act` 做仿射拟合：`w_act = a w_cmd + b`；闭合时用宽度平台/接触修正。
- 不假设有电流通道；挑战赛 obs 只有 `left_gripper/right_gripper` 开度，接触判断用“宽度平台 + 腕部视觉 + 抬升测试”。

### 3.5 STC-S：立体与尺度

- 头双目 `cam_left_high/cam_right_high` @336×448 做 SGBM；左右一致性检查 + 无效 mask；`z = f b / d`。
- FK 锚定：把 EE 投影到图像，比较投影处深度与 FK 的 z，更新基线/焦距的尺度残差（每 episode 一次）。
- 输出：米制点云/高度图/桌面平面；给 CAV 净空、DEX 候选、VAV 空间关系。
- **重要边界**：挑战赛 obs 没有深度通道，头双目是唯一米制深度来源；腕部只有 RGB。若 E34a 发现左右头不是同源/同步立体对，STC-S 退化为“单目 + FK 锚定尺度”，CAV-D 退化为 `h_default`（v5 兜底），DEX 候选只用桌面平面/已知物体尺寸，不强行做点云。

### 3.6 置信度、优化与回退

```python
def stc_estimate(obs_buf, nominal):
    if len(obs_buf) < 8: return nominal
    T_BH = robust_robot_model_align(obs_buf, nominal.T_BH)   # HECK-style
    tau  = estimate_delay(obs_buf, nominal.tau)              # SyncHeC-style
    tcp, width_map = calibrate_gripper(obs_buf, nominal)     # wrist RGB + URDF
    plane = fit_table_plane(stereo_depth(obs_buf))
    conf = combine(T_BH.residual, tau.residual, tcp.residual, plane.inliers)
    if conf < 0.7: return nominal
    return Calib(T_BH=blend(nominal.T_BH, T_BH, alpha=min(conf, 0.5)),
                 tau=tau, tcp=tcp, width_map=width_map, plane=plane, conf=conf)
```

- **只影响几何模块**：STC 不改变 WLA 的图像输入；DEX/CAV/VAV 使用标定后的几何。这样即使标定有偏，也不会把 WLA 的分布内输入搞坏。
- **回退**：置信度低、估计越界、纹理弱、机械臂不可见 → 名义标定；E28 不过门 → 只保留桌面平面/时延，不外参。
- **时间预算**：episode 开始后台线程跑，最多 2 秒；主前向不等；拿不到就先用名义值，后续帧再更新。

## 4. DEX：夹爪抓取端口（P0，解析为主）

### 4.1 DEX-A 抓取候选

- **目标物体**：优先用 WLA 自带的 Qwen VLM/语言 grounding + 轻量分割头（或传统颜色分割 + 头双目深度）得到 mask；不引入第二个任务策略大模型。头双目点云提供米制 3D；腕部 RGB 提供近景纹理/接触，不假设腕部有深度。
- **候选生成**：在物体点云上采样反极点对，法线 PCA + 摩擦锥；检查：
  1. 与桌面/其他物体的碰撞；
  2. 接近方向是否在腕部可达/无奇异；
  3. 夹爪最大开口是否够；
  4. 任务语义（语言 + 物体类别）先验；
  5. 可见性/遮挡。
- **排序**：`score = w1*force_closure + w2*approach_clearance + w3*task_prior + w4*visibility - w5*IK_cost`；取 top-3。
- **与 WLA 的关系**：候选不是替代 WLA 的整段动作，而是给 grasp 相位提供“目标位姿 + 宽度”的参考。

### 4.2 DEX-B 有界残差

只在 `pre_grasp/grasp` 相位、且满足以下任一条件时启用：WLA 的 grasp 置信度低、VAV 判定“未对准”、候选与 WLA 目标差在可修正范围。

```python
def dex_residual(a_abs, cand, cal, phase):
    if phase not in ("pre_grasp", "grasp"): return a_abs
    T_wla = pose_xyz_rpy(a_abs)
    T_cand = cand.T
    dxi = se3_log(inv(T_wla) @ T_cand)          # EE frame
    dxi[:3] = clip(dxi[:3], -0.02, 0.02)        # ≤2cm
    dxi[3:] = clip(dxi[3:], -radians(5), radians(5))
    if norm(dxi[:3]) < 1e-4 and norm(dxi[3:]) < radians(0.5):
        return a_abs
    T_out = T_wla @ se3_exp(dxi)
    w = clip(cand.width + cal.width_bias, cal.w_min, cal.w_max)
    return xyz_rpy(T_out), w
```

- **限幅理由**：HERO 的 2.44cm 说明这个量级可行；超过 2cm/5° 的修正更像“换一个抓取”，应交给重抓而不是硬掰 WLA。
- **不破坏 chunk**：只改 grasp 附近 3–5 步；其他步保持 WLA 原动作；低通防抖。
- **joint 模式回退**：如果必须 joint，则对修正后的 EE 目标做 IK；IK 失败/超限 → 放弃 DEX 修正，保留 WLA 原动作。

### 4.3 DEX-C 接触、滑移、重抓

- **闭合**：按 `w_act` 逐步闭合；宽度出现平台或腕部视觉显示手指接触 → 停止；没有平台 → 继续闭合到最小宽度并标记“可能抓空”。
- **抬升测试**：抬起 1–2cm；比较物体 mask/点云相对 EE 的位移；物体下坠 >5mm 或 mask 与夹爪分离 → 滑移/抓空。
- **重抓**：top-3 候选中换下一个；允许 2 次；每次重抓前用 VAV-L 确认物体还在/没被碰走；仍失败 → 回退 WLA 原动作 + HTP 重试。
- **不假设力/电流**：挑战赛 obs 没有电流；用宽度、视觉、EE 位姿，不编造力信号。

## 5. VAV：VQA 过程验证（P1，单模型内读）

### 5.1 触发时机与问题集

只在技能边界/异常时调用，避免每步 VLM：

| 时机 | 问题（示例） | 用途 |
|---|---|---|
| episode start | 目标物体在不在？语言/场景是否一致？ | 任务锚定 |
| pre-grasp | 夹爪是否对准目标？目标是否被遮挡？ | DEX 触发 |
| post-grasp | 是否抓住？抓的是不是目标？ | 抓取成功判断 |
| pre-place | 目标格是否空？是否有干扰物？ | CAV/P 放置 |
| post-place | 物体是否在目标内？任务是否完成？ | 技能退出 |
| 受扰/人移动后 | 物体是否被移动？场景是否一致？ | HIR 重锚定 |
| 低置信/周期 | 当前进度？是否碰撞？ | 兜底 |

问题集对齐 RoboProcessBench 的 12 类：物体存在、目标身份、夹爪状态、接触、抓取成功、碰撞、进度、子目标完成、空间关系、遮挡、人/物体移动、任务完成。

### 5.2 VAV-L：用 WLA 自带 Qwen VLM 做慢验证

- **同一个模型**：优先复用 WLA 的冻结 Qwen VLM 文本接口；不引入第二个大模型，避免“多模型混合”违规和额外显存。若其指令跟随不足，在同一 backbone 上加 LoRA verifier head（仍是同一个模型）。
- **输入**：2–4 个关键帧（头左 + 双腕；必要时右头），当前 EE/夹爪/技能相位，语言指令；输出结构化 JSON：
  `{grasped, target_ok, collision, progress, subgoal_done, occluded, moved, task_done, confidence}`。
- **保守**：用 ALVA 的 action/language-conditioned 评估思想；对“成功”要求多视角一致；不确定输出 `unknown`，不触发干预。
- **Conformal 校准**：在留出 episode 上收集边界样本，令 `s = 1 - p_success`；取 `q = Quantile(s, 1-α)`，`α=0.02` 控制误报；低于阈值才判失败/成功，否则 `unknown`。校准集按任务分层，避免长任务被短任务淹没。

### 5.3 VAV-S：蒸馏快验证头

- **输入**：WLA 冻结 VLM 的视觉 token（或中间特征）+ EE/夹爪状态 + 技能相位 one-hot。
- **标签**：VAV-L 在官方 32 任务上的伪标签 + 自动标签（EE 位移、夹爪宽度平台、物体 mask 变化、任务成功/失败）。
- **结构**：2–4 层 transformer/MLP 头；输出 grasp success / progress / failure class；<10ms。
- **运行**：每个 chunk 跑一次；置信度高时直接路由；低置信时升级 VAV-L。这样 VLM 只在边界/异常出场，延迟可控。

### 5.4 VAV-F：失败诊断与路由

| 诊断 | 路由 |
|---|---|
| `grasp_empty` / `slip` | DEX 重抓（top-3 候选） |
| `wrong_object` | OCP/SKL 重锚定；VAV-L 复核语言 |
| `collision` | CAV 投影/收缩；DSB 检查 |
| `occluded` / `object_moved` | HIR 重定位；SPX 人手让行可选 |
| `incomplete` | HTP 继续/重试；不提前退出 |
| `unknown` | 保持 WLA 原动作；记录日志，不干预 |

**TSD-B 合并**：原 TSD-B 的“失败挖掘→VLM critique→蒸馏”不再单独做，统一进 VAV-F 的诊断标签与 VAV-S 训练；少一套管线，少一份算力。

### 5.5 可选 VAV-P：测试时选择（P2）

- 用 WLA 采样 2–3 个候选 chunk（不同噪声/温度），VAV-S 打分 progress/success，选最高分（DiVeR 思路）。
- 只在长程任务/低置信时开启；算力×2–3，延迟可能超 300ms；E33 过门才开，否则关闭。

## 6. 集成伪代码：get_action（v5 → v6 diff）

```python
class WLAAALPolicy:
    def __init__(self):
        self.wla = load_wla("UnifoLM-WLA-1.0-Base")
        self.adapter = WLAAdapter()
        self.stc = STC(nominal=load_nominal_calib())
        self.dex = DEX()
        self.vav = VAV(vlm=self.wla.qwen_vl_interface)   # 同一个 VLM
        self.cav = CAV(); self.prp = PRP(); self.dsb = DSB()
        self.hir = HIR(); self.htp = HTP(); self.skl = SKL()
        self.mts = MTSSession()

    def reset(self):
        self.stc.reset(); self.dex.reset(); self.vav.reset()
        self.cal = load_nominal_calib()
        self.cal_future = self.stc.estimate_async(self.cal)

    def get_action(self, obs):
        obs = self.adapter.obs(obs)
        if self.cal_future.done():
            self.cal = self.cal_future.result()

        if self.dsb.fired(obs):                 # v5：ms 级机械扰动
            return self.safe_hold()
        if self.hir.moved(obs):                 # v5 SPX → HIR
            self.htp.reanchor(); return self.safe_hold()

        a54 = self.wla(obs)                      # 30 步 chunk
        a = self.adapter.action(a54, obs, self.cal)   # 相对→绝对 + pivot

        phase = self.skl.phase(obs)
        v = self.vav.fast(obs, phase, a)         # VAV-S 每 chunk
        if v.uncertain:
            v = self.vav.slow_async(obs, phase, a)   # VAV-L 边界/异常；不阻塞当前 chunk

        if v.fail:
            route = self.vav.route(v)
            if route == "DEX":  a = self.dex.regrasp(obs, a, self.cal)
            if route == "HIR":  self.hir.reanchor(); return self.safe_hold()
            if route == "CAV":  a = self.cav.project(a, self.cal)
            if route == "HTP":  return self.htp.retry(obs)

        if phase in ("pre_grasp", "grasp"):
            a = self.dex.correct(obs, a, self.cal)       # ≤2cm/5°
        if phase == "transport":
            a = self.cav.project_transport(a, self.cal)  # v5 CAV
        if phase == "place":
            a = self.cav.place_adjust(a, self.cal)       # v5 CAV-P

        return self.adapter.out(a, self.token)           # 10 步，含 pivot/gripper
```

**延迟预算（T_a=10）**：

| 模块 | 预算 |
|---|---|
| WLA 前向（6B，FP16，单卡） | 100–200ms |
| WLA-Adapter（相对→绝对、pivot、归一化） | <2ms |
| STC | 后台 2s 一次，不阻塞 |
| DEX（候选复用 + 残差） | <5ms（候选生成每 grasp 一次，~20ms） |
| VAV-S | 5–10ms |
| VAV-L（边界异步） | 200–400ms，最多 8 次/task；必要时 300ms hold |
| CAV | 3–6ms |
| p99 目标 | **<300ms**（LAG 监控；VLM 并发受限） |

**§6 交互质量口径**：STC 是后台估计；VAV 边界验证最多 8 次/task，每次 hold ≤300ms；DEX/CAV 是对返回 chunk 的合法几何变换；所有停顿/变换在提交文档中说明，不隐藏。MTS 保证每端口 session 隔离、延迟稳定、动作形态正常。

## 7. 实验矩阵（v6 新增 E28–E36；E1–E27 不变）

| # | 实验 | 目的 | Go/No-Go 门 |
|---|---|---|---|
| E28 | STC 几何精度 | 头眼/腕眼重投影、时延、桌面平面 | 重投影 MAE ≤2cm@30cm；时延误差 ≤30ms；桌面 ≤5mm；不过门→名义值 |
| E29 | STC 闭环 | 8 个抓取/放置任务的抓取成功率 vs 名义标定 | +≥3pp 且无任务回退 >1pp；不过门→STC 只服务 CAV |
| E30 | DEX 抓取 | 抓取候选+有界残差 vs 纯 WLA | 8 任务抓取成功率 +≥5pp；残差 ≤2cm/5°；无任务回退 >1pp |
| E31 | DEX 重抓 | 抓空/滑移后的恢复 | 恢复成功率 +≥5pp；误重抓 <5%；不过门→只保留 1 次重抓 |
| E32 | VAV 离线 | 边界判断 AUROC/误报/延迟 | AUROC ≥0.85；FP ≤2%；快头 <10ms；VLM ≤400ms |
| E33 | VAV 闭环 | 长程任务（PackBag/OrganizeBookshelf/StackBowls） | +≥3pp 且无回退 >1pp；不过门→VAV 只做日志/建议 |
| E34 | WLA 适配/微调 | E34a 单 episode 动作对齐；E34b 32 任务 zero-shot；E34c 微调 vs zero-shot | E34a 动作误差/接口 0 报错；E34c 平均 +≥5pp 或 zero-shot 已够用；否则先修 adapter |
| E35 | MTS 并发 | N 端口、session 隔离、p99 | p99 <300ms；无 OOM/串扰；不过门→限 VLM 并发/减端口 |
| E36 | 全系统 32 任务彩排 | WLA+AAL+v5 端到端 | 32 任务平均 > WLA baseline；无任务回退 >3pp；无崩溃；p99 <300ms |

**消融顺序**：WLA zero-shot → +adapter（E34a）→ +STC（E28/E29）→ +DEX（E30/E31）→ +VAV-S（E32）→ +VAV-L（E33）→ +CAV/PRP/DSB（v5）→ +HIR → +MTS（E35）→ 全系统（E36）。每步留 checkpoint，不过门即回退；FSC/RAM-CX/LWA/TFE 只在出现明确缺口时打开。

## 8. 风险与回退（v6 增量）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| WLA 相对/绝对动作语义搞错 | 动作全错 | E34a 单 episode 对齐；单元测试 `T_abs=T_cur@T_rel`；可视化 | 先用官方 model server 的 Dex1 协议对齐 |
| pivot 7 维顺序/语义不符 | 下半身动作异常 | E34a 用官方示例/数据核对；只发腰+base 4，腿 mask 0 | pivot 置零/保持当前；只控双臂 |
| WLA 零样本不覆盖 32 任务 | 基线低 | 32 任务微调 action expert/LoRA；混 sim | 先 zero-shot + AAL，微调逐步加 |
| STC 标定错误 | DEX/CAV 几何偏 | 置信度门+名义回退；只影响几何模块 | 关 STC 外参，仅保留桌面/时延 |
| DEX 残差与 WLA 冲突 | 抓取更差 | ≤2cm/5° 限幅；只在 grasp 相位；低通 | 关 DEX，保留 WLA 原动作 |
| VAV 幻觉/误报 | 错误重抓/停顿 | conformal 2% FP；多视角；`unknown` 不干预 | VAV 只记日志，不路由 |
| VAV 延迟 | p99 超 300ms | 边界异步；快头；最多 8 次/task；300ms hold | 降到 4 次/task 或只离线 |
| MTS 并发串扰 | episode 状态污染 | 每端口 session；独立 reset；队列隔离 | 每端口独立进程（显存换稳定） |
| “单模型”合规 | 判违规 | 只有 WLA 一个 6B；VAV 复用其 VLM；DEX/STC 解析；无任务专用权重 | 去掉 LoRA verifier，只用 WLA VLM prompt |
| Dex1 硬件假设错误 | DEX/STC 失效 | E34a 用真实 obs 核对；夹爪只有开合则只做宽度 | 关 DEX 手指相关，仅保留 TCP/宽度 |

## 9. 资源与时间

| 项 | 估算 |
|---|---|
| WLA-Adapter | 1 人×1 周（obs/action 映射、相对→绝对、pivot、单 episode 对齐） |
| WLA 微调 | 8×24GB（或 1×24GB smoke）×2–4 天/轮；全参/LoRA 各 1–2 轮；数据转换 3 天 |
| STC | 1 人×5 天 + 1 卡×2 天（E28/E29） |
| DEX | 1 人×7 天 + 仿真/真机评测 3 天（E30/E31） |
| VAV | 1 人×7 天 + 标注/校准 3 天 + VLM 推理（复用 WLA） |
| MTS | 1 人×3 天（E35） |
| 全系统 | 1 人×5 天（E36）；总周期 6–8 周，3–4 人并行 |

**关键路径**：E34a（adapter）→ E34b（zero-shot）→ E28/E30（STC/DEX）→ E32/E33（VAV）→ E36（全系统）。STC/DEX/VAV 可并行开发，但都必须等 E34a 的 obs/action 对齐完成后再接真机。

## 10. 32 任务清单与 HF 映射（核对用）

| 任务族 | 任务 |
|---|---|
| 抓取-放置/整理（18） | Hang the Cup、Fruit Basket Collection、Pack the Doll、Fruit Sorting、Color Arrangement、Place Photo Frames、Organize Bookshelf、Toolbox Storage、Arrange Test Tubes、Organize Tools、Fold Towel、Organize Stationery、Pack Bag、Zip Up、Paper Cup Stacking、Clear Plates、Stack Cups、Stack Bowls |
| 精细装配/插拔（6） | Disconnect Ethernet、Plug Charger、Plug In Ethernet、Unlock、Open Pill Bottle、Pick Out Battery |
| 工具/传送/其他（8） | Spell robot、Store Racket、Conveyor Food Sorting、Store Earphones、Pack Phone、Remove Pinned Note、Organize Pencil Case、Syringe Water Transfer |

HF 仓库改名映射：`ArrangePlates`=Clear Plates、`StoreCups`=Stack Cups、`PourOutMedicine`=Open Pill Bottle、`ConveyorSorting`=Conveyor Food Sorting、`FruitCollection`=Fruit Basket Collection、`StorePaddle`=Store Racket，其余基本同名。WLA 的 54 桌面任务与这 32 项的重叠度未实测，E34b 必须先测 zero-shot 覆盖。

## 11. 来源（检索日 2026-12-08）

- 官网/榜单/运行记录：https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html（均 Coming Soon；runs 为随机占位）
- 参赛手册/任务介绍（Feishu，当前 CAPTCHA 不可渲染）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
- 提交接口：https://github.com/unitreerobotics/unibot_submission（README raw 直读；N 端口/§6 交互质量）
- WLA 模型/代码/文档：https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- WLA 数据规范：https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md
- WLA 微调/服务：https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md
- WLA Dex1 配置：https://github.com/unitreerobotics/unifolm-wla/blob/main/unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml
- HF 32 个 G1_Dex1 数据集：https://huggingface.co/unitreerobotics
- HERO：https://arxiv.org/abs/2602.16705 ；DexVLG：https://arxiv.org/abs/2507.02747 ；InDex：https://arxiv.org/abs/2606.12109 ；RoboPCA：https://arxiv.org/abs/2603.07691
- Guardian：https://arxiv.org/abs/2512.01946 ；ALVA：https://arxiv.org/abs/2608.08273 ；ProcVLM：https://arxiv.org/abs/2605.08774 ；RoboProcessBench：https://arxiv.org/abs/2606.13040 ；e2RUA：https://arxiv.org/abs/2612.10501 ；MG-VQA：https://arxiv.org/abs/2608.17129
- HECK：https://arxiv.org/abs/2611.41721 ；SyncHeC：https://arxiv.org/abs/2611.02999 ；ActiveAlign：https://arxiv.org/abs/2610.36859
- DiVeR：https://arxiv.org/abs/2610.04933 ；DreamZero：https://arxiv.org/abs/2602.15325
- v5 保留证据：CoFreeVLA https://arxiv.org/abs/2601.21712 ；HABIT https://arxiv.org/abs/2606.31682 ；CritiqueWheel https://arxiv.org/abs/2612.02720 ；Lee 2020 https://arxiv.org/abs/2010.11251 ；DC-HIL https://arxiv.org/abs/2612.05206 ；VLPSA https://arxiv.org/abs/2609.22462
- v5 既有来源（PRP/FSC/DSB/CAV/SPX/TSD、数据集结构、任务族）不变；关键证据见上文“v5 保留证据”，完整快照见 `workspace/rounds/` 历史轮次

## 12. 一句话押注

**v6 的胜负手是 WLA-Adapter + STC 的“接口对齐 + 几何对齐”组合**：先把 54 维动作正确接到挑战赛的绝对 EE/夹爪/pivot，再用机器人自身运动把外参/时延/TCP 标到 2cm/30ms 级；这两件事零大模型训练、单卡可验证、失败可回退，直接决定 WLA 6B 的先验能不能落成真机成功率。DEX 是抓取相位的第二杠杆，VAV 是长程任务的裁判；三者都建立在 WLA 基座之上，而不是另起炉灶。
<!-- ARTIFACT:END -->