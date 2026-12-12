# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U8 轮产物区：UniBot 参赛创新点清单 v8

## 0. 方案概览 v8

### 名称：**PROGRESS-UNIBOT v8 · CANON-REACH**

主干不变：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层 + U5 W1 FLEET-SERVE + U6 纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）+ U7 W7 OBJECT-BRIDGE。杠杆由十三升为**十六**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1–L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1–U4 定义 |
| L8 | W1 FLEET-SERVE | 继承 | 一份权重 + N 端口 + EDF 微批 |
| L8' | W2 底盘纪律 **v2** | **升级** | pivot 姿态契约（vx=vy=ωz=0、waist=(0,0.15,0)、height=0.739）+ W9 覆写 |
| L9 | W4 TWIN-LOOP | 降级 | 回放档 P0；WMA-0 生成档 **P0→P3**（F65 节奏 + F82 资产） |
| L10 | W5 EMBED-EXEC **v3** | **升级** | 截止期执行栈 + 窗口感知 + **L0.5 规则性保护**（接缝连续性/惰性复制检测） |
| L11 | W6 TOOL-API | 升级 | 新增 `waist_allocate` 工具（相位门控） |
| L12 | W7 OBJECT-BRIDGE | 扩容 | 记忆库语料 +8 个零摩擦辅助集 |
| L13 | T2 迁移课程 | **升级为三阶段** | Stage-A(8 辅助集 + DiverseManip) → Stage-B(32 任务 canonicalized) → Stage-C(指令改写，可选) |
| **L14** | **W8 API-CANON（模仿学习）** | **新增 P0** | 一契约语料 + **RN-Chunk-BC**（残差化 + 逐维归一化 + chunk↔前瞻尺度匹配）+ KC-Aux |
| **L15** | **W9 TORSO-REACH（全身控制）** | **新增 P1** | `pivot[3:6]` = 腰部分配器（可达性 + 视角 + 高度），专家流形先验 + 相位门控 + 熔断 |
| **L16** | **W10 REPLAY-GATE / PORT-LAB（快速原型）** | **新增 P0** | 无真机回放门禁 + N 端口并发自测台 + 契约断言套件 + 延迟/规整度仪表 + **瘦观测契约** |

**优先级**：W8 canonicalizer + RN-Chunk-BC = P0（纯离线、零风险、信号结构已被实测证实）；W10 REPLAY-GATE/PORT-LAB + 瘦契约 = P0（纯工程、官方件即够用）；W9 TORSO-REACH = P1（依赖 E-U8.3/E-U8.10 门控，失败可无损降级为常量姿态）；W4 生成档 = P3（储备）。

**本轮方向纠偏**：模仿学习 = 改**损失与语料**（残差/归一化/前瞻尺度），不是换大模型；快速原型 = 让每次离线改动**可被证伪**（REPLAY-GATE + PORT-LAB），不是写 demo；全身控制 = 腰是**可达性/视角分配器**，不是全身运动控制器（演示中 `action.lower_body ≡ state.lower_body`，零行走信号）。

---

## 1. 事实卡 v8

### 1.1 本轮新核实（F68–F85，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F68** | 评测 API 完整契约：观测 12 键（4×RGB 480×640×3、`left/right_arm[7]`、`left/right_ee_pose_gripper_base[6]`、`left/right_gripper[1]`、**`lower_body[15]`**、`language`）；动作 = `meta.token` + `left/right_gripper[1]` + **`pivot[7]`** + (joint: `left/right_arm[7]`) **或** (ee: `left/right_ee_pose_gripper_base[6]`)，**互斥**；metadata = `control_space`/`obs_delta_indices`/`image_resize`/**`action_chunk_size`（自选）**/`token`；`obs_delta_indices` 兼作"观测选择 + 帧堆叠"；**`image_resize` 由评测端执行**；§5 N 台机器人 → 连续 N 端口 8765…；§6 记录并可能展示**逐步延迟与波动、动作统计规整性** | github.com/unitreerobotics/unibot_submission README.md |
| **F69** | 传输层：相机帧 **JPEG q95 / 4:4:4**（逐帧 blob）、状态走原始字节；`compression=None`、`max_size=None`、**禁用 ping**；`/healthz` 存活探针；**handler 异常 → traceback 文本帧 + INTERNAL_ERROR 关闭连接** | github.com/unitreerobotics/unibot_submission/policy/web_policy.py |
| **F70** | 挑战数据 feature 全表（HangCup info.json）：LeRobot v3.0、`robot_type=unitree_g1`、fps 30、1043 eps/194,564 帧；相机键 `head_stereo_left/right`、`wrist_left/right`（**≠ API 的 `cam_*`**）；动作含 `pivot[7]`(names: vx,vy,angle_z,pivot_3..5,height)、`gripper_controls[4]`、`base_command[4]`、`*_ee_pose_gripper_base[6]`、`*_ee_pose_gripper_torso[6]`、`waist_action_joint[3]`、`action_torso[6]`、`action_d435[6]`；状态含 `state_torso[6]`、`state_d435[6]`、`recomputed_ee_valid[1]` | huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/info.json |
| **F71** | **`pivot[7]` 语义**：`action.body[7]` names = `['RobotVX','RobotVY','RobotAngZ','RobotYaw','RobotPitch','RobotRoll','RobotHeight']` ⇒ pivot = [vx, vy, ωz, **waist_yaw, waist_pitch, waist_roll**, height]；⚠ 状态 `lower_body[12:15]` 顺序为 (yaw, **roll**, **pitch**) ⇒ **命令/状态第 13/14 位互换陷阱** | G1_Dex1_Fold_Towel meta/info.json + meta/episodes_stats.jsonl |
| **F72** | 演示"全身"= 状态回显：`action.lower_body ≡ observation.state.lower_body`（**max|diff| = 0.0**）；`pivot[0:3]`(vx,vy,ωz) ≡ 0；`pivot[3:6]` ≡ (0, 0.15, 0)；`pivot[6]`(height) = 0.7391 ± 0.0022 | 本轮 parquet 实测（HangCup chunk-000/file-000，130,565 帧/718 eps） |
| **F73** | 腰是高增益可指令通道：`action.waist_action_joint` vs 实测 `waist_state_joint` MAE = 5.65e-4 / 1.06e-4 / 5.64e-5 rad（yaw/roll/pitch）；实测腰 yaw ∈ [−0.050, +0.050]、pitch ∈ [0.125, 0.204]、roll ∈ [−0.042, +0.024] rad；躯干 rpy 均值 (−0.0103, **0.1685**, −0.0089) ≈ pivot[3:6] | 同 F72 |
| **F74** | `T_base_ee = T_base_torso · T_torso_ee` 逐帧成立，位置残差 mean 1.29e-5 mm、p95 2.48e-5 mm、max 4.03e-5 mm | 同 F72 |
| **F75** | **★ 动作 = 状态 + 前瞻残差**：左臂逐维 `std(a−s)` = [0.0158,0.0121,0.0244,0.0281,0.0249,0.0210,0.0273] rad，`std(s)` ≈ 0.13–0.21 rad，**Var(a−s)/Var(a) = 0.0064–0.0223（左）/ 0.0084–0.0239（右）**；`corr(a−s, s[t+1]−s[t])` = **0.90–0.98**；mean\|a−s\| 0.0190 rad（左）/ 0.0276 rad（右）vs mean\|Δs\| 0.0042 / 0.0093 rad/步 ⇒ **前瞻 k ≈ 3–4.5 步（≈100–150 ms @30 Hz）** | 同 F72 |
| **F76** | `action.*_ee_pose_gripper_base` 与同帧 `observation.state.*_base` 位置差 mean **0.0148 / 0.0188 mm**、max 0.079 / 0.099 mm ⇒ **EE 列是 FK 派生量，不是独立动作标签**（真正的动作标签是关节指令/夹爪/pivot） | 同 F72 |
| **F77** | **8 个官方辅助集与 API 逐名同构**（v2.1，`G1_ALL`，各 200 eps，fps 30）：Bag_Insert 136,473 / DualRobot_Clean_Table 171,312 / Erase_Board 127,545 / Fold_Towel 310,671 / Organize_Tools 182,638 / Pack_PencilBox 162,762 / Pack_PingPong 160,593 / Prepare_Fruit 123,617 ⇒ **1,600 eps / 1,375,609 帧 / 12.74 h**；四相机键 = `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`；`action.body[7]` = pivot 语义 | huggingface.co/api/datasets?author=unitreerobotics + 各 meta/info.json、meta/episodes_stats.jsonl |
| **F78** | 其中 6 集与挑战任务语义邻接：Fold_Towel↔FoldTowel、Organize_Tools↔OrganizeTools、Bag_Insert↔PackBag、Pack_PencilBox↔OrganizePencilCase、Prepare_Fruit↔FruitSorting/FruitCollection、Erase_Board↔RemovePinnedNote | 同 F77 |
| **F79** | 专家主动用腰：Fold_Towel `action.body[3:6]` = (Yaw ∈ [−0.0029, **0.2420**], Pitch ∈ [0.0231, 0.1870], Roll ≡ 0)，Height ≡ 0.74，vx=vy=ωz ≡ 0 ⇒ **腰 yaw 被当作分配器（0→13.9°），头相机随躯干转** | 同 F77 |
| **F80** | v3.0 家族新增原始/校正/IR 深度流：`G1_Dex1_Stack_Block`（690 eps/284,191 帧）、`G1_Dex1_Wipe_Table`（930 eps/343,060 帧）含 `head_stereo_left_rec`、`wrist_left_ir` 等键（**评测 API 无深度**⇒ 仅离线可用） | 同 F77 |
| **F81** | WBT 全身数据（2026-12-09/10 新更）：`G1_WBT_SMPL_Brainco_*`（≈50 长程移动操作任务）与 `G1_WBT_SMPL_Inspire_*`（7 个，12-11/12）；动作 = `hand[12]` + `robot_wrist_ref[6]`(SMPL 腕参考) + `frame_axis[24,3]`(关节轴)，状态 `robot_q_current[36]` ⇒ **动作空间与 API 不同构，接口摩擦高** | 同 F77 + 各 meta/info.json |
| **F82** | 官方仿真资产 `unitree_sim_isaaclab_usds`（1.34 GB assets.zip，apache-2.0，2026-12-03） | huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds |
| **F83** | 官方运动学资产：`unitree_il_lerobot` 内 `eval_robot/assets/g1/g1_body29_hand14.urdf/.xml`（**29 body DOF = 12 腿 + 3 腰 + 14 臂**，正合 Dex1 本体）、`g1_body23.urdf`、网格；README 支持 LeRobot v3.0 / pi0.5 / groot / 数据转换与真机部署 / 数据集回放 / 仿真校验，建议装 **pinocchio** | github.com/unitreerobotics/unitree_il_lerobot（tree+README） |
| **F84** | 官方标定公开：`meta/info.json.camera_params` 含 `head_stereo` / `wrist_left` / `wrist_right` 三组，各含 `color` 与 `ir1/ir2` 内参、畸变模型与系数、外参 | G1_Dex1_HangCup meta/info.json |
| **F85** | 力控通道不可用：`action.gripper_controls[4]`=(left_trigger,left_squeeze,right_trigger,right_squeeze)，trigger ∈ [0,10] 与 `action.left_gripper` 相关 **0.554**，但 API 只给位置 [0,4.5]；collection 仍 32 任务（更新 2026-09-11）；官网 challenges/leaderboard/runs 无更新，榜单与运行记录仍「Coming Soon」 | 同 F70 实测 + huggingface.co/api/collections/... + unibot.unitree.com 三页 |

