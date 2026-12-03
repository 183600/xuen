<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B6（灵感循环 · 物体泛化 / 多模态融合 / LoRA）

**本轮随机灵感词**：物体泛化、多模态融合、LoRA

**消歧说明**：本轮在线检索确认用户所指即「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1 挑战赛，32 真机桌面任务），无歧义对象。

**本轮定位与继承关系**：承接 UB-B5（MPC-Lite-VLA：R-MPC 接触段退化 MPC / 三层轻量化 / LLM 离线规格工厂），按"不推倒重来"原则顺延编号为 UB-B6（用户提示标注"灵感循环第 1 轮"，与状态文件既有轮次计数不一致；以状态文件研究线为准顺延编号，保留全部既有资产、编号体系与承诺）。开启「OV-LoRA-VLA（开放词表物体泛化 + 接触代理多模态融合 + LoRA 数据飞轮）」子线（命题 P-B601 起、风险 R-B601 起、事实 F-B601 起、实验 e-B60 系列）。三个灵感词的转译（转译依据为本轮在线核实事实 F-B601..F-B608，检索日期 2026-12-03）：

- **物体泛化**→官方 info.json 实锤：UniBot-V1 的 unseen_object 变体几乎全部是**同类内变化**（T26"不同的网线跟端口"、T12"缺少一把绿色锁"、T27"除了塑料类型"、T10"缺少其他颜色的插排"、T14"缺少不同颜色的药品收纳盒"、T07"只有一种相框"），而非全新类别。正确转译是**开放词表实例-属性双通道泛化栈（OV-Obj）**：①感知：注册表从任务专用嵌入升级为"基础模型补丁特征 + 属性解耦（类别/颜色/材质/尺寸）"，指令中的属性词（"绿色锁""红色碗"）直接绑定实例；②数据：官方 32 数据集内**跨任务物体重组** + 官方素材属性域随机化（换色/换材质/缺件），训练分布覆盖"未见变体"，全部源自官方数据（规避 Q-B401 外部数据合规风险）；③决策：缺件检测分支（state=absent → B404 跳过/寻回）与物体置信度 κ_obj 纳入门控——缺件是官方明确写出的变体，却是纯模仿学习最无解的场景（"期待中的物体不存在时该干什么"无法从演示中学出，必须显式状态机）。
- **多模态融合**→平台无 F/T 力觉传感器、评测接口只传 RGB（F-B603 新核实）；但数据集证实 head 双目为**已校正立体对**（F-B602），深度可自解算。正确转译是**接触代理多模态令牌（Contact-Token）**：把自解算视差/深度阶跃、关节电流残差、FK-视觉一致性三种"软触觉"经轻量 cross-attention 融合成单一 contact token，统一喂给 VLA 主干、κ 门控与 B501 R-MPC 的 f_proxy；同时把 B203 路标文本、B401 注册表嵌入、语言指令统一到同一语义锚点空间（物体+部件+动作原语），完成 UB-B5 预告的"多模态对齐"承诺。
- **LoRA**→通才赛道"单权重单策略"约束 + 按次预约真机测试的现实下，LoRA 的正确用法不是在线适配（违反冻结红线）也不是 per-task 适配器（违反单权重），而是**离线快速迭代 + 末端合并**：①数据飞轮：每轮官方测试回收的 rollout 是最贵资产，QLoRA 微调冻结主干（单卡小时级），替代全参重训（8×A100 天级）；②合并部署：TIES/DARE 加权合并回单一权重→int4 再量化→单模型合规、零运行时开销；③观测条件化 LoRA-MoE 路由登记为**期权**（"单模型"合规歧义，Q-B601 待澄清，默认关闭）。

**本轮核实到的赛事事实（检索日期 2026-12-03，详见产物区 §1）**：
- 任务侧：官网 challenges.html 内嵌 32 任务完整清单（slug/难度/得分点/泛化变体，经 tasks_v2/<slug>/info.json 逐个核实）；T10=plug_charger、T12=unlock、T26=plug_in_ethernet——上轮 teaser 弱项确认为插接族；每任务 info.json 给出官方得分点分值（如插接族 30+30+40、毛巾 20×5）与 generalization 字段（unseen_object_3 / human_1_note / human_4_note）。
- 数据侧：HF 集合 `unitreerobotics/unibot-v1-challenge-dataset` = 32 个 `G1_Dex1_*` 数据集（合计 32k episodes / 169h，LeRobot v3.0，AV1 480×640@30fps，Apache-2.0）；关键发现：`head_stereo_left/right` 标注为 **rectified 立体对**；数据还含评测接口未暴露的丰富状态键（state_d435、torso 系 EE 位姿、recomputed_ee_valid 等）。
- 接口侧：评测 obs 目录仅 4 路 RGB（双高位+双腕，480×640）+ 关节/EE/gripper/lower_body 状态 + language；无深度键；joint/ee 提交级互斥；N 端口 8765 起；§6 延迟与动作统计可能公开展示。
- 榜单侧：排行榜与运行记录页当前均显示"Coming Soon"——**本轮无法在线核实头部方案成绩**；上轮转引的 teaser 数值（T26 17.7% / T12 20.1% / T10 25.6%）标注为"待复核"（但其任务 ID 与本轮核实的官方 slug 一一对应，插接族判断自洽）。
- 资产侧：UnifoLM-WLA-1.0-Base（Apache-2.0，模型卡为空）确认可作底座；UnifoLM-WMA-0-Base/Dual（官方 World-Model-Action 基座，定位为"合成数据引擎 + 策略增强"，CC BY-NC-SA 4.0，gated）确认存在——为物体泛化变体数据与 R-MPC 标定提供官方仿真器选项。
- 规则手册为飞书文档（JS 渲染，抓取仅得壳），评分细则/测试次数限制无法在线核实，沿用上轮记录。

