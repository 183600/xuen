<!-- IDEA:START -->
# 想法区 · U63（灵感词：伦理与合规 / 语音合成）

> 灵感驱动研究循环 · 新循环第 2 轮（全局第 63 轮，2026-12-18）· 模拟人类研究者思考过程 · 承接 U62 · 赛事锚定：UniBot-V1 世界挑战赛（宇树科技，任务集 DAPTO 2）

## 先核查，后推进（本轮检索 2026-12-18；完整证据表见产物区 §0）

- **官网复核（外部信息通道被封锁）**：leaderboard / runs / 主页三页直抓均返回 **Tencent Cloud EdgeOne 拦截页**（「请求已被站点的安全策略拦截」），无任何榜单数据——匿名抓取通道被 WAF 关闭，榜单快照只能靠人工登录复核。**维持 U59 的 8 行快照**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2% / 33.8；失败集步骤分 s_f≈13.2–13.4）。
- **接口复核**：GitHub atom 通道确认 unibot_submission 仍仅 **2 commits**，最新 commit 仍为 **2026-08-21（version 2）**，无新提交；README 与 U58–U62 记录一致（metadata/get_action/reset、obs_delta_indices 双重语义、language 单 str、token 双重校验、N 端口 8765 起、§6 延迟与动作统计可能公示）。
- **数据集复核（含一处对 U62 的修正）**：HF 官方集合仍为 **32 任务**、全部 lastModified 2026-10-14、非 gated；逐任务 episode 首次量化：**合计 33,276 episodes，最少 PaperCupStacking 969、最多 ColorArrangement 1533；fps 30；4 相机 640×480 AV1**（head_stereo_left/right + wrist_left/right）。**修正 U62 表**：权威 32 清单含 **OrganizeBookshelf**——U62 表只列 31 项、把收纳/装箱族记作 10；实为 **收纳/装箱族 11、总数 32**（见产物区 §1 修正表）。org 全量 478、G1_Dex1 149 不变，G1_Dex1 最新修改日仍停在 2026-11-20。**新疑点**：数据集相机名 `observation.images.head_stereo_left/right + wrist_left/right` 与接口 README 的 `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist` 不一致——新增待核项 **E0-⑪**（映射/分辨率/帧率对齐）。
- **学术面**：arXiv「UniBot」仍无相关论文（S38 延续）。**本轮两条文献线丰收（S54–S60）**：语音合成/动作合成同构线——ActionCodec（2602.15397，动作 tokenizer 设计原则：时间重叠最大化/词表冗余最小化/多模态对齐）、TOAST（2610.00899，随机动作 tokenization 提升少数据学习）、BiCAT（2611.23499，双臂协调动作 tokenization，40.5ms/chunk）、FAST（2501.09747，DCT 动作 tokenization 匹配扩散 VLA）、CosyVoice 2（2412.10117，chunk-aware 因果流匹配统一流式/非流式、FSQ、内容/音色解耦）、VALL-E 2（2406.05370，重复感知采样+分组码建模解决长序列重复/无限循环）；伦理与合规/治理线——Runtime Governance（2604.07833，策略约束执行：allow/modify/deny/escalate + 回滚 + 人工覆盖）、Agentic Harnesses（2608.09857，LLM 验证层门控动作许可）、SafeManip（2605.12386，LTLf 时序安全规格+ManipVerse 本体+per-trigger 指标）、Safe Embodied AI 跨层综述（2606.05660）、FEARL（2606.23754，离线认证安全区使 shield 只在未认证区介入）、SARA shield（2412.10180）、人形功能安全 fail-passive gap（2608.02809，G1 EDU on-board compute 非安全认证硬件）、PaCo-VLA（2606.00515，无源性 shield 的柔顺前验——注意与规范合规是两义）。

## 直觉驱动（两个灵感词的转化路径；从 U62 学到的：先核证据，再动清单，只深化不推倒）

U62 的 I561–I588 与定义 196–220 经本轮核查无推翻理由，全部保留（唯一修正：I584 权威 32 任务表补 OrganizeBookshelf，收纳族 11、总数 32）。两个灵感词做**同构转化**：

1. **伦理与合规 → 规范即代码的双层治理（I589 运行时 + I591 数据侧）**：伦理与合规的本质抽象是「行为必须满足可明确陈述的规范，且合规性可被验证、追溯、强制与回滚」——它不是又一层统计异常检测器，而是把**规范规格**变成一等公民（规范→可执行测试/时序监控→干预/审计→数据侧回流）。UniBot 语境有三条硬事实：①**外部规则面收窄且未知项多**——官网匿名通道被 WAF 拦死（S1）、飞书竞赛规则未人工核读（E0-⑦）、reset 时限未知（R623）、接口协议细节多（obs_delta_indices 双重语义、token 双重校验、端口 8765+、§6 延迟与动作统计可能公示）；任何一条 hard rule 违例都可能直接失分/失效，而现有护盾（I575 动作安全尾、I578 干扰护盾、I585 哨兵）都是统计/物理异常驱动，**没有「规范规格」这一层**；②**安全≠成功**：SafeManip（S58）证明任务成功的轨迹仍含时序安全违例（污染、过早早释放、错误顺序），只用任务成功率评估会漏掉；③**数据侧缺合规台账**：32 挑战集+117 非挑战集虽 Apache-2.0 非 gated，但没有来源/许可/安全行为审计，直接行为克隆可能把违规捷径学进策略。转化两层：**I589 NormGovernor**（离线规范编译器：hard protocol 契约测试 + LTLf 时序安全规格 + soft 伦理规范 → 运行时 Policy Guard allow/modify/deny/escalate + 审计日志 + 认证安全区旁路）与 **I591 SafeDataCuration**（33,276 episodes 按同一时序规范审计→违规片段降权/剔除→来源许可台账）。与既有模块的边界：I578 管外部干扰、I585 管分布漂移、I575 管动作边界；I589 管**规范是否被满足且可证明/可审计**；I591 管**训练数据是否含规范违例**。
2. **语音合成 → 韵律化流式动作合成（I590）**：语音合成的本质抽象是「把离散符号意图变成满足时序/韵律约束的连续信号，同时让可控性（语速/风格）与流式低延迟可定价」；VLA 的 chunk 生成正是同一问题类别：文本/技能 token=内容，速度/平滑/接触风格/时长=韵律，动作 chunk 序列=合成波形，接口 chunk 边界=流式合成分块。现代 TTS 的三项关键设计恰好对准我方三个痛点：①**内容与声学解耦**（semantic tokens + flow matching 声码器；FAST/ActionCodec/TOAST 已给动作 tokenizer 的同构证据）→ 把「做什么技能/阶段」与「多快/多柔/多长」解耦；②**chunk-aware 因果流匹配**（CosyVoice 2：同一权重同时覆盖流式与离线、边界缓存重叠、首包低延迟）→ 对准固定 chunk 开环在块边界抖动、训练/推理 chunk 长度不可控；③**重复感知采样 + 分组码建模**（VALL-E 2：抑制自回归重复/无限循环、压缩长序列）→ 对准 31% 长时程重复子任务（PackBag/ColorArrangement/SpellRobot）的重复动作/进度停滞。再加上 TTS 用 ASR 往返（WER）评估可懂度的做法 → 我方 **ActionASR 往返一致性校验**（动作 chunk → 反 tokenizer/阶段归因 → 与预期 (σ,u) 比对），作为推理侧轻量校验与 E18 指标。转化：I590 以「语义 token + 韵律向量（时长/速度/平滑/接触风格/chunk 长）+ chunk-aware 流式流匹配解码」为训练侧方案，先上零重训的时长/韵律推理旋钮，完整 codec/flow 头走 SCOPE 重训窗口并受 E18 闸门约束。

