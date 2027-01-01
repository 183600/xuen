# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 6 轮（灵感词：数据配比 / 论文创新点 / 创新点挖掘）

> 检索日期：2027-01-01，全部来源当日复核。用户提示模板写「第 1 轮」，按状态文件连续轮次处理：本轮为第 6 轮，承接 SOfA（第 5 轮），**不推翻、只叠加 + 修剪**。本轮叠加层命名 **MCM**（**M**ixture governance × **C**laim shaping × **M**ining pipeline）。歧义复核：DuckDuckGo 本轮恢复可用，"UniBot" 检索前 5 条全部指向 unibot.unitree.com / HF 集合 / GitHub 模板本体，**无其他 UniBot**。

## 0. 本轮检索核实的关键事实（含来源与日期）

1. 官网四页复核（首页/挑战赛/排行榜/运行记录）：32 任务 / 32000 episodes / 169h、「得分点（满分 100）」+ 步骤分、注册→提交→预约→评测系统连你的 API 上真机→实时榜单，流程不变；**排行榜与运行记录仍「Coming Soon」**（runs.html 首次 522 超时、重试成功，为空表）。[https://unibot.unitree.com（index/challenges/leaderboard/runs.html），2027-01-01]
2. 「头部方案」检索：`"UniBot-V1" solution/leaderboard/results` 无任何公开命中——榜单未上线，**头部方案零公开信息**；「榜首 <30%」继续按用户简报采纳为工作假设。第三方命中仅 kineticblocks.com/open-data/unitree-unibot-v1-challenge 的数据集转售页（复核无增量信息）。[DuckDuckGo html 检索，2027-01-01]
3. **本轮新发现①（32 任务全集可枚举）**：HF 集合页列出全部 32 个任务名与 episode 数：969（PaperCupStacking）–1.53k（ColorArrangement），其余 970–1.07k；集合更新 2026-09-11、单任务数据更新 2026-10-14。任务名可枚举 → 直接派生任务簇（N12 的主矿）。[https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset，2027-01-01]
4. 提交模板 README 全文复核：与第 5 轮一致（control_space joint/ee 互斥；obs 目录不含 torso 系 EE/state_torso；动作含共享 gripper + pivot[7]；N 个连续端口 8765 起、Approach 2 须并发+状态隔离；§6 逐步延迟/方差与动作统计规律被记录并计入可信度）。[https://github.com/unitreerobotics/unibot_submission，2027-01-01]
5. 数据集卡片复核：LeRobot v3.0、30fps、AV1、4 相机、obs/action 双系 EE + state_torso(6) + recomputed_ee_valid、pivot[7]、lower_body(15)、Dex1 夹爪 5.5→0.0；**数据集许可徽章 apache-2.0（数据本体可自由使用）**。[https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup，2027-01-01]
6. 官方模型复核：UnifoLM-VLA-Base 正文 CC BY-NC-SA 4.0；**UnifoLM-WMA-0-Base 现为 gated repo（需登录接受条件才可见文件），许可徽章 apache-2.0 与正文 CC BY-NC-SA 4.0 矛盾依旧** → 采用前书面确认。[https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base、/UnifoLM-WMA-0-Base，2027-01-01]
7. **本轮新发现②（配比文献锚点，arXiv API https 通道核实）**：Data Mixing Laws（arXiv:2403.16952，混合比例对性能可定量预测）、DoReMi（arXiv:2305.10429，代理模型重加权）、RegMix（arXiv:2407.01492，配比即回归）、**RegMix-D（arXiv:2606.18663，2026，代理训练轨迹驱动的动态配比）**、Skill-It!（arXiv:2307.14430，分阶段技能混合）。[https://export.arxiv.org/api/query，2027-01-01]
8. **本轮新发现③（R2P 的差异化锚点）**：检索-模仿一族——PriorDataAssisted（arXiv:2210.11435）、FlowRetrieval（arXiv:2408.16944）、Importance-Weights Retrieval（arXiv:2509.01657）、**DARP（arXiv:2606.09758，2026：半参数检索策略，按局部邻域结构重参数化模仿）**；以及 Ego-MINT（arXiv:2612.19892，人机数据配比→通才操作，佐证「配比→通才」是活跃前沿）。它们全部是「检索**数据/样本**」喂训练或作上下文；无一做「检索**低维执行参数** + 权重冻结中间件」→ N8 新颖性边界清晰可写。[https://export.arxiv.org/api/query，2027-01-01]
9. 检索渠道说明：DuckDuckGo 本轮恢复（第 5 轮「受限」结论作废，以后按轮实测）；arXiv API 的 http 端点在本环境被静默丢弃、https 正常；规则手册（飞书）仍需注册后读取。

## 1. 思考过程（三个灵感词的碰撞）

### 1.1 「数据配比」→ 配比不是训练超参，是计分函数的镜像；且任务尺寸几乎均匀，真正的杠杆在难度轴

**直觉**：比赛按 32 任务平均成功率 + 步骤分排序；训练配比决定模型容量花在哪——**配比就是「你想在哪里得分」的显式声明**。
- **任务轴先验地「无聊」**：每任务 969–1.53k episodes，尺寸差仅 1.6×，均匀采样 ≈ 按任务均匀。所以真正的杠杆是**难度轴**：$w_i \propto n_i^{\alpha}\cdot(1-\hat{s}_i)^{\beta}$，$\hat{s}_i$ 为回放/WMA-0 代理成功率——头部空间大且可学的任务加权。这是 DoReMi（loss 重加权）/RegMix（配比回归）思想在计分约束下的变体：我们优化的不是 val loss，而是 **min-task 与 avg 代理成功**（与「平均成功率」计分对齐）。
- **来源轴（四个旋钮）**：真实演示 vs WMA-0 合成（≤25%）vs **位姿抖动增广**（位置泛化场景的直接对策，clean:perturbed ≈ 1:1，幅度用 N12 实测位姿散布 σ_i 而非拍脑袋）vs 指令复述（1:≤3 封顶 + 原句 dropout，防模板过拟合）。
- **课程轴**：两段式即可（先均匀铺广度，再按难度热点加权）；RegMix-D 的动态配比在单机预算下降级为静态两段（PRUNE 项）。
- **推理轴（最妙的交叉）**：N8 R2P 的 $\mathrm{softmax}(sim/\tau)$ 本质是**推理期的配比**——τ 就是检索混合温度。训练配比与推理配比共享同一套数学，「配比治理」贯穿两期，一个框架两处生效。
- **负迁移监控**：单 LoRA 吃 32 任务，逐任务 val loss 回归监控；某簇回退 → 先修配比，不上任务条件化 adapter（单模型合规风险，冻结入 PRUNE）。

### 1.2 「论文创新点」→ 把清单折算成三个 claim，用 claim 反向修剪清单

**直觉**：榜单 Coming Soon + 头部方案零公开信息（本轮已检索证实）= **首个公开分析位空缺**。参赛技术点若能各自立住一个可辩护的 claim，比赛与论文同路；立不住的就是纯工程，进附录或修剪。
- **Claim A（方法，主论文）**：权重冻结适配栈——R2P（检索→低维执行参数）+ 会话内标定 + 闭环重锚定，用于人形双臂操作的评测期适应。**与检索-IL 一族的差异锚点（本轮文献核实）**：2210.11435 / 2408.16944 / 2509.01657 / DARP(2606.09758) 全部检索数据/样本进训练或上下文；R2P 检索**标量执行参数**注入护栏中间件——零权重改动、策略无关、失败模式温和；会话标定是 k≈1 的测试期适应。
- **Claim B（系统）**：软基座补偿（把人形躯干当操作系统的扰动源显式建模）+ 可信度感知服务（恒定延迟、动作良构）——N7+N2 的合体表述。
- **Claim C（基准/数据）**：首个 Unibot-v1 数据集公开审计（双系 EE 一致性 E6、8 簇统计、初始位姿散布）+ 32 任务人形 VLA 小型配比律研究（E10）；Ego-MINT 佐证该方向活跃。
- **反向修剪规则（N11）**：清单项必须映射到 Claim A/B/C 之一，否则标「纯工程」进附录候选；N2/N5/N6 属于工程地板（保排名），不冒充创新。

### 1.3 「创新点挖掘」→ 把挖掘从灵感升级为管道，本轮产出四类矿

- **规则矿**：得分点 100 + 步骤分 → 「廉价得分点（接近/抬起）vs 昂贵得分点（放置精度）」分解——精确化需注册后读规则手册（挂起项）。
- **数据矿（本轮主矿）**：32 任务名可枚举 → **8 簇分类**：插拔连接 3（PlugCharger/PlugInEthernet/DisconnectEthernet）、堆叠排列 10（StackBowls/PaperCupStacking/ArrangePlates/ArrangeTestTubes/ColorArrangement/OrganizeBookshelf/OrganizePencilCase/OrganizeStationery/OrganizeTools/SpellRobot）、收纳悬挂 6（StoreCups/StoreEarphones/StorePaddle/ToolboxStorage/PlacePhotoFrame/HangCup）、打包封口 4（PackDoll/PackBag/PackPhone/ZipUp）、分拣拾取 4（ConveyorSorting/FruitCollection/FruitSorting/PickOutBatteries）、柔性物 2（FoldTowel/RemovePinnedNote）、液体传递 2（SyringeWaterTransfer/PourOutMedicine）、锁具 1（Unlock）。episode 级矿：接触前停顿/抖动段（难点热点）、初始位姿散布 σ_i、按物体夹爪闭合统计。
- **文献矿**：配比方法菜单（DoReMi/RegMix/RegMix-D/Skill-It/DML）+ R2P 差异化锚点（DARP 族）。
- **缺口矿**：头部方案的配比在榜单上不可见（没人知道别人怎么混的）→ 系统性配比研究既是比赛优势也是 Claim C。

### 1.4 三词交叉产物

- 配比 × 挖掘 = **挖掘喂配比**：热点/位姿散布/夹爪统计成为权重来源，而不是拍脑袋 α；
- 配比 × 论文 = **Claim C**（配比律小研究）；
- 挖掘 × 论文 = **数据集审计**（首个公开 Unibot-v1 分析）；
- 三词共同指向：**清单从「点子列表」升级为「claim 组合」，训练从「统一混入」升级为「治理过的配比」，挖掘从「灵感」升级为「管道」——但执行次序不变：N9 证伪闸门 > N2 地板 > 一切能力堆叠。**

## 2. 本轮结论

MCM 层 = 「配比治理（N10：四轴 + E10 网格）+ Claim 折算（N11：A/B/C + 反向修剪）+ 挖掘管道（N12：8 簇 + episode 级热点）」，叠加在 SOfA 之上。优先级：**N9 > N2 > N8（押注，差异化已锚定）> N10（首提交不阻塞，二版增强）> N1+N7c > N12（燃料管道，成本≈0）> N3 > N4 > N7b > N5/N6**。一句话押注见产物区结尾。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 6 轮：创新点清单 v6（MCM：配比治理 × Claim 折算 × 挖掘管道）

> 检索日期 2027-01-01，全部当日核验：[官网](https://unibot.unitree.com) · [挑战赛页](https://unibot.unitree.com/challenges.html) · [提交模板](https://github.com/unitreerobotics/unibot_submission) · [数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [G1_Dex1_HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) · [UnifoLM-VLA-Base](https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base) · [UnifoLM-WMA-0-Base](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base) · 文献 arXiv:2403.16952 / 2305.10429 / 2407.01492 / 2606.18663 / 2307.14430 / 2210.11435 / 2408.16944 / 2509.01657 / 2606.09758 / 2612.19892。承接第 5 轮 SOfA（v5 清单）；本轮叠加 N10/N11/N12 + claim 反向修剪；冻结项维持冻结并新增两条。

## 0. 创新点清单（持续迭代；状态：NEW / DEEPEN / KEEP / PRUNE）

### N1（DEEPEN）Torso 系动作分解 + 事件触发底盘重定位
- 继承 v4/v5 全部（control_space=ee、torso 系不变量、事件触发 pivot、E2 kill-metric）。
- 本轮增量：**增广幅度由数据说话**——「随机站位偏移」的分布取 N12 实测初始位姿散布 σ_i，不再拍 5cm。

### N2（KEEP，地板）可信度工程：恒定延迟 + 动作良构
- 不变（chunk 摊销 T_a=8、CUDA Graph 固定步时、超时返回上帧×0.98、护栏中间件、Approach 2 端口分桶队列、恒定延迟 = 消融可比性前提）。

### N3（DEEPEN）步分最大化行为策略
- 继承 v4/v5（永不空转/时间盒/恢复、R2P 按类别重试参数化）。
- 本轮增量：N12 的**接触前停顿/抖动段统计**直接参数化回退子目标触发阈值（哪些任务在哪一阶段容易卡，用数据定阈值）。

### N4（DEEPEN）低成本基座路线：官方数据 + VLA-Base LoRA + WMA-0 增强
- 继承 v4/v5（LeRobot v3.0 管道 → LoRA SFT → 合成 ≤25% → 蒸馏小动作头保延迟 → 首版锁先发）。
- 本轮增量：**首版用「均匀 + 难度两段式」直接训，不被 E10 阻塞**；E10 结论只影响第二版。指令复述增广维持（1:≤3 + 原句 dropout）。
- 许可：VLA-Base CC BY-NC-SA 4.0 确认；WMA-0-Base 现 gated + 徽章/正文矛盾 → 注册时书面确认，备选 π0/OpenVLA 系。

### N5 / N6（KEEP）动作护栏层 / 五泛化场景对策映射
- 不变（含 N6 人为干扰场景的「重锚定冻结窗口」）。

### N7（KEEP）软基座补偿三层：审计 → 镇定 → 重锚定
- N7a 审计（E6）/N7b settle guard/N7c chunk 重锚定全部继承，E6/E8 闸门不变。

### N8（DEEPEN，**连续第 2 轮押注**）R2P 检索执行参数 + 会话内在线标定
- **动机**：继承 v5（未见物/位置泛化两大丢分项、权重冻结、k≈1–5 会话适应）。
- **与现有方案差异（本轮文献核实后锐化）**：检索-IL 一族（PriorDataAssisted arXiv:2210.11435、FlowRetrieval arXiv:2408.16944、Importance-Weights arXiv:2509.01657、DARP arXiv:2606.09758）检索的是**数据/样本**进训练或上下文；R2P 检索的是**标量执行参数**（w_c、τ_g、Δz、预抓取偏移、重试预算）注入护栏中间件——权重冻结、策略无关、失败模式温和；会话标定是 k≈1 测试期适应。这是 Claim A 的核心差异句。
- **燃料管道（N12）**：按簇参数先验——C1 插拔（Δz/侧向偏移/重试）、C5 小件分拣（w_c 精细）、C7 液体（倾倒时机），从对应簇 episodes 的夹爪/EE 统计提取。
- **推理轴配比**：检索温度 τ 纳入 E10 网格（与训练配比同一治理框架）。
- **kill-metric 不变**：E7 不优于全局均值参数 → 删。**风险不变**：开放词汇错配回退、检索合规性核对。

### N9（DEEPEN，战略元规则）校准型提交：预注册因子化消融
- 继承 v5（H1 重锚定 +≥5 步分 / H2 pivot HOLD 无 REJECTED / H3 护栏关闭→异常率上升）。
- 本轮升级：8 个因子任务改为**每簇一个代表**（覆盖全部机制族）：{PlugCharger(C1), StackBowls(C2), PlacePhotoFrame(C3), PackBag(C4), FruitSorting(C5), FoldTowel(C6), PourOutMedicine(C7), Unlock(C8)} 吃 2³ 组合。

### N10（NEW · 数据配比）MixGov：四轴配比治理
- **动机**：平均成功率计分 → 容量应流向「头部空间 × 可学性」最大的任务；任务尺寸近均匀（969–1.53k），数量轴杠杆小，难度轴才是主杠杆；四个来源（真实/合成/抖动/复述）各有独立旋钮。
- **与现有方案差异**：DoReMi/RegMix 优化 val loss；本方案优化与计分对齐的 min-task/avg 代理成功，且把推理期检索温度纳入同一治理框架（训练×推理双期配比）。
- **技术可行性**：权重公式 $w_i \propto n_i^{\alpha}(1-\hat{s}_i)^{\beta}$；代理 $\hat{s}_i$ 来自回放 + WMA-0 rollout（单 GPU 数小时/配置）；网格 ≤12 配置 × 3 seeds，rank-robust（平均秩）选择。
- **所需资源**：32k episodes 本地 + 单张 24–48GB GPU；无真机。
- **落地步骤**：E12 挖掘产出 ŝ_i/σ_i/热点 → E10 网格 → 若 min-task ≥3pt 立项精调，否则退回「均匀+两段式」→ 结论进 N4 第二版。
- **kill-metric**：E10 网格平坦（无配置稳定优于均匀）→ 砍掉 β/来源精调，只留两段式。
- **风险**：代理与真机脱钩 → 小网格 + rank-robust + 不阻塞首版。

### N11（NEW · 论文创新点）Claim 三角 + 反向修剪规则
- **动机**：榜单 Coming Soon、头部方案零公开信息（本轮检索证实）→ 首个公开分析位空缺；比赛技术点折算成 claim 才能区分「创新」与「工程」。
- **设计**：Claim A（方法）= 权重冻结适配栈（N8+N7c+会话标定）；Claim B（系统）= 软基座 + 可信度感知服务（N7+N2）；Claim C（基准/数据）= Unibot-v1 审计（E6+E12）+ 配比律小研究（E10）。反向修剪：清单项必须映射到 A/B/C，否则标「纯工程」进附录候选（N2/N5/N6 属地板，不冒充创新）。
- **所需资源**：≈0（治理规则）；写作时间盒 ≤10% 总工时，首提交前不动笔。
- **kill-metric**：E11 评审中无 claim 支撑且非地板者 → 附录候选/冻结。
- **风险**：论文导向挤占比赛 → 时间盒硬约束。

### N12（NEW · 创新点挖掘）Mining 管道（成本≈0，全离线）
- **动机**：把「找创新点」从灵感变成可复跑流程；本轮矿：32 任务名全集（HF 集合页）→ 8 簇。
- **产出四类**：①簇表（C1 插拔 3 / C2 堆叠排列 10 / C3 收纳悬挂 6 / C4 打包封口 4 / C5 分拣拾取 4 / C6 柔性物 2 / C7 液体传递 2 / C8 锁具 1）喂 N9 因子分配与 R2P 簇级先验；②episode 级热点（接触前停顿/抖动段）喂 N10 β 权重与 N3 阈值；③初始位姿散布 σ_i 喂 N1 增广幅度与 N10 抖动比；④按物体夹爪闭合统计喂 R2P θ 提取；另有双系 EE 残差（=E6）喂 N7 闸门。
- **kill-metric**：挖掘产物经 E8/E12 交叉验证无效（热点≠难点、σ_i 无关增广收益）→ 对应软信号降权为 0。
- **风险**：停顿≠难（可能是稳）→ 热点只作软权重，不做硬过滤。

### PRUNE（本轮）
- **新增冻结**：「任务条件化 adapter / 按指令切换双 LoRA」（单模型合规风险 + 配比可解）；「RegMix-D 式动态配比」（单机预算下降级为静态两段课程）。
- 维持冻结：IASN 演示压缩、HRT 独立实时调度、自建 10k 对抗数据集、π_base RL 双实现（脚本式预设站位失败后才立项）、WMA-0 物体移植合成（探索性）。

## 1. 核心伪代码（v5 SOfA 增量：离线挖掘管道 + 训练侧 MixSampler；推理主循环不变）

```
# ── 离线挖掘管道（N12，一次构建，CPU/单 GPU）──
for task_i in 32任务:                       # LeRobot v3.0，apache-2.0
    eps  ← load(task_i)
    ŝ_i  ← 回放成功率代理 ∪ WMA-0 rollout 代理
    H_i  ← {接触前停顿/抖动段}（速度阈值 + EE 残差窗口）
    σ_i  ← 初始位姿散布（首帧 base 系 EE 协方差）
    g(o) ← 按物体的夹爪闭合宽度/时刻统计      # → R2P 索引 θ(d)
resid ← ‖EE_base ∘ EE_torso⁻¹‖ 分布          # = E6 审计，N7 闸门

# ── 训练侧 MixSampler（N10，两段课程）──
w_i ← n_i^α · (1−ŝ_i)^β ; w_i ← normalize(w_i)
stage1（铺广度）: 采样配比 p(real)=1−ρ_s, p(synth)≤0.25,
                  p(jitter)=0.5（幅度~σ_i）, p(paraphrase)≤0.75（1:≤3）
stage2（攻热点）: w_i ·= 1[task_i ∈ hot(H)]^β2
E10 网格：{α∈{0,0.5}}×{β∈{0,1}}×{ρ_s∈{0,0.2}}×{jitter∈{0,0.5}} 取 ≤12 配置
         × 3 seeds → 按 (avg, min-task) 平均秩选择；min-task ≥3pt 才立项精调

# ── 推理主循环：与 v5 完全一致 ──
# on reset: θ_exec ← R2P.retrieve(instr, head_L)，τ 取自 E10 推理轴网格
# 每步: N1 torso 分解 → N7c 重锚定 → N2/N5/N8 护栏 → N1 事件触发 pivot → N8b 会话标定
```

## 2. 实验设计（E1–E12；E10–E12 为本轮新增，全部本地先行）

| 实验 | 内容 | 判据 |
|---|---|---|
| E10 配比网格（N10 kill-metric） | 代理模型 × ≤12 配置 × 3 seeds，逐任务代理成功率 | 最优混合 vs 均匀：min-task ≥3pt → 立项精调；平坦 → 退回均匀+两段式 |
| E11 claim 映射评审（N11） | 清单项 ↔ Claim A/B/C 逐项映射 | 无 claim 且非地板 → 附录候选/冻结 |
| E12 数据集审计（N12 产出，兼 Claim C 素材） | 8 簇表 + ŝ_i + σ_i + 夹爪统计 + E6 残差 | 汇成审计报告；热点/散布/统计进入 w_i 与 R2P 索引 |
| E1–E9 | 继承 v5：E1 接口基线 / E2 torso 消融 / E6 晃动审计 / E7 R2P A/B / E8 因子矩阵 / E9 probe 评审 / E3–E5 | 同 v5 |

## 3. 部署拓扑（推理侧不变，引自 v4/v5；训练侧新增离线层）

```
[离线层] 32任务挖掘(N12) → 配比权重(N10) → LoRA SFT(N4) → 蒸馏动作头
                                                       ↓
评测器 ──8765/8766/8767──> [端口进程 ×N]（reset/θ_session 隔离）
                                │ 并发队列（按端口分桶）
                                ▼
                     [共享推理后端 ×1]（VLA-LoRA，CUDA Graph，恒定节奏）
                                │
                     [护栏中间件]（限幅/NaN/夹爪守卫/重锚定/pivot 保持）
                                ▲
                     [R2P 索引（FAISS，簇级参数先验）+ 会话标定器]
```

## 4. 风险表（增量；继承 v4/v5 全部条目）

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| E10 代理指标与真机脱钩，网格结论不可迁移 | E10 | 网格 ≤12、3 seeds 平均秩、首版不被阻塞（均匀+两段式先发） |
| 复述/抖动增广过拟合模板分布 | E10/E7 | 复述 1:≤3 封顶 + 原句 dropout；抖动幅度取实测 σ_i |
| 挖掘热点标签噪声（停顿≠难） | E12/E8 | 热点只作软权重 β，不做硬过滤，E8 交叉验证 |
| 检索-IL 文献撞车（DARP arXiv:2606.09758 等） | 论文期 | Related Work 显式差异化（参数 vs 数据、权重冻结 vs 半参数、真机评测设定）；E7 消融支撑 |
| 论文导向挤占比赛时间 | 持续 | 写作时间盒 ≤10%，首提交前不动笔 |
| 继承：按任务切配置合规 / WMA-0 许可矛盾（现 gated）/ 开放词汇错配 / 重锚定震荡 / 搜索渠道轮测 | 同 v4/v5 | 同 v4/v5 表 |

## 5. 本轮最大风险 + 一句话押注

**三个词都把「训练与清单本身」变成被研究对象；最大风险是 E10 消耗 GPU 却产出与真机脱钩的结论——配比网格必须小步、rank-robust、且绝不阻塞首版先发（N4 首版用均匀+两段式）；其次最大风险仍是把未验证假设（pivot 接受度、计分规则、晃动量级）当事实堆叠——N9 闸门地位不因本轮任何新点而动摇。**

**一句话押注：本轮最值得押注仍是 N8——它现在是「Claim A 权重冻结适配栈」的主件：对 DARP/检索-IL 一族的差异化已锚定（检索参数而非检索数据）、燃料由 N12 挖掘管道按簇供给、检索温度 τ 与 N10 推理轴配比打通；N2 地板与 N9 闸门的执行次序不变。**
<!-- ARTIFACT:END -->