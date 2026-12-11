## 0. 算法方案概览

### 名称:**SAR-FLY++ · Reflex**(步骤对齐奖励飞轮 + 反射层三层叠加)

**核心思想**:在 R30 的 SAR/DCP/DFW 三支柱之上,按本轮灵感词叠加三个正交层:
- **参数层 TMoE(单模型多任务)**:干涉图谱诊断(E97)→家族 LoRA 专家化+语言恒定路由——底座不动、post-hoc 组装,把「单模型装下 32 任务」从全量共享参数改为结构性分区
- **推理层 SRP(视觉伺服)**:VLA 的 K=16 chunk(≈0.53s)是开环盲区;在 chunk 之上叠加 20ms 级腕部视觉伺服残差,DCP 阶段门控(approach/align/pregrasp),监督来自官方成功演示「抓取时刻 EE 位姿」的反推偏移——零标注、零真机起步
- **数据层 FSP+OBJ-Anchor(小样本学习)**:未见物品用推理时检索锚定(零训练),最弱格子用轮间 20–50 条小样本补丁(SAR 加权+合并门),离线退路为困难帧重加权

**与赛制指标的映射**:成功率 ← TMoE(抗干涉)+SRP(人为干扰)+OBJ-Anchor(未见物品)+FSP(补丁);步骤分 ← SAR 对齐(R30)+SRP 提升 approach/align 精度;可信度 ← 「声明 chunk=1、内部 16」异步预取+伺服头 20ms+每步 meta.token(F161)。

