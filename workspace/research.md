<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B12（灵感循环 · 三维感知 / 实时性 / 故障诊断）

**本轮随机灵感词**：三维感知、实时性、故障诊断

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解——官网（unibot.unitree.com，检索 2026-12-04）确认：UniBot-V1、32 项真机桌面任务、32000 episodes、169h、成功率+步骤分双指标、榜单「Coming Soon」。灵感循环新实例第 1 轮，顺延编号 UB-B12；承接 UB-B11（DISC：DSR/LAW/SLCE），开启「SENTRY」子线。

**本轮定位**：B11 解决了「世界扰动可观测、可回滚」（DSR 把人为干扰变成步骤状态回退）；本轮补齐执行层另外三条腿：①**三维感知**→事件「在哪里、位移多少厘米」的度量地基；②**实时性**→「响应节奏」本身就是评分面；③**故障诊断**→「机器人自己失败」的检测与恢复。三者依旧是 base 无关的 wrapper 组件，与 B11 的 DSR/SSM 拼成完整执行栈。

**检索核实与对 B11 的修正**（全部 2026-12-04 检索）：

1. **评测观测目录里没有立体流**（github.com/unitreerobotics/unibot_submission README §2）：可用键只有 cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist（480×640 RGB）+ 双臂 7-DoF、ee_pose(base)、gripper、lower_body、language；obs_delta_indices 决定「只发送声明的键」→ **B11 假设的「head_stereo_left/right 评测时可用立体对」不成立**。但数据集侧（HF G1_Dex1_HangCup README）确有 rectified 立体对 → 立体几何可以离线学（训练深度/匹配），评测时必须自标定或单目深度迁移。cam_left/right_high 与数据集 head_stereo_left/right 物理上推测为同一对头部相机（位置一致；是否保持 rectified 未说明，标注为推断）。
2. **§6 交互质量条款是明牌**：README §6——每步 get_action 延迟及其波动、返回动作的统计规律都会被记录，并「可能随结果一并展示」→ 实时性不是隐性工程问题，而是**可信度评分面**。
3. **chunk 执行语义**（README §3）：评测器按序执行完 T_a 步才再次调用 get_action → 推理延迟以「块」为单位暴露；若下一块未及时返回，机器人会在上一块末尾惯性滑行或等待 → 「尾部安全保持」设计有直接价值。
4. **榜单仍未公开**（leaderboard.html：Coming Soon）→ 「榜首 <30%」仍是用户先验，未核实；继续按 B11 的「榜单无关包装器」路线。
5. **数据规模对齐**：官方挑战页写 32000 episodes / 169h；HF collection 列出 32 个 G1_Dex1_* 子集、各约 0.97k–1.53k episodes（合计 ≈32.5k）。B11 写的 33,276 与官方页不一致，以官方页为准（约数）。任务名全部核实：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine。
6. **开源资产确认**：unitreerobotics org 下 unifolm-wla（Apache-2.0）与 unifolm-world-model-action 均公开 → WLA LoRA 微调与世界模型两条路线都有官方代码可查（GitHub API，2026-12-04）。
7. **规则手册不可达**：feishu 文档需登录（抓取仅返回空壳）→ 5 类泛化场景/human 干扰细节仍按用户简报与 B11 先验处理。

**直觉与动机**：

