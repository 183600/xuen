# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- ARTIFACT:START -->
# UB-V3-RL13 产物:UniBot-V1 参赛创新点清单 v13(R13 · 视觉感知 / 语音交互 / 视觉问答)

## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F89–F100 为本轮(检索日期 2026-12-09)公开来源核查;F1–F88 继承 R1–R12,本轮只做复核,不重复展开。
- **内部事实**:F77–F80 是内部探针/模拟结果,不是官方公开数据;引用时标注「内部」。
- **工作假设**:用户提供的「榜首成功率<30%」无法从公开榜单核实(官网 leaderboard/runs 均为 Coming Soon),本轮仅作为战略假设,不作为事实。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R12;本轮记 **R13**。
- **计数**:R12 活跃 23 项;本轮退役 I-25(按 R12 约定,E31 未跑),新增 I-29(SAVV,P0)/I-30(LIR,P1)→ 活跃 **24 项**(核心 24,无观察位)。
- **本轮主线**:R12 的 MPT 是「度量孪生」(放得准不准、稳不稳);R13 的 SAVV 是「语义孪生」(任务完成没有、该不该停、失败退哪步)。二者共用基座/物体 ID,不互相替代。

---

## 1. 事实库 v13

### 1.1 本轮新增/复核事实(F89–F100)

| ID | 公开事实 | 来源 |
|---|---|---|
| **F89** | 官网 leaderboard/runs 仍为「即将发布 / Coming Soon」;2026-07 媒体称首批评测结果预计 Q3 公布,但截至 2026-12-09 仍无公开排名/成功率/top 方案;「榜首<30%」无法独立核实,继续作为工作假设 | https://unibot.unitree.com/leaderboard.html ;https://unibot.unitree.com/runs.html ;https://post.smzdm.com/p/aom7nmp7/ |
| **F90** | 一个 policy 类:`metadata`/`get_action(obs)`/`reset()`;`observation.language` 是单个 `str`,episode 内不变;观测仅 4 路 RGB + 双臂关节/EE/夹爪/下机身;**无音频、无深度、无力/触觉**;`action_chunk_size≥1`;token 双校验;N 台机器人连续端口 8765..;逐步记录延迟/波动/动作统计 | https://github.com/unitreerobotics/unibot_submission |
| **F91** | 32 个 HF 数据集;单任务约 0.97k–1.53k 段,合计约 33k 段(逐 `info.json` 求和 33,276);LeRobot v3;G1+Dex1;4 相机 640×480@30fps;Apache-2.0;公开卡片未见子目标/失败标签 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| **F92** | VLA-0:Qwen2.5-VL-7B;VLM-Base 在通用图文 VQA + 开源机器人数据上微调,再挂 action head;12 类任务;单策略;LIBERO 平均 98.7;CC BY-NC-SA | https://github.com/unitreerobotics/unifolm-vla ;https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base ;https://huggingface.co/unitreerobotics/UnifoLM-VLM-Base |
| **F93** | WLA-1.0:6B;ER-1-4B 具身推理骨干 + MMDiT flow action expert;64 任务;Apache-2.0;WLA-1.0-Base 2026-09-28 发布;支持 action expert 微调/LoRA;数据清单含 UniBot-V1 | https://github.com/unitreerobotics/unifolm-wla ;https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base |
| **F94** | Guardian:VQA 形式化失败检测,成功 91%/失败 76%,「对象状态/放置错误」仅 61%;RoboJev:27B 成功 judge,域内 95.2% balanced acc、0.993 AUROC,跨域 0.890 AUROC;Progress Probes:VLA 激活线性探针,只用成功演示,AUROC≈0.78,比外部 VLM 监控快 5×–20,000×;PROVE:VLM judge 与人类一致率 86.12%,仿真谓词 69.09%;ViFailback:58,128 VQA 对,恢复提升 22.2%;Phantom Success:成功检查器本身有假成功/静默失败 | https://arxiv.org/abs/2512.01946 ;https://arxiv.org/abs/2610.33718 ;https://arxiv.org/abs/2610.31613 ;https://arxiv.org/abs/2611.33733 ;https://arxiv.org/abs/2512.02787 ;https://arxiv.org/abs/2611.25179 |
| **F95** | LIBERO-Para:改述导致 22–52pp 下降,对象级词汇变化是主因,80–96% 失败在规划层;Rephrase Before You Act:10–20 条规则、不重训,未见任务相对 +16–27%;RoVLA/GSR/APT:指令一致性、语义重绑定、action expert 预训练;多语言评测 30–50% 下降,navigation 占失败 53% | https://arxiv.org/abs/2603.28301 ;https://arxiv.org/abs/2610.10526 ;https://arxiv.org/abs/2605.19678 ;https://arxiv.org/abs/2608.02497 ;https://arxiv.org/abs/2606.12366 ;https://aclanthology.org/2026.acl-long.2066 |
| **F96** | ERVLA:显式 CoT 当自回归 action prefix 会复合误差/延迟,有效的是把语言推理落到具体动作/图像空间;HALO/CoT-VLA:文本推理+视觉子目标有效,但仍需与动作联合优化 | https://arxiv.org/abs/2606.03784 ;https://arxiv.org/abs/2602.21157 ;https://openaccess.thecvf.com/content/CVPR2025/papers/Zhao_CoT-VLA_Visual_Chain-of-Thought_Reasoning_for_Vision-Language-Action_Models_CVPR_2025_paper.pdf |
| **F97** | SoM:编号掩码显著提升 VLM grounding;clutter-robust 工作用 object-centric + SoM;TrySee 动态掩码把验证准确率 +19.5pp;MOKA 用 mark-based VQA 做 affordance | https://arxiv.org/abs/2310.11441 ;https://arxiv.org/abs/2512.22519 ;https://arxiv.org/abs/2610.35687 ;https://arxiv.org/abs/2403.03174 |
| **F98** | 32 任务覆盖放置/插入/铰接/可变形/双臂;多阶段长程任务占相当比例;公开数据以成功轨迹为主,未见到子目标/失败标签;需要自动阶段分割与负例合成 | F91 + 任务名/数据卡 |
| **F99** | 飞书手册需登录/JS;步骤分公式、单模型定义、延迟上限、是否允许深度/3D/离线仿真、N 值均未公开;需邮件确认 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |
| **F100** | 未发现其他同名 UniBot 赛事;Unitree 另有「世界物理AI大赛」,UniBot 是其中挑战赛;继续按 Unitree UniBot 展开 | https://www.unitree.com/cn/challenge/World_Physical_AI_Competition |

> 以上检索日期均为 **2026-12-09**。F89/F99 的不确定性直接决定本轮所有合规结论都必须挂「待规则确认」。

### 1.2 继承核心事实(压缩版;F1–F88)

| 项 | 事实 | 来源 |
|---|---|---|
| 任务/规模 | 32 项真实世界桌面操作;32,000 演示;169 小时;成功率+步骤分自动计算、综合排名 | https://unibot.unitree.com/challenges.html |
| 观测/动作 | 4 路 RGB(左右高位+左右腕部,480×640×3 uint8)、双臂关节、EE 位姿、夹爪、下机身、语言;动作含夹爪/pivot/双臂关节或 EE 位姿;`action_chunk_size≥1`;joint/ee 互斥 | https://github.com/unitreerobotics/unibot_submission |
| 多机/合规 | N 台机器人随机顺序;连续端口 8765..8765+N−1;端口数必须等于 N;共享后端须并发+状态隔离;token 在 metadata 与每步双重校验;逐步记录延迟/波动/动作统计 | 同上 |
| 数据 | 32 个 HF 数据集,约 33,276 段;LeRobot v3;G1+Dex1;4 相机 640×480@30fps;Apache-2.0;成功轨迹为主 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| 基座 | VLA-0(Qwen2.5-VL-7B,VQA 原生,CC BY-NC-SA);WLA-1.0(6B,64 任务,Apache-2.0,Base 2026-09-28) | F92/F93 |
| 双指标 | 官方同时计成功率与步骤分;重试提成功率但拖步骤分;早停省步数但假成功扣成功率 | F89/F90 |

**32 任务清单(按数据集名)**:

| # | 任务 | # | 任务 | # | 任务 | # | 任务 |
|---|---|---|---|---|---|---|---|
| 1 | HangCup | 2 | ArrangePlates | 3 | ArrangeTestTubes | 4 | ZipUp |
| 5 | ColorArrangement | 6 | Unlock | 7 | DisconnectEthernet | 8 | ConveyorSorting |
| 9 | FruitCollection | 10 | FoldTowel | 11 | OrganizeBookshelf | 12 | FruitSorting |
| 13 | SpellRobot | 14 | OrganizePencilCase | 15 | OrganizeStationery | 16 | StackBowls |
| 17 | StoreCups | 18 | OrganizeTools | 19 | PackDoll | 20 | PackBag |
| 21 | PackPhone | 22 | StoreEarphones | 23 | StorePaddle | 24 | PaperCupStacking |
| 25 | PickOutBatteries | 26 | ToolboxStorage | 27 | PlugCharger | 28 | SyringeWaterTransfer |
| 29 | PlugInEthernet | 30 | PlacePhotoFrame | 31 | RemovePinnedNote | 32 | PourOutMedicine |

