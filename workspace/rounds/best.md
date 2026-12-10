# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL31 参赛创新研究(灵感循环 R31 · 全身控制 / 意图理解 / 最优控制)· session v3 · 第 31 轮

**本轮随机灵感词**:全身控制、意图理解、最优控制
**上一轮基础**:UB-V3-RL30(灵感词:成功率/视觉问答/惯性测量单元,产出 VER-H 验证×估计×重试超层)。事实库 F1–F253、痛点 P-1~P-98、清单 I-1~I-67(活跃 55:P0 19/P1 34/P2 2,冻结 2)、假设 A1–A94、协议 E0–E98、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics 数据集群)三源互证。本轮复核(2026-12-10)七条:①官网直连仍 HTTP 567 反爬,经 r.jina.ai 代理可读,首页/榜单 8 条 teaser 与 R30 逐位一致(MolmoAct2 29.7/39.0 … GR00T 20.5/28.1);②`leaderboard_data.json` 重解析:仍 `gen_leaderboard.py` 合成,step/success 比值恒定不变;**新增第 5、6 项合成证据:逐任务难度带极窄(8 模型平均最难 PlugInEthernet 17.7%/最易 Stack Cups 30.3%,带宽仅 12.6pp;各模型逐任务 std 仅 3.97–6.91pp)且任务难度与时长零相关(逐任务 corr 均值 −0.011)**——真实评测中插入/工具类任务应显著更难更慢;③**runs.html 从 Coming Soon 变为 256/256 行运行记录,但页面前端就是 `fetch("leaderboard_data.json")`——同一合成源换皮渲染,不构成独立数据**(F255);④**HF 首现官方 collection「UniBot-V1 Challenge Dataset」=32 个 G1_Dex1_* 任务数据集**;challenges.html 给出全部 32 任务中英指令+演示视频,规模 **32000 episodes/169 小时**(F254);⑤英文参赛手册(飞书 ZNHIdaGx)逐字核:单模型全 32 任务/架构不限(World Models、VLAs 均可)/自部署远程 API/每任务 10 次=5 泛化×2/按总平均成功率→步骤分→早提交排序,与中文手册一致;任务描述 wiki 为表格且需登录(未取到);⑥**README 动作目录重读出硬契约:全身合法执行通道唯一=`action.pivot[7]`(原文 "Lower-body / pivot target"),joint 与 ee 互斥**;obs 侧 `lower_body[15]` 仍可用(R30 VIM 的 s2 信号合法)(F258);⑦HF 全量 408 数据集(WBT 222/G1_Dex1 149,较 R30 +1)。

**本轮新增判断(核心)**:R30 建立「VER-H 验证×估计×重试」;本轮三个灵感词拼出**动作的完整因果链——意图(为什么动)→身体(用什么动)→轨迹(怎么动)=WIO-H**,四个洞察:

1. **全身控制的合法落点只剩一块,而且没人占:pivot[7] 工作域扩展**。README 动作目录是硬契约:夹爪[1]×2+pivot[7] 为 shared,臂为 joint/ee 互斥单选(F258)——没有腿部动作、没有 base_command、没有力矩通道。2026-12 的 WBC 爆发族(HumanoidDojo 2612.11989、Motion2Force 2612.12764、MuscleMan 2612.10181 等 8 篇)全部是动力学级全身控制,需要移动/力传感/1kHz 回路,在 UniBot 全部非法(F259);但「桌面够不着/抓角差」正是逐任务剖面里插入/工具类任务垫底的可能原因之一。把 R29 SPG 从启发式升级为**可达性驱动的小型 QP**:腕目标不可达或可达裕度低时,在 pivot[7] 上解 min‖Δq‖²+λ·reach_error s.t. 稳定性代理、姿态连续——每次相位边界触发,毫秒级,头部 8 家庭无一做。
2. **意图理解的正确落点是「任务意图接地」,不是读心**。HINT(2609.02653)点名核心病理:「视觉相关性支配语义意图,动作跟随视觉捷径而非人类目标」(F260)——这正是干扰物/背景/未见物品三轴的失败机理。官方语言指令+首帧在 `policy_reset` 窗口(独立请求类型,无动作延迟压力)由零训练 ≤3B VLM 接地为目标规格 G={目标锚、区域锚、子目标序、成功谓词、干扰物集}:**G 实例化 R30 VVS 的问题库**(问题里出现真实目标而非泛化描述,直接修 R-VVS-1 域偏移),喂 I-56 目标一致性打分,给 RSM 相位谓词提供锚。未见物品轴的语言描述是唯一通道——接地器是解锁该轴的钥匙。而 GUIDER 2.0(2611.39597)式的「人类干扰意图预判」是真增量但无 UniBot 干扰数据,压 P2 验证后再放行。
3. **最优控制不许落在高频 MPC,要落在三个推理时位置**。Dubot(2611.30177)证明 VLA+MPC 混合是活跃方向,但其高频 MPC 需要 1kHz 回路与共址调度,UniBot 的远程 chunk API 不支持(F261)。合法三落点:①**chunk 投影 QP**(把采样 chunk 投影到关节限位∩速度限位∩EE 路径一致性的可行性流形,BCP 形式化+CIA C17 检查);②**算力即控制输入**(CAC 把 N/chunk 长度当控制量,干扰预判窗口内重分配,低不确定度相位早退);③**评测过程本身的最优停时**(SRS 扩展:规则 tie-break 奖励早提交,「期望增益<提交成本即停」是停时问题,早提交在同分下有正 EV,F256)。
4. **三词共振 = WIO-H(意图→身体→轨迹动作层级)**:TIG 设定 what/why(目标规格+干扰预判),PWA 扩展 where(pivot 工作域),OPT 决定 how(投影+预算+停时)。全部推理时、单模型、L0、可单开关;与 R30 VER-H(VVS 实例化/ρ_eff)、R29 POS-H(SPG 升级)接线而不替换。主押注维持 I-60 ETS;新增 **I-68 TIG(P1)**、**I-69 PWA(P1)**、**I-70 HIP(P2)**。

**重大更新(R31 外部核查,检索日期 2026-12-10,来源见产物区 F254–F262)**:
①官网直连 567/代理可读;teaser 与 leaderboard_data.json 与 R30 零变化(F254/F255)。
②**runs.html 256/256 行已上线,前端 fetch("leaderboard_data.json")——同源换皮,无新独立数据**(F255)。
③**HF collection unibot-v1-challenge-dataset(32 个 G1_Dex1_*)首现;challenges.html 全任务清单:挂杯子/水果收集/装娃娃/水果分类/拔网线/颜色排列/摆放相框/整理书架/工具箱收纳/插插头/挑出电池/开锁/整理试管/倒出药品/整理工具/叠毛巾/整理文具/收拾书包/拉拉链/纸杯堆叠/餐盘排列/字母拼写/球拍收纳/传送带分拣/整理纸杯/插网线/碗具堆叠/装耳机/装手机/移除固定便签/整理文具袋/针管转移液体;32000 episodes/169 小时**(F254)。
④逐任务难度剖面+两项新合成证据(F257)。
⑤英文手册逐字复核+任务 wiki 需登录(F256)。
⑥**动作目录硬契约:全身执行通道唯一=pivot[7];joint/ee 互斥;obs 无 IMU 维持**(F258)。
⑦WBC 证据族 8 篇(2026-12)全部动力学级不可用;意图证据族(HINT/GUIDER 2.0/HumanCOIN/SocialCoAct)全部 HRI 导向,任务意图接地无占据;VLA-MPC 混合(Dubot)方向背书+通道不匹配(F259–F261)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R30;本轮记 **R31**。

## 0. 本轮方法

