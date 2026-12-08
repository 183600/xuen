# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL3 参赛创新研究（灵感循环 R3 · 具身智能 / 轮足机器人 / 记忆检索）· session v3 · 第 3 轮

**本轮随机灵感词**：具身智能、轮足机器人、记忆检索
**上一轮基础**：UB-V3-RL2（灵感词：双臂协作 / 任务规划 / 共享控制）。其事实库 F1–F20、痛点 P-1~P-10、清单 I-1~I-11（I-7 已并入 I-11）、验证协议 E0–E7、风险登记簿全部继承；本轮只做「增量核实 → 词汇交叉 → 深化修剪」，不推倒重来。

**轮次编号说明（诚实记录，沿 R2）**：任务模板文本写「第 1 轮」，状态文件已存在 RL1/RL2 两轮完整记录；本轮记为 **R3**，以状态文件实际状态为准。

**指向性复核**：官网全文（F32/F33）与用户简报逐条吻合（单模型多任务 / 32 桌面任务 / 远程 API / 泛化评测）；外部检索无任何更匹配的其他「UniBot」信号——继续按「宇树科技 UniBot 世界挑战赛」展开。

## 0. 本轮方法

1. **增量核实（方法升级）**：curl 直抓官网被腾讯 EdgeOne WAF 拦截（HTTP 567 拦截页）→ 改用 webfetch 成功**直读官网四页正文**（index/challenges/profile/leaderboard/runs）+ **首次拿到飞书规则文档 URL**；代码级精读 example_env.py / example_policy.py / DiT_ActionHeader.py（**关闭 R2 遗留 U-2**）；GitHub/HF API 核查仓库与社区动向；DDG 快照补充渲染文本。本轮核实收益为三轮最大：**评测双模式、得分点静态文案、评测 obs 目录、动作头类型、WAF 通道事实**全部落定。
2. **词汇交叉**：具身智能→**身体图式/自洽信号缺位**（P-12，新）；轮足机器人→**基座机动通道地位未定 + 官方轮足语料族**（P-13，新）；记忆检索→**33k 演示无非参数实例记忆**（P-11，新）。
3. **深化**：I-10（U-2 关闭、采样成本重估、+检索一致性项）、I-4′（计划先验检索化）、I-11（+机制⑥ pivot 治理）、I-6/I-3（obs 目录与腕相机坐实）；新增 I-12 / I-13 / I-14。
4. **修剪**：U-2 从风险登记簿移除；A5 收敛（得分点文案坐实）；A4 升级为显式键映射表任务；新增 A6/A7；I-14b 挂双闸门入 backlog；未核验的外部学术引文一律不入清单（检索通道限流，诚实记录）。

## 1. 核实增量（检索日期 2026-12-08，第三轮核查）

