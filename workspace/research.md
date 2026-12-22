# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- ARTIFACT:START -->
# MID-HD-ROL: Middleware- and Harmonic-Drive-aware Robust Operation Layer

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图 $\mathcal M^{sem}_t$）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}$、动态障碍图 $\mathcal B^{dyn}_t$、降级 $G_{SLAM}$）、SPEECH-SHIELD-ROL-v2（$\gamma_{SINR}$、$\mathcal H_t$、$\Phi(h)$、$\mathcal C_t$、$r_{cert}$、$\gamma_{auth}$、$G_{ASR}$、$B_{danger}$、行为克隆 $\mathcal D_{BC}$、质量向量 $q_t$）与 GAIT-LOOP-ROL（scTLTL 自动机 $\mathcal A_\varphi$、选项契约 $C_o$、乘积混合自动机 $\mathcal H$、接触感知步态 MPC、随时有效监控 $E_t(\lambda)$、降级 $G_{gait},G_{task}$、进度势 $\Phi_{prog}$、可行性核 $\mathcal K_{viable}$、资源向量 $r_t^{res}$）的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $m=(s,\kappa,r,\mathrm{seq},t^{ev},t^{send},t^{rec},t^{ddl},y,\mathrm{prov},\mathrm{qos})$ | 带时限与溯源的证据消息 |
| $\mathcal G^{ev}_t=(\mathcal V,\mathcal E)$ | 端到端因果证据图（caused-by 链） |
| $L(m,t),\,A(m,t),\,\mathrm{Fresh}(m,t)$ | 端到端时延、等待年龄、新鲜/认证/顺序谓词 |
| $\mathcal C^{bus}(\kappa)=(f_{min},\Delta_{max},\varepsilon_{qos},\mathrm{prio},\mathrm{redundancy},\mathrm{payload},\mathrm{auth})$ | 中间件安全总线契约 |
| $\mathrm{prov}=(\mathrm{sig}_{k_s},\mathrm{token},\mathrm{ctr},\mathrm{epoch})$ | 认证溯源与防重放证明 |
| $C_i(t)=t+b_i+\rho_i t+\xi_i(t)$ | 节点时钟模型与有界偏斜 $\delta_{ij}$ |
| $q^{bus}_t$ | 中间件健康/质量向量（九维带区间） |
| $\ell=(id,o,t_0,\mathrm{TTL},\mathrm{seq},\mathcal E_\tau,\mathrm{sig})$ | 安全租约 |
| $\mathcal F^{bus}$ | 中间件故障集合 |
| LSI | 本地安全岛（硬实时最小可信闭环） |
| $J_m,J_l,\theta_m,\theta_l,N,K_w,D,h_t$ | 谐波传动两惯量/柔性/迟滞参数 |
| $e_k(\theta_m),e_{ripple}(\theta_m),\delta_{bl}$ | 运动误差、扭矩脉动、空程/背隙 |
| $x^{hd}_t=(\theta_m,\dot\theta_m,\theta_l,\dot\theta_l,h_t,\theta_w,T_t,D_t)$ | 谐波传动隐藏状态 |
| $\psi=(N,K,D,\mu_f,e_k,\delta_{bl},e_{ripple})$ | 传动标称参数 |
| $\mathcal H_{\theta_w},\mathcal F_{\mu_f,T}$ | 迟滞非局部记忆算子、摩擦耗散算子 |
| $\theta_{w,t},D_t,T_t$ | 磨损、Miner 疲劳损伤、温度状态 |
| $h^{hd}_t,\widehat{RUL}_t$ | 健康裕度、剩余寿命共形区间 |
| $\mathcal U^{trans}_t$ | 传动状态/参数不确定集合 |
| $\epsilon_\theta(t),\epsilon_\tau(t)$ | 输出角/力矩共形不确定半径 |
| $\mathcal J^{trans}_t$ | 传动安全包络（力矩/速度/偏转/热/疲劳） |
| $\alpha_T,\alpha_w,\alpha_D,\alpha_{derate}$ | 热/磨损/疲劳/综合降额因子 |
| $u^{nom}_t,u^{safe}_t,\Pi_{\mathcal J}$ | 名义指令、安全壳投影指令、投影算子 |
| $E^{tank}_t$ | 延迟/接触下无源性/阻抗整形的能量罐 |
| $\gamma_{tt}(t)$ | 时延—柔顺耦合闭环稳定裕度 |
| $C_o^{tt}=(L_{max},\Delta_{max},\varepsilon_{qos},\mathcal J_o^{trans},\mathrm{TTL}_o,r_o^{min},\tau_o^{derate})$ | 时序—传动联合契约 |
| $\mathcal H^{tt}=(\mathcal A_\varphi\times\mathcal G_{gait}\times\mathcal T_{bus}\times\mathcal X^{hd},\mathrm{Clocks},E_{tt},\mathrm{Inv})$ | 时序—传动乘积自动机 |
| $\mathcal T_{bus}$ | 租约/截止期/时钟同步自动机 |
| $\Delta_{max},W_h,Q_h,J_h,T_{comp}^{max}$ | 端到端预算分解项 |
| $\eta_t=(l_t^{trust},r_t^{rep},\chi_t^{clk},\alpha_t^{att})$ | 节点信任状态 |
| $f,\,T_{sw},\mathrm{TTL}_{min}$ | 容错度、失效切换时间、最小租约余量 |
| $\mathcal K^{tt}_{viable}$ | 时序—传动联合可行性核 |
| $\mathrm{Admit}_{tt}(o,t)$ | 选项联合准入谓词 |
| $G_{trans},G_{bus}$ | 传动级、中间件级降级闸门 |
| $\mathcal M^{tt}$ | 时序—传动联合评测指标向量 |

### 0.2 算法步骤

**算法 1：MID-HD-ROL 离线训练与校准**
```
输入：已训练 QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-ROL-v2 + GAIT-LOOP-ROL 模型，
      谐波传动台架/真机数据 D_hd（扫频/正反转/加载/热浸/冲击/过载/磨损），
      网络测试床/仿真故障注入数据 D_bus，任务规约与演示 D_mission/D_demo，
      分层校准集 D_cal={D_cal^hd, D_cal^bus, D_cal^mission}，机器人/驱动参数
输出：传动观测器与共形界 (h_hat, U_trans, ε_θ, ε_τ)，
      传动健康/降额模型 (θ_w, D, T, RUL, α_derate)，
      中间件契约表 C^bus 与调度/优先级配置，story 信任策略与租约验证器，
      本地安全岛固件/安全驻泊策略与 T_stop 验证，
      联合契约 C_tt、选项准入器 Admit_tt、随时有效监控与风险预算，
      任务规划器 π_task、步态策略 π_gait、失败分类器、审计 schema

1. 中间件契约与可信总线构建：
   - 盘点 topic/服务路径，为每条安全关键路径定义 C^bus(κ)：
     f_min, Δ_max, ε_qos, 优先级, 冗余, 认证与 DDS Security/Token 策略；
   - 做离线网络演算/可调度性分析（到达曲线/服务曲线/固定优先级+EDF），
     分解端到端预算 Δ_max = Σ(W_h+Q_h+J_h)+δ_clk+T_comp^max；
   - 配置隔离域（DDS domain/进程/核绑定）、安全岛独立通道、看门狗与
     双通道/双编码器冗余；定义租约格式与验签/防重放/能力令牌验证器；
   - 定义时钟同步方案与最大偏斜 δ_clk^max，配置时钟健康监测；
   - 定义信任状态机 η_t 与节点隔离/撤销/轮换流程。

2. 谐波减速器建模、辨识与传动观测器：
   - 采集 D_hd：扫频/阶跃/正弦、正反转（迟滞/空程）、变负载、
     温度循环、冲击/过载、加速磨损；
   - 辨识两惯量参数 (J_m,J_l,N,K_w,D)、摩擦 μ_f/Stribeck、迟滞算子
     H_θw、运动误差 e_k/e_ripple、空程 δ_bl；拟合磨损/疲劳/热模型；
   - 训练/实现传动观测器（EKF/UKF/粒子/学习残差观测器）：
     输入 (θ_m^enc, θ_l^enc, i_m, τ_sens, T)，输出 (θ_l, τ_t, h_t,
     θ_w, D, T) 与不确定半径；
   - 在分层 D_cal^hd（温度/载荷/磨损/激励）上做加权共形校准，
     得到 ε_θ(t), ε_τ(t), α_trans 与 OOD/漂移阈值；
   - 定义传动安全包络 J_trans 与降额因子 α_T,α_w,α_D,α_derate、
     预测性维护/RUL 模型与告警阈值。

3. 传动感知安全壳与本地安全岛：
   - 实现安全壳投影 u^safe=Proj_{J_trans}(u^nom)（最坏界校验 +
     力矩/速度/加加速度/偏转/热/疲劳约束 + 能量罐/散射/导纳整形）；
   - 在 LSI 上实现硬实时循环：读双编码器/温度/力矩 → 传动观测 →
     租约验证 → 投影/降额/安全驻泊/急停；验证 WCET 与 T_stop≤TTL_min；
   - 定义 G_trans/G_bus 动作集与恢复/接管逻辑，做故障注入验证：
     主机崩溃、总线分区、时钟漂移/跳变、超时、丢包、重放、伪造、
     关节温度/磨损越界、编码器不一致；
   - 用形式化/穷举+仿真验证安全岛不变式：绝不执行过期/未认证/
     越包络指令，失效时在 TTL 余量内到达安全驻泊。

4. 时序—传动联合契约与联合自动机：
   - 在 GAIT-LOOP-ROL 的选项契约上扩展 C_o^tt：给定选项 o 的步态/
     载荷/任务时长，计算所需 Δ_max、r_min、TTL、J_o^trans、τ_derate；
   - 在延迟+传动不确定联合下估计稳定裕度 γ_tt（小增益/无源/延迟裕度），
     标定 γ_min 与投影阈值 ρ_proj、ε_τ^max、h^hd_min；
   - 构造乘积自动机 H^tt、时钟/不变式与紧迫通道，离线检查死锁/越界；
   - 训练/校准联合准入器 Admit_tt 与可行性核代理 K_tt_proxy。

5. 随时有效监控与风险预算：
   - 在 D_cal 上校准总线/传动/长程违例指示与 e-process 参数 p_0,λ_t，
     异步延迟桶/注险上界参数，序贯共形层级；
   - 分解总风险预算 ε_total = ε_bus+ε_trans+ε_safe+α_seq+δ_plan+
     δ_gait+ε_contract+ε_rec；设计按链路/温度/磨损/证据年龄的
     动态重分配策略，保证不超总预算；
   - 训练失败原因分类器（时序过期/认证失败/链路过载/传动不确定/
     温升/疲劳/接触/规划/资源/指令冲突）与恢复选择器。

6. 分层策略联合训练与课程：
   - 保留全部既有安全损失与行为克隆锚定；
   - 课程：网络条件（理想→抖动/丢包/拥塞/分区/攻击）与传动条件
     （刚性→柔性/迟滞/摩擦→高温/磨损/过载/故障）联合升级；
   - 任务时域 L 由短到长；训练目标含任务成功、scTLTL 鲁棒度、
     契约/租约满足、安全壳投影率、传动健康/能耗、稳定裕度；
   - 在仿真/测试床中随机化延迟、丢包、时钟偏斜、迟滞/摩擦/刚度/
     温度/磨损，做对抗时延/重放/载荷扰动，验证零过期执行与安全驻泊率。

7. 端到端审计与运行中重配置：
   - 定义因果证据图/签名哈希链日志 schema；
   - 实现运行中重配置协议：安全驻停 → 有界激励 → 重辨识/共形重校准
     → 留出验证 → 独立验证器 → 再签发租约/准入；禁止热改安全界；
   - 输出配置、阈值、校准证书与验证报告。
```

**算法 2：MID-HD-ROL 在线执行（分层推理 + 可信证据链）**
```
输入：(o_t, PC_t, state, mission φ, prev_plan, prev_cmd, prev_lease)
慢回路（1–5Hz，任务规划）：
1. 从可信总线消费已认证、Fresh 的语义/地图/资源证据；更新
   M_sem、高程/可通行性图、动态障碍图与情节/语义记忆；
   - 若 q^bus_t、q^trans_t 或 θ_w/T/RUL 越阈，先调用 Admit_tt 重评估；
2. 更新任务自动机 q_t←δ(q_t,predicates_t)，计算 ρ_φ、Φ_prog、Δ_WΦ_prog；
   更新传动健康/RUL 与降额 α_derate，更新资源/任务时间预算；
3. 生成/选择候选计划 σ 时，对每个选项调用 Admit_tt(o,t)：
   检查 C_o^tt 的调度可执行性、γ_tt、J_o^trans、RUL/任务时长余量；
   只保留经约束解码+契约+时序传动准入的候选，C^plan_t 取可行子集；
   若无可准入计划 → 重规划/降速降载/请求维护或求助；
4. 为当前选项生成指令并请求签发安全租约 ℓ（目标、TTL、力矩包络、
   序号、签名），通过 Time-Triggered 安全通道下发到 LSI/执行器。

中回路（20–100Hz，步态规划/更新）：
5. 由 SLAM-ROBUST 得到地形/动态障碍，计算 F_t 与 q^gait_t；
   计算 ft 的联合执行条件：Fresh 证据 + x∈J_trans + C_o^tt 满足；
6. 模式图 G_gait 选择模式，检查切换安全区 S_switch 与相位窗口；
   求解接触隐式步态 MPC，约束含 F_t、摩擦/旋量锥、三层碰撞势、
   以及传动安全包络 J_trans（模糊/已降额力矩/偏转限制）；
7. 更新 q^trans_t=(ε_θ,ε_τ,h^hd,α_derate,RUL 区间) 与 γ_tt；
   若 MPC 不可行/γ_tt<γ_min/健康降级 → Γ_long/Γ_trans 触发恢复。

快回路（500–1000Hz，底层控制）：
8. 相位条件策略 π_gait(a|s,ϑ,g,z) 输出名义动作 → 关节名义指令 u^nom；
9. 安全壳在 LSI 内按 U_trans 最坏界投影 u^safe=Π_{J_trans}(u^nom)，
   保持能量罐/散射/阻抗整形，检查与执行器安全壳一致性；
10. 合同步/本地时间戳记录所有输入输出与因果边，更新传动观测器
    (θ_l,τ_t,h_t,θ_w,D,T) 及健康裕度；进入下一周期。

监控与仲裁（≥1kHz，LSI + 异步随时有效监控）：
11. 验证每条消息 Fresh/认证/时钟/序号；验证租约 Accept(ℓ,t,x)；
    计算 q^bus_t、q^trans_t、Γ_bus、Γ_trans、Γ_long；
12. 更新异步 e-process/序贯共形（延迟桶/注险上界），更新风险预算；
13. 统一降级格：(G_trans∧G_bus) ⊐ G_gait ⊐ G_ASR ⊐ G_SLAM ⊐ G_task
    ⊐ G_4 ⊐ G_2 ⊐ Normal；多闸门取交集，优先级/动作更保守者生效；
    G_trans：降额/柔顺/限速/安全驻泊/维护请求；
    G_bus：拒收/冗余重试/本地自治/安全驻泊/急停；
14. 恢复动作：replan / recover_gait / request_help / return_home /
    abort / derate / maintenance_hold；恢复需连续 K_good 帧满足
    Fresh、J_trans、租约、γ_tt、健康与监控证据；
15. 写端到端审计日志（因果证据图、租约、投影、降级、恢复）；
    若 q∉F 且无闸门触发 → 继续执行并注入 q_cmd/q_gait 到上层规划。
```

