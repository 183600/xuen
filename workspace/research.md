<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B10（灵感循环 · 意图识别 / 传感器融合 / 行为树）

**本轮随机灵感词**：意图识别、传感器融合、行为树

**消歧说明**：沿用 UB-B6..B9 确认的「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，32 真机桌面任务）为唯一对象。本轮为灵感循环新实例的第 1 轮，但研究状态跨实例连续，顺延编号 UB-B10。本轮实时抓取复核（检索日期 2026-12-04）：提交仓库 README 全文复抓（接口零变更：4 路 RGB 相机 480×640、双臂 7DoF、EE 位姿、夹爪开度、下身 15 维、语言指令每 episode 唯一不变；观测中**无深度/力觉传感器**；评测逐网络步调用、延迟与动作统计纳入可信度条款）、HF org 全量清单（8 模型 24h 零新增、262 公开数据集、unibot-v1-challenge 匿名 401 维持 gated 且从公开列表隐藏）、挑战赛/排行榜页（SPA 空壳 ~7.4KB，公开竞争情报进一步收缩）、WLA-1.0 项目页（live，ER-1/ER-Flow/RVQ/MMDiT 关键词在位）；官方公告页本轮复抓 HTTP 501（本环境网络受限），五泛化场景事实（F-B906）维持 B9 继承状态。获得 6 条一级事实（F-B1001..F-B1006），其中「官方观测模态清单」直接决定本轮传感器融合的全部设计空间。

**本轮定位与继承关系**：承接 UB-B9（OpenSkill-VLA），顺延编号 UB-B10，开启「IntentBT-Fusion（意图三层识别 × 置信门控融合总线 × 行为树执行脚手架）」子线（命题 P-B1001 起、风险 R-B1001 起、事实 F-B1001 起、实验 e-B100 系列）。三个灵感词的转译（转译依据 F-B901..F-B907 + 本轮实时核实 F-B1001..F-B1006）：

- **意图识别** → 官方接口三事实决定转译方向：①语言指令每 episode 唯一且全程不变（F-B1001）——任务意图在 reset 时一次求解，是全 episode 杠杆最高的单次决策；②32 任务固定（F-B905 继承）——意图不是开放集识别而是 TaskSpec 变体消歧；③人为干扰是官方五场景之一（F-B906 继承）——"他人意图识别"与"任务意图识别"同为一级需求。正确转译是**意图三层识别栈（I3）**：L1 任务意图消歧（指令+初始帧 → K≤3 变体假设晚绑定，价值仲裁 + post_check 重开协议）、L2 相位意图前瞻（π_next 预测驱动 ER-1/技能检索预取，把 B9 的反应式预取升级为预测式、延迟完全隐藏）、L3 人因意图三类（干扰/协助/无关，0.5s 轨迹锥 + 双帧确认 + 类别迟滞，映射 BT 人因响应子树：让位/协同递送/继续）。
- **传感器融合** → README 观测模态清单（F-B1001）是本轮最大约束红利：官方只给 4 路 RGB + 双臂关节/EE 位姿/夹爪/下身 15 维本体 + 语言，**无深度、无力觉**——融合不是"更多硬件"而是"同一组原始信号的更聪明组合"，且所有竞争者信号集相同，融合质量即差异化本身。正确转译是**置信门控多源融合总线**：全部测量源客户端构造（SGBM 伪深度=免费深度、本体跟踪残差 ‖a_cmd−state‖=免费触觉/扰动代理、ER-Flow mask 预测残差=免费异常计、技能 post_i 期望态、人手检测、ER-1 语义先验），每源在线可靠性 w_m(t) + χ² 新息门控，异构源（本体）对冲视觉相关失效；破解"人手挡相机"悖论（视觉恰好在你最需要它时失效 → 本体残差+预测残差顶上）；s_fusion 并入 κ 异常维重组（8 维不变）；模态 dropout 训练保单源失效鲁棒。
- **行为树** → BT 在选手侧 PolicyService 进程内运行（F-B1001：策略类由选手实例化部署，评测方只经网络调 get_action），纯符号编排零模型变更、零 API 变更——三个词里合规风险最低、工程最便宜。正确转译是**BT 执行脚手架**：由 TaskSpec 工厂（IP-B503）编译 32 棵树，节点 {SEQ/FB/PAR/COND/ACT}，ACT 叶=VLA 块执行（T_a=8 不变），条件全部读融合总线黑板（µs 级符号求值）；核心升级：块间延续从 h_sched(φ) 计数器开环改为 progress_delta 证据门控（抓取失败早发现、废步 −20% → 步骤分），每相位挂恢复子树四型（Retry 重接地/BackOff 退避/Yield 让位/Handover 协同），失败归因从信号级升级为节点级（B307）。

**本轮实时核实事实（检索日期 2026-12-04，全文/全量抓取）**：
- F-B1001：提交仓库 README 复抓零变更：策略类三成员（metadata 属性/get_action/reset）；obs 键=cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist（均 480×640 RGB）+ left_arm[7]/right_arm[7] + EE 位姿[6]×2 + 夹爪[1]×2 + lower_body[15] + language（str，每 episode 唯一不变、无时间轴）；action_chunk_size ≥1 自选；**观测模态中无深度、无力觉**；评测"逐网络步调用，记录每步延迟与内容，延迟变异性与动作统计规律纳入结果可信度评估"。来源：raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（live 全文）。
- F-B1002：HF org 全量：模型 8 个（WMA-0-Base/Dual、VLM-Base、VLA-Base、VLA-Libero、ER-1、ER-Flow、WLA-1.0-Base）24h 零新增；公开数据集 262 个、名称含 unibot 者为零；unibot-v1-challenge 直接 API 探测 401（gated，且从公开列表隐藏）。来源：HF API（live）。
- F-B1003：unibot.unitree.com challenges/leaderboard 复抓均为 ~7.4KB SPA 空壳（无 title 无数据，动态加载/bot 防护加强）——公开竞争情报进一步收缩，「榜首 <30%」维持用户侧情报/继承状态。来源：live（诚实登记）。
- F-B1004：WLA-1.0 项目页 live（119KB），ER-1/ER-Flow/RVQ/MMDiT 关键词在位——F-B901/F-B902 架构谱系事实稳定。来源：unigen-x.github.io/unifolm-wla.github.io（live）。
- F-B1005：官方公告页（news.qq.com 20260710A09S2Q00）本轮复抓 HTTP 501（本环境网络受限）；五泛化场景/DAPTO 2（F-B906）维持 B9 继承状态（2026-12-03 live 抓取）。诚实登记。
- F-B1006：DuckDuckGo/Bing 搜索通道被 bot 墙拦截（无有效结果）——新闻面核实受限，本轮以官方仓库/HF/项目页为唯一情报源。

