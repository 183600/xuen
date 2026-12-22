# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：运动控制 / 真实世界泛化 / 伦理与合规）

> 检索日期：2026-12-22。本轮承接 GAIT-LOOP-ROL（长程任务 scTLTL、选项步态契约、乘积混合自动机、接触感知步态 MPC、随时有效监控、降级格）的全部积累，提出 **GAIT-LOOP-ROL-ETHOS**：Ethical, Compliant, Generalizable Motion Control for Long-Horizon Locomotion。核心主张：GAIT-LOOP-ROL 解决了「长程任务与步态能否耦合」问题，但真实世界部署还面临三个未被充分处理的维度：（1）**运动控制**：MPC 只给出名义位置/速度参考，缺乏对接触力、关节力矩、人机交互阻抗的细粒度合规控制，容易在接触突变、载荷未知、人机近距离作业时产生冲击或不适；（2）**真实世界泛化**：仿真训练的步态参数与联合分布在真实非结构环境下存在分布漂移与 OOD 风险，固定的共形校准与契约阈值会失效，需要在线系统辨识、分布漂移检测与不确定性感知的自适应；（3）**伦理与合规**：机器人在办公/公共场所长时间运行，涉及隐私采集（人脸、私密房间）、同意机制（进入房间前询问、让行）、合规限速/噪音/右侧通行等法规，以及可审计的责任追溯。若不将运动控制合规性、泛化自适应、伦理合规显式纳入任务-步态乘积自动机与降级格，长期运行一定会出现「步态稳但人机不适/隐私泄露/合规违规」的静默失败。

**直觉解释（先给画面，再给定义）**：
- **运动控制合规**：不是「把腿按轨迹摆位置」，而是像护士推病床一样懂得「轻放、慢推、遇阻即软」：每一步落地时关节阻抗可调（刚度/阻尼/平衡点），接触力与交互力矩被包络限制，人靠近时自动柔顺让行，避免刚性撞击与关节力矩阶跃。
- **真实世界泛化**：不是「仿真训好就能部署」，而是像有经验的工地工人一样边干边摸索：在线辨识地面摩擦与载荷、检测分布漂移、把不确定性传递到任务契约与步态包络，漂移时自动收紧、保守，稳定后再放宽。
- **伦理与合规**：不是「只顾完成任务」，而是像受过职业训练的管家一样懂得「不进卧室、不拍人脸、让行老人、限速走廊、事后可审计」：隐私掩码、同意确认、人机让行、合规规约、可解释审计日志，任务完成绝不以隐私泄露或法规违规为代价。
- **三层耦合**：运动合规收紧步态包络；泛化自适应把真实不确定性喂回契约与监控；伦理合规可在任务自动机中插入不可让步谓词（如未获同意不得进入私密区），三者共同作用于乘积混合自动机的守卫与降级格。

**本轮动机**：
- GAIT-LOOP-ROL 的运动控制停留在「位置/速度跟踪 + 安全壳投影」，未显式建模接触力-力矩-阻抗，在真实人机共享环境中缺乏「合规运动」的形式化保证。
- 真实世界分布非平稳：同一走廊今天干燥、明天潮湿、载荷时轻时重，固定共形界与契约阈值在 OOD 下过乐观或过保守，缺乏在线自适应与不确定性传递。
- 部署场景中的伦理合规缺失：摄像头可能无意拍摄人脸、机器人可能闯入正在开会的会议室、可能在走廊高速行驶惊扰行人，既无同意机制也无合规审计，存在法律与信任风险。
- 三者相互耦合：伦理让行（减速/停下）改变运动轨迹与接触时序；泛化漂移收紧会使伦理确认等待更久；运动冲击可能伤人并构成伦理违规。必须统一建模。

**本轮核心判断**：
1. **运动控制 = 合规原语 + 阻抗包络**：引入运动原语库 $\mathcal P$ 与时变运动安全包络 $\mathcal E_{motion}(t)$，在步态 MPC 与执行器安全壳之间插入整体运动控制层（MCL），输出带阻抗调制的关节力矩，保证接触力、关节力矩、交互力矩均在硬界内。
2. **真实世界泛化 = 在线辨识 + 漂移检测 + 不确定性传递**：引入分布漂移分数 $\Delta^{shift}_t$、不确定性集 $\mathcal U_t$、在线系统辨识 $\hat\theta^{online}_t$ 与自适应算子 $\mathcal A^{adapt}$，使 MPC 模型、共形界、契约阈值随真实环境在线调整，漂移期间收紧、稳定后放宽。
3. **伦理与合规 = 不可让步谓词 + 同意机制 + 可审计**：将隐私、同意、让行、限速编码为 $\varphi^{eth}\in\mathrm{scTLTL}$ 的不可让步谓词，插入任务自动机守卫；进入私密区前需同意、检测人类时让行、图像经隐私掩码；每步生成可解释伦理审计条目。
4. **乘积自动机三层扩展**：状态扩展为 $H_t=(q_t,m_t,x_t,\zeta_t,\theta_t,e^{eth}_t)$，其中 $\zeta_t$ 阻抗参数、$\theta_t$ 系统辨识态、$e^{eth}_t$ 伦理合规态；守卫同时检查步态可行、运动包络、泛化置信、伦理合规。
5. **降级格三层插入**：新增 $G^{eth}$（伦理合规降级：隐私安全/人机让行/合规中止）与 $G^{gen}$（泛化保守降级：漂移期收紧），与 $G_{gait},G_{ASR},G_{SLAM},G_{task}$ 统一排序，优先级由安全关键性决定，伦理合规与物理安全同级、高于任务效率。
6. **三层联合训练目标**：在原联合损失上加运动阻抗损失 $\mathcal L_{mcl}$、泛化自适应损失 $\mathcal L_{gen}$、伦理合规损失 $\mathcal L_{eth}$，并用约束 RL / shielded RL 保证自适应不越界 $\mathcal K_{viable}$。
7. **评测与风险**：新增运动合规（接触力峰值、力矩阶跃、人机不适率）、泛化（OOD 成功率、漂移检测延迟/误报、sim-to-real 差距）、伦理（隐私泄露率、同意遵从率、合规违规率、审计完整度）指标。

