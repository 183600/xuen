# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U54（灵感词：并发推理 / 本体感知）

> 灵感驱动研究循环 · 新周期第 2 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U53
>
> **直觉解释（先说人话）**：这两个词看起来都像“系统词”而不是“任务词”，但接口条文把它们直接变成了本轮的结构线索。README §5 明写：评测是 N 台机器人以随机顺序、同时接入 N 个连续端口，共享后端必须真正处理并发、不能互相阻塞、不能把延迟撑大，而且每个端口的 `reset` 与历史必须严格隔离；§6 又明写逐帧响应延迟及其**波动**、返回动作的**统计规律**都会被记录、可能随成绩公布。也就是说，「并发推理」不是部署细节，而是评分可信度的一部分。更妙的是：机器人执行一个动作块的 T_a 步时，这个端口的服务器其实在等下一次调用——**机器人的开环盲区，恰好是服务器的空闲算力窗口**。
>
> 再看 §2 的观测目录：评测给的本体状态只有位置量——左右臂 7×2、左右 EE 位姿 6×2、左右夹爪开合 1×2、`lower_body[15]`，共 43 维（计数为派生）；**没有关节速度、没有力矩、没有力/触觉键**；图像仍是四路 480×640。但 `obs_delta_indices` 允许静态声明过去帧偏移，且 `observation.language` 整集不变。这带来两个直觉：第一，速度、接触、滑脱只能靠「对位置做时间差分 + 学一个正模型残差」自己造出来——本体感知是唯一不受遮挡、背景、光照影响又几乎零带宽的模态，是一个**免费但需要解码的接触代理**；第二，若把状态键的堆叠偏移按 `[-T_a, …, 0]` 声明，下一次块边界就能**回溯看到上一个块执行期间的状态轨迹**（README 只承诺偏移是相对当前步的帧偏移；是否保留逐步帧、与 30fps 数据集的关系需在 S0' 实测）。块内不能改动作，但块边界可以知道自己刚经历了什么、在哪一步接触/滑脱/被推。
>
> **两词的化学反应**：并发推理把“块内盲区”变成“推测计算窗口”；本体感知把“块边界观测”变成“事件证据与验证器”。U53 的块边界决策器是**反应式**的：等进展报警出现，才在边界展开候选，反而在最需要快反应的时刻多付 +40ms。本轮主攻假设——**U54 本体感知推测并发分块（Proprioceptive Speculative Chunking, PSC / ProSpec）**：在当前块执行期间，用轻量本体正模型 + 相机自运动几何预测下一观测上下文，**并发预计算** K 条事件条件分支（名义 / 接触 / 滑脱 / 碰撞 / 外推 / 停滞）的候选动作块；下一个块边界用真实本体残差 + 轻量视觉一致性做验证，接受就只需 ~20–30ms 刷新提交，否则回退完整 VLA 解码。并发调度层保证后台推测只在 GPU 空闲时隙运行、随时可抢占，不把真实请求的 p99 延迟与动作统计规律性搞坏。
>
> **对 U53 的修剪（深化而非推倒）**：I53-1 `UnifiedBlockDecider` 保留为决策外壳，但从“报警后现算”升级为“验证/提交预计算分支”；I53-2 `GenReplay-WMA` 保留为**离线**数据引擎（生成人手/扰动/失败事件段，用来训练本体正模型与事件条件分支），但 WMA 扩散视频太慢，**不作为在线推测器**；I53-3 `PivotWorkspace` 退为基线，由 I54-4 的本体平衡守卫增强（可选）；I53-4 的 `LatencySLO` 升级为 I54-3 的并发感知调度；I53-5 `DataTTA-lite` 继续默认关闭。U52 的 `WristFovea` 与单权重多会话继续作为基础设施。
>
> **问题归纳：**
> 1. **并发是评测常态，延迟抖动被记录**：N 端口共享后端若用大锁/单流串行，多个机器人同时到块边界时头部阻塞，p99 与方差飙升；§6 会记录并可能公布，既伤成绩又伤可信度。
> 2. **本体感知只有位置量**：没有速度/力矩/接触；块周期采样让块内发生的滑脱、碰撞、插入接触在边界才可见，且差分噪声随采样间隔放大。
> 3. **块内开环 + 反应式决策**：U53 决策器仅在边界报警后展开候选（+40ms），而块执行期间服务器空闲；每次块边界还要付完整解码延迟，对滑脱/退让/回抓等时效动作不利。
> 4. **推测的静默错误面**：若分支假设没覆盖真实事件，或相机自运动预测失准，接受门可能把“错的块”在开环下执行整整 T_a 步——比延迟更危险；必须有保守拒绝与回退，并控制误接受率。
> 5. **动作统计规律性**：从预计算分支切换可能造成动作跳变，触碰 §6 的异常统计；需要平滑性/安全集校验。
> 6. **任务族差异**：精插/液转/柔性挂放依赖接触时序，本体残差信号强；堆叠/收纳更依赖视觉几何——事件词表与阈值必须按族门控，不能一刀切。
>
> **解法构想（5 点，详见产物区定义 151–158）：**
> - **I54-1 ProSpec 本体感知推测并发分块**（主押注）：块执行期间并发预计算事件条件分支；边界用本体残差 + 视觉一致性验证后提交或回退；
> - **I54-2 PRS 本体感知残差传感**：从静态时间堆叠重建速度/块内轨迹，用轻量正模型残差做接触/滑脱/碰撞/外推/停滞事件代理，接 U53 进展监控、Q_dec 与接触守卫；
> - **I54-3 CAS 并发感知调度**：单权重多会话 + 隔离 KV/状态 + 真实请求优先级/截止期 + 可抢占推测时隙（只用 slack），守住 p99 与动作规律性；
> - **I54-4 本体平衡与相位守卫（可选）**：用 `lower_body` 关节位置做准静态 CoM/支撑裕度代理，守卫 pivot 前导/后退；用本体相位估计增强 PhaseRhythm；
> - **I54-5 事件条件训练与接受校准**：用真实演示残差伪标签 + U53 GenReplay 扰动续段训练事件分类器/正模型/分支适配器，用分割校准控制误接受率。
>
> **一句话押注**：把「本体残差验证 + 并发推测分块」押为最高杠杆——它把机器人开环盲区变成服务器算力窗口，把位置级本体感知变成无接触传感器的接触代理，且完全落在现有接口（静态堆叠、T_a、N 端口）之内，风险有回退路径。
>
> **当前方案的最大风险**：位置级本体感知与轻量正模型可能漏掉未建模接触或外推事件，导致验证门误接受一条基于错误事件或过时视觉的候选块，并在开环 T_a 步内把可恢复偏差放大成不可逆失败；因此本轮把误接受率、分支覆盖与视觉自运动预测误差设为一级判停门槛，误接受就退回无推测的 PRS + 完整解码。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 54. 本体感知推测分块 × 残差接触代理 × 并发服务调度 · ProSpec + PRS + CAS + ProPrio · UniBot-V1 通才赛道 · U54