**继承修正（诚实登记）**：①IP-B903e 人因对策从"二值预判"升级为"三类意图"（I_human：干扰/协助/无关），s_collision 并入规则不变（κ 8 维不变）；②IP-B802 的 PoseHead+EKF 从"单一估计器"升级为"融合总线的输出之一"（测量源登记表化，四重门控维持）；③IP-B801 调度语义修订：h_sched(φ) 计数开环 → BT 条件门控延续（T_a=8、守卫后缀、安全投影一字不动——修订的是"块间怎么接续"，不是"块内怎么执行"）；④IP-B902 的 ER-1 预取从"检测到切换才预取"升级为"π_next 预测提前预取"（延迟完全隐藏，未命中退回反应式双保险）。

**直觉与动机**：

1. **观测模态清单是官方递给"融合"的题面**。无深度、无力觉、4 路 RGB + 本体——所有竞争者都在同一组信号上做文章；谁先把"跟踪残差=免费触觉、SGBM=免费深度、预测残差=免费异常计"这三类客户端可构造的虚拟传感器做出可靠性加权融合，谁就在干扰物/未见物品/人为干扰三个场景拿到结构性优势。
2. **意图是"每 episode 一次"的最高杠杆决策**。指令不变（F-B1001）意味着 L1 在 reset 时一次求解就能锁定全 episode 的目标假设；K≤3 晚绑定 + 重开协议的成本几乎为零，而错误代价是整个 episode——信息/算力比最高的模块。
3. **BT 是把既有组件"接线"而不是"加件"**。守卫后缀、κ 门控、post_check、B405 恢复、技能回退全部已存在；BT 只是把散落的 if-else 组装成可审计的反应式结构，并把块间接续从开环变证据门控——工程量最小、单权重红线零接触、且直击步骤分（废步率）。
4. **三词天然是一个闭环**：意图定目标（写黑板 bb）、融合守信念（供条件真值）、行为树排动作（读真值做分支）——分支结果又反过来改变意图观测（如 Yield 后人因意图重估），形成感知-认知-行动的小闭环。
5. **耦合到 B9 资产零浪费**：I_phase 预测直接驱动 ER-1 异步预取（IP-B902）；I_human 升级 s_human 语义（IP-B903e）；post_check/技能回退成为 BT 的 COND/FB 节点（IP-B901）；ER-Flow mask 残差成为融合总线虚拟传感器（IP-B904 第 4 用途）；废步收缩直接改善步骤分与 Q_score。

**关键洞见**：
- A-B1001（意图识别→I3 三层栈）：L1 晚绑定消歧（价值仲裁+重开预算 1）+ L2 相位前瞻（预测式预取）+ L3 人因三类（响应映射），全小头（~2M params）、缓存特征上运行、episode 首调外常态 <1ms。
- A-B1002（传感器融合→置信门控融合总线）：六源登记表（3 实体+3 虚拟）、每源可靠性 w_m(t)、χ² 新息门控、本体异构对冲、κ 重组 8 维不变、模态 dropout 训练。
- A-B1003（行为树→BT 执行脚手架）：TaskSpec→32 棵树、条件读黑板、块间证据门控（progress_delta）、恢复子树四型、仲裁分层（安全投影>BT>技能先验>VLA 自由，BT 只能降 h 不能注入动作）、节点级归因。
- A-B1004（预测式预取）：π_next 把 ER-1 80–150ms 查询完全藏进块执行窗口，切换点延迟增量趋零；未命中退回反应式（单调改进）。
- A-B1005（合规与回退）：BT/I3/融合总线全部客户端符号或小头，单权重不变、API 不变、恢复动作 OTG 包装保持交互平滑（可信度条款 F-B1001）；Q-B1001/Q-B1002 申报边界提前登记。

**本轮最大风险**：**意图误判 × BT 锁定的层级放大（R-B1001）**。L1 在 reset 消歧错误 → BT 挂错变体子树 → 每块延续谓词在同一错误目标上"证据门控"也可能持续通过（接近错误目标同样是"有进展"）→ 直到 post_check/抓取失败才纠，比 B9 的块级开环放大更持久。缓解：①K≤3 假设晚绑定 + 价值仲裁（Q 值 × 先验）；②重开预算 1（post_check 失败触发，此后价值 argmax 锁定）；③假设后验下降即触发 BT 子树重评；④e-B100 门禁：干净 ≥95% / 改述 ≥85% 才允许 L1 在线启用，否则降级单假设 + ER-1 慢通道纠偏。

**子轮预告与灵感词预案**：延续 B9 预埋（多智能体/双臂冲突消解、课程学习、模型合并/LoRA 组合）+ 新增：①模仿学习/示范校正（若出现"示范/校正/遥操"类词，与 BT 恢复子树的"人工示范修复"衔接）；②注意力机制/稀疏化（若出现"注意力/稀疏/token"类词，与融合总线注意力加权衔接）；③强化学习/在线适应（若出现"强化/适应/在线"类词，与飞轮 IQL 线衔接）。

**结尾一句话**：本轮最值得押注的创新点是"**BT 执行脚手架（A-B1003）× 意图三层识别栈（A-B1001）**"——前者把已有的守卫/门控/恢复组件接线成块间证据门控的反应式执行层，以近零工程与零模型变更修复 T_a=8 开环暴露这一从 B8 起的结构性短板（废步 −20% 直击步骤分、恢复子树直击人为干扰场景）；后者用每 episode 一次的 K≤3 晚绑定消歧锁定全 episode 目标假设、用 π_next 预测把 ER-1 异步预取升级为预测式——二者共同跑在置信门控融合总线（A-B1002）这块新感官地基上，全部客户端实现、单权重合规，直击"榜首 <30%"背后的执行鲁棒性瓶颈。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · IntentBT-Fusion（意图识别 / 传感器融合 / 行为树 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 OpenSkill-VLA（UB-B9）线上推进，开启「IntentBT-Fusion」子线；整体覆盖上轮产物，继承全部骨架资产，并对调度语义/人因对策/预取机制做诚实修订（依据本轮实时核实 F-B1001..F-B1006）。主清单每点含动机、差异、可行性、资源、步骤与风险。