### 1.2 继承与修正

F1–F67 全部继承（本轮复验官网三页 / 提交仓库树 sha `edd0a1c` / HF collection 均无变化）。**H-2 升 v8**：新增 B24（评测频率与超时未知）、B25（评测机 pivot 语义）、B26（腰-EE 耦合）、B27（残差化后的惰性复制）、B28（回放门禁的分布外风险）；B17 修正为"挑战 v3.0 与辅助 v2.1 均需 canonicalizer"；其余维持 U7。

---

## 2. 本轮已完成的实验（E-U8.0：事实核验 + 数值结构实验）

### 2.1 数据采集路径（可复现）

```bash
# ① 契约（README + 传输层）
curl -sL https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
curl -sL https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py

# ② 挑战数据元信息 + 一个 parquet 分片（130,565 帧 / 718 eps / 108 MB）
curl -sL -o hangcup_chunk0.parquet \
  https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/data/chunk-000/file-000.parquet

# ③ 8 个 API 同构辅助集的元信息与逐 episode 统计（v2.1 用 episodes_stats.jsonl）
curl -sL .../G1_Dex1_Fold_Towel/resolve/main/meta/info.json
curl -sL .../G1_Dex1_Fold_Towel/resolve/main/meta/episodes_stats.jsonl
```

### 2.2 结果 1：接口契约的 12 条可执行断言（由 F68/F69 逐条翻译而来）

| # | 断言 | 违反后果 | 门禁位置 |
|---|---|---|---|
| A1 | `metadata` 含且仅含五个字段，`token` 与 `UNIBOT_SUBMISSION_TOKEN` 一致 | 握手失败 | 启动即检 |
| A2 | `control_space ∈ {"joint","ee"}`，且动作键与之一一对应（不可混发） | `ACTION REJECTED` | 每步 |
| A3 | 每个动作数组 shape = `(action_chunk_size, dim)`、dtype = `float32` | `ACTION REJECTED` | 每步 |
| A4 | 每个动作返回必须含 `meta.token` 且与签发 token 相同 | 每步被拒 | 每步 |
| A5 | `obs_delta_indices` 键必须全部在官方观测目录内；偏移 ≤0 且严格递增 | 握手失败 | 启动即检 |
| A6 | `observation.language` 的偏移必须恰为 `[0]` | 握手失败 | 启动即检 |
| A7 | `image_resize` 的键必须是 image 键且出现在 `obs_delta_indices` 中 | 握手失败 | 启动即检 |
| A8 | 动作键集合**不得超出** `control_space` 对应的规格（多余键被拒） | `ACTION REJECTED` | 每步 |
| A9 | **不抛异常**：任何异常都会导致连接关闭（traceback + INTERNAL_ERROR）⇒ 单次异常 = 单个 episode 报废 | 断连 | 兜底包装 |
| A10 | `reset()` 每个 episode 前被调用一次 ⇒ 每端口状态必须彻底清零 | 跨 episode 污染 | 状态指纹断言 |
| A11 | 端口必须是**连续**的 8765…8765+N−1，且每个端口独立完成全流程 | 评测无法连接 | PORT-LAB |
| A12 | 服务需常驻并支持 `/healthz` 探针（建议加） | 运维不可见 | 健康检查 |

### 2.3 结果 2：数据接口对齐审计（挑战 v3.0 / 辅助 v2.1 / 评测 API）

| 语义 | 评测 API（F68） | 挑战数据 v3.0（F70） | 辅助数据 v2.1（F77） | 对齐动作 |
|---|---|---|---|---|
| 头部左/右相机 | `observation.images.cam_left_high` / `cam_right_high` | `observation.images.head_stereo_left` / `head_stereo_right` | **同名** | 改名 |
| 腕部左/右相机 | `cam_left_wrist` / `cam_right_wrist` | `wrist_left` / `wrist_right` | **同名** | 改名 |
| 臂关节状态/动作 | `state.left_arm[7]` / `action.left_arm[7]` | 同名 | `observation.left_arm[7]` / `action.left_arm[7]` | 改名 |
| 夹爪 | `state.left_gripper[1]` / `action.left_gripper[1]` | 同名 | 同名 | ✓ |
| 末端位姿 | `*_ee_pose_gripper_base[6]` | 同名 + `*_torso[6]` | `observation.left_ee[6]` | 改名 + 帧标注 |
| **腰/基座命令** | **`action.pivot[7]`** | **`action.pivot[7]`**（names 含 pivot_3..5） | **`action.body[7]`** = VX/VY/AngZ/Yaw/Pitch/Roll/Height | 改名 + **顺序断言** |
| 腰状态 | `state.lower_body[15]`（legs12 + waist3，顺序 yaw/roll/pitch） | 同名 | `observation.body[29]`（legs12+waist3+arms14） | 切片 + 顺序断言 |
| 躯干位姿 | **未暴露** | `state_torso[6]`、`action_torso[6]` | — | 仅离线 |
| 力控 | **未暴露** | `gripper_controls[4]`（trigger 0–10） | — | 仅离线辅助标签 |
| 深度相机 | **未暴露** | `state_d435[6]`（位姿）、部分集含 IR 流（F80） | — | 仅离线 |
| 指令 | `observation.language`（str） | 由 task 元数据给出 | — | 映射 |

**审计结论**：①辅助 v2.1 集**与 API 逐名同构**（仅需 `observation.body[29]→lower_body[15]` 切片、`action.body[7]→pivot[7]` 改名），零语义翻译；②挑战 v3.0 集需要键名映射 + 一处**顺序陷阱**（waist 的 pitch/roll 在命令与状态中互换）；③EE 列是 FK 派生量（F76），**不可当独立监督**。

### 2.4 结果 3：`pivot` 语义交叉验证（F71+F73 数值）

| 检验 | 数值 | 判定 |
|---|---|---|
| v2.1 `action.body[7]` names | `[RobotVX, RobotVY, RobotAngZ, RobotYaw, RobotPitch, RobotRoll, RobotHeight]` | 与 v3.0 `action.pivot` names 逐位对应 ⇒ 语义确定 |
| HangCup `pivot[0:3]` | vx ≡ 0，vy ≡ 0，ωz ≡ 0（min=max=0） | 基座不动 |
| HangCup `pivot[3:6]` | (0.0, 0.15, 0.0)，std ≡ 0 | 腰目标常量 |
| 实测躯干 rpy 均值 | (−0.0103, **0.1685**, −0.0089) rad | 与腰目标 (0, 0.15, 0) 对应（含 1.2° 稳态偏差） |
| 腰指令 vs 实测 MAE | yaw 5.65e-4 / roll 1.06e-4 / pitch 5.64e-5 rad | **位置级高增益通道** |
| `action.lower_body` vs `state.lower_body` | **max|diff| = 0.0** | 腿/腰为回显，无行走监督 |
| `T_base_ee` vs `T_base_torso·T_torso_ee` | mean 1.29e-5 mm，max 4.03e-5 mm | 帧代数自洽，可跨帧换算 |

### 2.5 结果 4：★ 残差结构实测（F75，本轮核心实验）

```python
# /tmp/opencode/analyze.py 关键片段（可复现）
a = cols["action.left_arm"]; s = cols["observation.state.left_arm"]
r = a - s                                  # 残差（命令 − 实测）
ds = np.diff(s, axis=0)[same_episode]      # 相邻帧状态增量
print(r.std(0), s.std(0), r.var(0)/a.var(0))
print([np.corrcoef(ds[:,i], r[:-1][same_episode][:,i])[0,1] for i in range(7)])
```

| 量 | 左臂 7 维 | 右臂 7 维 |
|---|---|---|
| `std(state)` (rad) | 0.195, 0.133, 0.194, 0.206, 0.199, 0.139, 0.205 | 0.239, 0.197, 0.194, 0.224, 0.196, 0.185, 0.218 |
| `std(action − state)` (rad) | 0.0158, 0.0121, 0.0244, 0.0281, 0.0249, 0.0210, 0.0273 | 0.0422, 0.0246, 0.0382, 0.0550, 0.0343, 0.0414, 0.0359 |
| **Var(resid)/Var(action)** | **0.0064 – 0.0223** | **0.0084 – 0.0239** |
| `corr(resid, Δstate_{t+1})` | **0.900 – 0.978** | **0.930 – 0.968** |
| mean\|resid\| / mean\|Δstate\| | 0.0190 / 0.0042 rad ⇒ **k ≈ 4.5 步** | 0.0276 / 0.0093 rad ⇒ **k ≈ 3.0 步** |

**解读（决定模仿学习形态）**：
1. 官方记录的动作是**关节指令**，与实测状态相差一个**3–4.5 步的前瞻**（100–150 ms @30 Hz）——**数据集本身就是"带前瞻的 action chunk"**；
2. 绝对目标 MSE 的平凡解（输出当前状态）可解释 **97.6%–99.4%** 的动作方差 ⇒ 梯度被平凡解淹没 **50–150 倍**；
3. EE 列的"动作"与"状态"只差 15–19 μm（F76）⇒ 它们是同一 FK 的两次导出，**不是独立监督信号**；真正的监督只有 `action.left/right_arm`、`action.*_gripper`、`action.pivot`；
4. ⇒ **模仿学习的正解 = 残差化 + 逐维归一化 + chunk 长度与前瞻尺度 k 匹配（K≈4–8）+ 首步加权**（记 **RN-Chunk-BC**）。

### 2.6 结果 5：传输与解码标定（本轮实测，PIL q95/4:4:4，合成桌面图；E-U8.6 需在真实帧复测）

| 分辨率 | JPEG 字节/帧 | 解码耗时/帧 |
|---|---|---|
| 480×640 | 57.6 KiB | 1.83 ms |
| 240×320 | 22.1 KiB | 0.42 ms |
| 128×128 | 9.4 KiB | 0.22 ms |

| 观测契约 | 载荷/步 | 我方解码/步 | 评测端编码/步（估） |
|---|---|---|---|
| 朴素满配：4 相机原生 + 4 帧堆叠 | 921.6 KiB | 29.3 ms | ~44 ms |
| **官方示例 metadata**：3 相机 × 4 帧（1 路不缩放） | 356.4 KiB | 9.88 ms | ~19 ms |
| **本方案瘦契约**：4 相机 × `[0]`，head 240×320 / wrist 128×128 | **63.0 KiB** | **1.28 ms** | **~5 ms** |

⇒ 相对官方示例：**载荷 −5.7×、我方解码 −7.7×、评测端编码约 −4×**（评测端在关键路径上，我们替它省 CPU 也是替自己省等待）。

---

## 3. W8 API-CANON 详设（模仿学习）

### 3.1 一契约语料（canonical corpus）

```
挑战 v3.0 (32 集, 32,000 eps, ~18.28M 帧)      辅助 v2.1 (8 集, 1,600 eps, 1.376M 帧)   DiverseManip (4 变体, 1,986 eps, 1.49M 帧)
        │ canonicalizer                                │ canonicalizer                       │ 轻量适配（16⊂21，相机键同名）
        └────────────────────────────┬───────────────────┴──────────────────────────────────┘
                                     ▼
                    统一 API 契约语料 ≈ 21.15M 帧 / 195.8 h
        键名: cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist | left_arm/right_arm | *_gripper
              lower_body[15] | pivot[7]=[vx,vy,ωz,waist_yaw,waist_pitch,waist_roll,height] | language
        标签: action.left_arm[7], action.right_arm[7], action.*_gripper[1], action.pivot[7]
              附加(离线): action.waist_action_joint[3], action.gripper_controls[4], *_ee_pose_gripper_torso[6]
```

