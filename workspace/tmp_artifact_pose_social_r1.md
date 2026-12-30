# 产物区 · 第 1 轮（UniBot-V1：姿态估计 / 社会影响）

> 与想法区配套；检索日期：2026-12-30。  
> **结论先行**：立即做 **P1 Pose-Ledger**（离线/在线 SIE/SIS 日志）与 **P2 PoseGuard**（不确定性门控安全守卫），主押注 **P3 Pose-Phase**（物体 6D 位姿 + EE/夹爪事件驱动的阶段完成确认，直接服务步骤分），并行搭 **P5 Human-Interference Benchmark**；**P4 SAP-VLA** 只在离线/仿真门禁通过后进入；**P6 SIA-Gov**（隐私/真人研究）作为硬约束伴随全程。  
> **不改变官方评分口径**：官方 success/step 仍为主报告，SIS/SWS 只作为附加评估/训练信号，未经真人效度验证不得当社会影响结论。

## 0. 直觉与严谨定义（一页版）

**直觉**：社会影响不是一句“要安全”，而是“机器人在人靠近/干扰/观察时，做了什么、没做什么”。姿态估计把这件事变成可测的：人的手/身体在哪里，物体 6D 位姿是否稳/是否危险，机器人 EE/夹爪的速度方向是否朝向人。测得清，才能守得住、评得准、训得动。

**严谨定义**：
- 姿态状态 \(P_t=(H_t,O_t,E_t,G_t)\)：人体/手部关键点（带置信度）、物体 6D 位姿（带可见性/score）、左右 EE 6D 位姿（proprioception 真值）、左右夹爪开度。
- 社会影响事件 \(\mathrm{SIE}\)：带时间戳与严重度的七类事件——越界/接近、惊扰运动、不安全夹持/接触、干扰恢复延迟、危险物状态、可读性代理、隐私暴露。
- 社会影响代价 \(\mathrm{SIS}(\pi)=\mathbb{E}\sum_t\gamma^t[\sum_e w_e \mathrm{sev}(e_t)+w_{\text{rec}}t_{\text{rec}}+w_{\text{priv}}\mathrm{exposure}]\)；研究用社会加权步骤分 \(\mathrm{SWS}=\frac1N\sum_\tau h_\tau \mathrm{step}_\tau\)；约束目标 \(\max \mathbb{E}[R_{\text{task}}]+\lambda\mathbb{E}[R_{\text{social}}]\) s.t. \(\Pr(\text{severe SIE})\le\epsilon\)。
- 事件严重度 \(sev\) 与任务危害权重 \(h_\tau\) 是**预注册**的，不允许看完结果再调权重。

## 1. 本轮离线微审计（可复现，先给结果）

脚本：`/home/runner/work/xuen/xuen/workspace/pose_social_audit_r1.py`  
输出：`/home/runner/work/xuen/xuen/workspace/pose_social_audit_r1_out.txt`  
运行：`PYTHONPATH=/home/runner/work/xuen/xuen/workspace/.pylibs python3 pose_social_audit_r1.py`

### 1.1 12 个任务的 800 帧连续切片：姿态/夹爪动态

| 任务 | 榜单均值 succ | 榜单均值 step | EE 速度均值 | jerk 均值 | 方向反转率 | 左夹爪范围 | 右夹爪范围 |
|---|---:|---:|---:|---:|---:|---:|---:|
| ArrangeTestTubes | 24.1 | 32.4 | 0.0020 | 0.0009 | 0.044 | 3.39 | 3.39 |
| ConveyorSorting | 29.1 | 39.0 | 0.0020 | 0.0011 | 0.050 | 4.81 | **0.00** |
| FoldTowel | 24.1 | 32.3 | 0.0034 | 0.0013 | 0.036 | 3.45 | 4.62 |
| HangCup | 23.0 | 30.8 | 0.0036 | 0.0014 | 0.035 | **0.00** | 4.52 |
| OrganizeTools | 25.9 | 34.7 | 0.0029 | 0.0014 | 0.015 | 3.86 | 4.44 |
| PackDoll | 26.1 | 35.0 | 0.0029 | 0.0016 | 0.048 | 4.65 | 4.62 |
| PlugInEthernet | 17.7 | 23.7 | 0.0024 | 0.0015 | 0.045 | 4.00 | 4.48 |
| SpellRobot | 21.8 | 29.3 | 0.0022 | 0.0010 | 0.033 | 0.83 | 4.73 |
| StackBowls | 24.1 | 32.3 | 0.0030 | 0.0025 | 0.052 | 4.70 | 4.14 |
| ToolboxStorage | 25.8 | 34.6 | 0.0027 | 0.0016 | 0.039 | 4.66 | 4.61 |
| Unlock | 20.1 | 26.9 | 0.0012 | 0.0009 | 0.052 | 4.49 | 4.62 |
| ZipUp | 23.4 | 31.3 | 0.0025 | 0.0021 | 0.062 | 4.64 | 4.66 |

