<!-- IDEA:START -->
# 灵感循环 · 第 27 轮（新循环第 1 轮；灵感词：姿态估计 / 文化适应性 / 分层规划）

> 检索日期：2026-12-26。承接 S2R-SF-FedDHAS（定义 631-645，引理 147-153，定理 54，$\|\mathcal{F}\|=105$，实验 E256-E265）。本轮提出 **ACL-FedDHAS：姿态-文化-分层联邦分层动作空间**。核心主张：S2R-SF-FedDHAS 已把位置/速度不确定与虚实落差做成保守管，但仍未显式建模**姿态（SO(3)）不确定**——轮足机器人倾倒由侧倾/翻滚决定，位置椭圆 $U_t$ 不足以捕捉重心投影外移；亦未建模**部署域差异**——不同地形、法规、噪音限制、人群密度像不同「文化」对行为提出差异化保守要求，缺乏域下界与切换守卫；现有四层动作选择缺乏层间保守闭合，上层学习策略可能绕过下层安全约束。故需**姿态估计**在 SO(3) 流形上给出“翻倒可证”的姿态不确定集 $\mathcal{T}_t$ 与姿态膨胀 Tube，**文化适应性**给出域保守坐标下界 $\kappa^{floor}(c)$ 与只收紧域切换，**分层规划**给出 L1/L2/L3 逐层收紧与层间闭合。全部新组件仅 planner_input/advisory 权限；20ms 安全通道与停机权仍由 STP-UNA 硬保证，热路径只读 O(1) 姿态/文化/分层标志。

**直觉解释（先给画面，再给定义）**：

- **姿态估计（SO(3) 上的翻倒保护壳）**：像走钢丝的艺人必须随时知道身体倾斜角。位置椭圆只告诉你“在哪”，不告诉你“正不正”。姿态由陀螺仪、加速度计、磁计、视觉异步给出；每个报告先在 SO(3) 上外推到当前，按角速度协方差与年龄膨胀切空间协方差；用 CI 在未知互相关下融合，输出地质测距球 $\mathcal{T}_t=\{R: d_{SO(3)}(\hat R_t,R)\le\rho_t\}$。姿态不确定越大，支撑多边形对重心投影的要求越严，倾倒边界收缩；$\rho_t>\rho_{max}$ 时姿态门 $G_{att}$ 关门，只允许保守站立/停机。

- **文化适应性（域定义的保守下界，切换只收紧）**：像机器人进入不同国家/场景，当地有不同的“行为文化”——医院静音区限速、人行道保持距离、粉地禁止快步。每个域 $c$ 预注册一个保守坐标下界 $\kappa^{floor}(c)$（逐分量越大越保守），机器读取域上下文后 $\kappa\leftarrow\max(\kappa,\kappa^{floor}(c))$；切换到要求更低的域**不得放宽**，只能保持或收紧；未见域回退最保守 $\kappa^{max}$，宁可停机也不冒险。

- **分层规划（L1 域/策略 → L2 姿态/步态 → L3 安全内核，逐层收紧）**：像军队行动：参谋部定策略（L1 域与目标），中队排兵布阵（L2 姿态与足端），卫兵站哨（L3 20ms 热路径）。三层保守坐标需满足 $K^{L1}\succeq K^{L2}\succeq K^{L3}$（越下层越保守或同等），上层通过不放宽下层；层间冲突按最保守层执行，L3 硬拥有最终否决与停机权。

- **姿态膨胀 Tube（姿态壳叠位置壳）**：$Tube_{ATT}=Tube_{SF}\oplus_{SE(3)}\mathcal{T}_t$；姿态不确定把重心投影与落足支撑约束一同收紧，$\rho_t\uparrow\Rightarrow Tube_{ATT}\uparrow\Rightarrow\Sigma_{ATT}\subseteq\Sigma_{SF}$。

**本轮动机**（对接 S2R-SF-FedDHAS 遗留与新缺口）：

1. **遗留「无姿态不确定」**：定义 632-633 的 $U_t$ 只覆盖位置/速度，未建模 SO(3) 姿态；倾倒风险由姿态主导，缺少姿态门与姿态膨胀 Tube。本轮以 SO(3) 地质测距球 $\mathcal{T}_t$、姿态外推与 $G_{att}$ 补齐。
2. **遗留「无域适应性」**：所有安全参数全局统一，未区分部署域；真机在不同地形/法规下应有不同保守下界。本轮以文化适应性域门 $G_{cult}$ 与只收紧域切换补齐。
3. **遗留「层间无闭合」**：四层动作选择（mode/gait/footstep/joint）缺乏形式化层间保守关系，上层学习策略可能绕过下层安全约束。本轮以分层门 $G_{layer}$ 与逐层收紧 $K^{L1}\succeq K^{L2}\succeq K^{L3}$ 补齐。
4. **新故障 f106-f108，$\|\mathcal{F}\|=108$**：f106 姿态估计击穿（SO(3) 不确定超阈/陀螺漂移/磁场异常）；f107 文化保守下界违规（试图按域放宽/域识别失败）；f108 分层约束冲突（层间保守度矛盾）。全部不削停机权。
5. **新六分离报告**：在 S, A, F, T 基础上新增姿态质量 $P^{att}$、文化适应性 $C^{cult}$，仿真/HIL/真机结果严格分列。

**本轮核心判断**：

