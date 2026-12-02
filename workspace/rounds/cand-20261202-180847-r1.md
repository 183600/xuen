<!-- IDEA:START -->
**灵感词**：论文创新点、多机器人协作、视觉编码器

**状态说明（先校正基线）**：读取状态文件后发现，磁盘上的最新内容已从 prompt 快照的 PASS-VLA 推进到 MID-VLA（灵感词「中间件、深度学习」，431 行）；prompt 里的 PASS-VLA 是更早的快照。本轮不把 MID-VLA 推倒重来，而是以磁盘最新状态为基线，把 PASS-VLA 的「阶段坐标系」与 MID-VLA 的「契约总线」都保留为下层，新增本轮的主贡献：视觉编码器，以及它产生的「规范化视觉消息」。若评审只按 prompt 快照看，可把本轮理解为 PASS-VLA → MID-VLA → CVM-VLA 的三级推进。

**直觉 1（论文创新点：从「模块拼装」到「可证伪的表示命题」）**：前两轮已经堆了阶段、配比、伺服、重试、契约、消息总线。作为竞赛系统这没错，但作为论文，审稿人第一句会问：「你的单一新能力是什么？去掉哪个模块会让主张不成立？」如果答案是「都重要」，那就不是论文，是工程报告。本轮因此做一个收缩：只保留一个可证伪的核心命题——**视觉编码器对部署 nuisance 的不变性，必须按接触相位条件化；无条件不变性会吃掉接触几何，反而降低接触任务成功率。** 这个命题有明确的反例预测（naive invariant encoder 在 view 扰动下变好、在插入/对位任务上变差），有可测的机制（ nuisance 子空间与接触方向的重叠），也有清晰的基线（WARP 式 view-specific MoE、VersaCam 式 camera-configurable tokens、CHORUS 式 robot-ID conditioning）。论文贡献不是「又加了一个 adapter」，而是「把不变性/等变性分解成相位条件的商空间，并给出负结果与最差实例评测」。

**直觉 2（视觉编码器：腕部相机是接触传感器，不是第二路 RGB）**：32 个任务里真正决定成败的是接触末段：插入网线、插充电器、拧开、拉拉链、折毛巾、装包。头部相机看得到「要去哪」，腕部相机才看得到「对没对上」。WARP-VLA 给出一个刺眼的量级：仅腕部视角扰动，π0.5 的平均成功率从 39.2% 掉到 78.3% 的补丁前水平（论文报告的是扰动下 39.2%，加 WARP 后 78.3%）[S33]；这说明视觉视角不是小噪声，而是第一瓶颈。更关键的是，现有方法大多只做「视角不变」：WARP 用 view-specific MoE，VersaCam 用可变相机数的 scene tokens [S33–S36]。它们能把「看起来不一样」对齐，但也可能把「接触几何」一起抹平——因为相机安装偏差既改变 nuisance，也改变接触的表观形状。本轮的做法是把编码器拆成两个商：`z_inv` 对视角/背景/机器人实例不变，`z_eq` 对物体位姿/接触相位等变；相位路由器决定当前用哪个商。腕部未来预测头再加一层：预测下一帧腕部 latent，预测误差（surprise）就是无触觉条件下的接触/滑移信号。这样「视觉编码器」同时承担识别、对位、接触检测三件事，而不是把接触检测留给一个独立伺服器。

**直觉 3（多机器人协作：字面协作不成立，但舰队一致性与双臂协作成立）**：UniBot-V1 的每个 episode 是单机器人、单策略；没有共享奖励、没有机间通信、也没有协作任务。硬做一个「多机器人协作模块」既不计分，也可能触碰「单一通才模型」的红线。所以本轮明确修剪：不做机间通信、不做集中式编排、不做 per-robot policy。把「多机器人」翻译成三个可测的东西：(a) **舰队一致性**——同一个 checkpoint 在 N 台 G1 上跑，相机安装/工位/背景不同；这是官方 5 类泛化之外的隐藏第六轴，正好是 `z_inv` 的用武之地；(b) **双臂协作**——G1 的两只手腕是同一接触事件的两个局部视角，用 cross-arm attention + role token 让它们互相补盲，这是计分的；(c) **跨实例数据增强**——没有第二台机器人时，用相机外参抖动、裁剪、背景替换模拟「另一台 G1」，训练不变性，再在真实第二套工位上验证。这样「协作」不是噱头，而是「同构舰队的一致性 + 同体双臂的互补」。

**耦合洞见**：MID-VLA 回答了「消息怎么可靠到达」，PASS-VLA 回答了「阶段怎么对齐」，本轮回答「消息里到底装什么」。三者其实是一条链：**阶段是路由变量，视觉消息是 payload，契约总线是承运层**。如果视觉消息本身没有定义清楚（不变什么、等变什么、何时可信），总线传得再稳也只是把错误特征准时送到；反过来，如果编码器很好但消息没有 TTL/置信度，接触末段的错误也无法回退。CVM-VLA 把三者接起来：编码器输出 `m_vis = (z_inv, z_eq, p, s, c, τ, prov)`，总线按 `r(m)=c·exp(-α/ttl)` 路由，动作专家只在 `r(m)` 高且相位匹配时使用 `z_eq` 和 servo 残差。

**关键洞见**：

- 视觉编码器是通才操作的共享接口；动作头再大，也补不回编码器丢掉的接触几何。把编码器当第一研究对象，而不是 backbone 的附属品。
- 不变性不是越多越好：对 nuisance 不变、对接触等变，是一个相位条件的商空间问题；naive invariance 的负结果本身就是论文贡献。
- 腕部未来预测的 surprise 是一个免费接触传感器：不需要力觉/触觉，只需要视频和动作；但必须用本体感觉/夹爪电流做共信号，否则会把遮挡误判成接触。
- 「多机器人」在本赛题里不是协作，而是舰队一致性；同一 G1 型号的实例差异被官方 5 轴漏掉了，应该作为第六轴报告最差实例。
- 论文主张要能「去掉一个模块就失败」：去掉相位路由，`z_inv` 和 `z_eq` 冲突；去掉 `z_eq`，接触精度掉；去掉 surprise，接触检测回到开环；去掉 canonicalization，换一台机器人就崩。四个消融对应四个主张，而不是四个模块的堆叠。

**本轮最大风险**：官方评测的视角/实例差异可能没有我们模拟的那么大；如果真实 N 台 G1 的相机安装很一致，`z_inv` 的收益会缩水，而 `z_eq` 的等变损失可能拖慢收敛。缓解：先做「差异测量」再训练——用官方 stub/本地双工位测出 view/instance 方差；若方差 <2pp，把 PRCE 降级为鲁棒性模块，主押注转向 wrist surprise。第二个风险是 surprise 被遮挡/背景运动混淆；缓解：用相位、夹爪电流、EE 指令-实际偏差做共信号，AUROC <0.7 就只做辅助表征，不触发重试。

**新灵感词子轮**：下一轮引入「接触力/滑移」与「跨实例标定」——检验腕部 surprise 在真实滑移/遮挡下的因果性，以及无标定规范化在第二台 G1 上的迁移；若赛题不提供力觉，用夹爪电流/本体位移做代理。

**结尾一句话**：本轮最值得押注的不是「更大的 VLA」，而是把视觉编码器的输出重定义为「相位条件的规范化视觉消息」——对舰队/视角/背景不变，对接触几何等变，并用腕部预测惊讶度补上无触觉接触信号；最大的风险是官方评测的实例差异太小，让这套不变性收益变成离线幻觉。

