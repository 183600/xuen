<!-- ARTIFACT:START -->
# 产物区 · R4 UniBot-V1 方案 v4 · 新循环第 1 轮（2026-12-20）· 灵感词：**UniBot / 差异化定位 / VLA**

> 继承：C0–C13 与 PV 三层原型栈全部继承；本轮新增 **C14–C21**，剪除 **C22（独立步骤分头）**，降级 C8/C9。检索日期 **2026-12-20**。来源编号见 §11；榜单、规则、32 个数据集的 `meta/info.json` 均已本轮直读，WAF 说明见 §1.5。

## 0. 结论先行

1. **官方榜单已可直读**：MolmoAct 29.7%、WALL-OSS 28.5%、DreamZero 27.9%、Spirit 25.9%、DM 23.5%、PI 22.8%、GigaBrain 22.6%、GR00T 20.5%。top-8 均值 25.18%，std 3.09pp；top-3 仅差 1.8pp，且三种架构并存 ⇒ **基座架构不是分水岭**。[S1][S2]
2. **规则把目标写死**：单模型、32 任务 × 每任务 10 次（5 类泛化各 2 次）、单次 180 秒、先比成功率再比步骤分、单任务调试不计分。⇒ 成功率是唯一主目标；泛化轴已知；调试通道是免费 A/B 实验室。[S7][S8]
3. **数据结案**：33,276 episodes / 18,282,246 帧 / 169.28h；平均 549.4 帧/ep；帧份额 max/min **6.16×**，任务 episode 数 max/min 仅 **1.58×** ⇒ 任务级配比是伪问题，长度分层 + 相位配比才是真问题。[S11][S12]
4. **步骤分是成功率的仿射影子**：8 个榜单点 + 8 个逐任务点的 step/success 比值 1.31–1.37（均值 1.341），反推失败 episode 仅拿 ~11.6% 过程分 ⇒ 排名由成功率决定；**剪除独立步骤分头**。[S1][S4]
5. **差异化白空间**：可靠性层（C17）+ 单任务调试台（C14）+ 长度/相位配比（C15）+ 接口零错（C0/C21）；红海是新 14B WAM、跨本体预训练、堆参数。[S13][S14][S15][S16]
6. **方案 v4 = TRUST-VLA**：开放基座 bake-off + 相位感知双空间动作头 + N=4 候选 chunk 可信栈 + 边界/干扰监控 + MiX-32 v2 + N 端口服务。推理主路径不变，可信层只增加少量动作头/小模型计算。
7. **最大风险**：规则/接口未知项（gripper 范围、pivot、ee IK、外部数据）与 verifier 相关性；单任务调试台是唯一低成本证伪通道，必须先于全量训练执行（§9）。

## 1. 赛事事实核验（2026-12-20）

### 1.1 官方榜单与步骤分关系

| 排名 | 模型/用户 | 成功率 | 步骤分 | step/success | 反推失败过程分 |
|---|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | 1.31 | 13.2 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | 1.36 | 14.5 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 1.36 | 13.9 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | 1.33 | 11.5 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | 1.35 | 10.7 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | 1.34 | 10.1 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | 1.31 | 8.9 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | 1.37 | 9.6 |

- 统计：成功率均值 25.18%，std 3.09pp；top-3 spread 1.8pp；top-8 spread 9.2pp；step/success 均值 1.341；失败过程分均值 11.55%。[S1]
- 逐任务 runs 同构：DreamZero Paper Cup Stacking 25.9/35.2、Fold Towel 23.3/31.6；Spirit Organize Pencil Case 21.2/28.1、Color Arrangement 25.7/34.2、Disconnect Ethernet 33.4/44.4；PI Pick Out Battery 23.4/31.5、Unlock 28.2/37.8；DM Organize Tools 19.1/25.8。[S4]
- **推断（非官方公式）**：设 step = s·100 + (1−s)·p，s 为成功率，p 为失败 episode 的平均过程分；由 16 个公开点反推 p ∈ [8.9, 14.5]，均值 11.6。失败大多发生在早期（抓取/接触前），而不是最后一步。任务卡的具体得分点仍需邮件补齐（§9）。

### 1.2 规则硬约束

| 约束 | 内容 | 对策略的含义 |
|---|---|---|
| 单模型 | 所有任务须基于同一模型；不得混合多个模型；架构不限（World Model / VLA 均可） | 允许单模型内多专家/多动作头；禁止 32 个任务专用模型 |
| 任务与次数 | 32 任务；每任务 10 次独立运行；5 类泛化各 2 次 | 测试分布已知；可按五轴设计增广与监控 |
| 泛化轴 | 位置、干扰物、桌面背景、未见物品、人为干扰 | 每轴 2/10；人为干扰与未见物品是可靠性层的主要目标 |
| 超时 | 单次最大 180 秒；超时记失败；按执行情况算步骤分 | 正常 episode 平均 18.3s、最长 37.6s，超时不紧；主要惩罚循环/卡死 |
| 排名 | 先总平均成功率；相同则总平均步骤分；仍相同则提交早者靠前 | 成功率优先；步骤分只在极端平局时起作用 |
| 调试通道 | 单任务可单独测；不计入榜单 | 10 次同分布，可做机制 A/B；排期是唯一成本 |
| 部署 | 官方只做远程 API 调用；不提供算力；N 个连续端口（8765 起） | 自备 GPU；N 端口并发与状态隔离是硬要求 |
| 数据 | 每队可获得 32 任务全部真机数据 | 官方数据是主训练集；外源数据规则未明示，需邮件 |

来源：[S7][S8][S6]。

### 1.3 数据事实（32 个 `meta/info.json` 直读）

总计 **33,276 episodes / 18,282,246 帧 / 30fps = 169.28h**；约 811GB；4 相机（头部双目 + 双腕）；640×480；AV1；LeRobot v3.0。[S11][S12]

| 任务 | episodes | frames | 平均帧/ep | 平均时长(s) | 帧份额 | 相对宏平均 |
|---|---:|---:|---:|---:|---:|---:|
| ToolboxStorage | 1064 | 1,199,136 | 1127.0 | 37.6 | 6.56% | 2.10× |
| StorePaddle | 1047 | 1,072,466 | 1024.3 | 34.1 | 5.87% | 1.88× |
| SpellRobot | 1018 | 951,972 | 935.1 | 31.2 | 5.21% | 1.67× |
| PackPhone | 1016 | 888,914 | 874.9 | 29.2 | 4.86% | 1.56× |
| FoldTowel | 1053 | 814,363 | 773.4 | 25.8 | 4.45% | 1.43× |
| OrganizeTools | 1032 | 774,261 | 750.3 | 25.0 | 4.24% | 1.36× |
| StoreEarphones | 982 | 709,077 | 722.1 | 24.1 | 3.88% | 1.24× |
| OrganizeStationery | 1028 | 738,414 | 718.3 | 23.9 | 4.04% | 1.29× |
| PourOutMedicine | 979 | 640,970 | 654.7 | 21.8 | 3.51% | 1.12× |
| ArrangePlates | 1069 | 683,859 | 639.7 | 21.3 | 3.74% | 1.20× |
| OrganizePencilCase | 1024 | 630,494 | 615.7 | 20.5 | 3.45% | 1.10× |
| StoreCups | 1025 | 609,391 | 594.5 | 19.8 | 3.33% | 1.07× |
| PackDoll | 1060 | 624,447 | 589.1 | 19.6 | 3.42% | 1.09× |
| RemovePinnedNote | 1026 | 602,619 | 587.3 | 19.6 | 3.30% | 1.05× |
| ArrangeTestTubes | 1004 | 535,169 | 533.0 | 17.8 | 2.93% | 0.94× |
| PlugInEthernet | 1009 | 496,037 | 491.6 | 16.4 | 2.71% | 0.87× |
| PickOutBatteries | 993 | 479,925 | 483.3 | 16.1 | 2.63% | 0.84× |
| SyringeWaterTransfer | 1034 | 474,353 | 458.8 | 15.3 | 2.59% | 0.83× |
| PlugCharger | 1022 | 463,451 | 453.5 | 15.1 | 2.53% | 0.81× |
| PackBag | 1067 | 483,831 | 453.4 | 15.1 | 2.65% | 0.85× |
| Unlock | 970 | 420,522 | 433.5 | 14.5 | 2.30% | 0.74× |
| ZipUp | 1006 | 426,552 | 424.0 | 14.1 | 2.33% | 0.75× |
| PaperCupStacking | 969 | 402,646 | 415.5 | 13.9 | 2.20% | 0.70× |
| ColorArrangement | 1533 | 625,771 | 408.2 | 13.6 | 3.42% | 1.10× |
| ConveyorSorting | 1049 | 383,721 | 365.8 | 12.2 | 2.10% | 0.67× |
| PlacePhotoFrame | 1041 | 348,459 | 334.7 | 11.2 | 1.91% | 0.61× |
| FruitCollection | 1050 | 340,701 | 324.5 | 10.8 | 1.86% | 0.60× |
| FruitSorting | 1032 | 330,023 | 319.8 | 10.7 | 1.81% | 0.58× |
| DisconnectEthernet | 1025 | 323,878 | 316.0 | 10.5 | 1.77% | 0.57× |
| OrganizeBookshelf | 1027 | 316,651 | 308.3 | 10.3 | 1.73% | 0.55× |
| StackBowls | 979 | 295,609 | 301.9 | 10.1 | 1.62% | 0.52× |
| HangCup | 1043 | 194,564 | 186.5 | 6.2 | 1.06% | 0.34× |
| **合计** | **33,276** | **18,282,246** | **549.4** | **18.3** | **100%** | — |

- 中位 487.5 帧（16.2s）；最短 HangCup 186.5 帧（6.2s）；最长 ToolboxStorage 1127.0 帧（37.6s）。
- 任务 episode 数 max/min 1.58×（ColorArrangement 1533 vs Unlock 970）⇒ 任务级 τ 可固定 0.5。
- 帧份额 max/min 6.16× ⇒ 均匀帧采样会把 ToolboxStorage 放大 2.10×、HangCup 压到 0.34×；必须长度分层。
- 180 秒对正常 episode 有 ~4.8× 余量；时间约束主要是推理延迟 vs chunk reactivity，不是超时。

