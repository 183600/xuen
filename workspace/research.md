# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL2 参赛创新研究（灵感循环 · 放置 / 激光雷达 / 传感器标定）· session r3 · 第 2 轮

**本轮随机灵感词**：放置、激光雷达、传感器标定
**上一轮基础**：SC2M-6 / TEMPO-SCOPE+ / UniBot-V2（HTD 分层任务分解、SPAC 仿真预测避障、VSEC 虚实融合进化）。本轮先做一次“接口现实核查”，发现上一轮的 1kHz JIC/CBF/SPAC/VSEC 依赖评测并不提供的扭矩接口、动态障碍物状态与物理引擎接口；因此**不推倒重来，但做大幅修剪**：保留“单模型版本化交付、语言条件、离线数据飞轮、场景/任务条件先验”，把创新整体上移到**策略层**——用头部立体相机做伪 LiDAR，用放置中心头解决“最后一厘米”，用在线标定令牌吸收跨机器人几何差异。

> 核实结论：用户所指即**宇树科技 UniBot 世界挑战赛（UniBot-V1）**，不是其他同名项目；以下均按该赛事展开。

## 0. 赛事核实与上一轮纠偏（2026-12-07）

### 0.1 已核实事实

| # | 事实 | 与本轮的关系 | 来源 |
|---|---|---|---|
| F1 | 平台为 Unitree G1 + Dex1 夹爪；32 项桌面任务、官方口径 32,000 演示/169 小时；五类泛化场景为位置变化、干扰物、背景差异、未见物品、人为干扰；按平均成功率 + 步骤分排名 | 任务与评分总框架 | [S1][S2][S11][S12] |
| F2 | 提交接口的观测只有：4 路 RGB（头部左/右 480×640、左右腕 480×640）、左右臂 7+7 关节、左右末端位姿 6+6（base 系）、左右夹爪 1+1、下肢 15 维、语言指令；**没有深度、LiDAR、力/触觉、物体位姿、动态障碍物状态** | 直接决定“激光雷达”只能做软件伪 LiDAR；“放置”必须靠视觉/几何闭环 | [S5] |
| F3 | 动作只有 joint 或 ee 二选一：7+7 关节目标或 6+6 末端位姿目标，加夹爪 1+1、pivot 7；支持 action chunk；**执行器在评测端，选手不接触 1kHz 扭矩环** | 上一轮 JIC/CBF/JOE/SPAC 全部不可部署，必须删除 | [S5] |
| F4 | 数据为 32 个 HF repo，实测合计 **33,276 episodes**（单任务 969–1,533），169 小时、30 fps、640×480；头部为**已校正立体对**，腕部为单目；特征含 `state_d435`、`state_torso`、`recomputed_ee_valid`，但**无 depth、无 torque** | 立体伪 LiDAR 的数据基础；`state_d435` 可做标定监督 | [S6][S7][S10] |
| F5 | 官方总榜截至检索日仍显示“Coming Soon”；公开 Runs 页最高单任务成功率 **30.6%**（spirit/VLAGO，Arrange Test Tubes），其余多为 18–28% | 与“榜首不到 30%”的方向一致，但不能把单任务最高值当成总榜平均 | [S3][S4] |
| F6 | 官方开源 UNICALIB，支持 G1 头部双目、腕部相机、eye-in-hand/eye-to-hand 标定 | “传感器标定”不是空想，是官方认可的一等公民 | [S8] |
| F7 | 评测按 N 台测试机器人随机顺序跑，提交方需从 8765 起暴露 N 个连续端口；每步延迟、延迟稳定性、动作统计规律都会被记录 | 接口工程（时延、并发、动作规整）直接影响可信度与成绩 | [S5] |
| F8 | 官方规则文档在飞书登录后可见；步骤分的细项、测试重复次数、是否允许测试时几何自标定，尚未公开核实 | 本文对“步骤分”只做“完成度/步骤质量”的保守理解；在线优化需向主办方确认 | [S15] |
| F9 | 官方开源 UnifoLM-VLA-0（Qwen2.5-VL-7B 骨干，单策略 12 类任务），可作为单模型起点 | 模型架构的可行底座 | [S9] |
| F10 | 外部研究 StereoPolicy 在真实桌面任务上显示：立体输入优于 RGB、RGB-D 与点云基线，尤其利于精确操作 | 支撑“立体伪 LiDAR”而非“再加一个 RGB-D 传感器”的路线 | [S14] |

### 0.2 上一轮假设的降级/删除

| 上一轮内容 | 核实结果 | 本轮处理 |
|---|---|---|
| F19 “官方提供子任务阶段标注” | 未在官方接口/数据卡中找到阶段标签 | **降级为假设**：阶段由演示中的夹爪开合、末端速度、变点检测自动挖掘（PDA） |
| F20 “评测期可调用 MuJoCo/Brax 步进仿真” | 接口只收 obs、回 action，不提供物理引擎调用 | **删除**：SPAC/VSEC 的在线仿真回路不再成立 |
| F21 “测试集提供动态障碍物状态” | 只有 RGB；人为干扰需从图像中检测 | **改写**：HAL 视觉人干扰安全层，不做 1kHz 预测控制 |
| F22 “官方 baseline 采用分阶段策略 +8%” | 未找到官方出处 | **删除**，不作为论据 |
| JIC/CBF/JOE 1kHz 关节环 | 选手不接触扭矩环 | **删除**；所有创新限制在 action chunk 级 |
| E-Front 8 组合在线锦标赛 | 单模型赛道；在线多模型选择既不合规也不现实 | **删除**；改为单 checkpoint + 任务/场景条件 + 离线验证 |
| SCB-Sparse-Material 材料板 | 多专家组合有“多模型”嫌疑，且评测回合不足以在线选板 | **修剪**为单 VLA + LoRA/适配器 + 几何侧枝 |
| AFW/SRA 飞轮 | 思路可用，但上一轮实现过重 | **保留简化版**：离线硬负例挖掘与成功率一致性加权，不做在线伪标签闭环 |

**保留的连续性**：单模型版本化交付、语言条件、离线数据飞轮、场景/任务条件先验、对“泛化五轴”的显式建模。**本轮的新主线**：放置、伪 LiDAR、标定。

## 1. 榜单头部在做什么，瓶颈在哪

公开 Runs 页的头部条目包括 DreamZero/World Model Lab、spirit/VLAGO、DM/Embodied AI Institute、MolmoAct/DexHacker、gr00t/Humanoid Dynamics、PI/RoboReasoner、GigaBrain/xembody 等，基本是**通才 VLA 或世界模型路线**；单任务成功率 18–30.6% [S4]。这说明：

1. **“更大的 VLA”不是唯一瓶颈**。这些条目已经用上了强预训练模型，但仍在五类泛化轴上大幅掉点；数据固定、接口无深度/力，继续堆参数边际收益有限。
2. **放置/插入是共同终态**。32 项任务中绝大多数以“把物体放到某个位置/容器/接口”结束；最后一厘米的位姿误差、释放时机、接触判断，直接决定成功率与步骤分。
3. **背景/干扰物/位置变化是几何问题**。单目 RGB 策略容易 latch 到纹理与背景；显式 3D 几何是正交的增益来源。
4. **跨机器人标定被低估**。N 台测试机器人、不同相机安装/焦距/时延；头部外参或腕部手眼的小偏差，会在 base 系末端目标上放大成厘米级放置误差。
5. **远程服务时延会吃掉策略优势**。每步延迟与动作规整度被记录 [S5]；chunk 过期、端口并发、尾延迟抖动，都会让离线很好的模型在真机上“看起来不会”。

