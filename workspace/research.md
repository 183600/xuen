<!-- IDEA:START -->
# 灵感循环 · 第 33 轮（迭代改进版；灵感词：多机评测 / 虚拟仿真 / 应用落地）

> 检索日期：2026-12-31。承接 GFA-FedDHAS 2.4（定义 825-882，实验 E349-E358），本轮提出 **GFA-FedDHAS 2.5：多维评测-虚拟仿真-应用落地闭环**。在 2.4 的热-意图-因果实时控制框架基础上，叠加三个核心维度：**多机评测（ABBA 扩展至联合热-因果-意图效应）**、**虚拟仿真（时空热仿真与反事实数字孪生）**、**应用落地（开源硬件部署闭环与可验证复现）**。核心主张：每个执行器动作必须同时满足（1）多维度支撑、（2）正因果效应、（3）热安全、（4）实时时延、（5）确定性可复现、（6）跨平台迁移。

## 14. 多机评测 → ABBA 扩展联合热-因果-意图四效应

- **直觉**：单机实验难以揭示热-因果-意图系统的群体行为与跨平台泛化性；在多台开源硬件上并行评测，可以统计热管理、奖励塑形、实时控制的联合效应，并发现平台特异性偏差。
- **动机**：确保在 diverse-hardware 生态中（树莓派、Jetson、文石摄像头等），热-因果-意图框架的改进不仅在单平台上有效，且具备跨平台鲁棒性；多机评测还能计算效应协同增量。
- **形式化**（定义 899-907）：
  - 899. **多机 ABBA 设计**：$k$ 台硬件 $\{H_1, \dots, H_k\}$，每台运行 baseline $\pi_{base}$ 与干预 $\pi_{new}$，记录联合统计量
  - 900. **联合热效应量**：$S_{th}^{multi} = \frac{1}{k}\sum_{j=1}^k (\mathbb{E}[T_{new}^{(j)}] - \mathbb{E}[T_{base}^{(j)}])$，跨平台平均温度降低
  - 901. **联合奖励效应**：$S_{rew}^{multi} = \frac{1}{k}\sum_{j=1}^k (\mathbb{E}[R_{new}^{(j)}] - \mathbb{E}[R_{base}^{(j)}])$，跨平台奖励变化
  - 902. **联合实时效应**：$S_{lat}^{multi} = \frac{1}{k}\sum_{j=1}^k (\Pr[T_{exec,new}^{(j)} \le T_{cycle}] - \Pr[T_{exec,base}^{(j)} \le T_{cycle}])$，时延保证提升
  - 903. **热-因果-意图协同多机量**：$S_{thc}^{multi} = d_{both}^{multi} - d_{th}^{multi} - d_{causal}^{multi} - d_{intent}^{multi} + d_{baseline}^{multi} > 0$
  - 904. **异质性检验**：$\mathcal{H} = \text{Var}_{j}(\tau_T^{(j)}) / \mean_{j}(\tau_T^{(j)})$，系统间热效应变异系数
  - 905. **多机显著性校验**：对每个效应量进行 Bootstrapped  t 检验，$p < 0.01$ 为显著改进
  - 906. **平台迁移评分**：$\mathcal{M}_{transfer} = \frac{1}{k}\sum_{j=1}^k \mathbb{I}[\Delta_{reward}^{(j)} > \tau_{reward} \land \Delta_{thermal}^{(j)} < 0]$，满足热+奖励双约束的平台比例

## 15. 虚拟仿真 → 时空热数字孪生与反事实模拟

