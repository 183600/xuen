# 产物区（UniBot 主题 v7 · 承接 v6；灵感词：轨迹优化 / 容错控制 · 检索日期 2026-12-24）

> 承接 v6（`UnifoLM-WLA-1.0-Base` 单 checkpoint；C15 共享信念 + C11 执行 + C16 合规壳 + C17 离线合约 + C18 离线 SMDP + C19 对象账本）。本轮不换主推、不推翻单模型/延迟/许可证硬约束：把“轨迹优化”收敛为 **C20 推理期确定性轨迹约束投影/滚动时域重排 + 离线轨迹评测/重定时/可选 waypoint 标签**，把“容错控制”收敛为 **C21 确定性 FDI + 降级阶梯 + 硬覆盖 + 备份轨迹**；升级 C15/C18/C19/C5/C16/C11/C17，C14 为 C20 可选候选源，C3 仍条件降权，FLUX 3 Action 仍为 E2 备选而非默认底座。
> 本任务提示称“第 1 轮”，本文按承接 v6 的增量迭代 v7 处理。

## 0.032 执行摘要（先看这 8 行）

1. **主推不变**：`UnifoLM-WLA-1.0-Base` 是唯一在线 checkpoint；C15 继续输出相位/完成终止/进度/卡住故障/下一子任务/动态 mask，并可选增加短时 waypoint/进度证据与故障不一致证据（可弃权，不作安全依据）。
2. **新 C20 ★（轨迹约束投影/滚动时域重排）**：默认 K=1，对 WLA 原始动作块做训练无关的确定性 tube-QP/最小 jerk 投影：速度/加速度/jerk、工作空间、桌面净空、关节/夹爪速率、近似自碰撞；夹爪指令不变、用最后两条已交付指令作边界条件、限制相对名义轨迹偏离（tube）；求解失败/不可行回退原始动作或 Safe-Hold。可选 K>1 时用 C15/C19/轨迹代价重排同 checkpoint 候选。离线轨迹优化只做评测/重定时/标签/消融，不引入在线模型。
3. **新 C21 ★（容错控制监督器）**：类型化故障 P/S/A/N/M/E；多源残差 EWMA/CUSUM+持续计数+迟滞；独立通道隔离；D0 NOMINAL / D1 PERCEPTION / D2 ACTUATION / D3 SERVICE / D4 CRITICAL 降级阶梯；合法动作硬掩码；关键故障 0 步拦截；权限 C21 > C16 > C20 > C18/C15/C19 > WLA；确定性备份原语 `SAFE_HOLD/SAFE_RETRACT/OPEN`；关键故障锁存、恢复预算有限、禁止在线学习。
4. **故障感知 C18**：SMDP 状态加入故障后验、降级等级、恢复预算、备份裕度；动作被 C21/C17 掩码；奖励加入安全/掩码违规/无效恢复惩罚；故障注入数据离线训练；仍不做在线 RL；Q 头必须同 checkpoint 或蒸馏。
5. **可信 C19 账本**：对象/关系带 `fresh/stale/invalid`、confidence、last_seen、source；C21 隔离故障时立即标记失效；只有 fresh 条目可用于 REGROUND、C20 软目标、C11 重定位；防止用旧记忆盲目重定位。
6. **C5 + C20 联动**：WLA H=30、τ=15/10；FLUX 备选 H=32/τ=16；C20 在计划生成时投影整块并缓存，chunk 边界用最后两条已交付指令重投影前缀；C21/C15/C18/C16 事件触发缓存失效；不双份平滑、不越过夹爪切换、不在真机 4-tap 滤波前后重复统计。
7. **轨迹与 FTC 证据**：Groove 证明训练无关 tube-QP 可把 jerk 降 16–43% 但成功率 CI 跨 0；POTR 证明信任域修正有效但需进模型去噪；TCoT/SPR 支持轨迹/进度监督与恢复但需额外训练；SmoothVLA 平滑正则的负结果警示不能盲加 loss；FTC 综述/主动推理/MPIC 支持 FDI+独立源隔离+降级重构+分层权限；TabTabTab 的夹爪指令-观测不一致、动作反转、setup bug、17% 场景翻转支持确定性故障壳与统计纪律。
8. **明确不做**：在线 LLM/VLM/扩散/检测器/跟踪器/独立动力学模型/在线接触轨迹优化；在线 RL；用 smoothness loss 直接微调而不做配对消融；32 任务逐任务 bundle；把 TabTabTab 单次现场分当官方榜；把 RoboColosseum/T6/第三方 benchmark 当 UniBot 32 任务结果；默认换 FLUX 底座（先过许可证/E2）。

## 0.033 本轮证据卡（F1–F23；v6 F1–F13 沿用，F14–F23 为本轮新增）

