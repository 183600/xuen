# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U56（灵感词：技能学习 / 全身控制 / 技术路线图）

> 灵感驱动研究循环 · 第 4 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U55
> （任务模板标注「第 1 轮」，但状态文件显示 U55=第 3 轮；按连续性顺延为第 4 轮 / U56，迭代优先于推倒。）

## 本轮检索记录（全部检索于 2026-12-17；官方一手优先）

- **排行榜仍为遮罩（复检）**：`https://unibot.unitree.com/leaderboard.html` 重抓确认「即将发布 Coming Soon」遮罩仍在，源码注释原文 *the real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the overlay*；首页 `https://unibot.unitree.com/` 榜单区同样显示 Coming Soon。U55 纠偏继续有效：样例榜数字不可用作方法强弱依据；「榜首成功率不足 30%」仅按任务简报采信并单独标注。导航确认存在「运行记录 / Runs」页（`runs.html`，本轮未深抓）。
- **接口关键新确认（重抓 `https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md` 全文）**：
  - 动作目录精确标注：`action.pivot` 形状 `[7]`、dtype float32、**控制空间列 = shared**、描述 **"Lower-body / pivot target"**——动作侧存在下半身/全身目标通道；§3 明文 *Both modes must return the "shared" keys in the table*（shared 键 = `meta.token`、左右夹爪、`pivot`）。**因此「不碰全身」不是合法选项：每个 `get_action` 块都必须对 pivot 给出 7 维数值；U55 的『保守默认零向量』实为『未经探测的常数策略』。**
  - 观测目录确认 `observation.state.lower_body` 形状 `[15]`（Lower-body proprioception），可在 `obs_delta_indices` 声明后随 obs 发送。
  - 部署与信誉：评测跨 N 台机器随机顺序、每机一个固定端口，须从 8765 起暴露恰好 N 个端口；§6 逐条记录每次 `get_action` 的延迟与内容，结果可信度评估将结合延迟波动与动作统计规律（可能随成绩一并展示）。
  - 示例 `get_action` 片段只展示 token+单臂（注释为省略号），pivot/夹爪是否被 example_env 强制校验待本地复现验证（进入 I563 第 0 步）。
- **HuggingFace 全新全身数据集合**：`https://huggingface.co/collections/unitreerobotics` 显示 `UnifoLM_WBT_SMPL_Dataset V3.0`（2026-12 上旬更新，约 170 个 `G1_WBT_SMPL_*` 子集），内容为 G1 **行走/跨区域/蹲下/整理床铺/擦桌** 等全身遥操作任务（SMPL 人体动捕重定向；Brainco/Inspire/Dex1 多末端），如 `G1_WBT_SMPL_Brainco_Walk_To_Cabinet_Throw_Bottle_To_Trash_Close_Cabinet_Door`、`G1_WBT_SMPL_Brainco_Squat_To_Put_Takeout_Boxes_In_Storage`。与挑战赛 32 任务（桌面 `G1_Dex1_*`）解耦但共享 G1 机身——下半身/腰部行为先验的潜在来源。
- **Unitree 开源模型族**（`https://huggingface.co/models?author=unitreerobotics`，共 8 个）：
  - `UnifoLM-WMA-0-Base/-Dual`（2025-09 更新；官方卡确认 = **World-Model-Action 框架**：世界模型兼做 (a) 交互仿真引擎、(b) 预测未来交互以增强策略；**gated + CC BY-NC-SA 4.0**——参赛可用性需合规核查）；
  - `UnifoLM-VLA-Base` / `UnifoLM-VLA-Libero` / `UnifoLM-VLM-Base`(8B)（2026-03）；`UnifoLM-ER-1` / `UnifoLM-ER-Flow`(4B，2026-09-11)；
  - `UnifoLM-WLA-1.0-Base`（2026-09-28，**模型卡为空、定位未公开**；命名疑似全身/loco 相关，不可轻信，见 R557）。
- **技能学习 / 上下文模仿文献**（arXiv API 检索，2026-12-17）：
  - **OPTIC（arXiv 2612.16879）**：ICIL 线索跟随偏置的受控研究——训练对同时共享物体与位置线索时，被测策略 Spatial-follow 保持 93.7% 成功、**Object-follow 仅 1.7%**（几乎只跟位置不跟物体）；训练对改为只共享物体后 Object-follow 升至 34.2%。对 UniBot「位置泛化 × 未见物品」双维度是直接的设计警告。
  - **PHASE（arXiv 2612.24579）**：把记忆作为**感知上下文**——冻结辅助编码器把过去一次性写入紧凑缓存、当前帧读取以调制视觉 token；核心动机正是「同一视角在不同任务阶段需要不同动作」的 perceptual aliasing；单条 RGB 演示条件化把未见任务成功率 15.3%→66.9%，仅 +0.3% 可训参数。
  - **ICI-VLA（2609.07581）**：DTW 挖掘时空对齐微演示检索 + Target Action Masking；测试时策略固定；RoboTwin 2.0 60.4%。
  - **ContextFlow（2609.06852，ECCV 2026）**：in-context flow matching，perceiver 式多模态上下文压缩器（LIBERO 未见配置超 ICRT 35 点）。
  - **RA-VLA（2608.25585，ICML 2026）**：行为对齐检索 + 接地执行的免训练测试时适配。
  - **JEDI（2610.40356）**：演示压缩进 JEPA 潜槽支持 many-shot；**RoboKata（2612.11911）**：反事实配对训练使 WAM 忠实跟随演示；**JEV-WAM（2612.09104）**：跨具身 in-context 模仿的 EGO 中间表示。
  - **RoboTTT（2607.15275）**：8K 时间步上下文 + test-time-training fast weights，长程多阶段任务大幅提升——但在线梯度更新与 §6 延迟稳定性、合规性冲突，仅作启发不作基线。