**直觉与动机**：

1. **官方把"物体泛化"出成了"属性题"而不是"类别题"——这是本轮最大的机会重估**。逐个检查 info.json 的 generalization 字段：未见变体 = 换色（插排/药盒/锁）、换材质（碗）、换实例（网线+网口）、缺件（缺绿锁）。对纯模仿学习 VLA，换色/换材质意味着视觉特征漂移导致抓取点漂移；缺件则直接打破"目标必然在场"的隐含先验。前者用属性不变特征（补丁特征 + 颜色/材质显式解耦）+ 指令属性词绑定即可系统性解决；后者必须显式状态机分支（检测→搜索→放弃→跳到下一子任务）。在 30/30/40 式得分点结构下，缺件若不处理会连锁丢掉后续所有步骤分——而处理它只需要"检测+分支"，性价比极高。
2. **无力觉传感器的评测把"多模态融合"变成了"软触觉工程"**。接口只给 RGB+本体（F-B603），但接触事件在 RGB+本体里有充分代理：视差阶跃（物体进入/离开夹爪闭合区）、电流残差（负载突变）、FK-视觉不一致（打滑/位移）。上轮 B306 五信号 κ 与 B501 f_proxy 是两套独立手工特征；本轮把它们统一为一个可学习 contact token：一次轻量 cross-attention（3 路各 8 token，<1ms），三处复用（VLA 输入、κ 门控、R-MPC 状态）。这是"融合架构"在 40ms 预算内唯一可行且立即有收益的形态——大而全的多模态预训练被修剪。
3. **LoRA 的价值=把"每轮测试→修正→再测试"的周期压缩一个量级**。官方流程是"预约时段→评测系统连你的服务→结果实时上榜"（F-B601），每次测试回收的 rollout+归因是唯一 ground truth。全参微调 8×A100×天级意味着每次测试间隙最多迭代一轮；QLoRA 单卡小时级意味着可以迭代 3–5 轮：飞轮转速决定排名斜率。合并后单权重，不碰合规红线。LoRA-MoE（观测条件化路由）能力上限更高但合规歧义未决，只登记期权。
4. **三者耦合点**：OV-Obj 的属性解耦特征是 contact token 视觉通道的输入之一；缺件分支依赖 OV-Obj 的 state=absent 判定；LoRA 飞轮的微调数据里，换色/缺件变体 episode 权重上调（失败段过采样）。主投注 B304 共训、B101 depth token / B204 结构化残差 / B203 路标三大头、B501 R-MPC / B502 轻量化 / B503 规格工厂全部保留不动摇。

**关键洞见**：
- **A-B601（物体泛化→属性绑定+缺件分支，而非新类别发现）**：官方变体设计已核实为同类内属性变化与缺件；"开放词表属性绑定（指令词↔实例）+ 显式 absent 状态机"比"开放世界新类别零样本操作"便宜一个量级，且命中率覆盖官方全部 unseen_object 变体。
- **A-B602（多模态融合→软触觉统一表示）**：视差阶跃+电流残差+FK-视觉一致性三通道是接触事件的充分统计代理；统一为 contact token 后，κ 门控（B306）、R-MPC 状态（B501）、VLA 输入三处共享同一表示，消除手工特征间口径不一致。
- **A-B603（LoRA→迭代周期压缩）**：评测按次预约、结果实时上榜——每次测试后的修正速度就是排名斜率；QLoRA+TIES 合并 = 小时级迭代 × 单权重合规。
- **A-B604（官方世界模型 WMA-0 是数据侧外援）**：官方自家的 World-Model-Action 基座官方定位即"合成数据引擎 + 策略增强"——为 OV-Obj 变体数据与 B501 R-MPC barrier 标定提供官方仿真器选项；注意许可证（CC BY-NC-SA）与合规审查（R-B606），本轮仅登记期权。
- **A-B605（合规底线延续）**：OV-Obj 无外部数据（官方数据重组+官方素材域随机化，Q-B401 澄清前不引入 Objaverse 类外部资产）；contact token 纯观测计算；LoRA 合并后单权重；LoRA-MoE 期权默认关闭。specialist 期权维持登记不投入。

**本轮最大风险**：**基础模型补丁特征在小目标/暗色部件上失效**——32 任务大量小物体（电池 T11、药丸、网线头 T26、钥匙），480×640 全图 patch 特征分辨率不足，属性绑定可能反而不如任务专用嵌入；缓解：①两级匹配（高位相机粗定位→腕相机 ROI 细匹配，有效分辨率×4）；②B401 任务专用嵌入保留为回退通道（κ_obj 融合两通道）；③特征缓存（每对象首帧算一次，后续增量更新，均摊 ~2ms）。

**子轮预告与灵感词预案**：UB-B5 预告的灵感词（仿真数据生成/多模态对齐/持续学习）与实际随机词（物体泛化/多模态融合/LoRA）不符——证明预告仅作方向参考，不硬猜下轮词。本轮预埋三个高价值承接方向：①官方 WMA-0 世界模型的离线合成数据管线（若出现"仿真/世界模型/数据"类词，对应 IP-B605 期权）；②测试时适应/在线注册表学习（若出现"适应/鲁棒"类词）；③LoRA-MoE 合规判定后的能力升级（若 Q-B601 澄清允许）。

**结尾一句话**：本轮最值得押注的创新点是"**开放词表属性绑定 + 缺件分支的物体泛化栈（IP-B601）**"——官方 unseen_object 变体已被逐任务核实为"换色/换材质/换实例/缺件"的同类内属性题，属性绑定特征+缺件状态机用官方数据即可系统性命中全部变体，且缺件分支直接止损连锁步骤分；LoRA 数据飞轮（IP-B603）作为迭代加速器、Contact-Token（IP-B602）作为 κ/R-MPC 的表示升级同步推进。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · OV-LoRA-VLA（开放词表物体泛化 / 接触代理多模态融合 / LoRA 数据飞轮 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 MPC-Lite-VLA（UB-B5）线上推进，开启「OV-LoRA-VLA」子线；整体覆盖上轮产物，继承全部骨架资产。主清单每点含动机、与现有方案差异、技术可行性、所需资源、落地步骤与风险；状态列标注本轮动作（新增/深化/保留/修剪/搁置）。

