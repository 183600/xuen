# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot World Challenge · 灵感循环第 1 轮（力觉传感 / 运动学 / 场景理解）

**本轮日期**：2026-12-08  
**循环状态**：新循环第 1 轮；旧 `UniBot-V8 / TEMPO-CUE-v6` 内容按 §2 修剪，不推倒重来，但不再继承未经核实的接口与规则。  
**一句话结论**：榜首 29.7%，前三名 29.7 / 28.5 / 27.9 紧密聚集；继续堆大模型的边际收益有限。最值得押注的是把**无传感器的接触事件（PFP）**与**评分点进度/完成不变量（SGP）**合成一个模型无关的**闭环恢复层（CPR）**，专门修复接触失败与 `human_4` 完成后破坏这两类官方评测失分。

---

## 0. 本轮核实摘要

| # | 事实 | 数值 / 要点 | 来源 |
|---|---|---|---|
| F1 | 赛事规模 | 32 项桌面操作任务；32,000 段演示；Unitree G1；抓取 / 放置 / 双手协调三类能力 | [S1] |
| F2 | 评测与排名 | 单一模型完成全部 32 任务，禁止多模型混用；架构不限（VLA / World Model 均可）；远程 API、自部署；每任务 10 次，5 类泛化各 2 次；平均成功率主排名，平均步骤分 tiebreak，再按提交时间 | [S2][S3] |
| F3 | 提交接口 | `metadata` / `get_action(obs)` / `reset()`；`obs_delta_indices` 同时决定“发哪些观测”和“时序堆叠”；`control_space` 为 `joint` 或 `ee`，二者互斥；`action_chunk_size ≥ 1`；仅声明键会被传输 | [S4] |
| F4 | 可用观测 | 4 路相机（左/右高位、左/右腕）；左右臂各 7 维、夹爪各 1 维、EE pose 各 6 维、`lower_body` 15 维、语言指令；**没有力矩、电流、力/触觉通道** | [S4][S6] |
| F5 | 数据集 | 32 个按任务拆分的 LeRobot v3.0 数据集；合计 33,282 episodes；每任务 969–1,530 episodes；4 相机 480×640、30 fps、AV1；状态/动作含关节、夹爪、腰/腿、EE、`pivot`、`base_command` 等；**无 force/torque 字段** | [S5][S6] |
| F6 | 任务评分结构 | 12 容易 / 12 中等 / 8 困难；每任务 2–5 个评分步骤；步骤分 20/25/30/40/50；30/32 任务带 `human_1_note`，30/32 带 `human_4_note`，23/32 带 `unseen_object_3`；`human_4` 明确包含“完成后破坏”（如翻开已叠毛巾、拉上后再拉开、合上笔盒后手动打开、叠好第二个碗后拿走） | [S7][S8][S9][S10] |
| F7 | 实时榜单（前 8） | 1 MolmoAct2/DexHacker 29.7% / 39.0；2 WALL-OSS-0.5/Generalist Robotics 28.5% / 38.9；3 DreamZero/World Model Lab 27.9% / 37.9；4 Spirit-v1.5/VLAGO 25.9% / 34.4；5 DM0/Embodied AI Institute 23.5% / 31.7；6 π0.5/RoboReasoner 22.8% / 30.6；7 GigaBrain-0/xembody 22.6% / 29.5；8 GR00T N1.5/Humanoid Dynamics 20.5% / 28.1 | [S2] |
| F8 | 头部路线差异 | MolmoAct2：Action Reasoning Model，Molmo2-ER + flow-matching action expert，3D/depth token，单次动作约 180 ms（基础）/ 790 ms（自适应深度）；WALL-OSS-0.5：4B，26 维相对动作 + 6D rotation，15 Hz；DreamZero：14B World-Action Model，7 Hz；Spirit-v1.5：Qwen3-VL-4B + DiT，约 5.4B；DM0：2.4B，空间 CoT + flow matching；GigaBrain-0：世界模型生成数据 + RGB-D + 具身 CoT | [S11][S12][S13][S14][S15][S16] |
| F9 | 公开 UniBot 复现 | LingBot-VLA 2.0 LoRA：6.3B，32 任务 33,276 episodes，joint 14 臂 + 2 夹爪 + 4 腰 + 3 base，state-relative delta，`use_length=50`，4090 上约 0.35 s/chunk；muscle-memory：800,513 参数，仅本体+语言、无视觉，17/32 任务，3–5 ms/chunk，夹爪 stall 接触监督；GR00T N1.7：3B，第 4 个头部相机 ablation 后臂精度变化 0.00%，录制 EE 比关节滞后 10 帧 / 333 ms，需 FK 重算，chunk 40 但每 8 步重推理最优，`state_dropout=0.2` | [S17][S18][S19] |
| F10 | 接触/力觉文献 | CoPRE：G1 上纯本体接触检测，82.2% recall，无需力传感器，检测后 retreat / retry；SixthSense：G1 全身 wrench 估计，约 50 ms；FACTR 2 / NEXT：10 分钟自由运动数据训练外力矩估计，FIRST 对接触前后重采样使 BC 任务进度 +17%；NoContactNoWorries：视觉+本体接触估计作为 pseudo-tactile | [S20][S21][S22][S23] |

> 检索备注：`unibot.unitree.com` 的静态资源直连会被 EdgeOne 拦截（HTTP 567），榜单与任务 JSON 经 `r.jina.ai` 读取；Feishu 手册在 2.1 节后被懒加载截断。**单次时限“180 s”与“延迟是否计分”未在已抓取段落中复核**，本文件不把它们当作硬结论。  
> 计数口径：官网写 32,000 段（约数）；HF 集合逐项相加为 33,282；LingBot 模型卡写 33,276。差异来自统计口径/上传批次，训练规划以集合逐项数为准。

---

## 1. 头部方案与瓶颈分析

### 1.1 榜单告诉我们的三件事

1. **成功率天花板真实存在**：榜首 29.7%，前八名 20.5%–29.7%，没有模型越过 30%。这不是“再大 2B 参数”就能解决的线性问题。
2. **前三名是紧密簇**：29.7 / 28.5 / 27.9，差距 1.8 pp；步骤分 39.0 / 38.9 / 37.9，差距 1.1 分。一次系统级修复（例如 human_4 恢复）就可能改变名次。
3. **步骤分系统性高于成功率约 9–10 分**：说明“做对一部分”很常见，“整任务成功”很难。这与 2–5 个顺序评分步骤、失败会阻断后续步骤的结构一致。**进度感知与恢复**比“再拟合一遍演示”更接近失分根因。

### 1.2 头部路线不是同一条

- **MolmoAct2（#1）**：强在 3D / 空间推理与开放世界语义；但官方博客明确承认它一次规划 10–30 步并**开环执行整段**，中途遇到障碍/人為干扰不会重规划，批次切换还会抖动。这正好是闭环恢复层的切入点。
- **WALL-OSS-0.5（#2）**：强在相对动作表示与大规模多本体预训练；技术报告显示其在 15 个真机任务上平均进度 60.5，高于 π0.5 的 43.0 与 DreamZero 的 33.4；但零样本下“叠毛巾 / 插充电器 / 摆桌”这类**可变形与精细接触**任务仍低于 20%。
- **DreamZero（#3）**：14B World-Action Model，联合预测未来视频与动作，7 Hz 实时控制，泛化强但推理重；说明世界模型路线有竞争力，但不是唯一路线，且 14B 的部署成本不适合作为第一版。
- **Spirit-v1.5 / DM0 / GigaBrain / π0.5 / GR00T**：分别在 RoboChallenge 等基准上很强（DM0 报告 62% specialist、Spirit 50.33%），但在 UniBot 只有 20.5%–25.9%。**跨基准迁移存在明显折扣**，不能把其他榜的结论直接搬过来。

### 1.3 八个可验证瓶颈