| 编号 | 来源（检索 2026-12-24） | 核实到的事实 | 对 v7 的影响 |
|---|---|---|---|
| F1–F13 | 同 v6（官方榜/挑战页/HF/提交仓库 PR #1/TabTabTab/found34/WLA/FLUX/RoboColosseum/RL/记忆文献） | 官方 8 模型榜经 `r.jina.ai`；直连 leaderboard JSON/HTML HTTP 567；32 任务/32k eps/169h；每任务 10 次、5 类泛化各 2 次、180s；提交仓库 2 commits，9 项 conformance 来自 PR #1（open 未合入）；TabTabTab 31.6%/52.1 为单次现场；子任务提示 0.19→0.76、终止判断 17%→90%、4-tap 滤波、方向反转 61–69%、夹爪指令-观测不一致、17% 场景翻转；WLA 6B Apache-2.0、3 路图/60D/54D/chunk30/BGR；FLUX 7B Kommunity License；found34 仅 MIT/live flights CC-BY-4.0 | 主推/单模型/延迟/统计纪律不变；E1 继续确认单模型/后处理/许可；结果不混口径 |
| F14 | TCoT（AAAI 2026，DOI 10.1609/aaai.v40i8.37577） | 统一 VLA 加入全局/局部层次轨迹 CoT + Global-Local Switching Recovery，训练失败检测显式恢复；摘要称较基线 28% 提升，多任务共享收益（OpenVLA 4%→8%） | 支持轨迹/子目标表示与失败恢复；但需额外训练/数据，非 UniBot，只借结构不借结论 |
| F15 | FLARE（CVPR 2026，arXiv 2608.26645） | Retry（扰动+桥接演示）+ Reset（离线 MLLM 分析 OOD、收集对象中心 reset 技能、在线 MLLM 仲裁）；自报平均 84.0%、较 π0.5 +11.8pp | 支持离线失败分析 + retry/reset 合约；在线 MLLM 违反单模型，禁止直接采用 |
| F16 | RePO-VLA（arXiv 2605.09410，预印本） | 成功/恢复/失败轨迹做恢复感知初始化、进度语义值函数、值条件精化；FRBench 对抗成功 20%→75%、真实最高 80%；部署不用在线检测器/启发式重试 | 支持离线恢复数据/值条件同 checkpoint；自设基准/自报需谨慎 |
| F17 | SPR（arXiv 2603.09292，预印本） | 进度感知 VLA 预测未来 2D 子目标轨迹；子任务计数异常 + 计划停滞检测触发 rewind（N=3）；LIBERO 较 MolmoAct +5%、OOD 更稳 | 支持 C15 进度/轨迹监控与 C18/C11 rewind；2D 轨迹≠真机 3D 接触 |
| F18 | DEFT（arXiv 2602.02895，预印本） | 执行器故障下 embodiment/task 条件化扩散轨迹生成 + 关节/接触/表面约束；自报 unconstrained 99.5% vs RRT 42.4%、constrained 46.4% vs diff IK 30.9%；真实 7-DoF 零样本未见故障 | 支持 fail-active/受限轨迹/备份设计；在线扩散模型不允许，只借概念与约束 |
| F19 | Groove（arXiv 2609.13695，预印本） | 训练无关推理期 QP 调节器：1 cube + 13 方向约束集 tube，最后两条已交付指令作边界条件，保持夹爪；LIBERO jerk −33.02%/−43.42%（平移/旋转），成功率 95.75% vs 93.75%（CI 跨 0）；UR5e jerk −16.39%/−19.49%、电流 slew −29.09%，成功率 46%→52%（CI 跨 0） | 直接支持 C20 形态；成功收益证据弱，G9 以 jerk/约束/非劣为主；非 UniBot |
| F20 | POTR（arXiv 2605.24433，预印本） | flow 策略中先验修正正交信任域引导；π0.5/LIBERO 成功率 0.497→0.520，chunk 切换 L2 最大跳变 −22.5%，峰值 jerk −8.7% | 支持 tube/信任域限制修正方向；需进入去噪/模型内部，仅作同 checkpoint 可选增强 |
| F21 | SmoothVLA（arXiv 2603.13925，预印本）与负结果（Frontiers in Neurorobotics 2026，10.3389/fnbot.2026.1890245） | SmoothVLA 用 jerk 物理先验奖励做 RL 后训练，自报 LIBERO 平滑度 +13.8%；负结果在 SmolVLA+LoRA 加时序平滑正则+chunk 辅助，30k steps 四套件 macro 成功率 10.9%→3.5%，平滑正则把轨迹 jerk 0.59→1.69 RMS，推理期 temporal ensembling 更强 | 禁止盲加 smoothness loss；优先推理期确定性调节；任何训练侧平滑必须 E13 配对消融 |
| F22 | FTC 综述（Eng. Appl. AI 2026，10.1016/j.engappai.2026.116367）、主动推理感觉故障（arXiv 2104.01817）、MPIC 故障处理（RA-L 2025，10.1109/lra.2025.3592069）、实时关节诊断（ICICR 2026，10.1109/icicr69256.2026.00045）、关节锁死重构（JINT 2021，10.1007/s10846-021-01317-1）、AI 故障管理综述（AI Review 2025，10.1007/s10462-025-11327-2） | FTC 分类（被动/主动/混合、模型/信号/数据驱动、FDI+重构、优雅降级/性能区域）；主动推理用本体/视觉独立残差隔离并把故障传感器精度置零；MPIC 三层+Fault Event Pipeline 前后向恢复；实时关节诊断 85ms 检测/92.3% 准确率+速度连续；关节锁死用冗余重构 | C21 的 FDI、独立残差、降级阶梯、权限分层、速度连续备份的依据；均为工业/仿真证据，需 E10 在 UniBot 接口验证；无动力/力信息时用视觉/本体/服务残差替代 |
| F23 | CoFreeVLA（arXiv 2601.21712，预印本） | 双臂 VLA + 轻量短时自碰撞风险估计（本体+视觉+候选动作），风险门控与风险引导恢复；5 任务/6 主干碰撞率 0.54→0.23、成功率 0.45→0.61 | 支持 C20/C21 的自碰撞近似/门控；其学习估计器不允许在线外挂，只能确定性几何近似或同 checkpoint 蒸馏 |

> 口径说明：F14–F23 多为预印本/会议摘要级证据，自报/第三方基准结果不直接等同于 UniBot 32 任务官方榜；F19 的 success CI 跨 0 与 F21 的负结果说明轨迹平滑收益不稳健，必须走 G9 非劣/安全优先与 E13 配对消融。v6 F1–F13 不在本轮重抓官方页，仍受 HTTP 567/登录墙限制。

## 0.034 创新点清单 v7

状态：**★主推** / **○候选/支撑** / **↓降权**。

### 0.034.1 新增与升级详卡

