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
# UB-V2-RL1 产物：SC2M-6（TEMPO-SCOPE+ / UniBot-V2）完整算法设计

## 1. 算法名称
**TEMPO-SCOPE+**：Task-conditioned Early-exit Multi-task Policy Orchestration with **SC**enario-Conditioned **O**nline **P**osterior **E**stimation + **分层任务分解/仿真预测避障/虚实融合进化**；发布名 **UniBot-V2**（统一单模型系统第二个版本化交付）。
= SC2M-5 (TEMPO-SCOPE / UniBot-V1) 的三维增强：**HTD**（分层任务分解器，任务分解）× **SPAC**（仿真引导预测性避障控制器，避障控制）× **VSEC**（虚实融合持续进化回路，虚拟仿真）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干、E-Front/Scene-Ont/JOE 全部继承并升级。

## 2. 核心思想（五句）
1. **任务分解细化信用分配**：将 32 任务各自分解为 3-5 个子任务阶段，E-Front 后验账本、材料板路由、β/阈值收缩、JOE 刚度全在**阶段粒度**维护，单位回合有效样本数 ↑ 3-5×，探索纠偏从「组合级」加速到「阶段级」（任务分解）；
2. **避障从被动反应升级为预测优化**：关节环 1kHz 内跑轻量可微物理仿真（μs 级/步），向前滚动 50-100ms 并行采样障碍物意图与控制扰动，代价最小轨迹输出**避障参考轨迹 + 时变阻抗序列**，CBF 退化为最后兜底（避障控制）；
3. **虚实融合构建持续进化闭环**：部署期每回合用真实轨迹做**在线系统辨识**（摩擦/质量/延迟/噪声），辨识参数三路同步更新 SPAC 仿真模型、JOE 观测器噪声参数、E-Front 反事实伪观测，形成「真实→辨识→仿真→反事实→后验/控制/滤波」的零梯度闭环（虚拟仿真）；
4. 早退判据、SRA 飞轮、预算感知、VLA 语言条件、Small-Shot 元学习、Role Consistency 全部继承；HTD/SPAC/VSEC 均**零梯度、纯统计/仿真记账**，训练目标仅新增阶段头与辨识管线；
5. 三者打包为 **UniBot-V2**：单一权重集合 + 阶段条件后验账本 + SPAC 仿真内核 + VSEC 辨识管线，版本门槛 = 合法性审计（参数集+仿真副本 hash 前后一致）+ 确定性模式 + 全链零等价回退。

## 3. 形式化定义

### 定义 1（SCB-Sparse-Material-Stage：场景分层+阶段感知材料板主干）
主干 $\phi$ 共 $L=12$ 块，后 6 块 Q 投影注入稀疏适配器；微专家池 $\{(B_j,A_j)\}_{j=1}^{M}$，$M=12$，$r=4$（**参数零增，继承 SC2M-5**）。在线路由同定义 3 选组合后板内 Top-2 门控：
$$w_{\rm online}(o; S^{(i^\ast)}) = \text{TopK}_2(\text{softmax}(W_g^{(S^{(i^\ast)})}[e_k;\bar\phi(o)])),\quad \Delta W = \sum_{j\in\text{supp}(w)} w_j B_jA_j$$
**板构建升级（场景×阶段分层验证）**：评估组合 $S$ 在任务 $k$、阶段 $s$ 上的四维指标，验证集按**层**划分：层 = 扰动轴 $\omega$ × 场景属性分位 × 阶段 $s$（≤36 层/任务），每层 ≥ $n_{\rm cell}=5$ 回合；目标 = 分层加权均值 + 最差层惩罚 $\bar v(S;k,s) = \sum_c w_c \bar v_c - \eta_w \min_c \bar v_c$；覆盖约束为分层覆盖（每层至少一个可用组合）。四轻头不变，上下文权重头升级为**场景×阶段后验头**（见定义 4）。

### 定义 2（AFW+SRA：成功率对齐标注飞轮 —— 完全继承）
三源监督、反事实重加权 $\mathbb 1_{\rm crit}(t) = \mathbf 1[\hat h_t > \theta_h \lor \|\nabla_o \pi\| > \theta_g]$、$w_t^{\rm cf}=1+3\cdot\mathbb 1_{\rm crit}(t)$、成功率一致性正则 $\mathcal L_{\rm SRA}$ 均同 SC2M-5 定义 2。

### 定义 3（E-Front-Stage：阶段条件在线层次贝叶斯排行榜 + 阶段感知锦标赛）【核心新增】
**隐变量**：任务 $k$（场景 $s(k)$）、阶段 $s \in \{1..S_k\}$、排行榜 $\mathcal P_k$（8 组合）中每组合 $i$ 的真实指标
$$v^\ast_{k,i,s} = (\text{SR}^\ast_{k,i,s},\; -\text{Lat}^\ast_{k,i,s},\; -\text{Eng}^\ast_{k,i,s},\; -\text{Viol}^\ast_{k,i,s}) \in \mathbb R^4$$
**层次先验（场景收缩 + 阶段先验）**：离线分层验证给出任务-阶段点估计 $\hat v_{k,i,s}$ 与场景-阶段池化估计 $\hat v_{s(k),i,s}$：
$$\tilde v_{k,i,s} = \lambda_{k,s} \hat v_{k,i,s} + (1-\lambda_{k,s})\hat v_{s(k),i,s},\qquad \lambda_{k,s} = \frac{n_{k,s}}{n_{k,s} + n_0},\; n_0=15$$
先验计数：$\text{SR}_{k,i,s}\sim\text{Beta}(a^0,b^0)$，$a^0=\kappa\tilde{\text{SR}}_{k,i,s},\,b^0=\kappa(1-\tilde{\text{SR}}_{k,i,s})$，$\kappa=30$；$\text{Viol}_{k,i,s}\sim\text{Beta}(c^0,d^0)$，$\kappa_v=60$；$(\text{Lat},\text{Eng})_{k,i,s}\sim\mathcal N(m^0, s_0^2)$。
**阶段后验归因权重**：回合 $e$ 在 tick $t$ 执行组合 $i$，HTD 输出阶段后验 $\gamma_t(s) = p(s_t=s \mid o_{1:t})$；回合末累积归因权重 $w_{e,s} = \frac{1}{T_e}\sum_{t=1}^{T_e} \gamma_t(s)$。
**在线回合更新**（执行组合 $i$、任务 $k$ 的回合 $e$：成败 $y_e$、违例 $z_e$、延迟/能耗 $\bar\ell_e,\bar e_e$）：
$$a_{s} \leftarrow \gamma a_{s} + w_{e,s} y_e,\quad b_{s} \leftarrow \gamma b_{s} + w_{e,s} (1-y_e),\qquad \gamma = 0.98$$
$$c_{s} \leftarrow \gamma c_{s} + w_{e,s} \mathbb 1[z_e],\quad d_{s} \leftarrow \gamma d_{s} + w_{e,s} \mathbb 1[\neg z_e];\quad \text{Gauss：精度加权共轭更新，精度同步衰减 }\gamma$$
计数上限 $n_{\max}=200$（超出按比例缩放）。
**阶段感知锦标赛决策**：
- 当前阶段分布 $\bar\gamma(s) = \frac{1}{T}\sum_t \gamma_t(s)$（或滑动窗口）；
- *随机模式*：若 $\max_{i,s} \bar\gamma(s)\text{std}(\beta^\top v_{k,i,s}) > \theta_{\rm unc}$，采样 $\tilde v_{i,s} \sim q(v_{k,i,s})$，比较 $\sum_s \bar\gamma(s) \beta^\top \tilde v_{i,s}$ 跑单淘汰；
- *确定性模式*：$\tilde v_i = \sum_s \bar\gamma(s) (\mathbb E[v_{k,i,s}] + c_{\rm opt}\text{std}(v_{k,i,s}))$，UCB 比较；
- *CBF 安全回退*：$h(\hat x)<\epsilon_{\rm eff}$ 时强制 $i_{\rm safety} = \arg\min_i \sum_s \bar\gamma(s) \text{UB}_{0.9}(\text{Viol}_{k,i,s})$。
**合法性**：全程仅统计记账，无梯度更新、参数集合不变（F16）。
**复杂度**：回合末 O($S_k$) 闭式更新；每 tick 锦标赛 ≤7 次比较 + ≤32×$S_k$ 次采样，< 0.1ms；账本 32×8×5×6 ≈ 30KB。

