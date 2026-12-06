# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-6（GRIP-TICK / 策略设备 Policy Appliance）完整算法设计

## 1. 算法名称
**GRIP-TICK**：**GR**IP **I**nstance **P**rior × **T**ick-locked **I**nstrumented **C**ontrol **K**ernel；发布名 **Policy Appliance（策略设备）**；算法编号 SC2M-6。
= 上一轮 SC2M-5 的继承修正版：材料板思想降级为**任务族配置表**；E-Front 降级为本地自评统计；JOE 裁剪（其平滑价值由 Shape-1 在输出侧等价继承）；AFW+SRA 飞轮与预算早退保留并合并进 TICK。三个新组件：**GRIP**（实例感知前端：MIX-Board 增强飞轮 + GRIP-Head 掩码先验）× **TICK**（定拍执行内核：TickLock 调度 + Shape-1 整形）× **EP-ROS**（运行时：生命周期状态机 + bag 记录 + Fleet Server 步齐批）。

## 2. 核心思想（五句）
1. **GRIP**：32×1k 演示全是固定布置（F-A6），泛化三轴（干扰物/背景/未见物品）是纯视觉 OOD——用 Grounded-SAM2 伪标注 + 非接触帧实例级复制粘贴合成增广（动作标签逐帧继承、零人力），再把掩码蒸馏成策略的空间结构先验（C1+C2）；
2. **TICK**：官方显式记录每步延迟波动与动作统计规律（F-A5）——请求到达即返回预取 chunk（恒定 <5ms），推理异步进 chunk 执行窗口，超时走降级链，输出过轨迹整形（限速/限加速/C¹ 端点连续），把"可信度"从被动合规变成主动设计（C3+C4）；
3. **EP-ROS**：reset() 是官方生命周期挂点（F-A10）、N 端口状态隔离是官方点名难点（F-A4）——episode 状态机 + 全量 bag 落盘（离线分割归因）+ 主备热切换 + N 端口共享单份模型步齐批（C5+C6）；
4. 修剪继承：任务级材料板 → 任务族配置表（chunk 长度/分辨率/堆叠/掩码类别），先验来源 = 6 任务族 × 本地自评；全程无传感反馈假设，所有创新不依赖官方回传任何过程量；
5. 交付形态 = 一台"设备"：单份权重 + 确定性节拍 + 状态租约 + bag 黑匣子，评测预约窗口内零人工干预。

## 3. 系统架构与数据流

```
评测器(N机器人) ──websockets──> [EP-ROS 运行时]
   │  每端口 8765+k：endpoint → episode 租约表 {k: (历史帧缓冲, 隐状态, 账本, 降级计数)}
   │  reset() → 状态机 EP_ACTIVE；bag 记录器开启（延迟/obs摘要/动作/掩码/置信）
   ▼
[TICK 定拍执行内核]  get_action(obs) 被调用：
   ├─ ① 租约登记 obs → 历史帧环形缓冲（obs_delta_indices 自管堆叠）
   ├─ ② 若预取 chunk 就绪：立即返回（恒定 δ_ret ≈ RTT + 反序列化 <5ms）
   ├─ ③ 若未就绪（模型慢）：降级链 = 常速外推(≤k步) → 冻结 → T_a 减半重试
   ├─ ④ Shape-1 整形：临界阻尼低通 + 限速限加速 + 与上 chunk 尾点 C¹ 匹配
   └─ ⑤ 异步发起下一 chunk 预取（进 Fleet 批队列）；质心纠偏 Δx_d 注入目标
[Fleet 推理后端]（单份模型显存）
   └─ 步齐批：聚合各端口预取请求 → batch 推理 → 分发回各租约
[GRIP 感知前端]（训练期离线 + 推理期轻头）
   ├─ 离线：Grounded-SAM2 伪标注 → MIX-Board 三轴合成 → 联合训练
   └─ 在线：GRIP-Head 掩码 → token 拼接 + bbox attention bias + 质心纠偏
```

## 4. 形式化定义

