# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
## 0. 本轮产物概览

本轮（灵感词：**末端位姿 / 语言指令 / 6D位姿估计**）在 PACE-32（D-SKILL / ENDURE / LEDT）与 LATENT-PLAN（LACS / VIT / TSWP）之上，提出 **LAF-6D（Language-Anchored Functional 6D Frame，语言锚定的功能 6D 坐标系）**。核心不是再训练一个更大的 VLA，而是改变动作的几何接口：

1. **语言程序编译器 L2F**：将 32 个任务 × 5 条同义指令编译成 `(目标物体/功能部位, 手臂, 原语序列, 功能帧类型, 误差容限)`；在线轻量编码器，不上在线 LLM。
2. **伪 6D 监督引擎 FrameMine**：从 33k 条演示的 30Hz 末端位姿、夹爪事件、立体/腕部视觉中，自监督生成功能 6D 帧与规范关键位姿，不需要人工 6D 标注或 CAD。
3. **功能 6D 帧估计器 F6D**：从 4 路 RGB（头 stereo + 腕部）、本体状态和语言程序预测活动功能帧 $F_t$ 及其不确定性。
4. **相对末端位姿策略 R6D**：VLA 在功能帧规范坐标中预测相对末端位姿/关键位姿 $K$，执行时合成 $E^*=F_tK$；同时由 **FrameGuard** 做动态帧跟踪、验证、扰动重锚与不确定性回退。

产物清单：`laf6d/` 代码原型、`frame_ontology.json`、`framemine_se3_ba.py`、伪 6D 帧数据集与置信度、32×5 语言程序标注、F6D 小模型、帧相对动作头、FrameGuard 状态机、离线/真机实验矩阵与 Go/No-Go 报告。

> 检索日期：**2026-12-31**。本文件区分“已核实事实”“推断”“待验证假设”。主数据集合 `unibot-v1-challenge` 在检索时返回 401（gated），但 32 个任务子库和 `leaderboard_data.json` 可读取。

---

## 1. 证据台账

### 1.1 官方排行榜 JSON 的定量证据（检索日期 2026-12-31）

抓取 `https://unibot.unitree.com/leaderboard_data.json`（HTTP 200，44,950 字节，`generated_from: gen_leaderboard.py`），包含 32 个任务名与 8 个通才模型（`specialist` 为空），每模型含 32 条 `task_metrics`（`success_rate`、`avg_duration_sec`、`step_score`）。

| 排名 | 模型 / 团队 | 平均成功率 | 平均步骤分 | 步骤分-成功率 | 平均时长(s) |
|---:|---|---:|---:|---:|---:|
| 1 | MolmoAct2 / DexHacker | 29.7 | 39.0 | 9.3 | 44.0 |
| 2 | WALL-OSS-0.5 / Generalist Robotics | 28.5 | 38.9 | 10.4 | 43.7 |
| 3 | DreamZero / World Model Lab | 27.9 | 37.9 | 10.0 | 44.6 |
| 4 | Spirit-v1.5 / VLAGO | 25.9 | 34.4 | 8.5 | 45.2 |
| 5 | DM0 / Embodied AI Institute | 23.5 | 31.7 | 8.2 | 45.1 |
| 6 | PI-0.5 / RoboReasoner | 22.8 | 30.6 | 7.8 | 43.9 |
| 7 | GigaBrain-0 / xembody | 22.6 | 29.5 | 6.9 | 43.8 |
| 8 | GR00T N1.5 / Humanoid Dynamics | 20.5 | 28.1 | 7.6 | 44.7 |

观察（由 8×32 表计算）：

- 平均时长仅 43.7–45.2 秒，远低于单次 180 秒上限；成功率与任务时长的跨任务 Pearson 相关仅 −0.20 到 +0.27。**时间预算不是主要失败模式**。
- 步骤分比成功率普遍高 6.9–10.4 分，提示大量失败是“做了一部分但最后没有跨过成功阈值”，与细粒度对位/接触/闭合失败一致（属于合理推断，官方步骤分细则仍待补）。
- 跨模型成功率均值最低的 12 个任务：Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8、Organize Stationery 22.5、Open Pill Bottle 22.7、Hang the Cup 23.0、Pick Out Battery 23.3、Zip Up 23.4、Pack Phone 23.9、Organize Pencil Case 24.1、Fold Towel 24.1、Stack Bowls/Arrange Test Tubes 24.1（后三者为 24.1 并列）。它们集中在**插拔、旋转/拧开、悬挂、薄件整理、拉链/变形物、长程对位**。
- 跨模型方差最大的任务：Hang the Cup（std 9.5，极差 29.4）、Remove Pinned Note（极差 27.0）、Color Arrangement（25.9）、Stack Bowls（25.0）、Place Photo Frames（24.4）、Organize Stationery（24.0）。这些任务对**物体帧/功能部位选择与朝向**高度敏感。

> 口径说明：这是官方站点的机器可读 JSON，不等同于实时可交互排行榜 HTML（后者可能是占位/JS 页面）；搜索索引快照中的旧数字不用于本报告的定量结论。

### 1.2 数据、接口与标定事实

| 项目 | 事实 | 来源 | 置信度 |
|---|---|---|---|
| 32 任务数据集合 | `unitreerobotics/unibot-v1-challenge-dataset`，32 个 `G1_Dex1_*` 任务库可读；主库 gated | `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset` | 高 |
| 数据规模 | 合计 **33,276 episodes / 18,282,246 frames / 30fps≈169.3h**；例如 HangCup 1,043 episodes、194,564 frames | 各任务数据卡与 `meta/info.json` | 高（合计按 32 库汇总口径） |
| 数据模态 | LeRobot v3，4 路 480×640 RGB：`head_stereo_left/right`、`wrist_left/right`；本体含 `left/right_ee_pose_gripper_base`、`left/right_gripper`、`lower_body`、`state_torso`、`state_d435`、`recomputed_ee_valid`；动作含 `action.left/right_ee_pose_gripper_base` 等 | 任务数据卡/features | 高 |
| 语言 | `meta/tasks.parquet` 每任务 5 条同义指令，字符串以 `@` 分隔；无逐步语言标注 | 已读 HangCup `tasks.parquet` 及数据卡 | 高 |
| 6D 标注 | **无物体 6D 位姿/CAD/实例掩码标签** | 数据 features/任务库 | 高（缺失）；需要自监督 |
| 提交接口 | `metadata`/`get_action`/`reset`；观测：4 路 RGB、`left/right_arm`[7]、`left/right_ee_pose_gripper_base`[6]、`left/right_gripper`[1]、`lower_body`[15]、`observation.language`；`control_space` 可取 `ee` 或 `joint`；有 `action_chunk_size`、`image_resize`、`token` | `https://github.com/unitreerobotics/unibot_submission` | 高；以最新模板复核 |
| 在线感知缺口 | API **不直接传 depth、物体位姿或相机标定**；头 stereo 双图与腕部图仍可用 | 同上 | 高 |
| 离线标定 | `unitreerobotics/uni_calib` 提供头 stereo/腕部内参、头 stereo 外参、手眼标定 | `https://github.com/unitreerobotics/uni_calib` | 中高；需核验实际评测机一致性 |
| 规则/合规 | 已知要求单一通才模型完成全部 32 任务；共享辅助感知网络/外部预训练权重是否许可，可读规则不完整 | Feishu 规则文档抓取为空；官方模板 | 低–中；必须向官方确认 |

### 1.3 相关先验与差异定位

| 工作 | 已做什么 | 对 UniBot 的缺口 / 与本轮差异 |
|---|---|---|
| **EquiKey**（arXiv:2612.40587，ICLR 2027） | 从初始 RGB-D 点云预测物体中心 SE(3) 等变关键位姿序列，条件给 VLA；支持 one-shot 适配 | 需要初始 RGB-D 重建/分割；**只预测一次**，动态/人为干扰下过期；未用语言选择功能帧与相对 EE 动作。本轮用离线轨迹自监督伪帧、不用在线 3D 基础模型，显式闭环重估与语言条件 |
| **RoboPCA**（arXiv:2603.07691，2026） | 语言条件下从**人体演示**学习 pose-centered affordance，输出接触点与相机系 EE 朝向，需 RGB-D/掩码 | 人体→机器人映射与手部姿态监督；输出相机系接触位姿，不是物体功能帧 + 相对 EE 轨迹。本轮只用机器人自身演示和 30Hz EE，无需人体数据 |
| **LanPose**（ECCV 2024 Workshops / 2025） | 语言指令回归物体/装配体 6D 位姿，需已知物体和装配 6D 标注 | 依赖 6D 标注与 CAD/装配对象；本轮无 6D 标签、无 CAD，改用功能帧和自监督 |
| **Language-Embedded 6D Pose for Tool Manipulation**（RA-L 2025，DOI:10.1109/lra.2025.3587559） | 语言 + 点云估计工具功能部件类别级 6D 位姿，使用合成标注数据 | 需合成 6D 标注/点云；本轮从演示 EE 轨迹+立体/腕部伪标注，模型面对 32 类未见物体 |
| **Text-Guided 6D Pose Rearrangement via Closed-Loop VLM Agents**（arXiv:2604.09781） | 推理时闭环 VLM 提出目标 6D 位姿，结合规划操作 | 推理时 VLM 交互慢、成本高；本轮在线只用小型策略/帧头，不上在线 VLM |
| **Phase-Conditioned Affordance Fields**（arXiv:2610.17281） | 相位条件 affordance 场、局部 anchor 规范化 | 未显式输出可执行 6D 功能帧和相对位姿动作；本轮把功能帧作为动作坐标系并闭环验证 |
| **DreamZero / MolmoAct / WALL-OSS** | 视频世界模型或 2D/3D 感知 trace/推理引导的 VLA | 它们把 3D 几何隐式放进表征；本轮显式测试“功能 6D 帧 + 相对动作”的可解释几何瓶颈，可与任一 VLA 动作头组合 |

关键空白：**现有工作要么需要 CAD/6D 标注/RGB-D 重建/人体数据，要么只做一次性世界系关键位姿；没有把语言编译成功能 6D 帧、从机器人末端轨迹自监督出 6D 帧、并让动作在帧相对坐标中执行以解决“无 6D 标签 + 无 depth API + 动态干扰”的组合问题。**

### 1.4 外部实践与规则备注

- `palontologist/unibot-muscle-memory`（PROGRESS.md，2026-12-22）：32 任务 Brain Router + 阶段 engram；记录盲定时阶段切换、夹爪 supervisor 阈值错误导致阶段标签与视觉监督错位；说明**显式视觉/几何验证**比固定阶段计时可靠。与本轮 FrameGuard、相对关键位姿验证一致。
- TabTabTab 公开复盘：16/32 chunk 缓存、编排器约 0.5s 调用、机器人每 0.5s 重问；其结论支持“少调用、缓存、异步”，但本轮排行榜 JSON 显示平均时长仅 ~44s，因此**不把延迟优化作为主线**。
- 规则文档 Feishu 链接（`https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`、`.../ZNHIdaGx0oPOlBxNVxkcswqqnnh`）在 2026-12-31 抓取为空，步骤分细则、共享辅助网络判定、额外数据/预训练许可均需复核。

---

## 2. 问题形式化

### 2.1 符号与坐标系

| 符号 | 定义 |
|---|---|
| $b$ | 机器人基座/世界坐标 |
| $e$ | 末端夹爪基座（gripper base）坐标；观测 $E_t=T^b_{e,t}\in SE(3)$，来自 `left/right_ee_pose_gripper_base` |
| $f$ | 活动物体/功能部位坐标（functional frame）；$F_t=T^b_{f,t}\in SE(3)$ |
| $K_t$ | 末端相对功能帧的位姿，$K_t=F_t^{-1}E_t$ |
| $\ell$ | 当前自然语言指令（挑战 API 的 `observation.language`，训练含每任务 5 条同义句） |
| $\pi=C_\phi(\ell)$ | 编译后的语言程序：目标槽、功能帧类型、手臂、原语序列、容差 |
| $E_k$ | 演示中事件关键位姿（抓取、抬升、预放、插入、旋转、释放等） |
| $K^*$ | 相对功能帧的目标关键位姿（策略输出或训练目标） |
| $A_t$ | 动作块；挑战接口支持 EE 6D 位姿 + 夹爪，或关节空间动作 |

### 2.2 功能 6D 帧本体（ontology）

完整物体 CAD 位姿不是必须的；完成操作需要的是**与接触/插入/旋转语义对齐的局部坐标系**。定义帧类型：

| 帧类型 | 原点 | $z_f$ 轴 | $x_f$ 轴 | 典型任务 |
|---|---|---|---|---|
| `grasp` | 抓取接触中心 | 接近方向（夹爪前向） | 夹爪闭合轴 | Hang the Cup、Pick Out Battery、Organize Tools |
| `insert` | 插口/承接面中心 | 插入方向（进入承接物） | 键槽/防呆方向 | Plug In Ethernet、Plug Charger、Arrange Test Tubes、Spell robot |
| `rotate` | 盖/旋钮/铰链中心 | 旋转/拧开轴 | 参考径向 | Unlock、Open Pill Bottle、Syringe Water Transfer |
| `place` | 目标放置中心/支撑面 | 支撑面法向或放置方向 | 槽/边对齐方向 | Place Photo Frames、Color Arrangement、Stack Bowls/Cups、Clear Plates |
| `hang` | 槽/挂钩中心 | 槽平面法向 | 槽/杆方向 | Hang the Cup、Store Racket |
| `local_point` | 拉链头/布边/折叠点 | 拉动/折叠方向 | 表面切向 | Zip Up、Fold Towel（非刚性，局部帧，不假设刚体 6D） |

- 每个帧带 `owner`：`object`（被抓物）、`receptacle`（承接物/目标位置）、`part`（可动部件）。
- 帧轴始终按语义正交化：$y_f=z_f\times x_f$；当某轴不可观测时，用另一轴的投影/重力/桌面法向补全（例如桌面任务中可假设支撑面近似水平，但作为软先验而非硬编码）。
- 一个程序可含多个帧槽（例如插头与端口、双手机械的两个目标）；动作目标相对当前原语的**活动参考帧**表达，而非永远是末端所持物体。

