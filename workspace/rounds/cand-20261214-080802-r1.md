# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- IDEA:START -->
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
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v21 · GEOM-CONTACT-VERIFICATION-STACK（创新点清单 v1）

> 本轮主题：**激光雷达（特权几何） / 鲁棒性（干扰恢复） / 竞品分析（时延与验证）**
> 检索日期：2026-12-14　|　上轮：v20 · LORA-CONTINUAL-ARCH（SkillBank-LoRA，I46–I50 / E54–E61）

---

## 0. 总体方案与上轮取舍

### 0.1 一句话方案

**用数据集的 rectified stereo + D435 位姿在训练期造一个「度量几何教师」，蒸馏成部署期 RGB-only 的几何 token；用接触相 + 对准残差把「插入类」任务改写成「减小可测残差」；用信用感知步态重验证/重入把「人为把物体移走」从不可挽回的失败变成局部重试；最后用确定性、时延受控的 N 端口服务满足官方对交互质量的要求。**

### 0.2 系统架构

```
                         ┌──────────── 训练期（特权信息，不进评测端）────────────┐
  rectified stereo ──┐   │  stereo→depth 教师  ──┐
  state_d435 外参 ───┼──▶│  Z=fB/d + 外参链     │──▶ base 系点云/法线/轴向
  state_torso/ee ───┘   │  (B 由立体一致性标定) │    └──▶ 蒸馏标签 (d,n,ΔT)
                         └───────────────────────┼────────────────────────────┘
                                                 ▼
┌──────────────── 部署期（只有 4 路 RGB + 本体 + 语言）────────────────┐
│ 几何学生 fθ ──▶ g_t = (êe→obj, n̂, û, σ_geo, ρ_align)                │
│                     │                    │                            │
│                     ▼                    ▼                            │
│ 接触相 c_t ──▶ 步态状态机 ζ=(î,b) ──▶ 验证算子 V(s_i)               │
│   (迟滞)          ▲  │(undone)          │ (held/undone/unknown)      │
│                   │  ▼                                              │
│            恢复技能库(U20 LoRA)  ◀── 主动扫视(pivot, σ_geo 低时)      │
│                   │                                                │
│                   ▼                                                │
│   基座策略(相对 EEF) ←── (I, g_t, c_t, ζ) ──▶ 动作块 K(c_t) 自适应   │
│                   │                                                │
│                   ▼  每块后强制重观测 + 验证                        │
│            N 端口确定性服务（时延/抖动/动作统计契约）                 │
└──────────────────────────────────────────────────────────────────────┘
```

### 0.3 对 U20（SkillBank-LoRA）的继承与修剪

| U20 资产 | 本轮决定 | 理由 |
|---|---|---|
| 低秩技能增量 $\delta_k=B_kA_k$、底座冻结 | **保留** | 仍是把「恢复行为」存成可组合增量的最省算力载体（openpi 亦提供 LoRA 路径：22.5GB / RTX 4090，可核验） |
| 凸组合检索 I46/I47 + 信任分 $\omega_k$ + 回放抗遗忘 I48 + SVD 合并 I49 | **保留并收窄** | 技能类型从「任意物体技能」收窄为**五种恢复原语**（regrasp / re-approach / re-align / re-insert / re-release），库规模与检索精度问题大幅缓解 |
| OOD 门控 $\rho_{net}$（I50） | **升级** | $\rho_{net}^{+}=$ 检索不确定性 + 库覆盖缺口 + 组合幅度 + **几何置信度缺口 $(1-\sigma_{geo})$ + 状态回滚概率 $P_{undo}$** |
| 泛化界（凸包缺口 × 拟合误差） | **保留并替换一因子** | 跨物体泛化的瓶颈换成「几何不可观测性」：无度量几何时，属性嵌入再准也无法保证插入成功 |
| 纯属性嵌入检索的精细设计（点云特征编码器等） | **修剪（降级）** | 部署端无深度，点云特征不可得；改用「几何摘要统计 + 外观嵌入」的轻量组合 |
| 库规模 1000 物体的极端假设、E60 检索 p99 指标 | **修剪** | 本轮恢复原语库规模 ~50 量级即可 |

---

## 1. I51 Geo-Teacher→Geo-Student 特权几何蒸馏 ★ 新增（激光雷达落点）

**动机**：提交端**没有**深度/LiDAR（官方 README.zh.md 观测目录仅 4 路 RGB + 本体 + 语言），但数据集卡明确写 `head_stereo_left / head_stereo_right = Head stereo cameras (rectified)`，且每帧记录 `state_d435`（D435 深度相机 6 维位姿）、`state_torso`、`*_ee_pose_gripper_base`、`*_ee_pose_gripper_torso`。即：**训练期有「激光雷达级」的几何种子，部署期没有**。任何「插入/对准」类任务若只靠像素猜测，误差量级必然大于毫米级公差。

**与现有方案的差异**：
- MolmoAct2 已引入 **depth-token reasoning**（`allenai/MolmoAct2-Think`，含 depth annotation 脚本与 LIBERO depth+action 微调）——说明「深度有用」已被头部验证；但那是**通用深度 token 的推理**，不保证是度量、base 系、对准残差。
- 本方案的差异在于三点：① 度量性（经 `state_d435`/`state_torso` 外参链统一到 base 系）；② **任务可解释的中间量**（插入轴 $\hat u$、接触面法线 $\hat n$、轴向距离、对准残差 $\rho_{align}$）；③ **几何只用于门控与拒绝，不替代策略的精细动作**（避免几何幻觉直接注入动作）。
- WALL-OSS-0.5 与 DreamZero 的公开实现未定位（GitHub 仓库搜索无对应开源仓），其是否用几何**不可核验**。

