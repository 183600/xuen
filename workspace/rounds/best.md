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
# UniBot-V1 参赛创新方案 v3 — LIFELINE：恢复式步骤编排 × 接触/运动编译器 × 真实证据驱动的执行栈

> 检索日期：2026-12-22。本方案是灵感循环的 v3 产物，是 v2（GHOST 栈）的**演化**而非重写：v2 的事实基座 F1–F16 保留（F15 按本轮公开任务 JSON 修正），新增 F17–F28；G1–G7 按新证据保留/升格/修剪，新增本轮主轴 H1（LIFELINE）、H2（MOTION/CONTACT 编译器）与条件性 H3（FALL-GUARD）。核心转向：从“把推理时延藏进执行窗口”转向“把进度分转化为成功率 + 对人为撤销/接触失败/硬件异常做恢复”；GHOST 降为执行底座。所有预期收益均为工程估计，以调试通道/100 集基准实测为准。

## 0. 事实基座 v3（F1–F16 保留；F17–F28 为本轮新增或修订，除标注外均于 2026-12-22 检索）

| # | 事实 | 来源 |
|---|---|---|
| F1–F9 | 同 v1：32 任务 / 32000 演示 / 169h；5 类泛化 ×2 次计分、180s/次；排名 = 成功率 > 步骤分 > 提交时间、每日计分时段 + 不计分调试通道；N 台 G1、8765 起 N 连续端口、共享后端须并发 + 状态隔离；观测/动作目录与 metadata 字段；WebSocket+msgpack、图像 JPEG(95, 4:4:4)；数据 LeRobot v3.0；宇树参照 UnifoLM-WMA-0/VLA-0 | v1 产物区 §0 所列来源（官网/手册/GitHub/HF），本轮主体未变；数据集更新至 2026-09-11 |
| F10 | `action_chunk_size = T_a`（int ≥ 1）在 metadata 握手时一次性声明；每次 `get_action` 返回的每个动作数组 shape 必须精确 `(T_a, *per_frame_shape)`、dtype float32；变长 chunk 被协议硬禁 | GitHub `unitreerobotics/unibot_submission` README §3 + `example/example_env.py`（`validate` 逐键校验）https://github.com/unitreerobotics/unibot_submission |
| F11 | chunk 的 T_a 步按序执行完，评测器才再次调用 `get_action` → chunk 内盲执行是协议内定，重查询最小粒度 = T_a 步 | 同上 README §3 |
| F12 | 可信度评估采集：每步响应时延及波动、返回动作的统计规律；建议时延平滑稳定、动作良构无离群、避免不规则交互模式 | 同上 README §6 |
| F13 | `obs_delta_indices` 支持任意非正偏移历史堆叠；`image_resize` 由评测端先缩放再传输；`observation.language` 是标量字符串且偏移必须 `[0]` | 同上 README §2 + `example_env.py` |
| F14 | 评测端按 `get_action` 调用粒度计时；本地 stub 不步进 T_a 次循环，τ_ctrl 无公开数值 | 同上 `run_client.py`；本轮以 F28 推断补先验 |
| F15（修订） | 排行榜/runs 公网仍“Coming Soon”；挑战赛页确认 32 任务/32000/169h；**修正：每任务 scoring steps 现已可由公开 `info.json` 获取**（v2 记录的“公网不可见”已被本轮修正），但评测现场的具体打分容差/时序仍需规则确认 | https://unibot.unitree.com/challenges.html ；https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/tasks_v2/pick_out_battery/info.json?v=2026-07 |
| F16 | 文献锚点：RTC（arXiv 2506.07339，NeurIPS 2025）执行当前 chunk 同时生成下一 chunk，冻结前缀 + inpainting；前提是每控制步可重查询；Diffusion Forcing（arXiv 2407.01392）per-token 噪声/变长时域 | https://arxiv.org/abs/2506.07339 ；https://arxiv.org/abs/2407.01392 |
| **F17** | **官方 32 任务结构**：12 Easy / 12 Medium / 8 Hard；32 任务共 **94 个 score steps**（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个），每步有中文谓词与分值（如 30/30/40、25×4、50/50）；30/32 有人为干扰笔记（`human_1_note`/`human_4_note`），23/32 有 `unseen_object_3`；T31 `pencil_case`、T32 `syring_water` 无 human/unseen 笔记。**至少 8 任务 10 条 human 笔记为“完成后撤销/移除”**：T16（×2）、T17、T14、T10、T24（×2）、T27、T19、T12；容器/支撑移动：T08、T11(h4)、T25(h4)、T29 等。T11(h1)“抓取电池之前动底座”、T25(h4)“放了第一个马上放第二个挪一下底座”语义待核实 | 32 个 `info.json`（示例 https://unibot.unitree.com/tasks_v2/pick_out_battery/info.json?v=2026-07 ；本地归档 `/tmp/opencode/tasks/*.json`、汇总 `/tmp/opencode/tasks_summary.txt`）；挑战赛页 |
| **F18** | **真实公开评测结果（TabTabTab）**：23 Oct 杭州 8 台 G1 并行 4 小时，每任务 10 次 ×180s、5 类泛化；**平均进度 52.1 / 成功率 31.6%**；19/32 任务至少成功一次，13 个只有最佳部分进度；官方 32,000 演示/169h，TabTabTab 记为 33,000（2–11h/任务） | TabTabTab 团队博客（2026-12-18）https://tabtabtab.ai/blog/unibot-challenge |
| **F19** | **TabTabTab 方法与关键数字**：FLUX 3 Action WAM（Black Forest Labs，2026-10 开放权重）+ 子任务提示 + Qwen3.5-9B LoRA orchestrator；orchestrator 选对下一步 **93.7%**，判断步骤完成 **90%**（早期仅 17%，会让机器人保持完成姿态 >1 分钟）；Pi0.5 32 任务：整任务 0.19 progress / 0 of 100 vs 子任务 0.76 / 31 of 100；FLUX 3k 步 ColorArrangement 0.08（整任务）vs 0.50（子任务），最终 32 任务 FLUX 子任务模型在该任务 1.00。**仅真机数据**：sim replay 仿真 ~80% 但真机不迁移，放弃 sim/RL；128k 步训练、81k 提交、21 天/8 卡；100 集基准因 17% 单场景翻转需分辨 ~12pt（6pt 需 400 集） | 同上 |
| **F20** | **TabTabTab 服务/监控经验**：FLUX 规划 32 步≈1s，服务端只下发 16 步，机器人每 0.5s 再请求 → 每 0.5s 给 orchestrator 新观察；实时监控发现右夹爪不跟随命令（SyringeWaterTransfer），报宇树修复后重跑；最终提交 81k/128k 步 | 同上 |
| **F21** | **排行榜数据是占位（caveat）**：页面/runs 仍 Coming Soon；`leaderboard_data.json` 含 8 个模型：MolmoAct2/DexHacker 29.7/39.0、WALL-OSS-0.5/Generalist Robotics 28.5/38.9、DreamZero/World Model Lab 27.9/37.9、Spirit-v1.5/VLAGO 25.9/34.4、DM0 23.5、PI-0.5 22.8、GigaBrain-0 22.6、GR00T N1.5 20.5；但逐任务 `step_score ≈ success_rate × 每模型常数`（精确到 0.01），页面注释称 randomly-generated placeholder，字段 `generated_from: gen_leaderboard.py`。**不得当真实榜单/调参目标**；只保留模型家族路线参考；prompt 的“<30%”与 29.7% 一致是巧合 | https://unibot.unitree.com/leaderboard_data.json ；https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html （2026-12-22 复核） |
| **F22** | **官方 obs/action catalog**：obs 4 路 480×640（左右高位 + 左右腕）；`left/right_arm` 7+7；`left/right_ee_pose_gripper_base` 6+6（xyz+rpy，base frame）；`left/right_gripper` 1+1；`lower_body` 15；`language` 标量。action 控制空间互斥：joint = arms 7+7 + grippers 1+1 + `pivot` 7；ee = EE 6+6 + grippers 1+1 + `pivot` 7。**无 IMU/基座姿态、无 F/T 力/力矩**；`action.pivot` 的 7 维具体语义与双腿可控性待核实 | README §2/§3 + `example_env.py`（2026-12-22 复核） |
| **F23** | **宇树底层运动控制**：`unitreerobotics/unitree_IL_lerobot` 的 `robot_arm_ik.py` 有 G1_29/G1_23 ArmIK，CasADi IK + smooth cost，`WeightedMovingFilter([0.4,0.3,0.2,0.1], length=14)`（29DOF）/length=10（23DOF）；`xr_teleoperate` 有 `weighted_moving_filter.py`；TabTabTab 把它作为机器人平滑控制器参考线索。→ 低通滞后/接触滑移是 H2 的直接物理依据 | GitHub `unitreerobotics/unitree_IL_lerobot`（`robot_arm_ik.py`、`xr_teleoperate/.../weighted_moving_filter.py`，2026-12-21 检索并存档）；TabTabTab 博客附录 C 标题 |
| **F24** | **恢复文献**：RePO-VLA（arXiv 2605.09410，NeurIPS 2026）把成功/恢复/失败轨迹分角色，RAI + PAS-VF + VCR，FRBench，对抗成功 20→75%（真实放大最高 80%）；Backtrack（arXiv 2610.32941）冻结 VLA + 0.48–0.88% 参数失败头，LIBERO-Long 失败率降 19–48%、成功最高 +7.4pp，回退最近轨迹重试；Harness VLA（arXiv 2607.08448）冻结 VLA + 固定解析原语 + 记忆代理，LIBERO-Pro +38.6pp、RoboCasa365 +25.4pp、RoboTwin C2R 58.4%，真实双臂 grasp recovery/目标重定向；ROVE（arXiv 2606.17011，XPENG）用不完美人类干预做 RL 后训练（OVE + advantage-conditioned），真实人形任务出现重试/纠正并完成拧螺丝 | https://arxiv.org/abs/2605.09410 ；https://arxiv.org/abs/2610.32941 ；https://arxiv.org/abs/2607.08448 ；https://arxiv.org/abs/2606.17011 （2026-12-22 核实） |
| **F25** | **运动/接触文献**：SEAM（arXiv 2607.04609，免训练、flow-matching 推理期）在 LIBERO-10/π0.5 上边界 jerk −28%、chunk 过渡不连续 −27%，保持成功率、去噪成本近基线；Boundary Fragility（arXiv 2611.35684）指出失败集中在接触边界与决策分支：延迟造成曲缘滑移、指垫压缩掩盖摩擦；回撤探测/接触重规划把异步完成 41.4→90.6%、峰值背挡力 452.9→183.6 N，jam 恢复 35.0→88.3%；Intent-guided Adaptive Stiffening（arXiv 2610.18386）用指令运动 vs 实现运动的偏差在无力传感下识别阻力，四模式 supervisor 沿 action chunk 方向增刚，真实任务 52→90%、峰值偏轴力 −61%、免重训 | https://arxiv.org/abs/2607.04609 ；https://arxiv.org/abs/2611.35684 ；https://arxiv.org/abs/2610.18386 （2026-12-22 核实） |
| **F26** | **开源基座锚点**：MolmoAct2（arXiv 2605.02881；全开放权重/数据/训练代码，MolmoER 3.3M 样本，7 benchmarks 超 Pi-0.5 等，MolmoThink 自适应深度；项目页 https://allenai.org/blog/molmoact2）；WALL-OSS-0.5（arXiv 2605.30877v2；4B=3B VLM+action，20+ 本体、1M+ 轨迹/epoch，gradient-bridged co-training，零样本真机行为，15 真实任务 60.5% avg progress、较 π0.5 +17.5%）；DreamZero（arXiv 2602.15922；14B 视频扩散 WAM，7Hz 实时闭环，较 VLA 泛化 >2×，10–20min 人类/他机视频相对提升 >42%，30min play data 适配新本体；https://dreamzero0.github.io/）。TabTabTab 实战用 FLUX WAM，Pi0.5 做子任务消融 | 对应 arXiv/项目页（2026-12-22 核实） |
| **F27** | **字面跌倒恢复文献**：VIGOR（arXiv 2602.16511）用 teacher-student 把地形感知恢复目标蒸馏到仅 egocentric depth + 本体策略，统一 fall avoidance/impact mitigation/stand-up，G1 零样本；ROOF（arXiv 2610.42097）G1 在头顶障碍下恢复，7 个真实场景 95/150 次成功；RecoverFormer（arXiv 2604.22911）G1 MuJoCo 100–300N 推动下 100% 恢复，开放地面训练零样本迁移到有墙环境。**但**它们需要深度/全身控制/IMU；UniBot 公开接口只有 4 相机、lower_body 15 维观测、pivot 7 维动作，字面起身可行性待规则确认 | https://arxiv.org/abs/2602.16511 ；https://arxiv.org/abs/2610.42097 ；https://arxiv.org/abs/2604.22911 （2026-12-22 核实） |
| **F28（推断，非官方）** | 由 F20 “32 步≈1s、只下发 16 步、每 0.5s 请求”与数据 30fps（Kinetic Blocks 30fps）反推：TabTabTab 实际 **T_a≈16、τ_ctrl≈33ms（30Hz）**。若动作频率不同则数值变化；必须用调试通道实测（会话内 get_action 间隔 EMA） | 推断，依据 F20/F1–F14；待验证 |

