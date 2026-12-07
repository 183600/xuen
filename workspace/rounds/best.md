# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# SC2M-7 参赛创新研究（灵感循环 · session r3 · 第 1 轮）

**本轮随机灵感词**：Isaac Sim、关节驱动、最优控制
**用户语境确认**：经核实 unibot.unitree.com 即「宇树科技 UniBot 世界挑战赛」（Embodied AI · Manipulation · 2026），与用户描述一致（32 项桌面任务 / 抓取·放置·双手协调 / 单模型多任务 / 平均成功率+步骤分 / 选手自部署模型标准化 API 接入）；未发现更可能的同名冲突赛事。

**上一轮基础（SC2M-6 / UniBot-V2）**：材料板稀疏路由主干、AFW+SRA 飞轮、LAX+CBF 双环、E-Front 在线层次贝叶斯排行榜、Scene-Ont 场景本体、HTD 分层任务分解、JOE 观测器、SPAC 环内仿真避障、VSEC 虚实进化回路。本轮**不推倒重来，但先做一次诚实的接口现实校正**——上述若干组件建立在「力矩级 1kHz 关节环」假设上，本轮核实的官方接口**不支持**，须降维/修剪；三个灵感词恰好给出替代件，打包为 **SC2M-7（ORCA-32 / UniBot-V3）**。

## 0. 接口现实校正（本轮最重要一步：先推翻，再建设）

| SC2M-6 旧组件/假设 | 本轮核实结果（V-F4/F5，来源见 §1） | 处置 |
|---|---|---|
| JIC-Null 1kHz 力矩阻抗环、SPAC 环内 μs 级仿真滚动（R-T18 时延风险） | 接口仅暴露 joint/ee **位置级指令**（chunk 顺序执行），无任何力矩/电流/触觉通道；1kHz 环不存在 | **修剪**：SPAC 环内物理仿真删除；代之以策略侧 **ROCS 指令级轨迹优化**（最优控制） |
| JOE 动量观测器 / 力矩 EKF / CBF-QP 力矩级安全 | 观测只有 RGB×4 + 关节位置 + EE 位姿 + 夹爪开度 + lower_body[15] | **修剪**：动量观测器删除；CBF 降维为**指令级安全滤波 CSF**；接触/滑脱推断改由视觉+运动学一致性（DSD/ARM）承担 |
| VSEC 环内在线辨识 + 反事实注入账本（R-T19/R-T20） | 环内物理仿真不可行且引入发散/污染风险 | **降维**：辨识保留但只做 **ARM 执行器响应代理**（数据集 action/state 可直接辨识，V-F9）；反事实生成移入离线 SFG |
| F19 官方阶段标注 / F20 MJX 环内接口 / F21 非马尔可夫障碍 / F22 基线分阶段+8% | 官方公开渠道均无（参赛手册需注册登录） | **降级**为未验证遗留声明；HTD 阶段锚改用自训 **DSD 得分点里程碑**（官方"得分点满分100"制度为结构依据，V-F3） |

新事实红利（数据卡核实，V-F9）：头部相机是**矫正立体对**（可在线算深度）；Dex1 单自由度夹爪（5.5→0.0）；pivot[7] 下盘/waist 可控（桌面任务高度自由度）；**数据集同时含 action.* 与 state.* → 执行器响应可直接辨识**。

## 1. 赛事核实增量 v7（检索日期 2026-12-07；方式：webfetch 官网/仓库/HF + curl 校验）

| # | 本轮核实事实 | 来源 |
|---|---|---|
| V-F1 | 官网确认赛事定位：真实硬件上的单模型多任务泛化操作评测，围绕抓取/放置/双手协调，2026 | unibot.unitree.com 首页 |
| V-F2 | 榜单"按平均成功率与步骤分综合排序"；官网榜单与运行记录页当前均显示"Coming Soon"——用户所给"榜首<30%"暂无法公开核实，按用户语境采信并标注 | leaderboard.html / runs.html |
| V-F3 | 32 项真实桌面任务、**32000 演示、169 小时**；每任务有**得分点（满分100）Scoring Steps**；流程=注册→提交模型→预约测试→本地部署 observation→action API→真机自动评测→实时上榜 | challenges.html |
| V-F4 | 提交接口：`metadata`+`get_action(obs)`+`reset()`；`control_space`∈{joint, ee} 互斥；`obs_delta_indices` 决定发送哪些观测+时间堆叠；`action_chunk_size`=T_a；token 握手+逐步双重校验 | unibot_submission README §1 |
| V-F5 | 观测目录（**无力矩/电流/触觉/深度**）：4×RGB 480×640（head 左右+双腕）、左右臂关节[7]、EE 位姿 base 系[6]、左右夹爪[1]、lower_body[15]、语言指令[str] | 同上 §2 |
| V-F6 | 动作目录：joint（左右臂[7]）或 ee（EE 位姿[6]）二选一 + 夹爪[1]×2 + **pivot[7]（下盘/pivot 目标）**；chunk T_a 步顺序执行完才调用下一次 | 同上 §3 |
| V-F7 | 部署：N 台评测机器人随机顺序→须开放 N 个连续端口（8765 起）；可独立实例或共享后端（须并发调度+每端口状态隔离） | 同上 §5 |
| V-F8 | **信誉机制**：逐 get_action 延迟及其变异性、动作统计规律将被记录并可能与成绩一同展示→**延迟稳定性本身是合规目标** | 同上 §6 |
| V-F9 | 数据集：HF collection 32 个 `G1_Dex1_*`（每任务 0.97–1.53k episodes）；LeRobot v3.0、AV1 30fps、4 相机 480×640；头部为 **rectified 立体对**；Dex1 夹爪 5.5→0.0；含 EE base/torso、torso/D435 位姿、waist 关节、base_command/pivot 等超集字段（含 action.* 可辨识执行器） | HF collection + G1_Dex1_HangCup 数据卡 |
| V-F10 | collection 门面主卡 401（gated/需登录）；单任务数据集公开可下载（HangCup：194,564 帧 / 8.8GB，apache-2.0） | HF |
| V-F11 | 旧 F19–F22 无法公开核实 | challenges.html（手册登录可见） |
| V-F12 | 方法学锚点核实：MimicGen (arXiv:2310.17596)、RoboCasa (arXiv:2406.02523)、DexMimicGen (arXiv:2410.24185) | arXiv 标题校验通过 |

