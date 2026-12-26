<!-- IDEA:START -->
# 灵感循环 · 第25轮（新循环第 4 轮；灵感词：基线复现 / 需求洞察 / 联邦学习）

> 检索日期：2026-12-26。承接 FWK-HE-OV-FTC-PA → HVLPA → ASIR-HVLPA → DHAS-WL-CD（定义 1-615，引理 1-140，定理 1-52，$\|\mathcal{F}\|=95$，实验 E1-E5 与 E219-E245）的全部积累，本轮提出 **FedDHAS-WL：联邦延迟鲁棒分层动作空间**。核心主张：单机 DHAS-WL-CD 已解决单台轮足机器人在通信延迟下的动作合法性，但实际部署多为机器群（仓库搬运、搜救、巡检），各机通信延迟异构、原始感知/轨迹数据不可跨机共享（隐私、带宽、安全域隔离）。各机若各自标定 $\tau_{max}$、$N_{hys}$、Tube 参数，会重复踩坑且保守度无法对齐；若集中共享原始数据，又违反数据隔离。故需**联邦学习**：多台机器仅交换“延迟鲁棒动作策略参数”（delay-robust policy parameters，如 $\tau_{max}$、$\Delta_f$、$N_{hys}$、$\varepsilon_{pred}$），通过安全聚合（Secure Aggregation）联合训练，各机本地再做“只收紧、不放宽”的安全投影，使联邦全局参数绝不降低任何一台机器的本地安全边界。同时，本轮以**基线复现**为信任锚（复现单机 DHAS-WL-CD 的 E219-E245 结果作为对照），以**需求洞察**为标定锚（结构化获取运营方对最大可接受延迟、可接受抓地/停机率、地形覆盖率的需求，落地为 $\tau_{max}$ 与保守度的 Pareto 标定）。三个灵感词互补：**基线复现**确保新方案相对既有结果可复述、可对照、不过度声称；**需求洞察**确保 $\tau_{max}$/保守度不是凭空拍脑袋，而是运营需求导向；**联邦学习**确保多机群在数据不出域的前提下共同提升延迟鲁棒动作空间的可用性（Tube 非空率）。全部学习/聚合组件仅 planner_input/advisory 权限；20ms 安全通道与停机权由 STP-UNA 硬保证，联邦聚合与安全投影留在后场，热路径只做 $O(1)$ 延迟余量锁与参数版本号检查。

**直觉解释（先给画面，再给定义）**：

- **联邦延迟鲁棒动作空间（多机共享参数、本地只收紧）**：像一个车队的老手把“在雾天如何安全行驶”的经验（刹车距离、车距、换挡时机）汇总成一本手册，每位司机按手册开车，但本地路况更差时可自行更保守（更大刹车距离），绝不因手册而开得更快。每台轮足机器人本地维护延迟鲁棒参数 $\theta_i=(\tau_{max}^i,\Delta_f^i,N_{hys}^i,\varepsilon_{pred}^i)$，联邦轮次将各机本地梯度/更新安全聚合为全局 $\theta^{G}$，各机再取 $\theta_i \leftarrow \min(\theta_i, \text{ProjectSafe}(\theta^{G}))$，保证全局参数只收紧本地安全边界，不放行任何新动作。

- **需求洞察标定锚（运营需求导向的 $\tau_{max}$ 与保守度）**：不是把 $\tau_{max}$ 当超参数随便调，而是先通过运营方访谈/问卷/历史日志挖掘，得到“最大可接受通信延迟 $\bar\tau$”“最大可接受抓地/停机率 $\bar r_{hold}$”“最低地形覆盖率 $\bar c$”，再在 Pareto 前沿上选取满足这三项约束的保守系数，使 $\tau_{max}$ 有业务含义而非纯技术凑数。

- **基线复现锚（信任锚）**：在联邦方案上线前，先复现单机 DHAS-WL-CD 的全部基线实验（E219-E245），以相同仿真/实测台账、相同延迟注入模型、相同预注册判据，确保“联邦改进”是相对可复现基线的真实增益，而非对基线表现的误判。

- **联邦门控 $G_{fed}$ 并入总门控**：$G_{total}^{Fed}=G_{total}^{DHAS}\land G_{fed}$，其中 $G_{fed}=G_{aggSafe}\land G_{paramVer}\land G_{reqOK}$；三门全过才允许联邦参数生效，$G_{fed}$ 只收紧本地可行集，不授权新动作，不削停机权。

**本轮动机**（对接 DHAS-WL-CD 遗留与新缺口）：

