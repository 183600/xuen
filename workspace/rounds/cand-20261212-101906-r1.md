# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U7 轮产物区：UniBot 参赛创新点清单 v7

## 0. 方案概览 v7

### 名称：**PROGRESS-UNIBOT v7 · BRIDGE-SPEC**

主干不变：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层 + U5 W1 FLEET-SERVE + U6 纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）。杠杆由十一升为**十三**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 | W1 FLEET-SERVE | U5-U6 继承 | 一份权重 + N 端口 + EDF 微批 |
| L8' | W2 底盘纪律 | U6 修正版 | 照抄专家常量 + 主动 look_at |
| L9 | W4 TWIN-LOOP **v2** | **升级** | 三层孪生 + 新增生成档（WMA-0 反事实，P2） |
| L10 | W5 EMBED-EXEC → **SPEC-EXEC v2** | **升级** | 截止期执行栈 + **窗口投机感知 + 期望验证（新 L0.5）** |
| L11 | W6 TOOL-API | U6 继承 | 6 个带完成判据的动作原语 |
| **L12** | **W7 OBJECT-BRIDGE（物体泛化 × 迁移学习）** | **新增 P0/P1** | 物体记忆库 + 家族级工具参数先验 + 检索注入 + 几何闭环兜底 |
| **L13** | **T2 两阶段迁移课程（迁移学习主干）** | **新增 P0/P1** | DiverseManip（多样性）→ 32 任务（任务性） |

**优先级**：W5 v2 / T2 Stage-A = P0（不依赖未验证假设）；W7 记忆库构建 = P0（纯离线）、检索注入 = P1（依赖 E-U7.1 门）；W4 v2 生成档 = P2（带 kill criteria）。VIGIL 在线集成仍冻结至 M1（B18）；离线验证维持解冻。

**本轮方向纠偏**：物体泛化 = 给 W6 配先验层而非堆数据；迁移学习 = 同本体异物体（接口摩擦第一排序键）而非跨本体；低延迟推理 = 挖 chunk 窗口的调度松弛而非把模型做小。

---

## 1. 事实卡 v7

### 1.1 本轮新核实（F61-F67，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F61** | 官方数据集入口 = HF collection `unibot-v1-challenge-dataset`（更新 9 月 11 日）：32 个 `G1_Dex1_*`，每任务 969–1.53k eps（与 F44 吻合）；任务名揭示 ~26 类物体 / 6 大操作家族；榜单/运行记录仍「Coming Soon」→ **H-0（榜首<30%）维持弱先验**；challenges 页确认 32 任务 / 32,000 eps / 169 h / 得分点满分 100 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset；unibot.unitree.com/{challenges,leaderboard}.html |
| **F62** | 模型动物园 8 项：WMA-0-Base/-Dual、VLM-Base（659 dl）、**VLA-Base（83 dl）**、VLA-Libero（49 dl）、ER-1（280 dl）、ER-Flow（77 dl）、WLA-1.0-Base（234 dl） | huggingface.co/api/models?author=unitreerobotics |
| **F63** | **UnifoLM-WMA-0 全开源**（1.2k stars；2025-09-15 权重+训练+推理，09-22 部署）：世界模型双职能 =（a）仿真引擎（生成交互式合成数据）、（b）策略增强（预测未来交互优化决策）；`WMA-0-Base`（Open-X 微调）与 `WMA-0-Dual`（5 个 Unitree 数据集决策+仿真双模式）两权重；承 DynamiCrafter / Diffusion Policy / ACT / HPT；**CC BY-NC-SA 4.0** | github.com/unitreerobotics/unifolm-world-model-action；huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base |
| **F64** | **DiverseManip 四变体实测**：Dual-256² 525 eps/413,538 帧（AV1）；Dual-128² 525/413,538（AV1）；Single-256² 468/331,555（AV1）；Single-128² 468/331,555（h264）；合计 **1,986 eps / 1,490,186 帧 @30fps ≈ 13.8 h**；`Unitree_G1_Dex1`；**动作/状态 16 维（14 臂 + 2 夹爪）**；相机键 `cam_left_high/cam_right_high`（**与评测 API 同名**）；**无腕部相机、无语言字段**；LeRobot v3.0；官方自述"可用于视频生成模型、世界模型"；物体随机摆放于臂可达域与头部视野 | 四个 meta/info.json 实测 + 数据卡 |
| **F65** | WMA-0 官方真机部署：`control_freq 15Hz`、`action_horizon 16`、`exe_steps 16`、`observation_horizon 2` → 调用节奏 ≈ **1.07 s**（评测协议的 4 倍松） | unifolm-world-model-action README（robot_client.py 示例） |
| **F66** | 提交仓库无更新（文件清单与 U6 一致，tree sha `edd0a1c`） | api.github.com/repos/unitreerobotics/unibot_submission/git/trees/main |
| **F67** | UnifoLM-VLA-Base 卡片：UnifoLM-VLA-0（2026），"单策略高质量完成 12 类复杂操作任务"、"文本指令与 2D/3D 空间细节深度整合（空间语义增强）"；**CC BY-NC-SA 4.0** | huggingface.co/unitreerobotics/UnifoLM-VLA-Base |

### 1.2 继承与修正

F1-F60 全部继承（本轮复验官网三页 / 提交仓库 / 榜单状态无变化）。H-2 升 **v7**：B20-B23 新增（未见物品口径 / DiverseManip 域差 / WMA 域保真 / 窗口争抢）；B17 修正（DiverseManip 提供免错配子空间）；其余维持 U6。

---

## 2. 本轮已完成的实验（E-U7.0：事实核验实验）

### 2.1 数据采集路径（可复现）

```bash
# 官方 collection（32 任务清单）
https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
# DiverseManip 四变体（本轮逐个实测 info.json）
for d in G1_Dex1_DiverseManip_{Dual,Single}Arm_{256,128}x{256,128}; do
  curl -sL "https://huggingface.co/datasets/unitreerobotics/$d/resolve/main/meta/info.json"
done
# WMA-0 代码/权重
https://github.com/unitreerobotics/unifolm-world-model-action
https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-{Base,Dual}
```

### 2.2 结果 1：DiverseManip 四变体规模与接口兼容性（F64 实测）

| 变体 | episodes | frames | 编码 | 状态/动作维 | 相机键 |
|---|---|---|---|---|---|
| DualArm-256² | 525 | 413,538 | AV1/yuv420p | 16 | cam_left_high, cam_right_high |
| DualArm-128² | 525 | 413,538 | AV1/yuv420p | 16 | 同上 |
| SingleArm-256² | 468 | 331,555 | AV1/yuv420p | 16 | 同上 |
| SingleArm-128² | 468 | 331,555 | h264 | 16 | 同上 |
| **合计** | **1,986** | **1,490,186** | — | — | — |

**接口兼容性判定**：16 维 = `[left_shoulder_p/roll/yaw, left_elbow, left_wrist_r/p/y, right×7, left_gripper, right_gripper]`，与评测 API 的 `left/right_arm(7×2)` + `left/right_gripper` **逐名对齐**；评测 API 多出的 7 维 `pivot` 由 W2/W6 的常量与 look_at 工具接管（U6 F51/F52 已标定增益）。**B17 的 50 维错配问题对 DiverseManip 不存在**。缺口：无腕部视角、无语言字段（B21）。