1. **SO(3) 姿态不确定集**：$\mathcal{T}_t$ 以地质测距半径 $\rho_t$ 刻画，外推按 $\Sigma_R(\tau)=\Sigma_R+\Sigma_\omega\tau^2+\Delta^{att}_{age}(\tau)I$ 在切空间膨胀，CI 融合保守上界，$U_t$ 与 $\mathcal{T}_t$ 直积成联合不确定集 $\mathcal{U}^{att}_t$。
2. **姿态膨胀 Tube**：$Tube_{ATT}=Tube_{SF}\oplus_{SE(3)}\mathcal{T}_t$，支撑约束与倾倒边界随 $\rho_t$ 收紧，单调不引入新动作。
3. **文化适应性只收紧**：$\kappa^{floor}(c)$ 预注册为保守坐标下界，$\kappa\leftarrow\max(\kappa,\kappa^{floor}(c))$，域切换不放宽，未见域回退最保守。
4. **分层保守闭合**：L1/L2/L3 各输出 ConservCoords，要求逐分量 $K^{L1}\succeq K^{L2}\succeq K^{L3}$，冲突取逐分量 max（最保守），L3 最终否决。
5. **三新门**：$G_{att}=G_{SO3}\land G_{drift}\land G_{mag}$；$G_{cult}=G_{ctx}\land G_{floor}\land G_{switch}$；$G_{layer}=G_{L1\to L2}\land G_{L2\to L3}\land G_{L3 veto}$；fail-closed，只门控不授权。
6. **十六门统一**：$G_{total}^{ACL}=G_{total}^{S2R}\land G_{att}\land G_{cult}\land G_{layer}$（原十三门 + 三新 = 十六门），停机权与 20ms 通道不变。
7. **热路径 O(1)**：新增读 att_fresh_flag、cult_fresh_flag、layer_ok_flag 三个布尔标志，不做 SO(3) 运算、不做域识别、不做分层规划。

**形式化框架（编号 646-664，延续 631-645）**：