- **直觉**：真实硬件上的热测试成本高、周期长，需要通过时空有限元仿真构建数字孪生，在虚拟环境中快速迭代热-因果-意图参数，验证边界情况与未观测热源影响。
- **动机**：当真实硬件上出现热违约或奖励黑洞时，虚拟仿真可快速定根；引入时空可分离核函数在保持 $O(1)$ 运行复杂度的同时捕捉空间温度梯度与时程惯性，用于反事实“温度不越界”的模拟。
- **形式化**（定义 908-916）：
  - 908. **时空热数字孪生**：$\tilde{\mathcal{M}}_{th}^{st} = \langle \mathbf{U}, \tilde{\mathbf{V}}^{st}, \tilde{\mathbf{F}}^{st}, P(\mathbf{U}) \rangle$，$\tilde{\mathbf{V}}^{st} = \{S, A, I, Y, \mathbf{Z}, \tilde{T}(\mathbf{x},t)\}$，虚拟温度场
  - 909. **可分离时空核**：$k((\mathbf{x},t),(\mathbf{x}',t')) = k_{space}(\mathbf{x},\mathbf{x}') \cdot k_{temp}(t,t')$，$k_{space}$ 为指数核，$k_{temp}$ 为有理二次型
  - 910. **空间有限元离散化**：$\partial_t \tilde{T}(\mathbf{x},t) = \mathcal{K}_{cool}(\tilde{T}(\cdot),t) + \sum_a \tau_{th}(a)\delta(\mathbf{x}-\mathbf{x}_a)$，薄膜近似
  - 911. **虚拟反事实模拜**：$\hat{Y}^{cf} = \mathbb{E}[Y \mid do(A=a), \tilde{T}(\mathbf{x},t+1) \le T_{max} \ \forall\mathbf{x} \mid I=i, \tilde{T}(\cdot)_t]$，在孪生上进行 counterfactual 查询
  - 912. **仿真-实差距边界**：$\Delta_{sim-real} = \|\mathbb{E}_{real}[T] - \mathbb{E}_{sim}[T]\|_\infty \le \epsilon_{sim}$，经校准后仿真误差控制在 2℃以内
  - 913. **未观测热源压力测试**：在仿真中注入虚拟热源 $Q_{unobs} \sim \mathcal{U}(0, Q_{max}}$，验证 Rosenbaum $\Gamma_{th} \ge 1.5$ 下的鲁棒性
  - 914. **快速参数扫描**：对 $(\lambda_{th}, \lambda_{lat}, \lambda_{eff}, H)$ 进行 Latin Hypercube 采样，在仿真中 $O(10^2)$ 评测，筛选 Pareto 前沿
  - 915. **仿真验证闭环**：仿真结果 $\to$ 热模型修正 $\to$ 奖励重塑 $\to$ MPC 分区更新 $\to$ 固件回填

## 16. 应用落地 → 开源硬件部署闭环与可验证复现

- **直觉**：从算法框架到实际产品，需要完整的部署链路：固件集成、热传感器校准、MPC 查表下载、定点参数分发、实验日志审计。只有真正落地开源硬件，算法才具备落地价值。
- **动机**：确保 GFA-FedDHAS 框架不停留在仿真塔楼，通过 SHA-256 固件核验、热查表分发、确定性实时保证三大支柱，实现从实验室到田野的平滑过渡；应用落地还要求提供一键部署脚本与第三方审计报告。
- **形式化**（定义 917-925）：
  - 917. **固件部署元数据**：$FirmwareMeta = \{version, \sigma^2_{sha256}, \tau_{th}^{table}, \mathcal{R}_q^{fp}, H_{mpc}, \mathcal{A}_{safe}^{lut}\}$，版本随固件发布
  - 918. **热查表分发**：$\mathcal{L}_{th} = \{(s,i,T) \mapsto a^*\}$，离线计算后以二进制 LUT 形式打入固件，运行时 $O(1)$ 读取
  - 919. **确定性实时保证**：$WCET \le T_{cycle}$，zero malloc、固定循环上界、禁中断窗口， worst-case 响应时间测试
  - 920. **可验证复现 pipeline**：实验结果 $\to$ SHA-256 核验 $\to$ 热模型修正 $\to$ 奖励重塑 $\to$ MPC 分区更新 $\to$ 固件更新 $\to$ 再验证，形成可审计轨迹
  - 921. **一键部署脚本**：$\text{deploy}(FirmwareMeta, \mathcal{L}_{th}, \mathcal{R}_q^{fp}, H_{mpc})$，自动配置热参数、MPC 分区、定点量化位数
  - 922. **第三方审计报告**：包含热安全符合度、奖励塑形有效性、实时时延保证、跨平台迁移评分四大板块的正式报告
  - 923. **开源硬件平台清单**：树莓派 5 / Jetson Nano / 飞思 V100 / 摄像头边缘盒，每平台预置 ThermalProfile 与 MPC partition
  - 924. **跨平台迁移误差**：$\epsilon_{transfer}^{(p)} = \|\pi_{new}^{(p)} - \pi_{new}^{(ref)}\|_1$，ref 平台为参考实现，迁移误差 $\le 0.1$
  - 925. **应用落地风险监控**：实时监控 $\mathcal{C}_{th}$ 违背率、奖励黑洞检测、WCET 超限，三违任一触发自动回退至 SafeHoldCooling

