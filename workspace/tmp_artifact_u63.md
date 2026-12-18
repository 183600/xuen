## 63. OptChunk 滚动优化 · TriagePort 任务三分类 · AutoDecomp 自动归纳 · SCOPE + LGR/TIR + PAS/SSF/UAP/FLA（UniBot-V1 竞赛特化 · 承接 U62）

### 0. 检索核查更新（本轮检索日期：2026-12-18；U57–U62 的 S1–S53 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1-复核 | 排行榜/Runs/主页直抓 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html ；https://unibot.unitree.com/ | **状态再变化**：连续 6 轮「JS 应用壳」后，本轮三页均返回 **Tencent Cloud EdgeOne 安全拦截页**（「请求已被站点的安全策略拦截」，requestTime 1797562739 ≈ 2026-12-18）——匿名抓取通道被 WAF 封锁。**维持 U59 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2/33.8；s_f≈13.2–13.4），登录复核优先级再升 |
| S5-复核 | GitHub atom + org 仓库搜索 + README raw | https://github.com/unitreerobotics/unibot_submission/commits/main.atom ；https://github.com/orgs/unitreerobotics/repositories?q=unibot ；https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 仍 **2 commits**（最新 2026-08-21 v2）；org 搜索确认无其他 unibot 相关仓库；README 复核一致（metadata/get_action/reset、joint/ee 互斥、4 相机 480×640、token 握手） |
| S6-复核 | HF 官方集合明细 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 | 32 任务不变（全部 lastModified 2026-10-14、非 gated、集合 lastUpdated 2026-09-11）；**新量化**：每任务 969–1533 episodes（最少 PaperCupStacking 969、最多 ColorArrangement 1533），**合计 33,276 episodes**；fps 30、4×640×480 AV1；数据集相机名 head_stereo_left/right + wrist_left/right **vs 接口 cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist——E0-⑪ 新核对项** |
| S46-复核 | org 数据资产全量 | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000&sort=lastModified | org 478、G1_Dex1 149 不变；**12 月增量**：G1_WBT_SMPL_Inspire_* 全身遥操批量（12-11/12，66+ 数据集）+ unitree_pingpong_datasets（12-16）+ blog-assets（12-14）；**挑战 32 数据集与 117 个非挑战 G1_Dex1 均零更新**——官方资产线活跃但挑战数据冻结 |
| S54-新 | SITCOM | https://arxiv.org/abs/2510.04041 | MPC 式推理时算力框架：学习动力学模型多步 rollout + 奖励式轨迹选择，包住任意预训练 VLA，「变 one-shot VLA 为鲁棒长时程规划器」——**I589 直接锚**；差异：其需学习动力学全 rollout，我方 Tier-1 无动力学（价值头选择）、Tier-2 解析运动学——把模型基控制限定在可靠域 |
| S55-新 | Dubot（VLA-MPC Co-Location） | https://arxiv.org/abs/2611.30177 | VLA 慢推理 + MPC 高频控制在单 GPU 协同调度（空间分区/块级协同/块内融合 + QoS 调度优化器）——证明「VLA+MPC」是公认架构且瓶颈在系统工程；我方用 **chunk 边界节奏**（接口原生）规避其调度复杂度 |
| S56-新 | PRESAGE | https://arxiv.org/abs/2612.14886 | training-free CBF 安全层（生成时软引导/执行时 MPC 滤波）包住冻结生成式策略，generator/embodiment-agnostic，保护全臂+携带物避碰——I589 执行滤波层与 E17/E18 安全红线的共享技术；零训练零改动 |
| S57-新 | TSV（Think/SteerACT/Verify） | https://arxiv.org/abs/2612.24688 | 双时间尺度框架：Think 在控制回路外按需做子任务规划与重规划，SteerACT 控制率执行（16.6ms/调用），Verify 校验；骨干冻结防灾难遗忘——任务分解**运行时路线**锚；我方差异：I591 离线归纳替代 LLM 运行时分解（控制回路无 LLM，延迟安全） |
| S58-新 | 运动学正则化动作抽象发现 | https://arxiv.org/abs/2612.28315 | 变分框架从未分段演示**无监督发现**动作抽象（12-17 公布）；核心洞察=有效抽象应捕捉可操作片段——**I591 分割环节直接锚** |
| S59-新 | Skill4Harness（Emerge-Harness） | https://arxiv.org/abs/2612.22178 | 技能专用 VLA 组织为可调用 harness（显式组织/调用/单独改进各技能）——I586 技能条件化与 I582 适配器轴的路线旁证；其技能词表人工组织 vs 我方 I591 自动归纳 |
| S60-新 | 分层 MPC 摊销 + 前置条件规划 | https://arxiv.org/abs/2612.27272 ；https://arxiv.org/abs/2612.12812 | H-JEPA 两级潜空间自顶向下梯度 MPC 的摊销（宏动作提案降搜索成本）；多阶段操作中「前置条件任务规划+连续执行规划」分离——最优控制×分层规划两条线在 2026-12 汇聚的证据；S60 与 S54/S55/S57 共同支撑 I589/I591 的架构判断 |

