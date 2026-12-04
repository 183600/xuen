# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感驱动循环 R1 · 灵感词：低延迟推理 / 视觉问答 / 能耗优化）

**研究对象**：宇树 UniBot-V1 世界挑战赛（unibot.unitree.com）——Unitree G1 人形双臂桌面操作，32 任务通才模型赛道，选手自部署模型、标准化 API 远程评测。

## 0. 本轮检索事实底座（检索日期均为 2026-12-04）

| # | 事实 | 来源 |
|---|---|---|
| F1 | 32 项真实桌面任务（抓取/放置/双手协调），32000 演示 episodes，169 小时数据 | 官网 challenges 页 |
| F2 | 数据为 LeRobot v3.0：30fps、4 相机（头双目 L/R + 双腕）480×640 AV1、Dex1 夹爪 5.5→0.0（开→合）、动作含双臂 7-DoF / 夹爪 / lower_body(15) / pivot(7) / EE 位姿（base/torso 系） | HF G1_Dex1_HangCup 数据卡 |
| F3 | 提交接口：PolicyService（websockets+msgpack）；metadata 声明 control_space(joint\|ee)、obs_delta_indices（决定发送哪些观测+时间堆叠，偏移≤0）、image_resize、action_chunk_size=T_a；get_action 每次返回 (T_a, dim) 动作块，逐步校验 token | GitHub unibot_submission README §1-4 |
| F4 | **逐步响应延迟及其波动会被评测系统记录**，官方可能将其与结果一同展示并用于可信度评估 | 同上 §6 |
| F5 | 评测需开放 N 个连续端口（8765 起，每机器人一个）；可共享单模型后端，但并发调度与状态隔离自理 | 同上 §5 |
| F6 | 官方排行榜「Coming Soon」，暂无公开成功率数字；「榜首 <30%」来自用户简报，**未能官方核实**，列为工作假设 | 官网 leaderboard 页 + 用户简报 |
| F7 | 5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰）来自用户简报；飞书规则文档需登录，待核实 | 用户简报 |
| F8 | Unitree 自家基线家族公开在 HF：UnifoLM-VLM-Base / VLA-Base / VLA-Libero / WMA-0（世界模型）/ ER-1 / ER-Flow / WLA-1.0 | HF API 检索 |
| F9 | 评分含「得分点（满分 100）」分步计分——失败回合仍可获部分步骤分 | 官网 challenges 页 |

**两个被低估的分数杠杆：F4（延迟被记分）与 F9（步骤分部分给分）。**

## 1. 直觉与动机

### 灵感词 → 瓶颈映射

- **低延迟推理**：30Hz 数据率 + 动作块机制下，推理慢不直接扣分，但造成「块饥饿」（机器人执行完一块后干等下一块→僵住），既丢执行窗口又触发 F4 的延迟异常记录；N 路并发（F5）会放大尾延迟。
- **视觉问答**：泛化失败主要发生在语义层（认错目标 / 没注意干扰物 / 未察觉人手进入）。让 VLM 当「异步监控器 + 仲裁器」而非策略本体——补语义鲁棒性，且完全不进 30Hz 关键路径。
- **能耗优化**：单机伺候 N 路并发 + 长时间评测下，热节流是 p99 延迟尖峰的隐形来源 → 把能耗重定义为「延迟方差治理」。

**本轮核心洞察**：三个灵感词可以合成一个系统——轻量 VLA 当数据面（30Hz 出动作块），VQA 当控制面（0.5-1Hz 异步监督仲裁），推理舱保证 N 路端口延迟稳定。VLM 永不阻塞 get_action；泛化语义由控制面补足；步骤分由仲裁层保护；可信度分由推理舱守护。

## 2. 旧清单修剪说明（UB-B16 → UB-V1）

旧三主线（不确定性库检索抓取 / 层次化配置映射 / 双通道记忆蒸馏）建立在「行走 + 人机协作」的赛事误读上，与真实规则冲突：