本轮**不推倒重来**：I561–I588 与定义 196–220 全部保留；I584 修正权威 32 表（补 OrganizeBookshelf）；I570/I572/I574/I587/I588 增接新消费口；新增 I589/I590/I591、E18/E19、定义 221–223、R627–R629、S54–S60、E0-⑪。

## 问题归纳（22–23 承 U62 有效，本轮新增 24–26）

24. **规范规格层缺失**：所有护盾都是统计/物理异常驱动，没有「规则→可执行测试→时序监控→审计」的规范层；WAF 封锁+飞书规则未核读+协议细节多，使 hard rule 违例成为「归零级」尾部风险，且无法向自己和评审证明合规。
25. **训练数据的伦理/合规风险从未审计**：32 挑战集 33,276 episodes 的来源/许可/安全行为未逐段核对；SafeManip 证明成功轨迹仍可能违例——直接模仿会把违规捷径学进策略，且评测可能按安全违规扣分/判负。
26. **动作生成缺少韵律/时长可控性与流式边界一致性**：固定 chunk 长度与固定节奏无法按技能/阶段调节；长时程重复子任务存在重复/循环风险；现有栈只有事后 rewind（I583）与统计哨兵（I585），没有把「内容/韵律/时长」解耦的生成侧方案。

## 解法构想（一行版；完整清单见产物区 §3）

I561–I588 全保留（I584 修正 OrganizeBookshelf）· **I589 NormGovernor（新：规范编译器→离线合同测试+时序监控→运行时 allow/modify/deny/escalate→审计；认证安全区旁路）** · **I590 ProsodyVLA（新：语义/韵律解耦→时长预测+chunk-aware 流式流匹配→ActionASR 往返校验+重复感知解码，先推理旋钮后重训）** · **I591 SafeDataCuration（新：33,276 episodes 时序安全审计→违规降权→来源/许可/同意台账）**

## 修剪清单（显式冻结/合并映射）

- **保留**：I561–I588 全部；定义 196–220；E0–E17；§9 路线图框架。
- **修正**：I584 权威 32 任务表——补 **OrganizeBookshelf**（收纳/装箱族 11、总计 32）；相应簇先验与剧本默认值同步重算（不推翻 I584 结构）。
- **升级**：①I588 失败归因新增「规范违例」归因维度（消费 I589 审计日志）；②I570 进度验证门新增 ActionASR 往返一致性证据；③I572 预算规划消费 I590 时长预测（d̂）做阶段预算先验；④I587 相位档（b 层）成为 I590 韵律控制的推理侧旋钮之一；⑤I574 重标注消费 I591 违规/安全标签；⑥I578/I585 的保守模式作为 I589 Guard 的执行后端之一（不新增护盾，只做规范层外壳）。
- **合并**：「安全类 shield」候选全部并入 I589 的 actuator 抽象（I575/I578/I585/I587 已有能力复用，不重复造）；「TTS/ASR 往返校验」并入 I590（不新开模型）；「数据许可/来源盘点」并入 I591 台账（不新开训练点）；「机械柔顺 compliance」不混入规范合规——归 I587/I587-c 既有语义。
- **条件采用**：I589 的 hard 规则契约测试 P0 立即做；时序安全规格 P1（需 E19-a 规格覆盖评审）；I590 训练侧 codec/flow 头仅在 E18-③ 达标后进重训窗口（推理旋钮可 P0 先上）；I591 仅在 E19-b 双标注 agreement≥85% 且 p 不降 >0.5pp 后全量。
- **冻结不变**：U47–U55 信任机器继续冻结。
- **新增**：I589/I590/I591；E18/E19；定义 221–223；R627–R629；S54–S60；E0-⑪（相机命名映射）。

## 最值得押注（一句话）

**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用、I587 精度微操作管 25% 精度面），本轮增量押注 I589「规范→测试编译器 + 审计」**——它是三个新点中唯一**零重训、1–2 天可落地、直接封堵归零级尾部风险**（WAF 封锁+飞书规则未读+协议细节多）的点：hard 规则契约测试让提交符合度可验证，运行时 Guard 复用既有护盾零新增延迟风险，审计日志反哺 I588、规范规格反哺 I591；I590 作为训练侧韵律/流式主线在 E18 验证后择优入链，I591 作为数据侧合规底盘在 E19 审计后生效。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 63. 规范治理 · 韵律化流式动作合成 · 合规数据治理 · SCOPE + LGR/TIR + PAS/SSF/UAP/FLA（UniBot-V1 竞赛特化 · 承接 U62）

### 0. 检索核查更新（本轮检索日期：2026-12-18；U57–U62 的 S1–S53 仍有效，此处只列复核与新增）