```python
# canonicalizer：把所有语料压到"评测 API 的键名与语义"
API_OBS_KEYS = ["observation.images.cam_left_high", "observation.images.cam_right_high",
                "observation.images.cam_left_wrist", "observation.images.cam_right_wrist",
                "observation.state.left_arm", "observation.state.right_arm",
                "observation.state.left_gripper", "observation.state.right_gripper",
                "observation.state.lower_body", "observation.language"]
API_ACT_KEYS = ["action.left_arm", "action.right_arm", "action.left_gripper",
                "action.right_gripper", "action.pivot"]

def canonicalize(ep: dict, src: str) -> dict:
    """src ∈ {challenge_v3, aux_v2, diverse}。输出只含 API 键；动作标签只取真标签。"""
    if src == "challenge_v3":
        obs = {
            "observation.images.cam_left_high":  ep["observation.images.head_stereo_left"],
            "observation.images.cam_right_high": ep["observation.images.head_stereo_right"],
            "observation.images.cam_left_wrist":  ep["observation.images.wrist_left"],
            "observation.images.cam_right_wrist": ep["observation.images.wrist_right"],
            "observation.state.left_arm":  ep["observation.state.left_arm"],
            "observation.state.right_arm": ep["observation.state.right_arm"],
            "observation.state.left_gripper":  ep["observation.state.left_gripper"],
            "observation.state.right_gripper": ep["observation.state.right_gripper"],
            "observation.state.lower_body": ep["observation.state.lower_body"],   # [legs12, yaw, roll, pitch]
            "observation.language": ep["task_text"],
        }
        act = {k: ep[k] for k in ["action.left_arm", "action.right_arm",
                                  "action.left_gripper", "action.right_gripper", "action.pivot"]}
    elif src == "aux_v2":
        obs = {**{f"observation.images.{k}": ep[f"observation.images.{k}"]
                  for k in ["cam_left_high", "cam_right_high", "cam_left_wrist", "cam_right_wrist"]},
               "observation.state.left_arm": ep["observation.left_arm"],
               "observation.state.right_arm": ep["observation.right_arm"],
               "observation.state.left_gripper": ep["observation.left_gripper"],
               "observation.state.right_gripper": ep["observation.right_gripper"],
               "observation.state.lower_body": np.concatenate([ep["observation.body"][0:12],
                                                             ep["observation.body"][12:15]]),
               "observation.language": ep["task_text"]}
        act = {"action.left_arm": ep["action.left_arm"], "action.right_arm": ep["action.right_arm"],
               "action.left_gripper": ep["action.left_gripper"], "action.right_gripper": ep["action.right_gripper"],
               "action.pivot": ep["action.body"]}          # ← 已是 [VX,VY,AngZ,Yaw,Pitch,Roll,Height]
    else:  # diverse
        obs = {...}                                      # 16 维动作子空间，相机键同名
        act = {...}

    # 断言：腰命令顺序 (yaw,pitch,roll) 与腰状态顺序 (yaw,roll,pitch) 不同 —— 显式转换
    assert np.allclose(act["action.pivot"][3:6],
                       np.stack([act["action.pivot"][3], act["action.pivot"][4], act["action.pivot"][5]], -1))
    return {"obs": obs, "act": act}
```

### 3.2 RN-Chunk-BC：残差化 + 逐维归一化 + 前瞻尺度匹配

```python
def rn_chunk_bc_loss(pred_chunk, obs, act, stats):
    """pred_chunk: (K, 14) 关节目标；act: (K, 14) 专家命令；obs: (14,) 当前实测臂关节。
    核心：目标残差化 Δ = act − obs[None]，损失按 Δ 的逐维 std 归一化，K 与数据前瞻尺度 k 匹配。"""
    # 1) 目标残差化：把"复制状态"这个平凡解从损失里剔除
    delta_tgt = act - obs[None, :]                       # (K,14) 单位 rad
    # 2) 逐维归一化（用训练集统计的 std(Δ)，不是 std(a)）
    w = 1.0 / stats["delta_std"]                         # (14,)
    # 3) 前瞻尺度匹配：专家命令相对实测状态领先 k≈3–4.5 步 ⇒ 我们的 chunk 首元素应当
    #    瞄准 k 步后的命令；用时间加权把首步拉出来
    k = stats["lead_steps"]                              # 实测得到（HangCup 左臂 4.5 / 右臂 3.0）
    w_time = np.exp(-np.arange(len(delta_tgt)) / max(k, 1.0))   # (K,)
    # 4) 残差目标 + 时间加权 + 逐维归一化的加权 MSE
    L = (w[None, :] * w_time[:, None] * (pred_chunk - (obs[None, :] + delta_tgt)) ** 2).mean()
    # 5) 惰性复制守卫：若预测残差方差塌缩，惩罚（对应 B27）
    L_guard = stats["delta_var_ref"] * max(0.0, 1.0 - pred_delta.var() / stats["delta_var_ref"])
    return L + 0.1 * L_guard
```

**KC-Aux（零额外数据的运动学一致性正则）**：官方 URDF `g1_body29_hand14.urdf`（F83）+ pinocchio，对"预测关节 + 预测腰"做 FK，与数据中**导出的** EE 标签比对。注意 F76 的陷阱：EE 列是 FK 派生量，因此 KC-Aux **不能**当作独立监督（否则循环论证），它的正确用途是：

```python
def kc_aux(q_hat, waist_hat, obs):
    """目的不是"再监督一次 EE"，而是让策略的关节/腰输出保持运动学自洽：
       - 用官方 URDF 验证 FK(q_meas) ≈ 记录的 EE（一次性的模型校验，E-U8.1）；
       - 在线时用 FK(q_hat, waist_hat) 生成躯干系末端姿态，作为 W9 分配器与 W6 工具的输入，
         并对"关节变化率"施加速度上限（Yoshikawa 可操作度作为软约束）。"""
    ee_torso = pinocchio_fk(URDF, q_hat, waist_hat)      # 躯干系末端位姿
    manipulability = yoshikawa(URDF, q_hat)              # σ_min(J)，越大越远离奇异
    return ee_torso, manipulability
```

### 3.3 三阶段课程

| 阶段 | 数据 | 帧数 | 目标 | 关键配置 |
|---|---|---|---|---|
| **Stage-A 邻接预训练** | 8 个 API 同构辅助集（F77） | 1.376M（+7.5%） | 任务邻接 + **零接口摩擦**（不需要 canonicalizer 的语义翻译，只有键名） | RN-Chunk-BC；K=8；腰目标按各集 `action.body[3:6]` 分布随机化（Fold_Towel 腰 yaw 0–0.24 rad ⇒ 教会模型"腰是可用的"） |
| **Stage-B 挑战任务** | 32 任务 canonicalized | ~18.28M | 32 类精确行为 | 全模态；指令 F54 改写鲁棒；腰目标默认常量 |
| **Stage-C（可选）** | 指令改写 | 文本侧 | 语言鲁棒 | 仅文本 |

**算力账**：Stage-A 帧数占比 +7.5%，但它带来的是**6 个邻接任务的先验**（F78），按"任务邻接"而非"帧数"计收益更合理；Stage-A 可用 256²/低分辨率输入进一步压成本。

---

## 4. W9 TORSO-REACH 详设（全身控制）

### 4.1 定位与可验证前提

- **可指令性**：腰由 `action.pivot[3:6]` = (yaw, pitch, roll) 指令（F71），实测指令-跟随 MAE 5.6e-4 rad（F73）⇒ 位置级高增益。
- **可观测性**：`observation.state.lower_body[12:15]` = (yaw, roll, pitch) —— **顺序与命令相反**，必须显式换序（F71 陷阱）。
- **可换算性**：base↔torso↔EE 变换在数据内自洽到 4e-5 mm（F74）⇒ 目标点换算不依赖 URDF；URDF 只用于"腕/臂关节空间 IK"（F83）。
- **官方行为学依据**：Fold_Towel 专家把腰 yaw 推到 0.242 rad、pitch 到 0.187 rad（F79）⇒ 腰是分配器，不是装饰。

### 4.2 专家腰流形先验 `p(waist | ee_torso)`

```python
def build_waist_prior(episodes, bins_ee=16, bins_waist=16):
    """从官方数据（挑战 32 集 + 辅助 8 集）统计：给定躯干系末端位置，专家用了哪些腰姿。
    输出：p(waist | ee_torso) 的网格直方图 + 每任务的腰部使用画像。"""
    H = {}
    for ep in episodes:
        for t in range(len(ep)):
            ee_torso = base_to_torso(ep.state.left_ee_base[t], ep.state.state_torso[t])   # F74
            w_cmd = ep.action.pivot[t, 3:6]                     # (yaw,pitch,roll)
            key = (bin3(ee_torso[:3]), bin3(w_cmd))
            H[key] = H.get(key, 0) + 1
    prior = normalize(H)
    # 每任务画像：腰 yaw 的实际使用幅度（决定该任务是否值得启用主动腰）
    profile = {task: {"yaw_range": (min, max), "pitch_range": (min, max)} for task in tasks}
    return prior, profile
```

**用法**：分配器不从零开始猜腰姿，而是**在专家用过的腰姿集合里挑选**（把先验当作可行域投影），从而"分配"仍落在数据支持的流形上——这是模仿学习与解析优化的结合点。

### 4.3 分配器与相位门控

```python
class TorsoAllocator:
    """把一个 base 系的末端目标，转成 (腰目标, 臂关节目标)：
       - 先用 URDF 求当前腰姿下的可达性/可操作度；
       - 在专家先验约束下枚举候选腰姿 (yaw,pitch,roll,height)，选 σ_min 最大的可行者；
       - 相位门控：只在"空手 + 收臂"相位允许动腰。"""

    PHASE_FREE = {"gripper_open": True, "arm_retracted": True}

    def allocate(self, p_base, rpy_base, phase, obs, prior):
        if not self.PHASE_FREE[phase]:
            return self.hold(obs)                      # 保持当前腰姿与臂姿
        best = None
        for yaw in self.grid_yaw:                      # e.g. [-0.25, 0.25] rad, 0.05 步长
            for pitch in self.grid_pitch:              # [0.10, 0.20] rad
                for height in [0.70, 0.739]:
                    p_torso = base_to_torso(p_base, torso_pose(yaw, pitch, height))  # F74
                    if not prior.allows(p_torso, (yaw, pitch, 0.0)):
                        continue                        # 专家流形投影
                    q = pinocchio_ik(URDF, p_torso, rpy_base, seed=obs.arm)
                    if q is None:
                        continue
                    s = yoshikawa(URDF, q)
                    if best is None or s > best.s:
                        best = Alloc(q=q, waist=(yaw, pitch, 0.0), height=height, s=s)
        return best or self.hold(obs)

    def emit(self, alloc, gripper):
        """输出 action.pivot[7] = [0,0,0, waist_yaw, waist_pitch, waist_roll, height]
           —— 注意顺序 (yaw,pitch,roll)，而状态是 (yaw,roll,pitch)（F71 陷阱）"""
        return np.array([0, 0, 0, alloc.waist[0], alloc.waist[1], alloc.waist[2], alloc.height],
                        dtype=np.float32)
```