因此本轮的下注不是“再训一个更大的 VLA”，而是：**在单模型内加入可标定的几何通路与放置专用通路**。

## 2. 灵感词交叉分析

### 2.1 「放置」→ 放置中心头 PCH + 最后一厘米残差 LCR

**直觉**：现有 VLA 把“去哪放、怎么放、何时松手”混在一个动作回归里；放置的失败模式却很结构化——目标点偏 1–2 cm、姿态差 5–10°、插入轴不对、松手过早/过晚。把这些拆成显式预测与闭环修正，比让一个大模型端到端碰运气更稳。

**形式化雏形**：
- 从演示中挖掘“放置段”：夹爪闭合后、末端速度下降、最终夹爪打开前的区间；以释放时刻的末端位姿作为放置目标 $g\in SE(3)$。
- 目标不预测绝对 base 系坐标，而预测**相对物体/容器的局部偏移** $\Delta g$：$g=T_{\text{obj}}\Delta g$。这样位置变化、桌面平移不会直接破坏目标。
- 同时预测间隙 $c$、插入轴 $a$、稳定/可释放分数 $s$。
- 当末端距目标 <5 cm，切入 LCR：腕部图像 2D 残差 + 头部立体深度残差 + 关节跟踪误差接触代理，小步闭环，稳定后再松爪。

### 2.2 「激光雷达」→ 立体伪 LiDAR SPL（不是加装 LiDAR）

**关键现实**：接口没有 LiDAR，也不能自行加装后指望评测端把点云传进来；只能使用 `cam_left_high` / `cam_right_high` 这对**已校正立体图** [S5][S7]。因此把“激光雷达”转译为：

- 立体视差 → 度量深度：$Z=f_xB/d$；
- 反投影得头部左相机系点云，再用标定令牌变到 base 系；
- 转成**距离图像（range image）**：方位角、俯仰角、距离、置信度四通道，像 LiDAR 一样稀疏、度量、对纹理/背景不敏感；
- 点云 + 距离图双编码，作为 VLA 的几何侧枝；
- 用桌面平面 RANSAC + 已知 base 高度做**尺度锚定**，用夹爪关键点 PnP 做**外参自标定**。

这不是“再堆一个 RGB-D 输入”，而是把已有的双目数据变成**可标定、可解释、可置信度门控**的 3D 表征。

### 2.3 「传感器标定」→ 在线标定令牌 OCT + 时延标定 TCE

**直觉**：训练数据来自一套/少数几套采集装置；测试是 N 台机器人。头部双目外参、腕部手眼、双目基线/焦距、相机与本体时间戳、网络往返时延，任何一项漂移都会让“放置目标”偏。官方甚至专门开源了 UNICALIB [S8]，说明这是实际痛点。

**形式化雏形**：
- 标定状态 $\kappa=(T_{B\leftarrow C_L}, f_x,c_x,c_y,B,\delta_t,T_{E\leftarrow C_w})$；
- 训练期用数据中的 `state_d435`、`state_torso` 作为**特权监督**，训练标定头 $h_\kappa$ 从短观测窗 + 本体状态预测 $\kappa$；
- 测试期**安全模式**只做前向预测，不做任何优化；**激进模式**可在回合开始用夹爪关键点重投影 + 桌面平面做 3–5 步 Gauss-Newton（只优化几何参数，不更新模型权重），但需先确认规则允许；
- 把 $\kappa$ 与置信度编码成 calibration token，注入 VLA（FiLM/拼接），让策略“知道自己当前标定得好不好”；
- 时延 $\delta_t$ 用指令关节速度与观测关节速度的互相关估计，自适应调整 action chunk 长度与执行偏移。

## 3. 统一命题：CALIPER

**CALIPER** = **CAL**ibrated **I**nference-time **P**seudo-LiDAR **E**mbedding for **R**eliable placement。

一句话：**一个 checkpoint 内，语言条件 VLA 主干 + 立体伪 LiDAR 几何侧枝 + 放置中心头 + 最后一厘米残差 + 标定令牌 + 时延自适应执行，专门把“最后一厘米”从碰运气变成可测量、可闭环、可标定的工程问题。**

```
4 RGB + proprio + language
        │
        ├─► VLA backbone (UnifoLM-VLA-0 / π0.5 / GR00T N1.5, LoRA)
        │        │
        │        ├─► action chunk head (ee pose + gripper + pivot)
        │        ├─► PCH placement head (g, clearance, axis, settle)
        │        └─► LCR last-cm residual head (wrist 2D/ depth residual)
        │
        ├─► SPL stereo pseudo-LiDAR (disparity → range image + point cloud)
        │        └─► geometry tokens ──cross-attention──► VLA
        │
        └─► OCT calibration head (T_base_cam, f, B, delay) ──► calibration token
                 │
                 └─► TCE: adaptive chunking + multi-port batched serving
```

## 4. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| C1 SPL 立体伪 LiDAR | 接口无深度/LiDAR；背景/干扰/位置变化 | 双目视差 → 距离图 + 8k 点云；Range CNN + PointNet 编码；置信度门控融合进 VLA | 1–2 GPU；SGBM 5–10ms 或轻量立体网络 15–25ms |
| C2 PCH 放置中心头 | 放置/插入是主终态；最后一厘米失败 | 预测相对物体/容器的 6DoF 目标、间隙、插入轴、稳定分数；K 候选 + 排序 | 1 GPU；标签自动挖掘，无需新标注 |
| C3 LCR 最后一厘米残差 | 末端接近后大模型分辨率不够；释放时机 | 腕部裁剪图 + 立体深度 → 2D/深度残差；关节跟踪误差做接触代理；稳定后松爪 | 1 GPU；2 周 |
| C4 OCT 在线标定令牌 | 跨机器人外参/基线/时延漂移 | 特权 `state_d435` 监督标定头；安全模式前向，激进模式夹爪 PnP；token 注入策略 | 1 GPU；UNICALIB 离线 |
| C5 TCE 时延标定与执行 | N 端口并发、延迟被记录 | 互相关估时延；自适应 chunk；共享模型动态批处理；p99 监控与降级 | CPU/GPU；1 周工程 |
| C6 PDA 放置数据放大器 | 数据只有 32 任务；放置段无标签 | 夹爪/末端信号变点检测挖放置段；相对目标重标定；SE(3) 硬负例 | CPU；1 周 |
| C7 HAL 人干扰安全层 | 五类泛化中的人为干扰 | 头部 RGB 检测人手/手臂 → 立体 3D；进入安全距离则暂停/后退 chunk | 1 GPU；1 周 |
| C8 POV 放置结果验证器（可选） | 候选目标多，需选一个 | 轻量世界模型/分类器预测候选放置的成功/稳定概率，仅做策略级重排 | 1 GPU；需失败样本 |
| C9 GAA 几何可供性头（可选） | 未见物体 | 点云上预测抓取/放置可供性点与接近方向，语言条件化 | 1–2 GPU；2 周 |

## 5. 与现有方案的差异