**任务族归类(按任务名,官方未给分类)**:刚性放置/堆叠/收纳 22;插入/连接 3(PlugCharger、PlugInEthernet、DisconnectEthernet);铰接/精细 4(ZipUp、Unlock、RemovePinnedNote、HangCup);可变形/包装 3(FoldTowel、PackDoll、PackBag)。约 **25/32** 涉及放置/入位终局——这是 R12 MPT 的覆盖面,也是 R13 SAVV 的主要验证场景。

---

## 2. 痛点 v13(P-43~P-48,继承 P-1~P-42)

| 痛点 | 证据 | 失败模式 | 本轮对策 |
|---|---|---|---|
| **P-43 语义成功不可观测** | F90/F91/F94 | API 无 reward/成功信号;成功-only 数据;VLM judge 对「对象状态/放置错误」只有 61%;模型可能「做完了但不知道」或「没做完就停」 | I-29 SAVV:checklist+grounded VQA+progress probe+校准融合 |
| **P-44 成功率-步骤分错位** | F89/F90 | 早停省步数但假成功扣成功率;重试提成功率但拖步骤分;需要校准的 `q_success` 与风险敏感阈值 | I-29 命题 11;E38 双指标闸门;PSV 一次恢复上限 |
| **P-45 长程多阶段无子目标标签** | F91/F96/F98 | 多阶段任务多;公开数据无子目标/失败标签;把 CoT 当 action prefix 会复合误差/延迟 | 自动阶段分割+checklist;旁路 progress/verification;不做 action prefix |
| **P-46 指令文本敏感/歧义** | F95 | 改述 22–52pp、多语言 30–50% 下降;对象词汇是主因;干扰物/未见物体下指代歧义;API 无音频,语音只能走文本侧 | I-30 LIR:改述/ASR 噪声+一次 canonicalization+属性 VQA 消歧;否则并入 I-18 |
| **P-47 校验算力/延迟/单模型** | F90/F94/F99 | 每步跑 27B/8B judge 不可行;N 端口并发;外部 judge 可能被认定为第二模型 | 共享骨干/头、低频 VQA、probe 快路径、热降级;规则不明时退 probe-only/仅 episode 末 |
| **P-48 任务族异质性** | F98 | 放置、插入、折叠、铰接、倾倒、双臂的「完成」定义不同;单一 VQA prompt 覆盖不足 | 按任务族生成 checklist 模板;覆盖度指标;按族校准与回退 |

---

## 3. 假设区 v13(A35–A39,继承 A1–A34)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A35** | SAVV 离线可用:grounded VQA+probe+融合在 8–12 任务上 AUROC≥0.90、balanced acc≥0.85、ECE≤0.10、FPR≤5%、子目标 acc≥0.85、probe AUROC≥0.80、VQA 增量 p99≤30ms | 中 | E37 | probe-only;或仅 episode 末校验 |
| **A36** | LIR 能显著降低改述敏感:相对 canonical 下降≤10pp、歧义消解≥0.9、canonical 不回退>2pt | 中 | E39 | 并入 I-18,不做推理时改写 |
| **A37** | SAVV 在线同时改善成功率与步骤分:+3pt 成功率、−5% 步数、false stop≤2%、恢复≥50%、p99≤150ms、抖动<20ms | 中 | E38/E40 | 关闭早停,仅做 failure detection |
| **A38** | SAVV 在五轴压力下可校准:FPR≤8%、FNR≤20%、主动 re-look 增益≥2pt、成本≤1 步/子目标 | 中 | E41 | VQA 只做 failure detection |
| **A39** | SAVV 可在单模型/单工件内落地:共享骨干/头或零样本,不引入第二策略;p99 达标 | 中低(规则未明) | E37/E40 + 规则确认 | probe-only;零样本;仅 episode 末 |

> 继承假设中,A23–A26 已通过;A27–A30 仍挂 E28–E31;A12–A15 仍挂 E9/E16/E17/E18;A31–A34(MPT)仍挂 E32–E36。E31 未跑,I-25 按 R12 约定退役。R13 不重新裁决这些,只在其上叠加 SAVV/LIR。

---

## 4. 基线 v13(BL-22~BL-26)

| 基线 | 定义 | 用途 |
|---|---|---|
| **BL-22** | R12 完整栈:MPT(M3D+R2S-PT+PSV)+R11 仲裁/治理/评分,**无 SAVV/LIR** | R13 归因基线;注意它本身仍未经 E32–E36 验证,只作内部对照 |
| **BL-23** | BL-22 + 线性 progress probe(仅高频廉价监控,无 VQA) | 隔离 probe 贡献 |
| **BL-24** | BL-22 + 零样本 grounded VQA(仅阶段边界/episode 末) | 隔离 VQA 贡献 |
| **BL-25** | BL-22 + SAVV(probe+VQA+校准融合+风险敏感早停+有界恢复) | SAVV 全栈 |
| **BL-26** | BL-25 + LIR(canonicalization+改述/歧义) | 隔离语言支线 |
| 外部参考 | 微调 WLA-1.0-Base / VLA-0;π0.5/GR00T-N1.5 只作文献对照 | 不承诺跑;用于基座选择 |

> 归因设计:E38 跑 5 臂(BL-22/23/24/25/26)×8 任务×30 episode;若算力只允许两臂,先 BL-22 vs BL-25,再补 BL-23。BL-22 是「MPT 但无语义校验」,正好检验 SAVV 的增量。

---

## 5. 榜单头部方案推断(工作假设,非公开事实)

> 公开榜单未发布(F89),无法识别真实头部团队。以下基于公开模型/论文与赛制做**条件分析**:若「榜首<30%」成立,最可能的头部做法与瓶颈是什么。

### 5.1 头部可能做法

1. **大 VLA 基座 + 全量 32 任务微调**:WLA-1.0/VLA-0、π0.5、GR00T-N1.5、OpenVLA-OFT 类;action chunking、多相机、语言条件。
2. **空间语义预训练**:VLM 骨干带 2D/3D 检测、空间推理、轨迹预测;或 3D 特征适配器。
3. **数据工程**:成功演示重采样、相机增强、语言改述、物体/背景替换;仿真/合成补数据。
4. **测试时技巧**:多动作块采样、时间集成、重试、提示词工程;受步骤分与延迟约束。
5. **工程**:共享后端、量化、缓存、多端口隔离;把 p99 压到可接受范围。
6. **R13 新增观察**:头部可能已用 VLM judge/成功检查器,但 Phantom Success(F94)说明「检查器自身会假成功」;会用 VQA 的团队未必做校准与风险敏感早停。

### 5.2 若榜首<30%,瓶颈在哪

- **度量放置**:2D 语义能定位「大概放哪」,但放准/放平/留间隙仍差(R12 已押 MPT)。
- **语义完成/早停**:API 无成功信号;模型「做完了不知道」或「没做完就停」;这是 R13 的差异化。
- **长尾物理**:插入、透明、反光、可变形、铰接;成功演示覆盖不足,失败恢复缺失。
- **语言改述**:22–52pp 下降(F95);对象词汇与指代歧义是主因。
- **步骤分**:重试提成功率但步数上升;头部可能被「成功率-步骤分」Pareto 前沿卡住。
- **延迟/多端口**:大模型多副本昂贵;共享后端并发抖动;在线重型 judge 不可行。
- **无力量/触觉**:接触/滑移/卡住只能间接推断。

### 5.3 我们的差异化

- **双孪生**:MPT 管「放得对不对」,SAVV 管「任务成没成、该不该停、失败退哪步」;模型无关、可降级、可叠加。
- **不比基座规模,比校验层**:SAVV 用共享骨干上的线性 probe + 低频 grounded VQA,不新增独立策略。
- **不赌无限重试,赌有界闭环**:PSV/SAVV 各一次恢复上限,成功率与步骤分同时优化。
- **不赌全 32 一把梭**:先 8–12 个多阶段放置/收纳任务落地,再按族扩到 32。
- **不赌不存在的音频**:语音交互只做文本侧 LIR;不写 ASR/TTS 死代码。

### 5.4 该抄/不该抄

- **抄**:action chunking、多相机、空间语义预训练、数据增强、共享后端、延迟工程、grounded VQA(SoM)、progress probe、改述增强、verified success/failure 标签。
- **不抄**:纯堆参数、任务专用硬编码、无界重试、在线重仿真、每步跑 27B judge、把 VQA 当 ground truth、把 CoT 当 action prefix、为不存在的音频通道写代码。
- **观察**:若榜单发布,优先抄「多阶段任务的成功轨迹组织/阶段标注方式」,而不是抄模型结构。

---

## 6. 创新点清单 v13

### 6.1 I-29 SAVV:Self-Ask Visual Verification 自问自答视觉校验【P0 · 新核心】

**动机**:R12 的 MPT 把「放置」做成了可计算的度量问题,但 32 项任务的官方指标是成功率+步骤分,而成功信号在 API 中不可见(F90)、训练数据几乎全是成功轨迹(F91)、VLM judge 对「对象状态/放置错误」只有 61%(F94)。因此真正稀缺的不是更大的 VLA,而是一个**可校准地回答「任务完成了吗、现在该停吗、失败退哪步」的语义校验层**。SAVV 用 grounded VQA 做低频语义检查,用基座激活上的线性 progress probe 做高频廉价监控,用校准融合与风险敏感阈值服务 PSV VERIFY/早停/有界恢复;它不替代 MPT,而是把「几何正确」升级为「任务完成」。