1. **增量核实**:官网四页+`leaderboard_data.json` 全量重解析(新增逐任务剖面)+runs 页源码取证(fetch 链)+英文手册+任务 wiki(登录墙)+GitHub API/README 动作目录+HF(collection 存在性/全量计数/HangCup info.json)+arXiv(WBC×8、意图×6、VLA-MPC×5,摘要精读 6 篇);全部带来源与检索日期(F254–F262)。
2. **四镜头挖掘(IM-4)**:痛点(P-99 指令无接地→视觉捷径/P-100 pivot 工作域休眠/P-101 干扰零预判窗口)×免费资产(官方 32 条指令+首帧+policy_reset 窗口=TIG 全部原料;pivot[7]+demo 姿势分布+G1 公开 URDF=PWA 原料;高位相机+公开自我中心手部数据=HIP 原料;早提交 tie-break=停时奖励)×接口(reset() 每 episode 一次、reset 窗口无动作延迟压力;pivot[7] 在 shared 通道;全部组件自部署服务器内)×证据(HINT 视觉捷径→接地动机;HumanoidDojo 全身协调→方向背书;Dubot VLA-MPC→混合方向;逐任务剖面→失败集中区)。四镜头全过:I-68 TIG、I-69 PWA;HIP 只过三道(无真实干扰数据)压 P2:I-70;只过一两道被弃:WBC RL、力矩级 MPC、意图换头、读心建模。
3. **词汇交叉**:
   - **全身控制**:保留 I-69 PWA(pivot[7] 可达性 QP,相位边界+事件触发,关断=R29);弃用「端到端 WBC/loco-manip RL(数据+算力+规则三重不匹配)」「力矩级全身 MPC/1kHz 回路(API 不支持)」「外置传感(F253 维持)」「学习式全身平衡(R29 弃用维持)」。
   - **意图理解**:保留 I-68 TIG(任务意图接地:reset 窗口零训练 ≤3B VLM→目标规格→VVS 实例化/I-56 打分/RSM 谓词);保留 I-70 HIP(P2,置信门控预判);弃用「意图理解替换动作头/重训意图编码器(单模型条款+预算)」「心理理论式人类建模(无数据)」「每帧接地/>3B 接地模型(延迟)」「HumanCOIN 式意图数据集自训(域不合)」。
   - **最优控制**:保留方法 3 OPT 三落点(chunk 投影 QP/算力即控制/提交停时);弃用「高频 MPC 底层(Dubot 通道不匹配)」「每 chunk iLQR/轨迹级重规划(延迟+与策略冲突)」「RL 重训即最优控制(预算)」。
   - **三词共振**:意图=目标(为什么动),全身=可行集(用什么动),最优=选择(怎么动);三段因果链全部推理时、单模型、L0、可单开关 → WIO-H = I-68 + I-69 + I-70 + 方法 3;主押注仍 I-60 ETS,新品 P1×2+P2×1。
4. **深化**:新增 **I-68 TIG(P1)**、**I-69 PWA(P1)**、**I-70 HIP(P2)**;方法件 **OPT**(不占计数);I-66 VVS 问题库升级为「目标规格实例化」(修 R-VVS-1);I-65 SPG 输入升级(可达性裕度,与 PWA 串联);I-56 打分加目标一致性项;I-60 ETS 事件源+2(`reach_fail`/`intrusion_predicted`);I-62 CIA 增 C17(投影可行性)/C18(接地健全性);I-63 AOM 存目标规格与接地置信(episode 内);I-64 RSM 相位谓词接地化;I-49 报告增「意图-身体-轨迹矩阵」。活跃 55→**58**(P0 19/P1 36/P2 3;冻结 2 维持)。
5. **修剪**:维持 R26–R30 全部弃用;新增弃用 8 条:**端到端 WBC/loco-manip RL、力矩级全身 MPC/1kHz 回路、意图替换动作头/重训意图编码器、心理理论式人类建模、每 chunk 全身 IK 重解/iLQR 重规划、每帧接地/>3B 接地模型、HIP 重量级人体姿态估计、HumanCOIN 式意图数据自训**;冻结 I-22/I-27 维持。

## 1. 榜单复核(R31:teaser 零变化,难度剖面成为新证据)

8 条 teaser 与 R30 逐位一致(MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM0 23.5/31.7、π0.5 22.8/30.6、GigaBrain 22.6/29.5、GR00T 20.5/28.1);合成性证据增至六项:①遮罩+HTML 注释+占位视频(F227);②step/success 比值每模型恒定(F228/F245);③跨模型逐任务相关 0.098(F228);④平均时长 44.02–45.19s、sd 0.56s(F245);⑤**新增:逐任务难度带 17.7–30.3%(8 模型平均),带宽 12.6pp,各模型逐任务 std 3.97–6.91pp——真实基准的插入/工具/长程任务(PlugInEthernet、Unlock、PourOutMedicine)应显著难于堆叠/收纳类,带宽通常 >40pp**(F257);⑥**新增:逐任务 corr(成功率,时长) 均值 −0.011——难任务应更耗时,零相关不可能**(F257)。runs.html 上线 256/256 行是页面状态变化,数据源仍 leaderboard_data.json(F255)。五大瓶颈(通才协议腰斩/全身缺口/开环/接触精度/评测信号缺位)+R30 补刀(8 家庭无 episode 级失败检测/重试)维持;R31 再补一刀:**8 家庭同样无「任务意图接地」层——语言指令直接进策略,无显式目标规格;未见物品轴(语言描述唯一通道)与干扰物轴(视觉捷径重灾区)正是接地层的主战场**(F259/F260)。

## 2. 新增痛点(P-99~P-101,接 R30 的 P-1~P-98)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-99 任务意图无接地:语言指令直进策略,视觉捷径支配动作** | F254(官方指令含颜色/顺序/相对位置等细粒度约束)、F256(未见物品轴=语言描述唯一通道)、F260(HINT:视觉相关性支配语义意图,动作跟随视觉捷径) | 「把水果放进颜色对应的盘子里」「按红绿黄从右到左」这类指令的约束若不显式接地,策略只能靠视觉相关性猜;干扰物轴是捷径误触发重灾区;未见物品轴没有视觉先验,语言是唯一锚。需要:①reset 窗口把指令接地为目标规格;②规格实例化验证问题/打分/相位谓词;③接地失败的保守回退。 |
| **P-100 pivot[7] 工作域休眠:全身冗余自由度未被任何头部方案使用** | F258(动作目录:全身执行通道唯一=pivot[7])、F259(WBC 族全部动力学级不可用)、F257(插入/工具类任务垫底) | 头部 VLA 家族训练数据中下半身近似静态,继承静态姿势先验;够不着/抓角差时只会臂内硬凑。需要:①demo 校准的可达模型;②不可达/低裕度事件的检测;③pivot[7] 上的小型 QP 姿势辅助;④稳定性代理与关断路径。 |
| **P-101 干扰零预判窗口:R30 VIM 只能事后检测,反应窗被压缩** | F244(人为干扰轴 2 次/任务)、F260(GUIDER 2.0:意图可切换,需置信更新)、F243(高位相机可见人手入画) | 干扰从人手入画到接触有数百毫秒到秒级 lead time,VIM(d_t)只在扰动发生后触发;预判窗口内 CAC 可收紧 chunk/加大 N、VVS 可预挂、SPG 可预回中性。需要:①轻量手部/人体检测(异步);②2–3 秒轨迹外推+置信门控;③无真实干扰数据的验证方案(合成注入)。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **全身控制**:保留 I-69 PWA(demo 可达模型+reach_fail 事件+pivot[7] QP,相位边界触发 ≤5 次/episode;关断=R29 原样)。弃用 WBC RL、力矩级 MPC、外置传感、学习式平衡。理由:F258/F259;P-100。
- **意图理解**:保留 I-68 TIG(≤3B VLM 在 reset 窗口接地官方指令→G={锚/区域/子目标/谓词/干扰物};VVS 问题实例化+I-56 一致性项+RSM 谓词;接地失败→VVS 退 R30 原问题库)。保留 I-70 HIP(P2:轻量检测+外推+置信门,合成验证)。弃用意图换头、读心建模、每帧接地、>3B。理由:F260;P-99/P-101。
- **最优控制**:保留 OPT 三落点(①chunk 投影 QP 形式化+C17;②CAC 干扰窗口预算+早退;③SRS 提交停时:期望增益<成本即停,早提交同分正 EV)。弃用高频 MPC、每 chunk iLQR、RL 重训。理由:F261;F256(tie-break 条款)。
- **三词共振**:意图→身体→轨迹=WIO-H 第十五层;TIG 的 G 是 PWA 的目标输入,PWA 的可达裕度是 OPT 投影的约束,HIP 的窗口是 OPT 预算的调度信号;全部与 R30 VER-H 正交(VVS 吃 G,ρ_eff 吃 PWA 稳定性),主押注维持 I-60 ETS。