### 0.1 本轮新增核心点

**IP-B1001 意图三层识别栈 I3（Intent Stack；本轮主投注，升级 IP-B903e/B701）**
- 动机：语言指令每 episode 唯一不变（F-B1001）→ L1 在 reset 一次求解即锁定全 episode；人为干扰为官方五场景（F-B906 继承）→ L3 与 L1 同级重要；相位切换是 B9 全部昂贵机制的触发点 → L2 前瞻化。
- 与现有方案差异：B9 的 K≤3 是"空间位置假设"；本点是"任务变体级假设 + 价值仲裁 + 重开协议"；B9 的 s_human_pre 是二值；本点是三类意图 + 响应映射；B9 的预取是反应式；本点是预测式。
- 结构：
  - L1 任务意图消歧：p(v_k | lang, obs_0)，K≤3 假设；v_k = prior(lang 匹配) × Q̂_k(IQL 价值头, IP-B805)；commit 条件 max posterior ≥0.8 或首次接触事件；重开预算 r=1（post_check 失败触发，此后 argmax 锁定）。
  - L2 相位意图前瞻：π_next = CE 头([z_ctx; π_phase 历史])，horizon 1–2 次转移；驱动预取（IP-B1004）。
  - L3 人因意图：人手检测 → 0.5s 轨迹锥 + 三类 {interfere 干扰, assist 协助, irrelevant 无关}；特征=人手-TCP 相对速度/方向/距离/工作空间交叠；双帧确认 + 类别迟滞（切换需新类后验 >0.7 连续 2 帧）；映射：interfere→Yield、assist→Handover、irrelevant→continue；v1 规则版（速度/方向阈值）先行、v2 蒸馏版 behind flag。
- 训练：L_task=InfoNCE（episode 指令-初始帧正对/跨任务负对，32k episodes）；L_phase=转移 CE（自监督）；L_human=规则标签蒸馏（官方帧人手贴回协议）。
- 所需资源：小头 ~2M params ×3；训练 ~2h；工程 2 天；接口全部复用（lang_emb/z_ctx/feat_cache 已有）。
- 落地步骤：①L1/L2 训练（官方数据自监督）→②L3 规则版 + 贴回评测 →③黑板 bb 接口定义 →④e-B100/e-B103 门禁 →⑤在线启用 flag 分级（L1 门禁不达标降级单假设）。
- 风险：L1 误判层级放大（R-B1001）、L3 监督最弱（规则版先行）、L3 误报拖慢（P-B1005 门禁）。

**IP-B1002 置信门控多源融合总线（Fusion Bus；本轮主投注，升级 IP-B802/B303 κ）**
- 动机：观测无深度/力觉（F-B1001）→ 全部竞争者同一信号集，客户端构造虚拟传感器是唯一差异化空间；干扰物/未见物品/人为干扰三场景的失败根源都是"某测量源在该场景下恰好失效"。
- 六源登记表（全部客户端可得）：

| 源 | 内容 | 失效模式 | 可靠性 ρ_m | 备注 |
|---|---|---|---|---|
| m1 | SGBM 伪深度（cam_high L/R 立体对） | 无纹理/反光/未见物品 | 视差置信+纹理度 | 免费深度 |
| m2 | 腕相机 ROI 相对位姿 | 抓取期自遮挡 | 遮挡 flag+曝光 | — |
| m3 | 本体跟踪残差 ‖a_cmd[t−k..t]−state[t]‖_Λ（接触/扰动代理） | 弱接触分辨率低 | 频带能量比 | **独立于视觉——异构对冲锚点** |
| m4 | 人手检测（视觉） | 人手挡相机悖论 | 检测置信+轨迹连续性 | — |
| m5 | 预测残差虚拟传感器：ER-Flow mask 预测区 vs 实际特征残差 + 技能 post_i 期望态偏差 | 模型域差 | 残差能量归一 | 免费异常计 |
| m6 | ER-1 语义（慢速异步）：指代先验/在场判断 | 域差（T-B901 门控） | — | **仅作先验不作量测（防双计）** |

- 融合机制：目标位姿 EKF 多源化，R_m(t)=R̄_m/w_m；χ² 新息门控（ν^T S⁻¹ ν < χ²₀.₉₉）剔除野值（干扰物假阳性）；m4 失效时 m3+m5 顶上（破解人手挡相机悖论）。
- κ 重组：s_fusion=归一化跨源不一致度；s_anom' = max(s_anom, γ·s_fusion)，γ=0.7；**κ 维度数 8 不变**。
- 训练：模态 dropout 15%（BC/IQL 微调期）+ κ 信号噪声注入；dropout 率扫描 {0, 0.05, 0.15}。
- 所需资源：工程 1.5 天；训练 +0.3h/轮；零新增在线模型、零新增显存。
- 落地步骤：①源登记表与 ρ_m 实现 →②EKF 多源化 + χ² 门 →③s_fusion→κ 重组 →④dropout 训练 →⑤e-B101。
- 风险：视觉源误差相关（R-B1002，m3 异构对冲）、dropout 稀释（R-B1005，回归 ≤0.5pt 门禁）。