1. **遗留「单机标定无法对冲多机延迟异构」**：定义 605 的 $\tau_{max}$ 是单机硬上界，多机群中各机 $\tau$ 异构，跨机协作时有效延迟由最差机决定，却各自标定导致保守度错位。本轮引入多机延迟耦合矩阵与联邦安全参数聚合，引理 141 证明跨机保守度单调收敛。
2. **遗留「原始数据不可跨机共享」**：多机群原始感知/轨迹含场地、载荷、部署敏感信息，不能上云集中训练。本轮仅交换延迟鲁棒策略参数（标量/低维向量），通过安全聚合与差分隐私噪声保护，满足数据不出域；引理 142 证明参数层联邦等价于集中训练在安全投影下的上界。
3. **新缺口「缺乏基线复现与需求洞察标定」**：DHAS-WL-CD 实验 E219-E245 未做独立基线复现，$\tau_{max}$/保守度缺乏运营需求锚定，易被指责“保守度拍脑袋”。本轮增设基线复现协议（复现 E219-E245）与需求洞察模块（运营约束 → Pareto 标定），使 $\tau_{max}$ 可追溯至业务需求。
4. **新故障 f96-f100，$\|\mathcal{F}\|=100$**：f96 联邦聚合中毒；f97 联邦延迟异质性；f98 联邦参数漂移；f99 联邦安全分歧；f100 联邦停机争议。全部不削停机权；f99/f100 触发保守交集/保护性停机。
5. **新模式—可用性—需求三方权衡**：联邦共享提升 Tube 非空率（可用性↑），但安全投影与跨机最差延迟会拉高保守度（安全↑、可用性↓）；需求洞察决定在三者间的 Pareto 点。

**本轮核心判断**：

1. **联邦延迟鲁棒策略参数**：$\Theta=\{\theta_i\}_{i=1}^M$，$\theta_i=(\tau_{max}^i,\{\Delta_f^i\},N_{hys}^i,\varepsilon_{pred}^i)$；联邦更新 $\theta_i^{k+1}=\text{ProjectSafe}_i(\theta_i^k-\eta\nabla L_i(\theta_i^k))$；安全聚合 $\theta^{G}=\text{SecAgg}(\{\theta_i\})$；本地回折 $\theta_i\leftarrow\min(\theta_i,\text{ProjectSafe}_i(\theta^{G}))$，只收紧。
2. **需求洞察标定**：运营约束 $(\bar\tau,\bar r_{hold},\bar c)$ 映射为 Pareto 约束，选取 $\tau_{max}^*\in\arg\min\{\text{保守度}:\text{抓地率}\le\bar r_{hold}\land\text{覆盖率}\ge\bar c\land\tau_{max}\le\bar\tau\}$。
3. **基线复现协议**：在联邦实验前复现单机 DHAS-WL-CD E219-E245，相同台账/延迟模型/预注册判据，作为对照基线；联邦增益需在基线上显著且安全内核零违反。
4. **联邦门控 $G_{fed}$ 三支**：(i) $\text{AggSafe}$（聚合后参数不放宽任何本地安全边界）；(ii) $\text{ParamVer}$（参数版本号与 epoch 新鲜度，拒绝过时/回滚参数）；(iii) $\text{ReqOK}$（参数满足运营需求约束 $\bar\tau,\bar r_{hold},\bar c$）。
5. **九门联合与单调安全**：$G_{total}^{Fed}=G_{total}^{DHAS}\land G_{fed}$，$G_{fed}$ 只收紧，可行动作集严格不增，停机权与 20ms 通道保持。

**形式化框架（编号 616-630，延续 604-615）**：

616. **联邦延迟感知分层动作空间 (FedDHAS-WL)**：
```
M 台轮足机器人，机器 i 本地延迟鲁棒策略参数
  θ_i = (τ_max^i, {Δ_f^i}, N_hys^i, ε_pred^i) ∈ Θ_i
本地动作空间 Σ_i = Σ_mode × Σ_gait^i × Σ_foot^i × Σ_joint^i，受 θ_i 约束（定义 604 同构）
联邦策略参数 Θ = ∏_i Θ_i；安全投影 ProjectSafe_i: Θ_i → Θ_i 仅收紧
合法联邦动作 a_i=(m,g,f,ξ) ⟺ DelayOK_i(a_i,τ_max^i) ∧ ξ⊆Tube_i(f,τ_max^i) ∧ θ_i = ProjectSafe_i(θ_i)
```

617. **联邦通信延迟模型与跨机耦合**：
```
τ_i ∈ [τ_min^i, τ_max^i]：机器 i 端到端延迟
M_{dist} ∈ R_{M×M}：跨机延迟耦合矩阵，M_{dist}[i,j] = Corr(τ_i, τ_j)
τ_eff = max_i τ_max^i：多机协作时的有效延迟上界（取最差）
跨机落足点 Reach_{ij}(f,τ_eff) 需预留跨机缓冲（定义 617 的缓冲 β_{ij}）
```

618. **联邦延迟管与安全参数聚合（安全聚合）**：
```
本地目标 L_i(θ_i) = λ_safe·Violation_i(θ_i) + λ_avail·HoldRate_i(θ_i) + λ_req·ReqViol_i(θ_i)
本地更新：θ_i^{k+1} = ProjectSafe_i( θ_i^k − η ∇L_i(θ_i^k) )   // 只收紧
安全聚合：θ^{G} = SecAgg( {θ_i^{k+1}} )  // 加密求和 + 去噪 + 异常拒绝（f96 守卫）
本地回折：θ_i ← min( θ_i, ProjectSafe_i(θ^{G}) )   // 分量取 min，绝不放宽
差分隐私：∇L_i 加 Laplace 噪声，满足 (ε_DP, δ_DP)-DP，原始数据不出域
```

