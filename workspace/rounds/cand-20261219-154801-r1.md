<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（第 2 轮：共享控制 × 视觉定位 × 少样本学习）

> 灵感驱动研究循环 · 第 2 轮（在 I-21 MARS-VLA 上迭代，形成 I-22 AnchorCopilot）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，单模型通才，远程 API）· 检索日期：2026-12-19

## 1. 本轮先纠正一个关键事实：不是“没有深度”，而是“没有深度通道”

第 1 轮把“API 没有深度”当成了硬约束，因此把主要赌注放在关节/夹爪的指令-观测残差上。这个判断需要修正。

官方 API 给 4 路 RGB。其中 `cam_left_high` / `cam_right_high` 不是两个无关的高处相机，而是 G1 头部双目（binocular）拆出的左右目：Unitree 的 `unitree_robotskills` 图像客户端把头部双目 side-by-side 图像从中间切开，分别命名为 `cam_left_high` 与 `cam_right_high`；数据集里对应的是 `head_stereo_left` / `head_stereo_right`，且明确是 rectified（已整流）的双目。Unitree 的 `uni_calib` 提供头部双目内参、双目外参、腕部 eye-in-hand、头部 eye-to-hand 标定；`unitree_sim_isaaclab` 的 `locate_point` 工具可以把头部双目的像素转成 base 系 3D 点，官方文档给出的经验精度是：头部双目在 0.5 m 处约 1–2 cm，腕部相机通过在两个夹爪位置各取一帧测量会更准。默认标定文件 `calib/uniclib_calibration_g1_d.json` 覆盖 G1 29-DoF / G1-D。

这意味着：**我们没有深度传感器，但有立体几何、已知 G1 运动学、官方标定文件和在线自校准能力**。米制 3D 定位是可行的，只是需要验证评测端的左右目是否与数据集同样整流/同步、默认标定是否适用于评测机。这是本轮“视觉定位”的入口，也是比继续堆大基座更便宜的一个解锁点。

需要验证的假设：

- 评测端 `cam_left_high` / `cam_right_high` 是否严格同步、是否与数据集同样整流；
- 官方 G1 默认标定与评测机是否一致；若不一致，在线自校准或腕部双位置测量能否兜底；
- 透明/反光物体（玻璃杯、试管、注射器）的立体匹配是否可靠；若不可靠，腕部近距多视角能否补上。

## 2. 榜单与公开复盘告诉我们的瓶颈

官方榜（2026-12-19 检索）前八名：

| 排名 | 模型/用户 | 成功率 | 步骤分 |
|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 |
| 4 | spirit / VLAGO | 25.9% | 34.4 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 |

前三名分别对应开源 VLA（MolmoAct2）、4B VLA（WALL-OSS-0.5）和 14B 世界动作模型（DreamZero）路线，仍全部低于 30%。这说明“换更大/更强的基座”不是唯一解，甚至不是当前边际收益最高的解。

TabTabTab 在 2026-12-18 的公开复盘提供了目前最详细的一手证据。他们用 33,000 条遥操作演示、8 台 G1、FLUX 世界动作模型 + 9B Qwen3.5 编排器 + 子任务提示，自报平均成功率 31.6%、步骤分 52.1（注意：这是选手自报，不在官方榜上，不能与官方 29.7% 直接比较）。他们的经验直接指出了四个瓶颈：

1. **相机/视角漂移是真实瓶颈**：他们自己的 G1 相机与评测机不同、FOV 不同，策略“几乎不可用”。这不是仿真里能刷掉的差距，而是视觉-动作对齐问题。
2. **阶段完成判断比阶段命名更难**：9B 编排器命名下一步的准确率有 93.7%，但早期版本只有 17% 的时间能判断“当前步已完成”，机器人会保持一个完成姿势超过一分钟；最终版本提升到 90%。长程任务的瓶颈在“何时推进/重试”，不只在“下一步做什么”。
3. **接触闭环与抖动**：策略方向反转率 61–69%/步（遥操作 0.3–0.7%），真实机械臂的四抽头滤波把大部分抖动滤掉；夹爪在评测中真实出现过“持续收到闭合指令但观测保持半开”的故障。没有力/触觉，接触和故障只能从本体信号与视觉间接判断。
4. **延迟与算力**：每次策略调用约 1 秒，180 秒时限；他们用 24 张 H20 服务 8 台机器人（每台策略 2 张 + 编排器 1 张）。9B 编排器每 16 个控制步调用一次，仍然吃掉大量时间；FLUX 预测 32 步，但只向机器人声明服务 16 步，以便每半秒重新看一眼。

这四点可以归纳为四个执行层缺口：**米制定位、接触闭环、视角/物体少样本泛化、阶段推进**。它们正好对应本轮三个灵感词：视觉定位、共享控制、少样本学习。

## 3. 三个灵感词的可执行翻译

### 3.1 共享控制 → 没有人类时的“算法 copilot”

经典 shared control 是“人类输入 + 自主策略”的权限分配。评测现场没有人类干预，所以不能照搬 SAPS、HandITL、DC-HIL 这些 human-in-the-loop 方案。但可以把“人类”替换成一个**快速、任务无关的几何/视觉伺服 copilot**：

- 基座 VLA/WAM 是“慢脑”：负责语义理解、任务分解、粗动作、长程规划；
- copilot 是“脊髓”：负责米制定位、最后几厘米的对齐、接触/插入/倾倒/折叠的局部闭环；
- 两者在动作层共享权限，而不是让 copilot 取代基座。

权限仲裁的输入：

- **阶段**：接近、抓取、抬升、运输、插入、倾倒、放置、折叠、验证；
- **基座不确定性**：动作块的分散度（flow/diffusion 多次采样）、块内抖动、与 copilot 的分歧；
- **copilot 置信度**：立体匹配质量、分割分数、跟踪重投影误差、目标距离；
- **风险**：I-21 的 ARO 接触/滑移/阻塞/夹爪故障信号，以及易碎/易洒物体的接近速度。

输出一个有界权限 `α ∈ [0, α_max]`，默认 0（完全基座），只在 precision window 升高；低置信度或高风险时回退基座。这样既保留了基座的语义泛化，又补上了基座最缺的米制/接触闭环。

与现有工作的差异：

- SAPS / HandITL / DC-HIL / Assistron 都需要人类遥操作或人类纠正；本方案在无人评测中运行，copilot 是算法；
- 纯视觉伺服 / 经典控制只做局部，不理解任务；本方案让基座负责“做什么、去哪”，copilot 只负责“现在是否对准、是否接触、是否该停”；
- 与“多个 VLA 集成”不同，本方案不按任务切换模型，copilot 是任务无关的几何模块，符合单模型通才的规则精神。

### 3.2 视觉定位 → 立体锚定 + 腕部精测

视觉定位分两级，正好对应两种精度：

1. **头部双目粗定位**：用整流后的左右目做立体匹配/三角化，得到目标物体、桌面、干扰物、人的 base 系 3D 点/包围盒。官方经验精度 1–2 cm @ 0.5 m，足够接近、选择抓取点、判断遮挡和干扰物，但不够插入。
2. **腕部相机精测**：让夹爪在两个已知 EE 位置各取一帧，用 `locate_point` 式的多视角三角化测量同一个目标点；基线由夹爪运动提供，近距 + 多视角可以把误差压到毫米级。这正好覆盖抓取、插入网口/充电器、试管对位、注射器/倾倒对位。

在线自校准是这套方案的防守核心：

- **头部外参**：用机器人自身的夹爪/手臂在头图中的 2D 观测 + 已知 EE/关节 3D 做 PnP/优化；或者用“头图看到物体 + 腕部相机也看到物体 + 腕部位姿已知”做多视角三角化，再反解头部外参。这样即使评测机与训练数据的相机/FOV 不完全一致，也能把观测锚定到 base 系。
- **腕部 eye-in-hand**：用已知 EE 运动 + 腕部图像特征做 `AX=XB` 或重投影优化；默认标定文件先验 + 在线残差修正。
- **不确定度**：立体视差质量、`ray_gap_mm`、重投影误差、分割分数共同决定是否信任 3D 点；不信任就回退基座或改用 2D 关键点。

与现有工作的差异：

