<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛 · 第7轮（总）/ 新灵感子循环第1轮 · 灵感词：移动操作 / 机器人 / 共享控制

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 **2026-12-19**
> 轮次说明：状态文件已有第 1–6 轮（I-12 JD-SC-VLA、I-13 TQR-VLA），产物区上一版仍是 I-12。本轮按 **第 7 轮（总）** 继续，不推倒重来；新灵感词开启一个子循环。若你消息中的“第 1 轮”指从零重开，我仍保留跨轮资产——比赛策略研究最忌重复造轮子。
> 检索结论：确认是 **宇树 UniBot 世界挑战赛**（unibot.unitree.com），不是其他同名 UniBot；以下按此展开。

## 1. 先核实：三条会改变策略的事实

### 1.1 官方接口没有力矩，也没有 1 kHz 环

这是本轮最重要的核实结果。官方 [README](https://github.com/unitreerobotics/unibot_submission) 与 [example_env.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py) 只允许：

- `control_space = "joint"` 或 `"ee"`，二者互斥；
- 动作是双臂位置目标（joint 7+7 或 EE 6+6）+ 左右夹爪 + `action.pivot[7]`；
- `action_chunk_size >= 1`，评测器按 chunk 顺序执行，执行完再调用下一次 `get_action`。

没有 torque / 阻抗动作，没有 `action.lower_body`，没有 1 kHz 回调，也没有 episode 内的低层反馈通道。I-13 的 **TQR-VLA 力矩层 + 两时标 1 kHz 环无法按原样落地**。这不是小修，而是要把 I-13 的中心主张删掉：本轮只保留“chunk 级位置目标 + Δ 接触代理 + 虚拟阻抗目标整形”，并把“工具调用”降级为模型内部的技能 token，而不是外部函数调用。

### 1.2 数据已经基本全量，瓶颈不是数据量

[HuggingFace 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) 现有 32 个 repo，约 **33,276 episodes / 18,282,246 frames / 169 h / 30 fps / 4 相机 480×640 AV1**（[Kinetic Blocks 汇总](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)）。单任务约 970–1,533 集：Unlock 970 集 / 420,522 帧，HangCup 1,043 集 / 194,564 帧（[Unlock info](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/meta/info.json)、[HangCup info](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json)）。这与官方 32k / 169 h 口径一致；早期“公开数据只有几十集”的说法已经过时。

结论：继续堆数据、自己采 32 任务的边际收益，低于把已有数据用足、把接口层和泛化层做对。本轮把预算从“采数据”转向“数据增强 + 共享控制 + 接口工程”。

### 1.3 pivot 是被低估的自由度

数据里 `action.pivot[7]` 的字段名是 `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`（[数据 README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/README.md)）。它与宇树 G1 29-DoF 全身遥操作的 `base_cmd = [vx, vy, wz, yaw, pitch, roll, height]` 高度对齐（[unifolm-decoupled-wbt](https://github.com/unitreerobotics/unifolm-decoupled-wbt)）。实际数据：

- Unlock：`pivot = [0, 0, 0, 0, 0.15, 0, 0.7166]`；
- ConveyorSorting / FruitCollection：`[0, 0, 0, 0, 0.15, 0, 0.74]`；
- FoldTowel：`[0, 0, 0, 0, 0, 0, 0.74]`（[datasets-server 抽样](https://datasets-server.huggingface.co/rows?dataset=unitreerobotics/G1_Dex1_Unlock&config=default&split=train&offset=0&length=60)）。

也就是说，桌面任务里 pivot 几乎恒定：中间三维（pivot_3/4/5）很可能对应躯干 yaw/pitch/roll，其中 pivot_4 在数据中是 0.15 或 0，最后一维是高度（0.7166 或 0.74）。行为克隆会把它学成“永远不动”。但 API 允许在测试时按需调整高度/俯仰/偏航，做 **“微移动”**：够到桌子边缘、降低/抬高视角、在接触相把身体当粗定位、手臂做精定位。头部方案是否用 pivot 没有公开确认；但从数据分布和接口形态看，最可能的做法是冻结。这是我们可以**不换大模型**就拿到的杠杆，也是本轮“移动操作”的落点。

> 说明：`pivot_3..5` 的精确语义官方 README 没有展开，需用仿真/真机标定确认；在确认前只做小幅度、可回退的高度/俯仰调整，不做大范围 base 平移。

## 2. 三个灵感词怎么落到 UniBot

| 灵感词 | 直观联想 | 本轮落地 | 为什么不是另一种做法 |
|---|---|---|---|
| **移动操作** | 移动底盘 + 导航 + 操作 | **按需微移动**：pivot 高度 0.30–0.74 m、躯干 pitch 0–1.3 rad、yaw ±2.2 rad 的小幅调整；只在可达裕度不足/腕相机遮挡时触发 | 当前 32 项是桌面任务，数据中 base 几乎不动；官方报道只说未来 DAPTO 版本可能扩展到移动操作（[智造在线](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html)）。押导航会脱离当前评分，押微移动才是当前接口能兑现的 |
| **机器人** | 人形机器人本体 | 把 G1 的运动学、关节限位、全身控制器当**结构先验**；VLA 决定“做什么”，确定性 QP/IK 决定“身体怎么摆、双臂怎么分工” | 纯端到端大模型把机器人当黑盒，样本效率低、接触相不可控；机器人感知/控制先验是免费的正则 |
| **共享控制** | 人机共享权限、遥操作辅助 | **三层权威共享**：① VLA 与确定性全身控制器；② 左右臂角色（主导/稳定）；③ 机器人与人类干扰者（让行/暂停/恢复） | 评测时没有人类遥操作输入，不能照搬 SAPS/Assistron 的人机混合；但“能力置信度 + 相位感知干预”的仲裁思想可以迁移到“VLA vs. 控制器”和“双臂”上 |

## 3. 组合成 I-14 SHARE-WB

**I-14 SHARE-WB（Shared-Authority Whole-Body VLA）**：单模型 VLA 输出双臂意图 + 技能 + 置信度 + 移动请求；一个确定性的“共享权威层”负责全身微移动 QP、双臂角色、人机让行和 chunk 编辑。核心不是再训一个更大的端到端模型，而是**把 VLA 的语义意图交给一个懂机器人身体、懂安全、懂何时该退的控制器去执行**。

```
4×RGB + language + q(14) + lower_body(15) + EE poses + Δ history
                 │
                 ▼
   [VLA 3–4B: Wall-OSS-0.5 / MolmoAct2 / DM0]
   输出：双臂 joint chunk、gripper、skill token、confidence、mobility request
                 │
                 ▼
   [Shared-Authority Arbiter]  α = σ(w·[confidence, contact, reach, visibility, human])
                 │
                 ▼
   [Whole-Body Micro-Mobility QP]  pivot 高度/俯仰/偏航 + 小范围 base；关节限位/平衡/桌面约束
                 │
                 ▼
   [Bimanual Role Layer]  L/R lead、stabilize、handoff；相对位姿约束
                 │
                 ▼
   [Chunk Editor]  截断/修复不安全尾部、平滑、保持、限 jerk
                 │
                 ▼
   action dict: arms/EE + grippers + pivot + meta.token
```

四个“共享”：

1. **VLA 与控制器共享权威**：VLA 置信度高、可达/可见良好时，控制器只做安全过滤；置信度低、接触/遮挡/人靠近时，控制器接管为 reach/view/stabilize/retreat/yield。
2. **左右臂共享任务计划**：一个共享 latent + 角色 token；稳定臂保持相对位姿，主导臂跟踪 VLA 目标；滑移/遮挡时换角色。
3. **机器人与人类共享工作空间**：检测到人靠近末端/桌面，暂停、微退、等待，人离开后从当前观测重规划；保住步骤分，避免碰撞。
4. **VLA 与数据增强共享先验**：用 copy-paste、视角/高度扰动、合成人手干扰，把五类泛化轴“预演”给模型。

## 4. 本轮修剪与继承

| 上一轮要素 | 本轮状态 | 原因 / 处理 |
|---|---|---|
| I-13 力矩控制 / 1 kHz 环 | **删除** | 官方 API 无 torque 动作、无快时标回调；只保留 chunk 级位置目标 |
| I-13 工具调用（function calling） | **降级为内部技能 token** | API 没有函数调用语义；技能 token 仍在单模型内做条件计算 |
| 音频 / 力觉 / 触觉 | **继续删除** | API 无这些观测；数据集 `has_audio: false` |
| 14B 视频 WAM 实时主线 | **降级** | DreamZero 14B / 7 Hz 仍排第 3（27.9%），不是明确赢家；3–4B VLA + 共享控制更稳 |
| I-12 joint-drive + Δ 接触代理 | **保留** | 仍是无力觉条件下最便宜的外力代理；改成 chunk 级虚拟阻抗 |
| I-12 技能语法 + skill-MoE + 恢复 | **保留并扩展** | 增加 `adjust_body`、`yield`、`handoff`；skill-MoE 作为单 checkpoint 条件计算 |
| I-12 铰接轴 / 残差 RL | **保留** | 对 Unlock/Zip/Plug/Syringe 仍有效；残差只做小幅度、门控 |
| pivot / 全身微移动 | **新增 P0** | 数据中几乎恒定，但 API 暴露 7 维；测试时按需调整是差异化杠杆 |
| 双臂角色共享 | **新增 P0** | 双手协调是官方任务重点；单体 VLA 缺显式角色，易互相干扰 |
| 人机让行 | **新增 P1** | 五类泛化中“人为干扰”最可能被头部方案忽略；合成数据可补 |
| Chunk 编辑器 | **新增 P0** | chunk 级开环是硬约束；固定 T_a 下只能靠编辑器保安全 |

## 5. 关键机制（先抓四个）

### 5.1 全身微移动 QP

给定 VLA 的双臂目标 `x_des`、当前关节 `q`、当前 pivot `ξ`，解一个小 QP：

```
min  ||W_a (J_a Δq + J_b Δξ − Δx_des)||² + λ_q||Δq||² + λ_b||Δξ||²
s.t. q_min ≤ q + Δq ≤ q_max,  |Δq| ≤ Δq_max,  |Δξ| ≤ Δξ_max
     height ∈ [0.30, 0.74], yaw ∈ [−2.2, 2.2], pitch ∈ [0, 1.3], roll ∈ [−0.4, 0.4]
     CoM 留裕度, EE 离桌面 ≥ d_min, 自碰撞/桌面近似约束, ||Δq|| ≤ ε_trust
```

只在“可达裕度 < 5 cm / 目标出工作空间 / 腕相机遮挡 / EE 跟踪误差大”时触发；否则 pivot 保持数据集默认（pitch 0.15、height 0.72）。先只调 height/pitch，再考虑 yaw，最后才考虑小范围 base 平移。QP 不可行就回退 VLA 原始目标。

### 5.2 共享权威仲裁

```
α_t = σ(w0 + w1·confidence + w2·reach_margin + w3·visibility
        + w4·(1−contact) − w5·human_proximity − w6·stagnation)
α_t = β α_{t−1} + (1−β) α_t
```

`α` 是 VLA 的权威；`1−α` 给确定性辅助器。`α < 0.35` 连续 2 个 chunk → 进入 reach/view/stabilize/retreat/yield；`α > 0.6` 连续 3 个 chunk → 交还 VLA。滞回避免抖动。

### 5.3 双臂角色共享

角色：`L_lead`、`R_lead`、`L_stabilize`、`R_stabilize`、`both`、`handoff`。先用规则版：夹爪闭合且位置稳定的一侧为 stabilizer，另一侧为 lead；滑移（Δ 突增）或遮挡时换角色。QP 加相对位姿约束：

```
|| T_L^{-1} T_R − T_LR* || ≤ ε_role
```

稳定臂保持相对桌面/物体的位姿，主导臂跟踪 VLA 目标。FoldTowel、PackBag、ArrangePlates、HangCup 这类任务最需要它。

### 5.4 人机让行

- 检测：VLA 加一个 `human_presence` 头（合成人手/手臂数据训练）；同时用确定性触发器（工作空间附近的大幅视觉变化 + Δ 突增 + 进度停滞）兜底。
- 行为：暂停当前 chunk，末端微退到安全位，夹爪保持；人离开连续 N 个 chunk 后，从当前观测重规划。
- 数据：训练时把人手/手臂贴进桌面图像，随机位置/姿态/光照/运动模糊；标注 `yield`。训练期工具，不影响推理单模型。

### 5.5 Chunk 编辑器

`action_chunk_size` 是全局固定的，不能按任务切换。默认 `T_a=4`（30 Hz 下约 133 ms），并做：

- 首步安全检查：关节限位、速度、桌面距离、自碰撞；
- 尾部截断：预测不安全的后续步替换为 hold/插值；
- 平滑：最小 jerk、限 jerk；
- pivot 渐变：高度/俯仰变化在 chunk 内斜坡，不突跳；
- 接触相：减小步长、增大虚拟柔顺（目标回退），而不是发力矩。

## 6. 风险与最大风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| pivot 语义/安全未确认 | 调高度/俯仰可能被评测器忽略或导致不稳 | 默认数据集 pivot；只做小幅、可回退调整；先仿真/单任务调试；无增益就关闭 |
| QP 模型不匹配 | 关节限位/平衡约束失真 | 用 G1 URDF + 数据标定；trust region；不可行回退 VLA |
| 仲裁抖动 | 动作不连续、被判定异常 | 滞回、平滑混合、限制切换频率 |
| 人检测误报 | 频繁暂停，成功率下降 | 只在人靠近末端/桌面时让行；近距离阈值 + 连续帧确认 |
| 合成人手域差 | 真机不识别 | 多样外观/光照/运动模糊；确定性触发器兜底 |
| 单模型合规 | QP/检测器被当成第二个模型 | QP/仲裁/编辑器是确定性模块；人检测头蒸馏进 VLA，或证明是同一策略的一部分 |
| 双臂角色切换抖动 | 长程任务崩 | 规则版优先、平滑过渡、两次失败回安全姿态 |

**本轮最大风险**：pivot 的“微移动”假设可能不成立——评测器可能把 pivot 固定、忽略，或桌面任务的安全边界不允许身体动。若如此，I-14 的移动性收益归零，但共享权威层、双臂角色、人机让行、chunk 编辑器仍然独立成立；下限是“更强的 arm-only 共享控制”，不会比 I-12 差。这也是为什么本轮把移动性放在 P0 但不把全部筹码压上去。

## 7. 一句话押注

**把 VLA 的语义意图交给一个确定性的“全身共享权威层”——pivot 高度/俯仰/偏航的按需微移动、双臂角色分配、人机让行、chunk 编辑——而不是再训一个更大的端到端模型；这是在不换基座、不增传感器、不违反单模型约束下，最可能把榜首 29.7% 推过 35% 的杠杆。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-14 SHARE-WB 完整设计 · 第7轮（总）/ 新灵感子循环第1轮 · 2026-12-19

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**移动操作 / 机器人 / 共享控制** · 检索日期：**2026-12-19**
> 继承关系：I-14 建立在 I-12（JD-SC-VLA）与 I-13（TQR-VLA）之上；保留 joint-drive、Δ 接触代理、技能语法、skill-MoE、铰接轴、残差 RL、恢复技能；**删除 I-13 的 1 kHz 力矩环与 torque 动作假设**（官方 API 不支持）；新增 **pivot 全身微移动**、**共享权威仲裁**、**双臂角色共享**、**人机让行**、**chunk 编辑器**。
> 轮次说明：状态文件已有第 1–6 轮，产物区上一版仍是 I-12。本轮直接更新到 I-14，并把 I-13 的有效部分并入；I-13 的“实时力矩”主张按官方接口删除，避免把错误假设继续传下去。

## 0. 结论先行

1. **本轮主张**：榜首 29.7% 的瓶颈不是“模型不够大”，而是 **VLA 的语义意图没有被一个懂机器人身体、懂安全、懂何时该退的控制器执行**。I-14 把 VLA 与确定性全身控制器做成“共享权威”：VLA 决定做什么，QP/角色/让行/chunk 编辑器决定身体怎么摆、双臂怎么分工、什么时候暂停。
2. **为什么现在**：官方 API 只有 `joint/ee` 位置目标，没有力矩、没有 1 kHz 环；数据已基本全量（约 33k 集 / 169 h）；`pivot[7]` 在数据中几乎恒定，但接口允许测试时按需调整高度/俯仰/偏航——这是头部方案最可能冻结、我们可以不换模型就拿到的自由度。
3. **P0**：I-14.1 全身微移动 QP；I-14.2 共享权威仲裁 + chunk 编辑器；I-14.3 双臂角色共享。**P1**：I-14.4 人机让行；I-14.5 数据增强（位置/背景/干扰物/人手）；**P2**：I-14.6 能力置信度/潜在价值头 + 蒸馏；I-14.7 接口与延迟工程。
4. **最大风险**：pivot 的微移动假设可能不成立（评测器忽略/固定 pivot，或桌面安全边界不允许身体动）。若如此，移动性收益归零，但共享权威层、双臂角色、人机让行、chunk 编辑器仍独立成立；下限是“更强的 arm-only 共享控制”，不会比 I-12 差。
5. **一句话押注**：把 VLA 的语义意图交给一个确定性的“全身共享权威层”——pivot 高度/俯仰/偏航的按需微移动、双臂角色分配、人机让行、chunk 编辑——而不是再训一个更大的端到端模型；这是在不换基座、不增传感器、不违反单模型约束下，最可能把 29.7% 推过 35% 的杠杆。

## 1. 本轮核实：事实底座

### 1.1 来源表

| ID | 来源 | 用途 | 检索日期 | 置信度 |
|---|---|---|---|---|
| S1 | [UniBot 首页](https://unibot.unitree.com/) | 赛事定位、单模型、五类泛化、榜单入口 | 2026-12-19 | 高 |
| S2 | [Challenges](https://unibot.unitree.com/challenges.html) | 32 任务、32,000 episodes、169 h | 2026-12-19 | 高 |
| S3 | [Leaderboard](https://unibot.unitree.com/leaderboard.html) | Top 8 成功率 / 步骤分 | 2026-12-19 | 高（页面快照） |
| S4 | [Runs](https://unibot.unitree.com/runs.html) | 逐任务示例成绩 | 2026-12-19 | 中（示例，非全量分解） |
| S5 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) | 策略接口、观测/动作目录、N 端口、chunk | 2026-12-19 | 高 |
| S6 | [example_env.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py) | 动作校验、无 torque、无 lower_body 动作 | 2026-12-19 | 高 |
| S7 | [HF 数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) | 32 个 repo、每任务约 1k 集 | 2026-12-19 | 高 |
| S8 | [G1_Dex1_Unlock info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/meta/info.json) | 970 集 / 420,522 帧 / 30 fps / 特征 | 2026-12-19 | 高 |
| S9 | [G1_Dex1 数据 README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/README.md) | lower_body / pivot / base_command / waist 语义 | 2026-12-19 | 高 |
| S10 | [G1_Dex1_HangCup info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json) | 1,043 集 / 194,564 帧 | 2026-12-19 | 高 |
| S11 | [Kinetic Blocks 汇总](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge) | 33,276 集 / 18,282,246 帧 / 169 h / 4 相机 | 2026-12-19 | 中高（第三方汇总，基于 info.json） |
| S12 | [unifolm-decoupled-wbt](https://github.com/unitreerobotics/unifolm-decoupled-wbt) | G1 29-DoF、base_cmd 七维、height 0.30–0.74、waist 范围 | 2026-12-19 | 高（官方仓库） |
| S13 | [Weston G1 Guide](https://docs.westonrobot.com/guides/unitree/g1_dev_guide/) | 29 关节、限位、waist/arm 分组 | 2026-12-19 | 中高（第三方整理） |
| S14 | [Wall-OSS-0.5](https://arxiv.org/abs/2605.30877) | 4B VLA、60.5% 进度、单帧/固定 26 维/精细任务弱点 | 2026-12-19 | 高（论文） |
| S15 | [DreamZero](https://arxiv.org/abs/2602.15922) | 14B WAM、7 Hz、零样本泛化 | 2026-12-19 | 高（论文） |
| S16 | [MolmoAct2](https://arxiv.org/abs/2605.02881) | action reasoning、50.1% 真机、bimanual/mobile YAM | 2026-12-19 | 高（论文） |
| S17 | [WholeBodyVLA](https://arxiv.org/abs/2512.11047) | 全身 loco-manipulation、LMO RL、78% | 2026-12-19 | 高（论文） |
| S18 | [HAF-VLA](https://arxiv.org/abs/2610.26584) | 分层 action flow、68.3% vs 53.3% | 2026-12-19 | 高（论文） |
| S19 | [OpenHLM](https://arxiv.org/abs/2606.22174) | 关节级全身遥操作、VLA 迁移 | 2026-12-19 | 高（论文） |
| S20 | [HumiAct](https://arxiv.org/abs/2611.37799) | planner + shared VLA + whole-body controller、10 Hz chunk / 50 Hz refs | 2026-12-19 | 高（论文） |
| S21 | [SAPS](https://arxiv.org/abs/2606.15568) | 动作级共享自治、77.4% vs 8.3% | 2026-12-19 | 高（论文） |
| S22 | [Assistron](https://arxiv.org/abs/2606.23147) | 相位感知干预、VLA 宏观 + 人接触相 | 2026-12-19 | 高（论文） |
| S23 | [Capability-Aware Arbitration](https://arxiv.org/abs/2609.25369) | VLM 意图置信度 + VLA 能力置信度、92% vs 83% | 2026-12-19 | 高（论文） |
| S24 | [BlenDAgger](https://arxiv.org/abs/2609.37599) | 混合共享控制采数据 | 2026-12-19 | 高（论文） |
| S25 | [AMO](https://arxiv.org/html/2505.03738) | G1 29-DoF 全身高度/躯干控制、OOD 泛化 | 2026-12-19 | 高（论文） |
| S26 | [凤凰网](https://tech.ifeng.com/c/8ueO0H1KMK7) | DAPTO 2、五类泛化、32 任务 / 169 h | 2026-12-19 | 中高（媒体） |
| S27 | [智造在线](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html) | 未来 DAPTO 可能扩展到移动操作 | 2026-12-19 | 中（媒体解读） |
| S28 | [Robotlar.org](https://www.robotlar.org/unitree/unibot-challenge) | API 摘要、N 端口、远程真机 | 2026-12-19 | 中（二手整理） |
| S29 | [datasets-server rows](https://datasets-server.huggingface.co/rows?dataset=unitreerobotics/G1_Dex1_Unlock&config=default&split=train&offset=0&length=60) | pivot 实际取值抽样 | 2026-12-19 | 高（数据直读） |
| S30 | [Léo Morillon / LinkedIn](https://www.linkedin.com/posts/leo-mrl_unitree-unitreerobotics-has-officially-start-activity-7495465349350420480-aIaz) | 远程真机、防记忆化、公开数据曾不完整 | 2026-12-19 | 中（个人观察，较早快照） |

### 1.2 事实与判断

| 事实 | 数值 / 结论 | 来源 | 置信度 / 备注 |
|---|---|---|---|
| 赛事定位 | 单模型通才、真实 G1、桌面抓取/放置/双手协调、远程 API | S1 | 高 |
| 任务规模 | 32 tasks；32,000 episodes；169 h；五类泛化（位置/干扰物/背景/未见物品/人为干扰） | S1, S2, S26 | 高 |
| 榜单 Top 8 | MolmoAct 29.7/39.0；WALLOSS 28.5/38.9；DreamZero 27.9/37.9；Spirit 25.9/34.4；DM 23.5/31.7；PI 22.8/30.6；GigaBrain 22.6/29.5；GR00T 20.5/28.1 | S3 | 高；页面快照 |
| 逐任务示例 | MolmoAct Disconnect Ethernet 21.3/28.0；DreamZero Organize Pencil Case 30.3/41.2；DM Fold Towel 30.5/41.2；GR00T Fruit Basket 24.5/33.6；WALLOSS Fruit Sorting 25.9/35.4；Spirit Fruit Basket 24.5/32.6 | S4 | 中；示例，不是全量官方分解 |
| 策略接口 | 一个 policy 类；`metadata` / `get_action(obs)` / `reset()`；N 个连续端口从 8765 起 | S5 | 高 |
| 控制空间 | 只有 `joint` 或 `ee`，互斥；**没有 torque / 阻抗动作** | S5, S6 | 高 |
| 动作目录 | 双臂 joint 7+7 或 EE 6+6；左右夹爪 1+1；`action.pivot[7]`；无 lower_body/waist/head 动作 | S5, S6 | 高 |
| 观测目录 | 4 路 RGB 480×640；双臂 joint 7+7；EE pose 6+6；夹爪 1+1；lower_body 15；language | S5 | 高 |
| Chunk | `action_chunk_size >= 1`；按 chunk 顺序执行；执行完再调用下一次；**未明确控制频率** | S5 | 高；按数据集 30 fps 推断 |
| 数据集规模 | 32 repo；33,276 episodes；18,282,246 frames；169 h；30 fps；4 相机 480×640 AV1 | S7, S11 | 高（官方 info.json 汇总） |
| 单任务规模 | 约 970–1,533 集；Unlock 970 / 420,522 帧；HangCup 1,043 / 194,564 帧 | S8, S10 | 高 |
| 特征语义 | lower_body 15 = 双腿 12 + waist 3；pivot 7 = `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`；base_command 4 = `[vx, vy, angle_z, height]`；waist_action_joint 3；EE pose 在 base/torso 两套坐标 | S8, S9 | 高 |
| pivot 实际值 | Unlock `[0,0,0,0,0.15,0,0.7166]`；Conveyor/Fruit `[0,0,0,0,0.15,0,0.74]`；FoldTowel `[0,0,0,0,0,0,0.74]` | S8, S9, S29 | 高；说明桌面任务中几乎恒定 |
| G1 平台 | 29-DoF（2×6 腿 + 3 waist + 2×7 臂）；`base_cmd = [vx, vy, wz, yaw, pitch, roll, height]`；height 0.30–0.74 m；遥操作 pivot/base 姿态命令范围 yaw ±2.2、pitch 0–1.3、roll ±0.4；关节限位 waist yaw ±2.618、roll/pitch ±0.52 | S12, S13, S25 | 高/中高；pivot 与 base_cmd 的精确映射需实测 |
| Wall-OSS-0.5 | 4B（3B VLM + action expert）；20+ 具身；60.5% 真机任务进度；Pencil Case Packing 18.5%、Charger Plugging 9%（零样本）、Towel Folding 10%；单帧输入、固定 26 维动作 | S14 | 高（论文） |
| DreamZero | 14B 自回归视频扩散 WAM；7 Hz 实时闭环；零样本泛化 2×；UniBot 第 3（27.9%） | S15, S3 | 高 |
| MolmoAct2 | action reasoning + 自适应深度；8 个真机任务平均 50.1%；bimanual/mobile YAM；UniBot 第 1（29.7%） | S16, S3 | 高/中（榜单别名与论文的对应为推断） |
| 全身 loco-manipulation | WholeBodyVLA 78%（3 任务）；HAF-VLA 68.3% vs π0.5 53.3%（6 任务）；OpenHLM 关节级全身遥操作；HumiAct 10 Hz chunk / 50 Hz refs | S17–S20 | 高（论文）；不是 UniBot 成绩 |
| 共享控制 | SAPS 动作级混合 77.4% vs 全自主 8.3%；能力感知仲裁 92% vs 手动 83%；Assistron 相位感知；BlenDAgger 混合采数据 | S21–S24 | 高（论文）；有人类输入，需迁移 |
| 未来移动操作 | 官方报道称 DAPTO 后续版本可能扩展到移动操作、双臂协作、人机交互 | S27 | 中；媒体解读，非当前规则 |
| 数据可用性 | 早期公开子集很小，但当前集合已约 1k 集/任务；以当前 HF 为准 | S7, S11, S30 | 中高；S30 是较早观察 |

### 1.3 三条会改变策略的结论

1. **I-13 的 torque/1 kHz 假设必须删除。** 官方接口只有位置目标、chunk 级调用；所谓“力控”只能通过 `Δ = q_cmd − q_obs` 的接触代理和位置目标回退（虚拟阻抗）实现。任何声称 1 kHz 力矩闭环的方案都与接口不符。
2. **数据量不是主要瓶颈。** 32k 集已足够做 SFT；真正缺的是位置/背景/干扰物/未见物品/人为干扰的覆盖，以及接触相、双臂协调、可达性。预算应转向增强、共享控制、接口工程。
3. **pivot 是最便宜的结构性差异化。** 数据里几乎恒定，行为克隆会冻结；但 API 暴露 7 维，测试时可小幅调高度/俯仰/偏航。把它做成“按需微移动”，可以在不换基座、不增传感器的情况下扩展可达域和视角。

## 2. 榜单头部方案与瓶颈拆解

### 2.1 头部方案画像

| 排名 | 模型 / 用户 | 成功率 | 步骤分 | 可能家族 | 优势 | 可能瓶颈 |
|---|---|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | MolmoAct2（action reasoning + 自适应深度） | 空间推理、OOD、真机迁移 | 接触终态、chunk 级开环、是否用 pivot 未公开 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | Wall-OSS-0.5（4B，VLM + action expert） | 20+ 具身预训练、工程成熟 | 单帧输入、固定 26 维动作、精细双手/可变形弱 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | DreamZero WAM（14B 视频扩散） | 视频-动作联合、零样本泛化 | 7 Hz 闭环、视频误差直接变动作误差、重 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | Spirit-v1.5 | 开放多样数据 | 接触相、精度 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | DM0（2B，空间 CoT） | 轻量、embodied-native | 精度段、长程 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | π0.5 系 | 通用 VLA、数据规模 | 接触/恢复 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | GigaBrain-0.5M*（world-model RL） | 长程提升 | 实时性、接触相 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | GR00T N1.5/1.7 | 通用人形、生态 | 精度、长程 |

> 注：模型家族按公开论文与命名推断，非官方技术报告；榜单别名不保证与论文一一对应。头部是否使用 pivot/全身控制，公开材料未说明；从数据分布与接口形态推断，最可能是冻结。

### 2.2 六个共同瓶颈 + 两个被低估的维度

1. **终态接触相（最大）**：步骤分普遍高于成功率，Plug / Syringe / Unlock / Zip / Test Tube / Stationery 等接触密集任务显著低于均值；最后 1–3 cm、最后 1–2 个自由度是主要失败点。
2. **长程复合与恢复**：32 个任务多为多阶段；失败后单体 VLA 倾向继续错误计划，缺少“检测 → 回退 → 重新组合”。
3. **位置/背景/未见物品**：固定视角、固定基座、固定高度；对象位置一变，可达域和腕相机视野就不够。
4. **人为干扰**：训练数据没有人类进入工作空间的样本；评测五类轴之一，头部方案很可能接近 0。
5. **Chunk 级开环 / 延迟**：API 一次返回一个 chunk，执行完才回调；没有 1 kHz 快环。重模型（14B / 7 Hz）在远程 API 上更吃亏。
6. **单模型多任务干扰**：32 任务共享一个 checkpoint，任务间梯度冲突/技能干扰；需要条件计算而不是任务级切换。
7. **全身自由度被冻结**：`pivot[7]` 在数据中几乎恒定，行为克隆学成“不动”；但接口允许高度/俯仰/偏航调整。这是“移动操作”在当前赛制下唯一能兑现的形态。
8. **力觉缺失**：没有 torque/force/tactile；`Δ = q_cmd − q_obs` 是唯一免费的接触代理，但它是位置误差，不是真力。

### 2.3 我们的切入点（瓶颈 → 模块）

| 瓶颈 | I-14 模块 | 机制 |
|---|---|---|
| 终态接触相 | Δ 接触代理 + 虚拟阻抗 + chunk 编辑器 | Δ 检测接触/滑移；目标回退而非发力矩；接触相减小步长 |
| 长程/恢复 | 技能语法 + skill-MoE + 恢复技能 | 技能 token、pre/post、失败检测、retreat/regrasp/adjust_body |
| 位置/背景/未见 | pivot 微移动 + 数据增强 + VLA 语义先验 | 高度/俯仰/偏航按需调整；copy-paste/视角扰动；强语义骨干 |
| 人为干扰 | 人机让行 + 合成人手数据 | 检测人靠近 → 暂停/微退/等待 → 恢复；训练期贴人手 |
| Chunk/延迟 | 3–4B VLA + T_a=4 + chunk 编辑器 + 共享后端 | 控制单次 chunk 风险；p95 监控；端口隔离 |
| 多任务干扰 | 单模型 skill-MoE / 条件计算 | 一个 checkpoint 内路由；合规回退单头 + skill embedding |
| 全身冻结 | 全身微移动 QP | 用 pivot 的高度/俯仰/偏航做粗定位；手臂做精定位 |
| 无力觉 | Δ 接触代理 | 位置误差当外力代理；自由段基线校准 |

## 3. 创新点清单（持续迭代）

### 3.1 继承 / 修剪表（第 6 轮 → 第 7 轮）

| 第 6 轮要素 | 本轮状态 | 原因 / 处理 |
|---|---|---|
| I-13 力矩控制 / 1 kHz 两时标 | **删除** | 官方 API 无 torque 动作、无快时标回调；只保留 chunk 级位置目标 |
| I-13 工具调用（function calling） | **降级为内部技能 token** | API 没有函数调用语义；技能 token 仍在单模型内做条件计算 |
| I-13 watchdog / 急停阻抗 | **改写** | 没有低层力矩环；改为 chunk 级安全过滤、hold/retreat、pivot 回默认 |
| 音频 / 力觉 / 触觉 | **继续删除** | API 无这些观测；数据 `has_audio: false` |
| 14B 视频 WAM 实时主线 | **降级** | DreamZero 14B / 7 Hz 排第 3；3–4B VLA + 共享控制更稳 |
| I-12 joint-drive + Δ | **保留** | 无力觉下最便宜的外力代理；改为 chunk 级虚拟阻抗 |
| I-12 技能语法 + skill-MoE | **保留并扩展** | 增加 adjust_body/yield/handoff；单 checkpoint 条件计算 |
| I-12 铰接轴 / 残差 RL | **保留** | Unlock/Zip/Plug/Syringe 仍有效；残差小幅度、门控 |
| I-12 恢复技能 | **保留并升级** | 加入全身状态、双臂角色、人机让行 |
| pivot / 全身微移动 | **新增 P0** | 数据中恒定，但 API 暴露；测试时按需调整 |
| 双臂角色共享 | **新增 P0** | 双手协调是官方重点；单体 VLA 缺显式角色 |
| 人机让行 | **新增 P1** | 五类泛化之一；合成数据可补 |
| Chunk 编辑器 | **新增 P0** | chunk 级开环是硬约束；固定 T_a 下只能靠编辑器保安全 |

### 3.2 I-14 子创新点清单

| ID | 创新点 | 动机（瓶颈） | 与现有方案的差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| **I-14.1** | pivot 全身微移动 QP | 位置泛化、可达域、视角、接触粗定位 | 头部大概率冻结 pivot；我们把 height/pitch/yaw 做成按需调整的全身粗定位 | 高：pivot 语义与 G1 base_cmd 对齐；数据确认默认值；MuJoCo 可验证 | G1 URDF、MuJoCo/Isaac、CPU QP；无需新数据 | 标定 pivot → 建 QP → 触发条件 → 仿真 → 单任务真机 → 门控 | pivot 被忽略/不稳；模型不匹配；桌面碰撞 |
| **I-14.2** | 共享权威仲裁 + chunk 编辑器 | chunk 级开环、VLA 自信错误、接触/延迟 | 头部是固定策略；我们把 VLA 置信度、接触、可达、可见性、人存在做成权威分配 | 高：确定性仲裁；置信度来自 value/ensemble；chunk 编辑器纯规则 | 3–4B VLA + 小置信度头；CPU | 置信度标签 → 仲裁 → 编辑器 → 消融 | 抖动；误判；延迟 |
| **I-14.3** | 双臂角色共享 | 双手协调任务；双臂互相干扰 | 头部单体 VLA 输出 14 维；我们加角色 token + 相对位姿约束 | 高：规则版可先跑；数据有双手任务；弱标签可训 | VLA head、QP 约束、1–2 GPU | 角色标签 → 规则分配 → 约束 → 仿真/真机 → 蒸馏 | 角色切换抖动；标签噪声 |
| **I-14.4** | 人机让行 + 合成人手 | 人为干扰轴；训练无人类样本 | 头部没有显式让行；我们用合成人手 + VLA 头 + 确定性触发器 | 中高：2D 合成容易；真机域差需验证 | 手数据集/渲染、增强 CPU/GPU、1–2 GPU | 贴人手 → 标注 → 训练 → 仿真 → 真机 → 门控 | 域差；误报；过度暂停 |
| **I-14.5** | 位置/背景/干扰物/视角增强 | 五类泛化中的三类；固定视角 | 头部可能做基础增强；我们把 SAM/GroundingDINO copy-paste、透视/裁剪、pivot 视角扰动做成流水线 | 高（2D）；中（3D 视角） | 训练期分割/检测模型、CPU/GPU；MuJoCo 小规模 | 流水线 → 增强 → SFT → 消融 | 合成不真实；过拟合 |
| **I-14.6** | 能力置信度 / 潜在价值头 + 蒸馏 | 仲裁需要置信度；单模型合规 | 头部用固定策略；我们在 VLA 内加 progress/success 头，并把 QP 修正蒸馏回 VLA | 中：标签来自 episode；小头；蒸馏需调 | 1–2 GPU；无额外推理模型 | 标签 → 训练 → 校准 → 蒸馏 → 门控 | 校准差；分布漂移 |
| **I-14.7** | 接口/延迟工程 | 远程 API、N 端口、chunk | 头部重模型；我们用 3–4B、T_a=4、共享后端、端口隔离、p95 监控 | 高 | 推理 GPU；工程 | 基准 → 批处理 → 隔离 → 监控 → 提交 | 并发抖动；超时 |

### 3.3 优先级与依赖

```
P0（先做，独立保值）
  I-14.1 全身微移动 QP
  I-14.2 共享权威仲裁 + chunk 编辑器
  I-14.3 双臂角色共享（先规则版）

P1（P0 有信号后）
  I-14.4 人机让行 + 合成人手
  I-14.5 位置/背景/干扰物/视角增强

P2（放大器）
  I-14.6 能力置信度 / 潜在价值头 + 蒸馏
  I-14.7 接口/延迟工程（贯穿始终）
```

**依赖**：I-14.2 依赖 I-14.1 的 QP 输出；I-14.3 可与 I-14.1 共享 QP；I-14.4 依赖 I-14.5 的合成流水线；I-14.6 依赖 I-14.2 的置信度标签。若 I-14.1 被证伪，I-14.2/3/4 仍可独立成立。

## 4. I-14 系统设计

### 4.1 总体架构

```
4×RGB + language + q(14) + lower_body(15) + EE poses + Δ history
                 │
                 ▼
   [Base VLA 3–4B: Wall-OSS-0.5 / MolmoAct2 / DM0]
     - 视觉/语言/本体编码（4 相机，320×240；时序叠帧）
     - 输出：双臂 joint chunk (T_a×14)、gripper (T_a×2)
             skill token、confidence c、mobility request m
                 │
                 ▼
   [Shared-Authority Arbiter]
     - 输入：c、Δ、reach margin、visibility、human presence、progress
     - 输出：α（VLA 权威）；低 α → assist mode
                 │
                 ▼
   [Whole-Body Micro-Mobility QP]
     - 变量：Δq_arm、v_base、Δyaw/Δpitch/Δroll/Δheight
     - 约束：关节限位、height 0.30–0.74、waist 范围、桌面/自碰撞、CoM、trust region
     - 输出：q_arm_cmd、pivot_cmd
                 │
                 ▼
   [Bimanual Role Layer]
     - 角色：L/R lead、stabilize、handoff
     - 相对位姿约束；平滑切换
                 │
                 ▼
   [Chunk Editor]
     - 首步安全检查、尾部截断、hold/插值、限 jerk、pivot 渐变
                 │
                 ▼
   action dict: arms/EE + grippers + pivot + meta.token
```

### 4.2 数据流与状态

- **输入**：4 路 RGB（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）、language、双臂 joint 7+7、EE pose 6+6、夹爪 1+1、lower_body 15、上一 chunk 的 `q_cmd`、Δ 历史（最近 8–16 帧）、技能/角色/权威状态。
- **输出**：`action.left_arm`、`action.right_arm`、`action.left_gripper`、`action.right_gripper`、`action.pivot`；形状 `(T_a, ...)`；`control_space="joint"`。
- **状态**：`last_cmd`、`delta_hist`、`skill_state`、`progress`、`role_state`、`authority_state`、`human_state`、`pivot_state`、`chunk_buf`；`reset()` 全部清空。
- **频率**：按数据集 30 fps 推断；`T_a=4`（约 133 ms）为默认；每次 `get_action` 重新规划。
- **注意**：API 不提供 `q̇`，只能用 `Δq/Δt` 近似速度；不要假设低层力矩/阻抗。

### 4.3 基座 VLA

- **候选**：
  - **Wall-OSS-0.5**（4B，20+ 具身，工程成熟，单帧输入/固定 26 维动作是弱点）；
  - **MolmoAct2**（榜首家族，action reasoning + 自适应深度，真机 50.1%，但参数量/延迟需确认）；
  - **DM0**（2B，轻量，适合多端口）。
- **选择原则**：优先 3–4B；若 MolmoAct2 过大，用其做教师蒸馏到 3–4B；若延迟吃紧，用 DM0 + 更强共享控制。
- **输入编码**：4 相机 resize 到 320×240（头）和 160×120/224×224（腕）；language tokenizer；proprio MLP；Δ 历史 1D conv/MLP；上一 chunk action encoder；时序叠帧 `[-8,-4,0]` 或 `[-4,-2,0]`（缓解 Wall-OSS-0.5 的单帧限制）。
- **输出头**：
  - 双臂 joint chunk `(T_a,14)` + gripper `(T_a,2)`；
  - skill logits（~18 类）+ skill params；
  - confidence head（success/progress/value）；
  - mobility request（height/pitch/yaw 的期望方向或标量，供 QP 参考）；
  - human presence / yield head（可选，与 I-14.4 共用）。
- **为什么 joint 不是 EE**：joint 保留 Δ 信号；EE 由评测器做 IK，丢失关节级接触信息。若 IK 不稳，退化 EE + 关节阻抗，但主路径 joint。
- **训练**：32 任务 SFT（行为克隆 + flow matching/regression）；技能 token 由离线分割/规则提供；辅助头联合训练；最后 LoRA/全参微调。

### 4.4 全身微移动层（pivot / QP）

**目标**：在不 destabilize 的前提下，用 pivot 的高度/俯仰/偏航（必要时小范围 base 平移）让 VLA 的目标保持可达、可见，并在接触相提供“身体粗定位、手臂精定位”。

**变量**：`Δq_arm ∈ R^14`、`v_base = [vx, vy, wz]`、`Δξ = [Δyaw, Δpitch, Δroll, Δheight]`。

**QP**：

```
min_{Δq, Δξ}  || W_a (J_a Δq + J_b Δξ − Δx_des) ||²
             + λ_q ||Δq||² + λ_b ||Δξ||²
             + λ_h (h − h_ref)² + λ_p (p − p_ref)² + λ_y (y − y_ref)²
s.t.  q_min ≤ q + Δq ≤ q_max
      |Δq| ≤ Δq_max,  |v_base| ≤ v_max,  |Δξ| ≤ Δξ_max
      h ∈ [0.30, 0.74],  y ∈ [−2.2, 2.2],  p ∈ [0, 1.3],  r ∈ [−0.4, 0.4]
      CoM(q, ξ) ∈ support polygon − margin
      dist(EE, table) ≥ d_min
      自碰撞/桌面近似约束
      ||Δq|| ≤ ε_trust
```

**触发条件**（任一）：

- 目标 EE 到工作空间边界的裕度 < 5 cm；
- 目标在腕相机中不可见/偏离中心超过阈值；
- EE 跟踪误差 `||x_des − x_obs||` 连续 2 个 chunk 超阈值；
- 接触相 Δ 持续偏大，需要调整身体姿态。

**默认**：不触发时 pivot 保持数据集默认（pitch 0.15、height 0.72/0.74），避免无谓风险。

**分阶段**：

1. 只调 height（最安全）；
2. 加 pitch（改善俯视/仰视和可达）；
3. 加 yaw（侧向可达）；
4. 最后才考虑小范围 vx/vy（需桌面/障碍确认）。

**安全**：小步长、斜坡、可回退；QP 不可行 → 回退 VLA 原始目标；若连续 2 次调整后 EE 误差变大 → 回默认 pivot。

### 4.5 共享权威仲裁器

**输入特征**：

- `c`：VLA 置信度（value/progress 头、ensemble 方差、action dispersion）；
- `Δ`：接触代理（归一化、自由段基线校准）；
- `r_reach`：可达裕度（FK/工作空间）；
- `r_vis`：目标可见性（腕相机 ROI/光流/分割）；
- `human`：人靠近末端/桌面的概率；
- `stagnation`：progress 停滞步数；
- `phase`：技能阶段（接近/抓取/运输/接触/放置）。

**仲裁**：

```
α_t = σ(w0 + w1·c + w2·r_reach + w3·r_vis
        + w4·(1−contact) − w5·human − w6·stagnation)
α_t = β α_{t−1} + (1−β) α_t
```

- `α` 高 → VLA 主导，QP 只做安全过滤；
- `α` 低 → assist 模式：`reach_adjust`、`view_adjust`、`stabilize`、`retreat`、`yield`、`regrasp`；
- 滞回：`α < 0.35` 连续 2 chunk 进入 assist；`α > 0.6` 连续 3 chunk 交还；
- 平滑：动作目标按 α 混合，避免突跳。

**assist 模式**：

| 模式 | 触发 | 行为 |
|---|---|---|
| `reach_adjust` | 可达裕度低 | QP 调 height/pitch/yaw/base，把目标拉回工作空间 |
| `view_adjust` | 腕相机看不到目标 | 调 height/pitch/yaw，改善视角；必要时小范围 base |
| `stabilize` | 接触/滑移/置信度低 | 保持当前位姿，减小速度，夹爪保持 |
| `retreat` | Δ 突增/卡阻 | 沿 −Δ 微退，必要时松爪/重抓 |
| `yield` | 人靠近 | 暂停、微退、等待；人离开后恢复 |
| `regrasp` | 连续失败/滑移 | 重新接近、换抓取点/换手 |

### 4.6 双臂角色共享

**角色**：`L_lead`、`R_lead`、`L_stabilize`、`R_stabilize`、`both`、`handoff`。

**规则版（先跑）**：

- 一侧夹爪闭合且 EE 位置稳定 → 该侧 `stabilize`，另一侧 `lead`；
- 两侧都在动 → `both`，用任务先验（如 FoldTowel 交替、PackBag 一侧撑袋）；
- 滑移（Δ 突增）或遮挡 → 切换 lead；
- 换角色时用 2–3 帧平滑混合，避免抖动。

**学习版（可选）**：

- VLA 加角色 logits，条件在共享 latent + 任务语言 + 夹爪/Δ；
- 弱标签来自规则版/任务语义；蒸馏回 VLA；
- 训练时随机角色，增强鲁棒性。

**相对位姿约束**：

```
|| T_L^{-1} T_R − T_LR* || ≤ ε_role
```

- 稳定臂保持相对桌面/物体的位姿；
- 主导臂跟踪 VLA 目标；
- `handoff` 时两臂共同持物，约束相对位姿不变。

**适用任务**：FoldTowel、PackBag、ArrangePlates、HangCup、OrganizeBookshelf、ToolboxStorage、StoreCups 等。

### 4.7 人机让行

**检测**：

- VLA `human_presence` 头：训练时把人手/手臂贴进桌面图像，随机位置/姿态/光照/运动模糊；输出 `h_t`；
- 确定性触发器：工作空间附近大幅视觉变化 + Δ 突增 + progress 停滞；
- 近距离阈值：只关心末端/桌面附近的人，不是整个画面。

**行为**：

```
if h_t > 0.5 or trigger:
    a_t = safe_yield()   # 暂停、微退、夹爪保持、pivot 保持
    wait until h=0 for N chunks and workspace clear
    replan from current obs
```

- 若正持物：保持夹爪，微退，不松手；
- 若人挡在目标前：等待，不绕行（避免不可预测）；
- 恢复后从当前观测重规划，不继续旧 chunk。

**数据**：训练期合成人手；真机用确定性触发器兜底；评测时“人为干扰”轴直接受益。

### 4.8 Chunk 编辑器与相位感知

**约束**：`action_chunk_size` 全局固定；评测器执行完整个 chunk 才回调。没有 chunk 内反馈。

**默认**：`T_a=4`（30 Hz 下约 133 ms）；消融 `T_a=1/2/4/8`。

**编辑器**：

1. 对每个 step 检查关节限位、速度、加速度、桌面距离、自碰撞、pivot 范围；
2. 首步不安全 → 替换为 hold/安全目标；
3. 尾部预测不安全 → 截断，剩余步用 hold/插值；
4. 平滑：最小 jerk、限 jerk；chunk 边界 2–3 帧混合；
5. pivot 变化：在 chunk 内斜坡，不突跳；
6. 接触相：减小步长、增大虚拟柔顺（目标回退），不发力矩；
7. 输出前 clamp + shape/dtype 校验 + token。

**相位感知**：

- 接近/运输：允许较大步长；
- 抓取/插入/铰接：减小步长、增加回退、缩短有效动作长度；
- 放置/倒液：慢速、保持姿态、监控 Δ。

### 4.9 Δ 接触代理与虚拟阻抗

**定义**：

```
Δ_t = q_cmd(t−1) − q_obs(t)            # 14 维，按关节归一化
Δ_contact = Δ − Δ_free                 # 自由段基线校准
c_t = 1[ ||Δ_contact||_W > θ_skill ]   # 接触/卡阻
```

**虚拟阻抗**（位置目标整形，不是力矩）：

```
q_cmd = q* − α_s · Δ_contact
```

- 自由段 `α_s=0`；
- 抓取 `α_s=0.1–0.2`；
- 插入/铰接 `α_s=0.3–0.6`；
- 倒液/拉链 `α_s=0.5–0.8`。

**用途**：接触检测、滑移检测、仲裁输入、角色切换、chunk 减速。

**限制**：Δ 含跟踪滞后、摩擦、重力补偿误差；必须按任务/关节做自由段基线；中值滤波去抖；不要把它当真力。

### 4.10 技能语法、恢复与残差

**技能库**（承接 I-12，约 20+ 个）：

- 接近/抓取：reach、grasp、lift、regrasp；
- 运输/放置：transport、align、place、insert；
- 接触/铰接：pull、push、rotate、turn、press、pull_tab、zip、pour；
- 双手/交接：handoff、stabilize；
- 恢复/全身：recover、retry、reorient、wait、adjust_body、yield。

**技能语法**：每个技能有 `pre`、`post`、`params`、`next`；新增全身条件（可达裕度、可见性、人存在、角色）。

**单模型 skill-MoE**：共享 VLA 骨干；action head 分 skill-specific expert（轻量 MLP/LoRA）；router 按 skill token + 特征选 top-1/2；一个 checkpoint；若合规争议，退化单头 + skill embedding（FiLM/AdaLN）。

**恢复**：progress 停滞、Δ 持续超阈值、对象丢失、夹爪滑移、技能超时 → `retreat`/`regrasp`/`adjust_body`/`yield`；两次失败回安全姿态。

**残差**：演示监督 + 仿真 RL + 蒸馏；零初始化、有界、门控；只在接触/铰接技能启用；自由段关闭。

### 4.11 数据与训练策略

**基座 SFT**：

- 32 任务、joint 动作、4 相机、320×240、时序叠帧；
- 8×A100/H100，3–5 天；LoRA 2–3 天；
- 损失：动作回归/flow matching + 辅助头（skill、confidence、mobility、human）。

**辅助标签**：

- skill：离线分割/规则/LLM 标注；
- confidence：episode 成功/进度、未来窗口的 success/value；
- mobility：可达裕度启发式（replay/sim）；
- human：合成人手位置/是否进入工作空间；
- role：规则版/任务语义弱标签。

**数据增强**：

1. **位置/背景/干扰物**：SAM/GroundingDINO 分割 + copy-paste；随机背景/光照/颜色；干扰物贴图；透视/裁剪/缩放。
2. **视角/高度**：透视变换、随机裁剪、轻微旋转；模拟 pivot 高度/俯仰变化；不做重渲染。
3. **人手干扰**：公开手数据集或渲染手臂贴进桌面；随机位置/姿态/运动模糊；标 `yield`。
4. **全身反事实**（可选）：MuJoCo 中改变 pivot height/pitch，IK 保持 EE 轨迹；用于 QP 验证和小规模 pivot 头训练；不大规模渲染。
5. **共享控制采数据**（可选）：BlenDAgger 式混合策略与遥操作，采纠正样本；蒸馏回 VLA。

**蒸馏**：

- 把 QP/assist 的修正蒸馏到 VLA 的辅助头/动作头；
- 推理时 QP 只做安全过滤；若蒸馏成功，可减少 QP 干预；
- 单 checkpoint，不引入第二模型。

### 4.12 接口工程与延迟

- **端口**：N 个连续端口从 8765；共享后端 + per-port 状态隔离；并发请求不互相阻塞。
- **模型**：3–4B bf16；4 相机 320×240；视觉 token 压缩；`T_a=4`。
- **延迟目标**：p95 < 0.6D（D 未知；内部目标 < 100 ms）；监控 p50/p95/p99。
- **工程**：预热；预分配 buffer；`get_action` 内不做磁盘 IO/动态分配；图像预处理异步；批处理多 port；异常回退到上一安全 chunk。
- **校验**：输出前 clamp、shape/dtype、token、NaN、限位；动作平滑度/jerk 监控。
- **不做**：1 kHz 环、torque 动作、外部云调用、在线 RL。

### 4.13 合规设计

- **一个策略类、一个 checkpoint**；skill-MoE/角色/置信度头是同一计算图内的条件计算。
- **确定性模块**：QP、仲裁、chunk 编辑器、规则角色、确定性人检测是后处理/安全层，不是独立学习策略；若使用学习的人检测头，放进 VLA 或蒸馏。
- **无 torque/force/tactile/audio 假设**；只用官方观测。
- **无任务级权重切换、无外部模型/云调用、无在线 RL**。
- **pivot 安全**：默认数据集值；小幅度、可回退；不针对评测器特判。
- **reset 清空**：所有跨 episode 状态清零；不缓存评测答案。
- **可复现**：固定 seed、记录配置、保留消融；按要求提供模型卡/数据说明。

## 5. 伪代码

### 5.1 策略类

```python
class SHAREWBPolicy:
    def __init__(self):
        self.vla = load_vla("walloss|molmoact2|dm0")   # 3–4B, single checkpoint
        self.qp = WholeBodyQP(g1_urdf, limits, pivot_ranges)
        self.arbiter = SharedAuthority(...)
        self.roles = RoleAllocator(rule_based=True)
        self.editor = ChunkEditor(T_a=4)
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [-8, -4, 0],
                "observation.images.cam_right_high": [-8, -4, 0],
                "observation.images.cam_left_wrist": [-4, -2, 0],
                "observation.images.cam_right_wrist": [-4, -2, 0],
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
                "observation.images.cam_left_wrist": [160, 160],
                "observation.images.cam_right_wrist": [160, 160],
            },
            "action_chunk_size": 4,
            "token": self.token,
        }

    def reset(self):
        self.last_cmd = None
        self.delta_hist = []
        self.skill = "reach"
        self.progress = 0
        self.role_state = None
        self.authority = 1.0
        self.human_state = 0
        self.pivot_state = default_pivot()   # pitch 0.15, height 0.72
        self.chunk_buf = None

    def get_action(self, obs):
        # 1) 预处理
        imgs = preprocess(obs.images)
        q = concat(obs.left_arm, obs.right_arm)
        g = concat(obs.left_gripper, obs.right_gripper)
        lb = obs.lower_body
        delta = compute_delta(self.last_cmd, q) if self.last_cmd else zeros(14)
        self.delta_hist = update(self.delta_hist, delta)

        # 2) VLA
        feat, skill_logits, q_plan, g_plan, conf, mob, human = self.vla(
            imgs, obs.language, q, g, lb, delta, self.last_cmd
        )
        self.skill = route_skill(skill_logits, self.skill, self.progress)

        # 3) 人机让行优先
        if human > 0.5 or human_trigger(obs, delta, self.progress):
            assist = "yield"
            self.authority = 0.0
        else:
            # 4) 共享权威
            alpha = self.arbiter(
                conf, delta, reach_margin(q_plan, q),
                visibility(imgs, q_plan), human, self.progress
            )
            self.authority = smooth(self.authority, alpha)
            assist = None
            if self.authority < 0.35:
                assist = choose_assist(self.skill, delta, q_plan, q)

        # 5) 全身 QP
        q_cmd, pivot_cmd = self.qp.solve(
            q, q_plan, self.pivot_state, assist, self.authority
        )

        # 6) 双臂角色
        roles = self.roles.assign(q, g, delta, self.skill, self.role_state)
        q_cmd = apply_role_constraints(q_cmd, roles, q_plan)
        self.role_state = roles

        # 7) chunk 编辑器
        action = self.editor.build(
            q_cmd, g_plan, pivot_cmd, self.last_cmd, self.skill, delta
        )
        self.last_cmd = action["action.left_arm"][0]  # etc.
        self.pivot_state = pivot_cmd
        self.progress = update_progress(self.skill, obs, delta)
        return action
```

### 5.2 全身 QP（简化）

```python
def solve(self, q, x_des, pivot, assist, alpha):
    # 只在需要时启用全身自由度；否则 pivot 默认
    if assist not in ("reach_adjust", "view_adjust") and alpha > 0.6:
        return q_target_from_vla(), pivot

    # 变量：dq (14), dxi (7: vx,vy,wz,dyaw,dpitch,droll,dheight)
    H, f = build_qp_cost(q, x_des, pivot, assist, alpha)
    A, b = build_constraints(q, pivot)  # 限位、height、waist、CoM、桌面、trust region
    sol = osqp.solve(H, f, A, b)
    if not sol.feasible:
        return q_target_from_vla(), pivot
    q_cmd = q + sol.dq
    pivot_cmd = pivot + sol.dxi
    return q_cmd, pivot_cmd
```

### 5.3 仲裁与角色

```python
def arbitrate(conf, delta, reach, vis, human, progress):
    x = w0 + w1*conf + w2*reach + w3*vis + w4*(1-contact(delta)) \
        - w5*human - w6*stagnation(progress)
    return sigmoid(x)

def assign_roles(q, g, delta, skill, prev):
    if prev is None:
        # 规则：闭合且稳定的一侧为 stabilizer
        closed_l = g[0] < close_threshold
        closed_r = g[1] < close_threshold
        if closed_l and not closed_r: return ("L_stabilize", "R_lead")
        if closed_r and not closed_l: return ("R_stabilize", "L_lead")
        return task_prior(skill)
    if slip(delta) or occluded():
        return swap_leader(prev)
    return prev
```

### 5.4 训练/蒸馏

```python
# Stage A: 32-task SFT
for batch in unibot_32:
    loss = action_loss(vla(batch), batch.action)
    loss += aux_skill_loss + aux_conf_loss + aux_mobility_loss + aux_human_loss
    update(vla, loss)

# Stage B: 数据增强（位置/背景/干扰物/人手/视角）
for batch in augment(unibot_32):
    loss = action_loss(vla(batch), batch.action)
    update(vla, loss)

# Stage C: QP/assist 蒸馏（可选）
for batch in replay_with_qp:
    teacher = qp_assist_target(batch)
    student = vla.assist_head(batch)
    loss = mse(student, teacher) + action_loss(vla(batch), batch.action)
    update(vla, loss)
```

## 6. 关键数学

### 6.1 Δ 接触代理

准静态位置控制下，指令与到位的差近似外力/卡阻的代理：

```
Δ = q_cmd − q_obs
Δ_contact = Δ − Δ_free
c_t = 1[ ||Δ_contact||_W > θ_skill ]
```

注意：Δ 不是力矩；它包含跟踪滞后、摩擦、重力补偿误差。自由段基线 `Δ_free` 必须按任务/关节校准；用中值滤波去抖。

### 6.2 虚拟阻抗（位置目标整形）

```
q_cmd = q* − α_s · Δ_contact
```

`α_s` 按技能调：自由 0；抓取 0.1–0.2；插入/铰接 0.3–0.6；倒液/拉链 0.5–0.8。它不是力矩命令，只是让目标在接触时“退一点”。

### 6.3 全身 QP

```
min  ||W_a(J_a Δq + J_b Δξ − Δx_des)||²
     + λ_q||Δq||² + λ_b||Δξ||²
     + λ_h(h−h_ref)² + λ_p(p−p_ref)² + λ_y(y−y_ref)²
s.t. q_min ≤ q+Δq ≤ q_max
     |Δq| ≤ Δq_max, |Δξ| ≤ Δξ_max
     h ∈ [0.30, 0.74], y ∈ [−2.2, 2.2], p ∈ [0, 1.3], r ∈ [−0.4, 0.4]
     CoM ∈ support polygon − margin
     dist(EE, table) ≥ d_min
     ||Δq|| ≤ ε_trust
```

`J_a` 手臂雅可比，`J_b` base/躯干雅可比；`Δξ` 为 pivot 增量。QP 在 chunk 级求解，CPU 足够。

### 6.4 共享权威

```
α_t = σ(w0 + w1 c + w2 r_reach + w3 r_vis + w4(1−c_t)
        − w5 h − w6 s)
α_t = β α_{t−1} + (1−β) α_t
```

`c` 置信度，`r_reach` 可达裕度，`r_vis` 可见性，`c_t` 接触，`h` 人存在，`s` 停滞。`α` 低 → assist；`α` 高 → VLA。

### 6.5 双臂相对位姿约束

```
|| T_L^{-1} T_R − T_LR* || ≤ ε_role
```

`T_LR*` 为任务期望的相对位姿（如袋口宽度、毛巾角相对位置）；稳定臂保持，主导臂跟踪 VLA。

### 6.6 人机让行

```
yield_t = 1[ h_t > 0.5 or trigger_t ]
a_t = yield_action()  # pause, retract, hold gripper
resume if h_{t:t+N} = 0 and workspace_clear
```

### 6.7 Chunk 安全

```
for k in 0..T_a−1:
    if unsafe(a_k) or k > k_safe:
        a_k = hold(a_{k−1})
    a_k = smooth(a_k, a_{k−1})
```

`unsafe` 包含关节限位、速度、加速度、桌面距离、自碰撞、pivot 范围。

## 7. 实验设计与门控

### 7.1 数据与任务分组

- **全部**：32 任务；训练/留出按任务 + 对象 + 背景分组，避免泄漏。
- **接触密集**：Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote。
- **铰接**：Unlock、ZipUp、PlugCharger、DisconnectEthernet、Syringe、RemovePinnedNote。
- **长程/双手**：FoldTowel、PackBag、OrganizeBookshelf、ArrangePlates、ToolboxStorage、StoreCups、HangCup。
- **位置/背景/未见**：按五类泛化轴构造留出集。
- **人为干扰**：合成人手 + 真机调试。

### 7.2 基线与消融

| 基线 / 消融 | 目的 |
|---|---|
| I-12（joint + Δ + skill-MoE） | 继承基线 |
| 单体 VLA（Wall-OSS-0.5 / MolmoAct2 / DM0） | 头部风格基线 |
| 单体 + joint（无 Δ/无 QP） | 验证 joint 本身 |
| 单体 + Δ（无 QP） | 验证 Δ |
| 单体 + QP（无 pivot 移动） | 验证 QP 安全过滤 |
| 单体 + QP + pivot 高度 | 验证高度 |
| + pitch / + yaw / + base 平移 | 逐步验证移动性 |
| + 双臂角色 | 验证双手 |
| + 人机让行 | 验证干扰轴 |
| + 数据增强 | 验证泛化 |
| + 蒸馏 | 验证控制器内化 |
| T_a=1/2/4/8 | 延迟/反应性 |
| 320×240 vs 224×224 | 视觉分辨率 |

### 7.3 指标

- **主指标**：官方成功率、步骤分。
- **子集**：接触、铰接、长程/双手、位置/背景/未见、人为干扰。
- **过程**：Δ 接触 F1/AUROC；reach failure rate；QP 可行率；角色切换次数；人让行恢复率；残差幅度/饱和率；动作平滑度（jerk）；p50/p95/p99 延迟；NaN/超限次数。
- **统计**：每任务 ≥20 episodes；3 seeds；bootstrap 95% CI；配对比较；报告每任务胜率，不只均值。

### 7.4 门控

| 门 | 阶段 | 通过条件 | 不通过处理 |
|---|---|---|---|
| G0 | 离线/回放 | Δ 接触 F1 ≥0.8；QP 可行率 ≥99%；技能覆盖 ≥95% | 残差降级；QP 只做安全过滤 |
| G1 | 仿真 | pivot 调整使 reach 成功率 +10%；双手 +5%；无桌面碰撞 | 关闭移动性；保留双臂/让行 |
| G2 | 单任务真机 | 不低于基线；无失稳/超时；pivot 可回退 | 回默认 pivot；只保留 arm-only |
| G3 | 全量榜单 | 总分 > 基线；接触/双手/干扰子集提升 | 回退 I-12 + 安全过滤 |

### 7.5 时间线

| 周 | 工作 | 产出 |
|---|---|---|
| 1 | API harness、数据审计、Δ 校准、pivot 标定、基座 SFT 启动 | G0 报告 |
| 2 | QP、chunk 编辑器、仲裁、双臂规则；仿真验证 | G1 报告 |
| 3 | 人机让行、合成人手、位置/背景增强；单任务真机 | G2 报告 |
| 4 | 全量 32 任务、消融、延迟/合规 | 提交候选 |
| 5–6 | 榜单迭代、失败分析、修剪 | 最终提交 |

## 8. 资源与算力

- **数据**：32 任务 / 33k 集 / 169 h / 18.28M 帧 / 4 相机；AV1 解码 CPU 开销需预估；迭代先用 8–12 任务子集（约 1/3），全量再上。
- **训练**：
  - 基座 SFT：8×A100/H100，3–5 天（LoRA 2–3 天）；
  - 增强/辅助头：1–2×A100，1–2 天；
  - QP/角色/仲裁：CPU，几乎零训练；
  - 人检测/蒸馏：1–2×A100，1–2 天；
  - 仿真验证：8×A100，2–3 天。
- **推理**：3–4B bf16 约 7–9 GB；单卡 L40S/A10G 可跑 2–4 port（视 batch/图像编码）；共享后端 + 端口隔离。
- **人力**：2–3 人（VLA 训练、控制/QP、工程/评测）。
- **硬件**：训练不需要 G1；真机调试用赛事评测时段；仿真用 MuJoCo/Isaac + G1 URDF。

## 9. 风险与缓解

| ID | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R1 | pivot 语义/安全未确认 | 调整被忽略/失稳/碰撞 | 默认数据集 pivot；先 height 后 pitch/yaw；小步、可回退；仿真+单任务真机；无增益关闭 |
| R2 | QP 模型不匹配 | 限位/平衡/桌面约束失真 | G1 URDF + 数据标定；trust region；不可行回退 VLA |
| R3 | 仲裁抖动 | 动作不连续/异常 | 滞回、平滑、限制切换频率 |
| R4 | 人检测误报 | 频繁暂停，成功率下降 | 近距离阈值、连续帧确认、确定性触发器兜底 |
| R5 | 合成人手域差 | 真机不识别 | 多样外观/光照/运动模糊；真机小样本校准 |
| R6 | 单模型合规 | 被判多模型 | QP/仲裁/编辑器确定性；人检测头放进 VLA；必要时蒸馏 |
| R7 | 双臂角色切换抖动 | 长程任务崩 | 规则版优先、平滑、两次失败回安全姿态 |
| R8 | 延迟/并发 | 评测超时/抖动 | 3–4B、T_a=4、共享后端、预热、p95 监控 |
| R9 | 过拟合 32 任务 | 泛化差 | 留出任务/对象/背景；增强；语义骨干 |
| R10 | 数据许可/解码 | 训练受阻 | 只用官方数据；遵守许可；AV1 解码预算 |

## 10. 合规性检查清单

- [ ] 一个策略类、一个 checkpoint；skill-MoE/角色/置信度头是同一计算图内的条件计算。
- [ ] QP、仲裁、chunk 编辑器、规则角色、确定性人检测是后处理/安全层，不是独立学习策略。
- [ ] 若使用学习的人检测头，已放进 VLA 或蒸馏；没有第二个模型/外部调用。
- [ ] 无任务级权重切换、无外部模型/云调用、无在线 RL。
- [ ] 只用官方观测（4 RGB + 本体 + language）；无 torque/force/tactile/audio 假设。
- [ ] `reset()` 清空所有跨 episode 状态。
- [ ] 输出形状 `(T_a, ...)`、token、control_space 正确；动作在限位内。
- [ ] pivot 默认数据集值；调整小幅度、可回退；不针对 evaluator 特判。
- [ ] 不硬编码隐藏评分/评测集答案。
- [ ] 记录配置/seed/消融；可按要求提供模型卡/数据说明。

## 11. 最值得押注

**把 VLA 的语义意图交给一个确定性的“全身共享权威层”——pivot 高度/俯仰/偏航的按需微移动、双臂角色分配、人机让行、chunk 编辑——而不是再训一个更大的端到端模型；这是在不换基座、不增传感器、不违反单模型约束下，最可能把榜首 29.7% 推过 35% 的杠杆。**
<!-- ARTIFACT:END -->

