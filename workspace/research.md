# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：跌倒恢复 / 运动控制 / 需求洞察）· UniBot 迭代轮（接续状态文件 v2）

> 检索日期：2026-12-22。状态文件已有 v2（灵感词：动作分块 / 动态避障 / 并发推理；G1–G7 GHOST 栈）。本轮不推倒重来：先补硬事实，再把三个新词拧成 v3 的新主轴 H1/H2/H3，并按证据修剪 G1–G7。分工：**H1 = 任务级“跌倒恢复”（进度回滚/重试/重编排）**，**H2 = 物理运动控制（chunk 边界/接触/夹爪）**，**H3 = 字面防跌倒（条件性低优先）**；需求洞察决定为谁做、以及砍掉哪些不划算的事。

## 1. 本轮核实（增量事实，除标注外均于 2026-12-22 检索；来源见产物区 §0）

- **官方任务结构已可公开核对**：首页/挑战赛页仍为 32 任务、32000 演示、169 小时、G1 平台、5 类泛化、按平均成功率与步骤分排序。本轮抓取官方 `https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07` 的 32 个任务 JSON：**12 Easy / 12 Medium / 8 Hard**；32 任务共 **94 个官方 scoring steps**（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个），每步有明确分值与文字谓词；30/32 任务有人为干扰笔记（human_1/human_4），23/32 有未见物体笔记。修正了 v2 中“具体评分条目公网不可见”的判断。
- **人为干扰的核心模式是“撤销已完成进度”**：至少 8 个任务的 10 条 human 笔记明确写了做完后再破坏——T16 叠完毛巾翻开（×2）、T17 笔盒合上后打开、T14 拧开后再拧回、T10 插上后拔起、T24 食物快到了放回传送带起点（×2）、T27 叠好第二个再拿下、T19 拉上后拉开、T12 中途拿走锁；另有 T08 抓书后挪架子、T11 抓电池后动绿盒、T25 放第一杯后挪底座、T29 移开外壳盖等“进度后移动容器/支撑”。T11“抓取电池之前动底座”和 T25“挪一下底座”语义未明（可能指机器人底座或道具底座），不能据此断言机器人会被推倒。
- **真实头部团队复盘（TabTabTab，2026-12-18）**：13 周、自建 8 卡训练，23 Oct 在杭州 8 台 G1 并行评测，**平均进度 52.1、成功率 31.6%**；32 任务每任务 10 次 ×180s、33,000 演示（官方页 32,000）、每任务 2–11 小时、8 机器人 ×4 小时；19/32 任务至少成功一次，13 个只有部分进度。方法：**FLUX 3 Action WAM** + 子任务提示 + **Qwen3.5-9B LoRA orchestrator**；orchestrator 选对下一步 **93.7%**，判断步骤完成从早期 **17%** 提升到 **90%**（早期会让机器人保持完成姿态超过 1 分钟）；FLUX 规划 **32 步≈1 秒**，服务端只下发 **16 步**、机器人每 **0.5 秒**再请求一次。**仅用真机数据**：sim replay 混训练把仿真成功率抬到约 80%，真机不迁移，最终放弃 sim/RL 路线。100 集评测才能分辨约 12pt 差异（17% 单场景翻转；6pt 需 400 集）；实时监控发现右夹爪不跟随命令，报官方修复后重跑；最终提交 81k/128k 步 checkpoint（21 天/8 卡）。
- **排行榜真伪核验（重要）**：截至 2026-12-22 页面与 runs 仍显示 Coming Soon；公网 `leaderboard_data.json` 能抓到 8 个模型（MolmoAct2/DexHacker 29.7/39.0、WALL-OSS-0.5/Generalist Robotics 28.5/38.9、DreamZero/World Model Lab 27.9/37.9 等），但逐任务 `step_score` ≈ `success_rate × 每模型常数`（精确到 0.01），且页面注释/`generated_from: gen_leaderboard.py` 指向占位生成器。**不能当真实榜单**；prompt 的“<30%”与占位值 29.7% 一致只是巧合，真实公开锚点应使用 TabTabTab 的 31.6%/52.1；8 个名字只保留作“头部模型家族路线”参考。
- **协议/动作空间复核**：官方 catalog 有 4 路 480×640 相机（左右高位 + 左右腕）、双臂关节/Ee 6 维、gripper 1 维、`lower_body` 15 维、`action.pivot` 7 维；`control_space` 在 `joint`（臂 7+7）与 `ee`（6+6）间互斥；`action_chunk_size=T_a` 固定、`obs_delta_indices` 可堆叠；可信度看时延/波动/动作统计规律；公开 obs **没有 IMU/基座姿态，也没有力/力矩**。
- **宇树底层运动控制线索**：`unitreerobotics/unitree_IL_lerobot` 的 `robot_arm_ik.py`（G1_29/G1_23 ArmIK，CasADi IK + smooth cost，`WeightedMovingFilter([0.4,0.3,0.2,0.1], length=14/10)`）与 `xr_teleoperate` 的 `weighted_moving_filter.py`；TabTabTab 明确把两者作为机器人平滑控制器的参考线索。低通滤波会引入相位滞后/接触滑移，恰是 H2 的抓手。
- **恢复/运动/基座文献增量**（详见产物区 F24–F27）：RePO-VLA（NeurIPS 2026，恢复驱动策略优化，对抗成功 20→75%）；Backtrack（冻结 VLA + 0.48–0.88% 参数失败头，LIBERO-Long 失败率降 19–48%、成功最高 +7.4pp）；Harness VLA（冻结 VLA + 记忆/原语，LIBERO-Pro +38.6pp）；ROVE（人类干预 RL，真实人形重试/纠正/拧螺丝）；SEAM（chunk 边界 jerk −28%、不连续 −27%，免训练）；Boundary Fragility（接触/决策边界脆弱；延迟滑移与回撤探测，异步完成 41.4→90.6%，jam 恢复 35.0→88.3%）；Intent-guided Adaptive Stiffening（无传感、用指令-实现运动偏差识别阻力，四模式增刚，52→90%，峰值偏轴力 −61%）；VIGOR/ROOF/RecoverFormer 证明 G1 字面跌倒恢复可行，但依赖深度/全身控制，而 UniBot 公开接口只有 4 路相机 + `lower_body` 15 维 + `pivot` 7 维控制。

## 2. 三个灵感词的语义展开与碰撞

- **跌倒恢复**：字面义（G1 失衡/被推倒后起身）在 UniBot 中证据不足：32 任务全是桌面操作；公开 obs 无 IMU/基座姿态；动作仅暴露双臂 + gripper + `pivot[7]`，双腿/全身恢复控制是否可用未知；规则文档本轮仍抓取失败；“动底座”语义未定。**但比喻义极强且已被数据证实**：人为干扰主动撤销已完成步骤（8 任务 10 条明确 undo 笔记）；31.6% 成功 vs 52.1% 进度意味着失败回合平均仍拿到约 **30/100** 进度（(52.1−31.6×100)/(1−0.316)≈30.0），19/32 任务至少成功一次而 13 个只有部分进度。→ 主押注应是 **任务级跌倒恢复**：检测进度倒退/停滞 → 回滚到最后一个有效步骤 → 重试/重抓/重放，而不是先做全身起身。字面跌倒列为 H3 条件性低优先，同时把“防碰倒/防掉落/防撞飞”并入 H2 安全壳。
- **运动控制**：固定 `T_a` + chunk 内盲执行是协议硬约束；头部团队用 16 步/0.5s 的缓存 chunk 也能拿 31.6%，说明大 chunk 可行，但边界不连续与接触相位仍是硬伤：SEAM/Boundary Fragility 给出边界 jerk、延迟滑移、卡滞恢复的量化证据；宇树自己的 IK/加权移动滤波会引入低通滞后；UniBot 又拿不到力/力矩，只能用 **指令 EE/关节轨迹 vs 实际 EE/关节/夹爪** 的偏差做“无力传感代理”。→ H2 做“固定 T_a 下的运动/接触编译器”：chunk seam 平滑与速度/加加速度限幅、低通滞后预估与超前补偿、接触阻力检测、微螺旋/回撤再插/夹爪闭合探测、夹爪卡死/不跟随监测；不改变协议 shape，只改 chunk 内容。
- **需求洞察**：三类利益方需求不同——赛事方要可信/平滑时延/规则动作/人机安全；参赛团队要低方差、可观测、快速迭代（100 集才能分辨 12pt、17% 翻转；21 天/8 卡训练一次）；终端用户要最后一公里可靠与受扰可恢复。由此得到三个反直觉决策：① 不训练基座大模型，做**模型无关的执行/恢复外壳**（MolmoAct2/WALL-OSS/FLUX/π0.5 皆可插）；② **只用真机数据**做策略训练，仿真只做接触/运动/恢复技能 gym（TabTabTab 已证 sim 增益不迁移）；③ 把“进度分”作为一等目标（94 官方步骤显式建账），而非只追成功率。
- **与协议碰撞后的合法性边界**：H1 只改内部子任务提示/编排/是否重试，不增 action key、不改 T_a；H2 只重写 chunk 内动作数值，保持 `(T_a,*)` shape/dtype 与动作平滑性；H3 不依赖公开接口没有的力/IMU；所有监控异步执行，避免破坏时延/动作统计可信度；EE/joint 控制空间二选一在 metadata 锁定，需先做 A/B 后定。

