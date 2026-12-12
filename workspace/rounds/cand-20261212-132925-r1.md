# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U11 轮产物区：UniBot 参赛创新点清单 v11

## 0. 方案概览 v11

### 名称：**PROGRESS-UNIBOT v11 · W11 FLEET-POINT**

主干不变：UnifoLM-VLA-Base 底座（F67/F90）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1/W2/W3 + U6 纵轴三件套 + U7 内容层（W7/T2/SPEC-EXEC）+ U8 LIVE-ADAPT + U9 CERT-GRASP + U10 ACCORD。杠杆由十六升为**十七**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 / L8' | W1 FLEET-SERVE / W2 底盘纪律 | **L8 改称 L8' FLEET-SERVE-N** | 一份权重服务 N 路并发 + 端口池 + 批不变（X6） |
| L9 | W4 TWIN-LOOP v2 | 继承 | 三层孪生 + 生成档（P2） |
| L10 | W5 SPEC-EXEC v2.2 | 继承 | 窗口投机 + 期望验证 |
| L11 | W6 TOOL-API | 继承 | chunk 下发前过 G2 证书 |
| L12 | W7 OBJECT-BRIDGE | **微升级** | + official_score_steps（U10）+ 抓取先验表（X5） |
| L13 | T2 两阶段迁移课程 | 继承 | DiverseManip → 32 任务 |
| L14 | W8 LIVE-ADAPT | **微升级** | A2 快照兼作回放状态序列化；A3 先验臂由账本胜出层播种 |
| L15 | W9 CERT-GRASP | **微升级** | G1 增"抓取证书"判定项（X5） |
| L16 | W10 ACCORD | 继承（+前置门） | X1 DCA 准入新增 E-U11.1 批不变门 |
| **L17** | **W11 FLEET-POINT（多机评测 × 云端协同 × 抓取规划）** | **新增** | X4 点 DAG 期望分规划 + X5 抓取先验/证书 + X6 批不变机群服务 + X7 机群 K-shot |

**优先级**：①问组委会 N 与端口细则（解 0 分风险，P0）；②32×info.json → 点 DAG schema（P0，分钟级）；③X6 服务端骨架 + E-U11.1 批不变门（P0，决定共享 vs 独立进程路线）；④8 任务 parquet 抽取 + 夹爪事件检测（P0，X5 地基）；⑤点-事件自动对齐器（P1）；⑥观测契约预算实验（P1）；⑦E-U11.3 步骤分校准（P0，赛后首场即做）。U9/U10 结转项优先级不变（e_t(v) 标定 P0、G2 P0、G1 P1、M1 v2 P1）。

**本轮方向纠偏**：多机评测 = 协议事实（N 路并发、随机顺序、端口数恰等于 N）；云端协同 = 服务层/知识层的工程（不是分布式训练、不是多智能体）；抓取规划 = 零标注检索式抓取先验 + 抓取证书（不是训练抓取网络、不是 MoveIt）。

---

## 1. 事实卡 v11

### 1.1 本轮新核实（F78-F93，检索日期 2026-12-12）

| # | 事实 | 来源（均于 2026-12-12 检索） |
|---|---|---|
| **F78** | 官网愿景 01 = "构建高质量真机数据与**多机评测集群**"（四大支柱之一） | https://unibot.unitree.com/index.html |
| **F79** | 评测在 **N 台真机上按随机顺序**进行（N 由组委会另行公布）；提交方须暴露**从 8765 起的 N 个连续端口**，端口数须**恰等于 N**，每端口独立完成整段交互；两条路线：每端口独立进程（N 份权重）/ 共享模型后端 + N 轻量端点分发（须处理并发、避免互相阻塞与时延膨胀，各端口 reset 与历史状态互不共享） | https://github.com/unitreerobotics/unibot_submission （README.md；仓库仅 2 次提交：2026-06-26 首次、2026-08-21 "version 2, support observation-based frame-skipping stacking, image scaling at the test end"） |
| **F80** | 组委会"可能结合评测期间收集的各类交互数据，包括**每步响应时延及其波动**、以及**返回动作的统计规律性**来评估结果可信度，这些指标可能与公布结果一并展示" | 同上 README §6 |
| **F81** | 传输层：websocket + msgpack；**compression=None**；相机 JPEG（q=95, subsampling=0/4:4:4）逐帧编码，其余 ndarray 原始字节无损；每连接一个 Packer；服务端先发 metadata；handler 异常回传 traceback 文本帧并以 INTERNAL_ERROR 关闭；`/healthz` 返回 200 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py |
| **F82** | 校验端：动作键随 control_space 二选一（joint：双臂 7+7 + 夹爪 1+1 + `action.pivot` 7 + meta.token；ee：双臂 base 帧 EE 6+6 + 同上）；动作须 np.ndarray / shape=(chunk,dim) / dtype=float32；token 用 hmac.compare_digest；obs 偏移须 ≤0 且严格递增，language 须恰为 [0]；image_resize 键须同时在 obs_delta_indices 内 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py |
| **F83** | 观测目录：4 路相机（cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist）原生 480×640×3 uint8；双臂 7 关节、EE 6 维（base 帧）、夹爪 1 维、下身 15 维、language 字符串；**无速度/力/力矩/限位/外参** | 同上 README §2 |
| **F84** | 权威任务清单：challenges.html 内联 JS `TASKS` 数组给出 32 个 slug（顺序 = T01…T32），各 info.json 的 `task_id` 与数组下标严格一致（T01 hang_the_cup … T32 syring_water）；任务集注释 "New 32-task set (June 2026)"，资产版本 ASSET_VERSION=2026-07 | https://unibot.unitree.com/challenges.html |
| **F85** | 32 任务统计（逐份 info.json 实测）：难度 Easy 12 / Medium 12 / Hard 8；得分点个数 2/3/4/5 = 11/14/5/2（合计 **94 点**，均值 2.94）；分值向量仅四种：(50,50)×11、(30,30,40)×14、(25,25,25,25)×5、(20,20,20,20,20)×2；**末点在 32/32 任务中为最高或并列最高**；`unseen_object_3` 缺失者恰为 T09/T15/T16/T19/T29；`human_1_note`/`human_4_note` 在 32/32 齐备 | https://unibot.unitree.com/tasks_v2/<slug>/info.json （32 份） |
| **F86** | 得分点为**可验证几何谓词**，大量含双手/前置：T05「夹住网口再夹住网线」单点 50 分含双手；T10/T26 三点 = 抓 A(30)+抓 B(30)+合体(40)；T17 五点 = 摆正(20)+放入文具1/2/3(20×3)+盖上(20)；T09 四点 = 收纳 2 件(25)+全部收纳(25)+盖盖(25)+上锁(25)；T12 抓锁/拧钥匙/拨铁环；T14 拧盖/倒药；T30 拔所有工字钉入盒 + 标签纸放回；T11 挑出电池（**不夹带积木**） | 同上 |
| **F87** | 数据集 = LeRobot v3.0，32 个 per-task 集合（各约 1.0k eps），AV1、480×640×3、**30 fps**。实测 8 任务抽样 7,224 eps / 4,529,807 帧，均值 627 帧 ≈ **20.9 s/ep**，外推 32 任务 ≈ **168 机器人小时 ≈ 官网 169 h** ⇒ 官网 169 h 为机器人时间（单流）口径；但**任务时长差 6 倍**：HangCup 186 帧/6.2 s ↔ ToolboxStorage 1127 帧/37.6 s | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_*/meta/info.json |
| **F88** | episode 元数据列 = episode_index/tasks/length/…/task_id，**无 tags 列** ⇒ 无 human 子集标签，扰动 episode 无显式标注（否证旧设想） | .../G1_Dex1_HangCup/resolve/main/meta/episodes/chunk-000/file-000.parquet（1043 行） |
| **F89** | 数据集特征是 API 的**有损超集**：含 ee_pose_gripper_torso(6)、state_torso(6)、state_d435(6)、left/right_leg(6)、waist_state_joint(3)、`recomputed_ee_valid`(1)、action.pivot(7)、gripper_controls(4)（Dex1 三指）、base_command(4)；API 只暴露 base 帧 EE 6 + 双臂 7×2 + 夹爪 1×2 + pivot 7 + language + 4 路相机 | .../G1_Dex1_HangCup/README.md 与 meta/info.json |
| **F90** | 官方模型栈 8 个：VLA-Base（Qwen2.5-VL + 扩散头：action_dim 7、state_dim 7、action_horizon 16、future_action_window 15、num_inference_timesteps 4、repeated_diffusion_steps 8、image 224²、seed 42）；VLA-Libero；VLM-Base；ER-1-4B（Qwen3-VL-4B，5M+ ER 样本）；ER-Flow（Qwen3-VL-8B，hidden 2560，robot_state_dim 120，= ER-1 + 动态区域世界模型（光流→VQ-VAE mask token）+ RVQ 离散动作）；WLA-1.0-Base（DiT-L，action_dim 54、horizon 30、state_dim 0 + robot_state_projector(input 120)、embodiment unitree、max_delay 10；官网称 6B / 2500 h / 64 任务 / 单模型驱动全部 / 二指夹爪与多款五指手）；WMA-0-Base/Dual（世界模型，下载 0） | https://huggingface.co/api/models?author=unitreerobotics ；https://unigen-x.github.io/unifolm-wla.github.io/ |
| **F91** | 排行榜/运行记录复验：两页仍"即将发布 / Coming Soon"，**无任何公开头部方案分数**；本环境下 DuckDuckGo / Bing 检索该赛事中英文关键词均无结果 ⇒ **提示词中的"榜首 <30%"无可核实来源，不可引用** | https://unibot.unitree.com/leaderboard.html 、 https://unibot.unitree.com/runs.html |
| **F92** | 官网愿景四条：01 高质量真机数据与多机评测集群；02 跨任务/跨物品/抗干扰泛化；03 人形泛化操作评测体系；04 落地 | https://unibot.unitree.com/index.html |
| **F93** | 参赛七步：注册→登录→提交模型→申请测试时段→本地部署为 obs→action API→自动连接真机测试→成功率与步骤分自动计算并实时上榜 | https://unibot.unitree.com/challenges.html |