来源：本轮新增视觉编码器、腕部未来预测、多机一致性与 token 压缩来源 S33–S43；赛题与数据事实沿用 S1–S19，检索/复核日期 2026-12-02，详见产物区 §9。WARP 的 39.2%→78.3% 是 LIBERO 扰动基准上的数字，不是 UniBot 官方成绩；排行榜仍为「即将发布」，未把「榜首<30%」当作事实。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 一句话主张

**CVM-VLA（Canonical Visual Message VLA）**：把视觉编码器的输出从「多路特征」重定义为一条带相位、置信度、时龄的**规范化视觉消息**——对部署 nuisance（腕部视角、背景、机器人实例）不变，对接触几何（物体位姿、接触相位）等变，并用腕部未来预测的惊讶度作为无触觉接触信号。它只部署一个 checkpoint，却能同时服务 32 项任务、5 类泛化与 N 台 G1 的舰队一致性。

**与上一轮的关系**：PASS-VLA 的「阶段坐标系」与 MID-VLA 的「契约总线」都保留；本轮把阶段降为**路由变量**，把视觉消息升为**主贡献**。不是推倒重来，而是把「总线上到底跑什么」定义清楚：阶段决定何时用哪个商空间，视觉消息决定动作专家看到什么，契约总线决定消息是否新鲜可信。

## 1. 本轮承接、事实核验与修剪

### 1.1 承接磁盘最新状态（而非 prompt 快照）

读取 `/home/runner/work/xuen/xuen/workspace/research.md` 后发现，磁盘最新内容已从 prompt 快照的 PASS-VLA 推进到 MID-VLA（「中间件、深度学习」，431 行）。本轮以磁盘最新状态为基线，避免覆盖更晚的成果；若只按 prompt 快照看，可把本轮理解为三级推进：

| 层 | PASS-VLA | MID-VLA | CVM-VLA（本轮） |
|---|---|---|---|
| 语义 | 评分步对齐的阶段坐标系 | 阶段作为带 TTL/置信度的消息 | 阶段作为编码器的**路由变量** |
| 表示 | 冻结 DINOv2 的 4D 伺服特征 | 消息编码器 + 可微路由 | **PRCE**：相位条件的规范化视觉消息 |
| 契约 | 运行时键映射与降级 | `C=(Σ,T,Q,L)` + FIH 故障注入台 | 复用契约；新增 `m_vis` schema 与不变/等变校验 |
| 多机 | N 端口隔离 | 每端口 `PortContext` | **舰队一致性**（实例不变）+ **双臂协作**（角色 token） |
| 论文主张 | 阶段是数据/控制/评分的共同坐标 | 契约是阶段与伺服的载体 | 视觉消息的**相位条件不变/等变分解** |

### 1.2 赛题与数据事实（附本轮核验状态）

| 项目 | 事实 | 来源 | 本轮状态 |
|---|---|---|---|
| 平台 | Unitree G1 人形机器人，桌面操作 | [S1][S2] | 搜索快照复核 |
| 任务 | 32 项抓取/放置/双手协调任务；单一通才模型完成全部任务 | [S2][S49] | 搜索快照复核 |
| 评测 | 5 类泛化 × 2 次/任务；单次最长 180 秒 | [S4][S5] | 沿用上轮手册；本轮未能重读 |
| 排名 | 先 32 任务总平均成功率，再平均步骤分，仍同则早提交靠前 | [S4][S5] | 沿用上轮手册 |
| 泛化 | 位置、干扰物、桌面背景、未见物品、人为干扰 | [S2][S49] | 搜索快照复核 |
| 部署 | 选手自行部署；官方远程 API 调用；不提供算力 | [S6] | GitHub README 复核 |
| 数据 | 官方页 32,000 episodes / 169h；32 个 info.json 求和 33,276 / 18,282,246 帧 / 169.28h | [S7][S8][S48] | **本轮逐项复核 5 个任务，总量沿用上轮求和** |
| 接口 | 一个 policy 类：`metadata`、`get_action(obs)`、`reset()`；`control_space` 为 `joint` 或 `ee` | [S6] | 本轮复核 |
| 观测 | 4 路 480×640 RGB；语言；左右臂/夹爪/EE pose/lower body | [S6][S8] | 本轮复核 |
| 多机 | N 台测试机器人，从 8765 起暴露恰好 N 个连续端口 | [S6] | 本轮复核 |
| 键差 | 训练 `head_stereo_*`/`wrist_*` vs 评测 `cam_left_high`/`cam_right_wrist` | [S6][S8] | 本轮复核 |

**数据审计（本轮以 HF `meta/info.json` 直接复核）**：

| 任务 | episodes | frames | 备注 |
|---|---:|---:|---|
| HangCup | 1,043 | 194,564 | 官方页预览只显示 44 行，是 viewer 预览，不是全集 |
| ColorArrangement | 1,533 | 625,771 | 本轮复核 |
| PaperCupStacking | 969 | 402,646 | 本轮复核 |
| ToolboxStorage | 1,064 | 1,199,136 | 本轮复核；最长任务，约 11.1h |
| FoldTowel | 1,053 | 814,363 | 本轮复核 |
| **32 任务合计** | **33,276** | **18,282,246** | 上轮 32 个 info.json 求和；官网取整为 32,000 |

**榜单与「榜首<30%」**：截至 2026-12-02，官方排行榜仍显示「即将发布 / Coming Soon」[S9]；本轮用 curl 访问站点只得到约 7KB 的反爬占位壳（HTTP 567），未能复核真实榜单或任务页。上一轮曾记录榜单源码自述为随机占位。因此「榜首成功率不到 30%」只能作为**弱先验**，不能作为 baseline、不能用于「超过某模型」的表述。真正的难度证据来自赛制本身：32 任务 × 5 轴 × 单模型 × 接触密集任务。

**手册数字的处理**：「5 轴 × 2 次」「180 秒」「94 个评分步」「12 Easy/12 Medium/8 Hard」来自上一轮对 Feishu 手册与 32 个 `info.json` 的读取，本轮站点反爬未能重抓；在官方 stub 复核前，全部标为「沿用上轮，待复核」，不作为新事实引用。

### 1.3 本轮修剪（明确不做什么）

| 保留 | 修剪 | 理由 |
|---|---|---|
| 阶段标签（SAPI-lite）、最差 task×axis 目标 | 全套 94 边界人工审计作为前置阻塞 | 先用自动分割 + 20% 抽审；F1 门控，不把标注工程当研究 |
| MID-VLA 的契约、FIH、端口隔离 | 把中间件当主贡献继续加厚 | 契约是承载层，不是本轮论文点；保留最小可测集 |
| 腕部伺服残差（作为支撑） | 独立 DINOv2 伺服器 / 第二个 VLM | 单模型约束；伺服改为 PRCE 的 `z_eq` + 残差头，不另起模型 |
| PAM 的任务等权 + 阶段回火 + 轴重加权 | 复杂配比公式与大量超参 | 主瓶颈是视觉/接触，不是采样；三旋钮足够 |
| 舰队一致性、双臂角色 token | 字面意义的机间通信/集中式多机协作 | 赛题是单机器人 episode，机间协作不计分且可能违反单模型规则 |
| 官方/FIH 成绩、每轴报告 | 排行榜传闻作为 baseline | 榜单未发布；避免过拟合传言 |

## 2. 论文级主张：视觉消息的相位条件不变/等变分解

### 2.1 为什么视觉编码器是第一瓶颈

