# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r2 · 第 1 轮

**本轮随机灵感词**：动态避障、扩散策略、记忆检索
**上一轮基础**：无（第 1 轮从零开始）。三大灵感词指向同一个核心矛盾：**扩散策略建模能力强但推理慢（需多步去噪）、动态避障需 kHz 级反应、记忆检索可提供暖启动与经验复用**。本轮目标：设计一个**记忆增强的扩散策略**，在离线训练阶段学习多模态动作分布，在线推理时通过**记忆检索暖启动扩散采样**并结合**高频动态避障模块**实现实时闭环。

## 0. 问题设定与核心矛盾

| 维度 | 现状痛点 | 灵感词映射 |
|---|---|---|
| 策略表达 | 确定性策略/高斯策略难以捕捉多模态（如绕障左/右、力控软/硬） | **扩散策略**：去噪.score network 显式建模 $p(a_{0:H}\mid o)$ 的多模态分布 |
| 推理延迟 | 标准 DDPM 需 10-50 步去噪，单步 2-5ms → 总计 20-250ms，超 10Hz 预算 | **记忆检索**：检索相似轨迹片段作为扩散初始值 $x_T$，将去噪步数压至 3-5 步（一致性蒸馏 + 暖启动） |
| 避障反应 | 策略环 10Hz 无法应对突发动态障碍（人/移动物体），需 kHz 级局部修正 | **动态避障**：在关节环（1kHz）注入 CBF-QP 修正项，策略仅输出名义轨迹 + 避障元动作 |
| 数据效率 | 32 任务、长尾任务 <50 演示，纯 BC/扩散极易过拟合 | **记忆检索**：经验库存储 (obs, action, outcome) 三元组，测试时 k-NN 检索补全分布尾部 |

**核心假设**：记忆检索提供「好得多的初始噪声」，使少步扩散采样收敛到高质量模式；动态避障模块解耦「全局规划」（策略环）与「局部反应」（关节环），两者通过共享状态估计器协同。

## 1. 直觉与动机（三灵感词交叉）

### 灵感 1「扩散策略」→ 多模态动作生成器
**直觉**：机器人操作天然多模态（同一观测下：绕左/绕右、轻抓/重抓、插入/退出）。扩散模型通过迭代去噪 $x_t \to x_{t-1}$ 学习 $p(x_0\mid o)$ 的 score function $\nabla_{x_t}\log p(x_t\mid o)$，天然捕捉多模态、无需显式模式枚举。但标准采样太慢。
**形式化雏形**：条件扩散 $x_0 \sim p_\theta(x_0\mid o)$，前向 $q(x_t\mid x_0)$，反向 $p_\theta(x_{t-1}\mid x_t, o)$；训练目标 $\mathcal L = \mathbb E_{t,x_0,\epsilon}[\|\epsilon - \epsilon_\theta(x_t, t, o)\|^2]$。

### 灵感 2「记忆检索」→ 扩散暖启动器 + 长尾补全器
**直觉**：扩散采样从纯高斯噪声 $x_T \sim \mathcal N(0,I)$ 开始，「忘记」了任务结构。若能从经验库检索相似情境下的专家动作片段 $\tilde a_{0:H}$，经编码器映射为潜在 $z \approx x_0$，再加噪至 $x_T$ 作为采样起点，去噪轨迹将大幅缩短。同时，长尾任务的稀疏演示可被检索增强——把「记忆」当作条件先验 $p(x_0\mid o, \mathcal M)$。
**形式化雏形**：经验库 $\mathcal M = \{(o_i, a_i, y_i)\}$；检索 $k$-NN：$\mathcal N_k(o) = \text{top-}k(\text{sim}(\phi(o), \phi(o_i)))$；暖启动 $x_T = \sqrt{\bar\alpha_T}\cdot\text{Enc}(\text{mean}(\mathcal N_k)) + \sqrt{1-\bar\alpha_T}\cdot\epsilon$；条件先验 $p(x_0\mid o, \mathcal M) \propto p(x_0\mid o) \prod_{i\in\mathcal N_k} \mathcal N(x_0; \text{Enc}(a_i), \sigma^2 I)$。

### 灵感 3「动态避障」→ 高频反应层 + 策略环解耦
**直觉**：扩散策略在 10Hz 产出名义 chunk $a_{0:H-1}$；但动态障碍（人突然闯入、传送带物体偏移）需 1kHz 反应。不应让扩散策略直接输出避障动作（推理太慢、训练分布外泛化差），而应：策略环输出「名义轨迹 + 避障元动作（如：期望末端速度、阻抗参数、CBF 约束集）」，关节环在 1kHz 解 CBF-QP 得修正力矩。两环通过共享 EKF 状态估计器耦合。
**形式化雏形**：策略输出 $\pi_\theta(o) = (\hat a_{0:H-1}, v_{\text{des}}, K_p, K_d, \mathcal H_{\text{CBF}})$；关节环：$\min_\tau \|\tau - \tau_{\text{nom}}\|^2 \text{ s.t. } \dot h(x) + \alpha h(x) \ge 0$（CBF 约束），$\tau_{\text{nom}} = J^\top(K_p(x_d - \hat x) + K_d(- \dot{\hat x})) + g$。

## 2. 形式化定义（符号系统）

| 符号 | 含义 | 维度/类型 |
|---|---|---|
| $o_t$ | 观测（RGBD + 本体感知 + 任务 one-hot） | $\mathbb R^{d_o}$ |
| $a_t$ | 动作（关节位置/速度/力矩 chunk） | $\mathbb R^{H \times d_a}$ |
| $x_t$ | 扩散潜变量（$t=0$ 对应动作，$t=T$ 为噪声） | $\mathbb R^{d_z}$ |
| $\epsilon_\theta$ | Score network（条件 U-Net / DiT） | $\mathbb R^{d_z} \to \mathbb R^{d_z}$ |
| $\mathcal M$ | 经验库：$(o_i, a_i, y_i, \psi_i)$ | $N \times (d_o + H d_a + 1 + d_\psi)$ |
| $\phi$ | 观测编码器（共享 trunk） | $\mathbb R^{d_o} \to \mathbb R^{d_\phi}$ |
| $\psi_i$ | 任务元数据/场景标签（用于分层检索） | $\mathbb R^{d_\psi}$ |
| $h(x)$ | CBF 障碍函数（距离场/关节限位） | $\mathbb R$ |
| $\hat x, \dot{\hat x}$ | EKF 滤波末端位置/速度 | $\mathbb R^6$ |
| $\tau_{\text{ext}}$ | 外扰力矩估计（动量观测器） | $\mathbb R^n$ |

**扩散过程（VP-SDE 离散化）**：
$$
x_t = \sqrt{\bar\alpha_t} x_0 + \sqrt{1-\bar\alpha_t}\epsilon,\quad \epsilon\sim\mathcal N(0,I)
$$
反向采样（DDPM/DPM-Solver++ 少步）：
$$
x_{t-1} = \frac{1}{\sqrt{\alpha_t}}\Big(x_t - \frac{1-\alpha_t}{\sqrt{1-\bar\alpha_t}}\epsilon_\theta(x_t, t, o, \mathcal M)\Big) + \sigma_t z
$$

**记忆增强条件**：
$$
\epsilon_\theta(x_t, t, o, \mathcal M) = \epsilon_\theta\big(x_t, t, [\phi(o); \text{MemEnc}(\mathcal N_k(o))]\big)
$$
其中 $\text{MemEnc}$ 为检索到的 $k$ 个邻居动作经编码器聚合（注意力池化）。

## 3. 组件设计

| 组件 | 一句话设计 | 关键创新点 |
|---|---|---|
| **P-01 MemDiff-Policy** 记忆增强扩散策略 | 条件 U-Net/DiT + 记忆交叉注意力；训练目标：去噪 MSE + 记忆一致性正则 $\|\epsilon_\theta - \epsilon_{\text{mem}}\|^2$ | 记忆作为软条件注入 score network；支持 3-5 步 DPM-Solver++ 采样 |
| **P-02 Episodic Memory Bank** 经验库 | FAISS 索引 $\phi(o)$；存储 (obs, action chunk, outcome, scene-key)；支持场景分层检索 + 避障相似性检索 | 分层索引：场景键粗筛 → 避障标签细筛 → 关节配置相似 Top-k |
| **P-03 Warm-Start Sampler** 暖启动采样器 | 检索均值动作编码加噪至 $x_T$；自适应步数：不确定度高（检索方差大）用 5 步，低用 3 步 | 理论保证：若 $\|x_T - x_0^*\| \le \delta$，则 $K$ 步采样误差 $O(\delta + K^{-2})$（DPM-Solver 收敛率） |
| **P-04 Reactive Avoidance Layer** 动态避障反应层 | 1kHz 关节环：EKF 状态估计 + CBF-QP（距离场梯度 + 关节限位 + 力矩约束）；输入：策略环的名义轨迹 + 避障元动作 | 解耦：策略只管「去哪」，避障层只管「怎么安全地去」；CBF 约束可微，支持梯度回传微调策略 |
| **P-05 State Estimator (EKF + DOB)** 共享状态估计器 | 末端 EKF（滤波 $\hat x, \dot{\hat x}$）+ 广义动量观测器（估计 $\hat\tau_{\text{ext}}$）；双环共享 | 消除编码器噪声抖动；外扰估计回馈 CBF 裕度 $\epsilon_{\text{eff}}$ 与阻抗刚度 |

## 4. 训练与推理流程（伪代码草图）

### 离线训练
```python
# T1: 观测编码器 + 扩散策略联合训练
for batch in dataloader:
    o, a, psi = batch
    z = encoder(a)                    # 动作编码为潜变量
    t = randint(1, T)
    x_t = sqrt(abar[t])*z + sqrt(1-abar[t])*eps
    # 记忆检索（训练时用 ground-truth 邻居模拟）
    mem = retrieve_kNN(phi(o), k=8, scene_key=psi)
    mem_feat = mem_encoder(mem.actions)   # 交叉注意力聚合
    eps_pred = score_net(x_t, t, cat([phi(o), mem_feat]))
    loss = mse(eps_pred, eps) + lambda_mem * mse(eps_pred, mem_eps)
    loss.backward()

# T2: 经验库构建（离线）
for ep in expert_demos:
    o_seq, a_seq, y = ep
    for t in range(len(o_seq)):
        phi_t = phi(o_seq[t])
        mem_bank.add(phi_t, a_seq[t:t+H], y, scene_label(psi))
mem_bank.build_faiss_index()
```

### 在线推理（双环）
```python
# === 策略环 10Hz ===
def policy_tick(o_batch):
    for o, k in o_batch:
        # 1. 记忆检索（场景键 + 避障标签 + 关节相似）
        mem = mem_bank.search(phi(o), k=8, scene=scene_head(o), avoid_tag=anomaly_flag)
        mem_feat = mem_encoder(mem.actions)          # [k, d_mem] -> [d_mem]
        
        # 2. 暖启动扩散采样（3-5 步 DPM-Solver++）
        x_T = warm_start(mem.actions, noise_level=0.1)  # 编码均值 + 小噪声
        a_nom = diffuse_sample(x_T, o, mem_feat, steps=adaptive_steps(mem))
        
        # 3. 避障元动作：期望末端速度、阻抗、CBF 约束集
        v_des, Kp, Kd, H_cbf = avoidance_meta_head(a_nom, o)
        
        # 4. 早退/Chunk 发射
        emit_chunk(a_nom[:H_emit], v_des, Kp, Kd, H_cbf)
        
        # 5. 异常检测 -> 触发检索微调
        if anomaly_score(o, a_nom) > tau_a:
            mem_bank.update_priority(o, a_nom)   # 在线写入经验库（合法性：纯统计记账）

# === 关节环 1kHz (C++/Eigen, SCHED_FIFO) ===
def joint_loop():
    while running:
        a_nom, v_des, Kp, Kd, H_cbf = shared_buf.read()
        q, qd = robot.get_state()
        
        # 1. EKF + DOB 状态估计
        x_hat, xd_hat = ekf_step(q, qd, a_nom[0])
        tau_ext = dob_step(q, qd, tau_cmd_prev)
        
        # 2. CBF-QP: min ||tau - tau_nom||^2 s.t. dh/dt + alpha*h >= 0
        tau_nom = J.T @ (Kp @ (x_des - x_hat) + Kd @ (-xd_hat)) + g(q)
        h_val, grad_h = cbf_distance_field(x_hat, H_cbf)
        eps_eff = eps * (1 + c_d * norm(tau_ext))
        if h_val < eps_eff:
            tau_cmd = solve_qp(tau_nom, grad_h, h_val, eps_eff, tau_limits)
        else:
            tau_cmd = tau_nom
        
        # 3. 碰撞检测 -> 紧急停止/回退
        if norm(tau_ext) > tau_thresh: trigger_emergency()
        
        robot.send_torque(tau_cmd)
        sleep_1ms()
```

