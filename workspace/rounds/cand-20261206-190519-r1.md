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
# 产物：ENDURE-VLA —— 续航、内省、安全包络驱动的 UniBot-V1 策略

## 0. 设计摘要

ENDURE-VLA 是一个**单策略类、基座无关**的桌面操作策略系统：以预训练 VLA（首选 UnifoLM-VLA-0，回退 MolmoAct2 / WALL-OSS-0.5 / pi0.5）为动作底座；离线把 32 个任务的官方评分步骤编译成结构化脚本，从 32k 示范中自监督步骤级进度，并校准风险阈值；在线维护任务 ledger，用预算化 EnduranceLoop 决定继续/验证/重试/回退/收尾/放弃，在关键 chunk 边界做潜空间 InnerDialogue（候选 + 相对 critic + turn log），用 SafeEnvelope 做多信号风险校准与安全 abort/resume，用 SustainServe 做跨 chunk 平滑与延迟/热感知服务。全程只输出 EE/关节目标位置块，不做力矩控制、不做在线梯度更新、不调外部 API，完全兼容现有远程评测接口。

**一句话**：让策略从“模仿整段轨迹”升级为“按官方评分步骤执行、在预算内收尾、在风险内交互”。

## 1. 合规与接口约束（先写死）

| 约束 | 设计要求 |
|---|---|
| 一个 policy 类 + `metadata` / `get_action(obs)` / `reset()` | 所有模型、脚本、状态机、ledger 封装在一个类内；每个端口独立 `reset()` |
| `control_space` 只能是 `joint` 或 `ee` | 首选 `ee`（目标位姿 xyz+rpy），便于动作重定向与平滑；若基座仅支持 joint，则用 IK 转换 |
| 动作是目标位置序列，`action_chunk_size>=1` | 输出 \(H\) 步目标序列；默认 \(H=16\)（约 0.53s@30Hz），按本地 `run_client.py` 实测评测步频后校准 |
| 观测 4 相机 + 双臂关节 + EE 位姿 + 夹爪 + 下半身 + 语言 | 图像默认 resize 到 224×224 或 320×240；状态用当前帧 + 2 帧历史；语言只取 `[0]` |
| 无扭矩、无 1kHz、无回合内成功反馈 | 不做 CBF/动量观测器/在线后验；只做视觉/本体闭环、动作块选择、状态机、离线统计 |
| 评测端记录延迟与动作统计 | 延迟稳定、动作平滑、无异常值；超时返回安全保持块，不返回零动作 |
| N 个连续端口（8765 起） | 共享推理后端 + 每端口独立 ledger/进度/状态机/turn log；或每端口独立进程；压测并发 |
| “单模型”合规 | 优先把进度/critic/风险头并入同一 VLA 主干（多头单模型）；若允许同容器辅助模块，再用独立小模型；提交说明中明确 |

## 2. 系统架构

```
                        ┌────────────────────────────────────────────┐
                        │  离线：32 个任务 info.json + 32k 示范       │
                        │  NormScript / DemoStep / 失败合成 / 风险校准 │
                        └────────────────────────────────────────────┘
                                          │
        ┌─────────────────────────────────┼─────────────────────────────────┐
        ▼                                 ▼                                 ▼
┌──────────────────┐            ┌──────────────────┐              ┌──────────────────┐
│ NormScript 脚本   │            │ DemoStep 进度模型 │              │ 基础 VLA（LoRA）  │
│ 子目标/角色/约束  │            │ p_t, s_t, 完成判定│              │ UnifoLM / MolmoAct│
│ 恢复策略/风险标注 │            │ 30–60M           │              │ WALL / pi0.5      │
└────────┬─────────┘            └────────┬─────────┘              └────────┬─────────┘
         │                               │                                 │
         │        ┌──────────────────────┴──────────────────────┐          │
         └───────►│ 在线：ledger + EnduranceLoop + InnerDialogue  │◄─────────┘
                  │ + SafeEnvelope + SustainServe                 │
                  └──────────────────────┬──────────────────────┘
                                         │ 当前子目标 + 预算 + 风险 + turn log
                                         ▼
                              ┌──────────────────────┐
                              │ 基础动作块 a0 (H 步)  │
                              └──────────┬───────────┘
                                         │ 关键段候选/refinement
                                         ▼
                              ┌──────────────────────┐
                              │ 相对 critic / 验证器  │
                              │ Δp / 成功 / 风险 / 能量│
                              └──────────┬───────────┘
                                         │ 选最优 + 平滑 + 限幅
                                         ▼
                              ┌──────────────────────┐
                              │ action chunk → 评测端 │
                              └──────────────────────┘
```

## 3. 形式化定义

### 3.1 任务脚本（NormScript）

对任务 \(k\)，脚本为

\[
S_k=\{(g_i,w_i,r_i,\phi_i,\psi_i,\rho_i)\}_{i=1}^{K_k},
\]

其中 \(g_i\) 是自然语言子目标，\(w_i\) 是官方评分权重（\(\sum_i w_i=100\)），\(r_i\) 是角色集合（如 `cup.handle`、`rack.marked_spot`、`socket.port`），\(\phi_i\) 是完成谓词，\(\psi_i\) 是恢复策略，\(\rho_i\) 是风险标注（是否接触/不可逆/薄件/液体/人手敏感）。脚本由预训练 VLM 从 `info.json` + 5 条示例视频离线生成，再人工核验 32 项；在线只做角色绑定与推进，不重新自由规划。

**角色绑定**：\(B_t: r \mapsto (b,m,x,\sigma)\)，其中 \(b\) 是开放词表检测框，\(m\) 是 SAM2 掩码，\(x\) 是位姿/位置估计，\(\sigma\) 是置信度。绑定按“角色名 + 属性（颜色/形状/类型）+ 空间关系（左/右/上/下/旁边）”匹配；人类移动物体后强制重绑定。

**完成谓词**：按任务族实现，例如：
- 抓取类：夹爪闭合 + 目标物体掩码随 EE 移动 + 物体离桌；
- 放置类：物体掩码进入目标区域 + 位姿稳定 + 夹爪释放；
- 多物体类：目标区域内任务物体计数达到 \(n_i\)；
- 关节类：拉链/盖子/锁的关键点或位姿进入“闭合/锁定”状态；
- 液体类：针管活塞位置 + 杯口对准 + 液体区域变化。

这些谓词用于离线给示范打步骤标签，也用于在线与学习到的进度模型互相校验。

### 3.2 任务 ledger

\[
L_t=\{(i,c_i,a_i,\tau_i,e_i)\}_{i=1}^{K_k},
\]

其中 \(c_i\in\{\text{pending},\text{in\_progress},\text{uncertain},\text{done},\text{failed}\}\)，\(a_i\) 是尝试次数，\(\tau_i\) 是累计耗时，\(e_i\) 是最近证据（进度、验证分数、风险）。更新规则：

- 进度 \(p_{t,i}>\theta_{\text{done}}\) 且谓词通过 → `done`；
- \(p_{t,i}\in[\theta_{\text{unc}},\theta_{\text{done}})\) → `uncertain`，触发验证；
- 进度回退 >0.3 或谓词失败 → `failed`，记录回退；
- 人类移动物体/撤销 → 相关步骤 `pending` 或 `failed`，强制重绑定；
- 每次重试 \(a_i\leftarrow a_i+1\)，超过 \(A_{\max}\) 进入回退/收尾。

### 3.3 预算与停滞检测

预算 \(B_t=(B_{\text{time}},B_{\text{energy}},B_{\text{risk}})\)：

- \(B_{\text{time}}\)：按任务难度、已用时间、平均示范时长估计剩余时间；
- \(B_{\text{energy}}\)：按累计 jerk/路径长度/关节转动估计剩余“具身预算”；
- \(B_{\text{risk}}\)：按当前人手距离、物体稳定、动作异常估计剩余风险预算。