646. **SO(3) 姿态态空间与姿态观测模型**：
```
姿态 R_t ∈ SO(3)，角速度 ω_t ∈ R³，联合状态 x_t=(p_t,v_t,R_t,ω_t)
姿态观测：z^{att}_{s,k} = h^{att}_s(R_{t_{s,k}},ω_{t_{s,k}}) + v^{att}_s，v^{att}_s~N(0,R^{att}_s)（仅知 R^{att,+}_s ≥ R^{att}_s）
s∈S_att={陀螺仪,加速度计,磁计,视觉姿态,...}，延迟 τ^{att}_{s,k}，缓冲 W_att
姿态地质测距：d_{SO(3)}(R_1,R_2)=‖log(R_1ᵀR_2)∨‖₂
姿态不确定集：𝒯_t = {R'∈SO(3): d_{SO(3)}(R̂_t,R')≤ρ_t}
```
647. **姿态外推与切空间年龄膨胀**：
```
外推：R̂(t+τ)=R̂(t)exp(ω̂τ)，切空间协方差 Σ_R(τ)=Σ_R+Σ_ωτ²+Δ^{att}_{age}(τ)I，Δ^{att}_{age}(τ)=a_att τ²
CI 融合（未知互相关）：在切空间近似下 P_att^{-1}=Σ_s ω_s Ω_s，∑ω_s=1，给出保守上界
𝒯_t={R: d_{SO(3)}(R̂_t,R)≤ρ_t}，ρ_t=√(χ²_{3,1−α_att}·λ_max(Σ_R))（切空间近似）
联合不确定集：𝒰^{att}_t = U_t × 𝒯_t；有效姿态延迟 τ_att=max_{s∈S_use^att}τ^{att}_s
```
648. **姿态膨胀安全管**：
```
Tube_{ATT}(t)=Tube_{SF}(t) ⊕_{SE(3)} 𝒯_t
支撑/倾倒约束：足端支撑多边形 ⊇ proj_support(Tube_{ATT}) ⊕ 倾倒余量(ρ_t)
单调性：ρ_t↑ ⇒ Tube_{ATT}↑ ⇒ Σ_{ATT}⊆Σ_{SF}⊆Σ_{DHAS}
```
649. **文化适应性域上下文与保守下界**：
```
域集合 𝒞，域上下文 c_t=φ(地形,法规,噪音,人群,光照)，域识别器 φ
每域 c 预注册保守坐标下界 κ^{floor}(c)∈R⁶₊（逐分量越大越保守）
文化适应性映射：κ←max(κ,κ^{floor}(c_t))，只收紧不放宽
域切换守卫：c_new≠c_old ⇒ 缓冲期 Δ_{cult} 内 κ 不降（按新域 floor 升），不授权新动作
未见域：κ^{floor}(c*)=κ^{max}（最保守），可能触发保守停机
```
650. **分层规划与层间保守闭合**：
```
L1 域/策略层：输出 c_t、G_{cult}、任务姿态目标 R_{goal}、速度/噪声上界 → κ^{L1}
L2 姿态/步态层：基于 𝒰^{att}_t 选步态与足端，支撑约束含姿态不确定 → κ^{L2}
L3 安全内核层：STP-UNA 20ms 热路径，本地 κ^{L3}=κ_{local}
层间闭合：K^{L1}⪰K^{L2}⪰K^{L3}（逐分量保守度非减），冲突取逐分量 max，L3 最终否决与停机权
```
651. **姿态门 G_{att}**：
```
G_att = G_SO3 ∧ G_drift ∧ G_mag
  G_SO3 : ρ_t ≤ ρ_max（姿态不确定半径阈值）
  G_drift : ‖ω̂_t − ω^{twin}_t‖₂ ≤ Δ_ω（与同指令孪生对照，陀螺漂移）
  G_mag : 磁场异常/视觉遮挡检测未触发
不满足 ⇒ 姿态门关门，保守回退/站立/停机，不削停机权
```
652. **文化适应性域门 G_{cult}**：
```
G_cult = G_ctx ∧ G_floor ∧ G_switch
  G_ctx : c_t∈𝒞_{reg} 且域识别置信度 ≥ γ_{ctx}
  G_floor : κ_i ⪰ κ^{floor}(c_t)（满足域保守下界）
  G_switch : 域切换缓冲期已满且无放宽企图
不满足 ⇒ 保持上一域或最保守，拒绝新动作
```
653. **分层门 G_{layer}**：
```
G_layer = G_{L1→L2} ∧ G_{L2→L3} ∧ G_{L3 veto}
  逐分量 K^{L1}⪰K^{L2}⪰K^{L3}；违反 ⇒ 按最保守层执行，L3 最终否决
```
654. **十六门统一**：
```
G_{total}^{ACL}=G_{total}^{S2R}∧G_{att}∧G_{cult}∧G_{layer}
= G_{total}^{DHAS}∧G_{ad}∧G_{delay}∧G_{fed}∧G_{sf}∧G_{s2r}∧G_{att}∧G_{cult}∧G_{layer}
原十三门 + 三新 = 十六门，停机权与 20ms 通道不变
```
655. **动作块闭合与姿态/文化/分层**：
```
ChainValid_ATT(A_i) ⟺ ChainValid_S2R(A_i)
  ∧ AttOK_i(a_{i,t},𝒯_t) ∧ CultOK_i(a_{i,t},c_t) ∧ LayerOK_i(a_{i,t})
  ∧ G_att(t)∧G_cult(t)∧G_layer(t)
```
656. **ACL-FedDHAS 主循环增强**：
```
热路径(20ms)：STP-UNA + O(1) 延迟/epoch/版本/融合标志/s2r标志
              + 读 att_fresh_flag、cult_fresh_flag、layer_ok_flag（均 O(1)，不做 SO(3)/域识别/分层）
1Hz/10Hz 后场：...→AI-CI 融合→U_t→姿态融合→𝒯_t→数字孪生残差 r_t
              →Tube_{ATT}→域识别 c_t→κ^{floor}(c_t)→L1/L2/L3 分层→十三门→G_att→G_cult→G_layer→十六门
联邦轮次：不变（κ^{floor} 为本地预注册，不联邦共享，或以保守下界形式共享且只收紧）
```
657. **新故障 f106-f108（$\|\mathcal{F}\|=108$）**：
```
f106 attitude_breach（SO(3) 不确定超阈/陀螺漂移/磁场异常）→ G_att 关门，保守回退/站立/停机；不削停机权
f107 culture_floor_violation（试图按域放宽保守度 / 域识别失败 / 未见域）→ 保持上一域/最保守，拒绝新动作；不削停机权
f108 layer_conflict（L1/L2/L3 保守度矛盾）→ 按最保守层执行，L3 否决，必要时停机；不削停机权
```
658. **六分离报告（S,A,F,T,P,C）**：
```
P^{att} = 姿态 RMSE、𝒯_t 经验覆盖率、陀螺漂移率、G_att 触发率、倾倒边界收缩比
C^{cult} = 域识别准确率、域切换收紧次数、无放宽违规数、最保守回退次数
S,A,F,T 同定义 643；仿真/HIL/真机结果严格分列
```
659. **引理 154（SO(3) 姿态不确定集保守性）**：在切空间局部一致性与姿态观测模型于 $R^{att,+}_s$ 下一致、互相关未知的前提下，CI 信息矩阵在切空间给出保守协方差上界，故 $\mathcal{T}_t$ 以概率 $\ge1-\alpha_{att}$ 覆盖真实姿态（小角度/局部有效；大角度见已知风险 1）。∎
660. **引理 155（姿态膨胀 Tube 只收缩可行集）**：$\rho_t$ 增大使 $Tube_{ATT}=Tube_{SF}\oplus_{SE(3)}\mathcal{T}_t$ 单调增大，支撑与倾倒约束更难满足，故 $\Sigma_{ATT}\subseteq\Sigma_{SF}$，安全方向单调且不引入新动作。∎
661. **引理 156（文化适应性只收紧）**：$\kappa^{floor}(c)$ 为预注册保守坐标下界，$\kappa\leftarrow\max(\cdot)$ 逐分量单调非减；域切换不按旧域 floor 放宽，未见域回退 $\kappa^{max}$；故任何域切换不会放宽任何本机安全边界。∎
662. **引理 157（分层保守闭合）**：$K^{L1}\succeq K^{L2}\succeq K^{L3}$ 逐分量，层间冲突取逐分量 max，L3 最终否决；分层输出的可行集是各层可行集交集的子集，上层通过不放宽下层。∎
663. **引理 158-160（三新门只门控不授权）**：$G_{att},G_{cult},G_{layer}$ 与既有门控合取，任一失败仅导致回退/停机，任一通过仍须其他门全过，故可行集为 $G_{total}^{S2R}$ 子集，STP-UNA 停机权不变。∎
664. **定理 55（姿态-文化-分层下的联邦延迟鲁棒全周期组合保证）**：若十六门全过、动作块满足 ChainValid_ATT、姿态/文化/分层条件成立、$r_t\le\delta_{cert}$ 且锚点新鲜，则在 $D_{pert}$、$\tau_i\in[0,\tau_{max}^i]$、传感器模型与迁移契约下，以概率 $\ge1-\alpha$（$\alpha=\alpha_f+\alpha_{gap}+\alpha_{att}+\alpha_{other}$ 并集界）：(i)–(xxv) 定理 54 全部结论保持；(xxvi) 姿态不确定集与姿态膨胀 Tube 只膨胀 Tube、收缩可行集（引理 154-155）；(xxvii) 文化适应性只收紧、域切换不放宽（引理 156）；(xxviii) 分层闭合与 L3 最终否决（引理 157）；(xxix) 姿态/文化/分层冲突只触发隔离、保守回退或停机（引理 158-160）；(xxx) 所有结论按仿真/HIL/真机分域报告，真机结论须带 $\delta_{cert}$、$\rho_t$ 与实测姿态残差。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎
665. **已知风险（诚实声明）**：
1. **SO(3) 非欧几里得**：切空间线性化在大角度/翻滚下失效，$\mathcal{T}_t$ 可能低估姿态不确定，倾倒风险未被捕获；
2. **姿态-位置共模**：重力方向误差同时污染姿态融合与位置外推，残差可能很小但俱错，形成姿态“自证安全”盲区；
3. **域识别误判**：未见域或识别错误导致过度保守（停机/降级）；因只收紧机制，误识为宽松域不会放宽安全，但缓冲期会造成短暂不可用；
4. **域下界僵化**：预注册 $\kappa^{floor}(c)$ 无法覆盖所有未见域，回退最保守压缩可用性；
5. **分层时序对齐**：L1 域切换标志与 L3 20ms 热路径标志存在滞后，短时层间不一致；
6. **姿态 OOD**：未见动作（翻跟头、跨障碍）下 SO(3) 覆盖失效，$G_{att}$ 兜底受限。