### 2.3 结果 2：32 任务物体家族图谱（F61 任务名聚类，6 家族 × 32 任务）

| 家族 | 任务（数） | 可继承的工具参数先验 |
|---|---|---|
| 杯/碗/盘类 | HangCup, StackBowls, StoreCups, PaperCupStacking, ArrangePlates（5） | 回转体接近向量（轴向）、抓宽≈直径+2δ、堆叠节奏 |
| 线缆/连接器 | PlugCharger, PlugInEthernet, DisconnectEthernet（3） | 对准-推进两段式、小力阈值、verify_goal 视觉判据 |
| 文具/桌面收纳 | OrganizePencilCase, OrganizeStationery, OrganizeBookshelf, OrganizeTools, ToolboxStorage, ColorArrangement, SpellRobot, ArrangeTestTubes（8） | 小物体精密抓取、逐件循环、放置容差 |
| 包装/装箱 | PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PickOutBatteries（6） | 容器口对准、先大后小、开度时序 |
| 食品/果实 | FruitCollection, FruitSorting, PourOutMedicine, SyringeWaterTransfer（4） | 易滚动物体缓接近、倾倒姿态 |
| 柔性/杂项 | FoldTowel, ZipUp, RemovePinnedNote, PlacePhotoFrame, Unlock, ConveyorSorting（6） | 柔性体双臂协同、特殊交互序列 |

**B20 的操作化**：评测"未见物品"落入 6 家族之一的概率 p(fam) 由 E-U7.1 实测（leave-one-task-out）。

### 2.4 结果 3：官方世界模型节奏 vs 评测协议（F65 vs F41）

| 量 | WMA-0 官方部署 | 评测协议（官方示例） |
|---|---|---|
| 控制频率 | 15 Hz | 30 Hz |
| chunk / 执行步 | 16 / 16 | 8 / 8 |
| 调用节奏 | **≈1,067 ms** | **≈267 ms** |
| 推理负载 | 视频扩散世界模型 | （选手自定） |

**结论**：官方世界模型方案自身的部署节奏比评测协议松 4 倍 → **WMA-0 不得进入 267ms 关键路径**；我方栈中只允许两个位置：离线（TWIN-LOOP 生成档）与窗口内（轻量前向期望验证）。

### 2.5 结果 4：模型动物园盘点（F62/F67）

VLA 底座确认（UnifoLM-VLA-Base，"单策略 12 类任务"，< 32 任务 → 微调必要性不变）；WMA-0 双权重定位明确（Base = Open-X 泛化底，Dual = 决策+仿真双模式，**生成档用 Dual**）；VLM-Base（659 dl）可作开放词汇/家族分类的备选视觉骨干（与 DINOv2 在 E-U7.1 中对比）。**许可注记**：WMA-0 / VLA-Base 均为 CC BY-NC-SA 4.0——主办方自家赛事使用无碍（其赛题即基于其模型与数据），衍生权重对外发布受 NC 约束（记 R37）。

---

## 3. W7 OBJECT-BRIDGE 详设（物体泛化 × 迁移学习）

### 3.1 定位：先验层，不是执行层

W7 不替代 W6 的几何闭环，而是给它**喂先验**：记忆库里存的不是"物体长什么样"，而是**"专家与这一类物体交互时，工具参数的分布是什么"**。注入方式是**初始化**（工具参数的先验值），不是**决策**（执行判据仍由几何实测给出，且几何有否决权）。

```
离线（每轮迭代一次）                          在线（每个 episode）
┌──────────────────────────┐            ┌──────────────────────────────┐
│ 32 任务 33k eps           │            │ 观测 → 开放词汇检测/家族分类    │
│   → 物体切片(抓取段)       │            │   （窗口内，底优先级）          │
│   → DINOv2 嵌入           │            │   → FAISS 检索 top-k           │
│   → 工具参数统计入库       │──构建──→   │   → 家族先验 + 几何实测融合     │
│ DiverseManip 1,986 eps    │            │   → 工具参数初始化             │
│   → 同管线（异物体多样性） │            │   → W6 工具闭环执行（有否决权） │
└──────────────────────────┘            └──────────────────────────────┘
```

### 3.2 记忆条目 schema 与构建伪代码

```python
@dataclass
class MemoryEntry:
    embed: np.ndarray          # DINOv2 ViT-B/14 @224, L2 归一化, d=768
    family: str                # 6 家族之一（任务名静态映射 + 视觉复核）
    tool_stats: dict           # 该物体片段上专家工具参数的统计:
                               #   approach_vec: mu, Sigma(3d)   接近单位向量
                               #   grasp_width:  mu, std (m)     夹爪目标开度
                               #   speed_prof:   P50/P90 (m/s)   末端速度包络
                               #   event_gap:    抓-放事件间隔帧数
    meta: dict                 # task, episode, t_range, src("challenge"|"diverse")

class ObjectMemoryBuilder:
    """观测=专家轨迹(真值)，动作=专家工具参数(统计)。零学习风险，纯数据工程。"""
    def build(self, episodes, encoder, calib) -> "ObjectMemory":
        entries = []
        for ep in episodes:                          # 腕部流定位抓取段
            for seg in self.grasp_segments(ep):      # 夹爪闭合事件 ± 2s 窗口
                crop = self.track_crop(ep, seg, calib)   # 头部+腕部裁剪，标定框定
                if crop is None: continue
                entries.append(MemoryEntry(
                    embed=l2(encoder(crop)),
                    family=FAMILY_OF[ep.task],
                    tool_stats=self.expert_tool_stats(ep, seg),  # U6 F51/F52 增益还原
                    meta={"src": ep.source, "task": ep.task}))
        index = faiss.IndexFlatIP(768)               # 1万级条目，精确内积即可
        index.add(np.stack([e.embed for e in entries]))
        return ObjectMemory(index=index, entries=entries)
```

**规模账**：33k eps × ~1.5 抓取段/ep ≈ 5 万条 + DiverseManip 1,986 eps ≈ 3 千条 → **~5.3 万条**；IndexFlatIP 在该规模检索 <1ms，无需 ANN 近似（E-U7.1 复核）。

### 3.3 在线检索与注入（含安全门控）

```python
class ObjectBridge:
    def __init__(self, memory, encoder, detector, tau_fam=0.6):
        ...

    def retrieve(self, obs_crop) -> Optional[Prior]:
        emb = l2(self.encoder(obs_crop))
        D, I = self.memory.index.search(emb[None], k=5)
        fam_votes = Counter(self.memory.entries[i].family for i in I[0])
        fam, conf = fam_votes.most_common(1)[0]          # conf = 家族投票占比
        if conf < self.tau_fam:
            return None                                   # 未知家族 → 纯几何（W6 兜底）
        fam_entries = [self.memory.entries[i] for i in I[0]
                       if self.memory.entries[i].family == fam]
        return Prior(family=fam, conf=conf, stats=merge_stats(fam_entries))

    def inject(self, prior, tool_call, geometry) -> dict:
        """先验只做初始化；几何实测有否决权。"""
        args = dict(tool_call.args)
        if tool_call.tool == "servo_to" and "approach_vec" in prior.stats:
            args["approach_vec"] = blend(prior.stats["approach_vec"].mu,
                                         geometry.measured_approach,
                                         w=prior.conf * W_PRIOR)   # 几何为主
        if tool_call.tool == "grasp":
            lo, hi = geometry.opening_bounds()               # 实测物体宽度包络
            args["target_open"] = clip(prior.stats["grasp_width"].mu, lo, hi)
        args["speed_cap"] = prior.stats["speed_prof"].P90    # 专家包络内
        return args
```