- **全身控制文献**（arXiv API 检索，2026-12-17）：
  - **Σ-0（2612.18396）**：跨示教源（遥操作/穿戴动捕/公开数据）G1 灵巧全身操作；统一用「已达成几何」（head/root/wrist 位姿 + 指尖位置）而非控制器原生接口；固定一个 WBC 执行全部任务；混入人类演示后**未见物体成功率 8.3%→61.7%**。
  - **OnCue（2612.16075）**：**在固定 WBC 之上叠加独立手臂控制器**的部署时方法——用因果 joint-response 模型预测命令诱导的关节运动并从测量中扣除，避免手臂-身体冲突；另设本地稳定性筛。对「在官方底层全身后端之上发 ee/joint 命令」的接口语义有直接警示价值。
  - **Motion2Force（2612.12764）**：运动条件化的双手交互力增广（G1 推 57–130kg / 拉 73–168kg 训练后保持稳定）——无力矩实测下接触富阶段的离线力增广思想来源。
  - **Floating-Base Distillation（2612.19425）**：在无腿浮动基座模型上训练技能 RL（Mimic FBC 模仿 WBC 上身响应），仿真加速 1.7–2.7×（CPU）/ >4×（GPU），站立类任务需 Mimic 才迁移。
  - ExtendBFM（2612.26057）/ SeeBFM（2612.20633）/ SahlMap（2612.19342）/ SuperSafe（2612.22962）/ DynaFlow+（2612.22298）：行为基础模型（BFM）路线的全身控制雷达条目，暂不直接可用。
- **上轮同日材料继续有效**：32 份 `tasks_v2/*/info.json` 评分卡、`uni_calib` / `unitree_sim_isaaclab` 标定链、HF `UniBot-V1 Challenge Dataset`（本轮集合列表页再次确认该 collection 存在）。

## 直觉驱动

检索前我先问：三个灵感词在 U55 的 PACT 骨架上各自「戳」在哪里？

1. **「全身控制」戳的是接口事实，不是炫技**。`action.pivot` 是 shared 必返键、语义就是 Lower-body/pivot target——每个参赛者每块动作都已在「被迫回答」全身问题，U55 的答案是未经验证的零向量。同理 `lower_body[15]` 观测声明一行就能拿到。**全身控制对本赛题的第一性价值不在「会走路」，而在三层**：① 感知链正确性（头部相机装在躯干上，腰动则外参错——这可以在不发任何非零 pivot 的前提下兑现，纯增益）；② 恢复动作库扩容（移位重取景、站稳再发力）；③ workspace 扩展（叠毛巾的双臂跨度、远/低目标）。①必做，②③门控。
2. **「技能学习」戳的是数据结构与线索偏置**。技能是跨任务共享的学习单元（池化后 grasp 类片段 20–30×）；但 OPTIC 证明朴素演示条件化会学偏线索（object-follow 1.7%）。UniBot 恰好同时考位置泛化与未见物品——**技能库不能只做检索，必须做线索解耦**：物体/空间双通道条件化，由 ScoreTree 显式给出「该跟随哪个线索」的信号，训练配对按官方泛化矩阵做反事实构造。PHASE 则提示：视觉谓词也需要一次性写入的记忆缓存来对抗同视角异阶段混叠——这正好对应 human 干扰「撤销已完成步骤」的回归检测。
3. **「技术路线图」戳的是时间与裁剪**。想法已积累到 I551–I556 六大件，全部落地不现实；本轮产出是**门控路线图**：MVS 第 2 周冻结，每个可选组件标注准入门与 kill 条件；WMA-0 的 CC BY-NC-SA 与 WLA-1.0 的空卡把 license/来源合规推入 G0 关键路径。

## 承接与修剪（U55 → U56，深化而非推倒）

| U55 项 | U56 处置 | 理由 |
|---|---|---|
| I551 ScoreTree | **保留**，骨架并入 I561（技能 = 评分步骤对齐的选项） | 技能库直接以任务树叶节点为容器 |
| I552 PoseLedger | **保留 + 深化** → I562 WaistChain | 标定链必须升级为全身状态函数 |
| I553 AnchorChunk | **保留**；条件端升级为 I561 的解耦检索 | 检索条件化是 AnchorChunk 的自然插件 |
| I554 CheckTree | **保留 + 深化** → I565 PassCache（+G3 后 I564） | aliasing 与进度撤销需要记忆 |
| I555 PhaseMine | **保留**；范围并入 I561 跨任务池化 | 产出从「锚点」升级为「技能片段库」 |
| I556 ChunkGuard | **降级为工程基线**（G2 验收项，不再列为创新点） | 无新可创新面，保留延迟预算/多端口隔离/CertV11-PACT 日志 |
| U54 遗留附录（孪生/标签铸造/账本/CertV10） | **冻结** | 维持 U55 判定，不占预算 |

## 问题归纳（继承 U55 定义 169–177 与事实基础，本轮新增）

1. **pivot 是必答的全身问题**：shared 键要求每块返回 pivot[7]，官方无语义说明。零向量是隐式假设——若零=「保持当前下半身」则可行；若零=「回站姿」会在搬运中途打断接触。语义假设：H1 骨盆位姿 xyz+quat；H2 腰关节目标；H3 迈步指令；H0 被忽略。必须探测。
2. **lower_body[15] 是免费的全身观测**：构成未知（假设 A：12 腿 + 3 腰；假设 B：含基座 IMU/里程计分量）。若含腰关节，$T^{base}_{head}$ 是腰角函数——U55 标定链的固定外参在腰动时有系统性重投影偏差。官方 33k 演示含 torso/waist 状态（U55 已核对），可完全离线验证。
3. **同视角不同阶段的混叠**：评分步骤序列大量「抓起→放置→（人再打开）→再合上」；同一视野在不同阶段要求不同动作。CheckTree 有离散阶段状态，但视觉谓词无记忆；PHASE 证明一次性写入的缓存即可大幅缓解。
4. **位置泛化 × 未见物品同时考核**：OPTIC 证明朴素演示条件化系统性偏向「跟随位置、忽略物体」（object-follow 1.7%）。不做线索解耦的检索条件化，可能在未见物品场景灾难性失败。
5. **技能跨任务共享是数据杠杆**：按评分步骤模板池化，grasp/place/reach 类技能片段数是单任务统计的 20–30 倍；Hard 任务样本少但步骤分值相同，需技能级均衡与难度加权。
6. **许可证与来源合规进入关键路径**：WMA-0 gated + CC BY-NC-SA（参赛可用性待核查）；WLA-1.0 卡为空不可信。凡「用官方开源权重」的路线必须在 G0 完成合规检查，否则自训 backbone。

## 解法构想（U56 清单 I561–I567；每项含动机/差异/可行性/资源/步骤/风险）