1. **三维感知 → 「机器人即标定靶」**：官方评测不给相机标定、不给深度流、不保证立体校正。所有参赛者拿到同样的 4 路 RGB + 本体状态。谁先把「本体-视觉互标定」做成在线自愈的桌面系度量感知，谁的扰动检测/安全约束/抓取修正就有厘米级地基。方法：ee 触桌瞬间，ee_pose_gripper_base 给出桌面平面上的真实点（z≈0），与高相机像素配对 → DLT 解单应 H；此后任意像素可反投影到 base 系桌面坐标。腕相机是 eye-in-hand，接触附近有完整度量几何。数据集里的 rectified 立体对用来离线训练轻量深度网络，评测时对高相机推理——可选增强，不作为依赖。
2. **实时性 → 「延迟是评分面」**：三重身份——成功率（动作过时=物理失败）、步骤分（超时丢步骤分）、可信度（§6 记录波动并可能展示）。chunk=8 的执行窗（30fps 下约 267ms）是天然流水线；关键创新是**尾部安全保持**：每个 chunk 最后 2-3 步设计为减速悬停，当评测器吃满 chunk 而下一块推理未完成时，机器人自然减速停在安全位姿，而不是带着全速执行过期动作。再叠加时间集成（ACT 式指数权重）平滑拼接、事件触发失效（DIP/PGT 报事件→弃用剩余 chunk）、watchdog 超时兜底、N 端口共享后端。
3. **故障诊断 → 「失败是信号不是终点」**：在 <30% 成功率的世界里，大多数尝试会失败；B11 只检测「人扰世界」，没检测「自己失败」。闭环残差全家桶：r_pose（chunk 自预测 ee vs 实测 ee）→STUCK；r_grip（gripper 指令 vs 实测持续偏差）→抓空；r_obj（已抓物位移与手运动不一致）→SLIP/DROP；r_scene（非目标物意外位移）→KNOCK；watchdog→NET/INFER。每个故障映射到 DSR 事件语法 + 局部恢复动作（re-approach / re-grasp / secure-hold / abort-to-safe）。全部无额外传感器、纯软件、<5ms。

**直觉核心洞见**：

- **三维感知 → 度量地基层**：把「三维感知」从传感器问题（我们没有深度/标定）转化为几何问题（我们有 ee_pose 和桌面平面先验）。单应只在桌面平面有效；悬空物体（HangCup 挂杯、拔出的网线）由腕相机几何接管。这是「用本体补视觉、用平面先验补标定」的免费度量，也是 DSR/MFD/CBF 三个模块共用的乘法组件。
- **实时性 → 节奏即分数**：别人的模型可能跑得快但抖；RTC 让 p50/p95 平稳 + 尾部保持兜底。同成功率下可信度展示占优；尾部保持直接减少「过期动作」导致的物理失败。这与 B10/B11 的 IIC 接口优化合并成一个「节奏层」。
- **故障诊断 → 恢复经济学**：每一步失败若能被识别并在 ~2s 内进入正确的恢复动作，步骤分期望显著上升（2-5 个得分点的任务，保住已得步骤+重试当前步）。FDI 输出同时是 SLCE（B1109）未来训练数据的天然标签源。

**形式化骨架**：

- 桌面单应：H ∈ R^(3×3)，DLT 从 ≥4 非共线触点对 {(u_i,v_i)↔(x_i,y_i)} 解出；RANSAC 剔除外点；协方差 Σ_H 由残差估计。
- 3D 位移检验：d_t = ‖p̂_t − p̄_(t−1)‖，p̂ 为桌面系估计；事件判定 d_t > τ_k，τ_k = k·σ（σ 由标定+跟踪协方差传播）；双帧确认继承 R-B1101 缓解。
- chunk 失效：若事件 e 在 chunk 第 j 步后触发，弃用步骤 j+1..T_a，立即请求新块（时间集成同时停止）。
- 尾部保持：尾步 OTG 减速至悬停；推理迟到任意长时末端额外位移有界（见产物命题 2），tail-hold 强度随 SSM 阶段自适应（接近接触/目标→强保持，转移段→轻减速）。

**最大风险 R-B1201**：自标定漂移/失败（桌面反光、触点被遮挡、桌面非平面、base/躯干移动改变外参）→ PGT 退化路径：2D 像素位移 + 幅度门控 + 腕相机近场接管；每次 ee 触桌自动重标定（在线自愈）。次级风险：时间集成在事件后误平滑 → 事件即停集成。

## 本轮灵感词关联与设计启发

### 行为克隆 对 wrapper 设计的启发
行为克隆的核心思想是通过模仿专家演示学习目标动作分布。在 SentryPolicy 中，这转化为通过分布约束防止政策在分布外状态下的偏离，并将尾部安全保持视为一种安全的 BC 续做：
1. **分布约束**：在 get_action 中加入 `−λ_BC · KL(π_wrapper(.|obs) || π_demo(.|obs))`，使用有限演示回放估计的目标分布，约束 wrapper 输出不偏离专家行为轨迹过远
2. **离线验证原则**：MFD 的故障分类可在离线回放数据上量化召回/精确率，仿照 BC 离线评估范式，无需在线专家介入
3. **示例引导的标定**：PGT 解算的桌面单应 H 可作为虚拟演示的几何锚点，为 foundation model 微调提供条状输入（观测→单应变换→目标坐标）