记忆引用（未在本轮重新核实，低风险）：ACT（arXiv 2304.13705）、pi0（arXiv 2410.24164）、vLLM/PagedAttention（arXiv 2309.06180）、CBF-QP 综述（arXiv 1903.11199）、Diffusion Forcing（arXiv 2407.01392）、RTC（arXiv 2506.07339）、FLUX 3 Action（Black Forest Labs，2026-10）。

## 1. 需求洞察与失败分类 v3

### 1.1 三类利益方 → 设计原则

| 利益方 | 真实需求 | 对本方案的约束 |
|---|---|---|
| 赛事方/评测 | 可信、可复现、时延平滑、动作良构、人机安全；排名看成功率再步骤分 | 不破坏协议 shape/T_a；遵守 F12 动作统计规律；重试/等待不能变成 hold-spam；保留可控回退 |
| 参赛团队 | 低方差迭代；公开数据/规则可用；算力有限（TabTabTab 21 天/8 卡；100 集才能分辨 12pt） | 模型无关外壳，不重训大基座；只用真机数据做策略；先做调试通道 A/B 与 100 集基准再计分 |
| 终端用户/部署 | 最后一公里完成率；人为干扰/硬件异常下可恢复；不撞飞/不摔物 | 进度账本 + 回滚重试 + 接触/运动安全壳 + 清晰故障上报 |