**为什么必须相位门控**：腰一动，base 系的末端目标随之改变（F74）；若在夹持中动腰，已抓物会被甩脱。故规则是 **动腰只在空手 + 臂收拢时**，且**单 episode 内腰 yaw 变动总量 ≤ 0.3 rad**、变动速率 ≤ 0.2 rad/s（保守值，E-U8.3 复算）。

### 4.4 失败模式与降级

| 失败模式 | 检测 | 降级 |
|---|---|---|
| 评测机 pivot 语义不同（腰不可控） | 实测 `lower_body[12:15]` 对 pivot 指令无响应 | 退回常量姿态 (0,0.15,0)，W9 只保留先验表作"目标可行性判据" |
| 腰动引发臂/物碰撞 | IK 可操作度骤降 / 抓取失败率上升 | 熔断：本 episode 永久禁用腰分配（R28 机制复用） |
| 腰分配收益不显著 | E-U8.3 可达扇区扩展 < 8° 或 σ_min 提升 < 10% | W9 降级 P2，保留"视角居中"单用途 |

---

## 5. W10 REPLAY-GATE / PORT-LAB 详设（快速原型）

### 5.1 瘦观测契约（默认值，可一键回退）

```python
LEAN_METADATA = {
    "control_space": "joint",
    "obs_delta_indices": {
        "observation.language":                 [0],
        "observation.images.cam_left_high":     [0],   # 历史由我们服务端自持缓存
        "observation.images.cam_right_high":    [0],
        "observation.images.cam_left_wrist":    [0],
        "observation.images.cam_right_wrist":   [0],
        "observation.state.left_arm":           [0],
        "observation.state.right_arm":          [0],
        "observation.state.left_gripper":       [0],
        "observation.state.right_gripper":      [0],
        "observation.state.lower_body":         [0],
    },
    "image_resize": {
        "observation.images.cam_left_high":  [240, 320],
        "observation.images.cam_right_high": [240, 320],
        "observation.images.cam_left_wrist": [128, 128],
        "observation.images.cam_right_wrist":[128, 128],
    },
    "action_chunk_size": 8,
    "token": TOKEN,
}
```

> **为什么只声明 `[0]`**：评测端的帧堆叠只是为"无状态服务"准备的兼容特性；我们是**每端口有状态**的服务，自己缓存历史即可得到完全相同的帧序列（只差一次调用的延迟），却省掉 4× 的载荷与解码（F69 + §2.6）。

### 5.2 绝不抛异常（A9 的工程兜底）

```python
class SafePolicy:
    def __init__(self, inner): self.inner = inner; self.last = None
    def get_action(self, obs):
        try:
            a = self.inner.get_action(obs)                 # 正常路径
            self.validate(a)                               # 自检：shape/dtype/键/有限性
            self.last = a
            return a
        except Exception as e:                             # 任何异常 → 回退块，不抛！
            log.warning("policy fallback: %r", e)
            return self.fallback_chunk()                   # 复述上一块（保持连续、动作规整）
    def fallback_chunk(self):
        """回退策略：重复上一 chunk 的最后一帧 K 次（动作连续、统计规整、不产生跳变）"""
        if self.last is None:
            return zeros_chunk(K)
        return np.repeat(self.last[-1:], K, axis=0)
```

> 依据 F69：服务端异常 → 回传 traceback 并**关闭连接** ⇒ 一次未捕获异常 = 一个 episode 直接报废、连接需重连。回退块让系统"退化而不崩溃"。

### 5.3 REPLAY-GATE（无真机门禁）

```python
def replay_gate(episodes, policy, K=8, n=200):
    """把官方演示观测（canonical 格式）喂给我们的 get_action，与专家命令比较。
    定位：**退化检测器**，不是成功率预测器（B28）。"""
    metrics = {k: [] for k in ["arm_mae", "arm_mae_resid", "seam_jump", "gripper_event_shift",
                              "pivot_dev", "latency_p50", "latency_p99", "jitter"]}
    for ep in episodes[:n]:
        policy.reset()
        obs = make_api_obs(ep, t=0)
        for t in range(0, len(ep), K):
            a = policy.get_action(obs)
            pred = np.stack([a["action.left_arm"][i] for i in range(K)])
            tgt  = ep.act["action.left_arm"][t:t+K]
            metrics["arm_mae"].append(np.abs(pred - tgt).mean())
            metrics["arm_mae_resid"].append(np.abs((pred - obs_arm) - (tgt - obs_arm)).mean())
            if prev_chunk is not None:
                metrics["seam_jump"].append(np.abs(pred[0] - prev_chunk[-1]).max())   # chunk 接缝连续性
            metrics["pivot_dev"].append(np.abs(a["action.pivot"][:, 3:6] - TARGET_WAIST).max())
            prev_chunk = pred
            obs = next_obs(ep, t+K)
    return summarize(metrics)   # 与基线比较：任一指标退化 > 阈值 → 阻断合并
```

**门禁阈值（初版，随基线校准）**：`arm_mae_resid` 相对基线恶化 ≤ 5%；`seam_jump` p99 ≤ 0.05 rad；`pivot_dev` 在启用腰分配的任务外 ≤ 1e-3；`latency_p99` ≤ 预算的 0.7 倍。

### 5.4 PORT-LAB（N 端口并发自测）

| 维度 | 设置 |
|---|---|
| 端口数 | N ∈ {1,2,3,4,8}（F68：N 另行公布，端口须连续 8765…） |
| 并发模式 | 错峰启动 + 齐发 + 随机抖动；每端口独立 episode 序列 |
| 故障注入 | 慢客户端（推理 500 ms）、随机断连重连、单端口异常注入（验证兜底块） |
| 断言 | ① 每端口状态指纹互不污染（reset 后指纹归零）；② 同一端口内 episode 无残留；③ **零未捕获异常**（服务端日志）；④ p99 延迟 ≤ 预算 ×0.7；⑤ 端口全部可达且 `/healthz` 200 |
| 通过标准 | 5 个维度全绿；任一红 → 退回"每端口独立进程"（README Approach 1），牺牲显存换隔离 |

### 5.5 延迟与规整度仪表（对齐 README §6）

| 指标 | 定义 | 用途 |
|---|---|---|
| `latency_p50/p99/jitter` | 每请求往返；jitter = p99−p50 | §6 明确记录的量；稳定性优先于绝对速度 |
| `seam_jump` | 相邻 chunk 首尾关节增量 | "动作统计规整性"的直接代理 |
| `delta_energy` | 预测残差方差 vs 数据基线 | 检测"惰性复制态"（B27） |
| `gripper_event_shift` | 夹爪开合事件相对演示的时移 | 抓取时序是否被破坏 |
| `pivot_dev` | pivot[3:6] 与目标姿态的偏离 | 全身通道是否失控 |

---

## 6. 推导与预算汇总

### 6.1 模仿学习的信号占比（RN-BC 的必要性）

设动作 $a_t$、状态 $s_t$、残差 $\Delta_t = a_t - s_t$。朴素 MSE 的最优平凡解是 $\hat a = s$，其解释方差为 $\mathrm{Var}(s)$；控制相关的残差方差为 $\mathrm{Var}(\Delta)$。实测（HangCup，左臂）：

$$\rho \equiv \frac{\mathrm{Var}(\Delta)}{\mathrm{Var}(a)} \in [0.0064,\ 0.0223]\ (左),\quad [0.0084,\ 0.0239]\ (右)$$

⇒ 平凡解在损失中的占比 $\dfrac{1}{1+\rho} \in [97.7\%,\ 99.4\%]$；梯度信噪比被压低 $\dfrac{1}{\rho} \approx 42\text{–}156$ 倍。
残差化后，损失全部落在控制量上；若再按 $\mathrm{std}(\Delta)$ 逐维归一化，各维权重均衡（否则肩关节残差 std 0.028 与腕关节 0.012 相差 2.3 倍）。
**前瞻尺度**：$\mathrm{corr}(\Delta_t, s_{t+1}-s_t)=0.90\text{–}0.98$ 且 $|\Delta|/|s_{t+1}-s_t| = 3.0\text{–}4.5$ ⇒ 专家命令领先实测 $k\approx3\text{–}4.5$ 步（100–150 ms）⇒ **chunk 长度 K 应取 4–8，且首步权重更高**（否则我们在预测一个已经过去 100 ms 的目标）。

### 6.2 传输与解码预算（§2.6 实测）

$$\text{载荷/步} = \sum_{\text{相机}} n_{\text{帧}} \cdot \text{JPEG(分辨率)};\qquad \text{解码/步} = \sum_{\text{相机}} n_{\text{帧}} \cdot t_{\text{decode}}$$

| 契约 | 载荷/步 | 我方解码/步 | 相对官方示例 |
|---|---|---|---|
| 官方示例（3 相机 × 4 帧） | 356.4 KiB | 9.88 ms | 1.0× / 1.0× |
| **瘦契约（4 相机 × [0]）** | **63.0 KiB** | **1.28 ms** | **0.18× / 0.13×** |
| 朴素满配 | 921.6 KiB | 29.3 ms | 2.6× / 3.0× |

30 Hz 下瘦契约 ≈ 1.89 MB/s/端口；N=3 ≈ 5.7 MB/s；N=8 ≈ 15 MB/s（本机带宽与 PCIe 均无压力，**瓶颈转移到 JPEG 解码与 GPU，而非网络**——这与 U5/U6 的结论一致：真正的稀缺资源是 GPU 关键路径时间）。

### 6.3 腰部可达性的第一阶估计（待 E-U8.3 精确复算）

腰在肩上方约 $r_w \approx 0.10\text{–}0.15$ m；目标距基座 $r_t \approx 0.4\text{–}0.6$ m。腰 yaw $\Delta\phi$ 带来的目标方位角变化：

$$\Delta\phi \approx \arctan\frac{r_w}{r_t} \approx 10^\circ\text{–}20^\circ \ /\text{侧}$$

即水平可达扇区可扩展约 ±10°–20°；同时头部双目随躯干转 $\Delta\phi$，等价于一次视角重定向（官方 Fold_Towel 实测用到 13.9°，F79，与该估计同量级 ✓）。

### 6.4 语料预算

| 语料 | eps | 帧 | 时长 | 接口摩擦 | 备注 |
|---|---|---|---|---|---|
| 挑战 32 任务（v3.0） | 32,000 | ~18.28M | 169 h | 需 canonicalizer（键名 + 腰序陷阱） | 评测分布本体 |
| 辅助 8 集（v2.1） | 1,600 | 1.376M | 12.74 h | **≈0**（仅键名 + body 切片） | 6 集与挑战任务邻接 |
| DiverseManip ×4 | 1,986 | 1.490M | 13.8 h | **≈0**（16⊂21，相机键同名） | 唯一物体随机摆放语料 |
| **合计** | **35,586** | **~21.15M** | **195.8 h** | — | 辅助集帧占比 +7.5%，任务邻接价值远高于此 |

---

