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
# UB-V2-RL1 产物：SC2M-7（COMPASS / UniBot-V3）完整算法设计

## 1. 算法名称
**COMPASS**：**C**ross-object attribute-aware **M**obile **P**redictive control **A**nd roadmap-governed **S**COPE（罗盘意象：路线图定向 + 探索预算指向短板轴）；发布名 **UniBot-V3**（统一单模型系统第三个版本化交付）。
= SC2M-6 (TEMPO-SCOPE+ / UniBot-V2) 的三维增强：**OAP+PGS**（物体属性探针 + 参数化技能空间，跨物体泛化）× **W-SPAC**（底盘-臂全身多速率预测协调，移动底盘）× **RAC**（声明式路线图治理器，技术路线图）；HTD/SPAC/VSEC、E-Front/Scene-Ont/JOE、AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干全部继承并升级。

## 2. 核心思想（五句）
1. **跨物体泛化 = 属性空间索引 + 参数连续生成**：θ_obj=(m,k,μ,c,f) 作隐变量，视觉先验 + 交互似然粒子滤波在线后验（OAP），控制参数由 g_ψ(θ_obj) 连续生成（PGS），账本按 k×m 属性格点（9 格）而非物体实例共享统计、两级层次收缩——同格跨物体借 strength，单位回合信息增益在物体轴上再 ↑2-3×（跨物体泛化）；
2. **移动操作 = 全身多速率双层视界预测**：长视界 400ms 粗粒度底盘滚动（2Hz，出路径提案）+ 短视界 10ms 精细臂滚动（每 tick，继承提案为名义轨迹），基座牵连惯性力前馈进臂仿真与 EKF，全身 CBF 裕度 h_wb=min(h_arm,h_base) 兜底；stop-then-manipulate 的 8s 重定位预算被压缩到并行协调（移动底盘）；
3. **治理即算法**：路线图声明为 DAG（组件×成熟度 TRL / 实验门 / 回退边），运行期解释器产出激活向量，CI 夜间核查声明-实测一致防漂移，**KPI 缺口向量把探索预算指向当前版本短板轴**（技术路线图·治理层）；
4. 早退判据、SRA 飞轮、预算感知、VLA、Small-Shot、Role Consistency（扩至 6 角色 +Navigator）、VSEC 辨识（对象扩展至被操作物体）全部继承；OAP/PGS/W-SPAC/RAC 均**零真实梯度**（PGS 蒸馏自仿真副本、OAP 纯贝叶斯滤波、RAC 纯配置解释），训练目标仅新增属性先验头与 PGS 蒸馏损失；
5. 三者打包为 **UniBot-V3**：单一权重集合 + 三级后验账本 + W-SPAC 内核 + RAC 配置；版本门槛 = 合法性审计（参数集+仿真副本+路线图 hash 前后一致）+ 确定性模式 + RAC 门全通过 + 全链零等价回退。

## 3. 形式化定义

### 定义 1（SCB-Sparse-Material-Stage-Obj：属性条件化主干）
主干 $\phi$ 共 $L=12$ 块，后 6 块 Q 投影注入稀疏适配器；微专家池 $M=12$，$r=4$（参数零增）。板内 Top-2 门控升级为**属性条件化**：
$$w_{\rm online}(o,\hat\theta_{\rm obj}; S^{(i^\ast)}) = \text{TopK}_2\big(\text{softmax}(W_g^{(S^{(i^\ast)})}[e_k;\bar\phi(o);\hat\theta_{\rm obj}])\big),\quad \Delta W = \sum_{j\in\text{supp}(w)} w_j B_jA_j$$
分层验证层 = 扰动轴 ω × 场景属性分位 × 阶段 s × **属性格 g**（≤36×3 层/任务，每层 ≥5 回合）；目标 = 分层加权均值 − 最差层惩罚。四轻头不变，上下文权重头为场景×阶段后验头（定义 6）。

### 定义 2（AFW+SRA：成功率对齐标注飞轮 —— 完全继承）
三源监督、反事实重加权 $\mathbb 1_{\rm crit}$、$w_t^{\rm cf}$、$\mathcal L_{\rm SRA}$ 同 SC2M-5 定义 2。

### 定义 3（OAP：物体属性在线探针）【核心新增】
**属性向量**：$\theta_{\rm obj} = (\tilde m, \tilde k, \tilde\mu, \tilde c, \tilde f) \in [0,1]^5$（质量/刚度/摩擦/阻尼/易碎度，按族内分位归一化）。
**视觉先验**：$p_0(\theta_{\rm obj}) = p(\theta_{\rm obj}\mid \text{family}(e_{\rm vis}))$，物体族原型库（10 族）由演示统计给出族内属性分布（Beta 混合）；Small-Shot：新物体 5 演示 → 族先验共轭更新。
**交互似然**（1kHz F/T + JOE 扰动估计）：
- 接触段（刚度/阻尼）：$p(F_t \mid k,c) \propto \exp\big(-\|F_t - k\Delta x_t - c\Delta\dot x_t\|^2 / 2\sigma_F^2\big)$；
- 持物段（质量）：$\hat\tau_{\rm ext} \approx m\, J^\top g_{\rm col}$，$p \propto \exp(-\|\hat\tau_{\rm ext} - m J^\top g_{\rm col}\|^2/2\sigma_\tau^2)$；
- 事件段（摩擦/易碎度）：滑动/近力阈值事件计数的弱信息泊松似然。
**粒子滤波**：$N_p=64$，系统噪声 $\mathcal N(0,\Sigma_{\rm sys})$，10Hz 更新（每 10 个关节 tick），每次 <0.05ms；系统辨识后验 $\hat\theta_{\rm obj} = \sum_n w^{(n)}\theta^{(n)}$。
**主动探测（AP）**：reach 末若 $H(\theta_{\rm obj}) > \theta_H$ 且阶段时间预算 ≥60ms，执行方向 $d^\ast = \arg\max_d \text{EIG}(d)$ 的力限幅（5N）轻触 50ms；$\text{EIG}(d) = H[p(\theta)] - \mathbb E_z H[p(\theta\mid z,d)]$，对 k 轴法向最敏感；易碎度先验高（$\tilde f > 0.7$）时禁用。

### 定义 4（PGS：参数化技能空间）【核心新增】
**控制参数映射**：$g_\psi(\theta_{\rm obj}) \to (K_p, K_d, v_{\max}, F_{\rm thresh}, v_{\rm ins})$；$g_\psi$ = 2 层 MLP（hidden 64，≈0.02M 参数）。
**离线蒸馏（零真实梯度）**：VSEC 仿真副本做属性网格扫描——$\theta \in \{3 \text{ 分位}\}^{\times 4}$ 关键维（k,m,μ,f）= 81 组合 × 20 噪声种子，每格以 CMA-ES（仿真内，≤60 代）优化任务模板轨迹的控制参数 → 81 个监督点 → 蒸馏 $g_\psi$（L2 损失）；在线以 E-Front 格点后验做**档位修正**：PGS 输出量化为 3 档，格点后验 UCB 选择档位偏移 δ_g ∈ {−1,0,+1}。
**合法性**：扫描与蒸馏均在仿真副本内，真实系统仅前向推理。