**IP-B1003 行为树执行脚手架（BT Scaffold；本轮主投注，修订 IP-B801 调度语义）**
- 动机：T_a=8 块内开环是从 B8 起的结构性短板（F-B801 继承）；块间接续目前是 h_sched(φ) 计数器开环——抓取失败要等块预算耗尽才被发现；BT 把"怎么接续"变成"证据门控"，零模型变更、零 API 变更。
- 与现有方案差异：不是新模型/新范式，而是把守卫后缀、κ 门控、post_check、B405 恢复、技能回退从散落 if-else 组装为可审计的反应式结构；修订的是块间接续语义，块内执行（T_a=8、守卫后缀、安全投影）一字不动。
- 结构（由 TaskSpec 工厂 IP-B503 编译 32 棵树）：
  - 节点类型 {SEQ, FB, PAR, COND, ACT}；根 = FB[安全中止, MainSeq]。
  - 每相位 = SEQ[COND(pre), ACT(VLA 块 ≤H_n，逐块延续谓词 c_n(bb)), FB[恢复四型]]；恢复四型 = Retry(融合总线重接地，≤2 次) / BackOff(退 5cm 减速再近) / Yield(人因干扰让位) / Handover(人因协助协同，B405 例程为叶)。
  - 双臂任务 PAR + 同步栏（双臂相位条件均 pass 才推进）。
  - 条件集（µs 级符号求值，全读黑板 bb）：ekf_converged(Σ≤Σ_max)、roi_locked、gripper_closed_conf(本体 m3)、post_check(技能 IP-B901)、human_clear、visibility_ok、progress_delta（块间目标位移 <ε 连续 2 块且非接触相 → 拒绝延续触发恢复）。
  - 仲裁分层：安全投影（OTG/clip，绝对优先）> BT 分支（块边界截断/切换，只能降 h 不能注入动作）> 技能 FiLM 先验 > VLA 自由。
  - 归因：失败 episode → (failed_node, failed_cond, 相位, 物体) → B307 语义化。
- 所需资源：BT 编译器（TaskSpec→树 DSL）1.5 天；条件实现复用既有门控；e-B102 0.5 天。
- 落地步骤：①树 DSL 与编译器 →②条件集接线融合总线 →③恢复子树四型（OTG 包装）→④块间延续谓词替换 h_sched 计数 →⑤节点级归因 →⑥e-B102。
- 风险：阈值脆性（R-B1003，条件概率化）、交互模式审查（R-B1006，OTG 包装 + Q-B1001）、变体错挂子树（R-B1001）。

**IP-B1004 意图驱动预测式预取（Intent-Driven Prefetch；升级 IP-B902 异步通道）**
- π_next 命中下一相位（max_φ≠φ_now p(φ)>0.6）→ 提前 submit ER-1 异步查询/技能检索预热/夹爪预形变/h 调度；命中即延迟完全隐藏（B9 反应式 80–150ms 与块执行重叠 → 预测式零等待）；未命中退回反应式（双保险，单调改进 P-B1006）。
- 资源：0.5 天；风险：预测错→浪费一次预取（幂等无害）。

**IP-B1005 融合一致性训练（Fusion-Aware Training；新增训练策略）**
- 模态 dropout 15% + κ 噪声注入 + L_consist（mask 预测 vs 实际残差自监督，λ_consist=0.05）+ BT 节点关键度加权 BC（insert 1.5 / approach 1.0，温和）；不改架构、单权重。
- 资源：0.5 天 + 每轮 +0.2h；风险：R-B1005。

**IP-B1006 BT-归因对接与飞轮 v4（升级 IP-B905/B303/B307）**
- B307 归因器：信号级 → 节点级（failed_node/failed_cond）；B303 登记新增：I_task 提交延迟/重开次数、π_next 命中率、I_human 三类触发率、s_fusion 分布、BT 恢复子树触发率/成功率、废步率。
- Q_score 权重不变（0.32/0.24/0.14/0.15/0.10/0.05，避免指标扰动）；技能库 fail_stat 增加"恢复子树成功率"维度；飞轮链路复用，版本号 v4。

### 0.2 继承点状态（不推倒重来；含诚实修订）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B901 技能 token 检索库 | 保留 | 检索触发点挂 BT 相位节点；post_i 成为 COND 条件与 m5 期望态 |
| IP-B902 ER-1 空间推理副脑 | 升级 | 预取反应式→预测式（IP-B1004）；语义输出 m6 作先验（防双计） |
| IP-B903 五场景对策矩阵 | 升级 | e) 人因：二值预判→三类意图+响应映射（IP-B1001 L3）；a)–d) 机制不变、条件真值改由融合总线供 |
| IP-B904 ER-Flow mask 蒸馏 | 保留 | 蒸馏/掩码/重排三用途不变；预测残差新增第 4 用途（m5 虚拟传感器） |
| IP-B905 飞轮 v3 | 升级 | v4：+节点级归因、恢复子树统计（IP-B1006）；Q_score 权重不变 |
| IP-B906 社区资产/合规 | 保留 | 许可登记不变；新增 BT/I3 客户端符号组件申报边界（Q-B1002） |
| IP-B801 固定形状守卫分块 | **修订** | T_a=8/守卫后缀/安全投影不变；块间接续 h_sched 计数→BT 条件门控 |
| IP-B802 目标相对位姿接地 | 升级 | 单一 EKF→融合总线输出（IP-B1002）；四重门控维持 |
| IP-B803 mask 蒸馏 / IP-B804 重排 | 保留 | 不变 |
| IP-B805 质量打分器/块级 IQL | 保留 | 价值头新增 Q̂_k 供 L1 仲裁 |
| IP-B701 Context-Memory/Task-Graph | 升级 | Task-Graph 具体化为 BT 编译；z_ctx 供 I3 |
| IP-B702 动作头 / IP-B703 飞轮 | 保留 | 不变 |
| IP-B601 OV-Obj / IP-B501 R-MPC / IP-B502 部署栈 | 保留/扩链 | 部署栈 +BT/I3 CPU 进程与黑板 |
| IP-B503 规格工厂 | 深化 | 新增 bt_config（H_n、ε、恢复参数、条件阈值） |
| IP-B303/B306/B307 | 升级 | κ 8 维不变（s_fusion 重组）；归因器节点级化 |
| 其余 B101/B203/B204/B401/B404/B405/B406/B304 | 保留 | 全量继承；B405 恢复例程成为 BT Handover/Yield 子树叶 |

### 0.3 本轮修剪（明确不做）

- **端到端 BT 学习/BT 神经合成**：32 任务固定，TaskSpec 编译足够；学习 BT 引入不可审计风险。
- **在线大 LLM 意图理解**：L1 用小头 + lang_emb；大模型仅离线（ER-1 已覆盖）。
- **新增硬件传感（力觉/触觉/深度相机/事件相机/音频）**：官方观测模态固定（F-B1001），加了无接口；维持 B6 起修剪。
- **层次强化学习/选项框架训练**：BT 是符号编排非学习选项；单权重红线。
- **κ 维度扩张**：s_fusion 并入重组，8 维不变（校准爆炸风险）。
- **意图高频在线重规划风暴**：L1 重开预算 1 次；L2 仅相位粒度；L3 类别迟滞——防抖动。
- 继承：在线副脑主路径、硬路由 MoE、零样本新技能、外部数据混入策略训练、WMA-0 在线 rollout、大幅重训主干、视频生成（Q-B602）。