## 5. 复杂度分析（预估）

| 项 | 量级 | 说明 |
|---|---|---|
| 参数量 | Score Net ≈ 40M (DiT-B) + Encoder 10M + Memory Enc 5M ≈ **55M** | 单模型服务 32 任务；经验库索引 < 500MB (FAISS IVF-PQ) |
| 训练 FLOPs/epoch | ~2× 标准 BC（记忆交叉注意力 + 双前向） | 可冻结编码器仅训练 Score Net；混合精度 2-3 天/8×A100 |
| 离线索引构建 | N=500k 片段，IVF-PQ 建索引 ~30 min | 增量更新支持在线写入 |
| 推理-策略环（正常） | 记忆检索 0.5ms + 3-5 步扩散 8-12ms + 头 1ms ≈ **10-14ms** | p99 < 30ms（留 70ms 余量）；自适应步数控制尾延迟 |
| 推理-策略环（异常触发） | + 检索微调 2ms + 重采样 5ms ≈ +7ms | 触发率 < 5% |
| 关节环（1kHz） | EKF 0.02ms + DOB 0.01ms + CBF-QP 0.15ms ≈ **0.18ms** | 余量 0.82ms；qpOASES/OSQP 热启动 |
| 显存 | 模型 1.2GB + 经验库索引 0.5GB + KV 缓存 ≈ **2 GB** | 单张 24GB GPU 足够 |

## 6. 正确性论证（核心命题）

- **命题 1（记忆暖启动收敛加速）**：若检索均值动作 $\bar a_{\text{mem}}$ 满足 $\|\text{Enc}(\bar a_{\text{mem}}) - x_0^*\|_2 \le \delta$，则 DPM-Solver++ $K$ 步采样误差 $\|x_0^{(K)} - x_0^*\|_2 \le C_1 \delta + C_2 K^{-2}$（Lu et al. 2022 收敛率 + 三角不等式）。实测门：E1 检索 Top-1 成功率 ≥ 70% 时 3 步采样 SR 达 5 步基线 95%。
- **命题 2（CBF-QP 安全性）**：若障碍函数 $h(x)$ 为一阶可微、CBF 条件 $\dot h + \alpha h \ge 0$ 可行，则 QP 解保证前向不变集 $\mathcal C = \{x: h(x) \ge 0\}$ 不被离开（Ames et al. 2017）。实测门：E4 动态障碍物碰撞率 = 0%（仿真 10k 回合）。
- **命题 3（双环解耦稳定性）**：策略环输出名义轨迹为有界信号，关节环为输入严格被动（阻抗控制 + CBF 修正为能量有界）。小增益定理：若策略环增益 $L_\pi$ 与关节环 $L_{\text{joint}}$ 满足 $L_\pi L_{\text{joint}} < 1$，则闭环稳定。实测门：E5 注入 ±20% 模型误差，末端偏差 < 3mm。
- **命题 4（记忆检索长尾增益）**：长尾任务 $k$ 的动作分布 $p_k(a\mid o)$ 由场景先验 $p_s(a\mid o)$ 与少量演示 $D_k$ 贝叶斯融合；记忆检索实现近似后验采样，MSE 较纯 BC 降低 $O(1/\sqrt{|D_k| + |D_s|})$。实测门：E3 长尾 9 任务 SR +≥15pp vs 无记忆基线。
- **命题 5（评测合法性）**：在线仅做统计记账（经验库写入、检索优先级更新）、无梯度更新；参数集 hash 不变；确定性采样模式（固定随机种子 + DPM-Solver++ 确定性版本）保证可复现。实测门：E6 审计通过。

## 7. 实验设计（E0–E6，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0 | 消融：记忆/暖启动/避障层 | 单独贡献度量 | 各组件单独开启均有正增益 |
| E1 | 扩散步数 vs SR/延迟 | 3/5/10/20 步权衡 | 3 步 + 暖启动 ≥ 10 步基线 SR；p99 < 30ms |
| E2 | 记忆库规模/检索 k 值 | 检索质量-延迟曲线 | k=8, 库 100k 时 SR 饱和；检索 < 1ms |
| E3 | 长尾任务（<50 演示） | 记忆增强收益 | 9 长尾任务平均 SR +≥15pp vs 纯扩散 |
| E4 | 动态避障基准 | 移动障碍物/人闯入 | 碰撞率 0%；避障成功率 ≥ 95% |
| E5 | 模型误差鲁棒性 | ±20% 质量/惯量扰动 | 末端偏差 < 3mm；无震荡 |
| E6 | 合法性/确定性审计 | 参数 hash、零梯度、复现 | 审计通过；两次运行分数差 ≤ 0.5% |

## 8. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-01 | 记忆检索命中率低（分布偏移/场景新颖）→ 暖启动退化为随机噪声 | 场景分层索引 + 避障标签双键；阈值回退：检索相似度 < θ 时禁用暖启动 | 纯扩散采样（10 步 DPM-Solver++） |
| R-02 | 扩散采样 3-5 步模式崩塌（多模态坍缩为均值） | 训练加入模式覆盖正则 $\mathcal L_{\text{mode}} = -\log \sum_m \exp(-\|a - a_m\|^2/\sigma^2)$；Classifier-free guidance $w=1.5$ | 确定性策略头（单模态）作为回退 |
| R-03 | CBF-QP 在高频下求解超时/不可行 | OSQP 热启动 + 约束松弛变量；预计算距离场梯度查找表 | 简化 CBF：仅关节限位 + 球形障碍包络（解析解） |
| R-04 | 经验库在线写入导致分布污染（自生成数据偏差） | 仅写入「专家演示/高置信回合」（$q_{\text{succ}} > 0.9$）；重要性权重衰减 | 离线库只读，在线仅调优先级 |
| R-05 | 双环耦合振荡（策略环名义轨迹与避障层修正相互打架） | 策略环输出「软约束」（期望阻抗/速度）而非硬轨迹；关节环只做局部修正 | 关键任务退回纯笛卡尔阻抗 + CBF（无扩散策略） |
| R-06 | 显存/延迟超预算（DiT + 记忆交叉注意力 + FAISS） | 模型蒸馏至 DiT-Small (22M) + 量化 INT8；FAISS GPU 索引 | 纯 MLP Score Net + CPU 检索（延迟 +5ms） |

## 9. 本轮最大风险

**一句话**：记忆检索能否在测试分布偏移下提供足够高质量的暖启动，使 3-5 步扩散采样真正收敛到高奖励模式——若检索命中率跌破 50%，暖启动反而引入偏置，导致少步采样「在错误的盆地里快速收敛」，性能不升反降，且无在线纠错机制（不像第 4 轮的 E-Front 后验锦标赛）。

---

# UB-V2-RL1 产物：SC2M-1（MemDiff-Reactive / UniBot-V0）完整算法设计

## 1. 算法名称
**MemDiff-Reactive**：**Mem**ory-augmented **Diff**usion Policy with **Reactive** Avoidance Layer；发布名 **UniBot-V0**（统一单模型系统第 0 版，确立基线架构）。
= **P-01 MemDiff-Policy**（记忆增强扩散策略）× **P-02 Episodic Memory Bank**（分层经验库）× **P-03 Warm-Start Sampler**（自适应少步采样）× **P-04 Reactive Avoidance Layer**（1kHz CBF-QP 避障反应层）× **P-05 Shared State Estimator**（EKF + DOB 双环共享）。

## 2. 核心思想（五句）
1. **扩散策略建模多模态**：条件 Score Network 学习 $p(a_{0:H}\mid o, \mathcal M)$，天然捕捉绕障左/右、力控软/硬等多模态，避免确定性策略的模式平均。
2. **记忆检索暖启动加速采样**：经验库 FAISS 检索相似情境专家动作，编码加噪至 $x_T$ 作为扩散初始值，将 DPM-Solver++ 采样步数从 20 步压至 3-5 步，推理延迟 < 15ms。
3. **动态避障下沉到 1kHz 关节环**：策略环仅输出名义轨迹 + 避障元动作（期望速度/阻抗/CBF 约束），关节环用 EKF 滤波状态解 CBF-QP，硬实时保证零碰撞。
4. **共享状态估计器消除噪声/扰动盲区**：EKF 滤波末端位姿 + 广义动量观测器估计外扰，双环共享，消除编码器抖动，CBF 裕度自适应。
5. **合法性由设计保证**：在线仅统计记账（经验库写入优先级、检索键更新），无梯度更新；参数集 hash 恒定；确定性采样模式支持评测复现。

## 3. 形式化定义

### 定义 1（观测/动作/潜变量空间）
- 观测 $o = (I_{\text{rgb}}, I_{\text{depth}}, q, \dot q, \tau, k_{\text{task}}) \in \mathcal O$，$d_o \approx 2000$（含视觉 token）。
- 动作 chunk $a = (a_t, \dots, a_{t+H-1}) \in \mathbb R^{H \times d_a}$，$H=16$，$d_a=9$（关节位置/速度/力矩模式可切换）。
- 扩散潜变量 $z = \text{Enc}(a) \in \mathbb R^{d_z}$，$d_z = 256$（VAE 编码器/确定性编码器均可）。

### 定义 2（条件扩散模型：MemDiff-Policy）
**前向过程**（VP-SDE 离散化，$T=100$）：
$$
x_t = \sqrt{\bar\alpha_t} z + \sqrt{1-\bar\alpha_t}\epsilon,\quad \epsilon\sim\mathcal N(0,I),\quad \bar\alpha_t = \prod_{s=1}^t (1-\beta_s)
$$
**反向 Score Network** $\epsilon_\theta(x_t, t, c)$，条件 $c = [\phi(o); \text{MemEnc}(\mathcal N_k(o))] \in \mathbb R^{d_\phi + d_{\text{mem}}}$：
- $\phi$：共享观测编码器（ResNet-18 + Transformer pooling），输出 $d_\phi=512$。
- $\text{MemEnc}$：检索到的 $k$ 个邻居动作潜变量 $\{z_i\}_{i=1}^k$ 经多头交叉注意力聚合：
  $$
  \text{MemEnc} = \text{MHAttn}(Q=\phi(o), K=V=\{z_i\}) \in \mathbb R^{d_{\text{mem}}},\quad d_{\text{mem}}=256
  $$
- Score Net：DiT-Base (12 层, 12 头, hidden=768) + AdaLN-Zero 调制，输入 $x_t \in \mathbb R^{d_z}$ 经投影拼接 $c$。

**训练目标**：
$$
\mathcal L = \mathbb E_{t,z,\epsilon}[\|\epsilon - \epsilon_\theta(x_t, t, c)\|^2] + \lambda_{\text{mem}}\mathbb E[\|\epsilon_\theta - \epsilon_{\text{mem}}\|^2] + \lambda_{\text{mode}}\mathcal L_{\text{mode}}
$$
其中 $\epsilon_{\text{mem}} = (x_t - \sqrt{\bar\alpha_t}\bar z_{\text{mem}})/\sqrt{1-\bar\alpha_t}$ 为检索均值诱导的目标噪声，$\mathcal L_{\text{mode}}$ 为模式覆盖正则（见风险 R-02）。

### 定义 3（经验库：Episodic Memory Bank）
**条目结构**：$e = (\phi_o, z_a, y, \psi_s, \mathbb 1_{\text{avoid}}, q_{\text{joint}})$
- $\phi_o = \phi(o)$ 观测嵌入（512-d，L2 归一化）
- $z_a = \text{Enc}(a)$ 动作潜变量
- $y \in \{0,1\}$ 回合成败
- $\psi_s \in \{1..S\}$ 场景键（GMM 聚类 6 族，同第 4 轮 Scene-Ont）
- $\mathbb 1_{\text{avoid}}$ 是否含避障片段
- $q_{\text{joint}}$ 关节配置指纹（用于相似性细筛）