**双源与待核状态**：榜单连续七轮无法静态复核（本轮升级为 WAF 拦截，登录复核优先级最高）；飞书规则（S7）未人工核读——干扰细则未知（E0-⑦）；数据集 2026-10-14 变更内容未逐任务核对（E0-⑧）；同名双版本差异未核（E0-⑨）；预训练池 117 数据集格式未核（E0-⑩）；**数据集↔接口相机命名映射未核**（新，E0-⑪）；reset 时限未知（R623/E15-⓪ 维持）。

**关键核算（沿用 + 本轮细分）**：$s=100p+(1-p)s_f$；p 每抬 1pp ≈ +0.87s；**单个任务 +1pp ≈ +0.027s、+4pp ≈ +0.11s**（广度优先的算术依据）。本轮按任务面细分：**I589-Tier-1 长时程面** 11 任务×3–5pp（任务级）→ 总 p +1.0–1.7pp（s +0.9–1.5）；**I589-Tier-2 精度面** 8 任务×1–3pp（在 I587 基础上的增量）→ 总 p +0.25–0.75pp（s +0.2–0.65），**与 I587 的 p +1.0–2.0pp 互斥核算取 max**（I587+Tier-1 组合 ≈ p +2.0–3.5pp → s +1.7–3.0）；I590 本身不直接产分，是**资源放大器**（把既有点的达成率浪费转化为有效增益，保守估计全清单增益 ×1.2–1.3）；I591 为成本型点（I583/I584 构建从 days/task → 小时级全量 + I586/I589 标签覆盖扩展）。

### 1. 本轮新证据分析（对 U62 判断的修正与强化）

**P-接口语义与最优控制的同构性（本轮最重要的架构洞察）**：接口是 chunk 制（get_action 返回 K 步块、块边界重调、v2 支持观测式跳帧堆叠）——这天然就是一个**滚动时域（receding horizon）节奏**：块内开环、边界重规划。VLA 把「优化」摊销进了权重，但块内执行是纯开环：31% 长时程任务上复合误差累积，且 VLA 输出的块间质量方差（生成式模型的多样性）被 argmax 之外全部丢弃。SITCOM（S54）证明在 VLA 外面套「rollout+选择」能显著提升长时程表现；Dubot（S55）证明业界已把「VLA+MPC」当作默认混合架构在做系统工程。UniBot 学术面检索（S38）显示**没有参赛相关公开工作**在此层做文章——「接口原生的滚动优化」是本轮最强的差异化机会，且失败模式是安全降级（退化为原块）。

**P-任务分解自动化时点成熟**：三个信号汇聚：①S58（12-17 当日）给出无监督动作抽象发现的变分框架；②TSV（S57）证明「规划在回路外、控制在回路内」的双时间尺度可落地（16.6ms/调用）；③我方首次拿到 32 数据集 episode 数量（合计 33,276、每任务约 1000）——规模足以支撑跨 episode 对齐聚类。U62 的 I583/I584 人工构建（即使族表降本后）+ I586 标签导出受锚点覆盖限制 + I589 价值头需要 (obs,σ,a)→Δu 标签——三个下游需求共用同一个「分割+对齐+原语映射」管线（I591），一管线四消费。

**P-数据量化新细节与命名疑点**：每任务 969–1533 episodes（fps 30、4×640×480 AV1）确认了预训练池与价值头训练的数据充足性；数据集相机命名（head_stereo_left/right）与接口命名（cam_*_high/wrist）不一致——大概率是同一物理相位的两套命名（stereo 左右=high 双目），但映射关系、image_resize 约定、fps 对齐（数据 30fps vs 部署控制频率）必须在 E0-⑪ 核对，直接影响 I586/I589 训练-部署分布一致性。

**P-WAF 封锁的信息学含义**：官网匿名通道被 EdgeOne 拦截（S1）——外部信息面进一步收窄（叠加 S38 学术零命中、S52 竞品写文未出现），**I588「内部失败是唯一矿藏」的判断被强化**；同时登录复核（人工）成为榜单快照的唯一途径，优先级升至 P0 首日动作。

**P-差异化定位的算术与拥挤轴判断**：单个任务 +1pp 仅 ≈+0.027s → 广度优先（8 个精度任务各 +4pp = +0.87s，与单任务豪赌 +30pp 同量级但风险分散）；所有人训练同一 32 公开数据集 → p 侧的「数据优势」轴被抹平，s_f 池（I578）与系统层（I587/I589）成为两个不对称竞争位；标准化 API（S5 复核）→ 接口同构，差异只能在 get_action 内部——U62 栈的位置恰好在此。I590 把这些算术制度化成 triage 表。

