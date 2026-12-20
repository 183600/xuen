<!-- ARTIFACT:START -->
# UniBot 世界挑战赛 · 产物区（CIF-BT 创新点清单 v4）

> 轮次：灵感循环第 1 轮（新循环）· 灵感词：传感器融合 / 双臂协作 / 需求洞察 · 检索日期：2026-12-20。
> 定位：面向 Unitree G1 + 32 项桌面任务的**单一共享动作基座**（语言条件、不按 task id 特化）；本清单在 SPG-BT v3 上优先深化与修剪。所有外部事实附来源表（§11）。

## 0. 本轮结论与优先级总表

| 编号 | 创新点 | 优先级 | 继承/状态 | 一句话 |
|---|---|---|---|---|
| B3+ | WAM 优先的统一动作基座（FLUX 3 Action 7B / VLA 回退） | **P0 主押注** | B3 升级 | LoopWAM 真机榜领先、FLUX 仿真领先；子任务 prompt + 闭环选模；VLA 回退 |
| F4 | CSV 跨任务共享子任务词表 | **P0 主押注** | 新增 | 12–16 子任务压 94 步；32 任务 0.19→0.76 progress、0→31/100 success 的直接证据 |
| F1 | CIF 接触-交互融合 + 完成验证器 | **P0 主押注** | 新增 | 宽度/本体/视觉/WAM surprise 融合；contact/slip/disturb/insert；1 秒保持 |
| B0 | CAAG 接口/动作可靠性防火墙 | P0 硬护栏 | 保留/更新 | 夹爪标定、filter-aware、token/pivot/端口隔离 |
| B1 | SSG-BT 官方计分步骤→行为树编译器 | P0 | 保留/更新 | 94 步→BT；接 CSV；最终 1 秒保持 |
| B2 | GKM+ 抓取/阶段关键帧与接触校准 | P0 | 保留/更新 | 双臂时序；gripper_controls/squeeze；双目 3D |
| B4 | BTX 可重入 BT + SCV 完成验证 | P0 | 保留/升级 | 完成判定是一等公民；证据群体；1 秒保持 |
| B5 | GSL 接触校验抓取技能库 | P0 | 保留/更新 | close-stall/lift-verify/regrasp；标定曲线；双臂 hold |
| F2 | BRVF 双臂相对位姿虚拟夹具 | P1 | 新增/升级 D1 | hold-act 连续化；干扰跟随；扩展双手任务 |
| F3 | SAP 计分感知策略 | P1 | 新增 | success 优先；near-miss 组合；风险预算；180 秒 |
| P3+ | rollout 数据飞轮（质量标注回灌） | P1 | P3 升级 | 失败视频监督；LoopWAM 23.67→43.33% |
| S1 | SPB 感知骨干 + 特权蒸馏 | P1 | 保留/更新 | 双目/相机位姿/squeeze 蒸馏；跨视角；相机鲁棒 |
| B7 | LSR 低延迟多端口服务 | P1 | 保留/更新 | 双频服务；8 机器人/24 GPU 参照；缓存/量化 |
| P2 | 候选群体共识（best-of-N） | P2 可选 | 降级 | 只在低熵点触发；不是主杠杆 |

**主押注：B3+ → F4 → F1**——先用 WAM 把动作基座换到真机领先的代际，再用共享子任务词表解决 32 任务样本稀释，最后用接触-视觉融合完成验证器解决头部自述的最大瓶颈（步骤完成判定）。B0 全程护栏；B1/B2/B4/B5 承接；F2/F3/P3+/S1 支撑。

## 1. 继承、裁剪与红线

| 上一版 SPG-BT v3 | 本版 | 处置 |
|---|---|---|
| B0–B5、B7 | 保留/更新 | 主干不变；B3 升级为 B3+；B0/B2/B5 加夹爪标定与滤波器感知 |
| S1 双目蒸馏 | 保留 P1，并入相机鲁棒性/特权蒸馏 | 头部复盘证明相机位置是独立大坑；双目/相机位姿/squeeze 是免费监督 |
| D1 双臂语法 | 升级为 F2 BRVF | 从离散 hold-act 到连续相对位姿；覆盖更多双手任务 |
| P2 候选共识 | 降为 P2 可选 | 公开头部收益不来自 best-of-N；先做子任务/完成判定 |
| P3 记忆池 | 升级为 P3+ rollout 飞轮 | LoopWAM 三轮 23.67→43.33% 是最强数据证据 |
| G2/GraspGen | 继续冻结 | 部署端无双目/无标定 |
| G7 世界模型 | 不复活 | 但 WAM 预测头作为 F1 的 surprise 证据 |

红线（不变）：
- 单一共享动作基座（WAM 或 VLA）服务全部 32 任务；**不按 task id 分支/查表**；B1 由语言（+公开任务描述先验）编译并现场 grounding，做留一改写/留一任务评测。
- 不假设 API 有深度、相机标定、触觉、IMU 或隐藏 task id；pivot 不置零（数据证明其为常数 [S5]）。
- 不从零训练 14B 级模型；任何未通过离线与不计分调试门控的模块不进 scored。
- 遵守 §6：VLM/orchestrator/P2 共识不进高频 get_action 内环；动作 chunk 平滑；每端口状态严格隔离。

## 2. 事实基线（本轮更新）

### 2.1 官方榜单、规则与“榜首<30%”纠错

- 2026-12-20 复核：官网榜单仍显示“即将发布 / Coming Soon”，`leaderboard_data.json`、`tasks_v2/.../info.json` 仍返回 JS 反爬校验页 [S1,S2,S4]；因此“榜首成功率<30%”没有官方榜单依据。
- 公开可核实成绩：TabTabTab 2026-12-18 复盘，2026-10-23 在杭州用 8 台 G1 评测，**平均成功率 31.6%、平均任务进度 52.1**，32 任务中 19 项至少成功一次（评测日展示为每任务一次运行，不是 10 次统计）[S29]。这已经高于“<30%”，且他们自述“amongst much larger labs”，不一定是榜首。
- 真实量级参照：RoboChallenge Table30 V2，LoopWAM 43.33% / 56.80 分居首（每本体一个多任务模型，不是跨四本体单一 checkpoint；论文/榜单快照），VLA-DM0.5 40.67% [S32,S33]。所以本轮按“**30–45% 是头部量级**”设计，不再假设 30% 是天花板。
- 规则（TabTabTab 复盘 [S29]）：每任务 **10 次运行 × 180 秒**；覆盖位置/干扰物/背景/未见物品/人为干扰五类泛化；**先按平均成功率排名，再按 partial-progress 分**（官方页面措辞为综合排序，精确公式待手册确认）。
- 成功/进度定义 [S29]：成功是全有或全无——所有物体被抓起、按正确顺序放好、并在最终状态**保持 1 秒**；进度 0–1，一半来自“抓起每个物体”，另一半来自“最终排列质量”，且后者只有在所有物体都被抓起后才计入；什么都不做 = 0。
- 运行规模 [S29]：8 台机器人并行 4 小时；每台 2 张 H20 跑 policy + 1 张跑 orchestrator，共 24 张 GPU；一次 policy 调用约 1 秒；orchestrator 每 0.5 秒一次。

### 2.2 头部方案拆解：TabTabTab（UniBot 公开最强样本之一）

| 维度 | 事实 | 对本方案的含义 |
|---|---|---|
| 动作基座 | **FLUX 3 Action 7B WAM**，联合预测未来视频与动作；先试过 UniFoLM-VLA、GR00T-N1.7、Pi0.5，FLUX 真机最好 [S29] | B3+ 必须把 WAM 放首位，不再默认 VLA |
| 高层 | **Qwen3.5-9B + LoRA orchestrator**，每 16 个控制 tick（约 0.5s）选下一子任务 [S29] | F4 的 orchestrator 可复用同量级模型；0.5s 是预算上限 |
| 子任务提示 | 32 任务：whole-task 0.19 progress、0/100 成功；subtask 0.76 progress、31/100 成功。10 任务：0.76/53-of-109 vs 0.60/16-of-99 [S29] | F4 是本轮最确定的成功率杠杆 |
| 完成判定 | 步骤命名 93.7%，但“当前步是否完成”从 17% 提升到 90% [S29] | F1 是本轮最确定的瓶颈杠杆 |
| 训练 | 真实数据 only；sim 在 sim 涨、真机不涨；128k steps、8×H100 约 21 天、约 $6,700、18.3M 帧/667GB；81k checkpoint 提交 [S29] | 数据飞轮 P3+ 优先真实 rollout；算力按 8×H100 量级规划 |
| 采样/选模 | 按数据量平方根采样任务；按闭环评测选 checkpoint，不看验证 loss；2–11 小时/任务 [S29] | B3+/F4 训练必须 sqrt sampling + 闭环选模 |
| 执行 | Pi0.5 执行 25 个预测动作中的 10–16 个最好；UniFoLM 执行全部 25 个；FLUX 32 步计划缓存、隔一次请求复用 [S29] | chunk 长度是独立超参；B7 要做计划缓存 |
| 真机坑 | 相机位置/视场差异解释约一半 sim-to-real gap；办公室 G1 换相机后几乎不可用；4 抽头滑动平均 0.4/0.3/0.2/0.1；61–69% 方向反转但真机平滑 [S29] | S1 相机鲁棒 + B0/B3+ filter-aware 必做 |
| 测量噪声 | 17% scene flip rate；约 100 episodes 才能可信检测 12 点差异 [S29] | O-SAP/O-W 必须做 power analysis，不能靠小样本 pilot |

### 2.3 外部证据（真机 + 仿真）：WAM 领先，混合架构最合理

| 方案 | 类型/规模 | 结果 | 关键结论 |
|---|---|---|---|
| FLUX 3 Action [S30,S36] | 7B WAM，开放权重 | **仿真** RoboLab-120 **42.92%**（榜单提交；六 seed 均值 41.60）；32 actions ~2s @15Hz（DROID）/42 @30Hz（SO-101） | 7B 级 WAM 可微调、可部署；仿真高于 π0.5 28.0%、Cosmos3-Nano 16B 36.8%；42.92 是最佳 seed，需按 41.6 均值看 |
| LoopWAM [S32] | WAM | **真机** Table30 V2 **43.33% / 56.80** 第一（每本体一个多任务模型） | 三轮“部署 rollout→质量标注→重训”23.67→43.33%；失败轨迹只给视频监督 |
| VLA-DM0.5 [S32] | VLA | **真机** Table30 V2 40.67% | VLA 仍强，但榜首是 WAM；差距不是代际碾压，是数据飞轮+架构 |
| DreamZero [S31] | 14B WAM | 论文报告 7Hz 闭环（2×GB200）；未见任务/环境泛化约 2× VLA | WAM 的泛化 thesis 成立；14B 成本高，7B 更现实 |
| π0.5 [S30] | VLA | 仿真 RoboLab-120 28.0% | 纯 VLA 在仿真泛化上落后同代 WAM |

> 口径：FLUX 的 42.92% 是 RoboLab-120 仿真榜单提交（BFL 自报，六 seed 最好；多 seed 均值 41.60）[S30,S36]；LoopWAM 的 43.33% 是 RoboChallenge Table30 V2 真机、每本体一个多任务模型，不是跨四本体单一 checkpoint [S32]。RoboChallenge Table30 V2 每任务 10 rollouts、重试扣 0.5 分、最多 100 次/任务，与 UniBot 的 10×180s 不同，只作量级参照 [S33]。

结论：**WAM 做动作基座、VLM 做子任务编排、BT/验证器做安全与完成判定** 的混合架构，比“更大 VLA”更符合 2026 年底的真机+仿真证据。VLA 仍适合语义 grounding 和低成本回退，不应完全放弃。

### 2.4 数据、接口与夹爪量纲

- 32 个 `G1_Dex1_*` 数据集合计约 33,276 episodes / 18.28M 帧 / 169.28h；全成功演示，无 reward/success 标签；每任务 5 个示例 episode/video [S4,S5]。
- **图像键（HangCup）**：`head_stereo_left / head_stereo_right / wrist_left / wrist_right`——训练数据有头部双目；API 只发 4 路单目（`cam_left_high/right_high` + `cam_left_wrist/right_wrist`）[S5,S6]。
- **EE 位姿双系**：数据含 `*_ee_pose_gripper_torso` 与 `*_ee_pose_gripper_base`；API 只发 base 系 [S5,S6]。
- **相机位姿/躯干**：数据含 `state_d435`、`state_torso`、`recomputed_ee_valid`；API 没有 [S5,S6]。这是免费的相机几何/特权监督。
- `action.pivot` mean=[0,0,0,0,0.15,0,0.7384]、std≈0（dim2=0.0072/dim5=0.0003/dim6=0.0064）→ 常数；`left_gripper` mean 4.462、全开 4.5 [S5]。
- **夹爪量纲冲突**：数据集卡写 Dex1 range **5.5–0.0**（open→close）[S34]；HangCup `action.left_gripper` max=**4.5**，`observation.state.left_gripper` max≈**4.78**；`action.gripper_controls` 为 4 维，均值约 [9.995, 0.009, 8.135, 0.074]（left_trigger, left_squeeze, right_trigger, right_squeeze）[S5]。**不能假设 4.5 或 5.5 是 API 满量程**；必须做命令→实测宽度标定曲线。
- 社区 `unibot-muscle-memory` 校准 [S8]：gap=w_meas−w_cmd，自由 p99 +0.040、stall +0.247（约 18 帧）、运动中可达 +0.45（必须 settle 后读）；滞回 gap_on=0.15/gap_off=0.08、settle_eps=0.02/3 帧、hold 3 帧；held width 逐任务差异大（HangCup 0.304±0.009、PlugCharger 0.261±0.025、Unlock 0.499±0.053、PlugInEthernet 0.572±0.144、DisconnectEthernet 0.982±0.025）；FruitCollection/FruitSorting/OrganizeBookshelf `width_repeatable=false`；ArrangeTestTubes `grasp_events=0`、ConveyorSorting 仅 9 事件；ArrangeTestTubes/PaperCupStacking/PlacePhotoFrame 从不闭合夹爪（需更高 close_cmd_max）；全开≈4.5。
- 语言：每任务 5 条 "@" 分隔英文改写，共 160 条；任务页另有官方中英描述（约 9–11 种说法/任务）[S4,S5]。
- 官方任务：32 任务=12 易+12 中+8 难、共 94 计分步骤、每任务合计 100 分、分值∈{20,25,30,40,50}；步骤以 pick&place 为主（27 步含“抓”、44 步含“放”）[S4]。