## 3. v2→v3 的深化与修剪

- **押注主轴迁移**：v2 的 GHOST 用推测执行买反应性，真实前提成立（TabTabTab 确实用 32 步规划/16 步下发/0.5s 重询），但其 31.6% 成功率说明光靠低时延不能把进度分转成成功率；v2 对训练侧（孪生、资产库、里程碑 RLFT）的投入也被 TabTabTab 的负结果（sim 不迁移；真机 21 天/8 卡）修正。v3 把主轴从“隐藏推理时延”移到 **进度转化 + 恢复**，GHOST 降为执行底座。
- **保留/升格**：G1 GHOST（保留，补 16 步缓存证据；p50 时延/动作步速率作为次级收益）；G6 子任务感知训练（升格：用官方 94 步建共享子任务提示词表 + 恢复数据/RePO 思路，真机数据）；G7 评测舰队（升格：100 集基准 + 实时监控 + 夹爪异常标记 + checkpoint 选择）；G3 视觉前瞻（保留为 H1 的进度/回归验证底座；DreamZero/FLUX 证明 WAM 路线，但不再把 k 候选重排当主线）。
- **修剪/降级**：G2 动态避障不再独立，合并进 H1/H2 的人手 yield + 简化工作空间/速度安全过滤（避免 CBF-QP 时延与动作改形）；G4 孪生从“视觉策略训练/对抗课程（+4–8pt）”降级为“接触/恢复技能 sim gym”，不再声称把 sim 策略迁移到真机；G5 类别级资产库冻结/后置（真机数据已足够，投入产出比低）；H3 字面防跌倒只在规则确认后做 1 周 spike。
- **新增主轴**：**H1 LIFELINE**（进度账本 + 子任务 orchestrator + 回归/停滞/硬件异常检测 + 回滚/重试/恢复原语 + 180s 预算调度；本轮押注）；**H2 MOTION/CONTACT 编译器**（chunk seam 平滑、指令-实现偏差力代理、自适应增刚/微搜索、夹爪监测、安全壳；H1 的物理使能层）；**H3 FALL-GUARD**（字面基座/跌倒安全，条件性）。

## 4. 新增待验证问题（进入下轮遗留）

- 规则/真机语义：人为干扰能否/是否会推动机器人底座？T11/T25 的“底座”指什么？跌倒是否计失败、能否重来？`action.pivot[7]` 与 `lower_body[15]` 到底控制/观测什么，双腿是否可独立控制？Feishu 规则文档需另找可读入口。
- 官方评分口径：`score_steps` 的分值是整步完成才给，还是部分/连续给？步骤完成检测在何时评分（终局一次性 vs 过程累计）？失败/超时后已得步骤分是否保留？重复撤销再完成是否重复计分？
- H1：视觉进度谓词在遮挡/动态人手下精度与耗时；VLM monitor 能否在 0.5s 窗口内异步跑；回归判定阈值与 hysteresis；回滚/重试预算上限（如 ≤3 次/≤35s）；子任务提示在所选 backbone 上是否像 Pi0.5/FLUX 一样有效；重试/等待是否被动作统计规律判异常。
- H2：评测端低层 IK/滤波参数与延迟（是否与开源代码一致）；EE vs joint 控制空间哪个更适合接触/插入；无传感器跟踪偏差代理的阈值；在神经策略外做 target-lead“虚拟增刚”是否有效；动作改动是否影响可信度；`action.pivot` 能否用于防倾倒/高度补偿。
- H3：字面跌倒的真实概率与规则；若无 IMU/深度/全身控制，只能做防撞倒/重定位，不能做起身。
- 数据：官方 33k 演示是否为纯成功轨迹、是否含人类纠正/失败？若不含，恢复数据需自采（调试通道/自建 G1/仿真只做原语）。

## 5. 本轮最大风险

**H1 的误触发与重试开销**：进度谓词误判/人为干扰反复 → 回滚/重试吃掉 180s，或动作模式（等待、重试、保持）被可信度指标判为异常；缓解：硬预算（次数+墙钟）+ 保守阈值/多帧确认 + 所有重试经调试通道 A/B + 无收益则退回基座策略。**H2 的物理有效性**：接口无真实力控，虚拟增刚可能被底层控制器吃掉；先用 seam 平滑/回撤探测/微搜索等不依赖力矩的招，能力不足则退回安全过滤。**榜单/噪声**：占位榜单与 17% 翻转会诱发错误迭代；只用真实团队复盘与自建 100 集基准做决策。

## 6. 结论（一句话）

**本轮最值得押注 H1「LIFELINE：带官方步骤进度账本的恢复式子任务编排与回滚/重试层」**——它把 94 个官方步骤分、人为干扰“撤销进度”笔记和 TabTabTab 31.6% 成功率 vs 52.1% 进度的真实落差，转成可直接提分的检测—回滚—重试机制；H2 是其运动/接触使能层，H3 仅在规则确认底座/跌倒风险后启动。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新方案 v4 — EE-NATIVE × TELEOP-SEED：SE(3) 公共坐标下的恢复式执行栈

> 检索日期：2026-12-22。本方案是灵感循环 v4 产物，是 v3（LIFELINE + MOTION/CONTACT + 条件性 FALL-GUARD）的演化：保留 v3 事实基座与 H1 主押注，新增两个新词驱动的主轴 **H4 EE-NATIVE**（标定后的 SE(3) 末端位姿坐标、控制空间决策、SE(3) 恢复/安全/编译接口）与 **H5 TELEOP-SEED / TELECAL**（遥操作恢复语料 + demo-to-deploy 差校准 + 数据精选）。H2 变为 EE 原生接触/运动编译器；G1–G7 继续按证据保留/升格/修剪；H3 仍条件性低优先。所有收益为工程估计，以 W1 标定、预注册 A/B、调试通道与 100 集基准为准。

## 0. 事实基座 v4

### 0.1 v3 保留事实（压缩；完整来源同 v3 产物 §0）

