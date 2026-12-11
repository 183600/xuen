<!-- ARTIFACT:START -->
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
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V3-RL31 参赛创新研究(灵感循环 R31 · 单模型多任务 / 视觉伺服 / 小样本学习)· session v4 · 第 31 轮

**本轮随机灵感词**:单模型多任务、视觉伺服、小样本学习
**上一轮基础**:UB-V3-RL30(灵感词:论文创新点、数据采集、奖励设计)。事实库 F1–F167、痛点 P-1~P-108、清单 I-1~I-60(活跃 49、冻结 4)、假设 A1–A131、协议 E0–E102、风险登记簿全部继承;本轮做「干涉诊断→反射层→小样本补丁」的深化与修剪。

**轮次编号说明**:任务模板称「第 1 轮」,但状态文件已继承 30 轮事实库(F1–F158)与「迭代优先深化与修剪、不推倒重来」原则,本轮按 **R31** 延续编号,不重置锚点。

**本轮核心洞察**:
1. **灵感词 1 与官方定位语逐字同构(F159)**:官网首页明文「全面检验单模型多任务的通用性能(single-model, multi-task general performance)」——「单模型多任务」不是切入角度而是赛题定义本身。官方数据 32 任务×≈1000 episodes 完全均衡(F156),排除数据不均假设;<30% 天花板(F152)下,32 任务共享一套参数的全量 BC 微调(头部默认做法)中的**任务间梯度干涉/负迁移**成为首要嫌疑且从未被量化(P-105)。本轮把「干涉诊断」提为 P0:E97 用梯度余弦矩阵为 32 任务×8 族画干涉图谱——便宜(0.5 GPU·天)、可发表(多任务 VLA 干涉结构分析),且直接反馈 R30 的 8 族任务划分是否需要数据驱动重划(SAR 的任务族子阶梯同步受益)。
2. **MoE×VLA 已是 2026-11/12 的爆发热点,「用了 MoE」本身将迅速失去差异化(F166)**:GrowMoE(动作头逐层 MoE+在线 RL,GR00T N1.7)、AM-TEC(token 级专家路由)、W-MoE(世界模型引导路由)、DeltaForge(post-hoc SVD 把 N 个独立微调专家合并为单模型)一个月内密集出现,头部方案跟进只是时间问题。但赛制给了两个独有约束:①**语言指令 episode 内恒定**(F161 README)→路由器输入无时间噪声、门控天然稳定,这是其他场景没有的福利;②UniBot 数据天然带任务族结构(R30 SAR 的 8 族)。差异点不是「MoE」而是「**干涉图谱驱动的家族 LoRA 化 + episode 恒定语言路由 + post-hoc 组装不动底座**」(借 DeltaForge 式后验合并哲学,合规且与 R30「底座不动」原则一致)。
3. **视觉伺服的正确角色是「反射层」而非「替代品」——且监督信号在官方数据里免费**:U-LAG(arXiv:2510.02526)证明「执行中目标重定向、低层控制器不动」可作为可插拔模块,并提供 Shift×Lag 压力测试方法论(0–10cm 位移×0–400ms 感知延迟)——恰与位置级 EE 接口兼容(接口本就只允许改 EE 目标位姿,F161)。关键设计 **SRP(Servo Reflex Policy)**:腕部相机+proprio+指令 → 轻量编码器(<10M)→ 回归「距抓取目标的剩余偏移」→ 残差叠加在 VLA chunk 之上;DCP 阶段门控(approach/align/pregrasp 激活)。监督免费:官方成功演示的「抓取时刻 EE 位姿」即目标 g*,全 episode 的反推偏移 g*−EE(t) 就是逐帧回归标签——无需任何物体位姿标注(对 P-103「obs 无物体状态」的第二次绕行,第一次是 R30 的 DCP)。VLA(K=16 chunk≈0.53s 开环盲区)管「去哪」,SRP(每步 <20ms)管「盯准」——人为干扰维度(物体被挪动)正是开环 chunk 的失分主区;U-LAG 的 Shift×Lag 协议可平移为「官方数据偏移回放」离线验证,零真机起步。
4. **小样本学习的两个正确用法都是「补丁」而不是「重训」**:①未见物品维度用 **OBJ-Anchor** 推理时检索锚定(零训练):从官方 32k 提取每物品视觉 embedding+抓取位姿先验,未见物品检索最近邻、指令锚定改写(「像透明的杯子」),伺服头对新颖外观的泛化由指令锚定兜底;②轮间 **FSP(Few-Shot Patching)**:每轮榜单/runs 失败分诊→最弱格子(32×5 网格)定向 20–50 条小样本→SAR 重标注高权重 LoRA→合并门(全局回退<1pp 才采纳)。与 R30 DFW 的关系:DFW 是 500 ep/轮的全局粗飞轮,FSP 是格子级精补丁,共享分诊与 SAR 基建;纯离线退路:无真机时用「官方数据格子内困难帧重加权」等价实现小样本补丁(零真机、零合规风险)。