### 1.2 继承与修正

F1-F77 全部继承。本轮**修正**三处：①19 s/episode 口径成立，但补任务级分布（6.2–37.6 s，均值 20.9 s）与"每 episode 78 次 get_action"的调度含义；②"步骤分"收敛为可检验假设 H-step（= 已达成得分点分值和 / 100），备选 H-alt（步骤效率分），校准见 E-U11.3；③U9-C4 确定性契约新增**批不变性**前提（B34），U10-X1 准入新增 E-U11.1 门。H-2 升 **v11**：B34-B38 新增，其余继承。

---

## 2. 本轮案头核验与算术（E-U11.0，离线可复算）

**2.1 任务点级结构全表（32/32，源自 32 份 info.json）**

| 得分点数 | 任务数 | 分值向量 | 任务（ID slug） |
|---|---|---|---|
| 2 点 | 11 | 50+50 | T01 hang_the_cup, T02 fruit_basket_collection, T03 pack_the_doll, T05 disconnect_ethernet, T08 organize_bookshelf, T14 open_pill_bottle, T19 zip_up, T23 store_racket, T24 sort_food_conveyor, T30 remove_pinned_note, T32 syring_water |
| 3 点 | 14 | 30+30+40 | T04 sort_fruit, T06 color_arrangement, T07 place_photo_frames, T10 plug_charger, T11 pick_out_battery, T12 unlock, T13 organize_test_cube, T20 paper_cup_stacking, T21 clear_plates, T25 stack_cups, T26 plug_in_ethernet, T27 stack_bowls_three, T29 pack_iphone, T31 pencil_case |
| 4 点 | 5 | 25×4 | T09 toolbox_storage, T15 organize_tools, T18 pack_bag, T22 spell_robot, T28 store_earphones |
| 5 点 | 2 | 20×5 | T16 fold_towel, T17 organize_stationery |

合计 94 点；末点权重 ≥ 其余所有点（32/32）；含"双手同一得分点"的任务至少 T05、T18（抓书包并拉过来 + 拉链）、T28（左右耳机分置）；含"禁止副作用"的点至少 T11（不夹带积木）、T03（装袋后摆正）；含"细腕旋转"的点至少 T12（拧钥匙/拨铁环）、T14（拧盖）、T30（拔钉）、T31/T19/T23（拉链）。

**2.2 真实时间尺度（8 任务实测，F87）**

| 任务 | eps | frames | 均帧长 | 秒/episode | get_action 次数(÷8) |
|---|---|---|---|---|---|
| G1_Dex1_HangCup | 1043 | 194,564 | 186.5 | 6.22 | 23 |
| G1_Dex1_ConveyorSorting | 1049 | 383,721 | 365.8 | 12.19 | 46 |
| G1_Dex1_PlugCharger | 1022 | 463,451 | 453.5 | 15.12 | 57 |
| G1_Dex1_SyringeWaterTransfer | 1034 | 474,353 | 458.8 | 15.29 | 57 |
| G1_Dex1_Unlock | 970 | 420,522 | 433.5 | 14.45 | 54 |
| G1_Dex1_OrganizeTools | 1032 | 774,261 | 750.3 | 25.01 | 94 |
| G1_Dex1_FoldTowel | 1053 | 814,363 | 773.4 | 25.78 | 97 |
| G1_Dex1_ToolboxStorage | 1064 | 1,199,136 | 1127.0 | 37.57 | **141** |
| **8 任务合计/均值** | 7224 | 4,529,807 | 627.0 | **20.90** | 78 |

外推 32 任务 ≈ 168 机器人小时（官网 169 h ✓），32k episodes ⇒ 20.9 s/ep。**结论**：预算必须按任务分桶（6.2–37.6 s，5.9×跨度），全局 19 s 口径仅作均值。

**2.3 机群容量算术**（控制 30 Hz、chunk 8 ⇒ 动作窗口 T_chunk = 8/30 = **266.7 ms**；τ_WP = 43.1 ms，U7）
单端口占空比 ρ = 43.1 / 266.7 = **16.1%**（与 U7 §6.1 一致）。同机 N 端口：ρ·N ≤ s（可用度裕度）。
N=1→16%、N=3→48%、N=6→97%、N=7→113%（溢出）。取 s=49%（U7 裕度口径）⇒ **单卡安全 N_max=3**；取 s=100% ⇒ 理论 N_max=6（需 E-U11.5 实测校准，含合批开销与 JPEG 解码 CPU）。
一整个评测时段墙钟 ≈ (32 任务 × r 重复 × 20.9 s) / N；r 未知（手册）。

**2.4 带宽算术**（F81：websocket 无压缩，相机 JPEG q95/4:4:4）
单 obs ≈ 4 路 × k 帧 × ~80 KB（480×640 q95 实测量级，待 E-U11.6 实测）⇒ k=1 ≈ 320 KB/obs；观测速率 = 控制率/chunk = 30/8 = 3.75 obs/s ⇒ **1.2 MB/s/机器人**（k=1）、4.8 MB/s（k=4）；N=3 ⇒ 3.6–14.4 MB/s 上行 + RTT。官方 v2 提交已支持"测试端跳帧叠帧与图像缩放"（F79 仓库提交信息）⇒ `image_resize` + 稀疏偏移（如 [-8,-4,0]）是廉价高杠杆位；VLA-Base 训练分辨率 224²（F90）⇒ 声明 224×320 左右几乎不损精度却降 2–4× 字节。

**2.5 接口信息损失表**（F89 → F83）

| 数据集有 | API 无 | 后果 |
|---|---|---|
| ee_pose_gripper_torso(6)、state_torso(6)、waist_state_joint(3) | — | 躯干/腰不可观测 ⇒ 腰相关姿态只能由 EE(base 帧) 与臂角间接推断 |
| state_d435(6)、外参 | — | 无相机外参 ⇒ 2D→3D 只能用 base 帧 EE + 物体尺寸先验做近似投影 |
| left/right_leg(6)、lower_body 细节 | 下身仅 15 维姿态 | 底盘策略只能读 lower_body |
| recomputed_ee_valid(1) | — | **EE 位姿可能无效且不可见** ⇒ 需自一致性检查：正运动学(双臂 7 关节) vs 给定 EE(base 帧) 位姿，偏差超阈即降级 |
| gripper_controls(4, Dex1 三指) | 夹爪 1 维 | Dex1 → 1 维开度的映射需标定（U2 已有常量纪律） |
| action.pivot(7) | action.pivot(7) ✓ | **唯一底盘通道** ⇒ 侧向取物任务（T24 右侧架、T11 绿色盒）必须靠 pivot 可达性规划 |

---

## 3. W11 FLEET-POINT 详设

### 3.1 定位与不变量

W11 是**执行地基 + 规划载荷**层：X6/X7 在服务与知识层，X4/X5 在规划与感知层。

- **I1（免训练）**：X4 期望分规划=算术；X5=检索统计；X6=调度工程；X7=账本算术。零梯度（协议排除法延续）。
- **I2（确定性）**：动作仅由 (port, episode, step, 冻结快照, 观测流) 决定；**批组成不得进入动作**（D7）。
- **I3（可退化）**：批不变门败 → 退到"每端口独立进程"部署（D2 谱系归纳）；点级判定不可靠 → 只加分不扣分、禁用止损；抓取先验失效 → 先验只作偏置不作硬约束。
- **I4（主干红线）**：不改 VLA 主干输入分布；X4/X5 只在动作选择层与观测预处理层介入。
- **I5（离线性优先）**：X5 的抓取表构建、X4 的点 DAG schema 构建全离线；在线新增仅 O(1) 事件与 O(1) 调度簿记。
- **I6（词典序安全）**：S_safe = {D 表、A_t 保护集、盾裕度 k、k≥2} 不入账本/重定价可动作集（D3 延续）；新增 **S_q = 点级判定不得改写已达成点的历史判定**（只增不减）。
- **I7（隔离优先）**：默认配置 **FLEET-KSHOT = off**，直到手册（F74）或组委会书面确认"跨端口共享知识"合规；所有端口间只读快照、episode 边界写回。
- **I8（单模型）**：策略层始终是一份权重服务全部 32 任务（通才赛道），多机只发生在服务/知识层。