| # | 关键事实 |
|---|---|
| F1–F9 | 32 任务 / 32000 官方演示 / 169h；5 类泛化 ×2 次计分、180s/次；排名 = 成功率 > 步骤分 > 提交时间；每日计分时段 + 不计分调试通道；N 台 G1、8765 起 N 连续端口、共享后端须并发+状态隔离；WebSocket+msgpack、JPEG(95,4:4:4)；数据 LeRobot v3.0；宇树参照 UnifoLM-WMA-0/VLA-0 |
| F10 | `action_chunk_size=T_a`（int≥1）握手声明；每个动作数组 shape 必须精确 `(T_a,*per_frame_shape)`、float32；变长 chunk 被协议硬禁 |
| F11 | chunk 内 T_a 步按序盲执行完评测器才再调 `get_action`；重查询最小粒度 = T_a 步 |
| F12 | 可信度评估采集每步时延/波动与返回动作统计规律；建议时延平滑稳定、动作良构无离群、避免不规则交互 |
| F13 | `obs_delta_indices` 支持任意非正偏移堆叠；`image_resize` 评测端先缩放；`observation.language` 标量字符串且偏移必须 `[0]` |
| F14 | 评测端按 `get_action` 调用粒度计时；本地 stub 不步进 T_a 次循环；τ_ctrl 无公开数值 |
| F15 | 排行榜/runs 公网仍 Coming Soon；挑战赛页确认 32 任务/32000/169h；每任务 scoring steps 可由公开 `info.json` 获取，但现场打分容差/时序仍需规则确认 |
| F16 | 文献锚点：RTC（2506.07339，NeurIPS 2025）执行当前 chunk 同时生成下一 chunk、冻结前缀+inpainting；Diffusion Forcing（2407.01392）per-token 噪声/变长时域 |
| F17 | 官方 32 任务：12 Easy/12 Medium/8 Hard；共 94 个 scoring steps（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个），每步有中文谓词与分值；30/32 有人为干扰笔记，23/32 未见物体笔记；至少 8 任务 10 条 human 笔记明确“完成后撤销/移除”（T16×2、T17、T14、T10、T24×2、T27、T19、T12），另有 T08/T11/T25/T29 等容器/支撑移动；T11/T25“底座”语义待核实 |
| F18 | 真实公开锚点 TabTabTab（2026-12-18）：8 台 G1 并行、每任务 10 次×180s；平均进度 52.1 / 成功率 31.6%；19/32 至少成功一次、13 个仅有部分进度；官方 32000 演示 / 团队记 33000；100 集分辨约 12pt（17% 单场景翻转，6pt 需 400 集） |
| F19 | TabTabTab 方法与数字：FLUX 3 Action WAM + 子任务提示 + Qwen3.5-9B LoRA orchestrator；orchestrator 选对下一步 93.7%、判断完成 90%（早期仅 17%，会保持完成姿态>1min）；Pi0.5 32 任务整任务 0.19 progress/0 of 100 vs 子任务 0.76/31 of 100；仅真机数据（sim replay 约 80% 但真机不迁移，放弃 sim/RL）；21 天/8 卡、128k 步训练/81k 提交 |
| F20 | TabTabTab 服务/监控：FLUX 规划 32 步≈1s、服务端只下发 16 步、机器人每 0.5s 再请求；实时监控发现右夹爪不跟随命令，报官方修复后重跑 |
| F21 | `leaderboard_data.json` 为占位生成（页面 Coming Soon；逐任务 `step_score≈success_rate×每模型常数`；`generated_from: gen_leaderboard.py`）；8 个模型名仅作模型家族参考，不作真实基线/调参目标；真实公开锚点用 F18 |
| F22 | 官方 obs/action catalog：obs 4 路 480×640（左右高位+左右腕）；`left/right_arm` 7+7；`left/right_ee_pose_gripper_base` 6+6（xyz+rpy，base frame）；`left/right_gripper` 1+1；`lower_body` 15；`language` 标量。action 控制空间互斥：joint=arms 7+7+grippers 1+1+pivot 7；ee=EE 6+6+grippers 1+1+pivot 7。**无 IMU/基座姿态、无 F/T**；pivot 语义与双腿可控性待核实 |
| F23 | 宇树底层运动控制：`unitree_IL_lerobot` 的 `robot_arm_ik.py`（G1_29/G1_23 ArmIK，CasADi IK + smooth cost，`WeightedMovingFilter([0.4,0.3,0.2,0.1], length=14/10)` 旧版）；`xr_teleoperate` 的 `weighted_moving_filter.py`；低通滞后/接触滑移是 H2 依据 |
| F24 | 恢复文献：RePO-VLA（2605.09410，NeurIPS 2026；恢复驱动策略优化，对抗成功 20→75%）；Backtrack（2610.32941；冻结 VLA+0.48–0.88% 参数失败头，LIBERO-Long 失败率降 19–48%、成功最高 +7.4pp）；Harness VLA（2607.08448；冻结 VLA+记忆/原语，LIBERO-Pro +38.6pp）；ROVE（2606.17011，XPENG；不完美人类干预 RL 后训练，真实人形重试/纠正/拧螺丝） |
| F25 | 运动/接触文献：SEAM（2607.04609；免训练 flow-matching 推理期 seam 平滑，LIBERO-10/π0.5 边界 jerk −28%、不连续 −27%）；Boundary Fragility（2611.35684；延迟滑移/指垫压缩掩盖摩擦；回撤探测/重规划使异步完成 41.4→90.6%、峰值背挡力 452.9→183.6N、jam 恢复 35.0→88.3%）；Intent-guided Adaptive Stiffening（2610.18386；无力传感用指令-实现运动偏差识别阻力，四模式增刚，52→90%、峰值偏轴力 −61%、免重训） |
| F26 | 开源基座锚点：MolmoAct2（2605.02881；全开放权重/数据/训练代码，MolmoER 3.3M，MolmoThink 自适应深度）；WALL-OSS-0.5（2605.30877v2；4B=3B VLM+action，20+本体、1M+轨迹/epoch、gradient-bridged co-training，15 真实任务 60.5% avg progress、较 π0.5 +17.5%）；DreamZero（2602.15922；14B 视频扩散 WAM，7Hz 闭环，泛化>2×）；TabTabTab 用 FLUX WAM、Pi0.5 做消融 |
| F27 | 字面跌倒恢复：VIGOR（2602.16511）、ROOF（2610.42097）、RecoverFormer（2604.22911）证明 G1 恢复可行，但依赖深度/全身控制/IMU；UniBot 公开接口只有 4 相机 + lower_body 15 维 + pivot 7 维 |
| F28 | 推断（非官方）：由 F20“32 步≈1s、只下发 16 步、每 0.5s 请求”反推 T_a≈16、τ_ctrl≈33ms（30Hz）；本轮 F29 遥操作默认 30Hz 独立支持该频率，但仍需调试通道实测 |

### 0.2 本轮新增事实（F29–F34）

| # | 事实 | 来源 |
|---|---|---|
| **F29** | **开源遥操作实际管线**：`xr_teleoperate`（commit `7e5026e`，2026-11-17）默认 `--frequency 30.0`；XR 腕姿 → 每臂 CasADi/IPOPT IK：目标 `50*translational + rotational + 0.02*regularization + 0.1*smooth`，位置/速度有界，warm start 自当前关节，`ipopt.max_iter=30`、`tol=1e-4`，失败 `except` 回退当前关节与零 τ；`L_ee` 帧加在 `wrist_yaw_joint` 外偏 `[0.05,0,0]`；G1_29/G1_23 中 `scale_arms`（人臂0.60→机器人0.75m）调用被注释。IK 输出经 `WeightedMovingFilter([0.4,0.3,0.2,0.1])`（相同数据跳过；未满窗返回最后值；更新规则为最新样本权重 0.4，旧样本 0.3/0.2/0.1），再交 `robot_arm.py`：250Hz 控制环、关节速度限幅 30rad/s、kp/kd（弱臂 80/3、腕 40/1.5、高关节 300/3）、RNEA 重力/前馈 τ。v1.6（2026-07-29）默认 head-yaw-relative 臂参考（忽略头 pitch/roll） | 克隆仓库 `/tmp/opencode/xr_teleoperate`：`teleop/teleop_hand_and_arm.py`、`robot_control/robot_arm_ik.py`、`robot_control/robot_arm.py`、`utils/weighted_moving_filter.py`、`CHANGELOG.md`（2026-12-22 检索）https://github.com/unitreerobotics/xr_teleoperate |
| **F30** | **遥操作记录/数据格式与协议错位**：`EpisodeWriter` 默认频率 30Hz，`data.json` 记录 `states`（实测 q）与 `actions`（`sol_q` 滤波后关节目标）及夹爪/手状态动作；`unitree_IL_lerobot` 转换 G1_DEX1/DEX3 的 `motors` 与 `observation.state/action` 全为 arm qpos + ee.qpos（夹爪/手关节），**没有笛卡尔 EE 位姿**；其 data editor 支持裁剪/删除失败回合。故官方 32k 演示高置信是“遥操作关节目标”，选 EE 控制空间需经 FK 转 EE，且官方 EE 帧与开源 IK `L_ee` 是否同一原点/朝向未知 | `xr_teleoperate/teleop/utils/episode_writer.py`、`unitree_IL_lerobot/unitree_lerobot/utils/convert_unitree_json_to_lerobot.py`、`constants.py`、README §2（clone commit `41c2805`，2026-05-25；2026-12-22 检索）https://github.com/unitreerobotics/unitree_IL_lerobot |
| **F31** | **Teleop gap 与演示质量证据**：Hidden Variables（2611.22388）额外延迟 0→200ms 使平均完成时间约 13s→26s、800ms→约62s，诱发 overshoot/等待/回退修正；并行身体部位控制缩短任务 43–53%，接触任务受益于顺应控制。Realtime-VLA V2（2603.26360）指出遥操作演示因硬件限制/延迟反馈显著慢于部署、有训练-推理动态错配，需时间对齐/轨迹整形/闭环控制。DQAF（2605.26349）新手回合虽成功但低效/反复修正/贴近关节限位。ISR（2606.22907）信息距离重采样比 3×均匀下采样成功率约 +25%、跨操作者稳健；SAL/TED（2604.23000）平滑筛选分别以 1/6 数据 +16%、半数据 +20%。SoloXR（2612.21978）单成功回合采集时间 45.7→21.5s、收尾尾段 11.9→2.3s、存储 295→90MB、失败回合标记、近满行程 70.2%→0%、无碰撞复位（900 回合）、同管线迁移灵巧手；OmniClone（2603.14327）FIFO/零阶保持做到约 80ms 端到端遥操作延迟 | 各 arXiv abs/HTML（2026-12-22 核实）https://arxiv.org/abs/2611.22388 ；https://arxiv.org/abs/2603.26360 ；https://arxiv.org/abs/2605.26349 ；https://arxiv.org/abs/2606.22907 ；https://arxiv.org/abs/2604.23000 ；https://arxiv.org/abs/2612.21978 ；https://arxiv.org/abs/2603.14327 |
| **F32** | **动作空间证据（混合）**：Feng 等 ICML 2026（PMLR v306）13,000+ 真机 rollout/500+ 模型/4 场景：正确设计的 delta 动作持续提升，joint 与 task-space 互补（joint 偏控制稳定、task-space 偏泛化）。Wang 等（2602.09722）EEF-relative 一致最好，冻结 VLM 下预训练相对 scratch 平均 66.9→75.1。SPACE（2606.24049）Cartesian state delta + Action Adapter 对跨机器人/控制频率/物体重量/控制增益漂移稳健，并指出 leader-follower 遥操作常只录 leader 关节命令。Bhat 等（mlresearch v318, 2026）等维 9D 关节观测配笛卡尔速度控制成功率 11.4±7.6%，对齐 EE 观测可达 72.6±4.1% | https://proceedings.mlr.press/v306/feng26ab.html ；https://arxiv.org/abs/2602.09722 ；https://arxiv.org/abs/2606.24049 ；https://raw.githubusercontent.com/mlresearch/v318/main/assets/bhat26a/bhat26a.pdf |
| **F33** | **遥操作恢复语料可行性**：`xr_teleoperate` 有 `--record`（r 启动、s 开始/保存回放）与 `--ipc`（外部程序驱动状态机，可脚本化 start/record/stop），`EpisodeWriter`/`unitree_IL_lerobot` 有裁剪/删除失败回合工具；SoloXR 已有失败标记与无碰撞复位；ROVE（F24）证明真实人类干预/纠正可做 RL 后训练；因此“从基线失败/人为撤销状态出发，用 XR 遥操作示范恢复段”技术上可行。**边界**：计分评测不能人接管；采集须在离线/调试通道/自采机器人，规则需确认；若无法拿到真机或含失败段的公开数据，先只做官方数据上的 teleop-gap 分析与精选，恢复语料采集作为外部资源依赖分支 | F29/F30/F31 来源 + 仓库 IPC/record 代码；待规则确认 |
| **F34** | **EE/节协议约束细节**：`control_space` 在 metadata 与服务器环境变量 `UNIBOT_CONTROL_SPACE` 锁定且二选一；EE 动作是绝对目标 `[6]`（xyz+rpy，base frame），无 delta 键；内部 delta 积分后输出绝对目标合法；`action.pivot[7]` 与 `lower_body[15]` 共享/语义未知；无 IMU/力/力矩；G1 IK 模型锁定腿+腰+手（G1_29 锁 12 腿+3 腰+14 手），EE 控制下评测端 IK 是否同构/耗时/滤波未知；可信度看时延与动作统计 | UniBot README §2/§3/§6（2026-12-22 复核）https://github.com/unitreerobotics/unibot_submission ；F29/F30 源码 |