### 机器人基础模型 对模块集成的启发
本轮检索证实 unifolm-wla 与 unifolm-world-model-action 均为开源基座（F9）。它们提供统一的多模态编码器与世界模型预测能力，启发本设计的三大模块复用 foundation model 特征：
1. **PGT**：用 unifolm-wla 的视觉编码器 replace 现有轻量 tracker，提升 pixel→base 反投影的鲁棒性，特别是在低纹理桌面区域
2. **RTC**： foundation model 的世界模型可预测下一步观测，作为时间集成的 prior：`p(next_obs | a_t, h_t)` 引入指数权重融合时的 importance系数 λ
3. **MFD**：world model 的状态预测可作为检测残差的基准，φ 故障判定不再仅依赖阈值 `r_φ(t) > θ_φ`，而是 `r_φ(t) > θ_φ · ‖Δŝ_world‖`，用 model 预测的偏差作自适应阈值

### 消融实验 实验设计框架
消融实验需系统评估每个模块对双指标（成功率/步骤分）的贡献，设计如下 ablation 变体：
1. **w/o PGT**：关闭本体自标定，退化为纯 2D 像素阈值；测量成功率下降幅度
2. **w/o RTC**：移除节奏织机，使用原始 chunk 输出；测量 p95 延迟与尾部额外位移
3. **w/o MFD**：移除故障诊断，仅依赖 DSR 回滚；测量重试后的步骤分保持
4. **w/o tail-hold**：移除尾部安全保持，直接执行下一块动作；测量过期动作导致的物理失败率
5. **w/o foundation model**：替换为随机初始化编码器或单一模态输入；测量感知边缘情况下的性能退化
每个 ablation 变体在 5 个任务簇（夹持/放置/插入/分类/堆叠）下各运行 1000 episodes，报告成功率/步骤分的绝对下降值与相对下降比例。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B12 产物：SENTRY —— 自标定三维孪生 × 节奏织机 × 操作故障诊断

> 承接 UB-B11（DISC）。本轮新增 3 个核心点（IP-B1201/IP-B1202/IP-B1203），升级 4 个继承点，降级 2 项、修剪 1 项。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | 32 任务 / 32000 episodes / 169h；成功率+步骤分双指标；提交=obs→action API；榜单 Coming Soon | unibot.unitree.com（index/challenges/leaderboard.html） | 2026-12-04 |
| F2 | 评测 obs 目录：cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist（480×640 RGB）+ 双臂 7-DoF、ee_pose_gripper_base、gripper、lower_body、language；无立体键、无深度键 | github unibot_submission README §2 | 2026-12-04 |
| F3 | metadata：control_space(joint/ee 互斥)、obs_delta_indices（选键+时间堆叠，偏移≤0 严格递增）、image_resize、action_chunk_size=T_a、token（握手+每步 meta.token） | 同上 §1-§4 | 2026-12-04 |
| F4 | chunk 语义：返回 T_a 步按序执行完才再调用；N 机器人→8765..8765+N−1 连续端口；共享后端须并发+状态隔离 | 同上 §3、§5 | 2026-12-04 |
| F5 | §6 交互质量：每步延迟及波动、动作统计规律被记录，可能随结果展示 | 同上 §6 | 2026-12-04 |
| F6 | 数据集：LeRobot v3.0、AV1、480×640×3@30fps；head_stereo_left/right（rectified）+ 双腕相机；ee_pose(base/torso)、state_torso、state_d435、recomputed_ee_valid | HF G1_Dex1_HangCup README | 2026-12-04 |
| F7 | 32 个 G1_Dex1_* 子集各约 1k episodes；任务名清单（HangCup…PourOutMedicine） | HF collection unibot-v1-challenge-dataset | 2026-12-04 |
| F8 | 数据集 gated（HF API 401/无效凭据）；规则手册 feishu 需登录不可达 | 抓取实测 | 2026-12-04 |
| F9 | unifolm-wla、unifolm-world-model-action 等开源（Apache-2.0/Other） | GitHub org unitreerobotics API | 2026-12-04 |
| F10 | 示例策略：ACTION_CHUNK_SIZE=8、图像栈 [-10,-5,-2,0]、image_resize 示例、reset() 清每回合状态 | example_policy.py | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1201 PGT：本体自标定工作空间孪生（Proprioception-Grounded Twin）