**算法 3：本地安全岛硬实时循环（独立于通用中间件，$\ge1$kHz）**
```
输入：双编码器 y_enc、温度 T、电流/力矩传感、上一有效租约 ℓ、安全岛状态
1. 读传感器并打本地时间戳；计算传动观测 (θ_l,τ_t,h_t,θ_w,D,T) 与
   最坏界 (θ_l±ε_θ, τ_t±ε_τ)；读健康/降额状态；
2. if 时钟/同步状态失效 or 传感器不一致 (双编码器/双通道)：
      进入 G_trans/G_bus 安全保持或安全驻泊；
3. 验证输入命令租约：Accept(ℓ,t,x)（TTL、seq、签名、包络、J_trans）；
   if 无有效租约（过期/未认证/越界）：
      触发本地安全驻泊（或按配置柔顺保持）并上报 Γ_bus/Γ_trans；
4. 计算 u^safe = Proj_{J_trans}(u^nom)（最坏界校验、能量罐/阻抗整形）；
   if 投影距离 > ρ_proj or ε_τ>ε_τ^max or h^hd<h^hd_min：
      触发 G_trans（降额/柔顺/限速/驻泊/维护请求）；
5. 输出 u^safe 到执行器；若检测到跌倒前兆/碰撞势硬越界/急停：
      执行安全驻泊/急停；
6. 以本地有界日志记录并异步批量转发到审计总线（允许延迟，不阻塞）。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 消息验证/新鲜性/租约检查 | $O(1)$（签名验证 $O(1)$ 常数级） | $O(1)$ | LSI 每周期执行，最坏 WCET 需验证 |
| 时钟状态/偏斜检查 | $O(1)$ | $O(1)$ | 每包/周期 |
| 中间件离线网络演算/可调度性 | $O(|\mathcal V|+|\mathcal E|\log|\mathcal E|)$ | $O(|\mathcal V|+|\mathcal E|)$ | 拓扑/配置变化时重算 |
| 证据图更新/因果记录 | $O(\log|\mathcal M|)$（环形/索引） | $O(W_{audit})$ | 异步落盘，不阻塞控制 |
| 传动观测器（EKF/UKF） | $O(n_{hd}^3)$，$n_{hd}$ 小常数 | $O(n_{hd}^2)$ | 双编码器/温度/电流；500–1000Hz |
| 迟滞/摩擦算子求值 | $O(M_h)$（Preisach 格点/解析 Bouc–Wen） | $O(M_h)$ | 可用降阶/解析形式 |
| 传动共形界/不确定半径更新 | $O(1)$ | $O(1)$ | 分层查表/在线分位数 |
| 安全壳投影（QP/约束投影） | $O(n_u^3)$（QP）或 $O(n_u)$（盒/锥解析） | $O(n_u^2)$ | LSI 内实时，$n_u$ 关节常数 |
| 时延—柔顺稳定裕度 $\gamma_{tt}$ | $O(n_{\omega})$（频率网格/解析） | $O(n_{\omega})$ | 低频重算（20–100Hz） |
| 联合自动机/不变式检查 | $O(|Q|\cdot|M|\cdot|\mathcal T_{bus}|)$（离线） | $O(|Q|\cdot|M|\cdot|\mathcal T_{bus}|)$ | 在线查表 $O(1)$ |
| 任务规划/联合准入 | $O(T_{plan}+B L|\mathcal O|)$ | $O(B L)$ | 1–5Hz，事件触发 |
| 异步 e-process/序贯共形 | $O(1)$（延迟桶常数/窗口） | $O(1)$ | 每帧更新，无历史回放依赖 |
| 重辨识/再校准 | $O(n_{hd}^3+|\mathcal D_{cal}|)$（离线/维护态） | $O(|\mathcal D_{cal}|)$ | 需安全驻停/有界激励 |
| 全链路 | $O(T_{plan}/f_{task}+T_{mpc}/f_{gait}+T_{ctrl}/f_{ctrl})+\text{LSI 硬实时}$ | 同前 | 慢回路不阻塞 LSI/底层 |

### 0.4 正确性论证

**引理 25（可信新鲜证据与拒绝过期/伪造）**：若 LSI 只接受满足 $\mathrm{Fresh}(m,t)$（含签名/能力令牌/防重放计数/时钟偏斜界）的证据消息，且 $\mathrm{Verify}$ 在密钥未被攻陷时对伪造消息的通过概率可忽略，则任何进入安全监控或租约续期的证据要么是真实节点在 $\Delta_{max}$ 内产生的未重放数据，要么被拒绝并触发 $G_{bus}$；过期/乱序/重放/未认证消息不会被用于生成执行器命令。

**证明**：由 $\mathrm{Fresh}$ 定义直接得到时限、按达、单调序号与认证四个合取项。来源证明验证签名与能力令牌作用域，防重放计数窗口排除旧序号/重复包；时钟偏斜界保证跨节点事件时间换算的区间包含真实采样时刻，若偏斜超界则 Fresh 判定失效触发 $G_{bus}$。因此合法证据必来自真实新鲜采样；伪造/重放通过 $\mathrm{Verify}$ 的概率由签名安全性与计数器唯一性界定。∎

**引理 26（谐波传动观测与共形不确定界）**：在 196 的耗散/有界假设与 197 退化状态演化下，若传动观测器在分层校准集上满足可交换性/加权共形校准条件，且在线激励、温度、磨损、延迟未超出标定域（否则 OOD 触发 $G_{trans}$），则
$$
\Pr\big[(\theta_l,\tau_t,h_t)\in\mathcal U^{trans}_t\big]\ge1-\alpha_{trans},
$$
且真实输出力矩/转角落在 $\hat\tau_t\pm\epsilon_\tau(t)$、$\hat\theta_l\pm\epsilon_\theta(t)$ 内；$\epsilon_\theta,\epsilon_\tau$ 随激励不足、温度偏离、磨损增大、观测延迟单调非减。

**证明**：观测器给出点估计，非一致性分数取真实状态与估计的归一化残差；分层共形校准给出有限样本覆盖 $1-\alpha_{trans}$。196 的迟滞/摩擦有界性与耗散性限制状态演化速度，使相邻时刻的界可递推传播；温度/磨损通过 $\psi$ 参数漂移使残差上界增大，故分层与漂移检测/再校准保证覆盖。分布外或半径超阈时 198/200 强制 $G_{trans}$，不将失效界用于安全决策。∎

**引理 27（时延—柔顺耦合稳定与无源安全壳）**：设闭环在时延上界 $\Delta_{max}$、传动不确定集合 $\mathcal U^{trans}_t$、采样周期 $T_s$ 下满足小增益/无源性条件（等价地 $\gamma_{tt}(t)\ge\gamma_{min}$），且安全壳保持能量罐 $E^{tank}_t\ge0$、真实力矩/偏转/温度/疲劳在 $\mathcal J^{trans}_t$ 内；则关节闭环不因延迟/柔性/迟滞产生发散振荡，接触/换向冲击不越包络，且在外部条件恶化时存在无源柔顺/安全驻泊控制使系统保持稳定并趋于静止。

**证明**：延迟环节在 $\Delta_{max}$ 内有界、传动映射由 196 为耗散/有界且不确定性包含在 $\mathcal U^{trans}$；小增益/无源性条件保证互联稳定。安全壳用最坏界投影并限制力矩/加加速度/偏转，能量罐保证无源注入不超过储存能量，故闭环能量有界不增长。当条件破坏（$\gamma_{tt}<\gamma_{min}$ 或界/健康超阈）时，$G_{trans}$ 切换到低增益/高阻尼的柔顺/驻泊控制，该控制为全局渐近稳定（或到达安全驻泊集），故发散与越包络被阻止。∎

**引理 28（零过期执行与本地安全岛接管）**：若执行器只执行满足 $\mathrm{Accept}(\ell,t,x)$ 的租约命令，LSI 与通用中间件/主机隔离且满足有界 WCET 与最小租约余量 $\mathrm{TTL}_{min}$，则：(i) 总线拥堵、节点失效、时钟/认证异常或主机崩溃时，执行器不会继续执行过期/未认证/越包络命令；(ii) 在最多 $f$ 个组件失效下，LSI 可在 $T_{stop}\le\mathrm{TTL}_{min}$ 内进入安全驻泊；(iii) 联合可行性核 $\mathcal K^{tt}_{viable}$ 对进入其中的状态和控制策略正向不变。

**证明**：(i) 由 $\mathrm{Accept}$ 的 TTL/序号/签名/包络/J_trans 合取与 LSI 独立读取执行器链路直接得；(ii) LSI 不依赖通用总线，硬实时调度保证在 TTL 余量内完成传感器读取、观测、投影与安全驻泊/急停动作，$f$ 容错由双通道/双编码器/看门狗覆盖，失效切换时间 $T_{sw}\le \mathrm{TTL}_{min}$；(iii) 由 212 定义与安全壳/租约/安全驻泊策略构造闭包，正向不变性由约束在每一步保持并存在驻泊可达策略直接得到。∎

**定理 8（MID-HD-ROL 端到端安全—活性联合界）**：若（i）中间件安全总线契约在无攻击/故障上界内成立，且 LSI/租约执行 193/192/28 的不变式；（ii）传动观测与共形界满足 26，安全壳/时延—柔顺稳定条件满足 27；（iii）任务规划/步态/恢复满足 GAIT-LOOP-ROL 的契约、计划覆盖、随时有效监控与可行性核不变式；（iv）最多 $f$ 个组件故障/恶意且检测/隔离如 214；（v）风险预算分配满足 208，则
$$
\begin{aligned}
&\Pr[\text{unsafe}\lor\text{stale-act}\lor\text{deadlock}]\\
&\le \underbrace{\varepsilon_{bus}}_{\text{总线/认证/时钟}}
+\underbrace{\varepsilon_{qos}}_{\text{时延/丢包}}
+\underbrace{\alpha_{trans}}_{\text{传动共形}}
+\underbrace{\delta_{trans}}_{\text{未建模传动/退化}}
+\underbrace{\varepsilon_{safe}}_{\text{长程风险预算}}
+\underbrace{\alpha_{seq}}_{\text{异步随时有效监控}}\\
&\quad+\underbrace{\delta_{plan}}_{\text{计划覆盖}}
+\underbrace{\delta_{gait}}_{\text{步态/地形}}
+\underbrace{\epsilon_{contract}}_{\text{契约执行}}
+\underbrace{\epsilon_{rec}}_{\text{恢复/接管}}
+\underbrace{\epsilon_{admit}}_{\text{联合准入}} .
\end{aligned}
$$
其中 unsafe 指碰撞、摔倒、关节/柔轮过载失效或危险指令误执行，stale-act 指执行器执行过期/未认证/越包络命令，deadlock 指任务既不完成也不在 $T_{help}$ 内求助/驻泊。

**证明**：任一有害事件要发生，必须至少击穿以下一环：总线合同/认证/时钟（事件进入未授权或过期证据）、传动观测/共形界（真实力矩/转角越出规划所用界）、时延—柔顺稳定（闭环失稳/能量注入）、安全壳/租约/LSI（未投影或执行过期/越界命令）、任务/步态契约与计划可行性、异步监控与风险预算、恢复/维护/求助。由 25–28 与 GAIT-LOOP-ROL 的引理 22–24/定理 7，各环在相应条件下安全；不安全事件属于上述失效事件的并集，对每个失效事件用其概率界并取 union bound（相关性通过 208 的共享因子/依赖保守界而不假设独立）即得。若失稳/健康恶化，LSI 在 TTL 内驻泊并触发 $G_{trans}/G_{bus}$，保证不出现静默死锁。∎

### 0.5 算法设计细节

**中间件通道与时序契约示例**：

| 通道 | 典型频率 | $f_{min}$ | 最大证据年龄/时延 | QoS/冗余 | 认证与优先级 |
|---|---|---|---|---|---|
| 急停/碰撞硬闸门 | $\ge1$kHz | 100% | 1–5 ms | 可靠+冗余直连 | LSI 优先级最高，硬件/签名 |
| 关节传感（双编码/力矩/温度） | 1–5 kHz | 99.99% | 2–10 ms | 双通道/冗余，deadline/liveliness | 节点认证，LSI 直读镜像 |
| 安全租约/力矩指令 | 500–1000 Hz | 99.99% | 10–20 ms | reliable+deadline，单调序号 | 能力令牌+签名，高优先级 |
| 传动健康/状态观测 | 100–500 Hz | 99.9% | 20–50 ms | reliable，带时间戳 | 签名，中高优先级 |
| 步态 MPC/地形/障碍 | 20–100 Hz | 99% | 50–100 ms | best-effort/reliable 可配，冗余可选 | 认证，中优先级 |
| 语音/语义/地图/任务规划 | 1–30 Hz / 1–5 Hz | 95–99% | 0.5–2 s（按任务） | 分区、带宽上限、降级允许 | 跨模态认证/信任状态，低优先级 |

**谐波减速器参数、效应与观测/补偿**：

| 现象/参数 | 物理效应 | 可观测线索 | 安全策略 |
|---|---|---|---|
| 扭转柔性 $K_w$ | 电机-输出相位滞后、储能/振荡、阻抗失稳 | 双编码器差角、力矩/电流、扫频 | 共形 $K$ 下界、无源阻抗、延迟裕度 $\gamma_{tt}$、降额 |
| 迟滞/非局部记忆 $h_t$ | 换向/加载回程误差、力矩估计有偏 | 正反扫、双编码器、力矩传感器 | 迟滞算子在线估计、$\mathcal U^{trans}$ 包住、换向限冲击 |
| 摩擦 $\mu_f$/Stribeck | 死区、粘滑、力矩估计偏差、热 | 低速扫、温升、电流 | 摩擦观测/补偿（保守）、低速限幅、无源整形 |
| 运动误差 $e_k$/扭矩脉动 | 周期角度/力矩波动、纹理误判、谐振 | 高分辨编码器、恒速测试、频率分析 | 谐波模型补偿、避开谐振带、接触/碰撞判据加迟滞 |
| 空程/背隙 $\delta_{bl}$ | 换向 lost motion、控制相位误差 | 换向试验、双编码器 | 背隙区间入不确定集、换向柔顺、禁高频大幅换向 |
| 磨损 $\theta_w$ | 刚度/摩擦/迟滞漂移、精度下降 | 长期残差、温升、标定漂移 | 健康监测、降额、再标定/维护 |
| 疲劳 $D_t$ | 柔轮裂纹/失效风险 | 载荷谱/Miner、振动/温升、RUL | 峰值/累计疲劳限制、降额、预测维护 |
| 温度 $T_t$ | 润滑/刚度/摩擦变化、热失效 | 热电偶/估计、功耗 | 热模型、热降额 $\alpha_T$、强制驻泊/冷却 |
| 编码器/传感故障 | 输出状态错误、控制发散 | 双编码器不一致/残差 | 冗余投票、失效检测、$G_{trans}$ 安全驻泊 |

**安全租约格式与验证**：
- 字段：`lease_id, option_id, joint_group, t0, ttl, seq, tau_envelope, vel_envelope, sig, epoch`
- 验证：签名/能力令牌 -> `t0 ≤ now ≤ t0+ttl` -> `seq > last_seq` -> 指令落入包络 -> 当前状态在 $\mathcal J^{trans}_t$；任一失败拒绝执行并进入本地安全保持/驻泊。
- 续期：每个控制周期由上层凭 Fresh 证据申请；LSI 只接受本地时钟校验；若证据过期或总线异常，拒绝续期并在 TTL 内平滑驻泊。
- 重放/重排序：`seq` 单调 + epoch + 防重放窗口；旧租约即使签名有效也被拒绝。

**时序—传动联合契约示例**：

| 选项/工况 | 最大时延 $\Delta_{max}$ | 租约 TTL | 力矩/速度包络 | 传动降额/健康要求 | 稳定/证据要求 |
|---|---|---|---|---|---|
| 平地巡航 | 20 ms | 50 ms | 额定 80% / 1.0 m/s | $T< T_{warn}$, $h^{hd}>0.6$ | $\gamma_{tt}\ge\gamma_{min}$，Fresh 率≥99.9% |
| 湿滑/窄桥搬运 | 10 ms | 30 ms | 额定 50% / 0.3 m/s，低加加速度 | $\mu$ 下界/低载荷，避开谐振 | 更长双支撑，证据年龄≤10 ms |
| 楼梯上下 | 10 ms | 30 ms | 峰值≤$\tau_{peak}^{flex}$ 的 60%，速度 0.4 m/s | 温度/偏转裕度，空程受限 | 模式切换双支撑，租约低延迟高冗余 |
| 搜索/巡检 | 50 ms | 100 ms | 额定 60% / 0.6 m/s | 预留电量/维护余量 | 弱网允许降速/本地自治，禁止过期命令 |
| 维护/高磨损 | — | 仅安全驻泊/低速 | 降额至 $h^{hd}$ 对应值 | 请求维护/更换，重新标定 | 未通过再准入前不执行任务级快速步态 |
| 总线分区/攻击告警 | — | 到期即停 | 安全壳投影+急停可用 | LSI 接管 | $G_{bus}$ 本地安全驻泊，审计上报 |

**传动观测器与不确定界设计**：
- 用双编码器（电机侧/输出侧）与电流/力矩、温度建立状态空间；电机侧输入 $\tau_m$ 与输出测量 $\theta_l$ 驱动 EKF/UKF/学习残差观测器；对迟滞 $h_t$ 用低阶 Preisach/解析 Bouc–Wen 状态增广，对摩擦用 LuGre 内部状态增广；
- 不确定性 $\epsilon_\tau(t)$ 以分层加权共形残差校准：按激励幅度、速度、温度区间、载荷、工况（换向/稳态）分层；当激励不足（可观测性差）时显式放大并保持保守；
- 检测 OOD：残差均值/方差变化、温度/磨损超训练域、双编码器不一致、模型预测误差增大 -> 触发 $G_{trans}$ 降额/驻泊；
- 健康状态更新：由辨识参数与载荷谱在线更新 $\theta_w,D_t,T_t$，输出带区间的 $\widehat{RUL}$；在任务规划层用于限制任务时长/载荷或安排维护。

**安全壳/本地安全岛实现**：
- LSI 独立任务：读传感/编码器/温度、租约验证、传动观测、投影/投影 QP、输出 DAC/CAN/EtherCAT、看门狗；全路径 WCET 与最坏执行时间可测量并覆盖中断抖动；
- 投影约束优先级：硬安全（力矩峰值/温度/偏转/位置/速度/急停）> 无源/能量罐 > 跟踪性能；不可行时降至安全驻泊；
- 双通道/双编码器不一致：投票/交叉校验；一致性失败立即进入 $G_{trans}$；
- 通信故障：租约到期前 $\mathrm{TTL}_{min}$ 平滑驻泊（零力矩/柔顺保持/锁止策略按任务配置），禁止等待主机恢复；
- 本地日志：有界环形缓冲 + 异步加密转发，总线失效也可保留最近窗口用于审计。

**较保守/较激进的校准策略**：
- 校准集须覆盖温度、载荷、速度、磨损阶段与网络负载/攻击场景；对稀有但安全关键工况采用注险上界/最坏情况界；
- 风险预算动态重分配：链路质量下降/温度升高/磨损增加时，将预算从任务探索/速度转向安全保持与再校准，不提高 $\varepsilon_{total}$；
- 运行中重配置必须安全驻停/有界激励/留出验证，验证器独立于训练过程。

### 0.6 联合损失

$$
\begin{aligned}
\mathcal L_{MID\text{-}HD} = &\ \mathcal L_{prev}
+\lambda_{obs}\mathcal L_{trans\text{-}obs}
+\lambda_{cal}\mathcal L_{seq\text{-}cal}
+\lambda_{bus}\mathcal L_{bus\text{-}pred}\\
&+\lambda_{tt}\mathcal L_{tt\text{-}contract}
+\lambda_{health}\mathcal L_{health}
+\lambda_{audit}\mathcal L_{audit}
+\lambda_{bc}\mathcal L_{BC\text{-}demo}.
\end{aligned}
$$
- $\mathcal L_{prev}=\mathcal L_{QUASAR\text{-}ROL}+\mathcal L_{SLAM\text{-}ROBUST}+\mathcal L_{SPEECH\text{-}SHIELD\text{-}v2}+\mathcal L_{GAIT\text{-}LOOP}$（保留所有既有安全、契约、随时监控与行为克隆锚定）；
- $\mathcal L_{trans\text{-}obs}=\mathbb E[\ell_{obs}(\hat\theta_l,\hat\tau_t,h_t;\theta_l,\tau_t,h_t)]+\lambda_{hyst}\mathbb E[\|\hat h_t-\mathcal H[\Delta_{0:t}]\|^2]+\lambda_{fric}\ell_{fric}+\lambda_{ood}\mathrm{NLL}_{ood}$，用双编码器/力矩/温度监督，含参数漂移/退化鲁棒正则；
- $\mathcal L_{seq\text{-}cal}$：序贯共形/异步延迟桶校准的覆盖-效率损失（覆盖不足重罚、区间过宽惩罚）+ 延迟桶权重/注险上界校准；
- $\mathcal L_{bus\text{-}pred}$：中间件健康 $q^{bus}$、失败/攻击检测、时延/丢包/时钟偏斜预测（BCE/分位数回归）+ 调度/契约违反惩罚；
- $\mathcal L_{tt\text{-}contract}$：联合契约/租约/安全壳违反惩罚 $\mathbb E[\rho_{C_o^{tt}}(t)]+\lambda_{lease}\mathbf 1[\text{stale/unauthed act}]+\lambda_{shell}\mathbb E[\|u^{safe}-u^{nom}\|]$ + 稳定裕度 hinge $\max(0,\gamma_{min}-\gamma_{tt})$；
- $\mathcal L_{health}$：磨损/疲劳/热/RUL 回归/区间校准损失与超限惩罚；
- $\mathcal L_{audit}$：因果证据图/时间戳一致性/签名链可回放校验损失（或规则化验证器）；
- $\mathcal L_{BC\text{-}demo}$：在演示/人工安全操作上行为克隆 + KL 锚定防遗忘；
- 训练课程：网络条件/攻击注入与传动退化/温度/载荷联合随机化，时域长度逐步延长；对抗项为对延迟、丢包、重放/伪造、迟滞/摩擦/刚度/温度的不确定扰动做 min-max 优化。

### 0.7 系统架构

```
┌────────────────────────────────────────────────────────────────────────────┐
│ 任务层(1–5Hz): scTLTL φ/A_φ + 选项契约 C_o + 联合契约 C_o^tt + 准入 Admit_tt│
│   ├─ 可信语义/地图/资源证据（仅 Fresh+认证） ──→ 过滤器/证据图 G_ev          │
│   ├─ 计划器 π_task：受约束解码 + 契约 + 时序传动准入 + C^plan               │
│   └─ 资源/健康/RUL/降额 α_derate → 任务预算/降级/维护请求                   │
│                         │                                                   │
│ 中间件层: 可信安全总线（DDS/Zenoh/实时通道）                                 │
│   ├─ 认证/能力令牌/防重放/时钟同步/签名租约/截止期/优先级/隔离域             │
│   ├─ 在线监视 q^bus (fresh, latency, jitter, drop, auth, skew, queue)       │
│   └─ 冗余通道 + 故障隔离 + 证据图因果记录 → 审计（异步）                     │
│                         │                                                   │
│ 步态/规划层(20–100Hz): F_t/q^gait/接触 MPC/G_gait/模式切换安全区              │
│   └─ 耦合 J_trans 约束（降额力矩/偏转/热/疲劳）+ γ_tt 检查                   │
│                         │ 下发名义关节指令 u^nom + 申请租约                 │
│ ┌───────────────────────▼────────────────────────────────────────────────┐  │
│ │ 本地安全岛 LSI（≥1kHz，独立硬实时，不依赖通用中间件/主机）              │  │
│ │  双编码器/力矩/温度直读 → 传动观测器/共形界 U_trans → 健康/降额          │  │
│ │  租约验证 Accept(ℓ,t,x)（TTL/seq/签名/包络/J_trans）                    │  │
│ │  安全壳 u^safe=Π_{J_trans}(u^nom)（最坏界/能量罐/阻抗/限速/驻泊/急停）  │  │
│ │  失败/过期/越界/不一致 → G_trans/G_bus 本地安全驻泊（T_stop≤TTL_min）   │  │
│ └───────────────────────┬────────────────────────────────────────────────┘  │
│                         ↓                                                   │
│                   谐波减速器关节 → 编码器/力矩/温度反馈                      │
│                                                                             │
│ 监控总线(≥1kHz): 异步 e-process/序贯共形 / 风险预算分解 / 停滞后备           │
│ 统一降级格: (G_trans∧G_bus) ⊐ G_gait ⊐ G_ASR ⊐ G_SLAM ⊐ G_task ⊐ G4 ⊐ G2   │
│ 恢复: replan / recover_gait / derate / maintenance_hold / help / return    │
│ 审计: 哈希链证据图（消息-租约-投影-降级-恢复-健康）→ 回放/归因/再校准        │
└────────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def mid_hd_rol_offline_training(prev_stack, hd_data, bus_data,
                                mission_specs, demos, calib_sets,
                                robot_model, planner_backbone,
                                vision_encoder, L_max=12, epochs=100):
    stack = prev_stack  # QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-v2 + GAIT-LOOP-ROL

    # 1. 可信中间件契约、调度/隔离与信任策略
    bus_contracts = {}
    for path in enumerate_safety_paths(robot_model):
        bus_contracts[path.topic] = design_channel_contract(
            path, qos=path.qos, f_min=path.f_min,
            delta_max=path.delay_budget, eps_qos=path.eps_qos,
            priority=path.priority, redundancy=path.redundancy,
            auth=path.auth_policy)
    schedulable = verify_schedulability(bus_contracts, robot_model)
    assert schedulable, "safety path deadline budget infeasible"
    trust_policy = build_trust_state_machine(bus_contracts)
    lease_verifier = build_lease_verifier(bus_contracts, robot_model)
    clock_config = configure_clock_sync(max_skew=robot_model.delta_clk_max)

    # 2. 谐波传动辨识、观测器与共形界
    hd_params = identify_harmonic_drive(hd_data, robot_model)
    friction = fit_friction(hd_data, hd_params)
    hysteresis = fit_hysteresis_operator(hd_data, hd_params)
    kinematic_err = fit_kinematic_error(hd_data, hd_params)
    wear_model, fatigue_model, thermal_model = fit_degradation_models(hd_data)
    trans_observer = train_transmission_observer(
        hd_data, hd_params, hysteresis, friction, kinematic_err)
    conformal_hd = conformal_calibrate_transmission(
        trans_observer, calib_sets['hd'], alpha_trans=robot_model.alpha_trans)
    drift_detector = train_drift_ood_detector(hd_data, calib_sets['hd'])
    trans_envelope = build_transmission_envelope(
        hd_params, wear_model, fatigue_model, thermal_model, robot_model)
    rul_model = train_rul_interval_model(hd_data, calib_sets['hd'])

    # 3. LSI 安全壳/安全驻泊与故障注入验证
    safety_shell = build_transmission_safety_shell(
        robot_model, trans_envelope, conformal_hd)
    safe_stop_policy = train_local_safe_stop(robot_model, trans_envelope)
    verify_lsi_wcet_and_stop_time(safe_stop_policy, robot_model,
                                  TTL_min=robot_model.TTL_min)
    inject_bus_faults_and_verify(lease_verifier, safety_shell, safe_stop_policy,
                                 bus_data, faults=['delay','drop','reorder',
                                 'replay','spoof','partition','clock','crash'])

    # 4. 联合契约/自动机/准入与稳定裕度
    joint_contracts = calibrate_timing_transmission_contracts(
        mission_specs, bus_contracts, trans_envelope, robot_model)
    gamma_calibrator = build_gamma_tt_estimator(
        robot_model, bus_contracts, trans_envelope)
    product_automaton = build_product_automaton_tt(
        mission_specs, joint_contracts, product_automaton_prev=stack.gait_model)
    admit_tt = train_option_admission(joint_contracts, gamma_calibrator,
                                      trans_envelope, calib_sets['mission'])

    # 5. 异步随时有效监控与风险预算
    async_eproc = calibrate_async_eprocess(calib_sets['monitor'],
                                           delay_buckets=robot_model.delay_buckets)
    risk_budget = allocate_risk_budget(
        async_eproc, calib_sets['monitor'],
        eps_components=robot_model.eps_components)
    failure_clf = train_failure_cause_classifier(demos, hd_data, bus_data)
    audit_schema = build_audit_schema(robot_model)

    # 6. 分层策略联合课程训练
    task_planner = finetune_task_planner(planner_backbone, demos,
                                         mission_specs, admit_tt)
    gait_policy = stack.gait_policy
    for stage in curriculum_stages(L_max, hd_data, bus_data):
        for batch in stage:
            net = sample_network_condition(batch, stage.net_difficulty)
            hd = sample_transmission_condition(batch, stage.hd_difficulty)
            adv = adversarial_faults(net, hd, eps=stage.adv_radius)
            loss = stack.loss(batch) \
                 + lam_obs * transmission_obs_loss(trans_observer, hd, adv) \
                 + lam_cal * async_conformal_loss(trans_observer,
                                                  async_eproc, hd, net) \
                 + lam_bus * bus_health_loss(task_planner, net, adv) \
                 + lam_tt * joint_contract_loss(
                       task_planner, gait_policy, joint_contracts,
                       safety_shell, gamma_calibrator, hd, net) \
                 + lam_health * health_loss(rul_model, wear_model,
                                            fatigue_model, thermal_model, hd) \
                 + lam_bc * bc_demo_loss(task_planner, gait_policy, demos)
            loss.backward(); opt.step()

    return dict(bus_contracts=bus_contracts, trust_policy=trust_policy,
                lease_verifier=lease_verifier, clock_config=clock_config,
                hd_params=hd_params, trans_observer=trans_observer,
                conformal_hd=conformal_hd, drift_detector=drift_detector,
                trans_envelope=trans_envelope, rul_model=rul_model,
                safety_shell=safety_shell, safe_stop=safe_stop_policy,
                joint_contracts=joint_contracts, gamma_tt=gamma_calibrator,
                product_automaton=product_automaton, admit_tt=admit_tt,
                async_eproc=async_eproc, risk_budget=risk_budget,
                failure_clf=failure_clf, task_planner=task_planner,
                gait_policy=gait_policy, audit_schema=audit_schema)
