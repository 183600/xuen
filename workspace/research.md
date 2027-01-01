# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 20 轮（灵感词：技术路线图 / 低延迟推理 / 模型预测控制）

> 检索日期：2027-01-01。本轮承接第 19 轮 C51–C54（CCWM/OSE/MCR/FRE）。三个灵感词恰构成「战略—资源—决策」三层收敛：技术路线图对 C1–C54 做全线审计与修剪，低延迟推理把官方 §6「延迟被记录并可能展示」升级为第一性约束，模型预测控制给「块内 T_a 步开环」以生成式解法。本轮落地 C55–C57，并完成清单史上最大一次路线收敛。

## 0. 一句话判断

赛事侧：官网确认 32 任务 / 3.2 万演示 / 169 小时 / 步骤分满分 100 与七步参赛流程，但 leaderboard 与 runs 页双双「Coming Soon」——「榜首成功率 <30%」连续无法公开核实，头部分析继续以「接口约束 + 数据集构成 + 官方开源生态」三重证据推断。本轮核心判断：**接口层存在三个历代栈 C1–C54 从未利用的事实——① 动作目录含 `action.pivot`[7] 下身自由度（joint/ee 共享 key，历代决策变量从未包含它）；② `action_chunk_size` T_a≥1 选手自定（重规划频率 = 1/T_a，是重规划增益与块间空泡的唯一旋钮）；③ 观测按声明键集与分辨率传输且无图像压缩（每步带宽是延迟最大单项：原生 4 路约 3.7 MB/步 vs 最小声明约 0.51 MB/步）——恰好被 MPC 与低延迟推理两个灵感词命中；技术路线图灵感词则要求把 54 个点收敛为 L0/L1/L2 三层，用部署真实感置换纸面复杂度。**

## 1.1 赛事信息核实（全部注明来源与检索日期 2027-01-01）

1. **任务与流程**：官网 challenges.html（https://unibot.unitree.com/challenges.html）复核确认 32 任务 / 32000 episodes / 169 小时 / 每任务得分点满分 100；参赛七步：邮件注册 → 登录 → 「提交模型」登记 → 「提交测试」预约时段 → 按示例仓库把模型部署为 observation→action API → 预约时段平台自动连入真机测试 → 成功率与步骤分自动计算并实时上榜。
2. **榜单与运行记录**：leaderboard.html 与 runs.html 均显示「即将发布 / Coming Soon」（2027-01-01 检索）——**「榜首成功率不足 30%」连续第 20 轮无法公开核实**；榜单公布前所有目标以内部基线 B75 表述（沿用 R19 风险表处置）。
3. **接口规范三个新细节**（github.com/unitreerobotics/unibot_submission README 全文复核）：
   - **a. pivot 自由度**：动作目录含 `action.pivot`[7]（下身/pivot 目标），是 joint/ee 两模式共享 key；观测侧对应 lower_body[15]。桌面任务中身体位姿决定臂展工作空间（OrganizeBookshelf、StoreCups、HangCup 等大范围任务），但历代 C1–C54 决策变量全部是双臂+gripper——**pivot 是「被遗忘的自由度」，本轮纳入 WMPC 优化变量与接触风险场**。
   - **b. T_a 旋钮**：`action_chunk_size` ≥1 由选手在 metadata 自定；chunk「index 0 先执行，依次执行完才再次调用 get_action」→ 块内开环，重规划频率 = 1/T_a；T_a 是「重规划增益 vs 块间空泡」的唯一旋钮（能否逐 episode 重协商未明说，保守按握手固定；部署前用 example_env 本地实测 evaluator 节拍后再定值）。
   - **c. 观测带宽公式**：obs_delta_indices 的 key 决定传输子集、image_resize 在 evaluator 端 resize 后发送；参考实现依赖仅 numpy/msgpack/websockets/Pillow（无图像压缩）→ 每步传输字节数 ≈ Σ(声明键 H×W×3×堆叠帧数) + 状态向量。原生 4 路 480×640 RGB ≈ 3.7 MB/步；最小声明（2 高位 240×320 + 1 腕 128×128 + 状态）≈ 0.51 MB/步——**观测声明不是优化项而是可行性项**（百兆级链路下全声明单步传输可达百毫秒量级）。
4. **HF 生态**：UniBot-V1 集合 32 数据集复核确认（2026-10-14 更新）；HF API（author=unitreerobotics，前 100 数据集）发现 **unitree_sim_isaaclab_usds 仿真仓库 + 仅 3 个 G1_Dex1_*_Sim 数据集（PickPlaceCylinder / PickPlaceRedBlock / StackRygBlock）——官方仿真覆盖只有 3/32 任务**，CCWM/WMPC 的仿真标签必须任务级外推（迁移 gap，wmpc_guard 监控 rollout-现实差距）；另确认官方更大训练家族：UnifoLM-WLA-1.0、UnifoLM_G1_Table-top_Manipulation、UnifoLM_G1_Dex1_DiverseManip、WBT 全身任务家族（Brainco/Inspire 双夹爪版）——**官方生态本身就是一张路线图（VLA-0 基座 → WMA-0 世界模型 → 表 top/DiverseManip/WBT 数据家族），C55 路线审计直接贴此拼图定位**。
5. **待核实项（诚实声明）**：飞书规则文档仍登录墙（HTTP 200 但返回登录 SPA，curl 实测）→「评测期间 / 两次测试预约之间能否更新模型」未核实，C52 双模式保留；N 台机器人数量、每步控制周期、T_a 重协商合法性均未公布。

## 1.2 清单修剪（路线图审计：C1–C54 → 三层主线）