记忆引用（未在本轮重新核实，低风险）：VICES（arXiv 1906.08880，变阻抗 EE 动作空间用于接触丰富任务）；ACT（2304.13705）、pi0（2410.24164）、vLLM/PagedAttention（2309.06180）、CBF-QP 综述（1903.11199）、TIVA（arXiv 2602.15872，本轮检索标题）；CVPR 2026 Findings《Teleoperation, Simulation, or Human Video? Data Utilization Law for Robot Manipulation》（Shi 等，CVPRF 2026；仅作数据源选择背景，未采信其具体数字）。

## 1. 直觉与严谨定义

### 1.1 末端执行器控制

**直觉**：关节控制是“每个关节转多少度”，EE 控制是“手到 base frame 下这个位姿”。恢复/接触动作在 EE 坐标里是局部增量，因此更适合 v3 的 H1/H2 原语，也更接近遥操作目标和人类对任务的语言描述；代价是评测端 IK 黑盒、RPY 非欧、帧定义需标定。

**严谨定义**
- 记 $T_t\in SE(3)$ 为 base frame 下夹爪 EE 位姿，协议表示为 $p_t\in\mathbb R^3$ 与 rpy 角。EE 控制动作 $a^E_t=(T^L_t,T^R_t,g_t,pivot_t)$；关节控制 $a^J_t=(q^L_t,q^R_t,g_t,pivot_t)$。观测含 $q_t$ 与 $T^{obs}_t$ 两套信息。
- 评测端隐藏映射 $q^{cmd}_t=F(T^{cmd}_t,q_t)$；策略侧无法观测 $F$ 的内部状态/延迟。$T_a$ 步 chunk 内盲执行，动作是绝对目标序列。wrapper 内部可令基座模型预测 $\Delta T$ 并积分：$T^{cmd}_t=T^{obs}_{t_0}\exp(\sum_{s\le t}\xi_s)$，再按协议绝对目标输出。
- 平滑/插值在切空间定义：$\xi=\log(T_i^{-1}T_j)$，$T(\alpha)=T_i\exp(\alpha\xi)$。角度需要 unwrap/wrap；不同 rpy 的插值不等于测地线插值（对旋转误差大时差异显著）。
- 帧标定：找常刚体 $X\in SE(3)$ 使 $T^{obs}_t\approx T^{FK}_{link}(q_t)\,X$；以旋转平均/Kabsch+平移最小二乘求解，并用保留集报位置 mm、姿态 deg 残差；同时检查 base frame 是否随 `pivot`/waist 改变（先固定 pivot 测）。
- 观测-动作对齐：若控制空间为 EE，输入应显式包含 EE 位姿/历史（obs 已有），并注意关节 q 与 EE 之间的冗余；F32 显示对齐与 delta 表示是首阶因素。

### 1.2 遥操作与 teleop gap

**直觉**：遥操作是“人带机器人示范”，既能录 32k 演示也能录恢复示范；但人依赖视觉延迟闭环，轨迹会慢、停、反复修正，且经 IK/滤波后带相位滞后，和自主 chunk 执行不是同一动态。

**严谨定义**
- 遥操作映射：XR 腕姿序列 $h_t$ @30Hz → 重定向/IK（F29 目标函数与约束）→ 关节滤波 $W(z)=0.4+0.3z^{-1}+0.2z^{-2}+0.1z^{-3}$ → $\hat q_t$ → 250Hz 底层跟踪。执行器滤波群延迟 $\tau_g=\sum_k k w_k / \sum w =1$ 采样 $=33.3$ms（30Hz）；DC 增益 1，Nyquist 增益 0.2。
- 数据分布：$\mathcal D=\{(o_t,a^D_t)\}$，$a^D_t=\hat q^{teleop}_t$（关节目标）。自主策略分布 $p_\pi(A_t\mid o_t)$。**Teleop gap** 用可测特征向量 $\mathbf g(\tau)$ 表示：平均速度比、停顿占比（连续 $k\ge3$ 步 $\|\Delta a\|<\epsilon$）、反向修正率、指令-实测滞后互相关、jerk、路径效率、接触阶段时长；用于（i）控制空间/重定时校准，（ii）训练前数据精选，（iii）监控部署分布漂移。
- 恢复遥操作语料：$\mathcal D_{rec}=\{(s^{fail}_k,\tau^{human}_k,y_k)\}$；采集状态包括人为撤销（undo 笔记任务）、接触卡滞（8 Hard 任务）、物体移位/掉落、夹爪不跟随；$y_k$ 为恢复成功/进度增量/耗时/是否需换臂。仅离线/调试/自采；计分无人接管。

### 1.3 新失败分类（补充 v3 §1.3）

| 新类别 | 证据 | 主模块 |
|---|---|---|
| H. Demo-to-deploy 差（遥操作慢/停顿/修正/滤波滞后被学进策略，与自主 chunk 执行错配） | F29 滤波 33ms 延迟；F31 Hidden Variables/Realtime-VLA V2/DQAF；F32 动作空间 | H5 数据精选/重定时 + H4/H2 超前补偿 |
| I. EE 帧/RPY/隐藏 IK 不一致（标定错误、base frame 随 pivot 移动、EE 目标被评测 IK 滞后/失败回退） | F29 F30 F34；开源 IK 帧偏移与 fallback | W1 标定门禁 + H4 控制空间 A/B + joint 回退 |

## 2. 创新点清单 v4（G1–G7 修订 + H1–H5）

> 映射：G1–G7 沿用 v3 修订；H1 LIFELINE 保留主押注；H2 改为 EE 原生接触/运动编译器；新增 H4 EE-NATIVE 与 H5 TELEOP-SEED；H3 条件性。预期收益为工程估计，须以 §6 消融为准，避免重复计分。