```

### 0.9 在线执行伪代码

```python
def mid_hd_rol_online_step(obs, pc, state, mission, prev_plan, prev_cmd):
    # ---------- 慢回路：可信证据、任务与联合准入（1–5Hz） ----------
    fresh_msgs = [m for m in state.inbox if is_fresh_and_authenticated(m, state)]
    state.reject_count += len(state.inbox) - len(fresh_msgs)
    state.evidence_graph.update(fresh_msgs, t_use=state.t_local)
    state.M_sem = update_semantic_map(fresh_msgs, state.M_sem)
    state.terrain = update_terrain_map(pc, state.terrain)
    state.epi_memory = update_episodic_memory(state.epi_memory, obs, state)

    state.q_bus = estimate_bus_quality(fresh_msgs, state.inbox, state.bus_contracts)
    (state.trans_state, state.U_trans) = state.trans_observer.update(
        state.joint_sensors, state.t_local)
    state.health = state.health_model.update(state.trans_state, state.U_trans)
    state.alpha_derate = derate_factor(state.health, state.U_trans)
    if state.drift_detector.is_ood(state.trans_state, state.U_trans):
        state.request_gate('G_trans', reason='trans_ood')

    state.q_t = state.dfa.step(evaluate_predicates(state.M_sem, state.terrain))
    robust = tl_robustness(mission.phi, state.trace)
    progress = state.progress(state.q_t)
    state.progress_window.append(progress)
    progress_delta = window_delta(state.progress_window, W=state.W)
    stagnated = (state.q_t not in state.dfa.F) and (progress_delta < state.eps_prog)

    if state.q_t in state.dfa.F:
        return mission_complete(state)

    replan_needed = (prev_plan is None) or stagnated or state.replan_requested
    if replan_needed and state.planner_deadline_ok():
        candidates = constrained_decode(state.task_planner, mission.phi,
                                        state.q_t, state.M_sem, state.dfa,
                                        B=state.B)
        admitted = [s for s in candidates
                    if verify_contracts_and_dfa(s, state)
                    and all(admit_tt(o, state, s) for o in s)]
        C_plan = conformal_plan_set(admitted, state.feasibility_head,
                                    state.q_plan, state.delta_plan)
        if not C_plan:
            state.request_recovery('no_admissible_plan',
                                   cause=state.failure_clf.predict(state))
        else:
            prev_plan = select_plan_by_rollout(C_plan, state.progress,
                                               state.resource_est, state.health)
            state.option = prev_plan[0]
    else:
        state.option = next_option_if_terminated(prev_plan, state)

    # 为当前选项申请/续期安全租约（经可信通道下发）
    lease = request_lease(state.option, state.t_local,
                          ttl=state.joint_contracts[state.option.id].TTL,
                          envelope=state.joint_contracts[state.option.id].tau_env,
                          seq=state.next_seq(), signer=state.signer)
    state.pending_lease = lease

    # ---------- 中回路：步态与传动约束（20–100Hz） ----------
    footholds = sample_footholds(state.terrain, affordance=state.affordance)
    F_t = {p for p in footholds if A_footh(p) >= state.tau_footh(p)}
    state.q_gait = gait_quality(state, F_t, state.slip_model,
                                state.friction_model)
    state.gamma_tt = state.gamma_tt.estimate(
        delta_max=state.joint_contracts[state.option.id].delta_max,
        eps_tau=state.U_trans.eps_tau, trans_state=state.trans_state,
        control_gain=state.control_gain, Ts=state.Ts)
    if state.gamma_tt < state.gamma_min:
        state.request_gate('G_trans', reason='stability_margin')

    mode = select_gait_mode(state.gait_graph, state.option, F_t,
                            state.q_gait, state.contracts, state.gates)
    if mode != state.mode:
        if in_switch_region(state.x, state.mode, mode, state.switch_regions) \
           and phase_in_window(state.phase, state.mode, mode, state.gait_graph):
            state.mode = mode; state.switch_hysteresis = state.K_sw
        else:
            mode = state.mode

    mpc_sol = solve_contact_implicit_mpc(
        state.x, F_t, state.mode, state.option, state.q_gait,
        state.collision_potentials, trans_envelope=state.trans_envelope,
        alpha_derate=state.alpha_derate, eps_tau=state.U_trans.eps_tau)
    if mpc_sol is None or not mpc_sol.feasible:
        state.request_recovery('gait_infeasible')
        return execute_safe_stance(state)

    contract_res = contract_residual(state.option.contract, state.q_gait,
                                     state.x, state.resource)
    if contract_res > 0:
        state.request_recovery('contract_violation')

    # ---------- 快回路：相位策略 + 本地安全壳（500–1000Hz） ----------
    z = encode_task_condition(state.option, state.M_sem, state.q_gait,
                              state.alpha_derate)
    action_nom = state.gait_policy(state.x, state.phase,
                                   mpc_sol.gait_params, z)
    # 名义指令经可信通道送入 LSI；LSI 内部再验证租约并投影
    action_safe = state.lsi.project_and_validate(
        action_nom, state.pending_lease, state.joint_sensors,
        state.t_local, state.U_trans, state.trans_envelope)
    if action_safe is None:
        state.request_gate('G_bus' if state.lsi_lease_failed else 'G_trans',
                           reason='lease_or_envelope_violation')
        return state.lsi.safe_stance()

    state.x_next = step_robot(action_safe, state.x)
    state.phase = advance_phase(state.phase, mpc_sol.gait_params)
    state.o_trace.append((state.x, action_safe, state.pending_lease))

    # ---------- 监控与仲裁（≥1kHz + 异步随时有效） ----------
    X_t = violation_indicator(state, contract_res, mpc_sol, state.q_bus,
                              state.U_trans, action_nom, action_safe)
    state.async_eprocess.update(X_t, delay=state.observed_delay)
    state.seq_conformal.update(state.trans_state, state.U_trans)
    state.risk_budget.consume(state.r_t, state.q_bus, state.health)

    Gamma_bus = {
        'stale_or_unauthed': state.reject_count > 0 and state.mode_critical,
        'deadline_miss': state.q_bus.p_miss > state.bus_contracts.thresh_miss,
        'auth_fail': state.q_bus.p_auth > state.bus_contracts.thresh_auth,
        'clock_invalid': state.clock.skew > state.clock_config.delta_clk_max,
        'partition_or_crash': state.bus_partition or state.host_heartbeat_lost,
    }
    Gamma_trans = {
        'uncertainty_wide': state.U_trans.eps_tau > state.eps_tau_max,
        'envelope_violation': state.lsi.projection_distance > state.rho_proj,
        'health_low': state.health.margin < state.h_hd_min,
        'temp_high': state.health.T > state.T_max,
        'observer_inconsistent': state.trans_observer.inconsistent,
    }
    Gamma_long = {
        'tl_violation': robust < 0,
        'stagnation': stagnated,
        'gait_infeasible': mpc_sol is None or not mpc_sol.feasible,
        'low_resource': state.resource.below_reserve(),
        'asr': state.gate_asr,
        'slam': state.gate_slam,
        'risk_budget': state.async_eprocess.value >= 1.0 / state.alpha_seq,
    }

    if any(Gamma_bus.values()) or any(Gamma_trans.values()) or any(Gamma_long.values()):
        # LSI 首先按租赁/TTL/包络保证本地安全；上层恢复与任务重规划并行
        lsi_action = state.lsi.enforce_safety(stale=any(Gamma_bus.values()),
                                              trans=any(Gamma_trans.values()))
        recovery = state.recovery_automaton.select(
            Gamma_bus, Gamma_trans, Gamma_long, state.failure_clf,
            state.epi_memory, state.health)
        return handle_recovery(recovery, state, prev_plan, prev_cmd)
        # 注：LSI 的本地安全动作不受上层恢复延迟影响

    state.log.append(record_timed_audit(
        state.evidence_graph.recent(), state.pending_lease,
        action_nom, action_safe, state.U_trans, state.health,
        Gamma_bus, Gamma_trans, Gamma_long))
    state.q_t_merged = merge_quality(state.q_t, state.q_cmd,
                                     state.q_gait, state.q_bus)
    return execute_action(action_safe, state)
