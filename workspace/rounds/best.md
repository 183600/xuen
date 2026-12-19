<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-18 LATTICE 完整设计 · 第 1 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**成本控制 / 机械臂 / 自然语言指令** · 检索日期：**2026-12-19**
> 继承关系：本轮继承 I-13→I-17 的问题意识，但按官方接口硬约束修剪：**剪除 I-13 力矩环、I-17 TM-Fusion**；**保留 I-14 云边协同/共享后端、I-15 原语思想/审查门、I-16 安全监控**；新增 **I-18 LATTICE**（Language-Anchored Task Tiling with Instruction Caching and Efficient execution）。

## 0. 结论先行

1. 本轮主张：把“子任务分解”从在线 9B LLM 改为**离线自监督技能切分 + 技能 token 化 VLA**，再叠加事件触发小 VLM、指令缓存、进度/TAD 与 EE 执行层，收敛为 **I-18 LATTICE**。
2. 目标：成功率 **35–37%**（公开自报 31.6% 上 +3–5 pp），进度 **57–60**；VLM 调用 **≤50/回合（-80%）**；动作方向反转 **-50%**；训练成本 **-30%**；IK 成功率 **≥99.5%**。
3. P0：I-18.1 切分/码本、I-18.2 技能 token VLA、I-18.5 EE/IK/平滑/夹爪；P1：I-18.3 事件路由/缓存、I-18.4 进度/TAD、I-18.6 双臂、I-18.7 共享后端/量化、I-18.8 改写/dropout；P2：在线缓存更新、跨任务技能迁移、学习型路由器、测试时检索。
4. 不依赖 sim 训练：TabTabTab 已报告 sim 数据不迁移；sim 只用于 IK/碰撞/平滑等控制层验证。

## 1. 官方接口与硬约束

| 项 | 约束 | 对设计的含义 |
|---|---|---|
| 控制空间 | `control_space` 为 `joint` 或 `ee`，二者互斥 | 主用 `ee`；保留 `joint` 适配器作为回退 |
| 观测 | 4 路相机、双臂关节、EE 位姿、夹爪开度、下半身、language | 无 torque/温度/力；不能做力矩环或材料辨识 |
| 动作 | 左右夹爪、pivot 7 维、双臂关节或 EE 位姿 | EE 动作块 + 夹爪 + pivot；关节模式仅回退 |
| 元数据 | `obs_delta_indices`、`image_resize`、`action_chunk_size`、`token` | 全部配置化；`token` 不落日志 |
| 调用 | `metadata`、`get_action(obs)`、`reset()` | `get_action` 必须及时返回；`reset` 清空缓存/进度/路由器 |
| 数据 | 32 任务、33,276 episodes、169 h、18.28M 帧、约 811 GB、4 相机、30 fps、LeRobot v3.0、Apache 2.0 | 30 fps 下 30 步动作块 = 1 s；180 s = 5,400 tick |
| 评测 | 每任务 10 次、每次 180 s；先成功率、再进度分 | 长任务；完成检测与切换稳定性关键 |
| 榜单 | 官方 leaderboard 显示 Coming Soon | TabTabTab 31.6%/52.1 是自报参考，不是官方榜首 |

### 1.1 提交契约

```python
metadata = {
    "control_space": "ee",
    "obs_delta_indices": [-1, 0],
    "image_resize": [224, 224],
    "action_chunk_size": 30,
    "token": TOKEN,
}
```

- `get_action(obs)` 每个控制 tick 调用一次；实现内部维护动作块缓存，返回当前 tick 的动作。
- `reset()` 必须清空：动作块缓存、技能状态、进度、事件路由器计数、指令缓存句柄、失败计数器。
- `control_space="ee"` 时输出左右 EE 位姿；`control_space="joint"` 时输出双臂关节；夹爪与 pivot 始终单独给出。
- 观测中的 language 作为全局指令；技能 token 是内部条件，不改变官方 schema。
- 动作维度、顺序、单位必须按 README/示例逐项契约测试；不要假设未公开字段。

### 1.2 约束推导

- 无 torque/温度/力 → I-13 力矩环、I-16 TMS/BCE、I-17 TM-Fusion 均不可实施；只保留位置/速度/开度可观测的安全监控。
- 30 fps、180 s → 单回合 5,400 tick；若每 16 tick 调一次策略，约 338 次；动作块服务步数直接决定推理成本。
- 4 相机 → 推理成本高；延迟超预算时优先减相机/降分辨率，而不是减动作块长度。
- 10 runs/task → 320 episodes；成功率标准误约 2.6 pp，95% CI 约 ±5.1 pp；+3–5 pp 的主张必须配对/报告 CI。

## 2. 系统总览

```
┌────────────────────────────── 离线 ──────────────────────────────┐
│ 33k demos ─► 运动学特征 ─► PELT/DP 变点 ─► 技能聚类 ─► 技能码本 │
│                                                   │              │
│                                                   ▼              │
│                                   技能标签 + 语言 + 进度标签      │
│                                                   │              │
│                                                   ▼              │
│                     UnifoLM-WLA-1.0 6B + LoRA + skill/progress 头│
└──────────────────────────────────────────────────────────────────┘
┌────────────────────────────── 在线 ──────────────────────────────┐
│ obs ─► VLA ─► (动作块, 技能 token, 进度)                         │
│          │              │                                        │
│          ▼              ▼                                        │
│    动作块缓存     事件路由器 ─► 4B VLM ─► 指令缓存               │
│          │              │                                        │
│          ▼              ▼                                        │
│   EE/IK/平滑/夹爪/双臂 ─► G1                                     │
└──────────────────────────────────────────────────────────────────┘
┌──────────────────────────── 共享服务 ────────────────────────────┐
│ 动态 batching │ 每机器人状态隔离 │ W8A8/W4A16 │ token 鉴权       │
└──────────────────────────────────────────────────────────────────┘
```

## 3. 数据与技能发现

### 3.1 特征

对每个 episode，在 30 Hz 上计算：

```
v_t   = ||p_{t+1} - p_t|| * 30
ω_t   = angle(R_{t+1} R_t^T) * 30
g_t   = 夹爪开度（m）
qdot_t, qddot_t = 关节速度/加速度（由关节位置差分）
f_t   = 光流幅度均值（可选，用于视觉变化）
x_t   = [v_t, ω_t, |Δg_t|*30, ||qdot_t||, ||qddot_t||, f_t]
```