## 4. 新增假设(A95–A97,接 R30 的 A1–A94)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A95** | I-68 TIG:≤3B 零训练 VLM 对官方 32 条指令风格的任务在首帧上的目标锚定位准确率 ≥80%(物体类别+粗区域);接地实例化使 VVS 在干扰物/背景轴回放上的误检相对下降 ≥30%;reset 窗口耗时 ≤2s、关键路径 0ms | 中(F249 VQA 检测已证可泛化;F260 视觉捷径机理明确;但 32 任务域未实测) | E99 | 退「仅目标锚单问题」→退「仅高位相机+原始指令进 VVS」→关断(回 R30 原问题库) |
| **A96** | I-69 PWA:demo 提取的可达模型+pivot QP 使「够不着/低裕度」事件的恢复率 ≥ 单臂 IK 重试的 1.2 倍;相位边界求解 <5ms;稳定性代理零违反;关断=R29 逐位一致 | 中(URDF 公开、FK 确定性;但 demo 姿势与官方评测姿势的域差未知) | E100 | 退「仅 waist 维 1–2 关节」→退「仅 reach_fail 检测不辅助」→关断 |
| **A97** | I-70 HIP:合成注入(自我中心手部裁剪贴图)上手部检出 P/R ≥0.7、lead time ≥0.5s、误报 <2 次/episode;闭环回放干扰轴 +≥1pp | 低中(检测器成熟;但合成谱型与真实干扰差距未知,无真值数据) | E101 | 退「仅检测不预判(事件即 R30 disturbance)」→关断 |

> 继承:A1–A94 按 R30 闸门继续;R31 只叠加 A95–A97。

## 5. 下轮计划(E99–E102 新增;E86–E98 继续在飞;全部本地/离线/合成,不占真机)

1. **E99 TIG 接地审计(0.25 GPU·天)**:用 challenges.html 的 32 条官方指令构造 100+ 变体(含未见物品式描述/干扰物语境);≤3B VLM(Qwen2.5-VL-3B 类)首帧接地:目标锚/区域/子目标序/成功谓词;接地实例化 VVS 问题库 vs R30 原问题库的回放对比(误检率/查全);reset 窗口延迟;产出目标规格 schema v1。
2. **E100 PWA 可达性审计(0.15 GPU·天)**:G1 公开 URDF 建 FK;从 HangCup/FruitCollection 等 demo 提取 EE 目标与 pivot 分布;构造可达裕度地图;「不可达/低裕度」事件注入(目标外推 5–10cm);pivot QP(OSQP)求解时间/恢复率/稳定性代理;差分测试(关断=R29)。
3. **E101 HIP 合成审计(0.15 GPU·天)**:公开自我中心手部数据裁剪→高位相机合成注入(轨迹模型:直线/弧线/悬停);检测器(轻量手部检测)延迟/ROC;外推 lead time;闭环:intrusion_predicted→CAC 窗口预算+VVS 预挂的回放增益。
4. **E102 意图-身体-轨迹矩阵(0 GPU·天)**:8 teaser 家庭×3 新组件(接地/pivot 辅助/干扰预判)空白矩阵;与 HINT/GUIDER 2.0/Dubot/HumanoidDojo 差异表;进 I-49。
5. **E82 扩展**:规则册精读追加「①pivot[7]/下半身动作在桌面任务的允许性与稳定性条款;②reset() 窗口时长是否受限(TIG 依赖);③人为干扰的触发协议(时机/方式/是否可见于相机)」;与 R27–R30 清单合并一次读完。
6. **继承**:E86–E98(I-63 AOM/I-64 RSM/I-65 SPG/CAC/TCE-2/E95–E98 VVS/VIM/重试/矩阵)继续;E78–E85 继续。
7. **资源**:E99–E102 合计 **0.55 GPU·天**;长期成本:TIG 与 VVS 共驻 ≤3B VLM(R30 已计价,无新增);PWA 纯 CPU;HIP 增轻量检测线程。TIG/PWA 全量在 E99/E100+E82 双门后开;HIP 在 E101+E82 双门后开。

## 6. 本轮最大风险

