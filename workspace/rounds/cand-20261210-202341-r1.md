# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL28 参赛创新研究(灵感循环 R28 · 状态机 / 商业模式 / 研究空白)· session v3 · 第 28 轮

**本轮随机灵感词**:状态机、商业模式、研究空白
**上一轮基础**:UB-V3-RL27(灵感词:自监督学习/热管理/在线学习)。事实库 F1–F212、痛点 P-1~P-89、清单 I-1~I-63(51 项活跃、P0 19/P1 30/P2 2、冻结 2)、假设 A1–A85、协议 E0–E87、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics 数据集群)三源互证。本轮复核(2026-12-10):challenges.html 实质不变(32 任务/32,000 episodes/169h/每任务「得分点(满分 100)」;参赛流程本轮渲染为七步「注册→登录→提交模型→申请测试→本地部署→进行测试→计分与排名」,与 R27 所记六步实质相同,属排版差异);任务列表区仍为 JS 占位「Loading...」,静态 HTML 无任何 fetch/接口引用,猜测的 5 个 api/*.json 路径全部返回 567 SPA 回退——任务清单机读仍不可达。**首次核查 runs.html(运行记录页):同样纯「Coming Soon」占位,无任何运行数据行**(F215)→「榜单+运行记录」双空窗。GitHub 最后 commit 仍 2026-08-21 version 2(API 复核,F216);HF `unibot-v1-challenge` 仓 401 维持。**三大新发现**:①挑战数据 collection 解析成功(ID 6a3138a00ea492d60df023c8),内含**恰好 32 个逐任务数据集**(G1_Dex1_HangCup/ArrangePlates/…/PourOutMedicine),且抽查均为 **gated:False 公开可读**(FruitCollection 1951 次下载)——「401=挑战数据不可得」的旧判读降级为「特定仓句柄 401」,任务数据事实可得(F217/F218);②发现「UniFolm」collection 品牌(brainco 9/dex1 110/diversemanip 4,F219);③**数据飞轮实测加速:organ 406 公开数据集,其中 161 个 G1_WBT_SMPL 全身遥操作集(Brainco 141/Dex1 12/Inspire 8),2026-11-25 后 145 个更新,12-10 当天仍以小时级持续上传(至 19:44),全部 ungated、Apache-2.0、LeRobot 格式(36 维状态=根位姿 7+关节 29,手部 12/2 维,头部双目视频)**(F220)。

**本轮新增判断(核心)**:R27 建立「SOL-H 自监督在线记忆×时延经济」;本轮三个灵感词共同指向记忆层之上的**结构层缺失**与资源分配的**经济层缺失**。四个洞察:
1. **状态机的正确落点是「谓词 FSM+寄存器」的运行时结构层,不是硬门控替换 VLA**:三篇文献构成完整证据族——PowerVLA(F221,2026-12-05:progress execution expert+execution state machine,把任务进度作统一信号连接执行监测与离线轨迹重标注/价值策略优化,90% 成功率、+31pp vs 最强基线)、PGX(F222,2026-11-19:谓词 FSM 治理长时程推进——门控相位转换/触发恢复/协调导航与等待,谓词语义在「离线演示分段-在线执行-分阶段评测」三处共享,且**直接在 Unitree G1 上验证**)、ActionGround(F223,2026-09-27:免训练神经符号运行时层包装 frozen VLA,<1ms/步,相位 FSM+相位规则修正,+6pp 成功率/+19.3pp 稳定性/10× jerk 鲁棒,四骨干通用)。共同点:**显式进度/相位结构以近零成本叠加在(冻结)VLA 之上**。映射 UniBot:F218 的 dataset 名坐实计数/多步任务密集(FruitCollection/FruitSorting/StackBowls/PaperCupStacking/ColorArrangement/Organize*/Store*/PickOutBatteries/SpellRobot 等,约 15/32)——它们需要的不只是 R27 的窗口记忆,而是**寄存器(已放几个/已叠几层/已排到哪)+FSM 相位**的结构化状态;且寄存器监督**零标注可达**:演示中「放置事件数=计数真值」从自身动作流自足提取(命题 72)。**弃用**:硬门控 FSM(32 任务×5 泛化轴下谓词门控有级联失败风险→软化:FSM 只产事件/上下文,不否决动作块,低置信回退 I-63)、test-time LLM FSM 合成(延迟+规则双风险,同 F211 弃用逻辑)。
2. **商业模式的正确翻译是「组合经济学」,不是商业化**:52 项活跃清单×有限 GPU·天=投资组合;EV=Δpp×P(gate)/GPU·天,产出「边际 pp/GPU·天」联赛表指导每周实验排序(**方法 1 PEV**,不占清单计数,零 GPU);主办方激励从数据行为反推(F219/F220:飞轮加速、LeRobot 统一格式、生态数据全开放而 challenge 句柄门控)→**格式可移植性+数据对齐是规则预测的最优代理**;R27 的 L0/L1 分级获「分层交付」商业逻辑背书。**弃用**:字面商业化(定价/开源运营/奖金博弈)、买算力堆模型(本地 4090 硬约束)。
3. **研究空白的正确用法是「定向押注」,不是泛泛 novelty**:三个空白本轮核实——①计数/寄存器方向文献近乎空白(F224:arXiv counting+manipulation+cs.RO 零结果);②「记分延迟契约下的 FSM+在线记忆」无人组合(F221–F223 各占一角,无一同时满足可信度条款/单句无任务 id/每 episode reset);③榜单+运行双空窗(F214/F215)+UniFolm/WBT 语料新到无人使用(F219/F220)=一等动量窗口,内部发现即先行者知识。
4. **WBT/UniFolm 语料是 I-63/I-64 的免费放大器**:LeRobot 格式与挑战数据同构(F220),161+114 个数据集的动作流=相位分割器与记忆编码器的自监督预训练语料(E89 迁移实验);域移(家庭全身 vs 桌面)用相位结构共享性对冲,E89 门不过即弃、不拖主线。**弃用**:WBT 全身 loco-manipulation 独立研究线(评分无关,仅作迁移预训练)、BCI 遥操作硬件复现(非参赛可控项)。

