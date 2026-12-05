<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 意图理解 / 灵巧手 / 碰撞避免）· session r1 · 第 3 轮

**本轮随机灵感词**：意图理解、灵巧手、碰撞避免（任务模板标「第 1 轮」，按状态文件实际进度记为第 3 轮）
**上一轮基础**：SC2M-2 地基（P-01 自标定 / P-02 BEV 语义地图 / P-03 地图条件化 VLA / P-04 3D 一致增广 / P-05 数据飞轮 / P-07 服务工程 / P-08 VCR 验证-重试 / P-09 OCG 对象中心接地 / P-10 权重合并 / P-11 竞赛运营学）全部保留。本轮为**证据密集型增量轮**：官方底座与处理规范的披露（F8/F9）改写了头部方案画像；三个灵感词各自落地为一个可部署层——**P-12 SIG 意图子目标图**、**P-13 AGC 连续孔径控制**、**P-14 CAS 双臂动作屏蔽壳**——并深化 P-01/02/03/04/07/08/09。UB-G2 维持封存。

## 0. 赛事核实 v3（检索日期：2026-12-05；★ = 本轮新增或更新）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1 | 32 项真实桌面操作任务（抓取/放置/双手协作），32,000 episodes / 169 小时官方数据；每任务「得分点（满分 100）」分步计分；参赛七步流程（注册→提交模型→预约测试→本地部署 API→真机评测→计分上榜）复核无误 | unibot.unitree.com（challenges.html，本轮复核） |
| F2 | 排行榜与运行记录页（Runs，含每条评测视频）今日仍「Coming Soon」；本轮外部检索通道全部失效（r.jina.ai 401 封禁、DuckDuckGo/Bing 零命中），无公开成绩；「榜首成功率 <30%」仍按用户情报处理并持续跟踪 | leaderboard.html / runs.html（2026-12-05） |
| F3 | 32 任务精确清单复核；**★集合内 32 个数据集全部为 `G1_Dex1_*` 命名——确认评测本体 = G1 + Dex1 末端**（同族另有 Dex3/Brainco 等非本赛集合） | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F4 | 数据字段（承第 2 轮：校正立体对 head_stereo_left/right、action_d435、pivot[7]、LeRobot v3.0/30fps/480×640 AV1）；★新增确认：**夹爪 left/right_gripper 各 1 通道，连续孔径 5.5–0.0（开→闭）**，数据卡明示功能仅「Open/close」；另有 teleop 遗留 `gripper_controls[4]`（非动作）；每任务 970–1.53k episodes（合计 ~33k），**数据更新停留在 2026-10-14，规模已冻结** | HF unitreerobotics/G1_Dex1_HangCup 数据卡 + 集合页时间戳 |
| F5 | 提交接口（v2，2026-08-21，本轮复核**无新 commit**）：Policy 类 metadata / get_action(obs) / reset()；动作=joint/ee 二选一 + 夹爪 + pivot[7]；§6 延迟可信度计入展示 | github.com/unitreerobotics/unibot_submission |
| F6 | 规则手册 §1–§2.2 已核实（F6a 单模型 / F6b 每任务 10 次运行·5 泛化各 2 次 / F6c 180s / F6d 提交日期 tie-break / F6e 单任务不计分通道 / F6f 全量数据）；★本轮 r.jina.ai 被封（401 IP 信誉），直抓为纯 JS 渲染壳，**§2.3–§6 仍未抓取**——P-05 合规闸门维持 | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（2026-12-05） |
| F7 | ★ **Dex1 末端在挑战赛中仅 1 通道开合指令（连续 5.5–0.0）**：硬件或有更多能力，但评测接口与数据只暴露开合 → 「灵巧手」可操作空间 = **孔径时机与几何**，而非多关节协调 | F4 数据卡 + F3 集合命名 |
| F8 | ★ **UnifoLM-WLA-1.0-Base 开源（2026-09-28，6B，Apache-2.0）**：~2,500h 真机数据、单模型协调 64 任务（桌面 + 全身）；开源 LoRA 微调 / Action Expert 训练（基于 UnifoLM-ER VLM）/ 模型服务器；**开源计划明列 UniBot-V1 挑战赛数据集**；支持两指夹爪与多种五指灵巧手（Dex1 上仅 1 通道）；数据配置含头立体 image keys → 官方底座与挑战赛数据/接口同源 | github.com/unitreerobotics/unifolm-wla（README + HF 集合 unifolm-wla-10） |
| F9 | ★ **WLA 动作/状态处理规范**（官方文档）：54 维统一动作向量；夹爪切片 [6:7]/[19:20]「**可选二值化**」（±0.9 carry 逻辑成文）；gripper_norm=minmax_q（q01/q99）；灵巧手槽位 [7:13]/[20:26]（Dex1 未用）；base pose [35:41]=相对 xyz+旋转向量、height [41:42] → **pivot_3..5 首个可检验假设**（base 相对位姿 xyz 或 torso 分量）；**夹爪二值化是官方管线的文档化默认选项** | github unifolm-wla / docs/robot_action_state_processing_en.md |
| F10 | ★ **UNICALIB v0.2.1（2026-11-27 推送）**：官方相机标定工作台（内参/外参/眼在手/眼在外、ChArUco/棋盘格、焦点检查、一键写回）；**附带 G1 29-DoF 等 URDF**（G1: head_link 固定）→ P-01 的离线 GT 与 P-14 的 FK/胶囊模型直接来源 | github.com/unitreerobotics/uni_calib（README） |
| F11 | ★ UnifoLM 家族全景：UnifoLM-VLA-0（2026-03，**CC BY-NC-SA**——比赛使用需谨慎，优先 Apache-2.0 的 WLA-Base）、UnifoLM-VLM-Base（8B）、**UnifoLM_G1_Dex1_DiverseManip_Dataset（G1+Dex1 双臂/单臂额外数据 ~1k episodes，128/256 两分辨率）**、WBT（全身）/R1-Dex1 等集合 → 本体匹配辅助预训练数据可得 | HF collections（2026-12-05） |
| F12 | 外部报道：无公开榜单成绩、无头部方案技术报道（搜索引擎通道本轮失效，仅直抓官方渠道） | —（2026-12-05） |