| 维度 | 常见做法 | CALIPER 的差异 |
|---|---|---|
| 视觉输入 | 单目 RGB VLA | 单目 RGB + **立体伪 LiDAR**；几何分支对背景/纹理变化更稳 |
| 深度 | 外接 RGB-D 或点云策略 | 不依赖额外传感器；用已有双目 + 标定；透明物体低置信度时回退 RGB |
| 放置 | 端到端动作回归 | 显式 6DoF 目标 + 相对物体参数化 + 最后一厘米闭环 + 释放验证 |
| 标定 | 离线标定一次，假设不变 | 标定作为**策略条件**；安全模式前向预测，激进模式几何自标定；置信度门控 |
| 世界模型 | 大视频世界模型做规划 | 只用轻量结果验证器做候选重排；不在 1kHz 做预测控制 |
| 单模型 | 多任务共享主干 | 一个 checkpoint + LoRA/适配器 + 几何/放置/标定头；不做多模型在线选择 |
| 接口 | 固定 chunk、单端口 | 时延标定 + 自适应 chunk + N 端口动态批处理 + 状态隔离 |

## 6. 技术可行性与资源

**数据**：32 个 HF repo、33,276 episodes、约 811GB [S6][S10]；头部双目已校正 [S7]；`state_d435`/`state_torso` 可做标定监督；无 depth/torque，但立体自监督可补 depth 监督，接触只能用跟踪误差代理。**不需要新增人工标注**：放置段、目标、硬负例都可从演示自动挖掘。

**算力**：
- 训练：8×A100/H100，LoRA 微调 2–3 天；立体自监督预训练 1–2 天；PCH/LCR 头 1 天。
- 推理：单张 24GB GPU 可服务 2–3 个端口；VLA 7B FP16 + TensorRT 约 50–80ms/chunk；SGBM 5–10ms；几何编码 5ms；总 p50 约 70–100ms。若超预算，降为 3B 模型或 RGB-only 回退。
- 存储：数据 811GB；训练缓存另计。

**接口**：选择 `ee` 控制空间（放置精度更直接）；`obs_delta_indices` 只声明必要键；图像 resize 到 256×320；action chunk 8–16 自适应；N 端口共享模型 + 每端口独立状态。

**人力/周期**：2–3 人 × 8 周；第 1–2 周数据/标定/立体，3–4 周模型与放置头，5–6 周真机 debug，7–8 周全任务跑分与迭代。

## 7. 落地步骤

1. **W1 数据审计**：解析 32 个 repo 的 `info.json`/`stats.json`；确认头部双目是否严格校正；统计 `state_d435` 分布；建立放置段挖掘脚本。
2. **W1–W2 立体基线**：SGBM/轻量立体网络 → 距离图/点云；用桌面平面与已知 base 高度做尺度锚定；在本地 G1 或公开 G1 数据上验证深度误差。
3. **W2 标定头**：用 `state_d435`/`state_torso` 训练 $h_\kappa$；加合成扰动（焦距 ±5%、基线 ±10%、外参 ±2cm/±2°）做 domain randomization；实现夹爪关键点 PnP 自标定。
4. **W3 放置头**：挖掘放置段与目标；训练 PCH（相对目标 + 稳定分数 + 硬负例）；离线评估平移/旋转误差与候选排序 AUC。
5. **W4 LCR**：腕部裁剪、2D/深度残差、接触代理、释放门控；在本地/仿真回放中验证。
6. **W5 融合与压缩**：SPL/OCT token 注入 VLA；LoRA 微调；TensorRT/FP16；延迟 benchmark。
7. **W6 真机单任务 debug**：优先 Arrange Test Tubes、Plug Charger、Stack Bowls、Hang Cup、Place Photo Frame；每个任务少量回合，做消融。
8. **W7 泛化扰动**：位置/背景/干扰物/未见物体/人干扰的本地扰动测试；修 HAL 与回退。
9. **W8 全任务跑分**：32 任务计分跑；失败分类；迭代最有希望的 1–2 个组件。

## 8. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R1 | 透明/反光物体（试管、注射器、杯子）立体失效 | 左右一致性/置信度门控；腕部近距；单目深度/轮廓先验；RGB 分支加权 | 该任务降级为 RGB-only VLA |
| R2 | 标定头在测试域外推失败 | 合成扰动训练；置信度输出；桌面平面/夹爪 PnP 校验；保守先验 | 使用数据先验标定，仅做腕部视觉伺服 |
| R3 | 立体 + VLA 超出时延预算 | SGBM/轻量网络；TensorRT；图像 resize；自适应 chunk；几何分支跳帧 | 关闭 SPL，回退 RGB-only |
| R4 | 放置头过拟合训练目标 | 相对物体参数化；SE(3) 硬负例；跨任务共享；语言条件 | 只用 VLA 动作 + LCR |
| R5 | 非放置任务回退 | 多任务损失平衡；放置任务过采样但不过度；全 32 任务验证 | 按任务类型门控 PCH |
| R6 | 规则不允许测试时几何优化 | 默认安全模式（纯前向）；激进模式需书面确认 | 只用标定头预测 |
| R7 | 多端口状态泄漏/并发尾延迟 | 每端口独立状态；动态批处理；请求队列；p99 监控；压测 | 每端口独立进程（更贵但隔离） |
| R8 | 人干扰误检导致停顿 | 置信度 + 迟滞；只在安全距离内触发；短暂 pause 而非长停 | 关闭 HAL |
| R9 | 步骤分因额外校准动作变差 | 不做显式校准动作；用自然运动/首帧估计；校准只在前向 | 跳过自标定 |
| R10 | 数据无 depth/torque，监督不足 | 立体自监督；跟踪误差接触代理；特权 `state_d435` 只用于训练 | 只用 RGB 动作监督 |

## 9. 本轮最值得押注的创新点

**OCT + SPL + PCH 的组合：把头部双目变成“可标定的伪 LiDAR”，再用标定令牌条件化放置中心头。** 它不依赖接口没有的深度/力传感器，直接针对“最后一厘米”和跨机器人几何漂移这两个最确定的失分点；单点失败也可回退到 RGB-only + LCR，风险可控。

## 10. 来源（检索日期均为 2026-12-07）

| 编号 | 来源 | 链接 |
|---|---|---|
| S1 | UniBot 世界挑战赛官网首页 | https://unibot.unitree.com/ |
| S2 | 官方挑战赛/任务集页 | https://unibot.unitree.com/challenges.html |
| S3 | 官方排行榜（检索日仍为 Coming Soon） | https://unibot.unitree.com/leaderboard.html |
| S4 | 官方 Runs 页（公开单任务运行记录） | https://unibot.unitree.com/runs.html |
| S5 | 官方提交模板 README（观测/动作/端口/时延） | https://github.com/unitreerobotics/unibot_submission |
| S6 | HuggingFace UniBot-V1 Challenge Dataset 合集 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| S7 | HF 数据卡与 `meta/info.json`（HangCup 示例） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup |
| S8 | Unitree UNICALIB 相机标定工具 | https://github.com/unitreerobotics/uni_calib |
| S9 | Unitree UnifoLM-VLA 开源模型 | https://github.com/unitreerobotics/unifolm-vla |
| S10 | Kinetic Blocks 对 UniBot 数据集的独立统计 | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge |
| S11 | ITBear 赛事报道（五类泛化/评分） | https://www.itbear.com.cn/html/2026-07/1439432.html |
| S12 | 凤凰网赛事报道 | https://tech.ifeng.com/c/8ueO0H1KMK7 |
| S13 | 智造在线赛事解读（DAPTO 2/评分） | https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html |
| S14 | StereoPolicy 论文（立体输入优于 RGB/RGB-D/点云的真实桌面证据） | https://arxiv.org/html/2605.09989v1 |
| S15 | 官方规则文档（飞书，需登录；细项未核实） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL2 产物：CALIPER 完整设计（单模型 / 策略层 / 可标定伪 LiDAR 放置）