停滞检测：若最近 \(N\) 个 chunk 的加权进度增益 \(<\epsilon\)，或同一评分点重试 \(A_{\max}\) 次仍未完成，进入 `STALL`，触发 InnerDialogue 的修复算子或 EnduranceLoop 的回退/收尾。

### 3.4 EnduranceLoop

动作空间（修复算子）：

\[
U=\{\text{continue},\text{verify},\text{retry},\text{backtrack},\text{consolidate},\text{abort}\}.
\]

效用：

\[
J(u)=\mathbb E[\Delta\text{score}\mid u]
-\lambda_t\,\mathbb E[\text{time}\mid u]
-\lambda_e\,\mathbb E[\text{energy}\mid u]
-\lambda_r\,\mathrm{CVaR}_\alpha(\text{risk}\mid u),
\]

约束：

\[
a_i\le A_{\max},\quad \text{time}\le B_{\text{time}},\quad \text{risk}\le B_{\text{risk}}.
\]

选择 \(u^\*=\arg\max_{u\in U}J(u)\)，但用规则先验剪枝：
- 当前步骤 `done` → `continue`；
- `uncertain` 且预算充足 → `verify`；
- `failed` 且 \(a_i<A_{\max}\) → `retry`（换候选/换抓取/换路径）；
- `failed` 且 \(a_i\ge A_{\max}\) → `backtrack`（回到前置步骤）或 `consolidate`（保住已完成步骤）；
- 预算耗尽或风险超限 → `consolidate`/`abort`。

**关键原则**：**重试不是无限循环**；每次重试必须换一个“修复维度”（抓取点、接近方向、速度、候选种子、子目标重述），否则直接 `backtrack`/`consolidate`。这直接回应 Critic-in-the-Loop 指出的无限重试问题。

### 3.5 InnerDialogue

在关键 chunk 边界，给定当前观测 \(o_t\)、ledger \(L_t\)、脚本 \(S_k\)，做 \(T\le2\) 轮内省：

1. **候选**：从基础策略采样 \(M\) 个动作块 \(\{a^{(m)}\}_{m=1}^M\)（共享 VLM 前缀，只重采样动作头；\(M=4\)–\(8\)）。
2. **refinement（可选）**：对每个候选的潜变量做 \(K\) 步 weight-tied refinement（MPCoT 风格；不改动作接口）。
3. **critic**：相对 critic 输出 pairwise 偏好 \(p_{ij}=\mathcal R(a^{(i)},a^{(j)},o_t,L_t)\)；用锦标赛/聚合选 \(a^\*\)。
4. **turn log**：记录 \(T_t=\{g_i,\hat y_i,y_i,\delta_i,u_i\}\)，其中 \(\hat y_i\) 是预期效果（进度增量/成功概率/风险），\(y_i\) 是执行后观测，\(\delta_i\) 是偏差，\(u_i\) 是下一轮算子。
5. **预算**：最多 2 轮；若 critic 置信度低或延迟超预算，直接执行基础动作。

**触发条件**（控制延迟与 reward hacking）：
- 最后一个未完成评分点，或 \(p_{t,i}\in[0.2,0.8]\)；
- 接触/插入/旋转/薄件/液体阶段；
- 进度停滞/重试失败；
- 人手进入工作区或刚发生干扰；
- 基础动作与候选的 critic 分歧超过阈值。

目标：内省调用率 ≤30% 决策步；额外延迟 ≤30%（关键段），p99 仍 ≤200ms。

### 3.6 SafeEnvelope

风险向量：

\[
r_t=(r_{\text{human}},r_{\text{object}},r_{\text{collision}},r_{\text{action}},r_{\text{irreversible}}).
\]

- \(r_{\text{human}}\)：人手/人臂检测框进入工作区、距离小于 \(d_{\text{safe}}\)、速度朝向机器人；
- \(r_{\text{object}}\)：预测物体终点位姿的支撑/倾斜/悬空/跌落/倾洒；
- \(r_{\text{collision}}\)：候选轨迹与场景障碍/其他物体包围盒的最近距离；
- \(r_{\text{action}}\)：jerk、超限、NaN/Inf、零向量、巨大跳变、延迟异常；
- \(r_{\text{irreversible}}\)：上锁/合盖/液体/顺序等不可逆步骤的额外风险。

校准：用校准集 \(\mathcal D_{\text{cal}}\) 选择阈值 \(\tau_\alpha\)，使得在安全样本上 \(P(r>\tau_\alpha)\le\alpha\)（conformal/分位数；分布漂移时用保守 \(\alpha\) 或在线自适应）。候选选择用 CVaR：

\[
a^\*=\arg\max_{a}\left(\mathbb E[\Delta\text{score}\mid a]-\lambda\,\mathrm{CVaR}_\alpha(r\mid a)\right).
\]

安全回退：若 \(r_t>\tau_\alpha\) 或 \(r_{\text{human}}\) 超限 → `YIELD`/`safe_hold`；若动作不可信 → 保持当前位姿/夹爪，向远离人类方向退 5cm；若风险持续 → `abort` 并保持安全位。所有回退动作本身要经过限幅/可达性/平滑检查。

### 3.7 SustainServe

- **chunk 调度**：默认 \(H=16\)；关键段 \(H=8\)；非关键段 \(H=24\)–32；用固定节奏 + 异步推理 + 零阶保持。
- **跨 chunk 平滑**：对重叠区域做余弦/线性混合；或 B-spline/SEAM 类速度引导修正；接触段不做强平滑，避免抹掉力/位置细节。
- **延迟/热感知**：监控 p50/p99、GPU 温度、队列长度；热节流时降分辨率/flow 步数/critic 调用率，或切小模型；保持 p99 ≤200ms。
- **每端口隔离**：独立 ledger/进度/turn log/时间戳；有界队列；小窗口连续批处理（≤5ms）；端口间不共享可变状态。
- **内存有界**：turn log 只保留最近 \(T_{\max}\) 条；ledger 固定 \(K_k\) 项；图像特征用环形缓冲；`reset()` 清空。
- **具身效率**：记录 jerk、路径长度、累计关节转动、运动能量、完成时间；在同分候选间用 \(-\lambda_e\text{energy}-\lambda_j\text{jerk}\) 做次级排序；不牺牲成功率。

## 4. 训练与数据

| 模块 | 数据 | 训练方式 | 验收 |
|---|---|---|---|
| 基础 VLA | 32k 官方示范 + 位姿/背景/干扰物增强 | LoRA/全参微调（按基座） | 留出集 BC loss/成功率不低于基座 |
| DemoStep 进度 | 示范 + 谓词/VLM 伪标签 | BCE + 温度校准 | ECE ≤0.05；AUC ≥0.85 |
| 相对 critic | 示范正样本 + 时序错位/跨任务/扰动/近失配负样本 | pairwise ranking + 校准 | 排序准确率 ≥0.80 |
| 风险头 | 合成扰动 + 人干扰 + 少量真机 | 二分类/回归 + conformal | 覆盖率误差 ≤5%；误报可控 |
| turn log 预测 | 示范 + 合成失败/恢复 | 辅助监督（进度增量/算子） | 算子准确率 ≥0.75 |

**数据原则**：P-03 只做收窄版——位姿/背景/干扰物用于策略微调；人手/失败/恢复数据用于 critic、风险头、状态机，不直接大规模做 BC。P-07 暂缓。

## 5. 推理流程（伪代码）