- PEEK / GT-VLA / CLAP / DexKP-VLA 主要用 VLM 输出 2D keypoint/trace；本方案用立体 + 运动学得到米制 3D，并把它接到共享控制；
- 纯深度相机方案需要额外传感器；本方案只用 API 已有的双目；
- ARISE 用 VLM + `locate_point` 做“排练/编辑轨迹”，但每轮需要 VLM 推理；本方案把 `locate_point` 做成实时几何 copilot，VLM/检索只在阶段级使用。

### 3.3 少样本学习 → 33k 演示的“测试时记忆”

评测时每个任务只有 10 次、每次 180 秒，不允许测试时梯度更新，也不允许为每个任务单独微调。所以“少样本学习”不能理解成“在评测现场 fine-tune”，而应该理解成**检索式少样本适应**：

- 离线把 33k episodes 按任务、阶段、物体、视觉嵌入建索引；
- 测试时用当前语言 + 图像 + 本体状态检索 top-k 片段；
- 用检索到的片段做三件事：
  1. **少样本分割/抓取点**：给开放词汇分割器（SAM 3 / GroundingDINO）提供目标物体的正负样本或掩码提示；未见物体也能定位；
  2. **轨迹先验**：把检索片段的 EE 轨迹按当前物体的 3D 位姿/2D 关键点 warp，作为 copilot 的 waypoint 或视觉 trace；这比让基座从零预测更稳；
  3. **阶段/成功验证**：用检索片段的阶段进度和最终状态，判断当前该推进、重试还是结束；这正好补 TabTabTab 说的“阶段完成判断”短板。

这套机制直接覆盖五类泛化：

| 泛化轴 | 对应机制 |
|---|---|
| 位置变化 | 双目/腕部 3D 定位，把目标点锚定到 base 系 |
| 干扰物 | 开放词汇分割 + 物体中心检索，忽略背景/干扰物 |
| 背景变化 | 检索 + 在线视觉锚定，不依赖固定背景纹理 |
| 未见物体 | 开放词汇分割 + 检索片段做少样本提示 |
| 人为干扰 | 人作为动态干扰物被分割/跟踪；copilot 可降速/暂停 |

与现有工作的差异：

- RAGu / VICTR / RA-VLA / Retrieval-VLA 需要后训练、flow guidance 或特定 ICL 接口；本方案先把检索当作**非学习 copilot 的记忆**，不改基座也能用；如果基座支持 in-context conditioning，再作为可选增强；
- 普通“检索相似帧”只做视觉匹配；本方案做阶段对齐、3D 物体框对齐和轨迹 warp；
- 不做测试时梯度更新，避免 180 秒时限和 1 秒调用延迟下的风险。

## 4. 对 I-21 的审计与修剪

I-21 的 MARS-VLA 仍然有价值，但主次需要调整：

- **保留**：ARO（作动残差观测器）作为接触/滑移/阻塞/夹爪故障的**风险传感器**；AQG（动作质量调节器）作为混合动作的平滑/限幅；USC 的子任务思想；材质档位的速度/保持参数。
- **降级**：ARO 不再是主押注。残差信号弱、容易被 PD 增益、四抽头滤波、重力和惯性混淆；它只能作为“证据之一”，不能单独决定恢复动作。第 1 轮把 ARO 当成“免费虚拟触觉”是过于乐观的。
- **替换**：9B orchestrator / 重型 USC 太慢；改成轻量阶段检测（检索 + ARO + 夹爪事件 + 视觉接近度）。材质分类器不单独训练大模型，只作为 copilot 的速度/保持参数。
- **新主押注**：**I-22 AnchorCopilot = SAVL（Stereo-Anchor Visual Localization）+ SAC（Shared-Authority Copilot）+ FSRM（Few-Shot Retrieval Memory）+ I-21 的 ARO/AQG**。

I-20 的 GMP-Map 继续归档，不投入实现。

## 5. 可证伪假设

- **H1（立体可锚定）**：用默认 G1 标定 + 在线修正，头部双目在 0.5 m 处 3D 误差中位数 ≤ 2 cm；腕部双位置测量 ≤ 5 mm；在 32 任务采样子集上能稳定定位目标/端口。若头部误差 > 5 cm 且腕部兜底也失败，则 SAVL 降级为 2D 关键点伺服。
- **H2（共享控制有增益）**：在插入（PlugInEthernet / PlugCharger）、倾倒（SyringeWaterTransfer / PourOutMedicine）、易碎放置（StackBowls / ArrangePlates）、折叠（FoldTowel / ZipUp）子集上，基座 + SAC 比基座成功率 +5pp 以上；简单抓放不退化（非劣）；误干预率 < 10%。若只在简单任务上有增益，则关闭 SAC。
- **H3（少样本检索有效）**：在未见物体/背景子集上，FSRM 使目标分割/抓取点准确率提升 ≥ 10pp；阶段推进准确率 ≥ 90%；端到端成功率 +3pp 以上。若检索召回高但端到端无增益，则只保留阶段/验证用法。
- **H4（视角鲁棒）**：人为改变头部相机 FOV/位置后，SAVL + SAC 的成功率下降 ≤ 10pp，而纯基座下降 ≥ 25pp。若两者都崩，则说明瓶颈不在视觉锚定，回到基座/数据问题。

## 6. 本轮结论（一句话）

最值得押注的是 **I-22 AnchorCopilot：先把头部双目 + 腕部多视角变成免深度传感器的米制视觉锚定，再用有界权限的共享控制让几何 copilot 只在接触/插入/倾倒/折叠等基座最脆弱的窗口接管，少样本检索把 33k 演示变成测试时的记忆**；这比继续堆大基座更可能跨过 30%，而且可以在任意开源 VLA/WAM 上外挂验证。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · I-22 AnchorCopilot 设计 · 第 2 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，单模型通才，远程 API）· 本轮灵感词：**共享控制、视觉定位、少样本学习** · 检索日期：**2026-12-19**
> 继承关系：保留 I-21 的 ARO/AQG 接触风险感知、子任务结构与材质执行参数；纠正 I-21“无深度可用”的过度保守假设，改为**头部双目 + 已知运动学 + 在线自校准**的米制视觉锚定；新增共享权限 copilot 与少样本检索记忆，形成 **I-22 AnchorCopilot**。

## 0. 结论先行

1. **主张**：在任意基座 VLA/WAM 外增加一个只使用官方 API 信号的执行层 **AnchorCopilot**，由四部分组成：
   - **SAVL**（Stereo-Anchor Visual Localization）：头部双目粗定位 + 腕部多视角精测 + 在线自校准；
   - **SAC**（Shared-Authority Copilot）：基座 VLA 与几何 copilot 的有界权限仲裁；
   - **FSRM**（Few-Shot Retrieval Memory）：33k 演示的测试时检索记忆，用于少样本分割、轨迹先验、阶段/成功验证；
   - **ARO/AQG**（继承 I-21）：作动残差风险传感器 + 动作质量治理。
2. **为什么是现在**：官方榜首仅 29.7%，前三为 MolmoAct2 / WALL-OSS-0.5 / DreamZero，说明单靠基座规模化遇到平台；TabTabTab 公开复盘又证明相机/视角漂移、阶段完成判断、接触抖动、延迟是真实瓶颈。与此同时，API 的头部双目 + Unitree 开源标定/`locate_point` 使“无深度传感器的米制 3D”成为可行；检索/少样本文献也已成熟到可以训练-free 外挂。
3. **本轮 P0**：SAVL + SAC，先在插入、倾倒、易碎放置、折叠四类任务上验证；**P1**：FSRM；**P2**：在线自校准/视角鲁棒；**P3**：ARO/AQG 集成。
4. **目标（可证伪）**：H1 头部 3D 误差中位数 ≤2 cm、腕部 ≤5 mm；H2 四类任务成功率 +5pp、简单抓放非劣、误干预 <10%；H3 未见物体/背景子集 +3pp、阶段推进 ≥90%；H4 视角扰动下成功率下降 ≤10pp（基座 ≥25pp）。
5. **一句话押注**：把头部双目 + 腕部多视角变成米制视觉锚定，用有界权限的共享控制让几何 copilot 只在接触/插入/倾倒/折叠窗口接管，少样本检索把 33k 演示变成测试时的记忆。

## 1. 已核实事实（检索日期 2026-12-19）

### 1.1 赛事、榜单与接口