## 1. 由新事实导出的赛制洞察

1. **基座同质化（本轮最重要洞察）**：F8+F9+F4 → 官方开源底座 + 官方 32k 数据 + 官方微调/服务代码，且数据规模已冻结 → 头部方案大概率是「同一 WLA-Base 的不同微调」；「榜首 <30%」的天花板主要是底座**开环动作块执行**在五泛化轴上的共性缺口。**排名差异从底座转移到闭环脚手架**（感知/记忆/意图/验证/屏蔽/孔径）——SC2M 的架构押注获得结构性证据：研发预算应集中在底座之外的层。
2. F6b 人为干扰 20%（承前）：每任务 2 次计分运行中物品被挪动 → VCR（P-08）仍是一等公民。
3. F6a 单模型（承前）+ F9 新证据：**官方管线自己把夹爪「可选二值化」** → 我们输出连续孔径（P-13）完全合规，且是相对官方默认的免费精度增益（F7）。
4. **碰撞是「整段报废」型失败**：位置/干扰物轴随机化几何 → 开环块碰撞率结构性非零；物品被撞出桌面 = 不可恢复 = 该次运行 0 分（步骤分也无法结算后续点）。模型无关的几何屏蔽（P-14）对 F6a 完全无涉（确定性控制变换，非模型）。
5. **多物体任务的意图结构化缺口**：32 任务中约 10 项为多物体/多子目标（OrganizeStationery/Bookshelf/Tools/PencilCase、FruitSorting/Collection、ColorArrangement、PackBag、StackBowls、StoreCups、PaperCupStacking、ToolboxStorage、ConveyorSorting）；任务级指令 + 无意图分解 → 子目标顺序混乱与指代歧义（P-12 的靶面）。
6. F6c 180s 预算（承前）+ F6e 单任务不计分通道（承前）：本轮所有新层的验证都优先走该通道。

## 2. 头部方案画像与瓶颈假设 v3（榜单未公开；F8/F9 使画像从推断变为锚定）

**画像 v3**：UnifoLM-WLA-1.0-Base（Apache-2.0，或 UnifoLM-VLA-Base / π0 级替代）在 32k episodes 上 fft/LoRA；按官方规范输出相对 EE 位姿动作块（F9）；**夹爪二值化或 minmax 归一（官方默认）**；4 路原始帧（含立体）；无持续记忆、无碰撞屏蔽、无意图分解；180s 内开环执行至超时或完成。

瓶颈更新（B1–B6 承第 2 轮，新增）：
- **B7 基座同质化** → 共性天花板；差异化只能来自脚手架层（与洞察 1 同源）。
- **B8 二值化夹爪** → 小/脆物体「闭合推失」：ArrangeTestTubes / PickOutBatteries / PlugInEthernet / ZipUp / SyringeWaterTransfer / DisconnectEthernet（≈6 任务）上孔径时机不当直接把物体推离目标位。
- **B9 无碰撞屏蔽** → 泛化轴几何随机化下开环块撞桌/撞物/双臂互碰 → 整段报废。
- **B10 意图未结构化** → 多物体任务子目标顺序混乱、指代歧义（尤其未见物品 + 干扰物轴叠加时）。

## 3. 灵感词交叉分析 → 统一命题（SC2M-3）

- **意图理解（词 1）→ P-12 SIG**：不能外挂 LLM 规划器（违反 F6a），而是**把意图结构化为主干上的一个头**：指令+地图 → 子目标图（节点=指代表达+目标谓词）+ 语言-实例绑定 + frontier。监督全自动：episode 内抓取/放置事件即子目标边界。三重下游：验证器子目标化（P-08 升级）、干扰后重定目标（m4 需要知道「正在执行哪个子目标」）、预算按子目标分配与止损（F6c）。
- **灵巧手（词 2）→ P-13 AGC**：F7/F9 把灵感词「去魅」——评测接口只有 1 通道开合；灵巧性只能从**时机与几何**里挤出来：宽度→孔径预整形（P-09 供给宽度估计）、贴靠后限速闭合、夹爪状态滑移/堵转检出（新失败模式 m7）。实现为服务层确定性变换 + 可选小头：无第二模型、零合规风险、被官方默认二值化衬托出差异化。
- **碰撞避免（词 3）→ P-14 CAS**：FK（UNICALIB URDF，F10）+ 胶囊 SDF 对预测动作块做前向检查；障碍集 = 桌面 OBB ∪ P-02 地图实例 OBB ∪ 对臂胶囊；碰撞 → 截断至最后安全位形/方位微偏投影 + m6 事件 → P-08 恢复宏（换方位重接近，复用 P-09 多假设抓取点）。零训练、<1ms、确定性。
- **统一命题（SC2M-3）**：**单基座（WLA-Base 微调，商品化）+ 闭环脚手架五层**（地图 → 意图 → 验证 → 屏蔽 → 孔径），全部共享感知栈与主干特征；三层新增与 P-08/P-09/P-02 的接口都是「字段/事件」级，无重复工程。与命题 3（重试增益）互补：CAS 压低「不可恢复失败」占比（提高有效 p），AGC 提高 d 与 q 的信号质量，SIG 给恢复宏提供「意图锚点」。

## 4. 创新点清单（持续迭代 · 第 3 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-01 在线自标定与观测典范化【第 1 轮立项 · 本轮深化：获得官方 GT 锚点】
- 本轮增量：F10 UNICALIB 提供 (a) 官方眼在外/眼在手标定流程与精度参照——P-01 的**无板自标定**用它做离线 GT 对齐（同机先用 UNICALIB 标一次，再跑无板流程比残差）；(b) G1 29-DoF URDF 与 FK 链（pelvis→waist→arm），P-14 直接复用。注意官方 URDF 中 G1 head_link 固定，而 F4 显示演示中头相机被主动控制——评测端头相机静止假设维持，ρ0「重典范化」分支保留。
- 状态：深化中；第一优先级仍是用官方数据实测 (ε_R, ε_t)（假设 A1），新增 UNICALIB 对照实验。

