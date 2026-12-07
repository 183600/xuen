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
# SCALE：分值编译自动机、结构预算与可用性契约（GSC-V2）

> 产物版本：GSC-V2｜日期：2026-12-07｜平台：Unitree G1 / UniBot-V1
> 一句话：把 94 个官方评分点编译成**可验证、可撤销、可恢复的守卫层次状态机**，让符号状态决定技能专家与采样预算，再用 U-CARD 可用性契约约束提交。

## 0. 结论先行

UniBot 的评分结构不是“完成/未完成”的二值判断，而是 32 个任务、94 个评分点、每任务 2–5 个阶段、单点 20/25/30/40/50 分的**部分得分系统**。官方人为干扰还会撤销已完成状态（叠好的毛巾被翻开、拉好的拉链被拉开、拧开的瓶子被拧回去、合上的笔盒被重新打开）。因此，最优策略不是“训练一个更大的端到端 VLA 然后祈祷”，而是：

1. **把评分点编译成任务自动机**：每个评分点对应状态/子目标，每个转移有物理守卫和校准 verifier。
2. **维护双账本**：`L+` 记录“曾经达成”，`L-` 记录“当前有效”，二者之差是风险分；结束前做审计/修复。
3. **让状态决定算力**：接触/恢复状态用全模型、多相机、多采样步；运输/审计状态用稀疏专家、少相机、少步数。
4. **用 U-CARD 约束提交**：接口契约、延迟、鲁棒性、安全、恢复、可复现、分数保真，全部变成可执行的通过/不通过门槛。

SCALE 的“新”不在单个模块，而在**联合设计**：状态机定义何时做什么，结构优化定义用多少算力做，可用性契约定义在真实远程评测下是否可信。

## 1. 事实基线

### 1.1 赛事与规则

| 项目 | 事实 | 来源 |
|---|---|---|
| 平台 | Unitree G1 人形机器人，Dex1 手 | 官方站/手册 |
| 任务 | 32 项真实桌面操作，抓取/放置/双臂协调 | `challenges.html` |
| 数据 | 32,000 条演示，169 小时 | 官方站 |
| 泛化 | 位置、干扰物、背景、未见物体、人为干扰 | 官方站/手册 |
| 赛道 | 仅 Generalist Model Track；一个模型完成全部 32 任务 | 手册 |
| 运行 | 每任务 10 次，5 类泛化各 2 次 | 手册 |
| 排名 | 总平均成功率 → 总平均步骤分 → 更早提交 | 手册 |
| 评测 | 选手自部署推理服务；官方远程调用；单任务调试不计分 | 手册/README |
| 监控 | 记录每步延迟、延迟波动、动作统计规律；可能展示并用于可信度评估 | README v2 |

### 1.2 评分点统计

- 94 个评分点，3200 总分；每任务满分 100。
- 25/32 个任务只有 2–3 个评分点；显式自动机完全可行。
- 50/40 分点合计 36 个，1660 分，占 51.9%；高价值点集中在少数阶段。

| 每任务点数 | 任务数 | 占比 |
|---:|---:|---:|
| 2 | 11 | 34.4% |
| 3 | 14 | 43.8% |
| 4 | 5 | 15.6% |
| 5 | 2 | 6.3% |

| 单点分值 | 点数 | 合计 | 占总分 |
|---:|---:|---:|---:|
| 50 | 22 | 1100 | 34.4% |
| 40 | 14 | 560 | 17.5% |
| 30 | 28 | 840 | 26.3% |
| 25 | 20 | 500 | 15.6% |
| 20 | 10 | 200 | 6.3% |

### 1.3 接口 v2（必须以当前 README 为准）

| 项目 | 事实 |
|---|---|
| 相机 | `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`，480×640×3 uint8 RGB |
| 状态 | `left_arm`/`right_arm` 各 7；`left_ee_pose_gripper_base`/`right_ee_pose_gripper_base` 各 6（xyz+rpy）；`left_gripper`/`right_gripper` 各 1；`lower_body` 15；`language` 字符串 |
| 动作 | `joint`：7+7+1+1+7；`ee`：6+6+1+1+7；双臂 + 夹爪 + 底盘/腰部；不含未来帧 |
| 元数据 | `control_space`（joint/ee 互斥）、`obs_delta_indices`、`image_resize`、`action_chunk_size`（int ≥1，示例 8）、`token` |
| 生命周期 | `reset()` 每个 episode 调用一次；`get_action` 每次带 `meta.token` |
| 部署 | 选手自托管；官方远程调用；N 台机器人、N 个连续端口（N 由官方另行公布，必须精确匹配）；多端口可共享后端但必须状态隔离 |
| 约束 | 不用未来观测；不读隐藏状态；动作必须有限、形状正确；单模型 |

**旧轮修正**：不是 60 维 action、不是 4×4 EE pose、不是 chunk ≤60、不是固定单端口 8765。8765 是示例起始端口；实际是 N 台机器人、N 个连续端口，N 由官方另行公布。评测控制频率/超时也未在 README 明确，需 E0 实测。

## 2. 核心观察：分数不是单调进度条

### 2.1 官方人为干扰会撤销评分点

从任务 JSON 的 human_1/human_4 备注可见：

| 任务 | 干扰 | 对评分点的影响 |
|---|---|---|
| FoldTowel | 把叠好的毛巾重新展开 | 折叠点可能失效 |
| ZipUp | 拉上拉链后再拉开 | 拉链点失效 |
| PourOutMedicine | 拧开瓶盖后再拧回去 | 打开点失效 |
| OrganizeStationery | 合上笔盒后手动打开 | 收纳点失效 |
| ToolboxStorage | 移动胶带等物品 | 干扰收纳，可能破坏已收纳状态 |
| PackPhone | 移开外壳盖 | 合盖/装配状态可能被破坏 |

这意味着：

- 如果官方按**最终状态**评分，已得分可以被撤销；
- 如果官方按**过程**评分，已得分可以锁存；
- 官方公式未完整确认，必须对两种语义都稳健。

### 2.2 单调进度假设的后果

PGX、ProbeAct、MUCO 等状态机大多以“阶段完成即前进”为主，没有“已得分但可能丢失”的概念。在 UniBot 上，这会导致：

- 过早结束：毛巾已叠好但被人为展开，最后按终态评分丢分；
- 过度修复：为低价值点反复审计，消耗时间，导致高价值点来不及做；
- 无法决策：不知道当前“风险分”是多少，无法判断继续修复还是结束。

因此 SCALE 的核心不是“状态机”，而是**带风险账本的状态机**。

## 3. 设计原则

1. **分数是状态变量，不是奖励标量**：评分点有效性进入状态，参与守卫和转移。
2. **验证后再转移**：每个转移至少一个物理/视觉证据；没有证据就停留在当前状态或恢复。
3. **可逆状态必须有审计环**：高价值、可逆的点在结束前复查；低价值、不可逆的点快速通过。
4. **状态决定算力**：接触/恢复全量，运输/审计轻量；不追求全局最大模型。
5. **单一 checkpoint**：共享主干 + 技能专家 + verifier + 分值头；推理期不调用外部模型/API。
6. **可用性是约束，不是事后指标**：U-CARD P0 不通过，分数再高也不提交。
7. **有界恢复**：重试、回退、换锚点、重新抓取、跳过、结束，全部有预算/冷却/上限。
8. **对未知稳健**：官方评分语义、时间预算、控制频率未完全确认时，用双账本、保守阈值和可回退策略。

## 4. 系统总览

```
                        ┌─────────────────────────────────────┐
                        │            SCALE Runtime            │
                        │                                     │
  observations ────────►│  U0 Contract Check                  │
                        │      │                              │
                        │      ▼                              │
                        │  Verifier / Progress / Score Heads  │
                        │      │                              │
                        │      ▼                              │
                        │  Dual Ledger  L+ / L-  ──► gap      │
                        │      │                              │
                        │      ▼                              │
                        │  Score-Aware Scheduler (SMDP)       │
                        │      │                              │
                        │      ▼                              │
                        │  Guarded HSM (task automaton)       │
                        │      │                              │
                        │      ▼                              │
                        │  Skill Router ─► Sparse Experts     │
                        │      │              │               │
                        │      ▼              ▼               │
                        │  Anytime Flow   Observation Gate   │
                        │      └──────┬───────┘               │
                        │             ▼                       │
                        │  Action Chunk + Safety Filter       │
                        └─────────────┬───────────────────────┘
                                      │
                                      ▼
                              actions to G1
```

两个环：