## 1. 赛事事实核查表（增量，检索日期 2026-12-04）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B1001 | README 复抓零变更：三成员接口；obs=4×RGB(480×640)+arms[7]×2+EE pose[6]×2+gripper[1]×2+lower_body[15]+language（每 episode 唯一不变、无时间轴）；action_chunk_size≥1 自选；**无深度/力觉模态**；评测逐网络步调用、记录每步延迟与内容、延迟变异性与动作统计规律纳入可信度评估 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（live 全文） | 新增 |
| F-B1002 | HF org：8 模型 24h 零新增（WMA-0-Base/Dual、VLM-Base、VLA-Base、VLA-Libero、ER-1、ER-Flow、WLA-1.0-Base）；262 公开数据集、含 unibot 名称为零；unibot-v1-challenge 直接 API 401（gated 且公开列表隐藏） | HF API（live） | 新增 |
| F-B1003 | challenges/leaderboard 复抓均 ~7.4KB SPA 空壳（无 title 无数据，bot 防护加强）——公开竞争情报进一步收缩；「榜首 <30%」维持用户侧情报/继承状态 | unibot.unitree.com（live） | 新增（诚实登记） |
| F-B1004 | WLA-1.0 项目页 live（119KB），ER-1/ER-Flow/RVQ/MMDiT 关键词在位——F-B901/F-B902 架构谱系稳定 | unigen-x.github.io/unifolm-wla.github.io（live） | 新增 |
| F-B1005 | 官方公告页复抓 HTTP 501（本环境网络受限）；五泛化场景/DAPTO 2（F-B906）维持 B9 继承（2026-12-03 live） | news.qq.com/rain/a/20260710A09S2Q00（501） | 新增（诚实登记） |
| F-B1006 | DDG/Bing 搜索通道被 bot 墙拦截（无有效结果）；本轮情报源=官方仓库/HF/项目页 | html.duckduckgo.com（拦截） | 新增（诚实登记） |
| 继承 | F-B901..F-B907、F-B801..F-B806、F-B601..F-B706 全量（红线等条文维持；接口复抓无变更） | — | 继承 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B1001 | 观测无深度/力觉（F-B1001） | 融合总线全部客户端构造：SGBM 伪深度（cam_high 立体对）、跟踪残差虚拟触觉、预测残差虚拟异常计；与竞争者同信号集 → 融合质量即差异化 |
| D-B1002 | language 每 episode 唯一不变（F-B1001） | L1 任务意图 reset 一次求解即可；每 episode 一次 ~0.5ms 头部开销换全 episode 目标锁定 |
| D-B1003 | action_chunk_size ≥1 自选（F-B1001） | T_a=8 保持；BT 块间截断=块内守卫后缀/减速实现，不违反 chunk 语义（Q-B1001 登记） |
| D-B1004 | 逐步调用+延迟/动作统计可信度条款（F-B1001） | BT/I3 开销必须可忽略（P-B1004 门禁 <0.1ms）；恢复动作 OTG 包装保持平滑；B303 记录恢复触发率备查 |
| D-B1005 | EE 位姿/夹爪/下身 15 维全在 obs（F-B1001） | m3 跟踪残差可直接计算（a_cmd 客户端自有）；双臂同步栏条件可用下身状态 |
| D-B1006 | 模型/榜单 24h 零变化 + SPA 空壳（F-B1002/F-B1003） | 竞争情报策略维持 D-B907：官方口径 + 首轮真机成绩自建基线；gated 数据集获批即缓存（R-B906 继承） |

## 3. 形式化定义

### 3.1 符号（在 UB-B9 §3.1 基础上新增）

- **黑板**：bb = {v*, p(v*), d̂, n̂, Σ, φ, π_next, I_human, visibility, w_{1..6}, s_fusion, prog_delta}；I3 写、BT 读、融合总线供真值。
- **假设集**：H = {(v_k, p_k, Q̂_k)}_{k≤3}；commit 当 max_k p_k ≥ 0.8 或首次接触；重开预算 r=1；锁定后 v* = argmax_k p_k·Q̂_k。
- **融合总线**：状态 x（目标相对位姿）；测量 z_m, m∈{1..6}；R_m(t)=R̄_m/w_m(t)；新息 ν_m=z_m−H_m x̂，门控 ν^T S_m⁻¹ ν < χ²₀.₉₉(d_m)；w_m=ρ_m(质量特征)∈[0,1]；m3 残差 e_prop=‖a_cmd[t−k..t]−state[t]‖_Λ；m5 残差 e_pred=‖feat(o_t)⊙M*_mask − feat(ô_t)⊙M*_mask‖。
- **s_fusion** = Σ_m w_m·1{ν_m 被门控剔除}/Σ_m w_m；κ 重组 s_anom' = max(s_anom, γ·s_fusion)，γ=0.7。
- **行为树**：B_task = (N, E, bb)；n 类型 ∈ {SEQ, FB, PAR, COND, ACT}；COND g_n(bb)→{pass, fail}；ACT 叶执行 VLA 块 ≤H_n，延续谓词 c_n(bb)=¬(prog_delta<ε ∧ ¬contact_φ) ∧ post_check ∧ ¬recovery_trigger；恢复子树 R_n ∈ {Retry², BackOff, Yield, Handover}。
- **人因意图**：I_human = argmax_{c∈{int, asst, irr}} p_c；输入=人手腕轨迹 ζ_h（0.5s 锥）与 TCP 轨迹几何关系；迟滞：类别切换需新类后验 >0.7 连续 2 帧。
- **π_next**：p(φ_{t+Δ}) 头，CE 训练；预取触发 = max_φ≠φ_now p(φ) > 0.6。
- 继承：技能库/RVQ/ER-Flow mask/背景自增强/Q_score v3/动作块/守卫后缀/EKF/κ 八信号/双门禁 v2/UniBot-Native 五组/TIES/TaskSpec 全量（UB-B9 §3.1）。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ,Ω,Π} E_{D_quality}[1{success} + λ·Σ_k w_k·1{得分点 k 达成}] + β·E_{D_var}[1{success}] + γ·Σ_{g∈五场景} ρ_g·1{succ_g} − η·E[wasted_steps]
s.t. 单权重单策略（BT/I3/融合总线=客户端符号/小头组件；Apache-2.0 模型谱系不变）；T_a=8 固定、每次调用延迟 P99 ≤40ms（BT 求值 <0.1ms、I3 常态 <1ms）；对齐/插入相位 h≤3；L1 commit/重开协议（预算 1）；L3 双帧+迟滞；模态 dropout 15%；融合 m6 仅先验；κ 8 维不变；恢复动作 OTG 包装；安全硬约束最高优先级；技能条件化/ER-1/WMA/背景自增强约束全量继承（UB-B9 §3.2）。

