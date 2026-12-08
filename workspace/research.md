# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r5 · 第 5 轮）

**本轮灵感词**：仿真到现实迁移 / 事件相机 / 分层规划
**一句话结论**：三个灵感词字面上都不可直接用（官方无仿真、相机是固定 RGB、大规划器进不了 30Hz chunk 循环），但各自降维后恰好补上 PRC-VLA 的四个空位——数据层加**场景扰动引擎 S3P**（把"仿真"降到渲染/组合层）、感知层加**伪事件流 PES**（把"事件相机"变成 4 路 RGB 的软件帧差）、决策层把相位分类器升级为**分层任务图 HTP**（把"规划"变成前瞻、跳步、重入、中止四种显式决策）、仲裁层可选**潜变量世界模型 LWA**（把"仿真"内化成特征级想象）。
**与上一轮的关系**：PRC-VLA 骨架（相位条件化、相位索引检索记忆、进度/成功验证、延迟感知部署）全部保留；本轮不新增子系统，而是给 v1 的四个层各插入一个明确模块，并剪掉灵感词的字面版。

## 0. 本轮先做减法：三个灵感词的"字面版"为什么被剪

| 灵感词字面版 | 判定 | 依据（检索 2026-12-08） |
|---|---|---|
| 自建物理仿真（MuJoCo/Isaac）生成 32 任务演示、real2sim 场景重建 | **剪** | 成本不过"三问"：Demo2Skill 式 real2sim 管线（场景重建+动力学精修+轨迹合成，[arXiv 2611.39453](https://arxiv.org/abs/2611.39453)）是一整篇论文的工作量；仿真心双手接触演示的分布与真人遥操作差距大；官方明确无仿真/数字孪生（FAQ，r4 F6）。 |
| 给评测机器人装事件相机 | **剪（硬件不可能）** | 观测由评测端固定 4 路 CV 相机产生，策略只能通过 `metadata` 选 `image_resize` 与 `obs_delta_indices`（[unibot_submission README](https://github.com/unitreerobotics/unibot_submission)）；策略进程无法改变传感硬件。r4 已删 F24-30 的"事件相机模式"，本轮以软件伪事件的方式诚实地捡回思想。 |
| LLM 大规划器在线分解任务 | **剪（延迟/可靠性不匹配）** | `get_action` 每 chunk 串行一次、延迟被记录并可能随成绩公示（README §6）；LLM 规划单次数百 ms 至秒级，且输出不可验证。规划必须退化成 <10ms 的确定性小模块。 |
| 相机位姿重渲染、视差/度量深度重建 | **降级为可选** | 硬件内参/外参不公开（FAQ）；测试头部 2 个 CV 相机与数据集 rectified stereo 的对应关系未验证。所有 S3P 扰动只用 2D 层合成 + 时间相干变换，不依赖标定。 |

**结论**：本轮沿用 r4 的"三问"过滤器（① 只依赖 obs 与 `get_action`？② 固定 chunk、30Hz 串行下能工作？③ 180s/10 trials 内可验证？），三个灵感词都以"降维后落在某一层"的方式被吸收，而不是推倒重来。

## 1. 事实更新（r4 之后全部复核，检索日 2026-12-08）

| # | 更新 | 来源 |
|---|---|---|
| F9 | 榜单页与运行记录页直连仍显示"Coming Soon"；接口 README 仍为 2 commits，§6 明确：**逐步响应延迟及其波动、返回动作的统计规律会被记录，并可能与成绩一并公示**——延迟稳定性从"工程建议"升级为"计分相关"。 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[unibot_submission README §6](https://github.com/unitreerobotics/unibot_submission) |
| F10 | 数据集无变化：32 个 `G1_Dex1_*` 数据集 lastModified 均为 2026-10-14，无新增任务；基线 unifolm-vla 最后提交 2026-01-29，无官方更新。 | [HF collection API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset)、[unifolm-vla commits](https://github.com/unitreerobotics/unifolm-vla/commits/main) |
| F11 | 外部证据一：**RAGu**（Zero-Shot VLA Adaptation with Retrieved Guidance，[arXiv 2611.10894](https://arxiv.org/abs/2611.10894)，2026-11-07）证明"检索引导 VLA"即使在**域不匹配**的跨域数据库上也有增益，需要几何校准来缩小域差。本赛 RAM 的检索库就是目标域本体（同机器人、同任务、同相机），条件比 RAGu 好得多——为 I3 提供直接的外部证据。 | arXiv 2611.10894 |
| F12 | 外部证据二：**ECHO**（Event-Augmented Context for Wrist-Only Manipulation，[arXiv 2609.34893](https://arxiv.org/abs/2609.34893)，2026-09-28）用预训练事件编码器"解释帧间视觉特征变化"作为运动表征——支持"从 RGB 帧差中提取事件式运动特征"的可行性；但 ECHO 依赖真事件相机硬件，本赛只能用其思想（PES）。 | arXiv 2609.34893 |
| F13 | 外部证据三：分层方向 2026 年密集出现（CoIntent 意图-技能专家混合 2026-12-01、Dream What I Can 稀疏视觉规划 [arXiv 2610.24981](https://arxiv.org/abs/2610.24981) 2026-10-18、Fetch My Beer 合成到真实分层策略 2026-09-16、RMTL VLM 奖励微任务学习 2026-06-24），但均为离线研究管线，无一适配"固定 chunk + 串行 chunk 请求"的评测接口——分层在本赛必须以毫秒级小模块形态存在。 | arXiv API 检索 2026-12-08 |

**事实边界不变**：总榜未开、逐任务步骤分权重未拿到、N/标定/GPU 未公布、跨 episode 持久记忆默认禁止。

## 2. 三个灵感词的接口化转译

### 2.1 「仿真到现实迁移」→ 两级降维：渲染级 S3P + 特征级 LWA

物理仿真剪掉后，"仿真"还剩两层可做：

1. **渲染/组合层（S3P）**：本赛的真分布缺口是外观（背景/干扰物/未见物品/人手），不是动力学。把演示的场景分解成"背景/桌面/物体实例/人手"四层，用组合式扰动语法重渲染训练分布——这不需要物理，只需要跨帧一致的层合成（r4 的 I1/DGE 是其逐帧 2D 版，本轮升级为"跨帧一致 + 语法化 + 验证门"）。
2. **特征级"内仿真"（LWA）**：在冻结特征上训一个 <100M 的潜变量前向模型，预测"执行这个 chunk 后特征/相位/成功怎么变"。它不生成动作、不生成像素，只用于①候选 chunk 的脑内试滚仲裁、②离线硬例挖掘。这是 r4 剪掉的"从零世界模型"的最小可行残片：数据就是 33k 演示、标签就是下一帧特征，不需要额外仿真器。

### 2.2 「事件相机」→ 软件伪事件流（PES）

事件相机的三个卖点是运动显著性、高时间分辨率、HDR。30Hz RGB 拿不到后两者，但**运动显著性可以廉价仿真**：`obs_delta_indices` 声明 `[-1, 0]`，策略内部对连续帧做时间对比度（signed frame diff），即得 30Hz"事件帧"。四个直接消费方：

- **接触/释放检测**：腕部相机帧差尖峰 + 夹爪命令跳变，比 EE 速度更锐利、更抗光照（B2 相位边界）；
- **人为干扰检测**：头两路出现"机器人未动但视野内持续运动"或开放词汇检测到手/人 → 触发 HTP 重入（直接攻击五类泛化中最难的人为干扰轴——该轴占每任务 2/10 trials，全挂则单任务成功率封顶 80%）；
- **停滞检测**：活跃相位内运动能量≈0 持续 k 个 chunk → stall 信号（比 r4 的纯 EE 速度阈值更稳）；
- **运动显著性通道**：静态背景产生零事件——把伪事件特征拼进相位分类器/成功头/检索编码器，天然抗背景与干扰物变化（B3）。

成本 ≈ 0（numpy/OpenCV 帧差 + 小卷积编码器，<3ms），且完全在 `obs_delta_indices` 的既有机制内（多声明 1 帧 = 多 1 帧带宽）。

### 2.3 「分层规划」→ 显式任务图 HTP（决策层升级）

r4 的 PPM 是被动分类器（"我现在在哪"）；HTP 把它升级为前瞻控制器（"接下来去哪、何时算到、去不了怎么办"）：

- **离线**：对每任务演示跑 v1 相位切分 → 统计相位转移 → 剪枝成每任务一个 phase DAG（节点带前置条件与退出条件）；
- **在线**：每 chunk 做一次 <10ms 的图决策，四种显式动作——**推进**（发 subgoal token 给 VLA）、**跳步**（后续节点前置条件已满足，如物体已在袋中）、**重复**（当前节点超时未退出 → 重试/regrasp）、**中止**（连续重复失败 → 交给恢复脚本）；
- **重入**：PES 检测干扰 → hold ~0.5s → OCP 重定位 → 图上重新定位（依赖 r4 的随机起点训练）→ 从正确节点继续。三个灵感词在这条闭环里汇合：分层规划（HTP）依赖事件感知（PES）与对象感知（OCP），其鲁棒性由仿真迁移（S3P）训练。

## 3. 创新点清单 v5（在 r4 基础上增删改，每项含动机/差异/可行性/资源/步骤/风险）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 优先级 |
|---|---|---|---|---|---|---|---|---|
| **S3P**（升级自 I1/DGE） | 场景扰动引擎：分层场景图 + 组合扰动语法 + 课程化 + 鲁棒性 harness | B3 五类泛化数据缺口 | r4 DGE 是逐帧 2D 增强；S3P 用跨帧一致的层合成（遮挡/阴影/时序正确），语法可开关、强度可课程 | 高 | SAM-2/开放词汇分割跑一遍 33k episodes（一次性 GPU 天级）；在线合成 CPU；2–3 人 × 2 周 | ① 层分解入库 ② 语法设计（五类各一组）③ 课程训练 ④ harness 一致性门 ⑤ 消融入正式配方 | 层合成伪影、分割漂移；语法可独立关闭 | **P0** |
| **HTP**（升级自 I2/PPM） | 分层任务图：phase DAG + 前置/退出条件 + 推进/跳步/重复/中止 + 干扰后重入 | B1 最后一步失败、B2 长程双手相位、人为干扰轴 | r4 PPM 是被动分类+超时规则；HTP 是显式图上的前瞻决策，subgoal token 前瞻引导 VLA | 中高 | 相位切分离线（已有）；图构建 1 人 × 1 周；subgoal 注入重训 8 卡 × 3–5 天 | ① 挖 DAG ② 节点文本化 ③ subgoal 注入重训 ④ 重入逻辑 ⑤ 单任务 debug | DAG 漏转移（留低概率边 + 未知转移兜底）；跳步误判（前置条件保守） | **P0** |
| **PES**（新增） | 伪事件流：RGB 帧差时间对比度 → 接触/干扰/停滞检测 + 运动显著性特征 | B1/B2 相位边界、人为干扰轴（64/320 trials）、B3 背景鲁棒 | 现有 VLA 用原始 RGB；ECHO 证明事件式运动表征有效但需硬件，PES 是软件版 | 极高 | 无新数据；<3ms 编码器；1 人 × 3–5 天 | ① obs_delta_indices 加 [-1,0] ② 帧差特征接入相位/成功/检索编码器 ③ 干扰检测器（开放词汇手/人 + 运动能量）④ 阈值校准 | 30Hz 帧差粗糙、光照突变误报；时间平滑 + 置信门 | **P0** |
| LWA（新增，stretch） | 潜变量前向模型：特征级脑内试滚仲裁 + 离线硬例挖掘 | B1 候选动作选择盲、B3 难例自动发现 | v1 门控只看特征距离；LWA 看"预测后果"，是 r4 被剪掉的世界模型的最小可行形态 | 中 | 8 卡 × 2–3 天训练；推理 <20ms；1 人 × 2 周 | ① 特征+动作 embedding 数据集 ② 训 2–4 层 transformer ③ 仲裁接入 ④ 硬例回灌 S3P | 特征预测漂移；只仲裁不生成，关闭即回 v1 距离门 | P1 |
| RAM（保留 I3） | 相位索引动作记忆 + 可靠性门控 | B1 终态动作、B4 延迟 | **新证据 F11（RAGu）**：跨域检索尚且有效，本赛是同域检索 | 中高 | 同 r4（FAISS + 投影头，1–2 卡建库） | 同 r4；门控标签可用 LWA 输出增强 | 同 r4（起点差门控回退） | P1 |
| LAG（保留 I4） | 延迟感知部署 + 快慢兜底 | B4 固定 chunk/30Hz/180s | **新依据 F9（§6）**：延迟波动与动作统计可能随成绩公示，稳定性是计分相关项 | 高 | 同 r4 | 同 r4；增加"动作统计监控面板"（异常值/NaN/抖动自检） | 同 r4 | P0 |
| OCP（保留 I5） | 对象中心感知 + 语言重述 | 未见物品/干扰物轴、HTP 重定位的执行器 | r4 已列；本轮明确其新角色：HTP 重入时的"重定位器" | 高 | 同 r4 | 同 r4 | 同 r4 | P1 |

**继续不做**：物理仿真演示生成、事件相机硬件、LLM 在线规划、深度/标定依赖的 3D 重建、跨 episode 持久记忆、在线学习、大规模集成（理由同 r4 + 本轮 §0）。

## 4. 交叉合成：四个模块各占一层，合成 PRC-VLA v2

```text
数据层  S3P（仿真→渲染级）：层合成扰动语法 + 课程 + harness 验证门
            │ 训练分布
感知层  PES（事件相机→软件）：伪事件特征 → 相位/成功/检索/干扰/停滞
            │ 观测增强
决策层  HTP（分层规划）：phase DAG 前瞻调度 + 干扰后重入（OCP 定位）
            │ subgoal token / 恢复触发
仲裁层  LWA（仿真→特征级）：VLA chunk vs 检索 chunk 脑内试滚，选优
            │
执行层  v1 不变：chunk 平滑/限幅 → 30Hz 串行 → 180s 时间预算
```

一句串联：**S3P 让模型在训练时"见过"测试的五类扰动；PES 让模型在测试时"看见"接触与干扰；HTP 让模型在出错后"想得清"该从哪一步重来；LWA 让模型在候选动作间"想得远"一步。**

## 5. 一句话押注

**本轮最值得押注的是 HTP+PES 组合——用任务图做前瞻重规划、用伪事件做接触/干扰感知：它把"步骤分不低但成功率低"的最后一步失败和最难的人为干扰轴（成功率封顶效应）转成可离线验证、成本近零、完全落在 obs→action API 内的增量。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA v2 产物：S3P/PES/HTP/LWA 四层集成设计（r5）

## 0. 版本定位与一句话

**PRC-VLA v2 = v1（相位检索分块 VLA）+ 四个逐层插入的模块**：数据层 **S3P**（场景扰动引擎，源自「仿真到现实迁移」）、感知层 **PES**（伪事件流，源自「事件相机」）、决策层 **HTP**（分层任务图，源自「分层规划」）、仲裁层 **LWA**（潜变量世界模型，stretch）。v1 的相位条件化、检索记忆、成功头、恢复脚本、延迟部署全部保留；HTP 是它们的调度者，PES 是它们的传感器升级。

一句话：**渲染层造扰动、帧差里找接触、任务图上做决策、特征空间里试滚——四件事都不越出 obs→action 接口半步。**

## 1. 事实依据（复核日 2026-12-08）

| 事实 | 对 v2 的影响 | 来源 |
|---|---|---|
| 接口 README 未变（2 commits）；`obs_delta_indices` 支持帧偏移堆叠（≤0、严格递增、缺帧用首帧补齐） | PES 免费获得 `[-1,0]` 两帧做帧差；开头 diff=0 无崩溃风险 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) |
| §6：逐步延迟及其波动、动作统计规律会被记录，可能与成绩一并公示 | LAG 升为计分相关；PES/HTP 的额外计算须在延迟预算内（PES <3ms、HTP <10ms、LWA <20ms） | 同上 |
| 榜单/Runs 直连仍 Coming Soon；32 数据集 lastModified 2026-10-14；unifolm-vla 无新提交 | 无新官方信号；按 r4 计划推进 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[HF collection API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset)、[commits](https://github.com/unitreerobotics/unifolm-vla/commits/main) |
| RAGu：跨域检索引导 VLA 有效（arXiv 2611.10894）；ECHO：事件式运动表征有效但需硬件（arXiv 2609.34893）；Demo2Skill：real2sim 是整篇论文级工程（arXiv 2611.39453）；Dream What I Can：稀疏视觉规划趋势（arXiv 2610.24981） | 支撑 RAM/PES/剪物理仿真/HTP 的外部证据 | arXiv，检索 2026-12-08 |

## 2. 系统总览（v2 数据流）

```text
                        ┌────────────── 训练时（离线，无接口约束）──────────────┐
32×LeRobot ─► 层分解库 ─►│ S3P 扰动语法（五类泛化 × 层变换）+ 课程调度            │
  演示        (一次性)    │ 硬例回灌：LWA 挖掘分歧状态 → 定向扰动语法             │
                        └──────────────────────────────────────────────────┘
                                 │ 训练分布
                                 ▼
  观测 obs ─► 预处理 ─► [PES] 伪事件特征(帧差/运动能量/干扰检测)
                │              │ 接触/停滞/干扰/显著性
                │              ▼
                ├─► 相位分类器 ─► [HTP] phase DAG 决策：推进/跳步/重复/中止
                │                     │ subgoal token / 恢复触发 / 重入
                │                     ▼
                ├─► VLA chunk(相位+subgoal 条件) ─┐
                │                                 ├─► [LWA] 试滚仲裁(候选≥2时) ─► 门控融合
                └─► 检索 top-k(RAM) ─────────────┘        │
                                                          ▼
                                        平滑/限幅/安全检查 ─► action chunk ─► 30Hz 串行
                                                          │
                                        [LAG] N 端口隔离 / 队列 / 超时兜底 / 延迟监控
```

## 3. PES：伪事件流（感知层，P0）

### 3.1 计算（全在策略进程内，零额外接口代价）

```python
# metadata.obs_delta_indices 中，四路相机均声明 [-1, 0]（带宽 +1 帧/路）
def pseudo_events(I_t, I_tm1):
    g0, g1 = gray(I_tm1).astype(np.float32), gray(I_t).astype(np.float32)
    d = g1 - g0                      # signed temporal contrast
    pos, neg = np.clip(d, 0, None), np.clip(-d, 0, None)
    mag  = np.abs(d)
    ener = mag.mean()                # 全图运动能量
    return pos, neg, mag, ener       # 30Hz "事件帧"
```

- 编码器：逐相机 4 通道输入（pos/neg/mag/时间累计）→ 6 层小 CNN（stride 2）→ 64-d token，融合进相位分类器/成功头/检索投影头的输入；<3ms。
- 头两路（480×640）可下采样到 120×160 后再帧差——运动显著性不需要分辨率。

### 3.2 四个消费方

| 消费方 | 信号 | 决策 |
|---|---|---|
| a. 接触/释放检测 | 腕部 `mag` 峰值 + 夹爪命令跳变（5.5→0.0） | 相位边界置信（喂 HTP 退出条件）；比 EE 速度阈值锐利、抗光照 |
| b. 人为干扰检测 | 开放词汇检测器（"hand/person"，每 k=5 chunk 一次，摊销 <20ms）+ 头两路持续运动能量 | 触发 HTP 重入流程（§4.5）；该轴占每任务 2/10 trials，不处理则单任务成功率封顶 80% |
| c. 停滞检测 | 活跃相位内 `ener < ε` 持续 ≥k chunk（ε/k 按任务校准） | 通知 HTP 触发"重复"或轻恢复 |
| d. 运动显著性通道 | 伪事件特征拼接 | 静态背景=零事件 → 相位/成功/检索特征天然抗背景与干扰物变化（B3） |

### 3.3 局限与回退

- 30Hz 帧差 ≠ 异步事件：无微秒时序、无 HDR；对本用途（接触/干扰/停滞）足够（ECHO 的"事件解释帧间变化"思想，非其硬件）。
- 光照突变（开关灯/人影）会全局误报：signed+mag 组合、时间中值滤波、ROI 限制（腕部 ROI 只取夹爪邻域）、与检测器置信取与。
- 观测 `[-1,0]` 在 episode 开头退化为零差：首 chunk 后才有信号，无碍。
- 立体视差：测试头部 2 个 CV 相机与数据集 rectified stereo 的对应未验证、无标定 → 默认不用（保持 r4 边界）。

## 4. HTP：分层任务图（决策层，P0）

### 4.1 离线建图（一次性）

1. 对 32 任务全部演示跑 v1 相位切分（HMM/VQ + DTW，r4 §3.3）。
2. 统计每任务相位一阶转移矩阵 T[phase_i → phase_j] 与时长分布。
3. 剪枝成 DAG：保留转移概率 >5% 且支持数 ≥20 条演示的边；**低概率边（0.5%–5%）保留为"稀有边"**，防止真实测试转移不在图内。
4. 每节点属性：`phase_id`、时长分布（median/q95）、**前置条件**（前序节点完成 + 对象/夹爪状态谓词）、**退出条件**（接触事件(PES-a) / EE 位移达阈 / 成功头概率）。
5. 每节点生成一句 subgoal 文本（"approach the cup", "grasp the handle", "place into the box"，LLM 从任务字符串+相位类型批量生成，人工抽查）。

### 4.2 运行时决策（每 chunk 一次，<10ms）

```python
def htp_decide(self, x, phase, pes, success, t_ratio):
    node = self.locate(x, phase)          # 相位分类器 + DAG 滤波(只允许当前节点出边可达)
    if node.preconditions_fail(x):        # 前置条件谓词(对象在位/夹爪态/前序完成)
        return ("relocate", node)         # 交 OCP 重定位 → 图上重定位
    if node.is_final and success > 0.9:
        return ("hold", node)             # 收尾保持（同 v1）
    if node.exceeded_q95(t_ratio) or pes.stalled:
        if node.retry_count < 1:
            return ("repeat", node)       # 轻恢复(开爪/抬升/重接近)后重试该节点
        return ("abort", node)            # 交给恢复脚本（r4 §6.3 原语）
    if self.satisfied(x, node.next.preconditions) and node.skippable:
        return ("skip", node.next)        # 跳步：后续前置条件已满足(如物体已在袋中)
    return ("advance", node)              # 正常推进：发 subgoal token
```

- **subgoal token 注入**：方案 B（r4 §4.3）——`"task: ... ; step: <node.subgoal>"` 作为语言前缀 + 节点 embedding 走 FiLM；优先语言前缀（改动小），FiLM 做消融。
- **跳步判定保守**：仅当对象级证据（OCP 分割/成功头）确认后续节点前置条件满足；无证据一律 `advance`。
- **与 v1 PPM 的关系**：相位分类器/成功头原样保留为 HTP 的观测输入；r4 的"超时→恢复"规则升级为图上 `repeat→abort` 两级决策。

### 4.3 干扰后重入（三灵感词汇合点）

```python
def on_interference(self, x):             # 由 PES-b 触发
    self.hold(0.5)                        # 冻结当前位姿，避免与人手对抗
    target = self.ocp_relocate(x)         # OCP: 分割+腕部图像重找目标物体
    node   = self.dag_locate_from_state(target, x)   # 从"哪个节点的前置条件现在成立"重定位
    self.resume_from(node)                # 随机起点训练保证中间状态在分布内
```

- hold 只在干扰事件触发，180s 预算下最多容忍 ~3 次全流程重入（每次成本 ≈1.5s）。
- 重入失败（连续 2 次 locate 置信 < 阈值）→ 退回 v1 纯 VLA 行为。

### 4.4 风险与回退

| 风险 | 缓解 | 回退 |
|---|---|---|
| DAG 漏掉真实测试转移 | 稀有边保留 + "未知转移"兜底节点 | 兜底节点行为 = v1（无图决策） |
| 跳步误判（物体假性就位） | 对象级证据 + 保守阈值；跳步只允许"前向 1 节点" | 关闭跳步 |
| subgoal 文本与测试指令冲突 | subgoal 是策略内部前缀，不替换 `observation.language` | 去掉前缀，仅留节点 embedding |
| 重入把已完成状态破坏 | hold 优先、恢复动作限速限幅（r4 §6.3） | 关闭重入，仅保留 hold |

## 5. S3P：场景扰动引擎（数据层，P0）

### 5.1 分层场景表示（一次性，GPU 天级）

- 对每条演示的每 k=15 帧：SAM-2 类视频对象分割 → 物体实例层（跨帧 ID 一致 + alpha mask）；开放词汇分割 → 背景层（去掉桌面工作区）、桌面纹理层；真实人手片段库（自采 + 公开手部视频，含投影阴影）。
- 存储：层索引 + 资产库（背景 200+、桌面纹理 100+、可替换物体来自其他任务与公开 3D 渲染资产、人手片段 50+）。

### 5.2 组合扰动语法（五类泛化各映射一组）

| 轴 | 语法（层 × 变换） | 跨帧一致性 | 建议占比 |
|---|---|---|---|
| 位置变化 | 物体实例层整体平移/旋转（同一变换作用于该层所有帧） | 层级一致 → 遮挡/阴影同步移动 | 30% |
| 干扰物 | 从干扰物库选 1–3 个贴入桌面非操作区（带接触阴影） | 干扰物有自身微小运动（呼吸式抖动） | 20% |
| 背景差异 | 背景层整体替换 + 光照场重映射 | 同一背景贯穿整条 episode | 20–30% |
| 未见物品 | 目标物体层替换为他任务/3D 资产（语言不变） | 同一替换资产贯穿全 episode | 10–20% |
| 人为干扰 | 人手片段插入头/腕视野（时段 1–3s、遮挡目标物或 EE） | 片段内部时序真实 | 10% |
| 通用 | 光度/模糊/压缩/相机 dropout/语言改写（r4 已有） | — | 全局 |

- 关键差异（vs r4 DGE）：**对"层"施加时间相干变换**，同一 episode 内背景不闪烁、物体替换不跳变——逐帧独立增强会破坏 VLA 的时序一致性学习。
- **课程**：前 30% epoch 弱扰动（仅通用），30–70% 线性加入各类语法，70–100% 全语法；每语法独立开关。

### 5.3 鲁棒性 harness（离线验证门，E10）

- 在留出集上测相位分类器/成功头/检索投影头在每类语法下的**预测一致性**（与 nominal 预测的翻转率/KL）。
- 一致性不过门的语法 = 只加噪声，不开进正式配方（语法级开关保证可回退）。

## 6. LWA：潜变量前向模型仲裁（仲裁层，P1 stretch）

### 6.1 规格

- 输入：冻结 DINOv3 特征（4 路池化拼接，1024–2048d）+ proprio（EE pose/夹爪，12d）+ 候选 chunk embedding（flow 头中间表征池化，或 chunk 的 16 点降采样）。
- 输出：下一特征 Δẑ、相位转移概率分布、成功 logit。
- 结构：2–4 层 transformer（d=512），<100M 参数；训练目标 = 特征空间 cosine/L2 + 相位转移 CE + 终态 BCE（33k 演示直接有标签）。
- **不预测像素、不生成动作**——只做"这个 chunk 执行下去会怎样"的判别。

### 6.2 仲裁算法（候选 ≥2 时才运行，<20ms）

```python
def lwa_arbitrate(self, x, candidates):   # candidates: [a_vla, a_ret, ...]
    scored = []
    for a in candidates:
        z1, p_trans, s = self.lwm(x.feat, a)
        gain = (p_trans[node.next] - p_trans[node]) + 0.5 * (sigmoid(s) - sigmoid(s_now))
        scored.append((gain, a))
    scored.sort(reverse=True)
    if scored[0][0] - scored[1][0] < tau:  # 分不清 → 保守退回距离门控
        return self.ram_gate(x, candidates)
    return scored[0][1]
```

### 6.3 副产品：离线硬例挖掘

遍历留出集，找"LWA 预测相位转移 vs 实际转移"分歧大的状态聚类 → 按聚类选择 S3P 扰动语法做定向增强（分歧大多来自干扰/背景类状态）。

### 6.4 门控

- 仅在 E11 验证仲裁胜率 >55%（vs v1 距离门控）后启用；关闭即回 v1。绝不替代 VLA 生成动作，只在既有候选间选择。

## 7. 集成伪代码：get_action（v1 → v2 标注插入点）

```python
class PRCPolicyV2(PRCPolicy):                  # 继承 r4 §5 骨架
    OBS_KEYS = {**PRCPolicy.OBS_KEYS,
                # 相机全部改为 [-1, 0]，供 PES 帧差（带宽 +1 帧/路）
                "observation.images.cam_left_high":  [-1, 0],
                "observation.images.cam_right_high": [-1, 0],
                "observation.images.cam_left_wrist": [-1, 0],
                "observation.images.cam_right_wrist":[-1, 0]}

    def get_action(self, obs):
        x = self.preprocess(obs)
        self.history.append(x)

        # [v2·PES] 伪事件特征（<3ms）
        pes = self.pes(x)                      # 接触峰/运动能量/干扰事件/显著性 token
        x.feat = concat(x.feat, pes.sig)       # 拼进相位/成功/检索编码器输入

        # [v2·HTP] 图决策（<10ms，替换 v1 的"分类+超时规则"）
        decision, node = self.htp_decide(x, pes, t_ratio=self.time_ratio())
        if decision == "hold":    return self.hold_chunk(x)
        if decision == "relocate":return self.relocate_chunk(x)   # OCP + 重入
        if decision == "repeat":  return self.light_recovery(x)   # 轻恢复原语
        if decision == "abort":   return self.recovery_chunk(x)   # r4 §6.3 恢复脚本

        # VLA chunk（相位 + subgoal 条件）
        a_vla = self.model.predict(x, phase=node.id, subgoal=node.text)

        # 检索候选（RAM，v1 不变）
        cands = [a_vla]
        if self.retrieval_enabled(node):
            a_ret, meta = self.retrieve(x, node)
            if a_ret is not None: cands.append(a_ret)

        # [v2·LWA] 候选仲裁（候选≥2 且已过 E11 门；否则 v1 距离门控）
        a = cands[0] if len(cands) == 1 else self.arbitrate(x, node, cands)

        a = self.smooth_and_clip(a, x)         # 安全：限幅/限速/首步贴状态
        return self.assemble(a)                # meta.token + 控制空间键 + pivot 零
```

**延迟预算复核（T_a=25）**：预处理 ~5ms + PES ~3ms + HTP ~10ms + VLA 100–300ms（FP8/编译后目标 <200ms）+ 仲裁 ~20ms + 检索 ~10ms → p99 目标 <300ms 维持（r4 LAG 门不变）；干扰检测器每 5 chunk 摊销。

## 8. 实验矩阵（v2 新增 E8–E11；E1–E7 同 r4）

| # | 实验 | 目的 | Go/No-Go 门 |
|---|---|---|---|
| E8a | PES 接触检测 | 伪标签 = 夹爪命令跳变 ±2 帧 | 腕部帧差峰 F1 ≥ 0.85 |
| E8b | PES 干扰检测 | 自标 200 段人手干扰片段 | precision ≥ 0.8 / recall ≥ 0.7 |
| E8c | PES 停滞检测 | 演示回放注入卡死 | 误报 < 5%、漏报 < 10% |
| E9a | HTP 建图 | 32 任务 DAG 覆盖率 | 演示转移 ≥95% 被 DAG（含稀有边）覆盖 |
| E9b | HTP 重定位 | 从演示中间帧+扰动启动 | 节点定位准确率 ≥ 90%；重入后完成率高于纯 VLA 基线 |
| E9c | HTP 端到端 | 单任务 debug（不计分） | 步骤分 +5、last-mile 成功率 +3pp（继承 r4 门） |
| E10 | S3P harness | 五类语法一致性 | 分类器/成功头翻转率 < 10%；留出场景 +5pp 且 nominal 不降 >2pp |
| E11 | LWA 仲裁 | 演示内 next-feature 余弦 ≥ 0.9 | 仲裁胜率 > 55%（vs 距离门控）；延迟增量 < 20ms；不过门则关闭 |

**消融顺序更新**：基线 → +S3P → +PES（a/c/d）→ +HTP（含重入）→ +RAM（距离门）→ +LWA（替换门）→ +LAG 调优。每步保留 checkpoint，不过门即回退（r4 §9.3 不变）。

**评测预算策略不变**：S1 前不烧完整 32 任务评测；单任务 debug + 留出集过门才进完整评测池；每日时段 A/B，取最佳完整轮次（r4 §5/§9.2）。

## 9. 风险与回退（v2 增量）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| PES 光照突变全局误报 | 干扰/停滞误触发 | ROI 限制 + 时间中值滤波 + 检测器置信取与 | 关 PES-b/c，保留 d 通道 |
| HTP DAG 与测试转移不符 | 决策错误放大 | 稀有边 + 未知转移兜底 + 保守跳步 | 兜底节点 = v1 行为 |
| 重入破坏已完成状态 | 已拿步骤分回吐 | hold 优先 + 限幅 + 最多 3 次 | 关重入仅保留 hold |
| 层合成伪影伤训练 | nominal 退化 | 语法级开关 + harness 门 + 课程 | 关该语法 |
| LWA 特征预测漂移 | 仲裁选错 | 只仲裁不生成 + 分数差阈值 tau | 关 LWA 用距离门 |
| 累计延迟超预算 | §6 可信度受损 | 全模块预算化（§7）+ LAG 兜底 | 关 PES-b（最贵项）/降仲裁频率 |

## 10. 资源与时间增量

| 项 | 估算 |
|---|---|
| PES | 1 人 × 3–5 天；无新数据；推理 <3ms |
| HTP | 1 人 × 1.5–2 周（建图 3 天 + 注入重训 8 卡 × 3–5 天 + 单任务验证） |
| S3P | 2–3 人 × 2 周；一次性分割 GPU 天级；在线合成 CPU |
| LWA | 1 人 × 2 周；8 卡 × 2–3 天训练；stretch，排在 RAM 门控验证之后 |
| 与 r4 路线图合并 | S2 数据引擎 → S3P；S3 相位/恢复 → HTP+PES；S4 检索/延迟 → RAM+LWA+LAG；总周期不变（6–8 周） |

## 11. 来源（检索日 2026-12-08）

- 官网/榜单/Runs：https://unibot.unitree.com/ 、…/leaderboard.html 、…/runs.html（榜单仍 Coming Soon）
- 提交接口（README §1–§6，含延迟与动作统计公示条款）：https://github.com/unitreerobotics/unibot_submission
- 接口示例：https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py
- 数据集合（32 个，lastModified 2026-10-14）：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
- 基线（最后提交 2026-01-29）：https://github.com/unitreerobotics/unifolm-vla/commits/main
- 规则手册/FAQ（r4 已核，本轮未变）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 、https://scnhkkqlu12w.feishu.cn/wiki/ZkSmwLaWOiTc0hkcZ2Ichciinid
- RAGu：https://arxiv.org/abs/2611.10894（2026-11-07）
- ECHO：https://arxiv.org/abs/2609.34893（2026-09-28）
- Demo2Skill：https://arxiv.org/abs/2611.39453（2026-11-29）
- Dream What I Can：https://arxiv.org/abs/2610.24981（2026-10-18）
- CoIntent（arXiv API 标题检索，2026-12-01）、Fetch My Beer（2026-09-16）、RMTL（2026-06-24）：arXiv API 检索记录

## 12. 一句话押注

**PRC-VLA v2 的胜负手是 HTP+PES：任务图前瞻重规划 × 伪事件接触/干扰感知——两者合计 <15ms 延迟、无需新数据、每一步都有离线验证门，直接把可见榜单"步骤分 30.6 / 成功率 30.6"里最后一步的失败与人为干扰轴的 20% 封顶效应转成成功率。**
<!-- ARTIFACT:END -->