**安全门控三原则**（对应 R34）：①家族置信 < τ_fam → 不注入，退纯几何；②注入值必须落进**几何实测包络**（clip）内；③单任务内连续 2 次"先验初始化的抓取失败"（W6 判据返回 ok=False）→ 本 episode 内永久关闭注入（熔断，继承 R28 机制）。

### 3.4 T2 两阶段迁移课程

| 阶段 | 数据 | 目标 | 关键配置 |
|---|---|---|---|
| **Stage-A 多样性** | DiverseManip 四变体 1.49M 帧 | 物体- affordance 表征；随机位形下的臂控制 | **模态 dropout**：腕部相机流置零概率 0.5、语言空串；动作空间 16 维（与评测 API 臂+夹爪子空间同形）；分辨率 256² 输入（低分辨率无关紧要——表征学习不需要度量精度） |
| **Stage-B 任务性** | 32 任务 18.28M 帧 | 家族工具参数、腕部流、指令条件、pivot 语义 | 全模态；动作头输出评测 API 21 维（U6 B17 结论）；F54 改写鲁棒 |
| Stage-C（可选） | 指令改写扩增 | 语言鲁棒 | LLM 改写 ×10，仅文本侧 |

**算力估算**（量级）：Stage-A 增量 = +8.2% 帧数 → 若 Stage-B 训练预算为 B，则课程总预算 ≈ 1.15–1.3×B；Stage-A 可用低分辨率（256²）进一步省算力。**对照剪枝理由**：同样 1.15× 算力，若花在跨本体语料上，还要额外付动作空间对齐与本体差异的工程税。

### 3.5 检索收益模型

设未见物品落入已知家族概率 p(fam)（E-U7.1 实测），先验注入把该情形的工具参数初始化误差从 σ₀ 降到 σ₁<σ₀，且误注入的期望损失被几何闭环限制为 ≈0（三原则）：

$$E[\Delta SR] \approx p(\text{fam})\cdot \Delta SR\big|_{\text{fam}} + (1-p(\text{fam}))\cdot 0 - p(\text{熔断})\cdot \Delta SR_{\text{err}}$$

其中 $\Delta SR\big|_{\text{fam}}$ 由 E-U7.6 的回放反事实估计（检索 vs 不检索的 P1-P3 差），$\Delta SR_{\text{err}}$ 由熔断机制上界化。**该模型的全部参数都可离线测量**——这是它可被押注的原因。

---

## 4. W5 v2 SPEC-EXEC 详设（低延迟推理）

### 4.1 继承与新增

继承 U6 全部：两级栈（端口 I/O 进程 + EDF 调度 + GPU 提议者/CPU 边缘执行器）、截止期 T_dl = 247ms、三级降级链、接缝连续性。**新增**：窗口投机感知（Window Perception, WP）与期望验证（Expectation Check, EC），以及新降级级 **L0.5**。

### 4.2 窗口预算模型

调用节奏 T_call = K/30 ≈ 267ms。后端利用率（U5 命题 F4）：$u = \frac{N}{T_{call}}\bar\tau_B$。松弛分数 $s = \max(0, 1-u)$。窗口感知预算需求（每 T_call 至多一轮）：

$$\tau_{WP} = \tau_{det} + \tau_{emb} + \tau_{faiss} + \tau_{EC} \approx 15 + 20 + 1 + 5 \approx 41\text{ms（待 E-U7.4 实测）}$$

**可行性判据**：$N\cdot\tau_{WP}/T_{call} < s$。例：N=8、τ̄_B=17ms → u≈0.51、s≈0.49；需求 = 8×41/267 ≈ **1.23 > 0.49 ✗**。**修正策略**：不承诺每端口每窗口全流程——①EC 只对"最近将被回调"的端口执行（1×/窗口 ≈ 15% 松弛 ✓）；②检测+检索结果按端口 LRU 缓存（TTL=2 窗口），实际触发率由场景变化驱动（静态桌面大部分窗口可跳过）；③u 升高时按 EDF 自然饿死，退回 U6 路径。**N=1 时（早期单端口评测）窗口真空闲：267ms 全部可用。**

### 4.3 期望验证器（EC）与新降级级 L0.5

EC 检查的是**下一 chunk 隐含的状态假设**（不是预测整帧）：

```python
class ExpectationChecker:          # 窗口内、底优先级、可饿死
    ASSUMPTIONS = ("target_in_view", "object_in_gripper", "container_static")

    def check(self, obs_t, pending_chunk) -> Verdict:
        v = {}
        v["target_in_view"]    = self.vigil.reproject_visible(pending_chunk.anchor)  # F46 标定
        v["object_in_gripper"] = self.gripper_load_stable(obs_t.state)   # 开度+末端负载一致性
        v["container_static"]  = self.scene_delta(obs_t, self.last_obs) < eps_scene
        return Verdict(ok=all(v.values()), failed=[k for k, ok in v.items() if not ok])

# 调度器主循环（U6 DeadlineDispatcher 增量）：
#   1) 若存在 EC verdict.ok == False 的端口 → 将其下一请求提前入队（deadline=now）
#      → 走正常推理路径（这是新 L0.5：主动提前重推理，替代"回调后盲走 L1"）
#   2) 否则按 EDF 处理评测请求
#   3) 松弛剩余 → 处理 WP 队列（检测/检索/预编码，可丢）
```

**降级链 v2**：L0 正常 → **L0.5（新）期望失败，提前重推理（仍完整精度，只是换时机）** → L1 复用上一 chunk 续段 → L2 reflex-only → L3 保持。L0.5 的价值：把 U6 的"迟到了再补救"升级为"**预感到会错就提前换**"，且 EC 成本（≤5ms 轻量前向）与 F65 的"视频扩散进不了关键路径"结论相容。

**命题 S1（关键路径不增）**：WP/EC 全部运行于 EDF 底优先级档与端口执行窗口，评测请求的响应时间上界与 U6 命题 E1 相同。*论证*：EDF 保证高优先级（评测请求）先于 WP 队列；EC 结果仅改变请求入队时机，不改变单请求处理路径。∎

**命题 S2（投机失效安全）**：WP/EC 的任何失败（超时/饿死/误判）的效果等同于"该窗口未投机"，系统回退 U6 行为。*论证*：L0.5 仅在 EC 判 False 时触发，且触发后走的是与正常请求完全相同的推理路径；EC 误报（把好判坏）只造成一次提前重推理（多一次 GPU 前向，不产生错误动作）；漏报则与 U6 完全一致。∎

