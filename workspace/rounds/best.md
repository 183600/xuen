<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B9（灵感循环 · 技能学习 / 开源生态 / 泛化能力）

**本轮随机灵感词**：技能学习、开源生态、泛化能力

**消歧说明**：沿用 UB-B6/B7/B8 确认的「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，32 真机桌面任务）为唯一对象。本轮实时抓取复核（检索日期 2026-12-03）：挑战赛页、排行榜页、提交仓库 README 全文复抓（接口未变更）、HF unitreerobotics org 全量数据集/模型清单、UnifoLM-WLA-1.0 项目页全文、UnifoLM-ER-1/ER-Flow/WMA-0-Dual 模型卡、官方公告报道（凤凰网 2026-07-10），获得 7 条改变设计的一级事实（F-B901..F-B907）——尤其是官方新开源的 UnifoLM-ER-1/ER-Flow 与 WLA-1.0 完整架构谱系，直接改写两条继承路径（世界模型蒸馏教师、感知语义先验）。排行榜公开静态页无数据行（动态加载、需会话，API 端点返回 SPA 回退页）；「榜首成功率 <30%」维持用户侧情报与继承状态（F-B905 诚实登记），公开渠道未证实。

**本轮定位与继承关系**：承接 UB-B8（GeoChunk-VLA），顺延编号 UB-B9，开启「OpenSkill-VLA（技能 token 检索库 × 开源具身推理副脑 × 五泛化结构化对策）」子线（命题 P-B901 起、风险 R-B901 起、事实 F-B901 起、实验 e-B90 系列、探针 T-B901）。三个灵感词的转译（转译依据 F-B801..F-B806 + 本轮实时核实 F-B901..F-B907）：

- **技能学习** → 官方 ER-Flow 已内置 RVQ 动作离散化（EEF 位姿 / EE 关节 / 下身三组件独立 RVQ、共享时间步、同步进 VLM），且 WLA-1.0 训练目标 discrete+continuous 并存、VLM→MMDiT 动作专家 stop-grad（F-B902）。32 任务固定、无需零样本学新技能，正确转译是**技能 token 检索库（Skill-Token Library & Retrieval）**：在 32k episodes 上自训轻量 RVQ（复用官方离散化思想，五组拓扑对齐 F-B803），把任务流切成 1s 技能片段并聚类为 ~40–80 个技能原语（grasp-L/R、place、insert、handover、pour、fold、wipe…），每条目 =（前置 embedding E_pre、RVQ token 前缀 P_i、后置校验子 post_i、失败统计 fail_stat）；推理仅在相位切换点做一次向量检索（~1ms 查表，不进 5ms 执行步预算），技能 token 前缀经 FiLM/前缀 cross-attn **软条件化**动作头；B703 飞轮升级为技能级自演化（高 Q_score rollout 蒸馏入库、失败统计回写检索阈值）。与 B701 Context-Memory（短期上下文 KV）正交：这是跨任务持久技能记忆。
- **开源生态** → 官方开源谱系大爆发，正好补两条短板：①UnifoLM-ER-1-4B（Apache-2.0，Qwen3-VL-4B 底座，5M+ 样本）在 16 个具身感知基准上 7 项开源第一——RefSpatial-Bench 61.7 / Where2Place 82.0 / Pixmo-Point 73.8 / RoboSpatial 73.1 / RoboVQA 62.4 / EmbSpatial 73.1 / CV-Bench 88.6（F-B901），正好替换/增强 B601 的 OV-Obj 与 B802 位姿头的语义先验（指代解析、点预测、属性推断）；②UnifoLM-ER-Flow 的光流动态区域 mask token（F-B902）是**轻量交互焦点世界建模**（预测未来变化区域而非生成图像），比 WMA-0 视频生成更轻、天然绕开 Q-B602 图像生成争议——升级 IP-B803 蒸馏教师与 IP-B804 重排打分；③WMA-0 模型卡官方明示「策略增强」用法（F-B903），Q-B802 合法性风险实质下降；④许可清单：WLA-1.0/ER-1/ER-Flow Apache-2.0、WMA-0 CC BY-NC-SA 4.0（非商业参赛合规）；⑤社区生态已现 GGUF 量化与第三方微调（F-B907），量化链路服务 B801 固定形状推理。**与 B8 修剪的边界澄清（非推翻）**："外部数据"修剪针对策略主干训练数据混入；ER-1/ER-Flow 是推理时辅助模块与监督信号源（与 OV-Obj 同类），不触碰策略主干数据纪律，留 Q-B901/Q-B902 澄清。
- **泛化能力** → 官方公告精确给出五场景：位置变化 / 干扰物存在 / 桌面背景差异 / 未见物品 / 人为干扰（F-B906，任务集名 DAPTO 2），且赛事直指"具身智能大模型泛化性不足"。正确转译是**五场景结构化对策矩阵**，每场景一个机制、全部挂既有骨干、无新增在线模型：位置→B802 相对位姿 + ER-1 指代解析目标多假设（K≤3 价值择优）；干扰物→ER-Flow mask 交互焦点 + 注意力掩码（非交互区自动降权）；背景→**官方帧自增强**（前景分割 + 背景置换，episode 互采，无外部数据）；未见物品→ER-1 属性推断（尺寸→夹爪开度先验、可抓轴→n̂ 先验）+ 技能库按属性而非实例检索；人为干扰→人手检测预信号并入 s_collision 判据（κ 保持 8 信号）+ 守卫后缀提前减速 + B405 协同恢复。