训练分解（新增㉘㉙㉚；①..㉗继承 UB-B9）：
㉘ L_task=InfoNCE(lang, obs_0→变体) + L_phase=CE(π_next)；
㉙ L_human=CE(蒸馏规则标签，贴回协议)；
㉚ L_consist=‖feat(o_t)⊙M*−feat(ô_t)⊙M*‖（λ_consist=0.05）+ 模态 dropout 微调。

### 3.3 算法伪代码

**Algorithm 22: IntentBT-Fusion 在线推理核心（在 UB-B9 Algorithm 19 基础上扩展，新增部分以 ◆ 标注）**

```
reset():
    ...（继承 B9：R_τ^v2, G_task, Q_phase, feat_cache, pose_ekf, hist_proprio,
        skill_index, er_cache, ret_state）
    bt ← compile_bt(TaskSpec, lang)               # ◆ TaskSpec→树（1 棵/episode）
    bb ← init_blackboard()                        # ◆ 意图/融合/相位黑板
    H ← propose_hypotheses(lang_emb, obs_0, K=3)  # ◆ L1：变体假设（~0.5ms）
    bb.v* ← None（未 commit）

each get_action(obs):
    t0 ← tick()
    # --- 感知（继承 B9 固定形状）---
    D_t ← SGBM(stereoL, stereoR); feat_t ← FeatureExt([headL, headR])
    tokens ← TopK(feat_t, k=256)
    ...（OV-Obj/Context-Memory/Contact-Token 全继承 B9）
    # --- 融合总线（◆ 升级 B802）---
    for m in {1..5}: z_m, w_m ← measure_m(obs, hist, a_cmd_hist)  # ◆ 六源登记表
    x̂, Σ ← EKF_fuse(z_{1..5}, w, χ²_gate)                         # ◆ 新息门控多源融合
    s_fusion ← gate_reject_ratio(w)
    κ_t ← recombine_κ(κ_base, s_fusion)                            # ◆ 8 维重组
    bb ← update(bb, x̂, Σ, w, s_fusion)
    # --- 意图栈（◆）---
    if bb.v* is None:
        H ← update_posterior(H, lang_emb, feat_t)                  # ◆ L1 迭代
        if commit_rule(H): bb.v* ← value_argmax(H); bt.rebind(bb.v*)
    π_next ← I_phase([z_ctx; π_phase_hist])                        # ◆ L2 前瞻
    if max π_next > 0.6: prefetch(φ* = argmax π_next)              # ◆ 预测式预取（升级 B902）
    bb.I_human ← I3_human(human_det, ζ_h, TCP)                     # ◆ L3 三类（双帧+迟滞）
    # --- 技能检索（继承 B9：相位切换点）---
    ...（q/NN/FiLM 条件化/post_check 全继承）
    # --- BT 求值与仲裁（◆ 替代 h_sched 计数开环）---
    node ← bt.tick(bb)                          # ◆ µs 级符号求值（当前节点+条件）
    if node.type == COND and not g_node(bb):       # ◆ 条件失败→恢复子树
        branch ← bt.recover(node, bb)              # ◆ Retry/BackOff/Yield/Handover
        if branch == Yield: h ← min(h, 2); v_scale ← 0.3
    h ← min(h_sched(φ)·node.h_scale, h_cap(κ_t, u_pose))   # ◆ BT 只能降 h
    # --- VLA 块生成（继承 B9 五组 × T_a=8）---
    C ← VLA_chunk_head(z_vla, T_a=8, FiLM(π_phase), FiLM_skill(ret_state.s*),
                       ◆ cond=branch_hint(bb))      # ◆ 恢复分支作条件提示
    # --- 守卫后缀与安全投影（继承 B8/B9，绝对优先）---
    C[h:] ← OTG_brake(EKF.forward(·), κ_t, barrier); C ← clip_safety(C, obs)
    # --- 延迟门禁 ---
    if tick()−t0 > 40ms: log_degrade()
    a_cmd_hist.append(C)                            # ◆ 供 m3 残差
    return {left_arm: C[:,0:7], right_arm: C[:,7:14], pivot: C[:,14:21],
            left_gripper: C[:,21], right_gripper: C[:,22]}    # (T_a=8, ·)
```

**Algorithm 23: BT 编译与意图栈离线构建（一次性，新增）**

```
# 1. BT 编译器（TaskSpec→树 DSL）
for task in 32: bt[task] ← Compile(TaskSpec[task]):
    root = FB[SafetyAbort, Seq(phases)...]     # 每相位挂 COND(pre)+ACT(≤H_n)+FB[恢复四型]
    双臂任务: PAR + 同步栏; 参数 H_n/ε/恢复参数 ← TaskSpec.bt_config
# 2. L1/L2 训练（~2h）
L_task: InfoNCE(lang_epi, obs_0_epi 正对; 跨任务负对) on 32k episodes
L_phase: CE(φ_{t+Δ} | z_ctx, π_phase_hist) 自监督
# 3. L3 规则版标定（贴回协议 e-B103）
rules ← {速度/方向/距离阈值→三类}; 校准 interfere recall ≥90% / assist FP ≤10%
# 4. 融合总线标定
R̄_m ← 各源噪声协方差离线估计（官方 episodes）; χ² 阈值按 d_m 查表
```

**Algorithm 24: 飞轮 v4（升级 UB-B9 Algorithm 21，新增步骤以 ◆ 标注）**

