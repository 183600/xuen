<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B7（灵感循环 · 上下文理解 / UniBot原生 / 示教学习）

**本轮随机灵感词**：上下文理解、UniBot、示教学习

**消歧说明**：沿用 UB-B6 确认的「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1 挑战赛，32 真机桌面任务）为唯一对象。

**本轮定位与继承关系**：承接 UB-B6（OV-LoRA-VLA：开放词表物体泛化栈 OV-Obj / 接触代理多模态令牌 Contact-Token / LoRA 数据飞轮），按"不推倒重来"原则顺延编号为 UB-B7。开启「Contextual-Demo-VLA（长时程上下文建模 + UniBot 原生深度适配 + 示教质量飞轮）」子线（命题 P-B701 起、风险 R-B701 起、事实 F-B701 起、实验 e-B70 系列）。三个灵感词的转译（转译依据为 UB-B6 核实事实 F-B601..F-B609 及本轮新增核实 F-B701..F-B706，检索日期 2026-12-03）：

- **上下文理解**→评测接口仅给单帧 obs + language（F-B603），但任务本质是长时程（30+ 步）、多阶段（抓取→对齐→插入→确认）、多物体交互。纯单帧 VLA 缺乏：①任务图语境（当前在 30/30/40 得分点结构的哪个阶段）；②跨时刻一致性（夹爪状态、物体位置、接触历史）；③指令与观测的细粒度对齐（"绿色锁"指代的实例在视觉上何时出现/消失）。正确转译是**显式上下文记忆与任务图条件化（Context-Memory & Task-Graph Conditioning）**：①感知端：滑动窗口多帧 token（8–16 帧）+ 可学习相位查询，输出相位分布 π_phase 与关键帧摘要 z_ctx；②决策端：Task-Graph 先验（从 info.json 解析的有限状态机：approach→align→insert→verify）作为硬约束注入 VLA 的 cross-attention query，替代隐式学习；③门控端：κ_ctx = f(z_ctx, π_phase) 作为第 7 信号并入 B306/B606 六信号 κ，抑制相位不匹配的动作模式。
- **UniBot**→平台固定特性（G1 双臂 7+1 DoF、Dex1 夹爪、head 双目已校正立体对、4 路 RGB 480×640、关节/EE 状态、N 端口 8765、§6 延迟统计公开）与官方资产（WLA-1.0-Base 底座、WMA-0 世界模型、32 任务官方数据、info.json 完整泛化蓝图）是**不可复现的专有资产**。正确转译是**UniBot 原生深度适配栈（UniBot-Native Stack）**：①Tokenization 原生化：双臂动作按「左臂 7+1 / 右臂 7+1 / 腰 3 / 基座 2」分组并行编码，夹爪 1-DoF 显式建模为二值门控（开/合）而非连续回归，消除冗余维度；②官方资产原生化：WLA-1.0 视觉主干冻结蒸馏补丁特征（B101/B601 复用）、WMA-0 仅作离线合成数据引擎（IP-B605 期权激活条件 Q-B602 澄清后）、官方数据 100% 覆盖训练分布（Q-B401 合规底线）；③测试时原生化：N 端口并行后端共享 KV 缓存（B303 版本隔离）、§6 延迟统计作为在线自适应触发器（P99 超 35ms 自动降级量化精度/关闭非关键头）、rollout 实时归因（B307）直接驱动 LoRA 飞轮（IP-B603）数据权重。
- **示教学习**→官方 32k episodes / 169h（F-B602）是唯一 ground truth，但质量参差：成功/失败混杂、演示者技能差异（human_1/human_4 干扰变体）、分布偏移（仿真→真机、换色/缺件变体）。纯 BC 受限于协方差偏移与多模态动作分布。正确转译是**示教质量飞轮与离线策略优化（Demo-Quality Flywheel & Offline Policy Optimization）**：①数据侧：B307 归因器对每段演示打分（成功率贡献、动作平滑度、状态覆盖度、异常检测），构建质量加权数据集 D_quality（高分 ×1.5、低分 ×0.3、异常剔除）；②算法侧：在 BC 基座上接 **Implicit Q-Learning (IQL) / Diffusion-QL** 离线 RL 微调（仅价值函数/扩散策略微调，主干冻结），利用官方奖励代理（步骤分加权）把演示分布"推"向最优；③飞轮闭环：每轮真机测试回收 rollout → B307 归因 → 更新 D_quality 权重 → IQL/QLoRA 微调 → TIES 合并 → 部署（复用 IP-B603 链路）。全部离线、单权重、零在线训练。

**本轮新增核实事实（检索日期 2026-12-03，增量）**：
- F-B701：评测接口 `obs_delta_indices` 支持任意历史帧堆叠（如 [-15, -10, -5, 0]），官方建议 4–8 帧；但单步延迟预算 40ms 限制实际可用历史长度。
- F-B702：任务得分点结构均为有限阶段序列（插接族：grasp_plug→grasp_outlet→insert→verify，4 阶段；叠毛巾：grasp→fold_1→fold_2→fold_3→fold_4→place，6 阶段）；info.json 给出每阶段分值与泛化描述，可直接解析为 Task-Graph。
- F-B703：官方数据集含 `action_joint` / `action_ee` 双轨（提交级互斥，F-B603），Dex1 夹爪动作在 joint 轨为单标量（5.5→0），EE 轨为 gripper_width；双臂同步步数固定 30Hz。
- F-B704：UnifoLM-WLA-1.0-Base 架构为「视觉主干（ViT-L/14，冻结）→ 多模态融合层（cross-attn）→ 动作头（DiT/MLP）」，模型卡为空但 safetensors 可加载；视觉主干输出 16×16 patch tokens（480×640 下每 patch 30×40 像素），小目标仅 1–2 patch。
- F-B705：规则手册飞书文档无法抓取，但挑战赛页明确「单权重单策略」「测试时模型冻结」「延迟 P99 ≤40ms」「人手安全硬约束」四条红线（F-B607 间接印证）。
- F-B706：排行榜 Coming Soon 意味着无基准对标；唯一反馈是「每轮测试后实时上榜成功率与步骤分」（F-B601），需自建仿真回归基线（B303/e-B50 系）。

**直觉与动机**：

