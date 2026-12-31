# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物区 · CAST-Core + CAST-Prosody（UniBot-V1 第 1 轮）

> 检索日期：2026-12-31。方案定位：**不改评测接口、不重训大主干、可叠加在开源 VLA（MolmoAct2 / WALL-OSS）上**的「对象角色一致性 + 剧本验证 + chunk 内反应」外挂层。  
> 承接关系：DTMC 的低层运动/技能执行与 VSHI 的视觉闭环/不确定性门控保留；CEPH 的云边联邦、PHM、多机评测本轮降级为工程备选（理由见第 7 节）。

---

## 0. 总体架构

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  CAST-Core（P0：单机外挂，不改 API）                                          │
│                                                                              │
│  ┌──────────────────────────────┐      ┌───────────────────────────────────┐  │
│  │ CS · VLM Director（慢路径）    │      │ AM · Actor Memory（快路径）        │  │
│  │ 输入: 指令 ℓ + 首帧四视图       │      │ 每对象槽位 z_i=(e_i,p_i,r_i,v_i,  │  │
│  │ 输出: 结构化剧本 S              │      │              h_i,u_i)             │  │
│  │  - cast: 角色/属性/参考视图     │      │  - DINOv2 身份嵌入                │  │
│  │  - subgoals + 成功谓词 φ        │      │  - 双目/多视图 3D 位姿 + Kalman    │  │
│  │  - style 先验 + recovery hints  │      │  - 遮挡保活/重识别/左右手换手       │  │
│  │ 仅开局/失败时调用，异步+缓存     │      │  - 输出 Z_t 注入动作专家           │  │
│  └──────────────┬───────────────┘      └────────────────┬──────────────────┘  │
│                 │ S                                      │ Z_t                 │
│                 ▼                                        ▼                     │
│  ┌──────────────────────────────────────────────────────────────────────────┐  │
│  │ 基座 VLA π_θ（MolmoAct2 / WALL-OSS；冻结主干 + LoRA/Adapter）              │  │
│  │ 输入: 四路图 + 本体 + ℓ + S + Z_t + 当前子目标/进度 p_t                   │  │
│  │ 输出: 动作块 A_t = (T_H × D)，本系统只提交前 T_a 步（receding horizon）   │  │
│  └──────────────────────────────────┬───────────────────────────────────────┘  │
│                                     │                                          │
│  ┌──────────────────────────────────▼───────────────────────────────────────┐  │
│  │ CC · Consistency Critic + Chunk Controller（场记/剪辑）                   │  │
│  │  cheap checks: stall / slip / wrong-object / lost / human-disturbance     │  │
│  │  slow check: VLM 子目标验证（低频）                                        │  │
│  │  trigger → 截断 + 平滑混合 + 重规划；无把握 → 回退基座                      │  │
│  └──────────────────────────────────┬───────────────────────────────────────┘  │
│                                     │                                          │
│  ┌──────────────────────────────────▼───────────────────────────────────────┐  │
│  │ AR · Action Renderer（P1，TTS 启发）                                      │  │
│  │  content = 技能/路点；prosody = 速度/加速度/夹爪节奏/双手相位；            │  │
│  │  embodiment = G1 固定 token；流式前缀 + 交叠混合 + 时延监控               │  │
│  └──────────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
```

**运行节拍**：CS 低频（每 episode 0–2 次）；AM 每步/降频更新；基座 VLA 按 chunk 调用；CC 每步检查、只在事件触发时改规划；AR 在后台生成下一 chunk。控制回路只读本地共享内存，VLM/网络不在关键路径上。

---

## 1. 符号与形式化

### 1.1 基础符号

- episode 指令 ℓ（`observation.language` 的单句字符串）；步 t = 0,1,…；四路图 `I_t = {I_t^1,…,I_t^4}`；本体 `q_t`（双臂关节、末端位姿、夹爪、lower_body）。
- 动作块 `A_t = (a_{t,1},…,a_{t,T_H}) ∈ R^{T_H×D}`，接口固定提交长度 `T_a`（metadata `action_chunk_size`），内部生成长度 `T_H ≥ T_a`，提交前 `T_a` 步。
- 基座策略 `π_θ`；LoRA/Adapter 参数 Δθ；评测隐藏场景分布 `P_test`，训练分布 `P_train`（五类偏移）。

### 1.2 CS 剧本

```
S = (C, G, σ, R)
C = { c_i = (id, name, role, attr, ref_views, e_i^0, p_i^0) }      # 演员表
G = { g_k = (verb_k, actor_k, patient_k, φ_k^pre, φ_k^post,
             style_k, timeout_k) }                                # 有序子目标
σ = (speed, accel, grip_profile, rhythm, compliance)              # 接触风格先验
R = {r_1,…,r_m}                                                   # 恢复提示/失败模式
```

角色集合 `role ∈ {target, receptacle, tool, obstacle, distractor}`；`φ_k^post` 是可检查谓词（如 `held(target) ∧ lifted(target)`, `inside(target, receptacle)`, `inserted(plug, port)`, `released`）。子目标完成后 `k ← k+1`。

### 1.3 AM 角色令牌与一致性

```
z_i(t) = (e_i(t), p_i(t), r_i, v_i(t), h_i(t), u_i(t))
```

- `e_i(t) ∈ R^d`：对象 crop 的 DINOv2/CLIP 身份嵌入；
- `p_i(t)`：3D 位姿/包围框/关键点（头部双目深度 + 多视图几何 + 跟踪）；
- `r_i`：剧本角色/可供性；`v_i`：可见性；`h_i`：接触/持有/换手状态；`u_i`：不确定性。
- 参考身份嵌入：`e_i^ref = normalize(mean_{v∈ref_views} e_i^{(v)}(0))`。
- 身份一致性：`c_i(t) = cos(e_i(t), e_i^ref)`；活跃目标/容器的最坏一致性 `C_t = min_{i∈active} c_i(t)`。
- 角色一致性：`ρ_i(t) = P(role_i = r_i | crop_i(t))`；若角色/身份冲突，标记 `wrong_object`。

**训练目标（多视角免费监督）**：

```
L_id = -Σ_i log [ exp(sim(e_i^+, e_i^ref)/τ) /
                   ( exp(sim(e_i^+, e_i^ref)/τ) + Σ_j exp(sim(e_j^-, e_i^ref)/τ) ) ]
```

正样本：同一实例在四路相机、相邻时间、遮挡前后的 crop；负样本：同场景其他实例（含同类别干扰物）与其他 episode 同类物体。**无需人工标注**，用 SAM2 掩码 + 头部双目/几何过滤伪标签。

### 1.4 进度、失败与触发

- 子目标进度 `p_t = P(φ_{k_t}^post | I_{≤t}, q_{≤t}, S, Z_t)`；几何谓词直接给硬证据，VLM 仅给软概率。
- 失败类型 `f_t ∈ {none, wrong_object, slip, stall, collision, lost, human_disturbance, ambiguity}`。
- 触发：

```
g_t = 1[ (C_t < τ_c) ∨ (p_t < τ_p 连续 W 步) ∨ (f_t ≠ none 且 conf > τ_f)
        ∨ (detect_new_mover(I_t) = human) ]
