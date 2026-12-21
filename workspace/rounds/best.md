# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：状态机 / 虚实迁移 / 移动操作）

> 检索日期：2026-12-21。本轮不推倒上一版清单，而是在其上做“深化 + 修剪”：保留 UniBot 的核心判断（30% 天花板、长时程切换、接触可行性、远程 API 延迟、泛化数据不足），用三个新灵感词把主押注推进一层，同时砍掉与赛制不匹配的部分。

**本轮核心判断**：
- **状态机**：不是再加一个独立模块，而是把上一版 IP-1 SkillRouter 的“技能分类 + 进度/终止头”升级为 **SkillFSM：谓词门控的技能状态机 + 交接就绪（handoff readiness）+ 固定 chunk 下的尾部安全交接**，并把 IP-5 RecoverGen 吸收为恢复状态。关键修正：完成判定不够，当前技能结束后下一技能能否可靠启动同样重要；而且评测端一次执行完整 `T_a`，无法中途早停，所以“Stop vs prefix”只能在规划时通过 chunk 尾部整形实现，不能依赖在线截断。
- **虚实迁移**：TabTabTab 的复盘明确说其仿真 replay 数据没有迁移到真机，LEGS/InSpatio-R2S2R 则证明“标定过的视觉前端/相机对齐”才是 sim-to-real 的关键。因此把上一版 IP-7 DreamCheck（在线 WAM best-of-N）修剪为 **TwinLabel：几何孪生（必做）+ 外观孪生（可选）的离线特权标签与反事实增强引擎**；不做大规模 sim 预训练，不做在线视频 rollout。
- **移动操作**：UniBot 的 32 项都是桌面任务，没有跨桌导航；“移动操作”在这里应落到 **PivotStage：利用 G1 的 pivot/躯干/高度通道做低频姿态阶段**（伸展、降高、按压、避让人、重定位），而不是导航。数据统计显示部分任务确实在示范中使用了 pivot/高度/少量基座调整，但各任务高度不均衡；且 API 没有基座里程计/IMU，基座平移是开环的，必须优先用可观测的躯干/高度，基座平移只做保守短脉冲并先确认评测端是否执行 pivot。
- **修剪**：砍掉 FedMerge（数据已集中开源，经典联邦学习不是刚需）；砍掉在线 DreamCheck best-of-N（延迟不划算）；RTC/REMAC 在“一次执行完整 `T_a`、无 chunk 中途回调”的接口下不可直接使用，降为不投入；RecoverGen 并入 SkillFSM；ArmShield 收敛为 QP 护盾 + 夹爪故障 + pivot 限幅，joint/EE 双头降为 P2（`control_space` 是全局二选一，双头不能按任务切换）；ServeCache 保留共享后端/缓存/并发/延迟审计，新增固定 `T_a` 下的交接尾部整形。

## 一、信息核实（检索日期：2026-12-21）