- 左右臂分别计算，再拼接；双臂任务额外加入相对 EE 变换 `T_rel`。
- 逐 episode 标准化：`z_t = (x_t - median(x)) / (IQR(x) + ε)`。
- 3 帧中值滤波去噪；缺失帧线性插值；异常值截断到 ±5σ。

### 3.2 变点检测

动态规划目标：

```
C(s,e) = Σ_{t=s}^{e-1} ||z_t - μ_{s:e}||²
min_{0=t0<...<tK=T} Σ_k C(t_{k-1}, t_k) + β·K
```

- 用 PELT 做平均 O(T) 的近似；β 用 BIC/肘部法校准；每 episode 最多 K=12 段。
- 边界细化：在 ±5 帧内吸附到 `v_t + ω_t` 的局部极小。
- 短段合并：<9 帧（0.3 s）合并到相邻段。
- 静止段过滤：`v_t < 0.01` 且 `|Δg_t| < 0.001` 且无视觉变化 → 丢弃。
- 输出：`[(s, e, skill_id)]`，并保留置信度/代价供质量门槛使用。

### 3.3 技能聚类与码本

段特征：

```
φ_i = [duration, mean v, max v, mean ω, max ω, Δg, g_start, g_end,
       Δp_EE, ΔR_EE, mean qddot, visual_change, bimanual_flag]
```

- 标准化 → PCA 16 维 → k-means（k=12..24，silhouette 选 k，10 次重启）。
- 技能码本：

```
C = { (μ_k, Σ_k, d_k, g_k, π_k) }_{k=1..K}
```

  - `μ_k, Σ_k`：段特征均值/协方差；
  - `d_k`：时长先验（均值/标准差）；
  - `g_k`：夹爪先验（开/闭/保持）；
  - `π_k`：频率。
- 技能 token = k；额外保留 `[GLOBAL]` = K+1，用于低置信/无技能回退。
- 码本跨任务共享；每个任务只保留其技能子集与转移先验。

### 3.4 LLM 离线命名

Prompt 模板：

```
You are labeling a robot skill cluster.
Global instruction: {language}
Cluster stats: duration={d}, gripper={g}, EE delta={Δp, ΔR}, frequency={π}
Representative frames: {3 frames}
Return JSON:
{"name": "...", "verb": "...", "object": "...",
 "precondition": "...", "postcondition": "...", "constraints": "..."}
```

- 每簇取 3 帧 + 统计量；用本地 7B 或 API，一次性成本 <$50。
- 人工抽检 top 100；名称用于可解释性与文本 embedding 初始化，不作为推理必需输入。
- 若命名与人工判断冲突 >20%，回退到 `skill_<k>` 编号，不阻塞训练。

### 3.5 质量门槛

| 指标 | 门槛 | 不达标处理 |
|---|---|---|
| Boundary F1（±1 s） | ≥0.65 | 调 β/特征；仍不达标则退 task-level 段 |
| Cluster purity（vs 任务标签） | ≥0.6 | 减 k/换特征；仍不达标则退 `[GLOBAL]` |
| NMI | ≥0.5 | 同上 |
| Skill token accuracy（留出） | ≥85% | 检查标签泄漏/类别不平衡 |
| 人工抽检 | 50 段中 ≥80% 合理 | 合并/拆分后重跑 |

## 4. 技能 token 化 VLA

### 4.1 模型与输入输出

- 基座：UnifoLM-WLA-1.0-Base（6B，开放权重）。
- LoRA：rank 64、alpha 128，作用于 action expert + cross-attention；视觉编码器冻结；新头全量训练。
- 输入：
  - 4 相机，resize 224×224（或 256），按 `obs_delta_indices` 取 2 帧/相机；
  - 本体：14 维双臂关节、2×7 EE 位姿、2 维夹爪开度、下半身状态；
  - 语言：全局指令 embedding；
  - 技能 token：学习到的 embedding `e_s`，加到前缀；`[GLOBAL]` 为回退。
- 输出：
  - 动作块 `A_{t:t+30}`：左右夹爪、pivot、左右 EE 位姿（joint 适配器时为关节）；
  - 技能 logits `ℓ_t ∈ R^{K+1}`；
  - 进度 `p_t ∈ [0,1]`。

### 4.2 训练目标

```
L = L_flow(A, A*) + λ_s·CE(ℓ, s*) + λ_p·Huber(p, p*) + λ_m·||A_{i+1} - A_i||²
```

- `L_flow`：沿用 WLA 的 flow-matching 动作损失；推理 4 步 denoising。
- `s*`：I-18.1 技能标签；`p*`：段内归一化进度（到段尾距离/段长）。
- 起始权重：`λ_s=0.5, λ_p=0.1, λ_m=0.01`；在留出集上调。
- 平滑项作用于动作块相邻步；可选在 FK/IK 后加关节速度/加速度惩罚。

### 4.3 采样与增强

- 技能平衡采样：权重 `∝ 1/sqrt(freq_k)`，上限 5×，防止大技能主导。
- 技能 dropout：15% 把技能 token 替换为 `[GLOBAL]`；5% 随机丢相机。
- 指令改写：每条指令离线生成 5 条同义改写；训练 50% 用改写；语义相似度过滤。
- 图像增强：颜色抖动、随机裁剪、轻微模糊；不做左右翻转（会破坏左右臂语义）。
- 动作噪声：EE delta 加小高斯；夹爪状态不加噪声。

### 4.4 训练配方

| 项 | 设置 |
|---|---|
| 初始化 | WLA-1.0-Base |
| 微调 | LoRA rank 64, alpha 128；视觉冻结 |
| Batch | 256 |
| Steps | 128k |
| 硬件 | 8×H100/H20 |
| 估算 | 2–3k GPU-hours；$3–5k spot（设计估算，非官方） |
| 开发 | 单张 24 GB GPU，LoRA + gradient checkpointing |
| 验证 | 留出 10% episodes；技能准确率、动作 MSE、进度 MAE |
| 导出 | TorchScript/TensorRT；W8A8 |

### 4.5 推理与动作块缓存

```python
class ChunkCache:
    def __init__(self, model, chunk=30, serve=20):
        self.model = model
        self.chunk = chunk
        self.serve = serve
        self.buf = []
        self.next_chunk = None

    def get_action(self, obs):
        if not self.buf:
            chunk = self.model.predict(obs, horizon=self.chunk)
            self.buf = list(chunk[:self.serve])
            self.prefetch(obs)
        return self.buf.pop(0)

    def prefetch(self, obs):
        self.next_chunk = async_predict(self.model, obs, self.chunk)

    def on_event(self):
        self.buf = []
        self.next_chunk = None
```