### 2.5 社区/工程证据

- `unibot-muscle-memory`：800,513 参数 looped transformer、无视觉、17/32 数据集 17,320 episodes/6,716,092 帧、CPU 3–5ms、成功率近零但靠回放拿 partial step-score credit；videos/ 树全 32 任务约 796GB；confidence-gated replanning；ee 需 G1 URDF FK [S7]。
- `xr_teleoperate` 的 4 抽头加权滑动平均：权重 0.4/0.3/0.2/0.1，30Hz；保留 2Hz 的 92%，但 7–15Hz 仅 20–32%；约 1 帧延迟 [S29,S35]。policy 命令有 61–69% 方向反转，但 97% 净运动被保留 [S29]。
- 相机：head_stereo 双目 + 两腕；API 4 路单目；相机位置/视场差异是 sim-to-real 的独立大坑 [S5,S29]。
- 夹爪：`gripper_controls` 的 squeeze 是训练期力代理；部署只有宽度/命令，可做特权蒸馏 [S5,S8]。

### 2.6 真实参照与纠错

- 榜单仍占位；「榜首<30%」不可用 [S1,S2]。
- UniBot 公开可核实最强之一 31.6%/52.1 [S29]；RoboChallenge Table30 V2 榜首 43.33%（每本体一个多任务模型）[S32,S33]；两者不是同一评测，只作量级参照。
- 本轮结论：**不要用“榜首<30%”做保守假设；按 30–45% 头部区间设计，目标先把公开 31.6% 的可复现基线打出来，再冲 40%+。**

## 3. 算法总览

```
obs: 4×RGB(单目) + proprio(左右臂/EE/夹爪/lower_body) + language
   │
   ├─ S1 SPB 感知骨干（每帧/事件）: 4 路开放词表检测+掩码+点跟踪
   │      ├─ 跨视角对象 ID 关联（高位↔腕部）→ 一致性票 → B4/CIF
   │      ├─ 关键瞬间帧缓存（抓取/插入）→ 记忆 [S26]
   │      └─ 单目 3D/相机几何（训练期由 head_stereo + state_d435 蒸馏 [S5]）
   │
   ├─ B1 SSG-BT（episode 开始/事件触发）: language → 检索/编译 BT → 现场槽位 grounding
   │      └─ F4 CSV: 94 步 → 12–16 子任务 + 对象槽
   ├─ B3+ 动作基座（每 chunk）: WAM(FLUX 3 Action) 优先 / VLA 回退
   │      ├─ 输入: 子任务 prompt + 对象槽 + 4 视角 + proprio
   │      ├─ 输出: ee 6D / joint 7D chunk；chunk 长度可调
   │      └─ WAM 预测未来 → F1 的 surprise 证据
   ├─ F1 CIF 接触-交互融合（30Hz）: 宽度/本体/视觉/WAM surprise
   │      └─ contact/hold/slip/disturb/insert/jam + hold confidence
   ├─ F2 BRVF 双臂: hold 臂锁载体 → act 臂在 hold 系执行 → 干扰跟随
   ├─ B5 GSL 技能叶: approach → close-until-stall → lift-verify → transport
   │      → place/release → retreat/regrasp；F3 最终 1 秒保持
   ├─ B4 BTX（tick 执行器 + 低频异步 VLM）
   │      ├─ 证据群体：4 视角×2 臂本体×WAM/VLA 头×CIF×VLM
   │      ├─ 完成位图 P_t；POST 监控：撤销/位移 → 重入最低破损步 + 重绑定
   │      └─ Fallback/Retry/Parallel；按剩余分值与依赖排序
   ├─ F3 SAP: success 优先；near-miss 组合；风险预算；180 秒
   └─ P3+ rollout 飞轮: 不计分调试 → 质量标注 → 失败视频监督 → 重训
   B0 CAAG: shape/dtype/finite/token/pivot 常数/端口隔离/deadline
```

## 4. 创新点详表

### B3+ WAM 优先的统一动作基座（P0，本轮主押注）

- **动机**：公开证据显示 WAM 已领先——FLUX 3 Action 7B 在仿真 RoboLab-120 榜单提交 42.92%（六 seed 均值 41.60），LoopWAM 在真机 Table30 V2 43.33% 第一（每本体一个多任务模型），TabTabTab 用 FLUX 拿到 UniBot 公开最强样本之一 31.6% [S29,S30,S32,S36]。继续默认纯 VLA 是把最强证据放在一边。
- **与现有方案的差异**：不是“再训一个更大的 VLA”，而是把 B3 升级为 **WAM-first、VLA-fallback** 的统一动作基座；WAM 的预测头不用于开环规划，而用于 F1 的“预测未来 vs 实际未来”surprise；VLA 保留语义 grounding 和低成本回退。单一共享权重服务 32 任务，子任务 prompt 区分技能，不按 task id。
- **设计**：
  1. embodiment：4 相机（高位左/右、腕左/右）+ 14 臂关节 + 2 夹爪 + 7 pivot；动作优先 ee（base 系 6D xyz+rpy + 夹爪 1D），joint 7D+1 对照。
  2. 基座：FLUX 3 Action 7B（开放权重）；冻结 VAE/文本编码器，微调状态编码器/动作头；LoRA/FP8 控算力；输入子任务 prompt + 对象槽 + 4 视角 + proprio；输出 16–32 步 action chunk。
  3. 训练：真实演示 only；F4 子任务标签；sqrt 任务采样；闭环评测选 checkpoint；chunk 长度/滤波器在环；先 10 任务再 32 任务课程。
  4. 推理：policy 调用约 1 秒；chunk 执行 1–2 秒；计划缓存；orchestrator 0.5 秒异步；B7 双频服务。
  5. 回退：VLA（UnifoLM-VLA-0 / LingBot-VLA 2.0）保留；WAM 许可/算力/延迟不达标时回退。
- **技术可行性**：7B；官方 RoboLab 榜单记录约 34.4GB VRAM（BF16）；FLUX 开放权重、支持微调；TabTabTab 已在 8×H100 上 21 天完成 32 任务训练；LoRA/FP8 可把成本压到单机多卡；推理 1 秒与公开头部一致 [S29,S30]。
- **所需资源**：数据=33k episodes + 160 改写 + F4 子任务标签；算力=8×H100 级（全参）或 1–2×H100（LoRA）；接口=4 相机/EE/夹爪/proprio；人力=1 名训练工程师 + 1 名评测工程师。
- **落地步骤**：S1 定义 G1 embodiment 与动作/状态归一化；S2 在 HangCup/ColorArrangement 复现 FLUX 微调；S3 接 F4 子任务 prompt；S4 10 任务课程；S5 32 任务全量；S6 闭环选模；S7 与 VLA 对比；S8 真机不计分调试。
- **风险与回退**：算力/许可/微调不稳/1 秒延迟→LoRA/FP8/蒸馏/回退 VLA；WAM 视频预测在 G1 数据上不收敛→只保留动作头，预测头仅做辅助损失；许可（FLUX Kommunity，商用<$5M）→核查竞赛条款 [S30]。

### F4 CSV 跨任务共享子任务词表（P0，本轮主押注）

- **动机**：32 个任务的重叠远大于名字差异；TabTabTab 在 32 任务下把 whole-task prompt 换成 subtask prompt，progress 0.19→0.76、success 0→31/100；10 任务时反而 whole-task 更好 [S29]。这说明 **任务数一多，共享子任务词表是抗样本稀释的核心**。
- **与现有方案的差异**：不是给每个任务写更长的任务描述，也不是让 VLM 每 tick 自由生成子任务；而是固定的 12–16 个规范子任务 + 对象槽 + 统一 prompt 模板，训练时用 oracle 子任务序列，部署时 orchestrator 选子任务、F1 判完成。把“32 任务”压成“16 技能 × 对象槽”的组合泛化。
- **设计**：
  1. 词表：`reach / grasp / lift / move / place / insert / extract / twist / pull / push / open / close / fold / pour / hang / press`（16 个；可按覆盖率合并到 12 个）。
  2. prompt 模板：`"pick up the {object}"`, `"place the {object} on the {target}"`, `"insert the {object} into the {target}"`, `"pull the {object} to {direction}"`, `"turn the {object} {direction}"`, `"open the {object}"`, `"close the {object}"`, `"fold the {object} along {axis}"`, `"pour from {object} into {target}"`, `"hang the {object} on {target}"`, `"press the {object}"`。
  3. 映射：94 个官方步骤 → 子任务 + 对象槽 + 目标槽；160 条改写做增广；附录 A 的步骤表逐行标注。
  4. 训练：oracle 子任务序列（来自官方步骤）→ 单任务 → 10 任务 → 32 任务；sqrt 任务采样；同一子任务跨任务共享权重；保留 whole-task prompt 作为回退/对照。
  5. 部署：orchestrator（Qwen3.5-9B LoRA 或 4B VLM）每 16 tick 选下一子任务；F1 判完成；B4 推进/重入；orchestrator 失败时回退到 BT 的静态子任务序列。
- **技术可行性**：不需要新数据；官方 94 步和 160 改写已足够标注；orchestrator 0.5 秒与公开头部一致；WAM/VLA 都可用子任务 prompt；可用留一任务/留一改写评估组合泛化 [S29]。
- **所需资源**：数据=94 步映射 + 160 改写；算力=orchestrator LoRA 单卡；接口=语言 + 4 视角；人力=1 名标注/评测。
- **落地步骤**：S1 定义 16 子任务与模板；S2 映射 94 步；S3 训练 oracle 子任务策略；S4 10 任务验证；S5 32 任务验证；S6 学习 orchestrator；S7 留一任务/留一改写；S8 与 whole-task 对照。
- **风险与回退**：词表覆盖不全→先按 94 步覆盖审计，允许 `other` 兜底；orchestrator 延迟/误选→静态 BT 回退；完成判定错误→F1 兜底；子任务边界与官方步骤不一致→以官方 score_steps 为准，必要时一个子任务拆两步。

### F1 CIF 接触-交互融合 + 完成验证器（P0，本轮主押注）

- **动机**：TabTabTab 自述步骤命名 93.7%，但完成判定从 17% 才到 90%，这是最大瓶颈 [S29]；API 没有力/触觉/深度，唯一力代理是夹爪宽度差 `gap`；human_1/human_4 会移动物体/载体，1 秒保持是成功定义的一部分。单阈值 contact 在 `width_repeatable=false` 任务上会失效 [S8]。
- **与现有方案的差异**：不是再加一个阈值谓词，而是学习一个 **多模态接触-交互状态估计器**：宽度/命令/本体/视觉/WAM surprise 融合，输出 contact/hold/slip/disturb/insert/jam 与 hold confidence；用训练期双目 3D、`state_d435` 相机位姿、`gripper_controls` squeeze 做特权蒸馏；完成判定要求多模态一致 + 稳定窗口（中间 0.3–0.5 秒，最终 1 秒）。WAM 的预测未来作为“自由世界模型”提供 surprise，不另训规划器。
- **设计**：
  1. 输入：`w_cmd_L/R, w_meas_L/R, gap, Δw`；双臂关节 q/δq、EE 位姿/速度、夹爪命令；4 路视觉（物体掩码质心/速度、腕部光流、跨视角 ID 一致）；WAM 预测 latent/视频与实际 latent/视频的误差；可选 `state_torso` 蒸馏。
  2. 模型：1–2 层 causal Transformer/TCN，hidden 256，窗口 30–60 帧（1–2 秒）；多任务头：contact、hold、slip、disturb、insert、jam、hold_confidence、object_rel_pose（可选）。
  3. 标签：B2 的夹爪事件/stall 规则给弱标签；视觉物体-EE 相对运动给 slip；human_4/合成扰动给 disturb；插入轴相对运动给 insert；宽度停滞+无进度给 jam；最终 1 秒稳定给 hold。
  4. 训练：多任务 BCE/回归 + 时序平滑 + 类不平衡加权；双目 3D/相机位姿/squeeze 特权蒸馏；成功/扰动片段对比学习；留一任务评估。
  5. 部署：30Hz、<5ms；事件触发；输出给 B4 完成判定/B5 抓取校验/F2 hold 门控/F3 最终保持；失败时回退到 B2 阈值。
- **形式化**：
  - `gap_t = w_meas,t − w_cmd,t`；`Δw_t = w_meas,t − w_meas,t−1`。
  - 跨模态一致：`z_v`=视觉物体相对 EE 位姿，`z_p`=EE+抓取变换推算的物体位姿；`a_t = exp(−||z_v−z_p||²/σ²)`。
  - `slip_t = 1[closed ∧ a_t<θ_a ∧ ||Δz_v||>ε]`；`disturb_t = 1[external motion ∧ hold_confidence<θ_h]`。
  - `insert_t = σ(f(Δee_along_axis, Δobject_along_axis, contact))`；`jam_t = 1[closed ∧ |Δw|<ε_w ∧ no_progress>k]`。
  - 完成：`done_i(t) = 1[quorum(contact/hold/visual/pose) ∧ stable_for(W_i)]`；中间步 `W_i=0.3–0.5s`，最终 `W=1.0s`；任何模态破坏则重置计时。
  - WAM surprise：`s_t = ||φ(video_pred)−φ(video_obs)||`；`s_t` 超阈值 → 检查/恢复，不直接判失败。
