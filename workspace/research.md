# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（UniBot 事实校准与方案设计；灵感词：可用性评估 / 场景理解 / 奖励设计）

> 检索日期：2026-12-30。说明：上一版（第 7 轮 Geo-Flex-GNN）面向多机器人/软体几何的虚构场景，与 UniBot 世界挑战赛无关；本轮整体替换，后续轮次在本轮真实赛题基线上迭代。

## 1. 事实基线（先校准，再创新）

### 1.1 赛制与硬约束（官方公开信息）

| 维度 | 已核实事实 | 来源（检索 2026-12-30） |
|---|---|---|
| 平台与任务 | Unitree G1 人形机器人 + Dex1 夹爪；32 项真实桌面操作任务（抓取/放置/双手协作；DAPTO 2 任务集） | 官网 Challenges 页、参赛手册、凤凰网/智造在线报道 |
| 模型约束 | 同一模型完成全部 32 任务；“不得混合使用多个模型一起进行测试”，模型类型不限（World Model、VLA 均可）；所有任务同一模型 | 参赛手册 §1.1（中/英文版）、官网 |
| 通才赛道评测量 | 每任务 10 次独立运行，包含 5 类泛化设置各 2 次：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；一次正式提交共 32×10=320 次真机 rollout | 参赛手册 §1.2/§2.1 |
| 排名规则 | 按 32 任务“总平均成功率”排序；相同时按“总平均步骤分/过程分”排序；仍相同则提交日期较早者靠前；单任务测试通道不计分、不入榜 | 参赛手册 §1.1/§1.2、Leaderboard 页 |
| 计分口径 | 任务级有 0–100 的步骤分（挑战页“得分点（满分 100）”，榜单 12.4–52.2 的可比数值）；公开手册未给出逐任务阶段权重公式。第三方 found34 报告称单任务测试通道可获官方逐阶段 rubric（ColorArrangement 为 30/30/40） | 官网、found34 仓库 scoring.json（第三方，2026-12-22） |
| 接入方式 | 选手自部署推理服务；平台通过标准化 WebSocket/API 远程调用，平台不托管模型/不提供算力；N 台机器人对应 N 个连续端口 8765..8765+N−1（N 另行通知），各端口 episode 状态必须隔离 | 参赛手册 §1.1、官方提交模板 README §5 |
| 接口契约 | `metadata`：control_space（joint/ee 互斥）、obs_delta_indices、image_resize、action_chunk_size(T_a≥1)、token；`get_action(obs)` 返回动作 chunk；`reset()` 清空单 episode 状态；token 需在 metadata 与每次返回的 `meta.token` 双重校验 | 提交模板 README.zh.md §1–4、example_policy.py |
| 观测目录（API） | 4 路 RGB 480×640×3：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；状态：左/右臂关节各 7、左/右 EE base 位姿各 6、左/右夹爪各 1、lower_body 15；`observation.language` 为单个 str，全程不变 | 提交模板 README §2 |
| 动作目录（API） | 共用：左右夹爪各 1、pivot 7；joint 模式：左右臂各 7；ee 模式：左右 EE base 位姿各 6（xyz+rpy）。单次返回 (T_a, …) 形状，T_a 固定 | 提交模板 README §3 |
| 交互可信度 | 每步时延及其波动、返回动作的统计规律性均会被记录，可能随成绩展示；要求时延平滑稳定、动作格式规范无异常离群值、避免不规律交互 | 提交模板 README §6 |
| 官方信息缺口 | 逐任务阶段评分细目、episode 时间/步数上限、N 数量、测试语言是否覆盖 tasks.parquet 的 5 种同义句、测试相机是否与数据集 head_stereo 标定一致，均未在公开页完整给出；任务明细飞书 wiki 当前需登录/CAPTCHA | 实测访问（r.jina.ai 可读手册前两章；wiki 返回 CAPTCHA） |

### 1.2 排行榜与运行记录：30% 天花板，基座架构差距 <2pp

| 排名 | 模型/用户 | 平均成功率 | 步骤分 | 步骤分/成功率（计算） |
|---:|---|---:|---:|---:|
| 1 | MolmoAct（详情页 MolmoAct2）/ DexHacker | 29.7% | 39.0 | 1.31 |
| 2 | WALLOSS（WALL-OSS-0.5）/ Generalist Robotics | 28.5% | 38.9 | 1.36 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 1.36 |
| 4 | Spirit（Spirit-v1.5）/ VLAGO | 25.9% | 34.4 | 1.33 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | 1.35 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | 1.34 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | 1.31 |
| 8 | GR00T / Humanoid Dynamics | 20.5% | 28.1 | 1.37 |

- 数据来源：Leaderboard 页、runs.html（检索 2026-12-30）；Top1–3 仅差 1.8pp，Top1–8 差 9.2pp；VLA 推理/流匹配、World Model 三种范式几乎打平。
- runs.html 给出的 8 条任务级记录（部分抽样，不能代表全 32 任务）：DreamZero Hang the Cup 38.4%/52.2、Organize Bookshelf 25.0%/34.0；MolmoAct Store Earphones 27.7%/36.4、Organize Stationery 30.9%/40.6；PI RoboReasoner Plug In Ethernet 9.2%/12.4、Unlock 28.2%/37.8；DM Pick Out Battery 16.2%/21.8；GigaBrain Arrange Test Tubes 17.4%/22.8。
- 步骤分/成功率 ≈ 1.31–1.37：任务失败普遍仍有 30% 左右的阶段分；提升“完成更多阶段”与“把差一点的成功救回来”都能同时抬高两项指标；但相差 1–2pp 很可能在评测噪声内（见产物区统计计算，32 任务×10 次的均值近似标准误约 2.5pp），因此方案目标应放在 ≥3–5pp 的可靠增益，而不是押 1pp 的排名抖动。

### 1.3 数据与接口事实（HF 实测）

- 32 个 HF 仓库 `unitreerobotics/G1_Dex1_*`（非单一仓库）；实测合计 **33,276 episodes / 18,282,246 frames / 169.28 小时 / 30fps**，总占用 **811.3 GB（755.6 GiB）**（官网宣传口径为 32,000 样本/169 小时）。单任务 969–1,533 episodes；平均 episode 时长 18.3s，最短 HangCup 6.2s，最长 ToolboxStorage 37.6s，任务平均时长中位数约 16.4s。仓库 lastModified 2026-10-14。
- 数据字段比 API 更丰富：41 项特征，除 API 状态外还有左右腿 6+6、lower_body 15、waist 3、torso/d435 6、EE torso 系位姿、`recomputed_ee_valid` 等；动作含 joint、ee、pivot、legs、torso/d435 与额外控制量。**在线策略只能依赖 API 提供的观测，离线训练/评估须做字段对齐**，不能使用测试时不存在的 torso/waist/腿状态作为必要输入。
- 4 路视频 30fps、AV1、480×640；`meta/info.json` 含相机标定：`head_stereo` 左右目已 rectify（fx≈282，cx≈311/330，基线 T_x≈−58.25mm），wrist 640×480（fx≈436）；若测试端 `cam_left_high`/`cam_right_high` 即对应 head_stereo 左右目，可离线利用双目做米制 3D 提升（必须先用真实帧核对相机对应关系与分辨率/裁剪）。
- `meta/tasks.parquet`：每个任务 1 行，`task` 字段把 **5 个同义指令**用 `@` 连接（如 HangCup：“Hang the cup on the marked spot on the cup rack.@Hang the cup on ...@Hook the cup ...”。这为语言→阶段解析与同义句增强提供了直接监督；测试时下发的是单个 str，未知是否采自这 5 句或另有改写。
- 数据没有失败轨迹、没有 reward/阶段标签、没有力/触觉；5 类泛化轴（位置、干扰物、背景、未见物品、人为干扰）未在数据中显式标注，训练分布与测试分布存在结构性缺口。
- 全部 32 仓库清单、每任务 episodes/frames/平均时长/指令首句与示例见产物区表 A1。

### 1.4 第三方生态旁证：found34 / Muscle Memory（非官方，2026-12-22）

- 开源第三方 UniBot 参赛栈（MIT 代码/权重，CC-BY-4.0 直播数据）：纯 CPU 运行，每个阶段 engram 约 0.8M 参数、128×128 单目 `cam_left_high` + 4 帧本体叠帧、joint 控制、T_a=8、本地单 chunk 推理个位数 ms；32 个任务 bundle = 语言路由 + 3 个阶段 engram + 夹爪接触/宽度 supervisor + 仅 T06 的 HSV 颜色闭环保姆。
- 现场信息（第三方自述）：单任务测试通道可做真机 live debug；报告称 ColorArrangement 获得官方 100 分 rubric（红右 30 / 绿中 30 / 黄左 40）；修 bug 后 7 个长 episode 中 2 次 100/100、4 次 60/100、1 次 30/100。其 32 任务 supervisor 回放审计发现：10 个任务因阈值设置从未识别到“close”命令；3 个任务识别到 close 但 0 次 hold 验证；6 个任务 held-width 与 measured-width 量纲不一致；9 个任务用时间百分位切阶段导致抓取/释放边界错标；13 个任务 dropout 掉视觉阶段。并公开 31 条 T06 真机失败/重试 flight 数据（约 3.5k 控制步，含逐帧画面、阶段/置信度/夹爪指令与测量、动作 chunk、MCAP）。
- 对我们的价值：① 实证“阶段分是任务关键（30/30/40）+ 单任务通道可探 rubric”；② 事件级/接触级切分远优于时间百分位切分；③ 夹爪/接触阈值必须逐任务标定，全局阈值会直接“失明”；④ 纯小模型 + 手工 supervisor 能打满单任务但脆弱、泛化窄——与强基座结合才是空隙；⑤ T06 live flights 可作为恢复/阶段验证器的免费校准数据（仅 1 个任务、需注意分布窄）。
- 来源：https://github.com/palontologist/unibot-muscle-memory 、https://huggingface.co/palontologist/found34-muscle-memory 、https://huggingface.co/datasets/palontologist/found34-unibot-live-flights （检索 2026-12-30）。

