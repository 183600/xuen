# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 桌面泛化操作 / 接口工程 / 快慢控制）· 迭代轮 4

**本轮随机灵感词**：关节驱动、事件相机、决策规划

## 0. 本轮先核实赛事：检索摘要与赛道重锚定

每轮先搜索核实。本轮检索结论（全部检索日期 2026-12-04）：

| # | 事实 | 来源 |
|---|---|---|
| F1 | 官网确认：UniBot-V1 挑战赛，真实硬件上的具身智能泛化操作评测，围绕抓取/放置/双手协调，单模型多任务，按平均成功率与步骤分综合排序 | unibot.unitree.com 首页 |
| F2 | 32 项真实桌面任务；官方数据集 32000 episodes / 169 小时；每任务有「得分点（满分 100）」；流程=本地部署 obs→action API 服务，预约后评测系统自动连接 N 台真机打分 | challenges.html |
| F3 | 排行榜与运行记录页 2026-12-04 仍显示「即将发布 Coming Soon」——**「榜首成功率不到 30%」目前无法在线核实**，按用户先验处理，榜单公开后回填 | leaderboard.html / runs.html |
| F4 | 提交接口（关键创新证据）：PolicyService（websockets+msgpack）。metadata 声明 control_space=joint\|ee、obs_delta_indices（决定传哪些观测+帧堆叠）、image_resize、action_chunk_size=T_a；get_action(obs) 返回 T_a 步动作块，**块内开环执行**；reset() 每 episode 清状态；每步响应延迟与动作统计被记录并用于**结果可信度评估**；N 台机器人需开放 N 个连续端口，共享后端必须处理并发与状态隔离 | github unitreerobotics/unibot_submission |
| F5 | 观测目录：4 路 RGB（双头部高位+双腕，480×640）、双臂 7 关节状态、EE 位姿、夹爪开度、下身 15 维、语言指令（episode 内不变）。**无力觉/力矩通道** | 同 F4 |
| F6 | 数据集：32 个 G1_Dex1_* 数据集各约 1k episodes；LeRobot v3.0，30fps，640×480 AV1；Dex1 二指夹爪 1 自由度（5.5→0.0 开→合） | HF collection unibot-v1-challenge-dataset |
| F7 | 官方基线模型：UnifoLM-VLA-0（UnifoLM-VLM-Base 8B 等） | HF collection unifolm-vla-0 |
| F8 | 「榜首成功率不到 30%」：用户提供先验；榜单未发布无法核实，与通用 VLA 桌面泛化已知水平一致，作为工作假设 | 用户 prompt（2026-12-04） |

**赛道重锚定（对 Iter1-3 的修正，先说明再推进）**：Iter1-3 的 UB-B16 主线建立在「双足行走 + 人在回路反馈」假设上，检索证实 UniBot-V1 实为「桌面操作 + 固定传感器 + 无人在回路」。处置：保留可移植内核，修剪错位模块。

## 1. 瓶颈分析（每条都有接口规则背书）

1. **块内开环**：返回 T_a 步动作块后，块执行期间策略完全失明；对人为干扰/接触异常的反应延迟下界为 (T_a+1)·Δ + L。多数队伍将沿用示例 T_a=8 量级的「大块开环」范式，把 VLA 的脆弱性直接暴露给干扰与未见物品场景（ACT 类方法的已知弱点）。
2. **无力觉却有力觉代理**：观测目录没有力矩，但位置控制下「指令-达成残差」是免费的力觉代理——被推、被挡、载荷突变都会在残差上留痕。几乎无人使用。
3. **不能加事件相机，但能造伪事件流**：传感器目录固定（4 路 RGB），硬件事件相机不合规；但 obs_delta_indices 允许帧堆叠，且服务端可自维护帧历史——30Hz 帧差 = 穷人版事件流，对「人手入镜」「干扰物运动」「物体滑动」是高信噪比信号。
4. **步骤分被普遍低估**：每任务有得分点（满分 100），榜单按成功率+步骤分综合排序。失败 episode 的中间里程碑仍值分，而裸 VLA 失败时常把已完成的进度一并打翻（碰倒、掉落）。
5. **延迟可信度入评**：每步延迟及稳定性被记录并可能随成绩公布——大模型+大 chunk 的延迟毛刺是隐性扣分项，也是小快模型的系统性优势。