统一主题:**RSM-H——Register-State Machine × Research-gap Economics(寄存器状态机 × 研究空白经济学)**。一句话:R27 回答「评测期唯一合法的学习是什么」;R28 回答「记忆里该存什么结构(谓词 FSM 相位+寄存器,零标注自监督)」与「研究资本该怎么分配(EV 组合)」。**关系**:I-64 RSM 升级 I-63(记忆键从原始窗摘要改为(相位,寄存器)状态,检索更任务相关、M_max 更省)、扩展 I-60 事件源(寄存器变化/FSM 违例两类新增,相位转换已在 R26 事件集)、补强 I-56(相位/寄存器 token 进采样上下文)、为 I-59/I-61 提供 PowerVLA 式进度重标注信号;方法 1 PEV 纯管理件零 GPU。主押注**新增 I-64**(P1,E88 双门后可升 P0)。

**重大更新(R28 外部核查,检索日期 2026-12-10,来源见产物区 F213–F225)**:
①榜单 Coming Soon 维持;**runs.html 亦 Coming Soon(首次核查)**——评测活动完全未公开;GitHub/HF 401 不变。
②挑战数据 collection 解析:32 个逐任务数据集且公开可读(gated:False)——任务清单 dataset 级坐实+数据可得性升级(F217/F218)。
③UniFolm 品牌与数据飞轮:161 WBT+110 Dex1+9 Brainco+4 DiverseManip 全 ungated,当天仍在上传(F219/F220)。
④PowerVLA/PGX/ActionGround 三篇构成「进度/FSM 叠加冻结 VLA」证据族,PGX 就在 Unitree G1 上验证(F221–F223)。
⑤计数/寄存器文献空白核实(F224 零结果)。
⑥WBT=LeRobot 格式、36 维状态、头部双目——与挑战数据工具链同构(F220)。
⑦DDG 新闻检索不可达(F225,检索限制);飞书规则册仍 JS 墙(F201 维持),E82 人工精读清单追加「运行时规则层/FSM/寄存器是否属『单一策略』允许范围」。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R27;本轮记 **R28**。

## 0. 本轮方法