| # | 来源 | 链接 | 核实结果 |
|---|---|---|---|
| S1-复核 | 排行榜/Runs/主页直抓 | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html ；https://unibot.unitree.com/ | 三页均返回 **Tencent Cloud EdgeOne 拦截页**（「请求已被站点的安全策略拦截」，含 EdgeOne 标识），无任何榜单数据——连续七轮无法静态复核（WAF 封锁）。**维持 U59 快照 8 行**（榜首 MolmoAct/DexHacker 29.7% / 39.0；前 8 平均 25.2/33.8；s_f≈13.2–13.4），人工登录复核优先级升到 P0 首日 |
| S5-复核 | GitHub atom 通道 | https://github.com/unitreerobotics/unibot_submission/commits/main.atom | 仍仅 **2 commits**，最新 **2026-08-21T13:13:37Z「version 2, support observation-based frame-skipping stacking…」**，无新提交；README 语义与 U58–U62 一致（metadata/get_action/reset、obs_delta_indices 双重语义、language 单 str、token 双重校验、N 端口 8765 起、§6 延迟与动作统计可能公示） |
| S6-复核 | HF 官方集合明细 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 | 32 任务不变、全部 lastModified 2026-10-14、非 gated、集合 lastUpdated 2026-09-11；**首次逐任务量化**：969（PaperCupStacking）–1533（ColorArrangement），**合计 33,276 episodes**；fps 30；4×640×480 AV1。**修正 U62**：32 项含 **OrganizeBookshelf**（U62 表漏列，记成 31 项/收纳族 10）；实为收纳/装箱族 11、总计 32。相机键 = observation.images.head_stereo_left/right + wrist_left/right |
| S46-复核 | org 数据资产全量 | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 | org 478、G1_Dex1 149 不变；G1_Dex1 最新 lastModified 仍 2026-11-20（11-12~11-20 批次）；挑战 32 数据集零更新——数据资产线冻结、官方未发新挑战任务 |
| S54-新 | 动作 tokenization 四锚 | https://arxiv.org/abs/2602.15397 （ActionCodec）；https://arxiv.org/abs/2610.00899 （TOAST）；https://arxiv.org/abs/2611.23499 （BiCAT）；https://arxiv.org/abs/2501.09747 （FAST） | ActionCodec：从 VLA 优化视角给动作 tokenizer 设计原则（时间 token 重叠最大化/词表冗余最小化/多模态对齐/低 token 耦合），LIBERO 免预训练 95.5%、架构增强 97.4%；TOAST：对同一量化动作序列随机采样多种 tokenization，少数据（1/16）LIBERO +6.8pp、真机四任务均值 +15.8pp；BiCAT：双臂共享运动表示+伙伴条件化 token 流，十条 RoboTwin 2.0 任务平均 +17.6pp、40.5ms/chunk；FAST：DCT 频域动作 tokenization+FAST+ 通用 tokenizer，匹配扩散 VLA、训练快 5×——**I590 的动作 tokenizer/解码器证据链** |
| S55-新 | CosyVoice 2（流式 TTS 系统答案） | https://arxiv.org/abs/2412.10117 | FSQ 提高码本利用率；预训练 LLM 主干（语义建模与音色建模解耦）；**chunk-aware 因果流匹配**用四种 mask 让同一权重覆盖流式/非流式，首包延迟 ~150ms、流式近乎无损；支持情感/语速/口音细粒度韵律控制——**I590 的流式/韵律/解耦三设计直接锚** |
| S56-新 | VALL-E 2（长序列重复与分组码） | https://arxiv.org/abs/2406.05370 | **Repetition-Aware Sampling** 按解码历史重复度自适应随机/核采样，稳定解码并避开无限循环；**Grouped Code Modeling** 将 codec 码分组预测，缩短序列、加速推理并缓解长上下文退化——**I590 重复子任务与长时程解码的直接锚** |
| S57-新 | 运行时治理两锚 | https://arxiv.org/abs/2604.07833 （Runtime Governance）；https://arxiv.org/abs/2608.09857 （Agentic Harnesses） | Runtime Governance：把治理从 agent 循环外置为专用运行时层——Policy Check、Capability Admission、Execution Monitor、Rollback、Human Override；Policy Guard 输出 allow/modify/deny/escalate；1000 trials 拦截 96.2% 未授权动作、漂移下不安全续行 100%→22.2%、恢复成功率 91.4% 且全策略合规；LLM-as-judge ensemble 门控 holdout 门控 85% 精度/97% 对抗拦截——**I589 运行时层结构与输出语义直接锚** |
| S58-新 | 时序安全规格两锚 | https://arxiv.org/abs/2605.12386 （SafeManip）；https://arxiv.org/abs/2606.05660 （Safe Embodied AI 综述） | SafeManip：任务成功≠安全执行——success rollout 仍可含污染/过早早释放/错误顺序；以 LTL_f 时序属性+ManipVerse 本体跨环境复用安全规则，提出 per-trigger 规范化指标（按安全义务被触发的机会归一化）；跨 7 个机器人基座模型审计显示任务能力与时序安全存在系统性缺口；综述给出跨层 shielding/steering 分类——**I589 规格语言与 I591 时序审计的锚** |
| S59-新 | 低扰动/认证安全两锚 | https://arxiv.org/abs/2606.23754 （FEARL）；https://arxiv.org/abs/2412.10180 （SARA shield） | FEARL：两模块「可验证安全模块 S + 策略」，离线认证大块安全区，运行时 certified 区直接旁路 shield、只在未认证区干预——零违规且 override 率低、性能扰动小；SARA：基于可达性分析的功率/力限制 shield，区分解约束接触（夹持）与自由接触——**I589「认证安全区旁路」与低 override 设计锚** |
| S60-新 | 人形功能安全与柔顺两义 | https://arxiv.org/abs/2608.02809 （fail-passive gap）；https://arxiv.org/abs/2606.00515 （PaCo-VLA） | 人形功能安全：walking biped 的安全状态是主动控制态，违反 ISO 13849-1/EN 60204-1 的 fail-passive 假设；Unitree G1 EDU on-board compute 非安全认证硬件、fail-passive gap 位于 SDA→balancing policy 接口——**G1 平台外部治理层必要性的硬证据**；PaCo-VLA：无源性 shield 让 VLA 只提案柔顺性而不是直接电机命令——此处 compliance=机械柔顺，须与规范合规（I589）显式区分，避免同名混淆 |

**双源与待核状态**：榜单连续七轮无法静态复核（本轮 WAF 拦截，登录复核唯一通道）；飞书规则（S7）未人工核读——干扰与提交细则未知（E0-⑦）；数据集 2026-10-14 变更内容未逐任务核对（E0-⑧）；同名双版本差异未核（E0-⑨）；预训练池 117 数据集格式未核（E0-⑩）；**数据集↔接口相机命名映射未核**（新，E0-⑪：head_stereo_left/right vs cam_left_high/cam_right_high，wrist_left/right vs cam_left_wrist/cam_right_wrist）；reset 时限未知（R623/E15-⓪ 维持）。

**关键核算（沿用 + 本轮口径）**：$s=100p+(1-p)s_f$；p 每抬 1pp ≈ +0.87s。本轮三类收益分开记：①**I589 合规治理**是尾部风险保险，不直接产 p——写成风险调整期望分 $\mathbb E[s]=(1-q_{viol})s_{\text{base}}+q_{viol}s_{pen}$，若把归零/失效级违例概率 q 从估不准（保守按 2–5%）压到 <0.5%，保住的期望分约 **+0.5–1.2s 量级**（按 s_base≈25–30 粗算，仅作量级，不作为 p 侧收益）；②**I590 韵律/流式动作合成**：11 个长时程重复任务 ×1–3pp（相对 I586 的增量）→ 总 p **+0.35–1.0pp**（s +0.3–0.9），外加边界抖动/延迟/循环率改善（隐性）；③**I591 合规数据治理**：条件收益（E19-b），若违规轨迹占比 5–15%，安全加权后 32 任务 ×0.5–1.5pp → 总 p **+0.5–1.0pp**（s +0.4–0.9），且与 I588 失败归因共用审计数据。三者互不争同一预算：I589 走工程/测试（人日），I590 走 SCOPE 重训窗口，I591 走离线数据管线（P0–P1）。

### 1. 本轮新证据分析（对 U62 判断的修正与强化）

**P-规范治理的必要性（本轮最大架构增量）**：三条证据叠加——①**外部规则面不确定但违例代价是归零级**：官网被 EdgeOne WAF 封锁（S1）、飞书规则未读（E0-⑦）、reset 时限未知（R623）、延迟/动作统计可能公示（S5 复核）——这些不是「提升 p」的问题而是「是否有效/是否失格」的问题；而 U58–U62 架构里 I575/I578/I585 都是连续统计/物理异常驱动，**没有任何模块持有可陈述的规范集合**，更无法回答「哪条规则约束了哪个动作/哪次评测会被判违规」。②**运行时治理的学术-工程形态已经成熟**（S57）：Runtime Governance 的分层（Policy Check→Capability Admission→Execution Monitor→Rollback→Human Override）与输出语义（allow/modify/deny/escalate）可直接 migrated；Agentic Harnesses 的 LLM 判官 ensemble 给出「许可性检查」路线。③**安全执行≠任务成功**（S58）：SafeManip 以 LTL_f 时序属性审计 7 个基座模型，发现成功 rollout 仍系统性含时序违例，且提出 per-trigger 指标避免「高风险任务天然违规多」的归一化偏差；FEARL（S59）证明「离线认证安全区+运行时只在未认证区介入」可做到零违规且低 override/低性能扰动——这正好回应「加了 Guard 会不会拖慢/降分」的担心；人形 fail-passive gap（S60）则直接说明 G1 这类平台没法靠硬件认证兜底，必须在软件栈外置治理层。**结论：I589 填的是「规范规格+审计+低扰动执行」空白，不是再堆一个异常检测器。**

**P-数据侧合规缺口（I591 的直接动机）**：32 挑战集 33,276 episodes（S6 复核）全部 Apache-2.0 非 gated，但**许可合规 ≠ 行为合规**：SafeManip 证明成功示范也可能含污染/过早释放/错误时序；行为克隆对这类轨迹没有天然免疫力（甚至会模仿捷径），且竞赛/评测若含安全或规则判罚，违规轨迹是负资产。U58–U62 的 I574 重标注、I588 失败归因只处理「任务失败」，从未处理「成功但违规」。加上 117 个非挑战 G1_Dex1 拟入预训练池（E0-⑩），需要统一来源/许可/同意/变换台账（datasheet/provenance manifest），否则 P2 扩容会把未知风险带进重训。

