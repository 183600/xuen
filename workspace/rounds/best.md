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
# GSC-V3：SCALE + MuJoCo 前置验证环 + 云边分层服务 + 群体并行工程

> 产物版本：GSC-V3｜日期：2026-12-07｜平台：Unitree G1 / UniBot-V1（32 任务 / 94 评分点 / 3200 分）
> 继承：GSC-V2（SCALE 的 G-HSM 自动机、双账本、分值感知 SMDP、U-CARD 全部保留）；本轮新增 C1–C6 六个模块。
> 一句话：把 MuJoCo 从"玩具仿真"改造成"提交前评测机"，把"状态预算"从单机参数配置升级为云边拓扑，把 N 端口评测做成带前缀缓存的连续批处理——**SCALE 的大脑不变，感官、神经与血管全部升级**。

## 0. 结论先行

1. **评测协议已经开源到可复刻**：`example_env.py` 的验证器清单（token/hmac、obs_delta_indices ≤0 严格递增、language=[0]、image_resize 键联动、action 逐键 shape/dtype）可以源码级继承；把其中"零张量观测"换成 MuJoCo 状态与渲染，就得到 DT-Harness——一台提交前的评测机（C1）。
2. **chunk 执行前多一道物理守卫**：SBE 在轻量孪生里前向模拟候选 chunk，专抓感知守卫会漏的撞桌/掉物/越界（C2）。
3. **"状态决定算力"升级为拓扑**：账本与快环常驻边缘（断云可安全收尾），重脑在云；VOI 判据决定何时等云，五级阶梯决定何时降级（C3）。
4. **N 端口是群体系统**：连续批处理 + 跨端口静态前缀 KV 缓存 + 严格 episode 状态隔离（C4）；训练期用 MJX 虚拟机群并行采失败数据（C5）。
5. **宿主模型双轨**：政策允许则 UnifoLM-VLA-0 微调，不允许则 SmolVLA 级自建；SCALE 头同构，切换成本 ≤1 周（C6）。
6. 第 2 轮核心结论不变：94 个评分点编译成守卫自动机，双账本 \(L^+/L^-\) 处理可逆分数，分值感知 SMDP 做调度——本轮所有新模块都是为这个大脑服务的。

## 1. 事实基线（本轮核实，检索日 2026-12-07）

### 1.1 官方规则与接口（README v2，pushed 2026-08-21，本轮无变化）

| 项目 | 事实 |
|---|---|
| 接口 | 单 policy 类：`metadata` 属性 + `get_action(obs)` + `reset()` |
| control_space | `joint`（7+7 臂 + 1+1 夹爪 + 7 pivot）或 `ee`（6+6 pose + …），互斥 |
| 相机 | `cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`，480×640×3 uint8 RGB |
| 状态 | 双臂各 7、EE pose 各 6（xyz+rpy）、夹爪各 1、lower_body 15、language 字符串 |
| obs_delta_indices | 键决定发送哪些观测；值决定时序堆叠；offset ≤0、严格递增；language 必须 `[0]` |
| image_resize | 键必须同时在 obs_delta_indices；值 `[h,w]` 正整数；缺省保持 480×640 |
| action_chunk_size | int ≥1；每个 action 数组 shape `(T_a, *per_frame)`；float32 |
| token | metadata 与每步 `meta.token` 双重校验（hmac） |
| 部署 | 选手自托管；N 台机器人 N 个连续端口自 8765 起，N 由官方公布；允许共享后端，但必须并发处理 + 状态隔离 |
| 监控 | 每步延迟与波动、动作统计规律被记录，可能随成绩展示并用于可信度评估 |
| 生态 | N 端口实例可分布多机，但全部端口须从外网可达 |

### 1.2 官方评测桩 `example_env.py` 的验证器规格（TwinEnv 的继承清单）

```
metadata 校验：
  token == UNIBOT_SUBMISSION_TOKEN (hmac.compare_digest)
  obs_delta_indices 非空 dict；键 ∈ OBSERVATION_SPEC；offsets 全 int、≤0、严格递增
  observation.language 的 offsets == [0]；末位非 0 → warning
  image_resize：键 ∈ 图像键 且 键 ∈ obs_delta_indices；值 = [h,w] 正整数
  action_chunk_size：type int 且 >0
  control_space ∈ {"joint","ee"}

action 校验（每步）：
  meta.token hmac 校验
  键集合 == action_spec（缺失/未知键都报错）
  每个数组：np.ndarray、shape == (T_a, *per_frame)、dtype == float32

观测生成：get_observation() 目前返回按 metadata 形状的全零张量 + DEFAULT_LANGUAGE
```

其余文件：`run_client.py`（评测器客户端镜像）、`run_server.py`（服务端入口）、`policy/web_policy.py` + msgpack-NumPy 适配器、`requirements.txt`（numpy/msgpack/websockets/Pillow）。

### 1.3 数据生态（HF API，2026-12-07）

- 全库 262 个数据集，200 个自 2026-10 起更新；
- UniBot-V1 的 32 任务数据：`G1_Dex1_<EnglishName>`，2026-10-14 统一上传；
- 2026-11-07~11-20 新增约 39 个新 Dex1 任务数据（Jigsaw_Puzzle、Catch_Fish、Inflate_Basketball、Assemble_Mouse、Mix_Drinks、Sort_The_Pills 等）→ **V2 扩展信号**；
- `G1_Dex1_DualRobot_Clean_Table`：200 eps、30 Hz、640×480、"Collaborate with a nearby partner to tidy the table"；另有 `G1_Dex1_Two_Robot_Clean_Table_Left/Right`；
- `G1_WBT_*`（全身移动操作）、`R1_Dex1_*`（另一机型）、`G1_WBT_SMPL_*`（重定向）、`unitree_sim_isaaclab_usds`（Isaac Lab 仿真数据，2026-12-03 更新）。

### 1.4 UnifoLM-VLA-0（Unitree 官方，2026-01-29 开源）