```
每轮官方测试后:
    D_new ← rollout_回收 + B307_归因（◆+failed_node/failed_cond、恢复触发率/成功率、
            I_task 提交/重开、π_next 命中率、I_human 触发率、废步率）
    D_quality ← Q_score_v3（权重不变 0.32/0.24/0.14/0.15/0.10/0.05）
    D_chunk ← Chunkify(...); D_pose ← ContactAnchoredLabels(...四重门控维持)
    φ,ψ ← Train(L_IQL_chunked + α·L_CQL + λ_dyn·L_mask + λ_tc·L_chunk_consist
              + L_pose + λ_ret·L_ret + λ_cond·L_cond + ◆λ_consist·L_consist,
              ◆modality_dropout=0.15)
    W* ← TIES_merge(...); int4(...)
    S ← SkillFlywheel(D_quality): 高分组切片→增量聚类→KS p<0.05 入库
      fail_stat 回写 τ_ret; ◆+恢复子树成功率维度
    sim_succ ← Evaluate_Sim(int4(W*), 32×5×3); wm_succ ← Evaluate_WMA(...)
    gen_succ ← Evaluate_Gen(int4(W*), e-B90 五场景扰动协议)
    ◆bt_succ ← Evaluate_BT(int4(W*), e-B102 注入失败协议)
    td_p95 ← ...; ρ ← Corr(sim, wm)
    if sim_succ ≥ base−0.5pt ∧ td_p95 ≤ τ_td ∧ gen_succ ≥ base_gen−1pt
       ∧ ◆bt_succ ≥ bt_base−0.5pt ∧ (ρ ≥ 0.8 → wm_succ ≥ wm_base−0.5pt):
        部署; B303 登记（◆+BT/意图/融合统计全量）
    else: 回滚; B303 登记原因
```

### 3.4 复杂度

| 项目 | UB-B9 | UB-B10 (IntentBT-Fusion) | 说明 |
|---|---|---|---|
| 每次调用延迟 | ≤40ms | **不变**（融合总线 ~0.5ms、I3 常态 <1ms、BT 求值 <0.1ms，均在既有预算内） | D-B1004 |
| 相位切换点 | 检索 1ms + 重排 3–5ms | **−ER-1 等待（预测式预取），+BT ~0.1ms** | IP-B1004 |
| 显存 | 主模型 int4 + ER-1 ~2.5GB | **不变**（BT/I3/融合总线 CPU + 小头） | — |
| 训练新增 | +0.5h/轮 | **+0.4h/轮**（㉘㉙㉚） | 一次性构建 ~0.5 天 |
| κ 信号 | 8 | **8（s_fusion 重组）** | 避免校准爆炸 |
| 评估 | +五场景 e-B90 | **+e-B100..e-B103 意图/融合/BT/人因** | GPU 集群 +0.5h/轮 |
| 工程新增 | +5–6 天 | **+4–5 天**（BT 1.5 + I3 2 + 融合 1.5 + 训练 0.5 + 实验 1；并行 4–5 天） | 复用 B9 全部 |
| 合规 | 单权重 | **单权重**（全部客户端符号/小头组件） | 红线零接触 |

### 3.5 正确性论证（简版命题）

- **P-B1001（晚绑定不劣化）**：K≤3 价值仲裁 + commit/重开协议 ⇒ 任意任务子集 ≥ 单猜 −0.5pt；歧义子集（双候选物/改述指令）≥ +3pt。∎（e-B100）
- **P-B1002（单源失效鲁棒）**：模态 dropout 15% 训练 ⇒ 任一单测量源失效 success ≥ 全源 −3pt。∎（e-B101）
- **P-B1003（开环暴露收缩）**：块间延续需 progress_delta 证据 ⇒ 失败 episode 废步 ≤ 开环基线 −20%。∎（e-B102）
- **P-B1004（BT 开销可忽略）**：符号求值 O(|N|≤50) 纯 CPU ⇒ <0.1ms/调用，延迟分布不变。∎（e-B105）
- **P-B1005（人因不过度保守）**：双帧确认 + 三类迟滞 + assist FP ≤10% ⇒ 无扰动时长增幅 ≤5%。∎（e-B103）
- **P-B1006（预测式预取不劣化）**：π_next 未命中退回反应式预取 ⇒ 切换点延迟分布 ≤ B9（单调改进）。∎（e-B104）
- 继承 P-B901..P-B906、P-B801..P-B807 全量（R-B801 盲窗-精度工作点与 R-B901 域差×检索误判仍为最高优先级）。

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B1001（本轮最大）** | **意图误判 × BT 锁定层级放大：L1 变体错→子树错挂；错误目标上的 progress_delta 仍可能"有进展"而通过延续谓词，错误持续到 post_check 才纠，比 B9 块级放大更持久** | ①K≤3 晚绑定 + 价值仲裁；②重开预算 1（post_check 失败触发）；③假设后验下降即触发 BT 子树重评；④e-B100 门禁（干净 ≥95%/改述 ≥85%），不达标则 L1 降级单假设 + ER-1 慢通道纠偏 |
| R-B1002 | 融合误差相关（m1/m2/m4/m6 共享视觉骨干，相关失效） | m3 本体异构对冲锚点；χ² 门控；m6 仅先验；s_fusion 保守融合（γ=0.7） |
| R-B1003 | BT 条件阈值脆性（跨场景规则失效） | 条件概率化（Σ/后验为主）；TaskSpec 每任务标定；e-B102 阈值扫描 |
| R-B1004 | 人因误报拖慢任务（过度 Yield） | P-B1005 门禁；类别迟滞；irrelevant 类默认继续 |
| R-B1005 | dropout 稀释干净数据性能 | 率扫描 {0, 0.05, 0.15}；回归 ≤0.5pt 门禁 |
| R-B1006 | 恢复行为触发"irregular interaction patterns"审查（可信度条款 F-B1001） | 恢复动作 OTG 包装平滑；B303 记录触发率备查；Q-B1001 澄清 |
| R-B1007 | 继承风险维持 | R-B901..R-B907 全量维持 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| **e-B100** | **意图消歧基准**：①指令改述集（官方任务名+同义改述）②指代歧义（双候选物场景）③变体混淆矩阵（32 任务 × 位置/左右手变体） | 干净 acc ≥95%、改述 ≥85%；commit 延迟 ≤2 块；歧义子集 +3pt |
| **e-B101** | **融合总线消融**：单源失效网格（5×5）× χ² 门 on/off × dropout 率 {0, 0.05, 0.15} × 人为干扰臂（m4 失效模拟=遮挡帧注入） | 任一单源失效 ≥ 全源 −3pt；干扰物场景 +3pt；干扰+遮挡臂：m3+m5 补偿下 success ≥ 纯视觉 −5pt |
| **e-B102** | **BT vs 计数调度**：(a) h_sched 开环基线（B9）(b) +BT 条件门控 (c) +恢复子树；注入失败（抓空/目标移位/人手扰动） | (b) vs (a) 总成功率 ≥+1.5pt、废步 −20%；(c) 失败恢复成功率 ≥60%；人因臂 +3pt |
| **e-B103** | **人因意图三分类**：贴回协议三分类注入（干扰/递送/路过）× 速度/方向网格 | interfere recall ≥90%、assist FP ≤10%、混淆矩阵登记；无扰动时长 +≤5% |
| **e-B104** | **端到端五场景回归**（e-B90 协议复跑）+ 预取命中率 | 全部 B9 增益保持 ≥基线−0.5pt；π_next 命中率 ≥70%；切换点延迟分布 ≤ B9 |
| **e-B105** | **延迟审计**：BT/I3/融合总线分项计时 × 32 任务 | BT <0.1ms、I3 常态 <1ms、融合 <0.5ms；P99 ≤40ms 不变 |
| 继承 | e-B90/e-B91/e-B92/e-B82'/e-B74'' 及 B8 全部 | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 新增工程（IP-B1001..B1006） | 4–5 天（并行 4–5 天） |
| BT 编译器+条件接线+恢复子树 | 1.5 天 |
| I3 三层栈（训练+标定） | 2 天（训练 ~2h） |
| 融合总线（源登记表+EKF 多源化+κ 重组） | 1.5 天 |
| 训练钩子（dropout/L_consist）+ e-B100..e-B105 | 1.5 天 |
| 飞轮每轮 | 单卡 3–4h（+0.4h） |
| 评估每轮 | GPU 集群 ~4h（+意图/融合/BT 臂 0.5h） |
| 继承 | 沿用 UB-B9 预算（ER-1 批推理 ~170 GPU·h 一次性等） |
| 总周期 | 离线 6–8 周（不变；B10 全部并行推进，无关键路径延长） |