**本轮新增结构**:
- **TMoE(Task-family Mixture-of-Experts)**:8 族(E97 可数据驱动重划)×LoRA 专家+语言条件路由器;路由 episode 内恒定(F161);post-hoc(BC 全量收敛后再家族 LoRA 化)保底座不变;Switch 式负载均衡辅助损失防路由塌缩;one-hot 退化时严格等价于独立家族 LoRA(命题 96),故家族独立 LoRA 结果天然构成其上界参照。
- **SRP(Servo Reflex Policy)**:每步视觉伺服反射;目标偏移回归头(g* 反推监督);残差限幅(±2cm/±5°)+死区(3mm)+DCP 阶段门控+「与 chunk 方向持续冲突 3 步→停用并请求 VLA 重查询」自检;部署侧 metadata 声明 action_chunk_size=1、内部 VLA chunk=16 异步预取(**声明 1、内部 16**:每步 get_action 都能用最新观测做伺服修正,大模型延迟被预取摊平——接口兼容的关键,F161 确认 T_a 由参赛者声明)。
- **OBJ-Anchor(小样本检索锚定)**:物品 embedding 库(DINOv2 特征+VLM 描述)与抓取先验库(g* 分布)构建自官方 32k;推理时检索最近邻→指令模板锚定改写;相似度阈值门低于则回退原指令(防错误传染)。
- **FSP(Few-Shot Patching)**:格子级补丁循环(缺口×严重度选格子→20–50 eps 定向采集或困难帧重加权→SAR 加权 LoRA→合并门);防遗忘门=A131。
- 与 R30 的 SAR/DCP/DFW 正交:TMoE 是参数层、SRP 是推理层、FSP/OBJ-Anchor 是数据层,全部即插即用,不动底座结构;论文第二贡献线就此成形:《Chunked Policies Need Reflexes: Stage-Gated Visual Servoing for Humanoid Tabletop Manipulation》+ 干涉图谱分析。

**本轮新增假设(A124–A131)**:
- A124 跨族任务对中梯度余弦<0.3 的占比≥25%,干涉图谱呈族块状结构(E97)
- A125 TMoE 使 32 任务平均成功率 +3pp vs 全量 BC,干涉 top-20% 任务对 +5pp(E98)
- A126 指令增广下路由一致率>95%,路由塌缩因子(最大族负载/均匀负载)<2.0(E98)
- A127 Shift×Lag 偏移回放(0–10cm)下 SRP 纠偏误差比开环 chunk 低>40%(E99)
- A128 SRP 真机使人为干扰维度 +5pp,静态任务 ±1pp 内(无损害门)(E99)
- A129 SRP 伺服头单步 <20ms,声明 chunk=1 下端到端 P99<200ms(E99/E95 复测)
- A130 OBJ-Anchor 检索命中率>80%,未见物品维度 +4pp(零训练)(E100)
- A131 FSP 20–50 eps 使最弱格子 +8pp 且合并后全局回退<1pp(E101);五组件阶梯叠加 ≥+5pp(E102)

## 0. 本轮方法