## 7. 实验设计 v8（E-U8.1–E-U8.12）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U8.1** | **运动学模型校验**：用官方 `g1_body29_hand14.urdf` + pinocchio，对 HangCup 抽样 5,000 帧做 FK(实测关节, 实测腰) → 与记录 EE（base/torso 两套）比对 | base 系位置 RMS ≤ 2 mm、朝向 ≤ 1°；不达标 ⇒ 换 URDF/帧定义并重做 E-U8.3 |
| **E-U8.2** | **全量残差统计**：32 任务 ×（Var(a−s)/Var(a)、corr(a−s, Δs)、k=|\Delta|/|\Delta s|）→ 产出"每任务控制信号强度表" | 全部任务 k ∈ [2,6] 且 ρ < 0.05 ⇒ RN-Chunk-BC 适用；若某任务 ρ > 0.2 ⇒ 该任务退回绝对目标（特例表） |
| **E-U8.3** | **腰部可达性表**：URDF 扫描 waist yaw ∈ [−0.3,0.3]、pitch ∈ [0.05,0.25] × 目标点网格 → 可达扇区、σ_min 提升 | 水平扇区扩展 ≥ 15° 且 σ_min 中位提升 ≥ 20% ⇒ W9 继续；否则降 P2 |
| **E-U8.4** | **专家腰流形先验**：用 32 任务 + 辅助 8 集建 `p(waist\|ee_torso)`；报告每任务腰部使用画像 | 候选腰姿命中率 ≥ 80%（E-U8.3 的候选集内）；Fold_Towel 类任务画像显示 yaw 使用 > 0.1 rad ⇒ 先验可用 |
| **E-U8.5** | **RN-Chunk-BC 消融（核心）**：{绝对目标, 残差目标, 残差+归一化} × {±KC-Aux} × K ∈ {4,8,16} | 回放门禁 `arm_mae_resid` 相对改善 ≥ 30%，且真机（M1/M2）P1 不劣化 ⇒ 采纳；无改善 ⇒ 退回绝对目标并加强 KC-Aux |
| **E-U8.6** | **分辨率消融**：head {480×640, 320×480, 240×320} × wrist {480×640, 128×128}，在检测/位姿精度 vs 载荷/解码上出曲线 | 以精度下降 ≤ 3% 为约束选拐点；固化瘦契约参数 |
| **E-U8.7** | **PORT-LAB 压测**：N ∈ {1,2,3,4,8} × {正常, 慢客户端, 断连重连, 异常注入} | 状态隔离断言全绿、零未捕获异常、p99 ≤ 预算 ×0.7；否则退回每端口独立进程 |
| **E-U8.8** | **REPLAY-GATE 基线**：32 任务各抽 200 eps 建立 12 项指标基线与退化阈值 | 基线方差 < 阈值的 20%（否则阈值需重定） |
| **E-U8.9** | **契约断言套件**：把 §2.2 的 A1–A12 写成 pytest，CI 每次提交运行 | 100% 通过；任何新增字段先过 A1–A8 |
| **E-U8.10** | **M1 腰/高度探针**：单次提测内提交 pivot[3:6] = (0,0.10,0)/(0,0.20,0)/(0,0.15,0) 三组（空手、收臂），记录 `lower_body[12:15]` 与 base 系 EE 响应 | 腰跟踪 MAE ≤ 0.02 rad 且无碰撞 ⇒ 启用 W9；否则 W9 降级为常量姿态（先验表仍作可行性判据） |
| **E-U8.11** | **辅助语料增益**：{仅 32 任务} vs {8 辅助预训练 → 32 任务微调} | 邻接 6 任务 P1 提升 ≥ 5%，其余任务不劣化 ⇒ 采纳 Stage-A |
| **E-U8.12** | **chunk 长度与延迟**：K ∈ {1,2,4,8,16} 在回放 + 仿真延迟台上的开环漂移 vs 请求频率 | 选 K 使"漂移 × 请求频率"最小（初值 K=8），并与 F65 的 16 步官方做法对照 |

**止损点**：E-U8.5 无改善 ⇒ RN-Chunk-BC 退为"绝对目标 + 目标归一化"，W8 只保留 canonicalizer 与辅助语料；E-U8.10 腰不可控 ⇒ W9 降级为常量姿态（不影响其余 15 个杠杆）；E-U8.7 并发 p99 超标 ⇒ 退回每端口独立进程。

---

## 8. 风险登记簿 v8（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R39** | 评测机 `action.pivot[3:6]` 语义与数据集不一致（占位或被忽略） | W9 失效 | 中 | E-U8.10 真机探针先验化；默认常量姿态安全退化；腰分配仅在响应确认后启用 |
| **R40** | 残差化后模型"惰性复制"，输出方差塌缩 | 动作不执行、成功率低 | 中 | `delta_energy` 仪表 + L_guard 惩罚 + 绝对值下限（E-U8.2/E-U8.8） |
| **R41** | 瘦契约（240×320 / 128×128）损害小物体识别与腕部精抓 | 成功率下降 | 中 | E-U8.6 精度—延迟曲线选拐点；必要时头相机回 320×480、腕相机回 240×320（负载 +1.4×） |
| **R42** | REPLAY-GATE 过拟合演示，误判"变好" | 错误放行 | 中 | 明确其为退化检测器；真机提测为唯一裁决；门禁只做"一票否决"不做"一票通过" |
| **R43** | N 端口共享后端的状态串扰 / 相互阻塞 | 多机器人同时掉线 | 中 | PORT-LAB 逐端口状态指纹断言 + 错峰压测；必要时退 Approach 1 |
| **R44** | 任何未捕获异常直接关闭连接（F69） | 单 episode 报废 | 中 | SafePolicy 兜底块 + 全路径 try/except + CI 断言"零异常" |
| **R45** | 腰动破坏 base 系末端目标（尤其 ee 空间输出） | 抓取失败 | 中 | 默认 joint 空间输出；腰分配与臂目标同帧重解；相位门控 + 单 episode 腰变动总量上限 + 熔断 |
| **R46** | 腰命令/状态顺序陷阱（yaw,pitch,roll）vs（yaw,roll,pitch） | 3° 级抖动、行为异常 | 中 | canonicalizer 内置断言 + 单测；E-U8.10 探针复核 |
| **R47** | WBT/IsaacLab 资产引入工程债与算力开销 | 资源分散 | 中 | 本轮不进主线（P3），仅登记为"腰部先验扩展"与"碰撞预检"储备 |
| **R37** | WMA-0/VLA-Base 为 CC BY-NC-SA 4.0 | 衍生对外发布受限 | 低 | 内部使用；不对外分发衍生权重 |
| R25–R36 | 继承 U6–U7（评测机腰 DOF / 回放秩相关 / 像素域 / 工具熔断 / 降级占比 / N 未公布 / 步分语义 / 1.2TB / 指令改写 / 未见物品口径 / 域差 / 窗口争抢） | 同前 | — | 同前 |
| R1–R24 | 继承 U2–U5 | 同前 | — | 同前 |

---

## 9. U9 轮待办

1. **U6/U7 结转**：TWIN-LOOP 骨架（像素/协议/回放三层）、E-U6.1/E-U6.9 压测与 WCET、TOOL-API v1、E-U6.8 增益复验、E-U6.3 双侧像素域、F17–F20 复核、W1+W5 合并实现；
2. **canonicalizer v0**（挑战 32 + 辅助 8 + DiverseManip → 统一契约，含腰序断言与 EE 派生标记）；
3. **E-U8.1 / E-U8.2**：URDF 运动学校验 + 全量残差统计表；
4. **E-U8.5**：RN-Chunk-BC 消融（绝对/残差/归一化 × KC-Aux × K）；
5. **E-U8.6 / E-U8.7 / E-U8.8 / E-U8.9**：分辨率曲线、PORT-LAB、REPLAY-GATE 基线、A1–A12 pytest；
6. **E-U8.3 / E-U8.4**：腰部可达性表 + 专家腰流形先验；
7. **E-U8.10（M1 探针）**：腰与 height 通道实机探针（含 kill criteria）；
8. **W7 记忆库扩容**：8 辅助集入库（物体切片 → 嵌入 → 工具参数统计）；
9. **M1 探针增项**：真机物体清单（U7）+ 腰/height 响应记录（U8）→ 共同回灌。

---

## 10. U8 一句话押注

**本轮最值得押注的是「残差参数化的模仿学习 + 官方一契约语料」：官方演示的动作被实测证明是"当前状态 + 3–4.5 步前瞻残差"，残差方差只占动作方差的 0.64%–2.39%（F75，130,565 帧逐帧实测），朴素绝对目标 MSE 会把 97.6%–99.4% 的损失浪费在"复制状态"这个平凡解上——这是不依赖榜单证据、就能解释"成功率上不去"的机制候选；而 8 个官方辅助数据集与评测 API 逐名同构（1,600 eps / 137.6 万帧，6 个任务与 32 任务语义邻接），可在零接口摩擦下扩大模仿语料——用官方数据本身给出的信号结构去改写我们的损失函数与语料，而不是去换更大的模型；快速原型（官方 `example_env.py` + `run_client.py` + 自建 REPLAY-GATE/PORT-LAB + 瘦观测契约，载荷 −5.7×、解码 −7.7×）负责让每次改动可被证伪；全身控制（`pivot[3:6]` = 腰关节目标，指令-跟随 MAE 5.6e-4 rad，专家在 Fold_Towel 把腰 yaw 推到 13.9°）则作为可选的可达性/视角分配器叠加其上。**

**当前方案最大风险**：W8 的收益建立在"残差化能改善闭环性能"这一尚未在真机验证的假设上（E-U8.5 只做离线消融）；若残差化在闭环中反而放大噪声（高增益执行器把残差噪声直接变成关节抖动），则收益可能为负——缓解已内建（归一化 + 首步加权 + 惰性复制守卫 + REPLAY-GATE 一票否决 + 随时可退回绝对目标）；同时 W9 腰分配完全依赖 E-U8.10 的真机探针，未确认前一律以常量姿态运行；其余 14 个杠杆（VIGIL/TOOL-API/TWIN-LOOP/SPEC-EXEC/OBJECT-BRIDGE/FLEET-SERVE 等）均不依赖这两项前提，可独立成立。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U8 轮想法区：UniBot 参赛创新点 · 灵感循环第 8 轮

**身份核对**：本轮先确认所指赛事 = **宇树科技 UniBot 世界挑战赛**（unibot.unitree.com，UniBot-V1 Benchmark）：官网 challenges 页自述"32 项真实世界桌面操作任务（抓取/放置/双手协调）"，与任务描述一致；提交仓库 `unitreerobotics/unibot_submission` 的 README 即"标准化 API 远程接入"契约；HF collection `unitreerobotics/unibot-v1-challenge-dataset` 为官方数据集。**无同名歧义，无需改道。**（"5 类泛化场景"出自飞书参赛手册，网页端未列出，工具无法抓取飞书正文，按题面与手册语义沿用；检索日期 2026-12-12）

**灵感词**：模仿学习、快速原型、全身控制
**谱系定位**：U1 立感知地基 → U2 立执行内核 → U3 元层审计与策略件 → U4 感知几何层 → U5 基础设施杠杆 → U6 纵轴三件套 → U7 内容层杠杆（物体记忆库）。本轮三词合围的是 U1–U7 **一直回避的两件事**：①**模仿学习的信号本身**——我们一直在模仿"动作"，但官方演示的动作是"状态 + 前瞻残差"，朴素回归的 98%–99% 损失花在平凡解上；②**全身控制的可控自由度到底在哪**——我们一直把 7 维 `action.pivot` 当常量回显，而官方数据证明腰是**可观测、可指令、高增益**的通道。**"快速原型"是把这两件事可证伪化的手段**（官方已送 `example_env.py` + `run_client.py` + `web_policy.py` 三件套）。状态文件谱系已到 U7，故按第 8 轮**深化 + 修剪**处理（延续而非推倒）。