**I561 SkillBank——分数对齐技能库 + 线索解耦检索条件化（深化 I551/I553/I555）**
- 动机：技能是跨任务共享的学习单元；评分步骤天然定义技能边界；池化把 grasp 等技能样本放大 20–30×，Hard 技能靠均衡采样与难度加权保步骤分。
- 差异：与 ICI-VLA/RA-VLA/ContextFlow 的检索条件化相比：① 技能容器由官方任务树给出（可审计、与步骤分同构）；② **线索解耦**——物体线索与空间线索分通道压缩注入，由 BT 显式给出跟随信号 $c_t$（操作对象步骤→obj，放置/插入目标步骤→spa）；③ 训练配对按官方泛化矩阵构造反事实（同技能：换位保物 / 换物保位 / 都换），对 OPTIC 偏置做针对性免疫；OpenSPM 的单演示锚点记忆是本设计在 $k{=}1$、无线索解耦下的退化特例。
- 可行性：数据全部来自 33k 演示 + info.json；检索器用冻结 DINOv3/CLIP 特征 + perceiver 式压缩（ContextFlow/ICI-VLA 证明该路线有效）；条件 token ≤ 4，延迟可控。资源：单机多卡数天（与 I553 训练共用管线）。
- 步骤：① 技能模板表（32 任务 × 评分步骤 → 技能字典去重，预计 25–40 个）；② PhaseMine 跨任务池化片段 + 多视角/刚体一致性过滤；③ 反事实配对生成；④ 检索器训练（DTW 对齐正样本，ICI-VLA 式）；⑤ 解耦条件接入 AnchorChunk 并做 OPTIC 式评测。
- 风险：检索拉错片段 → 错误抓取几何（R553）；缓解：线索信号来自树、反事实训练、执行前 CheckTree 验证、片段多样性约束。

**I562 WaistChain——全身状态感知的运动链（深化 I552）**
- 动机：若 lower_body 含腰关节，头部相机外参 $T^{base}_{head}$ 是腰角函数；`left/right_ee_pose_gripper_base` 已是 base 系（ee 命令不受影响），但头双目三角化与腕相机 eye-in-hand 链的一致性依赖当前躯干位姿；此外基座被人为碰撞时 lower_body/基座漂移是**免费的扰动检测器**（供 CheckTree 证据链）。
- 差异：官方标定 JSON 只给静态安装矩阵；本项把标定链升级为 $T^{base}_{head}(q_w)$ 的运行时复合，并给出「固定外参 vs 腰部复合」的重投影 A/B 判据——可完全离线在官方数据上先行验证，零动作风险。
- 可行性：数据集含 waist/torso 状态（U55 核对）；FK 用 pinocchio/urdfdom；验证成本一天内。
- 步骤：① 从数据集抽样解析 lower_body 字段语义（假设 A/B 判别）；② 两种链配置的重投影残差配对对比；③ 显著则运行时启用，否则保留固定链并记录不确定度膨胀；④ 基座漂移率纳入 CheckTree 扰动证据源。
- 风险：15 维语义猜错导致链更糟（R552）；缓解：离线验证后才上线、保留双配置、残差门控。

**I563 PivotProbe——全身通道语义考古与安全包络（本轮主攻）**
- 动机：pivot 是每块必返的 shared 键，不探测 = 盲写。产出三件套：语义判定（H0–H3）、安全包络、建立时间模型；全部在单任务不计分调试模式完成，零计分风险。
- 差异：无公开工作针对 UniBot 该接口做语义考古；OnCue 的教训（命令诱导运动污染反馈、手臂-身体冲突）直接转化为探针协议设计：小步长、慢速率、逐维解耦、等待建立、记录 §6 关心的动作统计规律。
- 可行性：需要真机调试权限（官方 profile 单任务不计分调试模式，U55 已确认存在）；协议有界（$\le|\mathcal P|(1+W)$ 块）。
- 步骤：① 第 0 步：本地 example_env 验证 pivot 键是否强制校验、缺省行为；② 零向量基线记录（对照组）；③ 逐维小步长探针（±δ 单维脉冲 + 零保持窗口，观测 lower_body/ee/夹爪响应与建立时间）；④ 语义假设检验（响应与 H1/H2/H3 的相关性）；⑤ 输出语义报告 + 安全包络 + 默认策略决策（零向量 / 姿态保持 / 恢复库启用）。
- 风险：误读语义造成不稳定性（R551）；缓解：δ 从极小值起、每条命令后等待 settle、异常立即回零、全程不计分、报告先评审再启用。

**I564 WBRecovery——门控启用的全身恢复动作（依赖 I563 通过 G3 门）**
- 动机：CheckTree 恢复库目前只有上肢动作；`reobserve` 若能配合移位/转体改变视角，遮挡类 unknown 的解决率会提高；接触富阶段（拉链、抽屉、插网线）先「站稳（骨盆/姿态锁定）」再发力可减少中途滑移（Motion2Force 的负载-稳定性结论佐证价值）。
- 差异：全身动作作为**恢复选项**而非主控制路径进入 Def 175 调度，每项恢复动作有耗时/成功率/风险估值；默认关闭，I563 通过后灰度开启；任何时刻可一键回退。
- 可行性：依赖 Probe 语义；实现仅为恢复库扩展 + 包络裁剪。
- 步骤：① 把 Probe 基元封装为 `reposition(Δ)` / `brace()` / `reframe(视角目标)`；② 恢复调度成本模型；③ 扰动回放集上对比开/关。
- 风险：恢复动作引发不稳或 §6 异常动作统计（R551/R555）；缓解：包络 + 灰度 + 回退。

**I565 PassCache——阶段通过态缓存与回归检测（深化 I554）**
- 动机：human 干扰会撤销已完成步骤（翻开叠好的毛巾、重开已关的盒/拉链、拿走叠碗/锁/网线）；「当前视野 vs 通过时刻视野」的比较是最便宜的回归检测；PHASE 证明一次性写入的记忆缓存即可解决同视角异阶段混叠。
- 差异：与 PHASE 的通用视觉缓存不同，本项缓存的是**谓词通过时刻的签名**（对象中心视觉嵌入 + 末端位姿 + 夹爪 + 位姿信念），且比较结果被三值判定吸收：签名距离超阈 → 该谓词降级为 unknown 重验，不直接判 fail（与 Def 174 无缝对接）。
- 可行性：每阶段一个向量签名，内存可忽略；比较毫秒级。
- 步骤：① 定义签名构成与距离；② human note 扰动回放集上测回归检测 P/R；③ 接入 Def 174 unknown 路径；④ 阈值 held-out 校准（假阳优先：假阳只代价一次重验，假阴损失步骤分）。
- 风险：背景/光照干扰触发误回归（R553 同源）；缓解：对象中心 crop、光照增广压缩签名方差。