### 定义 4（Scene-Ont-Stage：场景×阶段本体与层次收缩）【核心新增】
**场景特征与聚类**：同 SC2M-5（$\psi_k \in \mathbb R^4$，GMM $K_s=6$）。
**阶段原型库**：每场景族 $s$ 学习阶段原型 $\{\phi_s^{\text{stage}}(u)\}_{u=1}^{U_s}$（$U_s \le 5$），由演示轨迹聚类得出（DTW + 谱聚类），原型为视觉/本体嵌入序列。
**阶段后验头**：轻量因果 Transformer（3 层，4 头，hidden=256），输入历史嵌入窗口 $[\phi(o_{t-W+1}),\dots,\phi(o_t)]$，输出 $p(s_t=u \mid o_{1:t}) \in \Delta^{U_s-1}$；监督 = 演示阶段标签（F19），$\mathcal L_{\rm stage}=\text{CE}$。
**证据融合**：$p(s_t \mid o_{1:t}, \text{obs}) \propto p(s_t \mid o_{1:t}) \cdot p(\text{obs}_t \mid s_t) \cdot p(s_t \mid s_{t-1})$，其中 obs = {JOE 扰动证据 $\|\hat\tau_{\rm ext}\|$，SPAC 预测碰撞概率 $p_{\text{coll}}$}；**迟滞**：阶段切换仅当后验裕度 > 0.4 连续 5 tick。
**收缩规则**：$\beta_{k,s} \leftarrow \frac{n_{k,s}\hat\beta_{k,s} + n_0\beta_{s(k),s}}{n_{k,s}+n_0}$；阈值 $\tau_{\ell,k,s}$ 同形式；长尾任务/阶段直接用场景-阶段值；检索切片按 (场景键, 阶段) 双键索引 $\mathcal E_r[s,u]$。
**分层验证**（供定义 1）：层 $c = (\omega, \text{属性分位}, s)$，每层 ≥ 5 回合。

### 定义 5（SPAC：仿真引导预测性避障控制器）【核心新增】
**仿真内核**：精简可微物理引擎（基于 Brax/MJX 移植，仅保留 9-DoF 机械臂 + 动态障碍物），单步前向 < 50μs（GPU 批量 32 轨迹并行）。
**状态表示**：$\xi = (q, \dot q, \mathcal O_{\text{dyn}})$，其中 $\mathcal O_{\text{dyn}} = \{(p_j, v_j, r_j)\}_{j=1}^{N_{\text{obs}}}$ 为动态障碍物位置/速度/半径（由视觉检测 + 卡尔曼滤波跟踪得出）。
**障碍物意图采样**：$\omega \sim p(\omega \mid \mathcal H_t)$，$\mathcal H_t$ = 历史轨迹窗口；意图模型 = 混合高斯（直线/转弯/停停走走），参数由历史 EM 在线更新（滑动窗口 200 步）。
**控制扰动采样**：$\delta u \sim \mathcal N(0, \Sigma_u)$，$\Sigma_u = \text{diag}([\sigma_{\tau}^2, \sigma_{K_p}^2, \sigma_{K_d}^2])$ 自适应（扰动度 $d̂$ 大则增大）。
**滚动预测**（并行 $N_{\text{traj}}=32$ 轨迹，每轨迹 $H_{\text{pred}}=10$ 步 = 50ms）：
$$\xi_{t+h+1} = f_{\text{sim}}(\xi_{t+h}, \tau_{\text{nom}}(\xi_{t+h}) + \delta u_h, \omega_h),\quad h=0..9$$
其中 $\tau_{\text{nom}} = J^\top(K_p(x_{\text{des}} - x) + K_d(- \dot x)) + g$ 为名义阻抗力矩。
**代价函数**：
$$J = \sum_{h=0}^9 \big( w_c \cdot \text{collision}(\xi_{t+h}) + w_p \cdot (1 - \text{progress}(\xi_{t+h})) + w_e \cdot \|\delta u_h\|^2 \big)$$
$\text{collision} = \sum_j \max(0, r_j + r_{\text{robot}} - \|p_{\text{ee}} - p_j\|)^2$，$\text{progress} = \frac{\|x_{\text{des}} - x_{t+h}\|}{\|x_{\text{des}} - x_t\|}$。
**输出**：Top-1 轨迹给出避障参考序列 $\{x_{\text{ref}}^{t+h}, K_p^{t+h}, K_d^{t+h}\}_{h=0}^9$；下发关节环执行时按 1kHz 线性插值。
**CBF 兜底**：若实时 $h(\hat x) < \epsilon_{\text{crit}}$（临界裕度，如 2cm），立即切换 CBF-QP 安全控制，忽略 SPAC 参考。
**VSEC 同步**：仿真参数 $\theta_{\text{sim}} = \{\mu_{\text{fric}}, m_{\text{link}}, \tau_{\text{delay}}\}$ 由 VSEC 辨识参数 $\hat\theta$ 实时热更新（双缓冲无锁）。

### 定义 6（JIC-Null-SPAC：仿真引导预测性避障关节控制器）【核心新增】
结构继承 JIC-Null-F（定义 5 SC2M-5）；输入升级为 SPAC 输出的时变参考：
- 期望末端位置：$x_{\text{des}}(t) = x_{\text{ref}}(t)$（SPAC 参考轨迹）
- 任务空间阻抗：$K_p(t), K_d(t)$（SPAC 时变阻抗序列）
- 零空间避障力 $F_{\text{avoid}}$、姿态修正同 SC2M-5
- CBF 触发判据：$h(\hat x) < \epsilon_{\text{eff}}$，$\epsilon_{\text{eff}} = \epsilon(1 + c_d d̂)$（同 JOE）
控制律：
$$\tau_{\text{cmd}} = J^\top(K_p(t)(x_{\text{ref}}(t) - \hat x) + K_d(t)(-\dot{\hat x})) + g(q) + N^\top J^\top F_{\text{avoid}} + N^\top K_{\text{posture}}(q_{\text{rest}} - q)$$
**抗振荡**：同 SC2M-5 定义 5 (c)；EWMA 新息范数触发 $K_d$ 自适应增大。

### 定义 7（JOE-SPAC：融合观测器组）【核心增量】
**(a) 末端状态 EKF**：状态 $z = (x, \dot x)\in\mathbb R^{12}$；过程模型：常速 + 指令加速度扰动，**过程噪声 $Q$ 由 VSEC 辨识参数 $\hat\theta$ 实时生成**（指令加速度方差 + 延迟补偿不确定度）；观测：$x_{\rm meas} = \text{FK}(q)$，**观测噪声 $R = J\Sigma_q J^\top$**，$\Sigma_q$ 由 VSEC 辨识的编码器噪声协方差给出。输出 $\hat x, \dot{\hat x}, \nu, P$。
**(b) 广义动量观测器**：$p = M(q)\dot q$，**$M(q)$ 由 VSEC 辨识的链路质量/惯量实时更新**；
$$\dot r = K_O\big(p - \int_0^t (\tau_{\rm cmd} + C^\top\dot q - g)\,ds - r\big),\quad K_O = \text{diag}(k_O)\cdot(1 + \alpha_\theta \|\hat\theta - \theta_{\text{nom}}\|)$$
基线校准 $\bar r$ 离线标定 + 在线 EMA 更新；检测 $\|W(r-\bar r)\| > r_\theta$，分轴阈值。
**(c) 融合置信与刚度**：同 SC2M-5 定义 5 (c)；扰动估计 $\hat\tau_{\rm ext} = r - \bar r$ 同时服务 SPAC（碰撞预测先验 $p(\omega \mid \hat\tau_{\rm ext})$）与 CBF 裕度。
**(d) 扰动感知 CBF 裕度**：同 SC2M-5 定义 5 (d)。