| 编号 | 瓶颈 | 证据 | 影响 |
|---|---|---|---|
| B1 | 长程顺序步骤的复合误差 | 2–5 个评分步骤；步骤分比成功率高约 9–10 分 | 前一步失败会吞掉后续分；需要 step-aware 进度估计 |
| B2 | 接触密集任务没有力/触觉 | 官方观测无 torque/force；WALL-OSS 零样本在叠毛巾/插充电器 <20%；muscle-memory 的接触原语“尚未接入 BC 策略” | 插拔、拉链、开锁、针管、叠毛巾等任务缺少接触反馈 |
| B3 | `human_4` 完成后破坏 | 30/32 任务有 `human_4_note`；按 5 类泛化各 2 次推断约占 2/10 次运行 | 策略“完成后停止”会被人类回退；最终状态失效，成功率被直接抹掉 |
| B4 | 运动学/动作契约不一致 | 录制 EE 比关节滞后 333 ms；`joint`/`ee` 互斥；数据集与评测动作空间存在腰/腿/`pivot` 映射差异；GR00T 需 FK 重算 EE | 直接用录制 EE 会污染 15/46 维状态；动作空间选错会浪费基座能力 |
| B5 | 远程推理与固定 chunk 的延迟约束 | LingBot 6.3B 在 4090 上约 0.35 s/chunk；GR00T 每 8 步重推理最优（30 Hz 下 0.27 s）；chunk 8/40/50 都被头部使用 | 推理慢于 chunk 执行会“饿死”控制器；chunk 太长则开环漂移 |
| B6 | 3D / 场景理解不足 | MolmoAct2 靠 3D/depth 推理登顶；GigaBrain 用 RGB-D + CoT；多数 VLA 只做 2D 特征 | 遮挡、深度、物体关系与“是否真的完成”判断弱 |
| B7 | 缺少失败/恢复演示 | 32 个数据集都是成功轨迹；FACTR 2 证明接触前后重采样可 +17%，但 UniBot 没有失败数据 | 策略不知道“抓空/卡住/被破坏后怎么办” |
| B8 | 任务泛化与语言条件 | 每任务约 1k 演示，数据基本均衡（969–1,530）；`unseen_object_3`、`human_1/4` 是主要泛化轴 | 不是“长尾数据不平衡”问题，而是**任务异质性与扰动鲁棒性**问题 |

---

## 2. 对旧轮内容的修剪（不推倒重来）

旧 `research.md` 来自另一条 loop（SC2M-12 / TEMPO-CUE-v6 / UniBot-V8）。其中有些抽象思路可保留，但多条“事实”与官方接口/规则冲突，必须显式删除：

| 旧内容 | 问题 | 本轮处理 |
|---|---|---|
| `HangCup` 仅 44 episodes、`FoldTowel` 1.05k，需 task-balanced sampling | 官方集合显示 HangCup 为 **1,043** episodes；32 任务合计 **33,282**，每任务 969–1,530，基本均衡 | 删除“严重不平衡”论据；不作为独立创新点，仅在训练时保留轻度困难任务上采样 |
| TAM 地形适应（flat/stairs/soft/hard/uneven） | 赛事是桌面操作，没有地形；官方任务/观测无 terrain 字段 | 删除 TAM；保留“按任务/阶段调制保守度”的抽象思想，落到 PFP/SGP 阈值 |
| VEX-T 三模态触觉融合（touch/force/vision） | 官方观测与数据集**没有触觉/力通道**；`read_tactile()` / `read_force()` 不存在 | 删除 VEX-T；用 PFP 的“位置跟踪误差 + 夹爪 stall + 视觉”替代 |
| F46–F48：地形分类上报、视觉编码器特征上报、示范数据 hash（N≥50） | 官方手册与任务页无此要求；日期标注为 2026-12-16（未来），来源不可核 | 整段删除；不进入产物 |
| SBM-E 稀疏/稠密评测基准分层 | 官方排名只有成功率/步骤分，没有稀疏度分层接口 | 删除 SBM-E；保留“按任务难度/阶段分配验证预算”的抽象思想 |
| GOPS 原语、HDP-M 层级规划、UX-Feedback、PEER、CDR 等 | 部分是自创术语，部分与官方接口无关；但“层级闭环、置信度门控、进度反馈、动作平滑、warm-start”是合理方向 | 保留**抽象原则**，在 §3 重新推导为 PFP / SGP / CPR / KAR / LAC，不沿用旧编号与虚构事实 |

**修剪结论**：本轮不继承旧版的接口假设与数字；只继承“闭环、门控、进度、平滑、预热”五个设计原则，并用官方证据重新落地。

---

## 3. 创新点清单（8 项）

### 3.0 总览

| ID | 创新点 | 一句话 | 预期收益（假设，需消融） | 成本 | 主要风险 | 依赖 |
|---|---|---|---|---|---|---|
| I1 | **PFP** Proprioceptive Force Proxy | 用关节跟踪误差 + 夹爪 stall + 腕部视觉做“无传感器力觉”接触事件 | 接触密集任务 +1–3 pp | 1 GPU·天，<1M 参数 | 误报/任务相关阈值 | 无 |
| I2 | **KAR** Kinematic Action Reparameterization | 相对动作 + 6D rotation + FK 一致性 + joint/ee 双适配 | 全局 +1–2 pp | 1 GPU，URDF | FK 误差/奇异点 | 无 |
| I3 | **SGP** Score-step Scene-graph Progress | 把官方评分步骤编码成物体关系谓词，在线判断“做到第几步、是否被回退” | 步骤分 +2–5；为 CPR 提供触发 | 1 GPU，检测器/VLM | 遮挡/误检 | 无 |
| I4 | **CPR** Contact–Progress Recovery | PFP + SGP + 恢复原语的模型无关闭环层（**本轮主押注**） | 总成功 +3–6 pp | 基座 + 轻量模块 | 恢复震荡/时间预算 | I1+I3 |
| I5 | **HSC** Human-Sabotage Curriculum | 用扰动/回退数据训练“完成后继续验证并重做”的能力 | `human_4` 子集 +5–10 pp | 仿真/数据工程 | sim-to-real | I3+I4 |
| I6 | **LAC** Latency-Aware Contract | 按实测延迟选观测、分辨率、chunk 与异步推理 | 稳定性 +1–2 pp | 无训练， profiling | 网络抖动 | 无 |
| I7 | **BIC** Bimanual Interaction Coordination | 领从角色 + 相对 SE(3) + 跨臂注意力 | 双手任务 +1–3 pp | 1 GPU | 角色分配错误 | I2 |
| I8 | **WSM** World-Model Surprise Monitor | 轻量 latent dynamics 预测误差，作为第三路异常信号 | 可选 +0–2 pp | 1 GPU | OOD 误报 | I4 |

> 预期收益是**待验证假设**，不是承诺。所有数字都要用单任务测试通道 + 离线消融来证伪。

---

### I1 · PFP：Proprioceptive Force Proxy（无传感器“力觉”）

**动机**  
官方观测只有关节位置、夹爪开合、EE pose、`lower_body` 和 4 路相机，没有力矩/电流/触觉。接触密集任务（PlugCharger、PlugInEthernet、DisconnectEthernet、Unlock、ZipUp、SyringeWaterTransfer、FoldTowel、ToolboxStorage）恰恰最需要“有没有碰到、是不是抓空、是不是卡住”。公开的 muscle-memory 已经证明夹爪 stall 是可用的接触信号：HangCup 自由运动 gap 的 p99 为 +0.04，夹住杯子时 gap 约 +0.247 并持续约 18 帧，stall 宽度聚在 0.313（杯把）；其 `contact.py` 自述该接触原语“尚未接入 BC 策略”，现有 submission 主要把 stall 用于夹爪闭合监督。CoPRE 在 G1 上用纯本体做到 82.2% recall，SixthSense 用本体+IMU 做全身 wrench，FACTR 2 用 10 分钟自由运动训练外力矩并把接触前后重采样做到 +17%。这些结果说明：**没有力传感器也可以构造“力觉代理”，关键是把信号接进闭环**。

**与现有做法的差异**  
- 不新增硬件，不假设 torque 可用；只用评测接口真实存在的量。
- 不只做夹爪 stall：融合关节指令-实际跟踪误差、夹爪 gap/宽度、腕部视觉光流/遮挡、`lower_body` 扰动、任务阶段先验。
- 输出不是“力矩数值”，而是**接触事件/类型**（free / contact / slip / stall / missed），直接服务于恢复决策。
- 用公开数据的 stall 规则做伪标签，再用视觉交叉验证；可按任务校准（muscle-memory 的 `calibration.json` 已给出多任务 held width）。

**可行性**  
- 30 Hz 数据，指令与状态同时间戳；跟踪误差可离线计算，推理时用最近 8–16 帧。
- 夹爪 stall 规则已验证；视觉可用腕部相机做光流/物体位移交叉检查。
- 小 TCN/MLP（<1M）即可；CPU 推理 <1 ms，GPU 可忽略。
- 离线伪标签：夹爪闭合且稳定、测量宽度大于 `min_held_width` → contact；演示阶段中已知接触窗口 → 正样本；自由空间 → 负样本；再用视觉校验。

**资源**  
1 张 GPU 训练 <1 天；<1M 参数；推理 <1 ms；无需额外传感器或仿真。

**最小落地步骤**  
1. 从 32 个数据集中提取 `q_cmd`（动作）、`q`（状态）、夹爪指令/测量、腕部视频、语言/任务 ID。  
2. 用 muscle-memory 的 stall 规则 + 演示阶段 + 视觉光流生成伪标签；按任务统计 held width 与阈值。  
3. 训练 TCN 接触分类器（BCE + 类型 CE + 时间平滑），在留出任务上测 AUROC/F1。  
4. 接入策略：接触事件驱动 `HOLD_GRIPPER`、`RE_GRASP`、`RETREAT`；先在单任务通道验证。  
5. 与无 PFP 的基座做 A/B，记录接触密集子集成功率与误报率。