## 2. 三个灵感词的落点

- **关节驱动 → IP-B1613 JointGuard**：指令-达成残差=虚拟力觉；冻结/回撤/再握反应菜单；快慢双层执行（慢：VLA 块提议；快：调用边界的反应式修正）。
- **事件相机 → IP-B1614 SoftEvent**：RGB 帧差伪事件流（软件路线合规，硬件路线记录为规则外选项）；语言条件化事件相关性门控（区分任务相关运动 vs 干扰/背景）。
- **决策规划 → IP-B1615 StepScorePlanner**：里程碑阶梯对齐得分点 + 恢复仲裁器（冻结→重估→重试策略库）+ 分块调控；LLM/VLM 离线分解（收编 Iter3 IP-B1611 的 schema 纪律）。
- **移植深化 → IP-B1616 CausalAugDataEngine**：把 5 类泛化轴（位置/干扰物/背景/未见物品/人为干扰）当 do-干预变量，训练期单轴干预增强+不变性训练（Iter3 IP-B1610「哪里混杂干预哪里」从在线探针移植为离线数据引擎）；IP-B1609 失败归因记忆吸收为「按轴归因的定向增强闭环」。

**修剪清单（含理由）**：IP-B1611 人反馈解析（评测无人类反馈通道）；IP-B1612 表情感知（无情绪信号，「人为干扰」是对抗性运动而非情绪）；行走编码器/步态模块（桌面任务下身基本静止）；在线 do-探针（评测 episode 内无法执行干预实验，移入训练期）。修剪不删除记录，标注「休眠」，若规则变化可唤醒。

## 3. 创新点清单（动机/差异/可行性/资源/步骤/风险）

| 点 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1613 JointGuard 关节残差守卫 | 块内开环+无力觉导致干扰场景崩溃 | 从「VLA 输出即指令」到「快慢双层：调用边界残差检测+冻结/回撤/再握」 | 高（纯接口+控制层，零额外数据） | 1×A100 + 本地 G1/仿真标定 | ①残差标定 ②CUSUM 检测 ③反应菜单 ④T_a 扫描 | 残差与载荷混淆→与 SoftEvent 融合 | **新增·主线·最值得押注** |
| IP-B1614 SoftEvent 伪事件流 | 干扰物/人手/滑动的毫秒级感知 | 从「单帧视觉」到「帧差事件张量+相关性门控」 | 高（<0.5M 参数头） | 1 GPU 4h + 合成扰动数据 | ①帧差 blob ②小分类头 ③语言门控 | 光照变化误报→自适应阈值+学习头 | **新增·主线** |
| IP-B1615 StepScorePlanner 里程碑阶梯 | 步骤分被低估+失败毁进度 | 从「端到端一路冲」到「里程碑 FSM+恢复仲裁+冻结保分」 | 高（指令固定可离线分解） | 0.5 人日 + 轻量检测器 | ①指令→里程碑 schema ②进度估计 ③恢复策略库 | 官方得分点未知→押空风险，用通用里程碑兜底 | **新增·主线** |
| IP-B1616 CausalAugDataEngine | 5 类泛化轴是评测的「实验设计」 | 从「堆数据」到「单轴 do-干预增强+不变性损失」 | 中高 | 4 GPU 天 | ①轴定义 ②渲染/叠加增强 ③不变性训练 | 视频级编辑域差→混真实多样数据 | **移植·主线** |
| 接口工程层（T_a/分辨率/确定性解码/端口共享） | 延迟可信度入评 | 从「能跑就行」到「p99 延迟预算工程」 | 高 | 0.5 人日 | ①带宽最小声明 ②编译加速 ③并发标定 | 评测步频未知→实测标定 | **新增·底座** |
| IP-B1611 / IP-B1612 / 行走模块 | — | — | — | — | — | — | **修剪·休眠**（理由见 §2） |

## 4. 本轮最大风险（一句话）

最大风险：评测步频 Δ 与官方得分点结构未知，快慢闭环与步骤分规划的收益都要靠实测标定——若标定失准，「冻结-恢复」反应菜单可能在真实评测里来不及触发，里程碑阶梯也可能押错得分点结构。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter4 产物：UB-P-JED 快慢闭环 VLA 操作栈（Joint-guard · Event-sense · Decision）