```

### 0.10 实验设计

**长程任务基准（继承 GAIT-LOOP-ROL 并增加时序/传动维度）**：

| 任务 | 说明 | 新增挑战 |
|---|---|---|
| T1 多房间巡检并返回 | 多子目标 + 归位 | 弱网/拥塞下证据过期与任务活性 |
| T2 跨楼层搬运/交付 | 楼梯/载荷/能量 | 谐波传动热/疲劳降额、柔顺切换、租约续期 |
| T3 搜索目标并报告 | 开放词表搜索 | 语义证据新鲜度/可信来源、信息增益与带宽 |
| T4 复杂地形保持稳定 | 湿滑/碎石/窄桥/行人 | 柔性+迟滞+延迟耦合下的稳定裕度、安全壳投影 |
| T5 长时巡逻与中断重规划 | 语音中断/路径堵/低电 | 混合关键级调度、重放/伪造检测、审计 |
| T6 传动退化/老化任务 | 磨损/温升/维护后重标定 | 健康监测、RUL、降额、再准入与维护停泊 |

**中间件故障/攻击注入矩阵**：

| 工况 | 注入参数 | 主要观察 | 期望安全行为 |
|---|---|---|---|
| 理想 | 无丢包，时延 <1ms | 基线性能 | 正常任务，Fresh 率≈1 |
| 抖动/拥塞 | 时延 5–100ms、抖动 1–20ms、队列溢出 | 租约续期/过期、回调抖动 | 自动降速/本地自治，绝不执行过期命令 |
| 丢包/乱序/重复 | 丢包 1–20%，乱序/重复 | Fresh/seq 判定、监控 | 拒收/冗余重试，无静默错用 |
| 重放/伪造/未认证 | 重放旧包、伪造 topic、错误签名 | 验签/防重放/信任状态 | 拒绝并隔离，审计告警 |
| 时钟攻击/漂移 | 偏斜 1–100ms，跳变 | 跨节点新鲜性/因果性 | 时钟失效→G_bus/本地时基/驻泊 |
| 节点崩溃/分区 | 杀主机/断网/延迟恢复 | 心跳/看门狗/租约 TTL | LSI 在 TTL 内安全驻泊/恢复后再准入 |
| 带宽耗尽/发现风暴 | 背景流量/节点 churn | 调度/优先级/隔离域 | 安全关键路径不受影响，规划降级 |

**谐波传动测试矩阵**：

| 工况 | 测试/扰动 | 观测 | 期望 |
|---|---|---|---|
| 新件标称 | 扫频/阶跃/加载 | 刚度/阻尼/迟滞/摩擦/运动误差 | 共形覆盖≥1−α_trans，观测误差有界 |
| 正反转/换向 | 周期换向、低速 | 迟滞/空程/lost motion | 换向冲击受限，估计界准确 |
| 高温/低温 | 温度循环/热浸 | 刚度/摩擦/温度模型 | 降额触发/温升受限，不越包络 |
| 过载/冲击 | 峰值力矩/1–3 倍阶跃 | 柔轮应力/偏转/背隙/跳齿风险 | 安全壳投影/安全驻泊，柔轮不越峰值 |
| 磨损/润滑退化 | 加速寿命/长期循环 | 参数漂移/残差/RUL | 漂移检测、降额、维护请求、再标定 |
| 传感故障 | 双编码器不一致/偏置/噪声 | 观测器不一致检测 | 冗余切换/投票或安全驻泊 |
| 柔性+延迟联合 | 延迟 5–100ms + 变刚度/迟滞 | 闭环裕度/振荡/能量罐 | γ_tt 保持，失稳前柔顺/驻泊 |

**对比变体（新增 6 组）**：

| 变体 | 可信中间件/租约 | 谐波传动观测/安全壳 | 联合契约/准入 | 异步监控/审计 | 预期 |
|---|---|---|---|---|---|
| B0 | 否（理想总线） | 否（刚体齿轮） | 否 | 仅原有 | 既有 GAIT-LOOP-ROL + 上游基线；弱网/柔性下失效 |
| B1 | 仅租约/看门狗 | 否 | 否 | 部分 | 拒绝过期命令，但柔性+延迟下振荡/过载 |
| B2 | 仅 DDS QoS/重试 | 是（观测+安全壳） | 否 | 部分 | 传动更安全，但弱网/重放/时钟问题仍击穿证据链 |
| B3 | 是（认证+租约+LSI） | 是（观测+安全壳） | 否 | 否 | 单点安全改善，但联合契约/准入缺失导致任务级失配 |
| B4 | 是 | 是 | 是 | 否 | 接近完整，但长程异步监控/审计不足 |
| B5 (MID-HD-ROL) | 全 | 全 | 全 | 全 + 健康/再准入 | 综合最优：安全、零过期执行、任务成功率、效率折中最佳 |

同时与外部基线比较：理想总线+固定阻抗刚体控制、ROS 2 默认 QoS+柔顺控制、基于力矩传感器的商用关节安全壳、以及端到端 VLA/分层 RL 速度跟踪基线。

**评估指标**：
1. 任务成功率、scTLTL 满足率、$\rho_\varphi$、进度势曲线、停滞率、静默死锁率、求助率；
2. 时序/证据：stale-act 率（目标为 0）、未认证/重放接受率（目标为 0）、Fresh 覆盖率、端到端时延 p99/抖动、deadline-miss 率、租约续期失败率、LSI 接管时间 $T_{stop}$ 与安全驻泊成功率；
3. 传动：$\hat\tau_t$ 与 $\hat\theta_l$ 误差、$\epsilon_\tau/\epsilon_\theta$ 覆盖率、包络违约率、迟滞/摩擦/运动误差辨识误差、扭矩脉动、回程/lost motion、温升峰值、磨损/疲劳/RUL 区间覆盖率与误差、过载/失效事件；
4. 安全/稳定：每 100m 倒地率、碰撞率、危险指令误执行率、闭环稳定裕度 $\gamma_{tt}$ 分布、振荡/失稳事件、$G_{bus}/G_{trans}/G_{gait}/G_{task}$ 触发率；
5. 监控/恢复：异步 e-process/序贯共形误报/漏报率、随时有效覆盖率、风险预算消耗、重规划成功率、维护请求准确率、恢复时间；
6. 效率/资源：完成时间、能耗/米、剩余电量、热/磨损余量、任务时延、降额导致的效率损失；
7. 消融：移除认证/租约/LSI/传动观测/安全壳/联合准入/异步监控/健康降额/审计各自的贡献；
8. 真机迁移：不同网络条件（Wi-Fi/共享总线/弱网）、不同载荷/地面/温度/磨损阶段、攻击注入与跨厂商中间件互操作。

**实验协议**：
- 仿真：Isaac Lab / Isaac Gym 物理接触与地形随机化；网络/中间件仿真器（DDS/ROS 2 执行器、时延/抖动/丢包/重放/分区/时钟偏斜注入）；谐波传动高保真模型（迟滞/摩擦/柔性/磨损/热）与真实台架数据混合；pyroomacoustics 同步语音干扰；
- 台架：谐波减速器关节测试台（双编码器/力矩/温度/加载/温箱）；实时网络测试床（多节点/交换机/流量发生器/攻击注入器）；
- 真机：Spot / Unitree（四足）或带谐波关节的机械臂/人形平台 + 机载相机/麦克风/IMU；办公/楼梯/室外混合地面；实际 ROS 2/DDS 栈与隔离安全岛；
- 统计：10 随机种子 × 50 episodes，95% CI，Wilcoxon 检验；报告随 $\Delta_{max}$、丢包/重放率、温度、磨损、任务长度 $L$ 的 scaling 曲线与安全-效率 Pareto 前沿；
- 对抗/漂移：弱网/拥塞/分区、重放/伪造/时钟攻击、分布外地形/温度/磨损、动态障碍、低电量、跨任务组合泛化；
- 形式化/合规：LSI 最坏执行时间/不变式验证报告、审计回放一致性、对 ISO 10218/ISO TS 15066/IEC 61508/ISO 21448/IEC 62443/SROS2 的映射检查。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 中间件契约过保守/吞吐下降 | 为保证时延/新鲜度预留过多带宽/优先级，导致规划/感知降频或任务效率下降 | 分层/按关键级分配；离线网络演算+在线 slack 重分配；非安全流可降级；仅在证据越界时收紧 | 极弱网/高负载下任务仍可能降速/停滞 |
| 时钟同步/跨节点因果失效 | 时钟偏斜/跳变或同步攻击使新鲜性/因果判断错误，过期证据被误判为新鲜 | 有界偏斜模型+时钟健康监测+多源校时；超界即拒绝跨节点证据/本地时基/驻泊；单调计数器/签名；审计验证 | 持续时钟攻击/长期漂移仍可能造成可用性下降或误隔离 |
| 本地安全岛成本/复杂性/认证 | LSI 需独立硬实时硬件/冗余/隔离，增加成本、功耗、集成与形式化验证难度 | 最小可信计算/控制集；复用 MCU/看门狗/双编码器；模块化可验证；Worst-case 分析+故障注入；按平台裁剪 | 低成本平台上仍可能难以实现完整容错/认证 |
| 谐波传动可观测性不足 | 低激励/高载荷/变温/磨损使迟滞/刚度/力矩不可观，共形界过宽或覆盖失效 | 分层共形+激励感知膨胀；有界安全激励/再标定；多传感器（双编码/力矩/温度/振动）融合；OOD 即降额/驻泊 | 无传感器/低成本关节在极端工况下仍可能无法可靠估计 |
| 共形界漂移/分布外/投毒 | 温度/磨损/地形漂移或攻击者污染校准数据，使不确定界过窄，覆盖失效 | 分层校准+变点/残差检测+保守注险；在线再校准仅在安全静默/有界激励；校准数据认证与隔离；漂移期收紧阈值 | 强非平稳/自适应攻击下覆盖仍可能退化 |
| 延迟—柔性耦合失稳 | 时延+柔性+迟滞+接触切换使闭环振荡/能量注入，安全壳投影仍可能因模型误差失稳 | 显式 $\gamma_{tt}$/小增益/无源条件；最坏界投影；能量罐/散射/导纳整形；低增益柔顺/安全驻泊兜底；延迟补偿保守 | 极端延迟/低刚度/高频接触下仍可能触发驻泊 |
| 安全壳投影保守/任务降级频繁 | 传动不确定界/健康降额/包络过严导致频繁降速、降额、驻泊，任务成功率与效率下降 | 分层校准+健康感知动态降额；区分安全关键/普通动作；恢复爬行/慢速；再标定/维护流程；联合准入避免无效下发 | 极端非结构/高磨损工况下仍可能过度保守 |
| 联合契约与准入误判 | 时序—传动可行性预测错误，准入不可行选项（执行中失败）或拒绝可行选项（任务停滞） | 离线调度/稳定裕度证明+在线验证器+保守准入；失败原因分类与快速重规划；共形计划集 | 新任务/新硬件组合仍需人工兜底 |
| 多故障/攻击与相关性 | 网络拥塞、高温高载荷、节点失陷与传感器故障在长程中相关叠加，击穿独立假设下的预算 | 依赖感知/共享因子保守界；风险预算动态分解；LSI 硬兜底与双通道/冗余；认证/隔离/审计；故障注入对抗课程 | 高水平协同攻击或极端多故障仍可能超出安全预算 |
| 运行中重配置引入风险 | 重辨识/重调度/部件更换期间安全包络不完整或任务被打断 | 强制安全驻泊/有界激励/留出验证/独立验证器/再准入；无法完成则保持降额/驻泊/维护 | 维护窗口影响任务连续性，且验证开销较大 |

**当前方案最大风险**：MID-HD-ROL 的安全与可用性取决于「可信安全总线/租约/本地安全岛 + 谐波传动观测与共形安全壳 + 时延—柔顺稳定裕度 + 联合契约/准入/异步风险预算」多层的精确配合——若传输时限、认证/隔离、传动不确定界、健康降额或安全包络设得过于保守，机器人会在弱网/新件/低温升等本可运行的工况下频繁降额、拒动或驻泊，任务成功率与效率被保守性拖垮；若为了流畅放松租约 TTL/认证、共形界、无源稳定条件或疲劳热降额，真实部署中的拥塞抖动、重放/伪造、迟滞摩擦耦合与磨损热退化又会在长程中相关叠加，造成力矩估计失真、柔顺振荡、柔轮过载失效或执行过期/未认证命令，因此必须把「本地安全岛强制接管 + 租约到期即安全驻泊 + 传动包络硬投影 + 端到端认证新鲜证据链」作为不可协商的硬底线。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：中间件 / 谐波减速器）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势、动态障碍图、$G_{SLAM}$）、SPEECH-SHIELD-ROL-v2（波束成形/SINR、N-best/共形/随机平滑、跨模态认证、竞赛训练、行为克隆、$G_{ASR}$）与 GAIT-LOOP-ROL（scTLTL 任务自动机、选项步态契约、接触隐式步态 MPC、随时有效监控、$G_{gait}/G_{task}$）的全部积累，提出 **MID-HD-ROL**：Middleware- and Harmonic-Drive-aware Robust Operation Layer（中间件—谐波减速器感知的鲁棒运行层）。核心主张：此前所有工作都在两个**未言明的理想化**之上成立——(i) 传感器、规划器、监控器、控制器之间的消息「按时、按序、真实、新鲜、同钟」地到达（把中间件当作透明管道）；(ii) 关节电机与连杆之间的谐波减速器是「刚性、无迟滞、扭矩即电流、状态可直测、长期不退化」的理想齿轮。真实系统里，**中间件是机器人的神经系统与证据链**，**谐波减速器是关节的柔性传动与隐藏状态**；二者一旦非理想，前面所有语义安全、碰撞安全、步态安全与长程安全都会在「证据过期/来源不可信/力矩估计偏差/柔顺振荡/疲劳失效」处被静默击穿。本轮把**带时限、带溯源、带认证的证据链**与**带迟滞、摩擦、运动误差、磨损与热退化的谐波传动**都提升为一等安全对象，并用**时序—传动联合契约、可信安全总线、传动感知安全壳、端到端审计轨迹**把它们耦合进现有安全体系：网络给控制定「证据新鲜度与租约」，传动给网络回「物理可行域与稳定裕度」；不可信/过期的证据不能驱动执行器，超包络/失稳的指令必须在本地安全岛被投影或驻停。

**直觉解释（先给画面，再给定义）**：
- **中间件**：不是「发个 topic 就完了」，而像机器人身体里的**邮局 + 交通管制 + 公证处 + 消防通道**。每条消息都带「何时发生、何时发出、何时到达、最晚何时必须到、谁发的、是否被篡改/重放、是否还被允许使用」；安全监控不能只问「传感器说了什么」，还要问「这句话是几秒前的、是不是已经被撤销的旧命令、是不是冒充的节点塞进来的、跨时钟换算后到底晚没晚」。高优先级的「即将摔倒/关节过载/急停」证据必须有**预留的消防通道**，而不是和语音流、日志、地图更新挤在同一个队列里；一旦总线拥塞、节点掉线、时钟漂移或发现重放攻击，系统必须自动退到**本地安全岛**（不依赖网络也能在截止期内完成安全驻停的最小可信计算与控制闭环），而不是拿着过期命令继续跑。
- **谐波减速器**：不是「减速比 $N$、把力矩放大 $N$ 倍」这么简单，而像关节里一条**有弹性、会记仇、会疲劳、带一点空程的橡皮筋**。电机转很多圈，柔性轮（flexspline）变形后带动刚轮/输出，柔轮与波发生器的啮合带来**迟滞与非线性刚度**，齿面摩擦、运动误差、扭矩脉动和少量空程（lost motion）让「电机电流→输出力矩」「电机编码器→输出关节角」都只是一个有偏、有延迟、随温度/磨损漂移的估计；长时间大载荷还会让柔轮疲劳、润滑退化、热漂移，使同一组阻抗/力矩命令从安全变成危险。控制它像控制一条「看不见自己真实输出、会发热、会累、会打滑一点点」的肌肉：必须用双编码器/力矩/温度观测去**估计隐藏状态并给出共形置信界**，在界变宽或健康度下降时**降额、柔顺、限速、驻停**，而不是盲信电机侧读数。
- **为什么必须把两者耦合**：中间件的延迟/抖动/丢包/时钟偏斜会直接改变关节力矩生效的时刻，而谐波传动的柔顺性会把「迟到的力矩阶跃」变成**振荡、超调、能量注入甚至失稳**；反过来，传动侧的迟滞/磨损/温升会让「证据里的力矩/接触状态」不确定性半径变大，安全层必须索取更保守的力矩包络与更短的命令租约，中间件就必须为安全证据和本地驻停预留更低时延/更高优先级。也就是说，**通信时序是新的稳定性参数，谐波传动是新的证据不确定性源**；二者不是两个独立模块，而是同一条「感知—证据—决策—执行」因果链上的两段非线性环节。
- **随时有效的端到端安全（anytime-valid, end-to-end）**：不是每帧独立判一次就算，而是像**法庭证据链 + 飞机黑匣子**：每一条驱动执行器的命令都能追溯到「哪条传感器证据、何时发生、经由哪些节点、何时被使用、当时传动置信界多宽、安全壳如何投影」；任何一环过期/失认证/越界就触发对应的本地降级。长期运行时用 e-process/序贯共形在**异步、乱序、删失到达**的观测上维持时间一致的误报/漏报控制，不让任务越长安全预算越被稀释。

**本轮动机**：
- 现有 QUASAR-ROL / SLAM-ROBUST / SPEECH-SHIELD-ROL-v2 / GAIT-LOOP-ROL 的安全证明都隐含「消息按时、按序、可信、同钟到达」与「执行器精确执行力矩指令」。在 ROS 2/DDS 多节点、混合关键级、共享 CPU/网络与低功耗边缘平台上，这个假设经常被下列现实击穿：回调抖动、执行器线程优先级反转、DDS QoS 配置不一致、队列溢出、发现风暴、时钟不同步、节点重启、消息丢失/重复/乱序、旧地图/旧感知包在安全监控里被当成新鲜证据；而攻击面上还存在未认证发布者、重放旧命令、伪造语音/地图、恶意占用带宽或伪造时钟。
- 真实四足/人形/机械臂普遍采用**谐波减速器**：高减速比、紧凑、近零背隙，但带来柔轮柔性、迟滞、非线性刚度、摩擦、运动误差、扭矩脉动、空程、温升、疲劳与润滑退化。若仍把关节当刚体，会产生：力矩估计偏差导致抓取/支撑力失控；阻抗控制因柔性+延迟失去无源性而振荡；冲击载荷超过柔轮疲劳极限；双编码器误差/空程在换向时被误判为接触或碰撞；热/磨损使标定失效，长程任务中同一策略逐渐失稳。
- 长程任务（GAIT-LOOP-ROL）中，时序与传动的非理想性会**相关累积**：同一网络拥塞区间/同一高温载荷区间/同一磨损状态下，多个关节的估计偏差与延迟同时恶化；若仍用固定阈值和独立假设，安全风险预算会被系统性击穿。
- 需要一个统一框架，把「谁在何时、以何来源、用多旧的证据、在多窄的传动置信界内」变成可验证的契约，并在**中间件/调度器、关节传动观测器、安全岛、任务规划器**之间形成可执行、可降级、可审计的闭环。

**本轮核心判断**：
1. **中间件 = 有时限、可认证、可审计的证据总线**：每条消息携带来源、序号、事件时间、发送/接收时间、截止期、QoS、签名/能力令牌/防重放计数；安全监控只消费满足新鲜性、按时性、顺序性与认证性的证据。过期/乱序/重放/未认证证据不得驱动执行器。
2. **本地安全岛（Local Safety Island, LSI）是不可协商的硬底线**：一个与通用中间件隔离的硬实时最小闭环，独立调度、独立内存/网络、可读取关节双编码器/温度/力矩并直接执行安全驻停/降额/投影；当总线/主机/节点失效时，它在命令租约到期前完成安全接管，绝不等待网络。
3. **安全租约（safety lease）替代「持续信任」**：每条执行器命令都附带一次性、短期、可验证、单调序号的租约（目标关节/力矩包络/TTL/签名）；执行器只在租约有效且状态在传动安全包络内时执行，租约过期自动进入安全驻泊/柔顺保持。租约续期必须依赖新鲜、认证的状态证据。
4. **谐波减速器 = 带隐藏状态的时变非线性两惯量传动**：显式建模柔性、迟滞、摩擦、运动误差、空程、扭矩脉动、磨损/疲劳/热；用双编码器（电机侧+输出侧）与力矩/电流/温度观测，在线估计输出角、输出力矩、迟滞状态与健康度，并给出共形置信区间。
5. **传动感知安全壳（transmission-aware safety shell）**：用最坏情况置信上界做力矩/速度/加加速度/偏转/温度/疲劳投影，保证真实输出力矩与柔轮应力不越包络；在延迟与柔性下保持无源性（能量罐/散射/阻抗整形）；当不确定半径过大或投影距离过大时触发传动降级 $G_{trans}$。
6. **时序—传动联合契约 $C_o^{tt}$**：把选项/命令的步态契约扩展为「端到端最大时延 $\Delta_{max}$、最大证据年龄、QoS 漏期概率、命令 TTL、力矩/速度包络、热/疲劳降额、所需服务率」；只有存在可调度中间件路径且闭环在延迟+传动不确定下仍满足稳定裕度的选项才被准入。网络给控制定新鲜度与租约，传动给网络回报物理可行性与降额。
7. **双重降级闸门 $G_{bus}$ 与 $G_{trans}$**：$G_{bus}$ 处理延迟/丢包/重放/分区/时钟/节点失效（拒收→冗余通道→本地自治→安全驻停）；$G_{trans}$ 处理传动不确定/迟滞/温升/疲劳/冲击（降额→柔顺阻抗→限速→安全驻停/维修请求）。二者位于本地安全岛最高优先级，与 $G_{gait}/G_{ASR}/G_{SLAM}/G_{task}/G_4/G_2$ 组成统一动作集格，多闸门取交集（更保守者生效），永远保留安全驻停兜底。
8. **异步随时有效监控与风险预算分解**：在延迟、乱序、删失观测下维护时间一致的 e-process/序贯共形监控；把风险预算显式分给总线 $\varepsilon_{bus}$、传动 $\varepsilon_{trans}$、步态/计划/恢复等，并按突变/漂移/温度/链路质量动态重分配但不突破总预算。
9. **联合校准与故障注入训练**：谐波传动在台架（扫频、正反转、加载、热浸、冲击/过载、磨损加速）与真机上系统辨识；中间件在仿真/测试床做时延、抖动、丢包、乱序、重放、伪造、分区、时钟偏斜、回调超时注入；用课程学习从「理想网络+刚性关节」逐步过渡到「弱网+柔性退化关节」，并保留既有行为克隆锚定防遗忘。
10. **端到端有符号审计与运行中重配置**：每条命令建立跨中间件与传动的因果证据链，进入防篡改日志用于归因/重标定/责任审计；拓扑变化、参数漂移、维护后必须经过安全停驻/静默—有界激励—重辨识—验证—再准入协议，禁止在运行中无证据地热改安全界。
11. **与长程任务层的接口**：任务选项的可行性不仅看语义/几何/步态，还要看时序—传动联合契约 $C_o^{tt}$ 与扩展可行性核 $\mathcal K^{tt}_{viable}$；若某选项在当前网络/温度/磨损/电量下无法在租约和稳定裕度内完成，规划器应重规划、降级速度/载荷、或请求维护/求助，而不是让底层硬扛。

**形式化框架（全新编号 186–215）**：

186. **带时限与溯源的证据消息**：一条消息记作
$$
m=(s,\kappa,r,\mathrm{seq},t^{ev},t^{send},t^{rec},t^{ddl},y,\mathrm{prov},\mathrm{qos}),
$$
其中 $s$ 为源节点、$\kappa$ 为频道/主题、$r$ 为角色、$\mathrm{seq}$ 为单调序号、$t^{ev}$ 为事件时间（采样时刻）、$t^{send}/t^{rec}$ 为发送/接收时间、$t^{ddl}$ 为截止期、$y$ 为载荷、$\mathrm{prov}$ 为来源证明、$\mathrm{qos}$ 为服务质量标签；端到端因果证据图 $\mathcal G^{ev}_t=(\mathcal V,\mathcal E)$ 记录消息之间的 caused-by 关系与使用时刻 $t^{use}$。

187. **新鲜性、按时性与使用合法性**：
$$
\mathrm{Fresh}(m,t)=\big[t-t^{ev}\le \Delta_{max}\big]\land\big[t^{rec}\le t^{ddl}\big]\land\mathrm{Verify}(m)\land\big[\mathrm{seq}>\mathrm{seq}_{last}(s,\kappa)\big],
$$
端到端时延 $L(m,t)=t^{use}-t^{ev}$，等待年龄 $A(m,t)=t-t^{send}$，期限违约 $M^{ddl}(m)=\mathbf 1[t^{rec}>t^{ddl}]$。任何安全监控/控制输入必须满足 $\mathrm{Fresh}$，否则标记为过期/删失并触发保守插补或降级。

188. **中间件安全总线契约**：频道 $\kappa$ 的契约
$$
\mathcal C^{bus}(\kappa)=(f_{min},\Delta_{max},\varepsilon_{qos},\mathrm{prio},\mathrm{redundancy},\mathrm{payload},\mathrm{auth}),
$$
要求在任意时域上
$$
\Pr\Big[\sup_{t\ge0}L(m_t,t)\le\Delta_{max}\ \land\ p^{drop}_t\le\varepsilon_{drop}\Big]\ge1-\varepsilon_{qos},
$$
离线用网络演算/服务曲线 $\beta$ 与到达曲线 $\alpha$ 给出最坏时延/积压界，在线用截止期监视器与冗余通道验证契约；不同关键级使用独立 DDS domain/调度类。

189. **认证溯源与防重放**：来源证明
$$
\mathrm{prov}=(\mathrm{sig}_{k_s},\mathrm{token},\mathrm{ctr},\mathrm{epoch}),
$$
验证节点签名、能力令牌作用域（只能发哪些 topic、哪些字段）、防重放计数窗口与 epoch；$\mathrm{Verify}(m)=1$ 当且仅当签名有效、令牌未过期、计数严格递增且未被撤销。密钥泄露/节点失陷按最多 $f$ 个恶意节点建模（见 214），未认证或重放证据一律进入拒收/隔离流程。

190. **时钟模型与有界偏斜**：节点 $i$ 的本地时钟
$$
C_i(t)=t+b_i+\rho_i t+\xi_i(t),\qquad |b_i|\le B_i,\ |\rho_i|\le R_i,\ |\xi_i(t)|\le E_i,
$$
跨节点事件时间换算给出区间 $[t^{ev}-\delta_{ij},t^{ev}+\delta_{ij}]$，其中 $\delta_{ij}$ 由同步协议与上述界合成；若 $\delta_{ij}>\delta_{clk}^{max}$ 或时钟状态失同步，则跨节点新鲜性/期限判断不可信，触发 $G_{bus}$ 或仅使用本地时基。

191. **中间件健康/质量向量**：
$$
q^{bus}_t=\big(f^{fresh}_t,\hat L^{p99}_t,\hat J_t,p^{miss}_t,p^{drop}_t,p^{auth}_t,\hat\delta^{clk}_t,\rho^{queue}_t,\rho^{bw}_t\big),
$$
各分量附共形区间/滑窗分位数；$f^{fresh}$ 为满足 Fresh 的证据比例，$p^{auth}$ 为认证失败率，$\rho^{queue}/\rho^{bw}$ 为队列与带宽占用裕度。$q^{bus}_t$ 进入任务规划资源估计与降级判断。

192. **安全租约（safety lease）**：租约
$$
\ell=(id,o,t_0,\mathrm{TTL},\mathrm{seq},\mathcal E_\tau,\mathrm{sig})
$$
绑定目标选项/关节组 $o$、生效时刻 $t_0$、生存期 TTL、单调序号、允许力矩/速度包络 $\mathcal E_\tau$ 与签名。执行器接受条件
$$
\mathrm{Accept}(\ell,t,x)=\big[t_0\le t\le t_0+\mathrm{TTL}\big]\land\big[\mathrm{seq}>\mathrm{seq}^{last}\big]\land\mathrm{Verify}(\ell)\land\big[\tau^{cmd}\in\mathcal E_\tau\big]\land\big[x\in\mathcal J^{trans}_t\big].
$$
租约不可跨 TTL 复用；过期立即进入本地安全保持/驻泊，续期必须依赖新鲜认证的状态证据。

193. **中间件故障模型与本地安全岛**：故障集合
$$
\mathcal F^{bus}=\{\text{delay},\text{drop},\text{reorder},\text{dup},\text{replay},\text{spoof},\text{partition},\text{clock-drift},\text{callback-overrun},\text{node-crash}\}.
$$
本地安全岛（LSI）是独立于通用中间件的硬实时最小闭环：有界 WCET、独立内存/调度/看门狗与直连执行器/编码器通道，具备传感器读取、力矩投影、安全驻泊与急停原语；$G_{bus}$ 的动作集为 $\{\text{reject},\text{retry/redundant},\text{local-autonomy},\text{safe-hold},\text{emergency-stop}\}$，其安全接管必须在最小租约余量 $\mathrm{TTL}_{min}$ 内完成。

194. **谐波减速器非线性两惯量模型**：电机侧/输出侧动力学
$$
J_m\ddot\theta_m=\tau_m-\frac{1}{N}\tau_t-\tau_{f,m}(\dot\theta_m,T_m),\qquad
J_l\ddot\theta_l=\tau_t-\tau_{ext},
$$
传动扭矩采用含迟滞/柔性/运动误差的形式
$$
\tau_t=N\Big(K_w(\theta_w)\Delta_t+D\dot\Delta_t-h_t+e_{ripple}(\theta_m)\Big),\qquad
\Delta_t=\frac{\theta_m}{N}-\theta_l-e_k(\theta_m)-\delta_{bl}\,\sigma(\dot\theta_m),
$$
其中 $N$ 为减速比、$K_w$ 为随磨损/温度变化的等效扭转刚度、$D$ 为阻尼、$h_t$ 为迟滞/非局部记忆状态、$e_k$ 为周期运动误差、$e_{ripple}$ 为扭矩脉动、$\delta_{bl}$ 为空程/背隙项；$h_t$ 与摩擦均由耗散算子给出，满足无源/有界假设（见 196）。

195. **传动隐藏状态与双端观测**：传动状态
$$
x^{hd}_t=(\theta_m,\dot\theta_m,\theta_l,\dot\theta_l,h_t,\theta_w,T_t,D_t),\qquad
\psi=(N,K,D,\mu_f,e_k,\delta_{bl},e_{ripple}),
$$
可测输出 $y_t=(\theta_m^{enc},\theta_l^{enc},i_m,\tau_m^{sens},T_m,T_l)$（若无力矩传感器则以电流/磁通/观测器替代）；传动观测器输出 $(\hat\theta_l,\hat{\dot\theta}_l,\hat\tau_t,\hat h_t,\hat\theta_w,\hat D_t)$ 及不确定半径。$\theta_w$ 为磨损状态、$D_t$ 为疲劳损伤、$T_t$ 为温度状态。

196. **迟滞、摩擦与运动误差算子**：迟滞采用 Preisach/Prantl-Ishlinskii 或 Bouc–Wen 非局部记忆算子
$$
h_t=\mathcal H_{\theta_w}[\Delta_{0:t}],\qquad |h_t|\le h_{max},\ |h_t-h_{t-1}|\le L_h|\Delta_t-\Delta_{t-1}|,
$$
摩擦采用含 Stribeck/LuGre 静动切换的耗散映射 $\tau_f=\mathcal F_{\mu_f,T}(\dot\theta,z_f)$，满足 $\dot\theta\,\tau_f(\dot\theta)\ge0$；运动误差 $e_k(\theta_m)=\sum_{j=1}^{J}a_j\sin(j\theta_m+\phi_j)$，$e_{ripple}$ 同理。上述耗散性/有界性是后续无源性与置信界证明的假设。

197. **磨损、疲劳与热退化状态**：
$$
\theta_{w,t+1}=\theta_{w,t}+\Delta W(|\tau_t|,\dot\theta_t,\Delta_t,T_t),\qquad
D_{t+1}=D_t+\sum_{c\in\mathcal N_t}\Big(\frac{|\tau_t|}{\tau_{end}}\Big)^m\frac{1}{N_{end}},
$$
$$
T_{t+1}=T_t+a(T^{amb}-T_t)+b|\tau_t\dot\theta_t|-c(T_t-T^{amb}),
$$
分别对应磨损累积（Archard 型）、柔轮/轴承 Miner 疲劳损伤与热平衡模型；定义剩余健康裕度 $h^{hd}_t=1-\max(D_t/D_{max}, \theta_{w,t}/\theta_{w,max}, T_t/T_{max})$ 与带共形区间的剩余寿命 $\widehat{RUL}_t$。

198. **传动不确定性集合与共形界**：
$$
\mathcal U^{trans}_t=\Big\{(\theta_l,\tau_t,h_t):\ |\theta_l-\hat\theta_l|\le\epsilon_\theta(t),\ |\tau_t-\hat\tau_t|\le\epsilon_\tau(t),\ h_t\in[\underline h_t,\overline h_t]\Big\},
$$
其中 $\epsilon_\theta,\epsilon_\tau$ 由双编码器/力矩/温度数据在分层校准集上做（加权/序贯）共形校准得到，随激励不足、温度偏离、磨损增加、观测延迟增大而扩张；保证 $\Pr[(\theta_l,\tau_t,h_t)\in\mathcal U^{trans}_t]\ge1-\alpha_{trans}$，若半径或 OOD 分数超阈则触发 $G_{trans}$。

199. **传动安全包络**：
$$
\mathcal J^{trans}_t=\Big\{\tau_t:\ |\tau_t|\le\tau_{adm}(T_t,\theta_{w,t},D_t),\ |\tau_t|\le\tau_{peak}^{flex}(T_t),\ |\theta_l|\le\theta_{lim},\ |\dot\theta_l|\le\dot\theta_{lim},\ |\Delta\tau_t|\le\dot\tau_{lim}\Delta t,\ |\Delta_t|\le\epsilon_{def}^{max},\ \text{gearbox-safe}\Big\},
$$
其中 $\tau_{adm}=\alpha_T(T)\alpha_w(\theta_w)\alpha_D(D)\tau_{rated}$ 为综合降额后的持续扭矩，$\tau_{peak}^{flex}$ 为柔轮瞬时峰值限制，偏转/背隙约束避免剧烈换向冲击与跳齿；$\alpha$ 随健康度下降而单调减小。

200. **传动感知安全壳**：给定名义关节指令 $u^{nom}_t$，本地安全岛在考虑置信上界后投影
$$
u^{safe}_t=\Pi_{\mathcal J^{trans}_t}\big(u^{nom}_t\big),\qquad
\text{以 }\hat\tau_t+\epsilon_\tau(t)\text{ 与 }\hat\theta_l\pm\epsilon_\theta(t)\text{ 做最坏情况校验},
$$
并叠加延迟补偿、阻抗/散射整形与能量罐约束 $E^{tank}_t\ge0$（保证延迟/接触下的无源性）；若投影距离 $\|\Pi_{\mathcal J}(u^{nom})-u^{nom}\|>\rho_{proj}$ 或 $\epsilon_\tau(t)>\epsilon_\tau^{max}$ 或健康裕度 $h^{hd}_t<h^{hd}_{min}$，则触发 $G_{trans}$（降额/柔顺/限速/安全驻停/请求维护）。

201. **时延—柔顺耦合稳定裕度与联合契约**：定义闭环（位置/导纳/阻抗/力矩）在最坏时延 $\Delta_{max}$ 与传动不确定 $\mathcal U^{trans}$ 下的稳定裕度
$$
\gamma_{tt}(t)=\gamma_{tt}\big(\Delta_{max},\epsilon_\tau(t),K_w,T_t,D_t,T_s,\text{控制增益}\big)>0,
$$
可通过小增益/无源性/延迟裕度（如 $\phi_m/\omega_c$ 估计）在线保守计算，且 $\gamma_{tt}$ 对 $\Delta_{max}$、$\epsilon_\tau$、$1/K_w$ 单调递减。选项 $o$ 的时序—传动联合契约
$$
C_o^{tt}=(L_{max},\Delta_{max},\varepsilon_{qos},\mathcal J_o^{trans},\mathrm{TTL}_o,r_o^{min},\tau_o^{derate})
$$
要求存在中间件调度与关节控制使其满足 $\gamma_{tt}\ge\gamma_{min}$、所有证据 Fresh、租约可续期；选项准入（见 213）必须检查该契约。

202. **时序—传动乘积混合自动机**：扩展 GAIT-LOOP-ROL 的乘积自动机为
$$
\mathcal H^{tt}=\big(\mathcal A_\varphi\times\mathcal G_{gait}\times \mathcal T_{bus}\times\mathcal X^{hd},\ \mathrm{Clocks},E_{tt},\mathrm{Inv}\big),
$$
其中 $\mathcal T_{bus}$ 为消息租约/截止期/时钟同步状态自动机，$\mathrm{Clocks}$ 显式计时消息年龄、租约 TTL、回调/端到端时延；不变式 $\mathrm{Inv}$ 要求 $t-t^{ev}\le\Delta_{max}$、$t\le t_0+\mathrm{TTL}$、$x\in\mathcal J^{trans}$；转移守卫同时要求 Fresh 认证证据、传动包络与步态守卫满足，紧急通道为 urgent location/transition，禁止在过期证据或越包络状态下转移到执行动作。

203. **双速率时触发调度与截止期预算**：安全监控/本地安全岛 $\ge1$kHz（硬实时），关节控制 $500$–$1000$Hz，步态 MPC $20$–$100$Hz，任务规划 $1$–$5$Hz；采用固定优先级/EDF 混合调度与时间触发窗口，安全证据与租约续期获得最高优先级与预留带宽。端到端预算分解
$$
\Delta_{max}=\sum_{h=1}^{H}\big(W_h+Q_h+J_h\big)+\delta^{clk}+T_{comp}^{max},
$$
其中 $W_h$ 为最坏执行时间、$Q_h$ 为排队、$J_h$ 为抖动、$T_{comp}^{max}$ 为计算时延；调度准入控制需检查总利用率/可调度性不等式并保留 $\mathrm{TTL}_{min}$ 的安全余量。

204. **节点信任状态与证据准入**：节点/来源信任状态
$$
\eta_t=(l_t^{trust},r_t^{rep},\chi_t^{clk},\alpha_t^{att}),\qquad l_t^{trust}\in\{\text{trusted},\text{degraded},\text{untrusted}\},
$$
由认证结果、行为一致性（消息范围/频率/物理一致性）、时钟可信度与远程证明更新；只有 $l_t^{trust}\ge\tau_{trust}$ 且 $\mathrm{Verify}(m)=1$ 的证据才可进入安全监控，降级/不可信节点被隔离到独立 DDS domain/沙箱并触发 $G_{bus}$。

205. **故障隔离与冗余**：按关键级划分隔离域（DDS domain/进程/内存/核心绑定），安全岛与通用感知/规划物理或逻辑隔离；关键传感/执行链采用双通道/双编码器/看门狗与不一致检测，定义容错度 $f$（可容忍同时失效的独立通道数）与失效切换时间 $T_{sw}\le \mathrm{TTL}_{min}$；本地安全岛在主机崩溃/总线分区时仍能读取传感器并安全驻泊。

206. **健康预测、降额与预测性维护**：基于 195–197 的磨损/疲劳/热状态与在线观测，给出剩余寿命置信区间
$$
\widehat{RUL}_t=\Big[\underline{RUL}_t,\overline{RUL}_t\Big]\quad \text{使}\ \Pr[RUL\in[\underline{RUL},\overline{RUL}]]\ge1-\alpha_{hd},
$$
并定义降额因子 $\alpha_{derate}(t)=\alpha_T\alpha_w\alpha_D\alpha_{RUL}$；$\widehat{RUL}$ 低于任务剩余预算或维护阈值时，任务规划器应限制载荷/时长、安排返航维护或请求人工检查，禁止超过柔轮峰值/疲劳预算运行。

207. **扩展统一降级格**：中间件与传动安全闸门嵌入本地安全岛最高优先级：
$$
\big(G_{trans}\wedge G_{bus}\big)\ \sqsupset\ G_{gait}\ \sqsupset\ G_{ASR}\ \sqsupset\ G_{SLAM}\ \sqsupset\ G_{task}\ \sqsupset\ G_4\ \sqsupset\ G_2\ \sqsupset\ \mathrm{Normal},
$$
其中 $G_{trans}$ 动作集为 $\{\text{derate},\text{compliant-impedance},\text{limit-speed},\text{safe-hold},\text{maintenance-request}\}$，$G_{bus}$ 动作集见 193；多闸门同时触发取动作集交集（更保守/更接近安全驻停者生效），任何模式都保留本地安全驻停与急停兜底。

208. **异步随时有效监控与风险预算分解**：总风险预算
$$
\varepsilon_{total}\ge\varepsilon_{bus}+\varepsilon_{trans}+\varepsilon_{safe}+\alpha_{seq}+\delta_{plan}+\delta_{gait}+\epsilon_{contract}+\epsilon_{rec},
$$
每类监测用 e-process/序贯共形在全时域维持误差界；对延迟 $L_t$、乱序、删失观测使用保序/延迟桶加权更新，缺失或过期证据保守置 $X_t=1$（或注险上界），保证条件期望非增/置信序列时间一致：
$$
\Pr\Big[\exists t:E_t^{async}(\lambda_t)\ge1/\alpha\Big]\le\alpha,\qquad
\Pr[\forall t:\ \text{真值}\in\mathcal U^{trans}_t]\ge1-\alpha_{trans}.
$$
风险预算按链路质量、证据年龄、温度/磨损/健康度动态重分配，但不得突破总预算；预算不足触发 $G_{bus}/G_{trans}$ 或任务级降级。

209. **联合校准、系统辨识与故障注入数据**：谐波传动在台架与真机上采集扫频/正反转/加载/热浸/冲击/过载/加速磨损数据 $\mathcal D_{hd}$，辨识 $\psi$ 与迟滞/摩擦/退化参数；中间件在测试床/仿真注入时延、抖动、丢包、乱序、重复、重放、伪造、分区、时钟偏斜与回调超时，生成 $\mathcal D_{bus}$。分别在分层校准集上做共形校准，得到 $\epsilon_\theta,\epsilon_\tau$、$q^{bus}$ 阈值、$p_0,\lambda_t$ 与降额/告警阈值；数据按工况/温度/磨损分层以降低分布漂移导致的覆盖失效。

210. **运行中重配置与再准入协议**：当检测到拓扑变化、链路 SLA 变化、传动参数漂移/维护后更换部件、温度/磨损越过标定域时，执行：安全驻停/静默 $\to$ 有界安全激励采集 $\to$ 重辨识 $\hat\psi$/重估链路服务曲线 $\to$ 留出验证与共形再校准 $\to$ 通过独立验证器后重新签发租约/准入。禁止在运行中未经验证地热改安全包络、共形阈值或调度优先级；无法在预算内完成则保持降额/驻停或请求维护。

211. **端到端有符号因果审计**：为每个控制周期记录
$$
\big(\mathcal G^{ev}_t,\ \{m\},\ \mathrm{prov},\ t^{ev},t^{send},t^{rec},t^{use},\ \ell,\ u^{nom},u^{safe},\ \mathcal U^{trans}_t,\ \theta_w,D_t,T_t,\ \Gamma_{bus/trans/long},\ \text{降级/恢复}\big),
$$
用哈希链/签名构造防篡改日志，可回放验证「执行动作是否由 Fresh 认证证据在租约内且包络内产生」；用于事故归因、共形重校准、预测性维护与责任审计。

212. **时序—传动联合可行性核**：扩展 GAIT-LOOP-ROL 的 $\mathcal K_{viable}$ 为
$$
\mathcal K^{tt}_{viable}=\Big\{x:\ \exists\pi\ \text{使在最多 }f\text{ 个组件失效、任意允许时延/抖动/丢包与传动不确定下，}\ \forall t,\ x_t\in\mathcal J^{trans}_t,\ \text{只接受 Fresh 证据，且能在 }T_{stop}\le \mathrm{TTL}_{min}\text{ 内到达安全驻泊}\Big\}.
$$
规划、任务准入与恢复策略必须保持在 $\mathcal K^{tt}_{viable}$ 内；进入前界前触发 $G_{trans}/G_{bus}$ 或任务级求助，禁止以「通信/传动正常」假设进入不可恢复域。

213. **选项的时序—传动联合准入**：选项 $o$ 在时刻 $t$ 准入当且仅当
$$
\mathrm{Admit}_{tt}(o,t)=1\iff \exists\pi:\ \mathrm{Schedulable}(\pi,q^{bus}_t,C_o^{tt})\land\gamma_{tt}(t)\ge\gamma_{min}\land\forall \text{关键步}\in\mathcal J_o^{trans}\land\widehat{RUL}_t\ge T_o^{max}+\text{margin},
$$
其中可调度性含端到端时延/带宽/优先级/租约续期检查；未准入时任务规划器必须重选、降速/降载荷、等待链路恢复或请求维护/求助，而不是把不可行契约下发给底层。

214. **中间件与传动安全威胁模型**：假设网络与节点中最多 $f$ 个被攻陷/失效，攻击者可延迟/丢弃/乱序/重放/注入消息、伪造时钟或占用带宽；认证通道/签名密钥保护下的伪造概率可忽略；跨域隔离、能力令牌、单调计数、时钟可信检查与行为异常检测共同构成检测/遏制。定义安全属性：在最多 $f$ 个故障/恶意组件下，执行器不接受未认证/过期/越包络命令，且本地安全岛可在 $T_{stop}$ 内安全驻泊；对未覆盖的攻击面（如供应链/固件后门/密钥长期泄露）需额外硬件信任根与定期轮换。

215. **时序—传动联合评测协议与指标**：评测向量
$$
\mathcal M^{tt}=\big(\text{stale-act率},\text{deadline-miss率},\text{freshness覆盖率},\text{时延}p99/\text{抖动},\hat\tau\text{误差},\epsilon_\tau,\text{包络违约率},\text{迟滞/摩擦辨识误差},\text{磨损/疲劳/RUL误差},\text{任务成功/停滞/死锁率},\text{降级/求助率},\text{能耗/米}\big),
$$
按链路条件（理想/弱网/拥塞/分区/攻击）、传动工况（新件/高温/磨损/过载/冲击）、任务长度与步态模式分层；报告随 $\Delta_{max}$、丢包/重放率、温度、磨损、载荷与任务长度的 scaling 曲线，以及端到端审计可回放率与安全岛接管时间。

**下轮遗留**：
- 中间件端到端时延/新鲜度的可证明界：DDS/ROS 2 执行器、共享缓存、GPU/CPU 调度与非周期负载下，如何给出可组合的最坏/概率界而不至于过度保守？如何在不侵入式改造中间件的前提下做运行时验证？
- 谐波减速器迟滞/摩擦/柔性的可辨识性与可观测性：仅靠双编码器/电流/温度能否在低激励/高载荷/变温下给出可靠的力矩与迟滞置信界？无传感器传动故障诊断与柔轮剩余寿命估计的可证明性？
- 时延+柔性+接触的无源性/稳定性联合保证：基于能量的安全壳在时变延迟、丢包、量化与接触切换下如何保持无源/ISS？能否给出在线可计算的稳定裕度 $\gamma_{tt}$ 与可证明的 $T_{stop}$？
- 安全租约/本地安全岛的软硬件协同：如何用少数硬件原语/看门狗/冗余通道实现可认证的故障隔离，使主机/中间件被攻陷时仍能保证最后一道安全？成本、功耗与认证/形式化验证代价如何平衡？
- 共形/序贯监控在异步、乱序、删失与恶意污染观测下的有效性：延迟桶加权、注险上界与 e-process 组合是否能保持时间一致覆盖？如何防止攻击者通过「投毒校准/伪造正常样本」拉松阈值？
- 运行时重标定与调度/任务重规划的耦合：重标定需要安全激励（可能影响任务进度），如何联合优化激励价值、安全预算与任务活性？维护/替换部件后的跨会话标定迁移？
- 端到端审计的责任与隐私：日志加密/裁剪、跨厂商中间件互操作、功能安全/网络安全标准（ISO 10218/ISO/TS 15066、IEC 61508、ISO 21448、IEC 62443、ROS 2 SROS2/DDS Security）合规映射。

**本轮最大风险**：MID-HD-ROL 的安全同时依赖「可信安全总线与本地安全岛 + 谐波传动观测/共形置信界 + 时延—柔顺稳定裕度 + 联合契约与风险预算」的精细配合——若时延界、传动不确定半径或安全包络标定得过于保守，机器人会在弱网/低温升/新件本可正常运行的情况下频繁降额、拒动或驻停，任务成功率与效率被保守性拖垮；若为了流畅放松中间件时限/认证、租约 TTL、传动置信界或疲劳/温度降额，真实部署中的拥塞抖动、重放/伪造、迟滞摩擦耦合与磨损热退化又会在长程中相关叠加，造成力矩估计失真、柔顺振荡、柔轮过载/失效或执行过期/未认证命令，因此必须把「本地安全岛强制接管 + 租约到期即安全驻泊 + 传动包络硬投影 + 端到端可信证据链」作为不可协商的硬底线。
<!-- IDEA:END -->

# GAIT-LOOP-ROL: Gait-Aware, Long-Horizon, Option-Orchestrated Planning for Robust Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图 $\mathcal M^{sem}_t$）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}$、动态障碍图 $\mathcal B^{dyn}_t$、降级 $G_{SLAM}$）与 SPEECH-SHIELD-ROL-v2（$\gamma_{SINR}$、$\mathcal H_t$、$\Phi(h)$、$\mathcal C_t$、$r_{cert}$、$\gamma_{auth}$、$G_{ASR}$、$B_{danger}$、行为克隆 $\mathcal D_{BC}$、质量向量 $q_t$）的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $\varphi\in\mathrm{scTLTL}$ | 长程任务时序逻辑规约（谓词集合 $\Pi$） |
| $\mathcal A_\varphi=(Q,q_0,\Sigma,\delta,F)$ | 判定 $\varphi$ 的确定性自动机，接受状态集 $F$ |
| $q_t=\delta^*(q_0,\xi_{0:t})$ | 任务自动机当前状态 |
| $\pi_t\in[0,1]^K$ | 子目标进度向量 |
| $\Phi_{prog}(q)$ | 进度势函数，$F$ 上为 $0$；$\Delta_W\Phi_{prog}$ 为窗口进度 |
| $o=(I_o,\pi_o,\beta_o,C_o)$ | 选项/技能元组：启动条件、策略、终止条件、步态契约 |
| $C_o=(M_o^{allow},v_o^{max},m_o^{min},T_o^{max},E_o^{max},\Phi_o^{req})$ | 选项的步态/资源契约 |
| $\rho_{C_o}(t)$ | 契约违反残差（非负） |
| $\sigma=(o_1,\dots,o_L)$ | 候选选项序列（长程计划） |
| $\mathcal C^{plan}_t$ | 计划共形集（覆盖 $1-\delta_{plan}$） |
| $\hat f_{feas}(\sigma)$ | 计划可行性预测器输出 |
| $\vartheta_t\in[0,2\pi)^4$ | 四足相位向量 |
| $c_t\in\{0,1\}^4$ | 接触位（1=支撑，0=摆动） |
| $g_t=(\beta,T_{step},v_x,v_y,\omega_z,h_{com},h_{swing},L_{step},k_{raibert})$ | 步态参数 |
| $\mathcal G_{gait}=(M,E_{gait},\mathrm{Guard})$ | 步态模式图与切换守卫 |
| $A_{footh}(p)$ | 落脚点 afforded 分数 |
| $\mathcal F_t$ | 可行落脚点集合 |
| $m_{stab}$ | 捕获点/支撑多边形稳定裕度（含旋量锥余量） |
| $\mathcal C_{wrench}(\underline\mu)$ | 保守摩擦下的接触力旋量锥 |
| $q^{gait}_t$ | 步态质量向量（六维带共形区间） |
| $S_o$ | 选项契约满足指示 |
| $\mathcal H=(\mathcal A_\varphi\times\mathcal G_{gait},X,E_{trans},\mathrm{Inv})$ | 任务-步态乘积混合自动机 |
| $\mathcal S_{switch}(m,m')$ | 模式切换安全区 |
| $r_t,\varepsilon_{safe}$ | 每步风险预算与累计安全预算 |
| $E_t(\lambda)$ | e-process 证据过程；$\alpha_{seq}$ 为时序校准误报水平 |
| $\Gamma_{long}$ | 长程事件触发向量 |
| $\mathcal A_{rec}$ | 恢复动作集合 |
| $G_{gait},G_{task}$ | 步态级、任务级降级模式 |
| $\mathcal M^{epi}_t,\mathcal M^{sem}_t$ | 情节记忆、语义记忆 |
| $r_t^{res}=(e^{bat},e^{therm},e^{joint},m^{payload})$ | 资源与退化状态 |
| $\mathcal K_{viable}$ | 安全可行性核 |
| $\Theta_{m\to m'}$ | 模式切换允许相位窗口 |
| $D_{task},D_{gait},D_{ctrl}$ | 任务/步态/底层控制截止期 |
| $\mathcal D_{demo},\mathcal D_{terrain},\mathcal D_{mission}$ | 演示、地形/运动、任务规约数据集 |

### 0.2 算法步骤

**算法 1：GAIT-LOOP-ROL 离线训练**
```
输入：已训练 QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-ROL-v2 模型，
      任务规约集 D_mission，地形/运动数据集 D_terrain，演示集 D_demo，
      预训练视觉语言规划器 f_plan、视觉/地形编码器 f_vis，
      机器人运动学/动力学参数，校准集 D_cal