**索引结构**：两级 FAISS
1. 粗索引：IVF-PQ (nlist=4096, M=64) 按 $\phi_o$ 聚类
2. 细筛：场景键过滤 → 避障标签过滤 → 关节指纹余弦相似 Top-k

**在线更新**（合法性：纯统计记账）：
- 回合末若 $q_{\text{succ}} > 0.9$：插入条目，优先级 $p = q_{\text{succ}}$
- 定期重建索引（每 1000 条增量或每 50 回合）

### 定义 4（暖启动采样器：Warm-Start Sampler）
**检索均值潜变量**：$\bar z_{\text{mem}} = \frac{1}{k}\sum_{i=1}^k z_i$
**初始噪声构造**（噪声水平 $\eta \in [0.05, 0.2]$ 自适应）：
$$
x_T = \sqrt{\bar\alpha_T}\bar z_{\text{mem}} + \sqrt{1-\bar\alpha_T}\cdot\eta\cdot\epsilon,\quad \epsilon\sim\mathcal N(0,I)
$$
自适应 $\eta$：检索方差 $\text{Var}(\{z_i\})$ 大 → $\eta$ 大（探索）；方差小 → $\eta$ 小（利用）。
**少步采样**：DPM-Solver++ (2nd order, $K \in \{3,4,5\}$)：
```
x_T -> (t_T, t_{T-1}, ..., t_1)  # 时间步不均匀采样
for i in 1..K:
    x_{t_{i-1}} = DPM_Solver_step(x_{t_i}, t_i, t_{i-1}, epsilon_theta)
return Dec(x_0)
```
确定性模式：固定随机种子 + DPM-Solver++ 确定性系数表。

### 定义 5（动态避障反应层：Reactive Avoidance Layer）
**策略环输出（10Hz）**：
$$
\pi_\theta(o) = \big(a_{\text{nom}}[:H],\ v_{\text{des}},\ K_p,\ K_d,\ \mathcal H_{\text{CBF}}\big)
$$
- $a_{\text{nom}}$：名义动作 chunk（关节位置模式）
- $v_{\text{des}} \in \mathbb R^6$：期望末端速度（避障方向分量）
- $K_p, K_d \in \mathbb R^{6\times 6}$：任务空间阻抗增益（对角）
- $\mathcal H_{\text{CBF}} = \{h_j(x)\}_{j=1}^{N_{\text{obs}}}$：障碍函数集合（距离场 + 关节限位）

**关节环（1kHz，C++/Eigen, SCHED_FIFO）**：
1. **状态估计**：
   - EKF：状态 $z = (x, \dot x) \in \mathbb R^{12}$，观测 $x_{\text{meas}} = \text{FK}(q)$，$R = J\Sigma_q J^\top$（$\sigma_q=0.05^\circ$）
   - DOB（广义动量观测器）：$r = M(q)\dot q - \int_0^t (\tau_{\text{cmd}} + C^\top\dot q - g)ds$，$\hat\tau_{\text{ext}} = r - \bar r$（基线校准）
2. **名义力矩**：$\tau_{\text{nom}} = J^\top(K_p(x_{\text{des}} - \hat x) + K_d(-\dot{\hat x})) + g(q)$，$x_{\text{des}}$ 由 $a_{\text{nom}}$ 积分得出
3. **CBF-QP**（qpOASES 热启动）：
   $$
   \begin{aligned}
   \min_{\tau, \delta} &\quad \|\tau - \tau_{\text{nom}}\|^2_{W} + \lambda_\delta \delta^2 \\
   \text{s.t.} &\quad \nabla h_j(\hat x)^\top J(q) M(q)^{-1} (\tau - \tau_{\text{passive}}) + \alpha h_j(\hat x) \ge -\delta,\ \forall j \\
   &\quad \tau_{\min} \le \tau \le \tau_{\max},\ \delta \ge 0
   \end{aligned}
   $$
   其中 $\tau_{\text{passive}} = C^\top\dot q - g$，松弛变量 $\delta$ 保证可行性。
4. **扰动感知裕度**：$\epsilon_{\text{eff}} = \epsilon(1 + c_d \|\hat\tau_{\text{ext}}\|)$，障碍函数触发阈值自适应放大。

### 定义 6（共享状态估计器：Shared State Estimator）
- EKF 与 DOB 在关节环运行（1kHz），输出 $\hat x, \dot{\hat x}, \hat\tau_{\text{ext}}, P$ 写入共享内存（双缓冲无锁）
- 策略环读取最新 $\hat x, \dot{\hat x}$ 作为观测补充（视觉+本体+滤波状态三元组）
- 扰动估计 $\hat\tau_{\text{ext}}$ 回馈：策略环避障头调整 $v_{\text{des}}, K_p$；关节环调整 $\epsilon_{\text{eff}}$

## 4. 算法步骤

### 离线训练阶段
```python
# Stage 1: 观测编码器预训练（自监督/对比学习，可选）
# Stage 2: 扩散策略 + 记忆编码器联合训练
for epoch in range(epochs):
    for o, a, psi, avoid_tag in dataloader:
        z = action_encoder(a)                    # [B, d_z]
        t = torch.randint(1, T, (B,))
        x_t = sqrt(abar[t])*z + sqrt(1-abar[t])*torch.randn_like(z)
        
        # 模拟检索：训练时用同场景/同避障标签的专家动作作为伪检索结果
        mem_z = retrieve_pseudo(o, psi, avoid_tag, k=8)  # [B, k, d_z]
        mem_feat = mem_encoder(phi(o), mem_z)            # 交叉注意力 -> [B, d_mem]
        
        eps_pred = score_net(x_t, t, torch.cat([phi(o), mem_feat], dim=-1))
        loss_diff = mse(eps_pred, eps)
        loss_mem = mse(eps_pred, (x_t - sqrt(abar[t])*mem_z.mean(1))/sqrt(1-abar[t]))
        loss_mode = mode_coverage_loss(eps_pred, mem_z)   # 鼓励覆盖多模态
        loss = loss_diff + 0.5*loss_mem + 0.1*loss_mode
        loss.backward()
        optimizer.step()

# Stage 3: 经验库离线构建
for ep in expert_demos:
    for t in range(len(ep)):
        mem_bank.add(phi(ep.o[t]), action_encoder(ep.a[t:t+H]), 
                     ep.y, scene_label(ep.psi), ep.avoid_tag[t], ep.q[t])
mem_bank.build_index()

# Stage 4: 端到端微调（可选：冻结编码器，仅训练 Score Net + MemEnc）
```

### 在线推理阶段（双环并行）

```python
# === 策略推理线程 (10Hz, Python + CUDA Graph) ===
def policy_loop():
    while running:
        batch = obs_queue.get_batch(N=16)   # 并发 16 回合
        results = []
        for o, k in batch:
            # 1. 场景后验（轻量头，<0.5ms）
            s_hat = scenario_head(phi(o))
            
            # 2. 经验库检索（FAISS GPU, <1ms）
            mem = mem_bank.search(phi(o), k=8, scene=s_hat, 
                                  avoid=anomaly_detector(o), joint_sim=True)
            if mem.similarity.mean() < 0.3:  # 命中率阈值
                mem = None  # 退回纯噪声启动
            
            # 3. 暖启动扩散采样（3-5 步, 8-12ms）
            if mem:
                z_mem = mem.actions.mean(0)
                eta = adaptive_eta(mem.actions.var(0))
                x_T = sqrt(abar[T])*z_mem + sqrt(1-abar[T])*eta*randn()
                steps = 3 if mem.actions.var(0).mean() < 0.1 else 5
            else:
                x_T = randn_like(z_mem) * sqrt(1-abar[T])  # 纯噪声
                steps = 10
            
            a_nom = dpm_solver_pp_sample(x_T, phi(o), mem_feat=mem, steps=steps)
            
            # 4. 避障元动作头（<1ms）
            v_des, Kp, Kd, H_cbf = avoidance_meta_head(a_nom, phi(o), mem)
            
            # 5. Chunk 发射 + 共享缓冲写入
            shared_buf.write(a_nom, v_des, Kp, Kd, H_cbf, k, s_hat)
            emit_chunk(a_nom[:4])  # H_emit=4
            
            # 6. 异常检测 -> 经验库优先级更新
            if anomaly_score(o, a_nom) > tau_a:
                mem_bank.update_priority(phi(o), a_nom, boost=1.5)
        
        latency_ema.update(time() - tick_start)

# === 关节控制线程 (1kHz, C++/Eigen, SCHED_FIFO) ===
def joint_loop():
    while running:
        a_nom, v_des, Kp, Kd, H_cbf, k, s_hat = shared_buf.read_latest()
        q, qd = robot.get_joint_state()
        
        # 1. EKF 预测/更新
        x_hat, xd_hat, P = ekf_step(q, qd, a_nom[0])
        
        # 2. DOB 外扰估计
        tau_ext = dob_step(M(q), C(q,qd), g(q), tau_cmd_prev, qd)
        d_hat = clip(norm(tau_ext) / tau_max, 0, 1)
        
        # 3. 名义力矩（任务空间阻抗）
        x_des = integrate(a_nom[0])  # 积分名义关节位置得末端期望
        tau_nom = J(q).T @ (Kp @ (x_des - x_hat) + Kd @ (-xd_hat)) + g(q)
        
        # 4. CBF-QP 求解（热启动, <0.15ms）
        eps_eff = eps * (1 + 0.5 * d_hat)
        tau_cmd = solve_cbf_qp(tau_nom, x_hat, H_cbf, eps_eff, tau_limits)
        
        # 5. 碰撞检测 -> 紧急态
        if norm(tau_ext) > tau_thresh: 
            shared_buf.set_emergency(k)
        
        robot.send_torque(tau_cmd)
        precise_sleep(1ms)
```

## 5. 复杂度分析

| 维度 | 量级 | 备注 |
|---|---|---|
| **参数总量** | ≈ 55M (DiT-B 40M + Enc 10M + MemEnc 5M) | 单模型 32 任务 |
| **训练显存** | ~14 GB (batch=32, AMP) | 单张 A100 40GB 足够 |
| **训练时间** | ~2.5 天 / 8×A100 (200 epochs) | 可冻结编码器加速 |
| **经验库规模** | 500k 条目, FAISS IVF-PQ 索引 ~400 MB | GPU 索引 < 1GB |
| **策略环延迟 (p50/p99)** | 11ms / 28ms (含检索+采样+头) | 10Hz 预算 100ms 充足 |
| **关节环延迟 (p99)** | 0.18ms | 1kHz 预算 1ms 充足 |
| **推理显存** | 模型 1.2GB + KV 缓存 0.3GB + FAISS 0.5GB ≈ 2 GB | 单张 24GB GPU 绰绰有余 |
| **在线存储增量** | 经验库每回合 ≤ 1 条目 (高置信回合) | 纯统计记账，合法 |

## 6. 正确性论证（命题 + 论证要点 + 实测门）

| 命题 | 核心论证 | 实测门 |
|---|---|---|
| **P1 暖启动加速收敛** | 检索误差 $\delta$ 有界 → DPM-Solver++ $K$ 步误差 $O(\delta + K^{-2})$；$\delta$ 由检索质量保证 | E1: 3 步+暖启动 SR ≥ 10 步基线 95% |
| **P2 CBF-QP 前向不变性** | $h$ 一阶可微、CBF 条件可行 → QP 解保证 $\mathcal C$ 不变集（Ames 2017） | E4: 动态障碍 10k 回合碰撞率 0% |
| **P3 双环解耦稳定** | 策略环有界输出 + 关节环输入严格被动 → 小增益定理闭环稳定 | E5: ±20% 模型误差下末端偏差 < 3mm |
| **P4 记忆长尾增益** | 场景先验 + 少量演示贝叶斯融合 ≈ 记忆检索近似后验；MSE 降低 $O(1/\sqrt{N_k+N_s})$ | E3: 9 长尾任务 SR +≥15pp |
| **P5 合法性** | 在线仅统计记账/检索/优先级更新；参数 hash 不变；确定性采样模式 | E6: 审计通过，两次运行差 ≤ 0.5% |