- 轨迹库 + QP/RefineNet 链路（35-55ms）在 30Hz 动作块端到端接口下是纯延迟负债（与 F4 冲突）→ **删**
- 「人机协作接口」是误读：评测中人是干扰源而非协作伙伴（F7 人为干扰场景）→ **删**
- 保留母题：「不确定性」→ 置信度门控仲裁（并入 INN-2）；「记忆」→ episode 内短期状态机（动作块缓冲 / 重抓计数，并入 INN-1/INN-2）

## 3. 创新点清单（持续迭代）

### INN-1 双速率「数据面 / 控制面」架构 ★主推
- **动机**：小 VLA 快而浅，大 VLM 准而慢；F4 要求延迟稳，泛化要求语义强——两者速率天然互补，强行塞进单模型同步推理是自缚手脚。
- **与现有差异**：现有 VLA 提交（如 UnifoLM 系做法）为单模型同步推理；本方案 30Hz 轻量 VLA（0.3-0.5B，FP8）数据面 + 0.5-1Hz 异步 VQA（7B，INT8）控制面。控制面以协程运行，**永不阻塞 get_action**；数据面在「最近已知 subgoal」条件下出块，陈旧性有界（见产物区 §3.2）。
- **技术可行性**：高。接口层零改动（obs_delta_indices 不变）；语言指令每回合不变（F3）→ 天然支持前缀 KV 缓存。
- **所需资源**：1×48GB GPU；32 任务公开数据集做蒸馏/微调（数据已有，8.8GB/任务级）。
- **落地步骤**：①小 VLA 微调（LeRobot 格式直读）②VQA 输出 schema 设计 ③异步双速率包装器 ④本地 stub 联调 ⑤预约测试时段校准。
- **风险**：R-C1「单模型」规则解释边界（仲裁器是否算第二个模型）——设计上保证核心 VLA 可独立完成全部任务，VQA 只做调制（降速/保持/重抓），可一键关闭。

### INN-2 VQA 步骤分仲裁 ★主推
- **动机**：F9 分步给分；在失败边缘，「保住已得分点」的期望分常高于「赌最后一步」（例：继续冒险堆叠 vs 先安全放置锁分）。
- **与现有差异**：现有方案优化二值成功率；本方案维护已验证得分点集 V_t，在 {继续, 安全放置, 重抓, 保持} 上做期望步骤分 argmax。
- **技术可行性**：中高。VQA 判断「夹爪是否持物 / 目标是否可见」可先用公开数据集重放离线验证（不烧真机额度）。
- **所需资源**：0 额外训练（规则版先行）。
- **落地步骤**：①离线重放评 VQA 状态识别精度 ②仲裁状态机 ③测试时段校准得分点表。
- **风险**：得分点明细未知（F9 只有满分 100）→ 先只启用保守动作（安全放置 / 重抓）。

### INN-3 N 路共享推理舱（并发延迟 SLO）
- **动机**：F5 允许 N 端口共享单后端省显存，但并发互阻塞会打爆 p99（F4 记录波动）。
- **与现有差异**：官方只说「自行处理并发」；本方案给出 EDF 调度（按块饥饿截止期优先）+ 跨回合动作块批处理 + 每回合指令前缀 KV 缓存 + 观测按需降分辨率（image_resize 减负载）。
- **技术可行性**：高（纯工程，vLLM/异步网关）。
- **所需资源**：单机 1-2 GPU。
- **落地步骤**：①N 路异步网关 ②前缀缓存 ③N=8 负载测试。
- **风险**：批处理尾延迟 → SLO 上限拆批。

### INN-4 块内闭环精化（自适应动作块）
- **动机**：T_a 握手期固定——大 T_a 抗饥饿但抗「人为干扰」差，小 T_a 相反（F3/F7 张力）。
- **与现有差异**：块内用预测状态滚动做残差精化（mini-MPC 头），把「反应性」做进块内而非依赖更频繁的 get_action 调用。
- **技术可行性**：中（块内无真实观测，价值取决于预测误差）。
- **所需资源**：1 GPU 数小时。
- **落地步骤**：①T_a 扫描定基线（E1）②残差精化头训练 ③A/B。
- **风险**：预测漂移 → 限制精化幅度上限。