### 2. 方案总体架构（SCOPE + LGR + TIR + PAS + SSF + UAP + FLA + PGS + OPT）

```
                    ┌──────────────── 离线（承 U62 + 本轮新增）────────────────────────────┐
                    │【I591】自动归纳管线：变点分割→对齐聚类→playbook/验证/预算/(σ,u)标签     │
                    │    （E19 审计门 ≥85%；人工 I583/I584 存量为降级路径）                  │
                    │【I584+】任务文法 KG：权威 32 族表（I591 为归纳引擎，人工为兜底）        │
                    │【I588】失败挖掘：episode 级 PR + 任务级聚合视图 → 喂 I590             │
                    │【新 I590】triage 表：攻/守/弃 → I572/I579/I582/评测算力再分配          │
                    │【新 I589-训练】价值头 V_θ：锚点监督 Δu 回归（I591/I569 标签）          │
                    │【I586-训练】(σ,u) 条件化（承 U62，E16 门）；【SCOPE+】117 预训练池     │
                    │ I583 剧本库（DAG 选项）；I585 参考统计（双通道）；I581-b 预检套件      │
                    └───────────────▲──────────────────────────────────────────────────────┘
                                    │ 权重/路由表/剧本库/价值头/画像表/KG/参考分布
┌───────────────────────────────────┴────────────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；U60 ⓪–⑧ 全保留）                                            │
│ reset()：I576 语言缓存 → 剧本加载（I591 产物/人工降级）→ I585-a reset 探针               │
│ get_action(obs) @ chunk 边界：                                                          │
│ ⓪ I576 语言路由 + 簇 adapter 选择（I582）                                    [D0/D1]    │
│ ① I562 残差接触 e_arm/e_grip → q_t；I587-a 跟踪偏差自校准 b̂ → 动作前馈       [D0<1ms]   │
│ ② I570 进度信念 + 阶段验证问题（I583 q_k）+ 故障诊断                          [D1<50ms]  │
│ ②½-a I580 意图前馈 + I586 条件供给（σ_k,u_k→VLA）；②½-b I578 事件确认        [D1]      │
│ ②¾ I585-b 双通道哨兵（世界漂移+策略偏移）→ 保守模式                           [D1]      │
│ ④ I572 得分预算规划（I590 triage 先验：攻加权/守护盾/弃早park）                [D0]      │
│ ⑤ I571 目标+技能+进度条件化 VLA 出块                                         [D2]     │
│ ⑤⅔【新 I589-T1】chunk 价值选择：Best-of-K 采样（或扰动）→ V_θ argmax         [D2 内]    │
│ ⑤½【I589-T2↑】精度相位 MPPI（I587-c 螺旋 warm-start+保底；PRESAGE 式 CBF 执行滤波）      │
│ ⑤¾ I587-b 相位依赖控制档（chunk 减半+限速降档，I567/I577 联动）                [D0]      │
│ ⑥ I575 软截断安全尾；⑦ I577 延迟补偿外推 + I567 率限平滑；⑧ 可选延迟垫片                  │
│ 块内：开环执行 + I570 事件中止 → I583 rewind → 边界重规划（滚动时域节奏）                  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

分层说明：I589-T1 在 D2 预算内（K×小头前向，目标 <20ms）；I589-T2 在动作流层（解析代价，无网络推理），I587-c 保留为保底；I590 全离线（产出先验表供 I572 查表）；I591 全离线（产出四消费件）；PRESAGE 式 CBF 滤波为可选共享层（训练自由、与 I575/I567 兼容）。

### 3. 创新点清单（I561–I588 承 U62 保留；I589/I590/I591 本轮新增全展开）

**保留段（要点重述，全文见 U59–U62）**：I561 轴对齐轻增强 · I562 残差接触证据 · I569 步骤锚图 · I570 进度验证器 · I571 目标+技能+进度条件化 VLA · I572 得分预算规划器 · I574 回顾重标注引擎 · I575 软截断安全尾 · I576 语言接地路由器 · I577 分级推理栈 · I578 干扰感知护盾 · I579 生成式场景锻造 · I580 意图前馈护盾 · I581 评测可用性工程 · I582 任务隔离联邦聚合 · I583 TaskPlaybook（DAG 选项）· I584 TaskGrammarKG（权威 32 族表）· I585 RealObsSentinel（双通道）· I586 SkillProgCond（技能-进度条件化）· I587 FineMicro（精度带柔顺微操作三层）· I588 FailMine（失败驱动研发闭环）。工程卫生：I567 平滑限速 · I568 N 端口 serving。

---

**I589 OptChunk（chunk 级滚动优化双层包裹：把最优控制装进接口原生节奏；本轮新增）**
- **动机**：接口是 chunk 制（块内开环、边界重规划）=天然滚动时域，但当前 VLA 块执行是纯开环：31% 长时程任务复合误差累积、生成式 VLA 的块间多样性被 argmax 之外全部丢弃；现有栈只有事后 rewind（I583）没有事前机制。SITCOM（S54）证明 rollout+选择可变 VLA 为长时程规划器；Dubot（S55）证明 VLA+MPC 是公认混合架构；PRESAGE（S56）提供 training-free 执行安全层。
- **与现有方案的差异**：SITCOM 需**学习动力学**全轨迹 rollout；我方两点降维：①Tier-1 无动力学模型——锚点监督的进度价值头直接对候选块打分（标签=块后 Δu，由 I591/I569 自动导出），推理成本 K×小头前向（D2 内）；②Tier-2 把模型基控制限定在解析运动学+接触带几何可靠的精度相位（I587-c 的闭环升级）。与 Dubot 差异：其解决跨块高频协同调度（系统工程重）；我方接受 chunk 边界的慢节奏（接口原生），块内用「事件中止+rewind」替代高频反馈。
- **组件**：①**Tier-1 块价值选择**：候选集=VLA 的 K 个独立采样（生成式优先，分布内最安全）或原块+扰动（确定性 VLA 兜底）；V_θ(o,σ,a)→Δ̂u 回归，选择 â=argmax[V−λ·C_safety]；**失败模式=退化为原块**（原块在候选集内）。②**Tier-2 精度相位 MPPI**：触发门同 I587-c（σ∈{插,旋/锁}∧验证「对准未插入」∧残差∈接触带∧非漂移保守模式）；螺旋轨迹作 warm-start，MPPI 采样扰动→解析代价 J=对准误差+接触带违约罚+平滑罚→加权更新；执行前 CBF 滤波（PRESAGE 式，全臂+携带物）。③**价值头训练**：离线用 32 数据集演示块（锚点 Δu 标签）+ 轻量视觉编码器；上线后用策略自回放数据 DAgger 式微调（R627）。
- **技术可行性**：零接口改动（全在 get_action 内）；Tier-1 增量=K−1 次小头前向+1 次 VLA 多采样（若 VLA 支持流式采样则近零）；Tier-2 增量=I587-c 基础上加采样-加权循环（无网络）；价值头=轻量训练（1–2 天 GPU）。
- **所需资源**：价值头训练 1–2 天；Tier-2 实现 2–3 天（在 I587-c 上）；E18 评测算力（复用 E8/E17 框架）；无新数据（标签由 I591/I569 供）。
- **落地步骤**：①价值头数据准备（依赖 I591/I569 标签流，P0 末）；②E18-① 价值头审计（留出任务 AUC/agreement）；③Tier-1 E18-② 消融（≥随机选择、不劣于原块才进链）；④Tier-2 E18-③ 消融（vs I587-c 螺旋，安全红线碰撞率不增）；⑤DAgger 自回放微调（P2）。
- **风险**：价值头分布偏移（专家演示 vs 策略自身状态——R627：DAgger 微调+候选集以原块为中心）；延迟超 D2（K 限制 4–8+小头蒸馏+预算测量先行）；MPPI 接触相位模型失配（域限定：预接触对准+接触带内；验证门退出；I587-c 螺旋保底；CBF 执行滤波）。

**I590 TriagePort（32 任务攻/守/弃三分类：差异化定位的制度化；本轮新增，策略型）**
- **动机**：四个事实——所有队伍同一 32 公开数据集（p 侧数据轴被抹平）；分数算术广度优先（单任务 +1pp ≈ +0.027s）；榜单不可见（定位只能对分数结构）；接口同构（差异只能在 get_action 内部系统层）。U58–U63 六轮的「哪个值得做」靠直觉，剩余时间收紧后错配代价放大。
- **与现有方案的差异**：文献的 multi-task 资源分配多用验证集准确率均摊；我方差异：①triage 由 **I588 PR 的任务级聚合**驱动（数据决定而非直觉）；②三分类直接映射到**既有模块的先验表**（I572 预算/I579 预算/I582 容量/评测算力）——不新增在线模块；③「弃」≠弃权——s_f 地板仍由 I578/I585 守住，只是不再投入 p 侧资源。
- **组件**：①**triage 表**：每任务一行{p̂、Δp̂ 先验、cost、分类、理由、关联实验}；②**分类规则**：攻=PT(i)=Δp̂_i/cost_i≥θ_a 且 p̂_i∈[p_lo,p_hi]（阈值带，任务最接近可 crossed 的局部门槛）；弃=连续 R 轮 p̂_i≤ε 且 PT<θ_p；守=其余；③**消费接线**：I572（弃组默认早 park、攻组 advance 权重升）、I579（增强预算 w_i∝PT_i）、I582（适配器容量攻组加权）、E 系列评测算力分配；④**「不做清单」**：不自采全任务数据、不堆模型参数、不赌玄学泛化。
- **技术可行性**：纯离线脚本（复用 I588 PR 表+评测历史）；每轮重分类（弃→攻需新证据）。
- **所需资源**：1 天实现；无算力；无接口改动。
- **落地步骤**：①triage 表首版（用 U59 快照+U62 族表先验，P0）；②接 I572/I579/I582 权重（P1）；③随 I588 每轮迭代更新（P1 起）。
- **风险**：错杀（可攻任务被判弃——R628：弃判需连续 R 轮证据+PR 复审+「弃仍守 s_f」底线）；过拟合内部评测分布（泛化场景与内部有差——triage 只调资源比例不改提交完整性）。

**I591 AutoDecomp（32 数据集子任务文法自动归纳：一管线四消费；本轮新增）**
- **动机**：33,276 episodes 的重复结构从未被自动挖掘；I583/I584 人工构建随扩展线性增长；I586 标签导出与 I589 价值头训练都受锚点覆盖限制——三个下游需求共用同一个「分割+对齐+原语映射」管线。
- **与现有方案的差异**：TSV（S57）用 LLM 运行时分解（延迟敏感、骨干冻结但有 Think 环节延迟）；我方**离线归纳+轻量运行时消费**（控制回路无 LLM）。S58（12-17）止步于抽象发现；我方落地为**可执行工件**（playbook DAG+验证问题+阶段预算+标签流）。与人工 I584：成本 days/task → 脚本小时级全量+4 任务人工审计；一致性跨 32 任务统一。
- **组件**：①**变点分割**：本体+视觉多模态特征，运动学正则化（S58 式变分目标），最短段先验防过碎；②**跨 episode 对齐**：锚点约束 DTW → 任务级子任务词表 → 聚类映射到 8 KG 原语；③**子任务画像**：时长分布、前置/后置描述子（视觉区域+夹爪状态）、成功证据事件、失败签名先验（I588 归因回流）；④**四消费产出**：playbook DAG（I583，含验证问题与预算）+(σ,u) 标签流（I586）+Δu 块标签（I589 价值头）+KG 节点扩充（I584）。
- **技术可行性**：全离线；分割/对齐为经典方法+轻量变分模型；人工审计工具（并排可视化）复用 E0-⑨ 脚本。
- **所需资源**：实现 3–4 天（含审计工具）；分割算力轻量（CPU/单 GPU）；无新数据。
- **落地步骤**：①4 任务审计版（PackBag/ColorArrangement/PlugCharger/SpellRobot，与 E16-⓪ 同批，E19：agreement≥85%）；②过审后全量 32 任务归纳；③四消费件回归测试（I583 剧本可用性、I586 标签量提升、I589 价值头数据就位）；④每任务审计抽检（10% 人工复核，持续）。
- **风险**：分割质量（双臂/接触相位变点模糊——R629：E19 门槛+最短段先验+人工抽检+降级路径=人工存量继续用）；过碎导致阶段预算碎片化（min_len 先验+合并规则）；对齐歧义（锚点约束+簇一致性校验）。

### 4. 形式化定义（U63 定义 221–223；196–220 承 U58–U62 有效）

**定义 221（OptChunk 双层滚动优化）**：①Tier-1：候选集 $\mathcal A_t=\{a^{(i)}\}_{i=1}^K$，$a^{(1)}=a^{VLA}$（原块），其余为 VLA 独立采样（生成式）或 $a^{VLA}+\xi_i$（扰动）。价值头 $V_\theta(o_t,\sigma_k,a^{(i)})\to\widehat{\Delta u}$（锚点弧长进度回归，标签由演示块自动导出）。选择 $\hat a=\arg\max_i[V_\theta-\lambda_s\max(0,-\mathrm{CBF}(a^{(i)}))]$；$a^{(1)}\in\mathcal A_t$ 保证失败模式=退化为原块。②Tier-2（精度相位 MPPI）：触发门同定义 219-③；warm-start $U_0$=螺旋轨迹；迭代 $U\leftarrow U+\alpha\sum_i w_i \epsilon^{(i)}$，$w_i\propto\exp(-J_i/\tau)$，$J=\sum_t[\|e_{align}(u_t)\|^2+M\cdot\mathbb 1[u_t\notin B_{contact}]+w_s\|\Delta^2 u_t\|^2]$；模型=解析运动学+接触带几何（无学习动力学）；执行前 CBF 滤波 $\hat h(q)\ge0$（PRESAGE 式，全臂+携带物）；退出/保底=定义 219-③ 全套。频带划分：Tier-2 只在精度相位激活，块内 D0/D2 混合。

**定义 222（任务三分类）**：任务级优先级 $\mathrm{PT}(i)=\widehat{\Delta p}_i/\mathrm{cost}_i$（Δp̂ 先验随实验回溯更新，承定义 220）。分类：**攻** = $\mathrm{PT}(i)\ge\theta_a\wedge \hat p_i\in[p_{lo},p_{hi}]$（阈值带）；**弃** = $\hat p_i\le\epsilon$ 连续 $R$ 轮 $\wedge\ \mathrm{PT}(i)<\theta_p$；**守** = 其余。消费：I572 先验（弃组默认早 park、攻组 advance 权重 $\uparrow$）；I579/I582 预算权重 $w_i\propto \mathrm{PT}_i$（弃组归零）；评测算力同权重。弃组仍守 s_f 地板（I578/I585 不减配）；弃→攻需新证据（I588 PR 表）。

**定义 223（自动归纳目标）**：给定任务 τ 演示集 $\mathcal D_\tau$，分割 $S^*=\arg\max_S[\sum_{b\in S} L_{kin}(b)+L_{lang}(b)-\lambda|S|-\mu\sum_b\max(0,l_{min}-|b|)]$，其中 $L_{kin}$ 为段内运动学一致性（速度/夹爪状态平滑）、$L_{lang}$ 为段与原语簇的一致性；跨 episode 锚点约束对齐得子任务词表 $V_\tau$，簇映射到 8 KG 原语。产出四消费件：$P_\tau$（playbook DAG+验证问题+阶段预算）、$Z_\tau$（σ,u 标签流，κ_z 门控承定义 218）、$\mathcal L_{\Delta u}$（块级 Δu 标签，定义 221 价值头）、KG 节点扩充（I584）。E19 门槛：4 审计任务上自动分割 vs 人工锚点 agreement≥85%，否则该任务降级为人工存量。

### 5. 算法伪代码（U63 增量；U62 §5 的 I583/I584/I585/I586/I587/I588 部分继续有效）

```python
# ── I591 归纳管线（离线；P0 审计 4 任务 → P1 全量）────────────────────
def induce_playbook(self, task, episodes, kg):
    segs = [seg_multimodal(ep, kin_reg=True, min_len=CFG.l_min)   # ① 变点分割
            for ep in episodes]
    vocab = align_and_cluster(segs, anchor_constrained=True)      # ② 锚点约束对齐
    prim_map = map_to_primitives(vocab, kg.primitives)            # → 8 原语
    if audit_agreement(task, vocab, manual_anchors) < 0.85:       # E19 门
        return MANUAL_FALLBACK[task], None                        # 降级：人工存量
    pb  = build_dag(vocab, prim_map)                              # ③④ DAG+预算+验证问题
    Z   = export_sigma_u(segs, prim_map)                          # → I586 标签流
    dLu = export_chunk_du(segs, prim_map)                         # → I589 价值头标签
    return pb, (Z, dLu)