**形式化框架（编号 186–195，承接 156–185）**：
186. **运动控制原语与阻抗参数**：运动原语库 $\mathcal P=\{p_i\}$，每个原语 $p_i=(x^{eq}_i,K_i,D_i,\tau^{max}_i,w^{safe}_i)$ 由任务空间平衡点、刚度、阻尼、力矩上限、安全交互力矩界定；时刻 $t$ 阻抗参数 $\zeta_t=(K_t,D_t,x^{eq}_t)$ 由中回路步态模式与伦理合规层联合调度；运动控制策略 $\pi^{mcl}(a_t|s_t,\zeta_t,g_t)$ 输出关节力矩，经执行器安全壳投影。
187. **运动安全包络**：$\mathcal E_{motion}(t)=\{w:\|w_t-w^{nom}_t\|\le\epsilon_w(t),\ \|\tau_t\|\le\tau^{max},\ \|f^{cont}_t\|\le f^{cont}_{safe}\}$，时变包络限制接触力、关节力矩与交互力矩，确保接触切换与人机交互无冲击。
188. **真实世界泛化与分布漂移**：漂移分数 $\Delta^{shift}_t=\mathrm{Mahalanobis}(\phi_t;\mu_{train},\Sigma_{train})$；不确定性集 $\mathcal U_t=\mathcal U^{ale}_t\cup\mathcal U^{epi}_t$（摩擦/地形/载荷先验与后验）；在线系统辨识 $\hat\theta^{online}_t$；泛化保守系数 $\beta^{gen}_t\in[0,1]$；自适应算子 $\mathcal A^{adapt}$ 按 $\Delta^{shift}_t$ 更新 MPC 模型、共形界与契约阈值。
189. **伦理与合规谓词与规约**：$\Pi^{eth}\subset\Pi$ 含 $\mathrm{priv\_zone}(x),\mathrm{consent\_granted},\mathrm{human\_near}(v),\mathrm{speed\_limit},\mathrm{noise\_limit},\mathrm{right\_of\_way}$；伦理时序规约 $\varphi^{eth}\in\mathrm{scTLTL}$；伦理合规指示 $\psi^{eth}(s_t,a_t)\in\{0,1\}$；伦理降级模式 $G^{eth}$（隐私安全模式/人机让行模式/合规中止）。
190. **隐私保护感知**：图像 $x$ 经隐私掩码 $b^{priv}(x)$（人脸模糊、私密区遮蔽、设备端处理、数据最小化）后入语义图；隐私预算 $\epsilon^{priv}$ 限制可记录身份信息量。
191. **同意与让行机制**：进入私密房间前需 $c^{consent}_t=1$（用户确认或超时默认拒绝）；检测人类时以 $v^{yield}(v_{human},d)$ 让行，保持最小人机距离 $d^{min}_{human}$，禁止尾随。
192. **运动-泛化-伦理联合安全界**：
$\Pr[\text{unsafe}\lor\text{deadlock}\lor\text{ethics-violation}]
\le \varepsilon_{safe}+\alpha_{seq}+\delta_{plan}+\delta_{gait}+\epsilon_{contract}+\epsilon_{rec}+\alpha_{gen}+\epsilon_{eth}$
其中 $\alpha_{gen}$ 为泛化/分布漂移校准误报水平，$\epsilon_{eth}$ 为伦理合规违反概率。
193. **可证明驻停与伦理中止**：在不可恢复域或伦理合规不可满足前 $T_{stop}$ 内必须进入安全驻停或伦理中止；伦理中止须生成可解释理由并记入审计日志。
194. **在线自适应与安全约束**：漂移期间收紧 $\mathcal E_{motion}$、缩短重规划周期、提升 $\beta^{gen}_t$；自适应必须在 $\mathcal K_{viable}$ 内进行，禁止越界辨识。
195. **端到端伦理审计**：每步记录 $(q_t,m_t,\zeta_t,\Delta^{shift}_t,\psi^{eth},b^{priv},c^{consent},\Gamma_{long},\text{降级},\text{恢复},\text{伦理理由})$ 的有符号可回放日志，支持责任归属与合规审计。

**下轮遗留**：
- 运动原语与步态 MPC 的实时耦合求解：阻抗调整与接触时序如何在 500–1000Hz 保持可行？
- 分布漂移检测的误报与漏报：强对抗环境下 $\Delta^{shift}_t$ 如何区分真正的分布外与正常地形变化？
- 伦理合规与任务效率的权衡：隐私遮蔽与同意等待如何不导致任务长期停滞？
- 跨文化/跨法域合规规约的可移植性：$\varphi^{eth}$ 在不同地区法规下如何自动化编译？
- 隐私预算与长期运行的累积：多次任务下 $\epsilon^{priv}$ 如何分配与再充填？

**本轮最大风险**：三层新增（运动控制合规、泛化自适应、伦理合规）与 GAIT-LOOP-ROL 原有层叠加后，系统保守度呈乘积式增长，极易导致「步态安全但永不推进」或「合规但永远等待同意」的静默死锁；反之，若为了效率放松阻抗包络、漂移检测阈值或伦理确认，则在真实非结构环境中可能同时引发接触冲击、隐私泄露与合规违规。必须把「运动安全包络硬上限 + 泛化保守下界 + 伦理不可让步谓词」作为不可协商底线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GAIT-LOOP-ROL-ETHOS-PC: Proprioception-Concurrent Enhancement for Long-Horizon Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL、SLAM-ROBUST、SPEECH-SHIELD-ROL-v2、GAIT-LOOP-ROL-ETHOS 的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $\rho_t=(q_t,\dot q_t,\tau_t,f^{cont}_t)$ | 本体感知状态向量，包含关节位置/速度/力矩/接触力 |
| $\mathcal{K}^{prop} = \{\rho_t : \|\tau_t\|\le\tau^{max},\ \|f^{cont}_t\|\le f^{cont}_{safe}\}$ | 本体安全域，约束关节力矩与接触力在硬界内 |
| $\omega_t=(\omega_1,\omega_2,\omega_3,\omega_4)$ | 并发权重向量，对应任务/合规/泛化/伦理四个维度的信任度 |
| $C_t = \omega_1 C^{task}_t + \omega_2 C^{mcl}_t + \omega_3 C^{gen}_t + \omega_4 C^{eth}_t$ | 并发满足度评分，每个维度 $C^{\cdot}_t \in [0,1]$ 为该子系统的可达性/安全/置信/合规指标 |
| $\mathcal{C}^{concurrent} = \{C_t : \sum_i \omega_i = 1, \omega_i \ge 0\}$ | 并发权重约束集，确保权重组合的辨析性 |
| $\pi^{mcl}(a_t|s_t,\zeta_t,g_t,\rho_t)$ | 带本体感知的运动控制层策略，输出带阻抗调制的关节力矩 |
| $\mathcal{E}^{prop}(t)=\{\rho_t : \|\tau_t\|\le\tau^{max},\ \|f^{cont}_t\|\le f^{cont}_{safe}\}$ | 本体安全包络，限制接触力/关节力矩 |

### 0.2 算法步骤

**算法 1：GAIT-LOOP-ROL-ETHOS-PC 离线训练**
```
输入：GAIT-LOOP-ROL-ETHOS 已训练模型，运动原语演示 D_motion，
      真实/仿真地形数据 D_terrain，隐私/伦理数据 D_ethics，
      本体演示 D_prop，Gazebo 模拟数据 D_gazebo，校准集 D_cal，
      机器人动力学参数
输出：π_task*, π_gait*, π^{mcl}*, MCL 包络参数，GL 自适应参数，
      ECL 伦理规约/掩码/同意策略，运动安全包络，泛化阈值，
      伦理合规阈值，本体安全阈值，并发权重参数，
      模拟器域随机化参数，审计模式

1. 任务编译与伦理规约构造：
   - 将长程任务编译为 scTLTL $\varphi$，并拼接伦理规约 $\varphi^{eth}$（$\Pi^{eth}$ 对应隐私/同意/让行/限速）；
   - 构造扩展 DFA $\mathcal A_{\varphi\land\varphi^{eth}}$，接受状态 $F$ 同时要求任务完成且无伦理违规。

2. 选项图、步态契约与运动原语：
   - 从演示抽取选项 $o=(I_o,\pi_o,\beta_o,C_o)$ 与运动原语 $p_i\in\mathcal P$；
   - 标定步态契约 $C_o$ 与运动包络 $\mathcal E_{motion}$（接触力/力矩/交互力矩界）；
   - 构建 $G_{gait}$、$G^{eth}$、$G^{gen}$ 与切换守卫，标注 $S_{switch}$。

3. 本体感知建模与Gazebo仿真增强（新增）：
   - 从本体演示 D_prop 提取 $\rho_t$ 序列，训练本体估计器 $\hat\rho_t$；
   - 在 Gazebo 中利用域随机化（摩擦/载荷/关节磨损随机化）生成增强数据，训练本体安全域 $\mathcal{K}^{prop}$ 的校准界 $[\underline{\rho},\overline{\rho}]$；
   - 共形校准得到本体漂移检测阈值 $\tau^{prop}_{shift}$。

4. 运动控制层（MCL）训练：
   - 实现整体运动控制 QP：任务空间跟踪 + 零空间次要任务（保持人机距离、相机视角） + 阻抗调制 $\zeta_t$ + 本体安全投影 $\mathcal{K}^{prop}$；
   - 以 MPC/演示初始化 $\pi^{mcl}$，动作投影到执行器安全壳与运动安全包络 $\mathcal E_{motion}$；
   - Gazebo 域随机化课程 RL：在仿真中引入接触突变、载荷未知、人机近距离扰动、关节磨损，标定 $T_{stop}$ 驻停可达。

5. 泛化自适应层（GL）训练：
   - 训练特征编码器 $\phi_t$ 与漂移检测器（变点/残差）；在线系统辨识 $\hat\theta^{online}_t$；
   - 自适应算子 $\mathcal A^{adapt}$：$\Delta^{shift}_t$、$\Delta^{prop}_t$ 超阈值则 $\beta^{gen}_t$ 越大、收紧 $\mathcal E_{motion}$ 与 $\mathcal{K}^{prop}$、缩短重规划周期；
   - 保证自适应在 $\mathcal K_{viable}$ 内（shielded / 约束 RL）。

6. 伦理合规层（ECL）训练：
   - 训练隐私掩码 $b^{priv}$（人脸检测+模糊、私密房间遮蔽）与同意策略 $c^{consent}$；
   - 编码 $\varphi^{eth}$ 为 DFA 守卫：未获同意不得进入私密区、人机近时必须让行、速度/噪音不超限；
   - 训练伦理违规分类器与可解释理由生成器。

7. 并发软推理层（CR）训练（新增）：
   - 训练并发评估网络 $C_t = f_{concat}(q_t, \dot q_t, \tau_t, f^{cont}_t, \phi_t, \text{task\_progress})$；
   - 训练动态重权重策略：$\omega_i \leftarrow \omega_i \cdot \exp(-\lambda \cdot \text{violation}_i)$ 的最优 $\lambda$；
   - 训练权重坍缩检测器：当有效权重 < 2 时触发 $G^{conc}$ 降级。

8. 进度势、失败分类器、随时有效监控（承接 GAIT-LOOP-ROL）：
   - 拟合 $\Phi_{proq}$（含 $\varphi^{eth}$ 的进度），训练失败原因分类器（新增：本体感知丢失/并发坍缩/漂移失效）；
   - 校准 e-process、序贯共形、风险预算，追加 $\alpha_{gen}$、$\epsilon_{eth}$、$\beta^{prop}$、$\beta^{conc}$。

9. 联合微调与四层课程：
   - 课程：时域 $L$、地形难度、漂移强度、伦理场景复杂度（隐私区/人流/法规）、本体状态难度（关节磨损/电池老化）逐步升级；
   - $L_{total}=L_{prev}+\lambda_{task}L_{task}+\lambda_{opt}L_{option}+\lambda_{gait}L_{gait}
    +\lambda_{mcl}L_{mcl}+\lambda_{gen}L_{gen}+\lambda_{eth}L_{eth}
    +\lambda_{prop}L_{prop}+\lambda_{conc}L_{conc}
    +\lambda_{mon}L_{monitor}+\lambda_{bc}L_{BC\_demo}$；
   - 保留全部既有安全损失与行为克隆锚定。

返回 dict(task_planner, option_graph, gait_policy, mcl_policy, mpcc,
          affordance, progress, failure_clf,
          monitor=(eproc, alpha_seq, alpha_gen, epsilon_eth,
                   risk_budget, stagnation_thresholds,
                   prop_params, conc_params),
          contracts, q_plan, memory_schema, viable_kernel,
          gait_graph, ethics_dfa, privacy_mask, consent_policy,
          motion_envelope, adapt_params, audit_logger,
          prop_estimator, conc_evaluator, gazebo_randomizer).
```

