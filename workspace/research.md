<!-- IDEA:START -->
# 灵感循环 · UniBot 赛道 · 第 1 轮（灵感词：运动学 / 价值对齐 / 深度学习）

> 检索日期：2026-12-25。研究对象锁定「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com）：Unitree G1 平台、DAPTO 2 任务集、32 项真机桌面操作任务、32,000 演示 / 169 小时、五类泛化 × 每类 2 次、每任务 10 次评测、单次 ≤180s、通才赛道按 32 任务平均成功率排序。前 16 轮 DCDA→DSDA→RWGA→ELLA→CTO-GA 的「可认证现场智能体」线程本轮**修剪归档**：其可迁移遗产——泛化缺口 $\mathcal{G}_{gen}$、校准、成本敏感门、任务/物体熟悉度——被移植为参赛策略工具（弃权在排行榜语境下不得分，故全部转译为「重试 / 重感知 / 保守回退」），竞技场本体不再展开。

## 一、先核实，再思考（本轮检索要点，均注明来源与检索日期）

1. **赛事结构**（参赛手册第 1-2 章，经 r.jina.ai 代理抓取，2026-12-25，https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh）：仅设通才模型赛道，**同一模型完成全部 32 任务，不得混合使用多个模型**（内部 ensemble / 多 adapter 是否越界待官方澄清——记为规则缺口 R1）；模型类型不限（World Model、VLA 均可）；选手自部署推理服务，平台经远程 API 调用，不托管算力；每任务 10 次评测 = 5 类泛化各 2 次（位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰）；单次 ≤180s 超时即失败并按执行情况计步骤分；排序：32 任务平均成功率 → 平均步骤分 → 提交日期早者优先。
2. **接口规范**（github.com/unitreerobotics/unibot_submission，2026-12-25）：单 policy 类（metadata / get_action / reset）；control_space = joint|ee **互斥**；obs_delta_indices 同时决定「发送哪些观测」与「每键时间堆叠」；image_resize 可降采样；action_chunk_size ≥ 1；token 双重校验（握手 + 每步）。观测含 4 相机（左右高位 + 双腕，480×640 RGB）、双臂 7-DOF 关节态、双 EE pose（base 系 xyz+rpy）、双夹爪 1-DOF（Dex1）、lower_body 15 维、自然语言指令；动作含共享 pivot[7]（下身/腰部目标）+ 夹爪 + 所选空间的双臂目标。部署需开 **N 个连续端口（8765 起）**，每端口对应一台真机的完整交互；允许共享推理后端但**必须并发安全且跨端口状态隔离**。官方**记录每步响应时延及其波动、返回动作的统计规律**，可能与成绩一并公布——「交互可信度」是隐性第三排序键。
3. **数据资产**（HF collection unitreerobotics/unibot-v1-challenge-dataset 与 G1_Dex1_PlugCharger README，2026-12-25）：32 任务各约 1,000 episodes（LeRobot v3.0，AV1 480×640@30fps）；相机为**头部双目（已校正，可重建深度）**+ 双腕；状态含 base/torso 双系 EE pose、躯干位姿、D435 位姿、腿部/腰关节；动作含 base_command / pivot / torso——**全身移动操作数据**。规则手册 2.2：每队可获得全部 32 任务真机数据用于训练与调试。
4. **榜单现状**（官网 leaderboard.html + leaderboard_data.json，2026-12-25）：页面被「Coming Soon」遮罩；页内 JS 注释与 JSON 元数据（`"generated_from": "gen_leaderboard.py"`）**明确标注当前榜单是随机生成的占位数据**。占位画像与「榜首 <30%」量级一致（榜首 29.7%，其余 20.5%–28.5%），且占位任务名与 HF 任务集存在出入（如 "Open Pill Bottle" 不在 HF 32 任务集）——**故占位数字只作量级与画像参考，不作实据**；官方「得分点（满分 100）」细则表格需登录权限，本轮未取得（缺口 R2）。

## 二、灵感词的直觉解释（先画面，后定义）