1. **增量核实(R31 外部核查,检索日期 2026-12-11)**——F159 官网首页:官方定位语明文「全面检验单模型多任务的通用性能」,榜单仍 Coming Soon;F160 leaderboard 页仍 Coming Soon,表头=排名/模型用户/平均成功率/步骤分/详情;F161 unibot_submission README 全文复核:接口与 R30 F153/F155 一致无变更(仓库 2 commits/7 stars/6 forks),新增落地细节:action 数组 shape (T_a,…) 且 index 0 先执行、每步必须回传 meta.token、run_server 需 UNIBOT_SUBMISSION_TOKEN+UNIBOT_CONTROL_SPACE 双环境变量、msgpack+websockets 栈——**T_a 由参赛者声明且 ≥1,支持 T_a=1 的每步闭环调用**(SRP 的接口前提);F162 challenges 页:32 任务/32000 eps/169h、T00 得分点满分 100、7 步参赛流程不变;F163 HF 侧 32 个 G1_Dex1_* 任务子集全部在线(HangCup/ZipUp/SpellRobot/Unlock/DisconnectEthernet/ConveyorSorting/FruitSorting/ColorArrangement/ArrangePlates/FoldTowel/OrganizeBookshelf 等);F164 官方自研:UnifoLM-WLA-1.0-Base(Apache-2.0,下载 234/月)model card 为空 README,WMA-0-Base/Dual、ER-1/ER-Flow(4B)、VLM-Base(8B)在列,WBT_SMPL 数据集 V3.0 每日持续更新——官方自研仍在高速扩张,可作对照基线但文档缺失;F165 视觉伺服×学习融合为活跃前沿:U-LAG(arXiv:2510.02526)、Active Observation(2611.30658)、DiffusionVS(2606.19397)、Hybrid VS(2510.25233);F166 MoE×VLA 爆发:GrowMoE(2612.08445)、AM-TEC(2612.07450)、W-MoE(2612.11015)、DeltaForge(2611.11856)、MoE 后门安全(2612.07000);F167 few-shot×VLA:Pose-Robust Few-Shot VLA(2611.24360)、soft-prompt few-shot 适应(2609.11310);检索未见「干涉图谱诊断+家族 LoRA+语言恒定路由」「VLA 上的阶段门控伺服反射层」同款——空间仍在。
2. **动态交叉校准(保留/修剪)**——保留:R30 全部主线(SAR/DCP/DFW/AWR,E91–E96)不动,本轮三层增量与其正交;SRP 复用 DCP 作阶段门控与 stall 检测,SAR 复用为 FSP 的高权重依据,OBJ-Anchor 复用 DCP 的抓取时刻判定提取 g*。修剪/降级:无新冻结;I-51 部署栈增量更新(metadata 声明 action_chunk_size=1、内部 16 异步预取,E95 压测口径按 T_a=1 重验);I-53 内部评测协议吸收 Shift×Lag 偏移回放作为人为干扰维度的离线代理(真机不足时的标准验证法)。
3. **深化**:I-58 TMoE、I-59 SRP+OBJ-Anchor、I-60 FSP 三条新增,其中 I-59 提升 P0(本轮押注);活跃 46→**49 项**(P0 10,P1 37,P2 2;冻结 4)。
4. **修剪与合规**:主干哈希不变;TMoE 为参数层增量(post-hoc LoRA 化不动底座权重)、SRP 为推理层增量、FSP 为数据管线增量;自采小样本数据的合规边界继续挂 R-INF-2(书面确认前 FSP 只跑「困难帧重加权」离线退路)。

## 1. 新增痛点(P-105~P-108)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-105 单模型 32 任务的任务间干涉从未被量化** | F159(官方定位语)、F156(数据均衡)、F152(<30% 天花板) | 全量 BC 微调是头部默认,32 任务共享参数下的梯度干涉/负迁移结构未知;哪个任务在拖累哪个、干涉是否成族,决定了容量分配的全部设计空间,却是零成本可诊断的 |
| **P-106 chunk 开环执行:K=16≈0.53s 时间窗盲区** | F161(动作 chunk 顺序执行至下次调用)、F152(人为干扰为 5 泛化维度之一) | VLA 推理一次管 16 步,窗口内物体位移/人为扰动无法纠正;开环策略在人为干扰维度的失败是结构性的,不是数据量问题 |
| **P-107 未见物品维度:飞轮对零覆盖格子无样本可用** | F152、P-101(官方数据泛化维度空白) | DFW 采集只能补「见过但失败」的格子;「从没见过的物品」在训练分布外,重训与采集都难以覆盖,需要推理时泛化机制(检索/类比/锚定) |
| **P-108 MoE-VLA 同质化风险临近** | F166(2026-11/12 密集出现) | 头部跟进 MoE 后「用了 MoE」不再是贡献;须以独有约束差异化:语言恒定路由、干涉图谱驱动、g* 免费监督、接口兼容(声明 1 内部 16) |

## 2. 动态交叉分析(保留/弃用与理由)

- **TMoE**:保留「post-hoc 家族 LoRA 化+语言恒定路由+负载均衡」;弃用「token 级动态路由(AM-TEC 已做且语言恒定场景无必要)」「重训底座式 MoE(违反底座不动原则)」「任务级 32 专家(过碎,家族粒度即可)」「无诊断先行的 MoE(E97 必须先行,干涉弱则 TMoE 降级为分析论文)」。
- **SRP**:保留「阶段门控+残差限幅+g* 反推监督+声明 1 内部 16」;弃用「端到端伺服替代 VLA(可微映射到 EE 目标的能力不等价)」「图像雅可比数值估计(需深度,接口无深度输入)」「全程伺服(transport/release 阶段残余会打架)」「test-time 训练(合规风险,挂 R-INF-2)」。
- **FSP/OBJ-Anchor**:保留「格子级补丁+合并门+检索阈值门」;弃用「eval 中途在线适应(规则风险)」「新任务 from-scratch 微调(违背通才单模型语义)」「无门直接合并(灾难性遗忘)」。
- **继承修剪**:R30 SAR/DCP/DFW 全部保留;I-53 吸收 Shift×Lag 回放;I-51 按 T_a=1 更新压测口径;无冻结动作。

