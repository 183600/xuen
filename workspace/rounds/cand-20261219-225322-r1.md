<!-- IDEA:START -->
# IDEA — 第 4 轮研究日志（2026-12-19）

**本轮灵感词**：移动操作 × 域随机化 × 动作分块

**范围**：宇树 **UniBot World Challenge**（unibot.unitree.com）。本轮在 v3 主线上深化，不推倒重来；所有外部信息检索/复核日期均为 **2026-12-19**。

## 0. 本轮检索过程与证据强度

1. 重查官网 Leaderboard/Runs，截至 2026-12-19 仍为 **Coming Soon**（https://unibot.unitree.com/leaderboard ，检索 2026-12-19）。直连 `leaderboard_data.json` 仍被 WAF 拦截；`r.jina.ai` 可读版本带 `generated_from: gen_leaderboard.py`、页面时间戳 **2026-10-08**，8 个模型及其逐任务分数是**占位/合成预览**（如各任务步骤分近似 `k_model × success_rate`，斜率约 1.31–1.36），不是真实榜单，也不能代表真实参赛队（https://unibot.unitree.com/leaderboard_data.json ，检索 2026-12-19）。
2. TabTabTab 2026-12-18 现场复盘（https://tabtabtab.ai/blog/unibot-challenge ，检索 2026-12-19 重访被限流/500；沿用上轮成功抓取的正文）：自报现场 31.6% 成功率、52.1 进度分，仍是唯一可用的第一手真机证据，但属**第三方自报**而非官方榜单。注意：用户前提“榜首成功率也不到 30%”只对**占位预览 JSON**成立；真实第三方真机自报已超过 30%，不能把它当官方榜首。
3. 新核实 32 个数据集仓库与统计：HF collection 共 32 个 `G1_Dex1_*` 仓库（https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ，检索 2026-12-19）；逐一读取 32 个 `meta/tasks.parquet`，**全部 32 任务均含 5 条以 `@` 连接的语言同义改述**；逐一读取 32 个 `meta/stats.json` 的 `action.pivot` 统计（以 HangCup 仓库 `meta/stats.json` 为例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/stats.json ，检索 2026-12-19）。
4. 复核提交接口：README 339 行、最近提交仍为 **2026-08-21**（version 2），`action_chunk_size`、`obs_delta_indices`、`image_resize`、`meta.token`、关节/EE 双控制空间与每端口状态隔离未变（https://github.com/unitreerobotics/unibot_submission ，检索 2026-12-19）。
5. 检索模型与 2026 年新论文：UnifoLM-WLA GitHub（https://github.com/unitreerobotics/unifolm-wla ，检索 2026-12-19）；动作分块/开环闭环、域随机化/视角增强、移动操作/全身 VLA 的 arXiv 论文若干（见下与 ARTIFACT 来源表）。

## 1. 三个灵感词的核实结论

### 1.1 移动操作：官方 32 任务其实是桌面操作，只有“身高/腰”微移动

- 对 32 个任务的 `action.pivot`（7 维，`vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height`）统计显示：
  - `vx/vy` 均值在所有任务≈0，std 最多 0.001–0.003，仅偶发离群尖峰（如 OrganizeBookshelf min/max -0.201/+0.204，但 std≈0.001；ZipUp、OrganizeTools 等也有稀有尖峰）→ **演示中真正的底座平移近乎不存在，且这些尖峰更像遥操作/初始化瞬态**。
  - `angle_z` std 0.001–0.012，但多数任务 min/max 到 ±0.8 的稀有极端值（同样像瞬态/回正，不是持续移动）。
  - `pivot_3/pivot_5` 除 OrganizeTools（`pivot_3` mean≈-0.013、std≈0.147、范围 -0.516..0.569）外几乎恒为 0；`pivot_4` 大多数任务恒为 **0.15**，FoldTowel 均值 0.12/std 0.06、StorePaddle 0.113/std 0.065、OrganizeTools 0.214/std 0.118（范围 0..0.627）。
  - `height` 均值 0.727–0.740，最低帧 0.608–0.740（PickOutBatteries 最低 0.608、PaperCupStacking 0.626、OrganizeTools 0.629、Unlock 0.640……），即演示中真实用到的垂直微移动约 **13 cm**。
- **结论 1（安全）**：`action.pivot` 全零不是中性动作：height=0 与演示 0.74m 相差约 0.74m；pivot_4=0 与多数任务恒定 0.15 也偏离明显。C0 必须做**每任务截尾中位数先验 + 残差限幅**（见 ARTIFACT §2.1）。
- **结论 2（方向）**：把“主动移动底座/步行操作”作为主线是 OOD 且没有数据支持；官方协议也只暴露 `action.pivot` 7 维，不含独立底盘控制。移动操作在本赛道的正确落点是 **每任务 height/waist 微移动先验与少量闭环调整**（C13，P2 观察），主押注不押“移动底座”。
- **模型旁证**：UnifoLM-WLA-1.0 虽覆盖 64 个桌面+全身操作任务、约 2500h 真机数据并支持 LoRA/action expert 微调（https://github.com/unitreerobotics/unifolm-wla ，检索 2026-12-19），且其开源数据清单包含 UniBot-V1 Challenge Dataset；但官方挑战演示本身没有底座平移，不能据此假定全身能力可直接迁移到本 32 任务。

### 1.2 域随机化：优先“保持动作标签不变”的真实数据增强 + 语言改述；警惕破坏任务语义的颜色增强

- **现成语言随机化**：全部 32 个任务的 `meta/tasks.parquet` 都含 5 条同义指令（如 ReversePlates/ArrangePlates “按红、绿、蓝顺序……”；FruitSorting “按颜色匹配盘子”；StackBowls “按红绿蓝顺序叠碗”）（https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/tasks.parquet ，检索 2026-12-19）。可直接把 5 条改述混入训练和 prompt 模板集，做语言域随机化，成本最低、标签天然保持。
- **视角/相机增强有强旁证**：
  - The Moving Eye（arXiv:2607.02322，2026-07-02，检索 2026-12-19）：固定相机基线 ID 测试 85%→移动相机 OOD 43%；Moving:Multi-Fixed=1:3 混合后移动测试 89.0%（全 Moving 54.8%、全 Multi-Fixed 80.5%）。说明“相机-底座解耦”的视角多样性对空间泛化关键；但实验对象是 SO-101 + 移动环境相机，非 UniBot 直接证据。
  - MobileVISTA（arXiv:2610.07511，2026-10-05，检索 2026-12-19）：对底座位姿偏移做联合视觉增强 + 动作重定向（retargeting）；真实 Galaxea R1 Pro 在 15cm 随机底座位姿下 Book Stacking 抓取 17/25、叠放 13/25，基线≤2/25；说明“位姿随机化必须同步重算动作标签”，否则不是标签保持增强。
  - VersaCamVLA（arXiv:2610.12451，2026-10-08，检索 2026-12-19）：相机位姿扰动下 π0.5 掉 16.0pp，而该方法只掉 0.8pp；AnyCamVLA（arXiv:2603.05868，2026-03-06，检索 2026-12-19）做零样本测试时视角适配；GenSplat（arXiv:2603.29192，2026-03-31，检索 2026-12-19）报告相对提升 +6.7%/+8.9%/+13.3%；MOVE（arXiv:2512.04813，2025-12-04，检索 2026-12-19）显示被动运动视角数据在空间泛化上显著优于静态。
  - INVAR（arXiv:2612.23888，2026-12-15）与 RoboRAS（arXiv:2612.12589，2026-12-08，检索 2026-12-19）提供 sim-to-real 的随机化不变表征/校准思路；但 UniBot 只有真机数据，**仿真回放已被 TabTabTab 证明没有迁移**，因此只借思路，不做仿真数据主线。