- **运动学**：像外科医生手腕上的解剖学——知道自己的手最长能伸到哪、腕怎么转才不别扭。G1 的臂是 7-DOF 冗余机械臂：同一腕部位姿对应无穷多组肘/肩姿态，腰（pivot[7]）还能升降前倾参与定位；头部双目已校正意味着可以低成本重建桌面工作空间的深度。「先在纸面上算清可达与不可达，再让网络补语义」，是把端到端黑盒的试错变成带几何约束的搜索。当前所有头部原型都把 7-DOF + 腰部当成纯学习问题，运动学先验是被浪费的低垂果实。
- **价值对齐**：像学生按评分细则答题而不是默写标准答案。官方每任务有显式「得分点（满分 100）」、成功之外还给步骤分——评测在奖励「过程推进得对不对」，而行为克隆只对齐「演示长什么样」。本轮价值对齐取三义：①**对齐评分结构**（过程奖励：让模型知道「做到哪一步算几分」）；②**对齐人类意图**（人为干扰把物品挪走后，正确行为是回到任务目标重新感知，而不是跟原轨迹较劲）；③**防 reward hacking 与元决策**（把物品碰倒进目标区不应得分；180s 内「何时放弃当前尝试、及时重试」是对齐期望得分的战略选择）。
- **深度学习**：像见多识广的通才学徒——从 169 小时演示里长出手感，但对没见过的桌布、没见过的杯子仍会自信地错。本轮取四个具体抓手：VLA 微调（宇树官方已开源 UnifoLM-VLA-0、ER-1/ER-Flow、WLA-1.0 可作基座；WMA-0 世界模型 gated 待申请）、世界模型做反事实增广与动作块打分、任务簇参数高效适配抑制 32 任务负迁移、把不计分测试通道与公开评测视频当免费数据源的主动学习闭环。

## 三、对头部方案瓶颈的判断（基于占位画像 + 公开基座，数字不作实据）

1. **分布错位**（第一嫌疑）：官方数据是标准场景，评测是五轴泛化；不做针对评测轴的定向增广，模型在「新背景 / 新物品 / 物品被挪」上回退到训练分布行为——这正好是 10 次评测里 8 次的场景。
2. **目标错位**（第二嫌疑）：BC 对齐演示轨迹，评测奖励得分点与成功率；模型会「像演示」但不会「得分」——占位画像中平均时长仅 ~44s（远未到 180s 上限），说明失败主因是卡死 / 误放 / 空抓，而非超时，即缺乏「持续推进得分」的压力。
3. **几何接地缺失**（第三嫌疑）：插拔、拉链、倒注、注射器等接触丰富任务对毫米级对准敏感，纯视觉动作块无 IK / 伺服兜底，在位置泛化轴上一偏就全盘皆输。
4. **人为干扰闭环缺失**（第四嫌疑）：开环长 chunk 在物品被挪后仍朝旧目标执行；干扰占每任务 2/10 权重。
5. **服务工程被忽视**：时延抖动与动作统计直接影响可信度评估；N 端口并发与状态隔离是官方点名警告的两大雷区——这部分增益与模型无关，却常被纯研究型队伍漏掉。

## 四、本轮创新点清单 v1（B1–B10；种子版，下轮按「深化 / 修剪」迭代，完整字段见产物区）

| 编号 | 创新点 | 灵感词 | 状态 |
|---|---|---|---|
| B1 ★ | 得分点对齐的过程奖励模型（milestone-weighted BC + best-of-N 重排） | 价值对齐×深度学习 | 新增 |
| B2 ★ | 解析运动学接地层：ee 意图 + IK + 腰部零空间 + 可达性先验 | 运动学 | 新增 |
| B3 | 五泛化轴定向增广管线（背景/干扰物/位置/未见物品离线合成） | 深度学习/数据 | 新增 |
| B4 | 人为干扰恢复：检测→截断→重感知→重抓取 | 价值对齐×运动学 | 新增 |
| B5 | 任务簇适配器与负迁移抑制（受 R1 合规约束） | 深度学习 | 新增·待核实 |
| B6 | 世界模型闭环增广与 best-of-N 打分（UnifoLM-WMA-0） | 深度学习 | 新增·待申请 |
| B7 | 类别级抓取先验应对未见物品（仿真抓取库 + VLM 识别） | 运动学×深度学习 | 新增 |
| B8 | 服务工程：并发批处理、时延 p99、chunk×分辨率协同设计 | 工程 | 新增 |
| B9 | 主动学习闭环：单任务通道 + 运行视频失败归因 | 工程×深度学习 | 新增 |
| B10 | 快慢系统：VLA 粗规划 + 视觉伺服精执行 + 180s 预算管理 | 运动学×工程 | 新增 |

## 五、形式化小件（编号 476–483，延续前轮符号）