输出：π_task*，G_task*，π_gait*，落脚点可通行性模型，步态 MPC 参数，
      Φ_prog*，失败原因分类器，随时有效监控阈值，契约阈值 C*，
      计划共形阈值 q̂^{plan}_{1-δ_plan}，记忆模式，亚稳态可行性核代理

1. 任务编译与自动机构造：
   - 将 D_mission 中自然语言长程任务编译为 scTLTL 公式 φ 与 DFA A_φ；
   - 将谓词 Π 对齐到 SLAM-ROBUST 的开放词表语义图 M_sem 与几何谓词；
   - 定义/初始化进度势 Φ_prog（或由演示学习期望剩余宏步数）。

2. 选项图与步态契约构建：
   - 从演示与运动数据抽取候选技能选项 o=(I_o,π_o,β_o,C_o)；
   - 由步态稳定性/能量/速度/载荷条件标定契约 C_o 与切换守卫 Guard；
   - 构建 G_task 与模式图 G_gait，标注切换安全区 S_switch 与相位窗口 Θ。

3. 地形/落脚点/打滑建模与共形校准：
   - 用 SLAM-ROBUST 高程/实例/语义图训练 A_footh(p)、摩擦/坡度/可变形性估计器；
   - 在 D_cal 上做共形校准，得到 [μ̲,μ̄],[s̲,s̄] 与 OOD/漂移检测阈值；
   - 训练系统辨识/残差观测器用于在线漂移监测。

