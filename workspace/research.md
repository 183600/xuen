<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：云边协同 / 大语言模型 / 在线学习）

> 灵感驱动研究循环 · 第 7 轮 · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19
> 轮次说明：状态文件已有第 1–6 轮产出（I-12 JD-SC-VLA，至 I-13 TQR-VLA 两时标架构），本轮按 **第 7 轮** 处理。本轮不推倒重来：保留 I-13 的两时标架构、力矩控制层、工具调用语义、阻抗力矩估计；**新增云边协同推理、LLM 规划器、在线学习反馈回路**。收敛为 **I-14 CL-Online-VLA**。

## 1. 直觉与动机

### 1.1 灵感词的直觉解构

- **云边协同**：边缘节点负责 1 kHz 实时闭环与安全裁决；云端负责大规模推理、跨任务知识整合与在线学习。关键在「**任务相关性驱动的计算迁移**」——在接触相、铰接相等硬实时环节不走云；在规划、故障恢复、跨任务推理时善用云端算力。
- **大语言模型**：把任务意图、任务序列、失败诊断抽象为自然语言或结构化指令；LLM 能用「推理链（Chain-of-Thought）」解释决策，为工具调用、恢复策略提供可解释的「计划」层。
- **在线学习**：评测器反馈的「失败案例 → 离线微调」是延迟型学习；真正的 **在线学习** 是：**观测 → 故障检测 → 规划器生成新指令 → 边缘执行 → 结果反馈 → 云端增量微调 → 知识蒸馏回边缘**。在线学习不改动现有 checkpoint，而是通过「可解释的增删改」来迭代。

### 1.2 为何需要 I-14

I-13 的 TQR-VLA 已经实现了「慢时标规划 → 快时标力矩闭环」的硬实时架构，但仍有三层瓶颈：

1. **算力瓶颈**：3–4B VLA 在 4 路 320×240 图像上约 45 ms，接近 30 Hz 上限，云端算力未被善用。
2. **规划可解释性不足**：技能分解、工具调用、恢复策略难以解释；当任务失败时，调试人员不知道「是工具调用错误、还是参数错误」。
3. **经验反馈闭环缺失**：榜首 29.7% 的成功率，意味着约 70% 的失败是「可预测的『旧式样』」——如果能在比赛期间实时收敛，这些失败率可以下降。

## 2. 形式化定义

### 2.1 云边协同时序模型

- **边缘时标**：t_e ∈ ℝ，1 kHz 实时，专职 τ_loop(t_e) 与 safety watchdog；
- **云时标**：t_c ∈ ℝ，异步，t_c > t_e + τ_net (τ_net ≈ 50–200 ms)，响应「规划请求」；
- **协同协议**：边缘持 **`state_e`**，定期（如 100 ms）向云端推送 **`query = (state_e, Δ_hist, last_error)`**；云端返回 **`plan = (tools[], params[], retry_policy)`**；

边缘状态机：

```
 IDLE → PLANNING (云请求) → EXECUTING (tools) → [SUCCESS / FAIL / ERROR] → REPORT (回云) → IDLE
```

若云端响应超时 > T_cloud_max (≈ 300 ms)，退化为「边缘本地 VLA」继续执行，**不阻塞**：`plan_local = π_VLA.local(state_e, Δ_hist)`。

### 2.2 LLM 规划器

LLM 作为「任务意图 → 技能序列」的抽象映射：

```
Φ: Intent × Observation × History → Plan
Plan = (τ_1, ..., τ_K, arg_1, ..., arg_K, retry_policy, timeout)
```

- **输入**：任务指令 `intent`（自然语言），`observation`（视觉 + proprio + Δ），`history`（最近 10 条工具调用结果）；
- **输出**：`Plan` 由 LLM 推理链生成，包含：
  - 工具 ID 序列；
  - 工具参数（位置、轴、速度、柔顺度）；
  - `retry_policy`（失败 3 次后换 `regrasp` `/ reorient`）；
  - `timeout`（每工具最长 500 ms，超时即 abort）；

LLM 通过 Function Calling 输出结构化 Plan；边缘端解析为工具调用。

### 2.3 在线学习闭环

定义 **经验集** `ℰ_t = { (s_i, a_i, r_i, s'_i) }_{i≤t}`。

**在线学习目标**：

```
θ ← θ_0 + η ∇_θ ℓ(π_θ, ℰ_recent)    # 只用最近 N 条经验
```