## 2. 瓶颈重排（继承 B 系并按接口现实重刻）

- **P1 数据结构缺陷（继承 B4）**：32×~1000 episodes 几乎全是成功演示，无失败/恢复/干扰应对样本；五类泛化场景（位置/干扰物/背景/未见物品/人为干扰）恰好全部位于演示分布之外。
- **P2 计分轴错配（新）**：榜单按"成功率+步骤分"双轴排序、每任务有得分点（满分100，V-F3），而社区普遍只优化 0/1 回合成败——**步骤分是被忽视的第二主轴**，失败回合里的部分得分（partial credit）无人收割。
- **P3 指令级控制盲区（新）**：选手只能发位置指令，不知官方执行器的速度饱和/平滑/延迟特性→chunk 下发后是"开环黑盒执行"，大步长指令被削顶→意图-执行失真（隐性失分）。
- **P4 延迟信誉分（新，V-F8）**：推理延迟及其**方差**被记录并可能公示；大模型重尾延迟=信誉风险。
- **P5 3D 歧义（新红利）**：观测全 2D RGB；但头双目为矫正立体对（V-F9），在线深度无人利用→未见物品/位置的 3D 先验是空位。

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「Isaac Sim」→ SFG 数字孪生演示工厂（数据维）
直觉：官方 169h 演示是**种子不是语料**。MimicGen（arXiv:2310.17596）证明少量真机演示+程序化重放可在仿真自动扩增千倍；RoboCasa（arXiv:2406.02523）证明大规模场景随机化可行。UniBot 数据 LeRobot 格式规整、G1 资产开源可得→对 32 任务做"重放式增广"：真机演示重放+初始位姿抖动/时序重定时（→位置泛化）+干扰物/背景/新物体资产注入（→干扰物/背景/未见物品）+脚本化人手轨迹（→人为干扰）+**脚本化失败-恢复**（全行业稀缺数据）。副产品：仿真渲染立体深度真值→蒸馏真机立体模块；得分点关键帧→DSD 训练集。
雏形：增广样本 $\tilde\tau = \mathcal A_{\omega}(\tau_{\rm demo})$，$\omega$ 覆盖五泛化轴；失败注入 $\mathcal A_{\rm fail}$（滑脱/拍落/阻挡）+恢复段；全部离线，合规安全。

### 灵感 2「关节驱动」→ ARM 执行器响应代理 + CSF 指令级安全滤波（控制维）
直觉：无力矩通道下，"关节驱动"的正确打开方式是**建模官方执行器如何执行我们的指令**：数据集同时含 action 与 state（V-F9），可直接最小二乘辨识每关节的一阶滞后+速度饱和+平滑：$q_{t+1}=q_t+\alpha_j\,\mathrm{sat}(\bar q^{\rm cmd}_t-q_t,\,v^{\max}_j\Delta t)$。ARM 三用途：(a) chunk 可行性预投影（削顶/重定时）；(b) ROCS 动力学模型；(c) 跟踪误差前馈补偿。安全退化为**指令级投影**：对 chunk 逐步位置做桌面/障碍球/自碰胶囊近似的裕度凸投影（离散 CBF 滤波）——诚实声明：这是位置保守性，不是力矩级安全不变式。