### 架构图

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                    SAR-FLY++ · Reflex 主流程(参数层×推理层×数据层)              │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【参数层 TMoE】官方 32k(32 任务×8 族, 数据均衡 F156)                           │
│   E97 干涉图谱: G_ij=cos(∇L_i,∇L_j) → 族块状?→ 族重划建议                     │
│   底座 θ 冻结 + 8×LoRA 家族专家 + 路由 r(ℓ) ── ℓ 为 episode 恒定指令(F161)     │
│   y = VLA_θ(x) + Σ_g r_g(ℓ)·LoRA_g(x)     [one-hot 退化≡独立 LoRA, 命题 96]    │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【推理层 SRP】部署: metadata 声明 action_chunk_size=1, 内部 VLA chunk=16 预取   │
│   VLA chunk(管「去哪」) ──► 逐步消费 u_chunk(t)                                │
│   伺服头 h_φ(I_wrist, proprio, ℓ)→Δ̂(管「盯准」, <20ms)                         │
│   u = u_chunk + γ_DCP·clip(λΔ̂, ±2cm/±5°)   γ_DCP: DCP 阶段门控(R30 DCP)      │
│   监督: Δ(t)=g*−EE(t), g*=抓取时刻 EE 位姿(官方成功演示全自动反推, 零标注)      │
│   安全: 死区 3mm + 冲突自检(反向 3 步→停用+重查询) + 干扰物语义门               │
│   离线验证: Shift×Lag 偏移回放(借 U-LAG 协议, 0–10cm 合成偏移, 零真机)          │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【数据层 FSP+OBJ-Anchor】                                                      │
│   OBJ-Anchor: 物品锚库(v: DINOv2, p: g* 先验, ℓ: VLM 描述) ← 官方 32k          │
│               未见物品 → 最近邻检索 → 指令锚定改写(「像透明的杯子」) → 阈值门    │
│   FSP: 榜单/runs 分诊 → 32×5 网格严重度 top-K → 20–50 eps 定向补丁             │
│         → SAR 加权 LoRA → 合并门(全域回退<1pp) ; 离线退路: 困难帧重加权×2       │
│   DFW(R30) 全局粗飞轮(500 ep/轮) 与 FSP 格子精补丁(20–50/格) 互补               │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【继承 R30】SAR 步骤对齐奖励 / DCP 双通道进度 / AWR 离线强化 全部保留           │
│ 【部署接口】unibot_submission(F161): control_space=ee | 最小 obs 键集          │
│   | T_a=1 每步回调 | 每步 meta.token | N 端口 8765 起 | P99<200ms             │
└──────────────────────────────────────────────────────────────────────────────┘
```

**论文骨架**:主文《Reward-Annotated Demonstrations: Step-Aligned Offline RL for Humanoid Tabletop Manipulation》(R30 C1–C3)扩容,新增 **C4a 干涉图谱+家族专家化(E97/E98)** 与 **C4b 阶段门控伺服反射层(E99)**;C4b 可独立成文《Chunked Policies Need Reflexes: Stage-Gated Visual Servoing for Humanoid Tabletop Manipulation》;OBJ-Anchor+FSP 合入 C3 数据飞轮章节(小样本双通道)。工件:干涉图谱+偏移标签生成器+锚库,全部可开源。

---

## 1. 符号定义(Formal Definition)

### 定义 38(任务族混合专家 TMoE)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{F}=\{f_1,...,f_M\}$, M=8 | 任务族划分 | E97 干涉图谱可重划;与 SAR 任务族对齐 |
| $r(\ell)\in\Delta^{M-1}$ | 语言条件路由 | ℓ 为 episode 恒定指令(F161);2 层 MLP+softmax |
| $y=\mathrm{VLA}_\theta(x)+\sum_g r_g(\ell)\,\mathrm{LoRA}_g(x)$ | 混合前向 | 底座 θ 冻结;LoRA_g r=16,≈30M/族 |
| $G_{ij}=\cos(\nabla_{\theta_s}L_i,\nabla_{\theta_s}L_j)$ | 干涉矩阵 | 共享参数 θ_s 上的批量梯度余弦,E97 产出 |
| $L_{bal}=\sum_g m_g\log m_g$ | 负载均衡损失 | 防路由塌缩;门:塌缩因子<2.0(A126) |

### 定义 39(伺服反射层 SRP)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $g^*\in\mathbb{R}^6$ | 抓取目标位姿(xyz+rpy) | DCP 判定抓取时刻的 EE 位姿,逐手定义 |
| $\Delta(t)=g^*-\mathrm{EE}(t)$ | 反推偏移标签 | 官方 32k 成功演示全自动生成,零标注 |
| $\hat\Delta=h_\phi(I_{wrist},\mathrm{proprio},\ell)$ | 偏移回归头 | DINOv2-small 冻结(21M)+MLP(<5M);<20ms |
| $u(t)=u_{chunk}(t)+\gamma_{DCP}(t)\,\mathrm{clip}(\lambda\hat\Delta,\Delta_{max})$ | 残差叠加 | γ_DCP∈{0,1};Δ_max=±2cm/±5°;死区 3mm |
| $\gamma_{DCP}$ | 阶段门控 | κ̂∈{approach,align,pregrasp} 且置信>τ |
| conflict | 冲突自检 | 修正与 chunk 方向余弦<−0.5 连续 3 步→停用+重查询 |

### 定义 40(小样本格子补丁 FSP)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $c\in\{1..32\}\times\{1..5\}$ | 任务×泛化维度格子 | 覆盖网格 C∈N^{32×5}(R30 DFW) |
| $sev(c)$ | 格子严重度 | 失败率×步骤分缺口;top-K 选格 |
| $\mathrm{patch}(c)=\mathrm{LoRA}(\theta;D_c,w_{SAR})$ | 补丁 | 20–50 eps;SAR 权重≥1.5×;混合比≤0.05 |
| $\theta'=\theta+\sum_c\alpha_c\Delta\theta_c,\ \alpha_c\propto sev(c)$ | 加权合并 | 采纳门:全域回退<1pp |
| 离线退路 | 困难帧重加权 | SAR 低进度段帧 ×2;零真机零合规风险 |

### 定义 41(物品检索锚定 OBJ-Anchor)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{B}=\{(v_k,p_k,\ell_k)\}$ | 物品锚库 | v=DINOv2 特征;p=g* 位姿先验;ℓ=VLM 描述;建自官方 32k,存储≈2GB |
| $k^*=\arg\max_k\cos(v(o_{obj}),v_k)$ | 最近邻检索 | 相似度<τ_ret 回退原指令(防错误传染) |
| $\ell'=\ell+\mathrm{tmpl}(\ell_{k^*})$ | 指令锚定改写 | 「像{锚点物品}」模板 |

### 定义 35/36/37(SAR/DCP/DFW)与 29–31——继承

R30 的 SAR(9 级阶梯+势函数 Φ)、DCP(状态机+VLM 逆方差融合)、DFW(四类分诊+HER+覆盖网格)全部继承;职责扩展:DCP 增加伺服门控 γ_DCP 与 stall 检测;SAR 增加 FSP 样本权重与困难帧标记。

---

## 2. 算法步骤(Algorithm Steps)

### 离线阶段

```
T1. 干涉图谱(E97):
    8 族×每族 3 任务抽样,共享参数梯度余弦矩阵 G;
    门:A124(≥25% 对 cos<0.3)→ 通过则族重划决策(SAR 族同步),拒绝则 TMoE 降级分析论文;