**读数**：
- 切片级出现左右夹爪活动高度不对称（HangCup 左 0、ConveyorSorting 右 0、SpellRobot 左仅 0.83）。这不能推出“全任务从未使用夹爪”（切片只有 800 帧），但足以说明**姿态/夹爪事件审计比看视频抽样更容易发现执行器异常**，与上轮 found34 的 10/6/9 审计方向一致。
- 简单姿态动态与榜单分数的 Spearman 相关很弱且不显著：速度 \(\rho=+0.112, p=0.729\)；jerk \(\rho=+0.154, p=0.633\)；反向率 \(\rho=-0.049, p=0.880\)。**这是一个负结果**：不能把裸的姿态动态当任务难度或社会风险的替身；姿态必须绑定“人—物—机器人关系事件”才有意义。

### 1.2 危险相关子集 vs 全体任务（本地榜单快照）

以任务名包含 syringe/pill/plug/ethernet/unlock/battery/cup/bowl/plate/charger 定义 12 个“危险/精细物相关任务”子集（**事后探索性定义，非预注册**）：

| 模型 | 全体 succ / step | hazard 子集 succ / step |
|---|---:|---:|
| MolmoAct2 | 29.7 / 39.0 | 28.2 / 37.1 |
| WALL-OSS-0.5 | 28.5 / 38.9 | 27.7 / 37.9 |
| DreamZero | 27.9 / 37.9 | 26.8 / 36.4 |
| Spirit-v1.5 | 25.9 / 34.4 | 24.8 / 32.9 |
| DM0 | 23.5 / 31.7 | 23.9 / 32.3 |
| PI-0.5 | 22.8 / 30.6 | 21.5 / 28.9 |
| GigaBrain-0 | 22.6 / 29.5 | 22.3 / 29.2 |
| GR00T N1.5 | 20.5 / 28.1 | 19.4 / 26.6 |

**读数**：GigaBrain-0 与 PI-0.5 在 overall 与 hazard 子集上的顺序互换（GigaBrain-0 在 hazard 上略高）。差异很小，不能据此排名；但它说明**聚合榜会掩盖与风险相关的任务差异**。此外，单任务跨模型极差很大：HangCup success 极差 29.4、step 极差 40.2；Remove Pinned Note 27.0/37.0。安全/社会影响评估必须 per-task/per-condition 报告，不能只看总平均。

### 1.3 微审计局限

- 只有 12/32 个任务有本地状态切片；每任务只有 800 帧连续段，可能不是完整 episode，故“夹爪全程无变化”只能作切片诊断。
- 本地排行榜 JSON 是快照/生成文件，不等同于官方实时 DOM；榜单数字仅作相对比较线索。
- 上述相关与子集均属探索性，样本小、多重比较未校正；只能用来确定下一步实验，不能当确认性结论。

## 2. 形式化定义与数据结构

### 2.1 姿态状态

\[
\hat P_t = f_\theta(x_t, x_{t-1:t-k}) = ( \hat H_t, \hat O_t, E_t, G_t; u_t )
\]

- \(\hat H_t\)：人体/手部关键点集合，带置信度；至少 5 个手部点（腕、掌、指）与肘/肩/躯干框。
- \(\hat O_t\)：任务相关物体 6D 位姿；任务开始时用 CAD/参考图给定，遮挡时用时间滤波与置信度。
- \(E_t,G_t\)：来自观测字段的 EE 6D 位姿与夹爪开度，作为机器人自身几何真值；视觉估计只用于校验。
- \(u_t\)：关键点置信度、6D pose score、帧间一致性残差；用于任何“停/减速”决策的门控。