**I566 SimPolish——接触富阶段的仿真精修（附录级，G4 门后才有资格）**
- 动机：拉链/插网线/拧瓶盖是步骤分洼地；官方有 Isaac Lab 仿真可造数据；Floating-Base Distillation 证明无腿训练可 2–4× 加速。
- 差异与克制：明确为附录——sim2real 与时间预算风险大；只针对 ≤3 个最差阶段；只有 G4 门前主线上没有更优算力用途才启动。
- 风险：R556。

**I567 RoadGate——门控路线图与 MVS 冻结（本轮流程产物，详见产物区第八节）**
- 动机：把 I551–I566 的依赖、算力、时间与 kill 条件显式化；MVS（最小可行提交 = 自训 flow/BC backbone + ScoreTree 三值验证 + ChunkGuard 延迟合规 + pivot 显式默认）在 G1 冻结，此后任何改动不得使 MVS 回归。
- 内容：G0–G5 六门 + fallback ladder L0–L4，每级独立可提交。

## 创新点清单总状态（持续迭代；迭代优先于推倒）

| ID | 名称 | 状态 | 来源轮 |
|---|---|---|---|
| I551 | ScoreTree 分数对齐任务树 | 保留（骨架并入 I561） | U55 |
| I552 | PoseLedger 位姿账本 | 保留（+I562 腰部链） | U55 |
| I553 | AnchorChunk 位姿锚定动作块 | 保留（+I561 条件端） | U55 |
| I554 | CheckTree 三值验证恢复树 | 保留（+I565/I564） | U55 |
| I555 | PhaseMine 阶段锚点挖掘 | 保留（并入 I561 池化） | U55 |
| I556 | ChunkGuard 块时钟运行时 | 降级为工程基线（G2 验收项） | U55 |
| I561 | SkillBank 技能库 + 线索解耦检索 | **新增·深化** | U56 |
| I562 | WaistChain 腰部感知链 | **新增·深化（纯增益）** | U56 |
| I563 | PivotProbe 全身通道语义考古 | **新增·本轮主攻** | U56 |
| I564 | WBRecovery 全身恢复动作 | 新增·门控（G3 后） | U56 |
| I565 | PassCache 通过态缓存 | 新增·深化 | U56 |
| I566 | SimPolish 仿真精修 | 新增·附录级（G4 后） | U56 |
| I567 | RoadGate 门控路线图 | 新增·流程 | U56 |
| I54x 附录（孪生/铸造厂/账本/CertV10） | 冻结 | U54/U55 |

## 本轮一句话押注

押注「**全身通道的双层利用：感知侧 WaistChain（I562，纯增益必做）+ 动作侧 PivotProbe→WBRecovery（I563/I564，门控启用）**」——pivot[7] 是每个参赛者每块动作都被迫作答、却几乎无人会系统刻画的必返键；把「未经探测的零向量」升级为「语义探测后的显式全身策略」，同时用免费的 lower_body 观测修好标定链并白捡一个人为扰动检测器，是当前差异化最大、下行风险最小的创新面。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 56. PACT-WB：全身通道语义化 × 技能库化线索解耦 × 门控路线图 · PivotProbe 全身通道语义考古 · WaistChain 腰部感知链 · WBRecovery 门控全身恢复 · SkillBank 线索解耦技能库 · PassCache 阶段通过态缓存 · SimPolish 附录级仿真精修 · RoadGate 门控路线图与 MVS 冻结

**动机**：U55 的 PACT 把官方评分卡变成块边界可验证/可恢复的锚点任务树，但留了两个「未经探测的默认」：① `action.pivot`[7] 这一 shared 必返键被填了零向量；② 标定链把头部相机外参当常数。本轮检索（2026-12-17）确认：官方 README 明确 `action.pivot` 语义为 **"Lower-body / pivot target"** 且两种控制空间都必须返回 shared 键——**「不碰全身」不是合法选项，每块动作都已被迫回答一个全身问题**；`observation.state.lower_body`[15] 可声明获取，而官方 33k 演示含 waist/torso 状态，可完全离线验证「腰动→外参动」假设。同时技能学习文献给出新证据：OPTIC 证明朴素演示条件化会学成「跟随位置、忽略物体」（object-follow 仅 1.7%），而 UniBot 恰好同时考位置泛化与未见物品；PHASE 证明「同视角异阶段」混叠值得用一次性写入的记忆缓存解决——对应 human 干扰撤销已完成步骤的回归检测。技术路线图灵感词则把上述全部装进带 kill 条件的门控计划：MVS 第 2 周冻结，WMA-0（gated + CC BY-NC-SA）与 WLA-1.0（空卡）把合规检查推入 G0。

**符号继承**：U55 定义 169–177（块时钟 $t_k$、评分卡 $J_\tau$、任务树 $\mathcal T_\tau$、标定链 $\mathcal K$、位姿信念 $\mathcal B_t$、抓握冻结 $T_E^O$、分块选项 $o$、三值判定 $\mathrm{Verdict}_\varphi$、恢复调度、PACT 账本）全部沿用。U56 新增：技能库 $\mathcal B$（注意与位姿信念 $\mathcal B_t$ 记号区分，后者保留下标）、线索信号 $c_t$、反事实配对 $P_{\text{obj}}/P_{\text{spa}}/P_{\varnothing}$、腰部链 $\mathcal K_{WB}(q)$、探针集 $\mathcal P$、安全包络 $E_p$、通过态签名 $\sigma_j$、门 $G$。

### 一、本轮检索事实 → 设计决定