### 3.2 符号定义

```text
机群与接口
  N          评测机器人台数（组委会另行公布，B35）
  ports      {8765 … 8765+N−1}，每端口一条连接 = 一路 episode
  ctx(p)     端口 p 的 episode 上下文（控制状态，端口内私有）
  T_chunk    动作窗口 = action_chunk_size / fps = 8/30 = 266.7 ms
  τ_infer    单次前向耗时（v3 ≈ 43.1 ms）
  ρ = τ_infer / T_chunk = 16.1%
  d(p,t)     端口 p 第 t 次请求的截止期（= 上一动作窗口结束时刻）

得分点结构（X4）
  task τ     任务；pts(τ) = {(id, text, w)}，来自 info.json.score_steps（94 点）
  dag(τ)     点级偏序：p ≺ q 表示 p 是 q 的前置（如 T10：抓插排 ≺ 抓插头 ≺ 插合）
  b_i        点 i 的信念 P(点 i 可达成 | 已有证据) ∈ [0,1]
  done(τ)    已判定达成的点集合
  r̂ = Σ_{i∈done} w_i / 100   （内部"官分"估计，X3 供给口径）
  V̂(λ) = λ·1[done = pts] + (1−λ)·r̂      （成功/步骤分两维，λ 未知 ⇒ 角点集）
  E(τ) = Σ_i w_i·b_i          （期望得分点分，规划目标）

抓取证据（X5）
  G[(τ, obj)] = {(pose_base(6), grip_width, approach_vec, frame_idx)}   离线抓取表
  ζ_t        抓取证书信号 ∈ {no_grasp, closing, acquired, lost}
  align(e)   演示事件 → 得分点的对齐器（夹爪闭合 + 物体位移拐点 + 弱监督文本）

服务与调度（X6）
  batch      定长槽位批（固定 B，padding 经掩码隔离）
  seed(r)    per-request 种子 = H(port, episode_id, step, obs_hash)
  lat(p)     端口 p 的请求时延序列；关注 p50/p95/p99 与抖动

知识账本（X7）
  L          先验层（跨端口只读快照）；C = 控制层（端口内私有）
  snap(p,τ)  端口 p 在 episode 开始时冻结的先验快照（L 的不可变视图）
```

### 3.3 X4 POINT-PLAN：得分点 DAG 与期望分规划

**动机**：排名 = 平均成功率 + 步骤分；而 94 个得分点是部分给分的点级结构，末点最重（F85）。当前谱系只优化"整任务成功"，等于放弃排名第二维。
**与现有方案的差异**：官方栈（VLA-0 / WLA-1.0 / ER-Flow）均为端到端动作生成，无显式点级状态、无点级重规划、无止损；本组件把官方 score_steps 变成可验证的偏序 DAG，并让"是否继续投入剩余点"成为一个**显式的期望分决策**。
**技术可行性**：高。点结构来自 32 份 info.json（分钟级）；点级判定谓词从点文本 + 几何事件中构造（X5 提供"抓取达成"信号，VIGIL 提供物体位移）；全部零训练。
**所需资源**：数据=32×info.json + 8 任务演示的动作/状态列；算力=离线 O(episode) + 在线 O(点数)；接口=不需改 API。
**落地步骤**：①点 DAG schema（P0）②点-事件自动对齐器（离线）③点级判定器 + 小样本人工标注校准 F1 ④期望分规划器（选点/止损）⑤接入 X5 证书与 U9 G1 盾。
**风险**：点级判定误判导致虚假止损（R56）；点之间并非全序（部分并行，如 T28 左右耳机）⇒ 用偏序而非全序；点-事件对齐错位。

```python
class PointPlan:                      # 在线；每个 episode 一份（端口私有）
    def __init__(self, task_id):
        self.dag = PointDag.load(task_id)          # 32 份 info.json → 点/权重/偏序
        self.b = {p.id: 0.5 for p in self.dag.points}   # 初始信念 = 家族先验（X2）
        self.done = set()
        self.evidence = []                          # 供 X1/X3 审计

    def update(self, ev):                           # ev: 点级事件（来自 X5/VIGIL）
        self.evidence.append(ev)
        p = self.dag.point_of(ev.kind, ev.obj)      # 事件 → 得分点映射
        if p is None: return
        # 贝叶斯式增量（p_hit/p_miss 由 E-U11.2 校准）
        self.b[p.id] = self.b[p.id]*(1-ev.p_miss) + ev.p_hit*(1-self.b[p.id])
        if ev.hit and self.b[p.id] >= self.tau_done:   # tau_done：保守阈值
            self.done.add(p.id)                      # S_q：只增不减

    def marginal(self, p):                         # 该点的期望边际收益
        w = self.dag[p].w
        need = self.dag.prereqs(p)
        ready = all(q in self.done for q in need)
        return 0.0 if not ready else w*self.b[p.id] - self.cost(p)

    def choose(self):                              # 期望分最大化 + 止损
        cand = [p for p in self.dag.points if p.id not in self.done]
        cand.sort(key=self.marginal, reverse=True)
        if not cand or self.marginal(cand[0]) <= 0:  # 止损：保已得分点
            return Act(fallback=self.safe_hold())    # 退路 = U10 已发布行为（D2）
        return Act(focus=cand[0].id)                 # 把点级意图交给 VLA/W5 条件化
```

### 3.4 X5 GRASP-PRIOR：零标注抓取先验与抓取证书

**动机**：11 个两点评分恰是"抓 + 放/插"；14 个三点评分是"抓 A + 抓 B + 合体"；T11 明确"不夹带积木"⇒ 抓取质量是点级得分的前置。谱系从未回答"抓住了吗"。
**与现有方案的差异**：官方栈无显式抓取模块；数据集虽含 EE 位姿与夹爪命令，却从未被用于抓取建模。本组件不训练任何抓取网络，而是（a）用"夹爪闭合事件"零标注抽取抓取位姿统计，（b）用几何 + 腕部视觉构造抓取证书，作为点级成功信号与 G1 盾的新判定项。
**技术可行性**：高。标签来自动作序列本身（gripper 命令跨阈值 + EE 速度骤降 + 腕部图像变化）；检索条件用 ER-1 类点预测输出的 2D 关键点（可用 VLM-Base/ER-1 已有能力，零训练）。
**所需资源**：数据=32×~1k eps 的 parquet（action/state 列，单任务约 100–160 MB，视频仅在需要时抽帧）；算力=离线 CPU 天级；接口=不需改 API。
**落地步骤**：①抽 8 任务 parquet（P0）②夹爪事件检测器 ③抓取位姿统计表 ④检索式先验（2D 关键点→base 帧抓取位姿）⑤证书判据 + 接入 X4/G1。
**风险**：演示内含失败/重试 ⇒ 抓取标签噪声（用"闭合后 EE 抬升且物体随动"过滤）；Dex1 手→1 维夹爪映射误差；未见物体上证书失效 ⇒ 证书只作**否决门**（阻止进入高风险动作），不作激进优化。

```python
class GraspPrior:                        # 离线建表 + 在线检索/证书
    def build(self, task, episodes):      # episodes: parquet(action.gripper, action.ee, state.ee)
        for e in episodes:
            for ev in self.grip_events(e):        # 夹爪跨阈值 ∧ |ΔEE| 骤降 ∧ (腕部帧变化可选)
                if not ev.lifted: continue         # 过滤"合拢但没抓起"
                self.table[(task, ev.obj_key)].append(
                    GraspSample(pose_base=ev.ee6, width=ev.grip, approach=ev.approach_vec))
        return self.table

    def propose(self, task, obj_key2d):           # 在线：检索式偏置（base 帧）
        k = self.table.nearest(task, obj_key2d, k=8)
        if not k: return None                     # 无先验 → 不介入（I3）
        return weighted_mean([(s.pose_base, s.width) for s in k])

    def certify(self, obs, prev):                 # 在线：抓取证书 ζ_t
        grasped = (prev.grip_open - obs.grip_open > self.dclose) and \
                  self.object_moved_with_gripper(obs, prev)
        return GraspSig("acquired" if grasped else "no_grasp")
```

### 3.5 X6 FLEET-SERVER：N 端口共享后端、批不变确定性、截止期调度、时延整形

**动机**：F79/F80 把"并发 N 路 + 延迟可见"变成协议事实与可信度指标；F81 给出传输层实现细节。
**与现有方案的差异**：官方参考实现是每端口一进程（最稳但 N 份权重）；README 的共享方案只提"不要互相阻塞"，**没有确定性、整形与容量模型**。本组件给出：(a) 批不变确定性（批组成不进入动作）；(b) 截止期调度（EDF + 固定窗口合批）；(c) 时延整形（压 p99/p50）；(d) 端口池热插拔（应对 N 未知）。附带修复：批不变性同时保护 U9-C4 与 U10-X1。
**技术可行性**：中-高。批不变要求：per-request 种子派生 + 定长批 + padding 掩码隔离 + 前向无跨 episode 状态；扩散动作头（num_inference_timesteps 4、repeated_diffusion_steps 8、seed 42，F90）必须显式把种子按请求传入，否则全局 RNG 会让批组成改变噪声流。
**所需资源**：算力=1 份权重 + N 端口；实测 s 决定 N_max（§2.3）；接口=端口池 + `/healthz`（F81 已有探针）+ 统一 metadata。
**落地步骤**：①端口池（8765+i，可热插拔）②每连接独立 episode 上下文（reset 清空控制状态）③定长批调度器 + per-request 种子 ④时延仪表（p50/p95/p99、抖动）与动作统计（步长直方图、抖动率）落 M1 日志 ⑤E-U11.1 批不变门 ⑥N 上线前端口数自检。
**风险**：批不变可能牺牲吞吐（定长填充）；N 未知（B35 → R54，0 分风险）；过度平滑动作被判"不自然"（R58）。