- **赛事确认**：检索确认用户所指仍是「宇树科技 UniBot 世界挑战赛」（`unibot.unitree.com`），不是其他同名 UniBot。赛制：Unitree G1 + Dex1，32 项真实桌面任务，5 类泛化场景（位置变化、干扰物、桌面背景、未见物品、人为干扰），单一模型，按平均成功率与步骤分排名；每任务 10 次 × 180 秒；策略本地部署，官方评测端通过远程 API 接入。来源：[官方首页](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[规则中文](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[规则英文](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)、[提交模板](https://github.com/unitreerobotics/unibot_submission)、[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge)。注：Feishu 规则正文为 JS 渲染，未能直接抓取全文；赛制细节由官方页面、提交模板与 TabTabTab 复盘交叉核对。
- **榜单**：官方 leaderboard/runs 页面截至 2026-12-21 仍显示“即将发布 / Coming Soon”；公开可查最高自报仍为 TabTabTab **31.6% 平均成功率 / 52.1 步骤分**（2026-10-23 评测，8 台 G1 并行，2026-12-18 博客）。来源：[排行榜](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge)。
- **接口新细节（本轮重点）**：`action.pivot` 为 7 维 `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`，是 joint/ee 两种模式下都必须返回的共享键；观测 `observation.state.lower_body` 为 15 维（双腿 12 + 腰 yaw/roll/pitch 3）；`control_space` 在 metadata 中全局二选一；N 台机器人对应 N 个连续端口（从 8765 起），具体 N 由组委会另行公布（TabTabTab 实际为 8 台），逐端口状态隔离；`get_action` 延迟与动作统计会被记录。来源：[提交模板 README](https://github.com/unitreerobotics/unibot_submission)、[示例策略](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py)、[HangCup 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)、[Stock_Beverages_On_Shelves 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Stock_Beverages_On_Shelves)。
- **数据**：32 个 HF 仓库（`unitreerobotics/G1_Dex1_*`），约 33,276 episodes / 169 小时 / 811GB，LeRobot v3.0，4 路相机 640×480@30fps（左右高位 + 左右腕部），Apache 2.0。来源：[HF 数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[Kinetic Blocks 汇总](https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge)、[HangCup 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)。
- **pivot 通道的实证统计（本轮新做）**：读取多个 repo 的 `meta/stats.json`（全数据集逐帧 min/max/mean/std，未做逐 episode 对齐），发现：
  - 多数任务 pivot 接近常量：`pivot_4`（按字段命名与常量值推断为俯身通道）均值约 0.15 rad，`height` 默认 0.740 m；如 HangCup height 0.654–0.740、pivot_4 均值 0.150；PlugCharger height 0.739–0.740、pivot 几乎不动；StoreCups / StoreEarphones / PourOutMedicine 的 height 恒为 0.740。
  - 部分任务明显使用姿态/基座：OrganizeTools 的 vx range 0.772、`pivot_3` range 1.08、`pivot_4` range 0.627、height 0.629–0.740（`pivot_3` [-0.5159, 0.569]、`pivot_4` [0, 0.6266]）；OrganizeBookshelf 的 vx range 0.204、vy range 0.201、height 0.637–0.740；PickOutBatteries height 0.608–0.740；PaperCupStacking height 0.626–0.740；ZipUp vy range 0.373、height 0.644–0.740；FoldTowel vx range 0.164、`pivot_4` 均值 0.120；Unlock height 0.640–0.740；PackPhone vx range 0.229。来源：[HangCup stats.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/stats.json)、[OrganizeTools stats.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_OrganizeTools/raw/main/meta/stats.json)。
  - 结论：示范中确实存在躯干/高度/少量基座调整，若训练时把 pivot 当常量/零会丢掉这些策略，且普通 MSE 会被低方差通道淹没；但按任务高度不均衡，应做通道归一化 + 阶段条件建模，而不是全局大力使用。
  - 注意：`pivot_3/4/5` 的精确语义、单位、限位与评测端是否执行未在可抓取文档中写明；上面的“俯身通道”是按字段命名与常量值的合理推断，需向组委会确认。
- **立体视觉信号**：提交 API 提供 `cam_left_high` 与 `cam_right_high` 两路高位相机；数据集对应 `head_stereo_left/right`（rectified stereo）。若评测端保持标定，可用于立体深度、物体 3D 位姿、桌面平面与世界坐标锁定，直接服务状态机谓词与 PivotStage；需确认标定参数是否公开。来源：[提交模板 README](https://github.com/unitreerobotics/unibot_submission)、[HangCup 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)。
- **头部方案补充（TabTabTab 复盘）**：8 台机器人并行，每台 1 条 lane（2×H20 给 policy、1×H20 给 orchestrator，共 24 GPU）；policy 调用端到端约 1 秒；orchestrator 每 ~0.5 秒（16 个控制步）看相机选子任务 prompt；FLUX 3 Action 一次规划 32 步（约 1 秒），但对评测端只声明 16 步并缓存；子任务 prompt 明显优于整任务 prompt；orchestrator 选步准确率 93.7%，但完成判断初版仅 17%，修复后 90%；仅用真机数据，初期仿真 replay 数据未迁移到真机；夹爪卡死靠实时曲线发现；机器人曾在完成姿态停留 >1 分钟。来源：[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge)（页面为 JS 渲染，部分细节经搜索摘要与缓存片段核对）。
- **状态机/阶段切换文献**：
  - StageGuard（2026-09-17）：teacher VLM 推理 + 示范轨迹生成“子任务完成/策略切换”的结构化解释，蒸馏给轻量 student VLM 做阶段切换，在 BEHAVIOR-1K 与真机验证，支持高效在线监控。来源：[arXiv:2609.20791](https://arxiv.org/abs/2609.20791)。
  - SparkVLA（2026-08-17）：把 Stop 与每个 action-prefix 长度放入同一候选集排序，用离线 ordinal preferences 训练，RoboCerebra 47.12%（比官方层级基线 +30.57%）。来源：[arXiv:2608.16172](https://arxiv.org/abs/2608.16172)。
  - Beyond Global Instructions（2026-11-27）：显式 stage manager；When to switch 同时验证“当前阶段完成 + 下一阶段就绪”，用 execution-status 预测 + temporal action discrepancy 触发少量 VLM 语义验证；How to switch 用 context-preserving prompt 或轻量 stage residual adapter；RoboCasa365 上 GR00T N1.5 11.67%→23.00%，XR-1 36.33%→40.00%；RoboTwin 2.0 上 π0.5 58.00%→67.60%。来源：[arXiv:2611.37013](https://arxiv.org/abs/2611.37013)。
  - Semantic Handoff Failures（2026-07）：技能满足自身后置条件，却把机器人/物体/相机留在下一技能无法可靠启动的状态；多视图 VLM verifier 在 BEHAVIOR-1K 做 advance/retry/replan。来源：[arXiv:2607.06256](https://arxiv.org/abs/2607.06256)。
  - PGX（2026-11-27）：谓词状态机 + VLA 技能 + 世界坐标锁定（WCL：base station keeping、object-relative positioning、world-anchored contact targets），训练-free，在 Unitree G1 长时程 loco-manipulation 上提升阶段推进与成功率。来源：[arXiv:2611.26596](https://arxiv.org/abs/2611.26596)。
- **虚实迁移文献**：
  - LEGS（CoRL 2026）：MuJoCo + 3DGS 背景 + mesh 前景 + SAM3D 物体 + 程序化动作，在 G1 三个 pick-and-place 任务、三个 VLA backbone（ψ0、π0.5、GR00T N1.6）上，纯 LEGS 数据训练的策略匹配或超过真机遥操作数据；同动作下优于 mesh-only 基线；两阶段颜色标定把渲染对齐到部署相机；动作由程序化运动原语生成；同动作重渲染到新场景/新物体成本低 15×。来源：[arXiv:2606.01458](https://arxiv.org/abs/2606.01458)、[项目页](https://hojjunekim.github.io/legs/)。
  - InSpatio-R2S2R（2026-12-14）：开源 real-to-sim-to-real，自动估计臂基座位姿与相机外参、从几张照片建物理检查的物体资产、用特权状态规划专家批量生成示范，零样本部署真机。来源：[arXiv:2612.21930](https://arxiv.org/abs/2612.21930)。
  - WEVO（2026）：在 action-conditioned video world model 里对 whole-body VLA 做 RL 后训练；视频 WM RL 把平均成功率 23.3%→75.0%，真机 RL 为 48.3%。来源：[arXiv:2611.25251](https://arxiv.org/abs/2611.25251)。
  - Sim-to-real 集成流水线（2026-09-18）：仿真专家轨迹在真机开环回放，记录配对真机观测，量化 sim-real gap，再决定 sim 数据/适配器用法。来源：[arXiv:2609.21817](https://arxiv.org/abs/2609.21817)。
  - PiL-World（2026-06）：chunk-wise 世界模型做 policy-in-the-loop 离线评估，强调在线误差累积与推理预算。来源：[arXiv:2606.05773](https://arxiv.org/abs/2606.05773)。
  - UniFoLM-WBT-Dataset V3.0（2026-12-17 更新）：213 个 repo，其中 12 个 Dex1 whole-body 任务；动作字段是 24 节点 SMPL 人体动作 `action.frame_axis` + 6 维 `robot_wrist_ref` + 手部动作，需 WBC/重定向到 G1，不能直接当 UniBot pivot 监督。来源：[HF 集合](https://huggingface.co/collections/unitreerobotics/unifolm-wbt-dataset-v30-6b1a144e15b8dddf45816f8b)、[Dex1 示例数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Dex1_Pick_Up_Bowl_And_Put_In_Another_Bowl)。
- **移动操作/全身文献**：
  - MotionWAM（2026-06）：统一 motion latent + whole-body motion tokens，覆盖 locomotion、torso、height regulation、foot interaction、hand manipulation；9 个真实 G1 任务上比同示范微调的 VLA 基线总体成功率高 30%+，可执行解耦上下身策略做不到的足部交互。来源：[arXiv:2606.09215](https://arxiv.org/abs/2606.09215)。
  - IMPEL（2026-11）：显式预测 body-part engagement（含手部接触状态）作为动作头先验；8 个仿真 loco-manip 任务 74.3%（比最强基线 Ψ0 +5.0），8 个真实 G1 任务 69.4%（比最佳基线 +14.4）。来源：[arXiv:2611.37025](https://arxiv.org/abs/2611.37025)。
  - OpenHLM（2026-06）：系统研究 whole-body teleop、VLA 设计与异构 co-training；joint-based whole-body teleop 优于部分暴露，静态/轮式双臂 VLA 可迁移到 humanoid 全动作空间。来源：[arXiv:2606.22174](https://arxiv.org/abs/2606.22174)。
  - SONIC（2025-11）：G1 全身 WBC，18-D 命令、50Hz、开源 checkpoint，可作 PivotStage 的仿真/真机底层候选。来源：[arXiv:2511.07820](https://arxiv.org/abs/2511.07820)、[GR00T-WholeBodyControl](https://github.com/NVlabs/GR00T-WholeBodyControl)。
- **接口/推理文献修正**：RTC（NeurIPS 2025）通过冻结已执行前缀、inpaint 剩余动作实现异步 chunk 修复；REMAC（ICLR 2026）用 masked action chunking 微调；AAC（CVPR 2026）按动作熵自适应 chunk 长度。但 UniBot 评测端在每次 `get_action` 后执行完整 `T_a` 再回调，不存在 chunk 中途重规划窗口，所以 RTC/REMAC 不能直接使用，AAC 也只能在握手时选一个全局 `T_a`，不能逐阶段变长。来源：[RTC](https://proceedings.neurips.cc/paper_files/paper/2025/file/300ccb2187dedd4edcc07f7e76d8e553-Paper-Conference.pdf)、[REMAC](https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf)、[AAC](https://openaccess.thecvf.com/content/CVPR2026/papers/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf)、[提交模板](https://github.com/unitreerobotics/unibot_submission)。

## 二、瓶颈再诊断（本轮更新）

1. **长时程：从“完成判断”推进到“交接就绪 + chunk 尾部”**。TabTabTab 把完成判断从 17% 修到 90% 后仍有机器人在完成姿态停留 >1 分钟，说明“当前技能做完了”不等于“下一技能能启动”。Semantic Handoff Failures 把这类失败显式化；Beyond Global Instructions 证明同时检查当前完成 + 下一就绪能显著提升长时程；但 UniBot 的固定 `T_a` 让“检测到 STOP 后立刻停”不可行：`get_action` 返回后评测端会执行完整 chunk，期间看不到新观测。→ 需要阶段契约 + 交接就绪 + 在规划 chunk 时预测边界并整形尾部，而不是在线早停。
2. **机械臂/接触：可行性不仅是碰撞，还包括姿态-臂展耦合**。OrganizeTools/OrganizeBookshelf/PickOutBatteries/PaperCupStacking 等示范用了俯身/降高/基座调整；忽略 pivot 会让 IK 贴限位或够不到。但接口无基座里程计/IMU、无力矩，基座平移开环。→ 把 pivot 建模为低频、可观测优先（躯干/高度）的姿态阶段，基座平移保守；接触原语作为 P2 专家。
3. **远程 API：固定 `T_a` 是硬约束**。TabTabTab 用 H_plan=32 / T_a=16 缓存，policy 调用约 1s，8 台并行各 3×H20；延迟与动作统计会被记录。RTC/REMAC 依赖 chunk 中途回调，不适用。→ 选全局 `T_a`（8 或 16）做延迟/交接频率权衡；共享后端批处理；monitor 只在 chunk 边界（1.875–3.75Hz）运行；不做在线视频 rollout。
4. **泛化：不是“更多 sim”，而是“标定过的 sim 用在哪里”**。TabTabTab 初期 sim replay 未迁移真机；LEGS 的消融显示标定 3DGS 前端比 mesh-only 好，且动作独立于外观才能重渲染到新场景；InSpatio-R2S2R 强调自动估计相机/基座位姿。→ TwinLabel 先用几何孪生做特权标签，再可选做标定外观孪生做小比例反事实增强；不把 sim 当主训练集。
5. **评测噪声与预算**：17% 翻转率、100/400 episodes 的内部评测统计功效仍成立；官方 32×10=320 episodes，二项 95% CI 约 ±5pp（任务聚类会更大）。→ 离线/内部配对评测 + 少量官方提交，避免被噪声带偏。
6. **联邦学习**：数据已集中开源、单队参赛；FedMerge 继续保留只会分散精力，砍掉。

## 三、创新点清单（本轮版）

| ID | 名称 | 灵感词 | 优先级 | 一句话 | 本轮决定 |
|---|---|---|---|---|---|
| IP-1 | **SkillFSM** | 状态机 | **P0 主押注** | 谓词门控技能状态机 + 阶段契约（pre/post/next-ready）+ 交接就绪 + 固定 `T_a` 下 chunk 尾部安全交接 + 恢复状态 | 由 SkillRouter 深化；吸收 IP-5 |
| IP-2 | **ArmShield** | 机械臂 | **P0 保险** | QP 安全/可行性护盾（关节、速度、桌面、自碰撞、pivot/height 限幅）+ 夹爪命令-观测差检测 | 收敛范围；joint/EE 双头降 P2 |
| IP-3 | **ServeCache** | 接口工程 | **P0 放大器** | 共享推理后端 + 端口隔离/缓存 + 批处理 + 延迟审计 + 固定 `T_a` 下阶段尾部整形 + 观测预算 | 去掉 RTC/REMAC 必选项 |
| IP-4 | **DataOps** | 多任务/数据 | **P1** | 阶段/技能均衡采样 + pivot 通道归一化 + 难例挖掘 + 与 TwinLabel 反事实增强合并 | 保留，作为训练底座 |
| IP-5 | **RecoverGen** | 状态机/机械臂 | **并入 IP-1** | 人为干扰/卡死/掉落/停滞检测 + 恢复状态 + 时间预算 | 不再单列，变成 SkillFSM 的恢复子图 |
| IP-6 | **FedMerge** | 联邦学习 | **砍掉** | 任务/数据源作 client 的 LoRA 聚合 + 蒸馏 | 删除；理由见上 |
| IP-7 | **TwinLabel** | 虚实迁移 | **P1** | 几何孪生（MuJoCo/G1 URDF 运动学回放）离线提特权谓词/阶段/交接标签；可选标定 3DGS 外观孪生做 5 类泛化反事实增强 | 替代 DreamCheck；在线 best-of-N 砍掉 |
| IP-8 | **ContactPrimitive** | 机械臂 | **P2 时间盒** | 插入/旋转/按压/拉拔接触原语 + 视觉伺服 + 小范围搜索 | 保留 1–2 周，无增益即砍 |
| IP-9 | **PivotStage** | 移动操作 | **P1 新增** | pivot/躯干/高度低频姿态阶段（lean/crouch/press/yield/recenter）+ 通道归一化 pivot head/规则姿态规划 + 可达域与安全限幅 | 先确认 pivot 执行与语义；失败则回退零 pivot |

**修剪决定**：
- **保留 P0**：SkillFSM（主押注）、ArmShield（安全/可行性）、ServeCache（并发/延迟）。
- **保留 P1**：PivotStage（移动操作核心）、TwinLabel（离线标签/反事实）、DataOps（训练底座）。
- **P2 时间盒**：ContactPrimitive、可选 WBT Dex1 辅助预训练（SMPL 动作需重定向，接口不一致）。
- **删除/合并**：FedMerge 删除；在线 DreamCheck best-of-N 删除；RTC/REMAC 不投入；RecoverGen 并入 SkillFSM；joint/EE 双头降为 P2 研究项。
- **与上一版的连续性**：HAS-WAM 仍是总框架（Hierarchical Arm-centric Skill World-Action Model），但核心从“技能路由 + 外部 orchestrator”转为“显式阶段契约 + 可验证谓词 + 交接就绪 + 姿态阶段 + 离线孪生标签”。

## 四、下轮遗留与最大风险

**下轮遗留**：
- 向组委会书面确认：`action.pivot` 的 `pivot_3/4/5` 语义/单位/限位；评测端是否执行 pivot；基座平移是否允许/如何执行；是否提供 `cam_left_high/right_high` 的立体标定；`control_space` 是否全局固定；单模型是否允许轻量 monitor/外部 VLM fallback；步骤分公式；N 台机器人数；外部数据/预训练模型许可。
- 统计 32 任务逐 episode 的 pivot 使用频率、阶段分布、夹爪开合时长、任务时长，为阶段预算与 `T_a` 选择提供依据。
- 搭 8 端口本地评测桩（含延迟注入、动作合法性检查、逐端口状态隔离测试）；准备 G1 URDF、关节限位/速度限位、SONIC 或 MuJoCo 运动学回放环境。
- 做 SkillFSM 阶段/谓词标注 v0（先 8–12 个代表任务）；评估 TwinLabel 几何回放在 4–6 个任务上的重投影/标签一致性；验证 PivotStage 在仿真中的可达域与桌面净空。

**本轮最大风险**：
- **Pivot 风险**：评测端不执行 pivot、语义/限位不明、基座平移无里程计导致失稳/碰撞。缓解：第一周确认；默认只动躯干/高度；基座平移仅短脉冲 + 视觉伺服；所有通道过 ArmShield QP；随时可回退零 pivot。
- **状态机风险**：谓词误判/交接误判/恢复状态抖动，或“单模型”规则不允许多模型/外部 VLM。缓解：单 checkpoint + 确定性谓词优先；学习头做辅助；多帧滞回与置信度门控；VLM fallback 只在规则允许且低置信时用；所有决策可日志回放。
- **TwinLabel 风险**：无实验室访问导致场景重建保真不足、合成数据负迁移、时间超支。缓解：几何孪生必做、外观孪生可选；小比例混训 + 颜色标定；用重投影误差/标签一致性/真实 holdout 设 kill gate。
- **工程风险**：固定 `T_a` 下交接仍慢、8 端口延迟抖动、夹爪卡死。缓解：阶段尾部整形、`T_a=8/16` 实测选择、共享后端批处理、夹爪监控与 unjam 状态。
- **评测噪声**：官方 320 episodes 的置信区间有限。缓解：配对 bootstrap/Wilcoxon、多个训练 seed、预注册假设、少而精的官方提交。

**开放问题**：
1. `action.pivot` 的 7 维是否严格对应 `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`？`pivot_3/4/5` 是腰 yaw/roll/pitch 还是别的关节？单位是 rad 吗？评测端是否执行、限幅多少？
2. 两路高位相机是否是已标定立体对？能否拿到内参/外参？`obs_delta_indices` 是否能按观测键分别设置？
3. “单一模型”的边界：允许确定性状态机吗？允许同 checkpoint 的辅助头吗？允许外部 VLM/小模型做低频 fallback 吗？允许外部数据（WBT 等）吗？
4. 步骤分如何归一化？5 类泛化如何分配每任务 10 次？N 台机器人是否固定？人为干扰是否可以接触机器人/物体？安全边界与重置行为？
5. `action_chunk_size` 是否严格一次执行完整 `T_a`？是否允许返回更短 chunk 或中途回调？夹爪命令范围与动作合法性校验规则？
6. 任务语言 prompt 是否与数据集一致？是否提供开发集/验证集或本地评测工具？FLUX 3 Action / UnifoLM 的许可证是否允许比赛使用？

**一句话押注**：当前最值得押注的是 **SkillFSM（谓词门控的技能状态机 + 交接就绪 + 固定 `T_a` 下的 chunk 尾部安全交接）**，以 **PivotStage** 作为它的显式姿态阶段、**TwinLabel** 作为离线特权标签与反事实引擎；ServeCache 与 ArmShield 是低成本放大器。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## UniBot-HAS-WAM 参赛创新清单与方案（状态机 / 虚实迁移 / 移动操作）

> 本轮在上一版清单上深化与修剪。HAS-WAM = **H**ierarchical **A**rm-centric **S**kill **W**orld-**A**ction **M**odel；总目标不变：在“单模型覆盖 32 项任务 + 远程 API + 每任务 10 次×180 秒 + 5 类泛化”的约束下抬高当前约 30% 的成功率天花板。所有外部信息检索日期：**2026-12-21**。

### 0. 事实基线与来源

| 项目 | 已核实事实 | 来源 |
|---|---|---|
| 赛事 | 宇树 UniBot 世界挑战赛；Unitree G1 + Dex1；32 项桌面任务；5 类泛化；单模型；平均成功率 + 步骤分 | [官方首页](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[规则中文](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[规则英文](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh) |
| 提交接口 | `metadata` 五字段；joint/ee 全局二选一；`action.pivot` [7] 必返；`action_chunk_size` 一次执行完整 `T_a`；N 台机器人/N 个连续端口；逐端口隔离；延迟/动作统计被记录 | [提交模板](https://github.com/unitreerobotics/unibot_submission)、[示例策略](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py) |
| 观测/动作 | 4 相机（左右高位 + 左右腕部）；左右臂 7+7；EE 6+6；夹爪 1+1；`lower_body` 15（双腿 12 + 腰 yaw/roll/pitch 3）；`pivot` = `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`；无 base pose/IMU/力矩 | [提交模板](https://github.com/unitreerobotics/unibot_submission)、[HangCup 卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)、[Stock_Beverages_On_Shelves 卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Stock_Beverages_On_Shelves) |
| 数据 | 32 个 HF repo；约 33,276 episodes / 169h / 811GB；LeRobot v3.0；640×480@30fps；Apache 2.0 | [HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[Kinetic Blocks](https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge) |
| 榜单/头部 | 官方 leaderboard/runs 截至 2026-12-21 仍为 Coming Soon；公开最高自报 TabTabTab 31.6% / 52.1（2026-10-23，8 台 G1，2026-12-18 复盘）；FLUX 3 Action 7B WAM + Qwen3.5-9B LoRA orchestrator；8 lanes × 3×H20（2 policy + 1 orchestrator）；policy ~1s；orchestrator ~0.5s；仅真机数据，sim replay 未迁移；完成判断 17%→90% | [排行榜](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge) |
| 模型生态 | UnifoLM-VLA-0（Qwen2.5-VL-7B + flow-matching，约 340h 真机）；UnifoLM-WMA-0；FLUX 3 Action（7B WAM，视频/动作联合去噪，LoRA 微调） | [UnifoLM-VLA 项目页](https://unigen-x.github.io/unifolm-vla.github.io)、[WMA GitHub](https://github.com/unitreerobotics/unifolm-world-model-action)、[FLUX 3 Action](https://huggingface.co/blog/black-forest-labs/flux-3-action)、[BFL](https://bfl.ai/models/flux-3-action) |
| 辅助全身数据 | UnifoLM-WBT-Dataset V3.0：213 repo，12 个 Dex1 whole-body 任务；动作为 SMPL 24 节点 + wrist ref + hand，需 WBC/重定向；2026-12-17 更新 | [HF 集合](https://huggingface.co/collections/unitreerobotics/unifolm-wbt-dataset-v30-6b1a144e15b8dddf45816f8b)、[Dex1 示例卡](https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Dex1_Pick_Up_Bowl_And_Put_In_Another_Bowl) |

**pivot 统计基线**（来自各 repo `meta/stats.json` 的全数据集逐帧统计；示例：[HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/stats.json)、[OrganizeTools](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_OrganizeTools/raw/main/meta/stats.json)）：

| 任务 | pivot 使用特征 |
|---|---|
| HangCup / PlugCharger / StoreCups / StoreEarphones / PourOutMedicine | 接近常量：height 0.740（HangCup 0.654–0.740，PlugCharger 0.739–0.740）；pivot_4 约 0.15 |
| OrganizeTools | 强使用：vx range 0.772；pivot_3 range 1.08（[-0.5159, 0.569]）；pivot_4 range 0.627（[0, 0.6266]）；height 0.629–0.740 |
| OrganizeBookshelf | vx 0.204、vy 0.201；height 0.637–0.740 |
| PickOutBatteries / PaperCupStacking | height 0.608–0.740 / 0.626–0.740 |
| ZipUp | vy 0.373；height 0.644–0.740 |
| FoldTowel | vx 0.164；pivot_4 均值 0.120；height 0.649–0.740 |
| Unlock / PackPhone | height 0.640–0.740 / vx 0.229、height 0.637–0.740 |

> 口径说明：pivot_3/4/5 的精确语义、单位、限位及评测端是否执行未在可抓取文档中明确，需组委会确认；本文按字段命名与常量值把 pivot_4 暂称“俯身通道”，不当作定论。`action_chunk_size` 的严格执行语义来自提交模板与示例环境；若评测端实际支持更短返回或中途回调，需第一时间修正 ServeCache 设计。

### 1. 总体架构

```
观测：4 相机（左右高位做立体/深度、腕部看接触）+ 双臂/夹爪/lower_body/language
        │
        ▼
[共享视觉前端 + 立体几何] ──► [SkillFSM 阶段图/谓词/交接就绪 monitor]（chunk 边界 1.9–3.75Hz）
        │                                   │
        ▼                                   ▼
[VLA/WAM 策略 + pivot 头/姿态阶段] ──► [chunk 尾部安全交接整形] ──► [ArmShield QP] ──► 返回 T_a 动作
        ▲                                   │
        │                                   ▼
[DataOps 采样/归一化/难例] ◄── [TwinLabel：几何孪生必做 + 可选 3DGS 反事实]（离线）
        │
        └── [ServeCache：8 端口共享后端/批处理/缓存/延迟审计]
```

设计原则：
- **单模型合规优先**：最终部署一个 checkpoint；SkillFSM 的确定性谓词/状态机不是“按任务切多个策略”；学习式 monitor 作为同 checkpoint 辅助头；外部 VLM fallback 仅在规则允许且低置信时使用。
- **先可观测、后学习**：能用立体几何/本体感知判定的谓词先用确定性规则；学习只用于语义/接触/交接等难判定部分。
- **固定 `T_a` 现实**：不假设可中途重规划；所有“Stop/交接”在规划下一 chunk 时通过尾部整形与阶段切换实现。
- **保守移动**：优先躯干/高度（可通过 `lower_body`/FK 观测），基座平移仅短脉冲 + 视觉伺服 + QP 限幅；随时可回退零 pivot。

### 2. 创新点清单（持续迭代）

#### IP-1 SkillFSM（状态机；P0 主押注）

- **动机**：32 项任务共享“接近-抓取-抬起-移动-放置-插入-旋转-倾倒-折叠-拉链”等技能；整任务 prompt 退化；TabTabTab 完成判断修复后仍有 >1 分钟卡在完成姿态，说明“当前完成”不等于“下一技能可启动”。固定 `T_a` 又让在线早停不可行。需要显式阶段契约与交接就绪。
- **与现有方案差异**：
  - 相比 TabTabTab 的外部 LLM orchestrator + 子任务 prompt：把阶段/谓词/交接做成可验证、低延迟、可回放的内部状态机，LLM 只做低频语义兜底。
  - 相比 StageGuard/SparkVLA：不止做“阶段切换分类/Stop vs prefix 排序”，而是结合 UniBot 接口约束，加入 **handoff readiness** 与 **chunk 尾部安全交接**；不能早停就整形尾部。
  - 相比 PGX：借鉴谓词门控 + 世界坐标锁定，但在桌面双臂 + 远程 API + 无特权状态条件下用立体几何/学习 monitor 实现；不依赖仿真特权状态在线可用。
- **技术方案**：
  1. **任务族 → 阶段图**：32 任务归为 8 个任务族（取放/整理、插入/连接、拔出/解锁、变形/折叠/拉链、工具/液体、货架/长时程、双手机械协调、语义排列/拼写）；每任务由示范 + TwinLabel 自动切段并人工校核成阶段序列（允许循环与重试）。
  2. **阶段契约**（typed stage contract）：

     | 字段 | 含义 | 示例（OrganizeTools） |
     |---|---|---|
     | `stage_id/skill` | 阶段与技能类型 | `pick_tool`, `place_tool` |
     | `args` | 对象/目标/手臂/抓取位姿 | `(tool_0, slot_0, right, grasp_pose)` |
     | `pre` | 进入前必须成立 | `gripper_open`, `target_visible`, `arm_clear` |
     | `post` | 当前阶段完成 | `holding(right, tool_0)`, `at(tool_0, slot_0, tol)` |
     | `next_ready` | 下一阶段可启动 | `hand_clear`, `camera_sees(slot_1)`, `torso_in_range` |
     | `budget` | 步数/时间预算 | 由示范时长分位数估计 |
     | `allowed_channels` | 允许动的通道 | `arms+right_gripper+torso_pitch` |
     | `safe_tail` | 尾部安全姿态 | 抬离桌面 2cm、夹爪保持、臂收回 |
     | `monitor_hz` | 监控频率 | chunk 边界（1.9–3.75Hz） |

  3. **谓词库**（确定性优先 + 学习补充）：
     - 几何/本体：`holding(arm,obj)`（夹爪开度 + 立体/视觉附着 + 相对位姿稳定 k 帧）、`at(obj,target,tol)`（桌面坐标系 3D 位置，立体深度 + 跟踪）、`clear(arm,human/table)`、`upright(obj)`、`inside(obj,container)`、`inserted(plug,socket)`、`zipped(progress)`、`flat(fold)`、`arm_not_at_limit`、`torso_in_range`、`gripper_jam`（命令开度 vs 观测开度差）、`slip`、`stall`、`human_in_workspace`、`object_displaced`。
     - 语义/难感知：`task_stage_done`、`handoff_ready`、`folded_like`、`poured_enough` 等用轻量学习头/低频 VLM 判断；低置信才升级。
     - 世界坐标锁定（WCL）：用立体深度 + 桌面平面 + 物体跟踪维护桌面坐标系；躯干/头部运动时用 `lower_body` 关节 FK 变换；目标锁定在桌面/物体坐标系，避免图像坐标随视角漂移；人为干扰导致物体位移时重锚定。
  4. **monitor 与训练**：
     - 输入：chunk 边界的左右高位（立体）、腕部、双臂/夹爪/lower_body、当前阶段上下文、上一 chunk 动作。
     - 结构：确定性谓词 + 轻量学习头（冻结视觉 backbone 特征 + 小 transformer/MLP），输出 `p_done`、`p_handoff_ready`、`p_next_stage`、`p_failure_type`；VLM fallback（Qwen3.5-9B 或更小）只在低置信/高风险阶段调用，预算 ≤ 每阶段 1–2 次。
     - 标签：示范启发式（夹爪开合、物体位移、EE 轨迹）+ VLM 结构化解释 + TwinLabel 几何回放特权状态；阶段边界用人工校核 8–12 个代表任务。
     - 损失：谓词 BCE（类别加权）+ handoff 排序损失（真实交接帧 > 提前/滞后/伪完成帧）+ 时序平滑 + 阶段分类；StageGuard 式 teacher-student 蒸馏可选。
     - 关键：**handoff 标签**用“下一阶段第一帧前置条件全部满足”定义正样本；用“当前 post 满足但 next_ready 不满足”的帧作 hard negative。
  5. **chunk 边界决策伪代码**：

     ```python
     # 每个 chunk 边界执行；评测端已执行完上一 chunk 的 T_a 步
     o = observe()
     geo = stereo_geometry(o)  # 深度/桌面平面/物体位姿
     p_done, p_ready, p_fail = monitor(o, geo, stage=s, history)
     if p_fail > tau_fail:
         s = enter_recovery(type=argmax_fail, obs=o)
     elif p_done > tau_done:
         if p_ready > tau_ready and hysteresis_ok(s, o):
             s = next_stage(s, o)              # 允许跳过空阶段
         else:
             s = handoff_fix_state(s, o)       # regrasp/retract/open/close/recenter
     else:
         s = s                              # 继续；可缩短下一 chunk 的规划 horizon

     # 规划下一 chunk：若预测阶段边界落在本 chunk 内，整形尾部
     plan = policy(o, stage=s, horizon=H_plan)
     a = plan[:T_a]
     if predicted_boundary_within(a, s, o):
         a = shape_safe_tail(a, safe_pose=stage[s].safe_tail)
     a = armshield.project(a, o)            # QP 限幅/避碰/桌面净空
     return a
     ```

  6. **chunk 尾部安全交接**：固定 `T_a` 下不能早停，但可以在规划时预测边界并让最后 k 步进入安全姿态（减速、抬离接触、保持/松开夹爪、腕部回正、必要时躯干回中），使下一阶段从干净状态开始；训练时用示范中边界附近的尾部做辅助监督/数据增强，或用 IK/QP 对尾部做约束编辑。默认 `T_a=16`（与 TabTabTab 0.5s 对齐），实测 `T_a=8` 的延迟/交接权衡；若规则允许更短返回则再启用。
  7. **恢复子图（吸收 RecoverGen）**：

     | 状态 | 触发 | 动作 | 退出 |
     |---|---|---|---|
     | `HUMAN_YIELD` | `human_in_workspace` / 遮挡 / 非预期运动 | 双臂收至安全姿态、躯干直立/略后、冻结基座；不主动追人 | 连续 k chunk 无人且画面稳定 → `REACQUIRE` |
     | `REACQUIRE` | 人离开/物体位移 | 立体重定位物体/目标；更新桌面坐标；必要时重选阶段 | 谓词恢复 → 当前阶段/`REGRASP` |
     | `REGRASP` | `slip` / `holding` 丢失 / 掉落 | 张开、抬离、重接近、闭合；最多 2–3 次 | `holding` 成立 → 原阶段；预算耗尽 → 下一策略 |
     | `UNJAM` | `gripper_jam` 持续 k chunk | 小幅开合/退回/换手；检查是否夹到物体 | 命令-观测一致 → 原阶段 |
     | `STALL` | EE/物体/谓词无进展 k chunk | 低置信 VLM 复核或重规划下一 chunk；换抓取/换臂 | 进展恢复 → 原阶段；重复失败 → 记录并保守尝试 |
     | `HANDOFF_FIX` | `p_done` 高但 `p_ready` 低 | 执行下一阶段前置条件（抬更高、张开/闭合、腕部旋转、躯干回中、避开相机） | `p_ready` 成立 → 下一阶段 |

  8. **时间预算**：每阶段预算来自示范时长分位数；接近 180s 时降低重试、优先推进；排名先成功率后步骤分，不做无意义等待。
- **所需资源**：8–16×H20/A100 训练；8 端口服务（可共享后端）；811GB 数据；标注 8–12 任务约 1 人×2 周；VLM fallback 可选（Qwen3.5-9B 或更小，按规则确认）。
- **落地步骤**：
  1. 第 1 周：阶段 schema/谓词库/任务族图；8–12 任务自动切段 + 人工校核；搭 chunk 边界日志与回放。
  2. 第 2 周：确定性谓词（立体/本体）先跑；训练轻量 monitor 头；测 handoff 标签一致性。
  3. 第 3 周：接入策略闭环（离线/仿真/内部真机）；实现尾部整形与恢复子图；消融。
  4. 第 4 周起：扩到 32 任务；按失败类型迭代；与 PivotStage/ArmShield 联调。
- **验收标准**：阶段边界 F1 ≥ 0.80；阶段/任务准确率 ≥ 85%；handoff readiness recall ≥ 90%；false advance ≤ 5–10%；长时程任务相对基线 +5pp（离线/内部评测）；交接后卡死时间显著下降；不违反单模型规则。
- **风险与缓解**：谓词误判 → 多帧滞回 + 置信度门控 + 确定性优先；阶段图过细 → 先粗后细，按任务族复用；VLM 延迟/合规 → 低频 fallback、可关闭；恢复状态抖动 → 最小驻留时间与退出条件；标注成本 → 自动切段 + 抽样人工校核。

#### IP-2 ArmShield（机械臂；P0 保险）

- **动机**：接口无直接力矩/碰撞反馈；关节限位、桌面、自碰撞、pivot/height 限幅与夹爪卡死会直接毁掉 episode；远程评测对动作规律性/安全性敏感。
- **与现有方案差异**：不做“学习一个安全策略”，而是在动作输出后加一层可解释的 QP/约束投影；把 pivot/height 纳入同一安全集；夹爪用命令-观测差做在线 jam 检测；不依赖额外传感器。
- **技术方案**：
  - 约束：关节位置/速度/加速度限位；双臂/躯干自碰撞（胶囊/URDF 近似）；桌面/物体净空；pivot 各通道限幅与变化率；基座速度保守上限；工作空间边界。
  - QP 投影：最小化 `||u - u_raw||²`，满足线性化约束；不可行时回退到 `safe_hold` 或 `retract`；对 chunk 逐步检查/投影，保持动作连续。
  - 夹爪：`jam = |g_cmd - g_obs| > θ` 持续 k 步或开度导数异常；触发 `UNJAM`；记录命令/观测曲线。
  - joint/EE 双头降为 P2：`control_space` 全局二选一，不能按任务切换；先固定 joint（数据原生），EE 作为后续研究。
- **所需资源**：G1 URDF、关节限位/速度表、桌面平面估计；CPU 毫秒级 QP；1 人×1–2 周。
- **落地步骤**：URDF/限位导入 → QP 原型 + 离线回放测试 → 接入 chunk → 8 端口压力/延迟测试 → 与 PivotStage 联调限幅。
- **验收标准**：离线回放零限位/穿桌/自碰撞；QP p99 < 5–10ms；夹爪 jam 检测召回/精确率可接受；不显著降低步骤分（安全干预率可解释）。
- **风险**：约束过保守降低成功率 → 分层约束/仅在危险时强投影；模型误差 → 留安全裕量；QP 不可行 → 确定性 fallback。

#### IP-3 ServeCache（接口工程；P0 放大器）

- **动机**：8 台机器人并行、N 端口、7B WAM ~1s 调用、每任务 180s；TabTabTab 已证明缓存/声明较短 chunk 的收益；固定 `T_a` 下 RTC/REMAC 不可用，需要新的延迟/交接折中。
- **与现有方案差异**：不做异步 chunk 修复（接口不允许），而是共享视觉前端/立体深度/策略推理批处理 + 每端口状态隔离 + plan cache + chunk 尾部整形 + 延迟/动作审计；`T_a` 作为全局超参实测选择。
- **技术方案**：
  - 握手：选 `control_space=joint`（或实测 EE）；`image_resize` 平衡腕部细节与延迟；`obs_delta_indices` 控制历史帧；`action_chunk_size` 默认 16，实测 8。
  - 服务：每端口独立状态（阶段、历史、缓存），共享模型权重/视觉 encoder；跨端口 batch（按到达时间窗口聚合）；优先保证 p99 不超时；超时返回最后安全动作/保持。
  - 缓存：`H_plan=32` 只算一次取前 `T_a`；但阶段切换时丢弃旧计划；monitor 在 chunk 边界更新。
  - 立体/视觉预算：高位双目做深度/物体跟踪（可降分辨率/跳帧）；腕部保留较高分辨率给接触；共享特征。
  - 延迟/规律性审计：记录每端口 `get_action` p50/p99、chunk 平滑度、急停/回退次数；避免动作抖动。
  - 不投入 RTC/REMAC；AAC 仅在握手时选全局 `T_a`，不能逐阶段变长。
- **所需资源**：8 端口本地评测桩 + 延迟注入；GPU 服务（8×H20 或等效）；1 人×2 周。
- **落地步骤**：端口隔离/并发桩 → 批处理/缓存 → 延迟 profile → `T_a=8/16` A/B → 超时 fallback 压测。
- **验收标准**：8 端口并发 p99 满足预算（目标 < 1s，具体按官方限制调）；无端口状态串扰；动作平滑度不劣化；吞吐满足 180s 时限。
- **风险**：批处理增大尾延迟 → 小 batch/优先级/超时取消；缓存过期 → 阶段切换强制失效；显存不足 → 量化/分时复用。

#### IP-4 DataOps（多任务/数据；P1）

- **动机**：任务/阶段样本不均衡；pivot 通道量纲与方差差异大；未见物品/背景/干扰覆盖不足；失败/恢复片段少。
- **与现有方案差异**：不止任务均衡，而是 **阶段均衡 + 通道归一化 + 与 TwinLabel 反事实/难例合并**；不引入独立大模块。
- **技术方案**：
  - 采样：按任务×阶段×成功/恢复类型分层；长尾阶段/高 pivot 任务适度过采样；限制单任务占比防偏置。
  - 动作归一化：对 7 维 pivot 与双臂分别做 per-channel 统计（均值/方差或分位数）归一化；对近常量通道（如多数任务的 pivot_5=0）mask/小权重；用 stage-conditioned 统计避免把 OrganizeTools 的俯身与 HangCup 的常量混在一起。
  - 难例：失败/恢复/交接失败/卡死片段加权；从 TwinLabel 反事实与离线评估中挖掘 hard negatives（提前完成、假 holding、干扰物相似）。
  - 增强：真实数据为主；合成 ≤10–20% 起步；颜色/背景/干扰物/人手干扰按 5 类泛化轴配比；用 holdout 真实验证防负迁移。
- **所需资源**：数据管线/存储；1 人×1–2 周；与 TwinLabel 共享。
- **落地步骤**：统计 pivot/阶段分布 → 归一化/采样器 → 难例挖掘 → 小规模 A/B → 扩到 32 任务。
- **验收标准**：离线阶段/任务指标提升且无任务明显退化；pivot 通道预测误差下降；合成比例扫描找到不伤真机的上限。
- **风险**：过采样偏置 → 上限/温度；合成负迁移 → 小比例 + 标定 + 真实 holdout；归一化泄露 → 只用训练集统计。

#### IP-5 RecoverGen（并入 IP-1）

不再单列。人为干扰、卡死、掉落、进度停滞、交接失败全部变成 SkillFSM 的恢复状态（见 IP-1 表）；保留“时间预算感知”与“恢复成功/步骤分”指标。好处：避免多套检测器/状态机，统一日志与合规。

#### IP-6 FedMerge（砍掉）

砍掉理由：32 任务数据已集中开源，单队参赛；经典跨机构 FL 不是刚需；LoRA 联邦聚合 + 蒸馏的收益不确定，且会增加训练/合规复杂度。保留其“多数据源加权/蒸馏成单模型”的思想在 DataOps/训练中即可，不再作为创新点。

#### IP-7 TwinLabel（虚实迁移；P1，替代 DreamCheck）

- **动机**：真机数据 169h 但泛化/失败/交接/接触标签昂贵；TabTabTab 的 sim replay 未迁移真机，说明“无标定 sim 直接混训”不可靠；LEGS/InSpatio 证明标定视觉前端与相机对齐是 sim-to-real 的关键；在线 WAM best-of-N 延迟不划算。
- **与现有方案差异**：不做大规模 sim 预训练，不做在线视频 rollout；把 sim 当 **离线标签器 + 反事实生成器**。分两层：**Tier A 几何孪生（必做，低风险）** 用 MuJoCo + G1 URDF 做运动学回放/几何/可达性/接触标签；**Tier B 外观孪生（可选）** 用 3DGS/SAM3D + 颜色标定做小比例反事实渲染。区别于 DreamCheck：不参与在线动作选择，只产出标签/增强数据与离线评估。
- **技术方案**：
  - **Tier A 几何孪生**：
    1. 从数据集/提交环境估计相机内参/外参（若官方给则直接用；否则用 G1 URDF + 标定板/自监督估计）；建立桌面平面与机器人基座坐标系。
    2. 用立体深度 + 分割/跟踪估计物体初始位姿；用真实动作（双臂关节、夹爪、pivot、lower_body）在 MuJoCo 中做 **运动学回放**（非全动力学），得到特权几何状态：EE-物体相对位姿、抓取闭合、桌面接触、可达性/IK 余量、姿态-臂展关系。
    3. 提取标签：阶段边界（夹爪开合 + 物体位移 + EE 路径 + 谓词变化）、谓词真值（holding/at/inside/upright/clear）、handoff readiness（下一阶段前置条件）、失败类型（滑脱/碰撞/够不到/超限）；与真实视频重投影对齐，人工抽检。
    4. 验证：重投影误差（px）、物体位姿误差（cm）、标签与人工/启发式一致性；不达标的任务不用。
  - **Tier B 外观孪生（可选）**：
    1. 用数据集多视角帧（或可获得的场景采集）重建桌面 3DGS 背景；机器人/物体用 G1 mesh/SAM3D 资产前景合成；颜色标定（LEGS 两阶段颜色校准思路）对齐部署相机。
    2. 反事实渲染：背景替换/光照、干扰物、未见物体（新 mesh/纹理/几何）、物体位置扰动、脚本化人手/手臂进入工作区（人为干扰）；每类生成少量、与真实混合。
    3. 用途：训练阶段/谓词 monitor 的鲁棒性、DataOps 增强、离线压力测试；**不**作为主策略训练集。
  - **5 类泛化轴映射**：

    | 泛化轴 | TwinLabel 做法 | 用于 |
    |---|---|---|
    | 位置变化 | 桌面/物体位姿扰动 + 几何回放 | 阶段/谓词/抓取鲁棒性 |
    | 干扰物 | 3DGS/2D 插入干扰物，难负样本 | 视觉前端/谓词抗干扰 |
    | 背景 | 3DGS 背景替换 + 颜色标定 | 视觉域随机化 |
    | 未见物品 | 新物体 mesh/纹理/几何 | leave-one-object-out 验证 |
    | 人为干扰 | 脚本化人手/手臂 mesh 进入 + 遮挡 | `HUMAN_YIELD/REACQUIRE` 状态与检测 |

  - **训练混合**：真实数据为主；Tier A 标签用于监督 monitor/谓词/阶段（不直接当动作标签）；Tier B 图像 ≤10–20% 起步，按 holdout 真机调比例；所有合成样本带来源标记，便于消融。
  - **离线评估**：PiL-World 式 chunk-wise 世界模型或几何孪生做相对排序（不报绝对成功率）；留出任务/物体/背景/场景做 OOD；真实小规模内部评测做最终 gate。
- **所需资源**：MuJoCo + G1 URDF；相机标定/立体工具；3DGS/SAM3D（可选，1 GPU 渲染）；811GB 数据存储；1–2 人×2–3 周；无实验室访问时优先 Tier A。
- **落地步骤**：
  1. 第 1–2 周：选 4–6 个代表任务（含高 pivot、插入、变形、人干扰）搭 Tier A 运动学回放 + 重投影验证。
  2. 第 3 周：抽检标签一致性；训练 monitor/谓词小头，离线对比纯真实标签 vs +TwinLabel。
  3. 第 4 周：若 Tier A 达标，试 Tier B 小规模渲染 + 颜色标定；做合成比例扫描。
  4. Kill gate：重投影/物体位姿/标签一致性不达标，或真实 holdout 无增益/负迁移 → 停 Tier B，只保留 Tier A 标签或完全回退。
- **验收标准**：重投影误差/物体位姿误差在阈值内；标签与人工抽检一致性 ≥85–90%；held-out 任务/物体上谓词/阶段指标提升；合成比例不导致真实退化；时间不超 3 周。
- **风险与缓解**：无实验室访问 → Tier A 几何回放为主，Tier B 可选；仿真动力学误差 → 只信几何/运动学标签，不信接触力；合成负迁移 → 小比例 + 标定 + 真实 holdout；相机标定缺失 → 用 URDF/自标定/人工标定，无法标定则不启用视觉合成。

#### IP-8 ContactPrimitive（机械臂；P2 时间盒）

- **动机**：Unlock、PlugCharger、PlugInEthernet、ArrangeTestTubes、SyringeWaterTransfer、ZipUp 等接触丰富；无力量反馈，纯端到端易卡住/滑脱。
- **与现有方案差异**：作为 SkillFSM 的阶段专家/原语，而非独立大模型；结合视觉伺服、小范围搜索、夹爪/EE 运动学信号与 PivotStage 按压姿态；不依赖力传感器。
- **技术方案**：插入（对准-小步推进-回退搜索）、旋转（Unlock/开盖，按视觉/EE 轨迹反馈）、按压/拉拔（小位移 + 停滞/位移检测）、拉链（夹持-拉-重抓）；每个原语有进入/退出谓词与时间盒；失败回退到 `REGRASP`/`HANDOFF_FIX`。
- **资源/步骤**：1 人×1–2 周；先做 2–3 个任务（Unlock、PlugCharger、ZipUp）离线/仿真；无增益即砍。
- **验收标准**：接触任务成功率/步骤分提升；不增加不可恢复卡死；动作平滑/安全。
- **风险**：无力量反馈导致按压过大/损坏；视觉遮挡；时间超支。缓解：小位移/限幅 + 停滞检测 + 视觉伺服 + 时间盒。

#### IP-9 PivotStage（移动操作；P1 新增）

- **动机**：UniBot 是桌面任务，但 G1 的 pivot/躯干/高度是示范中实际使用的自由度（OrganizeTools、OrganizeBookshelf、PickOutBatteries、PaperCupStacking、ZipUp、FoldTowel、Unlock、PackPhone 等）；忽略 pivot 会让 IK 贴限位/够不到/视野差；但 API 无基座里程计/IMU、无力矩，不能把基座平移当常规移动。
- **与现有方案差异**：不是 MotionWAM/OpenHLM 式重训 whole-body VLA（对 1s 调用预算太重），也不是简单把 pivot 当第 8 维回归；而是 **低频姿态阶段**：由几何可达性/任务阶段决定 lean/crouch/press/yield/recenter，优先可观测的躯干/高度，基座平移仅保守短脉冲；与 SkillFSM 阶段契约绑定。
- **技术方案**：
  1. **接口/可观测性**：`action.pivot` 7 维；`lower_body` 15 维含腰 yaw/roll/pitch，可用 FK 得到躯干姿态；height 可由腿关节 FK 估计；基座 vx/vy/angle_z 无观测反馈 → 视为开环，仅短脉冲 + 视觉验证，默认 0。
  2. **姿态阶段表**：

     | 阶段 | 触发（示例） | pivot/姿态目标 | 限幅/注意 | 典型任务 |
     |---|---|---|---|---|
     | `NEUTRAL` | 默认/换任务 | height 0.74；腰 pitch ~0.15；base 0 | 数据默认姿态 | 多数任务 |
     | `LEAN` | 目标超出舒适臂展/需俯视 | 腰 pitch +0.05–0.25；小 yaw/roll 对齐；height 0.65–0.74 | 不超腰 pitch 限位；先小步 | OrganizeTools、OrganizeBookshelf |
     | `CROUCH` | 低物体/桌边低位 | height 0.61–0.65；腰 pitch 适度 | 保持桌面净空/腿平衡 | PickOutBatteries、PaperCupStacking |
     | `PRESS` | 插入/按压/解锁/插拔 | 小幅前倾 + 慢速 EE 推进 | 无力量反馈：位移/停滞监测，异常回退 | Unlock、PlugCharger、ZipUp |
     | `YIELD` | 人进入/遮挡/非预期运动 | 双臂收安全姿；躯干直立/略后；base 0 | 不主动追人；不靠基座后退 | 人为干扰场景 |
     | `RECENTER` | 目标偏出视野/双手协调 | 小范围腰 yaw / 短脉冲 base yaw/vx | 仅视觉伺服 + 小限幅；能不用就不用 | 双手机械协调、远侧目标 |

  3. **控制架构（混合）**：
     - **几何姿态规划器（默认）**：由目标 3D 位姿（立体深度）+ G1 FK/工作空间/桌面净空，算出所需躯干俯仰/高度/基座小调整；作为确定性姿态目标，输出给底层/策略条件。
     - **学习 pivot 头（可选/残差）**：在策略动作头加 7 维 pivot 输出，采用 per-channel 归一化/分位数缩放、mask 近常量通道、stage-conditioned 训练；可只学残差并由几何规划器 gate；低置信回退零 pivot/NEUTRAL。
     - **数据**：UniBot 32 任务示范的 pivot 监督；WBT Dex1 仅作可选姿态先验（SMPL 动作需重定向，P2）。
  4. **安全限幅**：G1 腰 yaw ±2.618 rad、roll/pitch ±0.52 rad（[G1 29DOF URDF](https://github.com/unitreerobotics/unitree_ros/blob/master/robots/g1_description/g1_29dof.urdf)）；数据 height 约 0.61–0.74 m（超出需仿真/实测验证）；基座速度保守上限（如 |vx|,|vy|≤0.1–0.2 m/s、|ω|≤0.2 rad/s，短脉冲）；桌面/自碰撞/关节限位统一过 ArmShield QP；YIELD 时基座冻结。
  5. **伪代码**：

     ```python
     # 在每个阶段进入/更新时调用（低频）
     def posture_target(stage, target_pose_world, obs):
         if human_detected(obs): return YIELD
         if stage in INSERT_OR_PRESS: return PRESS_LEAN
         reach = ik_reachability(target_pose_world, torso=NEUTRAL, obs)
         if reach.ok and target_visible(obs): return NEUTRAL
         if target_low(target_pose_world): return CROUCH
         if reach.too_far_high(target_pose_world): return LEAN
         if target_out_of_fov(target_pose_world) and bimanual(stage):
             return RECENTER_SMALL  # 小 yaw / 短脉冲 base，视觉伺服
         return NEUTRAL

     # pivot 动作输出：几何目标 + 学习残差，按置信度 gate
     p_geo = posture_controller(posture_target(...))
     p_learn = pivot_head(features)
     p = p_geo + gate(p_learn.conf) * p_learn.residual
     p = armshield.clip_pivot(p)
     ```

  6. **先决条件检查（第 1 周）**：评测端是否执行 pivot？`pivot_3/4/5` 语义/单位/限位？基座是否允许平移、如何 reset/限速？`lower_body` 与 pivot 的关系？若 pivot 不执行/不安全 → 关闭 PivotStage（零 pivot/NEUTRAL），只保留关节/高度不变的安全姿态，转向臂端策略。
- **所需资源**：G1 URDF + 关节限位；MuJoCo + SONIC 或运动学回放（可选）；立体/物体位姿；1 人×2–3 周；GPU 训练 pivot 头（小）。
- **落地步骤**：
  1. 第 1 周：规则/语义确认；统计逐 episode pivot 频率与阶段分布；建可达性分析（哪些任务/目标需要 lean/crouch）。
  2. 第 2 周：几何姿态规划器 + 仿真可达性/桌面净空/平衡检查；零 pivot vs 规则姿态对比。
  3. 第 3 周：训练归一化 pivot 头/残差；接入 SkillFSM 阶段条件；ArmShield 限幅。
  4. 第 4 周：内部/官方小规模 A/B；高 pivot 任务重点看；若规则不允许则立即回退。
- **验收标准**：高 pivot 任务（OrganizeTools、OrganizeBookshelf、PickOutBatteries、PaperCupStacking 等）可达性/成功率提升或 IK 限位事件下降；无穿桌/自碰撞/失稳；YIELD 下无危险基座运动；零 pivot 回退可用；步骤分不劣化。
- **风险与缓解**：语义/执行不明 → 先确认，零 pivot fallback；无里程计 → 优先躯干/高度，base 短脉冲 + 视觉伺服；平衡/安全 → 小限幅 + QP + 仿真/真机低风险测试；数据不均衡 → 阶段条件 + 归一化 + 不全局放大；pivot 学习头误差 → 几何规划器 gate/残差。

#### 可选 P2：WBT Dex1 辅助预训练

UnifoLM-WBT-Dataset V3.0 有 12 个 Dex1 whole-body 任务（213 repo 中），但动作是 SMPL 24 节点 + wrist ref + hand，需重定向/WBC；与 UniBot 的 joint+pivot 接口不一致。仅在 PivotStage/全身姿态先验不足时，用 1–2 周做重定向可行性/表征预训练（视觉/姿态编码器），不直接混动作标签。

### 3. 训练与数据流

1. **真实数据**：32 HF 数据集按任务/阶段/成功类型切分；留出 episode 与任务/物体/背景做 OOD；训练集统计 pivot/动作归一化。
2. **阶段/谓词标签**：启发式（夹爪开合、物体位移、EE 路径）+ VLM 结构化解释 + TwinLabel Tier A 几何回放；人工校核 8–12 任务后扩到 32。
3. **策略训练**：基座模型选 FLUX 3 Action / UnifoLM-VLA / GR00T（按许可/算力/延迟实测）；动作头支持 joint + pivot + gripper；pivot 通道归一化/低方差 mask；阶段条件/阶段 token 注入（context-preserving 或轻量 adapter）；可选 handoff 辅助头。
4. **Monitor 训练**：冻结视觉特征 + 小头；谓词 BCE + handoff 排序 + 时序平滑；蒸馏可选。
5. **TwinLabel 混合**：Tier A 标签监督谓词/阶段；Tier B 图像小比例混训（先 ≤10%，扫描）；真实 holdout gate。
6. **DataOps**：阶段×任务均衡、难例加权、合成比例/课程；每轮记录数据来源与配比。
7. **离线评估**：阶段 F1/handoff 指标、PiL-World/几何孪生相对排序、真实小规模内部评测。
8. **部署**：单 checkpoint；SkillFSM 确定性逻辑 + monitor 头；ArmShield QP；ServeCache 8 端口；日志/回放。

### 4. 实验设计

**主实验矩阵**（若官方提交次数有限，先离线/内部真机，再选 2–3 个版本提交）：

| 版本 | 组成 | 目的 |
|---|---|---|
| B0 | 基座 VLA/WAM + TabTabTab 式子任务 orchestrator（或最强公开基线） | 基线 |
| B1 | B0 + SkillFSM（阶段契约 + 谓词 + handoff + 尾部整形 + 恢复） | 验证状态机主押注 |
| B2 | B1 + PivotStage（几何姿态 + 归一化 pivot 头/残差） | 验证移动操作/姿态 |
| B3 | B2 + TwinLabel（Tier A 标签 + 可选 Tier B 反事实） | 验证虚实迁移 |
| B4 | B3 + ArmShield + ServeCache | 验证安全/系统放大 |
| B5 | 完整（B4 + DataOps + 可选 ContactPrimitive） | 最终候选 |

**关键消融**：
- SkillFSM：去掉 handoff readiness（只留完成判断）；去掉尾部整形；去掉恢复子图；确定性谓词 vs 学习 monitor vs VLM fallback；`T_a=8` vs 16；阶段图粗细。
- PivotStage：零 pivot/NEUTRAL vs 规则姿态 vs 学习 pivot 头 vs 规则+残差；只躯干/高度 vs 含基座；不同任务族。
- TwinLabel：纯真实 vs +Tier A 标签 vs +Tier B 渲染（5–10–20%）；无颜色标定；无 human interference；leave-one-object/background-out。
- ArmShield/ServeCache：无 QP vs QP；无缓存 vs 缓存；批处理大小；超时 fallback；p50/p99。
- DataOps：无归一化 vs 归一化；无阶段均衡 vs 阶段均衡；合成比例扫描。

**指标**：
- 主指标：平均成功率、步骤分（官方口径）。
- 阶段：边界 F1、阶段准确率、handoff recall/precision、false advance、交接后卡死时间、恢复成功率。
- 接触/安全：夹爪 jam 检出、IK 限位/穿桌/自碰撞事件、滑脱/掉落、YIELD 响应时间。
- 姿态：高 pivot 任务成功率、可达性/IK 余量、桌面净空、基座漂移（视觉估计）。
- Twin：重投影误差（px）、物体位姿误差（cm）、标签一致性、合成比例、真实 holdout 退化。
- 系统：`get_action` p50/p99、超时率、显存、端口隔离错误、动作平滑度、安全干预率。
- 统计：配对 bootstrap / Wilcoxon；训练 3 seeds；官方 320 episodes 二项 95% CI 约 ±5pp（任务聚类/翻转率会放大）；内部 100/400 episodes 对应约 ±9/±4.5pp；预注册主要假设，避免多次偷看。

**Gate**：
- SkillFSM：阶段 F1 ≥0.80、handoff recall ≥90%、false advance ≤5–10%、长时程 +5pp；否则简化。
- PivotStage：确认 pivot 执行且安全；高 pivot 任务有增益/无退化；否则回退零 pivot。
- TwinLabel：标签一致性 ≥85–90%、重投影/位姿误差达标、真实 holdout 有增益；否则只留 Tier A 或停。
- ContactPrimitive：1–2 周内接触任务有增益；否则砍。

### 5. 12 周计划（建议）

| 周 | 工作 | Gate/交付 |
|---|---|---|
| W1 | 规则书面确认（pivot/立体/单模型/外部数据/步骤分）；8 端口评测桩；全量 pivot/阶段统计；阶段 schema v0 | 规则问答清单；统计报告；harness |
| W2 | SkillFSM 标注 8–12 任务；确定性谓词（立体/本体）；monitor 小头 v0；基线模型/延迟选型 | 阶段 F1/一致性初报；基线延迟 |
| W3 | SkillFSM 闭环（离线/仿真/内部真机）；尾部整形；恢复子图；消融 | Gate：F1≥0.80、handoff≥90%、false advance≤10%、+5pp |
| W4–W5 | PivotStage：可达性/姿态规划器 + 仿真净空/平衡；归一化 pivot 头/残差；与 SkillFSM 联调 | Gate：确认 pivot 执行；高 pivot 任务增益/无安全事件；否则回退 |
| W6–W7 | ArmShield + ServeCache：QP、jam、批处理、缓存、超时 fallback、8 端口压测 | 零限位/穿桌/自碰撞；p99 达标；隔离测试通过 |
| W8–W9 | TwinLabel Tier A（4–6 任务）→ 可选 Tier B；标签/增强 A/B | Gate：标签一致性≥85%、holdout 增益；否则停 Tier B |
| W10 | ContactPrimitive 时间盒；DataOps 归一化/采样/难例；全量消融 | 接触任务增益或砍；数据配比确定 |
| W11 | 全 32 任务训练/内部评测；失败分析；最终候选 | 单 checkpoint 合规检查；内部配对评测 |
| W12 | 最终提交/官方评测；8 端口压力与回放；总结 | 提交记录；失败分类与下轮计划 |

### 6. 风险矩阵（本轮更新）

| 风险 | 概率/影响 | 缓解 | 触发回退 |
|---|---|---|---|
| pivot 语义不明/评测端不执行 | 中/高 | 第 1 周书面确认；默认只动躯干/高度；pivot 头可选；零 pivot 回退 | 关闭 PivotStage，保持 NEUTRAL/零 pivot |
| 躯干/基座导致失稳/碰撞 | 中/高 | 小限幅 + ArmShield QP + 桌面/自碰撞 + 仿真/低风险测试；base 短脉冲 + 视觉伺服 | 冻结 base；仅小躯干/高度或零 pivot |
| 无基座里程计/IMU | 高/中 | 不用 base 做常规移动；优先可观测躯干/高度；视觉重定位/锚定 | base=0 |
| 固定 `T_a` 交接慢 | 高/中 | 阶段尾部整形；`T_a=8/16` 实测；阶段图粗化 | 选 `T_a=8` 或减少阶段 |
| 谓词/交接误判 | 中/高 | 确定性优先 + 多帧滞回 + 置信度 + 恢复子图 + 低频 VLM | 保守推进/人工规则兜底 |
| 单模型合规 | 中/高 | 单 checkpoint + 确定性 FSM；monitor 作为辅助头；VLM fallback 可关闭并申报 | 去掉外部模型/辅助模型 |
| TwinLabel 保真不足/负迁移 | 中/高 | Tier A 必做、Tier B 可选；小比例 + 颜色标定 + 真实 holdout；时间盒 | 停 Tier B，仅用 Tier A 标签或全停 |
| 8 端口延迟/吞吐 | 中/高 | 共享后端、批处理、缓存、量化、超时安全动作；p99 压测 | 降分辨率/减历史帧/降 batch |
| 夹爪卡死/无力量 | 高/中 | 命令-观测差监控 + UNJAM；ContactPrimitive 时间盒；保守按压 | 回退/换手/放弃阶段 |
| 评测噪声/过拟合 | 中/中 | 配对统计、多 seed、预注册、少而精官方提交 | 以离线/内部为主，不追噪声 |
| 标注/工程超时 | 中/中 | 8–12 任务先跑通；自动切段 + 抽样校核；P2 时间盒 | 砍 P2，保 P0 |

### 7. 开放问题与第一周清单

**必须书面确认**：
1. `action.pivot` 7 维语义/单位/限位；评测端是否执行；基座平移是否允许/如何 reset/限速；`lower_body` 与 pivot 的对应。
2. `cam_left_high`/`cam_right_high` 是否为已标定立体对；能否给内参/外参；`obs_delta_indices` 是否按观测键独立配置。
3. 单模型边界：确定性状态机、同 checkpoint 辅助头、外部 VLM/小模型低频 fallback、外部数据/预训练模型是否允许。
4. 步骤分公式；5 类泛化在每任务 10 次中的分配；N 是否固定；人为干扰是否可接触机器人/物体；安全边界/重置行为。
5. `action_chunk_size` 是否严格一次执行完整 `T_a`；是否允许更短返回/中途回调；夹爪命令范围/动作合法性校验。
6. 任务 prompt 是否与数据集一致；是否有开发集/验证集/本地评测工具；FLUX 3 Action / UnifoLM 许可。

**第一周工程清单**：
- 8 端口 harness（隔离、延迟注入、超时、动作校验、日志回放）。
- 32 任务 pivot/阶段/时长统计；选 8–12 代表任务（OrganizeTools、OrganizeBookshelf、PickOutBatteries、PaperCupStacking、FoldTowel、ZipUp、Unlock、PlugCharger、HangCup、ArrangeTestTubes、SyringeWaterTransfer、StorePaddle）。
- G1 URDF/限位 + MuJoCo 运动学回放原型；立体标定/深度原型（若标定可得）。
- 基线模型推理延迟/显存/许可核查；`T_a=8/16` 延迟估算。
- 阶段 schema/谓词库/恢复状态 v0 + 标注规范。

### 8. 来源清单（检索日期：2026-12-21）

**官方/数据/头部方案**
- https://unibot.unitree.com/
- https://unibot.unitree.com/challenges.html
- https://unibot.unitree.com/leaderboard.html
- https://unibot.unitree.com/runs.html
- https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- https://github.com/unitreerobotics/unibot_submission
- https://github.com/unitreerobotics/unitree_ros/blob/master/robots/g1_description/g1_29dof.urdf
- https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/stats.json
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_OrganizeTools/raw/main/meta/stats.json
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Stock_Beverages_On_Shelves
- https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge
- https://tabtabtab.ai/blog/unibot-challenge
- https://huggingface.co/collections/unitreerobotics/unifolm-wbt-dataset-v30-6b1a144e15b8dddf45816f8b
- https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Dex1_Pick_Up_Bowl_And_Put_In_Another_Bowl
- https://unigen-x.github.io/unifolm-vla.github.io
- https://github.com/unitreerobotics/unifolm-world-model-action
- https://huggingface.co/blog/black-forest-labs/flux-3-action
- https://bfl.ai/models/flux-3-action

**状态机/长时程**
- https://arxiv.org/abs/2609.20791 (StageGuard)
- https://arxiv.org/abs/2608.16172 (SparkVLA)
- https://arxiv.org/abs/2611.37013 (Beyond Global Instructions / stage manager)
- https://arxiv.org/abs/2607.06256 (Semantic Handoff Failures)
- https://arxiv.org/abs/2611.26596 (PGX)

**虚实迁移**
- https://arxiv.org/abs/2606.01458 (LEGS)
- https://hojjunekim.github.io/legs/
- https://arxiv.org/abs/2612.21930 (InSpatio-R2S2R)
- https://arxiv.org/abs/2611.25251 (WEVO)
- https://arxiv.org/abs/2609.21817 (sim-to-real pipeline)
- https://arxiv.org/abs/2606.05773 (PiL-World)

**移动操作/全身**
- https://arxiv.org/abs/2606.09215 (MotionWAM)
- https://arxiv.org/abs/2611.37025 (IMPEL)
- https://arxiv.org/abs/2606.22174 (OpenHLM)
- https://arxiv.org/abs/2511.07820 (SONIC)
- https://github.com/NVlabs/GR00T-WholeBodyControl

**分块/推理**
- https://proceedings.neurips.cc/paper_files/paper/2025/file/300ccb2187dedd4edcc07f7e76d8e553-Paper-Conference.pdf (RTC)
- https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf (REMAC)
- https://openaccess.thecvf.com/content/CVPR2026/papers/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf (AAC)

### 9. 一句话押注

当前最值得押注的是 **SkillFSM（谓词门控的技能状态机 + 交接就绪 + 固定 `T_a` 下的 chunk 尾部安全交接）**，以 **PivotStage** 作为它的显式姿态阶段、**TwinLabel** 作为离线特权标签与反事实引擎；ServeCache 与 ArmShield 是低成本放大器。
<!-- ARTIFACT:END -->