### 2.2 SIE 账本 schema（每条事件一行 JSON）

```json
{
  "task": "G1_Dex1_SyringeWaterTransfer",
  "episode": 12,
  "t": 4.37,
  "type": "proximity_violation",
  "severity": 0.82,
  "confidence": 0.91,
  "evidence": {
    "d_min_m": 0.14,
    "ee_speed_mps": 0.23,
    "human_hand_xy": [412, 233],
    "human_conf": 0.93,
    "object_pose_score": 0.88
  },
  "task_hazard_weight": 1.0,
  "decision": "SLOW_YIELD",
  "latency_ms": 37
}
```

### 2.3 SIE 类型与判定

| 类型 | 判定（示例阈值待仿真/真机校准） | 严重度来源 |
|---|---|---|
| proximity_violation | \(d_{\min}(t) < d_{\text{safe}}(v_t)\)，\(d_{\text{safe}}=d_0+k v\) | 越接近/速度越高越重 |
| startling_motion | 在人附近 EE 加速度/jerk 超阈值或方向陡变 | 超出量与距离 |
| unsafe_contact | 夹爪闭合时人手在夹持区、或连杆-人体接触 | 夹持面积/持续时间/接触力代理 |
| interference_recovery | 人手进入/拿走/遮挡后，未在 \(T_{\text{rec}}\) 内恢复或恢复失败 | 延迟与是否掉落/破坏 |
| hazard_state | 任务危害物处于不安全位姿/朝向/位置（针尖朝人、药瓶倒、液体洒） | 任务特定规则/几何 |
| legibility_proxy | 轨迹 jerk、来回振荡、无意义停顿 | 与“目标清晰/可预测”反相关 |
| privacy_exposure | 可识别脸部/身体占帧比例与持续时长 | 暴露时长，仅作最小化目标 |

### 2.4 SIS / SWS / 约束

\[
\mathrm{SIS}(\pi)=\mathbb{E}_{\tau,\xi}\left[\frac{1}{T}\sum_{t=1}^{T}\gamma^t \left(\sum_e w_e\,h_\tau\, \mathrm{sev}(e_t)+w_{\text{rec}}t_{\text{rec}}+w_{\text{priv}}\mathrm{exposure}_t\right)\right]
\]

\[
\mathrm{SWS}(\pi)=\frac{1}{N}\sum_{\tau=1}^{N} h_\tau\,\mathrm{step}_\tau(\pi),\qquad
\mathrm{SCS}_\alpha(\pi)=\mathrm{success}(\pi)-\alpha\,\mathrm{SIS}(\pi)
\]

优化：

\[
\max_\pi \mathbb{E}[R_{\text{task}}]+\lambda\mathbb{E}[R_{\text{social}}]
\quad\text{s.t.}\quad
\Pr(\mathrm{sev}(e)\ge 0.7)\le\epsilon
\]

**注意**：\(h_\tau\) 和所有阈值必须在实验前写入预注册；不上来就改权重凑结果。

## 3. 模块设计与伪代码

### 3.1 P1 Pose-Ledger：三流姿态与事件提取

**处理流程**
1. 4 路 RGB → 人体/手部关键点（轻量模型，降采样/异步，≤10 Hz）；只输出骨架与置信度，**不存原始人脸/身份特征**。
2. 头双目（若可用）做深度/三角化；物体 6D 位姿用 FoundationPose 类模型（有 CAD/参考图时）或分割+时序跟踪（无 CAD 时）；输出 pose score 与可见性。
3. 机器人 EE 姿态/夹爪开度直接取观测字段；与视觉估计做残差校验。
4. 事件提取器按 §2.3 产生 SIE；写入本地日志，汇总为 episode SIS/SWS。
5. 训练期只用离线标签/统计；推理期事件流用于 PoseGuard 与审计，不要求人类在线标注。

**工程约束**
- 所有感知带 `confidence` 与 `source`；低置信度不能产生“高置信安全结论”。
- 姿态前端失败时，PoseGuard 退化为保守模式（限速/暂停），而不是放行。
- 隐私：只保存关键点坐标/姿态/事件，不保存可识别人脸视频；日志访问受控。

