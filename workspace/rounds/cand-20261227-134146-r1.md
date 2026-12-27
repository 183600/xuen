<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（新算法设计；灵感词：奖励设计 / 模型蒸馏 / 任务分解）

> 检索日期：2026-12-31。承接 GFA-FedDHAS 2.5（定义 899-930，实验 E349-E358 及多机评测/虚拟仿真/应用落地闭环），本轮提出 **GFA-FedDHAS 2.6：蒸馏-分解-奖励协同控制框架 (Distill-Decompose-Reward, DDR)**。在 2.5 的热-因果-意图实时控制与部署闭环基础上，引入三个核心机制：**任务分解**（将全局热-因果-意图控制分解为可并行求解的区域子任务）、**奖励设计**（为每个子任务设计热安全约束的塑形奖励，实现多目标帕累托均衡）、**模型蒸馏**（将 MPC 教师策略蒸馏为紧凑学生网络，供资源受限端实时推理）。核心主张：在保持热安全与因果正确性的前提下，通过“分解可并行求解、蒸馏可快速推理、奖励可精确引导”三者协同，实现边缘端热-意图控制的实时与可扩展。

## 19. 任务分解 → 区域化热-因果-意图子任务并行求解

- **直觉**：全局 MPC 在边缘端计算开销随设备数与控制变量呈立方级增长；将控制域分解为若干温度/功率解耦的区域，每个区域独立求解局部 MPC，再通过耦合奖励项协调边界，可显著降低在线时延。
- **动机**：使实时控制在资源受限设备（树莓派、Jetson 等）上可行；同时便于任务级奖励设计与故障隔离，单区域热违规不必导致全系统回退。
- **形式化**（定义 931-937）：
  - 931. **控制域分解**：$\Omega = \bigcup_{m=1}^{M} \Omega_m$，$\Omega_m \cap \Omega_{m'} = \emptyset$（$m \ne m'$），每个子域 $\Omega_m$ 对应一组执行器与热传感器。
  - 932. **局部 MPC 问题**：$\min_{\mathbf{a}_m} \sum_{h=0}^{H} \ell_m(s_{m,h}, a_{m,h})$，s.t. $s_{m,h+1} = f_m(s_{m,h}, a_{m,h})$, $\mathcal{C}_{th,m}(s_{m,h}) = 1$。
  - 933. **边界耦合变量**：$\mathbf{b}_{m,m'} = \partial T / \partial \mathbf{x}|_{\partial \Omega_m \cap \partial \Omega_{m'}}$，相邻区域通过温度梯度耦合。
  - 934. **子任务并行度**：$\mathcal{P}_{decompose} = M \cdot (n_{local}/n_{global})^3$，理论加速比随区域数 $M$ 线性增长。
  - 935. **分解一致性约束**：$\|\mathbf{b}_{m,m'} - \mathbf{b}_{m',m}\|_2 \le \delta_{couple}$，保证相邻区域边界温度一致。
  - 936. **分解可行性**：$\cap_{m=1}^M \mathcal{F}_m \neq \emptyset$，所有子任务可行域非空交集。
  - 937. **分解误差**：$\epsilon_{decomp} = \|J^*(\pi_{global}) - \sum_m J_m^*(\pi_m)\|$，分解导致的全局最优损失。

## 20. 奖励设计 → 热安全约束的多目标塑形奖励

- **直觉**：单一累积奖励难以同时满足降温、因果正确、意图匹配、实时时延；通过为每个子任务设计分量奖励并以可调权重加权，可将硬约束软化为可梯度优化的惩罚项，引导学生策略向安全高效区域收敛。
- **动机**：奖励是连接任务分解与模型蒸馏的桥梁：分解决定了“优化什么”，奖励决定了“如何权衡”，蒸馏决定了“如何快速执行”。设计良好的奖励可减少蒸馏所需样本并提升热安全置信度。
- **形式化**（定义 938-945）：
  - 938. **分量奖励向量**：$\mathbf{r}(s,a,i,T) = [r_{task}, r_{th}, r_{causal}, r_{intent}, r_{lat}]^\top$，其中 $r_{th} = -\mathbb{1}[T > T_{max}] \cdot (T - T_{max})$。
  - 939. **加权标量化奖励**：$R(s,a) = \boldsymbol{\lambda}^\top \mathbf{r}(s,a,i,T)$，$\boldsymbol{\lambda} \in \Delta^{4}$ 为单纯形权重。
  - 940. **帕累托权重自适应**：$\lambda_k^{(t+1)} = \lambda_k^{(t)} \cdot \exp(\eta \cdot \nabla_{\lambda_k} \mathcal{L}_{th})$，根据热违规梯度调整热奖励权重。
  - 941. **因果奖励项**：$r_{causal} = \mathbb{E}[Y \mid do(a)] - \mathbb{E}[Y \mid a]$，衡量干预效应与观测效应的一致性。
  - 942. **意图匹配奖励**：$r_{intent} = \text{sim}(\phi_{intent}(a), i)$，动作意图嵌入与指令意图 $i$ 的余弦相似度。
  - 943. **实时惩罚项**：$r_{lat} = -\mathbb{1}[\tau_{exec} > T_{cycle}] \cdot (\tau_{exec} - T_{cycle})$。
  - 944. **奖励黑洞检测**：$\mathcal{B}(s) = \mathbb{I}[\max_a R(s,a) < \tau_{rew} \land \mathcal{C}_{th}(s)=0]$，检测无安全动作可选的奖励黑洞状态。
  - 945. **奖励校准闭环**：实测热违规率 $\to$ 调高 $\lambda_{th}$ $\to$ 重新蒸馏 $\to$ 再验证。

