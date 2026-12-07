# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# SC2M-7 / UniBot-V3「SCORE」：评分细则驱动的步骤分优化与低成本隐私友好服务

**本轮随机灵感词**：步骤分、成本控制、隐私保护
**上一轮基础**：SC2M-6 / UniBot-V2（HTD 分层任务分解 + SPAC 仿真预测避障 + VSEC 虚实融合进化）。本轮**不推倒重来，但先做一次事实修剪**：保留数据飞轮、语言条件、检索、早退、场景分层等可迁移件；撤回与官方接口不兼容或未经核实的 1kHz 力矩预测控制、在线系统辨识、逐任务材料板与“官方阶段标注/仿真接口”假设。
**本轮判断**：官方任务卡已经把每个任务拆成 2–5 个带权评分点，但数据集没有逐帧步骤标签；绝大多数 VLA 只优化“整回合成功”，于是大量“完成了前 1–2 步、最后一步失败”的近失回合只拿到 0 成功率，步骤分也被浪费。SCORE 的核心不是再训练一个更大的 VLA，而是把**公开评分细则变成可校准的密集监督**，把**测试时算力花在近失/不确定的动作块上**，把**成本与隐私做成可部署的服务层**。

## 0. 结论先行

1. **步骤分是比成功率更密、更可学的信号**：HangCup 是 50/50，PlugInEthernet 是 30/30/40，FoldTowel 是 20×5，SpellRobot 是 25×4；这些权重直接定义了“什么算部分完成”。但官方只给任务级评分点，不给逐帧标签，因此第一创新点必须是**弱监督的步骤进度估计**，而不是假设标签现成。
2. **不要用仿真器/力矩接口硬凑控制创新**：提交 README 的动作目录只有关节位置或 EE 位姿、gripper、pivot，没有 torque、没有 simulator、没有显式 task_id。上轮的 1kHz SPAC/VSEC 在接口上不成立，本轮改为**纯观测到动作的 latent world model 动作块重排**，不做在线参数更新。
3. **成本控制不是“省一点算力”，而是 N 端口评测能否稳定跑完**：官方允许 N 个端口共享一个模型，但要求每端口状态隔离、并发不互相阻塞、延迟平滑。SCORE 用**共享后端 + 每端口会话 + deadline batching + 固定观测 Pareto 配置**把单模型服务做成可复现的工程件。
4. **隐私保护不直接加分，但决定数据能不能留在本地**：原始四路相机画面包含桌面、人脸、屏幕等敏感信息。SCORE 采用**本地推理、不落盘、最小观测、端口隔离、token 不日志、默认禁止外联**的隐私契约；检索库只存本地特征，不存原始视频。
5. **最值得押注的组合**：`RRG`（评分细则图/检索）+ `SPC`（步骤进度 critic）+ `LWM-R`（低预算动作块重排）+ `RAR`（步骤级恢复）。成本与隐私是服务层护城河，不是主得分手段。

## 1. 事实核实（检索日 2026-12-07）

| 编号 | 已核实事实 | 来源 | 对方案的含义 |
|---|---|---|---|
| F23 | 赛事为 32 项真实桌面任务，数据集 32,000 episodes、169 小时；采集使用 4 路相机（左右高位 + 左右腕部）、30fps、LeRobot v3 格式 | 挑战页 `challenges.html`；HF collection `unitreerobotics/unibot-v1-challenge-dataset` | 多相机、长时序、多任务数据足够训练共享 VLA 与进度 critic；但 169h 不是无限数据，必须做分层验证与数据效率设计 |
| F24 | 每个任务卡公开 `score_steps`，通常 2–5 步、权重合计 100；存在明显的顺序依赖与不同粒度 | 任务卡 JSON：HangCup 50/50；PlugInEthernet 30/30/40；FoldTowel 20×5；SpellRobot 25×4；ColorArrangement 30/30/40；PaperCupStacking 30/30/40 | 步骤分可直接构造 rubric 图；但权重不等、步骤粒度不同，不能用一个固定“第几步”分类器硬套 32 个任务 |
| F25 | 提交接口是一个 policy 类：`metadata` / `get_action(obs)` / `reset()`；`control_space` 为 `joint` 或 `ee`，二者互斥；动作是长度 `action_chunk_size` 的位置/EE 序列 + gripper + pivot；`obs_delta_indices` 同时决定“发哪些观测”和“如何堆叠”；`image_resize` 是全局固定配置；token 在握手和每一步都校验 | 提交 README `unitreerobotics/unibot_submission` | 不能做逐任务动态改 metadata；观测裁剪/分辨率必须在评测前一次选定；动作块长度是全局超参；所有“在线自适应”只能是策略内部状态，不能改接口 |
| F26 | 评测在 N 台测试机器人上随机顺序进行，N 另行公布；示例 N=3，要求暴露 `8765..8765+N-1` 连续端口；官方明确允许“多端口共享一个模型”，但要求并发处理且每端口 `reset`/历史状态隔离；逐步记录延迟、延迟波动与动作统计规律性 | 提交 README §5–§6 | 共享服务是官方允许的合法降本路径；但“共享”不能共享 episode 状态，也不能让一个端口阻塞另一个端口；延迟抖动会进入可信度评估 |
| F27 | 官方排行榜页面写明“按平均成功率与步骤分综合排序”，但真实榜单表格当前显示 `Coming Soon`；`leaderboard_data.json` 是占位数据，顶层含 `"generated_from": "gen_leaderboard.py"`，榜首 MolmoAct2 为 29.7% / 39.0 步骤分 | `leaderboard.html`；`leaderboard_data.json` | 29.7%/39.0 只能当 planning prior，不能当官方事实；排名公式未知，方案必须同时报告成功率与步骤分，不能假设“步骤分优先”或“成功率优先” |
| F28 | 官方开源模型包括 UnifoLM-VLA-0（Qwen2.5-VL-7B 系）、UnifoLM-WLA-1.0（6B、64 任务、2500h）、UnifoLM-ER-1/ER-Flow；可作为初始化与成本对照 | `github.com/unitreerobotics/unifolm-wla` | 不必从零训练 32 任务大模型；可用开源 VLA + LoRA/适配器 + 评分感知层，把创新集中在数据与推理侧 |
| F29 | 观测目录没有 torque、没有仿真器句柄、没有显式 `task_id`；语言是唯一任务条件，且整回合不变；动作是位置级，不是力矩级 | 提交 README §2–§3 | 上轮 SPAC/VSEC 的 1kHz 力矩预测与在线系统辨识在接口上不可实现；任务识别必须从语言 + 视觉推断，不能依赖 task_id |
| F30 | 飞书规则文档在检索日无法直接抓取；公开页面与任务卡可见 32 任务、评分点、泛化设置（未见物体、人为扰动等）。综合公开说明，泛化轴至少覆盖位置、干扰物、背景、未见物体、人为干扰五类；“单模型覆盖全部任务”为规则文档口径 | 挑战页；任务卡 `generalization` 字段；飞书链接（未能打开） | 单模型与五类泛化必须作为硬约束；最终规则以官方飞书文档为准。本方案按“一个 checkpoint + 共享参数 + rubric 条件输入”设计，避免逐任务权重 |

**关键校正**：上轮把 `leaderboard_data.json` 的 29.7% 当作“官方榜首”并据此推导“头部方案”，这是不严谨的。本轮明确：真实榜单未发布，官方开源基线才是可分析对象；占位数据只用于数量级 sanity check。

**评分细则示例（直接来自任务卡）**：

| 任务 | 步骤数 | 权重 | 步骤语义（压缩） | 结构含义 |
|---|---:|---|---|---|
| HangCup | 2 | 50/50 | 抓住杯把 → 挂到杯架标记位 | 两步强顺序；第一步失败则第二步不可达 |
| PlugInEthernet | 3 | 30/30/40 | 抓网线 → 抓网口 → 插入 | 先分别建立两个抓取，再做接触插入 |
| FoldTowel | 5 | 20×5 | 挥正 → 上下折 → 左折 → 右折 → 放到旁边 | 长时序、重复形变、步骤间状态依赖强 |
| SpellRobot | 4 | 25×4 | 抓拼板 → 放 b → 放 o → 放 t | 多物体顺序放置，步骤分对“少放一个字母”很敏感 |
| ColorArrangement | 3 | 30/30/40 | 红到最右 → 绿到中间 → 黄到最左 | 空间关系约束强，最后一步权重最高 |
| PaperCupStacking | 3 | 30/30/40 | 杯 1 中间 → 杯 2 旁边 → 杯 3 上方 | 堆叠稳定性依赖前两步，最后一步是高风险高权重 |

## 2. 上轮事实修剪：哪些必须撤回