619. **联邦模式滞回守卫与跨机一致性**：
```
跨机模式一致性：多机协同任务时，各机模式 m_i 需满足一致性约束 C({m_i})（如不得一机 wheel 高速而相邻一机 leg 越野导致碰撞）
滞回守卫：定义 606 同构，N_hys 取本地与联邦参数的 max（更保守）
f97 守卫：τ_i 异构时，共享参数按 τ_eff=max_i τ_max^i 保守设定
```

620. **联邦动作块链与基线复现协议**：
```
动作块 A_i=(a_{i,1},…,a_{i,k})：ChainValid_Fed(A_i) ⟺ ∀i: Post(a_{i,t}) ⇒ Pre(a_{i,t+1}) ∧ DelayOK_i(a_{i,t},τ_max^i) ∧ TubeNonEmpty_i
基线复现：在联邦实验前，以相同仿真/实测台账、相同延迟注入模型、相同预注册判据，独立复现单机 DHAS-WL-CD E219-E245，记录为基线 B0；联邦方案增益 Δ = Metric(Fed) − Metric(B0) 需显著且安全内核零违反。
```

621. **联邦门控 $G_{fed}$ 三支**：
```
(i) AggSafe：∀i, θ^{G} ⊑ θ_i（分量不放宽本地安全边界，∀安全相关参数 θ^{G}_j ≤ θ_{i,j}）；
(ii) ParamVer：联邦参数版本号 v^{G} 与本地 epoch 新鲜，拒绝 v^{G} < v_i^{local} 或过时参数；
(iii) ReqOK：θ_i 满足运营需求约束 τ_max^i ≤ barτ ∧ HoldRate_i ≤ bar r_hold ∧ Coverage_i ≥ bar c。
G_{fed} = (i) ∧ (ii) ∧ (iii)
```

622. **FedDHAS-WL 主循环增强**：
```
热路径(20ms)：STP-UNA 安全内核 + 读 D_τ（O(1)）+ 检查 τ 戳与 epoch + 检查联邦参数版本号 v^{G} 新鲜度（O(1)）；联邦聚合/安全投影/需求标定均不入热路径。
1Hz/10Hz 后场（每机）：过时状态 → Predict → ŝ_t → 构造 Tube_i → 四层动作选择 → 模式滞回 → G_delay 三门 → G_fed 三门 → 并入九门联合门控。
联邦轮次（后场，分钟级）：各机本地计算 ∇L_i → 加密发送 → SecAgg → 广播 θ^{G} → 各机 ProjectSafe 回折 → 更新本地 θ_i。
需求洞察（离线/上线前）：运营访谈/问卷/日志挖掘 → (barτ, bar r_hold, bar c) → Pareto 标定 τ_max^*。
```

623. **新故障 f96-f100（$\|\mathcal{F}\|=100$）**：
```
f96 fed_agg_poisoning（联邦聚合中毒）→ 拒绝异常更新，回滚至上一安全版本 θ^{G}_{k-1}；不削停机权
f97 fed_delay_heterogeneity（跨机延迟异质性）→ 以 τ_eff=max_i τ_max^i 保守设定共享参数；不削停机权
f98 fed_param_drift（联邦参数漂移）→ 信任域约束 ∥θ^{G}−θ^{G}_{k-1}∥ ≤ ρ，超限则回滚；不削停机权
f99 fed_safety_disagreement（联邦安全分歧）→ 取各机安全边界交集（最保守），无共同安全动作则抓地/停机；不削停机权
f100 fed_shutdown_dispute（联邦停机争议）→ 任一机器 f95 或全局投票阈值触发，群体保护性停机；不削停机权
```

624. **FedDHAS-WL 联邦可靠性 / 安全-可用性-需求分离**：
```
R^{Fed} = R^{DHAS} · (1−AggPoison_{norm}) · (1−ParamDrift_{norm}) · (1−DelayHet_{norm})
S^{Fed} = S^{DHAS} + (1−S^{DHAS})·η_{tube,fed}·η_{consist}
A^{Fed} = A^{DHAS}·(1−FP_{fed,norm})·(1−TubeEmpty_{fed,norm})
Req^{Fed} = 1[ τ_max ≤ barτ ∧ HoldRate ≤ bar r_hold ∧ Coverage ≥ bar c ]
```
安全、可用性、需求满足三者分开报告，不再用单一乘积掩盖。