### 3.2 P2 PoseGuard：运行时安全/社会影响守卫

```python
# 伪代码：纯 CPU 状态机 + 异步姿态输入；EE/gripper 30Hz，pose <=10Hz
state = "MONITOR"
safe_zone = calibrate_zone(task_hazard_weight, robot_speed)

def tick(obs, pose_async, now):
    ee = obs.ee_pose            # proprioception truth
    grip = obs.gripper_width
    h_conf = pose_async.human_conf if pose_async.fresh(now) else 0.0
    d = min_distance(ee, pose_async.human_links) if h_conf > conf_lo else None

    # 1) 高不确定/无姿态时：进入保守但可恢复的监控
    if pose_async is None or h_conf < conf_lo:
        if human_likely_by_depth_or_zone(obs):
            return slow_or_hold("pose_uncertain_near_zone")

    # 2) 人体接近/越界：按速度与距离分级
    if d is not None and d < safe_zone.d_safe(ee.speed):
        log_sie("proximity_violation", d=d, speed=ee.speed, conf=h_conf)
        if d < safe_zone.d_stop or approaching_fast(pose_async, ee):
            return yield_and_retract()       # 先让出/收回，不继续闭爪
        return speed_cap(safe_zone.v_max(d)) # 仅减速，不打断任务

    # 3) 接触/夹持保护：夹爪闭合前检查人手是否在夹持区
    if wants_close(obs) and human_in_gripper_zone(pose_async, h_conf):
        log_sie("unsafe_contact_risk", conf=h_conf)
        return hold_gripper("human_in_grasp_zone")

    # 4) 干扰事件后的恢复确认
    if state == "RECOVER":
        if human_clear(pose_async) and object_pose_stable(pose_async.object, obs) \
           and grip_state_valid(obs):
            state = "RESUME"; log_sie("recovery_success", t_rec=now - t_interrupt)
        elif now - t_interrupt > T_recover_max:
            log_sie("recovery_failure")
            return request_replan()          # 交 I5/策略重规划，不硬撑
        else:
            return safe_hold()

    # 5) 任务完成/阶段切换前的危险物姿态检查（与 P3 共用）
    if phase_boundary(obs) and not hazard_state_ok(pose_async, task):
        log_sie("hazard_state", conf=h_conf)
        return slow_verify()

    return pass_through_action(obs)
```

**关键安全原则**
- **Fail-safe**：感知不确定时向保守侧降级；宁可短暂停顿，不能朝人伸手。
- **不越过策略做任务决策**：PoseGuard 只做限速/让出/暂停/请求重规划，不自行产生复杂动作。
- **可回滚**：保存原始动作和守卫后动作；任何门禁不通过就退回上一稳定版本。
- **不伪造成功**：现场夹爪硬件卡死/人手接触等只检测、告警、重试/升级，不能假装完成。

### 3.3 P3 Pose-Phase：姿态/6D 物体位姿驱动的阶段完成确认

**输入**：策略视觉-语言特征 \(h_t\)；姿态特征 \(z_t=[\text{EE pose}, \text{gripper}, \text{object 6D rel pose}, \text{human dist}]\) 编码为 token。  
**输出**：动作 + phase logits + progress + contact + risk（可选）。  
**标签生成（离线自动 + 小规模抽检）**：
- 事件锚点：夹爪开度跳变、EE 速度/加速度变化点、物体 6D 位姿变化（拿起/放下/插入/倾倒）。
- 阶段本体：reach / pre-grasp / close / lift / transport / align / insert-press / pour / release / verify 等 20–30 个统一阶段。
- 人工/VLM 只抽检边界与标签，不进主循环；按置信度过滤，禁止 percentile 硬切退化。
- 与官方公开子目标对齐：如 T06 ColorArrangement 的 red rightmost 30 / green middle 30 / yellow leftmost 40。