## 3. 清单条目 I-58/I-59/I-60(七字段全录)

**I-58 干涉图谱诊断+TMoE 家族专家化** [P1]
- **动机**:P-105、P-108;F159(单模型多任务为赛题定义)、F156(数据均衡排除数据不均)、F166(MoE 热点同质化)。
- **与现有方案的差异**:社区是「全量 BC 一把梭」或「MoE 论文级重训」;本条先诊断(E97 梯度余弦干涉图谱)再结构化(post-hoc 家族 LoRA+语言恒定路由),底座不动;one-hot 退化等价独立 LoRA(命题 96),家族独立结果天然为上界参照;干涉弱则降级为分析论文,进可攻退可守。
- **技术可行性**:梯度余弦按 batch 采样估计,成本≈一次 epoch 的 1/10;LoRA 家族化改 forward 不改权重;路由器=指令 embedding(prompt 编码器首 token)→2 层 MLP→softmax(8);负载均衡辅助损失(Switch Transformer 式)成熟。
- **所需资源**:数据=官方 32k 主库;算力=E97 0.5+E98 3.0 GPU·天;模型增量=8×LoRA(r=16,≈30M/族)+路由器<5M。
- **落地步骤**:S1 干涉图谱(E97)→S2 族重划决策(与 SAR 8 族对齐或修正)→S3 post-hoc LoRA 化+路由训练(E98)→S4 vs 全量 BC vs 家族独立对照(E98)→S5 指令增广路由鲁棒性(E98)。
- **风险**:R-TMOE-1 路由依赖语言措辞(指令增广缓解);R-TMOE-2 族划分与干涉结构不匹配(E97 数据驱动重划);R-TMOE-3 干涉弱于假设(A124 拒绝则 TMoE 降级、只保留分析论文);R-TMOE-4 MoE 同质化(F166)。

**I-59 SRP 伺服反射层+OBJ-Anchor 检索锚定** [P0,本轮押注]
- **动机**:P-106、P-107;F161(T_a 可声明 1、每步调用)、F165(U-LAG 可插拔重定向+Shift×Lag 方法论)、F152(人为干扰/未见物品两维度失分)。
- **与现有方案的差异**:U-LAG/DiffusionVS 是独立伺服框架,不处理任务语义;VLA 社区是开环 chunk;本条把伺服做成 VLA 之上的反射层——DCP 阶段门控(approach/align/pregrasp 激活)、残差限幅+冲突自检、与异步 chunk 预取共存;g* 反推监督使训练零标注成本;OBJ-Anchor 使伺服对未见物品获得指令级锚定。声明 1/内部 16 的部署形态是接口层的独立小创新。
- **技术可行性**:编码器=DINOv2-small 冻结(21M)+2 层 MLP 头(<5M);监督Δ(t)=g*−EE(t) 从官方成功演示全自动提取(g* 由 DCP 抓取时刻判定);残差直接加在 EE 目标位姿(base 系)上,无需雅可比;伺服头 20ms 级;Shift×Lag 回放验证零真机。
- **所需资源**:数据=官方 32k(g* 提取+偏移标签全自动);算力=E99 2.0 GPU·天;模型增量=伺服头<26M;部署显存+<1GB。
- **落地步骤**:S1 g* 提取器(复用 DCP)+偏移标签生成(E99)→S2 伺服头训练(E99)→S3 Shift×Lag 偏移回放验证(E99)→S4 残差叠加+门控+冲突自检集成(E99)→S5 T_a=1 部署压测(E95 复测)+真机小样本(有 G1 时)。
- **风险**:R-SRP-1 伺服与 chunk 振荡(限幅+死区+方向门);R-SRP-2 g* 判定噪声(DCP 高置信帧+跨 episode 统计);R-SRP-3 延迟超预算(20ms 头+T_a=1 压测);R-SRP-4 干扰物误锚定(VLA 锚点+语义门);R-SRP-5 未见物品外推失败(OBJ-Anchor 指令锚定兜底)。