476. **评测张量与排序泛函**：$S\in\{0,1\}^{32\times10}$，$G(i,r)\in\{\text{pos},\text{distr},\text{bg},\text{novel},\text{human}\}$；$\text{Score}=(\overline{S},\ \overline{\text{step}},\ t_{submit})$ 按字典序。
477. **得分点对齐目标**：$L = L_{BC} + \lambda_m\sum_m w_m\,\mathrm{CE}(\hat p_m, \mathbb 1[m_m]) + \lambda_p\,\mathbb E_{\text{PRM}}[\Delta\text{step}]$；PRM $\hat p_m(o_{\le t})$ 逼近官方步骤分。
478. **运动学接地投影**：$a_t=\Pi_{\mathcal K}(\hat a_t)=\arg\min_{q\in Q_{free}}\|\mathrm{FK}(q)-\hat p_{ee}\|^2+\lambda_{post}\|q-q_{prior}(\text{task})\|^2\ \ s.t.\ \|\mathrm{FK}(q)-\hat p_{ee}\|\le\varepsilon$；$Q_{free}$ 含关节限位与自碰撞；不可达时经腰部零空间重定向。
479. **泛化轴增广算子**：$\mathcal T_{pos}/\mathcal T_{bg}/\mathcal T_{distr}/\mathcal T_{novel}$ 作用于 $(o,a,\tau)$；不变式：增广不得改变真值里程碑集合 $M(\tau)$。
480. **干扰恢复控制器**：$d_t=D(o_t,o_{t-k})$；$d_t>\delta$ → 截断当前 chunk → 重定位目标 → 重规划；误触发率受 $\varepsilon_{fp}$ 上限约束。
481. **簇路由（受 R1 约束）**：$\mathrm{adapter}=\mathrm{route}(\text{language})$，$\sum_c\gamma_c=1$；若 R1 否决内部多模型 → 蒸馏为单权重或退化为多任务头。
482. **交互可信度**：$p99(\text{get\_action})\le B_{lat}$ 且动作统计与训练分布距离 $\le\varepsilon_{act}$；两者进入官方可信度评估。
483. **联合目标**：$\max\ \mathbb E[\text{Score}]\ \ s.t.\ \text{可信度约束}\wedge\text{R1/R2 合规约束}$；本轮押注 $\arg\max = B1\times B2$ 组合。

## 六、下轮迭代纪律（深化与修剪，不推倒重来）

- **深化**：申请账号拿得分点细则（R2）与全量数据后，把 B1/B2 合并成可跑的最小闭环；补检索 GigaBrain-0、π0.5、GR00T N1.5、MolmoAct 的公开真机成功率作对照基线。
- **修剪**：若官方对 R1 的答复否定内部多模型，B5 降级为「单模型多任务头」；若 WMA-0 申请受阻，B6 降级为自训小型 latent 动力学模型。
- **准入判据**：任何新点必须回答「能否提高 32 任务平均成功率或步骤分，或降低交互可信度风险」，三者皆否即不入清单。

**本轮最大风险（一句话）**：在官方得分点细则（R2）与真实榜单公开之前，B1 的过程奖励可能对齐到与官方不一致的里程碑、B2 的 IK 层可能与真机标定存在系统偏差——两把「聪明刀」都可能在看不见的评分尺与标定尺上打滑，故一切迭代必须先过不计分的单任务测试通道，再上排行榜。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 赛道第 1 轮（运动学 / 价值对齐 / 深度学习）

## 0.1 赛事事实卡（检索日期均为 2026-12-25）