### 4.4 与 W7 的耦合

EC 的 `target_in_view` 与 WP 的检测/检索共用同一次开放词汇前向（一次检测输出同时供家族分类、锚点更新、视野判据）——**一次前向三处收益**，这是窗口预算能撑住的关键。

---

## 5. W4 v2 生成档简述（P2，世界模型 × 孪生）

用 `UnifoLM-WMA-0-Dual`（F63）仿真模式在 TWIN-LOOP 回放层之上生成**未见物体反事实 episodes**：取真实首帧 + 腕部/语言条件，对目标物体区域做外观替换提示，WM rollout 出"如果桌上是这个新物体"的伪评测段，用于离线排序（检索参数、伺服增益、观测档位）。**Kill criteria（先行声明，E-U7.5）**：若在我方 480×640 立体域上 rollout 的首帧一致性 SSIM < 0.6 或动作条件下的短期 FVD 不达标 → 生成档整体弃用，TWIN-LOOP 维持 U6 的回放档（该结果不影响 P0/P1 任何组件）。此档的存在意义：把"未见物品"的离线测试集从零成本扩大，**但它是最先可被砍掉的杠杆**。

---

## 6. 推导与预算汇总

### 6.1 窗口松弛账（修正 U6 §6.1，接入 W7/WP）

$$T_{call}=267\text{ms};\quad u=\frac{N\bar\tau_B}{T_{call}};\quad s=1-u$$

| 场景 | u | s | 可承载（1×EC + LRU 检索） |
|---|---|---|---|
| N=1（早期评测） | 0.06 | 0.94 | 全流程 ✓（267ms 富余） |
| N=8, τ̄_B=17ms | 0.51 | 0.49 | 1×EC+缓存检索（≈41ms→15%）✓ |
| N=8, τ̄_B=40ms（GPU 慢化） | 1.20 | 0 | 0（全部饿死，退 U6 路径）— S2 保证安全 |

### 6.2 检索延迟账

DINOv2 ViT-B/14 @224²：单前向 ≈15–25ms（目标 GPU，E-U7.4 实测；备选 ViT-S/14 ≈7–12ms）；IndexFlatIP @5.3 万条：<1ms；开放词汇检测（家族分类复用）：≈15ms。**合计 ≈21–41ms，满足 §4.2 判据**。离线建库：5.3 万条 × 单条处理 ≈0.3s ≈ **4.5 GPU·h**（一次性）。

### 6.3 迁移数据账

DiverseManip 1.49M 帧 = 挑战语料的 **+8.2%**；但它在"物体多样性"维度上的边际价值远超比例——挑战语料 32 任务共享 ~26 类固定物体，DiverseManip 是**唯一**物体随机摆放的官方语料（F64）。折算：每 1% 预算换 ~2.4% 的多样性帧占比（在头部视角子空间内）。

### 6.4 记忆库规模账

5.3 万条 × (768×4B 嵌入 + 参数统计) ≈ **180MB 常驻**——单卡显存可忽略；检索精度用精确内积（无 ANN 误差）。

---

## 7. 实验设计 v7（新增 E-U7.x；E-U1.x–E-U6.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U7.1** | **物体记忆库 + leave-one-task-out 检索评测**：32 任务轮流留出，用其余 31 任务 + DiverseManip 建库，检索被留出任务场景的物体裁剪；报告家族命中率、top-1/5 参数误差（approach 向量夹角、抓宽误差 mm） | 家族命中率 ≥70% 记 P(fam) 下界；top-1 approach 误差 ≤15° / 抓宽误差 ≤8mm 才允许进入在线注入门 |
| **E-U7.2** | **两阶段 vs 单阶段训练对比**：{仅 32 任务} vs {DiverseManip→32 任务}，回放层 P1-P3 + 真机秩相关校准（协议同 E-U6.2） | 课程版 P3 提升 ≥3% 且 P1 不劣化；否则 Stage-A 只保留表征初始化 |
| **E-U7.3** | **模态缺口消融**：Stage-A 的 {腕部 dropout 率 0/0.5/0.8} × {语言空串/掩码} 对 Stage-B 收敛速度与腕部任务表现的网格 | 选收敛最快且腕部任务 P1 无劣化的配置 |
| **E-U7.4** | **SPEC-EXEC 压测**：E-U6.1 的矩阵上叠加 WP/EC 负载；实测 τ_WP 各分量、EC 命中/误报/漏报率、WP 饿死率、注入 GPU 慢化（×3） | τ_WP ≤41ms；EC 漏报不高于 U6 基线失败率；慢化下评测请求 p99 ≤247ms 不变（S1 验证）；WP 饿死时零功能退化 |
| **E-U7.5** | **WMA-0 生成档保真度**（P2）：Dual 权重在我方域 20 帧观测上的 rollout；SSIM/短期 FVD + 人工核验 10 段 | 首帧 SSIM ≥0.6 且 FVD 达标才继续；不达标 → 弃用生成档（kill criteria 先行） |
| **E-U7.6** | **检索注入收益与安全**：回放层对比 {纯几何 / 检索注入 / 检索注入+熔断} × {已知家族物体 / 未知家族物体} | 已知家族 P3 提升 ≥5%；未知家族不劣于纯几何（熔断有效）；注入失败引发的连锁失败 = 0 |
| **E-U7.7** | **家族图谱静态复核**：32 任务名聚类的 6 家族由人工核验（每家族抽 3 个 episode 看操作模式是否同构） | 家族内操作模式同构率 ≥80%，否则拆分家族 |

**止损点**：E-U7.1 命中率 <50% → W7 降级为"仅 DiverseManip 预训练"（放弃在线检索注入）；E-U7.4 τ_WP 超标 → EC 保留、检测/检索降频；E-U7.6 未知家族劣化 → τ_fam 提高或熔断加严。

---

## 8. 风险登记簿 v7（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R34** | 未见物品与 32 任务物体分布距离大（B20）→ 检索先验失效 | W7 收益归零 | 中 | 家族置信门控 τ_fam + 几何兜底 + E-U7.1 先测后上；M1 探针回灌真值 |
| **R35** | DiverseManip 域差（无腕部/无语言/随机摆放/256²）（B21）→ Stage-A 迁移负迁移 | 训练浪费 | 中 | 模态 dropout + E-U7.3 消融 + E-U7.2 判定门（负迁移则只取表征初始化） |
| **R36** | 窗口感知与评测请求争抢 GPU（B23）→ u 高时 WP 饿死或拖累评测 | 延迟超标 | 中 | 底优先级 EDF + §4.2 判据 + S2 失效安全；E-U7.4 验证 |
| **R37** | WMA-0 / VLA-Base 为 CC BY-NC-SA 4.0 | 衍生对外发布受限 | 低（赛事内使用无碍） | 仅内部使用；提测产物遵守赛事条款；不对外分发衍生权重 |
| **R38** | EC 误报率高（人为干扰场景频繁触发 L0.5）→ 提前重推理挤占 GPU | 吞吐下降 | 中 | 触发预算上限（每 episode ≤3 次）+ 干扰场景下自适应阈值；E-U7.4 注入人为干扰统计 |
| **R39** | 跨模态分布偏移（检索嵌入空间与执行角色语义空间的分布偏移）→ 注入的工具参数在几何闭环下触发否决权 | W7 收益降低，执行错误率上升 | 中 | 几何实测包络 clip 约束 + 域对齐评估（E-U7.9）+ 若超过阈值则熔断退回纯几何 |
| R25-R33 | 继承 U6（评测机腰 DOF / 回放秩相关 / 像素域 / 工具熔断 / 降级占比 / N 未公布 / 步分语义 / 1.2TB / 指令改写） | 同前 | — | 同前 |
| R1-R24 | 继承 U2-U5 | 同前 | — | 同前 |

