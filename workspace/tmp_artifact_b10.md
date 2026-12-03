# UniBot 创新产物 · SimForge-VLA（仿真预锻 / 模块化 LoRA 组合库 / 迁移校准矩阵 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 OpenSkill-VLA（UB-B9）线上推进，开启「SimForge-VLA」子线；整体覆盖上轮产物，继承全部骨架资产；依据本轮实时核实（F-B1001..F-B1006）把官方 Isaac Lab 仿真平台与官方 LoRA 训练代码两条新证据落成方案，并诚实修正两处继承记录（EmbSpatial 转录错误、WMA-0 许可元数据不一致）。主清单每点含动机、差异、可行性、资源、步骤与风险。

### 0.1 本轮新增核心点

**IP-B1001 SimForge 仿真预锻流水线（本轮主投注；落地 B9 的 Evaluate_Sim 抽象为具体官方平台）**
- 动机：F-B1001 官方 unitree_sim_isaaclab 平台 DDS 同构真机（策略代码零协议改写）+ 数据生成/回放/验证内置 + sysid 真机标定链；F-B906 五泛化场景官方点名，恰为 sim 中最廉价的扰动类型；F-B1005 官方 sim 数据集族 6 个（官方 sim 数据血统存在）；F-B1004 WMA-0「仿真引擎」获模型卡背书。头部 <30% 的瓶颈是泛化扰动覆盖不足，真机扰动数据边际成本极高、sim 边际成本趋零。
- 与现有方案差异：B9 Evaluate_Sim 是抽象双源校准（无具体平台）；e-B90 是图像级离线扰动（无物理交互）；本点落地为官方 Isaac Lab 平台上的**物理级五场景扰动合成器 + 部署预门**，且 sim-real 动力学差距由官方 sysid 标定链收敛（官方工具背书，非自建黑箱）。
- 三级使用（纪律分级）：**L0 SimEval 评测门**（默认启用）：32 任务 × 五扰动随机化器 × 3 种子，每轮飞轮部署前先过，零真机消耗；**L1 辅助模块数据工厂**：sim 扰动数据仅训练人手检测器 / 干扰物掩码头 / 前景分割（均为辅助模块，不碰策略主干数据纪律）；**L2 策略侧预训练**（默认关闭，待 Q-B1001 澄清后评估，含重加权门禁）。
- 五场景随机化器（对齐 F-B906 官方口径）：a) 位置：目标/容器位姿 ±10cm 重采样；b) 干扰物：1–3 个随机物体投放工作区（几何+外观随机）；c) 背景：桌面纹理/HDRI/光照置换（ episode 互采同分布）；d) 未见物品：32 任务物品留出法 + 资产库注入（形状/质量/摩擦随机）；e) 人为干扰：脚本化人手轨迹入侵（限速轨迹锥 + 双帧确认协议与 B9 一致）。
- sim-real 对齐三件套：①官方 sysid（臂激励→关节延迟/armature/摩擦/偏置辨识→写回 sim）→ 动力学对齐；②光度对齐 ColorTransfer（sim 渲染帧直方图匹配真机帧）；③D_sr 门（共享冻结编码器 φ 上 MMD ≤ δ 才允许 sim 组件上岗）。
- 所需资源：环境搭建 1.5 天 + 32 任务场景映射 2 天 + 扰动器 1 天 + sysid/光度对齐 0.5 天 + e-B100 0.5 天；算力 headless 渲染 ~50 GPU·h 一次性跑通协议，之后每轮 ~0.5h。
- 落地步骤：①装环境+拉资产（auto_setup_env g1d）→②映射 32 任务到 home 场景（物体/容器/布局参数化）→③写五随机化器+种子协议→④真机 sysid 标定（有真机时段时）或先用官方默认 sysid→⑤e-B100 校准 D_sr 与排名相关性→⑥接入 Algorithm 21 作 L0 门。
- 风险：sim-eval gap（R-B1001，本轮最大）；渲染视觉差距给辅助模块引入捷径（R-B1005，靠 L1 边界 + 光度对齐）。