| 条目 | 内容 | 来源 |
|---|---|---|
| 赛事 | UniBot 世界挑战赛（宇树科技），聚焦人形机器人真实世界泛化操作 | https://unibot.unitree.com |
| 启动 | 2026-07-10 官宣，「物理 AI UniBot 世界挑战赛」 | https://news.qq.com/rain/a/20260710A09S2Q00 |
| 平台 / 任务集 | Unitree G1 人形机器人；DAPTO 2 挑战套任务集 | 同上 + 参赛手册 |
| 赛道 | 仅「多任务通才模型」赛道计分（单模型 × 全部 32 任务）；单任务测试通道不计分；模型类型不限（World Model / VLA 均可），不得混合多模型 | 参赛手册 §1.2（https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh，经 r.jina.ai 代理） |
| 评测协议 | 每任务 10 次独立运行 = 5 类泛化 × 各 2 次：位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰；单次 ≤180s，超时记失败并计步骤分 | 参赛手册 §2.1 |
| 排序键 | 32 任务平均成功率 → 平均步骤分 → 提交日期早者 | 参赛手册 §1.2 |
| 数据 | 32,000 episodes / 169 小时真机数据（32 任务各约 1,000 episodes，LeRobot v3.0，AV1 480×640@30fps）；每队可获全部 32 任务数据 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset + 手册 §2.2 |
| 数据细节 | 相机：头部双目（已校正）+ 双腕；状态：双臂 7-DOF、双 EE pose（base/torso 系）、lower_body 15、躯干 / D435 位姿；动作：arm 7-DOF、gripper 1-DOF（Dex1，5.5→0.0 开→合）、lower_body 15、base_command 4、pivot 7、torso 6 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/README.md |
| 接口 | 单 policy 类：metadata（control_space=joint\|ee 互斥、obs_delta_indices、image_resize、action_chunk_size、token）/ get_action(obs)→动作块 / reset()；token 握手+每步双校验；msgpack+websockets | https://github.com/unitreerobotics/unibot_submission |
| 部署 | N 个连续端口（8765 起），每端口对应一台真机完整交互；允许共享推理后端但须并发安全 + 跨端口状态隔离；官方记录每步时延及波动、动作统计规律，可能随成绩公布（可信度评估） | 同上 §5–6 |
| 官方模型生态 | UnifoLM-VLA-0（单策略完成 12 类复杂操作；CC BY-NC-SA 4.0）、UnifoLM-VLM-Base（Qwen2.5-VL 底）、UnifoLM-ER-1 / ER-Flow（Qwen3-VL 底）、UnifoLM-WLA-1.0、UnifoLM-WMA-0-Base/Dual（世界模型，gated） | https://huggingface.co/api/models?author=unitreerobotics（2026-12-25） |
| 数据集开源时间 | 2026-10-15 前后（collection 更新于 Oct 14） | https://superdata-robotai.com/datasets/unibot-v1-challenge/ |

## 0.2 榜单现状与占位画像（重要免责）

- leaderboard.html 被「Coming Soon」遮罩；页内 JS 注释自述「The real, **randomly-generated** leaderboard is rendered here purely to sit (blurred) behind the overlay」；leaderboard_data.json 首字段 `"generated_from": "gen_leaderboard.py"`。**当前所有榜单数字均为占位数据**。
- 占位 8 模型（成功率 / 步骤分）：MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit-v1.5 25.9/34.4、DM0 23.5/31.7、PI-0.5 22.8/30.6、GigaBrain-0 22.6/29.5、GR00T N1.5 20.5/28.1；`specialist: []` 印证仅通才赛道。
- 占位数据的**合法用途**：①结构可信（success_rate / avg_duration_sec / step_score 三元组、按成功率→步骤分排序）；②量级参考（榜首 <30%，与外部提示一致）；③命名画像暗示预期竞品原型：开源 VLA 系（MolmoAct / GR00T / π0.5 风）、世界模型系（DreamZero / GigaBrain-0 风）、混合系（WALL / GigaBrain）。**数字与队伍名均非官方实榜**，待公开后复核。
- 占位画像的三个跨模型共性（供假设生成，不作结论）：①接触丰富任务（插拔 / 传送带 / 拉链）全员低分（PlugInEthernet 最低见 9.2%）；②平均时长 ~44–45s，远低于 180s 上限——失败主因是卡死 / 误放而非超时；③同模型跨任务方差极大（9%–40%），通才一致性差。

## 0.3 接口自由度 → 工程杠杆映射