### 1.4 接口事实

| 项 | 规格 | 风险/备注 |
|---|---|---|
| 观测 | 4 图像（cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist）+ 双臂关节 7+7 + EE 位姿 6+6 + 夹爪 1+1 + lower_body 15 + language | 只发送 `obs_delta_indices` 声明的 key；多余 key 不会被发送 |
| 图像 | 原生 480×640；`image_resize` 由评测端 cv2.resize | 训练分辨率需与 resize 一致；JPEG 压缩需在训练中模拟 |
| 动作 | `joint`（7+7+2+7 pivot）或 `ee`（6+6+2+7），互斥；`action_chunk_size` 固定 | Dex1 夹爪 5.5–0.0（open→close）；pivot 7 维语义需确认 |
| token | metadata 一次 + 每个 `meta.token` 每步校验 | 缺失/不匹配 → 握手或动作被拒 |
| 服务 | N 个连续端口 8765…；共享后端须并发 + per-port 状态隔离 | N 未公布；按 N=3 设计，预留 N=4 |
| 可信度 | 记录每步时延/波动/动作统计规律 | 时延抖动/异常动作可能影响成绩可信度 |

来源：[S6][S10]。

### 1.5 情报置信度与 WAF

| 信息 | 置信度 | 说明 |
|---|---|---|
| 榜单数值 | 高 | 2026-12-20 直读 leaderboard.html / 首页 [S1][S2] |
| 规则 | 高 | 中文手册经 r.jina.ai 只读代理抓取 [S7]；英文手册仅前两章 [S8] |
| 数据总量/长度 | 高 | 32 个 `meta/info.json` 直读，与 Kinetic Blocks 的 18,282,246 帧一致 [S11][S12] |
| 公开系统映射 | 中 | 模型名 + 公开论文/仓库；组委会未确认 |
| 逐任务 scoring steps | 低 | 任务介绍 wiki 是登录墙，只读到表格壳 [S22] |
| 逐任务成功矩阵 | 中低 | runs.html 只公开少量行；`leaderboard_data.json` 仍 HTTP 567 + 人机验证 [S23] |

## 2. 榜单头部拆解（做法、瓶颈、可偷/不可偷）

| 榜单 | 疑似公开系统（置信度） | 架构/动作头 | 数据/配方 | 做法强项 | 公开瓶颈 | 可偷 | 不可偷 |
|---|---|---|---|---|---|---|---|
| MolmoAct 29.7% | MolmoAct2（高）[S13] | Molmo2-ER VLM + flow matching 动作专家，per-layer KV 条件；MolmoThink 自适应深度 | 720h 双臂 YAM + DROID/SO100 过滤子集；OpenFAST tokenizer | 空间/具身推理 VLM；动作专家与 VLM 的 KV 桥接 | 一次规划 10–30 步、执行完才重推理；mid-batch 不能调整；换本体需额外训练 | VLM+flow 的桥接；空间 grounding | 开环大 batch |
| WALLOSS 28.5% | WALL-OSS-0.5（高）[S14] | 4B；QwenVL2.5-3B 主干 + 紧耦合 MoE；discrete + flow 双分支；梯度桥接预训练 | 20+ 本体、百万级轨迹/epoch、多模态语料 | 部署就绪；跨本体适应先验强；单模型多任务 | 4B 容量；MoE 路由在接触密集任务上可能不稳 | 梯度桥接；FAST+flow 双分支 | 大规模跨本体预训练（小团队不可复现） |
| DreamZero 27.9% | DreamZero（高）[S15] | 14B 自回归视频扩散 WAM；联合预测视频+动作；7Hz 闭环 | ~500h AgiBot G1 + DROID；跨本体视频迁移 | 物理动力学/新环境泛化；闭环 | 14B 推理成本；失败主要来自视频生成误差；7Hz 对接触密集任务偏慢 | 闭环思想；latent 前向一致性 | 从零训 14B 视频扩散 |
| spirit 25.9% | Spirit-v1.5（高）[S16] | Qwen3-VL + DiT 动作头 + policy API；默认 chunk 60 | RoboChallenge Table30 #1（2026-01）；微调代码 2026-04 | 大 chunk + 强 VLM；工程完整 | 60 步 = 2s 开环；人为干扰/动态场景风险 | 大 chunk 的效率；Qwen3-VL 主干 | 纯开环 60 步 |
| DM 23.5% | 未识别（低） | 待查 | 待查 | — | — | 观察 | 不解释 |
| PI 22.8% | π0.5（中高） | VLM + flow matching；异构数据共训 | 多本体、多任务广度 | 数据配方广度 | 非 G1 专用；跨本体先验未必贴 G1 Dex1 | 配方广度 | 无 G1 先验的通用预训练 |
| GigaBrain 22.6% | GigaBrain-0（高）[S17] | PaliGemma2 + DiT flow；RGB-D + Embodied CoT；世界模型生成数据 | Real2Real / view / human / sim2real 生成数据；0.7 版 37.3k 小时 | 世界模型数据增广；几何/CoT | 评测只给 RGB；RGB-D 分支可能落空；CoT 延迟 | 世界模型离线增广；五轴数据配方 | 推理期 RGB-D/CoT（接口不提供深度） |
| gr00t 20.5% | GR00T N1.5/1.6（高） | 双系统：慢 VLM + 快 DiT 动作头；跨本体预训练 | 大规模跨本体 | 快慢分离；跨本体 | 通用先验需 G1 微调；榜单垫底 | 快慢分离的延迟预算 | 只靠通用预训练 |

**头部共同瓶颈（推断）**：
1. **接触相位精度**：失败过程分仅 ~12%，失败多在早期抓取/接触；长尾任务（ToolboxStorage 37.6s、FoldTowel 25.8s）对接触稳定性要求高。
2. **开环 chunk 与动态干扰**：top 方案多为 10–60 步开环；2/10 评测含人为干扰，2/10 含未见物品，开环窗口越长越吃亏。
3. **泛化轴未被针对性训练**：五轴已知，但公开配方多讲“数据广度”，少讲“每轴 2 次的定向鲁棒性”。
4. **接口/延迟细节**：pivot、gripper 范围、ee IK、N 端口并发，任何一项错都可能直接零分或降可信度。

## 3. 差异化定位矩阵

### 3.1 红海 vs 白空间

```
高影响
  │  红海：新 14B WAM / 跨本体预训练 / 堆参数
  │        （top-3 已证明边际收益小，成本极高）
  │
  │  白空间：C17 可信栈 / C14 调试台 / C15 配比 / C0+C21 接口
  │        （成本低、可防御、直接打共享缺口）
  │
  └──────────────────────────── 成本 →
       低                      高
```

### 3.2 机制评分（DV = I×D×E/C；研究判断，非实测）

| 机制 | 打的是什么 | I | C | D | E | DV | 优先级 |
|---|---|---:|---:|---:|---:|---:|---|
| C0 接口契约 + PV-A | 零分风险 | 5 | 1 | 5 | 5 | 125 | P0 |
| C14 单任务调试台 | 迭代速度 | 5 | 1 | 5 | 5 | 125 | P0 |
| C21 服务/延迟工程 | 可信度/稳定性 | 4 | 1 | 5 | 5 | 100 | P0 |
| **C17 Chunk 可信栈** | 人为干扰/恢复 | 5 | 2 | 4 | 3 | **30** | **P0 主押注** |
| C15 MiX-32 v2 | 接触相位/长尾 | 4 | 2 | 3 | 3 | 18 | P0 |
| C19 基座 bake-off | 基座能力 | 4 | 2 | 2 | 4 | 16 | P0 |
| C16 相位感知双空间头 | 接触精度 | 4 | 3 | 3 | 3 | 12 | P1 |
| C20 五轴合成增广 | 泛化轴 | 4 | 3 | 3 | 3 | 12 | P1 |
| C18 MoLE 4 experts | 任务家族专精 | 3 | 2 | 2 | 2 | 6 | P2 条件 |
| C22 独立步骤分头 | 平局 tie-break | 1 | 2 | 1 | 5 | 2.5 | **剪除** |

### 3.3 定位结论

1. **不竞争基座规模**：top-3 架构迥异却只差 1.8pp；再训一个 14B WAM 的期望收益/成本比极低。
2. **先做“有资格上桌”的三件事**：C0 接口零错、C14 调试台、C21 延迟/并发；它们不直接涨点，但能防止零分和无效迭代。
3. **主押注 C17**：2/10 人为干扰 + 2/10 未见物品 + top 方案开环，是规则给定的结构性缺口；3–6pp 的宏平均增益即可换榜首。
4. **C15/C19 是底座**：没有好的数据配方和合适基座，可信层没有可选择的候选；但它们不是差异化本身。
5. **C18 条件启用**：只有基座 bake-off 显示欠拟合/任务干扰时才上，最多 4 个 expert，避免过拟合与“多模型”嫌疑。

## 4. TRUST-VLA v4 架构

### 4.1 总览

```
obs (4 cameras + proprio + language)
  │
  ├─→ [C0 协议适配 / 相机映射 / gripper-pivot 校准]
  │
  ├─→ [VLM 编码 ×1]  (WALL-OSS-0.5 / Spirit-v1.5 / UnifoLM-VLA-0 三选一)
  │        │
  │        ├─→ [C16 相位分类器] → phase token
  │        ├─→ [C1 多时域 flow 动作头] → joint 主头 + ee 辅助头
  │        └─→ [C18 MoLE 4 experts]（条件启用）
  │
  ├─→ [C17 候选生成 N=4]  (同一 VLM 编码，不同 flow 噪声/专家)
  │        │
  │        ├─→ 评分：ensemble 方差 + 前向一致性 + 相位合理性 + 平滑性
  │        └─→ 选 1 个 chunk 执行（T_a=16/24/32）
  │
  ├─→ [C17 边界监控]  f̂(prev latent, executed chunk) vs 新 obs
  │        ├─ 误差 < τ：正常
  │        └─ 误差 ≥ τ：恢复模式（C7 recovery token / 重定位 / 保守重接近）
  │
  └─→ [C21 服务]  N 端口共享后端 + per-port 状态隔离 + P99 时延监控
```

### 4.2 基座 bake-off