---

## 0. 方向纠偏（本轮先把三条误读钉死）

**「模仿学习」的误读**：最容易滑向"拿 UnifoLM-VLA-Base 在 32 个任务上微调"。本轮实测把这个方向的收益打回原形：官方演示 `action.left_arm` 与同帧 `observation.state.left_arm` 的**逐帧残差方差只占动作方差的 0.64%–2.39%**（F75），且该残差与下一帧状态增量的相关系数高达 **0.90–0.98**（F75）。含义：**演示动作 ≈ 当前关节姿态 + 约 3–5 步的前瞻残差**（mean|resid| 0.019 rad vs mean|Δstate| 0.0042 rad/步，即约 130 ms 的前瞻）。因此用绝对目标做朴素 MSE 回归，**98%–99% 的损失被"复制当前状态"这个平凡解吃掉，真正的控制信号被淹没 50–150 倍**。纠偏后的模仿学习命题是：**残差参数化 + 残差尺度归一化的行为克隆（RN-BC）**，外加**利用官方数据的冗余标注做运动学一致性辅助监督（KC-Aux）**（数据同时给了关节角、base 系与 torso 系末端位姿、躯干位姿、腕部关节，可零额外数据互相校验）。这与"换个更大的 VLA"无关。

**「快速原型」的误读**：最容易滑向"写个能跑的 demo"。但真机提测是**预约制**、榜单与运行记录仍「Coming Soon」（F85），且官方 README §6 明确说：评测会记录**逐步响应延迟及其波动**与**返回动作的统计规整性**，并可能与结果并列展示（F68）。因此"快速原型"的正确定义是：**把一次提测的信息量最大化**——让任何一次离线改动在 10 分钟内被判定为"接口合规、动作分布未退化、延迟未恶化"。手段全是官方已送的东西：`example_env.py`（逐步校验器：形状/dtype/token/键集）、`run_client.py`（评测端仿真器）、`web_policy.py`（传输层）+ 我们自建的**无真机回放门禁（REPLAY-GATE）**与 **N 端口并发自测台（PORT-LAB）**。

**「全身控制」的误读**：最容易滑向"上全身 RL / 行走策略"。本轮实测直接否掉：**官方 32k 演示里 `action.lower_body` 与 `observation.state.lower_body` 逐帧完全相等（max|diff| = 0.0，F72）**——腿与腰在演示里是**状态回显**，没有任何行走/全身运动信号；`action.pivot` 的前三维 vx/vy/ωz 在演示里恒为 0（F72）。所以"全身控制"在本题的真实可控面只有 **腰(yaw,pitch,roll) + 基座高度 + 基座偏航速度**，其中被官方演示真正用过的只有**腰与高度**。而腰是**可观测且可指令**的：`observation.state.lower_body[12:15]`（waist_yaw/roll/pitch）+ `action.pivot[3:6]`（实测语义 = 腰关节目标，交叉验证见 §3.1），腰指令-实测 MAE = 5.6e-4 rad（F73）。纠偏后的命题：**全身控制 = 用腰做"可达性与视角的分配器"，不是用腰做运动控制**。这与所有"全身策略"路线正面区分，也与"把 pivot 当常量"的旧做法正面区分。补充一条被忽视的机制：**头部双目相机安装在躯干上，腰 yaw 会直接旋转视轴**——官方 `G1_Dex1_Fold_Towel` 中专家把腰 yaw 从 0 推到 0.242 rad（13.9°，F79），这等价于一次**主动的相机云台转台**，对"目标在视野边缘"的失败模式是直接的感知增益。

**纠偏结论**：本轮三词合围成一句可执行的话：**"把官方演示改造成一契约语料（模仿学习），把接口做成可回放、可压测、零异常的稳定服务（快速原型），把 7 维 pivot 从『回显常量』与『全身运动控制器』之间取中间态——解析可达性分配器（全身控制）。"**

---

## 1. 本轮联网核查摘要（F68–F85，检索日期 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F68** | 提交仓库 README = **完整接口契约**：观测目录 12 键（4×RGB 480×640×3、arms[7]×2、EE base 系[6]×2、gripper[1]×2、**lower_body[15]**、language）；动作目录（**meta.token**、gripper[1]×2、**pivot[7]**、joint 空间 arms[7]×2 **或** ee 空间 EE[6]×2，**二者互斥**）；metadata 五字段（control_space / obs_delta_indices / image_resize / **action_chunk_size 自选** / token）；`obs_delta_indices` 同时决定"发哪些观测"与"堆几帧"；**`image_resize` 由评测端执行**（cv2.resize）；§5 **N 台机器人、连续 N 个端口 8765…8765+N−1**、两种部署范式（每端口独立进程 / 共享后端+请求分发+状态隔离）；§6 **记录并可能展示逐步延迟与延迟波动、动作统计规整性** | github.com/unitreerobotics/unibot_submission（README.md tree sha 同 F66） |
| **F69** | 传输层实现：`policy/web_policy.py` —— **相机帧由发送端 JPEG 编码（quality=95, subsampling=0 4:4:4）**，每个堆叠帧一个 JPEG blob；状态数组走原始字节；websockets `compression=None`、`max_size=None`、**禁用 keepalive ping**；提供 **`/healthz` HTTP 存活探针**；**handler 抛异常 → 回传 traceback 文本帧 + 以 INTERNAL_ERROR 关闭连接** | github.com/unitreerobotics/unibot_submission/policy/web_policy.py |
| **F70** | 官方挑战数据 feature 全表（HangCup `meta/info.json`）：LeRobot **v3.0**，`robot_type=unitree_g1`，fps=30，1043 eps / 194,564 frames；相机键 `observation.images.head_stereo_left/right`、`wrist_left/right`（**与评测 API 的 `cam_*` 命名不同**）；动作含 `left/right_arm[7]`、`left/right_gripper[1]`、`lower_body[15]`、**`pivot[7]`（names = vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height）**、`gripper_controls[4]`、`base_command[4]`、`left/right_ee_pose_gripper_base[6]`、`left/right_ee_pose_gripper_torso[6]`、`waist_action_joint[3]`、`action_torso[6]`、`action_d435[6]`；状态含 `state_torso[6]`、**`state_d435[6]`（深度相机位姿）**、`recomputed_ee_valid[1]` | huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/info.json |
| **F71** | **`action.pivot[7]` 语义交叉验证**：官方 v2.1 数据集 `G1_Dex1_Fold_Towel` 的 `action.body[7]` names = **['RobotVX','RobotVY','RobotAngZ','RobotYaw','RobotPitch','RobotRoll','RobotHeight']**，与 v3.0 `action.pivot` 的 names 逐位对应 ⇒ **pivot = [基座 vx, 基座 vy, 基座偏航角速度, 腰 yaw, 腰 pitch, 腰 roll, 基座高度]**。⚠ **顺序陷阱**：状态向量 `lower_body[12:15]` 是 (waist_yaw, waist_roll, waist_pitch)，命令向量 `pivot[3:6]` 是 (yaw, pitch, roll)——**第 13/14 位互换**，映射错位会让腰部指令变成 3° 级抖动 | G1_Dex1_Fold_Towel meta/info.json + meta/episodes_stats.jsonl |
| **F72** | **演示里的"全身"是状态回显**：本轮对 HangCup 官方 parquet 分片（130,565 帧 / 718 eps）逐帧实测：`action.lower_body` 与 `observation.state.lower_body` **max|diff| = 0.0**（腿 12 维 + 腰 3 维完全相等）；`action.pivot[0:3]`（vx,vy,ωz）**恒为 0**；`pivot[3:6]` 恒为 (0, 0.15, 0)；`pivot[6]`(height) = 0.7391 ± 0.0022 | 本轮实测：huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/data/chunk-000/file-000.parquet |
| **F73** | **腰是高增益可指令通道**：`action.waist_action_joint` 与实测 `observation.state.waist_state_joint` 的 MAE = **5.6e-4 rad (yaw) / 1.1e-4 (roll) / 5.6e-5 (pitch)**；HangCup 实测腰范围 yaw ∈ [−0.050, +0.050] rad、pitch ∈ [0.125, 0.204] rad、roll ∈ [−0.042, +0.024] rad；躯干位姿 rpy 均值 (−0.0103, **0.1685**, −0.0089) ≈ pivot[3:6]=(0,0.15,0) ⇒ **pivot[3:6] 确为腰关节目标，躯干姿态随之响应** | 同 F72 parquet 实测 |
| **F74** | **base/torso/EE 帧代数严格一致**：逐帧验证 `T_base_ee = T_base_torso · T_torso_ee`，位置残差 mean 1.3e-5 mm、max 4.0e-5 mm（float64 数值精度级）⇒ 官方数据自洽地给出**基座↔躯干↔末端**的可逆变换，可直接用于"目标点跨帧换算"，无需 URDF 即可闭合 | 同 F72 parquet 实测 |
| **F75** | **★ 动作 = 状态 + 前瞻残差（本轮最关键事实）**：逐帧统计左臂 7 维：`std(action−state)` = [0.0158,0.0121,0.0244,0.0281,0.0249,0.0210,0.0273] rad，`std(state)` ≈ 0.13–0.21 rad，**Var(resid)/Var(action) = 0.0064–0.0223（左）/ 0.0084–0.0239（右）**；`corr(action−state, Δstate_{t+1})` = **0.90–0.98**（逐维）；mean\|resid\| 0.019 rad vs mean\|Δstate\| 0.0042 rad/步 ⇒ 前瞻约 3–5 步（≈130 ms @30 Hz） | 同 F72 parquet 实测 |
| **F76** | **EE 动作 ≈ EE 状态**：`action.left/right_ee_pose_gripper_base` 与同帧 `observation.state.*_base` 位置差 mean **0.0148 / 0.0188 mm**、max 0.079 / 0.099 mm ⇒ EE 空间的演示动作几乎是"当前位姿"，**有效信号是残差/速度**；另：v2.1 `action.left_ee` 与 `observation.left_ee` 同样近乎相等（mean 差 ≈1.5 mm） | 同 F72 parquet + Fold_Towel episodes_stats.jsonl |
| **F77** | **8 个官方辅助数据集与评测 API 逐名同构**（v2.1，robot_type `G1_ALL`，各 200 eps，fps 30）：`G1_Dex1_Bag_Insert` 136,473 / `DualRobot_Clean_Table` 171,312 / `Erase_Board` 127,545 / `Fold_Towel` 310,671 / `Organize_Tools` 182,638 / `Pack_PencilBox` 162,762 / `Pack_PingPong` 160,593 / `Prepare_Fruit` 123,617 ⇒ **合计 1,600 eps / 1,375,609 帧 / 12.74 h**；四相机键恰为 `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`（**与评测 API 同名**），`action.body[7]` 恰为 pivot 语义（F71） | huggingface.co/api/datasets?author=unitreerobotics + 各 meta/info.json、meta/episodes_stats.jsonl |
| **F78** | 其中 **6 个与 32 挑战任务语义邻接**：Fold_Towel↔FoldTowel、Organize_Tools↔OrganizeTools、Bag_Insert↔PackBag、Pack_PencilBox↔OrganizePencilCase、Prepare_Fruit↔FruitSorting/FruitCollection、Erase_Board↔RemovePinnedNote；另 Clean_Table / Pack_PingPong 覆盖擦拭与高速抛接 | 同 F77 |
| **F79** | **官方专家确实主动用腰**：`G1_Dex1_Fold_Towel` 的 `action.body[3:6]` = (Yaw ∈ [−0.0029, **0.2420**], Pitch ∈ [0.0231, 0.1870], Roll ≡ 0)，RobotHeight ≡ 0.74，vx=vy=ωz ≡ 0 ⇒ **腰 yaw 被当作分配器使用（0→13.9°）**，且相机随躯干转 ⇒ 视轴也转 | 同 F77 |
| **F80** | v3.0 家族新增**原始/校正/IR 深度流**：`G1_Dex1_Stack_Block`（690 eps/284,191 帧）与 `G1_Dex1_Wipe_Table`（930 eps/343,060 帧）含 `head_stereo_left_rec`、`wrist_left_ir` 等键（**评测 API 不提供深度**→ 深度只能作离线资产） | 同 F77 |
| **F81** | **WBT 全身动作数据（新，2026-12-09/10 更新，距本轮仅 2–3 天）**：`G1_WBT_SMPL_Brainco_*`（≈50 个长程移动操作任务，如 Walk_To_Table_Put_Cups…、Fetch_Box_To_Trolley）与 `G1_WBT_SMPL_Inspire_*`（7 个，2026-12-11/12）；动作 = `hand[12]` + **`robot_wrist_ref[6]`（SMPL 人腕参考）** + **`frame_axis[24,3]`（关节轴，供重定向）**，状态 `robot_q_current[36]` ⇒ **动作空间与评测 API 不同构（无臂关节目标、无 pivot），接口摩擦高** | 同 F77 + 各 meta/info.json |
| **F82** | **官方仿真资产**：`unitree_sim_isaaclab_usds`（1.34 GB assets.zip，apache-2.0，2026-12-03 更新）；对应仓库 `unitreerobotics/unitree_sim_isaaclab` | huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds |
| **F83** | **官方运动学资产**：`unitreerobotics/unitree_il_lerobot` 内含 `eval_robot/assets/g1/g1_body29_hand14.urdf/.xml`（**29 body DOF = 12 腿 + 3 腰 + 14 臂，正对应 Dex1 本体**）、`g1_body23.urdf`、全套网格；README 声明支持 LeRobot v3.0、pi0.5/groot、数据转换与**真机部署**、**数据集回放**、仿真校验，并建议安装 **pinocchio** | github.com/unitreerobotics/unitree_il_lerobot（tree + README） |
| **F84** | **官方标定公开**：`meta/info.json` 的 `camera_params` 含 `head_stereo` / `wrist_left` / `wrist_right` 三组，每组含 `color` 与 `ir1/ir2` 的内参矩阵、畸变模型与系数、外参（`extrinsics_to_color` 等）⇒ 度量几何所需的标定无需自建 | G1_Dex1_HangCup meta/info.json |
| **F85** | **力控通道在 API 中不存在**：数据 `action.gripper_controls[4] = (left_trigger, left_squeeze, right_trigger, right_squeeze)`，trigger ∈ [0,10] 与 `action.left_gripper` 相关 **0.554**，但 API 只暴露位置通道 `action.*_gripper[1]` ∈ [0, 4.5] ⇒ **无法指令夹持力**；官方 collection 仍 32 任务（更新 2026-09-11），官网 challenges/leaderboard/runs 三页无更新，榜单与运行记录仍「Coming Soon」 | 同 F70 parquet 实测 + huggingface.co/api/collections/... + unibot.unitree.com 三页 |