UniBot 的 5 类泛化中，位置、背景、干扰物、未见物品、人为干扰，最终都落到「视觉输入分布变了，动作还要对」。接触密集任务（插网线、插充电器、拧开、拉拉链、折毛巾、装包）要求腕部在毫米级对位；而腕部相机随手臂运动，安装偏差几毫米就会改变接触表观几何。WARP-VLA 在 LIBERO 的腕部视角扰动基准上报告 π0.5 从 39.2% 提升到 78.3% [S33]；这虽然是 LIBERO 数字，不是 UniBot 成绩，但量级足以说明：**视角鲁棒性不是小修小补，而是第一瓶颈**。W²-VLA 进一步证明未来腕部 latent 对细粒度、接触敏感操作有效，且能保持 80Hz 以上 [S35]；WVP 用腕部视频扩散做策略，跨 Franka/PiPER-X/Galaxea 零样本迁移超过 50% [S34]；WiTac 证明腕部视觉与触觉融合能显著提升接触任务，但 UniBot 没有触觉 [S38]。这些工作共同指向一个结论：腕部视觉既是识别接口，也是接触接口；当前 VLA 把它当「第二路 RGB」用，浪费了它的几何与动力学信息。

### 2.2 核心假设与可证伪预测

| 编号 | 假设 | 可测预测 | 若失败怎么办 |
|---|---|---|---|
| H1 | 部署 nuisance（腕部视角/背景/实例）是通才操作的一阶误差源 | 视角/实例扰动下的成功率跌幅显著大于任务语义扰动；canonicalization 提升最差轴 | 方差 <2pp → PRCE 降级为鲁棒性模块，主押注转 H3 |
| H2 | 无条件不变性会吃掉接触几何；相位条件的不变/等变分解能同时提升视角鲁棒与接触精度 | naive invariant 在 view 扰动上升、在插入/对位任务下降；PRCE 两者都升 | 若 naive invariant 不伤接触，H2 不成立，退回简单 adapter |
| H3 | 腕部未来预测的 surprise 是无触觉接触信号 | 对接触起始/滑移的 AUROC ≥0.7；用于重试提升步骤分 | AUROC <0.7 → 只做辅助表征，不触发控制 |
| H4 | 双臂协作（cross-arm attention + role token）对双手任务有增益，且不伤单手任务 | 双手任务成功率/步骤分升；单手任务下降 ≤1pp（门控关闭可恢复） | 无增益 → 门控置零，保留单臂路径 |
| H5 | 同构 G1 舰队的实例差异是官方 5 轴之外的第六轴 | 同模型在模拟实例上的最差成功率显著低于平均；identity-free canonicalization 优于 robot-ID conditioning | 若实例差异小，作为诊断章节保留，不作为主贡献 |

### 2.3 玩具命题：不变性与接触等变的冲突

设观测 `o = (s, n)`，`s` 为任务相关状态（物体位姿、相位、接触），`n` 为 nuisance（相机外参、背景、机器人实例）。线性编码器 `z = W o`。

- ** nuisance 不变**要求 `W B_n = 0`，其中 `B_n` 张成 nuisance 方向；
- **接触等变**要求 `W B_c = R_c W`，其中 `B_c` 张成接触方向，`R_c` 是期望的表征变换。

**命题 1（玩具版，证明略）**：若 `B_n ∩ B_c ≠ {0}`（相机运动既改变 nuisance，也改变接触的表观几何），则不存在单个 `W` 同时精确满足两者；最优折中会在共享子空间上衰减接触分量，表现为「视角鲁棒了，但插入变差了」。

**推论**：用相位条件的 `W_p`（transport 用强不变 `W_inv`，contact 用强等变 `W_eq`）可以把商空间随相位切换，从而缓解冲突；但前提是相位 `p` 可识别。若相位错，编码器会用错商空间——这直接继承 PASS-VLA 的 R1，并把「阶段 F1」变成编码器的第一道门控。

这个玩具命题不是严格定理，但它给出三个可测推论：(a) 在 nuisance 子空间上投影越强的编码器，接触探针越差；(b) 相位条件路由能恢复接触探针；(c) 相位错误时，恢复失效。三点都可以用线性探针与扰动实验验证。

### 2.4 审稿人三问（论文创新点的自检）

| 审稿人问题 | 本轮回答 |
|---|---|
| 你的单一新能力是什么？ | 相位条件的视觉消息：对 nuisance 不变、对接触等变；不是「又加一个模块」 |
| 有什么可证伪预测？ | naive invariance 在接触任务上变差；PRCE 在 view 扰动与接触精度上同时变好；最差实例 gap 缩小 |
| 强基线是什么？ | UnifoLM-WLA-1.0-Base、π0.5、GR00T N1.5；WARP 式 view-MoE、VersaCam 式 camera tokens、CHORUS 式 robot-ID |
| 负结果是什么？ | 无条件不变性会吃掉接触几何；这本身是可发表的诊断，而不是失败 |
| 去掉哪个模块主张不成立？ | 去相位路由 → 不变/等变冲突；去 `z_eq` → 接触精度掉；去 surprise → 接触检测回开环；去 canonicalization → 换实例崩 |

## 3. 方法：PRCE + CVM

### 3.1 总体架构

```
4 cameras (2 head + 2 wrist) + proprio + language
                │
                ▼
      shared VLM vision backbone (frozen / LoRA)
        │                         │
        │ semantic tokens         │ wrist tokens
        ▼                         ▼
  z_sem (head+wrist)      Canonical Contact Adapter (CCA)
        │                   ├─ calibration token c_cal (from first frames + proprio)
        │                   ├─ cross-attn: wrist × [wrist; c_cal; arm-id]
        │                   └─ z_eq (canonical contact geometry)
        │                         │
        ├──► Phase Head p ────────┤
        │        │                │
        │        ▼                ▼
        │   Phase Router: token budgets / fusion weights / servo gate
        │        │                │
        │        ├──► z_inv (nuisance-invariant semantic context)
        │        └──► z_eq (contact-equivariant geometry)
        │                         │
        │                         ▼
        │                Wrist Future Head → surprise s_t
        │                         │
        └──────────► Cross-Arm Attention (L/R wrist + role token)
                                  │
                                  ▼
                     m_vis = (z_inv, z_eq, p, s, c, τ, prov)
                                  │
                                  ▼
                     MID-VLA bus (TTL/confidence) → action expert → chunk
                                  │
                                  ▼
                     safe fallback (low r / deadline miss / invalid action)
```

**单模型约束**：共享 backbone + 轻量头（phase/router/future/cross-arm）；`m_vis` 是同一个 checkpoint 的内部消息，不是第二个模型。若组织方对辅助头解释严格，future head 可在推理时移除，phase 用 rubric 固定调度，只保留 CCA 与 action expert。

### 3.2 Canonical Contact Adapter（CCA）

- 输入：腕部 patch tokens `X_w`、本体 `q`、手臂/相机类型嵌入 `e_arm`。
- 标定 token：`c_cal = g_cal(I_w[0:k], q[0:k], e_arm)`，用 episode 前 2–3 帧估计腕部相对 EE 的安装关系；推理时不需要外参，也不需要额外标定 episode。
- 规范化：`X_c = CrossAttn(Q=X_w, K=V=[X_w; c_cal; e_arm])`，再经 MLP 得 `z_eq`。
- 训练信号：
  - `L_inv`：同一帧在视角/背景/实例扰动下，`z_inv` 接近；
  - `L_eq`：同一 episode 两帧的 EE 相对变换 `Δξ` 可由 `h(z_eq(t), z_eq(t+Δ))` 回归；
  - `L_act`：动作损失回传，确保规范化不破坏可执行性。