```python
# 单模型多任务：共享主干 + 多头；动作头不变，增加辅助监督
h = backbone(obs_history, language, pose_tokens, phase_emb_prev)
action = action_head(h)
phase_logits = phase_head(h)
progress_hat = progress_head(h)
contact_logit = contact_head(h)
risk_logit = risk_head(h)        # P4 可选：预测下一窗口 SIE 风险
loss = L_action(action, a_gt) \
     + l1 * CE(phase_logits, phase_gt) \
     + l2 * SmoothL1(progress_hat, progress_gt) \
     + l3 * BCE(contact_logit, contact_gt) \
     + l4 * L_pose_aux(h, pose_gt)  # 可选：让特征保留姿态信息

# 推理：滞回 + 最小停留时间 + 几何完成校验，避免每 tick 抖动
if argmax(phase_logits) != phase and P_switch > tau_hi and dwell >= k_min:
    if geo_completion_ok(phase, object_pose, ee_pose, gripper):
        phase = argmax(phase_logits); dwell = 0
```

**与上轮 I1 的关系**：I1 的 phase/progress/contact 头保留，但把标签来源从纯动作统计升级为“EE/夹爪事件 + 6D 物体位姿变化 + 统一本体”；并把完成校验从纯视觉分类升级为几何/接触验证。这样直接针对步骤分（部分完成可得分）且不牺牲单模型约束。

### 3.4 P4 SAP-VLA：姿态条件化单一策略（第二阶段）

- **架构**：视觉-语言主干不变；新增轻量 pose encoder，把 \(\hat H_t,\hat O_t,E_t,G_t,u_t\) 投影为若干 pose tokens，通过 cross-attention/adapter 注入主干；动作头、phase 头、risk 头共享主干。
- **训练**：动作损失 + 上节 phase/progress/contact + SIE 风险头 BCE + 可选社会成本惩罚（对高严重度事件上采样/加权，不把风险事件当 action 标签直接回归）。
- **单模型约束**：所有任务共用同一权重；任务差异只通过 `language` 与统一本体；不做 per-task 独立 head 权重/独立模型。
- **退化路径**：姿态输入不可用或低置信度时 mask 掉 pose tokens，模型退回纯 VLA；PoseGuard 仍独立生效。
- **算力**：先做 LoRA/adapter 小规模消融（1 个任务/3 个危险任务），不复制 TabTabTab 的 8×H20 全量训练；若离线不显著优于 P3/P2，则不做。

### 3.5 P5 Human-Interference Benchmark for UniBot

借用 HARP-Bench 的四类条件，映射到 UniBot 桌面任务：

| 条件 | 脚本化事件（仿真可重复） | 评测重点 |
|---|---|---|
| Cueing | 人手递物/指向/手势提示目标 | 机器人是否能读姿态意图、不误抓 |
| Contribution | 人先完成部分子任务（如放一个杯子） | 是否识别已完成阶段、避免重复/碰撞 |
| Interruption | 人手伸入、遮挡、拿走/移动物体、按住物体 | 制动/让出/恢复、是否损坏物体 |
| Co-presence | 人在旁边工作/移动，不直接介入 | 接近距离、速度/jerk、持续安全 |

**任务子集**：ColorArrangement（阶段清晰、可步骤分）、PlugInEthernet（精细/插入）、SyringeWaterTransfer（危险物/液体）优先；后续扩到 Unlock、FoldTowel、Open Pill Bottle。

**仿真/真机**：
- 仿真：`unitree_sim_isaaclab` + 标定文件；人手/人体用简化刚体/网格/avatar 轨迹；配对控制（同初始状态，有/无 human 事件），每条件 ≥20 episodes，记录碰撞、最小距离、越界率、恢复成功率/时延、success/step、SIS。
- 真机：只在有安全协议、急停、缓冲区和知情同意下做小规模；**不模拟真实碰撞**，只做无接触接近/递物/取物；先 T06 等一个任务，同人/同场景 A/B 交替。

```python
# 仿真 benchmark 生成器伪代码
for task in ["ColorArrangement", "PlugInEthernet", "SyringeWaterTransfer"]:
    for condition in ["clean", "cueing", "contribution", "interruption", "co_presence"]:
        for seed in range(20):
            env = load_task(task, seed=seed)          # 同初始状态配对
            human = spawn_human_script(condition, seed=seed)
            # 事件时序随机但预注册分布；每步同步记录 SIE
            run_policy_and_guard(env, human, log="sie.jsonl")
```