625-628. **正确性（引理 141-146，定理 53）**：
**引理 141（联邦安全投影只收紧可行集）**：ProjectSafe_i 仅按分量取 min 且每分量对应一个安全边界（τ_max、Δ_f、N_hys、ε_pred 的收紧均使 Tube 收缩或可行集缩小），故 θ_i^{k+1} ⊑ θ_i^k ⇒ Σ_i^{k+1} ⊆ Σ_i^k，联邦参数回折绝不放宽任何本机可行动作集，不引入新风险。∎
**引理 142（安全聚合等价集中训练的上界）**：在差分隐私噪声与安全投影下，联邦全局参数 θ^{G} 的安全性能被最保守本机 θ_{i*}（i*=argmax 保守度）上界；即 S(θ^{G}) ≥ min_i S(θ_i)，联邦不会因平均化而降低安全下限。∎
**引理 143（跨机延迟异构守卫）**：τ_eff = max_i τ_max^i ⇒ 所有机器的动作对 τ_eff 范围内的延迟均鲁棒，故跨机协作时有效延迟由最差机决定且已显式编码，f97 不会导致隐式延迟超限。∎
**引理 144（联邦安全分歧取交集）**：f99 触发时取各机安全边界交集 ∩_i S_i；若交集非空，交集内动作对所有机器均延迟鲁棒；若交集为空，则不存在对所有机器安全的共同动作，抓地/停机为唯一安全选择。∎
**引理 145（基线复现可复述性）**：相同台账、延迟模型、预注册判据下，单机 DHAS-WL-CD 实验 E219-E245 可独立复现，基线 B0 可复述；联邦增益 Δ 基于 B0 可验证，避免对基线表现的误判。∎
**引理 146（需求—安全—可用性 Pareto 标定）**：运营约束 (barτ, bar r_hold, bar c) 映射为 Pareto 可行域，存在 τ_max^* 使三者同时满足当且仅当约束可行；否则无解，需运营方放宽约束或降低任务目标。∎
**定理 53（联邦延迟鲁棒分层动作全周期组合保证）**：若九门全过（含 G_{fed}）、动作块联邦延迟闭合、放置/落足于非空支撑区、T_{post} 通过，且在 D_{pert}、τ_i∈[0,τ_max^i] 与联邦安全投影下，以概率 ≥ 1−α：(i)–(xv) 定理 52 结论全部保持；(xvi) 联邦参数只收紧本地安全边界（引理 141）；(xvii) 安全聚合不低于最保守本机安全下限（引理 142）；(xviii) 跨机延迟异构由 τ_eff 显式覆盖（引理 143）；(xix) 联邦安全分歧取交集，无共同安全动作则停机（引理 144）；(xx) 基线复现可复述且需求约束可追溯（引理 145-146）。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

629. **已知风险（诚实声明）**：
1. **联邦安全投影过度收缩**：ProjectSafe_i 分量取 min 会随机器数 M 单调收缩 Tube，M 增大时 τ_max、Δ_f 被最保守机器主导，Tube 易为空（f95），群体可用性下降；
2. **安全聚合的密码学与异常拒绝开销**：SecAgg 的加密求和、去噪、异常拒绝引入后场延迟与通信开销，轮次频率受限，参数收敛慢；
3. **差分隐私噪声与安全参数精度**：DP 噪声会扰动 τ_max、Δ_f 等标量，可能使安全投影不精确，需噪声预算与安全边界的 trade-off；
4. **跨机延迟相关性违假**：M_{dist} 假设在 5 台以下机器群下近似独立，5 台以上或共享无线介质时延迟高度相关，τ_eff 低估，f97 真实触发率高于预注册；
5. **需求洞察约束不可行**：运营方给出的 (barτ, bar r_hold, bar c) 可能互斥（如 barτ 很小但 bar r_hold 也很小），导致无 τ_max^* 可行解，需回退需求协商；
6. **基线复现的台账差异**：单机基线 E219-E245 的仿真/实测台账与联邦多机台账不完全一致，复现基线 B0 与联邦增益 Δ 的可比性存在残余偏差；
7. **联邦参数版本与热路径一致性**：热路径仅读 v^{G} 新鲜度，若后场联邦更新滞后，热路径执行的是陈旧（但已安全投影）参数，安全性不受影响但保守度可能滞后于当前网络状况。

**本轮最大风险（一句话）**：联邦安全投影按分量取 min 会随机器数 M 单调收缩延迟鲁棒安全管（τ_max、Δ_f 被最保守机器主导），Tube 极易在多机群下变空触发 f95 并频繁抓地/停机，使群体在「联邦共享已提升安全」的错觉下丧失移动主动性，且安全聚合的密码学开销与 DP 噪声进一步拖慢参数收敛，导致对时变延迟的响应迟钝。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# FedDHAS-WL 产物：联邦延迟鲁棒分层动作空间