| 基座 | 许可 | 规模/架构 | G1 先验 | 优点 | 风险 | 结论 |
|---|---|---|---|---|---|---|
| WALL-OSS-0.5 [S14] | Apache 2.0 | 4B；QwenVL2.5-3B + 紧耦合 MoE；flow + FAST | 20+ 本体，含人形 | 部署就绪；微调成本低；许可友好 | 4B 容量；MoE 路由 | **首选** |
| Spirit-v1.5 [S16] | MIT | Qwen3-VL + DiT；chunk 60 | RoboChallenge Table30 #1 | 强 VLM；大 chunk；工程完整 | 60 步开环；需改 chunk | **次选** |
| UnifoLM-VLA-0 [S18][S19] | CC BY-NC-SA 4.0 | Qwen2.5-VL-7B + DiT flow；chunk 16/25；340h G1 | 最强 G1 先验 | 本体/数据同源；12 类 G1 任务 | 7B 推理成本；非商用许可；数据管线 LeRobot v2.1→HDF5→RLDS | **G1 先验对照** |
| MolmoAct2 [S13] | 开放权重 | Molmo2-ER + flow 专家 | 非人形；需适配 | 空间推理强 | 换本体需额外训练；开环 batch | 不作为主基座 |

**选择协议**：
1. 离线：6 个 pilot 任务（HangCup、PlugInEthernet、FoldTowel、ToolboxStorage、OrganizePencilCase、StackBowls）LoRA 微调，比较 held-out action error（L1 + gripper BCE + pivot L1）。
2. 真机：离线前 2 名各跑 6 个单任务调试（每任务 10 次），比较成功率、步骤分、P99 时延。
3. 选择规则：成功率优先；若差距 <1pp，选推理更快的（C17 需要 N=4 候选，延迟敏感）。

### 4.3 相位感知双空间动作头（C16）

**相位定义（自动标注）**：

| 相位 | 启发式条件（带迟滞） | 训练权重 |
|---|---|---|
| approach | gripper > 4.0；EE 速度 > v_a；距目标减小 | 1.0 |
| grasp | gripper 闭合（Δg < 0）；EE 速度 < v_g | 2.5 |
| transport | gripper < 1.0；EE 速度 > v_t | 0.7 |
| place | gripper 打开（Δg > 0）；EE 接近目标 | 2.5 |
| retract | gripper > 4.0；EE 远离目标 | 0.5 |

- 相位标签由夹爪事件 + EE 轨迹自动生成；在 6 个 pilot 任务上人工抽检 100 帧/任务，目标标注一致率 ≥90%。
- 相位 token：学习到的 embedding，训练时用启发式标签（teacher forcing），推理时用辅助分类器（VLM 特征 + proprio）预测；分类器与动作头联合训练，loss 权重 0.1。
- 双空间：joint 主头（23D：7+7+2+7）与 ee 辅助头（21D：6+6+2+7）共享 VLM 条件；loss = L_joint + 0.3·L_ee；推理默认 joint，调试通道比较 ee。
- 接触相位加权：flow matching loss 按相位权重加权；grasp/place 2.5×，approach 1.0×，transport/retract 0.5–0.7×。

### 4.4 Chunk 可信栈（C17，主押注）

**候选生成**：
- 一次 VLM 编码；N=4 个候选由不同 flow 噪声种子（和/或不同 MoLE expert）生成；动作头批量前向，VLM 不重复编码。
- 仍是单模型：共享主干 + 多噪声/多专家头；不是 4 个独立模型。

**评分**（S(c) = w1·progress − w2·ensemble_var − w3·phase_bad − w4·jerk）：

| 信号 | 计算 | 作用 | 成本 |
|---|---|---|---|
| progress critic | 小头预测 chunk 执行后的任务进度（0–1），用演示的时间进度做弱标签 | 选“更接近完成”的 chunk | 小 |
| ensemble 方差 | K=2–4 个动作头/噪声种子的 chunk 两两方差 | 惩罚不确定 | 中（动作头小） |
| 前向一致性 | 小 latent 前向模型预测 chunk 前缀后的 latent，与候选的“预期终态”一致性 | 惩罚物理不合理 | 小 |
| 相位合理性 | 相位分类器预测的相位转移是否合法（如 grasp→place 不允许跳过 transport） | 惩罚阶段错乱 | 小 |
| 平滑性 | 关节 jerk、夹爪跳变、超限惩罚 | 过滤异常值 | 极小 |

**边界监控与恢复**：
- 执行 chunk 后，用前向模型 f̂ 比较预测的下一 latent/EE 与实际观测；误差 ≥ τ（按验证集 95 分位标定）→ 恢复模式。
- 恢复模式：在语言/条件里加 recovery token（C7 合成恢复对训练）；重新编码腕部相机；用保守重接近轨迹（低速、开爪、回到目标上方）作为 chunk 前缀；后续 chunk 重新规划。
- 干扰检测：误差尖峰 + 人手/物体位移检测；人为干扰时优先重定位，不盲目继续原轨迹。

**为什么这是差异化**：top 方案的开环窗口 10–60 步；C17 在**不改变主推理路径**的前提下，把“一次做对”变成“边界可检测、失败可恢复”。成本是少量动作头/小模型计算，不是重训基座。

### 4.5 MiX-32 v2 数据配方（C15）

| 层级 | 规则 | 默认参数 | 依据 |
|---|---|---|---|
| 任务 | q_i ∝ n_i^τ + ε-floor | τ=0.5，ε=0.05 | episode 数 max/min 1.58×，任务级是伪问题 |
| Episode | 长度分层：P(e) ∝ 1/√T_e，或每任务帧数上限 F_cap | F_cap=600 帧或分位裁剪 | 帧份额 max/min 6.16× |
| 帧 | 运动权重 m_t = α + (1−α)·rank_ep(u_t) | α=0.5 | 压制静止/接近段，提升接触段 |
| 相位 | b_φ ∈ {0.5,0.7,1.0,2.5,2.5} | grasp/place 2.5× | 接触相位稀少 |
| 来源 | 官方 + 恢复对 + 合成增广 | r_rec 0→0.08；r_aug 0→0.20 | 先主任务，后恢复/增广；守门回退 |
| 语言 | 模板复述 + 5% dropout | 20% paraphrase | 评测语言固定但需鲁棒 |
| 相机 | 4 路；10% 随机丢腕部 | — | 防单相机过拟合 |
| 验证 | 每任务 2%、≥5 ep、相位分层 | 永不参训 | 防泄漏 |

**守门 G**：若 held-out 主任务宏误差退化 Δ_main > δ 且恢复集误差改善 Δ_rec < δ′，则 r_rec/r_aug 减半；连续两次触发 → 归零。δ=0.5pp 宏误差，δ′ 按验证集标定。

### 4.6 MoLE（C18，条件启用）

- 4 个 LoRA expert（不是 32 个）：按语言 embedding + 相位路由；共享 VLM 主干；每个 expert 只复制动作头/少量 FFN。
- 负载均衡 loss + 语言 dropout + 视觉增广；防止“按任务 ID 硬路由”。
- 启用条件：基座 bake-off 显示 8 个任务上共享头明显欠拟合（训练误差低、held-out 高），或任务间梯度冲突（多任务训练后期某类任务退化）。
- 风险：过拟合任务 ID、违反“单模型”精神（需邮件确认 MoLE 合规）。若规则不允许，回退共享头 + 相位 token。

### 4.7 服务与接口工程（C0/C21）

- **N 端口共享后端**：N 个轻量 WebSocket 端点（8765…）→ 共享推理后端；per-port 独立 history/reset 状态；请求队列 + 动态 batch；避免一个端口阻塞其他端口。
- **延迟**：预热；固定 batch/分辨率；避免 GC；P50/P99 记录；目标 P99 < 1.5× P50；若 N=3 并发导致 P99 超预算，回退“每端口独立进程/模型副本”（4B 模型 3 副本在 80GB GPU 可行；7B 需评估）。
- **动作合法性**：dtype float32、shape (T_a, dim)、无 NaN/Inf；按数据集 q01–q99 裁剪；gripper 5.5–0.0 映射；pivot 用数据集统计均值初始化，调试通道验证零值是否安全。
- **契约测试（PV-A）**：复刻 README §1–§6；chaos 套件：缺失 key、损坏图像、全黑帧、并发端口、交错 reset、10k 随机 episode；通过线：零 ACTION REJECTED、零 NaN、零串扰。
- **单任务调试（C14）**：每个 pilot 任务预约 10 次；记录成功率、步骤分、逐次视频（若可得）；用于 A/B 与失败模式分解。

## 5. 关键推导

### 5.1 步骤分是成功率的仿射影子

设成功率 s（0–1），失败 episode 的平均过程分 p（0–100），则 step ≈ 100s + (1−s)p。由 16 个公开点反推：

| 模型 | s | step | p=(step−100s)/(1−s) |
|---|---:|---:|---:|
| MolmoAct | 29.7 | 39.0 | 13.2 |
| WALLOSS | 28.5 | 38.9 | 14.5 |
| DreamZero | 27.9 | 37.9 | 13.9 |
| Spirit | 25.9 | 34.4 | 11.5 |
| DM | 23.5 | 31.7 | 10.7 |
| PI | 22.8 | 30.6 | 10.1 |
| GigaBrain | 22.6 | 29.5 | 8.9 |
| GR00T | 20.5 | 28.1 | 9.6 |

结论：p ∈ [8.9,14.5]，均值 11.6；step/success 稳定 1.31–1.37。**排名由成功率决定；独立步骤分头的边际收益极低**。进度信号保留为 C17 的候选评分，不做独立目标。

### 5.2 数据长度分布与配比

- 总帧 18,282,246；宏平均每任务 3.125% 帧份额。均匀帧采样下，ToolboxStorage 6.56%（2.10×），HangCup 1.06%（0.34×）。
- 若按 episode 均匀采样，每任务约 1/32 的 episode，但长 episode 每条约 6× 短 episode 的帧数；梯度仍偏向长任务。
- 长度分层 P(e) ∝ 1/√T_e 可把有效帧份额从 6.16× 压到约 2.5×；再加 F_cap=600 帧，可压到约 1.8×。精确值需在索引构建后实测。
- 任务级 q_i 仍用 τ=0.5 + ε=0.05；episode 数 max/min 1.58×，质量比至多 1.26×，不值得扫参。