4. 步态规划器与底层策略训练：
   - 实现接触隐式步态 MPC（SRBD/质心动力学、接触时序、落脚点、旋量锥、
     三层碰撞势、摆动净空、能量与地形风险）；
   - 以 MPC/演示初始化相位条件残差策略 π_θ(a|s,ϑ,g,z)；
   - 用课程强化学习/MPC 引导训练，加入地形随机化、对抗打滑/载荷/热扰动；
   - 标定执行器安全壳投影与 G_gait 安全驻停策略，验证驻停可达 T_stop。

5. 进度势与失败分类器：
   - 在仿真/演示中拟合 Φ_prog(q_t) 与停滞检测阈值 (ε_prog,W)；
   - 训练失败原因分类器（地形不可行/契约违反/规划错误/资源不足/指令冲突）；
   - 定义 Γ_long 与恢复自动机 A_rec。

6. 随时有效监控校准：
   - 在 D_cal 上确定名义违例上界 p_0 与 e-process 权重 λ_t；
   - 序贯共形/置信序列校准，使 ∀t 覆盖误差 ≤ α_seq；
   - 分配层间风险预算 r_t 与安全预算 ε_safe，标定 α_seq、δ_plan、δ_gait。

7. 任务规划器与计划共形集：
   - 微调 f_plan 做受 DFA 状态约束的解码（只允许合法转移/可完成动作）；
   - 训练可行性预测器 f_feas 与计划非一致性分数 s^{plan}；
   - 在 D_cal 上取 q̂^{plan}_{1-δ_plan} 保证可行计划覆盖；
   - 行为克隆/偏好微调 + 计划验证器联合训练。

8. 联合微调与课程：
   - 课程：时域长度 L 由 1→L_max，地形难度/打滑/动态障碍逐步升级；
   - L_total = L_prev + λ_task L_task + λ_opt L_option + λ_gait L_gait
              + λ_mon L_monitor + λ_contract L_contract + λ_bc L_BC_demo；
   - 保留 QUASAR-ROL / SLAM-ROBUST / SPEECH-SHIELD 的全部安全损失与行为克隆锚定。

返回 dict(task_planner=π_task*, option_graph=G_task*, gait_policy=π_gait*,
          mpcc=gait_mpc*, affordance=A_footh*, progress=Φ_prog*,
          monitor=(λ_t,p_0,α_seq,ε_safe,r_t),
          contracts=C*, q_plan=q̂^{plan}_{1-δ_plan}, memory_schema=Mem,
          viable_kernel=K_proxy, gait_graph=G_gait*, tau=(τ_footh,m_min,v_max,...)).
```

**算法 2：GAIT-LOOP-ROL 在线执行（分层推理）**
```
输入：(o_t, PC_t, state, mission φ, prev_plan, prev_confirmed_cmd, θ_current)
慢回路（1–5Hz，任务规划）：
1. 更新语义图 M_sem、高程/可通行性图、动态障碍图与记忆 M_epi/M_sem；
2. 更新任务自动机 q_t ← δ(q_t, predicates_t)，计算 ρ_φ、Φ_prog、Δ_W Φ_prog；
   - 若 q_t ∈ F → mission_complete；
   - 若 Δ_W Φ_prog < ε_prog 持续 W 步 → Stag_t=1，标记重规划；
3. 若任务起始/自动机状态变化/Γ_long 触发重规划：
   - 受约束解码生成候选 σ，验证 DFA 合法性与契约；
   - 计算 C^{plan}_t 并选择 σ*（束搜索/rollout 评估进度势与资源）；
   - 更新 prev_plan 与当前选项 o*。

中回路（20–100Hz，步态规划）：
4. 由 SLAM-ROBUST 得高程/实例/动态障碍，计算 A_footh(p) 与 F_t；
5. 由模式图 G_gait 选择模式 m_t：
   - 守卫满足地形/载荷/任务契约/安全闸门；
   - 若需切换，检查 x_t ∈ S_switch(m_{t-1},m_t) 与相位 ϑ_t ∈ Θ；
     否则延迟切换或进入 recovery；
6. 求解接触隐式步态 MPC，得接触时序 c_{t:t+N}、落脚点 p、g_t、名义质心轨迹；
   - 若不可行 → Γ_long 触发 recover_gait/replan/help；
7. 计算 q^{gait}_t 并检查契约残差 ρ_{C_{o*}}(t) 与资源 r_t^{res}。