```python
class EndureVLAPolicy:
    def reset(self):
        self.script = load_script(current_task_id)
        self.ledger = TaskLedger(self.script)
        self.progress = zeros(K)
        self.turn_log = []
        self.human_sm = HumanStateMachine()
        self.safety = SafeEnvelope(self.script)
        self.budget = Budget(self.script)
        self.step = 0

    def get_action(self, obs):
        # 1. 感知与状态更新
        roles = bind_roles(obs, self.script, self.ledger)
        p, s, h = progress_model(obs, roles, self.script)
        self.progress = fuse(self.progress, p)
        risk = self.safety.estimate(obs, roles, self.progress)
        self.ledger.update(self.progress, risk, roles)

        # 2. 人机让行（最高优先级）
        human = detect_human(obs)
        if self.human_sm.should_yield(human, risk):
            return safe_chunk(obs, retract=True)

        # 3. 预算化决策
        u = endurance_loop(self.ledger, self.progress, risk, self.budget)
        if u == "abort":
            return safe_chunk(obs, retract=True)
        if u == "consolidate":
            return consolidate_chunk(obs, self.ledger)

        # 4. 基础动作
        k = self.ledger.first_incomplete()
        prompt = build_prompt(self.script, k, self.progress, human, self.turn_log)
        a0 = base_policy.sample(obs, prompt, seed=self.seed + self.step)

        # 5. 关键段内省
        if self.should_deliberate(k, self.progress, risk, human):
            cands = sample_candidates(a0, M=4)
            a = relative_critic.select(cands, obs, self.ledger)
            self.turn_log.append(make_turn(k, a, self.progress, risk))
            self.turn_log = self.turn_log[-T_MAX:]
        else:
            a = a0

        # 6. 安全包络
        if self.safety.violates(a, risk):
            a = self.safety.safe_fallback(obs, a, risk)
        a = smooth_and_clip(a, obs)
        if not reachable(a):
            a = safe_chunk(obs, retract=False)

        self.step += 1
        self.budget.update(obs, self.progress)
        return to_action_dict(a)
```

**Prompt 模板**：

```
[TASK] {observation.language}
[SCRIPT]
1. {g1} (weight {w1}, risk {rho1})
2. {g2} (weight {w2}, risk {rho2})
...
[LEDGER] step1={c1}; step2={c2}; ...
[PROGRESS] step1={p1:.2f}; step2={p2:.2f}; ...
[NEXT] step{k}: {gk}
[HUMAN] none | near | moved object | undid step {i}
[TURN] tried={u}; expected={yhat}; observed={y}; discrepancy={delta}
[CONSTRAINT] {order/placement/human-safety constraints}
```

对不支持结构化 prompt 的基座，压成一段短文本前缀；不改变动作头。

## 6. 延迟与部署

| 模块 | 延迟（目标） | 说明 |
|---|---|---|
| 角色检测 + 人手检测 | 10–20ms | Grounding DINO/SAM2；可每 2–3 步异步跑 |
| 进度模型 | 3–5ms | 小视觉编码器 + 时序 Transformer |
| 基础 VLA（7B，4×224，FP16） | 60–90ms | LoRA；TensorRT/FlashAttention；共享后端 |
| 相对 critic（M=4–8） | 5–10ms | 只在关键段；调用率 ≤30% |
| 安全包络 | 2–5ms | 几何 + 小风险头 |
| 总 p50 | 90–120ms | chunk 0.3–0.5s；计算占空比 <40% |
| 总 p99 | ≤200ms | 超时返回安全保持块 |

**部署**：N 个端口共享一个推理后端；每个端口独立保存 `script/ledger/progress/turn_log/human_sm/budget/timestamp`；请求带端口 ID 与观测时间戳；小窗口连续批处理（≤5ms）避免互相阻塞；输出动作做 shape/dtype/token 校验；`run_client.py` 全流程回归；N 端口并发压测。

**安全回退块**：保持当前 EE 位姿、夹爪状态、pivot 不变；若人类过近，向远离人类方向退 5cm；所有目标做关节限位/可达性检查；不输出 NaN/Inf/零向量。

## 7. 实验设计与判定门

| 编号 | 实验 | 指标 | 判定门 |
|---|---|---|---|
| E1 | 步骤标签质量 | 谓词 + VLM vs 人工抽检 | 抓放 F1 ≥0.90；关节/透明件 ≥0.80 |
| E2 | 进度模型校准 | ECE、AUC、步骤 MAE | ECE ≤0.05；AUC ≥0.85；MAE ≤0.15 |
| E3 | 相对 critic | pairwise 准确率、top-1 增益 | 准确率 ≥0.80；增益 ≥70% oracle |
| E4 | 风险校准 | conformal 覆盖率、误报率 | 覆盖率误差 ≤5%；误报 ≤10% |
| E5 | 消融（离线/真机小样本） | base / +progress / +endurance / +dialogue / +safety / +serve / full | full 成功率 ≥ base+5pp；步骤分 ≥ base+8pp |
| E6 | 人为干扰 | 移动物体、撤销步骤 | 恢复后完成率 ≥50%；撤销重做 ≥40%；base ≤15% |
| E7 | 未见物体 | 颜色/类型/缺失替换 | 角色绑定 ≥90%；成功率下降 ≤10pp |
| E8 | 难任务专项 | 插网线/开锁/叠毛巾/工具箱/多物体 | 每项 +5pp，至少 4/6 达标 |
| E9 | 延迟与并发 | p50/p99、抖动、N 端口 | p99 ≤200ms；抖动 ≤30ms；N=3 稳定 |
| E10 | 长时服务 | 2h 模拟负载、内存、热节流 | 无内存增长；p99 漂移 ≤20%；无崩溃 |
| E11 | 具身效率 | jerk、路径长度、关节转动、能量、完成时间 | jerk/路径 -15%–25%，成功率不降 |
| E12 | 官方评测 | 成功率、步骤分、时长 | 以真实榜单为准；不以 teaser 为目标 |

**假设**：
- H1：EnduranceLoop 在多物体/最后一步任务上 +4–6pp 成功率、+6–8pp 步骤分，时间增加 ≤10%。
- H2：InnerDialogue（2 轮）比单次 critic +3–5pp 最后一步成功率，关键段延迟增加 ≤30%。
- H3：SafeEnvelope 将人干扰失败/碰撞降低 ≥50%，成功率代价 ≤2pp；conformal 覆盖率误差 ≤5%。
- H4：平滑/能量次级排序降低 jerk/路径 15–25%，成功率不降；长时 p99 更稳。
- H5：SustainServe 在 2h/3 端口下 p99 ≤200ms，无内存增长。

**对照**：同基座纯 BC；同基座 + 进度 prompt；同基座 + 单次 critic；同基座 + 安全但无 endurance；MolmoAct2/WALL-OSS/DreamZero 公开文档作为外部参照（不引用 teaser 数字作为目标）。

## 8. 复杂度与资源

| 项 | 量 | 说明 |
|---|---|---|
| 基座 | 4B–7B（LoRA 约 0.1B 可训） | FP16 推理约 8–16GB；N=3 共享后端或 3×24GB |
| 进度模型 | 30–60M | 3–5ms；可与基座共享视觉特征 |
| 相对 critic | 20–50M | 5–10ms；只在关键段 |
| 风险头 | 20–50M | 2–5ms；几何 + 小模型 |
| 训练数据 | 32k 示范 + 1–3× 收窄合成 | 合成分层使用，不全部进 BC |
| 训练算力 | 8×A100 × 2–3 天（LoRA）+ 1×A100 × 2 天（辅助） | 不含数据引擎 CPU/GPU |
| 人力 | 2 人 × 6 周 | 1 人数据/训练，1 人系统/评测 |
| 存储 | 原始数据 + 特征/索引 | 4 相机视频较大；离线抽帧/特征化 |