### 定义 8（LAX+CBF 双环架构 —— 信号全面升级）
策略环（10Hz，≤100ms p99）：早退判据、预算深度 cap、chunk 发射继承；**新增**：每 tick 阶段后验更新 + E-Front-Stage 阶段感知锦标赛 + 场景×阶段检索。关节环（1kHz，独立线程，SCHED_FIFO）：**核心升级为 SPAC 仿真预测 + JIC-Null-SPAC 执行**；EKF/DOB 参数由 VSEC 实时同步；碰撞检测触发 CBF 紧急态。双缓冲无锁共享继承，新增仿真参数双缓冲。

### 定义 9（VSEC：虚实融合持续进化回路）【核心新增】
**在线系统辨识**（每回合末触发，异步线程，不阻塞推理）：
- 收集窗口：最近 $W_{\text{id}}=50$ 步真实轨迹 $\{(q_t, \dot q_t, \tau_{\text{cmd},t}, \tau_{\text{meas},t})\}_{t=T-W}^{T}$；
- 仿真回放：固定控制序列 $\tau_{\text{cmd}}$，仿真器 $f_{\text{sim}}(\theta)$ 输出 $\{(q_t^{\text{sim}}, \dot q_t^{\text{sim}})\}$；
- 辨识目标：$\theta = \{\mu_{\text{fric}} \in \mathbb R^9, m_{\text{link}} \in \mathbb R^9, \tau_{\text{delay}} \in \mathbb R, \Sigma_q \in \mathbb R^{9\times 9}\}$；
- 损失：$\mathcal L_{\text{id}}(\theta) = \sum_t \|q_t - q_t^{\text{sim}}(\theta)\|^2_{W_q} + \|\dot q_t - \dot q_t^{\text{sim}}(\theta)\|^2_{W_{\dot q}} + \lambda_\theta \|\theta - \theta_{\text{prior}}\|^2$；
- 优化：L-BFGS-B（≤50 步，暖启动上一 $\hat\theta$，边界约束投影物理合法域）；
- 平滑：$\hat\theta \leftarrow \gamma_\theta \hat\theta_{\text{old}} + (1-\gamma_\theta) \hat\theta_{\text{new}}$，$\gamma_\theta=0.95$。
**三路同步更新**（辨识完成后原子写入双缓冲）：
1. **SPAC 仿真模型**：$f_{\text{sim}}$ 物理参数 ← $\hat\theta$（摩擦、质量、延迟）；
2. **JOE 观测器**：EKF $Q,R$ ← $\hat\theta$ 延迟/噪声；动量观测器 $M,C,g$ ← $\hat\theta$ 质量/惯量；$K_O$ 自适应缩放；
3. **E-Front-Stage 反事实注入**：对未执行组合 $j \neq i^\ast$ 及未充分探索阶段 $s$，在辨识后仿真中回放 $N_{\text{cf}}=20$ 个噪声种子，得伪指标 $\tilde v_{k,j,s}^{(n)}$；折算伪计数加入账本：
   $$a_{k,j,s} \leftarrow a_{k,j,s} + \alpha_{\text{cf}} \sum_n \tilde{\text{SR}}^{(n)},\quad b_{k,j,s} \leftarrow b_{k,j,s} + \alpha_{\text{cf}} \sum_n (1-\tilde{\text{SR}}^{(n)})$$
   同理 Viol/Lat/Eng；伪计数权重 $\alpha_{\text{cf}}=0.3$；仅当仿真-真实轨迹误差 $\frac{1}{W}\sum_t \|q_t - q_t^{\text{sim}}\| < \theta_{\text{sim-gap}}$ 时启用。
**合法性**：纯仿真回放 + 统计记账，无梯度更新、参数集合不变；仿真副本参数 hash 纳入版本审计。

### 定义 10（测试时适配 = 场景×阶段条件检索 + 阶段条件后验账本 + VSEC 辨识）
异常评分触发 → FAISS 检索 $\mathcal E_r$（场景键 + 阶段键 + 避障相似 + 关节配置相似 + 语言键）→ 门先验调整 + 板内权重微调 + 阈值收紧；**新增**：E-Front-Stage 账本读写（回合末 O($S_k$) 更新）+ 场景×阶段后验证据融合 + SPAC 仿真预测碰撞概率作为检索重排特征。VSEC 辨识参数 $\hat\theta$ 作为检索键补充（参数空间近邻）。**评测全程无梯度更新、参数集合+仿真副本不变 ⇒ 合法性安全**（UniBot-V2 版本门槛）。

### 定义 11（联合训练目标）
$$\mathcal L = \mathbb E[\cdot]_{\rm SC2M\text{-}5\ 定义\ 8\ 全项} + \lambda_8\,\mathcal L_{\rm stage} + \lambda_9\,\mathcal L_{\rm id}$$
$$\mathcal L_{\rm stage} = \text{CE}(p(s_t \mid o_{1:t}), s_t^{\text{demo}}),\quad
\mathcal L_{\rm id} = \mathbb E_{\theta\sim p(\theta)}[\mathcal L_{\text{id}}(\theta)] \text{ (仿真域预训练辨识网络，可选)}$$
阶段头 ≈ +0.08M 参数，训练 FLOPs +4%；VSEC 辨识管线无训练参数（在线优化）。

### 定义 12（VLA / Small-Shot / Role Consistency 继承增强）
- **VLA**：语言条件 $\tilde o = [o; l]$ 注入阶段头 $p(s_t \mid \tilde o_{1:t})$、E-Front-Stage 后验 $\tilde v_{k,i,s}(\tilde o)$、材料板路由 $w_{\rm online}(\tilde o; S)$、SPAC 意图先验 $p(\omega \mid l)$（语言描述障碍物行为）；
- **Small-Shot**：元学习的场景×阶段超参 $\kappa_{s,u}, \gamma_{s,u}$ 为 E-Front-Stage 先验初始值；
- **Role Consistency**：新增第五角色 **Planner（SPAC 规划器）**，参数 $\theta_k^{(\text{Pl})}$，一致性损失扩展至 5 角色；软投影同 SC2M-5 定义 11。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T2 飞轮冷启动 + 联合训练（同 SC2M-5，新增阶段头损失 l8*L_stage）
#   场景标签由元数据 ψ_k GMM 聚类生成（K_s=6, BIC）
#   阶段标签由官方子任务阶段标注（F19）或演示自动分割（速度/力矩突变）得出

# T3 场景×阶段分层材料板搜索 + 排行榜构建（升级）
psi_all = cluster_scenarios(task_meta, K=6, method='GMM+BIC')       # T3.0 场景本体
stage_protos = learn_stage_prototypes(demos, psi_all)                # T3.1 阶段原型库
for k in 1..32:
    s = scenario(k)
    strata = build_strata_stage(k, omega_axes, psi_quartiles, stages=s.stages)  # ≤36 层/任务
    assert min_episodes_per_cell(strata) >= 5
    candidates = bayesian_search_combinations(
        pool=range(12), K_max=4,
        obj=lambda S: stratified_eval_stage(S, k, val_set, strata), # 分层加权均值-最差层惩罚
        constraints=[latency<=B_lat, diversity>=D_min, strata_coverage>=C_min],
        n_iter=200)
    P_k = pareto_front(candidates, metrics=['SR','-Lat','-Eng','-Viol'])[:8]
    B_k = sorted(P_k, key=lambda x: x.SR, reverse=True)[:4]
    save_material_board(B_k, k); save_leaderboard(P_k, k)