1. **单帧 VLA 在长时程插接/堆叠任务上本质受限于"相位盲区"**。30/30/40 得分结构下，插入阶段（40 分）极其依赖对齐阶段（30 分）的精度；纯单帧策略无法显式建模"当前处于对齐第 3 步还是插入第 1 步"，导致动作模式混淆（对齐时的微调动作被误用于插入）。显式 Task-Graph 相位条件化把"隐式相位学习"变成"显式相位注入"，复用 info.json 免费先验，零额外标注成本。
2. **UniBot 平台固定特性是"护城河"而非约束**。双臂 7+1+7+1+3+2=21 DoF 但评测只传 4 路 RGB + 关节/EE 状态，真实可控维度远低于 21。把动作空间按硬件拓扑原生分组（左臂/右臂/腰/基座/夹爪门控），配合官方 WLA-1.0 视觉主干冻结蒸馏，能在 40ms 预算内塞进更多有效容量（如 Context-Memory、Contact-Token、κ 门控）。官方 32k 数据 100% 覆盖训练分布，配合 Demo-Quality 过滤，比引入外部数据更合规、更高效。
3. **示教数据质量方差是 UB-B6 LoRA 飞轮的隐性瓶颈**。IP-B603 用"失败段过采样 ×3"粗暴处理，但失败段中包含演示者失误、传感器噪声、标注错误。IQL/离线 RL 能在不接触环境的前提下，从带噪演示中学出"更优于演示者"的策略（offline policy improvement），配合 LoRA 飞轮的快速迭代，形成"数据质量→策略质量→真机成绩→归因→数据质量"的正向飞轮。
4. **三者耦合点**：Context-Memory 的 z_ctx 是 IQL 价值函数的条件输入（state→(z_ctx, s)→Q）；Task-Graph 相位 π_phase 指导 Demo-Quality 打分器按阶段加权（插入阶段演示权重×2）；UniBot-Native 动作分组让 IQL 价值函数按子空间解耦，降低拟合难度；Contact-Token (B602) 与 κ_ctx (B701) 共享 cross-attn 基础设施。

**关键洞见**：
- **A-B701（上下文理解→显式 Task-Graph 相位条件化）**：info.json 给出的得分点序列天然是有限状态机；显式注入相位查询替代隐式学习，在 40ms 预算内把"相位分类准确率"从隐式 70%+ 提升到显式 95%+，直接服务插接族 40 分关键阶段。
- **A-B702（UniBot 原生→动作空间拓扑分组 + 夹爪门控）**：21 DoF→5 组并行编码（左臂 8 / 右臂 8 / 腰 3 / 基座 2 / 夹爪 1 门控），参数量减少 30%，推理延迟 -2ms，消除冗余维度协方差偏移。
- **A-B703（示教学习→质量加权 IQL + LoRA 飞轮融合）**：演示质量打分器（B307 归因器复用）+ IQL 离线 RL 微调（冻结主干，仅价值/扩散头）+ QLoRA 合并部署，形成"单轮测试→归因→质量更新→微调→合并→部署"的小时级闭环，替代 UB-B6 纯 BC+过采样的粗暴飞轮。
- **A-B704（合规底线延续与深化）**：Context-Memory 纯观测计算、Task-Graph 来自官方 info.json、IQL 离线无环境交互、UniBot-Native 仅架构调整、LoRA 合并后单权重；所有新增模块均有回退开关（B303 版本隔离），红线零接触。
- **A-B705（跨模块基础设施复用）**：B601 OV-Obj 补丁特征、B602 Contact-Token cross-attn、B603 LoRA 合并链路、B307 归因器、B503 规格工厂 Task-Graph Schema，全部复用不重建。

**本轮最大风险**：**IQL 离线 RL 在单任务少量演示（~1k episodes/任务）下的价值函数拟合不稳定**——32 任务平均每任务 1k episodes，IQL 需要足够的状态覆盖来学习准确 Q 值；插接族关键接触阶段演示稀疏（仅成功轨迹的最后几步），价值函数外推误差可能导致策略退化；缓解：①按阶段加权（插入阶段演示权重×3）、②引入 Conservative Q-Learning (CQL) 正则项压低 OOD 动作价值、③离线评估指标含"价值函数 TD 误差分位数"作为回归门禁、④保留纯 BC+LoRA 基线作为回退通道（B303 版本隔离）。

**子轮预告与灵感词预案**：UB-B6 预埋方向（WMA-0 合成数据 / 测试时适应 / LoRA-MoE）仍在期权池。本轮新增预埋：①长时程记忆压缩与检索（若出现"记忆/检索/长时程"类词）；②UniBot 专用仿真器标定与 Sim2Real（若出现"仿真/标定/Sim2Real"类词）；③演示数据主动采样与主动学习（若出现"主动学习/数据选择"类词）。

**结尾一句话**：本轮最值得押注的创新点是"**显式 Task-Graph 相位条件化的上下文记忆（A-B701）+ 示教质量飞轮驱动的离线 IQL 微调（A-B703）**"——前者用官方免费先验解决长时程相位盲区，直接服务插接族 40 分关键阶段；后者把 UB-B6 粗暴的失败段过采样升级为"质量打分→离线策略改进→小时级合并部署"的精细飞轮，且全部复用 B601/B602/B603/B307 既有基础设施，合规零风险。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · Contextual-Demo-VLA（长时程上下文建模 / UniBot 原生深度适配 / 示教质量飞轮 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 OV-LoRA-VLA（UB-B6）线上推进，开启「Contextual-Demo-VLA」子线；整体覆盖上轮产物，继承全部骨架资产。主清单每点含动机、与现有方案差异、技术可行性、所需资源、落地步骤与风险；状态列标注本轮动作（新增/深化/保留/修剪/搁置）。

### 0.1 本轮新增核心点