**输入/输出**:

- 输入:4 路 RGB、双臂关节/EE/夹爪、语言 `ℓ`;MPT 的物体图 `G_t=(O_t,E_t)`、掩码 `M_t`、放置场 `F_place`、稳定概率 `q_stable`;基座隐藏态 `h_t`(若可取)。
- 输出:checklist 状态 `{z_i}`;`q_subgoal`/`q_task`/`q_stable`;DONE/继续/恢复决策;失败子目标与恢复原语建议;结构化日志。

**checklist 生成**:

1. 从指令解析对象、容器/支撑面、空间关系、数量、顺序(`ℓ` 是唯一语言输入,F90)。
2. 用 EE/物体运动变化点+接触代理做自动阶段分割;跨演示对齐、聚类成任务族模板(F98 无子目标标签)。
3. 生成 `C={(g_i,φ_i,w_i)}_{i=1..m}`:`g_i` 是子目标(自然语言+MPT 物体 ID),`φ_i` 是可验证谓词(几何或 VQA),`w_i` 是风险权重。
4. 谓词模板:`in(obj,container)`、`on(obj,surface)`、`upright(obj)`、`folded(cloth)`、`inserted(plug,port)`、`stacked(a,b)`、`closed(zipper)`、`clear(surface)`、`count(obj)≥k` 等;VQA 问题限 yes/no/which/ordinal/count/before-after。
5. 覆盖度:`cov(C)=|{i:∃VQA 证据 ∧ ∃几何/probe 证据}|/m`;未覆盖子目标必须标记,不能假装覆盖。
6. 负例合成:交换物体、少放一个、留一个子目标未完成、干扰物/遮挡、透明/反光、近似成功帧。

**形式化**:

- 观测量 `o_t=(I_t^1..I_t^4,s_t,ℓ)`;MPT 给 `G_t`、`M_t`、`F_place`、`q_stable`。
- 子目标状态 `z_i∈{0,1}`;VQA 答案 `a_i=VLM(Q_i, SoM(I_t,I_{t-k}); G_t)`;经校准得 `p_i=P(z_i=1|a_i)`。
- progress probe:`r_t=Calibrate(Probe(h_t))`,目标为阶段/进度/成功;只用成功演示训练,线性/2 层 MLP。
- 几何证据 `g_i^geo`:MPT 的 support/containment/clearance/stable;不可用时置空,不伪造。
- 融合:
  $$q_{task}=\sigma\Big(b+\sum_i w_i\,\mathrm{logit}(p_i)+w_r\,\mathrm{logit}(r_t)+w_g\,g^{geo}\Big)$$
  权重在 held-out 上拟合;按任务族做 temperature/isotonic 校准;报告 ECE。
- 子目标完成:`q_subgoal=q_active`;关键子目标需 `q_i≥q_i^{min}`。
- 决策:
  - **DONE** 仅当 `q_task≥q_stop` 且 `q_stable≥q_s` 且所有关键子目标过阈且无 active 子目标;
  - `q_task<q_fail` 或某子目标长期低置信 → 诊断最低 `q_i`,映射到恢复原语(重接近/重抓/重放/重开/重折);
  - 低置信/答案 abstain → 主动 re-look(每子目标≤1 次,受步骤分约束)。
- **硬规则(I-11)**:`q_task<q_stop` 时不得宣布成功;VQA 只能 veto/触发复查,不能单独宣布成功。

**风险敏感早停(命题 11)**:设 `q` 为校准成功率,停止价值 `S(q)=qR_s+(1−q)R_f`,继续一步成本 `c`、继续价值上界 `R_s`。停止当且仅当
$$q\ge 1-\frac{c}{R_s-R_f}.$$
这是「继续仍可能成功」的保守阈值(偏向不早停);E38 在 `false stop≤2%` 约束下可下调,但保留安全裕度。

**算法伪代码**:

```
reset():
  C ← Checklist(language, task_prior)         # 阶段分割+模板+物体ID
  z_i ← pending; probe_hist ← ∅; vqa_budget ← B

get_action(obs):
  1 G_t ← MPT.update(obs)                     # 5–10Hz;掩码/物体图/F_place
  2 h_t ← base.encode(obs)                    # 与策略共享骨干
  3 r_t ← Calibrate(Probe(h_t))               # 每 chunk,<1ms
  4 if 阶段边界 or r_t 低置信 or PSV.VERIFY or episode 末:
       I_S ← SoM(obs.rgb, G_t, 2帧)           # 当前+关键帧;物体ID来自MPT
       for g_i in 活跃/下一子目标 and vqa_budget>0:
           a_i, logit_i ← VQA(Q_i, I_S, G_t)  # yes/no/which/ordinal/abstain
           p_i ← Calibrate(logit_i); vqa_budget -= 1
       q_task ← Fuse(p, r_t, g_geo); q_subgoal ← q_active
  5 if PSV.RELEASE: q_stable ← StableHead(G_t)
  6 if q_task≥q_stop and q_stable≥q_s and 关键子目标全过: DONE
  7 elif q_task<q_fail and recovery_budget>0:
       诊断→重接近/重抓/重放/重开/重折(每 episode≤1次)
  8 return action_chunk + meta.token + 结构化日志
```

**grounded VQA 设计**:

- 用 MPT 掩码做 SoM 编号,问题显式引用物体 ID;只用 2 帧(当前+子目标关键帧),控制带宽。
- 视角:头部高位为主,腕部补遮挡;裁剪物体高分辨率区域;随机化编号顺序,防 shortcut。
- 输出:yes/no logit 差;which/ordinal 用候选集打分;abstain 阈值;自由问答不做奖励。
- 校准:held-out temperature/isotonic;按任务族;ECE 闸门;漂移监控。
- 反幻觉:反事实问题、跨帧/跨视角一致性、证据要求;VQA 只 veto/触发复查。
- 反 Phantom Success:近似成功负例、错误物体状态负例、透明/遮挡负例;人工抽检子集。

**progress probe 设计**:

- 输入:VLA 隐藏态 `h_t`(action token/视觉-语言 pooled),可加本体;线性/2 层 MLP。
- 目标:阶段分类/进度回归/成功二分类;只用成功演示+阶段伪标签;单调性正则可选。
- 校准:isotonic;漂移监控;若隐藏态不可取(WLA-1.0),用视觉/本体/动作块统计特征,失败则 probe-only 退 VQA。
- 成本:<1ms,每 chunk;是 VQA 的低频触发器和热降级后的唯一监控。

**复杂度/资源**:

- probe <1ms/chunk;VQA 只在阶段边界/低置信/VERIFY/episode 末,摊销增量目标 p99≤30ms(E37);融合 <1ms。
- 离线 0.5 GPU·天(E37)+在线 0.5 GPU·天(E38);工程 1–2 周。
- 若 VQA 延迟不达标:缩小 judge/降频/仅 episode 末;仍不达标→probe-only。

**合规/单模型**:

- 优先共享基座骨干(VLA-0 原生 Qwen2.5-VL;WLA-1.0 的 ER-1 需 E37 验证 VQA 能力),VQA 用同一骨干的不同 head/adapter,仍是一个 policy 类。
- 若规则把 VQA judge 判为第二模型:退共享骨干/零样本/episode 末;再不行→probe-only+几何校验。
- 离线训练/校准;在线确定性推理;不依赖外部网络。

**风险/退役**:

- E37 失败→probe-only/仅 episode 末;E38 失败→关闭早停,仅 failure detection;E41 失败→VQA 只做 failure detection;规则判第二模型→共享骨干/零样本/episode 末。**不把 SAVV 写进主路径,直到 E37/E38 过闸。**

### 6.2 I-30 LIR:Language Instruction Robustness 指令文本鲁棒性【P1 · 条件支线】

**动机**:F95 显示改述导致 22–52pp 下降、多语言 30–50%,对象级词汇是主因;而 API 只有文本语言、无音频(F90)。因此「语音交互」不硬做 ASR/TTS,而是做文本侧 LIR:改述/同义/ASR 式噪声/指代歧义/多语言,推理时一次 canonicalization + 属性 VQA 消歧。

**管线**:

1. **离线增强**:10–20 条改写规则(对象词/动词/语序/量词/指代),ASR 式噪声(同音/漏字/重复),多语言回译;不重训大模型。
2. **推理时 canonicalization**:每 episode 一次,归一化同义词/数量/空间关系;不每步改写。
3. **歧义消解**:多候选物体时,用属性 VQA(颜色/大小/材质/位置)绑定 MPT 物体 ID;仍不唯一则按任务先验选择并记录。
4. **一致性**:子目标问题与原指令比对;矛盾时以原指令为准并降低 `q_task`。
5. **范围**:仅在官方指令存在变体/歧义时启用;否则并入 I-18,不占独立主线。

**闸门/E39**:相对 canonical 下降≤10pp、歧义消解≥0.9、canonical 不回退>2pt;失败→并入 I-18,不做推理时改写。

**资源/风险**:0.3 GPU·天;风险是模板过拟合、canonicalization 错误、额外延迟;失败退路明确。

### 6.3 升级项