**动机**: U53 已把接口自由度（pivot 必填通道、块边界唯一决策点、生成式重放）挖得较深，但仍留下两个“系统性空置”：① 块内开环期间服务器几乎空闲，块边界决策只能在报警后**现算**（+40ms），而 N 端口并发评测又要求共享后端不阻塞、不抖动；② 评测本体观测只有位置量（F22），没有速度/力/触觉，策略把原始状态当普通 token 喂入，没有把“ commanded action 与实际关节轨迹的差”显式提炼成接触/滑脱/扰动证据。本轮用「并发推理」把块内盲区改写成推测计算窗口，用「本体感知」把位置轨迹改写成事件证据与验证器；两者合成主假设——**本体感知推测并发分块（ProSpec）**：块执行期并发预计算事件条件分支，块边界用本体残差验证后提交或回退；配套 PRS（残差接触代理）、CAS（并发感知调度）、ProPrio（平衡/相位守卫，可选）、事件条件训练与接受校准。

**符号继承**: U52 定义 137–143、U53 定义 144–150 沿用。I53-1 `UnifiedBlockDecider` 保留为决策外壳，升级为“验证/提交预计算分支”；I53-2 `GenReplay-WMA` 保留为离线数据引擎（不作在线推测器）；I53-3 `PivotWorkspace` 保留为基线，由 I54-4 可选增强；I53-4/WristFovea/LatencySLO 保留并升级为 CAS；I53-5 默认关闭。新增符号：本体状态 $p_t\in\mathbb{R}^{43}$、偏移堆叠 $\Delta$ 与块内回溯轨迹 $P^{obs}_k$、正模型 $F_\theta$ 与残差 $r_k$、事件集 $\mathcal E$ 与事件后验 $q_\phi(e\mid r_k)$、接触代理 $c_k$、事件条件分支 $\tilde A^{(h)}_{k+1}$、分支证据 $s_k(h)$、接受门限 $\tau_k$ 与误接受率 $\alpha$、并发时隙/预算、平衡裕度 $m_t$、本体相位 $\hat\varphi_t$。

### 0. 赛事事实底座（增量核实 · 检索日期 2026-12-17；F1–F21 沿用 U53）

| # | 事实 | 来源 | 状态 |
|---|---|---|---|
| F22 | **评测观测目录**：4 路 480×640 RGB 图像 + 位置级本体 43 维（左右臂 `left_arm/right_arm` 7×2、左右 EE 位姿 `*_ee_pose_gripper_base` 6×2、左右夹爪 `*_gripper` 1×2、`lower_body` 15）+ `observation.language`；**无关节速度/力矩/力/触觉键**（43 为按目录求和派生） | unibot_submission README §2（2026-12-17 复核） | ✓ 核实 |
| F23 | `obs_delta_indices` 是静态 metadata：键集合决定发送哪些 obs，值为每键时间堆叠偏移（int ≤0、严格递增、历史不足用首帧填充）；`observation.language` 整集不变且偏移必须为 `[0]` | 同上 §2 | ✓ 核实 |
| F24 | 评测是 N 台机器人以随机顺序、N 个连续端口（8765…8765+N−1）接入；共享后端必须处理并发请求、避免互相阻塞与延迟膨胀；各端口 `reset`/历史必须严格隔离；精确 N 由组织方另行公布 | 同上 §5 | ✓ 核实 |
| F25 | §6：逐帧响应延迟及其波动、返回动作的统计规律会被记录，可能随成绩公布；明确建议延迟平稳、动作良构无异常离群 | 同上 §6 | ✓ 核实 |
| F26 | `action_chunk_size` 是静态 metadata 的 $T_a\ge1$；每次返回形状 `(T_a,…)`，评测按序执行索引 $0..T_a-1$ 后才再次调用；`ee`/`joint` 互斥，另必返 shared 的 `action.pivot[7]`、双夹爪与 `meta.token` | 同上 §1/§3 | ✓ 核实 |
| F27 | 官方 `run_server.py`/`PolicyService` 与 msgpack/websockets 模板；共享后端的多路分发需参赛者自实现（N 个轻量端口转发到共享推理后端） | 同上 §5 | ✓ 核实 |
| F28 | `observation.language` 整集固定 → 语言前缀嵌入可在每集 `reset` 时计算一次并缓存；位置键密集堆叠带宽仍远小于图像（43 floats/帧） | F22/F23 派生 | ✓ 派生 |
| F29 | **块内回溯取证（待实测）**：若 evaluator 逐步保存状态帧，按偏移 `[-T_a,…,0]` 声明即可在下一次边界内插出上一块执行期间的逐帧本体轨迹；README 未写明控制帧率及与 30fps 数据集的关系 | README §2 + 推断 | ⚠ 待 S0' 实测 |

**任务族分组**沿用 U52/U53：①精插连接 ②容器收纳 ③堆叠排列 ④柔性挂放；接触代理与平衡/相位守卫主要作用于族①④，推测分支对全族生效、按族白名单与阈值门控。

### 1. 头部方案瓶颈分析（B1–B6 沿用；新增 B7–B9）

- **B7（新增·本轮核心之一）位置模态陷阱**：评测本体状态只有位置（F22），无速度/力矩/接触；块周期采样使滑脱、碰撞、插入接触在块内发生、到边界才可见。视觉接触检测又受遮挡/背景/光照影响。现有方案把原始状态 token 直接喂给 VLA，没有显式构造“指令块 vs 实际轨迹”的残差动力学，等于把最好用的接触代理浪费掉。
- **B8（新增·本轮核心之二）并发服务与延迟可信度的结构性冲突**：N 端口确实会被同时调用（F24），§6 记录延迟波动与动作统计规律（F25）。U52 的队列隔离只解决同进程排队；U53 的决策激活块还会引入 +40ms p99 尖刺；若再加后台推测而不做优先级/抢占，GPU 争抢会把多机器人同时到边界时的 p99 与方差放大，直接伤可信度。
- **B9（深化 B2）块边界决策是同步反应式的**：U53 UBD 等进展报警才展开候选比较，而块执行期间服务器空闲；下一个块边界仍需付完整解码延迟。对滑脱、碰撞、外推等时效事件，最需要快的时刻恰好最慢。
- **B4/B6 沿用**：泛化轴数据缺口仍由 I53-2 GenReplay 离线补；pivot 必填通道仍由 I53-3/I54-4 利用，但 pivot 前导与后退必须在块边界开环执行，因此更需要本体平衡裕度守卫。

### 2. 创新点清单（本轮 I54-1~I54-5 · 每点：动机/差异/可行性/资源/步骤/风险）

**修剪记录（U53→U54）**：I53-1 保留为决策外壳并升级为“验证/提交预计算分支”；I53-2 降为离线数据引擎（WMA 太慢，不作在线推测器）；I53-3 保留为基线，可选 I54-4 增强；I53-4 升级为 I54-3；I53-5 继续默认关闭。