## 9. 风险与回退

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R1 | 进度标签噪声 | 多源谓词 + 软标签 + VLM 复核 + ECE | 关闭进度，只用成功/失败 |
| R2 | critic OOD | pairwise + 集成 + 关键触发 + 真机排序 | 直接执行基础动作 |
| R3 | 内省延迟 | 触发率 ≤30%、M/K 自适应、共享前缀 | 单次动作 + 大 chunk |
| R4 | 安全过保守 | 迟滞 + 分层阈值 + 置信度门控 | 关闭让行，只保留撤销恢复 |
| R5 | 平滑伤接触 | 只在非接触段平滑；接触段保真 | 原始 chunk + 限幅 |
| R6 | 能量项伤任务 | 只在同分候选间次级排序 | 关闭能量项 |
| R7 | 服务阻塞 | 每端口隔离 + 有界队列 + 降级 | 单端口/原始 chunk |
| R8 | 单模型审计 | 多头单主干优先；辅助模块说明 | 只保留多头版本 |
| R9 | 规则未知 | 以官网/仓库为准；保守合规 | 等手册可读再改 |
| R10 | teaser 过拟合 | 以任务 JSON + 真机留出集为准 | 忽略榜单 |

## 10. 创新点清单（P-01–P-13）

> 本轮在上一轮 NORM-VLA 基础上做“深化 + 修剪”，不推倒重来。状态：主线 / 收窄或可选 / 暂缓。每个点均给出动机、差异、可行性、资源、落地步骤与风险/回退；详细形式化见前文与想法区。所有点均复用现有提交接口（EE/关节目标位置块，无扭矩、无 1kHz、无回合内反馈）；辅助模块的合规处理见第 1 节。

| 编号 | 创新点 | 状态 | 动机 | 与现有方案的差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险/回退 |
|---|---|---|---|---|---|---|---|---|
| P-01 | DemoStep 进度模型 | 主线 | 评分步骤是加权部分分；长程 compounding 与最后一步收尾需要“做到哪”的在线估计 | 从示范/谓词自监督步骤进度，而非只用整段 BC 或人工规则 | 高：30–60M 时序模型；32k 示范足够 | 1 GPU；2 周；数据：示范 + 谓词伪标签 | 谓词/VLM 伪标签 → 训练 → 温度/ECE 校准 → 在线融合 | 标签噪声 → 多源谓词/软标签；回退基础策略 |
| P-02 | NormScript 规范脚本 | 主线 | 任务 JSON 已有评分点、顺序、人干扰注记；自由规划易漏步骤 | 把官方评分结构编译成可执行脚本与完成谓词，而非开放式 VLM 规划 | 高：离线 VLM + 人工核验 32 项 | 0 GPU；1 周；数据：info.json + 5 示例/任务 | 32 任务脚本 → 角色绑定 → 完成谓词 → 人工核验 | 脚本错 → 人工复核；回退语言 prompt |
| P-03 | DemoForge 收窄数据引擎 | 收窄 | 物体/背景/干扰物/失败恢复数据不足，但大规模生成式替换验收难 | 只做位姿/背景/干扰物 + 失败/人干扰合成，不做重型物体替换 | 中：需仿真/增强管线与验收 | 1–2 GPU；2 周；数据：原始示范 + 合成 | 增强 → 失败注入 → 筛选 → 真机小样本验收 | 合成失真 → 真机校验；回退原始数据 |
| P-04 | VeriAct 相对验证器 | 主线 | 绝对进度/critic 校准难；关键段需要“选哪个更好” | pairwise 相对 critic + action-conditioned 预测 + conformal，而非绝对分数阈值 | 中高：20–50M critic；负样本可合成 | 1 GPU；2 周；数据：正/负/近失配 | 负样本 → pairwise 训练 → 校准 → 关键段选优 | OOD → 集成/触发门控；回退基础动作 |
| P-05 | HumanLoop 人机状态机 | 主线 | 人干扰是评分轴；安全让行后还要能恢复 | 让行 → 重绑定 → 恢复的显式状态机，而非“检测到人就停” | 高：规则 + 检测；无需力矩 | 0 GPU；1 周；数据：人干扰片段 | 状态定义 → 检测 → 重绑定 → 恢复 → 真机测试 | 误检 → 迟滞/分层阈值；回退保守让行 |
| P-06 | DemoRetrieve 示范检索 | 可选 | 相似片段可暖启动/提供先验，但不是三个灵感词的主线 | 作为 P-10 的可选记忆先验，而非独立主策略 | 中：需特征索引与错配门控 | 0–1 GPU；1 周；数据：示范特征 | 特征化 → 索引 → 检索 → 置信度门控注入 | 错配 → 门控；默认关闭 |
| P-07 | RubricPretrain 评分预训练 | 暂缓 | 评分点可做辅助预训练，但成本高、收益不确定 | 暂不作为主线；先验证推理时修复的性价比 | 低中：8×A100 级 | 8×A100；1–2 周 | 仅作为后续选项，先不做 | 性价比低 → 不做主线 |
| P-08 | DeadlineChunk 截止时间块 | 并入 P-12 | 固定 chunk 与延迟/平滑冲突 | 并入 SustainServe，按关键段动态 H，而非独立模块 | 高：工程实现 | 0 GPU；1 周 | 见 P-12 | 平滑伤精度 → 任务门控；回退原始 chunk |
| P-09 | EnduranceLoop 续航闭环 | 主线 | 长程 compounding、最后一步收尾、无限重试 | 预算化完成控制器 + 修复算子，而非固定 horizon 或失败即重试 | 高：规则 + 进度；CPU 级 | 0 GPU；1 周；数据：P-01 进度 | ledger → 预算 → 决策 → 防停滞 → 收尾 → A/B | 预算估错 → 保守预算；回退基础策略 |
| P-10 | InnerDialogue 潜空间内省 | 主线 | 开环 chunk 无中途反应；没有外部对话通道 | 关键段 M 候选 + 相对 critic + turn log；不生成文本、不调外部 LLM | 中高：critic + 候选采样；可先不改基座 | 1–2 GPU；2–3 周；数据：失败/近失配 | 触发 → 候选 → critic → turn log → 预算 → 消融 | critic OOD/延迟 → 触发门控；回退单次动作 |
| P-11 | SafeEnvelope 安全包络 | 主线 | 人手/物体/动作可信/不可逆步骤需要多信号安全 | 多信号风险 + conformal + CVaR + abort/resume，而非单一碰撞检测 | 高：检测 + 小风险头；无需力矩 | 1 GPU；2 周；数据：合成扰动 + 人干扰 + 少量真机 | 风险定义 → 校准集 → 阈值 → CVaR → abort/resume → 人测 | 过保守 → 分层阈值/迟滞；回退 HumanLoop |
| P-12 | SustainServe 持续服务 | 主线 | 多端口/长时/热节流/抖动/具身效率 | 平滑 + 调度 + 隔离 + 有界内存 + 降级，而非单纯异步 | 高：工程 + 轻量平滑 | 0–1 GPU；1–2 周；数据：本地压测 | profile → chunk/平滑 → 调度 → 压测 → 降级 | 平滑伤接触 → 接触段保真；回退原始 chunk |
| P-13 | TaskDiary 跨回合记忆 | 暂缓 | 经验复用有吸引力，但 reset 语义/无 outcome/泄漏风险 | 暂不做跨 episode 记忆；只做离线分析工具 | 低：规则未核实 | 0 GPU；后续 | 仅离线分析，不进在线策略 | 泄漏/污染 → 不做主线 |

## 11. 与现有方案的差异