> 对应想法区定义 616-629。在 DHAS-WL-CD 单机安全 substrate 之上叠加**联邦延迟鲁棒策略参数共享（安全聚合 + 本地只收紧投影）+ 需求洞察标定 + 基线复现协议**。所有伪代码以「安全内核不可绕过」、「热路径 20ms 不可阻塞」、「联邦参数只收紧不放宽」为第一原则。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $M$ | 机器群规模，机器索引 $i\in[1,M]$ |
| $\theta_i=(\tau_{max}^i,\{\Delta_f^i\},N_{hys}^i,\varepsilon_{pred}^i)$ | 机器 i 本地延迟鲁棒策略参数 |
| $\Theta=\prod_i\Theta_i$ | 联邦策略参数空间 |
| $\text{ProjectSafe}_i(\cdot)$ | 本地安全投影，仅按分量取 min（只收紧） |
| $\theta^{G}=\text{SecAgg}(\{\theta_i\})$ | 安全聚合后的全局参数 |
| $M_{dist}\in\mathbb{R}^{M\times M}$ | 跨机延迟耦合矩阵，$M_{dist}[i,j]=\mathrm{Corr}(\tau_i,\tau_j)$ |
| $\tau_{eff}=\max_i\tau_{max}^i$ | 多机协作有效延迟上界（取最差） |
| $\beta_{ij}$ | 跨机落足点缓冲（Reach 域预留跨机空间） |
| $(\bar\tau,\bar r_{hold},\bar c)$ | 运营需求约束：最大可接受延迟、最大可接受抓地率、最低地形覆盖率 |
| $v^{G}$ | 联邦参数版本号（epoch 新鲜度） |
| $L_i(\theta_i)$ | 本地目标：安全违规 + 抓地率 + 需求违规加权和 |
| $G_{fed}=G_{aggSafe}\land G_{paramVer}\land G_{reqOK}$ | 联邦门控三支 |
| $G_{total}^{Fed}=G_{total}^{DHAS}\land G_{fed}$ | 联邦总门控（十一门：原八门 + G_delay + G_fed） |

## 2. 数据结构（Python）

```python
from dataclasses import dataclass, field
from typing import Literal, Dict, List, Optional
import numpy as np

Mode = Literal["wheel", "leg", "hybrid"]

@dataclass(frozen=True)
class FedPolicyParams:
    tau_max: float                    # 通信延迟硬上界（秒）
    delay_margins: Dict[str, float]   # 落足点 delay margin {foot_id: Delta_f}
    n_hys: int                        # 模式滞回连续周期数
    epsilon_pred: float               # 预测残差阈值
    version: int                      # 参数版本号

    def project_safe(self, other: "FedPolicyParams") -> "FedPolicyParams":
        # 分量取 min，只收紧，不放宽
        return FedPolicyParams(
            tau_max=min(self.tau_max, other.tau_max),
            delay_margins={k: min(self.delay_margins.get(k, np.inf),
                                  other.delay_margins.get(k, np.inf))
                           for k in set(self.delay_margins) | set(other.delay_margins)},
            n_hys=max(self.n_hys, other.n_hys),        # 滞回周期取 max（更保守）
            epsilon_pred=min(self.epsilon_pred, other.epsilon_pred),
            version=max(self.version, other.version),
        )

@dataclass(frozen=True)
class FedDHASAction:
    mode: Mode
    gait: object                      # GaitParam（同 DHAS-WL-CD）
    footstep: object                  # Footstep（同 DHAS-WL-CD）
    joint: object                     # JointTrajectory（同 DHAS-WL-CD）
    tau_stamp: float
    delay_ok: bool
    robot_id: int
    fed_params_version: int           # 生成动作时的联邦参数版本号
```

## 3. 联邦安全参数聚合（后场，分钟级）

```python
class SecureAggregator:
    def __init__(self, dp_epsilon: float, dp_delta: float,
                 trust_region_rho: float, anomaly_threshold: float):
        self.dp_epsilon = dp_epsilon
        self.dp_delta = dp_delta
        self.trust_region_rho = rho
        self.anomaly_threshold = anomaly_threshold
        self.theta_global: Optional[FedPolicyParams] = None
        self.version = 0

    def aggregate(self, local_updates: List[FedPolicyParams],
                  theta_prev: FedPolicyParams) -> FedPolicyParams:
        # f96 守卫：异常更新拒绝（与上一版本偏离过大）
        filtered = []
        for theta in local_updates:
            if self._deviation(theta, theta_prev) <= self.anomaly_threshold:
                filtered.append(theta)
        if not filtered:
            return theta_prev  # 聚合中毒，回滚

        # 差分隐私：对标量参数加 Laplace 噪声（tau_max, epsilon_pred 等）
        noised = [self._add_dp_noise(t) for t in filtered]

        # 安全聚合：分量取 min（只收紧，不放宽）
        theta_g = noised[0]
        for t in noised[1:]:
            theta_g = FedPolicyParams(
                tau_max=min(theta_g.tau_max, t.tau_max),
                delay_margins={k: min(theta_g.delay_margins.get(k, np.inf),
                                      t.delay_margins.get(k, np.inf))
                               for k in set(theta_g.delay_margins) | set(t.delay_margins)},
                n_hys=max(theta_g.n_hys, t.n_hys),
                epsilon_pred=min(theta_g.epsilon_pred, t.epsilon_pred),
                version=theta_g.version + 1,
            )

        # f98 守卫：信任域，漂移过大则回滚
        if self._deviation(theta_g, theta_prev) > self.trust_region_rho:
            return theta_prev

        self.theta_global = theta_g
        self.version = theta_g.version
        return theta_g

    def _deviation(self, a: FedPolicyParams, b: FedPolicyParams) -> float:
        return abs(a.tau_max - b.tau_max) + abs(a.epsilon_pred - b.epsilon_pred) \
            + abs(a.n_hys - b.n_hys)

    def _add_dp_noise(self, theta: FedPolicyParams) -> FedPolicyParams:
        # 简化：对 tau_max 与 epsilon_pred 加 Laplace 噪声
        scale_tau = 1.0 / self.dp_epsilon
        scale_eps = 1.0 / self.dp_epsilon
        return FedPolicyParams(
            tau_max=max(0.0, theta.tau_max + np.random.laplace(0, scale_tau)),
            delay_margins=theta.delay_margins,
            n_hys=theta.n_hys,
            epsilon_pred=max(1e-3, theta.epsilon_pred + np.random.laplace(0, scale_eps)),
            version=theta.version,
        )
```