- 官方挑战页：32 项真实桌面操作任务，覆盖抓取、放置、双手协调；官方页写 32 任务、32000 演示、169 小时数据。来源：https://unibot.unitree.com/challenges.html
- 官方排行榜：8 个模型，榜首 MolmoAct/DexHacker 29.7% / 39.0，第二 WALLOSS 28.5% / 38.9，第三 DreamZero 27.9% / 37.9；第四至第八为 spirit/VLAGO 25.9%、DM 23.5%、PI 22.8%、GigaBrain 22.6%、gr00t 20.5%。来源：https://unibot.unitree.com/leaderboard.html
- 参赛手册（英文 Feishu）：单模型完成全部 32 任务、不允许按任务混用多个模型；不限制架构（VLA、世界模型等）；模型自行部署，官方通过标准 API 调用；每任务在 10 个泛化场景下评测，按平均成功率与步骤分排名；另有不计分单任务调试通道。来源：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh 。本轮未能直接抓取全文（需登录/JS），该条沿用第 1 轮摘要，报名前需复核。
- 提交接口（`unitreerobotics/unibot_submission` README）：`metadata`（`control_space` 为 `joint` 或 `ee`，互斥；`obs_delta_indices` 决定发送哪些观测及时间堆叠；`image_resize`；`action_chunk_size` T_a ≥ 1；`token`）、`get_action(obs)`、`reset()`。动作共享键 `meta.token`、`action.left_gripper/right_gripper`、`action.pivot`；`joint` 模式加 `action.left_arm/right_arm`；`ee` 模式加 `action.left_ee_pose_gripper_base/right_ee_pose_gripper_base`。来源：https://github.com/unitreerobotics/unibot_submission
- 观测键：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`（原生 480×640×3 uint8）；`left_arm/right_arm`（7）；`left_ee_pose_gripper_base/right_ee_pose_gripper_base`（6）；`left_gripper/right_gripper`（1）；`lower_body`（15）；`language`（字符串，整回合不变，偏移必须 `[0]`）。无音频、无显式深度、无电机电流/力矩、无触觉。
- 服务器需暴露 N 个连续端口（8765 起），每端口对应一台机器人，状态必须隔离；评测端记录每次 `get_action` 的延迟与返回内容。N 的具体值由主办方另行公布；参考实现给出 N=3 的示例。

### 1.2 关键纠正：头部双目是“可用的立体对”

- `unitree_robotskills` 的 `ImageClientCamera.async_read()` 把头部双目 side-by-side 图像从中间切开，分别命名为 `cam_left_high` 与 `cam_right_high`；这说明 API 的两个头部键就是双目左右目。来源：https://github.com/unitreerobotics/unitree_robotskills （`skills/g1d-chess/src/g1d_chess/cameras/imageclient.py`、`skills/g1d-fold-cloth/src/perception/imageclient.py`）
- 数据集 `G1_Dex1_*` 的视频流明确为 `head_stereo_left/right`（rectified）与 `wrist_left/right`，480×640×3，30 fps。来源：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md
- `uni_calib` 支持头部左右目内参、头部双目外参、腕部 eye-in-hand、头部 eye-to-hand 标定；`unitree_sim_isaaclab` 的标定文件格式包含 `intrinsics`、`extrinsics.head_stereo`、`handeye.left_arm/right_arm`、`handeye.head`；默认文件覆盖 G1 29-DoF / G1-D。来源：https://github.com/unitreerobotics/uni_calib ；https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md
- `unitree_sim_isaaclab` 的 `locate_point` 接受头部双目两眼的像素（或腕部相机在两个夹爪位置的观测），返回 base 系 3D 点、`ray_gap_mm`、`shift_per_pixel_mm`；官方 agent 文档写明“头部双目 0.5 m 处 1–2 cm；抓取位置用腕部相机在两个位置各取一帧再 `locate_point`”。来源：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/HEAD/doc/launcher/agent.md
- 这意味着：API 没有深度通道，但**立体几何 + 已知 G1 运动学 + 默认标定 + 在线自校准**可以得到米制 3D。需要验证评测端的左右目是否同步/整流、默认标定是否匹配评测机；若不匹配，用在线自校准和腕部双位置测量兜底。

### 1.3 数据集规模与任务

- 32 个 HF repo，约 33,276 episodes、约 811 GB、18,282,246 帧、169 小时、30 fps；平均每个 repo 约 25 GB。来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://kineticblocks.com/open-data/unitree-unibot-v1-challenge
- 任务名（HF collection）：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine。
- 状态/动作：双臂 7 维、夹爪 1 维、`lower_body` 15 维、EE pose 6 维（base/torso）、`state_d435`、`waist_state_joint`、`recomputed_ee_valid`；动作含双臂、夹爪、`lower_body`、`waist_action_joint`、EE pose、`action_torso`、`action_d435`、`base_command`、`pivot`、`gripper_controls`。Dex1 夹爪开度 **5.5 → 0.0（张开 → 闭合）**。来源：同上 README。

### 1.4 TabTabTab 公开复盘（2026-12-18）

- 33,000 条遥操作演示；8 台 G1 并行约 4 小时；评测在 Unitree 中国办公室硬件上进行；每任务 10 次、每次 180 秒，覆盖位置、干扰物、背景、未见物体、人为干扰五类泛化。
- 自报平均任务进度 52.1、总体成功率 31.6%，19/32 至少成功一次；这是选手自报，非官方榜。
- 子任务提示：Pi0.5 在 32 任务 ColorArrangement 上，整任务提示进度 0.19（成功 0/100），子任务提示 0.76（成功 31/100）；10 任务时整任务提示反而更好（0.76 vs 0.60，但 checkpoint 不完全公平）。FLUX 32 任务最终子任务提示达到 1.00。
- 抖动：UniFoLM-VLA 真机方向反转率 61–69%/步（遥操作 0.3–0.7%），高频运动能量占比 0.77–0.85（遥操作 0.11–0.15），约 2 mm 的 7–15 Hz 抖动；Unitree 遥操作栈用四抽头 `WeightedMovingFilter`（0.4, 0.3, 0.2, 0.1，新帧权重最大）平滑，保留约 97% 净位移。
- 夹爪故障：评测中一台机器人右夹爪持续收到闭合指令但观测保持半开，之后完全不响应；团队通过实时遥测发现并让主办方维修后重跑。
- 相机漂移：他们自己的 G1 相机与评测机不同、FOV 不同，策略“几乎不可用”；换到正确相机后才恢复。
- 编排器：Qwen3.5-9B + LoRA，每 16 个控制步（约 0.5 s）调用一次；命名下一步准确率 93.7%，但“判断一步是否完成”从早期 17% 提升到最终 90%；FLUX 预测 32 步，但只向机器人声明服务 16 步，以便每半秒重新看一眼，FLUX 每两次请求才跑一次，其余用缓存。
- 训练/服务：FLUX 32 任务训练 128,000 步、全局 batch 256、8×H100 约 21 天（约 $6,700 spot 估算）；按数据量平方根采样任务；服务 8 台机器人用 24 张 H20（每台策略 2 张 + 编排器 1 张），每次策略调用约 1 秒端到端。
- 噪声：同场景重复运行约 17% 结果翻转；100 episodes/策略时，只有约 12pp 的差距才可信（5% 假阳性、80% 功效）；400 episodes 才能分辨约 6pp。
- 来源：https://tabtabtab.ai/blog/unibot-challenge （直接抓取为 JS stub，正文经 https://r.jina.ai/https://tabtabtab.ai/blog/unibot-challenge 读取）

### 1.5 相关先验与差异

**共享控制 / 残差权限**

- SAPS（arXiv:2606.15568）：在动作层混合人类遥操作与预训练 VLA，无需重训；真实硬件 77.4% vs 全自主 8.3%。差异：本方案没有人类，copilot 是几何/视觉伺服算法。
- Assistron（arXiv:2606.23147）：VLA 负责宏观移动，人类在接触密集阶段介入，flow matching 引导；差异：本方案用阶段检测 + 几何 copilot，不需要人类。
- DC-HIL + VRA（arXiv:2612.05206）：冻结 VLA + 残差策略 + critic，人类干预用于残差监督；差异：本方案不训练残差 RL，也不依赖人类干预。
- HandITL（arXiv:2605.15157）：人类纠正与策略执行的平滑混合，减少 gesture jump；差异：本方案把“人类纠正”换成“米制视觉伺服纠正”。
- Capability-aware arbitration（arXiv:2609.25369）：用 VLA 动作轨迹的分散度估计能力置信度，与 VLM 意图置信度做非线性仲裁；差异：本方案把能力置信度用于 VLA vs 几何 copilot 的权限分配，并加入 ARO 物理风险。

**视觉定位 / 关键点 / 视觉伺服**

- PEEK（arXiv:2509.18282）：VLM 输出 EE 路径与任务相关掩码，叠加到观测上，提升零样本泛化；差异：本方案用立体 + 运动学得到米制 3D，而不是只给 2D 路径/掩码。
- GT-VLA（arXiv:2609.31904）：外部 VLM 生成 2D trace，VLA 以 trace 渲染观测为条件；差异：本方案把 3D 点/轴直接交给几何 copilot，VLM 只在阶段级使用。
- CLAP（arXiv:2509.23575）：语言对齐 3D keypoint + 粗到细策略，10 条演示可泛化；差异：本方案不需要训练新的 3D keypoint 策略，直接用标定/立体/腕部多视角。
- DexKP-VLA（IROS 2026, DOI:10.1109/iros61738.2026.11777509）：VLM 分解任务 + keypoint 构建 + 物理约束优化，零样本抓取；差异：本方案不依赖灵巧手，面向 Dex1 平行夹爪和桌面任务。
- SVM（arXiv:2502.13964）：视觉基础模型生成 3D 目标 + 视觉伺服，用 outpainting 处理夹爪遮挡；差异：本方案把视觉伺服作为 VLA 的 copilot，而不是替代策略。
- ActiveAlign（arXiv:2610.36859）：在真实 Unitree G1 上用主动挥手 + 可微渲染做 eye-to-hand 标定，并用触觉精对齐；差异：本方案只用 RGB/双目 + 已知运动学，不依赖深度/触觉，且把标定用于在线执行。
- SyncHeC（arXiv:2611.02999）：连续运动下的时空手眼标定，补偿延迟可提升 8.1pp；差异：本方案把时空标定思想用于评测端延迟/相机漂移的在线补偿。
- ARISE（arXiv:2612.24235）：VLM 用 `locate_point` 排练/编辑轨迹，阶段结构化技能树；差异：本方案把 `locate_point` 做成实时几何 copilot，VLM/检索只在阶段级，避免每轮 VLM 延迟。

**少样本 / 检索 / 测试时适应**

- RA-VLA（PMLR v306）：检索增强 VLA，行为对齐上下文检索 + grounded execution，训练-free 适应；差异：本方案把检索用于非学习 copilot 的记忆，不要求基座支持 ICL。
- Retrieval-VLA（CVPR 2026）：稀疏物体中心 keypoint + 交叉注意力检索，训练-free；差异：本方案用检索做少样本分割、轨迹 warp 和阶段验证，且与 3D 定位结合。
- RAGu（UPenn 2026）：从 DROID 检索并做几何校准 + flow-matching 引导，真实 VLA 20%→80%；差异：本方案从同任务 33k 演示检索，不依赖跨域 DROID，且不要求 flow-matching 接口。
- VICTR（arXiv:2611.08698）：用进度估计检索阶段对齐的演示，OOD 成功率 6.2%→23.8%；差异：本方案把进度估计与 ARO/夹爪事件融合，检索结果同时用于 copilot 轨迹。
- ICI-VLA（arXiv:2609.07581）：少样本测试时 in-context 适应，真实任务 83.2%；差异：本方案不做测试时参数更新，避免延迟和过拟合。
- RoboTTT（arXiv:2607.15275）：测试时训练 + 8K 上下文，机器人基础模型；差异：本方案明确不采用测试时梯度更新，优先低延迟/可解释的几何与检索。
- TTA-VLA（IEEE RA-L 2026, DOI:10.1109/lra.2026.3754354）：用测试时轨迹做视觉-动作对齐，视觉扰动下 +16%；差异：本方案把“测试时轨迹”用于在线相机/手眼自校准，而不是更新策略权重。
- PDF（CVPR 2026）：测试时扰动 + 延迟反馈，LIBERO +7.4%；差异：本方案把扰动预算用于立体/分割的鲁棒性检查，不做动作投票。

## 2. 头部方案与瓶颈分析

### 2.1 榜单头部做法

| 排名 | 模型 | 路线 | 可能优势 | 可能瓶颈 |
|---|---|---|---|---|
| 1 | MolmoAct2 | Molmo2-ER VLM + 流匹配动作专家 | 强语义/开放词汇、开源、动作专家 | 接触精度、相机漂移、长程阶段推进 |
| 2 | WALL-OSS-0.5 | 4B VLA（Qwen2.5-VL-3B + 动作专家） | 参数效率、开源、视觉语言先验 | 米制精度、插入/倾倒、故障恢复 |
| 3 | DreamZero | 14B 世界动作模型（视频扩散骨干，约 7Hz） | 未来预测、长程想象 | 推理重、延迟、接触细节 |
| 4 | Spirit-v1.5 | VLA | 数据/训练配方 | 泛化与执行闭环 |
| 5-8 | DM0 / PI-0.5 / GigaBrain-0 / GR00T N1.5 | VLA 基座 | 开源生态、预训练 | 同样的执行层缺口 |

> 注：以上“可能优势/瓶颈”是根据公开架构信息与榜单结果的推断，不是各团队的官方复盘；只有 TabTabTab 提供了详细的一手复盘。论文/技术报告的数字属于各自基准口径，不能直接当作 UniBot 成绩。

### 2.2 TabTabTab 的四个瓶颈与我们的对应

| 瓶颈 | TabTabTab 证据 | I-22 对应 |
|---|---|---|
| 相机/视角漂移 | 自家 G1 相机/FOV 不同，策略几乎不可用 | SAVL 在线自校准 + 2D/3D 锚定；FSRM 检索对背景/视角更鲁棒 |
| 阶段完成判断 | 命名 93.7%，完成判断 17%→90% | FSRM 阶段检索 + ARO 夹爪/接触事件 + 轻量阶段状态机 |
| 接触/抖动/故障 | 方向反转 61–69%/步；夹爪半开故障 | SAC 只在 precision window 接管；ARO 风险传感器；AQG 平滑 |
| 延迟/算力 | 1 s/次调用；9B 编排器；24×H20 | 几何 copilot 毫秒级；检索一次/阶段；声明 8–16 步 chunk，缓存基座计划 |

### 2.3 五类泛化与三个灵感词的映射

| 泛化轴 | 主要威胁 | 对应模块 |
|---|---|---|
| 位置变化 | 目标不在训练分布的位置 | 双目/腕部 3D 定位；SAC 局部伺服 |
| 干扰物 | 无关物体误导抓取/放置 | 开放词汇分割 + 物体中心检索 |
| 背景变化 | 视觉表征漂移 | 在线视觉锚定 + 检索；不依赖固定纹理 |
| 未见物体 | 类别/形状/材质未见 | 开放词汇分割 + FSRM 少样本提示 |
| 人为干扰 | 人手进入工作区、遮挡 | 人作为动态干扰物分割/跟踪；copilot 降速/暂停；基座回退 |

## 3. I-22 AnchorCopilot 总体架构

```text
官方评测端
  │  obs: 4×RGB（头部双目 + 双腕）+ arm/ee/gripper/lower_body + language
  ▼