**风险**  
- 位置跟踪误差受控制器刚度、重力、负载影响，可能把“正常跟踪滞后”误判为接触。缓解：按任务校准、只看稳态误差、加视觉交叉验证、保守阈值 + 迟滞。  
- 夹爪 stall 在软物体/薄物体上可能不明显。缓解：融合腕部视觉与任务阶段，不单独依赖 stall。  
- 伪标签噪声。缓解：只用高置信窗口训练，保留 `unknown` 类，在线用不确定性门控。

---

### I2 · KAR：Kinematic Action Reparameterization（运动学重参数化）

**动机**  
GR00T 的公开卡片给出一个很硬的事实：录制的 EE pose 比关节滞后 **10 帧 / 333 ms**，必须用 FK 从同一行关节重算；否则 46 维状态里有 15 维被静默污染。WALL-OSS-0.5 用 **26 维相对动作 + 6D rotation**（每臂相对 3D 位置 + 相对 6D 旋转 + 1D 夹爪，加 3D base、1D lift、2D head），避免欧拉角/四元数的不连续；GR00T 用“相对臂 + 绝对腰/夹爪”；LingBot 用 state-relative delta。UniBot 的评测又要求 `joint` 与 `ee` 二选一，数据集与评测的腰/腿/`pivot` 表示并不完全一致。**动作表示是免费的性能来源**，但需要显式适配。

**与现有做法的差异**  
- 不是简单复制某个模型的 action space，而是做一个**统一适配器**：训练时用相对 3D + 6D rotation + 夹爪 + `pivot`；部署时可切 `joint` 或 `ee`。  
- 加 FK 一致性辅助损失：由关节预测 EE，与 FK 重算的 EE 对齐；用 `recomputed_ee_valid` 做掩码。  
- 对双臂加“相对协调”表示（左臂相对右臂/相对躯干），为 BIC 留接口。  
- 对 chunk 做相位感知：接触前用较短执行窗口，运输段可用较长 chunk。

**可行性**  
- 数据集提供左右臂关节、EE pose、`recomputed_ee_valid`；G1 URDF 公开；FK 可在 CPU 上批量计算。  
- 6D rotation 是成熟表示；相对动作在 WALL-OSS / GR00T / LingBot 上都被验证。  
- 单卡即可训练适配头；不改评测器。

**资源**  
G1 URDF + PyTorch；1 张 GPU；无额外数据；FK 预处理一次即可。

**最小落地步骤**  
1. 用 URDF 实现 G1 双臂 FK，核对 `recomputed_ee_valid` 与录制 EE 的偏差。  
2. 把数据转成相对 3D + 6D rotation + 夹爪 + `pivot`；保留绝对关节版本用于 `joint` 部署。  
3. 在基座上加 FK 一致性辅助损失（小权重），训练/微调。  
4. 实现 `joint ↔ ee` 适配层与限幅/平滑；用单任务通道验证两种控制空间。  
5. 消融：绝对 vs 相对、欧拉 vs 6D、是否 FK 辅助。

**风险**  
- URDF 与实机 DH/零位不一致。缓解：用 `recomputed_ee_valid` 和公开 GR00T 约定交叉验证；先小权重。  
- 6D rotation 归一化/正交化误差。缓解：Gram-Schmidt 或 SVD 投影。  
- `joint` 控制更稳但泛化弱，`ee` 泛化好但可能超限。缓解：默认 `joint`，在抓取/插入阶段切 `ee` 或混合。

---

### I3 · SGP：Score-step Scene-graph Progress（评分点场景图进度）

**动机**  
每个任务有 2–5 个官方评分步骤，步骤分 20–50；`human_4` 又会在完成后破坏（翻开毛巾、拉开拉链、打开笔盒、拿走叠好的碗）。如果策略不知道“现在第几步”“上一步是否还成立”，它就无法保护已经拿到的分。MolmoAct2 的 3D 推理是 #1 的关键，但它开环执行 10–30 步；一个**任务条件、物体关系级**的进度验证器正好补上这个缺口。

**与现有做法的差异**  
- 不做通用“任务进度分类器”，而是把官方 rubric 编码成**物体关系谓词**：`grasped(o)`、`on(o1,o2)`、`in(o1,o2)`、`closed(o)`、`inserted(o1,o2)`、`upright(o)`、`placed(o,region)`。  
- 每个评分步骤是谓词合取；输出每步置信度与“完成不变量” `I(t)`。  
- 完成后继续以 5–10 Hz 监控 `I(t)`；一旦已完成谓词掉下去，触发重做。  
- 用多视角（高位双目 + 双腕）和深度，而不是单张 RGB。

**可行性**  
- 32 个任务 JSON 已给出步骤与分值；任务页每个任务有 5 段示范视频（`episodes` 恰为 5 条，推断对应 5 类泛化），可用于标定/验证。  
- 开放词汇检测/分割 + 深度 + 跟踪即可覆盖大多数物体关系；复杂任务可用小 VLM 兜底。  
- 5–10 Hz 足够，不需要每帧跑大模型。

**资源**  
1 张 GPU 跑检测器/小 VLM；32 套任务谓词；演示帧伪标签；无需仿真。

**最小落地步骤**  
1. 为 32 任务写谓词表（先覆盖 8 个接触/双手任务，再扩展）。  
2. 用演示视频与任务 JSON 生成步骤标签；用检测/分割/深度估计物体状态。  
3. 训练/校准每步置信度与阈值；在留出演示上测步骤准确率。  
4. 接入 CPR：进度平台期 → 重试；完成不变量下降 → 重做。  
5. 在 `human_4` 注记任务上做离线回放与单任务测试。

**风险**  
- 遮挡、透明/反光物体、细长物体（针管、网线、钥匙）检测不稳。缓解：多视角、腕部近景、深度、时序跟踪、置信度门控。  
- 误报导致无意义重做。缓解：只在高置信 + 连续 N 帧 + 迟滞时触发；重做次数上限。  
- rubric 谓词与评测器判定不完全一致。缓解：用官方步骤文本 + 视频校准；以“保守触发”为原则。

---

### I4 · CPR：Contact–Progress Recovery（本轮主押注）

**动机**  
B1–B3 是同一个问题的三个面：策略在长程任务中既不知道“接触是否发生”，也不知道“步骤是否还成立”，更不会在 `human_4` 破坏后重做。PFP 和 SGP 分别提供两路证据；把它们合成一个**模型无关的闭环恢复层**，可以在不改基座的情况下直接减少失分。榜单前三只差 1.8 pp，这类系统级修复的性价比最高。

**与现有做法的差异**  
- 不是再训一个更大的 VLA，而是在强基座外面加“接触 + 进度”双通道监控与恢复原语。  
- 不只处理动作级异常（抓空/卡住），还处理**任务级异常**（步骤未推进、完成后被回退）。  
- 恢复原语是可解释的（HOLD / RETREAT / RE_GRASP / RE_ALIGN / RE_PLACE / RE_EXEC_STEP / RE_ZIP / FALLBACK），便于调试与安全约束。  
- 触发用代价敏感门控：只有在“预期收益 > 时间/风险成本”时才干预，避免恢复震荡。

**可行性**  
- 可外挂 LingBot-VLA 2.0 LoRA、GR00T N1.7、π0.5 或 MolmoAct2-G1 微调；基座只提供动作，CPR 只做选择/覆盖。  
- PFP/SGP 都是轻量模块；恢复原语第一版可用规则/行为树，不需要大量训练。  
- 单任务测试通道可先验证，再进 generalist 榜。

**资源**  
基座 1 张 GPU（或按基座规模）；PFP <1M；SGP 1 张 GPU（可与基座共用，分时）；恢复原语 CPU；总增量 <50 ms（不含 SGP 大模型）。

**最小落地步骤**  
1. 实现 wrapper：`metadata` / `get_action` / `reset`，内部维护观测缓冲、上一动作、步骤状态。  
2. 接 PFP + SGP；先只启用 `SABOTAGE` 与 `CONTACT_MISS` 两类触发。  
3. 实现 6 个恢复原语与安全约束（最多 2 次/步、冷却、时间预算、失败回退）。  
4. 在 8 个接触/双手任务上离线回放 + 单任务测试；记录触发准确率与恢复成功率。  
5. 扩展到 32 任务；做“基座 / +PFP / +SGP / +CPR”消融；再提交 generalist。

**风险**  
- 恢复动作把本来成功的任务弄坏。缓解：保守触发、只在已完成谓词掉下去或明确抓空时干预、失败立即回退基座。  
- 时间预算被恢复耗尽。缓解：每步最多 2 次、全局预算、优先级排序。  
- PFP/SGP 同时误报。缓解：要求两路证据或高置信单路 + 视觉确认；记录触发日志用于离线复盘。  
- 基座与 wrapper 的动作频率/延迟不匹配。缓解：LAC 的异步/ chunk 适配。

---

### I5 · HSC：Human-Sabotage Curriculum（完成后破坏课程）