**I-60 FSP 小样本格子补丁** [P1]
- **动机**:P-107;F152(5 泛化维度)、A131;few-shot×VLA 先例(F167)。
- **与现有方案的差异**:DFW 是全局粗飞轮(500 ep/轮);FSP 是格子级精补丁(20–50 ep/格,缺口×严重度选格),SAR 加权使少量样本高信噪比,合并门防遗忘;纯离线退路=官方数据格子内困难帧重加权(零真机、零合规风险);与 OBJ-Anchor 组成「推理时(检索)+训练时(补丁)」的小样本双通道。
- **技术可行性**:LoRA 单格微调 0.1 GPU·时;合并用加权参数平均(α_c∝格子严重度);困难帧重加权=SAR 低进度段帧加权 2×,一行损失代码。
- **所需资源**:数据=每格 20–50 eps(有真机)或 0(离线退路);算力=E101 1.5 GPU·天;人力=每轮 0.5 天遥操作。
- **落地步骤**:S1 格子严重度排序(E101)→S2 定向采集或重加权(E101)→S3 SAR 加权 LoRA 微调(E101)→S4 合并门验证(E101)→S5 轮间迭代(E101)。
- **风险**:R-FSP-1 自采合规(R-INF-2,离线退路兜底);R-FSP-2 合并遗忘(门=回退<1pp);R-FSP-3 过拟合小样本(SAR 加权+混合比≤0.05)。

## 4. 形式化定义

### 定义 38(任务族混合专家 TMoE)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{F}=\{f_1,...,f_M\}$, M=8 | 任务族划分 | E97 干涉图谱可重划;与 SAR 族对齐 |
| $r(\ell)\in\Delta^{M-1}$ | 语言条件路由 | ℓ 为 episode 恒定指令;2 层 MLP+softmax |
| $y=\mathrm{VLA}_\theta(x)+\sum_g r_g(\ell)\,\mathrm{LoRA}_g(x)$ | 混合前向 | 底座 θ 冻结;LoRA_g 挂注意力/MLP |
| $G_{ij}=\cos(\nabla_{\theta_s}L_i,\nabla_{\theta_s}L_j)$ | 干涉矩阵 | 共享参数 θ_s 上的批量梯度余弦 |
| $L_{bal}=\sum_g m_g\log m_g$ | 负载均衡损失 | m_g 为 batch 内族 g 平均路由质量;防塌缩 |
| one-hot 退化 | $r$ 逐样本独热 | 严格等价独立家族 LoRA(命题 96) |

### 定义 39(伺服反射层 SRP)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $g^*\in SE(3)_{5D}$ | 抓取目标位姿 | DCP 判定抓取时刻的 EE 位姿(xyz+rpy),逐手定义 |
| $\Delta(t)=g^*-\mathrm{EE}(t)$ | 反推偏移标签 | 官方成功演示全自动生成,零标注 |
| $\hat\Delta=h_\phi(I_{wrist},\mathrm{proprio},\ell)$ | 偏移回归头 | <26M(DINOv2-small 冻结+MLP);<20ms |
| $u(t)=u_{chunk}(t)+\gamma_{DCP}(t)\,\mathrm{clip}(\lambda\hat\Delta(t),\Delta_{max})$ | 残差叠加 | γ_DCP∈{0,1} 阶段门控;Δ_max=±2cm/±5°;死区 3mm |
| $\gamma_{DCP}(t)$ | DCP 门控 | κ̂ 阶段∈{approach,align,pregrasp} 且置信>τ 时为 1 |
| $\mathrm{conflict}$ | 冲突自检 | 伺服修正方向与 chunk 方向余弦<−0.5 连续 3 步→停用+重查询 |

### 定义 40(小样本格子补丁 FSP)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $c\in\{1..32\}\times\{1..5\}$ | 任务×泛化维度格子 | C∈N^{32×5} 覆盖网格(R30 DFW) |
| $sev(c)$ | 格子严重度 | 失败率×步骤分缺口;选 top-K 格 |
| $\mathrm{patch}(c)=\mathrm{LoRA}(\theta;D_c^{20\sim50},w_{SAR})$ | 补丁 | SAR 权重≥1.5×;混合比≤0.05 |
| $\theta'=\theta+\sum_c\alpha_c\Delta\theta_c,\ \alpha_c\propto sev(c)$ | 加权合并 | 采纳门:全域回退<1pp |
| 离线退路 | 困难帧重加权 | SAR 低进度段帧 ×2,零真机 |

### 定义 41(物品检索锚定 OBJ-Anchor)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{B}=\{(v_k, p_k, \ell_k)\}$ | 物品锚库 | v=DINOv2 特征,p=抓取位姿先验(g* 分布),ℓ=VLM 描述;建自官方 32k |
| $k^*=\arg\max_k \cos(v(o_{obj}), v_k)$ | 最近邻检索 | 相似度<τ_ret 则回退原指令 |
| $\ell'=\ell+\mathrm{tmpl}(\ell_{k^*})$ | 指令锚定改写 | 「像{锚点物品}」模板注入 |
| 条件 | 属性差异主要在可描述视觉维度 | 命题 99 的有效域 |

### 定义 35/36/37(SAR/DCP/DFW)与定义 29–31——继承