| 上轮主张 | 上轮用法 | 核实结果 | 本轮处理 |
|---|---|---|---|
| F19“官方提供每任务 3–5 个子任务阶段标注” | HTD 阶段后验、阶段级账本 | 任务卡只有 `score_steps`，没有逐帧阶段标签；数据集也未声明阶段标注 | **撤回“官方标注”**；改为用 `score_steps` + VLM/时序对齐生成**弱监督步骤标签**，并明确标签噪声 |
| F20“评测环境提供 MuJoCo/Brax 物理引擎接口，单步 <50μs” | SPAC 1kHz 仿真预测、VSEC 辨识 | 提交 README 没有仿真器接口；动作也不是力矩 | **撤回**；不做物理仿真预测，改用**学习型 latent world model**，只做动作块打分 |
| F21“测试集包含未见动态障碍物轨迹” | SPAC 避障必要性 | 任务卡没有动态障碍物字段；泛化字段主要是未见物体/人为扰动/位置变化 | **降级为假设**；不把动态避障作为核心卖点，只保留“人为扰动/物体被移动”的恢复能力 |
| F22“官方 baseline 采用分阶段策略，验证集 +8% SR” | 分层任务分解的有效性佐证 | 未找到官方来源 | **撤回**；不再引用该数字 |
| SPAC 1kHz 力矩控制、CBF-QP 兜底 | 控制层核心 | 接口只接受关节位置/EE 位姿块，不暴露力矩；1kHz 环不在选手侧 | **整体撤回**；控制创新改为“动作块选择/重排/恢复”，不碰底层力矩 |
| VSEC 在线系统辨识、反事实伪观测 | 系统级进化回路 | 无 torque/仿真接口；评测期不应做参数更新 | **撤回**；不做在线学习，只做**测试时推理**（re-ranking/recovery），参数集合全程不变 |
| E-Front 逐任务在线贝叶斯账本、逐任务 material board | 路由/材料选型 | 与“单模型覆盖全部任务”存在合规风险，且无 task_id；实现复杂度高 | **降级为可选离线实验**；核心方案只用一个 checkpoint，rubric 作为输入条件，不做逐任务权重切换 |
| AFW+SRA 数据飞轮、SCB-Sparse 共享稀疏适配器、LAX 早退、VLA 语言条件、检索、场景分层 | 上轮底盘 | 与官方接口不冲突，且能降低成本/提升泛化 | **保留但简化**：只保留共享适配器与早退；不保留逐任务材料板；检索改用于 rubric/恢复，不用于逐任务路由 |

一句话：上轮把“控制层”和“在线进化”想得太重，但官方接口根本不给力矩和仿真；本轮把创新重心从**控制**移到**评分感知的数据与推理**，这反而更贴近排行榜的真实目标。

## 3. 痛点重排

| 编号 | 痛点 | 证据/机制 | 为什么现有 VLA 不够 |
|---|---|---|---|
| B1 | 步骤分是密集信号，但没有逐帧标签 | 任务卡给 2–5 个带权步骤；数据集只有整段演示 | 普通行为克隆只学“整段动作”，不知道哪一段对应哪个评分点；失败时也不知道“已经拿到了哪些分” |
| B2 | 没有 task_id，只有整回合不变的语言 | README 观测目录只有 `observation.language` | 不能查表式路由；语言可能模糊（“把杯子挂好” vs “把杯子放到架子上”），必须做语言→rubric 的检索与视觉消歧 |
| B3 | 没有 torque、没有 simulator | README 动作目录只有位置/EE + gripper + pivot | 上轮 1kHz 预测控制、在线辨识、物理反事实都不可实现；只能做观测级预测与动作块选择 |
| B4 | N 端口、单模型、延迟/规律性被记录 | README §5–§6 | N 份 7B 模型显存不够；共享模型又容易队头阻塞、状态串扰；延迟抖动会影响可信度 |
| B5 | 原始四路相机数据的隐私暴露面大 | 观测含高位/腕部 RGB，可能拍到人脸、屏幕、桌面文档 | 云端 API、原始视频落盘、调试日志都会扩大暴露面；需要本地化、最小化、可审计 |
| B6 | 五类泛化轴会同时移动“步骤分布” | 任务卡 `generalization` 字段；公开说明 | 平均成功率会掩盖最差轴；步骤进度模型可能在未见物体/人为扰动下过度自信，导致错误重排 |

## 4. 三个灵感词的交叉分析

### 4.1 「步骤分」→ 把评分细则变成可校准的进度目标

直觉：排行榜不是只问“最后成没成”，还问“做到哪一步”。一个把毛巾挥正、上下折好、左边也折了、最后放偏了的回合，成功率是 0，但步骤分可能已经有 80。SCORE 要把这种“近失”变成可学习的信号。

形式化雏形：任务 $k$ 的评分细则为有序步骤图
$$\mathcal R_k=(V_k,E_k,w_k),\quad V_k=\{g_{k,1},\dots,g_{k,S_k}\},\quad \sum_{j=1}^{S_k}w_{k,j}=1,$$
其中 $g_{k,j}$ 是评分点文本（如“抓住杯把”），$E_k$ 表示前置依赖。策略内部的进度向量 $p_t\in[0,1]^{S_k}$ 表示每步完成度；步骤分估计为
$$\hat S_t=100\sum_{j=1}^{S_k}w_{k,j}\,\mathbf 1[\hat p_{t,j}\ge \tau_{k,j}],$$
$\tau_{k,j}$ 由校准集上的**保精度阈值**确定，而不是拍脑袋的 0.5。这样步骤分不是“训练时顺便加一个辅助 loss”，而是**推理时可计算、可审计的目标**。

关键点：不能假设官方给逐帧标签。SCORE 用三源弱监督：
1. 任务卡步骤文本与演示视频的**跨模态时序对齐**（VLM/CLIP + 动态规划/最优传输）；
2. 动作速度/夹爪开合/物体位移突变作为**阶段边界候选**；
3. 少量人工校验（5–10% 片段）做校准与噪声估计。

### 4.2 「成本控制」→ 把测试时算力花在“近失边界”上

直觉：如果每个 tick 都采样 16 个动作块、跑一个世界模型，成本会爆炸；但真正需要“多想一步”的，是进度卡住、步骤即将失败、或者 critic 不确定的少数时刻。SCORE 的预算是**事件驱动**的：
- 正常步骤：单动作块，低成本；
- 进度 plateau / critic 方差高 / 预测步骤分接近阈值：采样 $K=2\!-\!4$ 个动作块，用轻量 LWM 重排；
- 恢复触发：检索成功片段，生成子目标，重试/后退。

这比“每 tick 都做 model-based planning”便宜一个数量级，也比“纯反应式策略”更能在近失处救分。

### 4.3 「隐私保护」→ 把“数据不出去”做成默认架构

直觉：评测数据是真实桌面画面，可能包含人脸、屏幕、工牌、文档。隐私不是排行榜上的一个指标，但它是“能不能把模型放在本地、能不能保留调试数据、能不能用第三方 API”的硬约束。SCORE 的默认值是：
- 模型与检索库全部本地部署，不调用外部 VLM/云服务；
- 原始图像只在内存中处理，回合结束即释放；默认不落盘；
- 只记录聚合指标（延迟、步骤分、失败类型），不记录像素；
- N 个端口各自隔离会话，token 只从环境变量读取，不写入日志；
- 默认禁止出站网络，除非显式白名单。

这不是“用差分隐私训练一个大模型”的夸张承诺，而是**数据最小化 + 本地化 + 可审计**的工程契约；它的价值是降低合规风险、让调试数据可被允许保留、让服务更容易通过安全审查。

### 4.4 三者统一：SCORE = Rubric + Progress + Re-rank + Recovery + Serving

```
语言 l ──► 任务/rubric 检索 R_k ──► 步骤图与当前步骤提示
   │
观测 o_t ──► 共享 VLA π_θ ──► K 个动作块候选
   │                              │
   └──► 进度 critic q_φ ──► p_t    │
                                  ▼
                         LWM f_ψ 预测 Δp / 成功概率
                                  │
                         成功约束 + 步骤分效用重排
                                  │
                     ┌────────────┴────────────┐
                     ▼                         ▼
              正常执行动作块            进度停滞/回退 → RAR 恢复
                     │                         │
                     └────────► 执行/更新 p_t ◄┘
                                  │
                     成本调度（K、分辨率、早退、批处理）
                     隐私契约（本地、不落盘、端口隔离）
```

一句话：**用评分细则定义“什么是好”，用进度 critic 把演示变成密集监督，用 LWM 在近失处做低成本前瞻，用恢复把部分完成变成更多步骤分；成本和隐私是让这套系统能稳定、合规跑完 N 端口评测的底座。**

## 5. 创新点清单（P0/P1/P2）

### 5.1 P0-1：RRG（Rubric Retrieval Graph，评分细则图与检索）

- **动机/差异**：官方任务卡已经给出 2–5 个带权步骤，但普通 VLA 只吃整段语言。RRG 把 32 张任务卡解析成可审计的步骤图，并用语言嵌入检索 top-2 rubric；不是让 LLM 自由“编”任务分解，而是**以官方评分点为唯一事实源**。
- **可行性**：任务卡 JSON 公开、结构稳定；32 个任务、约 100 个步骤节点；纯 CPU 解析与索引，不需要训练。
- **资源**：2 人周；0 GPU；主要是 schema 归一化、同义词表、人工抽查。
- **落地步骤**：(1) 抓取并缓存 32 个 `info.json`；(2) 解析 `score_steps` 为 `(step_id, text, weight, order)`；(3) 用规则 + LLM 只做“文本归一化”，不改权重/顺序；(4) 建 CLIP/文本嵌入索引；(5) 语言→top-2 rubric，视觉证据做消歧；(6) 把当前步骤文本注入 VLA 的内部 prompt。
- **风险/回退**：语言模糊或任务卡缺失 → 回退到整任务语言 + 通用“完成当前可见子目标”提示；RRG 失败不影响基础策略。

