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
# GAIT-LOOP-ROL-ETHOS: Ethical, Compliant, Generalizable Motion Control for Long-Horizon Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL、SLAM-ROBUST、SPEECH-SHIELD-ROL-v2 与 GAIT-LOOP-ROL 的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $\mathcal P=\{p_i\}$ | 运动原语库，$p_i=(x^{eq}_i,K_i,D_i,\tau^{max}_i,w^{safe}_i)$ |
| $\zeta_t=(K_t,D_t,x^{eq}_t)$ | 时刻 $t$ 的阻抗参数（刚度/阻尼/平衡点） |
| $\pi^{mcl}(a_t|s_t,\zeta_t,g_t)$ | 运动控制层策略，输出带阻抗调制的关节力矩 |
| $\mathcal E_{motion}(t)$ | 运动安全包络，限制接触力/关节力矩/交互力矩 |
| $\epsilon_w(t),\tau^{max},f^{cont}_{safe}$ | 包络中的交互力矩、关节力矩、接触力上界 |
| $\Delta^{shift}_t$ | 分布漂移分数（马氏距离到训练分布） |
| $\mathcal U_t=\mathcal U^{ale}_t\cup\mathcal U^{epi}_t$ | 不确定性集（偶然+认知） |
| $\hat\theta^{online}_t$ | 在线系统辨识估计（摩擦/地形/载荷） |
| $\beta^{gen}_t\in[0,1]$ | 泛化保守系数，越大越保守 |
| $\mathcal A^{adapt}$ | 自适应算子，按 $\Delta^{shift}_t$ 更新 MPC/共形/契约 |
| $\Pi^{eth}\subset\Pi$ | 伦理与合规谓词集（隐私/同意/让行/限速/噪音/右侧通行） |
| $\varphi^{eth}\in\mathrm{scTLTL}$ | 伦理时序合规规约 |
| $\psi^{eth}(s_t,a_t)\in\{0,1\}$ | 伦理合规指示 |
| $G^{eth}$ | 伦理合规降级模式（隐私安全/人机让行/合规中止） |
| $G^{gen}$ | 泛化保守降级模式（漂移期收紧） |
| $b^{priv}(x)$ | 隐私掩码（人脸模糊/私密区遮蔽/设备端处理） |
| $\epsilon^{priv}$ | 隐私预算，限制可记录身份信息量 |
| $c^{consent}_t\in\{0,1\}$ | 同意标志（进入私密区前确认） |
| $d^{min}_{human}$ | 最小人机距离 |
| $v^{yield}(v_{human},d)$ | 人机让行速度 |
| $H_t=(q_t,m_t,x_t,\zeta_t,\theta_t,e^{eth}_t)$ | 扩展乘积混合自动机状态 |
| $\alpha_{gen}$ | 泛化/分布漂移校准误报水平 |
| $\epsilon_{eth}$ | 伦理合规违反概率 |

### 0.2 算法步骤

