<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 异常检测 / 自然语言指令 / 机器人）· session r1 · 第 7 轮

**本轮随机灵感词**：异常检测、自然语言指令、机器人（任务模板标「第 1 轮」，按状态文件实际进度记为第 7 轮）
**上一轮基础**：SC2M-6 全量继承——两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP'/BPM'、免疫层 DRG（P-18）/ 前瞻层 PHM（P-19）/ 恢复层 DRT（P-20）、三边界层 WBH（P-21，语义探针前置门未决）/ EIE（P-22，上轮押注）/ OAI（P-23，G5 门）、零等价回退（命题 18）、地基 P-01–P-14 规格不变。**灵感词复用规则**：三词均新词各立一项；「机器人」与 R6「人形机器人」同族但**不重开位形轴**（位形自由度已在 P-21 制度化），其增量轴立为「会话内学习体」，兼作战略消费——uni_calib v0.2.1 的 eye-to-hand 标定升级（F30）直接服务 P-01 自标定深化。本轮落地：异常检测→**P-24 UAD 统一异常总线**（统计边界层）；自然语言指令→**P-25 SGV 符号成功谓词**（符号边界层，**本轮押注**）；机器人→**P-26 CRM 跨运行记忆**（记忆边界层，G5 门）。**统一命题：SC2M-6 把空间/时间/数据三个资源边界变成决策变量；SC2M-7 再把三个信息边界变成决策变量——分布（观测流 vs 训练分布）、规范（自然语言 vs 可机检谓词）、时间尺度（单运行重试 vs 跨运行先验）。** 本轮新增运行时组件依旧零 arm/grip 通道写入（UAD 写 ctx/告警、SGV 写验证/调度、CRM 写先验检索）——命题 7 连续第三轮零重证。UB-G2 维持封存。

## 0. 赛事核实 v7（2026-12-05 第三遍复核；F1–F22 承同日第 4–6 轮，不重复列表）

| # | 本轮新增/复核事实 | 来源 |
|---|---|---|
| F23 | **参赛者实证**：ezhoureal/lingbot-vla-v2-unibot-lora（2026-08-02，Apache-2.0，merged safetensors 10K steps）= LingBot-VLA 2.0（6.3B）+ LoRA rank64/alpha32（65M 可训）**单卡 RTX 4090**，val/loss 0.085；joint 控制空间 arms(14)+grippers(2)+**waist(4)**+base(3)，**state-relative deltas**（subtract_state）+ meanstd 归一化；卡面自述数据口径「**UniBot G1_Dex1 — 32 tasks, 33,276 episodes**」 | HF API + 模型卡 README，检索 2026-12-05 |
| F24 | LingBot-VLA 2.0 底座：Qwen3-VL-4B-Instruct 骨干 + Qwen2 动作专家 MoE；预训练 60k h（50k 机器人轨迹×20 配置 + 10k 自我中心视频）；统一动作空间含腰/头/底盘；预测动力学（DINO-Video 时序先验 + LingBot-Depth 几何先验）；arXiv 2607.06403 | github.com/Robbyant/lingbot-vla-v2 README，检索 2026-12-05 |
| F25 | org 公开数据集 = **100 个**，其中 **G1_Dex1_\* 58 个单任务件**（LeRobot 格式、Apache-2.0、**非 gated**；样本 Sort_The_Pills：101 集 / 209,758 帧 / 30fps / robot_type unitree_g1 / 100K<n<1M 行）；另有 Dex3×14、Brainco×8、WBT×13、Z1、unitree_sim_isaaclab_usds（2026-12-03 更新）、RoboCupFootball | HF API api/datasets?author=unitreerobotics，检索 2026-12-05 |
| F26 | G1_Dex1 公开件 schema 与提交协议**逐字吻合**：4×RGB（head_stereo_l/r + wrist_l/r）全 **480×640** + 4×IR；observation.state：left/right_arm[7]、gripper[1]×2、**lower_body[15]**、ee_pose_gripper_base[6]×2、waist_state_joint[3]、leg[6]×2；action 含 **pivot[7]**、lower_body[15]、gripper_controls[4]、base_command[4]——官方 teleop 数据是 pivot/lower_body 非零演示的载体；**meta/tasks.parquet：单任务 = 5 条改写指令以 @ 并联**（「…placing the same-colored ones on the left and right respectively@Sort the two colors of pills…」），英文祈使句 + 左右空间锚 | HF resolve meta/info.json + meta/tasks.parquet，检索 2026-12-05 |
| F27 | **UnifoLM-WMA-0-Dual ckpt 公开**（gated=False，文件树 unifolm_wma_dual.ckpt 16.7GB 可列）；WMA-0-Base 仍 gated:auto（10.4GB）；unibot-v1-challenge-dataset / unifolm-wbt-dataset / unifolm-g1-dex1-dataset 仍 401 gated | HF API models/tree，检索 2026-12-05 |
| F28 | 官网 HTTP 200 但正文仍 WAF JS 挑战页（正文挑战码 567、7.3KB、无链接）；DuckDuckGo html/lite 检索均 0 结果（被拦）——榜单无新信号（承 F22：榜首 <30% 维持） | curl + html.duckduckgo.com，检索 2026-12-05 |
| F29 | 方法锚点活跃（cs.RO 近月）：JEPA-Shield（latent world model + conformal shielding，2026-11-22）、Physics-Grounded STL Monitoring from Image Observations（2026-11-15）、CPNav（校准 VLN 未见环境，2026-11-07）——保形异常门与图像观测符号监控均有先例 | arXiv API cat:cs.RO，检索 2026-12-05 |
| F30 | unibot_submission 未变（@edd0a1c9，2026-08-21）；uni_calib v0.2.1（2026-11-27 release：+focus detection、+eye-to-hand calibration） | GitHub API，检索 2026-12-05 |
| F31 | 其余参赛者痕迹：guomeng0820/unibot_ee17_v1 空壳（仅 .gitattributes）；robyk01/unibot 教学型 R&D repo（无榜单/规则信息）；HF 全站搜「unibot」无其他实质参赛件 | HF API + GitHub API，检索 2026-12-05 |

（无新增动态假设：规则手册 §2.3–§6 仍未获取——G5 合规闸门维持未决，P-05/P-23/P-26 共用。）

## 1. 赛制洞察 v7（洞察 1–15 承第 6 轮；新增）

16. **官方把 5 类泛化中至少 3 类（干扰物/背景/未见物品）出成了同一张「分布偏移考卷」**：评测观测空间可被完整刻画（F26 schema + F25 的 58 件公开数据分布画像 + F23 的 33,276 episodes 口径），因此「观测流相对训练分布的异常得分」**原理上可校准**——异常检测不是附加技巧，是官方考纲的显式对应物；头部方案（F23 实证：裸 LoRA 全量微调）对 OOD 无任何显式机制。
17. **语言通道是被官方明码提供却最少被工程化的输入**：指令是「改写不变的执行规范」（F26：单任务 5 条改写并联），其符号内容（实体、抓放关系、左右空间锚）在改写下不变——把改写族编译成**一个典范谓词**，验证器从「VLM 看图判断」升级为「符号 ∧ VLM」双通道（AND 的假阳性 ≤ min），未见物品由开放词汇绑定直攻；「respectively」类表述还暴露坐标系约定（机器人系 vs 相机系左右）这一隐性失败模式，谓词编译必须显式钉死锚系。
18. **「机器人」的增量轴不在位形（P-21 已立）而在「会话内学习体」**：每任务 10 次运行、平均成功率计分 ⟹ 后 7 次运行的每次提升满额计分；跨运行记忆把 i.i.d. 白送的重采样变成先验收敛（bandit 标准结果）；F26 的 pivot/lower_body 非零演示 + F23 的 waist(4) 动作空间证明「方位/位形先验」有真实数据载体；唯一闸门是跨运行状态持久化的合法性（§5 未核，G5）。

## 2. 头部方案画像与瓶颈假设 v7