**动机**  
32 个数据集都是成功演示，没有“被抓空/被卡住/被人类回退”的负样本。但 `human_4` 注记明确告诉我们会发生什么：毛巾被翻开、拉链被拉开、笔盒被打开、叠好的碗被拿走、架子被移动。FACTR 2 的 FIRST 已经证明：对接触前后片段重采样能显著提升长程任务进度（+17%）。我们需要把“破坏—检测—重做”变成训练/评测闭环。

**与现有做法的差异**  
- 不是笼统的数据增强，而是**按官方 human_4 注记生成任务特定的回退事件**。  
- 用 SGP 的完成不变量作为奖励/触发信号，训练“完成后继续监控并重做”的策略。  
- 第一版可以只用脚本化扰动 + 行为树恢复；第二版再用仿真生成恢复轨迹。

**可行性**  
- 任务页每任务 5 段视频（推断含 human_4 示例）可用于提取扰动类型；但直连资源被拦截，实际可用 HF 数据集视频与注记文本。  
- 仿真（Isaac/MuJoCo）可对物体位姿/关节状态做脚本扰动；不需要高保真接触也能训练“检测—重做”的高层逻辑。  
- 真实单任务通道可用于小规模验证。

**资源**  
仿真环境 + 任务资产；1 张 GPU；数据工程为主；若只做脚本扰动，成本可控。

**最小落地步骤**  
1. 从 30 个 `human_4_note` 抽取扰动模板（移动/拿走/打开/拉开/翻开）。  
2. 在仿真中对已完成状态注入扰动，记录 SGP 变化与恢复动作。  
3. 训练/编写恢复选择器；用 SGP 完成不变量做成功判据。  
4. 在真实单任务通道验证 3–5 个代表性任务。  
5. 把恢复数据回流到 PFP/SGP 阈值校准。

**风险**  
- 仿真扰动与真实人类动作分布不一致。缓解：以“状态回退”而非“人类动作”建模；真实通道校准。  
- 恢复策略过拟合特定扰动。缓解：多样化扰动类型与物体位姿；保留规则兜底。  
- 时间成本高。缓解：第一版只做脚本化恢复，不训练大模型。

---

### I6 · LAC：Latency-Aware Contract（延迟感知的观测/动作契约）

**动机**  
远程 API、固定 `action_chunk_size`、30 Hz 数据、6.3B 基座约 0.35 s/chunk；GR00T 又显示每 8 步重推理最优（0.27 s）。如果推理时间 ≥ chunk 执行时间，控制器会等；如果 chunk 太长，开环误差会累积。官方接口允许我们选择观测键、图像分辨率和 chunk 大小，这是**不需要训练**的稳定性来源。

**与现有做法的差异**  
- 把“模型精度”与“部署契约”分开优化：先测 p50/p95 延迟，再决定 chunk、相机数、分辨率、是否异步。  
- 用 3 相机（左右高位 + 左腕）作为默认，右腕按任务需要开启；高位 240×320、腕部 128×128 起步。  
- 异步推理：执行当前 chunk 的同时预取下一个 chunk；重叠混合，避免切换抖动。  
- 按任务阶段动态选择执行步数（接触前短、运输段长）。

**可行性**  
- `metadata` 直接支持；评测器会按声明发送/缩放；不需要改官方代码。  
- 公开提交已经验证 3–5 ms（小模型）到 0.35 s（6.3B）的延迟范围；可先 profiling 再定契约。  
- 4 相机中第 4 个头部相机被 GR00T  ablation 证明对臂精度 0.00% 影响，可省带宽。

**资源**  
无训练；1 张 GPU profiling；异步队列/线程；网络抖动测试。

**最小落地步骤**  
1. 在目标机器上测基座 p50/p95 推理延迟与网络 RTT。  
2. 选 chunk：`T_a ≥ ceil(latency × control_hz)`，并留 1.5× 余量；默认 32–50，执行 8–16 步。  
3. 实现异步预取 + 动作混合；记录切换处的关节跳变。  
4. 消融 3 vs 4 相机、240×320 vs 480×640、chunk 8/16/32/50。  
5. 把最优契约写进 `metadata`，固定下来做后续消融。

**风险**  
- 图像太小损失精度。缓解：腕部近景保留较高分辨率；按任务切换。  
- chunk 太长导致漂移。缓解：执行头部 + 异步重推理；接触阶段缩短。  
- 网络抖动导致饥饿。缓解：本地缓存/预测、chunk 下限、降级到小模型。

---

### I7 · BIC：Bimanual Interaction Coordination（双手协调）

**动机**  
官方能力维度明确包含“双手协调”；32 任务中 FoldTowel、ZipUp、ToolboxStorage、PackBag、SyringeWaterTransfer、StackBowls、StoreEarphones 等都依赖双臂配合。WALL-OSS、Spirit-v1.5、MolmoAct2 都把双手/相对动作作为重点。独立双臂策略容易出现“左手等右手/互相碰撞/相对位姿漂移”。

**与现有做法的差异**  
- 显式领从角色（leader/follower）与相对 SE(3) 表示；角色由语言/任务先验选择。  
- 跨臂注意力 + 相对位姿约束；在动作头上输出“绝对 + 相对”双头，部署时用相对头保持协调。  
- 碰撞/工作空间约束作为动作后处理，不进入学习。

**可行性**  
- 数据集同时包含双臂关节/EE；FK 可用；跨臂注意力可在现有基座上加轻量 adapter。  
- 评测动作空间支持双臂；不需要额外传感器。

**资源**  
1 张 GPU；FK；无额外数据。

**最小落地步骤**  
1. 为双手任务标注领从角色与相对位姿轨迹。  
2. 在动作头加相对 SE(3) 预测与跨臂注意力。  
3. 训练/微调；用相对位姿误差与双臂碰撞率评估。  
4. 在 FoldTowel/ZipUp/Toolbox 上做单任务 A/B。

**风险**  
- 角色分配错误。缓解：语言先验 + 失败回退独立双臂。  
- 相对约束过强导致无法适应扰动。缓解：约束软化/可学习权重。  
- 双手任务数据量有限。缓解：共享主干 + 轻量 adapter。

---

### I8 · WSM：World-Model Surprise Monitor（世界模型惊喜监控）

**动机**  
DreamZero 以 14B WAM 排到 #3，说明“预测未来”对泛化有帮助；但 14B/7 Hz 的成本不适合第一版。我们可以只取“预测误差”作为异常信号：如果观测/本体状态与轻量 latent dynamics 的预测偏差突然变大，说明发生了接触、卡住、被人为移动等事件。这与 PFP（接触）和 SGP（进度）互补。

**与现有做法的差异**  
- 不训练完整 WAM 策略，只训练一个小型 latent dynamics / RSSM 作为监控器；冻结视觉编码器，预测下一帧 latent 与本体状态。  
- 输出 surprise 分数，作为 CPR 的第三路低权重证据；不直接生成动作。  
- 比 DreamZero 便宜 1–2 个数量级。

**可行性**  
- 32k 成功演示足够训练小 latent model；冻结 DINO/CLIP 类特征可降低计算。  
- 推理 10–20 ms；1 张 GPU。  
- 可与 PFP/SGP 共用视觉 backbone。

**资源**  
1 张 GPU；小型 latent model；无额外数据。

**最小落地步骤**  
1. 用冻结视觉编码器 + 本体状态训练 latent dynamics（重建 + 预测）。  
2. 在留出任务上校准 surprise 分布与阈值。  
3. 作为 CPR 第三路信号接入，先只记录不触发。  
4. 若离线 AUROC 足够，再参与触发；否则只做日志。

**风险**  
- 人类扰动是 OOD，预测误差可能普遍偏高。缓解：按任务/阶段校准，只用相对变化。  
- 误报。缓解：低权重、需与 PFP/SGP 一致。  
- 计算/显存。缓解：冻结 backbone、半精度、5–10 Hz。

---

## 4. 优先级与组合

| 优先级 | 组合 | 理由 | 预期首轮收益 |
|---|---|---|---|
| P0 | 基座 + **KAR** + **LAC** | 不改算法核心，先修正动作契约与部署契约；风险最低，所有后续消融的干净基线 | +1–3 pp |
| P0 | **PFP** | 接触密集任务是明确短板；公开 stall 规则已验证，落地快 | +1–3 pp（接触子集） |
| P0 | **SGP → HSC → CPR** | 直接针对 `human_4` 与步骤分；榜单前三差距小，系统级修复性价比最高 | +3–6 pp（主押注） |
| P1 | **BIC** | 双手任务占比高，但实现复杂度高于 PFP/SGP | +1–3 pp（双手子集） |
| P2 | **WSM** | 作为第三路信号可选；先记录后触发，避免过度工程 | +0–2 pp |