### P-02 桌面 BEV 语义地图记忆【第 1 轮立项 · 本轮深化：字段再扩容】
- 本轮增量：实例新增 `attributes`（color/category——SIG 指代绑定必需，ColorArrangement/FruitSorting 直接消费）与 `obb`（有向包围盒——P-14 障碍集直接消费）；`grasp_affordance` 扩展输出**多假设抓取方位**（P-14 恢复宏用）与**宽度估计**（P-13 用）。
- 状态：深化中；字段接口随 P-12/13/14 冻结。

### P-03 地图条件化 VLA【第 1 轮立项 · 本轮重定位：底座锚定 WLA-Base】
- 本轮增量：底座从「π0/OFT 级自选」重定位为 **UnifoLM-WLA-1.0-Base（Apache-2.0）**——与挑战赛数据/接口同源（F8/F9）、许可证无 NC 风险（F11 对比 VLA-0 的 CC BY-NC-SA）、自带 Dex1 数据管线与立体 image keys；地图条件化通过在 action expert 注入地图 token（prefix/cross-attn）实现；辅助关键点头、对象系解码（P-09）不变。备份底座保留 π0 级。
- 状态：维持（重定位后启动阶段①：WLA-Base + 32k LoRA 基线复现）。

### P-04 3D 一致数据增广 ×32k【第 1 轮立项 · 本轮深化：外部数据入列】
- 本轮增量：stage-0 预训练混入 **UnifoLM_G1_Dex1_DiverseManip_Dataset（双臂 525 + 单臂 468 episodes，F11）**——本体匹配（G1+Dex1）无需适配；五算子（A_pose/A_dist/A_bg/A_obj/A_int）不变，质量门不变。F12 数据冻结 ⇒ 数据侧内卷空间=增广+外部数据，本项优先级微升。
- 状态：立项维持；A_int 原型进行中。

### P-05 评测数据飞轮【第 2 轮重划 · 维持：条件启用】
- F6 本轮 jina 被封，§5 条款仍未核实——闸门维持：仅单任务不计分通道启用，计分数据只落盘。状态：不变。

### P-06 腕相机近距微策略【已并入 P-09 · 记录维持】

### P-07 推理服务与接口工程【第 1 轮立项 · 本轮深化：pivot 辨识实验】
- 本轮增量：F9 给出 pivot_3..5 首个可检验假设（base 相对位姿 xyz 或 torso 分量）；新增离线辨识实验 E-pivot——对数据集 pivot 列与 base/torso 通道做列相关回归，1 天内出结论，保留保守均值回退。
- 状态：随 P-03 落地；E-pivot 本周执行。

### P-08 闭环验证-重试层 VCR【第 2 轮立项 · 本轮深化：子目标感知 + 失败库扩容】
- 本轮增量：验证器输入增加 SIG 的 (G_s, β, frontier)（定义 8）；失败模式库 m1–m5 扩至 **m6 路径受阻/碰撞**（P-14 事件）与 **m7 滑移/堵转**（P-13 事件）；m4 干扰后重定目标改为「frontier 重绑定」——SIG 指明正在执行哪个子目标，重定目标只刷新该子目标的实例绑定。命题 3 期望增益维持（+15–20pp 假设待 E5 实测）。
- 状态：深化中；E5 replay 仍为第一优先级之一（增补 m6/m7 事件统计）。

### P-09 检测锚定对象中心接地 OCG【第 2 轮立项 · 本轮深化：宽度与方位输出】
- 本轮增量：关键点头输出扩展**对象宽度估计**（喂 P-13）与**多假设抓取方位**（喂 P-14 恢复宏「换方位重接近」）；其余规格不变。
- 状态：深化中；E6 维持。

### P-10 单模型合规的权重特化【第 2 轮重划 · 本轮优先级再降】
- 理由：F8 基座同质化后，共享底座的微调质量是主要矛盾；task-arithmetic 合并的边际收益在底座商品化格局下进一步缩水。保留为 P-03 见效后的低优先级消融。状态：低优先级维持。

### P-11 竞赛运营学【第 2 轮立项 · 维持】
- E7 dry-run、提交节奏、ROI 表不变；新增：SIG/CAS/AGC 的验证排期纳入单任务通道迭代日历（F6e）。状态：随 E3 生效。

### P-12 意图子目标图 SIG：Subgoal-Intent Graph（意图理解）【本轮新增】
- **动机**：约 10/32 任务为多物体/多子目标；任务级指令 + 无结构化意图 → 子目标顺序混乱、指代歧义（未见物品+干扰物轴叠加时尤甚）；F6b 人为干扰后重定目标需要「正在执行哪个子目标」的锚点；F6c 预算分配与止损需要子目标粒度。
- **差异**：现有方案（含 WLA-Base 默认用法）把语言作为整体条件 token；本方案在主干上加意图头，输出子目标图 G_s=(V,E)、节点=（指代表达 r_v, 目标谓词 φ_v）、语言-实例绑定 β_t: V→地图实例∪{⊥}、frontier v*_t。**全部监督自动**：episode 内抓取/放置事件即子目标边界，指代由事件对象回填——零人工标注。
- **可行性**：高。头 <20M（主干特征 + 指令编码上 1–2 GPU 天）；绑定消费 P-02 的 attributes（color/category）；消融 E9 直接可测。
- **资源**：1×A100 ×1–2 天 + episodes 自动切分脚本；2 人周。
- **步骤**：① 32k episodes 事件切分 → 子目标监督；② 训意图头；③ 接入验证器（P-08）与恢复宏条件（ρ1/ρ4 用 frontier 重定目标）；④ E9 多物体任务评测（绑定准确率、顺序正确率）。
- **风险**：绑定错误（颜色/类别混淆）→ 置信门控 + 低置信回退纯语言条件；监督噪声（事件切分误差）→ 与 P-08 阶段标注共享规则栈。合规性：头在单一主干上，无第二模型（F6a 安全）。
- **状态**：本轮立项；排在 P-03 基线复现之后启动。

