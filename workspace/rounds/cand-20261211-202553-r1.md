<!-- ARTIFACT:START -->
## 0. 算法方案概览

### 名称:**SAR-FLY++ · Reflex-DT**(视觉阻抗反射层 + MuJoCo 数字孪生)

**核心思想**:在 R31 三层(TMoE 参数层 / SRP 推理层 / FSP+OBJ-Anchor 数据层)之上,按本轮灵感词(无刷电机/阻抗控制/MuJoCo)把推理层升级、并新增离线孪生层:
- **推理层 SRP→VIC(视觉阻抗)**:接口 v2 实测(F168)确认 T_a=1 每步流式+关节级 obs+跳帧堆叠——把伺服残差从纯 P 位置修正升级为**速度形式弹-簧阻尼律+阶段刚度调度+TDE 接触触发**,经「目标流式+速率限幅」执行(目标整形式阻抗);退路=K_d≡0 退回 SRP
- **孪生层 DT-G1(MuJoCo)**:menagerie 官方 g1_with_hands(F169)+域随机化——反射层训练场(真值偏移标签)、Shift×Lag 仿真压力测试(0–10cm×0–400ms 全网格)、**GATE chunk 预验证门**(T_a 航点下发前已知→FK+保守碰撞/离桌/掉落检查,拦灾难性失败)
- **信号层 TDE(无刷电机落点)**:准直驱 BLDC 反向可驱→指令-实际偏差=免费力学通道(Q95 分位阈值自标定),触发接触模式与打滑微重试
- **两翼不变**:TMoE(E97 干涉图谱→家族 LoRA)、FSP/OBJ-Anchor(格子补丁+检索锚定)

**与赛制指标的映射**:成功率 ← VIC(接触类)+GATE(灾难性拦截)+TMoE(抗干涉)+OBJ-Anchor(未见物品)+FSP(补丁);步骤分 ← SAR 对齐(R30)+VIC 提升 approach/align 精度与接触稳定性;可信度 ← T_a=1 流式+VIC<25ms+GATE 异步不占 P99(F168)。

### 架构图

```
┌──────────────────────────────────────────────────────────────────────────────┐
│              SAR-FLY++ · Reflex-DT(参数层×推理层×数据层×孪生层)                │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【参数层 TMoE · 不变】官方 32k(32 任务×8 族)                                   │
│   E97 干涉图谱 → 8×LoRA 家族专家 + 语言恒定路由(F168: language episode 恒定)   │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【孪生层 DT-G1 · 新增】menagerie unitree_g1_with_hands(F169)+ 桌面场景         │
│   DR: 纹理/光照/质量/摩擦/物体位姿/干扰物/人手推子                              │
│   ① VIC 训练场(真值偏移标签 Δ=g*−EE, 毫米级)                                  │
│   ② SL 仿真压力测试(0–10cm × 0–400ms × 真值评测, 升级 R31 真回放)              │
│   ③ GATE 预验证门: chunk 航点 FK+保守碰撞/离桌/掉落 → REJECT→requery(限额2)    │
│      异步流水线(前2步放行)· CPU 毫秒级 · 不占 P99                              │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【推理层 VIC · 升级】部署: 声明 action_chunk_size=1, 内部 VLA chunk=16 预取      │
│   e,ė = vic_state(obs)                # DINOv2-small+MLP <26M, 腕部 224×224    │
│   σ = TDE(定义44) ? contact : DCP 阶段  # 刚度调度: approach>align>pregrasp>contact│
│   v* = K_s(σ)·e + K_d(σ)·ė            # 速度形式阻抗律(定义 42)                │
│   u = rate_limit(EE + v*·Δt, v_max)   # 目标流式+速率限幅 = 离散阻尼            │
│   安全: 死区+冲突自检(继承)+GATE+打滑微重试(松开-重抓-续行)                    │
│   退路: K_d≡0 → 严格退回 R31 SRP 纯 P                                          │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【信号层 TDE · 新增】d(t)=Σw_j‖q_cmd−q_obs‖²+λ‖Δq̇‖²; τ=Q95(成功 episode)       │
│   触发: contact 模式 + slip_event(微重试) + DCP stall 旁证; 零硬件零标注        │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【数据层 FSP+OBJ-Anchor · 不变】锚库(+DiverseManip 子集 F173)/格子补丁/合并门   │
│ 【继承 R30】SAR 步骤对齐 / DCP 双通道进度 / AWR 离线强化 全部保留               │
│ 【部署接口】unibot_submission v2(F168): control_space=ee | arm[7]/EE[6] obs    │
│   | 跳帧堆叠 | image_resize 降采样 | T_a=1 每步回调 | meta.token | P99<200ms   │
└──────────────────────────────────────────────────────────────────────────────┘
```

**论文骨架**:主文《Reward-Annotated Demonstrations...》(R30 C1–C3)不变;C4b 扩容独立成文《**Chunked Policies Need Reflexes: Impedance-Shaped Servoing with Digital-Twin Pre-Validation for Humanoid Tabletop Manipulation**》(VIC 阻抗律+TDE 免费力学通道+DT-G1 训练场/GATE,命题 100–103);C4a 干涉图谱+家族专家(E97/E98)不变。工件:孪生场景生成器+偏移标签管线+TDE 标定脚本+GATE,全部可开源。

---

## 1. 符号定义(Formal Definition)

### 定义 42(视觉阻抗反射层 VIC)——新增(升级 R31 定义 39)

| 符号 | 含义 | 备注 |
|---|---|---|
| $e(t)=g^*-\mathrm{EE}(t)$ | 视觉偏移 | $g^*$:DCP 抓取时刻 EE 位姿(R31);$\hat e=h_\phi(I_w,\mathrm{proprio},\ell)$ |
| $\hat e_\mathrm{dot}(t)$ | 偏移变化率 | 跳帧堆叠差分(F168) |
| $v^*(t)=K_s(\sigma,t)\hat e+K_d(\sigma,t)\hat e_\mathrm{dot}$ | 速度形式阻抗律 | $K_{eff}=K_s/(1+K_d)$,阻尼换噪声抑制 |
| $\sigma\in\{approach,align,pregrasp,contact\}$ | 阶段 | contact ⟸ TDE ∧ γ_DCP;$K_s$ 递减、$K_d$ 递增 |
| $u(t)=\mathrm{rate\_limit}(\mathrm{EE}(t)+v^*\Delta t,\ v_{max})$ | 目标整形式执行 | T_a=1 流式;限幅=离散阻尼;不越局部线性锥 |
| $K_d\equiv 0$ | 退路 | 严格退化为 R31 SRP 纯 P 残差 |

### 定义 43(DT-G1 数字孪生与 GATE 预验证门)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{T}=(\mathrm{MJCF}_{g1+hands},\mathcal{S},\mathcal{O},\mathcal{R})$ | 孪生场景 | menagerie(F169);物体保守凸包;DR 集合 |
| $\mathrm{label}_{sim}(t)=g^*_{sim}-\mathrm{EE}_{sim}(t)$ | 真值偏移标签 | 毫米级;VIC 训练用 |
| $\mathrm{SL}(\tau_{shift},\tau_{lag})$ | 仿真 Shift×Lag | 0–10cm×0–400ms 全网格,真值评测 |
| $\mathrm{GATE}(c)$ | chunk 预验证 | T_a 航点 FK→(碰撞∨离桌∨掉落代理)→REJECT/PASS |
| 异步流水线 | 验证/消费并行 | 前 2 步无条件放行;REJECT→requery(限额 2/episode) |