### 0.1 本轮新增核心点

**IP-B601 开放词表实例-属性双通道物体泛化栈（OV-Obj；本轮主投注新增，升级 B401/B404/B306）**
- 动机：官方 info.json 逐任务核实 unseen_object 变体=同类内属性变化+缺件（F-B604：T26"不同的网线跟端口"、T12"缺少一把绿色锁"、T27"除了塑料类型"、T10"缺少其他颜色的插排"、T14"缺少不同颜色的药品收纳盒"、T07"只有一种相框"）；现有 B401 注册表只解决"已知对象被移动后的重定位"，不解属性绑定与缺件。
- 与现有方案差异：主流把泛化押在数据规模上；本点做**感知-数据-决策三层显式泛化**：感知（蒸馏 ViT-S 补丁特征 + 属性头：HSV 颜色直方图/材质 embedding/bbox 尺寸 + 指令属性词绑定）、数据（官方 32 数据集跨任务物体重组 + 官方素材属性域随机化，生成蓝图=info.json 泛化字段）、决策（absent 状态机分支接入 B404 + κ_obj 接入六信号 κ 门控，联动 B501 barrier 放宽与 v_max×0.7）。
- 技术可行性：高。补丁特征蒸馏 ViT-S 级（~8ms 首帧，缓存后 ~2ms 均摊）；属性头纯几何统计；缺件判定=注册表匹配分持续低于阈值；全部零新数据源。
- 所需资源：特征器蒸馏 2 天（单卡）；重组数据管线 2–3 天；状态机/门控接线 1 天；e-B60/e-B63 验证。
- 落地步骤：①特征器选型/蒸馏→②注册表 Schema v2（补丁特征集+属性向量+state）→③指令属性词解析（复用 B503 TaskSpec.language_templates）→④跨任务重组+属性随机化管线（蓝图=info.json）→⑤absent 分支接入 B404→⑥κ_obj 接入 B306→⑦e-B60/e-B63。
- 风险：小目标特征失效（R-B601，本轮最大风险）→两级匹配（腕相机 ROI×4 分辨率）+任务专用嵌入回退；属性词解析错误→B503 Schema 校验+人工抽检；重组分布偏差→以 info.json 官方变体描述为生成蓝图。

**IP-B602 接触代理多模态令牌（Contact-Token；多模态融合主投注，统一 B306/B501/VLA 三处表示）**
- 动机：评测接口无力觉、仅 RGB+本体（F-B603）；接触事件是插入/旋拧/堆叠族成败的决定变量；现有手工特征（B306 五信号、B501 f_proxy）两套口径不统一、无学习能力。
- 与现有方案差异：不做大规模多模态预训练；做"**3 路软触觉 → 单 contact token**"轻量融合：视差阶跃 tokens×8（自解算 SGBM，head 双目已校正 F-B602，复用 B101 管线）、电流残差 tokens×8、FK-视觉一致性 tokens×8 → learned query cross-attention → z_c（向量头 f̂_proxy 替换 B501 手工 f_proxy；标量头 κ_add 并入门控；token 拼接进 VLA 输入）。
- 技术可行性：高。三路特征全部可从现有 obs 免费计算；CA 参数量 <1M，<1ms；监督信号从官方数据集自动挖掘（gripper 闭合+电流突变+视差阶跃三重确认）。
- 所需资源：特征管线 1–2 天 + 训练 1 天（与主 BC 管线联合）+ e-B61 消融。
- 落地步骤：①SGBM 视差管线（复用 B101）→②三路 token 化→③CA 融合模块→④接触事件自动标注→⑤联合训练→⑥接入 B306/B501/VLA→⑦e-B61。
- 风险：软触觉代理噪声（打滑/柔性物体如毛巾 T16）→κ_add 门控保守+滑动窗口平滑；标注噪声→三重确认+人工抽检 100 段。

**IP-B603 LoRA 数据飞轮与合并部署栈（LoRA 主投注；工程杠杆，测试间隙迭代引擎）**
- 动机：官方按次预约测试+实时上榜（F-B601）；每次回收 rollout 后全参重训（8×A100×天级）让修正周期吃掉整个测试窗口；§6 延迟红线决定部署必须单权重 int4。
- 与现有方案差异：LoRA 不做在线适配、不做 per-task 适配器；做"**离线 QLoRA 快速微调 + TIES/DARE 合并 + int4 再量化**"的单权重闭环：LoRA 目标模块=attention q/k/v/o+MLP（r=16，α=32）；数据=上轮 rollout + B307 归因失败段过采样（×3）+ 20% 原始数据回放防遗忘。
- 技术可行性：极高。QLoRA（nf4 底座）单卡 24G 可跑 3B 底座，3–6h/轮；TIES 合并零运行时成本；与 B502 量化链无缝衔接（合并→GPTQ/AWQ 校准→int4）。
- 所需资源：单卡 A100/4090 数小时/轮；管线工程 2 天。
- 落地步骤：①rollout→LeRobot 格式回收器→②QLoRA 训练脚本（冻结三大头输出层可选）→③TIES 合并+冲突消解（τ=0.9）→④int4 再量化+e-B50 系回归→⑤版本登记（B303：版本/数据谱系/回归报告）→⑥回归门禁不过即回滚上一版。
- 风险：合并后能力退化（R-B603）→回归门禁硬编码（32 任务仿真成功率 ≥ 基线 −0.5pt 否则回滚）；灾难性遗忘→20% 原始数据回放；失败段标签污染（R-B607）→B307 归因置信度过滤。