## 6. 官方测试节奏（更新）

①–⑥沿 B9（安全保底→三大头→感知栈→GeoChunk→OpenSkill-VLA 完整栈）；⑦起部署 **IntentBT-Fusion 完整栈**：OpenSkill-VLA 全量 + BT 脚手架（条件门控+恢复子树）+ I3 意图栈 + 融合总线；每次测试间隙执行 Algorithm 24；B303 登记新增：I_task 提交延迟/重开次数、π_next 命中率、I_human 三类触发率、s_fusion 分布、BT 恢复子树触发率/成功率、废步率（步骤分诊断核心指标）。

## 7. 待官方澄清（继承 + 新增）

- **Q-B1001（新增）**：块间条件门控行为（提前减速/退避/重试/让位）是否会被"irregular interaction patterns"可信度条款（F-B1001）审查？预计平滑 OTG 包装后属正常机器人行为；请求明确边界。
- **Q-B1002（新增）**：客户端符号编排（BT/黑板/状态机类调度）是否需申报（预计与调度器同类非模型组件）？
- **Q-B1003（继承更新）**：Q-B901（ER-1/ER-Flow 辅助模块申报）、Q-B902（公开同族数据集用于辅助模块）维持；Q-B801/Q-B802/Q-B701 及更早全量维持。

## 8. 来源清单（本轮增量 + 继承，检索日期 2026-12-04）

1. raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（live 全文复抓：接口/观测模态/chunk 语义/评测可信度条款）→ F-B1001、D-B1001..D-B1005
2. huggingface.co/api/models|datasets?author=unitreerobotics + huggingface.co/api/datasets/unitreerobotics/unibot-v1-challenge（live：8 模型零新增/262 数据集/401 gated）→ F-B1002
3. unibot.unitree.com challenges.html / leaderboard.html（live：~7.4KB SPA 空壳）→ F-B1003
4. unigen-x.github.io/unifolm-wla.github.io（live：ER-1/ER-Flow/RVQ/MMDiT 关键词在位）→ F-B1004
5. news.qq.com/rain/a/20260710A09S2Q00（复抓 HTTP 501，环境受限；五场景事实维持 B9 继承）→ F-B1005
6. html.duckduckgo.com 搜索（bot 墙拦截）→ F-B1006
7. 继承：UB-B9 来源 1–8（WLA 项目页/HF 模型卡/公告转载等，2026-12-03 live 抓取）、UB-B6/B7/B8 来源全量

## 9. 下轮预告与押注

- 优先深化：e-B102 BT vs 计数调度（决定 IP-B1003 转正——本轮最大结构性改动）、e-B100 意图门禁（决定 L1 在线启用级别）、e-B101 单源失效网格（决定融合总线 ρ_m 标定）、T-B901 ER-1 域差探针（B9 遗留，决定 m6 在线范围）。
- 修剪维持：上轮全部 + 端到端 BT 学习、在线大 LLM 意图、新增硬件传感、层次 RL、κ 扩维。
- 子轮预案（不硬猜词）：模仿学习/示范校正（"示范/校正/遥操"类词 → BT 恢复子树的人工示范修复）；注意力/稀疏化（"注意力/稀疏/token"类词 → 融合总线注意力加权）；强化学习/在线适应（"强化/适应/在线"类词 → 飞轮 IQL 线）。

**本轮最值得押注（一句话）**：BT 执行脚手架（IP-B1003）× 意图三层识别栈（IP-B1001）——前者把既有守卫/门控/恢复组件接线成"块间证据门控"的反应式执行层，以近零工程与零模型变更修复 T_a=8 开环暴露这一从 B8 起的结构性短板（废步 −20% 直击步骤分、恢复子树直击人为干扰场景）；后者用每 episode 一次的 K≤3 晚绑定消歧锁定全 episode 目标假设、用 π_next 预测把 ER-1 异步预取升级为预测式——二者共同跑在置信门控融合总线（IP-B1002）这块新感官地基上，全部客户端实现、单权重合规，直击"榜首 <30%"背后的执行鲁棒性瓶颈。
<!-- ARTIFACT:END -->