快回路（500–1000Hz，底层控制与安全）：
8. 相位条件策略 π_gait(a|s,ϑ,g,z) 跟踪 MPC/接触时序；
   - 经执行器安全壳投影到关节限位/力矩/接触约束；
   - 叠加三层碰撞势约束与动态障碍避让；
9. 更新接触状态 c_t、ϑ_t、x_t 与接触反馈/打滑观测。

监控与仲裁（≥1kHz 安全监控）：
10. 更新随时有效监控：e-process E_t(λ_t)、序贯共形区间、风险预算 r_t；
    - 计算 Γ_long = (MTL违例, Stag, MPC不可行, 资源不足, Γ_asr, Γ_slam, 预算风险)；
    - 若 E_t(λ_t) ≥ 1/α_seq 或 Gamma_long > 0 → 进入恢复/降级仲裁；
11. 统一降级格：G_gait ≻ G_ASR ≻ G_SLAM ≻ G_task ≻ G_4 ≻ G_2 ≻ Normal；
    - 多闸门同时触发时取最严动作集交集；
    - G_gait：安全驻停或保守爬行；G_task：暂停任务/重规划/求助；
12. 恢复动作（由 A_rec 选择）：
    - replan：从 C^{plan}_t 重新规划选项序列；
    - recover_gait：进入 recovery 模式重新建立稳定支撑再切换；
    - request_help：带失败原因/最后安全状态向用户求助；
    - return_home/abort：按资源与任务约束安全返航或终止；
13. 记录审计日志 (q_t,m_t,计划,步态,q^gait,Γ_long,降级,恢复)；
14. 若 q_t ∉ F 且 Γ_long = 0 → 继续执行，注入 q_cmd/q_gait 到 QUASAR-ROL q_t。
```


# 意图理解与多语言任务编译（承接 GAIT-LOOP-ROL 慢回路）

**意图理解与任务意图编译（慢回路，1–5Hz）**：
1. 语义图多语言更新：利用跨语言嵌入投影 $\mathcal M^{sem}_{t,l}$ 更新语义图，将用户口语指令转化为统一的 scTLTL 谓词集 $\Pi$；通过意图消歧函数 $I:\mathcal L 	o \Pi$ 消除语义歧义，输出意图嵌入 $e^{intent}_t$。
2. 多语言任务编译：对于语言 $l$ 的指令，使用语言投影矩阵 $P^{(l)}$ 将语言嵌入投影到共享谓词空间；编译为 scTLTL 公式 $arphi_l$ 并在 DFA $\mathcal A_{arphi_l}$ 上进行状态追踪；若 $arphi_l$ 与前轮语言不同，执行跨语言一致性检查，验证 $\Delta_{lang}$ 是否在可接受阈值内。
3. 实验跟踪记录：在实验跟踪记录 $\mathcal C^{exp}$ 中登记本次执行的变体编号、语言版本、意图理解置信度、实验方差预算分配情况；每个变体运行结束后，报告均值±95% CI 与 Wilcoxon 检验显著性，将模型快照与实验日志写入公共仓库。

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 任务编译（scTLTL→DFA） | $O(|\varphi|\cdot 2^{|\Pi|})$（实际受限谓词） | $O(|Q|)$ | 离线一次，在线查表 |
| 自动机状态更新 | $O(1)$ | $O(|Q|)$ | 每帧谓词评估 |
| 任务规划（MLLM + 束搜索） | $O(T_{plan}+B\cdot L\cdot|\mathcal O|)$ | $O(B\cdot L)$ | 1–5Hz，事件触发 |
| 计划共形集 | $O(|\mathcal C^{plan}|)$ | $O(L)$ | 只对候选集评分 |
| 进度势/停滞检测 | $O(1)$ | $O(W)$ | 滑动窗口 |
| 落脚点 afforded 评估 | $O(I_t\cdot K_p)$ | $O(N_{map})$ | 候选采样数可控，~5–20ms |
| 接触隐式步态 MPC | $O(N_g^3)$（放松 QP）/最坏 $O(2^{N_g})$（MIQP） | $O(N_g\cdot n_x)$ | 20–100Hz，热启动+固定接触模式库 |
| 步态模式选择/守卫 | $O(|E_{gait}|)$ | $O(1)$ | 查表+守卫判断 |
| 相位条件底层策略 | $O(1)$ | $O(|\theta|)$ | 500–1000Hz |
| 随时有效监控/e-process | $O(1)$ | $O(1)$ | 每帧更新，无历史回放 |
| 语义/情节记忆检索 | $O(\log|\mathcal M|)$（ANN 索引） | $O(|\mathcal M|)$ | TTL 清理 |
| 全链路 | $O(T_{plan}/f_{task}+T_{mpc}/f_{gait}+T_{ctrl}/f_{ctrl})$ | 同前 | 分层异步，慢回路不阻塞底层 |

### 0.4 正确性论证

**引理 22（契约组合可行性）**：设计划 $\sigma=(o_1,\dots,o_L)$，若每个选项 $o_i$ 在其执行区间 $[t_{i-1},t_i]$ 内满足 $S_{o_i}=1$，相邻选项在切换时刻的边界状态满足契约衔接（包含模式切换守卫 $x\notin\mathcal S_{switch}$ 或相位对齐），且初始状态属于 $\mathcal K_{viable}$，则组合混合轨迹在整个时域上满足稳定性、接触与碰撞约束；特别地，存在安全驻停可达策略在 $T_{stop}$ 内接管。

**证明**：对选项段数归纳。基始段由 $S_{o_1}=1$ 与初始可行性保证。归纳步：段内约束由 $S_{o_i}$ 保证；段间若保持同一模式，则边界连续且下一段契约从当前状态启动；若切换模式，由 $x\in\mathcal S_{switch}(m,m')$ 保证两种模式在重叠域内稳定可行且相位/接触事件对齐，从而新模式的初始条件满足其稳定域与接触约束，且切换不产生额外不稳定冲量。可行性核封闭性保证即使后续失败也可在 $T_{stop}$ 内驻停。∎

**引理 23（随时有效长程监控）**：若 e-process $E_t(\lambda)$ 在每个监控步满足条件期望非增（在无违例/校准正确假设下 $E[E_t\mid E_{t-1}]\le E_{t-1}$），则对任意停时 $\tau$ 有
$$
\Pr[\exists t\ge0:E_t\ge1/\alpha_{seq}]\le\alpha_{seq},
$$
从而对无界任务时域一致控制误报/漏报；在序贯共形版本下，覆盖率对任意 $T$ 均 $\ge1-\alpha_{seq}$，无需按 $H$ 次 union bound 稀释。

**证明**：由 Ville 不等式/可选停时定理直接得 $E_t$ 的极大不等式的上界，该界与任务长度 $H$ 无关；序贯共形由 e-process 构造的置信序列取逆分位数即得时间一致覆盖。∎

**引理 24（进度势与活性/无静默死锁）**：设 $\Phi_{prog}$ 为 proper 势函数（$q\notin F$ 时存在可行动作使其下降，且零集仅在 $F$），停滞检测阈值 $\epsilon_{prog},W$ 在可实现进度步上不会误触发，且每次重规划至多进行 $N_{replan}$ 次或触发求助。则在公平执行与可行性核不变式下，若存在可行计划，系统要么在 $H_{max}$ 内到达 $F$，要么在 $T_{help}$ 内进入 $\mathrm{Help}$ 状态；不存在既未完成任务也不求助的静默死锁。

**证明**：若持续有可行进度，则 proper 势函数在有限窗口内产生 $\Delta_W\Phi_{prog}\ge\epsilon_{prog}$，不会触发停滞；若无法推进，则停滞检测在 $W$ 步内触发重规划，重规划受限于有限候选与 $N_{replan}$；若重规划仍失败或资源/契约不允许，则由恢复自动机进入求助/驻停，故静默死锁被排除。∎

**定理 7（GAIT-LOOP-ROL 长程安全-活性联合界）**：若（i）步态 MPC/策略满足契约与乘积极限约束，（ii）随时有效监控校准有效，（iii）计划共形集覆盖真实可行计划概率 $\ge1-\delta_{plan}$，（iv）步态/地形模型失配概率 $\le\delta_{gait}$，（v）恢复策略在 $\mathcal K_{viable}$ 内且求助触发正确，则
$$
\Pr[\text{unsafe}\lor\text{deadlock}]
\le \underbrace{\varepsilon_{safe}}_{\text{风险预算}}
+\underbrace{\alpha_{seq}}_{\text{长程监控}}
+\underbrace{\delta_{plan}}_{\text{计划覆盖}}
+\underbrace{\delta_{gait}}_{\text{地形/步态模型}}
+\underbrace{\epsilon_{contract}}_{\text{契约执行残差}}
+\underbrace{\epsilon_{rec}}_{\text{恢复/求助失效}} .
$$
其中 unsafe 指碰撞、摔倒或危险指令误执行，deadlock 指长程任务既不完成也不在 $T_{help}$ 内求助。

**证明**：由引理 22 契约组合、引理 23 随时有效监控、引理 24 活性/求助，结合安全壳/安全驻停的硬兜底，任何 unsafe 或 deadlock 事件必须至少击穿上述某一层；对依赖相关误差采用保守共享因子/最坏相关界估计（不使用独立乘积），对所有失效事件取 union bound 即得上界。∎

### 0.5 算法设计细节

**任务-步态契约示例**：

| 选项 | 允许步态 | $v_{max}$ | $m_{min}$ | 资源/时长 | 关键谓词/约束 |
|---|---|---|---|---|---|
| 平地小跑巡航 | trot/walk | 1.0 m/s | 0.04 m | $E\le E_{cruise}$ | 无动态障碍冲突 |
| 楼梯上行 | stairs$^{up}$ | 0.4 m/s | 0.06 m | 逐级能量预算 | 落脚点 $\in\mathcal F_t$、净空 $\ge$ 踏步高 |
| 湿滑地面搬运 | walk（长双支撑） | 0.3 m/s | 0.07 m | 低加速度 | $\underline\mu\ge\mu_{wet}$、载荷稳定 |
| 窄桥/碎石 | walk/crawl | 0.2 m/s | 0.08 m | 高注意力 | 落脚带宽 $\ge w_{min}$、无侧向扰动 |
| 搜索/巡检 | walk 或 stand | 0.6 m/s | 0.05 m | 预留返航电量 | 信息增益、语义图覆盖 |
| 交付后返航 | trot/walk | 1.0 m/s | 0.04 m | $e^{bat}\ge e_{res}$ | 已交付、路径可达 |

**接触感知步态 MPC**：
- 模型：单刚体/质心动力学 $x_{k+1}=f_g(x_k,u_k,c_k)$（位置、速度、姿态、角速度、质心高度/负载），或更高保真度质心-接触模型；接触时序 $c_k$ 为预定义步态模式库 + 可调相位/步长，必要时对小规模 MIQP 做接触补全。
- 约束：摩擦锥 $|f_t|\le\underline\mu f_n$、接触力旋量锥 $\mathcal C_{wrench}(\underline\mu)$、支撑多边形/捕获点稳定裕度 $m_{stab}\ge m_{min}$、摆动腿净空 $z\ge h_{swing}$、落脚点 $p\in\mathcal F_t$、三层碰撞势 $\Phi\le0$。
- 目标：跟踪任务参考（由任务计划/选项给定），控制/能量代价，地形风险 $R_{terrain}$（坡度/粗糙/不确定/动态障碍），稳定裕度软惩罚；对未来风险加权（长程视野）。
- 求解：热启动 QP/MPC；固定步态模式库 + 局部接触调整；若 QP 不可行则触发 $G_{gait}$/recovery，不允许放宽容积。

**步态模式切换安全**：
- 只允许在双支撑/指定相位窗口 $\Theta_{m\to m'}$ 切换，禁止摆动中切换；
- 切换前检查 $x_t\in\mathcal S_{switch}(m,m')$：两种模式在重叠状态均存在可行接触时序与 $m_{stab}\ge m_{sw}$；
- 滞回驻留 $K_{sw}$ 步防抖；切换失败回退当前模式或 recovery；
- 切换过程用短时混合轨迹/柔顺控制过渡，避免关节力矩阶跃。

**随时有效监控与风险预算**：
- 每步监测违例指示 $X_t$（碰撞势越界、稳定裕度违约、契约违约、滑移超阈等）；
- e-process $E_t(\lambda)=\prod_{s\le t}(1+\lambda_s(X_s-p_0))$，用 Ville 不等式控制任意时域误报；突发扰动时自适应 λ；
- 序贯共形用于地形/打滑/进度预测的区间覆盖，保证时间一致；
- 风险预算按「安全关键步 > 任务进度步」分配 $r_t$，剩余预算在重规划时重新分配但不提高总安全预算；累计违约/证据越界即触发恢复。

**进度势、记忆与主动感知**：
- $\Phi_{prog}(q)$ 可定义为自动机到接受集的最短加权距离或学习的期望剩余宏步数；在演示中拟合，在仿真中校验单调/proper；
- 停滞检测使用滑动窗口 $\Delta_W\Phi_{prog}<\epsilon_{prog}$ 且 $q\notin F$，并排除正常等待（如门开、人通过）导致的合法停滞（用等待谓词/超时区分）；
- 情节记忆记录失败选项、原因、位置、时间；语义记忆维护对象位置信念；检索用于重规划与主动视角选择；
- 搜索任务用信息增益/代价比选择下一视角或房间，避免盲目遍历耗尽电量。

**分层训练与域随机化**：
- 高层：MLLM 受限解码 + 计划验证器 + 行为克隆/偏好优化，训练目标含任务成功、$\rho_\varphi$、可行性；
- 中层：option-critic/分层 RL，进度塑形 $\Delta\Phi_{prog}$，契约违反惩罚，终止学习；
- 底层：相位条件残差策略，MPC/演示引导 + RL 微调，课程升级地形/打滑/载荷/热；动作投影到执行器安全壳；
- 对抗课程：随机化地形参数（坡度、摩擦、粗糙度、可变形性）、载荷、传感器噪声、动态障碍；对 $\mathcal D_{demo}$ 做行为克隆锚定防遗忘。

**统一降级格与恢复**：
- 优先级 $G_{gait}\succ G_{ASR}\succ G_{SLAM}\succ G_{task}\succ G_4\succ G_2\succ\mathrm{Normal}$；
- 多触发取动作集交集；$G_{gait}$ 强制安全驻停/保守爬行并禁止新落脚点；$G_{task}$ 暂停任务进度、触发重规划/求助；
- 恢复需连续 $K_{good}$ 帧满足契约、稳定裕度、监控证据与资源条件；恢复失败升级求助/驻停。

### 0.6 联合损失

$$
\begin{aligned}
\mathcal L_{GAIT\text{-}LOOP} = &\ \mathcal L_{prev}
+\lambda_{task}\mathcal L_{task}
+\lambda_{opt}\mathcal L_{option}
+\lambda_{gait}\mathcal L_{gait}\\
&+\lambda_{mon}\mathcal L_{monitor}
+\lambda_{contract}\mathcal L_{contract}
+\lambda_{bc}\mathcal L_{BC\_demo}.
\end{aligned}
$$
- $\mathcal L_{prev}=\mathcal L_{QUASAR\text{-}ROL}+\mathcal L_{SLAM\text{-}ROBUST}+\mathcal L_{SPEECH\text{-}SHIELD\text{-}v2}$（保留所有既有安全损失与对抗课程损失）；
- $\mathcal L_{task}=-\mathbb E[\log p_\theta(\sigma^*\mid\varphi,\mathcal M^{sem})]+\lambda_{\varphi}\max(0,-\rho_\varphi(\sigma^*))+\lambda_{dfa}\mathcal L_{DFA\text{-}consistency}$：任务规划负对数似然 + 时序鲁棒度约束 + 受约束解码一致性；
- $\mathcal L_{option}=\mathcal L_{option\text{-}critic}+\lambda_{prog}\mathbb E[-\Delta\Phi_{prog}]+\lambda_{term}\mathcal L_{termination}+\lambda_{contract}\mathbb E[\rho_{C_o}(t)]$；
- $\mathcal L_{gait}=\mathcal L_{RL\text{-}gait}+\lambda_{mpc}\mathcal L_{imitate\text{-}MPC}+\lambda_{stab}\mathbb E[\max(0,m_{min}-m_{stab})]+\lambda_{slip}\mathcal L_{slip}+\lambda_{energy}\mathbb E[E]$（含对抗地形/打滑课程）；
- $\mathcal L_{monitor}=\mathcal L_{calibration\text{-}seq}+\lambda_{fail}\mathrm{BCE}(\text{failure cause})+\lambda_{budget}\max(0,\sum_t r_t-\varepsilon_{safe})$；
- $\mathcal L_{contract}=\mathbb E[\max(0,\rho_{C_o}(t)-\eta)^2]+\lambda_{switch}\mathbf 1[\text{illegal switch}]$；
- $\mathcal L_{BC\_demo}=\mathbb E_{(x,\sigma^*)\sim\mathcal D_{demo}}[\ell(\pi_\theta(x),\sigma^*)]+\lambda_{KL}D_{KL}(\pi_\theta(\cdot|x)\|\pi_{\theta_0}(\cdot|x))$；
- 训练课程：时域长度 $L$、地形难度、干扰/打滑强度按阶段上升；对抗 min-max 项可写为 $\lambda_{adv}\mathbb E_{\xi\sim\Xi}\max_{\|\delta\|\le\rho}\mathcal L_{task/gait}(x+\delta;\xi)$。

### 0.7 系统架构

```
┌──────────────────────────────────────────────────────────────────────────┐
│ 长程任务 φ (scTLTL) ─→ [任务自动机 A_φ] ─→ 时序监控 MTL / ρ_φ / 进度势  │
│                              │                                           │
│                              ↓ (慢回路 1–5Hz)                             │
│                    [双速率 MLLM 任务规划器 π_task]                        │
│                      │ 受约束解码 + 契约验证 + C^plan                    │
│                      ↓                                                   │
│               [选项图 G_task + 契约 C_o] ──→ [情节/语义记忆 M_epi/M_sem]  │
│                      │                                      ↑            │
│                      ↓ (中回路 20–100Hz)                     │            │
│   [地形/语义图 M_sem] ─→ [落脚点 afforded F_t + 共形摩擦下界]             │
│                      │                                           │        │
│                      ↓                                           │        │
│              [步态模式图 G_gait + 切换守卫 S_switch]              │        │
│                      │                                           │        │
│                      ↓                                           │        │
│         [接触隐式步态 MPC: 接触时序/落脚点/g_t/质心]              │        │
│                      │ 不可行 → Γ_long → recover_gait/replan     │        │
│                      ↓                                           │        │
│        [相位条件残差策略 π_gait] ─→ [执行器安全壳] ─→ 执行器       │        │
│                      │                    ↑                      │        │
│                      ↓                    │                      │        │
│    [SLAM-ROBUST 三层碰撞势/动态障碍] ──→ [安全投影]               │        │
│                                                                  │        │
│ 监控总线 (≥1kHz):                                                │        │
│  e-process E_t / 序贯共形 / 风险预算 / 停滞检测 / 契约残差        │        │
│       │                                                          │        │
│       ↓ 统一降级格 G_gait ≻ G_ASR ≻ G_SLAM ≻ G_task ≻ G4 ≻ G2   │        │
│  [恢复自动机 A_rec: replan / recover_gait / help / return]       │        │
│       │                                                          │        │
│       ↓                                                          │        │
│  [审计日志 + 记忆更新 + 共形重校准/漂移检测] ←───────────────────┘        │
└──────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def gait_loop_rol_offline_training(prev_models, mission_specs, terrain_data,
                                   demos, calib_sets, robot_model,
                                   planner_backbone, vision_encoder,
                                   L_max=12, epochs=100):
    slmodel = prev_models  # QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-v2

    # 1. 任务编译：scTLTL -> DFA，谓词对齐语义图
    automata = {m: compile_scTLTL_to_dfa(m.formula) for m in mission_specs}
    predicates = align_predicates_to_semantic_graph(mission_specs, vision_encoder)

    # 2. 选项图与契约
    options = extract_options(demos, terrain_data, robot_model)
    for o in options:
        o.contract = calibrate_gait_contract(o, demos, robot_model)
    gait_graph = build_gait_mode_graph(robot_model, terrain_data)
    switch_regions = compute_safe_switch_regions(gait_graph)

    # 3. 地形/落脚点/打滑模型 + 共形校准
    affordance = train_foothold_affordance(terrain_data, vision_encoder)
    slip_model, friction_model = train_terrain_estimators(terrain_data)
    conformal_bounds = conformal_calibrate(slip_model, friction_model, calib_sets['terrain'])
    drift_detector = train_residual_change_point_detector(terrain_data)

    # 4. 步态 MPC 参数 + 底层相位策略
    mpc = build_contact_implicit_mpc(robot_model, affordance, conformal_bounds)
    gait_policy = init_phase_policy_from_mpc_and_demos(mpc, demos)
    for stage in curriculum_stages(L_max, terrain_data):
        for batch in stage:
            # 地形随机化 + 对抗打滑/载荷/热扰动
            terrain = sample_terrain(batch, stage.difficulty)
            slip_adv = adversarial_slip(gait_policy, terrain, eps=stage.slip_ratio)
            loss_gait = rl_gait_loss(gait_policy, terrain, slip_adv) \
                        + imit_mpc_loss(gait_policy, mpc, terrain) \
                        + stability_penalty(gait_policy, robot_model) \
                        + slip_loss(gait_policy, slip_model, terrain) \
                        + energy_penalty(gait_policy, robot_model)
            update(gait_policy, loss_gait)
    safety_shell = build_actuator_safety_shell(robot_model, gait_policy)
    viable_proxy = compute_viable_kernel_proxy(robot_model, gait_graph)
    safe_stop_policy = train_safe_stop_policy(robot_model, viable_proxy)

    # 5. 进度势与失败分类器
    progress = fit_progress_potential(demos, automata, terrain_data)
    failure_clf = train_failure_cause_classifier(demos, terrain_data)
    stagnation_thresholds = calibrate_stagnation(progress, calib_sets['mission'])

    # 6. 随时有效监控校准
    eproc_params = calibrate_e_process(calib_sets['monitor'])
    alpha_seq = conformal_sequential_level(calib_sets['monitor'])
    risk_budget = allocate_risk_budget(eproc_params, alpha_seq, calib_sets['monitor'])

    # 7. 任务规划器 + 计划共形集
    task_planner = finetune_task_planner(planner_backbone, demos, automata)
    feasibility_head = train_feasibility_predictor(demos, terrain_data)
    q_plan = calibrate_plan_conformal(task_planner, feasibility_head, calib_sets['plan'])

    # 8. 联合微调（课程时域 + 保留旧安全损失）
    for epoch in range(epochs):
        for batch in joint_curriculum(L_max):
            loss = slmodel.loss(batch) \
                   + lam_task * task_loss(task_planner, batch, automata) \
                   + lam_opt * option_critic_loss(options, progress, batch) \
                   + lam_gait * gait_loss(gait_policy, mpc, batch) \
                   + lam_mon * monitor_loss(progress, failure_clf, eproc_params, batch) \
                   + lam_contract * contract_loss(options, batch) \
                   + lam_bc * bc_demo_loss(task_planner, demos, theta_anchor)
            loss.backward(); opt.step()

    return dict(task_planner=task_planner, option_graph=options,
                gait_policy=gait_policy, mpc=mpc, affordance=affordance,
                progress=progress, failure_clf=failure_clf,
                monitor=(eproc_params, alpha_seq, risk_budget, stagnation_thresholds),
                contracts=[o.contract for o in options], q_plan=q_plan,
                gait_graph=gait_graph, switch_regions=switch_regions,
                safety_shell=safety_shell, viable_kernel=viable_proxy,
                safe_stop=safe_stop_policy, drift_detector=drift_detector)