### 2.3 数据与动作表示

- 每条演示在有效帧上（`recomputed_ee_valid` 为真）有 30Hz $E_t$、夹爪状态与动作末端目标。
- 语言程序 $\pi$ 给出原语序列 $m_k$（复用 D-SKILL 词表：reach/grasp/lift/transport/align/insert/rotate/place/release/pull/fold 等）与每个原语的活动帧类型。
- 动作块在功能帧中表示：$K_{t:t+H}=F_t^{-1}E_{t:t+H}$；执行时还原 $E_{t:t+H}=F_tK_{t:t+H}$。当活动帧是承接物（静态）时，末端的插入/放置轨迹在帧坐标中与物体初始位姿无关。

### 2.4 目标与损失

$$
\min_{\theta,\phi,\psi}\ \mathbb{E}_{(E_{t:t+H},\ell,F)}\Big[
\mathcal{L}_{\text{act}}(\hat K_{t:t+H},K_{t:t+H})
+\lambda_f\mathcal{L}_{\text{frame}}(\hat F,F^{\text{pseudo}})
+\lambda_l\mathcal{L}_{\text{prog}}(\hat\pi,\pi)
+\lambda_u\mathcal{L}_{\text{unc}}(\hat\Sigma,F^{\text{pseudo}})
\Big]
$$

- 动作损失在帧坐标中计算：位置用 Huber，旋转用测地线损失 $\|\log(\hat R^\top R)\|_1$，夹爪用 BCE；对关键位姿加时间/顺序监督。
- 帧损失只在 FrameMine 高置信伪标签上计算；不确定性用异方差高斯（帧头学习 $\sigma$，低置信样本降权）。
- 语言损失：32×5 程序分类/槽位标注 + 同义句一致性（同一任务的 5 句应对应同一程序），大规模外部文本仅作可选增强，不作为前提。
- 评估指标与训练目标分离：最终以官方成功率/步骤分为准；离线指标用于门禁与失败归因。

### 2.5 相对不变性的准确表述（避免过度宣称）

若场景/物体相对基座发生刚体变换 $g$，且帧估计器满足 $\hat F'=g\hat F$，策略在帧坐标中输出不变的 $\hat K$，则目标末端位姿为 $g\hat F\hat K=g\hat E$，即动作随物体一起变换。**这是表示层的不变性设计目标，不是对真实相机视角变化的数学保证**：视点/遮挡/标定误差会破坏 $\hat F'=g\hat F$。因此必须用合成 SE(2)/小角度 SE(3) 变换、真实位置变化留出集和不确定性检测来验证鲁棒性，而不是只做形式声明。

---

## 3. LAF-6D 方法

### 3.0 架构总览

```text
离线数据（32 任务，33k 演示，30Hz EE + 4 路 RGB + 5 条指令/任务）
 ├─ L2F：语言 → 程序(原语/活动帧类型/手臂/容差)
 ├─ FrameMine：事件切分 + SE(3) 跨演示束调整 + 离线立体/腕部视觉锚定
 │      → 伪功能帧 F_pseudo、规范关键位姿 K_k、置信度 c
 └─ 监督：F6D 帧头（F_pseudo） + R6D 相对动作头（K 标签）

在线观测（4 RGB + 本体 + language）
 ├─ L2F（轻量文本编码器，<10ms）→ 程序 π
 ├─ F6D（低频率/关键帧）→ 活动帧 F_t、Σ_t
 ├─ FrameGuard：静态/随夹爪/关节轴/扰动四模式帧跟踪 + 验证
 ├─ R6D/VLA：在帧坐标预测 K*_{t:t+H} → E* = F_t K*
 └─ 保护层：高不确定/无进展 → 重估帧、重规划、回退基座 VLA / 旧轮 ENDURE
```

### 3.1 L2F：语言指令到功能帧程序

**离线标注**：为 32 个任务各 5 条同义指令构造程序。用离线 LLM 生成候选 + 规则/人工抽检；每任务并非独立模型，而是共享的 `frame_ontology` 与语言程序模板。程序结构：

```json
{
  "task_id": "Plug In Ethernet",
  "arm": "right",
  "slots": [
    {"id": "plug", "role": "object", "frame": "grasp"},
    {"id": "port", "role": "receptacle", "frame": "insert"}
  ],
  "primitives": [
    {"name": "reach", "frame_ref": "plug", "tol_pos": 0.02, "tol_rot_deg": 12},
    {"name": "grasp", "frame_ref": "plug"},
    {"name": "align", "frame_ref": "port", "tol_pos": 0.01, "tol_rot_deg": 5},
    {"name": "insert", "frame_ref": "port", "tol_pos": 0.005, "tol_rot_deg": 3},
    {"name": "release", "frame_ref": "port"}
  ]
}
```

**在线模型**：使用冻结的小型多语言文本编码器 + 2 层 transformer/分类头，输入观测语言字符串，输出任务/槽位/原语/帧类型；同义句通过对比/一致性损失对齐到同一程序。没有在线 LLM；遇到未见指令时用槽位关键词/规则回退到最近程序，并增加不确定性。

**训练伪码**：

```text
build_program_corpus():
  for task in 32:
    instrs = tasks.parquet[task].split("@")       # 5 条同义指令
    draft = offline_LLM_draft(task, instrs)        # 离线，可审计
    audited = human_review(draft, ontology)        # 32 个模板，非每任务模型
    programs[task] = audited

train_L2F():
  inputs = all (instr, program) pairs + synonym/augmentation
  loss = CE(task/slot/primitive/frame) + contrastive(instr_paraphrases)
  enforce: same task's paraphrases map to same program slot sequence

infer_L2F(language):
  program, confidence = small_encoder(language)
  if confidence < threshold: parse via slot rules / default task-title match
  return program
```

### 3.2 FrameMine：从末端位姿轨迹自监督 6D 功能帧

#### 3.2.1 事件切分

对每条演示（按 D-SKILL 词表/任务程序）检测事件：

- 夹爪命令/宽度事件：闭合开始/闭合到位/张开/持续夹持（stall）；
- 末端运动事件：速度/加速度过零、抬升、接近-减速、轨迹曲率拐点、长时间静止；
- 任务阶段与语言程序对齐：用 DTW/分段 HMM 将事件序列对齐到原语序列，得到关键事件时刻 $t_k$ 与观察末端位姿 $E_{d,k}=T^b_{e}(t_k)$；
- 无效帧按 `recomputed_ee_valid` 丢弃；低通滤波只用于求速度/事件，不修改原始位姿标签。

#### 3.2.2 SE(3) 跨演示束调整（FrameMine 核心）

对同一任务/同一功能部位/同一阶段的演示 $d=1..N$，希望不同演示的初始物体位置不同，但**相对于功能帧的关键位姿模板共享**：

$$
E_{d,k} \approx F_{d,s}\,K_k,\qquad F_{d,s}\in SE(3),\ K_k\in SE(3),
$$

其中 $F_{d,s}$ 是演示 $d$ 在阶段/部位 $s$ 的潜在功能帧位姿，$K_k$ 是所有演示共享的规范关键位姿。最小化鲁棒测地残差：

$$
\min_{\{F_{d,s}\},\{K_k\}}
\sum_{d,k} w_{d,k}\,\rho\!\left(\left\|\log\!\big((F_{d,s}K_k)^{-1}E_{d,k}\big)\right\|_{\Sigma}^2\right)
+\lambda_{\text{axis}}\sum_k R_{\text{axis}}(K_k;\text{frame type})
+\lambda_{\text{smooth}}\sum_{d,s,s'} d_{SE3}(F_{d,s},F_{d,s'}),
$$

- $\rho$ 为 Huber/Cauchy；$w_{d,k}$ 来自事件置信度与有效帧。
- **规范自由度**：$(F,K)\mapsto(FG,G^{-1}K)$ 不改变乘积；必须用视觉锚点/语义轴先验固定 $G$。视觉锚点由离线立体点云/腕部图像估计：目标部位接触中心、表面法向/主轴、端口平面、把手/拉链头位置等；`frame_ontology` 给出 $z_f/x_f$ 语义。
- **物体被抬起/旋转时**：被抓物帧随末端刚体运动，$F_{\text{held}}(t)=E_tE_g^{-1}F_g$；此时放置/插入动作的活动参考帧必须是**承接物/目标帧**（有其自己的静态/被扰动帧），不能用“随末端移动的被抓物帧”作为动作参考，否则相对位姿退化。程序中的 `frame_ref` 明确这一归属。
- **关节物体**（瓶盖/旋钮/铰链）：`rotate` 帧绕 $z_f$ 旋转，角度 $\theta_t$ 作为状态；关键位姿可参数化为 $(\Delta x,\Delta y,\Delta z,\Delta\theta)$，避免把连续旋转误当作静态物体。

初始化：用离线视觉锚点给出每个演示的 $F_{d,s}^{(0)}$，用跨演示 Procrustes 平均给出 $K_k^{(0)}$，再交替优化 $F$ 与 $K$。

#### 3.2.3 视觉锚点与伪标签置信度

离线可用无合规风险的几何/标定工具；若使用外部 3D 基础模型，仅作离线教师并记录，不作为在线依赖：

- 使用 `uni_calib` 内参/外参对面 stereo 做校正 + 立体匹配得到深度/点云；腕部相机用已知手眼变换并入基座系（在接触帧附近精度更高）。
- 在事件帧对目标部位做分割/局部裁剪（训练集离线可人工辅助/开放词表 + 人工审计），由功能帧类型提取几何线索：
  - `grasp`：局部点云主方向/夹爪闭合轴、由演示夹爪闭合位姿反推接触中心；
  - `insert`：平面/孔口/边缘法向作为 $z_f$，矩形槽/键槽方向作为 $x_f$；
  - `rotate`：圆柱/盖轴线或铰链轴；
  - `place/hang`：支撑面法向、槽方向；
  - `local_point`：拉链/布边端点与运动方向，不强行拟合刚体 6D。
- 用视觉锚点固定 $G$ 后求解束调整；伪标签置信度可定义为
  $$c_{d,k}=\exp\big(-\alpha\|\text{BA residual}\|^2-\beta\,\text{Var}_{\text{demos}}(K_k)-\gamma\,\text{visual reproj error}\big).$$
- 仅保留置信度高/中样本训练 F6D；低置信样本只用于动作关键位姿弱监督或丢弃。人工审计 5 个代表任务约 200 个关键帧（Hang the Cup、Plug In Ethernet、Unlock、Open Pill Bottle、Organize Stationery），报告中位平移/旋转误差及失败类型。

**FrameMine 伪码**：

```text
FrameMine(demos, programs):
  for each demo d:
    E[d,:] = valid EE poses (30 Hz)
    events[d] = detect_gripper_and_motion_events(E[d], gripper[d])
    segments[d] = align_events_to_program(events[d], programs[task(d)])
    keyposes[d] = sample_event_poses(segments[d], E[d])

  for each (task, frame_ref):
    # optionally get offline stereo/wrist visual anchors for a subset
    F0[d], visual_conf[d] = visual_anchor(demo d, frame_type, calibration)
    # robust SE(3) bundle adjustment over all demos / segments
    {F[d,s], K[k]} = alternating_optimize(
        residuals = log((F[d,s] @ K[k])^{-1} @ E[d,k]),
        init = (F0, Procrustes_mean),
        gauge  = visual_anchors / semantic_axis_prior)
    confidence[d,k] = calibrate(BA_residual, cross_demo_variance, visual_conf)

  return pseudo_frames {(F_pseudo, K, confidence, frame_type, demo_id, t)}
```

### 3.3 F6D：功能 6D 帧估计器

**输入/输出**：

- 输入：头 stereo 左右图 $I^h_L,I^h_R$、腕部左右图 $I^w_L,I^w_R$、当前 $E_t$、夹爪状态、程序 $\pi$（含目标槽/帧类型/原语）。
- 输出：活动槽的功能帧 $\hat F_t=(\hat R_t,\hat t_t)$ 及其不确定性 $\hat\Sigma_t$（旋转/平移分别参数化）；双手机械输出每臂活动槽集合；可选辅助输出目标部位 2D/3D 中心。

**结构（主方案）**：

1. 冻结/轻量微调视觉骨干（例如 DINOv2/Radio 类多视图特征；选型需考虑许可和显存）提取头 stereo 与腕部特征；
2. 用 `uni_calib` 标定与立体匹配得到局部点云/深度（若立体失效则使用图像特征回归并提高不确定性）；腕部特征经手眼变换/交叉注意力融合；
3. 用小 transformer/MLP 解码帧参数：平移用局部热图 + 偏移或直接残差回归；旋转用连续 6D 表示（避免四元数双覆盖）或规范化四元数；帧类型/程序 embedding 作 FiLM/条件 token；
4. 输出异方差不确定性（平移/旋转 $\sigma$），通过 NLL 训练并可做温度校准；高不确定时 FrameGuard/基座 VLA 接管。

**损失**：

$$
\mathcal{L}_{\text{frame}}=
\rho_{\text{Huber}}\!\left(\frac{\|\hat t-t^{\text{pseudo}}\|}{\sigma_t}\right)
+\rho_{\text{Huber}}\!\left(\frac{\|\log(\hat R^\top R^{\text{pseudo}})\|}{\sigma_R}\right)
+\log\sigma_t+\log\sigma_R
$$

- 伪标签加权 $c_{d,k}$；对高残差样本使用 robust loss/丢弃。
- 等变增广：对训练场景做桌面内平移/绕竖轴旋转 $SE(2)$ 与小角度 $SE(3)$ 扰动，同步变换点云/深度和帧标签；若架构含局部点云编码器，可加向量神经元/等变层（可选，不作为首版必需）。
- 多视图一致性：腕部与头部预测经标定变换到基座后一致，差异可作辅助损失/置信惩罚。
- 语言条件：同一图像不同任务/帧类型可能对应不同功能帧（抓取把手 vs 插入接口），因此程序 token 必须进入帧头，不能只靠图像。

**推理伪码**：