### 灵感 3「最优控制」→ ROCS 残差最优 chunk 合成器（架构维）
直觉：VLA 输出的 chunk 是"语义意图"而非"最优可执行轨迹"。在 get_action 内、ARM 模型上做**固定预算采样式 MPC**：
$$\min_{x_{0:H-1}} \sum_t \big[ w_d\|x_t - x_t^{\rm pol}\|^2 + w_v\|\Delta^2 x_t\|^2 + w_c\,\mathcal C(x_t,\mathcal B) - w_t\, \mathbb E[\Delta \text{score}(t)] \big]$$
s.t. ARM 可实现性（逐关节速度硬约束）。K=128 采样×H=T_a≤16×14 维（双臂），GPU 批量，**固定预算 3ms→延迟有界且与输入无关（直接回应 V-F8 信誉分）**。时间奖励 $w_t$ 把"更早到达得分点"写进目标→步骤分主轴；CSF 作硬投影兜底；超时/发散回退=纯平滑限幅直通（零等价）。

## 4. 统一命题（SC2M-7 / ORCA-32 / UniBot-V3）

$$\boxed{\text{官方 32×1k 成功演示} \xrightarrow{\ \text{SFG 孪生工厂}\ } \text{×20 增广+失败恢复+得分点标签} \xrightarrow{\ \text{DSD 密集奖励}\ } \text{步骤分感知策略} \xrightarrow[\text{CSF 滤波}]{\ \text{ROCS 固定预算最优合成}\ } \text{延迟稳定·指令可实现·得分点进尺最大化的 ORCA-32}}$$

四句话：数据上把 169h 种子扩成"含失败与干扰的语料"（Isaac Sim）；控制上把黑盒执行器变成可辨识代理、把安全降维到指令级（关节驱动）；架构上给 VLA 加一层固定预算的指令级最优合成、把 0/1 成败改写成得分点进尺密集目标（最优控制）；全部组件离线训练+在线无梯度，继承 E-Front-Step 账本/材料板/场景本体的统计内核。

## 5. 组件映射（深化 / 修剪 / 新增）

| 组件 | 来源 | 一句话 | 处置 |
|---|---|---|---|
| SFG 数字孪生演示工厂 | Isaac Sim | MimicGen 式重放增广 ×20 + 失败恢复合成 + 深度/得分点标签产出 | **新增** |
| DSD 得分点检测器 | V-F3 得分点制度 | 视觉+状态里程碑分类器：密集奖励/自评/归因/ROCS 奖励 | **新增** |
| ROCS 残差最优 chunk 合成 | 最优控制 | get_action 内固定预算 MPPI/iLQR，替代 SPAC | **新增**（替换 SPAC） |
| ARM+CSF 执行器代理与指令级滤波 | 关节驱动 | 数据集 action/state 辨识 + 离散安全投影 | **新增**（替换 JOE/CBF-QP） |
| SDM 在线立体深度 | V-F9 红利 | 头双目矫正对→轻量立体匹配→3D 物体先验/障碍球 | **新增** |
| E-Front-Step 得分点粒度账本 | SC2M-6 E-Front-Stage | Ledger[k][i][u]，u=DSD 里程碑；Thompson/UCB 不变 | 继承深化（锚点改 DSD） |
| 材料板两级搜索 | SC2M-5/6 | sim 层海选（免费）→真机小样本校准（省 50%+ 真机预算） | 继承深化 |
| 固定形状推理 + N 端口共享后端 | V-F7/F8 | 固定早退深度/固定批形状→延迟方差最小化；端口状态隔离 | 继承深化（接口工程） |
| SPAC 环内仿真 / JOE 力矩观测器 / CBF-QP / VSEC 环内辨识 | SC2M-5/6 | 接口不支持（V-F4/F5） | **修剪**（能力迁移进 ROCS/ARM/CSF/SFG） |
| VLA 语言条件 / Small-Shot 元学习 / Role Consistency | SC2M-5 | 语言条件为主干标配；元超参为账本先验；角色一致性降为可选消融 | 保留（裁剪） |

## 6. 零等价回退链

SFG 增广负迁移 → 只留"真实背景+物体替换"最小增广 → 只用原始数据；DSD 里程碑失准 → 回退 0/1 回合奖励；ROCS 超时/发散 → 纯平滑+ARM 限幅直通；ARM 失准 → 固定保守参数（全局 0.8× 速度上限）；CSF 过保守 → 裕度退到仅桌面平面约束；SDM 极线校验失败（若 cam_left/right_high 非立体对）→ 单目 tabletop 先验（平面+重力对齐）；N 端口并发拥塞 → 独立实例降配部署。

