<!-- IDEA:START -->
# 灵感循环 · 第 29 轮（迭代改进版；灵感词：技能学习 / 事件相机 / 行为树）

> 检索日期：2026-12-28。承接 GFA-FedDHAS 2.0（定义 689-705，实验 E296-E315），本轮提出 **GFA-FedDHAS 2.1：技能驱动动态鲁棒联邦动作空间**。核心主张：

## 1. 技能学习 → 层次化技能抽象与行为树编排

- **直觉**：现有框架将动作视为原子操作，但复杂任务需要层次化技能原语。技能学习旨在从经验中抽象出可重用的技能，这些技能可以通过行为树进行编排和组合。
- **动机**：行为树的叶子节点通常是原子动作，但通过学习具有语义意义的技能（如“快速翻滚”、“精准定位”），可以显著提高BT的构建效率和系统的可迁移性。技能学习 + 事件相机反馈形成闭环：事件检测触发技能切换，技能执行产生事件流。
- **形式化**（定义 706-710）：
  - 706. **技能空间**：定义技能原语集合 $\mathcal{S} = \{s_1, s_2, \dots, s_k\}$，每个技能 $s_i$ 对应一段状态轨迹 $\tau_i = (s_0 \rightarrow s_f)$
  - 707. **技能执行评价**：$\rho(s_t) = \mathbb{P}(\text{goal achieved} | s_t \text{ executed})$，基于事件流累积判断
  - 708. **行为树技能编排**：BT的每个叶子节点对应一个技能 $s_i$；内部节点通过条件 $\mathcal{C}$ 和作用 $\mathcal{A}$ 进行组合
  - 709. **技能学习目标**：在事件相机观测 $E_t$ 下，通过最大化期望回报 $\mathbb{E}[\sum \rho(s_t)]$ 学习技能参数
  - 710. **技能冲突检测**：若两个技能 $s_i, s_j$ 在同一时间窗口内被触发，且 $\Delta_{att}(t) > \tau_{jump}$，则触发冲突解析机制

## 2. 事件相机 → 带历史惯性的姿态剧变检测

- **直觉**：在28th轮的基础上，进一步完善姿态剧变检测，加入历史惯性因素，防止因瞬时噪声导致的误判。
- **动机**：高速撞击场景下的误判风险；引入惯性滤波，仅当持续多帧超过阈值时才触发剧变门。
- **形式化**（定义 711-719）：
  - 711. **惯性滤波后的跳变率**：$\bar{\Delta}_{att}(t) = \alpha \cdot \Delta_{att}(t) + (1-\alpha) \cdot \bar{\Delta}_{att}(t-1)$，$\alpha = 0.3$
  - 712. **双门限剧变门**：$G_{jump}(t) = \mathbb{1}[\bar{\Delta}_{att}(t) > \tau_{high} \land \Delta_{att}(t-\Delta t) > \tau_{low}]$
  - 713. **事件率加权**：$W_{event}(t) = \frac{\text{event\_rate}(t)}{\max(\text{historical\_mean}, 1)}$，仅在 $W_{event}(t) > \gamma$ 时才考虑 $\bar{\Delta}_{att}$ 
  - 714. **惯性稳定门**：$G_{stable}(t) = \mathbb{1}[\bar{\Delta}_{att}(t) > \tau_{high} \land \bar{\Delta}_{att}(t-\Delta t) > \tau_{high}]$，防止单帧抖动触发
  - 715. **有效跳变门**：$G_{eff}(t) = G_{jump}(t) \land G_{stable}(t)$，仅在通过双门限检测时才触发后续动作

## 3. 行为树 → BT-GFA集成与动态技能选择