```text
F6D.infer(obs, program, prev_frame):
  feats = encode_images(obs.cam_left_high, cam_right_high, cam_left_wrist, cam_right_wrist)
  cloud/geo = stereo_geometry_or_monocular_fallback(obs, calib)
  F_hat, Sigma = pose_head(feats, geo, obs.ee_pose, program.frame_type, program.object_slot)
  return F_hat, Sigma
```

### 3.4 R6D：帧相对末端位姿策略

**标签构造**：对每条演示、每个时刻/原语段，取当前活动帧伪标签 $F_t$（或由 FrameGuard 等价跟踪得到的帧），计算帧相对末端轨迹：

$$
K_{t+\tau}=F_t^{-1}E_{t+\tau},\qquad \tau=1..H.
$$

关键位姿目标可另外在事件时刻提取 $K^*_{k}=F_{s_k}^{-1}E_k$。动作网络输出相对位姿块/关键位姿，而不是基座系绝对动作。

**网络/适配**：

- 基座选型：优先使用公开可复现的 VLA 底座（如 LingBot-VLA 2.0 LoRA 基线或兼容 UNIBOT 提交的模型），保留其视觉-语言主干；在动作头加入“帧坐标适配器”：
  - 输入当前 $K_t$、活动帧类型/程序 embedding、视觉/本体 token；
  - 输出未来 $H$ 步的 $\hat K_{t:t+H}$ 与夹爪状态；
  - 训练损失在 $K$ 坐标计算，执行时 $E_{t:t+H}=F_t\hat K$，直接以 EE 6D 动作输出（若模板为 joint 空间，经 IK/官方动作转换）。
- 若底座原有 diffusion/flow 动作头，可保持其分布建模，只把动作坐标变换到帧坐标；这样不增加多模型，且保持多峰动作能力。
- **关键位姿 vs 整段轨迹**：第一版先预测 $H$ 步帧相对轨迹（复用原动作头）；第二版加入关键位姿瓶颈（预测下个原语目标 $K^*$，再由低层动作头跟踪），用于可解释进度与失败恢复。两版做消融。
- **双臂**：程序含 `arm`/双槽；左、右手分别以自己的活动帧为参考，在线拼接两条 EE 动作；对双人协作任务（如传递、同时固定）用帧图中的 `object`/`receptacle` 关系处理。
- **物体作为参考 vs 承接物作为参考**：在训练/推理都为每个原语显式选择 `frame_ref`；不能一律用“当前被抓物帧”，否则运输阶段相对位姿不变、丢失运动信息。

**动作损失**：

$$
\mathcal{L}_{\text{act}}=
\sum_{\tau}\left[
\rho_{\text{Huber}}(\hat p_{t+\tau}-p_{t+\tau})
+\lambda_R\left\|\log(\hat R_{t+\tau}^\top R_{t+\tau})\right\|_1
+\lambda_g\,\text{BCE}(\hat g_{t+\tau},g_{t+\tau})
\right]
$$

**训练/推理伪码**：

```text
train_R6D(demos, pseudo_frames, programs):
  for each timestep t in demo d:
    s = current primitive(program, t)
    F = active_pseudo_frame(pseudo_frames, d, t, s)   # frame_ref per primitive
    K[t+1:t+H] = inverse(F) @ E[t+1:t+H]
    logits, gripper = VLA(images, language, proprio, K[t], program.embedding)
    loss = action_loss(logits, K[t+1:t+H], gripper, target_gripper) + aux_keypose_loss

infer(obs, program):
  K_t = inverse(current_frame) @ obs.ee_pose
  K_pred, grip = VLA(obs.images, obs.language, obs.proprio, K_t, program.embedding)
  E_pred = current_frame @ K_pred          # 还原到基座系 EE 动作块
  return make_ee_action(E_pred, grip)
```

### 3.5 FrameGuard：闭环帧滤波、验证与回退

仅靠 F6D 每帧预测会抖动，且物体被抓走/旋转/人为移动后初始帧失效；FrameGuard 把帧作为带不确定性的状态来维护：

| 模式 | 触发 | 更新规则 |
|---|---|---|
| `static_object` | 物体未被抓取/未动 | 保持 $F$；不确定性增长或场景变化时重估 F6D；可挂接 `LACS` 的缓存失效信号 |
| `carried_object` | 物体被抓取 | 记录抓取时偏移 $C=E_g^{-1}F_g$；物体帧 $F_{\text{held}}(t)=E_tC$（用于碰撞/放置推理）；动作仍以程序指定的 `receptacle`/`place` 帧为参考 |
| `articulated_part` | 瓶盖/旋钮/铰链被操作 | 绕 $z_f$ 更新角度 $\theta_t$（由夹爪旋转或视觉残差）；状态 $\theta$ 进入关键位姿/成功谓词 |
| `reanchor` | 残差大/人工扰动/帧不确定 | 丢弃旧动作块，重检 F6D/视觉锚点；若仍不确定则回退基座绝对动作 |

**残差与门控**：

- 帧预测与跟踪残差 $e_F=\|\log(\hat F^{-1}F_{\text{track}})\|$；超过阈值触发重估。
- 动作执行残差：预测 $F_tK^*$ 与实际末端 $E_{t+\tau}$ 的平移/旋转误差；连续 $m$ 帧无明显进展或残差超容差 → 重试/切换原语/回退。
- 与 D-SKILL 进度头结合：帧相对关键位姿误差、夹爪宽度/命令差、物体位移代理组成物理进度特征；与 LATENT-PLAN 的 VIT 结合时，VIT 跟踪的仍是 $E^*=F K^*$（目标位姿），阻抗控制不影响帧表示。
- 不确定性门控：若 $\text{tr}(\hat\Sigma_t)>\tau_\Sigma$ 或视觉/立体质量差 → 禁用帧变换，退回基座 VLA；记录回退率作为系统指标，避免静默失败。

**FrameGuard 伪码**：

```text
FrameGuard.update(obs, program, current_primitive, prev):
  mode = program.frame_owner(current_primitive)   # static/carried/articulated/receptacle
  if mode == carried and grasp_just_closed:
      C = inverse(obs.ee_pose) @ prev.frame         # 抓取时物体帧偏移
      state = ('carried', C, prev.cov)
  if mode == articulated and held_part:
      theta = update_angle_from_gripper(prev.theta, obs)
      frame_pred = prev.axis_frame @ Exp(theta * z_axis)
  else:
      frame_pred = prev.frame @ delta_from_ee_or_static(prev, obs)
  F_det, Sigma = F6D.infer(obs, program, prev.frame) if need_recheck(prev, obs) else (frame_pred, prev.cov)
  if residual(F_det, frame_pred) > tau_reanchor or Sigma > tau_sigma:
      invalidate_action_chunks()
      if Sigma > tau_sigma: fallback_to_base_VLA()
  return F, Sigma, mode
```

---

## 4. 复杂度、时延与合规预算

| 模块 | 频率/触发 | 预估在线增量（目标，需实测） | 备注 |
|---|---|---|---|
| L2F | 开场一次；语言变化时 | <10ms，~0.1B 级小编码器 | 同义句一致性离线训练；无在线 LLM |
| F6D | 原语边界/关键帧；必要时每 4–8 个动作 chunk | 单次目标 <50ms（单 GPU；先裁剪/降采样） | 失败则回退基座 VLA；避免每步全分辨率点云 |
| R6D | 与底座 VLA 同频 | 底座推理 + 轻量适配，目标 <20% 增量 | 保持原 16–32 chunk 与缓存策略 |
| FrameGuard | 每 chunk/关键事件 | <5ms | 主要是 SE(3) 运算与阈值逻辑 |
| 旧轮接口 | 按需 | 不强制开启；LACS/ENDURE 保留 | 平均任务时长 ~44s，本轮优先精度不是压缩时长 |

**总时间预算**：单任务上限 180s，当前头部平均任务时长约 44s；FrameGuard/F6D 的延迟必须纳入端到端测试，目标是**不增加超时率**、P95 推理延迟不出现双位数百分比退化。若 F6D 每帧运行太贵，可只在原语边界运行，再用几何/本体跟踪。

**合规论证与回退**：

- 规则已知的是“单一通才模型完成全部 32 任务”，不允许按任务混用多个专用策略；本方案所有 32 任务共享同一个 VLA 主干 + 共享功能帧头/语言编译器，语言程序只是条件提示/本体，不训练 32 个专家。
- 额外 F6D 是否算独立模型存在规则解释风险；准备两级回退：
  1. **单网络蒸馏版**：把 F6D 的帧估计与 R6D 共享视觉主干，帧作为 VLA 的中间 token/辅助头，推理时只有一个提交网络；
  2. **在线退化版**：若共享辅助头不被允许，在线只部署基座 VLA + 帧 token 条件（离线 FrameMine 只生成训练监督，不作为在线模型）；再不济回退基座 VLA 绝对动作。
- 不使用在线外部 LLM/VLM/foundation-pose 服务；外部 3D 基础模型只作离线伪标签教师（可选，先在纯几何+立体标定路径验证），不依赖外部数据作为主方案前提。
- 提交前需向官方确认：共享感知/动作头、离线伪标签、LoRA/蒸馏、动作空间与 `metadata` 字段；保留合规问答记录。

---

## 5. 验证与实验设计

### 5.1 待验证假设

- **H1（表示）**：在相同基座和训练数据下，功能帧相对动作比基座系绝对动作在物体位置/朝向、桌面背景变化下误差更低、成功率高。
- **H2（自监督）**：FrameMine 伪帧与人工审计一致到厘米/十度级，可支撑 F6D 训练；视觉锚点/跨演示一致性优于纯单演示几何。
- **H3（任务分层）**：增益集中在插入/旋转/对位/悬挂任务，自由空间抓放任务不应显著退化；若接触任务也无增益，则核心假设不成立。
- **H4（运行时）**：FrameGuard 能检测/重锚人为扰动与物体移动，不确定性门控使系统不劣于基座回退；但门控过保守会损失探索，需要联合调参。

### 5.2 离线指标

| 方向 | 指标 | 目标/门槛 |
|---|---|---|
| FrameMine 伪标签 | 5 任务 200 关键帧人工审计的中位/95 分位平移、旋转误差；跨演示关键位姿方差；置信度校准 | 中位平移 ≤1.5cm、旋转 ≤8°；高置信覆盖率 ≥70%；方差相对绝对 EE 位姿显著下降 |
| 等变性/鲁棒性 | 合成桌面 SE(2) 平移/旋转与小角度 SE(3) 变换后，帧/动作目标误差；真实位置变化留出集 | 变换后相对预测误差不显著增大；相对动作在位置留出集优于绝对动作 |
| 语言 | 32×5 程序一致率；同义改写一致率；无模板回退触发率 | 一致率 ≥95%；错误槽位可定位可审计 |
| F6D | 帧平移/旋转误差、关键位姿误差、立体 vs 单目消融、腕部融合增益 | 关键位姿误差达标（接触任务目标 cm/sub-cm 量级，需实测标定） |
| 数据划分 | 按场景/物体实例/指令改写的 held-out；避免训练用同场景泄漏 | 至少一个未见物体/未见背景/新指令划分 |
| 任务分层 | 刚性插入/旋转、放置/堆叠、悬挂、变形/长程分桶 | 每桶独立报告，不只看总平均 |

### 5.3 基线与消融

| 编号 | 系统 | 验证问题 |
|---|---|---|
| B0 | 基座 VLA（绝对 EE 动作，例如公开可复现 LoRA 基线） | 基线性能/延迟/失败分布 |
| B1 | B0 + L2F（仅语言程序提示，不改动作坐标） | 语言结构化本身是否有增益 |
| B2 | B0 + oracle 功能帧 + 帧相对动作（人工标注/教师帧） | 表示与帧监督的上界 |
| B3 | B0 + FrameMine 伪帧 + F6D + R6D | 核心自监督闭环 |
| B4 | B3 + FrameGuard | 动态/干扰/恢复增益 |
| B5 | B4 + D-SKILL 进度/原语 + 可选 LACS/VIT | 与旧轮集成增益及消融 |

消融项：绝对坐标 vs 帧相对；伪帧 vs 视觉锚点/人工子集；头 stereo vs 单目 vs 头+腕；有/无不确定性门控；关键位姿瓶颈 vs 直接轨迹；`frame_ref` 选错（物体帧 vs 承接物帧）用于诊断。每个配置在固定 5 任务 dev 集上先跑，再扩到 32 任务；保留配对场景/多随机种子，报告均值与置信区间；参考公开复盘对评测波动的警示，不能凭少量单次结果下结论。

### 5.4 在线/真机指标

- 主指标：32 任务平均成功率、平均步骤分、分任务/分桶成功率；与官方排行榜同口径。
- 接触/对位指标：插入/旋转/放置阶段成功率、关键位姿误差、重试次数、FrameGuard 触发/回退率、干扰后恢复率。
- 系统：P50/P95 延迟、超时率、8 路并发稳定性、内存/显存；确认帧相对动作不破坏原有 chunk/缓存逻辑。
- 失败归因：语言程序错选、帧估计错、帧跟踪漂移、标定/立体失效、动作头误差、接触控制失败、变形物假设错误、合规/接口错误。每类给出样例与比例。

### 5.5 Go/No-Go 门禁

| 门禁 | 内容 | 通过标准（建议，需按算力/评测预算调整） | 失败动作 |
|---|---|---|---|
| G0 接口 | 最新 `unibot_submission` 字段/单位/双臂/动作空间；标定与 stereo 深度核验 | 契约测试全过；标定误差在可接受范围；11 类字段/动作对齐 | 不训练模型，先修接口/标定 |
| G1 FrameMine | 5 任务 200 关键帧审计；SE(3) BA 收敛 | 中位平移 ≤1.5cm、旋转 ≤8°；高置信 ≥70%；明显优于单演示基线 | 降级为“接触点 + 单轴帧”或增加人工锚点，缩减范围 |
| G2 LangFrame | 32×5 程序审计；语言扰动 | 一致率 ≥95%；模板与槽位审计无系统错误 | 回退规则/关键词解析，不阻塞 V1 |
| G3 离线表示 | 帧相对 vs 绝对动作误差；等变性测试；F6D 关键位姿 | 相对动作在位置留出集误差降低 ≥20%；不劣于绝对动作的延迟；关键位姿达到任务容差附近 | 只保留 LAF 中“功能轴/接触点”轻量版，先不替换动作头 |
| G4 Dev 5 任务 | B2 oracle 上界与 B3 伪帧闭环对比 | oracle 有显著增益且可复现；B3 至少追回上界的一部分，接触/旋转任务成功率提升 ≥5pp 或步骤分 +3 且无全任务退化 | 分析是帧误差还是动作头，必要时缩到 2–3 个高价值任务 |
| G5 全量评测 | 32 任务/官方评测；成本允许时足够 episodes | 平均成功率/步骤分相对 B0 提升（目标 +3pp/+3 分以上），无超时/稳定性回归；失败分类可解释 | 只提交验证过的安全版本；保留 B0 回退 |
| G6 合规 | 单一通才解释、共享头/蒸馏/数据许可 | 官方或内部合规确认通过 | 切换单网络蒸馏/无外部模型/纯基座回退 |