## 7. 风险表（新 R-A 系列）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-A1 | SFG sim-real 视觉 gap 负迁移（渲染伪影被策略当线索） | 增广只做鲁棒化（遮挡/光照/干扰物变化）；真实帧 ≥50% 混合；物体用近似几何+真实纹理投影而非精模 | 最小增广/纯真机数据 |
| R-A2 | MimicGen 32 任务工程量（逐任务重放-拼接脚本） | 60% 任务属"抓-移-放"模板可参数化；10 任务 MVP 先行；复杂任务（拉链/挂杯）人工脚本 | 模板外任务只做视觉增广 |
| R-A3 | DSD 里程碑与官方得分点错位 | 里程碑取保守并集；验证集人工对齐 3 任务；仅作训练信号与自评 | 0/1 奖励回退 |
| R-A4 | ROCS 与策略 chunk 冲突引起指令振荡 | $w_d$ 主导（修正 ≤15% 动作范围界）；输出-策略 Hausdorff 距离监控；超界自动衰减 | 零等价直通 |
| R-A5 | ARM 与真机执行器失配（个体差异/温度漂移） | 在线 EMA 微校准；保守全局上限；辨识置信度门控 | 固定保守参数 |
| R-A6 | cam_left/right_high 并非矫正立体对（命名推测风险） | 提测首轮 example_env 极线校验；立体质量门控 | 单目先验回退 |
| R-A7 | N 端口并发推理拥塞（共享后端排队延迟方差） | 每端口独立队列+最长等待上限；固定形状推理；N=4 压测预演 | 独立实例降配 |
| R-A8 | 评测机黑盒行为超出 ARM 表征 | ARM 残差监控，超阈触发保守模式（步长×0.7） | 固定保守参数 |

## 8. 本轮最大风险

**一句话**：SFG 的**工程量×sim-real gap 双重风险（R-A1/R-A2）**——MimicGen 式重放需逐任务脚本，32 任务全量是本轮最大投入；若 10 任务 MVP 消融（E3）显示增广无增益或负迁移，数据红利归零，只能退守最小视觉增广（DSD/ROCS/ARM 仍可独立成立，但本轮最大的押注落空）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SC2M-7 产物：ORCA-32（UniBot-V3）完整算法设计

## 1. 算法名称
**ORCA-32**：**O**ptimal **R**esidual **C**hunk **A**rchitecture for 32 UniBot tasks；发布名 **UniBot-V3**（统一单模型系统第三个版本化交付）。
= **SFG**（Isaac Sim 数字孪生演示工厂）× **DSD**（得分点密集检测与密集奖励）× **ROCS**（残差最优 chunk 合成器）× **ARM/CSF**（执行器响应代理 + 指令级安全滤波）× **SDM**（在线立体深度）+ 继承统计内核（E-Front-Step 账本、材料板稀疏路由、Scene-Ont 场景本体、AFW+SRA 飞轮、VLA 语言条件、Small-Shot 元学习先验）。

## 2. 核心思想（五句）
1. **步骤分主轴化**：官方"成功率+步骤分"双轴排序中，步骤分（每任务得分点满分100，V-F3）是头部共同盲区；DSD 把 0/1 回合奖励改写为得分点进尺密集奖励，失败回合也收割部分分（ORCA 的第一杠杆）；
2. **数据杠杆**：SFG 用 MimicGen 式重放把 169h 官方成功演示扩成 ×20 增广 + 全行业稀缺的失败-恢复数据，五轴随机化直接对齐五类泛化场景（Isaac Sim）；
3. **控制现实化**：接口只有位置级指令（V-F4/F5），力矩级一切设计不可行；ARM 从数据集 action/state 配对辨识官方执行器响应，安全降维为 CSF 指令投影（关节驱动）；
4. **最优控制落点**：ROCS 在 get_action 内以固定预算 MPPI 把策略 chunk 合成为"可实现、平滑、避障、早到得分点"的指令轨迹——时间最优换步骤分、固定预算换延迟信誉分（最优控制）；
5. **立体红利**：头双目矫正对（V-F9）在线出深度/3D 先验，喂给 ROCS 障碍球与策略几何通道——全 2D 竞赛里的免费 3D；全部组件离线训练+在线零梯度，合法性安全。

## 3. 形式化定义

### 定义 1（SFG：数字孪生演示工厂）
输入：官方 LeRobot 数据集（32×~1k episodes，30fps，含 action.*，V-F9）。资产：Isaac Sim/Isaac Lab 的 G1（或 MuJoCo Menagerie unitree_g1）；任务物体近似几何（视频分割+重建或 CAD 近似+真实纹理投影）。
**五轴增广算子** $\tilde\tau=\mathcal A_\omega(\tau)$：
- 位置轴：物体初始位姿 $T_0\cdot\mathrm{SE}(3)\,\epsilon,\ \epsilon\sim\mathcal N(0,\Sigma_{\rm pos})$；时序重定时 ±30%；
- 干扰物轴：桌面注入 2–8 个随机资产（形状/颜色/位置）；
- 背景轴：环境纹理/光照/相机外扰（±5°）；
- 未见物品轴：目标物体替换为同形状族新资产（跨任务物体交换）；
- 人为干扰轴：脚本化人手/物体推动轨迹族（程序化，评测视频不可得时的替代）。
**失败注入** $\mathcal A_{\rm fail}$（抓取滑脱/放置前拍落/路径阻挡）+ 恢复段（重放+恢复控制器）→ 失败-恢复对 $(\tau^-,\tau^+)$。
**产出**：增广演示 $\mathcal D_{\rm aug}$（×20，6.4 万 episodes 级）、渲染深度真值（左目）、得分点关键帧（速度/位姿分段规则+模板任务人工核对）、材料板分层仿真评估环境。
规模：10 任务 MVP（2 人周）→ 32 任务（+3 人周）；渲染 8 GPU·天/全量。全部离线，合规。