**技术可行性**：
1. 立体基线 $B$ 与焦距 $f$ 未在数据卡给出，但二者只以乘积 $fB$ 出现——可由**立体一致性**自标定（在已知尺度物体或光度重建误差最小化处估计 $fB$），无需官方标定。
2. 立体深度在弱纹理/反光面（金属插头、玻璃药瓶、黑色网线）失效 → 用**置信度掩膜**剔除，不作为硬标签。
3. 学生只需预测「目标相对末端位姿 + 残差」这类**低维任务量**，比预测全图深度更容易、更省算力。

**所需资源**：
- 数据：HF collection `unitreerobotics/unibot-v1-challenge-dataset` 的 32 个数据集（33,276 episodes / 18.28M frames / 169.3h @30fps，4 路相机为 AV1 mp4、状态为 parquet）。需解算视频（AV1）+ parquet。
- 算力：教师为离线 CPU/GPU 视差 + 外参链（无学习成本）；学生为小 CNN/ViT 头（建议 ≤ 30M 参数，INT8 量化），单卡 A100/H100 训练 1–2 天量级。
- 接口：无需改动提交协议；几何 token 在策略内部消费。

**落地步骤**：
1. 下载 2 个代表任务（`plug_in_ethernet`、`unlock`）+ 4 个对照（`stack_cups`、`sort_fruit`），抽取 200 episodes 做立体标定与深度质量评估（可视 disparity 图、验证弱纹理区域失效模式）。
2. 实现外参链：`base ← torso ← d435` 与 `base ← ee`，用数据中的 `*_ee_pose_gripper_base` / `state_torso` 交叉校验单位与坐标系。
3. 生成蒸馏标签集：目标点云、接触面法线、轴向、末端-目标相对位姿；保存为轻量 parquet。
4. 训练学生（输入：头部+腕部 RGB 与本体状态；输出：$g_t$），损失 = 深度 L1 + 法线 + 位姿（对数 SE(3)）+ **置信度头**（预测几何是否可靠）。
5. 学生上线为「只读几何旁路」：输出 $g_t,\sigma_{geo}$ 供 I52/I53 消费，**不直接改写动作**（第一阶段）。

**风险**：教师几何偏差（反光/细长物体）→ 标签噪声；学生在新场景幻觉 → 用置信度门控隔离；立体在强运动模糊下失效 → 只用头部双目（相机在头部，相对稳定），腕部单目仅作辅助。

---

## 2. I52 Contact-Phase & Alignment-Residual 接触相与对准残差 ★ 新增

**动机**：teaser 数据里最低两项恰是精细接触任务（`plug_in_ethernet` 17.7、`unlock` 20.1），而 32 个任务中 8 个官方标「困难」却并未显著更难（见 §6 统计）。一个可解释的假设是：**头部方案缺的不是「更大脑」，而是「知道自己在接触的哪个阶段、还差多少毫米才能插进去」**。把接触过程显式化为相（phase）与残差（residual），使「插入」成为可测量的收敛过程，而非一次性的动作生成。

**形式化**：
- 接触相 $c_t\in\{\text{app},\text{pre},\text{con},\text{align},\text{ins},\text{rel},\text{ver}\}$，由腕部图像、夹爪开度、$\rho_{align}$ 联合分类；带迟滞带 $\pm\delta$ 防抖。
- 对准残差 $\rho_{align}=\arccos(\hat u_{ee}^{\top}\hat u_{obj})+\lambda_d|\Delta p_{axial}|$（插入轴夹角 + 轴向距离），只在 $\hat u_{obj}$ 有定义的任务族（插网线、插插头、开锁、药瓶、针筒）启用。
- 策略输入条件化：$a_{0:H}=\pi_\theta(I, q, g_t, c_t, \zeta)$；残差既作**输入特征**，也作**完成判据**（$\rho_{align}<\tau_{align}$ ⇒ 该步可被验证为 held）。

**与现有方案的差异**：GR00T N1.7 引入相对 EEF 动作空间（可核验），DreamZero 联合预测视频与动作（可核验），Spirit-v1.5 用 Qwen3-VL + DiT 头出 60 步块（可核验）——这些都是「更强的动作分布」，**没有把接触相与几何残差显式暴露为可判定的中间变量**。本点是「可判定性」创新，而非「更强」创新。

**技术可行性**：接触相标签可由教师离线生成（深度 + 夹爪开度 + 位姿变化率 → 相标注），用弱监督标签训分类器；也可先用规则（夹爪开度变化 + 末端速度骤降 → con/ins）作冷启动。

**所需资源**：数据同 I51；算力可忽略（分类头 + 残差回归头）；接口无改动。

**落地步骤**：（1）离线相标注器（教师几何 + 规则）；（2）相分类器 + 残差回归头，与 I51 学生联合训练（多任务共享 backbone）；（3）在 5 个接触任务上验证相标注一致性；（4）把残差接入完成判据 $\mathcal{V}$。

**风险**：相标签噪声；残差在非接触任务上无定义 → 用任务/相掩膜；残差被策略过度依赖 → 保持残差只作弱条件 + 门控。

---

## 3. I53 Credit-Aware Re-entrancy 信用感知步态重验证/重入 ★ 新增（鲁棒性落点）