---

## 6. 路线图、资源与交付物

| 阶段 | 周次（可按赛程压缩） | 任务 | 产出 |
|---|---|---|---|
| P0 核验 | W1–2 | 读最新提交模板、规则问答；核验 `uni_show` 标定/立体；跑通基座 VLA 与基线评测；准备 5 任务 dev 集 | 接口契约、标定报告、B0 基线 |
| P1 伪帧 | W2–5 | 实现事件切分、效用 SE(3) 束调整、视觉锚点、置信度；5 任务 200 帧人工审计 | FrameMine 原型、伪帧数据、G1 报告 |
| P2 语言/帧头 | W4–7 | 32×5 程序标注与 L2F；F6D 训练与等变/位置留出测试；立体验证 | LangFrame、F6D 权重、G2/G3 报告 |
| P3 相对动作 | W6–9 | 帧坐标适配器/R6D；B0–B3 消融；oracle 帧上界；小规模回放/真机 | 帧相对动作头、B0–B3 结果 |
| P4 运行时 | W8–10 | FrameGuard 四模式；不确定性回退；与 D-SKILL/LACS/VIT 接口；8 路压测 | FrameGuard、B4/B5 结果、稳定性报告 |
| P5 全量 | W10–12 | 32 任务评测、失败归因、合规检查、提交包与回退清单 | 最终提交、实验/复现报告 |

**算力档位建议**：

- **先行档（推荐）**：1–2×RTX 4090/A100 用于 FrameMine 离线几何、F6D 小模型、L2F、离线评测；基座 VLA 使用公开 LoRA/低成本基线先验证信号；
- **扩展档**：只有 G1–G4 显示清晰增益后，才在 8×H100 级资源上微调更大 VLA/更多数据；不做从零训练基础大模型；
- **数据/存储**：32 任务 18.28M 帧视频体量大，按任务/阶段流式读取；伪帧只存关键事件/低维标签与索引；所有实验固定随机种子、数据划分与评测版本。

**交付物**：`frame_ontology.json`、`programs_32x5.jsonl`、`framemine/`（事件切分 + SE(3)-BA + 视觉锚点）、`f6d/`、`r6d_adapter/`、`frameguard.py`、`eval_laf6d.py`、审计表、实验配置与报告。

---

## 7. 风险登记与缓解

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| 伪 6D 帧规范自由度/视觉锚点错误 | 中高/高 | 审计误差超阈值；跨演示 $F_d$ 不稳定 | 语义轴先验 + 多演示 BA + 置信过滤；降级接触点/单轴；只在 G1 通过后扩任务 |
| API 无 depth/标定不一致 | 中/高 | stereo 重投影误差大；腕部手眼残差高 | 离线 `uni_calib` 校验；自标定/手眼验证；不确定性门控回退基座 VLA；单目蒸馏 |
| 未见物体/类别泛化 | 高/中 | 未见物体轴成功率下降；帧头置信低 | 功能部位本体而非实例；局部几何/等变增广；在评测未见物品轴单独报告；回退基座 |
| 变形物（Fold Towel、Zip Up 等）不满足刚体 6D | 高/中 | 帧误差大、物体形变导致关键位姿不共享 | 使用 `local_point` 局部帧/端点，不强行刚体；先聚焦刚体/关节任务，变形物单独评估 |
| 动态/人为干扰下帧过期 | 中/高 | FrameGuard 重锚频繁、回退率高 | 四模式状态机、残差检测、动作块失效；把重锚延迟纳入指标；与旧轮缓存失效信号联动 |
| 合规解释（辅助头/外部权重） | 中/高 | 官方拒绝共享辅助网络/外部教师 | 单网络共享主干/帧 token 蒸馏；离线教师只在训练用；最终保留纯基座回退 |
| 增益淹没在评测噪声 | 高/中 | 同检查点重复运行波动大；小样本 CI 过宽 | 固定留出集、配对场景、足够 episodes、多随机种子；预注册门禁；先看分桶与失败归因 |
| 时延/显存超预算（8 路并发） | 中/中 | P95 延迟上涨、显存增长、并发掉线 | F6D 低频/裁剪输入/共享特征；帧头轻量；chunk 缓存；压测门禁 |
| 语言模板过度任务特化/术语错误 | 中/中 | 32×5 审计不一致；六轴/槽位错配 | 共享本体 + 人工审计；槽位解析回退；同义一致性测试；不作为独立任务专家 |
| 坐标系/动作接口错误（左右臂、四元数、单位） | 中/高 | 动作抖动/方向反了/离线回放不匹配 | G0 契约测试；用数据回放核对 FK/动作变换；左右臂/夹爪单独断言 |

---

## 8. 与既有轮次接口

| 既有资产 | LAF-6D 复用/升级方式 |
|---|---|
| PACE-32 / D-SKILL 共享技能词表与进度 critic | 直接作为 L2F 的原语词表与阶段监督；进度特征加入帧相对关键位姿残差/夹爪事件；不另起一套技能体系 |
| ENDURE / LACS | 保留时间/deadline/缓存保护；LAF-6D 不改变通信协议。平均任务时长 ~44s，暂不作为第一优先级调参对象 |
| LATENT-PLAN VIT | VIT 可跟踪 $E^*=F K^*$ 的目标末端位姿；无阻抗/无硬件力传感时作为可选执行层 |
| LATENT-PLAN TSWP | 完整 BIT* 规划不再是主线：在功能帧坐标中做稀疏关键位姿/曲线插值与碰撞检查即可；保留 TSWP 作为可选增强 |
| 旧版 Pose-Reflect / ToolCall / 并发假设 | Pose-Reflect 升级为帧残差/执行残差验证（FrameGuard）；ToolCall 程序格式仍可复用；并发/缓存不冲突 |
| LEDT | 扩展录制字段：伪帧/估计帧、置信度、帧相对动作、FrameGuard 模式/重锚事件、失败归因标签；用于离线回放与 8 路压测 |

---

## 9. 下一轮待验证清单

1. 读最新 `unibot_submission` 与官方规则可读部分，确认 6D 位姿字段的 6 维具体约定（xyz+quat? 旋转向量?）、动作拼接、`control_space=ee` 下的双臂与夹爪维度、重试/超时；完成 G0 契约测试。
2. 用 `uni_calib` 与 4 路相机验证 stereo 深度/腕部手眼在真实数据上的重投影误差；明确在线 header 是否/如何提供标定或只能按固定 rig 预载。
3. 在 5 个任务上实现 FrameMine 最小闭环（事件切分 + SE(3)-BA + 离线视觉锚点），完成 200 关键帧人工审计，报告 G1；对比“纯轨迹”与“视觉锚点”的差异。
4. 制作 32×5 LangFrame 程序标注与审计；测同义句/槽位一致率；检查无在线 LLM 的延迟。
5. 训练 F6D 原型（先小骨干/裁剪点云）并做等变/位置留出/立体-单目消融；同时跑 B2 oracle 帧上界，避免在表示无增益时误投入大模型训练。
6. 评估合规边界并向官方确认共享帧头/蒸馏/离线伪标签；准备单网络版本，确保最终提交可退化为单一 VLA。

---

## 10. 参考来源（检索日期：2026-12-31）

**官方赛事/数据/接口**

1. 官方排行榜数据 JSON：https://unibot.unitree.com/leaderboard_data.json
2. 官方挑战页：https://unibot.unitree.com/challenges.html
3. 官方排行榜页：https://unibot.unitree.com/leaderboard.html
4. 官方提交模板：https://github.com/unitreerobotics/unibot_submission
5. 任务数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. 示例任务数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
7. 官方手眼/相机标定：https://github.com/unitreerobotics/uni_calib
8. 参赛手册中文（抓取为空）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
9. 参赛手册英文（抓取为空）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
10. 任务介绍 wiki（外部链接，本轮未逐项读取）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg

**公开实践/工程参考**

11. palontologist Muscle Memory 与 PROGRESS：https://github.com/palontologist/unibot-muscle-memory
12. TabTabTab 复盘：https://tabtabtab.ai/blog/unibot-challenge
13. LingBot-VLA UniBot LoRA 基线：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
14. Unitree 真机策略运行栈：https://github.com/unitreerobotics/unitree_IL_lerobot
15. Unitree 遥操作平滑实现：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py

**相关论文/方法**

16. EquiKey: Object-Centric SE(3)-Equivariant Keypose Guidance for One-Shot VLA Adaptation，arXiv:2612.40587（ICLR 2027），https://arxiv.org/abs/2612.40587
17. RoboPCA: Pose-centered Affordance Learning from Human Demonstrations for Robot Manipulation，arXiv:2603.07691，https://arxiv.org/abs/2603.07691
18. LanPose: Language-Instructed 6D Object Pose Estimation for Robotic Assembly，ECCV 2024 Workshops，https://doi.org/10.1007/978-3-031-91569-7_4
19. Language-Embedded 6D Pose Estimation for Tool Manipulation，IEEE RA-L 2025，https://doi.org/10.1109/lra.2025.3587559
20. Text-Guided 6D Object Pose Rearrangement via Closed-Loop VLM Agents，arXiv:2604.09781，https://arxiv.org/abs/2604.09781
21. Phase-Conditioned Affordance Fields for SE(3)-Equivariant Visuomotor Policies，arXiv:2610.17281，https://arxiv.org/abs/2610.17281
22. AffordTrajDP: Dynamic Affordance-Guided Visuomotor Policy Learning for Robotic Manipulation，arXiv:2608.01603，https://arxiv.org/abs/2608.01603
23. ZeroDex: Zero-Shot Long-Horizon Dexterous Manipulation via Multi-View 3D-Grounded VLM Reasoning，arXiv:2606.19340，https://arxiv.org/abs/2606.19340
24. FoundationPose，CVPR 2024（模型基/无模型 6D 姿态与跟踪，需模型或分割管线；本轮不将其作为在线必需依赖）
25. MolmoAct：https://arxiv.org/abs/2508.07917
26. DreamZero：https://arxiv.org/abs/2602.15922
27. WALL-OSS：https://arxiv.org/abs/2509.11766

> 说明：第 21–24 项用于定位相关路线与差异，具体实验数字未在本轮全部复现；任何引用到正文的数字必须以原文页面或本地复现为准。排行榜数字来自本次抓取的 JSON，而非搜索索引摘要。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 本轮（灵感词：末端位姿 / 语言指令 / 6D位姿估计）

> 检索日期：**2026-12-31**。本轮按本次新灵感循环计（用户口径第 1 轮）；工程上承接 PACE-32（D-SKILL / ENDURE / LEDT）与 LATENT-PLAN（LACS / VIT / TSWP）。不推翻旧轮，只新增与三个灵感词直接相关的层：**语言锚定的功能 6D 坐标系（LAF-6D）与相对末端位姿动作**。所有外部事实均给出链接，存疑处标注置信度。

## 0. 一句话判断

**最值得押注：LAF-6D（Language-Anchored Functional 6D Frame）——把语言指令编译成“目标物体 + 功能部位 + 操作原语”，从 33k 演示的 30Hz 末端位姿轨迹与立体/腕部视觉中自监督出物体功能 6D 帧，再让策略预测相对该帧的末端位姿，而不是绝对关节/末端动作。** 它不需要人工 6D 标注，却把数据里最丰富的末端位姿信号变成 6D 监督，直接攻击插拔、旋转、对位、放置这些当前成功率最低的环节。

---

## 1. 思考过程（可审计摘要）

### 1.1 先看排行榜：失败到底发生在哪里

本轮重新抓取官方 `leaderboard_data.json` 并解析全部 8 个通才模型 × 32 任务（HTTP 200，检索日期 2026-12-31）：

- 头部为 **MolmoAct2 29.7% / 步骤分 39.0**、**WALL-OSS-0.5 28.5% / 38.9**、**DreamZero 27.9% / 37.9**；尾部 GR00T N1.5 20.5% / 28.1。
- 平均时长 43.7–45.2s/任务，远低于 180s；成功率和时长的跨任务相关在 -0.20 到 +0.27 之间，**不是“跑太久”主导失败**。
- 步骤分普遍比成功率高 6.9–10.4 分（头部约 9–10 分）：**说明很多失败并非完全没动，而是最后对齐/接触/闭合/完成判定没有跨过成功阈值**。
- 32 任务平均成功率最低的一批：**Plug In Ethernet 17.7%、Unlock 20.1%、Spell robot 21.8%、Organize Stationery 22.5%、Open Pill Bottle 22.7%、Hang the Cup 23.0%、Pick Out Battery 23.3%、Zip Up 23.4%**。它们集中在：精确插拔、旋转/拧开、薄件/悬挂、拉链/变形物、对准后再闭合。
- 不同模型差异最大的任务包括 Hang the Cup（跨模型极差 29.4 分）、Remove Pinned Note（27.0）、Color Arrangement（25.9）、Stack Bowls（25.0）、Place Photo Frames（24.4）：**对物体坐标系、接触点和朝向敏感的任务波动最大**。

结论：当前 VLA 的主要瓶颈是**细粒度几何/接触可靠性**，而不是“反应不够快”或“缓存不够长”。因此本轮不继续堆调度器，而直接改动作的几何表示。

### 1.2 再看数据和接口：三个灵感词对应的缺口

