# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 5 轮（新循环第 1 轮，承接第 4 轮；灵感词：灵巧手 / 激光雷达 / 预测性维护）

**本轮定位**：第 4 轮 `SIM-INTERACT-PVS-EJD` 把伦理三态、关节空间、扩散策略、操作员确认和在线 SSL 叠成了很重的在线系统；但 UniBot 的真实接口只给 RGB、本体感知和语言，没有触觉/深度/力矩/操作员通道，且评测按 180 秒真机墙钟时间计。继续堆门控会让策略更慢、更脆。本轮做减法：保留第 4 轮的「分层计划 + 安全兜底 + 离线评测」骨架，删去 API 无法兑现的在线组件，把三个灵感词落成三个可验证模块——**DexContact（接触感知夹爪技能层）**、**GeoLiDAR（伪几何通道）**、**HealthGuard（预测性维护）**，合称 **DGM-VLA（Dexterous–Geometric–Maintenance VLA）**。

## 0. 先看事实，再谈方案

- **F1 赛制**：UniBot-V1 共 32 个桌面操作任务，约 32,000 条 demonstrations / 169 小时；仅设多任务通才模型赛道，单模型完成全部任务；每任务 10 次运行、每次 180 秒；5 类泛化（位置、干扰物、背景、未见物品、人为干扰）各 2 次；按平均成功率排序，其次平均步骤分。[S1][S2]
- **F2 接口**：策略只实现 `metadata`、`get_action(obs)`、`reset()`；`control_space` 为 `joint` 或 `ee`（互斥）；观测仅含 4 路 RGB 640×480（左右高位 + 左右腕部）、双臂关节 7+7、EE 位姿 6+6、夹爪开合 1+1、`lower_body` 15、语言指令；动作是位置目标 + 夹爪目标 + pivot，**无深度、LiDAR、触觉、力矩、奖励/成功信号，也没有操作员 TTS 通道**。[S2]
- **F3 数据**：33,276 episodes、169 小时、18.3M 帧、4 视角、30fps、LeRobot v3、Apache 2.0，按任务分仓库，约 2–11 小时/任务。[S3]
- **F4 公开榜单快照**：`leaderboard_data.json` 中 MolmoAct2 29.7%、WALL-OSS-0.5 28.5%、DreamZero 27.9%、Spirit-v1.5 25.9%、DM0 23.5%、PI-0.5 22.8%、GigaBrain-0 22.6%、GR00T N1.5 20.5%；但官方页面显示「即将发布」，HTML 注释称该榜单为随机生成占位，**只能当参考分布，不能当官方结论**。[S4]
- **F5 最强公开实践**：TabTabTab 2026-10-23 评测取得 **31.6% 成功率 / 52.1 进度分**；用 FLUX WAM + Qwen3.5-9B LoRA orchestrator，真实演示训练，子任务提示词在 32 任务训练设置下，ColorArrangement 仿真基准从 0/100 提升到 31/100；orchestrator 每 16 tick（约 0.5 秒）运行一次，步骤选择 93.7%，完成检测从 17% 提升到 90%；FLUX 一次规划 32 步，服务端只下发 16 步，隔次命中缓存；8 机器人、24 张 H20、单次策略调用约 1 秒；曾出现夹爪不跟随指令的硬件故障。[S5]
- **F6 硬件事实**：挑战赛使用 G1 + Dex1-1 二指平行夹爪（1D 开合）；G1 可选 Dex3-1 7DOF 力控灵巧手、Dex5 20DOF 灵巧手以及 3D LiDAR（如 Livox MID-360）和深度相机，**但这些都不在挑战 API 的观测/动作空间里**。[S6]
- **F7 评测噪声**：TabTabTab 测得同一 checkpoint 在同一场景的成败翻转率约 17%；20 episodes 的随机波动可达 ±15pp，100 episodes 才能以 80% power 检测约 11.5–12pp 的真实差异；开环视觉指标不能预测闭环成功。[S5]
- **F8 真机差异**：真机对命令有 0.4/0.3/0.2/0.1 四抽头平滑，位置增益远低于仿真；相机 FOV 不匹配会使策略几乎不可用；仿真数据混入训练在仿真中涨到约 80%，但未迁移到真机。[S5]

## 1. 问题重述：三个瓶颈，而不是一个

1. **长时程与完成判断**：32 个任务共享大量「伸手—抓取—抬起—放置」子技能，但整任务提示在 32 任务下几乎失效；更难的是判断「当前子任务是否完成」，否则机器人会在已完成姿态上停超过一分钟（TabTabTab 早期完成检测仅 17%）。
2. **接触与几何不可观测**：挑战赛只给 RGB + 本体 + 1D 夹爪开合。钥匙开锁、网线插入、注射器推液、拉拉链、折毛巾都依赖接触/滑移/相对位姿，但 API 没有触觉、深度或力。需要从「夹爪指令 vs 实际开合」「腕相机」「双目几何」中恢复代理信号。
3. **没有失败信号，也没有第二次机会**：评测不返回 reward/success，180 秒内失败往往不可逆；17% 的场景翻转率又让离线小改进难以验证。需要在线预测失败、尽早恢复，以及严格的离线/闭环评测协议。

第 4 轮的教训：**不要把「感知不到」做成「在线学习一个 critic」；不要把「不能控制」做成「再加一道门控」**。在线梯度更新、操作员确认、真实 LiDAR/触觉、力矩/阻尼控制都不在 UniBot API 契约内，应降级为离线或删除。

## 2. 三个灵感词的翻译

### 2.1 灵巧手 → DexContact：没有灵巧手，也能做接触感知