### 5.2 P0-2：SPC（Step Progress Critic，步骤进度 critic）

- **动机/差异**：官方没有逐帧步骤标签，但步骤分需要“现在做到哪”。SPC 用弱监督学习 $q_\phi(p_t\mid o_t,l,\mathcal R_k)$，输出每步完成度与步骤边界；与普通“成功/失败”双头相比，它提供**密集、可校准、可解释**的中间信号。
- **可行性**：32k episodes 足够训练一个轻量头；可冻结 VLA 视觉特征，只训练 4–8 层时序 Transformer/GRU；VLM 自动标注 + 5–10% 人工校验可控。
- **资源**：2 人周；VLM 标注约 200–400 GPU·h；critic 训练约 500–1,000 GPU·h。
- **落地步骤**：(1) 用任务卡步骤文本 + 演示视频做跨模态对齐，得到伪标签；(2) 用动作/夹爪/物体位移突变修正边界；(3) 训练序数回归 + 边界对比损失；(4) 在校准集上为每个步骤选 $\tau_{k,j}$，控制误报；(5) 在线输出 $p_t$、方差、边界概率。
- **风险/回退**：伪标签噪声大 → 用序数损失、时序平滑、校准门控；若某任务校准失败，回退到“动作阶段启发式”（夹爪开合/末端位移）而不是强行用 critic。

### 5.3 P0-3：LWM-R（Latent World Model Re-ranker，动作块重排）

- **动机/差异**：近失回合往往不是“完全不会”，而是某个动作块选错（抓偏、放偏、插入角度不对）。SCORE 在不确定/近失时采样 $K=2\!-\!4$ 个动作块，用小型 latent world model 预测未来步骤进度与成功概率，选期望步骤分最高的块；**不调用仿真器、不做在线参数更新**。
- **可行性**：LWM 只需在冻结视觉特征上做动作条件预测，模型小（<100M 参数）；训练数据就是 32k 演示的相邻帧/动作块；推理只在小概率事件触发。
- **资源**：2 人周；约 500–1,000 GPU·h；单次重排 <10ms（目标，待实测）。
- **落地步骤**：(1) 训练 $f_\psi(z_{t+1},\Delta p\mid z_t,a_{t:t+H})$；(2) 用策略的随机头/多动作头/扰动生成 K 个候选；(3) 预测每个候选的 $\Delta p$、成功概率、不确定性；(4) 用成功约束门控：若候选预测成功率低于基础策略，拒绝重排；(5) 只在高不确定/进度 plateau 时启用。
- **风险/回退**：LWM 在未见物体/人为扰动下 OOD → 用不确定性阈值、分层验证、保守门控；任何异常直接回退到基础策略的 top-1 动作块。

### 5.4 P0-4：RAR（Rubric-Aware Recovery，步骤级恢复）

- **动机/差异**：整任务重试会丢掉已得步骤分；RAR 在检测到当前步骤停滞/回退时，检索同任务、同步骤、相似视觉状态的成功片段，生成“回到可重试状态”的子目标（后退、重抓、重新对位），而不是粗暴重开。
- **可行性**：演示库天然包含成功片段；检索用本地特征；恢复动作限制在少量安全原语（retreat / regrasp / reorient / re-approach），不依赖外部规划器。
- **资源**：1–2 人周；0 额外训练（可用现成检索 + 规则）。
- **落地步骤**：(1) 定义停滞判据（$\Delta p$ 低于阈值持续 N tick、步骤分不增、夹爪空抓）；(2) 检索 top-k 成功片段；(3) 生成子目标图像/文本 + 安全原语；(4) 执行 1–2 秒短恢复，再交回主策略；(5) 恢复失败则退回“保守重试当前步骤”，不重开整任务。
- **风险/回退**：检索片段不匹配 → 视觉相似度阈值 + 任务/步骤双重过滤；恢复动作可能引入新风险 → 只允许预定义安全原语，超时即停。

### 5.5 P1-1：CABS（Cost-Aware Batch Serving，成本感知共享服务）

- **动机/差异**：N 台机器人、N 个端口，如果每端口一份 7B 模型，显存和成本不可接受；如果简单共享，又会出现队头阻塞和状态串扰。CABS 用**共享后端 + 每端口 SessionState + deadline batching + 固定观测 Pareto 配置**，在官方允许的“共享一个模型”路径上做工程优化。
- **可行性**：README 明确允许共享；每端口只需轻量 websocket endpoint；后端按请求 deadline 组 batch；每个 session 独立 KV/历史/进度状态。
- **资源**：1 人周；1 张 24GB GPU 可做 N=3 的原型（具体看模型量化与分辨率）。
- **落地步骤**：(1) 端口层只做协议与 token 校验；(2) 共享推理队列按 deadline 排序，超时降级为单请求；(3) 每端口独立 `reset`/history/progress；(4) 观测配置做离线 Pareto（4 相机 240×320 vs 2 相机 224×224）；(5) 压测 N=1/2/3 的 p50/p99 与状态隔离。
- **风险/回退**：队头阻塞/状态泄漏 → 超时降级、每端口独立对象、并发测试；若共享后端不稳定，回退到“每端口独立进程”（官方 Approach 1）。

### 5.6 P1-2：GASV（Generalization-Axis Stratified Validation，泛化轴分层验证）

- **动机/差异**：平均分会被简单任务拉高，最差泛化轴决定真实排名。GASV 按位置/干扰物/背景/未见物体/人为扰动分层报告成功率与步骤分，并用最差轴选择 checkpoint，而不是只看总平均。
- **可行性**：任务卡 `generalization` 字段提供部分轴信息；数据集可按 episode 元数据/视觉属性做代理分层；无需额外采集。
- **资源**：1 人周；CPU/离线评估。
- **落地步骤**：(1) 建立分层标签（任务卡字段 + 视觉聚类 + 人工抽查）；(2) 每层至少保留可评估样本；(3) 报告每层 SR/StepScore 与置信区间；(4) 用 worst-axis 分数做模型选择；(5) 对最差轴做定向增强（背景替换、物体替换、位置扰动）。
- **风险/回退**：某些轴样本太少 → 用场景聚类代理，明确标注不确定性；不要为了 worst-axis 过拟合小样本。

### 5.7 P2-1：PBD（Privacy-by-Design，隐私默认架构）

- **动机/差异**：原始四路相机数据的暴露面大；云端 API、原始视频落盘、调试日志都会扩大风险。PBD 把“本地、最小、可审计”做成默认值，而不是评测后再补救。
- **可行性**：纯工程约束；不依赖额外模型；对性能影响主要是“不落盘/不外联”，推理成本不变。
- **资源**：0.5 人周；主要是配置、审计脚本、端口隔离测试。
- **落地步骤**：(1) 观测只声明最小必要键；(2) 原始帧只在内存处理，回合结束释放；(3) 日志只写聚合指标，不写像素/token；(4) 每端口进程/会话隔离；(5) 默认禁止出站，白名单仅限本地依赖；(6) 提供一键删除与审计脚本。
- **风险/回退**：隐私约束可能降低调试效率 → 保留“本地可选、显式开启”的脱敏采样；绝不默认上传。隐私不直接加分，若与延迟冲突，优先保证评测稳定。

## 6. 与现有方案/官方基线的差异

| 维度 | 常见 VLA / 官方开源基线 | 上轮 SC2M-6 | 本轮 SCORE |
|---|---|---|---|
| 训练目标 | 整段行为克隆 / 成功失败 | 行为克隆 + 阶段头 + 在线统计 | 行为克隆 + **rubric 弱监督进度** + 校准 |
| 任务条件 | 整段语言 | 语言 + 阶段后验 | 语言 → **官方评分细则图** → 当前步骤提示 |
| 测试时 | 单动作块 | SPAC 仿真预测 + 力矩控制 | **K 候选 + LWM 重排**，只在近失/不确定时启用 |
| 失败处理 | 整任务重试/终止 | CBF 兜底 + 阶段切换 | **RAR 步骤级恢复**，保留已得步骤分 |
| 服务 | N 份模型或简单共享 | 双环 + 仿真副本 | **共享后端 + 端口隔离 + deadline batching** |
| 数据 | 原始数据/日志 | 在线辨识 + 反事实 | **本地、最小、不落盘、默认不外联** |
| 合规 | 视实现而定 | 逐任务账本/材料板有风险 | **一个 checkpoint + rubric 输入 + 无在线学习** |

**关键差异**：SCORE 不试图在接口外“造”力矩控制或仿真器，而是把官方已经给出的评分细则变成学习目标；这比上轮的 SPAC/VSEC 更贴合实际接口，也更容易在 N 端口评测中稳定复现。

## 7. 可行性与资源