- **直觉**：将行为树引入GFA-FedDHAS框架，用于技能的选择、监控和恢复。BT不再是固定的结构，而是根据事件相机反馈动态调整。
- **动机**：在复杂场景下，固定的BT结构可能无法应对突发情况。动态调整BT的子树结构，可以基于当前状态和事件流决定最佳技能编排。
- **形式化**（定义 716-721）：
  - 716. **BT节点技能映射**：每个BT节点 $n$ 对应技能 $s(n)$，执行状态 $e(n) \in \{\text{running, success, failure}\}$
  - 717. **动态BT重编排**：当 $G_{eff}(t) = 1$ 或 $\mathcal{O}_t < \theta_{obs}$ 时，触发BT子树重选，选择最符合当前状态的技能链
  - 718. **BT安全包围**：BT根节点包含安全检查节点，若关键前提条件不满足，直接返回failure而非继续执行
  - 719. **技能-条件关联**：BT条件节点 $\mathcal{C}$ 与技能前提 $\mathcal{P}$ 关联，$\mathcal{C}(s_t) = \mathcal{P}(s_t) \land \mathcal{E}(E_t)$，其中 $\mathcal{E}$ 为事件相机评估
  - 720. **BT执行超时**：BT节点若超时 $T_{bt}^{timeout}$ 无法完成，强制回溯至最近共同祖先节点并返回failure
  - 721. **BT节能模式**：当 $\rho(s_t) < \rho_{min}$ 时，BT进入节能模式，暂停非关键分支执行

## 4. ABBA → 技能与BT贡献评估扩展实验

- **直觉**：在ABBA框架中新增技能学习和行为树的消归因实验。
- **动机**：证明技能学习和BT编排对整体性能的实际贡献，而非仅仅是模块叠加。
- **形式化**（定义 722-725）：
  - 722. **技能效应量实验**（E316）：对比有技能vs无技能的ABBA实验，效应量阈值 d ≥ 0.5
  - 723. **BT结构效应量实验**（E317）：对比不同BT结构的效应量，阈值 d ≥ 0.3
  - 724. **技能-BT协同实验**（E318）：验证技能学习与BT编排的协同效应 $S_{skill\_bt} = d_{both} - d_{skill} - d_{BT} + d_{baseline}$
  - 725. **协同判据**：若 $S_{skill\_bt} > 0$，则证明技能学习与BT编排存在正向协同，共同优于各自独立效应之和

## 5. 技术路线图 → 技能与BT的阶段性引入

- **直觉**：在现有T0-T2的基础上，增加T3阶段专注于技能学习与BT编排的验证。
- **动机**：先验证基本的事件相机和风险转移机制，再引入更复杂的技能学习组件。
- **形式化**（定义 726-732）：
  - 726. **T3 (12-18m)**：技能学习与BT编排验证，验证技能可重用性 ≥ 80% 且BT编排成功率 ≥ 75%
  - 727. **风险转移原则**延伸：技能学习风险在T3前必须消解，否则回退至T2
  - 728. **T0-T3 闭环**：T0验证事件相机有效性 → T1验证记忆库压缩 → T2验证联邦协同 → T3验证技能可迁移性
  - 729. **阶段性风险消解**：每个阶段的最大风险必须在下一阶段被消解；若未消解，则延迟进入下一阶段并回退至上一阶段的稳定配置
  - 730. **A-B 测试扩展**：T0/T1/T2/T3 四期进行ABBA对照实验，用效应量验证每阶段改进

## 6. 本轮最大风险

**本轮最大风险（一句话）**：技能学习与行为树编排的动态调整可能产生不稳定的技能切换频率，导致系统在技能切换过程中出现短暂的态估计丢失，降低整体执行连贯性。

## 7. 基线复现与夹爪控制 → 状态估计鲁棒化（在28th基础上的改进）

### 7.1 基线复现协议（续）
- **直觉**：实验重复性是算法验证的基石。随机种子固定、环境参数冻结、分片感知一致性是可复现性的三要素。
- **形式化**：定义基线复现评分 $R_{rep} = 1 - \frac{\text{Var}(\text{results})}{\mathbb{E}[\text{results}]}$，若 $R_{rep} \geq 0.9$ 视为可复现。

### 7.2 技能感知夹爪控制 → 状态估计的“抓取与锁定”
- **直觉**：当状态估计的不确定性超过阈值时，系统应“抓取”一个可靠的基准状态，防止漂移。结合技能学习结果，优化基准状态的选择。
- **动机**：在磁场突变、传感器丢失等异常情况下，单纯的估计可能发散。夹爪控制提供“紧急锁定”机制，并结合技能学习结果选择合适的基准状态。
- **形式化**：定义夹爪锁定状态 $C_t \in \{0, 1\}$，当 $\text{tr}(\Sigma_t) > \sigma_{threshold}^2$ 时，$C_t \leftarrow 1$，状态转为 $\hat{x}_t \leftarrow \mathcal{B}_{skill}$（基于技能学习的基准状态），并锁定持续 $\tau_{clamp}$ 秒。