**IP-B1002 模块化 LoRA 组合库（本轮主投注；激活 B9 预埋「模型合并/模块化 LoRA 组合」，官方代码路径）**
- 动机：F-B1002 官方 LoRA 微调代码（VLM/DiT 双骨干独立、adapter-only checkpoint、24GB 单卡）；32 任务异构（双手协调 vs 精细插入 vs 可形变折叠），共享全参微调存在梯度干扰；榜单按平均分，需要「哪些任务该多分容量」的结构化答案——由 IP-B1003 迁移矩阵提供。
- 与现有方案差异：B9 技能 token=输入侧模块化（软先验、单权重内）；本点=权重侧模块化（训练期分化、部署前硬合并）；两者双轨并存不冲突。不做在线路由/MoE（单权重红线）。
- 结构：任务族 F1–F5（由迁移矩阵聚类定界，初始先验：F1 双手协调 handover/bag/pour、F2 精细插入 insert/peg/network-port、F3 抓放 stack/organize/pack、F4 可形变 fold/wipe/erase、F5 工具类 tools/pencilbox/charging）各训 LoRA（rank 16，官方 target_modules：DiT 的 to_q/k/v/out 等）+ 场景适配器 G1–G5（rank 4，各对齐 e-B90/SimEval 对应扰动臂数据）+ 基座全参微调 W_0（B8/B9 主线不变）。合并：TIES 符号共识（trim τ=0.2、 consensus γ、scale λ_f 扫描）→ 单权重 → int4。
- 训练配置：冻结 VLM + LoRA 动作头（官方推荐省显存配置）；VLM 侧 LoRA 仅在 e-B101 消融显示收益≥1pt 时启用（避免与 ER-1 副脑语义通道重复建设）。
- 所需资源：族划分 0.5 天（复用 B9 技能库统计）+ LoRA 训练 1.5 天（5 族 × 24GB 单卡可并行，官方脚本）+ TIES 管线 1 天 + e-B101 0.5 天。
- 落地步骤：①迁移矩阵聚类定族→②按族切数据训 LoRA→③场景适配器（SimEval/e-B90 扰动数据，L1 级）→④TIES 合并+逐任务回归门禁→⑤int4 部署替换 checkpoint（在线代码零改动）→⑥B303 登记 adapter 版本谱系。
- 风险：合并干扰（R-B1002）；族边界错误（R-B1003，靠 e-B102 验证矩阵可预测性）。

**IP-B1003 跨任务迁移矩阵与负迁移防火墙（Task-Transfer Matrix & Firewall）**
- 动机：32 任务固定、单任务数据量不均；B9 技能库已把「任务共享了什么」显式化（技能使用直方图 H_i 现成）；迁移决策目前凭直觉，需要量化结构 + 防线。
- 与现有方案差异：通用多任务学习不做竞赛级防火墙；本点把防火墙做成硬约束（逐任务回归门禁≥base−0.5pt，违者自动回滚到模块级版本，B303）。
- 结构：M[i][j]=cos(H_i,H_j)（技能使用直方图，来源：B9 库检索日志 + B307 归因）；C=ConnectedComponents(M≥θ_m) 定族；容量/数据分配规则：高 M 簇共享 LoRA、孤立任务得专属容量或增强优先级；T-B1002 WLA 零样本探针给每任务「迁移效率」初值（零样本成功率高的任务少投、低的任务多投并检查是否属於能力边界而非数据不足）。
- 所需资源：矩阵构建 0.5 天（纯统计）+ 探针 0.5 天 + e-B102 0.5 天。
- 风险：直方图稀疏导致矩阵噪声（M 估计用 Dirichlet 平滑 + 最低 episodes 门）；相关性不达标则降级为「仅分配建议、不自动执行」（e-B102 门禁）。

**IP-B1004 模块契约与退化链（Module Contract & Degradation Chain；工程点，低成本高杠杆）**
- 动机：三层模块化（数据/能力/辅助）+ B9 多重条件门使退化路径成为必需品；无契约的模块化=技术债。
- 结构：每模块登记五元组 {输入 schema, 输出 schema, 延迟预算 P99, 失败模式, 退化路径, 版本}；CI 契约测试（形状/dtype/延迟/退化触发）部署前必跑；四条退化链硬接线：ER-1→OV-Obj→几何先验；技能条件化→纯 VLA（B9 已有，纳入契约）；LoRA 库→base 全参权重；sim 组件→identity（L0/L1 全部可关）。B303 注册表从「模型版本」升级为「模块版本谱系」。
- 所需资源：1 天（多为 B303 重构）。风险：工程复杂度（R-B1004）——契约测试全自动化，无新增在线组件。

**IP-B1005 迁移校准探针套件（Transfer Calibration Probes；扩展 B9 T-B901）**
- T-B1001（ER-1 域差：32 任务抽帧点命中率/mAP，继承 B9）+ **T-B1002（WLA 零样本迁移效率：32 任务 × 零样本成功率 + 失败模式分类，产出迁移效率地图）** + **T-B1003（sim-real gap：10 任务 sim/real 配对，D_sr + sysid on/off 消融）** + **T-B1004（LoRA 合并干扰：两两族合并的回归率扫描）**。
- 规则：任何迁移组件（ER-1 / WLA / sim / LoRA 合并产物）上线前必过对应探针；探针结果写入 B303 归因并驱动模块开关（探针不达标→降级到退化链下一级）。