Qwen2.5-VL-7B 底座 + action head；动作 chunk + 前向/逆向动力学统一建模；LIBERO 平均 98.7（官方自报）；G1 真机 12 类任务单 checkpoint；权重 `UnifoLM-VLA-Base`（自家 G1_Dex1 数据微调）、`UnifoLM-VLA-LIBERO`、`UnifoLM-VLM-Base`。

### 1.5 MuJoCo 资产

- menagerie `unitree_g1/`：`g1.xml`(29dof)、`g1_mjx.xml`（调好碰撞对/PD 增益）、`g1_with_hands.xml`、`scene_mjx.xml`；已 sim-to-real 到 MuJoCo Playground（Zakka et al., arXiv:2502.08844）；
- MuJoCo Playground 无 G1 桌面双臂操作环境 → 场景自建；
- menagerie 无 unitree_dex1 → Dex1 平行夹爪自建简化 MJCF。

### 1.6 仍未确认（按双假设稳健设计）

评分语义（过程 vs 终态）、单任务时间预算、评测控制频率、机器人台数 N、预训练模型/外部数据政策、部署位置与网络约束。

## 2. 系统总览

```
┌─────────────────────────── 离线环（提交前）───────────────────────────┐
│  C1 DT-Harness                                                      │
│   ├ TwinEnv = ExampleEnv(官方验证器，源码级继承) + MuJoCo obs + 评分代理  │
│   ├ 官方调用器仿真器（延迟/抖动/丢帧/乱序/reset 风暴/并发注入）             │
│   ├ N 端口调度器 + 30 min soak + U-CARD CI                            │
│   └ E0 元数据 sweep 自动化（chunk/分辨率/相机/堆叠）                      │
├─────────────────────────── 训练环 ────────────────────────────────────┤
│  C5 MJX 失败工厂（并行孪生环境 × 域随机化）→ verifier 负样本 / 恢复数据     │
│  C6 宿主双轨：UnifoLM-VLA-0（轨A）/ SmolVLA 自建（轨B）+ SCALE 头          │
├─────────────────────────── 在线环（评测期）───────────────────────────┤
│  边缘（必须常驻）：快环执行、U3 安全滤波、SBE-L0、双账本+G-HSM、            │
│                    蒸馏学生策略、观测缓冲、端口状态                        │
│  云（尽量）：VLM/verifier 全量、SMDP 重规划、Pareto 表、SBE-L1            │
│  C3 VOI 升级判据 ⇄ 五级降级阶梯；C4 N 端口批处理 + 前缀 KV 缓存 + 隔离      │
└──────────────────────────────────────────────────────────────────────┘
```

三环共用一个**任务无关编译器**（B6 深化）：`info.json → 自动机模板 + 技能图 + 孪生场景模板 + 评分代理`。V1 的 32 任务与 V2 的候选任务走同一条编译管线。

## 3. C1 DT-Harness：提交前评测机（深化 B5）

### 3.1 架构：TwinEnv 是 ExampleEnv 的严格超集

```python
class TwinEnv(ExampleEnv):                     # 官方验证器原样继承
    def __init__(self, metadata, twin_scene, fault_model, score_proxy):
        super().__init__(metadata)             # 全部 U0 校验不变
        self.mj_model = load_mjcf(twin_scene)  # menagerie G1 + Dex1 夹爪 + 任务场景
        self.faults = fault_model              # 延迟/抖动/丢帧/乱序/相机掉线/NaN/并发
        self.score = score_proxy               # 94 评分点的代理判定器
    def reset(self):
        obs = super().reset()
        self.mj_reset(twin_scene.episode_init) # 从 info.json/数据集首帧分布采样
        return self.render_like_unibot(obs)
    def step(self, action):
        super().step(action)                   # 官方 action 校验先行
        self.mj_step_chunk(action)             # 孪生前向
        self.faults.perturb()                  # 注入观测故障
        return self.render_like_unibot(...)
```

关键设计约束：**生产评测器能拒绝的，TwinEnv 必须先拒绝**（验证器源码级继承，不重写）。评测器不能拒绝但 TwinEnv 拒绝的（如物理越界），记录为"孪生扩展校验"，不阻塞提交。

### 3.2 任务孪生构建流水线

1. **资产**：menagerie `g1_mjx.xml`（29dof，已 sim-to-real）+ 自建 Dex1 夹爪 MJCF（单自由度开合 + 指尖接触几何）+ 桌面/道具场景模板；
2. **任务参数化**：编译器从 `info.json` 生成场景——物体集合、目标区、干扰物槽位、初始位姿分布（从该任务官方数据集的 episode 首帧统计）；
3. **标定**：重放官方 demo（LeRobot parquet，30 Hz 关节/EE/图像），最小化 EE 轨迹误差（PD 增益、摩擦、接触参数拟合）；
4. **保真度分级**：

| 级别 | 内容 | 适用 | 孪生成本 |
|---|---|---|---|
| L0 | 几何/运动学（FD/IK + 碰撞查询，无动力学） | 全部 32 任务（协议级） | 低 |
| L1 | 刚体动力学 + 接触 | 估约 20/32 任务（HangCup、PlugCharger、ArrangeTestTubes、FruitCollection、ConveyorSorting、PackPhone 等） | 中 |
| L2 | 形变体代理（布料/线缆简化模型） | FoldTowel、DisconnectEthernet、ZipUp 等约 1/3 任务 | 高，先只做几何级 |
| L3 | 真机 | 评测日 | — |

（比例为本轮估计，E9 实测修订。）

### 3.3 官方调用器仿真器（协议之外的 10%）

注入矩阵（对齐 U-CARD 的 U1/U2/U7）：

| 注入 | 分布/方式 | 验收 |
|---|---|---|
| 网络 RTT | base + lognormal 抖动，可配 p50/p99 | p99 超预算时触发降级阶梯 |
| 丢帧/乱序/过期帧 | 概率注入 | 不崩溃、账本不重复更新 |
| 相机掉线 | 单路全黑/冻结 1–3 s | 降级到其他相机或安全 hold |
| NaN/极值/错误分辨率 | 随机字段 | U0 拒绝或安全 hold |
| reset 风暴 | episode 中途 reset、并发 reset | 队列清空、账本重置、无串扰 |
| 并发端口 | 1/2/4/8/16 端口同时跑 | p99 增幅 ≤20%、零串扰 |
| token 错误 | 错值/缺失/过期 | 每步被拒、服务不挂 |