- **末端位姿**：数据每条轨迹 30fps 都有 `left/right_ee_pose_gripper_base`、`action.*_ee_pose_gripper_base`、`recomputed_ee_valid`、夹爪等状态；接口也支持 `control_space="ee"`。末端位姿不是稀缺信号，**稀缺的是“它相对哪个物体、哪个功能部位、哪种操作”**。
- **语言指令**：`meta/tasks.parquet` 每个任务有 **5 条同义指令**（以 `@` 分隔），但**没有逐步语言标注**；策略需要把整任务语言映射成可执行的阶段与目标部位，而不是只把整句文本丢给一个隐式动作回归器。
- **6D 位姿估计**：数据无物体 6D pose 标签、无 CAD；API 只给 4 路 RGB（头双 stereo + 左右腕）、本体和语言，**不直接给 depth、物体位姿或相机内参**；离线有 `uni_calib` 的相机内参/外参/手眼标定可用。主数据集 `unibot-v1-challenge` 仍返回 401（gated），32 个任务子库可读。官方排行榜 HTML 常为占位页，`leaderboard_data.json` 是可复核的机器可读口径。

因此不能假设“加一个现成 6D 姿态估计器就完事”：没有 CAD、没有 6D 标签、未见物体、API 无 depth，且额外大模型有合规与延迟风险。可行的中间量不是完整物体 CAD 位姿，而是**功能性 6D 帧（functional 6D frame）**：原点在接触/功能点，z 轴沿接近/插入/旋转轴，x 轴沿夹爪闭合或铰链轴。这三个词由此合成一个统一表示。

### 1.3 创意生成与收敛

1. **语言 → 功能帧程序**：把 32×5 指令编译为 `(目标物体/部位, 功能帧类型, 原语序列, 相对关键位姿容差)`；在线用小文本编码器/分类头，不上在线 LLM。原语复用 D-SKILL 的词表（reach/grasp/lift/align/insert/rotate/release 等）。
2. **末端位姿轨迹 → 自监督 6D 帧**：利用夹爪开合/stall 与末端速度事件切出关键事件；对同一任务/部位跨演示做 **SE(3) 轨迹束调整（bundle adjustment）**：观测到的事件位姿 $E_{d,k}$ 应能分解为未知物体帧 $F_d$ 与共享规范关键位姿 $K_k$ 的合成 $F_d K_k$；再用离线立体点云/腕部视图与功能轴先验固定规范自由度，生成伪 6D 帧。**无需任何人工 6D 标签**。
3. **6D 帧 → 相对末端动作**：策略输出末端在功能帧中的相对位姿 $K=F^{-1}E$ 或目标关键位姿 $K^*$，执行时还原为 $E^*=F K^*$。物体移动、位置变化或桌面背景变化只改变 $F$，不改变策略学到的 $K$：这就是动作层的 **SE(3) 相对不变性**。
4. **运行时保持帧一致**：物体被拿起/旋转/人为移动时，用 FrameGuard 做静态/随夹爪/关节轴三种模式的帧更新，并用不确定性门控回退到已有 VLA；可与既有 D-SKILL 进度 critic、VIT、LACS 对接。
5. **裁剪掉的方案**：在线大 VLM/LLM（延迟与 180s 风险）、每任务独立专家（违反通才/易过拟合）、完整 CAD 6D 姿态（无模型、无标注、未见物体不可得）、在线 foundation pose 服务（合规/延迟不确定）。**只保留“功能帧 + 轨迹自监督 + 相对动作”主链。**

### 1.4 可证伪假设与与旧轮关系

- **H1**：功能 6D 帧相对表示能降低动作在物体位置/朝向变化下的方差；在未见背景/未见物体轴上优于绝对末端位姿策略。
- **H2**：从 33k 末端位姿轨迹自监督出的伪功能帧，足以训练可用的在线 6D 帧估计器；人工抽检达到厘米/十度级即可支撑接触任务增益。
- **H3**：在插入/旋转/对位任务上，LAF-6D 相对基座 VLA 的成功率与步骤分增益显著高于在自由空间抓放任务上的增益；若所有任务都无增益，则假设被证伪。
- **与旧轮边界**：D-SKILL 提供原语词表与进度头；ENDURE/LACS 保留为运行时保护，但不是本轮主线；LATENT-PLAN 的 TSWP 由“功能帧内的相对关键位姿/路点插值”替代大部分，VIT 可与帧相对动作串联。旧轮资产复用，不重写。

---

## 2. 赛场证据与硬约束（增量）

| 维度 | 本轮核实事实 | 来源 | 置信度/影响 |
|---|---|---|---|
| 排行榜 | 8 个通才模型，MolmoAct2 29.7/39.0；WALL-OSS-0.5 28.5/38.9；DreamZero 27.9/37.9；Spirit-v1.5 25.9/34.4；DM0 23.5/31.7；PI-0.5 22.8/30.6；GigaBrain-0 22.6/29.5；GR00T N1.5 20.5/28.1 | `https://unibot.unitree.com/leaderboard_data.json`（2026-12-31 抓取，HTTP 200） | 高；8×32 `task_metrics` 可复算 |
| 时长/步骤分 | 平均任务时长 43.7–45.2s；步骤分-成功率差 6.9–10.4；低分任务集中在插入/旋转/定位 | 同上，按任务聚合 | 高（算术）；解释为“最后一段失败”是中高置信推断 |
| 32 任务难点 | Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8、Organize Stationery 22.5、Open Pill Bottle 22.7、Hang the Cup 23.0、Pick Out Battery 23.3、Zip Up 23.4（跨模型均值） | 同上 | 高；用于分层采样，不把平均当官方最终榜 |
| 数据规模 | 32 任务子库合计 33,276 episodes / 18,282,246 frames / 30fps≈169.3h；LeRobot v3；4 路 480×640 相机；Apache 2.0；每任务 5 条语言指令（`tasks.parquet`，`@` 分隔） | `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`、`G1_Dex1_*` 数据卡、已读 `meta/tasks.parquet` | 高；主库 gated；32 任务卡可复核 |
| 数据字段 | 含 `head_stereo_left/right`、`wrist_left/right`、`left/right_ee_pose_gripper_base`、`left/right_gripper`、`lower_body`、`state_torso`、`recomputed_ee_valid`、`action.*_ee_pose_gripper_base` 等；**无物体 6D 位姿/CAD 标注** | 同上 | 高；决定必须自监督 |
| 提交接口 | `observation.images.cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`、`left/right_ee_pose_gripper_base`(6)、`left/right_gripper`、`left/right_arm`(7)、`lower_body`(15)、`observation.language`；`control_space` 取 `joint` 或 `ee`；无 depth/物体位姿/标定入参 | `https://github.com/unitreerobotics/unibot_submission` | 高（模板 README/代码）；提交前以最新版复核 |
| 离线标定 | `uni_calib` 提供头 stereo/腕部内参、头 stereo 外参、手眼标定 | `https://github.com/unitreerobotics/uni_calib` | 中高；需验证实际评测机与标定文件一致 |
| 规则边界 | 单一通才模型；是否允许共享的 6D 帧辅助网络/外部预训练权重未在可读规则中明确 | Feishu 规则链接不可抓取（空响应）；官方模板 | 低–中；必须做单网络/蒸馏回退 |

> 注：`unibot.unitree.com/leaderboard.html` 实时页与搜索快照可能不一致；本轮定量分析一律以抓取到的 `leaderboard_data.json` 为准，并保留文件哈希/日期。

---

## 3. 瓶颈诊断：为什么这三个词要这样组合

| 瓶颈 | 现有做法的问题 | 三个灵感词给出的杠杆 |
|---|---|---|
| B1 绝对坐标回归 | VLA 从 RGB 直接回归基座系末端动作，需隐式学习物体位姿与场景变化；物体挪动/换背景就漂 | **功能 6D 帧 + 相对末端位姿**：动作在物体/部位规范坐标系内不变 |
| B2 无 6D 标注 | 不能直接监督物体 6D；无 CAD；未见物体无法枚举 | **末端位姿轨迹自监督**：事件关键位姿 + 跨演示 SE(3) 分解生成伪 6D 帧 |
| B3 语言粒度粗 | 整任务文本 → 隐式动作，5 条同义指令未显式利用；没有逐步语言 | **语言到帧程序编译**：指令→部位/原语/功能轴；同义一致性 + 轻量在线编码 |
| B4 最后对齐失败 | 插入/旋转/悬挂需要毫米–厘米和几度–十几度精度；步骤分高但成功未过线 | 相对关键位姿预测 + **6D 帧误差/接触对齐容差**；直接优化最后一段 |
| B5 运行时无 depth/标定入参 | 在线拿不到 depth 与标定；额外大模型延迟/合规风险 | 用离线标定与立体/腕部融合；蒸馏小帧头；**不确定性门控回退** |
| B6 动态与人为干扰 | 初始帧预测一次就失效（EquiKey 类局限）；物体被抓/旋转后帧随动 | **FrameGuard 帧图/状态机**：静态/随夹爪/关节轴/人工扰动四种更新 |

---

## 4. 本轮创新点清单

### V1（P0，旗舰）LAF-6D：语言锚定的功能 6D 帧 + 相对末端位姿动作

- **核心**：策略不再直接回归基座系动作，而是由语言程序选择活动功能帧 $F_t=T^b_f$，策略预测相对位姿 $K$ 或关键位姿 $K^*$，执行时合成 $E^*=F_tK^*$。同一套权重覆盖 32 任务；物体位置/背景/干扰变化被 $F_t$ 吸收。
- **形式化**：$E_t\in SE(3)$ 为观测末端位姿，$F_t\in SE(3)$ 为活动物体/部位功能帧，$K_t=F_t^{-1}E_t$。动作目标 $E^*=F_tK^*$。功能帧轴约定：$z_f$=接近/插入/旋转轴，$x_f$=夹爪闭合/铰链/键槽轴，$y_f=z_f\times x_f$，原点在接触/功能点。
- **为什么新**：现有语言 6D 姿态工作依赖 CAD/6D 标注/深度或人体演示；EquiKey 类只从初始 RGB-D 点云预测一次世界系关键位姿；RoboPCA 输出相机系接触位姿且需人体/RGB-D。LAF-6D 改用**机器人自身 33k 演示的末端位姿轨迹**生成伪功能帧，并把 6D 帧作为动作接口，显式实现 SE(3) 相对不变性。
- **产出**：功能帧本体（ontology）、帧相对动作头、VLA 适配层、推理包装器。
- **成功假设/指标**：插入/旋转/对位任务相对基座 +8–12pp；全 32 任务 +3–5pp；步骤分 +3–6；不增加超时率。
- **风险**：伪帧误差、未见物体、双腕/变形物不适用；见 §6。

### V2（P0）FrameMine：从末端位姿轨迹挖掘 6D 功能帧/关键位姿

- **核心**：完全自监督/弱监督数据引擎。先用夹爪开合/stall、末端速度/曲率事件切出关键帧；再对同任务/同部位跨演示求解 $E_{d,k}\approx F_dK_k$ 的 SE(3) 束调整，得到共享关键位姿 $K_k$ 与各演示物体帧 $F_d$；最后用离线立体/腕部点云与功能轴模板消除规范自由度并给置信度。
- **为什么新**：数据没有 6D 标签，却有精确的机器人末端轨迹；FrameMine 把“演示”变成“6D 监督”，且不依赖人工逐帧标注或 CAD。与 EquiKey 的初始点云关键位姿不同，它直接从运动轨迹反推物体功能帧。
- **产出**：伪 6D 帧/关键位姿数据集与置信度、事件切分器、SE(3)-BA 脚本、人工审计子集（预计 5 任务×~40 关键帧）。
- **成功假设/指标**：人工抽检中位平移误差 ≤1.5cm、旋转误差 ≤8°；≥70% 伪标签高置信；跨演示关键位姿方差显著低于原始绝对位姿方差。
- **风险**：规范自由度/视觉锚点错误；用多演示一致性 + 语义轴先验 + 置信过滤，失败则降级为“接触点+单轴”版本。

### V3（P1）LangFrame：语言指令到功能帧/原语的轻量编译器

- **核心**：利用每任务 5 条同义指令，离线由 LLM 起草 + 人工抽检形成 32 任务语言程序模板，再蒸馏到小型文本编码器/分类头；在线输出 `(任务/物体, 功能部位, 手臂, 原语序列, 帧类型, 容差)`，延迟 <10ms。无需在线 LLM；对同义改写下保持同一程序，对未见改写用同义增强/槽位解析泛化。
- **为什么新**：现有 VLA 多把整句语言当全局条件；LangFrame 显式把语言变成“选哪个功能帧、用哪个原语”的结构化接口，并与 D-SKILL 共享词表。
- **产出**：`frame_ontology.json`、32×5 程序标注与审计、轻量编译器、语言扰动测试集。
- **指标**：32×5 指令程序一致率 ≥95%；同义指令一致率 ≥95%；人工审核模板无系统性错误；额外延迟 <10ms。
- **风险**：把任务模板写成隐式任务专家（合规/泛化问题）——只作为共享功能本体/语言提示，不做每任务模型；保留无模板解析回退。

### V4（P1）FrameGuard：闭环 6D 帧滤波、验证与不确定性回退

- **核心**：维护活动帧的 $\{F_t,\Sigma_t,\text{mode}\}$。mode：静态物体（保持并在不确定/场景变化时重估）、随夹爪/被抓物（由抓取时偏移 $E_g^{-1}F_g$ 复合）、关节轴（沿 $z_f$ 更新角度）、人工扰动（残差大→失效并重检）。当帧不确定度高或预测相对位姿长期不收敛时，回退到基座 VLA 绝对动作/旧轮保护策略。
- **为什么新**：EquiKey 等一次性关键位姿在动态/人为干扰下脆弱；FrameGuard 把 6D 帧作为可验证状态而非一次性预测，并与末端位姿执行闭环。
- **产出**：帧图/状态机、SE(3) 残差校验、与 D-SKILL 进度/VIT 的接口。
- **指标**：6D 帧误差 p95、干扰后重锚成功率、无进展检测延迟、回退后不劣于基座、额外延迟 <5ms。
- **风险**：关节物体/遮挡跟踪漂移；用不确定性门控 + 重检，必要时对变形物退化为局部点/关键点帧。

---