**I54-1 ProSpec 本体感知推测并发分块（灵感词：并发推理 · 本轮主押注）**
- **动机**：B9 的块内盲区 = 服务器空闲窗口；块边界仍要 55ms 解码 + 报警时 +40ms 决策展开。若把下一块的条件化计算挪到当前块执行期间并发完成，则块边界只需验证与轻刷新。
- **与现有差异**：不是 token 级 speculative decoding，而是**会话级动作块推测**：事件条件分支由轻量本体正模型 + 相机自运动几何预测的下一观测上下文驱动，块边界由真实本体残差与视觉一致性验证；与 U53 的反应式决策器相比是“预测-验证-提交”。在线不用 WMA（扩散视频生成慢），只用 43 维正模型 + 几何 warp + 轻量分支适配器。
- **可行性**：中高。全部落在现有接口：静态 `obs_delta_indices`、静态 $T_a$、N 端口（F22–F26）；接受失败永远可回退完整解码；分支计算可抢占、预算有界。
- **所需资源**：增量训练 8×H100×1–2 天（复用 U53 学生与 GenReplay 数据）；推理仍 1×H100 单权重多会话；每会话仅在 KV/状态上增加 $\mathcal O(\text{session})$ 缓存。
- **落地步骤**：① 离线测量腕部相机按指令块做 SE(3) ego-motion warp 的误差（验证假设）；② 训练轻量本体正模型 $F_\theta$ 与事件头 $q_\phi$；③ 训练带事件 token 的分支适配器（共享前缀 KV）；④ 用分割校准标定接受门限与误接受率；⑤ 并发负载下压测 p99/方差；⑥ 消融“无推测 / 仅名义分支 / 多事件分支 / 仅 PRS”。
- **风险**：误接受（R492，本轮最大新风险，判停：误接受率>2% 或成功率掉>0.5pt → 关推测只留 PRS）；推测抢占伤 p99（R494）；视觉自运动 warp 失准（R497）；动作跳变触碰 §6（R496）。

**I54-2 PRS 本体感知残差传感（灵感词：本体感知）**
- **动机**：B7：评测只有位置量（F22），却没有显式动力学残差；接触/滑脱/碰撞/外推在精插、液转、柔性挂放任务上决定成败。本体状态不受遮挡/背景影响、带宽极小。
- **与现有差异**：① 利用静态时间堆叠重建速度与上一块内部轨迹（F23/F29）：不仅看当前帧，还看“刚执行完的块里发生了什么”；② 学轻量正模型预测名义本体轨迹，残差 $r_k$ 作为**无传感器接触代理**，输出事件后验与接触时刻估计；③ 作为事件 token 接入 U53 的进展监控、Q_dec、接触守卫，而不是把状态原样喂网络。
- **可行性**：高。推理只加 ~2–4ms；状态堆叠带宽可忽略（F28）；离线可在 32 数据集上直接拟合与验证；无新硬件。
- **所需资源**：离线训练 1–2×H100×2–3 天；数据复用 32 数据集 + U53 GenReplay 扰动/人手续段。
- **落地步骤**：① 在官方数据上验证密集偏移能恢复块内逐帧轨迹（F29 ⚠）；② 对比恒等/线性/MLP/GRU 正模型残差；③ 用接触启发式 + GenReplay 扰动类型构造事件伪标签，训练事件头并按任务族校准；④ 接入进展监控与接触守卫做离线回放评估；⑤ 消融残差特征 vs 纯原始状态。
- **风险**：残差混淆模型误差与真实接触（R493，判停：关键事件 AUROC<0.75 或下游增益<1pt → 只保留差分作为辅助输入，不用于事件条件）；伪标签噪声（R498）。

**I54-3 CAS 并发感知调度（灵感词：并发推理 · 基础设施升级）**
- **动机**：B8：N 端口并发（F24）、延迟波动与动作统计规律被记录（F25）；单流/大锁会在多机器人同时到达边界时制造相关延迟尖峰；后台推测若无约束会与真实请求争抢 GPU。
- **与现有差异**：在 U52/I52-4 单权重多会话 + 队列隔离之上增加：① 真实请求连续批处理 + 截止期优先；② **推测任务低优先级、可抢占、只在 slack 中运行**（按 decode-step 粒度让位）；③ 每会话 KV/历史/RNG/分支缓存完全隔离并有 reset 泄漏测试；④ 接受门的动作平滑性/安全集检查作为“统计规律性防线”；⑤ N 自适应（精确 N 由组织方另行公布，F24）。
- **可行性**：高。先用单进程批量调度器实现（无需复杂分布式）；即使调度器失败也有无推测回退路径。
- **所需资源**：1×H100 现有推理卡；调度器与压测脚本工程量约 1 人周；无新增模型。
- **落地步骤**：① 测单请求各组件延迟与批处理曲线；② 实现真实/推测双队列与抢占点；③ 注入 N=1/3/6 并发流量（模拟多个机器人同步/错峰到边界）测 p50/p99/方差与抢占开销；④ 会话隔离/状态泄漏压力测试；⑤ 加入动作平滑性守卫与统计监控。
- **风险**：实现复杂度与死锁/泄漏（R495、R499）；推测抢占仍增加延迟（R494，判停：真实请求 p99 增加>20ms 或出现状态串扰 → 回退 I52-4 队列隔离）。

**I54-4 ProPrio 平衡与相位守卫（可选 · 灵感词：本体感知 · 延伸 I53-3）**
- **动机**：U53 pivot 前导与后退是开环插值；手臂/接触/外推改变 CoM，冻结 pivot 目标不等于平衡安全。`lower_body[15]` 可用（F15/F22），虽无力矩/足底压力，但可用关节位置 + 已知 G1 运动学做准静态代理。PhaseRhythm 目前只按时间 $\phi(t)$ 走，遇到节奏漂移会错拍。
- **与现有差异**：用 FK/质量模型算准静态 CoM 投影与支撑多边形裕度 $m_t$，在块边界若裕度低则中止前导/后退并返回保持块；用本体周期信号（夹爪开合、EE 往复）做相位锁相估计 $\hat\varphi_t$，以相位嵌入替换/校正时间相位。族①④门控，默认关闭，作 I53-3 的增益选项。
- **可行性**：中。依赖 G1 URDF 质量与 `lower_body` 关节顺序（F15 数据卡给双腿12+腰3，评测 README 只写 lower-body proprioception，语义需 S0' 复核）；无力/足压传感器，只做准静态保守守卫。失稳或规则不允许则回退 I53-3 冻结/仅 height+腰。
- **所需资源**：几乎零算力；离线 FK/CoM 脚本 + 数据集统计。
- **落地步骤**：① 核对 `lower_body[15]` 顺序与 URDF/FK；② 离线算准静态 CoM/支撑裕度并标定阈值；③ 本体相位估计与 PhaseRhythm 对接；④ 本地冒烟与消融。
- **风险**：语义/URDF 不一致或规则限制（R500，继承 R488；判停即降级）。

**I54-5 事件条件训练与接受校准（灵感词：两词交汇 · 训练侧）**
- **动机**：事件条件分支与残差事件头不能只靠标准条件演示训练；官方 32 数据集以标准执行为主，扰动/人手事件稀少。U53 GenReplay 已能离线造扰动续段（含 human 轴 WMA）。另外推测接受门若无校准保证，误接受会安静地放大。
- **与现有差异**：① 用真实演示的残差脉冲 + 启发式（夹爪闭合后 EE 停滞、跟踪误差突增、速度跌落）做弱标签，U53 GenReplay 的扰动算子提供已知事件类型强标签；② 训练事件条件分支适配器，并加入**错误事件硬负例**（故意配错事件 token 的分支）；③ 用分割式校准（split conformal）选接受门限使验证集误接受率受控；④ 加入动作平滑正则，鼓励分支块与已执行块连续；⑤ 复用 LP 课程采样。
- **可行性**：中高。数据/模型设施均继承 U53；风险主要在标签噪声与合成-真实缝隙（R498/R487 继承）。
- **所需资源**：与 I54-1/I54-2 共享训练，额外 1–2×H100 天；生成成本复用 U53 GenReplay，不新增大规模生成。
- **落地步骤**：① 弱标签/强标签管线；② 训练正模型/事件头/分支适配器；③ 硬负例与阈值校准；④ 留出集验证误接受率与动作平滑度；⑤ 消融“无事件条件 / 仅名义分支”。
- **风险**：合成-真实缝隙（R498）、校准交换性假设在分布偏移下失效（R492 的统计侧）。