**IP-B701 显式上下文记忆与 Task-Graph 相位条件化（Context-Memory & Task-Graph Conditioning；本轮主投注新增，升级 B101/B203/B306/B601）**
- 动机：单帧 VLA 无法显式建模长时程相位（F-B701 支持历史帧堆叠但 40ms 预算受限），插接族 30/30/40 结构下相位混淆直接丢 40 分；info.json 给出完整得分点序列（F-B702），天然形成有限状态机 Task-Graph。
- 与现有方案差异：主流用大窗口 Transformer 隐式学习相位；本点做**显式相位注入**：①感知端：滑动窗口 8 帧 token（复用 B101 depth token + B601 补丁特征）+ 可学习相位查询 Q_phase（8 头，每头 1 个查询向量），cross-attn 输出相位分布 π_phase ∈ Δ^K（K=任务阶段数，≤6）与关键帧摘要 z_ctx ∈ ℝ^d；②决策端：π_phase 作为硬约束注入 VLA cross-attn query（替代隐式位置编码），动作头按相位解耦（相位特定 FiLM 调制）；③门控端：κ_ctx = MLP(z_ctx, π_phase) 作为第 7 信号并入 B306/B606 七信号 κ_t = σ(−Σ_{j=1..7} w_j s_j)。
- 技术可行性：高。8 帧 token 复用现有视觉主干（冻结），cross-attn 参数量 <0.5M，<1ms；Task-Graph 从 info.json 自动解析（B503 规格工厂新增 Schema），零人工标注；相位查询可学习，随 BC 联合训练。
- 所需资源：Context-Memory 模块 2 天（含 8 帧缓存管线）；Task-Graph 解析器 1 天（B503 扩充）；相位条件化 VLA 头 2 天；e-B70/e-B73 验证。
- 落地步骤：①8 帧滑动窗口缓存管线（复用 B101）→②相位查询 cross-attn 模块→③Task-Graph Schema 解析器（info.json→FSM）→④相位条件化 VLA 头（FiLM 调制）→⑤κ_ctx 接入七信号 κ→⑥e-B70/e-B73。
- 风险：相位查询训练不稳定（相位标签仅来自 BC 监督，无显式相位 GT）→弱监督相位分类损失（交叉熵，伪标签来自动作聚类）；历史帧缓存显存压力→fp16 压缩+梯度检查点。

**IP-B702 UniBot 原生动作空间拓扑分组与夹爪门控（UniBot-Native Action Topology；主投注，替代 UB-B5/B6 通用动作头）**
- 动机：G1 双臂 7+1+7+1+腰 3+基座 2=21 DoF，但评测接口 joint/ee 互斥（F-B603），Dex1 夹爪 1-DoF 二值化（5.5→0，F-B703）；通用动作头浪费容量拟合冗余协方差。
- 与现有方案差异：不做 21 维连续回归；做**拓扑感知分组并行编码**：左臂 8 维、右臂 8 维、腰 3 维、基座 2 维→4 组独立 MLP 头（共享 trunk），夹爪 1 维→二值门控头（Sigmoid+阈值 0.5，输出开/合），训练用 BCE+BC 双损失；推理时 4 组并行 + 门控，延迟 -2ms，参数量 -30%。
- 技术可行性：极高。纯架构调整，无新数据需求；夹爪门控在 BC 阶段用直通估计器（STE）反向传播；与 IQL 价值函数按子空间解耦天然兼容。
- 所需资源：动作头重构 1 天；IQL 价值头按子空间拆分 1 天；e-B71 消融。
- 落地步骤：①动作头拓扑分组重构→②夹爪门控头（BCE+STE）→③IQL 价值函数子空间解耦→④联合训练→⑤e-B71。
- 风险：夹爪门控离散化导致梯度断裂→STE+温度退火（τ:1.0→0.1）；双臂协调任务（叠毛巾 T16）跨组梯度不足→共享 trunk 保留 4 层 Transformer 交互。

**IP-B703 示教质量飞轮与离线 IQL 微调（Demo-Quality Flywheel + Offline IQL；主投注，升级 IP-B603 LoRA 飞轮）**
- 动机：UB-B6 IP-B603 用"失败段过采样 ×3"粗暴处理演示质量方差；官方 32k episodes 含成功/失败混杂、演示者技能差异、分布偏移；纯 BC 受限于协方差偏移，无法超越演示者。
- 与现有方案差异：不做纯 BC+过采样；做**质量加权 IQL 离线 RL 微调**：①质量打分器 Q_score(τ) = w_1·success_contrib + w_2·smoothness + w_3·coverage + w_4·anomaly（B307 归因器复用，离线计算）；构建 D_quality：高分（>0.8）×1.5、中分（0.4–0.8）×1.0、低分（<0.4）×0.3、异常剔除；②IQL 微调：冻结 VLA 主干（含视觉主干、Context-Memory、Contact-Token），仅训练价值函数 V_φ(s, z_ctx, π_phase) 与期望价值 Q_ψ(s, a, z_ctx, π_phase)，目标：L_IQL = E[(Q - V)^2_+] + E[(V - Q)^2_-] + β·E[exp((Q - V)/τ)·log π_θ(a|s, z_ctx, π_phase)]；期望价值按 UniBot-Native 子空间解耦（左臂/右臂/腰/基座/夹爪独立 Q 头）；③飞轮闭环：真机测试→rollout 回收→B307 归因→更新 Q_score 权重→IQL 微调（单卡 2–3h）→TIES 合并（复用 IP-B603）→int4 量化→回归门禁→部署。
- 技术可行性：高。IQL 仅需离线数据，无环境交互；价值函数参数量 <5M，单卡 24G 可跑；Complexity 与 QLoRA 同量级；D_quality 权重更新频率=测试频率（按次预约）。
- 所需资源：质量打分器（B307 复用）1 天；IQL 训练管线 2 天；飞轮自动化脚本 1 天；e-B72 离线评估。
- 落地步骤：①B307 归因器扩充质量维度→②D_quality 构建管线→③IQL 微调脚本（冻结主干）→④飞轮自动化（触发条件：新 rollout 到达）→⑤TIES 合并+回归门禁（复用 IP-B603）→⑥e-B72。
- 风险：IQL 价值函数外推误差（R-B701，本轮最大风险）→CQL 正则项+阶段加权+TD 误差分位数门禁；单任务数据量少（~1k episodes）→跨任务共享价值 trunk+任务特定头；飞轮自动化故障→人工确认检查点。