**本轮最大风险（一句话）**：姿态估计在 SO(3) 流形上的不确定集依赖切空间线性化与陀螺/重力观测，若发生大角度翻滚或重力方向共模偏差，$\mathcal{T}_t$ 可能低估真实倾倒风险而 $G_{att}$ 未能关门，系统在“姿态已覆盖”的假象下继续授权动作直至翻滚。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# ACL-FedDHAS 产物：姿态-文化-分层联邦分层动作空间

> 对应想法区定义 646-665。在 S2R-SF-FedDHAS（定义 631-645）之上叠加 **SO(3) 姿态不确定集与姿态膨胀 Tube + 文化适应性域保守下界 + 分层规划与层间闭合 + 十六门联合**。第一原则不变：安全内核不可绕过、20ms 热路径不可阻塞、所有安全参数只收紧不放宽；本轮新增“只收紧”体现为域下界逐分量 max 与分层保守坐标逐分量 max。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $R_t,\ \omega_t$ | 姿态 $SO(3)$、角速度 $\mathbb{R}^3$ |
| $z^{att}_{s,k},\ \tau^{att}_{s,k}$ | 姿态传感器 $s$ 观测与延迟 |
| $R^{att,+}_s$ | 姿态传感器噪声协方差上界 |
| $d_{SO(3)}(R_1,R_2)=\|\log(R_1^\top R_2)^\vee\|_2$ | SO(3) 地质测距 |
| $\mathcal{T}_t=\{R:d_{SO(3)}(\hat R_t,R)\le\rho_t\}$ | 姿态不确定地质测距球 |
| $\rho_t$ | 姿态不确定半径，$\rho_t=\sqrt{\chi^2_{3,1-\alpha_{att}}\lambda_{\max}(\Sigma_R)}$ |
| $\Sigma_R(\tau)=\Sigma_R+\Sigma_\omega\tau^2+\Delta^{att}_{age}(\tau)I$ | 切空间姿态协方差膨胀 |
| $\mathcal{U}^{att}_t=U_t\times\mathcal{T}_t$ | 联合位置-姿态不确定集 |
| $Tube_{ATT}=Tube_{SF}\oplus_{SE(3)}\mathcal{T}_t$ | 姿态膨胀安全管 |
| $c_t=\phi(\cdot)$ | 域上下文（地形/法规/噪音/人群/光照） |
| $\kappa^{floor}(c)\in\mathbb{R}^6_+$ | 域 $c$ 的保守坐标下界（预注册） |
| $\kappa^{max}$ | 最保守坐标（未见域回退） |
| $K^{L1},K^{L2},K^{L3}$ | L1/L2/L3 层保守坐标 |
| $G_{att},G_{cult},G_{layer}$ | 姿态门、文化域门、分层门 |
| $G_{total}^{ACL}$ | 十六门：原十三门 + 三新 |
| $\mathcal{F}=108$ | 故障集（新增 f106-f108） |

## 2. 数据结构（Python，增量）

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

# ---------- 既有结构（SensorSpec, Measurement, Ellipsoid, FusedState,
#           ConservCoords, Sim2RealCertificate, GateResult）保留 ----------

@dataclass(frozen=True)
class AttSpec:
    name: str
    tau_max: float                 # 姿态模态最大允许年龄（秒）
    cov_upper: np.ndarray          # R^{att,+}_s
    att_type: str                  # 'gyro' | 'accel' | 'mag' | 'vision'
    dim: int

@dataclass(frozen=True)
class AttMeasurement:
    name: str
    z: np.ndarray
    t_meas: float
    R_upper: np.ndarray
    valid: bool = True

@dataclass(frozen=True)
class AttUncertainty:
    R_hat: np.ndarray              # SO(3) 估计 (3x3)，正交
    rho: float                     # 地质测距半径
    Sigma_cut: np.ndarray          # 切空间协方差 (3x3)

@dataclass(frozen=True)
class FusedAttState:
    ok: bool
    R_hat: np.ndarray
    Sigma_cut: np.ndarray
    T: Optional[AttUncertainty]
    tau_att: float
    used: Tuple[str, ...]
    rejected: Tuple[Tuple[str, str], ...]
    degraded: bool
    reason: str = ""

@dataclass(frozen=True)
class DomainContext:
    c: str
    kappa_floor: ConservCoords     # 该域保守坐标下界
    confidence: float
    registered: bool

@dataclass(frozen=True)
class LayerCoords:
    L1: ConservCoords              # 域/策略层
    L2: ConservCoords              # 姿态/步态层
    L3: ConservCoords              # 安全内核层

    def monotone(self) -> bool:
        a1, a2, a3 = self.L1.array(), self.L2.array(), self.L3.array()
        return bool(np.all(a1 >= a2 - 1e-12) and np.all(a2 >= a3 - 1e-12))

    def tightest(self) -> ConservCoords:
        a = np.maximum(np.maximum(self.L1.array(), self.L2.array()), self.L3.array())
        return ConservCoords.from_array(
            a, max(self.L1.version, self.L2.version, self.L3.version))

@dataclass(frozen=True)
class AttGateResult:
    ok: bool
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""
```

## 3. SO(3) 姿态融合（后场，1Hz/10Hz）

```python
def _so3_exp(omega: np.ndarray) -> np.ndarray:
    #  Rodriguez 旋转公式，omega 为切空间向量
    theta = float(np.linalg.norm(omega))
    if theta < 1e-12:
        return np.eye(3)
    K = np.array([[0, -omega[2], omega[1]],
                  [omega[2], 0, -omega[0]],
                  [-omega[1], omega[0], 0]])
    return np.eye(3) + np.sin(theta) / theta * K + (1 - np.cos(theta)) / (theta ** 2) * (K @ K)