- 计算 30 步、服务 20 步；缓存耗尽或事件触发时重算。
- 异步预取下一块；双缓冲；事件发生时丢弃过期块。
- 目标延迟 0.3–0.6 s/块（L40S/H20 + W8A8）；超预算时减相机/降分辨率/跳过 VLM。
- `get_action` 不阻塞：缓存空且预测未就绪时，零阶保持上一动作并标记事件。

## 5. 在线编排

### 5.1 事件触发路由器

特征：

```
H        = -Σ_k p_k log p_k          # 技能熵
slope_p  = (p_t - p_{t-N}) / N        # 进度斜率
D        = ||a_t - a_{t-1}||_2        # 动作不一致
V        = 视觉异常分（帧差/光流）    # 场景突变
G        = 夹爪开度异常变化           # 滑落/抓空
```

规则层（零成本）：

```python
def should_verify(state):
    if state.H > 1.2:
        return True
    if state.slope_p < 0.01 and state.stall_ticks > 45:
        return True
    if state.D > TAU_D:
        return True
    if state.V > TAU_V:
        return True
    if state.gripper_slip:
        return True
    if state.tick - state.last_verify > 150:
        return True
    return False
```

- 可选 0.5B 分类器降低误触发；验证器用 4B VLM（Qwen3.5-4B 或同级）。
- 验证 prompt：全局指令 + 2–4 张当前图像 + 候选技能序列 + 进度；输出：

```json
{"next_skill": 7, "subtask_prompt": "...", "confidence": 0.82, "correction": null}
```

- 调用预算：≤50/回合，硬上限；超预算只保留心跳验证。
- 验证后：更新指令缓存、重置进度、必要时切换技能。

### 5.2 指令缓存

Key：

```
h = normalize([text_emb(l), skill_emb(s), scene_hash])
```

- `scene_hash`：当前相机 DINO/CLIP embedding 量化到 64 bit，或物体检测计数。
- Value：`{skill_seq, subtask_prompt, confidence, ttl, scene_hash, last_used}`。
- 检索：FAISS 内积；cosine ≥0.9 命中，0.8–0.9 作为先验，<0.8 不命中。
- 失效：TTL 10 min；场景哈希变化超阈值；`reset()`；置信度低。
- 容量：10k，LRU；每回合写入上限 20 条。
- 离线预热：训练指令 + 改写 + 规范技能序列，按任务聚类。
- 在线更新：仅 VLM 验证通过后写入；写前做去重。

### 5.3 进度/TAD 完成检测

- progress head 用段内归一化进度训练。
- 完成条件：

```python
if p_t > 0.9 and p_{t-1} > 0.9 and terminal_condition(s_t):
    advance_skill()
```

- `terminal_condition`：夹爪状态符合技能先验（抓取后闭合、释放后打开），EE 接近码本终端位姿。
- 可选 TAD 头：边界概率 >0.8 作为完成候选。
- 滞回：新技能概率 >0.6 连续 3 tick 才切换；最小驻留 0.3 s；切换时 5 tick 动作混合。
- 停滞：`slope_p < 0.01` 持续 1.5 s → 重抓/重规划；连续 3 次失败 → VLM。
- 反转抑制：0.5 s 内禁止切回上一技能；动作低通；chunk 边界三次样条混合。

### 5.4 失败恢复

| 失败 | 检测 | 动作 |
|---|---|---|
| 抓空 | 夹爪闭合后开度接近 0 / 物体不在 | 重抓，调整 EE 位姿 |
| 滑落 | 抬升阶段开度增大 >5 mm | 增量闭合，降低加速度 |
| IK 不可行 | QP infeasible / 关节限位 | 保持上一可行目标，降速，重规划 |
| 碰撞风险 | 距离 < d_min | 安全停，后退，重规划 |
| 进度停滞 | slope_p <0.01 持续 1.5 s | 重试当前技能；3 次失败 → VLM |
| 指令歧义 | 技能熵高 | VLM 验证；写缓存 |

## 6. 机械臂执行层

### 6.1 EE 动作表示与 SE(3) 插值

- 动作：每臂 `T_t = [R_t | p_t]`，加夹爪开度 `g_t` 与 pivot。
- 插值：

```
T(α) = exp(α·log(T_t^{-1} T_{t+1})) · T_t,  α ∈ [0,1]
```

- 限幅：平移 ≤2 cm/tick，旋转 ≤2°/tick（可配置）。
- 100–200 Hz 转关节目标；再插值到 1000 Hz 给底层。

### 6.2 7-DOF 冗余 IK

DLS：

```
Δq = J^T (J J^T + λ² I)^{-1} Δx
```

QP：

```
min ||J Δq - Δx||² + α||Δq||² + β||q + Δq - q_nom||²
s.t. q_min ≤ q + Δq ≤ q_max
     |Δq| ≤ Δq_max
     collision_distance(q + Δq) ≥ d_min
```

- `q_nom`：肘部朝下、腕部中立的标称姿态。
- 约束：关节限位、速度、加速度、自碰撞、桌面平面、工作空间盒。
- 求解：Pinocchio + OSQP，warm start；100–200 Hz。
- 回退：保持上一可行关节目标 → 降速 → 重规划 → joint 适配器。

### 6.3 平滑与限幅

- EE 位姿 EMA：`x_s = αx + (1-α)x_s`，α=0.25。
- 关节轨迹 Savitzky-Golay（窗 5–9，2 阶）。
- 速度/加速度/jerk 限幅（来自 URDF 与安全策略）。
- 动作块边界 5 步三次混合。
- 反转保护：0.3 s 内 EE 速度符号翻转两次 → 保持 2 tick + 低通。

### 6.4 夹爪整形

Dex1-1：90 mm 行程、5–120 N、0.1 mm 分辨率、1000 Hz、0.24 s 全行程。

| 阶段 | 指令 | 条件 |
|---|---|---|
| 接近 | 开 80–90 mm；EE 慢速 | 接近物体 |
| 抓取 | 闭合到估计宽度 -2 mm | 接触代理/预期宽度 |
| 抬升 | 保持开度；监控 | 开度变化 <5 mm |
| 释放 | 开 80 mm；后退 | 放置完成 |

