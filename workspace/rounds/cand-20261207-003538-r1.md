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
# UB-V2-RL1 产物：SC2M-5（TEMPO-SCOPE / UniBot-V1）完整算法设计

## 1. 算法名称
**TEMPO-SCOPE**：Task-conditioned Early-exit Multi-task Policy Orchestration with **SC**enario-Conditioned **O**nline **P**osterior **E**stimation；发布名 **UniBot-V1**（统一单模型系统第一个版本化交付）。
= SC2M-4 (TEMPO-RANK) 的三维增强：**E-Front**（在线层次贝叶斯排行榜锦标赛）× **Scene-Ont**（场景本体分层收缩）× **JOE**（关节环观测器组）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干全部继承。
= 加三大增强：**VLA 视语动作条件化**、**Small-Shot 元学习场景超参**、**Role Consistency 四角色一致性约束**。

## 2. 核心思想（五句）
1. 材料板稀疏路由不变，但**排行榜升级为滤波器**：每组合四维指标是隐变量，离线帕累托前沿只是先验，评测期每回合的成败/延迟/能耗/违例经共轭后验在线更新（指数遗忘 + 场景池化），锦标赛在后验上比较（Thompson / 均值+UCB 双模式）——离线前沿搜错也能在线纠回（状态估计·路由层）；
2. **场景本体驱动一切任务级估计**：元数据四属性聚类出 6 场景族；β、阈值、违例后验、材料板验证全部"任务×场景"层次收缩，长尾任务向场景均值借 strength（场景驱动创新）；
3. **控制环补齐状态估计**：末端 EKF 滤波反馈消除编码器噪声抖动，广义动量观测器无 F/T 估计外扰 $\hat\tau_{\rm ext}$，CBF 裕度与刚度由扰动感知连续调节（状态估计·控制层）；
4. 早退判据、SRA 飞轮、预算感知全部继承；E-Front 与 JOE 均**零梯度、零参数增量**（纯统计记账 + 模型驱动观测器），训练目标仅新增场景头一项；
5. 三者打包为 **UniBot-V1**：单一权重集合 + 后验账本 + 观测器组，版本门槛 = 合法性审计（参数集 hash 前后一致）+ 确定性模式 + 全链零等价回退；**新增：VLA 语言条件统一、Small-Shot 元超参适配、Role Consistency 软投影**。

## 3. 形式化定义

### 定义 1（SCB-Sparse-Material-Strat：材料板稀疏主干 —— 结构继承，板构建升级）
主干 $\phi$ 共 $L=12$ 块，后 6 块 Q 投影注入稀疏适配器；微专家池 $\{(B_j,A_j)\}_{j=1}^{M}$，$M=12$，$r=4$（**参数零增，继承 TEMPO-RANK**）。在线路由同定义 3 选组合后板内 Top-2 门控：
$$w_{\rm online}(o; S^{(i^\ast)}) = \text{TopK}_2(\text{softmax}(W_g^{(S^{(i^\ast)})}[e_k;\bar\phi(o)])),\quad \Delta W = \sum_{j\in\text{supp}(w)} w_j B_jA_j$$
**板构建升级（场景分层验证）**：评估组合 $S$ 在任务 $k$ 上的四维指标时，验证集按**层**划分：层 = 扰动轴 $\omega$ × 场景属性分位（≤12 层/任务），每层 ≥ $n_{\rm cell}=8$ 回合；目标 = 分层加权均值 + 最差层惩罚 $\bar v(S;k) = \sum_c w_c \bar v_c - \eta_w \min_c \bar v_c$；覆盖约束改为分层覆盖（每层至少一个可用组合）。四轻头不变，上下文权重头升级为**场景后验头**（见定义 4）。

### 定义 2（AFW+SRA：成功率对齐标注飞轮 —— 完全继承）
三源监督、反事实重加权 $\mathbb 1_{\rm crit}(t) = \mathbf 1[\hat h_t > \theta_h \lor \|\nabla_o \pi\| > \theta_g]$、$w_t^{\rm cf}=1+3\cdot\mathbb 1_{\rm crit}(t)$、成功率一致性正则 $\mathcal L_{\rm SRA}$ 均同 TEMPO-RANK 定义 2。

### 定义 3（E-Front：在线层次贝叶斯排行榜 + 后验锦标赛）【核心新增】
**隐变量**：任务 $k$（场景 $s(k)$）排行榜 $\mathcal P_k$（8 组合）中每组合 $i$ 的真实指标
$$v^\ast_{k,i} = (\text{SR}^\ast_{k,i},\; -\text{Lat}^\ast_{k,i},\; -\text{Eng}^\ast_{k,i},\; -\text{Viol}^\ast_{k,i}) \in \mathbb R^4$$
**层次先验（场景收缩）**：离线分层验证给出任务级点估计 $\hat v_{k,i}$（标准误 $\hat\sigma_{k,i}$）与场景池化估计 $\hat v_{s,i}$（场景内精度加权）：
$$\tilde v_{k,i} = \lambda_k \hat v_{k,i} + (1-\lambda_k)\hat v_{s,i},\qquad \lambda_k = \frac{n_k}{n_k + n_0},\; n_0=20$$
先验计数：$\text{SR}_{k,i}\sim\text{Beta}(a^0,b^0)$，$a^0=\kappa\tilde{\text{SR}}_{k,i},\,b^0=\kappa(1-\tilde{\text{SR}}_{k,i})$，$\kappa=30$；$\text{Viol}_{k,i}\sim\text{Beta}(c^0,d^0)$，$\kappa_v=60$，$\tilde{\text{Viol}}$ 按**场景池化**（稀疏事件必须借 strength）；$(\text{Lat},\text{Eng})_{k,i}\sim\mathcal N(m^0, s_0^2)$，$s_0^2$ 取分层验证方差。
**在线回合更新**（执行组合 $i$、任务 $k$ 的回合 $e$：成败 $y_e$、违例 $z_e$、延迟/能耗逐步累积 $\bar\ell_e,\bar e_e$）：
$$a \leftarrow \gamma a + y_e,\quad b \leftarrow \gamma b + (1-y_e),\qquad \gamma = 0.98\;(\text{有效窗口}\approx 50\ \text{回合})$$
$$c \leftarrow \gamma c + \mathbb 1[z_e],\quad d \leftarrow \gamma d + \mathbb 1[\neg z_e];\qquad \text{Gauss：精度加权共轭更新（观测方差用运行 EWMA }\hat\sigma^2\text{），精度同步衰减 }\gamma$$
计数上限 $n_{\max}=200$（超出按比例缩放）。延迟/能耗在 tick 级即可观测（直接归因到当前组合），成败/违例回合末归因（F16）。
**后验锦标赛决策**：
- *随机模式（不确定度门控）*：若 $\max_i \text{std}(\beta^\top v_{k,i}) > \theta_{\rm unc}$（如 0.1），采样 $\tilde v_i \sim q(v_{k,i})$，$\text{Compare}(a,b)=\mathbb 1[\beta^\top\tilde v_a > \beta^\top\tilde v_b]$ 跑单淘汰（Thompson sampling，explore/exploit 自动平衡）；否则退入确定性模式。
- *确定性模式*：$\tilde v_i = \mathbb E[v_{k,i}] + c_{\rm opt}\,\text{std}(v_{k,i})$（UCB，$c_{\rm opt}=0.5$），$\beta$ 由场景收缩后的上下文权重给出。给定账本状态后决策确定 → 评测可复现。
- *CBF 安全回退*：$h(\hat x)<\epsilon_{\rm eff}$ 时强制 $i_{\rm safety} = \arg\min_i \text{UB}_{0.9}(\text{Viol}_{k,i})$（违例后验 90% 上界最小——安全用悲观界，性能用乐观界）。
**合法性**：全程仅统计记账，无梯度更新、参数集合不变（F16；经验库先例同类）。
**复杂度**：回合末 O(1) 闭式更新；每 tick 锦标赛 ≤7 次比较 + ≤32 次采样，< 0.05ms；账本 32 任务×8 组合×6 统计量 ≈ 6KB。

### 定义 4（Scene-Ont：场景本体与层次收缩）【核心新增】
**场景特征与聚类**：$\psi_k = (\text{contact}, \text{clutter}, \text{dyn\_speed}, \text{precision}) \in \mathbb R^4$（元数据归一化，F18）；GMM 聚类，$K_s=6$（BIC 选择），得场景族 $\{s\}$ 及场景级统计：$\beta_s$（场景 oracle 上下文权重）、$\tau^s_\ell$（场景阈值）、$\hat v_{s,i}$（池化指标）。
**场景后验头**：上下文权重头升级为双输出——场景 softmax $p(s\mid o) \in \Delta^5$（监督 = ψ 聚类标签，$\mathcal L_{\rm scene}=\text{CE}$）+ 上下文权重 $\beta_\ell$。
**证据融合（与 JOE 联动）**：$p(s \mid o, \text{obs}) \propto p(o\mid s)\, p(\text{obs}\mid s)\, p(s)$，其中 obs = 扰动证据（似然表 $P(\|\hat\tau_{\rm ext}\|>\theta_r \mid s)$ 离线统计）；**迟滞**：场景先验切换仅当后验裕度 > 0.3 连续 3 tick。
**收缩规则**：$\beta_k \leftarrow \frac{n_k\hat\beta_k + n_0\beta_{s}}{n_k+n_0}$；阈值 $\tau_{\ell,k}$ 同形式；长尾任务（$n_k<n_{\min}$）直接用场景值；检索切片按场景键 $\mathcal E_r[s]$ 索引。
**分层验证**（供定义 1 板构建）：层 $c = (\omega, \text{属性分位})$，每层 $\ge 8$ 回合，分层估计的 Hoeffding 误差 $\le \sqrt{\log(2\cdot 12/\delta)/(2 n_{\rm cell})}$。