| 方案 | 核心 | 局限 | ENDURE-VLA 的差异 |
|---|---|---|---|
| MolmoAct2 | 强 VLA 动作模型，10–30 步开环 | 中途不重推理、chunk jerk、换人形需训练 | 在关键段加候选/critic + 跨 chunk 平滑；不改其动作头 |
| WALL-OSS-0.5 | 4B VLA + 文本/子任务 | 32 步 chunk、无显式跨 chunk 记忆 | 加 ledger/turn log + 预算化收尾；可用其文本头做子任务条件 |
| DreamZero | 14B WAM，7Hz | 重、服务成本高 | 不作为主策略；可作为离线教师/世界模型评估 |
| GigaBrain-0 | 世界模型数据 + Embodied CoT | 复杂模型不等于会收尾 | 推理时预算化修复 + 安全包络；不追求更大 CoT |
| MPCoT / VLA-ATTC | 潜空间多路径/相对 critic | 通用测试时扩展，未针对评分步骤/安全/服务 | 只在最后子目标/接触/人干扰触发；与 ledger/安全/服务联动 |
| CheckVLA / SafeLoop | 世界模型验证/风险回滚 | 通用安全，未针对本赛评分结构 | 多信号风险 + conformal/CVaR + 收尾巩固 |
| NORM-VLA（上一轮） | 进度 + 脚本 + 验证 + 人机状态机 | 缺长程预算、多轮内省、安全校准、服务持久 | 加 P-09/P-10/P-11/P-12，形成 ENDURE-VLA |

## 12. 合规检查清单

- [ ] 一个 policy 类；`metadata` 字段完整；token 在 metadata 与每步 `meta.token` 中都正确。
- [ ] `control_space` 与动作键一致；`action_chunk_size` 与返回形状一致；无多余键。
- [ ] 4 相机 + 状态 + 语言按 `obs_delta_indices` 读取；图像 resize 与 metadata 一致。
- [ ] 每端口独立状态；`reset()` 清空 ledger/进度/turn log/状态机/预算/时间戳；无跨回合泄漏。
- [ ] N 个连续端口从 8765 起；并发压测；无互相阻塞。
- [ ] 无在线梯度更新；无外网调用；所有模型/检测器本地；确定性种子。
- [ ] 动作平滑、限幅、可达；无 NaN/Inf/零向量；超时安全保持。
- [ ] 延迟稳定；critic/内省触发率受控；动作统计无异常离群。
- [ ] 数据与权重许可合规；外部数据使用以参赛手册为准（手册待复核）。
- [ ] 若“单模型”严格审计：进度/critic/风险头已并入同一 VLA 主干，或有明确合规说明。
- [ ] 安全回退/让行/abort 均有真机小样本验证；不做未经验证的“绝对安全”声明。

## 13. 结论

ENDURE-VLA 的核心不是“再做一个更大的 VLA”，而是把**示范中的评分步骤结构**变成可执行的在线状态：知道自己做到哪、还差哪一步、这一步是否值得重试、什么时候该收尾、人类干扰后如何续做、怎样在预算内安全地完成。它直接针对公开文档暴露的开环 chunk、无跨 chunk 记忆、重模型服务成本，并且完全落在现有提交接口的能力范围内。

**最小可行版本**：P-01 + P-02 + P-09 + P-11（进度 + 脚本 + 续航 + 安全）。先用 5 条/任务示例跑通步骤分段与进度模型，再用全量数据训练；在 8 个多物体/多步骤任务上验证“最后一步重试 + 预算化收尾”能否把步骤分转成成功率；验证通过后再加 P-04/P-10/P-12。

**最值得先做的一件事**：用 5 条/任务示例 + `score_steps` 跑通步骤分段与进度模型，先在 8 个多物体/多步骤任务上验证“最后一步重试 + 预算化收尾”能否把步骤分转成成功率。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UniBot 世界挑战赛创新研究（第 1 轮 · 续航能力 / 多轮对话 / 安全交互）

> 检索与核对日期：2026-12-06。来源：挑战赛官网与任务 JSON、提交仓库、HF 数据集、Unitree G1 官方参数页，以及 2026 年公开预印本/模型文档。
> 证据分级：**A** = 官方页面/仓库/JSON 可直接核对；**B** = 公开模型文档、论文、开源代码；**C** = teaser、推断或未复现数字。
> **本轮最重要的校准**：`leaderboard_data.json` 自标 `generated_from: gen_leaderboard.py`；`leaderboard.html` 内联注释明确写着 “The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the '排行榜即将公开' overlay”。因此榜单上的 29.7%/39.0 等数字是**随机生成的 teaser**，不是真实成绩。本轮不再把“榜首步骤分 39 vs 成功率 29.7”当作测量事实；只把它当作“评分结构可能产生完成缺口”的提示，并用任务 JSON 与公开模型文档做独立论证。

## 0. 本轮结论（先给答案）

**不要把主要精力继续押在“更大的 VLA”或“更重的世界模型”上。** 公开文档已经暴露了头部方案的共同结构性问题：

- MolmoAct2 一次规划 10–30 步并开环执行，**中途不能重新推理**，chunk 之间还会有 jerk（官方博客明确承认）；
- WALL-OSS-0.5 是 4B、32 步 chunk、当前观测输入，**没有显式的跨 chunk 任务记忆**；
- DreamZero 是 14B WAM，7Hz、150ms/chunk，泛化强但**很重**，不适合多端口、低延迟、长时服务；
- GigaBrain-0 已经用世界模型数据 + Embodied CoT，GigaBrain-0.7 甚至加入“进度跟踪 + 世界模型评估”的三系统，但这类“更复杂的模型”并没有自动解决收尾与恢复。

所以本轮的主张是：**把每个 episode 当作一次“长程、多轮、带安全约束的具身对话”**，在现有 VLA 外面加四层“薄但关键”的系统：

1. **续航（EnduranceLoop）**：预算受限的完成控制器——继续、验证、重试、回退、收尾、放弃；解决长程 compounding、无限重试、最后一步收尾。
2. **多轮（InnerDialogue）**：关键 chunk 边界的**潜空间多轮内省**——少量候选、相对 critic、结构化 turn log；不生成自然语言、不调外部 LLM、不破坏动作接口。
3. **安全（SafeEnvelope）**：校准风险 + CVaR + 安全 abort/resume——覆盖人手、物体稳定、碰撞、动作可信性与不可逆步骤。
4. **服务（SustainServe）**：跨 chunk 平滑、延迟/热感知、每端口隔离、具身效率（jerk/能量/完成时间）——让系统在长时、多端口评测中不退化。

**一句话**：不是换一个更大的基座，而是把“做到哪、下一步试什么、什么时候停、怎样不伤人/不摔物”变成可执行、可校准、可回退的在线状态。

## 1. 事实基线（F1–F12）