### 3. 形式化定义（U54 定义 151–158，编号承接 U53 定义 150）

**定义 151（本体状态、静态时间堆叠与块内回溯轨迹）**：评测位置级本体向量
$$p_t=\operatorname{concat}\big(q^{L}_{t},q^{R}_{t},x^{L}_{t},x^{R}_{t},g^{L}_{t},g^{R}_{t},b_{t}\big)\in\mathbb{R}^{43},$$
其中 $q^{L/R}\in\mathbb{R}^7$ 为左右臂关节位置，$x^{L/R}\in\mathbb{R}^6$ 为左右 EE 位姿（xyz+rpy），$g^{L/R}\in\mathbb{R}$ 为夹爪开合，$b_t\in\mathbb{R}^{15}$ 为 `lower_body`。设静态偏移表 $\Delta=\{\delta_1<\dots<\delta_L\le0\}$，块边界 $t_k$ 收到堆叠
$$P_k=\big[p_{t_k+\delta_1},\dots,p_{t_k+\delta_L}\big].$$
取 $\Delta$ 覆盖上一块的步长集合（如 $[-T_a,\dots,-1,0]$，需 S0' 确认评测保留逐帧，F29），定义块内回溯轨迹 $P^{obs}_k=\{p_{k,j}\}_{j=0}^{T_a}$。速度用后向/中心差分估计
$$\hat{\dot p}_{t}=\frac{p_t-p_{t-\Delta t}}{\Delta t}\quad\text{或}\quad \hat{\dot p}_{t}=\frac{p_{t+\Delta t}-p_{t-\Delta t}}{2\Delta t},$$
其截断误差 $\mathcal O(\Delta t^2\|p^{(3)}\|)$，量化/测量噪声项 $\mathcal O(\sigma_p/\Delta t)$——因此速度只作特征，事件判定以定义 152 的动力学残差为主。

**定义 152（本体正模型、残差与事件后验）**：给定当前本体状态 $p_k$、已执行动作块 $A_k=(a_{k,0},\dots,a_{k,T_a-1})$ 与可选视觉上下文 $z_k$，轻量正模型
$$F_\theta:\ (p_k,A_k,z_k)\mapsto \big(\hat p_{k,0:T_a},\ \Sigma_{k,0:T_a}\big)$$
预测名义本体轨迹及残差协方差。块边界观测到 $P^{obs}_k$ 后构造标准化残差特征
$$r_k=W_r\,\operatorname{vec}\Big(\big[P^{obs}_k-\hat p_{k,0:T_a},\ \Delta P^{obs}_k-\Delta\hat p_{k,0:T_a}\big]\oslash\sigma_p\Big)\in\mathbb{R}^{d_r}.$$
事件集 $\mathcal E=\{\textsf{free},\textsf{contact},\textsf{slip},\textsf{collision},\textsf{external\_push},\textsf{stall},\textsf{unstable}\}$，事件头给出 $q_\phi(e\mid r_k,p_k,z_k)$；接触代理
$$c_k=\sum_{e\in\{\textsf{contact},\textsf{slip},\textsf{collision}\}}q_\phi(e\mid r_k,p_k,z_k).$$
事件后验是**事后诊断**（$A_k$ 已执行完，不能改当前块），只用于下一块的条件化、进展监控/止损与训练；因 $P^{obs}_k$ 是逐帧轨迹，还可由残差首次超阈位置估计接触/碰撞时刻 $\hat j_c\in\{1,\dots,T_a\}$。

**定义 153（事件条件推测分支）**：在当前块 $A_k$ 的执行窗口 $W_k$（从返回 $A_k$ 到下一次调用的墙钟间隔，在线由会话计时估计）内，按事件先验/正模型采样 $K+1$ 个假设 $\mathcal H_k=\{h_0=\textsf{nominal},h_1,\dots,h_K\}$。对每假设 $h$ 预测下一状态与下一观测上下文
$$\hat p^{(h)}_{k+1}=\mathbb E_{F_\theta}\big[p_{k,T_a}\mid p_k,A_k,h\big],\qquad
\hat o^{(h)}_{k+1}=\big(\mathcal W(o_k,A_k,h),\ \hat p^{(h)}_{k+1},\ \text{lang}\big),$$
其中 $\mathcal W$ 为**几何自运动预测**：腕部相机由指令块对应的 EE/关节 FK 位姿变化与近似深度做 SE(3) warp，头部相机近似取上一帧（头/躯干动作不在评测动作目录，F21）。用共享前缀 KV 批量解码事件条件候选块
$$\tilde A^{(h)}_{k+1}=\pi_\psi\big(\cdot\mid \hat o^{(h)}_{k+1},\operatorname{emb}(e_h),\text{lang};\ \text{KV}_{\text{shared}}\big),$$
分支先验 $\pi_k(h)$ 取正模型似然 × 事件先验。推测任务是低优先级、可抢占的后台作业，单次预算 $B_k$（最多 $K+1$ 分支、每分支解码步数上限）。

**定义 154（验证、接受、回退与边界延迟）**：下一次块边界 $t_{k+1}$ 到达后，用真实观测 $(p_{k+1},o_{k+1})$ 与刚得到的 $r_k$ 计算
$$s_k(h)=\log\pi_k(h)-\ell_{\text{res}}(r_k,h)+\lambda_v c_{\text{vis}}(h)-\lambda_a\psi_{\text{act}}\big(\tilde A^{(h)}_{k+1}\mid A_k\big),$$
其中 $\ell_{\text{res}}$ 为事件条件下残差负对数似然，$c_{\text{vis}}$ 为实际新视觉特征与预测上下文 $\mathcal W(o_k,A_k,h)$ 的一致性分数，$\psi_{\text{act}}$ 为相对上一块/当前姿态的动作平滑性与安全集违例惩罚。取 $h^*=\arg\max_h s_k(h)$，接受当且仅当
$$s_k(h^*)\ge\tau_k,\qquad c_{\text{vis}}(h^*)\ge\tau_v,\qquad \psi_{\text{act}}\le\delta_a.$$
接受则调用轻量适配器以真实新观测刷新 $\tilde A^{(h^*)}_{k+1}$（交叉注意力微调，耗时 $t_{\text{ver}}$）后执行；拒绝则回退完整 VLA 解码（条件含事件 token，耗时 $t_{\text{full}}$）。记接受率 $\rho_k=\Pr(\text{accept})$，边界延迟
$$L_k=t_{\text{ver}}+\mathbf 1\{\text{reject}\}\,t_{\text{full}}+\epsilon_k,\qquad
\mathbb E[L_k]=t_{\text{ver}}+(1-\rho_k)t_{\text{full}}+\mathbb E[\epsilon_k]\le t_{\text{full}}+\epsilon_k$$
当 $t_{\text{ver}}\le\rho_k t_{\text{full}}$（$t_{\text{ver}}\approx15\text{ms},t_{\text{full}}\approx110\text{ms}$ 时仅需 $\rho_k\gtrsim0.14$）；$p_{99}$ 最坏 $t_{\text{ver}}+t_{\text{full}}$ 加队列等待。门限 $\tau_k$ 由 I54-5 的分割校准选取，使校准分布下误接受 $\Pr(\text{accept}\mid h\text{ 错})\le\alpha$（如 $\alpha=0.01$）。