**动机**：**30/32 个任务**带显式人为干扰（`human_1_note` / `human_4_note`），且干扰不止是位移，还包括**状态反转**：`plug_charger`（抓插头前移动、把插头拔起）、`unlock`（中途把锁拿走）、`open_pill_bottle`（拧开盖子后拧回去）、`zip_up`（拉上拉链后拉开）、`fold_towel`（把叠完的毛巾翻开）、`pack_iphone`（外壳盖移开）、`store_earphones`（第二个耳机被拿走）、`pack_bag`（书包被左移）。计分为**分步制**（每任务 2–5 步，共 3200 分），**末步平均占 39.8%**。因此「把已完成的事重做一遍」在语义上并不必然亏分——分步计分天然支持**局部重试**。

**与现有方案的差异**：图像级增广（khanhthanhdev 仓库 `src/unibot/data/augmentation.py`：亮度/对比度/gamma/模糊/噪声/裁剪/丢帧，确定性可复现，可核验）只能防「输入分布漂移」；本点防的是**任务状态被撤销**，且恢复的对象是「步骤语义」而非「像素统计」——公开竞品实现中未见等价机制。

**形式化**：
- 步态状态 $\zeta=(\hat i,\mathbf{b})$，$\mathbf{b}\in\{0,1\}^m$ 标记每步当前是否成立。
- 验证算子 $\mathcal{V}(s_i,o_t,g_t)\in\{\text{held},\text{undone},\text{unknown}\}$：
  - `held`：几何谓词满足（如「网线仍插在网口中」：末端-网口相对位姿 $\| \cdot \|< \tau$，且 $\hat u$ 对齐）；
  - `undone`：谓词明确被破坏（相对位姿突变 > $\Delta_{undo}$）；
  - `unknown`：证据不足 → **不判 undone**（防误触发震荡）。
- 重入策略：$\mathcal{V}(s_{\hat i})=\text{undone}$ ⇒ 从恢复技能库检索对应原语（regrasp/re-approach/re-align/re-insert）并执行，回到 $s_{\hat i}$；每步重入次数上限 $R_{max}=2$，超出则保守完成或放弃该步（避免时间预算耗尽）。
- 期望信用（想法区命题）：$\Pr[\text{credited}]=\pi_v\pi_r+(1-\pi_v\pi_r)\Pr[\text{撤销不影响既有信用}]$；保守取前者。

**技术可行性**：验证谓词可用几何 + 视觉二路（几何不可用时退化到视觉判别器）；30/32 任务有人为干扰意味着**评测中必然发生**，验证是刚需而非锦上添花。

**所需资源**：无需额外数据（干扰是评测期注入的）；需要在自建评测中复现 6 类干扰以标定 $\pi_v,\pi_r$（可用公开 fork 的仿真脚手架：khanhthanhdev `src/unibot/sim/{mujoco,isaac,proxy}.py`，可核验）。

**落地步骤**：（1）为 32 任务各写 1–2 条几何谓词（可由教师几何自动生成初值）；（2）自建干扰注入评测（位姿扰动 4 向 + 状态反转 6 类）；（3）标定 $\pi_v,\pi_r$ 与误触发率；（4）接入步态状态机，定义「块后强制重观测 + 验证」。

**风险**：误判 undone 导致震荡（用迟滞 + unknown + 次数上限）；验证谓词写错导致漏检（用双通道：几何 + 视觉）；重做耗尽时间预算（重入预算 = episode 时长的 25%）。

---

## 4. I54 Recovery-SkillBank 恢复技能库（U20 SkillBank-LoRA 的实例化）★ 改写

**动机**：重入需要「能把手重新放回正确位置」的行为，而这些行为天然按**原语**聚类（抓取 / 靠近 / 对准 / 插入 / 释放）。U20 的低秩增量库正好承载它们，且在 30Hz 闭环里 LoRA 增量推理开销极小。

**形式化**：技能条目 $m_k=(\phi_k,\delta_k,\mathcal{E}_k,\omega_k,\gamma_k,\tau_k)$，$\delta_k=B_kA_k$（U20 定义 1 原样），$\tau_k$ 为恢复原语类型，$\phi_k=(\text{几何摘要},\text{外观嵌入})$；检索 $s(\phi^*,\phi_j)=\cos(\phi^*,\phi_j)\omega_j$，权重 $\alpha=\text{softmax}(s/\tau_{ret})$，组合 $\delta^*=\sum_j\alpha_jB_jA_j$（秩 $\le Kr$，可单次合并，无额外推理开销）。
- 新原语的适配：对失败样本做**失败梯度 top-$r$ SVD** 定秩方向，训练 $L_{task}+\lambda_{rep}\mathbb{E}_{\mathcal{E}_{old}}\|\pi_{new}-\pi_{snap}\|^2+\lambda_{reg}\|\delta_{new}\|_F^2$（U20 定义 4 原样），底座与旧技能冻结。
- 组合门控：$\rho_{net}^{+}$ 含 $\|\delta^*\|_F/\rho_{max}$、$d_{hull}(\phi^*)$、$(1-\sigma_{geo})$、$P_{undo}$。

**与现有方案的差异**：头部方案用 LoRA/全量微调做**任务适配**（π0.5 提供 LoRA 与 knowledge insulation，DreamZero 提供 LoRA 与全量微调，均可核验），但 LoRA 的对象是「模型」，不是「可检索、可按几何相似度组合的恢复行为」。本点把 LoRA 增量变成**行为原语的记忆载体**，与 U20 的连续性体现在此。

**所需资源**：底座为自有微调策略（建议 ≤ 200M 参数的可微调 VLA 头）；训练算力：LoRA 微调（openpi 给出 22.5GB / RTX 4090 的量级参考，可核验）；技能库存储：50 个条目 × (A: r×k, B: d×r) ≈ 数 MB。