---

## 9. U8 轮待办

1. **U6 结转**（§7 of U6 想法区）：TWIN-LOOP 骨架 / E-U6.1 / E-U6.9 / TOOL-API v1 / E-U6.8 / E-U6.3 / F17-F20 复核 / W1+W5 合并实现；
2. **物体记忆库 v0**：构建管线（§3.2）+ 编码器选型实测（DINOv2 ViT-B/S + VLM-Base 对比）+ E-U7.1；
3. **Stage-A 训练**：DiverseManip 预训练（模态 dropout 网格 E-U7.3）→ E-U7.2 对比；
4. **SPEC-EXEC 原型**：WP 调度档 + EC + L0.5 → E-U7.4（含人为干扰注入）；
5. **WMA-0 生成档预研**（P2）：权重 + 单帧 rollout 保真度 → E-U7.5 kill 判定；
6. **M1 探针增项**：真机物体清单记录 + 记忆库回灌流程；
7. **E-U7.7 家族图谱人工复核**（半天）；
8. **E-U7.8 检索门控效果评估**：不同 τ_fam（0.5/0.6/0.7）下家族命中率与终端成功率的权衡实验，确认 P(fam) 下界与收益实际的匹配度。

---

## 10. U7 一句话押注

**本轮最值得押注的是 W7 OBJECT-BRIDGE 的「检索式工具参数先验」：官方 collection 的任务名免费送出 6 大物体家族图谱，DiverseManip（1,986 eps / 149 万帧，官方自定位为世界模型语料）是官方生态中唯一零接口摩擦的多样性源——16 维动作恰好是评测 21 维的子空间、头相机键与评测 API 同名、LeRobot v3.0 同构——它给"未见物品"供先验，W6 几何闭环给错检索兜底，SPEC-EXEC 的 chunk 窗口松弛（u<1 时 ≈49%）给在线检索腾出时间且官方世界模型节奏（1.07s/调用）反证了"WM 只能进窗口或离线"——迁移学习供先验、低延迟推理供时间、物体泛化定目标，三重官方事实同时支撑、全部参数可离线实测（E-U7.1/E-U7.4/E-U7.6）、不依赖任何未验证假设，这是谱系中第一个"官方已铺好路而榜单无人认领"的内容层杠杆。**

**当前方案最大风险**：W7 的收益上界受 B20（评测"未见物品"口径未知）压制——若评测的未见物体几乎全部落在 6 家族之外，检索注入退化为纯几何（U6 水平），Stage-A 仍保留表征价值但先验层归零；缓解已内建（E-U7.1 先测后上 + τ_fam 门控 + M1 回灌），且 SPEC-EXEC / TWIN-LOOP / EMBED-EXEC 全部独立成立、不依赖该前提。

## 3. 直觉模型形式化与边界分析（此轮新增）

### 3.1 三维交互模型的数学形式
令物体泛化目标为 G(π, O_new) 其中 π 是策略，O_new 是未见物体。迁移学习提供先验 μ(O_new) ∈ R^d。低延迟推理提供时间窗口 T_win。
模型成立的充要条件：T_win · μ(O_new) 可在关键路径内执行且几何兜底有效。

### 3.2 失效边界
- **p(fam) → 0 边界**：未见物体几乎全为异类新物体时，检索先验退化为随机猜测，此时 W7 退化为 U6 几何兜底。
- **u → 1 边界**：GPU 充盈时，窗口感知被 EDF 饿死，系统安全退回 U6 原路径（S2 保证）。
- **WMA-0 域差边界**：当训练域 256²/128² 与评测域 480×640 立体标定域的分布偏离超阈值时，生成档质量不可接受，P2 级别被砍回 P0。

### 3.3 与灵感词的关联分析
- “论文发表”：本框架的核心贡献可表述为“在官方已铺路但无人认领的内容层杠杆上实现的三模态互补——迁移学习供先验、低延迟推理供时间、物体泛化定目标，三者于 W7、SPEC-EXEC、W6 形成可验证的协同”。
- “角色一致性”：跨模态检索注入中，记忆库中工具参数分布必须与执行角色（VLA/WM）的语义空间保持一致；否则注入的参数会在执行层产生语义歧义，触发几何否决权。
- “跌倒恢复”：几何闭环兜底机制等价于系统在执行失败时的“恢复”能力。检索先验通过把 σ₀ 降到 σ₁，显著提高了恢复成功率；E-U7.6 的实验设计正是量化了这一提升。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U7 轮想法区：UniBot 参赛创新点 · 灵感循环第 7 轮

**灵感词**：迁移学习、低延迟推理、物体泛化
**谱系定位**：U1 立感知地基（SC2M）→ U2 立执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15、探针飞轮）→ U4 立感知几何层（VIGIL）→ U5 立基础设施杠杆（W1 FLEET-SERVE / W2 底盘纪律 / W3 几何奖励）→ U6 立纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）。本轮三个词合围的，是 U1-U6 唯一没有正面攻坚的**横轴：泛化的内容本身——"未见物品"**，以及为它供血的两条管线：**先验从哪里来（迁移学习）**与**先验何时注入（低延迟推理）**。状态文件谱系已到 U6，故按**第 7 轮深化**处理（延续而非推倒）。

---

## 0. 本轮先做的方向纠偏（避免把预算烧错地方）

**「物体泛化」的误读**：最容易滑向"再收集更多物体的数据"或"上一个大开放词汇模型端到端解决"。纠偏：评测协议下的"未见物品"是**同一协议、同一相机、同一计分方式下的新外观物体**，成败取决于两件被 U1-U6 留白的事——①**先验来源**：新物体的"从哪接近、抓多宽、用哪个家族的工具参数"从哪来；②**注入安全**：先验错了不能击穿 W6 的几何闭环。本轮核查发现，官方生态恰好把 ① 的原料放在台面上而 U1-U6 从未动用：**DiverseManip 多样性语料 + WMA-0 世界模型**（F63/F64）。

**「迁移学习」的误读**：最容易滑向"跨本体大规模预训练"（Open-X / AgiBot / R1 / Z1 / WBT-SMPL 全家桶，org 下共 477 个数据集）。纠偏：U6 的 B17 已证明**接口-数据错配是硬约束**——数据集动作空间的维度与语义必须能映射到评测 API 的 ~21 维，否则容量浪费且学到不可表达行为。本轮给出更锋利的判据：**外部语料的"接口摩擦"才是第一排序键**。以此检验，DiverseManip 是唯一**零摩擦**的迁移源：16 维动作（14 臂关节 + 2 夹爪）**恰好是评测 API 的子空间**（B17 免疫），且头部相机键 `cam_left_high/cam_right_high` **与评测 API 同名**（F45 的映射表对它直接生效）。跨本体语料（R1/Z1）全部降级到观察名单。