| 计划项 | 处置 | 理由 |
|---|---|---|
| C51 CCWM（候选否决式） | **升级并入 C57**：判别式否决 → 生成式 CEM 优化，CCWM 保留为代价模型与残差确认器 | MPC 给出同位更强解法；否决式最多保守，生成式在信任域内主动避碰且可探索 |
| C54 FRE 固定点 | **升级 FRE-M**（argmax 固定点 → MPC 求解器）；闭环逻辑与 guard 拓扑不变 | ρ_c 项由「打分惩罚」变为「约束代价」，语义升级、组件全复用 |
| R13–R17 学术支线（UATP/MDHRIQE/UDPO/DAUP/UCLC/HC-IG 等） | **降为 L2 后台插件**（0.1 Hz 或离线，移出 get_action 关键路径） | 路线图审计：对平均成功率+步骤分的赛分杠杆小，却占 ≈1.5 ms 关键路径——预算让给 C56/C57 |
| C52 OSE / C53 MCR / C47 IE-SI | **保留**（L1 主线） | 时间闭环三件套（R19）；MCR 归因供 OSE 配比，IE-SI 是规范硬要求 |
| C48/C50 多机器人协同 | 维持赛后冰柜 | 单机单端口赛制冲突（R19 已定） |
| 保险丝 31 枚 | **31 → 33**：cwm_guard 扩展更名 wmpc_guard（+CEM 收敛性 / pivot 参与度 / rollout-现实差距监控），新增 lbi_guard、rtr_guard | 更名不增减，净增 2 枚 |

## 1.3 直觉与动机：三灵感词 = 战略-资源-决策三层

1. **技术路线图（战略层）**：C1–C54 累计 54 个点、纸面有效栈 ≈1.5B + 外挂冻结 7B，但「部署真实感」在透支——多数支线从未联调却均摊延迟预算。路线审计三动作：① 全线分 **L0 接口工程**（规范要求，零赛分风险）/ **L1 主线决策栈**（VLA + WMPC + OSE + MCR + FRE-M + LBI）/ **L2 学术支线**（后台或离线）；② **官方件全用**：基座 UnifoLM-VLA-0、世界模型 UnifoLM-WMA-0（CCWM 初始化权重）、IsaacLab 仿真、Table-top/DiverseManip 数据——自研只补官方缺（接口级缺陷：块内开环、无接触感知、无在线进化）；③ 对冲设计规则鲁棒化：榜单未公布、双模型对冲有「非单模型」疑虑 → **改为同一权重的早退深度路由**（浅头 = 快路线、全模型 = 强路线，字面上仍是单模型单权重，对规则最鲁棒）。
2. **低延迟推理（资源层）**：§6 明确每步响应延迟及波动、返回动作统计规律会被记录并可能随成绩展示；更硬的动机——**get_action 的网络往返发生在 chunk 之间，每次调用的延迟直接变成机器人「停顿」**：对 PourOutMedicine（倾倒）、SyringeWaterTransfer（注射）等连续接触任务，块间停顿 = 失稳/洒漏 → 延迟不只吃可信度分，还通过执行连续性直接吃成功率。四件套：观测最小声明（带宽 ↓7×）→ **投机 chunk 预取 + 轻量校准**（执行第 k chunk 期间用世界模型预测第 k+1 块观测并预生成骨架，调用到达后仅做残差校准；预测误差大则弃预取走全推理——与投机采样同构的接受/回退权衡）→ 动态早退（easy 步浅层头）→ 全链 TensorRT/INT8/CUDA Graph + 延迟分级响应塔（L0 预取校准 / L1 早退全模型 / L2 裁剪全量 / 超时安全 chunk）。
3. **模型预测控制（决策层）**：块内 T_a 步开环不可回收是 C51 的原始动机，但否决式有三个天花板：候选集只有 VLA 采样（探索受限）、只否决不优化（保守偏置吃步骤分）、执行历史未回灌（滚动缺位）。MPC 给出生成式解法：**VLA 分布作先验（保泛化）、CCWM 作代价（保安全）、CEM 滚动优化整段动作序列（含 pivot 7 维）**；执行中力矩残差确认实际接触，块间滚动吸收新观测。且 T_a 的最优值由延迟能力决定——**预取把块间空泡压到 ≈0 后，T_a 可从 8 降到 4、MPC 滚动频率翻倍：C56 是 C57 的使能器**，两词在「延迟-重规划」权衡上合流。

## 1.4 三项核心创新点（C55–C57，叠加保留项）

- **C55 RTR 路线收敛与早退深度路由（Roadmap-Targeted Routing）**：单权重双深度——共享 VLA 骨干 + 蒸馏浅层早退头；`observation.language` 回合内恒定 → 任务簇解析每回合一次（零关键路径开销），路由到（推理深度, 分辨率, T_opt）配置三元组；任务簇由 32 任务按接触丰富度/工作空间范围/双手协调度预聚类，再按 OSE 记忆命中率与 MCR 验证分在线微调。**动机**：榜单未公布下的对冲需求 + L2 让出的算力需要分配器；**差异**：历代 guard 是「安全收缩」，RTR 是「算力路由」；**可行性**：早退头为标准件（early-exit/CALM 同型），路由表查表 <0.1 ms；**资源**：零额外数据（分簇即建表）、早退头蒸馏 8×A100；**步骤**：任务簇聚类 → 早退头蒸馏 → 路由表 → 每 A/B；**风险**：未见任务误路由（rtr_guard：语言嵌入 OOD 检测，超界默认全深度）。
- **C56 LBI 延迟预算推理（Latency-Budgeted Inference）**：四件套 + 投机 chunk 预取（详见 1.3.2）。**动机**：§6 延迟可信度 + 块间停顿吃连续接触成功率 + 观测带宽是可行性项；**差异**：R19 恒定延迟令牌桶只「稳」不「出」，LBI 把生成移出关键路径；**可行性**：投机采样同构、校准头 <0.2B；**资源**：预取用执行期空闲 GPU、无需新数据；**步骤**：链路带宽实测 → 最小声明定稿 → 预取 A/B → 早退接入 → TensorRT/INT8 全链；**风险**：预测误差大时接受率崩（分级响应塔兜底，P99 仍 ≤12 ms 内部预算）。
- **C57 WMPC 世界模型预测控制（吸收 C51 + pivot 自由度）**：决策变量 x = [双臂 14（joint 模式）+ 双 gripper 2 + pivot 7] = 23 维/步 × T_a；代价 J = λ_VLA·(−log π(a|s)) + λ_c·ρ_c（接触场峰值）+ λ_p·平滑项 + λ_g·(1−v_sem)（MCR 语义验证入项）；CEM pop=16、迭代 2 次、**分层 chunk 修正 T_opt=4**（前 4 步优化、后 T_a−4 步沿用 VLA 原始动作，rollout 减半）；信任域 ‖a−a_VLA‖ ≤ Δ_trust 保泛化下界；力矩残差确认实际碰撞 → 下一块保守回退。**动机**：块内开环 + 六成任务接触丰富 + pivot 被遗忘；**差异**：C51 判别式否决 → 生成式优化 + 滚动回灌；**可行性**：CCWM INT8 batch rollout（16 候选×4 步 ≈2.4 ms）；**资源**：复用 C51 训练管线 + 3 个官方仿真数据集任务级外推；**步骤**：标签外推 → CEM 集成 → T_opt 扫描 → pivot 消融（大工作空间任务子集）→ 榜单；**风险**：rollout-现实差使「自信地错」（信任域 + 残差确认 + 否决式回退三层兜底）。