### 定义 1（TickLock 定拍调度）
设执行器每步周期 τ_step = 1/f_ctrl（数据集 30fps，F-A7；f_ctrl 待核实 R-A4），chunk 长度 $T_a$。相邻两次 get_action 调用间隔 $= T_a \tau_{\rm step}$，即**预取窗口**：
$$W_{\rm prefetch}(T_a) = T_a \tau_{\rm step} \ge \tau_{\rm inf} + \tau_{\rm m},\qquad \tau_{\rm m} = 0.5\,\tau_{\rm inf}$$
自适应长度：$T_a^*(k, s) = \mathrm{clip}\big(\lceil (\tau_{\rm inf}+\tau_{\rm m}) \hat f_{\rm ctrl}\rceil,\ T_{\min}(s),\ T_{\max}(s)\big)$，其中 $\hat f_{\rm ctrl}$ 由相邻调用时间戳 EWMA 估计，$s$ 为任务段（接近段 $T_{\max}$、接触段 $T_{\min}$；段由 GRIP 掩码质心距离与夹爪开度判别）。**任务族配置表**（继承材料板思想）按 6 任务族 × 段给 $(T_{\min}, T_{\max}, K_{\rm mask}, \text{分辨率})$。
降级链（预取未在 $W_{\rm prefetch}$ 内完成）：
$$\text{Level-1 常速外推}(\le k_{\rm ext}=4\text{ 步}) \to \text{Level-2 冻结}(\dot q=0) \to \text{Level-3 } T_a \leftarrow T_a/2 \text{ 并重试}$$
降级计数写入 bag；连续 2 episode 触发 Level-2 以上 → 本地告警（评测外处理）。

### 定义 2（Shape-1 轨迹整形器）
对返回 chunk 的每维动作 $q$（joint 7×2 或 ee 6×2 + 夹爪 + pivot）：
$$\tilde q_t = \alpha \tilde q_{t-1} + (1-\alpha) q_t,\quad \alpha = \frac{2-\omega_0 \tau_{\rm step} - \sqrt{(2-\omega_0\tau_{\rm step})^2 - 4(1-\omega_0 \tau_{\rm step})}}{2}\ (\text{临界阻尼二阶，} \omega_0 = 2\pi \cdot 2\,\text{Hz})$$
$$|\tilde q_t - \tilde q_{t-1}| \le v_{\max}\tau_{\rm step};\quad |\tilde q_t - 2\tilde q_{t-1} + \tilde q_{t-2}| \le a_{\max}\tau_{\rm step}^2;\quad \dot{\tilde q}_{T_a-1}^{\rm chunk} = \dot{\tilde q}_{0}^{\rm next\ chunk}\ (\text{C}^1\ \text{端点匹配})$$
带宽选择论证：人手桌面操作主频 <2Hz，ω₀=2π·2Hz 下相位滞后 <1 步（τ_step=33ms），误差可忽略而高频抖动（chunk 边界跳变、量化噪声）衰减 ≥20dB/十倍频。**零传感依赖、O(1)/步、纯输出侧**——这是 F-A9 修正后控制创新的全部合法空间。

### 定义 3（GRIP-Head 掩码先验）
类别集 $\mathcal C = \{\text{target}\} \cup \{\text{distractor}_1.._4\} \cup \{\text{gripper}_L, \text{gripper}_R\} \cup \{\text{table}\}$（K=8）。教师标注：Grounded-SAM2，文本提示 = 语言指令名词短语（解析 episode 指令，F-A10）+ 固定提示集 {"gripper","hand","table"}；每 episode 均匀抽 8 帧 × 32.7k ≈ 26 万帧。学生头：共享视觉塔特征 → FPN 轻头 → 掩码 logits；$\mathcal L_{\rm seg} = \sum_{c} \mathrm{Dice}_c + \lambda \mathrm{BCE}_c$。注入：(a) 掩码池化 token 与视觉 token 拼接进 cross-attention；(b) bbox 内视觉 token attention bias $+b_{\rm attn}$。**质心纠偏**（接近段启用）：$\Delta x_d = K_v \, \mathrm{clip}\big(c_t - c_{\rm ref},\ \pm \Delta_{\max}\big)$，$c_t$=目标掩码质心，$c_{\rm ref}$=上 chunk 质心参考；$K_v$ 小增益、限幅——离散化视觉伺服，修正旧观测开环漂移（R-A1 的对策）。头开销 <5ms@240×320（image_resize 自控分辨率，F-A4）。