### P-13 连续孔径抓取控制 AGC：Aperture-Grasp Control（灵巧手）【本轮新增】
- **动机**：F7 评测接口只有 1 通道连续孔径（5.5–0.0）；F9 官方管线默认「可选二值化」→ 头部方案大概率二值化闭合；小/脆物体族（ArrangeTestTubes / PickOutBatteries / PlugInEthernet / ZipUp / SyringeWaterTransfer / DisconnectEthernet，≈6 任务）上「闭合推失」是高频失败（B8）。命题 6 给出机制：孔径目标 w+ε 预整形 + 贴靠后限速闭合，把接触后推离概率压低一个量级。
- **差异**：官方默认二值化/通配归一；本方案输出**连续孔径轨迹**：接近段开至 w+margin（P-09 宽度估计），贴靠段按演示习得的限速闭合，抓持段维持；同时夹爪状态成为**信号源**：指令闭合而孔径保持（堵转=接触确认）与孔径回升（滑移）→ m7 事件喂 P-08，孔径<θ ∧ 腕相机含对象 → 抓取成功判定特征。
- **可行性**：高。v0 纯参数化（宽度→孔径映射从 32k 演示自动统计：夹爪闭合时刻的孔径值 vs 对象掩码宽度回归），服务层确定性变换，无第二模型；v1 可选 <5M 小头。
- **资源**：0–0.5 GPU 天（统计挖掘 + 可选小头）；0.5 人周。
- **步骤**：① 32k 挖掘 width→aperture 统计映射与闭合速度谱；② 服务层实现孔径轨迹变换 + m7 检测；③ E10 小物体子集消融（二值 vs 连续：push-out 率、成功率）；④ 宽度置信低时回退二值化。
- **风险**：宽度估计噪声（未见物品轴）→ margin 调度 + 置信回退；堵转检测误报（柔性物体 FoldTowel）→ 任务条件白名单。
- **状态**：本轮立项；v0 一周内可上单任务通道实测。

### P-14 双臂动作屏蔽壳 CAS：Collision-Aware Shield（碰撞避免）【本轮新增 · 本轮押注】
- **动机**：五泛化轴随机化几何（F6b）→ 开环动作块碰撞率结构性非零；碰撞多为「整段报废」型（物品撞出桌面不可恢复）；B9 头部方案无屏蔽。命题 5：盈亏平衡 ρ* = δ/(q_s+δ) ≈ 4.8%（δ=0.02, q_s=0.4），位置/干扰物轴大概率超过。
- **差异**：现有 VLA 对动作块无几何前向检查；本方案在服务层对每个 chunk（T_a=16）做 FK→胶囊 SDF 前向检查（障碍集 = 桌面 OBB ∪ P-02 实例 OBB ∪ 对臂胶囊，URDF 来自 UNICALIB F10），碰撞则截断至最后安全位形 + 可选方位微偏，并发 m6 事件；恢复宏「换方位重接近」消费 P-09 多假设抓取点。**模型无关 → 对 F6a 完全无涉；零训练；<1ms/chunk。**
- **可行性**：高。纯几何代码；接触白名单 W 处理合法桌面接触（FoldTowel 按压、PourOutMedicine 倾倒贴靠）。
- **资源**：0 GPU（代码）；1 人周。
- **步骤**：① UNICALIB URDF 建 FK + 胶囊模型 + 桌面 OBB（P-01 典范化坐标）；② chunk 前向检查 + 截断/投影实现；③ E8 replay 实测 ρ（分轴）、误拦截率、Δsuccess；④ 决策门：全任务 ρ<3% → 降级 log-only；否则启用并调白名单。
- **风险**：过保守拦截合法接触（R-V114）→ 白名单 + E8 门控 + log-only 模式兜底；ee 模式外 joint 模式下投影需 IK → 先只在 ee 模式启用（提交接口二选一，F5）。
- **状态**：本轮立项 · **本轮最值得押注**。

**修剪记录（第 3 轮）**：无删除项；P-10 优先级再降（基座同质化使合并收益缩水）；P-06 并入记录维持；UB-G2 封存维持。本轮为纯增量+深化轮。

## 5. 形式化骨架（新增定义 8/9、命题 5/6；定义 1–7 与命题 1–4 承第 1–2 轮）

### 定义 8（意图子目标图与绑定）
指令 ℓ 与地图 $M_t$ 经意图头得子目标图 $G_s=(V,E)$，节点 $v=(r_v,\varphi_v)$（指代表达，目标谓词），语言-实例绑定 $\beta_t:V\to\mathcal I_t\cup\{\perp\}$，frontier $v^*_t=\arg\min\{\mathrm{depth}(v): v\in V,\ \neg\varphi_v(M_t)\}$。验证器（定义 6）升级为 $V_\psi(M_t,s_t,G_s,\beta_t,v^*_t)$：阶段机在 frontier 内循环 {接近,抓取,搬运,放置}；m4 干扰后重定目标 = 仅刷新 frontier 的 $\beta_t$；止损 m5 在子目标粒度（保 frontier 已达成步骤，弃未开始子目标的追索）。

### 定义 9（动作屏蔽算子）
障碍集 $\mathcal O_t=\text{桌面OBB}\cup\{\text{OBB}(i):i\in M_t\}\cup\text{对臂胶囊}$，接触白名单 $W$（EE-桌面低速接触等）。屏蔽算子
$$\bar a_{t:t+T}=\Pi_{\mathcal C(\mathcal O_t,W)}\!\big(a_{t:t+T}\big),\qquad \mathcal C=\{a:\mathrm{FK}(a_\tau)\cap\mathcal O_\tau=\varnothing,\ \forall\tau\le T\}\ \cup\ W,$$
投影实现为「截断至最后安全位形 + 可选方位微偏（P-09 多假设方位）」，并发事件 m6。