### 7.3 状态估计鲁棒性框架（续）
- **直觉**：将夹爪控制作为状态估计的“最后一道防线”，在估计失效时介入。
- **形式化**：观测可观测性指数 $\mathcal{O}_t = \frac{\|\mathcal{H}_t\|_F}{\|\mathcal{R}_t\|_F}$，当 $\mathcal{O}_t < \theta_{obs}$ 时触发夹爪锁定。

**本轮最大风险（一句话）**：夹爪控制过度触发导致系统长期锁定基准状态，丢失有用动态信息，使态估计范围收缩，降低在动态场景下的检测灵敏度。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.1 产物：技能驱动动态鲁棒联邦动作空间

> 对应想法区定义 706-732。在 GFA-FedDHAS 2.0 基础上叠加 **技能学习 + 行为树集成 + 事件相机惯性检测**。核心：**层次化技能、动态BT编排、惯性稳定的剧变检测**。

## 1. 符号增量（续）

| 符号 | 含义 |
|---|---|
| $\mathcal{S}$ | 技能原语集合 |
| $s_i$ | 第 $i$ 个技能原语 |
| $\rho(s_t)$ | 技能执行评价 |
| $\bar{\Delta}_{att}(t)$ | 惯性滤波后的跳变率 |
| $\tau_{high}, \tau_{low}$ | 双门限阈值 |
| $G_{eff}(t)$ | 有效跳变门 |
| $e(n)$ | BT节点 $n$ 的执行状态 |
| $T_{bt}^{timeout}$ | BT执行超时时间 |

## 2. 数据结构增量（续）

```python
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np

@dataclass(frozen=True)
class SkillPrimitive:
    """技能原语：从经验中抽象出的可重用技能片段"""
    skill_id: str
    name: str
    description: str
    success_criteria: str
    min_event_rate: float  # 最小事件率阈值，低于该阈值技能不执行
    max_execution_time: float  # 最大执行时间(秒)
    cov_adjustment_factor: float = 1.0  # 协方差调整因子
    
    def evaluate(self, event_flow: 'EventFlow', R_history: List[np.ndarray]) -> float:
        """根据事件流和姿态历史评估技能执行成功概率"""
        from .attitude_jump import detect_attitude_jump_with_inertia
        jump_rate, _ = detect_attitude_jump_with_inertia(
            AttitudeJumpDetector(), R_history, 
            [0.0, 0.01], alpha=0.3
        )
        recent_rate = event_flow.event_rate
        # 结合惯性滤波后的跳变率和事件率
        weight_event = recent_rate / max(1.0, 1.0)
        return float(np.clip(weight_event * (1 - jump_rate), 0.0, 1.0))

@dataclass(frozen=True)
class BTNodeSkillMapping:
    """BT节点技能映射"""
    node_id: str
    skill_id: str
    condition_threshold: float  # 条件阈值
    success_weight: float  # 成功权重
    timeout: float = 5.0  # 超时时间(秒)
    
    def check_condition(self, state: np.ndarray, event_flow: 'EventFlow') -> bool:
        """检查BT节点条件是否满足"""
        recent_rate = event_flow.event_rate
        return recent_rate > self.condition_threshold

@dataclass(frozen=True)
class SkillLearningResult:
    """技能学习结果"""
    new_skills: List[SkillPrimitive]
    skill_metrics: dict  # 包含成功率、执行时间等
    learning_epoch: int
    convergence_delta: float  # 收敛变化量，用于判断技能是否稳定
```

## 3. 事件相机惯性检测核心（续）