**关键洞察**：真实公开锚点（TabTabTab 31.6%/52.1）不是“平均成功率 30%”这么简单，而是“成功 31.6% 的同时失败回合平均仍有 ~30 进度”。也就是大量回合已经做对了一部分，却在**最后一公里接触失败、人为撤销、卡滞/硬件异常**上丢掉了成功与剩余步骤分。相比继续压 p50 推理时延，恢复这 20.5 个进度差的 ROI 更高。

### 1.2 进度—成功率差的定量空间

- 由 F18：平均进度 52.1、成功率 31.6%；若成功回合进度≈100，则失败回合平均进度 `(52.1 − 31.6)/(1 − 0.316) ≈ 30.0`（0–100 分制）。
- 可恢复失败比例 `r_fail`（人为撤销/最后一步失败/接触卡滞/可重试）与恢复成功率 `r_rec` 给出 `ΔSuccess ≈ (1 − 0.316) · r_fail · r_rec`。假设 r_fail / r_rec 的保守/基准/乐观情形：

| 情形 | r_fail | r_rec | ΔSuccess | 说明 |
|---|---|---|---|---|
| 保守 | 10% | 30% | **+2.1pp** | 仅少量明确可恢复失败 |
| 基准 | 20% | 50% | **+6.8pp** | 8 个 undo 任务 + 最后一步失败中的一部分 |
| 乐观 | 30% | 60% | **+12.3pp** | 需要可靠进度检测 + 稳定重试 + 预算控制 |

- 步骤分即使不转化为成功也能回收：被撤销步骤重做、失败回合做满前面的步骤、少丢已完成步骤。估计额外 **+3~20 进度分**（随恢复覆盖度变化）。
- 180s 约束：若每次恢复平均 5–15s，最多 3–4 次/回合、总恢复预算 ≤35s（按可行性调整），避免为尾巴耗尽时间；H2 的接触微原语单次控制在 1–2s。
- 评测统计：17% 单场景翻转；100 集分辨 ~12pt、400 集分辨 ~6pt（TabTabTab）。所以早期只追“大效应”（恢复/子任务提示），小改动不在 20 集噪声里下结论。

### 1.3 失败分类 v3（每条对应模块）

| 类别 | 证据 | 主模块 |
|---|---|---|
| A. 最后一步接触/插入/对齐失败（免手提插头/网线、拉链、开锁、拧盖、针筒、耳机收纳等） | 8 个 Hard 任务；F25 的接触边界、延迟滑移、卡滞、阻力证据；TabTabTab 13/32 任务只有部分进度 | H2（+H1 触发重试） |
| B. 人为撤销/容器移位（undo 笔记 10 条/8 任务；移架/移盒/移底座） | F17；F18 的 human 轴 | H1 回归检测 + 重做/重新定位 |
| C. 静默停滞/完成判定失败/保持姿态 | F19 早期 orchestrator 仅 17% 判断完成，机器人保持完成姿态 >1 分钟；F18 失败回合仍有 30 进度 | H1 进度账本 + 停滞检测 + 异步 VLM |
| D. Chunk 边界不连续/低通滞后/接触振荡 | F23 的加权移动滤波/IK；F25 SEAM/Boundary Fragility | H2 seam 编译 + 滞后补偿 |
| E. 硬件静默故障（夹爪不跟随） | F20 右夹爪事故；TabTabTab 靠人工监控发现 | H1 检测 + G7 监控/上报/切臂 |
| F. 机器人底座受扰/字面跌倒 | F17 的 T11/T25 “底座”语义未定；F22 无 IMU/深度；F27 需全身控制 | H3 条件性；先并入 H2 安全壳/重定位 |
| G. 评测方差/噪声/选点错误 | F19 17% 翻转、100 集基准；checkpoint 需闭环选 | G7 100 集基准 + 监控 + 调试通道 |

## 2. 创新点清单 v3（G1–G7 修订 + H1–H3 新增）

> 映射：G1←v2 G1（保留，降为底座）；G2←v2 G2（合并/简化）；G3←v2 G3（保留可选）；G4←v2 G4（降级重定义）；G5←v2 G5（冻结）；G6←v2 G6（升格）；G7←v2 G7（升格）；H1/H2/H3 为新增。预期收益为工程估计，须以 §5 消融为准。