- 关键设计：`L_inv` 只作用于 `z_inv`，`L_eq` 只作用于 `z_eq`；不要把两者压到同一个向量上，否则回到「一个 W 同时满足两个矛盾约束」的玩具命题。

### 3.3 Phase Router

- 阶段词表：`approach, grasp, lift, transport, align, insert, rotate, press, fold, release, regrasp, recover`。
- Stage A（安全）：规则调度。transport：head 75% / wrist 25%；contact：wrist 75% / head 25%；recover：全开。
- Stage B（学习）：`k_c = BudgetHead(p, q)`，`w_c = FusionHead(p, q)`；用 straight-through/Gumbel 或固定候选预算 {25%, 50%, 75%, 100%} 避免训练不稳。
- 门控：`g_eq = σ(MLP(p, q))`，只有 contact/align/insert/rotate/press/fold/recover 才把 `z_eq` 送入动作专家；transport 以 `z_inv` 为主。
- 安全：阶段 F1 <0.7 或相位置信度低 → 回退到规则调度；不把错误阶段喂给路由器。

### 3.4 Wrist Future Head 与接触 surprise

- 预测：`ẑ_{t+Δ} = f(z_eq(t), a_{t:t+Δ}, p_t)`，`Δ` 取 2–4 步（约 66–133ms）。
- 训练：`L_future = ||ẑ_{t+Δ} - sg(z_eq(t+Δ))||²`；`sg` 为 stop-gradient，避免表征塌缩。
- surprise：`s_t = ||z_eq(t+Δ) - ẑ_{t+Δ}|| / σ_{task,phase}`，用训练集分位数归一化。
- 用途：
  - 接触起始/滑移检测：`s_t` 高 + 相位进入接触 + 夹爪电流/EE 指令-实际偏差同向；
  - 伺服增益：`κ = κ0·(1 + α·clip(s_t,0,2))`，只在接触阶段；
  - 重试：`s_t` 高且进度斜率 ≤0 连续 5 步 → 回退到当前步安全预阶段；
  - 数据挖掘：高 surprise 帧作为硬负样本，回灌 phase/contact 训练。
- 验证：在 5 个接触密集任务上人工标 contact onset/slip，算 AUROC；低于 0.7 只做辅助表征。

### 3.5 双臂协作：Cross-Arm Attention + Role Token

- 角色 token：`r ∈ {L_lead, R_lead, L_hold, R_act, bimanual_sync}`，由「哪只手臂位移大/哪只夹爪先闭合」自动弱标注，不需要人工。
- 交叉注意力：`z_eq^L` 与 `z_eq^R` 互相 attend；门控 `g_arm = σ(MLP(p, l, q))`，单手任务可关闭。
- 角色交换增强：对对称任务（折毛巾、摆盘等）交换左右标签并镜像图像/动作，训练角色 token 的等变性。
- 评估：双手任务成功率/步骤分；单手任务不得下降 >1pp；否则门控置零。

### 3.6 舰队一致性：同构 G1 的隐藏第六轴

- 实例扰动：相机外参 yaw/pitch/roll ±5°、平移 ±2cm、安装高度 ±1cm、裁剪 ±5%、背景/光照替换。
- 训练：`L_inv` 跨实例正样本；同一场景不同实例的 `z_inv` 对齐，`z_eq` 保持接触几何。
- 对比基线：CHORUS 式 robot-ID embedding（给每个实例一个可学习 ID）[S39]；假设 identity-free canonicalization 在**未见实例**上更好，因为 ID conditioning 会记住见过的实例。
- 评估：最差实例成功率、实例 gap（max−min）、以及「训练实例→未见实例」的迁移。
- 若只有一台真机：用模拟实例做训练/验证，在第二套工位（哪怕只是移动相机）做最终确认；不把模拟当真实舰队。

### 3.7 CVM 消息与 MID-VLA 总线

`m_vis = (z_inv, z_eq, p, s, c, τ, prov)`：

- `z_inv`：nuisance-invariant 语义上下文（头部为主）；
- `z_eq`：contact-equivariant 几何（腕部为主）；
- `p`：阶段（含置信度）；
- `s`：surprise（接触/滑移代理）；
- `c`：编码器置信度（由重构误差、future error、phase entropy 校准）；
- `τ`：时间戳；`prov`：相机/手臂来源。

总线按 MID-VLA 的 `r(m)=c·exp(-α/ttl)` 路由；`r(m)` 低时动作专家退回 `z_inv` + VLA-only；`s` 高且 `r(p)` 高时允许伺服残差与重试。这样「视觉编码器的 confidence」不是自说自话，而是被总线 TTL 与回退规则约束。

### 3.8 训练目标

```
L = L_act
  + λ1·L_phase            # 阶段 CE / 软标签
  + λ2·L_inv              # nuisance 不变（视角/背景/实例）
  + λ3·L_eq               # 接触等变（EE 相对变换 / 接触帧）
  + λ4·L_future           # 腕部未来 latent 预测
  + λ5·L_actcons          # token 剪枝后的动作一致（VLA-ACL 式）
  + λ6·L_bus              # MID-VLA 的 schema 对齐 + 通道增强 + 置信校准
```

- `L_inv`：InfoNCE/余弦，正样本为同一帧的 nuisance 变换，负样本为其他帧/其他阶段；只作用于 `z_inv`。
- `L_eq`：`||h(z_eq(t), z_eq(t+Δ)) - Δξ||²`，`Δξ` 由 EE pose 或已知物体变换给出；只作用于 `z_eq`。
- `L_actcons`：`||π(z_full) - π(z_pruned)||² + L_act(pruned)`，让 router 学会保留动作相关 token。
- `L_bus`：沿用 MID-VLA 的 `L_align`、`L_robust`、`L_calib`，保证消息 schema/时龄/置信度可回退。

### 3.9 训练与推理伪代码

```
PRCE_Train:
  for batch in task_equal_sampler(32 tasks, phase_reheat, axis_reweight):
    o, a, p, q = batch
    z_sem, z_eq, z_inv = Encoder(o, q)          # CCA + shared backbone
    p_hat = PhaseHead(z_sem, q)
    z_next_hat = FutureHead(z_eq, a, p_hat)
    z_next = sg(Encoder(o_{t+Δ}, q_{t+Δ}).z_eq)
    a_hat = ActionExpert(Router(z_sem, z_eq, z_inv, p_hat))
    L = L_act(a_hat, a) + λ1 CE(p_hat, p)
        + λ2 InfoNCE(z_inv(o), z_inv(g_n(o)))
        + λ3 ||h(z_eq(t), z_eq(t+Δ)) - Δξ||²
        + λ4 ||z_next_hat - z_next||²
        + λ5 ActionConsistency(a_hat, a_hat_pruned, a)
        + λ6 BusLoss(...)
    update

get_action(obs, meta, port):
  o, mask = normalize(obs, meta)                 # MID-VLA M1
  z_sem, z_eq, z_inv = Encoder(o, q)
  p, c_p = PhaseHead(z_sem, q)
  s = Surprise(FutureHead(z_eq, last_action, p), z_eq_next)
  k_c, w_c = Router(p, q) if c_p > τ_p else rule_schedule(p)
  m_vis = Message(z_inv, z_eq, p, s, c, now, prov)
  z = Bus(m_vis, history[port])                  # TTL/confidence
  a = ActionExpert(z)                            # chunk
  if contact(p) and r(m_vis) > c0 and s > s0:
      a = a + clip(servo_residual(z_eq), δ_max)
  if not valid(a) or deadline_missed(meta):
      a = safe_hold(history[port])
  return validate(a, meta.token)
```