### 5.3 180 秒、chunk 长度与推理延迟

设推理延迟 L（秒/次），chunk 长度 T_a（30fps），则每 chunk 墙钟 = T_a/30 + L；机器人时间占比 = (T_a/30)/(T_a/30+L)。

| T_a | 动作时长 | L=0.3s 占比 | L=1.0s 占比 | 备注 |
|---:|---:|---:|---:|---|
| 8 | 0.27s | 47% | 21% | 最灵敏，调用最密 |
| 16 | 0.53s | 64% | 35% | **推荐折中** |
| 24 | 0.80s | 73% | 44% | 长任务友好 |
| 32 | 1.07s | 78% | 52% | 开环窗口 1s |
| 60 | 2.00s | 87% | 67% | Spirit 默认；人为干扰风险高 |

- 最长平均 episode 37.6s；即使 L=1.0s、T_a=16（35% 占比），机器人时间约 107s < 180s ⇒ **超时不是主要约束**。
- 真正的约束是**人为干扰下的 reactivity**：T_a=16 的 0.53s 开环窗口比 T_a=60 的 2s 窗口更容易在干扰后恢复；配合 C17 边界监控，推荐 T_a=16（若基座在 24/32 上明显更稳，再用 24）。
- metadata 的 chunk size 固定；无法逐调用改。若需要“短反应”，用固定 T_a 但把 chunk 前缀设计为恢复/保守轨迹，尾段为安全保持。

### 5.4 候选选择增益（高斯 copula 近似）

设候选 chunk 的潜在成功 S_i ~ N(μ,1)，μ=Φ⁻¹(p)；verifier 分数 V_i ~ N(0,1)，corr(S_i,V_i)=ρ；选 V 最大的候选。则 P(selected success) = Φ((μ+ρ·E[max V])/√(1−ρ²))。N=4 时 E[max V]≈1.05。

| p（单候选） | ρ=0.2 | ρ=0.3 | ρ=0.5 | ρ=0.7 |
|---:|---:|---:|---:|---:|
| 0.20 | 0.243 | 0.276 | 0.344 | 0.432 |
| 0.25 | 0.299 | 0.335 | 0.407 | 0.499 |
| 0.30 | 0.354 | 0.392 | 0.466 | 0.559 |

- 例：p=0.25、ρ=0.5 ⇒ 40.7%（+15.7pp）；ρ=0.3 ⇒ 33.5%（+8.5pp）。
- **重要 caveat**：候选来自同一策略/同一观测，彼此相关，有效 N < 4；verifier 也可能有偏。上表是“若 verifier 校准良好”的上界式动机，不是承诺。必须在单任务调试上测 ρ 与真实增益；若 ρ<0.2 或增益 <2pp，回退 N=1。
- 这也是 C17 的核心可证伪实验：同一基座、同一 T_a，N=1 vs N=4，3 个 pilot 任务 × 10 次。

### 5.5 算力与数据预算（粗估，非实测）

- 数据：18.28M 帧 × 4 相机 = 73.1M 图像；640×480 原始 RGB ≈ 67TB，压缩后 ~811GB；AV1 解码是瓶颈。
- 训练采样：按 stride=8 取 chunk 起点 ⇒ 2.29M 样本/epoch；每样本 2–4 帧图像；224×224 输入。4B 模型 LoRA，8×A100 80GB，batch 32，约 1–2s/step ⇒ 1 epoch 约 20–40h；3 epoch 约 60–120 GPU-hours（数量级估计）。7B 约 2×。
- 推理：4B 模型 + 4 候选动作头，单次 get_action 目标 <0.5s；7B 目标 <1.0s。N=3 端口共享后端需并发；若 P99 超标，减 N 或换 4B。
- 评测：32 任务 × 10 次 × 180s 最坏 = 16h 机器人时间/全量；N=3 并行约 5.3h。单任务调试 10 次 × 180s = 30min 最坏；N=3 约 10min。调试通道便宜，适合多轮 A/B。

### 5.6 榜单压缩与共享缺口

- top-8 成功率 std 3.09pp；top-3 spread 1.8pp；top-8 spread 9.2pp。
- top-3 架构：VLM+flow、MoE VLA、视频 WAM；路线完全不同但分数接近 ⇒ 共享缺口 > 路线差异。
- 结论：**3–5pp 的可靠性增益足以改变排名**；不需要在基座规模上赢。

## 6. 伪代码

### 6.1 训练循环（MiX-32 v2 + 相位 + 双空间）

```python
# 离线索引：一次，CPU
for task i in 1..32:
    for episode e in D_i:
        for frame t:
            u_t = ||Δp_t||/σ_p + ||ΔR_t||/σ_r + |Δg_t|/σ_g
            m_t = α + (1-α) * rank_ep(u_t)
            φ_t = phase_label(gripper_t, ee_vel_t)   # approach/grasp/transport/place/retract
            w_t = m_t * b_φ(φ_t)
    build alias sampler: (i,e,t) ~ q_i * length_stratified(e) * w_t/Z_i

# 训练
for step:
    if warmup_done and rand() < r_rec:
        batch = sample_recovery_pairs()          # C7
        cond = add_recovery_token(cond)
    else:
        (i,e,t) = alias_sample()
        batch = stack_obs(t, history=[-4,-2,0])
        batch = augment(batch)                   # 五轴增广 + 相机 dropout
    z = vlm.encode(batch.images, batch.language, batch.proprio)   # 一次
    phase = phase_classifier(z, batch.proprio)
    a_joint = flow_head_joint(z, phase, noise)                   # 主头
    a_ee    = flow_head_ee(z, phase, noise)                      # 辅助头
    loss = Σ_h λ_h * FM(a_joint, a_joint_gt, h)
         + 0.3 * Σ_h λ_h * FM(a_ee, a_ee_gt, h)
         + 0.1 * CE(phase, φ_gt)
         + gripper_loss + pivot_loss
    update(LoRA + heads)
    if eval_due:
        gate(r_rec, r_aug)                       # 守门 G
```

### 6.2 相位标注（启发式，带迟滞）

```python
def phase_label(g, dg, ee_vel, dist_to_goal):
    if g > 4.0 and ee_vel > v_a and d(dist_to_goal) < 0:
        return APPROACH
    if dg < 0 and ee_vel < v_g:
        return GRASP
    if g < 1.0 and ee_vel > v_t:
        return TRANSPORT
    if dg > 0 and dist_to_goal < d_place:
        return PLACE
    if g > 4.0 and ee_vel > v_r and d(dist_to_goal) > 0:
        return RETRACT
    return previous_phase()   # 迟滞，避免抖动
```

### 6.3 可信栈推理

```python
def get_action(obs):
    z = vlm.encode(obs)                              # 一次
    phase = phase_classifier(z, obs.proprio)
    candidates = [flow_head(z, phase, noise_k) for k in range(N)]   # N=4
    scores = []
    for c in candidates:
        s_progress = progress_critic(z, c)
        s_var      = -ensemble_var(candidates)
        s_phase    = -phase_violation(phase, c)
        s_smooth   = -jerk(c) - limit_penalty(c)
        scores.append(w1*s_progress + w2*s_var + w3*s_phase + w4*s_smooth)
    best = candidates[argmax(scores)]
    # 可选：把 chunk 尾段替换为安全保持/保守轨迹
    return format_action(best, token)
```

### 6.4 边界监控与恢复

```python
def after_chunk(prev_z, executed_chunk, new_obs):
    z_hat = forward_model(prev_z, executed_chunk)
    err = latent_error(z_hat, encode(new_obs))
    if err > tau:
        mode = "recovery"
        cond = add_recovery_token(cond)
        reencode_wrist(new_obs)
        return conservative_reapproach(new_obs)
    return "normal"
```

### 6.5 服务端（N 端口共享后端）

```python
# 每个端口一个轻量端点；共享推理后端
class PortState:
    history = []
    episode_id = None
    def reset(self): history.clear(); episode_id = None

shared_backend = ModelBackend()   # 单模型，多端口请求队列
for port in range(8765, 8765+N):
    serve(port, lambda obs: shared_backend.infer(obs, state[port]))
# 约束：per-port 状态隔离；并发请求动态 batch；P99 监控；token 双校验
```

### 6.6 单任务调试 A/B

```python
for task in pilot_tasks:
    for config in [baseline, candidate]:
        schedule_debug(task, config, runs=10)   # 不计分，10 次同分布
    compare(success, step, p99_latency, failure_modes)
# 只有 candidate 在 ≥2 个任务上显著为正，才进入全量计分提交
```

## 7. 实验计划

| ID | 假设 | 设计 | 指标 | 通过线 | 成本 | 门 |
|---|---|---|---|---|---|---|
| E0 | 接口/规则未知项可被证伪 | 邮件 A1/A2/A5/A6/A8 + PV-A chaos + 10k 随机 episode | 零 ACTION REJECTED；邮件答复 | 零拒绝/零串扰；关键项有答复 | CPU 1–2 天 | 任何提交前 |
| E1 | 基座 bake-off 能选出最优基座 | 3 基座 × 6 pilot 任务 LoRA；离线 held-out + 前 2 名单任务调试 | action error；成功率；P99 | 离线前 2 名差距 <1pp 时选快者 | 3–6 GPU 天 + 12 debug runs | E0 |
| E2 | MiX-32 v2 优于均匀采样 | 4 配置（uniform / +length / +phase / +aug+rec） × 6 任务 | held-out 宏误差；debug 成功率 | 相对误差 −5%；debug +2pp | 4–8 GPU 天 | E0 |
| E3 | N=4 候选选择有增益 | 同基座/同 T_a：N=1 vs N=4；3 任务 × 10 次 | 成功率；ρ；P99 | +2pp 且 P99 <1.5× N=1 | 6 debug runs | E1/E2 |
| E4 | 边界监控/干扰恢复有效 | 2 个含人为干扰的任务；开/关恢复 | 干扰 run 成功率；clean 退化 | 干扰失败 −20% 相对；clean 不降 | 4 debug runs | E3 |
| E5 | 相位/双空间头有效 | 3 个接触密集任务；开/关 | 成功率；接触相位误差 | +2pp；无其他任务退化 | 6 debug runs | E1 |
| E6 | MoLE 条件有效 | 8 任务；共享头 vs 4 experts | 平均成功率；遗忘 | +2pp 且无任务退化 | 16 debug runs | E5；仅条件启用 |
| E7 | TRUST 全量优于 baseline | 32 任务计分提交；baseline vs TRUST | 总平均成功率/步骤分 | +2pp；排名目标 top-3 | 2 次全量评测 | E2–E4 |
| E8 | 最终提交稳定 | 最终配置 + 风险复核 | 排名；可信度 | top-5 保底，top-3 目标 | 1–2 次全量 | E7 |