| 官方自由度 | 官方语义 | 可行杠杆 |
|---|---|---|
| control_space joint/ee 互斥 | 二选一的动作空间 | 选 ee 空间 + 我方 IK 接地层（B2/B10）；或混合：模型出 ee、服务端投影 |
| obs_delta_indices | 决定发送哪些观测 + 每键时间堆叠 | 只发必需键省带宽；对 EE pose / 关节做 [-3,-2,-1,0] 堆叠差分出速度信息 |
| image_resize | 评估器端预先缩放 | 高位相机降采样（如 240×320）换时延，腕相机保留 480×640 保插入精度（B8 扫描定参） |
| action_chunk_size T_a | 每次 get_action 返回 T_a 步，顺序执行 | 长 chunk 减少网络往返、时延更稳；人为干扰轴需要短 chunk 或中途截断（B4） |
| pivot[7] 下身/腰部目标 | 共享动作键 | 用腰部参与扩大工作空间、编码冗余姿态先验（B2） |
| 头部双目（数据侧已校正） | 评测时下发 RGB；数据集双目已 rectified | 离线可重建深度做几何先验训练；在线可轻量立体匹配辅助伺服（B7/B10） |
| 时延/动作统计记录 | 官方明示用于可信度评估 | p50/p99 监控、动作幅度/频率分布对齐训练分布（B8） |
| N 端口共享后端 | 官方允许两种部署法 | 共享推理 + 动态批处理 + 指令 KV-cache 复用，省 N 份显存（B8） |

## 0.4 任务集 → 8 技能簇（HF 32 任务，episodes 各 ~1,000）

| 簇 | 任务（HF 名） | 敏感维度 |
|---|---|---|
| 插入/连接 | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock | 毫米级对准（运动学/伺服） |
| 堆叠 | StackBowls, PaperCupStacking | 精准放置、易倒 |
| 排列/整理 | ArrangePlates, ArrangeTestTubes, ColorArrangement, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, PlacePhotoFrame, SpellRobot | 多目标顺序、指代理解 |
| 收纳/抓放 | StoreCups, StoreEarphones, StorePaddle, PickOutBatteries, FruitCollection, FruitSorting, ToolboxStorage | 抓取泛化、小物体 |
| 包装/装填 | PackDoll, PackBag, PackPhone | 容器-物体空间推理、双手 |
| 变形体 | FoldTowel, ZipUp, HangCup | 形变动力学、双手协调 |
| 倒注/液体 | PourOutMedicine, SyringeWaterTransfer | 姿态连续控制、慢速稳定 |
| 动态/其他 | ConveyorSorting, RemovePinnedNote | 动态目标、剥离力控 |

## 0.5 创新点清单 v1（B1–B10，种子版；★=首选押注）

### B1 ★ 得分点对齐的过程奖励模型（PRM）
- **动机**：官方每任务设「得分点（满分 100）」显式过程评分，步骤分是第二排序键；占位画像显示失败形态是「卡在半途」而非超时——BC 只对齐演示轨迹，不奖励推进。
- **与现有方案差异**：头部原型全部是 BC / 流匹配端到端训练；无任何方案把官方评分结构引入训练目标与推理时重排。
- **技术可行性**：高。里程碑可由 VLM + 状态阈值从 32×1k episodes 半自动挖掘（抓起 / 对准 / 插入 / 释放等，每任务 3–6 个）；待 R2 细则校准口径。
- **所需资源**：已有官方数据；4×A100 数天；无需真机。
- **落地步骤**：①VLM 挖里程碑并人工抽检 →②训视频+状态里程碑分类器 →③milestone-weighted BC 损失训练 →④评测期 best-of-N（N≤3）chunk 用 PRM 期望得分重排 →⑤单任务通道验证。
- **风险**：里程碑与官方得分点口径不一致（R2 未解）；N>1 推理增加时延、影响可信度分。

### B2 ★ 解析运动学接地层
- **动机**：7-DOF 冗余 + 腰部 pivot 未被任何原型利用；插拔类任务对毫米对准敏感；ee 控制空间官方原生支持，数据侧自带 EE pose 便于对齐。
- **与现有方案差异**：原型直接输出 joint / ee chunk，无显式可达性、碰撞、平滑层；本层把「网络意图」投影到「可执行流形」。
- **技术可行性**：高。臂关节定义公开于数据 README；FK/IK 可用 pinocchio/mink 自实现；从官方数据反解「任务族冗余姿态先验」（如插入时肘上抬、腰前倾分布）。
- **所需资源**：零额外数据；工程 1–2 周；无需真机（真机标定误差靠单任务通道小位移验证）。
- **落地步骤**：①实现 G1 双臂 FK/IK + 自碰撞检查 →②数据挖掘各簇的姿态先验 $q_{prior}(\text{task})$ →③VLA 输出 ee+gripper，IK 层投影（不可达 → 腰部零空间重定向或 chunk 截断）→④joint / ee / ee+IK 三模式对照实验。
- **风险**：真机 DH / 标定与数据存在系统偏差；IK 多解选姿不当引入不自然轨迹（用数据先验约束）。