| 事实（来源 · 检索日 2026-12-17） | 对设计的直接约束 | 对应组件 |
|---|---|---|
| `action.pivot`[7] 为 shared 必返键，语义 "Lower-body / pivot target"（README §3 目录与正文） | 每块必须显式决定 pivot 内容；零向量是未探测的常数策略；语义需考古（H0–H3） | I563 |
| `observation.state.lower_body`[15] 可经 obs_delta_indices 声明发送（README §2） | 免费全身观测：腰部 FK 复合 + 基座漂移扰动检测；需先判 15 维语义 | I562 |
| 排行榜仍为遮罩 + 随机样例背板（leaderboard.html 源码注释） | 不以样例榜数字做方法判断；「榜首<30%」仅按简报采信 | 研究纪律 |
| `UnifoLM_WBT_SMPL_Dataset V3.0`：G1 全身遥操作数据（行走/蹲下/跨区域，约 170 子集，2026-12 上旬） | 下半身/腰部行为先验的潜在预训源；末端异构（Brainco/Inspire）→ 仅用于 locomotion/waist 先验，不用于夹爪技能 | I562/I566 附录 |
| `UnifoLM-WMA-0`：官方世界模型-动作框架，**gated + CC BY-NC-SA 4.0**；`UnifoLM-WLA-1.0-Base` 模型卡为空 | 开源权重路线必须过 G0 合规；WLA-1.0 不可轻信；默认自训 backbone | I567/G0 |
| OPTIC：双线索共享配对 → object-follow 仅 1.7%；仅共享物体配对 → 34.2%（2612.16879） | 检索条件化必须做线索解耦 + 反事实配对；树显式给出跟随信号 | I561 |
| PHASE：同视角异阶段混叠；一次性写入缓存即可大幅缓解；单演示条件化 15.3%→66.9%（2612.24579） | 视觉谓词加「通过时刻签名」缓存做回归检测；演示条件化可行性强 | I565/I561 |
| ICI-VLA：DTW 时空对齐微演示检索 + 固定策略测试时适配（2609.07581）；ContextFlow：perceiver 式压缩（2609.06852） | 检索器与压缩器的具体构造参考；条件 token 预算 ≤4 | I561 |
| Σ-0：「已达成几何」跨示教源池化，未见物体 8.3%→61.7%（2612.18396） | 佐证几何化技能表示的跨任务池化价值 | I561 |
| OnCue：WBC 之上叠加手臂控制会手臂-身体冲突，需因果响应模型扣除（2612.16075） | PivotProbe 协议设计：小步长/等待建立/响应解耦；动作侧全身默认门控 | I563/I564 |
| Motion2Force：G1 推拉负载稳定性需全身协调（2612.12764） | 接触富阶段「先站稳再发力」的恢复动作动机 | I564 |
| Floating-Base Distillation：无腿仿真训练技能 RL 加速 2–4×（2612.19425） | SimPolish 的可行性与加速依据（附录级） | I566 |

### 二、U55 → U56 架构增量与依赖

```
感知侧（零动作风险，W1–W3 内完成）            动作侧（门控）
I562 WaistChain ──> PoseLedger(I552) ──> AnchorChunk(I553) <== 条件端 == I561 SkillBank
   │  │                    │                    ▲                        （解耦检索+反事实配对）
   │  └─ 基座漂移扰动证据 ──> CheckTree(I554) <== PassCache(I565) 回归检测
   │                          │
   └─ lower_body 语义判定 ──> I563 PivotProbe ──(G3 门：语义明 + 包络安全)──> I564 WBRecovery
                                 │（不通过）
                                 └──> pivot 显式默认（零向量/姿态保持）+ CertV11-PACT 审计

I567 RoadGate 横切全部组件：MVS(G1 冻结) → 主线(G2–G3) → 灰度(G4) → 提交(G5)
```

依赖规则：I562 不依赖任何动作权限，纯观测侧，**必做**；I564 只在 I563 产出明确语义与安全包络后启用；I561 依赖 I555 的池化片段与 I553 的条件接口；I565 只依赖签名定义，可先行。

### 三、形式化定义（U56 定义 178–183，继承 U55 定义 169–177）

**定义 178（技能库 SkillBank）**：技能库
$$\mathcal S=\big\{(\kappa,\Phi_\kappa,\mathcal A_\kappa,\mathcal E_\kappa,\mathcal M_\kappa,\rho_\kappa)\big\}_{\kappa=1}^{K},$$
其中技能 $\kappa$ 由 Def 170 任务树叶节点去重编译（预计 $K\in[25,40]$）；$\Phi_\kappa$ 为前置/后置谓词；$\mathcal A_\kappa$ 为锚点类型（object-frame / target-frame / relative-ee）；$\mathcal E_\kappa$ 为跨任务池化的演示片段库（片段 = 阶段子轨迹 + 端点锚点 + 对象中心裁剪特征 + DTW 关键帧）；$\mathcal M_\kappa$ 为对象属性元数据（刚体性/透明性/对称性/典型抓距）；$\rho_\kappa$ 为调试运行经验成功率。池化因子 $\lambda_\kappa=|\mathcal E_\kappa|\big/\max_\tau e_{\tau,\kappa}$ 度量跨任务放大（grasp 类预期 $\lambda\ge 20$）。

**定义 179（线索解耦检索与反事实配对）**：检索算子 $r_{\text{obj}}(I,o,\kappa,k)$ 按对象外观/类别特征返回 $\mathcal E_\kappa$ 子集，$r_{\text{spa}}(s,\kappa,k)$ 按空间布局/目标几何返回子集；树在每块边界给出跟随信号
$$c_t\in\{\text{obj},\text{spa}\}$$
（操作对象步骤 → obj；放置/插入目标步骤 → spa；两者皆敏感时取 obj 优先并双通道注入）。压缩器把 $\le k$ 条片段编码为 $\le 4$ 个 token 注入动作专家。反事实配对：对技能 $\kappa$ 构造三类训练对——同物异位 $P_{\text{obj}}$、同位异物 $P_{\text{spa}}$、异物异位 $P_{\varnothing}$——并在配对上监督「跟随 $c$ 所指线索才算成功」，使线索跟随由构造决定而非隐式偏置（依据：OPTIC 的配对结构实验，arXiv 2612.16879）。

**定义 180（腰部感知链）**：设 $q_w\subseteq$ lower_body[15]（语义假设 A：12 腿 + 3 腰；假设 B：含基座量测分量）。全身标定链
$$\mathcal K_{WB}(q)=\mathcal K\cup\big\{T^{base}_{head}(q_w)\big\},\qquad T^{base}_{head}(q_w)=T^{base}_{torso}(q_w)\,T^{torso}_{head}.$$
误差预算：$\|\Delta T^{base}_{head}\|\le\|J_w(q_w)\|\,\sigma_w+\varepsilon_{DH}$（$J_w$ 腰部雅可比、$\sigma_w$ 编码噪声、$\varepsilon_{DH}$ 安装/运动学误差）。启用判据（A/B 检验）：同一批含腰状态的数据帧上，腰部链相对固定链的头部重投影残差经配对检验显著（$p<0.01$）且效应量超噪声底，才在运行时启用；否则保留固定链并对位姿信念做不确定度膨胀。基座漂移检测：$\|\dot p^{base}\|$ 估计超阈产生扰动证据事件（供 Def 174 / 182）。

