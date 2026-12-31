# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物区 · LUCID × CAST（UniBot-V1 新周期第 1 轮）

> 检索日期：2026-12-31。定位：**不改 UniBot 评测接口、不换任务专用模型、不从头训练大主干**，在一个基座 VLA 之上增加「共享子任务语言 + 轻量阶段路由 + 开放词汇对象槽位 + 事件触发重规划 + 共享服务」层。  
> 承接关系：上一轮 CAST-Core 的对象槽位与一致性场记保留为支撑；CS 升级为 LUCID-ISO/ASC/MLS，CC 升级为 LUCID-RTP/事件触发；AP 韵律降为 P2。详细论证见想法区。

---

## 0. 总体架构

```
离线（一次性 / 可并行，不在在线关键路径）
32 个 HF repo ──► ASC 自动子任务编译 ──► ISO 共享技能本体
                     │                        │
                     ├─ 每任务脚本 S_i        ├─ 成功谓词 φ_k
                     └─ 帧级技能标签 k_t      └─ 角色槽位/超时/失败模式
                              │
                              ▼
                MLS 多层级语言监督：[TASK] ℓ + [STEP] u_k
                              │
                     基座 VLA π_θ（冻结或 LoRA）
                              │
在线（每个端口独立 episode 状态）
ℓ ──► Normalizer / 32 任务模板检索 ──► S（缓存）；未知任务不阻塞，先用整句 ℓ 调基座
首帧 ──► CAST-AM 开放词汇对象槽位（GroundingDINO/SAM2 + DINOv2 + 双目 3D/Kalman）
  loop:
    RTP：显式谓词状态机 + 低置信时才调用小分类器 ──► 当前技能 k_t 与规范子任务句 u_k
    π_θ(o_t, [TASK] ℓ' [STEP] u_k) ──► 动作块 A_t
    CAST-CC：stall / slip / wrong-object / lost / human ──► 事件触发截断、平滑混合、恢复/回退
  共享服务：按 port 隔离状态、动态批处理、脚本/计划缓存、事件失效、p95 监控
```

**目标成本形态**：以公开头部 TabTabTab 的配置作参照（8 台机器人、每台 2 张 H20 给策略 + 1 张给 9B orchestrator，共 24 张 H20；策略约 1s/次），LUCID 的目标是**保留 2 张策略卡的基座，把每机器人 1 张 9B orchestrator 拿掉，换成共享的 0.3–1B 小路由/CPU + 显式谓词 + 缓存**。这是外推目标，不是已实测结果；若基座不同，绝对 GPU 数另行测量。

---

## 1. 符号与形式化

### 1.1 基础符号

- `ℓ`：评测接口给出的单句语言 `observation.language`；`ℓ'`：规范化后的任务指令（保留原句作为回退）。
- `o_t`：第 t 步观测（四路 RGB、双臂关节/末端位姿/夹爪、lower_body、pivot）；`a_t`：动作；`A_t`：长度为 `T_H` 的动作块，接口提交前 `T_a` 步。
- `K`：共享技能集合，`|K| = 15–20`；每个技能 `s_k = (name, roles, pre_k, post_k, timeout_k, failure_modes_k)`。
- `S_i = ((k_1,u_1,φ_1,roles_1,τ_1), …, (k_m,u_m,φ_m,roles_m,τ_m))`：任务 i 的脚本；`u_j` 是角色绑定后的规范子任务句，`φ_j` 是成功谓词。
- `k_t ∈ K`：第 t 步当前技能；`h_t`：阶段历史、谓词状态、连续稳定步数。
- `Z_t`：CAST-AM 的对象槽位集合；`z_i = (e_i, p_i, r_i, v_i, h_i, u_i)` 分别对应身份嵌入、3D 位姿、角色、可见性、接触/换手状态、不确定性。

### 1.2 决策分解与语言提示

\[
p(a_t \mid o_t, \ell, h_t) = \sum_{k \in K} p_\eta(k \mid o_t, \ell, h_t)\, p_\theta\bigl(a_t \mid o_t, \operatorname{prompt}(\ell,k)\bigr)
\]

其中：

\[
\operatorname{prompt}(\ell,k) = [\mathrm{TASK}]\,\ell\;[\mathrm{STEP}]\,u_k
\]

- `p_η`：由「显式谓词状态机 + 低置信时的小分类器」实现，**默认不调用 9B VLM**。
- `p_θ`：冻结或 LoRA 微调的基座 VLA；训练时用同样的 `[TASK] ℓ [STEP] u_k` 格式，并随机丢弃 `[STEP]` 或 `[TASK]`，让基座能退回整句。
- `u_k` 不能只是「pick up」这类空泛词；它要带角色槽位，例如「用左手抓取红色方块」「将绿色方块放到右侧托盘」。这和上一轮 CAST-AM 的角色槽位对接。

### 1.3 阶段推进与安全回退

记 `φ_k(o_{t-W:t})` 为技能 k 的成功谓词在最近 W 步的稳定值：

\[
\operatorname{advance}_t =
\mathbb{1}\bigl[
\phi_{k_t}(o_{t-W:t}) \land \operatorname{stable}(W) \land
\bigl(\operatorname{hard\_pred}_t \lor \hat p_\eta(k_t \mid o_t,\ell,h_t) \ge \tau_{\text{high}}\bigr)
\bigr]
\]

- **硬谓词优先**：夹爪闭合/释放、末端进入目标区域、物体位移/高度变化等几何证据可直接推进，不需要 VLM。
- **软证据门控**：遮挡、形变物体、接触不确定时，才调用小分类器；若最大概率 `< τ_low` 连续 L 步，则**冻结当前阶段**、保持/安全撤回，而不是乱跳阶段。
- **时间约束**：每个技能有 `τ_k` 超时；超时或 CC 事件触发时，优先进入恢复原语（重抓、退回、等待、home），否则回退基座整句模式。
- **回退开关**：任何阶段不确定、脚本解析失败、对象绑定失败都可以只发 `[TASK] ℓ`，由基座执行，不因附加层瘫痪。

### 1.4 成本目标（作为约束，不是事后口号）

\[
\min_{\eta,\ \text{serving}} \quad
\mathbb{E}[\text{GPU·秒/episode}] + \gamma\, p95(\text{get\_action})
\quad \text{s.t.}\quad
\text{success} \ge \text{base}
\]

优先优化「每机器人专属 GPU 数」和「小分类器/缓存是否足够」；模型规模、量化、step-distill 的收益必须在闭环中验证后再启用。

---

## 2. 关键算法与实现

### 2.1 ISO：共享指令-技能本体

建议先定 15–20 个技能，覆盖 32 个任务的大多数阶段，而不是给 32 个任务各写一套不可复用的流程：

| 技能组 | 规范技能 | 典型角色槽位 | 典型成功谓词 |
|---|---|---|---|
| 接近/抓取 | reach, grasp, lift, release | actor_hand, object | `grasp`: 夹爪闭合且物体随末端抬升；`release`: 夹爪张开且物体离开末端 |
| 搬运/放置 | move, place, handover | actor_hand, object, target | `place`: 物体在目标区域内且末端退出；`handover`: 左右手接触状态转移 |
| 推拉/形变 | push, pull, fold, stack | object, target, tool | `push/pull`: 物体相对桌面产生预期位移；`fold`: 关键点/轮廓达到折叠状态 |
| 开合/连接 | open, close, zip, unzip, insert, pull_out | object, target, tool | `zip`: 拉链闭合状态；`insert`: 插头/试管进入目标槽位；`pull_out`: 物体脱离容器 |
| 倒/等待 | pour, wait, retreat | tool/object, target | `pour`: 容器倾角与目标内物体增加；`wait`: 稳定无接触变化 W 步 |

**映射示例**：

- `ColorArrangement`：`3 × [reach → grasp → lift → move → place → release]`，角色顺序来自原句的 `red, green, yellow`。
- `PencilCase`：`open_zip → N × [reach → grasp → lift → move → place → release] → close_zip`。
- `SyringeWaterTransfer`：`reach → grasp → insert → pull → move → insert → push → release`。

**关键区别**：技能是共享本体，任务脚本由技能组合而成；32 个任务不再各自绑定一个私有 policy 或标签，指令改写只改角色/顺序/对象词，不改变技能集合。

### 2.2 ASC：从成功演示自动编译子任务脚本

**输入**：32 个 repo 的成功轨迹（state/action、夹爪、末端位姿、四路视频；无成功之外的恢复数据）。  
**输出**：每任务 `S_i`、帧级 `k_t` 标签、每段置信度、待人工审计列表。

```python
def compile_episode(ep, iso):
    events = detect_events(ep)
    # 夹爪开关、末端停顿/换向、物体位移/接触、目标容器状态变化
    segments = partition(ep, events)
    result = []
    for seg in segments:
        cand = map_segment_to_iso(seg, iso)
        # 先用规则/模板和轨迹特征；仅在低置信时调用离线 VLM
        if cand.confidence < 0.8:
            cand = offline_vlm_map(seg, iso, cand.top3)
        result.append(cand)
    script = build_script(result, ep.task)
    labels = align_labels_to_frames(ep, result)
    return script, labels, audit_queue(result)
```