- **重要约束（标签语义）**：任务中含颜色顺序/匹配语义：ArrangePlates（红绿蓝顺序）、ColorArrangement（红绿黄顺序）、FruitSorting（水果与同色盘子匹配）、StackBowls（红绿蓝叠放顺序）。对这些任务**不能做任意色相随机化/颜色交换**，否则改变任务定义和动作标签；颜色增强只允许用于不依赖颜色语义的任务（如外观/背景/光照/纹理），并建立任务感知的白名单。
- **TabTabTab 证据**：真机现场“换块颜色、移动起始位置”帮助大，相机位置/FOV 是仿真-真机视觉差距约一半来源；与上述视角增强方向一致，但要先做真机预检（相机参数/图像相似度）再做训练增强。

### 1.3 动作分块：外部 `T_a` 固定，创新应放在“有状态接缝一致 + 计划缓存 + 批处理调度”

- 协议事实：`action_chunk_size` 是元数据固定值，返回数组长度固定，返回动作必须带 `meta.token`，端口状态隔离；参考 `ACTION_CHUNK_SIZE=8`，`obs_delta_indices` 支持非连续长历史（如 `[-10,-5,-2,0]`）（https://github.com/unitreerobotics/unibot_submission/blob/main/example_policy.py ，检索 2026-12-19）。
- 新证据：
  - Revisiting Open-Loop Execution（arXiv:2608.15938，2026-08-16，检索 2026-12-19）：长上下文下闭环/反应式策略可优于开环 chunk，chunk 长度与观测历史需联合设计。
  - REMAC（ICLR 2026，https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf ，检索 2026-12-19）：异步推理下 chunk 内部不一致，用 masked action chunking + prefix-preserved sampling 保持连续性且不增延迟。
  - DirectAct（arXiv:2612.29037，2026-12-17，检索 2026-12-19）：action expert 可直接预测 action chunk，减少去噪步数→降延迟方向；DASH（arXiv:2611.11854，2026-11-09，检索 2026-12-19）：解耦异步动作头做延迟无关的 humanoid 操作缩放；CoLa-WAM（arXiv:2612.26488，2026-12-16）用紧凑潜变量做实时 world-action model；Spec-WAM（arXiv:2612.29141，2026-12-17）投机推理加速 WAM。
  - 批处理服务：Action Chunk Scheduling for Batched Robot Policy Serving（arXiv:2608.00337，2026-07-31，检索 2026-12-19）说明多机器人不同 chunk 消费率下需要调度；对应现场 N≈8 端口共享推理。
  - UAD（arXiv:2609.37772，2026-09-29）、DREAM-Chunk（arXiv:2606.18589，2026-06-17，检索 2026-12-19）分别覆盖紧急动作优先去噪与测试时 chunk 选择；L 级真实延迟下，任何额外重模型调用都需对照延迟收益。
- **落到本赛道的动作分块**：不改协议、不动态改 `action_chunk_size`；在服务端内部实现（1）**每端口状态化的接缝一致性**：用上一块已执行尾部动作约束/混合新块前 m 步，降低块边界抖动与安全风险；（2）**计划缓存 K=2**：缓存 2 个 chunk 长度的计划，每次仍取最新 obs 做门控，未触发重规划就直接返回缓存尾部以basket降延迟；（3）**长历史观测**：利用 `obs_delta_indices` 的非连续历史减少对开环 chunk 的依赖；（4）**N 端口批处理调度**：按 chunk 到期时间/紧急度聚合推理。按任务动态性（如 ConveyorSorting 输送带）主要通过内部重规划门控/缓存策略体现，不能改变对外 chunk 长度。

## 2. 对 v3 判断的冲击与修正

| v3 判断 | 本轮新证据 | v4 修正 |
| --- | --- | --- |
| 官方榜 Coming Soon，预览 JSON 是占位 | 复核仍 Coming Soon；占位 8 模型 step score≈k×success_rate；真实第一手仅 TabTabTab 31.6%/52.1 | 维持并更醒目：不可把占位模型当真实榜；所有“top 方法”分析只能以 TabTabTab 等第三方证据为限 |
| 主押注：子任务 prompt + 监控 + 延迟服务 | 32 任务均有 5 条语言改述；接口与 1s 延迟不变 | **保留主押注**；把 5 条同义改述纳入 C1/C4，把 `T_a` 固定下的接缝一致/缓存/批处理纳入 C2/C5 |
| C4 相机鲁棒性+真实数据变异（P1） | 视角/位姿增强多篇强证据；颜色顺序任务不能乱改色 | 升级为可执行配方：真实数据、标签保持、任务白名单视角/外观/语言增强；颜色随机化按任务禁用；仿真数据不做主线 |
| C5 闭环 chunk/信任视界（P1） | REMAC/开环闭环/DASH 等支持“块边界一致性+异步调度” | 深化为 **C5 有状态接缝一致动作分块**；外部 `T_a` 固定，内部做拼接/历史/缓存；与 C2 共享服务实现 |
| C2 延迟服务（P0） | 8 端口现场；chunk 批处理调度证据 | 增补 N 端口微批调度、每端口独立状态与 `reset()` 清空、fresh-obs 门控 |
| C0 pivot 适配（P0） | 32 任务 pivot 统计：底座≈0、height 0.608–0.74、pivot_4 任务间不同 | **升级为每任务截尾中位数先验+残差限幅**，全零输出必须淘汰；初始化/异常回退不能回零 |
| 移动操作作为方向 | 官方数据没有底座平移；仅 height/waist 微移动；无 demo 支持行走 | **不作为主押注**；新增 C13（P2）身高/腰微移动先验消融；底座行走列入 Cut |
| C9 模型族匹配（P1） | UnifoLM-WLA-1.0：6B、64 任务、Apache-2.0 标注、含 UniBot 数据、支持 LoRA/action expert | 增加 UnifoLM-WLA-1.0 LoRA 作为候选；需核许可证/下载/延迟，不假定其全身能力直接可用 |
| 仿真回放不迁移 | 维持；新论文 sim DR 只作思路 | 仿真只做离线概念验证，主数据始终为官方真机 + 标签保持增强 |

## 3. 清单继承、合并与修剪（v4）

- **P0（MVP 必做，继承并深化）**
  - **C0 协议/CI/pivot 适配**：握手、token、固定 `T_a`、N 端口隔离、异常重连；**新增每任务 pivot 截尾中位数先验 + 限幅**（禁止 zeros 回退）。
  - **C1 子任务语法 + 轻量编排**：共享评分步子任务模板；**32 任务 5 条语言改述**混入 prompt/训练；与评分步对齐。
  - **C2 延迟感知服务 + 计划缓存**：fresh-obs 门控、K=2 计划缓存、N 端口微批调度、延迟/动作日志。
  - **C3 进度/完成度监控 + 防卡死**：规则/轻量同模型头；子任务切换与卡住重规划。
- **P1（有证据，做 100-ep 配对 A/B）**
  - **C4 标签保持的真实域随机化 + 相机鲁棒性**：5 条语言改述、相机/视角/FOV/缩放/压缩、外观/纹理/背景；颜色增强按任务白名单禁用；相机预检与异常处置。
  - **C5 有状态接缝一致动作分块**：上一块已执行尾部→新块前 m 步 alpha 混合/条件化；`obs_delta_indices` 长历史；内部计划 H；不改变对外 `T_a`。
  - **C6 进度辅助目标 + 双指标评测**：100-ep 冻结配对基准；成功率主、进度分次；记录 seam jerk/动作饱和/有效运动时间。
  - **C9 模型族/动作空间匹配**：按预训练选 joint/EE；候选包括 Pi0.5 基线与 UnifoLM-WLA-1.0 6B LoRA（先核许可证与延迟）。