## 4. 数据与训练策略

### 4.1 数据审计与偏斜

32 任务合计 33,276 episodes / 18.28M 帧 / 169.28h；单条时长 6.2s（HangCup）到 37.6s（ToolboxStorage），按帧均匀采样会让最长任务相对最短任务权重约 6.16×，按 episode 均匀只有 1.58×。本轮不重复上一轮的复杂配比公式，只保留三件事：

1. **任务等权**：每个 batch 内 32 任务配额相同；
2. **阶段回火**：接触阶段（align/insert/rotate/press/fold）上采样 1.5–2×；
3. **轴缺口重加权**：用代理组（背景替换、干扰物、物体替换、人手叠加、视角抖动）估计最差组，权重 `1+η·gap`，clip 到 [0.5, 2.0]。

外部数据仍过 exchange-rate gate：约 8 个仿真样本 ≈ 1 个遥操作样本，人类视频可能负迁移 [S10]；只在最差轴有正增益时准入，合成数据权重上限 20%（Hard/接触阶段可到 30%，需消融）。

### 4.2 阶段标签：SAPI-lite

- 从 32 个任务的评分 rubric 解析 2–5 个评分步，映射到 12 个语义阶段；总步数沿用上轮 94 步（待复核）。
- 自动分割：EE 线/角速度、夹爪开合、腕部光流、关键点变点检测；多分割器投票。
- 人工只抽审 20% 边界（约 19 个），其余用投票一致性过滤；阶段 F1 作为门控，不追求 94 个边界全人工。
- 训练/验证按 episode 划分，禁止同轨迹相邻帧泄漏。

### 4.3 扰动基准（本轮可落地的核心实验台）

| 扰动组 | 变换 | 用途 |
|---|---|---|
| 视角 | 外参 yaw/pitch/roll ±5°，平移 ±2cm，裁剪 ±5% | H1/H2，跨实例 |
| 背景 | 桌面颜色/材质替换，光照色温/强度 | 官方背景轴代理 |
| 干扰 | 插入无关物体，遮挡 10–30% 视野 | 官方干扰物轴代理 |
| 物体 | 未见物体替换（同类别/不同外观） | 官方未见物品轴代理 |
| 人手 | 叠加人手/手臂遮挡，移动物体 | 官方人为干扰轴代理 |
| 实例 | 相机安装高度/角度/分辨率组合 | 隐藏第六轴 |
| 接触 | 同一 episode 的 EE 相对变换、物体位移 | H2 等变探针 |

所有扰动只作用于训练集；验证/测试集用独立 episode + 独立扰动种子。每个扰动组报告成功率、动作 MSE、阶段 F1、接触探针 R²。

### 4.4 基座与算力

- **首选基座**：UnifoLM-WLA-1.0-Base（6B，G1 原生，约 2,500h 真机，Apache-2.0，已开放 action expert 微调代码）[S17]；备选 π0.5、GR00T N1.5、MolmoAct 2 [S18]。
- **世界模型（训练期教师，非推理模块）**：UnifoLM-WMA-0 可生成未来视频/交互预测 [S47]；只用它预训练 future head 或做反事实增强，推理时移除，避免第二个模型与额外延迟。
- **全参微调**：8×H100 80GB，batch 8–16，1–2 epoch；**轻量方案**：冻结 VLM，只训 CCA/router/future/cross-arm，2×A100 或 4×4090，1–2 天。
- **推理**：1×H100 FP16 或 1×4090 INT8；chunk=4 时按 MID-VLA 的 `L ≤ K·Δ−ε` 预算，p95 目标 ≤133ms；若超预算，降为 3 路相机（左高 + 双腕）240×320，或 4 路 180×240。
- **带宽澄清**：`metadata` 在 episode 内固定，phase router 不能动态改相机数/分辨率；token 剪枝主要降**服务端计算与延迟**，不是降上行带宽。上行带宽靠提交前固定的相机数/分辨率选择。

## 5. 实验设计

### 5.1 离线探针：不变性 vs 等变性

| 探针 | 输入 | 目标 | 预期 |
|---|---|---|---|
| nuisance 探针 | `z_inv` | 预测视角 ID/背景/实例 | 越低越好（不变） |
| 接触探针 | `z_eq` | 预测 EE 相对变换/接触状态 | 越高越好（等变） |
| 相位探针 | `z_sem` | 预测语义阶段 | F1 ≥0.75 |
| 纠缠探针 | `z_inv` | 预测接触状态 | 越低越好（不被 nuisance 吃掉） |

关键对照：naive invariant（只训 `L_inv`，不分解）应出现「nuisance 探针低、接触探针也低」；PRCE 应出现「nuisance 低、接触高」。这是 H2 的直接证据。

### 5.2 视角/舰队扰动基准

- 训练：clean + 扰动混合；验证：held-out 扰动种子；测试：未见实例组合。
- 指标：成功率、动作 MSE、最差实例成功率、实例 gap。
- 基线：无适配、WARP 式 view-MoE [S33]、VersaCam 式 camera tokens [S37]、CHORUS 式 robot-ID [S39]、PRCE。
- 通过线：PRCE 在 view 扰动下 ≥ 基线；最差实例 gap 缩小 ≥2pp；干净场景不降 >1pp。

### 5.3 接触 surprise 验证

- 在 5 个接触密集任务上标 contact onset/slip（可用夹爪电流 + EE 指令-实际偏差辅助）。
- 指标：AUROC、接触起始延迟、误报率；用于重试后的步骤分提升。
- 通过线：AUROC ≥0.7；重试不降低已完成步骤分；误报率 ≤15%。
- 消融：无 future head / 仅 proprio / future + proprio + phase / 加 WMA 教师。

### 5.4 双臂协作消融

- 任务：FoldTowel、PackBag、ToolboxStorage、OrganizeBookshelf 等双手任务。
- 对照：独立腕 / cross-arm attention / + role token / + role-swap augmentation。
- 通过线：双手任务 ≥1pp 提升；单手任务下降 ≤1pp；否则门控置零。

### 5.5 延迟与 token 预算

- 预算：100%/75%/50%/25% token；4/3/2 路相机；chunk 1/4/8。
- 指标：p50/p95、成功率、动作平滑度；对比 VLA-ACL [S42]、APS-VLA [S43]、ActPrune [S44]、SAPrune [S45]。
- 通过线：50% token 成功率下降 ≤1pp；p95 满足 chunk 预算；否则降相机/分辨率。

### 5.6 官方与 shadow 评测

- 官方：32 任务 × 5 轴 × 2 次 = 320 trials；记录成功率、步骤分、每轴成功率、非法动作数、p50/p95。
- 本地 shadow：用 §4.3 扰动基准 + MID-VLA FIH 做筛选，不替代官方。
- 统计：每任务 10 次方差大，用 bootstrap 置信区间；主指标是**最差轴**与**最差实例**，不是平均值。

### 5.7 消融矩阵

| 消融 | 比较 | 验证假设 |
|---|---|---|
| 编码器 | baseline / naive invariant / PRCE / PRCE w/o phase router | H2 |
| 等变损失 | 无 / 有 | H2 |
| future head | 无 / 有 / WMA 教师 | H3 |
| 双臂 | 独立 / cross-arm / +role / +swap | H4 |
| 实例 | 无增强 / 模拟实例 / identity-free vs robot-ID | H5 |
| 数据 | episode-uniform / frame-uniform / task-equal / +phase / +axis | 配比 |
| 相机/chunk | 4/3/2 路；1/4/8 | 延迟 |
| 基座 | WLA / π0.5 / GR00T / MolmoAct2 | 泛化 |