### 定义 2（DSD：得分点检测器与密集奖励）
里程碑集：任务 k 的 $M_k$ 个里程碑（官方"得分点满分100"为结构依据 V-F3；无官方明细，自训代理并保守取并集）。
模型：每任务轻量头（共享视觉编码器冻结 + TCN，+1.2M 参数），输入（左高目/腕目缩略序列 + 关节/gripper 状态），输出 $p_u(t)\in[0,1]$，$u\in[M_k]$；训练 CE + 时序单调性软正则。
**四个用途**：
1. 训练期密集奖励（势函数塑形，Ng et al. 1999）：$r_t=\gamma\Phi(s_{t+1})-\Phi(s_t),\ \Phi=\sum_u\lambda_u\mathbb 1[p_u>\theta_u]$——最优策略集合不变、期望步骤分单调不减；
2. 评测期自评与路由：里程碑后验→E-Front-Step 归因 + 阶段停滞早退切换组合；
3. AFW+SRA 飞轮的阶段级成功率对齐权重（继承）；
4. ROCS 时间奖励：$\mathbb E[\Delta\text{score}(t)]\approx\sum_u p_u(t)\lambda_u$ 的前向增益。

### 定义 3（ARM：执行器响应代理）
模型（每关节 j）：$q_{j,t+1}=q_{j,t}+\alpha_j\,\mathrm{clip}(\bar q^{\rm cmd}_{j,t}-q_{j,t},\,\Delta_{\min},\,v^{\max}_j\Delta t)+\epsilon_t$，$\bar q^{\rm cmd}$ 为 EMA 平滑指令（$\tau_{\rm smooth}$）；参数 $\theta_j=\{\alpha_j,v^{\max}_j,\tau_{\rm smooth},\Sigma_\epsilon\}$。
辨识：数据集 state/action 配对加权最小二乘（离线，任务族共享+按任务微调）；在线：评测期 obs 关节流 EMA 残差校准（每 10 tick，<0.05ms）。
用途：chunk 可行性预投影（削顶/重定时）、ROCS 动力学、跟踪滞后前馈补偿（指令 lead：$\hat q^{\rm cmd}\leftarrow q^{\rm cmd}+\hat e_{\rm lag}$）。

### 定义 4（ROCS：残差最优 chunk 合成器）
给定策略 chunk $X^{\rm pol}\in\mathbb R^{T_a\times d}$（d=14 joint / 12 ee + 2 夹爪）、ARM $\hat f_\theta$、障碍球集 $\mathcal B=\{(c_j,r_j)\}$（SDM/视觉）、当前得分点分布 $p_u$：
$$\min_{x_{0:H-1}} J(x)=\sum_{t=0}^{H-1}\big[w_d\|x_t-x_t^{\rm pol}\|^2+w_v\|\Delta^2 x_t\|^2+w_c\,\mathcal C(x_t,\mathcal B)-w_t\,\hat g_{\rm score}(x_{0:t})\big]$$
s.t. ARM 可实现性（逐关节 $|x_{t+1,j}-x_{t,j}|\le v^{\max}_j\Delta t$，硬约束）。
求解：**固定预算 MPPI**：K=128 采样×H=T_a≤16，GPU 批量（kernel launch 序列固定），3ms 硬上限；或 iLQR 5 迭代 warm-start。**固定 K/H/迭代→运行时间与输入无关（V-F8 延迟信誉）。**
保守界：$w_d$ 保证 $\|x-x^{\rm pol}\|_\infty\le\delta_{\max}$（默认 15% 动作范围）；超时/发散→输出 $x^{\rm smooth}$（策略 chunk 平滑+ARM 限幅直通，零等价）。

### 定义 5（CSF：指令级安全滤波）
约束集：桌面平面（EE 不低于桌面 −2cm）、障碍球裕度 $\|p^{ee}-c_j\|\ge r_j+\rho$、自碰胶囊近似、关节限位。
形式：离散凸投影 $x_t^{\rm safe}=\Pi_{\mathcal K_t}(x_t)$（线性化裕度约束交上的投影，无解取最小违投影）；逐 chunk 一次性完成，O(T_a·|B|)≈0.1ms。
**诚实声明**：无力矩通道，"安全"是位置保守性而非控制不变式，最终行为以官方执行器为准。

### 定义 6（SDM：在线立体深度模块）
前置校验：提测首轮极线校验（cam_left/right_high 是否构成矫正立体对——V-F9 数据侧证据强，接口侧待一次实测）。成立时：SGBM 或轻量立体网络（~5ms@320×240）→视差→桌面 RANSAC+物体顶部区域→3D 质心/包围球。
输出：$\mathcal B$（ROCS 障碍球）、目标 3D 先验（BEV 高度图 1 通道拼入策略观测）。
回退：极线校验失败→单目 tabletop 先验（平面假设+重力对齐）。