- **P2（保留观察，先不投入主资源）**
  - **C7 verifier/固定 N BoN**（延迟高，仅在零额外调用下考虑）；**C8 检索/真实演示拼接/恢复数据**（须先证真实数据增量）；**C10 动作平滑**（并入 C5 seam，不另立）；**C11 离散 token/其他动作头**；**C12 TTA/测试时视角适配**（AnyCamVLA 思路，先离线验证）。
  - **C13 身高/腰微移动先验**（新）：按任务统计 height/pivot_4 分布，仅在遮挡/可达性/放置高度任务上消融闭环微移动；输出严格限幅，不做底座平移。
- **Cut（本轮剪掉或明确不做主线）**
  - 主动移动底座/步行/全身 loco-manipulation 作为主线（OOD、无 demo、协议无独立底盘控制）；
  - 仿真数据/回放作为主训练数据；破坏颜色语义的随机色相增强；
  - 跨 episode 在线记忆、自适应 N、协议层动态 `action_chunk_size`、手中心相对动作主线、尾任务多模型路由、把步骤分当第一目标、重型 agentic LLM 每步调用。

## 4. 本轮实验矩阵（细节见 ARTIFACT）

- **E0 协议件**：pivot 先验/限幅、token、N 端口隔离、mock 重放；验收 0 协议错误。
- **E1 pivot 安全消融**：zeros vs 固定中位数 vs 每任务截尾先验+残差限幅；统计越界/碰撞/掉落/动作饱和。
- **E2 子任务与语言**：整任务 prompt vs 子任务 prompt × 1 条模板 vs 5 条改述混合；监控开/关。
- **E3 域随机化因子**：相机/视角增强 × 外观增强 × 语言改述；仅标签保持、任务白名单；100-ep 配对。
- **E4 动作分块接缝**：naive chunk vs 状态化 seam 混合（m, alpha）；历史长度（短 vs `[-10,-5,-2,0]`）；动态任务（ConveyorSorting） vs 静态任务；记录 seam jerk/有效运动比例/延迟。
- **E5 延迟与缓存**：`T_a∈{8,16,25,32}` × `L`（自测） × 计划缓存 K∈{1,2} × fresh-obs 门控；N=8 批处理压测。
- **E6 模型候选**：Pi0.5 / UnifoLM-WLA-1.0 LoRA / WALL-OSS-0.5 / MolmoAct2（仅小规模 pilot，先看延迟与许可证）。
- **统计口径**：每条件 ≥100 episodes 配对 A/B（按 17% 翻转、5% 假阳、80% 功效，约分辨 12 分差）；官方每任务 10 次仅方向验证。

## 5. 落地路线（继承 v3，更新）

- MVP-0：协议件 + pivot 先验 + mock 重放 + 延迟日志；0 协议错误。
- MVP-1：官方**不计分单任务通道**（优先 ColorArrangement 或 HangCup）验证子任务 prompt、5 条改述、seam chunk、pivot 先验与监控。
- MVP-2：32 任务单模型通才初版合法提交；C4 增强与 C5 seam 必须先跨过 100-ep 门槛。
- MVP-3：按 A/B 结果上线缓存/批处理/相机鲁棒性/监控增强；C13 微移动只做小规模观察。

## 6. 待验证与风险

- 飞书规则手册完整评分程序仍缺（Jina 2.2 后截断）；需向 `challenge_support@unitree.com` 确认：截止日期、N 端口数、单任务测试通道配额、评分步定义、子任务 prompt/轻量 orchestrator 是否算多模型、权重许可证。
- TabTabTab 现不可访问，31.6% 等数据为第三方自报且仅来自上轮抓取；不能当官方最终成绩。
- `meta/stats.json` 的离群极值（±0.8 等）具体帧来源未知，先按 p1/p99 截尾并做安全限幅，不把离群值当目标分布。
- UnifoLM-WLA-1.0 的许可证/权重可获取性/推理延迟需实测；不能假定 6B LoRA 能在现场 8 端口延迟预算内。
- 动作分块所有创新必须在固定 `action_chunk_size` 与 `meta.token` 协议内实现；不能依赖改协议或改变评测调用节奏。

## 7. 本轮押注（一句话）

**在 v3“单一通才模型 + 共享子任务 prompt/进度监控 + 延迟感知固定 `T_a` 计划缓存”主线上，押注“有状态接缝一致动作分块 + 按任务 pivot 截尾先验（含 height/waist 微移动）+ 标签保持的真实域随机化（相机/外观/5 条语言改述）”，先用不计分单任务通道和 100-episode 配对 A/B 验证；主动移动底座/步行明确不做主线。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# ARTIFACT — UniBot World Challenge 策略研究产物（v4，2026-12-19）

## 结论（先看这里）

- **本轮主押注（在 v3 上深化）**：单一通才模型 + 共享评分步子任务 prompt/轻量进度监控与防卡死 + 延迟感知固定 `T_a` 计划缓存；**新增**：① 有状态接缝一致动作分块（不改变对外 `action_chunk_size`）；② 每任务 `action.pivot` 截尾先验 + 限幅（含 height/waist 微移动），禁止全零回退；③ 标签保持的真实域随机化（相机/外观增强 + 全部 32 任务自带的 5 条语言同义改述，颜色随机化按任务白名单禁用）。
- **三个灵感词的结论**：
  1. **移动操作**：官方 32 任务演示里底座平移≈0（`vx/vy` 均值≈0、std≤0.003），只有约 13cm 的 height 与部分任务 waist 微移动；主动移动底座/步行不做主线（OOD、无 demo、协议无独立底盘控制），只保留 C13 微移动先验消融。
  2. **域随机化**：主线放在保持动作标签不变的真实数据增强；现成 5 条语言改述零成本可用；大位姿变化需同步重定向动作（MobileVISTA 思路），颜色顺序任务（ArrangePlates/ColorArrangement/FruitSorting/StackBowls）禁用随机色相；仿真回放不做主线。
  3. **动作分块**：外部 `T_a` 由 metadata 固定、返回长度固定、`meta.token` 必带；创新只在服务端内部做接缝一致、长历史观测、K=2 计划缓存和 N 端口批处理。
- **两个必须纠正的口径**：① 官方榜仍 Coming Soon，预览 JSON 的 8 个模型及“榜首 29.7%”是占位数据，不是真实榜单（真实第一手仅 TabTabTab 自报 31.6%/52.1，且为第三方）；② `action.pivot` 全零不是中性动作（height=0 与演示约 0.74m 相差约 0.74m，pivot_4=0 与多数任务恒定 0.15 不符）。
- **清单位置**：P0=C0/C1/C2/C3；P1=C4/C5/C6/C9；P2=C7/C8/C10/C11/C12/C13；Cut=主动移动底座/步行主线、仿真主数据、破坏颜色语义的随机化、动态 `action_chunk_size`、跨 episode 记忆、自适应 N、手中心相对动作主线、尾任务多模型路由、步骤分当第一目标、重型 agentic LLM 每步调用。

---

## 0. 范围与口径