| ID | 名称 | 变化 | 核心依据 | 预期收益 | 资源 |
|---|---|---|---|---|---|
| G1 | GHOST 推测执行/缓存栈 | 保留，执行底座 | F10/F11/F12/F20/F28/F29；遥操作 30Hz 与 T_a≈16 一致 | p50 时延/动作步速率提升，支撑 H1/H2 重试；+1~2pt 稳定性 | 2 卡推理，1–2 人周 |
| G2 | 人手 yield + 安全过滤 | 保留，并入 H4/H2 | F17 人为干扰；F12 时延/动作正则 | 防撞飞/防掉物；安全 +1~2pt | 1 人周 |
| G3 | 视觉前瞻/进度验证 | 保留可选，服务 H1 | F26 WAM；F19 视觉判步骤 | 进度/回归判定更准；+0~2pt | 1 人周+1 卡 |
| G4 | 接触/恢复 sim gym | 保留降级；加遥操作 IK/滤波回放 | F19 sim 不迁移；F25 接触机理；F29 滤波 | 给 H2/H4 参数与回归，不承诺真机增益 | 1 人×1 周 |
| G5 | 类别级资产库 | 冻结/后置 | F18 真机数据足够；ROI 低 | 0（释放资源） | 0 |
| G6 | 子任务/恢复感知训练 | 升格：+遥操作数据标准化/精选 + EE-delta 或 joint A/B + 恢复语料/小恢复头 | F17 94 步；F24；F30 F31 F32；F33 | 数据质量/表示增益约 +1~4pt；恢复头 +1~3pt（若资源允许） | 真机数据离线处理；小头可选 1 卡 |
| G7 | 100 集评测+舰队监控 | 升格：+控制空间 shootout、EE 标定残差、teleop-gap、demo偏差 | F18/F19 方差；F20 夹爪；F29–F32 | 决策可信度/故障止损；复利 | 调试通道+监控开发 |
| **H1** | **LIFELINE 进度账本+恢复式编排** | **保留主押注；恢复原语 SE(3) 化 + 遥操作语料校验** | F17 undo；F18 20.5 进度差；F19 93.7%/90%；F24；F33 | 成功率 +2~7pp、步骤分 +3~12pt（受恢复语料/检测精度约束） | 2–3 人×3–4 周，1 卡 |
| **H2** | **MOTION/CONTACT 编译器（EE 原生）** | **升级：SE(3) seam/限幅/微原语/跟踪误差代理/夹爪监测** | F23 滤波；F25；8 Hard 接触任务；F29/F32 | 接触子集 +2~5pt，总体 +1~3pt | 1–2 人×3 周 |
| **H3** | FALL-GUARD 字面防跌倒 | 保留条件性低优先 | F22/F27；“底座”疑点 | 尾部风险规避；无规则则≈0 | 1 周 spike |
| **H4** | **EE-NATIVE：标定后的 SE(3) 末端位姿公共坐标** | **新增，本轮执行接口主轴** | F29/F30/F32/F34；v3 H1/H2 原语 | 使能层；控制空间 A/B 直接差 −1~+3pt（预期接触/恢复子集更优）；降低对齐/迁移风险 | 1–2 人×2–3 周 + W1 标定机时 |
| **H5** | **TELEOP-SEED / TELECAL：遥操作恢复语料 + demo-to-deploy 校准** | **新增，本轮数据/校准主轴** | F31/F33；F18 33k 遥操作演示；F24 ROVE | 数据精选/重定时 +1~3pt；恢复语料驱动 H1 原语/小头 +1~3pt 成功率、+2~5 步骤分；减少恢复耗时 | 1–2 人×3 周；遥操作采集机时（若可） |

### H4 EE-NATIVE（执行接口主轴）

- **动机**：v3 的 H1 恢复/ H2 接触原语在关节空间需 IK、构型连续性与夹爪/几何约束处理；EE 是任务、接触、人类遥操作与观测（`ee_pose_gripper_base`）共同的自然坐标。F32 的动作空间证据显示 delta 与 EE 相对表示常更强，但 joint 偏控制稳定/泛化互补；F34 显示 `control_space` 握手锁定，因此必须早做预注册 A/B，不能拍脑袋选。
- **核心设计**：
  1. **控制空间 shootout（预注册）**：W1 同一基座/数据/预算下跑 joint vs ee 调试通道 A/B（优先子集 100 集），记录成功率/进度/接触子集/恢复/时延/动作统计/夹爪偏差；若 EE 总体不低于 joint−1pt 且接触/恢复/动作统计更好，选 EE；否则 joint，并把依赖 EE 的分支降级为“FK 监控+joint seam”。
  2. **EE 帧标定**：用调试通道/公开观测配对 $(q_t,T^{obs}_t)$ 拟合 $X$（§4.3），报告残差与 RPY 约定；冻结点（如 <5mm/<2°）才启用 SE(3) 原语。区分左手/右手、wrist/gripper 原点、base frame。
  3. **SE(3) 表示与 seam**：内部（训练/推理）支持绝对 $T$ 或 delta $\xi$；chunk seam 用切空间混合/限幅（§4.2），输出协议绝对 `xyz+rpy`，保持 `(T_a,6)`/`(T_a,1)`/`(T_a,7)` 形状与 float32；处理 RPY wrap、角速度限幅、gimbal lock 附近用四元数内部运算/数值保护。
  4. **EE 原语接口**：`pose_offset(T, Δp, ΔR)`、`withdraw/approach/micro_search/closure_probe` 等均以 base frame 局部 SE(3) 增量定义，直接服务 H1/H2；不依赖自做 IK（避免双重 IK 不一致）。
  5. **EE 安全壳**：工作空间盒/桌面高度/障碍球/关节速度映射（若能由 FK 估计）与速度/加速度限幅；人手进入目标邻域 yield；夹爪开合探测；保持动作平滑以过 F12。
  6. **回退**：EE 评测 IK 若出现明显滞后/奇异/失败回退（通过跟踪误差/停滞/动作-实测偏差检测），H1 触发小退避/重逼近或转 joint 提交；不硬扛。
- **风险与缓解**：帧/RPY 标定错→W1 门禁；EE IK 隐藏延迟→tracking-error 检测 + A/B；EE 总体不如 joint→预注册回退；RPY 插值错误→切空间 + 单元测试；动作统计异常（局部微搜索高频）→限幅/低通与审计；delta 积分漂移→每个 chunk 从新 obs 重置。
- **落地**：W1 标定+A/B；W2 SE(3) 工具与 seam/安全壳；W3 接入 H1/H2 原语；W4 与 H5 数据转换联调；持续用 G7 审计。

### H5 TELEOP-SEED / TELECAL（数据与校准主轴）

- **动机**：H1 的恢复能力受限于恢复数据稀缺；官方 33k 遥操作演示是巨大且免费的行为/接触分布，但录的是关节目标、带人类延迟/停顿/修正与滤波滞后；F31 显示遥操作延迟、慢速与低质回合对下游有实质影响，而 ISR/SAL/TED/DQAF/SoloXR 给出可操作的精选/重定时/标记手段。F33 显示可用 `--ipc`/`--record` 采集恢复语料（若有真机/调试资源）。
- **核心设计**：
  1. **数据审计（v0，无需真机）**：验证官方演示实际字段/频率/是否含失败/纠正段；离线计算 teleop-gap 特征（速度/停顿/反向修正/滞后/jerk/路径效率/夹爪命令-实测差），按任务/难度分层，产出数据卡。
  2. **Demo-to-Deploy Transducer**：对训练示范做阶段感知处理：去除长停顿（但保护接触/按压/等待稳定阶段）、按信息距离重采样（ISR 思路）、平滑度/质量筛选（SAL/TED/DQAF 思路）、剔除贴限位/异常回合、把关节动作经标定 FK 转成 EE 绝对目标/EE 相对 delta（同时保留关节版供 A/B）；标注对应官方 94 步子任务与接触相位。保留“慢但必要”的接触段，仅在非接触段重定时/提速。
  3. **Teleop gap 校准**：在调试通道测量自己的策略端到端时延（推理+G1 chunk+网络）与遥操作管线延迟（XR+IK+滤波，已知 33ms 群延迟 + 未知通信）；用互相关/相位滞后给 H2 算超前补偿与安全限幅；把 gap 特征作为 G7 监控指标。
  4. **Recovery Teleop Corpus**：若可获得真机/调试通道：选 8 Hard+undo 任务，制造或等待失败/撤销状态，用 XR 遥操作示范恢复段（每类 10–30 条，共约 100–300 条）；记录状态/动作/结果/耗时；对齐 H1 的 94 步谓词，自动抽取原语段和成功/失败标签。若不可得：先用基线策略在调试通道的失败 rollout 构造“失败状态库”，用公开演示中的接近-失败/重试片段（若存在）训练/校验恢复原语；把自采集作为外部依赖项。
  5. **恢复头/数据使用（G6）**：可选训练 <1% 参数失败/恢复价值头（Backtrack/RePO 思路）或把恢复段混入子任务微调；未训练时直接用 H1 规则+原语+语料校验。
  6. **合规**：遥操作仅离线/调试/自采；计分评测不人接管；不假设仿真视觉策略迁移（F19）。
- **风险与缓解**：无真机/规则禁遥操作→先做离线审计/精选（v0 可交付）；数据精选伤接触慢段→阶段/接触标签保护 + 消融；遥操作慢/停顿被学入→重定时/跳过动作惩罚 A/B；恢复语料分布窄→按失败族分层与留出任务验证；隐私/合规→只用公开或自采授权数据。
- **落地**：W2 数据审计/transducer v0；W3 teleop-gap 测量；W4 恢复语料采集（若资源）/失败状态库；W5–W6 与 G6/H1 联动消融。

### H1/H2 v4 更新摘要（不重写 v3）

- **H1 LIFELINE**：94 步 schema/进度账本/orchestrator/预算不变；检测信号增加 teleop-gap/demo 偏差与 EE 跟踪误差；恢复原语调用 H4 的 SE(3) 接口；恢复段可由 H5 语料提供先验/校验；重试仍有硬预算（≤3–4 次/≤35s）与保守阈值。
- **H2 MOTION/CONTACT**：默认在 EE 坐标下运行：SE(3) seam、速度/角速度/加速度限幅、隐藏滤波滞后补偿、跟踪误差力代理（指令 EE vs obs EE + gripper）、withdraw/reprobe、micro-search、press-settle、closure-probe、re-grasp、夹爪/关节不跟随监测；无 F/T，不声称真实力控；joint 模式保留退化路径。
- **H3**：仍仅在规则确认“底座/跌倒”风险后做 1 周 spike；H4/H5 的遥操作复位/防碰撞壳不替代字面起身。