| 项 | R13 升级 | 理由/闸门 |
|---|---|---|
| **I-8 后果头** | 共享 trunk 增加 progress/success/stable 三头;progress 头即 SAVV 快路径;success 头用 VQA/几何标签校准 | 一头多用,零新增基座;E37/E38 |
| **I-28 PSV** | VERIFY = 几何稳定 + 语义完成;DONE 需 `q_task` 与 `q_stable` 同时过阈 | 避免「放稳了但任务没完成」;E38 |
| **I-21 RAMP-D3** | 节点加 verification predicate;边代价加 `V_task`/验证风险;保持 anytime/预算化 | 长程图搜索需要语义完成约束;E38/E40 |
| **I-10 评分** | 加 `V_task`/`V_prog`;早停价值进 `S_plan`;保留 R12 放置场项 | 成功率+步骤分双目标;E38/E40 |
| **I-5 预算** | VQA 预算:probe 每 chunk,VQA 仅阶段边界/低置信;热降级:全量→仅 probe→仅 PSV→R9 | 延迟/多端口合规;E37/E38 |
| **I-18 五轴增强** | 增加改述/ASR 噪声/指代歧义;与 LIR 共用数据管线 | 语言泛化;E39 |
| **I-1 阶段化再标注** | 阶段标签同时用于 checklist 问题生成 | 复用已有标注;E37 |
| **I-23 V_φ** | verified success/failure 作偏好标签;`w_v≤0.15` | 复用 D-Neg/真实负例;E37/E38 |
| **I-11 治理双轨** | 硬规则「`q_task<q_stop` 不得宣布成功」;安全早停 | 防假成功;E38 |
| **I-6 观测预算** | VQA 只用 2 张图(当前+关键帧);头部为主、腕部补遮挡 | 带宽/延迟;E37 |
| **I-3 接触推断** | 夹爪开度/EE 位移/遮挡代理并入 `q_stable` 证据 | API 无力;E38 |

### 6.4 修剪/继承

- **退役 I-25(两轮审议)**:按 R12 约定,未跑 E31 即退役;其延迟预算与 SAVV 竞争,不保留观察位。
- **不新增「语音交互」独立项**:API 无音频,独立 ASR/TTS 是死代码;只保留 LIR 条件支线。
- **不新增「主动视觉」独立项**:主动 re-look 作为 I-29 子机制(每子目标≤1 次,受步骤分约束)。
- **不推翻 MPT**:MPT 仍是 P0;SAVV 复用其物体图/掩码/几何检查,二者是「双孪生」。
- **继承**:I-26/I-27/I-28、I-21/I-22、I-11/I-5/I-13/I-3、I-23/I-24/I-12/I-4′/I-10/I-20/I-8/I-18/I-19/I-17/I-15/I-1/I-6 全部保留;I-8 腿 A 仍退役(F80 内部失败)。

**活跃清单(24)**:

| 优先级 | 创新点 | 状态 |
|---|---|---|
| P0 | I-29 SAVV | 新 |
| P0 | I-26 M3D | 继承 R12 |
| P0 | I-28 PSV | 升级(语义完成) |
| P0 | I-21 RAMP-D3 | 升级(verification predicate) |
| P0 | I-22 VACA-3D | 继承/条件 |
| P0 | I-11 治理双轨 | 升级(安全早停硬规则) |
| P0 | I-5 预算/热降级 | 升级(VQA 预算) |
| P0 | I-13 九机制 | 继承 |
| P0 | I-3 接触推断 | 升级(q_stable 证据) |
| P1 | I-30 LIR | 新 |
| P1 | I-27 R2S-PT | 继承 R12 |
| P1 | I-23 V_φ | 升级(verified 标签) |
| P1 | I-24 双臂边 | 继承 |
| P1 | I-12 3D 检索 | 继承 |
| P1 | I-4′ 检查点感知分层 | 继承 |
| P1 | I-10 评分 | 升级(V_task/V_prog) |
| P1 | I-20 双臂先验 | 继承 |
| P1 | I-8 三头 | 升级(progress/success/stable) |
| P1 | I-18 五轴增强 | 升级(改述/ASR 噪声) |
| P1 | I-19 D-Neg 供给 | 继承 |
| P1 | I-17 动作空间工程 | 继承 |
| P1 | I-15 通道蒸馏 | 继承 |
| P1 | I-1 阶段化再标注 | 升级(checklist 问题) |
| P1 | I-6 观测预算 | 升级(2 帧 VQA) |

---

## 7. 统一部署架构 v13(单模型合规视图 · 云边两层)

```
【云侧 · 离线一次性】(训练/蒸馏/建图/索引/校准/仿真;不进评测在线路径)
  32 数据集(约 33.28k 段)
   → MPT:R12 的 M3D 小头/3D 检索索引/R2S-PT 硬负例/PSV 校准
   → 阶段分割:EE/物体运动变化点+接触代理 → 阶段伪标签 → 任务族模板
   → SAVV:checklist 生成器 + VQA 校准集(SoM 2帧)+ 近似成功/错误状态负例
   → 基座隐藏态上训练 progress/success/stable 三头(冻结基座或轻量 adapter)
   → 校准:temperature/isotonic(按任务族);ECE/漂移基线
   → LIR:改述/ASR 噪声/歧义增强(条件)
   → 打包:基座 + MPT + 三头 + VQA head/adapter + checklist 模板 + 校准参数
      (单工件/多文件,规则待确认)

【边缘 · 在线】(评测机旁;共享后端+N 端口)
reset():清空 episode state/MPT 缓存/PSV 状态/checklist/probe 历史/VQA 缓存;
        加载任务先验与 checklist 模板
get_action(obs):
  1 观测选择(I-6):4 路 RGB(高位 320×240,腕部 160×160/128×128)、EE/夹爪/关节;语言
  2 MPT 低频(5–10Hz):立体深度→物体图→放置场→T*/V_place/V_geo/q_stable
  3 基座策略:动作块 K;取隐藏态 h_t;评分 S_plan/S_free(含 V_place/V_task/V_prog)
  4 probe:r_t=Calibrate(Probe(h_t)) 每 chunk(<1ms)
  5 SAVV(阶段边界/低置信/PSV.VERIFY/episode 末):
       SoM 2帧 → grounded VQA → p_i → 融合 q_task/q_subgoal → 更新 checklist
  6 PSV 状态机:APPROACH/ALIGN/LOWER/CONTACT/RELEASE/SETTLE/VERIFY
       VERIFY = 几何稳定 + 语义完成;DONE 需 q_task≥q_stop 且 q_stable≥q_s
  7 VACA-3D(条件):ΔV 加 V_place/V_geo/V_task;E29 未过→α≡1 二元门
  8 治理双轨:硬规则(碰撞/越界/穿透/释放空间/q_stop)+软规则;先过滤后复检
  9 返回 chunk + meta.token + 结构化日志
 10 延迟看护:p99/抖动;热降级:全量 SAVV→probe-only→仅 PSV 几何→R9
```

**多端口**:

- 共享后端 + 每端口轻量 endpoint;每端口独立 `episode_state`(历史/MPT 缓存/PSV/checklist/probe/VQA 缓存);reset 彻底。
- VQA 请求进并发队列/批处理;避免一个端口阻塞另一个;记录每端口延迟。
- 端口数严格等于 N;从 8765 连续;启动自检;token 每步校验。

**合规**:

- 单模型:基座+MPT 头+SAVV 三头+VQA head/adapter 共享工件;不新增独立策略类;若规则更严,退「共享 trunk+多 head」或 probe-only。
- VQA 若是外部 7B judge,可能被判第二模型:优先用基座骨干;否则零样本/仅 episode 末;规则邮件确认。
- 离线仿真只在云侧,评测时不调用;不依赖外部网络。
- 确定性:probe/MPT/PSV 确定性推理;VQA 贪心/固定温度;日志可复现。
- 待确认:相机名映射、深度/3D 是否允许、单模型定义、延迟上限、步骤分公式、N 值、音频是否存在。

---

## 8. 形式化与命题(10–13)

### 命题 10(融合校准误差)

设各 VQA 概率 `p_i` 的校准误差 `|p_i−p_i^*|≤ε_i`,probe `|r−r^*|≤ε_p`;所有概率截断到 `[δ,1−δ]`,logit 在该区间 Lipschitz 常数 `1/(δ(1−δ))`,sigmoid 导数 ≤1/4。则融合
$$q=\sigma\big(b+\sum_i w_i\mathrm{logit}(p_i)+w_r\mathrm{logit}(r)\big)$$
满足
$$|q-q^*|\le \frac{1}{4\delta(1-\delta)}\Big(\sum_i w_i\varepsilon_i+w_r\varepsilon_p\Big).$$
**含义**:融合的校准上限由各分量校准误差与权重控制;这就是 E37 必须测 ECE、按任务族校准的原因,也是「不要用未校准的自由问答当奖励」的形式化依据。

### 命题 11(风险敏感早停)

设校准成功率 `q`,停止价值 `S(q)=qR_s+(1−q)R_f`;继续一步成本 `c`,继续价值上界 `R_s`。停止当且仅当
$$q\ge 1-\frac{c}{R_s-R_f}.$$
证明:若 `S(q)≥R_s−c`,则停止不劣于任何「继续一步仍可能成功」的策略;反之时继续。**含义**:阈值偏向不早停(保守保成功率);E38 在 `false stop≤2%` 下可下调,但必须保留安全裕度;有恢复期权时阈值更高。

