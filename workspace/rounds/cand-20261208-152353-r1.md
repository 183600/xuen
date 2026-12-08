# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r10 · 承接 r9；新循环第 2 轮）

**本轮灵感词**：ROS2 / 用户体验 / 成功率
**一句话结论**：三个词全是"系统词"而不是"算法词"——ROS2 字面版被剪（官方提交栈是 msgpack+websockets，选手侧没有 ROS 的位置），但它的 **lifecycle/action-server/QoS/watchdog** 四个概念恰好补上 v6-MTS 缺的骨架，深化为 **LCM（生命周期与并发管理器）**；"用户体验"在评测里只有两个用户——**评测系统**（延迟稳定性、动作形态、token 合规，官方 §6 明说这些数据"可能与成绩一起展示"→ **QIX 信用工程 + PFB 预取双缓冲**）和**干扰员**（HIR 已覆盖）；"成功率"不是要新算法，而是把目标函数拆开——**180 秒超时**是被忽视的失分源（→ **TBM 时间预算管理**，用官方 33k episodes 的时长统计做 ETA 与重试 EV 决策），**5 类泛化场景均匀 2/10 份额**是被忽视的杠杆（→ **GSD 场景预算分解**：32 任务同场景 +30pp = 总榜 +6pp，"未见物品 × DEX 解析抓取"杠杆最大）。v7 = v6 算法层（WLA-A/STC/DEX/VAV）原封不动 + 执行决策管理层 EDM（LCM/QIX/TBM/GSD）。

**与上一轮的关系**：v6 的 WLA-A/STC/DEX/VAV 全部保留为算法层；本轮不做新算法，把 MTS 升级为 LCM、LAG 并入 LCM 看门狗、HTP 并入 TBM 决策层、XPR 并入 QIX 报告，并新增 GSD 作为资源分配框架。同时依据本轮核查更新事实 F53–F58（官方栈细节、149 个 G1_Dex1 数据集、WLA 自带同栈 server、ER-1 空间理解 benchmark、挑战赛数据集 collection 精确 32 项）。

## 0. 先做减法：字面版为什么被剪/怎么转译

| 灵感词字面版 | 判定 | 依据（本轮核查 2026-12-08） |
|---|---|---|
| 用 ROS2 搭建提交系统 | **剪（协议不匹配）** | 官方 requirements 只有 numpy/msgpack/websockets/Pillow；PolicyService 是纯 Python websocket 服务；选手不接触机器人本体，无需 DDS/节点图。降维为**生命周期工程**：ROS2 的 lifecycle/action/QoS/watchdog 思想移植到 asyncio 实现（LCM）。 |
| 面向人类用户的交互体验 | **剪（无人类用户）** | 评测全程无真人交互对象；语音/对话通道不存在。降维为**两个真实用户**：①评测系统（延迟/动作形态/合规 → QIX）②人为干扰场景的干扰员（让行优雅度 → HIR 已有，本轮只补"停顿上限"口径）。 |
| 把成功率刷高 | **升维（目标函数而非模块）** | 成功率 = (1/32)Σ_t(1/5)Σ_s R_{t,s}。两个被忽视的结构性失分：超时（180s 内未完成，任务数据集显示大量任务 P90 接近上限）与泛化场景掉点（LIBERO-Plus：扰动下 95%→<30%）。转译为 TBM（时间预算）+ GSD（场景预算）。 |
| 世界模型主控（再确认） | **维持 P2** | WLA README 自称 "interaction-centric world modeling"，ER-Flow 做图像点预测——官方已在骨干内做世界建模；外挂 WAM 主闭环的算力/时延账仍不成立。 |

三问过滤器复核：LCM ① 纯工程，无额外传感器/模型 ② asyncio 后台，主前向不阻塞 ③ p99/超时率/串扰数可验证；QIX ① 无新模型 ② <1ms/步整形 ③ NaN/跳变/延迟 CV 可验证；TBM ① 只用数据集时长统计+VAV progress ② 决策 <1ms ③ 超时失败率可验证；GSD ① 只调数据配比 ② 训练期 ③ 分场景成功率可验证。全部通过。

## 1. 事实更新（检索日 2026-12-08）