### 5.8 淘汰标准（kill criteria）

- 视角/实例扰动方差 <2pp：PRCE 降级为鲁棒性模块，主押注转 H3（surprise）。
- naive invariant 不在接触任务上变差：H2 不成立，退回简单 CCA，不写「相位条件」主张。
- 接触 surprise AUROC <0.7：不触发重试/伺服，只做辅助表征。
- 双臂增益 <1pp 或单手下降 >1pp：门控置零。
- 50% token 成功率下降 >2pp：提高预算或放弃 token 路由。
- 阶段 F1 <0.7：退回规则调度；不把错误阶段喂给路由器。
- p95 超 chunk 预算且降级无效：减相机/分辨率/换小基座；不提交不稳定服务。
- 官方前 64 次 trial 出现非法动作：暂停提交，修接口与动作裁剪。

## 6. 创新点清单（持续迭代，按赔率排序）

### P1. 相位条件的规范化视觉消息（PRCE + CVM）——主押注

- **动机**：腕部视角/实例/背景是官方 5 轴与隐藏第六轴的一阶误差源；接触末段需要几何等变，而不是无条件不变。
- **与现有差异**：WARP 做 view-specific MoE、VersaCam 做 camera-configurable tokens、CHORUS 做 robot-ID conditioning；PRCE 做**相位条件的不变/等变分解**，identity-free，且把消息 schema 作为论文单位 [S33][S37][S39]。
- **技术可行性**：高。冻结 VLM + 轻量 CCA/router/future；用现有 32 任务视频构造视角/背景/实例扰动；不需要额外机器人。
- **所需资源**：32 任务数据；2×A100 或 4×4090 训 adapter（1–2 天）；1×H100/4090 推理；本地 G1 或双工位做最终确认。
- **落地步骤**：(1) 建 §4.3 扰动基准与 episode 级 split；(2) 训 `L_inv`/`L_eq` 的 CCA；(3) 加 phase router（先规则后学习）；(4) 测最差实例/接触探针；(5) 与 WARP/VersaCam/CHORUS 基线对比；(6) 消融负结果。
- **风险**：官方实例差异小；等变损失拖慢收敛；相位错误导致错商空间。缓解：先测方差；λ3 从 0.1 起；F1 门控 + 规则回退。

### P2. 腕部 future surprise：无触觉接触传感器

- **动机**：UniBot 不提供力觉/触觉；接触起始、滑移、卡住是长尾失败的主因。
- **与现有差异**：W²-VLA/WVP 用未来腕部预测**改进行动** [S34][S35]；本点用预测误差**检测接触/滑移并触发重试**，不需要额外标签，也不把视频生成放在推理路径。
- **技术可行性**：中高。future head 是轻量 latent predictor；视频数据已有；接触标签可用夹爪电流/EE 偏差弱标注。
- **所需资源**：视频与动作数据；1×A100 训 future head；5 个接触任务的标注/弱标注。
- **落地步骤**：(1) 训 action-conditioned wrist latent predictor；(2) 用训练集分位数校准 surprise；(3) 在 5 任务上算 AUROC；(4) 接伺服增益/重试；(5) 与 proprio-only 基线对比。
- **风险**：遮挡/背景运动混淆；跨任务阈值漂移。缓解：phase + 夹爪电流 + EE 偏差共信号；按任务/相位归一化；AUROC 不达标只做表征。

### P3. 双臂角色 token + cross-arm attention

- **动机**：G1 的双手任务需要两只手腕互补；一只手腕遮挡时，另一只可能看得到接触。
- **与现有差异**：现有 VLA 多把双腕当并行输入；本点显式建模 leader/follower/hold/act 角色，并用角色交换增强，属于「同体协作」而非机间协作。
- **技术可行性**：高。cross-attention + role token 是轻量模块；角色可由运动/夹爪事件弱标注。
- **所需资源**：现有数据；无需额外机器人；主要成本是消融实验。
- **落地步骤**：(1) 识别双手任务与角色弱标签；(2) 加 cross-arm attention + gate；(3) 对称任务角色交换/镜像增强；(4) 双手/单手消融。
- **风险**：角色 token 过拟合数据偏差；单手任务被拖累。缓解：gate 初始化近 0；单手任务门控关闭；角色交换增强。

### P4. 舰队一致性基准（隐藏第六轴）

- **动机**：官方 5 轴没有机器人实例/相机安装轴；评测用 N 台 G1，这是真实存在的分布偏移。
- **与现有差异**：CHORUS 用 robot-ID 做多 embodiment 协作 [S39]；本点把「同构舰队的实例差异」作为评测轴，比较 identity-free canonicalization 与 ID conditioning，并报告最差实例。
- **技术可行性**：高（模拟）+ 中（真实双工位）。相机外参/裁剪/背景扰动可直接从现有数据构造。
- **所需资源**：本地相机/工位；若有两台 G1 更好；无额外数据。
- **落地步骤**：(1) 定义实例扰动分布；(2) 训练/验证 split 按实例；(3) 比较 baseline/WARP/CHORUS/PRCE；(4) 报告最差实例与 gap；(5) 发布 benchmark。
- **风险**：模拟扰动与真实舰队不符；实例差异太小。缓解：至少两套物理工位确认；若差异小，作为诊断章节而非主贡献。

### P5. PAM-lite：任务等权 + 阶段回火 + 轴缺口重加权

- **动机**：帧均匀与 episode 均匀都不是「最差 task×axis 最优」；接触阶段与最差轴需要更高权重。
- **与现有差异**：相比上一轮的复杂公式，本点只保留三个旋钮；相比任务均衡采样，本点显式优化最差轴。
- **技术可行性**：高。只需 sampler 与代理组标签。
- **所需资源**：阶段标签 + 扰动代理组；CPU 级采样成本。
- **落地步骤**：(1) 任务等权；(2) 接触阶段 ×1.5–2；(3) 轴 gap 权重 clip；(4) 与 episode/frame uniform 对比。
- **风险**：阶段标签错误放大采样偏差；外部数据负迁移。缓解：F1 门控；exchange-rate gate；权重 clip。

### P6. 相位门控的腕部伺服残差

- **动机**：接触末段需要局部闭环，但远程 API 的 chunk 让全程闭环不现实。
- **与现有差异**：不另起 DINOv2 伺服器；用 PRCE 的 `z_eq` + 4D 目标生成残差，只在接触阶段、置信度高时叠加，幅度裁剪。
- **技术可行性**：中。需要腕部目标关键帧/4D 坐标与标定；可先用经典 IBVS 兜底。
- **所需资源**：腕部图像、EE pose、演示关键帧；本地 G1 验证。
- **落地步骤**：(1) 从演示/rubric 取当前步目标；(2) 训残差头或经典 IBVS；(3) 相位/置信度门控；(4) A/B 测试。
- **风险**：与 VLA 冲突、抖动；延迟使伺服名存实亡。缓解：幅度裁剪、低通、低置信回退；chunk=4 边界伺服。

### 已修剪（本轮不做）

- 字面意义的机间通信/集中式多机器人协作：单机器人 episode，不计分，可能违反单模型规则。
- 独立 DINOv2 伺服器/第二个 VLM：单模型约束；改为 PRCE 内部 `z_eq`。
- 32 个 task-specific head/plan：用语言 + 阶段 token 条件化。
- 复杂数据配比公式与 94 边界全人工审计：先自动分割 + 20% 抽审。
- 排行榜传闻作为 baseline：官方未发布。