- 无 force 观测 → 位置式柔顺：
  - 易碎：闭合速度 20–50 mm/s，最大闭合到宽度 -2 mm；
  - 刚性：100–200 mm/s，闭合到宽度 -3 mm；
  - 滑动代理：抬升阶段开度增大 >5 mm → 增量闭合 3 mm（等效至 120 N），降加速度。
- 物体宽度：视觉分割估计；失败则用码本先验；再失败用 60 mm 默认值。
- 可变形物体（FoldTowel、PackDoll）：低速、宽握、延长稳定时间。

### 6.5 双臂相对位姿约束

```
min ||J_l Δq_l - Δx_l||² + ||J_r Δq_r - Δx_r||²
    + γ||log(T_rel(q_l,q_r)^{-1} T_rel^des)||² + ρ||s||²
s.t. 关节/碰撞/速度约束 + slack s
```

- `T_rel = T_l^{-1} T_r`；`T_rel^des` 来自演示统计/码本。
- 优先级：碰撞/限位 > 相对位姿 > 跟踪。
- 仅对 `bimanual_hold` 技能启用；需要相对运动的技能关闭。
- slack 超阈值 → 记录并放宽；仍不可行 → 关闭相对约束。

### 6.6 安全监控

- 关节位置/速度/加速度限幅。
- 桌面平面、工作空间盒、自碰撞距离。
- 策略延迟看门狗：>1 s → 保持上一安全动作。
- 动作可行性：IK 残差、关节目标跳变、夹爪指令范围。
- 连续违规 → 安全停并上报。
- 不声称 torque/force 保护；用位置/速度跟踪误差与夹爪开度作代理。

## 7. 成本模型

### 7.1 在线调用

TabTabTab（公开自报）：

- 高层：180 s / 0.5 s = **360 次/回合**，9B。
- 低层：5,400 tick / 16 服务步 = **约 338 次/回合**，约 1 s/次。

LATTICE 目标：

- 高层：**≤50 次/回合**，4B，事件触发 + 指令缓存。
- 低层：5,400 / 20 = **270 次/回合**，6B、4 步 denoising、W8A8，目标 0.3–0.6 s/块。
- 2–4× batching + 1.5–2× 量化 → 单 GPU 有效吞吐 3–8× 基线。

| 项 | TabTabTab | LATTICE | 变化 |
|---|---|---|---|
| 高层调用/回合 | ~360，9B | ≤50，4B | 调用 -86%，单次约 -55% |
| 低层调用/回合 | ~338，~1 s | ~270，0.3–0.6 s | 调用 -20%，延迟 -40–70% |
| 训练 | ~4,064 GPU-h，~$6.7k | ~2–3k GPU-h，~$3–5k | -25–50% |
| 额外标注 | 人工 subtask | 自监督 + 离线 LLM 命名 | 近零 |
| 硬件/8 机器人 | 24×H20 | 目标 2–4×L40S/H20 | -80% |

> 基线数字来自 TabTabTab 自报；LATTICE 数字是设计目标/估算，需正式评测验证。

### 7.2 训练成本

- 切分：CPU，18.28M 帧特征 + PELT，约 50 CPU-hours，可并行。
- LLM 命名：一次性 <$50 或本地 7B。
- VLA LoRA：2–3k GPU-hours，$3–5k spot（估算）。
- 无 sim 训练、无额外遥操。
- 消融复用同一套特征/标签；路由器/进度头用小模型代理。

### 7.3 共享后端

- 单服务、N worker；跨机器人动态 batching；每机器人独立状态（缓存/进度/路由器计数）。
- Token 鉴权；优先队列：事件验证 > 动作块预测。
- 目标：1×L40S/H20 服务 2–4 台；8 台 → 2–4 张 GPU。
- 过载降级：4→2 相机、224→192、跳过 VLM、服务缓存块、切 joint 适配器。

### 7.4 量化与缓存

- VLA：W8A8；动作敏感层保留 FP16。
- VLM：W4A16。
- ActTune 式动作感知校准；离线校验动作 MSE 与成功率。
- 动作块缓存：30/20，预取，事件失效。
- 指令缓存：重复指令命中率目标 ≥60%；场景变化失效。

## 8. 实验设计与消融

### 8.1 离线指标

| 指标 | 目标 | 说明 |
|---|---|---|
| Boundary F1（±1 s） | ≥0.65 | 参考 KiRoSe 0.63 |
| Cluster purity | ≥0.6 | vs 任务标签 |
| Skill token accuracy | ≥85% | 留出 episodes |
| Progress MAE | ≤0.1 | 段内归一化 |
| Action MSE | ≤基线 | EE/关节 |
| IK 成功率 | ≥99.5% | 随机 EE 目标 |
| 关节限位违规 | 0 | 安全 |
| Jerk 降低 | ≥30% | vs 原始块 |
| 方向反转 | -50% | vs 基线 |

### 8.2 在线/官方评测

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Mock | 接口契约测试 | 100% schema/维度/控制空间 |
| Replay | 留出 episode 动作回放 | 动作 MSE ≤基线；技能准确率 ≥85% |
| Sim | IK/碰撞/平滑 | IK ≥99.5%；0 碰撞；jerk -30% |
| Internal | 32 任务小规模 | 相对基线 +2 pp |
| Official | 32×10 runs | 成功率 35–37%；进度 57–60；报告 CI |
| Cost | 调用/延迟/GPU | VLM ≤50/回合；低层 ≤0.6 s/块；2–4 台/GPU |

### 8.3 消融

| 变体 | 目的 |
|---|---|
| Flat VLA（无技能 token） | 验证分解收益 |
| + skill token | 验证 I-18.1/2 |
| + event router | 验证 I-18.3 |
| + instruction cache | 验证缓存收益 |
| + progress/TAD | 验证 I-18.4 |
| + EE/IK/smoothing | 验证 I-18.5 |
| + bimanual | 验证 I-18.6 |
| + quantization | 验证成本/精度 |
| Full LATTICE | 主张 |

### 8.4 统计功效

- 32 任务 × 10 次 = 320 episodes；31.6% 的标准误约 2.6 pp，95% CI 约 ±5.1 pp。
- TabTabTab 功效分析提示：100 episodes 才能可信区分约 12 分差距；+3–5 pp 必须用**配对任务/配对种子**，并报告 CI。
- 报告：每任务成功率、进度、失败模式；bootstrap 95% CI；配对 bootstrap 差值。
- 若 CI 跨 0，主张改为“成本显著下降 + 成功率非劣”。

### 8.5 风险开关测试