**顺序纪律**：E0（零分风险）→ E1/E2（基座/配方）→ E3/E4（可信栈）→ E5/E6（头/专家）→ E7/E8（全量）。任何机制在 E3/E4 无正增益，立即回退 N=1/共享头。

## 8. 资源与时间表

| 周 | 任务 | 产出 |
|---|---|---|
| W1 | 邮件 + PV-A 契约测试 + 32 数据集下载/索引 + 长度/相位统计 | E0 通过；MiX-32 v2 索引 |
| W2 | 基座 bake-off 离线（3 基座 × 6 任务）+ 数据管线 | E1 前 2 名 |
| W3 | 单任务调试（6 任务 × 2 基座）+ MiX-32 v2 消融 | E1/E2 结论 |
| W4 | C17 可信栈实现 + N=1 vs N=4 调试 A/B | E3 |
| W5 | 边界监控/干扰恢复 + 相位/双空间头 | E4/E5 |
| W6 | 全量训练 + E7 计分提交 + 风险复核 | E7/E8；最终提交 |

- GPU：8×A100 80GB（或等效）优先；至少 4×A100 可跑 4B LoRA。
- 数据：811GB；预留 2TB 磁盘用于解码缓存。
- 评测排期：W3 起每周 1–2 个调试窗口；W6 至少 1 个全量窗口。

## 9. 风险登记

| 风险 | 概率/影响 | 缓解 | 回退 |
|---|---|---|---|
| 规则不允许外部数据/模型 | 中/高 | 邮件确认；先只用官方数据 + 开源基座 | 纯官方数据 + 自训小模型 |
| MoLE/多动作头被认定“多模型” | 中/高 | 邮件确认；保持共享主干、单 checkpoint | 共享头 + 相位 token |
| gripper 范围/pivot/ee IK 语义错 | 中/高 | 邮件 + PV-A + 单任务调试 | 安全默认 + 数据集统计 |
| verifier 与真实成功相关性低 | 中高/高 | E3 测 ρ；只信差分排序 | N=1 回退 |
| 候选 N=4 延迟超预算 | 中/中 | 4B 基座；动作头批量；P99 监控 | N=2 或 N=1 |
| 合成增广不真实 | 中/中 | 保守增广；E2 守门；调试验证 | r_aug=0 |
| 长尾任务主导训练 | 高/中 | 长度分层 + F_cap；E2 消融 | 均匀 episode 采样 |
| 基座许可（UnifoLM 非商用） | 中/中 | 优先 Apache/MIT；法务确认 | WALL-OSS-0.5 / Spirit-v1.5 |
| 评测排期不足 | 中/高 | 离线筛选；调试通道优先 pilot | 只做 1 次全量 |
| 榜单/规则变化 | 低/中 | 每次提交前复核官网 | 以最新规则为准 |

## 10. 创新点清单（持续迭代）

### 10.1 继承项 C0–C13（压缩表）

> C10/C12 的上一轮定义未在当前状态文件中保留，本轮挂起、不纳入决策；下一轮从历史产物恢复。C11 未出现在当前状态，视为已剪除/不存在。

| ID | 名称 | 状态 | 动机/与现有方案差异 | 所需资源 | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|
| C0 | 接口契约/协议适配 | P0 继承 | 防 pivot/token/相机映射错误导致零分；与“直接套 example”不同，做完整契约测试 | CPU；README | 复刻 §1–§6；PV-A chaos；gripper/pivot 校准 | 规则语义未写死 |
| C1 | 多时域 chunk 动作头 | P0 继承 | 一次编码多 horizon，提升 chunk 内一致性；与单 horizon 基线不同 | GPU | 训练 H={4,8,16} 多视图；λ_h 加权 | 远端槽位误差 |
| C2 | 批处理/延迟 | P0 继承 | 固定 batch/分辨率，降 P99；与动态 batch 不同 | GPU/服务 | 压测；N 端口并发 | 并发下 P99 抖动 |
| C3 | Verifier | P0 继承（被 C17 扩展） | 候选 chunk 打分；与“只输出一个 chunk”不同 | GPU/小模型 | 训练/校准；E3 | 相关性低 |
| C4 | 边界监控 | P0 继承（被 C17 扩展） | 执行后比对预测/实际，触发恢复 | 小模型 | 前向模型；阈值标定 | 误报/漏报 |
| C5 | 动作空间 joint/ee | P1 继承（被 C16 扩展） | 两空间可选；与单空间不同 | 数据/接口 | 双头训练；调试比较 | ee IK 语义 |
| C6 | 检索/最近邻 | P2 继承 | 用演示检索做先验/基线 | CPU/GPU | 特征索引；E4 | 分布外失效 |
| C7 | 恢复对 | P1 继承（C15/C17 使用） | 合成“扰动→恢复”数据；官方数据无失败样本 | CPU/GPU | 状态匹配；可行性过滤；r_rec 守门 | 合成不真实 |
| C8 | 进度提示 | **P2 降级** | 原用于步骤分；现仅作 C17 弱评分 | 小头 | 时间进度弱标签 | 步骤分是影子，收益低 |
| C9 | 外部数据/模型 | **条件** | 规则未明示；可能提升泛化 | 数据/合规 | 邮件确认后再投入 | 合规/公平性 |
| C13 | MiX-32 数据配比 | P0 继承（升级为 C15） | 任务/帧/相位/来源四级采样 | CPU/GPU | 索引；采样器；守门 | 相位标注噪声 |

### 10.2 新增项 C14–C21（完整字段）

#### C14 · 单任务调试实验台（P0）

- **动机**：官方提供不计分的单任务通道，每任务 10 次、与计分同分布；这是唯一能低成本做机制 A/B 的通道。多数队伍可能只把它当“冒烟测试”，我们把它当主实验台。
- **与现有方案差异**：不是“训练完直接全量提交”，而是“每个机制先在 2–3 个 pilot 任务上做 10 次 A/B，显著为正才全量”。把评测排期当成实验资源管理。
- **技术可行性**：高；只需账号、排期、统一的评测记录脚本；无需额外模型。
- **所需资源**：接口（账号/排期）；数据（pilot 任务）；算力（推理服务）；人力（记录/分析）。
- **落地步骤**：① 选 6 个 pilot 任务（覆盖短/长、单/双手、刚体/变形体、插接/堆叠）；② 写 `schedule_debug(task, config, runs=10)` 与结果表；③ 每个机制先离线筛选，再上调试；④ 记录逐次成功/失败/视频（若可得）；⑤ 只有 ≥2 个任务显著为正才进入全量。
- **风险**：排期紧张；调试与计分环境可能有细微差异；10 次样本的统计功效有限（成功率 ±10pp 的置信区间较宽）。缓解：优先看效应量大的机制；多任务重复。

#### C15 · MiX-32 v2 数据配比（P0）

- **动机**：数据总量固定、任务 episode 数近似均匀，但帧份额 max/min 6.16×；接触相位稀少。配比是“不换基座也能涨点”的最高 ROI 杠杆。
- **与现有方案差异**：上一轮 C13 以任务/帧/相位/来源为主；v2 增加**长度分层**与**五轴增广**，并把相位 boost 与 C16 的相位标签对齐。与“均匀帧采样/均匀任务采样”不同。
- **技术可行性**：高；纯 CPU 索引 + 训练采样器；无需新数据。
- **所需资源**：数据（32 任务 meta/视频）；算力（索引 CPU、训练 GPU）；接口（无）。
- **落地步骤**：① 审计 32 个 `meta/info.json`（已完成）；② 构建 (i,e,t,w) 索引与 alias 采样器；③ 长度分层 P(e)∝1/√T_e + F_cap；④ 相位标注与 b_φ；⑤ 五轴增广与恢复对；⑥ 守门 G；⑦ E2 消融。
- **风险**：相位标注噪声；长度分层可能损害长任务；增广不真实。缓解：6 任务人工抽检；守门回退；保守增广。

#### C16 · 相位感知双空间动作头（P1）

- **动机**：失败过程分仅 ~12%，失败多在早期抓取/接触；把容量集中到 grasp/place 相位，并用 ee 辅助头提供几何正则。
- **与现有方案差异**：top 方案多为单一 flow 头 + 单一动作空间；C16 加 phase token、joint 主头 + ee 辅助头、相位加权 loss。不是新基座，是动作头层的轻量改造。
- **技术可行性**：中高；相位标签可自动生成；双头共享 VLM 条件；训练成本增加约 20–30%。
- **所需资源**：数据（夹爪/EE 轨迹）；算力（GPU）；接口（joint/ee 两套动作字段已存在）。
- **落地步骤**：① 相位标注 + 抽检；② 相位分类器；③ joint/ee 双头；④ 相位加权 flow loss；⑤ E5 消融（3 个接触密集任务）。
- **风险**：相位标签错→错误条件；双头可能互相干扰；ee 辅助头在 IK 语义不明时无意义。缓解：只在 joint 主头上启用相位；ee 头仅作正则；E5 严格对照。

#### C17 · Chunk 可信栈（P0 主押注）