**本轮实时核实事实（检索日期 2026-12-03，全文抓取）**：
- F-B901：UnifoLM-ER-1-4B 开源（Apache-2.0）：Qwen3-VL-4B 底座、5M+ 样本（点预测/检测/多图推理/2D 轨迹预测/3D 检测/空间 QA），16 基准 7 项开源第一（RefSpatial-Bench 61.7、Where2Place 82.0、Pixmo-Point 73.8、RoboSpatial 73.1、RoboVQA 62.4、EmbSpatial 73.1、CV-Bench 88.6）。来源：HF 模型卡 + WLA-1.0 项目页（live）。
- F-B902：UnifoLM-ER-Flow：光流动态区域→VQ-VAE 离散 mask token（交互中心世界建模，预测变化区域而非生成图像）；RVQ 三组件动作离散化（EEF 位姿/EE 关节/下身，共享时间步同步进 VLM）；UnifoLM-WLA-1.0 = ER-Flow 骨干 + MMDiT flow 动作专家（VLM→专家 stop-grad），6B、~2500h 数据、64 任务（54 桌面+10 全身）、双指夹爪+多五指灵巧手、跨实体先验迁移。来源：unigen-x.github.io/unifolm-wla.github.io（live 全文）。
- F-B903：WMA-0 模型卡明示世界模型双功能：仿真引擎（合成数据）+ 策略增强（预测未来交互优化决策）；WMA-0-Dual 为双臂变体；WMA-0 许可 CC BY-NC-SA 4.0，WLA-1.0/ER-1/ER-Flow Apache-2.0。来源：HF UnifoLM-WMA-0-Dual 卡（live）。
- F-B904：unitreerobotics org 公开数据集族数十个与 32 任务高度同族（G1_Dex1_Fold_Towel/Wipe_Table/Bag_Insert/Pour_Medicine/Organize_Tools/Stack_Block/Pack_PencilBox/Prepare_Fruit/Erase_Board、G1_Dex3_*、Z1_Dual_*、sim 集等，非 gated）；unibot-v1-challenge 数据集为 gated（匿名 API 401，需登录/同意条款）。来源：HF API（live）。
- F-B905：挑战赛页复确认 32 任务/32k episodes/169h/步骤分满分 100/预约制/实时上榜；排行榜页存在但公开静态页无数据行（动态加载需会话）；「榜首 <30%」维持用户侧情报/继承状态，公开渠道未证实。来源：unibot.unitree.com challenges/leaderboard（live，诚实登记）。
- F-B906：官方公告（凤凰网 2026-07-10）：五泛化场景=位置变化/干扰物存在/桌面背景差异/未见物品/人为干扰；任务集名 DAPTO 2；赛事直指"具身智能大模型泛化性不足"。来源：news.qq.com/rain/a/20260710A09S2Q00（live）。
- F-B907：社区生态活跃信号：mradermacher GGUF 量化（ER-1/ER-Flow/VLM-Base）、第三方微调（hjx1995/WLA-1.0-Base-FT、logtttlogt、RooibosT pi05 sim 微调、Fichtl00）已出现。来源：HF search API（live）。

**继承修正（诚实登记）**：①IP-B803 的蒸馏主教师由 WMA-0 潜在编码升级修订为「ER-Flow mask token 主教师 + WMA-0 可选第二教师」（F-B902：官方已开源、更轻、无图像生成争议；F-B903：WMA-0 策略增强用法获官方背书，但在线 rollout 评估仍保持离线）；②B601 的 OV-Obj 升级为「OV-Obj + ER-1」双通道并联（ER-1 为主、OV-Obj 降级为固定形状轻量备胎）；③B8 记录的「WMA-0 仅登记为图像合成期权」保守假设部分解除（F-B903），但 Q-B602 图像生成路径仍维持搁置。

**直觉与动机**：

1. **官方把"技能抽象"的答案写在架构里了**。ER-Flow 的 RVQ 动作离散化 + WLA-1.0 的 discrete/continuous 双目标说明宇树自己就在用"离散技能 token"做中间表示——自训 RVQ 复现这条通道是顺着官方路线走，兼容性最好。技能库不是新范式，是官方通道的数据侧利用。
2. **泛化短板的根源是"语义先验"不是"控制"**。位置/干扰物/背景/未见物品四类场景的共同失败根源是视觉-语义接地不稳；ER-1 在 RefSpatial/Where2Place/Pixmo-Point 的开源 SOTA 恰好是这一能力，且 4B int4 ~2.5GB 可常驻。把 ER-1 当"离线教师 + 低频副脑"，用时间换精度，不碰 40ms 预算。
3. **五场景不该用五个新模型，该用一张对策矩阵**。每场景挂一个既有机制（位姿头多假设/注意力掩码/自增强/属性检索/人手预判），共享 B802 几何状态与 B801 守卫机制——泛化是既有组件的组合应用而非新堆叠，工程增量最小。
4. **技能库让飞轮有了"可积累的形态"**。B703 飞轮至今只回写权重（IQL 微调）；技能库让每轮真机测试产出变成结构化资产（条目+失败统计），可解释、可审计、可增量合并——与 B303 版本隔离机制天然契合。
5. **三者耦合点**：技能检索用 ER-1 场景 embedding 作 E_pre；技能条件化按属性检索直接服务未见物品场景；ER-Flow mask 同时服务蒸馏教师与干扰物掩码；背景自增强与技能库共享前景分割管线；人手预判复用 B801 守卫后缀作执行出口。

**关键洞见**：
- A-B901（技能学习→技能 token 检索库）：官方 RVQ 通道 + 32k episodes 聚类 + 相位切换点检索（~1ms）+ 软先验条件化（置信门+post_check+回退）+ 技能级飞轮自演化。
- A-B902（开源生态→ER-1 副脑双通道）：离线教师（伪标签第四重门控、属性库构建、absent 分支目标推理）+ 低频在线（相位切换异步预取，与块执行重叠），零主路径成本。
- A-B903（开源生态→ER-Flow mask 三用途一模型）：动态区域 mask token 作蒸馏教师（stop-grad）+ 干扰物注意力掩码 + IP-B804 重排打分（交互焦点覆盖度），全部绕开图像生成争议。
- A-B904（泛化→五场景对策矩阵）：每场景一机制、全挂既有骨干；背景自增强只用官方帧；κ 保持 8 信号（人手并入 s_collision）。
- A-B905（合规与回退）：技能 token=策略输入特征（非权重变更）、ER-1/ER-Flow=Apache-2.0 辅助模块、全模块 B303 回退开关、检索低置信自动回退纯 VLA。

**本轮最大风险**：**ER-1 域差 × 技能检索误判的开环放大**。ER-1 训练域非 G1 桌面为主，点预测/属性推断在真机域外可能失准；而技能检索错误会被 T_a=8 开环块执行放大（块内无中途纠正，F-B801）。缓解：①T-B901 探针先行——ER-1 在 32 任务抽帧上的点命中率/检测 mAP 校准，不达标则 ER-1 仅用于离线伪标签门控不用于在线；②技能条件化一律软先验 + 置信门（τ_ret+迟滞）+ 块首步后置校验（post_check 失败整块降权回退）；③训练期 30% 技能条件 dropout 保回退路径强度；④e-B91 网格扫描（|S|×RVQ 深度×τ_ret），门禁=检索准确率 ≥90% 且条件化子集 ≥ 纯 VLA +2pt。