**算法 1：GAIT-LOOP-ROL-ETHOS 离线训练**
```
输入：GAIT-LOOP-ROL 已训练模型，运动原语演示 D_motion，
      真实/仿真地形数据 D_terrain，隐私/伦理数据 D_ethics，
      校准集 D_cal，机器人动力学参数
输出：π_task*, π_gait*, π^{mcl}*, MCL 包络参数，GL 自适应参数，
      ECL 伦理规约/掩码/同意策略，运动安全包络，泛化阈值，
      伦理合规阈值，审计模式

1. 任务编译与伦理规约构造：
   - 将长程任务编译为 scTLTL $\varphi$，并拼接伦理规约 $\varphi^{eth}$（$\Pi^{eth}$ 对应隐私/同意/让行/限速）；
   - 构造扩展 DFA $\mathcal A_{\varphi\land\varphi^{eth}}$，接受状态 $F$ 同时要求任务完成且无伦理违规。

2. 选项图、步态契约与运动原语：
   - 从演示抽取选项 $o=(I_o,\pi_o,\beta_o,C_o)$ 与运动原语 $p_i\in\mathcal P$；
   - 标定步态契约 $C_o$ 与运动包络 $\mathcal E_{motion}$（接触力/力矩/交互力矩界）；
   - 构建 $G_{gait}$、$G^{eth}$、$G^{gen}$ 与切换守卫，标注 $S_{switch}$。

3. 地形/落脚点/打滑建模与共形校准（承接 GAIT-LOOP-ROL）：
   - 训练 $A_{footh}$、摩擦/坡度/可变形性估计器；在 $D_{cal}$ 共形校准得 $[\underline\mu,\overline\mu]$、$[\underline s,\overline s]$ 与 OOD/漂移检测阈值。

4. 运动控制层（MCL）训练：
   - 实现整体运动控制 QP：任务空间跟踪 + 零空间次要任务（保持人机距离、相机视角） + 阻抗调制 $\zeta_t$；
   - 以 MPC/演示初始化 $\pi^{mcl}$，动作投影到执行器安全壳与运动安全包络 $\mathcal E_{motion}$；
   - 课程 RL 加入接触突变、载荷未知、人机近距离扰动，标定 $T_{stop}$ 驻停可达。

5. 泛化自适应层（GL）训练：
   - 训练特征编码器 $\phi_t$ 与漂移检测器（变点/残差）；在线系统辨识 $\hat\theta^{online}_t$；
   - 自适应算子 $\mathcal A^{adapt}$：$\Delta^{shift}_t$ 越高则 $\beta^{gen}_t$ 越大、收紧 $\mathcal E_{motion}$ 与契约、缩短重规划周期；
   - 保证自适应在 $\mathcal K_{viable}$ 内（shielded / 约束 RL）。

6. 伦理合规层（ECL）训练：
   - 训练隐私掩码 $b^{priv}$（人脸检测+模糊、私密房间遮蔽）与同意策略 $c^{consent}$；
   - 编码 $\varphi^{eth}$ 为 DFA 守卫：未获同意不得进入私密区、人机近时必须让行、速度/噪音不超限；
   - 训练伦理违规分类器与可解释理由生成器。

7. 进度势、失败分类器、随时有效监控（承接 GAIT-LOOP-ROL）：
   - 拟合 $\Phi_{proq}$（含 $\varphi^{eth}$ 的进度），训练失败原因分类器（新增：伦理违规/隐私泄露/漂移失效）；
   - 校准 e-process、序贯共形、风险预算，追加 $\alpha_{gen}$、$\epsilon_{eth}$。

8. 联合微调与三层课程：
   - 课程：时域 $L$、地形难度、漂移强度、伦理场景复杂度（隐私区/人流/法规）逐步升级；
   - $L_{total}=L_{prev}+\lambda_{task}L_{task}+\lambda_{opt}L_{option}+\lambda_{gait}L_{gait}
    +\lambda_{mcl}L_{mcl}+\lambda_{gen}L_{gen}+\lambda_{eth}L_{eth}
    +\lambda_{mon}L_{monitor}+\lambda_{bc}L_{BC\_demo}$；
   - 保留全部既有安全损失与行为克隆锚定。

返回 dict(task_planner, option_graph, gait_policy, mcl_policy, mpcc,
          affordance, progress, failure_clf,
          monitor=(eproc, alpha_seq, alpha_gen, risk_budget),
          contracts, q_plan, memory_schema, viable_kernel,
          gait_graph, ethics_dfa, privacy_mask, consent_policy,
          motion_envelope, adapt_params, audit_logger).
```