```

- chunk 控制器：若触发，执行 `j* = min(j_trigger, T_a)`，从 j* 起用 `a_new` 与 `a_old` 做 B 步平滑混合；若 `g_t` 由身份冲突触发，则重跑 CS 局部绑定/重识别；若不确定，回退基座并请求保持/安全姿态。

### 1.5 TTS 启发的动作韵律

```
a_{t:t+H} = Dec_φ( c_content, σ_prosody, e_G1 )
σ_prosody = E_ψ( attr(C), risk, s_ref )       # s_ref 为检索到的参考 episode 的风格嵌入
```

- `c_content`：技能/路点/离散动作 token（可由基座动作专家产生）；
- `σ_prosody`：速度缩放、加速度/加加速度限制、夹爪开合曲线、停顿节奏、左右手相位；
- `e_G1`：本体 token（类比 speaker embedding），本任务固定但可扩展。
- 风格监督：从数据轨迹提取 `[vel, acc, jerk, gripper_open/close_rate, phase_duration]` 统计；用 VLM 自动标注对象属性（heavy/fragile/slippery/deformable）做弱监督；GRL/对抗或 style dropout 防止内容被风格污染。
- **重要限制**：接口输出是位置目标/夹爪指令，无直接力矩/触觉；这里的 compliance 只能通过速度/幅度/夹爪曲线间接实现，不能宣称真实力控。

---

## 2. 关键算法步骤

### 2.1 CS · VLM 导演剧本（慢路径，低频）

**输入**：`ℓ`、首帧四视图 `I_0`、可选任务模板库 `T_32`、本体 `q_0`。  
**输出**：`S`（JSON），失败时触发局部重写。

1. **任务模板先行**：从 32 个 HF repo 的 `observation.language` 抽取任务指令与任务名，离线生成 32 个「剧本骨架」（角色、子目标、谓词、常见失败）并人工/规则校验。运行时若指令匹配模板，直接用骨架，只做场景绑定。
2. **场景绑定**：用开放词检测/分割（GroundingDINO/SAM2）按剧本中的名词短语找候选；头部双目或深度估计得到 3D 位置；把候选与角色 slot 绑定；参考视图身份嵌入入槽。
3. **VLM 调用**：对未见物体/复杂指令，调用 7B 级 VLM（4-bit 量化）或蒸馏的 2B 小模型，输出严格 JSON：
   - cast：名称/角色/属性/参考视图/置信度；
   - subgoals：顺序、左右手 actor、成功谓词、超时；
   - style：速度/夹爪/柔顺先验；
   - recovery hints。
4. **校验与回退**：JSON schema 校验；属性/角色与检测结果一致性检查；低置信字段留空并由几何规则补；VLM 不可用/超时 → 只用模板与检测。
5. **异步与首步安全**：首个 `get_action` 不等待 VLM：返回「保持/零速安全 chunk」，后台计算 S；VLM 结果只更新上下文，不直接产生动作。预计算模板+缓存使常见任务的首步时延与普通步一致。

**伪代码**：

```python
def build_script(obs, task_templates):
    lang = obs["observation.language"]
    tpl = match_template(lang, task_templates)          # 32 个离线模板
    if tpl and task_templates.confidence_high(lang):
        S = tpl                                       # 骨架
        S.cast = ground_cast(S.cast, obs.images)       # 检测 + 几何 + 身份
        return S
    S = vlm_director(lang, obs.images, schema)         # 7B/4-bit 或 2B 蒸馏
    S = validate_and_ground(S, obs)                    # 拒绝幻觉/不可达
    return S
```

### 2.2 AM · 跨视角角色一致令牌（快路径，每步/降频）

**初始化**：对 S.cast 的每个 slot，收集参考视图 crop → `e_i^ref`；用双目深度/多视图三角化得到 `p_i(0)`；记录角色/属性。

**每步更新**：

1. **检测/分割**：轻量分割（SAM2 或微调小分割器）在降采样帧（如 10Hz）上得候选 mask；wrist 相机单独处理，避免遮挡。
2. **跨视角关联**：构造匹配代价
   `M_ij = α(1 - cos(e_i, e_j)) + β·reproj_error(p_i, bbox_j) + γ·role_mismatch`；用 Hungarian 分配；几何（多视图/深度）优先，外观补充。
3. **时序跟踪**：Kalman/常速模型预测 `p_i(t)`；mask/特征匹配更新；低速时降低计算频率。
4. **遮挡保活**：`v_i=0` 时保留 slot，位姿按运动模型预测，`u_i` 上升；重新出现时用 `e_i^ref` + 几何重识别；若长时间丢失且无合理轨迹，标记 `lost`。
5. **左右手换手**：定义状态机 `free → left_hold → right_hold → placed`；当左手夹爪闭合且目标在左手附近、随后右手夹爪闭合且目标靠近右手时，转移 slot 的持有关系，不新建 ID。
6. **注入基座**：每个 `z_i(t)` 经 MLP 映射为 1–2 个 token，拼到动作专家的 cross-attention context（或作为额外 KV 注入共享注意力）。为控制开销，只注入活跃目标/容器/工具 3–6 个 slot；其余合并成全局 token。
7. **输出**：`Z_t`、`C_t`、角色冲突分数、`lost` 标志，供 CC 与基座使用。

**伪代码**：

```python
def update_memory(Z_prev, S, obs):
    dets = segment_and_embed(obs.images)               # 多相机候选
    if Z_prev is None:
        Z = init_slots(S.cast, dets, obs.stereo)       # e_i^ref, p_i
        return Z
    Z = predict_motion(Z_prev)                          # Kalman
    Z = associate(Z, dets, obs.stereo)                  # Hungarian + 几何/外观
    Z = handle_occlusion(Z, dets)                       # 保活/重识别
    Z = update_handoff(Z, obs.grippers, obs.ee_pose)    # 左右手状态机
    return Z