| 点 | 动机与与 v6 差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|
| **C20 轨迹约束投影/滚动时域重排 ★（新增）** | v6 只有 C18 宏决策 + C11 模式，原始 chunk 仍可能 jerk/超限/边界跳变/轻碰；在线非线性 MPC/接触优化不可行，额外模型违规。差异：训练无关确定性 tube-QP/最小 jerk 投影 + 可选同 checkpoint K 候选重排；离线轨迹优化只做评测/重定时/标签 | 小规模 QP（OSQP/投影梯度/闭式最小 jerk）或分段投影；约束仅用状态/公开运动学（速度/加速度/jerk/工作空间/表净空/关节限位/近似自碰撞）；夹爪不变；失败回退原块/ Safe-Hold；CPU 预算目标 <10ms p95（实测锁定）；K=1 默认，K>1 仅在 C14 且延迟通过 | 0 GPU 训练（若 Waypoint 标签让 C15 同 checkpoint 训练另计）；1 工程师周 QP+标定+回放；CPU 基准；需 E2 运动学/桌面标定 | ① E1 确认动作后处理允许；② E2 读关节/EE/pivot/表高/限位；③ 实现 tube-QP + 边界条件 + 夹爪保护；④ E13 回放/真机滤波后测 jerk/违规/成功非劣；⑤ E7 接 C5 短服务与缓存一致性；⑥ 可选 C14 K 重排消融 | 运动学近似偏离接触成功路径；与 4-tap 滤波叠加产生滞后/振荡；求解超时/失败；约束标定错；平滑不提升成功；过度偏离触发生成器语义漂移 |
| **C21 容错控制监督器 ★（新增）** | v6 C16 偏合规/接口/延迟与若干故障检测；缺少统一 FDI、故障隔离、降级阶梯与备份权限。差异：类型化 P/S/A/N/M/E、多源残差+迟滞/持续计数、独立源隔离、D0–D4、硬覆盖与确定性备份原语、恢复预算/锁存；不依赖学习策略自省 | 纯 Python/CPU 状态机 + EWMA/CUSUM + watchdog/哈希/一致性残差；无新权重；备份 `SAFE_HOLD/SAFE_RETRACT/OPEN` 用 C20 保守投影/限幅；关键故障 0 步拦截；需 E10 故障注入校准阈值 | 0 GPU；约 2 工程师周（状态机、注入框架、8 端口压测、日志）；CPU/日志盘；少量真机安全测试 | ① E1/E2 明确故障源与可用状态；② 定残差/阈值/隔离矩阵；③ 实现 D0–D4 与权限覆盖/锁存/防抖；④ E10 注入单/复合故障，测隔离/泄漏/误报；⑤ E5 接入 C18 掩码与 C11 原语；⑥ 真机低频安全验证 | 误报导致频繁 Safe-Hold 反而降分；漏检或隔离错放大故障；无深度/力时备份轨迹二次碰撞；阈值依赖真机；端口/时钟异常；人工干预误判 |
| **C15 ↑** | v6 已有相位/终止/进度/卡住/下一子任务/动态 mask；本轮加可选 waypoint/短时轨迹证据与故障不一致证据，给 C20 软目标与 C18 进度异常；不承担安全判定 | 同 checkpoint 特征 + 小头（≤30M）；waypoint 标签来自演示/轨迹/关键点；先冻结特征再联合 LoRA；校准/弃权；不可用即关闭 | E9 约 30 GPU·h；32 任务标签（口径待 E1） | ① 扩 waypoint/冲突标签；② 冻结特征小头；③ E9 消融（无/有 waypoint，故障/扰动留出）；④ 仅高置信输出供 C18/C20/C21 参考 | 2D/3D 轨迹标签噪声；对真机接触无效；增加头延迟；把推断当真值；与 C21 残差相互误触发 |
| **C18 ↑** | v6 离线 SMDP 状态只含信念/账本/时间/故障统计；本轮加入故障后验、降级等级、备份裕度，动作由 C21/C17 掩码，奖励加入掩码/安全/无效恢复惩罚；支持故障注入数据训练 | 仍表格 DP/IQL/CQL 小 Q 头或规则；离线数据含故障注入回放；状态离散/嵌入；在线仅 argmax+掩码；退回确定性 DP/Safe-Hold | CPU/1 GPU 离线；合成/注入回放；found34 仅 eval | ① 扩状态/掩码/奖励；② 用 E10 注入故障标注；③ E5 配对固定阈值/DP/CQL，按任务/场景/故障留出；④ 过 G3 再并入 checkpoint | 故障状态稀疏/分布外；Q 对掩码边界高估；与 C21 权限冲突/重复；恢复预算被奖励投机 |
| **C19 ↑** | v6 是对象/容器/关系+置信度；本轮增加 `fresh/stale/invalid`、source、故障期失效传播；禁止用无效账本重定位/驱动 C20 | v0 JSON 状态机，0 GPU；失效规则确定性；v1 小头同 checkpoint；故障时按 C21 标记 | 0 GPU（v0）；20–40 GPU·h（v1 可选） | ① 扩 schema 与失效规则；② E11 正常/故障回放；③ C18/C20 只读 fresh；④ G6 增加污染/恢复测试 | 失效不足导致旧记忆误导；过度失效使任务无可用记忆；v1 只背场景 |
| **C5 ↑** | 保留 Plan-Cache/Short-Serve H=30/τ=15/10；本轮处理 C20 前缀重投影/chunk 边界连续性与故障失效；不双份平滑 | 每端口缓存；C20 对计划生成时整块投影，chunk 边界用最后两指令重投影前缀；事件失效；若接口要求恒定 chunk 则固定短配置；p95/jitter 压测 | 1 GPU 基准日 + CPU 日志；无需重训 | ① E2 确认 chunk 长度接口；② E7 压测 τ=5/10/15/30 + C20 组合；③ 注入 C15/C18/C21 失效；④ 对照真机 4-tap 滤波后行为 | 缓存尾部与重投影前缀不一致；事件并发双峰延迟；C20 超时占预算；C21 频繁失效导致抖动 |
| **C16 ↑** | 保留 9 项 conformance/8 端口/延迟/动作统计/4-tap/夹爪-观测检测；本轮为 C21 提供残差/时钟/端口状态/求解器健康，增加后处理与本金预算审计、许可证账本 | 纯 Python/CPU；9 项 PR #1 测试为 CI 起点（保留来源/未合入状态）；扩展故障注入 | 0 GPU；1–2 工程师周 | ① 9 项测试+扩展；② 8 端口并发/隔离；③ 统一心跳/时间戳/端口哈希/求解器状态；④ 后处理/延迟预算与版本化；⑤ 许可 manifest | 隐藏评分/接口变化；测试来自未合入 PR；后处理被规则禁止；延迟统计口径与真机不符 |
| **C11 ↑** | 由 C18 执行器升级为 C18/C20/C21 的确定性执行器，新增 `safe_retract`/备份原语、速度连续/限幅；不含逐任务阈值 | Python 状态机+共享原语；无新网络；权限覆盖清晰；重定位仅用 fresh C19 | 1 GPU·天回放；found34 仅 eval | ① 定原语/转移/限幅；② 接 C18/C20/C21；③ E5/E10 回放测一致率/误报/安全；④ 真机安全 hold/retract 验证 | 备份轨迹在未知环境碰撞；原语覆盖不足；频繁切换/振荡；修复动作使状态更差 |
| **C17 ↑（合约 v3）** | v6 合约有子任务/终止/里程碑/三级提示；本轮加故障/降级规格：允许降级模式、单臂/夹爪故障替代子任务、安全位/撤回位、轨迹 limits、故障注入测试与恢复预算 | 离线 LLM/规则 + JSON schema；带 source/confidence；用演示/视觉/T06 校验；人工兜底；不进在线路径 | 1 GPU×1–2 天离线；32 任务批量 | ① 扩 v3 schema；② 生成 32 份提案并校验；③ 加故障注入场景与轨迹约束；④ E9/E10/E13 使用；⑤ 低置信仅测试 | LLM 幻觉/错谓词放大恢复投机；官方评分粒度不符；故障规格过度约束正常动作；无真值任务多 |
| **C14 =** | 同 checkpoint K 候选；本轮可作 C20 重排候选源，但默认 K=1 | 同模型采样/前缀/温度；C15+C19+C20 代价重排；不跨模型 | K 倍推理；1 GPU 基准 | E8 测 K=1/2/4 净增益与 p95；不达标保持 K=1 | 延迟抖动；候选相关；C20 重排收益不抵推理成本 |

### 0.034.2 保留/降权/归档

