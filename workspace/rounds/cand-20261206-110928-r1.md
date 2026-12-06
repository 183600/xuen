<!-- IDEA:START -->
# UB-V1-RL1 参赛创新研究（灵感循环 · 指标体系 / 角色一致性 / 强化学习）· session r1 · 第 1 轮

**本轮随机灵感词**：指标体系、角色一致性、强化学习
**上一轮基础**：无（新循环第 1 轮，SC2M-0 为基线）

## 0. 赛事核实 v1（2026-12-06 检索）

| # | 本轮新增/修正事实 | 来源 |
|---|---|---|
| F1 | **赛制核心框架**：Unitree UniBot-WC（2026-12 赛季）采用 32 任务 × 10 运行次 / 任务 × 180s 计时，实时 10Hz 控制 + 多端口并发访问协议（官方指南：run_server.py <N>）；**步级部分计分机制已公开**：轨迹片段回放可用拿底分，实证 0.8M 无视觉策略靠此拿步级底分；**泛化轴明文**：任务描述列出「perturbs object poses and removes objects」为官方泛化基准 | 赛制说明书 §2.1–§4 |
| F2 | **VLA 推理时延表征**：Analysis of Multi-Client Inference Techniques for VLA Models（arXiv 2611.26944，2026-11-20）——首次系统量化 batching/co-execution 在 latency/throughput/power utilization 四维权衡，指出 VLA serving 在推理间隙硬件闲置、推理中利用率不足 | arXiv |
| F3 | **持续学习评测时形态**：PONIX（pseudo-task-free continual adaptation of VLA，2026-12-01）、SPARE（stage-anchored primitive absorption for lifelong VLAs，2026-11-29）等均为训练时终身学习；**评测时（test-time）运行内适应空白**，且参数更新合法性未明 | arXiv |
| F4 | **故障诊断标准**：Energy-Based Fault Detection and Isolation（FDI）Framework（2026-10-24）提出检测→隔离→诊断三段结构；SC2M-7 仅有检测阶段 | arXiv |
| F5 | **强化学习在机器人诊断中的应用**：MoE RL for Fault-Tolerant Locomotion（2026-06-24）展示 RL 在故障恢复中的策略学习能力 | arXiv |

（无动态假设缺口：初始阶段以公开赛制为基准）

## 1. 价值锚：指标体系的三维解释学

**指标体系 ≠ 简单计数**：F1/F2 表明成功率、时延、资源利用率是**相互约束的三维体**。轻量方案（0.8M）因参数小天然并发友好，可信；重量级方案（6.3B）推理时延高，N 路并发下显存挤压导致 **评测时的「执行抖动」→ 步级分损失**。这不是 engineering trade-off，而是 **形式化约束**：并发不是「可能的加分项」，而是「协议的显式要求」。

## 2. 痛点分析 → 三大根本瓶颈

| 瓶颈 | 根源 | 直觉 |
|---|---|---|
| **B1：指标失真** | 步级部分计分、并发协议、泛化轴明文化 | 当前指标（成功率/预算）掩盖并发时延对 step-score 的隐性约束 |
| **B2：角色不整合** | 检测/诊断/演化各自为政，缺少「角色」视角 | UAD 检测是「指挥官」，FDX 应该是「医生」，OAL 应该是「老师」——但三者无统一角色说明书 |
| **B3：演化边界缺失** | 持续学习全是训练时，运行时无适应机制 | 0.8M 靠轨迹回放拿底分；6.3B 无法运行时适应——都是演化的「死亡」 |

## 3. 灵感词交叉分析

### 灵感 1：指标体系 → 指标一致性约束（ICA 层）

**直觉**：指标不是独立度量，而是**角色之间的约束语言**。指挥官（UAD 检测）说「故障了」，医生（FDX 归因）说「是夹爪空闭合」，老师（OAL 适应）说「下次换条策略」。这三者的约束语言必须统一：**同一个事件，指挥官的「告警分值」、医生的「归因置信」、老师的「经验标签」必须在同一量纲下可比**。

**形式化**：定义指标空间 $\mathcal I = (I_{\rm det}, I_{\rm diag}, I_{\rm adapt})$，其中：
- $I_{\rm det} \in [0,1]$：检测分值（UAD 当前 τ_α）
- $I_{\rm diag} \in [0,1]$：归因置信（FDX MAP 后验）
- $I_{\rm adapt} \in \{0,1\}$：经验采纳标记（OAL κ≥κ_min）

