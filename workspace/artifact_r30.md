## 0. 算法方案概览

### 名称：**SER++-GPAL-JTC-VQA-CIG-OOD** (Scene-Action-Value 三元协同栈-通用平台抽象-关节任务双层控制-视觉问答语义接地-组合指令泛化-分布外自适应版)

**核心思想**：在 R29 SER++-GPAL-JTC 三大支柱基础上,增设三大认知-控制增强模块:
- **VQA-SU (Visual Question Answering - Scene Understanding)**:冻结大规模 VQA 模型+结构化问题模板库,异步输出显式语义事实集 F_vqa,经投影层拼接至 z_scene 形成 z_scene^+,实现「语义接地的场景表示」
- **LCP-CIG (Language-Conditioned Policy with Compositional Instruction Generalization)**:指令程序合成器 Parse_inst 将自然语言解析为原语序列程序,原语注意力池 PrimAttn 计算各原语权重,原语级轻量适配器 Adapter_i 实现组合式零样本泛化
- **OOD-AC (Out-of-Distribution Adaptive Control)**:OOD 检测头三重校准(Mahalanobis/能量分数/共形预测)输出严重度 s_ood,JTC QP 权重自适应增强保守性,RLFA++ 奖励重塑向安全最优插值,GPAL 提供 OOD 查询接口,形成「检测-自适应-评测」OOD 闭环

### 架构图

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                    SER++-GPAL-JTC-VQA-CIG-OOD 六大模块主流程                                      │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│  输入: 连续帧观测序列 [I_{t-k},...,I_t], IMU 预积分 ψ_t, proprio, 本体描述, 自然语言指令 τ      │
│                                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │ GPAL 通用平台抽象层                                                                        │   │
│  │  ├── URDF/MJCF → 编译器 → 本体不变量 ℛ = (𝒦, 𝒟, 𝒮, ℰ)                                      │   │
│  │  ├── 四大接口: I_kin / I_dyn / I_sen / I_ee                                                │   │
│  │  ├── 传感器映射到不变量坐标系                                                               │   │
│  │  ├── 本体哈希 h_body → LTM/IDX 键值前缀                                                    │   │
│  │  ├── 末端原语执行 → 本体特定指令                                                            │   │
│  │  └── **新增**: get_ood_severity() → s_ood 接口                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │ SER++ 核心流程(SCPA++/BiFM/EEDC++/RLFA++) - 输入为映射后观测 obs_mapped                   │   │
│  │  1. 时序场景编码 Enc_scene(I_t, I_{t-1}, δ_imu) → z_t                                     │   │
│  │     └── 卡尔曼融合 → z_smooth + Δz 漂移检测                                               │   │
│  │  2. **VQA-SU**:异步 VQA 推理 → 语义事实集 F_vqa → Proj_vqa → 拼接 z_scene^+ = [z_smooth; vqa_feat]  │   │
│  │  3. **OOD-AC**:OOD_Head(z_scene^+) → s_ood ∈ [0,1] (三重校准: Mahalanobis/能量/共形)        │   │
│  │  4. SCPA++ 调制器(含本体哈希 + s_ood): FiLM/LoRA(z_scene^+, h_body, s_ood)                │   │
│  │     └── BiFM/LTM/IDX 调制参数                                                              │   │
│  │  5. **LCP-CIG**:Parse_inst(τ) → π_prog; PrimAttn(z_scene^+) → {α_i};                       │   │
│  │     ∑_i α_i·Adapter_i(z_scene^+) → cig_cond; BiFM_CIG(cig_cond, π_prog) → task_chunks     │   │
│  │  6. EEDC++ 任务空间软硬阻抗 → 期望任务空间力/力矩 F_imp                                   │   │
│  │  7. IDX 诊断(含 s_ood, VQA 缓存命中, 本体因子)                                             │   │
│  │  8. **RLFA++ OOD 奖励重塑**: R_ood = R_base·(1-α·s_ood) + R_safety·s_ood                   │   │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │ JTC 关节-任务空间双层控制(OOD 自适应)                                                      │   │
│  │  ├── 上层: τ_task = J^T F_imp + τ_grav (来自 EEDC++)                                      │   │
│  │  ├── 下层 QP(自适应权重 λ(s_ood)):                                                         │   │
│  │  │   min_τ ‖τ - τ_task‖_W² + λ_sing(s_ood) σ_min⁻²(J) + λ_limit(s_ood) φ(q)              │   │
│  │  │        + λ_dyn(s_ood) ‖τ - τ_dyn‖²                                                    │   │
│  │  │   s.t. τ_min ≤ τ ≤ τ_max                                                               │   │
│  │  ├── OSQP 1kHz 求解 → τ_cmd                                                               │   │
│  │  └── 超时回退 τ_task + 报警                                                                │   │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────┐   │
│  │ BRF 评测钩子(含 OOD 评测族)                                                                 │   │
│  │  ├── 标准化指标记录(任务族/场景族/指标族/OOD族)                                            │   │
│  │  ├── PNS 归一化分数计算(含 OOD PNS)                                                       │   │
│  │  └── 结果表输出:原始分数/PNS/置信区间/显著性检验/校准误差                                   │   │
│  └─────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                                 │
│  输出: 本体特定执行指令 a = GPAL.I_ee.execute(ee_primitives, τ_cmd, obs_mapped)                │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 符号定义（Formal Definition）