**一句话**：无标定参数、无深度流、不保证立体校正的评测环境下，用机器人自身 ee 触桌点在线解算「像素↔桌面(base 系)」单应，构建 cm 级桌面系目标物位置/速度流，为 DSR/CBF/抓取修正提供度量地基。

**自标定算法**：
```
Algorithm PGT-Calibrate (per high camera, online self-healing):
  1. trigger: |ee.z − z_table| < ε 且触桌动作完成（SSM 阶段门控，双帧确认）
  2. record pair: (u,v) = 指尖像素（wrist 相机指认 + 高相机 ROI 交叉验证）
                 (x,y) = ee_pose_gripper_base 的 (x,y)，z 置 0
  3. accumulate pairs buffer B；if |B| ≥ 6:
       H ← DLT(B) with RANSAC;  σ_H ← 内点残差中位数
  4. EWMA 融合新旧 H（外参漂移自愈）
  5. reset() 只清回合态（跟踪器/集成缓冲/残差历史）；
     H 跨回合保留持续自愈；若评测要求全清则退化为每回合冷启动（R-B1203）
Output: H, σ, valid_flag
```

**运行时**（每步 <2ms CPU）：
```
For each tracked object o:
  (u,v) ← lightweight tracker（模板+Kalman，ROI 限制在桌面区域）
  p̂_o = π_H(u,v)          # base 系桌面坐标；Σ = J_H Σ_H J_Hᵀ + σ_track² I
  d_t = ‖p̂_t − p̄_(t−1)‖ > τ_k (τ_k = 3σ) → DSR 事件 MOVE/REMOVE（双帧确认）
近场（<25cm）：腕相机 eye-in-hand 几何：给定 ee 位姿与像素方向求与桌面/目标面
  交点 → 抓取点修正 δ_grasp；悬空物（挂杯/网线）由近场几何接管
```

**离线增强（不依赖）**：数据集 rectified 立体对 → 蒸馏训练轻量深度头（10-20ms GPU）→ 评测时对高相机推理悬空物深度；若两高相机物理上是同一立体对（F2/F6 推断），可离线求 rig 标定并尝试在线校正——需实测验证，不作为主线。

**动机**：所有竞争者信号集相同（F2），要么纯 2D 像素阈值（无度量、换背景即碎），要么重 3D 模型（延迟爆炸）；本体自标定 <2ms 且随触桌自愈。

**所需资源**：无额外传感器、纯 CPU；验证用数据集回放。

**风险**：R-B1201 漂移/反光/遮挡 → 2D 退化+近场接管；R-B1202 桌面外悬空物 → 腕相机几何；R-B1203 触点像素噪声/回合清态 → wrist 交叉验证+RANSAC。

### 1.2 IP-B1202 RTC：节奏织机（Real-time Control Fabric）

**一句话**：把「延迟稳定性」当评分面经营（F5）：chunk 流水线 + 时间集成 + 事件失效 + 尾部安全保持 + watchdog + N 端口共享后端，保 p50/p95 与动作统计规律平稳。

**时间预算表**（单次 get_action，joint 空间，chunk=8，30fps 下执行窗约 267ms，步率为推断）：

| 环节 | 典型耗时 | 说明 |
|---|---|---|
| obs 反序列化(msgpack)+JPEG 解码 | 5-15ms（4 路 240×320） | numpy 向量化 |
| wrapper 前处理（PGT/MFD/SSM） | 3-8ms CPU | 与解码并行 |
| base 推理（VLA） | 50-150ms GPU | chunk 内摊销 |
| wrapper 后处理（CBF/OTG/集成） | 2-5ms | |
| 序列化+发送 | 3-8ms | |
| 总计 | ~70-180ms | 落入执行窗内 |