### 定义 5（E-Front-Stage-Obj：三级层次后验排行榜）【核心升级】
**隐变量**：$v^\ast_{k,i,s,g} \in \mathbb R^4$（SR/−Lat/−Eng/−Viol），格点 $g \in \{1..3\}\times\{1..3\}$（刚度×质量分位）。
**两级收缩先验**：
$$\tilde v_{k,i,s,g} = \lambda^{(1)} \hat v_{k,i,s,g} + (1-\lambda^{(1)})\big[\lambda^{(2)} \hat v_{\rm fam(k),i,s,g} + (1-\lambda^{(2)})\hat v_{\rm glob,i,s,g}\big]$$
$\lambda^{(1)} = \frac{n_{k,s,g}}{n_{k,s,g}+n_0}$，$\lambda^{(2)} = \frac{n_{\rm fam,s,g}}{n_{\rm fam,s,g}+n_0}$，$n_0=15$；Beta/Gauss 共轭同 SC2M-6 定义 3（κ=30/60）。
**回合归因**：$w_{e,s,g} = \frac{1}{T_e}\sum_t \gamma_t(s)\,\phi_g(\theta_{\rm obj}^{(t)})$，其中 $\phi_g$ 为属性后验对格点 g 的软指派（粒子落格频率）；更新 $a \leftarrow \gamma a + w_{e,s,g} y_e$ 等（γ=0.98，n_max=200）。
**锦标赛**：比较分数 $\sum_s \bar\gamma(s)\sum_g \hat\phi(g)\,\beta^\top \tilde v_{i,s,g}$；Thompson/UCB 双模式 + CBF 安全回退同 SC2M-6；**KPI 缺口调制**（RAC 提供）：$\theta_{\rm unc} \leftarrow \theta_{\rm unc}(1+\eta\kappa_{\rm axis})$，格点采样偏置 ∝ κ。
**复杂度**：回合末 O(S_k×9) 闭式更新；账本 32×8×5×9×4 ≈ 460KB。

### 定义 6（Scene-Ont-Stage-Obj：场景×阶段×物体族本体）【升级】
场景聚类（K_s=6）、阶段原型库（U_s≤5）、阶段后验头、迟滞（裕度 0.4/5 tick）同 SC2M-6 定义 4；**新增物体族原型库**：族 = 视觉嵌入+属性分布联合聚类（10 族），证据融合加入 OAP 属性后验熵（属性不确定时收缩阶段切换置信）；检索切片三键 (场景, 阶段, 物体族)。

### 定义 7（HTD-M：含底盘阶段的分层任务分解）【升级】
阶段空间 $U_s \le 6$：新增 **navigate**（基座行进）/ **align**（基座对准）阶段；阶段后验头（3 层因果 Transformer）输入扩展 $[\phi(o_{t-W+1..t}); \text{odo}_t; \text{imu}_t]$；转移先验含底盘阶段转移（navigate→align→manipulate 拓扑约束，非全连接）；E-Front 归因、材料板阶段路由、β/阈值收缩均在扩展阶段粒度维护。

### 定义 8（W-SPAC：全身多速率双层视界预测协调器）【核心新增】
**全身状态**：$\xi_{\rm wb} = (q, \dot q, p_b, v_b, \mathcal O_{\rm dyn})$，基座 $p_b,v_b \in \mathbb R^3$（全向）。
**长视界底盘滚动**（2Hz，GPU 批量 32 轨迹）：$\Delta t_b = 50$ms，$H_b = 8$ 步（400ms）；底盘模型 = 全向运动学 + 一阶惯性（时间常数 τ_b）+ 打滑噪声（由底盘环回传的打滑系数调制），单步 <5μs；输出底盘路径提案 $v_b(0{:}400{\rm ms})$。
**短视界臂滚动**（每策略 tick）：臂 $10\times\Delta t_a{=}1$ms + 底盘 $2\times\Delta t_b'{=}5$ms 交织（h=0,5 处各一基座步）；**底盘名义轨迹 = 长视界提案切片**（继承，不产生指令跳变）；臂步内基座牵连前馈 $\tau_{\rm cap} = -M(q)J_b^\top a_b(t)$（$a_b$ 由底盘规划/IMU 给出）。
**代价**：$J_{\rm wb} = \sum_h \big(w_c\,\text{collision} + w_p\,\text{progress} + w_e\,\|\delta u_h\|^2\big) + w_b\,\text{energy}_{\rm base} + w_w\,\text{centring} + w_s\,\|\Delta v_b\|^2$；centring = 臂末端到基座工作空间中心的偏移惩罚（避奇异）。
**输出**：$\{v_{b,\rm cmd}(0{:}400{\rm ms}),\ x_{\rm ref}[10],\ K_p[10],\ K_d[10]\}$；底盘指令下发给 50Hz 底盘环，臂参考按 1kHz 插值。
**全身 CBF 兜底**：$h_{\rm wb} = \min(h_{\rm arm}, h_{\rm base})$，$h_{\rm wb} < \epsilon_{\rm crit}$ 时臂切 CBF-QP + 底盘指令降为安全停车。
**硬超时**：短视界 >0.85ms 截断取当前最优；长视界超时则沿用上一提案。

### 定义 9（JIC-Null-WB：全身关节控制器）【升级】
控制律在 SC2M-6 定义 6 基础上加基座牵连前馈：
$$\tau_{\rm cmd} = J^\top\big(K_p(t)(x_{\rm ref}(t) - \hat x) + K_d(t)(-\dot{\hat x})\big) + g(q) - M(q)J_b^\top a_b + N^\top J^\top F_{\rm avoid} + N^\top K_{\rm posture}(q_{\rm rest}-q)$$
基座运动期（$\|v_b\| > v_{\rm th}$）：$K_d \leftarrow \lambda_v K_d$（λ_v=1.3 上浮）+ 参考降速系数 0.8。

### 定义 10（JOE-WB：全身融合观测器组）【升级】
(a) EKF 过程模型加基座加速度前馈：$\dot{\hat x} = \hat v_{\rm rel} + J_b v_b$，$Q$ 含基座振动项（IMU 方差）；(b) 动量观测器 M,C,g 由 VSEC-Obj（机器人+物体联合）热更新；(c) 扰动估计 $\hat\tau_{\rm ext}$ 服务 W-SPAC（碰撞先验 + 物体质量似然）与 h_wb；(d) 其余同 SC2M-6 定义 7。