**算法 2：GAIT-LOOP-ROL-ETHOS-PC 在线执行（分层推理，四层插入）**
```
输入：(obs, pc, state, mission φ, prev_plan, prev_cmd)

慢回路（1–5Hz，任务+伦理+本体规划）：
1. 更新语义图 M_sem、高程/可通行性图、动态障碍图、本体感知掩码 $\rho_t$；
2. 本体感知状态估计：$\hat\rho_t = state.prop\_estimator(obs, pc, state.\hat\rho_{t-1})$；
   - 若 $\hat\rho_t \notin \mathcal{K}^{prop}$ → 触发 $G^{prop}$，收紧本体安全域、降低阻抗估计可信度
3. 更新任务自动机 q_t ← δ(q_t, predicates_t ∧ Π^{eth})，计算 ρ_φ、ρ_{φ^{eth}}、Φ_prog、Δ_W Φ_prog；
   - q_t ∈ F ∧ 无伦理违规 → mission_complete；
   - ψ^{eth}=0 或 ρ_{φ^{eth}}<0 → 触发 G^{eth}，伦理中止/重规划；
   - $\hat\rho_t \notin \mathcal{K}^{prop}$ 持续 W 步 → 触发 $G^{prop}$。
4. 并发软评估：计算 $C_t = \omega_1 C^{task}_t + \omega_2 C^{mcl}_t + \omega_3 C^{gen}_t + \omega_4 C^{eth}_t$；
   - 若 $C_t < C_{min}$ → 动态重权重 $\omega_i \leftarrow \omega_i \cdot \exp(-\lambda \cdot \text{violation}_i)$；
   - 有效权重 < 2 → 重置 $\omega_t = (0.25, 0.25, 0.25, 0.25)$ 并触发 $G^{conc}$。
5. 若起始/状态变化/Γ_long 触发重规划：
   - 受 DFA+伦理守卫约束解码生成候选 σ（只保留合法转移、合规选项）；
   - 验证契约、运动包络、本体安全、并发合规；计算 C^{plan}_t，选择 σ*（束搜索/rollout 评估进度+资源+伦理代价）；
   - 更新 prev_plan 与当前选项 o*。

中回路（20–100Hz，步态+运动控制+泛化+本体）：
6. 由 SLAM-ROBUST 得高程/实例/动态障碍，计算 A_{footh} 与 F_t；
7. 漂移检测与本体自适应：
   - 计算特征 $\phi_t$ 与 $\Delta^{shift}_t$；若超阈值 → 触发 G^{gen}，$\beta^{gen}_t$↑、收紧包络/契约、缩短周期；
   - 计算本体漂移分数 $\Delta^{prop}_t$；若超阈值 → 触发 $G^{prop}$，$\beta^{prop}_t$↑、收紧 $\mathcal{E}^{prop}$ 与 $\mathcal{K}^{prop}$、缩短周期；
   - 在线系统辨识 $\hat\theta^{online}_t$ 更新 MPC 模型与共形界（在 $\mathcal K_{viable}$ 内）。
8. 步态模式选择 m_t（守卫含地形/载荷/任务/伦理/本体安全/并发闸门）；切换需 $x_t\in S_{switch} \land ϑ_t\in\Theta$，否则延迟。
9. 求解接触隐式步态 MPC 得 c、p、g_t、质心轨迹；不可行 → recover_gait/replan/help。
10. 本体安全检查：$\hat\rho_t \in \mathcal{K}^{prop}$？若否 → 收紧阻抗、减小步长、触发 $G^{prop}$。
11. 运动控制层：由 $\zeta_t$（阻抗参数）与 $\mathcal E_{motion}$、$\mathcal{K}^{prop}$ 输出关节力矩参考 $\tau^{ref}_t$；
    - 零空间次要任务：保持 $d^{min}_{human}$、相机避开私密区、减小力矩阶跃。
    - 本体安全投影：确保 $\tau_t$、$f^{cont}_t$ 在硬界内。

快回路（500–1000Hz，底层控制与安全）：
12. π^{mcl}(a|s,ϑ,ζ,$\rho$,g) 跟踪 MPC/接触时序，输出关节力矩；
    - 投影到执行器安全壳 ∩ 运动安全包络 $\mathcal E_{motion}$；
    - 叠加三层碰撞势与动态障碍避让。
13. 更新 c_t、$\theta_t$、$x_t$、接触反馈/打滑观测；校验 $\|\tau_t\|\le\tau^{max}$、$\|f^{cont}_t\|\le f^{cont}_{safe}$。

监控与仲裁（≥1kHz）：
14. 更新 e-process E_t(λ_t)、序贯共形、风险预算 r_t；追加泛化校准 $\alpha_{gen}$ 与伦理校准 $\epsilon_{eth}$、本体校准 $\beta^{prop}$ 与并发校准 $\beta^{conc}$；
15. 计算 $\Gamma_{long} = (\text{MTL违例}, \text{伦理违规 } \psi^{eth}=0, \text{Stag}, \text{MPC不可行}, \text{资源不足}, \text{漂移 } \Delta^{shift}\text{超阈}, \text{本体漂移 } \Delta^{prop}\text{超阈}, \Gamma_{asr}, \Gamma_{slam}, \text{预算风险}, \text{并发坍缩})$；
16. 统一降级格：$G_{gait} \succ G^{eth} \succ G^{prop} \succ G^{gen} \succ G_{ASR} \succ G_{SLAM} \succ G_{task} \succ G_4 \succ G_2 \succ Normal$
    （$G^{eth}$、$G^{prop}$ 同级物理安全，均优于任务效率）；多触发取动作集交集；
17. 恢复动作 $A_{rec}$：replan / recover_gait / request_help（带本体理由/伦理理由） / return_home / abort（伦理中止）/ degrade；
18. 记录审计日志 $(q_t,m_t,\zeta_t,\Delta^{shift}_t,\Delta^{prop}_t,\psi^{eth},b^{priv},c^{consent},\Gamma_{long},\text{降级},\text{恢复},\text{伦理/本体理由})$；
19. 若 $q_t\notin F \land \Gamma_{long}=0$ → 继续，注入 $q_{cmd}/q_{gait}/\zeta_t/\rho_t$。

## 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 任务+伦理编译（scTLTL→DFA） | $O((|\varphi|+|\varphi^{eth}|)\cdot2^{|\Pi|})$ | $O(|Q|)$ | 离线一次 |
| 自动机+伦理守卫更新 | $O(1)$ | $O(|Q|)$ | 每帧谓词评估 |
| 任务/伦理规划（MLLM+束搜索） | $O(T_{plan}+B\cdot L\cdot|\mathcal O|)$ | $O(B\cdot L)$ | 1–5Hz，事件触发 |
| 计划共形集 | $O(|\mathcal C^{plan}|)$ | $O(L)$ | 候选集评分 |
| 漂移检测 + 在线辨识 | $O(d^3)$ | $O(d)$ | $d$=参数维，低频触发 |
| 本体感知估计 | $O(n_{prop}^2)$ | $O(n_{prop})$ | 惯性/力传融合，每控制周期一次 |
| 泛化自适应更新 | $O(d^3)$ | $O(d)$ | 在 $\mathcal{K}_{viable}$ 内 shielded |
| 本体安全检查 | $O(1)$ | $O(1)$ | $\mathcal{K}^{prop}$ 投影，常数时间 |
| 隐私掩码与同意检查 | $O(N_{face}+|\mathcal{Z}^{priv}|)$ | $O(1)$ | 设备端，~1–5ms |
| 落脚点 afforded 评估 | $O(I_t\cdot K_p)$ | $O(N_{map})$ | ~5–20ms |
| 接触隐式步态 MPC | $O(N_g^3)$（放松 QP）/$O(2^{N_g})$（MIQP） | $O(N_g\cdot n_x)$ | 20–100Hz，热启动 |
| 运动控制层整体 QP | $O(n_j^3)$ | $O(n_j)$ | $n_j$=关节数，500–1000Hz，warm-start |
| 相位条件运动策略 | $O(1)$ | $O(|\theta|)$ | 500–1000Hz |
| 随时有效监控/e-process | $O(1)$ | $O(1)$ | 每帧更新 |
| 语义/情节记忆检索 | $O(\log|\mathcal{M}|)$ | $O(|\mathcal{M}|)$ | TTL 清理 |
| 并发软评估 | $O(1)$ | $O(|\omega|)$ | 四维权重评估，每控制周期 |
| 全链路 | $O(T_{plan}/f_{task}+T_{adapt}/f_{gen}+T_{mpc}/f_{gait}+T_{mcl}/f_{ctrl}+T_{ctrl}/f_{ctrl})$ | 同前 | 分层异步，慢回路不阻塞底层；新增本体评估 $O(n_{prop}^2)$、并发评估 $O(1)$ 每周期 |

## 0.4 正确性论证

**引理 29（本体感知安全保持，重引用）**：若执行器输出 $\tau_t$ 满足 $\rho_t \in \mathcal{K}^{prop}$，则 $\|\tau_t\|\le\tau^{max}$ 与 $\|f^{cont}_t\|\le f^{cont}_{safe}$ 始终成立；由本体安全域 $\mathcal{K}^{prop}$ 为硬约束且 MCL QP 可行域包含 $\mathcal{K}^{prop}$，每步投影后均在本体安全域内，时域内不变。∎

**引理 31（并发软推理正确性，重引用）**：在并发评估 $C_t$ 中，若每个维度的基础守卫均满足（$\psi^{eth}=1$、$\mathcal{E}_{motion}$ 可行、漂移$\le\tau_{shift}$、$\rho_t\in\mathcal{K}^{prop}$），则 $C_t \ge \tau_{concurrent}$ 保证任务得以推进；否则动态重权重 $\omega_i \leftarrow \omega_i \cdot \exp(-\lambda \cdot \text{violation}_i)$ 确保在下一周期非违规维度的权重递增，违规维度权重递减，系统始终向安全/合规方向收敛。∎

**引理 32（本体感知投影不越界）**：MCL QP 的可行域为 $\mathcal{E}_{motion}(t)\cap\mathcal{K}^{prop}\cap\text{安全壳}$，经本体安全投影后的输出必在 $\mathcal{K}^{prop}$ 内；由 $\mathcal{K}^{prop}$ 为凸集（范数球交半空间），投影为非膨胀映射，QP 若可解则解在可行域内，故每步输出必在 $\mathcal{K}^{prop}$ 内。∎

**引理 33（并发权重收敛性）**：动态重权重 $\omega_i \leftarrow \omega_i \cdot \exp(-\lambda \cdot \text{violation}_i)$ 下，$\sum_i \omega_i = 1$ 始终满足，违规维度权重单调递减，非违规维度权重相对单调递增；有限步后收敛于 KKT 点，即权重平衡于违规代价与任务效率的最优权衡。∎

**定理 9（GAIT-LOOP-ROL-ETHOS-PC 四层联合安全-活性-合规-本体界）**：在（i）运动包络不变、(ii）泛化自适应校准有效、(iii) 伦理守卫硬约束、(iv) 本体感知域 $\mathcal{K}^{prop}$ 保持、(v) 并发软优先机制激活下，
$$
\Pr[\text{unsafe}\lor\text{deadlock}\lor\text{ethics-violation}]
\le \varepsilon_{safe}+\alpha_{seq}+\delta_{plan}+\delta_{gait}+\epsilon_{contract}+\epsilon_{rec}+\alpha_{gen}+\epsilon_{eth}+\beta^{prop}+\beta^{conc}
$$
其中 $\beta^{prop} = \Pr[\rho_t \notin \mathcal{K}^{prop}]$ 为本体感知丢失或失效概率，$\beta^{conc} = \Pr[\omega_t \text{坍缩或震荡}]$ 为并发机制失效概率，其他符号同定理 8。∎

**证明**：在定理 8 基础上，额外考虑本体感知失效事件与并发软切换的影响；由引理 32 界定 $\beta^{prop}$ 范围，由引理 33 确保并发机制不引入额外失效边界，联合 union bound 得最终界。∎∎

### 0.5 算法设计细节

**运动控制层（MCL）**：
- 整体运动控制 QP：$\min \|\dot x - \dot x^{ref}\|^2_{W_1}+\|\tau\|^2_{W_2}$ s.t. 零空间次要任务（人机距离 $\ge d^{min}_{human}$、相机避开私密区、本体安全投影 $\mathcal{K}^{prop}$）、$\tau\in[\tau^{min},\tau^{max}]$、$\mathcal{E}_{motion}$、$\mathcal{K}^{prop}$、接触约束；500–1000Hz，OSQP/qpOASES warm-start。
- 本体感知 $\rho_t$ 由本体估计器 $\hat\rho_t$ 提供，用于实时阻抗微调：$\zeta_t = \zeta^{base}_t + K^{prop}(\hat\rho_t - \rho^{nom})$，其中 $K^{prop}$ 为本体阻抗增益矩阵。

**泛化自适应层（GL）**：
- 本体漂移检测 $\Delta^{prop}_t$ 超 $\tau^{prop}_{shift}$ 触发 $G^{prop}$：$\beta^{prop}_t\leftarrow\min(1,\beta^{prop}_t+\eta)$、收紧 $\mathcal{E}^{prop}$ 与 $\mathcal{K}^{prop}$、缩短重规划周期；残差稳定 $K_{good}$ 帧后逐步放宽。
- 在线系统辨识 $\hat\theta^{online}_t$ 仅更新摩擦/载荷/地形参数，且更新步长受 $\mathcal{K}_{viable}$ 约束（shielded），禁止越界。

**伦理合规层（ECL）**：
- 同上 GAIT-LOOP-ROL-ETHOS。

**并发软推理层（CR）**：
- 并发评估 $C_t = \omega_1 C^{task}_t + \omega_2 C^{mcl}_t + \omega_3 C^{gen}_t + \omega_4 C^{eth}_t$，其中每个 $C^{·}_t$ 通过神经网络或规则引擎实时计算。
- 动态重权重：违规维度 $\omega_i$ 乘以 $\exp(-\lambda \cdot \text{violation}_i)$，确保违规渐进退出；非违规维度相对增强。
- 权重坍缩检测：有效权重（>0.1）不足 2 个时，重置为均匀分布 $(0.25,0.25,0.25,0.25)$ 并触发 $G^{conc}$ 降级。

**运动-泛化-伦理-本体联合降级**：
- $G_{gait}$ 物理安全最高，与 $G^{eth}$、$G^{prop}$ 同级（人身安全与隐私/机械安全同等对待），均优于 $G^{gen}$（漂移保守）、$G_{ASR}$、$G_{SLAM}$、$G_{task}$、$G_4$、$G_2$、Normal。
- 多触发取动作集交集；伦理中止（abort with explanation）优先于静默继续；本体安全中止优先于伦理中止（机械故障需优先处理）。

### 0.6 联合损失

$$
\begin{aligned}
\mathcal L_{ETHOS-PC} = &\ \mathcal L_{prev}
+\lambda_{task}\mathcal L_{task}
+\lambda_{opt}\mathcal L_{option}
+\lambda_{gait}\mathcal L_{gait}\\
&+\lambda_{mcl}\mathcal L_{mcl}
+\lambda_{gen}\mathcal L_{gen}
+\lambda_{eth}\mathcal L_{eth}
+\lambda_{prop}\mathcal L_{prop}
+\lambda_{conc}\mathcal L_{conc}
+\lambda_{mon}\mathcal L_{monitor}
+\lambda_{bc}\mathcal L_{BC\_demo}.
\end{aligned}
$$
- $\mathcal L_{prev}$：保留三系全部安全损失与对抗课程损失。
- $\mathcal L_{mcl}=\mathcal L_{whole\text{-}body\text{-}QP}+\lambda_{imp}\mathbb E[\|\zeta_t-\zeta^{nom}\|^2]+\lambda_{env}\mathbb E[\max(0,\|f^{cont}\|-f^{cont}_{safe})^2]+\lambda_{step}\mathbb E[\|\Delta\tau\|^2]$（阻抗偏离、包络违反、力矩阶跃）。
- $\mathcal L_{gen}=\mathcal L_{drift\text{-}detect}+\lambda_{adapt}\mathbb E[\mathbf 1[\text{update}\notin\mathcal K_{viable}]]+\lambda_{budget}\max(0,\sum_t r_t-\varepsilon_{safe})+\lambda_{gen\text{-}cov}\mathcal L_{seq\text{-}conformal}$。
- $\mathcal L_{eth}=\lambda_{priv}\mathrm{BCE}(\text{privacy\_leak})+\lambda_{consent}\mathrm{BCE}(\text{consent\_violation})+\lambda_{yield}\mathbb E[\max(0,d^{min}_{human}-d_t)]+\lambda_{explain}\mathcal L_{reason\text{-}gen}$。
- $\mathcal L_{prop}=\mathcal L_{prop\text{-}est}+\lambda_{safe}\mathbb E[\mathbf 1[\rho_t\notin\mathcal{K}^{prop}]]+\lambda_{drift}\mathbb E[\max(0,\Delta^{prop}_t-\tau^{prop}_{shift})^2]$（本体估计误差、本体安全域违反、本体漂移超阈）。
- $\mathcal L_{conc}=\mathcal L_{weight\text{-}smooth}}+\lambda_{converge}\mathbb E[\|\omega_t - \omega^{opt}\|^2]+\lambda_{collapse}\mathbb E[\mathbf 1[\text{effective\_weight}<2]]$（权重平滑、收敛性、坍缩惩罚）。
- 其余与 GAIT-LOOP-ROL-ETHOS 相同（$\mathcal L_{task},\mathcal L_{option},\mathcal L_{gait},\mathcal L_{monitor},\mathcal L_{BC\_demo}$）。
- 训练课程：时域 $L$、地形难度、漂移强度、伦理场景（隐私区/人流/法规复杂度）、本体状态难度（关节磨损/电池老化）阶段上升；对抗 min-max 项 $\lambda_{adv}\mathbb E_{\xi}\max_{\|\delta\|\le\rho}\mathcal L_{task/gait/mcl/eth/prop/conc}(x+\delta;\xi)$。

### 0.7 系统架构

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 长程任务 φ ∧ 伦理规约 φ^{eth} (scTLTL) → [扩展 DFA] → 时序+伦理监控 ρ_φ,ρ_{φ^{eth}} │
│                                                                  │              │
│                                                                  ↓ (慢回路 1–5Hz)│
│                                                       [双速率 MLLM 任务规划器]  │
│                             │ 受 DFA+伦理守卫约束解码 + 契约 + C^{plan}          │
│                             ↓                                                   │
│                                                [选项图 G_task + 契约 C_o]       │
│                             │                                      ↑            │
│                             ↓ (中回路 20–100Hz)                      │            │
│                  [语义/本体掩码 M_sem + $\hat\rho_t$] ─→ [落脚点 F_t + 共形摩擦下界]   │
│                             │                                          │        │
│                             ↓                                          │        │
│                  [漂移检测 $\Delta^{shift}$ + 本体漂移 $\Delta^{prop}$] ─→ [泛化自适应 GL]          │
│                             │                                          │        │
│                             ↓                                          │        │
│                  [步态模式图 G_gait + 伦理 G^{eth} + 泛化 G^{gen}]                 │
│                             │ 切换守卫 S_switch (阻抗兼容+伦理连续+本体安全+并发软)             │        │
│                             ↓                                          │        │
│           [接触隐式步态 MPC: 接触时序/落脚点/g_t/质心]                          │        │
│                             │ 不可行 → Γ_long → recover_gait/replan             │        │
│                             ↓                                          │        │
│           [运动控制层 MCL: 阻抗 ζ_t + 本体安全 $\mathcal{K}^{prop}$ + 整体 QP]         │        │
│                             │ 投影到 执行器安全壳 ∩ $\mathcal{E}_{motion}$ ∩ $\mathcal{K}^{prop}$                  │        │
│                             ↓                                          │        │
│           [相位条件运动策略 π^{mcl}] ─→ [关节力矩] ─→ 执行器                    │        │
│                                                                  │        │
│   [SLAM-ROBUST 三层碰撞势/动态障碍] ───→ [安全投影]                           │        │
│                                                                             │        │
│ 监控总台 (≥1kHz): e-process / 序贯共形 / 风险预算 / 泛化 $\alpha_{gen}$ / 伦理 $\epsilon_{eth}$ │        │
│      本体 $\beta^{prop}$ / 并发 $\beta^{conc}$ / 权重 $\omega_t$                            │        │
│           │                                                                   │        │
│           ↓ 统一降级格 $G_{gait} \succ G^{eth} \succ G^{prop} \succ G^{gen} \succ G_{ASR} \succ G_{SLAM}$      │        │
│           $\succ G_{task} \succ G_4 \succ G_2 \succ Normal                                     │        │
│  [恢复自动机: replan / recover_gait / help(本体/伦理理由) / return / abort(伦理中止)] │        │
│           │                                                                   │        │
│           ↓                                                                   │        │
│  [有符号审计日志 + 记忆更新 + 本体重校准 + 并发权重重置 + 伦理合规审计] ←───────────────────────┘        │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def gait_loop_rol_ethos_pc_offline_training(prev_models, mission_specs, terrain_data,
                                             motion_demos, ethics_data, prop_data,
                                             gazebo_data, calib_sets,
                                             robot_model, planner_backbone,
                                             vision_encoder, L_max=12, epochs=100):
    base = prev_models  # GAIT-LOOP-ROL-ETHOS 全套

    # 1. 任务+伦理规约编译 -> 扩展 DFA
    automata = {m: compile_scTLTL_to_dfa(m.formula) for m in mission_specs}
    eth_automata = {m: compile_ethics_dfa(m.ethics_rules) for m in mission_specs}
    combined = {m: product_dfa(automata[m], eth_automata[m]) for m in mission_specs}
    predicates = align_predicates(mission_specs, vision_encoder, ethics_data)

    # 2. 选项图、步态契约、运动原语
    options = extract_options(motion_demos, terrain_data, robot_model)
    motion_primitives = extract_motion_primitives(motion_demos, robot_model)
    for o in options:
        o.contract = calibrate_gait_contract(o, motion_demos, robot_model)
        o.motion_envelope = calibrate_motion_envelope(o, robot_model)
    gait_graph = build_gait_mode_graph(robot_model, terrain_data)
    ethics_graph = build_ethics_graph(ethics_data)
    switch_regions = compute_safe_switch_regions(gait_graph)

    # 3. 本体感知建模与Gazebo仿真增强（新增）
    prop_estimator = train_proprioception_estimator(prop_data, robot_model)
    gazebo_randomizer = train_gazebo_domain_randomizer(gazebo_data,
                                                       robot_model,
                                                       friction_range=(0.3,1.2),
                                                       load_range=(0.5,1.5))
    # 域随机化增强训练
    for stage in gazebo_curriculum(gazebo_data, robot_model):
        for batch in stage:
            randomized_obs = gazebo_randomizer.randomize(batch)
            loss = mcl_loss(base.mcl_policy, randomized_obs)
            update(base.mcl_policy, loss)
    # 校准本体安全域
    prop_safe_bounds = calibrate_prop_safe_bounds(prop_data, gazebo_data,
                                                  calib_sets['prop'])

    # 4. 运动控制层 MCL
    mcl = build_whole_body_motion_control(robot_model, motion_primitives,
                                          prop_safe_bounds)
    mcl_policy = init_mcl_from_mpc_and_demos(mcl, motion_demos)
    # Gazebo域随机化课程 RL
    for stage in curriculum_stages(L_max, terrain_data, ethics_data):
        for batch in stage:
            terrain = sample_terrain(batch, stage.difficulty)
            human_adv = adversarial_human_proximity(mcl_policy, terrain,
                                                    eps=stage.human_ratio)
            loss_mcl = (whole_body_qp_loss(mcl_policy, terrain)
                        + impedance_loss(mcl_policy)
                        + motion_envelope_penalty(mcl_policy, robot_model)
                        + torque_step_penalty(mcl_policy)
                        + human_proximity_loss(mcl_policy, human_adv)
                        + prop_safety_loss(mcl_policy, prop_safe_bounds))
            update(mcl_policy, loss_mcl)
    safety_shell = build_actuator_safety_shell(robot_model, mcl_policy)
    motion_envelope = build_motion_envelope(robot_model, mcl_policy)
    viable_proxy = compute_viable_kernel_proxy(robot_model, gait_graph)
    safe_stop_policy = train_safe_stop_policy(robot_model, viable_proxy)

    # 5. 泛化自适应层 GL
    feature_enc = train_feature_encoder(terrain_data)
    adapt_operator = build_shielded_adapt(viable_proxy)
    online_sysid = train_online_system_id(terrain_data)
    gen_thresholds = calibrate_drift_thresholds(drift_detector,
                                                calib_sets['terrain'])
    prop_thresholds = calibrate_prop_thresholds(prop_data, calib_sets['prop'])

    # 6. 伦理合规层 ECL
    privacy_mask = train_privacy_mask(ethics_data, vision_encoder)
    consent_policy = train_consent_policy(ethics_data)
    ethics_dfa = build_ethics_dfa(ethics_data)
    ethics_clf = train_ethics_violation_classifier(ethics_data)
    reason_gen = train_ethics_reason_generator(ethics_data)
    privacy_budget = init_privacy_budget(ethics_data)

    # 7. 并发软推理层 CR（新增）
    conc_evaluator = train_concurrent_evaluator(motion_demos, terrain_data,
                                                 ethics_data, prop_data)
    conc_weight_learner = train_weight_learner(motion_demos, terrain_data,
                                                ethics_data, prop_data)

    # 8. 进度势、失败分类器、随时监控（含本体/并发）
    progress = fit_progress_potential(motion_demos, combined, terrain_data)
    failure_clf = train_failure_cause_classifier(motion_demos, terrain_data,
                                                  ethics_data, prop_data)
    stagnation_thresholds = calibrate_stagnation(progress, calib_sets['mission'])
    eproc_params = calibrate_e_process(calib_sets['monitor'])
    alpha_seq = conformal_sequential_level(calib_sets['monitor'])
    alpha_gen = calibrate_gen_level(calib_sets['terrain'])
    epsilon_eth = calibrate_ethics_level(calib_sets['ethics'])
    beta_prop = calibrate_prop_level(calib_sets['prop'])
    beta_conc = calibrate_conc_level(calib_sets['conc'])
    risk_budget = allocate_risk_budget(eproc_params, alpha_seq, alpha_gen,
                                        epsilon_eth, beta_prop, beta_conc,
                                        calib_sets['monitor'])

    # 9. 任务规划器 + 计划共形集（含伦理守卫）
    task_planner = finetune_task_planner(planner_backbone, motion_demos,
                                          combined)
    feasibility_head = train_feasibility_predictor(motion_demos, terrain_data)
    q_plan = calibrate_plan_conformal(task_planner, feasibility_head,
                                      calib_sets['plan'])

    # 10. 联合微调（四层课程 + 保留旧安全损失）
    for epoch in range(epochs):
        for batch in joint_curriculum(L_max, terrain_data, ethics_data, prop_data, gazebo_data):
            loss = base.loss(batch) \
                   + lam_task * task_loss(task_planner, batch, combined) \
                   + lam_opt * option_critic_loss(options, progress, batch) \
                   + lam_gait * gait_loss(base.gait_policy, base.mpc, batch) \
                   + lam_mcl * mcl_loss(mcl_policy, batch) \
                   + lam_gen * gen_loss(feature_enc, drift_detector,
                                        adapt_operator, batch) \
                   + lam_eth * ethics_loss(privacy_mask, consent_policy,
                                           ethics_clf, batch) \
                   + lam_prop * prop_loss(prop_estimator, batch,
                                         prop_safe_bounds) \
                   + lam_conc * conc_loss(conc_evaluator, batch,
                                          conc_weight_learner) \
                   + lam_mon * monitor_loss(progress, failure_clf,
                                            eproc_params, batch) \
                   + lam_contract * contract_loss(options, batch) \
                   + lam_bc * bc_demo_loss(task_planner, motion_demos,
                                           theta_anchor)
            loss.backward(); opt.step()

    return dict(task_planner=task_planner, option_graph=options,
                gait_policy=base.gait_policy, mcl_policy=mcl_policy,
                mpc=base.mpc, affordance=affordance,
                progress=progress, failure_clf=failure_clf,
                monitor=(eproc_params, alpha_seq, alpha_gen, epsilon_eth,
                         risk_budget, stagnation_thresholds,
                         prop_params, conc_params),
                contracts=[o.contract for o in options],
                motion_envelopes=[o.motion_envelope for o in options],
                q_plan=q_plan, gait_graph=gait_graph,
                switch_regions=switch_regions,
                ethics_dfa=ethics_dfa, privacy_mask=privacy_mask,
                consent_policy=consent_policy, ethics_clf=ethics_clf,
                reason_gen=reason_gen, privacy_budget=privacy_budget,
                safety_shell=safety_shell, motion_envelope=motion_envelope,
                viable_kernel=viable_proxy, safe_stop=safe_stop_policy,
                drift_detector=drift_detector, feature_enc=feature_enc,
                adapt_operator=adapt_operator, online_sysid=online_sysid,
                gen_thresholds=gen_thresholds, prop_thresholds=prop_thresholds,
                audit_logger=init_audit_logger(),
                prop_estimator=prop_estimator, conc_evaluator=conc_evaluator,
                gazebo_randomizer=gazebo_randomizer)
```