| 点 | v7 处理 | 摘要 |
|---|---|---|
| C3 RL 残差 | ↓ 条件候补 | 不做在线 RL；仅 E12 可信 sim 子集 + 离线残差 RL + 蒸馏迁移成立才启用；TabTabTab 32 任务 sim RL 失败为警示；sim-real gap 超阈值即 kill |
| C6 指令鲁棒性 | ↓ 保持 | 不大量造同义句；留出转述/整任务/子任务/错误子任务/故障降级表述对照 |
| C9 世界模型 | ↓ 保持 | 不建独立 RGB 视频世界模型；复用 WLA 动态 mask 给 C15 自校验 |
| C1 数据/版本/许可 | ★ 保留扩项 | 32 数据集 license/revision 审计、32k vs 33k 对账、WLA/FLUX/模板/found34 许可账本、**动作后处理/C20 QP/C21 监督申报与 CPU 预算询问** |
| C2 外观/背景泛化 | ○ 保留 | 5 类泛化变体与干扰注入；优先评测与轻量增强；注意相机/颜色通道与 C21 残差校准 |
| C13 EvalBandit | ★ 保留 | 每日时段多配置；arms 含 WLA/FLUX、τ、C15 阈值、C18 版本、C20 tube/权重、C21 阈值；加入 17% 翻转率与约 100 eps 功效纪律 |
| C12 仿真复刻 | ○ 低优先 | 仅 E3/E12 暴露明确缺口时试点；不作为 RL 前置主项 |
| C4/C7/C8/C10 | 归档/并入 | C4/C8 作 SceneKeeper 组件；C7 语料/双臂先验拆入 C1/C15；C10 并入 C16 |
| found34 bundle | 禁止复制 | 32 任务独立 bundle/路由为反例；live flights 仅回放/诊断；许可 CC-BY-4.0；自报非官方 |

## 0.035 主推方案 v7 架构与伪代码

### 0.035.1 在线路径（单 checkpoint + 确定性壳）

```text
PolicyService（每端口一实例/共享后端按端口隔离）
obs(4 RGB [480,640,3] + 43D state + lang)
  ─▶ C16.validate / RGB↔BGR / token / port-hash / train-serve parity
  ─▶ C21.residuals + watchdog + 模式判定（D0–D4）
        ├─ 关键故障/超时/非法 → 直接 C11 SAFE_HOLD / SAFE_RETRACT（跳过学习层）
        └─ 正常/降级继续 → 构建合法动作/模块掩码
  ─▶ WLA-1.0 单 checkpoint 前向（若允许继续）
        ├─ action plan (EE 21D 或 joint 23D；H=30 / 微调配置；K=1 默认)
        ├─ C15 共享信念头 → b_t = (phase, p_done/term, progress, stuck/fault, next, dyn_mask, [waypoints])
        └─ C19 v1 可选 slot/map 头 → L_t（v0 为确定性 JSON 账本）
  ─▶ C18 元控制器（边界：τ 步 / C15 事件 / C21 故障变化 / 时间阈值 / C20 失败）
        u_k ∈ {CONTINUE(τ), SWITCH, RETRY, REGROUND, SAFE_HOLD} ∩ valid_mask(C21,C17,d,L)
  ─▶ C11 执行层：shared primitives normal/regrasp/reposition/reground/recover/safe_hold/safe_retract
  ─▶ C20 轨迹投影/调节（确定性 tube-QP；边界条件=最后两条已交付指令；夹爪不变；
        约束速度/加速度/jerk/工作空间/表净空/关节限位/近似自碰撞；备份裕度检查；
        失败→原块或 C21 Safe-Hold；可选 K>1 候选重排）
  ─▶ C5 Plan-Cache/Short-Serve（H=30/τ=15/10；缓存尾部；异步预取；事件失效；前缀重投影）
  ─▶ C16.sanitize / 动作统计 / 延迟与 4-tap parity / 日志 → pack(action_chunk, token)

离线（不进入 get_action 网络/import 路径）：
  E1 数据/许可/规则 ─▶ C17 合约 v3（子任务/终止/里程碑/故障降级规格/轨迹 limits）
  ─▶ C15 waypoint/标签提案 + C18 故障感知奖励/离线数据
  ─▶ E13 离线轨迹优化/重定时/评测指标（抖动/限位/净空/备份裕度，不作在线策略）
  ─▶ E10 故障注入回放（type P/S/A/N/M/E）→ C21 阈值校准 + C18 故障状态
  found34 live flights（仅 eval）─▶ E5/E6/E10/E11/E13 回放诊断
  E12 可信 sim 子集 ─▶（仅条件）C3 残差 RL ─▶ 蒸馏进 WLA checkpoint
```

### 0.035.2 C20 轨迹调节伪代码

```text
# 输入：u_nom[1:H, d]（WLA 原块），h_prev[-2], h_prev[-1]（最后两条已交付指令）
#       state/limits/workspace/table_z/URDF 近似（E2 标定；缺失则仅用可靠子集）
# 阶段 A（默认 K=1，纯确定性）
candidates = [u_nom] + optional C14.same_checkpoint_samples(K-1)
for u in candidates:
    # 夹爪/pivot 语义：夹爪维度不优化；pivot 按接口规则锁定
    u_arm = u[:, arm_dims]; u_grip = u[:, grip_dims]
    # 线性/二次约束：差分速度/加速度/jerk、位置盒、关节限位、表净空、近似自碰撞
    # tube：累计位置与名义累计位置 L1 偏离 <= rho_t（接触/接近段收紧）
    # 备份裕度：执行前缀状态须满足 backup_feasible(state, SAFE_HOLD/SAFE_RETRACT) = true
    u_star = solve_tube_qp(u_arm, h_prev[-2:], constraints, weights, deadline_ms)
    if failed/infeasible/numerical:
        u_star = u_arm  (raw fallback)
    score = J_traj(u_star) + (K>1 ? J_task(b_t, L_t_fresh, u_star) : 0)
select best valid candidate; if none or backup margin < threshold:
    return C21.SAFE_HOLD or SAFE_RETRACT
# 输出：夹爪保持原值；u_final = concat(u_star_arm, u_grip)
# 统计：在真机 4-tap 滤波之后度量 jerk/成功率；在滤波之前仅记录指令层
# 注意：与 C5 缓存组合时，计划生成阶段投影 H 步并缓存；chunk 边界重投影前 τ 步；
#       夹爪切换/C18 宏动作/C21 故障事件使缓存失效并重新规划
```

### 0.035.3 C21 容错监督器伪代码

```text
# 每端口状态：mode d∈{D0..D4}, fault state, timers, counters, latch, recovery budget
residuals = {
  P: camera_black/frozen(color_stats, frame_hash), C19-vs-vision conflict, C15 mask/phase anomaly,
  S: NaN/Inf/range/jump z-score, joint offset continuity,
  A: action reversal/jerk rate, clipping/saturation, gripper_cmd_vs_obs EWMA, arm lock/limit,
  N: deadline_margin, timeout, duplicate/out-of-order token, port_hash mismatch, solver_status/timeout,
  M: WLA NaN/constant output, C15 confidence collapse, C14 degeneracy,
  E: operator override, dropout/collision cues, remaining-time critical
}
detect/isolate:
  for each fault type f in P/S/A/N/M/E:
      r = residual(f)                         # 多源独立残差
      suspicious = CUSUM/EWMA(r) over threshold AND persistence >= N_f (hysteresis)
      isolate by cross-source residual matrix (vision vs proprio vs service vs model)
      f_hat = most likely fault; confidence = calibrated score (healthy replay bound)
transition ladder (with minimum dwell + hysteresis; critical latches):
  if any critical fault (NaN/limit/illegal token/solver fail/port crosstalk):
      d = D4; trigger deterministic SAFE_HOLD/SAFE_RETRACT; latch until reset
  elif camera/state degraded & remaining sources usable:
      d = max/merge(D1); mark affected C19 stale/invalid; mask actions needing lost view; invalidate C5
  elif actuator/gripper degraded:
      d = D2; restrict workspace/velocity/healthy arm; retry <= budget; else SAFE_HOLD/RETRACT
  elif service/latency/cache anomaly:
      d = D3; disable async prefetch/short-cache; fixed safe short chunk or hold; reject bad tokens
  else:
      d = D0 (or recover with bounded hysteresis)
authority:
  C21 can override C18/C20/C15/C19/C11/WLA; C16 validates/deadline; C11 executes primitives
valid_mask = allowed_actions(d, f_hat, C17.contract, fresh(C19), backup_margin)
recovery budget: per fault window RETRY<=1 (or smaller per C17); D4 no auto-recovery
```