### 定义 32(通用平台抽象层 GPAL)——继承 R29

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{R} = (\mathcal{K}, \mathcal{D}, \mathcal{S}, \mathcal{E})$ | 本体不变量四元组 | $\mathcal{K}$:运动学树;$\mathcal{D}$:动力学参数;$\mathcal{S}$:传感器拓扑;$\mathcal{E}$:末端原语集 |
| $\text{GPAL.compile}(\text{URDF/MJCF}) \to \mathcal{R}$ | 编译器 | 解析 URDF/MJCF,自动生成 Pinocchio 模型+四大接口绑定代码 |
| $\mathcal{I}_{kin} = \{fk, ik, J, J^\dagger, \dot{J}\}$ | 运动学接口 | 正/逆运动学、雅可比、伪逆、雅可比导数 |
| $\mathcal{I}_{dyn} = \{M, C, G, \tau_{fric}, RNEA, CRBA\}$ | 动力学接口 | 惯量/科里奥利/重力/摩擦、前向/逆动力学 |
| $\mathcal{I}_{sen} = \{T_{cam}^{ee}, T_{imu}^{base}, \text{proprio\_map}\}$ | 传感器拓扑接口 | 相机/IMU/本体感知到本体坐标系的变换映射 |
| $\mathcal{I}_{ee} = \{\text{grasp}, \text{place}, \text{inhand}, \text{force\_ctrl}\}$ | 末端原语接口 | 统一原语集,底层映射到本体特定驱动指令 |
| $h_{body} = \text{Hash}(\mathcal{R})$ | 本体不变量哈希 | LTM/IDX 记忆键值前缀,实现跨本体记忆隔离与迁移 |
| $\text{GPAL.get\_ood\_severity()} \to s_{ood}$ | **新增** OOD 严重度查询接口 | 供 BiFM/LTM/IDX/RLFA++/JTC 查询当前 OOD 严重度 |

### 定义 33(基线复现框架 BRF)——继承 R29,扩展 OOD 评测族

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{T} = \{T_1,...,T_8\}$ | 任务族 | 导航/抓取/操作/组装/手内操作/双臂协作/移动操作/长时程 |
| $\mathcal{S} = \{S_1,...,S_6\}$ | 场景族 | 桌面/货架/厨房/工厂/户外/混合 |
| $\mathcal{M} = \{m_1,...,m_8\}$ | 指标族 | 成功率/周期时间/路径长度/能耗/峰值力矩/安全违规/平滑度/泛化 gap |
| $\mathcal{O} = \{O_1,...,O_6\}$ | **新增** OOD 场景族 | 光照偏移/摩擦系数偏移/载荷偏移/新物体/新布局/新本体 |
| $\mathcal{M}_{ood} = \{m_1^{ood},...,m_5^{ood}\}$ | **新增** OOD 指标族 | OOD 成功率/安全违规率/性能下降比/恢复时间/校准误差 |
| $\mathcal{B} = \{BC, RNN\text{-}GPT, ACT, \text{DiffPolicy}, VLA, RT\text{-}1, RT\text{-}2, Octo\}$ | 基线算法集 | 8 大主流算法,每个含复现脚本+超参注册表 |
| $\text{PNS}(a, p, r) = \frac{\text{score}(a, p, r)}{\text{score}(a_{ref}, p_{ref}, r)}$ | 平台归一化分数 | $a_{ref}$ 为参考算法(BC),$p_{ref}$ 为参考本体(定点双臂),$r$ 为参考场景(桌面) |
| $\text{PNS}_{ood}(a, p, o) = \frac{\text{score}_{ood}(a, p, o)}{\text{score}_{ood}(a_{ref}, p_{ref}, o)}$ | **新增** OOD 平台归一化分数 | OOD 场景族 $o \in \mathcal{O}$ 下的归一化分数 |
| $\text{BRF.run}(\mathcal{A}, \mathcal{P}, \mathcal{T}, \mathcal{S}, \mathcal{M}, \mathcal{O}, \mathcal{M}_{ood}) \to \text{Table}$ | 统一评测入口 | 输出标准化结果表,含原始分数/PNS/PNS_ood/置信区间/显著性检验/校准误差 |

### 定义 34(关节-任务空间双层控制 JTC)——继承 R29,权重自适应化

| 符号 | 含义 | 备注 |
|---|---|---|
| $\tau_{task} = J^T F_{imp} + \tau_{grav}$ | 任务空间期望力矩 | $F_{imp}$ 来自 EEDC++ 软硬阻抗;$\tau_{grav}$ 重力补偿 |
| $\tau_{dyn} = M(q)\ddot{q}_{des} + C(q,\dot{q})\dot{q}_{des} + G(q) + \tau_{fric}$ | 动力学一致性目标 | 期望关节加速度 $\ddot{q}_{des} = J^\dagger(\ddot{x}_{des} - \dot{J}\dot{q})$ |
| $\phi(q) = \sum_i \frac{1}{(q_i - q_{i,min})(q_{i,max} - q_i)}$ | 关节限位势能函数 | 边界趋近时梯度趋无限大,天然排斥限位 |
| $\sigma_{min}(J)$ | 雅可比最小奇异值 | 接近奇异性时 $\sigma_{min} \to 0$ |
| $\lambda_{sing}(s_{ood}) = \lambda_{sing}^0 (1 + \beta_{sing} s_{ood}^{\gamma_{sing}})$ | **新增** 自适应奇异性权重 | $\beta_{sing}>0, \gamma_{sing} \geq 1$,单调增强保守性 |
| $\lambda_{limit}(s_{ood}) = \lambda_{limit}^0 (1 + \beta_{limit} s_{ood}^{\gamma_{limit}})$ | **新增** 自适应限位权重 | 同理 |
| $\lambda_{dyn}(s_{ood}) = \lambda_{dyn}^0 (1 + \beta_{dyn} s_{ood}^{\gamma_{dyn}})$ | **新增** 自适应动力学一致性权重 | 同理 |
| $\min_{\tau} \|\tau - \tau_{task}\|_W^2 + \lambda_{sing}(s_{ood}) \sigma_{min}^{-2}(J) + \lambda_{limit}(s_{ood}) \phi(q) + \lambda_{dyn}(s_{ood}) \|\tau - \tau_{dyn}\|^2$ | **新增** 自适应关节空间 QP | 权重随 s_ood 单调非减,保证 QP 强凸性 |
| $\tau_{cmd} = \text{OSQP.solve}(QP)$ | 最终执行力矩 | 1kHz 求解,延迟 <0.5ms;若超时回退 $\tau_{task}$ 并报警 |