### 0.9 在线执行伪代码

```python
def gait_loop_rol_ethos_pc_online_step(obs, pc, state, mission, prev_plan, prev_cmd):
    # ---------- 慢回路：语义/本体/隐私/任务/伦理规划（1–5Hz） ----------
    state.M_sem = update_semantic_map(obs, state.M_sem)
    state.terrain = update_terrain_map(pc, state.terrain)
    
    # 本体感知状态估计与安全检查
    state.rho_t = state.prop_estimator.encode(obs, pc, state.rho_t)
    state.K_prop = check_body_safety(state.rho_t)
    if state.rho_t not in state.K_prop:
        state.request_recovery('prop_violation')
    
    # 并发软评估
    C_task = task_robustness(q_t, state.combined_dfa.F)
    C_mcl = motion_envelope_residual(tau_ref, state.motion_envelope) \
            if 'tau_ref' in dir() else 1.0
    C_gen = 1.0 - normalize(state.delta_shift, state.gen_thresholds)
    C_eth = eth_robust if eth_robust >= 0 else 0.0
    C_t = state.omega_1 * C_task + state.omega_2 * C_mcl \
          + state.omega_3 * C_gen + state.omega_4 * C_eth
    
    # 动态权重重调（最小变动原则 + 坍缩检测）
    violation_vec = [1 - C_task, 1 - C_mcl, 1 - C_gen, 1 - C_eth]
    if violation_vec[0] > state.violation_thresh:
        state.omega_1 *= np.exp(-state.lambda_concurrent * violation_vec[0])
    if violation_vec[1] > state.violation_thresh:
        state.omega_2 *= np.exp(-state.lambda_concurrent * violation_vec[1])
    if violation_vec[2] > state.violation_thresh:
        state.omega_3 *= np.exp(-state.lambda_concurrent * violation_vec[2])
    if violation_vec[3] > state.violation_thresh:
        state.omega_4 *= np.exp(-state.lambda_concurrent * violation_vec[3])
    # 归一化
    state.omega_t = state.omega_t / np.sum(state.omega_t)
    # 坍缩检测：若有效权重不足2个，重置为均匀
    effective_count = sum(1 for w in state.omega_t if w > 0.1)
    if effective_count < 2:
        state.omega_t = np.ones(4) / 4.0
        state.request_recovery('conc_collapse')
    
    q_t = state.combined_dfa.step(
        evaluate_predicates(state.M_sem, state.terrain, state.ethics_dfa))
    robust = tl_robustness(mission.phi, state.trace)
    eth_robust = tl_robustness(mission.phi_eth, state.trace)
    progress = state.progress(q_t)
    state.progress_window.append(progress)
    progress_delta = window_delta(state.progress_window, W=state.W)
    stagnated = (q_t not in state.combined_dfa.F) \
        and (progress_delta < state.eps_prog)

    if q_t in state.combined_dfa.F and state.psi_eth == 1 and C_t >= state.C_min:
        return mission_complete(state)

    if state.psi_eth == 0 or eth_robust < 0:
        state.request_recovery('ethics_violation')

    replan_needed = (prev_plan is None) or stagnated or state.replan_requested
    if replan_needed and state.planner_deadline_ok():
        candidates = constrained_decode(state.task_planner, mission.phi,
                                        mission.phi_eth, q_t, state.M_sem,
                                        state.combined_dfa, B=state.B)
        valid = [s for s in candidates
                 if verify_contracts_motion_ethics_prop(s, state)]
        C_plan = conformal_plan_set(valid, state.feasibility_head,
                                    state.q_plan, state.delta_plan)
        if len(C_plan) == 0:
            state.request_recovery('replan_failed')
        else:
            prev_plan = select_plan_by_rollout(C_plan, state.progress,
                                               state.resource_est,
                                               state.ethics_cost)
            state.option = prev_plan[0]
    else:
        state.option = next_option_if_terminated(prev_plan, state)

    # ---------- 中回路：漂移/泛化 + 步态 + 本体 + 运动控制（20–100Hz） ----------
    phi_t = state.feature_enc.encode(obs, state.terrain)
    delta_shift = state.drift_detector.score(phi_t)
    delta_prop = state.prop_detector.score(state.rho_t)
    if delta_shift > state.gen_thresholds:
        state.request_recovery('distribution_shift')
        state.beta_gen = min(1.0, state.beta_gen + state.eta_gen)
        state.tighten_envelope_and_contracts()
        state.shorten_replan_period()
    else:
        state.beta_gen = max(state.beta_gen_min,
                             state.beta_gen * state.decay_gen)
    
    if delta_prop > state.prop_thresholds:
        state.request_recovery('distribution_shift_prop')
        state.beta_prop = min(1.0, state.beta_prop + state.eta_prop)
        state.tighten_prop_envelope_and_contracts()
        state.shorten_replan_period()
    else:
        state.beta_prop = max(state.beta_prop_min,
                              state.beta_prop * state.decay_prop)
    
    theta_online = state.online_sysid.update(state.terrain, state.contact_feedback)
    state.mpc.update_model(theta_online)  # shielded in K_viable

    footholds = sample_footholds(state.terrain, affordance=state.affordance)
    F_t = {p for p in footholds if A_footh(p) >= state.tau_footh(p)}
    state.q_gait, conf_int = gait_quality(state, F_t, state.slip_model,
                                          state.friction_model)

    mode = select_gait_mode(state.gait_graph, state.option, F_t,
                            state.q_gait, state.contracts, state.ethics_dfa,
                            state.gates, state.prop_gates)
    if mode != state.mode:
        if (in_switch_region(state.x, state.mode, mode,
                             state.switch_regions)
                and phase_in_window(state.phase, state.mode, mode,
                                    state.gait_graph)):
            state.mode = mode
            state.switch_hysteresis = state.K_sw
        else:
            mode = state.mode

    mpc_sol = solve_contact_implicit_mpc(state.x, F_t, state.mode,
                                         state.option, state.q_gait,
                                         state.collision_potentials)
    if mpc_sol is None or not mpc_sol.feasible:
        state.request_recovery('gait_infeasible')
        return execute_safe_stance(state)

    zeta_t = select_impedance(state.mode, state.option, state.ethics_dfa,
                              state.human_proximity, state.rho_t)
    tau_ref = mcl_solve_whole_body_qp(state.x, mpc_sol, zeta_t,
                                      state.motion_envelope,
                                      state.human_proximity,
                                      state.privacy_zones,
                                      state.K_prop)

    contract_res = contract_residual(state.option.contract, state.q_gait,
                                     state.x, state.resource)
    motion_res = motion_envelope_residual(tau_ref, state.motion_envelope)
    prop_res = prop_safety_residual(state.rho_t, state.K_prop)
    eth_res = ethics_residual(state.psi_eth, state.c_consent,
                              state.human_distance, state.speed)
    if contract_res > 0 or motion_res > 0 or prop_res > 0 or eth_res > 0:
        state.request_recovery('violation')

    # ---------- 快回路：运动策略 + 安全壳（500–1000Hz） ----------
    z = encode_task_condition(state.option, state.M_sem, state.q_gait)
    action = state.mcl_policy(state.x, state.phase, mpc_sol.gait_params,
                              zeta_t, state.rho_t, z)
    action = state.safety_shell.project(action, state.x, state.phase,
                                        state.motion_envelope,
                                        state.collision_potentials,
                                        state.dynamic_obstacles,
                                        state.human_proximity)
    state.x_next = step_robot(action, state.x)
    state.phase = advance_phase(state.phase, mpc_sol.gait_params)

    # ---------- 监控与仲裁（≥1kHz） ----------
    X_t = violation_indicator(state, contract_res, motion_res, prop_res, eth_res,
                              mpc_sol)
    state.eprocess.update(X_t)
    state.seq_conformal.update(state.terrain, state.q_gait)
    state.risk_budget.consume(state.r_t)
    state.gen_calib.update(delta_shift)
    state.prop_calib.update(delta_prop)
    state.ethics_calib.update(state.psi_eth, state.privacy_leak)
    state.conn_calib.update(state.omega_t, state.C_t)

    Gamma_long = {
        'tl_violation': robust < 0,
        'ethics_violation': state.psi_eth == 0 or eth_robust < 0,
        'stagnation': stagnated,
        'gait_infeasible': mpc_sol is None or not mpc_sol.feasible,
        'motion_violation': motion_res > 0,
        'prop_violation': prop_res > 0,
        'low_resource': state.resource.below_reserve(),
        'distribution_shift': delta_shift > state.gen_thresholds,
        'asr': state.gate_asr,
        'slam': state.gate_slam,
        'risk_budget': state.eprocess.value >= 1.0 / state.alpha_seq,
        'conc_collapse': effective_count < 2,
    }
    if any(Gamma_long.values()):
        recovery = state.recovery_automaton.select(Gamma_long,
                                                   state.failure_clf,
                                                   state.epi_memory,
                                                   state.ethics_clf,
                                                   state.reason_gen,
                                                   state.prop_clf,
                                                   state.conc_clf)
        return handle_recovery(recovery, state, prev_plan, prev_cmd)

    state.log.append(record_step(q_t, state.mode, prev_plan, mpc_sol,
                                 tau_ref, state.q_gait, Gamma_long,
                                 state.privacy_mask, state.c_consent,
                                 state.ethics_reason,
                                 state.prop_reason, state.conc_reason))
    state.q_t = merge_quality(state.q_t, state.q_cmd, state.q_gait)
    return execute_action(action, state)
```