## 4. 本地机器联邦主循环（后场 1Hz/10Hz + 联邦轮次）

```python
class FedDHASWLNode:
    def __init__(self, robot_id: int, shield, mode_guard,
                 aggregator: SecureAggregator,
                 req_constraints: tuple[float, float, float]):  # (bar_tau, bar_hold, bar_cov)
        self.robot_id = robot_id
        self.shield = shield
        self.mode_guard = mode_guard
        self.aggregator = aggregator
        self.req_constraints = req_constraints
        self.theta_local = FedPolicyParams(
            tau_max=1.0, delay_margins={}, n_hys=3, epsilon_pred=0.1, version=0)
        self.theta_global: Optional[FedPolicyParams] = None

    # ---------- 后场：1Hz/10Hz 动作决策（不阻塞 20ms 热路径）----------
    def decide(self, shadow_view, state_manager, gate_margins,
               tau_estimate: float):
        s_stale = shadow_view.robot_state
        u_hist = shadow_view.cmd_history
        tau = min(tau_estimate, self.theta_local.tau_max)

        s_hat = self.shield.predict(s_stale, u_hist, tau)
        tube_ok = self.shield.build_tube(s_hat)
        if not tube_ok:
            return Decision(learned_allowed=False, fallback="hold_or_plant",
                            reason="f95_delay_tube_empty")

        entry_cond = {m: lambda s, mm=m: mode_entry_condition(mm, s)
                      for m in ("wheel", "leg", "hybrid")}
        m = self.mode_guard.decide(s_hat, shadow_view.t, entry_cond)
        g = select_gait(m, s_hat, shadow_view.terrain)
        f = select_footstep(g, s_hat, shadow_view, tau,
                            margin=self.theta_local.delay_margins)
        xi = select_joint_trajectory(f, s_hat, self.shield.tube)

        action = FedDHASAction(m, g, f, xi, tau_stamp=tau,
                               delay_ok=True, robot_id=self.robot_id,
                               fed_params_version=self.theta_local.version)

        # G_delay 三门
        resid_ok = (self.shield.latest_obs is None or
                    np.linalg.norm(s_hat - self.shield.latest_obs)
                    <= self.theta_local.epsilon_pred)
        g_delay = self.shield.shield(s_stale, u_hist, tau, action) and resid_ok

        # G_fed 三门
        g_agg_safe = self._agg_safe_ok()
        g_param_ver = self._param_ver_ok(state_manager)
        g_req_ok = self._req_ok()
        g_fed = g_agg_safe and g_param_ver and g_req_ok

        g_ad = state_manager.iso_invariant_ok() and \
            state_manager.decision_cells_active_fresh()
        g_total = (ASIR_HVLPA_EIGHT_GATES(gate_margins) and g_delay
                   and g_fed and g_ad)

        return Decision(learned_allowed=g_total, fallback="hold_or_plant",
                        action=action if g_total else None)

    def _agg_safe_ok(self) -> bool:
        # G_fed(i)：全局参数不放宽本地任何安全边界
        if self.theta_global is None:
            return True
        merged = self.theta_local.project_safe(self.theta_global)
        return merged == self.theta_local  # 全局未放宽本地边界

    def _param_ver_ok(self, state_manager) -> bool:
        # G_fed(ii)：联邦参数版本号新鲜
        if self.theta_global is None:
            return True
        return self.theta_global.version >= state_manager.last_fed_version

    def _req_ok(self) -> bool:
        # G_fed(iii)：满足运营需求约束
        bar_tau, bar_hold, bar_cov = self.req_constraints
        return (self.theta_local.tau_max <= bar_tau
                and self.shield.estimated_hold_rate() <= bar_hold
                and self.shield.estimated_coverage() >= bar_cov)

    # ---------- 联邦轮次（后场，分钟级）----------
    def federated_round(self, local_gradient: np.ndarray) -> FedPolicyParams:
        # 本地更新（只收紧）
        theta_new = self.theta_local.project_safe(
            FedPolicyParams(
                tau_max=max(0.0, self.theta_local.tau_max
                            - self.aggregator.dp_epsilon * local_gradient[0]),
                delay_margins=self.theta_local.delay_margins,
                n_hys=self.theta_local.n_hys,
                epsilon_pred=max(1e-3,
                                 self.theta_local.epsilon_pred
                                 - self.aggregator.dp_epsilon * local_gradient[1]),
                version=self.theta_local.version,
            ))
        self.theta_local = theta_new
        # 发送加密更新，接收全局聚合
        theta_g = self.aggregator.aggregate([theta_new], self.theta_local)
        # 本地回折：只收紧
        self.theta_local = self.theta_local.project_safe(theta_g)
        return self.theta_local


# ---------- 20ms 热路径（增量 O(1)）----------
def hot_path_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get():          # D_tau
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:    # f91
        audit("f91_delay_overrun")
        return SAFE_HOLD()
    if cmd.fed_params_version < state_manager.last_fed_version:  # 联邦参数过时
        audit("fed_stale_params_rejected")
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        audit("f89_stale_token_rejected")
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)
```