**子轮预告与灵感词预案**：延续 B8 预埋（接触动力学/柔顺、KV 复用/投机解码、事件相机/高频伺服）+ 新增：①多智能体协作/双臂冲突消解（若出现"协作/双臂/冲突"类词）；②课程学习/难度渐进（若出现"课程/渐进/难度"类词）；③模型合并/模块化 LoRA 组合（若出现"合并/模块/组合"类词，与技能库天然衔接）。

**结尾一句话**：本轮最值得押注的创新点是"**技能 token 检索库（A-B901）× ER-1 空间推理副脑（A-B902）**"——前者顺着官方 ER-Flow 的 RVQ 离散化通道把 32k episodes 变成可检索、可自演化的技能资产，在相位切换点以 ~1ms 检索换块级条件化；后者用官方新开源的具身空间理解 SOTA（Apache-2.0、int4 ~2.5GB 常驻）以"离线教师 + 异步副脑"零主路径成本补齐五泛化场景的语义先验短板——二者全部复用 B8 GeoChunk 基础设施，合规边界清楚（技能=输入特征、副脑=辅助模块），共同冲击"榜首 <30%"背后的泛化瓶颈。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · OpenSkill-VLA（技能 token 检索库 / 开源具身推理副脑 / 五泛化结构化对策 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 GeoChunk-VLA（UB-B8）线上推进，开启「OpenSkill-VLA」子线；整体覆盖上轮产物，继承全部骨架资产，并对蒸馏教师与感知先验两条路径做诚实修订（依据本轮实时核实 F-B901..F-B907）。主清单每点含动机、差异、可行性、资源、步骤与风险。

### 0.1 本轮新增核心点

**IP-B901 技能 token 检索库（Skill-Token Library & Retrieval；本轮主投注，升级 IP-B701/B703，接口原生）**
- 动机：F-B902 官方 ER-Flow 内置 RVQ 动作离散化（EEF 位姿/EE 关节/下身三组件）+ WLA-1.0 discrete+continuous 双训练目标；32k episodes 足以聚类技能原语；相位切换点检索 ~1ms，不进 5ms 执行步预算（复用 F-B801 分块节律）。
- 与现有方案差异：B701 Context-Memory=短期上下文 KV；本点=跨任务持久技能记忆 + RVQ token 前缀软条件化 + 飞轮自演化；不做硬路由/MoE 多权重（单权重红线）。
- 结构：五组拓扑 RVQ（left_arm7/right_arm7/pivot7/handL1/handR1，对齐 F-B803，夹爪并入 hand 组件）；1s 片段→token 序列→语义+相位聚类 |S|≈40–80；条目 s_i=(E_pre, P_i[L_s=8], post_i, fail_stat)；在线 query=(z_ctx, φ, d̂/n̂/Σ, lang)→top-1 余弦≥τ_ret（迟滞：切出需 τ_ret+δ）→FiLM/前缀 cross-attn 条件化；post_i=块首步位姿/夹爪判据，失败整块降权回退。
- 训练：L_ret=InfoNCE（正对=同技能片段、负对=跨技能）+ L_cond（技能条件下动作匹配）+ 30% 条件 dropout（保回退路径强度）。
- 所需资源：RVQ 训练 0.5 天 + 库构建 1.5 天 + 条件化 1 天 + e-B91 0.5 天。
- 落地步骤：①RVQ 自训 →②片段切割与聚类 →③条目组装与 τ_ret 校准 →④FiLM 入口接入 B702 动作头 →⑤飞轮入库链路 →⑥e-B91。
- 风险：粒度失衡（R-B902）、检索误判×开环放大（R-B901/R-B903）。

**IP-B902 ER-1 空间推理副脑（Spatial Reasoning Co-processor；本轮主投注，升级 IP-B601/B802）**
- 动机：F-B901 ER-1-4B 开源 SOTA（RefSpatial 61.7/Where2Place 82.0/Pixmo-Point 73.8/RoboSpatial 73.1），Apache-2.0；五泛化场景的语义先验短板（D-B904）。
- 双通道：①**离线教师**——32k episodes 抽帧批推理（每 15 帧 1 帧，~2M 帧，~170 GPU·h，A100 集群一晚）产出点热图/检测框/空间 QA 缓存 C_er：接触锚定伪标签第四重门控 + 未见物品属性库 A*(class)→(夹爪开度 g*_0, 接近方向锥 n*_cone) + B404 absent 分支的替代目标推理；②**低频在线**——相位切换点异步预取（与当前块执行重叠，~80–150ms，不占 40ms 调用预算），int4 量化常驻 ~2.5GB。
- 差异：OV-Obj 只给开放词汇匹配；ER-1 给点级接地+关系推理+属性。两者并联，ER-1 为主、OV-Obj 降级为固定形状推理轻量备胎（延迟敏感时只跑 OV-Obj）。
- 所需资源：批推理管线 0.5 天 + 属性库 0.5 天 + 异步缓存 0.5 天 + e-B92 0.5 天。
- 风险：域差（R-B901，T-B901 探针先行：不达标则仅离线用途）。

**IP-B903 五泛化结构化对策矩阵（Five-Scenario Generalization Matrix；本轮主投注）**

| 场景（F-B906） | 机制 | 挂接点 | 数据来源 | 评估臂 |
|---|---|---|---|---|
| 位置变化 | B802 相对位姿 + ER-1 指代解析目标多假设（K≤3 价值择优） | PoseHead+Task-Graph | 官方 | e-B90a |
| 干扰物存在 | ER-Flow 动态区域 mask 交互焦点 + 注意力掩码（非交互区降权） | FeatureExt/CrossAttn | 官方 | e-B90b |
| 桌面背景差异 | 官方帧自增强：前景分割（ER-1 检测+GrabCut）+背景置换（episode 互采，光照场保留） | 感知训练 | 官方 | e-B90c |
| 未见物品 | ER-1 属性库（尺寸/可抓轴）+ 技能库按属性检索 | PoseHead+SkillLib | 官方 | e-B90d |
| 人为干扰 | 人手检测预信号并入 s_collision 判据 + 守卫后缀 v_max×0.3 提前减速 + B405 恢复 | κ/守卫段 | 官方 | e-B90e |