| ID | 名称 | 变化 | 核心依据 | 预期收益 | 资源 |
|---|---|---|---|---|---|
| G1 | GHOST 推测执行/缓存栈 | 保留，降为执行底座 | F10/F11/F12/F20/F28；TabTabTab 32/16/0.5s 缓存实证 | p50 时延/动作步速率提升，支撑 H1/H2 重试；+1~2pt 可信度/稳定性 | 2 卡推理，1–2 人周 |
| G2 | 人手 yield + 简化安全过滤 | 合并进 H1/H2，不再独立 CBF 主线 | F17 人为干扰；F12 时延/动作正则 | 防撞飞/防掉物，安全 +1~2pt | 1 人周 |
| G3 | 视觉前瞻/进度验证底座 | 保留可选，服务 H1 | F26 WAM 证据；F19 orchestrator 视觉判步骤 | 进度/回归判定更准；+0~2pt | 1 人周 + 1 卡 |
| G4 | 接触/恢复 sim gym | 降级重定义（不训练视觉策略） | F19 sim 不迁移；F25 接触机理需受控实验 | 给 H2/H3 参数与回归；不承诺真机增益 | 1 人 × 1 周，少量 GPU |
| G5 | 类别级资产库 | 冻结/后置 | F18 真机数据已足够；投入产出低 | 0（释放资源） | 0 |
| G6 | 子任务/恢复感知训练 | 升格（真机数据 + 共享子任务词表） | F17 94 步；F19 Pi0.5 32 任务 0.19→0.76 progress、0/100→31/100；F24 RePO/ROVE | +2~5pt（取决于 backbone） | 可选 8 卡真机微调 |
| G7 | 100 集评测 + 舰队监控 | 升格 | F19 17% 翻转/100 集；F20 夹爪事故 | 决策可信度/故障止损；复利 | 调试通道 + 监控开发 |
| **H1** | **LIFELINE 进度账本 + 恢复式编排** | **新增，本轮押注主轴** | F17 undo 笔记；F18 20.5 进度差；F19 orchestrator 93.7%/90%；F24 | 成功率 +2~7pp、步骤分 +3~12pt | 2–3 人 × 3–4 周，1 卡 |
| **H2** | **MOTION/CONTACT 编译器** | **新增，物理使能层** | F23 滤波/IK；F25；8 Hard 接触任务；F20 夹爪 | 接触子集 +2~5pt，总体 +1~3pt | 1–2 人 × 3 周，调试机时 |
| **H3** | **FALL-GUARD 字面防跌倒** | **新增，条件性低优先** | F22/F27；F17 “底座”疑点 | 尾部风险降低；若无规则/接口则投入≈0 | 1 周 spike |

### G1–G7 修订要点（不重写）

- **G1 GHOST**：保留推测执行/连续批处理/量化/CUDA graph，但默认对齐 TabTabTab 式 **plan cache**（32 步规划、16 步下发、0.5s 重询；F28 仅推断，先实测 τ_ctrl/T_a）。当 T_a 取 16 时缓存/预取比“压到 T_a=2–4”更现实；当接触段需要小 T_a 时 GHOST 负责隐藏重查询时延。p50 时延与动作统计审计纳入 G7。底层校验门/保守阈值保留，但不再把它当主创新。
- **G2 安全层**：把 v2 的逐 waypoint CBF-QP 主路径砍成“仅高风险时启用”的轻量工作空间/速度限制 + 人手检测 yield；释放出来的复杂度给 H1/H2。yield 逻辑：人手进入目标邻域 → 夹爪微张/停止逼近，等待 k 帧清空再续；重试属于 H1 预算。
- **G3 视觉前瞻**：作为 H1 可选的进度/回归验证器（子目标帧预测 vs 实际帧、物体状态变化），或辅助夹爪/异常检测；不再做 k 候选 WM 重排。可复用 FLUX/DreamZero 级 WAM 或小型视频预测器；延迟在异步/块间窗口跑。
- **G4 sim gym**：只做接触/运动/恢复原语受控实验：chunk seam jerk/滑移、回撤探测/微螺旋参数、人手撤销/容器移位场景、H3 条件性跌倒；明确不把仿真视觉策略迁移当作主路径（F19 负结果）。若能拿到 G1 MuJoCo/Isaac 模型，可复现 F23 滤波与 F27 恢复动作。
- **G5 资产库**：冻结。真机 32k 演示 + 33k teleop（F18）覆盖物体与任务；类级生成资产对 UniBot 32 任务帮助有限，且会挤占数据/评测时间。
- **G6 子任务/恢复感知训练**：用 F17 的 94 步构建跨任务共享词表（pick/open/place/close/zip/screw/pour/hang/stack 等），对基座（MolmoAct2/WALL-OSS/FLUX/π0.5）做真机数据微调；可选在真实失败/人为撤销/调试通道纠正后缀上按 RePO（恢复感知初始化/PAS-VF）或 ROVE（不完美干预 RL/优势条件）训练恢复价值头/小恢复头（Backtrack 式 0.48–0.88% 参数头）。注意真机 21 天/8 卡成本（F19），v0 不做大训练，把 G6 当“如果 backbone 有算力再开”的加分项。
- **G7 100 集评测/舰队监控**：建立本地 100 集基准（优先 8 Hard + undo 类 + 接触任务；全 32 任务用官方调试通道抽检），记录成功率/进度/恢复转化/停滞时长/夹爪命令-实际偏差/时延 p50/p99/动作正则；checkpoint 按闭环而非 val loss 选（F19）；实时监控夹爪等硬件异常，异常时标记/上报/换臂/重跑。17% 翻转与 12pt/400 集统计写进门禁。

### H1 LIFELINE：带官方步骤进度账本的恢复式子任务编排（本轮押注主轴）