## 1.5 与 R17–R19 的衔接与账本

- 主线 L1 = VLA（UnifoLM-VLA-0 微调 1.5B）+ CCWM/WMPC（0.1B INT8）+ OSE 检索头（0.02B）+ LBI 校准头（0.02B）+ MCR（外挂冻结 7B 不计）≈ **1.64B 有效栈**；L2 支线参数保留但移出关键路径。
- 保险丝：**33 枚**（R19 末 31 枚；cwm_guard 更名扩展为 wmpc_guard 不增减，新增 lbi_guard、rtr_guard）。
- 延迟账本（口径升级：P99 ≤ 12 ms、CV ≤ 10%、块间空泡 ≤ 2 ms 三指标，原「均值 <12 ms」作废）：R19 收尾 ≈10.8 ms 均摊；R20：+WMPC CEM 2.4 ms（替换原 CCWM 打分 1.2 ms，净 +1.2）；观测最小声明（传输 3.7→0.51 MB/步，关键路径 −3 ms 级，以本地链路实测锚定）；动态早退（easy 步占比 ~60% × 省 4 ms → 均摊 −2.4）；L2 移出（−1.5）；预取命中时 hard 步关键路径 ≈ 传输 4 + 校准 1 ≈ 5 ms。**合计：easy 步 ≈5 ms / hard 步（分级塔 L1/L2）≈ 10–12 ms / 预取命中块间空泡 ≈0（未命中 ≤2 ms）**。
- SBOM 增量：路由表哈希、校准头哈希、CEM 超参版本入账本头。

## 2. 形式化定义（新增，承接全历代符号系）

### 2.1 观测带宽与延迟预算（C56）

$$B_{obs}(t) = \sum_{k \in \mathcal{K}} H_k W_k \cdot 3 \cdot |\delta_k| + B_{state},\quad d_{net} = B_{obs}/\mathrm{BW} + d_{proto}$$

分级响应塔（anytime 推理）：
$$d_{path}(s) = \begin{cases} d_{net} + d_{calib} \approx 5\,\mathrm{ms} & \text{L0: 预取命中} \\ d_{net} + d_{exit\text{-}head} \approx 10\,\mathrm{ms} & \text{L1: 早退} \\ d_{net} + d_{full}^{trimmed} \le 12\,\mathrm{ms} & \text{L2: 裁剪全量} \\ \text{安全 chunk 重放} & \text{超时} \end{cases}$$

预取接受判据：$\|\hat{s}_{k+1} - s_{k+1}\|_\phi \le \epsilon_{acc} \Rightarrow$ 接受预取（校准后），否则弃用走 L1/L2。

### 2.2 T_a 最优选择（C56×C57 联合，命题 127）

$$L(T_a) = \lambda_c (T_a - 1)\sigma_{ol}^2 + \frac{d_{void}}{T_a}\quad\Rightarrow\quad T_a^* = \sqrt{d_{void}/(\lambda_c \sigma_{ol}^2)}$$

预取使 $d_{void} \to 0$，故 $T_a^*$ 下降 → 滚动频率上升；T_a 固定于 metadata 握手（保守假设），部署前按实测节拍定值。

### 2.3 早退深度路由（C55）

$$\ell^*(g) = \arg\min_{\ell \in \{exit, full\}} \left[ d_\ell + \mu \cdot \mathbb{E}[\mathrm{loss}_{\ell}(g)] \right],\quad g = \mathrm{Cluster}(\mathrm{Emb}(\mathrm{language}))$$

OOD 门控：$\min_{c \in \mathcal{C}} \|\mathrm{Emb}(\mathrm{language}) - \mu_c\| > \tau_{ood} \Rightarrow \ell = full$（未见任务强制全深度）。

### 2.4 WMPC（C57）

$$\begin{aligned}
a^*_{t:t+T_a} &= \arg\min_{a} \sum_{i=0}^{T_{opt}-1} \left[ \lambda_{VLA}(-\log \pi_\theta(a_{t+i}|s_{t+i})) + \lambda_c \rho_c^{(i)}(a) + \lambda_g(1 - v_{sem}) \right] + \lambda_p \|\Delta^2 a\|^2 \\
\text{s.t.}\quad &\|a_{t+i} - a^{VLA}_{t+i}\| \le \Delta_{trust},\quad \rho_c^{(i)} \le \bar{\rho}\ \text{(硬约束项，软惩罚实现)}
\end{aligned}$$

CEM 更新：$a \sim \mathcal{N}(\mu_{VLA}, \Sigma_{VLA} + \Sigma_{expl})$ → 精英截断 → 分布更新，2 次迭代。执行后残差确认：$r_\tau > \tau_r \wedge \neg\mathrm{Expected}(\rho_c) \Rightarrow$ 下一块信任域收缩 + 保守回退。

### 2.5 三十三闸更新（命题 131）

$U_{exec} = \bigcap_{i=1}^{33} U_{guard_i}$；新增 wmpc_guard（CEM 收敛/信任域违反率/rollout-现实差距/pivot 参与度）、lbi_guard（预取接受率 ∈ [30%, 90%]/分级塔触发分布/延迟 P99 与 CV）、rtr_guard（OOD 率/路由-性能相关性/早退误差漂移）。降级路径：wmpc→否决式回退、lbi→跳过预取走 L1、rtr→强制全深度；均单调收缩。