```

### 2.3 CC · 一致性 Critic 与 Chunk 控制器（事件驱动）

**廉价检查（每步，成本 < 1ms 级）**：

| 检查 | 信号 | 触发 |
|---|---|---|
| `stall` | 末端/关节指令变化但实际位姿变化 < ε 连续 W 步 | 卡住/堵转 |
| `slip` | 夹爪闭合但目标相对夹爪位移 > δ | 抓滑/未抓牢 |
| `wrong_object` | `C_t < τ_c` 或角色分类突变 | 抓错/换物 |
| `lost` | 活跃槽位 `v_i=0` 超过 T_lost | 遮挡/掉落 |
| `human` | 新进入的皮肤色/运动 mask、目标被非夹爪移动 | 人为干扰 |
| `collision` | 跟踪误差/速度突变/关节指令饱和 | 碰撞 |
| `no_progress` | 子目标谓词概率 `p_t < τ_p` 超过 W 步 | 无效重复 |

**低频 VLM 验证**：每 0.5–1s 或触发后，对当前子目标与关键帧提示 VLM/蒸馏小模型输出 `P(φ_k^post)`、失败标签与修建议；只用于确认/排除，不直接输出动作。

**控制器**：
1. 默认按基座节奏执行（chunk 提交长度 `T_a`，内部 `T_H` 更长，实现 receding horizon）。
2. 触发时立刻停止当前 chunk 剩余部分；计算安全边界 `j*`（不超过当前 chunk 长度），与基座新动作做 B 步线性/样条混合；限制速度/加速度变化。
3. 若 `wrong_object/lost`：重新检测 + 重识别 + 更新 S 的 cast 绑定；若 `human`：等待/保持安全姿态直到干扰消失；若 `slip`：重新张开-靠近-抓取；若 `stall`：回退一点再重试；连续多次失败 → 调用 VLM 重规划或请求下一子目标。
4. **动作平滑与可信度**：确定性推理（flow ODE 固定步数/固定噪声种子或确定性采样）；混合限制 jerk；避免在 eval 中做随机探索。

**chunk 伪代码**：

```python
def get_action(obs):
    if first_step:
        start_async(build_script, obs)                 # 不阻塞
        S = task_template_from_language(obs.language)
        Z = None
        return hold_chunk(T_a)                         # 安全保持
    Z = update_memory(Z, S, obs)
    if not script_ready():
        return hold_chunk(T_a)
    p_t, f_t, C_t = critic(obs, Z, S)
    if trigger(C_t, p_t, f_t):
        if reidentify_needed(C_t, f_t):
            Z = reidentify(Z, S, obs)
        A_new = base_policy(obs, S, Z, progress=p_t)
        return blend_safe(prev_cmd, A_new, T_a)
    A = base_policy(obs, S, Z, progress=p_t)
    return A[:T_a]                                      # receding horizon
```

### 2.4 AR · 动作韵律与流式合成（P1，可剥离）

1. **风格抽取**：对每段轨迹算速度/加速度/加加速度、夹爪开合速率、阶段时长、左右手重叠度；按任务归一化后聚成 K 类（如 8–16）；用 VLM 给对象属性（heavy/fragile/slippery/deformable）做弱标签。
2. **条件注入**：`σ_prosody` 经 AdaLN/FiLM 注入动作专家；训练时随机置零 style（style dropout），保证退化为基座；安全裁剪风格缩放范围。
3. **检索式参考**：用 S 的 cast/属性检索训练集中最相似 episode 的 style 嵌入，类比 TTS 的参考音频韵律克隆；只在中等置信时使用。
4. **流式动作**：后台生成下一 chunk；已提交前缀不可改；新 chunk 与旧 chunk 交叠区做加权混合；维护固定大小的请求队列和时延统计，避免 `get_action` 时突发长耗时。
5. **接口工程**：`metadata.action_chunk_size` 固定（建议按实测选 8–12，或基座原生输出前 8–12 步）；内部 `T_H` 可更长；N 端口共享后端用无状态推理+按连接隔离的状态字典，`reset()` 清空槽位/历史/缓存；动作数组严格 shape/dtype；token 每步携带。

### 2.5 训练与数据配方（不需要新采集）

- **基座选择**：优先 MolmoAct2（榜单第一、有深度推理、开源权重）与 WALL-OSS（真实机器人强、MoT/flow matching、开源权重）各训一版 adapter；不在本轮从头训练大模型。
- **训练阶段**：
  1. 冻结基座，训练 AM 的对比学习编码器 + 角色分类头（多视角正样本、同场景负样本）；
  2. 冻结基座，训练 S/Z 注入 adapter（LoRA rank 8–16）与 CC 的进度头（自动标签：关键帧/夹爪/3D 谓词 + VLM 伪标签）；
  3. 可选：训练 AP 的 style adapter（弱监督、style dropout）；
  4. 最终在少量真实/仿真回放上校准触发阈值，避免过拟合。
- **OOD 增广**：背景替换、干扰物 copy-paste（带合理遮挡/阴影）、目标实例替换、颜色/光照扰动、指令改写；用 leave-one-scene/instance-out 验证；不要用测试场景生成训练数据。
- **困难样本**：从公开 runs/视频和自测回放中归纳失败片段；在没有真实恢复数据时，先用规则化恢复原语（重新抓取、退回、等待、重置到 home），不伪造演示。

---

## 3. 分阶段伪代码（端到端）

```python
class CASTPolicy:
    def __init__(self, base_policy, vlm, segmenter, templates):
        self.base = base_policy
        self.vlm = vlm
        self.seg = segmenter
        self.templates = templates

    def reset(self):
        self.S = None
        self.Z = None
        self.prev_cmd = None
        self.script_future = None
        self.task_started = False

    def get_action(self, obs):
        if not self.task_started:
            self.task_started = True
            self.S = self.templates.match(obs["observation.language"])
            self.script_future = async_run(self._build_script, obs)
            return self._hold(obs)

        if self.script_future is not None and self.script_future.done():
            self.S = self.script_future.result()
            self.script_future = None
        if self.S is None:
            return self._hold(obs)

        self.Z = update_memory(self.Z, self.S, obs)
        p_t, f_t, C_t = self._critic(obs, self.Z, self.S)

        if self._trigger(C_t, p_t, f_t):
            if needs_reidentify(C_t, f_t):
                self.Z = reidentify(self.Z, self.S, obs)
            A = self.base.get_action(obs, script=self.S, actors=self.Z, progress=p_t)
            return self._blend(self.prev_cmd, A, self.S)
        else:
            A = self.base.get_action(obs, script=self.S, actors=self.Z, progress=p_t)
            self.prev_cmd = A[0]
            return A[:T_a]