```python
class FleetServer:                      # 一个进程内多端口 + 一个共享后端
    def __init__(self, policy, n_ports, batch_size=4):
        self.ctxs = {}                  # port -> EpisodeCtx（端口私有控制状态）
        self.pending = []               # (deadline, port, step, obs, obs_hash)
        self.backend = policy           # 一份权重，跨端口共享

    def serve(self):                    # 端口池：8765 … 8765+n−1，可热插拔
        for i in range(self.n_ports):
            self.spawn_listener(8765 + i, self.on_connect)

    def on_connect(self, port):         # 每个连接：独立上下文 + 首帧 metadata
        self.ctxs[port] = EpisodeCtx(port=port)
        return self.metadata            # 所有端口同一份 metadata（一致性）

    def on_request(self, port, req):    # get_action / policy_reset
        if req.type == "policy_reset":
            self.ctxs[port].reset()     # 仅清控制状态；先验快照由 X7 冻结
            return
        ctx = self.ctxs[port]
        deadline = ctx.last_reply + T_chunk          # 下一动作窗口结束时刻
        self.pending.append((deadline, port, ctx.step, req.obs, obs_hash(req.obs)))

    def loop(self):                     # EDF + 定长批
        while True:
            now = clock()
            ready = [r for r in self.pending if r.deadline - now <= BATCH_WINDOW]
            if not ready: sleep(0.002); continue
            ready.sort(key=lambda r: r.deadline)      # 最早截止期优先
            slots = pad_to_fixed(ready, self.batch_size)   # 定长槽位 + 掩码
            outs = self.backend.forward(slots, seeds=[seed_of(r) for r in slots])
            for r, o in zip(ready, outs):
                self.reply(r.port, o); r.ctx.step += 1

def seed_of(r):                        # per-request 种子：与批组成无关
    return H(r.port, r.episode_id, r.step, r.obs_hash)
```

### 3.6 X7 FLEET-KSHOT：跨机器人并行 K-shot 先验实例化

**动机**：评测顺序随机 ⇒ 我方面对"任务分布未知的并行 episode 流"；N 路并发 = N 个并行 episode = 机群级 K-shot 学习源（U10 的 X2 账本第一次有了用武之地）。官方强制"端口状态隔离"，但**未禁止跨端口共享知识**（F79 只约束 reset 与历史状态）；共享后端路线本身被官方认可。
**与现有方案的差异**：无人做跨端口知识层；且必须与隔离要求共存 ⇒ 架构上做**知识层/控制层分离 + 快照语义**：episode 内只读 t=0 冻结的快照，episode 边界才写回。
**技术可行性**：高（账本算术，零算力）。**合规性未知** ⇒ I7 默认 off，待 F74 手册/组委会答复。
**所需资源**：几乎为零（账本 <10KB）；算力零。
**落地步骤**：①U10 X2 账本加 fleet 维度（按 task 分桶）②reset 时冻结快照 ③episode 末回写（prior_used + 官分 y）④E-U11.6 量化"3 集→1 集"的墙钟收益与负迁移数。
**风险**：口径风险（R55）⇒ 默认关闭 + 一键切换独立模式；负迁移 ⇒ 沿用 m=2 有界后悔（D4）。

```python
class FleetLedger:                     # U10 X2 HEIR 的机群化
    def on_episode_start(self, port, task_id):
        ctx = self.ctxs[port]
        ctx.snapshot = self.ledger.freeze(task_id)      # 只读快照；episode 内不再读共享层

    def on_episode_end(self, port, episode):
        y = self.align.value(episode)                   # V̂_off（X3）
        for p in episode.prior_used:                    # M1 v2 的影响标志
            self.ledger.credit(p, y)                    # EWMA 记账，跨端口共享
        self.ledger.promote_if(task_credit >= theta)    # 1–3 集闭式实例化（X2 规则不变）
```

### 3.7 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **L8' FLEET-SERVE-N** | 由"一份权重 N 端口"升级为"共享后端 + 端口池 + 定长批 + per-request 种子 + 时延仪表"（X6）；独立进程路线保留为降级路径（D2） |
| **W7 OBJECT-BRIDGE** | + `official_score_steps`（U10）+ 抓取先验表 G[(τ,obj)]（X5） |
| **U9 G1 MC-GPE** | + 抓取证书 ζ_t（X5）作为新的判定项；证书只作否决门（不改变既有判定语义） |
| **U10 X3 S-ALIGN** | 内部 A_t 直接复用 X4 的点级判定事件（避免两套判定器）；λ 仍未知 ⇒ 角点稳健门；E-U11.3 校准步骤分口径 |
| **U10 X1 DCA** | 准入新增 E-U11.1 批不变门；配对回放必须跑在批不变模式下（否则归因失真，R53） |
| **U10 X2 HEIR** | 机群化（X7）：按 task 分桶 + 快照语义 + 跨端口只读共享（默认 off） |
| **M1 v2** | + 点级事件（point event）、抓取信号 ζ_t、批组成指纹（batch fingerprint）、时延样本 |
| **W5 SPEC-EXEC / W6 TOOL-API** | 不变；chunk 下发前仍过 G2 证书 |
| **W8 A2 / A3** | A2 快照兼作回放状态序列化；A3 先验臂由账本胜出层播种（规则不变） |
| **T2 / W4 / W3** | 不变 |

### 3.8 复杂度与预算

| 模块 | 时间 | 空间 | 在线影响 |
|---|---|---|---|
| X4 点 DAG | 建表一次性（32 次 HTTP） | <50KB | 每决策点 O(点数) 信念更新（<0.05 ms） |
| X4 期望分规划 | O(点数 log 点数) | — | 目标函数计算 <0.1 ms/chunk |
| X5 建表 | 离线：8 任务 × ~1000 eps（动作/状态列）≈ CPU 天级 | 表 ~10–50MB | 0 |
| X5 检索/证书 | 检索 O(log |G|)；证书 O(1) 几何 | — | <0.2 ms/chunk |
| X6 调度 | 每请求 O(B) 组装 | 请求队列 O(N) | 调度开销 <0.05 ms；**净收益来自合批摊薄** |
| X7 账本 | episode 末 O(|P|) EWMA | <10KB | 0 |
| M1 v2 新增字段 | O(1)/决策点 | +~20B/决策点 | <0.01 ms/chunk（异步） |

τ_WP v3 ≈ 43.1 ms/窗口不变（X4/X5/X6/X7 的在线税合计 <0.4 ms/chunk ≈ 0.9%，计入 I5 的 0.1 ms/chunk 门槛需在 E-U11.5 复核；超阈则按 I5 回退）；19 s/episode 口径改为**按任务分桶**（§2.2）；机群容量见 §2.3。

### 3.9 正确性论证

**命题 D7（批不变确定性）**：若 (i) 每请求随机种子仅由 (port, episode_id, step, obs_hash) 派生，(ii) 批内槽位定长且被填充样本不参与归约（或使用 per-sample kernel），(iii) 前向路径不读取任何跨 episode 可变状态，则**合批不改变任一请求的动作（逐位）**。
*证*：前向对槽位可分，padding 经掩码隔离 ⇒ 每槽位激活与批规模无关；种子与批规模无关 ⇒ 噪声流逐请求一致；状态不入前向 ⇒ 归纳得每步动作一致。∎ 经验前提由 E-U11.1 检验（若 GPU 内核非逐位可复现，则退化为"决策不变"判据 ε ≤ 1e-4）。

**命题 D8（点级止损不劣）**：在点 DAG 的偏序约束下，任一时刻放弃剩余点不会减少已达成点的分值；期望分 ≥ 原"整任务成功"目标在该 episode 上的得分基线（部分给分单调）。形式化：E[分] ≥ Σ_{i∈done} w_i；继续尝试点 j 的边际 = w_j·P(达成|j) − cost(j)；若 ≤0 则止损最优。
*证*：分值函数对 done 单调不减；边际判据是标准停止规则。∎ 依赖 P 的可靠性 ⇒ 用**保守下界** b_i（E-U11.2 校准的 F1 下界）替代后验，避免高估导致虚假止损。

**命题 D9（机群先验隔离不破坏 C4）**：若 episode 内的先验快照在 t=0 冻结、共享层只在 episode 边界写，则 episode 行为是 (快照, 观测流) 的确定函数 ⇒ U9-C4 在机群下保持。∎