### 0.2 继承点状态（不推倒重来；含诚实修订）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B901 技能 token 检索库 | 保留 | 与 LoRA 库双轨：输入侧模块化不变；其使用直方图升级为迁移矩阵输入（IP-B1003）；e-B91 门禁不变 |
| IP-B902 ER-1 空间推理副脑 | 保留 | EmbSpatial 修正 88.9（F-B1003）证据更强；纳入契约退化链（ER-1→OV-Obj→几何）；T-B1001 探针先行不变 |
| IP-B903 五泛化对策矩阵 | **升级** | 评估源从纯 e-B90 离线扰动升级为 SimEval（物理级）+ e-B90（图像级）双源互证；五机制不变 |
| IP-B904 ER-Flow mask 蒸馏 | 保留 | 主教师不变；WMA-0 第二教师仍离线缓议（新增 Q-B1003 许可口径澄清） |
| IP-B905 技能级飞轮 v3 | **升级** | Algorithm 21 前插 SimEval L0 门；归因粒度升级到模块级（契约注册表） |
| IP-B906 社区资产杠杆 | 保留 | 新增：官方 LoRA 代码 / 官方 sim 平台 / GGUF 量化链路 |
| IP-B801 固定形状守卫分块 | 保留 | 全部不变（T_a=8/h 调度/守卫后缀） |
| IP-B802 目标相对位姿接地 | 保留 | 相对表示与官方 eval 文档「native relative representation」口径一致（F-B1002），互为印证 |
| IP-B803/B804/B805、B701/B702/B703 | 保留 | 同 B9 状态；B702 动作头即 LoRA 注入目标（官方 action_model=target_modules 覆盖 DiT） |
| IP-B601 OV-Obj 备胎 / B501 R-MPC / B502 部署栈 / B503 规格工厂 | 保留 | B503 TaskSpec 增 sim_config（随机化器种子/强度）、lora_config（族/adapters/合并参数）；B502 部署栈增 SimEval 预门检查项 |
| IP-B303 多端口/B306/B307 | **升级** | 模块级版本谱系与契约注册表；归因器增：LoRA 族贡献度、SimEval-e-B90 排名相关性、D_sr 轨迹 |
| 其余 B101/B203/B204/B401/B404/B405/B406/B304 | 保留 | 全量继承 |

### 0.3 本轮修剪（明确不做）

- **L2 策略侧 sim 预训练**：待 Q-B1001 澄清；澄清前 sim 数据只进 L0 评测与 L1 辅助模块——策略主干数据纪律（官方 32k + 真机飞轮）不动。
- **在线动态适配器切换 / MoE 路由**：单权重红线；一切分化在离线 TIES 合并后消除。
- **自建仿真器**：官方平台足够（DDS 同构+sysid 背书）；自建高成本低可信度，砍。
- **NeRF/3DGS/视频生成资产工厂**：算力大、与 Q-B602 图像生成争议同族；用参数化物体资产+官方 USD 资产替代。
- **VLM 侧 LoRA 默认启用**：与 ER-1 副脑语义通道功能重叠；仅 e-B101 证明 ≥1pt 收益才开。
- WMA-0 在线 rollout、大幅重训 WLA 主干、事件相机、力觉传感器、在线适应：维持既有修剪。