```

---

## 4. 实验设计

### 4.1 离线评测（先在可复现回放上做）

**数据切分**：
- 训练：每个任务按 episode/scene 划分，保留 10–15% 场景做验证；
- OOD 代理：未见对象实例（留出物体纹理/类别）、新背景、加入干扰物、位置扰动、遮挡/手入镜（后期用真实遥操/公开 live episodes 校准）；
- 注意：公开数据集只有成功轨迹；失败/恢复评测需要用基座 rollouts + 规则扰动自建，不把它伪装成官方测试集。

**指标**：
- 主指标：任务成功率、步骤分（若有可复现的步骤评分）；分任务、分五类场景报告。
- 过程指标：对象身份切换率 ISR、抓错对象率、目标丢失率；子目标完成 F1；失败检测 AUROC/延迟（步）；恢复成功率；chunk 中断率与误触发率；动作 jerk、速度/加速度越界率；`get_action` 时延 p50/p95/p99 与方差。
- 校准：一致性分数/进度分数的 ECE；VLM verifier 置信度与人工标签一致性。

**基线与消融**（同一基座、同一数据切分、同一推理预算）：

| 编号 | 配置 | 目的 |
|---|---|---|
| B0 | 基座 VLA 原始 chunk | 基线 |
| B1 | + CS 剧本（只作 context） | VLM 结构化是否有用 |
| B2 | + CS + AM 角色令牌 | 身份/角色记忆贡献 |
| B3 | B2 + CC（chunk 中断/重规划） | 闭环反应贡献 |
| B4 | B3 + AR 韵律/流式 | TTS 启发贡献 |
| A1 | B3 去多视角几何、只用外观 | 几何约束必要性 |
| A2 | B3 去重识别/换手状态机 | 角色一致性机制必要性 |
| A3 | B3 固定每步重规划（不触发） | 事件触发 vs 频繁调用 |
| A4 | B3 随机/不同 VLM 温度 | 鲁棒性/时延敏感性 |

**统计**：
- 每个任务至少多 episode 配对比较；使用配对 bootstrap 的差值 95% CI，报告分任务胜负表；
- 若只看总体成功率从 30% 提升 5pp，按 80% 功效约需 1,300 episodes/组（双侧 α=0.05），因此离线先做配对/分层分析，在线接受组委会实际样本量限制；
- 防止多重比较：预先指定主指标（成功率、步骤分）和少量过程指标；分场景分析作为探索性结果。

### 4.2 在线提交策略

1. **先提交基座同配置的 baseline**（若已公开榜首则直接比较公开 entry），再提交 CAST-Core；每次只加一个模块，保留回退开关。
2. 观察 runs 页面分任务结果与失败视频（若可获取），按失败类型归因；下轮优先修最常见且可干预的类型（如 `wrong_object`、`stall`、`slip`）。
3. 时延/动作规律性：提交前跑 N 端口并发压测（至少 3 个并发连接），记录 p50/p95；避免首个 chunk 的 VLM 同步等待；固定输出 shape/dtype；动作限幅；异常时回退。
4. **不做测试时在线学习**：不更新权重、不使用随机噪声、不根据 evaluator 反馈调参，避免可信度问题和过拟合。

### 4.3 资源估算（粗略，置信度中低）

| 项 | 需求 | 备注 |
|---|---|---|
| 数据 | 32 个 HF repo 约 811GB；四路 RGB 30fps | 先按任务抽样/降帧；可离线提特征 |
| 基座推理 | 4B–7B VLA，1–4 张 A100/H100（视量化/并发） | N 端口共享后端；先测延迟再定 `T_a` |
| VLM 导演 | 7B 4-bit 或 2B 蒸馏；按需 GPU | 模板命中时可跳过；异步 |
| AM 特征/跟踪 | DINOv2-S + SAM2/轻量分割；单卡可跑 | 10Hz 更新，CPU/GPU 混合 |
| 训练 adapter | 8×A100 约 1–2 天量级（估计） | 冻结主干，LoRA/小头；先小规模验证 |
| 存储/标注 | 特征索引、伪标签、实验日志 | 多视角身份无需人工标注 |

---

## 5. 创新点清单（持续迭代；本轮排序与修剪）

> 排序原则：先补「不需要新采集、能直接叠加、可离线验证」的缺口；纯堆模型/堆算力的点降级。每个点均给出动机、与现有方案差异、技术可行性、所需资源、落地步骤、风险。

| 优先级 | 编号 | 创新点 | 灵感词 | 动机（对应失分点） | 与现有方案的差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|---|---|---|---|
| P0 | CS | VLM 结构化导演剧本（角色/子目标/成功谓词/恢复） | 视觉语言模型 | 单句指令→多阶段任务；缺显式子目标与进度；长程步骤分低 | 头部 VLA 把 VLM 当动作主干；本方案只让 VLM 低频产出可验证 JSON 剧本，不进每步控制 | 高：结构化输出+模板；32 任务可预生成；小模型可蒸馏 | 32k episode 的语言指令、VLM 推理/4-bit、离线标注、GPU | ①32 任务模板 ②JSON schema+接地 ③离线伪标签/蒸馏 ④异步注入基座 ⑤人工抽检 | 幻觉/接地错→schema+检测几何+置信回退；首步时延→异步/缓存 |
| P0 | AM | 跨视角角色一致令牌记忆（CAT） | 角色一致性 | 干扰物/未见物品/遮挡/换手导致抓错、跟丢、重复抓 | 端到端 VLA 无显式对象槽位；已有 tracker 不与策略耦合；本方案身份+3D+角色+换手状态注入动作专家 | 高-中：多视角几何/双目、DINOv2、SAM2；伪标签可自监督 | 四路视频、特征/跟踪模型、GPU、少量 adapter 训练 | ①离线跟踪建 tracklet ②多视角对比训练 ③槽位 token 注入 ④换手/重识别状态机 ⑤离线 ISR/抓错率评测 | 跟踪漂移/遮挡/标定缺失→几何+不确定性+重识别；额外时延→降频/小模型 |
| P0 | CC | 一致性触发 chunk 中断与重规划 | 视觉语言模型/角色一致性 | chunk 内开环，无法应对移动物体/人为干扰/滑脱；步骤分损失 | 基座固定节奏重规划（MolmoAct2 10–30 步开环）；本方案事件触发、安全混合、可选 VLM 确认 | 高：规则+几何+小分类器；无需新数据 | 本体/视觉回放、VLM 低频验证、chunk 接口 | ①实现 stall/slip/wrong/lost/human 检查 ②回放标阈值 ③安全混合 ④A/B 消融 | 误触发抖动/可信度→双阈值+滞回+混合；过度依赖视觉→几何优先 |
| P1 | AP | TTS 式动作韵律适配器（内容/韵律/本体解耦） | 语音合成 | 未见物体材质/重量/易碎性差异；动作 tokenizer 只重建不含显式风格 | FAST/X-Tokenizer 侧重内容/重建；本方案显式 style 条件 + 参考 episode 风格检索 + style dropout | 中：轨迹统计+属性弱监督；无力/力矩标签，效果需验证 | 轨迹数据、VLM 属性标签、小 adapter、检索索引 | ①抽取速度/加加速度/夹爪/相位风格 ②聚类/检索 ③AdaLN/FiLM ④未见物体 OOD 测试 | 标签噪声/负迁移→弱监督+可关闭+安全裁剪；只做 P1 |
| P1 | ST | 流式动作合成与提交前缀（TTS 流式启发） | 语音合成 | 远程 API 时延波动；chunk 硬切换不连续；N 端口并发 | 常规同步 chunk；本方案异步生成下一块、提交前缀、交叠混合、固定时延预算 | 高：纯工程；需并发/状态隔离 | 推理后端、异步队列、压测工具 | ①receding horizon ②前缀提交 ③交叠混合 ④时延监控/回退 | 乱序/过期动作→版本锁；过度平滑→限幅与安全边界 |
| P1 | MV | 多视角自监督身份训练 + 五轴 OOD 增广 | 角色一致性/视觉语言模型 | 数据仅成功示范、场景单一、干扰/未见物体不足 | 行为克隆只用 (obs,action)；本方案用四视角天然正样本训练身份，并做可控增广 | 高：免费多视角标签；增广需谨慎 | 811GB 数据、GPU、图像编辑/分割工具 | ①多视角 pair 采样 ②对比/角色头 ③背景/干扰/物体替换增广 ④留出集验证 | 伪标签噪声/增广失真→几何过滤、真实留出验证、少而准 |
| P1 | RF | 失败恢复技能库与恢复数据闭环 | 角色一致性/视觉语言模型 | 成功示范无恢复片段；长程任务一次失败即满盘输 | 头部策略以模仿成功轨迹为主；本方案按失败类型采集/合成恢复原语与轻量策略 | 中：需 rollouts/遥操；可先用规则原语 | 自测/公开 live 失败、遥操、规则控制器、少量 GPU | ①失败分类 ②规则恢复（重抓/退回/等待/home） ③收集 ④训练/门控 ⑤A/B | 恢复造成二次损坏→安全门控、保守回退；数据成本 |
| P2 | IR | 检索式上下文技能先验 | 视觉语言模型/角色一致性 | 未见物体/新组合的数据效率；提升少样本适配 | WALL-OSS 1.0 已示范 in-context；本方案用剧本/角色令牌自动检索 top-k 关键帧/片段作为上下文 | 中-高：特征索引+FAISS；注意时延 | 32k episode 特征索引、关键帧库、KV 注入 | ①建索引 ②按 cast/属性检索 ③注入 cross-attn ④只在低置信时启用 | 检索错配/时延→门控、top-1、缓存 |
| P2/暂缓 | — | 字面 TTS 语音输出/音频交互 | 语音合成 | UniBot 观测/动作无音频通道 | 不可用：无得分路径 | 低（本赛题） | — | 直接剪掉，不投入 | 无收益 |
| P2/暂缓 | — | 人物/外观一致性 LoRA、每步大 VLM、从零训 14B WAM、完整 CEPH 云边联邦/PHM | 三词 | 与单机赛题接口/资源不匹配；成本高 | 头部已覆盖或过重 | 低 | — | 保留作长期方向，不本轮投入 | 算力/时延/可信度风险 |

### 5.1 本轮修剪结论

- **保留**：CS、AM、CC（CAST-Core）作为主攻；AP、ST、MV 作为可剥离的增益模块；RF/IR 后置。
- **删除/暂缓**：字面 TTS、字面角色外观一致性、每步 VLM、从零训大世界模型、CEPH 的云边联邦/PHM/多机评测。  
- **原因**：远程真机接口已经托管评测，单队没有舰队运维收益；在榜首 <30% 的阶段，最稀缺的是「对的位置、对的对象、对的子目标、出事后能改」，而不是更多云端算力。

---

## 6. 正确性/可证伪假设

- **H1（身份一致性）**：在加入干扰物/遮挡/左右手换手的离线回放中，AM 使对象身份切换率 ISR 相对基座下降 ≥30%（相对值），且端到端成功率提升 ≥2pp。若 ISR 不降，优先检查跟踪/几何而非加模型。
- **H2（剧本/进度）**：CS+CC 使长程任务（≥3 子目标，如折毛巾、插拔、注射器、装盒）步骤分提升 ≥5pp，同时不显著增加时延 p95。若只提升短任务，则剧本粒度错了。
- **H3（韵律）**：AP 在未见材质/易碎/重物子集上提升 ≥2pp；若在已知物体上退化，说明 style 条件污染内容，应退回无 AP。
- **H4（流式/可信度）**：ST 使 `get_action` p95 时延方差下降且动作 jerk 下降，不改变平均成功率；若动作被过度平滑，回退。
- **H5（可移植）**：同一套 CAST 层换基座（MolmoAct2 ↔ WALL-OSS）仍有增益，说明增益不是单纯调参/过拟合某个基座。

**证伪标准**：若 B0→B3 在配对离线回放上成功率差值 95% CI 包含 0，且过程指标（ISR、失败检测）无改善，则本方案的核心假设失败，下轮转向「基座数据/动作 tokenizer」而不是继续堆外挂。

---

## 7. 风险与缓解

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| VLM 导演幻觉/误接地 | 未见物体/相似干扰物/遮挡 | JSON schema；检测+3D 几何二次校验；低置信退回 32 任务模板；VLM 不直接输出动作 |
| 角色令牌跟踪漂移/身份互换 | 遮挡、快速运动、双手交接、相似物体 | 多视角几何 + 身份嵌入 + 不确定性；重识别；换手状态机；仅在稳定时注入 |
| chunk 控制器抖动/误触发 | 阈值过松、噪声、VLM 误判 | 双阈值+滞回+最小触发间隔；平滑混合；只在强证据触发；固定推理种子 |
| 时延/并发 | N 端口同时调用、VLM 首步阻塞 | 模板预热、异步、共享后端、批处理/量化、回退小模型；压测 p95 |
| 可信度审计 | 动作统计不规则/离群 | 确定性推理、动作限幅、混合限 jerk、shape/dtype 校验、无在线随机探索 |
| 韵律弱标签噪声 | 无力和力矩、属性标注噪声 | style dropout、弱监督、可关闭、只在 OOD 子集验证；不把风格当硬约束 |
| 基座与 G1 本体差距 | 人形平台/夹爪/相机与训练不同 | 先 LoRA 适配；选真实机器人强的开源基座；保留全量微调选项 |
| 统计不显著 | 在线样本少、任务方差大 | 离线配对/分层；预注册主指标；看分任务与场景而不是单一均值 |
| 规则文档不可读 | 飞书权限/评分细节未知 | 按官网/README 可验证部分设计；在线小步提交，记录反馈；向组委会确认 |

---

## 8. 与旧轮的关系：承接与修剪

| 旧轮组件 | 本轮处理 |
|---|---|
| DTMC（跨任务技能/运动控制） | 保留低层执行/技能原语；CAST 不替换运动控制，只在其上提供对象角色与触发信号 |
| VSHI（视觉闭环/不确定性） | 保留不确定性门控；把「不确定性」具体化为对象身份/角色/进度不一致，接入 CC |
| CEPH 云边协同/联邦 LoRA/蒸馏 | **降级**：本轮不做跨机联邦；保留边缘轻量推理与云端离线标注；若后续需要 VLM 蒸馏再做 |
| CEPH Fleet-Bench 多机评测/PHM | **暂缓**：比赛已提供统一评测与 runs；单队先做算法，不做舰队运维 |
| ENDURE 进度 critic / Deadline Scheduler | 进度概念复用为 `p_t`；timeout/子目标超时复用；不再引入舰队级调度 |
| LEDT 契约测试 | 新增：剧本 JSON schema 契约、角色令牌状态机契约、chunk 触发/混合安全契约、时延预算契约 |

---

## 9. 下轮实验清单（可直接执行）

1. **数据审计脚本**：读取 32 个 LeRobot repo 的 `meta/info.json`、语言字段、四路相机时间戳、动作维度；产出每任务 episode 数、帧率、动作/夹爪统计，确认真实可用数据（官方 32k vs 社区统计 33,276、811GB）。
2. **回放环境**：实现 `UniBotReplayEnv`：按时间顺序返回四视图/本体/语言，支持模拟遮挡、目标移动、加入干扰物、手入镜；用于离线消融（不冒充官方评测）。
3. **基座基线**：跑通 MolmoAct2 或 WALL-OSS 在本数据上的推理；记录成功率/步骤分代理、时延、动作分布；确定 `T_a`（8/12/16）与内部 `T_H`。
4. **AM 原型**：DINOv2 + SAM2 + 头部双目深度/多视图三角化；多视角对比学习；报告 ISR、抓错率、跟踪稳定性。
5. **CS 原型**：32 任务剧本模板 + 接地；VLM 异步调用；报告 JSON 有效率、首步时延、接地准确率。
6. **CC 原型**：stall/slip/wrong/lost/human 检查；安全混合；报告误触发率、恢复率、jerk。
7. **在线**：先提交基座同配置，再提交 +CAST-Core；按五类场景和 32 任务归因；下轮决定是否启用 AP/ST。

---

## 10. 来源与检索说明

所有外部信息检索日期：**2026-12-31**。规则细则（飞书）抓取受限，评分公式/测试机器人数量 N 未确认；榜单数值来自官方首页快照，独立排行榜页仍显示 Coming Soon，故在需要严格引用处标注置信度。

- 官方：[首页](https://unibot.unitree.com/index.html) · [挑战页](https://unibot.unitree.com/challenges.html) · [排行榜](https://unibot.unitree.com/leaderboard.html) · [运行记录](https://unibot.unitree.com/runs.html)
- 提交接口与观测/动作/并发规范：[unitreerobotics/unibot_submission](https://github.com/unitreerobotics/unibot_submission) · [中文 README](https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md)
- 数据集：[HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [Kinetic Blocks 统计](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
- 五类场景与赛制报道：[搜狐](https://www.sohu.com/a/1048649291_122066678) · [智造在线](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html)
- 头部方案：[MolmoAct](https://arxiv.org/abs/2508.07917) · [MolmoAct2](https://arxiv.org/abs/2605.02881) · [AI2 MolmoAct2 博客](https://allenai.org/blog/molmoact2) · [WALL-OSS-0.5](https://arxiv.org/abs/2605.30877) · [WALL-OSS-1.0](https://x2robot.com/blogs/wall-oss-1-en/) · [X-Tokenizer](https://arxiv.org/html/2606.14752) · [DreamZero](https://arxiv.org/abs/2602.15922) · [DreamZero 项目页](https://dreamzero0.github.io/) · [Spirit-v1.5](https://github.com/Spirit-AI-Team/spirit-v1.5)
- TTS/韵律/流式机制参考：[韵律解耦](https://arxiv.org/abs/2409.08664) · [MSR-Codec](https://arxiv.org/html/2509.13068v3) · [低时延流式 TTS](https://arxiv.org/pdf/2604.12438)
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 新周期第 1 轮（灵感词：视觉语言模型 / 语音合成 / 角色一致性）

> 检索日期：2026-12-31。**先消歧**：检索确认用户所指为宇树科技「UniBot 世界挑战赛」（unibot.unitree.com），不是通用 UniBot 聊天机器人/教育机器人；以下按宇树 G1 + Dex1 的 UniBot-V1 展开。  
> 本轮承接 DTMC/VSHI/CEPH，但做一次主动压缩：**CEPH 的云边联邦训练、多机评测、预测性维护暂降级为工程备选**（远程 API 已由组委会托管评测，单队推进舰队级 PHM 性价比低），把研究火力集中到单机、可离线验证、可叠加在开源 VLA 基座上的 **CAST**。

## 0. 一句话判断

**最值得押注：CAST-Core（Consistent Actor Scene Tokens）——用「VLM 结构化导演剧本」+「跨视角/跨时间角色一致的对象令牌记忆」+「一致性触发的 chunk 中断与重规划」外挂到开源 VLA 基座（MolmoAct2 / WALL-OSS）上；不卷更大的端到端模型，而是用对象级身份、进度与恢复闭环去补五类泛化场景和长程步骤分的短板。**

---

## 1. 检索核实（先查后想）

### 1.1 赛事、规则与任务

- **赛事定位**：官方首页写明 UniBot 世界挑战赛面向具身智能大模型的真实世界泛化，基于 Unitree G1 人形平台，围绕抓取、放置、双手协调等桌面任务，强调「单模型多任务」「统一、规模化真实硬件评测」。来源：[官方首页](https://unibot.unitree.com/index.html)，检索日期 2026-12-31。
- **规模**：官方挑战页给出 32 项真实桌面任务、32,000 个演示样本、169 小时数据；页面还列有「得分点（满分 100）」与每任务示例。来源：[挑战页](https://unibot.unitree.com/challenges.html)，检索日期 2026-12-31，置信度高。
- **五类泛化场景**：多家媒体报道为位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；评分按平均成功率与平均步骤分。来源：[搜狐转载](https://www.sohu.com/a/1048649291_122066678)、[智造在线](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html)，检索日期 2026-12-31，置信度中高（官方规则文档在飞书，抓取被登录/防爬拦截，未能直接读到完整公式）。
- **任务集**：HuggingFace 的 32 个数据集 repo 覆盖 HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine（站点详情页有少量同义命名差异）。来源：[HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)，检索日期 2026-12-31。
- **规则/参赛手册链接**：挑战页给出飞书规则文档链接；实际抓取只返回空白/广告壳，说明完整评分细则目前并非公开可读，后续需向组委会确认。置信度：规则细节低，以下只依据可读的官网/README 与媒体事实。

### 1.2 榜单快照与头部方案

官方首页在 2026-12-31 检索时显示如下 UniBot-V1 榜单快照（注：独立的 leaderboard.html 抓取仍显示「即将发布 Coming Soon」，两者不一致，故榜单数值置信度记为中高，具体提交版本/权重未知）：

| 排名 | 模型/用户 | 平均成功率 | 步骤分 | 备注 |
|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | 官网详情页模型名写作 MolmoAct2 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | 可能为 WALL-OSS 系列，版本未知 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 世界动作模型路线 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | 详情页为 Spirit-v1.5 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 |  |
| 6 | PI / RoboReasoner | 22.8% | 30.6 |  |
| 7 | GigaBrain / xembody | 22.6% | 29.5 |  |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 |  |

来源：[官方首页](https://unibot.unitree.com/index.html)、[排行榜页](https://unibot.unitree.com/leaderboard.html)、[运行记录页](https://unibot.unitree.com/runs.html)，检索日期 2026-12-31。分任务 snippets 显示明显方差：MolmoAct 的 Arrange Test Tubes 28.9%/38.0，Spirit 的 Hang the Cup 9.0%/12.0，gr00t 的 Pack the Doll 22.0%/30.2；说明没有任何模型在全部任务上接近饱和，长尾任务和跨模型迁移仍是主要失分点。

头部方案的公开技术线索（用于判断瓶颈，不代表其在 UniBot 上的具体提交配置）：

- **MolmoAct2**：Molmo2-ER VLM 主干 + 离散自回归动作 + flow-matching 动作专家；用 10×10×128 的深度 token 做空间推理，支持自适应深度预测。论文强项在 LIBERO/真实 OOD，但 AI2 官方博客明确承认两点弱点：① 一次规划 10–30 步并整段执行，不在批次中途重规划，遇到意外（撞到障碍、物体被移动）不能及时调整，批次衔接也可能抖动；② 换平台（如人形/灵巧手）需要额外数据训练。来源：[MolmoAct2 论文](https://arxiv.org/abs/2605.02881)、[AI2 博客](https://allenai.org/blog/molmoact2)，检索日期 2026-12-31。
- **MolmoAct2 的 OOD 表**：在其自建扰动评测中，整体 50.69%，但空间变化只有 26.25%（光照 62.05、语言 60.35、干扰物 54.10）；说明「位置/空间泛化」是最硬的一类。来源同上。
- **WALL-OSS**：0.5 版以 Qwen2.5-VL-3B 为底座，加 Mixture-of-Transformers 动作专家、视觉对齐 RVQ 动作 tokenizer、flow matching；1.0 版改走 Qwen3.5 原生 VLA 预训练，宣称 312 个开放任务零样本 55.1%。其路线证明「动作 tokenizer + 大规模多模态预训练」有效，但也说明开放评测高分不等于在 UniBot 的 32 个 G1 桌面任务上高分（榜单 28.5%）。来源：[WALL-OSS-0.5 论文](https://arxiv.org/abs/2605.30877)、[WALL-OSS-1.0 博客](https://x2robot.com/blogs/wall-oss-1-en/)、[X-Tokenizer](https://arxiv.org/html/2606.14752)，检索日期 2026-12-31。
- **DreamZero**：14B 自回归视频扩散「World Action Model」，联合预测未来视频与动作，实时 7Hz；论文承认多数失败来自视频生成误差而非动作头，且模型/推理成本高。来源：[DreamZero 论文](https://arxiv.org/abs/2602.15922)、[项目页](https://dreamzero0.github.io/)，检索日期 2026-12-31。
- **Spirit-v1.5**：Qwen3-VL 主干 + DiT 头，RoboChallenge 上有成绩；其公开 runner 默认 action chunk 60，提示「长 chunk + 少量重规划」是当前主流。来源：[GitHub](https://github.com/Spirit-AI-Team/spirit-v1.5)，检索日期 2026-12-31。

### 1.3 数据集与接口事实（直接决定方案可行性）

- **数据**：官方口径 32,000 episodes / 169h；第三方按 `meta/info.json` 统计 33,276 episodes、约 811GB、640×480、30fps、LeRobot v3、AV1，头部双目 + 双腕共四路相机，带本体/末端位姿/动作。来源：[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)、[HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)，检索日期 2026-12-31。单个 repo 约 970–1,530 episodes，分布并非严格均匀；**没有公开的失败/恢复标注，也没有力/力矩、音频模态**。
- **提交接口**：提交一个 policy 类，暴露 `metadata`、`get_action(obs)`、`reset()`；metadata 自选 `control_space`（joint/ee）、`obs_delta_indices`、`image_resize`、`action_chunk_size`、token；观测只有四路 RGB、双臂关节/末端位姿/夹爪、lower_body、`observation.language`；动作为 `pivot`、双夹爪、双臂关节或末端位姿。来源：[GitHub README](https://github.com/unitreerobotics/unibot_submission)，检索日期 2026-12-31。
- **评测工程约束**：需暴露 N 个连续端口（8765 起），每端口独立 episode、状态隔离；共享推理后端要并发；组委会记录每步时延/波动与动作统计规律性，用于可信度评估。来源同上。**这直接否决「每步调用大 VLM / 每 episode 在线长程优化」的幻想，要求慢推理必须异步、缓存或离线化。**

### 1.4 事实对研究的四条硬约束

1. 评测是隐藏场景、远程真机、固定接口；不能依赖测试时知道任务 ID、不能改观测通道、不能加力觉/音频。
2. 32 个任务共享一个 policy；任务指令是单句自然语言；协调双手、长程多阶段、接触丰富任务占比高。
3. 训练数据干净、成功为主；测试恰恰是位置/干扰/背景/未见物品/人为干扰五类偏移，且步骤分说明「做一部分也有分」。
4. 榜首不到 30%，且头部方法差距只有 1–4 个百分点；小改进不足以翻盘，需要打中一个共同的结构性缺口。

---

## 2. 问题诊断：为什么榜首也只有 29.7%？

把公开事实与五类场景放在一起，我判断主要矛盾不是「VLM 不够大」，而是下面四个结构性缺口：

1. **对象身份/角色在四视角、遮挡、换手和干扰物之间不连续。** 任务如 Arrange Test Tubes、Color Arrangement、Fruit Sorting、Pack Doll、Organize Tools 都需要「认对目标实例、持续跟踪它、知道它现在在哪个角色（待抓/在左手/已放入）」。现有端到端 VLA 把四路图当全局 token 输入，没有显式的「对象槽位」；干扰物与同类物体一多，模型容易抓错、跟丢或重复抓。MolmoAct2 在干扰物场景的优势也是其最窄的优势之一（+5.8pp）。
2. **动作 chunk 内是开环的，缺进度/失败验证。** 头部模型普遍一次输出 10–60 步动作再重规划；MolmoAct2 官方承认批次中途不能反应。位置变化、人为干扰、滑脱、碰撞都发生在 chunk 中间；等下一次调用再改已经晚了。步骤分要求「尽量完成任务」，不会自我纠错就只能在长程任务上反复刷失败动作。
3. **长程任务缺结构化剧本与子目标状态。** 一句语言指令要推出多个阶段（抓→移→对准→插/放→松手），而行为克隆只学像素到动作的映射；没有显式子目标与谓词，就无法判断「当前做到哪了、是否该切换到恢复」。
4. **未见物体的接触动力学没有显式适配。** 新物体可能更重、更滑、易碎；动作 tokenizer/策略主要压缩运动几何与语义（FAST、X-Tokenizer 等），没有把「速度/节奏/夹爪开合/柔顺」作为独立可控的风格变量。另有一个被忽视的限制：接口只有位置目标与夹爪指令，**没有力矩/触觉反馈**，所以所谓「力控」只能通过视觉/本体间接近似，不能写成已有能力。

**结论：** 应该做一个「对象级、慢-快结合、带验证与重规划」的外挂层，而不是再训练一个更大的端到端 VLA。

---

## 3. 三个灵感词：从字面到可迁移机制

| 灵感词 | 字面直用的问题 | 可迁移机制 | 对应的研究假设 |
|---|---|---|---|
| 视觉语言模型 | 只把 VLM 换大：成本高、时延大；头部方案已经这么做，边际收益低 | VLM 做「慢导演/场记」：一次性把指令+场景解析成**结构化剧本**（角色、子目标、成功谓词、恢复提示），低频调用、离线蒸馏；不进入每步控制回路 | H1：显式剧本 + 可验证子目标能提升长程步骤分与失败恢复；且不阻塞实时性 |
| 语音合成 | 评测无音频输入/输出，字面 TTS 无得分路径 | TTS 的**内容/韵律/说话人解耦** → 动作的**内容/接触风格/本体**解耦；TTS 的**流式分块合成/前缀提交/交叠混合** → 动作 chunk 的异步流式调度 | H2：韵律条件能改善未见物体/易碎/重物场景；H3：流式前缀+平滑切换降低时延波动并提升连续性 |
| 角色一致性 | 评测里没有虚构角色；直接做人物/机器人外观一致性无意义 | 生成视频中的**身份保持** → 操作中的**对象-角色一致性**：同一实例跨四视角、跨时间、遮挡、左右手换手仍保持同一身份令牌与角色 | H4：显式角色令牌记忆可降低抓错对象、跟丢、重复抓，尤其在干扰物/未见物品/人为干扰下 |

---

## 4. 方案生成：CAST（Consistent Actor Scene Tokens）

**一句话：给现有 VLA 配一个「导演 + 演员记忆 + 场记 + 韵律渲染」的外挂。**

### 4.1 CAST 的四个组件

- **CS（Casting Script，VLM 导演剧本）**：episode 开始（或失败重规划时）用 VLM 把指令+首帧四视图解析为 JSON：演员表（target/receptacle/tool/obstacle，属性与参考视图）、按序子目标与成功谓词、接触风格先验、恢复提示。**离线可把 32 个任务的剧本模板先做好；运行时只需做场景绑定**，VLM 调用异步执行，首步先返回安全保持动作，避免时延尖峰。
- **AM（Actor Memory，角色一致令牌）**：每个对象一个持久槽位 `z_i = (身份嵌入, 3D 位姿/框, 角色/可供性, 可见性, 接触/换手状态, 不确定性)`；用 DINOv2/SAM2 + 多视角几何/三角化做关联，遮挡时用运动预测保活，重新出现时用身份嵌入重识别，左右手交接时转移接触状态。令牌作为额外 context 注入动作专家（cross-attention / LoRA adapter），不改接口。
- **CC（Consistency Critic，场记与 chunk 控制器）**：廉价几何检查（夹爪闭合但物体相对位姿还在动=滑脱；末端停滞=卡住；目标身份相似度骤降=抓错/换物；新出现的运动掩码=人为干扰）+ 低频 VLM 验证器判断子目标是否完成。发现异常就截断当前 chunk、在安全边界平滑混合到新规划；若无把握则回退到基座动作，不赌。
- **AR（Action Renderer，韵律与流式渲染）**：借鉴 TTS 把动作拆成 content（做什么/去哪）与 prosody（多快、多稳、夹爪开合节奏、左右手相位），本体 token 固定为 G1。用对象属性与检索到的参考 episode 生成 style code，通过 AdaLN/FiLM 注入动作专家；style dropout 保证可退回基座。流式端用「提交前缀 + 交叠混合」替代硬切 chunk。

### 4.2 为什么是差异化，而不是和头部硬碰硬

- 头部方案卷的是**基座规模/预训练数据/动作 tokenizer**；CAST 卷的是**对象级状态、子目标验证、chunk 内反应**，三者与具体基座正交，可直接叠加在 MolmoAct2/WALL-OSS 上。
- VLM 只做慢路径，避免与 WALL-OSS/DreamZero 的大模型推理争抢时延预算；CAT 只增加小模型（DINOv2-S 级）和轻量 token，不改变 7B 级主干的计算量级。
- 角色一致性正好对应评测最难的「干扰物/未见物品/人为干扰/遮挡换手」，TTS 的流式思想正好对应接口的「时延波动与动作规律性」审计，灵感不是装饰而是落到得分点。

### 4.3 本轮决策与修剪

- **P0（主攻）**：CS + AM + CC，合称 **CAST-Core**。先做「对象记忆 + 一致性触发重规划」，因为不需要新数据采集、不依赖力觉、对接口零侵入，且可以用公开数据和回放做离线消融。
- **P1（并行探索）**：AP 韵律适配器、ST 流式动作合成、多视角自监督训练、恢复技能库、检索式上下文先验。
- **P2/暂缓**：字面 TTS 音频、字面人物/外观一致性 LoRA、自研 14B 世界模型、每步 VLM、完整 CEPH 云边联邦/PHM（保留为工程备选）。
- **详细创新点清单（动机/差异/可行性/资源/步骤/风险）见产物区第 5 节，本轮已按优先级排序。**

---

## 5. 关键风险预判（先想失败）

1. **VLM 剧本幻觉/接地错误**：必须用开放词检测+几何三角化做 grounding，JSON schema 强校验，低置信时退回 32 个任务模板；VLM 不做最终动作决策。
2. **跟踪漂移/身份互换**：四视角几何 + 身份嵌入双门控；不确定性高时宁可重新检测，不盲目复用槽位；换手必须过 `h_i` 状态机。
3. **控制器抖动与可信度审计**：只在高置信事件触发，双阈值+滞回+平滑混合；动作保持确定性推理，避免随机离群值。
4. **韵律标签噪声**：接口没有力/力矩，style 只能从轨迹统计与 VLM 属性弱监督；必须可关闭、可回退，先做小规模 A/B。
5. **基座适配成本**：人形 G1 与本体的差距可能比算法更大；优先选开放权重、在真实机器人上强的基座，必要时先做 G1 数据 LoRA，不重训主干。
6. **统计显著性**：从 30% 提升 5pp 需要约 1,300 episodes/组才有 80% 功效；不能只看单次提交，应在离线代理上做配对检验，在线看分任务稳定性。

---

## 6. 下轮计划

1. 先做 **数据与接口审计**：从 32 个 HF repo 抽取四视角同步帧、语言指令、动作/夹爪/末端位姿，建立可离线复现的 episode replay；先跑通 MolmoAct2 或 WALL-OSS 的开源权重。
2. 实现 **AM 离线原型**：DINOv2 特征 + SAM2 掩码 + 头部双目深度 + 2D/3D 跟踪；在多视角同帧上训练身份对比学习；测「抓错对象/跟丢」指标。
3. 实现 **CS 的 32 个任务剧本模板** 和 **CC 的几何触发规则**；用回放 + 人工扰动（遮挡、移物、手入镜）验证触发精度与恢复。
4. 再做 **AP/ST** 的小规模消融；最后决定是否保留韵律模块。
5. 在线提交策略：每次只改一个模块，保留基座回退开关；记录所有失败类型，按五类场景汇总，而不是只追平均分数。

---

## 7. 来源（检索日期均为 2026-12-31）

- 官方：[首页](https://unibot.unitree.com/index.html) · [挑战页](https://unibot.unitree.com/challenges.html) · [排行榜](https://unibot.unitree.com/leaderboard.html) · [运行记录](https://unibot.unitree.com/runs.html)
- 提交接口：[unitreerobotics/unibot_submission](https://github.com/unitreerobotics/unibot_submission)（含 README.zh.md）
- 数据集：[HuggingFace 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [Kinetic Blocks 统计](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
- 五类场景/赛制报道：[搜狐](https://www.sohu.com/a/1048649291_122066678) · [智造在线](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html)
- 头部方案：[MolmoAct2 论文](https://arxiv.org/abs/2605.02881) · [AI2 博客](https://allenai.org/blog/molmoact2) · [WALL-OSS-0.5 论文](https://arxiv.org/abs/2605.30877) · [WALL-OSS-1.0 博客](https://x2robot.com/blogs/wall-oss-1-en/) · [X-Tokenizer](https://arxiv.org/html/2606.14752) · [DreamZero](https://arxiv.org/abs/2602.15922) · [Spirit-v1.5](https://github.com/Spirit-AI-Team/spirit-v1.5)
- 灵感机制参考：[TTS 韵律解耦/离散码本](https://arxiv.org/abs/2409.08664) · [MSR-Codec 多流解耦](https://arxiv.org/html/2509.13068v3) · [流式 TTS 低时延](https://arxiv.org/pdf/2604.12438)
<!-- IDEA:END -->