**定义 155（并发感知会话调度与隔离）**：N 个端口对应 N 个独立会话 $S_i=(\text{KV}_i,\text{history}_i,\text{RNG}_i,\text{branch}_i,\text{timers}_i)$，共享权重只读。真实请求队列按截止期优先（EDF）连续批处理，每个真实请求的最坏服务时间预算 $b_{\text{real}}$；定义 GPU 保留容量 $C_{\text{res}}$ 与预测时隙 slack
$$\text{slack}(t)=C_{\text{res}}-\text{已预留/在途真实需求}.$$
推测任务仅在 $B_k\le\text{slack}(t)$ 时入场，并可在每个解码步边界被抢占（抢占开销 $\le t_{\text{step}}$，一步解码时间）。调度不变量：在真实请求利用率 $U_{\text{real}}\le C_{\text{res}}$ 下，推测任务不得延长任何真实请求的完成期限；每会话状态按 session-id 标记，`reset` 只清本会话，禁止跨会话共享可变缓冲。

**定义 156（本体平衡裕度与相位锁相，I54-4 可选）**：由 `lower_body` 与臂关节位置经 G1 FK/质量模型得准静态质心投影 $\hat c_t$ 与支撑多边形 $\mathcal P_t$，定义裕度与风险
$$m_t=\operatorname{dist}(\hat c_t,\partial\mathcal P_t),\qquad
\zeta_t=\frac{m_t}{\sigma_m}+\frac{\hat{\dot m}_t}{\sigma_{\dot m}};$$
前导/后退块中若 $\zeta_t<\zeta_{\min}$ 则在块边界中止插值并返回安全保持块（pivot 冻结/仅腰高）。对本体的周期信号（夹爪开合、EE 往复）用解析信号/锁相环估计瞬时相位 $\hat\varphi_t$，替换定义 148 中时间相位项：
$$\tilde\phi(t)=\big[\cos\hat\varphi_t,\sin\hat\varphi_t,\cos2\hat\varphi_t,\sin2\hat\varphi_t\big],$$
仅在族①④且相位置信度高于阈值时启用。

**定义 157（事件条件训练与接受校准）**：以真实演示残差弱标签与 GenReplay 扰动类型强标签训练
$$\mathcal L_{54}=\underbrace{\mathcal L_{\text{FM}}(F_\theta;\hat p,p)}_{\text{正模型}}+\lambda_e\mathcal L_{\text{event}}(q_\phi;e)+\lambda_b\mathcal L_{\text{BC}}(\pi_\psi;\tilde A,e)+\lambda_{-}\mathcal L_{\text{hard-neg}}+\lambda_s\,\mathcal L_{\text{smooth}},$$
其中硬负例为故意错配事件 token 的分支，$\mathcal L_{\text{smooth}}$ 惩罚分支块与上一块末动作/姿态的跳变。在留出校准集上按非一致性分数定义 $\tau$（取 $(1-\alpha)$ 分位），在交换性假设下给误接受率分布保证；分布偏移时退化为保守经验阈值监控。

**定义 158（评分分解与交互项）**：$\Delta S\approx\sum_{k=1}^{5}\Delta S(I54\text{-}k)+\sum_{k<l}\Delta S_{kl}$；主交互项：I54-1×I54-2（残差即接受验证器）、I54-1×I54-3（调度决定推测能否在不伤 p99 下运行）、I54-2×I53-1（事件 token 进入进展监控/Q_dec）、I54-4×I53-3（平衡裕度守卫 pivot 前导/retreat）。消融需验证交互项非负。

### 4. 算法

**算法 U54-ProSpec（部署侧：边界验证/提交 + 后台推测；单会话视角，CAS 管多会话）**

```python
class ProSpecPolicy:
    metadata = dict(
        control_space="ee",
        obs_delta_indices={
            "observation.language": [0],
            "observation.images.cam_left_high":  [0],
            "observation.images.cam_right_high": [0],
            "observation.images.cam_left_wrist": [-1, 0],
            "observation.images.cam_right_wrist":[-1, 0],
            # 位置键密集堆叠：覆盖上一块逐帧轨迹（F29 需 S0' 验证）
            "observation.state.left_arm":  [o for o in range(-T_A_STAR, 1)],
            "observation.state.right_arm": [o for o in range(-T_A_STAR, 1)],
            "observation.state.left_ee_pose_gripper_base":  [o for o in range(-T_A_STAR, 1)],
            "observation.state.right_ee_pose_gripper_base": [o for o in range(-T_A_STAR, 1)],
            "observation.state.left_gripper":  [o for o in range(-T_A_STAR, 1)],
            "observation.state.right_gripper": [o for o in range(-T_A_STAR, 1)],
            "observation.state.lower_body": [o for o in range(-T_A_STAR, 1)],
        },
        image_resize={...}, action_chunk_size=T_A_STAR)  # 2~4

    def reset(self):
        S = SessionStore.get_current(port_id)   # CAS：按端口/会话隔离
        S = SessionStore.reset(port_id)         # KV/history/RNG/branch/timer 全清
        S.prev_chunk = None; S.prev_traj = None; S.branch = None
        S.preamble_done = False; S.k0 = K0
        S.pi_p = PIVOT_STAR[task_id] if task_id in PIVOT_STAR else ZERO_PIVOT

    def get_action(self, obs):
        S = SessionStore.get_current(port_id)
        # 0) 本体堆叠与速度/块内回溯轨迹（定义 151）
        P_hist, P_obs = proprio_stack_and_diff(obs, T_A_STAR)

        # 1) 对上一块的 post-hoc 诊断（定义 152）
        r = S.prev_residual = None
        e_post, c_contact = "free", 0.0
        if S.prev_chunk is not None:
            r = PRS.residual(P_obs, S.prev_chunk, S.prev_traj, S.visual_ctx)
            e_post, c_contact, j_c = PRS.event_head(r, P_hist[-1], obs)
        # 2) 验证预计算分支（定义 154）
        branch = S.branch
        accepted = (branch is not None and
                    verify_gate(branch, obs, r, P_hist,
                                tau=S.tau, tau_v=TAU_V, delta_a=DELTA_A))
        if accepted:
            chunk = refresh_branch(branch, obs)          # 轻量适配器 t_ver
            S.accept_log.append(1)
        else:
            e_tok = event_embed(e_post, r, c_contact)     # 事件条件 fallback
            # U53 决策器：仅在报警时展开候选（定义 144/145）
            if progress_stalled(obs, S, event=(e_post, j_c)):
                a = decide(obs, S, Q_dec, A_dec_family[task_id])
                if a is ABANDON:
                    chunk = hold_block(obs, S)
                elif a in (PROBE, RETREAT):
                    chunk = [PRIMITIVE[a]] + replan_tail(obs, S, e_tok)
                else:
                    chunk = VLA.decode(fovea_tokens(obs, S), lang, S.KV, event=e_tok)
            else:
                chunk = VLA.decode(fovea_tokens(obs, S), lang, S.KV, event=e_tok)
            S.accept_log.append(0)
        # 3) 后处理：相位 / 接触守卫 / pivot 冻结/平衡守卫
        if not S.preamble_done:                          # U53 I53-3 + I54-4
            chunk = pose_preamble_guarded(obs, S, chunk) # 平衡裕度不足则 hold
        else:
            chunk = phase_guard(chunk, obs, S, task_id)  # 定义 156（可选）
            chunk = contact_guard(chunk, obs, S, e_post, c_contact)
            chunk = freeze_pivot(chunk, S.pi_p)
        # 4) 把下一块的推测任务交给 CAS 后台（定义 153/155）
        warp_ctx = ego_warp_context(obs, chunk, S)       # 腕 SE(3) warp + 头上一帧
        CAS.submit_spec(session=port_id, budget=SPEC_BUDGET,
                        task=lambda: spec_worker(obs, P_hist, chunk, S, warp_ctx))
        S.prev_chunk, S.prev_traj, S.visual_ctx = chunk, P_hist, warp_ctx
        S.prev_residual = r
        return pack(chunk, pivot=chunk.pivot)

    def spec_worker(obs, P_hist, chunk, S, warp_ctx):
        # 定义 153：正模型 rollout + 假设分支；仅使用 CAS 给的 slack
        hypo = build_hypotheses(P_hist, chunk, K=K_BRANCH,
                                events=A_dec_family[task_id])  # nominal+事件
        preds = {h: F_theta.rollout(P_hist, chunk, h) for h in hypo}
        batch = build_branch_batch(warp_ctx, preds, hypo, S.KV_shared)
        branches = decode_branches_batched(batch, preempt_at="decode_step",
                                           max_steps=SPEC_MAX_STEPS)
        if branches is not None:   # 若被抢占/超预算则保持 None → 下次 fallback
            S.branch = make_branch_set(branches, preds, hypo)
```

