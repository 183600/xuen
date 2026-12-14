# 想法区 · U21（灵感词：激光雷达 / 鲁棒性 / 竞品分析）

> 灵感驱动研究循环 · U21（2026-12-14）
>
> **直觉驱动**：拿一台手持激光雷达在桌面上扫一圈，你会得到什么？不是「更清晰的图像」，而是**可度量的表面**：到桌面的距离、插口的朝向、杯沿的法线、网线插头与网口之间的毫米级相对位姿。本轮的问题是：**为什么机器人策略不能像激光雷达那样「看表面而不是看像素」？** 因为本赛事的提交接口里根本没有深度、没有 LiDAR——只有 4 路 RGB（两路头部高位、两路腕部）和双臂/夹爪/下身本体状态。于是第一个张力立刻出现：**我们最需要的那份几何，恰好是评测时拿不到的**。
>
> 而「鲁棒性」这个词在本赛事里有一个非常具体的、不浪漫的含义：**人会在你做事的时候推你的物体、拔掉你的插头、翻开你叠好的毛巾**。32 个任务里 30 个显式写明了人为干扰方式（如 `plug_charger`：抓插头前移动、把插头拔起；`unlock`：中途把锁拿走；`fold_towel`：把叠完的毛巾翻开；`zip_up`：拉上拉链之后拉开）。这不是「噪声鲁棒性」，而是**任务状态被语义性地回滚**。一个只会顺着时间轴往前走的策略，在这种世界里必然失分：它刚获得的「抓住网线」这 30 分，可能在人把网线移开后已经不再成立。
>
> 第三个灵感词是**竞品分析**：头部方案已经在做的事情非常集中——大模型 + 长动作块 + 深度 token + 世界模型 + 相对 EEF（见产物区竞品矩阵，全部可核验）。它们都**更长、更大、更慢**。而本赛事的 episode 时长实测只有 6.2–37.6 秒（数据集中位 16.3 秒），官方 README 第 6 节又明说「每步响应时延及其波动、返回动作的统计规律性」会被采集并可能与成绩一并展示。**在这个预算下，「更聪明的几何 + 更短的闭环」比「更大的 VLA」更可能是突破口。**

---

## 0. 本轮新证据（全部来自 2026-12-14 当日实抓，链接见产物区来源表）

1. **提交端没有几何传感器**：官方 README.zh.md 观测目录只有 `cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist` 四路 RGB（480×640×3）、双臂 7 维、末端在 base 系 6 维、夹爪 1 维、下身 15 维、语言；动作侧含 `action.pivot`（7 维，含 vx/vy/angle_z/height）与 `action.left_gripper/right_gripper`。**没有深度、没有 LiDAR**——但**有底盘/腰部 pivot 指令**，这意味着「主动扫视」在接口层是允许的。
2. **训练数据里有几何的种子**：HF collection `unitreerobotics/unibot-v1-challenge-dataset` 的 32 个数据集，数据卡明确写 `head_stereo_left / head_stereo_right = Head stereo cameras (rectified)`，并且每帧记录 `state_d435`（D435 深度相机 6 维位姿）与 `state_torso`、`*_ee_pose_gripper_base`。全量统计：**33,276 episodes / 18,282,246 frames / 169.3 小时 @30fps**（与官网「32,000 episodes / 169 小时」吻合）。
3. **鲁棒性的真实形态**：32 个任务中 **30 个**带 `human_1_note` / `human_4_note`（人为干扰），**23 个**带 `unseen_object_3`（未见物体）。干扰语义分两类：**位姿扰动**（向左/右/上/前移动物体，多数任务）与**状态反转**（拔插头、拧回盖子、拉开拉链、拿走锁、翻开叠好的毛巾、拿走盖子、拿走已放好的第二个物体——`plug_charger / unlock / open_pill_bottle / zip_up / fold_towel / pack_iphone / store_earphones`）。
4. **计分是分步的**：每任务 2–5 个计分步骤、共 32×100=3200 分；每任务权重分布上，**最后一步平均独占 39.8%** 的分数（`plug_in_ethernet` 40%、`unlock` 40%、`open_pill_bottle` 50%、`zip_up` 50%、`syring_water` 50%）。因此「先拿 30 分的抓取分、再赌 40 分的插入分」是天然可分的收益结构。
5. **时间预算是硬的**：按数据集帧数/帧率，episode 时长 6.2s（`HangCup`）到 37.6s（`ToolboxStorage`），中位 16.3s。竞品公开延迟：DreamZero 14B 在 GB200 ≈0.6s、H100 ≈3s（DiT caching）；Spirit-v1.5 默认动作块 60 步（@30fps 即 2s 开环）。**在 6–38s 的 episode 里，一次 3s 推理就是 8%–50% 的时间预算；一个 60 步动作块就是 5%–32% 的 episode 被开环执行。**
6. **榜单是官方 teaser，不是实测**：`leaderboard.html` 源码注释原文「The real, **randomly-generated** leaderboard is rendered here purely to sit (blurred) behind the '排行榜即将公开' overlay」，页面覆盖 "Coming Soon" 遮罩；`leaderboard_data.json` 头部为 `"generated_from": "gen_leaderboard.py"`。8 个模型 teaser 值：MolmoAct2 29.7/39.0 → WALL-OSS-0.5 28.5/38.9 → DreamZero 27.9/37.9 → Spirit-v1.5 25.9/34.4 → DM0 23.5/31.7 → PI-0.5 22.8/30.6 → GigaBrain-0 22.6/29.5 → GR00T N1.5 20.5/28.1（avg_success / avg_step_score）。**用它做绝对水平推断是错的，但用它做「头部都卡在 20–30% 成功率」这一量级判断是合理的。**
7. **teaser 暴露的意外事实**：按官方难度标签分组，8 模型平均成功率 **容易 26.05 / 中等 24.67 / 困难 24.61**——几乎不区分；带人为干扰的任务（25.23）与不带的两项（24.32）也无区分；`unseen_object_3` 有无同样无区分（25.21 vs 25.07）。**结论：真正的瓶颈不是官方标注的「任务难度」，而更可能是（a）精细接触与对齐、（b）被打断后的状态恢复、（c）长时序信用分配这三类共性失败模式**——这恰好是几何 + 验证 + 步态重入能切的口子。（该统计基于随机生成的 teaser 数据，只能作为方向性线索，不能当作结论证据。）