- **动机**：F17 的 94 步给每个任务 2–5 个显式谓词；F18 的 20.5 进度分差说明失败回合平均还有 ~30 分可挽回；8 个任务的 10 条 human 笔记直接撤销进度；F19 的 93.7% 下一步选择/90% 完成判定证明“子任务编排”有效，但 Top 团队没有专门做“进度倒退检测 + 回滚/重试 + 预算调度”，且其早期 17% 完成判定会造成 >1 分钟保持姿态。LIFELINE 就是补上“执行后的恢复闭环”。
- **差异**：对比 RePO-VLA（把恢复训进策略权重，需要大量恢复数据/训练；我们做模型无关外壳 + 可在线纠正）、Backtrack（冻结 VLA 失败头 + 回退轨迹；我们在任务级步骤账本 + 官方谓词 + 子任务重编排 + 预算）、Harness VLA（冻结 VLA + 固定解析原语，无官方步骤分/人为撤销专攻）、ROVE（人类干预 RL；我们利用真实调试干预与撤销轨迹做数据，不要求评测中出现接管）、TabTabTab（orchestrator 选步/判完成；我们不替代它，而是增加 regression/stall/fault 状态与回滚重试）。
- **核心设计**：
  1. **Step Schema**：由官方 `info.json` 的 `score_steps`（94 步）建立每任务状态机 `step_j = (谓词 P_j, 权重 w_j, 子任务提示 p_j, 恢复原语集 R_j)`；谓词用快速视觉检查 + 本体（物体是否在盒子/拉链开合/盖子状态/夹爪与位置）实现，VLM 只做低频/低置信复核。
  2. **Progress Ledger**：维护 `current_step`、`done[]`、`attempts[]`、`last_progress_ts`、`confidence`；在每个 chunk 边界更新，输出 `progress`/`regressed`/`stalled`/`external_undo`/`hardware_fault`。多帧 hysteresis（如连续 2–3 帧）避免遮挡误判。
  3. **Orchestrator**：选择/重选择子任务提示（可复用 Qwen3.5-9B LoRA 或更小 VLM/规则；v0 先规则 + 视觉）；将内部子任务提示传给基座策略（协议层 language 不变，只改 wrapper 内部输入）。步骤完成后推进；检测到倒退则回滚到被破坏步骤或最近安全步骤。
  4. **Recovery Primitives**：重逼近/重抓、放下重放、退避后重试、换臂重抓、重新定位容器、重新提示子任务；“安全回退”姿态。恢复时优先用基座模型的当前状态而非从头重放；每次重试记录来源/耗时/结果，供 G6 训练小失败/进度头。
  5. **Budget Scheduler**：按 180s 上限分配；最大重试次数（如 3–4 次）与累计恢复时长（如 ≤35s）；若恢复预算耗尽或连续无进展，退回基座正常执行/优雅结束，避免把时间浪费在低概率恢复上；可优先高权重步骤（30/30/40 等）但不得违背官方顺序/谓词定义。
  6. **Human Undo 处理**：检测到人手/物体回到旧位置或已完成谓词失效 → 先 yield（H2/G2）等手离开，再按当前状态重做被撤销步骤；不要机械“从头再来”。
  7. **Hardware Fault**：夹爪命令-实际偏差/关节卡死持续 k 帧 → 标记故障；能换臂则换，不能则记录并优雅停止/上报（模仿 TabTabTab 监控但自动化）。
- **可行性**：高-中。v0 不需要训练：公开 94 步 + 规则/视觉谓词 + 现有基座即可；VLM 异步在 0.5s 窗口跑或每 k 个 chunk 跑；1 张推理卡可承载；如 T_a=16/0.5s，orchestrator 正合 Top 团队节奏。主要难点是步骤谓词的遮挡鲁棒性与误触发控制，可通过多帧 hysteresis + VLM 复核 + 调试通道校准。
- **资源**：2–3 人 × 3–4 周；1 卡 VLM 监控；少量调试机时；G6 可选真机微调（若开，8 卡级）。
- **落地步骤**：① 建 94 步 schema + 谓词/提示词表（W1）；② 进度账本 + 快速视觉/本体谓词 + 异步 VLM 验证（W2）；③ 子任务 orchestrator + 回滚/重试原语（W3）；④ 预算调度 + undo/fault 场景 + 参与 H2（W4）；⑤ 100 集消融与调试通道校准（W5+）。
- **风险与缓解**：误判导致无谓重试 → 保守阈值/多帧 + 硬预算 + 收益门控；动作重复/等待被可信度判异常 → 重试有界、保持短、审核动作统计、调试通道先探；VLM 延迟 → 只异步/低频、关键路径用轻量谓词；子任务提示不被基座接受 → 先选支持 prompt 的 backbone 或 G6 微调；人为干扰反复 → yield + 当前状态重规划；官方评分口径不明 → 用调试通道验证步骤分累计规则。
- **预期收益**：按 §1.2，基准情形成功率 +5~7pp、乐观 +10pp 以上（有不确定性）；步骤分 +5~15pt（回收被撤销/半成品进度）；同时降低 C 类停滞时长。关键是**模型无关**：可以在调试通道直接叠加到任一 backbone 上做 A/B。

### H2 MOTION/CONTACT 编译器：固定 T_a 下的运动与接触执行层（H1 的物理使能层）

- **动机**：F22 无 F/T；F23 低层 IK/加权滤波有相位滞后；F25 显示边界不连续/接触滑移/卡滞是主因，且免训练/无传感方法可大幅提升（SEAM 边界 jerk −28%；Boundary Fragility 异步完成 41.4→90.6%、jam 恢复 35→88.3%；Adaptive Stiffening 52→90%）；8 个 Hard 任务多为插拔/拉链/开锁/拧盖/针筒/耳机等接触密集操作；F20 夹爪不跟随故障。
- **差异**：SEAM 需要改 flow-matching 去噪过程；我们是黑盒协议 wrapper，只能在输出 chunk 上做 seam 混合/限幅/重定时，不改 shape/T_a。Boundary Fragility 侧重训练/后训练与接触重规划研究；我们把它转为在线可执行原语与失败检测。Adaptive Stiffening 需要底层 residual stiffness 层；UniBot 只暴露位置/姿态目标，我们只能做**目标超前（lead）/回撤探测/微搜索/夹爪开合探测**等位置域代理，需实验验证力度是否足够；若底层控制器不可调，则退化为纯运动学/重试策略。
- **核心设计**：
  1. **Seam Compiler**：对每个 chunk 与前一个 chunk 的尾段做速度/位置连续混合（3–5 步），限制 jerk/速度/加速度，保持 T_a、shape、dtype；考虑 F23 低通滤波的相位滞后，做小幅超前/速度前馈补偿；避免高频抖动/动作统计异常。
  2. **Tracking-Error 力代理（无力传感）**：比较上一条 chunk 指令的 EE/关节/夹爪轨迹与当前 obs 实测轨迹（`left/right_ee_pose_gripper_base`、关节、gripper）；跟踪误差方向/幅值 + 进度停滞 → 判定接触阻力/卡滞/滑移；方向从 action chunk 读取出（Adaptive Stiffening 的 intent 思路）。
  3. **接触微原语**：`withdraw_reprobe`（回撤探测再插）、`micro_search`（小螺旋/正交抖动）、`press_settle`（按压-停-再推进）、`gripper_closure_probe`（闭合并微撤检查是否夹住，Boundary Fragility 的 closure withdrawal 思路）、`re_grasp`；按任务类型与 H1 的 step/phase 触发；单次 1–2s，受预算限制。
  4. **虚拟增刚/目标超前**：在阻力方向沿 intent 将目标位置小幅超前（在关节/速度限幅内），或增大目标误差的持续几帧；效果强依赖低层 PD/IK/滤波，先 A/B，默认只在已知接触阶段小幅度启用；不臆造不可用的力矩接口。
  5. **夹爪异常监测**：持续比较 gripper 指令 vs 观测开度；若长期不跟随/完全不动 → 硬件故障标记（H1/G7），可换另一臂或降级；F20 的真实事故。
  6. **安全壳**：关节/速度/工作空间限幅、桌面/障碍盒、基于高位相机的碰撞/越界检查、与人手检测联动的 yield；高风险时才用轻量 QP/速度重定向；同时防“碰倒/撞飞”物体（避免对象级灾难，不承诺字面全身跌倒恢复）。