- **动机**：top 方案开环大 chunk；2/10 人为干扰、2/10 未见物品；失败后无恢复。可信栈把“一次做对”变成“边界可检测、失败可恢复”。
- **与现有方案差异**：C3/C4 是单点 verifier/监控；C17 是完整栈：N=4 候选 + 多信号评分 + 边界监控 + 干扰恢复 + 保守前缀。与 MolmoAct2/Spirit 的 open-loop batch 直接对立。
- **技术可行性**：中高；候选生成复用同一 VLM 编码；动作头批量；前向模型/进度 critic 是小头；延迟可控。
- **所需资源**：数据（官方演示 + C7 恢复对）；算力（GPU 推理；N=4 动作头）；接口（chunk size 固定；恢复模式需设计前缀）。
- **落地步骤**：① 实现 N=4 候选生成；② 训练 progress critic / forward model / phase classifier；③ 校准评分权重与 τ；④ E3 N=1 vs N=4（3 任务）；⑤ E4 干扰恢复（2 任务）；⑥ 若正，进入全量。
- **风险**：verifier 相关性低（回退 N=1）；N=4 延迟超预算（减 N/换 4B）；恢复模式本身可能引入新失败（保守前缀 + 守门）；候选相关导致有效 N 小（实测 ρ）。

#### C18 · MoLE 4 experts（P2 条件）

- **动机**：32 任务共享一个头可能欠拟合/任务间干扰；4 个 expert 提供容量而不违反“单模型”。
- **与现有方案差异**：不是 32 个任务专用模型；是共享 VLM + 4 个 LoRA/动作头 expert，语言+相位路由。与 WALL-OSS 的 MoE 思路同源，但规模小、针对 UniBot 任务家族。
- **技术可行性**：中；需路由/负载均衡；训练成本增加；规则合规需确认。
- **所需资源**：数据（32 任务）；算力（GPU）；接口（单 checkpoint 服务）。
- **落地步骤**：① 基座 bake-off 判断是否欠拟合；② 4 expert 路由；③ 负载均衡 + 语言 dropout；④ E6 8 任务对照；⑤ 无正增益则剪除。
- **风险**：过拟合任务 ID；被认定“多模型”；路由不稳定。缓解：最多 4 expert；共享主干；邮件确认；E6 严格对照。

#### C19 · 基座 bake-off（P0）

- **动机**：top-3 架构迥异但只差 1.8pp；选对基座比改架构更划算。小团队不应从零训基座。
- **与现有方案差异**：不是“押一个基座”，而是“6 任务离线 + 调试通道”的数据化选择；把许可、延迟、G1 先验一起纳入。
- **技术可行性**：高；三个基座均公开；LoRA 微调成熟。
- **所需资源**：数据（32 任务）；算力（3–6 GPU 天）；接口（LeRobot v3 转换）。
- **落地步骤**：① 数据管线；② 6 任务 LoRA；③ held-out action error；④ 前 2 名单任务调试；⑤ 选型。
- **风险**：基座许可；数据格式转换；调试排期。缓解：优先 Apache/MIT；先小规模验证管线；离线筛选。

#### C20 · 五轴合成增广（P1）

- **动机**：五类泛化已知且各 2/10；官方数据不可能覆盖所有背景/干扰物/未见物；合成增广是低成本定向鲁棒性。
- **与现有方案差异**：GigaBrain 用世界模型生成数据；我们用**官方数据 + 轻量图像增广**（背景替换、干扰物 copy-paste、未见物替换、位置平移、人手遮挡），不依赖外部生成模型。
- **技术可行性**：中；背景替换/遮挡容易；未见物替换需要分割/掩码；人手遮挡可用简单贴图。
- **所需资源**：数据（官方帧）；算力（CPU/GPU 增广）；接口（无）。
- **落地步骤**：① 五轴增广器；② 保守比例（r_aug 0→0.2）；③ E2 守门；④ 调试验证。
- **风险**：增广不真实→负迁移；分割/掩码误差。缓解：保守增广；只在主任务不退化时入场；E2 消融。

#### C21 · 接口/延迟工程（P0）

- **动机**：§6 明确记录时延/波动/动作统计；N 端口并发；任何接口错误可能零分或降可信度。
- **与现有方案差异**：不是“能跑就行”，而是把服务当一等公民：per-port 状态隔离、共享后端、P99 监控、token 双校验、gripper/pivot 校准、chaos 测试。
- **技术可行性**：高；工程问题。
- **所需资源**：接口（N 端口）；算力（GPU/CPU）；人力（工程）。
- **落地步骤**：① 复刻 README 服务；② PV-A chaos；③ N 端口并发压测；④ 延迟画像；⑤ 上线前 checklist。
- **风险**：N 未公布；共享后端并发；GPU 显存不足。缓解：按 N=3/4 设计；per-port 进程回退；4B 基座。

### 10.3 剪除/降级项

| 项 | 处理 | 理由 |
|---|---|---|
| C22 独立步骤分头 | **剪除** | step≈1.34×success；失败过程分 ~12%；排名先比成功率 |
| 32 个任务专用模型 | 剪除 | 规则禁止混合多个模型 |
| 从零训 14B 视频 WAM | 剪除 | 算力/数据/时间不现实；视频误差是 DreamZero 的瓶颈 |
| 跨本体大规模预训练 | 剪除 | UniBot 是 G1 专用；边际收益低于 G1 微调 |
| 推理期跨 chunk temporal ensembling | 剪除 | 同步协议下每个被执行步只来自一个 chunk |
| 软自适应 chunk size | 剪除 | metadata 固定；只能前缀执行近似 |
| C8 进度提示 | 降级 P2 | 只作 C17 弱评分 |
| C9 外部数据/模型 | 条件 | 规则未明示；邮件确认后再投入 |

## 11. 来源清单（检索日期 2026-12-20）

| 编号 | 来源 | 用途/备注 |
|---|---|---|
| S1 | https://unibot.unitree.com/leaderboard.html | 官方榜单（8 模型成功率/步骤分） |
| S2 | https://unibot.unitree.com/ | 首页榜单摘要/赛事愿景 |
| S3 | https://unibot.unitree.com/challenges.html | 32 任务/32,000 episodes/169h；规则入口 |
| S4 | https://unibot.unitree.com/runs.html | 逐任务运行记录（少量行） |
| S5 | https://unibot.unitree.com/profile.html | 计分多任务 vs 不计分单任务调试 |
| S6 | https://github.com/unitreerobotics/unibot_submission | 策略接口/观测/动作/token/N 端口/§6 可信度 |
| S7 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（经 https://r.jina.ai/） | 中文参赛手册：单模型/10 次/5 轴/180s/排名/调试通道 |
| S8 | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh（经 https://r.jina.ai/） | 英文参赛手册（前两章） |
| S9 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 个数据集合集 |
| S10 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 数据卡：4 相机/30fps/LeRobot v3/Dex1 5.5–0.0 |
| S11 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<Task>/resolve/main/meta/info.json（32 个） | 本轮直读：33,276 episodes/18,282,246 帧/长度分布 |
| S12 | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge | 二次核验：169h/18,282,246 帧/811GB |
| S13 | https://allenai.org/blog/molmoact2；https://arxiv.org/abs/2605.02881 | MolmoAct2 架构/10–30 步开环/720h 双臂 |
| S14 | https://github.com/x-square-robot/wall-x；https://huggingface.co/x-square-robot/wall-oss-0.5 | WALL-OSS-0.5：4B/20+ 本体/梯度桥接 |
| S15 | https://arxiv.org/abs/2602.15922；https://dreamzero0.github.io/ | DreamZero：14B 视频 WAM/7Hz/失败主要来自视频 |
| S16 | https://github.com/Spirit-AI-Team/spirit-v1.5 | Spirit-v1.5：Qwen3-VL+DiT/chunk 60/MIT |
| S17 | https://arxiv.org/abs/2510.19430；https://gigabrain0.github.io/ | GigaBrain-0：世界模型生成数据/RGB-D/CoT |
| S18 | https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base；https://github.com/unitreerobotics/unifolm-vla | UnifoLM-VLA-0：G1 先验/12 任务/开源 |
| S19 | https://www.ay-robots.com/arena/unifolm-vla-0；https://github.com/sou350121/VLA-Handbook | 二次资料：Qwen2.5-VL-7B/DiT/340h/chunk 16–25/许可 |
| S20 | https://www.linkedin.com/posts/leo-mrl_unitree-unitreerobotics-has-officially-start-activity-7495465349350420480-aIaz | 二次资料（2026-08-18）：早期公开数据更小；当前 HF 已扩至 ~1k/ep |
| S21 | https://unibot.unitree.com/details.html?model=... | 详情页动态加载；本轮无逐任务矩阵 |
| S22 | https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg | 任务介绍 wiki：登录墙，只读到表格壳 |
| S23 | https://unibot.unitree.com/leaderboard_data.json | 本轮实测 HTTP 567 + 人机验证（WAF） |

**纪律**：S13–S20 是公开系统资料，组委会未确认榜单模型与这些系统的对应关系；识别置信度 ≤ 中者只取“方向提示”，不作定量对标。逐任务 scoring steps 与逐任务成功矩阵仍不可独立复核，相关结论标注为“推断”。

## 12. 下轮迭代计划

1. **邮件一次问全**：外部数据/模型、MoLE/多动作头是否算单模型、单任务调试是否同 10 次泛化、gripper 范围、pivot 语义、ee IK、相机映射、控制频率、逐任务 scoring steps。
2. **PV-A + 服务骨架**：复刻 README §1–§6；chaos + 10k 随机 episode；N=3/4 端口共享后端压测。
3. **数据索引**：32 个 `meta/info.json` 已读；下一步下载/解码抽样，构建长度分层 + 相位 + 恢复对索引；验证 AV1 解码吞吐。
4. **基座 bake-off**：WALL-OSS-0.5 / Spirit-v1.5 / UnifoLM-VLA-0；6 pilot 任务 LoRA；held-out action error；前 2 名单任务调试。
5. **C17 原型**：N=4 候选 + progress critic + forward model + phase classifier；离线校准；E3/E4 调试 A/B。
6. **失败模式分解**：用 runs 视频/调试逐次明细，区分 clean vs perturbed 失败；决定 C15/C17 的权重。
7. **修剪**：E3/E4 无正增益的机制立即回退；任何提交保留 N=1/共享头回退路径。

## 13. 一句话押注 + 当前最大风险

**押注：C17 Chunk 可信栈 + C14 单任务调试台——在 top-3 只差 1.8pp、top 方案普遍开环、2/10 评测含人为干扰的战场上，用「候选选择 + 边界检测 + 恢复」把共享缺口转成自己的 3–6pp。**