### 定义 4（MIX-Board 复制粘贴合成）
输入 = episode 视频 + 教师掩码序列。接触判别：$\text{contact}(t) = \mathbb 1[g_t < \theta_g \wedge \|p_{\rm ee}(t) - c_t(t)\| < d_{\rm th}]$（夹爪开度 + EE-质心距离，F-A7 可得）。
- 轴 1 背景：桌面外区域 inpaint / 桌布贴图库替换；
- 轴 2 干扰物：从跨任务实例库（32 任务全部目标抠图，F-A6 是天然实例库）贴入非目标区，n∈{2,4,8}，含 30% 半遮挡；
- 轴 3 外观：目标 HSV/纹理/光照变换（几何不变）。
约束：接触帧仅允许轴 1/3；非接触帧允许全部。标签：动作逐帧继承；接触标签按合成后掩码重算。训练混合：真实:合成 = 1:1 起步，扫描 {1:0.5, 1:1, 1:2}。归入 AFW+SRA 飞轮作为零人力第三数据源（前两源 = 官方数据集 + ≤10% 主动标注，继承）。

### 定义 5（EP-ROS 运行时）
状态机：`IDLE → (reset()) EP_ACTIVE → (episode 判定/下一 reset) EP_END → IDLE`；EP_ACTIVE 期间 bag 记录（时间戳、调用延迟、动作、掩码置信、降级计数、chunk 边界速度跳变）；EP_END 落盘。**SEG-Postmortem**（离线）：bag 帧过 GRIP-Head → 失败相归因（接近/抓取/搬运/放置：按质心距离-开度状态轨迹切段，失败段 = 掩码轨迹突变的段）→ 反哺 C1 数据补采与配置表。**主备热切换**：主 = VLA（UnifoLM-VLA-Base 微调，F-A8），备 = 轻量 BC 抓放策略；触发 = 主模型置信 < θ_fb（迟滞 0.2，连续 3 chunk）或降级 Level-2 连续触发；两模型输出统一过 Shape-1（R-A5）。合规性挂 R6 待核实，默认关闭上线。

### 定义 6（Fleet Server 步齐批）
N 端口 endpoint（8765..8765+N−1）→ 租约表隔离（历史帧缓冲/隐状态/账本/降级计数，键 = 端口号）；共享单份模型。批调度：各端口预取请求落在 $W_{\rm prefetch}$ 窗口内 → 按到达齐批（batch = 当前活跃预取数，上界 N），批内 padding 对齐；推理完成即分发。显存 = 1 份模型 + O(N) 租约状态（KB 级）。N=3（官方示例值）时批均值 ≥2、单端口隔离测试通过即视为安全。

## 5. 算法伪代码

### 训练阶段（离线，评测前）
```python
# D1 教师伪标注（一次，2 GPU·天）
for task in TASKS_32:                                  # F-A6 任务清单
    prompts = parse_noun_phrases(task.instruction) + FIXED_PROMPTS
    frames  = sample_uniform(task, per_ep=8)           # ≈26 万帧
    masks   = grounded_sam2(frames, prompts)           # 置信过滤 + 夹爪规则校正
    instance_bank += crop(masks['target'])             # 跨任务实例库

# D2 MIX-Board 合成（0.5 人周 + 1 GPU·周）
for ep in episodes:
    for t in non_contact_frames(ep):                   # 定义 4 接触判别
        aug = compose(bg_swap, paste(instance_bank, n~U{2,4,8}, occl=0.3),
                      hsv_shift(target))
        yield (aug, ep.action[t])                      # 动作标签逐帧继承

# D3 联合训练
policy = finetune(UnifoLM_VLA_Base, real + synth(1:1), AFW_SRA_weights)  # 飞轮继承
grip_head = distill(policy.visual_tower, masks, loss=Dice + λ·BCE)       # 定义 3
# D4 任务族配置表（继承材料板思想，本地自评台架离线统计）
for family in 6_families:  cfg[family] = calibrate(T_min,T_max,K_mask,res,
                                                   postmortem_stats)     # 定义 1/5
```

### 推理阶段（每 tick，由评测器驱动）
```python
# === EP-ROS endpoint（每端口） ===
def reset():                                            # 官方挂点 F-A10
    lease = new_lease(port)                             # 清历史/隐状态/账本/降级计数
    state = EP_ACTIVE; bag.open(port, lease.id)

def get_action(obs):                                    # 目标：恒定返回延迟
    lease.push(obs)                                     # ① 历史帧环形缓冲
    chunk = lease.prefetch.pop()                        # ② 预取就绪？
    if chunk is None:
        chunk = degrade(lease)                          # ③ 外推≤4步 → 冻结 → T_a/2
        lease.degrade_cnt += 1
    chunk = shape1(chunk, lease.last_tail)              # ④ 整形+C¹ 端点匹配
    bag.log(latency, chunk, lease.mask_conf)
    schedule_prefetch(lease)                            # ⑤ 异步进批队列（不阻塞返回）
    return chunk

# === Fleet 推理后端（共享单份模型） ===
def prefetch_worker():
    while True:
        batch = collect_ready_leases(window=W_prefetch) # 步齐批（定义 6）
        outs = model.infer(batch, cfg[family_of(batch)])# GRIP-Head 掩码同批输出
        for lease, out in zip(batch, outs):
            delta = centroid_correction(out.mask, lease)  # 接近段启用（定义 3）
            lease.prefetch.put(out.chunk + delta)
```

