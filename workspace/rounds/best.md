<!-- ARTIFACT:START -->
## 0. 算法方案概览

### 名称:**SAR-FLY++ · Reflex-Foresight**(视觉阻抗反射 + 世界模型前瞻 + 干扰归因)

**核心思想**:在 R32 五层(TMoE 参数层 / VIC 推理层 / FSP+OBJ-Anchor 数据层 / DT-G1 孪生层 / TDE 信号层)之上,按本轮灵感词(末端执行器控制/人机协作/世界模型)补齐**前瞻层**:
- **前瞻层 WV(WM-GATE 学习型前瞻门)**:GATE 升级双通道——几何快路(R32 不变)+学习慢路(前向预测器:chunk 航点+当前观测→未来嵌入/物体状态+失败概率;与 OBJ-Anchor 期望末端状态偏差联合判据)——拦「几何可行但物理失败」(打滑掉落/插错/抓错/过压);WM4VLA(2612.17132)确认「陈旧观测规划-执行时观测」错位(F176),AnyWM(2612.11135)确认「外挂 WM 不改 VLA」架构同型
- **前瞻层 HIA(人机干扰前瞻与归因)**:高相机手部检测+Kalman 0.5–1s 预测→走廊预警三级响应(降速/增握/暂停保持);变更归因台账(own/human,TDE 旁证)→human 触发 OBJ-Anchor 重锚定+DCP replan——人为干扰维度从被动鲁棒转主动闭环(GraphGit 归因思想的轻量版,F176)
- **推理层扩展 RC(相对位姿协调器)**:双臂族下 VIC 修正叠加 se3 相对位姿弹簧(演示锚定 T_rel^*,零学习、限幅、单臂族严格关闭)——快(VIC 单臂)慢(RC 相对)时间尺度分离
- **探索项 WO(WM-obs 观测前瞻替换)[P2]**:队列非空时新查询改提交 WM 预测的执行时观测(置信门+回退);合规前置 R-INF-3,默认仅离线
- **五层不变**:TMoE(实名任务表族映射,F178)/FSP/OBJ-Anchor(+归因台账与 WO 期望状态消费者)/DT-G1(推子场景→HIA 调参场,二次变现)/TDE(+归因旁证)/VIC(+RC 挂载)

**与赛制指标的映射**:成功率 ← WV(动力学/语义失败拦截)+HIA(干扰维度)+RC(双臂族)+VIC(接触类)+TMoE(抗干涉)+OBJ-Anchor(未见物品)+FSP(补丁);步骤分 ← SAR 对齐+VIC approach 精度+HIA 减少无效暂停;可信度 ← T_a=1 流式+WV<15ms 异步+HIA<8ms+P99<200ms(F168)。

### 架构图

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│         SAR-FLY++ · Reflex-Foresight(参数×推理×数据×孪生×信号×前瞻 六层)             │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【参数层 TMoE · 不变】官方 32 任务集(F178 实名)32k eps → 8×LoRA 家族 + 语言恒定路由   │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【孪生层 DT-G1 · 复用变现】menagerie g1_with_hands + DR(纹理/光照/质量/摩擦/位姿/推子)│
│   ① VIC 训练场(真值偏移标签)  ② SL 压力测试(0-10cm×0-400ms)                        │
│   ③ GATE 快路场(FK+保守碰撞/离桌/掉落)  ④ 反事实失败合成(WV 慢路训练)              │
│   ⑤ 人手推子场景(HIA 预警标定场)  ←R32 投资本轮三重变现                             │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【前瞻层 WV · 本轮押注】gate_verdict(chunk):                                       │
│   快路: fast_kinematic_check (R32 定义 43 原样, <5ms)                              │
│   慢路: wv.forward(obs, W(c), ℓ) → (ẑ_{t+1:t+T_a}, s_fail)  <15M GRU, <15ms 异步   │
│   REJECT ⟺ 快路命中 ∨ (s_fail>τ_f ∧ d(ẑ_obj, z*_anchor)>τ_d)  → requery(限额 2)    │
│   训练: CE(outcome)+λ‖ẑ−z_gt‖²; 数据=32 任务集自监督+DT 反事实                     │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【前瞻层 HIA · 新增】hia.update(obs):                                              │
│   检测(高相机×2, 每5步) → Kalman 常速传播(0.5-1s) → 走廊相交预警                    │
│   响应三级: 降速(rate收紧) / 增握(VIC刚度+) / 暂停保持(仅transport前, 0.5s超时恢复)  │
│   归因台账: Δo_obj>ε → own(min_dist(EE,obj)<δ ∧ ¬TDE.slip) / human                  │
│            human → OBJ-Anchor 重锚定 g* + DCP replan(限额继承)                      │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【推理层 VIC+RC · 扩展】T_a=1 流式(内部16预取):                                     │
│   e,ė = vic_state(obs);  σ = TDE? contact : DCP 阶段                               │
│   v = K_s(σ)·e + K_d(σ)·ė                    # 速度形式阻抗律(定义 42)              │
│   γ_bi: v += project_rel(K_rel·log(T*_rel·T_rel^-1))  # RC 相对位姿弹簧(定义 47)     │
│   u = rate_limit(EE + v·Δt, v_max);  退路: K_d≡0∧γ_bi=0 → R31 SRP                   │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【信号层 TDE · 不变+扩展】d(t)=Σw_j‖q_cmd−q_obs‖²+λ‖Δq̇‖²; τ=Q95;                   │
│   触发: contact 模式 + slip 微重试 + DCP stall 旁证 + HIA 归因旁证(新增)             │
├────────────────────────────────────────────────────────────────────────────────────┤
│ 【数据层 FSP+OBJ-Anchor · 不变+扩展】锚库(+DiverseManip F173)/格子补丁/合并门;      │
│   OBJ-Anchor 新消费者: WV 期望末端状态 z*_anchor + HIA 归因台账 + RC T*_rel          │
│ 【探索项 WO · P2 条件】队列非空 → 提交 WM 预测执行时观测(置信门+回退); R-INF-3 前置  │
│ 【部署接口】unibot_submission v2(F175 复核=F168): ee 模式 | 跳帧堆叠 | T_a=1 回调     │
│   | meta.token | P99<200ms;  官方模型线 UnifoLM-WLA/VLA(F164/F180)                   │
└────────────────────────────────────────────────────────────────────────────────────┘
```

**论文骨架**:主文《Reward-Annotated Demonstrations...》(R30 C1–C3)不变;C4b 定稿《**Reflexes and Foresight: Impedance-Shaped Servoing with World-Model Pre-Validation for Chunked VLA Policies on Humanoids**》——反射(VIC/TDE)+前瞻(WV/HIA/RC)统一为「chunked policy 的执行期外挂层」分类学,命题 100–107;C4a 干涉图谱+家族专家不变。工件:WV 训练管线+失败分类学脚本+HIA 归因台账+RC,全部可开源。

---

## 1. 符号定义(Formal Definition)

### 定义 45(WV 学习型前瞻门)——新增(吸收 R32 定义 43 之 GATE)

| 符号 | 含义 | 备注 |
|---|---|---|
| $W(c)=\{w_1..w_{T_a}\}$ | chunk EE 航点 | 下发前全部已知(F168 接口结构) |
| $f_\theta:(\bar o_t,W(c),\ell)\to(\hat z_{t+1:t+T_a},\hat s_{fail})$ | 前向预测器 | $\hat z$:腕部嵌入/物体状态增量;$\bar o$:DINOv2 复用 |
| $\mathrm{GATE}_{fast}(c)$ | 几何快路 | R32 原样:FK+碰撞/离桌/掉落,<5ms |
| $\mathrm{GATE}_{slow}(c)$ | 学习慢路 | $s_{fail}>\tau_f\wedge d(\hat z_{obj},z^*_{anchor})>\tau_d$ |
| $\mathrm{GATE}(c)=\mathrm{fast}\vee\mathrm{slow}$ | 双通道 | 快路优先;慢路只增不替;REJECT→requery 限额 2 |
| $\mathcal L=\mathrm{CE}(\mathrm{outcome})+\lambda\|\hat z-z_{gt}\|^2$ | 训练目标 | 数据=32 任务集自监督+DT 反事实 |
| 退路 | $\mathrm{slow}\equiv\bot$ | 严格退回 R32 GATE |

### 定义 46(HIA 干扰前瞻与归因)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $b_t=\mathrm{det}(I^{high}_t)$ | 手部检测 | 高相机×2;每 N=5 步检测,Kalman 常速传播 |
| $\mathrm{warn}(t)=\mathbb{1}[\mathrm{dist}(\hat p_{hand}(t{+}\Delta),\mathrm{cor})<r]^{\wedge k}$ | 走廊预警 | cor=EE→目标物连线带 |
| 响应 | 降速/增握/暂停保持 | 三级;暂停仅 transport 前,0.5s 超时恢复 |
| $\mathrm{attr}=\mathrm{own}$ if $\min_{s}\mathrm{dist}(\mathrm{EE}(s),p_{obj})<\delta\wedge\neg\mathrm{TDE.slip}$ else $\mathrm{human}$ | 变更归因 | 触发 $\Delta o_{obj}>\epsilon$;TDE 旁证 |
| human→ | $g^*$ 重锚定+DCP replan | OBJ-Anchor 刷新;限额继承 |

### 定义 47(RC 相对位姿协调器)——新增(定义 42 增补)

| 符号 | 含义 | 备注 |
|---|---|---|
| $T_{rel}=(\mathrm{EE}_R)^{-1}\mathrm{EE}_L$ | 左相对右位姿 | EE 模式原生(F168) |
| $e_{rel}=\log(T^*_{rel}T^{-1}_{rel})\in\mathbb R^6$ | 相对位姿误差 | $T^*_{rel}$:演示锚定,按族中位数+容忍带 |
| $u_{L/R}\mathrel{+}=P_{L/R}(K_{rel}e_{rel})$ | 投影弹簧 | $P$:雅可比投影;限幅 $\le u_{rel}^{max}$ |
| $\gamma_{bi}$ | 双臂族门控 | DCP 判定;=0 严格关闭(退路=VIC 原样) |
| 时间尺度 | 快:VIC;慢:RC | $K_{rel}<1/(10\tau_{VIC})$,奇异摄动(命题 106) |

### 定义 42(VIC)/43(DT-G1)/44(TDE)/38/40/41 与 35–37、29–31——继承

全部继承;变更:GATE 移交定义 45 快路;TDE 新增归因旁证;TMoE 族映射换实名任务表(F178);OBJ-Anchor 新增三消费者(WV 锚/HIA 台账/RC T*_rel)。

---

## 2. 算法步骤(Algorithm Steps)

### 离线阶段

```
T1. 失败分类学+数据准备(E108 前置):
    E106 失败集重分层(几何灾难 vs 动力学/语义);
    32 任务集自监督对(obs+chunk航点 → 真值未来帧/物体状态/结局);
    DT-G1 反事实失败合成(推偏/碰撞/掉落, 标签精确); 混合训练集;