- **事件检测优先**：夹爪开合、EE 停顿/反向、物体 3D 位移、双手接触转移比「逐帧问 VLM」便宜得多，也更可复现。
- **离线 VLM 只做低置信补救**：输出必须符合 ISO schema；失败则回退到规则/人工审计，不进入在线回路。
- **不合并重复阶段**：多个物体的 `pick→place` 必须保留为多个 step，才能支持长程步骤分和进度判断。
- **人工审计**：先选 8–12 个代表任务（ColorArrangement、PencilCase、ArrangeTestTubes、SyringeWaterTransfer、FoldTowel、HangCup、PackPhone、OrganizeTools 等），审 300–500 段，测边界 F1 和技能准确率；再扩到 32 任务。审计结果是后续小路由和 MLS 的上游质量闸门。

### 2.3 MLS：多层级语言监督

**样本**：`(o_t, a_t, ℓ, k_t, u_{k_t})`；`k_t` 来自 ASC + 人工审计，`u_k` 是绑定对象角色后的规范子任务句。

**提示格式**：训练与推理默认 `[TASK] ℓ' [STEP] u_k`。训练时做两类 dropout：

- 10–20% 丢弃 `[STEP]`，得到 `[TASK] ℓ'`，保障未知/低置信时整句回退可用；
- 更小比例丢弃 `[TASK]` 或只保留 `[STEP]`，避免模型只记住完整句子而不看当前阶段。

**指令增广**：

- 使用每个任务官方的 5 条同义指令做训练/评测切分；评测采用 **leave-one-paraphrase-out**（4 条训练、1 条留出）以及 LLM 生成的留出改写（3–5 条/任务，不能与官方 160 条混在一起）。
- 只做**任务保持**的改写与对象角色替换；不要用会改变目标的模板扩写。生成改写先人工/规则核验，避免标签噪声。
- 改写一致性正则可作为 P2：同一演示下不同改写应产生相近的阶段预测；没有可靠实现和消融前不强加。

**训练策略**：

- 优先冻结基座主干，加 LoRA/adapter 和轻量阶段头；先选 3–5 个任务 + 小规模基座验证，再决定是否扩到 32 任务。
- 失败/恢复数据不伪造；只用成功演示训练阶段预测，恢复由规则原语和 CC 处理。
- 保持动作头原有的动作损失（离散 CE 或 flow matching），总目标：

\[
\mathcal{L} = \mathcal{L}_{\text{action}} + \lambda_{\text{phase}}\,
\mathrm{CE}\bigl(p_\eta(\cdot\mid o_t,\ell,h_t), k_t\bigr)
\]

其中 `p_η` 的小分类器只在有帧级标签时训练；若无标签样本，可仅训练基座的 `p_θ`，路由器另行蒸馏。

### 2.4 RTP：谓词状态机 + 轻量阶段路由器

```python
class LUCIDPolicy:
    def reset(self, obs):
        self.script = None
        self.k = 0
        self.phase_history = []
        self.objects = None
        self.prev_cmd = None
        self.cache = None
        self.done = False

    def get_action(self, obs):
        if self.script is None:
            self.script = match_task_template(obs["observation.language"])
            if self.script is None:
                self.script = None
                fallback_future = async_resolve_script(obs)
            self.objects = init_am(obs, self.script)
            self.prev_cmd = None

        self.objects = update_am(self.objects, obs, self.script)
        step = self.script[self.k]
        hard = eval_predicate(step.phi, obs, self.objects, self.phase_history)

        if hard and stable(self.phase_history, W):
            self.advance()
        else:
            p = router_probability(obs, self.script, self.k, self.objects)
            if p.ready and p.conf >= tau_high:
                self.advance()
            elif p.conf < tau_low:
                self.freeze_or_hold()

        event = cc_check(obs, self.objects, step)
        if event is not None:
            self.handle_event(event)

        prompt = build_prompt(obs["observation.language"], self.script, self.k)
        # 若脚本未知/低置信，build_prompt 只返回 [TASK] 原句
        action = self.base.get_action(obs, prompt, objects=self.objects)
        action = validate_and_blend(action, self.prev_cmd, event)
        self.prev_cmd = action[0]
        return action[:self.T_a]
```

- `match_task_template`：32 个模板 + 指令嵌入检索/规则；只在 reset 时匹配一次，命中后缓存。
- `router_probability`：`0.3–1B` 语言/视觉小模型或冻结 CLIP + 时序卷积/GRU；只在硬谓词不足时运行，且共享服务、可量化。它是阶段分类器，不是第二个动作模型。
- **未知任务**：不在 `get_action` 里同步等待 9B VLM，也不返回死板 hold；直接用整句 `[TASK] ℓ` 让基座动作，后台异步解析，解析置信后才接管阶段提示。
- **阶段推进**：必须同时满足谓词/路由和 W 步稳定（滞回），避免夹爪附近抖动造成阶段来回切换；推进后设最小驻留时间。
- **失败回退**：超时、对象丢失、人为干扰、谓词长期不成立时，`handle_event` 只做安全截断/重抓/等待/回退；不在线更新权重。

### 2.5 CAST-AM v2：开放词汇对象槽位

- **角色抽取**：从原句抽取对象名词短语、目标容器、工具、颜色/数量/顺序；角色集合沿用 `{target, receptacle, tool, obstacle, distractor}`。
- **首帧接地**：GroundingDINO / SAM2（或同类开放词汇检测分割）得到候选 mask；将指令短语与检测结果匹配，低置信标为不确定。
- **跨视角/时序跟踪**：DINOv2 身份嵌入 + 头部双目/多视角几何得到 3D 位姿 + Kalman 预测；遮挡期间保留槽位，重现时用身份嵌入 + 几何重识别；左右手接触状态单独维护。
- **开放词汇补救**：首帧参考 crop 作为非参数视觉记忆（借鉴 VAP 思路），但只作为基座的视觉提示/槽位 context，不引入第二个动作策略。
- **注入方式**：优先采用轻量 cross-attention/LoRA adapter 的对象 token；若暂时不改基座，则用首帧参考图/高亮 mask 作为额外视觉提示，并保留纯基座回退。
- **运行频率**：检测 5–10Hz，跟踪每步；不每步调用大 VLM；目标/容器角色变化时事件触发重绑定。

### 2.6 CAST-CC 与 Frugal Serving

**CC（事件触发）**：

- 廉价检查：`stall`（末端长时间不动）、`slip`（夹爪闭合但物体相对位移）、`wrong_object`（身份/角色冲突）、`lost`（目标越出视野/槽位不确定）、`human`（新出现运动掩膜在机械臂/桌面附近）。
- 触发后：在当前 chunk 的 `j*` 处截断，与下一块做 B 步平滑混合；若身份冲突则重识别，若误抓/滑脱则恢复原语或回退基座。
- 双阈值 + 滞回 + 最小触发间隔；事件驱动，不每步跑大模型。

**Serving（成本控制层）**：

- **状态隔离**：episode 状态按端口/请求键隔离；`reset` 清空脚本、对象槽位、缓存和阶段历史，避免跨 episode 污染。
- **共享后端**：一个基座服务处理 N 个端口，动态批处理；小路由和模板匹配共享，不按机器人复制 9B orchestrator。
- **缓存**：缓存任务模板、prompt embedding、对象槽位、计划；仅当阶段/对象状态未变且未过期时复用计划，阶段切换/CC 事件立即失效。
- **时延**：脚本解析、首帧对象初始化尽量本地；未知任务异步解析；压测 N 端口并发，记录 p50/p95/p99。
- **加速开关**：FP8/量化/step-distill 只作为可验证开关，先在离线回放与单任务通道比较闭环动作误差，再决定是否默认启用；保留全精度回退。
- **可信度**：确定性推理、动作限幅、shape/dtype 校验、无在线随机探索；异常时回退基座。

---

## 3. 数据与接口契约（先钉死再训练）

### 3.1 已核实事实