**算法 U54-CAS（共享后端调度：真实优先 + 可抢占推测）**

```python
class ConcurrentBackend:
    def __init__(self, model, n_ports):
        self.weights = model                      # O(1) 份权重，只读
        self.sessions = {p: new_session(p) for p in range(n_ports)}
        self.real_q, self.spec_q = EDFQueue(), SlackQueue()

    def serve_real(self, session, obs):
        req = self.real_q.push(session, obs, deadline=now() + D_REAL)
        while not req.done:
            # 每个解码步边界：真实请求优先，推测可被抢占
            if self.spec_q.running and (self.real_q.nonempty() or not self.has_slack()):
                self.spec_q.preempt_at_step_boundary()
            self.continuous_batch_step(real=[req] + self.real_q.ready_batch(),
                                       spec=self.spec_q.ready_if_slack())
        return req.result

    def submit_spec(self, session, budget, task):
        if self.slack() >= est_cost(budget):      # 定义 155：仅 slack 入场
            self.spec_q.push(session, task, budget=budget)  # 可抢占、低优先级
```

**算法 U54-Train（事件条件训练 + 分割校准，接 U53 GRP 骨架）**

```python
def U54_train(student, teacher, F_theta, q_phi, branch_adapter, WM, D_off, D_syn):
    for batch in loader(D_off, D_syn):
        # 1) 正模型/残差：真实轨迹 + GenReplay 扰动类型强标签 + 启发式弱标签
        P_obs = proprio_stack_and_diff(batch.obs, T_A)
        r = residual(P_obs, batch.actions, F_theta)
        loss_fm = mse(F_theta.rollout(batch.obs, batch.actions), batch.proprio)
        loss_ev = ce(q_phi(r), labels(batch, r))                 # F22/F29
        # 2) 事件条件分支：正确事件 + 错误事件硬负例 + 平滑正则
        e_true = labels(batch, r)
        A_hat = branch_adapter(batch.obs_pred, e_true, batch.lang)
        A_neg = branch_adapter(batch.obs_pred, shuffle(e_true), batch.lang)
        loss_br = bc(A_hat, batch.next_chunk) + smooth(A_hat, batch.prev_chunk)
        loss_hn = margin(A_hat, A_neg)
        # 3) 更新；LP 课程沿用 U53 定义 139
        step(loss_fm + loss_ev + loss_br + loss_hn)
        LP.update(...)
    # 4) 分割校准：留出集上选阈值，使误接受 ≤ alpha
    return calibrate_accept_threshold(branch_adapter, q_phi, D_cal,
                                      alpha=ALPHA_FA, tau_v=TAU_V, delta_a=DELTA_A)
```

### 5. 复杂度与延迟预算（单块，H100；含并发）

| 组件 | 延迟 p50 | 备注 |
|---|---|---|
| 本体堆叠差分 + PRS 残差/事件头 | ~3ms | 43×L floats + 轻量 MLP/GRU，定义 151/152 |
| 接受验证 + 真实新观测刷新适配器 | ~15–20ms | 接受路径核心成本，定义 154 |
| **接受路径块边界合计** | **~20–25ms** | 相比 U52/U53 完整解码 ~110ms，需 $\rho\gtrsim0.14$ 即不劣于基线 |
| 回退路径（真实请求） | ~110ms + 验证 ~15ms = ~125ms | 完整 VLA 解码 + 事件 token；p99 目标 ≤160–180ms |
| 后台推测（与块执行重叠） | 60–90ms/批（K+1≤4） | 仅在 $W_k$ 窗口与 CAS slack 内运行；可抢占；不计入真实请求关键路径 |
| 并发调度/抢占开销 | <2ms + ≤t_step | 抢占点=解码步边界；定义 155 |
| 动作平滑/安全守卫 | ~1ms | §6 统计规律性防线 |
| 训练（增量） | 8×H100×1–2 天（分支/适配器）+ 1–2×H100×2–3 天（正模型/事件头） | 复用 U53 GenReplay 与课程 |
| 推理服务 | 1×H100，N=3 端口共享权重 | 每会话独立 KV/历史；显存随 N 线性（小），权重 O(1) |

**实现注意**：$W_k$ 在评测中未知且可能随控制频率变化；会话在首块后在线测得到达间隔并自适应调整推测预算（首块不推测/直接 fallback，故无冷启动风险）。控制频率与数据集 30fps 的关系未在 README 说明（F29 ⚠），预算以实测 $W_k$ 为准。

### 6. 正确性论证

**命题 49（验证门下的延迟非退化与风险界）**：设完整解码耗时 $t_{\text{full}}$、验证+刷新耗时 $t_{\text{ver}}$、接受率 $\rho$。由定义 154，边界期望延迟 $\mathbb E[L]=t_{\text{ver}}+(1-\rho)t_{\text{full}}$，故当 $t_{\text{ver}}\le\rho t_{\text{full}}$ 时 $\mathbb E[L]\le t_{\text{full}}$；最坏 $p_{99}\le t_{\text{ver}}+t_{\text{full}}+$ 队列项，且队列项由定义 155 的真实优先/推测可抢占不变量约束。安全侧：拒绝时回退策略与无推测基线同分布；接受时设提交块分布与真实观测下完整解码分布的总变差为 $\delta_{\text{acc}}$，任务风险对动作分布满足 $L_{\text{risk}}$-Lipschitz，且误接受率 $\le\alpha$、误接受情形风险上界 $\Delta_{\max}$，则
$$\mathbb E[R_{\text{ProSpec}}]\le (1-\alpha)\big(\mathbb E[R_{\text{fresh}}]+\rho\,\delta_{\text{acc}}L_{\text{risk}}\big)+\alpha\Delta_{\max}.$$
因此只要接受门校准把 $\alpha$ 压低且 $\delta_{\text{acc}}$ 小，ProSpec 的期望风险不高于基线加上受控小项。∎（交换性/分布偏移下 $\alpha$ 保证会退化——这是 R492 的统计根源与保守阈值/监控的理由。）