T2. WV 训练与评测(E108, P0 主线):
    GRU/Transformer(<15M) + 失败概率头;
    CE(outcome) + 嵌入/状态回归; τ_f/τ_d 扫参;
    门 A139: 运动学不可见子集再拦 ≥25% / 误杀 <5% / 端到端 +2pp;

T3. HIA 标定与评测(E110/E111):
    DT 推子场景: 预警命中率/提前量 → r 与 k 扫参;
    200 段标注: 归因 F1 门; 响应三级接入消融; 门 A141/A142;

T4. RC 提取与评测(E112):
    双臂族 T_rel^* 提取(按族中位数+容忍带); 回放消融; 门 A143/A146;

T5. WO 回放验证(E109, P2 条件): 32k 回放一致性对比; 门 A140; R-INF-3 前置;

T6. 继承: E97/E98(TMoE)、E100/E101(FSP/OBJ-Anchor)、E103/E104(VIC/DT)、E105(TDE)。
```

### 在线阶段(Python伪代码)

```python
def get_action_step(obs):                          # T_a=1(声明1, 内部16 异步预取)
    chunk = prefetch.pop_or_wait()
    if gate_verdict(chunk, obs) == REJECT:         # 定义 45: 快路+慢路双通道
        chunk = requery_with_gate(obs)             # 限额 2 次/episode
    u = chunk.consume_one()
    stage, conf, gamma_bi = dcp_monitor.update(obs)
    tde = tde_detector.update(obs, u)              # 定义 44(继承)
    hia.update(obs)                                # 定义 46: 检测/传播/预警/归因
    if hia.warn:
        apply_response(hia.level)                  # 降速 / 增握(VIC刚度+) / 暂停保持
    if hia.attr_new == 'human':                    # 干扰归因→重锚定+重规划
        g_star = obj_anchor.reanchor(obs)
        chunk = vla_requery(obs)
    sigma = 'contact' if (tde and conf > tau) else stage
    if stage in SERVO_STAGES and conf > tau_conf:
        e, e_dot = vic_state.update(obs, u)
        Ks, Kd = stiffness_schedule(sigma, hia.level)
        v = Ks * e + Kd * e_dot                    # 速度形式阻抗律
        if gamma_bi:                               # 定义 47: 双臂相对位姿弹簧
            v += project_rel(K_rel * rel_err(obs)) # 幅值限幅 ≤ u_rel_max
        u = rate_limit(u + v * DT, V_MAX)
        if conflict(u, chunk) > 3:
            servo_suspend(); chunk = vla_requery(obs)
    if dcp_monitor.stalled() and not tde.contact:
        chunk = vla_requery(obs)
    if tde.slip_event:
        schedule_regrasp()
    return wrap(u, gripper=chunk.gripper_now)      # meta.token 每步(F168)

def gate_verdict(chunk, obs):                      # 定义 45: 异步, 快路<5ms 慢路<15ms
    if fast_kinematic_check(chunk):                # R32 定义 43: FK+碰撞/离桌/掉落
        return REJECT
    z_hat, s_fail = wv.forward(obs, chunk.ee_waypoints(), lang)   # <15M GRU
    if s_fail > TAU_F and dist(z_hat.obj, anchor_z) > TAU_D:
        return REJECT                              # 运动学不可见失败(打滑/插错/抓错/过压)
    return PASS

def wv_train(mixed):                               # T2: 自监督 + DT 反事实
    for ep in mixed.stream():
        L = CE(head(ep.chunk, ep.obs), ep.outcome) \
          + LAM * mse(head.z_hat(ep), ep.z_gt)
        L.backward()