# T3.5 E-Front-Stage 账本初始化（核心新增）
for k in 1..32:
    s = scenario(k)
    for i, combo in enumerate(leaderboard[k]):
        for u in range(num_stages(k)):
            v_tilde = shrink(offline_est[k][i][u], pooled_est[s][i][u], lam=n_{k,u}/(n_{k,u}+15))
            ledger[k][i][u] = init_posterior(v_tilde, kappa=30, kappa_v=60,
                                              var=split_cv_variance[k][i][u])
    # 注入元学习超参：ledger[k][i][u].kappa ← kappa_{s,u}，.gamma ← gamma_{s,u}

# T4 场景×阶段收缩阈值校准：tau_{l,k,u} = shrink(task_calib[k][l][u], scenario_stage_calib[s][l][u], lam_{k,u})
# T5 经验库构建：E_r = [..., scenario_key_s, stage_u, is_avoid, q_joint, language_key, theta_key]（六键索引）
# T6 VLA 条件微调：冻结 CLIP，训练阶段头/任务头对语言嵌入的敏感度
# T7 Role consistency 初始化：5 角色参数从场景条件先验启动
# T8 UniBot-V2 版本审计：params_hash + sim_replica_hash 前后一致（记账/观测器/辨识零参数）
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz + VSEC 辨识异步）

```python
# === 策略推理环 (10Hz, ≤100ms) ===
def policy_tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)
    for o, k in batch:
        # 1. VLA 语言条件
        t = get_language_description(k)
        l = clip_text_encoder(t)         # frozen CLIP, 512-d
        o_tilde = concat(o, l)

        # 2. CBF 当前裕度（观测器状态由关节环写入）
        h_cbf, F_avoid, x_avoid = compute_cbf(o_tilde, x_hat_from_joe, d_hat)
        eps_eff = epsilon * (1 + c_d * d_hat)

        # 3. 场景×阶段后验 + 收缩 β（<0.1ms）
        p_s, p_u = scenario_stage_head(o_tilde)          # 场景 6-way + 阶段 ≤5-way, language-conditioned
        p_s, p_u = bayes_fuse_stage(p_s, p_u, joe_evidence(d_hat), spac_coll_prob)
        s_hat = argmax_with_hysteresis(p_s, margin=0.3, ticks=3)
        u_hat = argmax_with_hysteresis(p_u, margin=0.4, ticks=5)
        beta = shrink(context_head(o_tilde), scenario_stage_beta[s_hat][u_hat], lam_{k,u_hat})

        # 4. E-Front-Stage 阶段感知锦标赛选组合（<0.1ms）
        gamma_bar = sliding_window_avg(p_u, window=20)   # 当前阶段分布估计
        if h_cbf < eps_eff:
            i_star = argmin_viol_ub_stage(ledger[k], gamma_bar)      # 安全回退（悲观界）
        elif posterior_spread_stage(ledger[k], beta, gamma_bar) > theta_unc:
            i_star = thompson_tournament_stage(ledger[k], beta, gamma_bar)  # 随机模式
        else:
            i_star = ucb_tournament_stage(ledger[k], beta, gamma_bar, c_opt=0.5)  # 确定性

        S_star, w_prior = material_board[k][i_star]

        # 5. 板内稀疏路由 + 联合早退（语言条件 + 阶段条件）
        h, l = trunk(o_tilde, k, adapters=gated_mixture_in_board_stage(k, o_tilde, S_star, w_prior, u_hat))
        while l < min(L, lcap):
            if min(q_l(l), q_succ_l(l)) >= tau_{l,u_hat}: break
            h = block(l + 1); l += 1

        # 6. 输出 + 共享缓冲（新增阶段/语言/辨识参数通道）
        x_d = head_pose(h); q_succ_L = q_succ_list[-1]
        shared_buffer.write(x_d, q_succ_L, beta, F_avoid, h_cbf, d_hat, 
                           k, i_star, s_hat, u_hat, l, theta_hat_from_vsec)
        emit_chunk(x_d, H=4 if (q_L>=tau_chunk and q_succ_L>=tau_chunk and h_cbf>=eps_eff) else 1)
        anomaly_window.update(1 - min(q_L, q_succ_L))

    # 7. 异常触发：六键检索 + 板内权重微调
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r[s_hat, u_hat], 
                          query_key=(l, theta_hat), prefer_avoid=True, prefer_joint_sim=True)
        w_prior[k] <- mix(w_prior[k], nn.w, eta=0.3); taus[k] <- tighten(taus[k])

    # 8. 回合末：E-Front-Stage 账本 O(S_k) 更新 + 触发 VSEC 辨识
    for (k, i_star, y_e, z_e, lat_e, eng_e, gamma_seq) in finished_episodes:
        w_s = compute_stage_weights(gamma_seq)  # gamma_seq: [T, S_k]
        for u in range(num_stages(k)):
            ledger[k][i_star][u].update(y_e, z_e, lat_e, eng_e, weight=w_s[u], gamma=0.98, n_max=200)
    
    # 触发 VSEC 异步辨识（非阻塞）
    vsec_trigger_identification(finished_episodes)
    
    latency_model.residual_ema_update(measured_step_time)
```

```python
# === 关节控制环 (1kHz, 独立线程, 硬实时, C++/CUDA, SCHED_FIFO) ===
def joint_control_loop():
    # SPAC 仿真内核初始化（GPU 上预编译，双缓冲参数）
    spac_sim = SPACSimulator(model_params=theta_hat_initial)  # 9-DoF + 动态障碍物
    spac_sampler = SPACTrajectorySampler(num_intents=8, num_perturb=4, horizon=10)
    
    while running:
        # 1. 读取共享缓冲（非阻塞最新）
        x_d, q_succ, beta, F_avoid, h_cbf, d_hat_s, k, i_star, s_hat, u_hat, l, theta_hat = shared_buffer.read_latest()
        q, qd, tau_meas = robot.get_joint_state()
        
        # 2. VSEC 参数热同步（双缓冲原子切换）
        if vsec_params_ready():
            theta_hat = vsec_get_latest_params()
            spac_sim.update_params(theta_hat)           # 摩擦/质量/延迟
            ekf_update_noise_params(theta_hat)          # Q, R
            dob_update_model_params(theta_hat)          # M, C, g, K_O
        
        # 3. EKF 预测/更新（<0.02ms）
        x_hat, xd_hat, nu, P = ekf_step(x_hat, P, q, qd, x_d)
        
        # 4. DOB 外扰估计（<0.01ms）
        tau_ext = dob_step(M(q), C(q,qd), g(q), tau_cmd_prev, qd)
        d_hat = ema(clip(norm(W @ (tau_ext - tau_ext_bar)) / tau_max, 0, 1))
        
        # 5. SPAC 仿真预测性避障（<0.8ms 硬性超时保护）
        # 5.1 构造仿真状态
        xi = pack_sim_state(q, qd, dynamic_obstacles_from_vision())
        # 5.2 采样意图（历史 EM 更新 + 语言先验）
        intents = sample_intents(history_window, language_prior=l)
        # 5.3 采样控制扰动
        perturbations = sample_perturbations(d_hat, num=4)
        # 5.4 批量滚动 32 轨迹 × 10 步（GPU 内核，~0.4ms）
        trajectories = spac_sim.batch_rollout(xi, intents, perturbations, 
                                               tau_nom_fn=lambda xi: compute_nominal_tau(xi, q_succ, x_d))
        # 5.5 代价评估 + Top-1 选择
        costs = evaluate_trajectories(trajectories, weights=(w_c=10.0, w_p=1.0, w_e=0.1))
        best_idx = argmin(costs)
        spac_ref = extract_reference(trajectories[best_idx])  # {x_ref[10], Kp[10], Kd[10]}
        
        # 6. CBF 临界兜底检查
        eps_crit = 0.02  # 2cm
        if h_cbf < eps_crit:
            # 退回 CBF-QP 安全控制
            tau_cmd = solve_cbf_qp(tau_nom, x_hat, H_cbf, eps_eff, tau_limits)
        else:
            # 7. JIC-Null-SPAC 执行（时变参考）
            h_idx = min(current_substep, 9)  # 10Hz 策略环对应 10 个 1kHz 步
            x_ref = spac_ref.x_ref[h_idx]
            Kp_t = spac_ref.Kp[h_idx]
            Kd_t = spac_ref.Kd[h_idx]
            
            # 任务空间阻抗 + 零空间避障 + 姿态
            J = robot.jacobian(q); J_dag = dyn_inv(J, M(q)); N = I - J_dag @ J
            tau_task = J.T @ (Kp_t @ (x_ref - x_hat) + Kd_t @ (-xd_hat)) + g(q)
            tau_null = N.T @ J.T @ F_avoid_scaled(h_cbf, eps_eff) if h_cbf < eps_eff else 0
            tau_posture = N.T @ K_posture @ (q_rest - q)
            tau_cmd = tau_task + tau_null + tau_posture
            
            # 抗振荡
            if ewma(nu.norm()**2) > theta_innov:
                Kd_t = min(Kd_t * 1.3, 1.5 * Kd_base)
        
        # 8. 角色一致性软投影（5 角色）
        for r in {C, D, T, M, Pl}:
            theta_k_r = get_role_param(r, k)
            theta_s_r = get_role_param(r, s_hat)
            theta_k_r ← (1-λ_r)*theta_k_r + λ_r*theta_s_r
            set_role_param(r, k, theta_k_r)
        
        # 9. 碰撞检测 → 紧急态
        if norm(tau_ext) > tau_thresh: set_cbf_emergency(k)
        
        robot.send_torque(tau_cmd)
        precise_sleep(1ms)
```