## 6. 复杂度与延迟预算

| 项 | 量 | 说明 |
|---|---|---|
| 返回延迟 δ_ret | ≈ RTT + msgpack 反序列化 + 整形 O(1) ≈ **<5ms 恒定** | 与 τ_inf 解耦；F-A5 可信度项直接变现 |
| 预取窗口 | T_a·τ_step：T_a=8, 30fps → 264ms | τ_inf=80–150ms 的 VLA 单批可容纳；批 N=3 时 ~×1.5 仍 < 窗口（步齐批摊薄） |
| GRIP-Head | <5ms @240×320 | 蒸馏轻头；image_resize 自控（F-A4） |
| Shape-1 | O(1)/步，微秒级 | 纯输出侧 |
| 显存 | 单份模型 + O(N) 租约（KB 级） | Fleet Server；N 份方案的 1/N |
| 参数增量 | GRIP-Head ≈ +2M；TICK/EP-ROS 零参数 | 底盘 = UnifoLM-VLA-Base（F-A8） |
| 训练成本 | 伪标注 2 GPU·天 + 合成 1 GPU·周 + 微调（底盘常规） | 合成数据零标注人力 |

## 7. 实验设计（本地可测；官方榜单 Coming Soon，F-A3，故全部设本地判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E-A | 延迟稳定性（TickLock on/off，官方 run_server+run_client 环境） | p50/p99/抖动 σ | TickLock on：p99−p50 ≤5ms 且 σ≤2ms；off 作为对照 |
| E-B | 动作平滑（Shape-1 on/off） | chunk 边界速度跳变、加加速度谱 | 边界跳变 ≤0.5×（off）；主频段增益平坦（<2Hz 衰减 ≤1dB） |
| E-C | 降级链韧性（注入 τ_inf 尖刺 200–800ms） | episode 存活、REJECT 次数 | 100% episode 完成；ACTION REJECTED = 0 |
| E-D | MIX-Board 增强收益（底盘 ± 合成 1:1，本地复现台架） | 干扰物/背景/未见物品三轴 SR | 三轴平均 +≥5pp；真实轴不回退 >1pp |
| E-E | GRIP-Head 消融（±掩码先验、±质心纠偏） | 未见物品 SR、头开销 | +≥3pp；开销 ≤5ms；伪掩码噪声敏感性（±20% 标签噪声下收益仍 >0） |
| E-F | 并发压力（N=3 端口同时预取） | 批推理 vs 串行 | 每端口 δ_ret p99 ≤10ms；批均值 ≥2；无队头超窗 |
| E-G | 状态隔离（交错 reset 双 episode） | 租约串扰 | 历史/账本零串扰（断言级测试） |
| E-H | 端到端（官方 example 全流程 + N=3） | 合规性 | 零 REJECT、token 校验通过、两 control_space 均可跑 |
| E-I | 任务族配置表（6 族 × 段 chunk 策略） | 步骤分（更短步数完成） | 平均步数 −10% vs 固定 T_a=8 |

## 8. 风险与回退（对应想法区 §4）

R6 合规 → 热备默认关闭、合成仅训练；R-A1 开环误差 → 分段 chunk + 质心纠偏 → 回退同步推理；R-A2 域差 → 非接触帧限定 + 混合比扫描 → 仅背景轴；R-A3 掩码噪声 → 抽检/置信过滤/规则校正 → 弱标签降权；R-A4 f_ctrl 未知 → EWMA 自估计 → 固定 T_a=8；R-A5 切换抖动 → 迟滞 + 统一整形 → 关闭热备；R-A6 队头阻塞 → 步齐批 + 优先级 → 每端口独立小模型。

## 9. 待核实清单（下轮优先）
1. 参赛手册原文（飞书）：合成数据/自采数据/多模型组件合规边界、每步执行频率 f_ctrl、obs 相机与数据集的键名对应（cam_*_high ↔ head_stereo_*）、步骤分精确定义；
2. 榜单开启后：头部方案的延迟分布与失败模式（对照 GRIP-TICK 的 tick 统计）；
3. UnifoLM-VLA-Base 与 UnifoLM-WMA-0-Base 的权重规模/许可（world model 候选立项前置）。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 实例感知 / 定拍执行 / 策略设备化运行时）· session r3 · 第 1 轮