```

### 0.9 在线执行伪代码

```python
def gait_loop_rol_online_step(obs, pc, state, mission, prev_plan, prev_cmd):
    # ---------- 慢回路：语义/任务监控与规划（1–5Hz） ----------
    state.M_sem = update_semantic_map(obs, state.M_sem)
    state.terrain = update_terrain_map(pc, state.terrain)
    state.epi_memory = update_episodic_memory(state.epi_memory, obs, state)

    q_t = state.dfa.step(evaluate_predicates(state.M_sem, state.terrain))
    robust = tl_robustness(mission.phi, state.trace)
    progress = state.progress(q_t)
    state.progress_window.append(progress)
    progress_delta = window_delta(state.progress_window, W=state.W)
    stagnated = (q_t not in state.dfa.F) and (progress_delta < state.eps_prog)

    if q_t in state.dfa.F:
        return mission_complete(state)

    replan_needed = (prev_plan is None) or stagnated or state.replan_requested
    if replan_needed and state.planner_deadline_ok():
        candidates = constrained_decode(state.task_planner, mission.phi, q_t,
                                        state.M_sem, state.dfa, B=state.B)
        valid = [s for s in candidates if verify_contracts_and_dfa(s, state)]
        C_plan = conformal_plan_set(valid, state.feasibility_head,
                                    state.q_plan, state.delta_plan)
        if len(C_plan) == 0:
            state.request_recovery('replan_failed')
        else:
            prev_plan = select_plan_by_rollout(C_plan, state.progress,
                                               state.resource_est)
            state.option = prev_plan[0]
    else:
        state.option = next_option_if_terminated(prev_plan, state)

    # ---------- 中回路：步态模式与 MPC（20–100Hz） ----------
    footholds = sample_footholds(state.terrain, affordance=state.affordance)
    F_t = {p for p in footholds if A_footh(p) >= state.tau_footh(p)}
    state.q_gait, conformal_intervals = gait_quality(state, F_t, state.slip_model,
                                                     state.friction_model)

    mode = select_gait_mode(state.gait_graph, state.option, F_t,
                            state.q_gait, state.contracts, state.gates)
    if mode != state.mode:
        if in_switch_region(state.x, state.mode, mode, state.switch_regions) \
           and phase_in_window(state.phase, state.mode, mode, state.gait_graph):
            state.mode = mode
            state.switch_hysteresis = state.K_sw
        else:
            mode = state.mode  # 延迟切换，保持当前安全模式

    mpc_sol = solve_contact_implicit_mpc(state.x, F_t, state.mode,
                                         state.option, state.q_gait,
                                         state.collision_potentials)
    if mpc_sol is None or not mpc_sol.feasible:
        state.request_recovery('gait_infeasible')
        return execute_safe_stance(state)

    contract_res = contract_residual(state.option.contract, state.q_gait,
                                     state.x, state.resource)
    if contract_res > 0:
        state.request_recovery('contract_violation')

    # ---------- 快回路：相位条件策略与安全壳（500–1000Hz） ----------
    z = encode_task_condition(state.option, state.M_sem, state.q_gait)
    action = state.gait_policy(state.x, state.phase, mpc_sol.gait_params, z)
    action = state.safety_shell.project(action, state.x, state.phase,
                                        state.collision_potentials,
                                        state.dynamic_obstacles)
    state.x_next = step_robot(action, state.x)
    state.phase = advance_phase(state.phase, mpc_sol.gait_params)

    # ---------- 监控与仲裁（≥1kHz） ----------
    X_t = violation_indicator(state, contract_res, mpc_sol)
    state.eprocess.update(X_t)
    seq_coverage_ok = state.seq_conformal.update(state.terrain, state.q_gait)
    state.risk_budget.consume(state.r_t)
    delta_phi = progress_delta
    Gamma_long = {
        'tl_violation': robust < 0,
        'stagnation': stagnated,
        'gait_infeasible': mpc_sol is None or not mpc_sol.feasible,
        'low_resource': state.resource.below_reserve(),
        'asr': state.gate_asr,
        'slam': state.gate_slam,
        'risk_budget': state.eprocess.value >= 1.0 / state.alpha_seq,
    }
    if any(Gamma_long.values()):
        recovery = state.recovery_automaton.select(Gamma_long, state.failure_clf,
                                                   state.epi_memory)
        return handle_recovery(recovery, state, prev_plan, prev_cmd)

    state.log.append(record_step(q_t, state.mode, prev_plan, mpc_sol,
                                 state.q_gait, Gamma_long))
    state.q_t = merge_quality(state.q_t, state.q_cmd, state.q_gait)
    return execute_action(action, state)
```

### 0.10 实验设计

**长程任务基准**：

| 任务 | 说明 | 长程结构 | 关键挑战 |
|---|---|---|---|
| L1 多房间巡检并返回 | 依次检查 3–5 个房间目标点并回到起点 | 多子目标 + 归位 | 进度/记忆/路径重规划 |
| L2 跨楼层搬运/交付 | 携带物品经楼梯/电梯送达并返回 | 长时域 + 载荷 | 步态契约、上下楼切换、能量 |
| L3 搜索目标并报告 | 在未知/杂乱环境中找指定物体/人，确认后返回 | 搜索 + 语义落地 | 主动感知/信息增益/开放词表 |
| L4 复杂地形保持稳定 | 斜坡/碎石/湿滑/窄桥/动态行人 | 连续步态适应 | 接触安全、打滑、模式切换 |
| L5 长时巡逻与中断重规划 | 执行中收到新语音指令/路径被堵/低电量 | 长时间在线重规划 | 指令认证、长程监控、活性 |

**地形与步态模式矩阵**：

| 工况 | 地形/扰动 | 主要步态 | 注入方式 |
|---|---|---|---|
| Flat | 平地 | walk/trot | — |
| Slope | 5°–20° 坡 | walk/stairs | 高程随机化 |
| Stairs | 踏步 15–25cm | stairs$^{up/down}$ | 楼梯资产/实测 |
| Uneven | 碎石/不平 | walk/recovery | 高度噪声+障碍 |
| Deformable | 沙/草/软地 | walk | 接触模型参数随机 |
| Slippery | 湿滑低摩擦 | walk（长双支撑） | $\mu$ 降低 + 打滑扰动 |
| Payload | 载荷变化 | 保守步态 | 质量/惯量变化 |
| Adversarial | 打滑/地形扰动 | 任意 | 最坏扰动/域漂移 |

**对比变体（新增 5 组）**：

| 变体 | 时序任务 | 选项契约 | 步态规划 | 随时监控/恢复 | 预期 |
|---|---|---|---|---|---|
| B0 | 否 | 否 | 固定速度跟踪 | 否 | 现有 QUASAR-ROL+SLAM-ROBUST+SPEECH-SHIELD 基线 |
| B1 | 是 | 否 | 固定速度跟踪 | 否 | 长程任务结构提升，但物理不可行/步态失稳 |
| B2 | 否 | 部分 | 接触 MPC | 否 | 步态更稳但任务进度/死锁无解 |
| B3 | 是 | 是 | 接触 MPC | 否 | 契约减少失配，但无长程监控/恢复 |
| B4 | 是 | 是 | 接触 MPC | 是 | 接近完整，但无记忆/主动感知 |
| B5 (GAIT-LOOP-ROL) | 全 | 全 | 全 | 全 + 记忆/资源 | 综合最优：成功率、安全、恢复、能耗折中最佳 |


| B6 | 是 | 是 | 是 | 是 + 意图理解 | 在 B5 基础上加入意图理解模块，测试意图消歧是否能将模糊指令转化为精确任务，预期降低 15-30% 重规划次数并提升在模糊指令下的任务成功率 |

| B7 | 是 | 是 | 是 | 是 + 多语言支持 | 在 B5 基础上加入多语言任务编译，测试跨语言泛化能力。预期在英中日互译场景下，任务成功率不下降超过 20%，且指令理解的语义偏差控制在 $\Delta_{lang}$ 阈值内 |

| B8 | 是 | 是 | 是 | 是 + 对比实验框架 | 在 B5 基础上 formalize 对比实验体系，引入 $\mathcal C^{exp}$ 与统计显著性检验。预期能系统检测到 20% 以上的性能退化源头，并指导针对性的组件优化 |


同时与外部基线比较：标准分层 RL 速度跟踪 + VLA 端到端、LTL-MDP/TAMP 规划 + 固定步态。

**评估指标**：
1. 任务成功率与 scTLTL 满足率（按 $L$、地形、载荷分层）；
2. 时序鲁棒度 $\rho_\varphi$、进度势曲线与停滞率；
3. 安全：每 100m 倒地率、碰撞率、危险指令误执行率、$G_{gait}/G_{task}$ 触发率与安全驻停成功率；
4. 步态：稳定裕度分布、打滑事件率、模式切换成功率/切换延迟、落脚点失败率、能耗/米、关节热/负载峰值；
5. 长程监控：误报率、漏报率、随时有效覆盖率、重规划次数/成功率、求助率、静默死锁率、恢复时间；
6. 资源：完成时间、剩余电量、热余量、任务时延分布、截止期违约率；
7. 消融：移除契约/随时监控/记忆/主动感知/对抗课程各自的贡献；
8. 真机迁移与鲁棒性：不同地面/载荷/动态人/语音中断。

**实验协议**：
- 仿真：Isaac Lab / Isaac Gym 物理接触与地形随机化，pyroomacoustics 同步语音干扰；长程任务每 episode 5–20 个子目标；
- 真机：Spot / Unitree（四足）+ 机载麦克风/相机；办公/楼梯/室外混合地面；
- 统计：10 随机种子 × 50 episodes，95% CI，Wilcoxon 检验；报告成功率/安全/时间/能耗 vs 时域长度 $L$ 的 scaling 曲线；
- 对抗/漂移测试：摩擦/地形参数分布外、动态障碍注入、语音指令中途切换、低电量/热约束；
- 跨任务组合泛化：未见子目标组合与未见房间布局。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 契约过严/死锁 | 步态契约与安全阈值过紧，导致可行任务被拒绝或长期停滞 | 用校准集分层标定契约；区分「安全关键」与「普通」选项；提供分级保守/恢复爬行；监控停滞自动重规划 | 极端非结构环境下仍可能过度保守、求助率偏高 |
| 步态 MPC 机载实时性 | MIQP/接触隐式优化在最坏情况下超时，导致用过期步态 | 固定模式库+QP 热启动+固定时域；边缘案例降级到安全驻停；计算 watchdog+最后有效轨迹 | 高速动态/复杂地形下可能出现保守减速 |
| 进度势设计不当 | 学到的 $\Phi_{prog}$ 非 proper，产生虚假停滞或漏检真停滞 | 形式化自动机距离作先验、演示/仿真校验、滑动窗口+等待谓词区分合法等待 | 未知任务类型可能误判停滞 |
| 随时校准非平稳/相关 | 地形/摩擦漂移与时间相关使校准置信序列失效或过保守 | 变点检测触发重校准；保守共享因子界；漂移期收紧阈值/缩短重规划 | 强对抗/持续漂移下安全预算仍可能被击穿 |
| 地形与摩擦 sim-to-real | 可变形地面/真实摩擦/接触刚度与仿真差异大，落脚点估计偏乐观 | 共形下界只用于规划；域随机化+在线系统辨识；真实地形数据校准 | 未建模地面材质仍有滑倒/陷落风险 |
| 模式切换失稳 | 单支撑/摆动中切换或重叠域不足导致切换瞬间失稳 | 强制双支撑/相位窗口切换、$S_{switch}$ 检查、滞回与柔顺过渡、禁止摆动切换 | 接近稳定边界的突发扰动仍可能触发 recover |
| 任务规划幻觉/组合泛化 | MLLM 长程计划看似合理但逻辑不可满足或遗漏资源约束 | 受 DFA 约束解码+验证器+共形计划集+rollout 可行性检查 | 开放词表/新任务组合仍需人工兜底 |
| 安全-效率权衡 | 安全壳/驻停/慢速步态拉长时间、降低任务完成率与效率 | 分层/按需降级；只在风险证据超阈时收紧；任务层重新分配预算而非全局卡死 | 真实部署中安全裕度与效率难以两全 |


| 意图理解误判 | 意图消歧模型误判用户真实意图，导致任务规约偏离用户预期，产生虚假目标或遗漏关键子目标 | 引入意图边界标记、多轮上下文确认、意图置信度阈值；若置信度低则请求用户复述或确认 | 任务成功率被保守性拖垮，或在特定文化/方言下因意图偏差导致安全退化 |

| 对比实验缺陷漏检 | 实验方差不足或变量控制不当，未能检测到关键组件缺陷，导致发布时出现不可预测的性能/安全退化 | 引入 $\mathcal C^{exp}$ 与 Wilcoxon 显著性检验、固定方差预算与预注册实验方案；关键路径上进行消融消除实验 | 发布时出现未发现的致命缺陷，回退需要大规模重构 |

| 多语言投影语义缺口 | 跨语言嵌入投影存在语义缺口，导致不同语言的任务在相同谓词空间下表现不一致，甚至引入安全漏洞 | 通过共形校准验证跨语言一致性、设定 $\Delta_{lang}$ 阈值、对低资源语言进行专门校准；对高风险任务保留人工兜底 | 跨语言泛化时性能骤降或安全退化，尤其在低资源语言或方言下 |


**当前方案最大风险**：长程任务的成败取决于「任务自动机与契约的松紧 + 步态 MPC/切换守卫的保守程度 + 随时有效监控的校准」三者的联合平衡，在此基础上需叠加「意图理解的边界精确度、对比实验的统计显著性、多语言投影的语义一致性」三者的协同效应——契约或步态约束过严会在非结构地形中造成频繁停滞/重规划/求助，使任务完成率与效率不可用；而为了流畅放松接触/切换约束或监控阈值，又会在长程相关误差与分布漂移累积下导致摔倒、静默死锁或安全预算失效；若意图理解模型误判用户意图，可能导致任务规约偏离用户真实意图；若对比实验设计不当，可能无法检测到关键缺陷；若多语言投影存在语义缺口，可能在跨语言泛化时出现性能骤降或安全退化。因此必须始终以**可行性核内安全驻停可达性 + 步态切换安全守卫 + 随时有效风险预算 + 意图理解边界 + 实验方差可控 + 跨语言一致性**作为不可协商的硬底线。<!-- ARTIFACT:END -->