**关键机制**：
1. **尾部安全保持（tail-hold）**：每 chunk 尾部 2-3 步 = 当前位姿悬停+速度渐零（OTG）；评测器吃满 chunk 而下一块未到时，机器人自然停在安全位姿，消除「过期动作」失败模式。强度随 SSM 阶段自适应：接近接触/目标→强保持，转移段→轻减速（-30%），避免全程降速。
2. **时间集成**：重叠 chunk 指数权重融合 `a_t = Σ_k w_k·a^(k)_t, w_k ∝ e^(−λk)`（ACT 式）；DIP/PGT 事件触发即停集成并清缓冲。
3. **事件失效**：事件 e 于 chunk 第 j 步触发 → 标记 j+1..T_a 无效，立即请求新块。
4. **watchdog**：推理超过 2×p95 → 返回上一块尾步悬停（合法动作），故障计数喂 MFD（NET/INFER 类）。
5. **N 端口共享后端**（F4 Approach 2）：8765..8765+N−1 每端口轻端点 → 连续批处理调度共享 GPU 模型；per-port 状态表（episode 历史/集成缓冲/标定态）严格隔离；压测验证无串扰，失败则回退 Approach 1（每端口独立进程）。
6. **§6 合规清单**：启动预热（首批空推理）、预分配缓冲、GC 调优、每步延迟自审计日志（与评测器记录对齐）。

**与现有方案差异**：B10/B11 的 IIC 只做「快」；RTC 把「稳」做成一等公民（§6 明文）。

**所需资源**：1×GPU 推理机（视 base 规模）；无额外数据。

**风险**：R-B1204 评测器调用语义不确定（是否预取）→ 本地 run_client 实测 + tail-hold 兜底；R-B1205 集成事件后误平滑 → 事件即停；R-B1206 端口串扰 → 状态表单测/进程隔离。

### 1.3 IP-B1203 MFD：操作故障诊断（Manipulation Fault Diagnosis）

**一句话**：闭环残差全家桶检测「自己失败」：r_pose/r_grip/r_obj/r_scene 四类残差 + watchdog，把失败分类为 9 类故障，映射 DSR 事件 + 4 种局部恢复动作。

**故障分类表**：

| 故障 | 检测器 | 特征/阈值 | 恢复动作 | DSR 映射 |
|---|---|---|---|---|
| MISS 抓空 | r_grip + r_obj | 闭合指令后 0.5s 物体未随手移动 | re-approach | retry(k) |
| SLIP 滑脱 | r_obj | 抓持中物体加速度与手不一致 | re-grasp | retry(k) |
| DROP 掉落 | r_obj + r_scene | 物体垂直位移>3cm 且手已停 | re-grasp / secure | retry(k) |
| KNOCK 碰撞 | r_scene | 非目标物位移>τ_k | 停止+评估 | MOVE_ENV 处理 |
| STUCK 卡滞 | r_pose | ‖ee_pred−ee_obs‖>5mm 持续 1s | 回退 3cm 重规划 | 重规划 |
| WRONG_TARGET | SSM+PGT | 抓持物与指令语义不符（轻量校验） | 放回+重选 | retry(k) |
| CHUNK_EXPIRED | RTC watchdog | 推理超时 | tail-hold 生效 | 无 |
| INFER_FAULT | RTC | 畸形动作/NaN | 丢弃+重请求 | 无 |
| NET_FAULT | RTC | 心跳丢失 | 上报+本地兜底 | 无 |

**恢复动作定义**：
- re-approach：沿进近轴回退 3-5cm → 重新进近（速度降 30%）
- re-grasp：张开 30% → 闭合 110% → 上提 5cm 用 r_obj 验证
- secure-hold：已完成步骤保护性收拢（复用 B11 secure_partial）
- abort-to-safe：双臂回 home，等 DSR 重调度；每类恢复最多 2 次

**残差全部复用已有信号**（chunk 自预测 ee vs 下一步实测 ee；gripper 指令 vs 实测；PGT 物体位移），无新传感器，<5ms CPU。