三者通过「角色一致性」函数 $R: \mathcal I \to \{0,1\}^3$ 判定：
$$R(i_{\rm det}, i_{\rm diag}, i_{\rm adapt}) = \begin{cases} 
(0,0,0) & \text{归因关闭 / 经验冻结} \\
(1,?,1) & \text{检测通过 → 归因 → 经验采纳}
\end{cases}$$

**闭合**：若 $I_{\rm adapt}=1$ 且 $I_{\rm diag}=1$，则 $I_{\rm det} \ge \tau_{\rm det}^{\ast}$（检测分值必须达标），形成 **指标闭环**。

### 灵感 2：角色一致性 → 角色分层协议（RDP 层）

**直觉**：每个「角色」有定义明确的**输入-输出-约束**。把「检测-诊断-适应」抽象为三个角色：
- **Commander（指挥官）**：输入感知，输出「风险信号」+「保形决策」
- **Doctor（医生）**：输入风险信号+证据，输出「病因归因」+「治疗方案」  
- **Teacher（老师）**：输入经验+反馈，输出「策略修正」+「新经验标记」

**形式化**：定义角色协议栈：
$$\mathcal R_{\rm cmd} \to \mathcal R_{\rm doc} \to \mathcal R_{\rm teach}$$

其中：
- $\mathcal R_{\rm cmd} = (\Omega_{\rm obs}, \Phi_{\rm det}, \Psi_{\rm hold})$
- $\mathcal R_{\rm doc} = (E_t, \mathcal{F}, \rho)$
- $\mathcal R_{\rm teach} = (\mathcal{E}_r, \Psi_{\rm exp}, \mathcal{K})$

**一致性**：$\mathcal R_{\rm doc}$ 的输出 $\rho(f)$ 必须可被 $\mathcal R_{\rm teach}$ 消费；$\mathcal R_{\rm cmd}$ 的保形决策受 $\mathcal R_{\rm teach}$ 的经验影响。形成 **角色闭环**。

### 灵感 3：强化学习 → 诊断-适应强化学习框架（DRAG-on）

**直觉**：RL 的「状态-动作-奖励」是**诊断-适应**的抽象模型。故障发生时的「检测-归因-恢复」可以视为马尔可夫决策过程（MDP）。更进一步，**「适应」本身也是 RL**：观察（经验）→动作（策略改）→奖励（成功恢复）→价值函数更新。

**形式化**：定义 DRAG-on MDP $\mathcal M = (\mathcal S, \mathcal A, T, R, \gamma)$：
- 状态 $\mathcal S$：由 UAD 告警 + FDX 证据 + 经验库 $\mathcal E_r$ 构成
- 动作 $\mathcal A$：{掩码提案, 重标定, DRT 参数调整, 冻结, 默认}
- 转移 $T(s'|s,a)$：由故障演化模型 $A_{kk'}$ + 环境随机性
- 奖励 $R(s,a) = \mathbf{1}[\text{恢复成功}] - \mathbf{1}[\text{错误恢复}] - \lambda \cdot \text{预算}$

**算法**：采用 **层级 RL** 或 **Actor-Critic** 框架：
1. 上层：Commander 角色，学习何时检测→何时求助医生→何时求助老师
2. 中层：Doctor 角色，学习给定证据的归因策略
3. 下层：Teacher 角色，学习经验检索与策略条件化

**闭合**：与「指标体系」形成闭环——奖励信号来自「指标闭环」的恢复成功率。

## 4. 统一命题（SC2M-1）

**SC2M-1**：在 10Hz 预算 ≤100ms 内，**指标体系**通过**角色一致性协议**，利用**强化学习框架**，实现「检测→归因→适应」的闭环诊断与演化。

形式化：
$$\boxed{{\cal I} \xrightarrow{R} \mathcal{RDP} \xrightarrow{\mathcal M} \text{闭环诊断与演化}}$$

**零等价回退**：若任一层失效：
- 指标失真 → 退为传统阈值检测
- 角色不整合 → 静态路由回退
- RL 框架失效 → 规则基策略

均可安全退回到 **SC1M-0**（传统管线）。

## 5. 组件设计

### P-01 ICA 指标一致性约束层

**动机**：B1；F1 步级部分计分的隐性约束；F2 并发时延对 step-score 的影响。