### B3 五泛化轴定向增广管线
- **动机**：评测五轴已知且可枚举；官方数据是标准场景；位置/背景/干扰物/未见物品四轴可完全离线合成，性价比极高。
- **差异**：通用 domain randomization 不分轴；本方案对齐已知评测分布并分轴留出评测。
- **可行性**：图像级增强零真机成本；轨迹级重定位（抓取点偏移→重定向）需 B2 协同。
- **资源**：1×A100 即可起步；无需真机。
- **步骤**：①桌布/背景分割替换 + 光照域随机 →②干扰物 copy-paste + 物理合理性过滤 →③目标位移 → 抓取点重定位 → B2 轨迹重定向 →④未见物品同类替换（纹理/形状微调）→⑤按轴建留出集，报告分轴成功率。
- **风险**：合成伪影被策略利用；真实布光 / 景深差异导致增广收益缩水。

### B4 人为干扰恢复策略
- **动机**：每任务 2/10 为人对干扰（临时改变物品位置等）；开环 chunk 在干扰后继续朝旧目标执行必败；价值对齐②——对齐任务意图而非轨迹一致性。
- **差异**：原型无显式干扰恢复机制。
- **可行性**：中-高。可用跨 episode 观测拼接构造「干扰后」伪数据；干扰检测 = 目标消失/位移的视觉变化检测。
- **资源**：低-中；建议少量真机/仿真验证。
- **步骤**：①干扰检测器（VLM 或嵌入距离/光流）→②chunk 截断与置信衰减（与 B8 的 chunk_size 联调）→③重感知-重抓取子策略（复用 B1 里程碑）→④合成干扰评测。
- **风险**：误触发（把正常遮挡当干扰）导致来回抖动，反而拉低成功率与可信度。

### B5 任务簇适配器与负迁移抑制（含 R1 合规风险）
- **动机**：32 任务共享一个模型，插入/倒注/折叠的梯度方向冲突；指令含任务语义可条件路由。
- **差异**：原型端到端全量微调单一大模型。
- **可行性**：技术上高（共享主干 + 簇 LoRA + 指令路由）；**合规上待 R1**——「不得混合使用多个模型」是否禁止内部多 adapter / ensemble 必须先向官方确认。
- **资源**：8×A100 数天（基座 LoRA：UnifoLM-VLA-Base / π0.5 类开源底座）。
- **步骤**：①按 0.4 的簇划分训练分组 →②共享主干+簇 LoRA →③指令路由 →④若 R1 否决 → 蒸馏为单权重或退化为多任务头。
- **风险**：路由错误；规则解释争议（先问后做，不赌规则灰色地带）。

### B6 世界模型闭环增广与 best-of-N 打分
- **动机**：宇树已开源 UnifoLM-WMA-0（Base/Dual）；占位画像中世界模型系（DreamZero 27.9%）证明路线可行但未突破；世界模型可做反事实泛化数据与动作块前瞻打分。
- **差异**：将世界模型与官方 169h 数据、五泛化轴深度耦合，而非泛用预训练。
- **可行性**：中。WMA-0 为 gated（401），需申请；rollout 打分要压进时延预算。
- **资源**：高算力；权限申请。
- **步骤**：①申请 WMA-0-Base/Dual →②官方数据上校准单步/多步预测误差 →③best-of-N（N≤3）chunk 前瞻打分 →④反事实编辑增广（换背景/加干扰物/移位）。
- **风险**：长 rollout 误差累积；时延；申请受阻则降级为自训小型 latent 动力学模型。

### B7 类别级抓取先验（未见物品轴）
- **动机**：未见物品 = 同类不同外观（颜色/形状/材质替换）；几何抓取先验比外观记忆稳。
- **差异**：原型把未见物品当普通 OOD；本方案显式引入「形状类别 → Dex1 夹爪抓取位姿分布」库。
- **可行性**：中。仿真采样抓取位姿 + 力闭合过滤；VLM 类别识别；与 B2 的 IK 层共用。
- **资源**：仿真环境（G1/Dex1 模型）+ 单卡。
- **步骤**：①按 0.4 簇建物体形状类别 →②仿真抓取位姿库 →③识别类别→查库→VLA 残差修正 →④官方数据留出物体离线评测。
- **风险**：仿真-真实摩擦/形变差异；类别边界模糊（用连续抓取 affordance 场替代硬类别可缓解）。