**P-语音合成→动作合成的结构同构（I590 的完整证据链）**：①**动作 tokenizer 是被低估的性能杠杆**——ActionCodec/TOAST/BiCAT/FAST（S54）一致显示：tokenizer 设计（时间重叠、词表冗余、跨臂协调、频域压缩）直接决定 VLA 收敛速度、少数据性能与推理延迟（BiCAT 40.5ms/chunk）；这与 TTS 里「语音 tokenizer/codec 决定声学上限」同构。②**流式/非流式统一与边界**——CosyVoice 2（S55）用 chunk-aware 因果流匹配 mask 让一套权重覆盖离线高质量、低延迟流式与折中，并用重叠缓存处理 chunk 边界；我方接口恰好是 chunk 制（get_action 返回 K 步块、块边界重调）且可拿剧本（I583）的**未来技能 token 作为 lookahead 文本**，天然适配「文本前瞻填充」式流式合成。③**长时程重复/循环**——VALL-E 2（S56）的 repetition-aware sampling 与 grouped code modeling 正对 31% 重复子任务（PackBag/ColorArrangement/SpellRobot 等）的自回归重复/进度停滞与长上下文退化。④**韵律/时长可控性**——TTS 把语速/情感/时长作为可控条件独立于文本内容；我方参照系里 I569 锚点已有阶段时长分布统计、I587-b 已有相位档、I572 需要阶段预算先验、I583 有剧本阶段序列——把「内容（σ）/进度（u）」（I586 已有）扩展为「内容+韵律（时长 d、速度/平滑档 s、接触风格 c、chunk 长 K）」是低增量、多消费的结构升级。⑤**评估同构**——TTS 用 ASR 往返 WER 度量可懂度；动作合成可用反 tokenizer/阶段归因做 round-trip 一致性（ActionASR），既做 E18 指标也可在线触发 I570/I589 复核。

**P-对 U62 的实证修正（数据核查）**：本轮逐项重抓官方集合，确认 32 任务清单**包含 OrganizeBookshelf**。U62 的族表漏列它（只列了 31 行、收纳/装箱算 10），实为 32 任务、收纳/装箱族 11（PackBag, PackDoll, PackPhone, StoreCups, StoreEarphones, StorePaddle, OrganizePencilCase, OrganizeStationery, OrganizeTools, ToolboxStorage, **OrganizeBookshelf**）。该修正不改变「精度关键 8 任务（25%）」判断；长时程重复子集按新表复核为 **10–11 任务（31–34%）**（OrganizeBookshelf 视为长时程收纳）。另确认每任务 ≈1000 episodes、fps 30、4×640×480 AV1，相机键与接口命名不一致（E0-⑪）——影响 I586/I590 训练-部署一致性与 I591 审计时的图像字段读取。

**P-剩余时间与风险结构的再平衡**：WAF 封锁+学术零命中+竞品无公开写文意味着外部信息矿藏继续枯竭（I588 判断强化）；I590 需要重训窗口，若剩余时间收紧容易被 SCOPE 主线挤掉——所以设计为「推理旋钮先行（时长自适应 chunk/韵律重定时）+ 训练侧 codec/flow 头可选」的两段式，E18 前置审计不达标即回退到 I586 条件化 + I587 相位档存量。I589/I591 全是离线/低延迟工程，不占重训预算，即使在短周期也做得完。

### 2. 方案总体架构（SCOPE + LGR/TIR + PAS/SSF/UAP/FLA + PGS + GOV）

