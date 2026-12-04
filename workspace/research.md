<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B11（灵感循环 · 交互设计 / 避障控制 / 持续学习）

**本轮随机灵感词**：动力学、排行榜、具身智能大模型

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解；灵感循环新实例第 1 轮，顺延编号 UB-B11；承接 UB-B10（IntentBT-Fusion），开启「DISC」子线。

**本轮定位**：B11 基于 B10 的「感知-认知-行动闭环」，补闭环缺口：①B10 的 I3 判「人因意图三类」，但官方 human_1/human_4 注解是「对象状态扰动+动作复原」——非单调任务；②B10 安全投影是「一律远离」，对插网线、拉拉链、叠毛巾是过度约束；③B10 飞轮是单轮数据选择+TIES，缺跨轮抗遗忘与共享适配器。灵感词对应：动力学→非单调状态恢复；排行榜→模型无关包装器；具身智能大模型→共享 LoRA 持续学习。

**直觉与动机**：

1. **官方 human_1/human_4 注解是钥匙**：人把目标物移动/拿走、把盖子拧回、把拉链拉开——这是「步骤状态被撤销」的扰动。一个只会「预测下一步」的 VLA，会把「已完成步骤」当作完成，或者追一个已移动的目标；它不会主动检查「刚才那一步是不是被撤销了」。谁能把**步骤状态**做成可观测、可回滚、可续接的，谁就能在干扰场景拿到结构性优势。

2. **步骤分是 100 分制，2–5 个得分点**：「做完一步」本身就有分；恢复时最重要的不是「把整段重做」，而是「保住已完成步骤、只重做被撤销步骤」。SSM 把官方评分点变成 BT 的条件真值，是步骤分的「账本」。

3. **模型无关 wrapper 机会**：官方榜单未公开+是随机占位；不能抄头部 trick，就做一层能套在 WLA-1.0、π0.5、SmolVLA 上的「扰动恢复+语义安全+步骤监视+接口优化」；base 越强，wrapper 的边际收益可能越小，但在 <30% 现实成功率下，恢复/安全/步骤分的边际收益很大。

4. **数据足够做持续学习**：33,276 episodes / 32 任务 / 169h 公开数据；WLA-1.0 LoRA 微调代码已开源。跨轮持续学习的瓶颈不是数据，而是「抗遗忘、合规、门禁」；所以 CSE 必须是「共享 LoRA + replay + 蒸馏 + 门禁」。

5. **立体对是免费深度**：head_stereo_left/right 立体对；SGBM 在桌面尺度足够用。所有竞争者信号集相同，谁先把「立体伪深度 + 人手检测 + 本体残差」做成语义安全层，谁就在干扰物/人为干扰两个场景拿到优势。

**直觉核心洞见**：

- **动力学 → SSM + DIP**：把「步骤」建模为**马尔可夫链**，每个状态 `s` 有完成概率。人为扰动是「反向转移」或「不可逆删除」——这是**动能守恒**的逆向过程。在能量/信息角度，恢复就是「消除扰动熵」+「重建动力学轨迹」；SSM 把评分步骤变成可观测的 `s_t`，DIP 用事件语法把扰动映射到状态回滚。

- **排行榜 → 模型无关包装器**：榜单是「黑箱」的；但我们不需要知道谁是第一，就做一层「任务无关的 wrapper」：DIP/SC-CBF/SSM/IIC 都是 policy class 内的客户端组件，**可套在任何 base 上**。这就像 Linux 内核模块，base 是硬件，wrapper 是驱动。这样我们面对「榜首 <30%」的先验，不需要猜头部trick，而是用工程杠杆直接提升任意 base。

- **具身智能大模型 → 共享 LoRA + 任务条件**：大模型已经具備「具身推理」能力（ER-Flow 预测目标、WLA 处理机器人动作）。我们不必再训练全网，只做「小头+共享适配器」：每个任务的特异性通过 **语言指令 + task embedding + 小头** 表达；LoRA 只更新「扰动处理」与「恢复策略」的子空间，base 冻结。这既符合赛事「单模型」，又能让模型「记住」如何处理「被撤销的步骤」。

**形式化动力学模型**：

令 `S = {s_1, s_2, ..., s_K}` 为任务步骤状态集合，`c_t ∈ {0,1}^K` 为完成向量，`u_t ∈ {0,1}^K` 为回退掩码。人为干扰事件 `e ∈ E = {MOVE, REMOVE, UNDO, MOVE_ENV, MOVE_BASE, OCCLUDE}` 导致的状态变化 `Δc_t = f(e, c_{t-1})`。