### 0.10 实验设计

**长程任务基准（新增本体/并发/Gazebo场景）**：

| 任务 | 说明 | 长程结构 | 关键挑战 |
|---|---|---|---|
| L1 多房间巡检并返回 | 检查 3–5 房间并回起点 | 多子目标+归位 | 进度/记忆/重规划 |
| L2 跨楼层搬运/交付 | 经楼梯/电梯送达并返回 | 长时域+载荷 | 步态契约、上下楼切换、能量 |
| L3 搜索目标并报告 | 找物体/人并确认返回 | 搜索+语义落地 | 主动感知/信息增益 |
| L4 复杂地形保持稳定 | 坡/碎石/湿滑/窄桥/行人 | 连续步态适应 | 接触安全/打滑/切换 |
| L5 长时巡逻与中断重规划 | 新语音指令/路径堵/低电 | 长时间在线重规划 | 指令认证/长程监控/活性 |
| L6 隐私与让行巡检 | 穿过办公区/会议室，避开人脸、让行员工 | 长程+伦理 | 隐私掩码/同意/让行/合规审计 |
| L7 漂移环境长时运行 | 地面由干→湿、载荷变化、仿真→真实 | 泛化+长时 | 漂移检测/在线辨识/保守放宽 |
| L8 人机近距离协作 | 与人并行走廊，遇阻柔顺、不冲击 | 运动合规 | 阻抗调制/力矩包络/不冲击 |
| L9 本体老化与适应 | 随关节磨损/电池老化导致本体参数漂移 | 泛化+老化 | 本体参数在线校准/迁移 |
| L10 并发人机协作 | 动态人流变化，任务优先级实时重调 | 长程+并发 | 权重动态重调/坍缩预防 |