## 1. 名称与一句话

**CALIPER** = **CAL**ibrated **I**nference-time **P**seudo-LiDAR **E**mbedding for **R**eliable placement。

一句话：**在一个 checkpoint 内，用头部双目构造可标定的伪 LiDAR，用标定令牌条件化 VLA，用放置中心头与最后一厘米残差把“放哪儿、怎么放、何时松手”变成显式、可测量、可回退的策略层问题。**

## 2. 核心思想（五句）

1. **接口决定架构**：评测只给 4 路 RGB、本体状态、语言，不给深度/力/触觉/障碍物状态，也不给 1kHz 扭矩环；因此所有创新必须在 `obs → action chunk` 层完成，不能假设底层控制。
2. **双目就是现成的“激光雷达”**：头部左右目已校正，视差可转度量点云/距离图；它比单目 RGB 更抗背景/纹理变化，且不需要额外传感器。
3. **放置要显式建模**：预测相对物体/容器的 6DoF 目标、间隙、插入轴、稳定分数；最后一厘米用腕部图像闭环，稳定后再松爪。
4. **标定要进入策略**：头部外参、双目基线/焦距、腕部手眼、观测-动作时延都编码成 calibration token；安全模式只前向预测，激进模式才做几何自标定。
5. **单模型、可回退**：一个 VLA 主干 + LoRA/适配器 + 几何/放置/标定头；任何新组件失效都能退回 RGB-only + 动作 chunk，符合单模型赛道与远程评测的稳定性要求。

## 3. 形式化定义

### 3.1 观测与动作

观测：
$$
o_t=\left(I^{hl}_t,I^{hr}_t,I^{wl}_t,I^{wr}_t,\;q^{arm}_t,\;x^{ee}_t,\;g^{grip}_t,\;q^{body}_t,\;l\right)
$$
其中 $I^{hl},I^{hr}$ 为头部左右目（数据中已校正），$I^{wl},I^{wr}$ 为腕部单目，$q^{arm}\in\mathbb R^{14}$，$x^{ee}\in SE(3)^2$（base 系），$g^{grip}\in\mathbb R^2$，$q^{body}\in\mathbb R^{15}$，$l$ 为语言。

动作 chunk（选择 `ee` 控制空间）：
$$
a_{t:t+H-1}=\left(x^{ee,L}_{t+h},x^{ee,R}_{t+h},g^{L}_{t+h},g^{R}_{t+h},p_{t+h}\right)_{h=0}^{H-1}
$$
$p$ 为 pivot/下肢目标。评测端执行，选手不接触扭矩。

### 3.2 SPL：立体伪 LiDAR

**视差与深度**：设校正后焦距 $f_x$、基线 $B$、视差 $d(u,v)$：
$$
Z=\frac{f_xB}{d},\qquad
X=\frac{(u-c_x)Z}{f_x},\qquad
Y=\frac{(v-c_y)Z}{f_y}.
$$
**点云**：$P_t=\{X,Y,Z\}$ 变换到 base 系：
$$
P^B=T_{B\leftarrow C_L}P^{C_L}.
$$
**距离图**：对每个点计算
$$
r=\|P\|,\qquad \theta=\operatorname{atan2}(X,Z),\qquad \phi=\arcsin(Y/r),
$$
量化到 $H_r\times W_r$（建议 $64\times180$），通道为 $(r,\theta,\phi,c)$，$c$ 为左右一致性/纹理置信度。

**编码**：
$$
z^g_t=E_g\left(R_t,P_t\right),\qquad
z_t=z^{vla}_t+\alpha(c_t)\,\operatorname{CrossAttn}\left(z^{vla}_t,z^g_t\right),
$$
$\alpha(c_t)\in[0,1]$ 为置信度门控；透明/反光物体视差置信度低时自动降权，回退 RGB。

**尺度锚定**：对点云做桌面平面 RANSAC，得平面 $(n,b)$；已知 base 到桌面高度 $h_b$，估计尺度 $s$：
$$
s^*=\arg\min_s\sum_{p\in\text{plane}}\left(s\,n^\top p+b-h_b\right)^2.
$$
若平面点不足，使用标定令牌给出的 $s=1$；若标定置信度低，使用腕部近距视差做局部尺度校验。

### 3.3 PCH：放置中心头

**相对目标参数化**：设物体/容器位姿 $T_{obj}$（由分割 + 点云拟合；失败时退化为末端相对），放置目标
$$
g=T_{obj}\,\Delta g,\qquad \Delta g\in SE(3).
$$
预测头输出：
- 平移混合密度 $\{(\mu_k,\Sigma_k,\pi_k)\}_{k=1}^{K}$，$K=5$；
- 旋转用 6D 表示 + 归一化，或 von Mises-Fisher；
- 间隙 $\hat c$、插入轴 $\hat a$、稳定/可释放分数 $\hat s\in[0,1]$。

**损失**：
$$
\mathcal L_{place}=
-\log p(g\mid o,l)
+\lambda_o\left\|\log\left(R_g^\top\hat R\right)\right\|^2
+\lambda_s\operatorname{BCE}(\hat s,s)
+\lambda_r\sum_{(g^+,g^-)}\max\left(0,m+\hat s(g^-)-\hat s(g^+)\right).
$$
其中 $g^+$ 为演示目标，$g^-$ 为 SE(3) 扰动硬负例（平移 1–5 cm、旋转 5–15°）。

**候选选择**：
$$
g^*=\arg\max_{g\in\{g_1,\dots,g_K\}}
\left[
\hat s(g)-\lambda_c\max(0,c_{\min}-\hat c(g))-\lambda_u\operatorname{tr}\Sigma(g)
\right],
$$
可选 POV 重排（见 3.8）。

### 3.4 LCR：最后一厘米残差

**触发**：$\|x^{ee}-g^*\|<5$ cm，或腕部图像中目标可见且置信度高。

**输入**：腕部裁剪 $C_t$（128×128）、目标在腕部图像的投影 $u^*=\pi\left(T_{C_w\leftarrow B}g^*\right)$、本体状态。

**输出**：图像残差 $(\Delta u,\Delta v)$、深度残差 $\Delta z$、释放分数 $\hat r$。

**执行**：小步、低增益：
$$
x^{ee}_{t+1}=x^{ee}_t+\eta\,T_{B\leftarrow C_w}\left[\Delta u,\Delta v,\Delta z,0,0,0\right]^\top,
$$
$\eta$ 随残差范数衰减；chunk 长度 2–4。

**接触代理**：无扭矩/力传感器，用指令与观测的关节跟踪误差
$$
\epsilon_t=\left\|q_t-q^{cmd}_{t-1}\right\|_2
$$
与夹爪状态联合判断接触；$\epsilon_t>\tau_c$ 且夹爪闭合时降低 $\eta$、等待 2–3 帧。

**释放门控**：仅当 $\hat r>\tau_r$ 连续 $N_r$ 帧，且腕部光流/物体位移低于阈值时开爪；否则保持、微调、重试。

### 3.5 OCT：在线标定令牌

**标定状态**：
$$
\kappa=\left(T_{B\leftarrow C_L},\,f_x,c_x,c_y,B,\,\delta_t,\,T_{E\leftarrow C_w}\right).
$$