### 命题 5（屏蔽的期望收益与盈亏平衡）
设某泛化轴原始碰撞率 $\rho$，碰撞导致该运行失败概率 1，屏蔽后仍完成任务概率 $q_s$，白名单保守性对无碰撞运行的损失 $\delta$，则
$$p'_{\text{CAS}}=(1-\rho)(p-\delta)+\rho\,q_s\;\Rightarrow\;\Delta p=\rho\,q_s-\delta(1-\rho),\qquad \rho^*=\frac{\delta}{q_s+\delta}.$$
取 $\delta=0.02,\ q_s=0.4$：$\rho^*\approx4.8\%$。关键结构：碰撞的损失是**整段报废**（后续步骤分全部损失），故 $q_s$ 只需中等即可盈利；位置/干扰物轴（几何随机化最强）$\rho$ 预期最高。E8 直接实测 $\rho$；全任务 $\rho<3\%$ 则降级 log-only。

### 命题 6（孔径控制的接触安全与滑移检出）
二值闭合把孔径驱动至硬限位，接触后继续推挤的概率 $\pi_{\text{push}}(w)$ 随物体宽 $w$ 减小/脆性增大而上升；连续孔径控制以目标 $w+\varepsilon$ 预整形、贴靠后限速闭合，接触后位移概率按宽度估计噪声 $\sigma$ 折算为 $O(\pi_{\text{push}}\cdot e^{-\varepsilon/\sigma})$——小物体族期望每任务 +2–6pp。滑移检出：指令闭合而孔径回升（或保持于异常开度）∧ 腕相机光流分歧 ⇒ m7，检出延迟 ≤ n 帧，直接提高 VCR 的 $d$（命题 3 的乘法因子）。

### 命题 1–4（承第 1–2 轮）
整机不变性与标定误差传播（P-01）、干扰物抑制信息论证（P-04）、受控重试期望增益 $p'=p+(1-p)dbq-pf\varepsilon$（P-08）、对象中心不变性（P-09）。均维持；命题 3 的 $d$ 由 m6/m7 新事件源进一步抬升。

## 6. 本轮最大风险

**一句话**：三个新层（SIG/CAS/AGC）的收益都押在「官方底座与头部方案未内建同类机制」上——若 WLA 底座微调后的默认行为已含隐式碰撞规避或评测栈对夹爪统一整形，P-13/P-14 边际收益缩水、P-12 的绑定增益被底座语言理解吞没；因此 E8/E10/E9 必须按此排序尽早走单任务不计分通道（F6e）实测，而非先做工程封装；同时 §2.3–§6 合规闸门（F6）维持，正式启用任何训练侧用法前必须拿到 §5 条款原文或官方书面确认。

## 7. 外部信息来源（检索日期：2026-12-05）

1. UniBot 官网：https://unibot.unitree.com （首页 / challenges.html——任务集、得分点、参赛七步；leaderboard.html、runs.html——均「Coming Soon」）
2. 规则手册（§1–§2.2 承第 2 轮核实；★本轮 r.jina.ai 401 封禁、直抓为 JS 壳，§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. ★ UnifoLM-WLA-1.0（README / 开源计划 / Action Expert 训练指南）：https://github.com/unitreerobotics/unifolm-wla ；★ 动作/状态处理规范：…/docs/robot_action_state_processing_en.md ；模型：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
4. ★ UNICALIB v0.2.1（官方标定工作台 + G1 URDF）：https://github.com/unitreerobotics/uni_calib
5. 数据集合集（32×G1_Dex1_*、时间戳 2026-10-14）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；数据卡（夹爪 1 通道 5.5–0.0）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ；★ DiverseManip：https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-diversemanip-dataset ；★ UnifoLM-VLA-0（CC BY-NC-SA）：https://huggingface.co/collections/unitreerobotics/unifolm-vla-0
6. 提交仓库（无新 commit，v2 @2026-08-21）：https://github.com/unitreerobotics/unibot_submission ；GitHub org repos API
7. 外部检索：r.jina.ai（401 封禁）、DuckDuckGo html/lite 与 Bing（零命中）——本轮无第三方报道可得
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R3 产物：SC2M-3 = SC2M-2 ⊕ SIG ⊕ AGC ⊕ CAS（单基座 + 闭环脚手架）

> **灵感循环**：意图理解 / 灵巧手 / 碰撞避免（session r1 · 第 3 轮）
> **算法名称**：SC2M-3（SC2M-2 的增量升级，地基与 VCR/OCG 不变）
> **核心思想**：底座同质化时代（官方 WLA-Base + 官方数据 + 官方微调代码全部开源，F8/F9）的差异化 = **闭环脚手架五层**：地图（P-02）→ 意图（SIG：指令+地图→子目标图/指代绑定/frontier，全监督自动）→ 验证（VCR：子目标感知，失败库 m1–m7）→ 屏蔽（CAS：FK+胶囊 SDF 对动作块前向检查，零训练零合规风险）→ 孔径（AGC：宽度→连续孔径轨迹 + 滑移/堵转信号，对官方「默认二值化」的免费精度增益）。底座锚定 UnifoLM-WLA-1.0-Base（Apache-2.0，与挑战赛数据/接口同源）。
> **对接赛事**：Unitree UniBot-V1。本轮新核实：评测本体 = G1 + Dex1（1 通道连续孔径 5.5–0.0）；官方底座与处理规范开源（54 维统一动作、夹爪可选二值化）；UNICALIB 官方标定工作台与 G1 URDF。来源与检索日期见想法区 §0/§7。

---

## 0. 赛事事实 → 设计决策映射（第 3 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F3/F7：本体 = G1 + Dex1，夹爪 1 通道连续孔径 5.5–0.0 | 模块 J（AGC）：连续孔径轨迹取代二值化；宽度→孔径映射自动统计 |
| F8：WLA-Base 开源（Apache-2.0）+ 微调/服务代码，开源计划含挑战赛数据 | P-03 底座锚定 WLA-Base；「基座商品化 → 脚手架差异化」总策略 |
| F9：官方规范夹爪「可选二值化」、54 维统一动作、base pose [35:41] | AGC 差异化依据；pivot_3..5 假设 → E-pivot 辨识实验 |
| F10：UNICALIB（官方标定 + G1 29-DoF URDF） | P-01 离线 GT 对照；模块 K（CAS）的 FK/胶囊模型来源 |
| F11：DiverseManip 本体匹配额外数据；VLA-0 为 CC BY-NC-SA | P-04 stage-0 混入；底座许可证排除 VLA-0，选 WLA-Base |
| F6：§2.3–§6 仍未抓取（jina 被封） | P-05 合规闸门维持；CAS/AGC 的「模型无关、确定性」设计优先（天然合规） |