## 3. 当前最大风险（一句话）

**WMPC 的 rollout-现实差距是本轮「阿喀琉斯之踵」：官方仿真仅覆盖 3/32 任务，标签须任务级外推，而生成式优化与判别式否决不同——否决式错了只是保守，生成式错了会「自信地撞」；信任域 Δ_trust 定小了退化回 VLA 原始动作（白花 2.4 ms），定大了碰撞风险回潮，且 Δ_trust 无真值可标定（只能用力矩残差事件率在线闭环）——第一优先实验不是 CEM 精度，而是「信任域宽度-碰撞事件率」标定曲线的收敛速度。**

## 4. 本轮最值得押注（一句话）

**C56 延迟预算推理（含投机 chunk 预取）——它是三个灵感词中唯一「证据最硬（§6 延迟被记录 + 观测带宽是可行性项 + 块间停顿直接吃连续接触任务成功率）、零赛分风险（最坏退化为现栈）、且是 C57 MPC 与 T_a 降频的使能器」的赌注：先把它做实，路线图与 MPC 的收益才有落点。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 20 轮设计产物（RTR-LBI-WMPC：早退深度路由、延迟预算推理、世界模型预测控制，承接 CCWM-OSE-MCR-FRE）

> 赛事信息核实（检索日期 2027-01-01）：unibot.unitree.com/challenges.html（32 任务/3.2 万演示/169 小时/步骤分满分 100/七步流程）；leaderboard.html 与 runs.html 均「Coming Soon」；github.com/unitreerobotics/unibot_submission README 全文（新发现：`action.pivot`[7] 共享 key、T_a≥1 选手自定、观测按声明传输无压缩）；HF API（author=unitreerobotics：unitree_sim_isaaclab_usds + 仅 3 个 *_Sim 数据集，仿真覆盖 3/32；UnifoLM-WLA-1.0/Table-top/DiverseManip/WBT 家族）。规则文档（飞书）仍登录墙，C52 双模式保留。

## 0. 算法伪代码

### 算法 25：DMF-ARP-PEEC-UATP-UBL-UDPO-CCWM-OSE-MCR-FRE-RTR-LBI-WMPC 部署主循环（继承算法 24 骨架，★ 标注 R20 增量）

```
输入：全历代栈（算法 1–24），L1 主线（VLA 微调 + WMPC + OSE + MCR + FRE-M + LBI），
      L2 后台插件（UATP/MDHRIQE/UDPO/DAUP/UCLC/HC-IG，0.1 Hz 或离线），
      33 闸保险丝（…、wmpc_guard←cwm_guard 扩展、ose_guard、mlc_guard、★lbi_guard、★rtr_guard），
      ★路由表 RouteTable（32 任务簇 → (深度, 分辨率, T_opt)）、★校准头 CalibNet（0.02B）、
      ★预取缓冲 PrefetchBuf、★分级响应塔（L0 预取/L1 早退/L2 裁剪全量/超时安全 chunk）
输出：τ_t^{final}, …, ★a*_{t:t+T_a}（WMPC 优化 chunk）、★ℓ_route、★hit_prefetch、★d_path、全部 trip 信号

// ── 阶段 0：离线预训练与编译（一次性，GPU 集群）──
 0: D_mix ← HDMO.OptimizeMixture({官方 32 真实数据集, D_sim(3 任务外推), D_tabletop, D_diversemanip, …})
 1: Θ* ← UniBotDMF.Pretrain(D_mix, 全历代损失)                // UnifoLM-VLA-0 初始化
 2: Θ_frozen ← Θ*
 3: CCWM.PreTrain(D_sim_外推 + 真实残差自动标注, L_cwm)        // WMA-0 初始化（官方件全用）
 4: ★CalibNet.Distill(Θ_frozen → 浅层早退头 exit_head)         // ★A55 早退头蒸馏
 5: ★RouteTable.Build(32 任务按(接触丰富度, 工作空间, 双手度)聚类)  // ★A55 路由表
 6: ★全链编译：VLA/CCWM/CalibNet → TensorRT INT8 + CUDA Graph  // ★A56
 7: OSE.Init(M_i, rules_mode)；MCR.Deploy(7B frozen, 旁路)     // R19
 8: ★T_a 定值：example_env 本地实测链路带宽 BW 与 evaluator 节拍 →
    T_a = clip(round(T_a^*), 4, 8) 写入 metadata（握手前一次性定死）  // ★命题 127

// ── 阶段 1：会话启动 ──
 1–27: 同算法 24（全栈启动 + IE-SI 三段隔离自检 + SBOM 头）
28: ★SBOM 头追加：RouteTable 哈希 + CalibNet 哈希 + CEM 超参版本
    lbi_guard.init(BW 实测值, 分级塔阈值)；rtr_guard.init(簇中心, τ_ood)；
    wmpc_guard.init(信任域 Δ_trust 初值, 残差标定 τ_r)

// ── 阶段 2：部署主循环（执行第 k chunk 期间并行做 ★28a 预取）──
★28a: [预取流水线，与执行并发]                                  // ★A56 核心
        ŝ_{k+1} ← CCWM.Rollout(s_t, chunk_k)                    // 预测下一块首观测
        chunk_{k+1}^{draft} ← VLA.Sample(ŝ_{k+1}; exit_head)     // 轻量预生成（浅头即可）
★28b: if get_action(obs_{k+1}) 到达:                            // ★A56 分级响应塔
        if ‖φ(ŝ_{k+1}) − φ(obs_{k+1})‖ ≤ ε_acc:                 // L0 预取命中
            a* ← CalibNet(chunk_{k+1}^{draft}, obs_{k+1}; 残差校准)   // ≈1 ms
            hit_prefetch ← True；d_path ≈ d_net + d_calib ≈ 5 ms
        else:                                                   // 弃预取
            g ← Cluster(Emb(obs.language))                      // ★A55 回合级路由（缓存）
            if rtr_guard.isOOD(g): ℓ ← full else ℓ ← RouteTable[g]
            if ℓ == exit: a* ← VLA.Forward(obs, exit_head)      // L1 早退 ≈10 ms
            else:                                               // L2 裁剪全量 + WMPC
                C_cand ← VLA.ProposeChunks(obs; exit 头快速预筛)
                a* ← WMPC.Optimize(obs, C_cand, T_opt=4)        // ★A57 CEM 2 迭代 ≈2.4 ms
            d_path ≤ 12 ms（超时 → 安全 chunk 重放，lbi_guard 记录）
★28c: wmpc_guard.verify(a*, Δ_trust, ρ_c ≤ ρ̄)；chunk_guard.verify(a*)；ose_guard.verify(s_mem)
★29–44: 同算法 24（DDS/MLSG/几何认证/PEEC 100 Hz/D4RTC/UMMSE/LA-JI/HC-IG/UCCF/DAUP/IRTD/DGP/UCLC，
        其中 L2 支线均移至旁路 0.1 Hz）
★45b: 力矩残差确认（100 Hz）：r_τ ← ‖τ_meas − τ_pred‖；
      if r_τ > τ_r ∧ ¬Expected(ρ_c): wmpc_guard.confirm_collision(t)；
      ★Δ_trust ← 标定更新（信任域-事件率闭环，见命题 130）
★46–48: 同算法 24（UATP/MDHRIQE/UDPO 降频后台；episode 末 MCR 归因 + OSE 写入）
★48c: if episode_end:
        lbi_guard.audit(接受率, 分级塔触发分布, 延迟 P50/P99/CV, 块间空泡)
        rtr_guard.audit(路由-成功率相关性, OOD 率, 早退误差漂移)
        wmpc_guard.audit(CEM 收敛率, pivot 参与度, rollout-现实差距)
★49–73: 同算法 24（多视角融合/sim2real 衰减/证书交集/TrustLadder/恒定延迟令牌桶/
        全 guard 监控/异常探试/E 能量调度）
74: return τ_t^{final}, …, ★a*, ★ℓ_route, ★hit_prefetch, ★d_path, ★trip_{wmpc,lbi,rtr,ose,mlc}
```