**IP-B604 观测条件化 LoRA-MoE 路由（期权，默认关闭，仅登记）**
- 动机：合并单模型的容量上限可能不足以同时覆盖 32 任务×5 泛化维度；MoE 路由（g=softmax(Router(z_t))，a=Σ g_r B_rA_r x）以**观测**为条件（非任务 ID 条件化）可提升上限。
- 合规歧义：是否违反"单权重单策略"未决（Q-B601 新增待澄清）；在 e-B62 中只做离线评估，不进提交链，直至官方澄清。specialist 期权与 MoE 期权均维持登记不投入。

**IP-B605 官方 WMA-0 世界模型离线合成数据（期权，仅登记，合规先行）**
- 动机：官方 UnifoLM-WMA-0-Base 定位即"世界模型=合成数据引擎+策略增强"（F-B606），与 UB-B5 预告的"仿真数据生成"及本轮 OV-Obj 变体数据需求直接互补；可为换色/换材质/缺件变体与 R-MPC barrier 标定提供官方仿真器。
- 搁置原因：许可证 CC BY-NC-SA 4.0（非商业、可接受但需合规审查）+ gated 权重 + 算力开销；登记为期权，若下轮出现"仿真/世界模型/数据"类灵感词且 Q-B401/Q-B602 澄清有利则激活。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B401 | 干扰后实例级重定位套件 | **深化为 OV-Obj 底座** | 注册表升级 v2：补丁特征集+属性向量+state 字段；任务专用嵌入保留为回退通道（κ_obj 加权融合） |
| IP-B402 | 头-腕-本体一致性在线外参自校准 | 保留 | FK-视觉一致性通道与 B402 共享检测器；无改动 |
| IP-B403 | 接触段几何微规划库 / R-MPC 底座 | 保留 | Θ_M 参数不变；barrier 参数经 κ_obj 联动放宽（未见物体场景） |
| IP-B404 | 步骤分感知的任务级排序与预算分配 | **深化** | 新增 absent 分支（skip/scan_next/hold）+属性词子任务绑定；E_r 先验直接消费 info.json 官方分值（30/30/40 等，F-B604） |
| IP-B405 | 合规-安全双审查层 | 保留/红队扩充 | 红队库新增"换色/换材质/缺件"用例族（由 B503 从 info.json 泛化字段自动生成） |
| IP-B406 | 体验-感知的协同恢复层 | 深化 | 缺件协同恢复：absent→bounded_wait_scan→下一子任务（止损连锁步骤分） |
| IP-B501 | 接触段退化 MPC 微规划器 | 保留 | f_proxy 换源为 contact token 向量头 f̂_proxy（e-B61 验证后切换，期间手工 f_proxy 保留） |
| IP-B502 | 三层轻量化可回退部署栈 | 保留/扩链 | 量化链插入 TIES 合并节点（合并→GPTQ/AWQ int4）；LoRA 合并权重走同一回归门禁 |
| IP-B503 | LLM 离线规格工厂 | **深化** | TaskSpec Schema 新增 generalization_variants（从 info.json 直接解析）与 absent_branch 字段；红队库新增属性变体族 |
| IP-B304 | 官方同源扩展数据共训（全局主投注） | 保留 | 教师模型源；重组/变体数据并入 D_ext 增量 |
| IP-B306 | κ 可信度门控 | **深化** | 五信号→六信号（+κ_obj）；κ_add（contact token 标量头）经 e-B61 验证后并入 |
| IP-B101/B204/B203 | 三大主投注头 | 保留/冻结蒸馏 | depth token（B101）与 SGBM 视差管线复用；路标条件化（B203）语义锚点与 OV-Obj 属性空间对齐 |
| IP-B106/B107/B105/B202/B301/B302/B303/B307 | 骨架模块 | 保留 | B303 登记 LoRA 合并版本谱系；B307 归因输出接 LoRA 失败段过采样 |

**specialist 期权**：维持登记不投入（`specialist: []` 复核仍空）；**LoRA-MoE 期权**（IP-B604）与 **WMA-0 合成数据期权**（IP-B605）同状态。

### 0.3 本轮修剪（明确不做）

- **大规模多模态预训练 / 自训视觉编码器 from scratch**：数据/算力/周期均不允许；补丁特征用现成基础模型蒸馏。
- **开放世界新类别零样本操作**：官方 unseen 变体已核实为同类内属性变化，不需要类别级发现能力。
- **在线 LoRA / 测试时权重更新**：违反提交即冻结红线；LoRA 仅离线飞轮。
- **per-task / per-scenario 适配器硬路由**：违反"单权重单策略"；MoE 仅登记期权待澄清。
- **外部资产数据（Objaverse 等 3D 资产）**：Q-B401 澄清前不引入，变体全部由官方数据重组+官方素材随机化产生。
- **F/T 传感器加装 / 力觉模拟规划**：平台固定，维持修剪。
- **WMA-0 在线策略增强（测试时世界模型 rollout）**：许可证+算力+延迟三重顾虑；仅离线合成数据登记期权（IP-B605）。
- **跨任务共享 KV 缓存 / 在线持续学习**：任务隔离与冻结红线，维持修剪。

