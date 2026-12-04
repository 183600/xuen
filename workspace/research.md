<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B11（灵感循环 · 交互设计 / 避障控制 / 持续学习）

**本轮随机灵感词**：交互设计、避障控制、持续学习

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，Unitree G1，32 项真机桌面任务，五类泛化场景）理解；不是 Telegram 上的 UniBot 交易机器人。本轮为灵感循环新实例的第 1 轮，但研究状态跨实例连续，顺延编号 UB-B11；承接 UB-B10（IntentBT-Fusion），开启「DISC（Disturbance-Interaction × Semantic-safety × Continual expansion）」子线。

**本轮定位与继承关系**：B10 把「意图识别 / 传感器融合 / 行为树」接成了感知-认知-行动闭环；B11 不再加新的大模型，而是补三个 B10 尚未闭环的缺口：①B10 的 I3 只判断「人因意图三类」，但官方任务页的 human_1/human_4 注解显示，人为干扰的真实内容是**移动/拿走物体、把已完成动作复原、移动架子/底座**——这是**非单调任务状态**，不是单纯的「人挡路」；②B10 的安全投影是通用 OTG/clip，未区分「任务允许的接触」与「禁止碰撞」，对插网线、拉拉链、叠毛巾这类接触密集任务是过度约束；③B10 的飞轮是单轮数据选择 + TIES，缺少跨轮**抗遗忘**与**共享适配器**的持续学习协议。三个灵感词正好对应：交互设计→扰动事件语法与交互协议（DIP）+ 接口协同设计（IIC）；避障控制→语义接触感知 CBF（SC-CBF）；持续学习→共享适配器持续技能扩展（CSE）。另加两个支撑点：PerturbBench-32（扰动/恢复基准）与步骤状态监视器（SSM，把官方 100 分步骤分直接变成可观测、可恢复的任务状态）。

**本轮实时核实（检索日期 2026-12-04；live 抓取，HTTP 状态诚实登记）**：