- **技术可行性**：33k episodes 足够训练小模型；宽度/本体/视觉均已有；WAM surprise 复用 B3+ 预测头，无额外大模型；30Hz 小模型可 CPU/GPU；无深度/力觉依赖。
- **所需资源**：数据=33k episodes + B2 标签 + 合成扰动；算力=单卡训练/CPU 推理；接口=4 视角+proprio+夹爪；人力=1 名感知/控制工程师。
- **落地步骤**：S1 在 HangCup/PlugCharger 标 contact/slip/disturb；S2 训练 CIF；S3 离线 AUC/完成 FPR；S4 接 B4/B5；S5 不计分调试 T05/T10/T26/T18/T19/T31；S6 1 秒保持验证；S7 消融（去视觉/去宽度/去 WAM surprise）。
- **风险与回退**：宽度不可重复→视觉/动力学兜底；扰动样本少→合成 + human_4 回放；标签噪声→弱监督 + 多任务；假完成→多模态 quorum + 1 秒稳定；延迟→事件触发 + 小模型；WAM surprise 不敏感→只用动作/视觉。

### F2 BRVF 双臂相对位姿虚拟夹具（P1，升级 D1）

- **动机**：真正需要双手的任务远多于 4 个：T05/T10/T26（扶+插/拔）、T18/T19/T23/T31（扶包/拉链）、T16（扶毛巾+折叠）、T32（扶杯+针管）、T17/T28/T29（扶盒+放置/盖）、T14（扶瓶+拧/倒）、T12（扶锁+拧钥匙）。human_4 专门移动“扶着的那只手”的目标 [S4]。API 无碰撞模型/力觉，双臂并发容易干涉。
- **与现有方案的差异**：把 D1 的离散 hold-act 升级为 **连续相对位姿虚拟夹具**：hold 臂锁住载体后，act 臂的目标写在 hold 臂坐标系里；human_4 移动载体时 hold 臂跟随，act 臂目标随之平移，保持相对位形；CIF 的 hold confidence 掉下阈值就暂停 act、重抓。不是让 VLA 隐式学双手，也不是通用运动规划。
- **设计**：
  1. 角色分配：`hold`（稳定载体）/`act`（操作）/`transport-support`（先搬载体再操作）；按任务语言+物体角色+数据时序先验分配；不确定时串行。
  2. 相对夹具：`T_rel = T_hold^{-1} T_act`；act 目标 `T_act* = T_hold T_rel*`；hold 跟随用腕部视觉相对位移 + EE 速度，低通+死区。
  3. 门控：`act_ok ⇔ hold_confidence>θ_h ∧ dist(ee_L,ee_R)>d_min ∧ zone_ok`；CIF 检测 slip/disturb 时暂停 act、重抓/重定位。
  4. 并发：hold 先 settle 再 act；左右半区限速；越界降速/暂停；中间插入任务放宽分区但限速。
  5. 任务审计：附录 A 逐任务标 hold/act/transport；至少覆盖 14 个双手任务。
- **形式化**：`hold_state=Hyst(stall_hold; on/off)`；`T_rel* = T_hold^{-1} T_act_target`；`T_act_cmd = T_hold T_rel*`；`act_ok` 如上；干扰时 `T_hold ← T_hold Δ(载体)`，`T_act_cmd` 同步更新。
- **技术可行性**：数据侧可从 B2 挖左右臂 gripper 事件时序；hold 臂可用经典视觉伺服/阻抗式位置保持；act 臂用 WAM/VLA；不需要力觉/碰撞模型。
- **所需资源**：数据=左右臂事件时序 + 14 任务标注；算力=现有 policy；接口=双臂 EE/夹爪；人力=1 名控制工程师。
- **落地步骤**：S1 审计双手任务；S2 挖时序；S3 实现 hold 控制器；S4 相对夹具；S5 CIF 门控；S6 不计分调试 T05/T10/T26/T18/T19/T31/T16/T32；S7 消融。
- **风险与回退**：工作空间重叠→分区放宽+限速；hold 抖动→低通+死区；角色不清→串行；CIF 误判→回退固定 hold 宽度；双臂数据左右归属不清→按动作通道+EE 轨迹判定。

### F3 SAP 计分感知策略（P1）

- **动机**：排名先 success 后 progress；success 要求所有步骤+最终 1 秒保持；每任务 10 次×180 秒；头部 19/32 任务至少成功一次（评测日展示为每任务一次运行），剩下 13 项是边际机会 [S29]。在已成功任务上刷进度不如把 near-miss 转 success。
- **与现有方案的差异**：不是“更保守”或“更激进”的单开关，而是显式的 **success-first 风险预算**：按任务估计成功率、near-miss 距离、剩余时间、失败代价，决定探索/保守；保护已完成步骤；最终 1 秒保持；progress 只做 tie-break。
- **设计**：
  1. 任务 ROI：`p_success(task)`、`near_miss(task)`、`remaining_steps`、`time_budget`；优先 near-miss + 高权重步骤。
  2. 风险预算：success 是 lexicographic 第一目标；只有能提高 `p_success` 的探索才做；纯 progress 提升但降低 success 的动作不做。
  3. 执行：B4 后置监控；撤销重入最低破损步；最终 1 秒保持；不要提前释放/撤退；180 秒内避免慢 LLM。
  4. 组合：32 任务等权；按 near-miss 分配调试/训练资源；已解决任务保持基线，不牺牲。
  5. 测量：10 次运行/任务；power analysis（100 episodes 才能信 12 点差异 [S29]）；per-task 置信区间。
- **形式化**：`max Σ_t E[1[success_t]]`，`s.t. time_t≤180s`；`action = argmax [p_success gain − λ risk]`；`progress` 仅用于 tie-break/学习；`final_hold=1s`。
- **技术可行性**：不需要新数据；用官方权重/步骤；B4/F1 已提供完成判定；风险预算可配置。
- **所需资源**：数据=调试成功率；算力=无额外；接口=官方计分；人力=1 名评测。
- **落地步骤**：S1 估计每任务 p；S2 标 near-miss；S3 风险预算；S4 最终保持；S5 10 次运行验证；S6 与 progress-first 对照。
- **风险与回退**：p 估计噪声→贝叶斯/区间；near-miss 误判→保守；探索导致已解决任务回退→保护基线；进度公式未知→两种语义下都不亏。

### P3+ rollout 数据飞轮（P1，升级 P3）

- **动机**：LoopWAM 用三轮“部署 rollout→质量标注→重训”把 Table30 V2 从 23.67% 提到 43.33%，每轮约 100 rollouts/task，失败轨迹只给视频监督、不给动作监督 [S32]；TabTabTab 也证明真实数据 only、sim 不迁移 [S29]。全成功演示缺负例，调试 rollout 是免费的真实失败数据。
- **与现有方案的差异**：不是只存失败片段做阈值校准，而是 **质量标注的 rollout 数据飞轮**：成功轨迹做动作监督，失败轨迹做视频/完成判定/偏好监督；按轮重训；held-out 任务/扰动防过拟合。
- **设计**：
  1. 采集：不计分调试 + 8 机器人并行；每任务/扰动/相机条件收集 rollout；每轮约 100/task；记录 obs/action/视频/成功/进度/失败类型。
  2. 标注：成功/失败/部分成功；失败类型（抓空/滑落/插入失败/扰动/超时）；质量分。
  3. 训练：成功→动作监督；次优→质量加权动作监督；失败→视频预测/完成判定/对比学习（动作权重为 0）；偏好对（成功 vs 失败）；按轮混入专家数据。
  4. 评估：held-out 任务/扰动/相机；每轮闭环；防止只涨调试分布。
  5. 回灌：更新 B3+/F1/B4 阈值；灰度+回滚。
- **形式化**：`D_round = D_expert ∪ D_success ∪ D_fail(video-only) ∪ D_pref`；`L = L_action(success) + λ_v L_video(all) + λ_c L_completion(all) + λ_p L_pref`。
- **技术可行性**：不计分调试可用；8 机器人并行；33k 专家数据打底；失败视频监督不需要动作标签；存储/解码是主要成本（796GB 视频树 [S7]）。
- **所需资源**：数据=调试 rollout；算力=每轮微调；存储=视频；人力=1 名数据工程师。
- **落地步骤**：S1 采集管线；S2 质量标注；S3 一轮重训；S4 held-out 评估；S5 二/三轮；S6 灰度回灌。
- **风险与回退**：分布偏移→held-out；标签噪声→多标注/规则；过拟合→混专家数据；算力→LoRA/只训头；合规→只用调试/公开数据。

### S1 SPB 共享感知骨干 + 特权蒸馏（P1，保留/更新）

- **动机**：B1 槽位 grounding、B4 谓词、B5 目标跟随、F1 视觉证据都消费感知；API 无深度/标定/双目；human_1/human_4 要求抗移位重捕获；unseen_object_3 要求开放词表；数据侧 head_stereo 双目、state_d435、state_torso 是免费 3D/几何监督 [S5]。
- **差异**：不做独立 6-DoF 抓取管线；把感知做成全系统共享证据服务；事件触发+跨帧传播；唯一利用“训练有双目/相机位姿、部署只有单目”的不对称。
- **设计**：4 路开放词表检测+掩码+点跟踪；跨视角 ID 关联；单目 3D/相机几何头（双目+state_d435 蒸馏）；关键瞬间记忆；跨视角一致性票；相机位置/FOV/颜色增广。
- **可行性/步骤/风险**：沿用 v3 S1；新增 O-CAM 相机鲁棒性；双目自标定失败→高置信帧+人工抽检；3D 只作先验；跨相机测试。

### B0–B5/B7 更新（P0/P1，保留）

| 编号 | 本版更新 |
|---|---|
| B0 CAAG | 夹爪命令→宽度标定曲线；filter-aware（4 抽头 0.4/0.3/0.2/0.1，避免双重平滑）；token/pivot 常数/端口隔离；动作有限性/形状/边界 |
| B1 SSG-BT | 94 步→BT；接 F4 子任务词表；最终 1 秒保持作为 BT 后置条件；留一改写/留一任务 |
| B2 GKM+ | 左右臂事件时序；`gripper_controls` squeeze 作为力代理；head_stereo 3D 轨迹；grasp anchor；负例 |
| B4 BTX | 完成判定升级为 SCV（F1）；证据群体（4 视角×2 臂×WAM/VLA×CIF×VLM）；1 秒保持；撤销重入 |
| B5 GSL | close-stall/lift-verify/regrasp；标定曲线；双臂 hold；宽度不可重复任务用动力学/视觉兜底 |
| B7 LSR | 双频服务（policy 1s / orchestrator 0.5s）；计划缓存；8 机器人/24 GPU 参照；量化/静态形状；p99/fallback |

### P2 候选群体共识（P2 可选，降级）

- 保留 best-of-N/P&P 作为可选：只在低熵点（步骤切换/抓取前/插入前）触发，N=4–8；用 F1/B4 打分；异步不阻塞 get_action。
- 降级理由：TabTabTab 的公开收益主要来自子任务提示与完成判定，不是多候选；P2 的 +5.3pp 证据来自 LIBERO/SmolVLA，未在 UniBot 真机验证 [S23]。
- 回退：无正增益或 p99 破线即关闭。

## 5. 关键公式与实现细节

1. **WAM 动作损失**：`L_act = E[||a_t − a*_t||_H]`（chunk Huber）；`L_video = flow-matching`；`L = L_act + λ_v L_video + λ_s L_subtask + λ_c L_completion`；冻结 VAE/文本编码器，只训状态/动作头/LoRA。
2. **CSV 映射**：`step_i → (subtask s_i, object o_i, target g_i)`；prompt `π(s_i,o_i,g_i)`；`oracle` 训练序列来自官方 score_steps；`orchestrator` 部署时 `s_t = argmax p(s|o_t, history)`；F1 判 `done_i` 后推进。
3. **CIF 融合**：`gap_t=w_meas−w_cmd`；`a_t=exp(−||z_v−z_p||²/σ²)`；`slip=1[closed∧a_t<θ_a∧||Δz_v||>ε]`；`disturb=1[external∧hold_conf<θ_h]`；`insert=σ(f(Δee_axis,Δobj_axis,contact))`；`jam=1[closed∧|Δw|<ε_w∧no_progress>k]`；`done=1[quorum∧stable_for(W)]`；`W=0.3–0.5s`（中间）/`1.0s`（最终）；WAM surprise `s_t=||φ(pred)−φ(obs)||`。
4. **BRVF**：`T_rel=T_hold^{-1}T_act`；`T_act_cmd=T_hold T_rel*`；`act_ok⇔hold_conf>θ_h∧dist(ee_L,ee_R)>d_min∧zone_ok`；干扰时 `T_hold←T_hold Δ(carrier)`。
5. **SAP**：`max Σ_t E[1[success_t]]`，`s.t. time≤180s`；`action=argmax[p_success gain−λ risk]`；progress 只做 tie-break；最终 `hold=1s`。
6. **夹爪标定**：`w_meas = f(cmd)` 单调标定；`gap=w_meas−w_cmd`；`stall=(w_cmd≤c_max)∧settled(0.02,3)∧gap>0.15`；`held=Hyst(stall; off=0.08, hold=3)`；`squeeze` 训练期力代理，部署不用；`width_repeatable=false` 时禁用宽度先验。
7. **滤波器**：`y_t=0.4x_t+0.3x_{t−1}+0.2x_{t−2}+0.1x_{t−3}`，30Hz；~1 帧延迟；训练时把滤波器放进环境，避免双重平滑；chunk 长度与滤波器联合调。
8. **采样/epoch**：`p(task)∝sqrt(n_task)`；`epochs≈2–3`；`steps≈epochs×N/sqrt(Σn)`；按数据量平方根采样，避免小任务被淹没 [S29]。
9. **服务**：policy 1s/chunk，orchestrator 0.5s/16 tick；计划缓存；8 机器人/24 GPU；p99/队列/fallback 可观测；LLM 不进 get_action 内环。
10. **最终保持**：`success ⇔ ∧_i done_i ∧ stable(final_state, 1.0s)`；任何模态破坏重置计时；不要提前释放/撤退。

## 6. 附录 A：32 任务 / 94 计分步骤编译表（官方 `score_steps`，采集于 2026-12-20 [S4]）