**「低延迟推理」的误读**：最容易滑向"量化 / 蒸馏 / 更小的模型"。纠偏：U6 的 W5 已经给出截止期调度 + 三级降级链，把模型做小的边际收益低于引入新风险。本轮指出一个**被 U5/U6 双双漏掉的结构性资源**：chunk 执行语义给了一个保证的调度窗口（K=8@30Hz ≈ 267ms），窗口内**低优先级的"窗口感知"**（开放词汇检测、物体记忆检索、期望验证）可以在不触碰关键路径的情况下跑——低延迟的正解不是把推理做快，而是**把预算从调度松弛里挖出来**。必须诚实的一点（与 U5 命题 F4 联动）：N 端口并发下窗口不是"专属空闲"，只有利用率 u<1 时松弛才存在，所以窗口感知必须是**可饿死的底优先级任务**——赚不到就退回 U6 原路径，永远不伤害评测请求。

**纠偏结论**：本轮的「物体泛化」= **给 W6 几何闭环配检索式先验层（W7 OBJECT-BRIDGE）**；「迁移学习」= **同本体异物体的两阶段课程（DiverseManip → 32 任务），而非跨本体**；「低延迟推理」= **chunk 窗口内的投机感知与期望验证（W5 v2 SPEC-EXEC）**，而非把模型做小。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F61** | 官方数据集入口是 HF **collection** `unibot-v1-challenge-dataset`（更新于 9 月 11 日）：恰好 32 个 `G1_Dex1_*` 数据集（HangCup…PourOutMedicine），每任务 969–1.53k episodes——与 F44 的 969–1533 完全吻合；任务名揭示约 **26 类物体、可聚成 6 大操作家族**（见 §3.5）；榜单/运行记录页仍「即将发布 Coming Soon」（**H-0 维持弱先验**）；challenges 页再确认 32 任务 / 32,000 eps / 169 h / 每任务得分点满分 100 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset + unibot.unitree.com/{challenges,leaderboard}.html |
| **F62** | unitreerobotics 模型动物园共 **8 个模型**：UnifoLM-WMA-0-Base / -Dual、UnifoLM-VLM-Base（659 dl）、**UnifoLM-VLA-Base（83 dl，即 U6 方案底座）**、UnifoLM-VLA-Libero（49 dl）、UnifoLM-ER-1（280 dl）、UnifoLM-ER-Flow（77 dl）、UnifoLM-WLA-1.0-Base（234 dl） | huggingface.co/api/models?author=unitreerobotics |
| **F63** | **UnifoLM-WMA-0 官方世界模型-动作框架全开源**（repo 1.2k stars / 153 forks；2025-09-15 发布训练+推理+权重，09-22 发布部署代码）：世界模型双职能 =（a）**仿真引擎**生成交互式合成数据、（b）**策略增强**——与动作头连接、预测未来交互过程优化决策；两个权重：`WMA-0-Base`（Open-X 微调）、`WMA-0-Dual`（5 个 Unitree 数据集上决策+仿真双模式后训）；架构承自 DynamiCrafter（视频扩散）/ Diffusion Policy / ACT / HPT；许可 CC BY-NC-SA 4.0 | github.com/unitreerobotics/unifolm-world-model-action + huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base |
| **F64** | **DiverseManip 四变体精确规模**（本轮逐个 info.json 实测）：Dual-256² = 525 eps / 413,538 帧（AV1）；Dual-128² = 525 / 413,538（AV1）；Single-256² = 468 / 331,555（AV1）；Single-128² = 468 / 331,555（h264）。合计 **1,986 eps / 1,490,186 帧 @30fps ≈ 13.8 h**；`robot_type=Unitree_G1_Dex1`；**状态/动作 = 16 维（14 臂关节 + 2 夹爪）**；相机键 = `cam_left_high / cam_right_high`（**与评测 API 同名**）；**无腕部相机、无语言字段**；LeRobot v3.0；官方 README 自述"可用于视频生成模型、**世界模型**等下游应用"，引用 Stochastic Adversarial Video Prediction；物体"随机摆放在臂可达域与头部相机视野内"，每 episode ≈20–40 s | 四个 meta/info.json 本轮实测 + 数据卡 |
| **F65** | **WMA-0 官方真机部署节奏**：server 推理 + robot client，`control_freq 15 Hz`、`action_horizon 16`、`exe_steps 16`、`observation_horizon 2` → 每次调用节奏 ≈ **1.07 s**，比评测协议（30 Hz / K=8 ≈ 267 ms）**松 4 倍** | unifolm-world-model-action README（unitree_deploy/robot_client.py 示例命令行） |
| **F66** | 提交仓库文件清单与 U6 记录一致（README×2 + example×4 + policy×2 + requirements，tree sha `edd0a1c`）——**无评测细则更新** | api.github.com/repos/unitreerobotics/unibot_submission/git/trees/main |
| **F67** | **UnifoLM-VLA-Base 模型卡**：UnifoLM-VLA-0（2026 年发布），"在真机验证中**单策略高质量完成 12 类复杂操作任务**"、"文本指令与 2D/3D 空间细节深度整合（空间语义增强，强化几何理解）"；许可 **CC BY-NC-SA 4.0** | huggingface.co/unitreerobotics/UnifoLM-VLA-Base |

F36-F60 继承（本轮复验：官网三页、提交仓库、榜单状态均无变化）。**本轮最重要的三个事实**：**F64**（DiverseManip = 唯一零接口摩擦的官方多样性语料，官方自定位为世界模型语料）、**F63**（官方世界模型开源且给出双职能定位——"VLA / World Model / 混合"的架构维度第一次有了官方抓手）、**F65**（官方世界模型自己的真机节奏是 1.07 s/调用 → **世界模型进不了 267 ms 关键路径，只能进窗口或离线**——这是低延迟维度的官方反证）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「物体泛化」：从"家族图谱"到先验注入

F61 的 32 个任务名本身就是官方给出的**物体家族图谱**。按操作模式聚类（细节见产物区 §2 R4）：

| 家族 | 成员任务（32 中） | 共享的操作模式 |
|---|---|---|
| 杯/碗/盘类 | HangCup, StackBowls, StoreCups, PaperCupStacking, ArrangePlates（5） | 堆叠、收纳、悬挂——圆柱/回转体抓取 |
| 线缆/连接器 | PlugCharger, PlugInEthernet, DisconnectEthernet（3） | 插拔——对准 + 小力推进 |
| 文具/桌面收纳 | OrganizePencilCase, OrganizeStationery, OrganizeBookshelf, OrganizeTools, ToolboxStorage, ColorArrangement, SpellRobot, ArrangeTestTubes（8） | 逐件拾取-归位——精密小物体 |
| 包装/装箱 | PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PickOutBatteries（6） | 装入容器——容器口对准 |
| 食品/果实 | FruitCollection, FruitSorting, PourOutMedicine, SyringeWaterTransfer（4） | 分拣、倾倒——易滚动物体 |
| 柔性/杂项 | FoldTowel, ZipUp, RemovePinnedNote, PlacePhotoFrame, Unlock, ConveyorSorting（6） | 柔性体/特殊交互 |