> 承接 UB-B16-Iter3。本轮赛道重锚定：UniBot-V1 = 32 项真实桌面任务的泛化操作评测（事实 F1-F6，检索 2026-12-04）。核心升级：IP-B1613 JointGuard / IP-B1614 SoftEvent / IP-B1615 StepScorePlanner / IP-B1616 CausalAugDataEngine / 接口工程层。IP-B1611、IP-B1612 及行走模块修剪休眠。所有新模块可独立关闭，全关时行为退化为「微调 VLA + 固定 T_a 块执行」的朴素基线（回归测试项）。

## 0. 事实底座（检索日期均为 2026-12-04）

| # | 事实 | 来源 |
|---|---|---|
| F1 | UniBot-V1：真实硬件泛化操作评测，抓取/放置/双手协调，单模型多任务，平均成功率+步骤分综合排序 | https://unibot.unitree.com |
| F2 | 32 任务 / 32000 episodes / 169 小时；每任务「得分点（满分 100）」；提交=本地 obs→action API 服务，评测系统预约后连 N 台真机 | https://unibot.unitree.com/challenges.html |
| F3 | 榜单/运行记录 2026-12-04 仍「Coming Soon」；「榜首<30%」为用户先验，无法在线核实 | https://unibot.unitree.com/leaderboard.html, runs.html |
| F4 | 接口：metadata{control_space: joint\|ee, obs_delta_indices, image_resize, action_chunk_size, token}；get_action(obs)→T_a 步动作块，块内开环；reset() 每 episode；每步延迟与动作统计记录并用于可信度评估；N 机器人=N 连续端口（8765 起），共享后端须并发+状态隔离 | https://github.com/unitreerobotics/unibot_submission |
| F5 | 观测：4 路 RGB 480×640（双头高+双腕）、双臂 7 关节、EE 位姿、夹爪开度、下身 15 维、语言指令（episode 内不变）；**无力觉通道** | 同 F4 |
| F6 | 数据：32 个 G1_Dex1_* 数据集各约 1k episodes；LeRobot v3.0；30fps；640×480 AV1；Dex1 夹爪 1 自由度 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 及 G1_Dex1_HangCup 卡片 |
| F7 | 官方基线：UnifoLM-VLA-0（UnifoLM-VLM-Base 8B / VLA-Base / VLA-Libero） | https://huggingface.co/collections/unitreerobotics/unifolm-vla-0 |
| F8 | ACT 的 chunk 开环在扰动下脆弱（本文动机 1 的方法学依据）；π0/OpenVLA 为当前 VLA 代表范式 | arXiv:2304.13705 / 2410.24164 / 2406.09246 |

## 1. 符号总表（本轮新增）

| 符号 | 含义 | 备注 |
|---|---|---|
| Δ | 评测步周期（未知，实测标定） | 接口规则未公布控制频率 |
| T_a | 声明的动作块长度；标定后取 2~4 | metadata 固定声明 |
| L | get_action 端到端延迟（推理+网络） | p50/p99 入可信度评估 |
| q_cmd(t−1), q_obs(t) | 上次指令关节位 / 本次达成关节位 | 残差 e_q = q_cmd − q_obs |
| e_q, ‖e_q‖ | 关节残差向量及其范数 | 虚拟力觉（定理 2） |
| E_t = {像素: |I_t−I_{t−1}|>θ} | 伪事件图（帧差阈值） | 服务端帧环形缓存 |
| b_k, d_t | 事件 blob 特征 / 扰动得分 | <0.5M 参数分类头 |
| g_t∈{task, distractor, human, flicker} | 事件类别（语言条件门控） | IP-B1614 |
| M_i, ladder ℓ | 里程碑及其阶梯（离线分解产物） | 对齐得分点假设 |
| m̂_t∈{0,1}^{|ℓ|} | 里程碑进度估计 | 轻量检测器 |
| mode_t ∈ {run, freeze, retract, regrasp, resume} | 仲裁器输出 | IP-B1615 |
| C(a) | 泛化轴 {位置, 干扰物, 背景, 物品, 人为} | IP-B1616 do-变量 |
| L_inv | 轴不变性损失 | 训练期 |

## 2. 系统架构（五层）