- **不能做**：不能控制 Dex3-1 的 7 个手指，也不能读取指尖触觉阵列；API 只给 `action.left_gripper` / `action.right_gripper` 的 1D 目标和 `observation.state.*_gripper` 的 1D 实际开合。
- **能做**：把夹爪当成一个「接触传感器」。定义夹爪跟随残差 $r_g = g_{cmd} - g_{obs}$、残差变化率 $\dot r_g$、腕相机中物体相对夹爪的位移/尺度变化，以及夹爪闭合后本体速度变化，联合判断 **free / approaching / contact / slipping / holding / stuck** 状态。用状态机约束抓取、抬起、运输、释放、重抓和双手交接，而不是让单帧策略自由发挥。
- **为什么是「灵巧」**：挑战赛的 32 个任务需要钥匙旋转、插头对准、注射器推拉、拉链、折布等接触丰富行为；在只有 1D 夹爪时，灵巧性主要体现在**接触时序、抓取分类、重抓与双手协同**，不是手指自由度。
- **可选增强**：用 Dex3-1/Dex5 的离线数据预训练一个「手部无关接触潜变量」，再投影到 Dex1-1；如果拿不到数据或时间不够，直接删除，不影响主闭环。

### 2.2 激光雷达 → GeoLiDAR：用双目/伪深度补几何

- **不能做**：API 不提供 LiDAR 点云、深度图、相机内参/外参，也不能主动控制云台；真实 G1 上的 Livox MID-360 与深度相机只说明硬件存在，不代表评测会下发。
- **能做**：左右高位相机 `cam_left_high` / `cam_right_high` 构成一个可校正的双目对；用立体匹配或单目深度基础模型生成伪深度/点云 token，再做物体级 3D 相对位姿和场景图。离线阶段可用仿真中的特权深度/LiDAR 作为教师，蒸馏到 RGB 学生；在线用几何一致性检查背景、干扰物、未见物体和人体侵入。
- **关键限制**：没有官方标定，必须从数据估计内参/外参或用自监督深度；伪深度不能当真实测量使用，只能作为**相对几何与一致性证据**。腕相机可在抓取前做短时主动扫描（小幅腕部位移）来三角化，但会增加时间预算。

### 2.3 预测性维护 → HealthGuard：维护策略，也维护机器人

- **不能做**：不能等官方维护，也没有故障标签或成功标签；不能在线更新大模型。
- **能做**：把「预测性维护」拆成四层：
  1. **离线数据健康**：对 33k episodes 做质量评分（动作平滑度、夹爪跟随残差、相机遮挡/翻转、任务进度一致性），过滤或降权坏 episode；
  2. **在线策略健康**：用本体 + 动作 chunk + 视觉预测「卡住 / 打滑 / 进度停滞 / 即将失败」，触发恢复原语；
  3. **机器人健康**：用夹爪指令-实际残差持续异常检测硬件故障（对应 TabTabTab 的右夹爪故障案例），并上报/安全停机；
  4. **服务健康**：延迟 watchdog、deadline-aware chunk 缓存/预取、超时降级，避免 1 秒级调用把 180 秒预算吃光。

## 3. DGM-VLA 最小闭环

```
每 0.5s / 每 16 control ticks：
  观测 x_t（4 RGB + 双臂/夹爪/下身本体 + language）
    -> Orchestrator：维护子任务序列 g_k，估计进度 p_k 与完成概率
    -> Base VLA/WAM：生成 action chunk（25/32 步）
    -> DexContact：用 r_g、腕相机、本体状态校正抓取/释放/重抓时序
    -> GeoLiDAR：伪深度/场景图提供相对位姿与一致性检查
    -> HealthGuard：预测失败/停滞/硬件异常，决定 continue / recover / replan / hold
    -> LatencyGuard：按 deadline 返回 16 步；命中缓存则跳过重算
执行 -> 下一观测；只在离线更新模型
```

**部署约束**：
- 基础模型用真实演示微调的多任务 VLA 或 WAM；**WAM 只在离线做数据引擎/价值 critic，不参与在线高频调用**（避免 1 秒级延迟叠加）。
- 编排器只在 episode 开始、子任务切换或 HealthGuard 报警时调用；正常路径每 0.5 秒做一次轻量进度检查，不让 LLM 每步思考。
- DexContact/GeoLiDAR 以轻量 adapter/状态机实现，目标增量延迟 <10ms；任何模块超时都退化为「使用基础策略 chunk + 安全保持」。
- 不进行在线梯度更新；所有阈值/权重来自离线回放与闭环验证。

## 4. 与第 4 轮的关系：继承、修剪、改名

| 第 4 轮组件 | 本轮决策 | 理由 |
|---|---|---|
| 分层计划/子目标 | **保留并强化** | TabTabTab 证明子任务提示在 32 任务上收益巨大 |
| 安全兜底/保守回退 | **保留** | 180 秒真机评测需要硬安全边界 |
| 离线仿真/回放评测 | **保留** | 17% 翻转率要求可重复的闭环 benchmark |
| 伦理三态 + 操作员确认 | **删除** | API 无操作员/TTS 通道；改为离线规则检查与安全 fallback |
| 关节空间力矩/阻尼控制 | **降级/删除** | API 只接受位置目标与 pivot，不暴露力矩/阻尼 |
| 在线扩散采样 + 每步 rollout | **删除在线化** | 帧预算与 1 秒调用延迟不允许；扩散/WAM 留在离线 |
| 在线 SSL 更新 | **删除** | 无奖励、无真值、真机不可回滚；离线训练即可 |
| 真实 LiDAR/触觉/灵巧手控制 | **改为代理信号** | API 不下发；用双目、夹爪残差、腕相机替代 |
| 多道在线门控 | **收缩为 3 个可观测判据** | 减少误杀与延迟，保留可解释的 continue/recover/hold |