**最大风险：规则/接口未知项（gripper 范围、pivot、ee IK、外部数据）可能让一切机制白做；可信栈收益又依赖 verifier 与真实成功的相关性——两者都必须在全量训练前，用邮件 + 单任务调试通道证伪。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 9. 灵感链：UniBot 再核验 × 差异化定位 × VLA（新循环 · 第 1 轮）

> 身份确认：用户所指是**宇树科技 UniBot 世界挑战赛**（unibot.unitree.com），基于 Unitree G1 的 32 项桌面操作真机评测，不是其他同名 UniBot 项目。
>
> 继承声明：C0–C13 与 PV 三层原型栈全部继承；本轮不推倒重来，只做三件事——用 2026-12-20 的一手核验重画战场、把「差异化定位」形式化成可打分的机制组合、把 VLA 架构讨论从「换更强基座」拉回「开放基座 + 可靠性层」。上一轮遗留的「55h vs 169h」张力本轮结案；「步骤分」被降级为成功率的仿射影子；C8 降级、C22 剪除。

## 9.0 本轮三个核心判断（先给结论）

1. **榜单是压缩战场，基座架构不是分水岭**：官方 top-8 成功率 20.5–29.7%，top-3 只差 1.8pp，而 top-3 分别是 VLM+flow（MolmoAct2）、MoE VLA（WALL-OSS-0.5）、视频世界模型（DreamZero）——三种完全不同的路线挤在 1.8pp 内。继续换基座、堆参数、重训 14B WAM 是红海；共享缺口在接触精度、五类泛化与失败恢复。
2. **步骤分不是独立战场**：8 个榜单点 + 8 个逐任务点的 step/success 比值稳定在 1.31–1.37（均值 1.341），反推失败 episode 只拿约 8.9–14.5% 过程分（均值 11.6%）。榜单又规定「先比成功率、再比步骤分」⇒ 排名实际由成功率决定，步骤分只在极端平局时起作用。**剪掉独立的步骤分头**，把进度信号只当作候选 chunk 的辅助评分。
3. **差异化白空间 = 可靠性层 + 评测运营**：top 方案普遍开环大 chunk（MolmoAct2 10–30 步、Spirit 默认 60 步），而每个任务 10 次评测里有 2 次人为干扰、2 次未见物品、2 次干扰物、2 次背景变化、2 次位置变化。谁能在 chunk 边界做「检测 → 重规划 → 恢复」，谁就能把共享缺口转成自己的增量；而单任务调试通道（不计分、10 次同分布）是唯一低成本的 A/B 实验室。

## 9.1 直觉与动机（先讲人话）

- **看榜单的直觉**：榜首 29.7% 不是「快及格了」，而是「全员都在同一道坎上」。top-3 架构迥异却只差 1.8pp，说明这道坎不是「VLA 还是世界模型」的路线问题，而是**接触相位的精度 + 泛化轴的鲁棒性 + 失败后的恢复**。一个 3–5pp 的可靠性增益就足以换榜首；这比重新预训练一个 14B 世界模型便宜两个数量级。
- **看规则的直觉**：规则把优化目标写得很死——单模型、32 任务、每任务 10 次、5 类泛化各 2 次、单次 180 秒、先成功率后步骤分、单任务调试不计分。四句话翻译成策略：(a) 成功率是唯一主目标；(b) 泛化轴是**已知**的，不用猜；(c) 180 秒只惩罚卡死/循环，不惩罚正常长任务；(d) 调试通道可以反复用，前提是你有账号和排期。
- **看数据的直觉**：33,276 episodes / 18,282,246 帧 / 169.28h，平均 549 帧/ep；HangCup 只有 186.5 帧（6.2s），ToolboxStorage 1127 帧（37.6s）。任务 episode 数 max/min 只有 1.58×，但帧份额 max/min 高达 6.16×——**任务级配比是伪问题，长度分层与相位配比才是真问题**。上一轮担心的 55h vs 169h 不是数据缺失，而是 HangCup 太短、长任务把总帧数拉了上去。
- **看 VLA 的直觉**：top 方案的动作头几乎都是 flow matching + action chunk；差别在 chunk 多长、是否闭环、失败后怎么办。MolmoAct2 自己承认「一次规划 10–30 步、执行完才重新推理，mid-batch 不能调整」；Spirit 默认 chunk 60；DreamZero 虽然 7Hz 闭环，但 14B 视频扩散的推理成本和视频生成误差是它的天花板。⇒ 我们的 VLA 差异化不在「再造一个动作头」，而在**动作头外面的可信层**：候选选择、边界监控、干扰检测、恢复重规划。

## 9.2 事实核验（2026-12-20，全部一手/准一手）

### 9.2.1 官方榜单（已非预览，实时版）

| 排名 | 模型/用户 | 成功率 | 步骤分 | step/success | 反推失败过程分 |
|---|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | 1.31 | 13.2 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | 1.36 | 14.5 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 1.36 | 13.9 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | 1.33 | 11.5 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | 1.35 | 10.7 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | 1.34 | 10.1 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | 1.31 | 8.9 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | 1.37 | 9.6 |

- top-8 均值 25.18%，总体 std 3.09pp；top-3 spread 1.8pp，top-8 spread 9.2pp。
- 逐任务运行记录（runs.html）也同构：DreamZero Paper Cup Stacking 25.9/35.2、Fold Towel 23.3/31.6；Spirit Organize Pencil Case 21.2/28.1、Color Arrangement 25.7/34.2、Disconnect Ethernet 33.4/44.4；PI Pick Out Battery 23.4/31.5、Unlock 28.2/37.8；DM Organize Tools 19.1/25.8。
- 结论：**step ≈ 1.34 × success 是跨模型、跨任务的稳定仿射关系**；失败 episode 的过程分只有 ~12%，说明失败大多发生在早期（抓取/接触前）而不是最后一步。这不是严格公式证明，而是 16 个公开点的强一致推断；任务卡的具体得分点仍需邮件补齐。

### 9.2.2 规则硬约束（中文手册，经只读代理抓取）

- **单模型**：所有任务须基于同一模型完成，不得混合多个模型；对模型类型不作限制（World Model、VLA 均可）。
- **32 任务 × 10 次**：每任务 10 次独立运行，5 类泛化各 2 次：位置、干扰物、桌面背景、未见物品、人为干扰。
- **180 秒**：单次真机执行最大 180 秒，超时记失败；按执行情况计算步骤分。
- **排名**：先按 32 任务总平均成功率；相同则按总平均步骤分；仍相同则提交日期早者靠前。
- **单任务调试通道**：可单独测一个任务，成功率/步骤分不计入榜单——这是官方给的「免费 A/B 实验室」。
- **自部署**：官方只做远程 API 调用，不提供算力；提交须暴露 N 个连续端口（8765 起），token 在 metadata 与每个动作里双校验。
- **数据**：每支队伍可获得 32 个任务的全部真机数据。

### 9.2.3 数据事实（32 个 `meta/info.json` 直读）

- 总计 **33,276 episodes / 18,282,246 帧 / 30fps = 169.28h**，与官网 169h 对齐；约 811GB，4 相机（头部双目 + 双腕），640×480，AV1，LeRobot v3.0。
- 平均 549.4 帧/ep（18.3s）；最短 HangCup 186.5 帧（6.2s），最长 ToolboxStorage 1127.0 帧（37.6s）；中位 487.5 帧（16.2s）。
- 帧份额 max/min 6.16×；任务 episode 数 max/min 1.58×。⇒ C13 的 τ 仍可固定 0.5，但必须加**长度分层**，否则 ToolboxStorage 在均匀帧采样下被放大 2.10×、HangCup 被压到 0.34×。
- 180 秒对正常 episode 不紧（最长平均 37.6s，约 4.8× 余量）；它主要惩罚循环/卡死。真正的时间约束是**推理延迟 vs chunk 长度的 reactivity 权衡**，不是超时。

### 9.2.4 接口事实（README）

- 观测：4 路图像 + 双臂关节/EE 位姿/夹爪 + lower_body 15 + language；只发送 `obs_delta_indices` 声明的 key；`image_resize` 由评测端 cv2.resize。
- 动作：`joint`（7+7 臂 + 2 夹爪 + 7 pivot）或 `ee`（6+6 + 2 + 7），二选一；`action_chunk_size` 固定；`meta.token` 每步校验。
- 服务：N 个连续端口；共享后端须处理并发与 per-port 状态隔离；§6 明确会记录时延/波动/动作统计规律，异常可能影响可信度。
- 风险点：Dex1 夹爪范围 5.5–0.0（open→close）、pivot 7 维语义、ee 模式是否走 IK、相机左右映射——README 未完全写死，必须邮件 + 单任务调试证伪。

### 9.2.5 情报置信度与 WAF

- 榜单/规则/数据：高（2026-12-20 直读；规则经 r.jina.ai 只读代理）。
- 公开系统映射：中（模型名 + 公开论文/仓库；组委会未确认）。
- 逐任务 scoring steps：低（任务介绍 wiki 是登录墙，只读到表格壳）。
- `leaderboard_data.json` 仍返回 HTTP 567 + 人机验证；HTML 页面可经搜索/渲染访问。**不再把预览榜当唯一依据**，但逐任务矩阵仍不可独立复核。

## 9.3 差异化定位的形式化（本轮方法论核心）

把每个候选机制 m 看成一笔投资，定义：

- **I(m) 影响力**（1–5）：对 32 任务宏平均成功率的预期增益，依据共享缺口与泛化轴覆盖；
- **C(m) 成本**（1–5，越低越好）：算力 + 数据 + 接口 + 排期；
- **D(m) 可防御性**（1–5）：头部队伍在 1–2 轮内复制的难度；
- **E(m) 证据强度**（1–5）：公开证据 + 本地可证伪性；
- **DV(m) = I × D × E / C**（研究判断分，不是实测）。