**定义 181（PivotProbe 协议）**：探针集
$$\mathcal P=\{(\text{dim }d,+\delta),(\text{dim }d,-\delta)\}_{d=1}^{7}\ \cup\ \{\text{组合小位姿}\},$$
每条探针 = 单块 pivot 命令 + 零保持窗口 $W$ 块；记录响应 $R(\pi)=\Delta q_w\cup\Delta p^{ee}\cup\Delta g$ 与建立时间 $\tau_s$。语义假设 $\mathcal H=\{H_1\ \text{骨盆位姿},\,H_2\ \text{腰关节目标},\,H_3\ \text{迈步指令},\,H_0\ \text{无效/被忽略}\}$，以响应模式相关性检验判定。安全包络 $E_p=(\delta_{\max},\dot\delta_{\max},\text{abort 条款})$：任一响应超包络或振荡立即中止并回退零向量。终止性：协议在 $\le|\mathcal P|(1+W)$ 块内终止（命题 55）。

**定义 182（阶段通过态缓存 PassCache）**：谓词 $\varphi_j$ 首次 pass 时缓存签名
$$\sigma_j=\big(z^{crop}_j,\ p^{ee}_j,\ \gamma_j,\ \hat T_j\big)$$
（对象中心视觉嵌入、末端位姿、夹爪开度、位姿信念）。其后每块边界计算 $d_j=d(\sigma_j,\sigma_{now})$；$d_j>\tau$ 时把 $\varphi_j$ 的 verdict 降级为 unknown 并进入重验路径（Def 174），**不直接判 fail**。签名以对象中心 crop 抑制背景/光照方差；$\tau$ 由 held-out 干扰集校准（假阳优先：假阳代价一次重验，假阴损失步骤分）。

**定义 183（门控路线图与 MVS）**：门 $G=(\text{name},\text{criterion},\text{deadline},\text{kill})$。MVS（最小可行提交）= 自训 flow/BC backbone + ScoreTree 三值验证 + ChunkGuard 延迟合规（pivot 显式默认 + 最小 obs 集 + CertV11-PACT 日志），在 G1 冻结，此后任何改动不得使 MVS 回归。可选组件准入门：WBRecovery ← G3（Probe 通过）；SimPolish ← G4；many-shot 检索 ← G2 延迟预算。fallback ladder：L0 base VLA（pivot 显式零）→ L1 +ScoreTree/CheckTree → L2 +PoseLedger/AnchorChunk → L3 +SkillBank 检索 → L4 +WBRecovery（灰度）；**每级独立可提交**。

### 四、正确性论证（命题 53–56）

**命题 53（腰部链误差预算）**：若腰角编码噪声有界 $\sigma_w$、安装/运动学误差有界 $\varepsilon_{DH}$，则腰部复合链的头部位姿误差不超过 $\|J_w(q_w)\|\sigma_w+\varepsilon_{DH}$；相应地三角化/重投影的系统偏差同阶缩减（相对固定链）。A/B 检验给出启用判据；若数据不支持（残差无显著差），固定链更稳健（少一个误差源，且把该残差计入位姿信念的不确定度膨胀）。∎

**命题 54（线索跟随的可控性——设计论证，经验支撑）**：OPTIC 的受控实验表明 ICIL 策略跟随哪条线索由训练配对的线索共现结构决定（双线索共享配对 → object-follow 1.7%；仅共享物体配对 → 34.2%）。据此，若 (i) 训练对按 Def 179 三类反事实配对构造，使「跟随 $c$ 所指线索」成为成功的必要条件，(ii) 测试时树显式提供 $c_t$，则线索跟随行为由构造决定而非隐式偏置。该命题是经验支持的论证而非定理，其成立性由实验 3 的 OPTIC 式评测直接度量（引用 arXiv 2612.16879）。∎

**命题 55（探针终止与安全）**：Def 181 协议每条探针有界（单块命令 + 固定窗口 $W$），异常即止，故在 $\le|\mathcal P|(1+W)$ 块内终止；若包络 $\delta_{\max}$ 选在基线记录的稳定响应范围内，探针引发不可逆状态改变的概率以调试运行的异常频率经验上界约束（全程不计分，风险仅限设备与时间）。∎

**命题 56（PassCache 检测的犯错率）**：设无回归时签名距离 $d$ 近似 sub-Gaussian$(\mu_0,s^2)$，回归使均值偏移 $\Delta$；阈值 $\tau=\mu_0+\kappa s$ 给出假阳率 $\le e^{-\kappa^2/2}$、检出率 $\ge 1-e^{-(\kappa-\Delta/s)^2/2}$。对象中心 crop 与光照增广压缩 $s$；$\kappa$ 由 held-out 校准，取假阳优先。假阳后果受控（一次重验），假阴后果严重（步骤分丢失），故不对称校准合理。∎

### 五、算法伪代码