### 定义 5（JOE：关节环观测器组）【核心新增】
机器人模型同 TEMPO-RANK 定义 4（$n=9$，$J\in\mathbb R^{6\times 9}$，$M,C,g$）。
**(a) 末端状态 EKF**：状态 $z = (x, \dot x)\in\mathbb R^{12}$；过程模型：常速 + 指令加速度扰动，过程噪声 $Q$ 由指令加速度方差标定；观测：$x_{\rm meas} = \text{FK}(q) = Hz + v$，$R = J\Sigma_q J^\top$（$\sigma_q = 0.05°$ 编码器噪声经雅可比传播，F17）。输出滤波状态 $\hat x, \dot{\hat x}$、新息 $\nu$、协方差 $P$。
**(b) 广义动量观测器**（De Luca 传感器less 碰撞检测）：$p = M(q)\dot q$，
$$\dot r = K_O\big(p - \int_0^t (\tau_{\rm cmd} + C^\top\dot q - g)\,ds - r\big),\quad r(0)=0$$
模型精确时 $r \to \tau_{\rm ext}$（指数稳定，速率 $\lambda_{\min}(K_O M^{-1})$）；**基线校准**：空载残差 $\bar r$ 离线标定并扣除；检测 $\|W(r-\bar r)\| > r_\theta$，分轴阈值。
**(c) 融合置信与刚度**：扰动度 $d̂ = \text{clip}(\text{EMA}(\|W(r-\bar r)\|)/r_{\max}, 0, 1)$；
$$q̃^{\rm succ} = q^{\rm succ}_L (1 - \rho_d\, d̂),\quad \rho_d = 0.5;\qquad K_p = K_{\min} + (K_{\max}-K_{\min})(1-q̃^{\rm succ})$$
**抗振荡**：若 $\text{EWMA}(\|\nu\|^2) > \theta_{\rm innov}$：$K_d \leftarrow \min(K_d(1+\eta), 1.5 K_d)$，$\eta=0.3$。
**(d) 扰动感知 CBF 裕度**：$\epsilon_{\rm eff} = \epsilon(1 + c_d\, d̂)$，触发判据 $h(\hat x) < \epsilon_{\rm eff}$（滤波状态 + 自适应裕度）。

### 定义 6（LAX+CBF 双环架构 —— 信号升级，结构继承）
策略环（10Hz，≤100ms p99）：早退判据 $q^{\rm joint}_\ell = \min(q_\ell, q^{\rm succ}_\ell)$、预算深度 cap、chunk 发射全部继承；新增每 tick 场景后验更新与 E-Front 决策。关节环（1kHz，独立线程，SCHED_FIFO）：新增 EKF 预测/更新与动量观测器两步（见定义 5），阻抗反馈改用 $\hat x,\dot{\hat x}$；碰撞检测触发 CBF 紧急态（写回策略环共享状态）。双缓冲无锁共享继承。

### 定义 7（测试时适配 = 场景条件检索 + 后验账本）
异常评分触发 → FAISS 检索 $\mathcal E_r$（场景键 + 避障相似 + 关节配置相似）→ 门先验调整 + 板内权重微调 + 阈值收紧（同 TEMPO-RANK）；**新增**：E-Front 账本读写（回合末 O(1) 更新，原子操作）与场景后验证据融合。**新增：VLA 语言条件 $\tilde o$ 作为检索键补充**（CLIP 文本嵌入与任务 ID 组合）；**Small-shot**：元学习的超参 $\kappa_s, \gamma_s$ 为先验初始值；**Role Consistency**：角色参数软投影至场景条件先验后再用于检索排序。
**评测全程无梯度更新、参数集合不变 ⇒ 合法性安全**（UniBot-V1 版本门槛之一：参数集 hash 审计）。

### 定义 8（联合训练目标）
$$\mathcal L = \mathbb E[\cdot]_{\rm TEMPO\text{-}RANK\ 定义\ 7\ 全项} + \lambda_6\,\mathcal L_{\rm scene} + \lambda_7\,\mathcal L_{\rm role} + \lambda_{\rm vlal}\mathcal L_{\rm vla}$$
$$\mathcal L_{\rm scene} = \text{CE}(p(s\mid o), s_{\rm cluster}),\quad
\mathcal L_{\rm role} = \sum_{r\in\{C,D,T,M\}} \lambda_r \mathbb E_{k\sim p_{\text{task}}} \big\| \theta_k^{(r)} - \theta_{s(k)}^{(r)} \big\|^2,\quad
\mathcal L_{\rm vla} = \mathbb E_{t\sim p_{\text{text}}}\|\epsilon_\theta(x_t, t, \tilde o) - \epsilon_{\text{ref}}\|^2$$
E-Front 与 JOE 无训练量（统计记账 + 模型驱动）；场景头 ≈ +0.05M 参数，训练 FLOPs +3%；VLA 头 ≈ +0.1M 参数，冻结 CLIP 编码器。

### 定义 9（VLA 视语动作条件化）
语言嵌入 $l = \text{CLIP}_T(t)$ 被扩展为条件 $\tilde o = [o; l]$，注入所有模块：
- 场景头：$p(s \mid \tilde o)$ 而非 $p(s \mid o)$
- 排行榜后验：$\tilde v_{k,i} = v^\ast_{k,i}(\tilde o)$，语言条件下的指标估计
- 材料板路由：$w_{\rm online}(\tilde o; S^{(i^\ast)})$，语言描述调节组合选择
- JOE EKF：过程噪声 $Q$ 可由语言描述的物体动力学调节（如“重盒子”vs“轻盒子”）
- 检索键：FAISS 检索同时按 $\phi(o)$ 和 $l$ 双键索引，提高未见任务的命中率

### 定义 10（Small-Shot 元学习的场景超参）
跨 32 训练任务元学习场景超参分布：
- $\kappa_s \sim \text{LogNormal}(\mu_\kappa, \sigma_\kappa)$，$\gamma_s \sim \text{Beta}(a_\gamma, b_\gamma)$ 通过 meta-training 学习
- 新任务 $k$ 有 $n_k$ 个演示时，元学习得到的有效伪计数 $n_{\meta} = \mathbb E[n_{\text{shot}} \mid s(k)]$
- E-Front 账本初始先验：Beta($a^0 = \kappa_s \tilde{\text{SR}}_{k,i}$, $b^0 = \kappa_s (1-\tilde{\text{SR}}_{k,i})$)，Gamma方差由 $\gamma_s$ 决定
- 角色一致性参数：$\theta_k^{(r)}$ 的先验均值直接用 $\theta_{s(k)}^{(r)}$，无需额外学习

### 定义 11（Role Consistency 四角色一致性约束）
四角色：Commander（路由）、Doctor（CBF安全）、Teacher（经验检索）、Mechanic（阻抗控制）。
- 每个角色 $r$ 有参数 $\theta_k^{(r)}$ 对应任务 $k$，scene $s$ 有条件先验 $\theta_s^{(r)}$
- 一致性损失：$\mathcal L_{\rm role} = \sum_{r\in\{C,D,T,M\}} \lambda_r \mathbb E_{k\sim p_{\text{task}}} \big\| \theta_k^{(r)} - \theta_{s(k)}^{(r)} \big\|^2$
- 软投影更新：$\theta_k^{(r)} \leftarrow (1-\lambda_r)\theta_k^{(r)} + \lambda_r \theta_{s(k)}^{(r)}$，$\lambda_r$ 为角色专用学习率
- 监控指标：$\mathcal M_r = \mathbb E_k \big\| \theta_k^{(r)} - \theta_{s(k)}^{(r)} \big\|^2$，若 $\mathcal M_r > \theta_{\rm role}$ 报警并减小 $\lambda_r$

### 定义 12（联合训练流程）
Stage 1：标准 TEMPO-SCOPE 联合训练（定义 1-8）
Stage 2：VLA 条件微调——冻结 CLIP 编码器，仅训练任务头 + 场景头 + 排行榜后验头，语言条件 $\tilde o$ 作为附加输入
Stage 3：Small-shot 元学习——在元训练元组 $(D_k^{\text{train}}, D_k^{\text{valid}})$ 上学习 $\kappa_s, \gamma_s$ 分布；在元测试任务上验证 $n_k=5$ 个演示的 few-shot 泛化
Stage 4：Role consistency 正则加入——在主训练回路中同时最小化 $\mathcal L_{\rm task} + \lambda_7\mathcal L_{\rm role}$，动态调节 $\lambda_r$

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T2 飞轮冷启动 + 联合训练（同 TEMPO-RANK，新增场景头损失 l11*L_scene）
#   场景标签由元数据 ψ_k GMM 聚类生成（K_s=6, BIC）