**改名**：本轮记为第 5 轮（新循环第 1 轮），方案名 `DGM-VLA`。不是推倒第 4 轮，而是把它的「分层 + 兜底 + 离线评估」抽出来，换掉无法在 UniBot 上执行的部件。

## 5. 本轮创新点（详见产物区）

| ID | 创新点 | 灵感词 | 主要证据 | 预期收益 |
|---|---|---|---|---|
| I1 | 接口契约与离线回放测试框架 | 工程底座 | README 接口 + 17% 翻转率 | 先保证能跑、可复现，再谈模型 |
| I2 | 子任务编排 + 进度/完成检测 | 长时程 | 32 任务设置下 ColorArrangement 整任务 0/100 vs 子任务 31/100；完成检测 17%→90% | 直接提升进度分与任务完成率 |
| I3 | DexContact 夹爪接触/滑移状态机 | 灵巧手 | 夹爪故障案例、1D 夹爪反馈 | 抓取/重抓/交接更稳，减少掉物 |
| I4 | 跨本体手部无关接触先验（可选） | 灵巧手 | Dex3-1/Dex5 可选 | 为未来灵巧手迁移留接口，非主路径 |
| I5 | GeoLiDAR 双目伪深度/几何蒸馏 | 激光雷达 | 左右高位相机 + 离线特权深度 | 提升相对位姿与未见物体泛化 |
| I6 | 几何一致性泛化检查 | 激光雷达 | 5 类泛化、背景/干扰物/人体干扰 | 降低背景与干扰物导致的误动作 |
| I7 | HealthGuard-Data 离线数据健康 | 预测性维护 | 33k episodes、2–11h/任务 | 过滤坏数据，提升训练信噪比 |
| I8 | HealthGuard-Online 在线失败预测与恢复 | 预测性维护 | 无 reward、180s、夹爪故障 | 早停损、早恢复，提高成功/进度 |
| I9 | LatencyGuard deadline-aware 缓存/预取 | 预测性维护 | 1s 调用、16 步缓存、8 机器人 | 稳定 p95 延迟，避免超时 |
| I10 | Hybrid WAM-VLA 离线价值引擎 | 长时程 | FLUX WAM 成功但在线重 | 用 WAM 提升数据/critic，不拖慢在线 |

## 6. 下轮遗留

- 双目外参/内参的离线标定协议；没有官方标定时的自监督深度误差界。
- 夹爪跟随残差阈值如何按任务自适应；如何区分「滑移」与「夹爪硬件故障」。
- 32 个任务的子任务序列与完成判据如何自动生成/人工校验；没有 reward 时进度标签从何而来。
- Dex3-1/Dex5 数据可得性与跨本体潜变量是否真能迁移到 Dex1-1。
- WAM 离线价值 critic 与在线 VLA 的分布错位；如何避免 critic 过拟合仿真。
- 人体干扰场景的安全检测与恢复策略；是否需要独立于策略的硬实时 watchdog。

## 7. 本轮最大风险

**三个模块都依赖代理信号，可能一起错**：夹爪残差既可能来自接触，也可能来自硬件故障或控制器平滑；伪深度在透明/反光/细长物体（注射器、网线、钥匙）上可能失效；进度/失败预测器可能学到任务特定捷径，在 5 类泛化和人为干扰下误报，频繁触发恢复反而拖慢 180 秒预算。更糟的是，17% 的场景翻转率会让「看起来有效」的小改进只是噪声。缓解只能靠：**接口回放先验证、100-episode 闭环 benchmark、按任务分层报告、恢复动作可回滚、所有阈值保守化**，以及把 DexContact/GeoLiDAR 当作可关闭的增强而非硬依赖。

**一句话押注**：本轮最值得押注的是 **「子任务编排 + HealthGuard 进度/失败预测」**，因为它直接攻击 32 任务长时程和完成检测瓶颈，且只需现有 RGB/本体观测即可部署；DexContact 与 GeoLiDAR 作为低成本增强，而不是另起炉灶。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# DGM-VLA 产物区 · 第 5 轮（新循环第 1 轮，承接第 4 轮）

> 灵感词：灵巧手 / 激光雷达 / 预测性维护。方案名：**DGM-VLA**（Dexterous–Geometric–Maintenance VLA）。本产物区把第 4 轮 `SIM-INTERACT-PVS-EJD` 从「多层在线门控」收缩为「可在 UniBot 远程 API 上跑通的最小闭环」，并给出持续迭代创新点清单、实验设计与风险表。外部信息检索日期：**2026-12-21**。

## 0. 结论摘要

- **主押注**：子任务编排 + HealthGuard（进度/完成检测 + 在线失败预测 + 恢复），直接攻击 32 任务长时程和 180 秒墙钟预算；DexContact 与 GeoLiDAR 作为可关闭的轻量增强。
- **不做**：在线 LLM 每步思考、在线扩散/rollout、在线 SSL、操作员 TTS 确认、真实 LiDAR/触觉/手指控制、力矩/阻尼控制。这些要么不在 API 契约内，要么会吹爆延迟。
- **最小可交付**：一个符合 `metadata`/`get_action`/`reset` 契约的多任务策略服务，离线回放可复现，在线按 16 步 chunk 服务，带健康监测、缓存与安全回退。

## 1. 事实底座与来源