**算法 2：GAIT-LOOP-ROL-ETHOS 在线执行（分层推理，三层插入）**
```
输入：(obs, pc, state, mission φ, prev_plan, prev_cmd)

慢回路（1–5Hz，任务+伦理规划）：
1. 更新语义图 M_sem、高程/可通行性图、动态障碍图、隐私掩码 b^{priv}(obs)；
2. 更新任务自动机 q_t ← δ(q_t, predicates_t ∧ Π^{eth})，计算 ρ_φ、ρ_{φ^{eth}}、Φ_prog、Δ_W Φ_prog；
   - q_t ∈ F ∧ 无伦理违规 → mission_complete；
   - ψ^{eth}=0 或 ρ_{φ^{eth}}<0 → 触发 G^{eth}，伦理中止/重规划；
   - Δ_W Φ_prog < ε_prog 持续 W 步 → Stag_t=1；
3. 若起始/状态变化/Γ_long 触发重规划：
   - 受 DFA+伦理守卫约束解码生成候选 σ（只保留合法转移、合规选项）；
   - 验证契约、运动包络、伦理合规；计算 C^{plan}_t，选择 σ*（束搜索/rollout 评估进度+资源+伦理代价）；
   - 更新 prev_plan 与当前选项 o*。

中回路（20–100Hz，步态+运动控制+泛化）：
4. 由 SLAM-ROBUST 得高程/实例/动态障碍，计算 A_{footh} 与 F_t；
5. 漂移检测与自适应：
   - 计算特征 $\phi_t$ 与 $\Delta^{shift}_t$；若超阈值 → 触发 G^{gen}，β^{gen}_t↑、收紧包络/契约、缩短周期；
   - 在线系统辨识 $\hat\theta^{online}_t$ 更新 MPC 模型与共形界（在 K_{viable} 内）；
6. 步态模式选择 m_t（守卫含地形/载荷/任务/伦理/安全闸门）；切换需 x_t∈S_switch ∧ ϑ_t∈Θ，否则延迟；
7. 求解接触隐式步态 MPC 得 c、p、g_t、质心轨迹；不可行 → recover_gait/replan/help；
8. 运动控制层：由 $\zeta_t$（阻抗参数）与 $\mathcal E_{motion}$ 输出关节力矩参考 $\tau^{ref}_t$；
   - 零空间次要任务：保持 d^{min}_{human}、相机避开私密区、减小力矩阶跃。

快回路（500–1000Hz，底层控制与安全）：
9. π^{mcl}(a|s,ϑ,ζ,g) 跟踪 MPC/接触时序，输出关节力矩；
   - 投影到执行器安全壳 ∩ 运动安全包络 $\mathcal E_{motion}$；
   - 叠加三层碰撞势与动态障碍避让；
10. 更新 c_t、ϑ_t、x_t、接触反馈/打滑观测；校验 $\|\tau_t\|\le\tau^{max}$、$\|f^{cont}_t\|\le f^{cont}_{safe}$。

监控与仲裁（≥1kHz）：
11. 更新 e-process E_t(λ_t)、序贯共形、风险预算 r_t；追加泛化校准 α_{gen} 与伦理校准 ε_{eth}；
12. 计算 Γ_long = (MTL违例, 伦理违规 ψ^{eth}=0, Stag, MPC不可行, 资源不足, 漂移 Δ^{shift}超阈, Γ_asr, Γ_slam, 预算风险)；
13. 统一降级格：G_{gait} ≻ G^{eth} ≻ G^{gen} ≻ G_{ASR} ≻ G_{SLAM} ≻ G_{task} ≻ G_4 ≻ G_2 ≻ Normal
    （G^{eth} 与 G_{gait} 同级物理安全，均优于任务效率）；多触发取动作集交集；
14. 恢复动作 A_rec：replan / recover_gait / request_help（带伦理理由）/ return_home / abort（伦理中止）/ degrade；
15. 记录审计日志 (q_t,m_t,ζ_t,Δ^{shift}_t,ψ^{eth},b^{priv},c^{consent},Γ_long,降级,恢复,伦理理由)；
16. 若 q_t∉F ∧ Γ_long=0 → 继续，注入 q_cmd/q_gait/ζ_t。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 任务+伦理编译（scTLTL→DFA） | $O((|\varphi|+|\varphi^{eth}|)\cdot2^{|\Pi|})$ | $O(|Q|)$ | 离线一次 |
| 自动机+伦理守卫更新 | $O(1)$ | $O(|Q|)$ | 每帧谓词评估 |
| 任务/伦理规划（MLLM+束搜索） | $O(T_{plan}+B\cdot L\cdot|\mathcal O|)$ | $O(B\cdot L)$ | 1–5Hz，事件触发 |
| 计划共形集 | $O(|\mathcal C^{plan}|)$ | $O(L)$ | 候选集评分 |
| 漂移检测 + 在线辨识 | $O(d^3)$ | $O(d)$ | $d$=参数维，低频触发 |
| 泛化自适应更新 | $O(d^3)$ | $O(d)$ | 在 K_{viable} 内 shielded |
| 隐私掩码与同意检查 | $O(N_{face}+|\mathcal Z^{priv}|)$ | $O(1)$ | 设备端，~1–5ms |
| 落脚点 afforded 评估 | $O(I_t\cdot K_p)$ | $O(N_{map})$ | ~5–20ms |
| 接触隐式步态 MPC | $O(N_g^3)$（放松 QP）/$O(2^{N_g})$（MIQP） | $O(N_g\cdot n_x)$ | 20–100Hz，热启动 |
| 运动控制层整体 QP | $O(n_j^3)$ | $O(n_j)$ | $n_j$=关节数，500–1000Hz，warm-start |
| 相位条件运动策略 | $O(1)$ | $O(|\theta|)$ | 500–1000Hz |
| 随时有效监控/e-process | $O(1)$ | $O(1)$ | 每帧更新 |
| 语义/情节记忆检索 | $O(\log|\mathcal M|)$ | $O(|\mathcal M|)$ | TTL 清理 |
| 全链路 | $O(T_{plan}/f_{task}+T_{adapt}/f_{gen}+T_{mpc}/f_{gait}+T_{mcl}/f_{ctrl}+T_{ctrl}/f_{ctrl})$ | 同前 | 分层异步，慢回路不阻塞底层 |

### 0.4 正确性论证

**引理 25（运动安全包络不变性）**：在每个控制周期，若执行器输出 $a_t$ 满足 $a_t\in\mathcal E_{motion}(t)\cap\text{安全壳}$，则接触力 $\|f^{cont}_t\|\le f^{cont}_{safe}$、关节力矩 $\|\tau_t\|\le\tau^{max}$、交互力矩 $\|w_t-w^{nom}_t\|\le\epsilon_w(t)$ 均成立；由 QP 可行域包含包络且安全壳投影为非膨胀映射，包络不变性在任意长时域内保持。

**证明**：$\mathcal E_{motion}$ 为凸集（范数球与半空间交），安全壳投影为非膨胀，QP 若可解则解在可行域内，故每步均满足包络；逐步归纳得全时域不变性。∎

**引理 26（泛化自适应安全边界）**：在分布漂移检测阈值 $\tau_{shift}$ 以下，若 $\mathcal A^{adapt}$ 的模型更新被投影到 $\mathcal K_{viable}$ 且 $\beta^{gen}_t$ 单调随 $\Delta^{shift}_t$ 上升，则对任意 $t$ 有 $\Pr[\text{模型失配导致 unsafe}]\le\alpha_{gen}$，且 $\alpha_{gen}$ 与任务长度无关（随时有效校准）。

**证明**：由引理 23 的 e-process/Ville 不等式推广，将模型残差作为违例指示 $X_s$，置信序列对无界时域一致覆盖；shielded 更新禁止越界，故安全边界与长度无关。∎

**引理 27（伦理合规不可让步）**：$\varphi^{eth}$ 的不可让步谓词（未获同意不进入私密区、人机近必让行、限速不超）被编码为 DFA 守卫，任务转移仅在 $\psi^{eth}=1$ 时允许；故轨迹上 $\Pr[\text{伦理违规}]\le\epsilon_{eth}$，且伦理中止在 $T_{stop}$ 内触发并生成可解释理由。

**证明**：DFA 守卫为硬约束，$\psi^{eth}=0$ 时所有前向转移被阻塞，系统只能停留、让行或伦理中止；由引理 24 活性与引理 193 驻停可达，伦理违规概率由合规校准 $\epsilon_{eth}$ 界定。∎

**引理 28（三层契约组合可行性）**：设计划 $\sigma$ 且每段满足步态契约 $S_{o_i}=1$、运动包络 $\mathcal E_{motion}$、伦理合规 $\psi^{eth}=1$，相邻段切换满足扩展守卫（含阻抗兼容与伦理连续性），初态在 $\mathcal K_{viable}$，则组合轨迹在稳定、接触、运动合规、伦理合规四维上均可行，且存在 $T_{stop}$ 内的安全驻停或伦理中止策略。

**证明**：对段数归纳，段内由三层契约保证，段间由扩展 $S_{switch}$ 保证阻抗/伦理连续且两模式重叠域稳定，可行性核封闭性保证兜底。∎

**定理 8（GAIT-LOOP-ROL-ETHOS 三层联合安全-活性-合规界）**：在（i）运动包络不变、（ii）泛化自适应校准有效、（iii）伦理守卫硬约束、（iv）原 GAIT-LOOP-ROL 各层假设成立下，
$$
\Pr[\text{unsafe}\lor\text{deadlock}\lor\text{ethics-violation}]
\le \varepsilon_{safe}+\alpha_{seq}+\delta_{plan}+\delta_{gait}+\epsilon_{contract}+\epsilon_{rec}+\alpha_{gen}+\epsilon_{eth}.
$$
其中 unsafe 含碰撞/摔倒/危险指令/接触冲击，deadlock 含长程未完成且未求助，ethics-violation 含隐私泄露/未经同意进入私密区/未让行/超限速。

**证明**：由引理 25–28 分层覆盖，任何目标事件必须击穿至少一层；依赖相关误差用保守共享因子界；对所有失效事件取 union bound。∎

### 0.5 算法设计细节

**运动控制层（MCL）**：
- 整体运动控制 QP：$\min \|\dot x - \dot x^{ref}\|^2_{W_1}+\|\tau\|^2_{W_2}$ s.t. 零空间次要任务（人机距离 $\ge d^{min}_{human}$、相机避开私密区）、$\tau\in[\tau^{min},\tau^{max}]$、$\mathcal E_{motion}$、接触约束；500–1000Hz，OSQP/qpOASES warm-start。
- 阻抗参数 $\zeta_t$ 由步态模式决定（楼梯高刚度、人机近低刚度/柔顺）、由伦理层进一步收紧（隐私区/人流降低速度与力矩）。

**泛化自适应层（GL）**：
- 特征 $\phi_t$ 为地形/触觉/视觉/惯性编码；$\Delta^{shift}_t$ 超 $\tau_{shift}$ 触发 $G^{gen}$：$\beta^{gen}_t\leftarrow\min(1,\beta^{gen}_t+\eta)$、收紧 $\mathcal E_{motion}$ 与契约 $m_{min}$、缩短重规划周期；残差稳定 $K_{good}$ 帧后逐步放宽。
- 在线系统辨识 $\hat\theta^{online}_t$ 仅更新摩擦/载荷/地形参数，且更新步长受 $\mathcal K_{viable}$ 约束（shielded），禁止越界。

**伦理合规层（ECL）**：
- 隐私掩码 $b^{priv}$：设备端人脸检测+高斯模糊、私密房间（日历/语义图标注）区域遮蔽、不上传原始人脸图、数据最小化；隐私预算 $\epsilon^{priv}$ 累计可记录身份信息量，超限触发 $G^{eth}$。
- 同意机制：进入私密区前语音/屏幕请求确认，$c^{consent}_t=1$ 后才允许转移；超时或拒绝默认拒绝，重规划绕行。
- 让行：检测人类 ($v_{human},d$) 时速度 $v^{yield}$，保持 $d\ge d^{min}_{human}$，禁止尾随；限速/噪音/右侧通行为 $\varphi^{eth}$ 谓词，违规触发伦理中止与审计记录。

**运动-泛化-伦理联合降级**：
- $G_{gait}$ 物理安全最高，与 $G^{eth}$ 同级（人身安全与隐私/合规同等对待），均优于 $G^{gen}$（漂移保守）、$G_{ASR}$、$G_{SLAM}$、$G_{task}$、$G_4$、$G_2$、Normal。
- 多触发取动作集交集；伦理中止（abort with explanation）优先于静默继续。

### 0.6 联合损失

$$
\begin{aligned}
\mathcal L_{ETHOS} = &\ \mathcal L_{prev}
+\lambda_{task}\mathcal L_{task}
+\lambda_{opt}\mathcal L_{option}
+\lambda_{gait}\mathcal L_{gait}\\
&+\lambda_{mcl}\mathcal L_{mcl}
+\lambda_{gen}\mathcal L_{gen}
+\lambda_{eth}\mathcal L_{eth}
+\lambda_{mon}\mathcal L_{monitor}
+\lambda_{bc}\mathcal L_{BC\_demo}.
\end{aligned}
$$
- $\mathcal L_{prev}$：保留三系全部安全损失与对抗课程损失。
- $\mathcal L_{mcl}=\mathcal L_{whole\text{-}body\text{-}QP}+\lambda_{imp}\mathbb E[\|\zeta_t-\zeta^{nom}\|^2]+\lambda_{env}\mathbb E[\max(0,\|f^{cont}\|-f^{cont}_{safe})^2]+\lambda_{step}\mathbb E[\|\Delta\tau\|^2]$（阻抗偏离、包络违反、力矩阶跃）。
- $\mathcal L_{gen}=\mathcal L_{drift\text{-}detect}+\lambda_{adapt}\mathbb E[\mathbf 1[\text{update}\notin\mathcal K_{viable}]]+\lambda_{budget}\max(0,\sum_t r_t-\varepsilon_{safe})+\lambda_{gen\text{-}cov}\mathcal L_{seq\text{-}conformal}$。
- $\mathcal L_{eth}=\lambda_{priv}\mathrm{BCE}(\text{privacy\_leak})+\lambda_{consent}\mathrm{BCE}(\text{consent\_violation})+\lambda_{yield}\mathbb E[\max(0,d^{min}_{human}-d_t)]+\lambda_{explain}\mathcal L_{reason\text{-}gen}$。
- 其余与 GAIT-LOOP-ROL 相同（$\mathcal L_{task},\mathcal L_{option},\mathcal L_{gait},\mathcal L_{monitor},\mathcal L_{BC\_demo}$）。
- 训练课程：时域 $L$、地形难度、漂移强度、伦理场景（隐私区/人流/法规复杂度）阶段上升；对抗 min-max 项 $\lambda_{adv}\mathbb E_{\xi}\max_{\|\delta\|\le\rho}\mathcal L_{task/gait/mcl/eth}(x+\delta;\xi)$。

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
│                  [语义/隐私掩码 M_sem + b^{priv}] ─→ [落脚点 F_t + 共形摩擦下界]   │
│                             │                                          │        │
│                             ↓                                          │        │
│                  [漂移检测 Δ^{shift} + 在线辨识 \hatθ] ─→ [泛化自适应 GL]          │
│                             │                                          │        │
│                             ↓                                          │        │
│                  [步态模式图 G_gait + 伦理 G^{eth} + 泛化 G^{gen}]                 │
│                             │ 切换守卫 S_switch (阻抗兼容+伦理连续)             │        │
│                             ↓                                          │        │
│           [接触隐式步态 MPC: 接触时序/落脚点/g_t/质心]                          │        │
│                             │ 不可行 → Γ_long → recover_gait/replan             │        │
│                             ↓                                          │        │
│           [运动控制层 MCL: 阻抗 ζ_t + 整体 QP + 运动安全包络 E_{motion}]         │        │
│                             │ 投影到 执行器安全壳 ∩ E_{motion}                  │        │
│                             ↓                                          │        │
│           [相位条件运动策略 π^{mcl}] ─→ [关节力矩] ─→ 执行器                    │        │
│                                                                  │        │
│   [SLAM-ROBUST 三层碰撞势/动态障碍] ───→ [安全投影]                           │        │
│                                                                             │        │
│ 监控总台 (≥1kHz): e-process / 序贯共形 / 风险预算 / 泛化 α_{gen} / 伦理 ε_{eth} │        │
│      停滞检测 / 契约残差 / 隐私同意 / 人机让行                                    │        │
│           │                                                                   │        │
│           ↓ 统一降级格 G_{gait} ≻ G^{eth} ≻ G^{gen} ≻ G_{ASR} ≻ G_{SLAM}      │        │
│           ≻ G_{task} ≻ G_4 ≻ G_2 ≻ Normal                                     │        │
│  [恢复自动机: replan / recover_gait / help(伦理理由) / return / abort(伦理中止)] │        │
│           │                                                                   │        │
│           ↓                                                                   │        │
│  [有符号审计日志 + 记忆更新 + 漂移重校准 + 伦理合规审计] ←───────────────────────┘        │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def gait_loop_rol_ethos_offline_training(prev_models, mission_specs, terrain_data,
                                         motion_demos, ethics_data, calib_sets,
                                         robot_model, planner_backbone,
                                         vision_encoder, L_max=12, epochs=100):
    base = prev_models  # GAIT-LOOP-ROL 全套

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

    # 3. 地形/落脚点/打滑 + 共形校准（承接）
    affordance = train_foothold_affordance(terrain_data, vision_encoder)
    slip_model, friction_model = train_terrain_estimators(terrain_data)
    conformal_bounds = conformal_calibrate(slip_model, friction_model,
                                           calib_sets['terrain'])
    drift_detector = train_drift_detector(terrain_data)

    # 4. 运动控制层 MCL
    mcl = build_whole_body_motion_control(robot_model, motion_primitives)
    mcl_policy = init_mcl_from_mpc_and_demos(mcl, motion_demos)
    for stage in curriculum_stages(L_max, terrain_data, ethics_data):
        for batch in stage:
            terrain = sample_terrain(batch, stage.difficulty)
            human_adv = adversarial_human_proximity(mcl_policy, terrain,
                                                    eps=stage.human_ratio)
            loss_mcl = (whole_body_qp_loss(mcl_policy, terrain)
                        + impedance_loss(mcl_policy)
                        + motion_envelope_penalty(mcl_policy, robot_model)
                        + torque_step_penalty(mcl_policy)
                        + human_proximity_loss(mcl_policy, human_adv))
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

    # 6. 伦理合规层 ECL
    privacy_mask = train_privacy_mask(ethics_data, vision_encoder)
    consent_policy = train_consent_policy(ethics_data)
    ethics_dfa = build_ethics_dfa(ethics_data)
    ethics_clf = train_ethics_violation_classifier(ethics_data)
    reason_gen = train_ethics_reason_generator(ethics_data)
    privacy_budget = init_privacy_budget(ethics_data)

    # 7. 进度势、失败分类器、随时监控（含伦理/泛化）
    progress = fit_progress_potential(motion_demos, combined, terrain_data)
    failure_clf = train_failure_cause_classifier(motion_demos, terrain_data,
                                                 ethics_data)
    stagnation_thresholds = calibrate_stagnation(progress, calib_sets['mission'])
    eproc_params = calibrate_e_process(calib_sets['monitor'])
    alpha_seq = conformal_sequential_level(calib_sets['monitor'])
    alpha_gen = calibrate_gen_level(calib_sets['terrain'])
    epsilon_eth = calibrate_ethics_level(calib_sets['ethics'])
    risk_budget = allocate_risk_budget(eproc_params, alpha_seq, alpha_gen,
                                       epsilon_eth, calib_sets['monitor'])

    # 8. 任务规划器 + 计划共形集（含伦理守卫）
    task_planner = finetune_task_planner(planner_backbone, motion_demos,
                                         combined)
    feasibility_head = train_feasibility_predictor(motion_demos, terrain_data)
    q_plan = calibrate_plan_conformal(task_planner, feasibility_head,
                                      calib_sets['plan'])

    # 9. 联合微调（三层课程 + 保留旧安全损失）
    for epoch in range(epochs):
        for batch in joint_curriculum(L_max, terrain_data, ethics_data):
            loss = base.loss(batch) \
                   + lam_task * task_loss(task_planner, batch, combined) \
                   + lam_opt * option_critic_loss(options, progress, batch) \
                   + lam_gait * gait_loss(base.gait_policy, base.mpc, batch) \
                   + lam_mcl * mcl_loss(mcl_policy, batch) \
                   + lam_gen * gen_loss(feature_enc, drift_detector,
                                        adapt_operator, batch) \
                   + lam_eth * ethics_loss(privacy_mask, consent_policy,
                                           ethics_clf, batch) \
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
                         risk_budget, stagnation_thresholds),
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
                gen_thresholds=gen_thresholds, audit_logger=init_audit_logger())
```