```python
# ---------- I561: SkillBank 构建 + 反事实配对 ----------
def build_skillbank(demos, task_cards):
    templates = compile_skill_templates(task_cards)      # 32 任务 -> 技能字典（去重 25–40）
    clips = PhaseMine.mine(demos, templates)             # 跨任务池化：片段+端点锚点+对象crop特征
    clips = filter_clips(clips, reproj_max=δ1, rigid_max=δ2, manual_spot_check=True)
    for κ in templates:
        E[κ] = encode_exemplars(clips[κ])                # 冻结 DINOv3 特征 + DTW 关键帧
    pairs = counterfactual_pairs(clips)                  # (P_obj 换位保物, P_spa 换物保位, P_∅ 都换)
    retr = train_dual_retriever(pairs, compress_tokens=4, dtw_positives=True)  # r_obj / r_spa
    return SkillBank(skills=templates, exemplars=E, retriever=retr, meta=props(clips))

def counterfactual_pairs(clips):
    # 技能内配对：保证「跟随 c 所指线索」是成功的必要条件（Def 179 / 命题 54）
    for e_i, e_j in same_skill_pairs(clips):
        yield (e_i, e_j, cue='spa')   if same_object(e_i, e_j) and moved(e_i, e_j)
        yield (e_i, e_j, cue='obj')   if same_position(e_i, e_j) and diff_object(e_i, e_j)
        yield (e_i, e_j, cue='obj')   if diff_object(e_i, e_j) and diff_position(e_i, e_j)

# ---------- 运行时 tick（U55 PACT 之上的增量；仅列改动点） ----------
def U56_PACT_WB_tick(obs, ctx):
    x = ctx.adapter.map_obs(obs)                          # + lower_body[15] 已声明获取
    ctx.pose.update_chain_wb(x.lower_body, ctx.calib_wb)   # I562: T_base_head(q_w) 腰部复合（G2 判定后）
    if ctx.pose.base_drift(x): ctx.tree.inject_perturbation_evidence()
    verdicts = ctx.tree.evaluate_predicates(ctx.pose, x)
    verdicts = ctx.passcache.apply(verdicts, x)            # I565: 签名距离>τ -> 降级 unknown 重验
    if ctx.tree.needs_transition(verdicts): ctx.tree.tick(verdicts, ctx.budget)
    opt = ctx.tree.active_option()
    c = ctx.tree.cue_signal(opt)                           # I561: 'obj' | 'spa'
    ex = ctx.bank.retrieve(x, opt.skill, c, k=2)           # 解耦检索；压缩 <=4 token
    A = ctx.policy.generate_chunk(x, opt.skill, ctx.pose.residual(opt),
                                  exemplar_tokens=ex, prev_tail=ctx.prev_tail, T_a=ctx.T_a)
    A = ctx.guard.clip_envelope(A, x, opt)                 # 上肢包络（同 U55）
    A.pivot = ctx.pivot_policy(x, opt, verdicts)           # I563/I564: 显式全身决策（默认=探测后策略）
    ctx.prev_tail, ctx.ledger.append(A, verdicts, ex, c)   # CertV11-PACT: 记录线索信号与检索命中
    return ctx.adapter.to_action_dict(A, token=ctx.token, control_space=ctx.control_space)

# ---------- I563: PivotProbe（单任务不计分调试模式） ----------
def pivot_probe(env_debug):
    assert env_debug.nonscored
    baseline = record(env_debug, pivot=zeros(7), blocks=K)          # ② 对照
    report = {}
    for p in PROBE_STEPS:                                           # ③ 逐维 ±δ 单维脉冲
        r = record(env_debug, pivot=p, hold_window=W, arms_parked=True)
        if anomaly(r, envelope): abort_to_zero(); continue
        report[p] = (delta(r.lower_body), delta(r.ee_parked), settle_time(r))
    semantics = classify(report, hypotheses=[H1_pelvis, H2_waist, H3_step, H0_ignored])
    envelope = fit_envelope(report)                                  # δ_max, rate, abort 条款
    decision = enable_reposition_library(semantics, envelope)        # ⑤ 供 G3 门评审
    return ProbeReport(semantics, envelope, decision)                # 不通过 => pivot 显式零/姿态保持

# ---------- I562: 腰部链 A/B（完全离线，官方数据） ----------
def calib_ab_waist(dataset_sample):
    q_w = parse_lowerbody(dataset_sample)                 # 假设 A(12+3) vs B 判别
    r_fix = reprojection_residual(dataset_sample, chain=FIXED_HEAD)
    r_wb  = reprojection_residual(dataset_sample, chain=WAIST_COMPOSED(q_w))
    use_wb = paired_test(r_fix, r_wb).significant(p<0.01) and effect(r_wb, r_fix) > noise_floor
    return WAIST_COMPOSED(q_w) if use_wb else FIXED_HEAD(with_inflated_uncertainty)

# ---------- I567: 门控 runner（路线图即代码） ----------
GATES = [G0_interface_license, G1_mvs_freeze, G2_tree_pose_probe, G3_bank_chunk_checktree,
         G4_real_debug_wb_gray, G5_submit_freeze]
for G in GATES:
    if not G.criterion_met(): G.run_kill()   # kill: 回退上一级 ladder 配置，不阻塞提交
```

### 六、复杂度与运行时预算

| 模块 | 复杂度/开销 | 说明 |
|---|---|---|
| WaistChain 复合 | O(FK)，微秒级/块 | 腰部 FK 矩阵乘；失败回退固定链 |
| 基座漂移检测 | O(1) 差分 | 阈值触发证据事件 |
| SkillBank 检索 | ANN top-k over ≤10⁴ 片段，毫秒级 | 每块一次、仅活动技能；缓存非活动 |
| 上下文压缩 | ≤4 token，O(1) 相对主干 | perceiver 式压缩器一次性预训练 |
| PassCache | O(K_阶段·d) 毫秒级 | 签名比较 + 距离阈值 |
| PivotProbe | 一次性，≤|P|(1+W) 块 | 仅调试模式；产出报告后零运行时开销 |
| WBRecovery | 与恢复动作同阶 | 仅 G3 通过后灰度启用 |
| CertV11-PACT 增量 | 每块多记 2 字段（cue、检索命中） | 异步落盘 |

`get_action` 热路径增量 ≈ 检索 + 签名比较 + 腰部 FK，均为毫秒级；p95 延迟预算不因 I561–I565 改变（I564 的恢复动作在块边界执行，受同一包络裁剪）。

### 七、实验设计（离线优先，真机调试其次，计分最后）

1. **WaistChain A/B（完全离线）**：官方数据抽样 n≥500 episodes（含 waist 状态）；对比固定链 vs 腰部链的头部重投影残差（配对检验 + 效应量）；同时判别 lower_body 语义假设 A/B。产出：运行时链配置决策 + 不确定度膨胀参数。
2. **PivotProbe 报告（调试模式）**：语义分类置信度、逐维响应幅度、建立时间 $\tau_s$ 分布、包络拟合、异常频率；第 0 步本地 example_env 验证 pivot 键校验行为。产出：G3 门的 go/no-go 材料。
3. **SkillBank 与线索跟随（OPTIC 式评测）**：技能表统计（K、$\lambda_\kappa$ 池化因子）；检索 top-k 命中率；**用官方数据构造反事实评测对**（同技能换位/换物），报告 object-follow 与 spatial-follow 率——直接度量命题 54。
4. **AnchorChunk + SkillBank 消融**：{base, +朴素检索, +线索解耦检索, +技能条件} × {seen 物体, 位置移动, 未见物体} 三split；指标：成功率、步骤分、块末锚点残差。假设：未见物品 split 上朴素检索 ≤ 解耦检索（OPTIC 偏置复现→被免疫），长程任务 +5~10 成功率点（以真实运行实测为准，不虚构）。
5. **PassCache 回归检测**：按 human_* 说明构造扰动回放集（翻开毛巾、重开盒/拉链、拿走叠碗/锁/网线）+ 干扰物/光照对照集；报告检出率/假阳率/阈值曲线（命题 56 校准）。
6. **门控运行**：G0–G5 按第八节执行；每门产出量化判据与 kill 记录进 CertV11-PACT 账本。

### 八、门控路线图 G0–G5（技术路线图 · 本轮主产物）