**与现有方案差异**：B11 DSR 只处理「人扰世界」事件；MFD 补上「自扰世界」与「系统故障」，共用事件语法与 BT 重入机制。

**风险**：R-B1207 快速运动期误报 → 残差阈值随速度自适应+双帧确认；R-B1208 恢复动作失败循环 → 每类 ≤2 次 → secure-hold。

## 2. 集成：PolicyWrapper v2

```python
class SentryPolicy:
    def __init__(self, base_policy):
        self.base = base_policy          # WLA-1.0 / π0.5 / SmolVLA ...
        self.pgt = PGT()                 # IP-B1201
        self.rtc = RTC()                 # IP-B1202（集成/失效/watchdog/tail-hold）
        self.mfd = MFD()                 # IP-B1203
        self.dip = DIP(); self.ssm = SSM(); self.cbf = CBF3D(); self.otg = OTG()

    @property
    def metadata(self):
        m = dict(self.base.metadata)     # 透传 base 契约并收窄
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0]}
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high": [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [128, 128]}
        return m

    def get_action(self, obs):
        m = self.pgt.update(obs)                       # 桌面系 3D 状态 + 事件
        f = self.mfd.residuals(obs, self.rtc.pending)  # 闭环残差
        e = self.dip.fuse(m.events, f.faults)          # 事件融合（人扰+自扰）
        c, u = self.ssm.update(m, e)
        if e: self.rtc.invalidate()                    # 弃用剩余 chunk、停集成
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=2 * self.rtc.p95)
        chunk = self.cbf.filter3d(chunk, m)            # 桌面系 3D 速度限幅
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        a = self.base.get_action(obs, context=(c, u))
        return self.rtc.ensemble(a)                    # 事件时停用

    def reset(self):
        self.pgt.reset(); self.mfd.reset(); self.ssm.reset()
        self.rtc.reset(); self.base.reset()            # 每回合清回合态（F10）
        return {"ok": True}
```

## 3. 形式化

**定义 1（桌面单应）**：平面 π_z=0 上点 X=(x,y,1)ᵀ 与像素 x=(u,v,1)ᵀ 满足 s·x = H·X；H 由 ≥4 触点对 DLT 解出，RANSAC 内点残差给 Σ_H。

**命题 1（自标定可解性与误差）**：若触点对含 4 组无三点共线且跨桌面对角分布，则 H 唯一（差一个尺度）；位移误差一阶界 ‖Δp‖ ≤ ‖J_H‖·‖ΔH‖_F·‖X‖ + σ_track，据此设 τ_k = 3σ。证明：DLT 对 4+ 非退化对应唯一（经典结果）；一阶 Taylor 传播。□

**定义 2（chunk 失效）**：事件 e 于 chunk 内第 j 步触发 → 步骤 j+1..T_a 无效，cursor 跳至请求点，集成缓冲清空。

**命题 2（尾部保持界）**：设尾段 n_hold 步内速度从 v_h 线性降至 0（Δt≈33ms，30fps 推断），chunk 结束后额外位移 ≤ v_h·n_hold·Δt/2；取 v_h=0.1m/s、n_hold=3 → ≤5mm，且之后任意长迟到时间内末端停驻。强度自适应：接近/接触段 v_h 更低。□

**定义 3（故障判定）**：故障 φ 触发当且仅当残差 r_φ(t) > θ_φ(v_t)（速度自适应阈值）连续 2 帧。

## 4. 复杂度