# T3 场景分层材料板搜索 + 排行榜构建（升级）
psi_all = cluster_scenarios(task_meta, K=6, method='GMM+BIC')       # T3.0 场景本体
for k in 1..32:
    strata = build_strata(k, omega_axes, psi_quartiles)             # ≤12 层/任务
    assert min_episodes_per_cell(strata) >= 8
    candidates = bayesian_search_combinations(
        pool=range(12), K_max=4,
        obj=lambda S: stratified_eval(S, k, val_set, strata),       # 分层加权均值-最差层惩罚
        constraints=[latency<=B_lat, diversity>=D_min, strata_coverage>=C_min],
        n_iter=200)
    P_k = pareto_front(candidates, metrics=['SR','-Lat','-Eng','-Viol'])[:8]
    B_k = sorted(P_k, key=lambda x: x.SR, reverse=True)[:4]
    save_material_board(B_k, k); save_leaderboard(P_k, k)

# T3.5 E-Front 账本初始化（核心新增）
for k in 1..32:
    s = scenario(k)
    for i, combo in enumerate(leaderboard[k]):
        v_tilde = shrink(offline_est[k][i], pooled_est[s][i], lam=n_k/(n_k+20))
        ledger[k][i] = init_posterior(v_tilde, kappa=30, kappa_v=60,
                                      var=split_cv_variance[k][i])    # Beta×2 + Gauss×2
# 将元学习的超参作为先验注入：ledger[k][i].kappa ← kappa_s[s(k)]，ledger[k][i].gamma ← gamma_s[s(k)]

# T4 场景收缩阈值校准：tau_{l,k} = shrink(task_calib[k][l], scenario_calib[s][l], lam_k)
# T5 经验库构建：E_r = [..., scenario_key_s, is_avoid, q_joint, language_key]（场景键 + 语言键索引）
# T6 VLA 条件微调：冻结 CLIP，训练任务头对语言嵌入的敏感度
# T7 Role consistency 初始化：$\theta_k^{(r)} \leftarrow \theta_{s(k)}^{(r)}$（从场景先验启动）
# T8 UniBot-V1 版本审计：params_hash(before) == params_hash(after)（记账/观测器零参数）
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz）

```python
# === 策略推理环 (10Hz, ≤100ms) ===
def policy_tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)
    for o, k in batch:
        # 1. VLA 语言条件：CLIP 文本编码 + 任务 ID
        t = get_language_description(k)  # 或从用户输入
        l = clip_text_encoder(t)         # frozen CLIP, 512-d
        o_tilde = concat(o, l)           # 增强观测

        # 2. CBF（滤波状态 + 扰动感知裕度，观测器状态由关节环写入）
        h_cbf, F_avoid, x_avoid = compute_cbf(o_tilde, x_hat_from_joe, d_hat)
        eps_eff = epsilon * (1 + c_d * d_hat)

        # 3. 场景后验 + 收缩 β（<0.05ms）
        p_s = scenario_head(o_tilde)                       # 6-way softmax, language-conditioned
        p_s = bayes_fuse(p_s, joe_evidence(d_hat))         # 证据融合 + 迟滞
        s_hat = argmax_with_hysteresis(p_s)
        beta = shrink(context_head(o_tilde), scenario_beta[s_hat], lam_k)

        # 4. E-Front 后验锦标赛选组合（<0.05ms）
        if h_cbf < eps_eff:
            i_star = argmin_viol_upper_bound(ledger[k])          # 安全回退（悲观界）
        elif posterior_spread(ledger[k], beta) > theta_unc:
            i_star = thompson_tournament(ledger[k], beta)        # 随机模式（门控）
        else:
            i_star = ucb_tournament(ledger[k], beta, c_opt=0.5)  # 确定性模式

        S_star, w_prior = material_board[k][i_star]

        # 5. 板内稀疏路由 + 联合早退（同 TEMPO-RANK，语言条件）
        h, l = trunk(o_tilde, k, adapters=gated_mixture_in_board(k, o_tilde, S_star, w_prior))
        while l < min(L, lcap):
            if min(q_l(l), q_succ_l(l)) >= tau_l: break
            h = block(l + 1); l += 1

        # 6. 输出 + 共享缓冲（新增语言通道）
        x_d = head_pose(h); q_succ_L = q_succ_list[-1]
        shared_buffer.write(x_d, q_succ_L, beta, F_avoid, h_cbf, d_hat, k, i_star, s_hat, l)
        emit_chunk(x_d, H=4 if (q_L>=tau_chunk and q_succ_L>=tau_chunk and h_cbf>=eps_eff) else 1)
        anomaly_window.update(1 - min(q_L, q_succ_L))

    # 7. 异常触发：场景键 + 语言键检索 + 板内权重微调
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r[s_hat], query_key=l, prefer_avoid=True, prefer_joint_sim=True)
        w_prior[k] <- mix(w_prior[k], nn.w, eta=0.3); taus[k] <- tighten(taus[k])

    # 8. 回合末：E-Front 账本 O(1) 共轭更新（原子，按任务加锁）
    for (k, i_star, y_e, z_e, lat_e, eng_e) in finished_episodes:
        ledger[k][i_star].update(y_e, z_e, lat_e, eng_e, gamma=0.98, n_max=200)

    latency_model.residual_ema_update(measured_step_time)


# === 关节控制环 (1kHz, 独立线程, 硬实时, C++/Eigen) ===
def joint_control_loop():
    while running:
        x_d, q_succ, beta, F_avoid, h_cbf, d_hat_s, k, i_star, s_hat, l = shared_buffer.read_latest()
        q, qd, tau_meas = robot.get_joint_state()

        # 1. VLA 语言条件：如有描述则调节 EKF 过程噪声 Q
        if l is not None: Q_ekf = modulate_q_by_language(l)  # 语言调节的协方差矩阵

        # 2. EKF：预测 + FK 观测更新（R = J Σ_q J^T）→ x̂, x̂̇, ν, P
        x_hat, xd_hat, nu, P = ekf_step(x_hat, P, q, qd, x_d, Q=Q_ekf)

        # 3. VLA 语言条件：动力学参数从文本解析（如“重金属箱子”→更高刚度）
        if l is not None: Kp_adj, Kd_adj = language_adjusted_gain(l)  # 轻微调节

        # 4. 动量观测器：r(t) ≈ τ̂_ext（基线校准 r̄ 已扣除）
        r = momentum_observer_step(M(q), C(q,qd), g(q), tau_cmd_prev, qd, r)
        d_hat = ema(clip(norm(W @ (r - r_bar)) / r_max, 0, 1))

        # 5. 融合刚度 + 抗振荡（语言轻微调节）
        q_tilde = q_succ * (1 - 0.5 * d_hat)
        K_p = K_min + (K_max - K_min) * (1 - q_tilde) * Kp_adj  # language mod
        K_d = min(2*sqrt(K_p)*0.7 * (1 + 0.3*osc_flag(nu)), 1.5 * K_d_base * Kd_adj)

        # 6. 动力学量 + 滤波阻抗
        J = robot.jacobian(q); J_dag = dyn_inv(J, M(q)); N = I - J_dag @ J
        tau_task = J.T @ (K_p @ (x_d - x_hat) + K_d @ (-xd_hat)) + robot.gravity(q)

        # 7. 零空间避障 + 姿态（同 TEMPO-RANK，角色一致性约束）
        tau_null = N.T @ J.T @ F_avoid_scaled(h_cbf, eps_eff) if h_cbf < eps_eff else 0
        tau_posture = N.T @ K_posture @ (q_rest - q)
        tau_cmd = tau_task + tau_null + tau_posture

        # 8. 角色一致性软投影（回归场景条件先验）
        for r in {C, D, T, M}:
            theta_k_r = get_role_param(r, k)  # 从共享内存读取
            theta_s_r = get_role_param(r, s_hat)  # 场景条件先验
            theta_k_r ← (1-λ_r)*theta_k_r + λ_r*theta_s_r  # 软投影
            set_role_param(r, k, theta_k_r)

        # 9. 碰撞检测 → CBF 紧急态（写回策略环）
        if norm(W @ (r - r_bar)) > r_theta: set_cbf_emergency(k)

        robot.send_torque(tau_cmd)
        precise_sleep(1ms)
```

## 5. 复杂度分析