```

---

## 3. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| 失败分类学+数据准备(E108 前置) | ≈0.5 GPU·天 | E106 失败集重分层;DT 反事实复用 DT-G1 |
| WV 训练+评测(E108) | ≈2.0 GPU·天 | <15M 骨干;32 任务集自监督+反事实 |
| HIA 标定+归因评测(E110/E111) | ≈0.7 GPU·天 + 1.0 人日 | 检测器现成;DT 推子场景调参 |
| RC 提取+回放消融(E112) | ≈0.2 GPU·天 | 零训练,纯几何 |
| WO 回放验证(E109,P2) | ≈0.5 GPU·天 | 仅回放;条件冻结门 |
| 八组件阶梯(E113) | ≈2.0 GPU·天 | 与 E107 合并执行 |
| 部署推理 | WV <15ms(异步)/HIA <8ms/步/RC <1ms | P99<200ms 预算内(F168/A144) |
| 参数/显存 | <3.2B + <300M | +WV 16M+WO 解码 10M(HIA/RC 无参数) |
| R33 新增总算力 | ≈5.9 GPU·天 | 共享 DT-G1/VIC/DINOv2 checkpoint;P0 主线 ≈2.5 |

---

## 4. 正确性论证

- **命题 104(WV 慢路期望收益条件)**:$\Delta E_2\ge\eta_2 p_{inv}\bar r-\varepsilon_2(1-p_{inv})(1-\bar r^{bad})$,当 $\eta_2/\varepsilon_2>\frac{(1-p_{inv})(1-\bar r^{bad})}{p_{inv}\bar r}$ 时为正;与命题 103(快路)失败类不交、独立叠加;慢路双判据高置信触发使 $\varepsilon_2$ 有结构上界。实测门 E108:再拦 ≥25%/误杀 <5%/+2pp。
- **命题 105(HIA 预警价值条件)**:Kalman 常速传播误差 $\|\hat p_{hand}(t{+}\Delta)-p_{hand}\|\le\frac{a_{max}\Delta^2}{2}+\sigma_{det}$;预警有效 ⟺ $\Delta\ge\Delta_{min}=t_{resp}+d_{slow}/v_{hand}^{max}$;取 $r$ 覆盖预测误差 95 分位则漏报 ≤5%,持续 $k$ 步滤波压误报;归因充分性:EE 在场(<δ)且无 TDE 打滑时,位移只能由夹爪接触传导产生——own 判定在 δ-邻域内充分,human 误差上界由 δ 与 TDE 漏检率给出。实测门 E110/E111。
- **命题 106(RC 与 VIC 双时间尺度不干涉)**:RC 收敛时间常数 ≥10× VIC($K_{rel}<1/(10\tau_{VIC})$+限幅);奇异摄动标准结论:快子系统(VIC,ISS 继承命题 100)在慢变量准静态下稳定,慢子系统 $\dot e_{rel}\approx-J^\top K_{rel}e_{rel}+O(\varepsilon)$ 收敛——无干涉;单臂族 $\gamma_{bi}=0$ 严格关闭,静态门 A146 ±1pp 有保证。实测门 E112。
- **命题 107(WO 离线可判定性)**:回放中 $\Delta_{wo}=\mathbb E[\|a(pred)-a^*\|-\|a(stale)-a^*\|]$ 完全可离线度量——上线决策不需真机试错;OOD 风险由置信门+回退兜底。实测门 E109。
- 继承:命题 96–103(TMoE/SRP→VIC/FSP/OBJ-Anchor/GATE/DT/TDE)全部继承。

---

## 5. 实验设计(E108–E113,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E108 | 失败分类学+WV 训练+拦截/误杀/端到端(2.0 GPU·天) | 学习型前瞻门(P0) | 再拦 ≥25%(运动学不可见子集);误杀 <5%;+2pp(A139) |
| E109 | WO 回放一致性验证(0.5 GPU·天) | 观测前瞻可行性(P2 条件) | 一致性 ≥ 陈旧 obs(A140);不过→条件冻结 |
| E110 | HIA 预警标定:DT 推子场景+响应消融(0.4 GPU·天) | 干扰维度主动化 | 命中 ≥70%(提前 ≥0.3s);干扰维度 +3pp(A141) |
| E111 | 变更归因:200 段标注+重锚定消融(0.3 GPU·天) | 归因触发恢复 | F1>0.8;受扰恢复率 +5pp(A142) |
| E112 | RC 双臂族回放消融(0.2 GPU·天) | 相对位姿协调 | 双臂族 +3pp;单臂族 −0.5pp 内;静态 ±1pp(A143/A146) |
| E113 | 八组件阶梯(2.0 GPU·天,与 E107 合并) | 叠加性与证据链 | 单调不减;总叠加 ≥+8pp(A145) |

优先级:E108 P0 主线(失败分类学先行);E110/E111/E112 P1(DT 场景与标注先行);E109 P2 条件(回放门+R-INF-3);E113 汇总入 C4b 定稿。

---

## 6. 风险登记簿 v33(增量,继承 R32)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-WV-1 失败样本稀缺 | 慢路拦截不足 | DT 反事实+失败重加权;门 E108 |
| R-WV-2 慢路误杀 | 成功率反噬 | 双判据高置信+快路优先+抽检;退路:关慢路=R32 GATE |
| R-WV-3 嵌入预测失配 | 判据失效 | 物体状态级为主;退路:仅快路 |
| R-HIA-1 误检 | 误暂停 | 双相机一致性+时序滤波;退路:仅归因 |
| R-HIA-2 预警过敏 | 步骤分下降 | 走廊半径+持续 k 步+E110 扫参;暂停仅 transport 前 |
| R-HIA-3 归因混淆 | 重锚定误触发 | TDE 旁证+δ 邻域+限额;退路:仅统计 |
| R-RC-1 T_rel^* 方差 | 弹簧方向错 | 族中位数+容忍带;门 E112 |
| R-RC-2 与 VIC 干涉 | 双臂抖振 | K_rel 小增益+时间尺度分离;退路:γ_bi=0 |
| R-WO-1 预测帧 OOD | VLA 输出退化 | 置信门+回退;仅回放先行 |
| R-WO-2 合规不确定 | 提测资格 | R-INF-3 前置;默认仅离线 |
| 继承 R32 | — | R-DT/VIC/TDE/GATE/TMOE/FSP/OBJ/COMB-1、R-INF-2/3 全部继承 |

---

## 7. 创新点清单 v33(状态变更表)

| 条目 | 状态 | 变更说明 |
|---|---|---|
| **I-64 WV 学习型前瞻门** | **新增 P0(本轮押注)** | GATE 升级双通道:几何快路(R32 原样)+学习慢路(前向预测+失败概率+锚定偏差);吸收 I-62 用途之三 |
| **I-65 HIA 干扰前瞻与归因** | **新增 P1** | 手部预测+走廊预警三级响应+own/human 归因→重锚定;人为干扰维度主动化 |
| **I-66 RC 相对位姿协调器** | **新增 P1** | 双臂族 se3 弹簧挂载 VIC;零学习;单臂族严格关闭 |
| **I-67 WO 观测前瞻替换** | **新增 P2(条件冻结门)** | WM4VLA 接口原生版;R-INF-3 前置,默认仅离线 |
| I-62 DT-G1 | 增量更新 | 用途之三 GATE 移交 I-64;新增反事实合成(④)与 HIA 调参场(⑤) |
| I-61 VIC | 增量更新 | +RC 挂载点(定义 42 增补);退路不变 |
| I-63 TDE | 增量更新 | +归因旁证职责 |
| I-60 OBJ-Anchor | 增量更新 | +三消费者:WV 锚 z*_anchor/HIA 台账/RC T*_rel |
| I-58 TMoE | 增量更新 | 族映射换实名任务表(F178),口径不变 |
| I-53 内部评测协议 | 增量更新 | +失败分类学(几何 vs 动力学/语义)口径 |
| I-61 之外 R30/R31 全部 | 继承不变 | SAR/DCP/DFW/AWR/FSP;E91–E107 不变 |

**清单总量**:活跃 **55**(P0 12,P1 40,P2 3)+ 冻结 4 + I-59(已升级并入)+ I-67(条件冻结门)。

---

## 8. 本轮结论

**一句话押注**:押注「WV-GATE+HIA」——把 R32 运动学预验证升级为「几何快路+学习型前瞻慢路」双通道(专拦运动学不可见的动力学/语义失败),把人为干扰从被动鲁棒升级为「预测-归因-响应」主动闭环,RC 零学习补齐双臂族;全部落在声明式接口合法间隙,新增 <6 GPU·天,五层共用基建、可分别成文。

**最大风险**:WV 失败样本稀缺(门=E108 再拦 ≥25%,拒绝则慢路降级);HIA 误报暂停(暂停仅 transport 前+E110 扫参先行);WO 合规(R-INF-3 未确认仅离线)。**可观测前兆**:E108 再拦 <10%;E110 命中 <50%;E112 单臂族 −1pp;E109 一致性反向。退路:慢路关闭=R32 GATE、HIA 退化仅归因、RC 严格关闭——R30/R31/R32 主线全部独立成立。

**信息来源**(检索日期均为 2026-12-11):
- 接口 v2 复核:https://github.com/unitreerobotics/unibot_submission(2 commits,push 2026-08-21,edd0a1c9——F168 继续成立)
- **挑战数据集 collection**:https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset(32 数据集一一对应 32 任务实测;样例 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ZipUp:gated=False、100K<n<1M、video+timeseries、2026-10-14)
- 官网(浏览器 UA):https://unibot.unitree.com/leaderboard.html(内嵌脚本注释实测:真实榜单被「即将公开」遮罩+随机占位)、/challenges.html(32 任务/32000 eps/169h 实测)、/runs.html、/profile.html(预约时段计分测试实测)
- WM4VLA:https://arxiv.org/abs/2612.17132;AnyWM:https://arxiv.org/abs/2612.11135;GraphGit:https://arxiv.org/abs/2612.13192(摘要均实测);RoboAct-WorldVLA:https://arxiv.org/abs/2612.12818;Bridge-WAM:https://arxiv.org/abs/2612.10340(arXiv API 2026-12 列表实测)
- 共享自主:https://arxiv.org/abs/2607.17323(摘要实测);2601.23285、2603.08122(arXiv API 实测)
- 官方基础设施:https://github.com/unitreerobotics/unifolm-decoupled-wbt(README 实测)、https://github.com/unitreerobotics/unitree_robotskills(README 实测)
- HF 数据面:https://huggingface.co/api/datasets?author=unitreerobotics(454 repos;_Sim×3 实名)
- 榜首 <30% 仍为用户口径(F152),官网榜单未公开无数值
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V3-RL33 参赛创新研究(灵感循环 R33 · 末端执行器控制 / 人机协作 / 世界模型)· session v4 · 第 33 轮

**本轮随机灵感词**:末端执行器控制、人机协作、世界模型
**上一轮基础**:UB-V3-RL32(灵感词:无刷电机/阻抗控制/MuJoCo)。事实库 F1–F174、痛点 P-1~P-112、清单 I-1~I-63(活跃 51:P0 11/P1 38/P2 2,冻结 4,I-59 已升级并入 I-61)、假设 A1–A138、协议 E0–E107、风险登记簿全部继承;本轮做「反射层→前瞻层」的深化与修剪。

**轮次编号说明**:任务模板称「第 1 轮」,但状态文件已继承 32 轮事实库(F1–F174)与「迭代优先深化与修剪、不推倒重来」原则,本轮按 **R33** 延续编号,不重置锚点。

**本轮核心洞察**:
1. **F178 一次性解决两轮悬置:32 任务清单完全实名**。HF collection `unitreerobotics/unibot-v1-challenge-dataset` 实测恰含 **32 个公开数据集**与 32 任务一一对应(ArrangePlates/ArrangeTestTubes/ColorArrangement/ConveyorSorting/DisconnectEthernet/FoldTowel/FruitCollection/FruitSorting/HangCup/OrganizeBookshelf/OrganizePencilCase/OrganizeStationery/OrganizeTools/PackBag/PackDoll/PackPhone/PaperCupStacking/PickOutBatteries/PlacePhotoFrame/PlugCharger/PlugInEthernet/PourOutMedicine/RemovePinnedNote/SpellRobot/StackBowls/StoreCups/StoreEarphones/StorePaddle/SyringeWaterTransfer/ToolboxStorage/Unlock/ZipUp);单集样例 ZipUp:gated=False、100K<n<1M rows、video+timeseries+tabular、lastModified 2026-10-14。R31「确认主数据集实名」待办关闭(「unibot-v1-challenge」单仓 401 因该名不存在,真实形态=collection)。由此:①TMoE 八族的族映射可从猜测转为实名驱动(接触丰富族 ZipUp/PlugCharger/PlugInEthernet/DisconnectEthernet/Unlock/SyringeWaterTransfer/ToolboxStorage 等,双臂协调族 FoldTowel/SyringeWaterTransfer/HangCup/PackBag/StackBowls 等);②R32 接触类 VIC 的 5 任务假设清单可替换为实名清单;③32k/32 任务/169h 官网口径与数据面互相印证(F181)。
2. **灵感词「世界模型」正中 2026-12 学术爆点,且与 R32 GATE 形成天然升级路径(F176)**:arXiv 实测 14 篇 WM×VLA 新作——WM4VLA(2612.17132:异步 chunk 的「陈旧观测规划-执行时观测」错位,WM 先预测执行时观测再规划)、AnyWM(2612.11135:**独立 WM 只读 VLA 输出轨迹+场景演化,不改 VLA 再生成动作**,Trajectory Intent Decomposer)、GraphGit(2612.13192:版本化场景图,typed commit 记录每次变更**由机器人还是人**造成,WM 预测写成与图同构的「可检验」形式)、RoboAct-WorldVLA(2612.12818)、Bridge-WAM(2612.10340)。方向已有原型,但全部假设「可改 VLA 内部或持有执行器」;UniBot 接口(声明式 get_action/每次 chunk 顺序执行至下次调用)下,**「chunk 执行前预判失败」这一层无人落地**——R32 的 GATE 是运动学保守检查(只拦碰撞/离桌/掉落),拦不住打滑掉落、插错孔、抓错目标、过度挤压这类「几何可行但物理失败」;学习型前瞻通道(WV)是 I-62 的直系升级而非新开战场。
3. **灵感词「人机协作」在本赛制的唯一合法落点是「人为干扰维度」的主动化(F177/F179)**:评测无人在环协作,第五泛化维度就是人为干扰——社区共享自主(2607.17323:VLM grounding+MPC 辅助遥操)不适用;GraphGit 的「变更归因」思想可轻量化:高相机手部检测+Kalman 短时程预测(HIA 预警)→降速/增握/暂停;物体位移时按「EE 是否在场+TDE 旁证」归因自己/外力→外力归因触发 OBJ-Anchor 重锚定+DCP 重规划。R32 的 DT「简化人手推子」DR 从训练增强升级为 HIA 的标注与调参场——孪生投资二次变现。现有防御(TMoE 干涉图谱=静态先验、DT 推子=训练分布)全部是被动鲁棒,无推理时预测与归因。
4. **灵感词「末端执行器控制」指向 VIC 的双臂盲区(F168/F178)**:接口 EE 模式天然以 6 维 EE×2 为动作空间,R32 VIC 逐臂独立修正;但实名任务表中 FoldTowel/SyringeWaterTransfer/HangCup/StackBowls/PackBag 等双臂任务的成败在**相对位姿**(折叠张力、吊挂对齐、双碗同轴),单臂各自收敛可能互相拉扯。RC(相对位姿协调器):双臂族下给两臂 VIC 修正叠加 K_rel·log(T_rel^*·T_rel^-1) 的雅可比投影分量(零学习、纯几何、幅值限幅、单臂族严格关闭),时间尺度与 VIC 分离(快:单臂伺服,慢:相对整流)。

**本轮新增结构**:
- **WV(WM-GATE 学习型前瞻门)**:GATE 升级为「几何快路(R32 不变,毫秒级)+学习慢路」双通道——紧凑前向预测器 f_θ(chunk 航点, obs, ℓ)→未来 4–8 步腕部观测嵌入/物体状态增量+失败概率头;REJECT 条件=快路命中 ∨ (s_fail>τ_f ∧ 与 OBJ-Anchor 期望末端状态偏差>τ_d);训练=32 任务集自监督+DT-G1 反事实失败合成;异步流水线与限额继承。
- **HIA(人机干扰前瞻与归因)**:手部检测(现成检测器,每 N 步)+Kalman 常速传播(0.5–1s)→走廊相交预警→降速/增握/暂停保持;变更归因台账(own/human)→human 触发重锚定+replan(限额继承)。
- **RC(相对位姿协调器)**:VIC 挂载点扩展(定义 42 增补),双臂族 se3 相对位姿弹簧,零学习。
- **WO(WM-obs 观测前瞻替换)[P2 探索]**:WM4VLA 思想的接口原生版——内部预取队列非空时,新 VLA 查询改提交 WM 预测的「执行时观测」(置信门+回退当前 obs);**合规前置 R-INF-3:需主办方确认输入图像允许预处理,未确认前仅离线研究**。
- 修剪:I-62 保留孪生本体,其「用途之三 GATE」移交 I-64(WV 吸收运动学检查为快路);I-61 保留并新增 RC 挂载点;I-63 TDE 保留,新增「归因旁证」职责;I-58/I-60 不变,归因台账挂 OBJ-Anchor;无冻结(WO 条件冻结门另记)。

**本轮新增假设(A139–A146)**:
- A139 WV 慢路在运动学快路之上,对运动学不可见失败(打滑掉落/插错/抓错/过压)再拦截 ≥25%,端到端 +2pp,误杀 <5%(E108)
- A140 WO 离线回放门:预测 obs 查询的动作与真值后续动作一致性 ≥ 陈旧 obs 查询(仅回放门,不设真机门;不过则 P2 冻结)(E109)
- A141 HIA 手部预警命中率(提前 ≥0.3s)≥70%,人为干扰维度成功率 +3pp(E110)
- A142 变更归因 F1>0.8(人工挪动 vs 自碰,标注 200 段),归因触发重锚定使受扰 episode 恢复率 +5pp(E111)
- A143 RC 双臂族 +3pp,单臂族 −0.5pp 内,静态门 ±1pp(E112)
- A144 全链路延迟预算保持:WV 头 <15ms(异步)、HIA <8ms/步、RC <1ms,T_a=1 端到端 P99<200ms(E95 口径复测)
- A145 八组件阶梯(R30 底座→+TMoE→+VIC→+OBJ-Anchor→+FSP→+GATE/WV→+HIA→+RC)单调不减,总叠加 ≥+8pp(E113)
- A146 推理层增量静态无害:WV/HIA/RC 全开对 32 任务静态回放 ±1pp(继承 A128/A136 口径,E113 内复测)

## 0. 本轮方法

1. **增量核实(R33 外部核查,检索日期 2026-12-11)**——
   **F175 接口仓库复核**:github.com/unitreerobotics/unibot_submission 实测 7 stars/6 forks/2 commits,最新 push 2026-08-21T14:23Z(edd0a1c9「version 2, support observation-based frame-skipping stacking…」)——**与 R32 F168 逐项一致,接口 v2 无变更**;T_a=1 流式、跳帧堆叠、image_resize、双 token 校验继续成立,本轮全部沿用。
   **F176 世界模型×VLA 前沿爆发**:arXiv API 实测 2026-12 上旬 14 篇——**WM4VLA(2612.17132「Real-Time VLAs with World Model Foresight」)**:异步 action chunking 使每个 chunk 基于**陈旧视觉观测**规划,造成「观测-执行错位」;WM 先预测执行时观测,VLA 再从预测观测规划下一 chunk——**正式确认 R32 P-106 时间盲区的学术化表述,并给出「WM 预测观测」解法原型(需改 VLA 推理管线)**;**AnyWM(2612.11135)**:独立 WM 仅读 VLA 输出轨迹+观测场景演化,再生成考虑物体未来位置的动作,**不改 VLA**——与本项目「外挂层」架构同型,目标场景为遮挡物体运动;**GraphGit(2612.13192)**:版本化场景图,typed commit 记录变更及**造成者(robot/person)**,WM 预测下一变更并转为可检验子目标——归因思想的直接来源;RoboAct-WorldVLA(2612.12818)、Bridge-WAM(2612.10340)、W-MoE(2612.11015)。**结论:「WM 作 VLA 外挂前瞻/校验」已验证为正确方向,但「chunk 执行前失败预判」层(结合声明式接口的 T_a 航点先验)未见同款**。
   **F177 共享自主前沿**:2607.17323(Open-Vocabulary Shared Autonomy:无穿戴 VLM grounding+可提示分割+GPU MPC 执行 EE 对准)、2601.23285(belief-policy 联合优化)、2603.08122(RL 增强遥操+MoE 灵巧手 VLA)——人机协作的当代形态是「人在环遥操辅助」,评测场景无人在环操作,仅「人为干扰」维度相关→HIA 落点确认。
   **F178 挑战数据集实名公开(本轮最重事实)**:HF collection **unitreerobotics/unibot-v1-challenge-dataset** 实测 **32 个数据集**与 32 任务一一对应(全列见核心洞察 1);样例 ZipUp:gated=False、size 100K<n<1M、modalities video+timeseries+tabular、lastModified 2026-10-14、2607 downloads;官网 challenges.html 实测「32 任务数/32000 演示样本/169 数据时长(小时)」「计分与排名:成功率与步骤分自动计算,结果实时反映到排行榜」——R31/F173 的 401 待办关闭;**实名任务表使 TMoE 八族映射、VIC 接触类清单、RC 双臂族清单全部可落地**。
   **F179 官网榜单真相修正**:浏览器 UA 下 leaderboard.html 返回 200(curl 裸 UA 为 567,EdgeOne 按 UA 过滤);页面内嵌脚本注释实测:"The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the 「排行榜即将公开」 overlay … it never unmasks anything"——**榜单 UI 完备(排名/模型/用户/平均成功率/步骤分/详情/分页/筛选)但数据未公开,当前为随机占位**;runs.html(全模型运行记录+评测视频)、profile.html(「计分测试:单次提测覆盖全部 32 任务,计入排行榜;排期表预约时段」)就绪。F160「Coming Soon」修正为「UI 上线、数据未开」;榜首 <30% 仍为用户口径(F152),官网无数值。
   **F180 官方基础设施扩张**:org repos 实测:**unifolm-decoupled-wbt**(G1 29-DoF 解耦全身遥操作,RL 控下肢/腰+双臂外接关节指令,服务 UnifoLM-WLA 数据生成,2026-12-11 push)、**unitree_robotskills**(官方技能库,16 skills,接 DeepSeek/Qwen/Claude/GPT)、unitree_sim_isaaclab(2026-12-10)、unitree_rl_mjlab(2026-12-10)——官方遥操作数据管线活跃,训练数据侧持续扩张;F164 官方模型线(UnifoLM-WLA/VLA)继续成立。
   **F182 HF 数据面复核**:author=unitreerobotics 共 454 repos(不变);3 个 _Sim 变体实名(StackRygBlock/PickPlaceCylinder/PickPlaceRedBlock)——官方自建仿真数据,佐证仿真通道正当性。
2. **动态交叉校准(保留/修剪)**——保留:R30 SAR/DCP/DFW/AWR(E91–E96)、R31 TMoE(E97/E98)/FSP/OBJ-Anchor(E100/E101)、R32 VIC(E104)/DT-G1(E103)/TDE(E105)/GATE(E106)、组合阶梯口径(E107)全部不动。移交:I-62 用途之三(GATE)并入 I-64 快路(I-62 保留孪生本体与 VIC 训练场/SL 压力测试两用途);I-63 TDE 新增「归因旁证」职责(HIA 台账用 TDE 区分自碰与外力)。扩展:I-61 VIC 新增 RC 挂载点(定义 42 增补,退路不变)。新增:I-64 WV、I-65 HIA、I-66 RC、I-67 WO(P2)。**无冻结**;WO 挂条件冻结门(A140 回放不过或 R-INF-3 未确认→不进提测配置)。活跃 51→**55**(P0 12,P1 40,P2 3)。
3. **深化**:I-64(GATE 的学习型升级,本轮押注)、I-65(人机干扰主动化)、I-66(双臂相对位姿)三条新增;I-53 内部评测协议增补「失败分类学:几何灾难 vs 动力学/语义失败」口径,E106 的失败集按此重分层,使 E108 的「运动学不可见失败」可度量;F178 实名任务表写入 I-58 TMoE 族映射(I-58 增量更新,口径不变)。
4. **修剪与合规**:主干哈希不变;WV/RC 为推理层增量、HIA 为推理层+离线调参增量、WO 仅离线;不动底座、不碰真机、无 eval 中途干预(WV/HIA/RC 均在两次 get_action 调用之间的声明接口合法异步/同步计算);**新增合规边界 R-INF-3:WO 涉及「提交的 obs 图像替换为预测图像」,需主办方确认输入预处理合法性,未确认前仅限离线研究与回放验证,不进提测配置**;仿真使用不涉及规则边界(R32 结论沿用);自采数据边界 R-INF-2 不变。

## 1. 新增痛点(P-113~P-116)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-113 chunk「规划时观测-执行时观测」错位** | F176(WM4VLA 论点)、F168(内部预取队列深 16 步) | VLA 在 t 时刻 obs 上规划的 chunk 在 t+k 执行,期间场景演化(物体被碰移/干扰物移动);R32 VIC 是「执行时纠偏」,对「规划时信息已过时」无解;队列越深错位越大 |
| **P-114 GATE 运动学门拦不住动力学/语义失败** | F176(AnyWM/GraphGit 可检验世界建模)、F178(插拔/挂放实名任务) | 打滑后掉落、插错孔位、抓错目标、过度挤压——几何上「可行」而物理上失败;E106 的拦截目标集不含此类,成功率天花板仍在 |
| **P-115 人为干扰防御被动且无归因** | F152(第五泛化维度)、F177(GraphGit 归因思想) | TMoE 干涉图谱=静态先验、DT 推子=训练分布增强;推理时对「手何时进入/往哪去」无预测、对「物体被挪动」无归因(自己碰的 vs 人挪的),重锚定时机与对象皆错 |
| **P-116 双臂任务相对位姿失配** | F178(双臂族实名)、F168(EE 模式 6 维×2) | FoldTowel/SyringeWaterTransfer/HangCup/StackBowls 等成败在相对位姿;VIC 逐臂独立修正可能单臂收敛而相对位姿破坏(拉扯/脱开) |

## 2. 动态交叉分析(保留/弃用与理由)

- **WV**:保留「双通道(几何快路+学习慢路)+失败概率头+锚定偏差判据+反事实训练」;弃用「端到端视频生成预测(延迟与算力不可行,嵌入级足够)」「在线自更新 WM(漂移风险,评测期禁)」「用 WM 直接改写动作(AnyWM 已做,但改写需二次校验,本轮只做门控,改写留 R34 探索)」「阻塞式慢路(挤压 P99,异步继承)」。
- **HIA**:保留「现成检测器+Kalman 常速传播+走廊预警+三级响应(降速/增握/暂停)+own/human 归因」;弃用「学习型手部轨迹预测(先看 Kalman 是否够用,DT 推子先验)」「骨骼关键点级建模(检测框级足够)」「暂停即冻结到底(仅 transport 前允许,超时恢复)」。
- **RC**:保留「se3 相对位姿弹簧+雅可比投影+幅值限幅+双臂族门控」;弃用「学习型协调头(数据不足,几何先行)」「全任务开启(单臂族必须严格关闭)」「力闭合约束(无 F/T,几何代理)」。
- **WO**:保留「队列深度感知+置信门+回退当前 obs+仅离线验证先行」;弃用「全帧生成式替换(嵌入/低分辨率优先)」「无条件替换(OOD 风险)」「未澄清即提测(R-INF-3)」。
- **继承修剪**:I-62→I-64 移交 GATE;I-61/I-63 增量扩展;无冻结;TMoE/FSP/OBJ-Anchor/SAR/DCP/DFW/AWR/VIC/DT-G1/TDE 全部保留。

## 3. 清单条目 I-64/I-65/I-66/I-67(七字段全录)

**I-64 WV(WM-GATE 学习型前瞻门,吸收 I-62 用途之三)** [P0,本轮押注]
- **动机**:P-113、P-114;F176(WM×VLA 前沿+可检验世界建模)、F178(插拔/挂放实名任务)、R32 E106 门(运动学拦截 ≥60%)之外的失败类。
- **与现有方案的差异**:WM4VLA 用 WM 预测观测喂 VLA(需改推理管线);AnyWM 用 WM 改写动作(需执行权);GraphGit 面向长时程记忆。本条把 WM 用作**chunk 执行前的失败预判门**:接口结构(T_a 航点下发前全部已知)+声明式异步间隙,使「预测-判定-重查询」完全落在合法间隙内;几何快路继承 GATE,学习慢路只增不替。
- **技术可行性**:输入=(腕部当前嵌入(DINOv2-small 复用)、T_a 个 EE 航点、语言 ℓ);输出=(未来 4–8 步腕部嵌入序列、物体状态增量、s_fail);骨干=轻量 GRU/Transformer(<15M,序列短);失败概率头=二元(以 episode 结局为标签);判据=s_fail>τ_f ∧ d(ẑ_obj, z*_anchor)>τ_d(OBJ-Anchor 期望末端状态,继承定义 41);训练数据=32 任务集自监督(chunk→真值未来)+DT-G1 反事实(注入推偏/碰撞/掉落,标签精确);异步流水线、前 2 步放行、限额 2 次/episode 全部继承。
- **所需资源**:数据=官方 32 任务集(公开,F178)+DT-G1 反事实合成;算力=WV 训练 1.5 GPU·天+E108 评测 0.5;模型增量 <16M;部署显存 +<0.5GB。
- **落地步骤**:S1 失败分类学重分层 E106 失败集(几何 vs 动力学/语义)→S2 WV 骨干+头实现→S3 32 任务集自监督训练→S4 DT 反事实增广+混合训练→S5 拦截/误杀/端到端评测(E108)→S6 接入 GATE 双通道(快路优先,慢路仅增量拦截)。
- **风险**:R-WV-1 失败样本稀缺(32k 偏成功)→DT 反事实+失败 episode 重加权;R-WV-2 误杀反噬→高置信阈值+快路优先+人工抽检;R-WV-3 嵌入预测失配→物体状态级判据为主、嵌入为辅;退路:关闭慢路=严格退回 R32 GATE。

**I-65 HIA(人机干扰前瞻与归因)** [P1]
- **动机**:P-115;F152(干扰维度)、F177(GraphGit 归因)、F180(官方遥操作管线活跃,人手形态与 DT 推子一致性可控)。
- **与现有方案的差异**:社区共享自主服务「人在环辅助」,GraphGit 归因服务于长时程记忆;本条把归因+预测压缩为**干扰维度的推理时防御**:预测(手去哪)×归因(谁动的)×响应(降速/增握/暂停/重锚定),全部复用现有组件(高相机、TDE、OBJ-Anchor、DCP、DT 推子场景),零新传感、零底座改动。
- **技术可行性**:检测=现成人手检测器(高相机×2,每 N=5 步检测一次,间隔 Kalman 常速传播);预警=预测位置与 EE/目标走廊相交持续 k 步;响应=rate_limit 收紧(降速)/VIC 刚度上调一档(增握)/暂停保持(仅 transport 前,超时 0.5s 恢复);归因=Δo_obj>ε 时,own if (min_dist(EE_{t−k:t}, obj)<δ ∧ ¬TDE.slip) else human;human→OBJ-Anchor 重锚定 g*+DCP replan(每 episode 限额继承)。
- **所需资源**:数据=DT-G1 推子场景(调参)+32 任务集真值轨迹(误报基线)+人工标注 200 段(E110/E111);算力 0.7 GPU·天;人力 1.0 天标注。
- **落地步骤**:S1 检测+传播链路冒烟→S2 DT 推子场景预警标定(命中率/提前量)→S3 归因规则+200 段标注评测(F1 门)→S4 响应策略接入与消融(E110/E111)。
- **风险**:R-HIA-1 影子/机械爪误检→双相机一致性+时序滤波;R-HIA-2 预警过敏感频繁暂停伤步骤分→走廊半径+持续 k 步+E110 扫参;R-HIA-3 归因混淆(手与 EE 同时在场)→TDE 旁证+δ 邻域;退路:只保留归因触发重锚定(去掉暂停)。

**I-66 RC(双手相对位姿协调器)** [P1]
- **动机**:P-116;F178(双臂族实名)、F168(EE 模式动作空间)、F177(2607.17323 的 EE 约束执行模式)。
- **与现有方案的差异**:VIC 逐臂独立;共享自主的 MPC 在执行层约束 EE 但面向遥操;本条以**演示锚定的相对位姿**为参考,在 VIC 修正上叠加相对位姿弹簧(几何、零学习、单臂族严格关闭),与 VIC 构成快慢时间尺度分离。
- **技术可行性**:T_rel=(EE_R)^-1·EE_L;e_rel=log(T_rel^*·T_rel^-1)∈R^6;双臂族(γ_bi,DCP 判定)下 u_L+=P_L(K_rel·e_rel)、u_R+=P_R(K_rel·e_rel)(雅可比投影),幅值限幅 ‖·‖≤u_rel_max;T_rel^* 取 OBJ-Anchor 演示锚定值;<1ms 纯几何。
- **所需资源**:数据=32 任务集双臂族演示锚定(T_rel^* 提取);算力 0.2 GPU·天(回放评测);无训练。
- **落地步骤**:S1 双臂族 T_rel^* 提取与统计→S2 RC 实现与限幅→S3 双臂族回放消融(E112)→S4 接入 VIC 挂载点(定义 42 增补)。
- **风险**:R-RC-1 T_rel^* 演示间方差大→按族取中位数+容忍带;R-RC-2 与 VIC 互相干扰→K_rel 小增益+时间尺度分离(命题 106);退路:γ_bi=0 严格关闭=VIC 原样。

**I-67 WO(WM-obs 观测前瞻替换)** [P2,条件冻结门]
- **动机**:P-113;F176(WM4VLA 原型)、F168(队列深度可测、obs 提交可控)。
- **与现有方案的差异**:WM4VLA 需把 WM 接进 VLA 推理管线;本条利用接口自由度——**提交给 get_action 的 obs 图像由我方准备**,队列非空时改提交 WM 预测的「执行时观测」(低分辨率/嵌入引导重建),置信门+回退。
- **技术可行性**:复用 WV 的前向预测器(嵌入级)+轻量解码(预测帧);触发=队列深度>0 ∧ 预测置信>τ;否则提交当前 obs。
- **所需资源**:算力 0.5 GPU·天(回放验证);模型=解码器 <10M。
- **落地步骤**:S1 32k 回放:对比「当前 obs vs 预测 obs」查询动作与真值后续动作一致性(E109)→S2 仅回放门通过且 R-INF-3 确认后才进入提测配置。
- **风险**:R-WO-1 预测帧 OOD 伤 VLA 输出→置信门+回退;R-WO-2 合规不确定→R-INF-3 前置,默认仅离线。

## 4. 形式化定义

### 定义 45(学习型前瞻门 WV-GATE)——新增,吸收 R32 定义 43 之 GATE

| 符号 | 含义 | 备注 |
|---|---|---|
| $W(c)=\{w_1..w_{T_a}\}$ | chunk EE 航点 | 下发前全部已知(F168) |
| $f_\theta:(\bar o_t,W(c),\ell)\to(\hat z_{t+1:t+T_a},\hat s_{fail})$ | 前向预测器 | $\hat z$=腕部嵌入/物体状态增量序列;$\bar o$=DINOv2 复用 |
| $\mathrm{GATE}_{fast}(c)$ | 几何快路 | R32 定义 43 原样:FK+碰撞/离桌/掉落,毫秒级 |
| $\mathrm{GATE}_{slow}(c)=\mathbb{1}[s_{fail}>\tau_f\wedge d(\hat z_{obj},z^*_{anchor})>\tau_d]$ | 学习慢路 | $z^*_{anchor}$:OBJ-Anchor 期望末端状态(定义 41) |
| $\mathrm{GATE}(c)=\mathrm{REJECT}\iff \mathrm{fast}\vee\mathrm{slow}$ | 双通道判定 | 快路优先;慢路只增不替 |
| 异步流水线 | 继承 | 前 2 步放行;REJECT→requery 限额 2/episode |
| 训练 | $\mathcal L=\mathrm{CE}(\mathrm{outcome})+\lambda\|\hat z-z_{gt}\|^2$ | 数据=32 任务集自监督+DT 反事实 |
| 退路 | $\mathrm{slow}\equiv\bot$ | 严格退回 R32 GATE |

### 定义 46(干扰前瞻与归因 HIA)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $b_t=\mathrm{det}(I^{high}_t)$ | 手部检测 | 高相机×2;每 N 步检测,间隔 Kalman 常速传播 |
| $\mathrm{warn}(t)=\mathbb{1}[\mathrm{dist}(\hat p_{hand}(t+\Delta),\mathrm{corridor})<r]^{\wedge k}$ | 走廊预警 | $\mathrm{corridor}$=EE→目标物连线带 |
| 响应 | 降速/增握/暂停保持 | 三级;暂停仅 transport 前,超时 0.5s 恢复 |
| $\mathrm{attr}(t)=\mathrm{own}$ if $\min_{s\in[t-k:t]}\mathrm{dist}(\mathrm{EE}(s),p_{obj})<\delta\wedge\neg\mathrm{TDE.slip}$ else $\mathrm{human}$ | 变更归因 | 触发条件 $\Delta o_{obj}>\epsilon$;TDE 作旁证 |
| human 归因→动作 | $g^*$ 重锚定+DCP replan | OBJ-Anchor 刷新;限额继承 |

### 定义 47(相对位姿协调器 RC)——新增,定义 42 增补

| 符号 | 含义 | 备注 |
|---|---|---|
| $T_{rel}=(\mathrm{EE}_R)^{-1}\mathrm{EE}_L$ | 左相对右位姿 | EE 模式原生(F168) |
| $e_{rel}=\log(T^*_{rel}\cdot T^{-1}_{rel})\in\mathbb R^6$ | 相对位姿误差 | $T^*_{rel}$:演示锚定(OBJ-Anchor),按族取中位数 |
| $u_{L/R}\mathrel{+}=P_{L/R}(K_{rel}\,e_{rel})$ | 投影弹簧 | $P$:雅可比投影;幅值限幅 $\le u_{rel}^{max}$ |
| $\gamma_{bi}$ | 双臂族门控 | DCP 判定;$\gamma_{bi}=0$ 严格关闭 |
| 时间尺度 | 快:VIC 单臂;慢:RC 相对 | 奇异摄动分离(命题 106) |

### 定义 42(VIC)/43(DT-G1)/44(TDE)/38/40/41 与 35–37、29–31——继承

全部继承;变更:I-62 定义 43 的 GATE 移交定义 45 快路;I-63 TDE 新增「归因旁证」;I-58 TMoE 族映射换实名任务表(F178);I-60 OBJ-Anchor 新增「归因台账+WO 期望状态」消费者。

## 5. 算法步骤

### 离线阶段

```
T1. 失败分类学与数据准备(E108 前置):
    E106 失败集重分层(几何灾难 vs 动力学/语义失败);
    32 任务集自监督对(当前 obs+chunk 航点 → 真值未来帧/物体状态/结局);
    DT-G1 反事实失败合成(推偏/碰撞/掉落,标签精确);混合训练集;