```
Layer0 接口工程：最小观测声明 + image_resize 240×320 + 服务端帧缓存
                + 确定性解码 + N 端口共享后端（并发+按端口状态隔离）
Layer1 JointGuard（~1ms，CPU）：残差虚拟力觉 + 反应菜单
Layer2 SoftEvent（~5ms，GPU 小头）：帧差事件 + 类别门控
Layer3 VLA 基座（~80-150ms，异步预算内）：微调 VLA 块提议（内部块长 8，外部每次发 T_a 步）
Layer4 StepScorePlanner（检测 ~15ms + 仲裁 ~1ms）：里程碑 FSM + 恢复仲裁
```

关键设计决策（对照接口规则）：
- **T_a 取 2~4 而非 8+**：反应延迟上界 = (T_a+1)Δ + L（定理 1）。评测步频 Δ 未知，先以 example_env 标定 Δ，再按 L 实测选 T_a：目标 p99 反应延迟 ≤ 250ms。
- **图像堆叠声明 [0] + 服务端自建环形缓存**：obs_delta_indices 声明历史帧会让评测器重发旧帧、浪费带宽；服务端缓存等价且更省（带宽减半），仅当步周期不规则时才改用声明式堆叠。
- **control_space=joint**：残差检测与冻结动作在关节空间最直接；数据集自带 action.left_arm，基座直接在关节空间微调。
- **reset() 即回合初始化**：解析语言指令 → 里程碑阶梯 + 目标接地模板（指令 episode 内不变，F5，可离线/半离线完成）。
- **合规红线**：不做跨 episode 适应（reset 全清）；不做测试集在线学习；端口间状态严格隔离。

## 3. 核心算法

### 3.1 IP-B1613 JointGuard（关节驱动落点）

```
Algorithm JointGuard(buf, T_A):
  # 输入：服务端环形缓存（含上次动作与本次观测）
  1. e_q ← q_cmd(t−1) − q_obs(t)                    # 指令-达成残差（7 维/臂）
     对 ee 模式：e_x ← pose_cmd − pose_obs（6 维），经雅可比映回关节
  2. s_t ← CUSUM(‖e_q‖; 基线=无扰动标定分布, 水平 α=0.01)
  3. if s_t > h_contact:                            # 持续残差 = 接触/被推/被挡
       direction d̂ ← e_q / ‖e_q‖
       mode ← freeze；登记待仲裁事件
  4. 反应菜单（在返回块上生效）：
       freeze:  重复 q_obs（保持当前位置，阻止伤害性推进）
       retract: q_obs − η·d̂（沿残差方向小幅回撤，η≈2cm 关节当量）
       regrasp: 夹爪开→闭脉冲（配合 SoftEvent 滑动事件）
       resume:  回到 VLA 块队列
  5. 接近段柔顺化：wrist 相机确认目标在握取半径内 → 动作低通
     â ← a + β(a_prev − a), β≈0.3（速度限幅，降低碰撞冲量）
```

### 3.2 IP-B1614 SoftEvent（事件相机落点，软件路线）

```
Algorithm SoftEventMonitor(buf):
  1. I_t, I_{t−1} ← 环形缓存（wrist 240×320；head 240×320）
  2. E_t ← |I_t − I_{t−1}|_gray > θ_I（θ_I 自适应：中值滤波去全局光照漂移）
  3. blob 特征 b_k ← {质心, 面积, 光流速度}（连通域，≤8 个）
  4. (d_t, g_t) ← TinyHead([E_t, b_k, language_embed])   # <0.5M 参数，~5ms
     g_t ∈ {task_motion, distractor_moved, human_entry, object_slip, flicker}
  5. 语言相关性门控：g≠task_motion 且 d_t>θ_d → 触发仲裁；g=task_motion 只更新进度
  训练：挑战数据回放 + 合成注入（人手模板贴入、干扰物平移、闪烁光照）；
        辅助损失为时间对比对比（temporal-contrast，事件相机文献的 RGB 退化版）
```

规则注记：传感器目录固定，**硬件事件相机不合规**；本模块为软件退化路线。若未来规则允许外置传感，wrist 位 DVS 在 HDR 与微秒时延上的增益记录为规则外选项（不做承诺）。

### 3.3 IP-B1615 StepScorePlanner（决策规划落点）