**命题 D10（容量上界）**：单 GPU 上 N 端口不超时的充要条件（忽略同步开销）为 ρ·N ≤ 1，ρ = τ_infer/T_chunk；留裕度 s 时要求 ρ·N ≤ s。代入 τ=43.1 ms、T_chunk=266.7 ms ⇒ ρ=16.1%，N=3⇒48%，N=6⇒97%。∎（近似式；E-U11.5 实测校准含合批与 JPEG 解码开销）

**命题 D11（信息损失的可观测性）**：在 API 不暴露 `recomputed_ee_valid` 的条件下，正运动学(双臂 7 关节)与给定 base 帧 EE 位姿的残差 r_ee 可作为 EE 有效性的**可观测量**；r_ee 超阈 ⇒ 几何层降级为"只用 2D 图像 + 物体尺寸先验"。∎（F89/F83 的直接推论；阈由 E-U11.2 的演示数据标定）

### 3.10 失效边界

- **批不变失守（B34/R53）**：浮点归约顺序或全局 RNG 使批组成改变动作 ⇒ X1 归因失效、E-U11.2 的点级判定器输入不稳定 ⇒ 缓解：E-U11.1 门 + per-request 种子 + 定长批 + 失败即退"每端口独立进程"。
- **点级判定不可靠（R56）**：演示对齐错位或几何判据误判 ⇒ 虚假信念 ⇒ 缓解：保守阈值 + 只加分不扣分（S_q）+ 小样本人工校准 + 先以"只加分不扣分"上线。
- **N 未知（R54）**：端口数与 N 不符 ⇒ 握手失败 = 0 分 ⇒ 缓解：问组委会 + 端口池热插拔 + N=1..8 配置模板 + 上线前端口自检脚本。
- **跨端口共享被判违规（R55）**：默认 off（F-I7），手册确认后再开。
- **带宽/时延尖峰（B37）**：长任务与短任务混排造成机群级负载不均 ⇒ 缓解：EDF + 固定窗口合批 + 按任务分桶的超时预算（R59）。
- **动作被过度平滑（R58）**：组委会看"动作统计规律性"，过度平滑可能被视为不自然 ⇒ 目标设为"低方差但保留物理微抖"，监控动作统计离群率。
- **数据集接口不匹配（B41 新）**：数据集为 Dex1 三指 + 含腰/腿动作，而 API 只能发 1 维夹爪与双臂 7 维 ⇒ 抓取先验需做"1 维开度 + 7 维臂"的降维投影，且腰相关动作不可用 ⇒ 靠 `action.pivot` 补可达性。

---

## 4. 推导与预算汇总

**4.1 时间尺度（按任务分桶，F87）**
$T_{ep}(\tau) = L_\tau/30$，$L_\tau ∈ [186,1127]$ 帧（实测 8 任务），均值 627 帧 = 20.9 s；get_action 次数 $= \lceil L_\tau/8 \rceil ∈ [24,141]$，均值 78 ⇒ **长任务的在线请求数是短任务的 6 倍**，机群调度的截止期压力随任务结构而变。

**4.2 机群容量（§2.3）**
$\rho=16.1\%$；$N=3\to48\%$，$N=6\to97\%$（单卡）；单卡安全 $N_{max}=3$（s=49% 口径）；N≥7 需多卡分片（端口按卡分组，跨卡不做合批，批不变门仍适用）。

**4.3 带宽（§2.4）**
单机器人上行 $\approx 3.75\times 4k\times 80\text{KB}$：k=1 → 1.2 MB/s；k=4 → 4.8 MB/s。观测契约优化（resize 224×320 + 稀疏偏移 [-8,-4,0]）可把 k=4 的字节数降到 k=1 的约 1/2–1/4。

**4.4 离线算力（新增）**
X5 建表：8 任务 parquet（每任务 ~100–160 MB，动作/状态列）→ 夹爪事件检测 + 抓取统计 ≈ CPU 天级；X4 点 DAG：32 次 HTTP + 解析 ≈ 分钟级；点-事件对齐器：同 X5 数据管线，CPU 小时级。**零训练、零梯度**；无预研 GPU 需求（除服务本身）。

**4.5 显存与内存**
共享后端：1×模型（VLA-Base 7B 级 bf16 ≈ 14 GB + 动作头）→ 需 ≥24 GB 卡；X5 表 10–50 MB（内存可裁剪为 top-k 检索索引）；点 DAG <50 KB；账本 <10 KB；M1 日志增量 +20 B/决策点。相对 U7 的 W7 记忆库 180 MB 可忽略。

---

## 5. 实验设计 v11（新增 E-U11.x；E-U1.x-E-U10.x 全部继承）

| 编号 | 实验 | 设计 | 判定门 |
|---|---|---|---|
| **E-U11.0** | **案头核验（已完成）** | 32×info.json 全表解析；8 任务 meta/info.json + episodes parquet 统计；传输层与校验端源码通读；官方模型配置比对 | 已完成，结果见 §1、§2（本轮唯一"已得结果"，均为离线可复算） |
| **E-U11.1** | **批不变门（P0 前置）** | 同一 episode 观测流在 5 种批组成下重放：{独立批, 2 合批, 3 合批, 异任务合批, 定长填充}；比较动作逐位一致率与决策序列 | 逐位一致率 ≥99.9%（或 max|Δa| ≤ 1e-4 且决策不变）；**败 ⇒ 部署路线切"每端口独立进程"**（D2 退路） |
| **E-U11.2** | **点级对齐与判定校准（P0）** | 8 任务 × 30 集：自动对齐器切分演示 → 得分点边界；抽 100 个点级事件人工标注；测对齐准确率与判定器 F1；标定 r_ee 自一致性阈值（D11） | 对齐准确率 ≥90%；判定器 F1 ≥0.85；保守下界 b_i 可用 |
| **E-U11.3** | **步骤分口径校准（P0，首场后）** | 用平台显示 Step Score 对内部 r̂ 做回归（相关 ≥0.95、截距 <5 分 → 确认 H-step；否则切 H-alt 并重定价 X3） | 相关 ≥0.95 且截距 <5；否则按 H-alt 重跑 X3 与 X4 目标 |
| **E-U11.4** | **抓取先验收益（P1）** | 8 任务 × {无先验, 检索先验, 抓取证书门}，离线回放 + 真机 ≥20 集；指标 = 抓取类点达成率、点级得分、总步数 | 抓取类点达成率 +10 个百分点以上且总步数不增；否则先验降为纯偏置 |
| **E-U11.5** | **机群容量与时延整形（P1）** | 3/6/12 个并发模拟端口（回放流）；测 p50/p95/p99、抖动、吞吐、动作统计离群率 | p99 ≤ 1.5×p50；无超时；与单流基线动作统计差异 ≤5%；N=3/6 吞吐 ≥0.95×理论 |
| **E-U11.6** | **观测契约预算（P1）** | 在演示帧上测 JPEG q95 4:4:4 字节 vs 分辨率/帧数组合，配精度代理（检索命中/点级判定 F1） | 选定契约使字节 ↓≥50% 且精度代理退化 ≤2%；否则保 k=1 全分辨率 |
| **E-U11.7** | **FLEET-KSHOT 加速（P2，需放行）** | {隔离, 共享知识} × 10 任务，看任务级先验实例化所需集数与墙钟；负迁移事件数 | 实例化 3 集→1 集且负迁移 =0；违规则维持 off |
| **E-U11.8** | **机群异质性（P2）** | 3 台模拟流（标定偏置/光照差异）跑同一先验 | 点级达成率跨流差异 ≤5% |

**止损点**：E-U11.1 败 ⇒ 共享后端路线废弃（走独立进程，保留 X4/X5）；E-U11.2 判定 F1 <0.7 ⇒ X4 退化为"仅记录点级事件，不参与决策"；E-U11.3 若 H-alt 成立 ⇒ X4 目标函数改为步骤效率（需重新推导止损界）；E-U11.5 p99 超阈 ⇒ 降 batch_size 并回退独立进程；真机负迁移 >0 ⇒ X7 即时回退默认。

---

## 6. 风险登记簿 v11（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R53** | 批组成破坏确定性与可复现性（B34）→ X1 归因失真、C4 失效 | 高（证据层失效） | 中 | E-U11.1 门 + per-request 种子 + 定长批 + 失败切独立进程 |
| **R54** | **N 未知且端口数须恰等于 N**（B35）→ 握手失败 = 0 分 | 灾难性 | 中高 | 立即问组委会（challenge_support@unitree.com）+ 手册 + 端口池热插拔 + N=1..8 模板 + 上线自检 |
| **R55** | 跨端口共享知识被判违反隔离 | 高（取消资格） | 中 | I7 默认 off；知识层/控制层分离 + 只读快照 + 书面确认后才开（E-U11.7） |
| **R56** | 点级判定误判 → 虚假止损 / 丢分 | 中高 | 中 | 保守下界 b_i + 只增不减（S_q）+ E-U11.2 F1 门 + 失败退化为"仅记录" |
| **R57** | 抓取先验在未见物体上失效 | 中 | 中高 | 先验只作偏置不作硬约束；证书只作否决门；按任务族设退路 |
| **R58** | 时延整形过度平滑 → 动作被判不自然 | 中 | 中 | 平滑目标"低方差 + 保留微抖"；监控动作统计离群率；E-U11.5 对比单流基线 |
| **R59** | 长任务（T09 37.6 s）超时/占满机群 | 中 | 中 | 按任务分桶的超时预算 + EDF + 长任务优先合批（长任务 deadline 更早到） |
| **R60** | 运维：多端口同时在线、进程崩溃、端口漂移 | 高 | 中低 | 守护进程 + `/healthz` 巡检 + 端口池自检 + 预演脚本 |
| **R61** | 数据集↔API 形态不匹配（Dex1 三指→1 维夹爪、腰腿不可用） | 中 | 高 | X5 降维投影标定 + pivot 可达性规划 + 抓取事件检测用归一化开度阈值 |
| R48-R52、R40-R47、R25-R39、R1-R24 | 继承 U10-U2 | 同前 | — | 同前 |