### 定义 44(跟踪偏差事件 TDE)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $d(t)=\sum_j w_j\|\|q^{cmd}_j-q_j\|\|^2+\lambda\|\|q^{cmd,\cdot}_j-q^{obs,\cdot}_j\|\|^2$ | 偏差能量 | joint 模式直接;EE 模式:自记录目标 vs obs EE(跳帧差分速度) |
| $\tau_{TDE}=\mathrm{Q}_{95}\{d_{succ}\}$ | 自标定阈值 | 成功 episode 分位;可按任务族分 |
| $\mathrm{TDE}(t)$ | 事件 | $d(t)>\tau$ 持续 k 步;触发 contact/微重试/stall 旁证 |

### 定义 38/40/41(TMoE/FSP/OBJ-Anchor)与 35–37、29–31——继承

全部继承;DCP 新增职责:VIC 阶段来源+TDE stall 旁证;SAR 新增职责:FSP 样本权重(R31 继承)。

---

## 2. 算法步骤(Algorithm Steps)

### 离线阶段

```
T1. DT-G1 搭建(E103):
    menagerie g1_with_hands + 桌面 + 物体凸包 + 真值接口(EE/物体位姿);
    DR 集合配置;冒烟测试(渲染/物理/标签一致性);

T2. VIC 仿真训练+压力测试(E103,P0 主线):
    SRP 头迁移初始化 → DR 训练(真值偏移标签);
    SL(0–10cm×0–400ms) 全网格 → 纠偏曲线(真值评测);
    真回放对照(官方 32k 标签版本):门 A134(差 ≤2pp);

T3. TDE 标定与评测(E105):
    32k 成功 episode 偏差分布 → Q95 阈值(按任务族);
    200 帧人工标注 → F1 门 A133(>0.75);接入 VIC/DCP;

T4. GATE 实现与评测(E106):
    FK+保守碰撞/离桌/掉落三检查;32k 全量 chunk 回放:
    拦截率/误杀率/端到端;门 A135(η≥60%, ε<5%, +2pp);

T5. 继承: E97 干涉图谱→E98 TMoE;E100 OBJ-Anchor;E101 FSP(R31 不变)。
```

### 在线阶段(Python伪代码)

```python
def get_action_step(obs):                          # T_a=1(声明1, 内部16 异步预取)
    chunk = prefetch.pop_or_wait()
    if gate.verdict(chunk) == REJECT:              # 定义 43:预验证(异步已出)
        chunk = requery_with_gate(obs)             # 限额 2 次/episode
    u = chunk.consume_one()
    stage, conf = dcp_monitor.update(obs)          # R30 DCP: 阶段+置信
    tde = tde_detector.update(obs, u)              # 定义 44: 偏差能量→事件
    sigma = 'contact' if (tde and conf > tau_conf) else stage
    if stage in SERVO_STAGES and conf > tau_conf:
        e, e_dot = vic_state.update(obs, u)        # 偏移 + 跳帧差分变化率
        Ks, Kd = stiffness_schedule(sigma)         # 定义 42: 阶段刚度调度
        v = Ks * e + Kd * e_dot                    # 速度形式阻抗律
        u = rate_limit(u + v * DT, V_MAX)          # 速率限幅 = 离散阻尼
        if conflict(u, chunk) > 3:                 # 继承 R31: 反向3步→停用+重查询
            servo_suspend(); chunk = vla_requery(obs)
    if dcp_monitor.stalled() and not tde.contact:  # TDE 作 stall 旁证
        chunk = vla_requery(obs)
    if tde.slip_event:                             # 打滑微重试: 松开-重抓-续行
        schedule_regrasp()
    return wrap(u, gripper=chunk.gripper_now)      # meta.token 每步(F168)

def gate_validate(chunk, twin, scene):             # 定义 43: CPU 毫秒级, 异步
    wp = chunk.ee_waypoints()                      # T_a 航点(下发前全部已知)
    hit = twin.kinematic_rollout(wp, scene)        # FK + 保守碰撞体
    return REJECT if (hit.collision or hit.off_table or hit.drop_risk) else PASS

def vic_train(twin, real_labels):                  # T2: 仿真主 + 真回放对照
    for ep in twin.sample(DR):                     # 域随机化采样
        L_sim += fit(head, ep.gt_offsets())        # 真值标签
    gap = eval_on(head, real_labels) - eval_on(real_head, real_labels)
    assert gap <= 2.0                              # 门 A134(pp)
```

---

## 3. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| DT-G1 搭建+DR(E103) | ≈1.0 GPU·天 + CPU 渲染 | menagerie 骨架免费;物体凸包+纹理 DR |
| VIC 训练+SL+真回放对照(E103/E104) | ≈1.5 GPU·天 | 头 <26M;真回放复用 R31 E99 管线 |
| TDE 标定+评测(E105) | ≈0.3 GPU·天 + 0.5 人日 | 纯统计门;标注 200 帧 |
| GATE 评测(E106) | ≈0.7 GPU·天(CPU 为主) | 32k 全量 chunk 运动学滚动 |
| 组合阶梯(E107) | ≈2.0 GPU·天 | 六组件 ladder,可与 E102 合并 |
| 部署推理 | VIC <25ms/步(含 TDE);GATE 异步不占 P99 | T_a=1 每步回调;腕部 224×224 resize(F168) |
| 参数/显存 | <3.2B + <270M | VIC 头(26M)+调度(1M)+8×LoRA(240M)+路由(5M) |
| R32 新增总算力 | ≈5.5 GPU·天 | 与 R31 共享底座/SRP 头 checkpoint;P0 主线 ≈1.5 |

---

## 4. 正确性论证

- **命题 100(VIC 的 ISS 收敛与接触力上界)**:自由空间误差动力学 $\dot e=-(K_s\hat e+K_d\dot e)+w$;$\hat e$ 无偏($\|\epsilon\|\le\sigma_\epsilon$)时等效增益 $K_{eff}=K_s/(1+K_d)$、扰动衰减 $1/(1+K_d)$——阻尼以收敛速度换噪声抑制;速率限幅保证每步目标增量 $\le v_{max}\Delta t$(不越局部线性化锥);$K_d>0$ 的离散映射对供给率 $-v^\top e$ 严格无源→ISS。接触模式($K_s^{lo},K_d^{hi}$)下交互力上界 $\propto K_s^{lo}\Delta_{max}+v_{max}\Delta t\cdot k_{servo}$——**有界侵入**;conflict 自检+死区兜底(退化即原开环)。实测门 E104:接触类 +4pp、自由空间 −0.5pp 内、静态 ±1pp。
- **命题 101(DT 迁移有效域)**:反射层状态=(腕部局部图、EE/proprio、g*),时程 <1s、无任务语义——域随机化覆盖假设的标准有效域;仿真标签真值化;真回放差 ≤2pp(A134)为迁移充分性直接检验,拒绝则仿真降级消融。实测门 E103。
- **命题 102(TDE 充分统计性)**:准直驱 BLDC 低减速比反向可驱→高增益伺服下跟踪偏差由外力主导(前馈吸收模型误差/重力);$d(t)$ 对接触事件充分;误报由前馈残差主导→Q95 分位+持续 k 步滤波压至分位尾部;按任务族分位处理载荷差异。实测门 E105:F1>0.75。
- **命题 103(GATE 期望收益条件)**:$\Delta E[\text{成功}]\ge\eta p_{cat}\bar r-\varepsilon(1-p_{cat})(1-\bar r^{bad})$,当 $\eta/\varepsilon>\frac{(1-p_{cat})(1-\bar r^{bad})}{p_{cat}\bar r}$ 时为正;GATE 为保守几何判定(只拦高置信灾难),$ε$ 天然小。实测门 E106:η≥60%、ε<5%、端到端 +2pp。
- 继承:命题 96(TMoE one-hot 等价)/97(SRP 收缩,VIC 为其阻尼推广)/98(FSP 合并门)/99(OBJ-Anchor 有效域)全部继承。