- 全部机制无新增在线模型；κ 保持 8 信号（人手预判双帧确认后并入 s_collision：s_collision'=max(s_collision, s_human_pre×0.8)）。

**IP-B904 ER-Flow mask 双用途蒸馏（修订升级 IP-B803）**
- 主教师改为 ER-Flow 动态区域 mask token：L_mask = CE(g_mask(z_t), sg[m*(o_{t+1..t+8})])，λ_mask=0.1；WMA-0 潜在编码降级为可选第二教师（Q-B802 澄清后启用，仍仅离线）。
- mask 另两用途：干扰物注意力掩码（IP-B903b）+ IP-B804 重排打分加 mask 覆盖度项（交互焦点是否覆盖目标/夹爪）。

**IP-B905 技能级飞轮 v3（升级 IP-B805）**
- Q_score v2→v3：+generalization 维度（五场景分臂成功率加权 0.05，权重重归一：0.32/0.24/0.14/0.15/0.10/0.05）。
- rollout 回收后：高分组切片→增量聚类→新技能条目（KS 检验 p<0.05 才入库，保单调性）→fail_stat 回写 τ_ret；IQL 价值头五组解耦、TIES 合并/int4/回归门禁链路复用。

**IP-B906 社区资产杠杆与合规登记（新增，低成本）**
- GGUF/int4 量化链路（F-B907 社区已验证）服务固定形状推理与 ER-1 常驻；技能库按开源友好 schema 设计（回馈不直接计分但降低自维护成本）；许可登记：WLA-1.0/ER-1/ER-Flow Apache-2.0、WMA-0 CC BY-NC-SA 4.0（非商业参赛合规，F-B903）。

### 0.2 继承点状态（不推倒重来；含诚实修订）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B801 固定形状守卫分块 | 保留 | T_a=8/h 调度/守卫后缀不变；人手场景 h_cap 联动 s_human 预判（h←min(h,2)） |
| IP-B802 目标相对位姿接地 | 升级 | 伪标签三重门控→四重（+ER-1 点校验）；未见物品场景属性先验接入 d̂/n̂ 初始化 |
| IP-B803 潜在世界模型蒸馏 | **修订** | 主教师 WMA-0→ER-Flow mask token（F-B902）；WMA-0 降级可选第二教师（Q-B802 后启用） |
| IP-B804 相位切换点潜在重排 | 升级 | 打分信号 +mask 覆盖度项 |
| IP-B805 质量打分器/块级 IQL | 升级 | Q_score v3（+generalization）+技能级入库（IP-B905） |
| IP-B701 Context-Memory/Task-Graph | 保留 | 检索库与之正交；z_ctx 供 E_pre |
| IP-B702 UniBot-Native 动作头 | 保留 | 五组拓扑不变；+技能 FiLM 条件入口 |
| IP-B703 IQL 飞轮 | 升级 | 见 IP-B905 |
| IP-B601 OV-Obj ROI | **降级并联** | 轻量备胎；ER-1 为主（IP-B902） |
| IP-B501 R-MPC | 保留 | 对齐/插入微目标不变 |
| IP-B502 三层部署栈 | 扩链 | +ER-1 int4 常驻与异步预取通道；延迟分解更新（e-B92） |
| IP-B503 规格工厂 | 深化 | TaskSpec +skill_config（RVQ 深度、\|S\|、τ_ret）、gen_config（五场景增强参数） |
| IP-B303 多端口/B306/B307 | 保留/深化 | κ 8 信号不变；归因器+检索命中率/误判率、ER-1 域差指标、五场景分臂 |
| 其余 B101/B203/B204/B401/B404/B405/B406/B304 | 保留 | 全量继承 |

### 0.3 本轮修剪（明确不做）

- **在线大模型副脑主路径**：ER-1 不进 40ms 主路径（仅异步预取/离线）——推理成本与延迟 CV 风险（§6 可信度优先）。
- **硬路由技能专家（MoE 多权重）**：单权重红线；技能=输入特征软先验。
- **零样本新技能学习/在线技能发现**：32 任务固定，无需求；技能库仅从官方数据+飞轮自演化。
- **外部数据混入策略训练**：维持 B8 修剪；ER-1/ER-Flow 是辅助模块与监督源（边界澄清，非推翻），留 Q-B901/Q-B902。
- **WMA-0 在线 rollout 评估**：仍离线；图像生成路径维持搁置（Q-B602）。
- 大幅重训 WLA 主干、视频级世界模型生成、事件相机、在线适应、力觉传感器：维持既有修剪。