- **可行性**：中。seam 编译/限幅/跟踪误差/微搜索/夹爪监测都可在 CPU 上以 <几毫秒/chunk 实现，无需重训；难点是虚拟增刚是否被底层控制器兑现、接触阶段标签与阈值；先在 sim gym（G4）与调试通道 A/B，再上计分。EE vs joint 控制空间需 A/B：EE 便于笛卡尔回撤/微搜索；joint 继承宇树 IK/滤波但可能滞后；`action.pivot` 语义先核实，不贸然使用。
- **资源**：1–2 人 × 3 周；CPU 监控；调试机时；可复用 G4 sim gym。
- **落地步骤**：① 从 33k 真机数据离线测 chunk seam 统计/跟踪误差分布、低层滤波响应；② 实现 seam 编译 + 限幅 + 夹爪监测；③ tracking-error 阻力检测与 withdraw/micro-search 原语；④ 接触任务调试 A/B（EE vs joint、T_a 扫描）；⑤ 与 H1 联动（失败/卡滞触发 H2 原语）；⑥ 记录动作正则/时延开销。
- **风险与缓解**：位置域虚拟增刚可能无效或被低层吃掉 → 先从无需力控的 seam/回撤探测/微搜索做起，A/B 无效则关闭；误触发微搜索耗时 → 预算 + 只在接触步骤/进展停滞时；微搜索扰动物体 → 小幅度并避障；动作统计异常 → 平滑/限幅/审计；sim 参数不迁移 → 只用 sim 做机理，阈值在真机调。
- **预期收益**：8 个 Hard/接触密集任务成功率 +2~5pp，总体 +1~3pp；减少卡滞时间、提升步骤分；夹爪故障可被快速标记避免整批污染。

### H3 FALL-GUARD：字面防跌倒/受扰安全壳（条件性低优先）

- **动机与证据**：灵感词“跌倒恢复”的字面义；F17 的“动底座”疑点；F27 显示 G1 字面恢复在完整感知/全身控制下可行（VIGOR/ROOF/RecoverFormer），但 F22 公开接口无 IMU/基座姿态/深度、且 action 只暴露双臂 + gripper + pivot[7]，能否控制双腿/起身未知；规则文档仍不可读。
- **门槛与设计**：W1 先核实规则与调试机：①“底座”是否指机器人底座、评测是否会推动/倾倒机器人；② 跌倒是否计失败；③ `action.pivot[7]` 与 `lower_body[15]` 的语义、双腿可控性；④ 是否允许全身/底座动作。
  - 若底座固定/不会倒：H3 合并为 H2 的“防倾倒/防碰撞安全壳”+ 视觉重定位（相机/基座被碰后重新标定/重检测目标），投入 1 周内，不单列。
  - 若确实可能受推/跌倒且 pivot/legs 可控：只做 1 周 spike：基于 F27 思路的轻量恢复/支撑策略或低刚度顺应+重定位，先在 G4 sim 验证；仍不作为主押注，因为数据/接口/规则不确定且目标用户更关心桌面完成率。
- **资源**：默认 1 周调研/安全壳；仅规则确认后追加 1–2 周 spike。
- **预期收益**：主要是尾部风险规避与规则合规；不进入基准收益表。

## 3. 系统总架构 v3

```
评测器 (N 台 G1, 8765..8765+N-1; 每 T_a 步调用一次)
   │ obs（4 相机 + 本体 + 语言；无 IMU/力）                 ▲ action chunk（固定 T_a）
   ▼                                                        │
[端口层 ×N：会话/状态隔离 + GHOST 缓存/推测底座 G1]─────────┘
   │
   ▼
[H1 LIFELINE]
   ├─ 进度账本 ProgressLedger（94 官方步骤 → 谓词/权重/提示；快速视觉+本体；VLM 异步复核）
   ├─ 子任务 Orchestrator（推进/回滚/重选择；内部 prompt_override，协议 language 不变）
   ├─ 恢复控制器 RecoveryController（重抓/重放/退避/换臂/重定位/重新提示；重试预算 ≤N 次/≤35s）
   ├─ 异常检测：regressed（人为撤销/掉落）/ stalled / hardware_fault（夹爪/关节）
   └─ 180s BudgetScheduler（按时长/收益/重试上限决策；耗尽则优雅回退）
   │ 内部子任务提示
   ▼
[基座策略（模型无关，真机数据微调 G6）]  MolmoAct2 / WALL-OSS-0.5 / FLUX 3 Action / π0.5 / UniFoLM
   │ action chunk（固定 T_a，shape/dtype 合规）
   ▼
[H2 MOTION/CONTACT 编译器]
   ├─ SeamCompiler（前后 chunk 速度/位置连续、jerk/速度限幅、超前补偿）
   ├─ TrackingError 力代理（指令 vs 实测 EE/关节/夹爪 → 阻力/卡滞/不可跟随）
   ├─ 接触微原语（withdraw/reprobe、micro-search、press-settle、closure probe、re-grasp）
   ├─ 夹爪/硬件异常监测 + 安全壳（关节/工作空间/障碍/人手 yield；必要时轻量 QP）
   └─ 输出合法 (T_a,*) float32 chunk；不改动作键
   │
   ▼
[G7 舰队评测/监控闭环]
   ├─ 本地 100 集基准（Hard+undo+接触子集）+ 官方调试通道全 32 任务抽检
   ├─ 指标：成功率/步骤分/恢复转化率/undo 挽回率/停滞时长/p50-p99 时延/动作统计/夹爪偏差
   └─ 失败矩阵 → H1 谓词/原语权重、G6 数据选择、G1 性能调参、H2 阈值
离线侧：
[G4 接触/恢复 sim gym] 仅接触/运动/原语/H3 机理与回归，不做视觉策略 sim 迁移
[G6 真机数据 + 94 步子任务词表微调 + 可选恢复头/RePO/ROVE 数据]
[G3 可选 WAM/视频前瞻：异步进度/回归验证器]
[H3 条件性 FALL-GUARD spike]
```

## 4. 关键伪代码

### P1 LIFELINE 主循环（H1；模型无关 wrapper）