# ── I589-Tier-1 chunk 价值选择（在线 ⑤⅔，D2 预算内）───────────────────
def select_chunk(self, obs, lang, ctx):
    a_vla = self.vla(obs, lang, ctx.cond, ctx.adapter)
    if self.vla.supports_sampling:                                # 生成式：K 独立采样
        cands = [a_vla] + self.vla.sample(obs, lang, ctx.cond, K=CFG.K-1)
    else:                                                         # 确定性：扰动兜底
        cands = [a_vla] + [a_vla + noise(CFG.sig_i) for _ in range(CFG.K-1)]
    scores = [self.value_head(obs, ctx.sigma, a) for a in cands]  # Δu 回归小头
    pen    = [CFG.lam_s * max(0, -self.cbf_margin(a)) for a in cands]
    return cands[argmax_diff(scores, pen)]                        # 失败模式≈原块

# ── I589-Tier-2 精度相位 MPPI（升级 I587-c；螺旋= warm-start+保底）──────
def mppi_precision(self, obs, ctx):
    if not (ctx.sigma in {INSERT, ROTATE_LOCK}
            and ctx.verifier.streak_no >= CFG.m_s
            and ctx.contact.in_band and ctx.drift_mode != \"conservative\"):
        return self.spiral_fallback(obs, ctx)                     # I587-c 保底
    U = spiral_trajectory(r0=CFG.r0, r_min=CFG.r_min,
                          pitch=CFG.lam, dz=CFG.dz)               # warm-start
    for _ in range(CFG.n_mppi):                                   # 解析代价，无网络
        eps_u = sample_perturb(U, CFG.kappa)
        J = [align_cost(obs, u) + CFG.M * (not in_band(u))
             + CFG.w_s * smooth(u) for u in eps_u]
        U = U + CFG.alpha * weighted_update(eps_u, J)             # MPPI 权重更新
    return cbf_filter(U[:CFG.n_exec])                             # PRESAGE 式执行滤波

# ── I590 triage 重分类（离线，随 I588 每轮）────────────────────────────
def retriage(self, pr_table, eval_hist):
    cls = {}
    for task in TASKS:
        pt = pr_table.gain(task) / pr_table.cost(task)            # 定义 222
        if eval_hist.p(task) <= CFG.eps and eval_hist.streak(task) >= CFG.R:
            cls[task] = \"PARK\"                                    # 弃：早 park，守 s_f
        elif pt >= CFG.theta_a and CFG.p_lo <= eval_hist.p(task) <= CFG.p_hi:
            cls[task] = \"ATTACK\"
        else:
            cls[task] = \"DEFEND\"
    self.i572_priors.update(cls)      # 弃组早 park；攻组 advance 权重升
    self.i579_budget.update(cls)      # 增强预算 w∝PT（弃组归零）
    self.i582_weight.update(cls)      # 适配器容量攻组加权
    return cls
```

### 6. 复杂度与资源预算（增量；U58–U62 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I591 分割/对齐/归纳 | 离线（审计先行） | O(N_ep×T) 多模态变点 + 对齐聚类 | 实现 3–4 天，分割轻量（CPU/单 GPU） |
| I589 价值头训练 | 离线 | 轻量视觉编码器+回归头 | 1–2 天 GPU；标签由 I591/I569 供 |
| I589-T1 块选择 | 在线 | K×小头前向，目标 <20ms | D2 预算内；K=4–8 |
| I589-T2 精度 MPPI | 在线 | 解析代价采样循环，无网络推理 | 实现 2–3 天（I587-c 基础上） |
| I590 triage | 离线 | 脚本，复用 I588 PR 表 | 1 天 |
| CBF 执行滤波 | 在线 | O(1)/步 解析不等式 | <1ms/步 |
| E18/E19 消融 | 离线评测 | 各 ≈ E8 算力 | 复用评测框架 |

### 7. 实验设计（E0–E17 承 U62 有效；新增 E18/E19；E0-⑨⑩⑪ 维持）

- **E18 OptChunk 消融（I589，P1–P2）**：①价值头审计先行：留出 4 任务上 Δ̂u 预测 vs 锚点实测（Spearman≥0.6 且方向正确率≥80% 才进②）；②Tier-1 消融：{仅原块 / 随机 K 选 / 价值选择} × 长时程 11 任务——**进链门槛：价值选择 ≥ 随机 +1.5pp 且 ≥ 原块（不退化）**；③Tier-2 消融：{I587-c 螺旋 / MPPI(螺旋 warm-start)} × 精度 8 任务，安全红线（碰撞/场景扰动率不增）同 E17，微搜索触发精度≥60%、退出正确率≥90% 承接；④延迟预算测量：D2 内 K×小头实测（超 20ms 则 K 降档或蒸馏）。预期：Tier-1 长时程 11 任务 +3–5pp（任务级）、Tier-2 在螺旋基础上再 +1–3pp。
- **E19 归纳审计（I591，P0–P1）**：4 任务（PackBag/ColorArrangement/PlugCharger/SpellRobot）自动分割 vs 人工锚点 agreement≥85%（与 E16-⓪ 同批同门槛）；分段数/时长分布合理性检查；过审后全量归纳 + 四消费件回归（I583 剧本可用性人工评审、I586 标签覆盖率提升量化、I589 价值头数据就位确认）；持续：每任务 10% 人工抽检。回归护栏：任何任务审计不过 → 该任务降级人工存量（不影响其他任务）。
- **E0-⑪（命名映射核对，P0）**：数据集相机名（head_stereo_left/right, wrist_left/right）↔ 接口相机名（cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist）映射关系 + image_resize 约定 + 数据 30fps 与部署控制频率对齐——直接影响 I586/I589 训练-部署分布一致性；方法：README §2 全文精读 + 1 数据集样本帧与接口 obs 并排比对。

### 8. 风险登记（R594–R626 承 U62 有效；新增 R627–R629）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R627 价值头分布偏移/延迟超限 | 块选择劣化或 D2 超时 | 中 | DAgger 式自回放微调；候选集以原块为中心；K=4–8 限制+小头蒸馏+预算测量先行；E18-②「不劣于原块」门槛 |
| R628 triage 错杀/分布过拟合 | 可攻任务被弃、资源错配 | 中 | 弃判需连续 R 轮证据+PR 复审；「弃仍守 s_f 地板」（I578/I585 不减配）；triage 只调资源比例不改提交完整性 |
| R629 分割噪声污染四消费件 | playbook/标签/预算被污染 | 中 | E19 门槛（≥85%）+最短段先验+合并规则+10% 人工抽检；降级路径=人工存量继续用（I591 失败不推翻 I583/I584 存量） |

**最大风险（更新）**：仍为 R594+R595（评分点错位与示范外失败）；本轮三点的风险结构均带「安全降级」出口（Tier-1 退化为原块、I591 降级人工存量、I590 弃判需多重证据），不改变主轴风险结构。

### 9. 分阶段技术路线图（增量更新；框架承 U62 §9）

| 阶段 | 时间 | 本轮增量内容 | 闸门增量 | 回滚点 |
|---|---|---|---|---|
| **P0 基线冲刺** | 第 1–2 周 | + I591 审计版（4 任务，与 E16-⓪ 同批）+ 审计工具；+ I590 triage 表首版（U59 快照+族表先验）；+ I589 价值头数据准备（依赖 I591/I569 标签流）；+ E0-⑪ 命名映射核对；+ 承 U62 全部 P0 项（I587-a/I584 族表/E0-⑨⑩/失败库落盘） | G1 既有项 + **E19 审计绿（≥85%）** + E0-⑪ 映射表产出 | tag v0.1 |
| **P1 主线** | 第 3–6 周 | + I591 全量归纳（过审后）+ 四消费件回归；+ E18-①② Tier-1 消融与进链裁决；+ I590 接入 I572/I579/I582 权重；+ 承 U62 全部 P1 项（E16 条件化训练/I587-b,c 与 E17/I588 PR 首版/I583 DAG） | G2 新增：**E18-② 价值选择≥随机+1.5pp 且不劣于原块**；triage 弃判全部有 PR 证据；承 U62 G2 项（E16-③、E17 红线） | tag v0.2 |
| **P2 数据与收尾** | 第 7 周起 | + E18-③ Tier-2 MPPI vs 螺旋裁决（过红线才入链）；+ 价值头 DAgger 自回放微调；+ I590 随 I588 每轮迭代；+ 承 U62 全部 P2 项（预训练池混入/I586 全量+MoE 裁决/I585 双通道全量/sim2real 台账） | G3 既有项（预检/金丝雀/哨兵三绿）+ E18/E19 达标项已入链 + triage 表随版本发布 | tag v1.0（最稳提交） |

### 10. 修剪与继承表（U62→U63）

| 来源 | 处置 | U63 去向 |
|---|---|---|
| U62 I561–I582（SCOPE+PAS+SSF+UAP+FLA） | 保留 | 定义 196–214 继续有效 |
| U62 I583 TaskPlaybook / I584 TaskGrammarKG | 保留+升级 | 构建引擎升级为「I591 归纳+人工审计」；人工存量作降级路径 |
| U62 I586 SkillProgCond | 保留+升级 | 标签流从锚点可靠段扩展为 I591 全 episode 覆盖（E16-⓪ 门槛不变） |
| U62 I587-c 微搜索 | 保留+角色转换 | 原样保留作保底，兼作 I589-Tier-2 的 warm-start（E18-③ 裁决后择优） |
| U62 I588 FailMine | 保留+扩展 | PR 表新增任务级聚合视图 → 喂 I590 triage |
| SITCOM 式学习动力学 rollout（本轮候选） | 暂不采纳 | 成本高，I589 两层（无动力学 Tier-1 + 解析 Tier-2）已覆盖主力收益，留档待 E18 后复议 |
| TSV 式 LLM 运行时分解（本轮候选） | 不采纳 | 控制回路延迟风险；I591 离线归纳替代 |
| 「测试时搜索/重排」「任务难度排序」（本轮候选） | 合并 | → I589-Tier-1 / I590 制度化 |
| U62 E16/E17、R624–R626、S46–S53 | 保留 | 全部有效 |
| U63 新增 | — | I589/I590/I591；E18/E19；定义 221–223；R627–R629；S54–S60；E0-⑪；§9 闸门增量 |

### 11. 一句话押注

最值得押注的创新点：**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用），本轮增量押注 I589-Tier-1「chunk 价值选择」**——三个新点中唯一天然正对 31% 长时程面、失败模式是「退化为原块」（安全降级）、零接口改动、无需动力学模型（锚点监督价值头，I591 供标签）的**事前机制**：SITCOM/Dubot 证明 VLA+最优控制混合是 2026 下半年活跃主线而榜单头部大概率仍是裸 VLA，11 个长时程任务每抬 3–5pp 即总 p +1.0–1.7pp（s +0.9–1.5）；I591 作为其标签供给方在 P0 先行审计（E19 ≥85% 门），I590 作为资源放大器随 I588 每轮迭代，三者共享「数据决定优先级、降级路径必配」的同一纪律。