其中：

- `ℰ_recent` = 过滤「失败」的轨迹片段（r_i < 0.5 或 tool 返回 abort）；
- `ℓ` = 技能预测误差 + residual 残差；
- `η` = 小学习率，保证增量更新不偏离主干；

**蒸馏**：更新后的 LLM/VLA 权重 → 云端训练 → 蒸馏到 **边缘轻量化 checkpoint**。边缘 checkpoint 用 LoRA/Adapter 机制，单卡 2GB 内可热更新；

**知识保持**：采用 **Elastic Weight Consolidation (EWC)** 约束，防止旧任务性能下降；

**退出机制**：若在线学习导致 `success_rate_drop > 5%`，回滚至前一版本。

## 3. 算法步骤（云边协同 + 在线学习）

```
边缘端初始化：
  load_base_vla()     # 3–4B 权重，LoRA 机制
  load_torque_controller()
  init_tool_table()
  reset()
  init_online_buffer(max_len=500)

云端初始化：
  load_llm_planner()  # Qwen/Qwen2.5-VL / InternVL
  load_online_finetuner()
  load_ewc_regularizer()

边缘获取计划（get_plan_online）：
  if t - t_last_cloud > T_cloud_interval:
      push state_e, Δ_hist, error_hist to cloud
      t_last_cloud = t
  wait(cloud_reply) with timeout=T_cloud_max
  if timeout:
      return π_VLA.local(state_e, Δ_hist)  # 退化本地
  else:
      parse LLM plan → tool_sequence, params, retry
      return (tool_sequence, params)

边缘控制循环（torque_loop + get_plan）：
  1. get_plan_online(state_e) → (tools, params)
  2. for (tool_i, param_i) in tools:
        if pre_i(s) = false: continue / retry
        exec_tool(tool_i, param_i)   # 1 kHz torque 环
        monitor: τ_ext, abort
        record: (s, tool_i, param_i, r, s')
        if abort or success: break
  3. post_exec_check()
     if fail: record_to_online_buffer((s,a,r,s'))
     send_feedback(state_e, tool_seq, result) to cloud
  4. 若 online_buffer 中累计 N 失败轨迹 > 100：
        trigger 云端增量微调

云端增量微调（online_finetune）：
  1. fetch recent_buffer = cloud.fetch_edge_buffer()
  2. filter_failures(recent_buffer)
  3. finetune(π_VLA, llm_planner, ℰ_fail)
  4. compute ewc_penalty(θ_new, θ_old)
  5. pack_delta_update → 蒸馏 LoRA weights → push to edge
  6. evaluate(success_rate) → if drop > 5%: rollback

跨轮迭代改进：
  - 保留 I-13 的两时标架构；
  - 工具调用语义不变；
  - 只在「规划层」引入 LLM，可解释性增强；
  - 在线学习只影响「工具参数」与「恢复策略」，不改动底层力矩环。
```

## 4. 复杂度分析

| 组成 | 计算 | 延迟 | 备注 |
|---|---|---|---|
| 边缘 VLA 推理 | O(L·d²) | 40–50 ms | GPU L40S |
| LLM 规划（云端） | O(N·d²) | 80–150 ms | Qwen2.5-VL 7B，GPU A100 |
| 云-边缘往返 | τ_net = 50–200 ms | 取决网络 |
| 1 kHz torque环 | O(n) ≈ 50 µs | 硬实时 | 本地 CPU/GPU |
| 在线学习更新 | O(|ℰ_recent|·d) | 1–2 min/step | 云端 batch |

关键点：**边缘的 torque环永不受云端阻塞**；云端的规划/学习是「异步增量」的。

## 5. 正确性论证

**安全**：watchdog 急停、τ_cmd 饱和、工具 pre/post 校验、LLM 返回的 timeout 机制共同确保：若云端失联，退化为本地 VLA，torque环不受影响。

**可解释性**：LLM 输出的推理链提供「为什么调用这个工具、为什么这些参数」；失败案例可追溯到「LLM 推理错误」或「工具监控 abort」。

**收敛性（在线学习）**：EWC 约束 + 小 η + 失败滤波 → θ_t 在低维损�空间内收敛；若出现负迁移，回滚机制。

**与 I-13 兼容**：I-13 的「慢时标工具决议 → 快时标力矩执行」框架完全保留；LLM 规划器只在「慢时标」新增「查询云端」路径。