```
                    ┌──────────────── 离线（承 U62 + 本轮新增）────────────────────────────┐
                    │【I589-a】规范编译器：竞赛规则/README/飞书(S7)/安全标准 → Φ={hard,temporal,soft}│
                    │    ├ 离线合同测试套件（API/端口/token/reset/延迟/无外联/确定性/披露）      │
                    │    ├ LTLf 时序安全规格 + ManipVerse 式谓词本体 + per-trigger 指标          │
                    │    └ 规则版本化/歧义登记；E0-⑦规则人工核读后入库                           │
                    │【I591】SafeDataCuration：33,276 ep 按 Φ 审计→违规片段/标签→安全权重 w_i    │
                    │    └ 来源/许可/同意/变换台账（32 挑战集 + 117 预训练候选 E0-⑩）            │
                    │【I590-训练】ActionCodec：内容 token(σ,u) + 韵律 p(d,s,c,K) → chunk-aware     │
                    │    流式流匹配动作头；重复感知解码/分组码选项；SCOPE 重训窗口内验证          │
                    │【I584 修正】32 族表补 OrganizeBookshelf；I583 剧本预编译；I585 参考统计      │
                    └───────────────▲──────────────────────────────────────────────────────┘
                                    │ 规则库/测试结果/审计台账/权重/权重/参考分布
┌───────────────────────────────────┴────────────────────────────────────────────────────┐
│ 在线 PolicyService（N 端口；U60 ⓪–⑧ 全保留；I589 包在外壳）                              │
│ 启动/提交前：I589-b 自检（协议握手/reset 语义/延迟预算/确定性/无外联）→ 不通过即拒发        │
│ reset()：I576 语言缓存 → I583 剧本加载 → I585-a reset 探针 → I589 reset 审计初始化         │
│ get_action(obs) @ chunk 边界：                                                          │
│ ⓪ I576 语言路由 + 簇 adapter（I582）+【I589】规则上下文注入                     [D0]     │
│ ① I562 残差接触 → q_t；I587-a 偏差自校准 b̂；【I590-c】韵律/时长条件 p, d̂       [D0<1ms]  │
│ ② I570 进度信念/阶段验证 + 故障诊断；【I590-e】ActionASR 往返一致性门           [D1<50ms] │
│ ②½-a I580 意图前馈；【I586 条件 σ,u → VLA；I590 韵律 p → 动作头】              [D1]      │
│ ②½-b I578 事件确认（IoU 与门+状态机四出口）                                     [D1]      │
│ ②¾ I585-b 双通道哨兵→保守模式；【I589-c】时序 Monitor 接 LTLf（只在未认证区）    [D1]      │
│ ③ I585 行为统计（并入②¾）                                                       [D1]      │
│ ④ I572 得分预算（+I590 d̂ 阶段预算先验）                                        [D0]      │
│ ⑤ I571 VLA 出块；【I590】语义/韵律条件化 chunk-aware 流式解码（可选 codec 头）    [D2]      │
│ ⑤½ I587-c 微搜索子程序（精度技能；I589 安全规格可 modify 半径/步数）             [D2]      │
│ ⑤¾ I587-b 相位档（= I590 韵律旋钮之一：chunk 减半+限速降档）                     [D0]      │
│ ⑥ I575 软截断安全尾 →【I589-c】Policy Guard：allow/modify/deny/escalate → 审计   [D0<1ms] │
│ ⑦ I577 延迟补偿 + I567 率限平滑；⑧ 可选延迟垫片                                      │
│ 审计：每条干预写 (rule_id, input_hash, verdict, fallback, latency, timestamp) → I588  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

分层说明：I589 是**规范外壳 + 审计 + 低扰动执行**（不新造护盾，复用 I575/I578/I585/I587 能力作 actuator；认证安全区可旁路）；I591 全离线数据侧；I590 训练侧进 SCOPE 重训窗口，推理侧先上零重训旋钮（d̂/韵律重定时/自适应 chunk），受 E18 闸门约束；I584 仅修正族表。

### 3. 创新点清单（I561–I588 承 U62 保留；I589/I590/I591 本轮新增全展开）

**保留段（要点重述，全文见 U59–U62）**：I561 轴对齐轻增强 · I562 残差接触证据 · I567 平滑限速 · I568 N 端口 serving · I569 步骤锚图 · I570 进度验证器 · I571 目标条件化 VLA（本轮 +韵律条件扩展口）· I572 得分预算规划器（+d̂ 预算先验）· I574 回顾重标注引擎（+安全标签消费）· I575 软截断安全尾 · I576 语言接地路由器 · I577 分级推理栈 · I578 干扰感知护盾 · I579 生成式场景锻造 · I580 意图前馈护盾 · I581 评测可用性工程 · I582 任务隔离联邦聚合 · I583 TaskPlaybook · I584 TaskGrammarKG（本轮修正补 OrganizeBookshelf）· I585 RealObsSentinel · I586 SkillProgCond · I587 FineMicro · I588 FailMine。工程卫生：I567/I568 继续。

---

**I589 NormGovernor（规范即代码：编译器 + 运行时治理 + 审计；本轮新增）**
- **直觉**：伦理与合规在机器人竞赛里不是「多做安全动作」，而是「把允许/禁止的行为写成可执行规范，让每次提交/每个动作都能对规范负责并可追溯」。规范不落地成测试与监控，就只是文档。
- **动机**：外部规则面被 WAF 封锁（S1）+ 飞书规则未读（E0-⑦）+ 协议细节多（S5）；现有护盾均为统计/物理异常驱动，无规范规格层；SafeManip 证明时序安全与任务成功分离（S58）；Runtime Governance 证明外置治理层可低扰动落地（S57）；FEARL 证明认证安全区旁路可保持低 override（S59）；G1 fail-passive gap 证明硬件兜底不可依赖（S60）。
- **与现有方案的差异**：①不是新护盾，而是**规范规格层**：每条规则 φ 都有 (scope, predicate, monitor, severity, fallback, test)，可被离线测试、在线监控、审计日志三处消费；②**hard protocol / temporal safety / soft ethics 三分**：hard 规则违例是失格/失效级（必须 P0 清零），temporal 规则是执行序列级 LTL_f（SafeManip 式 per-trigger 指标），soft 规范是伦理/隐私/披露（默认保守+升级人工）；③**认证安全区旁路**（FEARL 式）：离线认证的状态-动作区直接放行，Monitor 只在未认证区/规范敏感区介入，override 率与延迟可定价；④**歧义登记**：pin 住「规则未读/语义歧义」为显式风险项，不装作知道；⑤与 I578/I585 的边界：它们管统计异常/干扰，I589 管规范满足；I589 输出 verdict 后交给它们执行保守化。
- **组件**：①**I589-a 规范编译器**：规则源（竞赛页/README/飞书 S7/数据许可）→ 规范条目 φ；hard 规则编成合同测试（mock server 握手、端口范围、token 双重校验、reset 时延/幂等、obs 键/相机映射 E0-⑪、无外联扫描、确定性/固定种子、延迟与动作统计披露）；temporal 规则编成 LTL_f/predicate monitor（不超速/超力、不碰人/不越界、夹持前有支撑、释放前有放置面、阶段顺序合法）；soft 规则编成策略偏好+人工升级；②**I589-b 离线合规套件**：提交前运行（P0 每日/每次发版），输出覆盖率/通过率和失败反例；③**I589-c 运行时 Policy Guard**：`verdict ∈ {allow, modify, deny, escalate}`，modify 修改动作（降速/回退/改 chunk/改路径），deny 触发安全 fallback（hold/retract/park），escalate 写审计并交人工/保守模式；接在 I575 之后、I577 之前，D0 预算内；④**I589-d 审计总线**：结构化日志（rule_id、input hash、verdict、fallback、延迟、时间戳）+ 版本化规则库 + 提交合规报告；反哺 I588（违例归因节点）与 I591（同一规范审计数据）。
- **技术可行性**：纯工程/解析/测试，无训练无接口改动；规范解析先用人工核读+模板，不依赖 LLM 在线（离线 LLM 只做候选提取、人工确认）。
- **所需资源**：规范编译器/契约测试 1–2 天；运行时 Guard 接现有护盾 1–2 天；E19-a 评测 1 天；无新数据/无重训。
- **落地步骤**：①P0 首日：拿飞书规则+README+官网文案人工核读，hard 规则清单落库（E0-⑦ 关闭）；②P0：合同测试套件跑通现有提交包；③P1：时序规范首版（8 精度+11 长时程优先）+ Monitor 上线（影子模式先观察 override 率）；④P1/P2：认证安全区旁路 + 审计报表 + 与 I588/I591 联调。
- **风险**：规范遗漏/误读（R627：规则源变更触发重编译+版本哈希+歧义登记+双人复核）；Guard 干预拖低得分（低扰动：认证区旁路、modify 优先于 deny、override 率监控、E19-a 红线不降 p）；延迟超预算（D0 hard 规则用查表/O(1)，LTLf 监控只在 chunk 边界 D1 跑）。

**I590 ProsodyVLA（韵律化流式动作合成：内容/韵律解耦 + chunk-aware 流匹配 + ActionASR；本轮新增）**
- **直觉**：VLA 出动作块就像 TTS 把文字读成语音——「读什么」和「读多快/什么语气/多长」是两件事；把韵律显式化，才能既让长时程任务不抢拍/不重复，又让精度阶段自动放慢，还能边生成边执行不卡顿。
- **动机**：固定 chunk/固定节奏无法按技能/阶段调节（I587-b 只能手调档位）；31% 重复子任务有重复/循环与进度停滞风险（S56）；chunk 边界开环抖动与流式延迟需要统一生成配方（S55）；动作 tokenizer 是收敛/少数据/延迟杠杆（S54）；TTS 的 ASR 往返可懂度评估可迁移为动作一致性校验。
- **与现有方案的差异**：①相对 I586（只加技能/进度条件 σ,u）：I590 把条件扩展为**韵律向量 p**（时长 d、速度/平滑档 s、接触/柔顺风格 c、chunk 长 K），且把「内容意图」与「连续动作解码」结构解耦（语义 token 流→chunk-aware 流式解码器）；②相对 I587：I587-b 的 chunk 减半/限速成为 p 的推理旋钮实例，I587-c 微搜索是 p 的特例轨迹；③相对固定 diffusion/flow 动作头：chunk-aware causal flow matching 统一流式/非流式、边界重叠缓存，并用 I583 剧本的未来技能 token 做 lookahead（对应 CosyVoice 2 文本前瞻填充）；④重复感知解码/分组码（VALL-E 2 式）直面重复子任务循环；⑤ActionASR 往返校验是新评估/轻量在线门（不新开模型，复用反 tokenizer/I570 归因）。
- **组件**：①**I590-a 动作 codec**（可选训练侧）：动作 chunk 离散/连续 token 化（时间重叠最大化、低冗余，FAST/ActionCodec/TOAST 原则），语义 token（σ,u）与连续残差分离；②**I590-b chunk-aware 流式流匹配动作头**：因果 chunk mask 训练，推理支持流式（重叠缓存）与离线两模；历史 chunk+未来语义 lookahead（剧本）+韵律 p 作条件；③**I590-c 韵律/时长控制**：时长预测 d̂=fψ(obs,σ,p)（由 I569 锚点弧长统计监督）、速度/平滑档 s（I567 限速/I577 补偿接口）、接触风格 c；训练时对 p 做随机化/dropout 使推理可控；零重训先手：用锚点统计 d̂ 做**自适应 chunk 长**+动作重定时（速度缩放/warp）回放验证；④**I590-d 重复感知解码与分组码（可选）**：对离散自回归分支用 repetition-aware sampling（按历史重复度切换采样）与 grouped codes 缩短长序列；非自回归分支用 ActionASR 检出重复后带惩罚重采样；⑤**I590-e ActionASR 往返校验**：`A_chunk → inverse codec/I570 归因 → (σ̂,û)` 与意图条件 (σ,u) 比对，得到动作可懂度误差 AIER（编辑距离归一），高误差触发 I570 复核/I589 Guard；E18 指标。
- **技术可行性**：推理旋钮（d̂ 自适应 chunk、p 档位、重定时）当天可上/零重训；完整 codec+flow 头需 SCOPE 重训窗口；所有接口不变（仍返回 K 步块）；I590-e 可用现有 I570 归因离线回放实现。
- **所需资源**：推理旋钮 1–2 天；ActionASR 回放 1–2 天；完整训练并入 SCOPE 窗口（边际：动作头替换+条件 embedding，约 2–4 天工程）；E18 评测算力复用 E8 框架。
- **落地步骤**：①P0：d̂ 自适应 chunk/韵律重定时影子回放 + ActionASR 实现；②P1：E18-⓪ 审计（d̂ 误差、AIER 分布、重复率）；③P1：完整 codec/flow 头在重训窗口对照（仅长时程 11 任务+4 回归短任务）；④达标后 P2 全量+重复感知选项裁决。
- **风险**：重训收益不抵成本/干扰 SCOPE（R628：E18 闸门，先零重训旋钮，训练侧仅在不劣于基线+延迟达标时入链）；韵律条件错误导致抢拍/过慢（条件 dropout+剧本供给+I570 校准+安全回退到固定档）；动作 tokenizer 重建误差影响接触精度（保留连续残差头/仅在非精度或先验证精度 8 任务不退化；E18 回归护栏）。

**I591 SafeDataCuration（合规数据治理：时序安全审计 + 安全加权 + 来源/许可台账；本轮新增）**
- **直觉**：训练数据像语音合成的录音语料——不是「有许可就能直接学」，还要检查录音里有没有违规发音/噪声/不当内容；成功示范也可能包含不安全捷径，直接模仿等于把它们蒸馏进策略。
- **动机**：33,276 episodes 从未做行为合规审计（S6）；SafeManip 证明 success rollout 可含时序违例（S58）；117 非挑战数据集拟进预训练池（E0-⑩）但来源/许可/同意/变换未盘点；I588 失败归因只覆盖失败轨迹，缺成功但违规样本。
- **与现有方案的差异**：①I574 重标注处理「任务失败/阶段错误」，I591 处理「任务成功但规范违例」与「数据来源合规」；②与 I589 共享同一套规范 Φ（一处定义两处用：运行时监控 + 离线审计）；③不是剔除样本这么简单：输出 segment 级违规标签 v_i、安全权重 w_i、数据版本/台账，同时供 I588（违例模式统计）、I574（重标注）、I590（训练加权）消费。
- **组件**：①**I591-a 时序审计器**：在 32 集（及预训练池）上按 Φ_temporal 扫描，输出谓词级违例事件（碰撞/超速/越界/无支撑释放/过早释放/阶段乱序/拖拽等）与 per-trigger 违例率；用动作+本体状态（相机可选）计算，无需新标注模型；人工抽检校准；②**I591-b 安全加权/过滤**：segment 权重 w_i=1/(1+λ v_i)（v_i 违规严重度），超阈值样本剔除；与 I588 PR 联动；③**I591-c 来源账本**：数据集→许可/来源/URL/版本哈希/变换/个人数据标志/同意状态，生成 datasheet；E0-⑩ 格式核对（相机映射 E0-⑪、fps 30、动作维度）一并落账；④**I591-d 重训消费**：SCOPE 训练按 w_i 加权，E19-b 对照。
- **技术可行性**：全离线；谓词从动作/本体可直接算（无需额外标注）；与 I588 回放存储共用；人工抽检 100–200 条校准。
- **所需资源**：审计脚本 1–2 天；300–500 episode 抽检 + 校准 1–2 天；无在线开销、无接口改动。
- **落地步骤**：①P0：抽 32 任务各 ~10 episodes 做违规率粗估+谓词定义评审（E19-b-⓪）；②P0：来源/许可台账首版（E0-⑩/⑪ 同批）；③P1：全量审计 33,276 ep，输出权重与标签；④P1/P2：SCOPE 重训对照（curated vs raw）。
- **风险**：谓词误报/漏报（R629：双标注人工抽检 agreement≥85% 才全量；保守谓词只覆盖可观测事件；误报用降权不硬删）；审计把不可避免的接触（如插接用力）误判为违规（按任务接触带/阶段设上下文阈值，ManipVerse 式对象/任务谓词）；过度过滤导致分布偏移/降分（E19-b 红线：p 不降 >0.5pp，否则退回只降权不删）。

### 4. 形式化定义（U63 定义 221–223；196–220 承 U58–U62 有效）

**定义 221（规范治理 / Compliance-as-Code）**：规范集 $\Phi=\Phi_{\text{hard}}\cup\Phi_{\text{temp}}\cup\Phi_{\text{soft}}$，每条规范 $\varphi=(R_\varphi, P_\varphi, M_\varphi, \mathrm{sev}_\varphi, F_\varphi, T_\varphi)$：规则源/范围 $R_\varphi$、时序谓词 $P_\varphi$、监控器 $M_\varphi$、严重度 $\mathrm{sev}_\varphi\in\{\text{hard},\text{temp},\text{soft}\}$、违例回退 $F_\varphi$、可执行测试 $T_\varphi$。对执行轨迹 $\tau=(x_{0:T},a_{0:T})$，违例判定 $V_\varphi(\tau)\in\{0,1\}$；时序规范以 LTL_f 表达，如 $\varphi_{\text{safe}}=G(\neg\text{unsafe\_contact}\wedge \neg\text{out\_of\_workspace})$、$\varphi_{\text{place}}=G(\text{release}\Rightarrow \text{Prior}(\text{on\_support}))$。运行时 Policy Guard 为映射 $g:(x_t,a_{t:t+K},\Gamma_t)\mapsto (\delta,\tilde a)$，$\delta\in\{\text{allow},\text{modify},\text{deny},\text{escalate}\}$；modify 返回约束投影后的动作 $\tilde a$，deny 返回安全回退 $a^{\text{safe}}\in\mathcal A_{\text{safe}}(x_t)\neq\varnothing$。定义 override 率 $OR=\frac{1}{T}\sum_t\mathbb 1[\delta_t\neq\text{allow}]$，per-trigger 违例率 $V^{\text{pt}}_\varphi=\frac{\sum_t V_\varphi(t)}{\sum_t \mathbb 1[\text{trigger}_\varphi(t)]}$（SafeManip 口径）。认证安全区 $\mathcal X_{\text{cert}}$ 内直接放行（$\delta=\text{allow}$）以降低 override/延迟；离线契约测试覆盖率 $\mathrm{cov}=|\{\varphi:\exists T_\varphi \text{ pass}\}|/|\Phi_{\text{hard}}|$ 要求 =1。

**定义 222（韵律条件化流式动作合成）**：语义 token $z_t=(\sigma_t,u_t)$（承定义 218）；韵律向量 $p_t=(d_t,s_t,c_t,K_t)$：阶段时长/剩余时长 $d_t$、速度-平滑档 $s_t$、接触/柔顺风格 $c_t$、chunk 长 $K_t$。动作 chunk 生成模型 $A_{t:t+K}=G_\theta(o_{\le t},\ell,z_t,p_t,A_{<t},z_{>t}^{\text{lookahead}})$，其中 $z_{>t}^{\text{lookahead}}$ 来自 I583 剧本未来阶段 token；$G_\theta$ 采用 chunk-aware 因果流匹配：训练时对 chunk 内/跨 chunk 位置施加因果掩码 $m\in\mathcal M$（离线/流式/折中统一权重），推理时按流式掩码生成并以重叠缓存拼接边界（与 I567/I577 平滑衔接）。时长预测器 $\hat d_t=f_\psi(o_{\le t},z_t,p_t)$，自适应 chunk 长 $K_t=\mathrm{clip}(\lceil \hat d_t/\Delta t\rceil,K_{\min},K_{\max})$。训练对 $p_t$ 以概率 $p_{\text{drop}}$ 置空并随机扰动（韵律鲁棒），使推理可连续调 $s_t$（I587-b 档位）。ActionASR 往返：$(\hat\sigma,\hat u)=\mathrm{Inv}_\phi(\mathrm{Enc}(A))$，动作可懂度误差 $\mathrm{AIER}=\mathrm{ED}((\hat\sigma,\hat u),(\sigma,u))/\max(|(\sigma,u)|,1)$；$\mathrm{AIER}>\theta_{\text{aier}}$ 触发 I570 复核或 I589 Guard。重复感知采样：对离散自回归分支，在步 $t$ 统计历史重复度 $\rho_t$，按 $\rho_t$ 在随机/核采样间切换或对已出现 token 施加惩罚（VALL-E 2 式），分组码将 $g$ 帧码合并为一步以缩短长序列。

**定义 223（合规数据治理）**：对示范片段 $i$（episode/segment），时序审计给出违规事件集 $E_i=\{(t,\varphi):V_\varphi(t)=1\}$ 与严重度 $v_i=\sum_{(t,\varphi)\in E_i}\mathrm{sev}_\varphi\cdot\kappa_\varphi$（$\kappa_\varphi$ 为置信度/权重），安全权重 $w_i=1/(1+\lambda v_i)$；$\max_\varphi v_{i,\varphi}>\tau_{\text{filter}}$ 则剔除。训练目标 $\mathcal L_{\text{cur}}\!=\!\sum_i w_i\mathcal L_i$（承 SCOPE 损失）。来源台账 $\mathcal D=\{(id,\text{lic},\text{src},\text{hash},\text{transforms},\text{personal\_flag},\text{consent})\}$，要求可追溯到条目级；格式对齐检查输出可用集 $\mathcal U\subseteq\mathcal D$（含 E0-⑪ 相机映射、fps/动作维度/控制频率核对）。指标：per-trigger 违例率、违例片段占比、标注一致性 agreement、剔除后分布偏移（特征 MMD/KL 监控）与 p 不降约束。

### 5. 算法伪代码（U63 增量；U62 §5 的 I586/I587/I588 部分继续有效）

```python
# ── I589 规范编译 + 运行时 Guard ────────────────────────────────────
def compile_rules(rule_sources):
    Phi = []
    for src in rule_sources:
        for r in parse_rule_src(src):                      # 人工确认+LLM 候选
            phi = Norm(scope=r.scope, pred=r.pred, sev=r.sev,
                       monitor=build_monitor(r.pred, r.kind),  # LTLf/谓词
                       fallback=select_fallback(r), test=build_test(r))
            Phi.append(phi)
    assert audit_coverage(Phi) == 1.0                      # E19-a 门
    return Phi