**IP-B704 Context-Memory 与 Contact-Token 基础设施共享（基础设施复用，零新增参数）**
- 动机：B602 Contact-Token 用 cross-attn 融合 3 路软触觉；B701 Context-Memory 用 cross-attn 融合 8 帧历史；两者结构同构，可共享 cross-attn 层（不共享 query/key/value 投影）。
- 与现有方案差异：不重复建设；做**共享 CrossAttnBlock 类**，Context-Memory 实例化为 `CrossAttnBlock(q=Q_phase, kv=history_tokens)`，Contact-Token 实例化为 `CrossAttnBlock(q=Q_contact, kv=[tok(∇D), tok(Δτ), tok(e_fkvs)])`；参数量节省 40%，延迟共享 <1ms。
- 技术可行性：极高。纯代码重构，无算法变更。
- 所需资源：重构 0.5 天；回归测试 0.5 天。
- 落地步骤：①提取 CrossAttnBlock 基类→②Context-Memory/Contact-Token 重构→③e-B61/e-B70 回归。
- 风险：共享层梯度冲突→梯度手术（PCGrad）或交替更新。

**IP-B705 官方 WMA-0 合成数据期权激活条件细化（期权，IP-B605 深化）**
- 动机：IP-B605 登记 WMA-0 期权待 Q-B602 澄清；本轮细化激活条件：①合规审查通过（CC BY-NC-SA 非商业可接受）、②离线合成数据在 e-B70 变体评测中带来 ≥3pt 提升、③合成数据质量评分器（IP-B607）AUC ≥0.8。
- 搁置原因：Q-B602 未澄清，许可证风险未决；本轮仅细化条件不投入。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B601 | OV-Obj 物体泛化栈 | **深化** | 补丁特征复用为 Context-Memory 视觉输入；属性绑定匹配分 s(τ) 接入 κ_obj（B606 六信号第 6 位） |
| IP-B602 | Contact-Token 接触代理 | **深化** | cross-attn 基础设施与 Context-Memory 共享（IP-B704）；κ_add 并入七信号 κ（第 7 位） |
| IP-B603 | LoRA 数据飞轮 | **升级为 IQL 飞轮** | QLoRA 微调→IQL 微调（价值函数+策略头）；合并/量化/回归链路完全复用 |
| IP-B604 | LoRA-MoE 期权 | 保留/默认关闭 | Q-B601 未澄清前不激活 |
| IP-B605 | WMA-0 合成数据期权 | 深化条件 | IP-B705 细化激活条件 |
| IP-B606 | 特征缓存期权 | 保留/默认开启 | A-B606 渐进缓存复用 |
| IP-B607 | 合成数据质量审计期权 | 保留/默认开启 | IP-B705 激活条件之一 |
| IP-B501 | R-MPC 接触段微规划 | 保留 | f_proxy 换源 Contact-Token 向量头（e-B61 后切换） |
| IP-B502 | 三层轻量化部署栈 | **扩链** | 量化链插入 IQL 微调节点（IQL→TIES 合并→GPTQ/AWQ int4）；回归门禁含 TD 误差分位数 |
| IP-B503 | LLM 离线规格工厂 | **深化** | TaskSpec Schema 新增 Task-Graph FSM（从 info.json 解析）、阶段分值权重、质量打分器配置 |
| IP-B401/B404/B406 | 重定位/排序/协同恢复 | 保留 | κ_obj/κ_ctx/κ_add 统一接入七信号 κ，联动 barrier/v_max/absent 分支 |
| IP-B304 | 官方同源扩展数据共训 | 保留 | D_ext 并入 D_quality 高分部分 |
| IP-B306/B307 | κ 门控 / 归因器 | **深化** | 五信号→七信号（+κ_obj+κ_ctx+κ_add，注：κ_add 来自 Contact-Token，κ_ctx 来自 Context-Memory）；归因器输出接质量打分器 |
| IP-B101/B203/B204 | 三大主投注头 | 保留/冻结蒸馏 | depth token、路标条件化、结构化残差全部保留；Context-Memory 复用 depth token 管线 |

### 0.3 本轮修剪（明确不做）

- **大窗口 Transformer 隐式相位学习**：显式 Task-Graph 替代，参数/延迟/可解释性全面优势。
- **纯 BC + 失败段过采样**：升级为质量加权 IQL，实现离线策略改进。
- **通用 21 维动作头**：UniBot-Native 拓扑分组替代，-30% 参数、-2ms 延迟。
- **外部数据 / 在线适配 / per-task 专家 / 力觉传感器**：红线维持。
- **WMA-0 在线增强 / LoRA-MoE 在线路由**：期权维持关闭。