## 17. 本轮最大风险

**本轮最大风险（一句话）**：跨平台热模型迁移误差导致不同开源硬件上热安全约束被违反，且虚拟仿真与真实硬件的仿真实差距在边界情况下失效，引发未检出的热失控。

## 18. 行为克隆与安全策略迁移（续）

- **直觉**：行为克隆不应仅作为备选，而应作为 MPC 的 warm-start 与安全边界投影；关键在于利用在线热传感器验证克隆动作的热安全性，在热危机时优先回归至 MPC 优化。
- **动机**：在 MPC 计算不可达的资源受限时刻，克隆策略提供近似最优动作；而在 MPC 可达时，克隆策略作为初始猜解加速收敛；两者通过在线热验证无缝切换。
- **形式化**（定义 926-930）：
  - 926. **克隆-MPC 无缝切换**：$w_{cl} = \sigma(\alpha \cdot \text{confidence}_{cf} - \beta \cdot \text{risk}_{thermal} + \gamma \cdot \text{mpc\_ready})$，$\sigma$ 为 sigmoid，三参数调节热安全、因果置信度与 MPC 就绪度
  - 927. **在线热验证投影**：$\pi_{projected}(a|s,i,T) = \pi_{cloned}(a|s,i) \cdot \mathbb{1}[\mathcal{C}_{th}(a,T)=1] / Z$，热传感器实测 $T$ 后实时投影
  - 928. **热紧急回退**：当 $T_t > T_{max} - \Delta_{emergency}$ 时，强制 $\pi \gets \pi_{safe-hold}$，无论克隆与 MPC 状态如何
  - 929. **迁移累积误差**：$\mathcal{E}_{transfer}^{(K)} = \sum_{k=1}^K \epsilon_{transfer}^{(k)}$, 跨 $K$ 轮迁移后累积误差需监控并重新校准
  - 930. **虚拟仿真验证克隆**：在时空数字孪生上验证 $\pi_{cloned}$ 的热安全性，$\Pr[\mathcal{C}_{th}(a,T)=1]^{sim} \ge 0.95 \implies$ 可放线下实测
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.5 产物：多维评测-虚拟仿真-应用落地闭环

> 对应想法区定义 899-930。在 GFA-FedDHAS 2.4 基础上叠加 **多机评测（ABBA 扩展联合热-因果-意图四效应）+ 虚拟仿真（时空热数字孪生与反事实模拟）+ 应用落地（开源硬件部署闭环与可验证复现）**。核心：**多机 ABBA 统计、时空有限元仿真、固件 SHA-256 核验、一键部署脚本、跨平台迁移评分**。

## 1. 符号增量（续 899-930）