**基座选择**：第一版优先 **LingBot-VLA 2.0 LoRA**（已在 32 任务 33,276 episodes 上训练，joint 相对动作，单 4090 可训，0.35 s/chunk），因为它与 UniBot 数据/动作最接近；备选 **GR00T N1.7**（3B、30 Hz、相对臂、FK 约定清晰）或 **π0.5 / MolmoAct2-G1 微调**。CPR 是 wrapper，基座可替换。

**为什么不是“直接训更大模型”**：前三名路线不同、规模不同，却都停在 30% 以下；DM0/Spirit 在别的榜很强，在 UniBot 只有 23.5/25.9。说明瓶颈更多在**任务结构、接触反馈、完成后鲁棒性与动作契约**，而不是单纯的参数规模。先把这些“系统性失分”修掉，再考虑放大。

---

## 5. 最值得押注的创新点

**把 PFP 的接触事件与 SGP 的评分点进度/完成不变量合成 CPR 闭环恢复层，外挂在强基座 VLA 上；它不追求更大的模型，而是直接修复“接触失败无传感”与“完成后被人类破坏”这两个官方评测中最痛、最可验证的失分点。**

---

## 6. 来源与检索日期

| 编号 | 来源 | 链接 | 检索日期 | 用途 |
|---|---|---|---|---|
| S1 | UniBot 挑战赛任务页 | https://unibot.unitree.com/challenges.html | 2026-12-08 | 32 任务、32,000 episodes、G1 |
| S2 | UniBot 实时排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-08 | 前 8 名成功率/步骤分 |
| S3 | 参赛手册（EN） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 2026-12-08 | 单模型、10 次评测、5 类泛化、排名规则 |
| S4 | 提交模板 / 接口文档 | https://github.com/unitreerobotics/unibot_submission | 2026-12-08 | 观测/动作目录、metadata、joint/ee、chunk |
| S5 | 数据集集合（32 个任务数据集） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-08 | 每任务 episodes、LeRobot v3.0 |
| S6 | HangCup 数据集卡与 `meta/info.json` | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-08 | 1,043 episodes、4 相机、状态/动作字段、无 torque |
| S7 | 任务 JSON：HangCup | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json | 2026-12-08 | 评分步骤、`human_1/4`、`unseen_object_3` |
| S8 | 任务 JSON：FoldTowel | https://unibot.unitree.com/tasks_v2/fold_towel/info.json | 2026-12-08 | 5 步评分、完成后翻开毛巾 |
| S9 | 任务 JSON：ZipUp | https://unibot.unitree.com/tasks_v2/zip_up/info.json | 2026-12-08 | 完成后拉开拉链 |
| S10 | 任务 JSON：PackPhone | https://unibot.unitree.com/tasks_v2/pack_iphone/info.json | 2026-12-08 | T29 三步评分、外壳盖移开 |
| S11 | MolmoAct 2 官方博客 | https://allenai.org/blog/molmoact2 | 2026-12-08 | ARM、3D/depth、180/790 ms、开环 10–30 步弱点 |
| S12 | WALL-OSS-0.5 技术报告 | https://arxiv.org/abs/2605.30877 | 2026-12-08 | 4B、26D 相对动作、15 Hz、60.5 vs 43.0 vs 33.4 |
| S13 | DreamZero 项目页 / 论文 | https://dreamzero0.github.io/ ; https://arxiv.org/abs/2602.15922 | 2026-12-08 | 14B WAM、7 Hz、泛化 |
| S14 | Spirit-v1.5 模型卡 / 博客 | https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5 | 2026-12-08 | Qwen3-VL-4B + DiT、5.4B |
| S15 | DM0 论文 | https://arxiv.org/abs/2602.14974 | 2026-12-08 | 2.4B、空间 CoT、RoboChallenge 表现 |
| S16 | GigaBrain-0 项目页 | https://gigabrain0.github.io/ | 2026-12-08 | 世界模型数据、RGB-D、具身 CoT |
| S17 | LingBot-VLA 2.0 UniBot LoRA | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora | 2026-12-08 | 6.3B、33,276 episodes、joint 相对、50 步 chunk、0.35 s |
| S18 | muscle-memory 提交 | https://github.com/palontologist/unibot-muscle-memory | 2026-12-08 | 800k、17 任务、仅本体、3–5 ms、夹爪 stall 接触原语与校准 |
| S19 | GR00T N1.7 G1 Dex1 卡片 | https://huggingface.co/RooibosT/gr00t-n1.7-g1-dex1-bct-relarm-aug-30hz-h40 | 2026-12-08 | 第 4 相机 ablation、EE 滞后 333 ms、FK、chunk 40、8 步重推理 |
| S20 | CoPRE | https://arxiv.org/abs/2609.27381 | 2026-12-08 | G1 纯本体接触检测 82.2% recall、retreat/retry |
| S21 | SixthSense | https://arxiv.org/abs/2605.01427 | 2026-12-08 | G1 全身 wrench、约 50 ms |
| S22 | FACTR 2 / NEXT / FIRST | https://arxiv.org/abs/2606.12406 | 2026-12-08 | 10 分钟自由运动、外力矩、+17% 任务进度 |
| S23 | NoContactNoWorries | https://arxiv.org/abs/2606.24450 | 2026-12-08 | 视觉+本体接触估计、pseudo-tactile |

> 注：S13 的 `arxiv.org/abs/2602.15922` 与 S15 的 `2602.14974`、S12 的 `2605.30877` 均已在 2026-12-08 通过 arXiv 页面核对标题/摘要；S20–S23 同样核对了摘要。榜单与任务 JSON 经 `r.jina.ai` 读取；官方视频/静态资源直连被 EdgeOne 拦截，故未逐帧核对视频，仅使用 JSON 注记与公开数据集。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# CPR-1：面向 UniBot-V1 的接触-进度闭环恢复层（产物区）

**版本**：CPR-1（新循环第 1 轮产物；替换旧 `TEMPO-CUE-v6 / UniBot-V8` 设计）  
**定位**：模型无关的推理时 wrapper + 三个轻量训练组件（PFP / SGP / HSC）；基座可以是 LingBot-VLA 2.0 LoRA、GR00T N1.7、π0.5 或 MolmoAct2-G1 微调。  
**目标**：在 32 任务、每任务 10 次、5 类泛化各 2 次的设置下提升平均成功率；优先修复接触失败与 `human_4` 完成后破坏，步骤分作为第二目标。  
**与旧产物的关系**：删除 TAM / VEX-T / SBM-E / F46–F48 等无官方依据的模块；保留“层级闭环、置信度门控、进度反馈、动作平滑、warm-start”五个抽象原则，在本文重新落地。

---

## 1. 约束与假设

### 1.1 已核实的硬约束

| 约束 | 内容 | 来源 |
|---|---|---|
| 任务 | 32 项桌面操作；G1；抓取/放置/双手协调 | [S1] |
| 排名 | 单一模型；每任务 10 次；5 类泛化各 2 次；平均成功率主排名；步骤分 tiebreak；再按提交时间 | [S2] |
| 接口 | `metadata` / `get_action` / `reset`；`obs_delta_indices` 选观测并堆叠；`control_space` 为 `joint` 或 `ee`；chunk ≥ 1 | [S3] |
| 观测 | 4 相机；左右臂 7+7；夹爪 1+1；EE 6+6；`lower_body` 15；语言；**无 torque/force/tactile** | [S3][S5] |
| 动作 | `joint`：左右臂 7+7；`ee`：左右 EE 6+6；共享夹爪 1+1 与 `pivot` 7 | [S3] |
| 数据 | 32 个 LeRobot v3.0 数据集；33,282 episodes；969–1,530/任务；30 fps；4 相机 480×640；无 force/torque | [S4][S5] |

### 1.2 需要标注的假设

以下是从官方规则/任务注记**推断**的，不是已核实的硬事实，落地前必须用单任务通道验证：

- **A1**：5 类泛化各出现 2 次；`human_4` 是其中一类，约占 2/10 次运行。依据：手册“5 类各 2 次” + 30/32 任务有 `human_4_note`。
- **A2**：步骤分按最终状态/评测器判定；因此“完成后被破坏”会使该步失效。依据：`human_4` 注记中的“完成后翻开/拉开/打开/拿走”只有最终状态判定才有意义。
- **A3**：任务页每任务 5 段示范视频对应 5 类泛化（`episodes` 恰为 5 条），可用于校准 SGP 与 HSC。需要实际视频核对。
- **A4**：单次时限此前记录为 180 s，但手册抓取在 2.1 节后被截断，未复核；本设计按“有限时间预算”做保守规划，不依赖具体秒数。
- **A5**：远程 API 的延迟会影响可执行步数；官方是否把延迟计入排名未在已抓取段落确认。LAC 作为稳定性优化，不假设延迟计分。

---

## 2. 系统架构