**落地步骤**：（1）先手工定义 5 个原语并用规则实现（regrasp/re-approach 纯几何脚本），建立「原语可用性」基线；（2）再训练 LoRA 增量替代规则；（3）标定 $\pi_r$ 与组合风险；（4）周期合并（U20 I49）。

**风险**：原语之间语义重叠导致组合有害 → 兼容性过滤（comp(m*,m_j)）；库增长 → SVD 合并；底座选择错误 → 几何 + 时延双向约束下的模型选型（见 §5）。

---

## 5. I55 Latency-Budget & Deterministic N-Port Runtime 时延预算与确定性服务 ★ 新增（竞品分析落点）

**动机（全部可核验）**：
- 官方 README 第 6 节原文：评测全程逐步调用，`get_action` 的**时延与内容均被记录**；组委会评估成绩可信度时可能综合「每步响应时延及其波动」与「返回动作的统计规律性」，且这些指标**可能与公布的成绩一同展示**。
- 官方要求暴露**与机器人数量 N 严格一致的连续端口**（8765 起），并要求处理并发与**状态隔离**（各端口 `reset`/历史状态不得串用）。
- 公开的延迟量级：DreamZero 14B **≈0.6s（GB200）/ ≈3s（H100，DiT caching）**；Spirit-v1.5 `USED_CHUNK_SIZE` 默认 **60**（@30fps = 2s 开环）。
- 本赛事实测 episode 时长 **6.2–37.6s（中位 16.4s）**：一次 3s 推理在 `hang_the_cup` 上占 **48.4%** 的 episode；一个 60 步动作块占 **32.3%**；而 4 步接触块只占 2.15%。

**形式化**：端口 $p$ 的时延契约 $\mathrm{Lat}_{p}(t)\le L_{max}$、抖动 $\mathrm{Jit}_{p}=\mathrm{p99}-\mathrm{p50}\le J_{max}$、动作异常值率 $\mathrm{Out}_{p}\le r_{max}$、相邻步位移分布落在训练分布 $k\sigma$ 内。块长选择规则 $K(c_t)$：接触相 $K=4$、过渡相 $K=8$、自由空间相 $K=16$（$K\le 60$，但接触相强制小）。动作表示采用**相对 EEF 增量**（GR00T N1.7 路线，可核验），相对量本身在统计上更规则（增量分布窄于绝对关节目标），天然有利于「统计规律性」。

**与现有方案的差异**：khanhthanhdev 的公开仓库已把工程做得很完整（`src/unibot/contracts.py` 契约校验、`preprocessing.py` 特征映射、`observability.py`/`telemetry.py` 可观测性、MuJoCo/Isaac 仿真、20+ pytest、docker compose + systemd 模板），但**未见针对官方第 6 节的时延/抖动/动作统计量化契约**；我们把「交互质量合规」当作一等公民写进验收指标。

**所需资源**：N 份端口实例或 1 份模型 + N 路分发（官方两种方式都许可）；建议「每端口独立进程 + 共享权重（显存复用）+ 固定调度」；时延监控：每步记录 `t_in/t_out`，输出 p50/p95/p99 与抖动直方图。

**落地步骤**：（1）搭 `run_server` 多端口模板 + 自研 `latency_guard`（硬超时、尾延迟、动作裁剪与异常值率）；（2）把动作裁剪/限速写入策略后处理（相对增量限幅）；（3）离线回放压测 30k 帧数据集测 p99；（4）按官方 example client 走一遍协议自检。

**风险**：多端口共享模型导致尾延迟 → 独立进程 + 预热 + 固定线程；限幅改变最优行为 → 只在超限时裁剪并记录。

---

## 6. I56 Benchmark-Diff Matrix 竞品对标与差异化定位 ★ 新增（方法论 + 可核验证据）

**动机**：本轮灵感词之一。头部方案的能力边界已可部分核验，盲目堆模型会撞上 16s episode 的时间墙与官方第 6 节的交互质量约束。对标的价值在于**把预算花在没人做的地方**。

**竞品矩阵（★＝官方页面明确标注随机生成，⚠＝仅名称/团队推断）**

| 方案 | 团队 | 可核验特征 | 公开延迟/块长 | 几何用法 | 本轮判断 |
|---|---|---|---|---|---|
| MolmoAct2 | DexHacker (AI2) | 离散自回归 VLA backbone + 连续动作专家；absolute joint-pose 控制；`MolmoAct2-Think` 含 **depth-token reasoning**；FastAPI 推理服务；LeRobot v3.0 流程 | README 未给延迟 | 深度 token（通用推理用） | **几何方向已被占位** → 我们必须更「度量 + 任务可判定」 |
| WALL-OSS-0.5 | Generalist Robotics | 仅 teaser 名称/分数 ⚠ | 未知 | 未知 | **不可核验**，按「同量级通用策略」保守假设 |
| DreamZero | World Model Lab (NVIDIA GEAR) | World Action Model：动作 + 视频联合预测；14B checkpoint；LoRA/全量微调；新增本体适配指南 | **≈0.6s GB200 / ≈3s H100（DiT cache）** | 未见几何专用模块 ⚠ | **延迟与 16s episode 不匹配** → 时间预算即差异化 |
| Spirit-v1.5 | VLAGO | Qwen3-VL backbone + **DiT head**；动作块默认 **60**；模型分片训练 | 60 步块 = 2s @30fps | 未见 ⚠ | 块长与干扰鲁棒性冲突 → 接触相小块 + 验证 |
| DM0 | Embodied AI Institute | 仅 teaser ⚠ | 未知 | 未知 | 不可核验 |
| PI-0.5 | RoboReasoner (Physical Intelligence) | openpi：**knowledge insulation**；LoRA 微调（22.5GB / RTX 4090 量级）；flow matching | 未给 | 未见 ⚠ | 泛化路线强，但缺少任务步态回滚机制 |
| GigaBrain-0 | xembody | 仅 teaser ⚠ | 未知 | 未知 | 不可核验 |
| GR00T N1.5 | Humanoid Dynamics (NVIDIA) | Isaac-GR00T README 现为 **N1.7**：跨本体、**相对 EEF 动作空间** | 未给 | 未见 ⚠ | 相对 EEF 值得直接借用（也利于动作统计规律性） |
| 公开提交 fork | caiyueliang | π0.5 + LeRobot 推理；官方模板 + Docker 镜像；N 端口部署 | — | — | 工程范式参考 |
| 公开提交 fork | khanhthanhdev | 完整 runtime scaffold：契约校验、特征映射、遥测、确定性图像增广、MuJoCo/Isaac 仿真、20+ 测试、compose/systemd | — | — | 工程范式参考（鲁棒性只做图像级） |
| 公开提交 fork | hnrobert / tanjun8802 | 自建 evaluator / service / backend（本地复现评测协议） | — | — | 评测协议复现参考 |