| 阶段 | 时间 | 主要产出 | 资源 |
|---|---:|---|---|
| S0 事实/数据审计 | 1 周 | 32 任务 rubric 图、数据分层、接口兼容清单 | CPU |
| S1 弱标签与 critic | 2 周 | 步骤伪标签、校准集、SPC | VLM 标注 200–400 GPU·h；critic 500–1,000 GPU·h |
| S2 VLA 适配 | 2–3 周 | 共享 VLA + LoRA/适配器 + 步骤辅助头 | 2,000–4,000 GPU·h（8×A100 约 2–3 天） |
| S3 LWM + RAR | 2 周 | latent world model、候选重排、恢复策略 | 500–1,000 GPU·h |
| S4 服务/隐私 | 1 周 | 共享后端、端口隔离、隐私审计 | 1×24GB GPU 原型 |
| S5 离线评测/消融 | 1–2 周 | E1–E12 报告、失败分类 | 1–2 张 GPU |
| S6 官方提测 | 1 周 | 提交包、N 端口部署、回退预案 | 按官方 N 准备 |

**总量估计**：6–8 人周；3,000–5,000 GPU·h（含 LoRA 与标注）；推理原型 1×24GB GPU（N=3，量化/分辨率待实测）。**明确不承诺**：没有官方真机与规则文档的完整访问，所有数字都是内部目标/离线估计，最终以官方评测为准。

## 8. 风险表

| 编号 | 风险 | 触发条件 | 缓解 | 回退 |
|---|---|---|---|---|
| R1 | 步骤伪标签噪声大 | VLM 对齐错误、动作边界模糊 | 序数损失 + 时序平滑 + 5–10% 人工校准 + 保精度阈值 | 回退到动作阶段启发式，不强行用 critic |
| R2 | LWM 在未见物体/人为扰动下 OOD | 重排收益为负、预测方差高 | 分层验证 + 不确定性门控 + 成功约束 | 直接使用基础策略 top-1 |
| R3 | 为步骤分牺牲成功率 | 重排选“多走一步但更易失败”的块 | 成功概率约束：低于基础策略阈值则拒绝；同时报告 SR/StepScore | 关闭重排，回退基础策略 |
| R4 | 重排/恢复延迟超预算 | K 太大、LWM 太慢、N 端口并发 | K≤4、事件触发、缓存特征、deadline 降级 | 单候选 + 纯反应式 |
| R5 | N 端口状态串扰 | 共享全局变量、reset 不彻底 | 每端口 SessionState、并发测试、reset 清空 | 回退每端口独立进程（官方 Approach 1） |
| R6 | 隐私泄漏 | 原始帧落盘、token 进日志、外联 | 默认不落盘、日志脱敏、出站白名单、审计脚本 | 关闭非必要日志与外联 |
| R7 | 单模型合规风险 | 逐任务权重/路由被认定为多模型 | 一个 checkpoint、rubric 仅作输入、无逐任务微调 | 去掉任何逐任务参数，只保留共享模型 |
| R8 | 语言→rubric 检索错误 | 同义指令、模糊语言 | top-2 检索 + 视觉消歧 + 置信度阈值 | 回退整任务语言 + 通用步骤提示 |
| R9 | 只在 32 任务上过拟合 | 泛化轴掉点 | GASV 分层验证、最差轴选择、定向增强 | 降低复杂度，优先保基础策略 |
| R10 | 榜单公式未知 | 成功率优先 vs 步骤分优先 | 同时报告两指标，选 Pareto 点；不押注单一公式 | 以成功率为硬约束，步骤分为次目标 |

## 9. 本轮最大风险

**一句话**：步骤进度伪标签的噪声会被 LWM 重排放大，导致模型为了“多拿一步分”选择更冒险的动作块、反而牺牲成功率；因此必须把成功概率作为硬门控，并保留“随时退回基础策略”的零等价回退。

## 10. 一句话押注

**最值得押注的是“评分细则 → 可校准进度 → 低预算动作块重排 → 步骤级恢复”这条链，而不是再堆一个更大的 VLA；成本与隐私是让这条链在 N 端口真实评测中稳定落地的服务层。**

## 11. 来源（检索日 2026-12-07）

- 赛事与任务入口：https://unibot.unitree.com/challenges.html
- 提交接口 README：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
- 任务卡示例：
  - https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07
  - https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json?v=2026-07
  - https://unibot.unitree.com/tasks_v2/fold_towel/info.json?v=2026-07
  - https://unibot.unitree.com/tasks_v2/spell_robot/info.json?v=2026-07
  - https://unibot.unitree.com/tasks_v2/color_arrangement/info.json?v=2026-07
  - https://unibot.unitree.com/tasks_v2/paper_cup_stacking/info.json?v=2026-07
- 排行榜页面：https://unibot.unitree.com/leaderboard.html
- 占位榜单数据：https://unibot.unitree.com/leaderboard_data.json
- 数据集 collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 官方模型仓库：https://github.com/unitreerobotics/unifolm-wla
- 规则文档（检索日未能直接打开，最终以官方为准）：
  - https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
  - https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SC2M-7 / UniBot-V3「SCORE」完整算法设计

## 1. 算法名称与定位

**SCORE**：**S**tep-**C**onditioned **R**ubric-**O**ptimized **R**obot **E**xecution。
中文名：**评分细则条件化的步骤分优化执行器**。
发布名：**UniBot-V3**（统一单模型系统的第三个版本化交付）。

SCORE 不是从零训练一个 32 任务巨型 VLA，而是在官方/开源 VLA 之上加三层能力：

1. **评分层**：把 32 张官方任务卡的 `score_steps` 解析成可审计的步骤图，用语言检索 + 视觉消歧得到当前 rubric 与当前步骤；
2. **推理层**：用弱监督步骤进度 critic 把整段演示变成密集进度信号；只在近失/不确定时，用小型 latent world model 对 $K$ 个动作块做重排；进度停滞时做步骤级恢复；
3. **服务层**：一个 checkpoint、N 端口共享后端、每端口会话隔离、deadline batching、固定观测 Pareto 配置；默认本地推理、不落盘、不外联。

**一句话**：SCORE 把“排行榜上的步骤分”变成“模型内部可计算、可校准、可回退的进度目标”，并用低成本测试时推理把近失回合救回来。

## 2. 核心思想（五句）

1. **评分细则就是任务结构**：HangCup 的 50/50、PlugInEthernet 的 30/30/40、FoldTowel 的 20×5 不是附属说明，而是官方定义的部分完成语义；模型应该显式知道“当前在拿哪一步的分”。
2. **没有逐帧标签，就做弱监督而不是假装有标签**：用任务卡步骤文本、演示视频、动作/夹爪/物体位移突变、少量人工校验，构造带噪声的进度标签；用序数损失与保精度阈值把噪声限制在可接受范围。
3. **测试时算力只花在近失边界**：正常 tick 单动作块；当进度 plateau、critic 方差高、预测步骤分接近阈值时，才采样 $K=2\!-\!4$ 个动作块，用 latent world model 预测未来进度并重排。
4. **失败处理要保步骤分**：整任务重开会丢掉已完成的步骤；RAR 只做“后退/重抓/重新对位”的短恢复，让当前步骤重新变得可完成。
5. **成本与隐私是服务层护城河**：N 端口共享一个模型、每端口状态隔离、延迟平滑、原始数据不落盘、token 不进日志；这些不直接加分，但决定系统能不能稳定、合规地跑完评测。

## 3. 形式化定义

### 定义 1（评分细则图）

任务 $k$ 的官方评分细则为
$$\mathcal R_k=(V_k,E_k,w_k),\qquad V_k=\{g_{k,1},\dots,g_{k,S_k}\},\qquad \sum_{j=1}^{S_k}w_{k,j}=1,$$
其中 $g_{k,j}$ 是第 $j$ 个评分点文本（如“抓住杯把”“把网线插入网口”），$w_{k,j}>0$ 是官方权重，$E_k\subseteq V_k\times V_k$ 是前置依赖（由任务卡顺序 + 文本语义 + 人工校验确定）。评分点总数 $S_k\in[2,5]$。

**约束**：权重与顺序只能来自官方任务卡；LLM 只做文本归一化与同义改写，不得改权重、不得增删评分点。这样 rubric 图是可审计的，不是模型幻觉。

### 定义 2（步骤进度与步骤分）

策略内部维护进度向量
$$p_t=(p_{t,1},\dots,p_{t,S_k})\in[0,1]^{S_k},$$
$p_{t,j}$ 表示第 $j$ 步的完成度。离线校准得到每个步骤的判定阈值 $\tau_{k,j}\in(0,1]$，步骤分估计为
$$\hat S_t=100\sum_{j=1}^{S_k}w_{k,j}\,\mathbf 1[\hat p_{t,j}\ge\tau_{k,j}].$$
任务成功定义为所有必要步骤完成：
$$Y_t=\prod_{j=1}^{S_k}\mathbf 1[\hat p_{t,j}\ge\tau_{k,j}]\quad\text{（对有序任务可再加依赖约束 }p_{t,j}\ge\tau\Rightarrow p_{t,j-1}\ge\tau\text{）}.$$
**注意**：$\hat S_t$ 是策略内部估计，不是官方评分；官方步骤分由评测系统根据真实任务状态判定。SCORE 只用它做训练信号、重排效用与恢复触发。