def policy_guard(phi_set, x, a_chunk, ctx):
    out = []
    for a in a_chunk:
        verdict = ("allow", a)
        if x in certified_safe_region(x, ctx):             # FEARL 式旁路
            out.append(a); continue
        for phi in phi_set.active(x):
            ok, witness = phi.monitor.step(x, a, ctx.history)
            if not ok:
                if phi.sev == "hard":
                    verdict = ("deny", phi.fallback(x, ctx)); break
                elif phi.sev == "temp":
                    verdict = ("modify", project(a, phi.constraint(x, ctx)))
                elif phi.sev == "soft":
                    verdict = ("escalate", conservative(a, phi))
        log_audit(verdict, rule_id=getattr(phi, "id", None),
                  x_hash=hash(x), a=a, ts=now())           # → I588/I591
        out.append(verdict[1])
    return out                                             # 始终 ∈ A_safe

# ── I590 韵律/时长条件化流式解码 + ActionASR ─────────────────────────
def prosody_condition(z_t, obs, playbook, budget):
    d_hat = duration_head(obs, z_t)                        # 由 I569 锚点监督
    K = clip(ceil(d_hat / DT), K_MIN, K_MAX)
    s = prosody_gear(z_t.sigma, budget.rem)                # I587-b 档位联动
    c = contact_style(z_t.sigma, obs)                      # 柔顺/普通/精度
    return (d_hat, s, c, K)