## 7. 实验设计（E0–E6）

| 编号 | 实验 | 核心指标 | 判定门 |
|---|---|---|---|
| E0 | 完整消融 | SR/Lat/Eng/Viol | 各组件单独开启均有正增益 |
| E1 | 扩散步数扫描 (1/3/5/10/20) | SR vs p99 Latency | 3 步+暖启动 ≥ 10 步基线；p99 < 30ms |
| E2 | 记忆库规模 (1k/10k/100k/500k) + k (4/8/16) | SR vs 检索延迟 | k=8, 100k 饱和；检索 < 1ms |
| E3 | 长尾任务专项 (9 任务, <50 demo) | SR vs 无记忆基线 | 平均 +≥15pp |
| E4 | 动态避障基准 (移动障碍/人闯入/传送带漂移) | 碰撞率 / 避障成功率 / 完成率 | 碰撞率 0%；避障成功 ≥ 95% |
| E5 | 鲁棒性扫描 (质量/惯量/摩擦 ±20%, 编码器噪声 ×2) | 末端偏差 / 震荡频谱 | 偏差 < 3mm；速度谱峰值 < 基线 50% |
| E6 | 合法性/确定性审计 | 参数 hash / 零梯度 / 复现差异 | 审计通过；两次运行分数差 ≤ 0.5% |

## 8. 风险表与回退

| 编号 | 风险 | 触发条件 | 缓解措施 | 回退方案 |
|---|---|---|---|---|
| R-01 | 检索命中率低 → 暖启动失效 | 测试任务场景分布偏移，Top-8 相似度均 < 0.3 | 场景分层索引 + 避障标签双键；相似度阈值回退 | 纯扩散 10 步采样（延迟 +40ms，SR 保底） |
| R-02 | 少步采样模式崩塌 | 多模态任务（如双臂协作）3 步收敛到均值 | 训练加模式覆盖正则 + CFG $w=1.5$；自适应增步 | 确定性策略头（单模态 BC）回退 |
| R-03 | CBF-QP 超时/不可行 | 稠密障碍环境 + 高频扰动，QP 迭代 > 50 | OSQP 热启动 + 松弛变量；预计算距离场查找表 | 解析解 CBF：仅关节限位 + 球形包络 |
| R-04 | 经验库在线污染 | 自生成低质量回合写入导致检索分布偏移 | 仅高置信回合 ($q_{succ}>0.9$) 写入；重要性权重指数衰减 | 离线库只读，在线仅调优先级 |
| R-05 | 双环振荡 | 策略名义轨迹与避障修正方向反相，高频打架 | 策略输出软约束 (阻抗/速度) 而非硬轨迹；关节环仅局部修正 | 纯笛卡尔阻抗 + CBF（关闭扩散策略） |
| R-06 | 资源超预算 | DiT-B + 交叉注意力 + FAISS GPU 显存 > 20GB | 蒸馏至 DiT-Small (22M) + INT8 量化；FAISS CPU 索引 | MLP Score Net + CPU 检索（延迟 +5ms） |

## 9. 本轮最大风险

**一句话**：记忆检索能否在测试分布偏移下提供足够高质量的暖启动，使 3-5 步扩散采样真正收敛到高奖励模式——若检索命中率跌破 50%，暖启动反而引入偏置，导致少步采样「在错误的盆地里快速收敛」，性能不升反降，且无在线纠错机制（不像第 4 轮的 E-Front 后验锦标赛）。


<!-- ARTIFACT:START -->
# GSC-V1：抓取锚点驱动的技能组合与测试时最优控制

> 版本：v1（2026-12-07）｜面向 Unitree UniBot World Challenge / UniBot-V1
> 一句话：以抓取/放置位姿为几何锚点，把 32 项任务拆成可验证的 transport/interaction 技能单元，用 chunk 级 EE-MPC 精修接触密集阶段；最终交付一个 checkpoint、一个 policy server。
> 目标不是“再大一点的端到端 VLA”，而是“在官方评分结构上更稳、更可恢复、更省延迟”的单模型闭环。

## 0. 事实基线（先排除噪声）

- 官方任务集：32 项真实桌面任务，32,000 条演示，169 小时；Unitree G1；平均成功率 + 步骤分综合排序；5 类泛化（位置变化、干扰物、背景差异、未见物体、人为干扰）。
- 当前 `runs.html` / `leaderboard.html` 为“即将发布 Coming Soon”；页面源码明确说明表格数据是随机生成占位。此前流传的 22.8%/30.6%/27.9% 等数字不能作为真实榜单证据。因此本方案不围绕未知排名做 SOTA 追逐，而围绕官方任务与评分点做第一性优化。
- 任务 JSON 可读：每个任务 100 分、2–5 个评分点；32 任务共 94 个评分点；单点 20/25/30/40/50 分；难度为容易 12、中等 12、困难 8。大量任务第一步就是抓取/拿起/放入，价值 25–50 分。
- 数据：LeRobot v3.0；4 路相机（head stereo left/right 为 rectified，wrist left/right）；480×640、30 fps；单任务约 1,000 episodes；状态含关节、夹爪、EE pose（base/torso，6D）、torso/D435 pose；动作含关节、EE pose、base_command、pivot；Dex1 夹爪 5.5–0.0。
- 接口：一个 policy 类，`get_action(obs)` 返回 action chunk；action 60 维；state 54/60 维；控制空间 `joint` 或 `ee`；chunk ≤ 60；4 相机；多机器人从 8765 连续端口接入；评测监控延迟与动作统计。
- 规则未知：评分公式、外部数据/预训练模型政策、是否强制单 checkpoint、控制频率/超时。保守假设：只使用公开数据 + 开源预训练模型；32 任务共享一个 checkpoint；评测期不做训练/在线学习；不依赖外部 API。

## 1. 设计原则

1. **锚点优先于像素**：先估计“抓哪里/放哪里”，再让 VLA 生成动作；几何锚点同时用于 token、技能终止和 MPC 终端代价。
2. **运输与交互分离**：自由空间运输用 VLA chunk；接触密集交互用锚点 + 控制。不同阶段用不同控制律。
3. **验证后再转移**：每个技能有可观测的成功/失败条件；失败局部恢复，不把错误级联到下一阶段。
4. **一个 checkpoint，多个头**：共享 VLA 主干 + 技能 embedding + 技能动作头 + 抓取/进度/验证头；不做多模型注册表/集成。
5. **步骤分优先**：先保证可观测的阶段完成，再追求最终成功；独立子目标按“期望得分/置信度”排序。
6. **延迟是硬约束**：MPC 只在 interaction 阶段启用；异步 chunk、量化、缓存、超时守卫。

## 2. 系统架构

```
obs: 4 cameras + joint/EE state + language
  │
  ├─ Perception (10–15 Hz, cached)
  │    ├─ rectified stereo depth (or monocular + scale)
  │    ├─ open-vocab detection/segmentation (language)
  │    ├─ object pose/shape (category-level or open-set)
  │    └─ grasp/place anchor proposer (top-K, quality, confidence)
  │
  ├─ Backbone: VLA (UnifoLM-WLA-1.0 6B / Spirit-v1.5 4B)
  │    ├─ visual/language tokens
  │    ├─ anchor tokens (SE(3) + width + quality + mask embedding)
  │    ├─ skill token + progress token
  │    └─ heads: transport chunk | interaction chunk | gripper | base
  │
  ├─ Skill Composer
  │    ├─ skill policy / transition model
  │    ├─ verifier (success/fail/progress)
  │    └─ recovery + score-aware scheduler
  │
  ├─ Control
  │    ├─ transport: VLA chunk + smoothing
  │    └─ interaction: anchor-MPPI (EE space, 10–30 Hz)
  │
  └─ Server: async inference, per-port state, chunk blending, latency guard
```

数据流：`obs → anchors → skill → nominal chunk → (optional) MPC refine → verifier/progress → action chunk`。

## 3. 形式化

**观测**：
```
o_t = (I_t^HL, I_t^HR, I_t^WL, I_t^WR, q_t, x_t^L, x_t^R, l)
```
其中 `q_t` 为关节/夹爪，`x_t^L/R ∈ SE(3)` 为左右 EE pose，`l` 为语言。

**动作**（接口层 60 维；内部可只用 EE 子空间）：
```
a_t = (Δx_t^L, Δx_t^R, g_t^L, g_t^R)
```
chunk 长度 `H ≤ 60`，推荐 30；输出频率与评测一致。

**抓取/放置锚点**：
```
G_t = {(T_i, w_i, c_i, m_i)}_{i=1..K},  T_i ∈ SE(3), w_i ∈ [0,1], c_i ∈ [0,1]
P_t = {(T_j, p_j)}_{j=1..M}
```
`w_i` 为抓取质量（力闭合/碰撞/可达性），`c_i` 为置信度，`m_i` 为物体 mask/类别 embedding。

**技能**：
```
z_t ∈ Z = {APPROACH, GRASP, LIFT, MOVE, PLACE, INSERT, PULL,
           ROTATE, POUR, FOLD, ZIP, UNLOCK, CLOSE, HANDOVER}
π_θ(a_{t:t+H} | o_t, G_t, P_t, z_t)
z_{t+1} ~ T_ψ(z_t, o_t, p_t, G_t)
```
`p_t ∈ [0,1]` 为进度；`T_ψ` 为技能转移模型。

**验证器**：
```
V_φ(o_t, z_t, G_t) → (success, fail, progress)
```

**锚点 MPC**：
```
min_{u_{0:H-1}} J = ||p_H - p*||_{W_p}^2 + ||Log(R_H^T R*)||_{W_r}^2
  + Σ_k ||u_k||_{W_u}^2 + ||u_k - u_{k-1}||_{W_s}^2
  + λ_col C_col(τ; P) + λ_joint C_joint(q_k) + λ_bi C_bi(T_L,k, T_R,k)
s.t. x_{k+1} = f(x_k, u_k)
```
`f = f_kin + f_res_θ`：G1 运动学 + 学习残差；`P` 为场景点云；`C_bi` 为双臂相对位姿约束。

**MPPI 更新**：
```
for m = 1..M:
    U_m ~ N(U_mean, Σ)
    roll out f under U_m
    J_m = cost(rollout)
w_m = softmax(-J_m / λ)
U_mean = Σ_m w_m U_m
```
`M=128–256`，2–3 次迭代；warm start 用 VLA chunk。

## 4. 创新点 A1：双目几何抓取/放置锚点

### 4.1 动机

- 官方评分点中，抓取/拿起/放入经常是第一步，值 25–50 分；抓取失败会直接丢掉第一段分数并导致后续无法执行。
- 5 类泛化中的“未见物体、位置变化、干扰物”首先冲击抓取；纯 RGB 端到端 VLA 缺少米制几何，容易在遮挡/透明物体/密集场景中失手。
- 数据里有 rectified 双目、腕部相机、夹爪状态和 EE pose，天然支持“从 demo 自监督抓取标签”。

### 4.2 与现有方案差异

- 不是直接调用 AnyGrasp 做开环抓取；而是“物体位姿/形状 + 对跖采样 + 学习残差 + 置信度门控”的模块化锚点，证据上在 clutter/force closure 更稳（arXiv:2605.26944）。
- 不是只做 2D 热力图；输出 6-DoF SE(3) + 夹爪宽度 + 质量分，直接作为 VLA token 与 MPC 终端约束。
- 不是只服务抓取；同一套锚点也生成放置位姿（杯架标记、盘子颜色、盒子槽位、网口、插座），把“抓”和“放”统一为几何目标。

### 4.3 技术可行性