| 开关 | 触发 | 动作 |
|---|---|---|
| Skill fallback | 技能熵 >1.2 / token 置信 <0.5 | 用 `[GLOBAL]`，flat 路径 |
| Router heartbeat | 150 tick 未验证 | 强制一次 VLM |
| Cache invalid | 场景哈希变化/TTL | 清缓存，重新验证 |
| IK fallback | QP infeasible | 保持/降速/重规划 |
| Bimanual relax | slack > 阈值 | 关闭相对约束 |
| Latency degrade | >1 s/块 | 减相机/降分辨率/跳过 VLM |
| Safety stop | 碰撞/限位/看门狗 | 安全停，上报 |

## 9. 风险与回退

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| 切分/聚类不对齐 | 中 | 高 | 边界 F1/纯度门槛；`[GLOBAL]` 回退；人工抽检 |
| 技能 token 分布偏移 | 中 | 中 | dropout、改写增强、VLM 复核 |
| 事件路由漏检 | 中 | 中 | 心跳、保守阈值、预算未用完优先复核 |
| 指令缓存过期 | 中 | 中 | TTL、场景哈希、置信门槛 |
| IK 不可行 | 中 | 高 | QP + slack、保持/降速、joint 适配器 |
| 双臂约束冲突 | 中 | 中 | 软约束、优先级、按技能开关 |
| 夹爪滑落 | 中 | 中 | 开度代理、增量闭合、降加速度 |
| 官方接口不匹配 | 低 | 高 | mock server、契约测试、双控制空间 |
| 评测噪声 | 高 | 中 | 配对、CI、非劣主张 |
| 量化损伤 | 低 | 中 | 动作敏感层 FP16、离线校验 |
| 算力不足 | 中 | 中 | P0 优先、量化、共享后端 |

**最大风险**：切分/聚类与真实技能不对齐，技能 token 成为噪声，VLA 学到错误的切换先验。**对策**：把 I-18.1 作为 go/no-go 门槛（边界 F1 ≥0.65、纯度 ≥0.6）；不达标退回 flat VLA + 事件路由，不强行上技能 token。

## 10. 实施路线

| 周 | 交付 | 通过线 |
|---|---|---|
| 1 | 特征/PELT/聚类/码本；离线指标 | F1 ≥0.65；purity ≥0.6 |
| 2 | 技能 token VLA LoRA；mock server；接口契约 | 技能准确率 ≥85%；schema 100% |
| 3 | 事件路由/缓存/进度；EE/IK/平滑/夹爪 | IK ≥99.5%；jerk -30% |
| 4 | 双臂约束；量化；共享后端；内部评测 | +2 pp；2–4 台/GPU |
| 5 | 消融；官方 dry run；失败分析 | 全消融完成 |
| 6 | 正式评测；CI；报告 | 35–37%；成本 -50% |

## 11. 来源与检索日期

- Unitree UniBot 官网：https://unibot.unitree.com/ （检索 2026-12-19）
- 挑战赛页：https://unibot.unitree.com/challenges.html （检索 2026-12-19）
- 排行榜：https://unibot.unitree.com/leaderboard.html （检索 2026-12-19；显示 Coming Soon）
- 提交仓库：https://github.com/unitreerobotics/unibot_submission （检索 2026-12-19）
- 数据集 collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （检索 2026-12-19）
- UnifoLM-WLA：https://github.com/unitreerobotics/unifolm-wla （检索 2026-12-19）
- TabTabTab 博客：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18；自报 31.6%/52.1）
- Stage-Aware Coordination：https://arxiv.org/html/2611.37013 （检索 2026-12-19）
- Hi-VLA orchestration：https://arxiv.org/html/2606.10267 （检索 2026-12-19）
- KiRoSe：https://arxiv.org/html/2610.31801v1 （检索 2026-12-19）
- ActTune：https://arxiv.org/html/2610.08444v1 （检索 2026-12-19）
- 规则原文（飞书，JS 渲染/EdgeOne 拦截，正文未抽取）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （检索 2026-12-19）
- Dex1-1 规格：Unitree Dex1-1 产品/文档（检索 2026-12-19；本页未给出可引用 URL，正文引用其 90 mm/5–120 N/0.1 mm/1000 Hz/0.24 s 参数）

> 说明：官方 leaderboard 尚未发布；“31.6%/52.1”是 TabTabTab 自报，不是官方榜首。本文所有 LATTICE 成本/成功率数字均为设计目标或估算，需在正式评测中验证。

## 12. 一句话押注

**最值得押注的是 I-18.1+I-18.2 的“自监督技能切分 + 技能 token 化 VLA”：它把 TabTabTab 已证明有效的子任务提示，从在线 9B LLM 每回合约 340 次调用，变成离线一次切分、在线零额外语言模型调用的技能 token，并同时给机械臂提供可平滑、可约束、可缓存的执行单元——这是成本控制、机械臂、自然语言指令三条灵感词真正交汇的地方。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛 · I-18 LATTICE · 第 1 轮（2026-12-19）

> 灵感词：**成本控制 / 机械臂 / 自然语言指令** · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 检索日期：**2026-12-19**
> 轮次说明：本轮是新的灵感循环第 1 轮。**不推倒重来**：继承 I-13→I-17 的问题意识，但按官方接口硬约束做修剪；收敛为 **I-18 LATTICE**（Language-Anchored Task Tiling with Instruction Caching and Efficient execution）。

## 0. 本轮结论

1. 公开最强自报 **TabTabTab 31.6% / 52.1** 已经证明：当前最有效的杠杆不是更大的端到端模型，而是**把长任务拆成子任务**——whole-task prompt 成功率 0/100，subtask prompt 31/100。
2. 但 TabTabTab 的 9B orchestrator 每 0.5 s 调一次，180 s 回合约 **340–360 次**高层调用；这既是成本/延迟的最大头，也是动作方向反转 61–69% 的来源之一。
3. 本轮主张：用 33k 真机演示**自监督切分**出可复用技能，训练**技能 token 化 VLA**；在线只在事件触发时调用小 VLM，并用指令缓存、进度/TAD、EE 执行层把“语言分解”变成低成本、可平滑的执行结构。目标：相对 31.6% **+3–5 pp**，VLM 调用 **-80%**，方向反转 **-50%**，训练成本 **-30%**。

## 1. 赛事与数据核实（检索日期 2026-12-19）