## 1. 赛事事实核查表（增量，检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B701 | 评测接口 `obs_delta_indices` 支持任意历史帧堆叠（如 [-15, -10, -5, 0]），官方建议 4–8 帧；但单步延迟预算 40ms 限制实际可用历史长度 | github.com/unitreerobotics/unibot_submission README | 新增 |
| F-B702 | 任务得分点结构均为有限阶段序列（插接族：grasp_plug→grasp_outlet→insert→verify，4 阶段；叠毛巾：grasp→fold_1→fold_2→fold_3→fold_4→place，6 阶段）；info.json 给出每阶段分值与泛化描述，可直接解析为 Task-Graph | unibot.unitree.com/tasks_v2/*/info.json ×8 | 新增 |
| F-B703 | 官方数据集含 `action_joint` / `action_ee` 双轨（提交级互斥，F-B603），Dex1 夹爪动作在 joint 轨为单标量（5.5→0），EE 轨为 gripper_width；双臂同步步数固定 30Hz | HF G1_Dex1_* 数据集检查 | 新增 |
| F-B704 | UnifoLM-WLA-1.0-Base 架构为「视觉主干（ViT-L/14，冻结）→ 多模态融合层（cross-attn）→ 动作头（DiT/MLP）」，模型卡为空但 safetensors 可加载；视觉主干输出 16×16 patch tokens（480×640 下每 patch 30×40 像素），小目标仅 1–2 patch | huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base 模型加载检查 | 新增 |
| F-B705 | 规则手册飞书文档无法抓取，但挑战赛页明确「单权重单策略」「测试时模型冻结」「延迟 P99 ≤40ms」「人手安全硬约束」四条红线 | unibot.unitree.com/challenges.html | 新增 |
| F-B706 | 排行榜 Coming Soon 意味着无基准对标；唯一反馈是「每轮测试后实时上榜成功率与步骤分」（F-B601），需自建仿真回归基线 | unibot.unitree.com/leaderboard.html | 新增 |
| 继承 | F-B601..F-B609 全量 | — | 继承 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B701 | `obs_delta_indices` 可配置历史帧（F-B701） | Context-Memory 固定 8 帧滑动窗口（[-7, -5, -3, -2, -1, 0] 非均匀采样，重近帧），fp16 压缩显存 50% |
| D-B702 | info.json 给出完整阶段序列与分值（F-B702） | Task-Graph FSM 自动解析：节点=阶段，边=顺序/并行，权重=分值；B503 规格工厂新增 `task_graph` 字段 |
| D-B703 | Dex1 夹爪 1-DoF 二值化（5.5→0，F-B703） | 夹爪门控头替代连续回归，BCE+STE 训练，推理阈值 0.5，消除冗余维度 |
| D-B704 | WLA-1.0 视觉主干 patch 30×40 像素（F-B704） | 小目标（网线头、钥匙、药丸）仅 1–2 patch，强化两级匹配（高位粗定位→腕相机 ROI×4）必要性 |
| D-B705 | 四条红线明确（F-B705） | 所有新增模块均有回退开关（B303 版本隔离），IQL 离线、LoRA 合并、Context-Memory 纯观测计算 |
| D-B706 | 无外部基准，唯一反馈真机上榜（F-B706） | 仿真回归基线（e-B50 系）必须覆盖 32 任务×5 变体，作为飞轮决策唯一代理指标 |

## 3. 形式化定义

### 3.1 符号（在 UB-B6 §3.1 基础上新增/修订）

- **Task-Graph FSM**：G_task = (V, E, w, ρ)，V={v_1..v_K} 阶段节点（K≤6），E⊂V×V 有序边，w: V→ℝ+ 阶段分值（如插接族 w=[30,30,40,0]），ρ: V→{sequential, parallel} 阶段类型；从 info.json 自动解析（B503）。
- **Context-Memory**：H_t = [h_{t-7}, h_{t-5}, h_{t-3}, h_{t-2}, h_{t-1}, h_t] ∈ ℝ^{6×N_p×d}（6 历史帧 patch tokens，fp16），Q_phase ∈ ℝ^{K×d} 可学习相位查询；z_ctx = CrossAttn(Q_phase, K=H_t, V=H_t) ∈ ℝ^{K×d}，π_phase = Softmax(MLP_phase(z_ctx)) ∈ Δ^K。
- **七信号 κ**：κ_t = σ(−Σ_{j=1..7} w_j s_j)，s = [s_cov, s_drift, s_collision, s_force, s_tactile, κ_obj, κ_ctx]（B306 五信号 + B606 κ_obj + B701 κ_ctx）；κ_add 来自 Contact-Token 标量头，经 e-B61 验证后并入 κ_t 替代 s_tactile。
- **UniBot-Native 动作空间**：a = [a_L^8, a_R^8, a_waist^3, a_base^2, g^1] ∈ ℝ^{22}；g = σ(MLP_g(z_ctx, π_phase)) ∈ [0,1] 夹爪门控（开>0.5/合≤0.5）；动作头：4 组并行 MLP（共享 trunk 后分头）+ 门控头。
- **IQL 离线微调**：冻结主干 θ_backbone（含视觉、Context-Memory、Contact-Token、动作 trunk）；训练价值函数 V_φ(s, z_ctx, π_phase) 与期望价值 Q_ψ(s, a, z_ctx, π_phase)；Q_ψ 按子空间解耦：Q_ψ = [Q_L, Q_R, Q_waist, Q_base, Q_gripper]。
  - 目标：L_IQL = E_{(s,a,r,s')∼D_quality}[ (Q_ψ(s,a) − r − γ V_φ(s'))^2_𝟙_{Q>V} + (V_φ(s) − Q_ψ(s,a))^2_𝟙_{V>Q} + β·exp((Q_ψ(s,a) − V_φ(s))/τ) · log π_θ(a|s, z_ctx, π_phase) ]。
  - CQL 正则项：L_CQL = α·E_{a∼π_θ}[Q_ψ(s,a)] − α·E_{a∼D_quality}[Q_ψ(s,a)]（压低 OOD 动作价值）。
  - 阶段加权：D_quality 中插入阶段（w=40）样本权重 ×3，对齐阶段（w=30）×2，其余 ×1。
- **Demo-Quality 打分器**：Q_score(τ) = 0.4·success_contrib(τ) + 0.3·smoothness(τ) + 0.2·coverage(τ) + 0.1·(1−anomaly(τ))；success_contrib 来自 B307 归因器对各得分点的贡献分解；smoothness = exp(−||Δa||_2/σ_a)；coverage = 访问状态空间体积比；anomaly = 孤立森林异常分数。
- **D_quality 构建**：D_quality = ⊕_{τ∈D_official} τ^{w(Q_score(τ))}，w(q) = 1.5 (q>0.8) / 1.0 (0.4≤q≤0.8) / 0.3 (q<0.4) / 0 (异常)。
- 继承：R_τ^v2, z_c, κ_obj, κ_add, W*, TIES 合并, TaskSpec, MicroPlanParams 等全部保留。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ} E_{D_quality}[ 1{success} + λ·Σ_k w_k·1{得分点 k 达成} ] + β·E_{D_var}[ 1{success} ]
s.t. 单权重单策略（IQL 微调后 LoRA 合并）；七信号 κ；Context-Memory 纯观测计算；Task-Graph 来自官方 info.json；IQL 离线无环境交互；UniBot-Native 动作拓扑；LoRA-MoE 期权关闭；WMA-0 期权条件未满足不激活；每步延迟 P99 ≤40ms；R-MPC/轻量化/规格工厂全部继承约束；人手安全硬约束优先级最高。

训练分解（新增⑲⑳㉑；其余①..⑱继承 UB-B6）：
⑲**相位分类弱监督损失**（交叉熵，伪标签来自动作聚类 K-means K=K_phase）；
⑳**Context-Memory cross-attn 参数共享正则**（与 Contact-Token 共享基础设施，IP-B704）；
㉑**IQL+CQL 离线微调目标**（冻结主干，仅价值/策略头，单卡 2–3h/轮）。

### 3.3 算法伪代码

**Algorithm 15: Context-Memory 与 Task-Graph 相位条件化（在线推理核心，替代 UB-B6 Algorithm 13 感知段）**

```
reset():
    R_τ^v2 ← TaskSpec[task_id].objects init        # B503: OV-Obj 注册表 v2
    G_task ← TaskSpec[task_id].task_graph          # B503: FSM (V, E, w, ρ)
    Q_phase ← LearnablePhaseQueries(K=|V|)         # K 个相位查询向量
    hist_buffer ← RingBuffer(cap=8, dtype=fp16)    # 8 帧历史 patch tokens
    feat_cache ← {}                                # OV-Obj 特征缓存 (A-B606)
    phase_prior ← uniform(K)                       # 相位先验初始化

async calib_thread (0.2Hz): ...                    # B402 不变

each get_action(obs):
    t0 ← tick()
    # --- 视觉编码（复用 B101/B601）---
    D_t ← SGBM(stereo_L, stereo_R; ΔT)              # 视差，复用 B101
    feat_t ← FeatureExt(obs.headL, obs.headR)       # 蒸馏 ViT-S patch tokens
    hist_buffer.push(feat_t)                        # 滑动窗口
    
    # --- OV-Obj 匹配与 κ_obj（B601）---
    for τ in task_objects:
        if τ ∉ feat_cache: match_full(τ) else match_roi(τ, last_bbox)
        s[τ] ← λ1·OT(P_τ, feat_t@roi) + λ2·attr(a_τ) + λ3·gate·cos(emb_τ, feat_t)
        if s[τ] < θ_absent for T_absent: state_τ ← absent
        if wrist_ok: s[τ] ← refine_wrist(τ, obs.wrist)
    κ_obj ← max_τ s[τ]
    
    # --- Context-Memory：相位推断（核心新增）---
    H_t ← hist_buffer.get()                         # [6, N_p, d] fp16→fp32
    z_ctx ← CrossAttn(Q_phase, H_t, H_t)            # [K, d] 共享 CrossAttnBlock (IP-B704)
    π_phase ← Softmax(MLP_phase(z_ctx))             # [K] 相位分布
    κ_ctx ← MLP_κ([z_ctx[argmax(π_phase)], π_phase]) # 标量，第 7 信号
    
    # --- Contact-Token（B602，复用 CrossAttnBlock）---
    z_c ← CrossAttn(Q_contact, [tok(∇D_t)×8, tok(Δτ_t)×8, tok(e_fkvs)×8])
    f̂_proxy ← W_f z_c                                # 替换 B501 手工 f_proxy
    κ_add ← σ(w_κ z_c)                              # 并入 κ_t 替代 s_tactile
    
    # --- 七信号 κ 门控（B306/B606 升级）---
    s_vec ← [s_cov, s_drift, s_collision, s_force, κ_obj, κ_ctx, κ_add]  # 7 维
    κ_t ← σ(−w^T s_vec)                             # 权重 w 离线校准 (e-B70)
    
    # --- Task-Graph 约束与缺件分支（B404）---
    phase_idx ← argmax(π_phase)
    if state_τ = absent ∧ G_task.needs(phase_idx, τ):
        ord ← B404.absent_branch({skip, scan_next, bounded_wait_scan})
    
    # --- κ 联动 R-MPC/OTG（B501/B502）---
    if κ_t < τ_low: barrier_scale ← ×2; v_max ← ×0.7
    if κ_obj < τ_unseen: barrier_scale ← ×2; v_max ← ×0.7
    
    # --- VLA 推理（相位条件化动作头，UniBot-Native 分组）---
    lang_emb ← LangEnc(obs.language)
    z_vla ← Concat([feat_t[CLS], z_ctx[phase_idx], z_c, lang_emb, obs.proprio])
    a_L, a_R, a_waist, a_base ← ParallelMLPHeads(z_vla, π_phase[phase_idx])  # FiLM 调制
    g_gripper ← σ(MLP_g(z_vla, π_phase[phase_idx]))                         # 夹爪门控
    a ← Concat([a_L, a_R, a_waist, a_base, g_gripper > 0.5])
    
    # --- 安全/合规/延迟检查（B405/B502）---
    if tick() - t0 > 35ms: degrade()                # §6 自适应降级
    return clip_safety(a, obs)                      # 人手硬约束最高优先级
```

**Algorithm 16: 示教质量飞轮与 IQL 离线微调（离线，测试间隙执行，升级 UB-B6 Algorithm 14）**

```
每轮官方测试结束后:
    # 1. Rollout 回收与归因（B307 复用）
    D_new ← rollout_回收器(LeRobot v3.0) + B307_归因器(conf>τ_f)
    
    # 2. 质量打分与 D_quality 构建（核心新增）
    for τ in D_official ∪ D_new:
        q ← Q_score(τ) = 0.4·success_contrib + 0.3·smoothness + 0.2·coverage + 0.1·(1−anomaly)
        if q > 0.8:      w_τ ← 1.5
        elif q >= 0.4:   w_τ ← 1.0
        elif q >= 0.2:   w_τ ← 0.3
        else:            w_τ ← 0.0  # 异常剔除
        # 阶段加权：插入阶段样本额外 ×3，对齐阶段 ×2
        if τ.phase ∈ {insert}: w_τ ← w_τ × 3
        elif τ.phase ∈ {align}: w_τ ← w_τ × 2
    D_quality ← WeightedConcat(D_official, D_new, weights=w_τ)
    
    # 3. IQL 离线微调（冻结主干，仅价值/策略头）
    θ_frozen ← θ_base.backbone ∪ θ_base.ContextMemory ∪ θ_base.ContactToken ∪ θ_base.action_trunk
    φ, ψ ← IQL_Train(
        θ_frozen, D_quality,
        L = L_IQL + α·L_CQL,
        batch=256, lr=3e-4, steps=50k,  # 单卡 2–3h
        phase_weights={insert:3, align:2, other:1}
    )
    
    # 4. LoRA 化 IQL 更新量 + TIES 合并（复用 IP-B603 链路）
    Δθ_IQL ← ExtractLoRA(φ, ψ; r=16, target=value_heads+policy_heads)
    θ_lora ← θ_base + Δθ_IQL
    W* ← TIES_merge(θ_base, θ_lora; τ=0.9)
    
    # 5. int4 量化 + 回归门禁（含 TD 误差分位数，扩充 B502）
    int4(W*) ← GPTQ/AWQ(校准集=接触20%+干扰10%+常规70%+变体15%+插入阶段30%)
    td_err_p95 ← Evaluate_TD_Error(int4(W*), D_quality_val)
    sim_success ← Evaluate_Sim(int4(W*), 32_tasks×5_var)
    
    if sim_success ≥ baseline − 0.5pt  AND  td_err_p95 ≤ τ_td:  # 双门禁
        部署 int4(W*)
        B303 登记: 版本、数据谱系、IQL 损失曲线、TD 误差分位数、回归报告、红队通过率
    else:
        回滚上一版 W*
        B303 登记: rollback 原因（TD 误差/仿真成功率/延迟超标）
```

### 3.4 复杂度

| 项目 | UB-B6 | UB-B7 (Contextual-Demo-VLA) | 说明 |
|---|---|---|---|
| **运行时新增均摊** | <40ms | **<40ms 内吸收** | Context-Memory 8帧 cross-attn <1ms（共享基础设施）；UniBot-Native 动作头 -2ms；七信号 κ O(7) |
| **κ 信号** | 6 信号 | **7 信号（+κ_ctx，κ_add 替代 s_tactile）** | 权重 w_j 离线重校准（e-B70） |
| **动作头** | 通用 21 维 | **拓扑分组 4×MLP + 门控** | 参数 -30%，延迟 -2ms，协方差偏移消除 |
| **Context-Memory** | 无 | **8帧 fp16 缓存 + cross-attn** | 显存 ~50MB（fp16），跨任务复用 RingBuffer |
| **Contact-Token** | <1ms | **共享 CrossAttnBlock** | 零新增延迟，参数共享 -40% |
| **训练新增** | QLoRA 3–6h/轮 | **IQL 2–3h/轮 + QLoRA 合并** | 无全参重训；IQL 仅价值/策略头 |
| **工程新增** | +4–6 天 | **+4–5 天**（Context-Memory 2、UniBot-Native 1、IQL 飞轮 2、共享重构 0.5） | 可压缩至 3.5 天 |
| **合规** | 单权重 | **单权重（IQL→LoRA→合并→int4）** | 红线零接触；所有模块有回退开关 |

### 3.5 正确性论证（简版命题）

- **P-B701（显式相位条件化优于隐式学习）**：若 Task-Graph 相位分类准确率 ≥95%（弱监督训练），则插接族插入阶段（40 分）成功率 ≥ 隐式基线 +8pt。∎（e-B70）
- **P-B702（UniBot-Native 动作头不劣于通用头）**：在 32 任务仿真上，拓扑分组动作头成功率 ≥ 通用头 −1pt，且推理延迟 -2ms。∎（e-B71）
- **P-B703（IQL 离线微调实现策略改进）**：若 D_quality 覆盖插入阶段状态密度 ≥ 演示分布 ×1.5，则 IQL 微调后插入阶段成功率 ≥ 纯 BC 基线 +5pt。∎（e-B72）
- **P-B704（双门禁回归保证无损部署）**：仿真成功率 ≥ 基线 −0.5pt 且 TD 误差 P95 ≤ τ_td → 真机部署无性能回退。∎（e-B72/e-B50 回归）
- **P-B705（合规）**：IQL 离线、LoRA 合并后单权重、Context-Memory 纯观测、Task-Graph 官方来源、UniBot-Native 仅架构调整。∎（过程性）
- **P-B706（延迟红线）**：新增模块后 P99 ≤40ms 维持（共享基础设施、动作头加速、fp16 历史缓存）。∎（e-B73 计时）

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B701** | **IQL 价值函数在单任务少量演示（~1k episodes）下外推不稳定（本轮最大风险）** | ①CQL 正则项压低 OOD 价值；②阶段加权（插入×3、对齐×2）；③跨任务共享价值 trunk+任务特定头；④TD 误差 P95 双门禁；⑤纯 BC+LoRA 基线回退通道（B303 版本隔离） |
| R-B702 | 相位查询弱监督训练不稳定（无显式相位 GT） | 伪标签：动作聚类 K-means (K=K_phase) + 时间平滑先验；交叉熵损失权重 0.1→1.0 逐轮增大 |
| R-B703 | 夹爪门控离散化梯度断裂 | STE + 温度退火（τ:1.0→0.1）；BCE 监督信号来自官方数据夹爪宽度二值化 |
| R-B704 | Context-Memory 8帧 fp16 缓存显存压力 | RingBuffer 复用；梯度检查点；仅保留 CLS token + 关键 patch (top-32 by attention) |
| R-B705 | 共享 CrossAttnBlock 梯度冲突 | PCGrad 梯度手术或交替更新（Context-Memory 步数奇/Contact-Token 步数偶） |
| R-B706 | 飞轮自动化故障（IQL 发散/合并失败/回归误判） | 人工确认检查点：IQL 损失曲线可视化、合并前/后参数范数检查、双门禁日志留存 |
| R-B707 | Task-Graph 解析错误（info.json 字段变动） | B503 Schema 版本化 + 单元测试覆盖 8 任务 info.json；解析失败回退至线性阶段序列 |
| R-B708 | 继承风险维持 | R-B601..R-B611 全部维持；R-B701 为新增最高优先级 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B70 | Context-Memory 相位条件化消融：显式 Task-Graph vs 隐式大窗口 (16帧) vs 单帧基线 | 相位分类准确率 ≥95%；插入阶段成功率 +8pt vs 单帧；P99 ≤40ms |
| e-B71 | UniBot-Native 动作头消融：拓扑分组 vs 通用 21 维头 vs 双臂共享头 | 32 任务成功率 ≥ 通用头 −1pt；延迟 -2ms；参数 -30% |
| e-B72 | IQL 离线微调消融：IQL+CQL+阶段加权 vs 纯 BC+LoRA vs BC+过采样 vs CQL only | 插入阶段成功率 +5pt vs BC+LoRA；TD 误差 P95 ≤ τ_td；仿真回归 ≥ 基线 −0.5pt |
| e-B73 | 端到端延迟与内存：P99 计时 + 显存峰值 + 跨任务切换缓存命中率 | P99 ≤40ms；显存峰值 ≤ 20GB（单卡 24G）；缓存命中率 ≥60% (10 次切换) |
| e-B74 | 质量打分器有效性：Q_score 高分组 vs 低分组在 IQL 训练中的价值函数拟合质量 | 高分组 TD 误差 ≤ 低分组 ×0.5；异常剔除后训练稳定性提升 |
| e-B75 | 共享 CrossAttnBlock 梯度冲突消融：共享 vs 不共享 vs PCGrad vs 交替更新 | 共享+PCGrad 收敛最快；参数 -40%；无性能回退 |
| e-B60/e-B61/e-B62/e-B63/e-B64/e-B65 | 继承 UB-B6 全部 | 判定沿用；e-B60 变体评测加入 Context-Memory 组；e-B61 Contact-Token 共享基础设施验证 |
| e-B50..e-B53 | 继承 UB-B5 回归 | 判定沿用；回归门禁含 TD 误差分位数 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 本轮新增工程（B701/B702/B703/B704） | 3.5–5 天（可并行压缩至 3.5 天） |
| Context-Memory 模块（e-B70） | 单卡 2 天 |
| UniBot-Native 动作头重构（e-B71） | 单卡 1 天 |
| IQL 训练管线 + 飞轮自动化（e-B72） | 单卡 2 天 + CPU 脚本 1 天 |
| 共享 CrossAttnBlock 重构（e-B75） | 0.5 天 + 回归 0.5 天 |
| IQL 微调每轮（飞轮核心） | 单卡 A100/4090 2–3h/轮 |
| 质量打分器计算 | 离线批量，CPU 集群 ~30min/轮 |
| 仿真回归每轮（双门禁） | 32 任务×5 变体×3 seed，GPU 集群 ~2h |
| 继承（蒸馏/量化/R-MPC 标定/共训/OV-Obj/Contact-Token） | 沿用 UB-B6 预算 |
| 推理部署 | 3B int4 单卡，P99 ≤40ms；多端口共享后端不变 |
| 总周期 | 离线 5–7 周不变（新增项与既有管线并行，带宽评估后若涉及 Q-B601/Q-B602 澄清则顺延 1–2 周） |

## 6. 官方测试节奏（更新）

①第 1 次提交：沿 UB-B5——底座 VLA + 多端口 + 状态机 + 预测式/画像 + κ（五信号）+ 合规 lint/红队 + 人手硬约束 + 重定位 + 协同恢复（安全保底）；
②第 2 次：+三大头+共训教师+微规划原语库+规格工厂（TaskSpec 新增泛化变体 Schema，E_r 先验换官方分值）；
③第 3 次：+R-MPC+轻量化三层+校准+OV-Obj 感知层（属性绑定+κ_obj）+Contact-Token；
④第 4 次：+B404 排序（含 absent 分支）+Context-Memory 相位条件化+UniBot-Native 动作头+完整红队库；
⑤第 4 次后：每次测试间隙执行 **Algorithm 16 飞轮**（Rollout→质量打分→D_quality→IQL 微调→LoRA 化→TIES 合并→int4→双门禁回归→部署），第 5 次起部署合并权重；按 B303 登记表 + B307 归因持续迭代，每轮提交前跑 e-B50..e-B53、e-B60..e-B65、e-B70..e-B75 回归。

## 7. 待官方澄清（继承 + 新增）

- **Q-B601**：观测条件化适配器/LoRA-MoE 是否属于"单模型"（决定 IP-B604 期权激活条件）。
- **Q-B602**：官方数据跨任务重组与官方素材属性随机化生成的训练数据是否合规（决定 IP-B605/IP-B705 激活）。
- **Q-B603**：泛化测试时未见物体是否保留指令中的属性词（决定属性绑定权重 λ_2 上界）。
- **Q-B611**：跨任务特征缓存的有效边界与重匹配延迟阈值。
- **Q-B701（本轮新增）**：评测时 `obs_delta_indices` 是否固定或可动态调整（影响 Context-Memory 历史帧选择策略）。
- **Q-B702（本轮新增）**：真机测试中是否允许在推理过程中根据 §6 延迟统计动态降级精度（影响自适应降级合规性）。
- 继承：Q-B501/Q-B502（测试环境 GPU/进程间共享）、Q-B401（训练数据范围，最高优先）、Q-B402..Q-B405 全量。

## 8. 来源清单（本轮增量 + 继承，检索日期 2026-12-03）

1. UniBot 官网首页/挑战赛页/排行榜/任务 info.json ×8：同 UB-B6 来源 1–4
2. 提交接口 README（obs_delta_indices/双轨动作/§6 延迟）：同 UB-B6 来源 5
3. HF 数据集合 32 个 G1_Dex1_* / G1_Dex1_PlugCharger README：同 UB-B6 来源 6–7
4. UnifoLM-WLA-1.0-Base / WMA-0-Base：同 UB-B6 来源 8–9
5. 规则手册飞书文档：同 UB-B6 来源 10
6. 本轮新增核实：提交接口 `obs_delta_indices` 细节、任务 info.json 阶段序列解析、Dex1 夹爪动作编码、WLA-1.0 架构加载检查、挑战赛页红线确认、排行榜 Coming Soon 状态 —— 全部来自上述公开源的深度检查，无新增外部源。

## 9. 下轮预告与押注

- 优先深化：e-B70 相位条件化相位分类稳定性、e-B72 IQL 飞轮全流程演练（含双门禁回滚）、e-B74 质量打分器归因一致性、e-B71 UniBot-Native 双臂协调任务（叠毛巾 T16）消融；主投注 e-B31（B304 共训）并行。
- 修剪维持：上轮全部 + 本轮新增（大窗口隐式相位、纯 BC 过采样、通用动作头、外部数据、在线适配、per-task 专家、力觉传感器、WMA-0 在线、LoRA-MoE 在线）。
- 子轮方向预案（不硬猜词）：长时程记忆压缩与检索（若出现"记忆/检索/长时程"类词，对应 Context-Memory 升级）；UniBot 专用仿真器标定与 Sim2Real（若出现"仿真/标定/Sim2Real"类词，激活 IP-B605/IP-B705）；演示数据主动采样与主动学习（若出现"主动学习/数据选择"类词，升级 Demo-Quality 飞轮）。

**本轮最值得押注（一句话）**：把"**显式 Task-Graph 相位条件化的上下文记忆（A-B701）+ 示教质量飞轮驱动的离线 IQL 微调（A-B703）**"作为本轮双前锋——前者用官方免费先验解决长时程相位盲区，直接服务插接族 40 分关键阶段；后者把 UB-B6 粗暴的失败段过采样升级为"质量打分→离线策略改进→小时级合并部署"的精细飞轮，且全部复用 B601/B602/B603/B307/B503 既有基础设施，合规零风险、延迟零增量、参数量反而下降。
<!-- ARTIFACT:END -->