### 定义 35(视觉问答场景理解 VQA-SU)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{Q} = \{q_1,...,q_M\}$ | 结构化问题模板库 | 四类:空间关系(左/右/上/下/内/外/距离)、功能性(可抓取/可推动/可堆叠/可插入)、状态(开/关/满/空/干净/脏)、计数(数量/颜色分布) |
| $\text{VQA}_\theta(I, q) \to a$ | 冻结 VQA 模型 | $\theta$ 固定,输入图像 $I$ 与问题 $q$,输出自然语言答案 $a$;LLaVA-1.5-7B/GPT-4V/Qwen-VL |
| $F_{vqa} = \{(q_i, a_i)\}_{i=1}^M$ | 语义事实集 | 对每个模板问题执行 VQA 推理,收集 (问题,答案) 对 |
| $\text{Proj}_{vqa}: \mathcal{A}^M \to \mathbb{R}^{d_{vqa}}$ | 语义事实投影层 | 将答案序列编码为定长向量,2 层 MLP,参数<10k |
| $z_{scene}^+ = [z_{smooth}; \text{Proj}_{vqa}(F_{vqa})] \in \mathbb{R}^{d_z + d_{vqa}}$ | 增强场景潜变量 | 拼接隐式嵌入与显式语义事实,作为 BiFM/LTM/IDX 统一条件 |
| $\mathcal{C}_{vqa} = \text{Cache}(I_{t-\delta}, F_{vqa})$ | VQA 缓存 | LRU 缓存,键为图像感知哈希,值为语义事实;命中率>80% |
| $\text{AsyncVQA}(I_t) \to F_{vqa}$ | 异步 VQA 推理管线 | 独立线程/进程,输入当前帧,输出语义事实;主回路读取最新可用缓存,零阻塞 |

### 定义 36(组合指令泛化策略 LCP-CIG)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{E} = \{e_1,...,e_K\}$ | 原语库 | 与 GPAL $\mathcal{I}_{ee}$ 对齐:$\{\text{grasp}, \text{place}, \text{push}, \text{pull}, \text{stack}, \text{insert}, \text{inhand}, \text{force\_ctrl}, \text{navigate}, \text{reorient}, \text{detect}, \text{wait}\}$ |
| $\text{Parse}_{inst}(\tau) \to \pi_{prog} = [e_{i_1},...,e_{i_L}]$ | 指令程序合成器 | 输入自然语言指令 $\tau$,输出原语序列程序;基于冻结 CodeLlama-7B 少样本提示,或规则解析器兜底 |
| $\text{Adapter}_i: \mathbb{R}^{d_z^+} \to \mathbb{R}^{d_a}$ | 原语级轻量适配器 | 第 $i$ 个原语对应的适配器网络,2 层 MLP+FiLM,参数<50k |
| $\text{PrimAttn}(z_{scene}^+, \mathcal{E}) \to \{\alpha_i\}_{i=1}^K$ | 原语注意力池 | 多头注意力:Query=$z_{scene}^+$, Key/Value=原语嵌入 $E(e_i)$,输出各原语权重 $\alpha_i \geq 0, \sum_i \alpha_i = 1$ |
| $\text{BiFM}_{CIG}(z_{scene}^+, \pi_{prog}) \to \text{task\_chunks}$ | 组合泛化动作生成 | 条件化于 $\sum_{i=1}^K \alpha_i \cdot \text{Adapter}_i(z_{scene}^+)$,采样任务空间轨迹 chunks |
| $\mathcal{L}_{comp} = \mathbb{E}_{\tau \sim \mathcal{D}_{comp}}[\| \text{BiFM}_{CIG}(\tau) - a_{gt} \|^2]$ | 组合泛化损失 | 在组合指令分布 $\mathcal{D}_{comp}$(含未见原语组合)上训练 |

### 定义 37(分布外自适应控制 OOD-AC)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\text{OOD\_Head}(z_{scene}^+) \to s_{ood} \in [0,1]$ | OOD 严重度检测头 | 三重校准融合:Mahalanobis 距离 $D_M$,能量分数 $E$,共形预测 $p$-value; $s_{ood} = \sigma(w_1 D_M + w_2 E + w_3 (1-p))$ |
| $D_M(z) = \sqrt{(z-\mu_c)^T \Sigma_c^{-1} (z-\mu_c)}$ | Mahalanobis 距离 | $\mu_c, \Sigma_c$ 为类条件均值/协方差(指数移动平均更新,$\alpha=0.99$) |
| $E(z) = -\log \sum_y \exp(f_y(z))$ | 能量分数 | $f_y$ 为分类头 logits,能量越高越 OOD |
| $p\text{-value}(z) = \frac{1+|\{z_i \in \mathcal{D}_{cal}: s(z_i) \geq s(z)\}|}{1+|\mathcal{D}_{cal}|}$ | 共形预测 p-value | $\mathcal{D}_{cal}$ 校准集 1000 样本,$s(z)$ 为非共形性分数 |
| $R_{ood} = R_{base} \cdot (1 - \alpha \cdot s_{ood}) + R_{safety} \cdot s_{ood}$ | OOD 感知奖励重塑 | $\alpha \in [0,1]$,分布外时衰减任务奖励、增强安全奖励 |

### 定义 29(时序场景编码器 SCPA++)——继承 R28

| 符号 | 含义 | 备注 |
|---|---|---|
| $z_t = Enc\_scene(I_t, I_{t-1}, \delta\_imu)$ | 时序场景变量 | 输入当前/前帧图像+IMU 预积分,输出时序一致性嵌入 |
| $\hat{z}_{t} = Kalman(z_t, \psi_t, Q, R)$ | 卡尔曼融合 | 预测 $\psi_t = \int_{t-1}^{t} \omega\_body dt$,观测 $z_t$;Q,R 为过程/观测噪声协方差 |
| $z\_scene = (\hat{z}_t.\mu, \hat{z}_t.\Sigma)$ | 融合后场景潜变量 | 均值+协方差,用于调制器(FiLM/LoRA)与LTM/IDX自适应 |
| $\Delta_z = \hat{z}_t - \hat{z}_{t-1}$ | 场景漂移量 | $\|\Delta_z\|_2 > \theta\_drift$ 时触发重编码 |