## 6. 关键数学

### 6.1 边缘-云端协同 Bellman

```
V_edge(s) = min{ T_cloud(s) + V_cloud(plan(s)),  T_local(s) + γ V_edge(s') }
```

其中 T_cloud = τ_net + 推理时延，T_local = 30 ms；目标是「在硬约束 30 Hz 内完成规划」→优先本地，必要时云端。

### 6.2 在线学习目标

```
θ_{t+1} = θ_t - η (∇ℓ(θ_t; ℰ_fail) + λ_EWC ∑_i F_i (θ_{t,i} - θ_{0,i})²)
```

F_i 为 Fisher 信息矩阵，对旧任务梯度施加惩罚。

## 7. 本轮最大风险

**云端往返延迟在评测网络下可能 > 300 ms，导致云-边缘协同退化为纯本地执行，放大了规划器的单调依赖风险**。

若评测网络不保证延迟，I-14 的 LLM 规划器只能作为「备选」而非主干，实质退化回 I-13。为此，边缘必须实现「**查询优先本地、云端增效**」的混合调度。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-14 CL-Online-VLA 完整设计 · 第 7 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**云边协同 / 大语言模型 / 在线学习** · 检索日期：**2026-12-19**
> 继承关系：I-14 建立在 I-13 TQR-VLA（两时标力矩控制 + 工具调用）之上；**保留力矩层、工具调用语义、阻抗力矩估计、两时标架构**；**新增云边协同接口、LLM 规划器、在线学习闭环**。

## 0. 结论先行

1. **本轮主张**：在 I-13 的「慢时标工具决议 → 快时标力矩闭环」框架上，叠加 **「云边协同的异步规划」 + LLM 的「可解释计划生成」 + 「失败导向的在线学习」** 三环闭环；收敛为 **I-14 CL-Online-VLA**。
2. **为什么现在**：I-13 的力矩代理 + 工具调用是硬实时正确性的底座；现在是把握算力弹性、引入可解释性、闭环学习的窗口——这正是从 29.7% 提升至 35% 的关键杠杆。
3. **本轮 P0**：云边协同协议、LLM 规划器原型、在线学习反馈接口；I-13 的所有组件保持不变。

## 1. 云边协同协议

### 1.1 数据结构

```python
# 边缘推送结构（Edge2Cloud）
EdgeState = {
    "timestamp": float,
    "q": np.ndarray[14],
    "qdot": np.ndarray[14],
    "tau_cmd": np.ndarray[14],
    "tau_ext_est": np.ndarray[14],
    "delta_hist": np.ndarray[14, 16],
    "last_tool": str,
    "last_result": {"status": str, "success": float},
    "active_skill": str,
    "progress": float,
}

# 云端响应结构（Cloud2Edge）
CloudPlan = {
    "tools": ["reach_tool", "grasp_tool"],
    "params": [{"target": (0.3, 0.1, 0.2)}, {"width": 0.05}],
    "retry_policy": {"max_retries": 3, "on_fail": "regrasp"},
    "timeout_ms": 500,
    "reasoning_chain": str,  # LLM 输出的 CoT
    "request_id": str,
}
```

### 1.2 通信时序

```
t=0:   EdgeState -> POST /api/plan (gzip, base64)
t≈50ms: Network transit
t≈100ms: LLM 7B 在 A100 上推理
t≈150ms: JSON 返回
t≈200ms: Edge 解析 Plan，开始执行
```

若 `t > T_cloud_max (300ms)`：

```python
plan_local = π_VLA.local(state)  # 本轮继续，工具序列由本地 VLA 输出
```

## 2. LLM 规划器

### 2.1 推理链格式

```
User: Task="Unlock the drawer, then plug in the charger and zip the bag."
Observation=4xRGB, Δ_hist=..., tools=unlock_tool, plug_tool, zip_tool
Assistant:
**Chain of Thought:**
1. Drawer unlock requires 30° rotation along handle axis; detect axis via τ_ext estimate.
2. Charger plug insertion has two stages: align EE → insert 2 cm → latch.
3. Zip path: follow zipper teeth, maintain normal force < 5N.

**Plan JSON:**
{
  "tools": ["unlock_tool", "insert_tool", "push_tool"],
  "params": [
    {"axis": [0.1, 0, 1], "angle": 0.524},
    {"target": [0.25, 0.15, 0.12], "depth": 0.02},
    {"force_limit": 5.0}
  ],
  "retry_policy": {"max_retries": 3, "on_fail": "reorient"},
  "timeout_ms": 500
}
```