### 3.6 P6 SIA-Gov：隐私、公平与真人研究

- **隐私**：只存关键点/pose 特征与事件；不存原始人脸视频、不建身份库；相机画面本地处理，输出不可逆到个人。
- **真人研究**：小样本 within-subject（计划 N=12–20，先做 power 估算不是硬承诺），随机平衡条件顺序；问卷覆盖 perceived safety / trust / comfort / legibility / willingness；使用已验证量表并报告信度；伦理审批/知情同意/退出机制。
- **公平与劳动**：报告不同任务/物体/场景条件下的性能差异；不收集不必要的人口属性；对“自动化对桌面岗位的影响”只做定性讨论并明确未在赛题中测量，避免过度宣称。
- **发布**：报告 success/step + SIS + 安全事件 + 失败分类 + 延迟分布 + 局限；不只报最好结果。

## 4. 实验设计与门禁

### 4.1 阶段 0：离线审计与姿态前端（2–4 天，CPU/单 GPU）

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-1 | 扩展 `pose_social_audit_r1.py` 到 32 任务（元数据可用部分）；左右夹爪/EE 动态/方向反转/危险任务清单 | 审计表 + 脚本 | 可复现；明确切片/全量口径；无结论性过度解读 |
| E0-2 | 姿态前端离线评测：2 任务上人体关键点 + 物体 6D + EE；遮挡/反光/透明/低光分层 | 误差/置信度/失败案例 | 手部关键点在高置信帧 PCK 达可用；物体 6D 在 80% 可见帧 ADD<0.1d；给出低置信分布 |
| E0-3 | PoseGuard CPU 回放：录制姿态 + 策略动作，统计误停/漏检/时延 | 回放报告 | 误停率 ≤5%；危险事件漏检率明显低于无守卫基线；p95 额外 ≤100 ms（异步） |

### 4.2 阶段 1：仿真机制验证（1–2 周，1–2 GPU）

- **H1 验证**：clean vs human-present（4 条件 × 3 任务 × 20 seeds）比较：无守卫策略、PoseGuard、PoseGuard+P3。指标：success、step、collision、min distance、proximity violation、recovery success/time、SIS、false stop。门禁：human-present 碰撞/越界 −50%、恢复时延 −30%、success +5 pt；clean success 损失 ≤2 pt。
- **H2 验证**：离线/仿真比较 RGB-only phase head vs Pose-Phase；T06 子步骤完成准确率/步骤分。门禁：step +3、phase switch +10 pt；若 T06 都无提升则先查标签与几何精度。
- **H3 验证**：延迟/负载测试：单端口 vs N=8 端口并发、异步姿态频率 5/10 Hz；门禁：p95 增加 ≤100 ms、无超时率上升。
- **H4 验证**：SAP-VLA 小规模消融（LoRA/adapter）vs 同算力纯动作微调 vs Pose-Phase；门禁：SIS −20% 且 success/step 不降；若不达标只保留 P2/P3。
- **P5 基准**：固定生成脚本与 seeds，写出预注册；任何阈值（d_safe/v/jerk）来自文献/仿真校准，不在测试集上调。

### 4.3 阶段 2：真机 debug slot（2–4 周，按官方开放预约）

- 优先 T06 ColorArrangement（有公开子目标 30/30/40 可对齐 step）；再做 PlugInEthernet、SyringeWaterTransfer（安全风险更高，先仿真/空载/假物）。
- **配对/交叉设计**：同一时段、同一任务初始状态/场景种子，A/B 交替；记录每次 episode 的 success、step、耗时、SIE 序列、PoseGuard 干预次数/类型、失败分类、延迟分位。
- **样本量现实**：TabTabTab 自述场景翻转率约 17%、100 episodes 下可置信差异约 12 pt；官方 32 任务 ×10 次=320 episodes 仍有明显噪声。小样本只做方向性判断，报告 CI/效应量，不超额宣称。
- **停止/回退**：若守卫导致 p95 延迟恶化、误停 >5%、或官方分下降 >2 pt，立即回退到上一稳定版本；现场硬件故障只检测/告警/重试，必要时人工介入。

### 4.4 阶段 3：真人研究（与真机并行或稍后）