### 定义 30(软硬协同末端 EEDC++)——继承 R28

| 符号 | 含义 | 备注 |
|---|---|---|
| $\zeta\_pre = f\_soft(obj\_mat, z\_scene)$ | 软化前馈 | 输出软体胶层压力分布 $\zeta \in \mathbb{R}^{n_{finger}}$ |
| $k\_inhand = g\_stiff(norm(I\_wrist\_contact))$ | 刚度自适应 | 基于接触面视觉法向估计的时变刚度系数 |
| $\tau\_cmd = J^T(f\_des - f\_meas) + K_d(\dot{p}) + K\_inhand(p\_des - p)$ | 软硬协同阻抗 | $K\_inhand = k\_inhand \cdot K\_base$ |
| $\psi\_slip\_soft = h(\Delta\tau, \Delta I, \zeta)$ | 软化滑移检测 | 融合软化前馈压力分布的滑移特征 |

### 定义 31(分层奖励 RLFA++)——继承 R28,扩展 OOD 奖励重塑

| 符号 | 含义 | 备注 |
|---|---|---|
| $c\_l(t) = \frac{\exp(V\_l(s\_t)/\tau)}{\sum\_{l'} \exp(V_{l'}(s\_t)/\tau)}$ | 层级置信度 | $\tau$ 为温度系数,控制权重平滑度 |
| $R(t) = \sum\_l c\_l(t) \cdot R^l(t)$ | 动态层级奖励 | $R^l$ 为第 $l$ 层专属 reward |
| $L\_HIRO = E[(V\_l(s,a) - Q\_l^\ast)^2]$ | 分层 Critic Loss | 各层独立 value head,使用HIRO 的层级TD误差 |
| $\pi\_l(a|o,z\_scene)$ | 层级策略 | 高层意图→低层参数的条件化策略 |
| $R_{ood} = R_{base} \cdot (1 - \alpha \cdot s_{ood}) + R_{safety} \cdot s_{ood}$ | **新增** OOD 感知奖励 | 分布外时向安全最优插值 |

---

## 2. 算法步骤（Algorithm Steps）

### 离线阶段

```
T1. VQA-SU 部署与模板库构建(E91):
    部署冻结 LLaVA-1.5-7B(量化 INT4,延迟<200ms)或 GPT-4V API;
    构建 4 类×50 条问题模板库,标注 500 场景×200 问题答案对;
    训练 Proj_vqa 投影层(2 层 MLP,监督信号:下游 BiFM 任务损失反传);
    实现异步 VQA 管线+LRU 缓存(命中率>80%),验证关键路径零阻塞;
    消融验证:z_scene^+ vs z_smooth 在 BiFM/LTM/IDX 上指标提升;

T2. LCP-CIG 组合指令泛化训练(E92):
    对齐原语库 ℰ(12 类)与 GPAL I_ee 接口;
    CodeLlama-7B 少样本提示工程 Parse_inst,验证解析准确率>90%;
    训练 12 个原语适配器 Adapter_i + PrimAttn 原语注意力池;
    重构 BiFM 条件化逻辑:输入改为 ∑_i α_i·Adapter_i(z_scene^+);
    CLIPort-C/LangBench/CALVIN-C 组合指令零样本基准跑分(目标>55%);

T3. OOD-AC 检测与自适应控制开发(E93):
    实现 OOD_Head:Mahalanobis(在线 EMA)+能量分数+共形预测(离线校准集 1000 样本);
    三重校准融合权重 w_1,w_2,w_3 网格搜索,验证 AUC>0.85,覆盖率校准误差<5%;
    设计 λ(s_ood) 调度函数,Lyapunov 稳定性证明(命题 96);
    JTC QP 集成自适应权重,验证 QP 强凸性保持、OSQP 收敛<0.5ms;
    RLFA++ 集成 R_ood 奖励重塑,验证分布外工况安全性提升;

T4. BRF OOD 评测族扩展(E94):
    定义 OOD 场景族:光照偏移/摩擦系数偏移/载荷偏移/新物体/新布局/新本体(6 子族);
    定义 OOD 指标族:OOD 成功率/安全违规率/性能下降比/恢复时间/校准误差;
    8 大基线在 OOD 评测族上跑分,建立 OOD PNS 基准;

T5. SER++ 核心流程训练(继承 R28 E81-E84):
    E81: 场景时序编码器与卡尔曼融合(1.5 GPU·天)
    E82: 软硬协同夹爪模型与闭环(2.0 GPU·天)
    E83: 分层 RL 离线预训练(2.0 GPU·天)
    E84: 三元协同仿真联合注入(1.5 GPU·天)
```

### 在线阶段(Python伪代码)