- 输入：`head_stereo_left/right`（README 标注 rectified）+ `wrist_left/right`；可用 SGBM/RAFT-Stereo/FoundationStereo 估深；若无内参/基线，用 G1 已知相机参数或单目深度 + 夹爪尺度校准，锚点置信度门控。
- 物体：语言 grounding（Grounding DINO/SAM 2）→ mask → 点云；物体位姿用 FoundationPose/类别级模型；未见物体用开放集形状先验/补全，失败回退 AnyGrasp/GraspVLA。
- 标签：demo 中夹爪从 open 到 close 的时刻，取该帧 EE pose 作为正样本；对平移/旋转/夹爪宽度扰动生成负样本；用物体 mask 排除错误物体；32k demo 足够任务内自监督。
- 训练：小型 anchor head（MLP/Transformer）接在 VLA 视觉特征或点云编码器上；预测 `T_i, w_i, c_i`；推理 top-K + NMS。
- 资源：1–2 张 A100 训练 anchor head；推理与 VLA 共享视觉编码，额外 <20 ms；存储 32 任务数据（可降采样到 240p/10 fps 训练）。

### 4.4 所需资源

- 数据：32 任务 demo + 自动抓取标签；公开抓取数据/仿真负样本作为补充。
- 算力：1–2×A100 训练 anchor head；推理与 VLA 共享视觉编码，额外 <20 ms。
- 接口：仅需 4 相机 + EE/关节状态；不依赖力/力矩；深度可由双目计算。
- 存储：32 任务视频可降采样到 240p/10–15 fps 训练，关键帧全分辨率。

### 4.5 落地步骤

1. 解析 32 任务数据：对齐 `observation.state.*_ee_pose_gripper_base`、`left/right_gripper`、`action.*`，提取夹爪闭合事件。
2. 生成抓取标签：正样本 + 扰动负样本 + 跨物体硬负样本；按任务/物体分层。
3. 实现锚点 proposer：点云采样、对跖候选、力闭合/碰撞/可达性评分；接一个学习残差头。
4. 接入 VLA：把 top-K 锚点编码为 tokens（SE(3) 6D + width + quality + mask embedding），与视觉/语言 tokens 交叉注意。
5. 放置锚点：用任务语义 + demo 末段 EE pose + 目标物体 mask；对杯架/盘子/盒子/网口等做关键点/槽位估计。
6. 评估：6 个代表任务（HangCup、ArrangeTestTubes、PlugCharger、DisconnectEthernet、FoldTowel、StackBowls）上的抓取成功率、放置误差、端到端步骤分。

### 4.6 风险与回退

- 双目内参/基线未在 README 给出：先用已知 G1 相机参数/离线标定；失败则单目深度 + 腕部近景，锚点只做粗定位。
- 透明/反光物体（试管、针管、杯子）深度差：多视角 + 腕部、置信度门控；低置信度回退 VLA-only。
- 抓取标签只有成功样本：引入公开抓取数据/仿真负样本；学习质量头时做 hard negative mining。
- 物体位姿/形状误差：锚点不追求绝对精度，而是“相对物体/槽位的局部坐标”；MPC 用视觉伺服修正。

## 5. 创新点 A2/A3/A6：技能组合、验证恢复、分值排序

### A2：transport/interaction 解耦的单 checkpoint 技能 MoE

- **动机**：32 任务平均 2.9 个评分点，长程任务多；扁平 VLA 的单一 chunk 策略难以同时处理自由空间运输与接触密集交互，误差会跨阶段级联。评分点中大量“放到/插入/拉上/盖上”发生在交互阶段，而运输阶段只需要稳定到达预操作位姿，二者控制目标不同。
- **与现有方案差异**：对比 Spirit/DreamZero/MolmoAct/WLA 的扁平 chunk，显式切分 transport 与 interaction；对比 MUCO/LiLo-VLA 的多模块/注册表，把技能单元压进一个 checkpoint（共享 VLA 主干 + skill embedding + 轻量技能头），不做多模型集成；对比固定脚本，技能边界由夹爪/速度/视觉自动分段学习。
- **技术可行性**：夹爪开合、EE 速度、物体 mask 变化/光流、接触代理可自动生成边界标签；技能头只增加少量参数；高层 composer 只输出下一技能，不生成底层动作。
- **所需资源**：32k demo 自动分段；新增参数 <5% 主干；8×A100 级别微调；不增加评测期接口依赖。
- **落地步骤**：① 为 32 任务建技能图（串行/并行/条件）；② 自动分段并训练边界/技能分类器；③ 在 VLA 注入 skill token、训练技能头；④ 用 demo 技能序列训练转移模型/composer；⑤ 在 6 个代表任务做“扁平 vs 技能 MoE”消融。
- **风险与回退**：分段错误时串行任务用固定模板保底，学习分段只用于并行/重复任务；技能样本不平衡用重采样/分层；技能头过拟合则回退扁平 VLA。

### A3：验证门控的技能转移、进度头与局部恢复

- **动机**：官方泛化备注大量涉及“人为移动/拿走/打开/合上/移动底座”，开环执行无法应对；失败会级联，步骤分也会丢。评测期不能在线学习，恢复必须靠冻结的 verifier + 有限状态机。
- **与现有方案差异**：对比 RePlan-VLA 的外挂重规划，把进度/验证头训练进单 checkpoint，推理期不更新权重；对比 MUCO 的多模型验证/注册表，用同一主干的多任务头做 verifier；对比固定时长/开环 chunk，每个技能有可观测 success/fail 条件，失败局部重试/回退/跳过。
- **技术可行性**：验证信号 = 视觉（mask/pose/夹爪宽度/物体是否移动）+ 本体（EE 到位、夹爪闭合、关节限位）+ 锚点距离；标签来自 demo 成功段 + 扰动/失败 rollout；恢复策略为重试、回退上一技能、跳过独立子目标，配最大重试/冷却防死循环。
- **所需资源**：验证/进度头 <1% 主干参数；失败数据可由增强/仿真生成；推理开销 <10 ms；需要把 94 个官方评分点转成可观测条件。
- **落地步骤**：① 把官方评分点转成每技能 success/fail 条件；② 用成功段 + 扰动失败段训练 verifier/progress；③ 实现恢复 FSM 并接 composer；④ 在人为干扰/遮挡/移动物体场景评估恢复率与步骤分；⑤ 校准 verifier 置信度，避免误触发。
- **风险与回退**：误判用多信号投票 + 高阈值，不确定时继续执行或请求重试；死循环用最大重试 + 冷却 + 子目标跳过；评分判定未知时优先可观测阶段，规则确认后再调阈值。

### A6：独立子目标的分值感知排序

- **动机**：32 任务中有大量独立子目标（水果 1/2/3、工具 1–4、杯子 1–3、试管 1–3、电池 1–3），评分点可加（30/30/40、4×25 等）。失败是随机的；固定 demo 顺序可能把高分/易项留到最后，导致全盘失败。先拿稳“可拿的分”能显著提高期望步骤分。
- **与现有方案差异**：对比扁平 VLA/固定脚本，按“期望得分 × 成功置信度 / 预计耗时”排序，而不是照抄演示顺序；对比纯成功率优化，显式优化步骤分，允许部分失败时仍保留高分阶段；对比随机顺序，用 anchor confidence + verifier 估计成功率做贪心/束搜索。
- **技术可行性**：为每任务建串行/并行/条件任务图；只有独立子目标允许重排（水果、工具、杯子），有依赖的（折叠、上锁、堆叠）保持顺序；置信度来自抓取锚点质量/可见性 + verifier 历史；调度开销可忽略。
- **所需资源**：无需额外训练资源；只需为 32 任务标注任务图（可半自动）；需要官方评分判定方式确认，未知时保守按 demo 顺序。
- **落地步骤**：① 建“可重排/不可重排”图；② 用 anchor confidence + verifier 估计子目标成功率；③ 实现期望得分排序/束搜索；④ 在 FruitSorting/OrganizeTools/StoreCups/ArrangeTestTubes 上 A/B；⑤ 加重排安全回退，异常时回到 demo 顺序。
- **风险与回退**：任务语义依赖时只对独立子目标重排；置信度不准时用 verifier 校准，低置信度按 demo 顺序；评分判定未知时先保守，规则确认后启用。

## 6. 创新点 A4/A7：锚点条件 EE-MPC 与双臂协调

### A4：锚点条件 EE-MPC 精修接触密集阶段

- **动机**：插头、网线、针管、叠碗、拉链、开锁等任务的最后一步值 40–50 分，纯 chunk 开环容易差几毫米/几度；接口不提供力矩/力控，但提供 EE pose 与关节状态，可在 EE 空间做短时域最优控制，用视觉/本体反馈代替力传感。
- **与现有方案差异**：VLA+MPC 已有先例（Procedia CIRP 2026），但本方案把抓取/放置锚点作为终端代价，并且只对 interaction 阶段启用，transport 不付 MPC 延迟；不做 1 kHz 力矩 MPC，而是在 chunk 级（10–30 Hz）优化 EE 增量；接触密集阶段用“对准—接触—螺旋/微扰搜索—插入”的合规控制。
- **技术可行性**：G1 URDF + IK；残差动力学用 demo 的 `(x_t, a_t, x_{t+1})` 训练小 MLP/GRU；MPPI/CEM 128–256 样本、2–3 迭代；状态/控制 6–12 维；碰撞用点云/包围球，关节限位用 IK 可行性；可用 MPC 精修 chunk 蒸馏 interaction head。
- **所需资源**：CPU/GPU 均可，目标 <30 ms；需要 G1 运动学、仿真/真机调参；32k demo 可生成残差数据；推理可与 VLA 异步。
- **落地步骤**：① 建 G1 运动学/IK 与 EE 动作映射；② 训练残差动力学；③ 实现 MPPI 成本与约束，先在 PlugCharger/DisconnectEthernet 调参；④ 加 free/contact/stuck 模式与退避-重对准-螺旋搜索；⑤ 蒸馏 interaction head，做“有 MPC/无 MPC/蒸馏”对比。
- **风险与回退**：残差模型不准/遮挡时加视觉伺服项，失败回退 nominal chunk + 阻尼；MPC 延迟则限制样本/horizon、只在最后 20–30% 启用、蒸馏；透明/反光物体用腕部近景 + 多视角，保守停止。

### A7：双臂相对位姿锚点与联合 MPC

- **动机**：拔网线、插插头、开锁、叠毛巾等任务需要“一手稳住、一手操作”，独立双臂策略容易互相干扰；官方评分点中这类任务的第一步/第二步常是“夹住网口再夹住网线”“抓住插排/抓住插头”，双臂协调直接对应分数。
- **与现有方案差异**：对比两个独立控制器，用联合状态 + 相对位姿约束；对比多模型双臂策略，仍在单 checkpoint 内用统一 action head 输出双臂动作；对比只做视觉对齐，加入相对位姿终端代价与碰撞互斥。
- **技术可行性**：联合状态 12 维（左右 EE），MPPI 仍可实时；相对位姿约束用 `T_L^{-1} T_R` 的范数；先做“主从”约束（一手固定、一手操作），再扩展到联合优化；数据里有左右 EE pose 与双臂 demo。
- **所需资源**：复用 A4 的 MPC 基础设施；需要双臂任务数据/仿真；调参成本主要在碰撞与相对位姿权重。
- **落地步骤**：① 标注双臂角色（主/从）与相对位姿目标；② 在 A4 的 MPPI 中加入联合状态与 `C_bi`；③ 先在 DisconnectEthernet/PlugCharger 验证，再扩到 FoldTowel/Unlock；④ 与独立双臂基线对比。
- **风险与回退**：耦合过强导致优化困难时退回主从约束；延迟升高时只对从手做 MPC；碰撞模型不准时加保守距离阈值，失败回退 nominal chunk。

## 7. 创新点 A5：面向 5 类泛化的数据引擎

### 7.1 动机

- 官方 5 类泛化（位置、干扰物、背景、未见物体、人为干扰）是评分维度；公开 demo 主要是干净场景，直接 BC 容易过拟合。
- 抓取锚点、技能验证、恢复都需要“失败样本”，而 demo 只有成功轨迹。

### 7.2 与现有方案差异

- 不是通用随机增强；针对 5 条轴分别设计，且与锚点/技能标签联动。
- 不是纯图像增强；3D 物体变换、遮挡、背景替换、物体替换都尽量保持几何一致。
- 用失败挖掘生成 verifier/recovery 数据，而不是只做成功 BC。

### 7.3 技术可行性