### 定义 7（E-Front-Step：得分点粒度在线账本，继承改造）
Ledger[k][i][u]（任务×材料板组合×里程碑）：Beta/Gauss 共轭 + Scene-Ont 场景收缩 + DSD 归因权重 $w_{e,u}=\frac1{T_e}\sum_t\mathbb 1[p_u(t)>\theta_u]$；回合末 O(M_k) 闭式更新；锦标赛（Thompson/UCB）按"当前里程碑分布"加权比较；里程碑停滞触发组合切换。
与 SC2M-6 差异：u 的锚从"官方阶段标注（未证实 F19）"改为"DSD 里程碑（可自训）"；Viol 维度改为"拍落/掉物检测（视觉+gripper 开度-位姿一致性）"。

### 定义 8（材料板两级搜索，继承深化）
第一级（sim）：候选组合在 SFG 分层评估（层=泛化轴×物体难度×里程碑，≤36 层/任务）→Pareto 前沿 top-16；第二级（真机）：每层 ≤6 episodes 校准→top-8 材料板+E-Front 先验。真机预算较"全真机分层验证"降约 50–70%（估计）。

### 定义 9（部署工程：固定形状推理 + N 端口共享后端）
- 固定形状：早退深度按预算**固定**（放弃 LAX 数据自适应深度，换取延迟方差最小化——方差直接进信誉分 V-F8）；批形状固定 batch=1；CUDA graph 捕获；
- N 端口（V-F7）：权重共享单模型多实例 backend；per-port 独立 obs 历史//reset 状态；每端口独立队列+最长等待上限（超时返回上一 chunk 的 ARM 外推，避免空转丢步）；
- 延迟预算：T_a=8 @30fps≈267ms 执行窗；目标 p99<200ms（策略前向 ≤120ms + SDM 5–10ms + ROCS ≤3ms + 序列化/网络余量）。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1 数据准备
raw = load_lerobot_32tasks()                        # 官方 32×~1k episodes（含 action.*）
arm = identify_actuator(raw)                        # ARM：逐关节 alpha/v_max/tau_smooth
meshes = reconstruct_objects(raw)                   # 物体近似几何+纹理投影
# T2 SFG 增广（MVP 10 任务先行）
for task in tasks_mvp10:
    for demo in raw[task]:
        for omega in sample_generalization_axes():  # 五轴
            tau_aug, depth = sim_replay_augment(demo, omega, meshes)
            keyframes = segment_milestones(tau_aug) # 得分点关键帧
            D_aug += (tau_aug, depth, keyframes)
        D_fail += synthesize_failure_recovery(demo) # 失败-恢复对
# T3 DSD 训练（共享冻结编码器 + 每任务头）
dsd = train_dsd(D_aug + raw, CE + monotonic_reg)
# T4 策略主干训练（步骤分感知）
L = L_bc(D_aug, w_cf=SRA_stage_weights(dsd))        # AFW+SRA 继承，权重阶段化
  + lambda_dr * E[r_dense]                          # 势函数密集奖励塑形项
  + lambda_vla * L_lang                             # VLA 语言条件（继承）
# T5 材料板两级搜索
for k in 1..32:
    top16 = sim_stratified_search(k, strata=gen_axes×difficulty×milestone)  # SFG 内，免费
    board[k] = real_small_sample_calibrate(top16, le6_ep_per_layer)         # 真机小样本
    ledger[k] = init_EFrontStep(board[k], dsd_priors, meta_params)          # Small-Shot 先验
# T6 版本审计
audit(params_hash, fixed_shape_inference, zero_online_grad)
```

### 推理阶段（get_action 内，每 chunk 一次；在线零梯度）
```python
def get_action(obs):
    t0 = now()
    depth3d = sdm(obs) if stereo_ok else None         # ~5-10ms，极线校验门控
    chunk, q_succ, u_hat = policy(obs, depth3d, lang) # ≤120ms，固定早退深度
    p_u = dsd(obs, u_hat)                             # 里程碑后验
    combo = efront_step.select(k, p_u, mode=safe/ucb/thompson)
    chunk = rechunk_with_board(chunk, combo)
    chunk_rocs = rocs.optimize(chunk, arm, obstacles=sdm_balls(depth3d),
                               score_gain=dsd.expected_gain, budget=3ms)   # 固定预算 MPPI
    chunk_safe = csf.project(chunk_rocs)              # 指令级安全投影
    chunk_out = arm.feasible_retime(chunk_safe)       # 削顶/重定时/lead 补偿
    if now() - t0 > 200ms:                            # 延迟守门
        return arm.coast_extrapolate(prev_chunk)      # ARM 外推兜底
    return pack(chunk_out, token)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数 | 主干 P + DSD 头 1.2M + SDM 3M（可选）；ARM/ROCS/CSF/E-Front-Step 零参数 | 单模型 32 任务 |