---

## 5. 实验设计(E103–E107,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E103 | DT-G1 搭建+VIC 仿真训练+SL 全网格+真回放对照(2.0 GPU·天) | 反射层训练场(C4b 增补) | 真回放差 ≤2pp(A134);SL 覆盖 ×10;头 <25ms |
| E104 | VIC vs SRP 消融:P/弹-簧阻尼/阶段刚度/限幅扫参;接触 5 任务 vs 自由空间(1.5 GPU·天) | 命题 100 实证(P0 主线) | 接触类 +4pp;自由空间 −0.5pp;静态 ±1pp(A132/A136) |
| E105 | TDE:偏差标定+200 帧标注+接入消融(0.3 GPU·天) | 免费力学通道 | F1>0.75(A133);误报 <10% |
| E106 | GATE:32k 全量 chunk 滚动+拦截/误杀+端到端(0.7 GPU·天) | 部署前保险 | η≥60%;ε<5%;端到端 +2pp(A135) |
| E107 | 六组件阶梯:底座→+TMoE→+VIC→+OBJ-Anchor→+FSP→+GATE(2.0 GPU·天) | 叠加性+证据链 | 单调不减;总叠加 ≥+6pp(A138) |

优先级:E103→E104 P0 主线;E105/E106 P1(键集确认与冒烟先行);E97/E98/E100/E101 继承;E107 与 E96/E102 汇总入论文。

---

## 6. 风险登记簿 v32(增量,继承 R31)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-DT-1 孪生失配 | 仿真 VIC 真机退化 | 门 A134(≤2pp);退路:真回放为主、仿真仅消融 |
| R-DT-2 物体资产粗糙 | DR 覆盖不足 | 保守凸包+强纹理 DR+腕部局部视角;退路:GATE 只做硬检查 |
| R-DT-3 GATE 延迟 | P99 挤压 | 异步+前 2 步放行;退路:仅 transport 阶段验证 |
| R-VIC-1 阻尼失衡 | 迟缓/抖振伤步骤分 | E104 网格扫参;退路:K_d≡0 退回 SRP |
| R-VIC-2 TDE 误触发 | 自由空间过软 | Q95+持续滤波+DCP 置信门;退路:关闭接触模式 |
| R-TDE-1 速度估计噪声 | 事件误报 | 跳帧堆叠差分;退路:EE 偏差+腕部帧差 |
| R-GATE-1 误杀率高 | 成功率反噬 | 保守体积+人工抽检;退路:只拦离桌/自碰 |
| R-GATE-2 重查询风暴 | 延迟累计 | 限额 2 次/episode;退路:REJECT 执行首步+请求剩余 |
| 继承 R31 | — | R-TMOE-1~4/R-SRP-1~4(2、3 挂 VIC)/R-FSP-1~3/R-OBJ-1/R-COMB-1/R-INF-2 全部继承 |

---

## 7. 创新点清单 v32(状态变更表)

| 条目 | 状态 | 变更说明 |
|---|---|---|
| **I-61 VIC 视觉阻抗反射层** | **新增 P0(本轮押注)** | 升级自 I-59 SRP;弹-簧阻尼律+阶段刚度+TDE 触发+目标流式;退路=SRP |
| **I-62 DT-G1 数字孪生(含 GATE)** | **新增 P0** | 训练场+SL 压力测试+预验证门;与 I-61 绑定 P0 组合 |
| **I-63 TDE 跟踪偏差事件** | **新增 P1** | 免费力学通道;喂 VIC/DCP;E105 先行 |
| I-59 SRP | 升级并入 I-61 | 保留为 VIC 退路参数点(K_d≡0);不冻结 |
| I-58 TMoE / I-60 FSP+OBJ-Anchor | 保留不变 | 参数层/数据层两翼;E97/E98/E100/E101 口径不变 |
| I-51 部署栈 | 增量更新 | +image_resize 降采样、obs_delta_indices 最小键集(F168) |
| I-53 内部评测协议 | 增量更新 | SL 主验证迁仿真,真回放为对照(E103 口径) |
| I-1~I-50(R30 及更早) | 继承不变 | SAR/DCP/DFW/AWR 及全部主线;E91–E96 不变 |

**清单总量**:活跃 **51**(P0 11,P1 38,P2 2)+ 冻结 4 + I-59(已升级并入)。

---

## 8. 本轮结论

**一句话押注**:押注「VIC+DT-G1」——把伺服反射层升级为接口原生的目标整形式视觉阻抗控制(T_a=1 流式+速率限幅=离散阻尼、阶段刚度调度、TDE 本体偏差触发),用 menagerie 官方 G1 孪生做零真机训练场(真值偏移标签+SL 全网格)与 chunk 预验证门(拦灾难性失败),同时命中接触丰富任务、人为干扰维度、部署前保险三处痛点;TMoE 与 FSP/OBJ-Anchor 两翼不变,五层正交、即插即用、可分别成文。

**最大风险**:孪生失配(R-DT-1,门 A134 真回放差 ≤2pp,拒绝则 VIC 回到真回放训练);TDE 误报触发接触模式(R-VIC-2)威胁「静态无损害」门(±1pp),分位阈值须在 E105 标注集先验;GATE 误杀(R-GATE-1)反噬成功率,保守判定+抽检先行。**可观测前兆**:E103 真回放差 >5pp;E105 F1<0.6;E104 自由空间 −1pp;E106 误杀 >8%。退路:VIC 退回 SRP、GATE 降级硬检查、DT 仅作消融——R30/R31 主线全部独立成立。

**信息来源**(检索日期均为 2026-12-11):
- 提交接口 v2:https://github.com/unitreerobotics/unibot_submission —— README §1–§5 全文实测(obs 目录 arm[7]×2/EE[6]×2、跳帧堆叠、T_a≥1、双 token、双环境变量、msgpack/websockets)
- Menagerie unitree_g1:https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1(g1_with_hands.xml 等实测)
- MuJoCo MPC:https://github.com/google-deepmind/mujoco_mpc
- CompVLA:https://arxiv.org/abs/2609.23614;ForceVLA:https://arxiv.org/abs/2505.22159;AR 阻抗遥操作:https://arxiv.org/abs/2603.25418;SlipSense:https://arxiv.org/abs/2606.24350;AnySkin:https://arxiv.org/abs/2409.08276(标题均实测)
- HF 数据面:https://huggingface.co/api/datasets?author=unitreerobotics(454 repos/G1_Dex1 149 个/DiverseManip×4;unibot-v1-challenge 401 不可区分——待办确认)
- 官网:https://unibot.unitree.com(本轮 567 防护不可复核;沿用 R31 F159/F160/F162);榜首 <30% 为用户口径(F152)
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V3-RL32 参赛创新研究(灵感循环 R32 · 无刷电机 / 阻抗控制 / MuJoCo)· session v4 · 第 32 轮

**本轮随机灵感词**:无刷电机、阻抗控制、MuJoCo
**上一轮基础**:UB-V3-RL31(灵感词:单模型多任务、视觉伺服、小样本学习)。事实库 F1–F167、痛点 P-1~P-108、清单 I-1~I-63(活跃 51、冻结 4、I-59 升级并入 I-61)、假设 A1–A131、协议 E0–E102、风险登记簿全部继承;本轮做「接触盲区→阻抗反射→孪生验证」的深化与修剪。