T2. TMoE 组装(E98):
    BC 全量收敛底座 → 8×LoRA 家族化(路由初始化 one-hot 按任务归属);
    路由器+负载均衡联合训练,语言增广×3;
    对照:全量 BC / 家族独立 LoRA 上界 / 单 LoRA;

T3. SRP(E99,P0 主线):
    g* 提取:复用 DCP 抓取时刻判定,32k 全自动 → 偏移标签 Δ(t)=g*−EE(t);
    伺服头训练(I_wrist+proprio+ℓ→Δ̂);
    Shift×Lag 偏移回放:官方成功轨迹注入 0–10cm 合成偏移,验纠偏(λ/限幅/死区扫参);
    集成:残差叠加+阶段门控+冲突自检;T_a=1 部署压测(E95 复测 P99<200ms);

T4. OBJ-Anchor 锚库+FSP 补丁(E100/E101):
    锚库:v(DINOv2 crop)+p(g* 跨 episode 统计)+ℓ(VLM 描述);
    检索消融:留出物品评测+未见物品维度分解;
    FSP:严重度 top-3 格子→定向采集(或困难帧重加权)→SAR 加权 LoRA→合并门;
```

### 在线阶段(Python伪代码)

```python
def get_action_step(obs):                      # T_a=1:每步回调,伺服每步生效(F161)
    chunk = vla_prefetch.pop_or_wait()         # 内部 K=16 异步预取(后台推理)
    u = chunk.consume_one()                    # 当前步 EE 目标位姿
    stage, conf = dcp_monitor.update(obs)      # DCP 阶段+置信(继承 R30)
    if stage in SERVO_STAGES and conf > tau_conf and not servo_suspended:
        d = servo_head(obs.wrist, obs.proprio, obs.language)    # <20ms
        if norm(d) > DEADZONE:
            u += clip(LAMBDA * d, DELTA_MAX)   # 残差叠加(±2cm/±5°)
        if conflict(u, chunk) > 3:             # 方向余弦<−0.5 连续 3 步
            servo_suspended = True; chunk = vla_requery(obs)
    if dcp_monitor.stalled():                  # 门控关闭且无进度→重查询
        chunk = vla_requery(obs)
    return {'meta.token': TOKEN,               # 每步 token(F161)
            'action.left_ee_pose_gripper_base': u.left,
            'action.right_ee_pose_gripper_base': u.right,
            'action.left_gripper': chunk.g_l, 'action.right_gripper': chunk.g_r,
            'action.pivot': chunk.pivot}

def interference_map(model, tasks):            # E97:干涉图谱(定义 38)
    grads = {t: grad_batch(model, t) for t in tasks}     # 共享参数批量梯度
    G = {(i, j): cosine(grads[i], grads[j]) for i, j in pairs(tasks)}
    return G, reclustering_suggest(G)          # 门:A124

def tmoe_forward(x, lang, theta):              # 定义 38:语言恒定路由
    r = router(prompt_enc(lang))               # episode 内恒定 → 门控无时间噪声
    return vla(x, theta) + sum(r[g] * lora_g(x) for g in range(8))

def fsp_patch(theta, buffer, topK=3):          # 定义 40:格子补丁循环
    cells = rank_by_severity(buffer, GRID32x5)[:topK]
    for c in cells:
        Dc = collect_or_reweight(c)            # 真机 20-50 eps 或困难帧×2(离线退路)
        dtheta = lora_finetune(theta, Dc, weight=sar_weights(Dc))
        cand = merge(theta, dtheta, alpha=severity(c))
        if global_eval(cand) >= global_eval(theta) - 1.0:   # 回退门(命题 98)
            theta = cand
    return theta

def obj_anchor(obs, lang, lib):                # 定义 41:推理时检索锚定(零训练)
    v = dino_embed(crop(obs.cam_high, obs.language))
    k, sim = lib.nearest(v)
    return lang + tmpl(lib.desc[k]) if sim >= TAU_RET else lang   # 阈值门回退