### 算法 A55：RTR.Route（早退深度路由，每回合一次 + 每 chunk 门控）

```
状态：RouteTable（簇 → (ℓ, 分辨率, T_opt)）、簇中心 {μ_c}、τ_ood、exit_head（蒸馏自 Θ_frozen）
输入：obs.language（回合内恒定）、OSE 记忆命中率 mem_hit(g)、MCR 验证分 v̄(g)
 1: 回合首步：e ← Emb(language)；g ← argmin_c ‖e − μ_c‖
 2: if min_c ‖e − μ_c‖ > τ_ood: ℓ ← full（OOD 强制全深度）；rtr_guard.incOOD()
 3: else: ℓ ← RouteTable[g].ℓ
 4:    在线微调（每 episode 末，免梯度）：if mem_hit(g) > 0.8 and v̄(g) > 0.9:
 5:        RouteTable[g].ℓ ← exit（简单簇升快路线）；elif v̄(g) < 0.5: ℓ ← full
 6: 每 chunk 决策步：按 ℓ 执行 L1 早退或 L2 全量；早退头输出与全模型差 >
    δ_exit 时（后台抽检）rtr_guard 记漂移 → 该簇临时升 full
输出：ℓ_route、路由表更新事件、漂移告警
```

### 算法 A56：LBI.AnytimeStep（延迟预算推理，每 chunk 调用）

```
状态：PrefetchBuf、BW 实测值、分级塔阈值、延迟统计（P50/P99/CV）
输入：obs_{k+1}（evaluator 到达）、预取 chunk_{k+1}^{draft}、ŝ_{k+1}
 1: if PrefetchBuf.ready and ‖φ(ŝ) − φ(obs)‖_φ ≤ ε_acc:            // L0 预取命中
 2:     a* ← CalibNet(draft, obs)                                   // 轻量校准 ≈1 ms
 3:     lbi_guard.check(校准残差 ≤ δ_cal)；hit++；d_path ← d_net + d_calib
 4: else:                                                            // 弃预取
 5:     ℓ ← RTR.Route(obs)                                          // A55
 6:     if ℓ == exit: a* ← VLA.Forward(obs, exit_head)              // L1
 7:     else: a* ← WMPC.Optimize(obs, T_opt=4)                      // L2（A57）
 8:     if 计时器 > d_budget(=12 ms)·0.9: a* ← LastSafeChunk.Replay()  // 超时回退
 9: 异步启动下一轮预取（A56.28a）；lbi_guard.audit(接受率 ∈ [30%,90%], P99, CV)
输出：a*、命中标志、路径延迟；不变式：任何路径 d_path ≤ 12 ms 或回退安全 chunk
```

### 算法 A57：WMPC.Optimize（世界模型预测控制，L2 路径内调用）

```
状态：CCWM θ_cwm（INT8 0.1B）、信任域 Δ_trust、代价权重 (λ_VLA, λ_c, λ_g, λ_p)、ρ̄
输入：obs 历史 s_{t-3:t}（obs_delta_indices 免费堆叠）、VLA 采样 μ_VLA/Σ_VLA、v_sem（MCR，弃权时置 1）
 1: 候选初始化：a^(j) ~ N(μ_VLA, Σ_VLA + Σ_expl)，j=1..16        // VLA 先验保泛化
 2: for iter in 1..2:                                            // CEM 2 迭代
 3:     for j: (Φ^{(j)}, F^{(j)}, y^{(j)}) ← CCWM.BatchRollout(s, a^(j)[0:T_opt], batch=16)
 4:     ρ_c^{(j)} ← max_{i<T_opt, x∉W_goal} Φ^{(j,i)}(x)
 5:     J^{(j)} ← Σ_i [λ_VLA(−log π(a_i^{(j)}|s_i)) + λ_c ρ_c^{(j)} + λ_g(1−v_sem)]
 6:          + λ_p‖Δ²a^{(j)}‖²  + 软惩罚 max(0, ρ_c^{(j)}−ρ̄)·M + max(0, ‖a^{(j)}−a_VLA‖−Δ_trust)·M
 7:     精英截断 Elite={J 最小 4 条}；μ ← mean(Elite), Σ ← cov(Elite)+Σ_min
 8: a* ← mean(Elite)；后 T_a−T_opt 步 ← a_VLA（分层 chunk 修正）
 9: wmpc_guard.verify(Δ_trust 违反率, ρ_c, CEM 收敛 ‖μ_new−μ_old‖)
10: 执行期 100 Hz：r_τ 确认（A51.8-9 继承）；事件率超阈 → Δ_trust ← 0.8·Δ_trust
输出：a*_{t:t+T_a}（含 pivot 7 维优化）、接触场/力/后果、信任域更新
```