### 0.035.4 C18 故障感知离线 SMDP（伪代码）

```text
s_k = [b_t, L_t(with validity), remaining_steps, f_hat, d, last_mode, action_stats, backup_margin]
U_valid(s_k) = allowed_macros(f_hat, d, C17.contract, fresh_entries(L_t))
u_k ∈ U_valid ∩ {CONTINUE(tau), SWITCH, RETRY, REGROUND, SAFE_HOLD}
r_k = Δmilestone + success_bonus - c_time*Δsteps
      - c_switch*1[SWITCH/RETRY/REGROUND] - c_safety*unsafe
      - c_mask*1[invalid_mask] - c_rec*1[futile_recovery]
offline D = demos ∪ replay_failures ∪ perturbed ∪ fault_injected ∪ (optional) trusted_sim
  labels from C17 v3 milestones/termination/fault specs + visual evidence; source/confidence
  train tabular DP / IQL / CQL small head; split by task/scene/fault type; found34 only eval
online: u_k = argmax_{U_valid} Q(s_k, a); low confidence/out-of-domain → deterministic rule/Safe-Hold
if learned head: merge into WLA checkpoint or distill; else keep deterministic DP
```

### 0.035.5 C5 Plan-Cache 与 C20/C21 交互

```text
on_request(obs, token):
  C16.validate(obs, token, port_hash, parity)
  d, f_hat = C21.update(residuals, obs, token)        # may override before plan
  if d == D4 or critical fault: return C11.SAFE_HOLD/RETRACT (skip WLA)
  if cache.valid and not cache.invalidated and not decision_boundary(obs):
      action = cache.head
  else:
      plan = WLA.plan(obs, lang, mask=valid_mask)     # H=30（FLUX 备选 H=32）
      plan = C20.project(plan, boundary=h_prev[-2:], limits, tube, backup_check)
      cache.apply(plan, tau)                          # tau∈{15,10}；FLUX 16
  if C15 phase/termination event or C18 macro change or C21 fault change or C16 parity anomaly:
      cache.invalidate(); resp. C21 backup if needed
  action = C20.boundary_project(action, h_prev[-2:])  # 可选 chunk 边界前缀重投影
  return C16.sanitize(pack(action, token))
```

> 说明：C20/C21 的确定性运算不得挤占服务截止时间；若预算不足优先降级为原块+安全限幅或保持。真机 4-tap 滤波后统计动作指标；任何后处理变更必须 E1 合规确认并在日志中版本化。

## 0.036 接口/故障与评测事实（E2/E10 前必须对齐）

| 项 | 挑战接口 / 真实证据 | v7 要求 |
|---|---|---|
| 相机 | 4 路 RGB `[480,640,3]`：left_high/right_high/left_wrist/right_wrist；WLA G1 配置 3 路、server 假定 BGR、image_size [336,448] | E2 做 RGB/BGR 颜色块 smoke、3 vs 4 路、颜色通道统计；C21 用帧哈希/方差/通道统计检测冻结/黑帧/BGR 错；只声明实际使用相机 |
| 状态 | 43D：双臂 14 + EE 12 + gripper 2 + lower_body 15 | E2 验证映射/基准/偏移/NaN 检测；C21 状态连续性 z-score；WLA 60D 兼容需 state_mask 不填活性值 |
| 动作 | `ee` 21D（左右 EE 12 + gripper 2 + pivot 7）或 `joint` 23D | C20 约束仅用确认维度；夹爪维度不优化；pivot 7D 语义 E2 核定；关节限位/速度来自可读状态/公开运动学；无 URDF 时只启用可靠速度/幅值/工作空间盒 |
| 轨迹/执行器 | 真机 4-tap 移动平均（0.4/0.3/0.2/0.1）；策略方向反转 61–69%、示范 <1%；chunk 30、约 1s | C20 以最后两条已交付指令为边界、tube 限偏离；E13 在 4-tap 后统计 jerk/成功；C21 检测反转/jerk/限幅；C11 备份原语也要考虑底层滤波滞后 |
| 夹爪/末端故障 | TabTabTab live monitor：右夹爪指令闭合但观测仍张开；修复后重跑 | C16/C21 用指令-观测一致性 EWMA 检测；先限次 retry，仍不一致 Safe-Hold/RETRACT；记录并报修，不静默继续 |
| 服务/多端口 | 8 台 G1 并行、每路 1 策略 GPU、约 1s/次；README §6 延迟/动作统计可信度 | C21/C16 统一 watchdog/deadline/端口 hash/串扰检测；C5 τ=15/10 短服务；E7 压测 p95/jitter/失效事件无陈旧 |
| 评测方差 | 17% 场景两次运行翻转；20 eps 运气摆动约 15 分；约 100 eps 才有把握分辨 12 分差 | E6 功效分析；C20/ C21 真机验证用配对/足够样本；小样本不上报/不决策 |
| 单模型/规则 | 在线一个 checkpoint；TabTabTab 用第二 Qwen 编排器获现场分，允许性未知 | E1 书面确认辅助头/编排器/动作后处理/C21 监督边界；默认最严：C15/C18/C19 v1 同 checkpoint，C20/C21/C16/C11 确定性 |

## 0.037 单模型与合规检查表（提交前逐项打勾）

- [ ] 在线 `get_action` 只前向一个 WLA checkpoint；C15/C18/C19 v1 若为学习模块必须并入同一 checkpoint 或蒸馏；不加载第二套任务模型。
- [ ] C20 为确定性 QP/投影，无学习权重；确认赛事允许动作后处理/裁剪/平滑；CPU 预算与延迟在 E1/E2 留档。
- [ ] C21 为确定性监督器，无学习权重；关键故障 0 步拦截、硬覆盖优先级可审计；备份原语不依赖在线学习。
- [ ] C11 为确定性模式/原语；C14 仅同 checkpoint 采样；C17 离线 LLM 不进提交镜像/import 路径、无需网络，输出带 source/confidence。
- [ ] 不复制 found34 的 32-task bundle；不按任务加载独立权重；不把 found34/T06/第三方 benchmark 当官方真值。
- [ ] C19 v0 无权重；v1 仅同 checkpoint slot/map 头；非 fresh 条目不驱动 REGROUND/C20/C11。
- [ ] 记录 WLA commit/hash/LoRA/数据集 revision/相机-状态-动作映射/pivot/许可证；FLUX 备选单列 Kommunity License 审计；found34 live flights 仅 eval。
- [ ] 若使用外挂编排器/第二模型：未获组委会书面确认前不提交；C20/C21 规则解释也需 E1 书面确认。