| 项 | 核实结果 | 来源 |
|---|---|---|
| 赛事 | Unitree UniBot World Challenge；G1 人形；32 项桌面操作；五类泛化；单模型通才；远程 API | 官网 / challenges 页 |
| 数据规模 | 32 任务、33,276 episodes、169 小时、18.28M 帧、约 811 GB | HuggingFace collection |
| 数据格式 | 4 相机、30 fps、LeRobot v3.0、Apache 2.0 | 同上 |
| 提交接口 | `metadata`、`get_action(obs)`、`reset()`；`control_space` 为 `joint` 或 `ee`（互斥）；`obs_delta_indices`、`image_resize`、`action_chunk_size`、`token` | GitHub README |
| 观测 | 4 路相机、双臂关节、EE 位姿、夹爪开度、下半身、language | 同上 |
| 动作 | 左右夹爪、pivot 7 维、双臂关节或 EE 位姿 | 同上 |
| 评测 | 每任务 10 次、每次 180 s；先按成功率、再按进度分排名 | 官网 / TabTabTab |
| 榜单 | 官方 leaderboard 显示 Coming Soon，未发布 | leaderboard 页 |
| 公开最强自报 | TabTabTab 31.6% 成功率、52.1 进度分、19/32 任务至少成功一次 | TabTabTab 博客（2026-12-18） |
| 规则原文 | 飞书文档为 JS 渲染/EdgeOne 拦截，正文未能抽取；只能引用链接并以官网/README 为准 | 飞书链接 |

> 对“榜首 <30%”前提的核对：官方榜单尚未发布，无法核实官方快照；TabTabTab 自报 31.6%，与前提接近但略高。本文把它当作**公开最强参考基线**，不当作官方榜首。

32 项任务（用于切分/分层抽样）：
HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine。

## 2. 灵感词 → 设计约束

| 灵感词 | 赛事/公开证据 | 设计响应 |
|---|---|---|
| 成本控制 | TabTabTab 用 24 张 H20 支撑 8 台机器人；9B orchestrator 每 0.5 s 调用；训练约 128k steps、8×H100、约 508 h、约 $6,700；评测 10 runs/task 噪声大 | 离线自监督切分替代在线分解；技能 token 替代每步语言提示；事件触发 + 指令缓存；动作块缓存；W8A8/W4A16；共享后端 + batching；LoRA 单卡可开发 |
| 机械臂 | G1 双臂 7-DOF；Dex1-1 夹爪 90 mm 行程、5–120 N、0.1 mm 分辨率、1000 Hz、0.24 s 全行程；官方无 torque/温度观测 | EE 空间动作 + 7-DOF 冗余 IK；关节限位/速度/加速度/避碰；平滑与 jerk 限幅；夹爪分阶段整形；双臂相对位姿软约束；安全监控 |
| 自然语言指令 | 五类泛化；whole-task prompt 失败、subtask prompt 有效；方向反转 61–69%；sim 数据不迁移 | 全局指令 + 技能 token 双通道；技能 dropout 保 fallback；指令改写增强；小 VLM 仅事件触发；指令缓存；进度/TAD 完成检测 |

## 3. 继承、修剪与新增

| 前一轮模块 | 处理 | 理由 |
|---|---|---|
| I-13 两时标力矩环 | **剪除** | 官方 observation/action 不暴露 torque/force，也没有 torque 指令；位置控制下无法闭环 |
| I-14 云边协同 / LLM 规划 / 在线学习 | **保留并改造** | 改为“事件触发小 VLM + 指令缓存 + 共享推理后端”，不再每 0.5 s 调 9B |
| I-15 灵巧原语 / 零样本属性 / ESRG 审查门 | **保留并改造** | 原语不再手工定义，改为数据驱动技能码本；ESRG 变为安全/一致性审查 |
| I-16 BCE/TMS/NDI | **部分保留** | 保留关节限位、碰撞、看门狗、动作可行性检查；删除热/力矩/材料相关 |
| I-17 TM-Fusion | **剪除** | 无温度/力矩观测，材料逆向辨识不可实施；保留其“先验证后执行”的思想 |
| 新增 I-18 LATTICE | **新增** | 自监督技能切分、技能 token VLA、事件路由、指令缓存、EE/IK/平滑、成本模型 |

## 4. 关键洞察（为什么现在）

1. **子任务是唯一被公开验证的大杠杆**：TabTabTab 的 32 任务消融里，whole-task prompt 进度 0.19、成功率 0/100；subtask prompt 进度 0.76、成功率 31/100。说明“分解”比“更大模型”更关键。
2. **在线分解太贵**：9B orchestrator 每 16 tick（约 0.5 s）调用，180 s 约 340–360 次；如果每次都能用离线技能先验替代，成本可降一个数量级。
3. **动作反转是执行层问题**：真实机器人方向反转率 61–69%，遥操数据 <1%；这说明 chunk 边界/模式切换/缺少平滑是主因，单靠语言模型无法解决。
4. **仿真不迁移**：TabTabTab 明确 sim 数据未迁移到真机；因此本方案不依赖 sim 训练，只用 sim 做 IK/碰撞/控制层验证。
5. **技术使能已就位**：UnifoLM-WLA-1.0 开放 6B 权重、30 步 action horizon、4 步 denoising、单张 24 GB GPU 可 LoRA；KiRoSe 证明运动学切分可零样本跨具身；ActTune 证明动作感知量化可显著加速。
6. **空白**：公开方案要么手工写 subtask prompt（TabTabTab），要么只做分割不接 VLA（KiRoSe），要么做分层但不做技能码本/缓存（Hi-VLA 研究）。**自监督技能码本 + 技能 token VLA + 事件触发语言验证 + 成本约束** 的组合尚未被系统验证。

## 5. 创新点清单

### I-18.1 自监督技能切分与共享技能码本（P0）

- **动机**：33k 真机演示已包含丰富的“可复用动作段”，但当前方案用人工 subtask prompt 或固定频率调用 LLM，既贵又粗。
- **与现有方案差异**：TabTabTab 手工定义 subtask；KiRoSe 只做运动学分割与边界检测；本方案把分割结果聚类成**跨任务共享技能码本**，直接作为 VLA 的离散条件。
- **技术可行性**：30 Hz 的 EE 速度/角速度、夹爪开合、关节加速度、视觉变化足以做变点检测；PELT/DP 在 CPU 上可处理 18.28M 帧；k-means 在 33k 段级别上秒级完成；KiRoSe 边界 F1 0.63 是可达到的参考。
- **所需资源**：811 GB 数据、CPU、无额外标注；1–2 人日做首版；LLM 仅离线命名。
- **落地步骤**：① 逐 episode 提特征并标准化；② PELT/DP 变点检测；③ 边界对齐与短段合并；④ 段特征聚类（k=12–24，silhouette 选 k）；⑤ LLM 离线命名 + 人工抽检；⑥ 输出技能码本与每帧技能标签。
- **风险**：分割边界错、聚类把不同任务混在一起。对策：边界 F1/纯度门槛；低置信段回退 `[GLOBAL]`；按任务分层抽样检查；保留“合并/拆分”开关。