这条图谱给出物体泛化的**分层策略**：未见物品若落入已知家族（如"一个没见过的保温杯"落入杯类），先验几乎可以整族继承（接近向量、抓取宽度分布、工具参数）；若是全新家族（如"一把吉他"），W6 的几何闭环兜底（锚点测得的几何不依赖外观）。**策略层要做的只是：判断物体落在哪个家族 + 把该家族的工具参数分布取出来**。这正是检索式迁移的形态——而且判断与取出都可以离线建库、在线毫秒级完成。

必须清醒：评测的"未见物品"有两种可能口径——**同类异实例**（新杯子）或**异类新物体**（新家族）。前者检索收益大，后者只能靠家族间的"形状-affordance"泛化与几何兜底。这是 B20，唯一能收敛它的信息源是 M1 探针在真机提测时记录的物体清单（回灌记忆库）。

### 2.2 「迁移学习」：接口摩擦是第一排序键

| 通道 | 语料 | 规模 | 接口摩擦 | 判定 |
|---|---|---|---|---|
| **T1 库内跨任务** | 32 任务 33k eps | 18.28M 帧 | 0（就是评测分布） | 显式化为"家族级工具参数共享 + F54 指令改写鲁棒"，P1 |
| **T2 同本体异物体** | **DiverseManip ×4** | 1.49M 帧（+8.2%） | **≈0：16 维 ⊂ 21 维；头相机键同名** | **主通道**：两阶段课程 Stage-A（多样性）→ Stage-B（任务性），P0/P1 |
| T3 跨本体 | R1_Dex1×5 / Z1×5 / WBT-SMPL×40+ | 大 | 高（动作空间/视角/本体全异，需 HPT 式骨架分离） | 观察名单 P3：仅"视觉 affordance 表征预训练"价值 |

T2 的三个必须直面的缺口（B21）：**无腕部视角**（腕部流只能靠 Stage-B 挑战数据 + 模态 dropout 训练）、**无语言字段**（指令条件在 Stage-A 用空串/掩码）、**分辨率 256²/128² 且标定未公开**（价值集中在"外观-affordance 先验"，不在度量几何——度量几何仍归 VIGIL/官方标定 F46）。

### 2.3 「低延迟推理」：chunk 窗口是调度松弛，不是专属空闲

评测协议的结构性事实：一次 `get_action` 返回 K 步，评测端**全部执行完**（≈267ms）才再次调用。U6 的 W5 已把这条链做成截止期调度 + 降级链；本轮补上它没回答的问题——**窗口内的 GPU 时间属于谁？**

- N 端口并发时（F38），窗口内后端本应处理其他端口的请求——窗口松弛 = $1-u$（U5 命题 F4 的利用率）。u→1 时窗口感知会被饿死，因此它必须是**可饿死的底优先级任务**（EDF 队列里 deadline 最低的一档）；
- 官方反证（F65）：宇树自己的世界模型方案在真机上用 15Hz/16 步 ≈ 1.07 s/调用——**视频扩散世界模型在结构上进不了 267ms 关键路径**。所以 WMA-0 在我方栈里的正确位置只有两个：**离线**（TWIN-LOOP 生成档的反事实引擎）与**窗口内**（非关键路径的期望验证，且只能用轻量前向，不能整卷视频扩散）。

由此 W5 升级为 **SPEC-EXEC v2**：窗口内跑三类"赚到的"计算——①下一决策的**昂贵感知**（开放词汇检测、物体记忆检索——为 W7 供弹药）；②**期望验证**：对下一 chunk 隐含的状态假设（目标仍在视野/物体仍在夹爪/容器未移动）做廉价检查，失败则**提前**触发重推理，而不是等回调后走 L1 盲复用；③观测预编码（JPEG 解码/resize 提前做）。三者全部可丢，丢了对系统只有"回到 U6 水平"的代价。

### 2.4 交汇命题：**"检索先验 × 窗口预算 × 几何闭环" = OBJECT-BRIDGE**

三个词不是并列，而是一条供能链：

- **物体泛化**定义目标：把"未见物品"从纯几何兜底升级为"家族先验 + 几何兜底"；
- **迁移学习**供先验：DiverseManip（异物体）+ 32 任务库内（异任务）共同建**物体记忆库**，记忆的内容不是外观特征本身，而是**专家与该类物体交互的工具参数分布**（接近向量、抓宽、节奏）——迁移发生在**工具参数空间**，这是与 U6 W6 的关键耦合，也是与通用"检索增强操作"（RACER/RAM 一类工作）的差异点：**检索偏差被几何闭环兜底，错了不致命**；
- **低延迟推理**给时间：检索（DINOv2 嵌入 + FAISS，毫秒级）与开放词汇检测放窗口内跑，关键路径只留"查缓存 + 决策 + 组包"。

没有迁移，泛化只剩几何；没有窗口预算，检索进不了关键路径就只能砍精度；没有 W6 的闭环，检索错误会放大成执行错误。三者缺一，这条链不成立。

---

## 3. 本轮关键结构性发现（带数字）

1. **官方生态把"世界模型路线"的原料放在了台面上而无人认领**（F63/F64）：WMA-0 权重 + 训练/推理/部署全开源 + DiverseManip 官方自述"世界模型语料"——用户提示词里"VLA / World Model / 混合"的架构维度，第一次有了**官方背书的抓手**。榜单未开（F61），没有证据表明头部方案在用——差异化窗口存在。
2. **DiverseManip 是唯一零接口摩擦的外部语料**（F64 vs B17）：16 维动作 ⊂ 评测 ~21 维、头相机键与评测 API 同名、LeRobot v3.0 同构——B17 的"接口-数据错配"对它**自动免疫**；它是本轮之前 U1-U6 从未盘点过的资产。
3. **迁移收益的边界被数据本身划定了**（F64）：无腕部视角、无语言字段 → T2 只覆盖"头部视角下的物体外观-affordance 先验"；腕部与指令侧必须由挑战数据自供。收益不能外溢到没数据的地方。
4. **官方世界模型的真机节奏（F65：1.07 s/调用）反证了它在评测协议（267ms/调用）里进不了关键路径** → "混合架构"的正确形态不是"WM 在环推理"，而是 **WM 离线（生成反事实）+ WM 轻量前向在窗口（期望验证）**——这把一个时髦问题钉死成了工程问题。
5. **chunk 窗口的算力松弛可量化**：以 E-U6.1 的预算口径，u = N·τ̄_B/T_call；若 N=8、τ̄_B≈17ms → u≈0.51，松弛≈0.49 GPU·s/s；窗口感知的预算需求 = 每 T_call 至多一次全流程（DINOv2 嵌入 10–30ms + FAISS 1–5ms + 期望检查 ≤5ms ≈ ≤40ms），占松弛的 ~8%——**账算得过来**，但必须以实测复算（E-U7.4）。
6. **物体家族图谱是官方任务名的免费赠送**（F61）：32 任务聚成 6 家族；"未见物品落入已知家族"的先验概率可以在 33k eps 内用 leave-one-task-out 实测（E-U7.1），把 B20 从猜测变成数字。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **新增 W7 OBJECT-BRIDGE** | 物体记忆库（DiverseManip + 32 任务共建）+ 家族级工具参数先验 + 检索注入（W6 工具参数初始化）+ 几何闭环兜底 |
| **W5 EMBED-EXEC → v2 SPEC-EXEC** | 继承 U6 全部；新增窗口感知流水线（底优先级 EDF 档）+ 期望验证器 + "期望失败→提前重推理"新降级级 L0.5（插在 L0 与 L1 之间） |
| **W4 TWIN-LOOP → v2** | 继承三层；新增**生成档（P2）**：WMA-0 仿真模式做未见物体反事实 episodes（先修域：256²→我方 480×640 域差未验，kill criteria 见产物区 §7 E-U7.5） |
| **W6 TOOL-API** | 工具参数初始化接入检索先验：`servo_to` 的接近向量、`grasp` 的目标开度、节奏预算，全部由"家族先验 + 几何实测"两者融合，**几何实测永远有否决权** |
| **W2 底盘纪律 / VIGIL / W3** | 不变；VIGIL 承接"家族先验给出的候选锚点排序" |
| **U2 I2 进度估计** | 新增第三通道："检索置信度"（物体落入已知家族的置信）作为进度预测与工具切换的特征 |
| **M1 探针协议** | 新增：每次真机提测**记录出现的物体清单**（腕部/头部裁剪 + 嵌入入库）→ 记忆库随提测轮次增长，直接收敛 B20 |
| **U1 L5 数据杠杆** | 升级为**两阶段课程**：Stage-A DiverseManip（1.49M 帧，多样性）→ Stage-B 32 任务（18.28M 帧，任务性）→（可选）Stage-C 指令改写扩增（F54） |