- 所有外部信息检索/复核日期均为 **2026-12-19**（UniBot 官网、HF 数据集、GitHub、arXiv、论文页）。
- 官方 Leaderboard/Runs 截至 2026-12-19 仍 **Coming Soon**；`leaderboard_data.json` 为 2026-10-08 生成的占位预览（`generated_from: gen_leaderboard.py`），8 个模型为合成占位；逐任务 step score 近似 `k_model × success_rate`（如 MolmoAct 斜率≈1.313、WALLOSS≈1.365、DreamZero≈1.358），没有真实失败局部分分信息。
- TabTabTab 2026-12-18 复盘为现场 2026-10-23 杭州真机评测的第三方自报：8 台 G1、官方现场计分，自报平均成功率 31.6%、任务进度分 52.1；**不是官方榜单成绩**。2026-12-19 重访该博客被限流（直连约 122B、`r.jina.ai` 500/502），数据来自上轮成功抓取，需保留“第三方自报、待复现”标签。
- 飞书规则手册通过 `r.jina.ai` 抓取，2.2 节后截断；规则关键条款（32 任务、每任务 10 次=5 类泛化×2、单次≤180s、平均成功率→平均步骤分→更早提交排序、单模型通才主赛道、不计分单任务测试通道、远程 API 自托管）沿用已抓取片段，完整评分程序仍需官方确认。
- HF 数据：官方 collection 含 32 个 `G1_Dex1_*` 仓库；本次逐一拉取全部 32 个 `meta/tasks.parquet` 与 `meta/stats.json`（以及 HangCup 的 `meta/info.json`）。任务列表示例与提交接口来自 README 与 `example_policy.py`。

---

## 1. 方案总览

```
                 ┌──────────────────────────────────────────────────────┐
                 │ 官方评测端：N 台 Unitree G1（现场 N≈8）               │
                 │ 4 相机 + 语言 + 关节/EE 状态；固定 T_a 同步调用       │
                 └───────────────────────┬──────────────────────────────┘
                                         │ action_chunk_size 固定；meta.token 必带
                                         ▼
              ┌──────────────────────────────────────────────────────────┐
              │ C0 协议与安全层（每端口/每 episode 状态隔离，reset 清空）  │
              │  - 握手/token/resize/image_resize 键校验                 │
              │  - 任务识别 → pivot 先验表（截尾中位数 + p1/p99 限幅）    │
              │  - 非有限/全零占位回退先验；动作/延迟日志与 mock 重放     │
              └───────────────────────┬──────────────────────────────────┘
                                      ▼
 ┌───────────────────┐   ┌──────────────────────────────┐   ┌────────────────────────────┐
 │ C3 进度/完成度监控 │◄─►│ C2 延迟感知服务               │◄─►│ C1 子任务语法 + 轻量编排     │
 │ - 进度/完成/卡死   │   │ - K=2 计划缓存 + fresh-obs 门控│   │ - 评分步模板 + 5 条改述混用   │
 │ - 干扰/异常检测    │   │ - N 端口微批调度（按到期/紧急）│   │ - 任务切换/重规划触发         │
 └─────────┬─────────┘   └──────────────┬───────────────┘   └────────────┬───────────────┘
           │                            │                                │
           └────────────────────────────┼────────────────────────────────┘
                                        ▼
              ┌──────────────────────────────────────────────────────────┐
              │ C5 有状态接缝一致动作分块（在返回的 T_a 数组内部生效）     │
              │  - 上一返回块尾部 → 新块前 m 步衰减混合/锚定              │
              │  - 长历史 obs_delta_indices（如 [-10,-5,-2,0]）+ 内部 H   │
              └───────────────────────┬──────────────────────────────────┘
                                      ▼
              ┌──────────────────────────────────────────────────────────┐
              │ C9 单一通才模型（Pi0.5 / UnifoLM-WLA-1.0 LoRA / WALL-OSS） │
              │  - control_space 与预训练匹配（joint / ee）                │
              │  - C4 标签保持真实域随机化训练数据                          │
              │  - C6 进度辅助目标 + 100-episode 冻结配对基准               │
              └──────────────────────────────────────────────────────────┘
```

**MVP 定义不变**：一个“不拒绝请求、延迟可预测、子任务知道是否完成、卡住能重规划、动作边界平滑且 pivot 安全”的 32 任务通才策略服务。先在不计分单任务通道上像产品，再在 32 任务上像通才。

---

## 2. 关键推导

### 2.1 32 任务 `action.pivot` 审计：这是桌面操作，不是移动操作

数据来源：HF collection 32 个仓库的 `meta/stats.json` 中 `action.pivot` 字段（检索 2026-12-19）；维度顺序由 `meta/info.json` 的 `action.pivot` 名称给出：`vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height`（HangCup `meta/info.json`，检索 2026-12-19）。

代表性任务统计（mean / std / min–max，来自各任务 `stats.json`）：

| 任务 | vx/vy (mean, std) | angle_z std | pivot_3 | pivot_4 (mean, std) | height (mean, min–max) |
| --- | --- | --- | --- | --- | --- |
| HangCup | 0 / 0 | 0.007 | ≈0 | 0.15 / 0 | 0.738, 0.654–0.74 |
| ArrangePlates | 0 / 0 | 0.002 | ≈0 | 0.15 / 0.002 | 0.737, 0.696–0.74 |
| ConveyorSorting | 0 / 0 | 0.008 | ≈0 | 0.15 / 0.001 | 0.739, 0.724–0.74 |
| FoldTowel | 0 / 0 | 0.007 | ≈0 | 0.12 / 0.060 | 0.735, 0.649–0.74 |
| OrganizeBookshelf | 0.001/0.001 | 0.006 | ≈0 | 0.15 / 0.003 | 0.735, 0.637–0.74 |
| OrganizeTools | 0.003/0.001 | 0.008 | std 0.147（-0.516..0.569） | 0.214 / 0.118（0..0.627） | 0.736, 0.629–0.74 |
| PickOutBatteries | 0 / 0 | 0.001 | ≈0 | 0.15 / 0 | 0.729, 0.608–0.74 |
| PaperCupStacking | 0 / 0 | 0.005 | ≈0 | 0.15 / 0.003 | 0.727, 0.626–0.74 |
| StorePaddle | 0 / 0 | 0.005 | ≈0 | 0.113 / 0.065（0..0.15） | 0.737, 0.654–0.74 |

汇总 32 任务：

- **底座平移**：全部任务 `vx/vy` 均值≈0、std≤0.003；少数出现稀有尖峰（如 OrganizeBookshelf `vx/vy` 极值 -0.201/+0.204、PackPhone `vx` 最大 0.186、OrganizeTools `vx` -0.333..0.439），但相对 30Hz 轨迹只是瞬态，不能构成持续移动；`angle_z` 也以 0 为中心、std≤0.012，多数任务有 ±0.8 的稀有极值。
- **腰/髋**：`pivot_5` 全任务≈0；`pivot_3` 除 OrganizeTools 外≈0；`pivot_4` 绝大多数任务 mean=0.15（恒定期望），只有 FoldTowel（0.12/stds 0.06）、StorePaddle（0.113/0.065）、OrganizeTools（0.214/0.118，最大 0.627）显著变化。
- **高度**：height 均值 0.727–0.740，出现的最低帧 0.608（PickOutBatteries）至 0.644 等，最大 0.74；可用垂直范围约 **13 cm**。
- **零动作不是中性**：`height` 全零偏差约 0.74m；`pivot_4=0` 对多数任务偏离 0.15；`pivot_3/5` 虽接近 0，但 OrganizeTools 的 `pivot_3` 与三角任务 `pivot_4` 也不能硬编码为 0。