| 编号 | 已核实事实 | 等级 | 来源 |
|---|---|---|---|
| F1 | UniBot-V1：32 项真实桌面任务、32,000 条示范、169 小时；按**成功率 + 步骤分**排序；选手本地部署模型服务，评测系统在预约时段远程连接真机评测。 | A | https://unibot.unitree.com/challenges.html |
| F2 | 公开榜单 JSON 有 8 个通才模型，`generated_from=gen_leaderboard.py`，`specialist=[]`；榜单页内联注释说明是随机生成的 teaser，页面仍显示“Coming Soon”。 | A（存在性）/ C（数字） | https://unibot.unitree.com/leaderboard_data.json，https://unibot.unitree.com/leaderboard.html |
| F3 | 32 个任务各有 `tasks_v2/<slug>/info.json`，含难度、中英描述、`score_steps`（0–100 加权）、`generalization`（`unseen_object_3`、`human_1_note`、`human_4_note`）与 5 条示例索引。 | A | 例：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 |
| F4 | 提交协议：一个 policy 类，`metadata` + `get_action(obs)` + `reset()`；`control_space` 为 `joint` 或 `ee`；`action_chunk_size>=1`；评测端从 8765 起连接 N 个连续端口；逐步记录延迟与动作内容并做可信性检查。 | A | https://github.com/unitreerobotics/unibot_submission |
| F5 | 观测：4 路相机（左右高位 + 左右腕）、左右臂各 7 关节、左右 EE 位姿 xyz+rpy、左右夹爪、15 维下半身、语言指令。动作：夹爪 + pivot(7) + 关节或 EE 位姿，均为目标位置序列。**没有力矩接口、没有 1kHz 环、没有回合内成功反馈**；`observation.language` 是标量字符串，整回合不变。 | A | 同上 |
| F6 | 数据集：HF collection `unitreerobotics/unibot-v1-challenge-dataset`，按任务 LeRobot 数据集，单任务约 970–1530 episodes；以 HangCup 为例：1043 episodes、194,564 frames、30fps、640×480、AV1、4 相机、LeRobot v3.0。 | A | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset，https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup |
| F7 | G1 官方参数：整机约 35kg，23–43 DoF，9000mAh **快拆**电池，续航约 2h，54V 5A 充电器，局部风冷。 | A | https://www.unitree.com/g1 |
| F8 | MolmoAct2 公开文档：单次动作调用约 180ms（base）/790ms（adaptive depth）；一次规划 10–30 步并**开环执行**，中途不能重新推理，chunk 间可能 jerk；开箱只支持 SO-100、双臂 YAM、Franka，换人形需额外训练；训练数据含 720h+ 双臂 YAM。 | B | https://allenai.org/blog/molmoact2 |
| F9 | WALL-OSS-0.5 公开文档：4B，Qwen2.5-VL + flow-matching action expert，26 维状态/动作，32 步 chunk，10 步 flow sampler；文档只描述当前相机观测 + 状态 + 语言，未给显式历史接口；支持文本生成/子任务条件；base checkpoint 需在目标机器人上微调。 | B | https://huggingface.co/docs/lerobot/wall_oss_05 |
| F10 | DreamZero 公开文档：14B 自回归视频扩散 WAM，150ms/chunk，7Hz 闭环；泛化强（新任务/环境 2x），30 分钟新本体数据可适配；但模型很重。 | B | https://dreamzero0.github.io/ |
| F11 | GigaBrain-0 公开文档：3.5B 世界模型驱动的 VLA，RGB-D + Embodied CoT，PaliGemma2 + DiT flow matching，1,182h 真机 + 世界模型生成数据；GigaBrain-0.7 进一步做成“理解/规划 + 预测/评估 + 动作/控制”三系统，含进度跟踪与世界模型价值估计。 | B | https://gigabrain0.github.io/，https://arxiv.org/html/2608.15875 |
| F12 | 参赛手册（飞书）返回空/需登录，**规则细节未核实**：回合时限、每任务 trial 数、人类干扰协议、是否允许辅助模型等，均不能当作已知前提。 | A（不可读） | https://scnhkkqlu12w.feishu.cn/docx/UZ7OdFBcDoqP1dxgH62cHW1CnMh 等 |

### 1.1 任务评分结构（节选，均为 A 级事实）

| 任务 | 难度 | `score_steps` | 人为干扰注记 | 未见物体注记 |
|---|---|---|---|---|
| T01 挂杯子 HangCup | Easy | 抓杯把 50；挂到标记位 50 | human_1 杯子向后；human_4 杯子向右 | 缺少红色杯子和塑料架子 |
| T05 拔网线 DisconnectEthernet | Hard | 夹住网口再夹线 50；拔出 50 | human_1 把另一头也插上；human_4 移动手握网口 | 缺少其他颜色短网线 |
| T09 工具箱 ToolboxStorage | Hard | 2 个工具 25；全部工具 25；合盖 25；上锁 25 | human_1 胶带后移；human_4 胶带右移 | 无该字段 |
| T12 开锁 Unlock | Hard | 抓锁 30；拧钥匙 30；拨铁环 40 | human_1 锁左移；human_4 中途拿走 | 缺少一把绿色锁 |
| T16 叠毛巾 FoldTowel | Hard | 5 步各 20 | human_1/human_4 均会把叠好的毛巾翻开 | 无该字段 |
| T26 插网线 PlugInEthernet | Medium | 抓线 30；抓口 30；插入 40 | human_1 移开网线；human_4 移开插口 | 不同网线与端口 |
| T31 整理文具袋 OrganizePencilCase | Medium | 拉开拉链 30；放入全部文具 30；拉上 40 | 公开 JSON 无 `generalization` 字段 | 公开 JSON 无该字段 |

这些事实说明：**评分点是天然的“任务状态机”**，最后一步往往权重不低；而且任务明确包含“人手移动物体/撤销步骤”的测试轴。它们比 teaser 排名更可靠。

## 2. 榜单与头部方案体检

### 2.1 榜单是 teaser，不是成绩

- JSON 自标 `generated_from=gen_leaderboard.py`，`specialist=[]`，数值呈明显的随机分布（成功率 9%–40% 跨任务大幅抖动）；
- 榜单页仍显示“排行榜即将公开”，内联注释明确说真实榜单是随机生成、只用于背景模糊展示；
- 因此：**不能**用“榜首 29.7%”证明“当前 SOTA 只有 30%”，也不能用 per-task 排名证明“哪个任务最难”。这些只能作为“评分结构可能产生完成缺口”的弱提示。

### 2.2 头部方案的公开弱点（B 级，真实可核对）

| 方案 | 公开事实 | 对设计的含义 |
|---|---|---|
| MolmoAct2 | 10–30 步开环 batch；中途不重推理；chunk 间 jerk；换人形需额外训练 | 需要**中途触发 + 跨 chunk 平滑 + 收尾重试**；不能只靠“更大 batch” |
| WALL-OSS-0.5 | 4B；32 步 chunk；文档只给当前观测输入；支持文本/子任务 | 需要**跨 chunk 记忆/turn log**；可用其文本头做内部子任务条件，但不能依赖外部 LLM |
| DreamZero | 14B WAM；150ms/chunk；7Hz；泛化强但重 | 不适合做多端口、低延迟主策略；更适合离线教师/世界模型评估 |
| GigaBrain-0 | 3.5B；Embodied CoT + 世界模型数据；0.7 加三系统/进度/价值 | “加 CoT/加世界模型”本身不够；**推理时的预算化修复**才是差异点 |
| PI-0.5 / GR00T N1.5 | 通用 VLA 基线，非本赛专用 | 基座可换；外层完成/安全/服务层才是可复用的增量 |

## 3. 瓶颈诊断（D1–D8）

**D1（结构性）：步骤分是加权部分分，成功率是全或无。**
设任务有 \(K\) 个评分点，权重 \(w_i\)，策略完成第 \(i\) 步的概率为 \(q_i\)。步骤分的期望是 \(\sum_i w_i q_i\)，成功率的期望是 \(\prod_i q_i\)（或考虑相关性后的联合概率）。只要 \(q_i<1\)，成功率就会低于步骤分；最后一步难、步骤相关性强时，缺口更大。**这不是榜单数字证明的，而是评分定义直接推出的。** 所以“提高收尾/完成率”在期望上比“提高中间步骤精度”更直接。

**D2（机制）：开环 chunk 让“中途反应”缺失。**
MolmoAct2 官方承认一次规划 10–30 步、中途不重推理；WALL 也是 32 步 chunk。即使有 replan，chunk 内部仍是开环。接触/插入/旋转/人手进入工作区时，这种“盲执行”会把小偏差放大成失败。需要**关键段更短的决策周期 + 候选重选 + 跨 chunk 平滑**，而不是全程缩短 chunk（会推高延迟）。

**D3（长程）：compounding + 无回合内反馈。**
评测没有回合内成功/失败信号，只有观测和本体状态；一次抓空、一次被人类移动物体，后续动作全错。必须维护**任务 ledger**，从当前进度续做，而不是从头重来；同时要有**防停滞/防无限重试**的预算控制。

**D4（收尾）：多物体/多步骤的“最后一个”问题。**
任务要求“全部物体归位/所有步骤完成”；模型容易完成大部分，然后停在最后一个。需要**完成谓词 + 进度验证 + 收尾重试/合并**，并在预算不足时**巩固已完成步骤**，保住步骤分。

**D5（人机）：干扰不是噪声，而是任务的一部分。**
`human_1`/`human_4` 会移动物体、撤销步骤；HARP-Bench 显示人类打断下 ACT 真机 interruption 成功率 0.00（B 级证据，https://arxiv.org/html/2611.11123）。需要**让行、重绑定、进度回退检测、子目标重提示**；安全让行不能只是“停”，还要能**恢复**。