## 1. 赛事事实核查表（增量，检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B1001 | 官方 unitree_sim_isaaclab（Isaac Sim 6.2 + Isaac Lab 3.0）：G1-D（Dex1/Dex3）/g129；DDS 话题与真机同构（domain 1）；数据采集/回放/生成/模型验证；Sim Launcher 真机标定（臂激励→sysid 辨识→sim 回放验证）、任务创建、agent/MCP；headless --no_render + Docker；资产 HF unitree_sim_isaaclab_usds；home/supermarket/factory 场景 | github.com/unitreerobotics/unitree_sim_isaaclab README（live） | 新增 |
| F-B1002 | 官方 unifolm-wla 训练仓库（Apache-2.0）：WLA-1.0-Base 微调（VLM 冻结、DiT 动作头+状态投影器、默认单 24GB GPU）；**官方 LoRA**（双骨干独立 trainer.lora、target_modules 全列、adapter-only checkpoint、冒烟测试）；从头训练可选 ER-1/ER-Flow 底座；msgpack 动作服务器（Dex1 动作空间）；eval 脚本对照原生相对表示 | github unifolm-wla docs/train_action_expert_en.md（live） | 新增 |
| F-B1003 | ER-1-4B 卡全文复抓：**修正 B9——EmbSpatial=88.9（B9 误记 73.1）**、RoboSpatial=73.1；开源 7 项第一确认（RefSpatial 61.7/Where2Place 82.0/Pixmo-Point 73.8/BLINK 93.4/VSR 88.1 等）；RoboVQA 62.4/CV-Bench 88.6/Ego-Plan2 55.1/ERQA 50.0 | HF UnifoLM-ER-1 卡（live） | 新增（含修正） |
| F-B1004 | WMA-0-Dual 卡正文 CC BY-NC-SA 4.0，**但 YAML 元数据 tag 为 apache-2.0（元数据不一致，诚实登记）**；双功能（仿真引擎+策略增强）再确认；WMA-0-Base 现 gated:auto | HF WMA-0-Dual 卡 + models API（live） | 新增（含不一致登记） |
| F-B1005 | 官方 org 190+ 数据集：sim 数据集族 6 个（PickPlaceCylinder/PickPlaceRedBlock/StackRygBlock _Sim、DiverseManip_Single/DualArm_128x128/256x256）；真机族 Dex1（110+）/Dex3/WBT（Brainco/Inspire）/Z1/五指；unibot-v1-challenge 仍 gated（匿名 401） | HF API（live） | 新增（深化 B9 F-B904） |
| F-B1006 | 生态：unitree_robotskills 官方技能框架（写技能即加任务、前沿 AI 模型驱动）；unitree_mujoco/rl_lab/rl_mjlab/pybullet 官方 sim-RL 家族；unifolm-vla（658★）/unifolm-world-model-action（1172★）活跃 | GitHub org API（live） | 新增 |
| 复核无变更 | 挑战赛页（32 任务/32k/169h/步骤分 100/预约制/实时上榜）；README §1–§6 逐字未变（接口/token/N 端口/并发隔离/可信度条款）；排行榜 Coming Soon；新闻五场景+DAPTO 2 | unibot.unitree.com、raw.githubusercontent.com、news.qq.com（live） | 继承复确认 |
| 继承 | F-B901..F-B907、F-B801..F-B806、F-B601..F-B706 全量（红线条文仍在飞书手册，F-B705 维持继承状态） | — | 继承（F-B901 按 F-B1003 修正） |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B1001 | sim DDS 同构真机（F-B1001） | 策略服务代码 sim/real 原位复用；SimEval 预门与真机预约流程同构化（同一 PolicyService 接口） |
| D-B1002 | 官方 sysid 标定链（F-B1001） | sim-real 动力学差距从「不可控」变「可测量」：D_sr 门 + sysid on/off 消融（e-B100） |
| D-B1003 | 官方 LoRA adapter-only checkpoint（F-B1002） | adapter 几 MB 级 → B303 全量留档、模块级回滚、TIES 离线合并、在线零改动 |
| D-B1004 | 官方 sim 数据集族（F-B1005） | L1 辅助模块管线可先以公开 sim 数据预演，不等 gated 数据获批（R-B906 缓解升级） |
| D-B1005 | 排行榜无公开数据行（继承 F-B905） | 竞争情报缺失期延续：SimEval 自建门 + e-B90 双源成为内部唯一可比基准，价值上升 |
| D-B1006 | 官方 eval 对照「原生相对表示」（F-B1002） | 与 B802 相对位姿接地同构，互为印证；技能库 E_pre/属性先验可复用相对表示通道 |
| D-B1007 | EmbSpatial 88.9 修正（F-B1003） | ER-1 三维空间理解强于 B9 记录；未见物品臂（属性库）与位置臂（指代解析）置信度上调 |
| D-B1008 | WMA-0 元数据不一致（F-B1004） | 合规登记双口径并请求澄清（Q-B1003）；激活路径前仅用「仿真引擎」用途（官方正文背书） |

## 3. 形式化定义

### 3.1 符号（在 UB-B9 §3.1 基础上新增）