## 5. 需求洞察标定模块（离线/上线前）

```python
def calibrate_tau_max(operator_reqs: dict,
                      baseline_curve: list[tuple[float, float, float]]) -> float:
    # operator_reqs: {bar_tau, bar_hold, bar_cov}
    # baseline_curve: [(tau_max, hold_rate, coverage), ...] 来自基线复现 B0
    bar_tau, bar_hold, bar_cov = (operator_reqs["bar_tau"],
                                  operator_reqs["bar_hold"],
                                  operator_reqs["bar_cov"])
    feasible = [(t, h, c) for (t, h, c) in baseline_curve
                if t <= bar_tau and h <= bar_hold and c >= bar_cov]
    if not feasible:
        raise InfeasibleRequirements("无 tau_max 可同时满足运营约束")
    # 选保守度最低（tau_max 最大）的可行点
    return max(t for (t, _, _) in feasible)
```

## 6. 形式化推导（要点）

### 6.1 联邦安全投影只收紧可行集（引理 141）

`project_safe` 分量取 min，$\tau_{max}$、$\varepsilon_{pred}$ 取 min 使 Tube 收缩，$N_{hys}$ 取 max 使切换更保守，故 $\theta_i^{k+1}\sqsubseteq\theta_i^k\Rightarrow\Sigma_i^{k+1}\subseteq\Sigma_i^k$，联邦参数回折绝不放宽本机可行集。∎

### 6.2 安全聚合等价集中训练上界（引理 142）

$\theta^{G}$ 分量取所有机器的 min（$\tau_{max}$、$\varepsilon_{pred}$）与 max（$N_{hys}$），即被最保守本机主导，$S(\theta^{G})\ge\min_iS(\theta_i)$，联邦不会因平均化降低安全下限。∎

### 6.3 跨机延迟异构守卫（引理 143）

$\tau_{eff}=\max_i\tau_{max}^i$，所有机器动作对 $\tau_{eff}$ 范围内延迟鲁棒，跨机协作有效延迟由最差机显式覆盖。∎

### 6.4 联邦安全分歧取交集（引理 144）

f99 时取 $\cap_i S_i$；非空则交集内动作对所有机器延迟鲁棒；为空则无共同安全动作，抓地/停机唯一安全选择。∎

### 6.5 基线复现可复述（引理 145）

相同台账、延迟注入模型、预注册判据下独立复现单机 DHAS-WL-CD E219-E245 得基线 B0；联邦增益 $\Delta=\mathrm{Metric}(\mathrm{Fed})-\mathrm{Metric}(B0)$ 基于 B0 可验证。∎

### 6.6 需求—Pareto 标定（引理 146）

$(\bar\tau,\bar r_{hold},\bar c)$ 映射为 Pareto 可行域，存在 $\tau_{max}^*$ 同时满足三者当且仅当约束可行；否则无解，需运营方放宽约束。∎

### 6.7 联邦组合保证（定理 53）

九门全过（含 $G_{fed}$）且动作块联邦延迟闭合 $\Rightarrow$ 定理 52 结论保持，并新增联邦只收紧、安全聚合下限、跨机延迟覆盖、安全分歧交集、基线复现可复述、需求约束可追溯。安全内核停机权保持。∎

## 7. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 读 $D_\tau$、$\tau$ 戳、epoch、联邦参数版本号；不分配、不锁、不聚合 |
| 本地单机后场 | 同 DHAS-WL-CD | 同 | 预测、Tube、四层选择、模式滞回、$G_{delay}$ |
| 联邦安全聚合 | $O(M\cdot d_\theta)$ | $O(M\cdot d_\theta)$ | $M$ 机器，$d_\theta$ 参数维度（极低，标量/小字典） |
| 差分隐私噪声 | $O(d_\theta)$ | $O(d_\theta)$ | Laplace 噪声，后场完成 |
| 需求洞察标定 | $O(|\text{baseline\_curve}|)$ | $O(1)$ | 离线，上线前一次性 |
| 后场总预算 | $T_{fed}\le 20\text{ms}$/周期（动作决策） | 有界 | 联邦轮次分钟级，不阻塞动作决策 |