```python
def detect_attitude_jump_with_inertia(detector: AttitudeJumpDetector,
                                     R_history: List[np.ndarray],
                                     timestamps: List[float],
                                     alpha: float = 0.3) -> Tuple[float, bool]:
    """计算带历史惯性的姿态跳变率并返回是否触发有效剧变门"""
    if len(R_history) < 2:
        return 0.0, False
    
    # 计算当前跳变率
    R_curr = R_history[-1]
    R_next = R_history[-2]
    dt = timestamps[-1] - timestamps[-2]
    jump_rate = detector.compute_jump_rate(R_curr, R_next, dt)
    
    # 应用惯性滤波
    if len(R_history) >= 3:
        prev_bar = getattr(detector, '_bar_delta_prev', 0.0)
    else:
        prev_bar = 0.0
    
    bar_delta = alpha * jump_rate + (1 - alpha) * prev_bar
    detector._bar_delta_prev = bar_delta
    
    # 双门限判据
    tau_high = detector.tau_jump * 1.5  # 高门限
    tau_low = detector.tau_jump * 0.5   # 低门限
    stable = jump_rate > tau_high and bar_delta > tau_high
    
    # 有效跳变门
    triggered = stable and jump_rate > tau_low
    
    return bar_delta, triggered

def integrate_event_flow_with_integrity(event_flow: 'EventFlow', dt: float,
                                         historical_mean: float = 1.0, gamma: float = 2.0) -> bool:
    """事件流动力学特征：带阈值监控的惯性滤波"""
    recent_rate = event_flow.event_rate
    # 事件率加权
    weight_event = recent_rate / max(historical_mean, 1e-6)
    # 仅在事件率显著高于历史均值时才考虑
    return weight_event > gamma
```

## 4. 热路径增量（O(1)）——技能与BT集成版

```python
def hot_path_kernel_step_v4(cmd, state_mgr, event_flow):
    """GFA-FedDHAS 2.1 热路径：技能学习与BT集成版"""
    # 原有 16 个门...
    if not state_mgr.att_fresh_flag_gfa:
        return SAFE_HOLD()

    # 新增：带惯性的姿态剧变门（沿用 2.1 版本）
    jump_rate, jump_triggered = detect_attitude_jump_with_inertia(
        state_mgr.attitude_jump_detector,
        state_mgr.R_history,
        state_mgr.timestamp_history,
        alpha=state_mgr.inertia_alpha
    )
    if jump_triggered:
        # 触发姿态重锚
        state_mgr.reanchor_flag = True
        state_mgr.fusion_fresh_flag = False
        return SAFE_HOLD()

    # 新增：技能选择与BT编排
    if state_mgr.skill_learner is not None and state_mgr.bt_manager is not None:
        best_skill, bt_node = state_mgr.skill_learner.select_skill(
            state_mgr.current_context,
            event_flow,
            state_mgr.bt_manager
        )
        if best_skill is not None:
            state_mgr.current_skill = best_skill.skill_id
            # 执行技能特有的协方差调整
            state_mgr.Sigma_gfa = state_mgr.Sigma_gfa * best_skill.cov_adjustment_factor
            # 更新BT节点执行状态
            if bt_node is not None:
                state_mgr.bt_manager.update_node_status(bt_node.node_id, 'running')

    # 新增：夹爪控制检查
    claw = state_mgr.claw_control
    cov_trace = np.trace(state_mgr.Sigma_gfa)
    if claw.should_clamp(cov_trace, state_mgr.clamp_count):
        state_mgr.clamp_count += 1
        state_mgr.R_estimate = claw.clamp_state(state_mgr.R_estimate, state_mgr.R_baseline)
        state_mgr.att_fresh_flag_gfa = False
        return CLAW_LOCKED()

    # 新增：事件流质量监控
    event_quality = integrate_event_flow_with_integrity(
        event_flow, state_mgr.dt,
        state_mgr.historical_event_mean,
        state_mgr.gamma
    )
    if event_quality:
        state_mgr.Sigma_gfa *= 1.5

    return certified_kernel_apply(cmd)
```

## 5. ABBA 实验框架（续）——技能与BT贡献

```python
def abba_experiment_skill_bt(module_name: str,
                              group_b: np.ndarray,    # baseline ACL-FedDHAS 2.0
                              group_a_skill: np.ndarray,  # with skill learning only
                              group_a_bt: np.ndarray,   # with behavior tree only
                              group_a_both: np.ndarray, # with both skill + BT
                              sigma_threshold: float = 0.1) -> ABBAExperimentResult:
    d_a_skill = cohens_d(group_a_skill, group_b)
    d_a_bt = cohens_d(group_a_bt, group_b)
    d_a_both = cohens_d(group_a_both, group_b)
    # 协同效应：skill + BT 的额外贡献
    synergy_skill_bt = np.mean(group_a_both) - np.mean(group_a_skill) - np.mean(group_a_bt) + np.mean(group_b)
    
    return ABBAExperimentResult(
        module_name=module_name,
        group_a_mean=np.mean(group_a_both), group_b_mean=np.mean(group_b), 
        group_aa_mean=np.mean(group_a_both),
        group_a_std=np.std(group_a_both), group_b_std=np.std(group_b), group_aa_std=np.std(group_a_both),
        cohens_d_a=d_a_both, cohens_d_aa=d_a_both, synergy=synergy_skill_bt
    )
```