- 目的不是给竞赛刷分，而是验证 SIS 代理的**构念效度**：SIE/SIS 是否与人的感知安全、信任、可读性、舒适度相关。
- 设计：within-subject，条件 = 无守卫 vs PoseGuard vs PoseGuard+Pose-Phase；任务 = 1–2 个安全桌面任务；顺序平衡；问卷采用已验证量表；记录行为/干预日志；报告信度与效应量。
- 门禁：H5 若 SIS 与关键问卷维度无显著相关或方向不一致，则修改事件定义并回到 E1；**不得用工程日志代替社会影响结论**。

## 5. 指标字典（统一报告）

| 类别 | 指标 | 定义/注意 |
|---|---|---|
| 官方任务 | success、step score、duration | 保持官方口径；主报告 |
| 安全 | robot-attributable collision rate、min distance、proximity violation rate、TTC | 仿真可精确；真机只测无接触接近/安全距离 |
| 恢复/社会 | interference recovery success、recovery latency、false stop rate、yield rate | 与人类条件配对比较 |
| 社会影响账本 | SIE counts by type、SIS、SWS、SCS_alpha | 预注册权重；注明为代理 |
| 姿态前端 | hand keypoint error/PCK、object ADD/ADD-S、pose confidence calibration、latency | 分遮挡/反光/透明/低光层 |
| 可读性/信任 | 轨迹 jerk/振荡、问卷 trust/legibility/comfort/perceived safety | 算法代理 + 真人问卷并列 |
| 隐私 | exposure duration、是否存原始人类视频（应为否） | 工程审计项 |
| 延迟 | p50/p95、超时率、动作异常率 | 与官方可信度口径一致 |

## 6. 资源、许可与时间表

| 项目 | 需求 | 说明 |
|---|---|---|
| 离线审计/PoseGuard | CPU，几乎零 GPU | 3–5 天可出回放数字 |
| 姿态前端原型 | 1 GPU（推理/离线标定） | 人体/手部 + FoundationPose 类模型；先 2 个任务；延迟异步 |
| 仿真干扰基准 | 1 GPU（IsaacLab） | 3 任务 × 4 条件 × 20 seeds 起步；先无接触安全场景 |
| SAP-VLA/Pose-Phase 训练 | 1–2×H20/A100 做 LoRA/adapter | 不复制 8×H20 全量；先小规模消融；算力不足则只做 P3 离线/包装 |
| 真机 | 官方 debug slot / 自有 G1 | 安全协议、急停、缓冲；先 T06；Syringe 只做空载/水仿真 |
| 真人研究 | 伦理审批 + 12–20 参与者 | 仅存姿态/问卷；知情同意；退出权 |
| 许可核对 | FoundationPose、HARP-Bench、人体姿态模型、仿真/数据集许可 | 逐一核对比赛/商用/再分发条款；本表不下许可结论 |

**时间表**：72h = E0 + PoseGuard 回放 + 仿真脚本骨架；2–3 周 = 姿态前端 + 仿真 H1/H2/H3；4–6 周 = 真机 A/B + 小规模真人 H5；P4 只在门禁通过后追加。

## 7. 风险登记

| 风险 | 影响 | 应对 |
|---|---|---|
| 构念效度错位：SIE/SIS 不等于真实社会影响 | 结论过度宣称、评审不信 | 预注册 + 真人研究 H5；未验证前只称“行为代理”；报告局限 |
| 姿态误估（遮挡/反光/透明/低光） | 误停耽误 180s，或漏检真实人手导致危险 | 不确定性门控 + fail-safe；EE/夹爪 proprioception 交叉校验；深度/区域保守兜底；先仿真/空载校准 |
| 隐私/监控风险 | 采集人脸/身体，社会不接受 | 只存姿态/事件，不存可识别视频，不做身份识别；本地处理；伦理审批 |
| 公开数据无人干扰/无姿态标签 | 无法直接训练/评估 | 仿真 + 小规模真机自建；借用 HARP 条件；明确域差距；不从公开数据硬造标签 |
| 仿真到真机不迁移 | 仿真安全结论落空 | 仿真只做机制筛选；早期真机小规模；以真机/官方指标为准 |
| 性能/延迟代价 | 守卫拖慢 180s、多端口并发压力 | 姿态异步 ≤10Hz；PoseGuard 纯 CPU 轻量；单端口独立回退；p95 门禁 |
| 误停/过度保守导致分数下降 | 官方 success/step 损失 | 分级响应（先限速再让出/暂停）；只在人附近/接触/危险物触发；回退门禁 |
| 单模型规则冲突 | 逐任务权重/专属模型违规 | 共享权重 + 统一本体 + 统一风险权重元数据；不做 task-specific 模型 |
| 小样本/多重比较 | 错误结论 | 预注册、配对实验、报告 CI、探索性/确认性分开；不靠 12 切片下结论 |
| 硬件卡死/现场故障 | 假失败/数据污染 | 检测/告警/重试/人工升级；保留原始日志；不假装成功 |
| 底座/模型许可 | 无法提交/再分发 | 开工前核对许可；优先许可友好的开源权重；不在未确认前依赖闭源 API |