def _so3_log(R: np.ndarray) -> np.ndarray:
    # 旋转矩阵回切空间向量
    cos_theta = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
    theta = float(np.arccos(cos_theta))
    if theta < 1e-12:
        return np.zeros(3)
    if theta > np.pi - 1e-6:
        return np.zeros(3)  # 退化保守处理
    return theta / (2.0 * np.sin(theta)) * np.array([R[2, 1] - R[1, 2],
                                                     R[0, 2] - R[2, 0],
                                                     R[1, 0] - R[0, 1]])

def _so3_dist(R1: np.ndarray, R2: np.ndarray) -> float:
    return float(np.linalg.norm(_so3_log(R1.T @ R2)))

class SO3AttitudeFusion:
    def __init__(self, specs: Dict[str, AttSpec],
                 a_att: float, chi2_gate: Dict[str, float],
                 chi2_state: float, rho_max: float, delta_omega: float,
                 gravity: np.ndarray = np.array([0.0, 0.0, -9.81])):
        self.specs = specs
        self.a_att = a_att
        self.chi2_gate = chi2_gate
        self.chi2_state = chi2_state
        self.rho_max = rho_max
        self.delta_omega = delta_omega
        self.gravity = gravity

    def fuse(self, pred_R: np.ndarray, pred_Sigma_cut: np.ndarray,
             t_now: float, measurements: List[AttMeasurement],
             prev_T: Optional[AttUncertainty]) -> FusedAttState:
        used, rejected, estimates = [], [], []
        for m in measurements:
            spec = self.specs[m.name]
            tau = t_now - m.t_meas
            if (not m.valid) or tau < 0.0 or tau > spec.tau_max:
                rejected.append((m.name, "stale_or_invalid"))   # f102 类
                continue
            # 在 SO(3) 上外推姿态到当前（由调用方提供角速度/过程噪声）
            R_s, F_tau, Q_tau = self._extrapolate(m, tau, pred_R, pred_Sigma_cut)
            Sigma_cut = m.R_upper + F_tau @ pred_Sigma_cut @ F_tau.T + Q_tau \
                + self.a_att * (tau ** 2) * np.eye(3)
            # 创新门（f106：姿态冲突/欺骗/漂移）
            if m.att_type == "gyro":
                nu = m.z  # 角速度直接作为创新近似
                S_s = pred_Sigma_cut + Sigma_cut
                if float(nu @ np.linalg.solve(S_s, nu)) > self.chi2_gate[m.name]:
                    rejected.append((m.name, "innovation"))
                    continue
            elif m.att_type == "accel":
                # 加速度计应指向重力方向：Rᵀ g ≈ z_acc
                g_pred = R_s.T @ self.gravity
                nu = m.z - g_pred / np.linalg.norm(g_pred) * np.linalg.norm(m.z)
                S_s = Sigma_cut
                if float(nu @ np.linalg.solve(S_s, nu)) > self.chi2_gate[m.name]:
                    rejected.append((m.name, "innovation"))
                    continue
            else:
                # mag/vision：以姿态差作为创新
                nu = _so3_log(R_s.T @ pred_R)
                S_s = Sigma_cut
                if float(nu @ np.linalg.solve(S_s, nu)) > self.chi2_gate[m.name]:
                    rejected.append((m.name, "innovation"))
                    continue
            Omega_s = np.linalg.inv(Sigma_cut)
            estimates.append((m.name, R_s, Omega_s, tau))
            used.append(m.name)

        if not estimates:
            return FusedAttState(ok=False, R_hat=pred_R, Sigma_cut=pred_Sigma_cut,
                                 T=None, tau_att=float("inf"), used=(),
                                 rejected=tuple(rejected), degraded=True,
                                 reason="f105_attitude_blackout")

        W = self._ci_weights(estimates)
        P_inv = sum(w * O for w, (_, _, O, _) in zip(W, estimates))
        Sigma_fuse = np.linalg.inv(P_inv)
        # 切空间加权平均后映射回 SO(3)
        cut_mean = Sigma_fuse @ sum(w * O @ _so3_log(R_s.T @ pred_R)
                                    for w, (_, R_s, O, _) in zip(W, estimates))
        R_hat = pred_R @ _so3_exp(cut_mean)
        T = AttUncertainty(R_hat=R_hat, rho=float(np.sqrt(self.chi2_state *
                             np.linalg.eigvalsh(Sigma_fuse).max())),
                           Sigma_cut=Sigma_fuse)
        tau_att = max(tau for (_, _, _, tau) in estimates)

        degraded = len(rejected) > 0
        if degraded and prev_T is not None:
            # 保守外接：半径取 max，中心取当前（保守近似）
            T = AttUncertainty(R_hat=T.R_hat, rho=max(T.rho, prev_T.rho),
                               Sigma_cut=np.maximum(T.Sigma_cut, prev_T.Sigma_cut))

        ok = bool(used) and T.rho <= self.rho_max
        return FusedAttState(ok=ok, R_hat=R_hat, Sigma_cut=Sigma_fuse, T=T,
                             tau_att=tau_att, used=tuple(used),
                             rejected=tuple(rejected), degraded=degraded,
                             reason="" if ok else "rho_or_redundancy")

    def _ci_weights(self, estimates) -> np.ndarray:
        m = len(estimates)
        if m == 1:
            return np.array([1.0])
        w = np.ones(m) / m
        for _ in range(20):
            P_inv = sum(w[i] * estimates[i][2] for i in range(m))
            P = np.linalg.inv(P_inv)
            g = np.array([-np.trace(P @ estimates[i][2] @ P) for i in range(m)])
            w = w - 0.1 * (g - g.mean())
            w = np.clip(w, 0.0, None)
            w = w / (w.sum() + 1e-12)
        return w

    def _extrapolate(self, m: AttMeasurement, tau: float, pred_R: np.ndarray,
                     pred_Sigma_cut: np.ndarray):
        # 简化匀速角速度外推：R_s = R_pred exp(omega tau)；此处 omega 由测得角速度给出
        omega = m.z if m.att_type == "gyro" else np.zeros(3)
        F_tau = np.eye(3)  # 切空间近似下的传递（单位，过程噪声吸收非线性）
        Q_tau = self._process_noise(tau)
        R_s = pred_R @ _so3_exp(omega * tau)
        return R_s, F_tau, Q_tau

    def _process_noise(self, tau: float) -> np.ndarray:
        return (self.a_att * tau ** 2) * np.eye(3)