- 位置：对物体 mask/点云做 3D 变换，重投影到图像；同步变换 demo 的 EE 目标。
- 干扰物：从其他任务/公开物体库 copy-paste；3D 放置 + 碰撞检查。
- 背景：分割背景，替换为室内纹理/其他桌面；保持光照一致。
- 未见物体：替换物体 mesh/texture；开放词表分割；仿真资产（Objaverse/YCB）。
- 人为干扰：在头/腕视角加手/臂遮挡；仿真中施加外力/移动物体；生成恢复数据。
- 资源：数据管线 CPU/GPU；仿真可选（Isaac/RoboTwin/MuJoCo）；不要求新增真机数据。

### 7.4 所需资源

- 数据：32k demo；公开物体库/仿真资产；无需新增真机。
- 算力：数据管线 CPU/GPU；增强可在线生成或离线缓存。
- 接口：图像/点云/mask/EE 轨迹；不依赖评测期外部服务。
- 存储：增强数据可在线生成，避免数据膨胀。

### 7.5 落地步骤

1. 为每任务建立物体 mask/点云/EE 轨迹索引。
2. 实现 3D-aware 位置/干扰物/背景/物体替换增强。
3. 训练时按 5 轴平衡采样；验证集按轴分层。
4. 用扰动/失败 rollout 训练 verifier/recovery；难例挖掘。
5. 评估各轴增益；剔除不真实增强。

### 7.6 风险与回退

- 增强不真实/Sim-to-real gap：先在真实 held-out 上验证；只保留有效增强。
- 物体替换破坏任务语义：按任务约束（可抓/可放/尺寸）过滤。
- 人为干扰难模拟：真机/人工演示补充；至少做遮挡与移动扰动。
- 资源不足：优先位置/干扰物/背景三条轴，未见物体/人为干扰后置。

## 8. 创新点 A10：多端口异步服务与延迟守卫

### 8.1 动机

- 评测多台机器人从 8765 连续端口连接；6B VLA + 4 相机 + 锚点/MPC 容易超时。
- 延迟和动作统计被监控；不稳定会直接影响可信度与得分。

### 8.2 与现有方案差异

- 不是单机 demo 脚本；按“每端口隔离状态 + 共享推理后端 + 异步 chunk 队列”设计。
- 不是盲目压模型；用 chunk 缓存/混合、量化、CUDA graphs、动态批处理，按延迟预算分层。

### 8.3 技术可行性

- 每端口一个轻量会话（obs 缓冲、技能状态、进度、chunk 队列）；共享 GPU 后端。
- 异步：推理未完成时返回缓存 chunk 或 hold；新 chunk 到达后按时间戳混合。
- 量化：FP8/INT8（视觉编码器/TensorRT）；动作头保持 FP16。
- 监控：p50/p95/p99、队列长度、超时次数、动作饱和率。

### 8.4 所需资源

- 算力：1×A100/H100 服务 4–8 机器人（异步），或按端口数扩展。
- 软件：WebSocket/FastAPI、CUDA graphs、TensorRT/FP8、进程隔离。
- 接口：8765 连续端口；每端口状态；动作 60 维。
- 监控：延迟/队列/超时/动作统计。

### 8.5 落地步骤

1. 用本地 mock server 压测 4–8 端口；测 p99。
2. 实现 per-port 状态与异步 chunk 队列；超时守卫。
3. 量化/编译视觉编码器；动态批处理。
4. 故障注入：断连、慢请求、重复请求；确保隔离。
5. 远程评测前做 30 分钟稳定性测试。

### 8.6 风险与回退

- 并发 bug：进程隔离（每端口一进程）作为保底。
- 量化掉点：只量化视觉编码器；动作头 FP16；AB 测试。
- 延迟仍超：缩小模型/蒸馏；MPC 后置；chunk 长度加大。

### A8：best-of-K chunk + 锚点/进度验证器（测试时算力）

- **动机**：VLA 的动作分布是多模态的；单次采样可能选中差模式。评测允许一定延迟预算时，采样 K 个 chunk 并用锚点/进度验证器选最优，是低成本的测试时增益。
- **与现有方案差异**：对比单次采样，增加 K=2–4 的候选选择；对比完整 MPC，best-of-K 不需要动力学模型，只做打分；对比随机集成，验证器用抓取锚点距离 + 进度 + 碰撞粗检，不做在线学习。
- **技术可行性**：VLA 支持 temperature/top-p 采样；K 个 chunk 可批处理；验证器复用 A1/A3 的头；只在 interaction/低置信度时启用；用延迟守卫控制 K。
- **所需资源**：K× 动作头推理（视觉编码器可共享）；GPU 显存增加有限；需要校准验证器分数与真实成功率。
- **落地步骤**：① 实现 K 采样与批处理；② 用锚点距离/进度/碰撞打分；③ 选择并混合；④ 在精密任务 A/B；⑤ 加延迟守卫，超时回退 K=1。
- **风险与回退**：延迟升高时降低 K 或只对关键技能启用；验证器偏差用真实 rollout 校准；模式坍缩时加 diversity 正则/温度；失败回退单样本。

### A9：轻量动态 verifier（关键点/占据预测，不做全视频）

- **动机**：DreamZero 等世界模型证明动态预测有价值，但全视频生成太重；我们只需要“是否滑动/碰撞/卡住/即将失败”的信号，用于触发恢复。
- **与现有方案差异**：对比全视频 WAM，预测短时域物体关键点/占据/夹爪相对位移，成本低；对比只用进度头，增加物理动态信号；作为监控器而非策略，不改变主 action head。
- **技术可行性**：32k demo 可提供关键点/分割/EE 轨迹标签；小模型（<1B）在 10 Hz 推理；可接在 VLA 视觉特征上；输出风险分数给 A3。
- **所需资源**：少量训练算力；推理 <20 ms；需要物体 mask/关键点标注或自监督（光流/跟踪）。
- **落地步骤**：① 定义预测目标（物体关键点/占据/夹爪-物体相对位移）；② 用 demo + 增强训练；③ 接 verifier/恢复；④ 在滑动/碰撞/卡住场景 A/B；⑤ 校准风险阈值。
- **风险与回退**：预测误差/遮挡时只用进度头；目标太难则退化为二分类失败预测；推理超时则异步/降频。

## 9. 模型与训练

### 9.1 主干选择

| 候选 | 参数 | 优势 | 风险 | 角色 |
|---|---:|---|---|---|
| UnifoLM-WLA-1.0 | 6B | Unitree 域内、64 任务、30 步 chunk、Apache 2.0 | 较重、延迟 | 主基线/教师 |
| Spirit-v1.5 | 4B | 强 VLM、60 步 chunk、MIT | 非 Unitree 域 | 轻量备选/蒸馏学生 |
| MolmoAct2 | 3B/7B | 3D-aware、空间计划 | 需适配 | 消融 |
| π0.5 / GR00T | 3B/更大 | 通用强基线 | 域差距 | 对照 |

建议：先用 WLA-1.0 6B 建立 in-domain 基线；用 Spirit-v1.5 4B 做轻量学生/延迟对照；最终提交一个 checkpoint（6B 或蒸馏后的 4B）。

### 9.2 训练阶段

1. **Baseline BC**：32 任务，EE action chunk（H=30），语言 + 4 相机 + 本体；复现强基线。
2. **Anchor 辅助**：加抓取/放置位姿与质量预测头；用 demo 自监督标签；anchor token 注入。
3. **Skill/Progress/Verifier**：加技能边界、技能分类、进度、验证头；多任务联合训练。
4. **Interaction 精修**：用 MPC 精修 chunk 做蒸馏；接触密集任务加权。
5. **恢复/失败数据**：扰动/失败 rollout 微调 verifier/recovery；置信度校准。

### 9.3 损失

```
L = L_action + λ_g L_grasp + λ_p L_place
  + λ_s L_skill + λ_progress L_progress + λ_v L_verifier
  + λ_d L_distill + λ_c L_confidence
```

`L_action`：chunk 的 L1/L2 + 方向/夹爪项；`L_grasp`：位姿 + 质量 + 置信度；`L_skill`：边界/分类；`L_distill`：interaction head 对齐 MPC 精修。

### 9.4 算力与数据

- 训练：8×A100/H100，LoRA/全参 1–2 周；4×A100 可跑 4B 学生。
- 推理：1×A100/H100 服务 4–8 机器人（异步 chunk）；FP8/INT8 视觉编码器。
- 数据：32k demos + 自动标签 + 增强；视频可降采样到 240p/10–15 fps 训练，评测用全分辨率关键帧。

## 10. 接口与部署

- 控制空间：优先 `ee`（锚点/MPC 自然）；若 IK/动作约定不匹配，回退 `joint` + 辅助 EE 头。
- 动作：60 维接口；内部 EE 增量 + 夹爪；base/pivot 默认零/小幅。
- 服务：`GSCPolicy.reset(port)` / `get_action(obs)`；每端口状态；异步 chunk；超时守卫。
- 安全：动作限幅、关节限位、碰撞粗检、低置信度回退、异常 hold。
- 日志：延迟、队列、置信度、恢复事件、动作饱和；不记录敏感信息。

### 10.1 推理伪代码

```python
class GSCPolicy:
    def __init__(self, ckpt, cfg):
        self.vla = load_vla(ckpt)
        self.anchor = AnchorHead(ckpt)
        self.skill = SkillComposer(ckpt)
        self.mpc = AnchorMPPI(cfg)
        self.state = {}

    def reset(self, port):
        self.state[port] = SessionState()

    def get_action(self, obs):
        s = self.state[obs.port]
        depth, masks = self.perceive(obs)          # cached 10–15 Hz
        anchors = self.anchor(obs, depth, masks)    # top-K + confidence
        z = self.skill.select(obs, anchors, s.progress)
        chunk = self.vla.act(obs, anchors, z)       # nominal H=30
        if z.is_interaction and anchors.conf > 0.6:
            chunk = self.mpc.refine(obs, chunk, anchors, z)
        s.progress = self.skill.verify(obs, z, chunk, s.progress)
        if self.skill.failed(s):
            chunk = self.skill.recover(obs, s)
        return chunk[:60]
```

### 10.2 训练伪代码

```python
for batch in loader:
    obs, lang, act, g, p, skill, prog = batch
    pred_act, pred_g, pred_p, pred_skill, pred_prog = model(obs, lang)
    loss = bc(pred_act, act)
    loss += λg * grasp_loss(pred_g, g)
    loss += λp * place_loss(pred_p, p)
    loss += λs * skill_loss(pred_skill, skill)
    loss += λprog * progress_loss(pred_prog, prog)
    loss += λd * distill_loss(pred_act, mpc_target)
    loss.backward(); opt.step()
```

## 11. 实验设计与门槛

| 实验 | 内容 | 指标 | 门槛 |
|---|---|---|---|
| E0 | 接口/延迟/多端口 | p50/p95/p99、超时率、动作饱和 | p99 < 200 ms（chunk） |
| E1 | 锚点 vs AnyGrasp/端到端 | 抓取成功率、力闭合、碰撞、延迟 | 代表任务 +10% 抓取 |
| E2 | 技能分段/进度/验证 | 边界 F1、进度 MAE、verifier AUROC | F1 > 0.85；AUROC > 0.85 |
| E3 | 恢复 vs 无恢复 | 人为干扰下步骤分、恢复率、无效动作 | 步骤分 +10 |
| E4 | MPC vs nominal vs 蒸馏 | 精密任务成功率、完成时间、平滑性 | 精密任务 +5–8% |
| E5 | 5 轴增强消融 | 各轴成功率/步骤分 | 至少 3 轴正增益 |
| E6 | 全系统 vs 强基线 | 8–12 任务成功率/步骤分 | 成功 +8–12 pp；步骤分 +10–15 |
| E7 | 远程评测 | 官方成功率/步骤分/延迟 | 稳定提交，无超时 |

实验任务建议：HangCup（抓取+悬挂）、ArrangeTestTubes（精密放置）、PlugCharger（双臂+插入）、DisconnectEthernet（双臂+拔插）、FoldTowel（变形物+多步）、StackBowls（堆叠）、SyringeWaterTransfer（精密+液体）。

## 12. 风险与回退

