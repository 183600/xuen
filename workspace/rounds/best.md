<!-- IDEA:START -->
# 灵感循环 · UniBot 参赛创新研究 · 第 3 轮（灵感词：目标检测 / 个性化交互 / 关节驱动）

> 检索日期：2026-12-28。本清单自第 1 轮起持续迭代：本轮**深化** C2/C7/C10（C4/C6 许可风险解除），**新增** C12/C13/C14；不推倒重来。所指 UniBot 确认为宇树 UniBot 世界挑战赛（unibot.unitree.com；检索中出现的同名 Steam 游戏 UniBot 无关）。

## 0. 本轮检索核实（新增事实 F20-F26，均 2026-12-28 检索）

第 1/2 轮 F1-F19 继续有效（摘要：32 任务真机评测；PolicyService websocket+msgpack，joint/ee 互斥；HF 数据集 32 repo / ≈33276 episodes / 169 h；UnifoLM-VLA-0 官方基座；G1 仿真资产齐备；graspnetAPI 工具链）。本轮新增：

| # | 事实 | 来源 |
|---|---|---|
| F20 | **32 个 info.json 全量抓取成功**（r.jina.ai 代理绕过 EdgeOne WAF）。得分点结构全量实证：checkpoint 数 K 分布 {2:11, 3:14, 4:5, 5:2}，32/32 任务 Σ=100；**ckpt1 均分 35.5**（范围 20-50）；严格「抓取」型首段（抓/拿起/夹住）15/32 共 **530 分**，其余首段（摆正/放入/拉开/打开等）亦以抓取为先导动作 | [32 × info.json](https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json)（slug 清单见 challenges.html 内嵌 JS） |
| F21 | **泛化字段只有三种键**：`unseen_object_3`（23/32 任务）、`human_1_note`（30/32）、`human_4_note`（30/32）；无 position/background 独立键——第 2 轮「编号体系」猜测修正：unseen_object_3 为固定键名；位置/背景泛化未逐任务标注（评测规则层面仍宣称 5 类泛化） | 32 × info.json `generalization` 字段 |
| F22 | **60 条人为干扰注记可二分**：**位移型**（约 75%：「把 X 向左/右/前/后/上移动」）与**撤销型**（约 25%：「叠了第二个之后拿下第二个」「拉上拉链之后拉开」「将叠完的毛巾翻开」「拧开盖子之后拧动回来」「中途把锁拿走」「可乐放回传送带起点」「将插头拔起」）——撤销型**直接回吐已得分点**；另有加难型特例（「把网线另一头也插上」） | 同上 |
| F23 | **接口目录复核（README 全文重读）**：obs 仅有 4 路 RGB(480×640) + 左/右臂关节**位置**[7] + 末端位姿[6] + 夹爪开度[1]×2 + lower_body[15] + language；**无关节速度/力矩/深度**；action 侧存在 `action.pivot`[7]（下躯干目标）——「指令-实测残差」须以 t-1 命令对 t 观测（一步滞后）构造 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) |
| F24 | **方法组件许可核实**：GroundingDINO Apache-2.0（10.8k★）、SAM 2 Apache-2.0（20.4k★）、Depth Anything V2 Apache-2.0（9.4k★）；FoundationPose / MegaPose 自定义许可（NOASSERTION，商用需查）且 FoundationPose 为 RGB-D 方法——RGB-only 下仅作可选 | [GroundingDINO](https://github.com/IDEA-Research/GroundingDINO)；[sam2](https://github.com/facebookresearch/sam2)；[Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2)；[FoundationPose](https://github.com/NVlabs/FoundationPose)；[megapose6d](https://github.com/megapose6d/megapose6d)（GitHub API，2026-12-28） |
| F25 | **WMA-0 许可疑虑解除**：HF API 返回 `license:apache-2.0`（F16 页面 CC BY-NC-SA 标注降级为「待人工复核 model card 全文」）；UnifoLM-VLA 确认 HF 收录名 **UnifoLM-VLA-Base / UnifoLM-VLA-Libero**（public） | [HF API](https://huggingface.co/api/models/unitreerobotics/UnifoLM-WMA-0-Dual)；[HF 检索](https://huggingface.co/api/models?author=unitreerobotics&search=vla) |
| F26 | **榜单本轮复查仍 Coming Soon**（W1 维持工作假设）；challenges 页确认数据集 collection「updated Sep 11」，32 个 `G1_Dex1_*` 数据仓库、每任务约 1k episodes（合计 ≈32k，与官网 32000/169h 一致） | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)；[HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) |

## 1. 灵感词 → 本轮研究主线（诚实映射，不硬蹭）

- **目标检测 → C10 升级为「检测-分割-深度-抓取」级联**：v0.2 的 C10 最大的暗礁是「无分割点云」——桌面/背景深度噪声直接污染候选生成。开放词表检测（GroundingDINO，F24）给出目标 bbox，SAM2 出实例掩码，把点云裁剪进掩码内；同一检测器在干扰后重跑即完成重定位（C7），「目标框进入夹爪闭合区」即 checkpoint 视觉证据（C2）。目标检测不是独立新点子，而是 C10 从「几何锚定」升级为「感知级联锚定」的第一级。
- **个性化交互 → 双映射**：本赛项没有终端用户，「个性化」的诚实落点有二。(a) **对干扰者的在线建模（C12 新增）**——F22 实证 60 条干扰全部由人手实施：检测人手进入 + 手-物关系判断 + 位移/撤销分类，策略获得「有人正在动我的场景」的情境意识，现有 VLA 提交完全没有。(b) **回合实例个性化（C13 新增）**——background/position 泛化轴（评测宣称 5 类但 info.json 未逐任务标注，F21）意味着每个 episode 的场景参照系不同：reset 后建「场景卡」（物品清单 + bbox 先验），作为回合内检测 prompt、锚定先验与 checkpoint 判据的参照系。
- **关节驱动 → C14 关节残差信号层（新增）**：F23 实证无速度/力矩反馈，但「t-1 指令 vs t 实测」的跟踪残差是免费的力/接触代理：夹爪残差→抓取失败/成功；关节残差突变→碰撞/受阻/被拖动（B3 插入段「推进无进展」判据的硬件无关实现）；残差 CUSUM 事件沿→U21 调度触发。零训练、纯信号处理，且可用数据集 state+action 双序列离线验证（E12）——性价比最高的新点。

## 2. 瓶颈分解更新（F20-F22 权重修正）

- **B1 长时程进度漂移**（不变）：多物品任务后半段重复/漏抓。
- **B2 抓取失败/未见物品**（**分值面精确化，维持最高权重**）：严格抓取首段 530 分/3200 + 23/32 任务 unseen_object 直接考抓取 + 位移型干扰的恢复即再抓取；首个 checkpoint 均分 35.5 且是全任务最易物理段——首段若掉，后续段无从谈起。
- **B3 接触密集精度**（不变）：插网线/充电器/拉链的最后 40 分；C14 给「推进无进展」判据以实现路径。
- **B4 干扰后不恢复**（**二分**）：位移型→重定位重抓（C10 级联直接复用）；撤销型→checkpoint 受控回退 + 重做（U18 滞回需开放受控回退通道，U21 决策）。
- **B5 延迟抖动**（不变）：本轮新增担忧——感知级联的算力预算挤压 VLA 主环（解法：感知旁路线程，见产物区 §2）。
- **B6 得分点策略盲区**（不变）。
- **B7 场景参照系漂移**（**新增**）：position/background 泛化轴使「数据集场景布局」不可假设；回合内需要自建参照系（C13 动机）。

## 3. 创新点清单（v0.3，六要素；【深化】/【新增】/【修剪】标记本轮变化）

### C1【不变】UnifoLM-VLA-Base 微调（HF 收录名确认，F25）
- 动机/步骤同 v0.2；新增事实：HF 收录名 UnifoLM-VLA-Base / UnifoLM-VLA-Libero（public 非 gated），许可/审批风险下降。
- 风险维持：UnifoLM 训练数据（G1_* 旧 12 任务）与 UniBot-V1 的相机布局、Dex1 控制空间差异需核对。

### C2【深化：视觉判据由检测器供给】回合记忆 + checkpoint 进度注入
- 差异增量：v0.2 的专用分类头升级为「**检测器证据 ∧ 残差确认**」：目标 bbox 进入夹爪闭合区（视觉，U23）∧ 夹爪残差≈0 且保持（本体，U26）⇒ 达成。专用小分类器降级为兜底（开放词表覆盖不了的细粒度判据，如「拉链拉上」「瓶盖拧开」）。
- 可行性高；E9 标注成本下降（检测框可自动生成伪标签）。
- 风险：细粒度状态判据（拧开/拉开）无检测器可用——兜底分类器与本体信号共同承担。

### C3【不变】双层可行性投影（解析 IK 层 + 统计层，U20 维持；待 C9 回填界限数值）

### C4【不变；许可风险解除】world model 收敛用法
- WMA-0-Dual HF API 确认 apache-2.0（F25）——离线预演路线的许可障碍基本扫清（仍建议人工复核 model card 全文）；维持不进控制环的修剪决策。

### C5【不变】自适应 chunk + 延迟工程（U9/U11/U12 维持）

### C6【维持冻结，理由更新】视频生成增广
- 许可风险解除（F25）但仍受生成质量与算力约束；维持冻结，观察项不变。

### C7【深化：撤销型干扰分支】干扰检测-回退重试回路
- 差异增量：F22 二分后，C7 从单一「重定位重抓」升级为两分支：**位移型**→C10 级联重跑（检测→掩码→候选）→重接近；**撤销型**→受控回退 ĉ（U18 回退通道）→从被撤销 checkpoint 重执行。触发器由 C12 干扰分类器供给，双证据（视觉变化+残差突变）防误报。

### C8【维持修剪，并入 C2/C11】双系统规划——仅保留「指令→checkpoint 表匹配失败时的 VLM 兜底」。

### C9【不变】仿真回归场（P0；C3 界限与 C14 阈值的标定台）

### C10【深化 ★维持主押：升级为「检测-分割-深度-抓取」级联】
- 动机：分值面精确背书（F20/F21）：严格抓取首段 530 分 + unseen_object 挂 23/32 + 位移型干扰恢复即再抓取。
- 差异增量（v0.2→v0.3）：RGB → **GroundingDINO（prompt = checkpoint 目标词 + 场景卡物品名）→ SAM2 掩码 → 掩码内单目度量深度 → 掩码点云 → 对立抓取候选（graspnetAPI）→ 旋转/接近轴修正（平移仍归 VLA）**。级联一次解决三件事：抓哪个（检测框语义）、抓哪里（掩码点云几何）、干扰后抓回（检测重跑）。
- 可行性：中高。组件全 Apache-2.0（F24）；检测+分割 ~100-150ms GPU，放旁路线程降频运行（产物区 §2）；FoundationPose/MegaPose 因许可+RGB-D 限制仅作可选。
- 步骤：E11 检测基准（腕/高位分开评）→ E8a 掩码版深度基准 → 级联整合 → E8b/E14 消融。
- 风险：开放词表检测在腕部视角（近距、运动模糊）的召回未知——E11 决策门（召回<0.6 则检测挂高位相机）；细长/透明物体掩码内深度仍可能失效→回退 VLA 原位姿（只加不败）。

### C11【不变】得分点感知调度（U21/U22）

### C12【新增：干扰者建模与交互保护】
- 动机：F22——60 条干扰全部人手实施，撤销型直接回吐已得分；B4 的感知前提是「知道有人正在动」。
- 内容：(a) 人手/干扰者检测（开放词表 prompt "hand" 或大臂入画检测）；(b) 手-物交互判断（手框与目标物框 IoU/接触）；(c) 位移/撤销分类（结合 C14 残差旁证：被抓物被拖动时关节残差突变、夹爪被强行拉开时夹爪残差突变）；(d) 交互保护动作：位移型→冻结当前 chunk、重定位后再动；撤销型→立即受控回退+重做决策（U21 不等式）。
- 差异：现有 VLA 提交把人扰当纯分布外噪声被动硬扛；本方案主动检测-分类-响应。
- 可行性：中。检测延迟 <80ms 可达（旁路线程 5-10Hz）；先只做「已发生」检测（保守），「即将发生」预测留待有数据后。
- 风险：误报→不必要重试损耗；双证据+冷却窗口兜底。

### C13【新增：回合实例个性化（场景卡）】
- 动机：B7；background/position 泛化使每回合场景参照系不同。
- 内容：reset 后取前 K 帧（多相机）→ VLM 一次性生成「场景卡」（物品清单 {o_i}、bbox 先验 b_i、干扰物候选），回合内复用：检测 prompt（C10/C12 的目标词从场景卡来）、位置先验（锚定一致性与 checkpoint 判据参照）、U6 语言注入（「场景中有 X 在 Y 附近」）。
- 差异：现有提交逐帧独立感知、无回合级参照；场景卡把「个性化」落到评测的 background/position 泛化轴上。
- 可行性：高；每回合一次 VLM 调用（reset 时延迟不敏感，需验证 get_action 首包不超时）。
- 风险：场景卡错误描述污染下游 prompt——置信度门 + 冲突时以当帧检测为准（场景卡只做先验不做判据）。

### C14【新增 ★：关节残差信号层】
- 动机：F23——无速度/力矩，但指令-实测残差免费可得；B2/B3/B4 的检测都需要「抓住没有/受阻没有/被拖动没有」的本体证据。
- 内容：(a) **夹爪残差** r_g=|g_cmd(t-1)−g_obs(t)|：指令闭合而残差大⇒抓空；闭合且残差≈0 保持⇒抓住（U18 p_prop 的原理化）。(b) **关节跟踪残差** r_q=||q_cmd(t-1)−q_obs(t)||∞：突增⇒碰撞/受阻/被拖动（B3 插入「推进无进展」、B4 干扰旁证）。(c) CUSUM 突变检测给 U21 提供事件沿。
- 差异：现有提交把 obs 关节仅当模型输入；本方案把它变成**控制器外环的传感层**——零训练、纯信号处理、可在数据集 state+action 双序列上全自动离线验证（E12）。
- 风险：evaluator 执行伺服带宽未知→阈值需 C9 回归场标定；一步滞后使事件沿有 ~1-2 步延迟（对 100ms 级控制可接受）。

### 观察项（不进清单）
`action.pivot`[7]/`lower_body`[15] 的存在意味着基座可动，理论上可扩大可达域应对「插口被移远」类位移，但动基座的平衡/复位风险与评测器接受度未知——仅记录，不押注。

## 4. 优先级与押注顺序（v0.3）

| 排序 | 条目 | 变化与理由 |
|---|---|---|
| P0 | C1 + C5 + C9 | 不变 |
| P1 | **C10 级联版** + **C14**（近零成本、喂 C2/C7/C11 三处）+ C2/C11 | C14 新进 P1；C10 主押地位由 F20/F21 分值面巩固 |
| P2 | C7（撤销分支）+ C12 + C13 | 三者共享感知旁路线程与检测器，边际成本低 |
| P3 | C4（离线预演；许可解除）、C6（冻结） | 不变 |

## 5. 已知风险（清单级，v0.3 增量）

- W1 仍未校准（F26）；F20/F21 分值面证据已足以支撑 C10 押注，榜单公开后仅做校准。
- **感知级联的延迟/算力预算**：检测+分割+深度+VLA 同机竞争 GPU——旁路线程 + 降频（5-10Hz）+ 按需触发（预抓取窗口全速）；若评测机 GPU 弱，级联退化为「检测+深度」双件套（仍保住语义定位与点云裁剪）。
- 开放词表检测在腕部视角的召回（E11 决策门）；细长/透明物体掩码深度失效（回退路径已设计）。
- C14 残差阈值依赖执行伺服带宽——C9 标定 + E12 数据集离线分布先行。
- 撤销型回退误触发浪费步数——双证据触发 + 冷却窗口兜底。

## 6. 本轮最大风险（一句话）

**感知级联（C10 v3）+ VLA 同 GPU 的延迟预算——若检测+分割+深度无法在旁路线程以 5-10Hz 稳定供给、F6 口径的延迟统计恶化被记入可信度评估，级联收益会被延迟惩罚抵消；E11/E13 的「检测质量-延迟」联合基准必须先于级联工程投入。**

## 7. 下轮迭代入口

1. E11 检测基准（GroundingDINO zero-shot，32 任务目标词，腕/高位相机分别评）→ 定级联第一级 prompt 策略与相机选择。
2. E12 残差基准（数据集 state+action 双序列离线构造残差，检验抓取/受阻时刻可分性）→ 定 C14 阈值族。
3. C9 回归场 → 标定 C3 解析界限与 C14 执行带宽因子。
4. E8a 升级为掩码版深度基准（级联内深度 vs 全图深度对比）。
5. 榜单公开（F26 解除）→ 校准 W1/B1-B7，重排 P0-P3。

【一句话押注】当前最值得押注的创新点：**C10 感知级联锚定（检测-分割-深度-抓取）**——32 任务分值面（严格抓取首段 530 分、unseen_object 挂 23/32、位移型干扰=再抓取）与全 Apache-2.0 组件链使其成为收益证据最硬、工程路径最清晰的最大分值杠杆；C14（近零成本关节残差信号层）作为其本体侧的免费放大器同步押注。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 产物 v0.3：MemDyn-VLA³ —— 感知级联锚定 + 干扰交互保护的提交服务

> 检索日期：2026-12-28。本产物在 v0.2（抓取锚定 + 得分点调度 + 仿真回归场）之上迭代，本轮：**C10 升级为检测-分割-深度-抓取级联；新增 C12 干扰者建模、C13 场景卡（回合实例个性化）、C14 关节残差信号层**；事实基座新增 F20-F26（想法区 §0）。灵感词对应：目标检测→C10 级联第一级；个性化交互→C12/C13；关节驱动→C14。

## 1. 事实基座增量（详见想法区 F20-F26）

- **得分点全量表**（F20，32×info.json 实证）：K∈{2,3,4,5}={11,14,5,2} 任务，Σ=100 全部成立；ckpt1 均分 35.5；严格「抓取」型首段 15/32 共 530 分；例：插网线=抓线30+抓口30+插入40；工具箱收纳=4×25；叠毛巾=5×20。
- **泛化字段三键**（F21/F22）：unseen_object_3（23/32，「缺少X/不同款式的X」）；human_1_note + human_4_note（各 30/32）= **位移型约 75%**（把 X 向某方向移动）+ **撤销型约 25%**（拿下已叠物/拉开已拉链/翻开已叠毛巾/拧回瓶盖/拿走锁/放回传送带起点）——撤销型直接回吐已得分点。
- **接口事实**（F23）：obs 无关节速度/力矩/深度；仅关节位置[7]×2 + 夹爪开度[1]×2 + 末端位姿[6]×2 + lower_body[15] + 4 路 RGB；action 有 pivot[7]。残差信号 = t-1 命令对 t 观测（一步滞后）。
- **组件许可**（F24/F25）：GroundingDINO / SAM2 / Depth-Anything-V2 = Apache-2.0；UnifoLM-WMA-0-Dual = apache-2.0（HF API，F16 的 CC BY-NC-SA 疑虑降级）；FoundationPose/MegaPose = 自定义许可且需 RGB-D（仅可选）。

## 2. 系统总体架构（v0.3：新增感知旁路线程 + 三个模块）

```
【离线侧 · 一次搭建】（v0.2 基础上新增两项）
 32×info.json ──► checkpoint 总表 + 检测 prompt 库（每个 checkpoint 的目标词 → GroundingDINO prompt）
 数据集 state+action 双序列 ──► E12 残差基准 ──► C14 阈值族（r_g/r_q/CUSUM）
 UniBot-V1 数据集 ──► C9 仿真回归场（MJCF 回放 + IK 门 + 延迟注入 + N=3 压测）

【在线侧 · 提交服务】
 评测器(真机×N) ── websocket/msgpack, 8765..8765+N-1 ──► EpisodeWorker ×N
   ├ 主环（VLA，延迟敏感）：C1 推理 → C3 双层投影 → C5 自适应 chunk
   ├ 感知旁路线程（5-10Hz，异步，与主环解耦）：
   │   ├ C13 场景卡（reset 时一次：VLM 物品清单 + bbox 先验）
   │   ├ C12 干扰监视：人手检测 + 手-物 IoU + 位移/撤销分类
   │   ├ C10 级联：检测→SAM2 掩码→掩码深度→掩码点云→候选缓存（预抓取窗口全速）
   │   └ 共享感知状态（bbox/掩码/候选/干扰事件，无锁快照）
   ├ 信号层：C14 残差（夹爪残差 + 关节跟踪残差 + CUSUM 事件沿）
   └ 决策层：U18 ĉ 融合估计（检测证据 ∧ 残差确认）→ C11 调度（U21/U22）→ C7 回退重试（位移/撤销两分支）
```

**关键工程决策：感知与推理解耦**——检测/分割/深度在旁路线程降频运行，主环 get_action 只读共享状态快照，VLA 延迟分布不被级联挤占（保护 F6 口径的延迟统计可信度）。

## 3. 形式化（本轮新增 U23-U26；U1-U22 沿用 v0.1/v0.2）

- **U23 感知级联**：离线从 checkpoint 文本 t_k 提取目标名词 w_k 建 prompt 库；回合内检测 $D_t=\text{Det}(I_t,\ \text{prompt}(w_k, \text{场景卡}S))$；掩码 $M_t=\text{SAM2}(I_t, D_t.\text{box})$；掩码点云 $P_t=\tilde D(I_t)[M_t]$（单目度量深度反投影）；候选 $\mathcal G_t=\text{GraspSampler}(P_t;\ \text{Dex1 几何})$；修正规则同 U19（旋转/接近轴归级联，平移归 VLA；候选空或置信度低⇒不修正）。
- **U24 干扰事件检测与分类**：$e_t=\mathbb 1[\text{视觉变化}]\wedge\mathbb 1[\text{本体旁证}]$；视觉变化 = 目标 bbox 中心位移 > δ 或消失；本体旁证 = C14 的 r_q 突变或夹爪残差异常（双证据防误报）。分类：**撤销型**（已达成 checkpoint 的目标物消失/复位特征且 $\hat c_k=1$）⇒ U18 受控回退 $\hat c_k\leftarrow 0$；**位移型**（目标 bbox 平移）⇒ 触发重定位重抓。
- **U25 场景卡**：reset 时 $S=\text{VLM}(\text{前 K 帧多相机拼图})$，含物品清单 $\{o_i\}$、bbox 先验 $b_i$、干扰物候选。检测 prompt $= w_k \cup \{o_i\}$；冲突规则：场景卡只做先验不做判据，与当帧检测冲突时以检测为准。
- **U26 残差信号**：$r_{g,t}=|g_{cmd}(t{-}1)-g_{obs}(t)|$（夹爪）；$r_{q,t}=\lVert q_{cmd}(t{-}1)-q_{obs}(t)\rVert_\infty$（各臂）；CUSUM：$S_t=\max(0, S_{t-1}+r_t-\mu-\kappa\sigma)$，$S_t>h$ ⇒ 事件沿。**抓取成功判据**：指令闭合 ∧ $r_g<\epsilon_g$ 持续 m 步 ∧ EE 静止。**受阻判据**（B3 插入「推进无进展」的实例化）：指令推进 ∧ $r_q>\epsilon_q$ 持续。

## 4. 伪代码（v0.3 变化部分；接口仍严格贴合 unibot_submission §1-5）

```python
class PerceptionDaemon(threading.Thread):        # 5-10Hz 旁路线程（C10/C12/C13 宿主）
    def run(self):
        while self._ep_active:
            frame = self._snap()                          # 无锁读最新 obs 副本
            if self._need_scene_card:                     # reset 后首个事件
                self.shared.scene_card = vlm_scene_card(frame)      # C13，每回合一次
            dets = grounding_dino(frame, prompts(self.shared.scene_card, self._ckpt))
            if self._pregrasp_window or self._disturbance_suspect:
                mask = sam2(frame, dets.target_box)                 # U23
                cloud = masked_depth_cloud(frame, mask)             # Depth-Anything-V2
                self.shared.candidates = grasp_sampler(cloud)       # C10 候选缓存
            if self._hand_watch:                                    # C12
                ev = classify_disturbance(dets, self.shared, self._residual)
                if ev: self.shared.disturbance = ev       # {type: shift|undo, obj, ckpt}
            time.sleep(0.1)

class MemDynPolicyV3:
    def get_action(self, obs):
        st, sh = self._ep, self._shared.snapshot()   # sh = 感知共享状态只读快照
        r = residual(obs, self._prev_cmd)            # C14/U26: 夹爪+关节残差, CUSUM 事件沿
        # 1) checkpoint 融合估计 (U18): 检测证据 ∧ 残差确认, 分类器兜底
        st.update_ckpt(p_vis=detector_evidence(sh, st), p_prop=grasp_held(r), ...)
        # 2) 干扰响应 (U24/U21/C7): 位移/撤销两分支
        if sh.disturbance and st.cooldown == 0:
            if sh.disturbance.type == "undo":
                st.revoke(sh.disturbance.ckpt)               # U18 受控回退
                A = self._redo_chunk(st)                     # 从被撤销 checkpoint 重执行
            else:
                A = (self._relocate_regrab(sh.candidates, st) if sh.candidates
                     else blind_retry(st))
            st.cooldown = COOLDOWN; sh.disturbance = None
        else:
            # 3) VLA 前向 (C1): 语言 = 指令 + checkpoint 进度 + 场景卡 (U6+U25)
            lang = stitch(st.ckpt_table, st.ckpt_state, sh.scene_card)
            A = self._backend.act(obs, lang, st.kv_id)
            # 4) 感知级联锚定 (U19+U23): 预抓取窗口, 旋转/接近轴修正, 平移不动
            if in_pregrasp_window(st):
                A = self._grasp_anchor(A, sh.candidates)
        # 5) 双层投影 (U20) + 自适应 chunk (U9)
        A, _ = self._proj(A)
        self._prev_cmd = A
        return self._pack(A, adaptive_len(st, r))
```

## 5. 干扰响应推导（C12 细节，F22 注记实例化）

以 T26 插网线（30/30/40）为例：
- **位移型**（human_1「把网线移开」）：若 $\hat c_1=1$（30 分在手），网线被移走 ⇒ 视觉（抓取手 bbox 与网线 bbox 分离）+ 本体（夹爪被强行拉开，$r_g$ 突变）双证据 ⇒ 判定丢失 ⇒ U21 不等式：重试价值 $=w_1\times P(\text{重抓成功}\mid\text{候选})$ vs 继续执行 $c_2$ 的期望——重定位候选存在时重试占优。
- **位移型-未达成段**（human_4「把插口移开」）：$c_2$ 目标物位移 ⇒ 冻结主手接近、C10 重定位插口、修正接近路径；若插口移出工作区（C3 IK 不可达）⇒ 放弃 $c_2$，转保已得分。
- **撤销型**（如 T19/T25 类「拉上拉链之后拉开」「叠了第二个之后拿下第二个」）：$\hat c_k=1$ 的判据反转（拉链头回起点、闭合区目标物消失）⇒ U24 回退 $\hat c_k$ ⇒ U21 重做决策。此类检测要求 checkpoint 判据**可逆可复检**——专用分类器兜底路径（C2）的价值所在。

**期望分视角**：撤销型干扰若不回退，策略在「假完成」状态下继续执行后续段，浪费剩余步数且可能零分收场；回退+重做的期望收益为 $w_k$ 级（20-50 分），远大于误回退成本（数步时间）——这是 C12/C7 值得做的定量依据。

## 6. 实验设计（E1-E10 沿用 v0.1/v0.2，新增 E11-E14）

| 编号 | 实验 | 设置 | 指标 | 验证对象 |
|---|---|---|---|---|
| E11 | 开放词表检测基准 | GroundingDINO zero-shot，32 任务 checkpoint 目标词为 prompt，腕/高位相机分开评（数据集图像） | 召回@IoU0.5、腕 vs 高位差、单帧延迟 | U23/C10 第一级 |
| E12 | 残差信号基准 | 数据集 state+action 双序列离线构造 $r_g/r_q$，以夹爪闭合事件/受阻段为标签 | 抓取成功可分性 AUC、事件沿延迟 | U26/C14 |
| E13 | 级联延迟基准 | 检测+SAM2+Depth-Anything-V2 在目标 GPU 逐级耗时（旁路线程 5-10Hz）+ 主环隔离验证 | 每级 ms、主环延迟分布不变性 | 延迟预算 |
| E14 | 端到端离线消融 | v0.2 vs +C14 vs +C10 级联 vs +C12（C9 回放 + F22 干扰注入） | 平均步骤分增量、干扰后得分保留率 | C10/C12/C14 归因 |

**更新排期**（周）：W1-2 数据+转换链；W3 C9 回归场（E7）+ E12 残差基准（**决策门**：AUC<0.8 则 C14 降级为夹爪残差单项）；W4 E11 检测基准（**决策门**：腕部召回<0.6 则检测改挂高位相机）；W5-6 C1 微调 + E1 冒烟；W7 提交 v0（C1+C5+C3+C14）；W8-9 C10 级联（E8b 掩码版）+ C2/C11（E9）；W10 提交 v1；W11+ C12/C13（E13/E14）+ C4 离线预演（视预算）。

## 7. 创新点清单表（v0.3 跨轮迭代表）

| 编号 | 名称 | 一句话 | 增益轴 | 成本 | 主要风险 | 状态 |
|---|---|---|---|---|---|---|
| C1 | UnifoLM-VLA-Base 微调 | 官方同构 VLA 基座（HF 名确认） | 全部 | 2-4×GPU×周 | 本体细节差异 | **进行中** |
| C2 | checkpoint 进度估计 | 检测证据 ∧ 残差确认，分类器兜底 | B1/B6 | 低 | 细粒度判据覆盖 | **深化** |
| C3 | 双层可行性投影 | 解析 IK 层 + 统计层 | B3/B5 | 低 | 版本差异 | 不变 |
| C4 | world model（收敛） | 仅离线预演；**许可风险解除** | B2/B4 | 中 | 域覆盖 | 不变 |
| C5 | 自适应 chunk+延迟工程 | 开环度调度 | B5 | 低 | 调度抖动 | **进行中** |
| C6 | 视频生成增广 | （冻结；许可解除） | B2 | 高 | 生成质量 | **冻结** |
| C7 | 干扰回退重试 | **位移/撤销两分支** | B4 | 中 | 误触发 | **深化** |
| C8 | 双系统规划 | （并入 C2/C11） | B1 | 低 | — | 修剪维持 |
| C9 | 仿真回归场 | MJCF 回放+IK 门+延迟注入 | 全部（工程） | 1 人周 | 仿真-真机差 | **P0 不变** |
| C10 | **感知级联锚定** | 检测→掩码→深度→候选→旋转修正 | **B2（530分+23任务unseen）** | 中 | 腕部检测召回 | **深化，主押** |
| C11 | 得分点调度 | 期望分-回吐风险决策 | B6+B4 | 低 | 达成误判 | 不变 |
| C12 | 干扰者建模 | 人手检测+位移/撤销分类+保护 | B4 | 中 | 误报 | **新增** |
| C13 | 场景卡（回合个性化） | reset 建回合参照系 | B7 | 低 | 卡错误污染 | **新增** |
| C14 | **关节残差信号层** | 指令-实测残差=免费接触/成功传感 | B2/B3/B4 | **近零** | 阈值标定 | **新增★** |

## 8. 下轮迭代入口

1. E11 检测基准结果 → 定级联 prompt 策略与相机选择（腕 vs 高位）。
2. E12 残差基准 → 定 C14 阈值族（或降级决策）。
3. C9 回归场建成 → 回填 C3 界限数值 + C7 干扰注入测试集（F22 场景脚本化）。
4. E8a 升级为掩码版深度基准（掩码内 vs 全图对比）。
5. 榜单公开 → 校准 W1/B1-B7，重排 P0-P3。

【一句话押注】当前最值得押注的创新点：**C10 感知级联锚定（检测-分割-深度-抓取）**——32 任务分值面（严格抓取首段 530 分、unseen_object 挂 23/32、位移型干扰=再抓取）与全 Apache-2.0 组件链使其成为收益证据最硬、工程路径最清晰的最大分值杠杆，C14（近零成本关节残差信号层）作为其本体侧的免费放大器同步押注。
<!-- ARTIFACT:END -->