---

## 1. 问题归纳（在 U20 之上新增 / 改写）

1. **无几何**：策略只能从像素猜 3D，插网线、开锁、拔药瓶盖这类毫米级任务在 20% 成功率附近徘徊（teaser 中最低两项恰是 `plug_in_ethernet` 17.7 与 `unlock` 20.1）。
2. **干扰不可见**：人为把物体移走后，策略在陈旧动作块里继续「自信地」完成一个已经不成立的动作，且没有任何机制发现它。
3. **信用不回滚**：已得的分步分数在物体被移走后是否仍然有效，策略无从判断；U20 的 $\rho_{net}$ 门控只判「组合是否危险」，不判「已完成的事是否被撤销」。
4. **预算被大模型吃掉**：DreamZero/Spirit/MolmoAct2 这类方案的延迟量级与 6–38s 的 episode 不匹配；时延抖动与动作统计规律性还被官方明确采集。
5. **（继承 U20）跨物体泛化**：新物体首试成功率低、逐物体全量微调慢、旧技能遗忘。

---

## 2. 解法构想

- **激光雷达元素**：不追求部署期拿到 LiDAR，而是**把「有 LiDAR 时的世界」搬到训练期**——用数据集的 rectified stereo + `state_d435` 位姿离线重建**度量深度/基坐标系点云**，当作特权教师；部署期用 RGB 学生网络预测同样的几何量（几何 token），把 LiDAR 的「表面观」蒸馏进没有 LiDAR 的身体。同时用 `action.pivot` 做**主动扫视**（像雷达转一圈消歧），只在几何置信度低时触发。
- **鲁棒性元素**：把鲁棒性从「输入增强」升级为**任务状态的重验证与重入**：识别当前处于哪个计分步骤 → 每个步骤完成后主动**验证**该步骤是否仍然成立 → 若被人为撤销则**回退重做**该步骤（而不是继续往下走），同时保留已得分数（分步计分天然支持这种「局部重试」）。
- **接触元素**：接触相（approach / pre-contact / contact / align / insert / release / verify）+ 对准残差（插入轴与目标孔轴夹角、轴向距离、法线一致性）作为**显式中间变量**，把「插入」这类任务从「生成动作」改写为「减小一个可测几何残差」。
- **竞品分析元素**：不与头部比「谁更大」，而比「谁更适合 16s 的 episode + 30Hz 接口 + N 端口并发」。据此选型：相对 EEF 增量控制（GR00T N1.7 路线，兼顾动作统计规律性）、小动作块 + 几何校验、按接触相自适应 chunk、确定性服务调度。
- **对 U20 的继承与修剪**：保留 U20 的 **SkillBank-LoRA 资产**（低秩技能增量作技能库、凸组合、信任分、回放抗遗忘、SVD 合并），但把「技能」重新定义为**恢复技能**（regrasp / re-approach / re-align / re-insert / re-release），并让 U20 的 $\rho_{net}$ 门控升级为 $\rho_{net}^{+}=$（检索不确定性 + 库覆盖缺口 + 组合幅度 + **几何置信度缺口 + 状态回滚概率**）。修剪 U20 中与本轮目标弱相关的部分（纯属性凸包检索的精细度、库规模的极端假设），把算力预算让给几何与验证链路。