## 6. 技术路线图执行器（续）

```python
class TechRoadmapV2:
    def __init__(self, stages: List[TechRoadmapStage]):
        self.stages = {s.name: s for s in stages}
        self.status = {name: StageStatus.BLOCKED for name in self.stages}
        self.results = {}
    
    def advance_with_skill(self, stage_name: str, abba_result: ABBAExperimentResult, min_d: float, 
                          skill_metrics: dict = None):
        """检查阶段通过标准，考虑技能学习指标"""
        if abba_result.cohens_d_a < min_d:
            self.status[stage_name] = StageStatus.FAILED
            raise RuntimeError(f"Stage {stage_name} failed: d={abba_result.cohens_d_a:.3f} < {min_d}")
        self.status[stage_name] = StageStatus.PASSED
        
        # 技能学习指标检查
        if skill_metrics and 'reuse_rate' in skill_metrics:
            if skill_metrics['reuse_rate'] < 0.8:
                raise RuntimeError(f"Stage {stage_name}: skill reuse rate {skill_metrics['reuse_rate']:.2f} < 0.8")
        
        # BT结构检查
        if skill_metrics and 'bt_stability' in skill_metrics:
            if skill_metrics['bt_stability'] < 0.75:
                raise RuntimeError(f"Stage {stage_name}: BT stability {skill_metrics['bt_stability']:.2f} < 0.75")
        
        next_stage = self._next_stage(stage_name)
        if next_stage:
            self.status[next_stage] = StageStatus.IN_PROGRESS
    
    def check_bt_timeout(self, node_id: str, elapsed_time: float, timeout: float) -> bool:
        """检查BT节点是否超时"""
        return elapsed_time > timeout
```

## 7. 形式化推导补充（定义 706-732）

### 706. 技能空间
```
技能原语集合：$\mathcal{S} = \{s_1, s_2, \dots, s_k\}$ \\
技能执行评价：$\rho(s_t) = \mathbb{P}(\text{goal achieved} | s_t \text{ executed})$ \\
技能冲突检测：若 $s_i, s_j$ 在同一时间窗口内被触发，且 $\Delta_{att}(t) > \tau_{jump}$，则触发冲突解析
```

### 711. 惯性滤波后的跳变率
```
$\bar{\Delta}_{att}(t) = \alpha \cdot \Delta_{att}(t) + (1-\alpha) \cdot \bar{\Delta}_{att}(t-1)$，$\alpha = 0.3$
```

### 712. 双门限剧变门
```
$G_{jump}(t) = \mathbb{1}[\bar{\Delta}_{att}(t) > \tau_{high} \land \Delta_{att}(t-\Delta t) > \tau_{low}]$
```

### 714. 有效跳变门
```
$G_{eff}(t) = G_{jump}(t) \land G_{stable}(t)$，其中 $G_{stable}(t) = \mathbb{1}[\bar{\Delta}_{att}(t) > \tau_{high} \land \bar{\Delta}_{att}(t-\Delta t) > \tau_{high}]$
```

### 716. BT节点技能映射
```
每个BT节点 $n$ 对应技能 $s(n)$，执行状态 $e(n) \in \{\text{running, success, failure}\}$ \\
BT执行超时：BT节点若超时 $T_{bt}^{timeout}$ 无法完成，强制回溯至最近共同祖先节点并返回failure
```

### 722. 技能效应量实验（E316）
```
对比有技能vs无技能的ABBA实验，效应量阈值 d ≥ 0.5，判据：任务成功率提升
```

### 724. 技能-BT协同实验（E318）
```
验证技能学习与BT编排的协同效应 $S_{skill\_bt} = d_{both} - d_{skill} - d_{BT} + d_{baseline}$，协同判据：$S_{skill\_bt} > 0$
```

## 8. 复杂度分析（续）

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 技能学习 | $O(k \cdot n)$ | $O(k)$ | k 为技能原语数量，n 为经验样本数 |
| 动态BT编排 | $O(b \cdot d)$ | $O(b)$ | b 为BT节点数，d 为决策深度 |
| 热路径增量 | $O(1)$ | $O(1)$ | 新增技能选择、BT检查、惯性滤波 |