**可核验的量化事实（本轮唯一可靠的"竞品差异"证据）**：① 官方第 6 节把**时延、抖动、动作统计规律性**纳入可信度评估；② episode 只有 6.2–37.6s；③ 头部方案的公开延迟（0.6–3s）与块长（60 步）在这个预算下是**结构性的**而非细节性的劣势。

**teaser 数据的结构性观察（★随机生成，仅作方向性线索）**：按官方难度分组的 8 模型平均成功率为 **容易 26.05 / 中等 24.67 / 困难 24.61**；带人为干扰 vs 不带为 25.23 vs 24.32；带 `unseen_object_3` vs 不带 25.21 vs 25.07——**官方难度标签与 teaser 成功率几乎不相关**，提示真实瓶颈更可能是「精细接触 + 被打断恢复 + 长时序信用」三类共性失败，而非任务本身的语义难度。teaser 中最低两项为 `plug_in_ethernet` 17.7 与 `unlock` 20.1，正落在精细接触区，与 I51/I52 的假设自洽。

**落地步骤**：（1）把上表固化为版本化对标表，每次迭代更新并标注来源与检索日期；（2）对不可核验项（⚠）不写结论，只写「待核验」；（3）每次实验记录自身延迟/抖动/动作统计，与官方第 6 节口径对齐。

**风险**：对标表把 teaser 当实测 → 已在 §0/§6 双重标注；竞品迭代导致追新 → 以「每轮预算重分配」而非「追新模型」为原则。

---

## 7. 正确性论证

**命题 1（几何蒸馏的误差传递）**：设教师深度误差 $\epsilon_d$ 经外参链放大 $\kappa_{ext}$，学生预测误差 $\epsilon_s$；则几何 token 的相对位姿误差满足
$$\epsilon_T \le \kappa_{ext}\,\epsilon_d+\epsilon_s+\epsilon_{cal}$$
其中 $\epsilon_{cal}$ 为外参/基线标定误差。因此**标定精度是几何链路的公共项**，必须独立标定并持续复核（否则所有下游残差一起偏）。

**命题 2（重入的信用增益）**：在保守假设「撤销即失分」下，步骤 $i$ 最终保留权重的概率为 $\pi_v\pi_r$（验证检出率 × 重做成功率），故
$$\mathbb{E}[\text{score}]=\sum_i w_i\,\pi_v\pi_r\big(1-(1-\pi_0)^m\big)$$
且由于末步权重均值 39.8%、且回滚最常发生在刚完成的步上，**重入的期望增益集中在末步**；当 $\pi_v\pi_r>\pi_0$ 时重入优于不重入。工程含义：优先把 $\pi_v$ 做高（验证谓词），而不是把 $\pi_r$ 做高（更难的恢复动作）——两者成本差一个量级。

**命题 3（陈旧度与块长）**：接触相价值随观测年龄衰减 $v(\bar\lambda)\approx v_0e^{-\kappa\bar\lambda}$，$\bar\lambda(K)=L+\frac{K-1}{2}\Delta$；块长 $K$ 增大使每 episode 推理次数减少（时间收益 $\propto (K-1)\Delta$），但陈旧风险 $\propto 1-e^{-\lambda_hK\Delta}$（想法区公式）。在接触相取小 $K$、自由空间相取大 $K$，是一阶权衡的结论。

**已知假设与局限**：(a) 干扰到达按 Poisson 近似，实际可能有任务特定的一次性注入；(b) 教师几何在反光/细长物体上不可靠；(c) 验证谓词的正确性依赖人工编写与自建评测覆盖度；(d) 全部竞品延迟数字来自各项目自报 README，未经统一测量。

---

## 8. 复杂度汇总

| 环节 | 复杂度 | 预算（目标） |
|---|---|---|
| 立体教师（离线） | $O(N_{px})$ 视差 + 外参链 | 200 eps/任务，小时级 |
| 几何学生 $f_\theta$ | $O(HW d)$ 前向（30M 参数，INT8） | ≤ 20ms/帧（仅相门控启用时） |
| 接触相 + 残差头 | $O(HW d)$（共享 backbone） | ≤ 5ms |
| 验证算子 $\mathcal{V}$ | $O(1)$（几何谓词）+ 可选视觉判别器 | ≤ 5ms |
| 步态状态机 | $O(m)$，$m\le 5$ | < 0.1ms |
| 技能检索 + 组合（U20） | $O(\log|\mathcal{B}|+K d_a)$ / 前向 $O(rK(d+k))$ | < 1ms / < 5ms |
| 主动扫视（pivot） | 每 episode ≤ 2 次 × 1–2 帧 | ≤ 0.13s |
| N 端口服务 | 端口数 = N，进程隔离 | p99 ≤ $L_{max}$（自定并实测） |