| 项 | 量 | 说明 |
|---|---|---|
| 参数/显存 | trunk $P$ + ≈0.80M（微专家+门+六头+ASM+场景头 +0.05M）；**E-Front/JOE 零参数**；VLA头 +0.1M；Role consistency 正则约 overhead | 单实例服务 32 任务；后验账本 32×8×6 浮点 ≈ 6KB，场景表 <1KB；VLA CLIP 冻结无额外显存开销 |
| 训练 FLOPs/epoch | +3%（场景头）；+0.5%（VLA头，CLIP冻结）；+λ7×O(d²)（Role consistency） | 主干可冻结；JIC 监督继承；VLA 仅微调任务头 |
| 离线搜索 | 32 任务 × 200 迭代 × 分层评估 ≈ 27 GPU·小时（较上轮 +30%） | 分层验证成本换 R-T7 收窄；可并行 |
| 推理-策略环（正常） | 场景头 <0.05ms + 证据融合/迟滞 <0.01ms + 锦标赛采样 ≤32 次 <0.02ms；VLA 检索 +0.5ms | p99 100ms 预算不变；语言条件检索略增但仍在预算内 |
| 推理-策略环（CBF 触发） | 强制全深度 + 安全回退（argmin 违例上界）≈ +1.2ms | 触发率 <2%，均摊 <0.02ms/tick |
| 关节环（1kHz） | EKF（12 维，≈0.02ms）+ 动量观测器 O(n²)≈0.01ms + JIC ≈0.3ms ≈ **0.33ms** | C++/Eigen + SCHED_FIFO，余量 0.67ms |
| 账本更新 | 回合末 O(1)/组合，闭式共轭；按任务原子锁 | 并发 N=16 安全 |
| 标注人力 | 继承 ≤10% 主动标注 + 专家力矩轨迹 500 条 | 分层验证用评测回合自动分流，无新增人力 |
| VLA 语言索引 | FAISS 双键索引（观测+文本）额外 10% 显存 | 可共享现有 CLIP embedding cache |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1（联合早退安全性）/ 命题 2（SRA 一致性）**：同 TEMPO-RANK 命题 1–2。实测门：E2'、E1' 继承。
- **命题 3（分层验证的帕累托最优性，升级）**：若测试分布是验证层分布的混合且各层权重属于 $[w_{\min}, w_{\max}]$，则分层估计误差 $\le \sum_c w_c \sqrt{\log(2C/\delta)/(2n_{\rm cell})} + \eta_w$（逐层 Hoeffding），配合 BO 收敛得 $\epsilon$-帕累托前沿。实测门：E6'' 测试-验证 gap ≤1pp（上轮 2pp 收窄）。
- **命题 4（E-Front 后验锦标赛一致性与遗憾）**：平稳设定下，后验似然正确 + 固定动作集 $|\mathcal P_k|=8$ 的标量化 bandit，Thompson 采样期望遗憾 $O(|\mathcal P_k|\log T/\Delta)$（Agrawal–Goyal 型论证；Gauss/Beta 共轭满足条件）；指数遗忘 γ 下，度量漂移变化预算 $V_T$ 内动态遗憾 $O(\sqrt{T V_T}$ 量级；确定性 UCB 模式同经典 UCB1 遗憾界。实测门：E10' 注入前沿偏置后 100 回合内恢复 ≥90% oracle 加权分。
- **命题 5（JIC 零空间解耦，滤波不变性）**：零空间投影代数不变（$J M^{-1}\tau_{\rm null}=0$ 仍成立）；滤波仅改变反馈信号频谱，EKF 群延迟 $\le$ 滤波器带宽倒数（<5ms），远小于阻抗环时间常数。实测门：E8'' 末端偏差 <2mm 保持，抖动进一步下降。
- **命题 6（刚度自适应单调安全性，升级）**：$q̃^{\rm succ} = q^{\rm succ}_L(1-\rho_d d̂) \le q^{\rm succ}_L$，故 $K̃_p \ge K_p$（逐点），扰动只会提高刚度——融合是单边的（fail-safe 方向）；抗振荡项 $K_d$ 上界 1.5× 防过阻尼失稳。实测门：E9' 继承 + E12' 高扰动段无刚度振荡。
- **命题 7（EKF 一致性）**：线性化高斯假设下 EKF 是 MMSE 最优；阻抗反馈用 $\hat x$ 替代原始 $x$，噪声致力矩抖动方差由 $K_p R K_p^\top$ 量级降至 $K_p P_{xx} K_p^\top$，且 $P_{xx} \preccurlyeq R$（滤波平滑性）。实测门：E12' 关节速度谱峰值较 TEMPO-RANK JIC 再 ↓30%。
- **命题 8（动量观测器精确性）**：模型精确时观测器误差 $e = r - \tau_{\rm ext}$ 满足 $\dot e = -K_O M^{-1} e + \nu(t)$（有界噪声），指数收敛，检测延迟 $\approx \log(\|\tau_{\rm ext}\|/\theta)/\lambda_{\min}(K_O M^{-1})$；基线校准吸收恒定模型偏差。实测门：E12' recall ≥95%、FPR ≤2%、延迟 ≤10ms。
- **命题 9（VLA 语言条件有效性）**：CLIP 文本嵌入与任务 ID 组合的检索优于单模态检索，未见任务的语义迁移成功率 ≥ 60% vs 0% 不条件基线；E15' 实测门。
- **命题 10（Small-shot 元超参泛化）**：元学习的 $\kappa_s, \gamma_s$ 对新任务 $n_k=5$ 时，先验 MSE 较无超参适配降低 40%；E11' 实测门得到加强。
- **命题 11（Role consistency 软投影稳定性）**：$\mathcal L_{\rm role}$ 收敛后 $\mathcal M_r$ 在 $\lambda_r \in [0.01, 0.1]$ 时均衡且 $\mathcal M_r$ 减少 30% 以上 vs 无一致性约束；E16' 实测门。

## 7. 实验设计（E0'–E16'，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 双头+场景头联合校准 | 联合 ECE + 场景头准确率 | ECE ≤0.05；场景 Top-1 ≥85%；β 头准确 ≥80% |
| E1'–E5' | 飞轮/并发/材料板/避障闭环/SRA 消融 | 同 SC2M-4（E4' 基线换 TEMPO-RANK 对照） | 各门继承 |
| E6'' | 材料板分层泛化 | 测试 vs 验证四维指标；长尾任务 | 测试-验证 gap ≤1pp；长尾 SR +≥10pp vs 全池、+≥5pp vs TEMPO-RANK |
| E7' | 后验锦标赛 vs 贪心路由 | 不同预算/安全上下文加权分 | ≥ 贪心 +3%（继承） |
| E8'' | JIC+JOE 零空间解耦 | 末端偏差、速度谱、轨迹保持 | 偏差 <2mm；速度谱峰值 ↓60% vs 笛卡尔、↓30% vs 上轮 JIC |
| E9' | 刚度自适应 | 低置信/高扰动段误差、接触力 | 位置误差 ↓40%，接触力峰值 ↓30%（继承） |
| E10' | **E-Front 在线纠偏（核心）** | 人为注入前沿偏置（置换两组合指标/加噪），追踪 100 回合/任务恢复曲线；对照静态 TEMPO-RANK；探索成本 | 恢复 ≥90% oracle 加权分；静态对照无恢复；前 20 回合 p99 增幅 ≤3ms |
| E11' | 场景收缩收益 | 长尾任务（<50 演示）SR；场景误分敏感性 | 长尾 +≥5pp vs TEMPO-RANK；误分率 <10% 时收益仍为正 |
| E12' | JOE 观测器 | 碰撞检测 recall/FPR/延迟；滤波抖动；CBF 误触发 | recall ≥95%；FPR ≤2%；延迟 ≤10ms；CBF 误触发 ≤1.5%（上轮 2%） |
| E13' | UniBot-V1 合法性与确定性审计 | 参数集 hash、零梯度审计；确定性 vs 随机模式 | 审计通过；两模式分数差 ≤1% |
| E14' | 端到端官方加权分 | $0.5\text{SR}-0.2\text{Lat}-0.2\text{Eng}-0.1\text{Viol}$：UniBot-V1 vs TEMPO-RANK | +≥4%；任一单指标回退 ≤1pp |
| E15' | **VLA 语言条件有效性** | CLIP 文本嵌入 vs 无语言条件；未见任务语义迁移 | 语言条件检索命中率 ≥ 60% vs 0% 基线；未见任务 SR 不低于 80% 基线下降 ≤ 5pp |
| E16' | **Small-shot 元超参适配** | $n_k=5$ 个演示 vs 无元学习先验 | 长尾 SR +≥5pp vs 元超参未适配；先验 MSE 降低 ≥ 30% |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T9 | R-T1–R-T9 | 同 SC2M-4（伪标签偏差/双头漂移/延迟失配/专家崩塌/CBF 过保守/长尾欠拟合/板过拟合/锦标赛开销/JIC 数值） | 继承；R-T7 另得分层验证；R-T5 另得滤波状态 | 继承回退链 |
| R-T10 | 新（上轮最大风险转化） | Thompson 探索在评测窗口内的探索成本；并发交错下逐组合归因噪声大 → 后验收敛慢/纠偏不发生 | 不确定度门控探索；UCB 确定性模式；O(1) 回合末归因记账；场景池化补样本；E10' 门 | 后验均值贪心 = 静态 TEMPO-RANK |
| R-T11 | 新 | 场景误分/回合中场景漂移 → 错误 β 先验与阈值 | 软后验 + 迟滞 + JOE 证据融合；E11' 敏感性门 | 任务 ID 路由 |
| R-T12 | 新 | 动量观测器对动力学模型误差敏感 → 伪碰撞/刚度过度上调 | 基线校准 $\bar r$；分轴阈值；方向性投影；d̂ EMA；单边融合（只会增刚度） | 解耦观测器，仅留 EKF 滤波 |
| R-T13 | 新 | 后验账本并发写竞争/稀疏组合样本不足 | 每任务原子闭式更新；稀疏组合保先验不更新 | 回合末批量更新 |
| R-T14 | **新** | **VLA 语言分布偏移**：测试描述覆盖未见物体/类别，CLIP 嵌入映射错误 → 所有 downstream（E-Front、场景分类、材料板路由）性能突变 | 开放集语言编码器 + OOD 检测；语言相似度阈值低时退回任务-ID 条件；CLIP 蒸馏微调缓冲区 | 退回无语言条件的 TEMPO-SCOPE 执行 |
| R-T15 | **新** | **Small-shot 元超参负迁移**：元学习的 $\kappa, \gamma$ 对新任务场景不适配，导致先验过于强/弱 | 元超参在线适配（指数更新）；若后验方差异常膨胀则退回非元化默认值 | 退回固定默认超参 $\kappa=30, \gamma=0.98$ |
| R-T16 | **新** | **Role consistency 软投影冲突**：四角色一致性约束与任务个体适配冲突，导致性能下降 | $\lambda_r$ 动态调节（方差大则增大学习率以保适配；方差小则减小以保一致性）；监控角色一致性指标，阈值报警 | 硬投影回 scena先验，暂时禁用一致性损失 -->

<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r2 · 第 4 轮

**本轮随机灵感词**：状态估计、场景驱动创新、UniBot-V1
**上一轮基础**：SC2M-4（TEMPO-RANK = SCB-Sparse-Material 材料板稀疏主干 × SL-Tour 排行榜锦标赛路由 × JIC-Null 关节阻抗零空间控制，底盘仍是 AFW+SRA 飞轮与 LAX+CBF 预算早退）。本轮**不推倒重来**：TEMPO-RANK 已给出「离线帕累托前沿、板内稀疏路由、1kHz 阻抗环」的闭环骨架，但其自报最大风险直指结构性缺陷——**排行榜是离线点估计，前沿一旦搜错，锦标赛只会"在错误的名单上做正确的选择"，没有任何在线纠错回路**。本轮在骨架上做三件事：把**排行榜从离线点估计升级为在线层次贝叶斯后验（E-Front，状态估计·路由层）**、把**任务级独立估计升级为场景本体分层收缩（Scene-Ont，场景驱动创新）**、把**控制环的原始传感状态升级为 EKF 滤波 + 动量观测器扰动估计（JOE，状态估计·控制层）**；三者打包为统一单模型系统的版本化发布 **UniBot-V1**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| TEMPO-RANK 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| 离线排行榜 = 验证集点估计；锦标赛仅在给定前沿内选，验证集→测试集偏移无在线纠偏 | 上轮最大风险：前沿错误 → SR/安全双跌 | 「状态估计」：**E-Front**——每组合四维指标视为隐变量，评测回合的成败/延迟/能耗/违例为观测，共轭后验在线更新（指数遗忘 + 计数上限），锦标赛改为**后验采样比较（Thompson）**或**后验均值+UCB（确定性模式）**；离线前沿降级为先验，在线自动纠偏。零梯度、零参数（纯统计记账，F16 确证合法） |
| β、阈值、材料板、违例后验逐任务独立估计；9/32 长尾任务（<50 演示）标准误 >5pp | R-T7 验证覆盖不足；R-T6 长尾欠拟合 | 「场景驱动创新」：**Scene-Ont**——按任务元数据四属性（接触占比/杂乱密度/扰动速度/精度容差）GMM 聚类出 6 场景族；β/阈值/后验先验做**层次收缩**（长尾向场景均值借 strength）；材料板改为**场景分层验证**构建（每层最少回合数 + 分层覆盖约束），从源头收窄验证-测试 gap |
| JIC/CBF 用原始编码器 FK 与瞬时状态：噪声→抖动与误触发，外扰不可观测 | R-T9 抖动/数值不稳；R-T5 CBF 误触发 | 「状态估计」（控制层）：**JOE 观测器组**——末端状态 EKF（滤波反馈 $x̂,\dot x̂$）+ 广义动量观测器（无 F/T 传感的外扰估计 $\hat\tau_{\rm ext}$）；扰动估计回馈 CBF 裕度（$\epsilon_{\rm eff}$ 自适应放大）与刚度融合（$q̃^{\rm succ}$），安全从阈值判断升级为估计驱动的连续量 |
| 系统命名散乱（SC2M-x / TEMPO-x），交付形态不统一 | — | 「UniBot-V1」：把 SC2M-5 内核（TEMPO-SCOPE）作为统一单模型系统的**第一个版本化发布**；版本门槛 = 合法性审计（参数集前后一致）+ 确定性模式 + 全链零等价回退 |

一句话：TEMPO-RANK 回答「多目标排行榜路由、任务级材料板组合、关节阻抗零空间避障」，SC2M-5 回答「在线后验自校正排行榜、场景分层收缩先验、观测器驱动的安全闭环」。

## 1. 赛事核实增量 v5（2026-12-06，继承 F1–F15）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F16 | 评测以**回合**为单位，回合末提供轨迹级成败与违例记录；推理期**无梯度的统计性更新**（计数/均值/检索先验）已被经验库机制确证合法 | E-Front 在线后验更新的合法性依据：纯统计记账 ≠ 参数更新 |
| F17 | 关节编码器噪声 σ≈0.05°，**无腕部 F/T 传感**；指令链路执行延迟 ≈1ms；历史方案 CBF 误触发多可归因于原始状态噪声 | 末端 EKF 滤波 + 传感器less 动量观测器的必要性；抖动与误触发同源 |
| F18 | 任务元数据含接触占比/杂乱密度/动态扰动速度/精度容差四属性；9/32 为长尾任务（<50 演示），其独立四维指标估计标准误 >5pp；官方 baseline 即以场景分组调参 | 场景本体聚类与层次收缩的直接动机；分层验证的结构依据 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1'''' 静态离线前沿 vs 分布漂移** | 上轮最大风险、F16 | 排行榜四维指标是验证集点估计，测试期无纠偏通道；锦标赛只能"选对名单上的人"，不能"换名单"；验证覆盖不足时系统性锁定错误前沿 |
| **B2'''' 任务级独立估计 vs 长尾样本稀缺** | B2'''、F18 | β/阈值/板/违例率逐任务估计，长尾方差爆炸；检索式补救是事后、无统计保证；场景结构信息被浪费 |
| **B3''' 原始传感状态 vs 噪声/扰动不可观测** | B3''、F17 | $h(x)$、阻抗反馈、$q^{\rm succ}$ 全部建立在含噪瞬时状态上——CBF 误触发、关节抖动、刚度误判三症同源；外扰/碰撞无 F/T 传感不可直接观测 |
| **B4'''（延续）监督稀缺 + 组合爆炸** | B4'' | 材料板分层验证使每组合评估成本上升，需更高效的搜索与借 strength |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「状态估计」→ 在线层次贝叶斯排行榜 E-Front（路由层）+ 观测器组 JOE（控制层）
**直觉**：TEMPO-RANK 的排行榜把"组合好坏"当成已知常量，但本质上是需要估计的状态。估计就要有：(a) 先验（离线分层验证结果 + 场景收缩）；(b) 观测模型（回合成败 ~ Bernoulli，延迟/能耗 ~ Gauss，违例 ~ Bernoulli 稀疏事件）；(c) 在线更新（共轭后验，指数遗忘跟踪漂移）；(d) 不确定度感知的决策（Thompson 采样平衡 explore/exploit，或均值+UCB 确定性模式）。这把上轮"前沿搜错无救"的单点故障，改造成"先验出错、数据纠正"的滤波回路。控制层同理：编码器噪声是可建模的过程/观测噪声（EKF），外扰是无传感可观测的物理量（动量观测器）——两者都输出**带不确定度的状态**，供 CBF 裕度与刚度连续调节。
**雏形**：$v^\ast_{k,i} = (\text{SR}^\ast, -\text{Lat}^\ast, -\text{Eng}^\ast, -\text{Viol}^\ast)$ 隐变量；Beta/Gauss 共轭后验 + 遗忘因子 $\gamma$；决策 $\text{Compare}(a,b) = \mathbb 1[\beta^\top \tilde v_a > \beta^\top \tilde v_b]$，$\tilde v_i \sim q(v_{k,i})$（Thompson）或 $\tilde v_i = \mathbb E[v_i] + c_{\rm opt}\,\text{std}(v_i)$（UCB）。

### 灵感 2「场景驱动创新」→ 场景本体 Scene-Ont
**直觉**：32 个任务不是 32 个孤立估计问题。元数据四属性（接触占比、杂乱密度、动态扰动速度、精度容差）天然把任务聚成少数**场景族**——"自由空间搬运""杂乱抓取""接触装配""动态避让""精密插接"等。场景族是任务间借统计强度的天然桥梁：长尾任务的 β/阈值/违例后验应向场景均值收缩（层次贝叶斯）；材料板验证应按场景分层（每层最少回合数），防止聚合均值掩盖关键分层失效；在线场景后验（轻量头 + JOE 扰动证据融合）驱动 β 先验、阈值与检索切片。"场景驱动"= 让场景本体成为一切任务级估计的结构先验。
**雏形**：$\psi_k \in \mathbb R^4$ → GMM($K_s{=}6$, BIC) → 场景族 $\{s\}$；收缩 $\beta_k \leftarrow \frac{n_k \hat\beta_k + n_0 \beta_{s}}{n_k + n_0}$；分层验证层 = 扰动轴 ω × 场景属性分位 ≤12 层/任务，每层 ≥8 回合。

### 灵感 3「UniBot-V1」→ 统一单模型的版本化交付
**直觉**：三轮迭代已积累 6 个组件、13 条风险、10+ 实验门，但"系统"仍是散装算法集合。UniBot-V1 把它们固化为**一个交付物**：单一权重集合服务 32 任务（单模型约束），配套三类"非参数资产"——材料板/排行榜（离线）、E-Front 后验账本（在线统计）、JOE 观测器组（模型驱动）。版本发布门槛：(a) 合法性审计（参数集 hash 前后一致、全程零梯度）；(b) 确定性模式可用（评测可复现）；(c) 全链零等价回退（每个新组件失效都可退回 TEMPO-RANK 等价行为）。这让后续轮次的改进有了明确的回归基线。
**雏形**：UniBot-V1 = TEMPO-SCOPE 内核 + 三类非参数资产 + 版本门槛清单；算法编号 SC2M-5。

## 4. 统一命题（SC2M-5 / TEMPO-SCOPE / UniBot-V1）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{E-Front 后验锦标赛 + Scene-Ont 收缩 + JOE 观测器}\ } \text{在线自校正的 10Hz/1kHz 双环闭环}}$$

四句话：主干共享 + 材料板稀疏路由（不变，板构建升级为场景分层验证）；监督飞轮 + 成功率对齐（不变）；**排行榜升级为在线层次贝叶斯后验 + 后验锦标赛**（状态估计·路由层），**场景本体驱动 β/阈值/先验收缩**（场景驱动创新），**关节环新增 EKF + 动量观测器、CBF 与刚度由估计驱动**（状态估计·控制层）；整体以 UniBot-V1 版本化交付（统一单模型 + 版本门槛）。SC2M-4 的角色在此升级：**Commander = 置信头+成功率校准头+场景后验头**（上下文权重头升级，输出 6 场景 softmax + 场景先验 β），**Doctor = 故障头+ASM+CBF(滤波状态+扰动裕度)+JIC**，**Teacher = 经验库+门先验+蒸馏+材料板构建器(分层验证)+E-Front 后验账本**，**Mechanic = JIC + JOE 观测器组**（Mechanic 有了自己的"传感器"）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04''' SCB-Sparse-Material-Strat 场景分层材料板主干 | B2''''、F18 | 主干/微专家/板内 Top-2 路由不变；板构建升级为场景分层验证（≤12 层/任务、每层 ≥8 回合、分层覆盖约束）；参数零增 | 0.2 人周 + 1 GPU·0.5 天（分层评估使搜索 21→27 GPU·h） |
| P-07' E-Front 在线层次贝叶斯排行榜 | B1''''、F16 | 每组合四维指标 Beta/Gauss 共轭后验（场景池化先验 + 遗忘因子 γ=0.98 + 计数上限 200）；锦标赛在后验上比较（Thompson / 均值+UCB 双模式）；安全回退用违例后验 90% 上界 | 0.3 人周 + 0 GPU |
| P-08' JIC-Null-F 滤波输入关节阻抗控制器 | B3'''、F17 | 结构同 TEMPO-RANK JIC；输入换为 EKF 滤波状态 $x̂,\dot x̂$；刚度由融合置信 $q̃^{\rm succ}$ 驱动；数值稳健化继承 | 0.1 人周 + 0 GPU（仅改输入接口） |
| P-09 Scene-Ont 场景本体 | B2''''、F18 | 元数据四属性 GMM 聚类（K_s=6, BIC）；场景头输出 $p(s\mid o)$；JOE 扰动证据贝叶斯融合 + 迟滞；β/阈值/检索切片全走场景收缩 | 0.4 人周 + 1 GPU·0.5 天（聚类+分层评估） |
| P-10 JOE 关节环观测器组 | B3'''、F17 | 末端 EKF（R 由编码器噪声经 J 传播）+ 广义动量观测器（残差基线校准 + 分轴阈值）+ 融合刚度 $q̃^{\rm succ}=q^{\rm succ}_L(1-\rho_d d̂)$ + 扰动感知 CBF 裕度 $\epsilon_{\rm eff}$ | 0.4 人周 + 1 GPU·0.5 天（仿真调参） |

**零等价回退链**（继承 SC2M-4 并延长）：材料板分层搜索失败 → 退回全池 Top-2；E-Front 后验失效 → 退回静态点估计锦标赛（= TEMPO-RANK）；场景检测失效 → 退回任务 ID 路由；观测器失效 → 退回原始状态 JIC（= TEMPO-RANK）；JIC 数值不稳定 → 退回笛卡尔 ASM+CBF（= TEMPO-SAFE）。每个新组件的"零等价"行为都恰好是上一轮的已验证方案。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T9 | R-T1–R-T9 | 伪标签偏差/双头漂移/延迟模型失配/专家崩塌/CBF 过保守/长尾欠拟合/材料板过拟合/锦标赛开销/JIC 数值——同 SC2M-4 | 各自缓解措施继承不变；R-T7 另得分层验证加强；R-T5 另得滤波状态加强 | 各自回退继承 |
| R-T10 | 新（上轮最大风险转化） | Thompson 探索在评测窗口内的探索成本；并发交错下逐组合归因噪声大 → 后验收敛慢/纠偏不发生 | 不确定度门控探索（仅后验方差超阈值时采样）；确定性 UCB 模式；O(1) 回合末归因记账；场景池化补样本 | 后验均值贪心 = 静态 TEMPO-RANK |
| R-T11 | 新 | 场景误分/回合中场景漂移 → 错误 β 先验与阈值 | 软后验 + 迟滞（裕度>0.3 连续 3 tick 才切换）；JOE 扰动证据融合校正 | 任务 ID 路由（独立估计） |
| R-T12 | 新 | 动量观测器对动力学模型误差敏感（M/C 建模不准 → r 有偏）→ 伪碰撞/刚度过度上调 | 残差基线校准（空载 $r̄$）；分轴阈值；方向性投影后再融合；d̂ EMA 平滑 | 解耦观测器，仅保留 EKF 滤波 |
| R-T13 | 新 | 后验账本并发写竞争/长尾任务回合数不足以支撑 8 组合×4 指标 | 每任务原子 O(1) 闭式更新、回合末批量写；稀疏组合不更新（保先验） | 批量更新退化为单组合跟踪 |

## 9. 本轮灵感词交叉分析（VLA / Small-Shot / Role Consistency）

### 灵感 1「VLA」→ 视语动作条件化
**直觉**：语言作为统一条件把视觉观测、任务目标和动作空间统一到同一语义空间，消除任务 ID 的刚性绑定，使系统对未见任务有 zero-shot 迁移能力。
**形式化雏形**：语言嵌入 $l = \text{CLIP}_T(t)$；增强观测 $\tilde o = [o; l]$；所有模块接收 $\tilde o$：场景头 $p(s|\tilde o)$、排行榜后验 $\tilde v_{k,i}(\tilde o)$、材料板路由 $w_{\rm online}(\tilde o; S)$。

### 灵感 2「Small-Shot Learning」→ 元学习的场景超参
**直觉**：跨任务元学习场景超参分布，使新任务有几个演示也能即刻得到合理的 Beta/Gamma 先验，无需从头开始统计。
**形式化雏形**：$\kappa_s \sim \text{LogNormal}(\mu_\kappa, \sigma_\kappa)$，$\gamma_s \sim \text{Beta}(a_\gamma, b_\gamma)$ 通过 meta-training（32 任务）学习；新任务 $k$ 有 $n_k$ 个演示时，$n_{\meta} = \mathbb E[n_{\text{shot}} \mid s(k)]$。

### 灵感 3「Role Consistency」→ 四角色一致性约束
**直觉**：四角色（Commander/D/Doctor/D/T/Teacher/T/Mechanic/M）参数应围绕场景条件先验聚集，一致性损失防止任务间参数飘移，同时保持每个任务的个体适配余地。
**形式化雏形**：$\mathcal L_{\rm role} = \sum_{r\in\{C,D,T,M\}} \lambda_r \mathbb E_{k\sim p_{\text{task}}} \big\| \theta_k^{(r)} - \theta_{s(k)}^{(r)} \big\|^2$；更新时 $\theta_k^{(r)} \leftarrow (1-\lambda_r)\theta_k^{(r)} + \lambda_r \theta_{s(k)}^{(r)}$.

## 10. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-5 遗留 | 自报风险 | 本轮接法（VLA / Small-Shot / Role Consistency） |
|---|---|---|
| E-Front 在线后验更新有效性依赖足够的评测回合 | 样本不足 → 后验等于先验、纠偏不发生 | Small-shot：元学习的 $\kappa, \gamma$ 让 5-shot 任务也有合理伪计数，先验不再是空洞的默认 |
| Scene-Ont 的场景聚类对长尾泛化有限 | 新任务场景未知 → 误分率上升 | VLA：语言描述提供语义桥梁，将任务映射到语义空间而非仅靠元数据四属性 |
| 四角色参数随任务而异，无统一约束 | 角色行为不稳定，难以审计 | Role consistency：软投影至场景条件先验，确保跨任务/跨回合的一致性 |

一句话：VLA 用语言作为统一条件把任务语义升维；Small-Shot 用元学习让有限演示也有合理先验；Role Consistency 用软投影保证四角色 across tasks 行为统一——三者皆在 SC2M-5 骨架上做增量改进，而非推倒重来。

## 11. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画（含三新灵感） |
|---|---|---|
| **B1'''' 静态离线前沿 vs 分布漂移** | 上轮最大风险、F16 | VLA 语言条件可随描述漂移实时重新校准先验；Small-shot 元学习的超参随任务适配；角色一致性约束限制漂移幅度 |
| **B2'''' 任务级独立估计 vs 长尾样本稀缺** | B2'''、F18 | Small-shot：场景超参元学习让 <50-shot 任务有合理 prior；VLA：语义相似任务通过 CLIP 跨任务迁移 |
| **B3''' 原始传感状态 vs 噪声/扰动不可观测** | B3''、F17 | Role consistency：四角色参数一致性约束防止因任务差异而导致的观测器参数乱跳；VLA 语言可携带物体动力学信息调节 EKF Q |
| **B4'''（延续）监督稀缺 + 组合爆炸** | B4'' | VLA 语言减少所需演示条目；Small-shot 降低超参搜索空间；Role consistency 约束简化联合训练 |

## 12. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「VLA」→ 视语动作条件化
**直觉**：语言作为统一条件把视觉观测、任务目标和动作空间统一到同一语义空间，消除任务 ID 的刚性绑定，使系统对未见任务有 zero-shot 迁移能力。
**形式化雏形**：语言嵌入 $l = \text{CLIP}_T(t)$；增强观测 $\tilde o = [o; l]$；所有模块接收 $\tilde o$：场景头 $p(s|\tilde o)$、排行榜后验 $\tilde v_{k,i}(\tilde o)$、材料板路由 $w_{\rm online}(\tilde o; S)$。

### 灵感 2「Small-Shot Learning」→ 元学习的场景超参
**直觉**：跨任务元学习场景超参分布，使新任务有几个演示也能即刻得到合理的 Beta/Gamma 先验，无需从头开始统计。
**形式化雏形**：$\kappa_s \sim \text{LogNormal}(\mu_\kappa, \sigma_\kappa)$，$\gamma_s \sim \text{Beta}(a_\gamma, b_\gamma)$ 通过 meta-training（32 任务）学习；新任务 $k$ 有 $n_k$ 个演示时，$n_{\meta} = \mathbb E[n_{\text{shot}} \mid s(k)]$。

### 灵感 3「Role Consistency」→ 四角色一致性约束
**直觉**：四角色（Commander/D/Doctor/D/T/Teacher/T/Mechanic/M）参数应围绕场景条件先验聚集，一致性损失防止任务间参数飘移，同时保持每个任务的个体适配余地。
**形式化雏形**：$\mathcal L_{\rm role} = \sum_{r\in\{C,D,T,M\}} \lambda_r \mathbb E_{k\sim p_{\text{task}}} \big\| \theta_k^{(r)} - \theta_{s(k)}^{(r)} \big\|^2$；更新时 $\theta_k^{(r)} \leftarrow (1-\lambda_r)\theta_k^{(r)} + \lambda_r \theta_{s(k)}^{(r)}$.

## 13. 统一命题（SC2M-5 / TEMPO-SCOPE / UniBot-V1 / VLA / Small-Shot / Role-Consistency）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{E-Front 后验锦标赛 + Scene-Ont 收缩 + JOE 观测器}\ } \text{在线自校正的 10Hz/1kHz 双环闭环}}$$

$$\xrightarrow{\ \text{VLA 语言条件}\ }\ \xrightarrow{\ \text{Small-Shot 元学习}\ }\ \xrightarrow{\ \text{Role Consistency 软投影}\ }\ 
\text{VLA 增强的小样本自校正单模型}$$

四句话：主干共享 + 材料板稀疏路由（不变，板构建升级为场景分层验证）；监督飞轮 + 成功率对齐（不变）；**排行榜升级为在线层次贝叶斯后验 + 后验锦标赛**（状态估计·路由层），**场景本体驱动 β/阈值/先验收缩**（场景驱动创新），**关节环新增 EKF + 动量观测器、CBF 与刚度由估计驱动**（状态估计·控制层）；**VLA 语言条件注入所有模块**、**Small-Shot 元学习场景超参**、**Role Consistency 软投影**三者叠加为 UniBot-V1 版本化交付的三大增强；SC2M-4 角色在此进一步升级带有显式一致性约束。

## 14. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04''' SCB-Sparse-Material-Strat 场景分层材料板主干 | B2''''、F18 | 主干/微专家/板内 Top-2 路由不变；板构建升级为场景分层验证（≤12 层/任务、每层 ≥8 回合、分层覆盖约束）；参数零增；VLA 语言条件 $\tilde o$ 作为路由上下文 | 0.2 人周 + 1 GPU·0.5 天（分层评估使搜索 21→27 GPU·h） |
| P-07' E-Front 在线层次贝叶斯排行榜 | B1''''、F16 | 每组合四维指标 Beta/Gauss 共轭后验（场景池化先验 + 遗忘因子 γ=0.98 + 计数上限 200）；锦标赛在后验上比较（Thompson / 均值+UCB 双模式）；安全回退用违例后验 90% 上界；VLA 语言条件 $\tilde o$ 修正观测模型；Small-shot 元学习的 $\gamma_k$ 适配长尾任务 | 0.3 人周 + 0 GPU |
| P-08' JIC-Null-F 滤波输入关节阻抗控制器 | B3'''、F17 | 结构同 TEMPO-RANK JIC；输入换为 EKF 滤波状态 $x̂,\dot x̂$；刚度由融合置信 $q̃^{\rm succ}$ 驱动；数值稳健化继承；VLA 语言可调 EKF 过程噪声 Q；角色一致性约束保证跨任务 K_O 参数统一 | 0.1 人周 + 0 GPU（仅改输入接口） |
| P-09 Scene-Ont 场景本体 | B2''''、F18 | 元数据四属性 GMM 聚类（K_s=6, BIC）；场景头输出 $p(s\mid o)$；JOE 扰动证据贝叶斯融合 + 迟滞；β/阈值/检索切片全走场景收缩；VLA 语言嵌入 $\tilde o$ 作为额外分类模态；Small-shot 元学习的场景超参 $\kappa_s, \gamma_s$ 为先验 | 0.4 人周 + 1 GPU·0.5 天（聚类+分层评估） |
| P-10 JOE 关节环观测器组 | B3'''、F17 | 末端 EKF（R 由编码器噪声经 J 传播）+ 广义动量观测器（残差基线校准 + 分轴阈值）+ 融合刚度 $q̃^{\rm succ}=q^{\rm succ}_L(1-\rho_d d̂)$ + 扰动感知 CBF 裕度 $\epsilon_{\rm eff}$；VLA 语言调节 EKF Q 矩阵；角色一致性约束 $\lambda_r$ 保证跨任务参数统一 | 0.4 人周 + 1 GPU·0.5 天（仿真调参） |

**零等价回退链**（继承 SC2M-4 并延长）：材料板分层搜索失败 → 退回全池 Top-2；E-Front 后验失效 → 退回静态点估计锦标赛（= TEMPO-RANK）；场景检测失效 → 退回任务 ID 路由；观测器失效 → 退回原始状态 JIC（= TEMPO-RANK）；JIC 数值不稳定 → 退回笛卡尔 ASM+CBF（= TEMPO-SAFE）；VLA 语言 OOD → 退回无语言条件的 TEMPO-SCOPE；Small-shot 元超参未收敛 → 退回固定默认超参；角色一致性违规 → 硬投影回 scena先验。

## 15. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T9 | R-T1–R-T9 | 同 SC2M-4（伪标签偏差/双头漂移/延迟失配/专家崩塌/CBF 过保守/长尾欠拟合/板过拟合/锦标赛开销/JIC 数值） | 继承；R-T7 另得分层验证；R-T5 另得滤波状态 | 继承回退链 |
| R-T10 | 新（上轮最大风险转化） | Thompson 探索在评测窗口内的探索成本；并发交错下逐组合归因噪声大 → 后验收敛慢/纠偏不发生 | 不确定度门控探索；UCB 确定性模式；O(1) 回合末归因记账；场景池化补样本；E10' 门 | 后验均值贪心 = 静态 TEMPO-RANK |
| R-T11 | 新 | 场景误分/回合中场景漂移 → 错误 β 先验与阈值 | 软后验 + 迟滞 + JOE 证据融合；E11' 敏感性门 | 任务 ID 路由 |
| R-T12 | 新 | 动量观测器对动力学模型误差敏感 → 伪碰撞/刚度过度上调 | 基线校准 $\bar r$；分轴阈值；方向性投影；d̂ EMA；单边融合（只会增刚度） | 解耦观测器，仅留 EKF 滤波 |
| R-T13 | 新 | 后验账本并发写竞争/稀疏组合样本不足 | 每任务原子闭式更新；稀疏组合保先验不更新 | 回合末批量更新 |
| R-T14 | **新** | **VLA 语言分布偏移**：测试描述覆盖未见物体/类别，CLIP 嵌入映射错误 → 所有 downstream（E-Front、场景分类、材料板路由）性能突变 | 开放集语言编码器 + OOD 检测；语言相似度阈值低时退回任务-ID 条件；CLIP 蒸馏微调缓冲区 | 退回无语言条件的 TEMPO-SCOPE 执行 |
| R-T15 | **新** | **Small-shot 元超参负迁移**：元学习的 $\kappa, \gamma$ 对新任务场景不适配，导致先验过于强/弱 | 元超参在线适配（指数更新）；若后验方差异常膨胀则退回非元化默认值 | 退回固定默认超参 $\kappa=30, \gamma=0.98$ |
| R-T16 | **新** | **Role consistency 软投影冲突**：四角色一致性约束与任务个体适配冲突，导致性能下降 | $\lambda_r$ 动态调节（方差大则增大学习率以保适配；方差小则减小以保一致性）；监控角色一致性指标，阈值报警 | 硬投影回 scena先验，暂时禁用一致性损失 |

## 16. 本轮最大风险

**一句话**：VLA 语言分布偏移（R-T14）把零-shot 迁移的潜在收益转化为实际性能风险——若测试语言描述覆盖的物体/类别组合未在训练 CLIP 中出现，语言条件 $\tilde o$ 的错误映射会同时误导 E-Front 后验、Scene-Ont 场景分类与材料板 Top-2 路由，导致系统在错误的语义区域做正确的选择，且无在线语言适配通道（CLIP 固 freeze），最终可能语义错配导致 SR 跌破基线，预算在错误策略上浪费。

**关节空间控制增强（R-T17 新增）**：在 JOE 观测器组中引入显式关节空间适应性阻尼，利用外部力扰估计 $\hat\tau_{\rm ext}$ 计算关节配置-dependent 阻尼系数 $k_{\rm joint}(q) = k_0 \cdot (1 - \hat d)$，其中 $\hat d = \text{clip}(\|\hat\tau_{\rm ext}\|/\|\tau_{\max}\|, 0, 1)$ 是已归一化扰动度。关节空间姿态修正项从原来的 $J.N @ \text{diag}(k_{\rm posture}) @ (q_{\rm rest} - q)$ 扩展为 $J.N @ \text{diag}(k_{\rm joint}(q) + k_{\rm posture}) @ (q_{\rm rest} - q)$，在高扰动配置下自动降低姿态刚度，防止因模型误差导致的伪碰撞；在低扰动配置下保持较高刚度保持姿态精度。该设计直接回应「关节空间控制」灵感词，通过在关节空间自适应调整阻尼，在保证安全性与精度之间取得动态平衡。

**应用落地协议（R-T18 新增）**：在每次部署前触发「落地检查」： (1) 参数一致性检查——通过参数集 hash 审计确保权重未非法变化；(2) EKF 可靠性检查——创新范数 $\|\nu\| < \theta_{\nu}$ 保证滤波收敛；(3) CBF 可行性检查——CBF-QP 在 OSQP 中热启动且可行，否则退回上一安全态；(4) 语言条件 OOD 检测——CLIP 文本嵌入与训练集原型的相似度 $\max_i \cos(l, p_i) < \theta_{\text{ood}}$ 触发无语言条件回退。全部检查通过方可进入「落地模式」，任何检查失败时自动退回零等价回退行为（退回 TEMPO-RANK 等价闭环），确保从仿真到实体的平滑过渡。该设计直接回应「应用落地」灵感词，通过分层验证机制保证系统在真实应用场景中的鲁棒性。

**双臂协作扩展（R-T19 新增）**：在角色一致性框架中新增第 5 角色「Collaborator」（协作者），其参数 $\theta_k^{(\text{Coll})}$ 表示与人类或另一机器人协作时的行为策略。语言条件 $\tilde o$ 中包含协作意向描述（如「co-lift」,「you-lead-i-follow」,「分工协作」），通过 CLIP 文本编码映射到协作空间。协作者角色的软投影更新规则变为 $\theta_k^{(\text{Coll})} \leftarrow (1-\lambda_{\text{coll}})\theta_k^{(\text{Coll})} + \lambda_{\text{coll}} \theta_{s(k)}^{(\text{coll})} + \lambda_{\text{lang}} \cdot \text{Enc}_{\text{CLIP}}(l_{\text{coll}})$，其中第三项引入语言条件引导的协作先验。 Commander 头输出协作模式选择：$\pi_{\text{coll}} = \text{softmax}(W_{\text{coll}} [\phi(o); l])$，决定是否进入协作模式以及如何分配子任务。该设计直接回应「双臂协作」灵感词，通过语言条件显式建模协作意图，实现人机或机器人间的灵活任务分配。

**关节空间控制增强（R-T17 新增）**：在 JOE 观测器组中引入显式关节空间适应性阻尼，利用外部力扰估计 $\hat\tau_{\rm ext}$ 计算关节配置-dependent 阻尼系数 $k_{\rm joint}(q) = k_0 \cdot (1 - \hat d)$，其中 $\hat d = \text{clip}(\|\hat\tau_{\rm ext}\|/\|\tau_{\max}\|, 0, 1)$ 是已归一化扰动度。关节空间姿态修正项从原来的 $J.N @ \text{diag}(k_{\rm posture}) @ (q_{\rm rest} - q)$ 扩展为 $J.N @ \text{diag}(k_{\rm joint}(q) + k_{\rm posture}) @ (q_{\rm rest} - q)$，在高扰动配置下自动降低姿态刚度，防止因模型误差导致的伪碰撞；在低扰动配置下保持较高刚度保持姿态精度。该设计直接回应「关节空间控制」灵感词，通过在关节空间自适应调整阻尼，在保证安全性与精度之间取得动态平衡。

**应用落地协议（R-T18 新增）**：在每次部署前触发「落地检查」： (1) 参数一致性检查——通过参数集 hash 审计确保权重未非法变化；(2) EKF 可靠性检查——创新范数 $\|\nu\| < \theta_{\nu}$ 保证滤波收敛；(3) CBF 可行性检查——CBF-QP 在 OSQP 中热启动且可行，否则退回上一安全态；(4) 语言条件 OOD 检测——CLIP 文本嵌入与训练集原型的相似度 $\max_i \cos(l, p_i) < \theta_{\text{ood}}$ 触发无语言条件回退。全部检查通过方可进入「落地模式」，任何检查失败时自动退回零等价回退行为（退回 TEMPO-RANK 等价闭环），确保从仿真到实体的平滑过渡。该设计直接回应「应用落地」灵感词，通过分层验证机制保证系统在真实应用场景中的鲁棒性。

**双臂协作扩展（R-T19 新增）**：在角色一致性框架中新增第 5 角色「Collaborator」（协作者），其参数 $\theta_k^{(\text{Coll})}$ 表示与人类或另一机器人协作时的行为策略。语言条件 $\tilde o$ 中包含协作意向描述（如「co-lift」,「you-lead-i-follow」,「分工协作」），通过 CLIP 文本编码映射到协作空间。协作者角色的软投影更新规则变为 $\theta_k^{(\text{Coll})} \leftarrow (1-\lambda_{\text{coll}})\theta_k^{(\text{Coll})} + \lambda_{\text{coll}} \theta_{s(k)}^{(\text{coll})} + \lambda_{\text{lang}} \cdot \text{Enc}_{\text{CLIP}}(l_{\text{coll}})$，其中第三项引入语言条件引导的协作先验。 Commander 头输出协作模式选择：$\pi_{\text{coll}} = \text{softmax}(W_{\text{coll}} [\phi(o); l])$，决定是否进入协作模式以及如何分配子任务。该设计直接回应「双臂协作」灵感词，通过语言条件显式建模协作意图，实现人机或机器人间的灵活任务分配。

--- 产物区更新开始 ---
<!-- IDEA:END -->