### 2.2 采样与裁剪

```python
def llm_plan(obs_state: EdgeState) -> Optional[CloudPlan]:
    prompt = build_prompt(obs_state)
    response = llm.sample(prompt, temperature=0.3, max_tokens=1024)
    try:
        plan = parse_json_from_response(response)
        assert plan_valid(plan, obs_state)
        return plan
    except ParseError:
        return None

def build_prompt(s: EdgeState) -> str:
    return f"""
    Task: {s.task_desc}
    Camera: 4 RGB, Resolution 320x240
    Gripper width: {s.gripper_width}
    Recent τ_ext estimate (contact indicator): {s.tau_ext_est.max():.2f}
    Tool library: {TOOL_DEFS}
    Output ONLY JSON, no extra text.
    """
```

## 3. 在线学习闭环

### 3.1 经验筛选

```python
FAILURE_THRESHOLDS = {
    "abort_rate": 0.5,
    "progress_stalled": 10,  # 帧
    "tau_ext_violate": 25.0,  # N·m
}

def is_failure(traj: Trajectory) -> bool:
    return (traj.aborted_rate > FAILURE_THRESHOLDS["abort_rate"] or
            traj.progress_stall > FAILURE_THRESHOLDS["progress_stalled"] or
            traj.max_tau_ext > FAILURE_THRESHOLDS["tau_ext_violate"])
```

### 3.2 增量微调

```python
# 云端脚本
def online_finetune(fail_buffer: List[Trajectory], step: int) -> Delta:
    optimizer = torch.optim.Adam(π.parameters(), lr=1e-5)
    ewc_penalty = EWC(π, θ_old, fish_mat)
    
    for traj in fail_buffer:
        loss = skill_prediction_loss(π, traj) + lambda_res * residual_loss(π, traj)
        loss = loss + ewc_penalty
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    
    delta = extract_lora_adapters(π)  # 只提取 LoRA 权重
    return delta
```

### 3.3 边缘热更新

```python
def apply_cloud_delta(delta: bytes) -> bool:
    try:
        decoded = lz4.decompress(delta)
        lora_state = torch.load(decoded, map_location='cpu')
        π.load_state_dict(lora_state, strict=False)
        return True
    except:
        return False
```

## 4. 伪代码完整版

### 4.1 边缘控制器（核心）

```python
class EdgeController:
    def __init__(self):
        self.vla = load_vla('molmo-tqr')  # I-13 双时标 VLA
        self.torque_controller = TorqueLoop()  # 1 kHz
        self.tool_table = load_tools()
        self.online_buffer = deque(maxlen=500)
        self.cloud_last_query = time.time()
        self.plan = None
        self.plan_timeout = 3.0

    def get_plan(self, obs):
        if time.time() - self.cloud_last_query > 0.1:
            state = EdgeState.from_obs(obs)
            self.cloud_request_id = send_to_cloud(state)
            self.cloud_last_query = time.time()
        
        if self.plan is None or self.plan_timeout < 0:
            # 本地退化
            self.plan = self.vla.local_plan(obs)
        
        reply = check_cloud_reply(self.cloud_request_id)
        if reply:
            self.plan = parse_cloud_plan(reply)
            self.plan_timeout = len(self.plan.tools) * 0.5  # ms per tool
            return self.plan
        
        self.plan_timeout -= 0.03  # 30 ms tick
        return None  # 用旧 plan

    def torque_loop(self, t, q, qdot):
        if self.plan is None:
            self.vla.encode(obs)
            tool_out = self.vla.get_action(t)
            if tool_out:
                self.plan = tool_out.plan  # 本地计划
        
        active_tool = self.plan.current_tool()
        if active_tool.pre_check(q, self.vla.state):
            τ_cmd = self.torque_controller.step(t, active_tool, q, qdot)
            abort, success = active_tool.monitor(q, τ_cmd)
            if abort or success:
                self.plan.advance()
                record = Trajectory(..., done=success)
                self.online_buffer.append(record)
                if is_failure(record):
                    send_feedback_to_cloud(record)
            return τ_cmd
        else:
            τ_cmd = self.torque_controller.safe_impedance(q)
            self.plan.skip_tool()
            return τ_cmd
```