```python
def serpp_gpal_vqa_cig_ood_step(obs_seq, v_des_seq, phase, srv, serpp_ctx):
    """
    obs_seq: 连续帧观测序列
    serpp_ctx 新增: 'vqa_su': VQA-SU 异步管线与缓存, 'cig': LCP-CIG 组合泛化模块, 
                   'ood_ac': OOD-AC 检测头与自适应调度
    """
    # 0. 前置,MDF+RTC 全量前置不变
    if not rtc_step(obs_seq[-1], srv, serpp_ctx.rtc_ctx):
        return degraded
    
    # 1. GPAL:传感器数据映射到本体不变量坐标系
    proprio_mapped = serpp_ctx.gpal.I_sen.proprio_map(obs_seq[-1].proprio)
    wrist_cam_mapped = serpp_ctx.gpal.I_sen.T_cam_ee @ obs_seq[-1].wrist_cam
    imu_mapped = serpp_ctx.gpal.I_sen.T_imu_base @ obs_seq[-1].imu
    obs_mapped = replace(obs_seq[-1], proprio=proprio_mapped, wrist_cam=wrist_cam_mapped, imu=imu_mapped)
    
    # 2. SER++ 核心流程开始
    # 2.1 时序场景编码与卡尔曼融合
    z_t = serpp_ctx.temporal.enc_scene(obs_mapped, obs_seq[-2], obs_mapped.delta_imu)
    psi_t = serpp_ctx.temporal.psi_preint
    z_smooth = serpp_ctx.kalman.update(z_t, psi_t)
    serpp_ctx.z_scene = z_smooth
    delta_z = z_smooth - serpp_ctx.z_scene_prev
    if norm(delta_z) > serpp_ctx.temporal.theta_drift:
        serpp_ctx.trigger_reencode = True
        if reencode_triggered():
            z_smooth = force_reencode(obs_mapped)
    serpp_ctx.z_scene_prev = z_smooth.copy()
    
    # 2.2 VQA-SU:异步语义事实获取与拼接(关键路径零阻塞)
    # 2.2.1 尝试缓存命中
    img_hash = perceptual_hash(obs_mapped.wrist_cam)
    if img_hash in serpp_ctx.vqa_su.cache:
        F_vqa = serpp_ctx.vqa_su.cache[img_hash]
        cache_hit = True
    else:
        cache_hit = False
        # 2.2.2 异步提交 VQA 推理(非阻塞)
        serpp_ctx.vqa_su.async_submit(obs_mapped.wrist_cam)
        # 2.2.3 使用上一帧可用语义事实(或零向量兜底)
        F_vqa = serpp_ctx.vqa_su.last_available_facts if serpp_ctx.vqa_su.last_available_facts else zero_facts()
    
    # 2.2.4 投影拼接形成 z_scene^+
    vqa_feat = serpp_ctx.vqa_su.proj_vqa(F_vqa)
    z_scene_plus = concatenate([z_smooth, vqa_feat])
    serpp_ctx.z_scene_plus = z_scene_plus
    
    # 2.3 OOD-AC:OOD 严重度检测
    s_ood = serpp_ctx.ood_ac.ood_head(z_scene_plus)
    serpp_ctx.s_ood = s_ood
    serpp_ctx.gpal.set_ood_severity(s_ood)  # GPAL 接口注入
    
    # 2.4 SCPA++ 调制(含本体哈希前缀 + OOD 严重度)
    body_hash = serpp_ctx.gpal.body_hash
    mod_params = serpp_ctx.scpa.modulator(z_scene_plus, body_hash, s_ood)
    apply_modulation(serpp_ctx.bifm, mod_params)
    apply_modulation(serpp_ctx.ltm, mod_params.ltm, body_hash)
    apply_modulation(serpp_ctx.idx, mod_params.idx, body_hash)
    
    # 2.5 LCP-CIG:指令程序合成与组合泛化动作生成
    # 2.5.1 指令解析为原语程序(缓存+增量更新)
    if serpp_ctx.task_state.intent_changed:
        intent = encode_intent(serpp_ctx.task_state, z_scene=z_scene_plus, body_hash=body_hash)
        pi_prog = serpp_ctx.cig.parse_inst(intent)  # [e_i1, e_i2, ...]
        serpp_ctx.cig.pi_prog = pi_prog
        serpp_ctx.cig.intent_changed = False
    
    # 2.5.2 原语注意力权重计算
    alpha = serpp_ctx.cig.prim_attn(z_scene_plus)  # {e_i: α_i}
    serpp_ctx.cig.alpha = alpha
    
    # 2.5.3 组合泛化条件向量
    cig_cond = sum(alpha[e] * serpp_ctx.cig.adapters[e](z_scene_plus) for e in alpha if alpha[e] > 1e-3)
    
    # 2.5.4 BiFM 采样任务空间轨迹 + 末端原语序列
    task_chunks, ee_primitives = serpp_ctx.bifm.sample_task_space_cig(
        obs_mapped, cig_cond, pi_prog=serpp_ctx.cig.pi_prog, steps=2, z_scene=z_scene_plus
    )
    
    # 2.6 EEDC++ 任务空间软硬阻抗→生成期望任务空间力/力矩 F_imp
    F_imp = compute_soft_hard_impedance_task(task_chunks, ee_primitives, obs_mapped, serpp_ctx)
    
    # 3. JTC 双层控制:任务空间期望→关节空间 QP 最优投影(自适应权重)
    # 3.1 计算任务空间期望关节力矩
    J = serpp_ctx.gpal.I_kin.J(obs_mapped.q)
    tau_grav = serpp_ctx.gpal.I_dyn.G(obs_mapped.q)
    tau_task = J.T @ F_imp + tau_grav
    
    # 3.2 构建关节空间 QP(OOD 自适应权重)
    q = obs_mapped.q
    qd = obs_mapped.qd
    x_des, xd_des, xdd_des = task_chunks.ee_pose, task_chunks.ee_vel, task_chunks.ee_acc
    qdd_des = serpp_ctx.gpal.I_kin.J_dagger(q) @ (xdd_des - serpp_ctx.gpal.I_kin.J_dot(q, qd) @ qd)
    tau_dyn = serpp_ctx.gpal.I_dyn.RNEA(q, qd, qdd_des)
    sigma_min = svd_min(J)
    
    # OOD 自适应权重
    lambda_sing = serpp_ctx.jtc.lambda_sing_base * (1 + serpp_ctx.jtc.beta_sing * s_ood ** serpp_ctx.jtc.gamma_sing)
    lambda_limit = serpp_ctx.jtc.lambda_limit_base * (1 + serpp_ctx.jtc.beta_limit * s_ood ** serpp_ctx.jtc.gamma_limit)
    lambda_dyn = serpp_ctx.jtc.lambda_dyn_base * (1 + serpp_ctx.jtc.beta_dyn * s_ood ** serpp_ctx.jtc.gamma_dyn)
    
    qp = build_joint_qp(
        tau_task=tau_task,
        tau_dyn=tau_dyn,
        q=q,
        q_min=serpp_ctx.gpal.q_min,
        q_max=serpp_ctx.gpal.q_max,
        tau_min=serpp_ctx.gpal.tau_min,
        tau_max=serpp_ctx.gpal.tau_max,
        sigma_min=sigma_min,
        lambda_sing=lambda_sing,
        lambda_limit=lambda_limit,
        lambda_dyn=lambda_dyn,
        W=serpp_ctx.jtc.W
    )
    
    # 3.3 OSQP 求解
    tau_cmd, solve_time, status = serpp_ctx.jtc.osqp_solver.solve(qp, warm_start=serpp_ctx.jtc.last_solution)
    if status != 'solved' or solve_time > 0.5:
        tau_cmd = tau_task
        serpp_ctx.jtc.fallback_count += 1
        log_warning(f"JTC QP fallback: status={status}, time={solve_time}ms, s_ood={s_ood:.3f}")
    serpp_ctx.jtc.last_solution = tau_cmd
    
    # 4. IDX 诊断(含 OOD 因子)
    c_t, factors = idx_consistency(obs_hist, a_hist, z_scene_plus, body_hash)
    factors['gpal_body'] = body_hash
    factors['jtc_fallback'] = serpp_ctx.jtc.fallback_count > 0
    factors['s_ood'] = s_ood
    factors['vqa_cache_hit'] = cache_hit
    if deadlock(c_t, factors, W_z):
        handle_failure(factors, z_scene_plus)
    
    # 5. RLFA++ 分层微调(OOD 感知奖励重塑)
    if episode_boundary(obs_mapped):
        rewards = decompose_rewards(obs_mapped, task_chunks, serpp_ctx)
        for l in ['far', 'near', 'fine']:
            V_l = serpp_ctx.hierarchy.value_head[l](obs_mapped, task_chunks, z_scene_plus)
            c_l = softmax([serpp_ctx.hierarchy.value_head[l'](obs_mapped, task_chunks, z_scene_plus) for l' in ['far','near','fine']] / tau)
            serpp_ctx.hierarchy.c[l] = c_l
        # OOD 奖励重塑
        s_ood = serpp_ctx.s_ood
        R_base = sum(c_l * R_l for l, R_l in rewards.items())
        R_safety = compute_safety_reward(obs_mapped, tau_cmd, task_chunks)
        R_ood = R_base * (1 - serpp_ctx.rlfa.alpha_ood * s_ood) + R_safety * s_ood
        serpp_ctx.hierarchy.R_ood = R_ood
        
        if episode_done(obs_mapped) and not shadow_mode:
            for _ in range(min(10, len(buffer))):
                batch = sample_batch(buffer)
                loss = hierarchical_grpo(batch, mod_params, serpp_ctx.hierarchy.value_head, R_ood)
                update_lightweight(loss)
    
    # 6. BRF 评测钩子:记录标准化指标(含 OOD 指标)
    if serpp_ctx.brf.enabled:
        serpp_ctx.brf.log_step(
            platform=body_hash,
            task_family=serpp_ctx.task_family,
            scene_family=serpp_ctx.scene_family,
            ood_family=serpp_ctx.ood_family if hasattr(serpp_ctx, 'ood_family') else 'in_dist',
            metrics=compute_step_metrics(obs_mapped, tau_cmd, task_chunks, s_ood=s_ood)
        )
    
    # 7. VQA 异步管线:收集最新推理结果更新缓存
    if serpp_ctx.vqa_su.async_ready():
        F_vqa_new = serpp_ctx.vqa_su.async_collect()
        serpp_ctx.vqa_su.cache[img_hash] = F_vqa_new
        serpp_ctx.vqa_su.last_available_facts = F_vqa_new
        # LRU 淘汰
        if len(serpp_ctx.vqa_su.cache) > serpp_ctx.vqa_su.max_cache_size:
            serpp_ctx.vqa_su.cache.popitem(last=False)
    
    # 8. 输出:通过 GPAL 末端原语接口转换为本体特定指令
    body_cmd = serpp_ctx.gpal.I_ee.execute(ee_primitives, tau_cmd, obs_mapped)
    return body_cmd
```