- **sim 扰动算子**：g∈G=G_pos∪G_distract∪G_bg∪G_novel∪G_human；SimEval 协议 E_sim={(task_i, g_j, seed_k): i∈[32], j∈五场景, k∈3 种子}；每格 ≥10 episodes。
- **sim-real 差距**：D_sr = MMD({φ(o)}, {φ(o_sim)})，φ 为冻结共享编码器（VLA 感知干第一层）；光度对齐 C_phot(I_sim)=HistMatch(I_sim, hist(I_real_batch))。
- **LoRA 组合库**：ΔW_f=B_f A_f（族 f∈F1..F5，rank 16）、ΔW_g（场景适配器 g∈G1..G5，rank 4）；合并 W = W_0 + Σ λ_f·TIES_{τ,γ}({ΔW_f}) + Σ λ_g·TIES_{τ,γ}({ΔW_g})，TIES：trim(τ=0.2)→符号共识→一致均值。
- **迁移矩阵**：H_i = 技能使用直方图（B9 库检索日志 + B307 归因，Dirichlet(α=0.5) 平滑）；M[i][j]=cos(H_i,H_j)；C=ConnectedComponents({(i,j): M[i][j]≥θ_m})，θ_m 初值 0.6（e-B102 扫描）。
- **防火墙**：FW(W_new)：∀i∈[32]，succ_i(W_new) ≥ succ_i(W_ref) − 0.5pt，否则回滚 W_new 中贡献模块（按 adapter 版本谱系二分定位）。
- **L1 辅助模块 sim 训练**：检测器 D_h、掩码头 M_d、分割 S_f 各自 L_aux(θ_aux; D_real ∪ C_phot(g(D_sim)))，λ_sim:L1 混合比 ≤0.5 起扫。
- **L2 预留（关闭）**：L_inv = KL(π_θ(·|o_clean) ‖ π_θ(·|g(o_clean)))@匹配状态——仅 Q-B1001 澄清后评估。
- 继承：技能原语库 S / RVQ 五组 / 检索与条件化 / ER-Flow mask 蒸馏 / ER-1 副脑双通道 / Q_score v3 / 守卫分块与 κ 八信号 全量（UB-B9 §3.1）。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ,Ω} E_{D_quality}[1{success} + λ·Σ_k w_k·1{得分点 k 达成}] + β·E_{D_var}[1{success}] + γ·Σ_{g∈五场景} ρ_g·1{succ_g}
s.t. 单权重单策略（LoRA 离线 TIES 合并后部署；技能 token=输入特征；ER-1/ER-Flow/sim 组件=辅助模块）；T_a=8 固定、每次调用延迟 P99 ≤40ms；对齐/插入相位 h≤3；ER-1 不进主路径；技能检索软先验+置信门+post_check+30% dropout；sim 数据 L0/L1 使用（L2 关闭待 Q-B1001）；LoRA 合并后逐任务防火墙 ∀i Δsucc_i≥−0.5pt；SimEval 仅预门不替代真机计分；D_sr≤δ 才允许 sim 组件上岗；背景自增强仅官方帧；WMA-0 仅离线可选第二教师；R-MPC / 轻量化 / 规格工厂继承约束；人手安全硬约束最高优先级。

训练分解（新增㉘㉙㉚；①..㉗继承 UB-B9）：
㉘ 族 LoRA：min_{B_f,A_f} Σ_{i∈C_f} L_BC+IQL（冻结 W_0 主干与 VLM；官方脚本路径）；
㉙ 场景适配器：min_{B_g,A_g} Σ L(π; D_g^sim∪D_g^eb90)（L1 数据纪律）；
㉚ TIES 合并：W ← W_0 + Σ λ_f·TIES(ΔW_f) + Σ λ_g·TIES(ΔW_g)，λ 扫描满足 FW。

### 3.3 算法伪代码

**Algorithm 19'：在线推理核心——零改动声明**：SimForge-VLA 的部署形态 = GeoChunk 全栈（B9 Algorithm 19 逐字不变）+ 合并后单权重 int4 checkpoint 替换。模块化设计的目标即「在线无新组件」：技能检索/ER-1 异步预取/人手预判/守卫后缀全部维持 B9 实现；LoRA 已在离线合并进权重，get_action 无感。契约测试 CI 保证 checkpoint 替换前后 I/O schema 逐位一致。

**Algorithm 22: SimForge 管线（一次性搭建 + 每轮复用）**

```
# 一次性（~5 天并行）
env ← auto_setup_env(unitree_sim_isaaclab, robot=g1d, headless)      # F-B1001
for task in 32_tasks: SceneMap[task] ← MapTo(home_scene, 官方任务规格: 物体/容器/目标布局参数化)
G ← {G_pos(±10cm), G_distract(1–3), G_bg(纹理/HDRI 互采), G_novel(留出物品+资产), G_human(限速轨迹锥)}
sysid ← ArmExcite(真机) →辨识(延迟/armature/摩擦/偏置) →写回 sim    # 有真机时段时; 否则官方默认
# 每轮（L0 门, ~0.5h GPU）
for (task, g, seed) in E_sim:
    traj ← Rollout(PolicyService(W_candidate), sim(task, g, seed))   # DDS 同构, 代码复用
    score_sim[task,g] ← StepScore(traj)                              # 对齐官方步骤分口径
if Mean(score_sim) ≥ gate_L0 ∧ NoRegression(score_sim, W_ref, 0.5pt): pass  # 预门通过才预约真机
# 校准（一次性 + 滚动）
D_sr ← MMD(φ(o_real_batch), φ(o_sim_batch));  I_sim' ← C_phot(I_sim)
ρ ← Spearman(rank(score_sim), rank(score_eB90 ⊕ score_real_when_available))   # e-B100
# L1（辅助模块）
D_h, M_d, S_f ← TrainAux(D_real ∪ C_phot(g(D_sim)), λ_sim≤0.5)       # 不碰策略主干
```