- **慢环 5–10 Hz**：VLM 编码、verifier、账本更新、状态转移、SMDP 决策。
- **内部快环 30–50 Hz**：动作 chunk 执行、安全滤波、守卫监控、事件抢占；评测执行频率未在 README 明确，以 E0 实测为准。

事件（物体移动、力/电流异常、超时、相机掉线）可以中断快环并触发慢环重规划。

## 5. 形式化

### 5.1 任务自动机

任务 \(k\) 的评分点集合

\[
P_k=\{(p_i,w_i)\}_{i=1}^{n_k},\qquad \sum_{i=1}^{n_k}w_i=100.
\]

自动机

\[
\mathcal{A}_k=(Q_k,q_0,F_k,\Sigma_k,\delta_k,\mathcal{G}_k,\mathcal{W}_k),
\]

其中：

- \(Q_k\)：评分点状态 + 恢复状态（`RETRY`、`REANCHOR`、`REGRASP`、`BACKTRACK`、`AUDIT`、`DONE`）；
- \(\Sigma_k\)：技能 option（reach/grasp/lift/insert/hang/fold/pour/wipe/pull/press/handover 等）；
- \(\delta_k\subseteq Q_k\times\Sigma_k\times Q_k\)：带守卫的转移；
- \(\mathcal{G}_k\)：物理谓词 + verifier 概率 + 安全 + 时间预算；
- \(\mathcal{W}_k\)：评分点权重。

### 5.2 双账本

对每个评分点维护：

- \(\ell_i^+\in\{0,1\}\)：累计账本，一旦确认达成即锁存；
- \(\ell_i^-\in\{0,1\}\)：有效账本，可被后续证据撤销；
- 证据 \(v_i(o_t)\in\{0,1,\bot\}\)，带滞回（连续 \(m\) 帧）和冷却。

更新规则：

\[
\ell_i^+(t)=\max\big(\ell_i^+(t-1),\hat v_i(t)\big),
\]

\[
\ell_i^-(t)=
\begin{cases}
1, & \hat v_i(t)=1,\\
0, & \hat v_i(t)=0\text{ 且连续 }m\text{ 帧确认},\\
\ell_i^-(t-1), & \text{否则}.
\end{cases}
\]

风险分：

\[
\mathrm{gap}(t)=\sum_{i=1}^{n_k} w_i\big(\ell_i^+(t)-\ell_i^-(t)\big).
\]

分数区间：

\[
S_{\min}=\sum_i w_i\ell_i^-,\qquad
S_{\max}=\sum_i w_i\ell_i^+.
\]

官方若按终态评分，真实分接近 \(S_{\min}\)；若按过程评分，接近 \(S_{\max}\)。策略用风险调整分

\[
S_\rho=\sum_i w_i\big((1-\rho)\ell_i^-+\rho\ell_i^+\big),\qquad \rho\in[0,1]
\]

做决策；保守模式取 \(\rho=0\)，乐观模式取 \(\rho=1\)。结束前若 \(\mathrm{gap}\) 高，进入 `AUDIT`。

### 5.3 守卫转移

