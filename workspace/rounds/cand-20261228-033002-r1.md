<!-- IDEA:START -->
# 灵感循环 · UniBot 参赛创新研究 · 第 2 轮（灵感词：Gazebo / 抓取规划 / 步骤分）

> 检索日期：2026-12-28。本清单自第 1 轮起持续迭代：本轮**深化** C1/C2/C3/C7，**新增** C9/C10/C11，**修剪** C4/C6/C8；不推倒重来。所指 UniBot 确认为宇树 UniBot 世界挑战赛（检索中出现的同名 Steam 游戏 UniBot 无关）。

## 0. 本轮检索核实（新增事实 F12-F19，均 2026-12-28 检索）

第 1 轮 F1-F11 继续有效（摘要：32 任务真机评测；PolicyService websocket+msgpack，joint/ee 互斥，obs_delta_indices 决定传哪些键并声明历史堆叠，chunk 长度自声明；回合内状态合法；延迟与动作统计被记录；N 端口并行；HF 数据集 32 repo / 33276 episodes / 169 h）。本轮新增：

| # | 事实 | 来源 |
|---|---|---|
| F12 | **任务卡数据完全公开**：`https://unibot.unitree.com/tasks_v2/<slug>/info.json` 返回任务中英名、描述、难度、5 个示例 episode、**得分点及显式分值**、**泛化场景标注**。32 个 slug 全部可枚举（challenges.html JS 源码内含清单） | [challenges.html 源码](https://unibot.unitree.com/challenges.html)；[info.json 示例](https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json) |
| F13 | **得分点为 2-3 段粗粒度结构**（实证 3 例）：插网线 T26=抓线30+抓口30+插入40；整理书架 T08=抓书拿起50+放上50；挂杯 T01=抓杯把50+挂上50。**第一个得分点均为「抓住 X」，占 30~50 分** | 各任务 info.json（F12） |
| F14 | **泛化场景具体形式实证**：unseen_object_3=「不同的网线跟端口」「缺少红色杯子和塑料架子」；human 干扰=「抓到书后挪动架子」「把插口移开」「把网线移开」——干扰会**摧毁已得分点** | 各任务 info.json `generalization` 字段（F12） |
| F15 | **UnifoLM-VLA-0**（Unitree 官方 VLA）2026-01-29 开源训练/推理/权重：VLM 基座 + UnifoLM-VLA-Base（在 Unitree G1 开源数据集上微调，含 Fold_Towel、Pour_Medicine、Organize_Tools 等与 UniBot 任务同名任务）、UnifoLM-VLA-LIBERO；骨干承继 Qwen2.5-VL / Isaac-GR00T / OpenVLA-OFT / InternVLA-M1；数据走 LeRobot v2.1 → HDF5 → RLDS | [github unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)；[项目页](https://unigen-x.github.io/unifolm-vla.github.io) |
| F16 | **UnifoLM-WMA-0**（官方世界模型-动作架构）开源：世界模型双功能=「仿真引擎（交互式可控生成合成数据）」+「策略增强（预测未来交互优化决策）」；HF 权重 UnifoLM-WMA-0-Dual；页面标注 **CC BY-NC-SA 4.0**（HF tag 另标 apache-2.0，条款需在提交前人工确认） | [github unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action)；[HF UnifoLM-WMA-0-Dual](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Dual) |
| F17 | **G1 仿真资产齐备**：mujoco_menagerie `unitree_g1`（MJCF，BSD-3，派生自 unitree_ros g1_description/g1_29dof_rev_1_0.xml，含 g1_with_hands.xml 与 MJX 版本，MuJoCo Playground 已真机迁移验证）；unitree_ros 另含 Gazebo 仿真包与全套 URDF（质量/惯量/限位可取） | [mujoco_menagerie/unitree_g1](https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1)；[unitree_ros](https://github.com/unitreerobotics/unitree_ros) |
| F18 | **GraspNet-1Billion / graspnetAPI**（MIT）可作平行夹爪 6-DoF 抓取候选与评分工具箱（矩形/6dof 抓取表示、碰撞检查） | [graspnetAPI](https://github.com/graspnet/graspnetAPI)；[graspnet.net](https://graspnet.net/index.html) |
| F19 | 官网直连 curl 被 Tencent EdgeOne WAF 拦截（567 拦截页），webfetch 可正常取页面；飞书规则全文仍 JS 渲染不可读（计分细节盲区保持）。排行榜仍 Coming Soon（W1 仍未校准） | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)；feishu 文档抓取尝试 |

> W1（榜首 <30%）维持工作假设不变。但 F13/F14 提供了**不依赖榜单的瓶颈证据**：抓取是分值大头 + 干扰摧毁已得分点。

## 1. 灵感词 → 本轮研究主线

- **步骤分 → 得分点结构学**：F13 实证步骤分 = 每任务 2-3 个官方声明 checkpoint 的加权和（满分 100/任务）。得分大头（抓取 checkpoint，30-50 分）恰好是 VLA 最弱、解析方法最强的一环 ⇒ 引出 C10/C11。
- **抓取规划 → RGB-only 约束下的几何先验**：观测目录只有 4 路 RGB、无深度（第 1 轮 F5）；抓取规划必须走「单目度量深度 → 点云 → 对立/6-DoF 候选（F18 工具链）」路线，产出用于锚定 VLA 预抓取位姿与失败重抓 ⇒ C10。
- **Gazebo → 仿真回归场（不是仿真训练）**：G1 MJCF/URDF 齐备（F17），Dex1 夹爪需自建简化体；目标不是接触保真，而是**运动学真值回放 + IK/限位/速度校验 + 提交服务端到端冒烟 + 延迟注入** ⇒ C9（同时把 C3 的界限从统计升级为解析）。

## 2. 瓶颈分解更新（F13/F14 带来的权重修正）

- **B1 长时程进度漂移**（不变）：多物品任务后半段重复/漏抓。
- **B2 抓取失败/未见物品**（**权重上调**）：checkpoint-1=抓取占 30-50 分且直接暴露于 unseen_object 泛化（F13/F14）——单这一段的损失就解释了相当部分与 100 分的差距。
- **B3 接触密集精度**（不变）：插网线/充电器/拉链的最后 40 分。
- **B4 干扰后不恢复**（**表述修正**）：干扰的代价是「已得分点被摧毁 + 无重定位重抓能力」（F14 实证干扰形式是挪动物体/移开插口），而非泛泛的「失败不重试」。
- **B5 延迟抖动**（不变，F6 可信度条款）。
- **B6 得分点策略盲区**（新增）：无 checkpoint 级进度估计时，策略不知「哪些分已到手、哪些还能抢」，重试与换子目标均无依据。

## 3. 创新点清单（v0.2，六要素；【深化】/【新增】/【修剪】标记本轮变化）

### C1【深化：基座改押 UnifoLM-VLA-0】开源 VLA 在 32 任务数据上微调
- 动机：不变（数据-接口同构）；F15 提供官方同构基座，省去跨本体适配。
- 差异：v0.1 默认 π0/GR00T；v0.2 改为 **UnifoLM-VLA-Base 微调**（同是 G1 数据训练、LeRobot 生态、官方训练代码），π0/GR00T 降为对照。
- 可行性：高。权重/训练脚本全开源；但须核对 UnifoLM 训练用旧数据（G1_* 12 任务）与 UniBot-V1 的相机布局、Dex1 控制空间差异。
- 资源：2-4×A100/H100 数天；RLDS 数据转换链官方提供。
- 步骤：下载 3 任务验证转换链 → LoRA 小规模验证 → 全量微调 → E2 离线评测 → 接 PolicyService。
- 风险：UnifoLM 动作头输出空间（joint/ee、chunk 结构）与 UniBot ee-mode 的映射需逆向；gated 审批周期。

### C2【深化：子目标免费拿官方表】回合内情景记忆 + 进度注入
- 动机：B1/B6；**F12 使「指令→子目标分解」不再需要在线 VLM**——32 个任务的官方 score_steps 文本离线建表，按指令相似度匹配即可。
- 差异：v0.1 用 VLM 分解子目标；v0.2 用官方 checkpoint 表（带分值！），U6 注入文本升级为「done: 抓住书(50分✓); next: 放到书架上(50分)」。
- 可行性：高；阶段头 = 每个 checkpoint 一个视觉二分类器（已抓起/已放置），用数据集 episodes 按时间戳自动切片标注（抓取事件前后为正负样本）。
- 资源：无 VLM 在线成本；32×3 个小分类头或共享骨干多任务头。
- 步骤：建 32 任务 checkpoint 表 → 自动切片标注 → 训练 checkpoint 分类器 → 滞回状态机 → E3 消融。
- 风险：未见物品场景下 checkpoint 分类器漂移——用本体信号（夹爪闭合+负载）兜底。

### C3【深化：统计界限 → URDF 解析界限】动力学-运动学可行性投影
- 动机：B3/B5；F17 使解析界限可取（关节速度/加速度限位、IK 可达性、自碰撞全部来自 URDF/MJCF 真值）。
- 差异：v0.1 只有数据统计 P99 界限；v0.2 双层：**解析层**（IK 可解性 + 关节限位 + 关节速度限）一票否决/修复，**统计层**（数据 P99 ee 位移/二阶差分）重定时。
- 可行性：高；pinocchio/mujoco FK-IK 纯 CPU，O(chunk)。
- 资源：一次资产搭建（F17）；零训练。
- 步骤：G1 MJCF 载入 → IK 检查器 → 与统计投影器串联 → E4 消融（jerk、超限步、IK 失败步）。
- 风险：评测机 G1 版本（29dof?）与 MJCF 版本差异——界限加安全裕量 10%。

### C4【修剪：从「线上重排」降级为「离线预演+触发式」】world model 的用法收敛
- 动机不变；F16 的 WMA-0 证明官方路线也走「世界模型策略增强」，但视频生成式世界模型的推理速度无法进 <100ms 控制环。
- 修剪决策：**线上逐 chunk 重排从 P3 移除**；保留两个低成本用法：(a) 离线对 5 类泛化场景做干扰预演回归（数据/策略验收）；(b) 仅在接触前一步、且 C10 判定高风险时触发单次前瞻（可选实验项）。
- 风险：WMA-0 训练域与 UniBot-V1 任务域覆盖不全；CC BY-NC-SA 条款需确认。

### C5【不变】自适应 chunk + 延迟工程（U9/U11/U12 维持 v0.1 设计）

### C6【修剪：冻结】视频生成数据增广——依赖生成质量与算力，等 C9/C10 落地后重评（F16 的合成数据能力并入观察项）。

### C7【深化：重抓候选由 C10 供给】干扰检测-回退重试回路
- 动机：B4（F14 实证干扰形式）；重试不再是固定「回退 5cm 重抓」，而是**用 C10 抓取候选生成器重新定位物体并生成新抓取位姿**（干扰后物体已移位，旧候选作废）。
- 差异：v0.1 盲重试；v0.2 感知重试（重检测→重抓候选→重接近）。
- 可行性：中高；依赖 C10 的深度提升质量。
- 风险：误触发仍需冷却窗口；重检测在遮挡下失败——保留盲重试为 fallback。

### C8【修剪：并入 C2/C11】双系统规划——官方 score_steps 已提供子目标先验，在线 VLM 规划的必要性大降；仅保留「指令→checkpoint 表匹配失败时的 VLM 兜底」。

### C9【新增：仿真回归场】Gazebo/MuJoCo 数字孪生的工程化验证层
- 动机：真机评测时段稀缺且不可见中间过程；F17 资产齐备。一个可复现的「假评测器+仿真环境」能在提交前抓住 90% 接口/可行性事故。
- 差异：参赛者普遍只做 run_server/run_client 冒烟；本方案把 (a) 数据集动作流回放（关节空间真值 vs 我们的 ee chunk）、(b) IK/限位/速度校验、(c) 延迟注入（复现 F6 统计口径）、(d) N=3 并发压测全部搬进仿真。
- 可行性：高。MuJoCo 优于 Gazebo 之处：MJCF 现成、MJX 可并行、Playground 已真机验证；Gazebo 亦可（unitree_ros 包）。Dex1 夹爪自建两指滑块模型（运动学足够，不做接触保真）。
- 资源：1 台 CPU 服务器 + 1 人周；无 GPU。
- 步骤：载入 MJCF → 回放 10 条数据集 episode 校准 FK（与数据 EE 位姿对齐误差 <2cm）→ 接 PolicyService 跑假评测 → 校准 C3 界限 → 每次提交前全量回归。
- 风险：仿真与真机伺服差异使「可跟踪」判据偏松——判据取「IK 可解+限位内+速度限内」三硬条件，不承诺跟踪精度。

### C10【新增 ★本轮主押：RGB-only 抓取先验锚定】
- 动机：B2 权重最高（F13：checkpoint-1 占 30-50 分；F14：unseen_object 直接考抓取）。VLA 对未见物品的抓取位姿泛化弱，而解析抓取对几何泛化强——两者互补是结构性机会。
- 差异：现有 VLA 提交端到端出抓取位姿；本方案在**预抓取段**（接触前 k 步）用解析几何修正：腕部 RGB → Depth Anything V2 级单目度量深度 → 点云 → 对立/6-DoF 候选集（graspnetAPI 工具链，F18）→ 按抓取质量+与 VLA 语义位姿的一致性选出 g* → **只修正旋转与接近方向，保留 VLA 的平移**（平移承载「抓哪个」的语义，旋转承载「怎么抓」的几何——语义归模型，几何归规划）。
- 可行性：中高。单目度量深度在桌面尺度误差 1-3cm 可接受（预抓取阶段容差大）；候选生成 50-100ms 离线可训缓存（常见物品类别先验缓存 + 在线精修）。
- 资源：Depth Anything V2 推理（~25ms/帧 GPU）+ graspnetAPI；候选生成器可离线预计算+在线检索。
- 步骤：深度模型基准测试（对数据集腕部图像）→ 对立抓取采样器（Dex1 两指几何）→ 与数据集抓取时刻 EE 位姿对齐验证（离线可全自动评测！）→ 接入预抓取段 → E8 消融。
- 风险：单目深度尺度漂移；金属/透明物体（网线水晶头）深度失效——失败时回退 VLA 原位姿（锚定只加不改败）。

### C11【新增：得分点感知调度】把评测当 checkpoint 马尔可夫决策
- 动机：B6 + F13。得分点分值与文本官方给定，进度可估计（C2 的分类器），于是重试/换子目标/保分有了统一决策函数。
- 差异：现有方案无 checkpoint 状态概念；本方案每个 get_action 周期维护 $\hat c_t\in\{0,1\}^K$（各得分点达成估计），决策规则见产物区数学节。
- 可行性：高（C2 的分类器即其感知层）。
- 资源：与 C2 共享。
- 步骤：实现得分点登记表（从 32 个 info.json 自动生成）→ 期望得分调度器 → 干扰场景回放验证（F14 场景可离线模拟）→ 合入。
- 风险：得分点达成检测错误导致调度错误——滞回+保守（只在高置信时登记）。

## 4. 优先级与押注顺序（v0.2）

| 排序 | 条目 | 变化与理由 |
|---|---|---|
| P0 | C1（UnifoLM 基座）+ C5 + C9 | C9 新进 P0：一次搭建全程受益，且是 C3/C10 的标定台 |
| P1 | **C10（抓取锚定）** + C2/C11（score_steps 进度）+ C3 | 主押换位：C10 替代 C2 成为 P1 首位——F13 表明抓取段分值最大且 C2 的子表现在免费 |
| P2 | C7（感知重试，接 C10） | 不变，随 C10 合入 |
| P3 | C4（收敛为离线预演）、C6（冻结） | 本轮修剪结果 |

## 5. 已知风险（清单级，v0.2 增量）

- W1 仍未校准（F19）；但 F13/F14 提供了分值结构层面的间接证据，C10 的押注不再纯依赖 W1。
- info.json 的 generalization 只覆盖部分任务字段（命名 unseen_object_3/human_1/human_4 暗示有编号体系），完整泛化矩阵需抓全 32 个 info.json 建立。
- UnifoLM-VLA-0 训练数据与 UniBot-V1 的本体细节差异（手爪型号、相机内参）未核对。
- WMA-0 许可条款（CC BY-NC-SA vs 页面 tag apache-2.0）待人工确认。

## 6. 本轮最大风险（一句话）

**C10 押注单目深度在腕部视角的可用性——若 4 路相机对桌面物体的度量深度误差超过预抓取容差（>5cm），抓取锚定退化为纯旋转修正，收益减半；离线对数据集图像的深度基准测试（E8a）必须先于一切工程投入。**

## 7. 下轮迭代入口

1. 抓全 32 个 info.json 建「得分点-泛化」总表，量化各泛化类型的分值暴露度（验证 C10 押注的分值面）。
2. E8a 单目深度基准测试结果 → 决定 C10 的深度路线（单目 vs 多视角几何：双高位相机若可标定外参则可立体匹配，需先在数据集上验证基线是否足够）。
3. C9 回归场建好后，回填 C3 的解析界限与 C7 的干扰注入测试。
4. 榜单公开（F19 解除）→ 校准 W1 与 B1-B6 权重。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 产物 v0.2：MemDyn-VLA² —— 抓取锚定 + 得分点调度的提交服务（含仿真回归场）

> 检索日期：2026-12-28。本产物在 v0.1（回合记忆 + 动力学投影 + 延迟工程，对应 C1/C2/C3/C5/C7）之上迭代，本轮新增：**抓取先验锚定（C10）、得分点感知调度（C11）、仿真回归场（C9）**；事实基座新增 F12-F19（想法区 §0）。核心升级：官方 `info.json` 的得分点表免费提供了子目标分解与分值，使进度注入与调度不再依赖 VLM 规划。

## 1. 事实基座摘要（新增部分，详见想法区 F12-F19）

- **得分点结构**（F13，官方 info.json 实证）：每任务 2-3 个 checkpoint，显式分值；`抓取`类 checkpoint 占 30-50 分。例：插网线=抓线30+抓口30+插入40；整理书架=抓书拿起50+放上50；挂杯=抓杯把50+挂上50。
- **泛化场景实证**（F14）：未见物品=换网线/端口、缺红杯；人为干扰=抓到书后挪架子、移开插口——干扰摧毁已得分点。
- **官方模型资产**（F15/F16）：UnifoLM-VLA-0（C1 基座，2026-01-29 开源权重+训练链）；UnifoLM-WMA-0（世界模型：仿真引擎+策略增强，CC BY-NC-SA 条款待确认）。
- **仿真资产**（F17）：mujoco_menagerie unitree_g1（MJCF，BSD-3，源自 unitree_ros）+ unitree_ros Gazebo 包/URDF。
- **抓取工具链**（F18）：graspnetAPI（MIT）6-DoF 抓取表示/碰撞检查。
- 观测只有 4 路 RGB、无深度（第 1 轮 F5）⇒ 一切几何先验必须自带深度估计。

## 2. 系统总体架构（v0.2，新增三个模块）

```
【离线侧 · 一次搭建，长期复用】
 UniBot-V1 数据集 ──► C9 仿真回归场（MuJoCo G1 MJCF）
   │                    ├─ 动作流回放：FK 对齐校准（<2cm）
   │                    ├─ C3 界限标定：解析层(IK/限位/速度) + 统计层(P99)
   │                    ├─ C10 抓取候选预计算：常见物品类别 → 候选缓存
   │                    └─ 延迟注入 + N=3 并发压测（F6/F7 口径）
   ▼
 checkpoint 总表生成器：32 × info.json → {task → [(text_k, w_k, 视觉判据)]}
 
【在线侧 · 提交服务】
 评测器(真机×N) ── websocket/msgpack, 8765..8765+N-1 ──► EpisodeWorker ×N
   ├ obs 环形缓冲（历史堆叠）
   ├ C11 得分点状态机 ĉ_t（官方表 + 视觉分类器 + 滞回）
   ├ C10 抓取锚定器（预抓取段触发：单目深度→点云→候选→旋转修正）
   ├ C3 双层投影（解析 IK 硬否决 → 统计重定时）
   ├ C7 感知重试（C10 重定位 + 候选重抓；盲重试兜底）
   └ C5 自适应 chunk + 预取流水线
          │ 推理请求队列
          ▼
 共享推理后端：UnifoLM-VLA 微调模型（C1）+ checkpoint 分类头（C2）+ KV cache 按 episode 隔离
```

## 3. 形式化（本轮新增 U17-U22；U1-U16 沿用 v0.1）

- **U17 得分点表**：任务 $e$ 的 checkpoint 集 $\mathcal{C}_e=\{(t_k, w_k)\}_{k=1}^{K}$，$t_k$ 为官方 checkpoint 文本，$w_k$ 为分值，$\sum_k w_k=100$（F13 实证 $K\in\{2,3\}$）。回合步骤分 $S_e=\sum_{k:\,\hat c_k=1} w_k$。
- **U18 checkpoint 达成估计**：$\hat c_{k,t}=\mathbb{1}[\bar p_{k,t}>\theta_{hi}\ \text{持续}\ m\ \text{步}]$，$\bar p_{k,t}=\alpha\,p^{\text{vis}}_{k,t}+(1-\alpha)\,p^{\text{prop}}_{k,t}$；视觉概率 $p^{vis}$ 来自分类头，本体概率 $p^{prop}$ 由夹爪闭合度+EE 静止启发式给出（未见物品下视觉漂移时的兜底）。滞回：$\hat c$ 只置 1 不回 0（保守），干扰事件（C7 触发）才允许回退。
- **U19 抓取锚定**：设 VLA chunk 的预抓取段为索引 $[i_0, i_1)$，VLA 接近姿态 $(p_v, R_v)$。构建候选集 $\mathcal{G}$：腕部 RGB $\to$ 度量深度 $\to$ 点云 $\to$ 对立抓取采样（Dex1 两指几何，graspnetAPI 表示）$\to$ 质量评分。选 $g^*=\arg\max_{g\in\mathcal{G}}\ s_{\text{score}}(g)\ \text{s.t.}\ \|p_g-p_v\|<\epsilon$；**修正**：$R\leftarrow R_{g^*}$，接近方向取 $g^*$ 的进近轴，平移保留 $p_v$（语义归模型、几何归规划）。$\mathcal{G}=\emptyset$ 或深度置信度低 ⇒ 不修正（只加不败）。
- **U20 双层投影**：chunk 先过**解析层**（对每步 $a_i$ 求 IK：不可解/关节超限/关节速度超限 ⇒ 用最邻近可达位姿替换并插值），再过**统计层**（v0.1 的 P99 重定时）。判据来自 F17 URDF/MJCF 真值，加 10% 裕量。
- **U21 得分点调度决策**：每步在动作集 $\{a^{\text{VLA}}, a^{\text{retry}}, a^{\text{switch}}\}$ 中选
  $$\arg\max_{a}\ \underbrace{\textstyle\sum_k P(\hat c_k{=}1\mid a)\,w_k}_{\text{期望新增分}}\ -\ \underbrace{\lambda\,\textstyle\sum_{k:\hat c_k=1} P(\hat c_k{=}0\mid a)\,w_k}_{\text{已得分点回吐风险}}$$
  重试条件实例化：$\mathbb{1}[\text{干扰信号}]\ \wedge\ \mathbb{1}[P(\text{重抓成功})\cdot w_{\text{未得分块}} > P(\text{执行中段崩坏})\cdot S_{\text{已得}}]$。干扰后（F14：物体被挪）必须先重定位（C10 候选再生）再重试。
- **U22 双手任务特例**（实证于插网线 T26：抓线30+抓口30+插入40）：checkpoint 间存在**协作依赖**（一只手稳定网口是另一只手插入的前提）。调度器显式建模：单臂失败时优先保持「辅助手 checkpoint」（已得 30 分的抓口手不许松），主手重试。

## 4. 伪代码（v0.2，仅列变化部分；接口仍严格贴合 unibot_submission §1-3）

```python
class MemDynPolicyV2:
    # metadata 与 v0.1 相同（ee 模式 / 历史堆叠 / image_resize / chunk=16）

    def reset(self):
        self._ep = EpisodeState(
            ckpt_table=self._lookup_ckpt_table(self._task_lang),  # U17: 官方表
            ckpt_state=np.zeros(self._ep_K, dtype=bool),          # U18
            mem=[], cooldown=0, kv_id=self._backend.new_kv())

    def get_action(self, obs):
        st = self._ep
        # 1) checkpoint 状态估计 (U18): 视觉头 + 本体兜底, 滞回只置1
        p_vis = self._backend.ckpt_head(obs, st.ckpt_table)
        p_prop = proprio_signal(obs)          # 夹爪闭合 + EE 静止
        st.update_ckpt(0.7 * p_vis + 0.3 * p_prop, theta_hi=0.75, m=3)

        # 2) 事件记忆写入 (U2, 同 v0.1)
        st.mem += detect_events(obs, st)

        # 3) VLA 前向 (C1): 条件语言 = 指令 + 官方 checkpoint 进度 (U6 升级)
        lang = stitch(st.ckpt_table, st.ckpt_state)   # "done: 抓住书(50分); next: 放到书架上(50分)"
        A = self._backend.act(obs, lang, st.kv_id)

        # 4) 抓取锚定 (U19): 仅预抓取段, 失败即回退原位姿
        if in_pregrasp_window(st, A):
            A = self._grasp_anchor(A, obs)        # 旋转/接近轴修正, 平移不动

        # 5) 双层投影 (U20): IK 硬否决 → 统计重定时 (v0.1)
        A, T_eff = self._proj(A)

        # 6) 得分点调度 (U21): 干扰 → 感知重试; 双手保辅助手 (U22)
        if st.cooldown == 0 and self._detector(obs, st):
            if st.bimanual_dependent():
                A = self._hold_helper_and_retry(A, st)   # 辅助手 chunk 冻结在抓口位姿
            else:
                cands = self._grasp_anchor.relocalize(obs)  # C10 重定位
                A = self._retry_chunk(cands, st) if cands else blind_retry(st)
            st.cooldown = COOLDOWN_STEPS
        st.cooldown = max(0, st.cooldown - 1)

        # 7) 自适应 chunk (U9, 同 v0.1)
        return self._pack(A, adaptive_len(st, p_vis))
```

### 仿真回归场 harness（C9，离线）

```python
# sim_arena.py — 每次提交前全量回归
def replay_calibration():        # 数据集 episode 回放 → FK 对齐 <2cm → 标定 U20 界限
    for ep in sample(replay_set, 10): check_fk_error(g1_mjcf, ep)
def feasibility_gate(chunk):     # IK 可解 + 关节限位 + 关节速度限 (硬条件)
    return max_ik_violation(chunk) <= 0
def smoke_test():                # run_server + run_client 口径 + 延迟注入 profile
    run_policy_through(PolicyService, LatencyProfile(p50=40, p99=120, jitter=True))
```

## 5. 得分点调度推导（C11 细节）

以插网线 T26（30/30/40，F13）为例。状态空间即 $\hat{\mathbf c}=(\hat c_1,\hat c_2)$：
- $(0,0)$：主目标 = 得 $c_1$（抓线）。此时抓取锚定（U19）直接作用——**30 分的最大单块增量**。
- $(1,0)$：主目标 = 得 $c_2$（抓口，另一只手），同时 $c_1$ 的手不得松（回吐风险 $\lambda$ 项惩罚松手）。
- $(1,1)$：进入插入（40 分）。这是 B3 接触精度段：U9 切小 chunk 强闭环；重试子程序在插入失败（推进力无进展 + 残差检测）时回退 2cm 换角度再试。
- 干扰事件（F14：插口被移开）：$\hat c_2$ 回退，U22 要求已抓住网线的手保持稳定（30 分在手），C10 对插口重定位，调度器评估重试不等式（U21）。

**期望分视角的策略含义**：完成 checkpoint-1 的全局价值 ≈ 30-50 分（近乎每任务），而最后 40 分（插入类）成功率提升 1pp 的边际分 = 0.4 分/任务。当工程预算有限时，**抓取段的可靠性 > 插入段的精度**——这正是 v0.2 主押 C10 的定量依据。

## 6. 实验设计（E1-E6 沿用 v0.1，新增）

| 编号 | 实验 | 设置 | 指标 | 验证对象 |
|---|---|---|---|---|
| E7 | C9 回归场校准 | 10 条数据集 episode 回放 | FK 对齐误差、IK 失败率、界限覆盖率 | U20/C9 |
| E8a | 单目深度基准 | Depth Anything V2 对数据集腕部图像 vs 回放真值（物体已知尺寸） | 桌面尺度绝对误差(cm)、失败率（透明/金属） | C10 前提 |
| E8b | 抓取锚定离线评测 | 对数据集抓取时刻帧：锚定 vs 原位姿，以数据集实际抓取位姿为参考 | 旋转误差降幅、平移保持度、锚定触发率 | U19 |
| E9 | checkpoint 分类器 | 官方表 + 自动切片标注，留出 episode 验证 | 达成检测 F1、干扰后回退正确率 | U18/C2/C11 |
| E10 | 调度回放 | F14 干扰场景离线模拟（挪动已抓物体） | 干扰后得分保留率 vs v0.1 盲重试 | U21/U22 |

**更新排期**（周）：W1-2 数据+转换链（E2 前半）；W3 C9 回归场（E7）+ E8a 深度基准（**决策门**：误差>5cm 则 C10 降级为旋转修正）；W4-5 C1 微调 + E1 冒烟；W6 提交 v0（C1+C5+C3）；W7-8 C2/C11（E9）+ C10（E8b）+ C7（E10）；W9 提交 v1；W10+ C4 离线预演（视预算）。

## 7. 创新点清单表（v0.2，跨轮迭代表）

| 编号 | 名称 | 一句话 | 增益轴 | 成本 | 主要风险 | 状态 |
|---|---|---|---|---|---|---|
| C1 | UnifoLM-VLA-0 微调 | 官方同构 VLA 基座 + 32 任务数据 | 全部 | 2-4×GPU×周 | 本体细节差异 | **进行中** |
| C2 | 回合记忆+官方 checkpoint 注入 | score_steps 表免费替代 VLM 分解 | B1/B6 | 低 | 未见物品下分类漂移 | **深化完成** |
| C3 | 双层可行性投影 | URDF 解析层 + 数据统计层 | B3/B5 | 低 | 版本差异 | **深化完成** |
| C4 | world model（收敛） | 仅离线干扰预演 + 触发式前瞻 | B2/B4 | 中 | 推理速度/许可 | **修剪后保留** |
| C5 | 自适应 chunk+延迟工程 | 开环度随状态调度 | B5 | 低 | 调度抖动 | **进行中** |
| C6 | 视频生成增广 | （冻结） | B2 | 高 | 生成质量 | **冻结** |
| C7 | 感知重试回路 | C10 重定位 + U22 辅助手保持 | B4 | 中 | 遮挡下重定位失败 | **深化完成** |
| C8 | 双系统规划 | （并入 C2/C11；VLM 仅兜底表匹配） | B1 | 低 | — | **修剪并入** |
| C9 | 仿真回归场 | MJCF 回放+IK 门+延迟注入 | 全部（工程） | 1 人周 | 仿真-真机差异 | **新增，P0** |
| C10 | RGB 抓取先验锚定 | 单目深度→对立候选→旋转修正，语义归模型几何归规划 | **B2（30-50分块）** | 中 | 深度尺度漂移 | **新增，本轮主押** |
| C11 | 得分点感知调度 | 期望分-回吐风险决策函数 | B6+B4 | 低（共享 C2） | 达成检测错误 | **新增** |

## 8. 下轮迭代入口

1. 抓全 32 个 info.json → 「得分点×泛化类型」分值暴露矩阵（验证 C10 分值面与 U22 的双手任务清单）。
2. E8a 结果 → C10 深度路线定案（单目 vs 双高位相机立体）。
3. E7 后回填 U20 界限数值与 C7 干扰注入测试集。
4. 榜单公开 → 校准 W1/B1-B6，重排 P0-P3。

【一句话押注】当前最值得押注的创新点：**C10 RGB 抓取先验锚定**——官方得分点结构实证抓取段占每任务 30-50 分且直接暴露于未见物品泛化，用「平移归 VLA 语义、旋转归解析几何」的锚定方式以中低成本直击最大分值块。
<!-- ARTIFACT:END -->