## 0.038 Go/No-Go 门槛（设计值，非官方标准）

- **G1（E2 底座适配）**：Mock + 9 项 conformance 通过；RGB/BGR smoke 通过；3/4 路、EE 状态映射、pivot、公共运动学/限位/表高标定完成（无法获得的约束明确禁用）；8 端口并发/状态隔离通过；p95/jitter 相对 τ 预算锁定。
- **G2（E9 C15）**：相位准 >70%；终止 precision ≥85%、recall ≥80%、错误终止 <10%；进度相关性 >0.6；可选 waypoint 在扰动留出上显著增益且不增错误切换，否则关掉。
- **G3（E5 C18/C11 故障感知）**：配对留出回放相对固定阈值基线步骤分 +≥3；错误切换 <5%；不安全动作不增加；状态机一致率 >80%；**故障注入回放中降级掩码违规=0**；不达标只用确定性 DP/C11。
- **G4（E7 C5 + C20）**：τ=15/10（WLA）/16（FLUX 备选）目标并发下 p95/jitter 无双峰；C15/C18/C21/C16 失效事件无陈旧动作危害；C20 求解占用不破截止；不达标退固定短 chunk / 关 K>1。
- **G5（E8 C14）**：K 候选净增益 >0 且 p95 不超预算（含 C20 重排成本）；否则 K=1。
- **G6（E11 C19）**：账本一致性 >90%；消融相对无账本 +≥2 步骤分或显著降低错误切换；故障期不得使用 invalid 条目，恢复后污染可恢复；否则只保留 v0 规则账本。
- **G7（E10 C16 合规/服务）**：9+扩展 conformance 全过；8 端口隔离/串扰检测通过；延迟/动作统计/4-tap parity 与真机对齐；危险动作漏检=0（回放）；误杀成功动作 <2%；夹爪/EE 指令-观测故障可检出并安全 hold。
- **G8（E12 C3）**：仅当可信 sim 子集上残差 RL 的闭环增益能经蒸馏迁移真机且不增越界动作才启用；否则永久归档。
- **G9（E13 C20 轨迹调节）**：真机 4-tap 滤波后 translational/rotational jerk 相对原块各降低 ≥20%（回放与真机）；速度/加速度/限位/净空违规率下降 ≥50%；任务分/成功率非劣（配对步骤分 Δ≥−1，成功率 95% 区间下界不劣于 −5pp）；求解失败率 <1% 且回退无越界；与 C5 组合无陈旧；否则退回原块/仅安全限幅。
- **G10（E10 C21 容错监督）**：关键故障（NaN/越限/非法 token/求解异常/端口串扰）不安全动作泄漏=0 且 0 步拦截；单故障隔离准确率 ≥90%；感知故障 recall ≥95%、健康误报 ≤2%；备份原语在标定时限内到安全集；D0–D4 掩码违规=0；模式抖振=0；健康任务分非劣（Δ≥−1）；不达标则缩减为 fail-safe 保持/撤回子集。

## 0.039 实验计划 E1–E13（先零真机成本）

| 编号 | 实验 | 产出/判据 | 依赖 |
|---|---|---|---|
| E1 | 数据/许可/版本/规则审计与对账：32 数据集 license/revision；32k vs 33k；官方细则；PR #1 来源；单模型/辅助头/外挂编排器/动作后处理/C21 监督/CPU 预算书面询问；FLUX 许可 | 许可账本；口径表；规则回复留档；合规检查表 | 无 |
| E2 | **WLA/FLUX 适配 + 运动学标定 spike**：mock、9 conformance、RGB/BGR、3 vs 4 路、43D/21D/pivot、EE 基准、关节限位/公开运动学、桌面高度/工作空间、24GB 微调、8 端口并发、延迟 | G1；WLA/FLUX 打分卡；C20 可用约束清单（不可用项明确禁用）；选型结论 | E1 部分 |
| E3 | 仿真复刻低优先 spike：仅 E2/E12 暴露缺口；含故障注入/接触近似可选 | 仿真-真机误差/成本；no-go 即停 | 无 |
| E4 | 变体/干扰/故障生成器 v3：5 类泛化×每任务≥2 配额；错误子任务；故障类型 P/S/A/N/M/E 单/复合注入与健康对照 | 变体/故障回放库；SPMD 切片；健康误报基线 | E1/E2 |
| E5 | **C18/C11 故障感知离线回放与保守 RL**：固定阈值 vs DP vs CQL/IQL；故障掩码/预算；任务/场景/故障留出；found34 仅 eval | G3；错误切换/步骤分/一致率/掩码违规；是否需要学习头 | E4/E9/E10 部分 |
| E6 | EvalBandit dry-run + C16 CI + 功效分析：PR #1 9 测试+扩展；提交日历；17% 翻转率与约 100 eps 功效表 | 测试通过；方差/功效报告；统计纪律 | E1/E2 |
| E7 | **C5 chunk/Plan-Cache + C20 边界/延迟/jitter**：WLA τ=5/10/15/30；FLUX τ=16 对照；8 路；失效事件；求解器占用/超时；缓存一致性 | G4；τ/p95/jitter 表；重投影/缓存协议；陈旧动作危害报告 | E2/E13 部分 |
| E8 | C14 同模型候选 + C20 重排离线/回放：K=1/2/4；C15/C19/轨迹代价；C16/C21 限流 | G5；净增益/p95 | E2/E9/E13 |
| E9 | **C15 共享信念/waypoint 可行性**：冻结 WLA 特征+小头；C17 标签+动态 mask+事件+可选 waypoint；故障/扰动留出 | G2；相位/终止/进度/切换/waypoint 消融 | E1/E2 |
| E10 | **C16 + C21 对抗/故障注入与 FTC**：NaN/Inf、相机冻结/掉线/黑帧/BGR、状态跳变、token 错/重放、超时、端口串扰、动作反转/jerk/突变、夹爪-观测不一致、人工干扰、求解失败、复合故障；D0–D4、安全 hold/retract、健康误报 | G7/G10；故障检测延迟/隔离矩阵/泄漏=0/误报/备份到安全集/抖动；健康任务分非劣 | E2/E4 |
| E11 | **C19 语义账本 v0 回放与 v1 探针**：对象/容器/可见性/containment/fresh-stale-invalid；正常+故障污染/恢复；消融 | G6；一致性；错误切换/步骤分变化；无效条目使用=0 | E4/E9/E10 |
| E12 | （仅条件）C3 可信 sim 残差 RL：小规模闭环、蒸馏进 WLA、sim-real 对照 | G8；不达标 kill；否则限量启用 | E2/E3/E4 |
| E13 | **C20 轨迹调节回放与真机**：离线 tube-QP/最小 jerk/重定时；边界条件/夹爪保护/备份裕度；回放+真机 4-tap 后 jerk/限位/净空/成功非劣；K=1 vs K>1；求解器延迟/失败/回退 | G9；每任务族 jerk/约束违规/成功非劣/p95；关停/启用结论 | E2/E6/E7 |