## 1. 系统总览（SC2M-3）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，8765..8765+N-1，每任务 10 次运行 × 180s）
   │  obs: 4×RGB(头立体对+双腕) + 双臂 7-DOF + EE pose + 夹爪(1ch, 5.5–0.0 连续) + lower_body[15] + language
   ▼
┌──────────────────────── 选手服务器（单基座 + 闭环脚手架 · 单模型合规） ────────────────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                        │
│      ├── [A] 自标定与典范化（reset 1–2s；UNICALIB URDF/FK 复用；ρ0 重典范化分支）  〔R1+R3〕      │
│      ├── [B] 感知闭环线程（10Hz 异步：立体深度 + YOLO-World + SAM2 + 关键点/宽度/方位头）        │
│      │       → M_t：实例(+attributes: color/category, +obb) + 目标槽 + 干扰物 + 位移             │
│      │         + grasp_affordance(多假设方位, 宽度)                            〔R2+R3 字段扩容〕│
│      ├── [I] SIG 意图头（<20M）：(ℓ, M_t) → G_s=(V,E), β_t, frontier v*      〔本轮新增〕        │
│      ├── [H] VCR 验证器（子目标感知；m1–m7；滞回仲裁→恢复宏 ρ1..ρ7）           〔R2+R3 扩容〕     │
│      ├── [C] VLA 策略路径：WLA-Base(LoRA 32k) + 地图 token + frontier token                     │
│      │       动作解码：对象系 δ（置信高）↔ 地图系（置信低），门控切换          〔R2+R3 重定位〕   │
│      │           chunk(T_a=16, 相对 EE 位姿)                                                   │
│      │         ▼                                                                               │
│      ├── [K] CAS 屏蔽壳：FK→胶囊 SDF vs 桌面OBB∪实例OBB∪对臂；碰撞→截断/投影+m6 〔本轮新增〕     │
│      └── [J] AGC 孔径控制：宽度→开度预整形→贴靠限速闭合；滑移/堵转→m7          〔本轮新增〕       │
│              （K、J 均为服务层确定性变换：零训练、<1ms、对 F6a 无涉）                            │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（E-pivot 辨识前保守均值）
   ▼