恢复过程是**动力学反演**：
\[
c_t = c_{t-1} - \Delta c_t = \mathcal{R}(e)
\]
其中 `\mathcal{R}` 是恢复算子，输出「哪些步骤被撤销、需要重做」。

**最大风险 R-B1101**：扰动误判 × 过度保守 → 任务停滞/步骤分下降。具体有三种失败模式：①人手路过，DIP 误判为干扰 → 过度 Yield；②DIP 漏检 → 追旧目标；③SC-CABF 把目标物当障碍 → 插网线被挡。缓解：双阈值 + 两帧确认 + 接触门控 + 误判回退。

--- 产物区 ---

# UB-B11 产物：DISC —— 动力学恢复 × 排行榜包装器 × 共享LoRA

## 0. 深度增量创新点

### IP-B1107 动力学状态恢复协议（Dynamical Step Restoration，DSR）

**一句话**：把步骤状态建模为**马尔可夫链**，人为扰动是「反向转移」，恢复是「动力学反演」；用 SSM 记录 `c_t/u_t`，用 DIP 把事件映射到 `Δc_t`，BT 直接读 `c_t` 决定「跳过/重做/恢复」。

**动机**：官方 human_1/human_4 注解是「对象状态扰动+动作复原」。一个只会「预测下一步」的 VLA，会把「已完成步骤」当作完成，或者追一个已移动的目标。我们需要一个**可观测、可回滚、可续接**的步骤状态。

**关键定义**：
- 状态空间 `S = {s_1...s_K}`：每个 `s_k` 是「第 k 步完成」的布尔
- 完成向量 `c_t ∈ {0,1}^K`
- 回退掩码 `u_t ∈ {0,1}^K`：`u_t[k]=1` 表示 `s_k` 因扰动被撤销
- 事件 `e ∈ E = {MOVE, REMOVE, UNDO, MOVE_ENV, MOVE_BASE, OCCLUDE}`
- 恢复算子 `\mathcal{R}: E × S → S`：`c_t = c_{t-1} - \mathcal{R}(e)`

**事件→状态影响矩阵**：

| 事件 | 受影响步骤 | Δc | 恢复 |
|---|---|---|---|
| MOVE(obj) | 当前步骤 k | `Δc[k]=1` | 重定位目标，retry(k) |
| REMOVE(obj) | 当前步骤 k, 下一步 j | `Δc[k:j]=1` | UNREACHABLE(k)，保已完成，secure_finish |
| UNDO(step) | 具体步骤 k | `Δc[k]=1` | `c[k]=0`，re-enter(k) |
| MOVE_ENV(rack) | 依赖坐标系的步骤 | 位置更新 | UPDATE pose，re-plan |
| MOVE_BASE | 全工作空间 | 重新定位 | RELOCALIZE base |
| OCCLUDE | 当前动作 | 暂停 | WAIT 1s，THEN relocalize |

**恢复算法**：
```
Algorithm DSR-Recovery(e, k_affected)
1. if e == UNDO(k): c[k] ← 0; BT.reenter(k)
2. if e == MOVE(obj): update_target(obj); BT.retry(k)
3. if e == REMOVE(obj): mark_unreachable(k); BT.secure_partial()
4. if e == MOVE_ENV: update_coordinate(); BT.replan()
5. if e == MOVE_BASE: relocalize_base(); BT.replan()
6. if e == OCCLUDE: wait(500ms); if still occluded: relocalize()
7. smooth_via_OTG();
8. log(event, recovery, step_score_impact)
```

**可行性**：高。规则+小头；CPU <1ms；无额外硬件。

**风险**：误判 → R-B1101；漏判 → 继续追旧目标。

### IP-B1108 排行榜无关包装器（Leaderboard-Agnostic Wrapper，LAW）

**一句话**：把「扰动恢复+语义安全+步骤监视+接口优化」做成模型无关的 wrapper，套在 WLA-1.0、π0.5、SmolVLA 任意 base 上；不依赖榜单，也不受头部trick约束。

**动机**：官网榜单是「Coming Soon」+ 随机占位脚本；实际榜单未公开，用户侧「榜首 <30%」只能是先验。我们不需要知道谁是第一，就做一层「任务无关的 wrapper」。

**组件**：
- DIP：事件语法 → 状态回滚
- SC-CBF：立体障碍 + allowed/forbidden 接触
- SSM：步骤谓词 → c_t/u_t
- IIC：延迟优化 + 并发隔离