**D6（安全）：不是单一碰撞，而是多信号风险 + 动作可信性。**
评测端记录延迟与动作统计；NaN/Inf、零向量、巨大跳变、超限、抖动都可能被判定为不可信。安全包络必须同时覆盖：人手距离、物体稳定/跌落/倾洒、碰撞、动作异常、不可逆步骤（上锁/液体）。需要**校准阈值**，而不是拍脑袋。

**D7（续航）：不是电池数字，而是具身效率 + 服务稳定 + 长程持久。**
G1 约 2h、9000mAh 快拆电池；评测是多任务、长时、多端口。续航至少有三层：
1. **任务持久**：不因一次失败放弃，能重试/回退/收尾；
2. **具身效率**：jerk、路径长度、累计关节转动、运动能量、完成时间；
3. **服务持久**：p99 延迟、热节流、内存增长、N 端口互不阻塞。
“更大模型/更多候选”可能提高成功率，但会损害具身效率与服务持久，必须一起优化。

**D8（多轮）：没有外部人类对话通道。**
`observation.language` 是标量字符串且整回合不变；接口没有对话/中断/确认通道。所以“多轮对话”只能落在：
1. **策略与环境的隐式多轮**：每个 chunk 是一次 turn，观测是环境的回复；
2. **策略内部的潜空间多轮**：候选假设、critic、turn log、修复算子；
3. **人机非语言 turn**：让行→人移动→重绑定→恢复，是一种“隐式对话”。
自由文本 LLM 对话既没有通道，也可能违反“单模型/低延迟”约束，不作为主线。

## 4. 三个灵感词交叉

### 4.1 续航能力 → 具身效率 + 预算化持久 + 服务稳定

- **任务层**：EnduranceLoop 维护 ledger，按“进度增益/时间/能量/风险”决定继续、重试、回退、收尾、放弃；防停滞、防无限重试。
- **动作层**：在候选动作块同分时，用 jerk/能量/路径长度做**次级排序**；跨 chunk 用 B-spline/SEAM 类平滑，减少边界 jerk。证据：SmoothVLA（jerk 奖励，smoothness +13.8%）、SMILE（非边界加速度 -78.6%、速度变号 -42.3%）、SEAM（边界 jerk -27.7%，延迟 1.01x）、PHRetune（能量/effort 估计，成功率 +9.4pp，降低加速度/jerk；预印本，未复现）。
- **服务层**：SustainServe 做延迟/热感知调度、每端口隔离、内存有界、优雅降级；用 p99、抖动、内存增长、热节流事件做门控。证据：Thermal-Headroom Routing（deadline miss 改善 3.9–7.5pp，能耗 -12–15%；预印本）、Embodied Efficiency 论文（完成时间/平滑/累计关节转动/运动能量才是真效率）。
- **不做什么**：不把“续航”理解成单纯省电而牺牲成功率；不为了平滑把接触动作抹平；不做在线 RL/力矩控制。

### 4.2 多轮对话 → 潜空间内省 + 环境 turn + 非语言人机 turn

- **内部多轮**：在关键 chunk 边界，初始化 \(M\) 个潜空间假设，做 \(K\) 步 weight-tied refinement，用相对 critic 打分/聚合；最多 1–2 轮，超预算就退回单次动作。证据：MPCoT（潜空间多路径推理，ALOHA 平均 71.3→82.0，多物体/叠毛巾增益更大）、VLA-ATTC（不确定性触发 + 相对 critic 锦标赛，真机 PI0.5 +10.7pp，LIBERO-LONG 失败率 -50%+）、Critic-in-the-Loop（显式打破无限重试）。
- **环境 turn**：把每个 chunk 视为一次“发言”，观测是“回复”；维护结构化 turn log：`{子目标, 预期效果, 实际效果, 偏差, 采用的修复算子}`。这不是自然语言，而是固定维度的状态；可跨 chunk 保留，`reset()` 清空。
- **人机 turn**：让行/重绑定/恢复是“非语言对话”；人类移动物体后，策略重新“问”环境“现在角色在哪”，再决定继续/重做。证据：SocialVLA（人类反应作为干预信号，54.6% recall/69.5% precision/~1s hold）、WHIRL（干预感知世界模型，96.7% 成功、干预负担 -84%）、CycleVLA（失败预测 + 子任务回退，真机 91%）。以上均为预印本自报数字，未复现。
- **不做什么**：不做自由文本 CoT（延迟/合规/无通道）；不做跨 episode 记忆（reset 语义、无 outcome feedback、泄漏风险）；不把“多轮”做成无限反思。

### 4.3 安全交互 → 校准风险 + 物体照料 + 动作可信 + 人机让行

- **人手安全**：检测人手/人臂，按距离/进入工作区降速/让行；人类离开后重绑定、恢复。
- **物体安全**：放置稳定、不过度挤压、不跌落/倾洒；薄件、杯子、液体单独加权。
- **动作可信**：无 NaN/Inf/零向量/超限/巨大跳变；延迟稳定；动作统计在评测端可接受范围内。
- **任务安全**：不可逆步骤（上锁、合盖、液体）前做额外验证；顺序/位置约束作为硬约束。
- **校准**：用 conformal/分位数校准风险阈值，控制“误判为安全”的比例；用 CVaR 而不是期望来选候选，避免低概率高损失。证据：CheckVLA（action-conditioned 世界模型验证 + conformal，36.1% vs 27.6%；预印本）、SafeLoop（风险预测 + checkpoint/rollback，危险降低 70%；预印本）、WHIRL/SocialVLA（人机干预信号）。
- **不做什么**：不做力矩/CBF（接口不允许）；不把“安全”做成过度保守导致任务失败；不把安全阈值写死而不校准。

## 5. 旧清单分诊（P-01–P-08 → 本轮）

| 旧组件 | 判定 | 依据 | 本轮处理 |
|---|---|---|---|
| P-01 DemoStep 进度模型 | **保留/核心** | 评分结构 + 收尾问题；上一轮已设计 | 加 stall 检测、预算接口、ECE/温度校准 |
| P-02 NormScript 规范脚本 | **保留/核心** | 任务 JSON 有评分点/顺序/人干扰注记 | 加 turn-log schema、风险标注、不可逆步骤标记 |
| P-03 DemoForge 数据引擎 | **收窄** | 重型生成式物体替换风险高、验收难 | 只保留位姿/背景/干扰物 + 失败/人干扰合成；不做大规模生成式替换 |
| P-04 VeriAct 验证器 | **保留/升级** | 相对 critic 证据强；绝对分数不稳 | 改为 pairwise/相对 critic + action-conditioned 预测 + conformal 校准 |
| P-05 HumanLoop 状态机 | **合并** | 与安全包络高度重叠 | 并入 P-11 SafeEnvelope，保留状态机作为执行层 |
| P-06 DemoRetrieve 示范检索 | **降级/可选** | 与三个灵感词关系弱；检索错配风险 | 作为 P-10 的可选记忆先验，不作为主线 |
| P-07 RubricPretrain 评分预训练 | **暂缓** | 8×A100、收益不确定、与推理时修复相比性价比低 | 不做主线；先用 LoRA + 辅助头；后续再评估 |
| P-08 DeadlineChunk 截止时间块 | **合并** | 与持续服务/平滑高度重叠 | 并入 P-12 SustainServe |
| 旧 SC2M-5/TEMPO-SCOPE 控制环 | **已剪枝** | 力矩/1kHz/在线后验与接口冲突 | 不再讨论 |

## 6. 新创新点（P-09–P-12）

### P-09 EnduranceLoop —— 预算受限的完成/重试/收尾控制器