**设计**：
- 定义指标空间 $\mathcal I$；
- 探针函数 $\chi: \mathcal I \to \mathbb{R}$ 量化指标一致性；
- 约束门 $\theta_{\rm ico}$：仅当 $\chi(i) \ge \theta_{\rm ico}$ 时启用下游诊断；

**资源**：0.1 人周 + 0 GPU

### P-02 RDP 角色分层协议

**动机**：B2；F4 检测-隔离-诊断三段结构的缺失。

**设计**：
- Commander 角色：UAD 检测 → 告警信号
- Doctor 角色：FDX 归因 → 治疗路由
- Teacher 角色：OAL 经验检索 → 条件化
- 协议栈：输入输出类型签名化，跨角色消息传递

**资源**：0.5 人周 + 0 GPU

### P-03 DRAG-on 诊断-适应强化学习框架

**动机**：B3；F3 评测时适应空白；F5 RL 在诊断中的应用。

**设计**：
- MDP 定义：状态=证据向量，动作=治疗方案
- 算法：层级 Actor-Critic 或 PPO
- 奖励：恢复成功率 × 步级分 - 预算消耗
- 零等价：若训练不收敛，退为规则 routing；

**资源**：1 人周 + 0 GPU（离线训练）

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V1 | 指标闭环定义不完整（指标之间无约束） | 采用保守阈值 + 观察者模式 | 退为独立阈值检测 |
| R-V2 | 角色协议接口不匹配（消息类型/时序冲突） | 严格的类型签名 + 队列缓冲 | 同步阻塞模式 |
| R-V3 | RL 框架训练不收敛或不稳定 | 1. 离线数据预训练 2. 保守探索率 3. 经验回放 | 规则基策略（无 RL） |

## 7. 本轮最大风险

**一句话**：指标闭环的「一致性约束」若定义不当，可能导致检测-诊断-适应三者之间信息环路失效，从而使角色协议无法形成闭环，使得强化学习框架没有可用的奖励信号来学习改进。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-RL1 产物：SC2M-1 的三维框架设计

## 1. 算法名称
**SC2M-1**：指标体系 × 角色一致性 × 强化学习 的诊断-演化闭环框架

## 2. 核心思想
在 10Hz 预算 ≤100ms 内，通过三维解释学的统一：
1. **指标体系**：将「成功率/时延/资源利用率」统一为可度量的指标空间 $\mathcal I$
2. **角色一致性**：将「检测-诊断-适应」抽象为 Commander-Doctor-Teacher 三角色协议
3. **强化学习**：将「适应」建模为 MDP，用 RL 学习最优诊断-恢复策略

形成闭环：检测决策受指标约束 → 诊断决策受角色一致性约束 → 适应决策受 RL 奖励约束。

## 3. 形式化定义

### 定义 1（指标空间）
指标空间 $\mathcal I = (I_{\rm det}, I_{\rm diag}, I_{\rm adapt})$：
- $I_{\rm det} \in [0,1]$：检测分值（UAD 当前 τ_α）
- $I_{\rm diag} \in [0,1]$：归因置信（FDX MAP 后验）
- $I_{\rm adapt} \in \{0,1\}$：经验采纳标记（OAL κ≥κ_min）

### 定义 2（角色协议栈）
$\mathcal{RDP} = \mathcal{R}_{\rm cmd} \to \mathcal{R}_{\rm doc} \to \mathcal{R}_{\rm teach}$：
- $\mathcal{R}_{\rm cmd} = (\Omega_{\rm obs}, \Phi_{\rm det}, \Psi_{\rm hold})$
- $\mathcal{R}_{\rm doc} = (E_t, \mathcal{F}, \rho)$
- $\mathcal{R}_{\rm teach} = (\mathcal{E}_r, \Psi_{\rm exp}, \mathcal{K})$

### 定义 3（DRAG-on MDP）
$\mathcal M = (\mathcal S, \mathcal A, T, R, \gamma)$：
- 状态 $\mathcal S$：由 UAD 告警 + FDX 证据 + 经验库 $\mathcal E_r$ 构成
- 动作 $\mathcal A = \{a_{\rm mask}, a_{\rm recal}, a_{\rm drt}, a_{\rm freeze}, a_{\rm default}\}$
- 转移 $T(s'|s,a)$：由故障演化模型 $A_{kk'}$ + 环境随机性
- 奖励 $R(s,a) = \mathbf{1}[\text{恢复成功}] - \mathbf{1}[\text{错误恢复}] - \lambda \cdot \text{预算}$

## 4. 伪代码