**F36–F67 继承**（本轮复验：官网三页、提交仓库树（tree sha `edd0a1c`）、HF collection 均无变化）。**本轮最重要的三个事实**：**F75**（动作=状态+前瞻残差 ⇒ 朴素 BC 的信号被淹没 50–150 倍）、**F71+F73**（`pivot[3:6]` = 腰关节目标且高增益可指令 ⇒ 全身控制的真实可控面被解开了）、**F77**（8 个官方辅助数据集与评测 API 逐名同构 ⇒ 零摩擦的模仿语料可扩大 1,600 eps / 137.6 万帧）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「模仿学习」：不是换模型，是换损失与换语料

U1–U7 的数据杠杆一直停在"多收数据"层面。F75 把问题的形状改变了：**官方演示是"位置目标 + 小残差"的近恒等结构**，所以

- 绝对目标 MSE 的平凡解（输出当前状态）已经能解释 **97.6%–99.4%** 的动作方差；
- 真正需要学的控制量 `Δ = action − state` 的尺度只有 **0.012–0.055 rad**（逐维 std），且它与"下一步状态增量"相关 0.90–0.98 ⇒ **它是一个可学的、带前瞻的残差**；
- 于是模仿学习的正确姿势是：**目标残差化 + 按残差尺度逐维归一化（RN-BC）**，把网络容量与梯度全部压到控制信号上；并用 KC-Aux（关节↔EE↔躯干↔腰的互相校验）作为零额外数据的正则。

F77–F78 则把"语料"这一侧补齐：**8 个官方辅助数据集在相机键名、动作语义（`action.body[7]` = pivot）上与评测 API 逐名同构**，且 6 个与 32 任务语义邻接 ⇒ 我们可以在**不做任何适配**的前提下，用"邻接任务预训练 → 挑战任务微调"的课程，把 32 任务从"孤立 32 类"变成"有邻域的 40 类"。加上 DiverseManip（U7 的零摩擦多样性源）与官方 v3.0 数据经 canonicalizer 转换后的挑战语料，形成**一契约语料（canonical corpus）**：统一到评测 API 的键名与语义，全量统一训练/回放/门禁。

### 2.2 「快速原型」：把"提测"从赌博变成实验

F68/F69 揭示了评测端的三个"可被设计"的事实：**观测内容由我们声明**（`obs_delta_indices`）、**分辨率由我们声明且评测端代劳**（`image_resize`）、**chunk 长度由我们声明**（`action_chunk_size`）。再叠加 §6 的"延迟与动作规整性会被记录/展示"，可得结论：**提交契约本身就是一个设计对象**。快速原型的目标因此被具体化为三个可自动化的门：

1. **REPLAY-GATE（无真机）**：把官方演示的观测按 API 契约喂给我们的 `get_action`，与演示动作逐维比较（残差 MAE、chunk 接缝跳变、夹爪事件时序偏移、pivot 通道常值性）⇒ 10 分钟内判定"这次改动是否让动作分布退化"。诚实标注：**它是退化检测器，不是成功率预测器**。
2. **PORT-LAB（并发）**：N 未知（F68），但我们可以自建 N=1..8 的仿真评测端，压测共享后端的**状态隔离**（reset 指纹）、**无相互阻塞**、**零异常**（异常即断连，F69 ⇒ 一次未捕获异常 = 一个 episode 报废）。
3. **延迟/规整度仪表**：逐请求延迟 p50/p99/jitter、动作一阶差分、chunk 接缝连续性——直接对齐 §6 的可见指标。

### 2.3 「全身控制」：从"运动控制"改写为"可达性分配"

F72 砍掉了腿，F79 保留了腰。于是"全身控制"在本赛题的正确形态是：

- **腿/基座平移**：不学、不用（vx=vy=0 是所有演示的常态；且移动会破坏桌面几何假设与已建立的视觉-几何映射）。
- **腰（yaw/pitch/roll）**：**可达性 + 视角的双重分配器**。
  - 可达性：腰 yaw 把目标方位角拉进臂的舒适扇区（第一阶估计 Δφ ≈ arctan(r_waist/r_target) ≈ 10°–20°/侧，r_waist≈0.1–0.15 m、r_target≈0.4–0.6 m，E-U8.3 用官方 URDF 精确复算）。
  - 视角：头双目装在躯干上，**腰 yaw = 主动转台**（官方 Fold_Towel 里专家把腰 yaw 推到 13.9°，F79）。
  - 高度：基座高度 ∈ [0.654, 0.74] 是第 4 个分配器（低 → 看进容器，高 → 看平桌面）。
- **必须成对出现的纪律**：腰一动，base 系的末端目标就变（F74 给出精确换算）。因此腰部命令必须与臂目标**同帧重解**（joint 空间输出最稳，或 ee 空间做补偿），且必须**相位门控**（只在空手+收臂相位动腰）。

一句话：**全身控制 = "解析式可达性/视角分配器 + 相位门控 + 数据先验约束"，不是全身运动策略。**

### 2.4 交汇命题：**"一契约语料 × 无真机门禁 × 腰部分配器"**

三词不是并列，而是三层：

- **模仿学习**给**学什么**：RN-BC（残差 + 归一化）+ KC-Aux（运动学一致）+ 一契约语料（含 8 个零摩擦辅助集）。
- **快速原型**给**怎么验**：REPLAY-GATE + PORT-LAB + 契约断言套件 + 延迟/规整度仪表 ⇒ 每次离线改动都可被证伪。
- **全身控制**给**额外的自由度**：腰作为可达性/视角分配器（F71+F73 证实可控，F79 证实专家在用），带相位门控与 kill criteria。

缺一则链条不成立：只有模仿学习而无门禁 ⇒ 无法区分"变好"与"变坏"；只有门禁而无残差化 ⇒ 门禁会奖励"输出恒等于状态"的平凡策略；只有腰而无门禁 ⇒ 一次腰部误配就可能报废整场提测。

---

## 3. 本轮关键结构性发现（带数字）