## 5. 云端服务（简化）

```python
@app.post("/api/plan")
def handle_plan(req: EdgeState):
    plan = None
    try:
        llm_out = llm.generate_plan(req)
        plan = parse(llm_out.json)
        if not validate_plan(plan, req):
            raise ValueError("Invalid plan")
    except:
        plan = fallback_local_plan(req)
    
    return {
        "plan": plan,
        "request_id": req.timestamp,
        "reasoning": llm_out.coT if success else "fallback"
    }

@app.post("/api/feedback")
def handle_feedback(trajectory: Trajectory):
    if is_failure(trajectory):
        failure_buffer.append(trajectory)
    return {"status": "accepted"}

def periodic_finetune():
    if len(failure_buffer) >= 100:
        delta = online_finetune(failure_buffer, global_step)
        push_delta_to_edge(delta)
        failure_buffer.clear()
        global_step += 1
```

## 6. 复杂度表（完整）

| 组件 | 计算复杂度 | 实际延迟 | 资源消耗 |
|---|---|---|---|
| 边缘 VLA 推理 | O(L·d²) | 40–50 ms | GPU L40S, 8 GB |
| 云端 LLM 7B 推理 | O(N·d²) | 80–150 ms | A100 40 GB |
| 云-边缘往返 | - | 50–200 ms (取决网络) | 低 |
| 1 kHz torque环 | O(n) per step | 50 µs | CPU 或 GPU |
| 在线学习更新 | O(|ℱ|·d) | 60–120 s/步 | A100 |

## 7. 正确性论证

**安全**：watchdog 急停、τ_cmd 饱和、工具 pre/post 校验、LLM 返回 timeout 机制 → 云端失联时退化为本地 VLA，torque环不受影响。

**可解释性**：LLM 输出的 CoT 为「为何调用该工具、为何这些参数」；失败可追溯至「LLM 推理错误」或「工具 abort」；调试人员可据此优化。

**收敛性（在线学习）**：EWC 约束 + 小 η + 失败滤波 → θ_t 在低维损失空间收敛；若出现负迁移，回滚。

**与 I-13 兼容**：I-13 的「慢时标工具决议 → 快时标力矩闭环」框架保留；LLM 规划器只在「慢时标」新增「查询云端」路径。

## 8. 实验设计

### 8.1 三阶段实验

| 阶段 | 实验 | 目标 |
|---|---|---|
| Offline (Pre) | LLM 计划生成准确率、格式合规率、Tool 调用映射正确率 | ≥ 85% |
| Sim (仿真) | 云-边缘协同在 1000 条随机轨迹上的成功率、平均计划延迟 | 成功率 ≥ 90%，延迟 ≤ 300ms |
| Eval (远程) | 官方 32 任务 | 成功率提升 ≥ 3 pp，接触密集子任务 ≥ 38% |

### 8.2 消融实验

| 变体 | 描述 | 关键指标 |
|---|---|---|
| I-13 baseline | 纯离线两时标 | 29.7% |
| I-14 cloud-local | 云端退化为本地 | ~29% |
| I-14 LLM-only | LLM 规划 + 本地 torque | ~31% |
| I-14 full | LLM + 在线学习 + 云边协同 | **≥ 32.5%** |

### 8.3 A/B 测试

- **A**：LLM=InternVL-20B (Qwen2.5-VL 结构)
- **B**：LLM=InternVL-9B (更快，推理 60% 延迟)
- **目标**：B 在 `p95 < 250ms` 条件下仍保持 +1.5 pp 提升。

## 9. 资源估算

| 资源 | 需求 |
|---|---|
| LLM 7B | 1×A100/8×GPU 规模训练，7/8 天 |
| 边缘 LoRA 适配 | 1×A10G 或 L40S |
| 在线学习缓冲 | 500 条轨迹 × (state 2KB + traj 5KB) ≈ 3.5 MB |
| 云端存储 | 失败轨迹 1000 条 ≈ 7 GB |

## 10. 本轮最大风险

**LLM 规划器的格式化输出与评测器的网络延迟不可控**：若 LLM 输出非 JSON 或云端延迟 > 300 ms，I-14 退化为 I-13；关键在于「**格式容错 + 超时回退**」的鲁棒设计。
<!-- ARTIFACT:END -->