### 1.5 头部基座模型事实（用于选择基座）

| 模型/排名 | 事实（来源检索 2026-12-30） | 对 SURE 的意义 |
|---|---|---|
| MolmoAct2（Top1 对应 MolmoAct/DexHacker；Ai2） | 5.44B 参数（HF safetensors，F32 权重约 21.8GB）；单动作调用约 180ms（base）/790ms（adaptive depth reasoning，H100 环境），比前代快至 37×；action horizon 最大 30；VLM + flow-matching action expert；代码/权重/LeRobot 集成已开源 | 准确率最高、可作为首选基座；但 Think/深度推理模式时延偏高，不适合每步常开；VLM 通路可承担同模型自检 |
| WALL-OSS-0.5（Top2 Generalist Robotics；X Square Robot） | 4B 总参（Qwen2.5-VL-3B 为 VLM backbone + Action Expert，Mixture-of-Transformers 路由）；32 步 action chunk、10 步 flow sampler、26D canonical state/action；VL expert 支持 captioning/VQA/grounding/subtask 文本生成；Apache-2.0 开源，LeRobot 集成；预训练零样本可执行，微调后 15 真实任务平均 progress 60.5% | 更轻、自带现成 VL 文本查询通路，便于做同模型 self-check；作为基座 A/B 的强候选 |
| DreamZero（Top3 World Model Lab） | World Action Model（arXiv:2602.15922；项目页 dreamzero0.github.io，2026-02）：以预训练视频扩散骨干联合建模未来视频与动作，公开称 DROID-Franka 平均成功率 75% vs 基线 42%；本轮未核验其参数量/时延细节 | 推理链更重（视频扩散），本轮不作为首选基座；但其“预测未来→行动”可用于后续轮次思考可用性 critic 的想象性检查 |
| Spirit-v1.5（Top4 VLAGO） | 开源 VLA（https://github.com/Spirit-AI-Team/spirit-v1.5 ，2026-01 曾居 RoboChallenge Table30 第一；2026-04 开源微调代码）；接受当前观测+文本输出动作 chunk | 备选/对照基座，不先押注 |

## 2. 关键判断（事实 → 研究选择）

1. **基座差距已经很小（Top1–3 仅 1.8pp，且是评测噪声量级），但可靠性和步骤分留白很大**：同样失败，平均还能拿 31–37% 的步骤分；真正稀缺的是“别在差一步时挂掉、失败后能恢复、步骤分别归零”。这指向测试时可靠性外挂层（test-time wrapper），而不是再追一个基座架构。
2. **瓶颈集中在接触密集/精细对齐/长程任务**：runs 抽样里插网线 9.2%、取电池 16.2%、摆试管 17.4%，对比挂杯子 38.4%；长程任务（Toolbox 37.6s、StorePaddle 34.1s、SpellRobot 31.2s、PackPhone 29.2s）有更多阶段与更长时间累积误差。恢复与阶段验证的边际收益在低成功率任务上最大（每救回 1 次 = 该任务 +10pp 成功率的样本均值）。
3. **数据只给专家演示，不给失败/阶段/奖励；5 类泛化轴恰是测试重点**：需要从 33k 演示自动挖掘事件级阶段监督 + 反事实负样本/偏好，构造密集奖励与可用性 critic；不依赖测试分布假设。
4. **接口和可信度规则要求“轻、稳、规范”**：T_a 固定、只传声明 key、每步 token 校验、时延与动作规律性会被看；方案必须是低毫秒级快路径 + 离线特征 + 事件触发的慢检查，且共享后端要按端口隔离状态、避免排队抖动。
5. **同一模型约束不可逾越**：不做多基座集成/路由，不引入第二个通用大模型/外部 API；可做同一基座内的轻量化感知/评分头、确定几何/运动学、同权重 VLM 自查询与脚本化恢复原语；这条边界需向组委会书面确认（最高规则风险）。
6. **第三方审计的工程教训可直接吸收**：阶段切分用接触/夹爪/视觉事件而非固定百分位；夹爪/接触阈值逐任务标定；阶段完成必须用视觉/几何验证而非计时器；这正好是 SURE 的 S（场景理解）与 R（奖励）模块要内建的东西。
7. **单任务测试通道噪声极大（约 ±14pp/10 次），但可做 rubric 探针与失败诊断**：官方全量 320 次才适合检验 3–5pp 级提升；单任务通道用于要评分细目、看视频修 bug、测时延/格式/动作规律性，不宜当成小样本 A/B 排行榜。

## 3. 灵感词转译：把三个词变成可检验模块

### 3.1 可用性评估 → 动作可用性 + 服务可用性（U）

- **动作可用性（Action Usability）**：不是模型置信度，而是“在此刻场景下，这段候选动作 chunk 是否值得执行/是否可能被救回”的可校准概率。硬因子：关节/EE 限位、自碰撞、工作空间、动作范围/格式、NaN；软因子：运动学可达裕度、抓取/接触一致性（夹爪开合与目标阶段匹配）、与干扰物/桌边/架子的间隙、插入/放置对齐误差与容差、动作分布合理性（相对演示统计的似然/离群）、平滑性/速度突变、预测阶段推进 ΔΦ、与自检语义的一致性。输出 U∈[0,1] 及各因子诊断，用于门控、候选择优与恢复触发。found34 审计说明“阈值失明”和“只信计时器”是实际翻车源，因此 U 必须逐任务校准、视觉+本体联合、而非单一阈值。
- **服务可用性（Serving Usability）**：响应时延分布（p50/p95/p99）、队列/并发行为、动作离群率、jerk/幅度、恢复动作插值平滑度；遵守 §6 的可信度要求。把“服务可用性”做成上线硬指标，而不是事后补丁。

### 3.2 场景理解 → 任务场景图 + 阶段/里程碑状态（S）

- 将 5 个同义指令解析为任务 id 与阶段程序（部分有序的里程碑图），阶段权重优先对齐官方 rubric（单任务通道探测/邮件确认）；无官方细目时按“抓取→抬起/搬运→对齐/插入→释放/完成/复位”的事件模板初始化，并在真机测试后校准。
- 在 4 路相机（尤其双目 head + wrist 近距）与本体现有状态（EE 位姿、关节、夹爪、lower_body）上维护场景状态图：物体（类别/角色/3D 位置/不确定度/可见性）、关系（in/on/inside/aligned/holding/contact）、夹爪状态、已完成阶段、当前阶段、残余预算。利用数据集相机标定做米制 3D；遮挡时保留记忆并在关键节点主动看 wrist 相机（“look”原语）。
- 低频事件触发的同模型自检：用基座自身 VLM 通路做短约束查询（是/否、二选一、计数、指向目标点、阶段判断），只取 log-prob/解析结果做校准；不引入第二个模型。

### 3.3 奖励设计 → 阶段对齐的密集奖励 + 反事实偏好（R）