### 定义 3（策略）

共享 VLA 策略为
$$\pi_\theta(a_{t:t+H}\mid o_t,l,\mathcal R_{\hat k},p_t),$$
其中 $o_t$ 是四路图像 + 本体状态，$l$ 是整回合语言，$\mathcal R_{\hat k}$ 是检索到的评分细则图，$p_t$ 是当前进度，$H$ 是固定动作块长度。策略输出一个动作块
$$a_{t:t+H}=\{(q^{L}_{t+h},q^{R}_{t+h},g^{L}_{t+h},g^{R}_{t+h},\text{pivot}_{t+h})\}_{h=0}^{H-1}$$
（默认 `joint` 控制空间；`ee` 作为消融，二者不混用）。

### 定义 4（步骤进度 critic 与校准）

进度 critic 为
$$q_\phi(p_t,\sigma_t,b_t\mid o_t,l,\mathcal R_{\hat k}),$$
输出每步进度均值 $p_t$、方差 $\sigma_t$、步骤边界概率 $b_t$。训练标签来自弱监督（见 §5.2），损失为序数回归 + 边界对比 + 时序平滑：
$$\mathcal L_{\rm prog}=\sum_j \ell_{\rm ord}(p_{t,j},\tilde p_{t,j})+\lambda_b\mathcal L_{\rm bce}(b_t,\tilde b_t)+\lambda_s\|\Delta p_t\|_1.$$
**校准**：在留出校准集上，对每个任务-步骤选最小阈值 $\tau_{k,j}$，使得“判定完成”的精度至少 $1-\alpha$（默认 $\alpha=0.1$）。这比固定 0.5 更保守，能减少“误以为完成”导致的重排/恢复错误。

### 定义 5（Latent World Model）

LWM 在冻结视觉特征上做动作条件预测：
$$f_\psi:\ (z_t,a_{t:t+H})\mapsto(\hat z_{t+1},\Delta \hat p_t,\hat y_t,\hat\sigma_t),$$
其中 $z_t$ 是视觉/本体/进度的联合嵌入，$\Delta \hat p_t$ 是动作块执行后的进度增量，$\hat y_t$ 是成功概率，$\hat\sigma_t$ 是不确定性。训练数据来自 32k 演示的相邻片段；不做在线更新。

### 定义 6（重排效用与成功门控）

给定基础策略的候选动作块集合 $\mathcal A_t=\{a^{(1)},\dots,a^{(K)}\}$（$a^{(1)}$ 是基础 top-1），重排效用为
$$J(a)=\mathbb E[\Delta \hat S(a)]-\lambda_u\hat\sigma(a)-\lambda_c\|a-a^{(1)}\|^2,$$
$$\Delta \hat S(a)=100\sum_j w_{k,j}\big(\mathbf 1[p_{t,j}+\Delta \hat p_j(a)\ge\tau_{k,j}]-\mathbf 1[p_{t,j}\ge\tau_{k,j}]\big).$$
**成功门控**：只有当
$$\hat y(a)\ge \hat y(a^{(1)})-\delta_{\rm succ}$$
时才允许选非基础候选；默认 $\delta_{\rm succ}=0.02$。若没有候选通过门控，直接执行 $a^{(1)}$。这不是“保证提升”，而是**风险受控的保守重排**。

### 定义 7（步骤级恢复）

恢复策略
$$\pi_{\rm rec}(a_{t:t+H}^{\rm rec}\mid o_t,\mathcal R_{\hat k},j^\star,\mathcal D_{\rm ret})$$
在检测到当前步骤 $j^\star$ 停滞/回退时，从本地演示检索库 $\mathcal D_{\rm ret}$ 取同任务、同步骤、相似视觉状态的成功片段，生成子目标（后退/重抓/重新对位/重新接近），执行短恢复后交回主策略。恢复不使用整任务重开，不改变模型参数。

### 定义 8（N 端口服务与会话隔离）

服务端有 N 个端口 $\{8765,\dots,8765+N-1\}$，共享一个推理后端。每个端口对应一个 `SessionState`：
$$\text{SessionState}=(\text{history},\text{progress},\text{last action},\text{episode id},\text{token hash}),$$
不同端口的状态不得共享；`reset()` 只清空本端口状态。后端按请求 deadline 组 batch，超时降级为单请求；共享的是权重与特征提取器，不共享 episode 状态。

### 定义 9（隐私契约）

隐私契约
$$\mathcal C_{\rm priv}=(\text{collect},\text{retain},\text{access},\text{egress},\text{delete})$$
规定：只收集 `obs_delta_indices` 声明的键；原始图像默认不落盘；仅本地进程可访问；默认禁止出站网络；回合结束/进程退出时删除临时缓存。该契约是工程约束与审计目标，不宣称形式化差分隐私。

### 定义 10（训练目标）

$$\mathcal L=\mathcal L_{\rm act}+\lambda_1\mathcal L_{\rm step}+\lambda_2\mathcal L_{\rm prog}+\lambda_3\mathcal L_{\rm cal}+\lambda_4\mathcal L_{\rm lwm},$$
其中 $\mathcal L_{\rm act}$ 是动作块回归/流匹配损失，$\mathcal L_{\rm step}$ 是步骤完成分类（弱标签），$\mathcal L_{\rm prog}$ 是定义 4 的进度损失，$\mathcal L_{\rm cal}$ 是校准/温度缩放损失，$\mathcal L_{\rm lwm}$ 是 LWM 的进度/成功预测损失。默认 $\lambda_1=0.2,\lambda_2=0.2,\lambda_3=0.05,\lambda_4=0.1$，在验证集上网格搜索。

## 4. 系统架构

### 4.1 离线流水线

```
32 张任务卡 JSON
   │ 解析/归一化（不改权重/顺序）
   ▼
评分细则图 R_k + 文本索引
   │
   ├──► 语言→rubric 检索器（CLIP/文本嵌入）
   │
   ▼
32k 演示（4 相机 + 本体 + 语言）
   │
   ├──► VLM/时序对齐 → 弱步骤标签
   ├──► 动作/夹爪/位移突变 → 边界候选
   └──► 5–10% 人工校验 → 校准集
   │
   ▼
共享 VLA（LoRA/适配器）+ 进度头 + LWM
   │
   ▼
检索库（特征 + 步骤标签，不存原始视频）
```

### 4.2 在线推理流水线

```
每个 get_action(obs):
  1. 语言 l → rubric top-2 → 视觉消歧 → R_k
  2. 共享 VLA 编码 obs → z_t
  3. 进度 critic → p_t, σ_t, b_t
  4. 基础策略 → 候选动作块 A_t（正常 K=1，事件触发 K=2–4）
  5. 若 trigger_rerank(p_t, σ_t, b_t):
        LWM 预测每个候选的 Δp, y, σ
        成功门控 + 效用重排 → a*
     否则: a* = a^(1)
  6. 若 trigger_recovery(p_t, b_t):
        检索成功片段 → 子目标 → 短恢复 a*
  7. 输出动作字典（含 meta.token）
  8. 更新本端口 SessionState；回合末 reset
```

### 4.3 服务拓扑

```
机器人 0 ──► :8765 ─┐
机器人 1 ──► :8766 ─┼──► 请求队列（deadline 排序）──► 共享推理后端 ──► GPU
机器人 2 ──► :8767 ─┘         │
                              ├── SessionState[0]
                              ├── SessionState[1]
                              └── SessionState[2]
```

## 5. 关键组件设计

### 5.1 RRG：评分细则图与检索

**输入**：32 个 `tasks_v2/<slug>/info.json`，字段包括 `task_id`、`slug`、`zh_name`、`en_name`、`score_steps`、`generalization`。
**输出**：每个任务的 `RubricGraph`：
```python
RubricGraph(
  task_id="T26",
  slug="plug_in_ethernet",
  steps=[
    Step(id=1, text_zh="抓住网线", text_en="Grab the ethernet cable", weight=0.30, deps=[]),
    Step(id=2, text_zh="抓住网口", text_en="Hold the network port", weight=0.30, deps=[]),
    Step(id=3, text_zh="把网线插入到网口中", text_en="Plug the cable into the network port", weight=0.40, deps=[1,2]),
  ],
)
```
**解析规则**：
1. 直接读 `score_steps`，权重 = `score / 100`；若权重和不为 1，按比例归一但记录告警；
2. 顺序默认按数组顺序；若文本出现“先/再/然后/最后”或明显空间依赖，加入 `deps`；
3. 用 LLM 只做同义改写/双语对齐，输出需通过 schema 校验；任何权重/步骤数变化都拒绝；
4. 人工抽查 32 个任务，重点看多物体任务（SpellRobot、ColorArrangement）和长时序任务（FoldTowel）。

**检索**：
- 建两种索引：`text_index`（步骤文本 + 任务名 + 同义词）与 `visual_index`（演示首帧/关键帧特征）；
- 语言 $l$ 先检索 top-2 任务，再用当前视觉状态与最近进度消歧；
- 置信度低于阈值时回退到“整任务语言 + 通用步骤提示”，不强行猜 rubric。