def stream_action_chunk(policy_head, obs, lang, ctx):
    z_t = ctx.playbook.current                              # I583 阶段 σ
    p = prosody_condition(z_t, obs, ctx.playbook, ctx.budget)
    z_look = ctx.playbook.future_tokens(lookahead=1)       # 流式前瞻 token
    A = policy_head.sample(obs, lang, condition=(z_t, p),
                           lookahead=z_look, past=ctx.past_chunks,
                           mask=STREAM_MASK, repetition_aware=True)
    aier = action_roundtrip(A, intended=z_t)               # ActionASR
    if aier > CFG.theta_aier:                              # 触发复核
        A = ctx.compose.verify_or_fallback(A, z_t, ctx)
    return overlap_cache_merge(A, ctx.past_chunks)         # 边界平滑

def action_roundtrip(A, intended):
    tokens = action_codec.encode(A)                        # 反 tokenizer
    pred = inverse_attr_probe(tokens)                      # 复用 I570 归因
    return edit_distance(pred, intended) / max(len(intended), 1)

# ── I591 合规数据审计 + 安全加权 ─────────────────────────────────────
def audit_and_weight(episodes, phi_temporal, ledger):
    weights, labels = {}, {}
    for ep in episodes:
        events = []
        for phi in phi_temporal:
            for t in phi.scan(ep.proprio, ep.actions, ep.frames):
                events.append((t, phi.id, phi.sev))
        v = sum(sev_weight[e[2]] for e in events)
        if max_severity(events) > CFG.tau_filter:
            continue                                       # 剔除超阈值
        weights[ep.id] = 1.0 / (1.0 + CFG.lam * v)
        labels[ep.id] = events
    return weights, labels, ledger_check(episodes, ledger)