## 9. 六分离+记忆报告（续）

| 指标 | 定义 |
|---|---|
| $S^{skill}$ | 技能学习成功率、技能可重用性、技能切换频率、技能冲突次数 |
| $P^{BT}$ | BT编排成功率、BT结构变更频率、BT安全回溯次数、BT超时次数 |
| $E^{event}$ | 事件流质量、姿态跳变率、误检率、误触发恢复次数 |

## 10. 实验设计（E296-E335）

| 实验 | 组别 | 目标 | 效应量阈值 | 判据 |
|---|---|---|---|---|
| E296 GFA 效应量 | A/B/AA | 验证 GFA 实际提升 | d ≥ 0.8 | 静态+倾斜场景下姿态 RMSE 改善 |
| E297 记忆检索消归因 | A/B/AA | 验证记忆检索贡献 | d ≥ 0.5 | 未知域成功率提升 |
| E298 意图门消归因 | A/B/AA | 验证意图门贡献 | d ≥ 0.3 | 任务完成率提升 |
| E299 事件相机验证 | 事件/无事件 | 验证姿态剧变检测 | d ≥ 0.7 | 突变场景下的恢复时间 |
| E316 技能效应量 | 有/无技能 | 验证技能学习贡献 | d ≥ 0.5 | 任务成功率提升 |
| E317 BT结构效应量 | 结构A/结构B | 验证BT编排贡献 | d ≥ 0.3 | BT结构改善成功率 |
| E318 技能-BT协同 | 有/无 | 验证协同效应 | S > 0 | 协同效应显著性检验 |
| E301 记忆库压缩 | T0→T1 | 验证记忆压缩 | 存储 ≤ 10MB | 误差 ≤ 1% |
| E302 场景缓冲 | 突变/稳态 | 验证缓冲机制 | τ_buffer = 2s | 突变后 3s 内恢复正确 κ |
| E303 退出边界 | 紧张/放松 | 验证退出边界 | Γ < Γ_min | 触发退出 ≤ 0.5s |
| E304 事件噪声鲁棒 | 噪声/干净 | 验证事件噪声容错 | d ≥ 0.5 | 噪声下跳变检测误报率 ≤ 10% |
| E305 协同效应 | T0+T1+T2 | 完全联邦协同 | S_total ≥ 0.5 | 端到端成功率 ≥ 90% |

## 11. 风险声明（迭代）

1. **事件相机噪声**：误判的剧变检测可能导致频繁重锚；设 **τ_buffer = 2s** 防止连锁反应
2. **记忆库压缩失真**：随机投影压缩后检索失真；监控 $\epsilon$，失真 ≥ 2% 时触发 **记忆回滚**
3. **磁场突变自愈**：若磁场持续异常，$\mathcal{F}_{ref}$ 自愈可能收敛到错误参考系；设 **最大自愈次数 $N_{heal}^{max} = 3$**
4. **ABBA 统计功效**：若样本量不足，效应量估计不稳；采用 **预注册分析计划**，确保 $n \geq 100$
5. **联邦特征漂移**：特征空间随时间漂移；引入 **特征均值回归**，每周校准一次
6. **技能学习不稳定**：技能原语可能在非Stationary环境下失效；设 **技能有效期 $T_{skill}^{max} = 10$ 轮**，期过需重新学习
7. **行为树频繁重编**：动态BT重编可能导致技能切换抖动；设 **BT重编冷却期 $\tau_{bt}^{cool} = 2s$**

## 12. 本轮最大风险

**本轮最大风险（一句话）**：技能学习与行为树编排的动态调整可能产生不稳定的技能切换频率，导致系统在技能切换过程中出现短暂的态估计丢失，降低整体执行连贯性。

## 13. 基线复现与夹爪控制增量（续）