### B8 服务与接口工程
- **动机**：官方明示记录每步时延及波动、动作统计规律用于可信度评估；N 端口并发与状态隔离是官方点名警告；三个 metadata 自由度直接换精度-时延。
- **差异**：多数队伍按「每端口单模型副本」最笨部署；时延稳定性无人优化。
- **可行性**：高，纯工程，可立即做。
- **资源**：1–2 张 GPU 服务器（共享后端）。
- **步骤**：①共享推理后端 + 动态批处理 + 指令 KV-cache 复用 →②跨端口 episode 状态隔离与并发测试 →③p50/p99/抖动监控 + 超时兜底（返回保守保持动作）→④chunk_size × image_resize 联合扫描。
- **风险**：并发 bug 与批处理时延尖峰；跨 episode 状态串扰（官方明文警告）。

### B9 主动学习闭环
- **动机**：单任务测试通道不计分但免费提供真机反馈；运行记录页承诺公开完整评测视频；失败归因可直接指导补数据。
- **差异**：把评测系统当数据源而非考试。
- **可行性**：需参赛账号（邮件申请制）；中。
- **资源**：低。
- **步骤**：①失败归因分类（感知/抓取/放置/干扰/超时）→②任务×泛化轴失败热图 →③定向补数据/增广/微调 →④迭代再测。
- **风险**：测试预约时段有限；对单任务过拟合（用 B3 分轴留出集制衡）。

### B10 快慢系统与 180s 预算管理
- **动机**：接触丰富任务需要毫米级收敛；VLA chunk 在精对准阶段易振荡；180s 内应「先粗后精、失败快速止损重试」——价值对齐③的元决策。
- **差异**：单一大 chunk 模型无伺服层与止损逻辑。
- **可行性**：中。头部双目 + 腕相机支持伺服；阶段检测复用 B1 里程碑；与 B2 共用运动学。
- **资源**：中；需真机单任务通道验证。
- **步骤**：①阶段检测（接近/对准/插入/释放）→②对准-插入阶段切比例视觉伺服（腕相机）→③VLA↔伺服切换 + 超时止损（放弃当前尝试重试）→④PlugCharger / PlugInEthernet 单通道验证。
- **风险**：阶段误判；伺服与策略动作风格不连续造成抖动。

## 0.6 形式化小件（编号 476–483）

```
476. 评测张量与排序泛函：
    S ∈ {0,1}^{32×10}，G(i,r) ∈ {pos, distr, bg, novel, human}
    Score = ( mean_{i,r} S[i,r], mean_{i,r} step[i,r], t_submit )   # 字典序

477. 得分点对齐目标：
    L = L_BC + λ_m·Σ_m w_m·CE(p̂_m, 1[m_m reached]) + λ_p·E_PRM[Δstep]
    p̂_m(o_{≤t})：里程碑 m 的过程奖励，逼近官方 step score

478. 运动学接地投影：
    a_t = Π_K(â_t) = argmin_{q∈Q_free} ‖FK(q) − p̂_ee‖² + λ_post·‖q − q_prior(task)‖²
          s.t. ‖FK(q) − p̂_ee‖ ≤ ε
    Q_free：关节限位 + 自碰撞；不可达 → 腰部零空间重定向；仍不可达 → chunk 截断重规划

479. 泛化轴增广算子：
    T_pos / T_bg / T_distr / T_novel 作用于 (o, a, τ)
    不变式：T 不改变真值里程碑集合 M(τ)

480. 干扰恢复控制器：
    d_t = D(o_t, o_{t−k})；d_t > δ → 截断当前 chunk → 重定位目标 → 重规划
    约束：误触发率 ≤ ε_fp

481. 簇路由（受 R1 约束）：
    adapter = route(language)，Σ_c γ_c = 1
    若 R1 否决内部多模型 → 蒸馏单权重 / 多任务头替代

482. 交互可信度：
    p99(get_action) ≤ B_lat 且 动作统计分布与训练分布距离 ≤ ε_act

483. 联合目标：
    max E[Score]  s.t.  482 ∧ R1/R2 合规约束；本轮押注 argmax = B1×B2
```

## 0.7 最小闭环伪代码（B1 + B2 + B8 骨架）