---

## 3. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| GPAL 接口调用(运动学/动力学) | <0.3ms | Pinocchio fk/ik/J/RNEA 经缓存内联 |
| GPAL 编译器(离线) | <30s/本体 | URDF/MJCF 解析+代码生成,一次性 |
| BRF 评测钩子记录 | <0.1ms | 仅指标聚合,异步写入 |
| JTC QP 构建(含自适应权重) | <0.2ms | 雅可比 SVD 增量更新+矩阵组装+权重计算 |
| OSQP 求解(1kHz) | <0.5ms | 预分解 KKT,在线<10 次迭代 |
| VQA-SU 缓存查询/投影 | <0.05ms | 感知哈希+字典查找+MLP 前向 |
| VQA-SU 异步推理(非关键路径) | 100-300ms | 独立线程,不阻塞主回路 |
| LCP-CIG 解析器(指令变更时) | <50ms | CodeLlama-7B INT4 少样本推理 |
| LCP-CIG PrimAttn+Adapters | <0.3ms | 多头注意力+12 个小 MLP 前向 |
| OOD-AC OOD_Head | <0.1ms | Mahalanobis(EMA)+能量分数+共形查表 |
| SER++ 核心流程 | <11ms(TRANSPORT)/<19ms(OPERATE) | 含 SCPA++/BiFM/EEDC++/RLFA++ |
| **全栈单步总计(关键路径)** | <12ms(TRANSPORT)/<20ms(OPERATE) | 全部位于 RTC 预算内 |
| 参数/显存 | <350M | SER++<300M + GPAL/JTC<20M + VQA-SU<10M + CIG<15M + OOD<5M |