**接口协议**：
```
class PolicyWrapper:
    def __init__(self, base_policy, task_spec):
        self.base = base_policy
        self.dip = DIP()
        self.cbf = SCCBF()
        self.ssm = SSM(task_spec)
        self.iic = IIC()
    
    def get_action(self, obs, meta):
        m = self._extract_features(obs)
        e = self.dip.detect(m)
        c, u = self.ssm.update(m, e)
        a_nom = self.base.get_action(obs, meta, context=(c, u))
        a_safe = self.cbf.filter(a_nom, m)
        return self.iic.smooth(a_safe)
```

**可行性**：高。纯软件层；无需改 base；可在 1 天内完成。

**风险**：wrapper 过度保守 → 成功率不升；过度激进 → 碰撞。

### IP-B1109 共享 LoRA 持续扩展（Shared LoRA Continual Expansion，SLCE）

**一句话**：单 backbone 冻结 + 一个共享 LoRA + anchor replay + 正交/蒸馏 + 扰动课程 + 离线门禁；跨轮持续学习，满足「单模型」合规。

**动机**：33,276 episodes / 32 任务 / 169h 公开数据；WLA-1.0 有 LoRA 微调代码。我们不是做「每任务适配器」，就做一个能「记住扰动恢复」的共享 LoRA。

**算法**：
```
Loss = L_bc(D_r) + λ_a L_bc(A) + λ_o ||Δθᵀ Δθ_prev||_F + λ_d KL(π_old||π_new)
```
- `D_r`：本轮扰动恢复数据
- `A`：anchor replay（每任务 50-100）
- 正交约束：压制与上一轮 LoRA 共线
- 蒸馏：维持 anchor 旧性能

**门禁**：
1. 干净场景成功率 Δ ≤ 0.5pt
2. 扰动恢复率 ≥ 60%
3. 步骤准确率 ≥ 90%
4. p95 延迟 ≤ 1.5× base

**风险**：灾难遗忘 → 回滚。

## 1. 核心形式化规范

### 定义 1（步骤状态）
任务 `T` 有 `K` 步骤，完成向量 `c ∈ {0,1}^K`，回退掩码 `u ∈ {0,1}^K`。

### 定义 2（扰动事件）
`e ∈ E = {MOVE, REMOVE, UNDO, MOVE_ENV, MOVE_BASE, OCCLUDE}`；事件导致状态变更 `c' = c - R(e)`。

### 定义 3（恢复算子）
`\mathcal{R}(e) → Δc`：事件到状态变化的映射，由事件步骤矩阵决定。

### 定理 1（状态恢复正确性）
若 `e` 被正确检测且 `\mathcal{R}` 准确， 则恢复后 `c' = \mathcal{R}(e)`，BT 可重入受影响步骤。

**证明**：事件→步骤矩阵由官方 human_1/human_4 注解建立；恢复算法仅修改 `c[k]`；BT 条件 `Done(k)`、`Regressed(k)` 直接读取 `c_t`。

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 延迟 |
|---|---|---|---|
| DIP 规则检测 | O(K) | O(1) | <1ms |
| SSM 谓词更新 | O(K) | O(K) | <1ms |
| SC-CBF QP | O(H·d) | O(H·d) | 2-5ms |
| BASE 推理 | O(模型) | O(模型) | 50-150ms |
| 总计 (wrapper) | — | — | ~10-25ms |

## 3. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1101 | 扰动误判 | 双阈值 + 两帧确认 | Shadow 模式 |
| R-B1102 | 扰动漏判 | 多证据 + ER-1 复核 | 回退 nominal |
| R-B1103 | 深度噪声 | 低置信不硬约束 | 退化单目 |
| R-B1104 | CBF 过度约束 | allowed-contact 集 | 关闭接触约束 |
| R-B1105 | 遗忘 | anchor + 蒸馏 | 回滚 LoRA |
| R-B1106 | 合规争议 | 通用规则 | 只用通用模式 |
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# DISC 产物：动力学恢复 × 排行榜包装器 × 共享LoRA

> 本轮为 UB-B10（IntentBT-Fusion）后的增量轮。B10 骨架全部保留；本轮新增 3 个核心点（IP-B1107/IP-B1108/IP-B1109），升级 3 个继承点，修剪 5 项。所有「事实」标注来源与检索日期 2026-12-04；未能核实内容标注为「先验/推断」。

## 0. 核心算法设计

### 3.1 动力学状态恢复协议（DSR）

**定义**：
- 状态空间 `S = {s_1, ..., s_K}`，`c_t ∈ {0,1}^K`
- 事件 `e ∈ E = {MOVE, REMOVE, UNDO, MOVE_ENV, MOVE_BASE, OCCLUDE}`
- 恢复算子 `𝒞: E × S → S`，`c_t = c_{t-1} - 𝒞(e)`