| 风险 | 概率 | 影响 | 缓解 | 回退 |
|---|---|---|---|---|
| 双目内参/基线未知 | 中 | 高 | 已知 G1 参数/离线标定 | 单目深度 + 腕部；锚点粗定位 |
| 透明/反光物体深度差 | 高 | 中 | 多视角、置信度门控 | VLA-only |
| 抓取标签偏成功样本 | 高 | 中 | 公开抓取数据/仿真负样本 | 预训练 AnyGrasp/GraspVLA |
| 技能分段错误 | 中 | 中 | 规则模板 + 学习分段 | 固定脚本/扁平 VLA |
| 验证器误判 | 中 | 中 | 多信号投票/高阈值 | 固定时长/继续执行 |
| MPC 延迟/模型误差 | 中 | 高 | 限制 horizon/样本；蒸馏 | nominal chunk + 阻尼 |
| Sim-to-real gap | 高 | 中 | 真机 held-out 验证；域随机化 | 只用真实数据增强 |
| 单 checkpoint 规则 | 中 | 高 | 所有学习头在同一 ckpt；冻结感知 | 蒸馏感知进主干 |
| 外部数据/模型政策 | 中 | 高 | 只用公开数据/开源模型 | 仅官方数据；从头训练 |
| 多端口并发 | 中 | 高 | 进程隔离/压测 | 每端口一进程 |
| 评分判定未知 | 高 | 中 | 优先可观测阶段；规则确认 | 保守执行完整任务 |

## 13. 与现有方案差异

| 维度 | Spirit-v1.5 | DreamZero | MolmoAct | UnifoLM-WLA | GSC-V1 |
|---|---|---|---|---|---|
| 几何锚点 | 无显式 | 隐式视频 | depth tokens | 隐式 | 显式 6-DoF 抓/放锚点 |
| 技能结构 | 扁平 chunk | 扁平 WAM | 空间计划 | 扁平 chunk | transport/interaction + 技能 MoE（单 ckpt） |
| 验证/恢复 | 无 | 无 | 有限 | 无 | 每技能 verifier + 局部恢复 |
| 测试时控制 | 无 | 异步 | 无 | 无 | 锚点 EE-MPC（按需） |
| 步骤分优化 | 隐式 | 隐式 | 隐式 | 隐式 | 分值感知子目标排序 |
| 部署 | 4B | 14B | 7B | 6B | 6B/4B + 异步多端口 |

核心差异不是“模块更多”，而是**把评分结构显式建进模型与控制回路**：抓取/放置锚点拿第一段分，技能/恢复拿中间分，MPC 拿最后精度分。

## 14. 8 周路线图

| 周 | 目标 | 交付 |
|---|---|---|
| W1 | 基线/数据/接口 | WLA/Spirit BC 基线；E0 延迟；数据解析 |
| W2 | 锚点标签/模块 | 抓取事件标签；AnchorHead v0；E1 初测 |
| W3 | 技能分段/头 | 技能边界/分类；skill token；E2 |
| W4 | 验证/恢复 | verifier/progress；恢复 FSM；E3 |
| W5 | MPC/蒸馏 | G1 运动学；MPPI；精密任务 E4 |
| W6 | 全系统/增强 | 技能 MoE + 锚点 + MPC；5 轴增强 E5 |
| W7 | 全任务/调优 | 32 任务训练；8–12 任务 E6；延迟优化 |
| W8 | 远程评测/收尾 | 官方提交；E7；消融/报告；最终 checkpoint |

## 15. 结论

**当前最值得押注：抓取/放置锚点 + 单 checkpoint 技能组合 + chunk 级 EE-MPC 的“几何—技能—控制”闭环。** 它不是为了追求一个更大的端到端模型，而是用官方评分结构（94 个评分点、抓取/放置常占 25–50 分）和接口约束（chunk、无力矩、多端口）设计一个更稳、更可恢复、更省延迟的参赛系统。

一句话：*先用地锚拿稳抓取/放置分，再用技能与恢复拿全阶段分，最后用 MPC 把接触精度做对。*

## 16. 来源（检索日 2026-12-07）

- UniBot 官网：https://unibot.unitree.com/
- Challenges：https://unibot.unitree.com/challenges.html
- Runs（占位说明）：https://unibot.unitree.com/runs.html
- Leaderboard（占位说明）：https://unibot.unitree.com/leaderboard.html
- 任务 JSON 示例：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json
- HF 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- HF HangCup 数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- 提交仓库：https://github.com/unitreerobotics/unibot_submission
- Spirit-v1.5：https://github.com/Spirit-AI-Team/spirit-v1.5
- DreamZero：https://dreamzero0.github.io/ ；https://arxiv.org/abs/2602.15922
- MolmoAct：https://arxiv.org/html/2508.07917v3
- GigaBrain-0.7：https://arxiv.org/abs/2608.15875
- UnifoLM-WLA：https://github.com/unitreerobotics/unifolm-wla
- Object Pose/Shape for Grasping：https://arxiv.org/abs/2605.26944
- MUCO：https://arxiv.org/abs/2610.19913
- LiLo-VLA：https://arxiv.org/abs/2602.21531
- RePlan-VLA：https://arxiv.org/abs/2611.23843
- VLA + MPC：https://doi.org/10.1016/j.procir.2026.02.165
- PACE-Bench：https://arxiv.org/abs/2611.36256
- SO-101 benchmark：https://arxiv.org/abs/2606.08881
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 第 1 轮研究日志：抓取位姿、技能组合与最优控制的交叉点

> 轮次：2026-12-07｜灵感词：抓取位姿估计、技能组合、最优控制
> 对象：Unitree UniBot World Challenge（UniBot-V1，G1 人形，32 项真实桌面任务）
> 结论先行：本轮最值得押注的不是再训练一个更大的端到端 VLA，而是把“抓取/放置位姿”作为第一等公民，嵌入单 checkpoint 的技能组合与 EE 空间测试时最优控制闭环。它同时对齐官方评分结构、接口约束与公开证据。

## 0. 本轮检索与核查方法

- 官方入口：<https://unibot.unitree.com/>、<https://unibot.unitree.com/challenges.html>、<https://unibot.unitree.com/runs.html>、<https://unibot.unitree.com/leaderboard.html>（检索日 2026-12-07）。
- 任务级官方数据：`tasks_v2/<slug>/info.json`，本轮逐个读取 32 个任务 JSON，拿到官方中英文名、难度、任务描述、评分点、泛化备注与示例 episode。
- 数据与接口：Hugging Face `unitreerobotics/unibot-v1-challenge-dataset`、`G1_Dex1_HangCup` 的 README/info.json；GitHub `unitreerobotics/unibot_submission`。
- 公开模型与论文：Spirit-v1.5、DreamZero、MolmoAct、GigaBrain-0.7、UnifoLM-WLA-1.0、GR00T/π0.5；以及抓取合成、MUCO、LiLo-VLA、RePlan-VLA、VLA+MPC、PACE-Bench 等。
- 原则：先核实、再推理；不可访问的规则文档明确标注为未知；不把占位数据当证据。

## 1. 必须修正的事实：榜单数字是占位样例

当前 `runs.html` 与 `leaderboard.html` 都显示“即将发布 Coming Soon”。更关键的是，页面源码明确注释：

> “The real, randomly-generated run records are rendered here purely to sit (blurred) behind the '运行记录即将公开' overlay.”
> “The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the '排行榜即将公开' overlay.”

也就是说，之前流传的 DreamZero 22.8%、Spirit 30.6%、MolmoAct 27.9%、GR00T 19.4% 等 8 条记录，是前端随机生成的占位样例，不是真实评测结果；完整榜单尚未发布。因此“榜首成功率不到 30%”目前不能作为已验证事实。这个修正很重要：它把策略从“追逐一个未知的 SOTA 数字”拉回到“围绕官方任务与评分结构做第一性优化”。

可验证的事实是：32 项任务、32,000 条演示、169 小时数据、G1 真机、平均成功率 + 步骤分综合排序、5 类泛化场景（位置变化、干扰物、桌面背景差异、未见物体、人为干扰）。规则文档在飞书，本轮访问受限（504 / tracking pixel），所以评分公式、外部数据/预训练模型政策、是否强制单 checkpoint 仍待确认。

## 2. 官方任务与评分结构：步骤分是强信号

从 32 个 `info.json` 可以还原出一套非常明确的评分结构：

- 每个任务满分 100，包含 2–5 个评分点；32 个任务合计 94 个评分点。
- 单个评分点通常为 20/25/30/40/50 分；没有超过 50 分的单步。
- 难度分布：容易 12 项、中等 12 项、困难 8 项。
- 大量任务的第一步就是“抓住/抓起/拿起”或“抓住后放入”，通常值 25–50 分。也就是说，**抓取不是前置动作，而是直接得分点**；即使后续失败，稳定的抓取/放置仍可能拿到可观的步骤分。

代表例子（官方 JSON）：

| 任务 | 评分点 | 分值 |
|---|---|---|
| HangCup 挂杯子 | 抓住杯把；挂到杯架标记位置 | 50 + 50 |
| DisconnectEthernet 拔网线 | 夹住网口再夹住网线；拔出网线 | 50 + 50 |
| PlugCharger 插插头 | 抓住插排；抓住插头；插入插排 | 30 + 30 + 40 |
| ArrangeTestTubes 整理试管 | 试管 1/2/3 放回指定位置 | 30 + 30 + 40 |
| FoldTowel 叠毛巾 | 挥正、上下对折、左折、右折、放到旁边 | 5 × 20 |
| ToolboxStorage 工具箱收纳 | 收 2 个工具、收完、盖盖、上锁 | 4 × 25 |
| SyringeWaterTransfer 针管转移 | 从大杯吸水；注入小杯 | 50 + 50 |
| RemovePinnedNote 移除便签 | 拔出所有工字钉并收纳；标签纸收纳 | 50 + 50 |

这条结构与“抓取位姿估计”灵感词高度同构：**抓取/放置位姿的质量直接决定第一段分数**。同时，94 个评分点意味着“部分完成”是可优化的：技能组合、进度判断、失败恢复和子目标排序都能转化为步骤分，而不只是最终成功率。

## 3. 数据与接口：能做什么、不能做什么

数据侧（Hugging Face）：

- LeRobot v3.0；4 路相机：`head_stereo_left/right`（README 明确为 rectified 双目）、`wrist_left/right`；480×640、30 fps、AV1。
- 单个任务约 1,000 条 episode（HangCup 为 1,043 条、194,564 帧）；总计约 32,000 条、169 小时。
- 状态含左右臂 7 维关节、夹爪、腿/腰、`left/right_ee_pose_gripper_base` 与 `_torso`（x,y,z,roll,pitch,yaw）、`state_torso`、`state_d435`；动作含关节、EE 位姿、base_command、pivot、夹爪命令。Dex1 夹爪范围 5.5–0.0（open → close）。
- 这意味着：**抓取锚点标签可以从 demo 自监督得到**——夹爪闭合时刻的 EE 位姿就是一次成功抓取；物体 mask 可由语言/分割模型获得；放置锚点可由任务语义 + demo 末段位姿得到。

接口侧（`unibot_submission`）：

- 一个 policy 类，暴露 metadata 与 `get_action(obs)`，返回 action chunk；控制空间 `joint` 或 `ee`；action 60 维；state 54/60 维；chunk ≤ 60。
- 观测含 4 路相机、左右 EE pose（4×4，base 系）、关节、语言指令；评测机从 8765 连续端口连接多台机器人，并监控延迟与动作统计。
- **不能做**：1 kHz 力矩控制、直接读关节电流/力传感器、依赖未提供的深度图、在评测期做在线训练。能做的是：chunk 级 EE 动作、异步推理、视觉/几何后处理、有限状态机与恢复。

## 4. 公开方案与可借鉴证据

由于榜单是占位，不能从 runs 推断真实排名。但公开模型与论文仍提供了可靠的技术坐标：