```
                    ┌──────────────────────────────┐
obs(t) ────────────►│  Base Policy π_base          │──► a_base(t:t+H)
  │                 │  (LingBot / GR00T / π0.5 ...)│
  │                 └──────────────────────────────┘
  │
  ├─► PFP: contact(t) ─────────────┐
  │   (joint tracking + gripper    │
  │    stall + wrist vision)       │
  │                                ▼
  ├─► SGP: progress(t), I(t) ─► CPR Gate ─► Recovery π_rec ─► Action Adapter ─► eval
  │   (rubric predicates +         ▲
  │    scene graph + sabotage)     │
  │                                │
  └─► WSM: surprise(t) ────────────┘  (optional, low weight)
```

**四个关键点**：

1. **基座只负责“正常动作”**：不改变其训练目标，便于替换与消融。
2. **PFP/SGP 是两路独立证据**：接触失败与进度失败可以由不同传感器/模型发现，降低单点误报。
3. **CPR Gate 是代价敏感选择器**：不是“检测到异常就重做”，而是比较恢复的预期收益与时间/风险成本。
4. **Action Adapter 统一运动学契约**：相对动作、6D rotation、FK、joint/ee 切换、限幅/平滑都在这一层完成。

---

## 3. 观测与动作契约

### 3.1 观测选择（默认）

| 键 | 用途 | 默认 |
|---|---|---|
| `observation.images.cam_left_high` | 全局场景/物体关系 | 开，240×320 或 480×640 |
| `observation.images.cam_right_high` | 双目深度/遮挡 | 开，240×320 |
| `observation.images.cam_left_wrist` | 接触/抓取近景 | 开，128×128 或 160×160 |
| `observation.images.cam_right_wrist` | 右手接触/双手任务 | 按任务开 |
| `observation.state.left_arm/right_arm` | 关节跟踪误差/PFP | `[-4,-2,0]` |
| `observation.state.left_gripper/right_gripper` | 夹爪 stall/PFP | `[-4,-2,0]` |
| `observation.state.lower_body` | 底盘/腰部扰动 | `[-4,-2,0]` |
| `observation.state.left_ee_pose_gripper_base/right_...` | EE 反馈/动作适配 | `[-4,-2,0]` |
| `observation.language` | 任务条件 | `[0]` |

> 4 相机不是必须：GR00T 的公开 ablation 显示第 4 个头部相机对臂精度影响 0.00%。默认 3 相机以省带宽；右手任务/遮挡严重时再开右腕。

### 3.2 动作空间

**joint 模式**：

```text
action.left_arm                 (T, 7)
action.right_arm                (T, 7)
action.left_gripper             (T, 1)
action.right_gripper            (T, 1)
action.pivot                    (T, 7)
```

**ee 模式**：

```text
action.left_ee_pose_gripper_base   (T, 6)   # xyz + rpy
action.right_ee_pose_gripper_base  (T, 6)
action.left_gripper                (T, 1)
action.right_gripper               (T, 1)
action.pivot                       (T, 7)
```

**训练表示（内部）**：

- 每臂：相对 3D 位置 + 相对 6D rotation + 1D 夹爪；
- 腰/腿：绝对 `pivot` 7 维或数据集 `waist_action_joint` 3 维 + `base_command` 4 维；
- 部署时由 Adapter 转成 joint 或 ee 的官方键。

### 3.3 运动学约定

- 用 G1 URDF 做 FK；EE 位置/姿态由同一帧关节重算，**不用录制 EE**（GR00T 证据：录制 EE 滞后 10 帧 / 333 ms）。
- 旋转内部用 6D，不用欧拉角；部署 `ee` 时再转 rpy。
- 用 `recomputed_ee_valid` 掩码 FK 辅助损失。
- 关节限幅、速度限幅、EE 工作空间约束、动作平滑（一阶低通/斜率限制）都在 Adapter 完成。
- `pivot` 用数据集统计均值初始化，不要发全零（muscle-memory 的证据：demo 的 pivot 不是零均值，dims 4/6 约 0.15/0.74）。

---

## 4. PFP：Proprioceptive Force Proxy

### 4.1 定义

给定时刻 `t` 的观测与最近动作：

```text
q_cmd(t-δ)  : 策略在 t-δ 发出的关节目标
q(t)        : 当前关节位置
s_cmd(t)    : 夹爪指令
s(t)        : 夹爪测量开合
I_w(t)      : 腕部图像
b(t)        : lower_body / 底盘状态
φ(t)        : 任务阶段先验（来自 SGP 或语言/步骤）
```

特征：

```text
e(t)   = q(t) - q_cmd(t-δ)
ė(t)   = e(t) - e(t-1)
g(t)   = s(t) - s_cmd(t)
ġ(t)   = g(t) - g(t-1)
flow(t)= wrist optical flow / object displacement
c(t)   = σ( TCN( [e, ė, g, ġ, flow, b, φ]_{t-k:t} ) )
```

输出：

```text
contact(t) ∈ [0,1]
type(t) ∈ {free, contact, slip, stall, missed}
width(t) : 夹爪 stall 时的物体宽度估计
```

### 4.2 伪标签

来自 muscle-memory 的夹爪接触规则（已验证）：

```text
closing = (s_cmd <= close_cmd_max)
settled = (max(s[t-k:t]) - min(s[t-k:t])) <= settle_eps
stalled = closing ∧ settled ∧ s(t) > min_held_width
contact = stalled 持续 hold_frames 帧
```

补充：

- 演示阶段中已知的接触窗口（抓取/插入/拧/拉）→ 正样本；
- 自由空间运输段 → 负样本；
- 腕部光流突然下降/物体与夹爪相对位移稳定 → 视觉正样本；
- 视觉与 stall 冲突 → `unknown`，不参与训练或低权重。

按任务校准 `close_cmd_max`、`min_held_width`、`max_stall_width`；HangCup 的公开统计：自由 gap p99 +0.04，held gap +0.247，stall 宽度 0.313（杯把）。

### 4.3 训练

```text
L_PFP = BCE(c(t), y_contact)
      + λ_type * CE(type(t), y_type)
      + λ_smooth * ||c(t) - c(t-1)||²
```

- 小 TCN：4–6 层、通道 64–128、参数量 <1M；
- 任务 embedding 或 phase one-hot 作为条件；
- 类别不平衡：对 contact/stall 上采样（参考 FIRST 的接触前后重采样思想）；
- 留出任务做 AUROC/F1，而不是只留出 episode。

### 4.4 推理与集成

- CPU <1 ms；GPU 可忽略；
- 阈值按任务校准，带迟滞：`τ_on > τ_off`；
- 接触事件驱动：
  - 闭合过程中 `HOLD_GRIPPER`（冻结手臂，让夹爪完成闭合，来自 muscle-memory）；
  - 闭合后 `contact=0` 且 `width` 太小 → `RE_GRASP`；
  - 接触后跟踪误差持续高 + 进度不动 → `RETREAT` / `RE_ALIGN`；
  - 软物体/薄物体：用视觉交叉验证，不单独依赖 stall。

---

## 5. SGP：Score-step Scene-graph Progress

### 5.1 任务图与谓词

对每个任务 `T` 构造：

```text
G_T = (O_T, R_T, P_T)
O_T : 物体节点（杯、架、毛巾、拉链、插头、插排、药瓶、工具、碗、耳机、针管...）
R_T : 关系（on, in, closed, inserted, upright, grasped, aligned, placed）
P_T : 评分步骤对应的谓词合取
```

通用谓词：

```text
grasped(o)          : 夹爪闭合且 o 与夹爪相对位姿稳定
on(o1, o2)          : o1 在 o2 上方/支撑面上
in(o1, o2)          : o1 在 o2 内部/容器内
closed(o)           : 拉链/盖子/盒子闭合
inserted(o1, o2)    : 插头/针管/网线进入目标
upright(o)          : 物体直立/摆正
aligned(o1, o2)     : 相对位姿在容差内
placed(o, region)   : 在指定区域/标记上
```

步骤：

```text
step_k = ∧_{p ∈ P_k} p
p_k(t) = confidence(step_k | o_{≤t}, l)
I(t)   = ∧_{k ∈ completed} p_k(t)      # 完成不变量
```

### 5.2 任务谓词示例

| 任务 | 评分步骤 → 谓词（示例） |
|---|---|
| HangCup | `grasped(cup_handle)`；`on(cup, rack_marker)` |
| FoldTowel | `flat(towel)`；`folded(towel,1)`；`folded(towel,2)`；`folded(towel,3)`；`placed(towel, side)` |
| ZipUp | `aligned(pouch)`；`closed(zipper)` |
| PlugCharger | `grasped(plug)`；`grasped(socket)`；`inserted(plug, socket)` |
| ToolboxStorage | `in(tool_i, box)`（先 2 个 → 全部工具）；`closed(lid)`；`locked(lock)` |
| StackBowls | `on(bowl1, center)`；`on(bowl2, bowl1)`；`on(bowl3, bowl2)` |
| RemovePinnedNote | `in(pin_i, box)`；`in(label, box)` |
| StoreEarphones | `grasped(case)`；`in(left_earbud, case)`；`in(right_earbud, case)`；`closed(case)`；`in(case, box)` |
| SyringeWaterTransfer | `grasped(syringe)`；`in(syringe, big_cup)`；`in(syringe, small_cup)` |