- **F21（U-2 关闭）** 官方动作头 = **FlowmatchingActionHead（流匹配 + cross-attention DiT）**：`predict_action()` 从 randn 噪声出发、按 `num_inference_timesteps` 欧拉积分去噪；config 注释明言「N1.5 uses XEmbFlowmatchingPolicyHeadConfig」（GR00T N1.5 血统）。**K 候选采样 = 同一 trunk/vl_embs 前向下重复轻量 DiT 头**——I-10 的采样机制原生支持且成本重估为「head-only」。来源：[DiT_ActionHeader.py L76-260](https://github.com/unitreerobotics/unifolm-vla/blob/main/src/unifolm_vla/model/modules/action_model/DiT_ActionHeader.py)
- **F22** 评测 obs 目录官方坐实（README §2 + example_env.py `OBSERVATION_SPEC` 常量）：**4 相机** cam_left/right_high + cam_left/right_wrist 全 [480,640,3] RGB；proprio：left/right_arm[7]、**left/right_ee_pose_gripper_base[6]**（xyz+rpy，gripper_base 系）、left/right_gripper[1]、lower_body[15]、language（标量 str 无时间轴）。与数据集卡键名（head_stereo/state_torso/d435）不同名 → 键映射表成为显式任务（A4 升级）。来源：[README §2](https://github.com/unitreerobotics/unibot_submission) + example/example_env.py
- **F23** §5 评测拓扑：N 台测试机器人随机顺序、每机器人固定一端口，须暴露 8765..8765+N−1（示例 N=3）；两种部署形态（每端口独立进程 / 共享后端）；**端口间 reset/history 状态必须隔离、绝不共享**。跨 episode 状态未被禁止（A6 灰区）。来源：README §5
- **F24** §6 原文：逐步记录 get_action 延迟与内容；可信度可能综合「逐步响应延迟及其变异性 + 返回动作的统计规律性」并随结果公开展示。来源：README §6
- **F25** **runs.html 全文**：所有模型的运行记录公开、按用户/模型/任务过滤、**详情含完整评测视频**；当前「即将发布」——A2 的未来核实通道。来源：[runs.html](https://unibot.unitree.com/runs.html)
- **F26** **profile.html 全文**：评测双模式——①**计分多任务**（覆盖 32 任务、计入榜单）②**不计分单任务调试**（仅 1 任务、不计入、摸底用）；排期表=「下一个工作日」、容量五级（空/少/中/较多/满）、北京时间、**管理员确认后才占位**。来源：[profile.html](https://unibot.unitree.com/profile.html)
- **F27** leaderboard.html 全文（webfetch 直读）：「Ranking · Live」、按**平均成功率与步骤分**综合排序、按用户/模型/任务筛选、当前无条目；同日 curl 直抓同页被 **EdgeOne WAF 拦截（567）**——抓取通道分化：webfetch 通、curl 被拦。来源：[leaderboard.html](https://unibot.unitree.com/leaderboard.html)
- **F28** example_env.py 校验逻辑全文：**仅查 token（hmac）、键存在、shape=(T,*spec)、dtype=float32——无数值范围与 NaN 检查**；obs_delta_indices 允许非连续堆叠（[-10,-5,-2,0]）、language 必须 [0]、不尾接 0 仅告警。example_policy.py：chunk=8、声明 3 相机（left_high+双 wrist，未要 right_high）、resize left_high→240×320 / wrist→128×128、proprio 堆叠 [-4,-2,0]、图像 [-10,-5,-2,0]。来源：example/example_env.py + example/example_policy.py
- **F29** HF 全量盘点：unitreerobotics 名下 90 个 G1 系数据集；挑战 32 集之外存在**跨具身语料族**：G1_WB_Dex5（2026-03）、G1_Dex3_*（2025-09）、G1_Brainco_*（五指）、G1_Dex1_*_Sim；社区 unibot 相关模型仅 2 个、下载≈0——无头部队伍公开迹象。来源：[HF API](https://huggingface.co/api/datasets?author=unitreerobotics)
- **F30** WB 数据卡（G1_WB_Dex5_Collect_Clothes）：ee_state[12]=双 EE FK（**root 系、含腰贡献**）、Inspire 五指 hand_state[6/手]、robot_q_current[36]=根位姿(xyz+quat)+29 关节——**参考系与手型均与挑战集不同构**（挑战=gripper_base 系+Dex1 二指）。来源：[G1_WBT_Inspire_Collect_Clothes_MainCamOnly](https://huggingface.co/datasets/unitreerobotics/G1_WBT_Inspire_Collect_Clothes_MainCamOnly)
- **F31** 社区信号：unibot_submission 7 stars/6 forks（最新 fork 2026-10-31，数据释出后）；unifolm-vla 无更新（2026-01-29）；无队伍复盘；外部学术通道（arXiv API/Bing/DDG-lite）本轮限流封锁，相关工作逐篇核验挂起（诚实记录）。来源：GitHub/HF API + DDG（首批成功后限流）
- **F32** **challenges.html 全文**：任务卡静态文案「**得分点（满分 100）Scoring Steps (100 pts)**」——A5 收敛为「步骤分=每任务 100 分的检查点得分点」；官方计数 32 任务/32000 eps/**169 小时**；参赛流程 7 步（邮箱申请→提交模型→预约时段→本地部署 obs→action API→平台自动连真机→成功率+步骤分自动计算**实时上榜**）；**飞书规则 URL 首次披露**：zh [Uz7OdFBcDoqP1dxgH62cHW1CnMh](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)（正文仍 JS 壳，webfetch 仅回追踪像素）。来源：[challenges.html](https://unibot.unitree.com/challenges.html)
- **F33** **index.html 全文**：赛事定位=具身智能大模型真实世界泛化瓶颈、单模型多任务；愿景原文「跨任务、跨物品、**抗干扰**的泛化操作」——A1 干扰场景获官方侧证；联系方式=challenge_support@unitree.com + [Discord](https://discord.gg/mhbdQpkf9Z) + 赛事负责人微信。来源：[index.html](https://unibot.unitree.com/index.html)

## 2. 新增痛点（P-11~P-13，接 R2 的 P-1~P-10）

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-11 无非参数实例记忆** | F17（33.3k eps）+ F12（逐 chunk 决策） | 全部演示被压缩进参数权重；测试时模型对「我见过几乎一样的局面」零通道——检索增强（本体锚定键+相位序列值）是唯一便宜的非参数杠杆，且索引属离线静态模型工件，合规风险最低。 |
| **P-12 身体图式未被利用** | F22（obs 自带双臂关节+双 EE 位姿+双夹爪+下身）+ F16（关节↔EE 成对动作、双参考系、ee_valid） | 观测被当无结构 token；「这具身体满足什么运动学约束」的自洽监督信号在数据与评测目录里免费存在；背景/干扰物/位置三泛化轴打不进本体通道，本体特征天然不变。 |
| **P-13 基座机动地位未定** | F13/F22（pivot[7] 必填）+ F28（示例策略输出全零 pivot 且 env 接受） | 基座「冻结、包络、还是学习」三选一全无证据：32k 演示里基座到底动不动、哪些任务动、怎么动，从未被清点——BL 策略对 pivot 要么照抄要么噪声级输出，无治理。 |

## 3. 灵感词交叉分析（含直读弃用理由）

- **「具身智能」直读弃用**：领域名=赛事本身（index.html 副标题即 "Embodied AI · Manipulation · 2026"），不构成方案。有效映射两条：①**身体图式**（P-12→I-13）——把免费的自洽信号变成训练信号与验证特征；②具身闭环（自身动作塑造未来观测）已被 I-4′ 进度头与 I-11 覆盖，不重复造点。
- **「轮足机器人」直读弃用**：G1 双足无轮，赛台硬件不可用。有效映射两条：①官方语料族确有**轮足分支**（F29/F30：G1_WB_Dex5 轮足双足+五指；社区 UnifoLM-WBT-* 系列佐证命名）→**跨具身预训练素材**（I-14b，P2 挂闸门）；②轮足类机器人的本质是「机动性与操作耦合」→ 映射到本赛事唯一机动通道 **pivot[7]**（I-14a，零成本治理，并入 I-11⑥）。
- **「记忆检索」直读弃用**：LLM-RAG 检索外部文本——本赛事无外部文档需求。有效映射=**非参数演示记忆库**（P-11→I-12）：本体锚定键天然抗背景/干扰物/位置三泛化轴（A1）；三个消费端把 I-4′（计划先验）、I-10（验证器一致性项）、I-11（参数邻域化）串成记忆中枢；episode 内记忆合规保守，跨 episode 状态挂 A6 闸门。

## 4. 深化与修剪记录

- **深化 I-10**：U-2 关闭（F21）——采样原生、成本重估为 head-only（trunk 一次前向、DiT 头 K 次去噪）；验证器加 s5=检索一致性项（I-12b）；E2 仍为闸门。
- **深化 I-4′**：reset() 计划来源从「仅 VLM 头」扩为 {检索先验（I-12a）、VLM 头、融合}——检索先验零训练、可先落地；E4 加第三臂。
- **深化 I-11**：+机制⑥ **pivot 治理**（形态由 E8 决定：演示近静止→冻结≈0；任务性移动→按相位包络钳制）；参数表可按检索邻域细化（I-12c）。
- **深化 I-6/I-3**：obs 目录坐实（F22/F28）；新增消融：right_high 冗余性、wrist 128² 充分性；I-3 输入加双腕相机（接触最强视图）。
- **修剪**：U-2 移出风险登记簿（已核实）；A5 收敛（F32）；A4 升级为显式键映射表任务（1 人日，E 系列前置）；I-14b 挂双闸门入 backlog；未核验学术引文不入清单。
- **合规复核**：I-12（静态索引=模型工件、episode 内记忆）、I-13（训练损失）、I-14a（确定性后处理）全部落在 F11/F23 接口与「单模型」约束内，逐项通过。

## 5. 下轮计划

1. **E8** pivot/基座挖掘（0.5 GPU·h）→ 定 I-11⑥ 形态（冻结 vs 包络）；
2. 键映射表（A4）+ 检索索引原型（HangCup+FoldTowel 两任务）→ **E9** 计划先验一致率 → 定 I-12a 去留；
3. 遗留闸门：E0/E1（I-9）、E2 原型（I-10 含检索项）、governor ①②⑥ 桩接入 example_env；
4. 通道监控：飞书规则正文（URL 已知）、Discord 入驻（F33 新通道）、runs.html 上线即核 A2；外部学术通道恢复后补 I-12/I-13 相关工作核验。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL3 产物：UniBot-V1 参赛创新点清单 v3（R3 · 具身智能 / 轮足机器人 / 记忆检索）

## 1. 事实库 v3（F1–F20 继承 R1/R2；F21–F33 本轮新增，检索日期 2026-12-08 第三轮）

- F1–F9：见 RL1。F10–F20：见 R2（榜单文案 / 接口三成员 / chunk 语义 / pivot[7] / 首帧填充 / 技术栈 / FoldTowel / 33.3k eps / 官方部署形态 / 飞书墙 / 无队伍复盘）。
- **F21（U-2 关闭）** 动作头=FlowmatchingActionHead：流匹配+cross-attention DiT；predict_action()=randn→num_inference_timesteps 欧拉积分；「N1.5 uses XEmbFlowmatchingPolicyHeadConfig」（GR00T N1.5 血统）；**K 候选=共享 trunk、head-only 采样**。来源：[DiT_ActionHeader.py](https://github.com/unitreerobotics/unifolm-vla/blob/main/src/unifolm_vla/model/modules/action_model/DiT_ActionHeader.py)
- **F22** 评测 obs 目录：4 相机（cam_left/right_high、cam_left/right_wrist，480×640 RGB）+ left/right_arm[7] + **left/right_ee_pose_gripper_base[6]** + left/right_gripper[1] + lower_body[15] + language(标量)。与数据集键名不同名。来源：[README §2](https://github.com/unitreerobotics/unibot_submission) + example_env.py
- **F23** N 机器人、端口 8765..8765+N−1、端口间 reset/history 状态必须隔离；跨 episode 状态未被禁止（A6 灰区）。来源：README §5
- **F24** §6 可信度=逐步延迟+变异性+动作统计规律性，随结果公开展示。来源：README §6
- **F25** runs.html：全部运行记录公开+**完整评测视频**、按用户/模型/任务过滤，当前「即将发布」。来源：[runs.html](https://unibot.unitree.com/runs.html)
- **F26** profile.html：评测双模式（①计分多任务计入榜单 ②**不计分单任务调试**）；排期=下一工作日、容量五级、管理员确认后占位。来源：[profile.html](https://unibot.unitree.com/profile.html)
- **F27** leaderboard.html：「Ranking · Live」、平均成功率+步骤分、当前无条目；curl 直抓被 EdgeOne WAF 拦（567）、webfetch 通——抓取通道分化。来源：[leaderboard.html](https://unibot.unitree.com/leaderboard.html)
- **F28** example_env 校验仅 token/键/shape/dtype——**无数值范围与 NaN 检查**；obs_delta_indices 支持非连续堆叠；示例策略 chunk=8、3 相机（left_high+双 wrist）、wrist→128²。来源：example_env.py + example_policy.py
- **F29** HF 全量：90 个 G1 系数据集；挑战 32 集外有 **G1_WB_Dex5（轮足+五指）**、G1_Dex3、G1_Brainco（五指）、Sim 族；社区 unibot 模型仅 2 个、下载≈0。来源：[HF API](https://huggingface.co/api/datasets?author=unitreerobotics)
- **F30** WB 数据卡：EE 位姿=root 系 FK 含腰、Inspire 五指、robot_q_current[36] 含根位姿——**与挑战集（gripper_base 系+Dex1 二指）不同构**。来源：[G1_WBT_Inspire_Collect_Clothes_MainCamOnly](https://huggingface.co/datasets/unitreerobotics/G1_WBT_Inspire_Collect_Clothes_MainCamOnly)
- **F31** unibot_submission 7★/6 fork（最新 2026-10-31）；unifolm-vla 无更新；无队伍复盘；学术通道限流，引文核验挂起（诚实记录）。
- **F32** challenges.html：任务卡「**得分点（满分 100）Scoring Steps (100 pts)**」；32 任务/32000 eps/169h；参赛 7 步流程、评测自动连接真机、结果实时上榜；**飞书规则 URL 首次披露**：[zh](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)（正文仍 JS 壳）。来源：[challenges.html](https://unibot.unitree.com/challenges.html)
- **F33** index.html：愿景原文「跨任务、跨物品、**抗干扰**」；联系方式 challenge_support@unitree.com + [Discord](https://discord.gg/mhbdQpkf9Z)。来源：[index.html](https://unibot.unitree.com/index.html)

## 2. 假设区 v3

- **A1**（部分侧证）五类泛化场景——F33 官方愿景原文出现「抗干扰」；逐场景定义仍待规则正文。
- **A2** 榜首成功率 <30%——仍不可核实；runs.html（F25）上线后可核。
- **A3** 评测控制频率 30fps——不变（数据侧已证）。
- **A4（升级为任务）** 数据集键↔评测键映射表：评测键已坐实（F22），数据集键不同名（F16/F30）——1 人日显式任务，E 系列前置。
- **A5（收敛）** 步骤分=每任务 100 分的检查点得分点（F32 静态文案「得分点（满分 100）」）；精确定义仍待规则；「治理干预有界罕见」的保守设计不变。
- **A6（新）跨 episode 会话记忆合法性**：README 仅要求端口间隔离（F23）、reset() 清 per-episode 状态；规则未读。保守设计：静态索引（公开数据构建的模型工件）+episode 内记忆=合规集；跨 episode 缓存挂规则闸门。
- **A7（新）评测时段容量约束**：排期按下一工作日、容量五级（F26）；有不计分单任务调试缓解——策略=本地回放闸门（E3/E5/E9）前置，计分提测只在高置信时进行。

## 3. 基线（不变）

BL-1 开源 VLA 在 32 数据集直接微调；BL-2 每端口独立模型；BL-3 抄示例 metadata；BL-4 官方开源件原样使用。

## 4. 创新点清单 v3（I-1~I-6、I-8~I-11 继承+深化；I-12/I-13/I-14 新增）

### I-1 阶段化再标注【P1 · 继承，确定性上调】
F32「得分点（满分 100）」坐实检查点部分分是官方计分框架——阶段标签直接对应得分点；仍是 I-3/I-4′/I-11 底座。

### I-2 泛化导向合成增强【P2 · 继承】
不变；A1 获官方侧证后优先级维持 P2（闸门前置）。

### I-3 本体接触推断器【P0 · 微扩】
输入加**双腕相机**（F22/F28：接触最近视图、可 128² 传输）；状态集、双臂耦合态、F14 冷启动回退同 R2。目标不变：伪标签 vs 200 段人工标注 F1≥0.85。

### I-4′ 检查点感知的单模型分层【P1 · 深化】
- reset() 计划来源扩展：**P = 融合(检索先验 I-12a, VLM 规划头)**——检索先验零训练先落地，VLM 头作回退/融合项；
- 训练配方与伪代码同 R2（进度回退、重规划 ≤1 次/episode、结果头兜底不变）；
- E4 扩为三臂：{无子目标条件, 检索计划先验, VLM 规划头} × {有/无进度回退恢复}。

### I-5 延迟稳定服务【P0 · 继承】
F23 端口隔离坐实必要性；F15/F18 同 R2；E7 不变。

### I-6 观测预算【P0 · 微扩】
obs 目录坐实（F22）。新增消融：① cam_right_high 冗余性（示例策略未声明它，F28）；② wrist 128² 充分性（F28 示例佐证）；③ lower_body[15] 拆分与堆叠深度（R2 遗留）。

### I-8 世界模型混合【backlog · 不变】
触发条件：榜单公布且插入/折叠类任务显著落后。

### I-9 相对几何双臂表示与耦合监督【P1（闸门后）· 继承】
E0/E1 仍待执行；F22 提供测试时双 EE 位姿（gripper_base 系）——相对位姿头 r̂ 的推理期输入免费可得，比 R2 估计更可行。

### I-10 测试时块搜索 + 学习验证器【P1 · 升级】
- U-2 关闭：流匹配头原生采样（F21）；**成本重估：K 候选只重复 DiT 头去噪、trunk 一次前向**——K∈{1,4} 可上调至 {1,4,8}（待 E7 延迟实测）；
- 验证器加 **s5=检索一致性**：候选块与检索到的演示后续动作分布的距离（I-12b）；
- E2 扩展：损坏块排序 + s5 有/无消融；闸门不变（Kendall τ≥0.3）。

### I-11 块级治理层【P0 · 扩展（吸收 I-14a）】
六机制：①夹爪状态机 ②速度包络 ③尾部阻尼 ④恢复拼接 ⑤置信仲裁 ⑥**pivot 治理**（E8 定形态：演示近静止→冻结 pivot≈0——F28 证明全零 pivot 合法；任务性移动→按相位包络钳制 7 维分位）。参数表可按检索邻域细化（I-12c）。E3 扩展：+机制⑥回放消融。

### I-12 本体锚定检索记忆库【P1（闸门后）· 新 · 灵感词：记忆检索】
- **动机**：P-11。33.3k 演示（F17）只被参数化吸收；检索是单模型约束内合法的容量放大器，与 I-10 的采样机制（F21）天然配套。
- **设计**：离线一次性建索引（键=**本体锚定特征**：EE 相对位姿 r̂（I-9）+双夹爪态+相位 token 为主，腕相机低维特征为辅；值={后续 chunk 序列、相位序列、夹爪/速度/pivot 统计}）。三个消费端：**a) 计划先验**（reset() 检索 k 近邻演示的相位序列，对齐投票→P，零训练先落地）；**b) 验证器一致性项**（I-10 s5）；**c) 治理参数邻域化**（I-11 的 HOLD_LEVEL/包络分位按邻域取值替代任务族均值）。
- **合规**：索引=公开挑战数据离线产物（同训练数据，属模型工件）；episode 内记忆无跨 episode 状态（A6 保守集）；跨 episode 缓存挂规则闸门。
- **资源**：索引构建 0.5–1 GPU·天；检索毫秒级（FAISS/内存）；无新数据。
- **闸门（E9）**：①留出任务各 50 eps，检索计划先验与真值相位序列前缀一致率 ≥60% 且高于 VLM 头基线才启用 a)；②合成视觉干扰下本体键召回退化 <10% 才启用 b/c)。
- **风险**：未见物品场景接触几何漂移→键漂移（本体键为主+E9②兜底）；检索延迟（毫秒级，I-5 兼容）。

### I-13 身体图式自洽监督与本体不变性【P1 · 新 · 灵感词：具身智能】
- **动机**：P-12。
- **设计**：①关节↔EE 成对一致性（F16 两套动作+F22 obs 自带 EE 位姿→FK 代理蒸馏（I-9 共用）+循环一致性损失）；②ee_valid 掩码（F16 recomputed_ee_valid，剔除重算失败帧的监督）；③双参考系互译（数据侧 base/torso 双 EE 位姿对齐，训练期信号）；④本体锚定特征族（I-12 键、I-3 状态机输入共用）；⑤腕相机接触表征（I-3 消费）。
- **差异**：BL 把观测当无结构 token；本点让表征携带「身体约束」——对背景/干扰物/位置三泛化轴（A1）天然不变。
- **资源**：辅助损失+特征工程，0 新数据，1–2 GPU·天。**前置：A4 键映射表**。
- **风险**：键映射错误污染自洽监督（映射表+逐键形状/量纲断言兜底）。

### I-14 基座机动治理与跨具身语料【a) 并入 I-11⑥ P0 · b) backlog · 灵感词：轮足机器人】
- **a) pivot 治理**：E8 挖掘 32k 演示 pivot 分布（非零率、|vx|+|vy|+|Δheight| 分布、按相位分组）→ 冻结（近静止）或按相位包络（任务性移动）——零训练，无论结论如何都产生一个免费不变量。
- **b) 跨具身预训练（backlog，双闸门）**：G1_WB_Dex5 轮足+五指族（F29/F30）与 Dex3/Brainco/Sim 族作辅助语料；**不同构风险**（root 系 vs gripper_base 系、五指 vs 二指，F30）→ 只迁移视觉操作先验（冻结视觉 trunk 只调动作头先行）；触发=①规则确认语料合法（A6 同源灰区）②E5 显示 BL-1 在接触类任务卡死；探针：WB 语料预训练在 E5/E6 代理上的转移增益。

## 5. 统一部署架构 v3（单模型合规视图）

```
离线（模型工件，一次性）：
  32 数据集 → I-1 阶段化再标注 → A4 键映射表 → I-13 自洽特征
           → 检索索引【I-12：本体锚定键 → (相位序列, chunk 序列, 统计参数)】

        ┌── reset()（每 episode 一次，F11）──────────────────────────┐
        │ instruction+obs₀ → 检索计划先验【I-12a】⊕ VLM规划头 → P=[g₁..g_K] │
        └──────────────────────────────────────────────────────────┘
每个 get_action(obs)（每 chunk 一次，F12；msgpack/websockets，F15）：
  obs（I-6 预算裁剪：3–4 相机，wrist 128²）→ 共享 trunk（单模型）
     ├─ 动作头 ×K（I-10：流匹配头原生采样，F21，head-only）
     ├─ 进度头 phasê（I-1）──→ 子目标切换/回退（I-4′，≤1 次/episode）
     ├─ 接触头 c（I-3：五态+双臂耦合态，腕相机输入）
     ├─ 相对位姿头 r̂（I-9，双手任务；测试时 EE 位姿免费，F22）
     ├─ 身体图式一致性（I-13 自洽特征/损失）
     └─ 结果头 outcome(phase@t+T_a)（I-10 验证器）
  验证器选块（I-10：含 s5 检索一致性 I-12b）
  → 治理层（I-11：①夹爪 ②速度 ③尾部 ④恢复 ⑤仲裁 ⑥pivot 治理 I-14a）
  → 返回 chunk（I-5 批处理服务，N 端口共享后端，端口间状态隔离 F23）
```
合规检查：单策略类三成员（F11）、单 trunk、K 采样=同模型推理时计算（F21 head-only）、治理层=确定性后处理、检索索引=离线静态模型工件（A6 保守集）——「单模型」约束逐项通过。

## 6. 优先级矩阵 v3

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | I-3 接触推断（+腕相机） | 高 | 高 | 极低 | — |
| P0 | I-11 治理层（+⑥pivot） | 高 | 高（成功率+可信度双轴） | 极低 | E3 |
| P0 | I-5 延迟稳定服务 | 高 | 中高 | 低 | E7 |
| P0 | I-6 观测预算 | 高 | 中 | 低 | — |
| P1 | I-1 阶段化再标注 | 高（F32 坐实） | 高 | 低 | — |
| P1 | I-4′ 检查点分层（+检索先验臂） | 中高 | 高 | 中 | E4 |
| P1 | **I-12 检索记忆库（新）** | 中高 | 高（三消费端枢纽） | 低 | E9 |
| P1 | **I-13 身体图式自洽（新）** | 中高 | 中高（泛化三轴） | 低 | A4 |
| P1 | I-10 测试时搜索（升级） | 高（F21） | 中高 | 中 | E2 |
| P1 | I-9 相对几何双臂 | 中 | 中高（双手类） | 低 | E0/E1 |
| P2 | I-2 合成增强 | 中 | 中高 | 中 | 消融闸门 |
| backlog | **I-14b 跨具身预训练（新）** | 中低 | 未知 | 高 | 规则+探针 |
| backlog | I-8 世界模型 | 中低 | 未知 | 高 | 榜单触发 |

变化 vs R2：I-12/I-13 新入 P1；I-10 确定性上调（U-2 关闭）；I-11 吸收 I-14a（⑥pivot）；I-1 确定性上调（A5 收敛）；I-14b 入 backlog。

## 7. 验证协议 v3（E0–E9，全部无真机）

E0–E7 同 R2（双手清点 / 相对几何 / 验证器排序+s5 消融 / governor 回放+⑥ / 子目标三臂 / 模仿基线 / LIBERO 代理 / 延迟压测）。新增：
1. **E8** pivot/基座挖掘：32 数据集逐任务 pivot 非零率、|vx|+|vy|+|Δheight| 分布、按相位分组（0.5 GPU·h；闸门 I-11⑥ 形态）。
2. **E9** 检索质量：①计划先验前缀一致率（留出任务各 50 eps，≥60% 且优于 VLM 头基线）②合成视觉干扰下本体键召回退化 <10%（1 GPU·天；闸门 I-12）。
前置任务：**A4 键映射表**（1 人日，E0/E8/E9 共同前置）。

## 8. 风险登记簿 v3（增量）

| 风险 | 影响 | 缓解 |
|---|---|---|
| 规则正文未读（F32 URL 已知仍 JS 壳） | A1/A5 精确口径错位 | 三通道：飞书 URL+Discord+邮箱；保守设计不变 |
| 榜单/运行记录未上线（F25/F27） | 竞争格局未知 | P0/P1 为「无论榜单如何都成立」配置；runs 上线即核 A2 |
| ~~U-2 动作头类型未确证~~ | — | **已关闭（F21）** |
| 检索键跨任务/未见物品漂移（I-12） | 计划先验错、验证器失真 | 本体锚定键为主 + E9 双闸门；低置信退化为无检索 |
| WB 语料不同构负迁移（I-14b） | 训练崩坏 | 只迁移视觉先验、冻结 trunk 先行、双闸门 |
| 键映射表错误（A4） | 自洽监督/训练输入污染 | 逐键形状+量纲断言；映射表纳入 E 系列前置 |
| 官网抓取通道不稳（F27 WAF） | 后续核实受阻 | webfetch 为主、DDG 快照备份、Discord/邮箱直连 |
| 评测时段容量（A7） | 计分机会浪费 | 不计分调试模式 + 本地回放闸门（E3/E5/E9）前置 |
| 治理层误触发 | 反伤成功率 | 双条件触发+透传保底+E3 回放（继承） |

## 9. 下轮迭代议程

1. A4 键映射表（1 人日）→ E8 pivot 挖掘（0.5 GPU·h）→ 定 I-11⑥ 形态；
2. 检索索引原型（HangCup+FoldTowel）→ E9 → 定 I-12a 去留；
3. 遗留：E0/E1（I-9）、E2 原型（I-10+检索项）、governor ①②⑥ 桩接入 example_env；
4. 通道：飞书规则正文、Discord 入驻、runs.html 上线即核 A2；学术通道恢复后补 I-12/I-13 相关工作核验。

---

**本轮结论（最值得押注的一句话）**：当前最值得押注的创新点是 **I-12 本体锚定检索记忆库**——它把本轮三个灵感词拧成一股（本体键=具身智能、官方轮足/跨具身语料入库=轮足机器人、非参数记忆=记忆检索），以一个离线索引同时增强三个已投注方向（I-4′ 计划先验、I-10 验证器、I-11 治理参数），且 U-2 关闭（F21）后配套的采样成本已降为 head-only；I-11 治理层仍是零训练保底，I-12 是本轮新增的最大上行。
<!-- ARTIFACT:END -->