### INN-5 能耗预算与热节流治理
- **动机**：长时间评测 GPU 热节流 → p99 尖峰 → F4 可信度受损；功耗上限是便宜保险。
- **与现有差异**：把「能耗优化」重定义为「延迟方差治理」；副产品报告 J/成功步骤作为效率指标。
- **技术可行性**：高（nvidia-smi 功耗帽、FP8/INT8、CUDA graphs）。
- **所需资源**：0 额外数据。
- **落地步骤**：①功耗基线测量 ②量化 ③2 小时持续负载 A/B（E5）。
- **风险**：量化精度损失 → 小 VLA 先过离线动作 MSE 回归门禁。

### INN-6 运动能耗正则（观察项，易修剪）
- **动机**：G1 双足站立操作，剧烈臂动作经躯干耦合诱发晃动 → 掉物体 / 丢分；动作空间有 lower_body(15)/pivot(7) 可做姿态锚定（F2）。
- **与现有差异**：微调时加 jerk 惩罚 + pivot 锚定，不改控制器。
- **技术可行性**：中。
- **所需资源**：微调算力内嵌。
- **落地步骤**：E1/E3 之后视结果决定。
- **风险**：过度平滑损伤接触类任务（插线/挂杯）果断性；小权重使用。

## 4. 清单状态

| 点 | 状态 | 下一步 |
|---|---|---|
| INN-1 | 新增·主推 | 蒸馏小 VLA + 异步包装器 |
| INN-2 | 新增·主推 | E2 离线重放验证 |
| INN-3 | 新增 | E4 负载测试 |
| INN-4 | 新增·观察 | E1 后再决定 |
| INN-5 | 新增 | E5 |
| INN-6 | 观察·易修剪 | 视 E1 结果 |

## 5. 来源清单（检索日期 2026-12-04）

1. UniBot 官网首页 / 挑战赛页 / 排行榜页：https://unibot.unitree.com（challenges.html、leaderboard.html）
2. 提交模板与接口规格（§1-6）：https://github.com/unitreerobotics/unibot_submission
3. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；样例数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
4. Unitree 模型家族（HF API 检索）：https://huggingface.co/unitreerobotics
5. 飞书规则文档（需登录，未核实）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. 用户简报（榜首 <30%、5 类泛化场景）——工作假设，待后续轮次核实
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R1 产物：UMB-S1 双速率监督式操作系统（Dual-rate Supervised Manipulation System）

承接想法区 UB-V1 R1 的主推组合 INN-1（双速率架构）+ INN-2（VQA 步骤分仲裁）+ INN-3（N 路共享推理舱），INN-4/5/6 作为工程支线。

## 0. 事实底座

同想法区 F1-F9（检索日期 2026-12-04）。三个设计输入：F3（动作块接口）、F4（延迟被记分）、F9（步骤分部分给分）。

## 1. 系统总览

```
┌────────────────────── 选手侧单机（1-2 × 48GB GPU）──────────────────────┐
│                                                                         │
│   控制面（0.5-1Hz，异步协程）           数据面（30Hz 关键路径）          │
│  ┌───────────────────────┐             ┌──────────────────────────┐     │
│  │ VQA 监督器（7B INT8）  │  subgoal    │ 轻量 VLA（0.5B FP8）      │     │
│  │ ·目标可见性/2D框       │ ─────────→  │ ·条件：obs+subgoal+指令   │     │
│  │ ·夹爪持物状态          │  (有界陈旧)  │ ·输出 (T_a, dim) 动作块   │     │
│  │ ·人手出现检测          │             │ ·p99 < 100ms             │     │
│  │ ·得分点核验 V_t        │             └──────────────────────────┘     │
│  │ ·仲裁{继续/安全放置/    │                                              │
│  │   重抓/保持}           │             ┌──────────────────────────┐     │
│  └───────────────────────┘             │ 推理舱：端口 8765..8765+N-1│     │
│                                        │ ·EDF 调度·前缀 KV 缓存     │     │
│  仲裁状态机（episode 级状态）           │ ·跨回合批处理·状态隔离     │     │
│  V_t 得分点集合 / 重试计数 / 限幅器     └──────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
      ↑ websockets + msgpack（PolicyService 协议）         ↓ N 个评测机器人
```