| ID | 事实 | 来源 | 可信度/备注 |
|---|---|---|---|
| F1 | 32 个桌面操作任务；约 32,000 demos / 169 小时；单模型全任务；每任务 10 次 × 180 秒；5 类泛化各 2 次；按平均成功率、再按步骤分排序；8 台机器人并行（以组委会通知为准） | [S1] 官方赛事页/规则；[S5] TabTabTab | 官方 + 独立博客互证 |
| F2 | 策略接口仅 `metadata` / `get_action(obs)` / `reset()`；`control_space` 为 `joint` 或 `ee`；观测 4 路 RGB 640×480、双臂 7+7、EE 6+6、夹爪 1+1、`lower_body` 15、语言；动作位置目标 + 夹爪 + pivot；无深度/LiDAR/触觉/力矩/奖励/操作员通道 | [S2] 提交模板 README 中文版 | 接口契约，最高可信 |
| F3 | 数据集 33,276 episodes、169 小时、18.3M 帧、4 视角、30fps、LeRobot v3、Apache 2.0；约 2–11 小时/任务 | [S3] Hugging Face 数据集 | 官方数据卡 |
| F4 | 公开榜单 JSON 快照：MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit-v1.5 25.9/34.4、DM0 23.5/31.7、PI-0.5 22.8/30.6、GigaBrain-0 22.6/29.5、GR00T N1.5 20.5/28.1（成功率/步骤分） | [S4] `leaderboard_data.json` | **官方页面显示「即将发布」，HTML 注释称该榜单为随机生成占位；仅作分布参考** |
| F5 | TabTabTab 2026-10-23 实测 31.6% 成功率 / 52.1 进度分；FLUX WAM + Qwen3.5-9B LoRA orchestrator；真实数据训练；32 任务训练设置下 ColorArrangement 整任务 0/100 vs 子任务 31/100；orchestrator 每 16 tick（约 0.5s）；步骤选择 93.7%，完成检测 17%→90%；FLUX 规划 32 步、服务端下发 16 步并缓存；8 机器人 / 24 H20 / 单次约 1s | [S5] TabTabTab 博客（2026-12-18） | 独立团队一手复盘；非官方榜单 |
| F6 | 挑战赛用 G1 + Dex1-1 1D 平行夹爪；G1 可选 Dex3-1 7DOF 力控灵巧手、Dex5 20DOF、Livox MID-360 3D LiDAR、深度相机，但均未暴露在挑战 API | [S2][S6] Unitree G1 开发者文档 | 硬件资料；需区分「硬件可选」与「API 可用」 |
| F7 | 同一 checkpoint 同场景成败翻转率约 17%；20 episodes 波动可达 ±15pp；100 episodes 才能以 80% power 检测约 11.5–12pp 差异；开环视觉指标不预测闭环成功 | [S5] | 评测噪声的定量证据 |
| F8 | 真机命令经 0.4/0.3/0.2/0.1 四抽头平滑，位置增益低；相机 FOV 不匹配会使策略几乎不可用；sim 数据混训在仿真涨到约 80% 但未迁移真机；曾出现夹爪不跟随指令的硬件故障 | [S5] | 直接支持 DexContact/HealthGuard |
| F9 | 任务示例：Unlock（抓起锁 30 分、拧钥匙 30 分、拨铁环 40 分）、SyringeWaterTransfer、PlugInEthernet、PickOutBattery、OrganizePencilCase 等属于高接触/精密/长时程难点 | [S9] 任务 `info.json` | 任务级评分步骤可支持子任务拆分 |
| F10 | 头部模型路线包含 VLA 与 WAM：DreamZero（NVIDIA，WAM）、Spirit-v1.5、UnifoLM-VLA-0、UnifoLM-WLA-1.0、GR00T N1.5、PI-0.5、MolmoAct2 等 | [S8] 模型页/仓库 | 用于判断基线与混合路线可行性 |

**来源清单**：

- [S1] UniBot World Challenge 官方站：https://unibot.unitree.com/ ；赛事页 https://unibot.unitree.com/challenges.html
- [S2] UniBot 提交模板（中文 README）：https://github.com/unitreerobotics/unibot_submission
- [S3] UniBot-V1 Challenge Dataset：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S4] 公开榜单 JSON：https://unibot.unitree.com/leaderboard_data.json
- [S5] TabTabTab 复盘博客（2026-12-18）：https://tabtabtab.ai/blog/unibot-challenge
- [S6] Unitree G1 开发者文档：https://support.unitree.com/home/en/G1_developer
- [S7] 官方规则文档（飞书）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- [S8] 模型参考：https://dreamzero0.github.io/ ；https://gigabrain0.github.io/ ；https://github.com/Spirit-AI-Team/spirit-v1.5 ；https://github.com/unitreerobotics/unifolm-vla ；https://github.com/unitreerobotics/unifolm-wla
- [S9] 任务信息示例：https://unibot.unitree.com/tasks_v2/unlock/info.json

> 检索说明：直接 `curl` 官方站点会触发 EdgeOne 返回中文挑战页壳；本次通过 `webfetch` / `r.jina.ai` 获取正文与任务 JSON。TabTabTab 页面为 JS SPA，直接抓取仅得壳页，全文通过 `r.jina.ai` 获取。官方榜单尚未正式发布，F4 仅作弱证据。

## 2. 从第 4 轮继承与修剪