### 定义 11（VSEC-Obj：虚实融合进化回路——辨识对象扩展）【升级】
**联合辨识**：$\theta = \theta_{\rm robot} \cup \theta_{\rm obj}^{\rm cur} = \{\mu_{\rm fric}, m_{\rm link}, \tau_{\rm delay}, \Sigma_q\} \cup \{m_{\rm obj}, k_{\rm obj}\}$；每回合末 L-BFGS-B（≤50 步暖启动）在仿真副本上联合优化，EMA 平滑 γ_θ=0.95，物理约束投影。
**四路同步**：(1) W-SPAC 仿真模型（机器人+物体参数）；(2) JOE-WB 观测器（Q,R,M,C,g）；(3) OAP 交互似然参数标定（σ_F, σ_τ）；(4) E-Front-Stage-Obj 反事实注入——**双轴反事实**：跨组合（未执行 j）+ **跨属性格点**（若物体属性为格点 g′ 会怎样，用格点代表属性回放），$N_{\rm cf}=20$，$\alpha_{\rm cf}=0.3$，sim-gap 门控同 SC2M-6。
**合法性**：纯仿真回放 + 统计记账；仿真副本参数 hash（含物体参数）纳入版本审计。

### 定义 12（RAC：路线图治理器）【核心新增】
**声明式 DAG**：$G = (V, E_{\rm dep}, E_{\rm fb}, \mathcal G_{\rm gates})$；节点 $v = (\text{id}, \text{impl}, \text{trl} \in \{\text{off}, \text{exp}, \text{default}\})$；门 $g = (\text{exp\_id}, \text{metric}, \text{op}, \text{threshold}, \text{evalset})$；回退边 $(v \to v', \text{cond})$。
**激活函数**：$a(v) = [\text{trl}(v){=}\text{default}] \vee [\text{trl}(v){=}\text{exp} \wedge \bigwedge_{g \in \text{gates}(v)} \text{pass}(g)] \wedge \bigwedge_{d \in \text{deps}(v)} a(d)$。
**编译期验证**（发布前）：DAG 无环 + 每个 exp 节点回退可达（无孤立实验态）+ 门评测集存在且可执行 + 黄金回归集通过。
**CI 防漂移**（每晚）：跑各门评测集 20% 子集重算 pass(g)，与声明不符 → 报警 + 自动降级到回退节点。
**KPI 缺口调度**：缺口向量 $\kappa_j = \max(0, \text{target}_j - \text{score}_j)/\text{target}_j$（各能力轴，最近评测自动估计）；调制 $\theta_{\rm unc} \leftarrow \theta_{\rm unc}(1+\eta\kappa)$、$c_{\rm opt} \leftarrow c_{\rm opt}(1+\eta'\kappa)$、属性格点探索偏置 $\propto \kappa_{\rm cross\_object}$、底盘提案探索 ∝ κ_mobile。
**运行期开销**：<1ms/回合（配置解释 + 激活向量刷新）。

### 定义 13（LAX+CBF 三环架构）
策略环（10Hz，≤100ms p99）：OAP 更新 + HTD-M 阶段后验 + E-Front-Stage-Obj 锦标赛 + W-SPAC 短视界滚动（10ms 预算内）+ 主干早退；底盘环（50Hz，独立线程）：执行 v_b_cmd + 里程计闭环 + 打滑检测（IMU vs 里程计残差 → 打滑系数回传）；关节环（1kHz，SCHED_FIFO）：JIC-Null-WB + 全身 CBF 兜底 + EKF/DOB 前馈；VSEC-Obj 辨识线程（回合级异步）。四缓冲双锁无阻塞共享（新增底盘指令缓冲、物体属性缓冲）。

### 定义 14（测试时适配 = 三级后验账本 + OAP 属性检索 + RAC 调度）
异常评分触发 → FAISS 七键检索（场景/阶段/避障/关节/语言/**属性 θ̂_obj**/**基座运动**）→ 门先验调整 + 板内权重微调 + 阈值收紧；回合末账本 O(S_k×9) 更新 + RAC 激活向量刷新 + KPI 缺口重估计（回合级）。评测全程无梯度更新、参数集+仿真副本+路线图配置不变 ⇒ 合法性安全。

### 定义 15（联合训练目标）
$$\mathcal L = \mathbb E[\cdot]_{\rm SC2M\text{-}6\ 定义\ 8\ 全项} + \lambda_{10}\,\mathcal L_{\rm oap} + \lambda_{11}\,\mathcal L_{\rm pgs}$$
$\mathcal L_{\rm oap}$ = 属性先验头 CE（族标签）+ 似然参数标定（演示 F-Δx 拟合）；$\mathcal L_{\rm pgs}$ = 蒸馏 L2（仿真扫描监督点）。参数增量：OAP 先验头 +0.15M + PGS +0.02M + 阶段头扩展 +0.02M ≈ +0.19M；训练 FLOPs +5%；RAC 零训练参数。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T2 飞轮冷启动 + 联合训练（同 SC2M-6 T1–T2，新增 l10*L_oap + l11*L_pgs）
#   物体族标签 = 视觉嵌入+属性分布联合聚类（10 族）；属性分位由演示统计

# T3 场景×阶段×属性格分层材料板搜索 + 排行榜构建（升级）
psi_all = cluster_scenarios(task_meta, K=6)                          # T3.0 场景本体
stage_protos = learn_stage_prototypes(demos, psi_all)                # T3.1 阶段原型
obj_fams = cluster_objects(demo_vis_emb, demo_attr, K=10)            # T3.2 物体族原型库
for k in 1..32:
    strata = build_strata(k, omega_axes, psi_quartiles, stages, obj_grids)  # ≤36×3 层
    candidates = bayesian_search_combinations(pool=12, K_max=4, n_iter=200,
        obj=lambda S: stratified_eval(S, k, val_set, strata),        # 分层均值-最差层
        constraints=[lat<=B_lat, diversity>=D_min, coverage>=C_min])
    save_board_pareto(candidates)                                    # 同 SC2M-6 T3

# T3.6 OAP 训练：视觉属性先验头（族→p0(θ_obj)）+ 交互似然标定（演示 F-Δx）
# T3.7 PGS 蒸馏：VSEC 仿真副本 81 格 × 20 种子扫描，CMA-ES 每格 ≤60 代 → 蒸馏 g_ψ
for theta_cell in grid(k:3, m:3, mu:3, f:3):
    for seed in 1..20:
        ctrl_star = cma_es_in_sim(sim_replica, theta_cell, task_template, maxgen=60)
    pgs_targets[theta_cell] = mean(ctrl_star)
g_psi.fit(grid_points, pgs_targets)                                  # L2 蒸馏
# T3.8 E-Front-Stage-Obj 账本初始化（两级收缩 + 元学习超参注入）
# T4 场景×阶段×格点收缩阈值校准 tau_{l,k,u,g}
# T5 经验库七键索引：E_r[scenario, stage, is_avoid, q_joint, language, theta_obj, base_motion]
# T6 VLA 条件微调：物体语言描述注入 OAP 先验头与阶段头
# T7 6 角色一致性初始化（C/D/T/M/Pl/Na Navigator）
# T8 W-SPAC 内核移植 + 多速率滚动数值验证（臂 1ms/底盘 5-50ms 稳定性测试）
# T9 RAC 路线图编译：roadmap.yaml → DAG 验证（无环/回退覆盖/门可执行）+ 黄金回归集
#    + UniBot-V3 版本审计：params_hash + sim_replica_hash(含物体参数) + roadmap_hash
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz + 底盘环 50Hz + VSEC-Obj 异步）

```python
# === 策略推理环 (10Hz) ===
def policy_tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)
    for o, k in batch:
        l = clip_text_encoder(get_language_description(k))
        o_tilde = concat(o, l)

        # 1. OAP 属性后验（视觉先验 + 交互似然，10Hz 粒子滤波）
        p0 = oap_visual_prior(o_tilde, obj_fams)                     # 族先验
        theta_obj = oap_particle_update(p0, FT_history, tau_ext_history)  # 64 粒子
        if posterior_entropy(theta_obj) > theta_H and stage_budget >= 60ms:
            probe_plan = ap_plan_eig(theta_obj)                       # EIG 轻触计划 → 关节环

        # 2. CBF 全身裕度（h_wb = min(h_arm, h_base)）
        h_wb, F_avoid = compute_whole_body_cbf(x_hat, base_state, obstacles)

        # 3. HTD-M 阶段后验（含 navigate/align，+OAP 熵证据融合）
        p_s, p_u = htd_m_head(o_tilde, odom, imu)
        p_u = bayes_fuse(p_u, joe_evidence, spac_coll_prob, oap_entropy)
        u_hat, s_hat = argmax_with_hysteresis(p_u, p_s)

        # 4. E-Front-Stage-Obj 属性格点锦标赛（KPI 缺口调制探索参数）
        kappa = rac_get_kpi_gap()                                     # 能力轴缺口
        theta_unc, c_opt, grid_bias = rac_modulate_exploration(kappa)
        gamma_bar, phi_g = sliding_window_avg(p_u, attr_posterior(theta_obj))
        i_star = tournament_stage_obj(ledger[k], beta, gamma_bar, phi_g,
                                      mode=thompson_or_ucb(theta_unc, c_opt),
                                      safety_fallback=h_wb < eps_eff)
        S_star, w_prior = material_board[k][i_star]

        # 5. PGS 控制参数 + 格点档位修正
        ctrl = g_psi(theta_obj); ctrl += grid_posterior_correction(ledger[k], phi_g)

        # 6. W-SPAC：长视界提案（2Hz 缓存）+ 短视界精滚动（每 tick）
        base_proposal = long_horizon_rollout(base_state, obstacles) if tick % 5 == 0 \
                        else cached_proposal                         # 400ms / 2Hz
        spac_ref = short_horizon_rollout(q, qd, base_proposal, obstacles,
                                         ctrl, timeout=0.85ms)       # 10ms / 每 tick

        # 7. 主干早退 → 共享缓冲（+属性/底盘/提案通道）
        h, lq = trunk(o_tilde, k, adapters=gated_mixture_in_board(...))
        shared_buffer.write(x_d, q_succ_L, beta, F_avoid, h_wb, theta_obj,
                            spac_ref, base_proposal, k, i_star, s_hat, u_hat, l)
        emit_chunk(x_d, H=4 if all_gates_pass else 1)

    # 8. 异常触发：七键检索（含属性/基座键）+ 微调
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r[s_hat, u_hat, fam(theta_obj)],
                          keys=(l, theta_obj, base_motion))
        w_prior[k] <- mix(w_prior[k], nn.w, eta=0.3)

    # 9. 回合末：账本 O(S_k×9) 更新（γ_t(s) × 属性软指派 w_g）+ RAC 刷新 + VSEC-Obj 触发
    for ep in finished_episodes:
        w_sg = stage_attr_weights(ep.gamma_seq, ep.attr_particles)    # [S_k, 9]
        ledger[k][i_star].update(ep.y, ep.z, ep.lat, ep.eng, w=w_sg, gamma=0.98)
    rac_refresh_activation_vector(); vsec_queue.put(finished_episodes)

# === 关节控制环 (1kHz, SCHED_FIFO) ===
def joint_control_loop():
    x_d, ..., theta_obj, spac_ref, base_prop, a_b_imu = shared.read_latest()
    q, qd, tau_meas, FT = robot.get_state()
    if vsec_params_ready(): sync_ekf_dob_wspac(vsec_get_latest())
    x_hat, xd_hat = ekf_wb_step(x_hat, P, q, qd, a_b_imu)             # 基座前馈过程模型
    tau_ext = dob_step(...)                                            # 服务 OAP 似然 + h_wb
    if probe_plan and probe_due(probe_plan):                          # AP 力限幅轻触
        tau_cmd = impedance_probe(probe_plan, F_limit=5N)
    elif h_wb < eps_crit:                                             # 全身 CBF 兜底
        tau_cmd = solve_cbf_qp(...); base_emergency_stop()
    else:
        h_idx = min(substep, 9)
        tau_cmd = jic_null_wb(x_ref=spac_ref.x_ref[h_idx], Kp=spac_ref.Kp[h_idx],
                              Kd=spac_ref.Kd[h_idx], tau_cap=-M(q) @ Jb.T @ a_b_imu,
                              F_avoid, base_moving_speedup())
    robot.send_torque(tau_cmd); precise_sleep(1ms)

# === 底盘控制环 (50Hz, 独立线程) ===
def base_control_loop():
    v_b_cmd, proposal = base_buffer.read_latest()
    slip = detect_slip(imu_acc, odom_vel)                             # IMU vs 里程计残差
    v_exec = base_mpc_track(v_b_cmd, slip)                            # 内置里程计闭环
    base_buffer.publish_state(v_exec, slip)                           # 回传 W-SPAC/OAP
    precise_sleep(20ms)

# === VSEC-Obj 辨识线程 (异步, 回合级) ===
def vsec_obj_worker():
    ep = vsec_queue.get()
    traj_real = extract_window(ep, W_id=50)
    theta_opt = lbfgs_b(loss=lambda th: sim_replay_loss(traj_real, th),
                        x0=latest_theta, bounds=physical_bounds, max_iter=50)
    theta_s = project_physical(0.95 * latest_theta + 0.05 * theta_opt)
    if sim_gap(traj_real, theta_s) < theta_sim_gap:                   # 双轴反事实
        cf = gen_counterfactuals(theta_s, combos=unexecuted, grids=neighbor_grids, N_cf=20)
        efront_inject(ledger, cf, alpha_cf=0.3)
    vsec_publish_params(theta_s)                                      # 四路原子同步
```

### RAC 配置（roadmap.yaml 节选）
```yaml
version: UniBot-V3
nodes:
  - {id: trunk,     impl: SCB-Sparse-Material-Stage-Obj, trl: default}
  - {id: oap_pgs,   impl: OAP+PGS,   trl: experimental, gates: [E23, E24], fallback: obj_template_lookup}
  - {id: wspac,     impl: W-SPAC,    trl: experimental, gates: [E25, E21], fallback: [spac_arm_v2, stop_then_manip]}
  - {id: rac_gov,   impl: RAC,       trl: default}
gates:
  E23: {metric: attr_est_err,       op: <, threshold: 0.15, evalset: ood_objects}
  E25: {metric: mobile_coll_rate,   op: <, threshold: 0.01, evalset: dynamic_reloc}
explorer:
  kpi_gap: {cross_object: auto, mobile: auto, robustness: auto}     # 最近评测估计
  modulate: {theta_unc: 1+eta*kappa, grid_bias: kappa.cross_object}
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | trunk P + ≈1.14M（+0.19M：OAP 先验头 0.15M + PGS 0.02M + 阶段头扩展 0.02M）；OAP/RAC/VSEC-Obj 零参数；W-SPAC 内核 ≈6MB | 单实例服务 32 任务；账本 460KB；RAC 配置 <10KB |
| 训练 FLOPs/epoch | +5%（属性先验头 + PGS 蒸馏在离线仿真完成） | PGS 扫描 81×20 仿真回合 ≈ 2 GPU·h（一次性） |
| 离线搜索 | 32 任务 × 200 迭代 × (36×3) 层评估 ≈ 60 GPU·h | 属性格层使成本 ×1.33；可并行 |
| 推理-策略环（正常） | OAP 0.05ms + HTD-M 0.1ms + 锦标赛 0.06ms + PGS 0.01ms + **短视界滚动 0.5-0.9ms（摊入 10ms 预算）** + 长视界 0.15ms/5tick | p99 100ms 预算不变 |
| 推理-关节环（1kHz） | EKF-WB/DOB 0.04ms + JIC-WB 0.3ms + **AP probe（条件触发 0.2ms）** | 比无 AP 版 +4% 尾延迟；probe 条件触发 |
| 底盘环（50Hz） | 打滑检测 + MPC 跟踪 <1ms/周期 | 独立线程不挤占关节环 |
| VSEC-Obj 辨识 | 回合级异步，联合参数 20 维 L-BFGS-B ≈ 250ms/回合（CPU） | 不阻塞推理 |
| RAC | 解释器 <1ms/回合；CI 4 GPU·h/夜（共享算力） | 零实时负担 |
| 标注人力 | 继承 ≤10% 主动标注；物体族标签由演示自动聚类 | 无新增人力 |
| 仿真副本 | 显存 +60MB（全身内核 + 物体参数缓冲） | 24GB GPU 仍充足 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1-12（SC2M-6 全部命题）**：同 SC2M-6 产物区第 6 节，实测门 E1'-E21' 继承。
- **命题 13（OAP 后验收敛）**：若 (k,m) 在交互似然下可辨识且探测/操作提供持久激励，则粒子滤波后验收敛到真值邻域，误差 $O(\sigma/\sqrt{N_p T})$；AP 的 EIG 探测使目标轴后验方差单调不增、每 probe 期望减 ≥40%（k 轴）。实测门：E23' 属性估计相对误差 <15%、交互 <10 步收敛。
- **命题 14（PGS 泛化界）**：若 $g_\psi$ 在属性空间 Lipschitz（常数 $L_g$）且属性估计误差 $\|\hat\theta-\theta^\ast\| \le \epsilon$，则控制参数误差 $\le L_g\epsilon$；任务 SR 损失 $\le C L_g \epsilon$，且 E-Front 格点后验档位修正提供离散兜底（UCB 下界保证不劣于最优档位 − 探索项）。实测门：E24' 跨物体 SR 相比物体模板查表 +≥5pp。
- **命题 15（W-SPAC 多速率误差界与安全性）**：基座轨迹 Lipschitz 常数 $L_\xi$ 下，底盘子采样滚动误差 $O(L_\xi \Delta_t^2)$；长/短视界提案继承消除指令跳变（连续性）；牵连前馈补偿基座加速度一阶项；全身 CBF $h_{\rm wb}=\min(h_{\rm arm},h_{\rm base})$ 保持安全不变集。实测门：E25' 动态重定位碰撞率 ≤1%、完成率 ≥92%（vs stop-then-manipulate +12pp）。
- **命题 16（RAC 治理不变量）**：激活函数对门通过集单调（门只增不减时版本只升不降）；编译期验证保证回退图无环且 exp 节点回退可达 → 任意门失败时系统降级到已验证配置、行为可复现；CI 一致性检查保证声明-实测漂移可检测。实测门：E26' 回退自动触发正确率 ≥99%、声明-实测一致性 100%。
- **命题 17（反事实双轴无偏性）**：仿真无偏时跨组合+跨格点伪计数等价于增加 $\alpha_{\rm cf}N_{\rm cf}$ 个观测（均值不偏、方差按有效样本缩放）；有偏时 sim-gap 门控 + 方差膨胀自动防护。实测门：E27'。

## 7. 实验设计（E0'–E28'，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 完整消融（OAP-PGS/W-SPAC/RAC/HTD/SPAC/VSEC/VLA/小样本/角色） | 单独贡献 | 各组件单独开启均有正增益 |
| E1'–E21' | SC2M-6 继承门（飞轮/并发/材料板/避障闭环/SRA/合法性/阶段归因/SPAC 避障/VSEC 辨识/反事实/全链鲁棒） | 同 SC2M-6 | 各门继承 |
| E22' | 跨物体泛化（训练族 → 未见实例/未见族） | 未见物体 SR 退化 | 未见实例 ≤3pp、未见族 ≤6pp |
| E23' | **OAP 属性估计** | (k,m,μ) 估计误差、收敛步数、probe 收益 | 误差 <15%、<10 步收敛、k 轴方差 ↓≥40%/probe |
| E24' | **PGS 参数化 vs 物体模板查表** | 跨物体 SR/接触力峰值/Effort | SR +≥5pp、接触力峰值 ↓≥15% |
| E25' | **W-SPAC 全身协调 vs stop-then-manipulate** | 动态重定位碰撞率/完成率/重定位耗时 | 碰撞 ≤1%、完成率 ≥92%、耗时 ↓≥40% |
| E26' | **RAC 治理** | 声明-实测一致性、回退触发正确率、审计耗时 | 一致性 100%、正确率 ≥99%、审计 4h→10min |
| E27' | **探索预算调度 + 双轴反事实** | 缺口轴收敛速度、跨格点反事实纠偏 | 短板轴纠偏速度 ↑≥30%、无反事实污染 |
| E28' | 全链鲁棒扫描（移动+跨物体+±20% 参数误差+动态障碍+语言 OOD） | SR 退化/安全/实时性 | SR 降 ≤3pp、零丢帧、无安全事故、W-SPAC 超时率 ≤0.5% |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T21 | R-T1–R-T21 | 同 SC2M-6 | 继承缓解；R-T21 另得属性格点两级收缩 | 继承回退链 |
| R-T22 | **新** | 属性格点信用稀释（11.5k 后验格长尾稀缺）→ 错误档位选择 | 两级收缩(n₀=15) + EIG 主动探测 + KPI 缺口探索倾斜 + PGS 连续插值兜底 | 冻结属性维度，退回 E-Front-Stage（SC2M-6） |
| R-T23 | R-T18 放大 | W-SPAC 实时性恶化：状态+3 维、双层视界、计算量 +40-60% → 尾延迟超时 | 底盘模型极简(<5μs/步) + 长视界 2Hz 摊薄 + 固定采样 32 + 硬超时 0.85ms | 臂退回 SPAC + 底盘退回 stop-then-manipulate（SC2M-6） |
| R-T24 | **新** | 基座-臂耦合建模误差（打滑/振动非参数化）→ 牵连前馈失准 → 高置信错误参考 | IMU 实测前馈（非纯模型）+ 打滑在线检测修正 + 基座运动期 K_d 上浮降速 | 基座运动期停稳操作 |
| R-T25 | **新** | RAC 配置错误/门漂移 → 错误激活、该降不降 | 编译期验证器（无环+回退覆盖+门可执行）+ CI 夜间一致性检查 + 黄金回归集 | 冻结上一版本激活向量 a(t_{V2}) |
| R-T26 | **新** | 主动探测开销与安全：probe 占时预算、力限幅失效伤易碎物体 | EIG 门控（熵低跳过）+ 探测-执行融合 + 力限幅 5N + 易碎先验高禁用 | 纯被动估计 |

## 9. 本轮最大风险

**一句话**：W-SPAC 将底盘纳入预测域后，**多速率刚性耦合（臂 1ms / 底盘 5-50ms）的数值稳定性与 R-T18 尾延迟放大效应（R-T23）**——底盘慢动态要求 ≥300ms 预测视界（臂的 6 倍），状态维度与计算量再增 40-60%，且基座打滑/振动等未建模动力学使牵连前馈失准，产生高置信度的错误全身参考：错误底盘指令会主动制造碰撞（比被动 CBF 的保守更危险），而该失效模式在确定性仿真调度下几乎不可复现，唯一防线是双层视界解耦 + IMU 实测前馈 + 硬超时退回 stop-then-manipulate，但频繁退回将使 F24 的 12pp 动态子任务收益归零。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r3 · 第 2 轮

**本轮随机灵感词**：跨物体泛化、移动底盘、技术路线图
**上一轮基础**：SC2M-6（TEMPO-SCOPE+ / UniBot-V2）——HTD 分层任务分解器、SPAC 仿真引导预测性避障控制器、VSEC 虚实融合持续进化回路；SC2M-5 的 E-Front 阶段条件排行榜、Scene-Ont 场景本体、JOE 观测器组、VLA 语言条件化、Small-Shot 元学习、Role Consistency（5 角色）、底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干全部继承。本轮**不推倒重来**：在 UniBot-V2 闭环骨架上做三件事：把**物体盲的阶段级后验升级为物体属性格点后验 + 参数化技能空间（OAP+PGS，跨物体泛化）**，把**半身 SPAC 升级为底盘-臂全身多速率预测协调（W-SPAC+HTD-M，移动底盘）**，把**手工维护的版本/回退/审计升级为声明式路线图治理器（RAC，技术路线图）**；三者打包为统一单模型系统的版本化发布 **UniBot-V3**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| UniBot-V2 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| E-Front-Stage 账本按「任务×组合×阶段」索引，物体是隐变量：同任务不同物体（刚性销 vs 柔性线缆）最优阻抗差 100×，物体差异沉淀为账本不可约方差；VSEC 只辨识机器人自身参数 | R-T21：阶段条件组合爆炸、长尾样本稀缺；R-T20：反事实偏差 | 「跨物体泛化」：**OAP 物体属性在线探针 + PGS 参数化技能空间**——θ_obj=(m,k,μ,c,f) 作隐变量，视觉先验+交互似然（F-Δx 刚度/阻尼残差、持物重力矩残差）粒子滤波在线后验；控制参数由 g_ψ(θ_obj) 连续生成；账本升维到**属性格点**（k×m 各 3 分位=9 格）而非物体实例，同格跨物体共享统计 + 两级层次收缩（格点→物体族→全局）防信用稀释 |
| SPAC 预测域仅 9-DoF 臂，底盘「到位即停」：基座运动使雅可比工作点时变、振动污染 EKF，臂端预测与执行脱节；动态重定位任务无解 | R-T18：SPAC 仿真时延抖动（本轮放大，见 R-T23） | 「移动底盘」：**W-SPAC 全身多速率预测协调**——长视界 400ms 粗粒度底盘滚动（2Hz，出底盘路径提案）+ 短视界 10ms 精细臂滚动（每 tick，继承提案为名义轨迹）；基座加速度以牵连惯性力前馈进臂仿真与 EKF；HTD-M 阶段空间加 navigate/align；全身 CBF 裕度 h_wb=min(h_arm,h_base) 兜底 |
| V2 组件 12+、21 条风险、6 条新回退链，激活/回退/审计靠人肉；每轮迭代组件增量使组合状态空间指数增长，路线图漂移只是时间问题 | 上轮 F25 前未显式处理（版本审计仅 hash 一致性） | 「技术路线图」：**RAC 路线图治理器**——声明式 DAG（节点=组件×成熟度 TRL∈{off,exp,default}，门=实验 ID+阈值+评测集，回退边）；运行期解释器产出激活向量 a(t)；CI 夜间跑消融子集核查声明-实测一致；**探索预算按版本 KPI 缺口向量调制 E-Front 探索参数**（路线图从静态文档变为在线调度信号） |

一句话：UniBot-V2 回答「阶段级信用分配、仿真预测避障、虚实参数进化」，SC2M-7 回答「属性空间的跨物体信用共享、全身多速率预测协调、治理即算法的路线图调度」。

## 1. 赛事核实增量 v7（2026-12-07，继承 F1–F22）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F23 | 任务集含**跨物体属性变化**：同任务不同物体实例（10+ 物体族 × 40 实例），属性（质量/刚度/摩擦/易碎度）连续变化；官方提供 CAD 与属性先验元数据，但测试物体有 ±20% 未标注属性漂移 | OAP 属性空间索引的结构依据；账本按属性格点而非物体实例共享统计；PGS 连续插值的必要性 |
| F24 | 场地扩大至 6m×6m，新增**远距搬运/动态重定位**子任务；机器人配全向移动底盘；官方 baseline 移动操作为 stop-then-manipulate，动态子任务 SR 低 12pp | W-SPAC 全身协调的必要性；「先停后操」的 12pp 差距即全身协调的收益上界估计 |
| F25 | 评审要求提交**技术路线图文档**并核查「版本-能力-评测门」一致性；组件回退混乱、路线图与实测不一致是常见失分项 | RAC 的合规性依据：声明式 DAG + CI 一致性检查直接对齐评审口径 |
| F26 | 腕部 6 轴 F/T 传感器 1kHz 采样；演示数据含物体交互力-位移曲线（10+ 族 × 40 实例） | OAP 交互似然模型的训练/标定数据基础；VSEC-Obj 可辨识物体参数（刚度/质量） |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1'''''' 阶段级后验的物体盲性** | B1'''''、F23 | Ledger[k][i][s] 将不同物体的回合混入同一格：刚性销的 SR 高估对柔性线缆是系统性偏差；物体差异成为后验不可约方差，探索在错误粒度收敛 |
| **B2'''''' 避障与协调的半身性** | B2'''''、F24 | SPAC 预测域不含基座：底盘机动时臂端参考轨迹基于过期工作点；stop-then-manipulate 浪费时间预算（每重定位 ~8s）且动态子任务裕度不足 |
| **B3'''''' 系统治理的手工性** | R-T18/版本审计、F25 | 激活/回退/审计人工维护：声明-实测漂移不可检测；探索预算均匀撒在各能力轴，与「当前版本应补的短板」脱节 |
| **B4'''''（延续）样本稀缺 + 属性连续空间信用稀释** | B4'''' | 32 任务 × 8 组合 × 5 阶段 × 9 格点 ≈ 11.5k 后验格（V2 的 9×），长尾格点更稀缺；须两级收缩 + 属性空间主动探测 + 探索预算倾斜 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「跨物体泛化」→ OAP + PGS（物体属性探针 + 参数化技能空间）
**直觉**：泛化的正确索引是属性不是身份。θ_obj = (m, k, μ, c, f) 归一化到 [0,1]^5；视觉给先验 p₀(θ_obj)（物体族属性分布，Small-Shot 元学习：新物体 5 演示即共轭更新族先验），交互给似然——接触段 F-Δx 曲线残差估 (k,c)：p(F|k,c) ∝ exp(−‖F_t − k̂Δx − ĉΔẋ‖²/2σ_F²)；持物段关节力矩残差估 m：τ̂_ext ≈ m·J^T g_col；滑动/近阈值事件弱信息估 (μ,f)。粒子滤波（N_p=64，10Hz）维护后验；主动探测（AP）：reach 末若后验熵 H(θ_obj) > θ_H 且时间预算允许，执行 1 次 EIG 最大方向的力限幅轻触（50ms），k 后验方差 ↓≥40%。控制参数不查表：g_ψ(θ_obj) → (K_p, K_d, v_max, F_thresh, v_ins)，由 VSEC 仿真副本属性网格扫描（81 组合 × 20 种子）离线蒸馏（零真实梯度）；账本 Ledger[k][i][s][g]（g = k×m 格点 9 格）两级收缩，同格跨物体共享统计。
**雏形**：粒子集 {θ^(n), w^(n)}；权重更新 ∏似然；EIG(d) = H[p(θ)] − E_z H[p(θ|z,d)]；账本收缩 λ_g = n_{k,s,g}/(n_{k,s,g}+n_0)，n_0=15，两级（格点→族→全局）。

### 灵感 2「移动底盘」→ W-SPAC + HTD-M + 基座前馈（全身多速率预测协调）
**直觉**：底盘慢动态（τ~100ms）与臂快动态（1ms）刚性同环既数值不稳又浪费算力。**多速率双层视界**：(a) 长视界 400ms、Δt_b=50ms、8 步粗粒度底盘滚动（2Hz，运动学+一阶惯性+打滑噪声，单步 <5μs），输出底盘路径提案 v_b(0:400ms)；(b) 短视界 10ms、臂 10×1ms + 底盘 2×5ms 交织滚动（每策略 tick），**继承长视界提案为底盘名义轨迹**（不产生指令跳变）。基座-臂耦合：臂步内基座加速度 a_b 作牵连广义力前馈 τ_cap = −M(q)J_b^T a_b 进入臂仿真与 EKF 过程模型（IMU 测量）。代价加底盘能耗 + workspace-centring（臂保持工作空间中心避奇异）+ 基座平滑。输出 {v_b_cmd, x_ref[10], K_p[10], K_d[10]}。HTD-M 阶段空间 U_s ≤ 6（加 navigate/align），阶段头输入加里程计+IMU。全身安全：h_wb = min(h_arm, h_base)。
**雏形**：ξ_wb = (q, q̇, p_b, v_b, O_dyn)；多速率滚动算子 Ξ(ξ, Δt_a×10, Δt_b×2 | 提案)；J_wb = Σ w_c·collision + w_p·progress + w_e·effort + w_b·energy_base + w_w·centring + w_s·smooth。

### 灵感 3「技术路线图」→ RAC 路线图治理器（治理即算法）
**直觉**：复杂系统的治理本身必须算法化，否则声明-实测漂移不可检测。路线图 = 声明式 DAG：G = (V, E_dep, E_fb, 𝒢_gates)；节点 v = (组件, 实现, 成熟度 TRL ∈ {off, exp, default})；门 g = (实验 ID, 指标, 阈值, 评测集)；回退边 (v→v′, 条件)。激活函数 a(v) = [trl=default] ∨ [trl=exp ∧ ∧_{g} pass(g)] ∧ ∧_{deps} a(d)，编译期验证无环 + 每个 exp 节点回退可达。CI 夜间跑门评测集子集，重算 pass(g)，与声明不符 → 报警 + 自动降级（防漂移）。**探索预算调度**：KPI 缺口向量 κ ∈ R^K（各能力轴当前分 vs 路线图目标分，由最近评测自动估计）调制 E-Front 探索参数 θ_unc ← θ_unc(1+ηκ)、c_opt、属性格点采样偏置 ∝ κ_cross_object——短板轴获得更多探索。
**雏形**：激活向量 a(t) ∈ {0,1}^{|V|}；缺口调制算子 Φ_κ(θ_unc, c_opt, b_grid)。

## 4. 统一命题（SC2M-7 / COMPASS / UniBot-V3）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{六头+JIC+观测器六角色} \xrightarrow{\ \text{HTD+SPAC+VSEC (V2)} \ +\ \text{OAP+PGS 跨物体} \cdot\ \text{W-SPAC 全身移动} \cdot\ \text{RAC 路线图治理}\ } \text{跨物体·可移动·路线图化治理的双环闭环}}$$

四句话：主干共享 + 材料板稀疏路由 + 飞轮监督（不变，检索升级为**七键**含属性/基座键）；**排行榜升级为任务×阶段×属性格点三级层次后验**（跨物体泛化·路由层），**避障升级为底盘-臂全身多速率双层视界预测**（移动底盘·控制层），**系统新增声明式路线图治理：DAG 激活 + CI 防漂移 + KPI 缺口驱动探索调度**（技术路线图·治理层）；VSEC 辨识对象扩展至被操作物体（物体参数进仿真副本，反事实可跨组合+跨格点）；整体以 **UniBot-V3** 版本化交付（统一单模型 + 版本门槛 = 合法性审计 + RAC 门全通过 + 仿真副本/路线图 hash 一致）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-12' OAP-PGS 物体属性探针 + 参数化技能空间 | B1''''''、F23、F26 | 视觉先验头 + 交互似然（F-Δx 残差 + 重力矩残差）粒子滤波（64 粒子 10Hz）→ θ̂_obj；EIG 门控主动探测（力限幅轻触 50ms）；PGS = 2 层 MLP 蒸馏自 VSEC 仿真副本 81 格扫描，输出 (K_p,K_d,v_max,F_thresh,v_ins) + 格点后验档位修正 | 0.5 人周 + 1 GPU·1 天（扫描 2 GPU·h + 先验头训练） |
| P-13' W-SPAC 全身多速率预测协调器 | B2''''''、F24 | 长/短双层视界滚动（400ms 底盘提案 2Hz + 10ms 臂精滚动每 tick），基座牵连前馈，代价加能耗/centring/平滑；输出 {v_b_cmd, x_ref, K_p, K_d}；h_wb 兜底 | 0.6 人周 + 1 GPU·1 天（多速率内核 + 底盘模型移植） |
| P-14' RAC 路线图治理器 | B3''''''、F25 | roadmap.yaml 声明 DAG（TRL/门/回退），编译期验证（无环+回退覆盖+门可执行），运行期解释器 <1ms/回合产出激活向量，CI 夜间消融子集核查声明-实测，KPI 缺口向量调制 E-Front 探索参数 | 0.4 人周 + 0 GPU（CI 检查 4 GPU·h/夜，可与其他任务共享） |
| P-07'' E-Front-Stage-Obj 三级层次后验排行榜 | B1''''''、B4''''' | Ledger[k][i][s][g]（32×8×5×9×4 ≈ 460KB）；回合更新按 γ_t(s) × 属性格点软指派 w_g 加权；两级收缩（格点 n₀=15 → 物体族 → 全局）；锦标赛比较 = Σ_s Σ_g γ̄(s)ĝ(g)β^Tv；KPI 缺口调制探索参数 | 0.3 人周 + 0 GPU |
| P-04'''' SCB-Sparse-Material-Stage-Obj 主干 | B1'''''' | 板内 Top-2 路由不变；门控输入拼接 θ̂_obj（跨物体条件化）；分层验证层 = 扰动轴 × 场景分位 × 阶段 × 属性格（≤36×3 层） | 0.2 人周 + 1 GPU·0.5 天 |
| P-09'' Scene-Ont-Stage-Obj 本体 | B1'''''' | 场景×阶段原型继承；**新增物体族原型库**（10 族，视觉+属性嵌入）；检索七键（场景/阶段/避障/关节/语言/属性 θ̂_obj/基座运动） | 0.2 人周 + 0 GPU |
| P-10'' JOE-WB 观测器组 | B2''''''、B3'''''' | EKF 过程模型加基座加速度前馈（IMU）；Q,R,M,C,g 由 VSEC-Obj 辨识（机器人+物体联合）热更新；扰动估计服务 W-SPAC（碰撞先验）与 h_wb | 0.2 人周 + 0 GPU |
| P-11' VSEC-Obj 虚实融合进化回路（扩展） | B3''''''、F23 | 辨识对象扩展：机器人参数 (μ_fric, m_link, τ_delay, Σ_q) + **当前交互物体参数 (m_obj, k_obj)** 联合辨识；三路同步 + 反事实扩展（跨组合 + **跨属性格点**「若换物体/换组合」双轴反事实） | 0.3 人周 + 0.5 GPU·天 |
| P-08'' JIC-Null-WB 关节控制器 | B2'''''' | 继承 JIC-Null-SPAC；**新增基座牵连力前馈项** τ_cap = −M(q)J_b^T a_b；基座运动期 K_d 上浮 + 降速系数 | 0.15 人周 + 0 GPU |
| P-15' 底盘控制环（50Hz） | B2'''''' | 执行 W-SPAC 提案 v_b_cmd + 里程计闭环 + 打滑检测（IMU vs 里程计残差 → 打滑系数回传 W-SPAC/OAP） | 0.2 人周 + 0 GPU |

**零等价回退链**（延长 UniBot-V2）：OAP 后验发散/格点长尾 → 冻结属性维度，退回 E-Front-Stage（SC2M-6）；PGS 失效 → 退回物体模板查表；W-SPAC 超时/数值不稳 → 臂退回 SPAC + 底盘退回 stop-then-manipulate（SC2M-6）；基座前馈失效 → 基座运动期降速 + 停稳操作；RAC 配置错误 → 冻结上一版本激活向量 a(t_{V2})；VSEC-Obj 物体辨识失败 → 仅辨识机器人参数（SC2M-6）。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T21 | R-T1–R-T21 | 同 SC2M-6 | 继承缓解；R-T21 另得属性格点两级收缩 + 探索预算倾斜加强 | 继承回退链 |
| R-T22 | **新** | **属性格点信用稀释**：11.5k 后验格长尾格样本极稀缺 → 后验噪声大 → 错误档位选择 | 两级层次收缩（格点→族→全局，n₀=15）；EIG 主动探测补充信息；KPI 缺口探索倾斜；格点间参数由 PGS 连续插值兜底 | 冻结属性维度，退回任务级 E-Front-Stage（SC2M-6） |
| R-T23 | R-T18 放大 | **W-SPAC 实时性恶化**：状态 +3 维、双层视界、计算量 +40-60%，尾延迟超时概率上升 | 底盘模型极简（运动学+惯性 <5μs/步）+ 长视界 2Hz 摊薄 + 固定采样数 32 + 硬超时 0.85ms 截断 | 臂退回 SPAC + 底盘退回 stop-then-manipulate（SC2M-6） |
| R-T24 | **新** | **基座-臂耦合建模误差**：打滑/振动非参数化 → 牵连前馈失准 → 末端精度下降、SPAC 参考带偏 | IMU 实测前馈（非纯模型）+ 打滑检测在线修正 + 基座运动期 K_d 上浮降速 | 基座运动期停稳操作（stop-then-manipulate） |
| R-T25 | **新** | **RAC 配置错误/门漂移**：DAG 声明 bug、门阈值与实测漂移 → 错误激活/该降不降 | 编译期验证器（无环+回退覆盖+门可执行）+ CI 夜间一致性检查 + 黄金回归集 | 冻结上一版本激活向量 a(t_{V2}) |
| R-T26 | **新** | **主动探测开销与安全**：probe 占用任务时间预算、力限幅失效损伤易碎物体 | EIG 门控（后验熵低则跳过）+ 探测-执行融合（前几步操作即被动探测）+ 力限幅 5N + 易碎度先验高时禁用 | 纯被动估计（视觉先验+自然交互） |

## 7. 本轮最大风险

**一句话**：W-SPAC 将底盘纳入预测域后，**多速率刚性耦合（臂 1ms / 底盘 5-50ms）的数值稳定性与 R-T18 尾延迟放大效应（R-T23）**——底盘慢动态要求 ≥300ms 预测视界（臂的 6 倍），状态维度与计算量再增 40-60%，且基座打滑/振动等未建模动力学使牵连前馈失准，产生**高置信度的错误全身参考**：错误底盘指令会主动制造碰撞（比被动 CBF 的保守更危险），而该失效模式在确定性仿真调度下几乎不可复现，唯一防线是双层视界解耦 + IMU 实测前馈 + 硬超时退回 stop-then-manipulate，但频繁退回将使 F24 的 12pp 动态子任务收益归零。
<!-- IDEA:END -->