```

## 2. 模块规格

### 模块 A：自标定与典范化〔R1，本轮获得官方 GT 锚点〕
规格同 R1/R2。增量：① 离线用 UNICALIB（F10）对同一台机标定一次作 GT，无板自标定残差与之对齐（P-01 假设 A1 的对照实验）；② FK 链（pelvis→waist→arm，G1 29-DoF URDF）与胶囊几何由 UNICALIB 仓库导出，供模块 K 使用。

### 模块 B：BEV 语义地图〔R1/R2，字段再扩容〕
实例字段：`slot_binding`、`displacement_since_seen`、`stale_Σ`（承前）＋新增 **`attributes{color,category}`**（SIG 绑定；ColorArrangement/FruitSorting 直接消费）、**`obb`**（有向包围盒，CAS 障碍集）、`grasp_affordance` 扩展为**多假设抓取方位**（CAS 恢复宏）与**宽度估计**（AGC）。

### 模块 I（新增）：SIG 意图子目标头
| 项 | 规格 |
|---|---|
| 输入 | 指令 ℓ 编码 + 地图实例 token（含 attributes）+ 本体阶段 |
| 输出 | 子目标图 G_s=(V,E)：节点=（指代表达 r_v, 谓词 φ_v）、绑定 β_t、frontier v*_t |
| 监督 | **全自动**：episode 内抓取/放置事件切分子目标；指代由事件对象回填到实例（类别/颜色属性来自 attributes）；零人工标注 |
| 结构 | 主干特征 + 指令编码上的 <20M 头（图解码器），1–2 GPU 天 |
| 消费方 | VLA frontier token 条件（模块 C）、验证器子目标化（模块 H）、恢复宏重定目标（ρ1/ρ4）、预算分配与止损粒度（模块 F） |
| 合规 | 头挂单一主干，无第二模型（F6a 安全） |

### 模块 J（新增）：AGC 连续孔径控制
| 项 | 规格 |
|---|---|
| v0（参数化，零训练） | 32k 统计挖掘：夹爪闭合时刻孔径值 vs 对象掩码宽度 → width→aperture 回归 + 闭合速度谱（按物体族分桶：脆/小/柔） |
| 孔径轨迹 | 接近段开至 w+margin（宽度置信调度）；贴靠段限速闭合至接触（堵转=孔径保持）；抓持段维持 |
| 信号 | 指令闭合∧孔径回升 → m7 滑移；指令闭合∧孔径保持于异常开度 → 接触/堵转判定；孔径<θ ∧ 腕相机含对象 → 抓取成功特征（喂模块 H） |
| v1（可选） | <5M 孔径头（对象族条件），仅在 v0 残差大时启用 |
| 回退 | 宽度置信低 → 官方默认二值化（永不劣于基线） |
| 合规 | 服务层对模型输出 chunk 的确定性后处理变换，非模型（F6a 无涉） |

### 模块 K（新增）：CAS 双臂动作屏蔽壳
| 项 | 规格 |
|---|---|
| 模型 | FK：UNICALIB G1 29-DoF URDF；几何：连杆胶囊 + 桌面 OBB（典范化系 W，模块 A 提供）+ 实例 OBB（模块 B）+ 对臂胶囊 |
| 检查 | chunk 内 16 位姿逐点前向：d_min = min SDF；d_min<0（含安全裕度 2cm）→ 碰撞 |
| 投影 | 截断至最后安全位形；可选方位微偏（P-09 多假设方位，±15° 内）；发 m6 事件（含受阻方位，供恢复宏 ρ6 换向重接近） |
| 白名单 W | EE-桌面低速接触（FoldTowel 按压、PourOutMedicine 贴靠）；任务条件启用表 |
| 成本 | 零训练；<1ms/chunk；仅在 ee 模式启用（joint 模式需 IK，先不支持，F5 二选一） |
| 合规 | 确定性几何过滤器，非模型（F6a 完全无涉） |

### 模块 H：VCR 验证器〔R2，本轮扩容〕
失败模式库扩至 m1–m7：m1 目标位移、m2 抓空、m3 中途掉落、m4 外部移动（**frontier 重绑定**：SIG 指明子目标，仅刷新该子目标绑定）、m5 预算止损（子目标粒度：保 frontier 已达成步骤）、**m6 路径受阻/碰撞（模块 K 事件）→ ρ6 换方位重接近**、**m7 滑移/堵转（模块 J 事件）→ ρ7 贴靠重闭合**。验证器输入增加 (G_s, β_t, v*_t)；训练监督沿用 R2 自动标注 + J/K 事件注入。滞回仲裁不变。

### 模块 C：VLA 策略路径〔R1/R2，底座重定位〕
底座 = **UnifoLM-WLA-1.0-Base**（Apache-2.0；与挑战赛数据/接口同源 F8/F9；自带 Dex1 管线与立体 image keys）。①阶段：32k LoRA 基线复现（官方 train_action_expert 路径）；②阶段：地图 token + frontier token 注入 action expert（prefix/cross-attn），对象系解码（P-09）不变；备份底座 π0 级保留。stage-0 预训练混入 DiverseManip（F11）。

### 模块 D/F〔R2 维持 + 小增量〕
D：五算子不变 + stage-0 外部数据混入。F：180s 预算计时贯穿；新增 **E-pivot**：对 pivot 列与 base rel-pose/torso 通道做列相关回归（F9 假设），1 天出结论；保守均值回退维持。

## 3. 伪代码（关键增量：SIG 前沿 + CAS 屏蔽 + AGC 孔径）

```python
class SC2M3Policy(SC2M2Policy):
    def __init__(self):
        super().__init__()                              # R2 全栈：VLA/检测/立体/地图/标定/验证器
        self.sig      = SubgoalHead(<20M)               # 模块 I：意图子目标图
        self.shield   = CollisionShield(URDF_G1_29dof, margin=0.02, whitelist=W)  # 模块 K
        self.aperture = ApertureCtl.from_stats('width2aperture.pkl', margin_sched=True)  # 模块 J

    def reset(self, port_id):
        super().reset(port_id)                          # 自标定 + 地图初始化（R1）
        self.budget.start(); self.retries.clear()

    def get_action(self, obs):
        pid, t_rem = current_port(), self.budget.remaining()
        M = self.maps[pid].latest()                     # 异步地图（含 attributes/obb）
        g = self.sig.update(obs.language, M)            # (G_s, β, frontier)——意图锚点
        stage, mode, conf = self.verifier(M, obs, g)    # 子目标感知验证器（m1–m7）

        if mode != "ok" and self._hysteresis_ok(stage, mode) \
           and self.retries[stage] < 2 and t_rem > 40:
            self.retries[stage] += 1
            chunk = self._recovery_chunk(mode, M, obs, g)   # ρ1..ρ7；ρ1/ρ4 用 g.frontier 重定目标
        else:
            chunk = self.vla.act(obs, M, g.frontier_token, T_a=16,
                                 action_frame=("object",) if self.ocg.conf(pid) > 0.5 else "map")
            chunk = self.shield.filter(chunk, M.obstacles(), mode_ee=True)   # 模块 K：<1ms；碰撞→截断+m6
            chunk = self.aperture.post(chunk, width=self.ocg.width(pid),     # 模块 J：连续孔径
                                       fragile=self.aperture.family(obs.language))
            if self.aperture.slip_or_jam(obs):                               # m7 事件 → 下轮仲裁
                self.verifier.register("m7")
        self.prev_chunk_tail = tail(chunk)
        return self._pack(chunk)                        # joint/ee + gripper(连续) + pivot[7]
```

离线挖掘（模块 J 的 v0 统计，零人工）：
```python
def mine_aperture_stats(episodes):                      # 32k episodes → width2aperture 映射
    samples = []
    for ep in episodes:
        w = mask_width_at(ep.grasp_close_t)             # 对象掩码宽度（P-09 栈复用）
        a = ep.gripper[ep.grasp_close_t]                # 闭合时刻孔径（5.5–0.0 连续）
        v = closing_velocity(ep.gripper, ep.grasp_close_t)
        samples.append((w, a, v, family(ep.task)))      # 脆/小/柔分桶
    return regress_per_family(samples)                  # + 滑移负样本：闭合后孔径回升段