```

---

## 3. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| 干涉图谱(E97) | ≈0.5 GPU·天 | 批量梯度余弦;≈1/10 epoch 成本×抽样 |
| TMoE 组装+训练(E98) | ≈3.0 GPU·天 | 8×LoRA 前向开销 +30%;底座冻结无重训 |
| SRP 训练+回放(E99) | ≈2.0 GPU·天 | 伺服头 <26M;标签全自动;回放零真机 |
| OBJ-Anchor 锚库(E100) | ≈0.5 GPU·天 | 32k 物品特征+g* 统计;存储≈2GB |
| FSP 补丁循环(E101) | ≈1.5 GPU·天 | 单格 0.1 GPU·时;合并门全域评测复用 E96 协议 |
| 组合阶梯(E102) | ≈2.0 GPU·天 | 五组件 ladder;可与 E96 合并执行 |
| 部署推理 | VLA chunk 预取摊平;伺服头 <20ms | T_a=1 每步回调;P99<200ms 预算内(F155/F161) |
| 参数/显存 | <3.2B + <270M | 底座 + 8×LoRA(240M) + 路由器(5M) + 伺服头(26M) |
| R31 新增总算力 | ≈9.5 GPU·天 | P0 主线 E99≈2.0、E97/E98≈3.5;与 E91–E93 共享底座 checkpoint |

---

## 4. 正确性论证

- **命题 96(TMoE one-hot 等价与干涉分解)**:路由逐样本 one-hot 时,混合前向按族分解,BC 损失 $L=\sum_g\pi_g L_g^{LoRA}$,各 LoRA_g 参数块不相交,严格等价于独立家族 LoRA 的数据比例加权和——干涉被参数分区结构性消除;软路由时干涉残余以 $\sum_{g\ne h}r_gr_h|G_{gh}|$ 为上界。实测门 E98:TMoE≥全量 BC+3pp,干涉 top-20% 对 +5pp。
- **命题 97(SRP 残差闭环收缩性)**:设 $E[\hat\Delta]=\Delta+\epsilon,||\epsilon||\le\sigma$,残差更新 $e_{t+1}=e_t-\lambda\hat\Delta_t+w_t$;当 $0<\lambda<2/\lambda_{max}$ 时 $E||e_{t+1}||\le(1-\lambda\sigma_{min})||e_t||+\sigma\sqrt{\lambda}$,几何收缩;clip(Δ_max) 使修正不越出局部线性化域,死区消除噪声抖动,conflict 自检给出有界性兜底(连续反向→停用,退化为原开环策略)。伺服只改控制输入分布中心,不改 SAR 奖励层与策略最优化目标。实测门 E99:回放纠偏 −40%;静态任务 ±1pp。
- **命题 98(FSP 合并不遗忘门)**:补丁以 α_c∝sev(归一化小步长)并入,采纳门要求全域回退<1pp——门控保守投影;混合比≤0.05 时旧分布 KL 漂移有界。实测门 E101:最弱格 +8pp 且全域回退<1pp。
- **命题 99(OBJ-Anchor 迁移有效域)**:未见物品与锚点的策略差异主要由可描述视觉属性承载时,指令锚定使任务相关条件分布保持;τ_ret 门过滤远邻并回退原指令,保证不劣于不改写。实测门 E100:命中>80%,未见物品 +4pp。

---

## 5. 实验设计(E97–E102,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E97 | 干涉图谱诊断:8 族梯度余弦矩阵+重划建议(0.5 GPU·天) | 容量分配依据 | ≥25% 跨族对 cos<0.3;图谱族块状 |
| E98 | TMoE:全量 BC / TMoE / 家族独立 / 单 LoRA(3.0 GPU·天) | C4a 干涉图谱+家族专家 | 平均 +3pp;冲突对 +5pp;路由一致率>95% |
| E99 | SRP:g* 提取+伺服头+Shift×Lag 回放+T_a=1 压测(2.0 GPU·天) | C4b 反射层(P0 押注) | 纠偏 −40%;人为干扰 +5pp;静态 ±1pp;头 <20ms、P99<200ms |
| E100 | OBJ-Anchor:锚库+检索消融+未见物品分解(0.5 GPU·天) | 推理时小样本 | 命中>80%;未见物品 +4pp(零训练) |
| E101 | FSP:格子补丁+合并门+离线退路(1.5 GPU·天) | 训练时小样本 | 最弱格 +8pp;全域回退<1pp |
| E102 | 五组件组合阶梯:R30 底座→+TMoE→+SRP→+OBJ-Anchor→+FSP(2.0 GPU·天) | 叠加性+证据链 | 阶梯单调;总叠加 ≥+5pp |

优先级:E99 P0 主线;E97→E98 P0 副线(诊断先行);E100/E101 P1;E96/E102 汇总入论文。

---

## 6. 风险登记簿 v31(增量,继承 R30)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-TMOE-1 路由依赖语言措辞 | 指令改写漂移 | 指令增广×3+一致率门;退路:高位首帧+语言联合路由 |
| R-TMOE-2 族划分与干涉不匹配 | 增益缩水 | E97 数据驱动重划;退路:M=4 粗粒度 |
| R-TMOE-3 干涉弱于 A124 | E97 拒绝 | TMoE 降级分析论文,资源转投 SRP;全量 BC 兜底 |
| R-SRP-1 伺服-chunk 振荡 | 轨迹抖动/可信度扣分 | 限幅+死区+阶段门控+冲突自检;退路:关闭伺服(纯 VLA) |
| R-SRP-2 g* 判定噪声 | 偏移标签偏差 | DCP 高置信帧+跨 episode 中值;退路:仅 approach 伺服 |
| R-SRP-3 延迟超预算 | 可信度扣分 | <26M 头+T_a=1 压测;退路:T_a=2 隔步修正 |
| R-SRP-4 干扰物误锚定 | 伺服被吸走 | VLA 锚点+语义门;退路:干扰物场景关闭伺服 |
| R-FSP-1 自采数据合规未确认 | 参赛资格 | R-INF-2 书面确认前只跑离线退路 |
| R-FSP-2 合并灾难性遗忘 | 全域回退 | 回退门<1pp+混合比≤0.05;退路:按格子门控推理 |
| R-OBJ-1 检索错误传染 | 未见物品恶化 | τ_ret 阈值门+回退;退路:关闭改写 |
| R-COMB-1 三层叠加交互 | 整体退化 | E102 阶梯消融;逐组件可单独关闭 |
| 继承 R30 风险 | — | R-SAR/DCP/DFW/AWR/INF 全部继承 |

---

## 7. 本轮结论

**一句话押注**:押注「SRP 伺服反射层」——在 VLA 的 K=16 开环 chunk 之上叠加 20ms 级、DCP 阶段门控的腕部视觉伺服残差,用官方成功演示「抓取时刻 EE 位姿」反推偏移做零标注监督,同时命中人为干扰维度、approach/align 精度步骤分、「声明 1 内部 16」接口可信度三处痛点;TMoE(干涉图谱→家族 LoRA,参数层)与 FSP/OBJ-Anchor(格子补丁+检索锚定,数据层)为两翼,三层正交、即插即用、可分别成文。

**最大风险**:E97 若干涉弱于 A124,TMoE 主张落空(退路:分析论文+资源转投);SRP 的 g* 噪声与伺服-chunk 振荡直接威胁「静态任务无损害」门(A128 ±1pp),门控/限幅参数必须在偏移回放中扫参而非真机试错;自采小样本合规(R-INF-2)确认前 FSP 只跑离线退路。**可观测前兆**:E97 图谱无块状结构;E99 回放纠偏 <20%(伺服头欠拟合);E98 路由塌缩因子>2;E101 全域回退>1pp。退路:SRP 关闭即回到 R30 主线(SAR/DCP/DFW/AWR 独立成立);TMoE 降级分析论文;FSP 离线重加权兜底。

**信息来源**(检索日期均为 2026-12-11):
- 官网首页/挑战赛/排行榜:https://unibot.unitree.com —— 官方定位语「单模型多任务」、榜单仍 Coming Soon、32 任务/32000 eps/169h、T00 得分点满分 100
- 提交接口:https://github.com/unitreerobotics/unibot_submission —— README 全文复核:T_a≥1 可声明、每步 meta.token、UNIBOT_SUBMISSION_TOKEN+UNIBOT_CONTROL_SPACE 双环境变量、msgpack/websockets 栈、N 端口 8765 起
- 数据集:https://huggingface.co/datasets?author=unitreerobotics&search=Dex1 —— 32 个 G1_Dex1_* 任务子集全部在线
- 官方自研:https://huggingface.co/unitreerobotics —— UnifoLM-WLA-1.0-Base(model card 空)、WMA-0-Base/Dual、ER-1/ER-Flow(4B)、VLM-Base(8B);WBT_SMPL V3.0 每日更新
- U-LAG:https://arxiv.org/abs/2510.02526 —— 执行中目标重定向+Shift×Lag 压力测试(0–10cm×0–400ms)
- DeltaForge:https://arxiv.org/abs/2611.11856 —— post-hoc MoE VLA,SVD 共享结构合并
- GrowMoE:https://arxiv.org/abs/2612.08445 —— VLA 动作头逐层 MoE+在线 RL(GR00T N1.7)
- 其余:F165 Active Observation(arXiv:2611.30658)/DiffusionVS(arXiv:2606.19397);F166 AM-TEC(arXiv:2612.07450)/W-MoE(arXiv:2612.11015);F167 Pose-Robust Few-Shot VLA(arXiv:2611.24360)/soft-prompt few-shot(arXiv:2609.11310)
- 榜首成功率 <30%:仍为用户提供口径(F152),官方榜单未公开