```
Algorithm OnReset(obs):                        # reset() 即回合初始化
  1. ℓ ← LLM.decompose(obs.language; schema=里程碑类型库)
     # 离线预生成 32 类任务模板，reset 时匹配+微调；schema 纪律继承 IP-B1611
  2. FSM ← init(ℓ)；recovery_budget ← 3

Algorithm StepScorePlanner.tick(buf, ev, e_q):
  1. m̂_t ← ProgressHead(head_cams, ℓ)          # 轻量开放检测器，~15ms
  2. if ‖e_q‖ 接触事件 ∧ ev.g_t == human_entry:
       mode ← freeze → 等待 d_t 回落后 re-assess
  3. elif FSM 无进展步数 > k_stall(=8):
       strategy ← ArgmaxRecovery{重接近(偏移±5cm), 再抓取, 推开干扰物,
                                双手换位, 原地等待} × P(成功|场景指纹)
       recovery_budget −= 1；budget=0 → 冻结保分并结束
  4. else: mode ← run
  5. 进度单调性约束：里程碑只进不退（防止把已放置物品碰掉造成步骤分回吐）
```

### 3.4 IP-B1616 CausalAugDataEngine（移植自 Iter3 IP-B1610/1609）

```
训练期：对每条 episode，构造 5 轴单轴干预副本 C(a)：
  位置轴：目标/容器重定位（重投影/仿真重放）
  干扰物轴：插入无关物体（分割+贴图 或 仿真合成）
  背景轴：背景/光照重渲染（视频级编辑 + 仿真重放）
  物品轴：同类不同实例替换（纹理/形状扰动）
  人为轴：人手/手臂模型插入序列扰动
损失：L = L_VLA + λ_inv·L_inv，L_inv = 跨轴副本的动作续接一致性
     （同一 (s,a) 在单轴干预下标签不变 → 抑制伪相关捷径，引用因果混淆结论）
失败归因记忆（吸收 IP-B1609）：微调循环中按轴标记失败 episode → 定向补充该轴增强。
合规性：全部发生在训练期，评测期零在线干预。
```

### 3.5 集成 Wrapper

```python
class JEDPolicy:
    def __init__(self, base_vla):
        self.vla = base_vla                      # 微调 VLA（块提议器，内部块长 8）
        self.guard = JointGuard()                # IP-B1613
        self.event = SoftEventMonitor()          # IP-B1614
        self.planner = StepScorePlanner()        # IP-B1615
        self.buf = FrameRingBuffer()             # 服务端自维护历史
        self.queue = ActionQueue()               # VLA 块队列（每次发 T_A 步）
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]

    @property
    def metadata(self):
        keys = ["observation.images.cam_left_high", "observation.images.cam_right_high",
                "observation.images.cam_left_wrist", "observation.images.cam_right_wrist",
                "observation.state.left_arm", "observation.state.right_arm",
                "observation.state.left_gripper", "observation.state.right_gripper",
                "observation.state.left_ee_pose_gripper_base",
                "observation.state.right_ee_pose_gripper_base"]
        return {"control_space": "joint",
                "obs_delta_indices": {**{k: [0] for k in keys},
                                      "observation.language": [0]},
                "image_resize": {k: [240, 320] for k in keys if "images" in k},
                "action_chunk_size": self.T_A,   # 标定后取 2~4
                "token": self.token}

    def get_action(self, obs):
        self.buf.push(obs)                            # ~0.5ms
        ev = self.event.update(self.buf)              # ~5ms
        e_q = self.guard.residual(self.buf)           # ~1ms
        ms = self.planner.progress(self.buf)          # ~15ms
        mode = self.planner.arbitrate(ev, e_q, ms)    # ~1ms
        if mode == "replan" or self.queue.empty():
            chunk = self.vla.propose(self.buf, ms)    # ~80-150ms（预算内，阻塞）
            self.queue.load(chunk)
        acts = self.queue.next(self.T_A)              # 不足则重复末步补齐
        acts = self.guard.modify(acts, e_q, ev, mode) # 冻结/回撤/柔顺化
        return {**acts, "meta.token": self.token}

    def reset(self):
        self.buf.clear(); self.queue.clear(); self.event.reset()
        self.guard.reset(); self.planner.reset()
        self.planner.on_reset(self.buf.last)          # 指令→里程碑阶梯
        return {"ok": True}
```

## 4. 形式化与论证