**安全公式（C0 必须做）**：

离线对每个任务 t、每个 pivot 维度 j，从 `data/*.parquet` 计算去除首尾极端帧后的稳健统计（`stats.json` 只有 mean/std/min/max，分位数需从 parquet 采样计算）：

```
prior[t, j] = median(trimmed pivot[:, j], trim=0.5%)
lo[t, j]    = quantile_0.5%(pivot[:, j])
hi[t, j]    = quantile_99.5%(pivot[:, j])
```

推理时二选一（先离线评估）：

- **模式 A（兼容原始动作模型）**：`a_out[j] = clip(a_model[j], lo[t,j], hi[t,j])`；若网络输出全部 pivot 精确为零/非有限（占位/异常），用 `prior[t]` 兜底；height 下限至少不得低于 `lo[t,6]`。
- **模式 B（残差微调，推荐做对照）**：训练目标改为 `r = pivot - prior[t]`，推理 `a_out[j] = clip(prior[t,j] + clip(r_hat[j], r_lo[t,j], r_hi[t,j]), lo[t,j], hi[t,j])`。这样模型只需学习任务内小残差（多数任务 height/waist 方向几乎恒定），对预训练分布偏移最小。

**为什么不做主动移动底座**：

- 官方协议只暴露 `action.pivot` [7]（+ 双臂/夹爪），没有独立底盘速度/位姿控制；`vx/vy` 在 32 任务演示中≈0，动作-视觉-导航的联合数据不存在；
- 强行让模型输出非零 `vx/vy` 或做主动重定位会把观测-动作推到训练分布之外，180 秒内安全风险高；
- 本轮“移动操作”的正确落点是 **height/waist 的微移动先验 + 受控残差（C13）**；Body Schema Policy（arXiv:2611.22713）与 HAF-VLA（arXiv:2610.26584）作为全身 loco-manipulation 研究跟踪，不作为本赛题方案。UnifoLM-WLA-1.0 虽支持 64 个桌面+全身任务，但其全身能力不等于本挑战数据有底座平移标签（https://github.com/unitreerobotics/unifolm-wla ，检索 2026-12-19）。

### 2.2 延迟、计划缓存与有状态接缝一致动作分块

协议事实（https://github.com/unitreerobotics/unibot_submission ，检索 2026-12-19）：

- metadata 含 `control_space`（`"joint"`/`"ee"`）、`obs_delta_indices`、`image_resize`、`action_chunk_size`（int≥1）、`token`；
- `get_action(obs)` 返回固定长度 chunk；每个动作需带 `meta.token`；`reset()` 清空本次 episode 状态；服务端必须按端口隔离状态；
- `obs_delta_indices` 偏移≤0、严格递增、最后一项为当前帧，支持非连续长历史（示例 `language:[0]`，三相机 `[-10,-5,-2,0]`，arms/EE/gripper/lower_body `[-4,-2,0]`，见 `example_policy.py`）；
- 现场端到端策略调用约 1s（TabTabTab 第三方自报），不是毫秒级；单次≤180s；现场 N≈8 端口（以官方为准）；`action_chunk_size` 是全局固定元数据，**不能按任务/按调用动态改变**。

**延迟-运动时间表（L=1s，同步协议；T_block=T_a/30）**：

| T_a | T_block | 循环=T_block+L | N_block=180/循环 | 有效运动时间 | 停顿占比 L/循环 |
| --- | --- | --- | --- | --- | --- |
| 8 | 0.267s | 1.267s | 142.1 | 37.9s | 78.9% |
| 16 | 0.533s | 1.533s | 117.4 | 62.6s | 65.2% |
| 25 | 0.833s | 1.833s | 98.2 | 81.8s | 54.5% |
| 30 | 1.000s | 2.000s | 90.0 | 90.0s | 50.0% |
| 32 | 1.067s | 2.067s | 87.1 | 92.9s | 48.4% |
| 48 | 1.600s | 2.600s | 69.2 | 110.8s | 38.5% |

**计划缓存 K=2 + fresh-obs 门控**：每端口维护 `plan=[chunk_i, chunk_{i+1}]`；每次 `get_action(obs)` 先用最新 obs 跑轻量门控（进度/异常/新任务/干扰规则或小 head，L_light 远小于 L_model）；门控通过且缓存尾部仍有效，则直接返回下一块，不再跑重模型；否则触发重规划（丢弃缓存/从当前 obs 重新生成 K 块）。有效延迟近似：

```
L_eff = p_hit * L_light + (1 - p_hit) * L_model + L_io
```

例：T_a=16、L_model=1s、L_light=0.05s、p_hit=0.5、L_io 忽略 → L_eff≈0.525s，停顿从 65.2% 降到 49.6%，有效运动时间约 98.7s。计划长度 H=K·T_a=32 使重规划的计算预算可摊到约 1.07s 运动时间；实际还需考虑同步协议下评测会在 T_a 步后调用，后台/异步填充下一块须保证不阻塞返回，若无法不阻塞则以 ready 缓存为准（K=1 安全回退）。现场 8 端口共享推理时，按 chunk 到期时间做微批（来源：Action Chunk Scheduling for Batched Robot Policy Serving，arXiv:2608.00337，2026-07-31，检索 2026-12-19）。

**接缝一致性（C5，协议不变）**：

设上一返回块（端口状态保存）最后执行动作为 `u_prev[T_a-1]`，新模型块为 `u_new[0..T_a-1]`。对前 m 步（m∈{0,1,2,4}，建议默认 m=2，约 0.07s）：

```
alpha_i = (1 - i/m)^2        # i=0..m-1，alpha_0=1，alpha_{m-1}→1/m^2→0 附近
u_out[i, j] = clip((1-alpha_i) * u_new[i, j] + alpha_i * anchor[i, j], lo[t,j], hi[t,j])
u_out[i, j] = u_new[i, j]    # i >= m
```

- 最简 `anchor= u_prev[T_a-1]`（边界连续）；进阶版用前 r 步线性外推并限幅（避免“粘住”）；若底层模型支持 prefix/overlap 条件采样，可把上一块尾部作为前缀做 REMAC 式 prefix-preserved sampling（REMAC, ICLR 2026，https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf ，检索 2026-12-19）。
- 只在返回动作空间做后处理，不改 chunk 长度/元数据/`meta.token`；对 joint 与 ee 两种控制空间都适用；但若新 obs 显示突发接触/反例，应让 fresh-obs 门控先重规划，再对重规划结果做 m≤2 的小窗混合，不能蒙住反应性。
- 风险：强行混合可能破坏末端贴合/插拔；因此 m 必须小且做 A/B，若 seam jerk 下降但成功率下降则放弃或仅对特定任务启用（静态任务/长自由运动阶段）。
- 长历史：按示例增加观测历史密度（如 `[-10,-5,-2,0]` 与 `[-4,-2,0]` 对比），减少开环 chunk 对状态的漂移；支持依据见 Revisiting Open-Loop Execution（arXiv:2608.15938，2026-08-16，检索 2026-12-19）。DirectAct（arXiv:2612.29037，2026-12-17）与 DASH（arXiv:2611.11854，2026-11-09）作为降延迟/异步动作头方向跟踪，但不改当前协议。

### 2.3 标签保持的真实域随机化配方

**可直接用、零成本**：全部 32 任务 `meta/tasks.parquet` 均有 5 条以 `@` 连接的语言改述（逐任务核验，检索 2026-12-19；如 ColorArrangement “Arrange the blocks from right to left in the order: red, green, yellow.@Line up ...”）。C1 的子任务 prompt 模板与 C4 的语言增强都用这 5 条同义句随机采样，既扩充语言分布，又保持动作标签与任务语义完全一致。需注意 5 条改述语义相同但词汇差异有限，不要把它们当完整语言多样性。