三条设计公理：
- **A1** 数据面永不等待控制面（陈旧性有界，§3.2）
- **A2** 任何模块失败可降级：VQA 挂 → 纯 VLA 继续跑；仲裁挂 → 只执行「继续」
- **A3** 延迟预算优先保 p99 与方差，而非均值（F4 记录波动）

## 2. 接口对齐（逐条对齐 GitHub README §1-4）

### 2.1 metadata 声明

```json
{
  "control_space": "ee",
  "obs_delta_indices": {
    "observation.language": [0],
    "observation.images.cam_left_high":   [-3, 0],
    "observation.images.cam_right_high":  [-3, 0],
    "observation.images.cam_left_wrist":  [0],
    "observation.images.cam_right_wrist": [0],
    "observation.state.left_ee_pose_gripper_base":  [-2, 0],
    "observation.state.right_ee_pose_gripper_base": [-2, 0],
    "observation.state.left_gripper":  [-2, 0],
    "observation.state.right_gripper": [-2, 0]
  },
  "image_resize": {
    "observation.images.cam_left_high":   [224, 224],
    "observation.images.cam_right_high":  [224, 224],
    "observation.images.cam_left_wrist":  [128, 128],
    "observation.images.cam_right_wrist": [128, 128]
  },
  "action_chunk_size": 16,
  "token": "<官方签发>"
}
```

设计取舍：
- **control_space=ee**：数据集直接提供 EE 目标位姿监督（F2），7-DoF 联合空间学习负担更大；E1 同时验证 joint 模式作回退（R-C6）。
- **图像降采样**：原始 4×480×640×3 ≈ 3.7MB/步，降采样后 ≈ 0.7MB/步，msgpack 序列化与网络传输耗时显著下降（低延迟第一杠杆，零训练成本）。
- **T_a=16**：初始猜测，E1 扫描 {4,8,16,32} 后定。
- **不订阅 lower_body/pivot 观测**（降负载）；动作里 `action.pivot` 按共享键要求返回数据集统计的默认姿态或零向量（E1 验证）。

### 2.2 get_action 伪代码

```python
class UMBS1Policy:
    def __init__(self):
        self.vla = VLA_FP8()              # 数据面：0.5B，CUDA graphs 预热
        self.vqa = VQASupervisor_INT8()   # 控制面：7B，vLLM 批处理
        self.arbiter = ScoreArbiter()     # 仲裁：纯规则 <1ms
        self.state = None                 # 每 episode 独立（R-C3 状态隔离）

    @property
    def metadata(self): ...               # §2.1

    def reset(self):
        self.state = {"step": 0, "subgoal": DEFAULT_SUBGOAL,
                      "subgoal_ts": -inf, "V_t": set(), "retries": 0,
                      "lat_log": []}
        self.vqa.warm_prefix(self.state)  # 指令前缀 KV 缓存预热（指令每回合不变，F3）
        return {"ok": True}

    def get_action(self, obs):
        t0 = time.perf_counter()
        # 1) 控制面只读：取最近已完成的 VQA 结果，绝不阻塞（A1）
        sg, flags = self.vqa.latest_or_default(self.state)
        # 2) 廉价哨兵：腕相机帧差能量超阈值（疑似人手/干扰）→ 立即 guarded hold
        if flags.motion_spike(obs):
            return self._hold_chunk()     # 重复当前 EE 位姿，最安全动作
        # 3) 数据面推理（唯一关键路径）
        chunk = self.vla.act(obs, sg)     # (T_a, dim)，FP8 + CUDA graphs
        # 4) 仲裁层低开销修正（无 VLM 调用）
        chunk = self.arbiter.modify(chunk, self.state, gripper_state(obs))
        # 5) 异步发起下一轮 VQA（若到期且后端空闲，fire-and-forget）
        self.vqa.maybe_submit(obs, self.state, now=t0)
        self._track_latency(t0)           # 自测延迟，喂给 EDF 调度与日志
        return self._pack(chunk)
```