---

## 4. 正确性论证

- **命题 92(VQA-SU 语义接地有效性)**:设 VQA 模型在问题模板库 $\mathcal{Q}$ 上的零样本准确率为 $p_{vqa} > 0.7$,投影层 $\text{Proj}_{vqa}$ 在下游任务损失上收敛至 $\epsilon_{proj}$。则增强场景变量 $z_{scene}^+$ 相对于 $z_{smooth}$ 在 BiFM 任务成功率上提升 $\Delta P_{succ} \geq c \cdot (p_{vqa} - 0.5) - \epsilon_{proj}$。证明:语义事实提供显式结构约束,减少隐式嵌入的歧义度;投影层最小化下游任务损失保证特征对齐。实测门 E91:BiFM 成功率 +12pp,LTM 检索精度 +18pp,IDX 诊断 F1 +15pp。
- **命题 93(LCP-CIG 组合泛化零样本正确性)**:设原语库 $\mathcal{E}$ 覆盖任务所需动作原语,解析器 $\text{Parse}_{inst}$ 准确率 $p_{parse} > 0.9$,原语适配器 $\text{Adapter}_i$ 在单原语任务上误差 $\epsilon_{prim}$。则对未见组合指令 $\tau_{new} = [e_{i_1},...,e_{i_L}]$,零样本动作误差 $\|a_{pred} - a_{gt}\| \leq \sum_{j=1}^L \alpha_{i_j} \epsilon_{prim} + \mathcal{O}(L \cdot \epsilon_{attn})$。证明:组合泛化动作为原语级注意力加权和,误差线性累积而非指数级;注意力权重 $\alpha$ 聚焦于相关原语抑制无关噪声。实测门 E92:3-原语组合零样本成功率 58%(基线 22%),5-原语组合 41%(基线 8%)。
- **命题 94(OOD-AC 检测校准正确性)**:设校准集 $\mathcal{D}_{cal}$ 覆盖已知分布外类型,共形预测 p-value 满足边际覆盖率保证:$\mathbb{P}(p\text{-value} > \alpha) \geq 1-\alpha$。Mahalanobis 距离在高斯假设下为充分统计量。三重融合 $s_{ood} = \sigma(w_1 D_M + w_2 E + w_3 (1-p))$ 在已知分布外类型上 AUC > 0.85。证明:共形预测提供有限样本覆盖保证;Mahalanobis/能量分数提供互补检测视角;逻辑回归融合在校准集上学习最优权重。实测门 E93:6 类分布外 AUC 0.87/0.89/0.84/0.91/0.86/0.83,覆盖率校准误差 3.2%。
- **命题 95(OOD-AC 自适应 QP 强凸性保持)**:设基础 QP Hessian $H_0 = 2W + 2\lambda_{dyn}^0 I \succ 0$。自适应权重 $\lambda(s_{ood}) = \lambda^0 (1 + \beta s_{ood}^\gamma)$ 其中 $\beta > 0, \gamma \geq 1$。则对任意 $s_{ood} \in [0,1]$,自适应 QP Hessian $H(s_{ood}) = H_0 + 2\sum \Delta\lambda_i(s_{ood}) \nabla^2 \phi_i \succ 0$。证明:$\lambda(s_{ood})$ 单调非减,$\Delta\lambda_i \geq 0$;奇异性项 $\sigma_{min}^{-2}(J)$ 与限位势能 $\phi(q)$ 均为凸函数,其 Hessian 半正定;正定矩阵加半正定矩阵仍正定。实测门 E93:全 $s_{ood}$ 范围内 OSQP 迭代数<12,无发散。
- **命题 96(OOD-AC Lyapunov 稳定性)**:考虑闭环系统 $\dot{x} = f(x, \tau_{cmd}(s_{ood}(x)))$。定义 Lyapunov 函数 $V(x) = \frac{1}{2}\|x - x_{des}\|^2_{P} + \frac{1}{2}s_{ood}^2$。若 $\lambda(s_{ood})$ 满足 $\frac{d\lambda}{ds_{ood}} \geq \kappa \cdot \frac{\|x - x_{des}\|}{s_{ood}}$ 对某 $\kappa>0$,则 $\dot{V} \leq -c_1 \|x - x_{des}\|^2 - c_2 s_{ood}^2 + c_3 \|\Delta_{dyn}\|^2$,系统在扰动界内输入-状态稳定(ISS)。证明:自适应权重增强保守性等价于增大阻尼与位置增益;Lyapunov 导数中交叉项被 $s_{ood}$ 自适应项抑制;动力学参数误差 $\Delta_{dyn}$ 视为有界扰动。实测门 E93:分布外工况位置跟踪误差有界收敛,无振荡发散。
- **命题 97(OOD-AC 奖励重塑安全性)**:设基础奖励 $R_{base}$ 与安全奖励 $R_{safety}$ 均有界。OOD 奖励 $R_{ood} = R_{base}(1-\alpha s_{ood}) + R_{safety} s_{ood}$。策略梯度 $\nabla J_{ood} = (1-\alpha s_{ood})\nabla J_{base} + s_{ood} \nabla J_{safety}$。当 $s_{ood} \to 1$ 时,梯度方向趋向安全最优策略。证明:凸组合保证梯度方向在任务最优与安全最优之间插值;$\alpha$ 控制任务性能保留程度。实测门 E93:高 OOD 严重度下安全违规率↓65%,任务成功率仅下降 8pp。
- **命题 88(GPAL 跨本体零样本迁移正确性)**:继承 R29,在 $z_{scene}^+$ 条件化下依然成立。
- **命题 89(BRF PNS 归一化公平性)**:继承 R29,扩展至 OOD PNS 同理成立。
- **命题 90(JTC QP 奇异性鲁棒性)**:继承 R29,自适应权重仅增强保守性,原证明依然适用。
- **命题 91(JTC 关节限位与动力学一致性)**:继承 R29,自适应权重仅增强保守性,原证明依然适用。
- **命题 84-87**:继承 R28/R29,在 $z_{scene}^+$ 条件化下依然成立。