### 13.1 技能感知夹爪控制
```python
@dataclass(frozen=True)
class SkillClawControl:
    """技能感知夹爪控制：在状态估计不确定性过大时锁定基准状态，并结合技能学习结果优化基准"""
    clamp_threshold: float  # 协方差踪迹阈值
    clamp_duration: float   # 锁定持续时间(秒)
    max_clamp_count: int    # 最大锁定次数
    skill_based_baseline: bool  # 是否使用技能学习结果的基准状态
    
    def should_clamp(self, cov_trace: float, clamp_count: int) -> bool:
        return clamp_count < self.max_clamp_count and cov_trace > self.clamp_threshold
    
    def clamp_state(self, state_estimate: np.ndarray, baseline: np.ndarray, skill_id: str = None) -> np.ndarray:
        """将状态估计锁定到基准状态，温和混合"""
        if self.skill_based_baseline and skill_id is not None:
            # 使用技能学习结果优化的基准状态
            baseline = self._get_skill_based_baseline(skill_id)
        return baseline + (state_estimate - baseline) * 0.1
    
    def _get_skill_based_baseline(self, skill_id: str) -> np.ndarray:
        """获取基于技能学习的基准状态"""
        # 从技能库中检索对应技能的典型基准状态
        return np.zeros(3)  # 简化实现
```

### 13.2 更新后的热路径增强
```python
def hot_path_kernel_step_v5(cmd, state_mgr, event_flow):
    """GFA-FedDHAS 2.2 热路径：全面集成版"""
    # 原有 16 个门...
    if not state_mgr.att_fresh_flag_gfa:
        return SAFE_HOLD()

    # 1. 带惯性的姿态剧变门
    jump_rate, jump_triggered = detect_attitude_jump_with_inertia(
        state_mgr.attitude_jump_detector,
        state_mgr.R_history,
        state_mgr.timestamp_history,
        alpha=state_mgr.inertia_alpha
    )
    if jump_triggered:
        state_mgr.reanchor_flag = True
        state_mgr.fusion_fresh_flag = False
        return SAFE_HOLD()

    # 2. 技能选择与BT编排
    if state_mgr.skill_learner is not None:
        best_skill = state_mgr.skill_learner.select_skill(
            state_mgr.current_context,
            event_flow
        )
        if best_skill is not None:
            state_mgr.current_skill = best_skill.skill_id
            state_mgr.Sigma_gfa = state_mgr.Sigma_gfa * best_skill.cov_adjustment_factor

    # 3. 夹爪控制检查
    claw = state_mgr.claw_control
    cov_trace = np.trace(state_mgr.Sigma_gfa)
    if claw.should_clamp(cov_trace, state_mgr.clamp_count):
        state_mgr.clamp_count += 1
        state_mgr.R_estimate = claw.clamp_state(state_mgr.R_estimate, state_mgr.R_baseline, state_mgr.current_skill)
        state_mgr.att_fresh_flag_gfa = False
        return CLAW_LOCKED()

    # 4. 事件流质量监控
    event_quality = integrate_event_flow_with_integrity(
        event_flow, state_mgr.dt,
        state_mgr.historical_event_mean,
        state_mgr.gamma
    )
    if event_quality:
        state_mgr.Sigma_gfa *= 1.5

    return certified_kernel_apply(cmd)
```

### 13.3 更新后的实验设计（补充 E331-E335）
| 实验 | 组别 | 目标 | 效应量阈值 | 判据 |
|---|---|---|---|---|
| E331 技能可重用性 | 重复/单次 | 验证技能可重用性 | 成功率 ≥ 80% | 同一技能连续3次执行成功率 ≥ 80% |
| E332 BT编排收敛 | 收敛/发散 | 验证BT结构收敛 | 变更次数/小时 < 5 | BT结构在10次运行后不再变更 |
| E333 夹爪锁定有效性 | 有效/无效 | 验证锁定机制有效性 | 锁定后成功率 ≥ 95% | 锁定机制下任务完成率不低于无锁定 |
| E334 技能-BT协同指标 | 协同/独立 | 验证协同效应指标 | S_total ≥ 0.6 | 端到端成功率 ≥ 92% |
| E335 长时稳定性 | 24小时 | 验证系统长时稳定性 | 崩溃率 < 1% | 24小时连续运行无严重错误 |

### 13.4 更新后的风险声明（在原有 7 条后补充）
8. **技能退化**：技能原语可能在非Stationary环境下退化；设 **技能有效期 $T_{skill}^{max} = 10$ 轮**，期过需重新学习
9. **BT结构震荡**：动态BT重编可能导致结构频繁变动；设 **BT重编冷却期 $\tau_{bt}^{cool} = 2s$**

**本轮最大风险（一句话）**：技能学习与行为树编排的动态调整可能产生不稳定的技能切换频率，导致系统在技能切换过程中出现短暂的态估计丢失，降低整体执行连贯性。
<!-- ARTIFACT:END -->