### 0.9 在线执行伪代码

```python
def gait_loop_rol_ethos_online_step(obs, pc, state, mission, prev_plan, prev_cmd):
    # ---------- 慢回路：语义/隐私/任务/伦理规划（1–5Hz） ----------
    state.M_sem = update_semantic_map(obs, state.M_sem)
    state.terrain = update_terrain_map(pc, state.terrain)
    state.privacy_mask = apply_privacy_mask(obs, state.privacy_mask,
                                            state.ethics_dfa)
    state.epi_memory = update_episodic_memory(state.epi_memory, obs, state)

    q_t = state.combined_dfa.step(
        evaluate_predicates(state.M_sem, state.terrain, state.ethics_dfa))
    robust = tl_robustness(mission.phi, state.trace)
    eth_robust = tl_robustness(mission.phi_eth, state.trace)
    progress = state.progress(q_t)
    state.progress_window.append(progress)
    progress_delta = window_delta(state.progress_window, W=state.W)
    stagnated = (q_t not in state.combined_dfa.F) \
        and (progress_delta < state.eps_prog)

    if q_t in state.combined_dfa.F and state.psi_eth == 1:
        return mission_complete(state)

    if state.psi_eth == 0 or eth_robust < 0:
        state.request_recovery('ethics_violation')

    replan_needed = (prev_plan is None) or stagnated or state.replan_requested
    if replan_needed and state.planner_deadline_ok():
        candidates = constrained_decode(state.task_planner, mission.phi,
                                        mission.phi_eth, q_t, state.M_sem,
                                        state.combined_dfa, B=state.B)
        valid = [s for s in candidates
                 if verify_contracts_motion_ethics(s, state)]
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

    # ---------- 中回路：漂移/泛化 + 步态 + 运动控制（20–100Hz） ----------
    phi_t = state.feature_enc.encode(obs, state.terrain)
    delta_shift = state.drift_detector.score(phi_t)
    if delta_shift > state.gen_thresholds:
        state.request_recovery('distribution_shift')
        state.beta_gen = min(1.0, state.beta_gen + state.eta_gen)
        state.tighten_envelope_and_contracts()
        state.shorten_replan_period()
    else:
        state.beta_gen = max(state.beta_gen_min,
                             state.beta_gen * state.decay_gen)

    theta_online = state.online_sysid.update(state.terrain, state.contact_feedback)
    state.mpc.update_model(theta_online)  # shielded in K_viable

    footholds = sample_footholds(state.terrain, affordance=state.affordance)
    F_t = {p for p in footholds if A_footh(p) >= state.tau_footh(p)}
    state.q_gait, conf_int = gait_quality(state, F_t, state.slip_model,
                                          state.friction_model)

    mode = select_gait_mode(state.gait_graph, state.option, F_t,
                            state.q_gait, state.contracts, state.ethics_dfa,
                            state.gates)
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
                              state.human_proximity)
    tau_ref = mcl_solve_whole_body_qp(state.x, mpc_sol, zeta_t,
                                      state.motion_envelope,
                                      state.human_proximity,
                                      state.privacy_zones)

    contract_res = contract_residual(state.option.contract, state.q_gait,
                                     state.x, state.resource)
    motion_res = motion_envelope_residual(tau_ref, state.motion_envelope)
    eth_res = ethics_residual(state.psi_eth, state.c_consent,
                              state.human_distance, state.speed)
    if contract_res > 0 or motion_res > 0 or eth_res > 0:
        state.request_recovery('violation')

    # ---------- 快回路：运动策略 + 安全壳（500–1000Hz） ----------
    z = encode_task_condition(state.option, state.M_sem, state.q_gait)
    action = state.mcl_policy(state.x, state.phase, mpc_sol.gait_params,
                              zeta_t, z)
    action = state.safety_shell.project(action, state.x, state.phase,
                                        state.motion_envelope,
                                        state.collision_potentials,
                                        state.dynamic_obstacles,
                                        state.human_proximity)
    state.x_next = step_robot(action, state.x)
    state.phase = advance_phase(state.phase, mpc_sol.gait_params)

    # ---------- 监控与仲裁（≥1kHz） ----------
    X_t = violation_indicator(state, contract_res, motion_res, eth_res,
                              mpc_sol)
    state.eprocess.update(X_t)
    state.seq_conformal.update(state.terrain, state.q_gait)
    state.risk_budget.consume(state.r_t)
    state.gen_calib.update(delta_shift)
    state.ethics_calib.update(state.psi_eth, state.privacy_leak)

    Gamma_long = {
        'tl_violation': robust < 0,
        'ethics_violation': state.psi_eth == 0 or eth_robust < 0,
        'stagnation': stagnated,
        'gait_infeasible': mpc_sol is None or not mpc_sol.feasible,
        'motion_violation': motion_res > 0,
        'low_resource': state.resource.below_reserve(),
        'distribution_shift': delta_shift > state.gen_thresholds,
        'asr': state.gate_asr,
        'slam': state.gate_slam,
        'risk_budget': state.eprocess.value >= 1.0 / state.alpha_seq,
    }
    if any(Gamma_long.values()):
        recovery = state.recovery_automaton.select(Gamma_long,
                                                   state.failure_clf,
                                                   state.epi_memory,
                                                   state.ethics_clf,
                                                   state.reason_gen)
        return handle_recovery(recovery, state, prev_plan, prev_cmd)

    state.log.append(record_step(q_t, state.mode, prev_plan, mpc_sol,
                                 tau_ref, state.q_gait, Gamma_long,
                                 state.privacy_mask, state.c_consent,
                                 state.ethics_reason))
    state.q_t = merge_quality(state.q_t, state.q_cmd, state.q_gait)
    return execute_action(action, state)
```