AnchorCopilot PolicyService（每端口独立状态）
  ├── BasePolicy：任意 VLA/WAM，输出 action chunk（EE 或 joint）
  ├── SAVL：头部双目粗定位 + 腕部双位置精测 + 在线自校准
  ├── FSRM：33k 演示检索 → 少样本分割/轨迹先验/阶段验证
  ├── SAC：阶段/不确定性/风险 → α → 混合基座与 copilot
  ├── ARO：作动残差 → 接触/滑移/阻塞/夹爪故障（风险）
  └── AQG：平滑/限幅/信任域
  ▼
返回 action.*（joint 或 ee 二选一）+ gripper + pivot + meta.token
```

**单模型合规性**：整个系统作为一个 policy 类提交；基座是唯一的大模型，SAVL/FSRM/SAC 是感知、检索、控制模块，不按任务切换模型。若主办方把“单模型”严格解释为单一神经网络，可把感知/检索模块视为策略内部组件，必要时蒸馏/冻结；这是需要在报名时确认的合规风险。

## 4. SAVL：Stereo-Anchor Visual Localization

### 4.1 几何与标定

**头部双目（整流后）**：

```text
d = u_L - u_R
Z = f_x * b / d
X = (u_L - c_x) * Z / f_x
Y = (v - c_y) * Z / f_y
p_base = T_base_head * [X, Y, Z, 1]^T
```

- `f_x, c_x, c_y` 来自 `uniclib_calibration_g1_d.json` 的 `intrinsics.head_left/right`；`b` 来自 `extrinsics.head_stereo` 的基线；`T_base_head` 来自 `handeye.head` + 当前关节/躯干位姿（URDF 正运动学）。
- 若评测图像未整流，用标定文件的畸变参数 + 双目外参做 `cv2.remap`/`cv2.stereoRectify`；若标定缺失，用默认 G1 文件先验，再用在线自校准修正。

**腕部双位置精测**：

- 将腕部相机移动到两个已知 EE 位姿 `T1, T2`（间隔 2–5 cm），对同一目标点 `u1, u2` 反投影出两条射线：
  `r_i = T_base_ee_i * T_ee_cam * K^{-1} [u_i, 1]^T`
- 三角化两条射线的最近点；`ray_gap_mm` 作为不确定度。基线越大，深度越准；近距（10–20 cm）时毫米级可达。
- `T_ee_cam` 来自 `handeye.left_arm/right_arm` 的 `T_wrist_cam` + 腕部 link 的正运动学；若缺失，用在线 eye-in-hand 标定。

**在线自校准**：

1. **头部外参**：利用机器人自身的夹爪/手臂在头图中的 2D 观测 + 已知 EE/关节 3D 做 PnP；或用“头图 + 腕图同时看到同一物体 + 腕部位姿已知”做多视角三角化，再反解头部外参。至少 3–4 个非共线点；在任务执行的前几个动作中自然获得多姿态。
2. **腕部 eye-in-hand**：已知 EE 运动 + 腕部图像特征，解 `AX=XB`；或用重投影误差优化 `T_ee_cam`。
3. **不确定度**：立体视差质量、`ray_gap_mm`、重投影误差、分割分数；超过阈值则回退到 2D 关键点伺服或基座动作。

### 4.2 物体/可供性定位

- **开放词汇检测/分割**：GroundingDINO / SAM 3 / CLIP-Seg 以语言指令 + FSRM 检索到的物体样本为提示，输出目标掩码；未见物体也能定位。
- **3D 提升**：把掩码内的像素用双目视差提升到 base 系点云；用 RANSAC 拟合平面/圆柱/包围盒；估计抓取点、抓取宽度、插入轴、放置面、织物角点、液面。
- **多尺度**：
  - 头部双目：目标级 3D 包围盒、桌面平面、干扰物/人的位置；精度 1–2 cm @0.5 m。
  - 腕部双目/单目多位置：抓取点/端口/针头/杯口的毫米级精测；精度目标 ≤5 mm。
- **透明/反光物体**：立体匹配可能失败；用腕部近距多视角、深度边缘、颜色/形状先验、FSRM 检索样本兜底；不确定时不让 copilot 接管，交给基座。

### 4.3 视觉伺服

**位置型伺服**（优先，直观）：

```text
e_p = p_target - p_ee
e_R = log(R_target^T R_ee)
v_cmd = K_p e_p + K_d (p_target - p_ee)/dt
ω_cmd = K_R e_R
```

**图像型伺服**（腕部最后对齐，抗标定误差）：

```text
e = s(u,v) - s*
v_c = -λ L^+ e
L = [[-f/Z, 0, u/Z, uv/f, -(f+u^2/f), v],
     [0, -f/Z, v/Z, (f+v^2/f), -uv/f, -u]]