---

## 7. U12 轮待办

1. **向组委会问 N、端口细则、共享知识口径、步骤分定义**（challenge_support@unitree.com）+ 登录飞书手册（F74）→ 解 R54/R55/B35/B38；
2. **32×info.json → 点 DAG schema**（P0）：点、权重、偏序前置、判定谓词候选、难易分桶；
3. **X6 服务端骨架**（P0）：端口池（8765+i）+ 共享后端 + 定长批调度 + per-request 种子 + 时延仪表 + `/healthz`；
4. **E-U11.1 批不变门**（P0 前置）；
5. **8 任务 parquet 抽取 + 夹爪事件检测 + 抓取位姿统计**（P0）；
6. **点-事件自动对齐器 + E-U11.2 校准**（P1）；
7. **观测契约预算 E-U11.6**（P1）→ 固化 metadata；
8. **E-U11.3 步骤分校准**（P0，首场评测后当天做）；
9. U9/U10 结转：e_t(v) 标定（P0）、G2 CCS（P0）、G1 MC-GPE（P1）、M1 v2 字段（P1）、X1 回放台（前置 = E-U11.1）、32×info.json 抓取（分钟级，U10 已列，本轮扩展为 DAG）。

---

## 8. U11 一句话押注

**本轮最值得押注的是 X4+X5 这一对"点级"创新：把 94 个官方得分点变成可验证的点级 DAG（末点在 32/32 任务中权重最高、部分给分使"期望得分点分"严格优于"整任务成功"），再用数据集零标注抽出的抓取先验与抓取证书给点级达成提供可执行信号——这是在不训练、不改模型权重的前提下，唯一能直接抬升排名第二维（步骤分）的路径；而 X6/X7（批不变共享后端 + 跨机器人并行 K-shot）负责让它在 N 机并发评测中既不丢确定性、也不丢组委会看得见的交互可信度。**

**当前方案最大风险**：X4 的"止损"依赖点级判定器的可靠性——若把"抓住"判错（例如把夹爪合拢但未提离判为成功），规划器会带着虚假信念继续投入剩余步数，反而比不做点级规划更差；缓解已内建：点级判定只在高置信子集上启用止损（保守阈值 + 人工标注小样本校准 F1，E-U11.2），先以"只加分不扣分"方式上线（点级规划仅影响动作选择，不改变已达成点的判定），失败即退回 U10 行为。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U11 轮想法区：UniBot 参赛创新点 · 灵感循环第 11 轮

**灵感词**：多机评测、云端协同、抓取规划
**谱系定位**：U1 立感知地基（SC2M）→ U2 立执行内核 → U3 元层审计与探针 → U4 立感知几何层（VIGIL）→ U5 立基础设施杠杆（W1/W2/W3）→ U6 立纵轴三件套（W4/W5/W6）→ U7 立内容层（W7/T2/SPEC-EXEC）→ U8 立现场时段层（W8 LIVE-ADAPT）→ U9 立认证盾（W9 CERT-GRASP）→ U10 立证据与价值层（W10 ACCORD：X1 DCA 配对消融 / X2 HEIR 记分账本 / X3 S-ALIGN 官分对齐）。本轮三个词合围的，是 U10 之后暴露的三个**结构性缺口**，它们恰好落在"协议事实"而非"模型能力"上：

1. **评测本身就是机群**：评测在 N 台真机上按随机顺序并发进行，提交方必须同时服务 N 路 episode（N 端口、N 个连续端口、端口数须恰等于 N），且各路**状态必须隔离**（F79）。而整条谱系——包括 U9 的确定性契约 C4 与 U10 的配对回放归因 X1——都是在"单流、单 episode、单机"假设下写出来的。
2. **提交形态是云端服务，且交互质量是可见的**：obs→action API over websocket，组委会明确"可能结合每步响应时延及其波动、以及返回动作的统计规律性来评估结果可信度，并可能与公布结果一并展示"（F80）。谱系中没有任何一项把"交互质量"当作设计目标，它一直被我当作纯工程副产物。
3. **得分结构是可分解的部分给分**：32 个任务各有 2–5 个官方得分点（共 94 个点，均值 2.94/任务），**末点权重在 32/32 任务中都是最高或并列最高**（F85）。而谱系里所有优化目标都是"整任务成功"——等于把排名公式的第二维（步骤分）白扔。

---

## 0. 本轮先做的方向纠偏（避免把预算烧错地方）

**「多机评测」的误读**：容易滑向"多台机器人各跑各的"（→ 纯硬件/运维）或"评测规模更大"（→ 我方要多采数据）。纠偏：多机评测在 UniBot 是**协议事实**而非规模事实，它规定了三件可被利用/可被防守的事——(a) N 路并发 = N 个并行 episode，而任务顺序随机 ⇒ 我方面对的是"任务分布未知的并行 episode 流"，这是**机群级 K-shot 学习源**；(b) 官方 README 明确认可"共享模型 + N 轻量端点分发"，但要求并发不互阻、各端口 reset/历史状态互不共享 ⇒ **共享模型是合规的，跨端口共享知识没有写明**（须查手册，保守默认关闭）；(c) 端口数必须**恰好等于 N**，而 N 由组委会另行公布 ⇒ "不知道 N 就 0 分"的运维型风险必须主动去问，而不是等。

**「云端协同」的误读**：容易滑向"多机多卡分布式训练/推理"（训练预算，协议排除）或"多智能体协作/Teamformer"（UniBot 是**单模型通才赛道**，多智能体直接违规）。纠偏：云端协同在 UniBot 只可能发生在**服务层与知识层**，不在策略层——策略层必须仍是"一个模型完成全部任务"。于是云端协同 = 一份权重 + N 路连接 + 跨机器人合批 + 截止期调度 + **批不变确定性** + 时延整形；知识层 = 端口间只共享"episode 边界的知识快照"，绝不共享 episode 内状态。

**「抓取规划」的误读**：容易滑向"训练一个抓取检测/位姿网络"（训练预算 + 零训练纪律），或"接 MoveIt/IK 做规划"（无 URDF/MoveIt 依赖；API 只给 7 维关节与 6 维 base 帧 EE 位姿，无力/力矩/限位）。纠偏：抓取规划 = **零标注检索式抓取先验 + 抓取证书**。关键机会在数据里：挑战赛数据集（LeRobot v3.0）逐帧提供 `action.left/right_ee_pose_gripper_base`(6) 与 `action.left/right_gripper`(1)，**抓取位姿可以用"夹爪闭合事件"零标注自动提取**；而抓取证书（用腕部相机几何变化 + 夹爪开合 + 物体位移判定"是否真正拿到物体"）恰好是"得分点是否达成"所需的可执行信号。