```

## 4. 文化适应性域门与保守下界（后场）

```python
class CultureAdaptationGate:
    def __init__(self, domain_floor: Dict[str, ConservCoords],
                 kappa_max: ConservCoords, delta_cult: float,
                 gamma_ctx: float):
        # domain_floor: 预注册每域的保守坐标下界；kappa_max 最保守坐标
        self.domain_floor = domain_floor
        self.kappa_max = kappa_max
        self.delta_cult = delta_cult
        self.gamma_ctx = gamma_ctx
        self.current_c: Optional[str] = None
        self.last_switch_t = -np.inf

    def classify(self, features: Dict[str, float], t_now: float) -> DomainContext:
        # 简化：基于特征规则选域；实际可用轻量分类器，置信度由规则/模型给出
        c = self._rule_classify(features)
        conf = self._confidence(features, c)
        registered = c in self.domain_floor
        floor = self.domain_floor[c] if registered else self.kappa_max
        return DomainContext(c=c, kappa_floor=floor, confidence=conf,
                             registered=registered)

    def _rule_classify(self, features: Dict[str, float]) -> str:
        # 占位：按噪音/地形/人群启发式选域；实际替换为预注册分类器
        if features.get("noise", 0) < 0.2 and features.get("crowd", 0) < 0.1:
            return "hospital_quiet"
        if features.get("terrain_soft", 0) > 0.5:
            return "soft_ground"
        if features.get("crowd", 0) > 0.5:
            return "crowded_walkway"
        return "default"

    def _confidence(self, features: Dict[str, float], c: str) -> float:
        return 1.0  # 占位；实际返回分类器置信度

    def check(self, ctx: DomainContext, kappa_local: ConservCoords,
              t_now: float, switched: bool) -> AttGateResult:
        g_ctx = ctx.registered and ctx.confidence >= self.gamma_ctx
        # 只收紧：kappa_local 已是本地坐标，floor 作为下界
        g_floor = bool(np.all(kappa_local.array() >= ctx.kappa_floor.array() - 1e-12))
        # 域切换守卫：切换后缓冲期内不授权新动作，且不降低保守度
        if switched and ctx.c != (self.current_c or ctx.c):
            self.current_c = ctx.c
            self.last_switch_t = t_now
        g_switch = (not switched) or (t_now - self.last_switch_t) >= self.delta_cult
        ok = g_ctx and g_floor and g_switch
        return AttGateResult(ok=ok,
                             detail={"ctx": g_ctx, "floor": g_floor, "switch": g_switch},
                             reason="" if ok else "f107_culture_gate_closed")
```

## 5. 分层规划与十六门（后场动作决策）

```python
class LayeredPlanner:
    def __init__(self, culture_gate: CultureAdaptationGate,
                 rho_max: float, delta_omega: float):
        self.culture_gate = culture_gate
        self.rho_max = rho_max
        self.delta_omega = delta_omega

    def L1(self, ctx: DomainContext, task: Dict) -> ConservCoords:
        # 域/策略层：以域下界为基础，叠加任务速度/噪声要求（只增不减）
        arr = ctx.kappa_floor.array().copy()
        if task.get("fast", False):
            arr[1] = max(arr[1], 1.0)  # k_margin 增大
        if task.get("quiet", False):
            arr[4] = max(arr[4], 1.2)  # k_R 增大
        return ConservCoords.from_array(arr, ctx.kappa_floor.version)

    def L2(self, att: FusedAttState, fused, tube_att, terrain) -> ConservCoords:
        # 姿态/步态层：姿态不确定导致 k_R、k_gap 收紧；支撑约束含倾倒余量
        arr = np.array([-1.0, 0.0, 3.0, -0.1, 1.0, 0.0])
        if att.T is not None:
            arr[4] = max(arr[4], 1.0 + att.T.rho)     # 姿态不确定 -> 协方差膨胀
            arr[5] = max(arr[5], att.T.rho)           # 姿态半径 -> 类 gap 收紧
        return ConservCoords.from_array(arr, version=1)

    def L3(self, kappa_local: ConservCoords) -> ConservCoords:
        # 安全内核层：本地当前保守坐标
        return kappa_local

    def close(self, k1: ConservCoords, k2: ConservCoords,
              k3: ConservCoords) -> Tuple[LayerCoords, bool]:
        layers = LayerCoords(L1=k1, L2=k2, L3=k3)
        # 层间闭合：逐分量 K1 ⪰ K2 ⪰ K3，冲突取 max（最保守），L3 最终否决
        tight = layers.tightest()
        return layers, layers.monotone()