T2. WV 训练与评测(E108):
    GRU/Transformer(<15M) 前向预测器+失败概率头;
    CE(outcome)+嵌入/状态回归联合训练;阈值 τ_f/τ_d 扫参;
    拦截率(运动学不可见失败子集)/误杀率(成功集)/端到端;门 A139;

T3. HIA 标定与评测(E110/E111):
    DT 推子场景:预警命中率/提前量曲线 → 走廊半径 r 与持续 k 扫参;
    200 段标注:归因 F1 门;响应策略(降速/增握/暂停)接入消融;门 A141/A142;

T4. RC 提取与评测(E112):
    双臂族演示 T_rel^* 提取(按族中位数+容忍带);
    回放消融:双臂族 +3pp 门,单臂族关闭验证 ±0.5pp;门 A143;

T5. WO 回放验证(E109,P2 条件):
    32k 回放:当前 obs vs 预测 obs 查询动作一致性;门 A140;
    仅当通过且 R-INF-3 确认后进入提测配置,否则标记条件冻结;

T6. 继承:E97/E98(TMoE)、E100/E101(FSP/OBJ-Anchor)、E103/E104(VIC/DT)、E105(TDE)不变。
```

### 在线阶段(Python伪代码)

```python
def get_action_step(obs):                          # T_a=1(声明1, 内部16 异步预取)
    chunk = prefetch.pop_or_wait()
    v = gate.verdict(chunk)                        # 定义 45:快路(几何)+慢路(学习)双通道
    if v == REJECT:
        chunk = requery_with_gate(obs)             # 限额 2 次/episode
    u = chunk.consume_one()
    stage, conf, gamma_bi = dcp_monitor.update(obs)
    tde = tde_detector.update(obs, u)              # 定义 44(继承)
    hia.update(obs)                                # 定义 46:检测/传播/预警/归因
    if hia.warn:                                   # 干扰预警三级响应
        apply_response(hia.level)                  # 降速(rate收紧)/增握(VIC刚度+)/暂停保持
    if hia.attr_new == 'human':                    # 变更归因→重锚定
        g_star = obj_anchor.reanchor(obs); chunk = vla_requery(obs)
    sigma = 'contact' if (tde and conf > tau) else stage
    if stage in SERVO_STAGES and conf > tau_conf:
        e, e_dot = vic_state.update(obs, u)
        Ks, Kd = stiffness_schedule(sigma, hia.level)   # HIA 增握=刚度上调一档
        v = Ks * e + Kd * e_dot
        if gamma_bi:                               # 定义 47:双臂族相对位姿弹簧
            v += project_rel(K_rel * rel_err(obs)) # 幅值限幅 ≤ u_rel_max
        u = rate_limit(u + v * DT, V_MAX)
        if conflict(u, chunk) > 3:
            servo_suspend(); chunk = vla_requery(obs)
    if dcp_monitor.stalled() and not tde.contact:
        chunk = vla_requery(obs)
    if tde.slip_event:
        schedule_regrasp()
    return wrap(u, gripper=chunk.gripper_now)