## 7. 风险与缓解

| 编号 | 风险 | 概率/影响 | 缓解 | 触发信号 |
|---|---|---|---|---|
| R1 | 官方视角/实例差异小，PRCE 收益缩水 | 中/高 | 先测方差；<2pp 则降级为鲁棒模块，主押注转 surprise | 扰动曲线平坦 |
| R2 | 等变损失与不变损失冲突，训练不稳 | 中/高 | 分离 `z_inv`/`z_eq`；λ3 从 0.1 起；梯度裁剪；先训 CCA 再联合 | 接触探针下降；loss 震荡 |
| R3 | 相位错误导致错商空间 | 高/高 | F1 门控；规则调度回退；低置信不用 `z_eq` | F1 <0.7；接触阶段误判 |
| R4 | surprise 被遮挡/背景运动混淆 | 高/中 | 相位 + 夹爪电流 + EE 偏差共信号；分任务归一化；AUROC 门控 | 误报率高；重试无效 |
| R5 | 双臂模块拖累单手任务 | 中/中 | gate 初始化近 0；单手任务关闭；角色交换增强 | 单手任务下降 >1pp |
| R6 | token 路由不降上行带宽 | 高/中 | 明确它降服务端计算/延迟；上行带宽靠固定相机/分辨率 | p95 未降；误以为省带宽 |
| R7 | 单模型规则解释风险 | 中/高 | 共享 backbone；辅助头可蒸馏/推理移除；一个 checkpoint | 组织方规则更新 |
| R8 | 舰队模拟与真实不符 | 高/中 | 至少两套物理工位；报告模拟 vs 真实 gap | 模拟提升真机不升 |
| R9 | 数据泄漏/扰动泄漏 | 中/高 | episode 级 split；扰动种子隔离；测试集不调参 | 验证集异常高 |
| R10 | 榜单未发布导致选型误判 | 高/中 | 只信官方/FIH；用 held-out 与最差轴；不引用传闻 | 引用未证实排名 |

## 8. 与现有工作的差异

| 工作 | 已证明 | 与 CVM-VLA 的区别 |
|---|---|---|
| WARP-VLA [S33] | 腕部视角扰动下 π0.5 39.2%→78.3%；view-specific MoE；无外参 | WARP 做视角不变；CVM 做**相位条件的不变/等变分解**，并加接触 surprise 与舰队最差实例 |
| VersaCamVLA [S37] | 可变相机数/位姿的统一 scene token | VersaCam 解决「相机配置可变」；CVM 解决「同一配置下 nuisance 与接触几何的冲突」，并把消息 schema 作为论文单位 |
| W²-VLA [S35] | 未来腕部 latent 提升细粒度/接触任务；>80Hz | W² 用 future 改进行动；CVM 用 future 误差做接触/滑移检测与重试，推理不生成视频 |
| WVP [S34] | 腕部视频扩散策略；跨 embodiment 零样本 >50% | WVP 是策略本身；CVM 把腕部预测当辅助信号，主策略仍是 VLA，满足单模型/低延迟 |
| WiTac [S38] | 腕部视觉+触觉融合；+28.8%/+15.0% | UniBot 无触觉；CVM 用腕部 future surprise 做视觉替代，并用共信号降误报 |
| CHORUS [S39] | 一个 VLA + robot-identifying prompt 做多 embodiment 协作 | CHORUS 需要机器人 ID 且面向协作；CVM 面向同构 G1 舰队的**实例不变**，假设 identity-free 在未见实例更好 |
| FR-VLA [S36] | 力相关性门控 + 相位头用于接触任务 | FR 依赖力/力矩；CVM 无力觉，用腕部 surprise + 相位门控 |
| MAWAM [S40] / 多智能体 VLA RFT [S41] | 跨智能体注意力/强化微调提升多机协作 | 多机协作不在 UniBot 计分内；CVM 只借 cross-arm attention 做**同体双臂**协作，明确不做机间通信 |
| MID-VLA（上一轮） | 契约 `C=(Σ,T,Q,L)`、可微消息总线、FIH | MID-VLA 解决「消息怎么到」；CVM 解决「消息里装什么」，两者是 payload 与 carrier 的关系 |
| PASS-VLA（上上轮） | 阶段坐标系、最差轴配比、腕部伺服 | PASS 把阶段当共同坐标；CVM 把阶段降为路由变量，把视觉编码器升为主贡献 |
| VLA-ACL [S42] / APS-VLA [S43] / ActPrune [S44] | 动作一致 token 剪枝、动作引导剪枝、几何先验剪枝 | 它们做通用加速；CVM 的 router 由**语义相位**驱动，且与不变/等变损失联合训练，服务于接触精度而非单纯加速 |

## 9. 来源与检索日期

### 9.1 赛题、数据与官方接口

| 编号 | 来源 | 链接 | 检索日期 | 用途/备注 |
|---|---|---|---|---|
| S1 | UniBot 官方站 | https://unibot.unitree.com/ | 2026-12-02 | 赛事入口、平台、N 机评测愿景 |
| S2 | 任务页 | https://unibot.unitree.com/challenges.html | 2026-12-02 | 32 任务、32,000 episodes、169h；本轮为搜索快照 |
| S3 | 任务 info 示例 | https://unibot.unitree.com/tasks_v2/fold_towel/info.json | 2026-12-02 | 上轮抓取；本轮站点反爬未能重抓 |
| S4 | 参赛手册（中文） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 2026-12-02 | 5 轴、180s、排名；上轮只读到 2.2，待复核 |
| S5 | 参赛手册（英文） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 2026-12-02 | 交叉核对；可能截断 |
| S6 | 提交模板 README | https://github.com/unitreerobotics/unibot_submission | 2026-12-02 | policy 接口、观测/动作、chunk、token、N 端口；本轮复核 |
| S7 | HF 数据集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-02 | 32 数据集；本轮复核集合 |
| S8 | HF HangCup 数据 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-02 | LeRobot v3.0、4 相机、30fps、state/action；viewer 44 行是预览 |
| S9 | 排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-02 | 显示 Coming Soon；本轮 curl 仅得反爬占位壳；不作事实 |
| S10 | 数据利用率定律 | https://openaccess.thecvf.com/content/CVPR2026F/papers/Shi_Teleoperation_Simulation_or_Human_Video_Data_Utilization_Law_for_Robot_CVPRF_2026_paper.pdf | 2026-12-02 | 8:1 仿真/遥操作、人类视频负迁移量级 |
| S48 | HF 逐任务 info.json | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/info.json 等 | 2026-12-02 | 本轮复核 HangCup 1,043/194,564；ColorArrangement 1,533/625,771；PaperCupStacking 969/402,646；ToolboxStorage 1,064/1,199,136；FoldTowel 1,053/814,363 |
| S49 | 赛事报道（新浪/凤凰/什么值得买） | https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml ；https://tech.ifeng.com/c/8ueO0H1KMK7 ；https://post.smzdm.com/p/aom7nmp7/ | 2026-12-02 | 32 任务、32,000 episodes、169h、5 轴、单一策略；二手来源，仅作交叉核对 |

### 9.2 上一轮与 MID-VLA 方法来源（保留）