## 0.040 资源与算力估算（计划值，E2 后修正）

| 项 | 估算 | 说明 |
|---|---|---|
| 数据/评估 | 官方 32,000 eps/169h；第三方 33,000 演示口径待 E1 对账；found34 live flights 仅 eval | 32 数据集逐项 revision/license；外部数据规则确认 |
| WLA/FLUX | WLA 6B Apache-2.0；单 24GB 微调 action expert/LoRA；FLUX 7B Kommunity License，32 步约 2s@15Hz | 8 端口推理显存/延迟待 E2；FLUX 仅备选 |
| C15/C18/C19 | C15 ~20–50 GPU·h（含可选 waypoint 头）；C18 离线 DP CPU/小 Q 头 1 GPU·天；C19 v0 0 GPU、v1 20–40 GPU·h | 全部同 checkpoint 或确定性；E9/E5/E11 为准 |
| C20 | 确定性 CPU QP：目标 p95 <10ms（实测锁定）；离线评测 CPU/1 GPU 回放；无训练 GPU | 若启用 C14 K>1，推理 GPU ×K；求解失败回退 |
| C21/C16 | 0 GPU；约 2–3 工程师周合计（FDI/降级/注入/8 端口/日志/CI/许可） | 备份原语/故障注入是主要工作量；可用 CPU 压测 |
| C17 v3 | 1 张本地 GPU × 1–2 天离线（32 任务合约/故障规格提案/校验） | 不进在线路径 |
| 真机 | 调试通道每日 10 eps/任务；计分每日时段；C20/C21 需安全测试与配对验证 | 17% 翻转率→约 100 eps 量级才有把握分辨 12 分差；E6 功效表 |
| 第三方参照 | TabTabTab 128k steps、8×H100 约 21 天、$6.7k、18.3M 帧/667GB；F19/F20/F21 等 benchmark 仅参考 | 不把其成本/收益直接当本计划 |

## 0.041 风险与开放问题

| 风险 | 影响 | 触发/缓解 |
|---|---|---|
| C20 仅运动学近似、无接触模型 | 高：平滑可能把成功轨迹拉离接触或过冲 | tube/信任域限偏离、夹爪不变、备份裕度检查、G9 任务非劣、回放/真机配对；不达标退回原块/仅安全限幅 |
| C20 与真机 4-tap 滤波/缓存叠加 | 高：滞后、振荡、块边界不一致 | 以最后两条已交付指令作边界、在滤波后统计、E7/E13 压测、禁止双份平滑、缓存失效协议 |
| C20 求解超时/失败/不可行 | 中：延迟峰值或输出非法动作 | 硬 deadline、失败回退原块/Safe-Hold、求解器健康上报 C21、G9 失败率<1%、断网/CPU 负载压测 |
| C21 误报/漏检/隔离错 | 高：频繁 Safe-Hold 降分或带病执行致不安全 | 健康回放校准误报≤2%、persistence+迟滞+独立残差隔离、G10 泄漏=0、D0–D4 最小驻留、E4/E10 注入库 |
| C21 备份轨迹二次碰撞 | 高：无深度/力下的 SAFE_RETRACT 可能撞物 | 保守标定安全位/速度、先 SAFE_HOLD 再小步 retract、近似自碰撞裕度、真机低风险验证、不可用手工/急停兜底 |
| 动作后处理/C21 监督合规 | 高：赛事可能禁止/限制后处理或算力 | E1 书面确认；日志版本化；默认最严；未确认不提交激进版本 |
| 无公开 URDF/关节限位/桌面标定 | 高：C20 约束无法正确施加或误限制 | E1/E2 获取；缺失时只启用可靠速度/幅值/工作空间约束，禁用未确认约束；保守优先 |
| C15 waypoint/终止标签噪声 | 高：错误切换/进度异常误恢复 | 冻结特征小头、来源置信度、弃权、G2/G3 消融、故障/扰动留出；waypoint 不达门槛即关 |
| C18 故障数据稀疏/分布偏移 | 高：Q 高估/掩码边界投机 | 保守 CQL/IQL/DP、故障注入扩充、任务/场景/故障分折、不确知退规则/Safe-Hold、G3 掩码违规=0 |
| C19 账本污染/失效传播过度 | 中：旧记忆误导或任务不可用 | fresh/stale/invalid、C21 触发失效、v0 最小 schema、G6 污染与恢复测试、只用 fresh |
| Plan-Cache 陈旧/双峰延迟 | 高：违反 §6/安全 | C5 τ 对齐、C21 失效、E7 压测、固定短 chunk 回退、C16 截止/统计 |
| TabTabTab 17% 翻转/小样本 | 中：C20 非劣/C21 低误报无法小样本判断 | E6 功效分析、约 100 eps 量级配对、EvalBandit 日志、避免单次真机定案 |
| 单模型边界/外挂编排器 | 高：C15/C18/C19 v1 或第二模型违规 | 同 checkpoint/蒸馏、C17 离线、E1 书面确认、默认最严 |
| FLUX 许可证/延迟 | 中：Kommunity License 兼容性/32 步重延迟 | 仅 E2 备选，法务/组委会确认，默认 WLA；E2 打分卡 |
| 第三方证据外推 | 中：TCoT/FLARE/RePO/SPR/DEFT/Groove/POTR/FTC 非 UniBot | 只借机制/约束/指标；不把 benchmark 结果当官方或本赛收益；预印本/自报谨慎 |
| 平滑正则负结果 | 中：盲加训练 loss 反而降成功率、增 jerk | 优先推理期确定性 C20；任何训练侧平滑必须 E13 配对消融；不默认加 SmoothVLA 类奖励 |
| 官方事实受限/口径不一 | 高：规则/榜单变化，32k vs 33k | v6 事实保留标注日期/代理/567；E1 登录后补官方细则；不宣称 raw 哈希冻结 |
| 动作/夹爪/端口故障 | 高：静默失败/状态串扰 | C16/C21 指令-观测 EWMA、端口 hash/鉴权、D1–D4、Safe-Hold、live 告警与复测留痕 |

## 0.042 来源（检索日期 2026-12-24；直连受限时注明代理）

**官方与赛事（v6 沿用）**
1. 官方榜单（代理读取）：https://r.jina.ai/https://unibot.unitree.com/leaderboard.html
2. 官方榜单 JSON（直连 HTTP 567）：https://unibot.unitree.com/leaderboard_data.json
3. 官方挑战页：https://unibot.unitree.com/challenges.html
4. 主手册（r3 2026-12-23 快照；登录墙）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. FAQ（登录墙）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. 提交仓库：https://github.com/unitreerobotics/unibot_submission
7. 提交 README：https://github.com/unitreerobotics/unibot_submission/blob/main/README.md
8. conformance 测试 PR #1（open 未合入）：https://github.com/unitreerobotics/unibot_submission/pull/1
9. HF 数据集合集：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
10. HF 数据集 API：https://huggingface.co/api/datasets?author=unitreerobotics