### 3.4 四个用途

1. **全协议 dry run**：提交前跑 `run_client` 同款客户端 + TwinEnv，U0/U1/U2 全绿才允许冻结 checkpoint；
2. **verifier 数据自动标注**：在孪生里脚本化触发"干扰物碰倒目标、物体被移走、夹持滑落"，观测与评分点有效性标签同步生成（C5 共用）；
3. **守卫阈值离线标定**：G-HSM 每条守卫的阈值在孪生分布上做 ROC，选代价敏感工作点；
4. **E0 元数据 sweep 自动化**：chunk {1,4,8,16} × 分辨率 {240p,320p,480p} × 相机 {2,4} × joint/ee，全自动出 Pareto 表。

## 4. C2 SBE：simulate-before-execute 物理守卫滤波

### 4.1 定义

对候选动作块 \(a_{t:t+T}\)（\(T=T_a\)），在轻量孪生 \(\mathcal{M}_s\) 中前向：

\[
x'_{t+i+1}=\mathrm{Sim}(x'_{t+i},a_{t+i}),\qquad x'_t=\hat x_t(\text{当前观测的孪生估计})
\]

守卫集合

\[
G_{\text{SBE}}=\{\text{无手臂-桌面/躯干自碰},\ \text{EE 漂移}<\varepsilon,\ \text{夹持物接触持续},\ \text{关节限位内}\}.
\]

执行滤波：

\[
a^{\text{exec}}=\begin{cases}
a,& \mathrm{Sim}(a)\models G_{\text{SBE}}\\
\mathrm{fallback}(a),& \text{否则（延长上块静止段 / 降速重试 / 安全停，并唤醒慢环）}
\end{cases}
\]

只做 Reject/Pass，不在环内优化轨迹——延迟优先。

### 4.2 两级实现

| 级 | 内容 | 预算 | 启用 |
|---|---|---|---|
| SBE-L0 | FD/IK + 几何碰撞查询（无动力学积分） | <1 ms | 常开（边缘） |
| SBE-L1 | 刚体动力学 8 步前向（MJCF 已调 PD） | <10 ms（E10 实测，不达标则只保 L0） | 接触/插入/悬挂态（云端或边缘强机） |

### 4.3 与 U3 的关系

数值层（限幅/限速/工作空间）必做且便宜；SBE 是**语义层**（动作意图是否违反任务守卫）。两层独立，任一拒绝即回退。SBE 不替代 U3，U3 不豁免 SBE。

### 4.4 已知失配与期望收益（合成参数示意，E10 实测为准）

官方机器人低层控制器增益未知 → 孪生的动力学预测只用于 gross-error 检测（阈值宽松），不做精确轨迹预测。设单 chunk 危险概率 \(q=0.15\)、L0 检出率 \(d=0.9\)、单次危险的平均分损失 \(l=15\)（掉落导致评分点丢失 + 恢复耗时）、回退成本 \(c_f=0.3\) 分、误拒成本 \(c_{fp}=0.2\) 分：

\[
\mathrm{EV}_{\text{SBE}}=q\,d\,(l-c_f)-(1-q)\,c_{fp}\approx 0.15\times0.9\times14.7-0.17\approx1.8\ \text{分/任务}.
\]

只要 \(qd(l-c_f)>(1-q)c_{fp}\)，SBE 净赚；失配只降低 \(d\)，阈值调宽可保 \(d\) 高而 \(c_{fp}\) 低。

## 5. C3 CES：云边分层服务（深化 B7）

### 5.1 职责矩阵

| 组件 | 位置 | 理由 |
|---|---|---|
| 快环执行、U3 安全滤波、SBE-L0 | **边缘（必须）** | <5 ms 级；断云不可失能 |
| 双账本 + G-HSM 状态 + episode 上下文 | **边缘（必须）** | 账本是轻量符号状态；断云仍能审计与安全收尾 |
| 蒸馏学生策略（小模型，INT8） | **边缘（必须）** | 断云时的保底动作来源 |
| VLM/verifier 全量、SMDP 重规划、Pareto 表 | 云 | 重算力，允许秒级陈旧 |
| SBE-L1 | 云或边缘强机 | 10 ms 级，视算力 |

### 5.2 边↔云接口

- 每 chunk 一次：edge → cloud 发"状态摘要"（账本向量 + 关键帧 + 自动机状态）；cloud → edge 回 `{option, 预算, 候选 chunk（可选投机 k 个）}`；
- 投机式动作流：云提前生成 k 个候选 chunk，边按守卫 + SBE-L0 现场选择——把云延迟藏进 chunk 执行窗口；
- 断云时：edge 以学生策略 + 自动机默认技能继续；云恢复后账本对账（账本一直在边，无状态丢失）。

### 5.3 VOI 升级判据（何时值得等云）

\[
\text{等云}\iff w_i\,(p_{\text{cloud}}-p_{\text{edge}})-\lambda_t\,\mathbb{E}[T_{\text{wait}}]-\lambda_r(1-p_{\text{cloud}})\,r_{\text{loss}}>0.
\]

默认策略：接触/插入/悬挂态等云（\(w_i\) 高），运输/审计态不等（省 \(T_{\text{wait}}\)）。

### 5.4 五级降级阶梯

| 级 | 触发 | 行为 |
|---|---|---|
| L1 | 正常 | 云+边全功能 |
| L2 | 云 p99 超阈值 | edge-only + 异步补验（结果回来只更新账本，不追改已执行动作） |
| L3 | 断云 >2 s | 学生策略 + 自动机默认技能 + 审计收紧（降低 AUDIT 频率，保安全收尾） |
| L4 | GPU 过载/队列积压 | 降分辨率 → 减专家 → 降 flow 步数 |
| L5 | 安全事件 | override + hold；事件驱动回升（带滞回，防振荡） |

每次降级/回升写入日志（U5），事后在 DT-Harness 里重放验证。

### 5.5 部署未知的三配置策略