**Algorithm 23: LoRA 组合库与 TIES 合并（每轮飞轮后）**

```
F ← Clusters(M ≥ θ_m)                          # IP-B1003 迁移矩阵定族（初版用先验五族）
for f in F:  ΔW_f ← LoRA_Train(W_0, D_official[f], rank=16, 冻结VLM)   # 官方脚本
for g in 5场景: ΔW_g ← LoRA_Train(W_0∪ΔW_{family(g)}, D_g^{sim∪eb90}, rank=4)
for τ,γ,λ in grid:
    W ← W_0 + Σ_f λ_f·TIES_{τ,γ}(ΔW_f) + Σ_g λ_g·TIES_{τ,γ}(ΔW_g)
    if FW(W) ∧ Mean(succ(W)) ≥ base+2pt: W* ← W; break
W* ← int4(W*); B303.Register(adapters, merge_params, per_task_gates)   # adapter 谱系全留档
```

**Algorithm 24: 迁移矩阵构建与防火墙（每轮滚动更新）**

```
H ← Normalize(技能检索日志 + B307 归因, Dirichlet(0.5))
M ← cos(H_i, H_j);  C ← ConnComp(M≥θ_m)
分配: 高M簇→共享LoRA容量; 孤立任务→专属容量/增强优先 (参考 T-B1002 零样本地图)
防火墙: after any merge/update: for i in 32: if succ_i < succ_i^ref − 0.5pt:
    rollback(二分定位贡献模块, B303 谱系);  log(负迁移事件)
矩阵校准: ρ_M ← Spearman(M[i,:], 实测微调增益向量);  if ρ_M < 0.6: 降级为建议模式
```

### 3.4 复杂度

| 项目 | UB-B9 | UB-B10 (SimForge-VLA) | 说明 |
|---|---|---|---|
| 每次调用延迟 | ≤40ms | **不变（零改动）** | LoRA 合并进权重；无新在线组件 |
| 每轮飞轮 | 单卡 3–4h | **+LoRA 训练 ~2h（可并行）+SimEval ~0.5h** | L0 门先于真机预约 |
| 一次性工程 | — | sim 环境+场景映射+扰动器 ~5 天；LoRA 库+TIES ~3 天；矩阵/探针/契约 ~2.5 天 | 并行 ~7 天 |
| 算力一次性 | ER-1 批推理 170 GPU·h | **+sim 跑通 50 GPU·h + T-B1002 探针 ~20 GPU·h** | A100/4090 集群均可 |
| 显存 | 主模型 int4 + ER-1 int4 2.5GB | 不变 | 合并权重与 B9 同形状 |
| 评估 | sim 抽象 + e-B90 | **SimEval（物理级）+ e-B90 双源 + D_sr 轨迹** | ρ 校准后 SimEval 为主 |
| 风险面 | R-B901..R-B907 | +R-B1001..R-B1004（核心是 sim-eval gap） | 全部有量化门禁 |
| 合规 | 单权重 | 单权重（LoRA 离线合并）；sim L0/L1 纪律 | 红线零接触 |

### 3.5 正确性论证（简版命题）