### 命题 12(checklist 假成功上界)

设子目标 `i` 被误判完成的概率 ≤`α_i`。即使不假设独立,联合界给出
$$P(\text{假成功})\le \sum_{i=1}^m \alpha_i.$$
若要总假成功 ≤`α`,可分配 `α_i=α/m`。**含义**:每个 VQA/几何检查都要有校准的误报率;覆盖度 `cov(C)` 必须接近 1,否则上界不覆盖未列出的子目标。E37/E41 测 `α_i`,E38 测 false stop。

### 命题 13(校验收益)

设基础失败率 `P_fail`,校验检出率 `ρ`,检出后恢复成功率 `r`,误报率 `α`,误报导致的成功损失 `L`,校验成本 `c_v`(步数/延迟归一化)。则校验的净收益
$$G=\rho\,r\,P_{fail}-\alpha\,P_{succ}\,L-c_v.$$
仅当 `G>0` 时才值得在相应任务族/子目标启用 SAVV;基础失败率低、误报损失高的任务应只做 failure detection 或仅 episode 末校验。**含义**:E38/E41 不只报 AUROC,还要报这个收益分解,防止「指标好看但总分不升」。

---

## 9. 验证协议 v13(E0–E36 继承;E37–E41 新增)

> 所有「预期」是设计目标,不是已获得结果;真实数据以探针为准。E0–E36 继承 R1–R12 的闸门;E32–E36(R12 MPT)结果尚未写入状态文件,继续挂起,不阻塞本轮 E37(可在 BL-22/BL-17 上先跑校验层)。

### E37 校验离线闸门(0.5 GPU·天)

- **目的**:证明 SAVV 能在离线数据上校准地判断成功/失败/子目标。
- **设计**:8–12 个多阶段放置/收纳任务(ArrangePlates、StackBowls、StoreCups、PlacePhotoFrame、ToolboxStorage、PackPhone、OrganizePencilCase、OrganizeStationery、FruitCollection、ColorArrangement 等);2–5k episode;自动阶段分割+问题生成;比较零样本 VQA、LoRA、线性 probe、融合;消融 SoM/2 帧/多相机/负例。
- **指标**:AUROC、balanced acc、ECE、FPR、子目标 acc、probe AUROC、VQA 增量 p99、覆盖度 `cov(C)`。
- **闸门**:AUROC≥0.90;balanced acc≥0.85;ECE≤0.10;FPR≤5%;子目标 acc≥0.85;probe AUROC≥0.80;VQA 增量 p99≤30ms;cov(C)≥0.9。
- **失败**:probe-only;或仅 episode 末校验;仍失败→SAVV 不进主路径。

### E38 在线 A/B(0.5 GPU·天+机时)

- **目的**:验证 SAVV 对成功率/步骤分/延迟的联合影响。
- **设计**:5 臂(BL-22 MPT / +probe / +zero-shot VQA / +SAVV / +SAVV+LIR)×8 任务×30 episode;同一初始分布;记录成功/步骤/retry/false stop/恢复/p99/抖动。
- **指标**:成功率、步骤分、false stop、重试、恢复成功率、p99、抖动、VQA 调用数。
- **闸门**:+3pt 成功率;−5% 步数;false stop≤2%;恢复≥50%;p99≤150ms;抖动<20ms。
- **失败**:关闭早停,仅 failure detection;或只在阶段边界做 VQA。

### E39 语言鲁棒性(0.3 GPU·天)

- **目的**:验证 LIR 是否值得保留。
- **设计**:32 任务×10 改述×3 seeds;canonical/paraphrase/ASR-noise/指代歧义;比较 I-18、LIR、LIR+属性 VQA;报告对象词汇/规划层失败分解。
- **指标**:相对 canonical 成功率下降、歧义消解率、canonical 回退、延迟。
- **闸门**:下降≤10pp;歧义消解≥0.9;canonical 回退≤2pt。
- **失败**:并入 I-18,不做推理时改写。

### E40 全 32 任务 A/B(1.0 GPU·天+机时)

- **目的**:验证 SAVV 是否值得上主路径。
- **设计**:BL-22 vs BL-25;3 seeds/robots;32 任务;按任务族分层;报告成功率/步骤分/族回退/p99/抖动。
- **指标**:平均成功率、步骤分、任务族回退、false stop、恢复、p99。
- **闸门**:+3pt 成功率;−5% 步数;无族回退>5pt;p99≤150ms。
- **失败**:按族回退;保留最佳子集;不强行全量。

### E41 校验压力/主动 re-look(0.3 GPU·天)

- **目的**:验证五轴分布偏移下的校准与 re-look 收益。
- **设计**:5 轴(位置/干扰/背景/未见物体/人为扰动)×8 任务×20 episode;测 VQA FPR/FNR、re-look 增益与成本、漂移。
- **指标**:FPR、FNR、re-look 成功率增益、每子目标额外步数、ECE 漂移。
- **闸门**:FPR≤8%;FNR≤20%;re-look≥2pt;成本≤1 步/子目标。
- **失败**:VQA 只做 failure detection;不做主动 re-look。

### 继承闸门

- E9→A12(检索);E10 通道审计(含 wrist-cam 缺口);E15 轴级记分卡;E16→A13;E28–E31 继续(R11 的 V_φ/VACA/协同边/审议);E24/E25/E26 已过,E27 已失败。
- E32–E36(R12 MPT)仍未写入结果,继续挂起;E37 可先于它们跑,因为 SAVV 也服务于 PSV 的语义 VERIFY。

---

## 10. 优先级矩阵 v13

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | **I-29 SAVV** | 中(离线证据强,在线待验) | 高(成功率+步骤分) | 中(1 GPU·天+1–2 周) | E37/E38/E41 |
| P0 | **I-26 M3D** | 中高(标定可用,映射待验) | 高(放置精度/召回) | 中(1–2 GPU·天+2 周) | E32/E33 |
| P0 | **I-28 PSV** | 高(状态机+现有信号) | 高(成功率+步骤分) | 低(0.5–1 GPU·天+1 周) | E34/E38 |
| P0 | I-21 RAMP-D3 | 中高(继承 RAMP-D) | 高 | 低 | E32/E33/E38 |
| P0 | I-22 VACA-3D | 中(依赖 E29) | 高(条件) | 中 | E29/E38 |
| P0 | I-11 治理双轨 | 高(继承) | 高(可信度) | 低 | E38 |
| P0 | I-5 预算/热降级 | 高(继承) | 高(延迟合规) | 低 | E37/E38/E40 |
| P0 | I-13 九机制 | 高(继承) | 高 | 低 | 继承 |
| P0 | I-3 接触推断 | 高(继承) | 高 | 低 | E38 |
| P1 | **I-30 LIR** | 中(证据强,范围条件) | 中高(语言泛化) | 低(0.3 GPU·天) | E39 |
| P1 | I-27 R2S-PT | 中(sim gap) | 高(硬负例/校准) | 高(3–5 GPU·天+2 周) | E33/E35 |
| P1 | I-23 V_φ | 中高 | 中高 | 中 | E28/E33/E37 |
| P1 | I-24 双臂边 | 高 | 中 | 低 | E30 |
| P1 | I-12 3D 检索 | 中高 | 中高 | 低 | E32 |
| P1 | I-4′ 分层 | 中高 | 高 | 中 | E29 |
| P1 | I-10 评分 | 高 | 中高 | 低 | E38/E40 |
| P1 | I-8 三头 | 高 | 高 | 低 | E37 |
| P1 | I-20/I-18/I-19/I-17/I-15/I-1/I-6 | 高 | 中高 | 低 | 继承/E39 |

**变化 vs R12**:新增 I-29(P0)/I-30(P1);退役 I-25;I-8/I-28/I-21/I-10/I-5/I-18/I-1/I-23/I-11/I-6/I-3 升级;活跃 23→24。

---

## 11. 风险登记簿 v13(增量,继承项略)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-V-1 VQA 幻觉/域偏移** | 假成功/假失败;跨背景/干扰/未见物体掉点 | SoM+MPT 物体 ID、2 帧、跨视角一致性、负例挖掘、按族校准;E37/E41;失败→probe-only |
| **R-V-2 早停假成功** | 成功率下降,直接伤主指标 | 命题 11 保守阈值;`q_task+q_stable+关键子目标`三重条件;false stop≤2%;失败→关闭早停 |
| **R-V-3 校准失效/漂移** | `q_task` 与真实成功失配 | ECE≤0.10;isotonic/temperature;漂移监控;失败→probe-only |
| **R-V-4 延迟/算力/多端口** | p99 超限;多端口爆显存 | 低频 VQA;共享骨干;批处理/异步;热降级;E37/E38 p99 闸门 |
| **R-V-5 单模型/规则口径** | VQA judge 被判第二模型/违规 | 共享 trunk+head;零样本;仅 episode 末;邮件确认;失败→probe-only |
| **R-V-6 Phantom Success/检查器自身失败** | 检查器报成功但实际失败 | 近似成功/错误状态负例;held-out 校准;人工抽检;命题 12 上界;E37/E41 |
| **R-V-7 语言过拟合/改述** | 训练集刷高、测试集掉 | LIR 条件支线;改述/ASR 噪声;canonicalization;歧义 VQA;E39;失败→并入 I-18 |
| **R-V-8 checklist/阶段分割错误** | 问题问错/覆盖面不足,假成功上界失效 | 自动分割+覆盖度 `cov(C)`+人工抽检;回退通用谓词;E37 |
| **R-V-9 多端口状态/缓存串扰** | 端口间答案/历史污染 | 每端口 state;reset 彻底;VQA 缓存隔离;并发压测;E38 |
| **R-V-10 公开任务过拟合/数据泄漏** | 五轴泛化掉点 | held-out 任务/物体/背景;五轴压力;不把公开榜单当训练信号;E40/E41 |
| **R-V-11 音频误解** | 为不存在的通道写 ASR/TTS,死代码/违规 | 明确不做 ASR/TTS;语音只走文本侧 LIR;接口事实 F90 复核 |
| (继承)R-3D-1..10 | 相机映射/透明/sim gap/延迟/单模型/步骤分/成功-only/多端口/规则/榜单 | 同 R12;MPT 失败→单目/启发式/PSV 关;不把 3D/仿真写进主路径直到过闸 |