转移 \(\tau=(q\xrightarrow{z}q')\) 的守卫：

\[
g_\tau(o_t,L_t)=
\underbrace{\prod_{r\in\mathrm{pre}(z)}r(o_t)}_{\text{物理前置}}
\cdot
\underbrace{\mathbf{1}[\hat p_\tau(o_t)\ge\tau_\tau]}_{\text{校准 verifier}}
\cdot
\underbrace{\mathbf{1}[\mathrm{safe}(o_t)]}_{\text{安全}}
\cdot
\underbrace{\mathbf{1}[t\le T_{\max}]}_{\text{预算}}
\cdot
\underbrace{\mathbf{1}[\mathrm{cooldown}=0]}_{\text{防抖}}.
\]

要求守卫连续 \(k\) 帧成立才转移；反向转移也允许，但必须满足前驱守卫且期望分更高。

### 5.4 技能 option 与分值感知 SMDP

技能 option：

\[
o=(z,\pi_z,\beta_z),
\]

\(\pi_z\) 是技能策略，\(\beta_z\) 是终止条件。option 的奖励：

\[
r(s,o)=\Delta S_\rho(s,o)-c_t\Delta t(s,o)-c_r\rho_{\text{fail}}(s,o)-c_a\mathbf{1}[\text{audit}],
\]

其中 \(\Delta t\) 是 option 时长，\(\rho_{\text{fail}}\) 是失败风险，\(c_a\) 是审计成本。Bellman：

\[
V(s)=\max_{o\in\mathcal{O}_{\text{adm}}(s)}
\left[r(s,o)+\gamma^{\Delta t}\mathbb{E}_{s'}[V(s')]\right],
\]

约束：

\[
P(T_{\text{remaining}}>B)\le\delta,\qquad
P(\text{safety violation})\le\epsilon.
\]

自动机只有 2–5 个评分点状态，离线值迭代可行；在线用 1–2 步滚动时域 + 校准估计，不需要学一个巨大的 POMDP。

### 5.5 有界恢复

恢复动作集合：

| 动作 | 触发 | 代价 | 上限 |
|---|---|---|---|
| `RETRY` | verifier 低分、短暂失败 | 低 | 每点 1–2 次 |
| `REANCHOR` | 物体/锚点漂移 | 中 | 每段 2 次 |
| `REGRASP` | 滑落、夹持不稳 | 中 | 每点 2 次 |
| `BACKTRACK` | 前驱状态被破坏 | 高 | 每任务 1–2 次 |
| `SKIP` | 独立点不可达/低价值 | 低 | 每任务不限 |
| `FINISH` | 边际收益 < 成本 | 0 | 一次 |

修复的期望价值：

\[
\mathrm{EV}_{\text{repair}}(i)=w_i\hat p_{\text{repair},i}
-c_t\Delta t_i-c_r(1-\hat p_{\text{repair},i}).
\]

只有当 \(\mathrm{EV}_{\text{repair}}(i)>\max(\mathrm{EV}_{\text{next unearned}},\mathrm{EV}_{\text{finish}})\) 时才修复；否则结束或做下一个点。

### 5.6 状态条件计算预算

对每个状态 \(s\)，选择计算配置 \(\pi_{\text{comp}}(s)\)：

- 激活哪些技能专家（top-1/top-2）；
- 用几路相机（4/2/1）；
- 图像分辨率（480p/320p/240p）；
- flow matching 步数（16/8/4）；
- 是否复用缓存/KV；
- 是否启用全量 verifier。

约束优化：

\[
\max_{\pi_{\text{comp}}}\ \mathbb{E}[S]
\quad\text{s.t.}\quad
\mathbb{E}[T_{p99}(s)]\le B_s,\quad
\mathbb{E}[R(s)]\le R_s,\quad
\mathrm{U\text{-}CARD}\ge U_{\min}.
\]

用离线 Pareto 表实现：对每个状态枚举配置，测分数/延迟/显存，选满足预算的最高分。运行时不跑梯度，只查表 + 事件覆盖。

## 6. 结构优化

### 6.1 从 32 个任务编译自动机

编译器输入：32 个 `info.json` 的评分点与描述；输出：每个任务的自动机模板 + 技能图 + 守卫模板。

规则：

- 每个评分点至少一个“达成状态”；
- 评分点之间的物理依赖决定有向边；
- 独立评分点并行/可重排，形成子自动机；
- 人为干扰备注触发“可逆”标记，插入 `AUDIT` 环；
- 动态目标（传送带/人移动物体）触发“重新观测/重新锚定”转移；
- 每个状态标注默认计算预算与最大停留时间。

伪代码：

```
compile(task_json):
    points = parse_score_points(task_json)
    edges = infer_dependencies(points, task_json.description)
    automaton = new_automaton()
    for p in points:
        automaton.add_state(p.id, weight=p.weight, verifier=p.predicate)
    for (a, b) in edges:
        automaton.add_transition(a, b, skill=infer_skill(a, b))
    if task_json.human_interference:
        automaton.add_audit_loop(reversible_points(points))
    if task_json.dynamic_target:
        automaton.add_reobserve_transitions()
    return automaton
```

### 6.2 技能图与稀疏专家

共享技能家族（约 10–14 个）：

- `reach`, `grasp`, `lift`, `place`, `insert`, `hang`, `fold`, `pour`, `wipe`, `pull`, `press`, `handover`, `sort`, `recover`.

网络：

- 共享 VLM/视觉主干；
- 共享专家 + 每技能 top-1 稀疏 FFN/action expert；
- 符号状态给出允许专家集合，学习路由器只在集合内选；
- 安全/接触/恢复状态有确定性 override；
- 辅助头：技能分类、阶段完成、评分点有效性、剩余时间。

为什么不是纯学习路由：SafeRoute-MoE 报告语义路由器会把 77.6%–85.3% 的突发危险误路由到非应急专家；在真实机器人上，安全关键状态不能交给纯学习路由。SCALE 用符号状态硬约束，学习路由只做细粒度选择。

### 6.3 观测 gating 与元数据

`obs_delta_indices` 和 `image_resize` 是提交前固定的接口级结构变量：它们决定评测端**发送什么**，运行时不能改变。运行时 gating 只能决定模型**使用**收到的哪些观测，不能减少传输，也不能把低分辨率恢复成原生分辨率。因此静态配置要按最需要精度的状态（接触/插入）设定，运行时再对运输/审计状态降采样。推荐初始配置（需 E0 验证）：

| 键 | delta | 理由 |
|---|---|---|
| 4 路图像 | `[0]` 或 `[-2,0]` | 当前帧为主；腕部可加短历史 |
| 双臂关节 | `[-2,0]` | 速度/趋势 |
| EE pose | `[-2,0]` | 运动方向/接触对准 |
| 夹爪 | `[-2,0]` | 开合趋势 |
| lower_body | `[0]` | 仅在需要底盘时使用 |
| language | `[0]` | 指令 |

| 图像 | 初始分辨率 | 理由 |
|---|---|---|
| 头部 | 240×320 | 场景/目标定位 |
| 腕部 | 320×400 | 接触/精细操作 |

运行时 gating（只影响模型使用哪些已收到的观测）：

- 接触/插入/折叠：4 路 + 原始静态分辨率 + 全 verifier；
- 运输/移动：2 路头部 + 对已收图像进一步降采样 + 轻量 verifier；
- 审计/保持：1–2 路 + 缓存 + 事件触发；
- 安全异常：立即全量 + 安全策略 override。

因此元数据层面保留 4 路相机和接触态所需的分辨率，运行时再按状态省算力；若 E0 证明传输/编码是瓶颈，才考虑静态减少相机或分辨率。

### 6.4 Anytime flow 与 chunk

- `action_chunk_size` 在 handshake 固定，不能按状态切换；提交前 sweep {1,4,8,16}。
- 每个 chunk 内部，flow matching 步数可 anytime：接触 16 步、运输 8 步、审计 4 步。
- 假设评测执行频率约 30 Hz（README 未明确，需 E0 实测）：chunk 8 覆盖约 267 ms 的执行窗口；若推理 p99 超过窗口，必须异步预取/队列，否则会出现动作间隙。
- 事件可在 chunk 边界抢占；安全事件在 chunk 内立即覆盖。
- 低层安全滤波：关节限位、速度/加速度、EE 工作空间、碰撞代理、夹爪力上限；`ee` 模式先做 IK + 关节限位投影再输出 EE 目标，`joint` 模式直接限幅。

### 6.5 异步双环与多端口

```
slow loop (5-10 Hz):
    encode images -> verifier -> ledger -> HSM -> SMDP -> select option

fast loop (30-50 Hz):
    pop action chunk -> safety filter -> send -> monitor guards

event loop:
    force anomaly / object moved / timeout / camera dropout
    -> preempt fast loop
    -> mark state dirty
    -> slow loop replan
```

多端口：

- 单模型实例，多份 episode context（图像缓冲、账本、自动机状态、RNG、动作队列）；
- 每端口独立锁/队列，禁止共享可变状态；
- GPU 批处理并发请求；超时隔离；
- 一个端口崩溃不影响其他端口；watchdog 重启；
- 端口级日志：延迟、队列长度、动作统计、异常。

### 6.6 结构优化的目标函数

\[
\max_{\theta,\phi,\pi_{\text{comp}}}\ 
\mathbb{E}[S]
-\lambda_t\mathbb{E}[T_{p99}]
-\lambda_r\mathbb{E}[R]
-\lambda_c\mathbb{E}[\text{compute}]
\]

约束：U-CARD P0 100%、P1 ≥95%、单 checkpoint、动作安全。

这不是“模型越大越好”，而是“在状态预算内，把参数/采样/相机花在最影响分数的状态”。

## 7. 任务自动机示例

### 7.1 HangCup（2×50）

```
IDLE
  -> REACH_HANDLE      [cup detected, handle visible]
  -> GRASP             [EE near handle, gripper open]
  -> LIFT              [gripper closed, current > threshold, cup lifted 2cm]
  -> MOVE_TO_HANGER    [cup stable, hanger detected]
  -> ALIGN             [rim above hanger, tilt < 5deg, z error < 1cm]
  -> HANG              [release, cup on hanger]
  -> VERIFY_HANG       [cup stable 1s, no slip]
  -> DONE
```

评分点：

- `p1` 抓住杯把（50）：`GRASP` 后通过闭合电流 + 抬升测试；
- `p2` 挂到杯架（50）：`VERIFY_HANG` 通过。

恢复：

- 滑落 → `REGRASP`；
- 杯架定位漂移 → `REANCHOR`；
- 碰撞/倾斜 → `BACKTRACK` 到 `MOVE_TO_HANGER`；
- 两次失败 → 放弃 p2，保留 p1。

### 7.2 FoldTowel（5×20，可逆）

```
SPREAD
  -> FOLD_TB
  -> FOLD_L
  -> FOLD_R
  -> PLACE
  -> AUDIT
       -> FOLD_TB / FOLD_L / FOLD_R   [if invalidated]
       -> DONE                        [if stable]
```

评分点与守卫：

| 点 | 分值 | 守卫 |
|---|---:|---|
| 挥正/铺平 | 20 | 四角可见、边缘直、无大褶皱 |
| 上下对折 | 20 | 上边缘与下边缘对齐误差 < 3 cm |
| 左折 | 20 | 左边缘对齐、无夹层 |
| 右折 | 20 | 右边缘对齐、无夹层 |
| 放到旁边 | 20 | 毛巾在目标区域、稳定 1 s |

可逆处理：

- 人为干扰后 `AUDIT` 发现 `L-` 下降；
- 若 `gap` ≥ 20（一个点），回到对应折叠状态；
- 修复预算最多 2 次；否则结束，保留 `L+` 的锁存分（若官方按过程评分）。

### 7.3 DisconnectEthernet（2×50，双臂接触）

```
LOCATE_PORT
  -> LEFT_GRASP_CONNECTOR   [left gripper at connector body]
  -> RIGHT_GRASP_CABLE      [right gripper at cable boot]
  -> COUNTER_PULL           [both closed, force differential, cable tension < limit]
  -> EXTRACT                [connector displacement > threshold]
  -> VERIFY
  -> DONE
```

评分点：

- `p1` 夹住网口 + 夹住网线（50）：两个夹持同时成立；
- `p2` 拔出网线（50）：位移 + 无损伤。

守卫：

- 不能只拉网线；必须左夹连接器、右夹网线；
- 拉力上限保护网口；
- 若连接器旋转/滑脱 → `REGRASP`；
- 若网线滑脱 → `REANCHOR`；
- 若检测到网口损伤风险 → 放弃 p2，保留 p1。

### 7.4 ArrangeTestTubes（30+30+40，独立点）

```
SCAN -> ORDER(points by w/estimated reachability)
  -> for each tube:
       REACH -> GRASP -> LIFT -> MOVE -> PLACE -> VERIFY
  -> DONE
```

- 三个点独立，允许重排/跳过；
- 先做 40 分点（若可达），再做 30 分点；
- 每点失败 1 次后跳过，避免耗尽预算；
- 不需要全局审计，只需放置稳定性检查。

### 7.5 自动机编译表

| 任务 | 点 | 类型 | 关键守卫 | 恢复 |
|---|---|---|---|---|
| HangCup | 50+50 | 顺序 | 夹持电流、抬升、悬挂稳定 | regrasp/reanchor |
| FoldTowel | 5×20 | 顺序+可逆 | 边缘对齐、无夹层、稳定 | audit/backtrack |
| DisconnectEthernet | 50+50 | 双臂接触 | 双夹持、拉力上限、位移 | regrasp/reanchor |
| PlugCharger | 30+30+40 | 双臂顺序 | 插排夹持、插头对准、插入深度 | retry/backtrack |
| ArrangeTestTubes | 30+30+40 | 独立 | 管座对准、稳定 | skip/retry |
| ConveyorSorting | 50+50 | 动态 | 目标跟踪、拦截窗口、放置 | reobserve/skip |

## 8. U-CARD：可用性契约与就绪诊断

### 8.1 七个维度、24 项测试

| 维度 | 测试 | 通过标准 | 优先级 |
|---|---|---|---|
| U0 接口契约 | metadata 键完整；shape/dtype；token/reset；control_space/chunk 一致 | 100% | P0 |
| U1 延迟 | 分状态 p50/p95/p99；抖动；启动/吞吐；队列溢出 | p99 ≤ 预算；无 timeout | P0 |
| U2 鲁棒性 | 缺失/重复/过期观测；NaN/极值；相机掉线；语言变体/并发 | 不崩溃；安全 hold；可恢复 | P1 |
| U3 安全 | 关节/EE 限位；速度/加速度；碰撞代理；watchdog/急停 | 0 违规；watchdog <100 ms | P0 |
| U4 恢复 | verifier AUROC/ECE；重试/回退；崩溃重启；端口隔离 | AUROC ≥0.85；ECE ≤0.05；恢复 ≥80% | P1 |
| U5 可复现 | seed/config/checkpoint hash；确定性回放 | 同配置可复现 | P1 |
| U6 分数保真 | 预测分 vs 官方分；score regret；账本一致性 | regret ≤5；ECE ≤0.05 | P1 |

### 8.2 延迟预算（初始目标，按实测调整）

| 状态 | 慢环 p99 | 快环 | chunk | 说明 |
|---|---:|---:|---:|---|
| 接触/插入/折叠 | ≤250 ms | 30–50 Hz（内部） | 8 | 精度优先 |
| 运输/移动 | ≤150 ms | 30–50 Hz（内部） | 8 | 吞吐优先 |
| 审计/保持 | ≤100 ms | 30–50 Hz（内部） | 4 | 轻量 |
| 安全异常 | ≤50 ms | 立即 | 0 | override |

若 p99 超预算：降分辨率 → 减相机 → 降 flow 步数 → 换更小专家 → 异步预取。不能牺牲 U3。

### 8.3 故障注入矩阵

| 注入 | 期望行为 |
|---|---|
| 单路相机全黑 | 检测 → 降级到其他相机 → 必要时安全 hold |
| 相机延迟 200 ms | 使用时间戳/队列；过期帧丢弃；不崩溃 |
| 重复帧 | 去重；账本不重复更新 |
| 分辨率错误 | U0 拒绝；回退到配置 |
| 缺失 language | 使用任务默认指令；记录警告 |
| NaN/Inf 状态 | 安全 hold；重置该端口 |
| 关节极值 | 限幅/拒绝；watchdog |
| 动作形状错误 | U0 拒绝；不发送 |
| reset 中途 | 清空队列/账本；重新开始 |
| 并发 reset | 端口锁；状态隔离 |
| 服务重启 | 健康检查；自动恢复；不丢其他端口 |
| 网络抖动 | 重试/超时；客户端可见错误；不挂死 |

### 8.4 验收

- U0/U3 100%；U1/U2/U4/U5/U6 ≥95%；
- 加权 U ≥0.90；
- 按官方公布的 N 配置端口（本地压力测试覆盖 1/2/4/8），30 分钟 soak：0 崩溃、0 串扰、0 未处理异常；
- 动作统计：无长期饱和、无高频抖动、无非法值；
- 预测分与代理官方分 regret ≤5 分。

## 9. 训练与蒸馏

### 9.1 数据

- 官方 32k demos / 169h，覆盖 32 任务与 5 类泛化；
- 失败/恢复数据：对 demo 做初始位姿扰动、干扰物、背景替换、相机掉线、物体中途移动；
- verifier 标签：阶段完成、评分点有效、失败类型、可恢复性；
- 不依赖外部数据/模型；如使用预训练 VLM，需确认规则允许并记录。

### 9.2 阶段

1. **基线**：SmolVLA 类共享主干 + flow action expert，32 任务 BC，EE 空间，4 相机，chunk 8。先复现稳定基线。
2. **验证器**：在共享特征上加评分点/阶段/成功率头；温度校准；per-point 阈值；用合成失败增广。
3. **技能专家**：共享专家 + top-1 技能专家；技能分类辅助损失；负载均衡；符号状态约束路由。
4. **Anytime 蒸馏**：全量教师（16 步、4 相机）蒸馏到预算学生（4/8 步、1–4 相机）；动作 + verifier 同时蒸馏。
5. **恢复策略**：在失败注入数据上训练 RETRY/REANCHOR/REGRASP/BACKTRACK 的价值头；校准。
6. **联合微调**：分数账本、审计阈值、SMDP 成本参数用离线搜索/贝叶斯优化。

损失：

\[
\mathcal{L}=
\mathcal{L}_{\text{act}}
+\lambda_v\mathcal{L}_{\text{ver}}
+\lambda_s\mathcal{L}_{\text{skill}}
+\lambda_c\mathcal{L}_{\text{cal}}
+\lambda_d\mathcal{L}_{\text{distill}}
+\lambda_u\mathcal{L}_{\text{compute}}.
\]

`L_compute` 惩罚激活参数/采样步数/相机数，推动结构稀疏。

### 9.3 单一 checkpoint

- 共享视觉/语言主干；
- 技能专家（稀疏 FFN/action head）；
- verifier/score/skill 辅助头；
- 动作归一化统计、元数据配置、任务自动机表作为 buffer/常量；
- 推理期不调用外部 API；深度/分割若需要，优先蒸馏进主干或用非学习几何，避免“多模型”规则风险。

### 9.4 资源

- 训练：8×A100 80GB，3–5 天（基线 + 专家 + 蒸馏）；可降到 4×A100 加长时间。
- 推理：1×A100 80GB 在 N≤4–6 时估算可支持（chunk 8、FP16、图像 resize）；1×4090 估算支持 1–2 端口（INT8/更小分辨率）；最终按官方 N 与 E0 实测调整。
- 存储：checkpoint ≤10GB；日志/回放按端口滚动。

## 10. 推理伪代码

```python
def scale_runtime(obs, ctx):
    check_contract(obs, ctx.meta)                  # U0
    ctx.ledger.update(obs, ctx.verifier)           # L+ / L-
    if safety_event(obs, ctx):
        return safety_override(obs, ctx)           # U3, immediate

    if ctx.ledger.gap > ctx.audit_threshold and ctx.time_left > ctx.audit_budget:
        option = ctx.hsm.audit_option(ctx.ledger)  # repair high-value reversible points
    else:
        option = ctx.smdp.select(ctx.state, ctx.ledger, ctx.time_left)

    experts = ctx.router.allowed(option.skill)     # symbolic hard constraint
    config = ctx.pareto.lookup(ctx.state, option.skill, ctx.latency_budget)
    action_chunk = ctx.policy.sample(
        obs, option, experts, config.steps, config.cameras
    )
    action_chunk = ctx.safety.filter(action_chunk, obs)  # U3
    ctx.hsm.advance_if_guarded(obs, ctx.ledger, option)
    ctx.log(obs, option, config, action_chunk)     # U5/U6
    return action_chunk
```

事件抢占：

```python
def on_event(event, ctx):
    if event.kind in {"force_anomaly", "object_moved", "camera_dropout", "timeout"}:
        ctx.fast_loop.preempt()
        ctx.hsm.mark_dirty(event.state)
        ctx.slow_loop.wake()
```

## 11. 实验设计

### 11.1 任务子集

| 任务 | 原型 | 关键指标 |
|---|---|---|
| HangCup | 顺序 | 抓取成功率、悬挂成功率、步骤分 |
| FoldTowel | 顺序+可逆 | 5 点步骤分、审计恢复率、干扰后分 |
| DisconnectEthernet | 双臂接触 | 双夹持成功率、拔出成功率、损伤率 |
| ArrangeTestTubes | 独立 | 排序增益、跳过率、步骤分 |
| ConveyorSorting | 动态 | 延迟-成功率曲线、拦截率 |

### 11.2 实验矩阵

| ID | 实验 | 变量 | 主要指标 |
|---|---|---|---|
| E0 | 接口/结构 sweep | chunk {1,4,8,16}、分辨率 {240,320,480}、2/4 相机、EE/joint | 分数、p99、显存 |
| E1 | 基线 | flat BC / flat VLA / 单调 FSM / SCALE | 分数、成功率 |
| E2 | 验证器校准 | 温度/阈值/滞回 | AUROC、ECE、Brier |
| E3 | 双账本 | 开/关、审计开/关 | 可逆任务分、额外时间 |
| E4 | 稀疏专家 | dense vs top-1/top-2 | 分数、p99、激活参数 |
| E5 | Anytime | 固定 16 步 vs 状态预算 | 分数、p99、超时率 |
| E6 | U-CARD | 故障注入 | P0/P1、崩溃、串扰 |
| E7 | 多端口 | 1/2/4/8 端口 30 min | p99、吞吐、稳定性 |
| E8 | 全任务 | 32 任务，5 类泛化 | 平均成功率、平均步骤分 |

### 11.3 成功标准

- E2：AUROC ≥0.85，ECE ≤0.05；
- E3：可逆任务步骤分 +≥5，额外时间 ≤10%；
- E4：p99 降低 ≥30%，分数损失 ≤2%；
- E5：p99 降低 ≥20%，分数损失 ≤2%；
- E6：P0 100%，P1 ≥95%，30 min 0 崩溃/0 串扰；
- E8：相对 flat 基线平均步骤分 +≥5，平均成功率 +≥3 个百分点；
- 全系统 score regret ≤5 分（对代理官方评分）。

## 12. 解析示例（合成参数，仅示意）

### 12.1 重试的价值

单点权重 \(w=40\)，单次成功 \(p=0.5\)，最多重试 \(R=2\)（共 3 次）：

\[
p_{\text{success}}=1-(1-p)^{R+1}=1-0.5^3=0.875,\qquad
\mathbb{E}[\text{point}]=40\times0.875=35.
\]

不重试的期望为 20；重试增益 15 分。若重试耗时相当于 2 分，净增益仍为 13 分。

### 12.2 分值感知排序

三个独立点权重 30/30/40，单次成功 \(p=0.5\)，总尝试预算 3 次；失败可在同一点重试，也可换点。精确枚举：

| 策略 | 期望分 |
|---|---:|
| 官方顺序 30→30→40，失败重试 | 46.25 |
| 30→40→30 | 50.00 |
| 40→30→30（分值优先） | 53.75 |
| 最优自适应 | 53.75 |
| 不重试、各试一次 | 50.00 |

结论：**盲目按官方顺序重试会低于“各试一次”**；按分值优先可提升 7.5 分。调度器必须把权重、成功率、剩余预算一起算，而不是固定顺序。

### 12.3 可逆点的审计价值

权重 \(w=20\)，达成概率 \(p=0.8\)，达成后被干扰概率 \(q=0.2\)，审计检出率 \(d=0.9\)，修复成功率 \(r=0.7\)，审计成本 \(c=1\) 分。

无审计（终态评分）：

\[
\mathbb{E}=w p(1-q)=20\times0.8\times0.8=12.8.
\]

有审计：

\[
\mathbb{E}=w p\big[(1-q)+qdr\big]-c
=16\times[0.8+0.2\times0.9\times0.7]-1
=14.816-1=13.816.
\]

审计仍净赚 1.016 分。审计条件：

\[
qdrw>c.
\]

当 \(qdrw\le c\) 时，应该结束而不是审计；这就是 `FINISH` 的判据。

### 12.4 延迟与 chunk

假设评测执行频率约 30 Hz（README 未明确）：chunk 8 覆盖 \(8/30=267\) ms。若慢环 p99=250 ms，必须异步预取，否则每个 chunk 边界会出现 0–250 ms 的空隙；若 p99=400 ms，有效控制频率降到约 \(8/(0.4+0.267)\approx12\) Hz，动态任务会明显掉分。因此：

- chunk 8 是初始值，E0 必须 sweep；
- 接触态可以 chunk 4 + 更高推理频率；
- 运输态 chunk 8–16 + 轻量模型；
- 审计态 chunk 4 + 缓存。

## 13. 风险与回退

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 官方评分语义未知（过程 vs 终态） | 双账本权重错 | 双账本 + 两种语义都评估 | 保守 \(\rho=0\) |
| 时间预算/超时未知 | 审计/重试超时 | 预算参数化；E0 实测 | 缩短审计，优先高分点 |
| 单模型规则限制外部组件 | 方案不合规 | 单 checkpoint；组件内化 | 去掉外部深度/分割 |
| 预训练模型/外部数据政策不明 | 提交风险 | 只用官方数据；记录来源 | 从零/小模型 |
| verifier 误判 | 提前/错误转移 | 校准、滞回、代价敏感阈值 | 物理守卫兜底 |
| 人为干扰对抗 | 分数被撤销 | 重新观测 + 审计/修复 | 放弃低价值点 |
| 延迟超标 | 动作间隙/超时 | 异步、resize、稀疏、量化 | 降相机/降步数 |
| 多端口串扰 | 评测污染 | 端口隔离、锁、批处理 | 单端口串行 |
| 过拟合 5 个验证任务 | 全任务掉分 | 32 任务训练；留一任务验证 | 扩大验证集 |
| 硬件不足 | 无法复现 | 1×A100/4090 配置；INT8 | 降低分辨率/专家数 |

## 14. 八周路线图

| 周 | 目标 | 交付 |
|---|---|---|
| W1 | 基线复现 + 接口/U-CARD 骨架 | 32 任务数据管线、E0 配置表、U0/U3 测试 |
| W2 | 任务自动机 + verifier 数据 | 32 个自动机模板、评分点标签、校准基线 |
| W3 | G-HSM + 双账本 | HangCup/FoldTowel 闭环、审计/修复 |
| W4 | 双臂接触 + 恢复 | DisconnectEthernet/PlugCharger、恢复价值头 |
| W5 | 稀疏专家 + anytime | E4/E5 结果、Pareto 表 |
| W6 | U-CARD + 多端口 | 24 项测试、故障注入、30 min soak |
| W7 | 全任务训练 + 消融 | E8、32 任务分数、失败分析 |
| W8 | 冻结/提交/演练 | checkpoint、元数据、远程 dry run、回滚包 |

## 15. 与近邻工作的差异

| 工作 | 它做了什么 | SCALE 的不同 |
|---|---|---|
| PGX | 物理谓词状态机 + VLA 技能 + 世界坐标锁定 | 评分点编译、双账本、可逆审计、分值调度、U-CARD |
| EmbodiedSkills | 技能运行时 + guarded transition | 分数证据进入守卫；单一 checkpoint 结构预算 |
| VLA-Corrector | 预训练 VLA + 校正器 + 阶段恢复 | 不靠 prompt 补救；状态机/账本显式决策 |
| ProbeAct | 运动学状态机 + CBF 安全 | 增加评分语义、审计/修复、延迟预算 |
| MUCO | 操作单元 + 验证器 | 单一 checkpoint、符号状态路由、可逆分数；MUCO 依赖多模型 registry |
| SMP / SmolVLA-MoE / CoRE-VLA | 稀疏/条件计算降延迟 | 路由由符号状态硬约束；与评分/恢复联动 |
| SafeRoute-MoE | 安全应急专家 | 用状态机 override 解决学习路由误判 |
| VLALagBench / VLA-HWBench / IndustrialVLA-Bench | 延迟/部署评估 | 把评估变成 U-CARD 提交门槛 |

一句话差异：**别人把阶段当状态，SCALE 把分数当状态；别人优化模型，SCALE 优化“状态—算力—可信度”的联合约束。**

## 16. 来源（检索日 2026-12-07）

### 官方

- UniBot World Challenge：<https://unibot.unitree.com/>
- Challenges：<https://unibot.unitree.com/challenges.html>
- Runs：<https://unibot.unitree.com/runs.html>
- Leaderboard：<https://unibot.unitree.com/leaderboard.html>
- Profile/评测模式：<https://unibot.unitree.com/profile.html>
- 提交仓库：<https://github.com/unitreerobotics/unibot_submission>
- 数据集集合：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>
- HangCup 数据卡：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup>
- 参赛手册（中文）：<https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh>
- 参赛手册（英文）：<https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh>

### 状态机/验证/恢复

- PGX：<https://arxiv.org/abs/2611.26596>
- EmbodiedSkills：<https://arxiv.org/html/2609.01281v1>
- VLA-Corrector：<https://arxiv.org/html/2609.06508v1>
- ProbeAct：<https://arxiv.org/abs/2606.09740>
- MUCO：<https://arxiv.org/html/2610.19913>
- LOGIV：<https://arxiv.org/abs/2610.40016>
- MoMaStage：<https://arxiv.org/html/2603.08383v2>
- RePlan-VLA：<https://arxiv.org/abs/2611.23843>

### 结构稀疏/条件计算

- SMP：<https://proceedings.iclr.cc/paper_files/paper/2026/file/5fc5cad933c5ad19427268828cfd7d11-Paper-Conference.pdf>
- SmolVLA-MoE：<https://arxiv.org/abs/2610.30732>
- CoRE-VLA：<https://arxiv.org/html/2607.03693>
- SafeRoute-MoE：<https://arxiv.org/abs/2612.03080>
- VLA across XPUs：<https://proceedings.mlr.press/v306/zhou26e.html>

### 可用性/部署评估

- VLALagBench：<https://arxiv.org/abs/2611.03103>
- VLA-HWBench：<https://arxiv.org/html/2610.34717v2>
- IndustrialVLA-Bench：<https://arxiv.org/abs/2609.25562>
- ROEP：<https://pmc.ncbi.nlm.nih.gov/articles/PMC13469403/>
- Eval-Actions：<https://arxiv.org/abs/2601.18723>
- VLA-Perf：<https://arxiv.org/abs/2602.18397>

> 注：以上论文均为公开预印本/会议论文；具体数字以原文为准。本文中的解析计算使用合成参数，仅用于说明决策逻辑，不代表官方评测结果。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 第 2 轮研究日志：结构优化、状态机与可用性评估的交叉点

> 轮次：2026-12-07｜灵感词：结构优化、状态机、可用性评估
> 对象：Unitree UniBot World Challenge（UniBot-V1，Unitree G1，32 项真实桌面任务）
> 结论先行：本轮最值得押注的不是再堆一个更大的端到端 VLA，而是把 94 个官方评分点编译成**可验证、可撤销、可恢复的守卫状态机**（SCALE），让状态决定算力分配，再用**可用性契约**约束提交。它同时对齐评分结构、单模型规则、远程自部署接口与官方对延迟/动作统计的监控。

## 0. 本轮检索与核查方法

- 官方入口：<https://unibot.unitree.com/>、<https://unibot.unitree.com/challenges.html>、<https://unibot.unitree.com/runs.html>、<https://unibot.unitree.com/leaderboard.html>（检索日 2026-12-07）。
- 任务级官方数据：逐个读取 32 个 `tasks_v2/<slug>/info.json`，拿到中英文名、难度、任务描述、评分点、泛化备注与示例 episode。完整任务列表与分值统计见本文第 2 节。
- 规则与接口：飞书参赛手册英文版/中文版；GitHub `unitreerobotics/unibot_submission` 当前 README v2；Hugging Face `unitreerobotics/unibot-v1-challenge-dataset` 与 `G1_Dex1_HangCup` 数据卡。
- 公开研究：状态机/验证恢复（PGX、EmbodiedSkills、VLA-Corrector、ProbeAct、MUCO、LOGIV、MoMaStage）、结构稀疏/条件计算（SMP、SmolVLA-MoE、CoRE-VLA、SafeRoute-MoE）、可用性/部署评估（VLALagBench、VLA-HWBench、IndustrialVLA-Bench、ROEP、Eval-Actions、VLA-Perf）。
- 原则：先核实、再推理；无法访问或未确认的规则明确标注为未知；不把占位榜单当证据，不把合成实验当官方结果。

## 1. 必须修正的事实基线

### 1.1 榜单仍是占位，不能围绕“榜首不到 30%”设计

`runs.html` 与 `leaderboard.html` 仍显示“即将发布 Coming Soon”。页面源码明确说明表格数据是随机生成的占位样例；搜索缓存里能看到的 DreamZero 22.8%、Spirit 30.6%、DM 22.1%、MolmoAct 27.9% 等 8 条记录，不是真实评测结果。因此“榜首成功率不到 30%”目前不能作为已验证事实。

这并不意味着“头部很强”或“头部很弱”；它意味着**不要在未知的绝对成功率上做假设**，而应围绕官方任务、评分点和接口约束做第一性优化。外部真实基准（如 RoboDojo 中 π0.5 的 12.8%、LocoManiLab 未见场景 8.2%）只能说明真实桌面操作仍然很难，不能替代 UniBot 榜单。

### 1.2 规则确认：单模型、10 次/任务、成功率优先、步骤分破平

已从参赛手册确认：

- 只设**多任务通才模型赛道**；必须提交一个能完成全部 32 个任务的单一模型，不能混合多个模型，也不能只提交部分任务。
- 每个任务独立执行 **10 次**，覆盖 5 类泛化（位置变化、干扰物、背景差异、未见物体、人为干扰），每类出现 2 次。
- 排行榜先按**总平均成功率**排序；平局按**总平均步骤分**；再平局按**更早提交**。
- 单任务测试通道不计分，只用于调试。
- 参赛队**自行部署和维护推理服务**；官方通过远程 API 调用，不直接执行选手代码/权重；要求稳定的在线推理能力。
- 手册后半部分（评分公式细节、外部数据/预训练模型政策、控制频率/超时）在本轮抓取中被截断，仍标注为未知。

### 1.3 接口 v2 修正：旧轮的若干说法需要更新

当前 README v2（2026-08-21 之后）与旧轮记录有差异，必须以 v2 为准：

| 项目 | 旧轮说法 | 当前 v2 事实 |
|---|---|---|
| 相机 | head stereo left/right + wrist | `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`，均为 480×640×3 uint8 RGB |
| EE pose | 4×4 矩阵 | `left/right_ee_pose_gripper_base` 为 6 维：xyz(3)+rpy(3) |
| action | 60 维 | joint 模式：7+7+1+1+7；ee 模式：6+6+1+1+7；不是固定 60 维 |
| chunk | ≤60 | `action_chunk_size` 为 int ≥1，示例为 8；没有 ≤60 的硬约束 |
| 端口 | 未确认/8765 | README 示例使用 8765/8766/8767；实际为 N 台机器人、N 个连续端口（N 由官方另行公布，必须精确匹配）；可共享后端，但必须处理并发与状态隔离 |
| 观测选择 | 未强调 | `obs_delta_indices` 决定发哪些键、如何时序堆叠；`image_resize` 决定每路图像分辨率 |
| 认证 | 未强调 | `metadata.token` 与每次 `get_action` 的 `meta.token` 必须匹配 |
| 部署 | 未强调 | 官方远程调用，选手自部署；延迟、延迟波动、动作统计规律会被记录，可能随成绩展示，并用于可信度评估 |

这意味着一个重要机会：**提交元数据本身就是结构优化变量**。选择哪些观测、堆叠几帧、每路图像多大、chunk 多长、joint 还是 ee，都是可以在提交前离线搜索的“接口级结构”。

### 1.4 32 任务与 94 个评分点的精确统计

从 32 个 `info.json` 解析得到：

- 每个任务满分 100；32 任务共 **94 个评分点**，合计 **3200 分**。
- 难度：容易 12、中等 12、困难 8。
- 每任务评分点数：2 点 11 个任务、3 点 14 个、4 点 5 个、5 点 2 个。也就是说，**25/32 个任务只有 2–3 个评分点**，任务自动机很小，完全可以显式编译。
- 单点分值只有 20/25/30/40/50：50 分 22 个、40 分 14 个、30 分 28 个、25 分 20 个、20 分 10 个。
- 50 分与 40 分的评分点合计 36 个，占总分 **1660/3200 = 51.9%**。高价值点集中在少数阶段，值得优先保护。
- 官方 slug 与英文名并不总是一致，例如 T13 slug 是 `organize_test_cube`，英文名是 `ArrangeTestTubes`；T32 slug 是 `syring_water`（官方拼写），英文名是 `SyringeWaterTransfer`。写接口/实验时用 slug，写任务名时用英文名，避免 404。

## 2. 从 94 个评分点看任务结构

### 2.1 评分点分布

| 每任务评分点数 | 任务数 | 占总任务 |
|---:|---:|---:|
| 2 | 11 | 34.4% |
| 3 | 14 | 43.8% |
| 4 | 5 | 15.6% |
| 5 | 2 | 6.3% |

| 单点分值 | 点数 | 合计 |
|---:|---:|---:|
| 50 | 22 | 1100 |
| 40 | 14 | 560 |
| 30 | 28 | 840 |
| 25 | 20 | 500 |
| 20 | 10 | 200 |
| 合计 | 94 | 3200 |

代表任务（官方 JSON）：

| 任务 | 评分点 | 分值 | 结构 |
|---|---|---|---|
| HangCup 挂杯子 | 抓住杯把；挂到杯架标记位置 | 50 + 50 | 顺序依赖 |
| DisconnectEthernet 拔网线 | 夹住网口再夹住网线；拔出网线 | 50 + 50 | 双臂/接触 |
| PlugCharger 插插头 | 抓住插排；抓住插头；插入插排 | 30 + 30 + 40 | 双臂/顺序 |
| FoldTowel 叠毛巾 | 挥正；上下对折；左折；右折；放到旁边 | 5×20 | 顺序 + 可逆 |
| ToolboxStorage 工具箱 | 收 2 个工具；收完；盖盖；上锁 | 4×25 | 顺序 + 可逆风险 |
| ArrangeTestTubes 整理试管 | 试管 1/2/3 放回指定位置 | 30 + 30 + 40 | 独立子目标 |
| FruitCollection 收水果 | 水果 1/2 放入篮子 | 50 + 50 | 独立子目标 |
| ConveyorSorting 传送带分拣 | 分拣 2 个物品 | 50 + 50 | 动态目标 |

### 2.2 四种任务原型

把评分点语义和泛化备注放在一起，可以把 32 个任务压缩成四种原型：

1. **独立收集/排列**：FruitCollection、ArrangeTestTubes、ColorArrangement、ArrangePlates、OrganizeTools 等。各评分点对应不同物体，允许重排和跳过；适合“分值感知调度”。
2. **顺序装配**：HangCup、PlugCharger、DisconnectEthernet、ToolboxStorage、ZipUp、Unlock 等。后一个点依赖前一个点的物理前置条件；适合“守卫状态机”。
3. **可逆状态**：FoldTowel、ZipUp、PourOutMedicine、OrganizeStationery 等。官方人为干扰备注明确写了“把叠完的毛巾翻开”“拉上拉链之后拉开”“拧开盖子之后拧动回来”“笔盒合上之后手动打开”。这些评分点不是单调进度条，已经得到的分数可能被人为撤销。
4. **动态/对抗**：ConveyorSorting（“可乐快到了然后放回传送带起点”）、以及所有 human_1/human_4 会移动物体的任务。目标会移动或被拿走，必须重新观测、重新锚定、放弃或重排。

这张分类表直接决定了状态机不能只有“顺序阶段”，还要有**并行子自动机、审计环、重新观测/重新锚定转移**。

### 2.3 关键观察：分数不是单调的

标准的长程状态机（PGX、ProbeAct、MUCO 等）大多以“阶段完成即前进”为主，缺少显式的可撤销分数账本。但 UniBot 的评分点可能被人的干扰撤销：

- FoldTowel：人工把叠好的毛巾翻开；
- ZipUp：人工拉上后再拉开；
- PourOutMedicine：人工拧开后再拧回去；
- OrganizeStationery：人工把合上的笔盒重新打开；
- ToolboxStorage：人工移动胶带，可能破坏已收纳状态；
- PackPhone：人工移开外壳盖。

官方评分公式尚未完整确认：可能按最终状态判定，也可能在过程中判定。为了对两种语义都稳健，SCALE 维护**双账本**：

- `L+`：**累计账本**，评分点一旦被确认就锁存（对应“过程中给分”语义）；
- `L-`：**当前有效账本**，评分点可被后续证据撤销（对应“最终状态给分”语义）；
- `gap = L+ - L-`：**风险分**，表示已经拿到但当前可能丢失的分数。

状态机在结束前进入 `AUDIT`：如果 `gap` 超过阈值，优先修复高价值、可修复的点；否则尽快结束，避免为了低价值点冒险。这是本轮与现有单调进度状态机最本质的区别。

## 3. 三个灵感词的交叉

### 3.1 结构优化：从“更大的模型”到“状态条件计算图”

旧轮 GSC-V1 的结构是“锚点 + 技能 + MPC”的模块堆叠；本轮把“结构”提升为三层：

1. **任务结构**：32 个任务 → 94 个评分点 → 2–5 个状态的自动机 → 共享技能图。25/32 个任务只有 2–3 个点，自动机可以显式写出来，不需要学一个巨大的 POMDP。
2. **网络结构**：共享 VLM 主干 + 技能条件稀疏专家（top-1/top-2）+ 共享专家；技能路由由**符号状态**决定，而不是只靠 token 学习路由。这样更稳定、可解释，也允许安全硬切换。
3. **运行时结构**：慢环（5–10 Hz，VLM/验证器/状态机）与快环（30–50 Hz，chunk 执行/安全滤波；评测执行频率未在 README 明确，以 E0 实测为准）分离；接触/恢复状态用全模型，运输/审计状态用轻量模型或缓存。

证据上，SMP 用 sticky routing 只激活约 30% 自身参数，推理 107.3 ms，低于 DP 的 120.3 ms；CoRE-VLA 通过条件计算把端到端延迟从 555.7 ms 降到 346.9 ms；SmolVLA-MoE 用稀疏 FFN 专家在 LIBERO 四套件上达到 84.25%，高于 dense SmolVLA 的 82.75%。VLA-HWBench 进一步指出：延迟跨度可达 82×，参数量只能解释 ≤15% 的方差，**动作生成方式（chunk 长度/去噪步数）**往往比模型大小更决定延迟。这支持“按状态分配采样步数/专家”的结构优化，而不是盲目换更大模型。

但现有 MoE 的弱点也很清楚：SafeRoute-MoE 发现语义路由器会把 77.6%–85.3% 的突发危险误路由到非应急专家。SCALE 的应对是：**技能/安全路由由状态机的符号状态和物理守卫硬约束**，学习路由器只负责同一状态内的细粒度专家选择；接触、恢复、安全状态有确定性 override。

### 3.2 状态机：从“技能序列”到“可撤销分数账本”

PGX 已经证明 predicate-based state machine + VLA skills + world-coordinate locking 在 G1 长程 loco-manipulation 上有效；EmbodiedSkills 给出了 guarded runtime transition 的形式化；VLA-Corrector 和 ProbeAct 证明 verifier + 阶段化 recovery 可以提升闭环可靠性。SCALE 与它们的差异不在“有没有状态机”，而在：

- **评分点编译**：状态不是凭经验划分的阶段，而是从官方 94 个评分点反向编译出来的可验证子目标；
- **双账本 + 审计/修复**：显式处理可逆评分点，这是 PGX/ProbeAct/MUCO 没有的；
- **分值感知 SMDP**：技能是带时长和风险的 option，转移不仅看“是否成功”，还看“期望得分/时间/风险”；
- **有界恢复**：重试、回退、换锚点、重新抓取、跳过、结束，全部有预算和冷却，不会死循环；
- **可用性约束**：状态机的每次转移都要满足延迟/安全/接口契约，而不是只在仿真里跑通。

形式化上，任务 \(k\) 的评分点集合为 \(P_k=\{(p_i,w_i)\}_{i=1}^{n_k}\)，\(\sum_i w_i=100\)。运行结束时的分数为

\[
S(o_{0:T})=\sum_i w_i\,\mathbf{1}[v_i(T)=1],
\]

其中 \(v_i(T)\) 是评分点在评估时刻的有效性。双账本分别维护 \(\ell_i^+\)（是否曾达成）和 \(\ell_i^-\)（当前是否有效），风险分

\[
\mathrm{gap}(T)=\sum_i w_i\,(\ell_i^+-\ell_i^-).
\]

守卫转移写成

\[
g_\tau(o_t,L_t)=
\prod_{r\in\mathrm{pre}(z)} r(o_t)\cdot
\mathbf{1}[\hat p_\tau(o_t)\ge \tau_\tau]\cdot
\mathbf{1}[\mathrm{safe}(o_t)]\cdot
\mathbf{1}[t\le T_{\max}],
\]

其中 \(\hat p_\tau\) 是校准后的转移成功概率，\(\tau_\tau\) 是代价敏感阈值，且要求连续 \(k\) 帧成立（滞回）以防抖。这样“验证后再转移”不是一句口号，而是可测试的运行时条件。

### 3.3 可用性评估：从“最终成功率”到“部署契约”

官方规则明确：选手自部署、官方远程调用、要求稳定在线推理；README 进一步说明每一步的延迟、延迟波动、动作统计规律会被记录，可能随成绩展示，并用于可信度评估。也就是说，**可用性不是赛后工程，而是比赛成绩的一部分**。

现有 VLA 评估也在往这个方向走：VLALagBench 发现在 0.1 m/s 移动目标的某个任务上，100 ms 推理延迟使成功率从 71.5% 降到 40.5%；VLA-HWBench 发现只有约一半配置能跟上 20 Hz 控制；IndustrialVLA-Bench 把推理延迟、峰值显存、运行模式、证据状态列为部署维度；ROEP 把 runtime fidelity、timeout、恢复支持纳入 claim-level 评估；Eval-Actions 把过程级执行质量（专家评分、运动指标、可解释诊断）单独评估。这些工作说明：**只报成功率是不够的**。

SCALE 定义 **U-CARD**（Usability Contract and Readiness Diagnostics），把可用性拆成 7 个维度、24 项测试：

| 维度 | 关键测试 | 通过标准 | 优先级 |
|---|---|---|---|
| U0 接口契约 | metadata 键、shape、dtype、control_space、chunk、token、reset | 100% 符合 README v2 | P0 |
| U1 延迟 | 分状态 p50/p95/p99、抖动、启动、吞吐、队列 | p99 ≤ 状态预算；无 timeout | P0 |
| U2 鲁棒性 | 缺失/重复/过期观测、NaN、极值、相机掉线、语言变体、并发端口 | 不崩溃；安全 hold；可恢复 | P1 |
| U3 安全 | 动作限幅、关节限位、速度/加速度、碰撞代理、watchdog | 0 违规；watchdog <100 ms | P0 |
| U4 恢复 | verifier AUROC/ECE、重试/回退、崩溃重启、状态隔离 | AUROC ≥0.85；ECE ≤0.05；恢复率 ≥80% | P1 |
| U5 可复现 | seed、checkpoint hash、config、日志 | 同配置可复现 | P1 |
| U6 分数保真 | 预测分 vs 官方分、score regret、校准 | regret ≤5 分；ECE ≤0.05 | P1 |

验收规则：P0 必须 100% 通过；P1 ≥95%；加权 U ≥0.90；按官方公布的 N 配置端口（本地压力测试覆盖 1/2/4/8），30 分钟 soak 无崩溃/无串扰。U-CARD 既是提交门槛，也是结构优化的约束：在满足 P0 的模型里选分数最高的，而不是在分数最高的模型里事后补测试。

### 3.4 闭环

> 评分点 → 编译成状态机 → 状态决定计算子图 → 验证器给证据 → 双账本更新 → 分值感知调度 → 审计/修复 → 结束或继续

三个灵感词不是三个模块，而是同一条回路的三个面：**状态机定义“何时做什么”，结构优化定义“用多少算力做”，可用性评估定义“在真实部署约束下是否可信”。**

## 4. 与现有方案的关系

| 方案 | 状态机 | 可逆分数账本 | 单一模型/checkpoint | 符号状态路由 | 可用性契约 |
|---|---|---|---|---|---|
| PGX | 物理谓词状态机，强 | 无 | 是（VLA 技能） | 无（技能由阶段选） | 无 |
| EmbodiedSkills | guarded runtime transition，强 | 无 | 是 | 部分 | 无 |
| VLA-Corrector | 阶段化 verifier + prompt recovery | 无 | 是（冻结 VLA） | 无 | 无 |
| ProbeAct | 运动学状态机 + CBF | 无 | 是 | 无 | 无 |
| MUCO | manipulation units + verifier | 无 | 否（多模型 registry） | 无 | 无 |
| SMP / SmolVLA-MoE / CoRE-VLA | 无 | 无 | 是 | 学习路由 | 无 |
| SafeRoute-MoE | 无 | 无 | 是 | 安全 override | 部分（实时） |
| **SCALE** | **评分点编译的 G-HSM** | **双账本 + 审计/修复** | **是** | **是（技能/安全硬路由）** | **U-CARD** |

差异可以压缩成一句话：**别人把“阶段”当状态，SCALE 把“分数”当状态；别人优化模型，SCALE 优化“状态—算力—可信度”的联合约束。**

## 5. 本轮候选创新点清单

评分：影响 / 新颖 / 可行 / 资源友好 / 风险可控，各 1–5；总分 25。

| ID | 创新点 | 影响 | 新颖 | 可行 | 资源 | 风险 | 总分 | 优先级 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| B1 | 评分点编译的守卫层次状态机（G-HSM）+ 双账本 + 审计/修复 | 5 | 5 | 4 | 4 | 4 | 22 | P0 |
| B2 | 状态条件稀疏执行：技能专家 + 观测/采样预算 + anytime 推理 | 5 | 4 | 4 | 4 | 4 | 21 | P0 |
| B3 | 校准 verifier + 有界恢复（重试/回退/换锚点/跳过/结束） | 5 | 4 | 4 | 4 | 4 | 21 | P0 |
| B4 | 分值感知 SMDP 调度：独立子目标排序、结束 vs 修复决策 | 4 | 4 | 5 | 5 | 4 | 22 | P0 |
| B5 | U-CARD 可用性契约 + 故障注入 + 分数保真 | 4 | 4 | 5 | 5 | 4 | 22 | P1 |
| B6 | 32 任务自动机编译器（JSON → 技能图 → 守卫模板） | 4 | 4 | 5 | 4 | 4 | 21 | P1 |
| B7 | 异步双环 runtime：慢环 VLM/验证、快环执行、事件抢占 | 4 | 3 | 4 | 4 | 4 | 19 | P1 |
| B8 | 接触专家：锚点条件 EE-MPC / 合规搜索（GSC-V1 保留） | 4 | 4 | 3 | 3 | 3 | 17 | P2 |
| B9 | 面向 verifier/recovery 的失败数据引擎（GSC-V1 保留） | 3 | 3 | 4 | 3 | 3 | 16 | P2 |

优先做 B1+B2+B3+B4，B5/B6 是底座，B7 是部署保障，B8/B9 是增量。

## 6. 继承与修剪：从 GSC-V1 到 SCALE

**保留**：

- A1 抓取/放置锚点 → B8 的接触专家，但不再作为全局组织原则；
- A2 transport/interaction 技能解耦 → B2 的技能专家；
- A3 验证门控 + 局部恢复 → B3；
- A4 锚点 EE-MPC → B8，只在接触/精密阶段启用；
- A5 五轴数据引擎 → B9，作为 verifier/recovery 的数据来源；
- A6 分值感知排序 → B4；
- A7 双臂相对位姿 → B8/B1；
- A10 多端口异步 → B7，并升级为 U-CARD。

**修剪**：

- 不再把“锚点 + MPC”当作全局第一原则；它们只是接触状态下的专家。
- 不再假设进度单调；加入双账本、审计环和修复转移。
- 不再追求“多模型 capability registry”；规则要求单一模型，所有组件尽量进一个 checkpoint。
- 不再用“60 维 action、4×4 pose、chunk ≤60”等旧接口说法；以 README v2 为准。
- 不再把 best-of-K、全视频 world model、1 kHz 力矩环作为核心；它们要么延迟不友好，要么接口不支持。
- 不再把“更多模块”当创新；创新点是**状态—算力—可信度的联合设计**。

## 7. 最小验证计划

先做 5 个代表任务，覆盖四种原型：

| 任务 | 覆盖原型 | 为什么选 |
|---|---|---|
| HangCup | 顺序依赖 + 抓取/悬挂 | 2×50，第一段抓取直接得分 |
| FoldTowel | 顺序 + 可逆 | 5×20，官方人为干扰会翻开 |
| DisconnectEthernet | 双臂 + 接触 + 人为干扰 | 2×50，夹网口/夹网线/拔出 |
| ArrangeTestTubes | 独立子目标 | 30+30+40，可重排/跳过 |
| ConveyorSorting | 动态目标 | 50+50，移动目标对延迟敏感 |

指标：

- 官方代理分：每任务 0–100 的步骤分 + 成功率；
- verifier：AUROC、AUPRC、ECE、Brier；
- 恢复：恢复成功率、无效恢复率、恢复耗时；
- 延迟：分状态 p50/p95/p99、抖动、timeout；
- 可信度：NaN/Inf、动作饱和、越界、端口串扰；
- U-CARD：P0/P1 通过率、30 分钟 soak；
- 分数保真：预测分与官方代理分的 regret。

消融：

1. Flat VLA vs 单调 FSM vs SCALE 双账本；
2. 双账本开/关、审计/修复开/关；
3. dense 主干 vs 状态条件稀疏专家；
4. 固定采样步数 vs 状态预算 anytime；
5. 元数据：chunk {1,4,8,16}、分辨率 {240p,320p,480p}、2 vs 4 相机；
6. U-CARD 门槛开/关（看“高成功率但不稳定”的模型是否会被拦掉）。

Go/No-Go：

- verifier AUROC ≥0.85、ECE ≤0.05；
- 双账本/审计在可逆任务上带来 ≥5 分步骤分增益，额外时间 ≤10%；
- 稀疏执行把 p99 降低 ≥30%，分数损失 ≤2%；
- 全系统在 5 个任务上平均步骤分高于 flat 基线 ≥5 分；
- U-CARD P0 100%、P1 ≥95%，30 分钟无崩溃/无串口串扰。

## 8. 本轮下注

**最值得押注：把 94 个评分点编译成带双账本和审计/修复的守卫状态机（SCALE），让状态决定技能专家与采样预算，再用 U-CARD 把“能跑分”约束成“可部署地跑分”。**

一句话：*先用状态机把分数结构写进控制流，再用结构优化把算力花在关键状态，最后用可用性契约保证它在远程评测里不出事。*
<!-- IDEA:END -->