R30 的 SAR/DCP/DFW 与 R27/R28 辅助组件全部继承;DCP 新增职责:伺服门控 γ_DCP 与 stall 检测(伺服停用后仍无进度→请求 VLA 重查询);SAR 新增职责:FSP 样本权重与困难帧标记。

## 5. 算法步骤

### 离线阶段

```
T1. 干涉图谱(E97):
    8 族×每族 3 任务抽样,共享参数梯度余弦矩阵;
    输出:干涉图谱(族块状?)+族重划建议;门:A124(≥25% 对 cos<0.3)

T2. TMoE 组装(E98):
    BC 全量收敛的底座 → 8×LoRA 家族化(路由初始化=one-hot 按任务归属);
    路由器+负载均衡联合训练(语言增广×3);
    对照:全量 BC / 家族独立 LoRA 上界 / 单 LoRA;

T3. SRP 构建与验证(E99):
    g* 提取(复用 DCP 抓取时刻判定,32k 全自动)→偏移标签 Δ(t);
    伺服头训练(I_wrist+proprio+ℓ → Δ̂);
    Shift×Lag 偏移回放:官方成功轨迹注入 0–10cm 合成偏移,验纠偏;
    残差叠加+门控+限幅+冲突自检;T_a=1 部署压测(E95 复测);

T4. OBJ-Anchor 锚库与 FSP 补丁(E100/E101):
    锚库构建:v_k(DINOv2)+p_k(g* 统计)+ℓ_k(VLM 描述);
    检索消融:训练集物品留出评测;未见物品维度分解;
    FSP:严重度 top-3 格子补丁→合并门→全域回归评测;
```

### 在线阶段(Python伪代码)

```python
def get_action_step(obs):                       # T_a=1:每步都回调,servo 每步生效
    chunk = vla_prefetch.pop_or_wait()          # 内部 K=16 异步预取(后台推理)
    u = chunk.consume_one()                     # 取出当前步 EE 目标位姿
    stage, conf = dcp_monitor.update(obs)       # DCP 阶段+置信(继承 R30)
    if stage in SERVO_STAGES and conf > tau and not servo_suspended:
        d = servo_head(obs.wrist, obs.proprio, obs.language)   # <20ms
        if norm(d) > deadzone:
            u += clip(LAMBDA * d, DELTA_MAX)    # 残差叠加(限幅 ±2cm/±5°)
        conflict_check(u, chunk)                # 持续冲突 3 步→suspend+requery
    if dcp_monitor.stalled():                   # 门控关闭且无进度→重查询
        chunk = vla_requery(obs)
    return wrap(u, gripper=chunk.gripper_now)   # 含 meta.token 每步回传(F161)

def interference_map(model, tasks):             # E97:梯度余弦干涉图谱
    grads = {t: grad_batch(model, t) for t in tasks}     # 共享参数采样
    G = { (i,j): cosine(grads[i], grads[j]) for i,j in pairs }
    return G, reclustering_suggest(G)           # 门:A124 ≥25% 对 <0.3

def tmoe_forward(x, lang, theta):               # 定义 38:语言恒定路由
    r = router(prompt_enc(lang))                # episode 内恒定
    return vla(x, theta) + sum(r[g]*lora_g(x) for g in range(8))

def fsp_patch(theta, buffer, topK=3):           # 定义 40:格子补丁循环
    cells = rank_by_severity(buffer, grid32x5)[:topK]
    for c in cells:
        Dc = collect_or_reweight(c)             # 真机 20-50 eps 或困难帧×2
        dtheta = lora_finetune(theta, Dc, weight=sar_weights(Dc))
        theta_c = merge(theta, dtheta, alpha=severity(c))
        if global_eval(theta_c) > global_eval(theta) - 1.0:   # 回退门
            theta = theta_c
    return theta
```

## 6. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| 干涉图谱(E97) | ≈0.5 GPU·天 | 批量梯度余弦,≈1/10 epoch 成本×8 族抽样 |
| TMoE 组装+训练(E98) | ≈3.0 GPU·天 | 8×LoRA 前向开销 +30%,底座冻结无重训 |
| SRP 训练+回放(E99) | ≈2.0 GPU·天 | 伺服头 <26M;偏移标签全自动;回放零真机 |
| OBJ-Anchor 锚库(E100) | ≈0.5 GPU·天 | 32k 物品 crop 特征+g* 统计,存储≈2GB |
| FSP 补丁循环(E101) | ≈1.5 GPU·天 | 单格 0.1 GPU·时;合并门全域评测复用 |
| 组合阶梯(E102) | ≈2.0 GPU·天 | 五组件 ladder 消融 |
| 部署推理 | VLA chunk 预取摊平;伺服头 <20ms | T_a=1 每步返回,延迟预算内(F155/F161) |
| 参数/显存 | <3.2B + <270M | 底座+8×LoRA(240M)+路由器(5M)+伺服头(26M) |
| R31 新增总算力 | ≈9.5 GPU·天 | P0 主线 E99 ≈2.0;E97/E98 与 R30 E91–E93 可共享底座 checkpoint |