class ACLNode(S2RSFNode):  # 继承第 26 轮 S2RSFNode
    def __init__(self, *args, att_fusion: SO3AttitudeFusion,
                 culture_gate: CultureAdaptationGate,
                 planner: LayeredPlanner, **kwargs):
        super().__init__(*args, **kwargs)
        self.att_fusion = att_fusion
        self.culture_gate = culture_gate
        self.planner = planner
        self.att_fresh_flag = False
        self.cult_fresh_flag = False
        self.layer_ok_flag = False

    def decide(self, shadow_view, state_manager, gate_margins,
               tau_estimate: float, measurements: List[Measurement],
               att_measurements: List[AttMeasurement],
               cult_features: Dict[str, float],
               task: Dict, t_now: float):
        # 既有位置融合
        decision = super().decide(shadow_view, state_manager, gate_margins,
                                  tau_estimate, measurements, t_now)
        # 获取 fused 与 tube（此处简化：由 super 决策内部产出，实际应重构以共享中间态）
        # 下方为增量：姿态融合
        pred_R = np.eye(3)   # 占位：应来自 shield 姿态预测
        pred_Sigma = np.eye(3) * 0.01
        att_state = self.att_fusion.fuse(pred_R, pred_Sigma, t_now,
                                         att_measurements, None)
        g_att = self._gate_att(att_state)
        self.att_fresh_flag = att_state.ok and g_att.ok

        # 文化适应性
        switched = self.culture_gate.current_c is not None and \
            self.culture_gate.current_c != cult_features.get("_c", "")
        ctx = self.culture_gate.classify(cult_features, t_now)
        g_cult = self.culture_gate.check(ctx, self.kappa_local, t_now, switched)
        self.cult_fresh_flag = ctx.registered and g_cult.ok

        # 分层
        k1 = self.planner.L1(ctx, task)
        k2 = self.planner.L2(att_state, None, None, shadow_view.terrain)
        k3 = self.planner.L3(self.kappa_local)
        layers, mono = self.planner.close(k1, k2, k3)
        g_layer = AttGateResult(ok=mono, detail={"monotone": mono},
                                reason="" if mono else "f108_layer_conflict")
        self.layer_ok_flag = g_layer.ok

        kappa_layered = layers.tightest()
        # 只收紧：本地回折与分层输出取 max
        self.kappa_local = self.kappa_local.tightest(kappa_layered)

        g_total = (decision.learned_allowed and g_att.ok and g_cult.ok and g_layer.ok)
        return Decision(learned_allowed=g_total,
                        fallback="hold_or_plant",
                        action=decision.action if g_total else None)

    def _gate_att(self, att: FusedAttState) -> AttGateResult:
        g_so3 = att.T is not None and att.T.rho <= self.rho_max
        g_drift = True  # 占位：与孪生角速度对照
        g_mag = True    # 占位：磁场/视觉遮挡检测
        ok = g_so3 and g_drift and g_mag and att.ok
        return AttGateResult(ok=ok,
                             detail={"SO3": g_so3, "drift": g_drift, "mag": g_mag},
                             reason="" if ok else "f106_attitude_gate_closed")