**WLA / FLUX / 其他模型与榜单（v6 沿用）**
11. UnifoLM-WLA：https://github.com/unitreerobotics/UnifoLM-WLA
12. UnifoLM-WLA-1.0-Base：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
13. WLA 项目页：https://unigen-x.github.io/unifolm-wla.github.io
14. WLA G1 配置：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml
15. WLA Unitree action server：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/model_server/action_server_wbc_msgpack_unitree.py
16. FLUX 3 Action：https://bfl.ai/models/flux-3-action
17. FLUX 发布博客：https://huggingface.co/blog/black-forest-labs/flux-3-action
18. FLUX Action 代码：https://github.com/black-forest-labs/flux-action
19. RoboColosseum G1 fine-tune 榜：https://robocolosseum.ai/leaderboard?robot=g1&track=fine-tuning
20. RoboColosseum 论文：https://arxiv.org/html/2611.02497v1
21. DreamZero：https://arxiv.org/abs/2602.15922
22. DreamZero 项目页：https://dreamzero0.github.io/
23. UnifoLM-Decoupled-WBT：https://github.com/unitreerobotics/unifolm-decoupled-wbt

**第三方复盘/公开案例（v6 沿用）**
24. TabTabTab 复盘：https://tabtabtab.ai/blog/unibot-challenge
25. TabTabTab 全文代理：https://r.jina.ai/https://tabtabtab.ai/blog/unibot-challenge
26. found34（MIT）：https://github.com/palontologist/unibot-muscle-memory
27. found34 模型：https://huggingface.co/palontologist/found34-muscle-memory
28. found34 live flights（CC-BY-4.0）：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
29. found34 T06 scoring：https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/tasks/G1_Dex1_ColorArrangement/scoring.json
30. found34 router index：https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/router_index.json

**RL 后训练与记忆/建图文献（v6 沿用）**
31. PLD（ICLR 2026）：https://proceedings.iclr.cc/paper_files/paper/2026/hash/163a875ab0c2631ed30b7435c4c9b8f1-Abstract-Conference.html
32. VLaRL：https://arxiv.org/abs/2609.30868
33. RLT：https://arxiv.org/abs/2604.23073
34. EXPO-FT：https://arxiv.org/abs/2605.25477
35. VLA-RL（IEEE）：https://ieeexplore.ieee.org/document/11776895
36. FIND：https://arxiv.org/abs/2609.32069
37. Foresight Residual RL（IEEE）：https://ieeexplore.ieee.org/document/11777179
38. Z-1：https://arxiv.org/abs/2606.31846
39. Ledger：https://arxiv.org/abs/2609.34554
40. OCC4M：https://arxiv.org/abs/2609.28798
41. RoboMemo：https://arxiv.org/abs/2612.14388
42. LaMem-VLA：https://arxiv.org/abs/2607.07608
43. HiMe：https://arxiv.org/abs/2607.03449
44. 点级语义地图：https://arxiv.org/abs/2610.31476

**本轮新增：轨迹优化/容错控制（F14–F23）**
45. TCoT（AAAI 2026）：https://doi.org/10.1609/aaai.v40i8.37577
46. FLARE（CVPR 2026）：https://openaccess.thecvf.com/content/CVPR2026/html/Zhao_FLARE_A_Failure-Aware_Framework_for_Autonomous_Correction_and_Recovery_in_CVPR_2026_paper.html ；arXiv：https://arxiv.org/abs/2608.26645
47. RePO-VLA：https://arxiv.org/abs/2605.09410
48. SPR：https://arxiv.org/pdf/2603.09292v1.pdf
49. DEFT：https://arxiv.org/abs/2602.02895
50. Groove：https://arxiv.org/html/2609.13695
51. POTR：https://arxiv.org/html/2605.24433
52. SmoothVLA：https://arxiv.org/html/2603.13925
53. SmolVLA 平滑正则负结果（Frontiers in Neurorobotics 2026）：https://www.frontiersin.org/journals/neurorobotics/articles/10.3389/fnbot.2026.1890245/full
54. CoFreeVLA：https://arxiv.org/abs/2601.21712
55. FTC 综述（Eng. Appl. AI 2026）：https://doi.org/10.1016/j.engappai.2026.116367
56. 主动推理感觉故障容错：https://arxiv.org/abs/2104.01817
57. MPIC 故障处理（RA-L 2025）：https://doi.org/10.1109/lra.2025.3592069
58. 实时关节故障诊断（ICICR 2026）：https://doi.org/10.1109/icicr69256.2026.00045
59. 关节锁死移动机械臂重构（JINT 2021）：https://doi.org/10.1007/s10846-021-01317-1
60. AI 故障管理综述（AI Review 2025）：https://link.springer.com/article/10.1007/s10462-025-11327-2
61. KS-ACT（ICMMIC 2026）：https://doi.org/10.1109/icmmic70515.2026.11690539
62. SURE 不确定接触轨迹优化：https://arxiv.org/abs/2602.06864

> 核验说明：官方榜单/手册本轮未重抓，沿用 v6 的 2026-12-24 记录与限制（直连 HTTP 567、登录墙、代理读取）；PR #1 仍未合入；T06/found34/TabTabTab 为第三方来源。F14–F23 为本轮检索的页面/摘要级信息，其中多个为预印本或自设 benchmark，未全文复现；F45–F62 的链接与 DOI 供复核，任何第三方数字均不作为官方 UniBot 成绩或本方案已实现收益。

## 0.043 本轮一句话押注

**继续以 `UnifoLM-WLA-1.0-Base` 为唯一在线底座，把 C15/C19 的可信上下文、C18 的故障感知离线 SMDP 元控制、C20 的确定性 tube-QP 轨迹投影与 C21 的 FDI+降级+备份监督接成“感知可信—宏决策—轨迹可行—故障可退”的闭环，再用 C5 Plan-Cache、C16 合规/服务壳与 C17 故障/轨迹合约 v3 兜住延迟、单模型与统计纪律；先过 E2/E9/E5/E7/E10/E11/E13 的 G1–G4/G6/G7/G9/G10，未达门槛就退回确定性子集/原块或关闭学习组件。**

## 0.044 最大风险一句话

**如果 C20 仅凭运动学近似就把成功接触动作拉离或与真机 4-tap 滤波叠加产生滞后/振荡，而 C21 的阈值误报、漏检或备份轨迹本身不安全，那么“轨迹优化 + 容错控制”会从降抖防故障变成频繁 Safe-Hold、任务分倒退甚至新增安全风险；再加 C15/C18/C19 标签与故障覆盖未在 32 任务验证，任何学习/后处理组件都必须在 G 门槛未过前留在离线。**