```

### 6. 复杂度与资源预算（增量；U58–U62 §6 全表继续有效）

| 模块 | 离线/在线 | 复杂度 | 资源 |
|---|---|---|---|
| I589-a 规范编译/合同测试 | 离线 | O(|Φ|) 规则解析+测试 | 1–2 天；人工核读 S7 规则 0.5 天 |
| I589-c 运行时 Guard | 在线 | hard 规则 O(1)/步；LTLf 仅在 chunk 边界 O(|φ|) | D0<1ms（hard）/D1（temp）；影子模式先跑 |
| I589-d 审计总线 | 在线 | 追加写 O(1) | 存储纪律；异步落盘 |
| I590 推理旋钮（d̂/韵律/自适应 chunk） | 在线 | 查表+O(1) 缩放 | 1–2 天；无重训 |
| I590 训练侧 codec+flow 头 | 离线（SCOPE 窗口） | 动作头替换+条件 embedding | 2–4 天工程；重训窗口内 |
| I590-e ActionASR | 离线回放/可选在线 | O(K) 编码+归因 | 1–2 天；复用 I570 |
| I591 时序审计（32 集 33,276 ep） | 离线 | O(N_ep×T×|Φ|) | 脚本 1–2 天；抽检 1–2 天；无训练 |
| E18/E19 | 离线评测 | 各 ≈ E8 算力 | 复用评测框架 |

### 7. 实验设计（E0–E17 承 U62 有效；新增 E18/E19；修正 E0-⑪）

- **E18 韵律化流式动作合成（I590，P0 影子→P1）**：⓪ 审计先行：d̂ 预测 MAE（按 σ 分层）、AIER 分布（基线与 ActionASR 反 tokenizer 重建误差）、重复率/循环率（长时程 11 任务）。①零重训旋钮：{基线固定 chunk} vs {d̂ 自适应 chunk} vs {+韵律重定时/档位联动}，指标 p/s、边界 jerk/加速度不连续、延迟 p50/p95、循环率；②完整训练侧（仅在 E18-⓪/① 显示有空间且重训窗口允许）：{基线动作头} vs {chunk-aware 流式流匹配+韵律条件} vs {+重复感知/分组码}，长时程 11 任务+精度 8 任务；指标 AIER、p、s、延迟、接触精度退化；③闸门：长时程子集 ≥ 基线 +1pp（或同分但延迟/循环率显著改善）、4 短任务回归无退化（≥−0.5pp）、延迟不超 §6/接口预算、动作重建误差不增 >10%。
- **E19 合规治理与数据审计（I589/I591，P0–P1）**：**E19-a 运行时**：规则覆盖率（hard=100%）、离线合同测试全绿（含 reset 时限/端口/token/无外联/相机映射 E0-⑪）、红队 100 条模拟违例拦截率（≥95% 硬规则/≥85% 时序）、per-trigger 违例率、override 率（干净场景 ≤2%，影子模式先测）、认证区旁路率（≥70%）、审计字段完整率 100%、Guard 延迟 D0；红线：p 不降 >0.5pp、collision/场景扰动不增（承 E17）。**E19-b 数据**：抽样 32 任务 ×300–500 episodes 双人/模型双标注（agreement≥85% 才全量）；全量审计输出违规片段占比（按任务族，重点精度/长时程/织物）；对照 {raw 训练} vs {安全加权 w_i} vs {过滤+加权}：per-trigger 违例率、p、s、分布偏移；红线：p 不降 >0.5pp，违例率降 ≥50% 才启用过滤（否则只用降权）。**E0-⑪（数据核对，P0）**：数据集相机键↔接口 cam_* 映射、分辨率/resize、fps 30↔部署控制频率对齐、obs_delta_indices 语义核对，输出字段映射表。
- **E0-⑦（规则核读，P0 首日）**：人工读取飞书竞赛规则与官网文案，填写 hard/soft 规则清单与歧义项（本项不是算力实验而是 I589-a 的输入门）。

### 8. 风险登记（R594–R626 承 U62 有效；新增 R627–R629）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R627 规范遗漏/误读（规则源变更、飞书未读、语义歧义） | 合规层给出错误保证，still 失格 | 中 | 规则版本哈希+变更触发重编译；歧义登记+双人复核；E0-⑦ 首日核读；hard 契约测试覆盖=100%；保守默认 |
| R628 韵律/流式重训成本高、收益不抵或拖累 SCOPE | 重训窗口被挤占、回归 | 中 | 两段式：零重训旋钮先上；E18 闸门（不达标不入链）；动作重建误差与短任务回归护栏；保留基线动作头 |
| R629 数据审计误报/过度过滤或漏报 | 分布偏移降分或违规未清 | 中 | 双标注 agreement≥85%；上下文阈值（接触任务例外）；先降权后过滤；E19-b p 不降红线；audit 只覆盖可观测谓词 |

**最大风险（更新）**：仍为 R594+R595（评分点错位与示范外失败）；本轮 I589 把「归零级合规风险」显式化并封堵，I590 训练侧被 E18 闸门隔离，I591 被 E19 红线隔离，均不改变主轴风险结构。

### 9. 分阶段技术路线图（增量更新；框架承 U62 §9）

| 阶段 | 时间 | 本轮增量内容 | 闸门增量 | 回滚点 |
|---|---|---|---|---|
| **P0 基线冲刺** | 第 1–2 周 | + 人工核读飞书规则 E0-⑦ + I589 hard 契约测试/提交前自检；+ I589 运行时 Guard 影子模式；+ I590 d̂ 自适应 chunk/ActionASR 回放 + E18-⓪；+ I591 抽检+来源台账（E0-⑩/⑪）；+ I584 补 OrganizeBookshelf | G1 既有项 + **hard 契约测试全绿 + E0-⑦ 关闭 + 相机映射 E0-⑪ 落表** | tag v0.1 |
| **P1 主线** | 第 3–6 周 | + I589 时序 Monitor 上线（shadow→启用）+ E19-a；+ I590 完整 codec/flow 头进 SCOPE 窗口（E18-①②）+ 重复感知选项；+ I591 全量 33,276 ep 审计 + E19-b 对照；+ I588 消费合规审计日志 | G2 新增：**E19-a 红线全绿（零 hard 违例/override≤2%/p 不降）**、**E18 训练侧达标才入链**、**E19-b 违例率降≥50% 且 p 不降>0.5pp**；哨兵标定全绿（承 U62） | tag v0.2 |
| **P2 数据与收尾** | 第 7 周起 | + 预训练池（E0-⑩ 可用集）过 I591 台账/审计后混入重训；+ I590 全量/重复感知裁决；+ I589 认证安全区旁路+合规报告；+ I588 每轮挖掘含规范违例归因 | G3 既有项 + 预检/金丝雀/哨兵三绿（承 U62）+ 合规报告版本化 | tag v1.0（最稳提交） |

### 10. 修剪与继承表（U62→U63）

| 来源 | 处置 | U63 去向 |
|---|---|---|
| U62 I561–I588（SCOPE+PAS+SSF+UAP+FLA+PGS） | 保留 | 定义 196–220 继续有效 |
| U62 I584 权威 32 任务表 | 修正 | 补 OrganizeBookshelf；收纳/装箱族 11、总计 32 |
| U62 I587 timeline b 相位档 | 升级 | → I590 韵律向量 p 的推理旋钮实例（保留原独立功能） |
| U62 I570 进度验证器 | 升级 | + ActionASR 往返一致性证据 |
| U62 I572 预算规划 | 升级 | + I590 d̂ 阶段预算先验 |
| U62 I574 重标注 | 升级 | + I591 安全/违规标签消费 |
| U62 I588 失败归因 | 升级 | + I589 审计日志的规范违例归因维度 |
| 「新护盾」候选 | 合并 | → I589 只做规范外壳，执行复用 I575/I578/I585/I587 |
| 「安全数据清洗」候选 | 合并 | → I591 数据侧（不新开训练点） |
| 「TTS/ASR 往返校验」候选 | 合并 | → I590-e（不新开模型） |
| U62 E16/E17、R624–R626、S46–S53 | 保留 | 全部有效 |
| U63 新增 | — | I589/I590/I591；E18/E19；定义 221–223；R627–R629；S54–S60；E0-⑪；§9 闸门增量 |

### 11. 一句话押注

最值得押注的创新点：**全局押注不变（I578 干扰护盾管 s_f 池、I582 簇训聚合管 p 侧容量、I584 文法 KG 管基建复用、I587 精度微操作管精度面），本轮增量押注 I589「规范→测试编译器 + 审计」**——三个新点中唯一零重训、1–2 天可落地、直接对冲 WAF 封锁/飞书规则未读/协议细节多带来的归零级尾部风险，且其规范集与审计数据同时反哺 I591（数据侧）与 I588（失败归因）；I590 以零重训时长/韵律旋钮先行、完整韵律化流式动作头在 E18 闸门后进 SCOPE 重训窗口，I591 以 E19-b 双标注与 p 不降红线约束。
<!-- ARTIFACT:END -->