| # | 更新 | 来源 |
|---|---|---|
| F53 | 提交协议细节确认：依赖 `numpy/msgpack/websockets/Pillow`；`PolicyService` 单策略部署；`meta.token` 每步校验 + `UNIBOT_SUBMISSION_TOKEN` 环境变量握手；obs 原生 [480,640,3]，`image_resize` 由评测端 cv2.resize；`obs_delta_indices` 偏移 ≤0、严格递增、不足补首帧；N 个连续端口（8765 起，N 另行公布）官方给两种方案：每端口独立进程（最稳）/ 共享模型+调度（省显存）；**§6 交互质量与结果可信度：每步延迟及变异性、动作统计规律会被记录，"可能与已发布结果一起展示"**。 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读） |
| F54 | HF `unitreerobotics` 已有 **263 个数据集，G1_Dex1_* 达 149 个**；官方 collection `unibot-v1-challenge-dataset` 精确含 **32 个挑战任务数据集**（与 v6 §10 清单逐一对应）+ `unibot`/`unifolm` 两项；另存在大量**近邻任务族**（Fold_Socks/Fold_Clothes/Fold_Paper_Planes/Fold_The_Paper_Box、Pour_Drink/Pour_From_Bottle/Pour_Medicine、Store_Coins/Store_Cola/Store_Socks/Store_Camera、Hang_Keys/Hang_Hat/Hang_Pants、Connect_The_Network_Port、Open_Bottle_Cap、Stack_Block、Wipe_Table/Erase_Board、Conveyor_Color_Classification、Sort_The_Pills、Color_Category 等）与**官方仿真数据**（`unitree_sim_isaaclab_usds`，2026-12-03 更新；DiverseManip_DualArm/SingleArm_128x/256x、PickPlace*_Sim、StackRygBlock_Dataset_Sim）。 | [HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[HF org](https://huggingface.co/unitreerobotics)（API 直读） |
| F55 | **UnifoLM-ER-1-4B** 公布：Qwen3-VL-4B 基座、500 万+样本（图像点预测/检测/多图推理/2D 轨迹预测/3D 检测/多图空间 QA 共训）；空间 benchmark：Where2Place **82.0**、RefSpatial-Bench **61.7**、RoboSpatial 73.1、EmbSpatial 73.1、RoboVQA 62.4，开源 VLA 系第一梯队。**UnifoLM-ER-Flow** 做图像点预测（交互中心世界建模）。WLA README 明确 "interaction-centric world modeling" 且与 ER 同族——WLA 的 VLM 骨干自带空间理解能力，v6 的 VAV"复用自家 VLM"有实测底气。 | [ER-1 模型卡](https://huggingface.co/unitreerobotics/UnifoLM-ER-1)、[WLA README](https://github.com/unitreerobotics/unifolm-wla) |
| F56 | **WLA 仓库自带与挑战赛同栈的部署模板**：`model_server/action_server_wbc_msgpack_unitree.py`（websocket/msgpack action server，Unitree G1 WBC 客户端）+ `unifolm_wla_action_adapter.py`（Dex1 `_ACTIVE_SLOT_SPECS` 镜像 unitree.yaml）+ `eval_local_episode_wbc_msgpack_server_only.py`（本地整 episode 评测）。WLA→挑战赛的 server/adapter 不用从零写。 | [WLA train docs](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md) |
| F57 | 官网 leaderboard/runs 仍为 JS 空壳（无数据可读）；真实榜单、逐任务步骤分公式、N、评测 GPU 依旧不可得。"榜首 <30%"只能引用占位榜 20.5%–29.7% 作难度参考。 | [unibot.unitree.com](https://unibot.unitree.com/) |
| F58 | `unitreerobotics/unitree_sdk2` 存在（C++ SDK）；`unitree_ros2` 不在该 org 下（raw 404）；进一步确认提交链路与 ROS2 无关，ROS2 只能作为选手内部工程思想来源。 | GitHub raw 探测（2026-12-08） |

**事实边界不变**：真实榜单未开、步骤分权重未知、N/评测 GPU/相机标定方式未公布；每任务 10 次全部落在 5 类泛化场景（各 2 次），没有无扰动基线场景。

## 2. 三个灵感词的接口化转译

### 2.1 「ROS2」→ LCM：生命周期与并发管理器（不引入 ROS2，只借思想）

官方给两种部署方案，方案 2（共享模型）必须自己写调度；方案 1（每端口独立进程）在 6B 模型 × N 机器人的显存账下大概率不可行。LCM 把 ROS2 的四个成熟概念移植到 asyncio：

| ROS2 概念 | LCM 对应 |
|---|---|
| Lifecycle node（UNCONFIGURED→INACTIVE→ACTIVE→FINALIZED） | session 状态机 INIT→READY→ACTIVE→HOLD→DEGRADED→READY |
| Action server（goal/feedback/preempt） | chunk 生成是可抢占目标：DSB/HIR/VAV 触发时取消当前前向与预取 |
| QoS（reliable / best-effort / deadline） | 动作流实时优先；VAV-L 可丢；日志尽力 |
| Watchdog / bond | 推理超时（>500ms）→ DEGRADED → 安全 hold 或重放上一 chunk 尾部 |

LCM 新增 **PFB 预取双缓冲**：chunk 执行窗（T_a=10 步 × ~0.2s ≈ 2s）远大于 WLA 前向（~0.15s），执行期间后台预取下一 chunk；下次 `get_action` 直接命中缓存（<30ms），未命中才现场前向。这直接改善 §6 的延迟稳定性指标。预取的唯一风险是扰动：DSB/HIR 触发必须丢弃预取并抢占——这正是 action-server 抢占语义的用武之地。

### 2.2 「用户体验」→ QIX：评测信用工程

§6 说得直白：延迟稳定性、动作形态、统计规律会与成绩同展示。QIX 做：

1. **动作整形器**：NaN/Inf 兜底、越界裁剪（工作区盒）、每步 |ΔEE| 速率钳制（防跳变）、非抓取相位低通平滑；每步带 `meta.token`。
2. **PFB 延迟平滑**：见上；延迟直方图自监控。
3. **Episode 报告（原 XPR）**：JSONL 时间线（相位/验证事件/失败路由/耗时），用于 E36 复盘与提交文档。
4. **干扰员体验**：HIR 的让行停顿上限 ≤3 次/episode、单次 ≤300ms（沿用 v5 口径），行为"礼貌"但不过度停顿。

### 2.3 「成功率」→ TBM + GSD：目标函数的工程化

**TBM 时间预算管理**：每 episode 180 秒。数据集统计（33,276 episodes 带时间戳）给每任务时长分布 F_t；episode 内 VAV-S progress + SKL 相位给剩余工作 ETA。决策规则：

- `τ_remaining < ETA + 安全边际` → SPRINT 模式（跳过可选验证：VAV-L 减半、重抓只 1 次、CAV 保守全开）；
- 子目标失败后：重试当且仅当 `p_retry × 1[d_retry + ETA' ≤ τ]` 的期望收益 ≥ 继续替代路径（解析 EV，见产物 §4）；
- episode 临近超时且注定失败 → 安全收尾（收回初始位形），避免超时中断在危险位形。

**HTP 并入 TBM**（继续/重试/放弃统一为一个决策函数）；**LAG 并入 LCM**。

**GSD 泛化场景预算分解**：10 次运行 = 5 场景 × 2，场景均权。杠杆数学（产物 §5 详推）：

- 32 任务在同一场景平均 +Δpp → 总榜 **+Δ/5 pp**；
- 单任务单场景 +20pp → 总榜仅 +0.125pp；
- 因此"逐任务精修"是低杠杆陷阱，"跨任务同场景"才是高杠杆——按场景分配资源，不按任务分配。

| 场景 | 份额 | 主失效模式 | 对策承接 |
|---|---|---|---|
| 位置泛化 | 2/10 | 锚定偏移 | DEX-A/OCP（已有） |
| 干扰物 | 2/10 | 抓错目标 | VAV 目标确认（已有） |
| 桌面背景 | 2/10 | 分割/匹配漂移 | WLA-A 近邻数据 + 颜色域增强（本轮新增配比子项） |
| 未见物品 | 2/10 | 端到端 OOD 掉点最大 | **DEX 解析抓取天然分布无关**——这是 DEX 的最大卖点 |
| 人为干扰 | 2/10 | 物体被移动后失锚 | HIR（已有） |

## 3. 创新点清单（r10 增量：+LCM/QIX/TBM/GSD；WLA-A 增近邻配比；修剪 HTP/LAG/MTS/XPR）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 优先级 |
|---|---|---|---|---|---|---|---|---|
| **WLA-A**（保留+增强） | WLA-1.0-Base 6B 接口适配 + 微调；**新增：149 个 G1_Dex1 中按任务族聚类取近邻任务做辅助训练配比**（如 FoldTowel←Fold_Socks/Fold_Paper_Planes）；官方 model_server msgpack 模板直接改 | 同源基座是最强先验；32 任务仅 169h，近邻任务+官方 Isaac Lab 仿真数据是白拿的分布外增强 | v6 只做 32 任务微调；本轮加"任务族近邻配比"与仿真数据，直指背景/未见物品泛化 | 高（官方 24GB 可跑，模板现成） | 1 人×1.5 周 + 8 卡×2–4 天 | ① adapter（E34a）② zero-shot（E34b）③ 32 任务微调 ④ +近邻配比（E40） | 负迁移→配比扫描；语义错→单测 | **P0** |
| **STC**（保留） | 在线时空自标定 | 同 v6 | 不变 | 高 | 同 v6 | 同 v6 | 置信度门+名义回退 | **P0** |
| **DEX**（保留+卖点强化） | 夹爪抓取端口；**本轮明确其"未见物品泛化"主卖点**：反极点/几何候选不依赖训练分布 | 未见物品 2/10 份额是端到端 OOD 最痛处；解析几何天然免疫 | 算法不变；定位从"抓取精度"升为"OOD 抓取兜底" | 高 | 同 v6 | 同 v6 | 限幅+相位门 | **P0** |
| **VAV**（保留+底气更新） | VQA 过程验证 | F55：WLA 的 ER 同源骨干 Where2Place 82/RefSpatial 61.7，空间问答能力实测在开源第一梯队 | 算法不变；可行性证据从"应然"变"实然" | 高 | 同 v6 | 同 v6 | conformal 2% FP | **P1** |
| **LCM**（升级 MTS+LAG） | 生命周期状态机 + action 抢占 + QoS 分级 + 看门狗 + **PFB 预取双缓冲** + 多端口调度 | 共享后端是必然选择；§6 延迟/稳定性是公开信用指标；chunk 执行窗 2s >> 前向 0.15s，预取空间巨大 | MTS 只做了 session 隔离与队列；LCM 加状态机/抢占/预取/降级链，ROS2 四概念移植 asyncio | 高（官方 model_server 模板改） | 1 人×4 天 | ① session 状态机 ② 预取+抢占 ③ 看门狗/降级 ④ 多端口 batching ⑤ E37 | 预取陈旧→扰动即丢弃；并发阻塞→动态 batching+VLM 限流 | **P0** |
| **QIX**（新增，吸收 XPR） | 动作整形（NaN/越界/速率/平滑）+ token 合规 + 延迟自监控 + episode 报告 | §6 信用指标；一次 ACTION REJECTED 或 NaN 可疑动作可能毁掉整场评测 | v5/v6 无显式动作出口合规层；报告原 XPR 独立模块并入 | 高（纯工程） | 1 人×3 天 | ① 整形器 ② 延迟直方图 ③ JSONL 报告 ④ E38 | 过度平滑伤精度→抓取相位跳过低通 | **P0** |
| **TBM**（新增，吸收 HTP） | 180s 时间预算：任务时长先验（数据集统计）+ ETA（VAV progress）+ 重试 EV 决策 + SPRINT 模式 + 安全收尾 | 超时是隐形失分源；HTP 只管"继续/重试"不管全局时间账；重试的时间成本无人核算 | 把 HTP 的局部决策升为全局时间预算最优；决策是解析 EV 计算，无训练 | 高 | 1 人×3 天 + 数据集时长统计 1 天 | ① F_t 统计 ② ETA 模型 ③ EV 决策 ④ SPRINT ⑤ E39 | ETA 估偏→保守边际；SPRING 跳过关键验证→白名单只跳可选 | **P1** |
| **GSD**（新增，框架） | 5 场景预算分解 + 按场景（非按任务）分配资源 + 近邻数据配比 + DEX-未见物品定位 | 10 次全在泛化场景；逐任务精修是低杠杆陷阱 | 不是模块，是资源分配框架与实验口径（E36 分析按场景切分） | 高 | 0（分析框架）+ E40 实验 | ① 分场景评测口径 ② 资源排序 ③ E36 报告模板 | 场景间对策冲突→分场景消融 | **P1** |
| CAV/PRP/DSB/SKL/PES/OCP/HIR（保留） | v5/v6 既有层 | 同 v6 | HIR 停顿口径并入 QIX | 同 v6 | 同 v6 | 同 v6 | 同 v6 | P0/P1 |
| FSC/RAM-CX/LWA/TFE/TSD-A/VAV-P（维持） | 检索/仲裁/MoE/特权头/测试时选择 | WLA 6B + ER 骨干已覆盖大部分；先跑基座 | 维持 P2，按 E34 缺口开启 | 中 | 同 v6 | 不变 | 叠加过重 | **P2** |

**剪除/合并记录**：ROS2 字面集成、面向人类交互体验、世界模型主控（本轮 §0）；**HTP→TBM、LAG+MTS→LCM、XPR→QIX**（本轮）；TSD-B→VAV-F、SPX→HIR（r9）；多指灵巧/交互式 VQA/标定板/移动操作（r9）。清单从 v6 的 21 个活跃 ID 收敛到 **13 个**（P0×5：WLA-A/STC/DEX/LCM/QIX；P1×4：VAV/TBM/GSD/HIR 等既有层；P2×4）。

## 4. 交叉合成：WLA-AAL + EDM v7 一页图

```text
基座层   UnifoLM-WLA-1.0-Base 6B（ER 同源 VLM 骨干 + DiT action expert）
            │  WLA-Adapter（54/60 维 ↔ 挑战赛接口，官方 msgpack 模板改）
            │  微调：32 任务 + 近邻任务族配比 + Isaac Lab 仿真（GSD 配比）
            ▼
对齐层   STC 时空自标定 → DEX 抓取端口（未见物品 OOD 兜底）→ VAV 过程验证
            ▼
决策层   TBM 时间预算（ETA/重试 EV/SPRINT/安全收尾，吸收 HTP）
            │  GSD 场景预算（5 场景 × 2/10 份额，按场景配资源）
            ▼
执行层   LCM 生命周期/抢占/QoS/看门狗/PFB 预取（吸收 MTS+LAG，ROS2 思想）
            │  QIX 动作整形/token/延迟监控/episode 报告
            ▼
部署层   N 端口共享后端（asyncio，官方方案 2）
```

一句串联：v5 不制造失败，v6 先对齐再行动，**v7 把 180 秒和 10 次运行当预算花**——时间有账（TBM），场景有份额（GSD），进程有状态（LCM），出口有质检（QIX）。

## 5. 一句话押注

**本轮最值得押注 LCM 的 PFB 预取 + TBM 时间预算这对零训练组合**：前者把每步响应从 ~150ms 尖峰压到 <30ms 平稳，直接稳住官方 §6"与成绩同展示"的信用指标；后者用官方 33k episodes 的时长统计把重试/收尾的时间账算清，回收超时失分（若超时失败回收 10pp → 总榜 +2pp）。GSD 的分析结论——**DEX×未见物品是最大单点杠杆（32 任务同场景 +30pp = 总榜 +6pp）**——指导下一轮资源优先级。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA v7（WLA-AAL + EDM）产物：执行决策管理层 LCM × QIX × TBM × GSD（r10）

## 0. 版本定位与一句话

**PRC-VLA v7 = UnifoLM-WLA-1.0-Base 6B（骨）+ WLA-Adapter（接口）+ AAL 对齐层（STC/DEX/VAV，v6 原样）+ EDM 执行决策管理层（LCM/QIX/TBM/GSD，本轮新增）+ v5 既有层（CAV/PRP/DSB/SKL/PES/OCP/HIR）**。

一句话：**v6 让模型先对齐再行动；v7 让 180 秒和 10 次运行变成预算——时间有账（TBM）、场景有份额（GSD）、进程有状态（LCM）、动作出口有质检（QIX）。**

本轮是工程收口轮：算法层零新增，所有增量都是零训练、可单机验证、失败可回退的系统性模块；直接依据是本轮核查出的三条新事实——官方 §6"延迟与动作统计可能与成绩一起展示"、官方数据集扩容到 149 个 G1_Dex1（近邻任务白拿）、WLA 仓库自带同栈 msgpack server 模板。

## 1. 事实依据（复核日 2026-12-08）

| 事实 | 对 v7 的影响 | 来源 |
|---|---|---|
| 提交栈 = numpy/msgpack/websockets/Pillow；PolicyService 单策略；`meta.token` 每步校验；obs 原生 [480,640,3]（cv2.resize 服务端）；offsets ≤0 严格递增、不足补首帧；N 连续端口 8765 起，官方方案 1（独立进程）vs 方案 2（共享模型+自写调度）；**§6：每步延迟及变异性、动作统计规律被记录，可能与成绩同展示** | LCM 用方案 2 + PFB；QIX 出口合规成为"信用分"级需求；token 双处携带进 QIX 清单 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) |
| HF unitreerobotics：263 数据集，G1_Dex1_* 149 个；`unibot-v1-challenge-dataset` collection 精确 32 任务；近邻任务族（Fold_*/Pour_*/Store_*/Hang_*/Connect_The_Network_Port/Stack_Block/Wipe_Table…）；官方仿真 `unitree_sim_isaaclab_usds`（12-03 更新）+ DiverseManip_* + *_Sim | WLA-A 微调加"近邻任务族配比"；GSD 背景/未见物品场景的数据对策；33k episodes 时长统计是 TBM 的先验来源 | [HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[org API](https://huggingface.co/unitreerobotics) |
| UnifoLM-ER-1-4B：Qwen3-VL-4B、5M 样本、Where2Place 82.0 / RefSpatial-Bench 61.7 / RoboSpatial 73.1 / EmbSpatial 73.1 / RoboVQA 62.4（开源第一梯队）；ER-Flow 图像点预测；WLA 自称 interaction-centric world modeling、与 ER 同族 | VAV 复用 WLA 自带 VLM 的空间验证能力有 benchmark 实证；仍不引入第二模型（合规） | [ER-1 卡](https://huggingface.co/unitreerobotics/UnifoLM-ER-1)、[WLA README](https://github.com/unitreerobotics/unifolm-wla) |
| WLA model_server：`action_server_wbc_msgpack_unitree.py`（websocket/msgpack，G1 WBC 客户端）+ `unifolm_wla_action_adapter.py`（Dex1 slots）+ 本地整 episode 评测脚本 | LCM/server 直接在其上改，适配周降为 3–4 天 | [WLA train docs §Model Server](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md) |
| 官网 leaderboard/runs 为 JS 空壳；真实榜单/步骤分公式/N/GPU 未公布；占位榜 20.5%–29.7% 仅作难度参考 | baseline 必须自建；GSD/TBM 的收益以自家 E 矩阵度量 | [unibot.unitree.com](https://unibot.unitree.com/) |
| 规则不变：单模型、32 任务、每任务 10 次=5 场景×2、180s、平均成功率→步骤分→提交日期平局规则 | GSD 的份额数学成立；TBM 的 180s 预算成立 | 官方手册（r9 核实，本轮无变化） |

**v6 保留证据（浓缩）**：HERO 2.44cm（DEX 残差）、HECK/SyncHeC 无标定板自标定（STC）、ALVA/RoboProcessBench/Guardian（VAV 问题集/保守校准）、CoFreeVLA/HABIT（CAV/HIR）、LIBERO-Plus 95%→<30%（GSD 扰动掉点）。完整表见 r9 快照。

## 2. LCM：生命周期与并发管理器（P0，吸收 MTS+LAG）

### 2.1 session 状态机（ROS2 lifecycle → asyncio）

```text
INIT ──reset()──▶ READY ──get_action()──▶ ACTIVE ──┐
   ▲                 ▲  │                          │ DSB/HIR/VAV 触发
   │                 │  └──HOLD(≤300ms)─────────────┘
   └───── episode 结束/异常 ─── DEGRADED(看门狗超时/NaN)
```

- 每**端口**一个 session（session_id=port）；`reset()` 清空 buffer/future/相位/报告，回到 READY。
- **HOLD**：安全停顿态，输出保持位形（v5 safe_hold）；HIR 让行、VAV-L 等待都在此态，单次 ≤300ms、每 episode ≤3 次（QIX 口径）。
- **DEGRADED**：推理超时 >500ms 或返回异常 → 输出上一 chunk 剩余步或 hold；连续 3 次 → 重启该 session 推理 worker。

### 2.2 PFB 预取双缓冲（本轮核心工程点）

时间账：chunk T_a=10 步 × 每步 ~0.2s 执行窗 ≈ 2s；WLA 6B 前向 ~0.15s。执行窗内后台预取下一 chunk → 下次 `get_action` 缓存命中，响应 <30ms。

```python
class LCM:
    def __init__(self, backend, qix, tbm):
        self.state = "INIT"; self.buf = None; self.future = None
        self.watchdog = 0.5; self.lat_hist = LatencyHist()

    def reset(self, port):                       # episode 开始
        self.session = port; self.state = "READY"
        self.buf = None
        if self.future: self.future.cancel()
        self.t0 = now(); self.report = EpisodeReport(port)

    def get_action(self, obs):
        t_recv = now()
        if self.state in ("HOLD", "DEGRADED"):
            return self.qix.shape(self.safe_hold_chunk())
        if self.dsb.fired(obs) or self.hir.moved(obs):   # 抢占：清队列、弃预取
            if self.future: self.future.cancel(); self.future = None
            self.buf = None
            return self.enter_hold(reason="disturbance")
        chunk = self.buf; self.buf = None                 # 命中预取
        if chunk is None:                                 # 未命中：现场前向
            chunk = self.backend.infer(self.session, obs, timeout=self.watchdog)
            if chunk is None:
                self.state = "DEGRADED"
                return self.qix.shape(self.last_safe_chunk())
        # 后台预取下一 chunk（执行窗内完成）
        self.future = self.backend.infer_async(self.session, obs)
        self.lat_hist.log(now() - t_recv)
        self.report.step(phase=self.skl.phase(obs), latency=now()-t_recv)
        return self.qix.shape(chunk)

    def on_chunk_consumed(self, k):          # 评测端执行到 chunk 第 k 步
        if self.future and self.future.done():
            self.buf = self.future.result()  # 已带 TBM/DEX/CAV 全链处理
```

### 2.3 多端口调度（官方方案 2）

- N 个 ws 端口（8765 起）→ 每端口 asyncio handler → 共享推理后端队列；后端**动态 batching**（同批多 session 前向）；VAV-L 调用全局限流（并发 ≤2），保证动作流 QoS。
- **状态隔离**：session 字典按 port 索引，预取 future/reset 状态绝不跨端口。
- **QoS 分级**：动作流（deadline 500ms，reliable）> VAV-L（可丢，超时即弃）> 日志（尽力）。
- 与官方模板的关系：`action_server_wbc_msgpack_unitree.py` 是单策略；v7 在其外层加 N 端口分发与 session 表，msgpack 编解码复用其实现。

### 2.4 延迟预算（含 PFB）

| 模块 | 缓存命中路径 | 未命中路径 |
|---|---|---|
| 接收/整形（QIX） | <2ms | <2ms |
| chunk 获取 | 缓存 <1ms | WLA 前向 100–200ms |
| TBM 决策 | <1ms | <1ms |
| DEX/CAV 投影 | 3–6ms | 3–6ms |
| **p99 目标** | **<50ms** | **<300ms**（LAG 告警线） |

## 3. QIX：评测信用工程（P0，吸收 XPR）

### 3.1 动作整形器（出口质检）

```python
class QIX:
    V_MAX = 0.35   # m/s，EE 每步位移上限（按官方数据集动作统计标定）
    def shape(self, chunk, phase):
        for i, a in enumerate(chunk):
            if not np.isfinite(a).all():                 # NaN/Inf 兜底
                a = self.last_valid[i]
            a["left_ee_pose_gripper_base"]  = clip_workspace(a[...])   # 工作区盒
            a["right_ee_pose_gripper_base"] = clip_workspace(a[...])
            a = self.rate_limit(a, self.prev, vmax=self.V_MAX)          # 跳变钳制
            if phase not in ("pre_grasp", "grasp", "place"):
                a = self.lowpass(a, alpha=0.7)                          # 平滑（抓取相位跳过）
            self.prev = a
            a["meta.token"] = self.token                 # 每步携带（官方 §4）
        return chunk
```

- **速率统计标定**：V_MAX 不拍脑袋——从 32 任务数据集的动作分布取 P99 位移作为上限，钳制只削真正的离群跳变（目标 <0.1% 步数被钳）。
- **合规清单**：token 双处携带（metadata + 每步）、control_space/obs_delta_indices/image_resize 与实际返回严格一致（用官方 `example_env.py` 校验器离线回归）、无未声明 key。

### 3.2 Episode 报告（原 XPR）

- 每步 JSONL：`{t, phase, latency, module_flags, action_stats}`；边界事件（DEX 重抓、VAV 判定、HIR 触发、TBM 决策、HOLD）独立记录。
- episode 汇总：时间线 + 失败分类 + 各模块触发次数 + 延迟直方图。
- 用途：E36 分场景复盘（GSD 口径）、提交文档附录、失败模式库（喂 VAV-F 路由表迭代）。

## 4. TBM：时间预算管理（P1，吸收 HTP）

### 4.1 先验与 ETA

- **任务时长先验**：对 32 个数据集统计 episode 时长分布 `F_t(·)`（P50/P90）；长任务（OrganizeBookshelf/PackBag/ConveyorSorting 类）P90 若接近 180s 即标"高风险"。
- **episode 内 ETA**：`ETA = Σ_{剩余技能 s} E[ dur(s) ] × (1 - progress_est)`，`progress_est` 来自 VAV-S（0–1）+ SKL 相位进度；`E[dur(s)]` 从数据集同相位片段统计。

### 4.2 决策数学

设当前时刻剩余预算 `τ = 180 - elapsed`，刚发生子目标失败：

- **重试子目标**：耗时 `d_r`（从数据集重试片段或 v5 经验：重抓 ~15s、重放 ~20s），条件成功概率 `p_r`（首试成功率 `p₁` 的经验缩放，取 `p_r ≈ 0.6·p₁`）；
- **继续替代路径**：成功率 `p_b`、耗时 `d_b`；
- **期望完成**：`EV(重试) = p_r · P(T_rest ≤ τ - d_r)`，`EV(替代) = p_b · P(T_rest ≤ τ - d_b)`，其中 `P(T_rest ≤ x) = F_t(x)/F_t(180)` 归一。
- **决策**：`argmax EV`；全部 EV < ε → **安全收尾**（收回初始位形、停夹爪，避免超时中断在伸出台面的危险位形）。

**SPRINT 模式**：`τ < ETA + σ_t`（σ_t 为 ETA 标准差）→ 跳过可选步骤：VAV-L 减半、重抓只 1 次、低优先验证关闭；**白名单机制**：只允许跳"可选"验证（post-grasp 复核、周期巡检），关键验证（pre-grasp 对准、post-place 确认）永不跳。

### 4.3 与 HTP 的关系

HTP 原"继续/重试/放弃"三选一逻辑成为 TBM 的执行分支；TBM 新增全局时间账、EV 计算、SPRINT 与安全收尾。HTP 作为独立 ID 移除。

```python
def tbm_decide(self, obs, phase, last_fail):
    tau = 180 - (now() - self.t0)
    eta, sigma = self.eta_model(obs, phase)          # VAV-S progress + 相位统计
    if tau < eta + sigma:      return SPRINT(self.whitelist_skip)
    if last_fail == GRASP_EMPTY:
        ev_retry = self.p_r * self.F_rest(tau - 15)
        ev_alt   = self.p_b * self.F_rest(tau - 20)
        return RETRY_GRASP if ev_retry >= max(ev_alt, EPS) else ALTERNATE
    if tau < 8 and not self.vav.fast_done(obs):
        return SAFE_FINISH()                          # 收回位形，避免中断在危险位形
    return CONTINUE
```

## 5. GSD：泛化场景预算分解（P1，分析框架 + 数据配比）

### 5.1 杠杆数学

总榜 `R = (1/32) Σ_t R_t`，任务内 `R_t = (1/5) Σ_s R_{t,s}`（5 场景各 2 次均权）。求导：

- **32 任务在同一场景 s 平均 +Δ pp → ΔR = Δ/5 pp**（场景是跨任务复用的杠杆）；
- 单任务单场景 +20pp → 仅 +0.125pp（逐任务精修是低杠杆陷阱）；
- 实例：DEX 把"未见物品"场景抓取成功率从 30%→60%（32 任务平均 +30pp）→ **总榜 +6pp**；HIR 把人为干扰 +20pp → +4pp；TBM 回收超时失败 10pp → +2pp。

### 5.2 场景对策矩阵

| 场景（份额） | 失效模式 | 对策 | 模块 | 新增工作 |
|---|---|---|---|---|
| 位置（2/10） | 目标/容器位置偏移 | 每次重锚定 + 几何候选 | OCP/DEX-A | 无（已有） |
| 干扰物（2/10） | 抓错相似物 | VAV 目标身份确认 + 语言 grounding | VAV | 无 |
| 背景（2/10） | 分割/模板匹配漂移 | 训练数据颜色/纹理域随机化 | WLA-A 配比 | 近邻数据 + HSV/纹理增强 |
| 未见物品（2/10） | 端到端 OOD 掉点最大 | **DEX 解析抓取（分布无关）兜底 + WLA VLM 零样本识别** | DEX | 无新增代码，定位强化 |
| 人为干扰（2/10） | 物体被移走后失锚 | 位移检测→重定位→续做 | HIR | 无（r9 已升级） |

### 5.3 近邻任务数据配比（并入 WLA-A）

- **任务族聚类**（对 149 个 G1_Dex1 按语义聚类）：折叠族（FoldTowel←Fold_Socks/Fold_Clothes/Fold_Paper_Planes/Fold_The_Paper_Box/Fold_Clothes_Piece_By_Piece）、倾倒族（PourOutMedicine←Pour_Drink/Pour_From_Bottle/Pour_Medicine）、收纳族（StoreCups/StackBowls←Store_Coins/Store_Cola/Store_Socks/Store_Camera/Cup_Storage/Tableware_Storage）、悬挂族（HangCup←Hang_Keys/Hang_Hat/Hang_Pants/Hang_To_Dry_Socks）、网络/插拔族（PlugInEthernet/DisconnectEthernet←Connect_The_Network_Port/Install_Screw_Head/Insert_Electronic_Components）、传送带族（ConveyorSorting←Conveyor_Color_Classification/Load_Shoes_On_Conveyor/Put_Dolls_Conveyor）、抓取放置基元（全部任务←DiverseManip_*/PickPlace*_Sim/Stack_Block）。
- **配比**：32 任务 : 近邻任务 : 仿真 = 1 : 0.5 : 0.25 起步（E40 扫 {0, 0.5, 1.0} 近邻权重）。
- **期望收益路径**：背景/未见物品场景的泛化主要吃数据多样性，这正是近邻+仿真数据的作用面。

## 6. v6 模块保留摘要（原样承接，不重复展开）

- **WLA-A 适配器**（P0）：obs 3+1 路图像（右头留给 STC）→ 336×448；EE 绝对位姿 → rotation-6D；动作相对→绝对 `T_tgt = T_cur @ exp_SE3(a)`；pivot = 腰3+base4（E34a 核对）；54 维切片/mask 同 r9 §2.3。**新增**：微调配比见 §5.3；server 基于官方 `action_server_wbc_msgpack_unitree.py` 改。
- **STC**（P0）：头眼/腕眼外参 + 时延 τ + TCP/宽度 + 立体/桌面；置信度 <0.7 回退名义值；只服务几何模块。
- **DEX**（P0）：反极点候选 top-3 + ≤2cm/5° 有界残差（仅 grasp 相位）+ 宽度平台/滑移检测 + 重抓 ≤2 次；**本轮定位强化：未见物品场景的分布无关兜底（§5.2）**。
- **VAV**（P1）：边界 VLM 慢验证（复用 WLA 的 ER 同源骨干——F55 实证其空间 QA 能力）+ 蒸馏快头 <10ms + 失败路由（DEX/CAV/HIR/TBM）；conformal 2% FP；TSD-B 已并入。
- **CAV/PRP/DSB/SKL/PES/OCP/HIR**：同 v5/v6；HIR 停顿口径由 QIX 统一（≤3 次/episode、≤300ms/次）。

## 7. 集成伪代码：get_action（v6 → v7 diff）

```python
class PolicyV7:
    def __init__(self):
        self.wla   = load_wla("UnifoLM-WLA-1.0-Base")
        self.adapt = WLAAdapter()
        self.stc   = STC(); self.dex = DEX(); self.vav = VAV(self.wla.vlm)
        self.cav   = CAV(); self.dsb = DSB(); self.hir = HIR()
        self.skl   = SKL(); self.tbm = TBM(self.F_task, self.vav.fast)
        self.qix   = QIX(token=os.environ["UNIBOT_SUBMISSION_TOKEN"])
        self.lcm   = LCM(backend=self.wla, qix=self.qix, tbm=self.tbm)

    def reset(self):                                  # 每端口独立 episode
        self.stc.reset(); self.dex.reset(); self.vav.reset()
        self.tbm.reset(); self.lcm.reset(self.port)
        self.cal_future = self.stc.estimate_async()

    def get_action(self, obs):
        obs  = self.adapt.obs(obs)
        if self.cal_future.done(): self.cal = self.cal_future.result()
        chunk = self.lcm.get_action(obs)              # LCM：缓存/预取/抢占/降级
        if chunk is PREEMPTED:                        # DSB/HIR 触发
            return self.lcm.hold_chunk()
        phase = self.skl.phase(obs)
        v     = self.vav.fast(obs, phase, chunk)      # 每 chunk 快验证
        d     = self.tbm.decide(obs, phase, v.fail)   # TBM：SPRINT/重试/收尾
        if d == SAFE_FINISH:   return self.qix.shape(self.park_chunk())
        if d == RETRY_GRASP:   chunk = self.dex.regrasp(obs, chunk, self.cal)
        if phase in ("pre_grasp", "grasp"): chunk = self.dex.correct(obs, chunk, self.cal)
        if phase == "transport": chunk = self.cav.project_transport(chunk, self.cal)
        if phase == "place":     chunk = self.cav.place_adjust(chunk, self.cal)
        self.lcm.on_chunk_dispatched(chunk)
        return self.qix.shape(chunk)                  # QIX 出口质检 + token
```

## 8. 实验矩阵（v7 新增 E37–E40；E35 并入 E37；E1–E34/E36 不变）

| # | 实验 | 目的 | Go/No-Go 门 |
|---|---|---|---|
| E37 | LCM 并发+预取+抢占（4 端口模拟 × 32 任务抽 8） | p99、串扰、超时、预取命中率 | 命中路径 p99 <50ms；未命中 <300ms；超时率 0；串扰 0；预取命中率 ≥85%；抢占后 0 残留动作 |
| E38 | QIX 离线回归（32 任务动作流回放 + 官方 example_env 校验器） | 出口合规与形态 | 0 NaN/越界/token 缺失；钳制率 <0.1%；延迟 CV <0.3；校验器 0 ERROR |
| E39 | TBM 离线模拟（数据集时长分布 + 合成失败注入） | 超时回收与重试 EV | 超时失败率 -≥30%；SPRINT 不引入成功率回退 >1pp；安全收尾 100% 触发 |
| E40 | 近邻/仿真数据配比（{0, 0.5, 1.0} × 8 代表任务） | 泛化场景增益 | 未见物品/背景场景 +≥5pp 且其他场景回退 ≤1pp；否则回 0 配比 |
| E36' | 全系统彩排（WLA+AAL+EDM） | 端到端 + **GSD 分场景报告** | 平均 > WLA baseline；分场景矩阵无系统性短板（任一场景 <20% 即触发专项）；p99 <300ms |

**消融顺序（更新）**：WLA zero-shot → +adapter（E34a）→ +STC → +DEX → +VAV → +LCM/PFB（E37）→ +QIX（E38）→ +TBM（E39）→ +GSD 配比（E40）→ 全系统（E36'）。FSC/RAM-CX/LWA/TFE/TSD-A/VAV-P 维持关闭。

## 9. 风险与回退（v7 增量）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 预取 chunk 基于旧 obs，扰动后失配 | 基于过期观测执行 | DSB/HIR 抢占即弃预取（LCM 首要职责）；chunk 消费指针与执行进度对齐 | 关 PFB，退回同步前向（p99 300ms 仍合规） |
| 动态 batching 并发下前向变慢 | p99 超线 | VLM 调用全局限流；batch ≤2；超时即单发 | 降级官方方案 1（N 副本，若显存允许）或减少 VAV-L 频次 |
| QIX 速率钳制过紧削掉合法快速动作 | 跟踪误差增大 | V_MAX 从数据集 P99 统计标定；钳制率监控 <0.1% | 放宽至 P99.5 或只钳跳变（相邻步差） |
| TBM ETA 估偏导致误放弃 | 提前收尾丢成功率 | 保守边际（ETA+σ）；SPRINT 白名单只跳可选验证；E39 离线先验证 | 关 SPRINT，TBM 只做安全收尾兜底 |
| 近邻数据负迁移 | 32 任务本身掉点 | E40 配比扫描；任务族内近邻（不跨族混）；仿真数据只进基元族 | 配比回 0 |
| GSD 场景间对策冲突（如背景增强伤害库内） | 库内回退 | 分场景消融口径（E36' 报告按 5 场景切分） | 冲突场景对策单独开关 |
| "单模型"合规边界（LCM/QIX 是逻辑不是模型） | 判违规疑虑 | EDM 全部是确定性工程代码，无第二组模型权重；VAV 复用 WLA 骨干 | 文档明确声明；必要时去 LoRA verifier |
| msgpack/websocket 大 obs 传输抖动 | 延迟 CV 变大 | obs_delta_indices 最小化声明；image_resize 到 336×448 降带宽；Nagle 关闭 | 压缩路径再测 |

## 10. 资源与时间

| 项 | 估算 |
|---|---|
| WLA-A（含近邻配比） | 1 人×1.5 周 + 8×24GB×2–4 天/轮 |
| LCM（含 PFB/调度/看门狗） | 1 人×4 天（官方 server 模板改） |
| QIX | 1 人×3 天 |
| TBM | 1 人×3 天 + 数据集时长统计 1 天 |
| GSD | 0.5 天（框架）+ E40 实验 2 天 |
| 全系统彩排 | 1 人×5 天；**总周期 5–7 周，3–4 人并行**（较 v6 缩短：server 模板现成） |

**关键路径**：E34a（adapter，一切的前提）→ E37（LCM 骨架）→ E28/E30（STC/DEX）→ E32/E33（VAV）→ E39/E40（TBM/GSD）→ E36'。LCM/QIX 可与 STC/DEX 并行，但都依赖 E34a 的 obs/action 对齐。

## 11. 32 任务与来源

32 任务清单与 HF 映射同 r9 §10；本轮经官方 collection `unibot-v1-challenge-dataset` 逐一复核，32 个数据集全部在列（HangCup/FruitCollection/FruitSorting/PackDoll/ColorArrangement/PlacePhotoFrame/OrganizeBookshelf/ToolboxStorage/ArrangeTestTubes/OrganizeTools/FoldTowel/OrganizeStationery/PackBag/ZipUp/PaperCupStacking/ArrangePlates/StoreCups/StackBowls/DisconnectEthernet/PlugCharger/PlugInEthernet/Unlock/PourOutMedicine/PickOutBatteries/SpellRobot/StorePaddle/ConveyorSorting/StoreEarphones/PackPhone/RemovePinnedNote/OrganizePencilCase/SyringeWaterTransfer）。

**来源（检索日 2026-12-08）**：
- 提交协议/§6 信用指标/两种部署方案：https://github.com/unitreerobotics/unibot_submission（README raw 直读）
- 官方数据集 collection（32 任务）与 org 全量（263 datasets / 149 G1_Dex1）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 、https://huggingface.co/unitreerobotics（API 直读）
- 近邻任务与仿真数据：G1_Dex1_Fold_Socks / Pour_Drink / Store_Cola / Hang_Keys / Connect_The_Network_Port / DiverseManip_* / PickPlace*_Sim、https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds
- WLA 模型/文档/model_server：https://github.com/unitreerobotics/unifolm-wla 、https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md 、https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- ER-1 空间 benchmark：https://huggingface.co/unitreerobotics/UnifoLM-ER-1
- 官网（JS 空壳，真实榜单未开放）：https://unibot.unitree.com/
- v6 依据（HERO/HECK/SyncHeC/ALVA/RoboProcessBench/LIBERO-Plus 等）：见 r9 快照与 §1 浓缩表

## 12. 一句话押注

**本轮最值得押注 LCM 的 PFB 预取 + TBM 时间预算这对零训练组合**：前者把每步响应从 ~150ms 尖峰压到 <30ms 平稳，直接稳住官方 §6"可能与成绩一起展示"的延迟信用；后者用官方 33k episodes 的时长统计把重试/收尾的时间账算清，回收超时失分（超时失败回收 10pp → 总榜 +2pp）。GSD 的分析结论——**DEX × 未见物品场景是最大单点杠杆（32 任务同场景 +30pp = 总榜 +6pp，且解析抓取天然分布无关）**——是下一轮资源分配的第一优先级。
<!-- ARTIFACT:END -->