> 这些谓词由任务 JSON 的 `score_steps` 直接映射；完整 32 任务表放在 `sgp_predicates.yaml`（产物代码的一部分）。

### 5.3 感知与训练

- 感知：开放词汇检测/分割 + 深度 + 多目标跟踪；腕部近景补细节；困难任务用小 VLM 兜底。
- 多视角融合：高位双目给全局关系，腕部给接触/插入细节。
- 标签：演示视频 + 任务 JSON 步骤 + `human_4` 注记；必要时人工标 200–500 帧/任务。
- 输出：每步 `p_k(t)`、`I(t)`、物体状态图；5–10 Hz。
- 校准：温度缩放/等渗回归；按任务设 `τ_done`、`τ_drop`。

### 5.4 异常判定

```text
PROGRESS_STALL : p_k(t) - p_k(t-Δ) < ε_progress  for N_p steps
SABOTAGE       : p_k(t) < τ_drop  after  max_{s<t} p_k(s) > τ_done
```

`SABOTAGE` 是 CPR 最重要的信号：它直接对应 `human_4` 的“完成后破坏”。

---

## 6. CPR Gate 与恢复原语

### 6.1 失败类型

| 类型 | 条件 | 典型场景 |
|---|---|---|
| `CONTACT_MISS` | 期望接触 ∧ `contact(t) < τ_c` ∧ 夹爪已闭合 ∧ 持续 N_c 帧 | 抓空、夹爪闭在空气里 |
| `CONTACT_STUCK` | `contact(t) > τ_s` ∧ 进度平台 ∧ 跟踪误差高 | 卡住、插不进、拉链卡住 |
| `PROGRESS_STALL` | `p_k` 平台超过 N_p 步 | 抓到了但放不进、对不准 |
| `SABOTAGE` | 已完成谓词掉到 `τ_drop` 以下 | 毛巾被翻开、拉链被拉开、笔盒被打开、碗被拿走 |
| `UNEXPECTED_CONTACT` | 非期望阶段 `contact(t) > τ_u` ∧ 跟踪误差高 | 碰撞、桌面/架子挡住 |
| `KINEMATIC_ANOMALY` | `||q(t)-q_cmd(t-δ)|| > τ_q` 持续 N_q 帧 | 关节限位、控制器异常、被外力推 |

### 6.2 恢复原语

| 原语 | 动作 | 适用 |
|---|---|---|
| `HOLD_GRIPPER` | 冻结手臂，保持夹爪指令，等待闭合完成 | 夹爪闭合中；防止“未见闭合就撤退” |
| `RETREAT` | 沿 `-normal` 或 `-EE_velocity` 后退 2–5 cm | 卡住、意外接触、插入失败 |
| `RE_GRASP` | 张开 → 抬起 → 重新对准 → 闭合 → 用 PFP 验证 | 抓空、抓偏、滑落 |
| `RE_ALIGN` | 回到预接触位姿/任务关键位姿 | 对不准、插入前 |
| `RE_PLACE` | 重新抓取并放置到目标谓词区域 | 放置失败/被移动 |
| `RE_EXEC_STEP` | 重放当前评分步骤的演示片段/基座动作 | `SABOTAGE`、步骤回退 |
| `RE_ZIP` / `RE_OPEN` / `RE_CLOSE` | 任务特定原语（拉链、开盖、合盖） | ZipUp、OpenPillBottle、Toolbox |
| `FALLBACK` | 交回基座；若仍失败则保持安全位姿 | 所有恢复失败 |

### 6.3 选择与安全

第一版用规则表：

```text
CONTACT_MISS        → HOLD_GRIPPER → RE_GRASP
CONTACT_STUCK       → RETREAT → RE_ALIGN → RE_GRASP
PROGRESS_STALL      → RE_EXEC_STEP 或 RE_ALIGN
SABOTAGE            → RE_EXEC_STEP（受影响步骤）
UNEXPECTED_CONTACT  → RETREAT
KINEMATIC_ANOMALY   → FALLBACK / HOLD
```

第二版用 HSC 数据学习 `Q(r | s, failure_type)`：

```text
r* = argmax_r Q(r | s, failure_type)
```

安全约束：

- 每个评分步骤最多 2 次恢复；每 episode 最多 3 次；
- 恢复冷却 0.5 s；避免连续触发；
- 全局时间预算；恢复耗时超过预算 20% 时降低触发；
- 任何恢复动作先过 Adapter 的限幅/碰撞检查；
- 恢复失败立即 `FALLBACK`，不叠加恢复；
- 记录 `(failure_type, trigger, action, outcome)` 日志，供离线复盘与阈值校准。

---

## 7. 伪代码

```python
class CPRPolicy:
    def __init__(self, base, pfp, sgp, recovery, adapter, cfg):
        self.base = base
        self.pfp = pfp
        self.sgp = sgp
        self.recovery = recovery
        self.adapter = adapter
        self.cfg = cfg
        self.history = []
        self.last_action = None
        self.retry = {}

    @property
    def metadata(self):
        return {
            "control_space": self.cfg.control_space,
            "obs_delta_indices": self.cfg.obs_delta_indices,
            "image_resize": self.cfg.image_resize,
            "action_chunk_size": self.cfg.chunk,
            "token": self.cfg.token,
        }

    def reset(self):
        self.base.reset()
        self.pfp.reset()
        self.sgp.reset()
        self.recovery.reset()
        self.history.clear()
        self.last_action = None
        self.retry.clear()

    def get_action(self, obs):
        self.history.append(obs)
        contact = self.pfp.update(obs, self.last_action)
        progress = self.sgp.update(obs, self.history)
        failure = self.gate(contact, progress)
        if failure and self.recovery.can_act(failure, self.retry):
            action = self.recovery.act(failure, obs, progress)
        else:
            action = self.base.get_action(obs)
        action = self.adapter(action, obs)
        self.last_action = action
        return action

    def gate(self, contact, progress):
        for f in self.cfg.failure_order:
            if f.detect(contact, progress, self.history):
                return f
        return None
```

---

## 8. 训练与数据管线

### Stage 0：数据整理

- 32 个 `G1_Dex1_*` 数据集，33,282 episodes，30 fps；
- 对齐视频/动作/状态时间戳；丢弃近静止帧（避免“复制上一帧”退化）；
- 用 URDF 计算 FK；校验 `recomputed_ee_valid`；
- 语言：使用数据集自带 5 个 paraphrase + 官方任务描述，随机采样；
- 划分：episode-level，每任务 8% 留出；不要按帧随机划分；
- 轻度困难任务上采样（不是“严重不平衡”补救，而是课程学习）。

### Stage 1：基座

- 首选 LingBot-VLA 2.0 LoRA（6.3B，32 任务，joint 相对动作，0.35 s/chunk）；
- 备选 GR00T N1.7（3B，30 Hz，相对臂，FK 约定清晰）或 π0.5 / MolmoAct2-G1；
- 训练目标：相对动作 + 6D rotation + FK 辅助 + `state_dropout=0.2`；
- chunk 32–50；执行头部 8–16 步；open-loop checkpoint selection（不要只看 eval loss）；
- LoRA 单卡 4090 可跑；全量微调用 8×A100/H100。

### Stage 2：PFP

- 伪标签 + 视觉交叉验证；
- 训练 TCN；按任务校准阈值；
- 离线指标：AUROC/F1、接触密集子集、误报率；
- 接入 `HOLD_GRIPPER` / `RE_GRASP`。

### Stage 3：SGP

- 建 32 任务谓词表；
- 用演示 + 任务 JSON 标步骤；
- 训练/校准检测器或小 VLM；
- 离线指标：步骤准确率、`SABOTAGE` 检测延迟、误报率；
- 先在 8 个任务（HangCup、FoldTowel、ZipUp、PlugCharger、Toolbox、StackBowls、StoreEarphones、RemovePinnedNote）上验证。

### Stage 4：HSC

- 扰动模板来自 30 个 `human_4_note`；
- 在仿真中对已完成状态注入“移动/拿走/打开/拉开/翻开”；
- 第一版用脚本化恢复 + 行为树；第二版用 BC/RL 学恢复选择器；
- 用 SGP 的 `I(t)` 做成功判据；
- 真实单任务通道验证 3–5 个代表任务。

### Stage 5：CPR 集成

- 先只启用 `SABOTAGE` + `CONTACT_MISS`；
- 阈值扫描：`τ_c`、`τ_drop`、`N_p`、恢复预算；
- 8 任务 pilot；再扩 32 任务；
- 消融：基座 / +KAR / +LAC / +PFP / +SGP / +HSC / +CPR / +BIC / +WSM。

---

## 9. 计算与延迟预算