**训练**：标定头 $h_\kappa$ 输入短观测窗 + 本体状态，输出 $\hat\kappa$ 与置信度；监督来自数据中的 `state_d435`、`state_torso`（特权信息），并做合成扰动：
- 焦距 ±5%、主点 ±5 px、基线 ±10%；
- 头部外参 ±2 cm / ±2°；
- 时延 0–100 ms；
- 图像 resize/压缩噪声。

**安全模式（默认）**：只做前向预测，不优化：
$$
z^\kappa=\operatorname{MLP}\left(\hat\kappa,\operatorname{conf}\right),
$$
通过 FiLM 注入 VLA：
$$
h\leftarrow \gamma(z^\kappa)\odot h+\beta(z^\kappa).
$$

**激进模式（需规则确认）**：用夹爪关键点 + 桌面平面做 3–5 步 Gauss-Newton：
$$
T^*=\arg\min_T\sum_i\rho\left(\pi\left(K,T^{-1}p_i^B\right)-u_i\right)+\lambda\|T-T_0\|^2,
$$
$p_i^B$ 由正运动学给出，$u_i$ 为头部图像中检测到的夹爪关键点；不更新任何模型权重。

**时延标定**：
$$
\delta_t^*=\arg\max_\delta\sum_t\left\langle\dot q_{t+\delta},\dot q^{cmd}_t\right\rangle,
$$
滑动窗口 100–200 步；$\delta_t^*$ 用于动作 chunk 的执行偏移与长度选择。

### 3.6 TCE：时延标定与执行

**自适应 chunk**：
$$
H_t=\arg\min_H\;\mathbb E\left[\text{staleness}(H)\right]+\lambda\,\text{risk}(H),
$$
若 p99 延迟 >100 ms，优先降 $H$ 或关闭 SPL；若延迟稳定且低，增大 $H$ 提高吞吐。

**多端口服务**：
- N 个 WebSocket 端口（8765 起），每端口独立 `reset`/历史/状态；
- 共享一个模型，动态批处理窗口 5 ms，最大 batch 6；
- 每端口请求队列，禁止跨端口状态共享；
- TensorRT/FP16、CUDA Graph、预分配缓冲、避免 Python GC 抖动；
- 监控 p50/p99、动作 NaN/越界、chunk 形状。

**动作规整**：裁剪到关节/位姿限幅，低通/斜率限制，保证 chunk 内连续；拒绝 NaN/Inf。

### 3.7 PDA：放置数据放大器

**放置段挖掘**：对每条演示计算信号 $(\|v^{ee}_t\|,\text{gripper}_t,\Delta x^{ee}_t)$，用变点检测（ruptures/PELT）或简单阈值状态机分段：
`approach → grasp → transport → place → release`。

**目标标签**：释放时刻的末端位姿 $g$；若夹爪在释放前有微调，取最后 3 帧稳定位姿的中位数。

**相对标签**：$T_{obj}^{-1}g$；物体位姿由 SAM/分割 + 立体点云拟合；失败时用末端相对目标。

**硬负例**：$\tilde g=g\exp(\xi^\wedge)$，$\xi\sim\mathcal N(0,\Sigma)$，平移 1–5 cm、旋转 5–15°；标签为失败/不稳定。

**增强**：颜色抖动、随机裁剪、背景混合；几何分支保持度量一致；不对图像做会破坏几何的强透视变换。

### 3.8 HAL / POV / GAA（可选）

**HAL 人干扰安全层**：头部 RGB 检测人手/手臂（YOLO/RT-DETR 或 SAM），立体三角化得 3D；若进入末端/工作区安全距离，输出暂停/后退 chunk；置信度 + 迟滞，避免误停。

**POV 放置结果验证器**：轻量分类器 $p(\text{success}\mid o,g)$，输入距离图/点云 + 候选目标；训练正例为演示目标，负例为硬负例；只做候选重排，不做 1kHz 世界模型。

**GAA 几何可供性头**：在点云上预测抓取/放置可供性点与接近方向，语言条件化；用于未见物体。

## 4. 训练伪代码

```python
# 0. 读取 32 个 LeRobot v3 数据集
tasks = load_tasks("unitreerobotics/G1_Dex1_*")          # 32 repos, 33,276 episodes
# 1. 标定监督（特权）
for ep in tasks:
    kappa_gt = make_calib_label(ep["state_d435"], ep["state_torso"], ep["camera_info"])
    # T_base_cam, f, c, B, delay (delay from timestamps/commands)
# 2. 立体自监督 + 伪深度
stereo = StereoProxy(backbone="sgbm_or_lite_raft", use_confidence=True)
for frame in unlabeled_frames:
    d, c = stereo.disparity(left, right)
    loss_stereo = photometric(left, warp(right, d)) + smooth(d) + lr_consistency(d, c)
# 3. 放置段挖掘
for ep in tasks:
    phases = segment_phases(ep["ee_vel"], ep["gripper"], ep["ee_pose"])
    g = median_pose(ep["ee_pose"][release_window])
    T_obj = estimate_object_pose(ep["images"], ep["depth_proxy"], ep["language"])
    delta_g = inverse(T_obj) @ g
    negatives = perturb_se3(g, n=8, trans=0.01..0.05, rot=5..15deg)
# 4. 构建训练样本
sample = {
  "obs": obs_window(ep, keys=["cam_left_high","cam_right_high",
                              "cam_left_wrist","cam_right_wrist",
                              "left_arm","right_arm","left_ee_pose_gripper_base",
                              "right_ee_pose_gripper_base","left_gripper",
                              "right_gripper","lower_body","language"]),
  "action_chunk": ep["action"][t:t+H],       # ee space preferred
  "g": g, "delta_g": delta_g, "settle": 1.0,
  "negatives": negatives, "kappa_gt": kappa_gt,
}
# 5. 模型
vla = load_pretrained("UnifoLM-VLA-0" or "pi0.5" or "GR00T-N1.5")
vla = add_lora(vla, rank=16)
spl = StereoEncoder(range_channels=4, point_dim=3)
pch = PlacementHead(K=5, out_dim=6+1+3+1)
lcr = LastCentimeterHead()
oct_head = CalibrationHead()
# 6. 损失
loss = (
    action_imitation(vla(sample), sample["action_chunk"])
  + lambda1 * placement_nll(pch, sample)
  + lambda2 * orientation_geodesic(pch, sample)
  + lambda3 * settle_bce(pch, sample)
  + lambda4 * ranking_loss(pch, sample["negatives"])
  + lambda5 * stereo_self_supervised(stereo, sample)
  + lambda6 * calibration_regression(oct_head, sample["kappa_gt"])
)
# 7. 训练策略
freeze(vla.backbone)
train([spl, pch, lcr, oct_head, vla.lora], loss, epochs=3, batch=64, gpus=8)
unfreeze(vla.lora + vla.action_head)
train(..., epochs=2, lr=1e-4)
# 8. 离线评估
eval_placement_error(pch, heldout_tasks)
eval_calibration_error(oct_head, heldout_tasks)
eval_stereo_confidence(stereo, transparent_objects)
# 9. 导出
export_tensorrt(vla, spl, pch, lcr, oct_head, fp16=True)
benchmark_latency(batch=1..6, ports=1..3)
```

## 5. 推理服务伪代码