### 算法 A55/A56/A57-guard（三枚现役新闸，ACI 同型模板复用）

```
wmpc_guard（在线，←cwm_guard 扩展更名）：CEM 收敛率（未收敛比例 ≤20%）、信任域违反率、
  rollout-现实差距（ρ_c 预测 vs 力矩残差确认事件的一致率 ≥0.6）、pivot 参与度
  （‖a_pivot‖ 分布漂移——下身是否被无谓驱动）、碰撞事件率-信任域联合标定。
lbi_guard（在线）：预取接受率 ∈ [30%, 90%]（过低=世界模型预测差，过高=校准形同虚设）、
  分级塔触发分布（L0 ≥60%、超时回退 ≤1%）、延迟 P99 ≤ 预算、CV ≤10%、块间空泡 ≤2 ms。
rtr_guard（在线）：OOD 率（未见指令占比，异常升高 → 路由表回退全默认）、路由-成功率
  相关性（exit 路线簇成功率不得低于 full 基线 −2 pp）、早退误差漂移（抽检 exit vs full
  输出差）。
离线（每日）：wmpc_guard 重标定 Δ_trust；lbi_guard 重标定 ε_acc 与分级阈值；rtr_guard 重聚类。
```

## 1. 集合与模型规格（第 20 轮增量）

**路线收敛规格（RTR）**：

| 项 | 规格 | 说明 |
|---|---|---|
| 任务簇 | 32 任务 → 6–8 簇（按接触丰富度/工作空间/双手度） | language 嵌入 k-means，人工复核边界 |
| 双深度 | 共享骨干 + exit_head（蒸馏，浅 2 层） | 单权重单模型，规则最鲁棒 |
| 路由三元组 | (ℓ, image_resize, T_opt) 每簇一组 | 查表 <0.1 ms，回合级缓存 |
| OOD 门控 | 语言嵌入最小簇距离 > τ_ood → full | 未见任务零风险 |

**延迟预算推理规格（LBI）**：

| 项 | 规格 | 说明 |
|---|---|---|
| 观测声明 | 2 高位 240×320 + 1 腕 128×128 + 状态最小集 | 3.7→0.51 MB/步（↓7×），部署前 BW 实测校验 |
| 预取 | CCWM rollout 预测 ŝ + exit 头 draft | 执行期空闲 GPU，零关键路径 |
| 校准头 | CalibNet 0.02B，输入 (draft, obs) 输出残差修正 | ≈1 ms；ε_acc 接受判据 |
| 分级塔 | L0 ≈5 ms / L1 ≈10 ms / L2 ≤12 ms / 超时安全重放 | P99 ≤12 ms、CV ≤10%、空泡 ≤2 ms |
| 编译 | 全链 TensorRT INT8 + CUDA Graph | 帧级抖动消除 |

**世界模型预测控制规格（WMPC）**：

| 项 | 规格 | 说明 |
|---|---|---|
| 决策变量 | 双臂 14 + 双 gripper 2 + **pivot 7** = 23 维/步 × T_a | pivot 首次入决策（被遗忘的自由度） |
| 求解器 | CEM pop=16、迭代 2、精英 4 | ≈2.4 ms（INT8 batch rollout） |
| 分层修正 | T_opt=4 步优化，后 T_a−4 步沿用 VLA | rollout 减半 |
| 信任域 | ‖a−a_VLA‖ ≤ Δ_trust（事件率在线标定） | 泛化下界 + 保守回退 |
| 训练数据 | 3 个官方仿真数据集任务级外推 + 真实残差自动标注 | 覆盖 3/32 → 全任务的 gap 由 wmpc_guard 监控 |

**接口工程规格更新（IE 扩展）**：T_a 定值流程（example_env 实测 → 命题 127 闭式 → clip[4,8] → metadata 定死）；恒定延迟令牌桶 + chunk 预取 + msgpack 批序列化继承 R19；每端口独立进程 + 独立 M_i（官方状态隔离原文）继承。

## 2. 符号表（第 20 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $B_{obs}$ | 每步观测传输字节数 | ≈0.51 MB（最小声明） |
| $d_{path}$ | 分级塔实际路径延迟 | ≤12 ms |
| $\epsilon_{acc}$ | 预取接受判据阈值（嵌入空间） | 在线标定 |
| $\ell \in \{exit, full\}$ | 路由深度 | — |
| $g$ | 任务簇 id | 6–8 簇 |
| $\tau_{ood}$ | 语言嵌入 OOD 门限 | 在线标定 |
| $T_{opt}$ | WMPC 优化步数（分层修正） | 4 |
| $\Delta_{trust}$ | 信任域半径（事件率标定） | 在线收缩 |
| $\mu_{VLA}, \Sigma_{VLA}$ | VLA 采样先验分布 | CEM 初始化 |
| $a^*_{t:t+T_a}$ | WMPC 优化 chunk（含 pivot） | $\mathcal{A}^{T_a}$，23 维/步 |
| $\mathrm{hit}$ | 预取接受率 | [30%, 90%] |
| $d_{void}$ | 块间空泡 | ≤2 ms |
| $\mathrm{trip}_{wmpc}, \mathrm{trip}_{lbi}, \mathrm{trip}_{rtr}$ | 新闸熔断 | {0,1} |

## 3. 复杂度分析（延迟预算表，口径 P99/CV/空泡三指标）