**轮次编号说明**:任务模板称「第 1 轮」,但状态文件已继承 31 轮事实库(F1–F167)与「迭代优先深化与修剪、不推倒重来」原则,本轮按 **R32** 延续编号,不重置锚点。

**本轮核心洞察**:
1. **接口 v2 复核(F168)让灵感词三箭齐落**:unibot_submission 2026-08-21 的「version 2, support observation-based frame-skipping stacking」commit 确认——①obs 目录含 `observation.state.left/right_arm [7]` 关节状态、`*_ee_pose_gripper_base [6]`、`*_gripper [1]`、`lower_body [15]`、episode 恒定 `language`;②`obs_delta_indices` 支持**跳帧堆叠**(如 `[-10,-5,-2,0]`),关节速度与偏差变化率可稳健估计;③`action_chunk_size=T_a≥1` 每步流式回调、token 双处校验(handshake+每步)、`image_resize` 可降采样省带宽。三个灵感词的落点全部有接口原生支撑:无刷电机→本体跟踪偏差可算;阻抗控制→T_a=1 目标流式+速率整形可行;MuJoCo→menagerie 官方收录 unitree_g1(含 hands 变体,F169)。
2. **「接触不可见」是比「时间盲区」更深一层的结构性盲区(F170/F172)**:G1 执行器为 BLDC 准直驱关节,接口只暴露 EE 目标位姿/夹爪开合,全链路无 F/T、无触觉皮肤(ForceVLA 的力感知 MoE、AnySkin 的皮肤、SlipSense 的多模态都依赖专用传感,本接口一概没有);而 ZipUp/DisconnectEthernet/FoldTowel/Bag_Insert/挂杯类接触丰富任务的成败发生在「力」的层面。R31 SRP 的纯 P 残差在接触瞬间与物理对抗(顶死/打滑/抖振)。阻抗控制(Hogan 1985)是教科书答案:自由空间高刚度、接触瞬间高阻尼低刚度。CompVLA(arXiv:2609.23614,变柔顺 VLA)证明「柔顺×VLA」方向正确,但走的是重训+专用传感路线;我们把阻抗做成**推理时反射层**:u(t)=u_chunk+K_s(阶段)·Δ̂+K_d(阶段)·Δ̂̇,经 T_a=1 目标流式+速率限幅执行——「**目标整形式阻抗**(impedance shaping by target streaming)」,零传感、零重训、零底座改动。
3. **MuJoCo 给反射层一个训练场、给部署一个预验证门(F169/F170)**:反射层是「低层、短时程(<1s)、以 EE 几何为中心」的模块,恰好是 sim2real gap 最小的层级(sim2real 真正难的语义/长时程层全部留在 VLA)。menagerie 官方 unitree_g1(`g1_with_hands.xml`/`scene_with_hands.xml`)+域随机化(纹理/光照/质量/摩擦/物体位姿/干扰物/简化人手推子)下:①合成偏移标签 Δ(t)=g*−EE(t) 精确到毫米,R31 的 Shift×Lag 从「真数据回放」升级为「任意轨迹×0–10cm×0–400ms×真值评测」;②**GATE(chunk 预验证门)**:收到 chunk 的 T_a 个 EE 航点先在孪生中做 FK+保守碰撞/离桌/掉落风险滚动检查(纯运动学、CPU 毫秒级、异步流水线),坏 chunk 拦截后重查询——拦灾难性失败,同时救成功率、步骤分与可信度;③mujoco_mpc(google-deepmind)可作 DCP stall 兜底(P2 探索项)。
4. **无刷电机视角:本体跟踪偏差 TDE 是接口下唯一免费的力学信号**:准直驱 BLDC 低减速比→反向可驱动,外力扰动直接体现为「指令-实际」偏差尖峰;EE 模式下指令侧=我们发出的目标序列(自记录)、实际侧=obs EE 位姿;joint 模式下同理且更直接;跳帧堆叠给速度稳估。**TDE(Tracking-Deviation Events)** 触发 VIC 刚度调度(自由↔接触)与打滑微重试(松开-重抓-续行),阈值用成功 episode 的偏差分位数自动标定——零硬件、零标注、零模型。

**本轮新增结构**:
- **VIC(视觉阻抗反射层)**:R31 SRP 的升级——弹-簧阻尼速度律+阶段刚度调度(DCP 门控扩展)+TDE 接触触发+速率限幅;监督与 R31 相同(g* 反推零标注),新增仿真训练通道;**退路=关掉阻尼项退回纯 P 残差(即 R31 SRP 参数)**。
- **DT-G1(MuJoCo 数字孪生)**:menagerie G1+桌面场景+域随机化;三用途:反射层训练场、Shift×Lag 仿真压力测试、chunk 预验证门(GATE);真机零接触、零合规风险。
- **TDE(跟踪偏差事件检测)**:指令-实际偏差能量→接触/打滑事件;喂 VIC 刚度调度与 DCP stall 检测。
- **GATE(chunk 预验证门)**:孪生运动学滚动+保守碰撞体;拦截率/误杀率双门评测。
- 修剪:I-59(SRP)标记「**升级并入 I-61**」(SRP 保留为 VIC 的退路参数点,不冻结);E99 真数据回放保留为 VIC 真机侧对照(E103 消融分支),Shift×Lag 主验证迁仿真;其余(R30 SAR/DCP/DFW/AWR、R31 TMoE/FSP/OBJ-Anchor)全部保留不动。

**本轮新增假设(A132–A138)**:
- A132 VIC 在接触类任务(ZipUp/DisconnectEthernet/FoldTowel/Bag_Insert/挂杯族)较 R31 SRP +4pp,自由空间任务不劣于 SRP −0.5pp(E104)
- A133 TDE 接触/打滑事件检测 F1>0.75(人工标注 200 帧子集)(E105)
- A134 DT-G1 域随机化训练的 VIC 头,真机回放纠偏精度达到真数据训练版本 −2pp 内,扰动覆盖 ×10(E103)
- A135 GATE 拦截 ≥60% 灾难性失败(碰撞/离桌/掉落),误杀率 <5%,端到端 +2pp(E106)
- A136 接触阶段柔软模式不损害静态门:32 任务静态回放 ±1pp(继承 A128 门)(E104)
- A137 VIC 单步 <25ms(含 TDE+模式切换),T_a=1 端到端 P99<200ms(E95 复测)
- A138 六组件阶梯(R30 底座→+TMoE→+VIC→+OBJ-Anchor→+FSP→+GATE)单调不减,总叠加 ≥+6pp(E107)

## 0. 本轮方法