## 5. 优先级与押注判断

| 创新点 | 预期收益 | 证据强度 | 成本 | 风险 | 优先级 |
|---|---|---|---|---|---|
| V1 LAF-6D | 高：动作几何表示/对位接触 | 高（榜单低分任务+步骤分差+末端位姿丰富） | 中（帧头+VLA 适配） | 中高（伪标签/未见物体） | **P0 旗舰** |
| V2 FrameMine | 高：提供 6D 监督，决定 V1 上限 | 中高（轨迹丰富、事件可检测） | 中（离线束调整+3D 视觉） | 中（规范自由度/锚点） | **P0 先做** |
| V3 LangFrame | 中：指令鲁棒/部位选择 | 高（5 条同义指令；不增在线成本） | 低（小模型/模板） | 低中（合规需按共享本体处理） | **P1，V1 并行** |
| V4 FrameGuard | 中高：动态/干扰/恢复 | 中（EquiKey 一次性预测局限；人为扰动轴存在） | 低–中（状态机+残差） | 中（跟踪漂移） | **P1，V1 后集成** |

**最值得押注：V2→V1 主链，V3 随行。** 先把 FrameMine 伪帧做得可审计、可复现，再证明相对末端动作在头部低分任务上优于绝对动作；不要同时在第一版铺开完整语言生成和复杂关节跟踪。

---

## 6. 当前最大风险

1. **伪 6D 帧的规范自由度与视觉锚点错误**：仅有末端轨迹时，帧可整体左乘任意常数而不改变观测；必须用功能轴本体/语义先验和离线立体/腕部几何锚定，且保留“仅关键位姿、不做显式物体姿态”的降级。
2. **API 无 depth/标定的现实差距**：需要用 `uni_calib` 固定标定 + 立体匹配；若评测机不一致/立体失败，不确定度门控回退到基座 VLA；并评估单目蒸馏头。
3. **未见物体与变形物**：功能帧本体按“功能部位”而非实例训练（把手/端口/拉链头/瓶盖），在 5 轴评测的“未见物品”上做专门留出测试；变形物只用局部/端点帧，不强行刚性 6D。
4. **合规不确定性**：额外的共享帧估计器是否被视为“多模型”未明；主方案尽量共享 VLA 主干/蒸馏为帧 token，保留“离线教师只生成伪标签、在线仅单一通才策略”的回退。
5. **增益是否超过评测噪声**：排行榜/公开复盘显示小样本波动大；必须固定留出集、配对场景、足够 episodes，并报告置信区间；先杀入低分接触任务，再谈全量。
6. **工程接口风险**：末端位姿字段单位/四元数约定、左右臂映射、EE 动作与关节动作切换需先做契约测试；不要等模型训练完才发现坐标系错。

---

## 7. 下一轮待验证（按顺序）

1. **接口/标定核验**：读取 `unibot_submission` 最新版，确认 `ee_pose_gripper_base` 的 6 维定义、双臂/夹爪动作拼接、`control_space` 选择；用 `uni_calib` 验证头 stereo 深度和腕部手眼是否与数据/接口图像一致。
2. **FrameMine 原型**：选 5 个代表任务（`Plug In Ethernet`、`Unlock`、`Open Pill Bottle`、`Hang the Cup`、`Organize Stationery`）跑事件分段 + SE(3) 束调整，人工抽检 ~50 关键帧，测量伪帧误差与置信校准。
3. **表示学习小实验**：离线验证相对帧动作 vs 绝对动作在 held-out 演示上的误差及合成 SE(3) 变换等变性；先不训练大 VLA。
4. **语言编译审计**：生成 32×5 的 LangFrame 模板，检查同义一致与错误槽位，测试无模板回退。
5. **VLA 适配 PoC**：用可用公开底座（如低成本 VLA/LoRA 基线）接入帧相对动作头，比较 B0 绝对动作、B1 +LangFrame、B2 oracle 帧、B3 学到的帧；通过小规模真机/回放看插入/旋转任务。
6. **合规确认**：向官方/规则确认共享辅助网络、外部预训练和蒸馏模型边界；同时准备“单网络自包含”版本。
<!-- IDEA:END -->

## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：需求洞察 / 演示方案 / 续航能力）输出四类产物：

1. **证据台账**：规则、接口、数据、榜单快照、公开团队实践与物理续航约束；
2. **问题形式化**：32 任务通才策略在 180 秒、单模型、五类泛化轴、自托管推理下的优化目标；
3. **旗舰方案 PACE-32**：U1 D-SKILL（演示驱动的共享子技能与进度编译器）+ U2 ENDURE（时限感知运行时），配套 U5 LEDT（本地评测数字孪生）；
4. **验证与路线图**：离线/回放/单任务真机/全量评测门禁、消融矩阵、12 周计划与风险登记。

> 说明：本题按新赛道第 1 轮重新立项，不继承旧 R7-CFV-SR 的定义与编号。所有外部信息检索日期均为 2026-12-31；对无法在官方实时页面复核的数字明确标注置信度。

---

## 1. 证据台账

### 1.1 赛制、接口与数据

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 赛题与赛道 | 32 个桌面操作任务；仅多任务通才模型赛道；单一模型完成全部 32 任务，禁止按任务混用多个模型；架构不限；单任务测试通道不计分 | 规则手册（中/英） | 高；官方文档 |
| 评测次数与泛化 | 每任务 10 次；五类泛化各 2 次：位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰 | 规则手册 | 高 |
| 时间与排序 | 单次最大 180 秒，超时失败；按 32 任务平均成功率排序，其次平均步骤分，再按提交时间早者靠前 | 规则手册 | 高 |
| 部署与接口 | 选手自托管推理服务；官方通过远程 API 调用；官方提供 `unibot_submission` 模板与文档；在线推理需稳定 | 规则手册 + 官方提交仓库 | 高 |
| 接口形状 | 提交 policy 类提供 `metadata`、`get_action(obs)`、`reset()`；观测含 4 路相机（head stereo L/R、wrist L/R）与关节/末端状态等；可配置 resize、temporal stacking、action chunk length；评测器从连续端口起服、共享模型后端但状态隔离 | `unibot_submission` README 与公开摘要 | 中高；实现前需以最新模板复核字段名与端口 |
| 数据规模 | 32 任务集合；33,276 episodes；约 18.28M frames；官方口径约 32,000 episodes / 169 小时遥操作 | Hugging Face 集合与数据卡 | 中高；集合汇总口径，单任务卡如 HangCup 为 1043 episodes / 194,564 frames |
| 数据格式 | LeRobot v3.0；4 路相机 640×480×3、30fps、AV1；Apache-2.0 | 数据卡/`meta/info.json` | 高 |
| 任务清单 | HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | 赛事页/规则 | 高；32 项 |
| 步骤分细则 | 官方称按执行情况计算步骤分并计入排名；每任务细则在任务介绍 wiki | 规则手册 + 任务 wiki | 低–中；本轮未读全 100 分细则，需下轮补齐 |

### 1.2 榜单与公开实践

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）；#2 WALLOSS/Generalist Robotics 28.5%；#3 DreamZero/World Model Lab 27.9% | 官方排行榜页（静态页显示 Coming Soon；名次来自搜索索引） | 低–中；实时页需 JS/登录，必须复核 |
| TabTabTab 成绩 | 自报平均成功率 31.6%、平均步骤分 52.1；32 任务中 19 个至少成功一次，其余 13 个展示最佳部分运行 | TabTabTab 博客（2026-12-18） | 中；自报，且博客口径与官方 10 次/任务需区分 |
| 评测规模 | 8 台 G1 并行约 4 小时；每台调用其远程推理；曾用 24 张 H20 服务 8 台（每条 lane：策略 2 张 + 编排器 1 张）；单次策略调用约 1 秒 | TabTabTab 博客 | 中高；自报但细节具体 |
| 模型组合 | FLUX 3 Action（7B WAM，开放权重）+ Qwen3.5-9B LoRA 编排器；编排器每 16 control ticks（约 0.5 秒）看相机并选择下一个子任务 | TabTabTab 博客 | 中高 |
| 训练成本 | FLUX 训练 128k steps；8×H100 约 21 天（508 小时，约 $6,700 spot）；18.3M frames / 约 667GB 视频；提交 81k checkpoint；最终只用真实演示，sim replay 增益未迁移到真机 | TabTabTab 博客 | 中；自报成本与配置 |
| 子任务提示消融 | 32 任务下：整任务提示 0/100 完成 ColorArrangement，子任务提示 31/100；10 任务下整任务 53/109 vs 子任务 16/99（不同 checkpoint，非严格同条件）；32 任务 FLUX+子任务在 ColorArrangement 达 1.00 | TabTabTab 博客 | 中高；注意 10 任务对照不完全对等 |
| 编排器瓶颈 | 选对下一步 93.7%；早期版本仅 17% 会离开已完成步骤（机器人会保持完成姿态超过一分钟），最终版 90%；策略每 32 步规划约 1 秒，但向评测器报 16 步，使机器人每 0.5 秒重问，FLUX 隔次运行、其余用缓存计划 | TabTabTab 博客 | 中高；重要工程技巧 |
| 抖动与平滑 | 策略指令方向反转率 61–69%，人类遥操 0.3–0.7%；真机仍有约 97% 净运动，因 Unitree 遥操/部署栈有四抽头加权移动平均（0.4,0.3,0.2,0.1）与 IK 平滑；仿真加回平滑后关节加速度从 979–1582 降到 310–489 deg/s² | TabTabTab 博客 + `xr_teleoperate` / `unitree_IL_lerobot` 代码 | 中高；代码可查，官方评测栈仍以实际为准 |
| 评测波动 | 相同 checkpoint/场景重复运行约 17% 场景成功/失败翻转；需要约 100 episodes 的冻结基准才能可靠区分约 12 个百分点差异 | TabTabTab 博客 | 中高；统计设计必须考虑 |
| 仿真差距 | 模型视角下真实帧与其同刻仿真回放余弦相似度 0.67，低于两个不同真实 episode 的 0.77；约一半差距来自相机位置 | TabTabTab 博客 | 中；单模型/单任务测量 |
| LLM agent | Agentic LLM 推理/思考时间过长，无法在 180 秒内完成真机任务，被放弃 | TabTabTab 博客 | 中高；定性结论 |
| 低成本基线 | `ezhoureal/lingbot-vla-v2-unibot-lora`：LingBot-VLA 2.0（约 6.3B，Qwen3-VL-4B + action expert MoE），LoRA rank 64（q/v/o），10k steps，单张 RTX 4090，val loss 0.085；约 0.35s/50-step chunk；含 UniBot 提交 wrapper | Hugging Face 模型卡 | 中；需实测复现 |
| 社区失败审计 | `palontologist/unibot-muscle-memory` 首交 `muscle-memory-17t` 为纯本体 17/32 部分完成；32 任务 Brain Router 每任务 3 阶段（approach / grasp&lift / place&release）；审计发现 10 个任务 supervisor 从未触发 close、9 个任务用分位数切阶段导致标签错误、13 个任务后两阶段无视觉；T06 ColorArrangement 7 次长跑 2×100、4×60、1×30 | GitHub `PROGRESS.md`（2026-12-22） | 中高；公开自报，可作负面证据 |
| 公开 live 数据 | 31 条真机飞行记录（frames + telemetry + MCAP + tools）已开源 | Hugging Face `found34-unibot-live-flights` | 中高 |

### 1.3 续航与运行条件

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| G1 电池 | 官方标称约 2 小时；9000mAh 快拆电池；54V 5A 充电 | Unitree G1 官网/支持页 | 中高；具体评测机配置/换电流程未在已读规则中说明 |
| 第三方实测 | 混合使用约 1 小时 49 分，站立约 2 小时 49 分 | 第三方评测（二手来源） | 低–中；仅作量级参考 |
| 执行器热约束 | 社区讨论称连续主动工作约 5–15 分钟后需 10–30 分钟冷却 | 社区来源（二手） | 低；需以真机/官方手册复核 |
| 评测节奏 | 8 台并行约 4 小时；按 32 任务×10 次×最长 180 秒估算，单台累计主动操作时间可达小时级，换电/充电/轮换不可避免 | TabTabTab + 规则推算 | 中；换电细节待核实 |
| 推理能耗 | 头部 8 路并发用 24×H20；若以 8×H100 训 FLUX 约 21 天，算力成本与电力成本必须计入方案可行性 | TabTabTab 博客 | 中；自报成本 |

> **外部数据规则**：规则明确提供官方 33k 演示，但未在已读章节说明是否允许额外外部数据（如 2026-09 Unitree 额外 Dex1 数据、HubEgo-100K、UnifoLM-WLA 预训练权重）。在未确认前，不把外部数据作为主方案前提，只列为 U4 的条件性增强。

---

## 2. 问题形式化

### 2.1 基本对象

- 任务集合 $\mathcal{T}=\{1,\dots,32\}$，每个任务 $\tau$ 的评测场景来自五类泛化 $g\in\{\text{pos},\text{distract},\text{bg},\text{unseen},\text{human}\}$，每类 2 次，共 10 次。
- 一条演示轨迹 $D_i=\{(o_t,a_t)\}_{t=0}^{T_i}$，其中 $o_t=(I^h_L,I^h_R,I^w_L,I^w_R,s_t)$ 为 4 路图像与本体状态（关节、夹爪宽度/命令、末端位姿等），$a_t$ 为动作/动作块。原始演示只有任务标签，没有步骤标签。
- 单任务时间预算 $T_{\max}=180$ 秒；一次运行的成功收益为 $y\in\{0,1\}$，步骤分为 $r_{\text{step}}\in[0,100]$（细则待补）。
- 策略 $\pi_\theta(a_{t:t+K-1}\mid o_{\le t}, c_t)$ 输出长度为 $K$ 的动作块；$c_t$ 为任务/子任务上下文。

### 2.2 D-SKILL 分段与共享技能

对每类任务演示做事件分段：

$$
\mathcal{S}(D_i)=\{(l_{ik},r_{ik},s_{ik})\}_{k=1}^{K_i},\qquad s_{ik}\in\mathcal{V}
$$