---

## 12. 下轮迭代议程

1. **E37(0.5 GPU·天)→ A35**:8–12 任务离线校验;先跑通阶段分割/checklist/VQA logits/probe;闸门不过→probe-only。
2. **E38(0.5+机时)→ A37**:5 臂 A/B;先 BL-22 vs BL-25;false stop/步骤分/p99 同时看;失败→关闭早停。
3. **E39(0.3)→ A36**:32 任务×10 改述;失败→并入 I-18。
4. **E40(1.0+机时)→ A37**:全 32 任务 A/B;失败→按族回退。
5. **E41(0.3)→ A38**:五轴压力+re-look;失败→VQA 只做 failure detection。
6. **规则/数据**:读飞书手册;邮件问单模型定义(共享骨干 VQA 是否算第二模型)、步骤分公式、延迟上限、N、是否允许深度/3D/离线仿真/音频;下载 8–12 任务;监控 leaderboard/runs。
7. **基座选型**:优先 WLA-1.0-Base(Apache-2.0,64 任务);若 ER-1 不便做 VQA,再评估 VLA-0(Qwen2.5-VL,VQA 原生,但 CC BY-NC-SA);**不要在同一提交里混两个策略**,除非规则确认;先跑通接口/延迟/VQA logits。
8. **按闸门修剪**:E37 失败→probe-only/仅 episode 末;E38 失败→关早停;E39 失败→LIR 并入 I-18;E40 失败→族级回退;E41 失败→VQA 只做 failure detection;规则判第二模型→共享骨干/零样本/仅 episode 末。
9. **资源**:E37–E41 合计约 **2.6 GPU·天**(离线)+机时;可并行;先离线后在线,避免机时浪费;E32–E36 仍按 R12 计划另行推进。

---

## 13. 本轮结论

**一句话押注**:最值得押注的是 **SAVV——用 MPT 的物体图/掩码做 grounded VQA,用基座激活上的线性 progress probe 做高频监控,用校准融合与风险敏感阈值同时抓住成功率与步骤分;它是模型无关的「语义孪生」,与 R12 的 MPT「度量孪生」互补,且不依赖不存在的音频通道**。

**最大风险**:VQA 的幻觉/域偏移与「早停假成功」可能同时发生;若 E37 AUROC<0.80 或 ECE>0.15、E38 false stop>3% 或步数反升、E41 FPR>10%,立即退化为「probe-only + failure detection」,不做早停;若规则把校验器判为第二模型,退化为共享骨干/零样本/仅 episode 末校验。**可观测前兆**:VQA 在背景/干扰/未见物体上 FPR 明显上升,或 `q_task` 与真实成功严重失配。

**与前轮的差异**:R12 的核心是「度量 3D 放置层」,解决「放得准不准、稳不稳」;R13 的核心是「语义校验层」,解决「任务完成没有、该不该停、失败退哪步」。R13 不推翻 R12,而是把 MPT 从「几何正确」升级为「任务完成」,并用 LIR 把「语音交互」在无音频 API 下降级为文本侧鲁棒性支线。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V3-RL13 参赛创新研究(灵感循环 R13 · 视觉感知 / 语音交互 / 视觉问答)· session v3 · 第 13 轮

**本轮随机灵感词**:视觉感知、语音交互、视觉问答
**上一轮基础**:UB-V3-RL12(灵感词:三维感知/仿真到现实/放置)。事实库 F1–F88、痛点 P-1~P-42、清单 I-1~I-28(23 项活跃)、假设 A1–A34、协议 E0–E36、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。
**本轮新增判断**:R12 的 MPT 解决了「放到哪、放得稳不稳」的度量问题,但没有解决「任务到底做完没有、什么时候该停、失败后该退哪一步」。32 项任务以多阶段长程为主,官方同时计成功率与步骤分,训练数据又几乎全是成功轨迹;因此真正稀缺的不是又一个更大的 VLA,而是一个**可校准的语义校验层**。三个灵感词正好拼出它:视觉感知给 grounded 场景,语音交互(在无音频 API 下)退化为指令文本侧,视觉问答给「是/否/哪一个」的校验接口。本轮把它做成 **SAVV(Self-Ask Visual Verification,自问自答视觉校验)**,与 R12 的 MPT 组成「度量孪生 + 语义孪生」;语音交互不硬做 ASR/TTS,而是做成 **LIR(指令文本鲁棒性)** 的条件支线。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 RL1–RL12 完整记录,本轮记 **R13**,以状态文件实际状态为准。

**指向性复核**:第十三轮外部检索仍只匹配「宇树科技 UniBot 世界挑战赛」;官网 challenges 仍为 32 任务/32,000 演示/169 小时,leaderboard 与 runs 仍为 Coming Soon;未发现其他 UniBot 赛事。继续按 Unitree G1 平台展开。

## 0. 本轮方法

1. **增量核实(第十三轮外部核查,检索日期 2026-12-09)**:
   - **赛事/榜单**:官网仍为 32 任务、32,000 演示、169 小时;排行榜与运行记录仍为「即将发布」;2026-07 媒体曾称首批评测结果预计 Q3 公布,但截至 2026-12-09 仍无公开结果。用户提供的「榜首<30%」继续作为工作假设,不作事实。
   - **接口**:README 复核:一个 policy 类、`metadata`/`get_action`/`reset`;`observation.language` 是单个 `str`,整个 episode 不变;**没有音频、深度、力/触觉通道**;4 路 RGB 原生 480×640;token 在握手与每步双重校验;N 台机器人连续端口 8765..,N 官方另告;逐步记录延迟/波动/动作统计。
   - **数据**:32 个 HF 数据集,单任务约 0.97k–1.53k 段,合计约 33k 段;4 相机 640×480@30fps;Apache-2.0;公开卡片未见子目标/失败标签,成功轨迹为主。
   - **官方模型**:VLA-0 为 Qwen2.5-VL-7B,VLM-Base 明确在通用图文 VQA + 机器人数据上微调,再挂 action head;WLA-1.0 为 6B(ER-1-4B + MMDiT flow action expert),64 任务,Apache-2.0,WLA-1.0-Base 2026-09-28 发布,并已把 UniBot-V1 数据集列入其数据清单。
   - **验证文献**:Guardian 把失败检测形式化为 VQA,成功/失败识别 91%/76%,但「对象状态/放置错误」只有 61%;RoboJev 成功判定在域内 95.2% balanced acc、0.993 AUROC,跨域 0.890 AUROC;Progress Probes 用 VLA 激活上的线性探针、只用成功演示,AUROC≈0.78,比外部 VLM 监控快 5×–20,000×;PROVE 显示 VLM judge 与人类一致率 86.12%,高于仿真谓词 69.09%;ViFailback 用 5.8 万 VQA 对做失败诊断,恢复提升 22.2%;Phantom Success 指出成功检查器本身会「假成功/静默失败」。
   - **语言文献**:LIBERO-Para 报告改述导致 22–52pp 下降,对象级词汇变化是主因,80–96% 失败发生在规划层;Rephrase Before You Act 用 10–20 条改写规则、不重训,在未见任务上相对 +16–27%;RoVLA/GSR/APT 分别从指令一致性、语义重绑定、action expert 预训练角度缓解;多语言评测报告 30–50% 下降,navigation 占失败 53%。
   - **CoT 证据**:ERVLA 发现把显式 CoT 当自回归 action prefix 不可靠(复合误差/延迟),应把语言推理落到具体动作/图像空间;HALO/CoT-VLA 用文本推理+视觉子目标。结论:SAVV 必须做「旁路校验器/控制器」,不做 action prefix。
   - **视觉提示**:SoM 用编号掩码显著提升 VLM grounding;clutter-robust 工作用 object-centric + SoM 抗干扰;TrySee 用动态掩码把验证准确率提升 19.5pp;MOKA 用 mark-based VQA 做 affordance。结论:SAVV 的 VQA 应吃 MPT 的物体 ID/掩码,而不是裸图。