**增强分类与安全边界**：

| 增强类别 | 示例 | 是否需要动作重标定 | 本赛题建议 |
| --- | --- | --- | --- |
| 语言改述 | 5 条 `@` 同义句随机替换；子任务模板同义改写 | 否 | **必做（C1/C4）** |
| 图像外观 | 亮度/对比度/轻微色调（任务白名单）、模糊、噪声、JPEG/视频压缩、分辨率变化（与 `image_resize` 匹配） | 否 | **做（小比例、白名单）** |
| 图像几何裁切/缩放 | 随机裁剪、缩放、平移补边 | 否（仅改变像素，不改机械臂关节动作） | 做；检查不能裁掉任务关键物体 |
| 背景/纹理替换 | 如有分割/掩码，替换桌面背景、干扰物纹理 | 否（中心物体与接触几何不变） | 做，需验证语义保持 |
| 相机位姿/FOV 大偏移 | 外参/内参/FOV 改变、底座相对位姿改变 | **是**：需要 3D 重投影/动作重定向（MobileVISTA）或真实多视角数据 | **不要用朴素 2D 变换伪造**；先利用多相机/腕部自然视角多样性，或仿真中带标签重定向后验证；改 FOV/小裁切另当别论 |
| 颜色/色相随机化 | 随机换块颜色 | 对颜色任务**破坏语义** | ArrangePlates/ColorArrangement/FruitSorting/StackBowls 等**禁用**；其他任务可做小幅外观色偏 |
| 仿真数据/回放 | 仿真渲染轨迹 | 可能破坏 sim-real 对应 | 不做主线（TabTabTab 真机不迁移；仅可离线预演） |

注意：官方任务中存在明确颜色语义——ArrangePlates “按红、绿、蓝顺序放置”、ColorArrangement “红、绿、黄顺序”、FruitSorting “水果放到同色盘子”、StackBowls “红、绿、蓝顺序叠放”（`meta/tasks.parquet`，检索 2026-12-19）。因此“域随机化”不能泛泛地 hue-shift，必须任务感知白名单；任何改变物体身份/颜色-目标对应关系的增强都是标签破坏。

**配比与证据**：

- The Moving Eye（arXiv:2607.02322，2026-07-02，检索 2026-12-19）：固定视角基线 ID 85% → 移动视角 OOD 43%；Moving:Multi-Fixed=1:3 混合后 Moving 测试 89.0%（纯 Moving 54.8%、纯 Multi-Fixed 80.5%）。启示：**真实数据+少量多样性视角比全多样性更稳**，可类比做原数据:增强数据 ≈3:1（或 75:25）的配比扫描，而不是全部替换；注意该研究是 SO-101 平台、移动环境相机，不是 UniBot 直接结果。
- MobileVISTA（arXiv:2610.07511，2026-10-05，检索 2026-12-19）：在真实 Galaxea R1 Pro 上，对底座位姿 15cm 随机偏移，联合增强视觉+重定向动作使 Book Stacking 抓取 17/25、叠放 13/25，未增强基线≤2/25；说明位姿多样性必须伴随动作重标定。
- VersaCamVLA（arXiv:2610.12451，2026-10-08，检索 2026-12-19）：相机位姿扰动下直接拼接多视角的 π0.5 掉 16.0pp，其 scene-token 接口只掉 0.8pp；AnyCamVLA（arXiv:2603.05868，2026-03-06，检索 2026-12-19）用测试时视角适配；GenSplat（arXiv:2603.29192，2026-03-31，检索 2026-12-19）报告 +6.7%/+8.9%/+13.3% 相对提升；R2RDreamer（arXiv:2606.17040，2026-06-15）与 MOVE（arXiv:2512.04813，2025-12-04，检索 2026-12-19，静态 3.3% vs MOVE 23.3%@35k）都支持视角多样性方向。以上均为其他平台/仿真结果，作为先验假设，需在 UniBot 100-ep 配对实验中验证。
- INVAR（arXiv:2612.23888，2026-12-15）与 RoboRAS（arXiv:2612.12589，2026-12-08，检索 2026-12-19）：随机化不变表征/校准+DR 的 sim-to-real 思路；Time-Aligned Sim-Real Co-Training（arXiv:2612.27965，2026-12-17）提示 sim-real 对齐本身是难题。UniBot 只有官方真机数据，故不用 sim-to-real 主流程。
- TabTabTab：真机换块颜色、移动起始位置帮助大；相机位置/FOV 约解释一半视觉差距；但“仿真回放不迁移”，最终只用真实数据。→ 先做相机预检（内参/FOV/画面相似度），再做真实数据增强；在真实采集/已有数据上做小步 A/B。

**实施**：离线生成可复现的增强数据（固定 seed、按任务白名单、版本化配置）或在线 on-the-fly 增强；评测集不改；训练配比、增强强度（轻度/中度两档）× 类别因子化，先小规模 pilot，只有跨过 100-ep 噪声门槛才进 32 任务训练。

### 2.4 模型候选与 C13 微移动

- **Pi0.5（基线）**：v3 现场经验中关节空间较强、子任务 prompt 在 Pi0.5 上把成功率从 0/100 提到 31/100（第三方自报）；作为模型对照基线。
- **UnifoLM-WLA-1.0**：README（https://github.com/unitreerobotics/unifolm-wla ，检索 2026-12-19）记录 6B 参数、64 任务（桌面+全身）、约 2500h 真机数据、Apache-2.0、2026-09-28 发布 base 与微调代码，支持 action expert 训练与 LoRA，开源数据集清单包含 UniBot-V1 Challenge Dataset。候选动作：优先小规模 **LoRA/action expert 微调 pilot**，实测推理延迟、显存（H20 24GB 级）与许可证合规后再决定是否主模型；不预设其全身能力对本 32 桌面任务有增益。
- **WALL-OSS-0.5**（arXiv:2605.30877，2026-05-29，检索 2026-12-19）：3B+ 级（Qwen2.5-VL-3B + MoT action expert）、flow matching、RVQ 离散视觉-动作 tokenizer、delta-action 空间、26D 动作（含 3D 底盘速度/1D 升降/2D 头）、1 秒 action horizon（32 steps）、task goal + step-level sub-instruction；单帧输入限制与 1s horizon 对 prompt/动作分块设计有参考价值。**MolmoAct2**（arXiv:2605.02881，2026-05-04，检索 2026-12-19）与 **FLUX 3 Action 7B**（TabTabTab 仿真 ColorArrangement 100%，真机未迁移）作为 P2 备选；DreamZero（14B world action model，https://dreamzero0.github.io/ ，检索 2026-12-19）延迟过高，不作 180s 同步协议主线。
- **C13（P2）微移动先验**：先在 HangCup、ColorArrangement、OrganizeTools、FoldTowel、PickOutBatteries 上做 height/pivot_4 先验 vs 残差学习 A/B，指标含成功率、进度、触碰/掉落/关节限位/动作饱和；仅在成功率或安全性有明确收益时进入全量训练；禁止底座平移输出。

### 2.5 统计功效与验收

- 现场官方每任务 10 次（5 类泛化×2）仅能作方向性验证；按 17% 场景翻转、5% 假阳性、80% 功效，100 episodes/条件才能分辨约 12 个百分点差异。因此所有 A/B 用 ≥100 ep 配对冻结基准；记录成功率（主）、进度分（次/密集）、seam jerk、动作限幅/饱和率、P50/P95 延迟、停顿占比、掉线/协议错误；按 lexicographic（成功率→进度分）选型。