## 1. 赛事事实核查表（增量，检索日期 2026-12-03，本轮为全文实时抓取）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B901 | UnifoLM-ER-1-4B 开源（Apache-2.0）：Qwen3-VL-4B 底座、5M+ 样本（点预测/检测/多图推理/2D 轨迹/3D 检测/空间 QA），16 基准 7 项开源第一：RefSpatial-Bench 61.7、Where2Place 82.0、Pixmo-Point 73.8、RoboSpatial 73.1、RoboVQA 62.4、EmbSpatial 73.1、CV-Bench 88.6 | HF 模型卡 + WLA 项目页（live） | 新增 |
| F-B902 | UnifoLM-ER-Flow：光流动态区域→VQ-VAE 离散 mask token（交互中心世界建模，预测变化区域而非生成图像）；RVQ 三组件动作离散化（EEF 位姿/EE 关节/下身，共享时间步同步进 VLM）；UnifoLM-WLA-1.0=ER-Flow 骨干+MMDiT flow 动作专家（VLM→专家 stop-grad），6B、~2500h 数据、64 任务（54 桌面+10 全身）、双指夹爪+多五指手、跨实体 | unigen-x.github.io/unifolm-wla.github.io（live 全文） | 新增 |
| F-B903 | WMA-0 模型卡明示世界模型双功能：仿真引擎（合成数据）+ 策略增强（预测未来交互优化决策）；WMA-0-Dual 双臂变体；WMA-0 许可 CC BY-NC-SA 4.0，WLA-1.0/ER-1/ER-Flow Apache-2.0 | HF UnifoLM-WMA-0-Dual 卡（live） | 新增 |
| F-B904 | unitreerobotics org 公开数据集族数十个与 32 任务同族（G1_Dex1_Fold_Towel/Wipe_Table/Bag_Insert/Pour_Medicine/Organize_Tools/Stack_Block/Pack_PencilBox/Prepare_Fruit/Erase_Board、G1_Dex3_*、Z1_Dual_*、sim 集等，非 gated）；unibot-v1-challenge 为 gated（匿名 API 401，需登录/同意条款） | HF API（live） | 新增 |
| F-B905 | 挑战赛页复确认 32 任务/32k episodes/169h/步骤分满分 100/预约制/实时上榜；排行榜页存在但公开静态页无数据行（动态加载需会话，API 端点返回 SPA 回退页）——「榜首成功率 <30%」维持用户侧情报/继承状态，公开渠道未证实 | unibot.unitree.com challenges/leaderboard（live） | 新增（诚实登记） |
| F-B906 | 官方公告（凤凰网 2026-07-10）：五泛化场景=位置变化/干扰物存在/桌面背景差异/未见物品/人为干扰；任务集名 DAPTO 2；赛事直指"具身智能大模型泛化性不足" | news.qq.com/rain/a/20260710A09S2Q00（live） | 新增 |
| F-B907 | 社区生态活跃：mradermacher GGUF 量化（ER-1/ER-Flow/VLM-Base）、第三方微调（hjx1995/WLA-1.0-Base-FT、logtttlogt、RooibosT pi05 sim 微调、Fichtl00）已出现 | HF search API（live） | 新增 |
| 继承 | F-B801..F-B806、F-B601..F-B706 全量（红线条文仍在飞书手册，F-B705 维持继承状态；接口 README 复抓无变更） | — | 继承 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B901 | ER-Flow RVQ 通道官方内置（F-B902） | 自训 RVQ 顺官方路线，兼容 WLA-1.0 训练目标；技能 token 前缀与 continuous 动作头并存（FiLM 条件化） |
| D-B902 | ER-1 空间 SOTA + 4B int4 ~2.5GB（F-B901） | 副脑常驻可行；离线教师 + 相位切换异步预取，不占 40ms 调用预算 |
| D-B903 | mask token=变化区域预测非图像生成（F-B902） | 蒸馏/掩码/重排三用途全部绕开 Q-B602 图像生成争议 |
| D-B904 | 五场景官方明示（F-B906） | e-B90 分场景基准直接对齐官方评测维度；Q_score v3 泛化维度有官方依据 |
| D-B905 | 官方公开数据集同族（F-B904） | 辅助模块（ER-1 校准/伪标签门控）的补充监督源，待 Q-B902 澄清 |
| D-B906 | unibot-v1-challenge gated（F-B904） | 参赛账号获批后立即同意条款并缓存；离线优先实验以公开同族数据集预演管线 |
| D-B907 | 排行榜无公开数据行（F-B905） | 竞争情报缺失期：以"官方口径 + 首轮真机成绩自建基线"策略推进，不赌竞品方案 |

## 3. 形式化定义

### 3.1 符号（在 UB-B8 §3.1 基础上新增）

- **技能原语库**：S = {s_i}，|S|≈40–80；s_i = (E_pre∈ℝ^d, P_i∈ℤ^{L_s×C}, post_i, f_i)，E_pre=MLP_e([z_ctx; φ; d̂; n̂; Σ; lang_emb])，P_i 为 RVQ token 前缀（L_s=8），post_i 为块首步后置校验子，f_i 失败统计。
- **RVQ 离散化**（五组对齐 F-B803）：组件 c∈{armL7, armR7, pivot7, handL1, handR1}；窗口 1s（30 步）→ 每组件 RVQ 深度 3×1024；技能片段=切换点检测（速度/夹爪事件/π_phase 突变）切出的变长段，插值到统一 token 网格。
- **检索**：q = MLP_q([z_ctx; φ; d̂_filt; n̂_filt; lang_emb])；s* = argmax_i cos(q, E_pre_i)；条件化当且仅当 cos ≥ τ_ret（迟滞：切出需 τ_ret+δ）；否则回退纯 VLA。
- **条件化**：FiLM γ_i,β_i = MLP_f(emb(P_i))；或前缀 cross-attn（K/V 前置 L_s 个技能 token）；训练期 30% dropout 技能条件。
- **ER-Flow mask 蒸馏**：m* = MaskEnc(o_{t+1..t+8})（官方动态区域 mask token，stop-grad）；L_mask = CE(g_mask(z_t), m*)，λ_mask=0.1。
- **ER-1 副脑**：离线缓存 C_er={(帧→点热图 H, 检测框 B, 属性 A)}；在线仅相位切换点异步 query；属性库 A*(class)→(g*_0, n*_cone)。
- **背景自增强**：I' = I∘M_f + B_bg∘(1−M_f)，M_f=前景掩码（ER-1 检测+GrabCut），B_bg 从其他 episode 采样；光照场保留（只置换桌面纹理区，色温/亮度直方图匹配）。
- **人手预判**：h_t=HumanDet(wrist/high cam)；s_human_pre=1{h_t 非空 ∧ 轨迹锥相交}（双帧确认）；s_collision'=max(s_collision, s_human_pre×0.8)，κ 维度数不变（8 信号）。
- **Q_score v3**：0.32·success + 0.24·smoothness + 0.14·coverage + 0.15·(1−anomaly) + 0.10·pose_tracking + 0.05·generalization（五场景分臂加权）；分档/阶段加权继承 B703。
- 继承：动作块/守卫后缀/相对位姿 EKF/κ 八信号/双门禁 v2/块时间集成/UniBot-Native 五组/TIES 合并/TaskSpec 全量（UB-B8 §3.1）。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ,Ω} E_{D_quality}[1{success} + λ·Σ_k w_k·1{得分点 k 达成}] + β·E_{D_var}[1{success}] + γ·Σ_{g∈五场景} ρ_g·1{succ_g}
s.t. 单权重单策略（技能 token=输入特征；ER-1/ER-Flow=辅助模块，Apache-2.0）；T_a=8 固定、每次调用延迟 P99 ≤40ms；对齐/插入相位 h≤3；ER-1 不进主路径（仅离线/异步预取）；技能检索软先验 + 置信门 + post_check + 30% dropout；WMA-0 仅离线可选第二教师；IQL 离线；背景自增强仅用官方帧；人手预判双帧确认；LoRA-MoE / WMA 图像生成期权关闭；R-MPC / 轻量化 / 规格工厂继承约束；人手安全硬约束最高优先级。