2. **词汇交叉**:
   - **视觉感知**:保留「grounded 语义感知 + 度量几何分工」;弃用「再跑一个重型 3D 感知栈」(与 R12 MPT 重复、延迟高)、「纯 VLM 端到端替代策略」(单模型/延迟风险)。视觉感知在 R13 的角色是给校验器提供对象 ID、掩码、可验证区域;主动 re-look 只作为低置信时的 bounded 子机制。
   - **语音交互**:先做接口事实核查——API 只有 `observation.language` 字符串,无音频输入/输出;因此**字面意义的 ASR/TTS 本轮不立项**,否则是死代码并可能违反标准接口。把「语音交互」映射为**指令文本侧交互**:改述/同义替换/ASR 式噪声/指代歧义/多语言;推理时一次 canonicalization + 属性 VQA 消歧;若未来规则加入音频,再把 ASR 接到同一 LIR 管线。
   - **视觉问答**:保留「结构化 yes/no/which 校验」;弃用「自由问答当奖励」「把 VQA 当 ground truth」「每步都跑 7B judge」。VQA 的正确用法是:低频、grounded、校准、与几何/进度/稳定信号融合;它只能 veto 或触发复查,不能单独宣布成功。
   - **三词共振**:视觉感知(grounded 对象/掩码)→ 语音交互(指令→子目标问题)→ 视觉问答(答案→校准成功概率)= **SAVV**。它不替代 MPT,而是把 MPT 的「几何正确」升级为「任务完成」;MPT 给 `G_t`/掩码/支撑/containment,SAVV 给 `q_task`/`q_subgoal`/`q_stable`,两者共用基座与物体 ID。
3. **深化**:
   - **I-29(新增 P0)——SAVV**:任务 checklist 生成(指令+阶段分割)→ grounded VQA(SoM+2 帧)→ 基座激活上的快速 progress probe → 校准融合 `q_task`;接入 PSV VERIFY、早停、bounded recovery;高风险时只做 failure detection,不做早停。
   - **I-30(新增 P1)——LIR**:改述/ASR 噪声增强 + 指令一致性;推理时一次 canonicalization + 指代消歧(属性 VQA 绑定 MPT 物体 ID);仅在官方指令存在变体/歧义时启用,否则并入 I-18。
   - **升级**:I-8 增加 progress/success/stable 三头(共享 trunk);I-28 的 VERIFY 改为「几何稳定 + 语义完成」双检;I-21 RAMP-D3 节点加 verification predicate;I-10 评分加 `V_task`/`V_prog`;I-5 增加 VQA 预算与热降级;I-18 增加改述/ASR 噪声;I-1 阶段标签同时用于问题生成;I-23 用 verified success/failure 做偏好标签;I-11 增加「不得在 q<q_stop 时宣布成功」硬规则;I-6 VQA 只用 2 张图。
4. **修剪**:
   - **退役 I-25(两轮审议)**:按 R12 约定,未跑 E31 即退役;其延迟预算与 SAVV 竞争,不再保留观察位。
   - **不新增「语音交互」独立项**:API 无音频,独立 ASR/TTS 是死代码;只保留 LIR 条件支线。
   - **不新增「主动视觉」独立项**:主动 re-look 作为 I-29 的子机制(每子目标最多 1 次,受步骤分约束),不占独立编号。
   - **不推翻 MPT**:MPT 仍是 P0;SAVV 复用其物体图/掩码/几何检查,二者是「双孪生」而非替代。
   - 活跃 23→**24 项**(退役 I-25、新增 I-29/I-30;核心 24)。

## 1. 核实增量(检索日期 2026-12-09,第十三轮)

### F89 榜单仍未发布
- 官网 leaderboard/runs 仍显示「即将发布 / Coming Soon」;2026-07 媒体称首批评测结果预计 Q3 公布,但截至 2026-12-09 仍无公开排名/成功率/top 方案;用户「榜首<30%」无法独立核实,继续作为工作假设。
- 来源:https://unibot.unitree.com/leaderboard.html ;https://unibot.unitree.com/runs.html ;https://post.smzdm.com/p/aom7nmp7/ ;检索日期 2026-12-09。

### F90 接口与「无音频」事实
- 一个 policy 类:`metadata`/`get_action(obs)`/`reset()`;`observation.language` 是单个 `str`,episode 内不变;观测仅 4 路 RGB + 双臂关节/EE/夹爪/下机身;无音频、无深度、无力/触觉;`action_chunk_size≥1`;token 双校验;N 台机器人连续端口 8765..;逐步记录延迟/波动/动作统计。
- 来源:https://github.com/unitreerobotics/unibot_submission ;检索日期 2026-12-09。

### F91 数据集
- 32 个 HF 数据集;单任务约 0.97k–1.53k 段,合计约 33k 段;LeRobot v3;G1+Dex1;4 相机 640×480@30fps;Apache-2.0;公开卡片未见子目标/失败标签。
- 来源:https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ;检索日期 2026-12-09。

### F92 VLA-0 的 VQA 能力
- Qwen2.5-VL-7B;VLM-Base 在通用图文 VQA + 开源机器人数据上微调;再挂 action head;12 类任务;单策略;LIBERO 平均 98.7;CC BY-NC-SA。
- 来源:https://github.com/unitreerobotics/unifolm-vla ;https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base ;https://huggingface.co/unitreerobotics/UnifoLM-VLM-Base ;检索日期 2026-12-09。

### F93 WLA-1.0
- 6B;ER-1-4B 具身推理骨干 + MMDiT flow action expert;64 任务;Apache-2.0;WLA-1.0-Base 2026-09-28 发布;支持 action expert 微调/LoRA;数据清单含 UniBot-V1。
- 来源:https://github.com/unitreerobotics/unifolm-wla ;https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base ;检索日期 2026-12-09。

### F94 VLM 成功/失败校验证据
- Guardian:VQA 形式化失败检测;成功 91%/失败 76%;「对象状态/放置错误」仅 61%。
- RoboJev:27B 成功 judge;域内 95.2% balanced acc、0.993 AUROC;跨域 0.890 AUROC。
- Progress Probes:VLA 激活线性探针,只用成功演示;AUROC 0.788/0.78;比外部 VLM 监控快 5×–20,000×。
- PROVE:VLM judge 与人类一致率 86.12%,仿真谓词 69.09%。
- ViFailback:58,128 VQA 对;失败诊断+纠正;恢复提升 22.2%。
- Phantom Success:成功检查器本身有假成功/静默失败。
- 来源:https://arxiv.org/abs/2512.01946 ;https://arxiv.org/abs/2610.33718 ;https://arxiv.org/abs/2610.31613 ;https://arxiv.org/abs/2611.33733 ;https://arxiv.org/abs/2512.02787 ;https://arxiv.org/abs/2611.25179 ;检索日期 2026-12-09。

### F95 语言指令鲁棒性证据
- LIBERO-Para:改述导致 22–52pp 下降;对象级词汇变化主因;80–96% 为规划层失败。
- Rephrase Before You Act:10–20 条规则,不重训,未见任务相对 +16–27%。
- RoVLA/GSR/APT:指令一致性、语义重绑定、action expert 预训练。
- 多语言:30–50% 下降;navigation 占失败 53%。
- 来源:https://arxiv.org/abs/2603.28301 ;https://arxiv.org/abs/2610.10526 ;https://arxiv.org/abs/2605.19678 ;https://arxiv.org/abs/2608.02497 ;https://arxiv.org/abs/2606.12366 ;https://aclanthology.org/2026.acl-long.2066 ;检索日期 2026-12-09。

### F96 CoT 的边界
- ERVLA:显式 CoT 当自回归 action prefix 会复合误差/延迟;有效的是把语言推理落到具体动作/图像空间。
- HALO/CoT-VLA:文本推理+视觉子目标有效,但仍需与动作联合优化。
- 来源:https://arxiv.org/abs/2606.03784 ;https://arxiv.org/abs/2602.21157 ;https://openaccess.thecvf.com/content/CVPR2025/papers/Zhao_CoT-VLA_Visual_Chain-of-Thought_Reasoning_for_Vision-Language-Action_Models_CVPR_2025_paper.pdf ;检索日期 2026-12-09。

### F97 grounded 视觉提示证据
- SoM:编号掩码显著提升 VLM grounding;clutter-robust 工作用 object-centric + SoM;TrySee 动态掩码把验证准确率 +19.5pp;MOKA 用 mark-based VQA。
- 来源:https://arxiv.org/abs/2310.11441 ;https://arxiv.org/abs/2512.22519 ;https://arxiv.org/abs/2610.35687 ;https://arxiv.org/abs/2403.03174 ;检索日期 2026-12-09。

### F98 任务/标签结构
- 32 任务覆盖放置/插入/铰接/可变形/双臂;多阶段长程任务占相当比例;公开数据以成功轨迹为主,未见到子目标/失败标签;需要自动阶段分割与负例合成。
- 来源:F91 + 任务名/数据卡;检索日期 2026-12-09。

### F99 规则仍不可读
- 飞书手册需登录/JS;步骤分公式、单模型定义、延迟上限、是否允许深度/3D/离线仿真、N 值均未公开;需邮件确认。
- 来源:https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ;检索日期 2026-12-09。

### F100 指向性
- 未发现其他同名 UniBot 赛事;Unitree 另有「世界物理AI大赛」,UniBot 是其中挑战赛;继续按 Unitree UniBot 展开。
- 来源:https://www.unitree.com/cn/challenge/World_Physical_AI_Competition ;检索日期 2026-12-09。