```python
class CALIPERPolicy:
    def __init__(self, model_dir, token, control_space="ee"):
        self.token = token
        self.control_space = control_space
        self.vla = load_trt(model_dir["vla"])
        self.spl = load_trt(model_dir["spl"])
        self.pch = load_trt(model_dir["pch"])
        self.lcr = load_trt(model_dir["lcr"])
        self.oct = load_trt(model_dir["oct"])
        self.state = {}

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [-1, 0],
                "observation.images.cam_right_high": [-1, 0],
                "observation.images.cam_left_wrist": [-1, 0],
                "observation.images.cam_right_wrist": [-1, 0],
                "observation.state.left_arm": [-4, -2, 0],
                "observation.state.right_arm": [-4, -2, 0],
                "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.left_gripper": [-4, -2, 0],
                "observation.state.right_gripper": [-4, -2, 0],
                "observation.state.lower_body": [-4, -2, 0],
            },
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [240, 320],
                "observation.images.cam_right_wrist": [240, 320],
            },
            "action_chunk_size": 8,
            "token": self.token,
        }

    def reset(self):
        self.state = {"hist": [], "calib": None, "target": None, "phase": "approach"}

    def get_action(self, obs):
        t0 = now()
        # 1. 标定令牌（安全模式：纯前向）
        kappa, conf = self.oct(obs)
        zk = encode_calib_token(kappa, conf)
        # 2. 伪 LiDAR
        depth, conf_d, points, range_img = self.spl(obs, kappa)
        # 3. VLA + 几何融合
        z = self.vla.encode(obs, range_img, points, zk, conf_d)
        # 4. 动作 chunk
        a = self.vla.action_head(z)
        # 5. 放置目标（在放置阶段或接近阶段）
        if self.state["phase"] in ("transport", "place"):
            g, unc, settle = self.pch(z, obs["language"])
            self.state["target"] = g
        # 6. 最后一厘米
        if self.state["target"] is not None and near(a[0], self.state["target"], 0.05):
            a = self.lcr(obs, self.state["target"], a)
        # 7. 人干扰安全层
        if human_in_workspace(obs, self.spl):
            a = pause_or_retreat(obs)
        # 8. 规整与 token
        a = clamp_and_smooth(a)
        assert a.shape == (8, ...) and np.isfinite(a).all()
        self.state["last_latency"] = now() - t0
        return format_action(a, self.token)
```

多端口服务：

```python
# N ports, one shared model
async def serve_port(port, policy_factory):
    state = policy_factory()          # per-port policy/state
    async for msg in websocket(port):
        obs = decode(msg)
        if msg.reset: state.reset()
        action = await shared_batcher.submit(state, obs)   # dynamic batch <= 6
        await send(action)

# shared_batcher: 5ms window, max batch 6, per-request timeout
# monitor p50/p99; if p99 > 100ms: skip SPL / reduce chunk / fallback RGB-only
```

## 6. 数据挖掘伪代码

```python
def segment_phases(ee_vel, gripper, ee_pose, fps=30):
    # 1. 夹爪开合变点
    grip_events = detect_change_points(gripper, min_size=5)
    # 2. 末端速度变点
    vel_events = detect_change_points(norm(ee_vel), min_size=5)
    # 3. 规则状态机
    phase = "approach"
    for t in range(T):
        if phase == "approach" and gripper[t] > open_th and ee_vel[t] < slow_th:
            phase = "grasp"
        elif phase == "grasp" and gripper[t] < close_th:
            phase = "transport"
        elif phase == "transport" and ee_vel[t] < slow_th and near_target(ee_pose[t]):
            phase = "place"
        elif phase == "place" and gripper[t] > open_th:
            phase = "release"
    return phases

def make_target(ep):
    rel = [t for t, p in enumerate(ep.phases) if p == "release"]
    t = rel[0]
    g = median_pose(ep.ee_pose[max(0, t-3):t+1])
    T_obj = estimate_object_pose(ep, t)
    delta_g = inverse(T_obj) @ g
    return g, delta_g, T_obj

def perturb_se3(g, n, trans, rot):
    out = []
    for _ in range(n):
        xi = np.concatenate([np.random.uniform(-trans, trans, 3),
                             np.random.uniform(-rot, rot, 3)])
        out.append(g @ exp_se3(xi))
    return out
```

## 7. 标定与几何推导

### 7.1 立体深度精度（为什么需要 LCR）

设 $f_x\approx600$ px、$B\approx0.05$ m（D435 类头部双目；数据中含 `state_d435`，但具体内参以标定为准）。深度对 1 px 视差误差的敏感度：
$$
\frac{\partial Z}{\partial d}=-\frac{Z^2}{f_xB}.
$$
代入：
- $Z=0.3$ m：$0.09/30=3.0$ mm/px；
- $Z=0.5$ m：$0.25/30=8.3$ mm/px；
- $Z=0.8$ m：$0.64/30=21.3$ mm/px。

结论：头部双目在 0.5–0.8 m 工作距离下，单像素视差误差就是 0.8–2.1 cm；仅靠头部立体无法稳定做到毫米级放置。因此必须用腕部近距 LCR 做最后 1–5 cm 的闭环，这与 CALIPER 的分工一致。

### 7.2 夹爪关键点自标定

正运动学给出夹爪关键点在 base 系的位置 $p_i^B$；头部图像检测对应像素 $u_i$。求解：
$$
T^*=\arg\min_T\sum_i\rho\left(\pi\left(K,T^{-1}p_i^B\right)-u_i\right)+\lambda\|T-T_0\|^2.
$$
若夹爪不在视野：用桌面平面法向/高度约束 pitch/roll/z，用腕部手眼约束剩余自由度；仍不足则使用标定头先验。

### 7.3 时延估计

指令关节速度 $\dot q^{cmd}_t$ 与观测 $\dot q_t$ 的互相关：
$$
\delta^*=\arg\max_\delta\sum_t\left\langle\dot q_{t+\delta},\dot q^{cmd}_t\right\rangle.
$$
用滑动窗口 100–200 步、抛物线插值到亚帧；$\delta^*$ 用于 chunk 执行偏移。若 $\delta^*$ 接近 chunk 时长，缩短 chunk 或预测超前。

### 7.4 相对目标与标定误差的耦合

绝对目标 $g^B$ 的误差近似为
$$
\delta g^B\approx \delta T_{B\leftarrow C}\,g^C+T_{B\leftarrow C}\,\delta g^C.
$$
头部外参 1 cm/1° 的误差会直接变成 1 cm 级放置误差；而相对目标 $g=T_{obj}\Delta g$ 中，$T_{obj}$ 与 $g$ 共享同一相机系误差，部分抵消。**相对参数化 + 腕部 LCR 是抗标定误差的双保险。**

## 8. 实验设计（E1–E12）