## 3. 系统总架构 v4

```
评测器 (N 台 G1, 8765..; 每 T_a 步调用; control_space=joint|ee 锁定)
   │ obs（4 相机 + q + EE pose/base frame + gripper + lower_body + 语言）
   ▼                                                        ▲ 合法 (T_a,*) float32
[端口层 ×N：会话/状态隔离 + GHOST 缓存/推测 G1]────────────┘
   │
   ▼
[H4 EE-NATIVE 公共层]
   ├─ EE 帧标定/单位换算/RPY↔SO(3) 保护（标定残差门禁）
   ├─ 内部 delta→绝对积分、SE(3) seam/限幅器
   ├─ EE 工作空间/安全壳 + 人手 yield + 动作正则审计
   └─ 控制空间策略开关（默认 EE；joint 回退）
   │
   ▼
[H1 LIFELINE]
   ├─ 进度账本（94 官方步骤谓词/权重/提示；快速视觉+本体；VLM 异步）
   ├─ 子任务 Orchestrator（推进/回滚/重选；内部 prompt_override）
   ├─ RecoveryController（SE(3) 重逼近/重抓/重放/退避/换臂/重定位/重提示；预算）
   ├─ 异常检测：regressed / stalled / hardware_fault / EE-follow-error
   ├─ Teleop-gap/demo偏差监控（H5 联动）
   └─ 180s BudgetScheduler
   │ 内部子任务提示
   ▼
[基座策略（模型无关，G6：EE-delta 或 joint 预注册 A/B）]
   │ action chunk（固定 T_a）
   ▼
[H2 MOTION/CONTACT 编译器（EE 原生）]
   ├─ SE(3) seam/限幅/超前补偿、跟踪误差力代理
   ├─ 接触微原语 withdraw/micro-search/press-settle/closure-probe/re-grasp
   ├─ 夹爪/关节异常监测 + 安全壳
   └─ 输出合法绝对目标 chunk（不改键/不改 shape/dtype）
   │
   ▼
[G7 评测/监控闭环]
   ├─ 100 集基准（8 Hard+undo+接触子集）+ 调试通道全 32 抽检
   ├─ 指标：成功率/步骤分/恢复转化/undo 挽回/停滞/时延 p50-p99/动作统计/夹爪偏差
   ├─ 新指标：EE 标定残差(mm/deg)/控制空间 A/B/teleop-gap/demo偏差
   └─ 失败矩阵 → H1 谓词、H2/H4 阈值、G6 数据、G1 调参
离线侧：
[H5 TELEOP-SEED/TELECAL]
   ├─ 数据审计/teleop-gap 特征（官方 33k 演示）
   ├─ Demo-to-Deploy Transducer（去停顿/信息重采样/质量筛选/关节→EE/子任务标注）
   └─ Recovery Teleop Corpus 采集/标注（--ipc/--record；若有真机/调试资源；合规）
[G4 接触/恢复 sim gym] 仅机理/滤波/IK/原语参数，不训练视觉策略迁移
[G6 真机数据 + 94 步子任务词表 + 可选恢复头/RePO/ROVE 数据]
[G3 可选 WAM/视频前瞻：异步进度/回归验证器]
[H3 条件性 FALL-GUARD spike]
```

## 4. 关键推导

### 4.1 遥操作滤波群延迟与 chunk 对齐

`$W(z)=0.4+0.3z^{-1}+0.2z^{-2}+0.1z^{-3}$`（最新样本权重 0.4）。对线性相位近似，群延迟
$$\tau_g=\frac{\sum_k k w_k}{\sum_k w_k}=\frac{0\cdot0.4+1\cdot0.3+2\cdot0.2+3\cdot0.1}{1}=1.0\ \text{样本}.$$
30Hz 下 $\tau_g=33.3$ms；Nyquist（15Hz）增益 $|0.4-0.3+0.2-0.1|=0.2$。若 $T_a=16$、$\tau_{ctrl}=33.3$ms，则一个 chunk $=16/30=0.533$s，与 F20 的“16 步/0.5s”一致（F28 再获独立支持）。推论：遥操作演示的关节目标相对人手意图已滞后约 1 帧；自主策略若经相同 IK/滤波还会再叠一层滞后，H2 的超前补偿须以实测端到端相位为准，不能直接把 33ms 当总延迟。

### 4.2 SE(3) seam 与 RPY 陷阱

对相邻 chunk 尾部 $T_i$ 与新 chunk 首部 $T_j$，令 $\xi=\log(T_i^{-1}T_j)\in\mathfrak{se}(3)$，混合 $T(\alpha)=T_i\exp(\alpha\xi)$（位置/旋转同步测地线）；对速度/加速度/jerk 在切空间差分限幅，再转回 RPY 输出。若对 RPY 直接线性插值，当姿态差大或跨 $\pm\pi$ 时会走非测地路线并产生角速度尖峰；并且 RPY 角度需 wrap 到协议范围且保持连续。EE seam 的实现必须以四元数/旋转矩阵内部计算、RPY 仅作协议边界序列化，并加单元测试（大角度跨越、gimbal 附近、左右手独立）。

### 4.3 EE 帧标定（可证伪、可门禁）

给定 $N$ 组调试通道配对观测 $(q_t,T^{obs}_t)$（$q_t$ 双 7 关节，$T^{obs}_t$ 官方 `ee_pose_gripper_base`），用 URDF/开源 IK 模型计算 $T^{FK}_{link}(q_t)$，求
$$X^\*=\arg\min_{X\in SE(3)}\sum_t \|T^{obs}_t-T^{FK}_{link}(q_t)X\|^2.$$
先做旋转平均（Kabsch/SVD）再最小二乘平移；用留出集报 $e_p=\text{RMS}(\|\Delta p\|)$（mm）与 $e_R=\text{RMS}(\angle(R^{obs}_t,R^{FK}_tX))$（deg），并报告 RPY 约定验证（重投影误差）。门禁建议：$e_p<5$mm、$e_R<2^\circ$ 才启用 SE(3) 原语/遥操作 FK 转换；否则只用相对/局部坐标或退回 joint。若观测表明 base frame 随 `pivot`/waist 变化，则标定需以 pivot 为参数或在 pivot 固定段采样并加入监控。

### 4.4 Teleop gap 特征与用途

对轨迹 $\tau$（演示或策略 rollout）计算：$v_{mean}$、停顿比例 $P_{stop}$（滑动窗内位移小于 $\epsilon$）、反向修正率 $R_{rev}$、指令-实测滞后互相关 $\ell_{xy}$、jerk $\int\|\dddot p\|^2$、路径效率 $L_{path}/\|p_{end}-p_{start}\|$、接触/非接触段速度。Teleop gap 向量 $\mathbf g(\tau^{demo})-\mathbf g(\tau^\pi)$ 有两个用途：① 离线筛选/重定时（只对非接触段去停顿/提速/重采样，保护接触稳态）；② 在线 H2 超前/限幅校准与 G7 分布漂移告警。**无真机实验前不假定 gap 一定有害**：先把特征与成功率的相关性在 100 集基准上测出，再决定重定时强度。

### 4.5 内部 delta→绝对目标（不改协议）

协议只接受绝对目标。若基座模型预测相对增量 $\xi_t$（6D 或 12D 双臂），wrapper 在 chunk 起点取 $T_0=T^{obs}_{t_0}$（或上一 chunk 未执行完的参考），重建 $T_t=T_0\exp(\sum_{s\le t}\xi_s)$，再以 `xyz+rpy` 输出绝对目标；每个新 `get_action` 用最新观测重置 $T_0$，避免长期漂移。关节模式下同理对 $q$ 增量积分。F32 支持 delta 训练优势（尤其在 EE 相对表示），但需 A/B 确认评测端低层跟踪与接触稳态不被 delta 抖动拖累。

### 4.6 恢复收益约束（沿用 v3 §1.2）

$\Delta Success\approx(1-0.316)\,r_{fail}\,r_{rec}$；v3 保守/基准/乐观 +2.1/+6.8/+12.3pp。H4/H5 不改变公式，但可提高 $r_{fail}$ 的可恢复占比（更稳的接触/恢复原语）与 $r_{rec}$（恢复语料/更好演示数据），同时降低恢复耗时；仍以 100 集基准与预算上限（≤3–4 次/≤35s）门控，避免把恢复做成时间黑洞。

## 5. 关键伪代码

### P1 LIFELINE v4（H1+H4+H5 接口）