- **F-B1101（接口 v2，重大更新）**：提交仓库 README 已不是早期版本。`obs_delta_indices` 同时决定「发送哪些观测」与「每路观测的时间堆叠偏移」——键不声明就不发送；偏移必须 ≤0、严格递增，可非连续跳帧（示例 `[-10,-5,-2,0]`）；只有声明的键会过网。`image_resize` 由评测端在发送前 `cv2.resize`，策略直接收到目标分辨率。图像经 msgpack + JPEG(q=95, 4:4:4) 传输。`control_space` 为 `joint` 或 `ee`，二者互斥；`action_chunk_size ≥1`；策略类三成员（metadata/get_action/reset）不变。评测在 **N 台真机**上随机顺序进行，必须暴露从 8765 起的 **N 个连续端口**；允许多端口共享一个模型，但要求**并发请求不互相阻塞**、**每端口 reset/历史状态严格隔离**。可信度条款：逐步记录每步延迟、延迟变异性与动作统计规律。来源：raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（live 全文）；GitHub API commit `edd0a1c`（2026-08-21，message 明确 “observation-based frame-skipping stacking, image scaling at the test end, serialization”）。
- **F-B1102（32 任务与评分步骤首次拿到）**：挑战赛页面内嵌 32 个 slug，`tasks_v2/<slug>/info.json` 给出 task_id、难度、中英文名、描述、评分步骤（每条分值，合计 100）、5 个示例 episode，以及 `generalization` 注解（`unseen_object_3`、`human_1_note`、`human_4_note`）。任务从 T01 挂杯子、T05 拔网线、T12 开锁、T16 叠毛巾、T24 传送带分拣、T31 整理文具袋、T32 针管转移液体，到 T09 工具箱收纳、T14 倒药、T18 收拾书包、T23 球拍收纳等。人类干扰注解不是「推/拍/挡」的泛化描述，而是具体状态扰动：如 T12 “中途把锁拿走”、T14 “拧开盖子之后拧动回来”、T16 “将叠完的毛巾翻开”、T18 “把书包向左移动”、T19 “拉上拉链之后拉开”、T24 “可乐快到了然后放回传送带起点”、T27 “叠了第二个之后拿下第二个”、T28 “把黄色盒子的耳机向前移动”。来源：unibot.unitree.com/challenges.html + tasks_v2/*/info.json（webfetch live 全文，32/32 已抓取）。
- **F-B1103（榜单未公开，头部情报不可核实）**：leaderboard.html / runs.html 均显示「即将发布 Coming Soon」，且页面内联脚本明确：表格是**随机生成的占位行**，仅用于在遮罩后形成模糊背景；排名/成功率/步骤分并非真实数据。因此用户侧「榜首 <30%」只能作为**先验情报**，不能作为官方事实；本轮无法分析榜单头部方案。来源：unibot.unitree.com/leaderboard.html、/runs.html（live）。
- **F-B1104（32 个 per-task 数据集公开；立体相机确认）**：HF collection `unitreerobotics/unibot-v1-challenge-dataset` 公开 32 个 `G1_Dex1_<Task>` 数据集，总计 **33,276 episodes**，30 fps，4 路 480×640 AV1 视频：`head_stereo_left`、`head_stereo_right`、`wrist_left`、`wrist_right`；含 arm/gripper/lower_body/EE pose 等 state 与 action。汇总集 `unibot-v1-challenge` 仍 401（gated），但 per-task 数据已足够训练/回放。head 两路是**立体对**（数据集键名直接写明），所以接口虽无 depth 通道，客户端 SGBM/立体匹配是合法且可行的「免费深度」。来源：huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset；huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup（meta/info.json live）。
- **F-B1105（官方模型与微调栈）**：UnifoLM-WLA-1.0 为 6B 通用人形基础模型，约 2,500 小时真机数据、单模型 64 任务，支持二指夹爪与多种五指手；WLA-1.0-Base 权重、微调代码、LoRA 微调代码已开源（Apache-2.0）；ER-1 / ER-Flow 为 4.4B 级具身推理/动态区域预测模型。官方数据集、WLA、ER 构成可复现的 baseline 栈。来源：github.com/unitreerobotics/unifolm-wla（README live）；unigen-x.github.io/unifolm-wla.github.io（live）。
- **F-B1106（赛事口径）**：2026-07-10 官方发布：DAPTO 2 挑战套任务集、32 项真实桌面任务、32,000 演示样本、169 小时、五类泛化（位置变化、干扰物、背景差异、未见物品、人为干扰）、平均成功率 + 平均步骤分；单一策略完成全部 32 项，禁止逐任务单独调优后组合。来源：tech.ifeng.com/c/8ueO0H1KMK7、finance.sina.com.cn（2026-07-10，2026-12-04 复抓）。
- **F-B1107（公开社区方案与同类冠军经验）**：公开 fork 中可核实到 ACT/SmolVLA/π0.5 基线：常见 3 路 224×224 RGB（head + 两腕）、joint 控制、32 步 chunk、LeRobot 适配；部分方案只取最新一帧、裁剪状态维度、pivot 置零。另有公开整理的 BEHAVIOR-1K 冠军工程报告（同类长程挑战赛，公开成绩 26%），其有效经验包括：任务阶段预测 + 投票迟滞、chunk 重叠/软 inpainting、接触/夹爪事件附近禁用动作压缩、显式恢复规则、全量多任务训练后再专业化、每个 episode 重置全部时序状态、按失败类别评估。来源：github.com/khanhthanhdev/unibot_submission（behaviour_report.md、configs、runbook）、github.com/caiyueliang/unibot_submission（pi0.5/LeRobot 适配文档）。注意：这些是公开社区基线，不是 UniBot 榜单头部。
- **F-B1108（访问限制诚实登记）**：unibot.unitree.com 直连有时返回 HTTP 567（风控/限流）；webfetch 可拿到 challenges/tasks_v2 内容。参赛手册为飞书 docx（JS 渲染），本轮未能抽取正文；规则细节以 README + 页面为准。Feishu 链接在 challenges.html 中给出（Uz7OdFBcDoqP1dxgH62cHW1CnMh、ZNHIdaGx0oPOlBxNVxkcswqqnnh）。
- **F-B1109（数量口径差异）**：官方页面写 32,000 episodes / 169h；HF collection 实际汇总 33,276 episodes。差异可能来自口径/后续补充；训练与回放应以每个数据集 `meta/info.json` 的 `total_episodes` 为准，不能只看 HF 页面预览行数（预览有时只显示子集）。
- **F-B1110（任务难度结构）**：32 项并非纯抓放：T24 传送带动态分拣、T32 针管液体转移、T16 叠毛巾、T18/T23/T31 拉链/装包、T05/T26 网线插拔、T12 开锁、T14 倒药、T09 工具箱锁扣、T28 耳机装入充电盒。难度覆盖动态目标、接触密集插入、可变形物、铰接物、液体、双手协调——这决定了「避障」不能是简单的「远离一切」，而必须是「语义接触感知」；也决定了「持续学习」不能只靠静态演示复制。

**继承修正（诚实登记）**：
1. **「无深度」要改写为「无 depth 通道，但有立体对」**：B6 起一直把无深度作为硬约束；本轮确认 head_stereo_left/right 是立体对，SGBM 伪深度合法。B10 融合总线的立体/深度通道从「可能可行」升级为「有明确数据依据」。
2. **「榜首 <30%」降级为用户侧先验**：官方榜单/runs 未公开，且是随机占位；不能引用为事实，也不能据此反推头部方案。B11 的竞争分析改为「官方模型 + 公开数据 + 公开 fork + 同类 BEHAVIOR 冠军经验」四条可核实线索。
3. **数据集不是「全 gated」**：B10 记录汇总集 401；本轮发现 32 个 per-task 数据集公开、共 33,276 episodes。持续学习的数据基础比之前判断好得多。
4. **README 已升级到 v2**：观测选择、跳帧堆叠、评测端 resize、N 端口并发、JPEG/msgpack 都是新事实；B10 的接口结论需要按 v2 更新。
5. **B10 的 I3 人因三类不够**：官方 human_1/human_4 是对象状态事件与动作复原；B11 把 L3 从「意图分类」升级为「事件语法 + 受影响步骤 + 恢复协议」。
6. **B10 的通用安全投影需要语义化**：接触密集任务不能用「禁止一切接触」的 CBF；必须由 TaskSpec/BT 给出 allowed-contact 集。

**三个灵感词的转译**：

- **交互设计 → 双层**：
  - **人机层（DIP，Disturbance Interaction Protocol）**：把人为干扰建模为事件 `e ∈ {MOVE(obj), REMOVE(obj), UNDO(step), MOVE_ENV(rack/box/socket), MOVE_BASE, OCCLUDE}`；检测「非机器人动作导致的状态变化」；归因「人 vs 自身接触滑移 vs 传感器噪声」；按「Hold → Attribute → Re-localize/Re-plan → Resume」四相协议恢复；恢复动作 OTG 平滑，避免突变。与 B10 的 I3 三类意图相比，DIP 回答的是「**到底什么变了、哪一步被撤销了、从哪一步续**」，而不是「人想干什么」。
  - **接口层（IIC，Interaction Interface Co-design）**：把 metadata 当成设计空间——声明哪些观测、跳帧堆叠、评测端 resize、chunk 大小、joint/ee；在 N 端口并发下做 per-session 状态隔离、微批处理、延迟整形、动作平滑。目标是降低 p95 延迟与抖动、避免动作统计异常，同时不牺牲成功率。
- **避障控制 → SC-CBF（Semantic Contact-aware CBF）**：用 head 立体对做 2.5D 障碍图；用 TaskSpec/BT 的相位给出 allowed-contact 集（目标物、桌面支撑、工具）与 forbidden 集（人手、干扰物、另一只臂、桌沿）；对 forbidden 集做 chunk 级离散 CBF（T_a=8 全部约束），对人手加相对速度障碍；对 allowed 接触改用柔顺/阻抗，而不是硬避。这样既避免撞人手/干扰物，又不把插网线、拉拉链、叠毛巾这类必须接触的任务挡死。
- **持续学习 → CSE（Continual Skill Expansion）**：单 backbone（WLA-1.0 或 π0.5/SmolVLA）+ **一个共享 LoRA**（不是每任务一个 adapter，避免违反「单模型/禁止逐任务调优」）；跨轮维护 anchor replay、正交/蒸馏约束、扰动课程、评测门禁；每轮只更新 LoRA + 小头，base 冻结；失败/扰动数据进入 recovery 课程。另设「部署期案例记忆」为可选、默认关闭，避免 reset 语义与合规风险。

**直觉与动机**：

1. **官方 human_1/human_4 注解是本轮最重要的信息**。它证明人为干扰的主战场是「非单调任务状态」：人会把物体移走、把盖子拧回去、把拉链拉开、把叠好的毛巾翻开。一个只会「从当前帧预测下一段动作」的 VLA，会把「已完成的步骤」当成「已完成」，或者继续追一个已经移动的目标；它不会主动检查「刚才那一步是不是被撤销了」。谁能把**步骤状态**做成可观测、可回滚、可续接的，谁就能在人为干扰场景拿到结构性优势。
2. **步骤分是 100 分制，且 2–5 个得分点**。这意味着「做完一步」本身就有分；恢复时最重要的不是「把整段重做」，而是「保住已完成步骤、只重做被撤销/受影响步骤」。SSM（步骤状态监视器）把官方评分点变成 BT 的条件真值，是步骤分最直接的杠杆。
3. **立体对是官方递过来的免费深度**。数据集键名 head_stereo_left/right 已经说明一切；SGBM 在桌面尺度足够用。所有竞争者信号集相同，谁先把「立体伪深度 + 人手检测 + 本体残差」做成语义安全层，谁就在干扰物/人为干扰两个场景拿到优势。
4. **接触密集任务要求「避障」语义化**。如果 CBF 把目标物也当障碍，插网线、拉拉链、叠毛巾会直接失败；如果完全不避，又会撞人手/干扰物。正确做法是 TaskSpec/BT 给出 allowed-contact 集，CBF 只拦 forbidden 集；接触相用柔顺控制而不是硬停。
5. **接口本身就是分数的一部分**。README 明确记录每步延迟、延迟变异性、动作统计规律，并纳入可信度评估；N 端口并发还要求状态隔离。把观测选择/resize/跳帧/chunk/端口/平滑做好，可能比换一个更大的模型更划算，而且零模型风险。
6. **数据基础足以做持续学习**。33,276 episodes、32 任务、169 小时公开数据；WLA-1.0 有 LoRA 微调代码；公开 fork 已经在跑 ACT/SmolVLA/π0.5。跨轮持续学习的瓶颈不是数据，而是**抗遗忘、合规、门禁**；所以 CSE 必须是「共享适配器 + replay + 蒸馏 + 门禁」，而不是每任务一个模型。
7. **榜单不公开反而给了「模型无关 wrapper」机会**。不能抄头部 trick，就做一层能套在任何 base 上的扰动恢复 + 语义安全 + 步骤监视 + 接口优化；base 越强，wrapper 的边际收益可能越小，但在 <30% 的现实成功率下，恢复/安全/步骤分的边际收益大概率仍然很大。

**关键洞见**：
- **A-B1101（DIP）**：扰动事件语法（6 类）+ 非单调步骤状态 + 四相恢复协议；核心不是「识别人的意图」，而是「识别状态变化、定位受影响步骤、从正确步骤续接」。全部符号/小头，客户端实现，单权重不变。
- **A-B1102（SC-CBF）**：allowed/forbidden 接触集 + 立体 2.5D 障碍图 + chunk 级离散 CBF + 人手速度障碍 + 双臂自碰撞；把 B8 的通用安全投影升级为「知道什么能碰、什么不能碰」的语义安全层。
- **A-B1103（CSE）**：一个共享 LoRA + anchor replay + 正交/蒸馏 + 扰动课程 + 门禁；跨轮持续学习，不搞每任务 adapter，不搞在线梯度，不碰单模型红线。
- **A-B1104（IIC）**：观测选择/跳帧/resize/chunk/端口/平滑的联合设计；把延迟、抖动、动作规律变成可优化目标；per-session 状态隔离是 N 端口并发的硬要求。
- **A-B1105（PerturbBench-32）**：6 类事件 × 3 严重度 × 8 代表任务的扰动/恢复基准与数据引擎；把「人为干扰」变成可复现的评测与课程，而不是一次性 demo。
- **A-B1106（SSM）**：把官方 score_steps 解析成任务状态机；每步有证据谓词与完成/回退检测；BT 直接读 `c_t` 决定「跳过/重做/恢复」。这是步骤分的「账本」。
- **A-B1107（模型无关 wrapper）**：DIP/SC-CBF/SSM/IIC 都是 policy class 内的客户端组件，可套在 WLA-1.0、π0.5、SmolVLA 等不同 base 上；不参与「base 模型军备竞赛」，而是提高任何 base 的长程鲁棒性。

**本轮最大风险：R-B1101（扰动误判 × 安全过滤过度保守 → 任务停滞/步骤分下降）**。具体有三种失败模式：①人手只是路过，DIP 误判为干扰 → 过度 Yield，浪费步骤分；②人手移动了目标物，DIP 漏检 → 继续追旧目标，撞干扰物或放错位置；③SC-CBF 把目标物/工具当障碍，或接触相误触发 barrier → 插网线/拉拉链被挡死。缓解：双阈值（暂停阈值 vs 继续阈值）+ 两帧确认 + 接触状态门控 + allowed-contact 集 + 误判回退到 nominal policy + 干预有界（最多 1 次重试/退避）+ 离线门禁（干净场景成功率不得掉 >0.5pt，扰动场景恢复率 ≥60% 才转正）。若门禁不过，DIP/SC-CBF 降级为「只记录不干预」或只保留安全急停。

**子轮预告与灵感词预案**：①若出现「规划/长程/记忆/任务图」→ 深化 SSM + Task-Graph/BT 的步骤级重规划；②若出现「力控/柔顺/装配/接触」→ 深化 SC-CBF 的接触相阻抗与插入策略；③若出现「多机/并发/部署/延迟」→ 深化 IIC 的 N 端口共享后端与延迟整形；④若出现「世界模型/预测/动态」→ 用 ER-Flow 动态区域预测人手/传送带目标，做预测式避障与拦截；⑤若出现「强化学习/在线适应」→ 只做离线 RL/适配器，不做评测期在线梯度。

**结尾一句话**：本轮最值得押注的创新点是「**DIP 扰动事件语法 × SC-CBF 语义接触感知避障**」——官方 human_1/human_4 注解证明人为干扰是对象状态扰动与动作复原，DIP 把 B10 的意图/行为树从「反应式恢复」升级为「可归因、可回滚、可续接」的交互协议；SC-CBF 用立体伪深度与 allowed/forbidden 接触集，把 B8 的通用安全投影升级为「该避的避、该碰的碰」的语义安全层；二者共同套在任意 base 上，直接针对人为干扰与干扰物两个最难的泛化轴。CSE 作为跨轮持续学习底座跟进，但本轮不押它做主投注。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B11 产物：DISC —— 扰动交互 × 语义安全 × 持续扩展

> 本轮为 UB-B10（IntentBT-Fusion）之后的增量轮。B10 的骨架全部保留；本轮新增/升级 6 个点（IP-B1101…IP-B1106），修剪 10 项，不推倒重来。所有「事实」均标注来源与检索日期 2026-12-04；未能核实的内容明确标注为「先验/推断」。

## 0. 本轮增量与持续迭代创新点清单

### 0.1 新增核心点（按优先级）

#### IP-B1101 扰动事件语法与交互协议（DIP, Disturbance Interaction Protocol）

- **一句话**：把人为干扰从「人因意图分类」升级为「事件类型 + 受影响步骤 + 非单调状态回滚 + 四相恢复协议」；全部在客户端以符号/小头实现，单权重不变。
- **动机**：官方 `human_1_note` / `human_4_note` 明确给出对象状态扰动与动作复原（移动/拿走物体、把盖子拧回、把拉链拉开、把叠好的毛巾翻开、把可乐放回传送带起点），不是「人挡路」的泛化描述。B10 的 I3 只分三类人因意图，无法回答「哪一步被撤销、从哪一步续」；纯 VLA 的时序策略默认任务单调前进，遇到 undo 会继续做下一步或重复已完成步骤。
- **与 B10/B9 的差异**：B10 IP-B1001 是意图三层栈（L1 运动基元 / L2 技能 / L3 人因意图），IP-B1006 是归因；DIP 把 L3 替换为**事件语法层**，新增 `event → step` 影响矩阵、`UNDO` 回滚检测、恢复动作映射表、交互协议 FSM（Hold→Attribute→Re-localize/Re-plan→Resume）和「干预有界」策略。不是新模型，是 B10 融合总线上的符号层 + 1M 级小头。
- **事件集**：`E = {MOVE(obj), REMOVE(obj), UNDO(step), MOVE_ENV(rack/box/socket), MOVE_BASE, OCCLUDE}`。六类覆盖官方 human_1/human_4 的可观察模式；`MOVE` 与 `REMOVE` 的区别是目标是否仍在工作空间；`UNDO` 是已完成步骤的谓词回退；`MOVE_ENV` 是支撑物/容器/插座整体位移；`MOVE_BASE` 是机器人底座被移动（官方有人为移动底座的注解）；`OCCLUDE` 是人手/身体遮挡关键区域。
- **检测特征**：物体跟踪残差 `r_i(t)=||o_i(t)-\hat o_i(t)||`（在机器人自身动作条件下的预测残差）、人手轨迹 `h(t)`、夹爪状态 `γ_t`、本体接触代理 `κ_t`（关节电流/力矩突变，若 API 无直接力通道则用视觉接触 + EE 残差）、步骤谓词 `P_k`、图像差分。规则先验 + 小分类器输出事件后验；两帧/100ms 确认 + 双阈值迟滞。
- **恢复映射**：`MOVE`→重定位目标并重试当前步；`REMOVE`→标记步骤不可达，保住已完成步骤分，转下一可行步或安全收尾；`UNDO(k)`→把 `c_k` 置 0，BT 重入第 k 步；`MOVE_ENV`→更新任务坐标系/容器位姿；`MOVE_BASE`→重定位底座并重算可达性；`OCCLUDE`→短时等待/预测，不误判为干扰。
- **可行性**：高。无需新传感器；立体对 + 本体 + 语言任务信息足够。规则可在 1.5–2 天完成；小头训练数据可由公开演示 + 规则标注 + 仿真扰动生成。风险是误判；用「只记录不干预」的 shadow 模式先跑。
- **资源**：1 名工程师 2 天；标注/仿真 1 天；CPU <1ms/次（规则），小头 <2ms；无额外 GPU 训练（可选 1 张 A100 半天）。
- **步骤**：①解析 32 个 `info.json` 的 `score_steps` 与 human 注解，建 `event → step` 矩阵；②实现规则检测器与迟滞；③实现协议 FSM 与 BT 恢复节点；④在公开演示上做 shadow 评估；⑤仿真/回放扰动做闭环；⑥门禁后转正。
- **风险**：误判/漏判、不可恢复事件、过度恢复导致二次破坏；缓解见 R-B1101、R-B1102。

#### IP-B1102 语义接触感知 CBF（SC-CBF, Semantic Contact-aware CBF）

- **一句话**：用 head 立体对生成 2.5D 障碍图，用 `TaskSpec/BT` 给出 allowed/forbidden 接触集，在 chunk 级做离散 CBF；该避的人手/干扰物硬避，该碰的目标物/工具/支撑面走柔顺接触，而不是「一律远离」。
- **动机**：B8 的安全投影是通用 OTG/clip，B10 的融合总线没有把「任务相位」接进安全约束。32 项任务里 T05/T26 插拔网线、T12 开锁、T16 叠毛巾、T18/T23/T31 拉拉链/装包、T32 针管转移液体都是接触密集任务；如果 CBF 把目标物也当障碍，会直接挡死；如果完全不避，会撞人手/干扰物。官方五类泛化中「干扰物」和「人为干扰」直接考这个。
- **与 B8/B10 的差异**：B8 是「障碍物集合 + 通用 CBF」；SC-CBF 新增：①`allowed-contact` 集（目标物、工具、桌面支撑、已抓取物）与 `forbidden` 集（人手、干扰物、另一只臂、桌沿、容器外壁）分离；②立体 SGBM 2.5D 障碍图 + 2cm 体素 + 机器人半径膨胀；③人手相对速度障碍与安全时域；④chunk 级离散 CBF（T_a=8 全约束），不是单步；⑤接触相阻抗/力限，不是硬停；⑥双臂自碰撞与共享工作空间约束。
- **可行性**：中高。立体对已确认（F-B1104）；SGBM 在 320×240 约 5–15ms（CPU），可每 chunk 跑一次；CBF-QP 变量为 7×2 关节或 6×2 EE，规模小。难点是立体标定/对齐、透明/反光物体深度缺失、人手检测；用腕部相机 + 本体 + 颜色/运动先验兜底。
- **资源**：1.5–2 天工程；CPU 2–5ms/chunk；可选 1 张 GPU 做人手/障碍检测；无需新硬件。
- **步骤**：①立体校正 + SGBM + 点云转 torso/EE 系；②体素地图与膨胀；③TaskSpec allowed/forbidden 集；④线性化 CBF-QP + 离散时域约束；⑤接触相阻抗与 fallback；⑥离线回放 + 仿真人手/干扰物测试；⑦门禁。
- **风险**：深度噪声/标定误差、透明物、过度保守、chunk 内无法中途急停（见 IIC）；缓解见 R-B1103、R-B1104。

#### IP-B1103 共享适配器持续技能扩展（CSE, Continual Skill Expansion）

- **一句话**：单 backbone 冻结 + 一个共享 LoRA + anchor replay + 正交/蒸馏 + 扰动课程 + 评测门禁；跨轮持续学习，不做每任务 adapter，不做评测期在线梯度。
- **动机**：公开 32 个 per-task 数据集、33,276 episodes、169h，WLA-1.0 有 LoRA 微调代码；B10 的飞轮只做单轮数据选择 + TIES，缺少跨轮抗遗忘。赛事要求「单一策略、禁止逐任务调优后组合」，所以不能走 per-task LoRA/adapter bank；但可以走「一个共享适配器 + 任务条件」。
- **与 B9/B10 的差异**：B9 OpenSkill-VLA 是技能库 + 数据飞轮；B10 IP-B1005 是融合感知训练；CSE 新增：①共享 LoRA（不是每任务一个）；②anchor replay 固定集；③对上一轮 LoRA 的正交约束 + 输出蒸馏；④扰动课程（6 事件 × 3 严重度）；⑤门禁（干净成功率、扰动恢复率、步骤准确率、延迟、动作平滑、碰撞率）；⑥失败驱动数据引擎（仿真 + 回放 + 规则扰动）。
- **可行性**：中。需要 8×A100 级算力；公开数据可先下 8–10 个代表任务做课程，再扩到 32。LoRA rank 16–32，训练 1–2 天/轮。最大风险是遗忘与合规；用门禁 + 回滚。
- **资源**：8×A100 1–2 天/轮；数据 0.5–1TB（先分层抽样 200–300GB）；仿真 8 任务 3–5 天；1–2 名工程师。
- **步骤**：①建 anchor 集（每任务 50–100 episode）；②共享 LoRA 训练脚本；③正交/蒸馏损失；④扰动课程数据；⑤门禁与回滚；⑥两轮增量验证。
- **风险**：灾难遗忘、过拟合、单模型红线、算力；缓解见 R-B1105、R-B1106。

#### IP-B1104 交互接口协同设计（IIC, Interaction Interface Co-design）

- **一句话**：把 `obs_delta_indices` / `image_resize` / `control_space` / `action_chunk_size` / N 端口 / 动作平滑当成联合设计空间，优化 p95 延迟、抖动、动作规律与状态隔离，同时不牺牲成功率。
- **动机**：README v2 明确记录每步延迟、延迟变异性与动作统计规律，并纳入可信度；N 端口要求并发不阻塞、每端口状态隔离。多数队伍只调模型，不调接口；这是零模型风险的分数杠杆。
- **与 B10 的差异**：B10 的「接口契约」只做了最小合规；IIC 新增：①观测子集/分辨率/跳帧堆叠的联合 sweep；②chunk 大小与安全反应性的权衡（chunk 内无法中途急停，T_a=8 在 30Hz 约 267ms）；③N 端口 `SessionRouter` + 每端口状态隔离 + 微批处理；④chunk 边界软 inpainting（用上一 chunk 尾部动作做条件，不重复执行）；⑤OTG/低通平滑与接触相例外；⑥契约测试（shape/dtype/token/reset/并发/超时）。
- **可行性**：高。纯工程；1–2 天可完成 baseline sweep；不需要重训。
- **资源**：1 名工程师 2 天；1 台带 GPU 的服务器；无额外数据。
- **步骤**：①实现配置化 metadata；②测 payload/延迟/抖动；③实现 SessionRouter 与 per-port state；④实现平滑与 chunk 条件；⑤并发压力测试；⑥选配置。
- **风险**：分辨率下降影响小物体、chunk 过大影响反应、网络抖动；缓解见 R-B1107。

#### IP-B1105 扰动基准与恢复数据引擎（PerturbBench-32 / DDE）

- **一句话**：用官方 32 任务的评分步骤与 human 注解，构建「6 事件 × 3 严重度 × 8 代表任务」的扰动基准与恢复数据引擎；仿真为主、真机回放为辅。
- **动机**：没有官方扰动演示；公开数据是干净演示；不建基准就无法证明 DIP/SC-CBF 有效，也无法做持续学习课程。
- **与 B10 的差异**：B10 的评测是干净场景 + 用户自建扰动；PerturbBench-32 把事件类型、受影响步骤、恢复目标、评分对齐，形成可复现的表格。
- **可行性**：中。8 个代表任务（T05 插网线、T12 开锁、T16 叠毛巾、T18 装书包、T24 传送带、T28 耳机盒、T31 文具袋、T32 针管）覆盖插入/铰接/可变形/动态/液体/双手；IsaacLab/MuJoCo 搭简化场景，真机回放做验证。
- **资源**：3–5 天；1–2 张 GPU；仿真资产可复用官方 `unitree_sim_isaaclab_usds`。
- **步骤**：①选任务与事件矩阵；②搭场景/脚本扰动；③采集成功/失败/恢复轨迹；④定义指标；⑤跑 DIP/SC-CBF/CSE 消融。
- **风险**：sim-real gap、场景搭建超时、评测过拟合；缓解见 R-B1108。

#### IP-B1106 步骤状态监视器（SSM, Step-State Monitor）

- **一句话**：把官方 `score_steps` 解析成每任务 2–5 个谓词，融合腕/头视觉、本体、ER-1 异步证据，输出 `c_t ∈ {0,1}^K` 与回退掩码 `u_t`；BT 直接读它决定跳过/重做/恢复。
- **动机**：官方 100 分制、2–5 个得分点，部分完成有分；人为干扰会撤销已完成步骤。B10 的 `progress_delta` 是通用进度，没对齐官方评分点；SSM 是步骤分的「账本」。
- **与 B10 的差异**：B10 IP-B1003 的 BT 用通用进度；SSM 用官方步骤谓词 + 回退检测 + 置信度 + 不可达标记；与 DIP 联动（UNDO 事件直接触发回退）。
- **可行性**：高。规则谓词为主，ER-1 只做异步复核；公开演示可校准；1 天可完成 32 任务的谓词表初稿。
- **资源**：1 名工程师 1–2 天；ER-1 已有；无额外训练。
- **步骤**：①解析 `score_steps` 生成 TaskSpec；②为每类步骤写谓词（抓取/放置/铰接/插入/堆叠/折叠/倾倒/动态）；③在公开演示上标定阈值；④实现状态机与迟滞；⑤接 BT/DIP；⑥评估步骤准确率与回退召回。
- **风险**：谓词不可观测、误完成/误回退；缓解见 R-B1109。

### 0.2 继承点状态表（持续迭代清单）

| 编号 | 点名 | 本轮状态 | 说明 |
|---|---|---|---|
| B10 IP-B1001 | 意图三层栈 I3 | **升级** | L1/L2 保留；L3 人因三类 → DIP 事件语法层；不再单独训练人因意图分类器 |
| B10 IP-B1002 | 置信门控融合总线 | **保留+扩展** | 新增立体深度、人手轨迹、任务相位证据通道；门控权重不变，新增事件证据通道 |
| B10 IP-B1003 | 行为树执行脚手架 | **保留+扩展** | 新增 DIP 恢复节点、SSM 条件、allowed-contact 相位；BT 仍是主执行器 |
| B10 IP-B1004 | 动作块预取/缓存 | **保留** | 与 IIC chunk 条件、SC-CBF chunk 过滤对接 |
| B10 IP-B1005 | 融合感知训练 | **保留** | 训练时加入扰动课程与 schema dropout（见 D-B1106） |
| B10 IP-B1006 | 人因归因 | **升级** | 从「人因意图」升级为「事件 + 受影响步骤」；归因仍用残差 + 时序 |
| B9 OpenSkill-VLA | 技能库/开放技能 | **保留** | 新增 recovery 技能（退回/等待/重定位/重抓） |
| B9 数据飞轮/TIES | 单轮数据选择 | **升级为 CSE** | 共享 LoRA + replay + 正交/蒸馏 + 门禁 |
| B9 ER-1 / ER-Flow | 具身推理/动态区域 | **保留+扩展** | ER-1 做 SSM 异步复核；ER-Flow 做人手/传送带动态区域预测 |
| B8 安全投影 | 通用 CBF/OTG | **升级为 SC-CBF** | allowed/forbidden 接触集；立体 2.5D；chunk 级离散 CBF |
| B7 技能先验/元学习 | 任务先验 | **保留** | TaskSpec 的 allowed-contact/步骤谓词作为结构化先验 |
| B6 立体/融合 | 多模态融合 | **修正** | 确认 head_stereo_left/right 为立体对；SGBM 合法 |
| B5 人形运动/平衡 | 运动控制 | **保留** | pivot/lower_body 用于避障重定向；不新增硬件 |
| B5 评测协议 | 分场景评测 | **保留+扩展** | 新增 PerturbBench-32 与并发/延迟压力测试 |

### 0.3 优先深化与修剪清单

**优先深化（本轮/下轮）**：
1. DIP + SSM 的 step/event 矩阵与恢复协议（最高杠杆，直接对应 human_1/human_4）。
2. SC-CBF 的 allowed/forbidden 接触集与立体 2.5D（对应干扰物 + 接触密集）。
3. IIC 的 chunk/延迟/端口/session 隔离（零模型风险，直接影响可信度）。
4. CSE 的共享 LoRA + 抗遗忘（跨轮底座，慢变量）。
5. PerturbBench-32 的 8 任务最小闭环（验证 DIP/SC-CBF）。

**修剪/暂缓（明确不做）**：
1. **每任务 LoRA/adapter bank**：违反「单一策略、禁止逐任务调优后组合」的风险太高；CSE 只做一个共享 LoRA。
2. **评测期在线梯度更新**：延迟、稳定性、可信度风险；持续学习只在轮间离线做。
3. **新增硬件传感**（力/触觉/额外相机）：接口与规则不允许，且数据/标定成本高；用视觉接触代理 + 本体。
4. **全 3D 重建/NeRF/高斯泼溅**：桌面尺度 2.5D 足够；重型 3D 延迟高、收益不确定。
5. **端到端学习 BT/符号层**：数据不足、可解释性差；BT 保持符号，VLA 保持神经。
6. **每轮全量重训 base**：算力/遗忘/合规风险；只更新共享 LoRA + 小头。
7. **跨 episode 持久记忆（默认关闭）**：可能与 `reset()` 语义/评测隔离冲突；只做 episode 内 BT 记忆。
8. **接触相激进动作压缩/平滑**：BEHAVIOR 冠军经验明确「接触/夹爪事件附近禁用压缩」；我们只做非接触相平滑。
9. **无差别避障**：会把目标物/工具当障碍；必须 allowed/forbidden 分离。
10. **依赖榜单/头部方案**：官方榜未公开且是随机占位；不抄、不猜、不引用为事实。

## 1. 事实核查与竞争分析

### 1.1 本轮事实表

| 编号 | 事实 | 来源（检索 2026-12-04） | 状态 |
|---|---|---|---|
| F-B1101 | README v2：`obs_delta_indices` 决定发送哪些观测 + 跳帧堆叠；`image_resize` 评测端缩放；msgpack+JPEG；`control_space` joint/ee；`action_chunk_size≥1`；N 端口 8765…；并发/状态隔离；延迟/动作规律纳入可信度 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md；GitHub commit `edd0a1c`（2026-08-21） | 已核实 |
| F-B1102 | 32 个任务 slug + `tasks_v2/<slug>/info.json`；每任务 2–5 个评分步骤、合计 100 分、5 个示例 episode；`human_1_note`/`human_4_note` 为对象移动/拿走/动作复原；`unseen_object_3` 为未见物体变体 | unibot.unitree.com/challenges.html；tasks_v2/*/info.json（32/32 webfetch） | 已核实 |
| F-B1103 | leaderboard/runs 显示「即将发布」；页面脚本明确表格为随机占位；官方榜单未公开 | unibot.unitree.com/leaderboard.html、/runs.html | 已核实 |
| F-B1104 | 32 个 per-task 数据集公开，合计 33,276 episodes，30fps，4 路 480×640：head_stereo_left/right + wrist_left/right；含 state/action；汇总集 401 gated；head 两路为立体对 | HF collection API；G1_Dex1_HangCup meta/info.json | 已核实 |
| F-B1105 | WLA-1.0 6B、~2,500h、单模型 64 任务；WLA-1.0-Base 权重 + LoRA 微调代码 Apache-2.0；ER-1/ER-Flow 4.4B 级 | github.com/unitreerobotics/unifolm-wla；unigen-x.github.io/unifolm-wla.github.io | 已核实 |
| F-B1106 | DAPTO 2：32 任务、32,000 演示、169h、五类泛化、平均成功率 + 平均步骤分、单一策略禁止逐任务调优 | tech.ifeng.com/c/8ueO0H1KMK7；finance.sina.com.cn（2026-07-10） | 已核实 |
| F-B1107 | 公开 fork：ACT/SmolVLA/π0.5 基线（常见 3 路 224×224、joint、32 步 chunk）；BEHAVIOR-1K 冠军工程报告 26%，含阶段投票、chunk 重叠、接触事件禁用压缩、恢复规则、全量多任务后专业化、每 episode 重置时序、失败分类评估 | github.com/khanhthanhdev/unibot_submission；github.com/caiyueliang/unibot_submission | 已核实（社区，非官方头部） |
| F-B1108 | 官网偶发 HTTP 567；webfetch 可拿任务页；飞书手册 JS 空壳未抽取正文 | 直连/webfetch 实测；challenges.html | 已核实（限制） |
| F-B1109 | 官方口径 32,000/169h；HF collection 33,276；以各数据集 `meta/info.json` 为准 | 官方新闻 + HF collection | 已核实（口径差异） |
| F-B1110 | 任务难度覆盖动态传送带、液体、可变形物、铰接、插入、双手；非纯抓放 | tasks_v2/*/info.json | 已核实 |

### 1.2 竞争分析与瓶颈（可核实范围内）

**官方榜单未公开**：无法识别头部队伍与真实成功率；页面脚本的随机占位说明「榜首 <30%」只能作为用户侧先验。可核实的头部线索只有：官方 WLA-1.0/ER 栈、公开 per-task 数据、公开 fork 基线、同类 BEHAVIOR-1K 冠军工程报告。因此本轮不做「抄头部 trick」，而是做「模型无关 wrapper + 工程杠杆」。

**公开基线画像**：ACT/SmolVLA/π0.5；常见 3 路 224×224（头 + 两腕）；joint 控制；32 步 chunk；只取最新帧；部分方案裁剪状态维度、pivot 置零；单任务或多任务混训。共同短板：①没有显式步骤状态/回退检测；②没有语义接触感知避障；③没有扰动恢复协议；④chunk 大、反应慢；⑤接口/延迟/状态隔离未优化；⑥训练只用干净演示，没有扰动课程。

**可能的头部画像（推断）**：WLA-1.0/π0.5/GR00T 级 VLA + 大规模多任务预训练 + 任务条件 + 动作 chunk + 一些阶段/恢复启发式。瓶颈：①非单调状态（人 undo）；②接触密集精度（无直接力觉）；③动态传送带/液体；④开放集物体/干扰物；⑤6B 模型 + 4 路高清的延迟；⑥部分完成/步骤分；⑦长尾数据；⑧sim-real gap。我们的 wrapper 正好打①③④⑤⑥，且不依赖 base 军备竞赛。

**为什么现在做**：①官方任务页第一次给出 human_1/human_4 的具体扰动内容（此前只有「人为干扰」四个字）；②立体对确认，SGBM 从「可能」变「可行」；③32 个 per-task 数据集公开，持续学习有数据；④WLA-1.0 LoRA 代码公开，单模型合规路径清晰；⑤榜单不公开，工程杠杆比模型军备更可控。

## 2. 设计含义与接口/数据要点

- **D-B1101（观测选择是接口杠杆）**：`obs_delta_indices` 键不声明就不发送；可以只发 3 路（head_left + 两腕）给 VLA，另发 head_right 给 SGBM（如果服务端允许同一连接多流）；或 4 路都发但 resize 到 240×320/160×160。需要实测 VLA 对分辨率的敏感度。
- **D-B1102（跳帧堆叠）**：`[-8,-4,0]` 在 30fps 是 0.27s 历史；对动态传送带/人手有用，但会增加 payload 与模型输入。VLA 训练时需要匹配同样的堆叠；否则用 `[0]` 最稳。建议 A/B：`[0]` vs `[-4,0]` vs `[-8,-4,0]`。
- **D-B1103（resize 在评测端）**：策略收到的是 resize 后图像，训练时也要同样 resize；不要在策略内再 resize（重复插值）。SGBM 用 head_right 原分辨率或 320×240，避免与 VLA 输入耦合。
- **D-B1104（chunk 与安全反应性）**：chunk 内评测端会执行完整个块，策略无法中途急停；T_a=8 @30Hz ≈267ms，是安全与延迟的折中；T_a=32 ≈1.07s，人为干扰场景风险高。默认 T_a=8；若 metadata 允许按 episode 调整，human 变体用 4。SC-CBF 对整块 8 步做约束，fallback 用安全块替换。
- **D-B1105（joint vs ee）**：`control_space` 互斥。joint 与公开数据/基线一致，默认；ee 让 CBF 直接在笛卡尔空间做，可能更适合避障/双手协调，但需要 IK/可达性校验。建议离线训练双头，评测默认 joint，ee 作为 e-B112 消融。
- **D-B1106（数据集 schema 是 API 超集）**：数据集含 torso/d435/EE-in-torso/waist/pivot 等，API 只暴露子集；训练若用 API 没有的键，部署会分布外。规则：只训练 API 可得的键，或对缺失键做 modality dropout/零填充；EE 位姿用 API 的 `left_ee_pose_gripper_base` 对应键。不要依赖 d435 深度（API 不发）。
- **D-B1107（立体对）**：head_stereo_left/right 是立体对；SGBM 输出视差→深度→2.5D 点云。透明/反光物体深度缺失，用腕部单目 + 本体 + 平面先验兜底；人手用颜色/运动/小检测器。
- **D-B1108（N 端口状态隔离）**：`reset()` 清 per-episode 状态；若共享 policy 实例，必须按 `(robot_id, port)` 路由到独立 `SessionState`（obs history、action queue、BT、SSM、DIP、CBF、last chunk）。并发请求用微批（max wait 10ms），不能互相阻塞；每端口 token 独立。
- **D-B1109（pivot/lower_body）**：API 的 `action.pivot` 是双臂共享；数据集有更丰富 lower_body。底盘/腰部重定向对「人手进入工作空间」「传送带目标偏移」有用；不要把 pivot 一律置零（公开基线有此做法，但会丢自由度）。
- **D-B1110（延迟/动作规律）**：可信度条款记录每步延迟、变异性、动作统计；IIC 的目标是 p95 延迟 ≤150ms、抖动 ≤30ms、动作一阶差分/二阶差分在训练分布内；接触相不平滑过度。
- **D-B1111（步骤分）**：每任务 2–5 步、合计 100；部分完成有分。SSM 的 `c_t` 直接驱动 BT 跳过/重做；`REMOVE` 不可达时保住已完成步骤，安全收尾。
- **D-B1112（单模型合规）**：一个 policy class、一个 backbone、一个共享 LoRA；TaskSpec/BT/SSM 是符号/规则层，不是逐任务训练的模型。任务特定信息来自语言指令 + `info.json` 元数据；所有任务走同一代码路径。若规则层被认定为「逐任务调优」，退化到「只用通用事件/安全规则，不读任务特定 allowed-contact」（Q-B1101）。

## 3. 形式化与算法

### 3.1 符号

- `T`：任务；`K`：评分步骤数（2–5）；`w_k`：第 k 步分值，`Σ w_k = 100`。
- `P_k(obs, state)`：第 k 步完成谓词；`c_t ∈ {0,1}^K`：完成向量；`u_t ∈ {0,1}^K`：回退掩码。
- `e_t ∈ E ∪ {∅}`：扰动事件；`E` 六类见 IP-B1101；`d_t`：事件归因（人/自身/噪声）。
- `g_t`：任务相位/接触模式；`A_allowed(T, g_t)`、`A_forbidden(T, g_t)`：接触集。
- `π_θ(a_{t:t+H} | o_t, l, c_t, g_t)`：VLA 策略，`H = action_chunk_size`；`θ = θ0 + Δθ`（base + 共享 LoRA）。
- `x_t`：机器人状态（关节/EE/速度）；`p_h(t)`：人手位置；`O_t`：障碍点云/体素。
- `L`：端到端延迟；`J`：延迟抖动；`S`：动作平滑度（一阶/二阶差分）。

### 3.2 优化目标

\[
\max_{\pi,\text{DIP},\text{SC-CBF},\text{SSM},\text{IIC}} \;
\mathbb{E}\left[\underbrace{\sum_{k=1}^{K} w_k \cdot \mathbb{1}[\text{step }k\text{ done}]}_{\text{step score}}
+ \lambda_s \cdot \mathbb{1}[\text{success}]\right]
- \eta \cdot \text{wasted}(T)
- \mu \cdot \text{collision}
- \nu \cdot \text{jitter}
\]
\[
\text{s.t.}\quad \text{one policy class, one backbone, one shared LoRA};\quad
L_{p95} \le 150\text{ms};\quad
S \le S_{\max};\quad
\text{reset/port isolation}.
\]

DIP 的检测目标：最大化事件召回 `R_e`，同时约束误报 `FPR_e ≤ 10%`；恢复目标：最大化步骤保持率与恢复后成功率。SC-CBF 的目标：在 `A_forbidden` 上零碰撞/低碰撞，在 `A_allowed` 上不降低接触任务成功率。CSE 的目标：新数据提升 + anchor 遗忘 ≤0.5pt。IIC 的目标：延迟/抖动下降 + 成功率不掉。

### 3.3 TaskSpec 与 SSM

对每个任务，从 `info.json` 解析：

```
TaskSpec = {
  task_id, slug, language,
  steps: [ {k, text, weight w_k, predicate P_k, evidence: [vision, proprio, er1]} ],
  allowed_contacts: {target, tool, support, held_object},
  forbidden: {human, distractor, other_arm, table_edge, container_wall},
  variants: {position, distractor, background, unseen_object, human}
}
```

`P_k` 的通用模板：
- `grasp(obj)`：夹爪闭合 + 物体随 EE 位移 + 接触持续 ≥3 帧。
- `place(obj, target)`：物体在目标区域 + 稳定 ≥5 帧 + 夹爪打开。
- `articulate(joint, direction)`：铰接角/位移超过阈值（拉链、锁、盖子、插头）。
- `insert(plug, port)`：相对位姿误差 < ε + 接触 + 线缆/插头到位。
- `stack/fold(count, config)`：物体配置/数量满足 + 稳定。
- `pour/transfer(src, dst)`：容器倾角 + 液体/内容物转移（视觉）。
- `dynamic(obj, target)`：传送带上的目标在拦截窗口内。
- `done(T)`：所有 `P_k` 为真 + 收尾姿态。

SSM 状态机：`pending → in_progress → done`；`done → regressed`（谓词连续 2 帧为假 + DIP 事件支持）；`pending → unreachable`（REMOVE/不可达）。置信度 `conf_k` 由证据融合；只有 `conf_k ≥ τ_done` 才置 done，回退需要 `conf_k ≤ τ_regress` + 事件，避免抖动。BT 条件：`Done(k)`、`Regressed(k)`、`Unreachable(k)`、`NextPending(k)`。

### 3.4 DIP 算法

**检测**：对每个物体/关键区域，比较「机器人自身动作预测的下一状态」与「实际观测」：
\[
r_i(t) = \| o_i(t) - \hat o_i^{robot}(t) \|_2,\quad
\hat o_i^{robot}(t) = f_{pred}(o_i(t-1), a_{t-1}, \text{scene}).
\]
若 `r_i` 超过基线（由干净演示标定）且人手轨迹 `h(t)` 接近/遮挡，则事件候选。事件后验：
\[
P(e|z_t) \propto P(e) \prod_j p(z_{t,j}|e),
\]
特征 `z`：残差、人手距离/速度、夹爪状态变化、步骤谓词翻转、图像差分区域、EE 残差。规则先验给出高召回，小头（可选）做归因。

**确认**：两帧/100ms 连续超过 `τ_hi` 才确认；确认后进入 `τ_lo` 迟滞，避免抖动。归因：`human`（人手轨迹 + 非机器人动作）、`self`（自身接触滑移/碰撞）、`noise`（传感器/遮挡）。只有 `human` 且影响步骤才触发恢复；`self` 触发重试/柔顺；`noise` 忽略。

**协议 FSM**：
```
NORMAL
  --(candidate e)--> SUSPECT
  --(confirm human event)--> HOLD_SAFE (stop/slow, keep current step)
  --(attribute & localize)--> REPLAN (BT re-enter step k or next)
  --(OTG smooth)--> RESUME
  --(no event / timeout)--> NORMAL
  --(unrecoverable REMOVE)--> SECURE_PARTIAL (protect done steps, safe finish)
```
干预有界：每个 episode 最多 1 次主动重试/退避；连续 2 次失败则转安全收尾，避免反复扰动。所有恢复动作经 SC-CBF 与 IIC 平滑。

**恢复动作映射**（示例）：
| 事件 | 影响 | 恢复 |
|---|---|---|
| MOVE(obj) | 当前/下一步目标偏移 | 重定位目标，重试当前步；若已抓取，保持抓取并重定位放置点 |
| REMOVE(obj) | 目标不可达 | 标记 unreachable；保住已完成步骤；尝试替代目标/安全收尾 |
| UNDO(k) | 已完成步骤回退 | `c_k=0`；BT 重入第 k 步；重做该步及后续 |
| MOVE_ENV(rack/box) | 任务坐标系变化 | 重估容器/插座位姿；重算可达性；重规划 |
| MOVE_BASE | 底座位移 | 重定位底座；更新工作空间；必要时 pivot 重定向 |
| OCCLUDE | 关键区域被遮挡 | 短时等待/预测；不误判；超时后重定位 |

### 3.5 SC-CBF 算法

**2.5D 障碍图**：SGBM 得到视差 `d(u,v)`，深度 `z = f b / d`；反投影到 head 系，再用本体外参转到 torso/EE 系；体素 2cm；对机器人半径 `r_robot` + 安全 margin 膨胀。透明/反光缺失点用腕部单目深度先验/平面填充，标记为低置信，不用于硬约束。

**障碍定义**：
- 禁止集 `A_forbidden`：人手、干扰物、另一只臂、桌沿、容器外壁。
- 允许集 `A_allowed`：目标物、工具、支撑面、已抓取物、任务必须接触的插座/拉链/盖子。
- 人手：检测/跟踪 `p_h(t), v_h(t)`；安全约束
\[
h_h(x) = \|p_{ee} - p_h\|^2 - \left(r_{robot} + r_h + m + T_{safe}\|v_h\|\right)^2 \ge 0.
\]
- 静态障碍 `j`：
\[
h_j(x) = \|p_{ee} - p_j\|^2 - (r_j + r_{robot} + m)^2 \ge 0.
\]
- 自碰撞：双臂 capsule 距离 `h_self ≥ 0`；关节限位/速度/加速度作为硬约束。

**chunk 级离散 CBF**：对 `i=1..H`（H=8）：
\[
h(x_i) \ge (1-\gamma)^i h(x_0),\quad x_{i+1}=f(x_i,a_i).
\]
线性化 `h` 得 `A_i a_i ≤ b_i`；QP：
\[
\min_{a_{1:H}} \sum_{i=1}^H \|a_i - a_i^{nom}\|_W^2 + \lambda \|a_i\|^2
\]
s.t. CBF、关节限位、速度/加速度、自碰撞、夹爪离散约束。若 QP 不可行：降级为安全块（保持/后退/等待），并触发 DIP 重规划；绝不返回违反硬约束的块。

**接触相**：当 `g_t ∈ contact`（插入/拉拉链/拧盖/叠毛巾）时，`A_allowed` 从硬约束移除，改为软惩罚 + 阻抗控制：
\[
a = a^{nom} + K_p (p^* - p) + K_d (v^* - v),
\]
力/速度限幅；接触事件附近禁用动作压缩（BEHAVIOR 经验）。人手进入允许接触区域时，优先让位/等待，而不是硬碰。

**与 DIP 的联动**：DIP 确认 `human` 事件 → SC-CBF 提高人手 margin/降低速度；`MOVE`/`MOVE_ENV` → 障碍图重定位；`OCCLUDE` → 低置信障碍不硬约束，靠腕部/本体。

### 3.6 CSE 算法

**结构**：`θ0`（WLA-1.0/π0.5/SmolVLA，冻结）+ `Δθ`（共享 LoRA，rank 16–32）+ 小头（事件/步骤，可选）。任务条件用语言指令 + task embedding；所有任务共享 `Δθ`。 **禁止** per-task LoRA/adapter bank。

**数据**：`D_r` 本轮新数据（公开演示 + 仿真扰动 + 失败恢复）；`A` anchor 集（每任务 50–100 episode，固定）。**课程**：先 `MOVE/UNDO`（最容易观测），再 `REMOVE/MOVE_ENV`，最后 `MOVE_BASE/OCCLUDE`；严重度 1/2/3；成功/失败/恢复轨迹按 1:1:1 采样。

**损失**：
\[
L = L_{bc}(D_r) + \lambda_a L_{bc}(A) + \lambda_o \| \Delta\theta^\top \Delta\theta_{prev} \|_F^2 + \lambda_d \mathrm{KL}(\pi_{old}(\cdot|A) \| \pi_{new}(\cdot|A)) + \lambda_c L_{contrast}(e,c).
\]
- `L_bc`：动作块回归/流匹配（按 base 训练目标）。
- 正交项：限制新 LoRA 更新方向与上一轮冲突。
- 蒸馏项：anchor 上旧策略输出保持。
- 对比项：事件/步骤小头的表征（可选）。

**门禁**（全部通过才转正）：
1. 干净场景成功率下降 ≤0.5pt（32 任务分层抽样）。
2. 扰动场景恢复率 ≥60%（PerturbBench-8）。
3. 步骤准确率 ≥90%，回退召回 ≥80%。
4. p95 延迟 ≤1.5× base；动作平滑度在训练分布 p99 内。
5. 碰撞率 ≤ base；无安全违规。
6. 单模型/单共享 LoRA 合规检查通过。
若不过：回滚到上一轮 LoRA；只保留 DIP/SC-CBF 的规则部分。

**失败驱动数据引擎（DDE）**：从仿真扰动 + 真机回放失败中提取 `(obs, event, step, recovery)`；规则标注 + ER-1 复核；只把高置信样本进 `D_r`；避免把评测集泄漏进训练（按任务/场景切分）。

### 3.7 IIC 算法

**配置空间**：`obs_subset ⊆ {headL, headR, wristL, wristR}`；`resize ∈ {480,320,256,224,192,160}`；`stack ∈ {[0], [-4,0], [-8,-4,0]}`；`H ∈ {1,4,8,16,32}`；`control ∈ {joint, ee}`；JPEG q=95 固定。

**延迟/带宽模型**：
\[
B = \sum_{c \in obs} H_c W_c \cdot 3 \cdot \rho(q),\quad
L = L_{enc} + L_{net} + L_{infer} + L_{dec} + L_{cb}.
\]
用实测拟合 `L_{infer}(B, H, model)`；选择 Pareto 前沿上 `success ≥ base - 0.5pt` 且 `L_{p95}` 最小的配置。

**SessionRouter**：
```
on_connection(robot_id, port):
  session[port] = SessionState(task_spec, obs_hist, action_queue, BT, SSM, DIP, CBF, last_chunk)
on_get_action(obs, meta):
  s = session[meta.port]
  s.validate(meta.token, shapes, dtypes)
  ...
on_reset(meta):
  s.reset()  # 只清该端口
```
共享 GPU 后端用微批（跨端口，max wait 10ms），但状态绝不跨端口；每个请求带 `port/robot_id`，返回按请求路由。

**chunk 边界软 inpainting**：上一 chunk 已执行的动作 `a_{t-k:t}` 作为新 chunk 的条件/初始化（模型动作头加 `k` 步 prefix），新 chunk 仍返回 `H` 个**新**动作，不重复执行；训练时对 prefix 做 dropout，避免依赖。平滑：
\[
a_t^{out} = \alpha a_t^{safe} + (1-\alpha) a_{t-1}^{out},\quad
\alpha = 1 \text{ in contact phases}.
\]
OTG 限速/限加速度；接触相不平滑过度（避免迟滞）。

**契约测试**：token 每步校验；shape/dtype；reset 幂等；N=3 并发（同一后端）下各端口状态不串；超时/断线重连；动作 chunk 形状；EE/joint 模式；`obs_delta_indices` 键缺失/非法偏移；`image_resize` 后的 dtype/range。

### 3.8 主循环伪代码

```
Algorithm DISC-Online (per get_action call)
Input: obs, meta, session s
1. validate(meta); update s.obs_hist per meta.obs_delta_indices
2. m1 = stereo_depth(obs.headL, obs.headR)          # SGBM 2.5D
3. m2 = human_track(obs.headL/R, obs.wristL/R)      # hand + velocity
4. m3 = object_track(obs, s.prev_obs)               # residual vs robot action
5. m4 = proprio(obs)                                # q, EE, gripper, pivot
6. m5 = er1_async(obs)                              # VLM evidence (async)
7. m6 = phase(s.BT, s.SSM)                          # contact mode / step
8. e, d = DIP.detect(m1..m6, s)
9. c, u = SSM.update(m1..m6, e, s)
10. s.BT.tick(c, u, e, m6)
11. spec = s.TaskSpec; g = s.BT.phase
12. a_nom = VLA.get_action(obs, meta, context=(c, g, s.BT))
13. a_safe = SC-CBF.filter(a_nom, m1, m2, spec, g)
14. a_out = IIC.smooth(a_safe, s); s.last_chunk = a_out
15. return a_out
```

```
Algorithm DIP-Recovery (on confirmed human event)
1. classify e; localize affected step k via event-step matrix
2. if e == UNDO(k): c_k = 0; BT.reenter(k)
3. if e == MOVE(obj): relocalize(obj); BT.retry(k)
4. if e == REMOVE(obj): mark unreachable(k); BT.secure_partial()
5. if e == MOVE_ENV: relocalize(container); BT.replan()
6. if e == MOVE_BASE: relocalize(base); BT.replan()
7. if e == OCCLUDE: wait/predict; timeout -> relocalize
8. OTG smooth; SC-CBF filter; bounded retries; log
```

```
Algorithm SC-CBF-Filter (chunk H)
Input: a_nom[1:H], obstacle map O, human p_h/v_h, spec, phase g
1. build forbidden set F = F_static ∪ F_human ∪ F_self
2. if g == contact: move target/tool from F to soft-allowed
3. for i=1..H: linearize h_j(x_i), h_human(x_i), h_self(x_i)
4. solve QP; if infeasible: return safe_block (hold/retreat) + flag
5. return a_safe[1:H]
```

```
Algorithm CSE-Round (offline, between rounds)
Input: theta0, Delta_theta_prev, D_r, anchor A
1. freeze theta0; init Delta_theta = Delta_theta_prev
2. for epoch: sample D_r + A + disturbance curriculum
3. L = L_bc(D_r) + la*L_bc(A) + lo*orth + ld*KL + lc*contrast
4. update Delta_theta only
5. evaluate gates; if fail: rollback; else deploy
```

### 3.9 复杂度与延迟预算

| 模块 | 复杂度/规模 | 预期延迟 | 备注 |
|---|---|---|---|
| DIP 规则 | O(#objects + #steps) | <1ms | 小头可选 <2ms |
| SSM 谓词 | O(K·#evidence) | <1ms | ER-1 异步，不阻塞 |
| SGBM 320×240 | O(W·H·D) | 5–15ms CPU | 可每 chunk 一次；GPU 更快 |
| 体素/障碍图 | O(#points) | 1–3ms | 2cm 体素 |
| CBF-QP (H=8) | 变量 ~56–112，约束 ~50–100 | 2–5ms | 小规模 QP |
| VLA 推理 | 6B/1B 模型 | 50–150ms | base 决定；chunk 摊销 |
| IIC 平滑 | O(H) | <1ms | OTG |
| 总计（wrapper） | — | **~10–25ms** | 目标 p95 ≤150ms；相对 base 可接受 |

**正确性/可行性论证**：
- DIP/SSM 是符号层，不改变 VLA 权重；单模型合规风险低（除任务特定规则的解释，见 Q-B1101）。
- SC-CBF 的硬约束只作用于 forbidden 集；allowed 集用软约束/阻抗，避免接触任务被挡死；QP 不可行时安全块保证不违反硬约束。
- CSE 只更新共享 LoRA；anchor + 蒸馏 + 正交 + 门禁四重防遗忘；不碰评测期在线学习。
- IIC 的 per-session 隔离满足 N 端口并发；chunk 平滑不改变已执行动作，只影响新块。
- 关键假设：立体标定可用；人手/物体跟踪在桌面尺度可靠；API 的关节/EE 状态足以做 FK/残差；评测端确实按 metadata 执行 chunk（不会中途插入新请求）。这些假设需在 Q-B1102/Q-B1106 中确认。

### 3.10 风险表

| 编号 | 风险 | 触发条件 | 影响 | 缓解 | 回退 |
|---|---|---|---|---|---|
| R-B1101 | 扰动误判/过度保守 | 人手路过、遮挡、自身滑移 | 任务停滞、步骤分下降 | 双阈值 + 两帧确认 + 接触门控 + 干预有界 + shadow 模式 | 关闭 DIP 干预，只记录 |
| R-B1102 | 扰动漏判/错误恢复 | 快速移动、透明物、相似物体 | 追旧目标、二次破坏 | 多证据 + ER-1 复核 + 恢复前重定位 + 安全收尾 | 回退 nominal，保已完成步骤 |
| R-B1103 | SGBM 深度噪声/标定误差 | 透明/反光/弱纹理 | CBF 误判/漏判 | 腕部兜底 + 低置信不硬约束 + 平面先验 + 在线标定检查 | 关闭立体，退化为本体/单目安全 |
| R-B1104 | CBF 过度约束接触任务 | allowed 集不全、相位误判 | 插拔/拉链/折叠失败 | TaskSpec allowed 集 + 接触相软约束 + 阻抗 + 消融门禁 | 接触相关闭 CBF 硬约束 |
| R-B1105 | CSE 灾难遗忘 | 新数据分布偏移、LoRA 过大 | 旧任务掉点 | anchor + 蒸馏 + 正交 + 小 rank + 门禁 | 回滚上一轮 LoRA |
| R-B1106 | 单模型合规争议 | 任务特定规则/allowed 集被认定逐任务调优 | 成绩无效 | 统一代码路径 + 通用规则 + 元数据驱动；必要时退化到通用规则 | 去掉任务特定 allowed 集 |
| R-B1107 | chunk 内无法急停 | 人手突然进入、T_a 过大 | 碰撞/安全问题 | T_a=8 或更小 + 保守 margin + 人手预测 + 安全块 | 降 T_a 到 4（若允许） |
| R-B1108 | 仿真-真机差距 | 仿真扰动不真实 | 课程无效/过拟合 | 真机回放验证 + 域随机化 + 只做高置信样本 | 只用真机回放/公开数据 |
| R-B1109 | SSM 谓词误判 | 遮挡、相似状态、透明容器 | 跳过未完成/重做已完成 | 多证据 + 迟滞 + 不可达标记 + 人工抽检 | 保守阈值，宁可重做 |
| R-B1110 | 延迟/抖动恶化 | 4 路高清、大 chunk、CSE 大模型 | 可信度下降/超时 | IIC sweep + 观测子集/resize + 微批 + 延迟预算 | 回退 baseline 配置 |
| R-B1111 | 数据 schema 泄漏 | 训练用了 API 没有的键 | 部署分布外 | 只用 API 键 + modality dropout + 部署前 schema 检查 | 重训去掉额外键 |
| R-B1112 | 评测集泄漏/过拟合 | 用公开测试任务调参 | 泛化差/合规风险 | 按任务/场景切分；留出未见物体/背景变体 | 重新划分，重跑门禁 |

## 4. 实验设计（本轮未跑，给出假设/判定线/预期）

> 说明：以下为实验方案与判定标准，不是已完成的实验结果；所有数字是目标/假设，需在 e-B110… 中验证。

### e-B110 DIP 事件检测与恢复（PerturbBench-8）

- **假设**：在 8 个代表任务上，DIP 事件召回 ≥85%、误报 ≤10%；恢复后步骤保持率比 nominal 高 ≥15pt；恢复后成功率 ≥60%。
- **变量**：DIP on/off；事件类型 6；严重度 3；检测器（规则 vs 规则+小头）；确认窗口（1/2/3 帧）。
- **指标**：事件召回/误报、事件→步骤定位准确率、恢复成功率、步骤保持率、恢复耗时、二次破坏率。
- **基线**：nominal VLA（无 DIP）；B10 I3 三类意图（无事件/回退）。
- **预期**：MOVE/UNDO 收益最大；REMOVE 主要靠「保住已完成步骤」拿分；OCCLUDE 容易误报，需要保守。
- **失败判据**：干净场景成功率掉 >0.5pt，或误报导致任务停滞 >2s/次 → 不转正。

### e-B111 SSM 步骤状态准确率

- **假设**：32 任务步骤完成准确率 ≥90%，回退召回 ≥80%，误完成 ≤5%。
- **变量**：证据组合（视觉/本体/ER-1）；迟滞阈值；任务类别（抓放/铰接/插入/可变形/动态/液体）。
- **指标**：per-step accuracy、regression recall、false completion、step-score 提升。
- **基线**：B10 通用进度；只用 VLA 隐状态。
- **预期**：抓放/铰接规则最稳；液体/可变形最难，需 ER-1 + 多帧。
- **失败判据**：回退召回 <50% 或误完成 >10% → 降级为「只提示不驱动 BT」。

### e-B112 SC-CBF 安全与接触权衡

- **假设**：在静态干扰物/人手/双臂场景，碰撞率下降 ≥50%，干净场景成功率掉 ≤0.5pt；接触密集任务成功率不掉 >1pt。
- **变量**：CBF on/off；allowed 集 on/off；立体 vs 本体/单目；人手预测 on/off；接触相软/硬约束；joint vs ee。
- **指标**：碰撞次数/最小距离、任务成功率、步骤分、干预率、QP 不可行率、延迟。
- **基线**：B8 通用 CBF；无 CBF；公开基线安全策略。
- **预期**：allowed 集是接触任务不掉点的关键；人手预测降低急停；ee 空间 CBF 更稳但受 IK 限制。
- **失败判据**：接触任务掉 >1pt 或 QP 不可行 >5% → 接触相关闭硬约束/退回 B8。

### e-B113 接口配置 sweep 与并发

- **假设**：在成功率掉 ≤0.5pt 的前提下，p95 延迟降 ≥30%，抖动降 ≥30%；N=3 并发无状态串扰。
- **变量**：obs 子集（3/4 路）、resize（480/320/224/160）、stack（[0]/[-4,0]/[-8,-4,0]）、chunk（4/8/16/32）、joint/ee、微批等待（0/5/10ms）。
- **指标**：payload、p50/p95/p99 延迟、抖动、吞吐、成功率、动作平滑度、状态隔离（reset 后历史为空）。
- **基线**：README 示例配置；公开 fork 配置（3 路 224、32 chunk）。
- **预期**：3 路 224 + H=8 是 Pareto 点；4 路 320 用于 SGBM；stack [0] 最稳；微批 5–10ms 提升吞吐。
- **失败判据**：p95 >200ms 或成功率掉 >1pt → 回退。

### e-B114 CSE 持续学习（两轮）

- **假设**：第二轮扰动恢复 +5pt，anchor 旧任务掉 ≤0.5pt；共享 LoRA 与 per-task LoRA 的差距 ≤2pt（但合规）。
- **变量**：共享 LoRA rank（8/16/32）；replay 比例；正交/蒸馏权重；扰动课程顺序；是否加小头。
- **指标**：新/旧任务成功率、步骤分、遗忘、门禁通过率、训练成本。
- **基线**：B10 TIES/数据飞轮；per-task LoRA（仅作上限参考，不部署）；零样本 base。
- **预期**：共享 LoRA + anchor + 蒸馏能压住遗忘；rank 16 性价比最高；课程从 MOVE/UNDO 开始更稳。
- **失败判据**：旧任务掉 >1pt 或门禁不过 → 回滚/减 rank/加 anchor。

### e-B115 端到端五场景回归（沿用 e-B90 协议）

- **假设**：DIP+SC-CBF+SSM+IIC 全栈在五类泛化（位置/干扰物/背景/未见物体/人为干扰）上平均步骤分 +3–5pt，人为干扰 +8pt，干净场景不掉。
- **变量**：全栈 vs 单模块 vs base；每类 30–50 episode；固定随机种子。
- **指标**：成功率、平均步骤分、碰撞率、恢复率、延迟、动作统计。
- **基线**：base VLA；B10 全栈；公开基线配置。
- **预期**：人为干扰收益最大；干扰物次之；背景/未见物体主要靠 base/数据，不指望 wrapper。
- **失败判据**：任一场景掉 >1pt 或无净收益 → 模块降级。

### e-B116 动态/接触压力测试

- **任务**：T24 传送带、T32 针管、T16 叠毛巾、T05/T26 插拔、T12 开锁、T18/T23 拉链。
- **指标**：拦截成功率、液体转移量、折叠质量、插入深度/力、拉链进度、步骤分。
- **目的**：验证 SC-CBF 的 allowed 接触与 DIP 的动态重定位；不是新一轮全量评测。
- **预期**：动态任务需要 ER-Flow/预测；接触任务需要阻抗；两者是下轮深化点。

## 5. 资源预算（工程 6–8 天，可 5–6 人并行）

| 工作 | 人天 | 算力 | 数据 | 产出 |
|---|---|---|---|---|
| DIP + SSM | 3–4 | 1×A100（小头可选） | 公开演示 + 规则标注 | 事件/步骤矩阵、协议、shadow 报告 |
| SC-CBF | 3–4 | CPU + 可选 1×GPU | 立体对/回放 | 2.5D 障碍图、QP、消融 |
| IIC | 2 | 1×GPU 服务器 | 无 | 配置 sweep、SessionRouter、压测 |
| CSE | 6–8 | 8×A100 1–2 天 | 0.5–1TB（先 200–300GB） | 共享 LoRA、门禁、两轮结果 |
| PerturbBench-8 | 4–5 | 1–2×GPU | 仿真 + 真机回放 | 8 任务扰动基准 |
| 端到端评测 | 2 | 4×A100 | 固定 episode 集 | 五场景回归报告 |
| 总计 | **6–8 天** | 峰值 8×A100 | — | 可转正模块 + 报告 |

## 6. 官方测试节奏与上线门禁

1. **T-3 天**：契约测试（token/shape/dtype/reset/N 端口并发/超时/EE-joint）；baseline 复现；固定随机种子与 episode 集。
2. **T-2 天**：DIP/SSM shadow（只记录不干预）；SC-CBF 离线回放；IIC 配置 sweep。
3. **T-1 天**：DIP/SC-CBF 小流量转正（干净场景 + 少量扰动）；CSE 门禁；全栈五场景回归。
4. **T 日**：只允许「记录 + 安全急停 + 规则恢复」；不做在线学习/大改动；监控延迟、动作统计、碰撞、步骤分。
5. **回滚**：任何模块导致干净场景掉 >0.5pt、p95 >200ms、碰撞增加、状态串扰 → 立即回滚到上一配置；保留日志。
6. **日志**：每 episode 记录 `task_id`、事件序列、`c_t/u_t`、BT 节点、CBF 干预、延迟、动作统计、失败类别；用于下轮 CSE。

## 7. 待澄清问题（需人工/官方确认）

- **Q-B1101（合规）**：客户端符号层（DIP/SSM/BT/TaskSpec）是否属于「单一策略」？任务特定 allowed-contact/步骤谓词是否会被认定为「逐任务调优」？我们倾向：同一代码路径 + 元数据驱动 + 无逐任务权重；若严格禁止，退化到通用事件/安全规则。
- **Q-B1102（干扰定义）**：官方 human_1/human_4 是否就是任务页注解中的对象移动/拿走/动作复原？是否还有推/拍/挡等物理干扰？这决定 DIP 事件集与 SC-CBF 的人手模型。
- **Q-B1103（reset 语义）**：`reset()` 是否要求清空所有跨 episode 状态？跨 episode 持久记忆是否允许？我们默认不允许，只做 episode 内记忆。
- **Q-B1104（控制空间）**：G1 的 `control_space=ee` 是否完整支持？EE 位姿坐标系/IK 限制/夹爪耦合？默认 joint，ee 作为实验。
- **Q-B1105（chunk 与中断）**：`action_chunk_size` 是否可在 episode 间/任务间调整？chunk 执行期间是否允许策略中断/急停？这决定安全反应性与 T_a 选择。
- **Q-B1106（榜单/反馈）**：leaderboard/runs 何时公开？是否提供失败视频/逐步日志？这对 CSE 的失败驱动数据至关重要。
- **Q-B1107（数据许可）**：per-task 数据集 Apache-2.0 是否允许用于比赛微调/再分发？汇总集 gated 的申请流程？
- **Q-B1108（评测环境）**：N 端口是同一后端共享还是每端口独立进程？网络延迟/带宽上限？是否有 GPU 型号/显存限制？

## 8. 来源清单（检索日期 2026-12-04）

**官方/接口**
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md （接口 v2 全文；commit `edd0a1c`，2026-08-21）
- https://api.github.com/repos/unitreerobotics/unibot_submission/commits?per_page=3 （commit 元数据）
- https://unibot.unitree.com/challenges.html （32 任务、规则入口）
- https://unibot.unitree.com/tasks_v2/<slug>/info.json （32/32 任务信息；webfetch）
- https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html （Coming Soon + 随机占位脚本）
- https://unibot.unitree.com/rules.html （本轮 404/重定向；未取得正文）

**数据/模型**
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 per-task，33,276 episodes）
- https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset （collection API）
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （meta/info.json；相机/状态/动作键）
- https://huggingface.co/datasets/unitreerobotics/unibot-v1-challenge （401 gated）
- https://github.com/unitreerobotics/unifolm-wla （WLA-1.0/ER/微调）
- https://unigen-x.github.io/unifolm-wla.github.io （模型/数据规模）

**赛事报道**
- https://tech.ifeng.com/c/8ueO0H1KMK7 （DAPTO 2，2026-07-10）
- https://finance.sina.com.cn （同日报道，32 任务/169h/五泛化）

**社区/同类经验（非官方头部）**
- https://github.com/khanhthanhdev/unibot_submission （ACT/SmolVLA 配置；behaviour_report.md；BEHAVIOR 冠军 26% 工程经验）
- https://github.com/caiyueliang/unibot_submission （π0.5/LeRobot 适配）
- https://github.com/tanjun8802/unibot_submission （Docker/部署参考）

**访问限制说明**：官网直连偶发 HTTP 567，webfetch 可拿任务页；飞书参赛手册（Uz7OdFBcDoqP1dxgH62cHW1CnMh、ZNHIdaGx0oPOlBxNVxkcswqqnnh）为 JS 渲染，本轮未抽取正文；榜单/runs 未公开。上述限制不影响本轮的接口/任务/数据结论，但影响「头部方案/规则细节」的核实，已在 Q-B1101/Q-B1106 标注。

## 9. 下轮预告与押注

**本轮结论**：
- **主投注：DIP × SC-CBF**。官方 human_1/human_4 注解证明人为干扰是对象状态扰动/动作复原；DIP 把 B10 的意图/行为树从「反应式恢复」升级为「可归因、可回滚、可续接」的交互协议；SC-CBF 用立体伪深度 + allowed/forbidden 接触集，把 B8 的通用安全投影升级为「该避的避、该碰的碰」的语义安全层。两者叠加，直接针对人为干扰与干扰物两个最难的泛化轴，且可套在 WLA-1.0/π0.5/SmolVLA 任意 base 上。
- **支撑投注：SSM + IIC**。SSM 把官方 100 分步骤分变成可观测账本；IIC 把延迟/抖动/动作规律/多端口隔离变成零模型风险的工程杠杆。
- **慢变量：CSE**。共享 LoRA + anchor + 蒸馏 + 正交 + 门禁是跨轮底座，但本轮不做主投注；先跑通两轮门禁，再决定是否扩大。
- **明确不押**：每任务 LoRA/adapter、评测期在线梯度、新增硬件、重型 3D、端到端学习 BT、全量重训 base、无差别避障、依赖未公开榜单。

**下轮优先动作**：
1. 写 TaskSpec 解析器，生成 32 任务 `event → step` 矩阵（DIP/SSM 共用）。
2. 在 8 个代表任务上搭 PerturbBench-8，先跑 shadow。
3. 实现 SGBM + 2.5D 障碍图 + allowed/forbidden 接触集，做离线 CBF 消融。
4. 做 IIC 配置 sweep + N=3 并发压测，确定默认 metadata。
5. 用公开数据跑一轮共享 LoRA + 门禁，验证 CSE 可行性。

**一句话押注**：**DIP 扰动事件语法 × SC-CBF 语义接触感知避障**——先让机器人「知道什么被改了、哪一步被撤销、该从哪一步续、什么能碰什么不能碰」，再谈更大的模型；这是当前信息下对 UniBot 人为干扰/干扰物场景最确定、最可落地的创新组合。
<!-- ARTIFACT:END -->