- **P-B1001（迁移矩阵可预测性）**：若 M 由技能使用直方图构造且技能库检索准确率≥90%（e-B91 门禁传递），则 M 排名与实测微调增益秩相关 ρ_M≥0.6。∎（e-B102）
- **P-B1002（合并不劣化）**：TIES 符号共识 + trim 去除小幅度冲突 + FW 逐任务门禁 ⇒ 合并权重全任务集 ≥ base+2pt 且逐任务 ≥ base−0.5pt。∎（e-B101）
- **P-B1003（SimEval 预门有效性）**：若 ρ(SimEval 排名, 真机/离线双源排名)≥0.6，则 L0 门拒绝的版本在真机上劣于基线的概率显著下降（门只收紧不放松，最终裁决仍归真机）。∎（e-B100）
- **P-B1004（L1 sim 数据不伤真实性能）**：sim 数据仅进辅助模块（人手/掩码/分割）且 λ_sim≤0.5 + 光度对齐 ⇒ 非扰动场景主指标回归 ≤0.5pt。∎（e-B103）
- **P-B1005（契约退化闭合）**：每模块五元组登记 + CI 契约测试 ⇒ 任意模块失效时存在已测试的降级路径且主路径 schema 不变。∎（契约测试报告）
- **P-B1006（在线零改动）**：LoRA/合并/sim 全部离线收敛为 checkpoint 替换 ⇒ get_action 延迟分布与 B9 逐位一致。∎（Algorithm 19' + 契约测试）
- 继承 P-B901..P-B906、P-B801..P-B807 全量（R-B801 盲窗-精度工作点、R-B901 ER-1 域差仍为最高优先级）。

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B1001（本轮最大）** | **SimEval 排名不可信（sim-eval gap）：渲染/动力学差距使预门误判，L1 数据引入视觉捷径** | ①e-B100 双源校准 ρ≥0.6 才上岗，SimEval 永远只做预门；②sysid on/off 消融量化动力学贡献；③光度对齐+D_sr 门；④L1 仅辅助模块、λ_sim≤0.5；⑤契约一键降级 sim 组件 |
| R-B1002 | LoRA 合并干扰（族间梯度方向冲突被平均放大） | TIES 符号共识+trim；迁移矩阵先验分组（P-B1001）；FW 逐任务门禁+二分回滚 |
| R-B1003 | 族边界错误（先验五族与实际技能共享结构不符） | e-B102 先验证矩阵可预测性再定族；θ_m 扫描；不达标降级建议模式 |
| R-B1004 | 模块化工程复杂度（契约/谱系/回滚链路） | 契约测试全自动 CI；无新增在线组件；先落地两条最高价值退化链 |
| R-B1005 | sim 渲染捷径（辅助模块学(sim 特有)伪影） | L1 边界+光度对齐+D_sr 门+真实小样本微调混合 |
| R-B1006 | 32 任务场景映射工作量大（低各自视觉细节） | 参数化模板+官方 USD 资产；首版只映射 10 代表任务跑通协议，其余渐进（TODO 官方也在加场景） |
| R-B1007 | 继承风险维持 | R-B901..R-B907、R-B801..R-B807 全量维持（R-B901 ER-1 域差探针 T-B1001 仍先行） |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| **e-B100** | **sim-real gap 与 SimEval 校准**：10 代表任务 sim/real 配对；D_sr 度量；sysid on/off；光度对齐 on/off；SimEval 排名 vs e-B90 离线扰动排名（+可获时真机结果）Spearman ρ | 对齐后 D_sr 降幅 ≥50%；ρ≥0.6 才允许 SimEval 作 L0 门 |
| **e-B101** | LoRA 组合库消融：{单全参微调, 按族 LoRA, 族+场景适配器} × {TIES, 平均, 不合并} × λ/τ/γ 扫描；VLM-LoRA on/off | 合并后全任务 ≥ base+2pt、逐任务 ≥ base−0.5pt、不低于最佳单适配器 −1pt |
| **e-B102** | 迁移矩阵验证：M 预测 vs 子集训练实测增益（训练留出任务族、测兄弟任务）秩相关；负迁移注入测试（故意错分组→防火墙捕获率） | ρ_M≥0.6；防火墙捕获率 100%（注入场景） |
| **e-B103** | 五场景 sim 预锻（L1 级）：sim 扰动训练的人手检测器/干扰物掩码/前景分割 vs 仅真机数据；注入 B9 五机制后 e-B90 分臂成绩 | 干扰物/人手臂 +4pt 且其余回归 ≤0.5pt（对齐 B9 P-B905/P-B906 门禁） |
| **e-B104** | T-B1002 WLA 零样本探针：32 任务零样本成功率+失败模式分类 | 产出迁移效率地图；指导族容量分配；零样本 <5% 的任务标记「能力边界候选」单独归因 |
| 继承 | e-B90（降级为交叉验证臂）/e-B91/e-B92/e-B82'/e-B74'' 及 B8 全部 | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| SimForge 平台+映射+扰动器（IP-B1001） | 5 天（并行）+ 50 GPU·h 一次性 |
| LoRA 库+TIES 管线（IP-B1002） | 3 天（含 e-B101）+ 每轮 ~2h |
| 迁移矩阵+探针+契约（IP-B1003/1004/1005） | 2.5 天（含 e-B102/e-B104） |
| 每轮飞轮 | 单卡 3–4h（B9）+ ~2h LoRA + ~0.5h SimEval |
| 评估每轮 | GPU 集群 ~4.5h（sim 2h + SimEval 0.5h + WMA 1h + e-B90 0.5h + 五场景 0.5h） |
| 继承 | 沿用 UB-B9 预算（ER-1 批推理 170 GPU·h 已计入 B9） |
| 总周期 | 离线 7–9 周（+1 周：sim 平台与 LoRA 库；SimEval 若 ρ<0.6 则降级为诊断工具，顺延 0.25 周） |

## 6. 官方测试节奏（更新）