1. **增量核实(R32 外部核查,检索日期 2026-12-11)**——
   **F168 接口 v2 复核**:github.com/unitreerobotics/unibot_submission(7 stars/6 forks/2 commits,最新 push 2026-08-21T14:23Z,commit edd0a1c9「version 2, support observation-based frame-skipping stacking」)README 全文重读:obs 目录=4 相机(cam_left/right_high、cam_left/right_wrist,原生 480×640 RGB)+`state.left/right_arm[7]`+`state.left/right_ee_pose_gripper_base[6]`(xyz+rpy,base 系)+`state.left/right_gripper[1]`+`state.lower_body[15]`+`language`(episode 恒定,str);`obs_delta_indices` 键=选择+堆叠(偏移≤0、严格递增、历史不足首帧填充、language 必须 [0]);`image_resize` 评估器端 cv2.resize;action 目录=`meta.token`+双 gripper[1]+`action.pivot[7]`+joint 模式双 arm[7] 或 ee 模式双 EE[6](互斥);T_a≥1、index 0 先执行、消费完才再次调用;token 在 metadata(握手)与 meta.token(每步)双处校验;run_server 需 UNIBOT_SUBMISSION_TOKEN+UNIBOT_CONTROL_SPACE;栈=msgpack/websockets/numpy/Pillow;本地验证用 run_server+run_client。——**与 R31 F161 一致且新增:关节级 obs 键确认(7 维×2 臂)、跳帧堆叠、image_resize 降采样**,这三点分别支撑 TDE、偏差率估计、伺服头延迟预算。
   **F169 MuJoCo Menagerie 官方收录 unitree_g1**:github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1 文件清单实测:g1.xml、g1_mjx.xml、g1_with_hands.xml、scene.xml、scene_with_hands.xml、g1_mjlab.xml、CHANGELOG——数字孪生骨架官方可用,含灵巧手变体。
   **F170 mujoco_mpc 开源**:github.com/google-deepmind/mujoco_mpc「Real-time behaviour synthesis with MuJoCo, using Predictive Control」——P2 探索项(接触模型可信时的 stall 兜底)。
   **F171 力/柔顺×VLA 为活跃前沿**:CompVLA(arXiv:2609.23614,「A Variable Compliance Vision-Language-Action Model for Contact-rich Manipulation」,abs 页标题实测)、ForceVLA(arXiv:2505.22159,「Enhancing VLA Models with a Force-aware MoE for Contact-rich Manipulation」,实测)、AR 阻抗遥操作(2603.25418,实测)——方向被社区验证,但均为重训/专用传感路线,未见「推理时目标整形式阻抗反射层」同款。
   **F172 打滑/触觉检测依赖专用传感**:SlipSense(2606.24350,腿足多模态)、AnySkin(2409.08276,插拔皮肤)——本接口无 F/T/皮肤→本体偏差替代通道是接口约束下的必然选择。
   **F173 HF 数据面全库复核**:author=unitreerobotics 共 **454 repos**,其中 G1_Dex1_* **149 个**(含 DiverseManip_SingleArm/DualArm_128x128/256x256 四个多样性子集、3 个 _Sim 变体);Fold_Towel/Wipe_Table/Bag_Insert/Stack_Block/Pack_PencilBox/Pack_PingPong/Prepare_Fruit/MountCamera/Erase_Board/Organize_Tools/DualRobot_Clean_Table/Pour_Medicine 等实名可见(200 公开);`unibot-v1-challenge` 实名未确认(API 401,与不存在不可区分——**待办:向主办方确认 challenge 主数据集实名**);官方模型新增可见 UnifoLM-VLA-Base(83 dl)/UnifoLM-VLA-Libero(49 dl),其余与 R31 F164 一致(WLA-1.0-Base 234 dl 等)。**DiverseManip 子集是 OBJ-Anchor 锚库的天然补充数据源(新发现)**。
   **F174 官网本轮不可复核**:unibot.unitree.com 全路径 curl 返回 567(EdgeOne 边缘防护),webfetch /leaderboard 404——官网内容沿用 R31 F159/F160/F162(官方定位语「单模型多任务」、榜单 Coming Soon、32 任务/32000 eps/169h、T00 满分 100);榜首 <30% 仍为用户口径(F152)。检索未发现赛制变更信号。
2. **动态交叉校准(保留/修剪)**——保留:R30 SAR/DCP/DFW/AWR(E91–E96)全部不动;R31 TMoE(E97/E98)、FSP/OBJ-Anchor(E100/E101)、组合阶梯口径不变;E99 保留但降级为 VIC 的真机侧消融分支。升级:I-59 SRP→I-61 VIC(吸收,保留为退路);I-53 内部评测协议吸收「仿真 Shift×Lag 为主、真数据回放为对照」的新口径;I-51 部署栈补充 image_resize 降采样与 obs_delta_indices 最小键集(仅声明腕部相机+arm+EE+gripper+language)。无新冻结。
3. **深化**:I-61 VIC、I-62 DT-G1、I-63 TDE 三条新增(GATE 并入 I-62 用途之三);I-62 与 I-61 绑定为 P0 组合(孪生是阻抗层的训练场与验证场);活跃 49→**51 项**(P0 11,P1 38,P2 2;冻结 4;I-59 状态=已升级并入)。
4. **修剪与合规**:主干哈希不变;VIC/TDE 为推理层增量、DT-G1/GATE 为离线工程增量,不动底座、不碰真机、无 eval 中途干预(GATE 在两次 get_action 调用之间使用声明接口的合法异步计算);仿真使用不涉及任何规则边界;自采数据合规边界 R-INF-2 不变(FSP 仍走离线退路)。

## 1. 新增痛点(P-109~P-112)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-109 接触丰富任务的「力盲区」** | F168(接口无 F/T)、F170/F171(接触成败在力层面)、F172(社区方案依赖专用传感) | 32 任务中插拔/拉链/叠布/挂杯类任务在接触瞬间成败,而策略与 R31 伺服全部工作在位姿层面;纯 P 残差在接触瞬间与物理对抗 |
| **P-110 人为干扰维度的验证资源瓶颈** | F152(5 泛化维度)、P-106(chunk 时间盲区) | 真机不足时,「物体被挪动」场景无法充分验证;需要「仿真扰动(真值)+真数据回放」双通道 |
| **P-111 部署前无预验证** | F168(chunk 顺序执行至下次调用) | 坏 chunk(自碰/离桌/掉落风险)会完整执行完才轮到下一次观测;灾难性失败同时伤成功率、步骤分与可信度,而 T_a 个航点在下发前是已知的——可检而未检 |
| **P-112 接触/打滑对策略不可见** | F168(obs 含关节状态但无 F/T)、F172 | obs 有 7 维关节状态×2 臂却没人拿来当力学通道用;指令-实际偏差是被忽视的免费信号 |

## 2. 动态交叉分析(保留/弃用与理由)

- **VIC**:保留「速度形式弹-簧阻尼律+阶段刚度调度+速率限幅+TDE 触发」;弃用「力矩级阻抗(接口不暴露力矩)」「显式图像雅可比(需深度)」「端到端柔顺 VLA 重训(CompVLA 路线,违反底座不动原则且无 F/T 数据)」「全程低刚度(自由空间收敛变慢,伤害 approach 步骤分)」。
- **DT-G1**:保留「menagerie 骨架+域随机化+真值偏移标签+运动学 GATE」;弃用「全任务 VLA 仿真重训(sim2real 在语义层不可行,违反本层定位)」「动态仿真 GATE(动力学失配大,运动学检查足够)」「Real2Sim 精细重建(成本高,保守凸包+DR 已满足)」。
- **TDE**:保留「偏差能量+分位阈值+持续滤波」;弃用「学习型 TDE(先看统计门是否够用)」「依赖关节指令回读(EE 模式下不可得,用自记录目标序列替代)」。
- **GATE**:保留「FK+保守碰撞/离桌/掉落三检查+异步流水线」;弃用「阻塞式验证(挤压 P99)」「每 chunk 全动力学仿真(CPU 预算不允许)」。
- **继承修剪**:E99 降级为消融分支;I-51/I-53 增量更新;无冻结动作;TMoE/FSP/OBJ-Anchor/SAR/DCP/DFW/AWR 全部保留。

## 3. 清单条目 I-61/I-62/I-63(七字段全录)