**命题 50（位置本体残差对接触的一阶可检测性与时刻定位）**：在块内标称动力学下，外部接触力 $f_{\text{ext}}$ 通过广义力 $J^Tf_{\text{ext}}$ 进入动力学 $M\ddot q+C\dot q+g=\tau_{\text{cmd}}+J^Tf_{\text{ext}}$。对小块长与小幅接触，残差 $\delta q(t)=q^{\text{obs}}(t)-q^{\text{nom}}(t)$ 一阶近似为
$$\delta q(t)\approx\int_0^t G(t,s)J(s)^Tf_{\text{ext}}(s)\,ds,$$
其中 $G$ 为逆质量/阻尼脉冲响应。若观测格拉姆矩阵 $\mathcal O=\int_0^{T_a}G J^T J G^T ds$ 在接触方向上良态，则 $f_{\text{ext}}$ 可由最小二乘估计；逐帧回溯轨迹（定义 151）使残差阶跃的首次超阈位置给出接触时刻 $\hat j_c$，定位误差上界为 1 帧（当脉冲响应宽度小于帧间隔）。**不可检出情形**：$J^Tf_{\text{ext}}$ 落在不可观/被摩擦静默补偿方向，或模型 $F_\theta$ 误差大于接触信号——对应 R493，须按族标定并保留视觉回退。∎

**命题 51（并发调度不变量与 p99 约束）**：假设真实请求服务时间预算 $b_{\text{real}}$、会话到达间隔 $\ge W_{\min}$、真实请求利用率 $U_{\text{real}}\le C_{\text{res}}$。定义 155 的调度器中：① 真实请求始终优先于推测；② 推测只在 slack 内入场且在解码步边界可被抢占，抢占引入延迟至多 $t_{\text{step}}$；③ 连续批处理使同批真实请求共享一次权重读取，故 N 个同时到达真实请求的完成时间不超过单请求批处理时间 $B_{\text{real}}(N)$ 加抢占上界。于是任一真实请求完成时间 $\le$ 排队等待（由 EDF + 容量预留约束）$+B_{\text{real}}(N)+t_{\text{step}}$；推测任务对真实请求关键路径的贡献为零（仅占用空闲时隙）。状态隔离（每会话独立 KV/history/RNG、只读权重、无共享可变缓冲）保证 $S_i$ 的演进与并发其他会话无关；若实现违背隔离，则定义 155 不变量失效（R495）。∎

**命题 52（推测对反应延迟的压缩）**：设事件在块内第 $j$ 步发生（$1\le j\le T_a$），U53 反应路径需等到边界后完成完整解码（含报警时决策展开 $\Delta_{\text{dec}}$），额外反应延迟为 $(T_a-j)\Delta t+t_{\text{full}}+\mathbf 1_{\text{alarm}}\Delta_{\text{dec}}$；ProSpec 在接受分支下替换为 $(T_a-j)\Delta t+t_{\text{ver}}$，节省 $\Delta_{\text{react}}=t_{\text{full}}-t_{\text{ver}}+\mathbf 1_{\text{alarm}}\Delta_{\text{dec}}\approx90\text{–}130\text{ms}$（$t_{\text{full}}\approx110,\ t_{\text{ver}}\approx15\text{–}25$）。若拒绝则回到回退路径，不劣于基线的解码部分；且 PRS 的 $\hat j_c$ 估计让边界知道事件发生在块内何时，可在下一块选择与剩余偏差匹配的恢复分支。∎

### 7. 实验设计

- **S0' 接口与并发冒烟（~2 天）**：① 本地 `run_server.py` 起 N=3 端口共享后端，验证并发调用不阻塞、会话 `reset`/历史无串扰；② 实测状态键偏移 `[-T_a,…,0]` 能否在下一边界回溯上一块逐帧轨迹（F29）；③ 实测腕部相机按指令块做 FK/EE 自运动 warp 的离线预测误差；④ 用 `example_env` 的 action 校验验证分支/回退返回格式与 pivot/ee 键齐全；⑤ 测单请求与 N=3 并发延迟分解基线。
- **S1' 离线模型与校准（~1.5–2 周）**：32 数据集上拟合 $F_\theta$、训练事件头 $q_\phi$ 与分支适配器；用接触启发式 + U53 GenReplay 扰动/人手续段生成事件标签；按任务族报告事件 AUROC/混淆矩阵（contact/slip/collision/push/stall）、接触时刻定位误差、残差 vs 原始状态特征消融；在留出集做分割校准，报告误接受率-接受率曲线与动作平滑度；测量不同 $T_a$ 下 $W_k$ 与推测是否赶得上。
- **S2' 消融（~2.5 周，本地 32 任务 × 5 轴 × 20 trials）**：±ProSpec（关/仅名义/多事件）、$K\in\{1,2,4\}$、门限 $\tau/\tau_v/\delta_a$ 扫描、±PRS 事件 token、±CAS（单流锁 vs 并发调度）、±I54-4 平衡/相位、$T_a\in\{1,2,4,8\}$ 复扫；并发负载注入 N=1/3/6 同步/错峰到达；注入“错误分支”离线测试误接受；指标：平均成功率、步骤分、五轴分项、接受率、误接受率、p50/p99/方差、动作统计离群率、GVG（贪心/视觉一致性检查）。
- **S3' 官方提测**：预约时段全量评测，产出成功率、步骤分、五轴分项、延迟分位数与动作统计。
- **预期结果（*假设值，非实测*）**：U53 骨架（含 I53-2/I53-1/I53-3 中已通过消融者）基础上：I54-2 PRS 对族①④ +1.5–3pt，并给进展监控提供更早事件信号；I54-1 ProSpec 在接受率 60–80% 下边界 p50 ~25–35ms、反应延迟节省 ~90ms，成功率 +1–3pt（恢复更及时、减少滑脱后继续执行）；I54-4 +0.5–2pt（若规则/URDF 允许）；I54-3 不直接加成功率，但把 N=3 并发真实请求 p99 压到目标 ≤160–180ms、方差显著下降，守住 §6 可信度并避免争抢造成的潜在失分；总体目标：成功率较 U53 基线 +3–7pt，同时延迟方差下降。
- **判停准则**：① 误接受率 >2% 或 ProSpec 成功率低于无推测对照 >0.5pt → 关闭推测，只保留 PRS + 完整解码（I54-1 降级为纯缓存/批处理）；② 事件 AUROC <0.75（关键事件）或 PRS 下游增益 <1pt → 事件头不用于条件化，只保留差分辅助特征；③ 真实请求 p99 恶化 >20ms 或发现会话状态串扰 → 回退 I52-4 队列隔离、禁止后台推测；④ 腕部 warp 预测误差过大导致接受率 <30% → 推测只做决策分支预取（retreat/probe），不做整块提交；⑤ I54-4 规则禁止/URDF 失配/守卫误触发高 → 降级回 I53-3 冻结/仅 height+腰。