**评估指标（新增）**：
- 本体合规：本体状态丢失率、阻抗调整有效率、本体漂移检测延迟/误报、sim-to-real 本体差距。
- 并发活性：权重坍缩率、震荡次数、有效维度比例、任务推进率、权重重调收敛速度。
- 泛化：OOD 成功率、sim-to-real 差距、漂移检测延迟/误报/漏报、本体迁移误差。
- 伦理合规：隐私泄露率（未模糊人脸比例）、同意遵从率、未让行率、合规违规率（超限速/闯私密区）、审计日志完整度、伦理中止理由可解释率。

**实验协议**：
- 仿真：Gazebo 物理接触+地形随机化；本体传感噪声/偏差合成；漂移注入（摩擦/载荷/关节磨损/电池老化）；域随机化训练。
- 真机：Spot / Unitree 四足 + 关节力传/惯性传感器 + 机载相机/麦克风；办公/楼梯/室外；本体感知设备端运行；人机让行与同意场景真人交互；关节磨损与电池老化实验。
- 统计：10 随机种子 × 50 episodes，95% CI，Wilcoxon；成功率/安全/时间/能耗 vs 时域 $L$ 及漂移强度 scaling 曲线。
- 对抗/漂移：摩擦/地形分布外、关节磨损累积、动态障碍、语音中途切换、低电量/热、隐私区未标注、人群突发、本体传感故障。
- 跨任务/跨法域泛化：未见子目标组合、未见房间、不同地区合规规约（限速/右侧通行差异）、不同法域本体阈值校准。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 四层保守乘积 | 运动包络+泛化保守+伦理不可让步+本体安全+并发软优先叠加，导致永不推进或永远等待同意 | 分级保守，仅在证据超阈时收紧；伦理确认设超时默认拒绝并绕行；任务层重新分配预算 | 极端场景仍可能求助率高、效率低 |
| 本体感知失效 | 传感器噪声、关节力矩测量误差或滞后可能导致错误的阻抗调整，引发不必要的收紧或危险的松弛 | 冗余传感融合（惯性+力传+视觉），本体估计滤波，阻抗变更的最小变动原则，变化阈值 $\tau^{imp}$ 过滤 | 传感故障下仍可能次优阻抗 |
| 并发推理冲突 | 动态权重重调可能导致任务频繁让路、震荡或权重坍缩，降低整体活性 | 权重变化的最小变动原则，历史权重平滑，权重坍缩检测并重置至均匀分布 | 活性可能在权重平衡期暂时下降 |
| 本体漂移检测误报/漏报 | 把正常关节磨损/电池老化当漂移（过保守）或漏掉真漂移（不安全） | 多源残差融合、变点检测滞留、保守共享因子界、漂移期缩短周期 | 强对抗/持续漂移下安全预算可能击穿 |
| 本体安全下界过紧 | 导致不必要的阻抗收紧、运动保守、任务推进受阻 | 本体安全域的自适应下界、渐进式收紧而非突变、人体主观评分校准 | 未知人体刚度下仍可能不适 |
| 伦理合规与效率冲突 | 隐私遮蔽/同意等待导致任务停滞；跨法域规约不可移植 | 同意超时默认拒绝+绕行；$\varphi^{eth}$ 模块化按法域编译；审计日志可追溯 | 未见法域仍需人工兜底 |
| MCL 整体 QP 实时性 | 500–1000Hz 整体 QP 在高自由度下超时，额外增加本体安全投影 | OSQP warm-start、固定活动集、降级到最后安全力矩、本体投影并行化 | 高速动态下可能保守减速 |
| 并发权重坍缩 | 频繁的权重坍缩导致任务频繁让路，效率严重下降 | 权重平滑历史、最小变动原则、坍缩检测后的均匀重置、阈值 $\tau^{collapse}$ 校准 | 活性可能在权重平衡期暂时下降 |

**当前方案最大风险**：本体感知、并发推理、Gazebo仿真三层新增与 GAIT-LOOP-ROL-ETHOS 原有层叠加后，系统保守度可能呈乘积式增长，极易导致「本体安全但永不推进」、「合规但永远等待同意」或「并发权重震荡导致任务频繁让路」的静默死锁；反之，若为了效率放松本体安全下界、并发阈值或伦理确认，则在真实非结构环境中可能同时引发接触冲击、隐私泄露与合规违规。必须把「运动安全包络硬上限 + 本体安全域硬下界 + 伦理不可让步谓词 + 并发软优先下界」作为不可协商底线。
<!-- ARTIFACT:END -->

**本轮总结**：本轮在 GAIT-LOOP-ROL-ETHOS 基础上，通过引入本体感知实现机械状态实时反馈、并发推理实现四维软协同协调、Gazebo仿真增强实现域随机化对抗训练，显著提升了真实世界中的合规性、泛化鲁棒性与迁移效率，但三层新增与原有层叠加仍需在保守度与活性间寻找临界平衡。