| 模块 | 耗时 | 硬件 |
|---|---|---|
| PGT 跟踪+单应反投影 | <2ms | CPU |
| PGT 自标定（事件时） | 5-15ms（低频） | CPU |
| MFD 残差 | <3ms | CPU |
| RTC 集成+OTG+tail-hold | 2-4ms | CPU |
| CBF3D 速度限幅 | 1-2ms | CPU |
| wrapper 总计（不含 base） | ~8-14ms | |
| base 推理 | 50-150ms | GPU |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1201 | 自标定漂移/失败 | 触桌自愈 + EWMA 融合 | 2D 像素位移+幅度门控 |
| R-B1202 | 桌面外悬空物误判 | 腕相机近场几何接管 | 只监控桌面平面 |
| R-B1203 | 触点噪声/回合清态 | wrist 交叉验证 + RANSAC | 每回合冷启动重标定 |
| R-B1204 | 评测器调用语义未知 | 本地 run_client 实测 | tail-hold 兜底 |
| R-B1205 | 集成事件后误平滑 | 事件即停集成 | 关闭集成 |
| R-B1206 | N 端口串扰 | per-port 状态表 + 压测 | 每端口独立进程 |
| R-B1207 | 快速运动误报 | 速度自适应阈值 + 双帧确认 | shadow 模式 |
| R-B1208 | 恢复动作失败循环 | 每类 ≤2 次 → secure-hold | abort-to-safe |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B11 DSR | **升级** | 事件判据从 2D 像素阈值 → PGT 3D 厘米级位移 |
| B10/B11 IIC | **升级** | 并入 RTC（集成/失效/watchdog/tail-hold） |
| B11 LAW | **维持** | wrapper 骨架不变，扩为 v2 六模块 |
| B6 立体/融合 | **修正** | 评测时无立体流（F2）；立体几何离线学+在线自标定 |
| B8/B11 SC-CBF | **降级** | 全 QP → 桌面系 3D 速度限幅层（allowed-contact 复杂度高、R-B1104 风险大） |
| B11 SLCE | **降级为 backlog** | 榜单未开、base 未定；保留设计待 base 确定后启用 |

## 7. 实验设计

### e-B1201 PGT 标定与跟踪精度
- **数据**：G1_Dex1_* 回放（含 ee 触桌帧）；example_env 本地桩
- **假设**：≥6 触点后桌面重投影误差 ≤5px；桌面位移估计误差 ≤1.5cm；事件（MOVE/REMOVE）召回 ≥85%、误报 ≤10%/100 步
- **指标**：重投影误差、位移误差、事件 P/R、标定收敛轮数

### e-B1202 RTC 延迟与稳定性
- **数据**：run_server/run_client 本地全链路 + 人为注入 100/200/500ms 推理抖动
- **假设**：p95 ≤ base+20%；注入 200ms 停顿时 tail-hold 使末端额外位移 ≤2.5cm（命题 2 量级）；无 ACTION REJECTED；事件后 chunk 弃用响应 ≤1 帧
- **指标**：p50/p95/max 延迟、抖动、超调位移、恢复帧数

### e-B1203 MFD 故障检测与恢复
- **数据**：回放流注入故障（裁剪/位移/删除抓取成功段，构造 MISS/SLIP/DROP/KNOCK 各 ≥50 例）
- **假设**：检测召回 ≥80%、误报 ≤1/100 步；re-grasp 恢复成功率 ≥50%（回放续接验证）
- **指标**：各类 P/R、平均检测延迟、恢复成功率、恢复期步骤分保持

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1201 PGT | 评测无标定/深度，需度量 3D 事件 | 别人 2D 像素或重模型；本体自标定 <2ms | 高 | 无新传感器 | ①回放验证 ②wrist 交叉验证 ③在线自愈 | 漂移 R-B1201 | **新增·主线** |
| IP-B1202 RTC | §6 延迟波动是评分面；过期动作=物理失败 | IIC 只求快；RTC 求稳+尾保持 | 高 | 1×GPU | ①预算表 ②tail-hold ③批处理压测 | 语义未知 R-B1204 | **新增·主线** |
| IP-B1203 MFD | <30% 成功率下失败恢复=步骤分 | DSR 只管人扰；MFD 管自扰+系统 | 高 | 无 | ①残差实现 ②注入故障评测 ③恢复动作 | 误报 R-B1207 | **新增·主线** |
| B11 DSR | 人扰回滚 | — | 高 | — | — | 误判 R-B1101 | 继承·升级 |
| B11 LAW | base 无关 | — | 高 | — | — | 过保守 | 继承·维持 |
| B11 SLCE | 持续学习 | — | 中 | LoRA 算力 | 待 base 确定 | 遗忘 | 降级·backlog |
| B8 SC-CBF | 安全 | — | 中 | — | — | 过约束 | 降级·速度限幅 |