**注入方式**：不改变官方 `observation.language`；在策略内部构造 step prompt：
```
Task: plug the ethernet cable into the network port.
Current rubric step 3/3: plug the cable into the network port (40%).
Already completed: grab the cable; hold the port.
Next: align the cable with the port and insert; do not drop the cable.
```
该 prompt 只进入策略内部文本编码器，不修改 API。

### 5.2 SPC：弱监督步骤进度 critic

**为什么不能直接监督**：官方任务卡只有步骤文本与权重，没有“第 t 帧属于第 j 步”的标签；人工逐帧标注 32k episodes 不现实。
**弱标签流水线**：
1. **跨模态对齐**：用冻结 VLM/CLIP 提取视频帧特征与步骤文本特征，做动态时间规整（DTW）或最优传输，得到每帧对步骤的软分配；
2. **边界证据**：夹爪开合变化、末端速度峰值、物体位移突变、图像光流突变，作为边界候选；
3. **一致性过滤**：软分配必须满足步骤顺序（或依赖图），否则丢弃该片段；
4. **人工校验**：每任务抽 5–10 个片段，标边界与完成状态，估计噪声率并校准阈值；
5. **难例挖掘**：对 critic 方差高/边界模糊的片段优先人工检查。

**模型**：冻结 VLA 视觉塔的最后两层特征 + 本体状态 + 语言嵌入 → 2 层因果 Transformer（hidden 256, 4 heads）→ 每步 `sigmoid` 进度 + `logvar` + 边界 `sigmoid`。参数量 <5M，推理 <2ms（目标）。
**训练**：
- 序数损失：对进度标签做 bin 化，使用 CORAL/序数 BCE，避免把 0.8 当回归硬拟合；
- 边界对比：相邻帧在不同步骤时，嵌入距离应大于同步骤；
- 时序平滑：惩罚相邻 tick 的进度回退（允许恢复时例外）；
- 校准：温度缩放 + 保精度阈值。

**输出使用**：
- `p_t` 用于步骤分估计、重排效用、恢复触发；
- `σ_t` 用于决定是否重排；
- `b_t` 用于步骤切换与恢复窗口。

**风险**：弱标签噪声会污染 critic。缓解：保守阈值、序数损失、人工校准集、按任务分层报告；若某任务校准不通过，回退到动作阶段启发式（夹爪开合 + 末端位移），不强行使用 critic。

### 5.3 LWM-R：latent world model 动作块重排

**输入**：冻结视觉特征 $z_t$（VLA 中间层池化 + 本体 + 进度），候选动作块 $a_{t:t+H}$。
**模型**：
```
z_t ──► action encoder(a_{t:t+H}) ──► concat ──► 2 层 Transformer ──► Δp, y, σ
```
参数量目标 <100M；训练数据为演示中的 $(z_t,a_{t:t+H},p_{t+H},y)$；多步预测用 teacher forcing + 1-step rollout，避免长程漂移。
**候选生成**：
- 基础策略带随机动作头（flow/diffusion 或 dropout）时，采样 $K$ 个；
- 若策略是确定性回归，则用输入扰动/动作头 dropout/小幅动作噪声生成 $K-1$ 个候选；
- $K$ 默认 1；触发重排时 $K=2$（保守）或 4（激进，仅离线实验）。
**触发条件**（任一）：
1. 当前步骤 $\Delta p$ 低于阈值持续 $N$ tick；
2. critic 方差 $\sigma_t$ 高于任务-步骤分位数；
3. 预测步骤分 $\hat S_t$ 距最近阈值 $<5$ 分；
4. 基础动作块与上一块差异过大（可能抖动）。
**效用**：定义 6；成功门控是硬约束，避免“为了步骤分牺牲成功率”。
**推理成本**：LWM 前向 <5ms（目标），只在触发时执行；特征可缓存，候选共享视觉编码。
**风险**：OOD 时预测偏差。缓解：分层验证、不确定性阈值、成功门控、随时回退 $a^{(1)}$。

### 5.4 RAR：步骤级恢复

**触发**：
- `p_{t,j}` 连续 $N_r$ tick 不增（默认 $N_r=10$）；
- 夹爪闭合但物体未移动（空抓）；
- 物体被推离工作区/目标位；
- 步骤分估计回退（例如放置后物体掉落）。

**恢复原语**（只允许安全、短时、可回退的动作）：
1. `retreat`：沿接近方向后退 5–10cm；
2. `regrasp`：张开夹爪、重新对准、闭合；
3. `reorient`：小幅旋转腕部，改变抓取角；
4. `re-approach`：从当前位姿重新接近目标；
5. `release-and-retry`：若物体卡住，轻放后重抓。

**检索**：本地特征库按 `(task, step, visual embedding)` 检索 top-k 成功片段；要求视觉相似度 > 阈值，且步骤标签一致；检索不到就只做规则恢复。
**子目标**：取检索片段中“恢复完成、步骤可继续”的帧，作为视觉子目标；用当前策略的条件图像/文本接口注入（不改变官方观测）。
**超时**：恢复最多 1–2 秒；超时则回到主策略，不重开整任务。
**风险**：恢复动作引入新碰撞/掉落。缓解：原语白名单、速度/力限制（通过位置动作间接实现）、超时停止、恢复后重新评估进度。

### 5.5 VLA 主干与动作头

**默认主干**：UnifoLM-VLA-0 或同量级开源 VLA（2B–7B），冻结视觉塔，LoRA/适配器微调语言-动作头；如果显存/延迟紧张，用 2B 级模型 + 量化。
**控制空间**：默认 `joint`，与数据集动作空间一致，避免 IK 误差；`ee` 作为消融（需要 IK/逆运动学，接口支持但成本更高）。
**动作块**：`action_chunk_size=8` 起步；延迟高则 16，需要更频繁重规划则 4；这是全局固定值，不能逐任务改。
**步骤辅助头**：与动作头共享 trunk，输出步骤分类/进度；训练时用弱标签，推理时供 critic 初始化（critic 也可独立）。
**不做**：不加 torque 输出、不调用仿真器、不做逐任务权重、不在评测期更新参数。

### 5.6 CABS：成本感知共享服务

**端口层**：每个端口一个轻量 websocket 服务，只做协议、token 校验、`SessionState` 读写；不加载模型。
**共享后端**：一个模型实例 + 一个请求队列；按 deadline 排序，超过 deadline 的请求降级为单请求（不等待 batch）。
**会话隔离**：`SessionState` 包含 history、progress、last action、episode id；`reset()` 只清本端口；禁止全局可变状态。
**观测 Pareto**：
- 配置 A：4 相机，`240×320`，图像 `[0]`，本体 `[-2,0]`；
- 配置 B：2 相机（左右高位 + 左右腕部二选一），`224×224`，本体 `[-4,-2,0]`；
- 离线比较 SR/StepScore/延迟/显存，选一个固定配置；metadata 不能运行时切换。
**早退**：若主干有中间层分类头，置信度高时提前退出；否则用动作块缓存/特征缓存降低重复计算。
**压测**：N=1/2/3 的 p50/p99、并发错误率、状态隔离测试；目标 p99 ≤150ms（内部 SLO，待实测）。
**回退**：共享后端不稳定 → 每端口独立进程（官方 Approach 1）；延迟仍超 → 降分辨率/减相机/减 K。

### 5.7 PBD：隐私默认架构

| 数据项 | 收集 | 保留 | 访问 | 出站 | 删除 |
|---|---|---|---|---|---|
| 四路 RGB | 仅 `obs_delta_indices` 声明 | 内存，回合结束释放 | 本机推理进程 | 禁止 | 自动 |
| 本体状态 | 仅声明键 | 内存 | 本机 | 禁止 | 自动 |
| 原始视频 | 不收集 | 不落盘 | — | 禁止 | — |
| 聚合指标（延迟/步骤分） | 是 | 本地日志，脱敏 | 本机 | 默认禁止 | 手动/定时 |
| token | 环境变量 | 不写日志 | 端口进程 | 禁止 | 进程退出 |
| 检索特征 | 本地生成 | 本地索引 | 本机 | 禁止 | 可删除 |

**实现要点**：
- 日志函数默认只接受标量/枚举，拒绝 ndarray/图像；
- 异常堆栈不打印 `obs`；
- 端口进程使用独立临时目录，退出清理；
- 出站防火墙默认 deny，仅允许本地依赖；
- 提供 `privacy_audit.py`：扫描日志/临时目录/网络连接，输出审计报告。

**边界**：这不是“形式化差分隐私”或“同态加密”的承诺；它解决的是**数据最小化、保留期限、访问边界、出站控制**。隐私不直接提升排行榜分数，但降低合规风险与数据泄露面。

## 6. 训练流程

### 6.1 数据与分层

1. 按任务、episode、语言、泛化轴建立索引；泛化轴用任务卡 `generalization` 字段 + 视觉属性聚类 + 人工抽查；
2. 划分 train/val/calib/test：test 按任务留出与按泛化轴留出各一套；
3. 对每个任务-步骤统计样本量；长尾步骤（FoldTowel 第 4/5 步、SpellRobot 后几个字母）标记为稀有层，评估时单独报告；
4. 所有图像 resize 到固定配置；动作归一化到数据集统计量。