### 0.10 实验设计

**长程任务基准（新增伦理/泛化/运动场景）**：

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

**评估指标（新增）**：
- 运动合规：接触力峰值、关节力矩阶跃率、人机不适率、柔顺让行成功率、冲击事件率。
- 泛化：OOD 成功率、sim-to-real 差距、漂移检测延迟/误报/漏报、在线辨识收敛时间、保守放宽时机。
- 伦理合规：隐私泄露率（未模糊人脸比例）、同意遵从率、未让行率、合规违规率（超限速/闯私密区）、审计日志完整度、伦理中止理由可解释率。
- 原有指标：任务成功率、scTLTL 满足率、倒地率、碰撞率、能耗/米、求助率、静默死锁率等。

**实验协议**：
- 仿真：Isaac Lab 物理接触+地形随机化；隐私区与人流合成；pyroomacoustics 语音干扰；漂移注入（摩擦/载荷/地形时变）。
- 真机：Spot / Unitree 四足 + 机载相机/麦克风；办公/楼梯/室外；隐私掩码设备端运行；人机让行与同意场景真人交互。
- 统计：10 随机种子 × 50 episodes，95% CI，Wilcoxon；成功率/安全/时间/能耗 vs 时域 $L$ 及漂移强度 scaling 曲线。
- 对抗/漂移：摩擦/地形分布外、动态障碍、语音中途切换、低电量/热、隐私区未标注、人群突发。
- 跨任务/跨法域泛化：未见子目标组合、未见房间、不同地区合规规约（限速/右侧通行差异）。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 三层保守乘积 | 运动包络+泛化保守+伦理不可让步叠加，导致永不推进或永远等待同意 | 分级保守，仅在证据超阈时收紧；伦理确认设超时默认拒绝并绕行；任务层重新分配预算 | 极端场景仍可能求助率高、效率低 |
| 运动包络过紧/过松 | 阻抗过高造成冲击，过低造成跟踪差；人机交互不适 | 仿真真实力/触觉标定；人机不适主观评分校准；在线阻抗自适应受包络硬上限 | 未知人体刚度下仍可能不适 |
| 漂移检测误报/漏报 | 把正常地形变化当漂移（过保守）或漏掉真漂移（不安全） | 多源残差融合、变点检测滞留、保守共享因子界、漂移期缩短周期 | 强对抗/持续漂移下安全预算可能击穿 |
| 伦理合规与效率冲突 | 隐私遮蔽/同意等待导致任务停滞；跨法域规约不可移植 | 同意超时默认拒绝+绕行；$\varphi^{eth}$ 模块化按法域编译；审计日志可追溯 | 未见法域仍需人工兜底 |
| 隐私预算耗尽 | 长期多次任务下 $\epsilon^{priv}$ 耗尽，无法记录身份信息 | 预算分阶段分配、去标识化聚合、必要时触发 $G^{eth}$ 中止 | 长期部署需预算再充填策略 |
| MCL 整体 QP 实时性 | 500–1000Hz 整体 QP 在高自由度下超时 | OSQP warm-start、固定活动集、降级到最后安全力矩 | 高速动态下可能保守减速 |
| 伦理中止滥用 | 频繁伦理中止导致任务无法完成 | 伦理理由可审计、中止后重规划绕行、避免过度敏感阈值 | 合规与效率难两全 |

**当前方案最大风险**：运动控制合规、泛化自适应、伦理合规三层与 GAIT-LOOP-ROL 原有层叠加后，保守度呈乘积式增长，极易导致「物理安全但永不推进」或「合规但永远等待同意」的静默死锁；反之，若为效率放松阻抗包络、漂移阈值或伦理确认，则在真实非结构环境中可能同时引发接触冲击、隐私泄露与合规违规。必须把「运动安全包络硬上限 + 泛化保守下界 + 伦理不可让步谓词」作为不可协商底线。
<!-- ARTIFACT:END -->