| 编号 | 来源 | 链接 | 用途 |
|---|---|---|---|
| S11 | WM-VS | https://arxiv.org/abs/2609.20892 | DINOv2 4D servo、progress-aligned 闭环 |
| S12 | VGM-VS | https://arxiv.org/abs/2609.28312 | 30Hz PBVS、USB-C/RAM 插入、亚毫米 |
| S13 | PAMAE | https://arxiv.org/abs/2606.27144 | phase-aware MoE |
| S14 | Move-Then-Operate | https://arxiv.org/abs/2604.23620 | move/operate 双专家 |
| S15 | RePlan-VLA | https://arxiv.org/abs/2611.23843 | 外部进度 VLM 重规划 |
| S16 | SARI | https://arxiv.org/abs/2610.02804 | phase-split sim-real 共训 |
| S17 | UnifoLM-WLA-1.0 | https://github.com/unitreerobotics/unifolm-wla | 6B、G1、约 2,500h、Apache-2.0、微调代码 |
| S18 | MolmoAct 2 | https://allenai.org/blog/molmoact2 | 开放 action reasoning 基座；备选 |
| S19 | DEED | https://arxiv.org/abs/2610.40430 | 演示扩展 + 分层采样 |
| S20–S32 | MID-VLA 中间件/延迟来源 | DASH https://arxiv.org/html/2611.11854v2 ；PACT-VLA https://arxiv.org/html/2610.28019 ；RAVEL https://arxiv.org/html/2609.34170v2 ；ACNet https://arxiv.org/html/2606.25985v1 ；VLA-HWBench https://arxiv.org/html/2610.34717v2 ；TMD https://arxiv.org/html/2610.09566v1 ；DisDP https://rlj.cs.umass.edu/2025/papers/RLJ_RLC_2025_132.pdf ；ROS QoS https://docs.ros.org/en/rolling/ROS-Framework/interfaces/topics/About-Quality-of-Service-Settings.html ；DynamicVLA https://arxiv.org/html/2601.22153v2 | 契约、时龄、降级、延迟预算；本轮只复用结论，不重复展开 |

### 9.3 本轮新增：视觉编码器、腕部预测、多机一致性、token 压缩

| 编号 | 来源 | 链接 | 检索日期 | 用途/关键数字 |
|---|---|---|---|---|
| S33 | WARP-VLA | https://arxiv.org/abs/2610.11508 | 2026-12-02 | 腕部视角扰动；π0.5 39.2%→78.3%（LIBERO）；view-specific MoE；无外参 |
| S34 | WVP | https://arxiv.org/abs/2611.31079 | 2026-12-02 | 腕部视频扩散策略；跨 Franka/PiPER-X/Galaxea 零样本 >50% |
| S35 | W²-VLA | https://arxiv.org/abs/2608.05369 | 2026-12-02 | 未来腕部 latent；LIBERO/LIBERO-Plus/RoboTwin；>80Hz |
| S36 | FR-VLA | https://arxiv.org/abs/2610.25981 | 2026-12-02 | 力相关性门控 + 相位头；接触任务 |
| S37 | VersaCamVLA | https://arxiv.org/abs/2610.12451 | 2026-12-02 | 可变相机数/位姿的 scene token |
| S38 | WiTac | https://arxiv.org/abs/2611.21057 | 2026-12-02 | 腕部视觉+触觉；GR00T +28.8%、π0.5 +15.0%；约 300h 预训练 |
| S39 | CHORUS | https://arxiv.org/abs/2606.12352 | 2026-12-02 | 一个 VLA + robot-identifying prompt；多 embodiment 协作；+64pp |
| S40 | MAWAM | https://arxiv.org/abs/2611.25105 | 2026-12-02 | 多智能体 world-action；67.8% 真机；+18.9pp vs MA-VLA |
| S41 | Cooperative Multi-Agent VLA RFT | https://arxiv.org/abs/2609.36588 | 2026-12-02 | 多机 VLA 强化微调；+23.1%/+16.4%/+44% |
| S42 | VLA-ACL | https://arxiv.org/abs/2610.08133 | 2026-12-02 | 动作一致 token 剪枝；87.5% token、1.5× |
| S43 | APS-VLA | https://arxiv.org/abs/2611.13030 | 2026-12-02 | 动作引导剪枝；137.25→93.25ms；61% vs 60% |
| S44 | ActPrune | https://arxiv.org/abs/2611.08827 | 2026-12-02 | 几何先验动作剪枝；1.61×、59.5% FLOPs |
| S45 | SAPrune | https://arxiv.org/abs/2610.05273 | 2026-12-02 | 阶段感知 token 剪枝；1.608× |
| S46 | ADP | https://proceedings.iclr.cc/paper_files/paper/2026/file/1223ca2b14513106ad55db6a537337f9-Paper-Conference.pdf | 2026-12-02 | 动作动态剪枝；1.35× |
| S47 | UnifoLM-WMA-0 | https://github.com/unitreerobotics/unifolm-world-model-action | 2026-12-02 | 世界模型；视频预测/仿真/策略增强；训练期教师候选 |

**来源限制**：
- 赛题站点本轮 curl 返回 HTTP 567 + 反爬占位壳，S2/S3/S9 主要依赖搜索快照与上轮记录；官方 stub 复核前，5 轴×2、180s、94 步、12/12/8 均标「待复核」。
- 排行榜未发布；「榜首<30%」未证实，不用于 baseline。
- HF viewer 的 44 行是预览；以 `meta/info.json` 的 `total_episodes`/`total_frames` 为准。
- WARP/W²/WVP/WiTac 的数字均来自各自论文/摘要，不是 UniBot 官方成绩；用于机制与量级论证，不用于跨基准排名。

## 10. 本轮结论与下一步

本轮把论文主张从「阶段坐标系」和「消息总线」进一步收缩到一个可证伪的表示命题：**视觉编码器对部署 nuisance 的不变性必须按接触相位条件化；无条件不变性会吃掉接触几何。** 方法上，PRCE 用 CCA + `z_inv`/`z_eq` 分解 + phase router + wrist future surprise，输出 CVM 视觉消息，接到 MID-VLA 的契约总线上；评测上，把「舰队最差实例」作为隐藏第六轴，与官方 5 轴一起报告。

**最值得押注**：P1（PRCE/CVM）+ P2（wrist surprise）。P1 直接攻击视角/实例/接触三重瓶颈，且与 WARP/VersaCam/CHORUS 有清晰差异；P2 用无触觉方式补接触检测，失败也有辅助表征价值。P3/P4/P5/P6 是支撑与消融，不单独作为主贡献。

**下一步（可执行清单）**：

1. 用 HF `meta/info.json` 与官方 stub 建 §4.3 扰动基准；先测 view/instance 方差，决定 P1 是否主押注。
2. 在 UnifoLM-WLA-1.0-Base 上冻结 VLM，训 CCA 的 `L_inv`/`L_eq`；用线性探针验证「naive invariant 伤接触」的负结果。
3. 训 wrist future head，在 5 个接触任务上算 AUROC；不达标就只做辅助表征。
4. 加 phase router（先规则后学习）与 cross-arm gate；做双手/单手消融。
5. 用 MID-VLA FIH 测 p95、丢相机、延迟、schema 扰动；再决定提交配置（3 路 240×320 或 4 路 180×240）。
6. 官方提交后按轴/按实例报告，不用平均值掩盖最差轴。

**一句话**：当前最值得押注的是「相位条件的规范化视觉消息」——对舰队/视角/背景不变、对接触几何等变，并用腕部预测惊讶度补上无触觉接触信号；它比再堆一个更大的 VLA 更可能同时提升最差泛化轴与接触步分。
<!-- ARTIFACT:END -->