其中 $l,r$ 为片段起止，$\mathcal{V}$ 为跨 32 任务共享技能词表（初始种子如 reach、grasp、lift、transport、place、release、turn、insert、pour、fold，可由聚类与 VLM 约束标注扩展）。分段器使用可观测事件特征：

- 夹爪命令/宽度变化与 stall（闭合、持续夹持、释放）；
- 末端速度/高度/姿态变化、抬升事件；
- 双臂协调/物体位移代理（光流或分割变化）；
- 接触代理（夹爪宽度与命令差、位置误差、参考电流若可得）。

对新演示或在线观测，边界检测器给出候选边界；分类器将其映射到 $\mathcal{V}$。目标是在 held-out 演示上最大化边界 F1 与片段标签一致性。

### 2.3 进度 critic 与终止

对当前子任务 $s$，进度 critic 输出

$$
p_t = P_\phi(\text{子任务 }s\text{ 已完成}\mid o_{\le t}, s)\in[0,1]
$$

完成判定为 $\hat{y}_t=\mathbb{1}[p_t\ge \eta_s]$，并以连续多帧确认避免抖动。其监督来自 D-SKILL 片段边界（片段末端为正，起始/中段为负），在 held-out 任务上以 ECE 与完成时刻误差评估。下游使用方式：

- 作为编排器/策略的子任务切换信号（「何时换」），而非只做「下一步选什么」；
- 作为运行时时间预算估计与安全收尾依据。

### 2.4 运行时约束与目标

在线时刻 $t$ 的剩余时间为 $B_t=180-t$。运行时观测延迟历史 $\hat{\ell}$、动作块缓存年龄 $a_{\text{cache}}$、场景变化分数 $d_{\text{scene}}$（检测人为干扰/物体被移动）。优化目标可写为

$$
\max_{\pi,\text{exec}} \; \mathbb{E}\left[\sum_{\tau=1}^{32}\frac{1}{10}\sum_{j=1}^{10}\Big(y_{\tau j}+\lambda\, r_{\text{step},\tau j}\Big)\right]
\quad \text{s.t.}\quad t_{\text{episode}}\le 180,\; \ell_{p95}\le L_{\text{SLA}},\; \text{单通才系统}.
$$

其中 $\lambda$ 由排行榜「先成功率、后步骤分」的字典序近似为小权重；$L_{\text{SLA}}$ 由自托管服务与官方调用超时决定（目标 P95 端到端约 1 秒级，需按实测调整）。

### 2.5 时间预算估计

对当前子任务 $s$ 与进度 $p_t$，用历史片段时长分布估计剩余时间：

$$
\hat{T}_{\text{rem}}(t)=\big(1-p_t\big)\,\hat{\mu}_{s}+\hat{\sigma}_{s}
$$

若 $B_t<\hat{T}_{\text{rem}}(t)+m_{\text{safe}}$，ENDURE 触发：切换到「可完成的最后子步骤/安全收尾」、降低重规划频率或启用更快动作块；若 $d_{\text{scene}}$ 超过阈值或缓存过期，则立即作废缓存并重规划。

---

## 3. 旗舰架构 PACE-32

```
离线：33k 演示
  └─ D-SKILL：事件分段 → 共享技能词表 → 片段标签 → 进度 critic
         ├─ 训练/提示：子任务条件策略（单一通才底座）
         └─ 评测资产：冻结基准 + 失败分类

在线：观测（4 相机 + 本体）
  └─ ENDURE Executive
        ├─ 编排器/缓存：任务→下一共享技能
        ├─ 策略：子任务提示 → action chunk
        ├─ 进度 critic：p_t / 完成确认 → 切换
        ├─ Deadline Scheduler：剩余时间/延迟/缓存/干扰 → continue|replan|switch|fallback|finalize
        └─ 安全门控：夹爪 stall / 场景突变 / 超时前收尾
  └─ 动作 → 真机或 LEDT 回放
```

### 3.1 D-SKILL 算法步骤

```text
输入：32 任务演示 D（4 相机 + 本体状态 + 动作），可选小规模人工种子词表 V0
1. 预处理：统一 30fps、相机键顺序与分辨率；计算夹爪宽度/命令、
   末端速度/高度、关节速度、图像嵌入（降采样）与物体运动代理。
2. 事件检测：对每条轨迹检测夹爪 close/open/stall、抬升、释放、
   运输起止、接触异常候选边界；合并过短片段（<0.4s），去除抖动边界。
3. 片段切分：在每个候选边界处切分，得到片段集合；记录切分置信度。
4. 跨任务聚类：用片段视觉/运动/状态特征聚类；按 V0 种子对齐，
   形成共享技能词表 V（每个技能可有任务相关别名但共享底层提示模板）。
5. 约束标注：用 VLM 对小批代表片段生成候选标签，限制在 V 内；
   人工抽检高置信片段，纠正系统性错误（尤其接触密集任务）。
6. 训练进度 critic：以片段边界构造正负样本；轻量视觉编码器 +
   本体 MLP/时序头，输出完成概率；做温度校准与多帧确认。
7. 下游打包：为每条演示生成子任务提示序列与进度标签；
   产出冻结的 held-out 分段基准与边界/进度评估脚本。
```

**关键实现约束**：

- 不在 32 个任务上各训一个专家策略；共享词表与单一底座策略是满足「通才模型」约束的核心；
- 对比例/位置/背景/未见物品/人为干扰五轴分别留出 held-out 演示，避免 D-SKILL 只在同分布上自嗨；
- 对 palontologist 暴露的失败模式（分位数切阶段导致 99.9% 标签集中）设置审计：每任务片段时长分布、夹爪事件覆盖率、阶段标签熵必须单独打印。

### 3.2 ENDURE 在线运行时

```text
输入：obs, session_state, model_serving_metrics
状态：当前任务 τ、当前技能 s、进度 p、剩余时间 B=180-t、
      缓存动作计划 C（age, chunk_len, 场景快照）、延迟历史
1. 场景变化检测：
   用低维图像嵌入/物体区域变化比较当前帧与缓存快照；
   若 d_scene > θ_scene（疑似人为干扰/物体被移动）→ 清空缓存，置 replan。
2. 子任务选择：
   若尚无技能或 p ≥ η_s 连续 m 帧已确认完成 → 调编排器选下一个技能；
   否则保持当前技能。编排器可每 h 个 control ticks 调用一次，
   其余请求复用当前技能/缓存计划。
3. 策略请求：
   按技能提示生成动作块；若模型一次规划 K 步而评测器期望较小 chunk，
   可向评测器只暴露 h<K 步并在内部缓存 K 步计划，
   仅在缓存未过期且无场景变化时复用（模拟头部 16/32 步技巧）。
4. Deadline 调度：
   计算 T_rem_hat = (1-p)*mu_s + sigma_s；
   若 B < T_rem_hat + m_safe：
     若任务有可独立得分的后续子步骤，切换到最短/最高价值步骤；
     否则进入 finalize（完成当前抓取/放置/释放并安全停止）；
   若预测延迟 p95 > L_SLA 或连续调用超时 → 降低重规划频率/
     启用更快缓存/备用轻量策略（若规则允许且仍为同一系统）。
5. 动作与安全门控：
   输出动作 chunk；监测夹爪命令-宽度差与位置误差，
   检测到 stall（夹住/卡住）时有限次微调/重试，超限则进入下一阶段或结束。
6. 记录：每步动作、p、缓存命中、重规划原因、延迟、
   预估剩余时间、实际结果，用于回放与失败分类。
```

### 3.3 接口与测试清单（LEDT）

以下清单基于官方模板与公开 README，提交前以最新仓库版本为准：

- 模型类：`metadata`（观测/动作空间、图像 resize、temporal stacking、chunk length 等）、`get_action(obs)`、`reset()`；
- 观测键：`head_stereo_left/right`、`wrist_left/right` 相机与关节/末端/夹爪状态；确认键名、顺序、单位与归一化；
- 服务：连续端口起服（公开信息为从 8765 起，具体以模板为准）；共享模型后端、每 session 隔离状态；msgpack 编解码；
- 并发：N 路同时请求、独立 reset、不串状态；超时/重试/健康检查；
- 代码契约：输入 dtype/shape、NULL/缺帧处理、动作裁剪、异常不崩溃；
- 回放：本地录制观测 → 请求 → 记录动作与延迟；8 路并发 4 小时 soak；
- 可信度：记录延迟分布、动作规律性/抖动指标与异常原因，不能通过刷异常请求规避评测。

---

## 4. 创新点卡片（详细版）

### U1 D-SKILL（P0，旗舰）

- **要解决的问题**：整任务提示在 32 任务下退化；步骤切换和终止判定是公开瓶颈；已有分段存在错误标签。
- **可证伪假设**：自动事件分段 + 共享技能词表 + 进度 critic，能比整任务提示/人工粗分段显著提高下游任务步骤分与完成率。
- **实验**：同一底座、同一训练预算下比较 B1 整任务提示、B2 人工固定子任务脚本、B3 D-SKILL 提示、B4 D-SKILL + 进度 critic。
- **成功门槛**：held-out 边界 F1 ≥0.80；片段标签审计通过；下游在固定基准上步骤分提升 ≥3 分或完成率提升 ≥3 个百分点，且不显著增加延迟。
- **失败回退**：保留人工种子词表与规则分段；只把 D-SKILL 用作数据审计工具。

### U2 ENDURE（P0）

- **要解决的问题**：180 秒超时、8 路并发延迟、步骤切换/缓存过期、无效绕路。
- **可证伪假设**：显式时间预算+进度估计+场景变化缓存失效，可降低超时率并提高步骤分，同时保持/提升成功率。
- **实验**：固定策略下开/关 ENDURE；压测 8 路 4h；注入人为干扰与延迟抖动；A/B 缓存策略。
- **成功门槛**：超时率下降 ≥30%；P95 ≤1.2s 或满足官方预算；8 路无状态串扰/崩溃；成功率不降。
- **风险**：过早 finalize 丢步骤分；缓存遇到人为干扰会错；保守调度可能降低探索。

### U3 RETRO（P1）

- **机制**：基于 D-SKILL 片段的检索记忆，为当前观测检索最近/最相似片段，提供子目标、下一步技能建议或失败恢复候选；仅作为提示/重排/回退，不做低层动作硬混合。
- **评估**：top-k 技能纯度、OOD 检索校准、步骤分增益、额外延迟 <50ms。
- **风险与门禁**：OOD 检索自信错误；若检索在 held-out 五轴上无稳定增益或延迟超预算，则不进主路径。

### U4 AXIS（P1）

- **机制**：按五类泛化轴审计演示覆盖，生成定向增广（背景替换、干扰物、颜色/材质/形状扰动、手部遮挡/移动模拟），对缺口任务重采样；不改变评测协议。
- **评估**：分轴成功率、每轴覆盖率、合成伪影检测；与标准训练同预算对比。
- **风险与门禁**：物理不真实的增广可能伤接触任务；先只做视觉增广，接触类增广需真机小样本验证。

### U5 LEDT（P0 先决设施）

- **机制**：本地评测数字孪生 + 接口契约测试 + 冻结回放基准 + 8 路并发压测；把「服务/配置错误」与「模型错误」分离。
- **评估**：契约测试通过率、回放-真机排序相关性、配置错误拦截率、8 路稳定性。
- **风险**：代理指标偏差；需持续用真机 slot 校准。

### U6 CONTACT（P2）

- **机制**：任务无关的接触/夹爪 stall/抬升/滑移监测与释放门控，覆盖 Unlock、PlugInEthernet、SyringeWaterTransfer、ZipUp、PickOutBatteries 等接触密集任务。
- **评估**：接触任务成功率、stall 恢复率、误触发率；全系统仍为单一通才模型+通用运行时。
- **风险与门禁**：G1 无直接力/触觉；需先确认规则接受「通用反射层」；若只能靠任务硬编码则放弃。

---

## 5. 实验设计与门禁

### 5.1 基线与消融

| 编号 | 系统 | 目的 |
|---|---|---|
| B0 | 公开低成本基线（LingBot-VLA LoRA / 可达底座） | 建立可复现基线 |
| B1 | 整任务提示 | 验证指令粒度瓶颈 |
| B2 | 人工/规则固定子任务脚本 | 上界参考与无自动分段对照 |
| B3 | D-SKILL 子任务提示（无进度 critic） | 验证自动分段/共享词表价值 |
| B4 | B3 + 进度 critic | 验证「何时切换」价值 |
| B5 | B4 + ENDURE | 验证时间预算/缓存/并发价值 |
| B6 | B5 + RETRO / AXIS / CONTACT（按失败分类逐个加） | 增益模块消融 |

### 5.2 指标

- **离线**：边界 F1/精度/召回、片段标签一致率、跨任务聚类 NMI/纯度、下一步子任务准确率、进度 ECE/Brier、预计完成时刻误差、每任务事件覆盖率。
- **在线**：平均成功率、平均步骤分、超时率、任务完成时间、时间-进度曲线下面积、重规划次数、缓存命中率、P50/P95/P99 延迟、动作方向反转率/急动度、invalid action 率。
- **系统**：8 路并发 4h 掉线率、超时错误率、session 状态串扰、内存/显存增长、重启恢复。
- **统计**：按 TabTabTab 的 17% flip rate 教训，冻结基准至少 ~100 episodes/配置；配对同场景/多种子；报告置信区间，不用单次跑分下结论。

### 5.3 分阶段 Go/No-Go

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G0 | LEDT 契约与回放 | 官方模板契约测试全过；8 路 4h 稳定；配置错误可拦截 | 先修基础设施，不训模型 |
| G1 | D-SKILL 离线 | held-out 边界 F1 ≥0.80；5 个代表任务进度 ECE 达标；标签审计无系统性错误 | 回退人工词表/规则分段 |
| G2 | 回放/仿真/小样本 | 相对 B1/B2 步骤分 +3 或完成率 +3pp；超时率下降 | 分析失败分类，缩到 5 任务迭代 |
| G3 | 单任务真机 slot | 至少 2 个代表任务（如 HangCup + ColorArrangement/Unlock）复现方向正确；无工程致命 bug | 不放行全量 |
| G4 | 32 任务评测 | 成功率/步骤分相对基线提升且无超时/稳定性回归；消融可解释 | 只提交已验证版本，保留回退 |