**纠偏结论**：三个词合成一个产物——**W11 FLEET-POINT**：
- **X4 POINT-PLAN**（得分点 DAG + 期望分规划）：把 score_steps 当作带前置依赖的**点级 DAG**，维护点级信念，以"期望得分点分"而非"整任务成功"为优化目标，允许止损（放弃剩余点、保已得分点）——第一次把排名第二维变成一等目标；
- **X5 GRASP-PRIOR**（抓取先验 + 抓取证书）：从 32k 演示零标注抽抓取位姿分布，作检索式偏置与点级成功信号（给 X4 用，也是 U9 G1 盾的新判定项）；
- **X6 FLEET-SERVER**（N 端口共享后端 + 批不变确定性 + 截止期调度 + 时延整形）：既服务 N 路并发，又正面回应组委会可见的"时延波动/动作规律性"，还**保护 U9-C4 确定性契约与 U10-X1 配对归因**（批组成不破坏动作）；
- **X7 FLEET-KSHOT**（跨机器人并行先验实例化）：把 U10 的 X2 记分账本机群化，episode 边界冻结快照/回写，先验层与控制层彻底分离。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F78** | 官网首页"赛事愿景"第 01 条即为"构建高质量真机数据与**多机评测集群**"——官方把多机评测集群列为四大支柱之一 | [unibot.unitree.com/index.html](https://unibot.unitree.com/index.html) |
| **F79** | 提交模板 README §5：**评测在 N 台真机上按随机顺序进行**（N 由组委会另行公布）；提交方必须暴露**从 8765 起的 N 个连续端口**，端口数须**恰等于 N**，每端口独立完成整段交互；两条路线：每端口独立进程（N 份权重）/ 共享模型后端 + N 轻量端点分发（须处理并发、避免互相阻塞与时延膨胀，且各端口 reset 与历史状态互不共享） | [GitHub 提交模板 README](https://github.com/unitreerobotics/unibot_submission) |
| **F80** | README §6：组委会"可能结合评测期间收集的各类交互数据，包括**每步响应时延及其波动**、以及**返回动作的统计规律性**来评估结果可信度，这些指标可能与公布结果一并展示" | [GitHub README §6](https://github.com/unitreerobotics/unibot_submission) |
| **F81** | 传输层源码（policy/web_policy.py，325 行）：websocket + msgpack；**compression=None**（未开 permessage-deflate）；相机按 JPEG（q=95, subsampling=0 即 4:4:4）逐帧编码，其余 ndarray 走原始字节无损；每连接一个 Packer；服务端先发 metadata 帧；handler 抛错则回传 traceback 文本帧并以 INTERNAL_ERROR 关闭；`/healthz` 返回 200 | [policy/web_policy.py](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py) |
| **F82** | 校验端源码（example/example_env.py）：动作键集随 control_space 二选一（joint：双臂 7+7、夹爪 1+1、`action.pivot` 7、meta.token；ee：双臂 base 帧 EE 6+6 + 同上）；动作必须 np.ndarray、shape=(chunk, dim)、dtype=float32；token 用 hmac.compare_digest 比对；obs 偏移须 ≤0 且严格递增，language 须恰为 [0]；image_resize 的键必须也在 obs_delta_indices 内 | [example_env.py](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py) |
| **F83** | 观测目录：4 路相机（cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist）原生 480×640×3 uint8；双臂 7 关节、EE 6 维（base 帧）、夹爪 1 维、下身 15 维、language 字符串。**无速度、无力/力矩、无关节限位、无相机外参** | [README §2](https://github.com/unitreerobotics/unibot_submission) |
| **F84** | 权威任务清单：challenges.html 内联 JS 的 TASKS 数组给出 32 个 slug（顺序即 T01…T32），各 info.json 的 task_id 与数组下标严格一致（T01 hang_the_cup … T32 syring_water）；任务集注释 "New 32-task set (June 2026)"，资产版本 ASSET_VERSION=2026-07 | [challenges.html](https://unibot.unitree.com/challenges.html) |
| **F85** | 32 任务统计（逐份 info.json 实测）：难度 Easy 12 / Medium 12 / Hard 8；得分点个数 2 点 11 个、3 点 14 个、4 点 5 个、5 点 2 个（均值 2.94，共 94 点）；分值向量只有四种 (50,50)/(30,30,40)/(25,25,25,25)/(20,20,20,20,20)；**末点在 32/32 任务中为最高或并列最高分**；unseen_object_3 轴缺失者恰为 T09/T15/T16/T19/T29；human_1_note 与 human_4_note 在 32/32 任务齐备 | 32 × [tasks_v2/<slug>/info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json) |
| **F86** | 得分点是**可验证的几何谓词**，且大量含双手/前置条件：T05「夹住网口再夹住网线」单点 50 分即含双手；T10/T26 三点为「抓 A(30)+抓 B(30)+合体(40)」；T17 五点为「摆正盒子(20)+放入文具1/2/3(20×3)+盖上(20)」；T09 四点为「收纳 2 件(25)+全部收纳(25)+盖盖(25)+上锁(25)」；T12「抓锁/拧钥匙/拨铁环」；T14「拧盖/倒药」；T30「拔所有工字钉并放入盒 + 标签纸放回」；T11「挑出电池（**不夹带积木**）」 | [info.json ×32](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json) |
| **F87** | 数据集 = LeRobot v3.0，32 个 per-task 集合（各约 1.0k episodes），AV1 编码、480×640×3、**30 fps**。实测 8 任务抽样：7,224 episodes / 4,529,807 帧，均值 627 帧 ≈ **20.9 s/episode**，外推 32 任务 ≈ **168 机器人小时 ≈ 官网 169 h** ⇒ 官网 169 h 是机器人时间（单流）口径，U10 的 "19 s/episode" 成立；但**任务间时长差 6 倍**（HangCup 186 帧/6.2 s ↔ ToolboxStorage 1127 帧/37.6 s；FoldTowel 25.8 s、OrganizeTools 25.0 s） | [G1_Dex1_*/meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/tree/main/meta) |
| **F88** | episode 元数据列 = episode_index/tasks/length/…/task_id，**没有 tags 列** ⇒ LeRobot v2 常用的 human 子集标签在此 schema 不存在，扰动 episode 无显式标注（否证"用数据集自带标签做鲁棒性审计"的假设） | [meta/episodes parquet](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/tree/main/meta/episodes)（HangCup，1043 行） |
| **F89** | 数据集特征是提交 API 的**有损超集**：数据含 ee_pose_gripper_torso(6)、state_torso(6)、state_d435(6)、left/right_leg(6)、waist_state_joint(3)、`recomputed_ee_valid`(1)、action.pivot(7)、gripper_controls(4)（Dex1 三指）、base_command(4)；API 只暴露 base 帧 EE 6 + 双臂 7×2 + 夹爪 1×2 + pivot 7 + language + 4 路相机 | [数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) / [meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json) |
| **F90** | 官方模型栈现状（HF author=unitreerobotics，8 个模型）：VLA-Base（Qwen2.5-VL + 扩散动作头：action_dim 7、state_dim 7、action_horizon 16、future_action_window 15、num_inference_timesteps 4、repeated_diffusion_steps 8、image 224²、seed 42）；VLA-Libero；VLM-Base；ER-1-4B（Qwen3-VL-4B，5M+ ER 样本）；ER-Flow（Qwen3-VL-8B，hidden 2560，robot_state_dim 120，= ER-1 + 动态区域世界模型（光流→VQ-VAE mask token）+ RVQ 离散动作）；WLA-1.0-Base（DiT-L，action_dim 54、horizon 30、state_dim 0 + robot_state_projector(input 120)、embodiment unitree、max_delay 10；官网称 6B / 2500 h / 64 任务 / 单模型驱动全部 / 二指夹爪与多款五指手）；WMA-0-Base/Dual（世界模型，下载量 0） | [HF 模型列表](https://huggingface.co/api/models?author=unitreerobotics) + [WLA 项目页](https://unigen-x.github.io/unifolm-wla.github.io/) |
| **F91** | 排行榜/运行记录复验：两页仍为"即将发布 / Coming Soon"，**无任何公开头部方案分数**；本环境下 DuckDuckGo / Bing 检索该赛事中英文关键词均无结果 ⇒ **本轮不存在"头部成功率 <30%"的可核实来源**（提示词中的该数字不可引用），U10 的 F76 维持 | [leaderboard.html](https://unibot.unitree.com/leaderboard.html) 、[runs.html](https://unibot.unitree.com/runs.html) |
| **F92** | 官网愿景四条：01 高质量真机数据与多机评测集群；02 跨任务/跨物品/抗干扰泛化；03 人形泛化操作评测体系；04 落地 | [unibot.unitree.com/index.html](https://unibot.unitree.com/index.html) |
| **F93** | 参赛七步：注册→登录→提交模型→申请测试时段→本地部署为 obs→action API→自动连接真机测试→成功率与步骤分自动计算并实时上榜 | [challenges.html](https://unibot.unitree.com/challenges.html) |

F61-F77 继承。**本轮最重要的三个事实**：**F79+F80**（评测是 N 机并发机群，且交互时延波动/动作规律性是组委会可见的可信度指标）、**F85+F86**（得分点是带权、可验证、部分给分、末点最重的点级结构——排名第二维第一次变得可规划）、**F87+F88**（数据集给出 30 fps 的真实时间尺度与零标注抓取位姿来源，同时否证了"扰动集自带 human 标签"的旧设想）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「多机评测」：协议事实即创新面

直觉：多机评测最容易被当成"我们也要有集群"。但 UniBot 的多机是**评测方拥有、参赛方被连接**的：N 路并发 episode 打到我们的服务上，顺序随机。三个可利用点：①**并行 K-shot**：一整个评测时段内，我方同时拿到 N 条 episode 流，任务分布随机 ⇒ U10 的 X2 账本可以"边跑边实例化任务级先验"，把官方评测本身变成零成本少样本学习器（每台机器人一次尝试就是一次"有影响 episode"）；②**吞吐摊薄**：官方 README 认可共享后端 ⇒ 一份权重服务 N 路，GPU 利用率从 16% 抬到接近满载（ρ=16.1%，N=3 → 48%，N=6 → 97%），这直接决定"我们能否用上 WLA-1.0 这种 6B 级模型"；③**可防守面**：N 未知 + 端口数须恰等于 N + 状态隔离 + 延迟可见 ⇒ 这是最容易在最后十分钟丢 0 分的地方，也是最容易被评审记住的工程细节。

### 2.2 「云端协同」：组委会看得见"交互质量"

直觉：F80 把延迟从"工程细节"变成"可信度指标"。在 N 路并发 + 共享后端下，最自然的服务实现（跨机器人合批、共享全局 RNG、队列长度随负载波动）会同时踩两个雷：**时延尖峰**（不同端口 episode 长度差 6 倍，长任务 T09=37.6 s 与短任务 T01=6.2 s 混排，负载天然不均衡）与**动作随批组成变化**（合批改变归约顺序/随机流）。后者更致命：它会**静默摧毁 U9-C4 确定性契约与 U10-X1 配对归因**——我们的全部证据层都建立在"同观测 ⇒ 同动作"上。因此"云端协同"的正确形态不是"上云"，而是**批不变确定性 + 截止期调度 + 时延整形**：每请求种子独立派生、定长填充批、前向路径无跨 episode 状态、按每端口下一动作截止期（30 Hz / chunk 8 ⇒ 267 ms）做 EDF 合批。

### 2.3 「抓取规划」：得分点就是可验证谓词

直觉：把 32 个任务的 94 个得分点摊开看，几乎全部是"抓住 X / 夹住 Y / 盖上 / 插进 / 叠到 / 拧开 / 拨动"这类**可由几何与腕部视觉判定的事件**；11 个两点评分恰是"抓 + 放/插"结构，14 个三点评分是"抓 A + 抓 B + 合体"。这意味着：策略不需要"理解整任务"才能拿到大部分分数，它需要**逐点达成并被判定**。而"是否真的抓住了"是当前谱系完全没有的能力（U4 VIGIL 管几何、W7 管物体先验，但两者都没回答"抓到了吗"）。数据侧刚好能零标注补上：数据集有 `action.*_ee_pose_gripper_base` 与夹爪命令 ⇒ 抓取位姿分布可由"夹爪闭合事件"直接抽取；证书侧可用"腕部图像几何变化 + 夹爪开合 + 物体位移"判定。于是抓取规划不再是一个训练项目，而是**一个检索表 + 一个判据**，正好落在零训练纪律内。

### 2.4 交汇命题：FLEET-POINT = 点 DAG × 抓取证据 × 机群服务

三者缺一不成立：没有 F85/F86 的点级结构，X4 无优化对象（"整任务成功"仍是唯一目标）；没有 F87 的零标注抓取来源，X5 的点级判定器拿不到"抓取是否达成"的信号，X4 只能规划不能验证；没有 F79/F80 的机群与交互质量约束，X6/X7 不存在，且 X4/X5 的在线成本会被排队噪声淹没。反过来，X6 的批不变性是 X1 配对归因的新前置门，X7 是 X2 账本的机群化——本轮不是加三件东西，而是**把十轮积累的证据/价值/先验层，第一次接到一个可规划、可验证、可并发、可复现的执行地基上**。

---

## 3. 本轮关键结构性发现（带数字）

1. **排名第二维第一次可规划**：94 个官方得分点，末点权重在 32/32 任务中最高（F85）⇒ "先保末点、途中止损"是有依据的期望分策略，而非拍脑袋。
2. **点级结构可零标注对齐**：演示里夹爪闭合事件 + 物体位移拐点 ≈ 得分点边界；F86 的点文本（如 T10「抓插排/抓插头/插进去」）给出弱监督标签 ⇒ 离线自动对齐 + 小样本人工核验即可。
3. **真实时间尺度确定**：30 fps，chunk 8 ⇒ 每动作窗口 266.7 ms；每 episode get_action 次数 = L/8，T01 为 23 次、T09 为 141 次、均值 78 次 ⇒ **调度与算力预算必须按任务分桶**，不能沿用单一 19 s/episode 口径（F87 修正 U10）。
4. **单 GPU 机群容量**：ρ = τ_infer / T_chunk = 43.1 ms / 266.7 ms = **16.1%**（与 U7 一致）⇒ N=3 → 48%、N=6 → 97%；这既是"能不能上 6B 模型"的算术，也是共享后端路线的经济性依据。
5. **接口信息上限**：观测只有 4 路 480×640 RGB + 43 维状态 + 一句指令，**无速度/力/限位/外参**（F83）⇒ 所有几何推理必须自洽；数据集虽有 `recomputed_ee_valid` 但 API 不暴露 ⇒ 只能用"正运动学 vs 给定 EE 位姿"的自一致性检查来判 EE 是否可信（F89）。
6. **带宽是可见成本**：websocket 未压缩、相机 JPEG q95/4:4:4 ⇒ 4 路 × k 帧 ≈ 320k KB/obs（k=1，约 1.2 MB/s/机器人；k=4 约 4.8 MB/s）⇒ `image_resize` + 跳帧叠帧（官方 v2 提交已支持"测试端跳帧叠帧与图像缩放"）是廉价且高杠杆的接口优化位。

---

## 4. 对既有谱系的修正与剪枝

**修正（不推倒）**：
- 19 s/episode 口径成立，但补上**任务级分布**（6.2–37.6 s，均值 20.9 s）与"每 episode 78 次 get_action"的调度含义；
- "步骤分"从完全未知收敛为**可检验假设 H-step**：步骤分 = 已达成官方得分点分值和 / 100（与 T01 的 50+50 结构、满分 100/任务一致）；备选 H-alt = 步骤效率分。校准方案：首场评测后用平台显示值回归内部 r̂（相关 ≥0.95、截距 <5 分 → 确认）；
- U9-C4 确定性契约从"单流"推广到"机群"，前提新增**批不变性**（B34）——这是本轮对旧命题的实质性收紧；
- U10-X1 配对回放的准入条件新增 E-U11.1 批不变门（否则在共享后端下归因会"严谨地测错"）。

**剪枝**：
1. 剪"用数据集 human 标签做鲁棒性审计"——被 F88 否证；改用官方 generalization 字段 + 点级扰动自建离线代理（图像空间位置平移可由 base 帧几何投影生成，作为 human_1 轴代理；human_4 轴只能靠真机）。
2. 剪"把交互延迟当纯工程问题"——F80 升格为可信度目标（正交于成功率，列入 E-U11.5 判据）。
3. 剪"每端口一进程"的默认部署（N 份权重）——改共享后端为主、独立进程为退路（延续 D2 谱系归纳：全灭路径 = 已发布行为）。
4. 剪"把头部方案分数当设计依据"——F91：不存在公开数据，本轮全部推断结构性来源（计分结构 + 接口约束 + 时长分布）。
5. 延续剪枝：通用物理仿真器、VLA 上本体、换 RL 算法、离线 RL/IPS、梯度式在线学习、大规模域随机化、MoveIt/CBF/学习式抓取检测（**本轮 X5 是"检索式抓取先验 + 几何证书"，不是学习式抓取检测**）。

---

## 5. 论文增量（不新增主贡献轴，纪律优先）

P\* 增两节：**§6.1 "Fleet-scale reproducible serving"**（批不变确定性命题 D7 + 容量上界 D10 + 评测协议 E-U11.1/E-U11.5）与 **§6.2 "Point-level credit under partial scoring"**（点 DAG 期望分规划与止损界 D8 + 点级判定校准协议 E-U11.2/E-U11.3）。两节都以"方法学 + 可复现协议"形式出现，避免贡献膨胀；主贡献轴仍是"泛化操作评测体系 + 免训练执行栈"。

---

## 6. U12 轮待办（合并 U9/U10 结转 + 本轮新增）

1. **向组委会问 N 与端口细则**（challenge_support@unitree.com）+ 登录飞书手册（F74）→ 解 B35（0 分风险）；
2. **32×info.json → 点 DAG schema**（P0，分钟级）：点、权重、偏序前置、判定谓词候选；
3. **X6 服务端骨架**（P0）：N 端口池（8765+i）+ 共享后端 + 定长批调度 + per-request 种子 + `/healthz` + 时延仪表；
4. **E-U11.1 批不变门**（P0 前置，决定共享 vs 独立进程路线）；
5. **8 任务 parquet 抽取 + 夹爪事件检测 + 抓取位姿统计**（P0，X5 数据地基）；
6. **点-事件自动对齐器**（P1，E-U11.2）；
7. **观测契约预算实验**（P1）：JPEG 字节 vs 精度代理 → 固化 metadata；
8. **E-U11.3 步骤分校准**（P0，赛后首场即做）；
9. U9/U10 结转：e_t(v) 标定、G2/G1 实现、M1 v2 字段、X1 回放台（前置 = E-U11.1）。

---

## 7. U11 一句话押注

**本轮最值得押注的是 X4+X5 这一对"点级"创新：把 94 个官方得分点变成可验证的点级 DAG（末点在 32/32 任务中权重最高、部分给分使"期望得分点分"严格优于"整任务成功"），再用数据集零标注抽出的抓取先验与抓取证书给点级达成提供可执行信号——这是在不训练、不改模型权重的前提下，唯一能直接抬升排名第二维（步骤分）的路径；而 X6/X7（批不变共享后端 + 跨机器人并行 K-shot）负责让它在 N 机并发评测中既不丢确定性、也不丢组委会看得见的交互可信度。**

**当前方案最大风险**：X4 的"止损"依赖点级判定器的可靠性——若把"抓住"判错（例如把夹爪合拢但未提离判为成功），规划器会带着虚假信念继续投入剩余步数，反而比不做点级规划更差；缓解已内建：点级判定只在高置信子集上启用止损（保守阈值 + 人工标注小样本校准 F1，E-U11.2），先以"只加分不扣分"方式上线（点级规划仅影响动作选择，不改变已达成点的判定），失败即退回 U10 行为。
<!-- IDEA:END -->