训练分解（新增㉕㉖㉗；①..㉔继承 UB-B8）：
㉕ RVQ 编码器训练：L_rvq = Σ_c ‖a − Dec(RVQ_c(a))‖²（五组件独立，32k episodes，重建 RMSE 门禁 ≤关节量程 2%）；
㉖ 检索对比 + 条件化：L_ret = InfoNCE(q, E_pre 正对) + L_cond = ‖π(z, s*) − a‖²；
㉗ ER-Flow mask 蒸馏 L_mask（stop-grad，λ_mask=0.1）。

### 3.3 算法伪代码

**Algorithm 19: OpenSkill-VLA 在线推理核心（在 UB-B8 Algorithm 17 基础上扩展，新增部分以 ★ 标注）**

```
reset():
    ...（继承 B801：R_τ^v2, G_task, Q_phase, feat_cache, pose_ekf, hist_proprio）
    skill_index ← load(S, flat_index)            # ★ E_pre 向量索引（~1ms 查表）
    er_cache ← load(C_er)                        # ★ ER-1 离线缓存
    ret_state ← {last_s: None}                   # ★ 检索迟滞状态

each get_action(obs):
    t0 ← tick()
    # --- 感知（继承 B801 固定形状）---
    D_t ← SGBM(stereoL, stereoR); feat_t ← FeatureExt([headL, headR])
    tokens ← TopK(feat_t, k=256)
    ...（OV-Obj 轻量匹配、Context-Memory、Contact-Token 全继承 B801）
    # --- 相对位姿接地（继承 B802，★属性先验接入）---
    for τ in G_task.needs(phase_idx):
        d̂,n̂,Σ ← PoseHead(tokens, wrist_ROI(τ), proprio, lang)
        if unseen(τ): g0,n̂ ← attr_prior(er_cache, τ)   # ★ 未见物品先验
        pose_ekf.update(d̂, Σ); if gate_fail(): h ← min(h, 2)
    u_pose ← ‖σ̂‖/σ̄; κ_t ← σ(−w^T [s_cov,...,κ_add,u_pose])   # 8 信号不变
    # --- 技能检索（★ 仅相位切换点/首调）---
    if phase_transition(π_phase) or first_call:
        q ← MLP_q([z_ctx; φ; d̂_filt; n̂_filt; lang_emb])
        s*, conf ← NN(skill_index, q)                  # ~1ms
        if conf ≥ τ_ret(hys(ret_state)) and post_check_ok(s*, obs):
            ret_state ← {s*}                           # 软先验条件化
        else: ret_state ← {None}                       # 回退纯 VLA
    # --- ER-1 异步预取（★ 不阻塞主路径）---
    if phase_transition and er_worker.idle:
        er_worker.submit_async(obs.head, τ)            # 结果下一调用可用
    # --- 人手预判（★ 并入 s_collision，无新 κ 维度）---
    s_col' ← max(s_col, s_human_pre×0.8)               # κ 重新组合
    # --- VLA 块生成（继承 B801 五组 × T_a=8）---
    z_vla ← Concat([tokens.CLS, z_ctx[φ], z_c, z_p, lang_emb, proprio])
    C ← VLA_chunk_head(z_vla, T_a=8, FiLM(π_phase),
                       ★ FiLM_skill(ret_state.s*))     # 技能条件化（软先验）
    if transition_detected ∧ option_on(IP-B804):
        C ← rerank(C, K=3, depth=4, p*, ★ +mask_cover)  # mask 覆盖度加分项
    # --- 守卫后缀与安全投影（继承 B801）---
    h ← min(h_sched(φ), h_cap(κ_t, u_pose))
    if s_human_pre: h ← min(h, 2)                      # ★ 人手接近收缩盲窗
    C[h:] ← OTG_brake(EKF.forward(·), κ_t, barrier)
    C ← clip_safety(C, obs)                            # 逐步投影；违规步截断保持
    # --- post_check 与延迟门禁 ---
    if ret_state.s* and not post_check(s*, obs): C ← 降权回退纯 VLA 路径
    if tick()−t0 > 40ms: log_degrade()                 # 下一调用收紧 k=192 / fp8
    return {left_arm: C[:,0:7], right_arm: C[:,7:14], pivot: C[:,14:21],
            left_gripper: C[:,21], right_gripper: C[:,22]}    # (T_a=8, ·)
```

**Algorithm 20: 技能库构建与 ER-1 离线管线（一次性，新增）**

```
# 1. RVQ 自训（~0.5 GPU·天）
D_chunk ← Chunkify(D_official_32k, window=1s)          # 五组件
RVQ_c ← TrainRVQ(D_chunk[c], depth=3, K=1024) for c in 5组件   # RMSE 门禁 ≤量程 2%
# 2. 技能片段切割与聚类
for ep in D_chunk: segments ← CutBy(切换点: 速度/夹爪事件/π_phase 突变)
tok_seqs ← [Encode(RVQ, seg) for seg in segments]
S ← Cluster(tok_seqs, k∈[40,80], feat=⊕ER-1 文本 emb + 相位标注)
# 3. ER-1 批推理（~170 GPU·h，A100 集群一晚）
C_er ← {}; for frame in Sample(D_official, every=15):
    C_er[frame] ← ER1_int4(点热图, 检测框, 属性QA)
# 4. 条目组装与门控校准
for s_i in S: s_i.E_pre ← MLP_e(z_ctx_i); s_i.post_i ← 校准(块首步判据)
    s_i.fail_stat ← 统计;  τ_ret ← 最大阈值 s.t. 检索准确率 ≥ 90%
```

**Algorithm 21: 飞轮 v3（升级 UB-B8 Algorithm 18，新增步骤以 ★ 标注）**