---

## 3. 服务接口与伪代码

```python
# 仅示意，不是可直接提交代码
T_A = 16                 # 元数据固定；官方可能不同，以 eval 配置为准
K_PLAN = 2               # 计划缓存块数
SEAM_M = 2               # 接缝混合步数
LIGHT_GATE_LATENCY = 0.05

class Policy:
    metadata = {
        "control_space": "joint",           # 或 "ee"，按预训练匹配
        "obs_delta_indices": {              # 非连续历史示例
            "language": [0],
            "cam_left_high": [-10, -5, -2, 0],
            "cam_left_wrist": [-10, -5, -2, 0],
            "cam_right_wrist": [-10, -5, -2, 0],
            "left_arm": [-4, -2, 0], "right_arm": [-4, -2, 0],
            "left_ee_pose": [-4, -2, 0], "right_ee_pose": [-4, -2, 0],
            "left_gripper": [-4, -2, 0], "right_gripper": [-4, -2, 0],
            "lower_body": [-4, -2, 0],
        },
        "image_resize": {...},
        "action_chunk_size": T_A,
        "token": TOKEN,
    }

    def reset(self):
        self.port_state.clear()             # 每端口：上一块尾部、计划缓存、任务状态

    def get_action(self, obs):
        port = identify_port(obs)           # 按端口/会话隔离状态
        task = infer_task(obs)              # 语言 → 32 任务 id
        prior, lo, hi = PIVOT_PRIOR[task]   # 截尾中位数与 p0.5/p99.5
        st = self.port_state[port]
        gate = light_gate(obs, st)          # 进度/完成/干扰/卡死；不做重模型调用

        if not st.plan or gate.requires_replan:
            raw = self.model.predict(build_history_obs(obs, self.metadata))
            st.plan = generate_K_chunks(raw, K_PLAN)   # 重模型调用；H=K*T_A
            st.plan_idx = 0

        chunk = st.plan[st.plan_idx % len(st.plan)]
        st.plan_idx += 1

        # pivot 安全：模式 A（裁剪）或模式 B（prior + 残差）
        for a in chunk:
            a["pivot"] = safe_pivot(a["pivot"], task, prior, lo, hi)
            a["meta"] = {"token": TOKEN}     # 每个返回动作都必须带 token

        # 接缝一致：用上一块最后动作锚定前 SEAM_M 步（fresh-obs 重规划后 m 可降为 1）
        if st.last_chunk is not None and SEAM_M > 0:
            chunk = seam_blend(st.last_chunk[-1], chunk, m=SEAM_M, task=task)

        st.last_chunk = chunk
        return chunk[:T_A]                  # 长度严格 == metadata.action_chunk_size
```

`seam_blend` 要点：

```python
def seam_blend(prev_last, new_chunk, m, task):
    out = [deepcopy(a) for a in new_chunk]
    lo, hi = PIVOT_LO[task], PIVOT_HI[task]
    for i in range(min(m, len(out))):
        alpha = ((1.0 - i / m) ** 2)
        for key in ACTION_KEYS:
            out[i][key] = (1 - alpha) * new_chunk[i][key] + alpha * prev_last[key]
            # 对 pivot 再按任务统计限幅；其余关节/夹爪按协议动作范围限幅
        out[i]["pivot"] = clip_pivot(out[i]["pivot"], lo, hi)
        out[i]["meta"] = {"token": TOKEN}
    return out
```

离线先验构建：

```python
# 对每个 G1_Dex1_* 任务：
# 1) 读取 meta/info.json 的 action.pivot 名称；读取 meta/tasks.parquet 的 5 条改述
# 2) 从 data/*.parquet 采样/全量读取 action.pivot，去掉首尾极端帧后计算：
#    prior = median(pivot)      # 或者分维度确定；height 可用中位数/众数
#    lo, hi = quantile(pivot, [0.005, 0.995])
# 3) 验证：prior_height ∈ [0.60, 0.74]；prior_pivot4 对多数任务≈0.15；
#    对 FoldTowel/OrganizeTools/StorePaddle 保留真实的变化范围
# 4) 保存为 pivot_prior.json，随服务版本发布并做单元测试
```

> 注：`meta/stats.json` 仅含 mean/std/min/max，无法直接得到截尾中位数/分位数；需从数据 parquet 抽样构建（几百帧/任务即可先上线，正式版全量统计）。对稀有 ±0.8/±0.4 离群值必须先截尾，否则会污染先验与限幅区间。

---

## 4. 实验矩阵（全部 A/B 需 ≥100 ep/条件，冻结基准；官方 10 次/任务不作主判据）

| ID | 问题 | 自变量 | 主要指标 | 护栏/判据 |
| --- | --- | --- | --- | --- |
| E0 | 协议与安全件是否零错误 | token/状态隔离/reset/pivot 先验+限幅/mock 重放 | 协议错误数、越界动作数、延迟日志完整率 | 0 协议错误；pivot 越界 0；先过 E0 再跑真机 |
| E1 | pivot 先验是否必要、选哪种 | zeros vs mean prior vs 每任务截尾 prior+限幅；模式 A vs B | 成功率、进度分、动作饱和/限幅触发、暂态碰撞/掉落 | 在 HangCup/ColorArrangement/OrganizeTools/FoldTowel 各 ≥100ep；非先验组若越界多则直接淘汰 |
| E2 | 子任务/语言/监控收益 | 整任务 vs 子任务 prompt × 单模板 vs 5 条改述；监控开/关 | 成功率、进度分、子任务切换准确率/卡死时长 | 优先在 1 个单任务通道验证；跨过 12pt 噪声门槛或明确延迟/进度收益才进 32 任务 |
| E3 | 域随机化哪些有效 | 相机裁切/缩放 × 外观/背景 × 语言改述；原数据:增强 100:0 / 75:25 / 50:50；颜色白名单 | ID 与 OOD 成功率、进度分、视觉相似度/相机预检指标 | 禁止改颜色语义任务；任一增强若 ID 掉 >5pp 且 OOD 无显著升则剪掉 |
| E4 | 接缝一致与历史长度 | m∈{0,1,2,4} × alpha 方案；obs 历史短/长（[-4,-2,0] vs [-10,-5,-2,0]）；静态 vs 动态任务 | seam jerk、块边界跳变、有效运动时间、成功率、进度分、P50/P95 延迟 | ConveyorSorting 单列动态任务；若 jerk 降但成功率降则停用或按任务开关 |
| E5 | 延迟/缓存/批处理 | T_a∈{8,16,25,32} × 计划缓存 K∈{1,2} × 门控策略；N=8 批处理 vs 串行 | 停顿占比、有效运动时间、P95 延迟、成功率、门控命中率/误报 | 离线 mock+单任务通道；门控误报导致重规划过多则回退 K=1 |
| E6 | 模型候选 pilot | Pi0.5 基线 vs UnifoLM-WLA-1.0 LoRA vs WALL-OSS-0.5 vs MolmoAct2（小规模） | 单块推理延迟、显存、成功率/进度分、许可证名单 | 先测延迟与合规，再谈微调；6B 模型需证明能在现场延迟预算内 |
| E7 | 微移动 C13 是否值得 | 固定 prior vs 允许 height/pivot_4 残差；OrganizeTools/FoldTowel/PickOutBatteries/HangCup | 成功率、进度、限幅/碰撞/掉落、动作饱和 | 只在目标可达/高度变化任务上开启；底座平移始终禁用 |