### I-18.2 技能 token 化 VLA（P0）

- **动机**：把“子任务提示”从在线语言模型输出，变成模型内部的离散技能 token；既保留分解收益，又去掉每步 LLM 调用。
- **与现有方案差异**：TabTabTab 的 subtask prompt 是文本，必须由 9B orchestrator 在线生成；本方案把技能 token 作为 VLA 的条件输入，并让 VLA 同时预测下一技能 token 与动作块。
- **技术可行性**：UnifoLM-WLA-1.0 6B 开放权重、30 步 action horizon、4 步 denoising；LoRA 可在单张 24 GB GPU 开发；技能 token 只是新增 embedding 与分类头，不改主干。
- **所需资源**：8×H100/H20 约 2–3k GPU-hours（估算）；LoRA 开发单卡 24 GB；数据用现成 33k episodes。
- **落地步骤**：① 在 WLA-1.0-Base 上加技能 embedding 与 skill/progress 头；② 用 I-18.1 标签训练；③ 技能平衡采样 + 15% `[GLOBAL]` dropout；④ 指令改写增强；⑤ 离线验证技能准确率/动作 MSE；⑥ 导出推理服务。
- **风险**：技能 token 在未见指令上分布偏移；技能预测错误会放大。对策：skill dropout、改写增强、低置信回退 `[GLOBAL]`、事件触发 VLM 复核。

### I-18.3 事件触发路由器 + 指令缓存（P0/P1）

- **动机**：TabTabTab 每 0.5 s 调 9B，绝大多数调用发生在“一切正常”时；真正需要语言推理的只是完成、停滞、异常、指令歧义等少数时刻。
- **与现有方案差异**：Stage-Aware Coordination 用事件触发 VLM 验证，VLM 调用减少 76.5%；本方案把事件触发与**指令缓存**结合，重复指令直接命中缓存，进一步降本。
- **技术可行性**：技能熵、进度斜率、动作不一致、视觉异常、夹爪异常都可由现有观测计算；4B VLM 足够做验证；FAISS 缓存成熟。
- **所需资源**：1 张 L40S/H20 跑 4B VLM（可与 VLA 共享）；CPU 缓存；无额外训练数据。
- **落地步骤**：① 规则层触发器（零成本）；② 可选 0.5B 分类器；③ 4B VLM 验证器；④ 指令缓存 key/value 设计与离线预热；⑤ 调用预算硬上限（≤50/回合）；⑥ 线上记录命中率与纠正率。
- **风险**：路由器漏掉必要调用；缓存过期。对策：心跳验证（每 150 tick 至少一次）；TTL + 场景哈希失效；保守阈值；缓存只用于“高置信重复指令”。

### I-18.4 进度/TAD 完成检测与滞回切换（P1）

- **动机**：TabTabTab 的完成检测从早期 17% 提升到 90%，说明完成检测是长任务的关键；方向反转也常发生在技能切换点。
- **与现有方案差异**：本方案把完成检测做成 VLA 的 progress head + TAD 边界头，并与技能切换滞回绑定，而不是单独的成功分类器。
- **技术可行性**：技能段标签天然给出进度监督；progress head 只是一个小回归头；TAD 可用段边界监督。
- **所需资源**：训练时多一个头；推理增加 <5 ms。
- **落地步骤**：① 以段内归一化时间/到段尾距离为进度标签；② 训练 progress/TAD 头；③ 完成条件 = 进度 >0.9 连续 2 tick + 终端夹爪/EE 条件；④ 新技能需连续 3 tick 概率 >0.6 才切换；⑤ 5 tick 动作混合；⑥ 停滞 1.5 s 触发重抓/重规划。
- **风险**：进度头过拟合任务长度；切换抖动。对策：按技能平衡采样；滞回 + 最小驻留时间；离线校准阈值。

### I-18.5 机械臂 EE 空间冗余 IK + 平滑 + 夹爪整形（P0）

- **动机**：官方支持 `ee` 控制空间；EE 动作比关节动作更跨具身、更适合 chunk 插值；但 G1 是 7-DOF 冗余臂，必须处理 IK 可行性、限位、避碰与抖动。
- **与现有方案差异**：TabTabTab 主要关注策略层；本方案把 EE 动作、冗余 IK、平滑、夹爪阶段化做成一个执行层，直接针对方向反转与抓取失败。
- **技术可行性**：Pinocchio/OSQP 可实时求解 DLS/QP；Dex1-1 支持 1000 Hz、0.24 s 全行程；官方观测含夹爪开度，可做滑动代理。
- **所需资源**：CPU（IK 100–200 Hz）；URDF/碰撞模型；无额外传感器。
- **落地步骤**：① EE 动作 schema 与 SE(3) 插值；② DLS + QP（关节限位/速度/加速度/自碰撞/桌面/工作空间）；③ 零空间姿态正则；④ EMA/Savitzky-Golay/jerk 限幅；⑤ 夹爪阶段化（接近/闭合/抬升/释放）；⑥ 失败回退（保持/重抓/重规划）。
- **风险**：IK 不可行、双臂冲突、夹爪无力和滑落。对策：软约束 + slack；碰撞优先；位置式抓取 + 开度滑动代理；失败计数器与安全停。

### I-18.6 双臂相对位姿约束（P1）

- **动机**：FoldTowel、PackBag、ZipUp、ArrangePlates 等任务需要双手协调；独立 IK 容易让相对位姿漂移。
- **与现有方案差异**：把双臂相对变换作为软约束加入 QP，而不是让两个单臂策略各自为政。
- **技术可行性**：相对变换可由 EE 位姿直接计算；QP 增加一个残差项即可；100–200 Hz 可解。
- **所需资源**：CPU；无额外数据。
- **落地步骤**：① 识别需要双手的任务/技能；② 定义期望相对变换 `T_rel^des`（来自演示统计或技能码本）；③ QP 加软约束与 slack；④ 冲突时优先碰撞/限位，其次相对位姿；⑤ 离线验证相对位姿误差。
- **风险**：约束过强导致不可行；任务本身需要相对运动。对策：只对“保持类”技能启用；slack + 优先级；按技能开关。