| 第 4 轮组件 | 决策 | 原因 | 本轮替代 |
|---|---|---|---|
| 分层计划/子目标 | **保留并强化** | 32 任务下整任务提示几乎失效；子任务共享跨任务技能 | I2 子任务编排 + 完成检测 |
| 安全兜底/保守回退 | **保留** | 真机 180 秒不可重来 | HealthGuard 的 hold/recover + 安全回退 |
| 离线仿真/回放评测 | **保留** | 17% 翻转率要求可重复评测 | I1 接口回放 + 闭环 benchmark |
| 伦理三态 + 操作员确认 | **删除** | API 无操作员/TTS 通道 | 离线规则检查 + 硬安全 fallback |
| 关节空间力矩/阻尼控制 | **删除在线化** | API 只接受位置目标与 pivot，不暴露力矩/阻尼 | 位置目标 + 低增益/平滑兼容 |
| 每步扩散采样 + rollout | **删除在线化** | 1s 级调用延迟与帧预算不允许 | WAM/扩散留在离线做数据/critic（I10） |
| 在线 SSL 更新 | **删除** | 无奖励/真值，真机不可回滚 | 离线训练与阈值标定 |
| 真实 LiDAR/触觉/灵巧手控制 | **改为代理信号** | 硬件可选但 API 不下发 | GeoLiDAR 双目伪深度 + DexContact 夹爪残差 |
| 多道在线门控 | **收缩为 3 个判据** | 误杀与延迟 | continue / recover / hold |

**修剪原则**：任何需要「API 没有的观测」「API 不接受的动作」「在线学习才能获得的标签」「操作员实时回环」的模块，一律不得进入在线主路径；可以作为离线分析或未来工作。

## 3. DGM-VLA 架构与 API 映射

### 3.1 组件

1. **Base Policy（VLA/WAM）**：多任务真实演示微调；输出 action chunk（例如 32 步）；支持 `joint` 或 `ee` 控制空间。优先选择已有强基线（PI-0.5 / GR00T / UnifoLM-VLA / Spirit 等）做 LoRA 或多任务微调。
2. **Orchestrator**：轻量 VLM（如 Qwen3.5-9B LoRA）在 episode 开始/子任务切换/HealthGuard 报警时选择下一子任务；输出共享子任务描述，不输出低层动作。正常路径每 0.5 秒只做一次轻量进度检查。
3. **DexContact**：基于 `g_cmd`、`g_obs`、腕相机与本体速度的接触/滑移状态机；输出抓取/释放/重抓/交接的时序约束与修正量。
4. **GeoLiDAR**：左右高位相机生成伪深度/点云 token；离线特权深度教师蒸馏；输出物体级相对位姿与几何一致性分数。
5. **HealthGuard**：离线数据质量评分 + 在线失败/停滞/硬件异常预测 + 恢复原语选择。
6. **LatencyGuard**：deadline-aware 缓存、预取、超时降级；保证 16 步 chunk 在 0.5 秒检查节奏内可用。
7. **Interface Harness**：metadata 校验、token 双处携带、多端口状态隔离、离线回放与 schema 测试。

### 3.2 控制循环伪代码

```python
class DGMPolicy:
    metadata = {
        "control_space": "joint",            # 或 "ee"；按基线选择
        "obs_delta_indices": {
            "observation.language": [0],
            "observation.images.cam_left_high": [0],
            "observation.images.cam_right_high": [0],
            "observation.images.cam_left_wrist": [0],
            "observation.images.cam_right_wrist": [0],
            "observation.state.left_arm": [-4, -2, 0],
            "observation.state.right_arm": [-4, -2, 0],
            "observation.state.left_gripper": [-4, -2, 0],
            "observation.state.right_gripper": [-4, -2, 0],
            "observation.state.left_ee_pose_gripper_base": [0],
            "observation.state.right_ee_pose_gripper_base": [0],
            "observation.state.lower_body": [0],
        },
        "image_resize": {...},               # 按基线显存/延迟设置
        "action_chunk_size": 16,             # 服务 16 步，内部可规划 32 步并缓存
        "token": TOKEN,
    }

    def reset(self):
        self.subtask = None
        self.progress = 0.0
        self.cache = None
        self.health = HealthState()
        self.contact = ContactStateMachine()
        self.geo = GeoState()

    def get_action(self, obs):
        obs = normalize_and_validate(obs)
        self.health.observe(obs)

        if self.need_orchestrator(obs):
            self.subtask, self.progress = self.orchestrator.update(obs, self.health)

        if self.cache.valid(obs, self.subtask, self.health) and not self.health.replan:
            return self.cache.take(16)

        # 1) 基础策略：低频重算 32 步，服务 16 步
        chunk32 = self.base_policy(obs, self.subtask)
        chunk32 = self.contact.constrain(obs, chunk32)
        chunk32 = self.geo.consistency_check(obs, chunk32)

        # 2) HealthGuard：只做轻量预测与门控，不跑大模型
        risk = self.health.predict_failure(obs, chunk32)
        done = self.health.predict_done(obs, self.subtask)
        if risk.fail > TAU_FAIL or risk.stall > TAU_STALL:
            chunk32 = self.health.recover(obs, self.subtask, risk)
        if done > TAU_DONE:
            self.subtask, self.progress = self.orchestrator.advance(obs, self.health)

        self.cache.store(chunk32, obs, self.subtask)
        action = self.cache.take(16)
        action["meta.token"] = TOKEN
        return action
```

### 3.3 关键算法

**DexContact（夹爪即接触传感器）**

- 夹爪跟随残差：$r_g = g_{cmd} - g_{obs}$；闭合阶段 $|r_g|$ 增大通常意味着接触/阻挡，持续接近 0 可能意味着空抓或硬件不跟随。
- 滑移分数：$s_{slip} = \sigma(w_1 |\Delta r_g| + w_2 \|p_{obj}^{wrist}(t)-p_{obj}^{wrist}(t-1)\| + w_3 \|\Delta q_{arm}\|)$；用腕相机中物体相对夹爪的位移/尺度变化补充视觉滑移证据。
- 状态机：`APPROACH -> CLOSE -> CONTACT -> LIFT -> TRANSPORT -> RELEASE`；`CONTACT` 后若 $|r_g|$ 与腕相机相对位移同时异常，进入 `SLIP/RECRASP`；若 $|r_g|$ 长时间饱和且物体不动，进入 `STUCK` 并触发 HealthGuard。
- 双手协同：当单臂抓取失败或物体超出工作空间，进入 `HANDOFF` 子状态；由 Orchestrator 决定是否值得重抓，避免无限重试。