```python
# === VSEC 辨识线程 (异步, 回合级触发, 无实时要求) ===
def vsec_identification_worker():
    while running:
        episode_data = vsec_queue.get()  # 阻塞等待回合数据
        # 1. 提取辨识窗口
        traj_real = extract_window(episode_data, W_id=50)
        # 2. L-BFGS-B 优化（暖启动上一 theta）
        theta_prior = vsec_get_latest_params()
        theta_opt = lbfgs_b_optimize(
            loss_fn=lambda theta: sim_replay_loss(traj_real, theta, spac_sim),
            x0=theta_prior,
            bounds=physical_bounds(),
            max_iter=50)
        # 3. EMA 平滑 + 物理约束投影
        theta_smooth = 0.95 * theta_prior + 0.05 * theta_opt
        theta_smooth = project_physical(theta_smooth)
        # 4. 反事实生成（仅当 sim-gap 小时）
        if sim_gap(traj_real, theta_smooth) < theta_sim_gap:
            cf_metrics = generate_counterfactuals(theta_smooth, 
                                                   leaderboard[k], 
                                                   finished_combo=i_star,
                                                   N_cf=20)
            efront_inject_counterfactuals(ledger[k], cf_metrics, alpha_cf=0.3)
        # 5. 原子写入双缓冲（三路同步）
        vsec_publish_params(theta_smooth)  # 同时更新 SPAC/JOE/E-Front
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | trunk $P$ + ≈0.95M（微专家+门+六头+ASM+场景头+阶段头 +0.13M）；**E-Front-Stage/JOE-SPAC/VSEC 零参数**；SPAC 仿真内核 ≈ 5MB（预编译 GPU 模块）；VLA头 +0.1M | 单实例服务 32 任务；阶段条件账本 32×8×5×6 ≈ 30KB；仿真副本参数 < 1KB |
| 训练 FLOPs/epoch | +7%（阶段头 + 场景×阶段损失）；VSEC 无训练量 | 主干可冻结；SPAC 仿真内核不参与训练 |
| 离线搜索 | 32 任务 × 200 迭代 × 场景×阶段分层评估 ≈ 45 GPU·小时 | 分层验证成本换 B1'''''/B4'''' 收窄；可并行 |
| 推理-策略环（正常） | 场景×阶段头 <0.1ms + 证据融合 <0.02ms + 锦标赛采样 ≤32×5 次 <0.05ms | p99 100ms 预算不变 |
| 推理-策略环（CBF 触发） | 强制全深度 + 安全回退 ≈ +1.2ms | 触发率 <2% |
| 关节环（1kHz） | EKF/DOB 0.03ms + **SPAC 批量仿真 0.4-0.7ms** + JIC 0.3ms ≈ **0.73-1.03ms** | **尾延迟风险点**：GPU 抢占/热节流可能超 1ms，硬性超时截断保护 |
| VSEC 辨识 | 回合级异步，L-BFGS-B 50 步 × 仿真回放 ≈ 200ms/回合（CPU），不阻塞推理 | 可并行多回合排队 |
| 账本更新 | 回合末 O($S_k$)/组合，闭式共轭；按任务原子锁 | 并发 N=16 安全 |
| 标注人力 | 继承 ≤10% 主动标注 + 专家力矩轨迹 500 条 | 分层验证用评测回合自动分流，无新增人力 |
| 仿真副本 | GPU 显存 +50MB（预编译内核 + 状态缓冲） | 单张 24GB GPU 仍充足 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1-6（联合早退/SRA/分层验证/E-Front一致性/JIC解耦/刚度单调安全）**：同 SC2M-5 命题 1-6，实测门 E1'-E6'、E8''-E9'、E12' 继承。
- **命题 7（阶段后验归因一致性）**：若阶段后验 $\gamma_t(s)$ 为真实阶段分布的无偏估计，则加权归因 $w_{e,s}$ 使得每阶段后验更新等价于在该阶段独立运行 E-Front；分层先验收缩保证长尾阶段向场景-阶段池化借 strength。实测门：E17' 阶段级 SR/Viol 估计误差 ≤ 2pp（验证集）。
- **命题 8（SPAC 预测性避障最优性）**：在仿真模型准确、意图采样覆盖真实分布、扰动采样足够密集条件下，Top-1 轨迹代价收敛到随机采样 MPC 的近似最优（代价差 $O(1/\sqrt{N_{\text{traj}}}) + O(\Delta t^2)$）；CBF 兜底保证安全不变集。实测门：E18' 动态避障碰撞率 0%、避障成功率 ≥ 98%、任务完成率 ≥ 95%（vs SC2M-5 被动 CBF：碰撞率 1.5%、完成率 88%）。
- **命题 9（VSEC 辨识收敛）**：若真实系统在辨识窗口内充分激励（持久激励条件），仿真模型结构正确，则 L-BFGS-B 辨识参数 $\hat\theta$ 收敛到真实参数邻域（误差 $O(\sigma_{\text{noise}}/\sqrt{W_{\text{id}}})$）；EMA 平滑保证参数轨迹有界变分。实测门：E19' 辨识参数相对误差 < 10%（仿真地面真值），仿真-真实轨迹误差 ↓ 60% vs 固定参数。
- **命题 10（反事实注入无偏性）**：若仿真模型无偏（$\mathbb E[\tilde v_{\text{sim}}] = v^\ast$），则伪计数注入等价于增加 $\alpha_{\text{cf}} N_{\text{cf}}$ 个真实观测，后验均值不偏、方差按有效样本数缩放；若仿真有偏，方差膨胀项自动放大不确定度（Beta/Gauss 共轭结构保证）。实测门：E20' 注入反事实后 E-Front-Stage 纠偏速度 ↑ 40%，无性能退化。
- **命题 11（双环+SPAC 稳定性）**：SPAC 参考轨迹为有界信号（代价含进度项），关节环阻抗控制输入严格被动，CBF 兜底为有界修正；小增益定理同 SC2M-5 命题 3 成立。实测门：E21' ±20% 模型误差 + 高速动态障碍，末端偏差 < 2mm、无震荡。
- **命题 12（VLA/小样本/角色一致性增强有效性）**：同 SC2M-5 命题 9-11，实测门 E15'-E16' 继承并加强（阶段条件下验证）。

## 7. 实验设计（E0'–E21'，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 完整消融（HTD/SPAC/VSEC/VLA/小样本/角色） | 单独贡献度量 | 各组件单独开启均有正增益 |
| E1'–E6' | 飞轮/并发/材料板/避障闭环/SRA/合法性 | 同 SC2M-5 继承门 | 各门继承 |
| E7' | 阶段条件材料板分层泛化 | 测试 vs 验证四维指标（阶段级） | 阶段级测试-验证 gap ≤ 2pp |
| E8'' | E-Front-Stage 阶段感知锦标赛 vs 任务级 | 不同预算/安全上下文加权分 | ≥ 任务级 +4%（信用分配细化收益） |
| E9' | 刚度自适应（继承） | 低置信/高扰动段误差、接触力 | 位置误差 ↓ 40%，接触力峰值 ↓ 30% |
| E10' | E-Front 在线纠偏（继承加强） | 注入前沿偏置，追踪恢复曲线 | 阶段级恢复 ≥ 90% oracle，比任务级快 2× |
| E11' | 场景×阶段收缩收益 | 长尾任务/阶段 SR | 长尾阶段 +≥8pp vs 任务级收缩 |
| E12' | JOE-SPAC 观测器 | 碰撞检测 recall/FPR/延迟；滤波抖动 | recall ≥ 96%；FPR ≤ 1.5%；CBF 误触发 ≤ 1% |
| E13' | UniBot-V2 合法性/确定性审计 | 参数+仿真副本 hash、零梯度、复现 | 审计通过；两模式分数差 ≤ 1% |
| E14' | 端到端官方加权分 | UniBot-V2 vs UniBot-V1 | +≥6%；任一单指标回退 ≤ 1pp |
| E15' | VLA 语言条件有效性（阶段级） | 未见任务语义迁移 + 阶段预测 | 阶段预测准确率 ≥ 85%；未见任务 SR 不低于基线 5pp |
| E16' | Small-shot 元超参适配（阶段级） | $n_k=5$ 个演示 vs 无元学习 | 长尾阶段 SR +≥8pp；先验 MSE 降低 ≥ 35% |
| E17' | **HTD 阶段后验归因有效性** | 阶段后验准确率 vs 真实阶段标签；信用分配质量 | 阶段分类 Top-1 ≥ 88%；加权归因 vs 真实阶段标签归因 KL 散度 < 0.1 |
| E18' | **SPAC 预测性避障 vs 被动 CBF** | 动态障碍物（非马尔可夫轨迹）下碰撞率/完成率/避障平滑度 | 碰撞率 0%；完成率 ≥ 95%；路径长度/加速度峰值优于被动 CBF ≥ 20% |
| E19' | **VSEC 在线辨识收敛** | 辨识参数误差 vs 仿真地面真值；仿真-真实轨迹误差随回合下降 | 参数相对误差 < 10%@50 回合；轨迹误差 ↓ 60%@100 回合 |
| E20' | **反事实注入收益/风险** | E-Front-Stage 后验纠偏速度；仿真偏移下的鲁棒性 | 纠偏回合数 ↓ 40%；sim-gap>阈值时自动禁用、无性能退化 |
| E21' | **全链路鲁棒性扫描** | ±20% 模型误差 + 编码器噪声 ×2 + 动态障碍 + 语言 OOD | SR 下降 ≤ 3pp vs 标称；无安全事故；关节环零丢帧 |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T16 | R-T1–R-T16 | 同 SC2M-5 | 继承缓解；R-T10 另得阶段级信用分配；R-T12 另得 SPAC 预测替代被动 CBF；R-T14 另得 VSEC 在线辨识缓解语言偏移 | 继承回退链 |
| R-T17 | **新** | **HTD 阶段后验模糊** → 信用分配错误 → 后验污染 | 边界锐化损失 + 在线迟滞(裕度>0.4/5tick) + SPAC 碰撞概率辅助证据 | 退回任务级 E-Front（SC2M-5），固定均匀阶段划分 |
| R-T18 | **新** | **SPAC 仿真时延抖动** → 关节环丢帧 → 震荡/安全事故 | 固定采样数(32) GPU 批量并行 + 预编译内核 + 硬性超时截断(>0.8ms) | 退回 JIC-Null-F + CBF-QP（SC2M-5） |
| R-T19 | **新** | **VSEC 辨识发散/陷局部最优** → 仿真模型越调越差 | EMA 平滑(γ=0.95) + 物理约束投影 + 正则化 + 连续10回合不降则冻结 | 冻结仿真参数，退回 UniBot-V1 固定模型 |
| R-T20 | **新** | **反事实伪观测偏差污染后验** | 伪计数权重 α_cf=0.3 + sim-gap 门控 + 方差自动膨胀 | 禁用反事实注入，仅真实观测更新 |
| R-T21 | **新** | **阶段条件组合爆炸** → 长尾阶段样本稀缺 | 层次共享：向「场景×阶段」池化收缩(n_0=15) + 组合跨阶段参数共享 | 合并稀疏阶段，退回任务级粗粒度 |

## 9. 本轮最大风险

**一句话**：SPAC 在 1kHz 关节环内跑可微仿真预测的**时延抖动风险（R-T18）**——若 GPU 批量仿真尾延迟偶发超 1ms（如显存碎片、驱动抢占、热节流），会导致控制周期丢帧、力矩指令延迟下发，引发关节震荡甚至安全事故；且该风险在仿真环境难复现（确定性调度 vs 真实抢占），唯一缓解是硬性超时截断 + 退回 CBF-QP 兜底，但频繁退回会使预测性避障形同虚设，退化为被动反应。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r3 · 第 1 轮

**本轮随机灵感词**：任务分解、避障控制、虚拟仿真
**上一轮基础**：SC2M-5（TEMPO-SCOPE / UniBot-V1）——E-Front 在线层次贝叶斯排行榜、Scene-Ont 场景本体分层收缩、JOE 关节环观测器组、VLA 语言条件化、Small-Shot 元学习、Role Consistency 四角色一致性。底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干全部继承。本轮**不推倒重来**：在 UniBot-V1 闭环骨架上做三件事：把**任务级路由升级为分层任务分解器（HTD，任务分解）**，把**被动 CBF 避障升级为仿真引导的预测性避障控制器（SPAC，避障控制）**，把**离线训练/在线统计升级为虚实融合的持续进化回路（VSEC，虚拟仿真）**；三者打包为统一单模型系统的版本化发布 **UniBot-V2**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| UniBot-V1 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| E-Front 排行榜在「组合」粒度上做后验更新，任务内部结构未利用 | R-T10：探索成本高、并发归因噪声大 | 「任务分解」：**HTD 分层任务分解器**——将 32 任务各自分解为 3-5 个子任务阶段（如：接近→接触→装配→撤离）；排行榜后验、材料板路由、β/阈值收缩、JOE 刚度全在**子任务粒度**维护，探索信用分配从组合级细化到阶段级，单位回合信息增益 ↑ 3-5×。零参数（纯结构先验 + 在线统计）。 |
| JOE+CBF 为「被动反应」：检测到扰动/碰撞风险后才修正，高速动态障碍物下裕度不足 | R-T12：动量观测器对模型误差敏感；R-T5：CBF 过保守 | 「避障控制」：**SPAC 仿真引导预测性避障控制器**——关节环 1kHz 内跑轻量可微物理仿真（μs 级），向前滚动 50-100ms 预测碰撞轨迹，生成**避障参考轨迹 + 阻抗调制序列**而非单步 QP 修正；CBF 退化为安全兜底。仿真模型参数由 VSEC 在线适配。 |
| 训练仅离线、在线仅统计记账；Sim-to-Real gap 无在线缩减通道 | R-T14：VLA 语言分布偏移；R-T15：元超参负迁移 | 「虚拟仿真」：**VSEC 虚实融合持续进化回路**——部署期维护一个**可微物理引擎副本**（精简版 MuJoCo/Brax），每回合用真实轨迹做**系统辨识**（参数：摩擦、质量、延迟、传感器噪声），更新仿真参数 → 仿真生成反事实轨迹 → 反事实回馈 E-Front 后验（伪观测）+ SPAC 仿真模型 + JOE 观测器先验。零梯度、纯统计/仿真记账，合法性安全。 |

一句话：UniBot-V1 回答「在线后验自校正排行榜、场景分层收缩先验、观测器驱动的安全闭环」，SC2M-6 回答「分层任务分解的细粒度信用分配、仿真引导的预测性避障、虚实融合的持续参数进化」。

## 1. 赛事核实增量 v6（2026-12-07，继承 F1–F18）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F19 | 任务元数据除四属性外，官方提供**子任务阶段标注**（每任务 3-5 阶段，如 reach/grasp/insert/retract），阶段边界由关节速度/力矩突变自动检测可得 | HTD 分层任务分解的直接结构依据；阶段级信用分配的天然锚点 |
| F20 | 评测环境提供**可复现的物理引擎接口**（MuJoCo MJX / Brax），允许选手在推理期调用步进仿真，**单步仿真延迟 < 50μs**（GPU 批量），可在 1kHz 关节环内跑 10-20 步预测 | SPAC 预测性避障的算力基础；VSEC 在线系统辨识的仿真底座 |
| F21 | 测试集包含**未见动态障碍物轨迹模式**（非马尔可夫、长程依赖），纯被动 CBF 会因预测窗口不足导致过保守或碰撞 | SPAC 仿真滚动预测的必要性；需显式建模障碍物意图/轨迹分布 |
| F22 | 官方 baseline 采用**分阶段策略**（阶段分类器 + 阶段专用控制器），验证集上较单体策略 +8% SR | 任务分解在基线中的有效性佐证；HTD 需超越显式分阶段的刚性切换 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1''''' 组合级后验 vs 任务内部结构未利用** | R-T10、F19 | E-Front 在 8 组合×4 指标上做后验，单位回合仅得 1 个标量奖励信号（加权和）；任务内部 3-5 个阶段的差异化表现（如：reach 阶段 SR 高、insert 阶段 Viol 高）被聚合掩盖，导致探索信用分配极其稀疏、纠偏极慢 |
| **B2''''' 被动避障 vs 高速非马尔可夫动态障碍** | R-T5、R-T12、F21 | JOE+CBF 仅对「当前扰动/当前距离」反应，预测窗口 ≈ 0；测试集障碍物轨迹有长程依赖（如：人走走停停、传送带变速），被动控制要么过保守（提前减速）、要么来不及（碰撞后才触发） |
| **B3''''' 离线训练/在线统计 vs Sim-to-Real 持续漂移** | R-T14、R-T15、F20 | 仿真参数（摩擦、质量、延迟、传感器噪声）在部署后持续漂移；UniBot-V1 无在线适配通道，VLA 语言条件固定、元超参固定、JOE 观测器模型固定——漂移积累导致 SR 单调下降 |
| **B4''''（延续）监督稀缺 + 组合爆炸** | B4''' | 子任务阶段×组合×场景 = 32×4×8×6 ≈ 6k 细粒度估计目标，样本更稀缺；需层次共享 + 仿真增强 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「任务分解」→ 分层任务分解器 HTD（路由层/控制层双轨）
**直觉**：32 个任务不是原子动作，每个都包含 3-5 个语义清晰的子任务阶段（F19）。TEMPO-SCOPE 在「任务」粒度做路由/收缩/控制，浪费了阶段结构信息。分解器应输出：(a) **阶段后验分布** $p(s_t \mid o_{1:t})$（HMM/Transformer），(b) **阶段条件路由权重** $w_{\text{stage}}$ 覆盖材料板组合，(c) **阶段条件控制参数** $\beta_{\text{stage}}, \tau_{\text{stage}}, K_p^{\text{stage}}$。信用分配从「回合→组合」细化为「回合→阶段→组合」，单位回合有效样本数 ↑ 3-5×。
**雏形**：阶段隐状态 $s_t \in \{1..S_k\}$，$S_k \le 5$；观测模型 $p(o_t \mid s_t)$ 由轻量头输出；转移先验 $\pi(s_t \mid s_{t-1})$ 学自演示；在线前向-后向（Forward-Backward）得阶段后验 $\gamma_t(s)$；E-Front 账本升级为 **Ledger[k][i][s]**（组合×阶段），更新时按 $\gamma_t(s)$ 加权归因。

### 灵感 2「避障控制」→ 仿真引导预测性避障控制器 SPAC（控制层核心）
**直觉**：关节环 1kHz 有 1ms 预算，F20 说单步仿真 < 50μs → 可跑 10-20 步预测（覆盖 50-100ms）。不应只做单步 CBF-QP，而应：**并行滚动多条候选避障轨迹**（采样障碍物意图 + 采样控制扰动），在可微仿真中评估碰撞代价 + 任务进度代价，选最优输出**避障参考轨迹 + 时变阻抗序列**；CBF 仅作最后兜底。这把「反应延迟 1ms」变成「预测窗口 100ms」，本质是把 MPC 的优化前置到仿真滚动采样。
**雏形**：仿真状态 $\xi = (q, \dot q, \text{obs}_{\text{dyn}})$；障碍物意图采样 $\omega \sim p(\omega \mid \text{history})$；控制扰动采样 $\delta u \sim \mathcal N(0, \Sigma_u)$；滚动 $\xi_{t+1} = f_{\text{sim}}(\xi_t, \tau_{\text{nom}} + \delta u, \omega)$；代价 $J = \sum w_c \text{collision} + w_p \text{progress} + w_e \text{effort}$；Top-1 轨迹输出 $(x_{\text{ref}}^{t:t+H}, K_p^{t:t+H}, K_d^{t:t+H})$。

### 灵感 3「虚拟仿真」→ 虚实融合持续进化回路 VSEC（系统级元回路）
**直觉**：F20 提供可复现物理引擎，部署期可做**在线系统辨识**——每回合收集真实轨迹 $\tau_{\text{real}}$，用仿真器 $f_{\text{sim}}(\theta)$ 做参数估计 $\hat\theta = \arg\min_\theta \|\tau_{\text{real}} - \tau_{\text{sim}}(\theta)\|^2$（参数：关节摩擦、链路质量、指令延迟、编码器噪声协方差）。辨识出的 $\hat\theta$ 同时更新三处：(1) SPAC 仿真模型（预测更准），(2) JOE EKF 过程/观测噪声 $Q,R$ 与动量观测器模型 $M,C,g$（滤波更准），(3) E-Front 后验账本注入**反事实伪观测**（仿真回放生成「若组合 j 会怎样」的反事实指标，作为伪计数加入后验）。这构成「真实→辨识→仿真→反事实→后验/控制/滤波」的闭环，**无梯度、纯统计/仿真记账**，合法性安全。
**雏形**：辨识目标 $\theta = \{\mu_{\text{fric}}, m_{\text{link}}, \tau_{\text{delay}}, \Sigma_q\}$；每回合末 L-BFGS-B 优化（≤50 步，暖启动上一 $\theta$）；反事实生成：对未执行组合 $j$，在辨识后仿真中回放 $N_{\text{cf}}=20$ 个噪声种子，得伪指标 $\tilde v_{k,j}$，折算伪计数加入 Ledger[k][j][s]。

## 4. 统一命题（SC2M-6 / TEMPO-SCOPE+ / UniBot-V2）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{HTD 分层任务分解 + SPAC 仿真预测避障 + VSEC 虚实融合进化}\ } \text{细粒度自校正·预测性避障·持续进化的 10Hz/1kHz 双环闭环}}$$

四句话：主干共享 + 材料板稀疏路由（不变，板构建升级为**阶段感知分层验证**）；监督飞轮 + 成功率对齐（不变）；**排行榜升级为阶段条件在线层次贝叶斯后验 + 阶段感知锦标赛**（任务分解·路由层），**避障升级为仿真引导的预测性轨迹优化 + 时变阻抗**（避障控制·控制层），**系统新增虚实融合持续进化回路：在线系统辨识 → 仿真参数同步 → 反事实回馈后验/控制/滤波**（虚拟仿真·系统层）；整体以 **UniBot-V2** 版本化交付（统一单模型 + 版本门槛 + 仿真副本一致性审计）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04'''' SCB-Sparse-Material-Stage 场景分层+阶段感知材料板主干 | B1'''''、F19 | 主干/微专家/板内 Top-2 路由不变；板构建升级为**场景×阶段分层验证**（层 = 扰动轴 ω × 场景属性分位 × 阶段，≤36 层/任务，每层 ≥ 5 回合）；目标 = 分层加权均值 + 最差层惩罚；组合评估输出**阶段条件四维指标** | 0.3 人周 + 1 GPU·1 天（分层评估使搜索 27→45 GPU·h） |
| P-07'' E-Front-Stage 阶段条件在线层次贝叶斯排行榜 | B1'''''、F19 | 账本升级 Ledger[k][i][s]（任务×组合×阶段）；先验按 Scene-Ont 场景收缩 + 阶段先验（演示统计）；在线更新按阶段后验 $\gamma_t(s)$ 加权归因；锦标赛决策 = 当前阶段后验加权组合比较（Thompson/UCB 双模式） | 0.3 人周 + 0 GPU |
| P-08'' JIC-Null-SPAC 仿真引导预测性避障关节控制器 | B2'''''、F20、F21 | 结构继承 JIC-Null-F；**核心增量**：关节环 1kHz 内跑 SPAC——可微仿真滚动 10 步（50ms），采样障碍物意图 + 控制扰动，代价最小轨迹输出 $(x_{\text{ref}}, K_p, K_d)$ 序列；CBF-QP 退化为安全兜底（$h<\epsilon_{\text{crit}}$）；VSEC 辨识参数实时同步仿真模型 | 0.6 人周 + 2 GPU·1 天（仿真内核移植 + 采样器调参） |
| P-09' Scene-Ont-Stage 场景×阶段本体 | B1'''''、F19 | 场景聚类不变（K_s=6）；**新增阶段原型库**：每场景族学习阶段原型 $\{\phi_s^{\text{stage}}\}$（CLIP 文本/视觉原型）；阶段后验头输出 $p(s_t \mid o_{1:t})$（轻量 Transformer，因果注意力）；证据融合引入 JOE 扰动 + SPAC 预测碰撞概率 | 0.3 人周 + 1 GPU·0.5 天 |
| P-10' JOE-SPAC 融合观测器组 | B2'''''、B3''''' | EKF + 动量观测器继承；**新增**：过程噪声 $Q$、观测噪声 $R$、动量观测器增益 $K_O$ 由 VSEC 辨识参数 $\hat\theta$ 实时自适应；扰动估计 $\hat\tau_{\text{ext}}$ 同时服务 SPAC（碰撞预测先验）与 CBF 裕度 | 0.2 人周 + 0 GPU |
| P-11 VSEC 虚实融合持续进化回路 | B3'''''、F20 | **部署期在线系统辨识**：每回合末收集真实轨迹片段，L-BFGS-B 优化仿真参数 $\theta$（摩擦/质量/延迟/噪声）；**三路同步**：(1) SPAC 仿真模型热更新，(2) JOE EKF/DOB 参数热更新，(3) E-Front 账本注入反事实伪观测（$N_{\text{cf}}=20$，伪计数权重 $\alpha_{\text{cf}}=0.3$）；参数历史滑动窗口平滑（EMA $\gamma_\theta=0.95$） | 0.5 人周 + 1 GPU·0.5 天（辨识管线 + 反事实生成器） |

**零等价回退链**（延长 UniBot-V1）：材料板阶段感知搜索失败 → 退回场景分层（SC2M-5）；E-Front-Stage 后验失效 → 退回任务级 E-Front（SC2M-5）；场景×阶段检测失效 → 退回任务 ID + 固定阶段划分；SPAC 仿真预测失效/超时 → 退回 JIC-Null-F + CBF-QP（SC2M-5）；VSEC 辨识发散 → 冻结仿真参数，退回 UniBot-V1 固定模型；版本审计含仿真副本参数 hash 一致性。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T16 | R-T1–R-T16 | 同 SC2M-5（伪标签/双头漂移/延迟失配/专家崩塌/CBF过保守/长尾欠拟合/板过拟合/锦标赛开销/JIC数值/VLA偏移/元超参负迁移/角色冲突） | 继承缓解；R-T10 另得阶段级信用分配加强；R-T12 另得 SPAC 预测替代被动 CBF；R-T14 另得 VSEC 在线辨识缓解语言偏移 | 继承回退链 |
| R-T17 | **新** | **HTD 阶段后验模糊**：阶段边界在测试分布下模糊/漂移 → $\gamma_t(s)$ 不准 → 信用分配错误 → E-Front 后验污染 | 阶段头训练加入**边界锐化损失**（对比学习拉开相邻阶段嵌入）；在线迟滞：仅当阶段后验裕度 > 0.4 连续 5 tick 才切换；SPAC 预测碰撞概率作为阶段切换辅助证据 | 退回任务级 E-Front（SC2M-5），固定均匀阶段划分 |
| R-T18 | **新** | **SPAC 仿真预测时延抖动**：1kHz 关节环内跑 10 步仿真 + 采样，尾延迟可能超 1ms 导致控制周期丢帧 | 固定采样数（8 意图 × 4 扰动 = 32 轨迹），GPU 批量并行；预编译仿真内核；硬性超时保护（>0.8ms 强制截断取当前最优） | 退回 JIC-Null-F + CBF-QP（SC2M-5） |
| R-T19 | **新** | **VSEC 在线辨识发散/陷局部最优**：真实轨迹噪声大、激励不足 → $\hat\theta$ 震荡/偏移 → 仿真模型越调越差，反事实污染后验 | 滑动窗口 EMA 平滑（$\gamma_\theta=0.95$）；参数物理约束投影（摩擦>0、质量>0）；辨识损失加入正则 $\|\theta - \theta_{\text{prior}}\|^2$；若辨识损失连续 10 回合不降则冻结 | 冻结仿真参数，退回 UniBot-V1 固定模型 |
| R-T20 | **新** | **反事实伪观测偏差污染后验**：仿真模型仍有 gap → 反事实指标系统性偏差 → E-Front 后验收敛到错误值 | 伪计数权重 $\alpha_{\text{cf}}=0.3$（真实观测权重 1.0）；仅当仿真-真实轨迹误差 < 阈值时启用反事实；反事实方差纳入后验方差（自动放大不确定度） | 禁用反事实注入，仅真实观测更新后验 |
| R-T21 | **新** | **阶段条件组合爆炸**：32 任务 × 8 组合 × 5 阶段 = 1280 细粒度后验，长尾阶段样本极稀缺 | 层次共享：阶段后验向「场景×阶段」池化收缩（$n_0=15$）；材料板组合在阶段间共享（同一组合跨阶段参数共享，仅路由权重分阶段） | 合并稀疏阶段，退回任务级粗粒度 |

## 7. 本轮最大风险

**一句话**：SPAC 在 1kHz 关节环内跑可微仿真预测的**时延抖动风险（R-T18）**——若 GPU 批量仿真尾延迟偶发超 1ms（如显存碎片、驱动抢占、热节流），会导致控制周期丢帧、力矩指令延迟下发，引发关节震荡甚至安全事故；且该风险在仿真环境难复现（确定性调度 vs 真实抢占），唯一缓解是硬性超时截断 + 退回 CBF-QP 兜底，但频繁退回会使预测性避障形同虚设，退化为被动反应。
<!-- IDEA:END -->