```python
# 协议仍只暴露 get_action(obs)->固定 T_a chunk；subtask prompt 仅在 wrapper 内部使用
class LifelinePolicy:
    def reset(self):
        self.ledger = ProgressLedger(STEP_SCHEMA[self.task])       # 94 官方步骤
        self.recovery = RecoveryController(max_retries=3, max_retry_s=35)
        self.budget = BudgetScheduler(episode_s=180)

    def get_action(self, obs):
        st = self.ledger.update(obs)        # done / regressed / stalled / external / fault
        if st.needs_recovery():
            plan = self.recovery.choose(st, obs)
            if plan and self.budget.allow(plan):
                prompt = STEP_SCHEMA[self.task][st.target].prompt
                chunk = self._emit(obs, prompt, mode=plan.mode, plan=plan)
                self.ledger.mark_recovery(st, plan)
                return chunk
            # 预算耗尽/无恢复方案：走正常基座，或优雅结束（不得违规）
        if self.ledger.current_done():
            self.ledger.advance()
        step = STEP_SCHEMA[self.task][self.ledger.current]
        return self._emit(obs, step.prompt, mode="nominal", plan=None)

    def _emit(self, obs, prompt, mode, plan):
        chunk = BASE_MODEL(obs, prompt_override=prompt)   # MolmoAct2/WALL-OSS/FLUX/π0.5...
        chunk = MOTION.compile(chunk, obs, mode=mode, plan=plan)  # 只改内容，不改shape
        return chunk
```

### P2 进度账本与回归/停滞/故障检测（H1）

```python
class ProgressLedger:
    def update(self, obs):
        # 1) 快速视觉/本体谓词（物体在目标/盖子/拉链/电池/夹爪持有等）
        for i in range(self.current, self.n_steps):
            ok = self.predicates[i](obs)          # 仅示意；实际为视觉+本体规则
            self.hit[i] = self.hit[i] + 1 if ok else 0
            if self.hit[i] >= K_ON:
                self.done[i] = True
            if self.done[i] and self.hit_miss[i] >= K_OFF:
                return State(regressed=True, target=i)    # 人为撤销/掉落/被拿走
        # 2) 可选：VLM/视频前瞻异步复核低置信谓词；不阻塞关键路径
        # 3) 停滞: 当前步长时间无进度增量
        if now() - self.last_progress_ts > T_STALL:
            return State(stalled=True, target=self.current)
        # 4) 硬件异常: 夹爪/关节命令 vs 实际持续偏离
        if self.gripper_diverged(obs) or self.joint_stuck(obs):
            return State(fault=True, target=self.current)
        return State(current=self.current)
```

### P3 运动/接触编译器（H2；固定 T_a，仅改 chunk 数值）

```python
def compile(chunk, obs, mode, plan):
    c = seam_blend(chunk, prev_tail)              # 3-5 步速度/位置连续，保留 T_a
    c = jerk_velocity_limit(c, J_MAX, V_MAX)      # 抑制边界抖动/滤波滞后（可加超前补偿）
    err = realized_minus_commanded(obs)           # EE/关节/夹爪跟踪偏差（无力传感代理）
    intent = dominant_motion_dir(chunk)           # 从 action chunk 读取意图方向
    if is_contact_phase(obs, plan) and norm(err) > TH_TRACK:
        if mode == "insert": c = withdraw_reprobe(c, intent)
        elif mode == "jam":  c = micro_search(c, intent)
        elif mode == "push": c = lead_along_intent(c, intent)  # 位置域“虚拟增刚”，需A/B
    c = gripper_probe_if_needed(c, obs)           # 闭合并微撤探测是否夹住（按任务）
    c = safety_envelope(c, obs)                   # 关节/工作空间/桌面/障碍/人手 yield
    return c                                      # 仍为合法 (T_a,*) float32，不改键
```

### P4 恢复原语选择与预算（H1/H2 联动，示意）

```python
def choose(self, st, obs):
    if st.fault:
        return Plan("flag_fault_switch_arm_or_stop", target=st.target, t=2.0)
    if st.regressed:
        # 先等手离开/物体稳定，再按当前状态重做被撤销步骤
        return Plan("recover_regressed", target=st.target, t=8.0,
                    steps=["yield_wait", "relocalize", "re_prompt", "re_grasp_or_re_place"])
    if st.stalled:
        return Plan("retry_stalled", target=st.target, t=6.0,
                    steps=["safe_retreat", "withdraw_reprobe_or_micro_search", "re_prompt"])
    return None
```

## 5. 评测与实验设计 v3

- **离线数据/谓词基准（0 真机）**：用 33k 真机演示（F18）抽样标注 94 步的完成帧/状态，测快速谓词 P/R/延迟；用 VLM 伪标 + 人工小样本校验；模拟人为撤销（在仿真 gym 或重放+移物）测 regression 检测的误报/漏报；测 chunk seam 统计、跟踪误差分布、夹爪命令-实际偏差。
- **G4 接触/恢复 sim gym**：仅做机理与参数：seam 混合/jerk 限幅对滑移影响、withdraw_reprobe/micro_search 成功率与耗时、tracking-error 阈值、H3 条件性跌倒；**不**把仿真视觉策略分数当真实迁移证据（F19）。
- **真机/调试通道顺序**：① 基线：选定 1 个开源 backbone（优先 MolmoAct2 / WALL-OSS-0.5 / FLUX / π0.5，按调试通道吞吐/成功/progress 选；先测 8 并发时延）；②EE vs joint 与 T_a∈{4,8,16} 小范围 A/B；③G6 子任务提示微调 vs 原任务提示；④LIFELINE 子任务 orchestrator（无重试）→ ⑤+LIFELINE 回滚/重试/undo/fault → ⑥+H2 seam/微原语 → ⑦+G1 cache/推测；⑧H3（仅规则确认后）。
- **测试场景优先级**：8 Hard + 10 条 undo 笔记相关任务 + 夹爪/拉链/插拔接触任务；每配置先在优先子集上做 100 集级基准（至少 ~100 集以跨过 12pt 分辨率门槛；小效应需更大样本，先只追大效应），再用官方调试通道全 32 任务抽检；最后按计分节奏提交。
- **指标表**：成功率、平均进度（官方步骤分）、失败回合进度、undo 挽回率、恢复转化率、平均完成时间、停滞/保持时长、每次恢复耗时/次数、夹爪故障检测率、p50/p99 时延、动作统计异常率、spec 违规数、N 端口并发隔离。
- **消融阶梯**：
  - B0：开源 backbone（原任务提示）
  - B1：+G6 子任务提示（真机微调/提示词表）
  - B2：+H1 子任务 orchestrator（无回滚）
  - B3：+H1 回归/停滞/故障检测 + 回滚重试 + 预算
  - B4：+H2 seam 编译/夹爪监测
  - B5：+H2 接触微原语/跟踪误差代理
  - B6：+G1 缓存/推测执行（时延/稳定性）
  - B7：+H3（若规则允许）
  每级报上述指标；核心假设：B3 在 undo/部分进度任务上带来最大跃升，B4/B5 在 Hard 接触任务上补最后一步。