### I-18.7 共享推理后端 + 动作块缓存 + 量化（P1）

- **动机**：TabTabTab 用 24 张 H20 支撑 8 台机器人；若每台机器人独占大模型，成本不可控。
- **与现有方案差异**：把 VLA/VLM 做成共享服务，动态 batching、每机器人状态隔离、动作块缓存、W8A8/W4A16 量化；目标是 1 张 L40S/H20 服务 2–4 台机器人。
- **技术可行性**：vLLM/TensorRT-LLM/TorchServe 可做 batching；动作块缓存只是队列；ActTune 证明动作感知量化可行。
- **所需资源**：1–4 张 L40S/H20；CPU 队列；无额外训练。
- **落地步骤**：① 统一推理服务（metadata/token/状态隔离）；② 动态 batching；③ 动作块双缓冲与预取；④ W8A8 VLA + W4A16 VLM；⑤ 压测延迟/吞吐；⑥ 过载降级（减相机/降分辨率/跳过 VLM）。
- **风险**：batching 增加单请求延迟；量化损伤动作精度。对策：延迟预算 + 优先级队列；动作敏感层保留 FP16；离线/在线一致性校验。

### I-18.8 语言改写增强与技能 dropout（P1）

- **动机**：五类泛化包含指令变化；TabTabTab 的 subtask prompt 是固定文本，遇到改写容易失效。
- **与现有方案差异**：离线用 LLM 生成 5 条同义改写，训练时随机替换；同时 15% 概率把技能 token 替换为 `[GLOBAL]`，保证无技能条件时仍能执行。
- **技术可行性**：改写只影响训练数据；技能 dropout 只是 mask；成本低。
- **所需资源**：离线 LLM API 或本地模型；约 $20–50 或一次性 CPU 推理。
- **落地步骤**：① 为 32 任务指令生成 5 条改写；② 人工抽检语义一致；③ 训练时 50% 用改写；④ 15% `[GLOBAL]` dropout；⑤ 评测指令改写子集。
- **风险**：改写引入语义漂移；dropout 过多降低技能利用。对策：人工抽检 + 语义相似度过滤；dropout 比例消融。

## 6. 收敛：I-18 LATTICE

```
离线：
33k demos ──► 运动学特征 ──► 变点检测 ──► 技能聚类 ──► 技能码本
                                                    │
                                                    ▼
                                      技能标签 + 语言 + 进度
                                                    │
                                                    ▼
                         UnifoLM-WLA-1.0 + LoRA + skill/progress 头

在线：
obs ──► VLA（技能 token + 动作块 + 进度）──► 事件路由器 ──► 小 VLM（少量）
          │                    │                    │
          ▼                    ▼                    ▼
     动作块缓存          进度/TAD 完成检测      指令缓存
          │                    │
          ▼                    ▼
   EE/IK/平滑/夹爪/双臂 ──► G1
```

| 优先级 | 内容 | 目的 |
|---|---|---|
| P0 | I-18.1 切分/码本、I-18.2 技能 token VLA、I-18.5 EE/IK/平滑/夹爪 | 先拿到“分解 + 可执行”主收益 |
| P1 | I-18.3 事件路由/缓存、I-18.4 进度/TAD、I-18.6 双臂、I-18.7 共享后端/量化、I-18.8 改写/dropout | 降本、稳切换、提鲁棒 |
| P2 | 在线缓存更新、跨任务技能迁移、主动学习、学习型路由器、测试时检索（RA-VLA） | 冲更高上限 |

## 7. 与 TabTabTab 的对比

| 维度 | TabTabTab（公开自报） | I-18 LATTICE（目标） |
|---|---|---|
| 任务分解 | 人工 subtask prompt | 自监督技能切分 + 共享码本 |
| 高层语言 | 9B orchestrator 每 0.5 s | 事件触发 4B VLM + 指令缓存，≤50 次/回合 |
| 低层策略 | FLUX，32 步计划、服务 16 步 | WLA-1.0 6B，30 步计划、服务 20 步、动作块缓存 |
| 动作空间 | 策略相关 | EE + 冗余 IK + 平滑 + 夹爪整形 |
| 完成检测 | 独立成功检测器（90%） | progress/TAD + 滞回切换 |
| 成本 | 24×H20/8 机器人；训练约 $6.7k | 目标 1×L40S/H20 服务 2–4 台；训练约 $3–5k |
| 方向反转 | 61–69% | 目标 -50% |
| 数据 | 33k 真机；sim 不迁移 | 同样只用真机；sim 仅做控制层验证 |
| 主要风险 | 在线 LLM 成本/延迟、切换抖动 | 切分/聚类错、IK 不可行、缓存过期 |

## 8. 本轮最大风险与回退

1. **切分/聚类与真实技能不对齐**：技能 token 成为噪声。回退：低置信度用 `[GLOBAL]`；保留 flat VLA 路径；按任务分层检查；边界 F1/纯度门槛。
2. **事件路由器漏检**：该复核时没复核。回退：心跳验证；保守阈值；调用预算未用完时优先复核。
3. **IK/双臂约束不可行**：执行层卡住。回退：保持上一可行关节目标；降速；重规划；关闭双臂软约束。
4. **官方接口/动作 schema 不匹配**：提交失败。回退：先做 mock server + 适配器；`joint`/`ee` 双模式；用 README 的最小示例做契约测试。
5. **评测噪声大**：10 runs/task 难以证明 +3–5 pp。回退：配对任务/种子；报告 bootstrap CI；把主张改成“成本下降 + 非劣”而不是绝对涨点。
6. **算力/时间不够**：先做 P0；P1 按收益排序；量化与缓存优先于更大模型。

## 9. 一句话押注

**最值得押注的是 I-18.1+I-18.2 的“自监督技能切分 + 技能 token 化 VLA”：它把 TabTabTab 已证明有效的子任务提示，从在线 9B LLM 每回合约 340 次调用，变成离线一次切分、在线零额外语言模型调用的技能 token，并同时给机械臂提供可平滑、可约束、可缓存的执行单元——这是成本控制、机械臂、自然语言指令三条灵感词真正交汇的地方。**
<!-- IDEA:END -->