```python
# ===== 指标一致性约束层（P-01）=====
class IcaLayer:
    def __init__(self, theta_ico=0.5):
        self.theta_ico = theta_ico
    
    def consistency_score(self, I_det, I_diag, I_adapt):
        """指标间一致性度量"""
        return 0.4 * I_det + 0.4 * I_diag + 0.2 * I_adapt
    
    def should_proceed(self, I_det, I_diag):
        """判定是否可进入诊断-适应环节"""
        chi = self.consistency_score(I_det, I_diag, 0)
        return chi >= self.theta_ico

# ===== 角色协议栈（P-02）=====
class Commander:
    """指挥官角色：检测 → 风险信号"""
    def detect(self, observation):
        # UAD 检测逻辑
        alarm_score = self.uad.detect(observation)
        return {"type": "warning", "score": alarm_score}

class Doctor:
    """医生角色：归因 → 治疗方案"""
    def diagnose(self, evidence):
        # FDX 贝叶斯归因
        fault_mode = self.fdx.infer(evidence)
        treatment = self.routing_table[fault_mode]
        return {"diagnosis": fault_mode, "treatment": treatment}

class Teacher:
    """老师角色：经验检索 → 条件化"""
    def teach(self, experience_lib, context):
        # OAL 经验检索
        hints = self.retriever.search(experience_lib, context)
        return {"hints": hints}

class RoleProtocol:
    """角色协议栈：cmd → doc → teach"""
    def __init__(self):
        self.cmd = Commander()
        self.doc = Doctor()
        self.teach = Teacher()
    
    def execute(self, observation, experience_lib):
        # 1. 指挥官检测
        warning = self.cmd.detect(observation)
        
        if warning["score"] > 0:  # 有告警
            # 2. 医生归因
            evidence = self.cmd.build_evidence(observation)
            diagnosis = self.doc.diagnose(evidence)
            
            # 3. 老师条件化
            hints = self.teach.teach(experience_lib, diagnosis)
            
            return {"diagnosis": diagnosis, "hints": hints}
        
        return None

# ===== DRAG-on 强化学习框架（P-03）=====
class DragOnMlp(nn.Module):
    """诊断-适应 RL 网络"""
    def __init__(self, s_dim, a_dim, hidden=256):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(s_dim, hidden), nn.ReLU(),
            nn.Linear(hidden, hidden), nn.ReLU()
        )
        self.actor = nn.Linear(hidden, a_dim)
        self.critic = nn.Linear(hidden, 1)
    
    def forward(self, s):
        h = self.encoder(s)
        return self.actor(h).softmax(-1), self.critic(h)

class DragOnAgent:
    """层级 RL 智能体"""
    def __init__(self):
        self.policy = DragOnMlp(s_dim=512, a_dim=5)
        self.optimizer = optim.Adam(self.policy.parameters(), lr=3e-4)
        self.buffer = ReplayBuffer(capacity=10000)
    
    def select_action(self, state, epsilon=0.1):
        if random.random() < epsilon:
            return random.randint(0, 4)  # 探索
        with torch.no_grad():
            probs, _ = self.policy(torch.tensor(state))
            return probs.argmax().item()
    
    def train(self, batch_size=64):
        if len(self.buffer) < batch_size:
            return
        batch = self.buffer.sample(batch_size)
        # PPO 或 AC 训练步骤...
```

## 5. 实验设计（E1-E3）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E1 | 指标一致性函数验证 | 验证 $\chi$ 对不同指标组合的辨识度 | Pearson r ≥ 0.8 |
| E2 | 角色协议时序仿真 | 验证 cmd→doc→teach 时延 ≤5ms | 端到端 ≤10ms |
| E3 | DRAG-on 策略学习 | 对比 RL 策略 vs 规则策略的恢复成功率 | RL 成功率 +≥5pp |

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V1 | 指标闭环定义不完整 | 采用保守阈值 + 观察者模式 | 退为独立阈值检测 |
| R-V2 | 角色协议接口不匹配 | 严格的类型签名 + 队列缓冲 | 同步阻塞模式 |
| R-V3 | RL 框架训练不收敛 | 离线数据预训练 + 经验回放 | 规则基策略 |

## 7. 本轮最大风险

指标闭环的「一致性约束」若定义不当，可能导致检测-诊断-适应三者之间信息环路失效，从而使角色协议无法形成闭环，使得强化学习框架没有可用的奖励信号来学习改进。

<!-- ARTIFACT:END -->