1. **增量核实**:官网四页(challenges/leaderboard/**runs 首查**)+GitHub commits API+HF(数据集 401/collection 三源解析/organ 全量 406 个+WBT 161 个计数+LeRobot README 格式+逐任务集 gated 抽查)+arXiv HTTPS API(状态机/进度/计数三组查询 30+ 篇,精读摘要 3 篇)+DDG 新闻(不可达);全部带来源与检索日期(F213–F225)。
2. **四镜头挖掘(IM-4)**:痛点(P-90 计数无寄存器/P-91 预算无定价/P-92 激励误读)×免费资产(自身动作流=寄存器真值/161+114 新语料/演示谓词分位数校准/32 个 dataset 名=任务先验)×接口(reset 语义/句级输入无任务 id/可信度条款 F187/固定 H)×证据(PowerVLA/PGX/ActionGround/F224 空白)。四镜头全过:I-64;只过一两道被弃:硬门控 FSM、test-time LLM FSM 合成、字面商业化、WBT 全身研究线 standalone、BCI 硬件复现。
3. **词汇交叉**:
   - **状态机**:保留「谓词 FSM+寄存器运行时结构层(I-64):shared semantics、soft conditioning、事件源扩展」;弃用「硬门控替换 VLA 决策」「test-time LLM FSM 合成」「形式化方法级安全综合(无时间预算)」。理由:F221–F223 同向;5 类泛化轴下硬门控脆弱。
   - **商业模式**:保留「PEV 组合经济(方法 1)+主办方激励反推(格式对齐/可移植性)+L0/L1 分层交付」;弃用「字面商业化/奖金博弈/买算力」。理由:F219/F220 行为证据;P-91 资源错配风险。
   - **研究空白**:保留「三空白定向押注(寄存器空白/记分延迟组合空白/动量窗口)+WBT 语料迁移(E89)」;弃用「评分无关全身体研究线」「BCI 硬件复现」。理由:F224;F218;F214/F215。
   - **三词共振**:研究空白指明「押哪里」(计数/寄存器,≈15/32 任务),状态机给出「押注形态」(谓词 FSM+寄存器运行时层),商业模式给出「押多大」(EV 排序+可移植性约束)——三者合成 I-64 的立项书与方法 1 的调度器。
4. **深化**:新增 **I-64 RSM(P1,上限增长点,与 E86 资产共享)**;I-63 记忆键升级(窗口→(相位,寄存器)状态);I-60 事件源扩展两类;I-62 CIA 增 C11(寄存器一致性)与 C12(可移植性);I-56 采样上下文增相位/寄存器 token;I-59/I-61 增 PowerVLA 式进度重标注;I-49 报告增组合经济学与空白地图节;方法 1 PEV 立项(不占计数)。活跃 51→**52**(P0 19,P1 31,P2 2;冻结 2 维持)。
5. **修剪**:维持 R26/R27 全部弃用(LLM 规划器/ROS 本体/四足运动控制/恒定 N/纯 sim 端到端/跨 episode 在线更新/骨干再预训/agent 测试时优化/裸 2D 增广/边缘模型重训);新增弃用:**硬门控 FSM、test-time LLM FSM 合成、字面商业化路线、WBT 全身研究线 standalone、BCI 硬件复现**;冻结 I-22/I-27 维持。

## 1. 新增痛点(P-90~P-92,接 R27 的 P-1~P-89)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-90 计数/多步任务缺「寄存器」表征:R27 的标量进度 ̂p 无法表达「已放几个/已叠几层」** | F218 dataset 名坐实计数密集(≈15/32);F224 证明文献空白;SnapAct(F203)/MotionMEM(F204)指「帧间事件缺失」但无人做寄存器 | 一次误数→整局失败:窗口记忆召回「发生过什么」,但不维护「现在累计是多少」;标量 ̂p 在遮挡/相似物体下同样不可判定。需要:①谓词 FSM 相位+寄存器(计数/层高/序号)结构层;②寄存器更新律以自身动作事件为主、验证事件纠错;③FSM/寄存器 token 进 I-56 上下文(soft)。 |
| **P-91 研究预算无定价:52 项活跃×有限 GPU·天,无 EV 排序** | F214/F215 双空窗=外部校准为零;R27 单轮即 1.5 GPU·天;P0 19 项不可能全跑 | 花 1 GPU·天在低 EV 项=沉没成本;没有「边际 pp/GPU·天」联赛表,周计划就是盲分。需要:EV=Δpp×P(gate)/成本全清单排序+每周预测-实测校准+主办方激励对齐乘子。 |
| **P-92 主办方激励误读风险:规则不可机读但数据行为已泄露激励** | F201 规则 JS 墙;F219/F220 飞轮加速+LeRobot 统一格式+生态全开放;F217 句柄门控 | 押注不可移植技术(依赖私有基建/非标准格式)有规则错配风险;反之「LeRobot 兼容+标准 API+单机可部署」是对齐激励的安全属性。需要:可移植性检查进入 I-62 审计与交付清单。 |

## 2. 灵感词交叉(保留/弃用与理由)

- **状态机**:保留 I-64 RSM(谓词 FSM+寄存器;shared semantics;soft conditioning;事件源扩展)。弃用硬门控(级联失败)、test-time LLM FSM(延迟/规则)、形式化综合(预算)。理由:F221–F223;P-90。
- **商业模式**:保留方法 1 PEV(边际 pp/GPU·天联赛表+每周校准)、激励反推(可移植性优先)、L0/L1 分层交付。弃用字面商业化、买算力堆模型。理由:P-91;F219/F220。
- **研究空白**:保留三空白定向押注+WBT 迁移预训练(E89)。弃用评分无关全身体研究、BCI 硬件复现。理由:F224;F218;F214/F215。
- **三词共振**:空白=市场,状态机=产品,商业模式=定价与投入——I-64 同时是三词交点:押注在已核实的文献空白上,以三篇文献背书的形态落地,用 EV 框架定价(E88,0.8 GPU·天)。

## 3. 新增假设(A86–A88,接 R27 的 A1–A85)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A86** | I-64 RSM:计数/多步任务族 held-out 成功率 +≥5pp(叠加于 I-63 之上);寄存器估计误差 <0.1 次/episode(≥90% episode 零误差);运行时开销 <1ms/chunk、p95 CV 不升 | 中高(F221–F223 三篇同向;F223 直接给出 <1ms 实测锚) | E88 | 退「纯相位 token(无寄存器)」→再退「相位仅作 offline 打分特征」→整层关断(回 R27 栈) |
| **A87** | PEV:EV 排序调度使未来 4 周实现 pp/GPU·天较 R27 基线 +≥30%;预测-实测校准误差逐周收缩 | 中(标准背包论证+无外部对照,自证性有限) | E90 | 退回「P0 优先+直觉排序」,PEV 降级为登记工具 |
| **A88** | WBT 迁移:在 WBT/UniFolm 语料上预训练相位分割器+记忆编码器,迁移至 G1_Dex1 回放使相位 F1 +≥3pp(或 recall 质量可测提升) | 中(格式同构 F220;域移待测) | E89 | 弃 WBT 预训练,保留纯 G1_Dex1 路线(E86/E88 不受影响) |

> 继承:A1–A85 按 R27 闸门继续;R28 只叠加 A86–A88。

## 4. 下轮计划(E88–E90 新增,E86–E87 与 E78–E85 继续在飞;全部本地/离线/合成,不占真机)

1. **E88 I-64 RSM 原型(0.8 GPU·天)**:G1_Dex1 32 任务回放(F218 公开数据)上:①谓词分位数校准(grasp/place/transfer/release,阈值=演示分位数非手工);②任务族 FSM 诱导(转移图聚类,每任务族一张);③寄存器事件检测器 v0(纯谓词)/v1(神经蒸馏,噪声鲁棒);④soft token 注入 I-56 采样上下文;⑤消融:仅 FSM/+寄存器/硬 vs soft 门控/I-63-only vs +RSM;⑥计数族(FruitCollection/FruitSorting/StackBowls/PaperCupStacking/ArrangePlates/ColorArrangement)vs 短任务对照;与 E86 记忆键(相位,寄存器)联调(资产共享)。
2. **E89 WBT 迁移预训练(0.8 GPU·天)**:抽 20 个 WBT/UniFolm 集(Dex1/Brainco 混合,LeRobot 加载器与挑战数据共用),预训练共享相位分割器+记忆编码器初始化;迁移至 G1_Dex1 回放评相位 F1/recall;门不过即弃,不拖主线。
3. **E90 PEV 联赛表(0 GPU·天)**:全 52 项按 EV=Δpp×P(gate)/GPU·天 排序;主办方激励乘子(可移植性 ×1.2/中性 ×1.0/不可移植 ×0.8);产出 top-10 执行队列;每周记录预测 vs 实测校准。
4. **E82 扩展**:规则册精读清单追加「运行时规则层/FSM/寄存器(非学习组件)是否属『单一策略』允许范围」;与 R27 清单合并一次读完。
5. **继承**:E86(I-63 AOM 原型,记忆键升级联调)、E87(HIL-T 压测)、E83–E85、E78–E81 继续。
6. **资源**:E88–E90 合计 **1.6 GPU·天**;I-64 全量放大在 E88+E82 双门之后。

## 5. 本轮最大风险

**一句话**:①谓词在 5 类泛化场景(位置/干扰物/背景/未见物品/人为干扰)下漂移→FSM/寄存器系统性出错(P-90 反噬);②寄存器假阳/假阴(放置事件误检)→计数比无记忆更差;③运行时规则层被判出「单一策略」边界(F201 规则不可机读,ActionGround/PGX 先例是外部的);④PEV 的 Δpp 估计自证偏差(E90 校准失真)。**可观测前兆**:E88 计数族增益 ≤2pp 或短任务回归 >1pp;寄存器误差 >0.1/episode;<1ms 开销破约;E89 迁移 F1 负增益。**退路链**:寄存器退「仅视觉验证事件计数」→相位退「仅 offline 特征」→I-64 整层关断(单开关),回 R27 SOL-H 栈原样;PEV 退回 P0 优先直觉排序。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F212 继承 R1–R27;本轮新增 **F213–F225(检索日期 2026-12-10)**:
  - **F213 challenges.html 复核**:https://unibot.unitree.com/challenges.html ——32 任务/32,000 episodes/169h/每任务「得分点(满分 100)」不变;参赛流程渲染为七步(注册→登录→提交模型→申请测试→本地部署→进行测试→计分与排名),与 R27 六步实质相同;dataset 链接为 collection URL(huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset);任务列表区仍 JS「Loading...」,静态 HTML 无 fetch/接口引用,猜测的 api/tasks.json 等 5 路径全部 567 SPA 回退(任务清单机读仍不可达)。
  - **F214 leaderboard.html 纯 Coming Soon 维持**:https://unibot.unitree.com/leaderboard.html ——无任何数据行。
  - **F215 runs.html(运行记录)首查,纯 Coming Soon**:https://unibot.unitree.com/runs.html ——「所有模型在 UniBot-V1 挑战赛任务上的运行记录…点击详情查看完整评测视频」但无任何运行数据行→**榜单+运行记录双空窗,评测活动完全未公开**。
  - **F216 GitHub 提交仓静止维持**:https://api.github.com/repos/unitreerobotics/unibot_submission/commits ——最后 commit 2026-08-21「version 2, support observation-based frame-skipping stacking, image scaling…」(edd0a1c9);pushed_at 2026-08-21。
  - **F217 HF 门控关系修正**:https://huggingface.co/api/datasets/unitreerobotics/unibot-v1-challenge 返回 401 维持;**但 collection 内 32 个逐任务数据集抽查均 gated:False、private:False 且公开可读**(G1_Dex1_FruitCollection 1951 下载/87 文件、G1_Dex1_StackBowls 1649/55、G1_Dex1_SpellRobot 2299/180)→「401=挑战数据不可得」的旧判读降级为「该特定仓句柄 401,逐任务数据事实可得」。
  - **F218 挑战数据 collection 解析成功=全 32 任务 dataset 级坐实**:https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 (「UniBot-V1 Challenge Dataset」,恰好 32 items):HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine。**计数/多步/收纳族 ≈15/32**(FruitCollection/FruitSorting/StackBowls/PaperCupStacking/ArrangePlates/ColorArrangement/OrganizeBookshelf/OrganizePencilCase/OrganizeStationery/OrganizeTools/StoreCups/StoreEarphones/PickOutBatteries/SpellRobot/ToolboxStorage)——I-64 的目标任务层。
  - **F219 UniFolm collection 品牌(新发现)**:unifolm-g1-brainco-dataset(**9** items,G1_Brainco_GraspOreo/Make_Sandwich/PickApple…)、unifolm-g1-dex1-dataset(**110** items,G1_Dex1_Arrange_Flowers/Assemble_Mouse/Assemble_Stool/Assemble_The_Watch_Band…)、unifolm-g1-dex1-diversemanip-dataset(**4** items,DualArm/SingleArm × 128x128/256x256 分辨率变体)——全部 https://huggingface.co/collections/unitreerobotics/ 下公开。
  - **F220 数据飞轮实测加速(本轮最强外部信号)**:https://huggingface.co/api/datasets?author=unitreerobotics ——organ 共 **406** 公开数据集;**161 个 G1_WBT_SMPL** 全身遥操作集(Brainco 141/Dex1 12/Inspire 8);**2026-11-25 后 145 个更新;12-10 当天仍以小时级持续上传(时间戳至 19:44)**;全部 gated:False、Apache-2.0;格式=**LeRobot**(parquet+mp4;README:observation.state.robot_q_current **36 维**=根位姿 7+关节 29;hand_state 12 或 2 维按手型;videos/observation.images.head_stereo_left|right;meta/tasks.parquet)——**与挑战数据同工具链**。样例:https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Dex1_Pick_Up_Bread 。
  - **F221 PowerVLA(进度+执行状态机)**:https://arxiv.org/abs/2612.09076 (2026-12-05):VLA 缺显式任务进度建模;**progress execution expert + execution state machine 监测关键操作步骤**;进度信号作**离线轨迹重标注与价值策略优化的统一信号**;真实轮式/双足人形,90% 平均成功率,**+31pp vs 最强外部基线,+12pp vs 无离线 RL 变体**。
  - **F222 PGX(谓词 FSM+共享语义,G1 实证)**:https://arxiv.org/abs/2611.26596 (2026-11-19):长时程 loco-manipulation 三层分解:①**谓词状态机**治理任务推进——物理谓词门控相位转换/触发恢复/协调导航与等待;②谓词语义在**离线演示分段-在线执行-分阶段评测**三处共享;③VLA 只管激活相位内的技能;④world-coordinate locking 保空间一致;**Unitree G1 真机验证**。
  - **F223 ActionGround(免训练运行时层)**:https://arxiv.org/abs/2609.33256 (2026-09-27):neuro-symbolic **training-free** 运行时层包装 frozen VLA(免重训/微调/权重访问),**<1ms/步**;符号相位 FSM(approach/grasp/transport/place)+相位规则修正+惯性加权 Euler-Lagrange 项;OpenVLA/OFT/Force-VLA/Generalist-VLA 四骨干 LIBERO-Spatial×10:**+6pp 成功率、+19.3pp 稳定性、15% 效率、10× jerk 鲁棒**。
  - **F224 计数/寄存器文献空白核实**:arXiv API abs:"counting"+abs:"manipulation"+cat:cs.RO **零结果**(2026-12-10)——与 SnapAct/MotionMEM(F203/F204)的「帧间事件缺失」分析互证:显式寄存器/计数表征在桌面操作文献中近乎空白。
  - **F225 外部新闻检索限制**:DuckDuckGo HTML 端点在本环境不可达(反爬/封锁),UniBot 赛事新闻无独立信源;官网/GitHub/HF 三源为准。
  - **F183/F193–F212 复核维持**:六步流程/32 任务/32,000/169h/得分点 100(F218 强化)、榜单 Coming Soon(F214)、GitHub 2026-08-21(F216)、HF 401(F217 修正)、usds 资产/参赛方案事实不变;F201 飞书规则册 JS 墙维持。
- **内部事实**:I-64 RSM 的协议(谓词集/分位数校准/FSM 诱导/寄存器更新律/soft token 注入/单开关关断)、C11/C12 检查项、PEV 联赛表格式、E88–E90 协议。均为**内部构造**。**内部初判**:RSM=确定性运行时结构层(权重零更新、<1ms、仅消费官方 obs+策略自身输出),与「单一策略」条款的兼容性承命题 70 的构造性同构逻辑,**最终以 E82 规则册人工精读为唯一裁定**;FSM/寄存器输出仅作上下文与事件(soft),不作动作否决(硬门控弃用)。
- **工作假设更新**:①I-63 记忆键升级为(相位,寄存器)状态;②I-60 事件源净增两类(寄存器变化/FSM 违例;相位转换已在 R26 事件集);③所有新在线组件过 HIL-T 台账(R27 假设维持);④可移植性(LeRobot 兼容/标准 API/单机部署)进入 I-62 审计(C12);⑤周实验排序以 PEV 联赛表为准(方法 1)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R27;本轮记 **R28**。
- **计数**:R27 活跃 51(P0 19/P1 30/P2 2);R28 新增 **I-64 RSM(P1)**;活跃 **52**(P0 19/P1 31/P2 2);冻结 **2**(I-22/I-27);无新增废弃项(本轮记录 5 条新的弃用方向:硬门控 FSM/test-time LLM FSM 合成/字面商业化路线/WBT 全身研究线 standalone/BCI 硬件复现)。
- **主线演进**:R17 最难 5 厘米→R18 CBF→R19 MPC→R20 VAST→R21 韧性→R22 能量经济→R23 接触智能→R24 C3-H 协同×米制三维×适配→R25 TIC-H 分数放大层→R26 EHP-H 事件调度×线束×特权蒸馏→R27 SOL-H 自监督在线记忆×时延经济→R28 **RSM-H 寄存器状态机×研究空白经济学**(结构层)。十二层正交叠加。

## 1. 算法名称

**RSM-H:Register-State Machine × Research-gap Economics(寄存器状态机 × 研究空白经济学)**
- **I-64 RSM(Register-State Machine layer,P1,本轮新增上限增长点)**:谓词 FSM+寄存器运行时结构层——相位分布 φ_t(谓词诱导,分位数校准)+寄存器 r_t(计数/层高/序号,由自身动作事件更新、验证事件纠错);**soft conditioning**(相位/寄存器 token 进 I-56 采样上下文,不否决动作块);寄存器真值从演示动作流的「放置事件数」零标注提取;监督=自身动作流(v0 纯谓词/v1 神经蒸馏);单开关可关断;目标层=计数/多步/收纳任务族(F218 的 ≈15/32)。
- **升级项(不重复计数)**:I-63 AOM 记忆键升级(窗口摘要→(相位,寄存器)状态,检索更任务相关、M_max 更省);I-60 ETS 事件源净增两类(寄存器变化/FSM 违例);I-62 CIA 扩为 C1–C12(+C11 寄存器一致性/+C12 可移植性审计);I-56 TVS 采样上下文增相位/寄存器 token;I-59 DIL/I-61 PTS 增 PowerVLA 式进度重标注(F221);I-49 报告增组合经济学与空白地图节;I-57 RCRL 维持。
- **方法 0 IM-4 四镜头矩阵**(不占计数):本轮镜头词=痛点 P-90/91/92、资产(自身动作流=寄存器真值/161+114 新语料/谓词分位数校准/32 dataset 名=任务先验)、接口(reset 语义/句级输入/可信度条款 F187/固定 H)、证据(PowerVLA/PGX/ActionGround/F224);「硬门控 FSM」「test-time LLM FSM」「字面商业化」「WBT standalone」「BCI 复现」只过一两道,弃用。
- **方法 1 PEV 组合经济矩阵**(不占计数,零 GPU):EV=Δpp×P(gate)/GPU·天 的全清单排序+每周预测-实测校准+主办方激励乘子(可移植性 ×1.2/中性 ×1.0/不可移植 ×0.8);产出 top-10 执行队列(E90)。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63+I-64(L0 系,E86/E88 出数后视质量升级);L1 快权重与 FSM 硬门控均冻结(E82 规则册人工精读为唯一放行口)。

## 2. 核心思想(十二句)

1. **记忆之上缺一层结构**:R27 的窗口记忆召回「发生过什么」,但计数/多步任务要答「现在累计是多少」——一次误数即整局失败;标量进度 ̂p 在遮挡/相似物体下不可判定,寄存器(计数/层高/序号)+FSM 相位才是充分统计量。
2. **寄存器监督零标注可达**:演示中「放置事件数=计数真值」——自身动作流就是标签源,无需任何人工/视觉标注(F224 证明这条路文献里没人走,是空白而非拥挤赛道)。
3. **三篇文献构成完整证据族**:PowerVLA(进度=统一训练信号,+31pp)、PGX(谓词 FSM+共享语义,G1 真机)、ActionGround(免训练运行时层,<1ms,+6pp/+19.3pp 稳定性)——共同形态是「显式进度/相位结构近零成本叠加在(冻结)VLA 上」,恰好全部落在我们的合规区(L0,权重零更新)。
4. **PGX 的门控要软化**:PGX 用谓词硬门控相位转换,在单任务长时程上有效;但 UniBot 是 32 任务×5 泛化轴,谓词漂移下硬门控=级联失败——我们只让 FSM 产事件与上下文(soft conditioning),低置信回退 I-63 窗口记忆。
5. **寄存器更新律以自身动作为主、视觉验证为辅**:机器人自己执行过的放置动作是近零误的计数源;误差只来自放置失败/物体滑落——用事件触发的验证帧纠错,验证预算由 I-60 调度(算力花在刀刃上,R26/R27 同哲学)。
6. **记忆键升级是免费的复利**:I-63 的记忆条目从「窗摘要」改为「(相位,寄存器)键+内容」,检索按任务状态命中而非时间邻域;M_max 不变而信息密度上升,E86 资产直接复用。
7. **数据飞轮是本轮最强外部信号**:406 个公开数据集、161 个 WBT 集、当天仍在小时级上传、全 ungated、LeRobot 格式与挑战数据同构(F219/F220)——主办方在造「数据-模型-评测」闭环;我们对齐格式的成本≈0,收益是规则预测的最优代理(P-92)。
8. **挑战数据其实可得**:401 只是特定仓句柄;collection 的 32 个逐任务数据集公开可读(F217/F218)——G1_Dex1 回放语料从「17 任务」叙事修正为「32 任务全量」,I-63/I-64 训练面直接扩大。
9. **商业模式=组合经济学**:52 项×有限 GPU·天,没有 EV 排序的周计划就是盲分;方法 1 PEV 把「边际 pp/GPU·天」变成联赛表,每周校准预测-实测(A87)——这是「商业模式」对参赛者的唯一正确翻译。
10. **研究空白要定向兑现**:计数/寄存器空白(F224)+记分延迟契约下的 FSM+记忆组合空白(F221–F223 各占一角)+榜单/运行双空窗(F214/F215)=三个已核实的空白;押注逻辑是「空白×证据族×近零成本」三者交集,不是泛泛 novelty。
11. **WBT 语料只做迁移不做主线**:相位结构(approach-grasp-transfer-place)跨域共享,161+114 个数据集是相位分割器/记忆编码器的免费预训练语料(E89);域移门不过即弃——全身体 loco-manipulation 本身不是评分对象。
12. **十二层叠加不变**:RSM-H 挂在 R27 SOL-H 之上;I-64 只增「结构化状态感知」,不改 I-56 打分函数/SHD 词典序/BCP 投影/残差封装;所有新增可单独关断(I-64 关=回 R27 栈;PEV 关=回 P0 优先直觉排序)。

## 3. 形式化定义

### 定义 21(I-64:寄存器-状态机层 RSM)

**状态空间**:`S_t = (φ_t, r_t)`——φ_t ∈ Δ(Φ) 相位分布,Φ={approach, grasp, transfer, place, release, recover};r_t ∈ N^k 寄存器向量(每任务族 k≤3:计数值 n、层高 h、序号 idx)。

**谓词集(共享语义,F222 配方)**:`p_grasp = ‖Δq_hand‖<θ_c ∧ 接触代理持续 W_c`;`p_place = ‖v_ee‖<θ_v ∧ 高度下降事件 ∧ 开指事件`;`p_transfer = ‖Δx_root‖>θ_d ∨ ‖Δx_ee‖>θ_t`;`p_release = 开指持续 W_r ∧ 载荷卸载代理`。**阈值全部取演示分位数(如 10%/90%)非手工**(G1_Dex1 32 任务回放,F218 公开数据校准)。

**FSM 诱导**:对每任务族,在演示相位序列上聚类转移图(最频转移边保留,置信=边频率);运行时维护 φ_t 的滑窗分布,**低置信(分布熵>θ_φ)即回退 I-63 窗口记忆、不发 token**。

**寄存器更新律(零标注)**:`r_t = r_{t−1} + Δr(自身动作事件) − c_ver·1[验证失败]`;其中放置事件 `d_place = 1[p_place ∧ 前窗内 p_grasp 过]` 使对应寄存器 +1;**c_ver 纠错**由 I-60 事件触发的验证帧(1 帧/放置,预算受调度)回写。演示侧监督自足:真值 n=演示动作流的 place 事件数。

**训练配方**:v0=纯谓词(零训练,先跑通);v1=把谓词标签蒸馏进轻量事件检测器(<5M,抗观测噪声,泛化轴压测用);WBT 预训练初始化(E89,A88 门)。

**在线注入(soft conditioning)**:`ctx_rsm = [phase_token(φ_t), reg_token(r_t)]` 拼接进 I-56 采样上下文(与语言/coord/mem token 并列);**不否决动作块**;FSM 违例(φ 分布卡死>W_viol 或寄存器回退异常)只产生事件进 I-60(触发恢复/保守填充/候选加压),不直接改写输出。

**事件类扩展(I-60)**:新增 `reg_change`(寄存器变化→触发验证/记忆写入/候选重采样)与 `fsm_violation`(违例→触发恢复相位/保守填充 v_min 约束加强);相位转换已在 R26 事件集。

**合规与成本**:L0 纯运行时层,权重零更新;全部输入=官方 obs+策略自身输出(命题 70 同构逻辑);开销<1ms/chunk(F223 实测锚);单开关关断(关=回 R27 栈)。

### 定义 19-R28 扩展(I-62 CIA 新检查项)

- **C11 寄存器一致性**:计数值单调不减,除非有验证失败回写;层高变化必须伴随 place 事件;FSM 违例连续窗口 ≤W_viol;寄存器 token 与动作流统计一致性抽检;
- **C12 可移植性审计**:LeRobot 格式兼容、标准 API(obs→action)无私有扩展、单机(4090)可部署、无外部服务依赖(对照 F219/F220 的主办方格式信号与 P-92)。

**性质**:C11=必要条件(反例=寄存器自相矛盾直接毁计数任务);C12=规则错配保险(P-92);并入 E85 回归。

## 4. 算法步骤

### 离线阶段(增量,接 R27 D14–D15)

```
D16 RSM 诱导与校准(0.5 GPU·天,E88):谓词分位数校准→任务族 FSM 诱导(转移图聚类)
    →寄存器事件检测器 v0(纯谓词)/v1(神经蒸馏)→soft token 接口→与 E86 记忆键联调
D17 WBT 迁移预训练(0.8 GPU·天,E89):抽 20 个 WBT/UniFolm 集(LeRobot 加载器与挑战数据共用)
    →共享相位分割器+记忆编码器初始化→迁移至 G1_Dex1 回放评 F1/recall(A88 门)
```

### 在线阶段(每 chunk;接 R27 t27_step,升级为 t28_step——只在两处增行)

```
def t28_step(obs, srv):
    ... (S3D/BCP/CDS:R27 全部原样) ...

    # ---- I-64-新1:谓词评估+寄存器更新(确定性,<1ms)----
    preds = rsm.predicates(obs, srv.prev_chunk)           # 分位数阈值
    srv.phi, srv.reg = rsm.update(srv.phi, srv.reg, preds, srv.prev_chunk)
    if rsm.low_conf(srv.phi): mode = FALLBACK_MEM          # 回退 I-63,不发 token

    # ---- I-60:事件调度(事件源扩两类)----
    events = ets.events(ev, s3d_cache, srv.prev_scores,
                        reg_delta=srv.reg - srv.reg_prev, fsm_viol=rsm.violation(srv.phi))
    N = ets.schedule(events, srv.phi, transfer_prob)

    # ---- I-63:事件触发记忆写入(键升级为(相位,寄存器))----
    if aom.write_due(events): srv.mem = aom.fold(srv.mem, obs, srv.prev_chunk,
                                                 key=(srv.phi, srv.reg), srv.T)

    # ---- I-64-新2:soft token 注入(仅高置信相位)----
    ctx = [language, coord_token(...), rsm.tokens(srv.phi, srv.reg) if mode != FALLBACK_MEM else ∅]
    if long_horizon or conf_prev < θ_conf: ctx += [aom.read(srv.mem, obs)]

    cands = cot.sample_n(obs, ctx, N=N)
    S = [lik(c) + β·llr(c) + γ·Q̂(c) for c in cands]
    chunk = cands[argmax(S)]; conf = top2_gap(S)
    ... (BCP 投影/I-58 填充(v_min)/SHD/E3H/R-Grid 全部原样) ...
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.phi=∅, srv.reg=0(reset 清零);RSM 开关单点(默认开,P1);
# HIL-T 台账(R27 E87)增列:rsm_pred_ms, reg_events, fsm_viol_count
# L1 快权重与硬门控路径:条件编译,默认关(E82 规则册人工精读为唯一放行口)
```

**叠加次序**:`S3D→BCP 相位/角色→I-64 谓词/寄存器(确定性)→I-60 事件调度(事件源+2)→I-63 事件触发记忆写入(键=(相位,寄存器))→I-56 N 候选(上下文=语言+coord+RSM token+mem)→BCP 投影→I-58 保守填充(v_min)→CDS/SHD→EFE→下游控制链→R-Grid 端口(生命周期看门狗+恒定延迟+HIL-T 采样)`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| RSM 谓词评估 | O(\|P\|×d),\|P\|≈6,<0.3ms | 确定性,无神经网络前向(v0);v1 检测器 <5M 仍 <0.5ms |
| 寄存器更新 | O(1) | 整数运算+验证回写 |
| 相位/寄存器 token | +4–8 token | 进已有 transformer 上下文,chunk 生成 +≤2% |
| FSM 违例检测 | 摊销 O(1) | 滑窗计数 |
| 记忆键升级 | 无额外成本 | E86 资产复用,键编码替换 |
| WBT 预训练 | 一次性 0.8 GPU·天(E89) | 20 集×LeRobot 流;失败即弃 |
| PEV 联赛表 | 0 GPU·天 | 纯登记与校准 |
| 总延迟增量预算 | RSM <1ms + token ≤2%(A86 闸门) | HIL-T 台账验证 p95 CV 不升 |

**实时性证书**:RSM 全确定性运算,无新增学习前向进关键路径;soft token 与语言/coord token 同通道;关断单点。

## 6. 正确性论证(命题+论证+实测门)

- **命题 72(寄存器自监督可达性)**:若每次成功放置恰好产生一个 place 事件且验证纠错覆盖全部失败放置,则 I(E_place; n) = H(n)(自身动作事件与计数真值互信息达到熵上界);寄存器估计误差上界=place 事件假阳/假阴率,可由验证事件构造性压低(每次 place 后 1 帧验证,预算由 I-60 调度)。**可证伪形式**:E88 中寄存器误差 >0.1/episode 或计数族增益 <5pp → 命题在本栈不成立。**实测门 E88。**
- **命题 73(soft-conditioning 无级联失败)**:FSM/寄存器仅作为上下文 token 进入采样分布,任何错误状态最多降低候选质量,不否决动作块;低置信即回退 I-63 窗口记忆;单点故障不传播(与 I-52 SHD 词典序回退同哲学)。对照:PGX(F222)的硬门控在单任务成立,但 5 泛化轴下谓词漂移风险由 soft 化消解。**实测门:E88 短任务回归 ≤1pp + 泛化轴子集压测。**
- **命题 74(PEV 背包次优界)**:若各项 Δpp 估计误差有界且近似独立,EV/cost 贪心相对最优组合的损失受估计误差与背包结构控制(标准背包论证);每周预测-实测校准使误差逐周收缩。**可证伪形式**:4 周实现 pp/GPU·天提升 <+30%(A87)→ PEV 降级为登记工具。**实测门 E90。**
- **命题 69/70/71(R27,继承)**:I-63 记忆键升级后,命题 69 的互信息论证加强((相位,寄存器)是动作链的充分统计量压缩,recall 目标更聚焦);命题 70(L0 合规)与命题 71(防冻结)不变。

## 7. 实验设计(E88–E90 新增;E86–E87 与 E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E88 | **I-64 RSM 原型(0.8 GPU·天)** | G1_Dex1 32 任务回放(F218 公开):谓词分位数校准→任务族 FSM 诱导→寄存器检测器 v0/v1→soft token 进 I-56→与 E86 记忆键联调;消融:仅 FSM/+寄存器/硬 vs soft/I-63-only vs +RSM;计数族(FruitCollection/FruitSorting/StackBowls/PaperCupStacking/ArrangePlates/ColorArrangement)vs 短任务对照;泛化轴子集(干扰物/未见物品)压测 | 计数族 held-out +≥5pp(叠加于 I-63 之上,A86);寄存器误差 <0.1/episode;短任务回归 ≤1pp;<1ms/chunk 且 p95 CV 不升;失败→纯相位 token→offline 特征→关断 |
| E89 | **WBT 迁移预训练(0.8 GPU·天)** | 抽 20 个 WBT/UniFolm 集(Dex1/Brainco 混合);LeRobot 加载器与挑战数据共用;预训练共享相位分割器+记忆编码器初始化;迁移至 G1_Dex1 回放评相位 F1/recall 质量 | 相位 F1 +≥3pp 或 recall 可测提升(A88);不过即弃,保留纯 G1_Dex1 路线 |
| E90 | **PEV 联赛表(0 GPU·天)** | 全 52 项按 EV=Δpp×P(gate)/GPU·天 排序;激励乘子(可移植 ×1.2/中性 ×1.0/不可移植 ×0.8);top-10 执行队列;每周预测-实测校准记录 | 4 周实现 pp/GPU·天 +≥30%(A87);校准误差收缩;不过→降级为登记工具 |
| E82 扩展 | 规则册人工精读(追加) | 追加条款:运行时规则层/FSM/寄存器(非学习组件)是否属「单一策略」允许范围;与 R27 清单(权重更新边界/测试时训练/上下文记忆/reset 语义)合并一次读完 | 输出 FSM/寄存器层开/关判定;任何禁止表述→I-64 退 offline 特征 |

> E88–E90 合计 **1.6 GPU·天**;与 R27 在飞实验(E86 AOM/E87 HIL-T)共享基建;I-64 全量放大在 E88+E82 双门之后。

## 8. 风险登记簿 v28(增量,继承 R27)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-RSM-1 谓词漂移(5 泛化轴)** | FSM/寄存器系统性出错,soft token 污染上下文 | 分位数阈值带余量;低置信回退 I-63(不发 token);soft-only(不门控);E88 泛化轴子集压测;v1 蒸馏抗噪 |
| **R-RSM-2 寄存器假阳/假阴** | 计数比无记忆更差(P-90 反噬) | 验证事件纠错(I-60 预算);C11 一致性审计;退路=纯相位 token(无寄存器) |
| **R-RSM-3 规则边界** | 运行时规则层被判出「单一策略」范围 | ActionGround/PGX 外部先例(F223/F222);E82 人工精读唯一裁定;RSM 层单开关可关断 |
| **R-RSM-4 WBT 域移** | E89 迁移负增益浪费 0.8 GPU·天 | 相位结构共享性假设前置;门不过即弃;主线不受影响 |
| **R-PEV-1 EV 估计自证偏差** | 联赛表失真,错配资源 | 每周预测-实测校准;退回 P0 优先直觉排序 |
| **R-AOM-1~4/R-ETS/R-PTS/R-CIA/R25(R26/R27 继承)** | 继承不变 | 继承不变;I-64 与 I-63 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-63**:R1–R27 明细继承;**I-64 本轮新增**;I-63/I-62/I-60/I-59/I-57/I-56/I-52/I-49 为升级/接线不重复计数。
- **计数**:活跃 **52**(P0 19 / P1 31 / P2 2);冻结 **2**(I-22/I-27);无新增废弃项(本轮记录 5 条新的弃用方向:硬门控 FSM、test-time LLM FSM 合成、字面商业化路线、WBT 全身研究线 standalone、BCI 硬件复现)。
- **已知项当前状态**(一行):I-64 RSM=谓词分位数校准+FSM 诱导+寄存器零标注更新律+soft token+两类新事件+单开关;I-63 AOM=记忆键升级为(相位,寄存器)+recall 自监督+事件触发写入+L0/L1 分级;I-62 CIA=十二项审计(+C11 寄存器一致性/C12 可移植性);I-60 ETS=事件源+2(寄存器变化/FSM 违例)+KIWI 旁证+能耗/温度第三收益;I-59/I-61 增 PowerVLA 式进度重标注;I-56 TVS 上下文=语言+coord+RSM token+mem;I-49 报告增组合经济学与空白地图节;方法 1 PEV=EV 联赛表(E90);其余维持 R27 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-64 RSM 寄存器-状态机层(P1,本轮新增上限增长点)**
- **动机**:P-90(计数/多步任务被「无寄存器」结构封顶,F218 坐实 ≈15/32 任务属计数/多步/收纳族;F224 证明文献空白);P-91(方法 1 PEV 的定价对象);P-92(可移植性审计 C12 的动因);三篇文献证据族(F221–F223)给出成熟形态与 <1ms 成本锚。
- **差异**:相对 PowerVLA(F221:进度信号进训练,需重训),RSM 是 L0 运行时层+soft conditioning(权重零更新,合规区);相对 PGX(F222:硬门控),RSM 软化门控为事件+上下文(5 泛化轴鲁棒);相对 ActionGround(F223:通用相位规则修正),RSM 增加**寄存器(计数/层高)与零标注监督**(F224 空白)、与 I-63 记忆键/I-60 事件源的栈内集成、以及「演示分位数校准」的自动化阈值(非手工规则);相对 R27 栈,这是把「窗口记忆」升维成「结构化状态记忆」的免费复利。
- **可行性**:v0 纯谓词零训练(先跑通);v1 蒸馏 <5M;谓词校准/FSM 诱导/寄存器检测全部用 F218 公开的 G1_Dex1 32 任务回放;与 E86 记忆键资产共享;服务端 episode 状态槽位 R-Grid 已支持。
- **资源**:E88 0.8 GPU·天+E89 0.8 GPU·天(可选)+E90 0 GPU·天;无新数据需求;规则册人工阅读追加一条(0 GPU)。
- **步骤**:D16 谓词校准/FSM 诱导/检测器 v0→soft token 接口→E88 消融与双门(计数族 +≥5pp、<1ms)→E82 规则裁定→v1 蒸馏与泛化轴压测→全量放大(双门后);并行 E89 WBT 预训练(A88 门)。
- **风险**:R-RSM-1/2/3/4;退路链:纯相位 token(无寄存器)→offline 打分特征→整层关断(单开关,回 R27 栈)。

**方法 1:PEV 组合经济矩阵(不占清单计数)**:EV=Δpp×P(gate)/GPU·天;激励乘子;每周校准;E90 立项。动机=P-91;差异=把「商业模式」翻译为实验组合的定价与调度;风险=R-PEV-1(自证偏差,校准对冲)。

### 9.3 升级/修剪(不占新项)

- **I-63 AOM**:记忆键从窗摘要升级为(相位,寄存器)状态;E86 联调;不重复计数。
- **I-60 ETS**:事件源净增两类(reg_change/fsm_violation);验证帧预算调度对象;不重复计数。
- **I-62 CIA**:C1–C10(R27)+C11(寄存器一致性)/C12(可移植性);并入 E85 回归;不重复计数。
- **I-56 TVS**:cot.sample_n 上下文增 rsm.tokens(soft,低置信不发);不重复计数。
- **I-59 DIL/I-61 PTS**:增 PowerVLA(F221)式进度重标注/加权(进度=离线重标注统一信号);不重复计数。
- **I-57 RCRL**:维持 R27(SPARE 锚定旁证);不重复计数。
- **I-49(报告)/I-44(R-Grid)**:报告增「组合经济学+研究空白地图」节;R-Grid episode 状态扩 phi/reg 槽位+HIL-T 台账增列;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用方向**:硬门控 FSM、test-time LLM FSM 合成、字面商业化路线(定价/开源运营/奖金博弈)、WBT 全身研究线 standalone、BCI 硬件复现;**维持弃用**:LLM 规划器、ROS 2 本体、四足运动控制、恒定 N、纯 sim 端到端 RL、跨 episode 在线更新、评测期 agent 式测试时优化、骨干级自监督再预训、裸 2D 数据增广、边缘模型全套重训、评测期规划器调用。

## 10. 本轮结论

**一句话押注**:R27 SOL-H 全保留、R28 叠加结构层 RSM-H,本轮**主押注维持 I-60 ETS**(事件调度根系不动),新增 **I-64 RSM 寄存器-状态机层(P1)——「评测期唯一合法学习」(R27 的 episode 内自监督记忆)的正确内容是结构化任务状态:谓词 FSM 相位+寄存器(计数/层高/序号),监督零标注(演示动作流的放置事件数=计数真值,F224 证明此路无人走过),形态有三篇 2026 文献背书(PowerVLA 进度=统一信号 +31pp / PGX 谓词 FSM 在 Unitree G1 实证 / ActionGround 免训练运行时层 <1ms +6pp),合规落在 L0 区(权重零更新、soft conditioning 不门控、单开关关断),目标层=dataset 级坐实的计数/多步/收纳任务族(≈15/32,F218);同时以方法 1 PEV 组合经济矩阵回应「商业模式」灵感词(EV=Δpp×P(gate)/GPU·天 联赛表+每周校准),以 F219/F220 数据飞轮(161 个 WBT 集当天仍在小时级上传、全 ungated、LeRobot 同构)反推主办方激励并驱动 E89 免费语料迁移实验——「记住已做过什么」(R27)之上再答「现在累计到哪一步、该把下一块 GPU·天押给谁」(R28)。
<!-- ARTIFACT:END -->