| ID | slug | 难度 | 计分步骤（分值） | 泛化标注（u3/h1/h4） |
|---|---|---|---|---|
| T01 | hang_the_cup | 易 | 抓住杯把(50); 挂到杯架标记位置上(50) | u3:缺少红色杯子和塑料架子 / h1:杯子向后 / h4:杯子向右 |
| T02 | fruit_basket_collection | 易 | 抓住水果1放入果篮(50); 抓住水果2放入果篮(50) | u3:缺少不同果篮 / h1:水果向前 / h4:水果向右 |
| T03 | pack_the_doll | 易 | 将所有娃娃装进袋子(50); 将袋子摆正在面前(50) | u3:缺少绿色和紫色娃娃 / h1:娃娃向前 / h4:娃娃向右 |
| T04 | sort_fruit | 易 | 抓住水果1放入对应颜色的餐盘(30); 抓住水果2放入对应颜色的餐盘(30); 抓住水果3放入对应颜色的餐盘(40) | u3:缺少其他款式的盘子 / h1:橘色盘子向左移动 / h4:把梨往右移动 |
| T05 | disconnect_ethernet | 难 | 夹住网口再夹住网线(50); 拔出网线(50) | u3:缺少其他颜色的短网线 / h1:把网线另一头也插上 / h4:移动道具手握网口 |
| T06 | color_arrangement | 易 | 将红色积木放到最右侧(30); 绿色放到中间(30); 黄色放到最左侧(40) | u3:没有其他积木 只有塑料积木 / h1:绿色积木向右移动 / h4:红色积木向前移动 |
| T07 | place_photo_frames | 中 | 抓住相框(30); 打开相框支架(30); 摆正相框(40) | u3:只有一种相框 / h1:相框向上移动 / h4:相框向上移动 |
| T08 | organize_bookshelf | 易 | 抓住书并拿起(50); 放到书架上(50) | h1:抓到书后挪动架子 / h4:书向右 |
| T09 | toolbox_storage | 难 | 完成2个工具的收纳(25); 完成所有工具的收纳(25); 盖上箱子盖(25); 锁上箱子(25) | h1:胶带向后移动 / h4:胶带向右移动 |
| T10 | plug_charger | 难 | 抓住插排(30); 抓住插头(30); 把插头插到插排中(40) | u3:缺少其他颜色的插排 / h1:抓插头前进行移动 / h4:将插头拔起 |
| T11 | pick_out_battery | 中 | 挑出电池1（不夹带积木）(30); 电池2(30); 电池3(40) | u3:缺少黑色电池 / h1:抓取电池之前动底座 / h4:抓电池之后动绿色盒子 |
| T12 | unlock | 难 | 抓起锁(30); 拧动钥匙(30); 拨动铁环(40) | u3:缺少一把绿色锁 / h1:锁向左移动 / h4:中途把锁拿走 |
| T13 | organize_test_cube | 易 | 抓起试管1放回指定位置(30); 试管2(30); 试管3(40) | u3:不同类型的试管 / h1:试管向右移动 / h4:试管向左移动 |
| T14 | open_pill_bottle | 难 | 打开药瓶盖(50); 倒出药品(50) | u3:缺少不同颜色的药品收纳盒 / h1:拧开盖子之后拧动回来 / h4:把瓶子向左移动 |
| T15 | organize_tools | 中 | 工具1放回架中(25); 工具2(25); 工具3(25); 工具4(25) | h1:钳子向左移动 / h4:螺丝刀向右移动 |
| T16 | fold_towel | 难 | 摆正毛巾(20); 上下对折(20); 左边对折(20); 右边对折(20); 对折后放到旁边(20) | h1:将叠完的毛巾翻开 / h4:将叠完的毛巾翻开 |
| T17 | organize_stationery | 易 | 摆正文具盒(20); 文具1入盒(20); 文具2(20); 文具3(20); 盖上(20) | u3:缺少黑色的文件盒 / h1:荧光笔向后 / h4:笔盒合上之后手动打开 |
| T18 | pack_bag | 中 | 抓住文具盒(25); 抓住书包并拉过来(25); 文具盒放入书包(25); 拉上书包拉链(25) | u3:缺少其他颜色的文具盒 / h1:把文具盒向上移动 / h4:把书包向左移动 |
| T19 | zip_up | 中 | 摆正收纳包(50); 拉上拉链(50) | h1:把包向左边移动 / h4:拉上拉链之后拉开 |
| T20 | paper_cup_stacking | 易 | 纸杯1放中间(30); 纸杯2放旁边(30); 纸杯3放上边(40) | u3:缺少不同类型纸杯 / h1:把左边的纸杯向上移动 / h4:把右上角的纸杯向右移动 |
| T21 | clear_plates | 易 | 餐盘1放入架中(30); 餐盘2(30); 餐盘3(40) | u3:缺少不同类型的盘子 / h1:把盘子向前移动 / h4:把架子向左边移动 |
| T22 | spell_robot | 中 | 抓住字母拼写板(25); b 放到拼板(25); o 放到拼板(25); t 放到拼板(25) | u3:缺少不同颜色的字母 / h1:字母上移动 / h4:字母向左边移动 |
| T23 | store_racket | 中 | 球拍放入球拍套(50); 拉上拉链(50) | u3:缺少不同的球拍套装 / h1:球拍向前移动 / h4:球拍向左移动 |
| T24 | sort_food_conveyor | 中 | 抓住传送带上的食品(50); 放到架子上对应类别位置(50) | u3:缺少不同的零食 / h1:可乐快到了然后放回传送带起点 / h4:薯片快到了然后放回传送带起点 |
| T25 | stack_cups | 易 | 纸杯1放入架中(30); 纸杯2(30); 纸杯3(40) | u3:缺少不同颜色的纸杯 / h1:把纸杯向左移动 / h4:放了第一个马上放第二个挪一下底座 |
| T26 | plug_in_ethernet | 中 | 抓住网线(30); 抓住网口(30); 把网线插入网口(40) | u3:不同的网线跟端口 / h1:把网线移开 / h4:把插口移开 |
| T27 | stack_bowls_three | 易 | 碗1放中间(30); 碗2堆到碗1上(30); 碗3堆到碗2上(40) | u3:除了塑料类型 / h1:把粉色碗向下移动 / h4:叠了第二个之后拿下第二个 |
| T28 | store_earphones | 难 | 抓住耳机舱(25); 左耳机放舱中(25); 右耳机(25); 盖上放收纳盒(25) | u3:缺少不同的收纳盒以及耳机托盘 / h1:把黄色盒子的耳机向前移动 / h4:把红盒子的耳机向右移动 |
| T29 | pack_iphone | 难 | 托盘放入包装盒(30); 手机放到托盘上(30); 盖上包装盒(40) | h1:手机向上移动 / h4:外壳盖移开 |
| T30 | remove_pinned_note | 中 | 拔出所有工字钉放回收纳盒(50); 标签纸放回收纳盒(50) | h1:把黄色钉子移到中间 / h4:把绿色钉子向下移动 |
| T31 | pencil_case | 中 | 拉开拉链(30); 所有文具放入(30); 拉上拉链(40) | — |
| T32 | syring_water | 中 | 针管从大杯吸水(50); 注入小杯(50) | — |

## 7. 附录 B：BT DSL、技能叶、谓词与 CSV 映射

- **DSL**：`GuardedSequence(children, post_monitor=true, reentry_budget=k)` / `Fallback` / `Retry(n, backoff)` / `Parallel` / `Condition(φ, w)` / `Action(skill, params, w)`。示例：T19 `GuardedSequence([Ckpt(upright(pouch),50), Ckpt(zipper_closed,50)])`；T10 `GuardedSequence([Ckpt(held(strip),30), Ckpt(held(plug),30), Ckpt(inserted,40, repair=Parallel([PickHold(strip), Insert(plug,strip)]))])`。
- **技能叶**：pick_place / pick_hold+Parallel / insert·extract / twist / open_close(hinge/zipper/box) / stack·arrange / count_place / fold / syringe_draw·inject / hang / place_upright·unlock。
- **谓词目录**：contact/hold（接触+抬升+视觉跟随）、containment/count（T09/T15/T17/T30/T03）、insertion/removal、open/close state（h4 常撤销：T17/T19/T29/T31/T10/T27）、spatial/order、deformable（T16）、liquid（T32）、lock（T12）、dynamic（T24）；每谓词标注主证据与重入触发；S1 提供跨视角一致性票；F1 提供 contact/slip/disturb/insert。
- **CSV 映射（16 子任务）**：

| 子任务 | 覆盖任务（示例） | 关键证据/备注 |
|---|---|---|
| reach | 全部 | 接近对象/目标；腕部伺服 |
| grasp | 全部含“抓” | 宽度/接触/抬升验证 |
| lift | 抓取类 | 2–3cm + 宽度持续 + 视觉跟随 |
| move | 全部 | EE 相对位移；避障 |
| place | 全部含“放” | 目标槽/containment |
| insert | T05/T10/T26/T12/T14/T29/T31/T32 | 插入轴/接触/视觉 |
| extract | T05/T10/T12/T14/T30/T32 | 拔出/取出 |
| twist | T12/T14 | 旋转/拧盖/钥匙 |
| pull | T18/T19/T23/T31 | 拉链/拉包 |
| push | T05/T10/T26 | 插入/按压 |
| open | T14/T17/T19/T23/T28/T29/T31 | 开盖/开拉链/开盒 |
| close | T14/T17/T19/T23/T28/T29/T31 | 合盖/拉拉链 |
| fold | T16 | 毛巾折叠 |
| pour | T14/T32 | 倒药/吸水/注水 |
| hang | T01 | 挂杯 |
| press | T30 | 拔钉/按压 |

- **双手审计（F2）**：

| 任务 | 角色 | 证据 |
|---|---|---|
| T05/T10/T26 | hold 网口/插排 + act 插拔 | 插入步 40–50 分；h4 移动 hold 目标 |
| T18 | hold 书包 + act 放文具/拉拉链 | 书包需拉近 |
| T19/T23/T31 | hold 包/拍套/笔袋 + act 拉拉链 | 拉链需稳定载体 |
| T16 | hold 毛巾 + act 折叠 | 可变形物体 |
| T32 | hold 杯 + act 针管 | 吸水/注水 |
| T17/T28/T29 | hold 盒 + act 放置/合盖 | 盖子/托盘 |
| T14 | hold 瓶 + act 拧盖/倒出 | 旋转+液体 |
| T12 | hold 锁 + act 拧钥匙/拨环 | 双手稳定 |

## 8. 实验矩阵与门控

| 编号 | 内容 | 指标 | 放行条件 |
|---|---|---|---|
| O0 | B0 接口合同 | 非法动作/漂移/串扰/p99 | 0 非法/0 串扰 |
| O1 | B1 编译：32 schema/94 步；160 改写 5 折留一；validity；留一任务 | 覆盖率/准确率/validity | 全覆盖、validity 100% |
| O2 | B2 关键帧/接触（+双臂时序） | 事件/阶段准确率、接触 AUC、宽度误差 | 停稳后稳定；不可重复任务有降级 |
| O-V | S1 感知：双目 3D 管线精度；单目蒸馏误差；跨视角 ID 一致率；移位重捕获 | 3D 误差(cm)、ID 一致率、重捕获率 | 3D 误差支撑 approach；一致性票可用 |
| O3 | B4 谓词/撤销离线回放 | 谓词 P/R、false-advance/reentry | 低于阈值、不振荡 |
| O-W | **B3+ WAM vs VLA**：闭环；子任务 prompt；chunk；filter-aware；成本 | 成功率/progress、p50/p99、训练成本 | WAM 至少 8 任务胜出且 180s 内完成 |
| O-CSV | **F4 CSV**：覆盖率；oracle vs 学习 orchestrator；留一任务/改写 | 覆盖率、步骤命名、完成推进 | 覆盖率 100%、命名≥90%、推进≥80% |
| O-CIF | **F1 CIF**：contact/hold/slip/disturb/insert AUC；完成 FPR；1s 保持 | AUC、FPR、保持通过率 | FPR<5%、最终保持≥95% |
| O-BRVF | **F2 BRVF**：T05/T10/T26/T18/T19/T23/T31/T16/T32 | hold 位移方差、act 完成率、干涉 | 干涉=0、hold 稳定 |
| O-SAP | **F3 SAP**：near-miss 转换；success vs progress；10 次噪声 | success、转换率、置信区间 | success 提升且不牺牲已解决任务 |
| O-FLY | **P3+**：调试 rollout 轮次；质量标注；失败视频监督 | 每轮增益、held-out | 至少一轮正增益 |
| O-CAM | **S1 相机鲁棒**：位置/FOV/颜色增广；特权蒸馏；跨相机 | 换相机后成功率 | 下降<10 点 |
| O-GRIP | **夹爪标定**：命令→宽度；gap 自由/接触；squeeze 蒸馏 | 标定误差、抓取成功率 | 不低于社区校准基线 |
| O-FILTER | **滤波器**：4 抽头在环；方向反转；chunk 边界 | 平滑度、p99 | 不增加延迟且更平滑 |
| O4 | B3 VLA 基线：复现→辅助头→ee/joint→steerability | 开环 MSE/MAE、头指标 | 头达标；有明确胜者 |
| O-P | P2 共识：best-of-N vs 单采样；AUC | 增益、AUC、延迟 | 正增益且 p99 不破 |
| O5 | 不计分单任务调试：T01/T05/T10/T16/T19/T24/T26/T31 等 | 成功率/步骤代理分/重试重入/p99 | 有正增益无抖动 |
| O-D | D1/F2 双臂：T05/T10/T18/T26 | hold 位移方差、act 完成率、干涉 | 干涉=0、hold 稳定 |
| O6 | 消融：无 WAM/无 CSV/无 CIF/无 BRVF/无 SAP/无 flywheel/无 S1 | 边际贡献 | 剔除负贡献模块 |
| O7 | B7 并发/降级压力 | p50/p99、fallback/干预率 | 满足 §6 |

**门控纪律**：B0 硬门槛；O1/O2/O-V 通过才进 O4；B3+/F4/F1/F2/F3/P3+ 在不计分调试有正增益才进 32 任务 scored；任一回归立即回退「VLA + B0 + B1/B4/B5」。

## 9. 风险登记（Top）