| 编号 | 实验 | 设置 | 指标 | 判定门 |
|---|---|---|---|---|
| E1 | 标定头离线误差 | 留出任务/机器人；合成扰动 | 平移/旋转/基线/焦距误差 | 平移 <1 cm、旋转 <1°、基线 <5% |
| E2 | 立体伪 LiDAR 质量 | 本地 G1 + D435 深度或合成真值；透明物体单列 | AbsRel、δ<1.25、置信度校准 | AbsRel <0.1；透明物体置信度可门控 |
| E3 | 放置目标误差 | 留出演示；相对/绝对目标对比 | 平移/旋转误差；硬负例 AUC | 平移 <1 cm、旋转 <5°、AUC >0.8 |
| E4 | LCR 最后一厘米 | 真机单任务 debug：Arrange Test Tubes、Plug Charger | 成功率、放置误差、释放失败率 | 放置误差 <5 mm；成功率 +5 pp |
| E5 | 标定条件化 | 注入相机外参/焦距扰动 | 成功率下降幅度 | 有 OCT 下降 <5 pp；无 OCT 下降 >15 pp |
| E6 | 时延标定 | 注入 0–100 ms 延迟 | 时延估计误差；成功率 | 误差 <10 ms；成功率下降 <3 pp |
| E7 | 多端口并发 | N=3 同时请求；压测 | p50/p99、状态泄漏、动作规整 | p99 <100 ms；无泄漏；无 NaN |
| E8 | 消融 | baseline VLA / +SPL / +PCH / +LCR / +OCT / full | 单任务成功率、步骤分 | 每个组件单独为正；full 最佳 |
| E9 | 五轴泛化 | 位置/背景/干扰物/未见物体/人干扰的本地扰动 | 各轴成功率 | 每轴下降 <5 pp |
| E10 | 非放置任务回归 | FoldTowel、ZipUp、Unlock | 成功率 | 下降 ≤1 pp |
| E11 | 全 32 任务计分跑 | 官方 scored multi-task | 平均成功率、步骤分 | 相对 baseline +5 pp；无安全事故 |
| E12 | 失败分类 | 录视频/日志 | 感知/放置/标定/时延/人干扰占比 | 标定+时延失败 <10% |

**执行顺序**：E1–E3 离线（1–2 周）→ E4–E8 单任务真机 debug（2 周）→ E9–E10 扰动/回归（1 周）→ E11 全任务（1 周）。真机时段有限，E4/E8 优先放在 Arrange Test Tubes（细长放置）、Plug Charger（插入）、Stack Bowls（堆叠）、Hang Cup（悬挂）、Place Photo Frame（放置）。

## 9. 复杂度与延迟预算

| 模块 | 延迟（单请求，A100/L40S 级） | 显存 | 备注 |
|---|---|---|---|
| 图像 resize/解码 | 3–8 ms | <1 GB | 4 路 480×640 → 240×320 |
| SPL SGBM | 5–10 ms | <1 GB | 置信度 + 左右一致性 |
| SPL 轻量立体网络（可选） | 15–25 ms | 2–4 GB | 透明物体更好，但更贵 |
| 距离图/点云编码 | 5 ms | 1–2 GB | Range CNN + PointNet-lite |
| VLA 7B FP16 + LoRA | 50–80 ms | 14–20 GB | TensorRT；chunk 8 |
| PCH + LCR + OCT | 3–5 ms | <1 GB | 小头 |
| 总 p50 | 70–110 ms | 20–24 GB | chunk 8 在 30 Hz 下覆盖 266 ms，可重叠 |
| 多端口 batch=3 | p99 目标 <100 ms | 24–48 GB | 动态批处理；超时降级 |

**降级链**：p99 超预算 → 关闭 SPL（RGB-only）→ 减小图像分辨率 → 减小 chunk → 3B 模型/蒸馏。任何降级都不改变接口与动作格式。

## 10. 创新点清单（按优先级，含动机/差异/可行性/资源/步骤/风险）

### I1. OCT：在线标定令牌 + 夹爪关键点自标定（主押注）
- **动机**：N 台测试机器人，头部外参/双目基线/腕部手眼/时延都会漂移；1 cm 外参误差 ≈ 1 cm 放置误差。
- **与现有方案差异**：不是“离线标定一次”，而是把标定作为策略条件；安全模式纯前向，激进模式只做几何优化，不更新模型权重。
- **技术可行性**：高。数据含 `state_d435`/`state_torso` 可做特权监督；官方 UNICALIB 可做离线真值；夹爪关键点 + PnP 是成熟方法。
- **所需资源**：1 GPU；2 周；无需新数据；需确认规则是否允许测试时几何优化。
- **落地步骤**：构造标定标签 → 合成扰动训练标定头 → 夹爪关键点检测/PnP → calibration token 注入 → 置信度门控与回退。
- **风险**：夹爪被遮挡、关键点检测失败、规则不允许在线优化。回退：只用标定头前向 + 腕部 LCR。

### I2. SPL：立体伪 LiDAR 几何侧枝（主押注）
- **动机**：接口无深度/LiDAR；背景、干扰物、位置变化本质是几何问题；单目 RGB 易过拟合纹理。
- **与现有方案差异**：不外加传感器；用已有校正双目构造距离图/点云；置信度门控，透明物体自动回退。
- **技术可行性**：高。SGBM 实时；数据已校正；StereoPolicy 等外部证据支持立体增益。
- **所需资源**：1–2 GPU；2 周；811 GB 数据；SGBM 无需训练，轻量立体网络需 1–2 天。
- **落地步骤**：视差/置信度 → 距离图/点云 → 尺度锚定 → 编码器 → 与 VLA 交叉注意力 → 透明物体回退。
- **风险**：透明/反光、弱纹理、标定误差。回退：RGB-only 或单目深度先验。

### I3. PCH：放置中心头 + 相对目标参数化（主押注）
- **动机**：放置/插入是绝大多数任务的终态；端到端动作回归对最后一厘米不敏感。
- **与现有方案差异**：显式预测 6DoF 目标、间隙、插入轴、稳定分数；相对物体/容器参数化；硬负例排序。
- **技术可行性**：高。目标可从演示自动挖掘；相对参数化降低位置变化难度。
- **所需资源**：1 GPU；2 周；无新标注；需分割/物体位姿（可用 SAM + 点云，失败时退化）。
- **落地步骤**：放置段挖掘 → 目标/相对标签 → 混合密度头 → 硬负例 → 候选选择 → 与 VLA 动作融合。
- **风险**：目标标签噪声、分割失败、非放置任务回退。回退：只用 VLA 动作 + LCR。

### I4. LCR：最后一厘米残差 + 释放验证（主押注）
- **动机**：头部双目在 0.5–0.8 m 下单像素视差就是 0.8–2.1 cm；最后一厘米必须腕部闭环；释放时机决定成败。
- **与现有方案差异**：腕部图像 2D/深度残差 + 关节跟踪误差接触代理 + 稳定分数门控；不是端到端黑箱。
- **技术可行性**：中高。腕部图像已有；无 force 但跟踪误差可做接触代理；释放验证可用光流/位移。
- **所需资源**：1 GPU；2 周；真机 debug 时段。
- **落地步骤**：腕部裁剪 → 目标投影 → 残差头 → 小步执行 → 接触代理 → 释放门控 → 失败重试。
- **风险**：腕部遮挡、透明物体、接触代理误判。回退：只用 PCH 目标 + VLA 动作。

### I5. TCE：时延标定 + 自适应 chunk + 多端口批服务（工程必做）
- **动机**：远程评测记录每步延迟与稳定性；N 端口并发；chunk 过期会直接毁掉策略。
- **与现有方案差异**：互相关估时延；按 p99 自适应 chunk；共享模型动态批处理 + 每端口状态隔离。
- **技术可行性**：高。纯工程；可先于模型落地。
- **所需资源**：CPU/GPU；1 周；压测脚本。
- **落地步骤**：延迟探针 → 时延估计 → chunk 调度 → 动态批处理 → 压测/降级。
- **风险**：并发状态泄漏、尾延迟、Python GIL。回退：每端口独立进程。