| 机制 | 打的是什么 | I | C | D | E | DV | 判断 |
|---|---|---|---|---|---|---|---|
| C0 接口契约 + PV-A | 零分风险 | 5 | 1 | 5 | 5 | 125 | 桌面 stakes |
| C14 单任务调试台 | 迭代速度 | 5 | 1 | 5 | 5 | 125 | 桌面 stakes |
| C21 服务/延迟工程 | 可信度 + 稳定性 | 4 | 1 | 5 | 5 | 100 | 桌面 stakes |
| **C17 Chunk 可信栈** | 人为干扰/恢复 | 5 | 2 | 4 | 3 | **30** | **主押注** |
| C15 MiX-32 v2 配比 | 接触相位/长尾 | 4 | 2 | 3 | 3 | 18 | P0 |
| C19 基座 bake-off | 基座能力 | 4 | 2 | 2 | 4 | 16 | P0 |
| C16 相位感知双空间头 | 接触精度 | 4 | 3 | 3 | 3 | 12 | P1 |
| C20 五轴合成增广 | 泛化轴 | 4 | 3 | 3 | 3 | 12 | P1 |
| C18 MoLE 4 experts | 任务家族专精 | 3 | 2 | 2 | 2 | 6 | P2 条件 |
| C22 步骤分头 | 平局 tie-break | 1 | 2 | 1 | 5 | 2.5 | **剪除** |

**定位结论**：
1. 不做「更强的基座」——那是头部队伍的红海；做「开放基座 + 可信层」。
2. 先把 C0/C14/C21 做成肌肉记忆（它们决定你有没有资格上桌），再把资源压到 C17。
3. C17 的杠杆来自规则本身：2/10 人为干扰 + 2/10 未见物品，而 top 方案多为开环大 chunk；只要把这两类失败的一部分转成成功，就是 3–6pp 的宏平均增益。
4. C18 只有在基座 bake-off 显示「容量不足/任务间干扰严重」时才启用；否则 4 个 expert 的过拟合风险大于收益。

## 9.4 VLA 架构推理（灵感词 3 的落点）

### 9.4.1 为什么不自己训基座

- 公开 top-3 的路线都需要巨额前置投入：DreamZero 是 14B 视频扩散 + 500h AgiBot 数据；WALL-OSS-0.5 是 20+ 本体、百万级轨迹、梯度桥接预训练；MolmoAct2 是 3.3M 样本的 Molmo2-ER + 720h 双臂 YAM。小团队从零复现任何一条都不现实。
- 但榜单已经证明：**这些基座在 UniBot 上都被压到 20–30%**。说明基座的边际收益已经很小，数据配方、接口正确性、闭环可靠性才是当前的分水岭。
- 所以本轮方案是「**基座 bake-off + 薄可信层**」：从 WALL-OSS-0.5（4B、Apache 2.0）、Spirit-v1.5（MIT、Qwen3-VL+DiT、chunk 60）、UnifoLM-VLA-0（G1 先验、7B、CC BY-NC-SA）里选一个，用 LoRA 在 32 任务上微调，再把 C15/C16/C17 叠上去。

### 9.4.2 可信层为什么是 VLA 的事，而不是外挂

- 可信层不是「后处理」：它需要 VLM 的 latent 来预测「这个 chunk 执行后世界会变成什么样」，需要动作头来生成候选，需要相位分类器来判断「现在该接触还是该撤退」。这些都是 VLA 的一部分，只是不改变基座的推理主路径。
- 具体三件套：
  1. **候选选择**：一次 VLM 编码，N=4 个 flow 采样/专家头出 4 个 chunk；用 ensemble 方差 + 前向模型一致性 + 相位合理性 + 平滑性打分，选一个执行。动作头很小，4 个候选的额外成本远小于 4 个完整模型；仍是「单模型」。
  2. **边界监控**：执行完一个 chunk 后，用一个小前向模型比较「预测的下一 latent/EE」与「实际观测」；误差超阈值 → 进入恢复模式（C7 恢复对训练的 recovery token / 保守重接近）。
  3. **干扰检测**：边界监控的特例；人手进入、物体被移动会造成 latent 误差尖峰。检测到后重新编码腕部相机、重新定位目标、用短前缀重规划。
- 这三件套直接对着 top 方案的公开弱点：MolmoAct2 的 open-loop batch、Spirit 的 60 步 chunk、DreamZero 的视频生成误差。它们不需要重新训练基座，只需要在官方数据上训练小头 + 合成恢复对。

### 9.4.3 相位与双空间：把容量花在接触上

- 数据里接触相位（夹爪闭合、EE 低速）极稀少；均匀帧采样会把大部分梯度花在接近/收回段。C15 用相位 boost 把接触帧的有效曝光提高 2–3×。
- C16 在动作头里加一个相位 token（approach/grasp/transport/place/retract），由夹爪事件 + EE 速度自动标注；训练时用启发式标签，推理时用辅助分类器预测。相位条件让同一个 flow 头在不同阶段使用不同的动力学，而不是一个头包打天下。
- 双空间（joint 主头 + ee 辅助头）有两个好处：joint 是数据原生、接触精度高；ee 是接口另一选项、泛化性好。辅助头相当于一个几何正则，且让我们在调试通道上直接比较两种控制空间，不用重训两套模型。

## 9.5 创新点清单 C14–C22（摘要；完整字段见产物区 §10）

| ID | 名称 | 一句话 | 优先级 |
|---|---|---|---|
| C14 | 单任务调试实验台 | 用不计分的 10 次同分布评测做机制 A/B，先于一切全量提交 | P0 |
| C15 | MiX-32 v2 配比 | 长度分层 + 相位 boost + 五轴增广 + 恢复对，替代均匀帧采样 | P0 |
| C16 | 相位感知双空间动作头 | phase token + joint 主头 + ee 辅助头 + 接触相位加权 | P1 |
| C17 | Chunk 可信栈 | N=4 候选 + ensemble/前向一致性 + 边界监控 + 干扰恢复 | **P0 主押注** |
| C18 | MoLE 4 experts | 单模型内 4 个 LoRA 专家，语言+相位路由；条件启用 | P2 |
| C19 | 基座 bake-off | WALL-OSS-0.5 vs Spirit-v1.5 vs UnifoLM-VLA-0，6 pilot 任务 | P0 |
| C20 | 五轴合成增广 | 背景替换/干扰物/未见物/位置/人手遮挡，只用官方数据 | P1 |
| C21 | 接口/延迟工程 | N 端口共享后端、状态隔离、P99 时延、gripper/pivot 校准 | P0 |
| C22 | 步骤分头 | 独立预测评分步进度；因 step≈1.34×success 剪除 | 剪除 |

继承项：C0（接口契约）、C1（多时域 chunk）、C2（批处理/延迟）、C3（verifier）、C4（边界监控）、C5（动作空间）、C6（检索）、C7（恢复对）、C8（进度提示，降级 P2）、C9（外部数据，条件）、C10/C12（P2）、C13（MiX-32，升级为 C15 的底座）、PV-A/B/C。

## 9.6 剪除与降级（本轮纪律）

**剪除**
- 独立的步骤分头/进度头作为主目标（C22）：step 是 success 的仿射影子，失败过程分只有 ~12%；进度信号只保留为候选 chunk 的辅助评分。
- 32 个任务专用模型：规则明确「单模型，不得混合多个模型」。
- 从零训练 14B 视频 WAM：算力/数据/时间都不现实，且 DreamZero 的失败主要来自视频生成误差。
- 跨本体大规模预训练：UniBot 是 G1 专用，跨本体先验的边际收益低于 G1 微调。
- 推理期跨 chunk temporal ensembling：同步协议下每个被执行步只来自一个 chunk，结构性不可用（继承 R3）。
- 软自适应 chunk size：metadata 的 `action_chunk_size` 固定，不能逐调用改；只能通过「前缀执行 + 安全尾段」近似。

**降级**
- C8 进度提示：P1 → P2；只作为可信栈的一个弱信号。
- C9 外部数据/模型：条件启用；规则只写了「单模型」，没写数据来源限制，必须邮件确认后再投入。
- C18 MoLE：P2；只有基座 bake-off 显示欠拟合/任务干扰时才启用，且最多 4 个 expert。

**保留**
- C0/C1/C2/C3/C4/C7/C13/PV 全部保留；C17 是本轮唯一新增主押注。

## 9.7 下轮待验证问题（按证伪成本排序）

1. **规则邮件**：外部数据/预训练模型是否允许？MoLE/多动作头是否算「单模型」？单任务调试是否用同样的 10 次泛化组合、是否返回逐次明细/视频？
2. **接口邮件**：Dex1 夹爪目标范围（5.5–0.0 还是归一化）？pivot 7 维语义？ee 模式是否走 IK？相机左右映射？控制频率 30fps？
3. **任务卡**：每个任务的 scoring steps 具体是什么？任务介绍 wiki 登录墙，需邮件/账号。
4. **失败模式分解**：top 模型的失败是 clean 失败还是 perturbed 失败？需要 runs 视频/逐次明细；决定 C15/C17 的优先级。
5. **基座 bake-off**：6 个 pilot 任务（HangCup、PlugInEthernet、FoldTowel、ToolboxStorage、OrganizePencilCase、StackBowls）覆盖短/长、单/双手、刚体/变形体、插接/堆叠；先离线 held-out action error，再上调试通道。
6. **数据管线**：LeRobot v3.0 → 训练格式的转换成本；AV1 解码吞吐；4 相机对齐；gripper/pivot 归一化。
7. **延迟画像**：每个基座在目标 GPU 上的 P50/P99 `get_action` 延迟；决定 T_a=16/24/32 与 N=4 候选是否可行。
8. **可信栈校准**：verifier 分数与真实成功的相关性 ρ；若 ρ<0.2，N=4 选择可能不如 N=1，需回退。

## 9.8 本轮最大风险（一句话）

**规则/接口的未知项（gripper 范围、pivot、ee IK、外部数据）可能让一切机制白做；可信栈的收益又依赖 verifier 与真实成功的相关性——这两件事都必须在全量训练前，用邮件 + 单任务调试通道证伪。**

## 9.9 一句话押注

**押注 C17 Chunk 可信栈 + C14 单任务调试台：在 top-3 只差 1.8pp、top 方案普遍开环、且 2/10 评测含人为干扰的战场上，用「候选选择 + 边界检测 + 恢复」把共享缺口转成自己的 3–6pp，是成本最低、最难被一轮复制的差异化。**
<!-- IDEA:END -->