- **动机**：D1/D3/D4/D7——长程 compounding、最后一步收尾、无回合内反馈；Critic-in-the-Loop 也指出无限重试是真实失败模式。
- **与现有方案差异**：不是固定 horizon，也不是“失败就重试”；维护任务 ledger，用“进度增益/时间/能量/风险”做预算化决策，显式区分 continue / verify / retry / backtrack / consolidate / abort。
- **可行性**：规则 + 学习进度即可；不需要新基座；CPU 级开销；可作为 P-01 的外层控制器。
- **所需资源**：1 人 × 1 周；0 GPU（复用 P-01）。
- **落地步骤**：ledger schema → 预算估计（按任务难度/已用时间）→ 决策规则 → 防停滞/重试上限 → 收尾巩固 → A/B。
- **风险**：预算估错、过度重试、过早放弃；用保守预算 + 真机 A/B + 回退基础策略。

### P-10 InnerDialogue —— 关键 chunk 边界的潜空间多轮内省

- **动机**：D2/D8——开环 chunk 不能中途反应；没有外部对话通道；MPCoT/VLA-ATTC 证明潜空间多轮 + 相对 critic 可以在不生成文本的情况下提升长程任务。
- **与现有方案差异**：不是自由文本 CoT，也不是每步跑多次 7B；只在关键段触发，\(M\) 个候选、\(K\) 步 refinement、相对 critic 选优/聚合；维护结构化 turn log，跨 chunk 记忆“试过什么、发生了什么、下一步换什么”。
- **可行性**：两条实现路径：
  1. **不改基座**：候选动作采样 + pairwise critic（VLA-ATTC 风格），训练一个 20–50M critic；
  2. **轻量改基座**：在 flow-matching 动作头加 weight-tied refinement（MPCoT 风格），训练成本更高但延迟更可控。
  优先 1，2 作为增强。
- **所需资源**：1–2 人 × 2–3 周；1–2 GPU；失败/近失配数据用 P-03 收窄版生成。
- **落地步骤**：定义触发条件（不确定性/进度停滞/接触/最后一步/人手）→ 候选生成 → critic 训练/校准 → turn log → 预算/延迟门控 → 消融。
- **风险**：critic OOD、候选多样性不足、延迟超预算、reward hacking；用 pairwise + 关键触发 + 基础策略回退 + 真机排序相关性门控。

### P-11 SafeEnvelope —— 校准的多信号安全包络

- **动机**：D5/D6/D7——人手干扰、物体稳定、动作可信、不可逆步骤；安全不能靠拍脑袋阈值。
- **与现有方案差异**：不是单一碰撞检测，也不是“检测到人就停”；多信号风险向量 + conformal 阈值 + CVaR 候选选择 + 安全 abort/resume；把“动作可信性”纳入安全。
- **可行性**：人手/物体检测复用 P-02/P-05；风险头 20–50M；校准集来自示范 + 合成扰动 + 少量真机；无需力矩。
- **所需资源**：1 人 × 2 周；1 GPU。
- **落地步骤**：定义风险信号 → 标签/校准集 → conformal 阈值 → CVaR 选择 → abort/resume → 人测。
- **风险**：过保守、分布漂移、误检；用分层阈值 + 迟滞 + 回退 HumanLoop + 真机安全测试。

### P-12 SustainServe —— 持续服务与具身效率

- **动机**：D7——多端口、长时评测、热节流、延迟抖动；MolmoAct2 官方承认 chunk 间 jerk；具身效率（jerk/能量/完成时间）被忽视。
- **与现有方案差异**：不是单纯异步/批处理；把跨 chunk 平滑、延迟/热感知调度、每端口隔离、内存有界、优雅降级、能量/jerk 次级排序放在一个服务层。
- **可行性**：纯工程 + 轻量平滑；不改基座；本地 `run_client.py` 可压测。
- **所需资源**：1 人 × 1–2 周；0–1 GPU。
- **落地步骤**：profile → chunk 长度/平滑 → 调度/隔离 → 压测 → 具身效率指标 → 降级策略。
- **风险**：平滑伤精度、批处理增延迟、热降频误判；用任务成功率门控 + 逐端口超时 + 回退原始 chunk。

### P-13（暂缓）TaskDiary —— 跨 episode 任务日记

- **想法**：把上一回合的失败/成功写入任务日记，下一回合复用。
- **为什么暂缓**：`reset()` 语义要求每回合独立；评测没有回合内 outcome 反馈；跨回合记忆可能造成信息泄漏/污染；规则未核实。**不作为本轮主线**，只在离线评测中作为分析工具。

## 7. 旗舰组合：ENDURE-VLA

**ENDURE-VLA = NORM-VLA 的 P-01 进度 + P-02 脚本 + P-04 验证 + P-05 人机状态机 + 新增 P-09 续航 + P-10 内省 + P-11 安全 + P-12 服务。**

- **MVP（最稳）**：P-01 + P-02 + P-09 + P-11。
  先用“进度 + 脚本 + 预算化收尾 + 安全包络”验证：最后一步/多物体任务能否把步骤分转成成功率，且不增加人伤/物损。
- **完整版**：MVP + P-04（相对 critic）+ P-10（潜空间多轮）+ P-12（持续服务）。
  P-03 只做收窄版数据；P-07 暂缓；P-06 可选；P-13 不做。
- **为什么这个组合**：
  1. 直接对准评分结构与公开模型弱点（开环 chunk、无跨 chunk 记忆、重模型）；
  2. 全部落在位置目标接口内，不依赖力矩/1kHz/回合内反馈；
  3. 每一层都有零等价回退（无进度→基础策略；无内省→单次动作；无安全→保守 HumanLoop；无服务→原始 chunk）；
  4. 基座无关：可包在 MolmoAct2/WALL-OSS/UnifoLM/pi0.5 上。
- **不做的事**：不追 teaser 排名；不训更大的 VLA；不把 14B WAM 当主策略；不做在线 RL/力矩/CBF；不做跨 episode 记忆。

## 8. 风险与回退（旗舰层）

| 编号 | 风险 | 触发条件 | 缓解 | 回退 |
|---|---|---|---|---|
| R1 | 进度标签噪声 | 遮挡/透明/关节件 | 多源谓词 + 软标签 + VLM 复核 + ECE | 关闭进度，只用成功/失败 |
| R2 | critic 真机选错 | 合成负样本与真机错位 | pairwise + 关键触发 + 真机排序相关性 | 直接执行基础动作 |
| R3 | 内省延迟超预算 | 候选多/refinement 多 | 触发率 ≤30%、M/K 自适应、共享前缀 | 单次动作 + 大 chunk |
| R4 | 安全过保守 | 人手误检/阈值过严 | 迟滞 + 分层阈值 + 置信度门控 | 关闭让行，只保留撤销恢复 |
| R5 | 平滑伤接触 | 薄件/插入/液体 | 只在非接触段平滑；接触段保真 | 原始 chunk + 限幅 |
| R6 | 能量项伤任务 | 接触力需要“硬”动作 | 只在同分候选间做次级排序 | 关闭能量项 |
| R7 | 服务复杂/阻塞 | 多端口/热节流 | 每端口隔离 + 有界队列 + 降级 | 单端口/原始 chunk |
| R8 | “单模型”审计 | 规则不允许辅助模型 | 多头单主干优先；辅助模块写入说明 | 只保留多头版本 |
| R9 | 规则未知 | 手册不可读 | 以官网/仓库为准；保守合规 | 等手册可读再改 |
| R10 | teaser 过拟合 | 只盯榜单数字 | 以任务 JSON + 真机留出集为准 | 忽略榜单 |

## 9. 最值得押注

**最值得押注：在最后子目标上做“预算受限的潜空间多轮内省 + 相对 critic 重试/回退”，并用平滑/能量代价做同分裁决——这比换更大的 VLA 更直接地把步骤分转成成功率，同时守住延迟与安全。**
<!-- IDEA:END -->