**本轮随机灵感词**：嵌入式系统、实例分割、机器人操作系统
**上一轮基础**：SC2M-5（TEMPO-SCOPE = 材料板稀疏路由 × 在线后验排行榜 E-Front × 场景收缩 Scene-Ont × JOE 观测器，底盘 AFW+SRA 飞轮与预算早退）。本轮**不推倒重来，但先做强制事实审计**：联网核实发现上一轮三条关键"事实"（F16 回合末成败/违例记录可回传、F17 编码器噪声/力矩链路、F18 任务元数据四属性）**均无法从官方渠道核实**，其中力矩级设计与官方接口的"目标位置伺服"语义直接冲突——因此本轮做**修剪**（降级 E-Front、裁剪 JOE、轻量化 Scene-Ont），并把三个灵感词注入到经核实的三处官方痛点上：交互质量可信度（F-A5）、N 端口并发部署（F-A4）、5 类泛化场景（F-A1）。检索确认用户所指即宇树 UniBot 世界挑战赛（unibot.unitree.com），无需改道。

## 0. 赛事核实 v6（检索日期均为 2026-12-06；F-A 系列为本轮新增）

| # | 本轮核实事实 | 来源 | 与本轮的关联 |
|---|---|---|---|
| F-A1 | 单模型多任务泛化操作评测；抓取/放置/双手协调；排行榜按平均成功率与步骤分综合排序 | [unibot.unitree.com](https://unibot.unitree.com) 首页 | 排名 = SR 主 + 步骤分（快而稳的短步骤得分）→ "快"与"稳"同权 |
| F-A2 | 32 真机桌面任务 / 32000 episodes / 169 小时；参赛 = 部署 observation→action API，预约时段后平台**自动连接真机**评测，结果实时上榜 | [challenges.html](https://unibot.unitree.com/challenges.html) | 评测是预约制真机窗口，无法在线迭代 → 离线准备质量决定一切 |
| F-A3 | **排行榜与运行记录页均"Coming Soon"**；用户提示"榜首 <30%"无法从官方渠道核实，按用户给定先验处理 | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html) | 无头部方案可分析 → 押注"与底盘无关的确定性收益"（工程稳态 + 感知泛化） |
| F-A4 | 接口 = 单 policy 类 {metadata, get_action(obs), reset()}；obs 目录固定枚举（4×480×640 RGB 相机、双臂 7×2、EE pose 6×2、夹爪 1×2、下肢 15、语言指令无时间轴）；obs_delta_indices 决定发送键 + 历史帧堆叠；image_resize 可降分辨率；action_chunk_size = T_a 步依序执行；N 台机器人随机顺序、N 个连续端口（8765 起）；部署两法：每端口独立进程（N 份显存）vs 共享后端（须自行解决并发 + 状态隔离） | [github.com/unitreerobotics/unibot_submission](https://github.com/unitreerobotics/unibot_submission) README §1–5 | 三个灵感词全部落在这份规范上（§2）；share-one-model 的并发/隔离正是官方点名难点 |
| F-A5 | 评测全程记录**每步响应延迟与波动、返回动作的统计规律**，可与成绩一同展示；官方建议：延迟稳定、动作格式良好无异常离群、避免不规则交互模式 | 同上 README §6 | "交互质量"是显式可信度维度 → 嵌入式定拍执行直接变现 |
| F-A6 | 官方数据集 32 个 G1_Dex1_* 任务：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine；每任务 ~1k episodes（总 ~32.7k） | [HF collection unibot-v1-challenge-dataset](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) | 任务面 = 刚性抓放/可变形/插拔/动态分拣/收纳排列/精细操作六族 → 实例分割类别按并集设计 |
| F-A7 | 数据为 LeRobot v3.0：30fps、4 相机 AV1 640×480（head_stereo_left/right 矫正 + wrist×2）、Dex1 夹爪 1 维（5.5→0.0 开→合）、动作含 pivot[7]；~194,564 行/1.04k episodes ≈ 6 s/episode | [G1_Dex1_HangCup 数据卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) | 30fps → 每步执行周期 ~33ms → get_action 计算预算可直接推导（产物 §6）；1 维夹爪 → 抓取成败高度依赖 EE 位姿精度 → 掩码纠偏价值高 |
| F-A8 | Unitree 开源底座模型家族公开可下载：UnifoLM-VLA-Base/-Libero、UnifoLM-WMA-0-Base/-Dual（world model）、UnifoLM-VLM-Base、UnifoLM-WLA-1.0-Base、UnifoLM-ER-1/-Flow；UnifoLM-VLA-0 模型页 gated(401) | [HF API author=unitreerobotics](https://huggingface.co/api/models?author=unitreerobotics) | 底盘候选 = UnifoLM-VLA-Base 微调；WMA-0 列为后续轮 world-model 候选 |
| F-A9 | control_space joint/ee 均为**目标位置伺服**语义（发目标关节/末端位姿），观测与动作中**无力矩、无 F/T 通道**，执行器侧为黑盒 | F-A4 推论 | **硬修正**：上轮 JOE 动量观测器（需 τ_cmd + 动力学模型）在本接口下不成立 → 裁剪；控制创新收敛到"发给黑盒的轨迹形状" |
| F-A10 | reset() 每 episode 显式调用；语言指令每 episode 一条、全程不变 | F-A4 README §1–2 | episode 边界由官方显式通知 → ROS 式生命周期管理有官方挂点 |

规则手册（飞书文档）本轮抓取失败（仅返回追踪像素），列为待核实项——特别是**合成数据 / 自采数据 / 多模型组件的合规边界**（R6）。核实状态：F16（回合末成败回传）、F17（编码器噪声 σ、力矩链路）、F18（任务四属性元数据）自上一轮起均**未获官方来源**，本轮按"未证实"处理并已反映到继承修剪。

## 1. 继承声明：上一轮内容的修剪与保留

| 上轮组件 | 处置 | 理由 |
|---|---|---|
| 材料板稀疏路由（SCB-Sparse-Material） | **保留思想、降级**为"任务级轻量配置表"：chunk 长度 / 相机分辨率 / 历史堆叠 / 掩码类别按任务族切换；不再假设离线排行榜可在线验证 | F-A2 预约制窗口、F-A3 榜单未开 |
| E-Front 在线后验排行榜 | **降级**：接口无回合成败回传通道（F16 未证实）→ 后验统计改为**本地自评台架**上的离线计算，仅用于配置表校准与回归测试 | F-A2、F-A4 |
| Scene-Ont 场景收缩 | **轻量化**：四属性元数据不存在（F18 未证实）；改为按 F-A6 任务面聚成 6 任务族（刚性抓放/可变形/插拔/动态分拣/收纳排列/精细操作），先验粒度"任务"→"任务族" | F-A6 |
| JOE 观测器组 | **裁剪**：位置伺服接口下无 τ_cmd 观测（F-A9）；其"滤波/平滑"价值由 TickLock 轨迹整形在**输出侧**等价继承 | F-A9 |
| AFW+SRA 标注飞轮 | **保留**：真机演示 + ≤10% 主动标注不变；本轮 MIX-Board 为其新增"分割驱动合成增广"这一零人力来源 | — |
| 预算早退 / chunk 发射 | **合并**进 TickLock 定拍执行器（早退 = 快，TickLock = 快且稳） | F-A5 |
| "10Hz/1kHz 双环" | **收敛**为 TickLock 单节拍：1kHz 关节环在官方黑盒执行器侧，选手只控制 get_action 节拍与轨迹形状 | F-A9 |

## 2. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「实例分割」→ GRIP：实例感知前端
**直觉**：5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰）中至少三条（干扰物/背景/未见物品）本质是**视觉分布外**——32×1k 演示全是固定布置、目标外观单一（F-A6）。分割是唯一能把"任务相关实例"从像素中钉住的可控工具，且一鱼三吃：**离线**（Grounded-SAM2 伪标注 → 复制粘贴合成增广，动作标签逐帧继承）、**在线**（蒸馏轻量掩码头 → 空间先验 + 质心纠偏）、**事后**（自录评测 bag → 分割驱动失败归因）。
**雏形**：$g_\psi(o) \to \{$目标, 干扰物×K_d, 夹爪×2, 桌面$\}$；语言指令做开放词汇文本提示；$\mathcal L_{\rm seg}=\text{Dice}+\lambda\text{BCE}$；合成约束 = 仅非接触帧（夹爪开度>θ_g 且 EE-目标距离>d_th，F-A7 可判）允许动几何。

### 灵感 2「嵌入式系统」→ TICK：定拍执行内核
**直觉**：F-A5 把"延迟稳定 + 动作统计规律"写成显式可信度维度，而 VLA 选手默认形态（请求→推理 50–300ms→返回）天然抖动；嵌入式思维 = 把不确定性关进确定性节拍：**请求到达即返回**预取 chunk（恒定 <5ms）、推理挪进 chunk 执行窗口异步完成、超时走降级链（外推→冻结→短 chunk）、输出过轨迹整形（限速/限加速度/chunk 边界速度连续）。
**雏形**：$T_a = \mathrm{clip}\big(\lceil(\tau_{\rm inf}+\tau_{\rm m}) f_{\rm ctrl}\rceil,\, T_{\min},\, T_{\max}\big)$，τ_m=0.5·τ_inf 安全余量；整形器 = 临界阻尼二阶低通 + $|\Delta q|\le v_{\max}\tau_{\rm step}$ + $|\Delta^2 q|\le a_{\max}\tau_{\rm step}^2$ + chunk 首点速度 = 上 chunk 尾点速度（C¹ 连续）。

### 灵感 3「机器人操作系统」→ EP-ROS：策略设备化运行时
**直觉**：接口给了 reset() 挂点（F-A10）+ 点名要求 N 端口 episode 状态严格隔离（F-A4）——这正是 ROS 的节点生命周期 + 参数服务器 + bag 思想。选手侧运行时 = 生命周期状态机（IDLE→EP_ACTIVE→EP_END）+ 全量 bag 落盘（延迟/动作/掩码/置信，评测后离线归因）+ 主备模型热切换（VLA 主 + 轻量 BC 备）+ Fleet Server（N 端口共享单份模型、episode 租约、步齐批推理）。
**雏形**：episode_id → 租约（历史帧缓冲/隐状态/账本/降级计数）；批推理窗口对齐各端口预取节拍；主备切换带迟滞且统一过轨迹整形。

**一句话**：GRIP 解决「看得对」，TICK 解决「发得稳」，EP-ROS 解决「跑得住」；三者合体为统一交付物 **SC2M-6 = GRIP-TICK（策略设备 Policy Appliance）**——把参赛系统当一台硬实时嵌入式设备交付，而不是一个模型文件夹。

## 3. 创新点清单（持续迭代；本轮深化 6 项、修剪 2 项）

| # | 创新点 | 动机 | 与现有方案差异 | 可行性 | 资源 | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| C1 | **MIX-Board 分割增强飞轮**（实例分割·数据） | 干扰物/背景/未见物品 = 视觉 OOD；32×1k 演示布置固定（F-A6） | 现有方案靠真机重录或纯域随机化；本点用分割掩码做**实例级**复制粘贴，动作标签逐帧继承、零标注人力 | Grounded-SAM2/SAM2 开源成熟；非接触帧约束保证物理一致性；混合比可扫 | 2 GPU·周 + 0.5 人周 | 伪标注 26 万帧 → 实例库构建 → 三轴合成（背景/干扰物 n∈{2,4,8}/外观）→ 混合 1:1 训练 → 混合比扫描 | 合成-真实域差（R-A2）；接触帧几何破坏（非接触帧限定规避） |
| C2 | **GRIP-Head 掩码空间先验**（实例分割·推理） | 干扰物吸走注意力；未见物品缺乏语义锚 | 别人把分割当离线工具；本点把掩码蒸馏成**模型结构先验**（token 拼接 + bbox attention bias）并输出质心纠偏 | 蒸馏到共享视觉塔是常规操作；头 <5ms@240×320（image_resize 自控，F-A4） | 1 GPU·周 + 0.3 人周 | 教师标注复用 C1 → 轻头蒸馏 → 注入消融 → 质心纠偏接入 TickLock（接近段启用） | 伪掩码噪声（R-A3）；对严重遮挡失效 |
| C3 | **TickLock 定拍执行器**（嵌入式·延迟） | F-A5 延迟波动显式影响可信度；VLA 推理 50–300ms 抖动 | 从"推理尽量快"改为"**返回恒定快、推理异步化**"——请求即返回预取 chunk，超时降级链（外推→冻结→短 chunk） | 纯工程：asyncio + 双缓冲；预取窗口 = chunk 执行时间（30fps 下 T_a=8 → ~264ms 预算） | 0.5 人周 + 0 GPU | 参考实现改造 → 预取流水线 → 降级链 → 延迟尖刺注入测试 | 旧观测开环误差（任务分段 chunk + C2 纠偏缓解；R-A1） |
| C4 | **Shape-1 轨迹整形器**（嵌入式·动作统计） | F-A5"动作统计规律"= 边界跳变/高频抖动会被视为异常模式 | 在**输出侧**（黑盒执行器之前）整形，不依赖任何传感反馈——继承上轮 JOE 的平滑意图但接口合法 | 二阶临界阻尼低通 + 限速限加速 + C¹ 端点匹配；O(1)/步 | 0.2 人周 + 0 GPU | 整形器实现 → 边界速度跳变测量 → 参数扫描 | 过度整形引入相位滞后（带宽 ≥ 2Hz 足够，30fps 步长下滞后 ~1 步） |
| C5 | **EP-ROS 运行时**（ROS·生命周期） | reset() 是官方挂点（F-A10）；评测无过程反馈 → 自录 bag 是唯一改进闭环 | 把"策略脚本"升级为"**策略设备**"：状态机 + bag 全量记录 + 主备热切换 | 状态机/记录器为纯工程；热备 = 同一提交内组件声明（合规待 R6 核实） | 0.5 人周 + 0 GPU | 状态机 → bag 记录（延迟/动作/掩码/置信）→ 离线 SEG-Postmortem 归因器（失败相：接近/抓/运/放）→ 热备切换 | 规则合规（R6）；切换边界抖动（迟滞 + 统一过 Shape-1，R-A5） |
| C6 | **Fleet Server 步齐批**（ROS·并发） | 官方点名共享后端须自行解决并发+状态隔离（F-A4）；N 份显存不可行 | N 端口共享**单份**模型；episode 租约隔离；批窗口对齐各端口预取节拍（步齐批） | vLLM 式 continuous batching 思想移植；msgpack/websockets 参考实现已给 | 0.5 人周 + 1 GPU | N endpoint → 租约管理 → 步齐批调度 → 交错 reset 压力测试 | 批内队头阻塞（预取窗口天然对齐 + 端口优先级缓解） |
| ✂ | E-Front 在线后验（上轮） | 官方无回合成败回传（F16 未证实） | 降级为本地自评台架的离线统计，仅校准 C1–C4 的任务族配置表 | — | — | — | — |
| ✂ | JOE 观测器（上轮） | 位置伺服接口下无 τ_cmd（F-A9） | 平滑价值由 C4 在输出侧等价继承 | — | — | — | — |

**后续轮候选**（本轮不展开）：UnifoLM-WMA-0-Base（官方开源 world model，F-A8）做干扰物场景的 latent 想象增广与鲁棒训练；待 R6 合规核实与榜单开启后按头部瓶颈再立项。

## 4. 风险表（新轮）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R6 | 飞书规则未抓到：合成数据/自采数据/多模型组件的合规边界未知 | 每轮重抓规则文档；合成数据仅用于训练（不伪造评测观测）；热备组件在提交中显式声明 | 关闭热备；增强仅用背景轴 |
| R-A1 | 预取 chunk 基于旧观测 → 开环误差 | 任务分段 chunk（接近段长/接触段短）+ C2 质心纠偏 + T_a 自适应 | 退化为同步推理（标准形态，损失仅延迟稳定性） |
| R-A2 | 复制粘贴域差 | 非接触帧限定 + 混合比扫描 1:0.5/1/2 + 光照保序 | 仅背景轴增强 |
| R-A3 | Grounded-SAM 伪掩码噪声 | 100 帧人工抽检 + 置信过滤 + 夹爪区域规则校正 | 弱标签降权训练 |
| R-A4 | 官方每步执行频率 f_ctrl 未知（README 未公布） | policy 端自测相邻 get_action 时间戳估计节奏；T_a 自适应 | 固定 T_a=8（示例值） |
| R-A5 | 热备切换边界抖动 | 迟滞 + 两模型输出统一过 Shape-1 | 关闭热备 |
| R-A6 | 批推理队头阻塞 | 步齐批（预取窗口对齐）+ 端口优先级 | 每端口独立小模型 |

## 5. 本轮最大风险

**一句话**：GRIP-TICK 的全部收益建立在"官方接口规范按 README 字面执行"之上，而参赛手册（飞书）尚未核实——若实际评测对 obs 键/频率/合成数据有未公开的额外约束，C1/C2 的数据层创新可能被合规性一票否决，因此下一轮第一优先级是拿到并核实手册原文，其次才是深化掩码先验。
<!-- IDEA:END -->