## 7. 正确性论证

- **命题 96(TMoE one-hot 等价与干涉分解)**:当路由 r 为逐样本 one-hot 时,混合前向按族分解,BC 损失 $L=\sum_g \pi_g L_g^{LoRA}$,各 LoRA_g 梯度块不相交,等价于独立家族 LoRA 的按数据比例加权和——干涉被参数分区结构性消除;软路由时干涉残余以 $\sum_{g\ne h}r_g r_h\cos(G_{gh})$ 上界。实测门 E98:TMoE ≥ 全量 BC+3pp 且干涉 top-20% 对 +5pp。
- **命题 97(SRP 残差闭环收缩性)**:设真偏移 Δ 与估计 Δ̂ 满足 $E[\hat\Delta]=\Delta+\epsilon$,||ε||≤σ;残差更新后误差 $e_{t+1}=e_t-\lambda\hat\Delta_t+w_t$,当 0<λ<2/λ_max(J) 时期望误差几何收缩 $E||e_{t+1}||\le(1-\lambda\sigma_{min})||e_t||+\sigma\sqrt{\lambda}$;clip(Δ_max) 保证修正不越出局部线性化域,死区消除测量噪声抖动;conflict 自检构成有界性兜底(连续反向→停用,退化为原开环策略)。伺服只改控制输入分布中心、不改 SAR 奖励层与策略最优化目标。实测门 E99:回放纠偏误差 −40%;静态任务 ±1pp。
- **命题 98(FSP 合并不遗忘门)**:补丁以 α_c≤sev 归一化的小步长并入,且采纳门要求全域评测回退<1pp——合并是「门控的保守投影」;混合比≤0.05 时旧分布 KL 漂移有界,回退门是充分条件的直接实现。实测门 E101:最弱格 +8pp 且全域回退<1pp。
- **命题 99(OBJ-Anchor 迁移有效域)**:未见物品 o 与锚点 k* 的策略差异主要由可描述视觉属性(颜色/形状/尺寸)承载时,指令锚定改写使策略条件分布 $P(a|o,\ell')\approx P(a|o_{k^*},\ell_{k^*})$ 的任务相关分量保持;阈值门 τ_ret 过滤远邻(错误传染),回退保证不劣于不改写。实测门 E100:检索命中>80%,未见物品 +4pp。

## 8. 实验设计(E97–E102,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E97 | 干涉图谱诊断:8 族梯度余弦矩阵+族重划建议(0.5 GPU·天) | 容量分配设计依据 | ≥25% 跨族任务对 cos<0.3;图谱呈族块状 |
| E98 | TMoE 组装与对照:全量 BC / TMoE / 家族独立 / 单 LoRA(3.0 GPU·天) | 论文 C4a(干涉图谱+结构化容量) | 平均 +3pp;干涉 top-20% 对 +5pp;指令增广路由一致率>95% |
| E99 | SRP:g* 提取+伺服头+Shift×Lag 回放+T_a=1 压测(2.0 GPU·天) | 论文 C4b(反射层,本轮押注) | 回放纠偏 −40%;人为干扰 +5pp;静态 ±1pp;伺服头 <20ms、P99<200ms |
| E100 | OBJ-Anchor:锚库+检索消融+未见物品分解(0.5 GPU·天) | 推理时小样本泛化 | 命中>80%;未见物品 +4pp(零训练) |
| E101 | FSP:格子补丁+合并门+离线退路(1.5 GPU·天) | 训练时小样本补丁 | 最弱格 +8pp;全域回退<1pp |
| E102 | 五组件组合阶梯:R30 底座→+TMoE→+SRP→+OBJ-Anchor→+FSP(2.0 GPU·天) | 叠加性与论文证据链 | 阶梯单调不减;总叠加 ≥+5pp |

优先级:E99(SRP)为 P0 主线;E97→E98 为 P0 副线(诊断先行);E100/E101 为 P1;E96/E102 汇总入论文(《Reward-Annotated Demonstrations...》扩为双贡献,或反射层独立成文《Chunked Policies Need Reflexes》)。

## 9. 风险登记簿 v31(增量,继承 R30)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-TMOE-1 路由依赖语言措辞 | 指令改写时路由漂移 | 指令增广×3 训练+一致性门(E98);退路:任务指纹(高位首帧+语言联合路由) |
| R-TMOE-2 族划分与干涉结构不匹配 | TMoE 增益缩水 | E97 数据驱动重划;退路:M=4 粗粒度 |
| R-TMOE-3 干涉弱于 A124 | E97 拒绝 | TMoE 降级为分析论文,资源转投 SRP;全量 BC 兜底 |
| R-SRP-1 伺服与 chunk 振荡 | 轨迹抖动/可信度扣分 | 限幅+死区+阶段门控+冲突自检;退路:全程关闭伺服(纯 VLA) |
| R-SRP-2 g* 判定噪声 | 偏移标签偏差 | DCP 高置信帧+跨 episode 中值统计;退路:仅 approach 阶段伺服 |
| R-SRP-3 延迟超预算 | 可信度扣分 | <26M 头+T_a=1 压测(E95 复测);退路:T_a=2(隔步修正) |
| R-SRP-4 干扰物误锚定 | 伺服被吸走 | VLA 锚点+语义门(指令物品类别校验);退路:干扰物场景关闭伺服 |
| R-FSP-1 自采数据合规未确认 | 参赛资格 | R-INF-2 书面确认前只跑离线退路(困难帧重加权) |
| R-FSP-2 合并灾难性遗忘 | 全域回退 | 回退门<1pp+混合比≤0.05;退路:不合并,按格子门控推理 |
| R-OBJ-1 检索错误传染 | 未见物品恶化 | τ_ret 阈值门+回退原指令;退路:关闭改写 |
| R-COMB-1 三层叠加交互不可预测 | 整体退化 | E102 阶梯消融,逐组件可单独关闭 |
| 继承 R30 风险 | — | R-SAR/DCP/DFW/AWR/INF 系列全部继承 |

## 10. 本轮结论

**一句话押注**:押注「SRP 伺服反射层」——在 VLA 的 K=16 开环 chunk 之上叠加 20ms 级、DCP 阶段门控的腕部视觉伺服残差,用官方成功演示「抓取时刻 EE 位姿」反推偏移做零标注监督,同时命中人为干扰维度、approach/align 精度步骤分、以及「声明 1 内部 16」的接口级可信度三处痛点;TMoE(干涉图谱→家族 LoRA,参数层)与 FSP/OBJ-Anchor(格子补丁+检索锚定,数据层)作为两翼,三层正交、即插即用、可分别写成论文贡献。

**最大风险**:①E97 若干涉弱于 A124,TMoE 主张落空(退路:分析论文+资源转投);②SRP 的 g* 判定噪声与伺服-chunk 振荡会直接伤害「静态任务无损害」门(A128 ±1pp),门控与限幅参数需要在回放里扫参,而非真机上试错;③自采小样本合规(R-INF-2)未确认前 FSP 只能跑离线退路。**可观测前兆**:E97 干涉图谱无块状结构;E99 回放纠偏 <20%(伺服头欠拟合信号);E98 路由塌缩因子>2;E101 全域回退>1pp。退路:SRP 关闭即回到 R30 主线(SAR/DCP/DFW/AWR 全部独立成立);TMoE 降级为分析论文;FSP 离线重加权兜底。

**信息来源**(检索日期均为 2026-12-11):
- 官网首页/挑战赛/排行榜:https://unibot.unitree.com(index/challenges/leaderboard.html)——官方定位语「单模型多任务」、榜单仍 Coming Soon、32 任务/32000 eps/169h、T00 得分点满分 100
- 提交接口:https://github.com/unitreerobotics/unibot_submission——README 全文复核,T_a≥1 可声明、每步 meta.token、双环境变量、msgpack/websockets 栈
- 数据集:https://huggingface.co/datasets?author=unitreerobotics&search=Dex1——32 个 G1_Dex1_* 任务子集全部在线
- 官方自研:https://huggingface.co/unitreerobotics——UnifoLM-WLA-1.0-Base(model card 空)、WMA-0、ER-1/ER-Flow、VLM-Base;WBT_SMPL V3.0 持续更新
- U-LAG:https://arxiv.org/abs/2510.02526(执行中目标重定向+Shift×Lag 压力测试)
- DeltaForge:https://arxiv.org/abs/2611.11856(post-hoc MoE VLA,SVD 共享结构合并)
- GrowMoE:https://arxiv.org/abs/2612.08445(VLA 动作头逐层 MoE+在线 RL)
- 其余:F165 Active Observation(2611.30658)/DiffusionVS(2606.19397);F166 AM-TEC(2612.07450)/W-MoE(2612.11015);F167 Pose-Robust Few-Shot VLA(2611.24360)/soft-prompt few-shot(2609.11310)
- 榜首成功率 <30%:仍为用户提供口径(F152),官方榜单未公开
<!-- IDEA:END -->