```python
class LifelineV4:
    def reset(self, task):
        self.ledger = ProgressLedger(STEP_SCHEMA[task])        # 94 官方步骤
        self.recovery = RecoveryController(max_retries=3, max_retry_s=35)
        self.budget = BudgetScheduler(episode_s=180)
        self.h4 = EENative(control_space=METADATA["control_space"],
                           calib=CALIB[task], frame_check=True)
        self.h5 = TeleopGapMonitor()

    def get_action(self, obs):
        st = self.ledger.update(obs)
        self.h5.update(obs, st)
        if st.fault or self.h4.follow_error(obs):
            return self.h4.safe_fallback(obs, reason=st)
        if st.needs_recovery():
            plan = self.recovery.choose(st, obs)             # SE(3) 原语计划
            if plan and self.budget.allow(plan):
                prompt = STEP_SCHEMA[self.task][st.target].prompt
                chunk = self._emit(obs, prompt, plan)
                self.ledger.mark_recovery(st, plan)
                return chunk
        if self.ledger.current_done():
            self.ledger.advance()
        step = STEP_SCHEMA[self.task][self.ledger.current]
        return self._emit(obs, step.prompt, plan=None)

    def _emit(self, obs, prompt, plan):
        chunk = BASE_MODEL(obs, prompt_override=prompt)       # EE-delta 或 joint
        if self.h4.control_space == "ee":
            chunk = self.h4.delta_to_abs(chunk, obs)          # 内部积分→绝对目标
        chunk = MOTION.compile(chunk, obs, plan=plan)         # H2: 只改数值
        chunk = self.h4.enforce_and_serialize(chunk, obs)     # seam/限幅/安全壳; 保持shape
        return chunk
```

### P2 EE 标定与 SE(3) 工具（H4/W1）

```python
def calibrate_ee_frame(pairs):  # pairs: [(q14, T_obs_ee)]
    Tfk = [fk_link(q) for q, _ in pairs]
    # 1) 旋转平均求 R_X；2) 平移最小二乘求 t_X
    X = fit_rigid(Tfk, [T for _, T in pairs])  # T_obs ≈ Tfk @ X
    ep, er = residuals(Tfk, X, pairs)
    assert er < 2.0 and ep < 5.0, "EE frame calibration failed; disable SE(3) primitives"
    return X, ep, er

def geodesic_seam(prev_tail, new_head, alpha):
    # 每步在切空间混合, 内部用 R/t 或 quaternion, 最后只序列化 RPY
    out = []
    for i,(Ta,Tb) in enumerate(zip(prev_tail, new_head)):
        xi = se3_log(Ta.inv() @ Tb)
        a = min(1.0, alpha[i])
        out.append(Ta @ se3_exp(a * xi))
    return out

def delta_to_abs(delta_chunk, T0):
    T = T0
    out = []
    for xi in delta_chunk:          # xi = [dx,dy,dz, drx,dry,drz] 局部增量
        T = T @ se3_exp(xi)
        out.append(T)
    return out

def check_rpy_roundtrip(T_list):
    # 大角度跨越/±pi/左右手/gimbal 单元测试必须全过
    return all(rot_err(rpy_to_R(T_to_rpy(T)), T.R) < 1e-4 for T in T_list)
```

### P3 H2 编译器（EE 原生，沿用 v3 思路）

```python
def compile_ee(chunk_abs, obs, plan, prev_tail, h2cfg):
    c = geodesic_seam(prev_tail, chunk_abs, alpha=h2cfg.seam_alpha) if prev_tail else chunk_abs
    c = se3_velocity_jerk_limit(c, V_MAX, W_MAX, A_MAX, J_MAX)
    # 无力传感代理: obs 的 EE 位姿/夹爪 vs 上一条指令 EE 位姿/夹爪
    err_ee = realized_minus_commanded_ee(obs)
    err_g = realized_minus_commanded_gripper(obs)
    if plan and plan.mode in CONTACT_MODES and norm(err_ee) > TH_TRACK:
        intent = dominant_se3_dir(c)
        if plan.mode == "insert": c = withdraw_reprobe_ee(c, obs, intent)
        elif plan.mode == "jam":  c = micro_search_ee(c, obs, intent, r_max=5e-3)
        elif plan.mode == "push": c = lead_along_intent_ee(c, intent)  # 位置域近似增刚, A/B
    if plan and plan.needs_closure_probe:
        c = closure_probe_ee(c, obs)          # 闭合+微撤检查是否夹住
    c = safety_envelope_ee(c, obs, workspace=h2cfg.ws, human_yield=True)
    return c                                 # 仍为合法 (T_a,*) float32
```

### P4 遥操作数据 transducer 与恢复语料（H5）

```python
def audit_demo(ep):
    # 1) 检查字段/频率/动作是关节目标而非笛卡尔
    # 2) 阶段标签: 94 步谓词对齐 + 接触/非接触 + 停顿/反向修正
    # 3) teleop-gap 特征: v_mean, P_stop, R_rev, lag_xy, jerk, path_eff
    return DemoCard(ep, fields=ep.fields, freq=ep.freq,
                    phases=phase_segment(ep), gap=gap_features(ep))

def demo_to_deploy(ep, X_ee, cfg):
    # 保护接触/等待稳定段; 仅在非接触段去长停顿/重定时/信息距离重采样
    ep = remove_long_pauses(ep, preserve=contact_phases(ep), max_pause=cfg.max_pause)
    ep = info_distance_resample(ep, preserve=contact_phases(ep))
    ep = quality_filter(ep, smoothness=cfg.sm, limits=cfg.joint_limits)  # SAL/TED/DQAF 思路
    ep_ee = joint_actions_to_calibrated_ee(ep, X_ee)                     # 保留 joint 版做 A/B
    ep_ee = relabel_subtasks(ep_ee, STEP_SCHEMA[ep.task])                # 94 步
    return ep_ee

def collect_recovery_corpus(task, fail_states, teleop, n_per_family=10):
    # 仅离线/调试/自采; teleop=XR 遥操作(--ipc/--record); 计分评测禁用
    for s0 in sample_fail_states(fail_states, task):
        tau = teleop.record_from(s0, operator="expert")   # actions=滤波后关节目标
        yield (s0, tau, label_recovery(tau, STEP_SCHEMA[task]))
```

## 6. 评测与实验设计 v4

### 6.1 预注册控制空间 shootout（W1–W2，第一决策门）

- 设计：固定同一开源 backbone（MolmoAct2/WALL-OSS-0.5/FLUX/π0.5 中按调试吞吐选）、同一数据、同一观测集合（包含 q 与 EE pose）；只改 `control_space=joint|ee`（以及必要的 metadata/env）；在优先子集（8 Hard + 10 undo 任务 + 接触任务）上跑 100 集级基准。
- 指标：总成功率、平均官方步骤分、失败回合进度、接触子集成功率、undo 挽回率、恢复转化率、停滞时长、每次恢复耗时/次数、p50/p99 时延、动作统计异常率、夹爪命令-实测偏差、EE 跟踪误差/标定残差。
- 统计：配对/同任务随机顺序；bootstrap CI；17% 单场景翻转/100 集分辨约 12pt（F19）写入门禁；先只追大效应（恢复/子任务/控制空间差异），小效应不因 20 集噪声下结论。
- 预注册规则（示例）：若 EE 总体成功率/进度不低于 joint−1pt 且接触/恢复子集更好的任意一项且动作统计无异常，选 EE；若 EE 明显更差或标定/IK 问题不可控，选 joint 并冻结 H4 的 EE 原语分支。

### 6.2 标定/协议验证（W1）

1. 调试通道/公开观测采集多姿态配对 $(q,T^{obs})$（左右手各 ≥50 姿态，pivot 固定；再在 pivot 小范围移动下测 base frame 变化）。
2. 拟合 $X$（§4.3），输出 $e_p,e_R$、RPY 顺序/单位/范围验证、左右手/帧命名核对；若残差超标，报告并停用依赖官方 EE 帧的转换。
3. 回环测试：在调试通道发送小幅 SE(3) 目标，测观测 `ee_pose` 与指令的跟踪误差/相位，验证左/右/夹爪动作键与 `pivot` 约定。
4. 动作统计基线：记录关节/EE 平滑动作 chunk 的 jerk、速度、抖动、停顿分布，建立 F12 自查阈值。

### 6.3 Teleop gap / 数据精选实验（H5）

- 离线：对官方 33k 演示（或可访问子集）做字段审计 + 阶段/质量/teleop-gap 特征；比较 raw / smoothness-filter（SAL/TED 思路）/ ISR 重采样 / 组合处理在相同数据预算下的策略；消融是否保护接触慢段。
- 真机/调试：测量本策略推理+G1/网络的端到端时延分布与遥操作 XR+IK+滤波延迟；比较 demo速度 vs 策略执行速度、停顿/修正/滞后特征；按 gap 特征调 H2 超前补偿/限幅（只在调试通道先 A/B）。
- 恢复语料（若资源允许）：按失败族（undo/接触卡滞/掉落移位/夹爪异常）采集 100–300 条遥操作恢复段；做 0/50/150/300 条 scaling 曲线，评估 H1 原语校验/恢复头/子任务微调对恢复成功率、恢复耗时、100 集成功率的影响；留出任务/操作者验证泛化。
- 若无法采集：仅交付数据审计/transducer v0 + 公开失败片段分析 + 仿真 G4 原语回归，不声称恢复语料收益。

### 6.4 消融阶梯 v4