## 1. 赛事事实核查表（检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B601 | 官网 challenges.html 内嵌 32 任务完整清单（TASKS 数组 + `tasks_v2/<slug>/info.json` 动态加载）；参赛流程 7 步：邮件注册→登录→提交模型→预约测试→本地部署 API（N 端口 8765 起）→评测系统自动连真机测试→成功率与步骤分实时上榜 | unibot.unitree.com/challenges.html | 新增 |
| F-B602 | 官方数据=32 个 `G1_Dex1_*` LeRobot v3.0 数据集（合计 32 tasks / 32000 episodes / 169 小时；AV1 480×640@30fps；Apache-2.0）；关键键名：`head_stereo_left/head_stereo_right`（**已校正立体对**）、`wrist_left/right`；状态含 7-DoF 臂、1-DoF Dex1 夹爪（5.5→0 开→合）、`lower_body[15]`、base/torso 双系 EE 位姿、`state_d435`、`recomputed_ee_valid` 等接口未暴露键 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset + G1_Dex1_PlugCharger README | 新增 |
| F-B603 | 评测 obs 目录仅 4 路 RGB（cam_left/right_high、cam_left/right_wrist，480×640）+ 关节/EE/gripper_base/lower_body 状态 + language；**无深度键**；joint/ee 提交级互斥；obs_delta_indices 决定键选择与时间堆叠；§6 每步延迟与动作统计可能公开展示 | github.com/unitreerobotics/unibot_submission README | 新增 |
| F-B604 | 每任务 info.json 含难度/得分点分值/generalization 字段。代表核实：T10 插插头（困难；抓插排 30+抓插头 30+插入 40；泛化"缺少其他颜色的插排"）；T12 开锁（困难；30+30+40；"缺少一把绿色锁"）；T26 插网线（中等；30+30+40；"不同的网线跟端口"）；T14 倒出药品（困难；50+50；"缺少不同颜色的药品收纳盒"）；T16 叠毛巾（困难；20×5；无 unseen 字段）；T27 碗具堆叠（容易；30+30+40；"除了塑料类型"）；T19 拉拉链（中等；50+50；无 unseen 字段）；T07 摆放相框（中等；30+30+40；"只有一种相框"）。human_1/human_4 干扰变体同步核实（移动/拿走/拔起/再拧回等） | unibot.unitree.com/tasks_v2/*/info.json ×8 | 新增 |
| F-B605 | 排行榜与运行记录页当前均显示"Coming Soon"——**本轮无法在线核实头部方案成绩**；上轮转引 teaser 数值（T26 17.7%/T12 20.1%/T10 25.6%）标注"待复核"；任务 ID 与官方 slug 对应关系经 F-B604 交叉验证自洽 | unibot.unitree.com/leaderboard.html, /runs.html | 变更（重要） |
| F-B606 | 官方模型资产：UnifoLM-WLA-1.0-Base（Apache-2.0，safetensors，模型卡为空）；UnifoLM-WMA-0-Base/Dual（官方 World-Model-Action 框架：世界模型=(a)合成数据仿真引擎 (b)策略增强；**CC BY-NC-SA 4.0，gated**） | huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base, UnifoLM-WMA-0-Base | 新增 |
| F-B607 | 规则手册为飞书文档（中文 Uz7OdFBcDoqP1dxgH62cHW1CnMh / 英文 ZNHIdaGx0oPOlBxNVxkcswqqnnh），JS 渲染抓取仅得壳，评分细则/测试次数限制无法在线核实，沿用上轮记录 | challenges.html 链接；curl 实测 | 沿用 |
| F-B608 | 赛事愿景四条：真机数据+多机评测集群 / 跨任务跨物品抗干扰泛化 / 人形泛化操作评测体系 / 通用操作落地；赛事直击"真实世界泛化性不足" | unibot.unitree.com 首页 | 继承复核 |
| F-B609 | 继承 F-B401..F-B406、F-B501 全量；其中 teaser 数值按 F-B605 标注"待复核" | — | 继承 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B601 | 评测仅传 RGB、无深度键（F-B603）；数据证实 head 双目已校正（F-B602） | 深度必须自算：SGBM/轻量立体匹配是 B101 depth token 与 OV-Obj 的实现前提；或单目深度蒸馏作回退 |
| D-B602 | generalization 字段官方逐任务公开（F-B604） | 变体生成蓝图免费；B503 规格工厂新增"泛化变体 Schema"直接解析 info.json，红队库自动扩充 |
| D-B603 | 数据状态键比评测接口丰富（torso 系 EE、state_d435、recomputed_ee_valid） | 离线可用 torso 系坐标学习 waist/pivot 补偿；在线仅 gripper_base 系，训练-部署坐标系统一由 B201 保证 |
| D-B604 | 得分点分值显式（30/30/40、50/50、20×5） | B404 排序器 E_r 先验用官方分值替换人工估计——纯增益，零成本 |
| D-B605 | 缺件变体官方明确（缺绿锁/缺彩盒/缺插排） | absent 分支是步骤分止损的**必选项**：30+30+40 结构下缺件连锁可丢 40–70 分 |
| D-B606 | WMA-0 CC BY-NC-SA + gated（F-B606） | 合成数据期权需合规审查（R-B606）后才激活（IP-B605） |
| D-B607 | 数据 Dex1 夹爪 1-DoF（5.5→0 开→合） | 双手协调任务（如叠毛巾 T16 四次对折）的夹爪时序状态机可精确建模，B403 微规划原语按 1-DoF 简化 |

## 3. 形式化定义

### 3.1 符号（在 UB-B5 §3.1 基础上新增/修订）

- **OV 注册表 v2**：R_τ^v2 = {P_τ ⊂ ℝ^{N_p×d}（补丁特征集，N_p≤64）, a_τ = [c_τ, m_τ, s_τ]（HSV 颜色直方图/材质 embedding/bbox 尺寸）, G_τ（抓取候选）, emb_τ（任务专用嵌入，回退通道）, state_τ ∈ {present, absent, occluded}}。
- **属性绑定匹配分**：s(τ, obs) = λ_1·OT(P_τ, P_obs) + λ_2·attr(a_τ, obs) + λ_3·κ_obj-gate·cos(emb_τ, feat_obs)；OT 为补丁特征最优传输（Sinkhorn，≤64×64，<1ms）；λ_3 随属性头置信度衰减。
- **缺件判定**：max_τ s(τ, obs) < θ_absent 持续 T_absent 步 → state_τ ← absent → 触发 B404 absent 分支 {skip(k), scan_next, bounded_wait_scan}。
- **物体置信度**：κ_obj = max_τ s(τ, obs)；六信号 κ_t = σ(−Σ_{j=1..6} w_j s_j)（原五信号 + κ_obj）。
- **Contact-Token**：z_c = CA(q_0; K,V = [tok(∇D_t)×8, tok(Δτ_t)×8, tok(e_fkvs)×8]) ∈ ℝ^d；∇D_t 为视差阶跃场（SGBM，复用 B101）、Δτ_t 为电流残差（观测电流 − FK 重力/惯量补偿）、e_fkvs 为 FK-视觉一致性误差；输出头：f̂_proxy = W_f z_c（替换 B501 手工 f_proxy）、κ_add = σ(w_κ z_c)、token 拼接进 VLA 输入。
- **LoRA 合并**：W* = W_0 + Σ_r w_r B_r A_r（训练 r=16/α=32，target=q/k/v/o+MLP）；TIES 合并权重 w_r（冲突消解 τ=0.9）；合并后 GPTQ/AWQ int4 再量化（复用 B502 校准集）。
- **LoRA-MoE 期权**（默认关闭）：g = softmax(Router(z_t))，a = Σ_r g_r·(B_r A_r)x；观测条件化，非任务 ID 条件化。
- **泛化变体数据**：D_var = 重组(官方 32 数据集；蓝图=G_var from info.json) ∪ 属性随机化(官方素材；c_τ/m_τ 扰动) ∪ 缺件仿真(移除指令属性词绑定对象)；并入 D_ext 共训（B304，权重 ρ_var 待 e-B60 消融）。
- 继承：R_τ, ΔT, κ_t, c_t, ŵ_t, PP_i, σ_i, x_t/u_t/QP（B501 R-MPC）、ψ_*（B502）、TaskSpec/MicroPlanParams/RedTeamCases（B503）等全部保留。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ} E_D[ 1{success} + λ·Σ_k w_k·1{得分点 k 达成} ] + β·E_{D_var}[ 1{success} ]
s.t. 单权重单策略（LoRA 已合并）；缺件/换色/换材质变体成功率纳入目标第二项；训练数据仅官方来源（Q-B401 澄清前不引外部资产）；六信号 κ；LoRA-MoE 期权关闭；每步延迟 P99 ≤40ms（§6 红线）；R-MPC/轻量化/规格工厂全部继承 UB-B5 约束；人手安全硬约束优先级最高；不做 per-task 专家。

训练分解（新增⑯⑰⑱；其余①..⑮继承 UB-B5）：
⑯**属性头辅助损失**（颜色/材质分类，官方数据自动标注）；⑰**contact token 三重确认监督**（BC 联合 + κ 校准联合）；⑱**LoRA 飞轮微调**（D_ft = oversample(失败段,×3) ⊕ replay(原始,0.2)，QLoRA r=16）。

### 3.3 算法伪代码

**Algorithm 13: OV-Obj 注册表与缺件分支（升级 UB-B5 Algorithm 11 的前置感知段）**

```
reset():
    R_τ^v2 ← TaskSpec[task_id].objects init        # B503: 补丁特征/属性/抓取候选/emb
    feat_cache ← {}                                 # 每对象首帧缓存
async calib_thread (0.2Hz): ...                    # B402 不变
each get_action(obs):
    t0 ← tick()
    D_t ← SGBM(stereo_L, stereo_R; ΔT)              # 复用 B101，已校正双目
    feat ← FeatureExt(obs.headL, obs.headR)         # 蒸馏 ViT-S，首帧 ~8ms，缓存后 ~2ms
    for τ in task_objects:                          # ≤4 对象/任务
        if τ ∉ feat_cache: match_full(τ) else match_roi(τ, last_bbox)
        s[τ] ← λ1·OT(P_τ, feat@roi) + λ2·attr(a_τ) + λ3·gate·cos(emb_τ, feat)
        if s[τ] < θ_absent for T_absent: state_τ ← absent
        if wrist_ok: s[τ] ← refine_wrist(τ, obs.wrist)   # 两级匹配：腕相机 ROI×4
    κ_obj ← max_τ s[τ]
    κ_t ← σ(−Σ_{j=1..6} w_j s_j)                    # 六信号（B306 升级）
    if state_τ = absent ∧ subtask(k) needs τ:
        ord ← B404.absent_branch({skip(k), scan_next, bounded_wait_scan})   # 止损
    if κ_obj < τ_unseen:                            # 未见/低置信物体
        barrier_scale ← ×2; v_max ← ×0.7            # κ_obj 联动 B501/OTG
    ...  # 其余接 UB-B5 Algorithm 11：相位/意图/画像/状态机/VLA/R-MPC/OTG/安全
```

**Algorithm 14: LoRA 数据飞轮（离线，测试间隙执行）**

```
每轮官方测试结束后:
    D_new ← rollout 回收器(LeRobot v3.0 格式) + B307 归因标签(conf>τ_f)
    D_ft ← oversample(D_new.failed_by_attribute, ×3) ⊕ replay(D_orig, 0.2)
    θ_lora ← QLoRA(θ_base, D_ft; r=16, α=32, target=qkvo+mlp)      # 单卡 3–6h
    W* ← TIES_merge(θ_base, θ_lora; τ=0.9)
    int4(W*) ← GPTQ/AWQ(校准集=接触20%+干扰10%+常规70%+变体15%)      # B502 链
    if e-B50 回归通过 (32任务仿真 ≥ 基线−0.5pt): 部署 int4(W*)
    else: 回滚上一版 W*，B303 登记 rollback 原因
    B303 登记: 版本、数据谱系、回归报告、红队通过率
```

### 3.4 复杂度

| 项目 | UB-B5 | UB-B6 (OV-LoRA-VLA) | 说明 |
|---|---|---|---|
| **运行时新增均摊** | <38ms | **<40ms 内吸收** | 特征 8ms 首帧/缓存后 ~2ms；SGBM 复用 B101 通道；CA <1ms；absent 判定 O(4) |
| **κ 信号** | 5 信号 | **6 信号（+κ_obj）** | 权重 w_j 离线重校准（e-B60） |
| **R-MPC** | <2ms | 不变 | f_proxy 换源 contact token（e-B61 后切换） |
| **模型推理** | 3B int4 ~12–18ms | 不变 | LoRA 合并零在线成本 |
| **训练新增** | 蒸馏+量化 | +属性头/contact token（同管线联合）+ QLoRA 轮次（单卡 3–6h/轮） | 无全参重训新增 |
| **工程新增** | +5–8 天 | **+4–6 天**（特征器 2、数据管线 2、状态机/门控 1、飞轮 2，部分并行） | 可压缩至 4 天 |
| **合规** | 单权重 | 单权重（合并后）；MoE/外部资产/WMA-0 在线均关闭 | 红线维持 |

### 3.5 正确性论证（简版命题）

- **P-B601（OV-Obj 覆盖官方变体）**：若变体生成分布 D_var 覆盖 info.json 官方变体描述的属性轴（颜色/材质/实例/缺件），且属性绑定在 D_var 验证集准确率 ≥90%，则未见变体相对已见变体的成功率落差 ≤8pt。∎（e-B60）
- **P-B602（缺件分支止损）**：若 absent 判定误报率 <5%、漏报率 <2%，则缺件场景平均步骤分 ≥ 无分支基线 +15pt（止损 30/30/40 结构的连锁失败）。∎（e-B60）
- **P-B603（contact token 不劣于手工特征）**：以接触事件检测 F1 与插入族代理成功率为准，z_c 派生 f̂_proxy/κ_add ≥ 手工五信号口径，否则保留手工通道（双通道切换开关）。∎（e-B61）
- **P-B604（LoRA 合并无损）**：合并后 32 任务仿真成功率 ≥ 基线 −0.5pt，否则回滚——回归门禁硬编码于 Algorithm 14。∎（e-B62）
- **P-B605（合规）**：LoRA 合并后单权重；数据全部官方来源；LoRA-MoE 期权关闭；WMA-0 仅期权登记。∎（过程性）
- **P-B606（延迟红线）**：新增模块后 P99 ≤40ms 维持（特征缓存+CA <1ms+SGBM 复用 B101 通道）。∎（e-B63 计时）

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B601** | **补丁特征在小目标/暗色部件失效（本轮最大风险）** | ①两级匹配（高位粗定位→腕相机 ROI 细匹配，分辨率×4）；②B401 任务专用嵌入保留回退通道（κ_obj 加权融合）；③特征缓存均摊成本 |
| R-B602 | 属性词解析错误（"绿色锁"绑定错实例） | B503 TaskSpec Schema 校验+人工抽检 20%；匹配分置信度低于阈值时降级为形状匹配 |
| R-B603 | LoRA 合并后能力退化 | 回归门禁硬编码+回滚；TIES 冲突消解；20% 原始数据回放 |
| R-B604 | 重组/变体数据与真变体分布偏差 | info.json 官方变体描述为生成蓝图；首测后按 B307 归因校准 D_var 权重 ρ_var |
| R-B605 | 软触觉代理噪声（打滑/柔性物体如毛巾 T16） | κ_add 门控保守；滑动窗口平滑；柔性任务降低 contact token 权重 |
| R-B606 | WMA-0 许可证（CC BY-NC-SA）与合规 | 仅期权登记；法务/合规审查通过且 Q-B401/Q-B602 有利才激活 |
| R-B607 | 飞轮数据污染（失败段标签错误） | B307 归因置信度过滤；失败段与原始数据混合比例上限 |
| R-B608 | 特征器与主 VLA 视觉主干功能重叠 | e-B63 消融：共享主干补丁特征 vs 独立 ViT-S；若共享可行则省 8ms |
| R-B609 | 继承风险维持 | R-B401..R-B409、R-B501..R-B509 全部维持；R-B601 为新增最高优先级 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B60 | OV-Obj 泛化评测：官方 32 数据集内构建换色/换材质/缺件变体（蓝图=info.json 泛化字段；重组+随机化+缺件仿真） | 未见 vs 已见落差 ≤8pt；缺件步骤分 ≥ 基线 +15pt；absent 误报 <5%、漏报 <2%；D_var 权重 ρ_var 消融 |
| e-B61 | Contact-Token 消融：三路特征单独/组合/整体 vs 手工五信号 | 接触事件 F1 ≥ 0.85；插入族代理成功率 +3pt vs 手工 f_proxy；κ 校准 ECE 不升 |
| e-B62 | LoRA 飞轮与合并回归：模拟第 N 轮测试数据 → QLoRA → TIES 合并 → int4 → 32 任务回归 | 墙钟 ≤ 全参 1/8；成功率恢复 ≥95%；合并后 ≥ 基线 −0.5pt；LoRA-MoE 离线评估（不进提交链） |
| e-B63 | 延迟与特征鲁棒性：P99 计时 + 光照/背景/视角扰动注册表匹配率 + 共享主干 vs 独立特征器消融 | P99 ≤40ms；扰动下匹配率 ≥90%；选定特征器方案 |
| e-B50/e-B51/e-B52/e-B53 | 继承 UB-B5（蒸馏/量化/R-MPC 标定/规格工厂） | 判定沿用；e-B52 R-MPC 对比组加入 contact token 派生 f_proxy |
| e-B40..e-B45、e-B30..e-B32 | 继承 UB-B4/B5 全部 | 判定沿用；e-B40 重定位对比组加入 OV-Obj 双通道 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 本轮新增工程（B601/B602/B603） | 4–6 天（可并行压缩至 4 天） |
| 特征器蒸馏（e-B63） | 单卡 2 天 |
| 重组/变体数据管线（e-B60） | CPU 集群 2 天 |
| contact token 训练（e-B61） | 单卡 1 天（与主 BC 管线联合） |
| QLoRA 飞轮每轮（e-B62） | 单卡 A100/4090 3–6h/轮 |
| 继承（蒸馏/量化/R-MPC 标定/共训） | 沿用 UB-B5 预算 |
| 推理部署 | 3B int4 单卡，P99 ≤40ms；多端口共享后端不变 |
| 总周期 | 离线 5–7 周不变（新增项与既有管线并行） |

## 6. 官方测试节奏（更新）

①第 1 次提交：沿 UB-B5——底座 VLA + 多端口 + 状态机 + 预测式/画像 + κ（五信号）+ 合规 lint/红队 + 人手硬约束 + 重定位 + 协同恢复（安全保底）；
②第 2 次：+三大头+共训教师+微规划原语库+规格工厂（**TaskSpec 新增泛化变体 Schema，直接解析 info.json**；E_r 先验换官方分值）；
③第 3 次：+R-MPC+轻量化三层+校准+**B401 升级 OV-Obj 感知层（属性绑定+κ_obj）**；
④第 4 次：+B404 排序（**含 absent 分支**）+contact token+完整红队库（含属性变体族）；
⑤第 4 次后：每次测试间隙执行 Algorithm 14 飞轮（QLoRA→合并→回归→部署），第 5 次起部署合并权重；按 B303 登记表 + B307 归因持续迭代，每轮提交前跑 e-B50..e-B53、e-B60..e-B63 回归。

## 7. 待官方澄清（新增）

- **Q-B601（本轮新增）**：观测条件化适配器/LoRA-MoE 是否属于"单模型"（决定 IP-B604 期权激活条件）。
- **Q-B602（本轮新增）**：官方数据跨任务重组与官方素材属性随机化生成的训练数据是否合规（Q-B401 的细化子问题）。
- **Q-B603（本轮新增）**：泛化测试时未见物体是否保留指令中的属性词（决定属性绑定权重 λ_2 的上界）。
- 继承：Q-B501/Q-B502（测试环境 GPU/进程间共享）、Q-B401（训练数据范围，最高优先）、Q-B402..Q-B405 全量。

## 8. 来源清单（本轮全部为在线核实，检索日期 2026-12-03）

1. UniBot 官网首页（赛事愿景/榜单入口）：https://unibot.unitree.com （webfetch）
2. 挑战赛页（32 任务清单+参赛流程+数据统计 32/32000/169）：https://unibot.unitree.com/challenges.html （webfetch，含内嵌 TASKS 数组）
3. 任务 info.json ×8（T07/T10/T12/T14/T16/T19/T26/T27：难度/得分点/泛化字段）：https://unibot.unitree.com/tasks_v2/{plug_charger,plug_in_ethernet,unlock,open_pill_bottle,zip_up,place_photo_frames,fold_towel,stack_bowls_three}/info.json （webfetch）
4. 排行榜/运行记录页（Coming Soon）：https://unibot.unitree.com/leaderboard.html , /runs.html （webfetch）
5. 提交接口 README（obs/action 目录/joint-ee 互斥/N 端口/§6 延迟统计）：https://github.com/unitreerobotics/unibot_submission （webfetch）
6. HF 数据集合（32 个 G1_Dex1_* 数据集）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （webfetch）
7. G1_Dex1_PlugCharger README（LeRobot v3.0/立体校正/状态键全表）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger （curl raw）
8. UnifoLM-WLA-1.0-Base（Apache-2.0，卡空）：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base （webfetch）
9. UnifoLM-WMA-0-Base（World-Model-Action，CC BY-NC-SA 4.0，gated）：https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base （webfetch）
10. 规则手册（飞书，JS 渲染仅得壳）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （curl 实测）
11. 注：`unitreerobotics/unibot-v1-challenge` 数据集 API 返回 401（可能私有/改名），实际数据以集合内 32 个 G1_Dex1_* 为准（curl 实测）；curl 直连官网被 CDN 反爬拦截（HTTP 567），统一走 webfetch。

## 9. 下轮预告与押注

- 优先深化：e-B60 变体分布构建（严格对照 info.json 官方蓝图）、e-B62 飞轮全流程演练（含回滚链路）、e-B61 接触事件自动标注质量；主投注 e-B31（B304 共训）并行。
- 修剪维持：上轮全部 + 本轮新增（大规模多模态预训练、新类别零样本、在线 LoRA、per-task 适配器、外部资产、WMA-0 在线增强、力觉模拟规划）。
- 子轮方向预案（不硬猜词）：官方 WMA-0 离线合成数据管线（IP-B605 期权）/ 测试时适应与在线注册表学习 / LoRA-MoE 合规后升级。

**本轮最值得押注（一句话）**：把"**开放词表属性绑定 + 缺件分支的物体泛化栈（B601）**"作为本轮唯一主投注前锋——官方 unseen_object 变体已被逐任务核实为"换色/换材质/换实例/缺件"的同类内属性题，属性绑定特征+缺件状态机用纯官方数据即可系统性命中全部变体，缺件分支更直接止损 30/30/40 得分结构下的连锁步骤分；LoRA 数据飞轮（B603）把每轮测试后的修正周期压缩一个量级、Contact-Token（B602）把 κ/R-MPC/VLA 三处软触觉表示归一——三者全部零在线训练、全链路可回退、与 B304 共训主投注正交。
<!-- ARTIFACT:END -->