全云 / 全边（单 4090 或 Jetson 级）/ 云边混合——**三种配置都必须通过 U-CARD**；若官方网络环境只允许单机可达，退化全边。先例参考：双系统（System 1/System 2）架构与 split computing/early-exit 文献（公开资料，本轮未复核具体数字）。

## 6. C4 群体服务工程（多机器人 · 评测期）

### 6.1 N 端口"一图多户"

- **连续批处理**：N 个端口的 `get_action` 请求汇入共享推理后端（类 vLLM continuous batching）；每端口独立队列 + 独立锁；请求级超时隔离；
- **前缀 KV 缓存（跨端口静态共享）**：同一 submission 的所有 episode 共享**静态**前缀——系统提示、任务指令文本、元数据常量。估算（示意，E12 实测）：

\[
\mathrm{KV}_{\text{bytes}}\approx 2\,n_{\text{layers}}\,n_{\text{kv}}\,d_{\text{head}}\,b\,(T_{\text{pfx}}+T_{\text{ctx}})
\]

7B 级模型（32 层、GQA 4 kv×128、fp16）：每 token ≈ 64 KB；静态前缀 512 token ≈ 32 MB/端口；4 路相机视觉 token ≈ 1600 token ≈ 100 MB/端口；N=4 时共享前缀节省 ~100 MB 且省去重复预填充计算；
- **隔离红线**：账本、自动机状态、观测缓冲、RNG **绝不跨端口**；`reset` 幂等；只缓存静态内容并在提交文档中声明，避免被误判为跨 episode 信息共享（规则风险）；
- **容错**：单端口崩溃不影响其他端口；watchdog 重启；端口级延迟/队列/动作统计日志（对齐官方监控口径）。

### 6.2 队列延迟模型（M/M/1 近似，示意）

服务率 \(\mu\) chunk/s、到达率 \(\lambda=N\cdot f_{\text{call}}\)：利用率 \(\rho=\lambda/\mu\le0.6\) 保 p99 有界；\(\rho>0.8\) 时 p99 呈指数恶化 → 触发 L4 降级。N 的实际值未知，按 1/2/4/8/16 全部压测。

### 6.3 明确不做

跨端口信息共享（违规 + 无益）；per-port 差异化采样（每任务 10 次评分全计，无选择效应，方差反而有害）。

## 7. C5 MJX 失败工厂（多机器人 · 训练期）

- 单 A100 上以 MJX 并行 P 个 G1 孪生环境（`g1_mjx.xml` 已适配），按四任务原型（独立收集 / 顺序装配 / 可逆状态 / 动态对抗）分 Population 做轻量 PBT；
- 域随机化对齐官方 5 类泛化：物体初始位姿（位置）、干扰物（干扰物）、桌面纹理与光照（背景）、未训物体替换（未见物体）、脚本化人手扰动（人为干扰）；
- 产出三类数据：① verifier 负样本（失败前兆观测 → 标签）；② 恢复数据（RETRY/REANCHOR/REGRASP/BACKTRACK 轨迹）；③ 守卫阈值分布（每条守卫在孪生上的 ROC）；
- 真机/孪生混合比与伪影过滤：孪生图像与真机图像分布差异大 → **视觉通道不直接用孪生像素训练主干**，主要用于 verifier 的状态通道（关节/EE/夹爪）与守卫标定；图像侧用"孪生状态 + 真机渲染风格迁移"或仅用真机数据（E13 消融决定）。

## 8. C6 宿主模型双轨

| | 轨 A（预训练允许） | 轨 B（预训练不允许） |
|---|---|---|
| 底座 | UnifoLM-VLA-0（或 UnifoLM-VLM-Base）微调 | SmolVLA 级自建（共享主干 + flow action expert） |
| SCALE 头 | verifier / 评分点有效性 / 剩余时间 / 技能分类——同构 | 同构 |
| 附加目标 | 复用其前向/逆向动力学头 → "下一帧世界 + 评分点有效性"联合预测（world model 挂钩） | 轻量 forward head 蒸馏 |
| 稀疏执行（B2 并入） | 技能条件 top-1/top-2 专家 + 状态预算采样 | 同构，规模更小 |
| 切换成本 | 共享：数据管线、自动机编译器、verifier 训练协议、U-CARD——≤1 周 | 同左 |

W1 行动项：向主办方书面确认三问——预训练模型政策、官方数据超集（WBT/双机器人/R1/Sim）可否用于训练、部署位置与网络约束。

## 9. 形式化补充

继承 GSC-V2 的双账本、守卫转移、SMDP、有界恢复公式（不重复）。本轮新增：

- **SBE 滤波**（§4.1）；
- **VOI 升级判据**（§5.3）；
- **批处理队列**（§6.2）；
- **KV 显存**（§6.1）；
- **孪生校准目标**：重放官方 demo，最小化 \(\sum_t\|\mathrm{EE}^{\text{twin}}_t-\mathrm{EE}^{\text{demo}}_t\|\)，L1 级目标 EE RMSE < 2 cm（E9）。

## 10. 实验矩阵（继承 E0–E8，新增 E9–E14）

| ID | 实验 | 变量 | 主要指标 | 通过标准 |
|---|---|---|---|---|
| E9 | 孪生保真 | L0/L1/L2 分级；demo 重放标定 | EE RMSE、图像分布距离、协议通过率 | L1 EE RMSE <2 cm；协议 100% |
| E10 | SBE | L0/L1 开关、阈值 | 危险检出率/误拒率/延迟 | 检出 ≥85%、误拒 ≤5%、L0 <1 ms |
| E11 | 降级阶梯 | 云断连/延迟注入 | 各级下成功率与分数损失 | L3 损失 ≤10%、账本零丢失 |
| E12 | N 端口 | 1/2/4/8/16 端口 30 min | p99 增幅、串扰、崩溃 | p99 +≤20%、0 串扰 |
| E13 | MJX 工厂 | 纯真数据 vs +孪生数据 | verifier AUROC / 失败召回 | AUROC +0.05 或召回 +10 pt |
| E14 | 底座 | 轨 A vs 轨 B | 5 任务子集步骤分/成功率/延迟 | 取 U-CARD 通过者中分高者 |