```

## 4. 形式化要点

- **命题 5（CAS 期望收益）**：$\Delta p=\rho\,q_s-\delta(1-\rho)$，盈亏平衡 $\rho^*=\delta/(q_s+\delta)\approx4.8\%$（$\delta{=}0.02,q_s{=}0.4$）；碰撞是「整段报废」型失败（后续步骤分全失），故 $q_s$ 中等即盈利；增益集中于位置/干扰物轴（几何随机化最强）。
- **命题 6（AGC 接触安全）**：连续孔径（目标 $w{+}\varepsilon$ 预整形 + 限速闭合）把接触后推离概率压至 $O(\pi_{\text{push}}\cdot e^{-\varepsilon/\sigma})$；m7 滑移检出抬升命题 3 的 $d$；小物体族（≈6/32 任务）期望每任务 +2–6pp。
- **定义 8（SIG）**：意图头输出 $G_s,\beta_t,v^*_t$；验证器与止损在子目标粒度运作；m4 重定目标 = frontier 重绑定。
- **延迟预算**：SIG <3ms（1Hz 更新）；CAS <1ms/chunk；AGC <0.1ms（查表）；其余沿用 R2（策略路径 80–150ms，p99≤150ms，验证器 <1ms）。

## 5. 实验设计（E1–E7 沿用 R1/R2；新增 E8–E10、E-pivot）

### E8 CAS 几何 replay（本轮第一优先级）
A_pose/A_int 扰动 replay 过屏蔽壳：实测**分轴碰撞率 ρ**、误拦截率、Δsuccess、白名单命中分布。决策门：全任务 ρ<3% → 降级 log-only；单轴 ρ>8% → 该轴启用 + 调裕度。附：把「碰撞→整段报废」比例从数据中实测（验证 q_s 假设）。

### E9 SIG 多物体评测
OrganizeStationery/FruitSorting/ColorArrangement/PackBag/OrganizeBookshelf 上：绑定准确率（指代→实例）、子目标顺序正确率、消融（raw 语言条件 vs frontier token）；m4 重绑定在 A_int replay 上的重定目标正确率。

### E10 AGC 小物体消融
ArrangeTestTubes/PickOutBatteries/PlugInEthernet/ZipUp/SyringeWaterTransfer 子集：二值 vs 连续孔径的 push-out 率、成功率、m7 检出延迟/精度；宽度置信回退路径验证。

### E-pivot 离线辨识
数据集 pivot[7] 列 vs base rel-pose [35:41]/torso 通道列相关回归 → pivot_3..5 假设裁决；结论同步官方渠道确认。

### E5 增补
失败模式统计加入 m6/m7 事件源；「可恢复失败占比 ≥40%」决策门维持。

## 6. 资源预算（第 3 轮增量）

| 项 | 量 |
|---|---|
| CAS | 0 GPU（纯几何代码 + URDF 导出）；1 人周 |
| AGC v0 | 0–0.5 GPU 天（统计挖掘）；0.5 人周 |
| SIG | <20M 头，1–2 GPU 天 + 切分脚本；2 人周 |
| WLA-Base 基线复现（P-03 阶段①） | LoRA：8×A100 数天（官方路径） |
| 推理服务 | 不变；SIG<3ms + CAS<1ms + AGC<0.1ms 余量充足 |

## 7. 创新点状态表（跨轮维护 · 第 3 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | (ε_R,ε_t) 实测 + UNICALIB GT 对照 |
| P-02 | BEV 语义地图（+attributes/obb） | 深化 | 字段接口随 I/J/K 冻结 |
| P-03 | 地图条件化 VLA（底座=WLA-Base） | 重定位 | 阶段① LoRA 基线复现 |
| P-04 | 3D 一致增广（+外部数据 stage-0） | 立项 | A_int 原型 + DiverseManip 混入 |
| P-05 | 评测数据飞轮 | 条件启用（§5 未核实） | 归因报告先行 |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot） | 立项 | E-pivot 本周执行 |
| P-08 | VCR 闭环验证-重试（m1–m7） | 深化 | E5 replay + m6/m7 事件统计 |
| P-09 | OCG 对象中心接地（+宽度/方位） | 深化 | 检测栈训练 + E6 |
| P-10 | 权重合并单模型特化 | 低优先级 | P-03 见效后再议 |
| P-11 | 竞赛运营学 | 立项 | E7 dry-run + 提交节奏表 |
| P-12 | SIG 意图子目标图 | **本轮立项** | 切分脚本 + E9 |
| P-13 | AGC 连续孔径控制 | **本轮立项** | v0 统计挖掘 + E10 |
| P-14 | CAS 双臂动作屏蔽壳 | **本轮立项 · 押注** | E8 几何 replay |

## 8. 风险表（新增 R-V114–R-V117；R-V101–113 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V114 | CAS 过保守拦截合法桌面接触 | 白名单 W + E8 门控 + 裕度 2cm | log-only 模式（零风险兜底） |
| R-V115 | AGC 宽度估计噪声（未见物品轴） | margin 调度 + 置信回退二值化 | 官方默认二值化（永不劣于基线） |
| R-V116 | SIG 绑定错误（颜色/类别混淆） | 置信门控 + 低置信回退纯语言条件 | 关闭 frontier token，验证器退回 R2 阶段机 |
| R-V117 | 官方底座/评测栈已内建同类机制（同质化反噬） | E8/E10/E9 尽早走单任务通道实测 | 工程封装退化为归因日志（沉没成本 ≤1 人周/项） |
| （承）R-V112 | 手册 §5 数据留存条款未核实 | P-05 单任务通道限定 + 计分数据只落盘 | 彻底关闭训练侧使用 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-14 CAS 双臂动作屏蔽壳**——零训练、<1ms、确定性合规，把五泛化轴随机化几何造成的「整段报废」失败变成有界重试（盈亏平衡 ρ*≈4.8%，E8 一周内可把 ρ 从假设变实测），在官方底座开源、人人微调同一 WLA-Base 的同质化格局里，它是单位投入期望收益最高、且对 F6a 单模型规则零解释风险的差异化保险；其 m6 事件同时反哺 P-08 的检出率 d，与 AGC/SIG 构成互不重复的脚手架三件套。

## 10. 来源（检索日期 2026-12-05）

1. https://unibot.unitree.com （challenges.html / leaderboard.html / runs.html）
2. 规则手册 §1–§2.2（承第 2 轮；§2.3–§6 本轮仍未能抓取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. ★ UnifoLM-WLA-1.0：https://github.com/unitreerobotics/unifolm-wla （README、docs/robot_action_state_processing_en.md、docs/train_action_expert_en.md）；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
4. ★ UNICALIB：https://github.com/unitreerobotics/uni_calib
5. ★ 数据集合集与数据卡：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ；https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-diversemanip-dataset ；https://huggingface.co/collections/unitreerobotics/unifolm-vla-0
6. 提交仓库（v2 @2026-08-21，无新 commit）：https://github.com/unitreerobotics/unibot_submission ；GitHub API（org repos, commits）
7. 外部检索：r.jina.ai（401）、DuckDuckGo（html/lite 零命中）、Bing（零命中）——无第三方报道
<!-- ARTIFACT:END -->