**I-61 VIC 视觉阻抗反射层(升级自 I-59 SRP)** [P0,本轮押注]
- **动机**:P-109、P-112;F168(T_a=1 流式+关节 obs)、F171(柔顺×VLA 前沿)、P-106(时间盲区之外的第二盲区)。
- **与现有方案的差异**:CompVLA/ForceVLA 重训 VLA+专用传感;U-LAG 是独立伺服框架;R31 SRP 是纯 P 位置残差。本条把阻抗做成推理时反射层:速度形式弹-簧阻尼律、阶段刚度调度(DCP 门控)、TDE 接触触发、T_a=1 目标流式+速率限幅执行(「目标整形式阻抗」)——零传感、零重训、底座不动,退路=退回 SRP 纯 P。
- **技术可行性**:伺服头继承 R31(DINOv2-small 冻结+MLP,<26M),输出 Δ̂ 与 Δ̂̇(跳帧堆叠差分);刚度调度=查表(K_s/K_d 按阶段+TDE 状态);速率限幅一行代码;命题 100 给出 ISS 收敛与接触力上界;image_resize 把腕部图降至 224×224 保 20ms 级延迟。
- **所需资源**:数据=官方 32k(g* 反推标签)+DT-G1 合成(E103);算力=VIC 训练+回放 1.5 GPU·天;模型增量=VIC 头 <26M+调度 <1M;部署显存 +<1GB。
- **落地步骤**:S1 SRP 头迁移初始化→S2 阻尼项+刚度调度实现→S3 仿真训练+Shift×Lag(E103)→S4 真数据回放对照与扫参(E103/E104)→S5 T_a=1 部署压测(E95 复测)。
- **风险**:R-VIC-1 阻尼过强迟缓/过弱抖振(E104 扫参;退路:退回 SRP);R-VIC-2 TDE 误触发接触模式(分位阈值+持续滤波+语义门;退路:关闭接触模式);R-SRP-2 g* 判定噪声(继承);R-SRP-3 延迟超预算(image_resize+<26M 头;继承)。

**I-62 DT-G1 MuJoCo 数字孪生(含 GATE 预验证门)** [P0]
- **动机**:P-110、P-111;F169(menagerie unitree_g1 官方模型)、F170(mujoco_mpc)、P-106(Shift×Lag 需要扰动源)。
- **与现有方案的差异**:社区把 sim2real 用在「训练整个策略」(难);本条把孪生用在「训练/验证低层反射层」(易,时程<1s、EE 几何为中心)与「部署前运动学预检」(免费保险)。GATE 是接口结构(T_a 航点先于执行全部已知)带来的独有机会,检索未见同款。
- **技术可行性**:menagerie g1_with_hands+桌面场景+物体保守凸包(官方数据帧+VLM 类别先验);DR=纹理/光照/质量/摩擦/物体位姿/干扰物/简化人手推子;GATE=16 航点 FK+保守碰撞/离桌/掉落代理,CPU 毫秒级,异步流水线(前 2 步无条件放行)。
- **所需资源**:算力=DT 搭建+DR 渲染 1.0 GPU·天+CPU 渲染;GATE 评测 0.7 GPU·天(CPU 为主);人力=场景资产 1 人日。
- **落地步骤**:S1 场景搭建+真值接口(EE/物体位姿)→S2 VIC 仿真训练管线+DR→S3 Shift×Lag 仿真压力测试→S4 GATE 三检查实现+拦截/误杀评测(E106)→S5(可选)mujoco_mpc stall 兜底原型。
- **风险**:R-DT-1 孪生失配(门=A134 真机回放精度差 ≤2pp;退路:真数据回放为主、仿真仅消融);R-DT-2 物体资产粗糙(保守凸包+DR;退路:GATE 只做自碰/离桌/掉落硬检查);R-DT-3 GATE 延迟(异步+前 2 步放行;退路:仅 transport 阶段验证)。

**I-63 TDE 跟踪偏差事件检测** [P1]
- **动机**:P-112;F168(关节级 obs+跳帧堆叠)、F172(无 F/T);灵感词 1(无刷电机)的直接落点。
- **与现有方案的差异**:社区打滑检测靠皮肤/多模态(AnySkin/SlipSense);本条用接口免费的本体偏差(EE 模式:自记录目标 vs obs EE;joint 模式:指令 vs obs 关节),分位阈值自动标定,零标注零模型;同时服务 VIC 刚度调度与 DCP stall 旁证。
- **技术可行性**:d(t)=Σ_j w_j·‖q_cmd−q_obs‖²+λ‖q̇_cmd−q̇_obs‖²(EE 模式用 EE 偏差+跳帧差分速度);阈值=成功 episode 偏差分布 95 分位;持续 k 步滤波;纯统计实现。
- **所需资源**:数据=官方 32k(偏差分布统计)+人工标注 200 帧(E105);算力 0.3 GPU·天;人力 0.5 天标注。
- **落地步骤**:S1 偏差统计与分位标定→S2 200 帧标注评测(F1 门)→S3 接入 VIC 调度与 stall→S4 打滑微重试策略(松开-重抓-续行)消融。
- **风险**:R-TDE-1 关节速度估计噪声(跳帧堆叠缓解;退路:EE 偏差+腕部帧差);R-TDE-2 载荷差异导致阈值漂移(按任务族分位;退路:全局阈值)。

## 4. 形式化定义

### 定义 42(视觉阻抗反射层 VIC)——新增,升级定义 39

| 符号 | 含义 | 备注 |
|---|---|---|
| $e(t)=g^*-\mathrm{EE}(t)$ | 视觉偏移 | $g^*$ 由 DCP 抓取时刻判定(R31 继承);$\hat e=h_\phi(I_w,\mathrm{proprio},\ell)$ |
| $\hat e_\mathrm{dot}(t)$ | 偏移变化率 | 跳帧堆叠差分估计(F168) |
| $v^*(t)=K_s(\sigma,t)\hat e(t)+K_d(\sigma,t)\hat e_\mathrm{dot}(t)$ | 速度形式阻抗律 | $\sigma\in\{\mathrm{approach,align,pregrasp,contact}\}$ |
| $\sigma=\mathrm{contact}$ 当且仅当 $\mathrm{TDE}$ 触发且 $\gamma_{DCP}$ 激活 | 接触模式 | 刚度调度:$K_s^{free}>K_s^{mid}>K_s^{lo}$,$K_d$ 反序 |
| $u(t)=\mathrm{rate\_limit}\big(\mathrm{EE}(t)+v^*(t)\Delta t,\ v_{max}\big)$ | 目标整形式执行 | T_a=1 每步流式(F168);速率限幅=离散阻尼 |
| $\gamma_{DCP},\mathrm{conflict},\mathrm{deadzone}$ | 门控/冲突自检/死区 | 全部继承 R31 定义 39 |
| 退路 | $K_d\equiv 0$ | 严格退化为 R31 SRP 纯 P 残差 |

### 定义 43(MuJoCo 数字孪生 DT-G1 与 chunk 预验证门 GATE)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{T}=(\mathrm{MJCF}_{g1+hands},\mathcal{S}_{table},\mathcal{O}_{obj},\mathcal{R})$ | 孪生场景 | menagerie F169;物体保守凸包;$\mathcal{R}$=域随机化集合(纹理/光照/质量/摩擦/位姿/干扰物/人手推子) |
| $\mathrm{label}_{sim}(t)=g^*_{sim}-\mathrm{EE}_{sim}(t)$ | 真值偏移标签 | 仿真中精确到毫米;训练 VIC 头 |
| $\mathrm{SL}(\tau_{shift},\tau_{lag})$ | 仿真 Shift×Lag | 0–10cm×0–400ms 全网格,真值评测(升级 R31 真数据回放) |
| $\mathrm{GATE}(c)$ | chunk 预验证 | $c$ 的 T_a 个 EE 航点:FK→(碰撞 ∨ 离桌 ∨ 掉落代理)→REJECT/PASS |
| 异步流水线 | 验证与消费并行 | 前 2 步无条件放行;REJECT→vla_requery(每 episode 限额 2 次) |