（E0 接口 sweep、E1 基线、E2 verifier 校准、E3 双账本、E4 稀疏专家、E5 anytime、E6 U-CARD 故障注入、E7 多端口 soak、E8 全任务——沿用 GSC-V2 定义，其中 E6/E7 改由 DT-Harness 自动执行。）

## 11. 风险表（更新）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 形变体孪生失真 | C1/C5 覆盖 ~1/3 任务受限 | 刚体子集先行；形变体只做 L0/L2 | 真机失败数据为主 |
| SBE 控制器失配 | 动力学预测偏 | 只抓 gross error、阈值宽松 | 只保 SBE-L0 |
| 部署位置政策 | C3 拓扑不可用 | 三配置全过 U-CARD | 全边单机 |
| UnifoLM-VLA-0 政策 | 轨 A 违规 | 双轨并行至确认 | 轨 B |
| 前缀缓存被误判 | 可信度风险 | 只缓存静态内容 + 文档声明 | 关闭缓存 |
| MJX 无形变体/桌面环境 | C5 覆盖面 | 自建场景 + 刚体子集 | 真机数据增广 |
| 官方评分语义未知 | 账本权重错 | 双账本双语义评估 | 保守 ρ=0 |
| verifier 误判 | 错误转移 | 校准/滞回/物理守卫兜底 + SBE | 收紧阈值 |
| 硬件不足 | 训练/推理受限 | INT8/蒸馏/降分辨率 | 更小底座 |

## 12. 路线图（8 周调整版）

| 周 | 目标 | 相对 V2 的变化 |
|---|---|---|
| W1 | 基线复现 + **DT-Harness 骨架**（TwinEnv 继承官方验证器）+ 政策三问 | 新增 harness 先行；向主办方发确认函 |
| W2 | 任务无关编译器 + **孪生场景生成与 L1 标定** | 编译器同时产出自动机与孪生场景 |
| W3 | G-HSM + 双账本闭环（HangCup/FoldTowel），守卫阈值在孪生上标定 | 标定从真机移到孪生 |
| W4 | 双臂接触 + 恢复价值头；**SBE-L0 上线** | 新增 SBE |
| W5 | 稀疏专家 + anytime 蒸馏；**MJX 工厂第一批数据** | 新增 C5 |
| W6 | **CES 云边三配置 + 五级降级** + N 端口批处理/前缀缓存 | 双环升级为拓扑 |
| W7 | 全任务训练 + E9–E14 消融 | 新增实验 |
| W8 | 冻结/提交/远程 dry run（DT-Harness 最后一遍全绿才交） | 冻结门槛 CI 化 |

## 13. 与近邻工作的差异

| 工作 | 它做了什么 | GSC-V3 的不同 |
|---|---|---|
| PGX / EmbodiedSkills / VLA-Corrector / ProbeAct | 状态机 + 技能 + 验证恢复 | 评分点编译、双账本、可逆审计、分值调度（GSC-V2 已述，继续成立） |
| SMP / SmolVLA-MoE / CoRE-VLA | 条件计算降延迟 | 路由由符号状态硬约束 + 状态条件预算 |
| MuJoCo Playground (arXiv:2502.08844) | G1 资产 + sim-to-real + 并行 RL | 我们不用它训练策略，而用它**复刻评测协议与动力学守卫**；官方桩级验证器继承是新的 |
| UnifoLM-VLA-0 | Unitree 官方通才 VLA | 它是基线/底座；我们把 verifier/账本/自动机/群体工程作为"系统差"挂在任何底座上 |
| 双系统（S1/S2）与 split computing | 分层推理先例 | 加了账本常驻边缘 + VOI 升级判据 + 降级阶梯 + 与官方延迟监控对齐 |
| vLLM 类推理系统 | 连续批处理 + 前缀缓存 | 迁移到"N 机器人评测端口"场景，加 episode 状态隔离红线 |
| VLALagBench / VLA-HWBench | 延迟/部署评估 | 评估变成 CI 门槛（DT-Harness 自动执行 U-CARD） |

一句话差异：**别人把仿真当训练场、把部署当事后工程；我们把官方评测协议 + 仿真当"提交前评测机"，把部署当记分维度。**

## 14. 来源（检索日 2026-12-07）

### 官方
- UniBot 主页/Challenges/Runs/Leaderboard：<https://unibot.unitree.com/>、`/challenges.html`、`/runs.html`、`/leaderboard.html`
- 提交仓库（README v2、example_env.py、run_client.py、policy/）：<https://github.com/unitreerobotics/unibot_submission>
- 数据集全列表（HF API，262 个）：<https://huggingface.co/api/datasets?author=unitreerobotics>
- 双机器人数据卡：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DualRobot_Clean_Table>
- UnifoLM-VLA-0 项目页：<https://unigen-x.github.io/unifolm-vla.github.io/>；仓库：<https://github.com/unitreerobotics/unifolm-vla>
- 参赛手册（中/英，评分公式与政策条款仍未完整获取）：<https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh>、<https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh>

### 仿真与系统
- MuJoCo Playground（Zakka et al. 2025）：<https://arxiv.org/abs/2502.08844>（经 menagerie unitree_g1 README bibtex 确认）
- MuJoCo menagerie unitree_g1：<https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1>
- MuJoCo Playground 仓库：<https://github.com/google-deepmind/mujoco_playground>

### 继承文献（第 2 轮已核，本轮未变）
- PGX、EmbodiedSkills、VLA-Corrector、ProbeAct、MUCO、SMP、SmolVLA-MoE、CoRE-VLA、SafeRoute-MoE、VLALagBench、VLA-HWBench、IndustrialVLA-Bench（链接见第 2 轮清单）

> 注：UnifoLM-VLA-0 的 LIBERO 数字为官方自报；SBE/批处理/显存算式中的数值均为合成示意，以 E9–E14 实测为准；双系统与 split computing 文献为公开资料，本轮未复核具体数字。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 第 3 轮研究日志：MuJoCo 孪生、云边分层与群体并行的交叉