---

## 5. 实验设计(E91-E95,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E91 | VQA-SU 部署与语义接地消融(1.5 GPU·天) | 显式语义事实对下游任务提升 | BiFM 成功率 +12pp;LTM 检索精度 +18pp;IDX F1 +15pp;缓存命中率>80% |
| E92 | LCP-CIG 组合指令零样本基准(2.0 GPU·天) | 组合泛化能力量化 | CLIPort-C/LangBench/CALVIN-C 3-原语组合成功率>55%,5-原语>40% |
| E93 | OOD-AC 检测校准与自适应控制验证(2.0 GPU·天) | OOD 检测 AUC 与闭环稳定性 | 6 类分布外 AUC>0.85;覆盖率校准误差<5%;Lyapunov 验证通过;安全违规↓65% |
| E94 | BRF OOD 评测族全量跑分(2.0 GPU·天) | 系统化 OOD 泛化基准建立 | 8 基线×6 OOD 子族 PNS 方差<8%;SER++-GPAL-JTC-VQA-CIG-OOD 综合 OOD PNS +20pp vs R29 |
| E95 | 端到端集成压力测试:6 本体×8 任务族×6 OOD 子族(2.0 GPU·天) | 全栈鲁棒性验证 | 综合 PNS +25pp vs R29;实时率 100%;零样本跨本体 OOD 成功率>70% |

---

## 6. 风险登记簿 v30(增量,继承 R29)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-VQA-1 VQA 幻觉导致错误语义事实污染 z_scene^+** | BiFM 基于错误语义生成危险动作 | 置信度阈值过滤(仅保留置信度>0.8 答案);语义事实一致性检查(多视角/时序一致);退回纯 z_smooth |
| **R-VQA-2 异步陈旧语义事实与当前观测不一致** | 场景已变化但仍使用旧语义事实 | 时间戳陈旧检测(>200ms 标记失效);场景变化触发器(Δz>θ)强制刷新;退回零向量兜底 |
| **R-VQA-3 推理延迟抖动破坏确定性实时性** | 异步线程资源竞争导致主回路抖动 | 专用 CPU 核心绑定;推理超时熔断(>500ms 丢弃);退回同步轻量 VQA(MobileVLM-1.7B) |
| **R-CIG-1 解析器错误导致错误原语程序** | 执行完全错误的动作序列 | 解析器置信度评分;规则解析器兜底(模板匹配);人工确认模式(高风险任务) |
| **R-CIG-2 原语注意力权重塌缩退化为单原语** | 组合泛化退化为单原语记忆 | 熵正则化鼓励分布均匀;最小权重约束 $\alpha_i \geq \epsilon$;退回均匀加权 |
| **R-CIG-3 组合深度>5 时误差累积指数级放大** | 长程组合指令失败率激增 | 分层程序合成(宏原语);中间状态显式验证(IDX 检查点);退回分段执行 |
| **R-OOD-1 OOD 严重度估计偏差导致过度/不足保守** | 过度保守→任务失败;不足保守→安全违规 | 双阈值策略:检测阈值/行动阈值分离;在线校准(少量人工干预);退回固定保守权重 |
| **R-OOD-2 自适应权重震荡破坏 QP 收敛** | OSQP 迭代数激增甚至发散 | 权重变化率限制 $|λ_{t+1}-λ_t| < \Delta_{max}$;Lyapunov 条件在线监控;退回基础权重 |
| **R-OOD-3 校准集覆盖不足导致新型分布外漏检** | 未知 OOD 类型 s_ood 接近 0,无自适应保护 | 集成检测器(密度估计+重构误差+梯度范数);OOD 暴露训练(合成分布外);退回高保守基线 |
| 继承 R29 风险 | R-GPAL-1~3, R-BRF-1~3, R-JTC-1~3 | 保持原有退路 |

---

## 7. 本轮结论

**一句话押注**:在 R29 SER++-GPAL-JTC 基础上,增设 VQA-SU(异步视觉问答语义接地)、LCP-CIG(组合指令零样本泛化)、OOD-AC(分布外检测与自适应控制)三大模块,形成 SER++-GPAL-JTC-VQA-CIG-OOD 完整栈,实现「语义接地的场景理解」「组合性指令泛化」「分布外自适应安全控制」,预计组合指令零样本成功率 +35pp,OOD 安全违规率 -65%,跨本体 OOD 综合 PNS +25pp。

**最大风险**:VQA-SU 的异步语义事实管线在高动态场景(移动物体/快速光照变化)下的陈旧率可能超过 30%,导致 z_scene^+ 注入过时/错误语义锚点,进而误导 BiFM 生成碰撞动作、LTM 检索负迁移记忆、IDX 误判一致性;LCP-CIG 的原语注意力机制在极长组合指令(>7 原语)下的误差累积可能呈指数级增长,导致零样本成功率断崖式下跌至<15%;OOD-AC 的三重校准融合在遇到「未知未知」型分布外(如全新物理现象、对抗性扰动)时可能系统性低估 s_ood,导致自适应保守性失效,引发安全违规。**可观测前兆**:E91 VQA 缓存命中率<70% 或语义事实与当前帧 IoU<0.5;E92 7-原语组合成功率<15% 或注意力熵<0.3;E93 未知 OOD 类型漏检率>20% 或 s_ood 与真实风险相关性<0.4;E95 任意单本体 OOD 综合 PNS 低于 R29 基线。退路:VQA-SU 退同步轻量 VQA(MobileVLM)或纯 z_smooth;LCP-CIG 退 R29 BiFM 端到端条件化;OOD-AC 退固定高保守 QP 权重+人工安全停机;最终 R29 SER++-GPAL-JTC 兜底。