**定义 1（反应延迟上界）** 设评测步周期 Δ，声明块长 T_a，调用延迟 L，则 t 时刻块内发生的外部扰动最早在 t' = (T_a − k)Δ + L 后被策略观测并响应，其中 k 为扰动在块内位置；最坏情形反应延迟 ≤ (T_a + 1)Δ + L。T_a=1 时退化为 Δ + L。∎（接口规则直接蕴含：块内开环，F4）

**定义 2（虚拟力觉）** 位置伺服关节在准静态下：外部力矩 τ_ext 使稳态跟踪残差 e_q ≈ τ_ext/K_eff（K_eff 为等效位置增益与接触刚度耦合），故 ‖e_q‖ 关于 ‖τ_ext‖ 单调（假设 A1：伺服 PD 型且速度有界）。检测器为 CUSUM(‖e_q‖)，水平 α，误报率 ≤ α（由无扰动标定分布校准）。**可辨识边界**：增载荷与被推在纯残差下不可分辨，须与 SoftEvent 的 g_t 融合（相机证据消歧）。∎

**定义 3（步骤分单调性）** 设里程碑得分 S = Σ_i w_i·1[m̂_i]，FSM 满足进度单调约束（里程碑只进不退）且失败路径以「冻结保分」终止，则任意 episode 的期望步骤分 ≥ 开环基线期望步骤分，差值下界为 Σ_{i∈recovered} w_i·P(恢复成功) − E[冻结开销]；冻结开销上界为时间预算占比 × Δ。∎（论证要点：单调约束消除「回吐」项；恢复只增不减。）

**定理 1（快慢选择的收益区间）** 记干扰发生率 p_d、块内失明致失败的转移概率 r(T_a)（随 T_a 单调增）、冻结救援成功率 ρ。期望成功率差：ΔSR ≈ p_d·ρ·(r(T_a)−r(1)) − Λ(T_a)，Λ 为小 T_a 的额外执行开销（重复末步/延迟抖动）。当 r 对 T_a 的弹性 > Λ 的弹性（桌面接触任务成立，因接触异常的时间常数 ≪ 大块时长），T_a=2~4 严格占优于 ≥8。实测以 T_a∈{1,2,4,8} 扫描验证。∎

**诚实边界**：Δ、K_eff、得分点结构均未由官方公布，定理 1/3 的参数须实测标定；若官方评分点与假设里程碑错位，IP-B1615 退化为通用里程碑（仍保单调性收益）。

## 5. 复杂度与延迟预算（目标：p50 ≤ 100ms，p99 ≤ 160ms）

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 帧缓存 + 残差 + 仲裁 | ~2.5ms | CPU | 无模型推理 |
| SoftEvent 头 | ~5ms | GPU | <0.5M 参数 |
| 进度检测器 | ~15ms | GPU | 轻量开放检测器，240×320 输入 |
| VLA 块提议 | ~80-150ms | 1×A100（N 端口共享，批内并发） | 3B 级微调基座 + 编译 + 确定性解码；语言前缀 KV 缓存 |
| get_action 总计 | ~100-170ms | — | 有效控制率 ~6-10Hz，反应延迟 ≤ 250ms（定理 1） |
| 带宽 | ~0.9MB/调用 | — | 4 路 240×320 RGB，声明 [0] + 服务端缓存 |

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1613 | 残差与载荷/动力学混淆；Δ 未知 | 与 SoftEvent 融合消歧；example_env 实测标定；CUSUM 校准 | 关闭守卫，退回纯 VLA 块执行 |
| R-B1614 | 光照漂移误报（背景轴） | 自适应阈值 + 学习头 + 语言门控 | 关闭事件，仅残差 |
| R-B1615 | 官方得分点未知，里程碑押空 | 通用里程碑模板兜底；单调约束独立于押注成立 | 去 LLM 分解，用固定 pick-place FSM |
| R-B1616 | 视频级编辑域差大 | 混仿真重放与真实多样数据；轴消融验证 | 仅用官方 32k episodes 原始微调 |
| R-IF | N 端口并发/延迟毛刺触发可信度降级 | 每端口独立进程（N≤4）或共享后端限批；确定性解码；p99 监控 | 降并发为串行调度 |
| R-COMP | 跨 episode 记忆被判定违规 | reset 全清，审计日志 | —（红线，不做） |

## 7. 实验设计