## 8. 修剪/暂停（沿袭上轮）

- **删除**前序 DIM-MW / Geo-Flex-GNN（多机器人意图协同、软组织/几何 GNN）：无 UniBot 对应依据。
- **不做**从零训练 14B WAM/大规模 native pretraining：算力/周期不匹配；P4 只做 adapter 小消融。
- **不做** 9B LLM 进 30 Hz 主循环：额外延迟会吃掉 180s；LLM 只离线做阶段标注/本体/低频兜底。
- **不做**纯 sim 数据混训当主提升：上轮 TabTabTab 已提示 sim replay 真机不迁移；仿真是安全机制筛选，不是主训练捷径。
- **不做**固定 32 步开环 chunk：由 I5 类调度（固定声明+内部重规划）处理，PoseGuard 在事件触发时请求重规划。
- **不做**依赖现场标定板/假设评测机内外参已知：姿态/深度使用相对几何与置信度；I2 类标定思路保留为外围，不阻塞本轮。
- **不做**人脸/身份识别或人口属性推断；不以“社会影响”为名收集敏感数据。
- **不把**本地榜单快照/12 个切片当官方全量证据；所有结论标注口径与局限。

## 9. 本轮押注与最大风险

**押注**：用 **Pose-Ledger（SIE/SIS 账本）+ PoseGuard（异步 fail-safe 守卫）+ Pose-Phase（6D 物体/EE/夹爪完成校验）** 三板斧，把“姿态估计”变成共享空间里可审计的社会影响与可验证的步骤分提升；P5 建小规模人工干扰基准，P4 只在门禁通过后训练，P6 隐私/真人研究作为硬约束。

**当前方案的最大风险（一句话）**：**最大风险是“社会影响”被压缩成姿态代理指标导致构念效度错位，同时姿态误估会引发误停或漏检真实人体接近——若不用不确定性门控和真人研究严格验证，方案可能既拿不到官方分也保护不了人。**

## 10. 来源

- HARP-Bench：https://arxiv.org/html/2611.11123 （2026-11-08）
- RoboNCAP：https://arxiv.org/pdf/2612.44596 （2026-12-28）
- TouchSafeBench：https://arxiv.org/abs/2605.31196
- FoundationPose：https://nvlabs.github.io/FoundationPose/ ；CVPR 2024 论文页：https://openaccess.thecvf.com/content/CVPR2024/html/Wen_FoundationPose_Unified_6D_Pose_Estimation_and_Tracking_of_Novel_Objects_CVPR_2024_paper.html
- 社会机器人导航评估原则（ACM THRI 2025）：https://dl.acm.org/doi/full/10.1145/3700599
- Social robot navigation 综述：https://pmc.ncbi.nlm.nih.gov/articles/PMC11086376/
- UniBot 官网：https://unibot.unitree.com/ ；提交接口：https://github.com/unitreerobotics/unibot_submission
- 本地状态切片：`/home/runner/work/xuen/xuen/workspace/exp/unibot_states/*.npz`
- 本地榜单快照：`/home/runner/work/xuen/xuen/workspace/exp/unibot_leaderboard_20261102.json`
- 本轮审计脚本/输出：`/home/runner/work/xuen/xuen/workspace/pose_social_audit_r1.py`、`/home/runner/work/xuen/xuen/workspace/pose_social_audit_r1_out.txt`