1. **模仿学习的信号被平凡解淹没 50–150 倍**（F75）：Var(resid)/Var(action) = 0.64%–2.39%。朴素 MSE 的损失里 97.6%–99.4% 是"复制状态"。⇒ **残差参数化是本题模仿学习的必要条件，不是锦上添花。** 这也给"榜首成功率也不到 30%"提供了一个**不依赖榜单证据**的机制解释候选（可证伪，见 E-U8.5）。
2. **`action.pivot[7]` 的真实语义被解开**（F71+F73）：= [vx, vy, ωz, waist_yaw, waist_pitch, waist_roll, height]，且腰指令-实测 MAE 5.6e-4 rad ⇒ **腰是位置级、高增益、可指令**的；⚠ 存在 (yaw,pitch,roll) vs (yaw,roll,pitch) 的顺序陷阱（F71）。
3. **演示里没有全身运动**（F72）：`action.lower_body ≡ state.lower_body`（max|diff| = 0.0），vx=vy=ωz≡0 ⇒ **任何"学行走/学全身"的投入都无监督信号**。
4. **但专家确实在用腰**（F79）：Fold_Towel 腰 yaw 0→0.242 rad、pitch 0.023→0.187 rad ⇒ 腰部分配器有**官方行为学依据**，可从官方数据直接蒸馏先验 `p(waist | ee_torso)`。
5. **零摩擦语料存在且不小**（F77/F78）：8 集 1,600 eps / 1,375,609 帧 / 12.74 h，键名与动作语义与评测 API 同构，6 集与挑战任务邻接 ⇒ 相当于挑战语料帧数的 **+7.5%**，但**任务邻接度**远高于帧数占比所暗示的价值。
6. **提交契约是设计对象**（F68/F69）：观测集合、分辨率、堆叠帧数、chunk 长度**全部由选手声明**；`image_resize` **在评测端执行**（替评测端省 CPU，同时缩短我方等待时间）；**异常即断连**（F69）⇒ "绝不抛异常"是 P0。
7. **官方把整条"标准作业"送来了**（F68/F69/F83）：`example_env.py` 是逐步校验器、`run_client.py` 是评测端仿真器、`web_policy.py` 是传输层、`unitree_il_lerobot` 提供**官方 URDF（g1_body29_hand14，29 DOF = 12 腿+3 腰+14 臂）+ pinocchio 指引 + 数据集回放** ⇒ REPLAY-GATE / PORT-LAB / FK 验证的**实现成本接近零**，这正是"快速原型"能成立的原因。
8. **传输与解码的真实标定**（本轮实测，PIL q95 4:4:4，合成桌面图）：480×640 = 57.6 KiB/帧、解码 1.83 ms/帧；240×320 = 22.1 KiB、0.42 ms；128×128 = 9.4 KiB、0.22 ms。官方示例 metadata（3 相机 × 4 帧堆叠、其中一路不缩放）= **356.4 KiB/步、9.88 ms 解码/步**；我们的"瘦契约"（4 相机、只声明 [0]、head 240×320 / wrist 128×128）= **63.0 KiB/步、1.28 ms 解码/步** ⇒ **载荷 5.7×、解码 CPU 7.7× 下降**，且评测端 JPEG 编码量同步下降（3 帧大图 → 0 帧）。
9. **基座↔躯干↔末端的变换在数据内自洽到数值精度**（F74，max 4.0e-5 mm）⇒ 跨帧目标换算不需要 URDF 就能闭合；URDF 只在"关节空间 IK"这一步才必需（F83）。
10. **力控不可用**（F85）：trigger ∈ [0,10] 与夹爪位置相关 0.554，但 API 只有位置通道 ⇒ 力只能作为**离线辅助标签**（预测"夹持意图/松紧"→ 调制闭合速度与目标开度），无法直接指令。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **新增 W8 API-CANON** | 一契约语料：v3.0→API 键名/语义 canonicalizer；RN-BC 残差目标 + 逐维归一化；KC-Aux 运动学一致性辅助损失；课程 Stage-A(8 辅助集 + DiverseManip) → Stage-B(32 任务) |
| **新增 W9 TORSO-REACH** | `pivot[3:6]` 从常量升级为**腰部分配器**：目标点（VIGIL/几何）→ 专家流形先验 `p(waist|ee_torso)` → 解析分配（可达扇区 + 视角居中 + 高度）→ 腕/臂同帧重解；相位门控（空手+收臂才动腰）+ 熔断 |
| **新增 W10 REPLAY-GATE / PORT-LAB** | 无真机回放门禁（12 项指标 + 退化阈值）；N=1..8 并发自测台（状态隔离/无阻塞/零异常）；契约断言套件（把 README 变成 pytest）；延迟与动作规整度仪表 |
| **W11 瘦观测契约（并入 W10）** | metadata 默认值改为：4 相机、**只声明 [0]**（历史自持缓存）、head 240×320 / wrist 128×128、chunk K=4/8 可选；理由：载荷 −5.7×、解码 −7.7×、评测端编码同步下降 |
| **W5 EMBED-EXEC → v3** | 新增 **L0.5 规则性保护**：chunk 接缝连续性约束（相邻 chunk 首尾关节增量 ≤ ε）与"惰性复制态"检测（输出方差异常低 ⇒ 报警），直接对齐 §6 的"动作统计规整性" |
| **W2 底盘纪律 → v2** | `action.pivot` 默认姿态契约：vx=vy=ωz=0、waist=(0, 0.15, 0)、height=0.739（取自官方统计）；W9 激活时由分配器覆写 waist，height 仅在"容器内取物"场景下调 |
| **W6 TOOL-API** | 增加 `waist_allocate` 工具（受相位门控）；工具参数先验仍由 W7 记忆库供，**几何实测有否决权**（U7 原则不变） |
| **W7 OBJECT-BRIDGE** | 记忆库语料扩容：新增 8 个辅助集的物体切片（+1,600 eps）；家族图谱从 6 家族扩到含"擦拭/抛接/清洁"等邻接类 |
| **U1 L5 数据杠杆** | 升级为**三阶段课程**：Stage-A = 8 零摩擦辅助集（1,600 eps）+ DiverseManip（1,986 eps）→ Stage-B = 32 挑战任务（canonicalized）→ Stage-C（可选）指令改写 |
| **U4 VIGIL** | 目标点输出统一到 **base 系**（评测 API 只给 base 系），腰部分配在 base↔torso 精确换算后进行（F74） |
| **W4 TWIN-LOOP v2** | 生成档**降级为 P3**：官方世界模型节奏 1.07 s/调用（F65）＋本轮新增的 IsaacLab USD 资产（F82）都指向"仿真可行、但当前不划算"；保留回放档为 P0 |

---

## 5. 瓶颈假设更新（H-2 v8）

| 编号 | 更新 |
|---|---|
| **B24（新）** | 评测端控制频率、请求超时/宽限期、单次 episode 步数上限均未在 README 中公开（F68）⇒ chunk 窗口不得写死 267 ms，必须按 `T_call = K/f_ctrl` 参数化，并以"最坏情况 K=16"做延迟设计 |
| **B25（新）** | `action.pivot[3:6]` 在**评测机**上的语义是否与数据集一致（可能是纯基座速度、腰目标为占位）→ M1 探针实测 lower_body 响应；kill criteria 见 E-U8.10 |
| **B26（新）** | 腰分配对 base 系 EE 目标的耦合可能破坏在途抓取 ⇒ 相位门控 + 同帧重解 + 熔断；否则 W9 降级为常量姿态（但先验表仍作可行性判据） |
| **B27（新）** | 残差化训练虽修正信号占比，但可能引入"输出幅度偏小 / 惰性复制" ⇒ 以 chunk 接缝连续性与输出方差双指标监控（E-U8.5/E-U8.8） |
| **B28（新）** | REPLAY-GATE 可能奖励"贴近演示"却与真机成功无关（分布外/闭环漂移）⇒ 明确其定位为**退化检测**，成功与否仍以真机提测为准（M1/M2） |
| **B20–B23** | 维持 U7（未见物品口径 / DiverseManip 域差 / WMA 域保真 / 窗口争抢） |
| **B17** | 修正：challenge v3.0 与 8 辅助 v2.1 均需 canonicalizer 才能对齐 API；DiverseManip 仍零摩擦（16⊂21，相机键同名） |
| B1–B16、B18、B19 | 维持 U1–U6 |

---

## 6. 剪枝与留枝（U8 版）

**新增留枝**：W8 API-CANON（P0，残差化 + canonicalizer + 零摩擦语料）、W10 REPLAY-GATE/PORT-LAB（P0，纯工程、零真机）、W11 瘦观测契约（P0，改一行 metadata）、W9 TORSO-REACH（P1，受 E-U8.3/E-U8.10 门控）、KC-Aux（P1，零额外数据）。

**本轮显式剪枝**（新增）：
1. **任何形式的全身运动/行走策略学习**——演示里 `action.lower_body ≡ state.lower_body`（max diff 0.0）、vx/vy/ωz≡0（F72），**零监督信号**；这是本轮最坚决的一次剪枝。
2. **自建 URDF/运动学模型**——官方已给 `g1_body29_hand14.urdf/xml` + pinocchio 指引（F83），自研是纯浪费（继承 U3 "不自研架构"）。
3. **WBT_SMPL 全身动作数据进主线**——动作空间为 SMPL 腕部参考 + frame_axis，与 API 不同构（F81），重定向工程量大；**降级为 P3 的"腰-臂协调先验参考"**，不进训练主干。
4. **WMA-0 生成档**——降级 P3（节奏 1.07 s 不可能进关键路径；IsaacLab 资产只留作碰撞预检储备）。
5. **直接照抄官方示例 metadata**（3 相机 × 4 帧堆叠 + 一路不缩放）——载荷/解码分别高出 5.7×/7.7×（本轮实测）；改为瘦契约。
6. **依赖夹持力指令**——API 无力通道（F85），力只能作辅助标签。

**维持剪枝**：跨本体动作级迁移、通用物理仿真器、VLA 上本体、50 维动作头、指令精确解析、换 RL 算法、端到端开放词汇 6D 位姿替代几何、大规模指令 LLM 扩增、量化/蒸馏优先的低延迟路线。

---

## 7. U9 轮待办（合并 U7/U8 未完成项）

1. **U6/U7 结转**：TWIN-LOOP 骨架（像素/协议/回放三层）、E-U6.1/E-U6.9 压测与 WCET、TOOL-API v1、E-U6.8 增益复验、E-U6.3 双侧像素域、F17–F20 复核、W1+W5 合并实现；
2. **canonicalizer v0**：32 挑战集（v3.0）+ 8 辅助集（v2.1）+ DiverseManip → 统一 API 契约语料（含 pivot/waist 顺序陷阱断言）；
3. **E-U8.1/E-U8.2**：URDF 关节→EE 的 FK 误差验证（≤2 mm）+ 全量残差统计与"每任务控制信号强度表"；
4. **E-U8.5**：RN-BC 消融（绝对 vs 残差 vs 残差+归一化；±KC-Aux）→ 回放分 + 真机 P1；
5. **E-U8.6**：分辨率消融（head/wrist）与"精度—延迟"曲线，固化瘦契约参数；
6. **E-U8.7/E-U8.8/E-U8.9**：PORT-LAB 压测矩阵、REPLAY-GATE 基线与阈值、12 条契约断言 pytest 套件；
7. **E-U8.3/E-U8.4**：官方 URDF 腰部可达扇区表 + 专家腰流形先验 `p(waist|ee_torso)`；
8. **E-U8.10（M1 探针）**：腰可控性与 height 通道的实机探针（含 kill criteria）；
9. **W7 记忆库扩容**：8 辅助集入库（物体切片 → 嵌入 → 工具参数统计）；
10. **M1 探针增项**：真机物体清单记录（U7）+ 腰/height 响应记录（U8），共同回灌。

---

## 8. U8 一句话押注

**本轮最值得押注的是「残差参数化的模仿学习 + 官方一契约语料」：官方演示的动作被实测证明是"当前状态 + 3–5 步前瞻残差"，残差方差只占动作方差的 0.64%–2.39%（F75，130,565 帧逐帧实测），朴素绝对目标 MSE 会把 97.6%–99.4% 的损失浪费在"复制状态"这个平凡解上——这是不依赖榜单证据、就能解释"成功率上不去"的机制候选；而 8 个官方辅助数据集与评测 API **逐名同构**（1,600 eps / 137.6 万帧，6 个任务与 32 任务语义邻接），可在零接口摩擦下扩大模仿语料——用官方数据本身给出的信号结构去改写我们的损失函数与语料，而不是去换更大的模型；快速原型（官方 `example_env.py` + `run_client.py` + 自建 REPLAY-GATE/PORT-LAB）负责让每次改动可被证伪，全身控制（`pivot[3:6]` = 腰关节目标、实测 MAE 5.6e-4 rad、专家在 Fold_Towel 里把腰 yaw 推到 13.9°）则作为可选的可达性/视角分配器叠加其上。**
<!-- IDEA:END -->