---

## 3. 形式化定义

**定义 1（特权几何教师）**：数据集每帧提供 rectified 立体对 $(I_L, I_R)$、D435 位姿 $T_{d435}(t)\in SE(3)$、躯干/末端位姿。离线用视差 $d(u)$ 与基线 $B$（标定得到，单一未知标量）恢复深度 $Z=fB/d$，再经外参链变换到 base 系：
$$\mathcal{P}_t=\{(X,Y,Z)\in\mathbb{R}^3\}_{\text{stereo}\cup\text{d435}},\qquad Z(u)=\frac{fB}{d(u)},\quad p^{base}=T_{base\leftarrow torso}(t)\,T_{torso\leftarrow d435}\,p^{d435}$$
教师输出：目标物体点云、接触面法线 $\hat n$、孔/槽轴向 $\hat u$、末端-目标相对位姿 $\Delta T_{ee\leftarrow obj}$。

**定义 2（几何学生与几何 token）**：部署期只有 RGB。学生网络 $f_\theta: (I^{head}, I^{wrist}, q_t) \mapsto \hat d$（度量深度/位姿残差），蒸馏损失 $\mathcal{L}_{distill}=\|\hat d-d_T\|_1+\lambda_{n}\|\hat n-n_T\|+\lambda_{p}\|\log \Delta\hat T-\log \Delta T_T\|$。几何 token
$$g_t=\big(\hat p^{ee}_{obj},\ \hat n,\ \hat u,\ \sigma_{geo},\ \rho_{align}\big),\qquad \rho_{align}=\arccos(\hat u_{ee}^{\top}\hat u_{obj})+\lambda_d\|\Delta \hat p_{axial}\|$$
$\sigma_{geo}$ 为几何置信度（由多视角一致性/光度重建残差给出）。

**定义 3（接触相与置信滞后）**：接触相 $c_t\in\{\text{app},\text{pre},\text{con},\text{align},\text{ins},\text{rel},\text{ver}\}$ 由腕部图像 + 夹爪开度 + $\rho_{align}$ 联合估计，并施加滞后（迟滞带 $\pm\delta$）避免抖动误判。

**定义 4（信用感知步态重入）**：每个任务的计分步骤集合 $\mathcal{S}=\{s_1,\dots,s_m\}$（官方 `scoring_points` 给出，权重 $w_i$）。维护步态状态 $\zeta=(\hat i, \mathbf{b})$，$\hat i$ 为当前步骤索引，$\mathbf{b}\in\{0,1\}^m$ 为各步「当前是否成立」向量。验证算子
$$\mathcal{V}(s_i,o_t,g_t)\in\{\text{held},\ \text{undone},\ \text{unknown}\}$$
当 $\mathcal{V}(s_i)=\text{undone}$ 时执行**重入**：回退到 $s_i$ 的前置技能（regrasp/re-approach/re-align），而不是继续 $s_{i+1}$。

**定义 5（陈旧度与自适应动作块）**：一次 `get_action` 的端到端时延 $L$，动作块长 $K$，控制周期 $\Delta=1/30$s，则执行第 $j$ 步时其观测年龄为
$$\lambda_j = L + (j-1)\Delta,\qquad \bar\lambda(K)=\frac1K\sum_{j=1}^{K}\lambda_j = L + \frac{K-1}{2}\Delta$$
接触相用小块（$K_{con}=4$）、自由空间相用大块（$K_{free}=16$），以压低 $\bar\lambda$。

**定义 6（恢复技能库 = U20 的实例化）**：技能条目 $m_k=(\phi_k,\delta_k,\mathcal{E}_k,\omega_k,\gamma_k,\tau_k)$，其中 $\delta_k=B_kA_k$ 为底座策略上的低秩增量（U20 定义 1 原样保留），$\tau_k\in\{\text{regrasp},\text{re-approach},\text{re-align},\text{re-insert},\text{re-release}\}$ 为**恢复原语类型**，$\phi_k$ 由「几何摘要」（物体尺度/轴向/接触面法线统计）+ 外观嵌入拼成。检索用几何摘要 + 信任分 $\omega_k$ 凸组合，与 U20 I46/I47 一致。

**定义 7（时延合规契约）**：端口 $p$ 的每步时延须满足 $\mathrm{Lat}_{p}(t)\le L_{max}$ 且抖动 $\mathrm{Jit}_{p}=\mathrm{p99}-\mathrm{p50}\le J_{max}$；动作统计量（相邻步位移分布、异常值率）须在训练分布的 $k\sigma$ 内。契约直接对应官方 README 第 6 节「响应时延及其波动 + 返回动作的统计规律性」。

---

## 4. 关键推导（为什么「验证 + 重入 + 小块」能得分）