---

## 6. 路线图与算力档位

### 6.1 12 周路线图（可按赛程压缩）

| 阶段 | 周 | 任务 | 产物 |
|---|---|---|---|
| P0 | W1–2 | 规则/任务 wiki/模板审计；跑通官方接口；复现低成本基线；搭 LEDT 最小闭环 | 契约测试、回放基准、基线分数 |
| P1 | W3–5 | D-SKILL 事件分段原型（先 5 任务：HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）；审计片段；训练进度 critic | 分段数据、词表、critic、G1 报告 |
| P2 | W6–8 | 子任务提示/策略适配；ENDURE 调度、缓存与 8 路压测；A/B 固定检查点 | B3/B4/B5 对比结果 |
| P3 | W9–10 | 按失败分类决定 RETRO/AXIS/CONTACT；真机单任务 slot 校准 | 选中的增益模块与真机报告 |
| P4 | W11–12 | 全量 32 任务评测、消融、稳定性复测、提交包与回退清单 | 最终提交与复现报告 |

### 6.2 算力与「算力续航」

- **低算力档（推荐先做）**：1–8 张 4090/H20；用于 LoRA 微调、片段编码器、进度 critic、LEDT 并发；重点验证 U1/U2/U5。
- **中算力档**：8×H100 级别才考虑 WAM 全量训练（参考 TabTabTab 21 天/$6.7k）；必须先有离线/回放证据再投入。
- **能耗记录**：每次训练/评测记录 GPU 小时与峰值显存；把推理延迟、并发数与单位任务算力成本纳入「续航」指标，避免只追模型规模。

---

## 7. 风险登记

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| D-SKILL 边界标签在接触密集任务上不可靠 | 中/高 | 5 任务 F1 <0.75；片段时长/标签熵异常 | 事件阈值按任务校准；仅对高置信段用自动标签；回退人工词表 |
| 进度 critic 过/欠切换 | 中/高 | 完成前切换率或完成后 stall 率高；步骤分低 | 多帧确认、温度校准、按任务设定 η_s 下限/上限；用回放调参 |
| 真机评测波动淹没增益 | 高/中 | 同检查点翻转率约 17%；小样本 CI 过宽 | 冻结基准、配对场景、~100 episodes、预注册阈值；不因单次好运冒进 |
| 缓存被干扰/场景变化污染 | 中/高 | 人为干扰轴成功率掉；场景变化分数上升 | 场景嵌入变化检测 + 缓存立即失效；保守时直接重规划 |
| 接口/服务 bug 造成假 0% | 中/高 | 本地成功、远程失败；动作/相机不匹配 | LEDT 契约测试 + 8 路 soak + 提交前 dry-run |
| 过度保守 finalize 丢步骤分 | 中/中 | 超时少但步骤分下降 | 用步骤分-超时联合目标调阈值；保留探索预算 |
| 规则不接受多组件/外部数据 | 低–中/高 | 官方答复或审核拒绝 | 以单一通才策略为核心；外部数据仅作可选实验；提前向官方确认 |
| 物理续航/热限制影响长测 | 中/中 | 单台 4h 评测中出现降频/掉电/夹爪异常 | 缩短单次空闲/无效动作；监控温度/电量（若接口可见）；准备轮换与冷却计划 |
| 算力成本失控 | 中/中 | 单次训练超过预算仍无离线增益 | 门槛制：G1/G2 未过不跑大训练；优先 LoRA/小模型/缓存 |

---

## 8. 未决问题（下轮补齐）

1. **官方步骤分细则**：每任务 100 分如何拆分？是否存在可独立得分的中间步骤？需读全任务介绍 wiki 与挑战页。
2. **完整榜单与头部方法**：4–10 名是谁？头部是否已自动分段/共享子任务？需登录态/公开技术报告核实。
3. **接口精确字段**：相机键、状态维度、单位、归一化、动作 chunk 语义、端口与超时、metadata 字段；以最新 `unibot_submission` 为准。
4. **规则边界**：外部数据/预训练权重是否允许；通用底座 + 通用编排器 + 通用反射层是否算「单一模型」；多进程/多服务如何计。
5. **评测运行时序**：换电/充电/复位耗时是否计入 180 秒；人为干扰的具体触发方式；任务失败判定与允许重试次数。
6. **物理续航与热数据**：G1 实测电池/热节流/夹爪故障率；官方是否允许模型读取电量/温度并影响策略。

---

## 9. 参考来源

1. 赛事主页：https://unibot.unitree.com/index.html
2. 挑战页（32 任务）：https://unibot.unitree.com/challenges.html
3. 排行榜：https://unibot.unitree.com/leaderboard.html
4. 参赛手册中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 参赛手册英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. UniBot-V1 任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
7. 官方提交模板：https://github.com/unitreerobotics/unibot_submission
8. 数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 示例任务数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
10. TabTabTab 参赛复盘：https://tabtabtab.ai/blog/unibot-challenge
11. palontologist 实践与审计：https://github.com/palontologist/unibot-muscle-memory
12. palontologist 公开真机数据：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
13. LingBot-VLA UniBot LoRA 基线：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
14. Unitree G1 产品页：https://www.unitree.com/g1
15. Unitree G1 开发者支持：https://support.unitree.com/home/en/G1_developer
16. Unitree 遥操作平滑实现：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py
17. Unitree 真机策略运行栈：https://github.com/unitreerobotics/unitree_IL_lerobot
18. MolmoAct：https://github.com/allenai/molmoact
19. WALL-OSS：https://github.com/X-Square-Robot/wall-oss
20. DreamZero：https://dreamzero0.github.io/

## 10. 新产物：Tool Call / End-Effector Pose / Concurrent Inference 实物卡

### 10.1 问题形式化扩展

#### 10.1.1 技能函数契约

每个共享技能 \(v \in \mathcal{V}\) 对应一个函数契约：

$$
\text{SkillFunc}(v) = (\text{name}_v,\; \mathcal{I}_v,\; \mathcal{O}_v,\; T^{\max}_v,\; \mathcal{P}_v)
$$

其中：
- \(\text{name}_v\)：技能名称（如 `grasp_lift`）
- \(\mathcal{I}_v = (o_{\text{init}}, g_{\text{pose}})\)：输入，初始末端位姿 \(o_{\text{init}}\) 与目标抓取位姿 \(g_{\text{pose}} \in SE(3)\)
- \(\mathcal{O}_v = (s_{\text{grasp}}, s_{\text{release}})\)：输出，夹爪闭合状态与释放状态的标志位
- \(T^{\max}_v\)：最大可接受时长（秒），由 D-SKILL 片段时长分布的 p95 估计
- \(\mathcal{P}_v\)：前置条件，如「夹爪当前张开」、「当前高度在 \(h \pm \delta\)」等

在编排器输出时强制使用 JSON 函数调用格式：

```json
{
  "name": "grasp_lift",
  "arguments": {
    "target_pose": [x, y, z, roll, pitch, yaw],
    "max_duration": 8.0
  }
}
```

运行时工具调用成功标记为 \(\mathbb{1}[\text{pose_residual} < \theta_{\text{pose}} \land \text{time} < T^{\max}_v]\)。

#### 10.1.2 末端位姿反射

对当前 skill chunk \(k\) 的最后一帧，使用正向运动学从本体关节状态 \(s_t\) 计算末端位姿 \(p_t = \text{FK}(s_t)\)。与目标位姿 \(g_k\) 比较：

$$
\Delta p_k = \| p_t - g_k \|_{SE(3)} = \sqrt{ \|\mathbf{p}_t - \mathbf{p}_g\|^2 + \lambda_{\text{rot}} \cdot \arccos^2(|\mathbf{R}_t \cdot \mathbf{R}_g^\top|) }
$$

若 \(\Delta p_k > \theta_k\)（任务自适应阈值），则触发反射事件 \(r_k = \text{true}\)，原因分类：
- ** overshoot**：位姿超前，加速减速平滑
- ** undershoot**：位姿滞后，重试或切换至相邻skill
- ** drift**：累计偏差超过阈值，请求编排器重规划

#### 10.1.3 并行技能假设管理

在运行时 \(t\)，为当前子任务 \(s\) 维持 \(K\) 个并行假设 \(H_{t}^{1:K}\)。每个假设独立观测、决策和执行：

- 假设 \(k\) 的状态：\((\pi_k, p_t^{(k)}, a_t^{(k)}, \text{cache}_k, \text{age}_k)\)
- 假设融合：\(p_t^{\text{fused}} = \text{softmax}_k(w_k \cdot p_t^{(k)})\)，权重 \(w_k \propto \exp(-\text{age}_k / \tau)\)
- Any-time 输出：在截止时间 \(B_t\) 前，输出置信度最高的假设的当前动作块；若无假设达标，输出「安全收尾」动作。

### 10.2 算法伪码：集成的 ENDURE + I1–I3

```text
输入：当前观测 obs_t, 当前子任务 s, K 并行假设, 技能函数词典 SkillFuncDict
状态：当前假设集 {H_t^k}_{k=1}^K, 每个假设的进度 p_t^{(k)}, pose残差 Δp^{(k)}

1. // Tool call 输出（I1）
   func_output = Encoder(obs_t, s) → JSON {name, arguments}
   校验：若 func_output.name ∉ SkillFuncDict → 置为 'noop'，返回上一动作块

2. // Pose-Reflect 校验（I2）
   forall k ∈ {1..K} 并行：
     p_k = FK(joint_state_from_obs(obs_t))
     Δp_k = SE3_dist(p_k, func_output.arguments.target_pose)
     if Δp_k > θ_{func_output.name}:
       reflection_k = true; reason_k = classify(Δp_k)
     else:
       reflection_k = false

3. // 假设更新与融合（I3）
   forall k:
     if reflection_k:
       // 当前假设失败，基于残差决定重试/切换
       if reason_k == "overshoot": age_k += 1; w_k *= 0.9
       elif reason_k == "undershoot": 
         if age_k < max_retries: 重试当前技能；else: 标记假设淘汰
       elif reason_k == "drift": 标记假设淘汰
     else:
       // 进度 critic 更新
       p_t^{(k)} = ProgressCritic(obs_t, s)
       age_k = 0; w_k = 1.0 (重置权重)

   w_k ← exp(-age_k/τ) / Σ_j exp(-age_j/τ)  // 融合权重

4. // Any-time 输出决策
   if Σ_k w_k · 𝟙[p_t^{(k)} ≥ η_s] > 0:
     // 至少有一个假设认为当前子任务完成
     选择置信度最高的已完成假设 k* → 输出生动作块 a_t = a_t^{k*}
   else:
     // 无假设完成，进入 deadline scheduler（ENDURE）
     计算 T_rem_hat = (1 - p_t^{fused})·μ_s + σ_s
     若 B_t < T_rem_hat + m_safe: finalize / 安全收尾
     否则: 继续当前 chunk

5. // 动作输出与安全门控
   输出 a_t；监测夹爪 stall / pose drift；若连续 m 帧 reflection 触发 → 请求编排器重规划
```

### 10.3 实验设计：I1–I3 原型验证矩阵

| 编号 | 组合 | 目的 | 指标 |
|---|---|---|---|
| I0 | B4 (D-SKILL+progress critic) | 基线 | 边界 F1、ECE、成功率、步骤分 |
| I1 | B4 + ToolCall-Skill 输出格式 | 验证函数契约可执行性 | 函数调用正确率、Pose 误差 |
| I2 | B4 + Pose-Reflect 校验 | 验证物理反射回路 | Pose残差 p95、反射触发后成功率恢复、额外延迟 |
| I3 | B4 + Concurrent-Skill (K=3) | 验证并行假设 any-time 保证 | P95 延迟、并行覆盖率、相对成功率提升 |
| I12 | I1 + I2 | 工具+反射联合 | 同上，检查契约是否降低反射误触发 |
| I13 | I1 + I3 | 工具+并行联合 | 同上，检查函数契约是否缩短 any-time 收尾 |
| I23 | I2 + I3 | 反射+并行联合 | 同上，检查 pose 校验是否提高并行假设质量 |
| I123 | I1 + I2 + I3 | 完整集成 | 目标：成功率 ≥ 基线 + 5pp，步骤分 + 5，P95 ≤ 1.2s |

> **验证路线图**：
> 1. 在公开 33k 演示的 5 任务原型（HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）上分别跑 I0–I123；
> 2. 量化每个指标的分布；通过 Go/No-Go 门禁（见下文）决定哪些进入旗舰 PACE-32；
> 3. 保留可复用的资产：SkillFuncDict、pose阈值库、并行假设管理器代码，供后续全量 32 任务评测使用。

### 10.4 Go/No-Go 门禁（针对 I1–I3）

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G5 | ToolCall-Skill 契约 | 函数调用正确率 ≥ 95%；5 任务上 Pose 误差 p95 < 解析度阈值（抓取 50mm，置位 30deg） | 回退到纯文本自然语言提示 |
| G6 | Pose-Reflect 校验 | Pose残差 p95 < 任务自适应阈值；反射触发后任务成功率不低于 80% 的情况下保持；额外延迟 < 20ms/步 | 移除 pose 校验，仅依赖策略提示 |
| G7 | Concurrent-Skill any-time | 8路并发 4h 压测中 P95 ≤ 1.2s；任务覆盖率（至少 1 个假设在截止前完成） ≥ 70%；相对 B4 成功率提升 ≥ 2pp | K 缩减至 2，或回退到单假设线性调度 |

> **合规提醒**：三者均在单通才底座下实现，不额外训练 7B/32B 底座；ToolCall 仅通过提示工程强制函数格式；Pose-Reflect 使用已有正向运动学库（Unitree IK 已开源）；Concurrent-Skill 通过状态机复用相同观测，不增加推理轮次。

> **资产产出**：
> - `SkillFuncDict.json`：跨 32 任务的技能函数契约词典
> - `pose_thresholds.json`：任务自适应的 SE(3) 距离阈值
> - `concurrent_hypothesis_manager.py`：并行假设状态机实现
> - `integrated_endure_pseudo.py`：伪码中的集成 ENDURE + I1–I3 实现
> - `i123_experiment_matrix.md`：实验设计与门禁报告