| 模块 | 关键路径延迟 | 说明 |
|---|---|---|
| 观测传输 d_net | ≈4 ms（0.51 MB @ 实测 BW，部署前校验） | 最小声明，最大单项 |
| L0 预取校准 | +1 ms → **路径 ≈5 ms** | 预取生成在执行期空闲 GPU |
| L1 早退 | +6 ms → 路径 ≈10 ms | easy 步 |
| L2 全量+WMPC | +7 ms（VLA 裁剪 4.6 + CEM 2.4）→ 路径 ≤12 ms | hard 步，T_opt=4 |
| 力矩残差确认 | ≈0.02 ms @100 Hz | 继承 A51 |
| OSE 检索 / MCR 旁路 | 0.4 ms / 关键路径外 0.3 ms 均摊 | 继承 R19 |
| L2 学术支线 | 移出关键路径（后台 0.1 Hz） | 释放 ≈1.5 ms |
| **块间空泡 d_void** | **预取命中 ≈0；未命中 ≤2 ms** | T_a^* = √(d_void/(λ_c σ_ol²)) |
| **主栈参数** | ≈1.64B（VLA 1.5 + CCWM 0.1 + Calib/检索头 0.04）+ 外挂冻结 7B | L2 支线参数保留不占路径 |

## 4. 正确性论证（命题 127–131）

**命题 127（T_a 的最优闭式）**：设接触事件到达率 λ_c、块内开环漂移方差 σ_ol²、块间空泡 d_void，单块期望损失 L(T_a) = λ_c(T_a−1)σ_ol² + d_void/T_a。dL/dT_a = λ_c σ_ol² − d_void/T_a² = 0 ⟹ **T_a^* = √(d_void/(λ_c σ_ol²))**；L 凸，闭式最优。预取使 d_void→0 ⟹ T_a^* 随之下降 ⟹ 重规划频率上升——**低延迟推理是 MPC 滚动频率的使能器，两灵感词在此合流**。校准误差 ε 下次优性 ≤ 2√(d_void λ_c)·ε。

**命题 128（预取-校准的接受界）**：设校准算子满足压缩性 ‖calib(â) − a†‖ ≤ κ‖ŝ − s‖（κ<1，a† 为真值最优），预测误差 ‖ŝ−s‖ ≤ ε_m 以概率 1−δ，则预取路径性能损失 ≤ κε_m，且关键路径延迟 = d_net + d_calib ≪ d_full。接受判据 ε_acc 下拒绝率 = P(‖ŝ−s‖ > ε_acc)，回退路径保底 L1/L2 ⟹ **总体性能 ≥ min(L1, L2) 基线 − κε_m，延迟均值严格下降**（anytime 单调性）。

**命题 129（早退路由的风险界）**：门控 g(s) 错误率 ≤ η、早退头与全模型输出差 ≤ ε_exit（以概率 1−δ），则早退策略期望损失 ≤ η·ε_exit + 基线，延迟节省 = (1−E[g])·Δd。OOD 门控（命题 2.3）保证未见簇强制 full ⟹ **损失界只在分布内生效，分布外零损失**；rtr_guard 的「路由-成功率相关性 ≥ −2 pp」约束给出经验下界。

**命题 130（WMPC 信任域的改进界）**：TD-MPC 式论证：模型误差 ε_m 下，滚动时域 T_opt 的值损失 ≤ 2T_opt·ε_m·γ^{T_opt} 修正项；信任域 ‖a−a_VLA‖ ≤ Δ_trust 使一阶改进条件在 VLA 局部最优域内成立：J(a*) ≤ J(a_VLA) − c‖∇J(a_VLA)‖Δ_trust + λ·ε_m·T_opt（c>0）。**VLA 先验给下界、模型误差给上界、事件率标定闭环收敛 Δ_trust**——若标定收敛失败，wmpc_guard 触发否决式回退，性能退化为 C51 等价（下界不倒退）。

**命题 131（三十三闸正交单调性，更新）**：U_exec = ∩_{i=1}^{33} U_{guard_i}。R20：wmpc_guard（CEM 收敛/信任域/rollout-现实差/pivot）、lbi_guard（接受率窗口/塔分布/P99-CV-空泡）、rtr_guard（OOD/相关性/漂移）；降级路径 wmpc→否决式、lbi→跳预取、rtr→全深度，均单调收缩 U_exec。**三十三闸正交单调，降级路径完备；WMPC 失效退化为 C51、LBI 失效退化为现栈、路由失效退化为全深度——三层均有「不倒退」下界。**

## 5. 实验设计

**平台**：继承 R19 全部 + 本地链路带宽标定台（BW 实测 → d_net 闭式）、example_env 复刻 evaluator 节拍测块间空泡、分级塔计时器、CEM batch rollout 基准（INT8 16×4）。

**任务**：
- T1–T49 继承；
- T50（WMPC）：CEM vs C51 否决式 A/B、信任域-碰撞事件率标定曲线、T_opt ∈ {2,4,6} 扫描、pivot 消融（OrganizeBookshelf/StoreCups/HangCup 大工作空间子集 vs 其余）、rollout-现实差距（ρ_c vs 残差确认一致率）；
- T51（LBI）：观测声明矩阵 {原生, 240×320+128, 最小集} × {全键, 最小键}、预取接受率-校准残差曲线、分级塔触发分布、延迟 P50/P99/CV 与块间空泡（§6 复刻指标）、TensorRT INT8 前后精度 KL 审计；
- T52（RTR）：6–8 簇路由 vs 全 full 基线、OOD 门控召回（未见指令注入）、早退-全模型输出差漂移、exit 簇成功率不低于 full −2 pp 验证。

**规模曲线**：CEM pop ∈ {8,16,32}、迭代 ∈ {1,2,3}、Δ_trust ∈ {0.05,0.1,0.2,0.4}、ε_acc 分位 {50,75,90}、T_a ∈ {4,6,8}、簇数 {4,6,8,12}。

**基线**：B0–B70 继承；B71 = B70 + 仅 LBI；B72 = B70 + LBI + WMPC；B73 = B70 + LBI + RTR；**B75 = R20 完整（B70 + RTR + LBI + WMPC + FRE-M）**。