```python
class UnibotPolicy:                      # 官方 §1 接口
    def __init__(self):
        self.vla = load_vla("unifolm-vla-ft")        # B5 合规前先单模型
        self.prm = load_prm()                        # B1 里程碑分类器
        self.kin = KinematicsLayer()                 # B2 FK/IK+碰撞+姿态先验
        self.state = {}                              # 跨 episode 隔离（B8）

    @property
    def metadata(self):
        return {"control_space": "ee",
                "obs_delta_indices": {"observation.language": [0],
                    "observation.images.cam_left_high":  [0],
                    "observation.images.cam_right_high": [0],
                    "observation.images.cam_left_wrist": [0],
                    "observation.images.cam_right_wrist":[0],
                    "observation.state.left_ee_pose_gripper_base":  [-3,-2,-1,0],
                    "observation.state.right_ee_pose_gripper_base": [-3,-2,-1,0],
                    "observation.state.left_arm":  [-2, 0],
                    "observation.state.right_arm": [-2, 0]},
                "image_resize": {"observation.images.cam_left_high":  [240,320],
                                 "observation.images.cam_right_high": [240,320]},
                "action_chunk_size": 16, "token": TOKEN}

    def get_action(self, obs):
        cands = self.vla.sample(obs, n=3)            # best-of-N
        best = max(cands, key=lambda c: self.prm.expected_step(obs, c))
        ee = best.ee_poses; g  = best.grippers
        ok, joint_traj = self.kin.project(ee, task=self.prm.cluster(obs.language))
        if not ok:                                   # 不可达 → 腰部重定向
            ee = self.kin.retarget_with_waist(ee); joint_traj = self.kin.project(ee)[1]
        return {"meta.token": TOKEN,
                "action.pivot": self.kin.waist_target(joint_traj),
                "action.left_gripper": g.left, "action.right_gripper": g.right,
                "action.left_ee_pose_gripper_base":  ee.left,
                "action.right_ee_pose_gripper_base": ee.right}
```

## 0.8 验证与实验设计（V1–V5）

| 编号 | 实验 | 指标 | 通过线 |
|---|---|---|---|
| V1 | 离线 PRM 一致性：官方数据回放，PRM 里程碑 vs 人工标注 | 里程碑 F1、与步骤分相关性 | F1 ≥ 0.85；Spearman ≥ 0.8（待 R2 校准后复核） |
| V2 | 分轴留出评测：B3 合成五轴留出集 | 分轴成功率、相对无增广基线的增益 | 每轴 ≥ +3pt，无轴退化 |
| V3 | 单任务通道 A/B：joint vs ee vs ee+IK（B2）；chunk 8/16/32（B8） | 成功率、步骤分、p99 时延 | ee+IK 在插拔簇 ≥ +5pt；p99 不超基线 |
| V4 | 服务压测：N=3 并发端口 + 人为延迟注入 | p50/p99、动作统计漂移、状态隔离错误 | 隔离错误 = 0；p99 ≤ 预算；统计漂移 ≤ ε_act |
| V5 | 榜单前演练：32 任务全流程（含 180s 止损逻辑 B10） | 总平均成功率、步骤分、可信度报告 | 复现单任务通道结论；无可信度红旗 |

## 0.9 合规与信息缺口（下轮优先核实）

- **R1** 「不得混合使用多个模型」的精确边界：内部 ensemble / 簇 LoRA / MoE 是否允许（影响 B5 形态；先邮件问官方再实现）。
- **R2** 得分点细则（任务介绍 wiki 的得分点表格需登录；直接决定 B1 的里程碑口径与权重）。
- **R3** 官方 32 任务数据的获取方式与许可（训练 / 调优 / 增广边界；UnifoLM-VLA-0 为 CC BY-NC-SA，比赛用途需确认）。
- **R4** 测试预约频率与时段限制（决定 B9 主动学习的迭代节奏）。
- **R5** 可信度评估的具体算法（时延阈值、动作统计口径——影响 B8 的优化目标）。
- **R6** 未见物品清单是否随任务介绍公开（影响 B7 抓取库的类别覆盖）。
- **R7** 真实榜单公开时间与首轮成绩（复核「榜首 <30%」与占位画像的有效性）。

## 0.10 一句话押注

**B1×B2：得分点对齐的过程奖励 × 解析运动学接地层**——用官方已给的数据、ee 接口与腰部自由度直接攻「平均成功率 + 步骤分」两个排序键，零额外真机依赖、工程量可控，且是当前画像下所有竞品原型结构性缺失的两块拼图。
<!-- ARTIFACT:END -->