### 定义 44(跟踪偏差事件 TDE)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $d(t)=\sum_j w_j\|\|q^{cmd}_j(t)-q_j(t)\|\|^2+\lambda\|\|q^{cmd,\cdot}_j(t)-q^{obs,\cdot}_j(t)\|\|^2$ | 偏差能量 | joint 模式直接;EE 模式:$q^{cmd}$=自记录目标的 IK 代理或 EE 偏差替代 |
| $\tau_{TDE}=\mathrm{Q}_{95}\{d_{succ}\}$ | 自标定阈值 | 成功 episode 偏差分布分位;按任务族可分 |
| $\mathrm{TDE}(t)=\mathbb{1}[d(t)>\tau_{TDE}\ \text{持续}\ k\ \text{步}]$ | 事件判定 | 持续滤波抑误报 |
| 触发 | contact 模式 + 打滑微重试 | 松开-重抓-续行;喂 DCP stall 旁证 |

### 定义 38/40/41(TMoE/FSP/OBJ-Anchor)与 35–37、29–31——继承

R31/R30 全部继承;DCP 新增职责:VIC 阶段门控来源+TDE stall 旁证;I-53 内部评测协议口径更新(仿真 Shift×Lag 主、真回放对照)。

## 5. 算法步骤

### 离线阶段

```
T1. DT-G1 搭建(E103):
    menagerie g1_with_hands + 桌面场景 + 物体凸包 + 真值接口;
    域随机化集合 R 配置;真值偏移标签生成器;门:渲染/物理冒烟测试;

T2. VIC 仿真训练与压力测试(E103):
    SRP 头迁移初始化 → 仿真域随机化训练(标签=真值偏移);
    SL(0-10cm, 0-400ms) 全网格压力测试(真值评测);
    真数据回放对照(官方 32k 标签版本 vs 仿真版本):门 A134(差 ≤2pp);

T3. TDE 标定与评测(E105):
    32k 成功 episode 偏差分布 → Q95 阈值(按任务族);
    200 帧人工标注 → F1 门 A133(>0.75);

T4. GATE 实现与评测(E106):
    FK+保守碰撞/离桌/掉落三检查;官方 32k 全量 chunk 回放:
    拦截率(对失败 episode)/误杀率(对成功 episode)/端到端;门 A135;

T5. 继承(R31 T1/T2/T4 不变):E97 干涉图谱、E98 TMoE、E100 OBJ-Anchor、E101 FSP。
```

### 在线阶段(Python伪代码)

```python
def get_action_step(obs):                          # T_a=1(声明1, 内部16 异步预取)
    chunk = prefetch.pop_or_wait()
    if gate.verdict(chunk) == REJECT:              # 定义 43:预验证门(异步已出结果)
        chunk = requery_with_gate(obs)             # 限额 2 次/episode
    u = chunk.consume_one()
    stage, conf = dcp_monitor.update(obs)
    tde = tde_detector.update(obs, u)              # 定义 44:偏差能量+分位阈值
    sigma = 'contact' if (tde and conf > tau) else stage
    if stage in SERVO_STAGES and conf > tau_conf:
        e, e_dot = vic_state.update(obs, u)        # 偏移+跳帧差分变化率
        Ks, Kd = stiffness_schedule(sigma)         # 阶段刚度调度(定义 42)
        v = Ks * e + Kd * e_dot                    # 速度形式阻抗律
        u = rate_limit(u + v * DT, V_MAX)          # 速率限幅=离散阻尼
        if conflict(u, chunk) > 3:                 # 继承 R31 冲突自检
            servo_suspend(); chunk = vla_requery(obs)
    if dcp_monitor.stalled() and not tde.contact:  # TDE 作 stall 旁证
        chunk = vla_requery(obs)
    if tde.slip_event:                             # 打滑微重试:松开-重抓-续行
        schedule_regrasp()
    return wrap(u, gripper=chunk.gripper_now)      # 含 meta.token 每步(F168)

def gate_validate(chunk, twin, scene):             # 定义 43:异步, CPU 毫秒级
    wp = chunk.ee_waypoints()                      # T_a 个 EE 航点(下发前已知)
    hit = twin.kinematic_rollout(wp, scene)        # FK+保守碰撞体
    if hit.collision or hit.off_table or hit.drop_risk:
        return REJECT
    return PASS

def vic_train(twin, real_labels):                  # T2:仿真主 + 真回放对照
    for ep, dom in twin.sample(DR):                # 域随机化采样
        L_sim  += fit(head, ep.labels())           # 真值偏移标签
    L_real = eval_on(head, real_labels)            # 官方 32k g* 反推标签
    assert corr(L_real, L_sim) >= GATE_A134       # 差 ≤2pp 门
```

## 6. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| DT-G1 搭建+DR(E103) | ≈1.0 GPU·天 + CPU 渲染 | menagerie 骨架免费;物体凸包+纹理 DR |
| VIC 训练+SL 压力测试+真回放对照(E103/E104) | ≈1.5 GPU·天 | 头 <26M;真回放复用 R31 E99 管线 |
| TDE 标定+评测(E105) | ≈0.3 GPU·天 + 0.5 人日 | 纯统计门;标注 200 帧 |
| GATE 评测(E106) | ≈0.7 GPU·天(CPU 为主) | 32k 全量 chunk 运动学滚动 |
| 组合阶梯(E107) | ≈2.0 GPU·天 | 六组件 ladder,可与 E102 合并执行 |
| 部署推理 | VIC <25ms/步(含 TDE);GATE 异步不占 P99 | T_a=1 每步回调;P99<200ms 预算内(F168) |
| 参数/显存 | <3.2B + <270M | VIC 头(26M)+调度(1M)+TMoE(240M)+路由(5M) |
| R32 新增总算力 | ≈5.5 GPU·天 | 与 R31 共享底座与 SRP 头 checkpoint;T2 主线 ≈1.5 |

## 7. 正确性论证

- **命题 100(VIC 的 ISS 收敛与接触力上界)**:自由空间下误差动力学 $\dot e=-v^*+w=-(K_s\hat e+K_d\dot e)+w$;取 $\hat e$ 无偏($E[\hat e]=e+\epsilon,\|\epsilon\|\le\sigma_\epsilon$),等效闭环增益 $K_{eff}=K_s/(1+K_d)$、扰动衰减 $1/(1+K_d)$——阻尼项以收敛速度换噪声抑制,刚度调度在两者间按阶段权衡;速率限幅保证每步目标增量 $\le v_{max}\Delta t$,修正不越出局部线性化锥;离散映射在 $K_d>0$ 下对供给率 $-v^\top e$ 严格无源(阻抗律离散实现的标准结论),构成 ISS。接触模式下 $K_s\to K_s^{lo},K_d\to K_d^{hi}$,经夹爪内环控制器传递的交互力上界 $\propto K_s^{lo}\Delta_{max}+v_{max}\Delta t\cdot k_{servo}$——**有界侵入**,「静态任务无损害」门(A136 ±1pp)有控制论保证;conflict 自检与死区继承 R31 兜底。实测门 E104:接触类 +4pp、自由空间 −0.5pp 内。
- **命题 101(DT 迁移有效域)**:反射层状态空间=(腕部局部图像、EE/proprio、g*),时程 <1s、不含任务语义与长时程依赖,是域随机化覆盖假设的标准有效域;仿真标签真值化消除标签噪声项;真回放对照门(A134 ≤2pp)是迁移充分性的直接检验,拒绝则仿真仅作消融。实测门 E103。
- **命题 102(TDE 的充分统计性)**:准直驱 BLDC 低减速比→反向可驱动,关节伺服高增益下跟踪偏差由外力扰动主导(模型误差/重力已被前馈吸收),故 $d(t)$ 对接触事件充分;误报由前馈残差主导→成功 episode Q95 分位阈值+持续 k 步滤波把误报压到分位尾部;按任务族分位处理载荷差异。实测门 E105:F1>0.75。
- **命题 103(GATE 期望收益条件)**:设灾难性失败率 $p_{cat}$、拦截率 $\eta$、误杀率 $\varepsilon$,重查询后成功概率 $\bar r$;期望成功率变化 $\Delta E\ge\eta p_{cat}\bar r-\varepsilon(1-p_{cat})(1-\bar r^{\,bad})$,当 $\eta/\varepsilon>\frac{(1-p_{cat})}{p_{cat}}\cdot\frac{1-\bar r^{bad}}{\bar r}$ 时为正;GATE 检查是保守几何判定(只拦高置信灾难),$\varepsilon$ 天然小。实测门 E106:η≥60%、ε<5%、端到端 +2pp。