| SFG 离线 | 2–5 人周工程 + 8 GPU·天渲染；×20 ≈ 64k episodes 级语料 | 最大投入项 |
| DSD 训练 | 1 GPU·天 | 共享编码器冻结 |
| 主干训练 | +~10% FLOPs（密集奖励项+DSD 蒸馏） | AFW 继承 |
| 材料板搜索 | sim 层免费 + 真机 ≤6 ep/层（较 SC2M-6 省 50–70% 真机预算） | 两级 |
| get_action 延迟 | SDM 5–10ms + 策略 ≤120ms + DSD ~3ms + ROCS ≤3ms + CSF/ARM <0.5ms + 序列化 ~5ms；p99<200ms；固定形状→方差有界 | V-F8 信誉 |
| E-Front-Step | 回合末 O(M_k) 闭式；账本 32×8×M(≈6) ≈ 数十 KB | 零参数 |
| N 端口 | 权重共享 1×GPU 显存 + N×缓存；独立队列 | V-F7 |

## 6. 正确性论证（命题 + 实测门）

- **命题 1（密集奖励保持性）**：DSD 奖励写为势函数差分时最优策略集合不变、期望步骤分单调不减（Ng et al. 1999）；实际 $\Phi$ 为估计仍可能有偏，故保留 BC 项主导。实测门 E2。
- **命题 2（ARM 可实现性）**：ROCS 输出经 ARM 硬约束投影后满足逐关节速度上限，执行削顶损失 ≤ $\epsilon_{\rm arm}$（辨识残差界）。实测门 E4。
- **命题 3（ROCS 质量-延迟双有界）**：MPPI 解代价收敛 $O(1/\sqrt K)$；K/H/迭代固定→运行时间与输入无关，p99 可证有界。实测门 E5/E10。
- **命题 4（CSF 位置保守安全）**：每步指令属于可行集 $\mathcal K_t$（凸投影存在性由凸约束交给出）；保守性来源=位置级约束，不宣称力矩级安全。实测门 E6。
- **命题 5（SFG 增广有效域）**：若扰动族 $\Omega_{\rm gen}$ 覆盖测试泛化轴支撑集，策略在扰动族上的最坏风险以增广分布风险为上界（域随机化标准论证）；真实帧 ≥50% 混合防表征漂移。实测门 E3。
- **命题 6（账本归因一致性）**：DSD 归因无偏时，E-Front-Step 等价于按里程碑独立维护的组合后验；先验收缩保证长尾里程碑借 strength（继承 SC2M-6 命题 7 结构）。实测门 E8。
- **命题 7（零等价回退完备）**：每组件失效均回退到直接前驱且行为等价（回退链见想法区 §6）。实测门 E12。

## 7. 实验设计（E1–E12，判定门）

| 编号 | 实验 | 判定门 |
|---|---|---|
| E1 | DSD 里程碑质量（3 任务人工真值） | F1 ≥ 0.85；时序一致性 ≥ 95% |
| E2 | 密集奖励 vs 0/1（同主干，自评步骤分） | 步骤分 +≥15%；成功率不降 |
| E3 | SFG 增广（×20 vs 原始）于五泛化轴测试 | 未见物品/干扰物 SR +≥8pp；负迁移 ≤1pp |
| E4 | ARM 辨识与预投影 | 跟踪预测误差 <0.5°@30fps；削顶损失 -≥50% |
| E5 | ROCS 指令保真与时间收益 | 意图跟踪误差 -30%；到首个得分点时间 -15% |
| E6 | CSF 碰撞/掉物（视觉可检） | 碰撞率 0；完成率损失 ≤2pp |
| E7 | SDM 立体 3D | 物体 3D 误差 <1.5cm@50cm；极线校验通过率 100% |
| E8 | E-Front-Step vs 任务级账本 | 纠偏速度 ×2；错误组合选择率 -30% |
| E9 | 两级搜索成本 | 真机预算 -≥50%；板性能不掉点 |
| E10 | 延迟稳定性（run_client 压测） | p99<200ms；p50/p99>0.6；零 ACTION REJECTED |
| E11 | 端到端（32 任务官方加权） | vs 无 ORCA 增强基线 +≥6%；单任务回退 ≤1pp |
| E12 | 合法性审计 | 零在线梯度；参数/固定形状 hash 前后一致；回退链演练全绿 |

## 8. 创新点清单（持续迭代 · 本轮：新增 5 / 深化 3 / 修剪 1 组 / 保留 1 组）