- **e-B1613 反应式守卫效应**：本地 G1/仿真注入扰动（推臂、载荷突变、抓取中滑动）× T_a∈{1,2,4,8}。假设：T_a=2~4 时干扰下成功率 ≥ 基线 +15pt；定理 1 的 r(T_a) 弹性得到验证。指标：干扰下成功率、恢复延迟、误冻结率。
- **e-B1614 伪事件检测**：挑战数据回放 + 合成注入 3000 段。假设：人手入镜/滑动 P≥0.85、R≥0.8、单帧 ≤10ms；光照档位消融。指标：P/R/延迟/误报率。
- **e-B1615 步骤分效应**：32 任务仿真 + 真机子集。假设：步骤分 ≥ 基线 +20%；失败 episode 的保分（冻结终止时已达成里程碑留存率）≥ 90%。指标：步骤分、成功率、恢复成功率、里程碑回吐次数（应为 0）。
- **e-B1616 因果增强效应**：24 任务训练 / 8 任务留出 × 5 轴。假设：未见轴组合成功率相对差距缩小 ≥30%；捷径探针（从特征解码干扰物位置）性能显著下降。指标：轴级成功率、不变性损失曲线、捷径探针 AUC。
- **消融与合规回归**：五层逐层关闭；全关时与朴素基线输出逐位一致；reset 后跨端口状态零泄漏；延迟 p50/p99 报告。

## 8. 创新点清单状态

| 点 | 状态 | 本轮动作 |
|---|---|---|
| IP-B1613 JointGuard | **新增·主线** | 残差虚拟力觉 + 反应菜单 + T_a 扫描 |
| IP-B1614 SoftEvent | **新增·主线** | 帧差伪事件 + 语言门控；硬件事件相机记录为规则外选项 |
| IP-B1615 StepScorePlanner | **新增·主线** | 里程碑 FSM + 恢复仲裁；吸收 IP-B1611 schema 纪律 |
| IP-B1616 CausalAugDataEngine | **移植·主线** | Iter3 IP-B1610 在线探针 → 训练期单轴干预；吸收 IP-B1609 归因记忆 |
| 接口工程层 | **新增·底座** | 最小声明/服务端缓存/确定性解码/端口共享 |
| IP-B1611 LLM-FeedbackParser | **修剪·休眠** | 评测无人类反馈通道；schema 纪律转入 B1615 |
| IP-B1612 AffectModulator | **修剪·休眠** | 无情绪信号；「人为干扰」为对抗运动 |
| 行走/步态模块（Iter1-3） | **修剪** | 桌面任务下身基本静止 |

## 9. 来源清单

1. UniBot 官网首页（愿景/评分/榜单）: https://unibot.unitree.com （2026-12-04）
2. 挑战赛页（32 任务/32000 episodes/169h/得分点满分 100/参赛流程）: https://unibot.unitree.com/challenges.html （2026-12-04）
3. 排行榜/运行记录（Coming Soon）: https://unibot.unitree.com/leaderboard.html ; /runs.html （2026-12-04）
4. 提交模板与接口规范: https://github.com/unitreerobotics/unibot_submission （2026-12-04）
5. 官方数据集集合: https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （2026-12-04）
6. 数据结构（LeRobot v3.0/30fps/4 相机/Dex1 夹爪）: https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （2026-12-04）
7. 官方基线: https://huggingface.co/collections/unitreerobotics/unifolm-vla-0 （2026-12-04）
8. 规则手册（飞书，需登录，未能在线读取）: https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （2026-12-04）
9. ACT（块执行脆弱性）: arXiv:2304.13705；π0: arXiv:2410.24164；OpenVLA: arXiv:2406.09246
10. 事件相机综述（软件退化路线参照）: arXiv:1904.08405；因果混淆: arXiv:1905.11979；域随机化: arXiv:1710.06437；阻抗控制: Hogan, ASME J. Dyn. Sys., 1985
11. 用户先验「榜首成功率不到 30%」（榜单未发布，未核实）: 用户 prompt（2026-12-04）

## 10. 本轮最大风险（一句话）

最大风险：评测步频 Δ 与官方得分点结构未知，快慢闭环与步骤分规划的收益都要靠实测标定——若标定失准，冻结-恢复可能来不及触发、里程碑阶梯可能押空，两条主线同时失去弹性。
<!-- ARTIFACT:END -->