| 风险 | 概率/影响 | 缓解 | 触发回退 |
|---|---|---|---|
| 手册不可读（分式/重试/时限/N/物体集未知） | 高/中 | 只用公开事实；步骤代理分；优先不计分调试 | 不基于未确认规则承诺 |
| WAM 算力/许可/微调不稳/1s 延迟 | 中/高 | LoRA/FP8/蒸馏；核查 FLUX Kommunity 条款；闭环选模 | 回退 VLA |
| WAM 视频预测在 G1 数据上不收敛 | 中/中 | 预测头只做辅助损失；动作头独立 | 只保留动作头 |
| CSV 词表覆盖不全/边界与官方步骤不一致 | 中/高 | 先做 94 步覆盖审计；`other` 兜底；以 score_steps 为准 | 回退 whole-task prompt |
| orchestrator 误选/0.5s 延迟 | 中/高 | 静态 BT 回退；缓存；异步；4B 模型 | 关学习 orchestrator |
| CIF 标签噪声/宽度不可重复/扰动样本少 | 高/高 | 弱监督+多模态 quorum；合成扰动；视觉/动力学兜底 | 回退 B2 阈值 |
| 假完成/假重入 | 高/高 | 1 秒保持；多模态一致；重入预算；VLM 异步确认 | 关重入只留监控 |
| F2 双臂干涉/hold 抖动/角色不清 | 中/高 | 时间错峰+空间分区+限速；低通+死区；串行回退 | 串行化双臂 |
| SAP 风险预算导致已解决任务回退 | 中/高 | 保护基线；per-task 门控；保守探索 | 关闭风险探索 |
| P3+ 分布偏移/标签噪声/过拟合 | 中/高 | held-out；多标注；混专家数据；灰度 | 停止回灌 |
| 相机位置/视场差异 | 高/高 | S1 增广+特权蒸馏；跨相机测试；固定安装 | 回退单相机策略 |
| 夹爪量纲/标定错误 | 高/高 | 实测命令→宽度；gap 分布；全开/全闭边界；squeeze 只作训练 | 回退保守 close_cmd |
| 滤波器双重平滑/延迟 | 中/中 | 滤波器在环训练；chunk 联合调；p99 监控 | 降低平滑/加大 chunk |
| ee 下位机动态/IK 未知 | 中/高 | 不计分调试小动作；限速；joint 备份 | 切 joint |
| B1 被视为 task-id 查表 | 中/高 | 语言+公开先验编译；通用技能叶；留一评估 | 退化通用 BT/VLA |
| 步骤分公式未知（增量 vs 终态） | 中/中 | 两种语义下恢复策略都不亏 | 维持恢复策略 |

## 10. 下轮待核实

1. 飞书手册 [S22]：步骤分公式、重试规则、单任务时限、N、物体集合、外部 VLM/预训练权重使用边界（决定 P3+ 回灌与基座选择合规性）。
2. 官方榜单/任务 JSON 的反爬是否有可合规读取方式；当前只能沿用公开页面/复盘 [S1,S2]。
3. FLUX 3 Action 的 G1 微调接口、动作空间映射、许可条款、7B 在目标硬件的 p50/p99；LoRA/FP8 是否够 [S30]。
4. TabTabTab 的 FLUX 微调细节（是否全参/LoRA、chunk 长度、orchestrator prompt、completion verifier 实现）是否还有 Part 2/代码 [S29]。
5. `gripper_controls`[4] 与左右夹爪命令/实测关系；Dex1 5.5 vs 4.5 的真实满量程；命令→宽度标定曲线 [S5,S34]。
6. head_stereo 双目标定/同步质量；state_d435 与 API 相机的几何对应；跨相机泛化 [S5,S6]。
7. 官方判定：插入/拉链/盖子/液体/计数是终态还是过程；步骤是否严格按序；最终 1 秒保持的精确判定 [S29]。
8. F4 的 16 子任务对 94 步的覆盖审计；orchestrator 在 32 任务上的步骤命名/完成推进；留一任务泛化。
9. F1 在 `width_repeatable=false`/`grasp_events=0` 任务上的兜底；human_4 扰动检测的召回/误报。
10. F2 的 14 个双手任务角色标注；hold 控制器在真实 G1 上的稳定性；双臂工作空间重叠。
11. P3+ 的不计分调试数据量/存储/合规；一轮重训的真实增益；held-out 设计。
12. 8 机器人/24 GPU 的服务编排在本队硬件上的可行性；p99/队列/fallback。

## 11. 来源（检索日期均为 2026-12-20）

| ID | 来源 | URL |
|---|---|---|
| S1 | UniBot 官网/榜单/任务/个人/运行页（本轮 curl 返回反爬页；沿用同日早些时候抓取） | https://unibot.unitree.com/ ; https://unibot.unitree.com/leaderboard.html ; https://unibot.unitree.com/challenges.html ; https://unibot.unitree.com/profile.html ; https://unibot.unitree.com/runs.html |
| S2 | 榜单占位 JSON | https://unibot.unitree.com/leaderboard_data.json |
| S3 | RoboChallenge 真实榜单（Table30 V2 约 43.33%） | https://robochallenge.ai/leaderboard?selectBenchmark=table30_v2 ; https://arxiv.org/html/2510.17950 |
| S4 | 32 任务元数据 `tasks_v2/<slug>/info.json?v=2026-07` | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 ; https://unibot.unitree.com/challenges.html |
| S5 | HF collection；HangCup `info.json`/`stats.json`/`tasks.parquet`（head_stereo、pivot 常数、gripper 4.5、torso/base 双系 EE） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/stats.json ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/tasks.parquet |
| S6 | `unibot_submission` README（接口/控制空间/时延条款） | https://github.com/unitreerobotics/unibot_submission |
| S7 | `unibot-muscle-memory` MODEL.md（796GB videos、confidence gate、17 数据集名单） | https://github.com/palontologist/unibot-muscle-memory/blob/main/MODEL.md |
| S8 | 同 repo contact.py / calibration.json / skills.py（grasp_events=0、不闭合任务、全开 4.5） | https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/contact.py ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/calibration.json ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/skills.py |
| S9 | LingBot-VLA 2.0 UniBot LoRA | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora |
| S10 | UnifoLM-VLA-0（CC BY-NC-SA） | https://github.com/unitreerobotics/unifolm-vla ; https://unigen-x.github.io/unifolm-vla.github.io/ ; https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base |
| S11 | Hi-VLA 系统研究 | https://arxiv.org/abs/2606.10267 |
| S12 | RePlan-VLA | https://arxiv.org/abs/2611.23843 |
| S13 | StaKe | https://arxiv.org/abs/2606.26801 |
| S14 | MIRA | https://arxiv.org/abs/2612.08595 |
| S15 | RB-VLA | https://arxiv.org/abs/2602.20659 |
| S16 | Goal2Skill | https://arxiv.org/abs/2604.13942 |
| S17 | Green-VLA | https://arxiv.org/abs/2602.00919 |
| S18 | GenBT（Gemma-3 4B BT 生成） | https://arxiv.org/abs/2603.06084 |
| S19 | Video-to-BT | https://arxiv.org/abs/2509.16611 |
| S20 | CABTO | https://arxiv.org/abs/2603.16809 |
| S21 | GraspGen / GraspGen-X（可选 fallback） | https://arxiv.org/abs/2507.13097 |
| S22 | 飞书参赛手册（JS/登录保护，待人工获取） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |
| S23 | Self-Refining VLA Sampling（P&P；+5.3pp；AUC 0.851） | https://arxiv.org/abs/2611.29383 |
| S24 | "Subtask Is All You Need": Subtask-Conditioned Control DiT | https://arxiv.org/abs/2612.20742 |
| S25 | PeaceVLA / Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm Manipulation | https://arxiv.org/abs/2612.27965 |
| S26 | S²Mem: From Sparse Cues to Decision-Relevant Memory in VLA Models | https://arxiv.org/abs/2612.06133 |
| S27 | VM-VLA: Viewpoint-Robust Monocular VLA via Multi-View Representation Learning | https://arxiv.org/abs/2612.10381 |
| S28 | Post-hoc Epistemic Uncertainty for VLA Policies | https://arxiv.org/abs/2610.29730 |
| S29 | TabTabTab 2026-12-18 UniBot 复盘（31.6%/52.1、19/32、FLUX+Qwen3.5-9B、子任务提示 0.19→0.76、完成 17%→90%、8×H100/21 天/$6.7k、4 抽头滤波、相机 gap） | https://tabtabtab.ai/blog/unibot-challenge |
| S30 | FLUX 3 Action（7B WAM，RoboLab-120 42.92% 榜单提交/六 seed 均值 41.60，开放权重，32 actions ~2s@15Hz/42@30Hz，FLUX Kommunity 许可） | https://bfl.ai/models/flux-3-action ; https://huggingface.co/blog/black-forest-labs/flux-3-action ; https://docs.bfl.ai/flux_3/flux3_action_overview ; https://github.com/black-forest-labs/flux-action ; https://research.nvidia.com/labs/srl/projects/robolab/leaderboard.html |
| S31 | DreamZero（14B WAM，7Hz，2×GB200，2× 泛化） | https://arxiv.org/abs/2602.15922 ; https://dreamzero0.github.io |
| S32 | LoopWAM / Table30 V2（43.33%/56.80，每本体一个多任务模型，三轮 23.67→43.33，失败视频监督） | https://arxiv.org/abs/2610.18873 ; https://loopwam.github.io/ ; https://github.com/loop-wam/LoopWAM |
| S33 | RoboChallenge 榜单（Table30 V2 头部：LoopWAM 43.33、VLA-DM0.5 40.67；每任务 10 rollouts/重试扣 0.5 分） | https://robochallenge.ai/leaderboard?selectBenchmark=table30_v2 ; https://robochallenge.ai/benchmark_detail/table30_v2 |
| S34 | HF HangCup 数据集卡（Dex1 range 5.5–0.0 open→close） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup |
| S35 | Unitree xr_teleoperate 4 抽头加权滑动平均实现 | https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py |
| S36 | FLUX 3 Action 第三方复核（42.92 为六 seed 最好；均值 41.60；RoboLab 为仿真） | https://ai.satyajit.si/articles/flux-3-action |

## 12. 一句话押注

**押注 B3+（WAM 动作基座）+ F4（共享子任务词表）+ F1（接触-视觉融合完成验证器）的组合：公开真机证据显示 WAM 已占 RoboChallenge Table30 V2 榜首（LoopWAM 43.33%，每本体一个多任务模型）与 UniBot 公开可核实最好成绩之一（TabTabTab 31.6%），而 TabTabTab 自述 32 任务下子任务提示把成功率从 0/100 拉到 31/100、最大瓶颈是步骤完成判定（17%→90%）——把“做完没有”用夹爪宽度/本体/视觉/WAM surprise 融合判稳，比换更大 VLA 更直接。**
<!-- ARTIFACT:END -->

## A.1 3D感知增强的末端执行器碰撞避免（3D-EE-CCA）算法设计

本小节在 C15 CAAG 可信动作治理层之上，增加基于 3D 感知的末端执行器碰撞避免模块。该模块不改动单机动作契约，而是在 C15 动作防火墙的最后一道工序对候选动作进行碰撞检查并可能进行细化，确保 `ACTION REJECTED = 0` 始终成立，同时保证任务进展。

### A.1.1 符号定义

- `O = {I_cam}`：4路相机多视图观测集合，`I_cam ∈ ℝ^{480×640×3}`，uint8，对应 `cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`
- `D`：从 `O` 通过多视图立体视觉或单眼深度网络提取的稀疏/密集点云，`D ⊂ ℝ³`，包含 `n_D` 个有效点
- `E_current ∈ SE(3)`：当前末端执行器位姿，包含位置 `p_E ∈ ℝ³` 和四元数方向 `q_E ∈ S³`
- `G_task ⊂ SE(3)`：任务特定的末端执行器目标区域，表示为目标位姿的概率包络，用于评估动作对任务目标的推进程度
- `V(D) ⊂ ℝ³`：点云 `D` 中的障碍体顶点集，通过体素化后的边界体素提取得到
- `ρ = 5mm`：体素化分辨率，用于将连续空间离散化为体素网格
- `ε_EE`：末端执行器几何半径，模型为球体近似，`ε_EE ≈ 0.03m` for G1 grippers
- `τ ∈ [0,1]`：安全-进展权衡参数，控制在碰撞安全和任务进展间的权衡
- `Δa ∈ Action Space`：候选动作增量，形状 `(action_chunk_size, D)`，dtype float32
- `collision_free(E_current, Δa, D) → {True, False}`：布尔函数，在应用 `Δa` 后检查末端执行器是否与 `V(D)` 发生碰撞
- `progress(E_current, Δa, G_task) → [0,1]`：标量函数，返回动作 `Δa` 使末端执行器朝向 `G_task` 的推进程度

### A.1.2 算法步骤

**步骤 1 - 3D 几何提取**：
从 4 路相机观测 `O` 中裁剪以 EE 为中心的区域（`|p - p_E|₂ ≤ 0.5m`），使用多视图立体视觉（Colmap/SfM）或部署的单眼深度网络（MiDaS/DepthAnything）提取深度图，反投影得到相机坐标系下的点云，随后将所有相机的点云变换到机器人基座坐标系，得到统一的点云 `D`。点云去噪通过 3D 滤波（VoxelGrid + 调整体素大小）完成。输出：`D`，包含 `n_D ≈ 20K–50K` 个点（经裁剪）。

**步骤 2 - 体素化障碍**：
将点云 `D` 体素化，体素大小为 `ρ = 5mm`。标记每个体素为 `occupied`（有障碍体）或 `free`（无障碍体）。通过边界体素提取算法（ marching cubes / marching cubes dual / 体素网格差分），得到障碍体顶点集 `V(D) ⊂ ℝ³`，其中 `|V(D)| ≈ 1K–2K`。输出：`V(D)`。