| 模块 | 延迟 | 硬件 | 备注 |
|---|---|---|---|
| 基座 3B–6B | 0.2–0.4 s/chunk | 1 GPU | LingBot 6.3B 约 0.35 s / 50 步 chunk |
| PFP | <1 ms | CPU | 可与主循环同进程 |
| SGP（检测器） | 10–30 ms | 1 GPU | 5–10 Hz |
| SGP（小 VLM） | 100–300 ms | 1 GPU | 只在关键步骤/低置信时调用 |
| CPR Gate | <1 ms | CPU | 规则表/小 MLP |
| Adapter | <1 ms | CPU | 限幅/平滑/FK |

**chunk 选择**：

```text
T_a ≥ ceil(latency_p95 × control_hz) × 1.5
默认：T_a = 32–50；执行 8–16 步后重推理
```

30 Hz 下，50 步 chunk = 1.67 s；0.35 s 推理可以覆盖。若只用 chunk 8（0.27 s），则必须异步，否则会饥饿。LAC 的职责就是把这件事测准并固定到 `metadata`。

**训练成本**：

- 基座 LoRA：1×4090，10K steps（LingBot 公开配方）；
- PFP：<1 GPU·天；
- SGP：1–2 GPU·天（检测器）/ 更多（VLM）；
- HSC：仿真 1 GPU·周（可先跳过，用脚本恢复）；
- 总第一版：1–2 张 GPU 可完成。

---

## 10. 评测与消融

### 10.1 离线

| 模块 | 指标 | 通过线（建议） |
|---|---|---|
| PFP | 接触 AUROC / F1；接触密集子集 | AUROC ≥ 0.85；误报 ≤ 10% |
| SGP | 步骤准确率；`SABOTAGE` 检测延迟；误报 | 步骤 ≥ 0.8；延迟 ≤ 1 s；误报 ≤ 10% |
| KAR | 动作 MAE（关节/EE）；FK 一致性 | 不超过基座 +5% |
| CPR | 回放恢复成功率；恢复耗时 | ≥ 50%；≤ 预算 20% |
| HSC | 仿真扰动恢复率 | ≥ 40%（第一版） |

### 10.2 在线

1. **单任务测试通道**（不计分）：8 个任务，每任务 5–10 次；先验证触发/恢复不破坏正常执行。
2. **Generalist 榜**：32 任务 × 10 次；记录平均成功率、步骤分、每难度、`human_4` 子集、接触密集子集、延迟 p50/p95、恢复触发率。
3. **A/B**：基座 vs +KAR+LAC vs +PFP vs +SGP vs +CPR vs +HSC；固定随机种子/评测顺序。

### 10.3 证伪条件

- PFP AUROC < 0.7 → 退回仅夹爪 stall，或删除 PFP。
- SGP 误报 > 10% → 只保留 `SABOTAGE` 通道，不做进度重试。
- CPR 在 8 任务 pilot 上低于基座 → 简化为“仅完成后监控”，不做接触恢复。
- 恢复耗时 > 预算 20% → 减少触发类型/重试次数。
- KAR 动作 MAE 明显变差 → 回退绝对动作。

---

## 11. 风险与缓解

| # | 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|---|
| R1 | PFP 误报（控制器滞后被当成接触） | 无意义重试/时间浪费 | 按任务校准、稳态误差、视觉交叉、迟滞 | 仅夹爪 stall |
| R2 | PFP 漏报（软/薄物体） | 抓空不被发现 | 腕部视觉、任务阶段、宽度先验 | 基座动作 |
| R3 | SGP 遮挡/透明物体误检 | 错误重做 | 多视角、深度、时序、置信度门控 | 只保留高置信 `SABOTAGE` |
| R4 | 恢复震荡 | 反复抓/放，耗尽时间 | 最大重试、冷却、代价门控 | `FALLBACK` |
| R5 | `human_4` 破坏检测太晚 | 最终状态已失效 | 完成后 5–10 Hz 持续监控；`I(t)` 下降即触发 | 重新执行整步 |
| R6 | FK/URDF 不一致 | 动作空间错位 | `recomputed_ee_valid` 校验、小权重辅助、joint 优先 | 纯 joint 控制 |
| R7 | 延迟抖动/饥饿 | 动作不连续 | LAC 异步、chunk 下限、预测/混合 | 降级小模型/短 chunk |
| R8 | 恢复策略过拟合仿真扰动 | 真实 `human_4` 失效 | 状态回退建模、真实单任务校准、规则兜底 | 仅脚本恢复 |
| R9 | 任务 ID/语言过拟合 | `unseen_object_3` 泛化差 | 语言 paraphrase、任务 embedding dropout、共享主干 | 去掉任务条件 |
| R10 | 恢复日志缺失，无法复盘 | 无法迭代 | 记录触发/动作/结果/时间戳 | 最小日志 |

---

## 12. 落地节奏（6 周）

| 周 | 目标 | 交付 |
|---|---|---|
| W1 | 基座 + KAR + LAC | LingBot/GR00T 复现；joint/ee 适配；延迟 profile；单任务 sanity check |
| W2 | PFP | 伪标签；TCN；HangCup/ZipUp/PlugCharger 离线 AUROC；`HOLD_GRIPPER`/`RE_GRASP` |
| W3 | SGP | 8 任务谓词；演示标注；步骤/`SABOTAGE` 检测；离线评估 |
| W4 | CPR + HSC | 8 任务 pilot；规则恢复；扰动注入；触发/恢复日志 |
| W5 | 32 任务 | 全量消融；阈值扫描；失败案例分析 |
| W6 | 提交/复盘 | Generalist 提交；记录分数；下一轮计划 |

**下一轮决策点**：

- 若 CPR 在 8 任务 pilot 上 ≥ +3 pp：扩展 SGP 到全部 32 任务，深化 3D 场景图。
- 若 PFP 有效但 SGP 不稳：保留 PFP + 脚本化 `SABOTAGE` 监控，暂缓通用进度验证。
- 若两者都无效：回到 KAR/LAC 与基座数据课程，重新评估“更大基座”的必要性。

---

## 13. 来源

| 编号 | 来源 | 链接 | 检索日期 |
|---|---|---|---|
| S1 | UniBot 挑战赛任务页 | https://unibot.unitree.com/challenges.html | 2026-12-08 |
| S2 | UniBot 实时排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-08 |
| S3 | 提交模板 / 接口文档 | https://github.com/unitreerobotics/unibot_submission | 2026-12-08 |
| S4 | 数据集集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-08 |
| S5 | HangCup 数据集卡 / `meta/info.json` | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-08 |
| S6 | 任务 JSON：HangCup | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json | 2026-12-08 |
| S7 | 任务 JSON：FoldTowel | https://unibot.unitree.com/tasks_v2/fold_towel/info.json | 2026-12-08 |
| S8 | 任务 JSON：ZipUp | https://unibot.unitree.com/tasks_v2/zip_up/info.json | 2026-12-08 |
| S9 | 任务 JSON：PackPhone | https://unibot.unitree.com/tasks_v2/pack_iphone/info.json | 2026-12-08 |
| S10 | MolmoAct 2 官方博客 | https://allenai.org/blog/molmoact2 | 2026-12-08 |
| S11 | WALL-OSS-0.5 技术报告 | https://arxiv.org/abs/2605.30877 | 2026-12-08 |
| S12 | DreamZero 项目页 / 论文 | https://dreamzero0.github.io/ ; https://arxiv.org/abs/2602.15922 | 2026-12-08 |
| S13 | Spirit-v1.5 模型卡 | https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5 | 2026-12-08 |
| S14 | DM0 论文 | https://arxiv.org/abs/2602.14974 | 2026-12-08 |
| S15 | GigaBrain-0 项目页 | https://gigabrain0.github.io/ | 2026-12-08 |
| S16 | LingBot-VLA 2.0 UniBot LoRA | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora | 2026-12-08 |
| S17 | muscle-memory 提交（MODEL.md / contact.py / calibration.json） | https://github.com/palontologist/unibot-muscle-memory | 2026-12-08 |
| S18 | GR00T N1.7 G1 Dex1 卡片 | https://huggingface.co/RooibosT/gr00t-n1.7-g1-dex1-bct-relarm-aug-30hz-h40 | 2026-12-08 |
| S19 | CoPRE | https://arxiv.org/abs/2609.27381 | 2026-12-08 |
| S20 | SixthSense | https://arxiv.org/abs/2605.01427 | 2026-12-08 |
| S21 | FACTR 2 / NEXT / FIRST | https://arxiv.org/abs/2606.12406 | 2026-12-08 |
| S22 | NoContactNoWorries | https://arxiv.org/abs/2606.24450 | 2026-12-08 |
| S23 | 参赛手册（EN） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 2026-12-08 |

> 备注：S1–S23 均在 2026-12-08 检索；榜单/任务 JSON 经 `r.jina.ai` 读取（官网静态资源直连被 EdgeOne 拦截）。A1–A5 为推断项，落地前需用官方单任务通道复核。
<!-- ARTIFACT:END -->