---

## 9. 规格契约（继承 U19/U20，改写 2 条 + 新增 5 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_COMPOSE | 继承 U20：$\square(\mathrm{execute}(\delta^*)\to\alpha\in\Delta^K\wedge\|\delta^*\|_F\le\rho_{max})$ | 凸组合与预算 |
| φ_TRUST | 继承 U20：活跃技能才可组合 | 信任分门控 |
| φ_FORGET | 继承 U20：旧技能退化上界 | 回放抗遗忘 |
| φ_OOD | 继承 U20：覆盖缺口回退 | 组合 OOD 回退 |
| φ_GEO | $\square(\sigma_{geo}<\tau_{geo}\Rightarrow \mathrm{scan}\lor\mathrm{fallback})$ | 几何低置信必须扫视或回退，禁止用幻觉几何驱动接触 |
| φ_VERIFY | $\square(\text{step } s_i \text{ completed}\Rightarrow \mathcal{V}(s_i)\in\{\text{held},\text{undone},\text{unknown}\})$ | 每个完成步必须留有验证记录，禁止「做完就忘」 |
| φ_REENTRY | $\square(\mathcal{V}(s_i)=\text{undone}\Rightarrow \mathrm{reenter}(s_i)\ \lor\ \mathrm{abort}(s_i),\ \mathrm{count}\le R_{max})$ | 回滚必须被处理且有次数上限 |
| φ_LAT | $\square(\mathrm{Lat}_{p}\le L_{max}\wedge\mathrm{Jit}_{p}\le J_{max}\wedge\mathrm{Out}_{p}\le r_{max})$ | 官方第 6 节的可量化落法 |
| φ_ISOLATE | $\square(\mathrm{reset}(p_1)\not\Rightarrow \mathrm{state}(p_2))$ | 端口状态隔离（官方要求） |

---

## 10. 实验设计 E-U21

| 门 | 指标 | 阈值 |
|---|---|---|
| E62 | 立体教师：基线标定残差 + 深度有效像素率（弱纹理区） | 标定残差 < 2%；有效像素率 ≥ 60% |
| E63 | 几何学生：末端-目标相对位姿误差（蒸馏集留出） | 中位 < 15mm，轴向夹角中位 < 6° |
| E64 | 几何置信度校准：$\sigma_{geo}$ 与真实误差的可靠性曲线 | ECE < 0.1 |
| E65 | 接触相分类准确率 / 对准残差符号正确率 | 相准确率 ≥ 85%；残差符号 ≥ 80% |
| E66 | 干扰鲁棒性：6 类干扰下的成功率（vs 无重入基线） | 提升 ≥ 8 个百分点（相对） |
| E67 | 步态重验证：检出率 $\pi_v$ / 误触发率 / 重做成功率 $\pi_r$ | $\pi_v\ge90\%$；误触发 ≤ 5%；$\pi_r\ge70\%$ |
| E68 | 时间预算：接触相小块 vs 大块，在 6 个接触任务上的成功率与耗时 | 小块成功率更高且总时长不增 > 5% |
| E69 | 交互质量：单步时延 p50/p99、抖动、动作异常值率（对齐官方第 6 节口径） | p99 ≤ $L_{max}$；Jit ≤ $J_{max}$；异常值率 ≤ 1% |
| E70 | 端到端：新旧架构在 32 任务上的 avg_success / avg_step_score 对比（自建评测） | avg_step_score 提升 ≥ 5 个百分点 |

**评测方法学要求**：自建评测必须复现官方协议（观测/动作格式、token、N 端口、分步计分），并**同时报告时延与动作统计**；teaser 数据只用于对照，不用于验收。

---

## 11. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R104 教师几何偏差（反光/细长/低纹理） | 几何 token 不可靠，接触判据失效 | 高 | 置信度掩膜 + 双通道（几何/视觉）+ $\sigma_{geo}$ 门控 |
| R105 几何幻觉（学生在新场景自信地错） | 比无几何更危险 | 中-高 | 残差只用于门控/拒绝，不直接改动作；置信度校准（E64） |
| R106 重入震荡（误判 undone） | 时间预算耗尽，得分反而下降 | 中 | unknown 不判 undone + 迟滞 + $R_{max}$ + 重入预算 25% episode |
| R107 验证谓词漏检（回滚未被发现） | 重入机制形同虚设 | 中 | 双通道判据 + 自建干扰集覆盖 6 类 + 定期复盘 |
| R108 时延超预算（几何/验证链路拉长 L） | 官方第 6 节可信度受损 | 中-高 | 相门控启停 + INT8 量化 + 硬超时 + 独立进程压测（E69） |
| R109 U20 库机制与新原语语义重叠 | 组合有害 | 中 | 原语类型掩码 + comp 过滤 + 秩预算 + SVD 合并 |
| R110 把 teaser 当实测做决策 | 方向性误判 | 中 | 所有竞品数值标注来源与性质；决策以自建评测为准 |
| R111 单目/双目在快速运动时几何退化 | 对准阶段失效 | 中 | 只用头部双目算深度；腕部仅作辅助；低置信即扫视 |

---

## 12. 数据与任务事实底稿（2026-12-14 实抓）

### 12.1 任务与计分（官方 `tasks_v2/<slug>/info.json?v=2026-07`）