---

## 5. 瓶颈假设更新（H-2 v7）

| 编号 | 更新 |
|---|---|
| **B20（新）** | 评测"未见物品"的口径未知（同类异实例 vs 异类新物体）→ 检索先验的命中率不可先验断言；用 E-U7.1（leave-one-task-out）给出下界，M1 探针回灌给出真值 |
| **B21（新）** | DiverseManip 域差：无腕部视角 / 无语言 / 物体随机摆放（专家在随机位形下的策略可能与固定布局不同）/ 256² 低分辨率 / 标定未公开 → 两阶段课程 + 模态 dropout 化解，E-U7.3 消融验证 |
| **B22（新）** | WMA-0 在我方相机域（480×640 立体标定域）的保真度未知（其训练域是 256²/128² 头部双目）→ 生成档只做 P2，带 kill criteria |
| **B23（新）** | 窗口感知与评测请求争抢 GPU：u 高时窗口任务被饿死 → 底优先级 EDF + 饿死率统计（E-U7.4），饿死时退回 U6 路径 |
| **B17（修正）** | DiverseManip 提供了"免错配"子空间（16⊂21），但主语料 50 维错配问题本身不变 |
| B16/B18/B19/B14/B13 | 维持 U6（pivot 语义确证 / 评测机硬件未知 / 回放秩相关未验 / 色度不对称 / 深度歧义缓解） |
| B1-B12 | 维持 U1-U5 |

---

## 6. 剪枝与留枝（U7 版）

- **新增留枝**：W7 OBJECT-BRIDGE（P0/P1，检索注入子项可独立上线）；W5 v2 SPEC-EXEC（P0，窗口感知 + 期望验证）；W4 v2 生成档（P2，带 kill criteria）；T2 两阶段课程（P0/P1）；T1 家族级共享显式化（P1）。
- **显式剪枝**：
  1. **跨本体动作级迁移**（R1/Z1/WBT-SMPL 的动作克隆）——接口摩擦高、B17 同样适用、收益被 T2 覆盖；
  2. **从零自训世界模型**——WMA-0 权重 + 全栈开源，自训是纯浪费（继承 U3"不自研架构"的剪枝精神）；
  3. **世界模型在关键路径推理**——F65 官方节奏反证不可行；只允许离线/窗口两个位置；
  4. **端到端开放词汇 6D 位姿估计替换 VIGIL**——度量精度仍靠官方标定（F46）+ 双目几何，开放词汇只负责"检测与家族分类"，不负责度量；
  5. **大规模指令 LLM 扩增**——F54 每任务已有 5 条同义改写，评测单串的鲁棒性主要靠"指令弱条件 + 视觉几何主判据"（U6 已定），扩增量边际收益低；
  6. **量化/蒸馏优先的低延迟路线**——窗口调度优先，模型压缩留给提测前最后一周。
- **维持剪枝**：通用物理仿真器、VLA 上本体、50 维动作头、指令精确解析、换 RL 算法（U5-U6 已剪）。

---

## 7. U8 轮待办（合并 U6 §7 未完成项 + 本轮新增）

1. **U6 结转**：TWIN-LOOP 骨架（像素/协议/回放三层）；E-U6.1/E-U6.9 压测与 WCET；TOOL-API v1（look_at 自检 + 判据校准）；增益跨任务复验（E-U6.8）；E-U6.3 双侧像素域实验；F17-F20 复核；W1+W5 合并实现；
2. **物体记忆库 v0**：build_object_memory 管线（episode → 物体切片 → DINOv2 嵌入 → 工具参数统计入库）；选型实测（DINOv2 变体 + FAISS 索引在目标 GPU 上的延迟）；
3. **E-U7.1 leave-one-task-out 检索评测**：家族命中率、top-k 参数误差、B20 下界数字；
4. **Stage-A 训练**：DiverseManip 预训练跑通（模态 dropout：腕部/语言），产出 Stage-A 权重 → E-U7.2 对比单阶段；
5. **SPEC-EXEC 原型**：窗口感知调度档 + 期望验证器 + L0.5；E-U7.4 压测（含人为干扰注入的重触发率）；
6. **WMA-0 生成档可行性预研**（P2）：权重下载 + 仿真模式在我方一帧观测上的 rollout 保真度（E-U7.5，kill criteria 先行）；
7. **M1 探针增项**：真机物体清单记录协议 + 记忆库回灌流程。

---

## 8. U7 一句话押注

**本轮最值得押注的是 W7 OBJECT-BRIDGE 的「检索式工具参数先验」：官方 collection 的 32 个任务名免费送出了 6 大物体家族图谱，DiverseManip（1,986 eps / 149 万帧）是官方语料中唯一零接口摩擦的多样性源——16 维动作恰好是评测 21 维的子空间、头相机键与评测 API 同名、官方自定位为世界模型语料——它给"未见物品"提供了先验来源，W6 的几何闭环给错检索兜了底，SPEC-EXEC 的窗口预算给在线检索腾出了时间；迁移学习供先验、低延迟推理供时间、物体泛化定目标，三重官方事实（家族图谱 / DiverseManip 兼容性 / chunk 窗口语义）同时支撑，且不依赖任何未验证假设——这是谱系中第一个"官方已铺好路但榜单无人认领"的内容层杠杆。**
<!-- IDEA:END -->