> 轮次：2026-12-07｜灵感词：MuJoCo、云边协同、多机器人协作
> 对象：Unitree UniBot World Challenge（UniBot-V1，Unitree G1，32 项真实桌面任务）
> 结论先行：本轮不推翻第 2 轮的 SCALE，而是为它装上三件与灵感词对应的新装备：
> (1) **MuJoCo 当仪器、不当训练器**——DT-Harness 把官方评测协议 + 任务孪生做成"提交前评测机"，SBE 把 chunk 执行前的守卫检查从感知判据升级为动力学判据；
> (2) **云边协同把"状态决定算力"落到物理拓扑**——账本与快环常驻边缘，重脑在云，按 VOI 升级、按阶梯降级；
> (3) **多机器人协作翻译为群体工程**——评测期 N 端口批处理与前缀缓存，训练期 MJX 虚拟机群。
> 同时，UnifoLM-VLA-0 与官方数据超集的发现让"宿主模型"问题第一次有了明确答案：差异化不在底座，在系统。

## 0. 本轮检索与核查方法

全部检索日 2026-12-07。来源：

- 官方站四页：`unibot.unitree.com/`（首页）、`challenges.html`、`runs.html`、`leaderboard.html`；
- GitHub `unitreerobotics/unibot_submission`：仓库元数据（default_branch=main，pushed_at=2026-08-21）、README v2 全文、`example/example_env.py`（189 行全文）、`example/run_client.py`、`policy/` 目录清单；
- Hugging Face API：`unitreerobotics` 名下全部 262 个数据集列表与更新时间；`G1_Dex1_DualRobot_Clean_Table` 数据卡；UnifoLM-VLA-0 项目页与 GitHub README；
- MuJoCo 资产：`google-deepmind/mujoco_menagerie` 的 `unitree_g1/`（文件清单 + README + MJX 说明）、`google-deepmind/mujoco_playground` README；
- arXiv：MuJoCo Playground = arXiv:2502.08844（经 menagerie README 的 bibtex 引文确认）。

原则同前：先核实、再推理；占位榜单不当证据；无法确认的规则明确标注未知；自报数字标注"官方自报"。

## 1. 事实基线更新（相对第 2 轮的新证据）

### 1.1 榜单仍是占位（再次确认）

`runs.html` 与 `leaderboard.html` 仍显示"即将发布 Coming Soon"。任务描述、提交流程（注册→登记模型→预约测试→本地部署 API→平台连接真机测试→自动计分上榜）与第 2 轮一致。**"榜首成功率不到 30%"连续第二轮无法核实**，继续不作为设计输入。

### 1.2 官方评测桩：可本地复刻约 90% 的交互协议

`example_env.py` 全文核对的验证器清单（这些将是 TwinEnv 的继承规格）：

- token：`metadata["token"]` 与每次 action 的 `meta.token` 都用 `hmac.compare_digest` 校验（每步）；
- `obs_delta_indices`：每个 offset 必须 int 且 ≤0、列表严格递增；`observation.language` 必须恰好 `[0]`；末位非 0 只警告（意味着允许声明"使用过去帧"的合法配置）；
- `image_resize`：键必须是图像键且同时出现在 `obs_delta_indices`；值必须 `[height, width]` 正整数对；
- `action_chunk_size`：正 int；action 逐键检查：键集合精确匹配、shape 必须等于 `(T_a, *per_frame_shape)`、dtype 必须 float32；
- `reset()` 返回首帧观测；`step(action)` 校验后返回下一帧；
- **当前 `get_observation()` 只生成全零张量**——这就是 DT-Harness 的第一个改动点：把零张量换成 MuJoCo 状态与渲染，其余协议原样保留。

`run_client.py` 是生产评测器的客户端镜像（逐步验证 + 打印 token verified / ACTION REJECTED）。`policy/web_policy.py` + msgpack-NumPy 适配器是服务端参考实现。

含义：**官方已经把"评测器桩"开源到可以本地复刻绝大部分交互协议的程度**。剩余无法本地复刻的是：真实延迟分布、机器人物理、评分判定逻辑、N 值——这四件事正是 DT-Harness 要用孪生 + 注入去逼近的。

### 1.3 Hugging Face 数据生态全景：远大于"32 任务 32k 演示"

HF API 全列表（262 个数据集，200 个自 2026-10 起更新）的关键结构：

| 类别 | 证据 | 战略含义 |
|---|---|---|
| UniBot-V1 32 任务数据 | `G1_Dex1_HangCup`、`G1_Dex1_FoldTowel`、`G1_Dex1_DisconnectEthernet`、`G1_Dex1_ConveyorSorting`、`G1_Dex1_ArrangeTestTubes`、`G1_Dex1_ToolboxStorage` 等，2026-10-14 统一上传，命名与第 2 轮解析的 32 任务英文名一一对应 | 训练数据与任务 slug 的映射关系可程序化建立 |
| **V2 扩展信号** | 2026-11-07~11-20 新上传约 39 个新 Dex1 任务：`G1_Dex1_Jigsaw_Puzzle`、`G1_Dex1_Catch_Fish`、`G1_Dex1_Inflate_Basketball`、`G1_Dex1_Assemble_Mouse`、`G1_Dex1_Mix_Drinks`、`G1_Dex1_Sort_The_Pills` 等 | UniBot-V2/扩展基准大概率在路上；编译器必须任务无关 |
| 全身/跨场景 | `G1_WBT_*`（walk-to-table、洗衣机、床铺整理等）+ `G1_WBT_SMPL_*` 重定向变体 | 泛化外挂数据（政策允许时） |
| **双机器人协作** | `G1_Dex1_DualRobot_Clean_Table`（200 eps、30 Hz、640×480、任务"Collaborate with a nearby partner to tidy the table"）+ `G1_Dex1_Two_Robot_Clean_Table_Left/Right` | 官方生态已在铺协作数据 → 预留 V2 协作赛道兼容 |
| 其他机型 | `R1_Dex1_*` 系列 | 跨本体泛化信号 |
| 仿真数据 | `unitree_sim_isaaclab_usds`（2026-12-03 更新）+ `*_Dataset_Sim` | 官方自建仿真管线（Isaac Lab，非 MuJoCo） |