**假设 A（干扰到达）**：每个任务的人为干扰近似 Poisson，速率 $\lambda_h$（任务相关；30/32 任务存在）；干扰使相关物体位移至少 $\Delta_{min}$（元），使该物体上的后续动作失效。
**假设 B（陈旧失效）**：若一次动作块内发生干扰且未被观测到，则该块内针对该物体的动作以概率 1 失效；若被新观测发现（检测时延 $\tau_d$），则可恢复。

**命题（无重入基线的陈旧损失）**：单次动作块内「至少一次干扰发生且未被发现」的概率
$$P_{stale}(K)=1-e^{-\lambda_h K\Delta}\approx \lambda_h K\Delta\quad(K\Delta\ll1)$$
期望每次动作块的净失效概率 $\approx P_{stale}(K)$；接触相动作块数 $N_{con}$ 期望失效次数 $\approx \lambda_h K\Delta\,N_{con}$。

**命题（重入的信用增益）**：设步骤 $i$ 的权重 $w_i$，在完成后被撤销的概率 $\mu_i$，验证检出率 $\pi_v$，重做成功率 $\pi_r$，则该步**最终保留**权重的概率
$$\Pr[\text{credited}]=\pi_v\pi_r+(1-\pi_v\pi_r)\cdot\Pr[\text{撤销不影响既有信用}]$$
在保守假设「撤销即失分」下 $\Pr[\text{credited}]=\pi_v\pi_r$，故任务期望分数
$$\mathbb{E}[\text{score}]=\sum_i w_i\,\pi_v\pi_r\,\big(1-(1-\pi_0)^m\big)$$
其中 $\pi_0$ 为单次尝试成功率。与无重入的 $\sum_i w_i\pi_0$ 相比，增益 $\propto \pi_v\pi_r$。**因末步权重平均 39.8%、且回滚最常发生在刚完成的步上，重入的边际收益集中在末步——而末步恰恰是插网线/开锁/盖盖子这类最依赖几何的步骤。**

**推论（自适应块长的最优解）**：接触相每步的价值 $v$ 随陈旧度下降（近似 $v(\bar\lambda)\approx v_0 e^{-\kappa\bar\lambda}$），而块长增大减少推理次数（节省时间）。在接触相取小 $K$、自由空间相取大 $K$，是一阶最优化的直接结论。

---

## 5. 算法框架（部署期闭环）

1. 观测 $o_t$ → 几何学生 $f_\theta$ 输出 $g_t$（目标相对位姿、法线/轴向、置信度 $\sigma_{geo}$）
2. 接触相估计 $c_t$（带迟滞）；步态状态 $\zeta=(\hat i,\mathbf{b})$ 由 $\mathcal{V}$ 更新
3. 若 $\sigma_{geo}<\tau_{geo}$ 或 $\mathcal{V}=\text{unknown}$ → 触发**主动扫视**（pivot/头部小幅转动 1–2 帧）重估几何
4. 若 $\mathcal{V}(s_{\hat i})=\text{undone}$ → 检索恢复技能（U20 I46/I47）→ 重入 $s_{\hat i}$
5. 动作生成：基座 VLA（相对 EEF 增量）条件于 $(I, g_t, c_t, \zeta)$；块长 $K(c_t)$ 自适应
6. 执行动作块；块间做一次**强制重观测 + 验证**（关键：不让陈旧块跨越可能的干扰）
7. 成败/验证结果 → 信任分 $\omega$ 更新；失败样本 → 定秩 → 训练新的恢复技能增量 $\delta_{new}$ → 入库（U20 I48/I49）

---

## 6. 风险

1. **几何幻觉**：学生在无深度监督的新场景下把纹理当成几何，输出高置信但错误的对准残差 → 比「没有几何」更危险。缓解：几何置信度必须与「光度/多视角一致性」绑定；残差只用于**门控与拒绝**，不直接替代策略的精细动作。
2. **重入震荡**：误判「undone」导致来回重做，时间预算耗尽。缓解：每步重入次数上限 + 置信迟滞 + 未决状态一律判 unknown（不判 undone）。
3. **教师几何本身有偏**：立体视差在弱纹理/反光表面失效（网线、插头金属面、玻璃），会污染蒸馏标签。缓解：掩膜掉低置信像素、跨任务一致性检查、必要时用 D435 补（若可得）。
4. **时延回退**：几何学生 + 验证链路会拉长 $L$；若 $L>L_{max}$ 则整个合规契约失效。缓解：几何学生量化 + 只在关键相启用（相门控），并把 $L$ 作为硬预算反推模型规模。
5. **teaser 数据误导**：所有基于 `leaderboard_data.json` 的相对结论都建立在随机生成数据上（官方自己标注）。缓解：所有竞品数值标注来源与性质，实验以自建真机/仿真评测为准。