**一句话**:①TIG 接地准确率不达标或接地错误比不接地更糟(错锚导致 VVS 全线误检);②PWA 的 demo 姿势域与评测姿势域失配,QP 解违反稳定性或与宿主低层冲突;③HIP 合成谱型与真实人为干扰不符,预判误报打断正常执行;④reset 窗口若规则受限,TIG 的同步计算不可行。**可观测前兆**:E99 接地准确率 <75% 或实例化后误检率上升;E100 QP 求解 >10ms 或稳定性代理被违反;E101 误报 >2 次/episode 或闭环增益 ≤0;E82 发现 reset/全身动作受限条款。**退路链**:TIG 退「仅目标锚单问题」→「仅 VVS 原问题库+原始指令」→关断;PWA 退「仅检测(reach_fail 事件)」→「仅 waist 1–2 关节」→关断;HIP 退「仅检测不预判」→关断。所有新增单开关,主栈回 R30 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F253 继承 R1–R30;本轮新增 **F254–F262(检索日期 2026-12-10)**:
  - **F254 官方任务清单与数据集 collection 首现**:https://unibot.unitree.com/challenges.html(经 r.jina.ai)——32 任务全列(T01 挂杯子 HangCup、T02 水果收集、T03 装娃娃、T04 水果分类、T05 拔网线、T06 颜色排列、T07 摆放相框、T08 整理书架、T09 工具箱收纳、T10 插插头、T11 挑出电池、T12 开锁、T13 整理试管、T14 倒出药品、T15 整理工具、T16 叠毛巾、T17 整理文具、T18 收拾书包、T19 拉上拉链、T20 纸杯堆叠、T21 餐盘排列、T22 字母拼写、T23 球拍收纳、T24 传送带分拣、T25 整理纸杯、T26 插网线、T27 碗具堆叠、T28 装耳机、T29 装手机、T30 移除固定便签、T31 整理文具袋、T32 针管转移液体),每任务附中英官方指令与演示视频(tasks_v2/<task>/video_0.mp4?v=2026-07);规模:**32000 演示 Episodes/169 小时**。**HF collection「UniBot-V1 Challenge Dataset」首现:https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset(200)——恰好 32 个 G1_Dex1_* 数据集,与任务一一对应(解 R30 F247 之谜:挑战数据集以 collection 形态存在,单数据集名 unibot-v1-challenge 仍 401)**。指令样例:「把水果放进颜色对应的盘子里」「将积木按红色、绿色、黄色的顺序从右到左排列」「使用针管将大杯子中的水转移到小杯子中」「拿起传送带上移动的食物,并按类别分类」——含颜色/顺序/相对位置/工具使用/动态目标五类细粒度约束。
  - **F255 runs.html 状态变化(同源换皮,非新数据)**:https://unibot.unitree.com/runs.html(经 r.jina.ai;X-Return-Format: html 取源码)——从 R30 的「Coming Soon」变为 **256/256 行运行记录表**(8 模型×32 任务,含 per-task 成功率/步骤分与 details 链接);**页面前端源码仅有 `fetch("leaderboard_data.json")`,无独立数据端点(runs_data.json/runs.json/data.json 均 404)——runs 表是 leaderboard_data.json 的渲染视图,不构成新独立证据**。
  - **F256 英文参赛手册逐字复核+任务 wiki 登录墙**:https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh(经 r.jina.ai)——关键条款与中文手册(F244/F226)一致:①32 桌面任务=抓取/放置/双手协调;②仅通才赛道,单模型全任务,混用禁止,**架构不限("World Models, VLAs, and other approaches are all eligible")**;③选手自部署、平台仅远程 API 调用、不提供算力;④每任务 10 次=5 泛化×2(位置/干扰物/桌面背景/未见物品/人为干扰);⑤排序=总平均成功率→总平均步骤分→**早提交优先**;⑥单任务测试通道不计分。**新增文档线索:任务描述 wiki https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg 为表格且需登录(未取到内容,列为待办)**。
  - **F257 leaderboard_data.json 逐任务剖面(合成性第 5、6 项证据)**:https://unibot.unitree.com/leaderboard_data.json(经 r.jina.ai;Published 2026-10-08 不变)——`models[8]` 含 task_metrics[32]{task,success_rate,avg_duration_sec,step_score}。复核:①**逐任务难度带(8 模型平均):最难 Plug In Ethernet 17.7%、Unlock 20.1%、Spell robot 21.8%、Organize Stationery 22.5%、Open Pill Bottle 22.7%、Hang the Cup 23.0%、Pick Out Battery 23.3%、Zip Up 23.4%;最易 Stack Cups 30.3%、Conveyor Food Sorting 29.1%、Paper Cup Stacking 28.0%——带宽仅 12.6pp,且动态传送带任务位列最易,违背真实基准常识**;②各模型逐任务 std 仅 3.97–6.91pp、全表成功率范围 6.3–42.0%;③**逐任务 corr(success_rate,avg_duration) 均值 −0.011(min −0.828/max 0.659)——难度与时长零相关不可能**;④step/success 比值每模型恒定维持(F245)。结论:合成性证据增至六项,teaser 继续禁止校准。
  - **F258 README 动作目录硬契约(全身执行通道唯一=pivot[7])**:https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md ——动作目录:shared 三键 `action.left_gripper[1]`/`action.right_gripper[1]`/**`action.pivot[7]`(原文 "Lower-body / pivot target")**;joint 模式加 `action.left_arm[7]`/`action.right_arm[7]`,ee 模式加 `action.left/right_ee_pose_gripper_base[6]`,**joint 与 ee 互斥单选**;`action_chunk_size ≥1`,`meta.token` 必带。obs 目录维持 F243:4 相机+7 组状态(含 `lower_body[15]`)+语言,**无 IMU/里程计**。推论:腿部/底盘/力矩通道不存在,「全身控制」唯一合法执行面=pivot[7];R30 VIM 的 s2(lower_body 关节加速度)与 s4(EE 跳变)信号合法不变。
  - **F259 WBC 证据族(2026-12 爆发,全部动力学级不可用,仅方向背书)**:①HumanoidDojo https://arxiv.org/abs/2612.11989(2026-12-07)——人形 loco-manip 基准,主打全身协调+长程任务,**背书「全身协调对长程操作重要」**;②Motion2Force https://arxiv.org/abs/2612.12764(2026-12-08)——运动条件化交互力增广做 WBC,需力信息;③MuscleMan https://arxiv.org/abs/2612.10181(2026-12-07)——重物全身操作,需力矩级约束;④AgentMimic 2612.12289(跨具身 WBC)、⑤OneExo 2612.10940(单演示→loco-manip)、⑥Humanoid World 2612.11498(仿真到真机基准)、⑦SParseToBody 2612.09664、⑧WE-Dream 2612.10741(人形世界-动作模型)。**八篇全部需要移动底盘/力传感/高频回路,UniBot 均不满足;合法落点只剩 pivot[7] 姿势辅助+可达性,无一篇涉及**。
  - **F260 意图证据族(全部 HRI 导向,任务意图接地无占据)**:①HINT https://arxiv.org/abs/2609.02653(2026-09-02,v3)——**核心病理背书:「视觉相关性支配语义意图,动作跟随视觉捷径而非人类目标(visual correlations dominate semantic intent, leading actions to follow visual shortcuts rather than human goals)」**;其方案是意图初始人化(inception)层,面向 agentic 操作;②GUIDER 2.0 https://arxiv.org/abs/2611.39597(2026-11-29)——switch-aware 人类意图推断:操作者意图中途切换时用神经检测器估计切换并更新概率信念,**背书「干扰意图预判需置信门控与可切换性」**;③HumanCOIN https://arxiv.org/abs/2611.26434(2026-11-19)——12500 小时自我中心人类意图数据集(域不合);④SocialCoAct https://arxiv.org/abs/2610.24559(2026-10-17)——VLM 人形社会共操作基准;⑤2612.09686(快慢系统意图驱动决策)。**五篇全是「理解人类意图」;「把任务指令接地为本 episode 目标规格」的推理时组件无占据**。
  - **F261 VLA-MPC 混合(方向背书+通道不匹配)**:Dubot/Resource-Aware VLA-MPC Co-Location https://arxiv.org/abs/2611.30177(2026-11-23)——VLA 推理与高频 MPC 在单移动 GPU 上共址调度,解决控制 deadline 丢失;**证明「最优控制作为 VLA 底层」是活跃方向,但其高频 MPC 需要 1kHz 级回路与共址部署,UniBot 的远程 chunk API 不支持**;另有 SITCOM 2510.04041(测试时算力扩展,R26–R28 已知族)。
  - **F262 HF 集群计数更新**:https://huggingface.co/api/datasets?author=unitreerobotics ——全量 **408**(R30 记 407,+1);WBT **222**(+1)/G1_Dex1 **149**;G1_Dex1_HangCup info.json 可读(19 观测键/17 动作键,与 F248 同构);collection 32 数据集与 F254 任务一一对应。
- **内部事实**:I-68 TIG 的目标规格 schema/接地流程/退路链;I-69 PWA 的可达模型/QP 形式/触发规则;I-70 HIP 的检测-外推-门控链;方法 3 OPT 的三落点定义;I-62 CIA 的 C17/C18。均为**内部构造**。**内部初判**:TIG 在 `reset()`(每 episode 一次,README §1)同步执行,无动作延迟压力(E82 确认窗口时长限制);PWA 触发仅在相位边界与 `reach_fail` 事件(≤5 次/episode);HIP 异步线程与 R30 VVS 同模式;三件默认关断,E99/E100/E101+E82 双门后开;最终以 E82 规则册人工精读为唯一裁定。
- **工作假设更新**:①全身执行通道唯一=pivot[7](F258),「全身控制」合法形式=姿势级工作域扩展,非动力学级 WBC;②任务意图接地是干扰物/背景/未见物品三轴的公共前置层(HINT 视觉捷径机理,F260);③reset() 窗口是官方 API 原生的一次性计算窗口(F243 的 policy_reset 路由),适合放置接地带宽计算;④最优控制在 UniBot 的合法形态=投影 QP+算力分配+提交停时(F261);⑤早提交 tie-break(F256)使「提交时机」成为可定价决策(SRS 扩展);⑥teaser 合成性证据增至六项(F257),继续禁止校准;⑦所有新增单开关、默认关,过 HIL-T 台账(R27 维持)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R30;本轮记 **R31**。
- **计数**:R30 活跃 55(P0 19/P1 34/P2 2);R31 新增 **I-68 TIG(P1)、I-69 PWA(P1)、I-70 HIP(P2)**;活跃 **58**(P0 19/P1 36/P2 3);冻结 **2**(I-22/I-27);无新增冻结;新增 8 条弃用(端到端 WBC/loco-manip RL、力矩级全身 MPC/1kHz 回路、意图替换动作头/重训意图编码器、心理理论式人类建模、每 chunk 全身 IK 重解/iLQR 重规划、每帧接地/>3B 接地模型、HIP 重量级人体姿态估计、HumanCOIN 式意图数据自训)。
- **主线演进**:R17 最难 5 厘米→R18 CBF→R19 MPC→R20 VAST→R21 韧性→R22 能量经济→R23 接触智能→R24 C3-H→R25 TIC-H→R26 EHP-H→R27 SOL-H→R28 RSM-H→R29 POS-H→R30 VER-H→R31 **WIO-H 意图×身体×轨迹动作层级**(第十五层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**WIO-H:Whole-body × Intent × Optimal-control(意图×身体×轨迹动作层级)**
- **I-68 TIG(Task-Intent Grounding,任务意图接地器,P1,本轮新增)**:`reset()` 窗口内,零训练 ≤3B VLM 用官方 `observation.language`+首帧(高位双目)把指令接地为目标规格 **G={target_anchors(逐臂目标物视觉锚+文本), region_anchors(放置区域), subgoals(有序子目标), success_pred(成功谓词), distractors(干扰物集), confidence}**;G 下游三接线:①实例化 I-66 VVS 问题库(问题引用真实锚,修 R-VVS-1);②I-56 候选打分加目标一致性项;③I-64 RSM 相位谓词锚定。接地失败(confidence<τ)→VVS 退 R30 原问题库+原始指令直传,行为不变。
- **I-69 PWA(Pivot Workspace Actuation,工作域姿势辅助,P1,本轮新增)**:demo 校准的可达模型(URDF FK+pivot-EE 裕度地图);活跃相位内若腕目标 `reach_margin < m_min` 或 IK 应力超阈 → 发 `reach_fail` 事件并在相位边界解 **pivot-QP:min ‖Δq‖² + λ_r·reach_error s.t. stability_proxy ≤ s_max, ‖Δq‖∞ ≤ δ, q∈q_lim**(决策变量=pivot[7] 的 waist 子集);解 <5ms,失败/超时→退 R29 SPG 原样。verifier 纪律:QP 只改 pivot,永不改臂/夹爪输出。
- **I-70 HIP(Human-Interference Predictor,干扰意图预判,P2,本轮新增)**:异步线程(2–4 fps,降采样 240×320)在高位相机跑轻量手部/人体检测;检出后 2–3 秒轨迹外推(GUIDER 2.0 式置信门控,支持目标切换降置信);置信超阈 → `intrusion_predicted{ttc, target}` 事件:I-60 ETS→CAC 在预测窗口收紧 chunk/加大 N→VVS 预挂干扰问题→SPG 预回中性;接触后切换为 R30 VIM 的 d_t 主导(预判→检测接力)。
- **方法 3 OPT(最优控制三落点,不占计数)**:①**投影 QP**:BCP 投影形式化为可行性流形上的最小修正(M={q_lim×v_lim×EE 路径一致性×姿势一致}),CIA 增 C17;②**算力即控制**:CAC 的 N/chunk 长度为控制量,干扰窗口重分配+低不确定度早退;③**提交停时**:SRS 扩展——停止条件「期望增益 EV_next < 提交成本(t_submit 的 tie-break 折价+机会成本)」,早提交在同分下正 EV(F256)。
- **升级项(不重复计数)**:I-60 ETS 事件源+2(`reach_fail`/`intrusion_predicted`);I-62 CIA 增 C17(投影可行性)/C18(接地健全性);I-66 VVS 问题库实例化(吃 G);I-65 SPG 可达性裕度输入(与 PWA 串联,关断=R29);I-56 打分+目标一致性项;I-63 AOM 存 G 与接地置信(episode 内);I-64 RSM 相位谓词接地化;I-49 报告增「意图-身体-轨迹矩阵+与 HINT/GUIDER/Dubot/HumanoidDojo 差异表」。
- **方法 0/1/2 维持**:IM-4 四镜头矩阵;PEV→TCE-2(R30,本轮无变化);SRS 增提交停时项(方法 3 一部分,不重复计数)。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65/I-66/I-67/I-68/I-69;P2=I-70;L1 快权重与硬门控仍冻结(E82 唯一放行口);I-68/I-69/I-70 默认关断,双门后开。

## 2. 核心思想(十二句)

1. **动作是一条因果链:意图(为什么动)→身体(用什么动)→轨迹(怎么动)**——头部 8 家庭把三段全部压进一个 VLA 前向,UniBot 的 180 秒+5 泛化轴恰好惩罚这种压缩;WIO-H 把三段拆成推理时组件,单模型条款下全部合法(F256)。
2. **HINT 点名的病理就是 UniBot 的失败机理**:「视觉相关性支配语义意图,动作跟随视觉捷径」(F260)——干扰物轴是捷径误触发重灾区,未见物品轴没有视觉先验;**接地层把「指令约束」变成显式规格,是三轴的公共前置**。
3. **官方 API 送了一个免费窗口:reset()**——每 episode 一次、独立请求类型、无动作延迟压力(F243/F258);接地带宽计算(≤3B VLM 全帧分析)放这里,关键路径 0ms。
4. **全身控制的合法执行面只有 pivot[7]**:动作目录无腿/无底盘/无力矩(F258),2026-12 的 WBC 八连发全部不可用(F259);但「够不着/抓角差」是插入/工具类任务垫底的可见原因(F257)——**姿势级工作域扩展是无人占据的缝隙**。
5. **可达性是可计算的**:G1 URDF 公开+demo 给出 EE 目标与 pivot 分布,FK 裕度地图离线建好;在线只查表+解小型 QP,毫秒级、确定性、可证伪。
6. **PWA 恪守 R29 纪律:调节器不碰手臂**——QP 决策变量只有 pivot 子集,臂/夹爪输出由策略原样给出;关断=R29 逐位一致(差分测试)。
7. **干扰轴缺的是时间,不是检测**:人手从入画到接触有 lead time,GUIDER 2.0 证明意图推断必须置信门控+可切换(F260);HIP 只做「预判→接力」:预判窗口内预算重分配,接触后交棒给 R30 VIM 的 d_t。
8. **最优控制不许幻想 1kHz**:Dubot 的 VLA-MPC 共址依赖高频回路(F261),UniBot 是远程 chunk API;合法三落点=投影 QP(可行性)、算力分配(控制量)、提交停时(决策)——全部推理时、毫秒级。
9. **早提交是被规则奖励的**:tie-break 第三序=早提交优先(F256),提交时机是停时问题——「期望增益<成本即停」把 SRS 从统计层升级为决策层。
10. **组件之间是数据流不是并列件**:TIG 的 G 喂 VVS/RSM/I-56;PWA 的裕度喂 SPG/OPT 投影;HIP 的窗口喂 CAC——WIO-H 是把 R28–R30 存量件串成层级,不是新栈。
11. **四层栈合体**:R28 RSM(状态)+R29 SPG/CAC(身体/算力)+R30 VVS/VIM(验证/体感)+R31 TIG/PWA/HIP(意图/工作域/预判)+OPT(选择);全部推理时、单模型、L0、可单开关;主押注仍是 I-60 ETS。
12. **修剪即聚焦**:WBC RL、力矩级 MPC、意图换头、读心建模、每帧接地、iLQR 重规划——八条弃用,0.55 GPU·天 全部押在 E99–E101 三个可证伪回放上。

## 3. 形式化定义

### 定义 30(I-68:任务意图接地器 TIG)

**输入**:语言指令 `ℓ`(官方 `observation.language`,F243)、首帧 `I_0`(cam_left/right_high,480×640)、任务 ID(可选,演示库映射)。**输出**:目标规格 `G={a_L, a_R, R, S=(s_1..s_k), ψ, D, c}`,其中 a=视觉锚(检测框+文本),R=区域锚,S=有序子目标,ψ=成功谓词(供 VVS 的 done 判定),D=干扰物集,c=接地置信。

**流程**:`reset()` → ①`VLM(ℓ, I_0)` 抽取目标/区域锚(零-shot,ROI 提示);②S 由 ℓ 的顺序/数量词分解(「从右到左」「所有」「先…再…」规则模板);③D=帧内非目标可移动物;④c=锚一致性(两高位相机互证+文本-视觉匹配分)。**下游实例化**:VVS 问题库 q∈Q(G)(「a_L 仍在夹爪中吗/ψ 已满足吗/D 中对象是否被移动」);I-56 打分项 `+η·goal_consistency(chunk, G)`;RSM 相位谓词 `enter_grasp ⇔ 锚可见∧夹爪空`。

**裁决与护栏**:c<τ_ground(缺省 0.6)→ G 降级为「仅 ℓ 直传」,VVS 回 R30 原问题库,I-56 一致性项置零;TIG 永不产生动作;单开关 `tig.enabled`,默认关。

### 定义 31(I-69:工作域姿势辅助 PWA)

**可达模型**:离线用 G1 公开 URDF 建 FK;从 32 任务 demo(collection,F254)提取 (pivot, ee_target) 对,建裕度地图 `M(q_pivot)=min_{姿态} reach_margin(ee_target | q_pivot)`;在线查表+局部线性插值。

**触发**:`reach_margin(q^now) < m_min`( wrist 目标由当前 chunk 外推)或 `‖ee_cmd − ee_obs‖` 持续超阈(应力)→ `reach_fail` 事件;相位边界(RSM enter)复查一次。

**pivot-QP**:`min_{Δq} ‖Δq‖² + λ_r·max(0, m_min − M(q_pivot+Δq))` s.t. `stability_proxy(q_pivot+Δq) ≤ s_max`(COM 代理在支撑集内,demo 分位数标定)、`‖Δq‖∞ ≤ δ`(连续性)、`q_pivot+Δq ∈ q_lim`;决策变量=pivot[7] 的 waist/躯干子集(腿维度冻结)。OSQP 级求解,<5ms;失败/超时→`Δq=0`。**输出仅写入 `chunk.pivot` 的修正项,与 R29 SPG compose 串联**;单开关 `pwa.enabled`,默认关。

### 定义 32(I-70:干扰意图预判 HIP)

**检测**:异步线程对 `cam_left_high` 降采样帧跑轻量手部/人体检测(240×320);检出=人手/前臂进入工作区包围盒。**外推**:最近 k≥3 帧质心拟合常速/常加速模型,外推 τ∈{0.5,1,2,3}s;`p_hit=Σ_t 1[轨道∩目标包围盒≠∅]·w_t`;**置信门控**(GUIDER 2.0 式):轨道突变(目标切换)→置信衰减重估。

**事件**:置信超阈 → `intrusion_predicted{ttc, target}`(一次性,窗口内不重复);窗口内 CAC:`N↑、chunk_size↓`、VVS 预挂 `q_intruded`、SPG 预回中性;**接触后交棒**:VIM d_t 越界即接管(预判只管窗口,不管恢复,恢复归 R30 VER-H)。单开关 `hip.enabled`,默认关。

### 定义 33(方法 3:OPT 最优控制三落点)

①**投影 QP**:候选 chunk c 经 BCP 投影 `Π_M(c)=argmin_{c'} ‖c−c'‖² s.t. c'∈M`,M={关节限位×速度限位×EE 路径 Lipschitz×姿势一致};解为逐维 clip+EE 路径平滑(封闭形式),CIA C17 检查 `‖Π_M(c)−c‖≤ε_proj`(超阈=候选本身不可行→重采样)。
②**算力即控制**:CAC 目标 `max EV(N,K)` s.t. `t_chunk ≤ t_deadline`;HIP 窗口内 `N←N+w_i, K←K−δ_k`;不确定度(候选方差,VeriVLA 双轴代理)低于阈值→早退减步。
③**提交停时**:状态={已实现 pp,剩余天数,候选改进队列};停止 `τ*=inf{t: EV_next(t) < c_submit}`,`c_submit = α·P(被后提交者同分反超) + 机会成本`;F256 tie-break 使早提交在同分下 +EV,故 τ* 有界。并入 SRS(TCE-2 不变)。

### 定义 19-R31 扩展(I-62 CIA 新检查项)

- **C17 投影可行性**:投影修正量 ‖Π_M(c)−c‖ 分位数入账;p95 修正>10% 视为采样质量告警;投影后关节速度/限位零违反(硬)。
- **C18 接地健全性**:G 各字段类型/非空/锚在帧内可定位;c<τ 时降级路径与 R30 行为逐位一致(差分测试);TIG 输出永不直接进入动作通道(静态检查)。

**性质**:C17=「投影不能制造新不可行」的必要条件;C18=「接地失败必须无痕降级」的必要条件;并入 E85 回归与 E99/E100 闸门。

## 4. 算法步骤

### 离线阶段(增量,接 R30 D21–D23)

```
D24 目标规格 schema 与接地审计(0.25 GPU·天,E99):32 官方指令→100+ 变体
    (未见物品式/干扰物语境)→≤3B VLM 零-shot 接地→锚准确率/延迟→实例化
    VVS 对比(误检/查全)→schema v1+降级阈值 τ_ground
D25 可达模型与 pivot-QP(0.15 GPU·天,E100):URDF FK→demo (pivot,ee) 提取
    →裕度地图→事件注入(目标外推 5–10cm)→QP 求解时间/恢复率/稳定性
    →差分测试(关断=R29 逐位一致)
D26 干扰预判合成审计(0.15 GPU·天,E101):自我中心手部裁剪→高位相机注入
    (直线/弧线/悬停轨迹)→检测 ROC/延迟→外推 lead time→闭环回放增益
D27 OPT 账本(0 GPU·天,E102/E93):投影分位数→CAC 窗口策略→提交停时公式
    入 SRS→队列重排
```

### 在线阶段(t31_reset + 每 chunk t31_step——只在四处增行)

```
def t31_reset(obs0, srv):                     # R30 原样 + 一处新增
    ... (R30 reset 全部原样) ...
    if tig.enabled:
        srv.G = tig.ground(obs0.language, obs0.cam_high_pair)   # ≤2s,reset 窗口
        if srv.G.conf < tau_ground: srv.G = DEGRADED           # 降级:仅 ℓ 直传
        vvs.instantiate(srv.G)               # VVS 问题库实例化(修 R-VVS-1)
        rsm.bind_predicates(srv.G)           # 相位谓词锚定
    srv.M = reach_map                        # 离线预载,只读

def t31_step(obs, srv):
    ... (S3D/BCP/CDS/RSM/AOM/R29/R30 全部原样) ...

    # ---- I-70-新1:HIP 读数(异步,关键路径 0ms;默认关)----
    if hip.enabled:
        h = hip.latest(srv)
        if h.conf > hip.tau and not srv.intrusion_fired:
            srv.events.push('intrusion_predicted', h.ttc, h.target)
            srv.intrusion_fired = True       # 窗口内一次性
    # ---- I-69-新2:可达性检查(确定性查表,<0.1ms)----
    m = srv.M.margin(srv.pivot_now, srv.ee_target_next)
    if m < m_min and not srv.reach_fired:
        srv.events.push('reach_fail', m); srv.reach_fired = True
    # ---- I-60/ETS:事件调度(R30 原样 + 2 新事件源)----
    phi, reg = rsm.dispatch(srv.events, srv.phi)
    # ---- I-69-新3:相位边界的 pivot-QP(<5ms,仅边界触发)----
    if rsm.phase_changed(srv) or reg.get('reach_fail'):
        dq = pwa.solve(srv.M, srv.pivot_now, srv.ee_target_next)   # OSQP
        srv.pivot_fix = dq if dq is not None else 0
    # ---- R30/R29 原样:VIM→VVS→SPG(ρ_eff)→CAC(窗口预算)→N 候选----
    ...
    S = [lik(c) + β·llr(c) + γ·Q̂(c) + η·goal_consistency(c, srv.G) for c in cands]
    chunk = cands[argmax(S)]
    ... (BCP 投影=Π_M 形式化/I-58 填充/SHD/E3H/R-Grid 原样) ...
    chunk.pivot = spg.compose(posture, srv.prev_chunk.pivot, fix=srv.pivot_fix)
    chunk = cac.truncate(chunk, K)
    return chunk
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.G=None, srv.pivot_fix=0, srv.reach_fired=False,
#   srv.intrusion_fired=False;reset 清零(含 R30 的 vim/vvs/attempts)
# HIL-T 台账增列:tig_ms(reset 内), G_conf, degrade_flag, pwa_ms, pwa_solves,
#   margin_min, hip_frames, hip_events, proj_corr_p95
# 线程安全:HIP 线程只写 srv.hip 快照(RLock);G 为不可变对象
# L1 快权重/硬门控:条件编译,默认关(E82 规则册人工精读为唯一放行口)
```

**叠加次序**:`reset: S3D→TIG(G/实例化)→RSM 谓词绑定`;`step: S3D→BCP 相位/角色→I-64 谓词(接地)→I-70 HIP 读数→I-69 可达检查→I-60 事件调度(源+2)→I-63 AOM→I-67 VIM(d_t/ρ_eff)→I-65 SPG(ρ_eff+pivot_fix)→CAC(窗口预算)→I-56 N 候选(+goal_consistency)→Π_M 投影(C17)→I-58 填充→CDS/SHD→EFE→下游→I-66 VVS 异步调度→R-Grid 端口(看门狗+HIL-T 采样)`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| TIG 接地 | 1 次/episode,≤2s(reset 窗口) | ≤3B VLM 与 R30 VVS 共驻(int4 6–8GB),无新增显存 |
| PWA 可达查表 | O(插值),<0.1ms | 裕度地图预载只读 |
| PWA pivot-QP | <5ms,≤5 次/episode(相位边界) | OSQP 级;决策变量 ≤7 维 |
| HIP 检测 | 异步 2–4 fps,15–30ms/帧 | 240×320 降采样;关键路径 0ms |
| Π_M 投影 | 封闭形式,<0.5ms | 逐维 clip+路径平滑 |
| E99–E102 | 0.55 GPU·天 | E99 0.25+E100 0.15+E101 0.15+E102 0 |
| 总延迟增量预算 | 关键路径:查表 0.1ms+QP 5ms(边界)+投影 0.5ms | HIL-T 台账验证 p95/超时率不升 |

**实时性证书**:TIG 全部在 reset 窗口(无动作 deadline);PWA/HIP 触发式+异步;Π_M 封闭形式;所有新增单开关;关断=逐位回到 R30 栈(差分测试保证)。

## 6. 正确性论证(命题+论证+实测门)

- **命题 83(接地降低验证误检)**:设 VVS 问题在干扰物/背景轴上的误检率=f(问题与场景目标的语义距离);G 实例化使问题引用真实锚,语义距离下界于泛化问题库,故误检率不增、查全不减(条件:锚定位误差小于 ROI 容差);若锚错误(c 超阈未降级)则可能更糟——由 C18 的 τ 门与差分测试兜底。**可证伪形式**:E99 中实例化后干扰物轴误检率高于 R30 原问题库 → 命题不成立,TIG 退「仅 ℓ 直传」。**实测门 E99。**
- **命题 84(冗余自由度单调扩展可达集)**:pivot 位移 Δq 使 EE 可达集 K(q_pivot)⊇K(q_pivot+Δq) 单调(工作空间随躯干位形连续变化,FK 雅可比满秩段内);故「低裕度→pivot 补偿」的恢复率 ≥ 臂内重试(臂内重试不改变 K)。**可证伪形式**:E100 中 pivot-QP 恢复率 ≤ 臂内 IK 重试,或稳定性代理被违反 → 命题不成立,PWA 退「仅检测」。**实测门 E100。**
- **命题 85(预判窗口价值)**:若 HIP lead time t_L ≥ t_react(预算重分配生效时间)且查准 p>基线,则窗口内期望增益 = p·(N↑/K↓ 的边际成功率) − (1−p)·(误报打断成本) > 0(与命题 79 同构,预判只是把检测提前 t_L);置信门控与一次性事件保证 (1−p) 项受 C18 式约束。**可证伪形式**:E101 闭环增益 ≤0 或误报 >2 次/episode → 退「仅检测不预判」。**实测门 E101。**
- **命题 86(提交停时最优)**:F256 的字典序(成功率→步骤分→早提交)下,提交时刻是有限期停时问题;改进队列的期望边际递减+同分反超风险随等待递增 → 阈值策略「EV_next<c_submit 即停」最优(标准停时论证,与命题 82 同族)。**可证伪形式**:E93 账本中非阈值策略(永不等/立即停)严格优于阈值 → 命题不成立。**实测门 E93。**
- **命题 79–82(R30,继承)**:VVS 重试增益下界/VIM 可检性/统计噪声地板/重试阈值最优不变;VVS 问题库被 G 实例化后,命题 79 的 P_detect 由 E99 复测(预期只升不降)。

## 7. 实验设计(E99–E102 新增;E86–E98 与 E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E99 | **TIG 接地审计(0.25 GPU·天)** | 32 官方指令(F254)→100+ 变体;≤3B VLM 首帧接地:锚/区域/子目标/谓词;实例化 VVS vs R30 原问题库回放对比(干扰物/背景轴误检+查全);reset 延迟;τ_ground 扫描 | 锚准确率 ≥80%(A95);实例化误检相对降 ≥30%;reset ≤2s;失败→仅锚单问题→仅 ℓ 直传→关断 |
| E100 | **PWA 可达性审计(0.15 GPU·天)** | URDF FK;demo (pivot,ee) 提取;裕度地图;目标外推 5–10cm 事件注入;pivot-QP(OSQP)时间/恢复率/稳定性;差分测试(关断=R29 逐位一致) | 恢复率 ≥1.2× 臂内重试(A96);QP <5ms;稳定性零违反;失败→仅 waist 1–2 维→仅 reach_fail 检测→关断 |
| E101 | **HIP 合成审计(0.15 GPU·天)** | 自我中心手部裁剪注入高位相机(直线/弧线/悬停);检测 ROC/延迟;外推 lead time;闭环:intrusion_predicted→CAC 窗口+VVS 预挂回放 | 检出 P/R ≥0.7、lead ≥0.5s、误报 <2/episode(A97);干扰轴回放 +≥1pp;失败→仅检测不预判→关断 |
| E102 | **意图-身体-轨迹矩阵(0 GPU·天)** | 8 teaser 家庭×{接地/pivot 辅助/干扰预判}空白矩阵;与 HINT/GUIDER 2.0/Dubot/HumanoidDojo 差异表;进 I-49 | 识别 ≥2 个有外部锚的系统层空白;差异表明确「HRI 意图 vs 任务意图」「动力学 WBC vs 姿势辅助」分工;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 追加条款:①pivot/下半身动作在桌面任务的允许性与稳定性条款;②reset() 窗口时长限制;③人为干扰触发协议(时机/方式/相机可见性) | 输出 TIG/PWA/HIP 开/关判定;任何禁止表述→对应件退离线或关断 |
| 继承 | E86–E98/E78–E85 | R30 的 E95–E98(VVS/VIM/重试/矩阵)与更早实验继续 | 按原闸门;R31 不重复 |

> E99–E102 合计 **0.55 GPU·天**;与 R27–R30 在飞实验共享基建(≤3B VLM 共驻、异步线程框架、回放注毒工具);TIG 全量在 E99+E82 双门后;PWA 在 E100+E82 双门后;HIP 在 E101+E82 双门后。

## 8. 风险登记簿 v31(增量,继承 R30)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-TIG-1 接地错误:错锚导致 VVS/I-56 全线误检** | 比不接地更糟 | c<τ 降级链(定义 30);两高位相机互证;E99 实例化对比门;退「仅锚单问题」→「仅 ℓ 直传」→关断 |
| **R-TIG-2 reset 窗口受限** | TIG 不可行 | E82 条款②先行裁定;若受限→预计算缓存(32 任务指令先验+首帧快速锚)或退离线 |
| **R-PWA-1 demo 域差:裕度地图与评测姿势失配** | QP 解无效或过保守 | demo 全 32 任务覆盖;在线 m_min 由滑动分位数自标定;稳定性代理硬约束;退「仅检测」 |
| **R-PWA-2 与宿主低层冲突:pivot 修正被低层拒绝/震荡** | 姿势抖动 | ‖Δq‖∞≤δ 连续性约束;与 R29 SPG compose 单出口;HIL-T 台账 pwa_ms/抖动列 |
| **R-HIP-1 合成谱型失配** | 真实干扰漏检/误报打断执行 | P2 定级;置信门控+一次性事件;接触后交棒 VIM(检测兜底);退「仅检测不预判」 |
| **R-OPT-1 投影过强吃掉策略意图** | 动作被过度修正 | C17 分位数监控;ε_proj 超阈→重采样而非硬压;消融 λ |
| **R-SRS-2 停时公式 EV 自证**(继承 R-SRS-1 结构) | 提交过早/过晚 | 4 周预测-实测校准;阈值保守化 |
| **R-RULE-1 合规性(继承+扩展)** | pivot/reset/预判被判违规 | E82 人工精读唯一裁定;三件默认关;只读模式(检测/查表不写动作)可先行 |
| **R-HEAD-1 teaser 指标合成(维持,证据增至六项)** | 校准失真 | F257 六项证据;teaser 罚项维持 |
| **R-VER/POS/RSM/AOM/ETS/CIA(R26–R30 继承)** | 继承不变 | 继承不变;I-68/I-69/I-70 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-67**:R1–R30 明细继承;**I-68/I-69/I-70 本轮新增**;I-66/I-65/I-64/I-63/I-62/I-60/I-56/I-49 为升级/接线不重复计数;**方法 3 OPT** 为方法件(SRS 增提交停时项),不占清单计数。
- **计数**:活跃 **58**(P0 19 / P1 36 / P2 3);冻结 **2**(I-22/I-27);新增弃用 8 条(端到端 WBC/loco-manip RL、力矩级全身 MPC/1kHz 回路、意图替换动作头/重训意图编码器、心理理论式人类建模、每 chunk 全身 IK 重解/iLQR 重规划、每帧接地/>3B 接地模型、HIP 重量级人体姿态估计、HumanCOIN 式意图数据自训)。
- **已知项当前状态**(一行):I-68 TIG=reset 窗口接地+G schema+三接线+降级链+单开关;I-69 PWA=可达模型+reach_fail 事件+pivot-QP+单出口 compose+单开关;I-70 HIP=异步检测+外推+置信门+一次性事件+交棒协议+单开关;OPT=投影 QP(C17)+CAC 窗口预算+提交停时;I-66 VVS=问题库实例化(吃 G);I-65 SPG=ρ_eff+pivot_fix 可选输入;I-60 ETS=事件源+2;I-62 CIA=C1–C18;I-64 RSM=谓词接地化;I-63 AOM=存 G 与接地置信;I-49 报告=+意图-身体-轨迹矩阵;其余维持 R30 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-68 TIG 任务意图接地器(P1,本轮新增)**
- **动机**:P-99(语言指令直进策略,视觉捷径支配动作;干扰物/背景/未见物品三轴的公共病理);F254(官方指令含颜色/顺序/相对位置/工具/动态五类细粒度约束)、F256(未见物品轴语言描述唯一通道)、F260(HINT 病理背书;GUIDER 2.0 置信门控范式)。
- **差异**:相对 HINT(2609.02653:训练意图初始人化层,改模型),TIG 是**推理时接地组件,零训练、单模型条款天然合规**;相对 GUIDER 2.0(2611.39597:操作者意图推断),TIG 是**任务意图**(指令→本 episode 规格),人类侧预判单列为 I-70;相对 VLA 内部隐式语言条件,显式 G 可被 VVS/RSM/I-56 三个存量件消费——一次接地、三处收益;相对 R30 VVS 原问题库(泛化问题),实例化问题直接修 R-VVS-1 域偏移风险。
- **可行性**:原料全部官方自带(指令+4 相机,F243/F258);reset() 是 API 原生一次性窗口(F243 policy_reset 路由);≤3B VLM 与 VVS 共驻(R30 已计价);单开关+降级链。
- **资源**:E99 0.25 GPU·天;无新数据(32 官方指令公开,F254);无新增常驻显存。
- **步骤**:D24 schema/审计→E99 实例化对比→E82 裁定(reset 窗口条款)→默认关/双门后开→与 VVS/RSM/I-56 联调→HIL-T 压测。
- **风险**:R-TIG-1/2;R-RULE-1;退路链:仅锚单问题→仅 ℓ 直传→关断(回 R30 栈)。

**I-69 PWA 工作域姿势辅助(P1,本轮新增)**
- **动机**:P-100(pivot[7] 休眠,头部 VLA 静态姿势先验,够不着/抓角差时臂内硬凑);F258(全身执行通道唯一=pivot[7])、F259(WBC 族动力学级不可用)、F257(插入/工具类任务垫底)、F254(32 任务 demo 提供 (pivot,ee) 数据)。
- **差异**:相对 WBC 族(HumanoidDojo/Motion2Force/MuscleMan 等 F259:动力学级、需力传感/移动/1kHz),PWA 是**位置级、事件触发、QP 求解的姿势辅助**;相对 R29 SPG(启发式姿势调节),PWA 给出**可达性最优的 Δq**(QP 目标即 reach_error);相对每 chunk 全身 IK(弃用),相位边界+事件触发使计算 ≤5 次/episode;相对臂内重试,命题 84 保证可达集单调扩展。
- **可行性**:G1 URDF 公开+FK 确定性;demo 数据集公开(F254);OSQP 级求解 <5ms;与 R29 SPG compose 单出口;关断=R29 逐位一致。
- **资源**:E100 0.15 GPU·天;纯 CPU;无新模型。
- **步骤**:D25 可达模型/审计→E100 QP 验证→E82 裁定(pivot 条款)→默认关/双门后开→与 SPG/ETS 联调→HIL-T。
- **风险**:R-PWA-1/2;退路链:仅 waist 1–2 维→仅 reach_fail 检测→关断。

**I-70 HIP 干扰意图预判(P2,本轮新增)**
- **动机**:P-101(R30 VIM 只能事后检测,干扰轴缺预判窗口);F244(人为干扰轴 2 次/任务)、F260(GUIDER 2.0 切换感知+置信门控范式)、F243(高位相机可见人手入画)。
- **差异**:相对 VIM(R30:扰动发生后),HIP 在 lead time 内给预算重分配窗口;相对 GUIDER 2.0(移动操作中的操作者意图),HIP 是**对抗性第三方**(干扰者)意图,且零训练轻量检测;相对 SocialCoAct 类共操作(F260),UniBot 干扰轴是干扰不是协作——目标函数相反;接触后交棒 VIM,预判与检测职责清晰。
- **可行性**:轻量手部检测成熟;异步线程复用 VVS 框架(R30);合成注入验证方案明确;无真值数据是主要短板 → P2。
- **资源**:E101 0.15 GPU·天;+轻量检测线程(CPU/GPU 均可);公开自我中心数据。
- **步骤**:D26 合成审计→E101 ROC/闭环→E82 裁定(干扰协议条款)→默认关/双门后开→与 CAC/VVS/VIM 联调→HIL-T。
- **风险**:R-HIP-1;R-RULE-1;退路链:仅检测不预判→关断。

**方法 3:OPT 最优控制三落点(不占计数)**
- **动机**:F261(Dubot 证明 VLA-MPC 混合活跃但通道不匹配)、F256(早提交 tie-break)、P-98 延续(评测统计→决策)。
- **差异**:相对高频 MPC(1kHz 回路),三落点全部推理时毫秒级;相对 R30 SRS(统计层),提交停时把统计升级为决策;相对 R29 CAC(启发式预算),窗口预算给了控制论形式。
- **可行性**:纯数学+封闭形式投影;0 GPU 增量(E102 仅表格)。
- **资源**:D27 账本 0 GPU·天。
- **步骤**:D27→E102 差异表→E93 校准。
- **风险**:R-OPT-1;R-SRS-2;退路:TCE-2 原样→投影退 clip。

### 9.3 升级/修剪(不占新项)

- **I-60 ETS**:事件源+2(`reach_fail`/`intrusion_predicted`);reach_fail→RSM 复查+pwa.solve;intrusion_predicted→CAC 窗口+VVS 预挂;不重复计数。
- **I-62 CIA**:C1–C16(R30)+C17(投影可行性)/C18(接地健全性);并入 E85 回归;不重复计数。
- **I-66 VVS**:问题库由 G 实例化(修 R-VVS-1);c<τ 降级回原问题库;不重复计数。
- **I-65 SPG**:输入增 pivot_fix(PWA 单出口 compose);关断=R29;不重复计数。
- **I-64 RSM**:相位谓词接地化(锚可见性进 enter 条件);不重复计数。
- **I-56 TVS**:打分+goal_consistency 项(η 消融);不重复计数。
- **I-63 AOM**:存 G/接地置信/预判-结局(episode 内);跨 episode 维持弃用;不重复计数。
- **I-49 报告**:增「意图-身体-轨迹矩阵+与 HINT/GUIDER/Dubot/HumanoidDojo 差异表+六项合成证据」节;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用**:端到端 WBC/loco-manip RL、力矩级全身 MPC/1kHz 回路、意图替换动作头/重训意图编码器、心理理论式人类建模、每 chunk 全身 IK 重解/iLQR 重规划、每帧接地/>3B 接地模型、HIP 重量级人体姿态估计、HumanCOIN 式意图数据自训;**维持弃用**:字面 IMU/外置传感、IMU 导航/SLAM、VQA 当主策略、chunk 级 critic 主裁判、每帧 VQA 查询、>7B 验证器、单任务专用 critic、堆 trial/过拟合噪声、字面 ROS 2、FAME 力矩反推、学习式全身平衡/MPC 主动支撑、ANCHOR LLM executive、桌面全基底导航、更大 VLA/新基座、单任务微调、步骤分过度优化、teaser 校准、LLM 规划器、四足运动控制、恒定 N、纯 sim 端到端 RL、跨 episode 在线更新、评测期 agent 式测试时优化、骨干级自监督再预训、裸 2D 数据增广、边缘模型全套重训、评测期规划器调用。

## 10. 本轮结论

**一句话押注**:R30 VER-H 全保留、R31 叠加 **WIO-H 意图×身体×轨迹动作层级**;本轮最值得押注的新增点是 **I-68 TIG 任务意图接地器(P1)**——它是三个灵感词中唯一同时修三处存量的:HINT(2609.02653)点名的视觉捷径病理(F260)正是干扰物/背景/未见物品三轴的公共失败机理,零训练 ≤3B VLM 在官方 API 原生的 reset() 窗口(F243/F258)把 32 条公开指令(F254)接地为目标规格 G,一次接地喂三个存量件(VVS 问题实例化修 R-VVS-1、I-56 目标一致性、RSM 谓词锚定),而接地失败有 τ 门无痕降级;配套 **I-69 PWA(P1)** 把「全身控制」压到唯一合法执行面 pivot[7](F258)上的可达性 QP(F259 证明动力学级 WBC 全部不可用、此缝隙无人占据),**I-70 HIP(P2)** 给干扰轴补预判窗口,**方法 3 OPT** 把最优控制压到投影 QP/算力分配/提交停时三个推理时落点(F261/F256)。榜单解剖补刀:8 家庭无任务意图接地层,且 teaser 合成性证据增至六项(F257)——本轮 0.55 GPU·天 全部押在 E99–E101 三个可证伪回放上。
<!-- ARTIFACT:END -->