```
每轮官方测试后:
    D_new ← rollout_回收 + B307_归因（★+检索命中率/误判率、ER-1 域差、五场景分臂）
    D_quality ← Q_score_v3 加权分档（★+0.05·generalization）
    D_chunk ← Chunkify(...); D_pose ← ContactAnchoredLabels(...★+ER-1 第四重门控)
    φ,ψ ← Train(L_IQL_chunked + α·L_CQL + λ_dyn·L_mask(★ER-Flow sg)
              + λ_tc·L_chunk_consist + L_pose + ★λ_ret·L_ret + ★λ_cond·L_cond, ...)
    W* ← TIES_merge(...); int4(...)
    ★ S ← SkillFlywheel(D_quality): 高分组切片→增量聚类→KS 检验 p<0.05 入库
      fail_stat 回写 τ_ret
    sim_succ ← Evaluate_Sim(int4(W*), 32×5×3);  wm_succ ← Evaluate_WMA(...)
    ★ gen_succ ← Evaluate_Gen(int4(W*), e-B90 五场景扰动协议)
    td_p95 ← ...; ρ ← Corr(sim, wm)   # 10 历史版本滚动校准
    if sim_succ ≥ base−0.5pt ∧ td_p95 ≤ τ_td ∧ ★gen_succ ≥ base_gen−1pt
       ∧ (ρ ≥ 0.8 → wm_succ ≥ wm_base−0.5pt):
        部署; B303 登记（★+技能检索命中率、条件化占比、回退率、五场景分臂）
    else: 回滚; B303 登记原因
```

### 3.4 复杂度

| 项目 | UB-B8 | UB-B9 (OpenSkill-VLA) | 说明 |
|---|---|---|---|
| 每次调用延迟 | ≤40ms（感知8+位姿5+VLA25+解码2） | **不变**（检索 ~1ms 仅切换点；ER-1 异步不占预算） | D-B902 |
| 相位切换点 | 重排 ~3–5ms | **+检索 ~1ms + FiLM ~0.2ms** | 合计 <10ms 仍宽裕 |
| 显存 | 主模型 int4 | **+ER-1 int4 ~2.5GB 常驻** | 单卡 24GB 可容 |
| 训练新增 | 块级 IQL+蒸馏 2.5–3.5h/轮 | **+L_ret/L_cond/L_mask ~+0.5h/轮** | RVQ/库构建一次性 0.5–2 天 |
| ER-1 批推理 | — | **~170 GPU·h 一次性** | A100 集群一晚 |
| κ 信号 | 8 | **8（人手并入 s_collision）** | 避免校准爆炸 |
| 评估 | sim+WMA 双源 | **+五场景分臂 e-B90** | GPU 集群 +0.5h/轮 |
| 工程新增 | +5–6 天 | **+5–6 天**（RVQ/库 2、ER-1 管线 1.5、五场景 1.5、飞轮 0.5；并行 5 天） | 复用 B8 全部 |
| 合规 | 单权重 | **单权重**（技能=输入特征；副脑=辅助模块 Apache-2.0） | 红线零接触 |

### 3.5 正确性论证（简版命题）

- **P-B901（技能检索不劣化）**：若条件化仅当 conf≥τ_ret（迟滞）且 post_check 门控 + 回退路径保留 + 训练期 30% dropout，则技能条件化在任意任务子集成功率 ≥ 纯 VLA −0.5pt，条件化子集 ≥ +2pt。∎（e-B91）
- **P-B902（ER-1 零主路径成本）**：全部使用点在离线或异步预取窗口 ⇒ 主路径延迟分布不变。∎（e-B92 计时）
- **P-B903（mask 蒸馏不劣化）**：L_mask 为 stop-grad 辅助正则 ⇒ BC/IQL 主损失非增（经验验证 e-B82'）。
- **P-B904（技能库单调性）**：新增条目须 KS 检验 p<0.05 优于现有条目 ⇒ 库更新不劣化。∎（e-B91'）
- **P-B905（背景增强不伤害）**：仅置换桌面纹理区、光照场保留 ⇒ 非背景场景回归 ≤0.5pt。∎（e-B90c）
- **P-B906（人手预判不过度保守）**：双帧确认 + 轨迹锥约束 ⇒ 无扰动场景时长增幅 ≤5%。∎（e-B90e）
- 继承 P-B801..P-B807 全量（R-B801 盲窗-精度工作点仍为最高优先级之一）。

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B901（本轮最大）** | **ER-1 域差 × 技能检索误判的开环放大：ER-1 训练域非 G1 桌面为主，真机域外点预测/属性失准；技能检索错误被 T_a=8 开环块执行放大且块内无法纠正（F-B801）** | ①T-B901 探针先行：ER-1 在 32 任务抽帧点命中率/mAP 校准，不达标仅用于离线门控；②检索软先验+置信门+迟滞；③块首步 post_check，失败整块降权回退；④e-B91 网格扫描，门禁=检索准确率 ≥90% 且条件化子集 +2pt |
| R-B902 | 技能粒度失衡（过碎→检索抖动，过粗→无条件化收益） | 技能数扫描 20/40/80/160；检索迟滞（单向粘滞） |
| R-B903 | RVQ 重建误差污染技能前缀 | 重建 RMSE 门禁 ≤关节量程 2%；前缀仅 8 token 低维条件，影响有界 |
| R-B904 | 背景置换伪影（光照/阴影不一致）→ 感知捷径 | 光照场保留 + 直方图匹配 + 增强强度扫描（e-B90c） |
| R-B905 | 人手检测误报 → 过度保守拖慢任务 | 双帧确认 + 轨迹锥约束 + P-B906 时长门禁 |
| R-B906 | gated 数据集访问延迟（F-B904） | 账号获批即同意条款；离线实验先以公开同族数据集预演管线 |
| R-B907 | 继承风险维持 | R-B801..R-B807 全量维持 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| **e-B90** | **五泛化分场景基准**（对齐 F-B906 官方口径构造离线扰动协议）：a)位置抖动（目标±10cm 重采样）b)干扰物插入（随机 1–3 物体）c)背景置换（官方帧互采）d)未见物品（32 任务物品留出法）e)人手图块注入（官方帧人手区域贴回） | 每场景 ≥50 episodes×3 种子；作为泛化主指标与 Q_score v3 依据 |
| e-B91 | 技能库消融：\|S\|∈{20,40,80,160}×RVQ 深度{2,3,4}×τ_ret 扫描×软/硬条件化×dropout 率 | 检索准确率 ≥90%；条件化子集 +2pt、全任务 ≥ 基线−0.5pt；切换点延迟 +1ms 内 |
| e-B92 | ER-1 副脑消融：T-B901 探针（点命中率/mAP 校准）→伪标签四重 vs 三重门控→属性先验 on/off→未见物品臂 | 探针不达标→仅离线用途；未见物品 +5pt 门禁；主路径延迟分布不变 |
| e-B82' | mask 蒸馏消融：λ_mask∈{0,0.05,0.1,0.2}，ER-Flow 教师vs 无教师 | 主损失非增；TD-P95 ≤ τ_td；回归 ≥ 基线−0.5pt |
| e-B90c/e-B90e | 背景增强 on/off；人手预判 on/off（含误报率扫描） | 背景场景 +4pt 且其余回归 ≤0.5pt；无扰动时长增幅 ≤5% |
| e-B74'' | Q_score v3 复验（+generalization） | 高分组 TD ≤ 低分组 ×0.5 维持 |
| 继承 | e-B80..e-B85（B8 全部）、e-B70 系、e-B60 系、e-B50 系 | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 新增工程（B901–B906） | 5–6 天（并行 5 天） |
| RVQ+技能库+条件化（IP-B901） | 3 天（含 e-B91） |
| ER-1 管线+属性库+缓存（IP-B902） | 1.5 天（+170 GPU·h 一次性批推理） |
| 五场景对策+e-B90（IP-B903） | 1.5 天 |
| mask 蒸馏改造+飞轮 v3（IP-B904/905） | 1 天 |
| 飞轮每轮 | 单卡 3–4h（+技能库增量 ~10min） |
| 评估每轮 | GPU 集群 ~3.5h（sim 2h + WMA 1h + 五场景 0.5h） |
| 继承 | 沿用 UB-B8 预算 |
| 总周期 | 离线 6–8 周（+0.5 周：ER-1 校准与技能库；Q-B901/Q-B902 若受限则副脑降级为纯离线门控，顺延 0.25 周） |