- 32 任务 / 3200 分 / 每任务 2–5 个计分步（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个）；难度：容易 12 / 中等 12 / 困难 8；机器人全部为 Unitree G1。
- **30/32 任务带人为干扰说明**（`human_1_note` + `human_4_note`），**23/32 带 `unseen_object_3`**。
- 末步权重均值 **39.8%**（5 步任务仅 20–25%，2 步任务 50%）。
- 每任务官网列出 5 个示例 episode（共 160）；数据集实测 33,276 episodes。

| 任务 | 难度 | 步数 | 末步权重 | 人为干扰 | 未见物体 | episode(s) | teaser SR | teaser SS |
|---|---|---|---|---|---|---|---|---|
| `clear_plates` | 容易 | 3 | 40% | ✓ | ✓ | 21.3 | 25.9 | 34.8 |
| `color_arrangement` | 容易 | 3 | 40% | ✓ | ✓ | 13.6 | 27.1 | 36.3 |
| `disconnect_ethernet` | 困难 | 2 | 50% | ✓ | ✓ | 10.5 | 26.8 | 36.0 |
| `fold_towel` | 困难 | 5 | 20% | ✓ | — | 25.8 | 24.1 | 32.3 |
| `fruit_basket_collection` | 容易 | 2 | 50% | ✓ | ✓ | 10.8 | 27.8 | 37.3 |
| `hang_the_cup` | 容易 | 2 | 50% | ✓ | ✓ | 6.2 | 23.0 | 30.8 |
| `open_pill_bottle` | 困难 | 2 | 50% | ✓ | ✓ | 21.8 | 22.7 | 30.5 |
| `organize_bookshelf` | 容易 | 2 | 50% | ✓ | — | 10.3 | 26.6 | 35.7 |
| `organize_stationery` | 容易 | 5 | 20% | ✓ | ✓ | 23.9 | 22.5 | 30.1 |
| `organize_test_cube` | 容易 | 3 | 40% | ✓ | ✓ | 17.8 | 24.1 | 32.4 |
| `organize_tools` | 中等 | 4 | 25% | ✓ | — | 25.0 | 25.9 | 34.7 |
| `pack_bag` | 中等 | 4 | 25% | ✓ | ✓ | 15.1 | 25.3 | 33.9 |
| `pack_iphone` | 困难 | 3 | 40% | ✓ | — | 29.2 | 23.9 | 32.1 |
| `pack_the_doll` | 容易 | 2 | 50% | ✓ | ✓ | 19.6 | 26.1 | 35.0 |
| `paper_cup_stacking` | 容易 | 3 | 40% | ✓ | ✓ | 13.9 | 28.0 | 37.6 |
| `pencil_case` | 中等 | 3 | 40% | — | — | 20.5 | 24.1 | 32.4 |
| `pick_out_battery` | 中等 | 3 | 40% | ✓ | ✓ | 16.1 | 23.3 | 31.2 |
| `place_photo_frames` | 中等 | 3 | 40% | ✓ | ✓ | 11.2 | 28.0 | 37.5 |
| `plug_charger` | 困难 | 3 | 40% | ✓ | ✓ | 15.1 | 25.6 | 34.3 |
| `plug_in_ethernet` | 中等 | 3 | 40% | ✓ | ✓ | 16.4 | 17.7 | 23.7 |
| `remove_pinned_note` | 中等 | 2 | 50% | ✓ | — | 19.6 | 27.3 | 36.7 |
| `sort_food_conveyor` | 中等 | 2 | 50% | ✓ | ✓ | 12.2 | 29.1 | 39.0 |
| `sort_fruit` | 容易 | 3 | 40% | ✓ | ✓ | 10.7 | 27.0 | 36.2 |
| `spell_robot` | 中等 | 4 | 25% | ✓ | ✓ | 31.2 | 21.8 | 29.3 |
| `stack_bowls_three` | 容易 | 3 | 40% | ✓ | ✓ | 10.1 | 24.1 | 32.3 |
| `stack_cups` | 容易 | 3 | 40% | ✓ | ✓ | 19.8 | 30.3 | 40.6 |
| `store_earphones` | 困难 | 4 | 25% | ✓ | ✓ | 24.1 | 27.9 | 37.4 |
| `store_racket` | 中等 | 2 | 50% | ✓ | ✓ | 34.1 | 25.6 | 34.3 |
| `syring_water` | 中等 | 2 | 50% | — | — | 15.3 | 24.6 | 32.9 |
| `toolbox_storage` | 困难 | 4 | 25% | ✓ | — | 37.6 | 25.8 | 34.6 |
| `unlock` | 困难 | 3 | 40% | ✓ | ✓ | 14.5 | 20.1 | 26.9 |
| `zip_up` | 中等 | 2 | 50% | ✓ | — | 14.1 | 23.4 | 31.3 |

> teaser SR/SS 为 8 模型平均值，来源 `leaderboard_data.json`（★官方标注随机生成）。

### 12.2 数据集（HF `unitreerobotics/unibot-v1-challenge-dataset` collection，32 个 repo）