**指标**：继承全部 + 新增：**块间空泡 (ms)、延迟 P99 与 CV (%)、预取接受率 (%)、信任域-事件率标定收敛轮数、WMPC 碰撞致败占比再降 (pp)、exit 路线簇成功率差 (pp)、pivot 参与任务子集 SR 增益 (pp)**。

**消融**：C55（去路由/去 OOD 门/去在线微调）、C56（去预取/去校准/去早退/去最小声明）、C57（去 CEM 用否决式/去信任域/去 pivot/去分层修正）、FRE-M（argmax 退回固定点）逐项关闭。

**预注册假设（R20 新增）**：
- H23：T51 下 B75 块间空泡中位 ≤1 ms、P99 ≤12 ms、CV ≤10%；预取接受率 ∈ [30%, 90%] 且 L0 路径占比 ≥60%；
- H24：T50 下 B72 相对 B71 碰撞致败占比再降 ≥25%，信任域标定 ≤10 个 episode 收敛；pivot 消融在大工作空间子集 SR 增益 ≥ +3 pp；
- H25：T52 下 B73 exit 簇成功率差 ≥ −2 pp 且这些簇延迟均摊降 ≥30%；
- H26：T49 继承口径下 B75 总 SR 相对 B70 提升 ≥ +4 pp，且步骤分损失 ≤2%（命题 129 风险界内）。

## 6. 风险表（R20 新增项）

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| WMPC「自信地错」 | 仿真标签外推差 → rollout 系统性偏乐观 | rollout-现实一致率、碰撞事件率、信任域违反率 | 信任域事件率闭环 + 否决式回退（命题 130 下界）+ T_opt=4 短时域 |
| 信任域标定不收敛 | 事件稀疏（好成绩时）→ 样本不足 | 标定收敛轮数、事件数 | 标准仿真任务注入回收事件；收敛失败 → Δ_trust 冻结保守值 |
| 预取接受率崩 | 干扰物/未见物品使 ŝ 失真 | 接受率、校准残差、IRTD 干扰信号 | 干扰检测联动弃预取；分级塔 L1/L2 兜底 P99 |
| 观测带宽误估 | 实际链路 <100 Mbps → d_net 超预算 | BW 实测 vs 预设、d_net 分布 | 部署前标定台强制实测；再降分辨率至 128×128（高位）/裁腕部一路 |
| T_a 重协商不可用 | metadata 握手定死 → 自适应 T_a 失效 | 规则复核记录 | 保守固定 T_a + 块内安全填充（R19 设计继承）；命题 127 用于握手前定值 |
| 早退误路由 | 未见任务嵌入落在已知簇附近 | OOD 率、路由-成功率相关性 | τ_ood 门控强制 full；在线微调只升快路线须双证据（mem_hit ∧ v̄） |
| CEM 与 OSE/MCR 项冲突 | v_sem 弃权值/记忆分波动使 J 抖动 | J 方差、chunk 切换频率 | 弃权置中性值；J 项权重在线退火；chunk 切换滞回 |
| 榜单基线未知（持续） | 榜单仍 Coming Soon | 官网轮询 | 目标锚定内部 B75；公布后 48h 重标定 H23–H26 |

## 7. 当前最大风险

**WMPC 的信任域-事件率标定是「鸡生蛋」问题：碰撞事件稀疏时（恰恰是策略表现好的时候）标定样本不足，Δ_trust 只能在安全与退化之间徘徊；若标定不收敛，CEM 的 2.4 ms 纯属浪费，方案应整体退回否决式 C51——因此 T50 的第一优先不是「WMPC 赢多少」，而是「标定曲线能否在 ≤10 个 episode 内收敛」，这一条决定 C57 是升级还是负资产。**

---

## 附：创新点清单（第 20 轮迭代版：深化 + 修剪）

| 编号 | 名称 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|---|
| C55 | RTR 路线收敛与早退深度路由 | 榜单未公布需对冲；L2 让出的算力需分配器 | 双模型对冲 → 单权重早退深度路由（规则最鲁棒） | 高（early-exit 标准件） | 零额外数据，蒸馏 8×A100 | 聚类→蒸馏→路由表→A/B | 未见任务误路由 | **本轮落地（A55）** |
| C56 | LBI 延迟预算推理 | §6 延迟被记录；块间停顿吃连续接触成功率；观测带宽是可行性项 | 令牌桶只稳不出 → 投机预取把生成移出关键路径 | 高（投机采样同构） | 执行期空闲 GPU，BW 标定台 | 带宽实测→最小声明→预取 A/B→早退→全链编译 | 接受率崩（塔兜底） | **本轮落地（A56）** |
| C57 | WMPC 世界模型预测控制 | 块内开环 + 六成接触丰富 + pivot 被遗忘 | C51 判别式否决 → 生成式 CEM + 滚动回灌 + pivot 入决策 | 中高（CCWM 复用，仿真仅 3/32 须外推） | 复用 C51 管线 + 仿真集群 | 标签外推→CEM 集成→T_opt 扫描→pivot 消融 | rollout-现实差（信任域兜底） | **本轮落地（A57，吸收 C51）** |
| C54 | FRE-M 前瞻-反思-进化闭环 | 闭环调度逻辑不变，求解器升级 | 固定点 argmax → MPC 求解 | 高（复用） | 复用 | 联调 | 权重互锁 | **升级保留（并入 A57 主循环）** |
| C51 | CCWM 碰撞接触前瞻 | — | — | — | — | — | — | **并入 C57（代价模型 + 残差确认器）** |
| C52/C53/C47 | OSE/MCR/IE-SI | R19 时间闭环 | — | 高 | 复用 | — | 规则合法性（OSE 测试间模式） | 保留（L1 主线） |
| R13–R17 支线 | UATP/MDHRIQE/UDPO 等 | 学术价值 | — | — | — | — | — | **降为 L2 后台/离线插件（移出关键路径）** |
| C48/C50 | 多机器人协同 | — | 与单机单端口冲突 | — | — | — | — | 赛后冰柜（维持） |
| C1–C42 | 历代栈 | — | — | — | — | — | — | 保留（L0/L1/L2 归位） |
<!-- ARTIFACT:END -->