**GeoLiDAR（双目伪几何）**

- 用左右高位相机的视差或单目深度基础模型生成 $D_t$，反投影为点云 $P_t$，经轻量 PointNet/Transformer 编码为几何 token $z_{geo}$。
- 离线特权蒸馏：在仿真或带深度/点云的离线数据上训练教师 $E_{geo}^{teacher}$，在线学生只吃 RGB：$\mathcal{L}_{geo} = \|z_{geo} - z_{geo}^{teacher}\|_2^2 + \lambda \mathcal{L}_{pose}$。
- 几何一致性：比较当前帧与动作 chunk 预测的未来几何/物体相对位姿；若背景/干扰物导致 $z_{geo}$ 剧烈跳变而本体动作平滑，则降低相关动作权重或触发重规划。
- 人体侵入：用时序点云/深度前景检测人体区域；由于没有安全认证，只作为降速/保持的软证据，不宣称硬安全保证。

**HealthGuard（预测性维护）**

- 离线数据健康分：$h_i = \alpha_1 \text{smooth}(a_i) + \alpha_2 \text{track}(g_i) + \alpha_3 \text{vis\_quality}(i) + \alpha_4 \text{progress\_consistency}(i)$；低分 episode 降权/剔除，避免坏示范污染多任务训练。
- 在线失败风险：$p_{fail} = \text{MLP}([q, \dot q, g_{obs}, g_{cmd}, r_g, p_k, \Delta p_k, \|a\|, \text{latency}])$；$p_{done}$ 由视觉 + 进度 + 动作历史估计。
- 恢复原语集合：`hold`、`open_gripper`、`retreat`、`re-approach`、`regrasp`、`replan_subtask`、`safe_stop`；只在风险超过阈值且剩余时间足够时触发，避免「恢复抖动」。
- 机器人健康：夹爪指令-实际残差持续超过阈值且排除接触解释时，标记 `gripper_fault`，向服务端/监控上报并安全保持；对应 TabTabTab 的右夹爪故障案例。

**LatencyGuard**

- 基础模型每 32 步重算一次，服务端只下发 16 步；第二次请求命中缓存，保证 0.5 秒检查节奏。
- 为每次调用设 deadline；若推理超时，返回上一次安全 chunk 的前若干步或 `hold`，并记录 p95 延迟；8 端口独立状态，避免跨机器人污染。

## 4. 创新点清单（持续迭代 · 第 5 版）

> 每条包含：动机 / 与现有方案差异 / 技术可行性 / 资源 / 落地步骤 / 风险。I4、I10 为可选增强，资源不足时先砍。

### I1 接口契约与离线回放测试框架

- **动机**：接口字段、归一化统计、相机布局、token、端口状态隔离的静默错误会让强模型直接得 0；TabTabTab 的 0% 阶段主要死在 setup bug。
- **与现有方案差异**：不是再训一个模型，而是把「可运行性」变成可测试契约；覆盖 `joint`/`ee` 两套动作、obs 叠帧、resize、chunk、token 双处校验。
- **技术可行性**：纯工程；用 README 的 `example_env.py` 本地桩 + LeRobot 回放即可。
- **资源**：1 名工程师 1–2 周；CPU/单卡即可。
- **落地步骤**：S1 schema 校验；S2 离线 episode 回放；S3 多端口并发与状态隔离测试；S4 CI 门禁与延迟基准。
- **风险**：测试桩与生产评测器仍有差异；需保留线上 shadow 校验与日志。

### I2 子任务编排 + 进度/完成检测

- **动机**：32 任务训练设置下 ColorArrangement 整任务提示 0/100、子任务提示 31/100；完成检测 17%→90% 是 TabTabTab 最大单点收益之一；无 reward 时只能靠视觉/本体/动作历史估计。
- **与现有方案差异**：不把 LLM 放进每个控制 tick；只在 episode 开始、子任务切换、HealthGuard 报警时调用；正常路径用轻量进度头，避免 >3 分钟思考拖死 180 秒任务。
- **技术可行性**：Qwen3.5-9B LoRA 或更小 VLM 可做步骤选择；进度/完成头可用 33k episodes 的步骤标注（任务 info.json 的 score_steps）监督；0.5 秒节奏可满足。
- **资源**：1 张 H20/A100 做 orchestrator 服务；离线训练 1–2 周；需构建 32 任务子任务词表与完成标签。
- **落地步骤**：S1 从 `info.json` 抽取 32 任务 score_steps；S2 统一子任务描述模板；S3 训练步骤选择与完成检测头；S4 接入 16 tick 循环；S5 100-episode 闭环 A/B。
- **风险**：任务级步骤标签不等于真实完成；完成检测误判会提前切步；需保守阈值 + 视觉复核 + 可回退。

### I3 DexContact 夹爪接触/滑移状态机

- **动机**：API 无触觉/力，但夹爪指令与实际开合、腕相机、本体速度是可观测的；1D 夹爪也能通过接触时序实现更稳的抓取/重抓。
- **与现有方案差异**：不假设有 Dex3-1 手指或触觉阵列；把夹爪当二值/连续接触传感器，显式建模 `contact/slip/stuck`，并与抓取状态机绑定。
- **技术可行性**：规则 + 轻量 MLP 即可；无需额外传感器；可用离线数据中的夹爪开合与腕相机伪标签训练。
- **资源**：1 名工程师 2–3 周；无额外 GPU 需求；需要人工标注少量滑移/空抓片段。
- **落地步骤**：S1 提取 $r_g$ 与腕相机物体相对位移；S2 标定 free/contact/slip/stuck 阈值；S3 接入抓取状态机；S4 在 Unlock/Syringe/PackIphone 等任务回放验证。
- **风险**：夹爪残差可能被控制器平滑/硬件故障混淆；透明/细长物体腕相机检测不稳；必须与 HealthGuard 故障检测联动。