### 2.3 VQA 输出 schema（控制面 → 数据面）

```json
{
  "target_visible": true,
  "target_bbox_2d": [x1, y1, x2, y2],
  "left_grasp": "empty|holding",
  "right_grasp": "empty|holding",
  "human_hand_present": false,
  "scene_matches_instruction": true,
  "checkpoint_done": ["pick", "move"],
  "confidence": 0.83
}
```

## 3. 形式化

### 3.1 块饥饿与占空比（低延迟推理）

设控制频率 f=30Hz（F2），动作块长 T_a，单次服务时长 S=网络+编码+推理+回传。机器人执行一块耗时 t_exec = T_a/f；串行模式下周期 C = t_exec + S，占空比 D = t_exec/C。稳定性要求：

    p99(S) ≤ T_a/f − m，安全余量 m≈50ms

- T_a=16：t_exec≈533ms → p99(S) 预算 ≈ 483ms（工程上宽松）
- T_a=4：t_exec≈133ms → 预算 ≈ 83ms（必须量化+CUDA graphs）
- F4 关注波动 → 目标是 var(S) 小：禁 GC 尖峰、启动预热、锁定批大小

### 3.2 控制面陈旧性界

VQA 周期 P_c、耗时 C_v，subgoal s_k 在 [τ_k, τ_k + P_c + C_v] 内有效，陈旧度 Δ = P_c + C_v（P_c=1s、C_v≈0.5s → Δ≤1.5s）。设人为干扰到达率 λ_h，陈旧窗口内处于未感知状态的概率上界 1 − e^(−λ_h·Δ)。对策：数据面侧廉价运动能量哨兵（§2.2 步骤2）超阈值 → 立即 guarded hold，不等 VQA——把「陈旧窗口」的最坏后果压缩为一次安全停顿。

### 3.3 期望步骤分仲裁（视觉问答）

得分点 g_1..g_m（满分 100，F9），V_t 为已核验完成集。动作集 A = {continue, safe_place, retry_grasp, hold}，VQA 给状态估计与置信度 c。规则版仲裁：

    if c < c_min:                    → hold          （视觉不明，最保守，保分）
    elif holding 且 p_place < p_th 且 pick ∈ V_t:
                                     → safe_place    （锁定放置分，放弃剩余风险步骤）
    elif grasp_state 与动作意图冲突:  → retry_grasp   （重抓状态机，≤ n_max 次）
    else:                            → continue

学习版（后续轮）：在数据集上训练得分点达成概率头，输出各 checkpoint 的 P(done)，仲裁改为期望分 argmax。

### 3.4 能耗 → 延迟方差链（能耗优化）

功耗帽 P_cap 使 GPU 温度稳定低于阈值 → 无热节流 → var(S) 下降 → F4 波动指标改善。量化部署：FP8 数据面（0.5B ≈ 0.5GB 权重）+ INT8 控制面（7B ≈ 7GB），单 48GB 卡同载并留 N 路批处理余量。效率指标：J/块 = ∫P dt / 块。

## 4. 复杂度 / 延迟预算表