### I6. PDA：放置数据放大器（高性价比）
- **动机**：数据只有 32 任务；放置段/目标/硬负例无标签；位置变化需要相对目标。
- **与现有方案差异**：自动变点挖掘 + 相对目标重标定 + SE(3) 硬负例；不新增人工标注。
- **技术可行性**：高。信号简单；可解释；可与 PCH/POV 共享。
- **所需资源**：CPU；1 周；无需新数据。
- **落地步骤**：分段 → 目标提取 → 物体位姿 → 相对标签 → 硬负例 → 数据平衡。
- **风险**：分段错误、物体位姿失败。回退：只用释放时刻绝对目标。

### I7. HAL：人干扰视觉安全层（场景必做）
- **动机**：五类泛化中的人为干扰；接口无动态障碍物状态。
- **与现有方案差异**：RGB 检测 + 立体 3D + 安全距离；策略级暂停/后退，不做 1kHz 预测控制。
- **技术可行性**：中高。检测器成熟；立体 3D 可用 SPL；误检需迟滞。
- **所需资源**：1 GPU；1 周；可选人手数据。
- **落地步骤**：检测 → 3D → 安全距离 → 暂停/后退 chunk → 恢复。
- **风险**：误检导致步骤分变差。回退：关闭 HAL。

### I8. POV：放置结果验证器（可选世界模型）
- **动机**：K 个候选目标需要选一个；世界模型在榜单上已出现（DreamZero），但全尺寸视频世界模型太贵。
- **与现有方案差异**：轻量结果分类器/ latent verifier，只做候选重排；不做 1kHz 预测。
- **技术可行性**：中。需要失败样本；硬负例可补；真实失败数据有限。
- **所需资源**：1 GPU；2 周；失败样本。
- **落地步骤**：收集正/负样本 → 训练验证器 → 候选重排 → 置信度门控。
- **风险**：分布外失效、计算开销。回退：PCH 不确定度 + 启发式。

### I9. GAA：几何可供性头（未见物体）
- **动机**：未见物品是五轴之一；语义模型对新型物体弱，几何可供性更稳。
- **与现有方案差异**：点云上预测抓取/放置点与接近方向，语言条件；不依赖物体类别。
- **技术可行性**：中。演示末端轨迹可做正样本；负采样；跨任务共享。
- **所需资源**：1–2 GPU；2 周。
- **落地步骤**：可供性标签 → 点云编码 → 语言条件 → 与 PCH 融合。
- **风险**：标签稀疏、sim-to-real。回退：只用 VLA 语义。

### I10. R2S：3D-aware real-to-sim 增强（观察项）
- **动机**：背景/干扰物/未见物体需要更多覆盖；真实数据固定。
- **与现有方案差异**：Gaussian Splatting/数字孪生渲染新视角/新背景；不是简单图像增强。
- **技术可行性**：中低。重建/渲染管线重；视觉 gap；算力大。
- **所需资源**：4+ GPU；3–4 周；场景重建。
- **落地步骤**：场景重建 → 物体/背景编辑 → 渲染 → 与真实数据混合训练。
- **风险**：视觉 gap、成本高、收益不确定。**本轮不主推**，等 SPL/PCH 验证后再决定。

## 11. 上一轮组件的修剪清单

| 组件 | 处理 | 原因 | 替代 |
|---|---|---|---|
| HTD 分层任务分解（官方阶段标签） | 降级 | 无官方阶段标签 | PDA 自动挖掘阶段 |
| SPAC 1kHz 仿真预测避障 | 删除 | 无底层扭矩/障碍物状态/物理引擎接口 | HAL 视觉人干扰安全层 |
| VSEC 在线系统辨识/反事实 | 删除 | 无仿真接口/扭矩；在线反事实易污染 | 离线数据增强 + 标定头 |
| JIC/CBF/JOE 关节环 | 删除 | 选手不接触 1kHz 环 | action chunk + LCR |
| E-Front 8 组合在线锦标赛 | 删除 | 单模型赛道；在线多模型选择不合规 | 单 checkpoint + 任务条件 + 离线验证 |
| SCB-Sparse-Material 材料板 | 修剪 | 多专家组合有“多模型”嫌疑 | 单 VLA + LoRA/适配器 + 几何侧枝 |
| AFW/SRA 飞轮 | 简化 | 上一轮实现过重、在线伪标签风险 | 离线硬负例 + 成功率一致性加权 |
| 版本化单模型交付 | 保留 | 合法性与可复现 | CALIPER v1 |
| 语言条件 | 保留 | 32 任务共享 + 未见任务语义 | 注入 VLA/PCH/GAA |
| 场景/任务条件先验 | 保留 | 五轴泛化 | calibration token + task embedding |

## 12. 风险与回退（汇总）

| 风险 | 触发信号 | 缓解 | 回退 |
|---|---|---|---|
| 立体失效 | 置信度低、左右不一致、透明物体 | 置信度门控；腕部近距；单目先验 | RGB-only |
| 标定失败 | 重投影误差大、置信度低 | 合成扰动训练；PnP 校验；桌面平面 | 数据先验 + 腕部 LCR |
| 时延超预算 | p99 >100 ms | 关 SPL、降分辨率、减 chunk、TensorRT | 3B 模型/独立端口 |
| 放置头过拟合 | 离线好、真机差 | 相对目标、硬负例、跨任务共享 | 只用 VLA + LCR |
| 非放置回退 | 全任务验证下降 | 损失平衡、任务门控 | 关闭 PCH |
| 规则不允许在线优化 | 主办方确认 | 默认安全模式 | 纯前向标定头 |
| 人干扰误检 | 频繁暂停 | 置信度 + 迟滞 + 短暂停 | 关闭 HAL |
| 多端口状态泄漏 | 动作异常/串扰 | 每端口状态、压测、隔离 | 独立进程 |

## 13. 本轮实测/审计结果（非真机）

1. **数据规模实测**：解析 HF 合集 32 个 repo，合计 **33,276 episodes**，单任务 969–1,533，30 fps，4 路相机；不是早期网传的“几十条/任务” [S6][S10]。
2. **接口审计**：观测/动作目录中**无 depth、无 LiDAR、无 torque、无 tactile、无 object pose、无 obstacle state**；`state_d435`/`state_torso` 只存在于训练数据，不在提交观测中 [S5][S7]。因此“伪 LiDAR + 特权标定蒸馏”是符合接口的路线；“加装 LiDAR/力传感器”不可行。
3. **标定可行性**：HangCup 的 `state_d435` 统计显示头部相机相对 base 的平移标准差约 7.4/3.5/2.3 mm、旋转标准差约 0.8–1.1°（任务内）；跨任务/跨机器人会更大，说明标定头有可学习的信号，也说明固定标定不够 [S7]。
4. **榜单现状**：总榜仍为 Coming Soon；公开 Runs 最高单任务 30.6%，多数 18–28% [S3][S4]。本轮不把单任务最高值误写成总榜平均。
5. **几何精度推算**：按 $f_x\approx600$、$B\approx0.05$ m，头部双目 1 px 视差误差在 0.5 m 处约 8.3 mm、0.8 m 处约 21.3 mm；这从数量级上证明“最后一厘米必须靠腕部 LCR”，而不是只靠头部点云。

## 14. 本轮结论

**最值得押注：OCT + SPL + PCH 的“可标定伪 LiDAR 放置”组合**——它不依赖接口没有的深度/力传感器，直接把“最后一厘米”和“跨机器人几何漂移”这两个最确定的失分点变成可测量、可闭环、可回退的工程问题；LCR/TCE 作为保底与放大器，POV/GAA/R2S 暂列观察项。
<!-- ARTIFACT:END -->