**通用记录**：每 episode 存 JSONL（时间戳、端口、任务、T_a、调用延迟、chunk 有效/缓存命中、pivot 掩码/限幅次数、seam jerk、进度分、完成检测、终止原因、视频路径），便于复盘与统计。

---

## 5. MVP 路线与风险台账

| 阶段 | 交付物 | 退出标准 |
| --- | --- | --- |
| MVP-0 | 协议适配层、pivot_prior.json、限幅/回退、N 端口隔离、mock 重放、延迟/日志 | E0 通过（0 协议错误、0 pivot 越界、可重复回放） |
| MVP-1 | 官方**不计分单任务测试通道**跑通 1 任务（优先 ColorArrangement 或 HangCup）：子任务 prompt、5 条改述、pivot 先验、seam chunk、监控 | 100ep 本地/排队结果与 mock 一致；确认下一步是否具备统计功效 |
| MVP-2 | 32 任务单一通才初版（模型选中后全量/子集微调）、合法提交包、版本与数据卡 | 通过提交校验；在 10 次/任务官方运行中记录基线与故障模式 |
| MVP-3 | 缓存/批处理/相机鲁棒性/DR/监控增强按 A/B 上线；C13 观察 | 每项改动均来自 E1–E7 中跨门槛结果，无未验证承诺 |

风险 / 待确认：

1. **官方信息缺口**：规则手册 2.2 后截断、榜单未发布、单任务测试通道配额/N 端口/步骤分定义/子任务 prompt+轻量 orchestrator 是否算多模型/权重许可证 → 邮件 `challenge_support@unitree.com` 逐项确认，并保留邮件记录。
2. **数据先验风险**：`stats.json` 离群极值来源未知（首尾帧/遥操作瞬态）；先截尾 p0.5/p99.5 并保留安全限幅，不把离群值当目标分布；`action.pivot` 各维物理轴定义以 `info.json` 名称为准。
3. **域随机化风险**：颜色语义任务误增强会直接破坏标签；大视角/位姿变化若不做动作重定向会引入错误监督；仿真回放不迁移。
4. **模型风险**：UnifoLM-WLA-1.0 许可证/权重/延迟未实测；6B 模型可能超出 24GB H20 现场预算或单块 1s 延迟；先做 pilot 再决定。
5. **协议风险**：不得动态改 `action_chunk_size`；缓存/接缝都在内部数组上做；所有返回动作带 `meta.token`；端口状态必须隔离且 `reset()` 清空。
6. **证据风险**：TabTabTab 31.6%/52.1 为第三方自报且当前无法重访，不能当官方最终成绩；官方占位榜的模型名/数值不得用于结论。

---

## 6. 来源清单（检索/复核日期均为 2026-12-19）

**官方/规则/第三方现场记录**

- UniBot World Challenge 官网首页/Challenges（32 任务、32,000 演示、169h）：https://unibot.unitree.com/ （检索 2026-12-19）
- 官网 Leaderboard/Runs：https://unibot.unitree.com/leaderboard 、https://unibot.unitree.com/runs （均 Coming Soon；检索 2026-12-19）
- 预览榜单 JSON：https://unibot.unitree.com/leaderboard_data.json （`generated_from: gen_leaderboard.py`；Jina 时间戳 2026-10-08；占位预览；检索 2026-12-19）
- 飞书规则手册（英文）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；任务文档：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg （部分截断；检索 2026-12-19）
- TabTabTab 现场复盘（2026-12-18，现场 2026-10-23）：https://tabtabtab.ai/blog/unibot-challenge （上轮抓取；2026-12-19 重访被限流；第三方自报）

**数据/代码**

- HF 集合（32 个 `G1_Dex1_*` 仓库）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （检索 2026-12-19）
- 示例数据仓库（`meta/info.json`、`meta/tasks.parquet`、`meta/stats.json`）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （检索 2026-12-19；其余 31 任务同 collection）
- 提交仓库与参考策略：https://github.com/unitreerobotics/unibot_submission 、https://github.com/unitreerobotics/unibot_submission/blob/main/example_policy.py （README version 2，最新提交 2026-08-21；检索 2026-12-19）
- UnifoLM-WLA：https://github.com/unitreerobotics/unifolm-wla （6B/64 任务/约 2500h/Apache-2.0/含 UniBot 数据集；检索 2026-12-19）

**论文（arXiv 页面，检索 2026-12-19）**

- 视角/域随机化/数据增强/移动操作：
  - The Moving Eye: https://arxiv.org/abs/2607.02322 （2026-07-02）
  - MobileVISTA: https://arxiv.org/abs/2610.07511 （2026-10-05）
  - VersaCamVLA: https://arxiv.org/abs/2610.12451 （2026-10-08）
  - AnyCamVLA: https://arxiv.org/abs/2603.05868 （2026-03-06）
  - GenSplat / Efficient Camera Pose Augmentation: https://arxiv.org/abs/2603.29192 （2026-03-31）
  - R2RDreamer: https://arxiv.org/abs/2606.17040 （2026-06-15）
  - MOVE: https://arxiv.org/abs/2512.04813 （2025-12-04）
  - INVAR: https://arxiv.org/abs/2612.23888 （2026-12-15）
  - RoboRAS: https://arxiv.org/abs/2612.12589 （2026-12-08）
  - Time-Aligned Sim-Real Co-Training and Guarded Execution: https://arxiv.org/abs/2612.27965 （2026-12-17）
- 动作分块/延迟/世界模型：
  - Revisiting Open-Loop Execution in Robotics: https://arxiv.org/abs/2608.15938 （2026-08-16）
  - DREAM-Chunk: https://arxiv.org/abs/2606.18589 （2026-06-17）
  - DASH: https://arxiv.org/abs/2611.11854 （2026-11-09）
  - UAD (Urgency-Aware Denoising): https://arxiv.org/abs/2609.37772 （2026-09-29）
  - Action Chunk Scheduling for Batched Robot Policy Serving: https://arxiv.org/abs/2608.00337 （2026-07-31）
  - DirectAct: https://arxiv.org/abs/2612.29037 （2026-12-17）
  - Spec-WAM: https://arxiv.org/abs/2612.29141 （2026-12-17）
  - CoLa-WAM: https://arxiv.org/abs/2612.26488 （2026-12-16）
  - REMAC (ICLR 2026): https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf
- 模型/人形/全身：
  - MolmoAct2: https://arxiv.org/abs/2605.02881 （2026-05-04）
  - WALL-OSS-0.5: https://arxiv.org/abs/2605.30877 （2026-05-29）
  - Body Schema Policy: https://arxiv.org/abs/2611.22713 （2026-11-17）
  - HAF-VLA: https://arxiv.org/abs/2610.26584 （2026-10-19）
  - DreamZero: https://dreamzero0.github.io/ （检索 2026-12-19）
  - FLUX 3 Action: https://bfl.ai/models/flux-3-action （检索 2026-12-19；许可证待核）

---

## 7. 本轮一句话押注

**在 v3“单一通才模型 + 共享子任务 prompt/进度监控 + 延迟感知固定 `T_a` 计划缓存”主线上，押注“有状态接缝一致动作分块 + 每任务 pivot 截尾先验与限幅（height/waist 微移动）+ 标签保持的真实域随机化（相机/外观/5 条语言改述）”，先在不计分单任务通道与 100-episode 配对 A/B 上验证；主动移动底座/步行明确不做主线。**
<!-- ARTIFACT:END -->