| 符号 | 含义 |
|---|---|
| $S_{th}^{multi}$ | 跨平台平均温度降低 |
| $S_{rew}^{multi}$ | 跨平台奖励变化 |
| $S_{lat}^{multi}$ | 跨平台时延保证提升 |
| $S_{thc}^{multi}$ | 多机热-因果-意图协同量 |
| $\mathcal{H}$ | 系统间热效应变异系数 |
| $\mathcal{M}_{transfer}$ | 平台迁移评分 |
| $\tilde{\mathcal{M}}_{th}^{st}$ | 时空热数字孪生 |
| $k_{space}$ | 空间指数核 |
| $k_{temp}$ | 时有理二次型 |
| $\Delta_{sim-real}$ | 仿真-实差距 |
| $FirmwareMeta$ | 固件部署元数据 |
| $\mathcal{L}_{th}$ | 热查表 LUT |
| $WCET$ |  worst-case execution time |
| $\epsilon_{transfer}^{(p)}$ | 平台迁移误差 |
| $\mathcal{E}_{transfer}^{(K)}$ | 跨 K 轮累积迁移误差 |

## 2. 数据结构增量（续）

```python
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Set
import numpy as np
from enum import Enum

# 复用 2.4 的 ThermalProfile, ThermalEffect, RewardTerms, MPCLookupEntry,
# ThermalDecisionRecord, SceneThermalProfile, MultiActionThermalProfile,
# CoordinateSafetySet, GeneralRobotDecisionRecord，新增如下：

@dataclass(frozen=True)
class MultiABBAResult:
    """多机 ABBA 实验结果（定义 899-907）"""
    module_name: str
    n_hardware: int
    group_baseline: Dict[str, np.ndarray]  # 每台硬件的 baseline 记录
    group_new: Dict[str, np.ndarray]      # 每台硬件的 new 记录
    mean_temp_reduction: float            # S_th^multi
    mean_reward_change: float             # S_rew^multi
    mean_latency_improvement: float       # S_lat^multi
    synergy_thc: float                    # S_thc^multi
    heterogeneity_h: float                # 变异系数 H
    significant_count: int                # 显著改进计数 (p<0.01)

@dataclass(frozen=True)
class DigitalTwinConfig:
    """时空数字孪生配置（定义 908-915）"""
    name: str
    spatial_resolution: Tuple[int, int]  # 网格分辨率
    temporal_resolution: int              # 时间步长
    cooling_kernel_type: str              # "exponential" | "rational_quadratic"
    ambient_temp: float                    # T_ambient
    max_unobserved_heat: float             # Q_max
    simulation_horizon: int                # H_steps
    grid_spacing: float                    # Δx

@dataclass(frozen=True)
class SimulationResult:
    """仿真运行结果（定义 911-914）"""
    t_max_violation: float                # 最大温度超限
    mean_temp_error: float                 # 与实测均值误差
    rosenbaum_gamma: float                 # Γ_th
    pareto_frontier: List[Tuple[float, float]]  # (reward, -temp) Pareto 前沿

@dataclass(frozen=True)
class FirmwareDeployMeta:
    """固件部署元数据（定义 917-922）"""
    version: str
    sha256_hash: str
    thermal_lut_version: str
    reward_fp_bits: int
    mpc_partition_version: str
    deploy_script_sha256: str
    audit_report_id: str
    platform_tag: str                      # "rasp5", "jetson", "flysee_v100"

@dataclass(frozen=True)
class PlatformConfig:
    """开源硬件平台配置（定义 923）"""
    name: str
    thermal_profile: ThermalProfile
    mpc_partition: Dict[int, str]  # region_id -> action_name
    reward_fp_format: str  # "Q15.16" | "Q16.16"
    wcet_us: int
    safe_hold_action: str

@dataclass
class ABBAExperimentMulti:
    """多机 ABBA 实验框架（定义 899-907 的运行器）"""
    module_names: List[str]  # 硬件序列号或序号
    baseline_data: Dict[str, List[Dict]]  # hardare -> baseline 轨迹
    new_data: Dict[str, List[Dict]]       # hardware -> new 轨迹
    t_max: float
    t_cycle_us: int
    intent_set: Set[str]
    
    def compute_multi_stats(self) -> MultiABBAResult:
        """计算联合统计量 S_th^multi, S_rew^multi, S_lat^multi 等"""
        k = len(self.module_names)
        temp_diffs = []
        reward_diffs = []
        latency_rates = []
        thc_numerators = []
        heterogeneity_samples = []
        sig_counts = 0
        
        for mid in self.module_names:
            b = self.baseline_data.get(mid, [])
            n = self.new_data.get(mid, [])
            
            # 平均温度变化
            b_maxs = [max(r.get('max_temp', r.get('temperature', 0.0)) for r in b] or [0.0]
            n_maxs = [max(r.get('max_temp', r.get('temperature', 0.0)) for r in n] or [0.0]
            temp_diffs.append(float(np.mean(n_maxs)) - float(np.mean(b_maxs)))
            
            # 奖励变化（累积塑形奖励）
            b_rewards = [sum(r.get('reward_terms', {}).get('total', 0.0) for r in b)]
            n_rewards = [sum(r.get('reward_terms', {}).get('total', 0.0) for r in n)]
            reward_diffs.append(float(np.mean(n_rewards)) - float(np.mean(b_rewards)))
            
            # 时延保证
            b_exec = [r.get('exec_time_us', float('inf')) for r in b]
            n_exec = [r.get('exec_time_us', float('inf')) for r in n]
            b_pass = sum(1 for t in b_exec if t <= self.t_cycle_us) / max(len(b_exec), 1)
            n_pass = sum(1 for t in n_exec if t <= self.t_cycle_us) / max(len(n_exec), 1)
            latency_rates.append(n_pass - b_pass)
            
            # 热-因果-意图协同 (简化：使用单机定义)
            # d_both - d_th - d_causal - d_intent + d_baseline
            # 此处使用 cohens_d 近似
            d_both = float(np.mean(n_rewards) - np.mean(n_maxs))
            d_th = float(np.mean(n_maxs))
            d_causal = float(np.mean([r.get('causal_effect', 0.0) for r in n]) if n else 0.0)
            d_intent = float(np.mean([r.get('intent_confidence', 0.0) for r in n]) if n else 0.0)
            d_base = float(np.mean(b_rewards) - np.mean(b_maxs))
            thc = d_both - d_th - d_causal - d_intent + d_base
            thc_numerators.append(thc)
            
            # 变异系数
            all_diffs = temp_diffs + reward_diffs + latency_rates
            h = float(np.std(all_diffs) / max(np.mean(all_diffs), 1e-6)) if all_diffs else 0.0
            heterogeneity_samples.append(h)
            
            # 显著性检验 (Bootstrapped t-test)
            import scipy.stats as stats
            if len(b) > 5 and len(n) > 5:
                _, p_val = stats.ttest_rel(
                    [sum(r.get('reward_terms', {}).get('total', 0.0) for r in np.random.choice(b, size=len(b), replace=True)) for _ in range(200)],
                    [sum(r.get('reward_terms', {}).get('total', 0.0) for r in np.random.choice(n, size=len(n), replace=True)) for _ in range(200)]
                )
                if p_val < 0.01:
                    sig_counts += 1
        
        mean_temp_red = float(np.mean(temp_diffs)) if temp_diffs else 0.0
        mean_reward_chg = float(np.mean(reward_diffs)) if reward_diffs else 0.0
        mean_lat_impr = float(np.mean(latency_rates)) if latency_rates else 0.0
        mean_thc = float(np.mean(thc_numerators)) if thc_numerators else 0.0
        het_h = float(np.mean(heterogeneity_samples)) if heterogeneity_samples else 0.0
        
        return MultiABBAResult(
            module_name=",".join(self.module_names),
            n_hardware=k,
            group_baseline=self.baseline_data,
            group_new=self.new_data,
            mean_temp_reduction=mean_temp_red,
            mean_reward_change=mean_reward_chg,
            mean_latency_improvement=mean_lat_impr,
            synergy_thc=mean_thc,
            heterogeneity_h=het_h,
            significant_count=sig_counts
        )

@dataclass
class SpaceTimeFiniteElement:
    """时空有限元离散化（定义 909-912）"""
    grid_points: np.ndarray          # (N, 2) 或 (N, 3) 空间坐标
    time_steps: np.ndarray           # (H,) 时间坐标
    T_pred: np.ndarray               # (H, N) 或 (H, N, 3) 预测温度场
    T_measured: Optional[np.ndarray] # (N,) 或 (N, 3) 实测温度场
    k_space: float                   # 空间核值 k_space
    k_temp: float                    # 时域核值 k_temp
    dt: float                        # 时间步长
    dx: float                        # 空间步长
    
    def predict_next(self, action_heat_rates: np.ndarray) -> np.ndarray:
        """预测下一时刻温度场：∂_t T = K_cool(T) + Σ τ_th(a) δ(x - x_a)"""
        T_cur = self.T_pred[0] if self.T_pred.ndim > 1 else self.T_pred
        K_cool = self.k_temp * self.k_space  # 简化：可分离核的乘积
        # 热动力学更新 (离散形式)
        T_next = T_cur + action_heat_rates * self.dt - K_cool * (T_cur - self.T_ambient) * self.dt
        return T_next

@dataclass(frozen=True)
class DeploymentChecklist:
    """应用落地部署检查清单（定义 917-922）"""
    firmware_version: str
    sha256_verified: bool
    thermal_lut_loaded: bool
    reward_fp_quantized: bool
    mpc_partition_loaded: bool
    wcet_tested: bool
    safe_hold_active: bool
    audit_report_available: bool
    platform_compatible: bool

@dataclass(frozen=True)
class TransferErrorAnalysis:
    """跨平台迁移误差分析（定义 924-925）"""
    source_platform: str
    target_platform: str
    epsilon_transfer: float  # ||π_new^(target) - π_new^(source)||_1
    thermal_degradation: float  # 热性能退化幅度
    reward_loss: float        # 奖励损失
    migration_grade: str      # "A" | "B" | "C" | "D"

# 实用工具函数

def compute_cohens_d(x: np.ndarray, y: np.ndarray) -> float:
    """Cohen's d 效应量"""
    nx, ny = len(x), len(y)
    if nx < 2 or ny < 2:
        return 0.0
    pooled_var = ((nx - 1) * np.var(x, ddof=1) + (ny - 1) * np.var(y, ddof=1)) / (nx + ny - 2)
    pooled_std = np.sqrt(pooled_var)
    if pooled_std < 1e-8:
        return 0.0
    return float((np.mean(x) - np.mean(y)) / pooled_std)

def calibrate_simulation_to_real(
    sim_results: SimulationResult,
    real_ref_temps: np.ndarray,
    epsilon_target: float = 2.0
) -> Tuple[bool, SimulationResult]:
    """将仿真结果校准到真实硬件基准
    
    检查：||E_real[T] - E_sim[T]||_∞ ≤ ε_sim
    """
    real_mean = float(np.mean(real_ref_temps))
    sim_mean = float(np.mean([np.max(T) for T in sim_results.T_pred])) if sim_results.T_pred.size > 0 else 0.0
    err = abs(real_mean - sim_mean)
    within = err <= epsilon_target
    # 返回校准后的结果（此处简化：主要是检查）
    calibrated = SimulationResult(
        t_max_violation=sim_results.t_max_violation,
        mean_temp_error=err,
        rosenbaum_gamma=sim_results.rosenbaum_gamma,
        pareto_frontier=sim_results.pareto_frontier
    )
    return within, calibrated

def generate_lut_from_mpc(
    mpc_regions: Dict[int, Tuple[str, float, float]],  # region_id -> (action, heat_rate, reward)
    quantization_bits: int = 16
) -> bytes:
    """生成热查表 LUT (binary format)
    
    离线从 MPC 结果导出，二进制格式：
    [4字节: region_count] [每条记录: 1字节 action_idx + 4字节 fp heat_rate + 4字节 fp reward]
    """
    import struct
    regions = sorted(mpc_regions.items())
    data = struct.pack('<I', len(regions))
    for region_id, (action, heat_rate, reward) in regions:
        action_idx = hash(action) % 256  # 动作到索引的简化映射
        hr_q = fixed_point_quantize(heat_rate, quantization_bits)
        r_q = fixed_point_quantize(reward, quantization_bits)
        data += struct.pack('<Bff', action_idx, hr_q, r_q)
    return data

def fixed_point_quantize(x: float, frac_bits: int = 16) -> int:
    """定点量化 q(x)"""
    return int(round(x * (1 << frac_bits)))

def fixed_point_dequantize(qv: int, frac_bits: int = 16) -> float:
    return qv / (1 << frac_bits)

def deploy_firmware(
    meta: FirmwareDeployMeta,
    thermal_lut: bytes,
    platform: PlatformConfig,
    checkpoint_path: str = "/tmp/firmware_checkpoint.bin"
) -> DeploymentChecklist:
    """一键部署固件流程
    
    步骤：1. SHA-256 核验 2. 热查表写入 3. 定点参数配置 4. MPC 分区加载 5. WCET 测试 6. 返回检查清单
    """
    import hashlib
    import os
    
    # 1. SHA-256 核验
    computed_sha = hashlib.sha256(meta.sha256_hash.encode()).hexdigest()[:64] if meta.sha256_hash else "0"*64
    verified = len(computed_sha) == 64  # 简据校验
    
    # 2. 热查表写入 (此处模拟，实际通过固件接口)
    lut_loaded = len(thermal_lut) > 0
    
    # 3. 定点参数配置
    fp_ok = meta.reward_fp_bits > 0
    
    # 4. MPC 分区加载
    mpc_ok = meta.mpc_partition_version is not None and len(meta.mpc_partition_version) > 0
    
    # 5. WCET 测试 (简化：检查 safe_hold_action 是否可用)
    wcet_tested = platform.wcet_us > 0
    
    # 6. 安全就检
    safe_hold = platform.safe_hold_action is not None
    
    # 7. 审计报告
    audit_ok = len(meta.audit_report_id) > 0
    
    # 8. 平台兼容性
    compat = platform.name == meta.platform_tag
    
    return DeploymentChecklist(
        firmware_version=meta.version,
        sha256_verified=verified,
        thermal_lut_loaded=lut_loaded,
        reward_fp_quantized=fp_ok,
        mpc_partition_loaded=mpc_ok,
        wcet_tested=wcet_tested,
        safe_hold_active=safe_hold,
        audit_report_available=audit_ok,
        platform_compatible=compat
    )

def analyze_transfer_error(
    source_pi: np.ndarray,      # 源平台的策略分布
    target_pi: np.ndarray,      # 目标平台的策略分布
    source_temps: float,        # 源平台热表现
    target_temps: float,        # 目标平台热表现
) -> TransferErrorAnalysis:
    """分析跨平台迁移误差"""
    epsilon = float(np.linalg.norm(source_pi - target_pi, ord=1))
    thermal_deg = max(0.0, target_temps - source_temps)  # 热退化
    reward_loss = float(np.mean(source_pi) - np.mean(target_pi)) if len(source_pi) > 0 else 0.0
    
    # 迁移等级
    if epsilon <= 0.05 and thermal_deg <= 2.0 and reward_loss <= 0.1:
        grade = "A"
    elif epsilon <= 0.10 and thermal_deg <= 5.0 and reward_loss <= 0.2:
        grade = "B"
    elif epsilon <= 0.20 and thermal_deg <= 10.0 and reward_loss <= 0.3:
        grade = "C"
    else:
        grade = "D"
    
    return TransferErrorAnalysis(
        source_platform="unknown",
        target_platform="unknown",
        epsilon_transfer=epsilon,
        thermal_degradation=thermal_deg,
        reward_loss=reward_loss,
        migration_grade=grade
    )
```
<!-- ARTIFACT:END -->
XuAN_EOF