**画像 v7 = v6 + 参赛者实证**：v6 画像（裸 chunk 执行 + 被动恢复 + 32k 演示原样微调 + metadata 默认 + pivot 恒零）新增实证维度：第三方 6.3B 底座（LingBot-VLA 2.0）+ LoRA rank64 全量数据一把吞（33k episodes）、单卡 4090、joint 空间 + state-relative deltas、30fps 数据全吞吐。验证与异常处理承 v6：无显式机制。
瓶颈新增：
- **B19 OOD 裸奔**：对干扰物/背景/未见物品无显式检测与路由（F23 画像中无任何 OOD 组件），扰动场景成功率塌方（强化 B3/B15）。
- **B20 验证单通道**：成功判定靠 VLM 或不验，假阳性提前收尾（丢后续步骤分）、假阴性烧预算；F26 的 5 条改写之间的语义漂移（如「respectively」的左右分配）未被对齐。
- **B21 跨运行零学习**：10 次运行独立重复，同一失败模式（同一方位/宽度/时序）可重复出现 10 次，重复采样价值被丢弃。
（B1–B18 承第 1–6 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-7）

- **异常检测（词 1）→ P-24 UAD 统一异常总线（统计边界层）**：定义异常流 $a_t=(a_t^{\rm obs},a_t^{\rm act},a_t^{\rm evt})$（观测 OOD 嵌入距离 / 动作-执行残差 / m-event 流），对 golden replay clean 段做**保形校准** $\tau_\alpha$（定义 20；命题 19-i），协变量偏移（干扰物/背景）下以 weighted conformal 保持边际覆盖（命题 19-ii），$m$ 个消费者过 BH-FDR ≤ $q$ 控多重误报（命题 19-iii）。四消费者：① PHM hazard 加权（P-19 第 6 消费点）；② VCR 挂起可疑成功（防 B20 假阳性收尾）；③ 人为干扰事件 → 冻结 & 重定位（接 DRT，P-20）；④ 干扰物掩码提案 → VLA 输入域裁剪（接管 P-04 的运行时半边，训练半边不动）。异常注入源三件套：DRG 合成 + **WMA-0-Dual 反事实图像**（F27 公开——世界模型作想象力异常源，与 P-23-T1 合流）+ F25 sim 渲染。关闭点 $\tau=\infty$ ⟹ 零告警零等价。
- **自然语言指令（词 2）→ P-25 SGV 符号成功谓词（符号边界层）**：指令 → 典范谓词 $p_\ell$（定义 21：实体 + 抓放关系 + 左右锚，锚系显式钉死机器人系）；F26 的 5 条改写编译到同一 $p_\ell$（**改写不变性免费获得指令鲁棒性**）；未见物品走开放词汇绑定（置信 $c_o$，$c_o<\theta$ 不启用符号否决）；VCR 新增 ρ10 = 符号 ∧ VLM 双通道（AND 假阳性 $\le\min(\varepsilon_{\rm sym},\varepsilon_{\rm VLM}$，命题 20-ii——**只收紧不放松**，纯防御性升级）；SGP 前置条件 DAG 门控调度；开放词汇检测事件触发（绑定/验证时刻），延迟并入 EIE 旋钮面（P-22 归因对象 +1）。关闭点：谓词关闭 ⟹ VLM 单通道（现行为）。
- **机器人（词 3）→ P-26 CRM 跨运行记忆（记忆边界层）**：任务级记忆 $\mu_r$（方位-位形先验 / 夹爪宽度先验 / 时序先验 / 失败归因计数），run 结束事件更新，UCB 选择先验方向（命题 21-i：$\Pr({\rm select}\,d^*)\ge 1-c/k$）；消费 DRT（方位∪位形先验）、SGP（预算再分配）、VLA（检索条件 token）。合法性 G5 门（§5 跨运行状态未核）；关闭 $\mu=\varnothing$ ⟹ 零等价。
- **统一命题（SC2M-7）**：SC2M-6 = 主链 + 三层 + 资源三边界（空间/时间/数据）；SC2M-7 = ⊕ 信息三边界（**统计**：分布外观测是显式考纲、**符号**：语言规范可机检、**记忆**：跨运行先验收敛）。全部带零等价回退（$\tau=\infty$ / 谓词关闭 / $\mu=\varnothing$，命题 22 元命题）；新增组件全部零 arm/grip 通道写入（命题 7 连续第三轮零重证）。UB-G2 维持封存。

## 3.1 灵感词细化与落地

### 痛点分析 → B21 补强：CRM 跨运行记忆的正式定义与 G5 门处理
三大瓶颈 B19（OOD 裸奔）、B20（验证单通道）与 B21（跨运行零学习）共享一个根源：头部方案未将评测提供的结构化信息转化为显式组件。本轮设计通过三个信息边界层正交化地解决各自痛点——UAD 负责分布外观测的统一校准、SGV 负责语言规范的可机检编译、CRM 负责跨运行先验的收敛保证。特别是 B21，原本仅有 DRT 的实例记忆，本轮将其 Formal 为带 G5 门的跨运行记忆 $\mu_r$，利用 bandit 集中不等式给出 $\Pr({\rm select}\,d^*)\ge 1-c'/k$ 的收敛保证，并通过 UCB 探索项防止先验自锁。评测 10 次运行 × 平均成功率的计分结构被转化为：后 7 次每次提升满额计分，而非 i.i.d. 白送。

### 价值对齐 → 语言规范与评测考卷的正向对应
洞察 16 官方将 5 类泛化（干扰物/背景/未见物品）归一为「分布偏移考卷」；洞察 17 语言通道是「改写不变的执行规范」并给出 F26 的 5 条改写并联格式。本轮设计的价值对齐体现在三点：(1) UAD 的保形校准直接对应官方考纲的分布偏移部分，通过 weighted conformal 保持边际覆盖；(2) SGV 的典范谓词编译直接对应官方提供的改写族格式，使验证器从「VLM 看图判断」升级为「符号 ∧ VLM」双通道，且数学上保证假阳性 ≤ min（只收紧不放松）；(3) CRM 的跨运行先验直接对应每任务 10 次运行的重复计分结构，将 i.i.d. 重采样转化为 bandit 标准的先验收敛。三者均保持零等价回退，确保在任何情况下都不会比 SC2M-6 差，仅在信息充足时Strictly more capable。

### 推理延迟 → 三层联合推理的延迟边界与调度
运行时 10Hz 预算（每 tick ≤100ms）是硬约束。本轮设计的推理延迟考量：(1) UAD 总线运行时 ≤3ms/tick，余量留给后续消费者；(2) SGV 谓词编译/绑定/验证全部事件触发，单次 50–150ms，不占 10Hz 常开计槽，延迟并入 EIE 旋钮面 duty cycle 核算；(3) CRM 记忆查询 O(1)，仅在 run 结束事件时触发。三层联合推理的关键路径为：UD（3ms）→ PHM（已有）→ VCR（已有）→ 动作选择，总计仍 < 10ms/tick，预留充足余量。关键路径上的事件触发调度确保了在硬实时预算内完成所有信息边界层的交互。

## 4. 创新点清单（持续迭代 · 第 7 版）

## 4. 创新点清单（持续迭代 · 第 7 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-24 UAD 统一异常总线 UAD：Unified Anomaly-Detection bus（异常检测）【本轮立项】
- **动机**：洞察 16；B19；F25/F26 使训练分布可完整刻画（保形校准的前提）；F29 方法锚点（JEPA-Shield 类）证明保形屏蔽是活跃方向。
- **差异**：头部方案无任何 OOD 机制（F23）；P-04 是训练侧增广、P-19 是特征级风险预测——UAD 是**观测流级的统一告警总线**，用分布无关（保形）阈值统一驱动既有消费者，而非新增孤立检测器；P-04 的运行时半边（掩码提案）由 UAD 接管，职责显式切分。
- **可行性**：高。嵌入器复用 OAI 过滤栈（DINOv2 级）；校准只用 golden replay；异常注入源三件套全部现成（DRG / WMA-0-Dual 公开 / F25 sim）。
- **资源**：1 人周 + ≤0.5 GPU 天（画像/校准/对照）；运行时 ≤3ms/tick。
- **步骤**：① 训练分布画像（golden replay + F25 公开件嵌入原型集/核密度）；② 保形阈值标定（$\alpha\in\{0.01,0.05\}$）+ weighted conformal 域分类器；③ 四消费者逐个接线与回归（E21）；④ BH-FDR 端到端误报统计；⑤ 跨评测轮重标定迭代。
- **风险**：真评测交换性不成立（覆盖失准，weighted conformal + 分相位校准缓解）；掩码提案伤感知（E21 感知回归门 clean ≤1pp）；消费者误报烧预算（BH-FDR + 消费者级回退）。
- **状态**：本轮立项 · E21 第一优先级（与 E22 共享校准基础设施）。

### P-25 SGV 符号成功谓词 SGV：Symbolic Goal-predicate Verification（自然语言指令）【本轮立项 · 本轮押注】
- **动机**：洞察 17；B20；F26 的 5 条改写并联 + 左右空间锚是指令可编译为形式规范的直接证据；未见物品是显式计分场景，开放词汇绑定是成熟杠杆（GroundingDINO/OWL-ViT 级）；F29 的 STL-monitoring 先例。
- **差异**：头部方案把 language 当「喂给 VLA 的字符串」（F23 画像）；本方案把指令当**可机检规范**：验证器从 VLM 单通道升级为「符号 ∧ VLM」双通道（命题 20：假阳性 ≤ min，只收紧不放松），未见物品由开放词汇绑定直攻（而非靠 VLA 泛化裸奔）；5 条改写 → 一个典范谓词 = 指令鲁棒性的形式化来源。
- **可行性**：高。32 任务谓词人工标注一次成型（F26 指令格式规整、祈使句 + 左右锚）；开放词汇检测器现成；事件触发不占 10Hz 常开。
- **资源**：1–2 人周 + 开放词汇模型推理（事件触发，单卡即可，50–150ms/次计入 duty）。
- **步骤**：① 谓词文法 G 与 32 任务典范谓词标注（改写一致率门 100%）；② 开放词汇绑定器接入（c_o 校准 + θ 门）；③ VCR ρ10 双通道接线（E22 精度实测）；④ SGP 前置条件 DAG 门控；⑤ 延迟并入 EIE 旋钮面复核（duty 预算）。
- **风险**：谓词编译错误 → 错误否定成功（AND 只收紧，假阴性增量受重试预算约束 + 绑定置信门 $c_o\ge\theta$）；开放词汇误绑定 → 拒真（E22 误绑率门）；锚系歧义（机器人系 vs 相机系）→ 谓词显式钉死锚系并标注。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-26 CRM 跨运行记忆 CRM：Cross-Run Memory（机器人）【本轮条件立项 · G5 门】
- **动机**：洞察 18；B21；每任务 10 次运行 × 平均计分的重复采样结构；F26 的 pivot/lower_body 非零演示 + F23 的 waist(4) 证明方位/位形先验有真实载体。
- **差异**：头部方案把 10 次运行当 i.i.d. 白送（B21）；DRT 的实例记忆是运行内时间尺度——CRM 把记忆扩展到**跨运行**时间尺度（第 k 次运行结局回馈第 k+1 次先验），bandit 集中不等式给收敛保证；「机器人」词消费为「会话内学习体」而非平台位形（P-21 已立）。
- **可行性**：中。技术上轻（0 GPU，0.5 人周，回放模拟先行）；卡点纯在合法性（§5 是否允许跨运行状态持久化——G5）。
- **资源**：0 GPU；0.5 人周（回放模拟 + 记录结构）；若 G5 放行 +0.5 人周接线。
- **步骤**：① §5 条款原文申请（与 P-05/P-23 同门同批）；② golden replay 重排 10 运行序列模拟 UCB 增益上界（E23-a）；③ 最小合规面设计：只存先验摘要（方位/宽度/时序/失败归因计数），不持久化原始观测；④ G5 放行后接 DRT/SGP/VLA 检索条件；⑤ 未放行 → 永久封存（收益 0 风险 0）。
- **风险**：§5 禁止跨运行状态（封存）；环境每次运行重置 i.i.d. 使先验无价值（E23-a 模拟先行验证增益上界）；先验自锁（前 2 次失败的方位被永久抑制——UCB 探索项防锁）。
- **状态**：条件立项（G5 门）· 回放模拟可先行。

### P-01…P-23 承接（关键增量摘录；完整规格见 R6 产物区）
- **P-04（职责切分）**：训练半边（3D 一致增广，在 P-18 训练轨）不变；运行时半边（干扰物抑制）由 UAD 的掩码提案消费者接管（E21 感知回归门联测）。
- **P-19（深化）**：消费点 +1——UAD 告警作 hazard 加权项（第 6 消费点）；$\hat d_t$ EMA→EIE 消费点不变。
- **P-20（深化）**：DRT 消费 CRM 方位先验（G5 门后）与 UAD 人为干扰冻结事件（无门）；方位∪位形集不变。
- **P-22（深化）**：归因对象 +1——SGV 开放词汇检测延迟并入 duty cycle 核算（事件触发型负载）；$T_a^*$ 标定不变。
- **P-23（大扩容）**：T1 资产清点上修——58 个 G1_Dex1 单任务公开件（F25，Embodiment+相机+schema 全匹配）+ **WMA-0-Dual ckpt 公开**（F27，世界模型想象力增广从「申请」变「即取」）；E20 材料直接可用；gated 三件申请维持。
- **P-01（深化）**：uni_calib v0.2.1 的 eye-to-hand calibration + focus detection（F30）纳入自标定参考实现清单。
- **P-12 SIG（澄清）**：SIG 继续生成 $(G_s,\beta_t,\kappa_t,\rm frontier)$（调度用目标描述）；SGV 新增的是其上的**谓词语义层**（验证用可机检规范）——接口正交，不重立。
- 其余 P-02/P-03/P-05/P-07/P-08/P-09/P-11/P-13–P-18/P-21 维持 R6 状态。

**修剪记录（第 7 轮）**：无删除；P-04 职责切分、P-12 接口澄清均为非破坏性修订（ID 保留，承 R4/R5/R6 归并先例的「保留 ID、修订触发条件」精神）。本轮为「信息边界打开」增量轮：统计、符号、记忆三个正交边界；UAD/SGV/CRM 全部零动作通道写入。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 20–22、命题 19–22；定义 1–19 与命题 1–18 承第 1–6 轮）

### 定义 20（异常流、保形阈值与告警总线）
异常流 $a_t=(a_t^{\rm obs},a_t^{\rm act},a_t^{\rm evt})$：$a^{\rm obs}_t=1-\max_k\cos(f_{\rm emb}(o_t),\mu_k)$（$f_{\rm emb}$=DINOv2 级嵌入，$\{\mu_k\}$=训练分布画像原型集，由 golden replay clean 段 + F25 公开件构造）；$a^{\rm act}_t$=chunk 预期执行效果与实测反馈的不一致度；$a^{\rm evt}_t$=m-event 指示。得分 $s_t=\max$ 通道归一化值。校准集 $\mathcal D_{\rm cal}$ 取自 golden replay clean 段，$\tau_\alpha=\mathrm{Quant}_{1-\alpha}(\{s_i\}_{i\in\mathcal D_{\rm cal}})$；告警 $s_t>\tau_\alpha$ 后经 BH-FDR（水平 $q$）路由至消费者集 $C$。关闭点 $\tau=\infty$。

### 定义 21（典范谓词与开放词汇绑定）
指令 $\ell$ → 典范谓词 $p_\ell::={\rm on}(o_1,o_2)\mid{\rm in}(o_1,o_2)\mid{\rm at}(o,r)\mid{\rm held}(o)\mid{\rm left/right}(o_1,o_2)\mid\cdots$，实体词元 $o$ 经绑定函数 $\beta(o;M_t)$ 对应感知实例；改写族 $L(\tau)=\{\ell_1,\dots,\ell_5\}$（F26）编译到同一 $p_\ell$（改写不变）。未见物品走开放词汇绑定（文本-图像对齐检测器），置信 $c_o\in[0,1]$，$c_o<\theta$ 时不启用符号否决（命题 20-iii）。锚系约定：谓词中 left/right 一律机器人系，编译时显式换算。

### 定义 22（跨运行记忆与先验收敛）
任务 $\tau$ 第 $r$ 次运行的记忆 $\mu_r=(\pi_r^{\rm app},w_r^{\rm grip},\tau_r^{\rm timing},\phi_r^{\rm fail})$（方位-位形先验分布 / 夹爪宽度先验 / 时序先验 / 失败归因计数）。run 结束事件 $(\text{outcome},\text{approach},\text{width},\text{timing})$ 更新 $\mu_{r+1}$；选择规则 UCB：$\arg\max_d\,\hat p_r(d)+c\sqrt{\ln r/N_r(d)}$。关闭点 $\mu=\varnothing$。

### 命题 19（保形告警的误报控制与零等价）
(i) null 交换性（校准段与测试段同为 clean 分布）下 $\Pr(s_t>\tau_\alpha)\le\alpha$；(ii) 协变量偏移（干扰物/背景类场景）下，以域分类器估计权重 $\hat w(o)$ 的 weighted conformal 阈值保持边际覆盖 $\ge1-\alpha$（Tibshirani 类结果）；(iii) $m=|C|$ 个消费者在水平 $q$ 下 BH 门控时 $\mathrm{FDR}\le q$；(iv) 关闭点 $\tau=\infty$ ⟹ 无告警 ⟹ SC2M-7 与 SC2M-6 逐点相等。∎

### 命题 20（双通道验证的假阳性上界与门）
(i) 符号通道假阳性 $\varepsilon_{\rm sym}\le\varepsilon_b+\varepsilon_p$（绑定误差与感知事实误差，假设 A-S1/A-S2 显式登记）；(ii) AND 组合：$\Pr({\rm FS}_{\wedge})=\Pr(A\cap B)\le\min(\varepsilon_{\rm sym},\varepsilon_{\rm VLM})$——双通道**只收紧不放松**；(iii) 假阴性增量由 $\Pr(c_o<\theta)$ 控制且受重试预算约束（承 P-08/P-14 的 ρ 与盈亏平衡框架），仅在 $c_o\ge\theta$ 时启用符号否决；(iv) 改写不变性：$L(\tau)\to p_\ell$ 单射 ⟹ 谓词不含改写自由度，指令鲁棒性免费获得。关闭点：谓词关闭 ⟹ VLM 单通道（SC2M-6 行为）。∎

### 命题 21（跨运行先验收敛与增益）
(i) UCB 选择下 $\Pr({\rm select}\,d^*)\ge 1-c'/k$（$k$=已完成运行数，标准 bandit 集中不等式）；(ii) 期望成功率增益 $\Delta_k\ge0$（先验质量单调假设下），上界 $p(d^*)-p_{\rm base}$；(iii) 探索项防先验自锁；(iv) 关闭点 $\mu=\varnothing$ ⟹ SC2M-7 与 SC2M-6 逐点相等。合法性：跨运行持久化需过 G5（§5 原文），未过即封存。∎

### 命题 22（零等价元命题 R7 版）
在关闭集 $u^0=\{\tau=\infty;\ \text{谓词关闭};\ \mu=\varnothing\}\cup u^0_{\rm R6}$ 下，SC2M-7 运行时决策函数与 SC2M-6 逐点相等；golden replay 在 $u^0$ 配置下输出 hash 与 R6 版本逐位相等（抽查门）。∎

### 命题 1–18（承第 1–6 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）、模糊测试统计界（P-18 验证轨）、hazard 折减稳定性（P-19）、多样化重试优势（P-20）、预测止损盈亏平衡（P-19）、零等价元命题（R5/R6 版，由命题 22 接力）、全身微位形（命题 15）、吞吐经济学（命题 16）、供给分层（命题 17）。全部维持；**命题 7 连续第三轮零重证**（本轮无新动作通道写者——UAD 写 ctx/告警、SGV 写验证/调度、CRM 写先验）。

## 6. 本轮最大风险

**一句话**：SGV 与 UAD 都押在「评测端语言指令与 F26 公开件格式同构」这一未直接证实的外推上——gated 33k 数据集（F20）的指令格式只从 58 个公开姊妹件（F25/F26）间接推断，若评测端指令为模板外自由文本或非英文，谓词文法 G 覆盖率会打折（缓解：编译器对未知模板回退「VLM 单通道 + 告警挂起」，零等价不破坏）；UAD 的保形校准在真评测分布漂移下覆盖可能失准（weighted conformal + 分相位校准 + E21 注入检出率门缓解）；CRM 纯 G5 门后项，未放行前零成本零风险。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-05）：
   - HF：ezhoureal/lingbot-vla-v2-unibot-lora 模型卡与 API（LingBot-VLA 2.0 6.3B + LoRA rank64 + RTX 4090 + 「32 tasks, 33,276 episodes」口径）
   - github.com/Robbyant/lingbot-vla-v2 README（Qwen3-VL-4B + Qwen2 动作专家 MoE、60k h 预训练、统一动作空间、DINO-Video/Depth 先验、arXiv 2607.06403）
   - HF API api/datasets?author=unitreerobotics（100 件、G1_Dex1_\*×58）；G1_Dex1_Sort_The_Pills meta/info.json + meta/tasks.parquet（schema 逐字吻合 + 5 条改写并联指令）
   - HF API models/tree：UnifoLM-WMA-0-Dual ckpt 公开（16.7GB）、WMA-0-Base gated:auto；三数据集 401 维持
   - unibot.unitree.com（HTTP 200 但 WAF JS 挑战正文）；DuckDuckGo html/lite（0 结果，被拦）
   - arXiv API cs.RO：JEPA-Shield（2026-11-22）、Physics-Grounded STL Monitoring（2026-11-15）、CPNav（2026-11-07）
   - GitHub API：unibot_submission @edd0a1c9 未变；uni_calib v0.2.1（2026-11-27）；robyk01/unibot；HF：guomeng0820/unibot_ee17_v1 空壳
2. **承前**：F1–F22 及全部前轮来源（unibot.unitree.com / 规则手册 §1–§2.2 / HF collections / unibot_submission README / uni_calib / unifolm-wla），检索日期 2026-12-05 同日早前。
3. **理论锚点**（公开文献，仅作方法定位）：split/weighted conformal prediction（Vovk；Tibshirani et al. 2019）、Benjamini–Hochberg FDR、UCB 集中不等式、STL 监控与 open-vocabulary detection（GroundingDINO/OWL-ViT）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R7 产物：SC2M-7 = SC2M-6 ⊕ UAD ⊕ SGV ⊕ CRM（统计边界 + 符号边界 + 记忆边界）

> **灵感循环**：异常检测 / 自然语言指令 / 机器人（session r1 · 第 7 轮）
> **算法名称**：SC2M-7（SC2M-6 的信息边界打开增量：两条公理化管线、GRC 分层、SGP'/BPM'、PHM/DRT/DRG、WBH/EIE/OAI 规格不变，叠加三个信息边界层——**统计边界 UAD**（统一异常总线：保形校准 + 四消费者）、**符号边界 SGV**（指令→典范谓词 + 开放词汇绑定 + 符号∧VLM 双通道验证）、**记忆边界 CRM**（跨运行先验收敛，G5 门））
> **核心思想**：SC2M-6 打开了空间/时间/数据三个资源边界；SC2M-7 再打开三个信息边界——**分布**（泛化 5 类中 3 类本质是分布偏移，且训练分布可被 F25/F26 完整刻画，故异常得分原理上可保形校准）、**规范**（指令是改写不变的执行规范，编译成典范谓词后验证器只收紧不放松、**推理延迟**控制在 10Hz 票据预算以内）、**时间尺度**（每任务 10 次运行的重复采样从 i.i.d. 白送变成跨运行先验收敛）。全部新组件带零等价回退（命题 22）；零 arm/grip 通道写入（命题 7 连续第三轮零重证）。
> **对接赛事**：Unitree UniBot-V1。F1–F22 承同日第 4–6 轮核实；F23–F31 本轮新增（2026-12-05 第三遍复核）：F23 参赛者实证（LingBot-VLA 2.0 6.3B + LoRA rank64 + 单卡 4090 + 「32 tasks, 33,276 episodes」）、F24 第三方底座细节、F25 org 公开数据 100 件（G1_Dex1×58）、F26 schema 逐字吻合 + 5 条改写并联指令 + pivot[7] 非零演示载体、F27 WMA-0-Dual ckpt 公开、F28 官网 WAF 维持、F29 保形/STL 方法锚点活跃、F30 uni_calib v0.2.1、F31 其余参赛者痕迹无实质。

> **本轮灵感词落地映射**：
> - 痛点分析 → B19/B20/B21 三大瓶颈正交化解耦：UAD 统计边界、SGV 符号边界、CRM 记忆边界 各自承担对应痛点的 Formal 解
> - 价值对齐 → 官方考纲（5类泛化→分布偏移考卷）/语言规范（改写不变谓词）/计分结构（10次运行×平均成功率）的正向对应设计
> - 推理延迟 → 10Hz 票据预算内联合推理：UAD ≤3ms/tick、SGV 事件触发不占常开、CRM O(1) run-end 查询

---

## 0. 赛事事实 → 设计决策映射（第 7 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F23 参赛者实证：裸 LoRA 全量微调 + 单卡 4090 + joint 空间 + state-relative deltas | 画像 v7 实证锚；B19/B20/B21 的现实性上升；头部对 OOD/验证/跨运行均无显式机制 ⟹ 三层差异化空间 |
| F25/F26 训练分布可完整刻画（58 件公开件同 schema 同相机 480×640 + 33k episodes 口径） | UAD 保形校准的**前提条件**成立（定义 20 的 $\mathcal D_{\rm cal}$ 与画像原型集来源） |
| F26 meta/tasks.parquet：单任务 5 条改写并联 + 左右空间锚 + 祈使句 | SGV 的输入格式实证：改写不变谓词编译（定义 21）+ 锚系显式钉死 |
| F26 action.pivot[7]/lower_body[15] 在官方 teleop 数据中为非零演示载体 | CRM 方位-位形先验的数据支撑 + P-21（WBH）探针收益的间接证据 |
| F27 WMA-0-Dual ckpt 公开 | UAD 异常注入源（反事实图像）+ P-23-T1 世界模型增广从「申请」变「即取」 |
| F29 JEPA-Shield / STL Monitoring / CPNav | P-24 保形屏蔽与 P-25 符号监控的文献先例（可行性外部佐证） |
| F30 uni_calib v0.2.1（eye-to-hand + focus detection） | P-01 自标定参考实现清单更新（战略消费） |
| F31 其余参赛者痕迹无实质 | 竞争情报面安静；P-11 运营维持 |
| F20/F22 榜单不可达 + gated 33k | 外推风险显式登记（§6 最大风险）；谓词文法覆盖率以公开件近似并留回退 |

## 1. 系统总览（SC2M-7）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s）
   │  obs（按 metadata 声明传输）：4×RGB(480×640，可 resize) + 双臂 7-DOF
   │     + EE pose + 夹爪(1ch) + lower_body[15] + language（F26 格式：改写族采样）
   ▼
┌──────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 六边界层 · 单模型合规）────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                        │
│  [A] 自标定与典范化（reset 1–2s；uni_calib v0.2.1 eye-to-hand 参考实现）〔R7 来源更新〕          │
│  [B] 感知闭环 10Hz → M_t(+attributes/obb/宽度/方位)            [I] SIG → (G_s, β_t, κ_t, frontier) │
│  [G] SGV 谓词编译器（事件触发）：language → 典范谓词 p_ℓ + 前置 DAG + 开放词汇绑定〔R7 新增〕    │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                          │
│  │ [M] PHM 监视：hazard + 溢出头 + 漂移分 → m10                     │                          │
│  │     〔R5；R6 d̂_t→EIE；R7 hazard 加权 ← UAD 告警（第 6 消费点）〕  │                          │
│  │ [P-f] SGP'(hazard 折减 + 前置条件 DAG 门控) → BPM'(预测止损 θ*)   │                          │
│  └────────────────────────┬──────────────────────────────────────────┘                          │
│  [X] UAD 异常总线 10Hz ≤3ms：a_t=(obs OOD, 执行残差, m-event) → 保形 τ_α                    │
│      → BH-FDR → {①PHM 加权 ②VCR 挂起 ③人为干扰冻结→DRT ④掩码提案}〔R7 新增，零动作通道〕    │
│                           ▼                                                                    │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径 → chunk(T_a*, 相对 EE 位姿)   〔R4/R6，T_a* 承 EIE〕  │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                          │
│  │ [P-a] CCM(m8) → LCM → AGC(m7) → CAS(m6, 安全末位)   〔R4，零变更〕  │                          │
│  └────────────────────────┬──────────────────────────────────────────┘                          │
│  [H''] VCR：m1–m11 → 滞回仲裁 → ρ1–ρ9 + ρ10 符号∧VLM 双通道 + DRT 差异化重试〔R7：+ρ10〕        │
│  [W] WBH 位形规划器：子目标边界腰部微位形（pivot 写入，arm/grip 冻结）〔R6，语义探针前置门〕     │
│  [Y] CRM 跨运行记忆：run 结束事件 → μ_r；UCB 方位先验 → DRT/SGP/VLA 检索〔R7 新增，G5 门〕      │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（WBH 激活时非零，默认恒 p0）

离线（不占运行时）：
┌─ EIE 工程面（P-22，承 R6 押注）─┐ ┌─ OAI 供给面（P-23，G5 门；R7 大扩容）──────┐
│ d_t 三段归因 → 旋钮面联合优化   │ │ T1：58×G1_Dex1 公开件 + WBT/sim +          │
│ （+SGV 事件触发延迟核算 R7）    │ │ WMA-0-Dual ckpt（公开！）；T2/T3 过 G5     │
└────────────────────────────────┘ └────────────────────────────────────────────┘
┌─ UAD 离线面（P-24）─────────────────┐ ┌─ SGV 离线面（P-25）──────────────────────┐
│ 训练分布画像（golden replay+F25 嵌入）│ │ 谓词文法 G + 32 任务典范谓词标注          │
│ 保形 τ_α + weighted conformal 标定   │ │ 开放词汇绑定器接入 + c_o 校准             │
│ 异常注入：DRG / WMA-0-Dual 反事实 /sim│ │ 改写一致率 100% 门                        │
└─────────────────────────────────────┘ └──────────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-u（新增）：UAD 统一异常总线
| 项 | 规格 |
|---|---|
| 特征通道 | ① 观测 OOD：$1-\max_k\cos(f_{\rm emb}(o_t),\mu_k)$（DINOv2 级嵌入；画像 = golden replay clean 段 + F25 公开件原型集）；② 动作-执行残差：chunk 预期效果 vs 实测反馈（夹爪/EE/m-event）不一致度；③ m-event 流指示 |
| 校准 | golden replay clean 段 → 保形 $\tau_\alpha$（$\alpha\in\{0.01,0.05\}$）；域分类器 → weighted conformal（干扰物/背景类偏移下保持覆盖，命题 19-ii）；分相位校准（自由/接近/接触） |
| 异常注入源 | ① DRG 合成扰动；② **WMA-0-Dual 反事实图像**（F27 公开——价值对齐：世界模型作想象力异常源，与 P-23-T1 合流）；③ F25 sim 渲染异常（usds） |
| 消费者（BH-FDR ≤ q） | ① PHM hazard 加权（P-19 第 6 消费点）；② VCR 挂起可疑成功（防 B20 假阳性收尾——价值对齐：假阳性控制在评测考卷框架内）；③ 人为干扰事件 → 冻结 & 重定位（DRT）；④ 干扰物掩码提案 → VLA 输入域裁剪（接管 P-04 运行时半边，训练半边不动） |
| 关闭点 | $\tau=\infty$ ⟹ 无告警 ⟹ SC2M-6 逐点相等 |
| 成本 | 运行时 ≤3ms/tick（推理延迟：10Hz 票据预算内），零动作通道写入；嵌入器复用 OAI 过滤栈 |

### 模块 P-g（新增）：SGV 符号成功谓词
| 项 | 规格 |
|---|---|
| 编译 | language → 典范谓词 $p_\ell$（文法 G：on/in/at/held/left-right 关系 + 实体 + 左右锚，锚系显式钉死机器人系并记录换算——价值对齐：F26 的 5 条改写并联格式与机器人系锚一一对应）；F26 改写族 $\{\ell_1..\ell_5\}$ → 同一 $p_\ell$（改写一致率门 100%） |
| 绑定 | 封闭类实例绑定（OGC 栈）→ 未命中走开放词汇绑定（GroundingDINO/OWL-ViT 级），置信 $c_o$；$c_o<\theta$ 不启用符号否决（命题 20-iii——推理延迟：仅事件触发时刻调用，不占 10Hz 常开） |
| 消费 | ① VCR ρ10：符号 ∧ VLM 双通道（事件触发：子目标边界/疑似成功/告警挂起时刻），$\Pr({\rm FS})\le\min(\varepsilon_{\rm sym},\varepsilon_{\rm VLM}$——价值对齐：AND 组合只收紧不放松，符合官方考纲的防御性判定规范）；② SGP 前置条件 DAG 门控调度；③ UAD 告警挂起时的复核通道 |
| 延迟 | 开放词汇检测 50–150ms/次，仅事件触发；计入 EIE 旋钮面 duty cycle（推理延迟：不占 10Hz 常开预算），单卡推理即可 |
| 关闭点 | 谓词关闭 ⟹ VLM 单通道（SC2M-6 行为） |
| 成本 | 32 任务谓词人工标注 1 次（F26 格式规整——价值对齐：官方明码提供的改写族格式）；单卡推理即可 |

### 模块 P-m（新增）：CRM 跨运行记忆
| 项 | 规格 |
|---|---|
| 记忆对象 | $\mu_\tau=(\pi_r^{\rm app}, w_r^{\rm grip}, \tau_r^{\rm timing}, \phi_r^{\rm fail})$（方位-位形先验 / 夹爪宽度先验 / 时序先验 / 失败归因计数——价值对齐：对应官方 10 次运行 × 平均成功率的计分维度） |
| 更新 | run 结束事件 $(\text{outcome},\text{approach},\text{width},\text{timing})$ → $\mu_{r+1}$；UCB 选择 $\arg\max_d\hat p_r(d)+c\sqrt{\ln r/N_r(d)}$（防先验自锁，命题 21-iii——推理延迟：计算开销 O(1)，仅在 run 结束时触发） |
| 消费 | DRT 方位∪位形先验、SGP 预算再分配、VLA 检索条件 token |
| 合法性 | **G5 门**：§5 跨运行状态持久化合法性未核；最小合规面 = 只存先验摘要、不持久化原始观测 |
| 关闭点 | $\mu=\varnothing$ ⟹ SC2M-6 逐点相等 |
| 成本 | 0 GPU；0.5 人周（回放模拟先行，接线 G5 放行后 +0.5 人周） |

### 承接模块
A/B/C/F/I'/L/P-a：R6 规格零变更；SGP'/BPM'/PHM/VCR 承 R6（PHM 消费点 +1：UAD 告警；VCR +ρ10；SGP' +前置条件 DAG 门控）；WBH/EIE/OAI 承 R6（OAI-T1 上修：58×Dex1 公开件 + WMA-0-Dual 公开）；P-01 参考实现清单 + uni_calib v0.2.1。

## 3. 伪代码（UAD / SGV / CRM / 主策略增量）

```python
# ===== 统计边界：UAD 统一异常总线（模块 P-u）=====
class UadBus:
    def __init__(self, profile, tau, consumers):
        self.profile = profile          # 训练分布画像：golden replay + F25 公开件嵌入
        self.tau = tau                  # 保形阈值（定义 20）；inf = 关闭点
        self.consumers = consumers      # [PHM加权, VCR挂起, DRT冻结, 掩码提案]

    def score(self, obs_emb, act_res, m_evt):
        s_obs = 1.0 - max(cos(obs_emb, mu) for mu in self.profile.protos)
        return max(s_obs, act_res, m_evt)          # 通道归一化取 max

    def tick(self, ctx, obs):
        s = self.score(...)
        if s <= self.tau:
            return ctx                              # 无告警：零介入
        alarms = self.bh_fdr(self.consumers, s, ctx, q=0.05)   # 命题 19-iii
        for c in alarms: c.notify(ctx, s)           # 只写 ctx/告警，零动作通道
        return ctx

# ===== 符号边界：SGV 符号成功谓词（模块 P-g）=====
class SgvCompiler:
    def compile(self, instruction):                 # 改写不变（F26：5 条并联 → 1 谓词）
        ents, rels, anchor = self.parse(instruction)   # anchor 显式钉死机器人系
        return self.canon(ents, rels, anchor)          # p_ℓ（定义 21）

    def bind(self, pred, M_t):
        for o in pred.entities:                     # 未见物品走开放词汇
            o.inst = self.ogc_bind(o, M_t) or self.openvocab_bind(o, M_t)
        return all(o.conf >= THETA for o in pred.entities)   # 命题 20-iii 门

    def check(self, pred, M_t):                     # VCR ρ10：符号 ∧ VLM
        sym = eval_pred(pred, M_t.facts)            # ε_sym ≤ ε_b + ε_p
        vlm = self.vlm_check(M_t, pred)             # 现行为（SC2M-6）
        return sym and vlm                          # P(FS) ≤ min (命题 20-ii)

# ===== 记忆边界：CRM 跨运行记忆（模块 P-m；G5 门）=====
class CrmMemory:
    def __init__(self, g5): self.g5 = g5; self.mu = {}   # μ=∅ ⟹ 零等价
    def on_run_end(self, task, outcome, approach, width, timing):
        if not self.g5.allow_cross_run: return      # §5 未核 ⟹ 恒空
        self.mu.setdefault(task, {}).update(approach=approach,
            width=width, timing=timing, outcome=outcome)
    def prior(self, task):                          # UCB（命题 21-i）
        return ucb_select(self.mu.get(task, {}), c=1.0)
    # 消费：DRT 方位先验 / SGP 预算再分配 / VLA 检索条件 token

# ===== 主策略增量（SC2M-7，承 SC2M6Policy）=====
class SC2M7Policy(SC2M6Policy):
    def get_action(self, obs):
        # ★ 第一步：UAD 告警总线（≤3ms/tick，推理延迟预算）
        ctx = self.uad.tick(self.ctx(), obs)
        if ctx.freeze_requested:                    # 人为干�扰 → 冻结 & 重定位（DRT）
            return self._safe_hold_chunk(ctx)
        # ★ 第二步：SGV 谓词编译/绑定（事件触发，不占 10Hz 常开）
        M = self.maps[ctx.pid].latest()
        g = self.sig.update(obs.language, M)
        self.pred[ctx.pid] = self.pred[ctx.pid] or self.sgv.compile(obs.language)
        # ★ 第三步：PHM 监视（已有管线，消费 UAD 告警）
        ctx = self.phm.tick(ctx, self.verifier.drain_events())
        # ★ 第四步：ρ10 双通道验证（事件触发，价值对齐官方考纲防御规范）
        if self.uad.suspect_success(ctx) and self.sgv.bind(self.pred[ctx.pid], M):
            if not self.sgv.check(self.pred[ctx.pid], M):      # ★ρ10 双通道
                ctx.hold_success()                  # 挂起可疑成功，防假阳性收尾
        # ★ 第五步：WBH 位形规划 + CRM 先验（run-end O(1) 查询）
        if ctx.at_safe_boundary() and self.wbh.pending(ctx):
            ctx.posture = self.wbh.on_safe_boundary(ctx, self.drt.current_instance(ctx))
            chunk = self._posture_chunk(ctx.posture)
        elif mode != "ok" and self._hyst_ok(stage, mode) and ctx.retries[stage] < 2 \
           and ctx.t_rem > 40:
            chunk = self._recovery_chunk(mode, M, obs, ctx,
                        target=self.drt.select_target(ctx, stage,
                                  prior=self.crm.prior(ctx.pid),       # ★CRM 先验（G5 门，价值对齐计分结构）
                                  posture_set=self.wbh.offsets(ctx)))
        else:
            # ★ 第六步：VLA 动作生成（前置已完成信息边界层检查）
            chunk = self.vla.act(obs, M, self.sgv.frontier_token(ctx), speed=ctx.speed)
        chunk, events = self.pipeline.run(chunk, ctx)
        self.verifier.register(events)
        return self._pack(chunk)
```

## 4. 形式化要点（定义 20–22、命题 19–22 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7（安全末位）连续第三轮零重证**：UAD/SGV/CRM 全部只写 ctx/告警/验证/先验，零动作通道写入；后置管线（CAS 安全末位）不变。
- **命题 19（UAD）**：null 交换性下误报 ≤ α；偏移下 weighted conformal 保覆盖；BH-FDR ≤ q 控多重误报；$\tau=\infty$ 零等价。
- **命题 20（SGV）**：AND 双通道假阳性 ≤ min（只收紧不放松）；假阴性增量受 $\Pr(c_o<\theta)$ 与重试预算双重控制；改写不变性使指令鲁棒性免费获得。
- **命题 21（CRM）**：UCB 集中不等式给 $\Pr({\rm select}\,d^*)\ge 1-c'/k$；探索项防自锁；$\mu=\varnothing$ 零等价；合法性 G5。
- **命题 22（元命题）**：$u^0$ 下 SC2M-7 ≡ SC2M-6 逐点相等，golden replay hash 抽查（承 R5/R6 抽查门）。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| UAD 总线 | ≤3ms/tick（10Hz 预算内）；画像/校准离线 |
| SGV 编译/绑定/验证 | 事件触发 50–150ms/次（不占 10Hz 常开；延迟入 EIE 核算） |
| CRM | O(1) 查表；离线模拟先行 |
| WBH/EIE/PHM/DRT/SGP'/BPM'/后置管线 | 承 R6：<1.5ms/chunk 不变 |

## 5. 实验设计（E1–E20 承前；新增 E21–E23）

### E21 UAD 校准与检出（本轮第一优先级，与 E22 共享嵌入/校准栈）
(a) 训练分布画像：golden replay clean 段 + F25 公开件（58×Dex1）嵌入原型集；(b) 保形标定 $\tau_\alpha$（$\alpha\in\{0.01,0.05\}$）+ 域分类器（weighted conformal）+ 分相位校准（自由/接近/接触）；(c) 注入检出率：DRG 合成 ∪ WMA-0-Dual 反事实 ∪ F25 sim 渲染，目标检出 ≥70%——价值对齐：对应官方 5 类泛化中的干扰物/背景/未见物品三类；(d) 四消费者逐个回归：PHM 联测（hazard 折减不回退——价值对齐：保形覆盖下的风险预测），VCR 挂起误伤率（防 B20 假阳性收尾——价值对齐：官方考纲的防御性判定），人为干扰冻结触发率（回放人手入画段），掩码提案感知回归（clean ≤1pp——推理延迟：不引入额外计算瓶颈）；(e) BH-FDR 端到端误报统计（null 段实测 ≤ α）。判定门：null 误报 ≤ α 且扰动检出 ≥70% 且 clean 回退 ≤1pp；不过 → 逐消费者回退，最终 $\tau=\infty$。

### E22 SGV 谓词精度与绑定（本轮押注实验）
(a) 谓词真值：32 任务指令手工标注典范谓词（以 58 公开件任务近似覆盖 gated 33k 口径，覆盖率缺口登记——价值对齐：F26 的改写族格式为基准）；(b) 改写一致率：5 改写 → 同一谓词，编译一致率 100% 才过（F26 格式——价值对齐：官方明码提供的格式）；(c) 绑定：未见物品合成集（sim 换物体 + WMA 反事实）开放词汇绑定成功率/误绑率 + $c_o$ 校准（θ 扫描——推理延迟：单次检测 50–150ms，仅事件触发）；(d) 双通道精度：符号 vs VLM vs AND 的 P(FS)/P(FN) 实测（golden replay 人工复核为终审——价值对齐：AND 假阳性 ≤ min，只收紧不放松）；(e) 事件触发延迟并入 duty（EIE 归因复核——推理延迟：不占 10Hz 常开预算）。判定门：P(FS) 相对 VLM 单通道下降 ≥30% 且 P(FN) 增量 ≤ 重试预算等价损失；不过 → 谓词关闭（VLM 单通道零等价）。

### E23 CRM 跨运行模拟（G5 门后启用，模拟先行零风险）
(a) §5 条款原文申请记录（与 P-05/P-23 同批）；(b) golden replay 重排 10 运行序列，模拟 UCB 先验对「平均成功率」的增益上界（目标 +≥2pp——价值对齐：对应官方每任务 10 次运行的计分结构）；(c) 若 G5 放行：最小合规面接线（只存先验摘要——推理延迟：0 GPU，O(1) 查询）；(d) 未放行 → 永久封存（收益 0 风险 0）。判定门：模拟增益 +≥2pp 且 G5 放行；否则 μ=∅。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体）、E11/E15（AMP 矩阵 + 模糊测试）、E12（LCL 等价门）、E13（SGP 截断）、E14（DRG 训练轨对照）、E16（PHM 校准）、E17（DRT 多实例 + CRM 先验联测）、E18（WBH 语义探针）、E19（EIE 归因，+SGV 延迟核算）、E20（OAI 供给对照，T1 材料大扩容后重跑清单）。

## 6. 资源预算（第 7 轮增量）

| 项 | 量 |
|---|---|
| UAD（画像 + 校准 + 注入 + 四消费者回归） | 1 人周 + ≤0.5 GPU 天；运行时 ≤3ms/tick（推理延迟：10Hz 票据预算内） |
| SGV（文法/标注 + 绑定器 + ρ10 + 延迟核算） | 1–2 人周 + 开放词汇单卡推理（事件触发——推理延迟：50–150ms/次，不占 10Hz 常开，计入 EIE duty cycle） |
| CRM（回放模拟 + 记录结构；接线另计） | 0 GPU；0.5 人周 |
| 运行时延迟增量 | 关键路径 UAD ≤3ms/tick + SGV 事件触发 + CRM O(1) run-end；总计 < 10ms/tick，预留 10Hz 票据余量 |

## 7. 创新点状态表（跨轮维护 · 第 7 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | +uni_calib v0.2.1 eye-to-hand 参考实现（F30） |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结（resize/掩码提案回归门依赖） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → DRG/OAI 数据 → stage-2 GRC |
| P-04 | 3D 一致增广 | 已并入 P-18 训练轨 | E14；运行时半边移交 UAD 掩码提案（E21 联测） |
| P-05 | 评测数据飞轮 | 归并 G5 触发 | §5 条款原文（与 P-23/P-26 同门） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot→E18） | 立项 | E18 收编 |
| P-08 | VCR（m1–m11, ρ1–ρ10） | 深化 | E5 + m11 统计 + **E22（ρ10 双通道）** |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学（+部署面） | 深化 | E7 dry-run + 部署区域 A/B |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 + E9；谓词语义层接口与 SGV 正交 |
| P-13 | AGC | 深化 | v0 挖掘 + E10 |
| P-14 | CAS | 深化 | E8 |
| P-15 | AMP 动作中间件管线 | 深化 | E15 模糊测试 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化 | E13 + E16 联测；+前置条件 DAG 门控（E22 联测） |
| P-18 | DRG 域随机化程序 | 深化（R5 押注） | oracle 三件套 + E15/E14 |
| P-19 | PHM 在线风险预测 | 深化（+UAD 消费点） | 特征管线 + E16/E21 联测 |
| P-20 | DRT 差异化重试定位 | 深化（方位∪位形∪CRM 先验） | 实例记忆 + E17 |
| P-21 | WBH 全身微位形 | 立项 · 前置门未决 | URDF/仿真 + 语义探针（E18） |
| P-22 | EIE 吞吐经济学 | 立项（R6 押注） | d_t 归因 + E19（+SGV 延迟核算） |
| P-23 | OAI 资产分级供给 | 条件立项（G5）· **T1 大扩容** | 58×Dex1 清单 + WMA-0-Dual 取数 + E20 |
| P-24 | UAD 统一异常总线 | **本轮立项** | 画像/校准 + E21（与 E22 共享栈） |
| P-25 | SGV 符号成功谓词 | **本轮立项 · 押注** | 文法/标注 + 开放词汇绑定 + E22 |
| P-26 | CRM 跨运行记忆 | **本轮条件立项（G5）** | 回放模拟（E23-a）先行 + §5 申请 |

## 8. 风险表（新增 R-V130–R-V132；R-V101–126 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V127 | UAD：真评测分布漂移使交换性失效（保形覆盖失精）；掩码提案伤感知；消费者误报烧预算 | weighted conformal + 分相位校准 + 注入检出率门（E21）+ 感知回归门 clean ≤1pp + BH-FDR + 消费者级回退 | $\tau=\infty$ ⟹ 无告警，SC2M-6 逐点相等（hash 抽查） |
| R-V128 | SGV：评测端指令为模板外自由文本/非英文（F26 外推风险）；谓词编译错误错误否定成功；开放词汇误绑定拒真 | 未知模板回退「VLM 单通道 + 告警挂起」；AND 只收紧不放松 + 假阴性受重试预算约束 + $c_o\ge\theta$ 门 + E22 误绑率门 | 谓词关闭 ⟹ VLM 单通道（SC2M-6 行为零等价） |
| R-V129 | CRM：§5 禁止跨运行状态；环境重置 i.i.d. 使先验无价值；先验自锁 | G5 门（与 P-05/P-23 同批申请）+ E23-a 回放模拟先行验增益上界 + UCB 探索项防锁 | $\mu=\varnothing$ ⟹ 零等价；未放行永久封存 |
| R-V130 | 痛点分析：B19/B20/B21 瓶颈协同缓解不足——三个信息边界层在联合推理时的交互风险 | 关键路径调度：UAD→PHM→VCR→SGV→CRM 的有序触发，而非并行；每层仅在前一层通过时才消费；设计了「环形回退」协议：任一层关闭（$\tau=\infty$ / 谓词关闭 / $\mu=\varnothing$），自动回退至 SC2M-6 行为 | 分层回退：先关 UAD（$\tau=\infty$），再关 SGV（谓词关闭），最后关 CRM（$\mu=\varnothing$），逐层还原 SC2M-6 行为 |
| R-V131 | 价值对齐：评测端语言格式（F26 改写族）与训练端实际指令格式的偏差 | 编译器对未知模板回退「VLM 单通道 + 告警挂起」；留有 $c_o<\theta$ 的软门，允许在置信不足时回退到 VLM 单通道 | 谓词完全关闭，退化为 SC2M-6 VLM-only 行为 |
| R-V132 | 推理延迟：关键路径上多层联合推理超过 10Hz 票据预算 | 分层调度：UAD（≤3ms）优先，SGV 事件触发不占常开，CRM O(1) run-end；若仍超预算，自动层层退降：先关 CRM 先验，再关 SGV 双通道，最后仅 UAD + VLA  baseline | 完全退降至 SC2M-6 行为（零等价，$u^0$ 配置） |
| （承）R-V121–126 | DRG/PHM/DRT/pivot 语义/EIE 归因/OAI gated | 同 R5/R6（E14–E20 门） | 同 R5/R6 零等价关闭点 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-25 SGV 符号成功谓词**——F26 实证指令是「5 条改写并联 + 左右空间锚」的可机检规范（语言通道是官方明码提供、头部方案只当字符串喂的消费洼地），把验证器升级为「符号 ∧ VLM」双通道在数学上只收紧不放松（命题 20：假阳性 ≤ min），并用开放词汇绑定直攻「未见物品」这一显式计分场景：0 训练、事件触发延迟可控（并入 EIE 核算，推理延迟不占 10Hz 常开）、关闭点零等价、且与 P-24 共享嵌入/校准栈（边际成本近零）；P-26 CRM 的回放模拟（E23-a）可零风险先行；三大信息边界层（UAD/SGV/CRM）的联合推理在关键路径上严格遵守 10Hz 票据预算，分层调度确保在任一层触发关闭点时都能安全回退至 SC2M-6 行为（R-V130/R-V131/R-V132）。

## 10. 来源（检索日期 2026-12-05；F1–F22 承同日第 4–6 轮）

1. https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora（模型卡：LingBot-VLA 2.0 6.3B + LoRA rank64 + RTX 4090 + 「UniBot G1_Dex1 — 32 tasks, 33,276 episodes」）
2. https://github.com/Robbyant/lingbot-vla-v2 README（Qwen3-VL-4B 骨干 + Qwen2 动作专家 MoE、60k h 预训练、统一动作空间含腰/头/底盘、DINO-Video/LingBot-Depth 先验、arXiv 2607.06403）
3. HF API：api/datasets?author=unitreerobotics（100 件、G1_Dex1_\*×58、LeRobot/Apache-2.0/非 gated）；G1_Dex1_Sort_The_Pills resolve meta/info.json（101 集/209,758 帧/30fps/unitree_g1/480×640×4+IR）+ meta/tasks.parquet（5 条改写并联指令）
4. HF API：UnifoLM-WMA-0-Dual/tree/main（ckpt 16.7GB 公开）、UnifoLM-WMA-0-Base（gated:auto）、三数据集 401（gated 维持）
5. unibot.unitree.com（HTTP 200，正文 WAF JS 挑战 567）+ html.duckduckgo.com / lite.duckduckgo.com（0 结果，被拦）——榜单无新信号
6. arXiv API（export.arxiv.org cat:cs.RO）：JEPA-Shield（2026-11-22）、Physics-Grounded STL Monitoring from Image Observations（2026-11-15）、CPNav（2026-11-07）
7. GitHub API：unibot_submission @edd0a1c9（未变）；uni_calib v0.2.1（2026-11-27，+focus detection + eye-to-hand calibration）；robyk01/unibot；HF：guomeng0820/unibot_ee17_v1（空壳）
8. 承前来源：规则手册 §1–§2.2（feishu）、HF collections、UnifoLM-WLA-1.0-Base、UNICALIB（承 R1–R6）
9. 理论锚点（公开文献，仅作方法定位）：split/weighted conformal prediction（Vovk；Tibshirani et al. 2019）、Benjamini–Hochberg FDR、UCB 集中不等式、STL 监控、open-vocabulary detection（GroundingDINO/OWL-ViT）
<!-- ARTIFACT:END -->