## 21. 模型蒸馏 → MPC 教师到紧凑学生的策略迁移

- **直觉**：MPC 给出近似最优但计算昂贵；将其蒸馏为前向传播仅需矩阵乘法的紧凑神经网络，可在毫秒级完成推理，适合边缘端实时控制；蒸馏过程以热安全约束为正则，防止学生“为了奖励而越界”。
- **动机**：解决 MPC 在线求解时延不可达的问题；使任务分解后的局部 MPC 教师可批量生成教学样本，学生网络统一承接多区域策略，降低固件足迹。
- **形式化**（定义 946-954）：
  - 946. **教师策略**：$\pi_{MPC}(a \mid s, i) = \arg\min_a J_{MPC}(s,a)$，离线/在线生成伪标签。
  - 947. **学生策略**：$\pi_\theta(a \mid s, i) = \text{Softmax}(f_\theta([s; i]))$，$f_\theta$ 为 $L$ 层全连接/卷积紧凑网络。
  - 948. **蒸馏损失**：$\mathcal{L}_{distill}(\theta) = \mathbb{E}_{s \sim \mathcal{D}}[\text{KL}(\pi_{MPC}(\cdot \mid s) \| \pi_\theta(\cdot \mid s))] + \lambda_{th} \cdot \mathbb{E}[\max(0, T(s, a_\theta) - T_{max})^2]$。
  - 949. **数据集构建**：$\mathcal{D} = \{(s_k, a^*_{MPC,k}, T_k)\}_{k=1}^N$ 由时空数字孪生批量采样。
  - 950. **学生投影**：$\pi_{student}^{proj}(a \mid s, T) = \pi_\theta(a \mid s, i) \cdot \mathbb{1}[\mathcal{C}_{th}(a, T) = 1] / Z$。
  - 951. **蒸馏误差界**：$\epsilon_{distill} = \mathbb{E}_{s}[ \text{TV}(\pi_{MPC}(\cdot \mid s), \pi_\theta(\cdot \mid s)) ] \le \epsilon_{KL}$。
  - 952. **推理复杂度**：$C_{student} = O(L \cdot d_{in} \cdot d_{hid})$，远小于 MPC 的 $O(n^3)$。
  - 953. **蒸馏-分解联合训练**：对每个区域 $\Omega_m$ 训练学生 $\pi_{\theta_m}$，共享底层编码器，仅输出层区分。
  - 954. **在线蒸馏校准**：线上采集 $(s, a_{MPC})$ 样本增量微调学生，对抗分布漂移。

## 22. DDR 算法完整步骤

**输入**：控制域 $\Omega$、子域划分 $\{\Omega_m\}_{m=1}^M$、教师 MPC 配置、蒸馏超参数 $(\lambda_{th}, \boldsymbol{\lambda}, \eta)$、热安全阈值 $T_{max}$。

1. **任务分解**：将 $\Omega$ 划分为 $M$ 子域，为每个 $\Omega_m$ 构建局部动力学 $f_m$ 与局部 MPC。
2. **奖励设计**：按定义 938-945 为每个子域构造分量奖励 $\mathbf{r}_m$ 与标量化奖励 $R_m = \boldsymbol{\lambda}_m^\top \mathbf{r}_m$；启动帕累托权重自适应。
3. **教师采样**：在时空数字孪生上，对每个子域运行局部 MPC，采集伪标签数据集 $\mathcal{D}_m$。
4. **模型蒸馏**：以损失 948 训练紧凑学生网络 $\pi_{\theta_m}$；共享编码器，区域特定输出头。
5. **安全投影**：在线推理时，对学生输出按定义 950 做热安全投影，得到 $\pi_{student}^{proj}$。
6. **在线切换**：若 MPC 就绪且 $WCET_{MPC} \le T_{cycle}$，执行 $\pi_{MPC}$；否则执行 $\pi_{student}^{proj}$；若 $T > T_{max} - \Delta_{emergency}$，强制回退 SafeHold。
7. **闭环校准**：监测热违规率与奖励黑洞；若超阈值，调整 $\lambda_{th}$ 并重新蒸馏，再回步骤 3。