- **统计纪律**：配对/同任务随机顺序；报告 bootstrap CI；以 100 集基准为先验，不因 20 集小波动改方案；17% 翻转/官方 10 次×180s 的方差纳入决策（F19）。
- **协议与可信度回归**：`run_server + run_client` 全绿；每键 shape/dtype/token 校验；N 并发×180s×32 任务压测；动作统计审计（重试/等待/保持比例、离群、抖动）；确保 H1/H2 不触发 F12 异常模式；调试通道观察官方反馈。
- **数据/合规**：只用公开 33k 真机数据做基座微调；恢复/纠正数据优先来自调试通道/自建数据，不假设仿真视觉策略迁移；保留每 episode 日志用于审计与失败矩阵。

## 6. 路线图（8 周 v3）

| 周 | 目标 | 关键产出 |
|---|---|---|
| W1 | 规则/接口/基线 | 核实 ruling（底座/跌倒/pivot/评分容差）；抓 94 步 schema；选开源 backbone + 8 并发吞吐测试；搭 100 集评测/监控雏形；实测 τ_ctrl/T_a（F28） |
| W2 | H1 账本 v0 | 快速视觉/本体步骤谓词 + 进度账本 + 多帧 hysteresis；离线 P/R/延迟报告；子任务提示词表 |
| W3 | H1 编排/恢复 v0 | 子任务 orchestrator（规则/小 VLM；可选 Qwen LoRA）+ 回归/停滞/故障检测 + 重抓/重放/重试原语 + 预算 |
| W4 | H1 undo/fault + G6 | 人为撤销/容器移位/夹爪故障场景调试；真机数据子任务微调（若算力允许）；100 集 B0/B1/B2/B3 消融开始 |
| W5 | H2 seam/monitor | seam 混合/限幅/滞后补偿；夹爪命令-实际监测；EE vs joint A/B；动作统计审计 |
| W6 | H2 接触原语 | tracking-error 力代理、withdraw/micro-search/closure probe；8 Hard 接触任务调试；与 H1 失败触发联动 |
| W7 | 整合与 G1 | GHOST 缓存/推测 + H1/H2 重试时延压测；N 端口并发/隔离；可选 G3 WAM 验证器；H3 仅当规则确认后 spike |
| W8 | 全量回归/提测 | 32 任务协议回归全绿；100 集消融汇总；官方调试通道抽检；按日级节奏计分提交 |

## 7. 风险登记表 v3（v1/v2 条目保留；新增/修订如下）

| 风险 | 概率 | 影响 | 缓解 | 残余 |
|---|---|---|---|---|
| H1 进度谓词误判/遮挡 → 误重试、误回滚 | 中 | 高 | 多帧 hysteresis + 本体/视觉双证据 + VLM 低置信复核 + 调试通道校准 | 遮挡极端场景仍可能误判 |
| 重试/等待/保持动作被 F12 动作统计可信度判异常 | 中 | 中-高 | 硬预算（≤3–4 次/≤35s）+ 平滑重试非 hold-spam + 动作正则审计 + 调试通道先行观察 | 官方阈值不可见 |
| 180s 预算被恢复耗尽 | 中 | 中 | BudgetScheduler + 收益/耗时门控 + 无进展即回退基座 | 个别长任务需按任务调预算 |
| 子任务提示/内部 prompt_override 在所选 backbone 上收益小 | 中 | 中 | 先做 backbone 选型与 B0/B1 A/B；必要时 G6 微调；参考 F19 Pi0.5/FLUX 证据 | 不同 backbone 方差 |
| H2 无真实力控，虚拟增刚/接触原语无效 | 中 | 中 | 先做位置域无需力控的 seam/回撤探测/微搜索；A/B 无效关闭；不声称力控 | 接触任务收益低于论文层 |
| 低层 IK/滤波参数与开源代码不一致 | 中 | 中 | 调试通道测响应/延迟/滞后；用实测校正 seam/超前；不硬编码 | 平台内部实现变化 |
| 夹爪/硬件故障未被检测或误报 | 低-中 | 中 | 命令-实际持续偏差检测 + 换臂/上报 + 调试通道日志 | 机械故障仍可能突然发生 |
| 仿真接触/恢复参数不迁移（F19 负结果重演） | 中 | 中 | G4 仅用于机理/受控对比，不训练视觉策略、不直接采信 sim 阈值 | 接触原语仍需真机调 |
| 排行榜占位/评测噪声诱发错误迭代 | 中 | 中 | 禁用占位 JSON 做调参；用真实 TabTabTab 锚点 + 100 集基准 + 统计门禁 | 官方榜单迟迟不发布 |
| 官方规则/“底座”语义未确认 → H3 方向错误或违规 | 中 | 中 | W1 先核实；未确认 H3 不投入；H2 安全壳保守默认 | 规则可能中途变化 |
| 人为干扰反复/评测人员操作 | 中 | 中 | yield + 手离开检测 + 当前状态重规划 + 重试预算；不与人抢物体 | 极端连续干扰 |
| 官方步骤分/部分分口径与假设不符 | 中 | 中 | 调试通道验证版本；按多口径准备保守回退（以成功率为主） | 规则文档不可读 |
| 8 并发/大模型推理时延不足 | 中 | 高 | backbone 吞吐实测；G1 连续批处理/量化/缓存；必要时选较轻模型 | GPU 资源约束 |

## 8. 结论

**当前最值得押注的创新点：H1「LIFELINE：带官方 94 步进度账本的恢复式子任务编排与回滚/重试层」**。理由：这是本轮三个灵感词与真实证据的唯一高置信交汇点——人为干扰的官方笔记明确在撤销已完成进度，真实头部团队 31.6% 成功率与 52.1% 进度之间留下约 20.5 分的失败回合进度，而其 orchestrator 只解决了“选下一步/判完成”，没有解决“倒退检测 + 回滚重试 + 预算 + 硬件异常”；H1 以模型无关外壳叠加到任意开源基座即可验证，且直接对应 UniBot 的成功率与步骤分双指标。H2（运动/接触编译器）是 H1 的物理使能层，优先做无需力矩接口的 seam 平滑、回撤探测、微搜索与夹爪监测；H3（字面防跌倒）只在规则/接口确认后做 1 周条件性 spike，不占主押注。纪律：先用真实 100 集基准/调试通道验证大效应，再上计分；不把占位排行榜当真实基线，不把未迁移的仿真增益当真机收益。
<!-- ARTIFACT:END -->