- B0：开源 backbone（joint，原任务提示）基线
- B1：切换到 EE 控制空间（+H4 标定/绝对目标，无原语）
- B2：+H4 内部 delta 表示 / SE(3) seam 与安全壳（+G2 yield）
- B3：+H1 子任务 orchestrator（无回滚）
- B4：+H1 回归/停滞/故障检测 + SE(3) 回滚重试 + 预算
- B5：+H5 数据审计/ Demo-to-Deploy transducer（精选/重定时）
- B6：+H5 恢复遥操作语料/小恢复头（若可得）
- B7：+H2 接触微原语/跟踪误差代理/夹爪监测
- B8：+G1 缓存/推测执行（时延/稳定性）
- B9：+H3（仅规则确认后）
每级在 100 集优先子集上报 §6.1 指标；核心假设：B1/B2 解决接口/对齐，B4 在 undo/部分进度任务上贡献最大，B5/B6 在数据/恢复上补足，B7 在 8 Hard 接触任务上补最后一步。

### 6.5 协议/可信度/合规回归（沿用 v3）

- `run_server + run_client` 全绿；逐键 shape/dtype/token 校验；N 并发×180s×32 任务压测；EE/joint metadata 与 server 环境变量一致。
- 动作统计审计：重试/等待/保持比例、EE 微搜索/微抖动、RPY wrap、离群、jerk；确保 H1/H2/H4 不触发 F12 异常模式。
- 规则：遥操作只在离线/调试/自采；计分不人接管；不把占位排行榜当真实基线；只用 100 集基准/调试通道与 F18 真实锚点。

## 7. 路线图（8 周 v4）

| 周 | 目标 | 关键产出 |
|---|---|---|
| W1 | 标定/协议/控制空间 shootout | EE 帧标定残差报告；RPY/左右手/pivot 验证；joint vs ee 调试通道 A/B 启动；实测 τ_ctrl/T_a 与遥操作/策略时延；94 步 schema 抓取；100 集监控雏形 |
| W2 | H5 数据审计/transducer v0 + H4 工具 | 官方演示字段/频率审计；teleop-gap 特征/数据卡；去停顿/ISR/质量筛选原型；SE(3) seam/限幅/RPY 单元测试；控制空间 A/B 首轮结果 |
| W3 | H1 账本/编排 + H4 原语接口 | 94 步快速谓词+进度账本（多帧 hysteresis）；子任务 orchestrator（规则/小 VLM）；SE(3) 恢复原语库与预算；B0/B1/B2/B3 消融开始 |
| W4 | H1 undo/fault + H5 恢复语料准备 | undo/容器移位/夹爪故障场景调试；失败状态库/恢复语料采集协议（若真机/调试资源）；G6 数据管线（EE/joint 双版本） |
| W5 | H2 EE seam/监测 + H5 校准 | seam/超前补偿/夹爪命令-实测监测；动作统计审计；teleop-gap 与 H2 参数联动；EE vs joint 二轮 A/B |
| W6 | H2 接触原语 + H1 联动 | 跟踪误差力代理、withdraw/micro-search/closure probe；8 Hard 接触任务调试；失败触发恢复联动；恢复语料 scaling（若可得） |
| W7 | 整合/G1/G5 消融 | GHOST 缓存/推测与 H1/H2 重试时延压测；N 端口并发隔离；B4–B8 汇总；G3 可选；H3 仅规则确认后 spike |
| W8 | 全量回归/提测 | 32 任务协议回归全绿；100 集消融/统计门禁；官方调试通道抽检；按日级节奏计分提交 |

## 8. 风险登记表 v4（v3 条目保留；新增/修订）

| 风险 | 概率 | 影响 | 缓解 | 残余 |
|---|---|---|---|---|
| EE 帧/RPY/base frame 与预期不符 → SE(3) 原语/遥操作转换系统偏置 | 中-高 | 高 | W1 `(q,ee_pose)` 配对拟合 $X$；RPY/左右手/pivot 验证；残差门禁；超标即停用 EE 原语 | 官方帧可能随 pivot/硬件版本变化 |
| `control_space` 选错且握手后不可切换（joint 稳定 vs EE 泛化/接触权衡） | 中 | 高 | 预注册 100 集 shootout；EE 总体−1pt 容忍+接触/恢复子集判据；保留 joint 回退方案与调试通道二次验证 | 评测现场与调试分布差异 |
| 评测端 EE IK 隐藏延迟/奇异/失败回退，跟踪误差大 | 中 | 中-高 | 观测 EE 跟踪误差/停滞检测；H4 退避/重逼近；必要时退回 joint；轨迹限幅 | 内部控制器不可改 |
| RPY 非欧插值/角度 wrap/gimbal 造成动作尖峰或可信度异常 | 中 | 中 | 内部四元数/SO(3) 切空间；unwrap/wrap 单测；jerk/角速度限幅；审计 | 极端姿态仍可能奇异 |
| 官方遥操作演示字段/频率与假设不符或含大量失败/纠正段 | 中 | 中 | W1/W2 元数据审计；分类处理；保留 raw 与 curated 双份数据；不假设字段 | 公开元数据可能不完整 |
| 无法获得真机/调试遥操作资源采集恢复语料 | 中-高 | 中 | H5 v0 先做离线审计/精选；用基线失败 rollout 构造状态库/公开片段；恢复头降为可选；不虚构收益 | 恢复原语只能规则/仿真验证 |
| 数据精选/重定时伤接触慢段或改变任务语义 | 中 | 中-高 | 阶段/接触标签保护；只改非接触段；100 集消融；统计门禁；保留 raw 回退 | 接触边界标签可能不准 |
| Teleop gap 校准错误/超前补偿引入过冲 | 中 | 中 | 实测端到端相位；小增益 A/B；H2 限幅；按任务分阶段；调试通道先行 | 隐藏低层滤波变化 |
| Delta 内部积分漂移/坐标系混用 | 中 | 中 | 每个 chunk 用最新 obs 重置 $T_0$；SE(3) 单元测试；左右手独立；监控绝对目标连续性 | 接触中重置可能造成微小跳变 |
| 恢复语料分布窄/负迁移，恢复头拖累基座 | 中 | 中 | 留出任务/操作者；小参数头/可选；规则原语优先；不达标即关闭 | 真机失败分布长尾 |
| H1 进度谓词误判/遮挡→误重试、误回滚 | 中 | 高 | 多帧 hysteresis+本体/视觉双证+VLM 低置信复核+调试校准 | 遮挡极端场景 |
| 重试/等待/保持/微搜索动作被 F12 判异常 | 中 | 中-高 | 硬预算（≤3–4 次/≤35s）+平滑非 hold-spam+动作正则审计+调试先行 | 官方阈值不可见 |
| H2 无真实力控，虚拟增刚/接触原语无效 | 中 | 中 | 先做不依赖力控的 seam/回撤探测/微搜索；A/B 无效关闭 | 接触收益低于论文层 |
| 仿真接触/恢复参数不迁移（F19 负结果重演） | 中 | 中 | G4 仅机理/受控对比，不采信 sim 阈值/视觉策略 | 接触原语仍需真机调 |
| 排行榜占位/评测噪声诱发错误迭代 | 中 | 中 | 禁用占位 JSON；用 F18 真实锚点+100 集+统计门禁 | 官方榜单迟发 |
| 官方规则/评分口径/“底座”语义未确认 | 中 | 中 | W1 核实；未确认 H3 不投入；H1 多口径保守回退；遥操作采集先确认合规 | 规则可能中途变化 |
| 8 并发/大模型推理时延不足 | 中 | 高 | backbone 吞吐实测；G1 连续批处理/量化/缓存；必要时选较轻模型 | GPU 资源约束 |

## 9. 本轮最大风险（一句话）

**EE 接口的隐藏语义与帧标定风险**：若官方 `ee_pose_gripper_base` 的帧/RPY 约定、base frame 随 pivot 的行为或评测端 IK 的滞后/限幅与假设不一致，H4 的 SE(3) 原语与遥操作 FK 转换会系统性偏置，而 `control_space` 握手后锁定；因此 W1 必须先用 `(q,ee_pose)` 配对标定并做预注册 joint/ee 调试通道 A/B，达不到残差与胜率门禁就退回 joint 基线。

## 10. 结论

**当前最值得押注：H4「EE-NATIVE：标定后的 SE(3) 末端位姿公共坐标」× H5「TELEOP-SEED：遥操作恢复语料 + teleop-gap 校准」叠加在 H1「LIFELINE：官方 94 步进度账本的恢复式编排」上**。EE 控制把恢复/接触原语、基座策略、观测与遥操作演示统一到一个可计算/可组合的坐标，但动作空间证据是混合的（delta 与 EEF 相对强、joint 偏稳定），所以控制空间必须用 W1 预注册 A/B + 帧标定门禁决定；遥操作既补 H1 最缺的恢复示范，又暴露可量化的 demo-to-deploy 延迟/慢速/修正差，用数据审计/精选/重定时直接改善训练与部署；H2 退为 EE 原生接触/运动使能层，G1/G7 保留并扩展标定/teleop-gap 指标，G4 仅做机理，G5 冻结，H3 在规则确认后才启动 1 周 spike。纪律：不把占位排行榜当真实基线，不采信 sim→real 视觉增益，不在计分评测中做任何遥操作接管，所有大效应先经 100 集基准与调试通道验证再上计分。
<!-- ARTIFACT:END -->