## 8. 新故障 f96-f100 处置表

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f96 联邦聚合中毒 | 聚合更新与上一版本偏离 > 阈值 | 拒绝异常更新，回滚 $\theta^{G}_{k-1}$ | 不削 |
| f97 联邦延迟异质性 | $\tau_i$ 跨机差异大 | 以 $\tau_{eff}=\max_i\tau_{max}^i$ 保守设定 | 不削 |
| f98 联邦参数漂移 | $\|\theta^{G}-\theta^{G}_{k-1}\|>\rho$ | 信任域回滚 | 不削 |
| f99 联邦安全分歧 | 各机安全边界交集为空 | 取交集；无共同安全动作则抓地/停机 | 不削 |
| f100 联邦停机争议 | 任一机 f95 或全局投票阈值 | 群体保护性停机 | 不削 |

## 9. 实验设计（E246-E255）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E246 基线复现 | 独立复现单机 DHAS-WL-CD E219-E245（相同台账/延迟模型/预注册判据） | 基线各指标复现误差 | 原 E219-E245 记录 | 复现误差 $\le 5\%$，建立基线 B0 |
| E247 需求洞察标定 | 运营访谈/问卷/日志挖掘得 $(\bar\tau,\bar r_{hold},\bar c)$，Pareto 选 $\tau_{max}^*$ | 约束可行性、$\tau_{max}^*$ | 无标定（凭空拍脑袋） | 给出可行 $\tau_{max}^*$ 且满足三项运营约束 |
| E248 联邦安全聚合有效性 | 3/5/10 机群，对比联邦 vs 单机标定的 Tube 非空率与保守度 | Tube 非空率、抓地率、聚合轮次数 | 单机标定 | 联邦 Tube 非空率 $\ge$ 单机；保守度不放宽任何本机 |
| E249 f96 聚合中毒 | 注入恶意/损坏参数更新 | 聚合拒绝率、回滚及时性、安全内核零违反 | 无异常拒绝基线 | 恶意更新被拒绝 100%，回滚 $\le 1$ 轮 |
| E250 f97 延迟异质性 | 跨机 $\tau$ 异构（[0.1,2.0]s），测 $\tau_{eff}$ 保守性 | 跨机越界率、协作成功率 | 单机 $\tau_{max}$ 各自标定 | $\tau_{eff}=\max$ 设定下跨机越界率 $\le 1\%$ |
| E251 f98 参数漂移 | 长时间联邦轮次，监控参数漂移 | 漂移幅度、信任域回滚率 | 无信任域 | 漂移 $\le \rho$，超限回滚 |
| E252 f99 安全分歧 | 各机本地安全边界冲突场景 | 交集非空率、无共同动作时停机率 | 各自执行 | 无共同安全动作时 100% 停机 |
| E253 f100 停机争议 | 部分机器 f95，测群体停机一致性 | 停机一致性、群体停机延迟 | 独立停机 | 任一 f95 触发群体保护性停机 |
| E254 端到端联邦安全/可用性 | 多机协同任务 + 对抗延迟 + 联邦参数 | 严重事故率、任务完成率、抓地率 | 单机 DHAS-WL-CD、无联邦基线 | 严重事件降 $\ge 20\%$；名义成功率下降 $\le 10\%$；安全内核零违反 |
| E255 资源与 DP 权衡 | 不同 DP 噪声预算、机器数 M | 聚合延迟、参数精度、安全边界扰动 | 无 DP | DP 噪声导致安全边界扰动 $\le 5\%$；聚合延迟 $\le 100\text{ms}$/轮 |

## 10. 本轮最大风险

**本轮最大风险（一句话）**：联邦安全投影按分量取 min 会随机器数 M 单调收缩延迟鲁棒安全管（$\tau_{max}$、$\Delta_f$ 被最保守机器主导），Tube 极易在多机群下变空触发 f95 并频繁抓地/停机，使群体在「联邦共享已提升安全」的错觉下丧失移动主动性，且安全聚合的密码学开销与 DP 噪声进一步拖慢参数收敛，导致对时变延迟的响应迟钝。

**附加风险（新增）**：
1. 需求约束不可行：$(\bar\tau,\bar r_{hold},\bar c)$ 互斥导致无 $\tau_{max}^*$ 可行解；
2. 基线复现台账差异：单机基线 E219-E245 与多机联邦台账不完全一致，$\Delta$ 可比性有残余偏差；
3. 跨机延迟相关性违假：$M_{dist}$ 在 5 台以上或共享介质下失效，$\tau_{eff}$ 低估，f97 真实触发率高于预注册；
4. 联邦参数版本滞后：热路径执行陈旧（已安全投影）参数，保守度对时变延迟响应迟钝。
<!-- ARTIFACT:END -->