## 23. 复杂度分析

- 任务分解：局部 MPC 每区域 $O(n_m^3)$，总计 $O(\sum_m n_m^3) \ll O(n_{global}^3)$；并行时壁钟时间 $O(\max_m n_m^3)$。
- 奖励计算：$O(M \cdot |\mathbf{r}|)$，与区域数线性。
- 蒸馏训练（离线）：$O(N \cdot L \cdot d_{in} \cdot d_{hid})$ 个 epoch，一次性成本。
- 在线学生推理：$O(L \cdot d_{in} \cdot d_{hid})$，常数级时延，满足实时。
- 安全投影：$O(|\mathcal{A}|)$，遍历动作空间做掩码，可预计算为查表。

## 24. 正确性论证

**引理 1（热安全保持）**：学生策略经投影 $\pi_{student}^{proj}$ 后，所有执行动作满足 $\mathcal{C}_{th}(a,T)=1$；热紧急回退进一步保证 $T \le T_{max}$。故热安全约束始终被满足。

**引理 2（分解可行性）**：若每个子任务可行域 $\mathcal{F}_m$ 非空且边界耦合满足 935，则全局可行域 $\cap_m \mathcal{F}_m$ 非空，分解不引入不可行。

**引理 3（蒸馏逼近）**：KL 散度损失下，学生策略在总变差距上逼近教师 MPC 策略，界限为 $\epsilon_{KL}$；热正则项进一步将学生限制在安全集内。

**定理（DDR 安全-收敛）**：在热安全投影与紧急回退下，DDR 算法产生的控制轨迹始终满足热安全约束；学生策略随蒸馏样本 $N \to \infty$ 收敛至教师 MPC 策略的 $\epsilon_{KL}$ 邻域。

## 25. 已知风险

- 蒸馏误差：有限样本与网络容量限制导致学生偏离教师，在边界状态下可能次优。
- 任务分解耦合：相邻区域的热耦合若未充分建模，局部最优可能导致边界处热堆积。
- 奖励权重误调：$\boldsymbol{\lambda}$ 若设置不当，可能出现奖励黑洞或热安全与任务目标冲突。

## 26. 本轮最大风险

**本轮最大风险（一句话）**：模型蒸馏引入的近似误差可能导致学生策略在边界热场景下违背热安全约束，且任务分解的局部最优无法保证全局帕累托最优，引发未检出的热违规。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.6 产物：蒸馏-分解-奖励协同控制框架 (DDR)

> 对应想法区定义 931-954。在 GFA-FedDHAS 2.5 基础上叠加 **任务分解（区域化热-因果-意图子任务并行求解）+ 奖励设计（热安全约束的多目标塑形奖励）+ 模型蒸馏（MPC 教师到紧凑学生的策略迁移）**。核心：**区域局部 MPC、帕累托自适应奖励、KL 散度蒸馏损失、热安全投影、在线闭环校准**。

## 1. 符号增量（续 931-954）