## 8. 实验设计(E103–E107,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E103 | DT-G1 搭建+VIC 仿真训练+SL(0–10cm×0–400ms)压力测试+真回放对照(2.0 GPU·天) | 反射层训练场(论文 C4b 增补) | 真回放精度差 ≤2pp(A134);SL 覆盖 ×10;VIC 头 <25ms |
| E104 | VIC vs SRP 消融:P/弹-簧阻尼/阶段刚度/限幅扫参,接触 5 任务 vs 自由空间任务(1.5 GPU·天) | 命题 100 实证(P0 主线) | 接触类 +4pp;自由空间 −0.5pp 内;静态回放 ±1pp(A132/A136) |
| E105 | TDE:偏差分布标定+200 帧标注评测+接入消融(0.3 GPU·天) | 免费力学通道 | F1>0.75(A133);误报率 <10% |
| E106 | GATE:32k 全量 chunk 滚动+拦截/误杀+端到端(0.7 GPU·天) | 部署前保险 | 拦截 ≥60%;误杀 <5%;端到端 +2pp(A135) |
| E107 | 六组件阶梯:R30 底座→+TMoE→+VIC→+OBJ-Anchor→+FSP→+GATE(2.0 GPU·天) | 叠加性与证据链 | 单调不减;总叠加 ≥+6pp(A138) |

优先级:E103→E104 为 P0 主线(训练场先行、消融随后);E105/E106 为 P1(各 0.3/0.7 GPU·天,先做键集确认与冒烟);E97/E98(TMoE)与 E100/E101 继承不动;E107 与 E96/E102 汇总入论文(《Chunked Policies Need Reflexes: Impedance-Shaped Servoing with Digital-Twin Pre-Validation for Humanoid Tabletop Manipulation》)。

## 9. 风险登记簿 v32(增量,继承 R31)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-DT-1 孪生失配(几何/动力学/渲染 gap) | 仿真训练的 VIC 头真机退化 | 门=A134 真回放差 ≤2pp;退路:真数据回放为主、仿真仅消融 |
| R-DT-2 物体资产粗糙 | DR 覆盖不足/视觉失配 | 保守凸包+强纹理 DR+腕部局部视角;退路:GATE 只做硬检查 |
| R-DT-3 GATE 延迟挤压 P99 | 可信度扣分 | 异步流水线+前 2 步放行;退路:仅 transport 阶段验证 |
| R-VIC-1 阻尼过强迟缓/过弱抖振 | 步骤分下降 | E104 扫参(λ/限幅/刚度网格);退路:K_d≡0 退回 SRP |
| R-VIC-2 TDE 误触发接触模式 | 自由空间过软 | Q95 分位+持续滤波+DCP 置信门;退路:关闭接触模式 |
| R-TDE-1 速度估计噪声 | 事件误报 | 跳帧堆叠差分;退路:EE 偏差+腕部帧差 |
| R-GATE-1 误杀率高 | 成功率反噬 | 保守体积+人工抽检 100 例;退路:只拦离桌/自碰 |
| R-GATE-2 重查询风暴 | 延迟累计 | 每 episode 限额 2 次;退路:REJECT 时执行首步+仅请求剩余 |
| 继承 R31 | — | R-TMOE-1~4、R-SRP-1~4(SRP-2/3 挂 VIC)、R-FSP-1~3、R-OBJ-1、R-COMB-1、R-INF-2 全部继承 |

## 10. 本轮结论

**一句话押注**:押注「VIC+DT-G1」组合——把 R31 的伺服反射层升级为接口原生的**目标整形式视觉阻抗控制**(T_a=1 目标流式+速率限幅=离散阻尼、阶段刚度调度、TDE 本体偏差触发接触模式),并用 menagerie 官方 G1 数字孪生做零真机训练场(域随机化+真值偏移标签+Shift×Lag 全网格压力测试)与 chunk 预验证门(拦灾难性失败),同时命中接触丰富任务、人为干扰维度、部署前保险三处痛点;TMoE(参数层)与 FSP/OBJ-Anchor(数据层)两翼不变,五层全部即插即用、可分别成文。

**最大风险**:①孪生失配(R-DT-1)——门=A134 真回放差 ≤2pp,拒绝则仿真降级为消融工具、VIC 回到真数据回放训练(R31 E99 管线);②TDE 误报触发接触模式(R-VIC-2)直接威胁「静态无损害」门(A136),分位阈值与持续滤波必须在 E105 用标注集先验,而非真机试错;③GATE 误杀(R-GATE-1)反噬成功率,保守几何判定+人工抽检先行。**可观测前兆**:E103 真回放差 >5pp(孪生失配);E105 F1<0.6(TDE 信号不充分);E104 自由空间任务 −1pp(阻尼过强);E106 误杀 >8%。退路:VIC 退回 SRP(K_d≡0)、GATE 降级硬检查、DT 仅作消融——R30/R31 主线全部独立成立。

**信息来源**(检索日期均为 2026-12-11):
- 提交接口 v2:https://github.com/unitreerobotics/unibot_submission(7 stars/6 forks,push 2026-08-21,commit edd0a1c9;README §1–§5 全文实测:obs 目录含 arm[7]×2/EE[6]×2/gripper[1]×2/lower_body[15]、跳帧堆叠、T_a≥1、双 token 校验、双环境变量、msgpack/websockets)
- MuJoCo Menagerie unitree_g1:https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1(g1.xml/g1_with_hands.xml/scene_with_hands.xml 等文件清单实测)
- MuJoCo MPC:https://github.com/google-deepmind/mujoco_mpc(「Real-time behaviour synthesis with MuJoCo, using Predictive Control」)
- CompVLA:https://arxiv.org/abs/2609.23614(变柔顺 VLA,标题实测);ForceVLA:https://arxiv.org/abs/2505.22159(力感知 MoE,标题实测);AR 阻抗遥操作:https://arxiv.org/abs/2603.25418
- SlipSense:https://arxiv.org/abs/2606.24350;AnySkin:https://arxiv.org/abs/2409.08276(打滑/触觉需专用传感)
- HF 数据面:https://huggingface.co/api/datasets?author=unitreerobotics(454 repos、G1_Dex1 149 个、DiverseManip×4、_Sim×3;unibot-v1-challenge 401 不可区分——待办确认实名)
- 官网:https://unibot.unitree.com(本轮 567 防护不可复核;沿用 R31 F159/F160/F162);榜首 <30% 为用户口径(F152)
<!-- IDEA:END -->