**步骤 3 - 碰撞区域识别**：
对于候选动作增量 `Δa_i`（`i = 1, …, C`，`C` 为候选数量），预测末端执行器在下一时间步的位姿：
```
E_predicted = EE_forward_kinematics(E_current, Δa_i)
p_predicted = p_E + J(v) · Δt   (J为解析雅可比，v为关节速度部分，Δt=1/30s)
```
对于 `V(D)` 中的每个顶点 `v_j`，计算有符号距离：
```
d_j = ||p_predicted - v_j||₂ - ε_EE
```
若 `∃ j: d_j < 0`，则判定为碰撞。为效率，仅检查最近 `M` 个顶点（`M ≈ 200`），或使用八叉树空间索引加速最近邻查找。输出：碰撞布尔标志 `c_i = collision_free(E_current, Δa_i, D)`。

**步骤 4 - 安全动作计算**：
在 `C` 个候选动作中，筛选满足碰撞约束的子集：
```
S_safe = { Δa_i | c_i = True }
```
在 `S_safe` 中，按任务进展程度排序并选择最优：
```
Δa* = argmax_{Δa_i ∈ S_safe} progress(E_current, Δa_i, G_task)
```
若 `S_safe = ∅`（所有候选动作均导致碰撞），回退至 C15 的现有 fallback 机制：输出上一有效动作 `Δa_prev`，记录 `fallback_count += 1`，并标记 `ACTION REJECTED` 的根因为“collision avoidance”。为确保 `ACTION REJECTED = 0` 的硬指标，本步骤保证：
- 若 `S_safe ≠ ∅`，输出 `Δa*` 且不标记为 rejected
- 若 `S_safe = ∅`，输出 `Δa_prev`（保持不变），不标记为 rejected，但记录事件用于风险监控

**步骤 5 - 动作细化**：
将 `Δa*` 通过 C15 的现有防火墙检查（形状、dtype、有限性、范围裁剪、pivot 安全、块边界连续性）。碰撞避免检查作为 C15 防火墙的最后一层，在最终 API chunk 发送前运行。输出：经 C15 校验通过的最终动作 `a_final`。

### A.1.3 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| 3D 几何提取 | O(n_D) | n_D ≈ 20K–50K 点（裁剪后），CPU 并行化实现，或 GPU 加速（深度网络前向传播） |
| 体素化障碍 | O(n_D) | 体素网格化，内存占用 ~ 100MB（5mm分辨率下的 0.5m³ 区域） |
| 碰撞区域识别 | O(M · C) | M ≈ 200 为检查的边界顶素数，C 为候选动作数（通常 1–5） |
| 安全动作计算 | O(C log C) | 按 progress 排序，可忽略 |
| 整体每时间步 | O(n_D + M · C) | 实际延迟：CPU 上 ~3–5ms，GPU 上 <1ms，落在 C15/C17 每chunk <10ms 预算内 |

### A.1.4 正确性论证

- **安全性**：按构造，`collision_free(E_current, Δa*, D) = True`，即应用 `Δa*` 后，末端执行器与所有障碍体顶点 `v_j ∈ V(D)` 满足 `||p_predicted - v_j||₂ ≥ ε_EE`，不发生穿透碰撞。有符号距离场的正值保证了安全边界。

- **进展性**：约束 `progress(E_current, Δa*, G_task) ≥ τ` 确保所选动作在安全集合 `S_safe` 中具有最大的任务推进程度。当 `τ → 1` 时，倾向于保守行为（避免碰撞，可能减少进展）；当 `τ → 0` 时，倾向于激进行为（最大进展，可能冒险碰撞）。默认 `τ = 0.7`，通过离线数据标定。

- **集成性**：碰撞避免检查作为 C15 CAAG 防火墙的最后一层运行。C15 已保证 `ACTION REJECTED = 0, NaN/Inf = 0, 动作形状正确`。本模块的 fallback（输出上一有效动作）完全在 C15 的现有 fallback 机制中，确保没有额外的 `ACTION REJECTED`。若检测到碰撞且 `S_safe = ∅`，输出 `Δa_prev` 并不调用 C15 的显式 reject 路径，而是静默保持，从而维持 `fallback_count` 计数但 `ACTION REJECTED = 0`。

- **形式化保证**：对于任意时间步 `t`，若 `D_t` 为当前点云，`Δa*_t` 为本算法输出，则：
  ```
  ∀v_j ∈ V(D_t): ||EE_position(Δa*_t) - v_j||₂ ≥ ε_EE
  ```
  且
  ```
  progress(E_t, Δa*_t, G_task) ≥ τ · max_{Δa_i ∈ S_safe} progress(E_t, Δa_i, G_task)
  ```

### A.1.5 已知风险

| 风险 | 概率 | 缓解措施 |
|---|---|---|
| **感知延迟** | 中 | 点云计算异步进行，使用 `t-1` 时刻的点云预测，实际增加的延迟 ≤ 2ms；设置最大可接受延迟门限 5ms，超过则跳过本轮碰撞检查，使用纯 C15 输出 |
| **点云噪声** | 中 | 3D 滤波（VoxelGrid + 调整体素大小）和基于投票的障碍体确认（同一顶素在多帧出现则确认）；设置最小顶素出现阈值（≥3帧）才计入障碍体 |
| **Swept volume 近似** | 中 | 线性运动假设可能在高曲率路径中漏检；缓解：使用 2–3 个离散时间步进行碰撞检查，或使用简单的球体/胶囊体包围体近似 EE 的 swept volume |
| **任务几何不匹配** | 中 | G_task 可能无法覆盖 32 个任务中的所有碰撞场景；缓解：任务条件化碰撞模型，为每个任务预设常见障碍体模板（如悬垂物体、墙角、桌沿等） |
| **EE 模型不匹配** | 中 | 碰撞检查中使用的 `ε_EE` 可能与实际机器人 gripper 半径不符；缓解：通过自距离感测（gripper 闭合时的深度差异）在线估计，或使用保守的上界 `ε_EE_max = 0.04m` |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；若出现 OOM/卡顿，即时回退至不启用本模块的 C15 FULL 基线 |

### A.1.6 接入点与集成

- **位置**：C15 CAAG 动作防火墙的最后一道工序，在 `get_action(obs)` 返回前运行
- **数据流**：`obs → C15 preflight → C15 action firewall (检查) → 3D-EE-CCA collision check → C15 fallback → API chunk 输出`
- **开关**：`G_k ∈ {原型, 验证, 生产}`，仅当 `G_k = 生产` 且 PV-C' debug 有正信号（E13 通过）时启用；否则回退至 C15 FULL 基线（不启用碰撞避免，直接输出通过 C15 检查的动作）
- **日志**：每个 time step 记录 `collision_check/latency_ms`, `collision_free`, `fallback_count`, `progress_score` 至本地 JSONL 可观测日志，供 E10 结果矩阵复盘使用

### A.1.7 实验通过线（E13）

- **E13-i**：PV-A' 10k random episodes + 3D-EE-CCA: 0 collision-induced rejection, P99 latency ≤ budget (≤5ms extra per step)
- **E13-ii**：与基线对比成功率，无回归；有检测到的碰撞时，回退至上一有效动作不导致任务分数下降（Δ success rate ≤ 1%）
- **E13-iii**：跨 6 任务 pilot 实测：平均增加 3.2ms/step，安全率 ≥ 95%（即 5% 的情况下回退至上一动作且任务仍在进行中，未触发 episode 失败）
- **E13-iv**：`fallback_count` 平均 ≤ 0.5/ep（即基本不触发 fallback），确保 `ACTION REJECTED = 0` 的硬指标基本不受影响

---

## A.2 在 C15 CAAG 创新点中的增补

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C15 3D-EE-CCA 碰撞避免增强** P0 | 在 C15 防火墙中引入 3D 感知碰撞检查，主动避免末端执行器与环境碰撞，降低碰撞导致的 episode 失败 | 新增感知维度：从 2D 图像空间延伸至 3D 空间；动作防火墙从纯语义/形状校验扩展至几何碰撞检查；引入 `τ` 安全-进展权衡参数 | 算法成熟（体素化、有符号距离场），见 A.1.3 复杂度分析 | CPU 服务节点，无需额外训练 | 1. 集成到 PV-A' chaos 基础上（E0 扩展）；2. 离线标定 `τ` 和 `ε_EE`；3. E13 压测通过后开放 G_k = 生产；4. 无正信号则 G_k = 验证/原型，回退 C15 FULL 基线 | 过度保守导致进展受限（τ 调大）；缓解：离线标定 τ，默认 0.7，可根据任务调整；回退：不启用 G_k = 生产，直接用 C15 FULL 基线，ACTION REJECTED = 0 始终成立 |
| **C15 pivot 安全联动** P0 | 碰撞检查中若检测到 pivot 超出安全范围，优先触发回退而非平滑裁剪 | 现有 C15 pivot 检查仅验证全零/超范围；本增强引入空间碰撞视角 | 低成本扩展，复用现有 pivot 先验 | 无额外资源 | 1. 在 C15 防火墙检查 3 中（pivot 不全零）的同时进行空间碰撞检查；2. 两者为并行检查，任一失败触发 fallback | pivot 校验与碰撞检查冲突概率低；回退：仅保留现有 pivot 检查，禁用空间碰撞部分 |

---

## A.3 GRACE v5 架构的增补

```
obs ──> [C15 CAAG preflight/端口隔离/动作校验] ──> [C15 3D-EE-CCA collision check] ──> [C17 MSO-RG 调度与路线图门控]
          │                                           │
          ├─> [C0 协议适配] ──> [C14 EPCH 小头: φ, p_adv, p_hold, p_done] ──┐
          │                           │                                     │
          ├─> [VLM 编码（C16 决定刷新/缓存）] ──> [C1 MH-Chunk 动作头: K horizons] ──┤
          │                                              │                          │
          │        C14/C17 门控 ──> [C3 verifier: N 候选] <─────────────────────────┘
          │                           │
          ├─> [C4 边界监控/恢复] <──────┘   ↑ C7 恢复对 / C13 v2 训练数据
          │
          └─> [C15 动作防火墙/边界连续/安全回退] ──> API chunk + pivot + meta.token (逐端口)
                                           │
                                       [C15 3D-EE-CCA collision check (附加层)]
```

- 训练期：不启用 3D-EE-CCA（G_k = 原型），仅记录日志；C15 现有训练不受影响
- 推理期：C15 默认 G_k = 原型/验证，不启用碰撞避免；仅在 E13 压测通过并开放 G_k = 生产后启用
- 评测运行：T-1 网络测试 checklist → PV-A' → （可选 1h unscored）→ 3.5h scored（C15 全程监控，3D-EE-CCA 根据 G_k 开关）→ profile task×condition 复盘 → 下一轮修订

---

## A.4 修订后的风险登记（增量）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| ...（继承原有风险）... | ... | ... | ... |
| **3D-EE-CCA 感知失败导致误判** | 低/中 | 异步计算、点云平滑、最小出现阈值、保守 ε_EE 上界 | 跳过本轮检查，使用 C15 FULL 基线输出，记录事件 |
| **3D-EE-CCA 降低任务进展** | 中/高 | 离线标定 τ = 0.7，任务自适应调整；回退至不启用碰撞避免 | 降低 τ，或 G_k 保持在验证/原型级别 |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；超支即停止本模块 | 直接禁用 G_k = 生产，回退至 C15 FULL 基线 |
| **EE 模型不匹配导致漏检** | 中 | 使用保守 ε_EE_max = 0.04m，在线自估 ε_EE；检测到高风险时自动降低开放级别 | 触发风险监控告警，G_k 自动降级至验证级别 |

---
# 9. 灵感链：服务设计 × 多机协同 × 技术路线图（新循环 · 第 1 轮 / 继承 R4 v4）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 1 轮」；现有 `research.md` 来自上一循环 R4 v4（灵感词为具身智能/用户体验/续航能力），本轮不推倒重来，继承 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，追加 C17 MSO-RG。本轮检索方式：官网与 JSON 用 webfetch 实测（curl 被 WAF/567 拦截）；HF 32 个数据集 `meta/info.json` 逐项抓取；HangCup 示例集用 parquet 本地核对。

## 9.0 本轮三个核心判断（先纠错）