| 项 | 事实 | 来源/置信度 |
|---|---|---|
| 任务与指令 | 32 个任务；每任务 `meta/tasks.parquet` 恰好 5 条同义英文指令，共 160 条 | 直接读取 HF 数据集；高 |
| 数据规模 | 33,276 episodes、18,282,246 frames、30fps（约 169.3h）；官方页面写 32,000/169h | HF `meta/info.json` 汇总；官方口径有差异但同量级 |
| 存储/格式 | 约 811GB、AV1、640×480、四路相机（第三方统计） | [Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)；中高 |
| 观测 | 四路 RGB、双臂关节/末端位姿/夹爪、lower_body、单句 `observation.language`；无测试任务 ID | [unibot_submission](https://github.com/unitreerobotics/unibot_submission)；高 |
| 动作 | joint 或 ee 二选一、双夹爪、pivot；动作块长度/缩放可配置 | 同上；以 metadata 与 README 为准 |
| 限制 | 无力/力矩、触觉、音频；数据只有成功示范，没有失败/恢复片段 | 同上；高 |
| 评测 | 每任务 10 次（5 类泛化各 2 次），单次 180s；单任务通道不计分；32 任务单模型 | 官方规则；高 |
| 并发 | N 个连续端口从 8765 起；共享后端需并发、端口状态隔离；审计时延与动作规律性 | 官方 README；高 |

### 3.2 必须显式实现的键映射

| 数据集键（待确认） | 提交接口键（README） | 风险 |
|---|---|---|
| `observation.images.head_stereo_left` | `cam_left_high` | 左右/上下方向、FOV、裁剪是否一致 |
| `observation.images.head_stereo_right` | `cam_right_high` | 同上；双目几何依赖顺序 |
| `observation.images.wrist_left` | `cam_left_wrist` | 腕部相机安装角/翻转 |
| `observation.images.wrist_right` | `cam_right_wrist` | 同上 |

上表仅是**候选映射**，不能靠命名想当然：需用同一帧图像配对检查左右方向、上下翻转、像素宽高比、FOV 和相机内参。将语言字段也定为契约：训练集 task_index/tasks.parquet 的 160 条指令到评测 `observation.language` 的映射必须可逆，评测时不得依赖任务 ID。TabTabTab 的公开复盘明确提到「serving 的 prompt 和相机布局与训练不同」导致过 0% 的严重问题；本项目的契约测试必须先于任何模型实验。

### 3.3 契约测试清单

1. `reset()` 后状态清空、脚本重新解析、缓存无残留；
2. 四路图键名、顺序、shape、dtype、归一化与提交接口一致；
3. 语言字段保留原始单句；规范化不改变对象角色/顺序；
4. 动作维度、夹爪范围、pivot、chunk 长度、时间戳对齐；动作限幅与 NaN 检查；
5. 两个以上并发端口同时调用不串状态；单端口异常不影响其他端口；
6. 记录每步 `get_action` 时延、动作统计与事件日志，供审计和复现。

---

## 4. 实验设计与判定门槛

以下数字是**预设实验门槛/假设**，不是已获得的结果。先在离线回放上筛，再进入在线提交。

### 4.1 离线评测

**切分**：

- 场景级切分，保留 10–15% episode/scene 验证；
- 指令：每个任务 5 条官方同义句做 leave-one-paraphrase-out；另生成 3–5 条任务保持的未见改写作为留出集，不能混入训练；
- OOD 代理：留出对象实例/类别、干扰物、背景变化、位置扰动、遮挡/手入镜；公开数据只有成功轨迹，因此失败/恢复评测来自基座 rollouts 和规则扰动，明确标注为代理，不冒充官方测试集。

**主指标**：任务成功率、步骤分（分 32 任务、五类场景）；反馈到基座/阶段接口的过程指标：

- 指令：任务模板 top-1、对象角色抽取 F1、改写留出与训练改写之间差距；
- 分段：边界 F1、技能分类准确率、每任务 step 序列准确率；
- 路由：next-skill top-1、step-completion F1/准确率、calibration ECE；
- 闭环：抓错对象率、目标丢失率、对象身份切换率、滑脱/卡住检测 AUROC 与延迟、恢复率；
- 系统：`get_action` p50/p95/p99、每 episode GPU·秒、缓存命中率、每机器人 GPU 数。

**基线与消融**（同基座、同数据、同推理预算）：

| 编号 | 配置 | 目的 |
|---|---|---|
| B0 | 基座 VLA + 整句官方指令 | 现有头部式基线 |
| B1 | B0 + 整句/子任务分层提示（oracle 阶段标签） | MLS 提示格式的上界 |
| B2 | B1 + 自动阶段标签（ASC） | 自动编译相对人工/标准标签的损失 |
| B3 | B2 + RTP（小路由 + 谓词） | 推理时去掉大 orchestrator 的损失与成本 |
| B4 | B3 + 计划缓存/共享服务 | 成本与时延收益 |
| B5 | B4 + CAST-AM 开放词汇槽位 | 未见物体/干扰物收益 |
| B6 | B5 + CC 事件触发 | chunk 内反应收益 |
| T1 | TabTabTab 式 9B orchestrator（若可调用/复现同类 7–9B VLM） | 阶段准确率/成本上界，不假定可复现其全系统 |
| A1 | 去掉 `[STEP]`、只给整句 | 证明分层提示贡献 |
| A2 | 打乱/置空阶段标签 | 排除标签泄漏或只靠更多 token |
| A3 | 只用谓词、不用小分类器；只用分类器、不用谓词 | 分解 RTP 两个来源的贡献 |
| A4 | 去掉对象槽位/首帧参考记忆 | 证明 AM 贡献 |
| A5 | 关闭缓存/共享后端，每机器人独立 | 证明成本收益不是靠更多算力 |

**统计**：官方 10 runs/task × 32 = 320 episodes；TabTabTab 公开复盘报告同一 checkpoint 约 17% 场景翻转，100 episodes 只能可靠检测约 11.5pp 差异，320 episodes 约 6.5pp。因此：
- 离线用配对 bootstrap/分层分析报告差值 95% CI，不只看均值；
- 在线单次提交不能证明 2–3pp 改进；预注册主指标，结合分任务/分场景稳定性与多次提交；
- 不在测试时在线学习、不按评测反馈调参。

### 4.2 可证伪假设与判定门槛

| 编号 | 假设 | 最低通过门槛（预设） | 证伪后的动作 |
|---|---|---|---|
| H1 | 共享 ISO + 规范化能缩小留出改写差距 | 留出改写的步骤分差距相对整句基线下降 ≥50%，且绝对差距 ≤5pp | 先检查模板/对象角色抽取，不加大模型 |
| H2 | MLS `[TASK]+[STEP]` 比整句提升长程步骤分 | 离线代理步骤分 ≥+3pp，长程（≥3 子目标）子集 ≥+5pp；短任务不退化 >1pp | 检查阶段标签质量；若仍无增益，放弃 MLS 主攻 |
| H3 | 小路由达到 9B orchestrator 大部分价值 | next-skill top-1 差 ≤3pp、step-completion 差 ≤5pp；路由 GPU·秒 ≤1/10；额外 p95 ≤50ms | 保留离线 VLM 教师，放宽到只路由低置信段或重做谓词 |
| H4 | 共享服务/缓存能降成本且不掉点 | 每机器人少 1 张 orchestrator GPU（或等量 GPU·秒），成功率非劣；并发 p95 不超过基座同配置的 120% | 回退缓存/共享，保留单机，不宣称成本收益 |
| H5 | 开放词汇 AM 对未见物体/干扰物有效 | 留出对象/干扰物子集成功率 ≥+2pp，或抓错/丢失率相对下降 ≥20% | 把 AM 降为只服务对象角色的辅助模块 |
| H6 | 同一接口能迁移到第二个基座 | 换基座后 H2 的增益方向一致 | 视为基座特调，缩小主张，不宣称通用层 |

**总体证伪**：若 B0→B6 在配对离线回放的总体成功率 95% CI 包含 0，且阶段/成本指标也无改进，则 LUCID 核心假设失败；下轮转向基座数据/动作 tokenizer/基座微调，而不是继续堆外挂。

### 4.3 里程碑（低置信估算）

1. **M0（1–2 天）**：契约测试 + `UniBotReplayEnv`；读取 32 个 repo 统计、相机关联、160 条指令清单；完成 B0 回放基线。
2. **M1（1–2 周）**：8–12 任务 ASC 事件分段 + 300–500 段人工审计；报告边界 F1/技能准确率；决定是否扩到 32 任务。
3. **M2（2–4 周）**：0.3–1B 路由蒸馏；与 9B teacher（若可得）比准确率/GPU·秒/延迟；基座 B0 vs B1/B2 的提示消融（先小任务子集）。
4. **M3（2–4 周）**：Serving 原型（状态隔离、缓存、并发压测）+ B3–B6 离线消融；按 H1–H5 决定保留模块。
5. **M4**：在线分阶段提交：先基座同配置 baseline → +MLS → +RTP/缓存 → +AM/CC；每次只改一个模块，保留回退开关；按 32 任务、五类场景汇总失败类型。

---

## 5. 创新点清单（本轮排序与修剪）

> 每个点都按「动机 / 与现有方案差异 / 技术可行性 / 资源 / 落地步骤 / 主要风险」给出；创新点不是论文标题，而是可被证伪的改动。

### L1（P0）ISO + ASC：共享技能本体与自动子任务编译

- **动机**：32 任务、每条指令有多阶段和对象角色；TabTabTab 公开复盘显示整句提示到 32 任务时明显退化（整句在 ColorArrangement 从未完成，子任务约完成 1/3；最终子任务版本到 1.00），但人工选/写子任务无法随任务规模扩展。
- **与现有方案差异**：不是给每个任务手写私有脚本，而是从 33,276 条成功演示中用夹爪/运动/位移事件自动编译到共享的 15–20 技能本体；VLM 只在离线低置信段补救。
- **技术可行性**：中高。事件特征在数据和接口中都存在（夹爪、EE、物体/视频），先做 8–12 任务可控；自动化不是 100%，故设人工审计闸门。
- **资源**：32 任务数据约 811GB，离线先抽样/降帧；离线 VLM 可用 1 张 A100/同级 GPU 或 API；人工审计 300–500 段；不需要在线大模型。
- **落地步骤**：定义 ISO schema → 实现事件检测与分段 → 规则/模板映射 → 低置信离线 VLM → 人工审计 → 生成 `S_i` 与帧标签 → 扩任务。
- **主要风险**：事件边界在遮挡/形变/双手协作中不稳；脚本过拟合数据顺序；低质量标签会污染 MLS/RTP。缓解：置信度、审计、多任务抽样、保留整句回退。

### L2（P0）MLS：多层级语言监督与改写鲁棒训练

- **动机**：指令改写差距是系统性的：Rephrase Before You Act 报告同一意图的不同说法可造成 π0.5 100% vs 2% 的差异，LIBERO-Para 在 7 个 VLA 上观察到 22–52pp 退化；S2 的子任务语言把真实任务子任务成功率从 54.2% 提到 79.0%。UniBot 每任务只有 5 条官方改写，不能被大 VLM 直接记住。
- **与现有方案差异**：训练时同时给 `[TASK] 整句` 和 `[STEP] 规范子任务`，做层级 dropout 和留出改写验证；不把「扩写同义句」当唯一手段，且阶段词表跨任务共享。
- **技术可行性**：高。只需改数据/提示接口和轻量 adapter；现有基座（若有语言条件）可承接；先选 3–5 任务验证，避免全量重训。
- **资源**：公开 160 条指令 + 受控生成改写；基座 LoRA/adapter 训练（视基座，数张 GPU 到小规模集群；不给未经验证的大预算）；ASC 标签。
- **落地步骤**：leave-one-paraphrase-out 评测 → 生成并核验留出改写 → 训练 B0/B1/B2 → 测长程步骤分和改写差距 → 若成立再扩 32 任务/加对象角色提示。
- **主要风险**：`[STEP]` 标签噪声或提示泄漏；模型只会复述阶段词而不改善动作；改写增广引入语义变化。缓解：人工审计、A2 置空实验、任务保持改写、动作闭环验证。

### L3（P0）RTP：谓词状态机 + 0.3–1B 小阶段路由器

- **动机**：9B orchestrator 每机器人一张 H20 是主要成本（TabTabTab 共 24 张 H20），且步骤完成判断早期只有 17%，说明阶段判断本身是瓶颈；但用显式谓词 + 小模型可能拿到大部分收益。
- **与现有方案差异**：头部方案把「下一步 + 是否完成」交给在线 9B VLM；本方案默认用夹爪/几何/物体状态谓词推进，只对不确定样本用小分类器；9B 只做离线教师或极端回退。
- **技术可行性**：高-中。谓词可用观测/跟踪直接算；小分类器用 ASC 标签训练；共享服务部署 0.3–1B 或 CLIP+GRU 可行。
- **资源**：共享小 GPU/CPU；ASC 标签；9B 教师仅离线（若可得）；无需每机器人独立 GPU。
- **落地步骤**：实现谓词库和状态机 → 不确定性门控 → 蒸馏小路由 → 与 B1/teacher 比 next-skill/step-completion → 加滞回和超时 → 共享部署 + 回退。
- **主要风险**：谓词覆盖不了形变/遮挡/接触阶段；小路由在未见对象上漂移；阶段抖动引发动作抖动。缓解：软硬结合、不确定性冻结、最小驻留、整句回退、闭环时延/动作审计。

### L4（P0/P1）Frugal Serving：共享后端、计划缓存与状态隔离

- **动机**：8 台机器人并行时每台 3 张 H20（2 策略 + 1 orchestrator）成本高；远程接口还审计时延波动和动作规律性，不能靠加机器堆算力。
- **与现有方案差异**：把脚本、prompt embedding、对象槽位和计划集中共享；仅在阶段/事件变化时失效；按端口隔离 episode 状态；把「省 GPU」作为与成功率并列的约束。
- **技术可行性**：高（工程改造）。README 已要求 N 连续端口、并发和状态隔离；缓存失效可用版本号和阶段事件保证。
- **资源**：现有策略后端 + 共享路由 + 监控；需并发压测环境；不需要新训练数据。
- **落地步骤**：实现 request-scoped state → 模板/计划缓存与失效 → 动态批处理 → 3+ 端口并发压测 → 量化/step-distill 单独 A/B → 审计日志。
- **主要风险**：缓存复用引发过期动作；并发串状态；动态批处理尾部时延；量化闭环退化。缓解：阶段/事件失效、端口隔离测试、p95 门限、保留全精度回退。

### L5（P1）CAST-AM v2：开放词汇对象槽位与首帧参考记忆

- **动机**：五类泛化中的未见物品、干扰物、人为干扰和遮挡换手都要求认对实例、跟踪并知道当前角色；上一轮 AM 仍有用，但纯训练内身份无法覆盖测试新对象。
- **与现有方案差异**：从「训练时学身份嵌入」升级为「首帧用指令名词短语做开放词汇接地 + DINOv2/3D/Kalman 跟踪 + 参考记忆 + 换手状态」；参考 VAP 的非参数视觉记忆，但只作为基座 context，不引入第二动作模型。
- **技术可行性**：中高。GroundingDINO/SAM2/DINOv2/双目几何均有现成实现；难点在遮挡、标定和额外时延，先按 5–10Hz 运行。
- **资源**：检测/分割/跟踪模型（GPU/CPU 混合）；少量存储；无需新采集对象类别；不新增策略动作头。
- **落地步骤**：角色短语解析 → 首帧检测/3D 位姿 → 跨视角关联 → 遮挡保活/重识别 → 接触/换手状态 → 注入提示或 adapter → 留出对象/干扰物评测。
- **主要风险**：检测误接地、遮挡漂移、相机标定误差、额外计算导致 p95 上升。缓解：多视角/几何校验、不确定性门控、仅在需要时启用、对象丢失可回退整句基座。

### L6（P1）CAST-CC：事件触发的 chunk 中断与恢复

- **动机**：基座一次规划并执行 10–60 步，位置变化、人为干扰、滑脱发生在 chunk 中间时无法及时响应；步骤分要求尽量挽救而不是等下一轮。
- **与现有方案差异**：不频繁调用大 VLM，而是用几何/运动/对象槽位廉价检查事件；触发后只截断当前 chunk 并平滑混合，按失败类型调用恢复原语。
- **技术可行性**：高。规则/阈值可在回放上先标定；与 RTP 共享谓词和对象状态。
- **资源**：回放数据、少量阈值标注、控制代码；无需新模型。
- **落地步骤**：实现 stall/slip/wrong/lost/human 检查 → 双阈值/滞回 → 截断/混合 → 恢复原语 → 离线误触发/恢复评测 → 在线 A/B。
- **主要风险**：误触发导致抖动或可信度问题；平滑过多延迟响应；人为干扰分类误报。缓解：双阈值、最小间隔、确定性、动作限幅、事件日志审计。

### L7（P2）AP 韵律适配器：TTS 内容/韵律解耦的延续

- **动机**：未见物体的重量/材质/易碎性可能要求不同的速度、夹爪节奏和双手相位；上一轮 TTS 灵感的残余假设。
- **与现有方案差异**：把动作内容与 style code 解耦，用参考轨迹检索和对象属性弱监督。
- **技术可行性**：中低。接口无力/力矩/触觉，韵律只能通过位置目标和夹爪曲线间接表达；公开证据不足以支持它解决未见物品。
- **资源**：轨迹统计、小 adapter、检索索引；需要小规模 A/B。
- **落地步骤**：先抽取速度/加速度/夹爪/相位统计 → 聚类/检索 → 小 adapter → 只在 OOD 子集验证 → 无效即删。
- **主要风险**：标签噪声和负迁移；与 RTP/MLS 争抢预算。本轮不投入，保留为以后可选分支。

### 本轮明确不做/降级

| 项目 | 处理 | 理由 |
|---|---|---|
| 在线每步大 VLM / 在线 LLM agent | 删除 | TabTabTab 的纯 LLM agent 因思考超过 180 秒被放弃；LUCID 只离线用 VLM |
| 按任务硬路由/每任务一模型 lookup | 删除为主方案，仅可作对照 | 规则要求单模型完成 32 任务，且对改写/未见物品脆弱 |
| 直接照搬人工手写子任务提示 | 不作为创新点 | 头部已验证，LUCID 的差异是自动编译 + 共享本体 + 去掉在线 9B |
| 仿真数据作为主训练来源 | 降为诊断/标签辅助 | TabTabTab 报告 sim mix 在仿真涨到约 80% 但未迁移到真机；不能把仿真收益当在线收益 |
| AP 韵律 | P2 | 无力/力矩，收益证据不足；先保 LUCID 主链 |
| 字面 TTS/角色外观 LoRA/从零训 14B WAM/CEPH 联邦/PHM | 继续搁置 | 与单机 API、180 秒和成本约束不匹配 |

---

## 6. 资源与成本核算（粗估，置信度中低；不把目标写成结果）

| 项 | LUCID 计划 | 对比/备注 |
|---|---|---|
| 数据 | 32 repo 约 811GB；先抽样/降帧；特征可离线提 | 33,276 episodes / 18.3M frames；不需要额外真机采集 |
| 离线分段 | 8–12 任务先用事件规则；低置信调用离线 VLM；人工审 300–500 段 | 目标是一套可复用的 ISO 标签，不是 32 套人工流程 |
| 离线训练 | 先 3–5 任务小规模 LoRA/提示 A/B；成立后才扩 32 任务 | TabTabTab 公布 32 任务 FLUX 训练 128k steps、8×H100 约 21 天、约 $6,700 spot；LUCID 要避免默认复制这笔成本 |
| 在线策略 | 基座 2 张 H20/机器人（沿用公开配置的参照） | 这是参照；若换小基座可更低，若更大基座需重测 |
| 在线路由 | 小路由共享（0.3–1B/CPU 或共享 GPU），不每机器人一张 9B | 目标相对参照配置 24→16 张 H20（8 机器人场景），并降低 orchestrator GPU·秒；待实测 |
| 时延 | 每次 `get_action` 记录 p50/p95；目标是把附加路由开销控制在 50ms 量级 | 不承诺基座本身的 1s 时延消失；延迟预算需按实际基座定 |
| 人工/工程 | 契约测试、错误分析、五类场景标注、并发压测 | 小团队主要成本；比全量重训便宜且可提前证伪 |

**成本判断**：最大的省法不是「换更小基座」而是**去掉每机器人专属的大 orchestrator GPU 并减少重复规划**；最大的风险则是自动分段/小路由质量不够，导致省了 GPU 却损失成功率。因此 H3/H4 必须在离线先过关，再谈部署。

---

## 7. 风险、合规与缓解

| 风险 | 触发条件 | 缓解/验证 |
|---|---|---|
| 规则合规 | 规则要求「一个模型完成 32 任务」，而本方案有基座 VLA + 小路由 + 检测器 | 把路由/检测定位为控制/感知模块，不改动作基座；**不混用多个动作策略**；向组委会确认多模块 pipeline 是否允许；保留 pure-base 回退 |
| 离线到在线差距 | 回放数据只有成功轨迹、相机标定/噪声不同 | 不把回放收益等同真机；先单任务/小规模在线提交；按五类场景归因 |
| 阶段标签噪声 | ASC 切分错误、形变物体边界模糊 | 人工审计、置信度、A2 置空实验；低置信回退整句 |
| 谓词/路由失准 | 遮挡、接触阶段、新物体、人为干扰 | 硬谓词 + 小模型 + 不确定性冻结；9B 仅离线教师；超时恢复/回退 |
| 跟踪漂移/对象绑定错误 | 相似干扰物、遮挡、左右手换手 | 多视角几何 + 身份嵌入 + 重识别 + 换手状态；首帧参考记忆；低置信重新检测 |
| 缓存 stale/chunk 抖动 | 阶段已变但缓存未失效；事件触发过频 | 阶段/事件立即失效、TTL、版本锁；双阈值+滞回+最小间隔；平滑混合；限幅 |
| 并发/可信度审计 | N 端口同时调用、动态批处理尖峰、动作不规则 | 端口状态隔离、压测、p95 预算、确定性推理、动作 shape/dtype/limit 校验、异常回退 |
| 统计功效不足 | 官方总样本 320，真实方差大（TabTabTab 报告约 17% 翻转） | 配对离线评测、预注册主指标、报告 CI 和分任务表；不追单次提交的小波动 |
| 预算失控 | 32 任务全量重训/在线 9B | 先 3–5 任务验证；使用 LoRA/adapter；**默认不在线调用 9B**；每个阶段设 GPU·秒门限 |
| 力/触觉缺失 | 精细插入、倒液、易碎物体 | 只用视觉/本体/夹爪粗近似；不宣称力控；对这类任务保留规则恢复/保守动作 |

---

## 8. 与上一轮 CAST 的关系：承接、升级与删除

| 旧轮组件 | 本轮处理 | 说明 |
|---|---|---|
| CAST-CS（VLM 导演剧本） | **升级为 LUCID-ISO/ASC/MLS** | 32 任务共享技能本体；脚本从演示自动编译；训练用 `[TASK]+[STEP]` 多层级提示，不再只靠在线 VLM 写 JSON |
| CAST-AM（对象角色令牌） | **保留并升级为开放词汇 v2** | 从训练内身份扩展到首帧接地/参考记忆/3D 跟踪；作为视觉/对象 context 注入，不作为第二动作策略 |
| CAST-CC（一致性场记 + chunk 中断） | **保留并接入 RTP** | 与显式谓词合并；事件触发，不每步跑 VLM |
| CAST-ST（流式/前缀/缓存） | **合并为 Frugal Serving** | 不再作为独立创新点，服务成本约束 |
| AP 韵律适配器 | **降为 P2** | 无力和力矩，本轮不投入；保留小规模验证选项 |
| 检索式技能先验 IR | P2 | 先做共享子任务本体；IR 需要额外索引且易错配 |
| 仿真回放主训练 | 降为诊断/标签辅助 | TabTabTab 报告 sim mix 未迁移真机；不可把仿真分数当在线增益 |
| 在线长期优化/在线大模型 | 删除 | 180 秒与并发成本约束；只保留离线编译、在线小路由/谓词 |
| CEPH 云边联邦/PHM/多机评测 | 继续搁置 | 比赛已提供统一评测；单队先做单机算法 |

**本轮押注的逻辑链**：头部公开复盘最强的可用信号是「子任务提示 + 阶段完成判断」，但造价是每机器人一张 9B GPU；LUCID 把「子任务语言」变成共享本体和自动编译，把「在线大 orchestrator」换成显式谓词 + 小路由 + 缓存，再用开放词汇 AM 补零样本对象。它同时对应三个灵感词，且可以被 B0→B6 的离线/在线消融证伪。

---

## 9. 下轮可直接执行的清单

1. **契约与回放**：实现 `UniBotReplayEnv`，按第 3.2 节的相机键逐帧配对验证（方向/FOV/裁剪）、语言字段映射、动作/夹爪/末端位姿对齐；通过 3.3 的 6 项契约测试。
2. **指令集**：导出 32×5=160 条官方指令；做 leave-one-paraphrase-out 与 3–5 条/任务的留出改写；先跑模板检索 + 角色抽取基线，报告 H1 的第一版结果。
3. **ASC 原型**：选 8–12 任务，实现夹爪/停顿/物体位移事件分段；人工审 300–500 段，报告边界 F1、技能准确率和审计一致性；低置信段保留。
4. **RTP 原型**：实现 15–20 技能谓词库；训练 0.3–1B/CLIP+GRU 路由；如能调用 9B 教师则离线对比 H3 指标，否则只报告小路由的成本/准确率并保留教师位。
5. **MLS 小验证**：在一个开放基座（先小规模/3–5 任务）比较 B0 整句 vs B1 `[TASK]+[STEP]`；在回放/单任务通道报告步骤分与改写差距；不先做 32 任务全量重训。
6. **Serving 原型**：实现按端口隔离、共享策略后端、脚本/计划缓存和事件失效；做 3+ 端口并发压测，测 p50/p95、GPU·秒、动作规律性。
7. **在线分阶段提交**：B0 baseline → +MLS → +RTP/缓存 → +AM/CC；每次一个模块，保留 `fallback_base_only` 开关；按 32 任务、五类场景、失败类型归档。
8. **决策闸门**：H1/H2 不过 → 转向基座/动作 tokenizer；H3/H4 不过 → 重新定位 LUCID 为离线/部分在线方案，不宣称去掉 9B；H5 不过 → AM 降级；在下一轮想法区只保留通过闸门的分支。

---

## 10. 来源与检索说明（检索日期均为 2026-12-31）

- 官方赛事与榜单：[首页](https://unibot.unitree.com/index.html) · [挑战页](https://unibot.unitree.com/challenges.html) · [排行榜](https://unibot.unitree.com/leaderboard.html) · [runs](https://unibot.unitree.com/runs.html)。直接抓取时直播页显示「Coming Soon」，缓存快照与 TabTabTab 自述均只作为方向性参照，不当作当前官方排名。
- 官方规则：[英文规则](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh) · [中文规则](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh) · [任务表（权限受限）](https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg)。规则抓取部分受限，关键协议以可读部分与 README 交叉核对。
- 提交接口：[unitreerobotics/unibot_submission](https://github.com/unitreerobotics/unibot_submission)（含中文 README、观测/动作/并发要求）。
- 数据：[HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [ColorArrangement repo](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement)（各 repo 的 `meta/tasks.parquet` 用于 160 条指令核查） · [Kinetic Blocks 统计](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)。
- 头部公开复盘：[TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)（自述 31.6%/52.1、FLUX 3 Action + Qwen3.5-9B、8 机器人/24 H20、训练与工程细节；为团队自述，非官方排名）。
- 指令泛化：[Rephrase Before You Act](https://arxiv.org/html/2610.10526v1) · [LIBERO-Para](https://aclanthology.org/2026.emnlp-main.101.pdf) · [S2: See Less, Specify More](https://arxiv.org/pdf/2606.02735) · [APT](https://arxiv.org/html/2606.12366) · [GSR](https://arxiv.org/html/2608.02497) · [合成指令增广](https://arxiv.org/html/2603.16044) · [paraphrase consensus 负面结果](https://arxiv.org/html/2610.19438v1)。
- 零样本/对象接地：[ZeroDex](https://arxiv.org/html/2606.19340v3) · [VAP](https://proceedings.mlr.press/v306/lee26ax.html) · [UniManip](https://arxiv.org/html/2602.13086v1)。
- 成本/模型：[FLUX 3 Action](https://bfl.ai/models/flux-3-action) · [HF 博客](https://huggingface.co/blog/black-forest-labs/flux-3-action) · [SGLang cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX-3-Action) · [VLA-HWBench](https://arxiv.org/html/2610.34717) · [QVLA](https://proceedings.iclr.cc/paper_files/paper/2026/file/fa064215307efaad75bebc7a2e3194a4-Paper-Conference.pdf) · [QuantVLA](https://openaccess.thecvf.com/content/CVPR2026/papers/Zhang_QuantVLA_Scale-Calibrated_Post-Training_Quantization_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf) · [VLAQuantBench](https://arxiv.org/html/2609.25376)。
- 基座参考：[MolmoAct2](https://arxiv.org/html/2605.02881) · [WALL-OSS-1.0](https://x2robot.com/blogs/wall-oss-1) · [DreamZero](https://arxiv.org/abs/2602.15922)。
- 社区低成本对照：[muscle-memory](https://github.com/palontologist/unibot-muscle-memory)。

**检索结论的置信度声明**：规则/接口/数据计数为直接读取官方文档或 HF 元数据，置信度高；榜单当前状态受 Coming Soon 限制，置信度中；TabTabTab 数字为其自述，未经官方复核，置信度中；训练成本/时延等按公开复盘转引并标注为外推，不能当作 LUCID 已实现结果。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 新周期第 1 轮（灵感词：指令泛化 / 成本控制 / 零样本泛化）

> 检索日期：2026-12-31。**先消歧**：检索确认用户所指是宇树科技「UniBot 世界挑战赛」（unibot.unitree.com），基于 Unitree G1 人形平台、32 项桌面任务、五类泛化场景，不是通用聊天机器人/教育机器人。  
> 本轮承接上一轮 CAST（对象角色一致性、剧本验证、chunk 内反应），但做一次**明确的重心转移**：上一轮把主攻放在「对象令牌 + 场记」；本轮检索到的最强公开复盘把最大增益之一放在「**子任务提示（subtask prompt）+ 9B orchestrator**」，但代价是每机器人约 3 张 H20（8 机器人共 24 张 H20）。这直接命中本轮三个灵感词：指令泛化、成本控制、零样本泛化。  
> 因此本轮不是推倒重来，而是把 CAST-CS 升级为 **LUCID（Language-Unified Cost-aware Instruction Decomposition）**：用「共享的规范子任务语言」把整句指令离线编译，在线用极轻量的阶段路由器 + 显式成功谓词替代重型 orchestrator；AM/CC 保留为对象与异常处理底座。

## 0. 一句话判断

**最值得押注：LUCID——离线把 32 个任务的整句指令和成功演示编译成共享「子任务语言 + 成功谓词」脚本，训练时用「[TASK] 整句 + [STEP] 子任务」多层级语言监督，推理时用 CPU/小模型级阶段路由器、显式谓词状态机和计划缓存，替掉每机器人一张 GPU 的 9B orchestrator；再用开放词汇对象槽位补未见物品。它同时打指令泛化（共享技能词表/改写鲁棒）、成本控制（共享小路由、缓存、少 VLM）和零样本泛化（技能组合 + 开放词汇对象接地）。**

---

## 1. 检索核实（先查后想）

### 1.1 规则与评测协议（已核实）

- 官方规则（英文/中文版）明确：**32 个任务、通才模型赛道要求一个模型完成全部 32 项**；单任务测试通道**不计分**；排行榜先按 32 任务总平均成功率、再按总平均步骤分、再按提交时间排序。来源：[英文规则](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)、[中文规则](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)，检索日期 2026-12-31。
- 每个任务独立执行 **10 次**，包含五类泛化（位置、干扰物、桌面背景、未见物品、人为干扰），**每类各 2 次**；单次最长 **180 秒**，超时记失败并按执行情况计步骤分。来源：[中文规则](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)，检索日期 2026-12-31。
- 提交是自部署的 observation→action 服务：实现 `metadata / get_action(obs) / reset()`，在 **N 个连续端口（8765 起）**暴露，N 与测试机器人数一致；平台不托管算力；会记录每步时延/波动与动作统计规律性用于可信度评估。来源：[unibot_submission README](https://github.com/unitreerobotics/unibot_submission)，检索日期 2026-12-31。
- 观测只有四路 RGB、双臂关节/末端位姿/夹爪、lower_body、单句 `observation.language`；动作是 joint 或 ee 二选一、双夹爪、pivot。**没有力/力矩、触觉、音频，也没有测试任务 ID。** 来源同上，检索日期 2026-12-31。

### 1.2 榜单与头部公开复盘（谨慎核实）

- 直接抓取 [官方首页](https://unibot.unitree.com/index.html)、[排行榜页](https://unibot.unitree.com/leaderboard.html)、[runs 页](https://unibot.unitree.com/runs.html) 时，页面显示「即将发布 / Coming Soon」；但搜索索引缓存仍可见上一轮记录的条目：MolmoAct/DexHacker 29.7%/39.0、WALLOSS/Generalist Robotics 28.5%/38.9、DreamZero/World Model Lab 27.9%/37.9。**因此上一轮快照不是空穴来风，但当前无法在官方页面复核，具体提交配置/版本未知。** 检索日期 2026-12-31。
- 目前最可读的头部公开复盘是 TabTabTab 于 2026-12-18 发布的博客：其自述在 2026-10-23 的官方真机评测中拿到 **31.6% 平均成功率、52.1 平均步骤分**，8 台 G1 并行 4 小时；32 项任务中 19 项至少成功一次，其余 13 项取最好 partial run。来源：[TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)，检索日期 2026-12-31。**注意：这是团队自述，具体 run 数是否与官方 10-run 协议一致未能核实；只能作为方向性头部参照，不能当作官方榜单。** 结合缓存快照，可以稳健地说：**公开头部仍大约在 30% 成功率量级，远未饱和。**
- 上一轮对 MolmoAct2/WALL-OSS 论文的引用仍可作为「基座候选」证据，但「它们在 UniBot 的具体提交配置」本轮无法核实，不应当作已确认事实。头部复盘中真正有操作细节的是 TabTabTab 的 **FLUX 3 Action（WAM）+ Qwen3.5-9B LoRA orchestrator**。

### 1.3 数据与接口审计（本轮直接统计）

- 对 32 个 HuggingFace repo 的 `meta/info.json` 直接汇总：**33,276 episodes、18,282,246 frames、30fps（约 169.3 小时）**；每任务 969–1,533 episodes（ColorArrangement 最多 1,533；多数约 1,000–1,070）；official 页面写 32,000/169h，差异是口径/四舍五入。来源：[HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[单个 repo](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement)，检索日期 2026-12-31。第三方统计约 811GB、AV1、640×480、四路相机。来源：[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)，检索日期 2026-12-31。
- **指令**：逐任务读取 `meta/tasks.parquet`，32 个任务**每个恰好 5 条同义英文指令**，共 160 条；例如 ColorArrangement 的 5 条是「Arrange the blocks from right to left in the order: red, green, yellow.」及其改写；PencilCase 是「Open the pencil case zipper, place all stationery items into the pencil case, and close the zipper.」及改写。来源：各 repo 的 `meta/tasks.parquet`（如 [ColorArrangement](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement)），检索日期 2026-12-31。
- **键名不一致**：数据集用 `observation.images.head_stereo_left/right`、`wrist_left/right`；提交接口用 `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`。训练/部署的键映射、相机顺序、分辨率/裁剪必须写成契约并端到端校验；TabTabTab 就因「serving 的 prompt 和相机布局与训练不同」等一串小 bug 导致所有策略在仿真里 0%。来源：[数据集卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement)、[提交 README](https://github.com/unitreerobotics/unibot_submission)、[TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)，检索日期 2026-12-31。
- **数据只有成功示范**，没有失败/恢复片段、没有力/触觉；数据键与提交接口基本对得上（双臂 7 维、夹爪、末端位姿、lower_body、pivot），但相机键名和语言字段（数据里是 task_index/tasks.parquet，评测里是 `observation.language`）需要显式映射。

### 1.4 头部复盘里最值得学的四件事（TabTabTab，检索日期 2026-12-31）

1. **子任务提示显著优于整句任务提示**：10 任务时整句提示与子任务提示相当或更好；到 32 任务时，整句提示策略「从未完成 ColorArrangement」，子任务提示策略完成约 1/3；FLUX 的一个 10 任务 run 中，子任务提示 3,000 步后进度 0.50，整句提示只有 0.08；最终 32 任务 FLUX + 子任务提示在 ColorArrangement 上达到 1.00。来源：[TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)。
2. **慢思考不能进在线回路，但可以做成一个慢 orchestrator**：他们用 **Qwen3.5-9B + LoRA**，每 16 个 control tick（约 0.5 秒）看一次相机，决定下一步；最终选对下一步 93.7%，步骤完成判断从早期 17% 提到 90%。更早的纯 LLM agent 方案因思考时间超过 3 分钟而放弃。来源同上。
3. **成本非常高且可压缩**：8 台机器人，每台 2 张 H20 给策略 + 1 张给 orchestrator，**共 24 张 H20**；策略一次调用端到端约 1 秒。训练 32 任务 FLUX 用了 128,000 步、8×H100 约 21 天、约 $6,700 spot 成本（提交 81,000 步 checkpoint）；数据 18.3M frames/667GB。FLUX 每次规划 32 步（约 1 秒），但服务端只返回 16 步，让机器人每 0.5 秒问一次；FLUX 实际每两次请求才跑一次，其余用缓存计划。来源同上。
4. **真实世界的噪声/工程坑比模型大**：同一 checkpoint 同一场景重跑，约 17% 的场景会在成功/失败间翻转；100 episodes/策略只能可靠检测约 11.5pp 的差距（320 episodes 约 6.5pp）。仿真数据 mix 进训练在仿真里涨到约 80%，但**没有迁移到真机**，最终只用真实数据。真实 G1 会对命令做 4-tap 滑动平均；策略指令抖动 61–69% 反向，机器人仍能平滑执行约 97% 净运动。相机/FOV 不匹配会让策略「几乎不可用」。来源同上。

### 1.5 外部研究证据（检索日期 2026-12-31）

- **指令脆性**：Rephrase Before You Act 报告 π0.5 对「switch on the stove」与「switch on the hot plate」可差到 100% vs 2%；他们用 LLM 蒸馏出 10–20 条改写规则，在部署时只改写一次指令，不重训模型，使冻结 π0 在 12 个留出任务上相对提升 16–27%，且对未见任务/指令零样本。来源：[论文](https://arxiv.org/html/2610.10526v1)、[项目页](https://sttawm.github.io/rephrase-before-you-act)。
- **改写退化是系统性的**：LIBERO-Para 在 7 个 VLA 配置（0.6B–7.5B）上观察到 22–52pp 下降，80–96% 失败来自规划层轨迹分叉而非执行错误，主因是对象级词汇替换。来源：[EMNLP 2026](https://aclanthology.org/2026.emnlp-main.101.pdf)。
- **子任务语言是有效抓手**：S2（See Less, Specify More）保留原指令作为高层目标，同时把每条轨迹重标注成轨迹级/子任务级语言，并在 8 个真实机器人任务上把子任务成功率从 π0.5 的 54.2% 提到 79.0%。来源：[论文](https://arxiv.org/pdf/2606.02735)。
- **训练侧的指令泛化**：APT 把策略分解成「语言无关的视觉-动作先验」+「语言条件似然」，先做动作专家预训练再注入语言，提升未见指令和组合任务；GSR 用规范示范做 grounded semantic re-binding，在 LIBERO-Para 上最多 +44.6%。来源：[APT](https://arxiv.org/html/2606.12366)、[GSR](https://arxiv.org/html/2608.02497)。合成指令增广 + LoRA 也有效，但仅靠改写增广可能不够。来源：[合成增广](https://arxiv.org/html/2603.16044)、[负面结果：paraphrase consensus](https://arxiv.org/html/2610.19438v1)。
- **零样本对象**：ZeroDex 用 VLM 任务分解 + 多视角 3D 接地 + 可复用原子技能，无需示范即可在新场景/未见物体/工具使用上超过用 100 条示范微调的 VLA，并靠执行验证与重规划从中间失败恢复；VAP 用参考图像作为非参数视觉记忆、开放词汇检测 + 嵌入匹配，让冻结 VLA 操作训练中没见过的个人物品。来源：[ZeroDex](https://arxiv.org/html/2606.19340v3)、[VAP](https://proceedings.mlr.press/v306/lee26ax.html)。
- **成本/量化**：FLUX 3 Action 是 7B 扩散 Transformer 的 WAM，另需冻结 Qwen3-VL-4B 文本编码器和视频 VAE；官方称 open-weight；SGLang 文档给出 4-step 在 H200 约 0.41s、step-distilled 约 0.09s、RTX 5090 约 1.14s/0.18s，并有 FP8 变体。来源：[BFL](https://bfl.ai/models/flux-3-action)、[HF 博客](https://huggingface.co/blog/black-forest-labs/flux-3-action)、[SGLang cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX-3-Action)。VLA-HWBench 测得 Jetson Thor 上 19 个 VLA 配置延迟从 77ms 到 6.3s；QVLA/QuantVLA 报告位宽压缩可省约 70–71% 显存并基本保性能；但 VLAQuantBench 提醒量化在闭环里可能变慢。来源：[VLA-HWBench](https://arxiv.org/html/2610.34717)、[QVLA](https://proceedings.iclr.cc/paper_files/paper/2026/file/fa064215307efaad75bebc7a2e3194a4-Paper-Conference.pdf)、[QuantVLA](https://openaccess.thecvf.com/content/CVPR2026/papers/Zhang_QuantVLA_Scale-Calibrated_Post-Training_Quantization_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf)、[VLAQuantBench](https://arxiv.org/html/2609.25376)。

---

## 2. 诊断：为什么头部只有约 30%？

把公开事实和五类场景放在一起，我判断当前主要矛盾不是「VLM 不够大」，而是四个结构性缺口：

1. **整句指令把「计划」和「控制」绑在一起。** 32 个任务共享大量技能（reach/grasp/lift/move/place/open/zip/pour…），但整句指令要求策略同时解码任务、对象角色、顺序和当前阶段。TabTabTab 的 32 任务实验表明：任务一多，整句提示反而变成负担；拆成共享子任务提示后，同样数据明显更好。**这是指令泛化问题，不是语言模型规模问题。**
2. **把阶段判断外包给 9B VLM 太贵，而且步骤完成判断本身就是瓶颈。** TabTabTab 的 orchestrator 选下一步 93.7%，但早期只有 17% 能判断「这一步做完了」；机器人会保持完成姿态超过一分钟。最终版本把完成判断做到 90%，同时每机器人 1 张 H20。**这是成本控制问题，也是阶段/谓词问题。**
3. **零样本对象仍依赖外观记忆。** 未见物品、干扰物、背景变化、人为移动都要求「认对对象、跟踪对象、知道它当前角色」；端到端 VLA 没有显式对象槽位。上一轮 AM 的方向仍对，但需要接入开放词汇检测/参考记忆/可操作的 3D 接地，而不是只做训练内的身份对比。
4. **迭代成本太高，导致实验噪声吃掉小改进。** 32 任务训练约 $6,700、8×H100 21 天；服务 8 机器人 24 张 H20；同一策略 17% 场景翻转。对小团队来说，不可能靠大量试错；必须把「成本」当作一等约束，用离线小评测筛掉大改进，再上真机。

**上一轮 CAST 仍然成立的部分**：对象身份/角色、子目标谓词、chunk 中断在五类泛化里仍有用；但本轮应把它们从「主攻」降为「支撑」——因为最可核实的头部证据显示，**指令分层和 orchestrator 的步骤判断**是更直接、更便宜的杠杆；对象槽位则用开放词汇方法接入。

---

## 3. 三个灵感词：从字面到可迁移机制

| 灵感词 | 字面直用的问题 | 可迁移机制 | 对应假设 |
|---|---|---|---|
| 指令泛化 | 再堆一个更大的 VLM / 再扩写同义句；成本高，且 LIBERO-Para 显示单纯扩写不够 | 把整句指令**因子化**成「任务脚本 + 共享子任务本体 + 对象角色」；训练时多层级语言监督（整句/子任务/对象），部署时把指令规范化一次；阶段路由器只处理「当前做哪一步」 | H1：共享子任务语言 + 改写规范化能显著缩小留出改写差距；H2：`[TASK]+[STEP]` 多层级监督提升长程步骤分 |
| 成本控制 | 只换小模型/硬量化；可能掉点，且服务 N 端口仍然贵 | **成本感知的推理分配**：离线大模型编译、在线 CPU/小模型路由；显式谓词优先，VLM 只在低置信时异步调用；共享后端、动态批处理、计划缓存、按阶段/事件失效；step-distilled/FP8 只在闭环验证后启用 | H3：tiny router 达到 9B orchestrator 的大部分阶段准确率，同时把 orchestrator GPU 降到 0–1 张共享卡；H4：共享缓存 + 阶段触发重规划降低 GPU 数和 p95 时延 |
| 零样本泛化 | 再采更多物体数据；成本无限且测试对象未知 | 共享技能组合覆盖未见指令/任务变体；**开放词汇对象槽位 + 首帧参考记忆 + 多视角 3D 接地 + 可供性抓取点**；用成功谓词做执行验证与恢复 | H5：开放词汇对象槽位提升未见物品/干扰物子集；H6：共享子任务本体让跨任务技能迁移不依赖任务 ID |

---

## 4. 方案：CAST × LUCID

**一句话：把「整句任务」当计划，把「规范子任务」当控制命令；用离线编译替代在线慢思考，用显式谓词替代大部分 VLM 判断。**

### 4.1 LUCID 四个组件

- **ISO（Instruction-Skill Ontology，共享指令-技能本体）**：定义 15–20 个规范技能（reach、grasp、lift、move、place、release、open、close、push、pull、zip、unzip、pour、fold、stack、handover、wait/retreat 等），每个技能带角色槽位（actor hand、object、target、tool）、成功谓词、超时和典型失败模式。32 个任务不再各自一个标签，而是共享这些技能的组合。例：ColorArrangement = 3 × [reach→grasp→lift→move→place→release]；PencilCase = open_zipper → N × [reach→grasp→lift→move→place→release] → close_zipper；SyringeWaterTransfer = grasp→insert→pull→move→insert→push→release。
- **ASC（Automatic Subtask Compiler，自动子任务编译）**：从成功演示的 state/action 中检测夹爪开合、末端停顿/换向、物体位移/接触；把轨迹切成阶段；用离线 VLM/规则把每个阶段映射到 ISO 技能和对象角色；生成每个任务的脚本 `S = ((k_1, φ_1), …, (k_m, φ_m))` 和每帧的子任务标签。**只在离线运行，不在在线关键路径。**
- **MLS（Multi-Level Supervision，多层级语言监督）**：训练基座 VLA 时，输入不是单一整句，而是 `[TASK] {原句} [STEP] {子任务规范句}`；随机 drop `[STEP]` 或 `[TASK]` 做鲁棒性；用 160 条官方指令 + LLM 生成改写 + 对象角色替换做增广；可选加「改写一致性」辅助损失（同一演示的多种说法应给相近动作/阶段）。推理时默认带 `[TASK]+[STEP]`，低置信/歧义时回退整句。
- **RTP（Runtime Tiny Phase Router，运行时轻量阶段路由）**：每个 episode 先解析任务（32 个模板 + 嵌入检索/规则；未知时异步 VLM，仅一次）；每步先查显式谓词和夹爪/末端状态机；只有谓词不确定时才调用一个 0.3–1B 的小分类器（或冻结 CLIP + GRU）判断当前技能；**默认不调用 9B VLM**。阶段只有在「谓词成立 + 连续 W 步稳定 + 分类器同意/高置信」时才推进；人为干扰/低置信时冻结阶段、等待或回退。

**保留并接入的 CAST 组件**：
- **CAST-AM（对象槽位）**：现在升级为开放词汇版本：首帧用指令中的名词短语 + GroundingDINO/SAM2 绑定对象槽位；DINOv2 身份嵌入 + 头部双目/多视角 3D 位姿 + Kalman 跟踪；遮挡保活、重识别、左右手换手状态。对未见物品，用「首帧参考记忆」和开放词汇检测，不依赖训练类别。可选用 VAP 式视觉提示（把对象高亮/写入提示）帮助冻结 VLA。
- **CAST-CC（一致性场记）**：保留 stall/slip/wrong-object/lost/human 检查；但现在与 RTP 的谓词状态机合并，触发时只截断当前 chunk、平滑混合、重规划；事件驱动，不每步跑大模型。
- **Frugal Serving（成本控制层）**：共享后端、计划缓存、阶段/事件失效、动态批处理、每端口状态隔离；量化/step-distill 作为可验证的加速选项。

### 4.2 形式化

\[
p(a_t \mid o_t, \ell) = \sum_{k \in K} p_\eta(k \mid o_t, \ell, h_t)\, p_\theta(a_t \mid o_t, \mathrm{prompt}(\ell, k))
\]

- \(k\)：当前规范技能；\(h_t\)：阶段历史与谓词状态；
- \(p_\eta\) 由「显式谓词状态机 + 小分类器」实现；\(p_\theta\) 是冻结/微调的基座 VLA；
- \(\mathrm{prompt}(\ell,k) = [\mathrm{TASK}]\,\ell\;[\mathrm{STEP}]\,u_k\)，其中 \(u_k\) 是带对象角色的规范子任务句；
- 训练目标：
\[
\mathcal{L} = \mathbb{E}_{(o,a,\ell,k)\sim D}\left[-\log p_\theta(a \mid o, \mathrm{prompt}(\ell,k)) + \lambda_{\text{phase}} \mathrm{CE}(p_\eta(\cdot|o,\ell,h), k)\right]
\]
- 阶段推进：\(\text{advance}_k = \mathbb{1}[\phi_k(o_{t-W:t}) \land \text{stable}(W) \land \hat p_\eta(k)\ge \tau]\)；不满足则保持当前步或回退基座。

### 4.3 为什么这不是「再做一个大模型」

- **基座无关**：LUCID 主要改的是语言/阶段接口和少量 adapter；可叠在 FLUX 3 Action、MolmoAct2、WALL-OSS 或更小 VLA 上。它的增益来自「把学习问题拆小」，不是靠更大参数。
- **在线成本低**：最大的一笔省法是去掉每机器人一张 9B orchestrator GPU，改为共享小模型/CPU + 谓词；VLM 只在离线编译或极低置信时出现。
- **零样本有落点**：共享技能本体让未见指令/任务变体可组合；开放词汇对象槽位让未见物品可接地；两者都能用成功谓词验证，不靠幻觉。
- **与头部方法差异化**：头部公开复盘是「FLUX + 9B orchestrator + 手选/手写子任务」；LUCID 是「自动从演示编译共享子任务脚本 + 小路由 + 谓词状态机 + 计划缓存」。如果他们证明子任务提示有效，我们就把这一步自动化、便宜化、可解释化。

---

## 5. 本轮修剪结论（迭代，不推翻）

**升级/主攻**
- CAST-CS → **LUCID-ISO/ASC/MLS**：从「VLM 写剧本模板」升级为「32 任务共享技能本体 + 自动分段 + 多层级语言监督」。
- CAST-CC → **LUCID-RTP**：从「VLM 低频验证」升级为「显式谓词 + 小分类器 + 共享小路由」。
- CAST-ST → **Frugal Serving**：流式/前缀/缓存保留，但不再当作独立创新，合并进成本控制。

**保留（支撑）**
- CAST-AM：保留，但改为开放词汇对象槽位 + 首帧参考记忆 + 3D 几何；优先服务未见物品/干扰物/人为干扰。
- 失败恢复原语（重抓、退回、等待、home）：保留为规则回退，不伪造恢复数据。

**降级/暂缓**
- AP 韵律适配器：**降为 P2/暂缓**。本轮没有力/触觉，韵律只是速度/夹爪曲线；公开证据不足以说明它能补未见物体，且增加 adapter 成本。上轮的 TTS 灵感保留在思想库，不投入本轮。
- 检索式技能先验（IR）：降为 P2；先把共享子任务脚本做好。
- 仿真回放作为主训练数据：**降级为诊断/阶段标签辅助**。TabTabTab 明确报告 sim 混合训练没迁移到真机，不能把仿真收益当在线收益。
- APT/GSR 式动作专家预训练：P2 研究项；若基座训练预算足够再做。

**删除/本轮不碰**
- 在线每步大 VLM、在线 LLM agent：TabTabTab 的纯 LLM agent 因思考超过 180 秒被放弃；我们只保留离线 LLM 编译。
- 按任务硬路由/每任务一个模型的 lookup（如社区 32 任务 + 短语路由的廉价方案）：规则上「单模型完成 32 任务」有合规风险，且对改写/未见物品极脆；只作为低成本对照基线，不作为主方案。
- 字面 TTS 语音、角色外观 LoRA、从零训 14B WAM、CEPH 云边联邦/PHM/多机评测：与单机、远程 API、180 秒约束不匹配，继续搁置。
- 直接照搬「subtask prompt」而不自动化：这是头部已验证的，不算我们的新点；我们的差异在**自动编译 + 共享本体 + 去掉在线 9B**。

---

## 6. 下轮计划（先做最便宜的验证）

1. **数据审计/契约**：写 `UniBotReplayEnv`，完成数据相机键→提交相机键的映射、语言字段映射、动作/夹爪/末端位姿对齐；先不做大模型，先用 state/action 做 32 任务事件分段统计。
2. **160 条指令评测集**：把 32×5 条改写做 leave-one-paraphrase-out；再让 LLM 生成 3–5 条未见改写；测任务族分类、对象角色抽取、阶段脚本匹配。**这是最便宜的指令泛化实验。**
3. **自动分段 + 人工审计**：先选 8–12 个代表性任务（ColorArrangement、PencilCase、ArrangeTestTubes、SyringeWaterTransfer、FoldTowel、HangCup、PackPhone、OrganizeTools 等），从 state/action 检测夹爪/停顿/物件移动，离线 VLM 标技能；人工审 300–500 段，测边界 F1/技能准确率。
4. **小路由蒸馏**：以自动分段标签训练 0.3–1B/CLIP+GRU 阶段分类器；与「显式谓词状态机」和 Qwen3.5-9B teacher（若能复现/调用）比 next-skill、step-completion、延迟、显存。**先证明小路由够用，再谈替换 orchestrator。**
5. **基座小规模验证**：选一个开源基座（优先 MolmoAct2 或 FLUX 3 Action 的开放权重；预算紧则先小模型/LoRA），对比整句 prompt vs `[TASK]+[STEP]` 子任务监督；用离线回放/小规模单任务通道验证，不先做 32 任务全量训练。
6. **在线只改一个模块**：先提交基座同配置 baseline，再加 LUCID-MLS；之后再加 RTP/AM；每次记录分任务与五类场景失败类型，保留基座回退开关。

---

## 7. 关键来源（检索日期均为 2026-12-31）

- 官方：[首页](https://unibot.unitree.com/index.html) · [挑战页](https://unibot.unitree.com/challenges.html) · [排行榜](https://unibot.unitree.com/leaderboard.html) · [runs](https://unibot.unitree.com/runs.html)
- 规则：[英文规则](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh) · [中文规则](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh) · [任务表（权限受限）](https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg)
- 接口/数据：[unibot_submission](https://github.com/unitreerobotics/unibot_submission) · [HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [ColorArrangement](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement) · [Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
- 头部复盘：[TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)
- 指令泛化：[Rephrase Before You Act](https://arxiv.org/html/2610.10526v1) · [LIBERO-Para](https://aclanthology.org/2026.emnlp-main.101.pdf) · [S2](https://arxiv.org/pdf/2606.02735) · [APT](https://arxiv.org/html/2606.12366) · [GSR](https://arxiv.org/html/2608.02497) · [合成指令增广](https://arxiv.org/html/2603.16044)
- 零样本/接地：[ZeroDex](https://arxiv.org/html/2606.19340v3) · [VAP](https://proceedings.mlr.press/v306/lee26ax.html) · [UniManip](https://arxiv.org/html/2602.13086v1)
- 成本/模型：[FLUX 3 Action](https://bfl.ai/models/flux-3-action) · [SGLang FLUX 3 Action](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX-3-Action) · [VLA-HWBench](https://arxiv.org/html/2610.34717) · [QVLA](https://proceedings.iclr.cc/paper_files/paper/2026/file/fa064215307efaad75bebc7a2e3194a4-Paper-Conference.pdf) · [QuantVLA](https://openaccess.thecvf.com/content/CVPR2026/papers/Zhang_QuantVLA_Scale-Calibrated_Post-Training_Quantization_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf) · [VLAQuantBench](https://arxiv.org/html/2609.25376)
- 基座参考：[MolmoAct2](https://arxiv.org/html/2605.02881) · [WALL-OSS-1.0](https://x2robot.com/blogs/wall-oss-1) · [DreamZero](https://arxiv.org/abs/2602.15922)
- 社区低成本对照：[muscle-memory](https://github.com/palontologist/unibot-muscle-memory)
<!-- IDEA:END -->