- **密集奖励**：以阶段势函数 Φ(s)=Σ w_m φ_m(s)（w_m 对应官方分值/阶段重要性，归一化到 [0,1]）构造；chunk 级奖励 = Φ(s')−Φ(s) 减风险/平滑惩罚。势函数差分形式在 RL 中不改变最优策略（Ng et al., 1999），避免“刷奖励”；在测试时用于候选重排、停滞检测、恢复触发与预算内重试。步骤分（0–100）近似为 100·Φ，成功 = 所有必需阶段达成。
- **奖励/可用性学习**：用演示的接触/夹爪/视觉事件自动切阶段并生成弱标签；用反事实扰动（目标位姿偏移/旋转、错误物体/颜色、提前闭合、遮挡、背景/干扰物替换、动作噪声/截断等，覆盖 5 类泛化轴）生成硬负样本与偏好对；训练小型时序头/偏好模型做排序与校准，而非只靠规则。
- **步骤分感知的重试预算**：用阶段进度、停滞时长、剩余步数/时间预算（按演示时长分布设定）决定“继续/回撤重试/换手/释放”；避免为追求满成功把时间耗死导致失分。

## 4. 方案：SURE — 单基座、模型无关的自验证执行外挂层

**SURE = Scene Understanding + Reward-guided Usability Evaluation**：在任意单一基座策略（首选 MolmoAct2 或 WALL-OSS-0.5）外加一层轻量闭环中间件，把“场景/阶段理解 + 动作可用性评估 + 阶段对齐奖励”用于门控、重排、恢复与预算内重试；不改基座权重也能上线，后续可选同基座 LoRA/DPO 微调。

```
API obs ──► S 场景/阶段跟踪（几何+夹爪/接触+事件；快路径 ≤30ms）
              ├─► Φ(s), 阶段进度, 场景状态图
              ▼
        基座 π（同一模型）──► 默认 chunk a0（+ 可选同模型采样 a1..aK）
              ├─► R 奖励/进度头（预测 ΔΦ, 停滞）
              ├─► U 可用性 critic（因子+校准）──► 门控/重排
              ├─► 恢复原语库（回撤/张开/重抓/再对齐/双手交接/look/等待）
              ▼
        选择 a*（硬约束过滤 + 保守回退）──► 裁剪/限速/平滑/格式校验 ──► evaluator
              ▼（异步、事件触发，同权重 VLM 自检）
        更新阶段/场景图/校准；停滞 → 预算内恢复/重试；reset 仅清本端口状态
```

- **S 模块**：语言→任务阶段程序（5 同义句 + 任务模板 + 官方 rubric 校准）；4 视角场景图；事件切阶段与视觉验证；双目 3D 目标/容差；遮挡/未见物由同模型 VLM 自检与 wrist 近距复看兜底。
- **U 模块**：因子化可用性（硬约束 × 软因子校准概率）；对默认 chunk、K 个同模型随机采样 chunk、恢复候选评分；仅在低 U/阶段边界/停滞时触发额外候选与恢复，避免无谓开销；所有阈值逐任务标定（吸收 found34 阈值失明教训）。
- **R 模块**：阶段势能奖励（权重可对齐官方 100 分细目）；反事实负样本/偏好训练；输出停滞检测、重试决策与离线 DPO/LoRA 数据；严格势函数形式 + 保守门控，防止刷分/误触发。
- **E 执行/服务层**：单模型、无路由/无外部 API；同权重 VLM 自检离线可行则异步预取（返回动作后计算，下次调用若就绪则用、否则忽略，绝不阻塞关键路径）；共享推理后端按端口隔离 `reset`/历史/缓存；T_a、obs key 与 resize 取舍；动作按演示分位裁剪、限速/限 jerk、恢复动作多步插值；记录触发率/时延/离群率用于自查。
- **为什么可能赢**：Top3 基座只差 1.8pp，而 SURE 直接作用于 3 个尚未被基座解决的杠杆：① 避免执行明显低质量/错目标/碰撞/过早闭合的 chunk（减少无谓失败与破坏已有阶段）；② 抓取/插入/放置失败后能基于场景反馈回撤重试（把“差一步”变成成功，同时拉高步骤分）；③ 在位置/背景/干扰物/未见物/人为干扰下用场景状态+自检重新定位，而不是把 OOD 当熟悉模式盲打。对 9.2% 的 Plug In Ethernet、16.2% 的 Pick Out Battery、17.4% 的 Arrange Test Tubes 这类低分任务，恢复带来的任务均值弹性最大（该任务每多成功 1 次 ≈ 任务成功率 +10pp）。
- **同模型合规性**：默认方案不使用第二个通用模型/外部 API；场景几何、运动学、小评分头（百万级参数、随同一 policy 类训练与部署）与同一基座的 VLM 自查询均属于单一提交策略的组成部分，而非“混合多个模型做多任务”。但条款解释有风险：上线前必须邮件确认；若被认为不合规，退化为“纯确定性几何/接触 + 同模型自检 + 脚本恢复”，仍保留核心价值。
- **关键取舍**：初始基座优先 MolmoAct2（精度最高）与 Wall-OSS-0.5（4B、更快、自带 VL 文本查询接口）做 A/B；DreamZero 因视频扩散开销留待后续；延迟敏感时选 base 非 Think 路径 + 轻量头；T_a 与控制空间（joint vs ee）在单任务探针上测；不使用每步常开的重型自检。

## 5. 第 1 轮创新点清单（摘要；完整字段见产物区 §5）

| ID | 创新点 | 优先级 | 本轮状态/一句话 |
|---|---|---|---|
| I1 | SURE 单基座自验证执行外挂层（S+U+R+E 总成） | P0 | 保留并作为核心；模型无关、先外挂不微调基座 |
| I2 | 事件级阶段切分 + 官方 rubric 对齐的密集奖励 | P0 | 保留深化；接触/夹爪/视觉事件，禁止时间百分位切分 |
| I3 | 校准化动作可用性 critic + 保守门控 | P0 | 保留深化；硬约束×软因子，逐任务标定 |
| I4 | 恢复原语库 + 停滞检测 + 步骤分感知重试预算 | P0 | 保留深化；针对已观测低分/长程任务优先 |
| I5 | 同模型 VLM 自检（事件触发、异步、缓存、单模型合规） | P0/P1 | 保留；先验证基座暴露查询的工程可行性 |
| I6 | 覆盖 5 类泛化轴的反事实硬负样本与偏好数据 | P1 | 保留；先做离线可行性与校验 |
| I7 | 同模型 Best-of-K chunk 重排（仅在关键决策点） | P1 | 保留；K=2–4，受时延/相关性约束 |
| I8 | 服务壳：端口隔离/共享后端/时延稳定/动作规律性护栏 | P0 | 立即做；低成本高确定性，直接满足 §6 |
| I9 | 基座 A/B：MolmoAct2 vs WALL-OSS-0.5（同 SURE） | P0 | 保留；单任务探针+离线时延评估后定主基座 |
| I10 | 主动观测（wrist look）/双手交接/再抓取原语扩展 | P2 | 暂缓到 P0 验证后 |
| I11 | 基于奖励偏好的同基座 DPO/LoRA 离线微调 | P2 | 暂缓；先拿到 rubric 与偏好数据质量证据 |

**本轮修剪/排除**：从零训练新通用基座（算力/时间不划算，Top1–3 已证明架构差距小）；多模型集成/按任务路由（规则明确禁止）；把时间百分位当阶段标签（found34 实证 9 任务失真）；全局固定夹爪阈值（10 任务失明教训）；把 found34 式任务专用小 engram 作为主方案（单任务可打满但泛化与维护成本高，只借其闭环保姆/接触思想）；真机在线 RL（风险/样本效率不现实）；额外引入第二个通用 VLM/API（合规与延迟风险）。

## 6. 验证路径与预期（摘要；详表见产物区 §4）

- **离线（1–2 周）**：阶段切分/验证器在留出演示与反事实扰动上测 F1、校准 ECE、AUC/AP、误触发率；奖励排序与阶段进度 Spearman；小型头训练只抽事件关键帧/特征缓存（不扫全量 811GB）。离线不能测真机成功率，只测感知/评分/时延/动作规律性。
- **单任务通道（探针）**：选 8 类代表任务（HangCup、PlugInEthernet、ArrangeTestTubes、ToolboxStorage、FoldTowel、PackBag、RemovePinnedNote、ConveyorSorting）做 rubric 探针、视频失败诊断、触发率/时延探针；注意 10 次样本 SE≈14.5pp，不做精细效果结论（found34 已在 T06 示范了这种 live 调试用法）。
- **正式提交（320 rollout）**：目标相对同基座基线 ≥+3pp 平均成功率、≥+4 分步骤分，且时延 p95/动作离群率不劣化；至少两轮提交迭代；逐步加消融（U 门控 / R 停滞恢复 / 自检 / Best-of-K）。
- **Go/No-Go**：可用性 AUC<0.65 或误触发>25% → 简化门控；自检阻塞关键路径或 p95 明显上升 → 改异步/降频；连续两次全量提交无步骤分提升 → 转向同基座微调/数据增强或换基座。

## 7. 主要风险与未决

1. **规则解释（最高风险）**：轻量学习头 + 同模型 VLM 自检是否被算“多个模型”？需书面确认；已有合规退化方案。
2. **评分细目未知**：步骤分公式/阶段权重未公开；只靠第三方 T06 单一证据；需用单任务探针/邮件确认各任务 rubric，不把猜测权重当官方。
3. **时延与稳定性**：基座推理 180–790ms、自检数百 ms、N 端口并发排队；必须异步/缓存/事件触发，并实测 p95/p99；不得出现异常动作离群。
4. **视觉与接触可靠性**：found34 审计显示阈值/量纲/遮挡会系统性失效；逐任务校准 + 视觉/几何+本体融合 + 不轻信计时器。
5. **泛化轴分布未知**：未见物品、人为干扰、背景变化可能大幅偏离演示；反事实增强只能近似，最终要靠真机反馈迭代。
6. **接口/相机映射与时间上限**：API 的 `cam_*_high` 与数据集 `head_stereo_*` 对应关系、测试标定、episode 时间/步数限制、语言改写分布未知；需在正式提交前验证。
7. **统计噪声**：Top1–3 差距在噪声内；单任务通道噪声大；所有效果声明需给出样本量与置信区间，避免过拟合单次榜单。

## 8. 本轮最值得押注的一句话

**在 MolmoAct2（或 WALL-OSS-0.5）单一基座外附加 SURE 轻量闭环层——用事件级场景/里程碑理解、逐任务校准的动作可用性门控和阶段分对齐的密集奖励驱动恢复与有预算重试——比换基座或堆多模型集成更可能把 28–30% 成功率和约 39 分步骤分同时推高 ≥3–5pp / ≥4 分，且默认合规、低时延、可逐步消融。**

## 来源（全部检索日期 2026-12-30）

- 官网首页/任务页/榜单/运行记录：https://unibot.unitree.com/ 、https://unibot.unitree.com/challenges.html 、https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html
- 参赛手册（中文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；（英文）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；（任务明细 wiki，当前 CAPTCHA）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg?from=from_copylink
- 提交模板与示例：https://github.com/unitreerobotics/unibot_submission （README.zh.md、example/example_policy.py）
- 数据：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （meta/info.json、meta/tasks.parquet；其余 31 个仓库同命名规范，清单见产物区）；占用统计来自 HF API（usedStorage）
- 新闻/二手确认：https://news.pconline.com.cn/2178/21785349.html （2026-07-10）；https://www.163.com/dy/article/L1GDPSOM0556I485.html ；https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html （2026-07-11）
- 模型：https://allenai.org/blog/molmoact2 、https://huggingface.co/allenai/MolmoAct2 （HF API config/safetensors，lastModified 2026-05-23）；https://github.com/X-Square-Robot/wall-x 、https://huggingface.co/x-square-robot/wall-oss-0.5 、https://arxiv.org/abs/2605.30877 （2026-05-29）、https://huggingface.co/docs/lerobot/wall_oss_05 ；https://dreamzero0.github.io/ 、https://arxiv.org/abs/2602.15922 ；https://github.com/Spirit-AI-Team/spirit-v1.5
- 第三方（非官方）：https://github.com/palontologist/unibot-muscle-memory 、https://huggingface.co/palontologist/found34-muscle-memory （2026-12-22）、https://huggingface.co/datasets/palontologist/found34-unibot-live-flights （2026-12-22）
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 灵感循环 · 第 1 轮产物（SURE 规格 / 实验设计 / 持续创新点清单）

> 检索日期：2026-12-30。本产物区从第 1 轮起维护真实 UniBot 世界挑战赛的持续创新点清单与可执行规格；上一版（第 7 轮 Geo-Flex-GNN）已随赛题纠偏整体替换。
>
> 轮次日志：R1（2026-12-30）建立事实基线（32 任务、榜单、数据、接口、规则、基座、第三方生态证据）→ 提出 SURE → 形成创新点清单 v1（P0/P1/P2）并完成首次修剪。

## 1. 事实与数据附录

### 表 A1 · 32 项任务与 HF 数据快照（全部由 HF `meta/info.json` / `meta/tasks.parquet` 实测，检索 2026-12-30）

| # | 任务 | HF 仓库后缀 | Episodes | Frames | 平均时长(s) | 指令首句（tasks.parquet 含 5 个同义句，以 `@` 连接） |
|---|---|---|---:|---:|---:|---|
| 1 | Hang the Cup | `G1_Dex1_HangCup` | 1043 | 194,564 | 6.2 | Hang the cup on the marked spot on the cup rack. |
| 2 | Fruit Basket Collection | `G1_Dex1_FruitCollection` | 1050 | 340,701 | 10.8 | Put all the fruits into the fruit basket. |
| 3 | Pack the Doll | `G1_Dex1_PackDoll` | 1060 | 624,447 | 19.6 | Pack all the dolls into the bag, then place the bag upright in front... |
| 4 | Fruit Sorting | `G1_Dex1_FruitSorting` | 1032 | 330,023 | 10.7 | Place each fruit onto the plate with the matching color. |
| 5 | Disconnect Ethernet | `G1_Dex1_DisconnectEthernet` | 1025 | 323,878 | 10.5 | Unplug the Ethernet cable from the network port. |
| 6 | Color Arrangement | `G1_Dex1_ColorArrangement` | 1533 | 625,771 | 13.6 | Arrange the blocks from right to left in the order: red, green, yel... |
| 7 | Place Photo Frames | `G1_Dex1_PlacePhotoFrame` | 1041 | 348,459 | 11.2 | Open the photo frame and place it on the table. |
| 8 | Organize Bookshelf | `G1_Dex1_OrganizeBookshelf` | 1027 | 316,651 | 10.3 | Put the top book onto the bookshelf. |
| 9 | Toolbox Storage | `G1_Dex1_ToolboxStorage` | 1064 | 1,199,136 | 37.6 | Store all the tools on the table in the toolbox and lock the toolbox. |
| 10 | Plug Charger | `G1_Dex1_PlugCharger` | 1022 | 463,451 | 15.1 | Position the power strip properly and plug the plug into the first ... |
| 11 | Pick Out Battery | `G1_Dex1_PickOutBatteries` | 993 | 479,925 | 16.1 | Pick out the batteries from the blocks and place them into the gree... |
| 12 | Unlock | `G1_Dex1_Unlock` | 970 | 420,522 | 14.5 | Unlock the lock using the key. |
| 13 | Arrange Test Tubes | `G1_Dex1_ArrangeTestTubes` | 1004 | 535,169 | 17.8 | Place the test tubes neatly back into the test tube rack. |
| 14 | Open Pill Bottle | `G1_Dex1_PourOutMedicine` | 979 | 640,970 | 21.8 | Unscrew the bottle cap and pour the medicine from the bottle into t... |
| 15 | Organize Tools | `G1_Dex1_OrganizeTools` | 1032 | 774,261 | 25.0 | Place the tools onto the tool rack from right to left. |
| 16 | Fold Towel | `G1_Dex1_FoldTowel` | 1053 | 814,363 | 25.8 | Fold the towel neatly and place it aside. |
| 17 | Organize Stationery | `G1_Dex1_OrganizeStationery` | 1028 | 738,414 | 23.9 | Put the stationery into the pencil case. |
| 18 | Pack Bag | `G1_Dex1_PackBag` | 1067 | 483,831 | 15.1 | Put the pencil case into the backpack and zip it up. |
| 19 | Zip Up | `G1_Dex1_ZipUp` | 1006 | 426,552 | 14.1 | Straighten the storage pouch and zip it up. |
| 20 | Paper Cup Stacking | `G1_Dex1_PaperCupStacking` | 969 | 402,646 | 13.9 | Stack the paper cups in front of you with two on the bottom and one... |
| 21 | Clear Plates | `G1_Dex1_ArrangePlates` | 1069 | 683,859 | 21.3 | Place the plates on the rack from right to left in the order of red... |
| 22 | Spell robot | `G1_Dex1_SpellRobot` | 1018 | 951,972 | 31.2 | Arrange the letter blocks to spell "robot". |
| 23 | Store Racket | `G1_Dex1_StorePaddle` | 1047 | 1,072,466 | 34.1 | Put the table tennis paddle into its case and zip it up. |
| 24 | Conveyor Food Sorting | `G1_Dex1_ConveyorSorting` | 1049 | 383,721 | 12.2 | Pick up the food items moving on the conveyor belt and sort them on... |
| 25 | Stack Cups | `G1_Dex1_StoreCups` | 1025 | 609,391 | 19.8 | Place the paper cups on the table into the cup rack one by one. |
| 26 | Plug In Ethernet | `G1_Dex1_PlugInEthernet` | 1009 | 496,037 | 16.4 | Plug the Ethernet cable into the network port. |
| 27 | Stack Bowls | `G1_Dex1_StackBowls` | 979 | 295,609 | 10.1 | Stack the three bowls in the order: red, green, blue. |
| 28 | Store Earphones | `G1_Dex1_StoreEarphones` | 982 | 709,077 | 24.1 | Place the earphones into the charging case and put the case into th... |
| 29 | Pack Phone | `G1_Dex1_PackPhone` | 1016 | 888,914 | 29.2 | Pack the phone into its packaging box. |
| 30 | Remove Pinned Note | `G1_Dex1_RemovePinnedNote` | 1026 | 602,619 | 19.6 | Remove the note that is pinned to the board with push pins. |
| 31 | Organize Pencil Case | `G1_Dex1_OrganizePencilCase` | 1024 | 630,494 | 20.5 | Open the pencil case zipper, place all stationery items into the pe... |
| 32 | Syringe Water Transfer | `G1_Dex1_SyringeWaterTransfer` | 1034 | 474,353 | 15.3 | Transfer water from the large cup to the small cup using a syringe. |
| **合计** | | | **33,276** | **18,282,246** | **均值 18.3s / 中位任务均值 16.4s** | 总时长 **169.28h**（30fps）；HF 总占用 **811.3 GB**（755.6 GiB） |

- 数据缺口：无失败轨迹、无阶段标签/奖励、无力/触觉；5 类泛化轴（位置/干扰物/背景/未见物/人为干扰）无显式标注；测试语言是否采自 5 同义句未知。
- 端点：最短 HangCup 6.2s，最长 ToolboxStorage 37.6s，其次 StorePaddle 34.1s、SpellRobot 31.2s、PackPhone 29.2s、FoldTowel 25.8s、OrganizeTools 25.0s；观测到的低分任务（PlugInEthernet 9.2%、PickOutBattery 16.2%、ArrangeTestTubes 17.4%）与长程任务均值得优先覆盖，但现有 runs 仅 8 条，不能据此断言相关性。

### 表 A2 · API 与数据集字段对照（提交模板 README.zh.md §2–3；数据集 info.json / first-rows）

| 类别 | API 提供（唯一可依赖） | 数据集额外字段（离线可用，在线不可直接依赖） | 设计提示 |
|---|---|---|---|
| 图像 | `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`：480×640×3 uint8 RGB | `head_stereo_left/right`（rectified 双目）、`wrist_left/right`；AV1 30fps | 先用真实帧核对 `cam_*_high` 与 head_stereo 的对应、裁剪与标定一致性 |
| 相机参数 | 未提供；离线可取数据集 `meta/info.json` 的 `camera_params`（HangCup 示例：head fx≈282, baseline≈58.25mm；wrist fx≈436） | 同一份（需逐仓库核对是否恒定） | 双目米制 3D 提升/可达/间隙/对齐误差计算的基础；若测试标定不同，退回模型深度/相对几何 |
| 状态 | 左右臂关节各 7；左右 EE base 位姿各 6；左右夹爪各 1；`lower_body` 15；`language` 单 str | 左右腿各 6、waist 3、torso/d435 6、EE torso 系位姿各 6、`recomputed_ee_valid` 等（合计 41 特征） | 训练/评分头只把 API 字段作必要输入，额外字段只做离线蒸馏/标签，避免在线缺失 |
| 动作 | joint：左右臂各 7；ee：左右 EE base 位姿各 6（xyz+rpy）；共用左右夹爪各 1、`pivot` 7；形状 (T_a, …) float32；`meta.token` | 动作还含 lower_body 15、legs 6+6、base_command 4、torso/d435 6、waist 3、`gripper_controls` 4 等 | API `pivot`/夹爪/臂范围的合法值与安全值需实测；恢复原语必须投影到所选 control_space |
| 语言 | 单条指令 str，全程不变 | `meta/tasks.parquet`：每任务 1 行、5 个同义句用 `@` 连接 | 语言→任务路由 + 阶段程序解析；同义句增强/留一句法测试；未知改写走通用阶段模板 |
| 交互 | `metadata`（control_space、obs_delta_indices、image_resize、action_chunk_size、token）；`get_action` 每次 token；`reset()`；T_a 固定 ≥1 | — | 只声明需要的最小 obs key；声明了但无用会增带宽；T_a 固定，不能在调用间变化 |
| 端口 | N 台机器人 → 8765..8765+N−1，每端口一条独立 episode；N 另行通知 | — | 共享推理后端时每端口 session/state/cache 严格隔离；注意并发排队造成的时延抖动 |

### 表 A3 · 榜单/运行记录推导与统计噪声

| 指标/结论 | 数值/公式 | 含义 |
|---|---|---|
| Top1–Top3 成功率差 | 29.7 − 27.9 = 1.8pp | 三种范式（VLA 推理/流匹配/World Model）差距落在噪声量级 |
| Top1–Top8 差 | 9.2pp | 榜单后段仍有较大提升空间 |
| 步骤分/成功率 | 1.31–1.37（各队与 8 条 runs 均在此区间） | 一次失败通常仍完成约 1/3 阶段；阶段分与成功率可同时提升 |
| 单任务 10 次的标准误 | p≈0.3 时 √(0.3·0.7/10)≈14.5pp | 单任务测试通道只适合做 rubric/视频/时延诊断，不能检验小效应 |
| 32 任务×10 次总均值标准误（近似） | √(0.3·0.7/(10·32))≈2.56pp（假设独立、同难度） | 单次全量提交的 95% 置信区间约 ±5pp；2pp 级排名差不可靠，目标需 ≥3–5pp |
| Best-of-K 理论上界（Oracle 完全正确选择，p=0.3） | K=1: 30.0%；K=2: 51.0%；K=4: 76.0%；K=8: 94.2% | 仅作上限：同模型候选高度相关且真实 verifier 不完美；K 增大同时增加时延，故只在关键决策点用 K=2–4（p=0.1 时 K=4 上限 34.4%，远低于 p=0.3 的绝对增益） |

> 噪声计算为近似推断，未计任务难度异质性与同队跨任务相关性；仅用于约束实验设计与对外表述，不构成官方统计口径。

## 2. SURE 技术规格

### 2.1 模块契约与执行伪代码（示意，非最终实现）

```python
class SUREPolicy:
    """One base model + lightweight tracker/critic/reward + deterministic recovery.
    No second foundation model, no external API, no task-level model routing."""

    @property
    def metadata(self):
        return {
            "control_space": self.cfg.control_space,          # "joint" | "ee"
            "obs_delta_indices": self.cfg.obs_delta_indices,  # only needed keys
            "image_resize": self.cfg.image_resize,
            "action_chunk_size": self.cfg.T_a,                # fixed int >= 1
            "token": os.environ["UNIBOT_SUBMISSION_TOKEN"],
        }

    def reset(self, port=None):
        self.sessions[port].clear()   # per-port: stage program, tracker, budget, caches, logs
        return {"ok": True}

    def get_action(self, obs, port=None):
        st = self.sessions[port]                          # ~0 ms: strict isolation
        s = self.tracker.update(obs, st)                  # geometry + contact + stage state (target <= 20 ms)
        prog = self.programs.match(obs["observation.language"])
        phi = self.reward.potential(s, prog)              # Phi(s) in [0,1], rubric-point aligned

        a0 = self.base.act(obs)                           # the single base model (default chunk)
        cands = [("base_default", a0)]
        if self.critic.is_low_u(s, a0) or self.at_key_event(s, prog):
            for k in range(self.cfg.K - 1):               # same weights, different flow/noise seeds
                cands.append((f"base_sample_{k+1}", self.base.sample(obs, seed=st.seed(k))))
        if self.reward.stalled(s, st) and st.retry_left > 0:
            cands += [("recovery", a) for a in self.recovery.propose(s, prog)]
        if self.critic.is_low_u(s, a0) and len(cands) == 1:
            cands += [("safe_retract", self.recovery.safe_hold(s))]

        chosen, info = self.select(cands, s, prog, st)    # hard constraints filter, then calibrated U/R score
        out = self.guard.format(chosen, self.cfg.T_a)     # clip q01/q99, slew/jerk limit, shape/dtype/token
        st.update(info, out, phi)                         # budget/cooldown/trigger counters
        self.async_selfcheck.submit_if_due(obs, s, st)    # same-model VLM, non-blocking; result used next call
        return out
```

- **`select` 规则**：先过滤硬约束（限位/NaN/形状/速度上限/工作空间）；在剩余候选中最大化校准可用性 U 与预测 ΔΦ 的组合分；若最优候选低于保守阈值且不是安全原语，则回退最低风险的基座默认/安全回撤，而不是盲目追求高 U 的激进动作。所有额外候选只在关键事件（接近目标、闭合夹爪前、插入/放置前、停滞或低 U）触发，避免每步 K 倍推理。
- **阶段程序**：`TaskProgram = {task_id, stages:[{id, weight, verifier, order}], success_rule}`；权重默认来自官方 rubric 探测（总和 100），未知时用事件模板等权 + 终态确认加权，随后以真机结果校准；保留 `inferred: true/false` 标记，避免把推断当官方。

### 2.2 密集奖励与阶段势函数

设任务 τ 的阶段集 M_τ，阶段权重 w_j（Σ w_j = 100，对应 0–100 步骤分），阶段验证器得分 φ_j(s)∈[0,1]（完成=1、未开始=0，对齐/接近阶段可取连续值但必须单调且有事件门控，防止“靠近即得分”奖励黑客）：

```
Φ_τ(s) = (1/100) · Σ_j w_j · φ_j(s)                      ∈ [0,1]
阶段完成势差： r_t^stage = Φ_τ(s_{t+1}) − Φ_τ(s_t)
总奖励/打分：  r_t = r_t^stage − λ_c·risk(o_t, a_t) − λ_j·jerk(a_t) − λ_o·outlier(a_t)
预测步骤分：   Ŝ_τ(s) = 100 · Φ_τ(s)                      （经校准对齐到官方阶段分）
能力判定：     Ŷ_τ = Π_{j ∈ mandatory} 1[φ_j(s) ≥ 0.5]   （需阶段有 precedence 与终态视觉确认）
```

- 势函数差分形式在 RL 中不改变最优策略（potential-based shaping，Ng et al. 1999）；本方案主要把 Φ 用于候选排序、停滞检测、恢复触发与重试决策，风险项承担安全/正则作用。整轨迹上阶段差分求和等于终态势，因此**不能仅靠 Φ 的全局和判断动作好**，需要预测未来终态势（小型 reward head 输出多步后的 Φ）与逐步可用性共同决定。
- 停滞检测：若连续 h 个 chunk 的阶段势增量 ΔΦ < ε 且当前阶段未完成（h 例如 2–3 个 chunk，ε 按任务/阶段校准），或夹爪闭合后物体未按预期抬起/移动（视觉/位姿验证失败），则触发恢复。**不得用盲计时器推进阶段或判完成**（found34 的 T06 与 32 任务审计已证明失败）。
- 重试预算：`max_steps_τ` 由演示时长分布设定（如 max(1.8×中位步数, p90 步数)，具体与组委会时间上限核对）；`retry_left` 给每次恢复消耗；超过预算则进入安全收尾/保持当前已完成阶段，不执行可能破坏已得分的鲁莽动作；恢复有 cooldown，防止振荡。

### 2.3 可用性评估（U）与校准

```
硬约束 C(o,a)：动作形状/dtype/token、关节或 EE 限位、单步速度/加速度上限、NaN/Inf、工作空间包围盒
软因子 f(o,a)：
  f1 可达裕度（IK/工作空间边缘距离）
  f2 场景一致性（目标物体/槽位/颜色/角色与当前阶段匹配；错目标=强负）
  f3 夹爪/接触一致性（开合状态匹配当前阶段；闭合后是否验证到 hold）
  f4 间隙/防碰（与桌面、架、干扰物、另一端夹爪距离；插入前对齐误差与容差）
  f5 动作分布合理性（相对当前任务/阶段演示动作分位的距离、速度/加速度/jerk 离群度）
  f6 预测进展（reward head 预测 ΔΦ）
  f7 语义自检（事件触发的同模型 VLM 短问答/指向一致性）
U(o,a) = σ(βᵀ f(o,a) + b) · Π_k 1[C_k(o,a) = 0]        # 软因子经校准逻辑回归/等渗回归
```

- **标签与训练**：正样本=演示 chunk（按事件阶段选取）；负样本来自反事实扰动（见 §3.2）。损失 = 二元交叉熵 + 排序 hinge（好 chunk 的 U 高于对应坏 chunk）；在留出演示/留一句法上做 Platt/等渗校准，报告 ECE/Brier；按任务画 ROC 选阈值，目标 FPR ≤10–15%，宁可保守回退（低置信不改进）也不误触发。
- **found34 教训内化**：① 夹爪命令/测量量纲与阈值逐任务用双峰/事件分布标定，不设全局阈值（其 10 任务 supervisor 完全没看到 close）；② 闭合/hold 必须视觉或位移验证（其 3 任务验证 0 次 hold）；③ 遮挡/物体沉降时延迟确认而非立即判失败（其 T06 黄色块 settling 漏判）；④ 阶段边界用事件而非百分位（其 9 任务标签失真）。
- **模型结构（轻量、可同基座合规）**：共享小型时序头（2 层 Transformer/GRU，d≈256，1–5M 参数），输入可为基座冻结视觉特征（优先，减少额外模型）或轻量 CNN/几何特征 + 本体 + 任务 embedding；共享 trunk + 任务条件偏置/少量 per-task 校准参数，避免 32 个独立大模型。若规则审查不允许任何额外学习模块，则退化为几何/规则可用性 + 同模型 VLM 自检。

### 2.4 恢复原语库与安全执行

| 原语 | 触发 | 动作内容（投影到所选 control_space，多步插值） | 验证/退出条件 |
|---|---|---|---|
| `regrasp` | 闭合后无 hold/滑脱/抓偏 | 张开→回撤 3–8cm→重新定位物体/手柄/边缘→对准预抓取→闭合→小幅抬起 | 夹爪宽度达到该任务 hold 区间 + 视觉/位姿确认物体随动 |
| `reapproach` | 抓取/放置/插入前对齐误差超阈值 | 张开或保持→退到安全位→用最新场景图重算目标位姿→再接近 | 对齐误差/间隙回到容差；否则有限次重试 |
| `insert_servo` | 插入类到接触边（如网线/充电器/试管） | 小步笛卡尔增量对齐 → 受限推入/轻摆；监控视觉对齐、关节跟踪误差/位姿停滞作无传感器接触代理 | 达到终态阶段谓词（视觉/几何确认）；超过尝试预算则回退 |
| `release_verify` | 到达放置/挂取/倒入终态附近 | 张开/释放→回撤→静止观察 6–10 帧（遮挡则换 wrist 视角或等待） | 阶段完成验证通过→提交；否则重试/重放 |
| `settle` | 移动目标/食物/物体沉降/遮挡 | 短等待或让出空间，必要时降速跟随 | 目标稳定/重新可见后继续 |
| `look` | 目标不可见/阶段不确定/未见物 | 腕相机移到预检姿态或小幅摆动获得近距视角 | 新视角下验证器置信度提高或预算耗尽 |
| `handover` | 单手不可达/双手协作/需腾手 | 另一只手稳定/接过物体，或用手肘/桌面辅助（仅针对可双手任务） | 阶段验证+安全距离检查；保守启用 |
| `safe_hold` | 所有候选低 U 或即将碰撞 | 保持/小幅回撤/张开到安全状态 | 下个 chunk 重新规划，不长时间停顿 |

- 所有恢复动作需限速/限幅、与上一 chunk 末端平滑衔接、不得产生超范围离群（README §6）；记录触发原因/次数/耗时，避免被看作不规律交互。
- 恢复次数预算：`retry_left` 初始 2–4（按任务长度与阶段数），同一阶段最多连续 2 次同型重试；若预算耗尽则执行 `release_verify`/`safe_hold` 保住已得阶段分。

### 2.5 服务、时延与接口工程（P0，先于复杂算法落地）

- **obs 与 T_a**：按基座要求声明最小 key；示例基底可参考 README 的 `obs_delta_indices`（叠帧如 `[-10,-5,-2,0]` 用于图像、`[-4,-2,0]` 用于本体），但以各基座实际训练/推理需要为准；图像可 resize（如 240×320 或 224×224），需权衡精细插入/接触阶段的 wrist 分辨率；T_a 由基座测（8/16/30），固定且有网络/时延/闭环频率取舍。若基座支持多步 horizon 而 T_a 较小，内部可在同一观测下生成并返回前 T_a 步，但下次调用必须重新读取新观测（避免陈旧开环）。
- **共享后端**：推荐 `N` 个轻量端口前端 + 1 个共享推理后端（N 可能 >1；若显存足够也可每端口一份提高隔离与时延）。每端口独立 `SessionState`（task program、tracker 记忆、阶段进度、预算、缓存、自检 future、日志）；推理后端无 episode 状态；`reset(port)` 只清该端口。并发请求用有界队列/短微批，设置 deadline；多端口同时调用时若排队超过预算，优先保证 base 快路径（可丢弃/延后非关键自检）。
- **时延设计目标（待实测校准，不是承诺）**：

| 路径 | 组成 | 设计目标 | 说明 |
|---|---|---|---|
| 快路径 | tracker ≤20ms + reward/U 头 ≤10ms + 选择/格式 ≤5ms + 基座前向 | 目标 p50 ≤ 基座单次 + 30–50ms；p95 稳定（不出现数量级抖动） | 基座参考：MolmoAct2 base 约 180ms（H100 环境）；WALL-OSS-0.5 需本机测 |
| 慢路径（同模型自检） | 同权重 VLM 短约束查询 300–800ms（MolmoAct2 Think 约 790ms，base 180ms） | 默认异步：返回 chunk 后后台算，下次调用就绪才用，不就绪忽略；不在关键路径等待 | 若选择同步定期自检，必须固定节奏并满足 p95/可信度要求 |
| 离线特征/评估 | 小头训练、校准、离群检测 | 不占用在线关键路径 | 在线仅做前向/几何 |

- **动作规律性护栏**：逐任务统计演示各动作维度 q01/q99（带合理外扩如 q0.5/q99.5）做软裁剪；限制速度/加速度/jerk；恢复原语在多个控制步内插值；禁止直接拼接 0 或未初始化 pivot；所有 float32、形状 (T_a,…)、token 同步；每次 reset 重新初始化历史帧缓存（obs 叠帧由评测端提供，但内部平滑/积分器需清空）；用 `example_env.py`/`run_client.py` 本地逐步验证。
- **控制空间选择**：`ee` 便于笛卡尔约束、间隙/对齐几何、恢复小步伺服；`joint` 通常是演示动作原生空间。数据集同时含 joint 与 EE 标签，可在单任务探针上比较“基座在两种空间下的成功率/时延/动作规律性”；若基座在 ee 下精度显著下降，则保持 joint，用从演示拟合的轻量 delta-IK/Jacobian 把 EE 恢复原语映射回关节（数据集 EE/joint 对可训练小 IK 模型或做局部线性化）。
- **合规自检清单**：单一基座权重；无多模型路由/集成；无外部 API；自检只用同一基座 VLM 权重或同提交内小头；确定性几何/接触/恢复属于控制器；所有额外学习模块进入同一 policy 类并随提交部署；token 双处携带；端口数=N；每端口状态隔离；不在关键路径上做不可控等待；不人为制造时延/动作异常。

## 3. 训练数据流水线（事件级、反事实、可校准）

### 3.1 事件切分与阶段标注（不用时间百分位）

1. 对每个任务统计演示夹爪指令/状态的分布（双峰/变点），逐任务标定 close/open 阈值与 hold 宽度区间（参考 found34 教训：其 10 任务因阈值错完全漏检 close，3 任务 hold 验证为 0，6 任务量纲不一致）。
2. 检测夹爪事件（close/open 持续帧）→ 验证 hold（夹爪宽度稳定 + 物体随 EE 移动/RGB 差异）→ lift/transport（EE z/位移 + 物体位移）→ 对齐/插入/放置（目标区域在容差内或视觉关系成立）→ 释放→终态静止确认。
3. 用双目 3D/EE 位姿/物体轨迹自动打弱标签；抽 50–100 条/任务回放视频人工核对（重点检查抓取/释放边界与遮挡段），生成黄金小集用于评估验证器。
4. 每任务导出 `stages.json`：阶段列表、顺序/并行关系、自动标签统计、事件阈值、视觉验证条件；允许未知/分割失败 episodes 标记，训练时不强行伪标。
5. 与官方 rubric 对齐：向组委会/单任务通道获取阶段名称、points、success 规则；已见第三方报告 ColorArrangement 为红右 30/绿中 30/黄左 40；其余任务以官方返回为准，未获得前保留 `inferred=true`，不以猜测权重对外宣称官方口径。

### 3.2 反事实负样本（覆盖 5 类泛化轴）与偏好对

| 泛化轴 | 离线可造的监督 | 用于 | 注意 |
|---|---|---|---|
| 位置变化 | 目标物体/目标位姿在演示中加 ±Δ 平移/旋转（分档 2–20cm / 5–30°），合成目标容差外/内样本；EE 目标偏移生成动作负样本 | U 的对齐/可达/碰撞因子；奖励的容差校准 | 平移不能破坏物理可达性标注；最终以真机测试为准 |
| 干扰物存在 | 从其他 episode/任务裁剪物体贴入目标附近；在场景图中加入虚拟障碍物做间隙检查 | U 的间隙/防碰；场景图鲁棒性 | 贴图伪影风险；以几何障碍物 + 真实背景替换混合 |
| 背景差异 | 跨 episode 背景/桌布/相机曝光颜色扰动；留一背景验证 | 视觉特征/阶段验证器的 OOD 鲁棒 | 避免把背景当捷径标签（背景-任务相关性泄漏） |
| 未见物品 | 留一物体/颜色/纹理组合验证；把 A 任务物体换到 B 场景作为负/难例；利用基座 VLM 开放词表定位 | 开放词表 grounding；同模型自检；U 的场景一致性 | 挑战赛未见物品定义未知；不能假设与训练同分布 |
| 人为干扰 | 随机遮挡块/帧丢弃/运动模糊/相机短抖/临时手部遮挡合成；利用 found34 live flights 的真实失败/遮挡段 | 自检触发、停滞检测、恢复 | 真实人手干扰无法完全仿真；只作鲁棒性压力测试 |
| 动作失败 | 夹爪提前闭合/闭合失败、目标错位、动作截断、动作加噪/反转、速度超限；以及 found34 真机失败段 | U 的明确负样本；恢复触发；偏好对 | 负样本避免过于离谱导致 critic 只学到表面速度/幅度 |

偏好对构造：同一观测下 (演示/更接近终态 chunk 为正) vs (扰动/更远/错误阶段 chunk 为负)；或同轨迹中未来阶段进度更高的 chunk 优先。用于排序损失/偏好奖励模型（后续可转为 DPO 偏好数据）。

### 3.3 小型验证/奖励/可用性头的训练与资源估算（估算，需实测确认）

- **输入与规模**：只抽事件附近关键帧窗口（如每 2–5 帧取 1 帧，围绕抓取/放置/对齐/释放 ±1s）；全量 18.28M 帧的 5–10% ≈ 0.9–1.8M 帧，优先 ~100k–300k 短片段（片段 4–16 帧、2–4 相机）；特征可先离线缓存（冻结基座视觉特征或小型视觉骨干），特征库预计数 GB–数十 GB，而非全量重放 811GB 视频。**只下载需要的子集/流式读取**以控制存储与时间。
- **模型**：共享小时序头（2 层 Transformer/GRU，d=256，约 1–5M 参数）+ 任务 embedding + per-task 校准偏置；输出每阶段完成概率、不确定度、可用性 logit、偏好 logit。优先复用基座视觉特征以减少额外模型/规则风险。
- **训练设置**：bfloat16/float32 均可；冻结视觉特征 -> 小头训练通常单卡小时到 1–2 GPU 天；数据划分按 episode（同任务留出 10–20%），并做留一 paraphrases/留背景测试；重采样平衡 32 任务与失败/负样本；校准集与测试集分离。
- **评估集**：每任务选 50–100 条未参与训练的演示、若干 live flight 片段（T06 可用但仅单任务）、反事实测试集；报告阶段 F1、时序 IoU、ECE、Brier、可用性 AUC/AP、FPR@TPR95、奖励秩相关、触发率。
- **算力**：基座推理占主要 GPU（MolmoAct2 F32 权重 21.8GB，bf16 约 11GB+激活；WALL-OSS-0.5 4B 约 8GB+激活；具体取决于实现/批量）；N 端口共享后端可降低显存但需并发隔离；小头训练另需 1–2 张 GPU 数天。若只有有限算力，先做 Wall-OSS-0.5 + 几何/规则 U 与事件奖励，再上学习头。

## 4. 实验设计与验证计划

### 4.1 指标与验收阈值（初始目标，可按数据校准调整）

| 层面 | 指标 | 目标/阈值 | 备注 |
|---|---|---|---|
| 阶段/场景理解 | 阶段检测 F1、边界时序误差、ECE | F1 ≥0.8（黄金小集）；ECE ≤0.05；遮挡/未见物不崩 | 逐任务报告 + 宏平均 |
| 可用性 critic | AUC/AP、FPR@TPR95、误触发率 | AUC ≥0.75（最低门 0.65）；误触发 ≤10–15% | 分扰动档位/泛化轴报告 |
| 奖励/停滞 | 与官方/人工阶段分 Spearman；停滞检测 precision/recall | ρ ≥0.7；停滞召回 ≥0.8 且误报可控 | 与步骤分对齐是核心 |
| 服务/可信度 | p50/p95/p99 时延、抖动、动作离群率、格式通过率 | p95 接近基座 + ≤50ms；离群≈0；本地 run_client 100% 通过 | 并发 N 端口下压测 |
| 真机/排名 | 32 任务平均成功率、步骤分 | 相对同基座 +≥3pp / +≥4 分（目标区间）；不劣化时延/动作 | 需全量提交验证；单任务仅诊断 |

### 4.2 阶段化实验

- **Phase 0（接口/服务，1 周内）**：跑通 `example_policy` → `example_env/run_client`；接入基座（先 WALL-OSS-0.5 或 MolmoAct2）；核对测试观测 key、相机映射/标定/裁剪、T_a、action 范围；本地压测 N 端口并发与共享后端；记录基座 p50/p95/p99 与动作分布；验证 token/格式。产出：可运行服务骨架 + 时延/动作基线表。
- **Phase 1（离线，1–2 周）**：完成 32 任务事件切分与黄金小集；训练阶段验证器/奖励头/可用性 critic；离线测试反事实 5 轴压力；做消融；确定触发阈值与校准曲线；形成 `rubric.json` v0（官方项标注来源/日期，推断项标注 inferred）。
- **Phase 2（单任务通道探针，3–5 天）**：候选任务 8 个：HangCup（短程）、PlugInEthernet（精细插入）、ArrangeTestTubes（细放）、ToolboxStorage（长程多阶段）、FoldTowel（可形变）、PackBag（多阶段+拉链）、RemovePinnedNote（精细抽取）、ConveyorSorting（移动目标）。用途：向组委会索取/确认逐阶段评分；对比基座 vs SURE 的失败类型与触发日志；检查动作时延/规律性；观察真实遮挡/干扰/未见物品；每个任务重复多次但只作诊断（10 次 SE≈14.5pp）。
- **Phase 3（正式提交 320 rollout，2 轮）**：先提交基座基线（若预算/提交次数允许）与 SURE；目标 +3–5pp 成功率、+4 分步骤分；若榜单提供分任务/视频，按任务做误差归因；第二轮只改一个主要模块（如自检/恢复/门控）以保留可归因性。遵守组委会提交频率/审核要求。
- **Phase 4（可选离线适配）**：用高质量偏好对（演示 vs 反事实坏例 + 真机失败片段）对同一基座做 LoRA/DPO 或小适配器微调（仍是同一基座），验证是否带来额外增益且不破坏时延；若无稳定增益或规则风险则不上。

### 4.3 消融矩阵

| 变体 | U 门控 | R 停滞/恢复 | 同模型自检 | Best-of-K | 作用定位 |
|---|---|---|---|---|---|
| A: base 单基座 | — | — | — | — | 基线与下界 |
| B: +服务壳/动作护栏 | — | — | — | — | 验证时延/规律性/兼容性（多数场景应≈A 精度且更稳） |
| C: +U 门控（默认 chunk/安全回退） | ✓ | — | — | — | 测避免坏动作的增益 |
| D: +R 停滞/恢复原语（不重排） | — | ✓ | — | — | 测挽救差一步失败的增益与步骤分 |
| E: +自检（异步低频） | — | — | ✓ | — | 测 OOD/遮挡/未见物下的语义纠偏 |
| F: +同模型 Best-of-K | ✓ | — | — | ✓ | 测 verifier 质量与候选相关性/时延代价 |
| G: 完整 SURE | ✓ | ✓ | ✓ | ✓ | 目标组合（按需开关避免过拟合） |

每个变体记录：成功率、步骤分、触发率/恢复成功率、误触发率、时延（p50/p95/p99）、动作离群率；离线指标与真机结果分开报告。优先跑 C/D/G 三个核心对比，控制变量。

### 4.4 统计与功效提醒

- 正式榜单指标：32 任务×10 次，近似 SE 2.6pp；1–2pp 改进无法与噪声区分；建议把方案目标定为 ≥3–5pp，并把步骤分（并列排序项）也作为联合目标；若要声称可靠增益，需多轮提交/更细日志验证方向一致性。
- 单任务 10 次 SE≈14.5pp：仅用于 rubric、失败分类、接口/时延与触发率诊断；不要用“某任务 +10pp”宣传方案效果。
- 离线验证器指标样本量大、方差低，但存在与真机成功率的分布差；最终以真机全量提交为准。

### 4.5 时间线（5–6 周，建议）

| 周 | 交付 | 依赖 |
|---|---|---|
| W1 | 注册/合规确认（邮件）、数据元信息与事件切分脚本 v0、Phase 0 服务壳/基座接入 | 账号/token、基座权重、GPU |
| W2 | 32 任务阶段程序/黄金小集、可用性 critic v0、奖励头 v0、离线评测 | 关键帧与特征缓存 |
| W3 | 恢复原语（优先 8 类探针任务）、异步自检（同模型）、离线消融、时延压测 | 相机标定/接口实测 |
| W4 | 单任务通道探针（8 任务）→ 调阈值/触发/预算；更新 rubric.json | 单任务测试名额 |
| W5 | 正式全量提交第一轮 → 归因；第二轮单变量改进 | 提交审核/评测周期 |
| W6（可选） | 偏好数据/同基座 LoRA/DPO、扩展原语/主动观测 | 前序结果与算力 |

## 5. 持续迭代创新点清单 v1（每点含动机/差异/可行性/资源/落地/风险）

> 状态标记：`深`=本轮深化并保留；`候`=候选；`缓`=暂缓；`删`=本轮修剪。后续每轮在本表上更新状态与结论（优先深化/修剪）。

| ID | 创新点 | 优先级/状态 | 动机 | 与现有方案的差异 | 技术可行性 | 所需资源（数据/算力/接口） | 落地步骤 | 风险与缓解 |
|---|---|---|---|---|---|---|---|---|
| I1 | **SURE 单基座自验证执行外挂层**（S+U+R+E 总成） | P0 / 深 | Top1–3 仅差 1.8pp，可靠性+步骤分留白大；失败集中在接触/精细/长程 | 不是新基座/多模型集成，而是在任一强 VLA 外做模型无关、阶段对齐的闭环验证与恢复；区别于 found34 的任务专用小 engram | 高：几何/事件/小头可离线训；同模型自检需工程接入；无需重训基座 | 32 任务演示与元信息；1–2 GPU 推理/训练；官方 API 与单任务探针；N 端口服务 | W1 服务壳+基座 → W2 阶段/奖励/U v0 → W3 恢复+离线消融 → W4 探针 → W5 全量提交 | 规则对“单模型”解释（邮件确认，退化纯确定性）；时延/误触发（异步+阈值+保守回退）；分布差（真机迭代） |
| I2 | **事件级阶段切分 + 官方 rubric 对齐的密集奖励** | P0 / 深 | 步骤分≈成功率×1.35；阶段权重决定奖励对齐；found34 证明百分位切分/盲目计时会错标 | 不用固定时间百分位或纯 cycle 计数；接触/夹爪/视觉/3D 事件混合，权重显式对齐官方 100 分 rubric（含 inferred 标记） | 高：数据有夹爪/EE/双目；颜色任务已有官方三阶段旁证；其余需 probe 确认 | 33,276 eps 关键帧；标定阈值；单任务通道获取 rubric；少量人工审核 | 自动切分→黄金小集校验→`rubric.json`→训练验证器/奖励头→斜坡校准 | 官方 rubric 未知/不公开（先 probe+inferred）；遮挡/失败演示弱标（不确定度/忽略）；事件阈值误差（逐任务校准） |
| I3 | **校准化动作可用性 critic + 保守门控** | P0 / 深 | 避免错目标/碰撞/过早闭合等坏 chunk；低分任务对恢复弹性最大；§6 要求无异常动作 | 不是模型置信度阈值；因子化硬约束×软因子+逐任务校准；可解释诊断（哪一因子低） | 中高：合成负样本+演示正样本可训；几何/运动学强信号；可在小头上跑 ≤10ms | 事件正样本、反事实负样本；几何/标定；基座冻结特征；离线标注；1 GPU | 生成正负样本→训练/校准→选 FPR 阈值→离线 AUC/误触发→探针验证→上线只关键事件触发 | 误报/漏报；合成→真机域差；阈值不稳；分布外场景（保守回退+不确定性弃权+真机校准） |
| I4 | **恢复原语库 + 停滞检测 + 步骤分感知重试预算** | P0 / 深 | 差一步失败多；恢复可同时抬成功与步骤分；长程/插入任务收益最大 | 通用基座无恢复；found34 只有 T06 颜色伺服；本方案把恢复做成参数化、跨任务原语并用势函数驱动 | 中高：joint/ee 原语可实现；ee 空间可直接几何伺服；joint 需 IK（可由演示拟合）；无触觉需用视觉/位姿/跟踪误差代理 | API 动作空间测试；演示轨迹；IK/几何模块；真机探针；恢复预算参数 | 列原语→在 8 任务探针验证→停滞/失败触发→预算/冷却/平滑→逐步扩任务 | 恢复造成二次破坏/振荡；无触觉时接触估计错；时间预算超限；动作不规律（限幅/插值/预算/安全回退/冷却） |
| I5 | **同模型 VLM 自检（事件触发、异步、缓存）** | P0–P1 / 深 | 未见物/遮挡/背景变化需语义纠偏；不能引入第二模型；WALL/Molmo 均有 VLM 通路 | 不是加外部 VLM/第二基座；直接用同一权重做短约束查询；默认异步不阻塞关键路径 | 中高：WALL-OSS-0.5 的 VL expert 明确支持 VQA/grounding；MolmoAct2 VLM 通路需工程验证；查询需少而准 | 基座权重与推理代码；同模型查询封装；缓存/事件调度；少量标注校准 | 验证基座文本查询接口→设计是/否/指向问题→离线校准置信度→异步/缓存集成→消融 E 组 | 规则被算多模型（书面确认+退化）；查询慢/抖动（异步/固定低频/丢弃过期）；VLM 幻觉（约束输出+概率阈值+几何交叉验证）；显存/并发竞争（限流） |
| I6 | **覆盖 5 类泛化轴的反事实硬负样本与偏好数据** | P1 / 候 | 5 轴正是测试设置，训练只有专家演示；U/R/自检都缺负样本 | 不是只做像素增强；同时造几何/动作/背景/物体/遮挡的对照与偏好对，并留分割验证 | 高（离线）；部分轴（人为干扰/未见物）近似有限 | 演示数据/双目；渲染或编辑工具；found34 live flights（可选，CC-BY）；存储/特征缓存 | 设计每轴变换→合成→人工抽检→训练/压力测试→真机探针验证迁移 | 合成伪影导致捷径学习；分布不匹配；需以数据划分和真实探针检验，不把合成提升当最终收益 |
| I7 | **同模型 Best-of-K chunk 重排（关键决策点）** | P1 / 候 | 同模型多次采样有机会挑出更优 chunk；可增益但成本高 | 不是多模型集成；候选全部来自同一基座；只在关键事件/低 U 触发，K=2–4 | 中高：flow/diffusion 采样可换种子；需 verifier 能区分好坏（AUC 关键）；时延随 K 增 | 基座多采样支持；U/R 评分头；时延预算；单任务探针 | 离线测候选相关性与 verifier 排序 AUC→决定 K/触发点→异步或关键步执行→消融 F 组 | 候选高度相关导致增益小；额外时延/丢步；verifier 偏差放大；仅在证据支持时启用 |
| I8 | **服务壳：端口隔离/共享后端/时延与动作规律性护栏** | P0 / 深 | 提交硬要求；N 端口并发与 §6 可信度；found34 也证明格式/标定疏忽会直接失效 | 把平台约束前置为一等公民：session 隔离、deadline/丢弃过期自检、动作分位裁剪/限速/插值、离群/时延日志 | 高：纯软件工程，可先于模型完成；本地 example_env/run_client 可验证 | 官方模板；N 端口压测；GPU 服务；动作统计；无损日志 | W1 完成骨架/压测→接入基座→每次改动跑格式/时延回归→线上监控 | 共享后端排队抖动；状态串台；恢复动作破坏规律性；显存不足（共享/副本权衡、超时保护） |
| I9 | **基座 A/B：MolmoAct2 vs WALL-OSS-0.5（同 SURE）** | P0 / 深 | Top1 精度最高；Top2 更小、自带文本自检通路；DreamZero 过重不先选 | 不押注单一基座；在相同 SURE 包装下以精度/时延/可集成性选型，保持模型无关 | 高：两者均开源且有 LeRobot/推理代码；需各自接入适配 | 两套权重与推理环境（GPU 显存）；离线/探针时延精度；1–2 周工程 | 先接入一个跑通→同条件测 fast/slow 时延与动作空间→单任务探针选主基座→保留切换接口 | 工程耗时/显存限制；MolmoAct2 F32 转换与许可/版本差异；WALL 在 UniBot 上需微调/适配细节（以开源代码为准） |
| I10 | **主动观测（wrist look）/双手交接/再抓取原语扩展** | P2 / 缓 | 遮挡、不可见、单臂够不到等场景；长程双手任务（如 PackDoll、StoreEarphones）可能需要 | 把“看”与“换手”做成受预算约束的动作原语，由阶段/可用性触发，而非一直动 | 中：需要安全姿态/可达验证；无力的传感器时需视觉确认；双手任务控制复杂 | 相机/位姿标定；动作原语；探针数据；更多恢复预算设计 | 待 I1–I4 稳定后选 3–5 个任务试点→扩展 | 动作空间风险/碰撞/时间；建议先手腕 look，双手交接后置 |
| I11 | **同基座 DPO/LoRA 离线微调（偏好数据）** | P2 / 缓 | 外挂层上限受基座限制；偏好数据可进一步对齐阶段分；仍满足单模型 | 不是从零训练/换模型；用同一基座轻量适配器，输入含 SURE 的阶段/可用性信号，先离线后上线 | 中：需要成对偏好数据与稳定训练；数据域外风险；48GB/80GB GPU 可行性与推理增量 | 偏好对（演示/反事实/真机失败）、LoRA/DPO 代码、GPU、离线评估与回滚 | 待 I2/I3/I6 产出可靠偏好对→小规模 DPO/LoRA→离线/探针验证→必要时才全量 | 过拟合单任务/合成偏差；破坏原有泛化；时延/显存增加；先设严格回滚与保留权重 |

**本轮修剪/排除（不进入清单）**：

- 从零训练新通用 VLA/World Model：资源不可承受，且 Top1–3 架构差距仅 1.8pp，性价比低。
- 多模型集成/按任务路由：规则明确“不得混合使用多个模型一起测试”，删除。
- 以时间百分位/盲计时器切阶段或判完成：found34 审计实证 9 任务阶段错标、T06 计时器假高分，删除。
- 全局固定夹爪/接触阈值：found34 10 任务漏检 close、3 任务零 hold，删除，改为逐任务标定。
- 任务专用小 engram 作为主策略：只借闭环保姆/接触验证思想，不作为主方案（泛化/维护成本高）。
- 真机在线 RL 探索：真机时间/安全/样本效率不允许，仅保留离线偏好学习。
- 额外通用 VLM/外部 API 作为场景理解或打分器：合规与延迟风险，删除。

## 6. 开放问题与给组委会的邮件草稿（challenge_support@unitree.com）

需要确认的问题（按重要性）：
1. 单模型条款边界：一个提交内使用“单一基座权重 + 随提交部署的轻量感知/评分头 + 同一基座自身的 VLM/文本查询通路 + 确定性控制/恢复原语”是否合法？明确“不得混合多个模型”是否仅指不得跨任务使用不同基础模型？
2. 逐任务步骤分（过程分）的官方阶段名称、分值与成功判定；单任务测试通道是否会提供 rubric 明细（像 ColorArrangement 30/30/40 那样）？
3. 单 episode 的时间/步数上限、重试是否允许/计分如何计算、超时/截断如何判分；N 台机器人/端口数量与提交频率限制。
4. 测试时相机键 `cam_left_high`/`cam_right_high` 与数据集 `head_stereo_left/right` 的对应与标定是否一致？是否提供在线相机内参/外参？测试语言是否采自 tasks.parquet 的 5 个同义句或有未见过改写？
5. 控制空间：joint/ee 的动作范围、pivot 语义、安全限幅/控制器接口；`recomputed_ee_valid` 或 EE 位姿是否可靠可用？提交 token 申请流程与本地/线上测试名额。

邮件草稿（可按实际注册信息补充）：

> 主题：UniBot 世界挑战赛参赛咨询：单模型边界、评分细则与接口标定
>
> 您好，我们计划参加 UniBot 世界挑战赛通才模型赛道，希望确认以下事项：
> 1）规则要求“所有任务基于同一模型、不得混合多个模型一起测试”。若我们在单一基座模型权重之外，部署随同一提交发布的轻量场景/可用性评分模块（百万参数级），并使用同一基座模型自身的 VLM/文本查询能力做阶段性自检（不调用任何外部模型或 API），是否属于合规的单一模型提交？
> 2）能否提供 32 个任务的步骤分/过程分阶段明细（阶段名称、分值、成功判定），以及单任务测试通道是否可返回这些 rubric 信息？
> 3）每个 episode 是否有时间或控制步数上限？失败后的重试是否允许，如何计分？正式评测的机器人数 N、端口数及提交频率限制是什么？
> 4）测试时 `cam_left_high`/`cam_right_high` 与开源数据集中 `head_stereo_left/right` 是否对应同一对相机？测试时是否使用相同相机标定，或能否提供内参/外参？测试语言指令是否会使用 tasks.parquet 中的 5 种同义句之外的改写？
> 5）joint 与 ee 两种控制空间的允许范围、pivot 默认/安全值及控制器约束，是否有更详细的文档？
> 感谢！

## 7. 来源（全部检索日期 2026-12-30）

- 官方页面：https://unibot.unitree.com/ 、https://unibot.unitree.com/challenges.html 、https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html
- 参赛手册中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；任务 wiki（CAPTCHA）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg?from=from_copylink
- 提交模板：https://github.com/unitreerobotics/unibot_submission （README.zh.md、example/example_policy.py、example/example_env.py、policy/）
- 数据：32 个 `https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<Task>` 仓库（`meta/info.json`、`meta/tasks.parquet`、首行 features 抽检）；占用合计由 HF API `usedStorage` 求和；示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- 新闻：https://news.pconline.com.cn/2178/21785349.html （2026-07-10）；https://www.163.com/dy/article/L1GDPSOM0556I485.html ；https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html （2026-07-11）
- 基座：https://allenai.org/blog/molmoact2 、https://huggingface.co/allenai/MolmoAct2 （config/safetensors API，lastModified 2026-05-23）；https://github.com/X-Square-Robot/wall-x 、https://huggingface.co/x-square-robot/wall-oss-0.5 、https://arxiv.org/abs/2605.30877 、https://huggingface.co/docs/lerobot/wall_oss_05 ；https://dreamzero0.github.io/ 、https://arxiv.org/abs/2602.15922 ；https://github.com/Spirit-AI-Team/spirit-v1.5
- 第三方（非官方，2026-12-22）：https://github.com/palontologist/unibot-muscle-memory 、https://huggingface.co/palontologist/found34-muscle-memory 、https://huggingface.co/datasets/palontologist/found34-unibot-live-flights ；其 scoring.json 中自述 ColorArrangement 官方 rubric 经单任务测试提供、其余任务为推断（inferred），本报告对二者均明确区分。
<!-- ARTIFACT:END -->