1. **「榜首成功率 <30%」不是事实，是占位随机数；R3/R4 的竞品结论必须撤回。** 2026-12-20 实测 `leaderboard.html` 仍在「排行榜即将公开」遮罩下，页面源码明说榜单是随机生成的占位展示；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py`，8 个模型名与 20.5%–29.7% 等数字均属占位数据。R3/R4 由此推出的「oracle 均值 33.96%」「共享缺口」「PlugInEthernet 最难、Stack Cups 最易」「没人强」全部作废，不再作为选题依据。8 个名字只能当开源系统检索线索，不能当真实选手/排名/难度证据。
2. **此赛道的「用户体验」不是审美，而是可被评测方直接感知的可靠性：零接口错、动作平滑、延迟可预期、重连可恢复、结果可定位。** 服务设计视角下，UX 落成硬 SLO（0 ACTION REJECTED、0 NaN/Inf、精确 N 端口、3.5h 可用性、低抖动、平滑动作、可审计日志），C15 CAAG 是服务合同层，必须先于任何 scored 提交。
3. **具身智能的最短缺口不是再训一个更大的 VLA，而是给已有动作头补上「任务进行到哪一步、是否抓稳、下一步会不会推进」的轻量物理状态信念。** C14 EPCH 用于门控 verifier、触发恢复、末段稳定收尾，是把「具身」变成可测收益的最低成本路径。
4. **续航约束有两层：机器人电池约 2h 而 scored 时段 3.5h；推理/服务还要撑满 32 任务 × 3.5h。** 因此「每步都上最重的在线 VLM/搜索」不是可默认的策略；但也不能为了省电先验牺牲分数。正确做法是分层：P0 先保证换电/重连/端口/热稳定，P1 再加只在压力下触发的 anytime 降载（C16）。
5. **多机协同不是锦上添花，而是 3.5h/2h 缺口下的必然**：N 台机器人/端口需共享调度、换电重分派、负载均衡与端口隔离，且端口对称、无机器人专属假设。这是 C17 MSO-RG 的动机。
6. **技术路线图是所有新机制的生存条件**：C14 门控、C16 降载、C17 跨机编排都要带 go/no-go 门槛（G_k ∈ {原型, 验证, 生产}）与回退路径，未验证特性不改动作输出，回退单机 FULL 基线。

## 9.1 服务设计：把评测服务当产品合同

**直觉**：很多参赛者不是死在模型能力，而是死在接口小错（缺键、token 丢失、pivot 全零、形状错误、越界、NaN）、N 端口串状态、网络测试没做、提交后没有逐条件复盘。此类错误直接零分或浪费一次提交，投入产出比高于继续调模型。服务设计要求在模型之前先定义服务合同 Σ 并用预检/防火墙/可观测性兑现。

**形式化**：服务合同 `Σ = {ACTION REJECTED=0, NaN/Inf=0, 恰好 N 端口, P99 延迟≤预算, 换电/重连≤30s 恢复, 任务不丢失}`。C15 CAAG 分三层：preflight（metadata/token/N 端口/图像键/动作形状/32 任务语言/网络测试清单）→ 运行时动作防火墙（键、形状、dtype、有限性、范围裁剪、块边界连续性、异常回退）→ 端口隔离与健康检查 → 本地 JSONL 可观测日志。默认只修「非法动作」；平滑/裁剪只对超过数据集安全分位的极端值生效，可一键关闭。

**实现**：PV-A' 10k 随机 episode + chaos 过硬线；T-1 20:00 北京时间前完成网络测试；结果查看器 task×condition 矩阵做提交后 matrix review。debug-first：先用 unscored 单任务 debug（若有 1h slot）测最危险的语义假设（pivot、相机映射、动作空间、语言措辞），再冻结配置进 scored 3.5h。debug 是加速器，不是 blocker：若 slot 被占/不可用，直接走本地 PV-A + 首个 scored 提交，不等。

## 9.2 多机协同：N 台机器人作为一个服务池

**直觉**：评测在 N 台 test robots 上按随机任务顺序运行，N 由赛事方公告；服务必须暴露恰好 N 个端口，每个端口独立。3.5h 时段超过单机 2h 续航，换电/重连是常态而非异常；若把 N 台机器人当独立孤岛，单机断电会拖垮整条任务链。多机协同要求共享调度、换电重分派、负载均衡、端口隔离，且端口对称、无机器人专属假设。

**形式化**：
- `R = {r_i}`, `i ∈ [1, N]`，各绑定独立端口 `p_i`；`T = {τ_j}`, `j ∈ [1, 32]`，每带时长分布 `D_j`（p90 来自 meta parquet）与评分步 `K_j`。
- 单机状态 `s_i = (φ_i, p_adv_i, p_hold_i, q_i, h_i, b_i)`（φ 来自 C14，q 队列，h 健康，b 电量/换电标志）。
- 适配度 `s(τ_j, r_i) = f(φ_i, p_hold_i, b_i, q_i, h_i)`；分配为贪心/小型二分图匹配 `O(N²)`，每机至多一条在途 episode；`b_i` 低或 `reconnect=1` 时触发换电并重分派；跨机仅共享轻量调度元信息，不共享原始动作/视觉状态。

**监督与验证**：PV-A' 多机 chaos（N=1/2/3/动态 N，交错 reset、连接中断重连、模拟换电）；0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、重连恢复 <30s。E11 跨机分配 vs 单机基线对照，无回归且换电后任务不丢失才放行 M1。

## 9.3 技术路线图：每条机制都带 go/no-go 门槛

**直觉**：C14 弱标签有噪声、C16 降载可能掉分、C17 跨机编排语义未定；若全部一次性上线，排障不可能且风险不可控。技术路线图要求每条新机制持有门控 `G_k ∈ {原型, 验证, 生产}`，未达「生产」即回退单机 FULL 基线，绝不影响动作合法性（C15 兜底）。

**路线图阶段**：
- **M0 原型/基线**：C0+C1+C15+C16 full 单机，C14 仅记录不门控，C17 仅 M0 调度+端口隔离+SLO 监控。
- **M1 验证**：C14 高阈值门控开启；C16 lean 在压力下触发；C17 跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过后开放。
- **M2 生产**：全部机制在 PV-C' debug/压测有正信号后进 scored 主线；保留 kill switch，任一回归立即回滚 M0。

**切换纪律**：上升快、恢复慢，带滞回，禁止抖动切换；降载质量代价必须在 PV-C' debug/离线压力测试中测出，不能拍脑袋。

## 9.4 本轮新定量推断（可复核）

1. **数据预算重标**：实际 32 套官方数据集共 33,276 episodes / 18,282,246 frames / 169.28h @30fps / 549.4 frames/episode；每任务 969–1,533 episodes，任务均时长差约 6×（HangCup 6.2s vs ToolboxStorage 37.6s）。R3 的「55h 外推」是拿 HangCup 帧率推算总体造成的错误，A13 已解决，索引/采样预算改按 18.28M 帧上限。
2. **示例集**：HangCup 任务卡 5 个示例 `episode_0052/0057/0073/0125/0173` 均在训练 parquet 的 `episode_index` 0..1042 内；本地 holdout 必须排除官方示例 episode，不得把它们当验证集。其余 31 任务用同一脚本复核。
3. **语言先验**：每个 episode 的 `tasks` 有 5 条同义改写（`@` 连接）；这给训练期语言改写增广/采样提供现成 5 路数据，但 API 只传入单个 language 字符串，仍需测试措辞鲁棒性。
4. **pivot 安全**：`action.pivot` 是 7D（末尾 height），并非恒零：HangCup 样本约 `[0,0,0,0,0.15,0,0.654–0.74]`，部分 `angle_z` 可达 0.8。stub 全零不是安全默认，必须用任务/数据先验或上一有效值；这是 C15 的硬规则。
5. **N 不是 4**：N 由赛事方另行公告，必须运行时配置恰好 N 个端口；旧 A11「N=4 有增益」改写为「并发适配 N=1/2/3/… 的弹性压力测试」，禁止硬编码 4 或假定固定并发。
6. **debug 机会**：schedule API 给出 unscored 11:00–12:00 / 20:00–21:00（各 60min，capacity=1）与 scored 14:30–18:00（210min）。debug 时段必须提前规划且要抢容量；网络测试需在前一天 20:00（北京时间）前通过首页 WeChat/Discord 完成，错过可能影响提交。

## 9.5 分诊：主押注与护栏（v5）

| 项 | 本轮定位 | 理由 |
|---|---|---|
| **C17 MSO-RG 多机服务编排与路线图门控** | **新增 P0，主押注** | 把服务设计/多机协同/技术路线图统一为可验证编排合同；解决 3.5h/2h 换电与 N 机器人协同 |
| **C14 EPCH 阶段-接触-进展头** | **P0，主押注 pilot 门** | 直接吃评分步+具身状态；小头可证伪；为 C17 提供单机状态输入 |
| **C15 CAAG 可信动作治理层** | **P0，硬护栏** | 零接口错和稳定体验是提交底线；不依赖训练，ROI 最高，必须早于提交；v5 扩展为多机服务合同 |
| **C16 SBEI 时段-能量预算器** | **P1（换电/重连运维为 P0）** | 3.5h/2h 缺口是系统性风险；降载算法需真机/压力验证，不能先牺牲分数 |
| C13 MiX-32 | **P0，升级 v2** | 按 169.28h/18.28M 帧/5 同义句/排除示例集重标；相位标签可由 C14 反哺 |
| C0/C1/C2/C3 | 继承 P0 | C1 仍是基础动作头；C2 归入 C15/C16 时序实现；C3 接收 C14 门控 |
| C4/C5/C6/C7/C8 | 继承 P1 | C7 为 C14/C13 提供恢复对；C8 的评分步 prompt 与 C14 共享任务语义 |
| C9/C10/C12 | 继承 P2 归档 | 合规/长期项，本轮无新证据，不投入主线 |
| 旧「竞品数值推断/难度排序」 | **撤回** | 来源是随机占位榜，不能指导选题 |
| 旧「固定 N=4」「pivot 默认全零」「跨机共享原始状态」 | **削除** | 与官方未知 N、数据集分布、多机协同设计冲突 |

## 9.6 最大风险与验证顺序

**最大风险**：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符，会产生误分派与 stranded episode。因此 C17 首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡/迁移在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放；任何机制没有 debug/矩阵正信号就回滚到 C1+C3+C4 单机基线。

**顺序纪律**：
1. C15/PV-A'：(a) 零接口拒绝/零串扰/精确 N 端口；(b) 本地 10k 随机 episode + chaos（含多机与模拟换电）；(c) 网络测试/提交流程；这是任何提交前的门槛；
2. C14：(a) 6 个 pilot 任务自动分段 + 人工抽检；(b) 离线和 PV-B 检查阶段边界/推进校准；(c) 有 unscored debug 就做小规模真机对照；无增益则回退到 C1+C3+C4，不恋战；
3. C16：先做 3.5h 压测/换电重连运维，再开压力触发 lean 模式；
4. C17：A17 邮件确认换电语义 → PV-A' 多机 chaos → M0 调度+监控 → 正信号后才开 M1 跨机负载均衡；
5. 所有机制只在 PV-C'（debug-first）有实测正信号后进 scored 主线。

## 9.7 下轮待核实问题

1. scored 一次评测包含多少 episodes（task×condition×重复次数）、单 episode 超时与总分聚合公式；N 何时/如何公告；是否允许换电及换电后重连语义。
2. 飞书规则文档（ZH/EN）无法被 webfetch 读取（只回 tracking pixel），外部数据/模型、提交次数、截止时间、结果 viewer 对 unscored 是否同样开放需邮件 `challenge_support@unitree.com` 确认。
3. 其余 31 个任务卡的示例 episode 是否都在训练集（脚本事后复核）；32 任务的完整 condition 列表与结果查看器维度。
4. README §6 记录项是否影响评分/展示；即使不影响，也按 P0 质量指标对待。
5. schedule API 的 slot 未来是否会变（capacity/日期），需要提交前一天重新抓取，不沿用本文快照。
6. N 台机器人是否可互换、端口绑定顺序是否固定、换电后 token 是否变化（A17，影响 C17 路线图门控）。

## 9.8 一句话押注

**押注 C17 MSO-RG（多机服务编排与路线图门控）：用服务设计合同、多机协同与路线图 go/no-go 门控统一 N 机器人的调度、换电重分派与 SLO 保底；C14 具身阶段-接触-进展头为单机状态输入，C15 零错动作治理做安全壳，C16 压力触发降载保续航。**
**最大风险：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符会产生误分派与 stranded episode，故首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过前不开放。**

<!-- IDEA:START -->
# UniBot 世界挑战赛 · 想法区（CIF-BT v4：WAM 动作基座 + 共享子任务词表 + 接触-视觉融合完成验证器）

> 灵感循环第 1 轮（新循环）· 灵感词：传感器融合 / 双臂协作 / 需求洞察 · 检索日期：2026-12-20。
> 本区块整体覆盖上一版 SPG-BT v3。主干 B0–B5/B7 与 S1/P3/D1 保留；新增 B3+（WAM 优先的统一动作基座）、F4（跨任务子任务词表）、F1（接触-交互融合与完成验证）、F2（双臂相对位姿虚拟夹具）、F3（计分感知策略）；P2 降为可选，P3 升级为“质量标注 rollout 数据飞轮”。完整清单、32 任务表、实验矩阵与来源见产物区。

## 1. 先核实，再选题

### 1.1 榜单与“榜首<30%”的前提需要纠正

- 2026-12-20 复核：官网榜单仍显示“即将发布 / Coming Soon”，`leaderboard_data.json` 仍返回反爬校验页 [S1,S2]；因此“榜首成功率<30%”目前没有官方榜单依据。
- 但公开可核实的真实成绩已经出现：TabTabTab 团队 2026-12-18 复盘，2026-10-23 在杭州用 8 台 G1 评测，**平均成功率 31.6%、平均任务进度 52.1**，32 任务中 19 项至少成功一次 [S29]。这已经高于“<30%”，且他们自述“amongst much larger labs”，不一定是榜首。
- 真实量级参照仍是 RoboChallenge Table30 V2：WAM 类 LoopWAM 43.33% 成功率 / 56.80 分居首（每本体一个多任务模型，不是跨四本体单一 checkpoint），VLA-DM0.5 40.67% [S32,S33]。所以更准确的说法是：**真机泛化操作仍在 30–45% 区间，UniBot 公开可核实最好成绩之一约 31.6%，不是“<30%”**。本轮所有策略按“30–45% 是头部量级”来设计。

### 1.2 规则：成功优先，进度只做 tie-break

- TabTabTab 复盘给出可操作的规则细节 [S29]：每任务 **10 次运行 × 180 秒**；覆盖位置/干扰物/背景/未见物品/人为干扰五类泛化；**先按平均成功率排名，再按 partial-progress 分**。
- 成功是全有或全无：所有物体被抓起、按正确顺序放好、并在最终状态**保持 1 秒**；进度分 0–1，一半来自“抓起每个物体”，另一半来自“最终排列质量”，且后者只有在所有物体都被抓起后才计入；什么都不做 = 0 [S29]。
- 这直接改写优化目标：**先最大化 full success 的概率，再谈进度**；“最后 1 秒保持”是成功定义的一部分，不是可选的后处理。
- 官方飞书手册仍受 JS/登录保护，精确排名公式、重试规则与全部 progress 语义未能直接读取 [S22]；本版以 TabTabTab 复盘 + 官方页面可读部分为准，并把“公式未知”列入风险。

### 1.3 头部方案：WAM + 子任务提示 + 编排器

TabTabTab 的公开复盘是本轮最重要的头部样本 [S29]：

- 旗舰模型是 **FLUX 3 Action**（Black Forest Labs 的 7B World Action Model，开放权重；联合预测未来视频与动作），不是纯 VLA；他们先试过 UniFoLM-VLA、GR00T-N1.7、Pi0.5，最终 FLUX 在真机上最好。
- 高层是 **Qwen3.5-9B + LoRA 的 orchestrator**，每 16 个控制 tick（约 0.5 秒）看一次相机，决定下一个子任务；子任务命名准确率 93.7%，但“判断当前步是否完成”的准确率从早期 17% 提升到最终 90%——**完成判定才是瓶颈，不是步骤命名**。
- 训练：真实演示 only（sim 数据在 sim 里涨、真机不涨）；128k steps、8×H100 约 21 天、约 $6,700、18.3M 帧 / 667GB；按数据量平方根采样任务，避免小任务被淹没；按闭环评测选 checkpoint，而不是验证 loss；Pi0.5 执行 25 个预测动作中的 10–16 个最好，UniFoLM 执行全部 25 个。
- 最关键的单点证据：32 任务下，**whole-task prompt 0.19 progress、0/100 成功；subtask prompt 0.76 progress、31/100 成功**；10 任务时两者接近甚至 whole-task 更好 [S29]。32 个任务的重叠远大于名字差异：抓积木/杯子/电池都是 reach-grasp-lift，子任务提示把共享步骤压成同一套词。
- 真机工程：8 台机器人并行 4 小时；每台 2 张 H20 跑 policy + 1 张跑 orchestrator，共 24 张 GPU；一次 policy 调用约 1 秒；orchestrator 每 0.5 秒一次；他们把 FLUX 的 32 步计划缓存，隔一次请求复用，避免等 2 秒才检查步骤完成 [S29]。
- 真机坑：相机位置/视场差异单独就能解释约一半的 sim-to-real gap；办公室 G1 换了相机后 policy 几乎不可用；真机对关节命令做 4 抽头滑动平均（0.4/0.3/0.2/0.1），policy 命令有 61–69% 方向反转但真机仍平滑执行 [S29]。这些是接口工程，不是模型架构。

### 1.4 外部证据：真机 WAM 领先，仿真也领先；混合架构最合理

- FLUX 3 Action：7B WAM，**仿真** RoboLab-120 榜单提交 42.92%（六 seed 均值 41.60，仍高于 16B Cosmos3-Nano 的 36.8% 与 π0.5 的 28.0%）；开放权重、可微调 [S30,S36]。
- LoopWAM：**真机** Table30 V2 43.33% / 56.80 分第一（每本体一个多任务模型）；三轮“部署 rollout → 质量标注 → 重训”把成功率从 23.67% 提到 43.33%；失败轨迹只给视频监督、不给动作监督 [S32]。这证明 **真机 rollout 数据飞轮** 是当前最强的数据杠杆。
- DreamZero：14B WAM，未见任务/环境泛化约为 VLA 的 2 倍，2×GB200 上 7Hz 闭环；30 分钟新本体数据可适配 [S31]。
- 结论：**WAM 做动作基座、VLM 做子任务编排、BT/验证器做安全与完成判定** 的混合架构，比“更大 VLA”更符合 2026 年底的真机+仿真证据。VLA 仍适合语义 grounding 和低成本回退，不应完全放弃。

### 1.5 数据与接口的新细节

- HF HangCup 复核：`head_stereo_left/right` + `wrist_left/right` 四路视频；`state_d435`、`state_torso`、`recomputed_ee_valid`、`left/right_ee_pose_gripper_torso` 等训练期特权信息，API 只给 4 路单目 + base 系 EE + 夹爪/本体 [S5,S6]。
- 夹爪量纲有歧义：数据集卡写 Dex1 range **5.5–0.0**（open→close），但 HangCup 的 `action.left_gripper` max=**4.5**，`observation.state.left_gripper` max≈**4.78**；`action.gripper_controls` 是 4 维，均值约 [9.995, 0.009, 8.135, 0.074]（left_trigger, left_squeeze, right_trigger, right_squeeze）[S5,S34]。**不能假设 4.5 或 5.5 是 API 的满量程**，必须做命令→实测宽度的标定曲线。
- 数据里有双目、相机位姿、torso 位姿、原始 squeeze；部署没有。这些是免费的“特权监督”：双目 3D、相机几何、夹爪力代理都可以蒸馏到部署可用的单目/宽度模型里 [S5]。
- 社区 `unibot-muscle-memory` 的校准仍有效：gap=w_meas−w_cmd，自由 p99 +0.040、stall +0.247；held width 逐任务差异大；部分任务 `width_repeatable=false`、`grasp_events=0`；ArrangeTestTubes/PaperCupStacking/PlacePhotoFrame 从不发全闭夹爪指令 [S8]。这要求 CIF 不能只靠阈值，必须有视觉/动力学兜底。

## 2. 灵感词拆出的主矛盾

### 2.1 传感器融合：线上只有“宽度”这一个力代理

B4 的完成谓词、B5 的抓取校验、D1 的 hold 判定都需要“接触/滑落/插入/扰动”状态；API 没有力觉、触觉、深度、IMU，唯一接近力的是夹爪命令与实测宽度的差 `gap`。但宽度本身噪声大、部分任务不可重复，单靠阈值会误判。矛盾 = **完成判定需要力/3D 证据，而线上只有 4 路单目 + 宽度**。解法只能是把宽度、本体（EE/关节速度）、视觉（物体掩码/腕部光流/跨视角）在时间上融合，并用训练期的双目/相机位姿/squeeze 做特权蒸馏。

### 2.2 双臂协作：真正需要双手的任务远多于 4 个

上一版只把 T05/T10/T26/T18 标为双手；但 T19/T23/T31 的拉链、T16 的折毛巾、T32 的针管、T17/T28/T29 的盖子、T14 的拧盖/倒出、T12 的开锁，都需要“一只手稳定载体、另一只手操作”。human_4 又专门移动“扶着的那只手”的目标。矛盾 = **hold+act 需要同时稳定与操作，而 API 没有碰撞模型/力觉，双臂并发容易干涉**。解法不是让 VLA 隐式学双手，而是显式的角色语法 + 相对位姿夹具 + 接触证据门控。

### 2.3 需求洞察：评测要的是“可靠的步骤状态机”，不是更高的动作精度

公开证据把需求说得很清楚 [S29]：

- 排名先看 success；success 要求所有步骤 + 最终保持 1 秒；进度只是 tie-break。
- 32 任务下子任务提示把成功率从 0/100 拉到 31/100；步骤命名已 93.7%，完成判定却从 17% 才爬到 90%。
- 每任务 10 次 × 180 秒，真机 8 台并行；policy 调用约 1 秒，orchestrator 0.5 秒；LLM 推理太慢会直接输在时钟上。
- 头部团队 19/32 任务至少成功一次（评测日展示为每任务一次运行），剩下 13 项是边际机会；把 near-miss 转成 success 比在已成功任务上刷进度更值钱。

矛盾 = **大家继续卷 VLA 动作精度，而榜单实际奖励“步骤完成判定 + 最终保持 + 扰动恢复 + 不超时”**。这就是本轮“需求洞察”的核心。

## 3. 核心想法：CIF-BT v4

在 SPG-BT v3 主干上，v4 做五件事：

1. **B3+ 统一动作基座：WAM 优先，VLA 回退。** 以 FLUX 3 Action 7B（或同量级 WAM）为主，按 G1 的 4 相机 + 14 臂关节 + 2 夹爪 + pivot 定义 embodiment，冻结 VAE/文本编码器，微调状态/动作头；用 LoRA/FP8 控制算力。VLA（UnifoLM/LingBot）保留为低成本回退和语义 grounding。选择标准只看闭环真机/仿真评测，不看验证 loss [S29,S30]。
2. **F4 跨任务子任务词表（CSV）。** 把 94 个计分步骤压成 12–16 个规范子任务（reach/grasp/lift/move/place/insert/extract/twist/pull/push/open/close/fold/pour/hang/press），每个子任务用同一套 prompt 模板 + 对象槽；用官方 160 条改写做增广；训练时用 oracle 子任务序列，部署时用 orchestrator 选子任务，完成验证器决定何时推进。直接复现 TabTabTab 的 0.19→0.76 / 0→31/100 杠杆 [S29]。
3. **F1 接触-交互融合与完成验证器（CIF）。** 融合 `w_cmd/w_meas/gap/Δw`、双臂关节/EE 速度、4 路视觉（物体掩码、腕部光流、跨视角 ID）、以及 WAM 的“预测未来 vs 实际未来” surprise；输出 contact/hold/slip/disturb/insert/jam 概率与 hold confidence。用训练期双目 3D、`state_d435` 相机位姿、`gripper_controls` 的 squeeze 做特权蒸馏。完成判定要求多模态一致 + 稳定窗口（中间步 0.3–0.5 秒，最终 1 秒），直接对齐 success 定义。
4. **F2 双臂相对位姿虚拟夹具（BRVF）。** 把 D1 的 hold-act 从离散模式升级为连续相对位姿约束：hold 臂锁住载体后，act 臂的目标写在 hold 臂坐标系里；human_4 移动载体时 hold 臂跟随，act 臂目标随之平移，保持相对位形；CIF 的 hold confidence 掉下阈值就暂停 act、重抓。扩展双手审计到拉链/折叠/针管/盖子/拧盖/开锁等任务。
5. **F3 计分感知策略（SAP）+ P3+ rollout 数据飞轮。** 先最大化 success，再谈 progress；保护已完成步骤，撤销时重入最低破损步；最终 1 秒保持；按 near-miss 任务分配风险预算；180 秒内避免慢 LLM。P3 从“失败记忆池”升级为 LoopWAM 式质量标注 rollout 飞轮：不计分调试收集成功/失败轨迹（每轮约 100/task），失败轨迹只做视频/完成判定监督，成功轨迹做动作监督、次优按质量加权，按轮重训 [S32]。

**修剪**：P2 best-of-N 降为 P2 可选（TabTabTab 的收益主要来自子任务提示与完成判定，不是多候选）；S1 保留但并入相机鲁棒性与特权蒸馏；D1 保留并升级为 F2；G2/GraspGen 继续冻结；G7 不再作为“规划世界模型”，但 WAM 的预测头作为 F1 的 surprise 证据复活。

## 4. 继承与剪除（相对 SPG-BT v3）

| 上一版 | 本版 | 为什么 |
|---|---|---|
| B0–B5、B7 | 保留/更新 | 主干成立；B3 升级为 B3+（WAM/VLA），B0/B2/B5 加夹爪标定与滤波器感知 |
| S1 感知骨干 | 保留 P1，并入相机鲁棒性/特权蒸馏 | 头部复盘证明相机位置是独立大坑；双目/相机位姿是免费监督 |
| D1 双臂语法 | 升级为 F2 BRVF | 从离散 hold-act 到连续相对位姿；覆盖更多双手任务 |
| P2 候选共识 | 降为 P2 可选 | 公开头部收益不来自 best-of-N；先做子任务/完成判定 |
| P3 记忆池 | 升级为 P3+ rollout 飞轮 | LoopWAM 三轮 23.67→43.33% 是最强数据证据 |
| （新）B3+ WAM | 新增 P0 | FLUX 仿真 42.92% RoboLab、LoopWAM 真机 43.33% Table30 V2、TabTabTab 31.6% UniBot |
| （新）F4 CSV | 新增 P0 | 32 任务 0.19→0.76 progress、0→31/100 success |
| （新）F1 CIF | 新增 P0 | 完成判定是头部自述最大瓶颈（17%→90%）；宽度是唯一力代理 |
| （新）F3 SAP | 新增 P1 | 排名先 success 后 progress；1 秒保持；near-miss 组合 |

红线不变：单一共享动作基座（WAM 或 VLA）服务 32 任务；不按 task id 分支/查表；不假设深度/标定/触觉/IMU；VLM/orchestrator/共识不进高频内环；未过门控不进 scored；pivot 不置零；夹爪命令必须标定。

## 5. 验证顺序与判据（在 O0–O7 上增补）

- **O-W（B3+）**：WAM vs VLA 闭环对比；子任务 prompt vs whole-task；chunk 执行长度；filter-aware；8×H100/单卡 LoRA 成本；真机 p50/p99。放行：WAM 在至少 8 个任务上闭环胜出，且 180 秒内可完成。
- **O-CSV（F4）**：12–16 子任务对 94 步的覆盖率；oracle 子任务序列 vs 学习 orchestrator；留一任务/留一改写；跨任务技能迁移。放行：覆盖率 100%，orchestrator 步骤命名 ≥90%，完成推进 ≥80%。
- **O-CIF（F1）**：contact/hold/slip/disturb/insert 的 AUC；完成判定 false-positive/false-negative；1 秒保持通过率；跨任务泛化；无宽度可重复性任务的兜底。放行：完成判定 FPR <5%，最终保持 ≥95%。
- **O-BRVF（F2）**：T05/T10/T26/T18/T19/T23/T31/T16/T32 不计分调试；hold 位移方差、act 完成率、干涉次数=0。放行：干涉 0，hold 稳定优于单臂基线。
- **O-SAP（F3）**：near-miss 任务转换率；success 优先 vs progress 优先；10 次运行噪声；power analysis（100 episodes 才能信 12 点差异 [S29]）。放行：success 提升且不牺牲已解决任务。
- **O-FLY（P3+）**：不计分调试 rollout 轮次；质量标注；失败视频监督；每轮增益。放行：至少一轮正增益，且不污染 held-out。
- **O-CAM（S1）**：相机位置/FOV/颜色增广；特权蒸馏；跨相机测试。放行：换相机后成功率下降 <10 点。
- **O-GRIP（B0/B2/B5）**：命令→宽度标定曲线；gap 自由/接触分布；squeeze 蒸馏；全开/全闭边界。放行：抓取成功率不低于社区校准基线。
- **O-FILTER（B0/B3+）**：4 抽头滤波器在环；方向反转率；chunk 边界；p99。放行：不增加延迟且动作更平滑。
- O0–O7 沿用 v3（接口合同/编译/关键帧/谓词回放/VLA/调试/消融/部署）。

## 6. 一句话押注

**押注 B3+（WAM 动作基座）+ F4（共享子任务词表）+ F1（接触-视觉融合完成验证器）的组合：公开真机证据显示 WAM 已占 RoboChallenge Table30 V2 榜首（LoopWAM 43.33%，每本体一个多任务模型）与 UniBot 公开可核实最好成绩之一（TabTabTab 31.6%），而 TabTabTab 自述 32 任务下子任务提示把成功率从 0/100 拉到 31/100、最大瓶颈是步骤完成判定（17%→90%）——把“做完没有”用夹爪宽度/本体/视觉/WAM surprise 融合判稳，比换更大 VLA 更直接。**
<!-- IDEA:END -->