| # | 创新点 | 动机 | 与现有方案差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|---|
| 1 | **SFG 数字孪生演示工厂**（失败-恢复 + 五轴增广） | 32×1k 全成功演示学不会干扰与恢复；五泛化场景全在分布外 | MimicGen 首次用于官方闭集 32 任务 + 失败注入；社区增广多为场景库/视频增强 | 高（LeRobot 格式规整、G1 资产开源、方法学锚点已核实 V-F12） | 2–5 人周 + 8 GPU·天 | MVP 10 任务→E3 消融→全量 | R-A1/A2 | 新增 |
| 2 | **DSD 得分点密集奖励与自评** | 榜单双轴中的步骤分轴被忽视；失败回合部分分无人收割 | 社区均 0/1 奖励；官方得分点结构（V-F3）未被利用 | 高（自训代理，无需官方明细） | 1 GPU·天 + 0.5 人周 | SFG 标签→训练→3 任务人工对齐 | R-A3 | 新增 |
| 3 | **ROCS 残差最优 chunk 合成**（固定预算 MPPI） | chunk 是意图不是可执行最优轨迹；时间最优↔步骤分；固定预算↔延迟信誉 | 接口无力矩级控制，指令级轨迹优化是空位；MPPI 常用于导航/灵巧手，此处用于双臂 chunk 合成 | 高（14 维小状态，GPU 批量 3ms） | 1 人周 | ARM→MPPI→E5 消融 | R-A4 | 新增 |
| 4 | **ARM 执行器响应代理 + CSF 指令级滤波** | 指令被黑盒执行器削顶/平滑→意图失真；无力觉下安全只能位置保守 | JOE/CBF 是力矩级（不可行）；ARM 用数据集 action/state 直接辨识（V-F9 独有条件） | 高 | 0.5 人周 | 离线辨识→在线 EMA→投影 | R-A5/A8 | 新增 |
| 5 | **SDM 在线立体深度 3D 先验** | 全 2D 竞赛中的免费 3D（V-F9 矫正立体对）；未见物品泛化 | 社区方案均纯 2D；立体对存在于评测观测但无人用 | 中高（需提测首轮实测极线） | 0.3 人周 | 极线校验→SGBM/轻网络→BEV 通道 | R-A6 | 新增 |
| 6 | E-Front-Step 里程碑粒度在线账本 | 信用分配细化到得分点；组合切换按里程碑后验 | 继承 SC2M-6 设计，锚点改为可自训的 DSD（替代未证实 F19） | 高（结构已验证） | 0.2 人周 | 随主干部署 | R-A3 间接 | 深化（继承） |
| 7 | 材料板两级搜索（sim 海选+真机校准） | 真机验证预算是参赛硬瓶颈 | SC2M-6 全真机分层验证；现 sim 层免费筛 | 中高（依赖 SFG 保真度） | 随 SFG | MVP 内 A/B（E9） | R-A1 间接 | 深化 |
| 8 | 固定形状推理 + N 端口共享后端 | V-F8 延迟方差计入信誉；V-F7 并发与状态隔离 | SC2M-6 的 LAX 数据自适应深度牺牲方差；现改为预算固定 | 高 | 0.5 人周 | CUDA graph→E10 压测→演练 | R-A7 | 深化 |
| 9 | 力矩级闭环全家桶（SPAC 环内仿真 / JOE 力矩观测器 / CBF-QP / VSEC 环内辨识） | — | 接口不支持（V-F4/F5），判不可行 | 不可行 | — | 能力迁移：SPAC→ROCS；JOE→ARM+视觉检测；CBF→CSF；VSEC→SFG 离线化 | — | **修剪** |
| 10 | VLA 语言条件 / Small-Shot 元学习 / Role Consistency | 语言指令是接口原生输入；长尾任务先验 | 社区标配，作底盘而非卖点 | 高 | 随主干 | 保留；角色一致性降为可选消融 | — | 保留 |

## 9. 来源清单（检索日期均为 2026-12-07）

1. UniBot 官网：https://unibot.unitree.com/（首页、challenges.html、leaderboard.html、runs.html）——赛事定位、32 任务/32000 演示/169 小时、得分点制度、榜单与运行记录"Coming Soon"、参赛流程
2. 提交仓库：https://github.com/unitreerobotics/unibot_submission（README.md、example/example_policy.py）——接口 schema、观测/动作目录、N 端口部署、延迟信誉机制（§6）
3. 数据集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 与 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup——LeRobot v3.0、矫正立体对、Dex1 夹爪 5.5→0.0、action/state 字段
4. 方法学：MimicGen arXiv:2310.17596；RoboCasa arXiv:2406.02523；DexMimicGen arXiv:2410.24185（标题已校验）；Ng et al. 1999 势函数塑形；Williams et al. MPPI（ICRA 2016）
5. 未核实声明：用户提供的"榜首成功率<30%"（官网榜单 Coming Soon 无法公开验证）；上一轮遗留 F1–F18 内部声明（F19–F22 本轮降级为未验证）

## 10. 本轮最大风险

**一句话**：SFG 的工程量×sim-real gap 双重风险（R-A1/R-A2）——MimicGen 式重放需逐任务脚本，32 任务全量是本轮最大投入；若 10 任务 MVP 消融（E3）显示增广无增益或负迁移，数据红利归零，只能退守最小视觉增广（DSD/ROCS/ARM 仍独立成立）。

## 11. 最值得押注（一句话）

**DSD 得分点密集奖励 × SFG 失败-恢复数据飞轮**：它直接踩在榜单双轴中"步骤分"这条被全行业忽视的第二主轴上，并生产人人都没有的稀缺数据（失败-恢复），完全离线、零合法性风险、且与 ROCS/ARM 共享基础设施——押注它=押注"别人优化成功率 0/1，我们把第二主轴与分布外鲁棒性同时吃下"。
<!-- ARTIFACT:END -->