### I4 跨本体手部无关接触先验（可选）

- **动机**：未来若开放 Dex3-1/Dex5，当前 Dex1-1 的接触数据不足；手部无关潜变量可复用抓取/接触语义。
- **与现有方案差异**：不把 Dex3 的 7DOF 动作空间硬映射到 Dex1-1；只迁移「接触/滑移/抓取阶段」潜变量，动作头仍按本体独立。
- **技术可行性**：有 Dex3/Dex5 数据时可用对比学习/共享编码器；无数据时不可行，应直接删除。
- **资源**：跨本体数据授权与对齐成本高；需要至少两类手的数据；1–2 月研究周期。
- **落地步骤**：S1 确认数据可得性；S2 训练共享接触编码器；S3 冻结编码器接 Dex1-1 动作头；S4 消融是否提升 32 任务。
- **风险**：数据不可得/许可不明；负迁移；不应阻塞主路径。

### I5 GeoLiDAR 双目伪深度/几何蒸馏

- **动机**：无深度/LiDAR，但左右高位相机提供立体几何；相对位姿与遮挡关系对插拔、堆叠、装箱等任务关键。
- **与现有方案差异**：不宣称真实 LiDAR 测量；用双目/单目伪深度 + 离线特权教师蒸馏，只作为几何 token 和一致性证据。
- **技术可行性**：立体匹配/单目深度基础模型已成熟；轻量 PointNet/Transformer 可实时；离线可用仿真深度做教师。
- **资源**：1 张 GPU 训练；在线增量 <10ms；需离线标定/自监督深度验证。
- **落地步骤**：S1 估计双目内外参或自监督深度；S2 生成伪点云 token；S3 离线特权蒸馏；S4 在未见物体/背景泛化上消融；S5 接入动作重排。
- **风险**：透明/反光/细长物体深度失效；无官方标定导致尺度误差；伪深度不能用于硬安全判定。

### I6 几何一致性泛化检查

- **动机**：5 类泛化中背景、干扰物、未见物体、人为干扰都会造成视觉分布偏移；单帧 RGB 策略容易抓错/撞到干扰物。
- **与现有方案差异**：不依赖额外传感器；用伪几何的时序一致性 + 场景图变化检测，区分「机器人自己造成的运动」与「环境/人造成的运动」。
- **技术可行性**：轻量几何 token 比较；可用离线仿真/真实回放构造干扰物与背景变化测试集。
- **资源**：复用 I5 的几何编码器；额外 1–2 周评测。
- **落地步骤**：S1 构造 5 类泛化离线集；S2 训练一致性分数；S3 接入降速/重规划；S4 验证误报率。
- **风险**：人体侵入检测不能当硬安全保证；透明物体/遮挡下一致性分数噪声大；需保守阈值。

### I7 HealthGuard-Data 离线数据健康

- **动机**：33k episodes、2–11 小时/任务，质量不均；坏示范会污染多任务训练，且没有自动成功标签。
- **与现有方案差异**：不只看 loss/长度；用动作平滑度、夹爪跟随、相机质量、进度一致性做数据健康分，过滤/降权坏 episode。
- **技术可行性**：纯离线统计 + 轻量模型；可先用规则跑通；无需真机。
- **资源**：CPU/单卡；1 名工程师 1–2 周。
- **落地步骤**：S1 统计各任务动作/夹爪/视觉指标；S2 人工抽查定阈值；S3 重加权训练对比；S4 报告各任务数据保留率。
- **风险**：过滤过狠会丢长尾技能；阈值需按任务校准；不能把「动作慢」误判为坏数据。

### I8 HealthGuard-Online 在线失败预测与恢复

- **动机**：180 秒内失败不可逆，且没有 reward；TabTabTab 的夹爪故障和完成检测问题说明「监测」与「恢复」是独立能力。
- **与现有方案差异**：不训练一个在线 critic 替代策略；只在策略外层做轻量风险预测与有限恢复原语，且恢复可回滚。
- **技术可行性**：用本体 + 夹爪残差 + 动作 chunk + 视觉进度特征训练小 MLP；阈值可在离线回放/仿真标定。
- **资源**：单卡训练；在线 <1ms；需要失败/恢复片段标注。
- **落地步骤**：S1 定义失败/停滞/滑移/故障标签；S2 训练风险头；S3 设计恢复原语与安全条件；S4 接入 16 tick 循环；S5 报告提前量与误触发率。
- **风险**：误报导致频繁恢复、拖慢任务；分布外任务风险校准失效；恢复动作本身可能造成二次失败。

### I9 LatencyGuard deadline-aware 缓存/预取

- **动机**：单次策略调用约 1 秒、8 机器人并发、每任务 180 秒；延迟抖动会直接吃掉动作时间并破坏完成检测节奏。
- **与现有方案差异**：把延迟当作一等约束；服务 16 步、内部规划 32 步、隔次命中缓存；超时返回安全 chunk 而不是阻塞。
- **技术可行性**：纯服务端工程；按 TabTabTab 已验证的 16 步服务/32 步规划模式实现。
- **资源**：1 名工程师 1 周；需压测 8 端口并发与 p95 延迟。
- **落地步骤**：S1 埋点 p50/p95/超时率；S2 chunk 缓存与预取；S3 超时降级；S4 8 端口并发压测；S5 与评测器节奏对齐。
- **风险**：缓存过期导致动作与当前观测不一致；预取浪费算力；需观测一致性校验与失效策略。