### 1.4 UnifoLM-VLA-0：宿主模型问题有了答案

Unitree 官方 VLA（2026-01-29 开源权重与训练/推理代码；GitHub `unitreerobotics/unifolm-vla`；项目页 unigen-x.github.io/unifolm-vla.github.io）：

- 底座 **Qwen2.5-VL-7B** + action head；动作 chunk 预测 + **前向/逆向动力学统一建模**；
- LIBERO 四件套平均 **98.7**（官方自报，注意自报偏差；对比表中 EO-1 98.2、π0.5 96.9）；
- G1 真机 **12 类任务单一 checkpoint**，声称抗外部扰动；
- 权重：`UnifoLM-VLM-Base`、`UnifoLM-VLA-Base`（在 Unitree 自家 G1_Dex1 开源数据上微调）、`UnifoLM-VLA-LIBERO`。

三种角色：(a) **竞赛事实基线**——若预训练模型政策允许，全场收敛到它/其近亲；(b) **我们的宿主干**——SCALE 的 verifier/账本/自动机作为附加头挂上去，差异在系统不在底座；(c) 其**前向/逆向动力学头天然适合**扩展"评分点有效性"与"下一帧世界"头（world model 挂钩）。

政策风险：手册"外部预训练模型"条款仍未确认（第 2 轮已标注未知）→ 双轨（见 C6）。

### 1.5 MuJoCo 资产：G1 有现成 MJCF/MJX，Dex1 需自建

- menagerie `unitree_g1/`：`g1.xml`（29dof）、`g1_mjx.xml`（调好碰撞对与 PD 增益的 MJX 版）、`g1_with_hands.xml`、`scene_mjx.xml`；README 明确"该模型已在 MuJoCo Playground 成功 sim-to-real"（Zakka et al., arXiv:2502.08844）；
- MuJoCo Playground 有 G1 全身 tracking 与 agentic tabletop 任务，但**没有 G1 桌面双臂操作环境** → 场景自建（桌面 + 刚体道具 MJCF，成本可控）；
- menagerie **无 unitree_dex1** 目录 → Dex1 平行夹爪自建简化 MJCF（单自由度开合 + 接触几何），风险低。

### 1.6 仍未确认（全部按"对两种假设都稳健"设计）

评分语义（过程 vs 终态）、单任务时间预算、评测控制频率、机器人台数 N、预训练模型/外部数据政策、部署位置与网络约束。第 2 轮的应对（双账本、参数化预算、双轨底座、三配置部署）继续有效。

## 2. 三个灵感词的翻译（在 UniBot 语境下各意味着什么）

### 2.1 MuJoCo → 仪器，不是训练器

否决"用 MuJoCo 端到端训练 VLA"：真机评测轮次稀缺且远程，形变体保真差，sim-to-real 时间不够。保留并放大三件 MuJoCo 便宜且关键的事：

1. **DT-Harness（C1）**：官方桩 + MuJoCo 任务孪生 + 延迟/故障注入 = 提交前评测机，把第 2 轮手工的 U-CARD 变成 CI 可重复执行；
2. **SBE（C2）**：chunk 执行前在轻量孪生里前向模拟，把守卫从"感知判据"升级为"动力学判据"；
3. **MJX 失败工厂（C5）**：并行虚拟机群批量生产 verifier 负样本与恢复数据。

### 2.2 云边协同 → 把"状态预算"落到物理拓扑

第 2 轮确立了"状态决定算力"（参数/步数/相机的分配）；本轮把它扩展到**地理与网络拓扑**：

- 账本 + 快环 + 安全滤波 + SBE-L0 **必须在边**——断云也能安全收尾、审计、结束；
- VLM verifier、SMDP 重规划、Pareto 表 **在云**；
- 官方 README 明文记录"每步延迟与抖动 + 动作统计规律"并纳入可信度评估 → **拓扑稳定性直接是分数的一部分**，云边不是性能优化，是得分项。

### 2.3 多机器人协作 → 群体工程，不是赛场协作

V1 赛场无多机器人任务（32 任务全是单 G1 桌面操作），修剪幻想。留下三件实事：

1. **评测期**：N 端口群体服务——README 明文允许共享后端，但要求并发处理与状态隔离；连续批处理 + 跨端口指令前缀 KV 缓存是正解；
2. **训练期**：MJX 虚拟机群——一个 GPU 上千个"机器人"并行采样，这就是训练期的"多机器人协作"；
3. **战略**：官方已铺双机器人数据 → 任务无关编译器为 V2 协作赛道预留兼容。

## 3. 深化与修剪（GSC-V2 → GSC-V3）

**保留不动（P0 核心）**：B1（G-HSM + 双账本 + 审计/修复）、B3（校准 verifier + 有界恢复）、B4（分值感知 SMDP）。

**深化**：

- B5（U-CARD）→ **C1**：24 项测试从手工清单变成 DT-Harness 里的 CI 用例；
- B7（异步双环）→ **C3 + C4**：双环从线程设计升级为部署拓扑设计与群体服务工程；
- B9（失败数据引擎）→ **C5**：从"真机 + 数据增广"扩展为 MJX 并行失败工厂；
- B2（状态条件稀疏执行）→ 并入 **C6**（宿主模型设计的一部分）；
- B6（自动机编译器）→ 升级为**任务无关编译器**：info.json → 自动机 + 孪生场景模板，V2 任务零成本接入。

**新增**：C1、C2、C3、C4、C5、C6（见下表）。

**修剪（本轮明确不做）**：

- 不用 MuJoCo 端到端训练 VLA（保真/时间不匹配）；
- 不做跨端口信息共享或 per-port 差异化采样（10 次评分全计、无选择效应，且共享 episode 状态有规则风险）；
- 不做"全量云脑逐帧决策"（延迟与抖动不可行，官方明确监控）；
- 不做多机器人赛场协作方案（V1 无此任务；只预留数据/编译器兼容）。

## 4. 更新后的创新点清单（持续迭代的清单，第 3 版）

评分：影响/新颖/可行/资源友好/风险可控，各 1–5，总分 25。"状态"列说明相对第 2 轮的变化。