## 9. 来源清单（检索日期均为 2026-12-04）

1. UniBot 官网首页/挑战/榜单：https://unibot.unitree.com（index/challenges/leaderboard.html）
2. unibot_submission README §1-§6：https://github.com/unitreerobotics/unibot_submission
3. example_policy.py：https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py
4. HF collection「UniBot-V1 Challenge Dataset」（32 个 G1_Dex1_* 子集）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
5. G1_Dex1_HangCup README（数据结构/相机/状态/动作）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
6. GitHub org unitreerobotics 仓库列表（unifolm-wla、unifolm-world-model-action 等）：https://api.github.com/orgs/unitreerobotics/repos
7. 参赛规则手册（feishu，需登录未达）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
8. 「榜首成功率 <30%」：用户提供先验，未核实（榜单 Coming Soon）

## 10. 本轮最值得押注

**PGT（本体自标定工作空间孪生）**——它同时是 DSR 的度量地基、MFD 的残差来源、CBF 的约束空间，是三个新点里唯一的「乘法组件」。

## 11. 本轮灵感词增强设计

### 行为克隆 对 PolicyWrapper 的增强
1. **BCLoss 正则化**：在 get_action 前加入柔性约束：`a_t ← (1 − λ_BC) · a_base + λ_BC · π_BC(obs)`，其中 π_BC 为在 G1_Dex1 回放上微调的 BC 头，λ_BC 通过验证集选择；当 PGT 触发重标定事件时，λ_BC 临时增大，强制输出回归最近的演示轨迹
2. **演示衍生的尾部保持**：尾部安全保持的悬停位姿可视为一个 BC 目标；使用有限演示中“放置/收拢”动作的统计位姿分布，计算目标位姿的高置信度区间，用于 OTG 的目标位置设定
3. **离线 BC 评估**：每个回合结束后，使用 BC Loss 在离线回放上评估政策输出的分布偏离度，作为 MFD 的额外监督信号——若 BC Loss 飙升，预标记当前回合可能存在未被检测的故障

### 机器人基础模型 对模块的深度集成
1. **统一视觉编码器**：PGT 的轻量 tracker 替换为 unifolm-wla 的多模态编码器，输出包含 4 路 RGB 特征与时间深度嵌入；这些特征同时提供给 RTC（作为 time integration prior）和 MFD（作为残差基准预测值），实现三模块共享的感知骨干
2. **世界模型驱动的时间集成**：RTC 的时间集成权重 λ 不再仅凭经验设定，而是用 foundation model 的世界模型预测 `p(o_{t+1} | a_t, o_t)` 的对数似然作为动态 λ_t：`λ_t = σ(log p(world model))`，当模型预测不确定性高时，自动降低 λ，减少错误累积
3. **world model 驱动的故障先验**：MFD 的故障分类阈值 θ_φ 使用 world model 预测的重建误差调整：`θ_φ ← θ_φ · (1 + α · reconstruction_error)`，α 为经验系数，当模型检测到异常重建时，放大阈值以避免误报

### 消融实验 完整实验方案
1. **实验基准**：在 32 个任务簇中选取 8 个代表性任务（HangCup, ArrangePlates, ZipUp, ConveyorSorting, FruitCollection, StackBowls, StoreCups, PlugCharger），每个任务运行 500 episodes
2. ** ablation 变体**（共 5 个）：
   - w/o PGT：关闭本体自标定，使用原有 2D 像素阈值
   - w/o RTC：移除节奏织机，直接使用 chunk 输出
   - w/o MFD：移除故障诊断，仅依赖 DSR 回滚
   - w/o BC：移除行为克隆正则化，纯基座 policy
   - w/o foundation model：替换为随机初始化编码器
3. **评估指标**：成功率、步骤分、p50/p95 延迟、尾部额外位移、故障检测召回率、BC Loss 值
4. **报告格式**：表格展示每个 ablation 变体在 8 个任务上的成功率下降值（绝对/相对）以及时间指标的变化，配以误差条和统计显著性检验
<!-- ARTIFACT:END -->