**算法步骤**：
```
Algorithm DSR-Recovery(e, k_affected):
    1. if e == UNDO(k): c[k] ← 0; BT.reenter(k)
    2. if e == MOVE(obj): update_target(obj); BT.retry(k)
    3. if e == REMOVE(obj): mark_unreachable(k); BT.secure_partial()
    4. if e == MOVE_ENV: update_coordinate(); BT.replan()
    5. if e == MOVE_BASE: relocalize_base(); BT.replan()
    6. if e == OCCLUDE: wait(500ms); if still occluded: relocalize()
    7. smooth_via_OTG()
    8. log(event, recovery, step_score_impact)
```

**复杂度**：O(K)，Δc < 1ms

**风险** R-B1101：误判/漏判

### 3.2 排行榜无关包装器（LAW）

**结构**：
```
class PolicyWrapper:
    def __init__(self, base_policy, task_spec):
        self.base = base_policy
        self.dip = DIP()
        self.cbf = SCCBF()
        self.ssm = SSM(task_spec)
        self.iic = IIC()
    
    def get_action(self, obs, meta):
        m = self._extract_features(obs)
        e = self.dip.detect(m)
        c, u = self.ssm.update(m, e)
        a_nom = self.base.get_action(obs, meta, context=(c, u))
        a_safe = self.cbf.filter(a_nom, m)
        return self.iic.smooth(a_safe)
```

**接口**：
- `metadata`: `obs_delta_indices`, `image_resize`, `control_space=joint`, `action_chunk_size=8`
- `get_action(obs, meta) → action`：4 元素 msgpack + JPEG(q=95)
- N 端口：8765+，并发/状态隔离

**复杂度**：整体 +10-25ms

### 3.3 共享 LoRA 持续扩展（SLCE）

**损失**：
```
L = L_bc(D_r) + λ_a L_bc(A) + λ_o ||Δθᵀ Δθ_prev||_F + λ_d KL(π_old||π_new)
```

**数据**：`D_r` = 本轮扰动恢复数据，`A` = anchor replay

**门禁**：
1. 干净场景 Δ ≤ 0.5pt
2. 扰动恢复率 ≥ 60%
3. 步骤准确率 ≥ 90%
4. p95 延迟 ≤ 1.5× base

**风险** R-B1105：灾难遗忘 → 回滚

## 1. 继承点升级

| 旧编号 | 点名 | 本轮状态 | 说明 |
|---|---|---|---|
| B10 IP-B1001 | 意图三层栈 I3 | **升级** | 人因三类 → DIP 事件语法层 |
| B10 IP-B1002 | 融合总线 | **扩展** | 新增立体深度、人手轨迹、事件证据 |
| B8 安全投影 | 通用 CBF | **升级** | → SC-CBF with allowed-contact |
| B9 数据飞轮 | 单轮 TIES | **升级** | → SLCE 共享 LoRA |
| B6 立体/融合 | 多模态融合 | **修正** | head_stereo_left/right 立体对 → SGBM 合法 |

## 2. 风险管理

| 编号 | 风险 | 触发 | 缓解 |
|---|---|---|---|
| R-B1101 | 扰动误判 | 人手路过、遮挡、滑移 | 双阈值 + 两帧确认 |
| R-B1102 | 扰动漏判 | 快速移动、透明物 | 多证据 + ER-1 复核 |
| R-B1103 | 深度噪声 | 立体标定/纹理差 | 低置信不硬约束 |
| R-B1104 | CBF 过度约束 | allowed-contact 集不全 | 软约束 + 阻抗 |
| R-B1105 | 遗忘 | LoRA 过大 | anchor + 蒸馏 + 小 rank |
| R-B1106 | 合规争议 | 任务特定规则 | 通用规则 + 元数据驱动 |
| R-B1107 | 并发问题 | N 端口状态串扰 | SessionRouter + per-port 隔离 |
| R-B1108 | sim-real gap | 仿真扰动不真实 | 真机回放验证 |

## 3. 离线验证方案

### e-B1107 DSR 验证
- **数据**：PerturbBench-8 任务
- **假设**：事件召回 ≥85%，误报 ≤10%，恢复后成功率 ≥60%
- **指标**：事件召回/误报、恢复耗时、步骤保持率

### e-B1108 LAW 验证
- **假设**：3 路 224×224 + chunk=8 架构下，p95 延迟 ≤150ms，干净成功率不掉
- **指标**：延迟、抖动、成功率、动作平滑

### e-B1109 SLCE 验证
- **假设**：共享 LoRA + anchor + 蒸馏，旧任务掉 ≤0.5pt，扰动恢复 + ≥5pt
- **指标**：旧/新任务成功率、遗忘、门禁通过
<!-- ARTIFACT:END -->