```

- `Z` 从腕部双位置三角化或多视角得到；`L^+` 用伪逆；对 `v_c` 做限幅。
- 抓取：预抓取位姿（物体上方 5–10 cm）→ 沿接近轴下降 → ARO 检测接触/夹持 → 闭合 → 抬升验证。
- 插入：先横向对准端口（图像误差 < 阈值），再沿插入轴小步前进；ARO 检测阻塞则后退 2–5 mm 重对。
- 倾倒：把容器口对准目标杯/试管上方，绕倾倒轴按受控角速度旋转；视觉监控液面/落点。
- 折叠：跟踪织物角点/拉链头，按 FSRM 轨迹先验生成 pick-and-place 序列；视觉验证形变。

### 4.4 失败检测与回退

| 失败 | 检测 | 回退 |
|---|---|---|
| 立体匹配差 | 视差置信度低、`ray_gap_mm` 大 | 腕部多位置；2D 关键点；基座 |
| 分割错 | 掩码分数低、3D 点云离群 | 检索样本重提示；基座 |
| 跟踪丢失 | 重投影误差大、光流断裂 | 重新检测；暂停 copilot |
| 伺服不收敛 | 误差下降慢/振荡 | 降增益；退回基座；换手 |
| 标定漂移 | 机器人自身重投影误差大 | 在线自校准；默认标定回退 |

## 5. SAC：Shared-Authority Copilot

### 5.1 权限变量与公式

```text
α* = σ(β0 + β1·1[phase∈P] + β2·u_b + β3·c_c - β4·r)
α_t = clip(α_{t-1} + κ(α* - α_{t-1}), 0, α_max)
a_exec = (1-α_t)·a_base + α_t·a_copilot
```

- `phase∈P`：precision window（抓取、插入、倾倒、放置、折叠）；自由接近/运输时 α≈0。
- `u_b`：基座不确定性。若基座是 flow/diffusion，采样 K=4 个动作块，计算平移/旋转分散度；若确定性，用最近块的时间方差 + jerk + 与 copilot 的分歧作为代理。
- `c_c`：copilot 置信度（立体/分割/跟踪/距离）。
- `r`：ARO 风险（接触、滑移、阻塞、故障）+ 易碎/易洒物体的速度风险。
- `α_max`：建议 0.6–0.8；`κ`：每调用 0.2–0.3，避免权限跳变。
- 旋转用 SLERP/测地插值；夹爪用连续混合或离散选择（有接触证据时优先 copilot）。

**信任域**：

```text
||p_exec - p_base|| ≤ ε_p      （如每块 2 cm）
||log(R_base^T R_exec)|| ≤ ε_R  （如 5°）
||a_exec - a_prev|| ≤ v_max Δt
```

若 copilot 需要更大修正，分多次调用渐进，或仅在 ARO 明确基座失败（滑移/阻塞/夹爪故障）时临时放宽 `ε_p`。

### 5.2 阶段检测

阶段不是靠一个大 LLM 每 0.5 秒推理，而是轻量融合：

- **夹爪事件**：开度命令变化、ARO 夹持停滞、开度反向增大（滑移）；
- **视觉接近度**：目标在腕图中的大小/位置、3D 距离；
- **ARO**：接触、阻塞、故障；
- **FSRM**：检索片段的阶段进度、当前图像与阶段关键帧的相似度；
- **规则**：任务名/语言中的动词（pick/place/insert/pour/fold/zip/unlock）。

状态机：`FREE → APPROACH → GRASP → LIFT_CHECK → TRANSPORT → INSERT/POUR/PLACE/FOLD → VERIFY`。每个状态有最大时间/重试次数；低置信度保持当前状态，不频繁切换。

### 5.3 动作混合

- 统一到 EE 空间混合：基座若输出 joint，用已知 URDF 做 FK 转 EE；混合后再 IK 回 joint。G1 的 URDF/运动学在 `uni_calib` 与 `unitree_sim_isaaclab` 中可用。
- 若基座原生支持 EE（如部分 pi0.5/FLUX 配置），直接用 `ee` 控制空间，减少转换误差。
- `action_chunk_size` 建议 8–16（30 Hz 下 0.27–0.53 s），即使基座预测 32 步也只服务前 8–16 步，缓存剩余；这与 TabTabTab 的“声明 16 步、每半秒重看”一致。
- 块边界：AQG 做连续性/速度/加速度约束；SAC 的 α 在块边界平滑变化。

### 5.4 伪代码

```python
class AnchorCopilot:
    def __init__(self, base, savl, fsrm, sac, aro, aqg, token):
        self.base, self.savl, self.fsrm = base, savl, fsrm
        self.sac, self.aro, self.aqg = sac, aro, aqg
        self.token = token
        self.reset()

    def reset(self):
        self.state = {"last_chunk": None, "alpha": 0.0, "phase": "FREE",
                      "retrieval": None, "calib": None, "retries": 0}
        self.base.reset(); self.savl.reset(); self.fsrm.reset()
        self.aro.reset(); self.sac.reset()

    def get_action(self, obs):
        # 1) episode 初始：检索 + 标定先验
        if self.state["retrieval"] is None:
            self.state["retrieval"] = self.fsrm.retrieve_episode(obs)
            self.state["calib"] = self.savl.init_calibration(obs)

        # 2) 感知：头部双目粗定位；腕部按需精测
        scene = self.savl.locate(obs, self.state["calib"],
                                 retrieval=self.state["retrieval"])
        # 3) 风险：ARO 接触/滑移/阻塞/故障
        risk = self.aro.update(obs, self.state["last_chunk"])
        # 4) 阶段：规则 + 检索 + ARO + 视觉
        self.state["phase"] = self.sac.update_phase(
            obs, scene, risk, self.state["phase"], self.state["retrieval"])
        # 5) 基座动作
        base_chunk = self.base.act(obs)
        # 6) copilot 动作（仅在 precision window 生成）
        copilot_chunk = None
        if self.sac.in_precision_window(self.state["phase"]):
            copilot_chunk = self.savl.servo_chunk(
                obs, scene, self.state["phase"], horizon=len(base_chunk))
        # 7) 共享权限
        alpha = self.sac.authority(obs, scene, risk, base_chunk, copilot_chunk)
        if copilot_chunk is None:
            alpha = 0.0
        chunk = self.sac.blend(base_chunk, copilot_chunk, alpha)
        # 8) 治理/安全
        chunk = self.aqg.govern(chunk, obs, base_chunk, alpha)
        # 9) 推进阶段 + 缓存
        self.sac.advance(obs, scene, risk, chunk, self.state)
        self.state["last_chunk"] = chunk
        self.state["alpha"] = alpha
        return self.format_action(chunk, self.token)