①–⑥沿 B9（安全保底→三大头→感知栈→GeoChunk 完整栈→OpenSkill 完整栈）；⑦起部署 **SimForge-VLA 完整栈**：OpenSkill 全部（分块+检索+副脑+五机制+飞轮 v3）+ 合并后 LoRA 单权重 + SimEval L0 预门（每次预约真机前先过）+ 模块级契约测试；每次测试间隙执行 Algorithm 21（前插 SimEval 门）+ Algorithm 23/24；B303 登记表新增：adapter 版本谱系与逐任务门禁结果、SimEval-e-B90-真机三方排名相关性、D_sr 轨迹、LoRA 族贡献度、防火墙触发与回滚事件。

## 7. 待官方澄清（继承 + 新增）

- **Q-B1001（新增）**：仿真生成数据（官方 sim 平台自产扰动 episodes）用于策略主干训练是否允许（当前自律为 L0 评测/L1 辅助模块，L2 关闭）；SimEval 预门结果是否影响评测流程（预期无影响，仅内部使用）。
- **Q-B1002（继承 Q-B902）**：官方公开真机数据集族用于辅助模块训练与校准的边界。
- **Q-B1003（新增）**：WMA-0 系列模型卡元数据（tag apache-2.0）与正文（CC BY-NC-SA 4.0）不一致，以何者为准（影响第二教师合规登记口径；赛事非商业场景两者皆可用，仍请求书面澄清）。
- 继承：Q-B901（开源辅助模块申报）、Q-B905（Q-B802 世界模型策略增强+动态 T_a）及 Q-B601/Q-B602/Q-B603/Q-B611/Q-B701/Q-B702/Q-B401..Q-B405 全量。

## 8. 来源清单（本轮增量 + 继承，检索日期 2026-12-03）

1. github.com/unitreerobotics/unitree_sim_isaaclab README 全文（Isaac Lab 官方平台：DDS 同构/sysid 标定/数据生成/headless/Docker/资产）→ F-B1001
2. github.com/unitreerobotics/unifolm-wla README + docs/train_action_expert_en.md 全文（官方微调/LoRA/从头训练/服务器/eval）→ F-B1002/D-B1006
3. huggingface.co/unitreerobotics/UnifoLM-ER-1 模型卡全文（16 基准全表）→ F-B1003（含 EmbSpatial 修正）
4. huggingface.co/unitreerobotics/UnifoLM-WMA-0-Dual 模型卡全文 + models API（许可不一致/gated:auto）→ F-B1004
5. huggingface.co/api/datasets?author=unitreerobotics（190+ 全量清单：sim 族 6 个/真机族/gated 探测 401）→ F-B1005
6. api.github.com/orgs/unitreerobotics/repos（org 全仓清单：robotskills/mujoco/rl_lab/pybullet 等）→ F-B1006
7. unibot.unitree.com challenges.html / leaderboard.html（live：32 任务/32k/169h；排行榜 Coming Soon）→ 复核无变更
8. raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（§1–§6 全文复抓逐字未变）→ 继承
9. news.qq.com/rain/a/20260710A09S2Q00（五泛化场景/DAPTO 2/32k 复核）+ 凤凰网 tech.ifeng.com/c/8ueO0H1KMK7、搜狐、网易、zhizaozx.cn（DDG 检索交叉确认，无新进展）→ 继承复确认
10. 继承：UB-B6/B7/B8/B9 来源 1–10（HF 数据集、模型卡、info.json、unifolm-wla 项目页等）

## 9. 下轮预告与押注

- 优先深化：e-B100 SimEval 校准（决定 IP-B1001 的 L0 门资格——一切 sim 改动的前置）、e-B101 LoRA 库网格（决定 IP-B1002 转正）、T-B1002 零样本地图（决定容量分配策略）、e-B102 矩阵可预测性（决定 IP-B1003 自动化程度）。
- 修剪维持：上轮全部 + L2 策略侧 sim 预训练（待 Q-B1001）、在线适配器切换/MoE、自建仿真器、NeRF/视频生成资产。
- 子轮预案（不硬猜词）：扰动课程化（若「课程/渐进/难度」）；LoRA 库深化/多适配器蒸馏（若再现「合并/模块/组合」）；WMA-0 第二教师激活（若「世界模型/预测」，待 Q-B802/Q-B1003）；运行时断言（若「安全/稳定」）。

**本轮最值得押注（一句话）**：SimForge 五场景仿真预锻（IP-B1001）× 模块化 LoRA 组合库（IP-B1002）——官方开源的 Isaac Lab 平台（DDS 同构+系统辨识标定+数据生成）把五泛化场景变成近零真机成本的合成扰动与部署预门，官方 LoRA 代码路径按任务族/场景分配容量、TIES 合并回单权重零在线改动——仿真制造数据、迁移分配容量、模块控制风险，直击「榜首 <30%」背后的泛化瓶颈。