### 8. 风险登记 R492–R500（承接 U53 R484–R491，编号连续）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| **R492 推测误接受（错误事件/过时视觉分支在开环 T_a 步执行）** | **不可逆偏差放大、成功率下降** | **中** | 分割校准 $\alpha\le0.01$ + 视觉一致性门 + 动作平滑/安全集门 + 错配硬负例 + 同族小 $T_a$（2–4）；判停①立即回退无推测 |
| R493 PRS 残差混淆模型误差与接触/不可观方向 | 事件头误触发、资源浪费 | 中高 | 按族标定 + 不确定性阈值 + 结合视觉/位置先验；判停②降级为辅助特征 |
| R494 推测抢占/批处理伤真实请求 p99 与方差 | §6 可信度失分 | 中 | 真实优先 EDF + 仅 slack 入场 + decode-step 抢占 + 预算上限；N=1/3/6 压测；判停③回退队列隔离 |
| R495 共享后端会话状态泄漏 | 动作错乱、灾难性失分 | 低中 | 每会话独立 KV/历史/RNG、只读权重、reset 隔离单测与并发压力测试 |
| R496 分支切换造成动作统计异常/跳变 | §6 动作 regularity 受损、策略抖动 | 中 | 分支块与上一块平滑正则 + 接受门 $\psi_{\text{act}}$ 阈值 + 无优势时默认 EXPLOIT/fallback |
| R497 腕部相机 ego-motion warp 失准（遮挡/新物体/头部移动） | 接受率低或误接受 | 中高 | 离线测 warp 误差、头部取上帧近似、验证门拒绝大视觉差、接受率<30% 时只预取决策分支；判停④ |
| R498 事件标签稀缺/合成-真实缝隙（继承 R487） | 事件头泛化差 | 中高 | 真实残差弱标签 + GenReplay 扰动强标签 + 保留无事件条件对照 + 使命中率低时不启用 |
| R499 并发调度/分支解码实现复杂、死锁或超时 | 延迟尖刺、交互失败 | 中 | 先做单进程双队列 MVP、可一键关闭推测、超时强制 fallback；完整压力测试 |
| R500 `lower_body` 语义/URDF/平衡守卫失配（继承 R488） | I54-4 失稳或无效 | 中 | S0' 核对顺序与 FK、准静态保守阈值、默认关闭；判停⑤降级到 I53-3 冻结 |
| **R483（继承·最大结构风险）T_a 三难** | 块内开环盲区 vs 延迟稳定不可兼得 | 高 | ProSpec/PRS 不消除盲区，但把块边界价值密度提高（反应延迟 −90ms、事后块内轨迹可见）；T_a 仍按 U52 取 2–4 并对接受分支取同族更短块；不宣称解决 R483 |

### 9. 风险累计谱系

- U47→U52：采样偏差 → 金融定价 → 实时风险状态 → 场景图迁移上界 → 流式证书（存档）→ 接口延迟预算。方法论主线：「预算迫使稀疏化」。
- U52→U53：动作目录全景盘点——「必填通道被置零」/「空置自由度藏在接口字缝里」；预算视角从热力学→接口延迟→生成预算（Q_gate/λ_syn）。
- **U53→U54**：从“空置自由度”推进到**空置资源**：静态时间堆叠是一根免费的**回溯传感器**（位置级本体可看块内轨迹），块执行盲区是一段免费的**推测算力窗口**，N 端口并发是必须正面调度的**共享资源**。方法论主线更新为：「接口不只有自由度，还有时间常数与并发语义——约束本身定义了可被复用的时间/带宽/算力」。
- 下一轮（U55）若灵感词落在「力反馈/触觉/接触动力学」：PRS 残差接触代理可作为无传感器基线，下一轮应叠加接触级表示/主动探测；若落在「多机协同/分布式推理」：直接扩展 CAS，但警惕做成与评分机制不耦合的“机队调度”叙事（U51 教训）；若落在「评测/基准」：S0' 的 N 端口并发与偏移回溯实测应升级为基准工具。

### 10. 来源与检索日期

**本轮新增/复核（2026-12-17）**：
1. https://github.com/unitreerobotics/unibot_submission README.md（**复核**：§2 观测目录=四路 480×640 图 + 位置级本体 43 维 + language、无速度/力/触觉键；`obs_delta_indices` 静态选择+帧偏移堆叠规则；`language` 整集不变；§1/§3 `action_chunk_size` 静态且按序执行全部 $T_a$ 步、ee/joint 互斥+shared pivot/gripper/token；§5 N 台机器人随机顺序、N 连续端口并发、共享后端必须处理并发避免阻塞/膨胀、端口状态隔离、精确 N 另行公布、`run_server.py`/`PolicyService`；§6 延迟+波动+动作统计规律记录并可能公布。）
2. 沿用 U53 已核验来源（2026-12-16）：challenges 页 32 任务/32000 episodes/169h；leaderboard 页仍 Coming Soon；HF 数据卡 G1_Dex1_HangCup 的 schema（pivot[7]=vx,vy,angle_z,pivot_3..5,height；lower_body[15]=双腿12+腰3；四机位 30fps）；unifolm-world-model-action README（Simulation Engine 交互式合成数据；WMA 部署 action_horizon=16/15Hz）；WMA HF 模型卡许可出入；superdata/sota2 旁证；飞书规则文档无法抓取（NOINDEX）。
3. U52/U53 已核验 arXiv 条目继续有效（π0=2410.24164、OpenVLA=2406.09246、RDT-1B=2410.07864、UMI=2402.10329、Diffusion Policy=2303.04137、ACT=2304.13705、GR00T N1=2503.14734、Real-Time Chunking=2506.07339、Tent=2006.10726、TSCL=1707.00183、Interactive Perception=1604.03670、UniSim、IRASim、DreamerV3、ExBody、HumanPlus、MimicGen、"Decoupled Q-Chunking"）。
4. 经典/方法文献（**凭常识引用，本轮未联网核验**）：Leviathan et al., "Fast Inference from Transformers via Speculative Decoding", ICML 2023；Yu et al., "Orca: A Distributed Serving System for Transformer-Based Generative Models", OSDI 2022；Angelopoulos & Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification", 2021；Ijspeert, "Central pattern generators for locomotion control in animals and robots: a review", Neural Networks 2008（U53 已引）。
5. 用户给定、公开渠道未核实（沿用 U53 F14/F29 ⚠）：榜首成功率 <30%；5 类泛化场景划分；`pivot_3..5` 中间三维官方语义未公开；评测控制帧率及状态帧保留策略未在 README 标明（F29 需 S0' 实测）。

**当前最值得押注的创新点**：**I54-1 × I54-2 的耦合（ProSpec + PRS）**——它把 U53 唯一未利用的两类接口资源同时变成收益：位置级本体堆叠做块内回溯/残差事件（无传感器接触代理），块内执行盲区做并发推测窗口（把边界反应延迟降 ~90ms），而验证门、回退路径与误接受判停把风险限制在可测可关的范围内；基础设施侧 CAS 是 N 端口真实并发下守住 §6 可信度的必需项。黑马次押 I54-4（pivot 本体平衡守卫）——零算力、若 `lower_body` 语义/URDF 对得上即确定性增量。
<!-- ARTIFACT:END -->