```

## 6. FSRM：Few-Shot Retrieval Memory

### 6.1 离线索引

对每个 episode：

- 任务名/语言指令、episode id、帧号；
- 阶段标签：由夹爪开合事件、EE 轨迹、ARO 规则自动生成（approach/grasp/lift/transport/insert/pour/place/fold/verify）；
- 关键帧：每 5–10 帧采样头部/腕部图像，DINOv2/CLIP 嵌入；
- 物体中心裁剪：用开放词汇分割或颜色/几何先验得到目标裁剪，存嵌入与掩码；
- EE 轨迹：base 系与物体系（若能用 SAVL 估计物体位姿）；夹爪开度；
- 成功/失败标签：数据集 episode 默认成功；失败样本可从动作偏差/人工抽检补充。

索引：FAISS/FAISS-GPU；按任务/阶段分桶，避免跨任务噪声。

### 6.2 在线检索

```text
query = [lang_emb, head_emb, wrist_emb, state_emb, phase_onehot]
candidates = filter(index, task=current_task, phase=current_phase ± 1)
topk = FAISS(query, candidates, k=5)
rerank by 3D object layout similarity (if SAVL available) + phase alignment
```

- 任务名可从 `observation.language` 编译（I-21 的 USC 轻量版）或从检索的最近任务分布推断。
- 阶段未知时，先检索任务级片段，再用片段阶段分布估计当前阶段。
- 检索失败/低分时，退回无检索的基座 + SAVL。

### 6.3 三种用法

1. **少样本分割/抓取点**：
   - 把检索片段的物体掩码/框作为 SAM 3/PerSAM 的提示；或用 5-shot 检测器；
   - 对未见物体，检索“形状/功能相似”的物体，而不是只匹配颜色/纹理；
   - 输出目标掩码 + 抓取点候选，交给 SAVL 做 3D 提升。
2. **轨迹先验 / 视觉 trace**：
   - 若当前物体 3D 位姿可得：把检索 EE 轨迹从 demo 物体系变换到当前物体系；
   - 若只有 2D：用检索关键点到当前图像的单应/相似变换 warp 轨迹，渲染成 trace 叠加在观测上（PEEK/GT-VLA 风格），或直接作为 copilot 的 waypoint；
   - 轨迹只作为先验，仍由视觉伺服闭环修正。
3. **阶段/成功验证**：
   - 比较当前图像/状态与检索片段的阶段关键帧，估计进度；
   - 若当前状态匹配检索中的“完成”状态，推进阶段；匹配“失败/滑移”状态，触发重试；
   - 与 ARO 夹爪/接触证据融合，避免仅凭视觉误判。

### 6.4 训练-free 与可选 ICL

- P0 不训练检索器/策略；用现成 DINOv2/CLIP + FAISS + 规则。
- 若基座支持 in-context conditioning（RICL/VICTR/RA-VLA 类），可把 top-k 片段作为额外上下文；但这不是 P0 的前置条件。
- 检索索引与基座解耦，换基座不需要重建索引。

## 7. 与 I-21 的继承与修剪

| 编号 | 第 1 轮状态 | 第 2 轮处理 | 理由 |
|---|---|---|---|
| I-20 GMP-Map | 归档 | 继续归档 | 依赖深度/可重构形态/音频，接口不可行 |
| I-21-P0 ARO + AQG | 主推 | **保留但降级为风险传感器** | 残差弱、易被 PD/滤波/重力混淆；不再单独决定恢复 |
| I-21-P1 MPP 材质档位 | 后续叠加 | **保留为 copilot 参数** | 材质分类不单独训练大模型；只调速度/保持/接近距离 |
| I-21-P2 USC 子任务编译 | 后续叠加 | **简化** | 9B 编排器太慢；改为轻量阶段检测 + FSRM 阶段检索 |
| I-22-P0 SAVL | 新增 | **主推** | 双目 + 运动学 + 标定使米制 3D 可行 |
| I-22-P1 SAC | 新增 | **主推** | 无人评测下的共享控制；补接触/精度 |
| I-22-P2 FSRM | 新增 | **P1** | 少样本/未见物体/背景/阶段验证 |
| I-22-P3 在线自校准 | 新增 | **P1/P2** | 防相机/FOV 漂移；SAVL 的防守模块 |

## 8. 接口工程

### 8.1 metadata 示例

```python
metadata = {
    "control_space": "ee",  # 若基座只支持 joint，则用 joint + FK/IK 包装
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high": [0],
        "observation.images.cam_right_high": [0],
        "observation.images.cam_left_wrist": [-2, 0],
        "observation.images.cam_right_wrist": [-2, 0],
        "observation.state.left_arm": [-4, -2, 0],
        "observation.state.right_arm": [-4, -2, 0],
        "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
        "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
        "observation.state.left_gripper": [-4, -2, 0],
        "observation.state.right_gripper": [-4, -2, 0],
        "observation.state.lower_body": [-2, 0],
    },
    "image_resize": {
        "observation.images.cam_left_high": [480, 640],
        "observation.images.cam_right_high": [480, 640],
        "observation.images.cam_left_wrist": [240, 320],
        "observation.images.cam_right_wrist": [240, 320],
    },
    "action_chunk_size": 8,
    "token": os.environ["UNIBOT_SUBMISSION_TOKEN"],
}
```

- 头部保持 480×640 以保留立体视差；腕部 240×320 降带宽；若基座需要更高腕部分辨率，再调整。
- 历史帧 `[-2,0]` 用于光流/跟踪；状态 `[-4,-2,0]` 用于 ARO/速度；不要请求无关键。
- `action_chunk_size=8` 是反馈频率与基座训练配置的折中；若基座必须 32，可声明 8/16 并缓存剩余动作。

### 8.2 多端口与延迟

- 每个端口一个 `AnchorCopilot` 实例，状态完全隔离；SAVL/FSRM 的模型权重只读共享，索引只读共享；每端口有独立缓存/锁。
- 异步：基座推理与 SAVL 感知可并行；`get_action` 等待两者完成；若感知超时，直接用基座动作（α=0）。
- 延迟预算：基座 0.8–1.0 s；SAVL 50–100 ms（分割/立体每 2–4 次调用跑一次，跟踪每帧）；FSRM 10–20 ms；SAC <5 ms；总 <1.2 s。
- 8 端口压测：P95 延迟、错误率、状态串扰；每端口独立健康检查；失败端口回退基座并记录。

### 8.3 安全与合规

- 动作范围/速度/加速度限幅；关节限位；自碰撞检查（已知 URDF）；夹爪范围 `[0, 5.5]`。
- 所有 copilot 动作必须在信任域内；低置信度/高风险回退基座。
- 不按任务切换模型；检索索引是数据，不是任务模型；copilot 是任务无关控制器。
- 若“单模型”被严格解释，准备把感知/检索模块蒸馏/冻结为策略内部组件，或只保留 SAVL+SAC 的轻量版本。

## 9. 实验设计

### 9.1 阶段

**E0 离线（1–2 周）**

1. **立体标定验证**：用数据集 `head_stereo_left/right` + 默认 G1 标定；在夹爪可见的帧上，用已知 `left_ee_pose_gripper_base` 作为 3D 真值，三角化夹爪 2D 关键点，比较误差；同时测 `ray_gap_mm`。若误差 >5 cm，检查整流/外参/时间同步。
2. **SAVL 定位**：每任务抽 20–50 帧，人工标目标点或用“夹爪闭合帧的 TCP 位置”作为伪真值；测头部 3D 误差、腕部双位置误差；目标头部 ≤2 cm、腕部 ≤5 mm。
3. **FSRM**：建索引；测 retrieval recall@5（任务/阶段）、阶段分类准确率、少样本分割 IoU（留出物体）。
4. **阶段检测**：用夹爪事件/ARO/检索融合，测阶段推进准确率；与 TabTabTab 的 90% 目标对齐。
5. **离线回放**：用数据集动作回放检查 SAVL 跟踪/标定稳定性；不能声称闭环增益，只做感知/阶段验证。

**E1 仿真/本地（2–3 周）**

- 用 `unitree_sim_isaaclab` 的 G1-D/G1 29-DoF + Dex1 任务做 pick/place/stack；用任务创建工具搭插入/倾倒/折叠的简化场景（或至少插入/放置）。
- 对比：基座、基座+SAVL（只给观测叠加/目标点）、基座+SAC、Full；测成功率、时间、干预率、抖动。
- 仿真只做相对比较；TabTabTab 已证明仿真数据/分数不迁移，不能把仿真成功率当官方预期。

**E2 真机/官方（3–4 周）**

- 先用不计分单任务调试通道，选 5 个代表任务：`PlugInEthernet` 或 `PlugCharger`（插入）、`StackBowls` 或 `ArrangePlates`（易碎放置）、`FoldTowel` 或 `ZipUp`（折叠）、`SyringeWaterTransfer` 或 `PourOutMedicine`（倾倒）、`ColorArrangement` 或 `HangCup`（抓放）。
- 每个任务配对比较：基座 vs 基座+SAVL+SAC；20–50 episodes/配置；记录干预率/误干预/时间/失败类别。
- 通过后再做完整 32 任务计分评测；如时段允许，重复两轮估计噪声。

### 9.2 指标

| 层次 | 指标 | 目标/判据 |
|---|---|---|
| 主要 | 32 任务平均成功率、步骤分 | 相对同基座 +3–5pp；不押注 <3pp 的单次波动 |
| 分任务 | 插入、倾倒、易碎、折叠、简单抓放 | 至少两类 +5pp；简单组非劣 |
| SAVL | 头部 3D 误差、腕部误差、`ray_gap_mm` | 头部中位数 ≤2 cm；腕部 ≤5 mm |
| SAC | 干预率、误干预率、恢复成功率、耗时 | 误干预 <10%；耗时增加 ≤10% |
| FSRM | recall@5、阶段准确率、少样本 IoU | recall@5 ≥80%；阶段 ≥90%；IoU ≥0.7 |
| 视角鲁棒 | 改变 FOV/位置后的成功率下降 | SAVL+SAC ≤10pp；基座 ≥25pp |
| 系统 | P50/P95 延迟、8 端口稳定性、动作合法性 | P95 <1.5 s；无越界/缺键/串状态 |

### 9.3 消融

- `B`：同基座、整任务 prompt、无 AnchorCopilot。
- `B+SAVL`：只加 3D 定位/观测叠加，不改动作（诊断感知价值）。
- `B+FSRM`：只加检索上下文/阶段，不改动作。
- `B+SAC`：加 copilot + 权限，不加检索。
- `B+ARO/AQG`：I-21 的残差/平滑。
- `Full`：SAVL+FSRM+SAC+ARO/AQG。
- `Oracle-3D`：人工给目标 3D 点，诊断 SAVL 上限。
- `Oracle-phase`：人工给阶段，诊断阶段检测上限。

### 9.4 样本量与噪声

- TabTabTab 报告同场景约 17% 结果翻转；100 episodes/策略只能可信分辨约 12pp，400 episodes 约 6pp。
- 官方 32×10=320 episodes/策略；若基线 30%，二项标准误约 2.6pp，两策略差值约 3.7pp；<3pp 不能当可靠结论。
- 对策：离线/本地大样本筛选；真机同任务配对、同 session/相邻 session；bootstrap 置信区间；按任务分层；不针对排行榜 0.1pp 调参。

### 9.5 止损/继续判据

- 头部 3D 误差 >5 cm 且腕部兜底 >1 cm → SAVL 降级为 2D 关键点伺服；若仍无增益，关闭 SAVL。
- SAC 在简单抓放上退化 >2pp 或误干预 >15% → 降低 `α_max`、只保留插入/倾倒/折叠；仍无效则关闭 SAC。
- FSRM 检索召回高但端到端无增益 → 只保留阶段/验证；不继续投入检索分割。
- 视角扰动实验无优势 → 说明瓶颈不在视觉锚定；转向基座/数据问题，不硬推 SAVL。
- 延迟 >1.5 s 或 8 端口不稳定 → 降低感知频率/分辨率；仍不行则只在单任务调试使用。

## 10. 资源与时间

| 资源 | 估算 | 说明 |
|---|---|---|
| 数据集 | 32 repo，约 811 GB，33,276 episodes，18.28M 帧 | 状态/动作 parquet 远小于视频；视频按需解码 |
| 存储/ETL | 1–1.5 TB 本地盘；CPU 预处理 2–3 天 | 建检索索引/关键帧/阶段标签 |
| SAVL | 1× L40S/A100；CPU 也可跑 SGBM | 分割/立体可每 2–4 次调用跑一次；跟踪每帧 |
| FSRM | 1× GPU 做 DINOv2/CLIP 嵌入；FAISS 索引 | 离线一次；在线检索 CPU/GPU 均可 |
| 基座 | 复用开源权重；若重训 FLUX 32 任务，参考 8×H100 约 21 天、约 $6,700 spot | 本方案不要求重训基座 |
| 服务 | 参考 TabTabTab：8 机器人约 24×H20（每台策略 2 + 编排 1）；本方案用几何 copilot 替代 9B 编排器，可省 8 张 | 需按基座单独估算显存/并发 |
| 真机/评测 | 本地 G1 或官方单任务调试时段；建议 2 轮 | 差旅/远程监控/日志回传 |
| 人员/周期 | 2–3 人，约 10–12 周（E0 2 周 + E1 3 周 + E2 4 周 + 分析/复现 2–3 周） | 不含基座从零预训练 |

## 11. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| 评测端双目未同步/未整流 | 3D 定位失败 | 先用数据集验证；用标定文件做 rectify；用腕部双位置兜底；仍失败则 2D 伺服 |
| 默认标定与评测机不匹配 | 3D 系统偏差 | 在线自校准（机器人自身/腕部多视角）；用 `ray_gap_mm`/重投影误差监控；必要时只用腕部 |
| 透明/反光物体立体失败 | 抓取/插入失败 | 腕部近距多视角；深度边缘；检索样本；低置信回退基座 |
| 分割错误/未见物体 | 抓错/放错 | 开放词汇 + 少样本检索；多帧投票；3D 一致性检查；基座兜底 |
| 视觉伺服振荡/遮挡 | 动作不稳 | 增益限幅；腕部 outpainting/多位置；AQG 平滑；信任域 |
| SAC 与基座冲突 | 成功率下降 | α 上限/平滑/信任域；默认基座；只在 precision window 接管；按任务回滚 |
| FSRM 检索错阶段/物体 | 错误先验 | 任务/阶段过滤；3D 布局重排；低分回退；只做验证不直接控制 |
| 延迟/8 端口并发 | 超时/串状态 | 感知降频/缓存；异步；每端口隔离；P95 压测；失败回退基座 |
| 单模型规则解释 | 合规风险 | 一个 policy 类；不按任务切模型；模块化但统一提交；报名前确认 |
| 评测噪声（17% flip） | 误判增益 | 大样本/配对/重复；bootstrap CI；不追小波动 |
| 基座许可/显存 | 无法部署 | 优先开放权重；轻量外挂；按 8 机器人预算压测 |

## 12. 持续迭代创新点清单

| 编号 | 状态 | 创新点 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|---|---|---|
| I-20 | 归档 | GMP-Map（深度语义几何 + 可重构形态 MPC + 情感语音） | 引入 3D/形态/韵律 | 依赖 API 不提供的深度、音频、硬件改造 | 低 | 深度相机、可换机构、音频、力矩接口 | 不投入 | 接口不存在 |
| I-21-P0 | 保留/降级 | ARO + AQG：作动残差风险 + 动作治理 | API 无力/触觉；抖动/故障真实 | 不用电流/力；用位置残差做风险代理 | 高 | 数据/1 GPU/真机 | 特征→弱标签→规则/小模型→风险输入 | 残差弱/误触发 |
| I-21-P1 | 保留/低优先 | MPP：材质条件执行档位 | 材质影响抓取/放置 | 不依赖触觉；只调位置/速度/保持 | 中高 | VLM 弱标注/真机 | 任务材质表→档位→消融 | 误判/过度干预 |
| I-21-P2 | 简化 | USC：语令→子任务/阶段 | 32 任务指令稀释 | 去掉 9B 每 0.5s 编排；轻量阶段检测 | 高 | 32 任务脚本/小模型 | 脚本→阶段标签→规则/检索 | 阶段误判 |
| **I-22-P0** | **本轮主推** | **SAVL：头部双目 + 腕部多视角 + 在线自校准** | API 无深度通道，但有双目/标定/运动学 | 不用深度传感器；米制 3D + 多尺度 | 高（需验证同步/标定） | 数据/1 GPU/标定文件/真机 | 标定验证→3D 定位→腕部精测→在线修正 | 标定/透明物体 |
| **I-22-P1** | **本轮主推** | **SAC：有界权限共享控制** | 无人评测；基座缺接触/精度 | 算法 copilot 替代人类；阶段/不确定性/风险仲裁 | 高 | 基座/URDF/真机 | 阶段检测→伺服→α 仲裁→信任域→A/B | 与基座冲突 |
| **I-22-P2** | **P1** | **FSRM：33k 演示少样本检索记忆** | 未见物体/背景/阶段完成 | 训练-free；检索用于分割/轨迹/验证 | 高 | 数据/1 GPU/FAISS | 索引→检索→少样本分割→轨迹 warp→阶段验证 | 检索错配 |
| **I-22-P3** | **P1/P2** | **在线相机/手眼自校准** | 相机/FOV 漂移；TabTabTab 真实痛点 | 用机器人自身/腕部多视角，不需标定板 | 中高 | 标定/URDF/真机 | 头部 PnP→腕部 AX=XB→不确定度→回退 | 退化/计算量 |
| I-22-P4 | 观察 | WAM 预测验证器（未来） | 世界模型可预测滑移/碰撞 | 与几何 copilot 互补 | 中 | 视频模型/GPU | 先不做；等 P0/P1 稳定 | 太重/延迟 |

## 13. 来源与检索记录（均为 2026-12-19 访问）

| 来源 | URL | 用途 |
|---|---|---|
| 官方挑战页 | https://unibot.unitree.com/challenges.html | 32 任务、32000 演示、169h |
| 官方排行榜 | https://unibot.unitree.com/leaderboard.html | 前八名成功率/步骤分 |
| 官方运行记录 | https://unibot.unitree.com/runs.html | 部分任务成绩样例 |
| 参赛手册（英文，Feishu） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 单模型、10 泛化场景、远程 API；本轮未直接抓取全文，沿用第 1 轮摘要，报名前复核 |
| 提交模板 README | https://github.com/unitreerobotics/unibot_submission | 接口、观测/动作键、端口/并发 |
| HF 数据集集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 repo、episodes 数 |
| 数据集 README（HangCup） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md | 双目/腕部视频、状态/动作、Dex1 5.5→0.0 |
| 数据集事实页 | https://kineticblocks.com/open-data/unitree-unibot-v1-challenge | 33,276 episodes、811GB、18.28M 帧 |
| TabTabTab 复盘 | https://tabtabtab.ai/blog/unibot-challenge | 相机漂移、阶段完成、抖动、夹爪故障、1s 调用、24×H20、17% flip |
| TabTabTab 代理全文 | https://r.jina.ai/https://tabtabtab.ai/blog/unibot-challenge | 正文读取 |
| UNICALIB | https://github.com/unitreerobotics/uni_calib | 头部双目/腕部/手眼标定 |
| Unitree Sim IsaacLab 标定 | https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md | 标定文件字段、默认 G1 文件 |
| Unitree Sim IsaacLab agent | https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/HEAD/doc/launcher/agent.md | `locate_point`、头部 1–2cm@0.5m、腕部双位置 |
| Unitree RobotSkills 图像客户端 | https://github.com/unitreerobotics/unitree_robotskills | 头部双目拆成 `cam_left_high`/`cam_right_high` |
| Unitree IL LeRobot 常量 | https://github.com/unitreerobotics/unitree_IL_lerobot/blob/main/unitree_lerobot/utils/constants.py | 相机键映射 |
| SAPS | https://arxiv.org/abs/2606.15568 | 人类+VLA 动作层混合 |
| Assistron | https://arxiv.org/abs/2606.23147 | VLA + 人类接触阶段介入 |
| DC-HIL + VRA | https://arxiv.org/abs/2612.05206 | 冻结 VLA + 残差 RL + 人类干预 |
| HandITL | https://arxiv.org/abs/2605.15157 | 人类纠正与策略平滑混合 |
| Capability-aware arbitration | https://arxiv.org/abs/2609.25369 | 动作分散度估计 VLA 能力 |
| PEEK | https://arxiv.org/abs/2509.18282 | VLM 路径/掩码 |
| GT-VLA | https://arxiv.org/abs/2609.31904 | 2D trace 条件 VLA |
| CLAP | https://arxiv.org/abs/2509.23575 | 语言对齐 3D keypoint |
| DexKP-VLA | https://doi.org/10.1109/iros61738.2026.11777509 | 零样本灵巧抓取 keypoint |
| SVM | https://arxiv.org/abs/2502.13964 | 视觉基础模型 + 视觉伺服 |
| ActiveAlign | https://arxiv.org/abs/2610.36859 | G1 主动 eye-to-hand 标定 |
| SyncHeC | https://arxiv.org/abs/2611.02999 | 时空手眼标定/延迟补偿 |
| ARISE | https://arxiv.org/abs/2612.24235 | VLM + `locate_point` 轨迹排练 |
| RA-VLA | https://proceedings.mlr.press/v306/jang26c.html | 检索增强 VLA 测试时适应 |
| Retrieval-VLA | https://openaccess.thecvf.com/content/CVPR2026F/papers/Zhang_Retrieval-VLA_Training-Free_In-Context_Adaptation_for_Vision-Language-Action_Models_CVPRF_2026_paper.pdf | 训练-free 检索 |
| RAGu | https://www.engineering.upenn.edu/~dineshj/publication/kim-2026-ragu/kim-2026-ragu.pdf | 跨域检索 + 几何校准 |
| VICTR | https://arxiv.org/abs/2611.08698 | 进度检索 |
| ICI-VLA | https://arxiv.org/abs/2609.07581 | 少样本 in-context |
| RoboTTT | https://arxiv.org/abs/2607.15275 | 测试时训练/长上下文 |
| TTA-VLA | https://doi.org/10.1109/lra.2026.3754354 | 视觉扰动测试时适应 |
| PDF | https://openaccess.thecvf.com/content/CVPR2026/papers/Zang_Test-Time_Perturbation_Tuning_with_Delayed_Feedback_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf | 测试时扰动/延迟反馈 |

> 注：排行榜、规则和外部博客可能更新；论文/技术报告的数字属于各自基准口径，不能直接当作 UniBot 成绩。Feishu 手册本轮未直接读取全文，相关规则以报名时官方最终文档为准。

## 14. 一句话押注

**最值得押注 I-22 AnchorCopilot：用头部双目 + 腕部多视角 + 已知运动学做免深度传感器的米制视觉锚定，用有界权限的共享控制让几何 copilot 只在接触/插入/倾倒/折叠等基座最脆弱的窗口接管，再用少样本检索把 33k 演示变成测试时的记忆；先证明立体定位与权限仲裁，再谈全任务。**
<!-- ARTIFACT:END -->