| ID | 创新点 | 动机 | 与现有方案差异 | 状态 | 影响 | 新颖 | 可行 | 资源 | 风险 | 总分 | 优先级 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| C1 | **DT-Harness**：官方评测协议孪生 + MuJoCo 任务孪生 + U-CARD CI 化 | 真机评测轮次稀缺；官方桩可复刻 90% 协议 | 别人把仿真当训练器，我们把官方评测器+仿真当"提交前评测机"；验证器源码级继承 example_env.py | 深化 B5 | 5 | 5 | 5 | 4 | 4 | **23** | P0 |
| C6 | **宿主模型双轨**：UnifoLM-VLA-0 微调 / SmolVLA 自建 + SCALE 头同构 | 政策未知；全场将收敛到同一底座，差异在系统 | 双轨共享数据管线/编译器/verifier 协议，切换成本 ≤1 周；动力学头复用为 world-model 挂钩 | 新增（吸收 B2） | 5 | 4 | 4 | 4 | 3 | **20** | P0 |
| B1 | 评分点编译 G-HSM + 双账本 + 审计/修复 | 官方人为干扰可撤销分数；25/32 任务仅 2–3 个点可显式编译 | 别人把阶段当状态，我们把分数当状态 | 保留 | 5 | 5 | 4 | 4 | 4 | **22** | P0 |
| B4 | 分值感知 SMDP 调度（独立点排序、结束 vs 修复） | 50/40 分点占 51.9%；盲目按官方顺序重试反而更差 | 分值/成功率/剩余预算联合决策 | 保留 | 4 | 4 | 5 | 5 | 4 | **22** | P0 |
| B3 | 校准 verifier + 有界恢复 | 转移需证据；恢复有预算不死循环 | 校准 + 滞回 + 代价敏感阈值 | 保留 | 5 | 4 | 4 | 4 | 4 | **21** | P0 |
| C4 | **群体服务**：N 端口连续批处理 + 前缀 KV 缓存 + 状态隔离 | README 明文允许共享后端并监控并发/串扰 | 类 vLLM 的"机器人评测批处理"；前缀缓存省显存省延迟 | 深化 B7 | 4 | 3 | 5 | 5 | 4 | **21** | P1 |
| B6 | 任务无关自动机编译器（info.json → 自动机 + 孪生场景） | 2026-11 的 39 个新任务数据集指向 V2 | 编译器同时产出自动机与孪生场景模板 | 深化 | 4 | 4 | 5 | 4 | 4 | **21** | P1 |
| C2 | **SBE**：simulate-before-execute 物理守卫滤波 | 感知守卫会漏碰撞/掉落类错误 | 守卫检查从感知判据升级为动力学判据；只做 Reject/Pass 保延迟 | 新增 | 4 | 4 | 3 | 4 | 4 | **19** | P1 |
| C3 | **CES 云边分层**：VOI 升级判据 + 五级降级阶梯 | 官方监控延迟与抖动；断云必须能安全收尾 | 把"状态决定算力"落到拓扑；账本常驻边缘 | 深化 B7 | 4 | 4 | 4 | 4 | 3 | **19** | P1 |
| C5 | **MJX 并行失败工厂** | verifier 负样本天然稀缺 | 训练期的"多机器人协作"；域随机化对齐 5 类泛化 | 深化 B9 | 4 | 4 | 3 | 3 | 4 | **18** | P1 |
| B8 | 接触专家：锚点条件 EE-MPC / 合规搜索 | 精密接触阶段需要模型基控制 | 改为"孪生先行验证"：先在 L1 孪生里验证再上真机 | 降级 | 4 | 4 | 3 | 3 | 3 | **17** | P2 |

**被取代**：B5→C1、B7→C3+C4、B9→C5、B2→C6（其稀疏专家与 anytime 采样作为 C6 的结构选项保留）。

## 5. 本轮新风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| 形变体孪生保真差（毛巾/网线/拉链） | C1 的孪生对约 1/3 任务只能到 L0/L2 | 刚体子集先行；形变体任务孪生只做几何/协议级，真数据为主 |
| SBE 双低层控制器失配（官方执行器增益未知） | 动力学预测不准 | SBE 只抓 gross error（碰撞/掉落/越界），阈值宽松，不做精细轨迹预测 |
| 云边部署位置政策未知 | C3 拓扑可能不被允许 | 三配置（全云/全边/云边）都过 U-CARD；默认退化全边 |
| UnifoLM-VLA-0 政策未知 | C6 轨 A 可能违规 | 双轨并行到政策确认；SCALE 头模型无关 |
| MJX 无形变体、无 G1 桌面环境 | C5 覆盖面受限 | 刚体子集 + 自建场景；形变体依赖真机失败数据 |
| 前缀缓存与"状态隔离"的边界 | 被误判为共享 episode 状态 | 只缓存**静态**内容（系统提示、任务指令文本、元数据），不缓存任何 episode 状态；文档化 |

## 6. 下轮待验证的问题

1. UnifoLM-VLA-0 的推理延迟实测（7B + action head，chunk 8，4 相机）能否进 250 ms 预算——决定 C6 轨 A 是否需要蒸馏；
2. MuJoCo 孪生重放官方 demo 的 EE 轨迹误差（L1 校准后能否 <2 cm）——决定 C2 的动力学级是否可行；
3. 官方对"部署位置/网络"与"预训练模型"的书面答复——决定 C3 与 C6 的形态。

## 7. 本轮下注

**最值得押注：C1 DT-Harness——用官方开源的评测桩 + MuJoCo 任务孪生造一台"提交前评测机"。** 它以最低算力同时服务 B1/B3/B4/B6 的开发（守卫阈值离线标定、verifier 数据自动标注、E0 元数据 sweep 自动化）和 C2/C3/C4 的验收（U-CARD CI 化）。在真机评测轮次稀缺、全程远程的赛制里，**谁能在离线复刻评测，谁就把不可控的评测方差变成自己的可控资产**。

一句话：*第 2 轮把分数写进了控制流，第 3 轮把评测台搬回了家。*
<!-- IDEA:END -->