def gate_verdict(chunk, obs):                      # 定义 45:异步,CPU/GPU 轻量
    if fast_kinematic_check(chunk):  return REJECT # R32 定义 43 原样,毫秒级
    z_hat, s_fail = wv.forward(obs, chunk.ee_waypoints(), lang)
    if s_fail > TAU_F and dist(z_hat.obj, anchor_z) > TAU_D:
        return REJECT                              # 运动学不可见失败
    return PASS

def wv_train(mixed):                               # T2:自监督+反事实
    for ep in mixed.stream():
        L += CE(head(ep.chunk, ep.obs), ep.outcome) \
           + LAM * mse(head.z_hat(ep), ep.z_gt)    # 嵌入/状态回归
```

## 6. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| 失败分类学+混合数据准备(E108 前置) | ≈0.5 GPU·天 | E106 失败集重分层;DT 反事实复用 DT-G1 管线 |
| WV 训练+评测(E108) | ≈2.0 GPU·天 | <15M 骨干;32 任务集自监督+反事实 |
| HIA 标定+归因评测(E110/E111) | ≈0.7 GPU·天 + 1.0 人日 | 检测器现成;DT 推子场景调参 |
| RC 提取+回放消融(E112) | ≈0.2 GPU·天 | 零训练,纯几何 |
| WO 回放验证(E109,P2) | ≈0.5 GPU·天 | 仅回放,条件冻结门 |
| 八组件阶梯(E113) | ≈2.0 GPU·天 | 与 E107 合并执行 |
| 部署推理 | WV <15ms(异步);HIA <8ms/步;RC <1ms | P99<200ms 预算内(F168/A144) |
| 参数/显存 | <3.2B + <300M | +WV 16M+WO 解码 10M(HIA/RC 无参数) |
| R33 新增总算力 | ≈5.9 GPU·天 | 与 R32 共享 DT-G1/VIC/DINOv2 checkpoint;P0 主线 ≈2.5 |

## 7. 正确性论证

- **命题 104(WV 慢路的期望收益条件)**:设运动学不可见失败率 $p_{inv}$、慢路拦截率 $\eta_2$、误杀率 $\varepsilon_2$、重查询后成功概率 $\bar r$;期望成功率变化 $\Delta E_2\ge\eta_2 p_{inv}\bar r-\varepsilon_2(1-p_{inv})(1-\bar r^{bad})$;当 $\eta_2/\varepsilon_2>\frac{(1-p_{inv})(1-\bar r^{bad})}{p_{inv}\bar r}$ 时为正。与命题 103(快路)独立叠加:快路管几何灾难、慢路管动力学/语义失败,失败类不交;慢路仅在高置信($s_{fail}>\tau_f$ 且锚定偏差超阈)触发,$\varepsilon_2$ 有结构上界(误杀集中在「预期外的成功」,占比小)。实测门 E108:再拦截 ≥25%、误杀 <5%、端到端 +2pp。
- **命题 105(HIA 预警价值条件)**:Kalman 常速传播的预测误差随提前量增长:$\|\hat p_{hand}(t+\Delta)-p_{hand}(t+\Delta)\|\le\frac{a_{max}\Delta^2}{2}+\sigma_{det}$;预警有效当且仅当提前量 $\Delta\ge\Delta_{min}=t_{resp}+d_{slowdown}/v_{hand}^{max}$(响应时间+减速距离);取 $r$ 覆盖预测误差 95 分位,则漏报率 $\le5\%$,误报由持续 $k$ 步滤波压至分位尾部;归因判据的充分性:EE 在场($<\delta$)且无 TDE 打滑时,位移只能由夹爪交互产生(接触传导是唯一Mechanism),故 own 判定在 $\delta$-邻域内充分,human 判定为其补集误差上界由 δ 与 TDE 漏检率给出。实测门 E110/E141:A141 提前 ≥0.3s 命中 ≥70%、A142 归因 F1>0.8。
- **命题 106(RC 与 VIC 的双时间尺度不干涉)**:单臂 VIC 修正 $\|v\|\le v_{max}$ 作用于快尺度($\Delta t$ 级),RC 相对弹簧 $K_{rel}\|e_{rel}\|\le u_{rel}^{max}$ 作用于慢尺度(取 $K_{rel}$ 使 RC 收敛时间常数 ≥10× VIC);奇异摄动标准结论:快子系统(VIC+原开环)在慢变量视作准静态参数下稳定(VIC 的 ISS 继承,命题 100),慢子系统(RC)在快子系统平衡点邻域线性收敛($e_{rel}\to0$ 误差动力学 $\dot e_{rel}\approx-J^\top K_{rel}e_{rel}+O(\varepsilon)$,$\varepsilon$=快尺度残余)——只要 $K_{rel}<1/(10\tau_{VIC})$ 且限幅,二者无干涉;单臂族 $\gamma_{bi}=0$ 严格关闭,静态门 A146 ±1pp 有保证。实测门 E112。
- **命题 107(WO 的离线可判定性)**:回放中「预测 obs 查询」与「陈旧 obs 查询」的动作均可与数据集真值后续动作对比,一致性差 $\Delta_{wo}=\mathbb E[\|a(pred)-a^*\|-\|a(stale)-a^*\|]$ 是完全可离线度量的统计量——WO 的上线决策不需要真机试错,门 A140 是充分统计判据;预测帧 OOD 风险由置信门与回退机制兜底。实测门 E109。

## 8. 实验设计(E108–E113,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E108 | 失败分类学重分层+WV 训练+拦截/误杀/端到端(2.0 GPU·天) | 学习型前瞻门(P0 主线) | 再拦 ≥25%(运动学不可见子集);误杀 <5%;端到端 +2pp(A139) |
| E109 | WO 回放验证:当前 obs vs 预测 obs 动作一致性(0.5 GPU·天) | 观测前瞻可行性(P2 条件门) | 一致性 ≥ 陈旧 obs(A140);不过→条件冻结 |
| E110 | HIA 预警标定:DT 推子场景命中率/提前量+响应消融(0.4 GPU·天) | 干扰维度主动化 | 命中 ≥70%(提前 ≥0.3s);干扰维度 +3pp(A141) |
| E111 | 变更归因:200 段标注评测+重锚定消融(0.3 GPU·天) | 归因触发恢复 | F1>0.8;受扰恢复率 +5pp(A142) |
| E112 | RC 双臂族回放消融(0.2 GPU·天) | 相对位姿协调 | 双臂族 +3pp;单臂族 −0.5pp 内;静态 ±1pp(A143/A146) |
| E113 | 八组件阶梯:底座→+TMoE→+VIC→+OBJ-Anchor→+FSP→+GATE/WV→+HIA→+RC(2.0 GPU·天) | 叠加性与证据链 | 单调不减;总叠加 ≥+8pp(A145) |

优先级:E108 为 P0 主线(失败分类学先行);E110/E111/E112 为 P1(DT 场景与标注先行);E109 为 P2 条件(回放门+R-INF-3);E113 与 E107 合并汇总入论文(C4b 定稿《Reflexes and Foresight: Impedance-Shaped Servoing with World-Model Pre-Validation for Chunked VLA Policies on Humanoids》——反射(VIC/TDE)+前瞻(WV/HIA/RC)统一为「chunked policy 的执行期外挂层」分类学,命题 100–107)。

## 9. 风险登记簿 v33(增量,继承 R32)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-WV-1 失败样本稀缺(32k 偏成功) | 慢路拦截率不足 | DT 反事实+失败 episode 重加权;门 E108 |
| R-WV-2 慢路误杀反噬 | 成功率下降 | 高置信双判据(τ_f∧τ_d)+快路优先+人工抽检;退路:关闭慢路=R32 GATE |
| R-WV-3 嵌入预测失配 | 判据失效 | 物体状态级判据为主、嵌入为辅;退路:仅快路 |
| R-HIA-1 误检(影子/机械爪) | 频繁误暂停 | 双相机一致性+时序滤波;退路:只保留归因 |
| R-HIA-2 预警过敏 | 步骤分下降 | 走廊半径+持续 k 步+E110 扫参;暂停仅 transport 前 |
| R-HIA-3 归因混淆(手与 EE 同场) | 重锚定误触发 | TDE 旁证+δ 邻域+限额;退路:仅统计不触发 |
| R-RC-1 T_rel^* 演示方差 | 弹簧方向错 | 按族中位数+容忍带;门 E112 |
| R-RC-2 与 VIC 干涉 | 双臂抖振 | K_rel 小增益+时间尺度分离(命题 106);退路:γ_bi=0 |
| R-WO-1 预测帧 OOD | VLA 输出退化 | 置信门+回退当前 obs;仅回放验证先行 |
| R-WO-2 合规不确定 | 提测资格风险 | R-INF-3 前置;默认仅离线,不进提测配置 |
| 继承 R32 | — | R-DT-1~3、R-VIC-1~2、R-TDE-1~2、R-GATE-1~2(慢路接管后 R-GATE-2 限额沿用)、R-TMOE/FSP/OBJ/COMB-1、R-INF-2/3 全部继承 |

## 10. 本轮结论

**一句话押注**:押注「WV-GATE 世界模型前瞻门+HIA 干扰前瞻」——把 R32 的运动学预验证升级为「几何快路+学习型前瞻慢路」双通道(32 任务集自监督+孪生反事实训练,专拦运动学不可见的动力学/语义失败),把人为干扰从被动鲁棒升级为「预测(手去哪)-归因(谁动的)-响应(降速/增握/暂停/重锚定)」主动闭环,RC 以零学习相对位姿弹簧补齐双臂族短板;三者全部落在声明式接口的合法间隙内,与 VIC/TDE/DT-G1 共用基建,新增算力 <6 GPU·天——这是榜单头部(<30%)尚未触及的「执行前预判」层。

**最大风险**:①WV 慢路失败样本稀缺(R-WV-1)——门=E108 运动学不可见子集再拦截 ≥25%,拒绝则慢路降级为「仅反事实分布校验」、快路照常;②HIA 误报暂停伤步骤分(R-HIA-2)——暂停仅 transport 前+超时恢复,E110 扫参先行;③WO 合规不确定(R-WO-2)——R-INF-3 未确认前仅离线,不进提测配置。**可观测前兆**:E108 再拦截 <10%(慢路信号不充分);E110 命中 <50%(检测链路质量问题);E112 单臂族 −1pp(干涉成立);E109 一致性反向(WO 不可行)。退路:慢路关闭=R32 GATE 原样、HIA 退化为仅归因、RC 严格关闭——R30/R31/R32 主线全部独立成立。

**信息来源**(检索日期均为 2026-12-11):
- 接口 v2 复核:https://github.com/unitreerobotics/unibot_submission(7 stars/6 forks/2 commits,push 2026-08-21T14:23Z,edd0a1c9——F168 继续成立)
- **挑战数据集 collection(本轮最重)**:https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset(32 数据集实测一一对应 32 任务;样例 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ZipUp:gated=False、100K<n<1M、video+timeseries、2026-10-14)
- 官网(浏览器 UA 可访问):https://unibot.unitree.com/leaderboard.html(内嵌脚本注释实测:真实榜单被「即将公开」遮罩,当前随机占位)、/challenges.html(32 任务/32000 eps/169h/自动计分实测)、/runs.html、/profile.html(预约时段计分测试)
- WM4VLA:https://arxiv.org/abs/2612.17132(Real-Time VLAs with World Model Foresight,摘要实测);AnyWM:https://arxiv.org/abs/2612.11135(独立 WM 读任意 VLA 轨迹,摘要实测);GraphGit:https://arxiv.org/abs/2612.13192(版本化场景图+robot/person 归因,摘要实测);RoboAct-WorldVLA:https://arxiv.org/abs/2612.12818;Bridge-WAM:https://arxiv.org/abs/2612.10340(arXiv API 2026-12 列表实测)
- 共享自主:https://arxiv.org/abs/2607.17323(摘要实测);2601.23285;2603.08122(arXiv API 实测)
- 官方基础设施:https://github.com/unitreerobotics/unifolm-decoupled-wbt(G1 29-DoF 解耦全身遥操作服务 UnifoLM-WLA,README 实测)、https://github.com/unitreerobotics/unitree_robotskills(官方技能库,README 实测)
- HF 数据面:https://huggingface.co/api/datasets?author=unitreerobotics(454 repos;_Sim×3 实名)
- 榜首 <30% 仍为用户口径(F152),官网榜单未公开无数值
<!-- IDEA:END -->