### I10 Hybrid WAM-VLA 离线价值引擎（可选）

- **动机**：FLUX WAM 在 TabTabTab 成为主力，但在线重、慢；WAM 的视频预测适合做离线数据筛选/价值 critic，而非每步在线。
- **与现有方案差异**：不把 WAM 和 VLA 都塞进在线高频循环；WAM 离线生成/筛选数据、评估动作 chunk 的长期后果，在线只跑 VLA + 轻量健康模块。
- **技术可行性**：已有开源 WAM（DreamZero/FLUX 类）和 VLA 基线；可先用小规模离线实验验证。
- **资源**：WAM 训练/推理成本高；需要 8×H100 级资源；周期 1–2 月。
- **落地步骤**：S1 选小任务子集；S2 用 WAM 做离线 rollout/打分；S3 蒸馏到在线小 critic；S4 对比是否提升真实闭环。
- **风险**：WAM 与真实闭环分布错位；离线分数不预测真机（TabTabTab 已证开环指标失效）；资源不足时优先砍掉。

## 5. 实验设计与验收指标

> 评测纪律：TabTabTab 测得 17% 场景翻转率，100 episodes 才能检测约 12pp 差异。小规模实验只做方向性筛选；任何「提升」必须报告样本数、置信区间和闭环结果，不能拿开环 loss 代替。

| 实验 | 目的 | 最小设计 | 验收指标 |
|---|---|---|---|
| E1 接口/回放 | 保证能跑、可复现 | `example_env` + 100 episodes 回放 + 8 端口并发 | schema/token 100% 通过；状态隔离 0 串扰；回放可重复 |
| E2 子任务/完成检测 | 验证 I2 | 32 任务子任务标注；100 episodes 闭环；对比整任务提示 | 完成检测 F1 ≥ 0.85；步骤选择 ≥ 90%；闭环成功率/进度显著优于整任务（目标 ≥ +10pp，按 100-episode 门槛） |
| E3 DexContact | 验证 I3 | 接触/滑移/空抓片段分类；抓取任务 A/B | 滑移/空抓 AUROC ≥ 0.85；重抓恢复成功率提升；误触发率 ≤ 10% |
| E4 GeoLiDAR | 验证 I5/I6 | 伪深度误差；未见物体/背景/干扰物子集；消融 | 相对位姿误差下降；5 类泛化中至少 3 类不回归；透明物体单列报告 |
| E5 HealthGuard | 验证 I8 | 失败预测提前量；恢复原语 A/B；夹爪故障注入 | 失败预测 AUROC ≥ 0.8；平均提前 ≥ 1s；恢复后任务挽回率提升且不显著拖慢 |
| E6 LatencyGuard | 验证 I9 | 8 端口并发压测；16/32 chunk 缓存 | p95 延迟 ≤ 1.2s；超时率 < 1%；缓存不一致率 0 |
| E7 32 任务总评 | 验证整体 | 有限真机/仿真回放；按任务分层 | 报告平均成功率、平均进度、5 类泛化分解；不以单次最好成绩作结论 |

**消融顺序**：Base → +I2 → +I8 → +I3 → +I5/I6 → +I9 → +I10。每一步只加一个变量，保留失败日志；若 I2/I8 已吃掉主要收益，I4/I10 不进入比赛版本。

## 6. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| 代理信号共模失效（夹爪残差/伪深度/进度同时误判） | 中高 | 恢复误触发、延迟上升 | 多信号一致性；保守阈值；可关闭增强；安全 hold 兜底 |
| 无官方相机标定，伪深度尺度错误 | 高 | 几何 token 噪声 | 自监督/离线标定；只用相对几何；透明物体单列 |
| 完成检测误判导致提前切步 | 中 | 任务失败/进度停滞 | 视觉复核；保守阈值；可回退上一子任务 |
| 夹爪硬件故障被误判为滑移 | 中 | 无效重抓 | 持续残差 + 排除接触解释；上报 `gripper_fault`；安全停机 |
| 17% 翻转率使小改进不可信 | 高 | 错误结论 | 100-episode benchmark；固定种子/版本；报告置信区间 |
| 1 秒调用延迟/8 机器人并发 | 中高 | 超时、动作错位 | 16 步服务 + 32 步缓存；deadline watchdog；8 端口压测 |
| 子任务标签与真实完成不一致 | 中 | 编排器学错 | 用 score_steps 弱监督 + 人工抽检；在线进度头校准 |
| WAM 离线 critic 与在线分布错位 | 中 | 选错动作 | 只用离线筛选/数据增强；闭环验证后再上线 |
| 人体干扰/安全边界无认证 | 中 | 安全风险 | 独立 watchdog + 降速/保持；不宣称硬安全保证 |

**最大风险**：三个灵感模块都建立在「代理信号可信」的假设上；若夹爪残差、伪深度、进度预测在 5 类泛化下同时漂移，HealthGuard 会从「预测性维护」退化为「误报放大器」。因此本轮把 **I2 + I8 作为主押注**，I3/I5/I6 作为可关闭增强，并用 I1 的回放/接口测试先保证可运行性。

## 7. 一句话最值得押注

**本轮最值得押注：子任务编排 + HealthGuard（进度/完成检测 + 在线失败预测与恢复）——它用现有 RGB/本体观测直接攻击 32 任务长时程与 180 秒墙钟瓶颈，收益最大、落地成本最低；DexContact 与 GeoLiDAR 作为低成本增强，不另起炉灶。**
<!-- ARTIFACT:END -->