### 6.2 阶段

**S0：rubric 解析与弱标签**
```python
rubrics = [parse_task_card(json.load(open(p))) for p in task_jsons]
validate_schema(rubrics)
index = build_text_index(rubrics)
pseudo = []
for episode in demos:
    soft = vlm_text_video_alignment(episode.frames, rubrics[episode.task])
    bounds = detect_boundaries(episode.actions, episode.gripper, episode.flow)
    pseudo.append(align_and_filter(soft, bounds, rubrics[episode.task]))
calib = human_check(sample(pseudo, 0.07))
```

**S1：VLA 适配**
- 冻结视觉塔；LoRA 微调语言-动作头；
- 损失：动作块回归/流匹配 + 步骤辅助分类；
- 数据增强：背景替换、物体位置扰动、干扰物、轻度颜色/光照变化；不改变动作语义；
- 用 GASV 的最差轴选择 checkpoint。

**S2：critic 训练**
- 冻结 VLA 特征；训练 2 层时序 Transformer；
- 序数损失 + 边界对比 + 时序平滑；
- 校准集上选 $\tau_{k,j}$，报告每任务精度/召回。

**S3：LWM 训练**
- 从演示取 $(z_t,a_{t:t+H},p_{t+H},y)$；
- 预测 $\Delta p$、成功概率、不确定性；
- 用 1-step rollout + 多步 teacher forcing；在留出任务上测 OOD。

**S4：检索库**
- 只存特征、步骤标签、任务/步骤键；不存原始视频；
- 建 FAISS/本地向量索引；定期重建。

**S5：离线评测/消融**
- 指标：SR、StepScore、近失转化率、进度校准、延迟、显存、隐私审计；
- 消融：去掉 RRG / SPC / LWM-R / RAR / CABS 各一次。

### 6.3 训练伪代码

```python
for batch in loader:
    obs, lang, actions, task = batch
    rubric = rubric_index[task]
    z = vla.encode(obs, lang, rubric_prompt(rubric))
    a_pred = vla.action_head(z)
    loss_act = action_loss(a_pred, actions)

    p_pred, sigma, boundary = critic(z, rubric)
    loss_prog = ordinal_loss(p_pred, batch.pseudo_progress) \
              + bce(boundary, batch.pseudo_boundary) \
              + smoothness(p_pred)

    delta_p, y_pred, lwm_sigma = lwm(z, actions)
    loss_lwm = mse(delta_p, batch.delta_progress) + bce(y_pred, batch.success)

    loss = loss_act + 0.2*loss_step + 0.2*loss_prog + 0.05*loss_cal + 0.1*loss_lwm
    loss.backward()
    optimizer.step()
```

## 7. 推理流程

### 7.1 `get_action` 伪代码

```python
class ScorePolicy:
    def __init__(self, token):
        self.token = token
        self.vla = load_vla()
        self.critic = load_critic()
        self.lwm = load_lwm()
        self.retriever = load_retriever()
        self.rubric_index = load_rubric_index()
        self.session = SessionState()

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_arm": [-2, 0],
                "observation.state.right_arm": [-2, 0],
                "observation.state.left_gripper": [-2, 0],
                "observation.state.right_gripper": [-2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [240, 320],
                "observation.images.cam_right_wrist": [240, 320],
            },
            "action_chunk_size": 8,
            "token": self.token,
        }

    def reset(self):
        self.session.reset()

    def get_action(self, obs):
        lang = obs["observation.language"]
        rubric = self.rubric_index.retrieve(lang, obs, top_k=2)
        z = self.vla.encode(obs, lang, rubric.prompt())
        p, sigma, boundary = self.critic(z, rubric)

        candidates = self.vla.sample_chunks(z, rubric, p, K=1)
        if self.need_rerank(p, sigma, boundary):
            candidates = self.vla.sample_chunks(z, rubric, p, K=4)
            scores = [self.lwm.utility(z, a, p, rubric) for a in candidates]
            best = int(np.argmax(scores))
            if self.success_gate(candidates[best], candidates[0]):
                chosen = candidates[best]
            else:
                chosen = candidates[0]
        else:
            chosen = candidates[0]

        if self.need_recovery(p, boundary):
            chosen = self.recovery(z, rubric, p, chosen)

        self.session.update(chosen, p, rubric)
        return self.to_action_dict(chosen, self.token)
```

### 7.2 服务伪代码

```python
# N 个端口共享一个后端；每端口一个 SessionState
sessions = {port: ScorePolicy(token) for port in range(8765, 8765 + N)}

async def handle(port, obs):
    policy = sessions[port]          # 端口隔离
    if obs is None:
        policy.reset()
        return {"ok": True}
    return policy.get_action(obs)

# deadline batching 伪代码
async def inference_loop():
    while True:
        reqs = await queue.pop_batch(max_batch=4, max_wait_ms=5)
        reqs = sorted(reqs, key=lambda r: r.deadline)
        ready = [r for r in reqs if r.deadline > now()]
        if not ready:
            for r in reqs: r.reply(timeout())
            continue
        results = backend.batch_infer([r.policy_state for r in ready])
        for r, out in zip(ready, results):
            r.reply(out)
```

### 7.3 动作字典

默认 `joint`：
```python
{
  "meta.token": token,
  "action.left_arm": np.ndarray((8, 7), np.float32),
  "action.right_arm": np.ndarray((8, 7), np.float32),
  "action.left_gripper": np.ndarray((8, 1), np.float32),
  "action.right_gripper": np.ndarray((8, 1), np.float32),
  "action.pivot": np.ndarray((8, 7), np.float32),
}
```
`ee` 消融时替换为 `action.left_ee_pose_gripper_base` / `action.right_ee_pose_gripper_base`，形状 `(8, 6)`。同一 submission 只选一种，不混用。

## 8. 目标函数与优化

### 8.1 训练目标

- 动作损失：若主干是回归头，用 L1/Huber；若 flow/diffusion，用去噪/流匹配损失；
- 步骤辅助：弱标签步骤分类 CE；
- 进度：序数损失 + 边界 BCE + 平滑；
- 校准：温度缩放/保精度阈值；
- LWM：进度增量 MSE + 成功 BCE + 不确定性 NLL。

### 8.2 重排目标

$$\max_{a\in\mathcal A_t} J(a)\quad\text{s.t.}\quad \hat y(a)\ge \hat y(a^{(1)})-\delta_{\rm succ}.$$
若约束不可行，选 $a^{(1)}$。**优先级**：成功率硬约束 > 步骤分 > 动作平滑 > 成本。

### 8.3 成功率/步骤分双目标

由于官方排名公式未公开，SCORE 同时报告：
- 成功率 SR；
- 平均步骤分 StepScore；
- 近失转化率：失败但步骤分 ≥50 的回合占比；
- Pareto 前沿：不同 $\delta_{\rm succ}$ 下的 (SR, StepScore)。

默认提交选 **SR 不下降超过 1pp 的前提下 StepScore 最大** 的配置；若官方明确步骤分权重更高，再调整 $\delta_{\rm succ}$。

## 9. 成本与延迟预算

| 项 | 目标/估计 | 说明 |
|---|---|---|
| 推理模型 | 2B–7B，LoRA/量化 | 7B 4-bit 约 4–5GB 权重；2B 更利于 N=3 共享 |
| 观测 | 4 相机 240×320，图像 `[0]`，本体 `[-2,0]` | 全局固定；另做 2 相机 224×224 的 Pareto 对照 |
| 动作块 | 8 | 兼顾响应与吞吐；延迟高时 16，重规划需求高时 4 |
| 基础推理 | K=1 | 正常 tick |
| 重排 | K=2–4，事件触发 | 目标 <10ms（LWM 前向） |
| p99 SLO | ≤150ms/次（内部目标） | 以官方实测为准；超时降级单请求 |
| GPU | 1×24GB 原型，N=3 | 共享后端；若显存不足用 2B/INT8 |
| 训练 | 3,000–5,000 GPU·h | LoRA + critic + LWM + 标注 |
| 人工 | 6–8 人周 | rubric 解析、弱标签校验、评测/消融 |

**成本控制原则**：
1. 不逐任务加载模型；一个 checkpoint 服务全部任务；
2. 不做每 tick 世界模型规划；只在近失/不确定时重排；
3. 观测配置一次选定，运行时不能改 metadata；
4. 缓存视觉特征与动作块，减少重复编码；
5. 共享后端失败时回退独立进程，优先保证评测完成。

## 10. 隐私与合规设计

**数据流**：
```
评测端 ──obs（已按 metadata 裁剪）──► 本地端口进程
   │                                      │
   │                                      ├── 内存推理
   │                                      ├── 聚合指标（无像素）
   │                                      └── 回合结束释放
   └── 无云端调用；无第三方 API；无原始视频落盘
```

**审计清单**：
- [ ] `obs` 不进入异常日志/堆栈；
- [ ] token 只从 `UNIBOT_SUBMISSION_TOKEN` 读取，不打印；
- [ ] 临时目录按端口隔离，退出清理；
- [ ] 默认出站 deny，仅本地依赖；
- [ ] 检索库只存特征，不存原始视频；
- [ ] `privacy_audit.py` 扫描通过；
- [ ] 本地调试采样需显式开启、脱敏、限期删除。