- 合计 **33,276 episodes / 18,282,246 frames / 169.3 小时 @30fps**（官网口径 32,000 episodes / 169 小时）。
- 每任务 969–1533 episodes；相机全部 AV1 480×640×3；状态与动作为 parquet。
- 观测：`head_stereo_left`/`head_stereo_right`（**rectified**）、`wrist_left`/`wrist_right`；`left_arm/right_arm(7)`、`left_gripper/right_gripper(1)`、`lower_body(15)`、`left_leg/right_leg(6)`、`*_ee_pose_gripper_base/torso(6)`、`state_torso(6)`、**`state_d435(6)`**、`waist_state_joint(3)`、`recomputed_ee_valid(1)`。
- 动作：`left_arm/right_arm`、`left_gripper/right_gripper`、`lower_body`、`waist_action_joint`、`*_ee_pose_gripper_base/torso`、`action_torso`、`action_d435`、`base_command(4)`、`pivot(7)`、`gripper_controls(4)`。**注意 `pivot`/`base_command` → 部署期允许移动底盘/腰部（主动扫视可行）。**
- **无深度图像、无标定文件** → 立体基线与外参需自行标定（命题 1 的 $\epsilon_{cal}$ 项）。

### 12.3 提交接口约束（官方 README.zh.md / README.md）

- 观测 4 路 RGB + 双臂 + 末端 base 位姿 + 夹爪 + `lower_body(15)` + `language`；`obs_delta_indices` 同时决定「传哪些 key」与「如何叠帧」（偏移 ≤ 0、严格递增、历史不足用首帧补齐）；`image_resize` 由评测端执行；`action_chunk_size` 为每次返回的动作步数；`control_space ∈ {joint, ee}` 互斥。
- token 在 `metadata.token` 与每次动作的 `meta.token` 两处校验。
- **必须暴露与 N 台机器人严格一致的连续端口（8765 起）**；共享模型方案须处理并发与状态隔离。
- 第 6 节：每步时延与内容被记录；「每步响应时延及其波动」与「返回动作的统计规律性」可能与成绩一并展示。

---

## 13. 来源与检索日期（全部 2026-12-14 实抓）

| # | 来源 | 链接 | 性质 |
|---|---|---|---|
| S1 | 官网首页 | https://unibot.unitree.com/ | 官方 |
| S2 | 挑战赛页 | https://unibot.unitree.com/challenges.html | 官方 |
| S3 | 排行榜页（源码含 "randomly-generated leaderboard" 与 "Coming Soon" 遮罩） | https://unibot.unitree.com/leaderboard.html | 官方 |
| S4 | 榜单数据（`generated_from: gen_leaderboard.py`） | https://unibot.unitree.com/leaderboard_data.json | ★官方 teaser（随机生成） |
| S5 | 运行记录页 | https://unibot.unitree.com/runs.html | 官方 |
| S6 | 任务元数据 ×32 | https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07 | 官方 |
| S7 | 提交模板中文 README | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.zh.md | 官方 |
| S8 | 提交模板英文 README | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 官方 |
| S9 | 官方提交仓提交史（v2：观测帧跳叠帧、测试端缩放、图片序列化） | https://github.com/unitreerobotics/unibot_submission | 官方 |
| S10 | HF collection（32 数据集） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 官方 |
| S11 | 数据集卡（rectified stereo、state_d435、pivot 等） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_StoreCups | 官方 |
| S12 | MolmoAct2 README（depth-token reasoning、absolute joint-pose、FastAPI servers） | https://github.com/allenai/molmoact2 | 官方 |
| S13 | Spirit-v1.5 README（Qwen3-VL + DiT head、chunk=60） | https://github.com/Spirit-AI-Team/spirit-v1.5 | 官方 |
| S14 | DreamZero README（World Action Model、14B、0.6s GB200 / 3s H100、LoRA） | https://github.com/dreamzero0/dreamzero | 官方 |
| S15 | openpi README（knowledge insulation、LoRA 22.5GB/4090、pi05） | https://github.com/Physical-Intelligence/openpi | 官方 |
| S16 | Isaac-GR00T README（N1.7、相对 EEF 动作空间） | https://github.com/NVIDIA/Isaac-GR00T | 官方 |
| S17 | 公开提交 fork：caiyueliang（π0.5 + Docker） | https://github.com/caiyueliang/unibot_submission | 第三方 |
| S18 | 公开提交 fork：khanhthanhdev（runtime scaffold、增广、仿真、遥测） | https://github.com/khanhthanhdev/unibot_submission | 第三方 |
| S19 | 公开提交 fork：hnrobert（evaluator/service/backend） | https://github.com/hnrobert/unibot_submission | 第三方 |
| S20 | 公开提交 fork：tanjun8802 | https://github.com/tanjun8802/unibot_submission | 第三方 |
| S21 | 规则手册（飞书，**本轮仍未取到正文**，仅拿到跟踪像素图） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 待补 |

**抓取备注**：官网静态页在部分时段被 Tencent EdgeOne WAF 拦截（返回「请求已被站点的安全策略拦截」页面），任务 JSON 与榜单 JSON 在带浏览器 UA 时可取；飞书规则正文仍未获取，**故本轮所有"官方规则"表述仅基于 S7/S8（提交模板 README）**。

---

## 14. 最值得押注

**I51 + I53 组合：特权几何蒸馏出的「可判定几何」+ 信用感知步态重入**——它同时命中本赛事最有据可依的三条事实（部署端无深度但训练数据有 rectified stereo 与 D435 位姿；30/32 任务存在人为扰动且多为状态反转；计分分步且末步权重约 40%），且恰好落在头部方案公开可核验的空白处（深度 token 已被 MolmoAct2 占用、世界模型与长块长被延迟预算否掉、公开 fork 的鲁棒性止于图像增广）。

**最大风险**：几何教师在反光/细长物体（金属插头、黑色网线、玻璃药瓶）上不可靠，而这恰是分数最低的几个任务——若 E62/E63 不达标，本轮主押注即告失败；此时应退守 I53（不依赖精确几何的视觉验证 + 重入）与 I55（时延合规）这两条低几何依赖的路线。
<!-- ARTIFACT:END -->