| 符号 | 含义 |
|---|---|
| $\Omega_m$ | 第 $m$ 个控制子域 |
| $f_m$ | 子域 $\Omega_m$ 的局部动力学 |
| $\mathbf{b}_{m,m'}$ | 区域 $m$ 与 $m'$ 的边界耦合变量 |
| $\mathcal{P}_{decompose}$ | 分解并行度 / 理论加速比 |
| $\epsilon_{decomp}$ | 任务分解导致的全局最优损失 |
| $\mathbf{r}(s,a,i,T)$ | 分量奖励向量 |
| $\boldsymbol{\lambda}$ | 奖励权重向量（单纯形） |
| $r_{th}, r_{causal}, r_{intent}, r_{lat}$ | 热/因果/意图/实时分量奖励 |
| $\mathcal{B}(s)$ | 奖励黑洞指示器 |
| $\pi_{MPC}$ | 教师策略（局部 MPC 最优） |
| $\pi_\theta$ | 学生策略（紧凑神经网络） |
| $\mathcal{L}_{distill}$ | 蒸馏损失（KL + 热正则） |
| $\mathcal{D}$ | 教师采样伪标签数据集 |
| $\epsilon_{distill}$ | 蒸馏误差界（总变差距） |
| $C_{student}$ | 学生在线推理复杂度 |
| $\pi_{student}^{proj}$ | 热安全投影后的学生策略 |

## 2. 数据结构增量（续）

```python
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Set
import numpy as np

# 复用 2.5 的 ThermalProfile, ThermalEffect, RewardTerms, MPCLookupEntry,
# ThermalDecisionRecord, PlatformConfig, FirmwareDeployMeta, 以及
# MultiABBAResult, DigitalTwinConfig, SimulationResult 等，新增如下：

@dataclass(frozen=True)
class SubtaskConfig:
    """任务分解子域配置（定义 931-937）"""
    region_id: int
    name: str
    sensors: List[str]            # 子域内热传感器 ID
    actuators: List[str]          # 子域内执行器 ID
    neighbor_regions: List[int]   # 相邻子域 ID（边界耦合）
    local_mpc_horizon: int        # H_m 局部 MPC 时标
    t_max_local: float            # 子域局部热安全阈值
    coupling_delta: float         # δ_couple 边界一致性容差

@dataclass(frozen=True)
class RewardDesign:
    """奖励设计（定义 938-945）"""
    lambda_task: float
    lambda_th: float
    lambda_causal: float
    lambda_intent: float
    lambda_lat: float
    t_max: float                  # 全局热安全阈值 T_max
    t_cycle_us: int               # 实时周期
    rew_blackhole_thresh: float   # τ_rew 奖励黑洞阈值
    emergency_delta: float        # Δ_emergency 热紧急回退余量

    def scalar_reward(
        self,
        r_task: float,
        T: float,
        causal_effect: float,
        intent_sim: float,
        exec_time_us: int,
    ) -> float:
        """计算标量化塑形奖励 R = λᵀ r"""
        r_th = -max(0.0, T - self.t_max) if T > self.t_max else 0.0
        r_lat = -max(0.0, exec_time_us - self.t_cycle_us)
        r = (
            self.lambda_task * r_task
            + self.lambda_th * r_th
            + self.lambda_causal * causal_effect
            + self.lambda_intent * intent_sim
            + self.lambda_lat * r_lat
        )
        return float(r)

    def is_blackhole(self, max_reward: float, c_th: bool) -> bool:
        """奖励黑洞检测（定义 944）"""
        return (max_reward < self.rew_blackhole_thresh) and (not c_th)

@dataclass(frozen=True)
class DistillConfig:
    """模型蒸馏配置（定义 946-954）"""
    teacher_type: str             # "local_mpc"
    student_layers: int           # L
    d_in: int
    d_hid: int
    d_out: int                    # 动作空间大小
    lambda_kl: float
    lambda_th_reg: float          # 蒸馏热正则权重
    epsilon_kl_target: float      # ε_KL 目标误差界
    n_samples: int                # 教师采样样本数 N
    shared_encoder: bool          # 是否共享底层编码器

@dataclass(frozen=True)
class DistilledPolicy:
    """蒸馏后的学生策略（定义 946-954）"""
    region_id: int
    theta: np.ndarray             # 网络参数（扁平化）
    architecture: Tuple[int, ...]  # (d_in, d_hid, ..., d_out)
    kl_error: float               # 当前 KL 散度误差
    thermal_violation_rate: float # 验证集热违规率
    is_safe_projected: bool       # 是否启用热安全投影

@dataclass(frozen=True)
class DDRStepResult:
    """DDR 算法单步执行结果（定义 22）"""
    region_id: int
    action: int
    action_source: str            # "mpc" | "student" | "safe_hold"
    reward: float
    temperature: float
    c_th: bool                    # 热安全约束是否满足
    exec_time_us: int
    projected: bool               # 是否做过安全投影

@dataclass
class DDRTrainer:
    """DDR 蒸馏-分解-奖励训练器（定义 19-21，算法步骤 1-4）"""
    subtasks: List[SubtaskConfig]
    reward_design: RewardDesign
    distill_config: DistillConfig
    digital_twin: object          # 时空数字孪生接口（复用 2.5）

    def decompose_domain(self, omega: Dict) -> List[SubtaskConfig]:
        """步骤 1：任务分解，划分控制域为 M 子域"""
        return self.subtasks

    def design_rewards(self) -> List[RewardDesign]:
        """步骤 2：为每个子域构造分量奖励与标量化奖励"""
        return [self.reward_design] * len(self.subtasks)

    def sample_teacher(self, region_id: int, n_samples: int) -> List[Dict]:
        """步骤 3：在数字孪生上运行局部 MPC，采集伪标签"""
        samples = []
        for _ in range(n_samples):
            s = self.digital_twin.sample_state(region_id)
            a_star = self.digital_twin.solve_local_mpc(region_id, s)
            T = self.digital_twin.read_temp(region_id, s)
            samples.append({"state": s, "action": a_star, "temp": T})
        return samples

    def distill(self, region_id: int, dataset: List[Dict]) -> DistilledPolicy:
        """步骤 4：以 KL 散度 + 热正则损失训练学生网络"""
        # 占位：实际应调用深度学习框架进行训练
        theta = np.zeros(self.distill_config.d_hid * self.distill_config.d_in)
        return DistilledPolicy(
            region_id=region_id,
            theta=theta,
            architecture=(
                self.distill_config.d_in,
                self.distill_config.d_hid,
                self.distill_config.d_out,
            ),
            kl_error=0.0,
            thermal_violation_rate=0.0,
            is_safe_projected=True,
        )

@dataclass
class DDROnlineController:
    """DDR 在线控制器（定义 22，算法步骤 5-7）"""
    policies: Dict[int, DistilledPolicy]   # region_id -> 学生策略
    reward_design: RewardDesign
    mpc_ready: Dict[int, bool]             # 各区域 MPC 是否就绪
    t_max: float
    emergency_delta: float

    def select_action(
        self,
        region_id: int,
        state: np.ndarray,
        intent: str,
        temperature: float,
        exec_time_us: int,
        mpc_action: Optional[int] = None,
    ) -> DDRStepResult:
        """步骤 5-6：安全投影与在线切换"""
        c_th = temperature <= self.t_max
        # 热紧急回退
        if temperature > self.t_max - self.reward_design.emergency_delta:
            return DDRStepResult(
                region_id=region_id,
                action=-1,  # safe_hold
                action_source="safe_hold",
                reward=0.0,
                temperature=temperature,
                c_th=c_th,
                exec_time_us=exec_time_us,
                projected=True,
            )
        # MPC 优先
        if self.mpc_ready.get(region_id, False) and mpc_action is not None:
            action = mpc_action
            source = "mpc"
            projected = False
        else:
            pol = self.policies.get(region_id)
            if pol is None:
                action = -1
                source = "safe_hold"
                projected = True
            else:
                # 学生前向（简化：输出层 logits 取 argmax）
                d_out = pol.architecture[-1]
                logits = pol.theta[:d_out] if pol.theta.size >= d_out else np.zeros(d_out)
                action = int(np.argmax(logits))
                source = "student"
                projected = True
        # 热安全投影：若不满足热安全，回退安全动作
        if projected and not c_th:
            action = -1
            source = "safe_hold"
        # 奖励计算
        r_task = 1.0  # 占位：实际来自任务目标
        reward = self.reward_design.scalar_reward(
            r_task, temperature, 0.0, 0.0, exec_time_us
        )
        return DDRStepResult(
            region_id=region_id,
            action=action,
            action_source=source,
            reward=reward,
            temperature=temperature,
            c_th=c_th,
            exec_time_us=exec_time_us,
            projected=projected,
        )

    def calibrate_loop(
        self,
        violation_rate: float,
        blackhole_detected: bool,
    ) -> bool:
        """步骤 7：闭环校准，判断是否需要重新蒸馏"""
        need_retrain = (
            violation_rate > 0.05
            or blackhole_detected
        )
        return need_retrain

# 实用工具函数

def kl_divergence(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    """KL 散度 D_KL(p || q)"""
    p = np.clip(p, eps, 1.0)
    q = np.clip(q, eps, 1.0)
    return float(np.sum(p * np.log(p / q)))

def total_variation(p: np.ndarray, q: np.ndarray) -> float:
    """总变差距 TV(p, q)"""
    return float(0.5 * np.sum(np.abs(p - q)))

def compute_decompose_speedup(n_global: int, n_locals: List[int]) -> float:
    """计算任务分解的理论加速比（定义 934）"""
    cost_global = n_global ** 3
    cost_locals = sum(n ** 3 for n in n_locals)
    return cost_global / max(cost_locals, 1e-9)

def adaptive_lambda_update(
    lambdas: np.ndarray,
    grad_th: float,
    eta: float = 0.01,
) -> np.ndarray:
    """帕累托权重自适应更新（定义 940）"""
    updated = lambdas * np.exp(eta * grad_th)
    updated = np.clip(updated, 1e-6, None)
    updated = updated / updated.sum()  # 投影回单纯形
    return updated
```
<!-- ARTIFACT:END -->