- **Spirit-v1.5**：Qwen3-VL-4B + DiT flow-matching action head，60 步 chunk，~150M frames / 200k+ trajectories，MIT 开源。强语言/物体泛化，但纯 RGB 端到端，无显式几何锚点。
- **DreamZero**：14B World Action Model，视频与动作联合 flow matching，150 ms/chunk、7 Hz 异步闭环。强动态预测，但算力/延迟重，且不直接给米制精度。
- **MolmoAct**：7B-D Action Reasoning Model，depth-aware perception tokens，可编辑空间轨迹计划。说明 3D/空间 token 有价值，但仍以端到端计划为主。
- **GigaBrain-0.7**：3.5B/4B，三系统（理解/预测/动作）路线；世界模型作为内部表征。
- **UnifoLM-WLA-1.0**：6B，~2,500 小时、64 任务、30 步 chunk @30 Hz，Unitree 域内模型，Apache 2.0；是最现实的 in-domain 基线/教师。
- **GR00T / π0.5**：强通用基线，但在真实桌面长程任务上仍受抓取、接触与恢复拖累。

近期论文给出的直接支撑：

- **Object Pose and Shape Estimation for Grasping: Does it Work?**（arXiv:2605.26944）：模块化“物体位姿/形状 + 对跖抓取采样”在 clutter/force closure 上可优于端到端抓取；但位姿/形状误差与遮挡仍是瓶颈。→ 抓取锚点应模块化、带置信度、失败可回退。
- **MUCO**（arXiv:2610.19913）：manipulation units + 可验证的 success/failure 条件 + 局部恢复；组合长程任务，不联合训练。→ 技能单元与验证门控有效，但我们要把多模型/注册表压进单 checkpoint。
- **LiLo-VLA**（arXiv:2602.21531）：把 transport 与 interaction 解耦，object-centric interaction，动态重规划与技能复用，真实 8 任务 85%。→ “运输 vs 交互”是最值得借鉴的技能切分。
- **RePlan-VLA**（arXiv:2611.23843）：progress-aware replanning，无需微调。→ 进度监控与重规划是长程刚需。
- **VLA + MPC**（Procedia CIRP 2026, DOI:10.1016/j.procir.2026.02.165）：MPC 把低频 VLA 动作精修为高频可行运动，改善平滑性与成功率。→ 测试时最优控制可行，但必须 chunk 级、低延迟。
- **PACE-Bench**（arXiv:2611.36256）：把失败归因到 Approach/Contact/Grasp/Stable Hold/Goal Completion；pre-grasp 与 post-grasp 都有显著贡献。→ 抓取前后要分别优化，不能只看最终成功。
- **SO-101 VLA benchmark**（arXiv:2606.08881）：真实低成本平台上的失败与恢复分析，抓取不稳定、接触误差、恢复能力不足是共性。→ 恢复与抓取质量是真实瓶颈。

综合判断：**结构化（几何锚点 + 技能 + 控制）有充分证据，但必须做成一个可部署 checkpoint，而不是多模型拼装。** 这正是本轮的差异化空间。

## 5. 三个灵感词的交叉：三个瓶颈、一个闭环

### 5.1 抓取位姿估计 → 几何锚点（Geometric Anchor）

- 目标：从 rectified 双目 + 腕部 RGB 得到语言条件的 6-DoF 抓取/放置位姿集合，带质量分与置信度。
- 方法：语言 grounding（开放词表检测/分割）→ 双目深度/点云 → 物体位姿/形状（类别级或开放集）→ 对跖采样 + 力闭合/碰撞/可达性评分 → 学习式残差精修；AnyGrasp/GraspVLA 作为 fallback。
- 标签：demo 中夹爪闭合时刻的 EE 位姿为正样本；平移/旋转扰动、错误物体、碰撞位姿为负样本；32k demo 足够做任务内自监督。
- 用途：作为 VLA 的 anchor tokens、作为技能终止条件、作为 MPC 的终端约束。**一个锚点，三处复用。**

### 5.2 技能组合 → 时间锚点（Temporal Anchor）

- 切分：transport（自由空间移动）与 interaction（抓取/放置/插入/旋转/拉链/折叠）分离；前者用 VLA chunk，后者用锚点 + 控制。
- 技能词表：APPROACH、GRASP、LIFT、MOVE、PLACE、INSERT、PULL、ROTATE、POUR、FOLD、ZIP、UNLOCK、CLOSE、HANDOVER。
- 组合：离线用夹爪状态、EE 速度、物体 mask/光流自动分段；在线用轻量 skill policy + 转移模型；每个技能有可观测的成功/失败条件。
- 验证与恢复：技能边界做视觉/本体验证；失败则局部重试、回退或换子目标；不做在线权重更新。
- 步骤分：进度头 + 子目标排序；独立子目标（水果、工具、杯子）按抓取置信度排序，先“落袋”高分易项，避免全盘失败。

### 5.3 最优控制 → 动态锚点（Dynamic Anchor）

- 在 EE 空间做短时域 MPPI/CEM：终端代价拉向抓取/放置锚点，约束碰撞、关节限位、平滑性与双臂相对位姿。
- 只对 interaction 阶段启用；transport 阶段直接用 VLA chunk，避免无谓延迟。
- 接触密集任务（插头、网线、针管、叠碗、拉链、开锁）用“对准—接触—螺旋/微扰搜索—插入”的合规控制；用腕部视觉与 EE 跟踪误差做成功/卡住判断。
- 双臂任务（拔网线、插插头、开锁、叠毛巾）用联合状态与相对位姿约束，而不是两只手各自为政。
- 关键约束：API 只给 chunk，所以 MPC 在 chunk 级（10–30 Hz）运行，不做 1 kHz 力矩环。

### 5.4 闭环

> 看 → 抓取/放置锚点 → 选技能 → VLA 出 nominal chunk → MPC 精修 → 验证进度 → 恢复/重规划

这条闭环把三个灵感词从“三个模块”变成“一个控制回路”：锚点提供空间目标，技能提供时间结构，MPC 提供可行且精确的运动。

## 6. 首轮候选创新点清单

评分：影响 / 新颖 / 可行 / 资源友好 / 风险可控，各 1–5；总分 25。

| ID | 创新点 | 影响 | 新颖 | 可行 | 资源 | 风险 | 总分 | 优先级 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| A1 | 双目几何抓取/放置锚点 + demo 自监督 + 置信度门控 | 5 | 4 | 5 | 4 | 4 | 22 | P0 |
| A2 | transport/interaction 解耦的单 checkpoint 技能 MoE | 5 | 4 | 4 | 4 | 4 | 21 | P0 |
| A3 | 验证门控的技能转移 + 进度头 + 局部恢复 | 5 | 4 | 4 | 5 | 4 | 22 | P0 |
| A4 | 锚点条件 EE-MPC（MPPI）精修接触密集阶段 | 4 | 4 | 3 | 4 | 3 | 18 | P1 |
| A5 | 面向 5 类泛化的定向数据引擎 | 4 | 3 | 4 | 3 | 3 | 17 | P1 |
| A6 | 独立子目标的分值感知排序（先易后难、先落袋） | 4 | 4 | 5 | 5 | 4 | 22 | P0 |
| A7 | 双臂相对位姿锚点 + 联合 MPC | 4 | 4 | 3 | 4 | 3 | 18 | P1 |
| A8 | best-of-K chunk + 锚点/进度验证器（测试时算力） | 3 | 3 | 4 | 4 | 4 | 18 | P2 |
| A9 | 轻量动态 verifier（关键点/占据预测，不做全视频） | 3 | 4 | 3 | 3 | 3 | 16 | P2 |
| A10 | 多端口异步 chunk 服务与延迟守卫 | 3 | 2 | 5 | 4 | 4 | 18 | P1 |

优先做 A1、A3、A6，再把 A2 作为承载结构；A4/A7 在接触密集任务上做增量；A5/A10 是工程底座；A8/A9 是后续增益。

## 7. 上一轮状态的继承与修剪

上一轮 `research.md` 里的 SC2M-5 / TEMPO-SCOPE / UniBot-V1 是一套很庞大的设计。本轮不全盘推倒，但必须修剪：

**保留**：单 checkpoint 多任务、action chunking、校准/进度头、多端口服务、安全回退、数据引擎、技能/角色思想的合理内核。

**修剪**：
- 1 kHz 关节力矩环 / CBF-QP / JOE 观测器：官方 API 只给 action chunk，没有力矩/力传感接口，无法落地。
- 评测期在线学习 / 贝叶斯排行榜更新：规则未确认，且对比赛公平性风险高；本轮不做。
- 未证实的 F16–F18（0.05° 编码器噪声、无腕部 F/T、1 ms 延迟、任务四属性、9/32 长尾 <50 演示等）：以官方接口/公开数据为准，降级为待验证假设。
- Scene-Ont / 场景 GMM / 5-role 堆叠：缺少可观测元数据与数据支撑，先不做。
- 多模型 capability registry：与“单模型提交”精神冲突；改为单 checkpoint 内的技能头。

修剪不是否定上一轮，而是把“算法堆叠”收敛为“可参赛的最小闭环”。

## 8. 本轮下注

**最值得押注：把抓取/放置位姿作为第一等公民，嵌入单 checkpoint 的 transport/interaction 技能组合，并用 chunk 级 EE-MPC 精修接触阶段；先优化“可观测的步骤分”，再追求最终成功率。**

一句话：*用几何锚点拿稳前 50 分，用技能与恢复拿全剩余分，用 MPC 把最后一厘米做对。*

下一轮建议：在 4 个代表任务上做最小原型——HangCup（抓取+悬挂）、DisconnectEthernet（双臂+拔插）、FoldTowel（变形物+多步）、PlugCharger（精密插入）；先验证锚点准确率、技能边界、步骤分和 p99 延迟，再扩展到 32 任务。

## 9. 来源与检索日期

| 来源 | 用途 | 链接 | 检索日 |
|---|---|---|---|
| UniBot 官网 | 赛事定位、入口 | https://unibot.unitree.com/ | 2026-12-07 |
| Challenges 页 | 32 任务、32,000 episodes、169h、评分排序 | https://unibot.unitree.com/challenges.html | 2026-12-07 |
| 任务 JSON（示例） | 官方任务名/描述/评分点/泛化备注 | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json | 2026-12-07 |
| Runs 页 | 占位数据说明、Coming Soon | https://unibot.unitree.com/runs.html | 2026-12-07 |
| Leaderboard 页 | 占位数据说明、Coming Soon | https://unibot.unitree.com/leaderboard.html | 2026-12-07 |
| HF 数据集集合 | 32 任务数据 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-07 |
| HF HangCup 数据卡 | 传感器/状态/动作/EE pose/夹爪 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-07 |
| GitHub 提交仓库 | policy API/60 维 action/4 相机/端口 | https://github.com/unitreerobotics/unibot_submission | 2026-12-07 |
| Spirit-v1.5 | 开源 VLA 基线 | https://github.com/Spirit-AI-Team/spirit-v1.5 | 2026-12-07 |
| DreamZero | WAM 基线 | https://dreamzero0.github.io/ | 2026-12-07 |
| MolmoAct | 3D-aware ARM | https://arxiv.org/html/2508.07917v3 | 2026-12-07 |
| GigaBrain-0.7 | 三系统模型 | https://arxiv.org/html/2608.15875 | 2026-12-07 |
| UnifoLM-WLA-1.0 | Unitree 域内基线 | https://github.com/unitreerobotics/unifolm-wla | 2026-12-07 |
| Object Pose/Shape for Grasping | 模块化抓取证据 | https://arxiv.org/abs/2605.26944 | 2026-12-07 |
| MUCO | 技能单元/验证/恢复 | https://arxiv.org/abs/2610.19913 | 2026-12-07 |
| LiLo-VLA | transport/interaction 解耦 | https://arxiv.org/abs/2602.21531 | 2026-12-07 |
| RePlan-VLA | 进度感知重规划 | https://arxiv.org/abs/2611.23843 | 2026-12-07 |
| VLA + MPC | 测试时控制精修 | https://doi.org/10.1016/j.procir.2026.02.165 | 2026-12-07 |
| PACE-Bench | 阶段归因 | https://arxiv.org/abs/2611.36256 | 2026-12-07 |
| SO-101 benchmark | 真实失败/恢复分析 | https://arxiv.org/abs/2606.08881 | 2026-12-07 |
| 36kr/ifeng 报道 | 赛事背景与 5 类泛化 | https://tech.ifeng.com/c/8ueO0H1KMK7 | 2026-12-07 |
<!-- IDEA:END -->