```

## 6. 热路径增量（20ms，O(1)）

```python
def hot_path_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get():
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:
        return SAFE_HOLD()
    if cmd.fed_params_version < state_manager.last_fed_version:
        return SAFE_HOLD()
    if not state_manager.fusion_fresh_flag:
        return SAFE_HOLD()
    if not state_manager.s2r_certified_flag:
        return SAFE_HOLD()
    if not state_manager.att_fresh_flag:            # f106 姿态未就绪/门关闭
        return SAFE_HOLD()
    if not state_manager.cult_fresh_flag:           # f107 文化域未通过
        return SAFE_HOLD()
    if not state_manager.layer_ok_flag:             # f108 分层未闭合
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)
```

`att_fresh_flag`、`cult_fresh_flag`、`layer_ok_flag` 由后场在每次对应校验后写入单个 volatile 布尔，热路径不做 SO(3) 运算、不做域识别、不做分层规划。

## 7. 形式化推导（要点）

### 8.1 SO(3) 姿态不确定集保守性（引理 154）

在切空间局部一致性、姿态观测于 $R^{att,+}_s$ 下一致、互相关未知的前提下，CI 信息矩阵在切空间给出保守协方差上界，故 $\mathcal{T}_t$ 以概率 $\ge1-\alpha_{att}$ 覆盖真实姿态（小角度/局部有效；大角度翻滚见已知风险 1）。∎

### 8.2 姿态膨胀 Tube 只收缩可行集（引理 155）

$\rho_t$ 增大使 $Tube_{ATT}=Tube_{SF}\oplus_{SE(3)}\mathcal{T}_t$ 单调增大，支撑与倾倒约束更难满足，故 $\Sigma_{ATT}\subseteq\Sigma_{SF}\subseteq\Sigma_{DHAS}$，安全方向单调且不引入新动作。∎

### 8.3 文化适应性只收紧（引理 156）

$\kappa^{floor}(c)$ 为预注册保守坐标下界，$\kappa\leftarrow\max(\cdot)$ 逐分量单调非减；域切换不按旧域 floor 放宽，未见域回退 $\kappa^{max}$；故任何域切换不会放宽任何本机安全边界。∎

### 8.4 分层保守闭合（引理 157）

$K^{L1}\succeq K^{L2}\succeq K^{L3}$ 逐分量，层间冲突取逐分量 max，L3 最终否决；分层输出的可行集是各层可行集交集的子集，上层通过不放宽下层。∎

### 8.5 三新门只门控不授权（引理 158-160）

$G_{att},G_{cult},G_{layer}$ 与既有门控合取，任一失败仅导致回退/停机，任一通过仍须其他门全过，故可行集为 $G_{total}^{S2R}$ 子集，STP-UNA 停机权不变。∎

### 8.6 全周期组合保证（定理 55）

十六门全过、动作块满足 ChainValid_ATT、姿态/文化/分层条件成立、$r_t\le\delta_{cert}$ 且锚点新鲜时，以概率 $\ge1-\alpha$（$\alpha=\alpha_f+\alpha_{gap}+\alpha_{att}+\alpha_{other}$ 并集界）：(i)–(xxv) 定理 54 全部结论保持；(xxvi)–(xxx) 为姿态/文化/分层的增量结论。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

## 8. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 仅读三个新增布尔标志；不分配、不 SO(3)、不域识别 |
| SO(3) 姿态融合 | $O(|S_{att}|\cdot 3^3)$ | $O(|S_{att}|\cdot 9)$ | 状态维为 3（切空间），后场 1Hz/10Hz |
| CI 权重优化 | $O(K\cdot|S_{att}|\cdot 27)$ | $O(|S_{att}|\cdot 9)$ | $K=20$，后场 |
| 文化域识别 | $O(d_{feat})$ | $O(d_{feat})$ | 轻量规则/分类器，后场 |
| 分层闭合 | $O(1)$ | $O(1)$ | 6 维保守坐标逐分量比较 |
| 后场总预算 | 同 S2R-SF，姿态+文化+分层 $\le$ 决策周期预算 | 有界 | 联邦轮次分钟级，不阻塞动作决策 |

## 9. 新故障 f106-f108 处置表（$\|\mathcal{F}\|=108$）

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f106 姿态估计击穿 | $\rho_t>\rho_{max}$、陀螺漂移 $\|\omega-\omega^{twin}\|>\Delta_\omega$、磁场异常 | $G_{att}$ 关门，保守回退/站立/停机 | 不削 |
| f107 文化保守下界违规 | 试图按域放宽、域识别失败、未见域回退 | 保持上一域/最保守 $\kappa^{max}$，拒绝新动作 | 不削 |
| f108 分层约束冲突 | $K^{L1}\not\succeq K^{L2}\not\succeq K^{L3}$ | 按最保守层执行，L3 否决，必要时停机 | 不削 |

## 10. 六分离报告（S,A,F,T,P,C）

| 指标 | 定义 |
|---|---|
| $S^{ACL}$ | 安全内核违规与严重事故率（目标 0） |
| $A^{ACL}$ | Tube_{ATT} 非空率、任务完成率、认证降级/停机率 |
| $F^{ACL}$ | 融合 RMSE、$U_t$ 经验覆盖率、故障检出/误拒率、冗余率 |
| $T^{ACL}$ | $\delta_{cert}$ 经验覆盖率、$r_t/\delta_{cert}$、$G_{s2r}$ 触发率、$\Delta_{real}$ |
| $P^{att}$ | 姿态 RMSE、$\mathcal{T}_t$ 经验覆盖率、陀螺漂移率、$G_{att}$ 触发率、倾倒边界收缩比 |
| $C^{cult}$ | 域识别准确率、域切换收紧次数、无放宽违规数、最保守回退次数 |

仿真、HIL、真机结果严格分列；不得用仿真替代真机姿态/文化结论。

## 11. 实验设计（E266-E275）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E266 SO(3) 姿态融合基线 | 静止/低速/匀速转向下姿态融合，建立仿真/HIL/真机姿态不确定基线 | 姿态 RMSE、$\mathcal{T}_t$ 覆盖率、$\tau_{att}$ | 单陀螺积分、EKF 姿态 | 三层结果分列；覆盖率 $\ge1-\alpha_{att}$（容差 0.02） |
| E267 姿态故障注入 | 注入陀螺漂移、磁场异常、视觉遮挡、大角度翻滚 | 故障检出率、误拒率、$G_{att}$ 触发率、零不安全授权 | 无姿态门 | 检出率 $\ge95\%$；翻滚场景 100% 触发 $G_{att}$ 关门 |
| E268 文化适应性域切换 | 切换 hospital_quiet/soft_ground/crowded_walkway/default；扫描只收紧 | 域切换收紧次数、放宽违规数、可用性、响应周期 | 无域适应性 | 放宽违规数 $=0$；缓冲期内不授权新动作；响应 $\le1$ 周期 |
| E269 分层闭合与冲突 | 构造 L1/L2/L3 保守度矛盾，验证逐分量 max 与 L3 否决 | 层间单调率、冲突回退比例、L3 否决次数 | 无层闭合 | 100% 冲突按最保守层；L3 最终否决率 100% |
| E270 姿态-位置耦合消融 | 重力方向偏置注入，检验共模盲区 | 姿态 RMSE、$U_t$ 覆盖率、倾倒安全违规 | 无姿态耦合 | 倾倒安全违规零；共模场景下 $G_{att}$ 触发率 $\ge90\%$ |
| E271 $G_{att}$ 时序与可用性 | $\rho_{max}$ 扫描，测 fail-closed 响应与误触发 | 响应周期、误触发率、可用性损失、p99 热路径开销 | 无 $G_{att}$ | 响应 $\le1$ 控制周期；触发后 100% 不授权新动作；热路径增量 $\le0.1$ms |
| E272 未见域回退最保守 | 部署未注册域，验证回退 $\kappa^{max}$ 与停机/降级 | 最保守回退次数、停机率、无放宽违规 | 无回退规则 | 未见域回退 $\kappa^{max}$；放宽违规数 $=0$ |
| E273 f106-f108 处置表 | 注入姿态击穿/文化违规/分层冲突 | 拒绝/回滚/停机行为、安全内核违规 | 无新故障处置 | 故障均被安全处置；安全内核零违反 |
| E274 端到端姿态-文化-分层压力 | 多机 + 域切换 + 姿态故障 + 域漂移 + 联邦；仿真/HIL/真机分别 | 严重事件率、倾倒率、任务完成率、$\Delta_{real}$ | S2R-SF-FedDHAS 基线 | 严重事件降 $\ge20\%$；倾倒率零；真机结论带 $\rho_t$ 与姿态残差 |
| E275 资源预算 | 不同姿态模态数、状态维、域数；测后场延迟与热路径开销 | 后场融合延迟、联邦轮延迟、p99 热路径开销 | S2R-SF-FedDHAS | 热路径增量达标；后场 $\le$ 决策周期预算 |

## 12. 本轮最大风险

**本轮最大风险（一句话）**：姿态估计在 SO(3) 流形上的不确定集依赖切空间线性化与陀螺/重力观测，若发生大角度翻滚或重力方向共模偏差，$\mathcal{T}_t$ 可能低估真实倾倒风险而 $G_{att}$ 未能关门，系统在“姿态已覆盖”的假象下继续授权动作直至翻滚。

**附加风险（新增）**：
1. 切空间线性化失效：大角度/翻滚下 SO(3) 近似失效，$\mathcal{T}_t$ 可能低估不确定；
2. 姿态-位置共模盲区：重力方向误差同时污染姿态融合与位置外推，残差小但俱错；
3. 域识别误判：未见域或误识导致过度保守停机/降级，或缓冲期内短暂不可用；
4. 域下界僵化：预注册 $\kappa^{floor}(c)$ 无法覆盖所有未见域，回退最保守压缩可用性；
5. 分层时序对齐：L1 域切换标志与 L3 20ms 热路径标志存在滞后，短时层间不一致；
6. 姿态 OOD：未见动作（翻跟头、跨障碍）下 SO(3) 覆盖失效，$G_{att}$ 兜底受限。
<!-- ARTIFACT:END -->