## 6. 官方测试节奏（更新）

①–⑤沿 B8（安全保底→三大头→感知栈→GeoChunk 完整栈）；⑥起部署 **OpenSkill-VLA 完整栈**：GeoChunk（T_a=8 分块+守卫后缀）+ 技能检索条件化 + ER-1 异步预取 + 五场景对策 + 飞轮 v3；每次测试间隙执行 Algorithm 21；B303 登记表新增：技能检索命中率/条件化占比/回退率、ER-1 域差指标、五场景分臂成功率、人手预判触发率。

## 7. 待官方澄清（继承 + 新增）

- **Q-B901（新增）**：开源模型（ER-1/ER-Flow，Apache-2.0）用作辅助感知/伪标签/条件化模块是否需申报或受限（预计与 OV-Obj 同类允许；技能 token 条件化改变策略输入分布，谨慎申报）。
- **Q-B902（新增）**：官方公开数据集族（G1_Dex1_* 等同族数据，F-B904）能否用于辅助模块训练与校准（不影响策略主干数据纪律前提下）。
- **Q-B905（继承更新）**：Q-B802 风险下降（F-B903 官方明示策略增强用法），维持澄清请求；Q-B801（动态 T_a）不变。
- 继承：Q-B801/Q-B802/Q-B701 及 Q-B601/Q-B602/Q-B603/Q-B611/Q-B702/Q-B401..Q-B405 全量。

## 8. 来源清单（本轮增量 + 继承，检索日期 2026-12-03）

1. unigen-x.github.io/unifolm-wla.github.io（WLA-1.0 项目页全文：ER-1/ER-Flow/WLA-1.0 架构谱系、RVQ/mask token、6B/2500h/64 任务）→ F-B901/F-B902
2. huggingface.co/unitreerobotics/UnifoLM-ER-1、UnifoLM-ER-Flow、UnifoLM-WMA-0-Dual 模型卡（live）→ F-B901/F-B902/F-B903
3. huggingface.co/api/datasets|models?author=unitreerobotics（org 全量清单）+ unibot-v1-challenge gated 探测（匿名 401）→ F-B904
4. news.qq.com/rain/a/20260710A09S2Q00（凤凰网官方公告转载 2026-07-10：五泛化场景/DAPTO 2）→ F-B906
5. unibot.unitree.com challenges.html / leaderboard.html（live：32 任务/32k/169h；排行榜动态加载无公开数据行）→ F-B905
6. HF search API（GGUF 量化、社区微调清单）→ F-B907
7. github.com/unitreerobotics/unibot_submission README §1–§6 全文复抓（接口未变更，F-B801..F-B805 维持）→ 继承
8. 继承：UB-B6/B7/B8 来源 1–9（HF 数据集、模型卡、info.json 等）

## 9. 下轮预告与押注

- 优先深化：T-B901 ER-1 域差探针（决定 IP-B902 在线范围）、e-B91 技能库网格（决定 IP-B901 转正）、e-B90 五场景基准（一切泛化改动的主指标）、e-B82' mask 蒸馏扫描。
- 修剪维持：上轮全部 + 在线大模型副脑主路径、硬路由技能专家、零样本新技能、外部数据混入策略训练。
- 子轮预案（不硬猜词）：多智能体/双臂冲突消解（若出现"协作/双臂/冲突"类词）；课程学习/难度渐进（若出现"课程/渐进/难度"类词）；模型合并/模块化 LoRA 组合（若出现"合并/模块/组合"类词，与技能库衔接）。

**本轮最值得押注（一句话）**：技能 token 检索库（IP-B901）× ER-1 空间推理副脑（IP-B902）——前者顺官方 ER-Flow 的 RVQ 离散化通道把 32k episodes 变成可检索、可自演化的技能资产（相位切换点 ~1ms 检索换块级条件化），后者用官方新开源的具身空间理解 SOTA（Apache-2.0、int4 ~2.5GB 常驻）以"离线教师 + 异步副脑"零主路径成本补齐五泛化场景的语义先验短板；全部复用 B8 GeoChunk 基础设施，单权重合规，直击"榜首 <30%"背后的泛化瓶颈。
<!-- ARTIFACT:END -->