| 模块 | 预算 | 说明 |
|---|---|---|
| 观测接收 + 反序列化（降采样后） | 3-6ms | 3.7MB→0.7MB/步 |
| VLA 数据面前向（0.5B FP8, T_a=16） | 30-60ms | CUDA graphs + 指令前缀 KV 复用 |
| 仲裁修正 | <1ms | 纯规则 |
| 异步 VQA（7B INT8，≤1 次/秒/回合） | 0（不阻塞） | 与数据面重叠，跨回合批处理 |
| 网络往返 | 1-3ms | 局域 |
| **总 p99** | **<100ms** | T_a=16 预算 483ms，余量充足 |
| 显存 | VLA 0.5GB + VLM 7GB + KV <10GB | 48GB 卡余量充足 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-C1 | 「单模型」规则 vs VQA 控制面 | 核心 VLA 可独立完成全任务；VQA 只调制不替代；赛前向官方确认 | 一键关闭 VQA，纯 VLA 提交 |
| R-C2 | VQA 幻觉触发误仲裁 | 置信度门控 c_min + 仲裁动作白名单（仅保守动作） | 关闭仲裁 = 只 continue |
| R-C3 | N 路并发 p99 尖峰 / 状态串扰 | EDF + 批上限 + 锁定批大小 + 每 episode 状态字典严格隔离 | 每端口独立进程（官方方案 1） |
| R-C4 | T_a 选择失误 | E1 扫描 {4,8,16,32} | 取官方示例默认 8 |
| R-C5 | 量化精度损失 | 离线动作 MSE 回归门禁 | 回退 BF16 |
| R-C6 | ee 模式不可行 | E1 同时测两种 control_space | 切 joint |
| R-C7 | 未核实项（<30% 榜首、5 泛化场景、得分点明细） | 每轮检索更新；runs 页上线后抓取 | 不依赖未核实假设做设计 |

## 6. 实验设计

### E1 接口级 T_a 扫描（本地 stub，零真机成本）
- 数据：example_env 随机观测 + 注入延迟 {30, 60, 120, 300, 800}ms
- 假设：T_a=16 在 p99 S≤300ms 时占空比 ≥90%；T_a=4 时 <70%
- 指标：占空比 D、块饥饿率、p50/p99 S、动作格式校验通过率

### E2 VQA 状态识别离线重放（公开数据集，不烧真机额度）
- 数据：32 任务各抽 20 episodes，按步切帧（LeRobot viewer/parquet 直读）
- 假设：夹爪持物状态 VQA 判别 F1 ≥0.9；人手检测召回 ≥0.85（数据集无人手 → 合成增强 / 留待测试时段实测）
- 指标：F1、按任务类别分解、误判方向分析（漏报 vs 误报）

### E3 小 VLA 蒸馏基线（公开数据集）
- 数据：32 任务 32000 episodes，留出 10%
- 基座：UnifoLM-VLA 系开源权重或 LeRobot 内置小模型（SmolVLA 级）
- 假设：0.5B 模型 held-out 动作 MSE ≤ 大模型 +20%，p99 前向 ≤60ms
- 指标：MSE、短时域 rollout 误差、吞吐

### E4 并发负载测试（N=8 模拟端口）
- 假设：8 并发下 p99 S ≤150ms（批处理 + 前缀缓存）
- 指标：p99、抖动、显存、J/块

### E5 热节流 A/B（2 小时持续负载）
- 假设：功耗帽 250W vs 无帽，p99 S 尖峰次数下降 ≥80%
- 指标：温度曲线、p99 分布、J/成功块

## 7. 与榜单头部（工作假设 <30%）的差距逻辑

失败三类来源 → 三个对应组件：
1. 语义泛化失败（认错/没看见）→ 控制面 VQA 补足
2. 执行中途僵住 / 交互异常 → 数据面 p99 + 占空比 + 推理舱
3. 临门一脚崩盘（最后步骤高风险）→ 仲裁保分

不追求单点大模型，追求**分数构成**（成功率 × 步骤分 × 可信度）的系统级优化。

## 8. 来源清单（检索日期 2026-12-04）

1. https://unibot.unitree.com（index/challenges/leaderboard）
2. https://github.com/unitreerobotics/unibot_submission（README §1-6、example_policy.py）
3. https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
4. https://huggingface.co/unitreerobotics（HF API：UnifoLM 家族）
5. 飞书规则文档（需登录，未核实）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. 用户简报（榜首 <30%、5 类泛化场景）——工作假设
<!-- ARTIFACT:END -->