**边界**：不宣称形式化隐私保证；如果官方要求更严格（如禁止任何日志），直接关闭所有非必要日志。

## 11. 与官方接口的兼容性清单

| 官方要求 | SCORE 设计 | 验证 |
|---|---|---|
| 一个 policy 类，`metadata`/`get_action`/`reset` | `ScorePolicy` 实现三者 | 用 `example/run_client.py` 本地回放 |
| `control_space` 为 `joint` 或 `ee`，互斥 | 默认 `joint`；`ee` 仅作离线消融 | metadata 只返回一种；动作键匹配 |
| `obs_delta_indices` 决定观测键与堆叠 | 只声明必要键；图像 `[0]`，本体 `[-2,0]` | 客户端校验形状/堆叠 |
| `image_resize` 全局固定 | 固定 240×320（或 Pareto 选定的 224×224） | 不在运行时改 |
| `action_chunk_size` 固定 | 8（可离线选 4/16） | 所有动作数组首维 = 8 |
| token 在 metadata 与 `meta.token` 双重校验 | 环境变量读取，不日志 | 本地握手/逐步校验 |
| N 个连续端口，状态隔离 | 共享后端 + 每端口 SessionState | N=1/2/3 并发测试 |
| 延迟/动作规律性被记录 | deadline batching、动作平滑、超时降级 | 压测 p50/p99 |
| 无 torque/仿真器/task_id | 不调用；语言→rubric；动作级推理 | 代码审计 |
| 单模型覆盖全部任务 | 一个 checkpoint；rubric 仅输入；无逐任务权重 | 参数清单/hash 审计 |
| 评测期不做在线学习 | 只做推理/重排/恢复；参数冻结 | 版本 hash 前后一致 |

**不能做的事**（明确写进工程规范）：
- 不在 `metadata` 里逐任务切换 `image_resize`/`action_chunk_size`；
- 不返回 torque/CBF/仿真轨迹；
- 不依赖 task_id；
- 不在评测期更新权重、不写经验回放、不做在线梯度；
- 不为每个任务保存独立模型/独立 LoRA（会被视为多模型风险）。

## 12. 实验设计与判定门

### 12.1 离线评测

| 编号 | 实验 | 目标 | 判定门（内部目标） |
|---|---|---|---|
| E1 | rubric 解析覆盖 | 32/32 任务解析成功，权重/步骤数无误 | 覆盖率 100%；人工抽查错误 0 |
| E2 | 弱标签/边界质量 | 步骤边界 F1、进度单调性 | 边界 F1 ≥0.80；单调性 ≥0.95 |
| E3 | 进度校准 | 步骤完成判定精度/召回、StepScore 估计误差 | 精度 ≥0.90；StepScore MAE ≤10 分；Spearman ≥0.80 |
| E4 | LWM 重排 | 离线近失集上的 SR/StepScore | StepScore 相对 +5%；SR 下降 ≤1pp |
| E5 | RAR 恢复 | 停滞/空抓/物体移位场景 | 近失转化率 +20% 相对；SR +3pp |
| E6 | 泛化轴分层 | 位置/干扰物/背景/未见物体/人为扰动 | 最差轴 SR 下降 ≤5pp vs 平均 |
| E7 | 共享服务 | N=1/2/3 的延迟、吞吐、隔离 | p99 ≤150ms（目标）；零状态串扰 |
| E8 | 隐私审计 | 落盘/日志/出站/ token | 无原始帧落盘；token 不在日志；出站 deny |
| E9 | 单模型合规 | 一个 checkpoint、无逐任务权重 | 参数 hash/文件清单审计通过 |
| E10 | 消融 | 去 RRG/SPC/LWM-R/RAR/CABS | 每个 P0 组件单独开启有正增益；否则降级 |
| E11 | 官方评测 | 预约真机 A/B | 若可用：SR 不降、StepScore 提升；否则以离线为准 |
| E12 | 失败分类 | 近失/空抓/放置偏移/插入失败 | 失败类型可解释；恢复覆盖率 ≥60% |

### 12.2 评价指标

- **SR**：官方成功率；
- **StepScore**：官方平均步骤分；
- **近失转化率**：失败回合中 StepScore ≥50 的比例；
- **进度校准**：ECE/Brier、每任务-步骤精度/召回；
- **恢复成功率**：触发恢复后当前步骤完成的比例；
- **服务指标**：p50/p99、超时率、并发错误率、状态隔离失败数；
- **隐私指标**：原始帧落盘数（目标 0）、token 日志命中数（目标 0）、出站连接数（目标 0）。

### 12.3 消融

1. 基础 VLA（无 rubric、无 critic、无重排、无恢复）；
2. +RRG；
3. +SPC；
4. +LWM-R；
5. +RAR；
6. +CABS；
7. 全量 SCORE。

每个消融至少 3 个随机种子（若训练随机性显著）；报告均值与 95% 置信区间。离线测试集按任务留出与按泛化轴留出各一套，避免只记住 32 个任务。

## 13. 正确性/合理性论证

### 命题 1（校准后的步骤分估计是保守的）

若对每个任务-步骤，阈值 $\tau_{k,j}$ 在独立校准集上按“判定完成精度 ≥1-α”选取，且校准集与测试集同分布，则测试集上被判定为完成的步骤中，真实完成比例至少约 $1-\alpha$（有限样本下有置信区间）。因此 $\hat S_t$ 倾向于**低估**而非高估步骤分，适合作为重排/恢复的保守信号。

**说明**：这是保精度阈值的直接后果，不是形式化证明；分布漂移时需重新校准。

### 命题 2（成功门控下的重排是风险受控的）

若 LWM 的成功预测在候选集上排序正确，且门控 $\hat y(a)\ge \hat y(a^{(1)})-\delta$ 成立，则重排不会选择“预测成功率显著更低”的候选；在最坏情况下回退到 $a^{(1)}$。**不宣称**重排一定提升真实成功率；它只是把“步骤分更高且成功风险不显著增加”的候选挑出来，实际收益由 E4 衡量。

### 命题 3（端口隔离保证 episode 独立）

若每个端口有独立 `SessionState`，后端推理对每个请求是纯函数（相同输入/权重/确定性模式下输出相同），且 batch 不跨请求共享可变状态，则 N 端口并发等价于 N 个独立单端口服务。**前提**：后端不使用全局随机数/全局缓存污染；实现中固定 seed 或每请求独立 RNG。

### 命题 4（隐私契约降低暴露面）

数据最小化 + 不落盘 + 出站 deny + 端口隔离，减少了原始图像在磁盘、日志、网络三个通道的暴露面；但这不是形式化差分隐私，不能量化“攻击者能推断多少”。它的价值是可审计、可合规、可关闭。

## 14. 风险与回退

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R1 | 弱标签噪声污染 critic | 序数损失、时序平滑、人工校准、保精度阈值 | 回退动作阶段启发式 |
| R2 | LWM OOD/预测偏差 | 分层验证、不确定性门控、成功门控 | 回退基础 top-1 |
| R3 | 步骤分与成功率冲突 | SR 硬约束、Pareto 报告 | 关闭重排，保 SR |
| R4 | 重排/恢复延迟 | K≤4、事件触发、缓存、deadline | 单候选/纯反应式 |
| R5 | N 端口串扰/队头阻塞 | 每端口 SessionState、deadline、并发测试 | 独立进程 |
| R6 | 隐私泄漏 | 不落盘、日志脱敏、出站 deny、审计 | 关闭非必要日志/外联 |
| R7 | 单模型合规 | 一个 checkpoint、无逐任务权重 | 去掉任何逐任务参数 |
| R8 | 语言/rubric 检索错误 | top-2 + 视觉消歧 + 阈值 | 整任务语言 + 通用提示 |
| R9 | 只在 32 任务过拟合 | GASV 最差轴、留出任务、增强 | 降低复杂度，保基础策略 |
| R10 | 官方排名公式未知 | 同时报告 SR/StepScore，Pareto | 以 SR 为硬约束 |

**零等价回退链**：
```
LWM-R 失效/超时 → 基础策略 top-1
RAR 失败/超时 → 重试当前步骤，不重开任务
SPC 校准失败 → 动作阶段启发式（夹爪/位移）
RRG 检索失败 → 整任务语言 + 通用步骤提示
CABS 共享后端异常 → 每端口独立进程
隐私审计失败 → 关闭日志/外联，仅保留内存推理
```

## 15. 本轮最大风险

**一句话**：步骤进度伪标签的噪声会被 LWM 重排放大，导致模型为了“多拿一步分”选择更冒险的动作块、反而牺牲成功率；因此成功概率门控与“随时退回基础策略”的零等价回退是本方案的生死线。

## 16. 一句话押注

**最值得押注的是“官方评分细则 → 可校准步骤进度 → 低预算动作块重排 → 步骤级恢复”这条链：它直接对着排行榜的步骤分，且完全不依赖官方未提供的 torque、仿真器或 task_id；成本与隐私则是让它在 N 端口真实评测中稳定落地的服务层。**
<!-- ARTIFACT:END -->