## 2. 新增痛点(P-43~P-48,接 R12 的 P-1~P-42)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-43 语义成功不可观测** | F90/F91/F94 | API 无 reward/成功信号;成功-only 数据;VLM judge 对「对象状态/放置错误」只有 61%;模型可能「做完了但不知道」或「没做完就停」。 |
| **P-44 成功率-步骤分错位** | F89/F90 | 官方双指标;早停省步数但假成功扣成功率;重试提成功率但拖步骤分;需要一个校准的 `q_success` 和风险敏感阈值。 |
| **P-45 长程多阶段无子目标标签** | F91/F96/F98 | 32 任务中多阶段任务多;公开数据无子目标/失败标签;把 CoT 当 action prefix 会复合误差/延迟;需要旁路 progress/verification。 |
| **P-46 指令文本敏感/歧义** | F95 | 改述 22–52pp、多语言 30–50% 下降;对象词汇是主因;干扰物/未见物体下指代歧义;API 无音频,语音只能走文本侧。 |
| **P-47 校验算力/延迟/单模型** | F90/F94/F99 | 每步跑 27B/8B judge 不可行;N 端口并发;外部 judge 可能被认定为第二模型;需要共享骨干、低频、校准、可降级。 |
| **P-48 任务族异质性** | F98 | 放置、插入、折叠、铰接、倾倒、双臂的「完成」定义不同;单一 VQA prompt 覆盖不足;需要 checklist 生成与覆盖度指标。 |

## 3. 灵感词交叉分析(含直读与弃用理由)

- **视觉感知**:直读为「grounded 语义感知」——用 MPT 的物体图/掩码/3D 位姿给 VQA 提供对象 ID 与空间关系;VQA 负责语义属性(是否竖起、是否折叠、是否插入、是否在容器内),几何检查负责度量(支撑、containment、clearance)。弃用:再跑一套重型 3D 感知(与 MPT 重复、延迟高)、纯 VLM 端到端替代策略(单模型/延迟风险)。主动 re-look 只作为低置信时的 bounded 子机制(每子目标 ≤1 次)。
- **语音交互**:先核实接口——无音频;字面 ASR/TTS 本轮不立项。映射为「指令文本侧交互」:改述/同义/ASR 式噪声/指代歧义/多语言;推理时一次 canonicalization + 属性 VQA 消歧;若未来规则加音频,ASR 接到同一 LIR 管线。弃用:为不存在的音频通道写代码、把语音当主要得分点。
- **视觉问答**:直读为「结构化校验」——yes/no/which/ordinal/before-after;低频、grounded、校准、融合;用于 PSV VERIFY、早停、失败诊断与 bounded recovery。弃用:自由问答当奖励、把 VQA 当 ground truth、每步都跑大 judge、把 CoT 当 action prefix。VQA 只能 veto 或触发复查,不能单独宣布成功。
- **三词共振**:视觉感知(对象/掩码/关系)→ 语音交互(指令→子目标问题;无音频则文本侧)→ 视觉问答(答案→校准概率)= **SAVV**。它与 MPT 组成双孪生:MPT 度量「放得对不对」,SAVV 判断「任务成没成、该不该停、失败退哪步」。LIR 是条件支线,不抢主线。

## 4. 深化与修剪记录

- **I-29 新增 P0(核心)**:SAVV;完整形式化/算法/命题 10–13 见产物区 §6.1。
- **I-30 新增 P1**:LIR;先做 E39,若官方指令无变体则并入 I-18。
- **I-8 升级**:共享 trunk 增加 progress/success/stable 三头;progress 头即 SAVV 快路径;success 头用 VQA/几何标签校准。
- **I-28 升级**:PSV VERIFY = 几何稳定 + 语义完成;`q_task` 与 `q_stable` 同时过阈才 DONE。
- **I-21 升级**:RAMP-D3 节点加 verification predicate;边代价加 `V_task`/验证风险。
- **I-10 升级**:评分加 `V_task`/`V_prog`;早停价值进 `S_plan`;保留 R12 放置场项。
- **I-5 升级**:VQA 预算:probe 每 chunk, VQA 只在阶段边界/低置信;热降级:全量→仅 probe→仅 PSV→R9。
- **I-18 升级**:改述/ASR 噪声/指代歧义;与 LIR 共用数据管线。
- **I-1 升级**:阶段标签同时用于 checklist 问题生成。
- **I-23 升级**:verified success/failure 作为偏好标签;w_v≤0.15。
- **I-11 升级**:硬规则「q_task<q_stop 不得宣布成功」;安全早停。
- **I-6 升级**:VQA 只用 2 张图(当前+关键帧),控制带宽。
- **退役 I-25**:R12 约定未跑 E31 即退役;不保留观察位。
- 活跃 23→**24 项**(核心 24)。

## 5. 下轮计划(先离线、后在线;先 8–12 任务、后 32)

1. **E37 校验离线闸门(0.5 GPU·天)**:8–12 任务、2–5k episode;自动阶段分割+问题生成;零样本 VQA vs LoRA vs 线性 probe vs 融合;SoM/2 帧/多相机消融;测 AUROC/balanced acc/ECE/FPR/子目标 acc/延迟;闸门:AUROC≥0.90、balanced acc≥0.85、ECE≤0.10、FPR≤5%、子目标≥0.85、probe AUROC≥0.80、VQA 增量 p99≤30ms;失败→probe only/仅 episode 末校验。
2. **E38 在线 A/B(0.5 GPU·天+机时)**:5 臂(BL-22 MPT / +probe / +zero-shot VQA / +SAVV / +SAVV+LIR)×8 任务×30 episode;测成功率、步骤分、false stop、重试、恢复、p99、抖动;闸门:+3pt 成功率、−5% 步数、false stop≤2%、恢复≥50%、p99≤150ms;失败→关闭早停,仅做 failure detection。
3. **E39 语言鲁棒性(0.3 GPU·天)**:32 任务×10 改述×3 seeds;canonical/paraphrase/ASR-noise/歧义;PRIDE;闸门:相对 canonical 下降≤10pp、歧义消解≥0.9、canonical 不回退>2pt;失败→并入 I-18,不做推理时改写。
4. **E40 全 32 任务 A/B(1.0 GPU·天+机时)**:BL-22 vs BL-25;3 seeds/robots;按任务族分层;闸门:+3pt 成功率、−5% 步数、无族回退>5pt、p99≤150ms;失败→按族回退。
5. **E41 校验压力/主动 re-look(0.3 GPU·天)**:5 轴(位置/干扰/背景/未见/人为)×8 任务×20 episode;测 VQA FPR/FNR、re-look 增益与成本;闸门:FPR≤8%、FNR≤20%、re-look≥2pt、成本≤1 步/子目标。
6. **规则/数据通道**:读飞书手册;邮件问单模型定义、步骤分公式、延迟上限、N、是否允许深度/3D/离线仿真/音频;下载 8–12 任务;监控 leaderboard/runs。
7. **基座选型**:优先 WLA-1.0-Base(Apache-2.0,64 任务);若其 ER-1 不便做 VQA,再评估 VLA-0(Qwen2.5-VL,VQA 原生,但 CC BY-NC-SA);**不要在同一提交里混两个策略**,除非规则确认;先跑通接口/延迟/VQA logits。
8. **按闸门修剪**:E37 失败→probe only;E38 失败→关早停;E39 失败→LIR 并入 I-18;E40 失败→族级回退;E41 失败→VQA 只做 failure detection;规则若判第二模型→共享骨干/零样本/仅 episode 末。
9. **资源**:E37–E41 合计约 2.6 GPU·天(离线)+机时;可并行;先离线后在线,避免机时浪费。

---

**本轮核心洞察**:R12 把「放置」做成了可计算的度量问题,但 32 项任务的官方指标是「成功率+步骤分」,而成功信号在 API 里不可见、训练数据又几乎全是成功轨迹——**真正稀缺的不是更大的 VLA,而是一个能校准地回答「任务完成了吗、现在该停吗、失败退哪步」的语义校验层**。SAVV 用 grounded VQA(SoM+MPT 物体 ID)做低频语义检查,用基座激活上的线性 progress probe 做高频廉价监控,用风险敏感阈值把两者融合进 PSV 的 VERIFY/早停/有界恢复;它不替代 MPT,而是把「几何正确」升级为「任务完成」,并直接服务步骤分。

**本轮最大风险**:VQA 的幻觉/域偏移与「早停假成功」可能同时发生;若 E37 AUROC<0.80 或 ECE>0.15、E38 false stop>3% 或步数反升、E41 FPR>10%,立即退化为「probe-only + failure detection」,不做早停;若规则把校验器判为第二模型,退化为共享骨干/零样本/仅 episode 末校验。**最大风险的可观测前兆**:VQA 在背景/干扰/未见物体上 FPR 明显上升,或 `q_task` 与真实成功严重失配。

**一句话押注**:最值得押注的是 **SAVV——用 MPT 的物体图/掩码做 grounded VQA,用基座激活上的线性 progress probe 做高频监控,用校准融合与风险敏感阈值同时抓住成功率与步骤分;它是模型无关的「语义孪生」,与 R12 的 MPT「度量孪生」互补,且不依赖不存在的音频通道**。
<!-- IDEA:END -->