| 周 | 门 | 内容 | 通过判据（量化） | kill 条件 |
|---|---|---|---|---|
| W1 | **G0** | 接口复现（example_env/run_client 全绿）；license/来源合规核查（WMA-0 CC BY-NC-SA、WLA-1.0 空卡 → 默认自训 backbone）；数据管线（32 子集 AV1 批解码）；lower_body 语义离线解析（I562 第①步）；backbone 训练启动 | example_env 无 ACTION REJECTED；数据全量可读；腰部假设初判 | 接口无法复现 → 暂停一切，只保 baseline 排查 |
| W2 | **G1** | **MVS 冻结**；PhaseMine v0；自建离线回放评测器（用官方演示重演做 sanity） | MVS 在 3 个 Easy 任务回放成功率 ≥ 官方演示重演可行水平（自建评测器口径） | baseline 训不动 → 降级 ACT 小模型 |
| W3 | **G2** | ScoreTree 全 32 任务；PoseLedger v0（含 I562 判定结果）；**PivotProbe 执行**（调试模式）；SkillBank v0；many-shot 检索延迟预算判定 | 树覆盖 32/32；Probe 报告产出；p95 延迟合规（README §6 口径） | Probe 不安全/语义不可判 → WB 动作侧**永久关闭**，pivot 固定显式默认 |
| W4 | **G3** | AnchorChunk+SkillBank 训练与消融（实验 3/4）；CheckTree v0 + PassCache（实验 5） | 消融主线相对 base 提升 ≥3 步骤分（自建评测）；线索跟随评测支持命题 54 | 无提升 → 回退 L2 配置（base+CheckTree）提交 |
| W5 | **G4** | （若可）单任务不计分真机调试：扰动压力测试、**WB 灰度判定**（I564 启用/关闭）、SimPolish go/no-go | 扰动回放集上 CheckTree 收益为正；WB 灰度无不稳事件 | 真机不可用 → 全部结论带不确定度标注；SimPolish 取消 |
| W6 | **G5** | 提交冻结：N 端口部署（8765..8765+N−1，每端口独立状态）、CertV11-PACT 全量、p95/p50、动作统计检查（§6） | run_client N 端口全绿；§6 指标达标 | — |
| W7–8 | 迭代 | 最差 5 任务（步骤分洼地）的谓词/锚点/技能迭代；最终提交 | 步骤分单调改进 | 任何回退 → 最近绿配置（ladder L0–L4 逐级） |

**资源预算（相对量）**：主干训练 ~数十 GPU·天（多任务 flow/BC，LoRA 起步）；PhaseMine 离线 ~18M 帧批解码（多进程数天）；检索器/压缩器 ~数 GPU·天；Probe + 调试真机时间集中在 W3/W5。所有可选组件的算力准入由对应门把守，主线（L0–L2）永远优先。

### 九、风险登记 R551–R558（继承 U55 R536–R550）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R551 pivot 语义误读 → 不稳定/§6 异常动作统计 | 信誉分与设备安全 | 中 | 探针小步长+等待建立+异常即回零；全程不计分；报告先评审再启用；任何时刻可回退显式零 |
| R552 lower_body 15 维语义猜错（假设 A/B） | 腰部链反而更糟 | 中 | 完全离线 A/B 验证后才上线；保留双配置；残差门控与不确定度膨胀 |
| R553 检索拉错片段/线索偏置残留（OPTIC 陷阱） | 错误抓取几何、未见物品灾难 | 中高 | 树给线索信号 + 反事实配对 + OPTIC 式评测前置 + 执行前 CheckTree 验证 + 片段多样性 |
| R554 license/合规（WMA-0 CC BY-NC-SA、WLA-1.0 空卡、单模型限制 R547 延续） | 提交无效或违规 | 中 | G0 逐项核查；默认自训 backbone；模块化全部封装在单 Policy 类内 |
| R555 WB 恢复动作触发 §6 动作统计异常或延迟尖峰 | 信誉分 | 中 | 包络裁剪 + 灰度 + 恢复动作计入延迟预算 + 一键回退 |
| R556 SimPolish sim2real 失败/时间黑洞 | 算力浪费 | 高（若启动） | 附录级定位；G4 门把守；只针对 ≤3 个最差阶段；默认不做 |
| R557 WLA-1.0 等未文档化权重的来源不可信 | 错误基础导致连锁浪费 | 中 | 不在无模型卡/无论文证据的权重上构建；以官方 33k 演示自训为主 |
| R558 全身数据（WBT_SMPL）末端异构（Brainco/Inspire vs Dex1） | 负迁移 | 中 | 仅用于 locomotion/waist 先验与 kinematics 预训，不用于夹爪技能；消融验证迁移收益 |

**风险累计链**：U47→…→U54（孪生自证 R535，已冻结）→ U55（位姿假确定 R550，仍为最大单点风险）→ **U56（R551–R558 为增量；主线最大风险仍为 R550，I562/I565 通过更多独立证据源轻微降低其概率）**。

**与最相关工作的差异定位（本轮新增）**：
- **vs ICI-VLA/RA-VLA/ContextFlow**：它们检索「与当前子任务对齐的演示」但让策略自己决定跟随什么；U56 由官方任务树显式给出线索信号并做反事实配对训练（对 OPTIC 偏置的针对性免疫），且技能容器与评分步骤分同构。
- **vs PHASE**：PHASE 的记忆服务于动作生成上下文；U565 的签名缓存服务于**验证与回归检测**（通过态 vs 当前态），用途与生命周期不同，可组合。
- **vs Σ-0**：Σ-0 用「已达成几何」池化跨源示教；U561 池化的对象是**官方 32 任务自己的演示**，几何表示沿用 U55 的标定链 + 抓握锚定（无指尖、末端夹爪），不引入新示教源。
- **vs OnCue**：OnCue 在固定 WBC 之上叠加手臂控制器并扣除命令诱导运动；U56 面向的接口已把全身后端抽象掉（只暴露 pivot/lower_body），故 OnCue 的冲突问题转化为**探针协议设计**而非运行时补偿。
- **vs UnifoLM-WMA-0**：官方世界模型路线是「世界模型做仿真引擎/策略增强」；受 license 与时间约束仅作技术雷达，不进主线；若合规且 G4 后有余力，可作为 SimPolish 的替代仿真器评估。

**一句话押注**：押注「**全身通道的双层利用（WaistChain 感知侧必做 + PivotProbe→WBRecovery 动作侧门控）**」——pivot[7] 是每个参赛者每块动作都被迫作答、却几乎无人会系统刻画的必返键；把「未经探测的零向量」升级为「语义探测后的显式全身策略」，同时用免费的 lower_body 观测修好标定链并白捡一个人为扰动检测器，是当前差异化最大、下行风险最小的创新面；技能侧的线索解耦（I561）是对「位置泛化 × 未见物品」双考题的直接免疫，作为第二押注。
<!-- ARTIFACT:END -->
