<!-- ARTIFACT:START -->
# 产物区 · R5 UniBot-V1 方案 v6 · 灵感驱动研究循环第 1 轮（2026-12-20）· 灵感词：**安全交互 / 双臂协调 / 世界模型**

> 继承与口径：本轮按用户口径记为「灵感驱动研究循环 · 第 1 轮」；为与 v5『新循环第 1 轮（服务设计 / 多机协同 / 技术路线图）』区分，版本记为 R5 v6。继承 C0–C17、MiX-32、PV 栈、A1–A17 与全部接口/部署纪律；本轮新增 **C18–C21**，并把主押注从 C17 服务编排收敛回模型侧能力。检索日期：**2026-12-20**；所有外源链接见 §10。

## 0. 结论先行

1. **榜单仍是占位，不据此调参。** 实查 `https://unibot.unitree.com/leaderboard.html` 仍为「即将发布 Coming Soon」；搜索索引里的 8 行（20.5%–29.7%）是占位随机表（前轮已核实 `generated_from: gen_leaderboard.py`；本轮 live 未返回真实行）。因此「榜首不到 30%」不能当真实分差；只把它当作「若上限很低，瓶颈在物理交互而非语义」的压力测试前提。真实排行、分差与任务难度排序仍待官方榜单或自己的结果矩阵。
2. **本轮主押注：C18 BiSafe-WM（双臂交互潜世界模型）。** 用官方 169h 训练轻量、动作条件、因果遮罩的潜世界模型：训练时作辅助 loss，推理时同时产出未来潜变量、每臂后果、Δprogress 与扰动残差，驱动 C3 候选验证、C14 阶段进展和 C21 人因扰动重做；**不做推理期视频扩散**。
3. **P0 新增：C18（主押注）、C19 HACS（chunk 级人因安全交互）、C20 BRPC（双臂角色-阶段协调头）；P1 新增 C21 HIRD（扰动检测与重做）。** C17 从主押注降为 **P0 服务保底（仅 M0：调度/端口隔离/监控/换电重连）**；C15 只保留接口与数值防火墙，物理安全交给 C19；C17 的跨机负载均衡/迁移继续冻结。
4. **任务卡揭示人因干扰的两类系统模式**：抓取前/中移动物体（`human_1_note`）与**完成后人为撤销**（`human_4_note`：ZipUp 拉开拉链、FoldTowel 翻开毛巾、PlugCharger 拔起插头）；`disconnect_ethernet` 的 human_4 还会「手握网口」而任务本身要求「夹住网口再夹住网线」。所以安全交互必须是 **task-aware**（保护人但继续完成对象操作），不是一近人就停。
5. **明确的双臂证据**：`disconnect_ethernet` 步骤 1「夹住网口再夹住网线」(50 分) → 一手稳定、一手拔线；`plug_charger` 抓插排(30)+抓插头(30)+插入(40)；`fold_towel` 5×20 对折；`zip_up` 持包+拉拉链；`place_photo_frames` 抓框+开支架+摆正。C20 的角色/阶段弱标签直接来自这些官方轨迹。
6. **安全 ≠ 成功**：SafeVLA-Bench 报告 LIBERO 上高成功策略仍有大量 unsafe rollout，RoboCasa-365 的「成功但不安全」占成功数 38.0%–55.8%，且成功率 43.1%→81.9% 时 Safety 仍停在 48.9%–52.0%。这支持在策略之外叠加安全层；但 UniBot 官方是否对碰撞/接触人扣分未知（A21），所以 C19 的目标是「不丢任务分的前提下降低风险」，不是为不可见的安全分过度保守。
7. **接口逼出 chunk 级安全**：`get_action` 返回固定 `action_chunk_size` 的整块动作，评测端执行完整块后才下一次调用；metadata 中 `action_chunk_size` 固定，不能按阶段切换。逐控制步 QP（H1）无法直接运行；只能对整块 T_a 步做预测式约束，并用 T_a 本身控制盲窗。30fps 下 T_a=4/8/16 的盲窗为 0.133/0.267/0.533s；块内改保持只能阻止沿危险轨迹继续走，**不能缩短盲窗**，真正缩短反应延迟必须调小 T_a。
8. **数据事实更新**：DisconnectEthernet 1025 eps/323,878 帧、FoldTowel 1053 eps/814,363 帧、HangCup 1043 eps；三者均 30fps。`action.pivot` 强任务相关（HangCup 高度 0.654–0.74、angle_z ±0.8；Disconnect 高度 0.7265–0.740、angle_z 0–0.2125），C15 的零 pivot 回退仍禁止。
9. **优先级**：P0 = C0/C1(with C18 aux)/C2/C3 v2/C13/C14/C15/C17(M0)/C18/C19/C20/PV 栈；P1 = C4/C5/C6/C7/C8/C16/C21；P2 = C9/C10/C12。撤回/剪除项见 §2 末尾。

## 1. 本轮事实核查（检索日期 2026-12-20）

### 1.1 榜单、时段与评测流程

| 项 | 本轮实查结果 | 对设计的含义 |
|---|---|---|
| 榜单 | `leaderboard.html` 仍「即将发布 Coming Soon」；搜索缓存有 8 行占位数据，最高 29.7% | 无真实竞品分数；只用作公开架构检索线索，不据此排任务难度 |
| 时段 API | `https://unibot.unitree.com/api/schedule/week` 返回 2026-12-21 起：11:00–12:00 unscored、14:30–18:00 scored（210min）、20:00–21:00 unscored；capacity=1、booked=0 | 每次提交前重抓；scored 含 3.5h 运维/换电压力（继承 C16/C17） |
| 网络测试 | 前轮记录：T-1 20:00（北京时间）前通过 WeChat/Discord 联系官方完成 | T-1 checklist 固定项；错过即联系官方补救 |
| 提交接口 | `metadata` 含 `control_space`/`obs_delta_indices`/`image_resize`/`action_chunk_size`/`token`；`get_action(obs)` 返回固定 T_a 的整块动作；`reset()` 每 episode 一次；N 端口 8765 起连续且恰好 N 个 | 不能按阶段切 T_a；无跨 chunk 在线重规划；C19 必须对整块做约束；C15/C17 保底不变 |
| 观测 | 4 路 480×640 RGB（head 左右 + wrist 左右）+ 左右臂 7D + 左右 EE 6D + 左右夹爪 1D + lower_body 15D + 单条 `language`；无深度/力/触觉；API 不提供 condition 标签 | C18 的输入就绪；C19 需自建 3D/近似深度；C21 不能按 human_1/4 分支硬编码 |
| 结果查看器 | profile 页可看 task×condition 矩阵与视频（前轮实查） | E16 可直接按 human_1/human_4 条件复盘 |
| 规则文档 | 飞书中文/英文文档仍不可读；curl 官网返回 HTTP 567 人机验证 HTML；`leaderboard_data.json` 本轮 522 | A6/A18–A23 以邮件与可读页面为准 |

### 1.2 Chunk 盲窗与安全推导

评测端执行整块动作后再调用 `get_action`。设帧率 `f`、chunk 长度 `T_a`，则一次决策后的不可观测窗口 `T_blind = T_a / f`。按 30fps、人手速度 `v_h=0.5–1.0 m/s` 估算盲窗内可能位移 `d_blind = v_h · T_blind`：

| T_a | T_blind @30fps | d_blind @0.5 m/s | d_blind @1.0 m/s | 设计含义 |
|---:|---:|---:|---:|---|
| 4 | 0.133s | 6.7cm | 13.3cm | 反应最快；调用频率最高、时序一致性/延迟压力最大 |
| 8 | 0.267s | 13.3cm | 26.7cm | 候选默认折中；需 E15 验证 |
| 16 | 0.533s | 26.7cm | 53.3cm | 对突发人手移动太慢；仅在 E1 证明精度显著更好且 E15 无安全回归时考虑 |

注：T_a 是 metadata 固定值，不能运行时修改。C19 会对块内每一步做预测式扫掠检查，但人手在块中途才进入时，机器人要到下一次调用才看见；因此安全余量必须覆盖 `T_blind` 的不确定性（`σ_unc = v_unc · T_blind`），不能假设能实时避让。

### 1.3 任务卡实查（关键任务；均为 `tasks_v2/<slug>/info.json`，2026-12-20）

| 任务 | 评分步（实查） | 泛化注记（实查） | 对本轮设计的含义 |
|---|---|---|---|
| `disconnect_ethernet` (T05 Hard) | ①夹住网口再夹住网线 50；②拔出网线 50 | unseen_object_3 缺少其他颜色的短网线；human_1 把网线另一头也插上；human_4 移动道具手握网口 | **显式双手 hold+pull**；人握着网口时仍需拔线 → 需任务感知安全，不是停机 |
| `plug_charger` (T10 Hard) | ①抓住插排 30；②抓住插头 30；③把插头插到插排中 40 | unseen_object_3 缺少其他颜色的插排；human_1 抓插头前进行移动；human_4 将插头拔起 | 一手稳插排、一手插插头；完成后撤销 → C21 重做 |
| `fold_towel` (T16 Hard) | 5×20：挥正、上下对折、左对折、右对折、放到旁边 | human_1 与 human_4 均为「将叠完的毛巾翻开」 | 双臂配合 + 完成后撤销；redo 需回到折叠阶段 |
| `zip_up` (T19 Medium) | 摆正收纳包并拉上拉链（50/50） | human_1 把包向左边移动；human_4 拉上拉链之后拉开 | 物体重定位 + 完成后撤销 |
| `place_photo_frames` (T07 Medium) | ①抓住相框 30；②打开相框支架 30；③摆正相框 40 | unseen_object_3 只有一种相框；human_1/human_4 相框向上移动 | 稳定+操作的双臂结构；抓取前位置变化 |
| `hang_the_cup` (T01 Easy) | ①抓杯柄 50；②挂到架子 50 | unseen_object_3 缺少红色杯子和塑料架子；human_1 杯子向后；human_4 杯子向右 | 目标被移动；示例 episode 0052/0057/0073/0125/0173 已知在训练集 |
| `toolbox_storage` / `organize_tools` / `color_arrangement` / `syring_water` | 25×4 / 25×4 / 30+30+40 / 50+50 | 多处 human_1/human_4 移动目标物体；background/light/unseen 条件未在 info 完整展示 | human_1 的移动是普遍现象；C21 重定位适用多任务 |

### 1.4 数据集核查（本轮新增）

| 数据集 | episodes | frames | 关键统计（stats.json，30fps） | 来源 |
|---|---:|---:|---|---|
| DisconnectEthernet | 1,025 | 323,878 | `action.pivot` 均值约 `[0,0,0,0,0.15,0,0.7387]`，高度 0.7265–0.740，angle_z 0–0.2125；左右夹爪均值约 2.22/2.21，std 1.79/1.82 | [HF G1_Dex1_DisconnectEthernet](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DisconnectEthernet) |
| FoldTowel | 1,053 | 814,363 | fps 30；完整动作/观测字段与 HF 结构一致 | [HF G1_Dex1_FoldTowel](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel) |
| HangCup | 1,043 | 186.5 帧/ep（前轮汇总） | `action.pivot` 高度 0.654–0.74，angle_z −0.8–0.8；左夹爪均值 4.462/std 0.229，右夹爪 2.335/std 1.968 | [HF G1_Dex1_HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) |

- 总体：32 套、33,276 eps / 18,282,246 frames / 169.28h @30fps（前轮汇总；索引 0.16–0.22GB）。
- HF 数据集页面显示 license `apache-2.0`、lastModified 2026-10-14（以 HF 页面为准）。
- **夹爪语义未确认（A23）**：0–4.5 的数值方向（大=开还是关）、是否各任务一致未知；C20 角色弱标签不能只用「夹爪数值大小」判断，需结合 EE 运动、夹爪变化事件与视频抽检。
- **数据缺口**：全为成功演示，无失败恢复、无人因干扰视频、无碰撞/安全标签；C21 人因扰动只能靠无监督残差 + 几何/任务卡规则。
- **A9 状态**：HangCup 示例泄漏已确认；本轮抓取的 7 个任务卡示例（Disconnect 0004/0021/0038/0062/0143、PlugCharger 0001/0021/0049/0053/0081、FoldTowel 0008/0102/0144/0236/0257、ZipUp、PlacePhotoFrames 0015/0030/0047/0052/0053 等）尚未批量核对是否在训练 parquet，holdout 前必须脚本核查并排除。

### 1.5 文献与公开架构参照（均为设计参照，不是 UniBot 榜单成绩）

| 来源（2026-12-20） | 关键事实/结论 | 可借鉴 | 不能直接照搬 |
|---|---|---|---|
| SafeVLA-Bench, [arXiv:2606.00773](https://arxiv.org/abs/2606.00773) | LIBERO 高成功策略仍 18–28% unsafe；RoboCasa-365 成功率 43.1→81.9 时 Safety 48.9–52.0，「成功但不安全」占成功 38.0–55.8% | 安全必须单独建模；不能假设成功=安全 | 它测的是仿真安全条款，不是 UniBot 官方评分；A21 未知 |
| H1 predictive safety filtering, [doi:10.5281/zenodo.24718071](https://doi.org/10.5281/zenodo.24718071) | LIBERO-Safety + π0.5：每步 QP 把违规 10.9%→1.3%，chunk-level barrier 仅到 3.5%；成功率 72.3%→69.3% | 硬距离约束必须覆盖整个动作块；chunk 级屏障不够 | UniBot 无每步调用接口，不能在线逐控制步 QP；只能整块约束 + 调 T_a |
| SafeVLA, [arXiv:2503.03480](https://arxiv.org/abs/2503.03480) | CMDP 约束学习；报告违规成本 −83.58%、成功率 +3.85% | 安全与任务联合优化而非事后过滤 | 需要安全成本信号与训练资源；UniBot 无安全标注 |
| Proactive hierarchical CBF, [arXiv:2505.16055](https://arxiv.org/abs/2505.16055)；COSMIK-MPPI, [arXiv:2604.10358](https://arxiv.org/abs/2604.10358) | 动态人的安全约束优先级/约束 MPC 避障思路 | 人手速度外推与不确定性膨胀；约束优先级 | 依赖定位/动力学与在线优化，A18/A22 未定 |
| TwinVLA, [arXiv:2511.05275](https://arxiv.org/abs/2511.05275)（ICLR 2026） | 两个单臂 VLA 组合，共享视觉编码/动作头、复制 VLM；真实任务 avg 61.2% vs RDT-1B 45.0%、π0 70.0（n=20/任务）；单臂视觉分布差异限制泛化 | 单数据流可拆臂利用；双臂结构有价值 | 双份模型算力/延迟；我们不复制整套 VLM |
| CUBic, [arXiv:2605.13452](https://arxiv.org/abs/2605.13452)（CVPR 2026） | 共享 token 表示 + 双向感知协调（双码本共享映射）+ 统一扩散策略；RoboTwin 超基线 | 共享表示让独立与协调同时存在 | 从感知到控制的完整重训成本高；我们做轻量头 |
| Co-VLA, [arXiv:2606.20285](https://arxiv.org/abs/2606.20285) | Structured Action Expert：shared latent + 每臂 residual；LAC 实时调制；紧协调任务 +27%；真实 OOD 13%→27%（30 rollouts/条件）；LAC 有时过滤掉有益残差（Pick Bottles OOD 50→47） | 共享+残差分解、角色不对称、置信度门控 | 辅助 loss 手工固定/任务相关；小样本 OOD 结论；不能过度正则 |
| WIS, [Frontiers 2026](https://www.frontiersin.org/journals/neurorobotics/articles/10.3389/fnbot.2026.1940438/full) | 语言条件世界模型预测未来状态轨迹 + 分层扩散（高层潜规划 + 低层控制）用于双臂 | 未来状态条件化的分层思路 | 需要额外世界模型推理；我们坚持潜变量/单前向 |
| TapSampling, [PMLR v306](https://proceedings.mlr.press/v306/zhao26by.html) / [arXiv:2605.25547](https://arxiv.org/abs/2605.25547) | 反转动作为负样本训练 Δprogress verifier；Action-VAE 提效；policy-agnostic | 无需人工标注的进展标签与排序 loss | 其 linear progress 假设是自监督近似，不是物理真值；采样会增加延迟 |
| VeriVLA, [arXiv:2610.21985](https://arxiv.org/abs/2610.21985) | JEPA 潜世界模型 + Δprogress；两轴触发（接触/候选分歧）；K=10 候选；不依赖目标图 | 潜预测+进展排序合并、任务 query 与动力学分离的因果 mask、子块 rollout | 触发式候选扩样会带来延迟方差；需适配固定 chunk 与 API 延迟信誉 |
| GigaWorld-Policy, [arXiv:2603.17240](https://arxiv.org/abs/2603.17240) | action-centered WAM：动作只依赖当前观测，未来视频为可选分支；5B Wan 底座；宣称比 Motus 快 9×、真实 +7%；RoboTwin2.0 比 π0.5 +95% | 因果 mask 防未来信息泄漏；推理只解码动作不生成视频 | 5B 视频底座在本地部署/微调资源大；我们不训练视频分支 |
| UnifoLM-WLA-1.0, [GitHub](https://github.com/unitreerobotics/unifolm-wla) | Unitree 6B 人形基础模型，约 2500h 真机、64 任务、交互中心世界建模；公开权重与微调代码（2026-09/10） | 若 A6 允许，优先作为底座候选/特征或初始化来源 | 外部预训练模型政策未读（A6）；6B 延迟/显存需实测；不能默认启用 |
| MolmoAct2, [GitHub](https://github.com/allenai/molmoact2) / [arXiv:2605.02881](https://arxiv.org/abs/2605.02881)；DreamZero, [arXiv:2602.15922](https://arxiv.org/abs/2602.15922)；WALL-OSS-0.5, [arXiv:2605.30877](https://arxiv.org/abs/2605.30877) | 公开 VLA/WAM 参照（前轮清单 + 本轮核对） | 动作专家/多时域/世界模型架构参照 | 不作为 UniBot 分数证据 |
| WAM vs VLA robustness, [arXiv:2603.22078v3](https://arxiv.org/html/2603.22078v3) | RoboTwin 2.0-Plus 鲁棒性比较（摘要级检索） | 世界模型可能提升扰动鲁棒性，但仍需实测 | 摘要级信息未逐表核对，不作定量承诺 |

### 1.6 本轮新增待核实（A18–A23）

| ID | 假设/问题 | 为什么关键 | 最便宜验证 | 若伪的回退 |
|---|---|---|---|---|
| A18 | head 双目可在线/离线标定得到可用深度，或可用单目 metric depth 替代 | C19 的 3D 安全距离与任务感知接近 | 读数据卡/相机参数；用示例图像做视差与 EE 几何一致性检查 | 退化为 2D 膨胀 + EE 关节速度限制；只保护可见区域 |
| A19 | episode 超时/结束判据：成功后是否立即终止？是否固定时窗、允许终态前重做？ | 决定 C21 完成后撤销是否能被修复 | 邮件 + unscored debug 观察 | 若一成功即结束，C21 降级为仅处理中途扰动/重定位 |
| A20 | 从 `score_steps` + 视频自动生成阶段标签的可靠度 | C18 Δprogress、C14 阶段、C21 redo 起点都依赖 | 6 任务 pilot 抽检与人工一致性 | 回退到归一化时间进度 + 反转动作为负样本，仅用于排序 |
| A21 | 官方对碰撞/与人类接触/安全违规是否扣分或终止 | 决定安全层保守程度 | 邮件；规则页；debug 观察 | 若不计安全分，仍以安全为约束但优化任务成功/步骤分；不主动牺牲分数 |
| A22 | C18/C19 的实时延迟预算；与全线 P99 目标 | 影响 M1 是否可开、T_a 选择 | E5/E12/E13 profiling；README §6 交互质量 | 关闭 M1 候选扩样；保留 M0/M2 与几何安全 |
| A23 | 夹爪数值方向/尺度跨任务一致；pivot 各维语义 | C20 角色弱标签与 C15 裁剪阈值 | 对照数据统计 + 视频抽检 + 官方文档 | 角色标签改用 EE 运动/夹爪变化事件，不依赖绝对值方向；pivot 用逐任务统计 |

## 2. 创新点清单 v6（全量台账，含修剪）

> 规则：每项保留「动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险与回退」。C0–C17 继承 v5（本轮压缩表述，核心不变）；**C18–C21 本轮新增**。

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** P0 | 接口小错直接零分 | 仅协议语义层，不改模型 | README+示例可复刻 | CPU | 冻结 schema→PV-A'→所有提交 gate | A1/A2/A8 未决；回退 joint 保守输出+邮件 |
| **C1 多时域 chunk 动作头** P0 | 一次输出整块；降低块边界误差；承载 C18/C20 | v6 升级为「基础动作头 + C18 潜预测辅助 + C20 角色协调」；推理仍单接口 | 公开 VLA/flow matching 路线可行 | 1–4 GPU；官方数据 | pilot 6 任务→E1 选 T_a/horizon→全量→E15 安全复验 | 延迟/误差/辅助 loss 伤动作；回退仅基础动作头 |
| **C2 延迟/批处理** P0 | 评测记录 latency/变异性；固定 T_a 下需稳态 | v6 强调**固定计算预算**：默认不让 verifier 触发式扩样；M1 仅固定 K 候选且过 A22 | 工程成熟 | CPU/GPU profiling | E5/E12 压测；每步日志 | 抖动/超时；回退 N=1/逐请求、关 M1 |
| **C3 verifier** P0（v2） | 候选 chunk 间选更可能成功者 | v1 是通用打分；**v2 复用 C18 潜世界模型 Δprogress + per-arm 后果**，高置信跳过、低置信固定 K 固定预算 | JEPA/进展排序已在 VeriVLA/TapSampling 验证；需 pilot | GPU；C18 特征/数据 | E2/E12 AUC/排序→门控→固定预算压测 | 代理分布偏移/延迟；回退 N=1 或关闭 verifier |
| **C4 边界监控** P1 | 检测阶段切换/接触失败/异常 | 与 C21 共享 C18 残差；v6 不再单独造一套特征 | PV-B/E3 可验证 | GPU/CPU | 标定 FPR/AUC→debug→仅日志/门控 | 误报；回退只记录 |
| **C5 动作空间** P1 | joint/ee 选择与语义安全 | 不变；默认 joint | API 支持 | 邮件/debug | A8 验证前不上 ee | ee 误读零分；回退永久 joint |
| **C6 检索** P1 | 复用相似成功动作/技能；C21 重定位辅助 | 不再做通用动作检索大工程；服务 C21/角色先验 | 数据索引可构建 | CPU/内存 | E4 top-1 误差/耗时；仅 C21 用 | 分布偏移/延迟；回退关闭 |
| **C7 恢复对** P1 | 成功演示缺失败/恢复样本 | 为 C21 合成重做/恢复对；注入 r_rec | 缝合/过滤可行 | GPU/CPU | 生成→守门→C13 来源槽 | 物理不可行；回退 r_rec=0，C21 只重跑基础策略 |
| **C8 评分步 prompt** P1 | 评分文明细提供任务语义/阶段 | 不直接把长 prompt 塞给策略；v6 用于解析 `score_steps` 生成 C14/C18/C21 弱阶段标签 | 任务卡可解析 | CPU | 解析→统一模板→抽检→A/B | 措辞泄漏/过拟合；回退只用任务名+归一化时间 |
| **C9 外部数据** P2 | 政策允许时补数据/预训练底座 | 含 UnifoLM/MolmoAct2 权重与外部数据；默认关闭 | **A6 未决** | 授权/法务 | 先邮件确认；未确认只用官方数据 | 违规；回退纯官方数据/从零训练 |
| **C10 长线学习** P2 | 跨轮持续改进 | 仍只离线复盘，不做在线更新 | 需多轮日志 | 日志/评测 | 冻结日志字段 | 分散主线；回退冻结 |
| **C12 归档项** P2 | R2 低优先候选 | 不重开 | 未评估 | 不分配 | 仅保留编号 | 默认不做 |
| **C13 MiX-32 v2** P0 | 数据决定上限 | v6 增加 C18 的 chunk 对采样、反转动作为负样本、5 语言、示例排除、holdout | 纯 CPU 可落地 | CPU<30min；索引 ~0.2GB | §4 审计→pilot→全量 | 弱标签/示例泄漏；回退均匀采样+无 boost |
| **C14 EPCH 阶段-接触-进展** P0 | 任务进行到哪/抓稳否/能否推进 | v6 与 C18 共享预测/特征，输出还作 C21 回归信号；保留 M0 门控 | 弱监督 1–5M 小头 | 1 GPU 数小时–1 天 | E8 离线校准→M0 门控→再 M1 | 标签噪声；回退只记录不门控 |
| **C15 CAAG 可信动作治理** P0 | 零接口错/非法动作/多机稳定 | v6 只做 schema/数值/安全回退；物理安全由 C19 负责，不重复实现 | 纯工程 | CPU | PV-A' + 防火墙 + 端口隔离 + 日志 | 过裁剪；回退仅修非法动作 |
| **C16 SBEI 时段-能量预算** P1 | 3.5h/2h 电池矛盾与尾延迟 | 与 C17 M0 联动换电重连；不直接提分 | profiling/soak | 监控 + slot | E5 soak；压力触发 lean/survival | 降载掉分；回退 M0 仅 runbook |
| **C17 MSO-RG 多机编排** **P0 服务保底（降级）** | 防止 N 端口/换电/重连造成零分与服务崩溃 | v6 **从主押注降为 M0**：只保留调度、端口隔离、SLO 监控、换电重连；跨机分配/迁移冻结至 A17 确认 | 纯工程 | CPU；PV-A' | 预检→M0 监控→E11 不开放 M1 | 误分派；回退单机端口对称基线 |
| **C18 BiSafe-WM 双臂交互潜世界模型** **P0 主押注（新）** | VLA 短视模仿缺物理后果；视频 WAM 太重；人因扰动需预测残差；双臂需每臂后果 | 轻量潜预测、非视频生成；因果遮罩防未来泄漏；同时输出未来潜变量、每臂后果、Δprogress、残差；一套表征供 C3/C14/C21；反转动作为负样本 | JEPA/动作条件预测已有验证；官方数据充足；可先冻结视觉编码器训练小预测器；6 任务 pilot 可证 | 1–2 GPU-days pilot（估）；全量按 profiling；CPU 特征索引；推理只加小头 | §3.1：pilot 6 任务建对→训练→E12 离线→M0 辅助→M2 残差→M1 候选 | 表征坍塌/捷径/标签噪声/延迟；回退仅训练辅助或关闭 |
| **C19 HACS chunk 级人因安全交互** **P0（新）** | 第 5 泛化轴含人为干扰；固定块开环、无深度/触觉；碰撞/人机近距会毁任务；不能一近人就停 | 与 C15 区分：C19 做物理/人因安全；与逐控制步 QP 区分：对整块 T_a 步扫掠约束+人速外推+盲窗膨胀；任务感知「保护人手 vs 操作对象」；含双臂自碰撞 | 4 相机+EE/关节+URDF 可做几何；A18 决定 3D 精度；无训练可用现成检测器；CPU/GPU 轻量 | CPU/GPU 感知 10–30ms（待测）；URDF/标定；E13 调试 | §3.2：标定→手/障碍检测→chunk 扫掠→修复/选择→安全保持→日志→E13/E15 | 深度误差/误报降分/盲窗；回退 2D 膨胀+速度限制、无候选时保持；kill switch |
| **C20 BRPC 双臂角色-阶段协调头** **P0（新）** | 任务卡明确 hold+pull / hold+insert；隐式端到端协调在紧耦合任务不足 | 不复制 TwinVLA 两套 VLA；不加 CUBic 双码本；在共享主干上加 shared latent + 每臂 residual + 角色/阶段 token；弱标签来自官方 EE/夹爪事件；置信度低退回基础头 | 官方轨迹可自动提角色；轻量头；Co-VLA 共享/残差思路可借鉴 | 1 GPU 数小时–1 天；标签脚本 CPU；<10ms 推理 | §3.3：标角色→抽检→加头→E14 A/B→与 C18 共享特征 | 角色标签噪声/过约束；回退关闭角色门控，仅保留共享-残差或基础头 |
| **C21 HIRD 人因扰动检测与重做** **P1（新）** | human_1 移动物体、human_4 完成后撤销；API 无 condition 标签 | 与 C4 相位边界不同：用 C18 潜残差 + Δprogress 回退触发重定位/重做；无需人因训练数据；与 C19 协同（人手挡路先安全避让） | C18 残差在干净 holdout 标定；A20 阶段可用；A19 决定终态重做是否有效 | 复用 C18/C14；重定位用 C6/基础策略；重试上限 | §3.4：标阈值→E16 回放/debug→状态机→限重试 | 误触发/震荡/超时；回退仅在任务卡阶段验证或关闭，只做安全保持 |
| **PV-A' 接口 mock** P0 | 本地拦截接口/并发/语义错 | v6 加 C18/C19/C20 输出结构、安全状态、固定 T_a | README 可复刻 | CPU | E0：10k episodes 0 拒绝/0 串扰 | 回退 PV-C debug 校验 |
| **PV-B latent 代理** P0（升级 PV-B+） | 无真机时低成本排序机制 | v6 专测 C18：未来潜变量、反转动作为负样本、残差标定；不报绝对成功率 | 可行；成功分布限制明确 | GPU 1–2 天 | E12 离线门；未过只做辅助 loss | 代理过拟合；回退关闭 C18 推理使用 |
| **PV-C' 最小提交** P0 | 把假设变实测；debug-first | v6 分 V0/V1/V2：V0 基线（C0+C1+C13+C15+C17M0）；V1 +C18辅助+C19；V2 +C20/C21 | slot capacity=1 | 评测 slot | E6：T-1 网络测试→debug→scored→矩阵复盘 | slot/网络未知；回退最小 V0 |

**本轮修剪/降级**：
- C17 从「新主押注」降为 **P0 服务保底（M0）**；C17 M1 跨机负载均衡/迁移冻结，等 A17 + E11。
- 推理期视频扩散世界模型不立项（只保留潜变量）；C18 不依赖像素生成。
- 「人靠近就完全停机」剪除；改成 C19 任务感知安全（保护人手 + 允许自由侧接近对象）。
- 「按 condition 标签/任务卡 human_note 分支」剪除：API 不传 condition。
- 旧想法 9.9「3D 感知末端避碰」被 C19 吸收并升级为整臂+双臂+chunk 级+人因；不再单列。
- C9 外部数据/模型继续默认关闭（A6）；C11 继续空号；不重开被判否定的路由/任务专攻/自适应分块等。

## 3. 本轮新机制完整设计

### 3.1 C18 · BiSafe-WM：双臂交互潜世界模型（主押注）

**目标**：把官方 169h 成功轨迹变成「可预测未来、可比较动作、可检测异常」的潜动力学模型，同时服务训练与推理，不生成未来视频。

**符号**：
- 观测 `o_t = (I_t^1..I_t^4, s_t, l)`；状态 `s_t` 含左右臂关节/EE/夹爪/pivot/lower_body。
- 动作块 `a_t ∈ R^{T_a×d}`：joint 模式 d=7+7+1+1+7=23，ee 模式 d=6+6+1+1+7=21；拆成左右臂分量 `a_t^L, a_t^R` 与夹爪分量 `g_t^L, g_t^R`。
- 编码：`z_t = E_vis(o_t)`（冻结或 LoRA/EMA 编码器，输出视觉 token/池化向量），`u_t = E_state(s_t)`，语言 token `h_l`。动作 token 经 `E_act` 投影。
- 预测器 `G_θ`：输入 `[z_t, u_t, h_l, a_t]`，采用 blockwise causal mask（借鉴 GigaWorld-Policy / VeriVLA）：动作 token 可看当前观测/状态/语言，但**未来潜变量 token 不能反向影响动作**；任务 query `q_l` 与动力学分支分离，避免任务语义泄漏进动力学预测。

**预测头（共享主干，多任务读出头）**：
1. 未来潜变量：`ẑ_{t+k} = G_z(z_t, u_t, h_l, a_t)`，k=1..K（以 chunk 为单位，如 k=1,2,4；或细分为子块）。
2. 每臂后果：`ĉ_t^L = G_L(·)`，`ĉ_t^R = G_R(·)`，预测未来 EE 位移、夹爪变化、接触/推进概率（弱标签见下）。
3. 任务进展：`Δp̂_t = G_p(·, q_l)`，预测该动作块带来的阶段/步骤进展。
4. 预测不确定性：`σ̂_t`（小方差头/ensemble 2 成员）用于门控与残差归一化。

**训练目标**：
`L = L_act + λ_z Σ_k L_lat(ẑ_{t+k}, sg(z_{t+k})) + λ_arm L_arm + λ_p (Huber(Δp̂_t, Δp_t) + λ_rank L_rank) + λ_var L_var`

- `L_lat`：L1/余弦距离；目标用 stop-gradient + EMA 目标编码器防坍塌（V-JEPA 风格）。
- `L_arm`：未来 EE 位姿/夹爪的 smooth-L1 + 接触事件 BCE；接触弱标签来自 C14 分段器（夹爪闭合事件/EE 接近速度），pilot 先抽检。
- `L_rank`：正样本=真实动作块，负样本=反转动作为负样本（TapSampling）、同任务随机动作块、子块打乱；训练 `Δp̂(a+) > Δp̂(a-)` 的 margin ranking。`Δp_t` 标签先用归一化时间进度 `k/T`（TapSampling 的近似），A20 通过后替换/融合 `score_steps` 阶段进展。
- `L_act`：原动作专家/flow matching loss；C18 辅助 loss 只在训练期加入，权重 warmup，不改变接口输出形状。
- 坍塌/捷径防护：EMA 目标、stop-gradient、latent 方差/协方差正则；验证集同时监控「真动作 vs 反转/随机动作」的 Δprogress 排序准确率与未来潜变量线性探测。

**三种推理模式（逐步晋级）**：
- **M0（先做，训练期辅助）**：C18 只加辅助 loss，不改 `get_action` 行为；额外推理开销 0。通过 E12 离线门才升级。
- **M2（低开销监控，默认候选）**：每次调用在生成动作块后，用同一预测器前向得到 `ẑ_{t+T_a}` 并存下；执行完块后编码实际观测 `z_{t+T_a}`，残差 `r_t = ||z_{t+T_a} - ẑ_{t+T_a}|| / σ_res`。额外开销只在一个小头/单前向，目标 <20ms/chunk。残差用于 C14 异常/C21 扰动检测；**不采样额外动作**，延迟稳定。
- **M1（候选验证，需 A22 通过）**：仅在离线排序与在线预算均通过后，固定采样 K（如 4）个候选块（流匹配/噪声种子固定数），用 `S(a) = Δp̂ - λ_s risk̂(a) - λ_u σ̂(a)` 选最高；`risk̂` 可由 C19 约束违反量/预测碰撞风险提供。**避免触发式可变延迟**：要么固定 K 每次执行，要么固定最坏预算；不因「状态难」突然变慢而触发可信度问题。

**离线验证（E12）**：
1. 未来潜预测：6 任务试点上，`ẑ` 对真实 `z_{t+k}` 的 L1/余弦优于无动作条件基线；线性探测保留 EE/对象状态信息。
2. 进展排序：正/负动作块 pairwise 排序准确率 ≥0.80（设计目标），反转动作为负样本的 AUC ≥0.85。
3. 残差标定：干净 holdout 上 `r_t` 的 p99 阈值使每个 episode 误报 ≤5%；人为合成扰动（离线错位帧/动作反转/截断）能显著抬升残差。
4. 延迟：M2 额外 <20ms/chunk；M1 固定 K 的 P99 在 E5 预算内。任一不达标，C18 只保留 M0 辅助训练。

**训练数据与算力**：优先 6 任务 pilot（DisconnectEthernet、PlugCharger、FoldTowel、ZipUp、HangCup、PlacePhotoFrames）；动作块对齐采样；视觉特征先离线缓存（按 2–5Hz 关键帧+chunk 边界，避免 18.28M 帧全量重复编码）。pilot 估 1–2 GPU-days（实际以 profiling 为准）；全量在 E12 通过后追加。

### 3.2 C19 · HACS：Chunk 级人因安全交互层

**目标**：在模型输出与 C15 防火墙之间，加入物理上可验证的安全检查：整块动作执行期间机械臂/夹爪不进入与人手/人体的危险距离，双臂不自碰撞；在人不挡路时**不无故停机**，优先级是「合法且安全地继续任务」。

**输入（只使用 API 已有 + 公开机器人几何）**：
- 4 路 RGB（480×640）；头部左右近立体对（是否标定为 A18）。
- 当前左右臂关节 `q_t`、EE 位姿 `E_t^{L/R}`、夹爪开度；动作块里每步的关节目标（joint 模式默认；ee 模式需 IK，A8 未过不用）。
- G1 公开运动学/URDF（需拉取核对）用于连杆胶囊体近似；动作块展开为 `q_{t+k}`，再 FK 得到 `p_link(q_{t+k})`。
- 人手/人体检测器（开源手部关键点/人体分割/检测，选型在实现期定；输出 2D 框/关键点）。若 A18 通过则头部双目视差→3D 点 `p_h`；否则单目深度/2D 保守膨胀。

**形式化约束**（对 k=0..T_a−1 每一步、所有机械臂连杆 l）：
- 人机硬约束：`min_{h∈H_k} ||p_l(q_{t+k}) - p_h(t) - v_h·k/f|| ≥ d_safe`，其中 `p_h(t)` 为当前检测到的 3D 点，`v_h` 由前后帧估计（上限 `v_max`），`d_safe` 初始保守并留 `σ_unc = v_unc·T_blind` 膨胀；3D 不可靠时退化为 2D 框外扩 + 末端速度上限。
- 双臂自碰撞：`min_{l∈L, r∈R} d(link_l(q_{t+k}), link_r(q_{t+k})) ≥ d_self`。
- 近人速度软约束：当 `d ∈ [d_safe, d_warn]` 时限制末端/关节速度与加速度（`||Δp_ee|| ≤ v_allow(d)`），避免突然冲向人手。
- 任务感知例外：当人握着/扶着目标物体（如 DisconnectEthernet 手握网口），保护对象是**人手**而非目标物体本身；允许夹爪在保持 `d≥d_safe` 的前提下接近目标物体自由侧。若人手覆盖了全部可接近表面 → 保持/换臂/等待/轻拉；不得盲拉硬拽。

**若整块动作违反约束，按序尝试修复**（不改变 API 形状，仍返回 T_a 步）：
1. **块内重定时/限速**：对后续步做时间缩放/斜坡，保持终点/接触相位；检查修复后仍满足约束。
2. **笛卡尔偏移/换接近方向**：沿远离人手方向平移/绕障碍，代价小优先；可调用 C18/C3 生成替代候选并选 `Δp̂` 高且安全者。
3. **换臂**：若 C20 角色允许且另一臂可行，切换稳定/操作手（例如右手避开人手，左手完成拉动）；保持角色约束。
4. **安全保持/后退**：无安全可执行路径时，保持上一安全位姿或沿当前工具轴后退到 clearance 区域（不能直接零向量/pivot=0）；置 `human_blocked=1` 记录原因；下一调用继续重新评估，人不在了再恢复。
5. 所有输出仍经 C15：形状/dtype/finite/token/pivot/范围检查 + 回退上一有效块；C19 不得产生非法动作。

**伪代码**：
```
on get_action(obs):
  a = policy(obs)                      # includes C18 aux/C20 role
  H = detect_human(obs.images)         # 2D/3D hand+body points
  if H.blocking_surroundings(target):
      H = H.prioritize_hand()          # protect hand, not object
  q_sim = rollout_kinematics(obs.q, a) # joint mode; T_a steps
  for repair in [none, retime, offset, switch_arm, hold_retreat]:
      a_r = apply_repair(a, repair, H, q_sim)
      if satisfies(a_r, H, q_sim, d_safe, d_self, v_allow):
          return C15_firewall(a_r, meta)
  return C15_firewall(safe_hold_retreat(obs, a), meta)
```
（实际实现不每次跑满所有 repair；按预算/开关选择，最坏耗时需在 E13 标定。）

**局限（必须诚实写入风险）**：
- 块开环盲窗仍在：T_a=16 时人手可在 0.53s 内进入；C19 只能约束「计划块」并靠 T_a 调小来缩短盲窗。
- 深度/标定若 A18 失败，3D 硬约束不可信；退化为 2D 视觉安全与限速，不能声称几何最优。
- 安全半径过大会降低任务成功率（尤其人手在场景中时）；E13 必须同时报告任务成功率/步骤分与安全事件，不接受「零碰撞但零分」。
- 官方无安全评分/惩罚细则（A21）；不把局部 clearance 指标冒充官方分数。

**本地指标（日志）**：`min_human_clearance`、`self_clearance_min`、`human_blocked_ticks`、`repair_type_counts`、`unsafe_event_count`（局部摄像头/几何判定）；用于 E13 与 debug 视频复盘。

### 3.3 C20 · BRPC：双臂角色-阶段协调头

**目标**：让模型显式知道「这只手现在负责稳定还是操作、另一只手在配合还是独立」，而不是把 14 个关节一起当黑箱输出。

**角色弱标签（从官方数据自动提取，pilot 抽检）**：
- 对每个 episode 逐帧计算左右臂 EE 位移/速度、夹爪状态变化（需先过 A23 确认方向/尺度）、相对目标接触代理（EE 速度+Gripper 事件+C14 相位）。
- 规则示例（带滞回窗）：
  - `stabilize`：某臂 EE 在窗口内位移/速度低于阈值，且夹爪闭合/稳定接触，另一臂在移动或操作；
  - `manipulate`：某臂 EE 运动或夹爪事件活跃；
  - `co_move`：两臂 EE 运动在时间上同步/相关（如双手对折）；
  - `handover`：接触/主动臂切换的阶段边界；
  - `idle`：两臂都不活跃。
- 先用 6 任务 pilot 的视频抽检一致性；若阈值不稳，退化为 `stabilize/manipulate/idle` 三类，避免把噪声写进损失。

**结构（轻量，可插到任意主干）**：
- 共享主干隐状态 `h_t`；分解为
  - 协调共享潜变量 `c_t = g_s(h_t)`；
  - 左右残差潜变量 `c_t^L = g_L(h_t)`、`c_t^R = g_R(h_t)`；
  - 当前/预测角色嵌入 `e_t^arm = Emb(r_t^arm)`（推理用角色后验 `π(r|h_t)` 的 argmax/软分布）。
- 动作分解（借鉴 Co-VLA）：
  `a_t^arm = φ_arm^s(c_t) + φ_arm^r(c_t^arm) + φ_arm^{role}(c_t, e_t^arm, s_t^arm)`。
  角色项为低维 FiLM/token 调制，不复制整套 VLM；输出仍拼成原 action chunk 形状。
- 损失/约束：
  - `L = L_act + λ_role Σ_arm CE(π(r|h_t^arm), r̂_t^arm) + λ_res (||a_L^r||_1 + ||a_R^r||_1)`；
  - `stabilize` 模式：对稳定臂的 EE 漂移/速度加惩罚（保持在目标附近）；`co_move` 模式：加入双臂运动同步/相关性辅助（慎用，权重小）；`handover`：预测切换时刻；
  - 不强制所有任务同步（避免 Co-VLA 式中过正则；E14 可消融每项）。
- **置信度门控**：若 `max π(r) < τ_role` 或离线验证不通过，角色项置零，直接走基础动作头，保证不劣于基线；角色只作为软调制不硬锁定。
- 与 C18 共享 `h_t`/预测：C18 的每臂后果预测可作角色头的输入/监督补充（如 `stabilize` 臂未来位移应小）；先独立训练，E14 正信号后再接。

**评估**：角色标签与人工抽检一致率（设计目标 ≥0.85）、双臂重任务子集（DisconnectEthernet、PlugCharger、FoldTowel、ZipUp、PlacePhotoFrames、ToolboxStorage）成功率/步骤分与基线对比、OOD 条件（human_1/4）不回归、额外 <10ms。

### 3.4 C21 · HIRD：人因扰动检测与重做闭环（P1）

**问题分解**（来自任务卡）：
1. **抓取前/中重定位**（human_1）：对象被移动 → 原轨迹目标位姿失效，需要重新定位并从当前可执行阶段继续。
2. **完成后撤销**（human_4）：ZipUp 被拉开、FoldTowel 被翻开、PlugCharger 被拔起 → 终态被破坏，需要检测并重做；是否能在评测中修复取决于 A19（成功后是否立即结束/固定时窗）。
3. **人或手占用目标**（Disconnect human_4 手握网口）：不是任务撤销，但可能需要等待/换手/安全接近；由 C19 处理，C21 不做误重做。

**检测信号**：
- C18 残差 `r_t` 高于按任务/按阶段标定的阈值（C14 阶段可调制阈值，接触瞬间误报单独校准）；
- C14 `Δprogress` 预测/实际不一致，或阶段/advance 概率回退；
- 可选低频率 task-step 验证（仅在触发后，固定预算）用于确认终态是否仍满足最后一步。
- 连续 2 个 chunk 边界超阈值才升级（滞回），避免单帧遮挡/接触噪声触发。

**状态机**：
```
NORMAL: execute base policy; store C18 predicted latent & C14 phase
  if residual_high(2 consecutive) or progress_regressed:
      -> VERIFY: re-encode current obs; re-estimate phase/step (cheap; optional VLM fixed budget)
  if confirmed disturbance:
      -> RELOCATE: re-localize object (C6 retrieval / wrist-head search / language-conditioned pointing)
      -> REDO: choose nearest feasible phase/step policy; if human hand blocks -> C19 hold/approach
          retry count += 1; if retry > K_redo (e.g., 2): stop redo, safe hold / other subtask
  else:
      -> NORMAL (log false-alarm)
```
- **不按 condition 硬编码**：API 不给 human_1/4 标签；只根据残差/进展与实际观测决定。
- 对完成后撤销：若 episode 固定时长/终态评分，重做有价值；若成功后立即终止，则只能处理中途移动（A19）。
- 防止震荡/无限重做：重试上限、冷却窗口、状态回退需通过 C14 阶段确认；C21 的 redo 动作仍经 C19 安全检查。
- E16 通过线：在 human_1/human_4 条件的回放/调试任务上，重定位/撤销召回 ≥0.8、每 episode 误触发 ≤5%（设计目标），ZipUp/FoldTowel/PlugCharger 重做后步骤分上升；否则仅保留日志/关闭。

## 4. C13 · MiX-32 v2 与 C18 数据管线（增量）

继承 v5：四级采样（M=32/ε=0.05/τ=0.5/α=0.5/γ=0.5/b_max=3/r_rec 0→0.08/λ_h=0.45,0.33,0.22），任务级 ε-floor、运动加权不压接触帧、5 条同义语言按路采样、holdout 每任务 2%（≥5 eps）且排除官方示例。本轮新增：

1. **C18 对采样**：对每条 episode，按 chunk 长度 `T_a` 在时间轴上对齐采样 `(o_t, a_t, o_{t+T_a})`；视觉特征按关键帧（2–5Hz/chunk 边界）离线缓存，避免 18.28M 帧重复编码；pilot 6 任务先做。
2. **负样本构造**：`a_t` 反转（时间反向）、同任务随机 chunk、子块打乱、截断/零动作扰动；用于 Δprogress ranking 和潜变量动作条件判别；不新增 episode、不重计任务权重。
3. **Δprogress 标签**：默认 `k/T` 归一化时间（线性近似，TapSampling 同款自监督近似，不声称物理真值）；A20 抽检通过后用 `score_steps` 阶段边界生成更细的 phase/Δprogress 标签，与线性标签融合。
4. **角色弱标签**：C20 的稳定/操作/交接/共动/idle 标签；A23 未确认前不依赖夹爪方向绝对值，改用 EE 速度/夹爪变化事件+视频抽检。
5. **A9 审计扩展**：本轮已核对 HangCup 示例在训练集；将示例核对脚本扩展到本轮抓取的 7 任务 + 其余任务，生成审计日志；任何在训练集内的示例从 holdout 排除；正式训练是否使用示例按 A6/规则确认。
6. **数据缺口处理**：不伪造人因干扰视频；C21 只用无监督残差；C19 用几何+检测器；若 A6 允许外部数据，优先考虑公开人-物交互/深度/手部数据做安全感知预训练，而非补充模仿动作。

## 5. 原型栈与提交节奏（debug-first，V0→V2）

- **PV-A'（扩展）**：在 v5 动态 N 端口/chaos/10k episodes/32×5 语言/pivot/token/换电重连基础上，新增：C18/C19/C20 输出结构与非法安全回退测试；C19 安全保持动作仍合法（非零 pivot 默认、shape/dtype/finite）；每端口独立安全状态；0 ACTION REJECTED、0 跨端口串扰。
- **PV-B+（C18 离线代理）**：不再做通用「latent 保真」泛化承诺；专测 C18 的（a）未来潜预测优于无动作基线；（b）正/负动作块 Δprogress 排序；（c）干净 holdout 残差阈值。只在 6 任务 pilot 上排序机制，不报绝对成功率；未过门 → C18 只保留 M0 辅助或关闭。
- **PV-C' 分阶段提交**：
  - **V0 最小基线**：C0 + C1基础动作头（官方数据/C13）+ C15 + C17 M0 + N 端口；先确保零接口错、有结果矩阵。
  - **V1**：+C18 M0 训练辅助 + C19 几何安全（先只记录不拦截，再逐步启用保持/限速；每步 kill switch）。
  - **V2**：+C20 角色头（置信度门控）+ C21（仅在 A19 允许重做且 E12/E16 正信号时）；C18 M2/M1 按 E12/A22 再开。
- **顺序**：T-1 20:00 前网络测试 → PV-A' 通过 → 有 unscored slot 就先校准 A1/A2/A4/A8/A18/A23 与 C19 安全日志 → scored 210min 冻结配置 → profile task×condition 矩阵/视频复盘 → 下轮只保留有正信号的机制。

## 6. GRACE v6 架构（增量）

```
obs ─> [C15 CAAG preflight / 端口隔离 / 动作防火墙] ─> [C17 MSO-RG M0 调度/SLO 监控/换电重连]
  │
  ├─> [C0 协议适配] ─> [共享主干 + C13 训练]
  │        ├─> [C18 BiSafe-WM 潜世界模型: 未来潜变量 / per-arm 后果 / Δprogress / 残差]  (训练辅助 + 推理小头)
  │        ├─> [C14 EPCH: 阶段-接触-进展] <── 共享特征/预测
  │        └─> [C1 动作头 + C20 BRPC 角色/阶段 token: shared + residual + role]
  │
  ├─> [C3 v2 verifier: C18 Δprogress 排序; 固定预算] ─┐
  ├─> [C19 HACS: 手/人体 3D + 整臂扫掠 + 双臂自碰撞] ─┼─> [C15 动作防火墙] ─> API chunk + pivot + meta.token
  └─> [C21 HIRD: 残差/进展回退 -> 重定位/重做] <──────┘
```

- 训练期：C13 v2 + C18 辅助 loss + C20 角色弱标签 + C7 恢复对；C14 用 stage/contact 弱监督。
- 推理期新增目标：C18 M2 + C19 合计尽量 <50ms/chunk（具体以 E5/E12/E13 profiling 为准）；M1 需固定 K 预算且 A22 通过；不生成视频。
- 回退层级：`C21 关 → C20 角色项关 → C18 M1/M2 关（保留 M0）→ C19 只记录/限速 → 基线 V0（C1+C15+C17M0）`。每一层都有环境变量/配置开关。

## 7. 实验计划 v6（E0–E16；通过线为设计目标，非已测结果）

| ID | 内容 | 通过线/判据 | 依赖/备注 |
|---|---|---|---|
| E0=PV-A' | 动态 N + chaos + 10k episodes + 32×5 语言 + token/pivot + 换电重连 + C18/19/20 结构 | 0 拒绝/0 NaN/0 串扰；回退合法；P99 在预算 | 任何提交前 |
| E1 | 基础动作头 + T_a/horizon + C13 数据消融 | 多时域不劣于单时域；选 pilot T_a；A9 审计 | 为 E15 提供候选 T_a |
| E1.5=PV-B+ | C18 离线：未来潜预测、反转/随机动作排序、残差标定 | 见 E12 | 未过不启用 C18 推理 |
| E2 | C3 v2 verifier（C18 Δprogress，固定预算）AUC/候选增益 | 排序提升且 P99 不增；高置信跳过 | E12；A22 |
| E3 | C4 边界监控/残差 FPR/AUC | FPR<5%（干净）/AUC>0.8 | C18 M2 + debug |
| E4 | C6 检索（C21 重定位辅助）top-1 误差/延迟 | 优于基线且 <10ms | 可选 |
| E5 | C15/C2 服务压测 + 3.5h soak + 换电/重连 | 无崩溃/泄漏；P99 稳；重连恢复；0 跨端口串扰 | N=3+动态 N |
| E6=PV-C' | debug-first 首提交（V0→V1） | 零接口错；A1/A2/A4/A8/A18/A23 有实测；拿到矩阵 | T-1 网络测试 |
| E7 | scored 单变量 A/B | 相对基线正收益且可复现；否则回退 | E6 后 |
| E8=C14 | 阶段/接触/进展离线 + pilot | 边界 F1≥0.8；AUC≥0.85；ECE≤0.1；<10ms | 失败仅日志 |
| E9=C16 | lean/survival 压力测试 + 质量回归 | 延迟缓解且不显著丢步骤分 | 不达标只留 runbook |
| E10 | 结果矩阵复盘（task×condition×video） | 每格有结论/下一轮修复项 | 每次 scored/debug |
| E11=C17 | 多机 chaos + M0 监控 vs 单机 | 0 串扰/0 拒绝；换电不丢任务；不开放 M1 | A17 |
| **E12** | **C18 离线**：6 任务未来潜/行动作排序/残差/延迟 | 排序 acc≥0.8；反转 AUC≥0.85；干净残差误报≤5%；M2 额外 <20ms | A20/A22；pilot 6 任务 |
| **E13** | **C19 安全**：几何/URDF 单元 + 回放 + 真机 debug；任务成功率对照 | 脚本化近人场景 0 硬违规（局部指标）；不出现因安全层导致明显步骤分回归；非法动作为 0；可关闭 | A18/A21/A22；G1 URDF |
| **E14** | **C20 角色**：标签抽检 + 双臂重任务子集 A/B | 角色抽检一致≥0.85；双臂任务不劣于基线且有改进趋势；<10ms；低置信回退有效 | A23；pilot |
| **E15** | **T_a 安全交互扫描**：T_a∈{4,8,16} 下人类移动回放/debug，盲窗/延迟/成功率 | 选「无成功率回归且违规最低/延迟可接受」的最小 T_a；记录盲窗与 v_h 假设 | E1/E13；metadata 固定 |
| **E16** | **C21 扰动重做**：human_1/human_4 回放 + 真机 debug | 撤销/移动召回≥0.8、误触发≤5%/episode；重做后步骤分提升；重试上限有效 | A19；profile 条件矩阵/视频 |

## 8. 资源与时间表 v6（6 周，按可用 slot 调整）

- **资源假设**：1–4 张 GPU；C13/索引 CPU <30min；C18 pilot 1–2 GPU-days（估），全量按 profiling；C20 头 1 GPU 数天；C19 无训练（感知模型推理 CPU/GPU）；评测 slot 以 API 为准；T-1 网络测试固定成本。
- **Week 1**：邮件问全 A6/A18/A19/A21/A22/A23/规则；C0/C15/PV-A' + C17 M0 端口基线；C18 数据对采样脚本（6 任务）；C20 角色标签脚本 + 10 段视频抽检；C19 收集 G1 URDF、相机标定与手部检测器选型。
- **Week 2**：C18 pilot 训练与 E12 离线；C20 头训练/E14 离线；C19 几何原型（只记录不拦截）；PV-B+ 门；如 A6 允许，评估 UnifoLM-WLA/MolmoAct2 微调底座与延迟。
- **Week 3**：接入 C18 M0 辅助 + C19 日志；E13 回放；启动 V0 最小提交（unscored 可用则先校准 A18/A23/C19 日志，否则 scored）；E6 矩阵复盘；T-1 网络测试。
- **Week 4**：C19 逐级启用修复（限速→保持→重定向）；E15 T_a 扫描；C18 M2 残差 + C21 原型（若 A19 允许）；E14/C20 任务对照。
- **Week 5**：E12 通过则接 C3 v2 固定预算 verifier；C21 E16 回放/debug；全量数据训练（C13 v2+C18/C20）；E13/E16 正信号筛选；准备回退配置。
- **Week 6**：冻结 V2 或回退 V1/V0；最终 scored；E10 全条件矩阵+视频复盘；记录下一轮只保留正信号项。

## 9. 风险登记 v6（增量；继承 v5 的运营风险）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| 占位榜继续被误当真实竞品 | 已发生/高 | 本轮再次实查；只用公开文献作架构参照 | 任何占位数字不进决策 |
| C18 潜表征坍塌/走捷径（忽略动作） | 中高/高 | EMA 目标/stop-grad；反转动作为负样本；验证正/负动作排序与线性探测 | E12 不过仅保留 M0 辅助或关闭 C18 |
| C18 进展标签噪声（score_steps 难自动对齐） | 中高/中 | 先用归一化时间 + ranking；A20 抽检；阶段标签仅作辅助 | 回退线性时间标签/只做残差监控 |
| C19 深度/标定失效（A18） | 中高/高 | 先测双目视差与机器人几何一致性；不通过则 2D 膨胀+限速 | 关闭 3D 硬约束；只保留保守限速/记录 |
| C19 过度保守导致任务成功率下降 | 中高/高 | 任务感知接近；安全半径只在 debug 调参；E13 同时看任务分与安全事件；只拦硬违规 | 关闭保持/修复，仅告警/限速；最终 kill switch |
| T_a 盲窗内人突然进入（不可反应） | 中/高 | 选较小 T_a（E15）；对块内预测轨迹加不确定性膨胀；不把「块内安全」宣传成绝对安全 | 若 E15 显示 T_a 无法兼顾精度与安全，优先任务分并明确风险 |
| C20 角色弱标签噪声/过约束 | 中/中 | A23 先确认夹爪；只做软调制/置信门控；手动抽检；可关闭各辅助 loss | 关闭角色项，仅留共享-残差或基础头 |
| C21 误触发/重做震荡/超时 | 中/中 | 两帧确认+滞回；按阶段阈值；重试上限；C19 阻挡时先等待；result viewer 视频复核 | 关闭 C21，只保留终态检查/日志 |
| 成功后立即终止导致 C21 无效（A19） | 中/中 | 先邮件/debug 确认；C21 仅作为 P1 | 降级为中途重定位/仅记录 |
| 外部模型/数据政策不允许（A6） | 中/高 | 默认纯官方数据；只把 UnifoLM/MolmoAct2 当待确认候选 | 不启用外部权重/数据，本地训练基线 |
| 安全和成功指标冲突（官方无安全分 A21） | 中/中 | 主目标仍为成功率/步骤分；安全层只防明显危险，不做无法验证的保守优化 | 依据 E13 的分数回归阈值调保守度/kill switch |
| 同时上 C18/C19/C20 过复杂 | 中/高 | V0/V1/V2 分层；每层独立 kill switch；E7 单变量 | 回退 V0（C1+C15+C17M0） |

**当前方案最大风险**：主押注从「纯工程服务编排」转成「模型能力」后，C18/C19/C20 都依赖底座策略有基本可用的操作能力，且三者叠加可能引入延迟与误报。C18 若在 E12 无法证明「动作条件未来潜预测/进展排序/残差」优于随机（尤其没有失败与人因数据），C19 若因 A18 标定失败或过度保守伤分，则主押注收益可能为负。因此本轮纪律是：**C18 只先从 M0 辅助 + M2 监控切入，C19 先记录后拦截，C20 只做软调制**；任一 E12/E13/E14 不过即回退到 V0（C1+C15+C17M0）与 C14 门控基线，不用「看起来先进」压过实测分数。

## 10. 来源清单（检索日期 2026-12-20；前轮 2026-12-19/20 快照延续）

- 赛事/任务：`https://unibot.unitree.com/challenges.html`（32 任务、五泛化轴、32000 eps/169h）；`https://unibot.unitree.com/leaderboard.html`（仍 Coming Soon）；`https://unibot.unitree.com/runs.html`（仍 Coming Soon）；`https://unibot.unitree.com/api/schedule/week`（2026-12-21 起时段/容量）；`https://unibot.unitree.com/profile.html`（结果矩阵/视频查看器，前轮）。
- 任务卡（本轮实查）：
  - `https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json`
  - `https://unibot.unitree.com/tasks_v2/zip_up/info.json`
  - `https://unibot.unitree.com/tasks_v2/disconnect_ethernet/info.json`
  - `https://unibot.unitree.com/tasks_v2/plug_charger/info.json`
  - `https://unibot.unitree.com/tasks_v2/fold_towel/info.json`
  - `https://unibot.unitree.com/tasks_v2/place_photo_frames/info.json`
  - `https://unibot.unitree.com/tasks_v2/toolbox_storage/info.json`
  - `https://unibot.unitree.com/tasks_v2/organize_tools/info.json`
  - `https://unibot.unitree.com/tasks_v2/color_arrangement/info.json`
  - `https://unibot.unitree.com/tasks_v2/syring_water/info.json`
  - 同轮 `fold_towel`/`plug_charger` 曾遇 522 后重试成功；`stack_bowls` 404（slug 待查）。
- 接口模板：`https://github.com/unitreerobotics/unibot_submission`（README：metadata/obs/action/T_a/N 端口/token/交互质量 §6；2026-12-20 搜索索引）；本地快照 `/tmp/unibot_repo.md`（2026-12-19，前轮）。
- 数据集：
  - `https://huggingface.co/api/datasets?author=unitreerobotics&search=G1_Dex1`（32 套索引；前轮汇总 33,276 eps/18,282,246 frames/169.28h）
  - `https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DisconnectEthernet`（1025 eps/323,878 frames；stats pivot/gripper；apache-2.0，lastModified 2026-10-14）
  - `https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel`（1053 eps/814,363 frames）
  - `https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup`（1043 eps；stats pivot/gripper；示例 episode 泄漏核对前轮）
- 论文/工程：
  - SafeVLA-Bench: `https://arxiv.org/abs/2606.00773`
  - SafeVLA: `https://arxiv.org/abs/2503.03480`
  - H1 predictive safety filtering: `https://doi.org/10.5281/zenodo.24718071`
  - Proactive hierarchical CBF: `https://arxiv.org/abs/2505.16055`
  - COSMIK-MPPI: `https://arxiv.org/abs/2604.10358`
  - TwinVLA: `https://arxiv.org/abs/2511.05275`；OpenReview `https://openreview.net/forum?id=jG9W6nAwVz`
  - CUBic: `https://arxiv.org/abs/2605.13452`；CVPR `https://openaccess.thecvf.com/content/CVPR2026/html/Wang_CUBic_Coordinated_Unified_Bimanual_Perception_and_Control_Framework_CVPR_2026_paper.html`
  - Co-VLA: `https://arxiv.org/abs/2606.20285`
  - WIS: `https://www.frontiersin.org/journals/neurorobotics/articles/10.3389/fnbot.2026.1940438/full`
  - TapSampling: `https://proceedings.mlr.press/v306/zhao26by.html`；`https://arxiv.org/abs/2605.25547`
  - VeriVLA: `https://arxiv.org/abs/2610.21985`
  - GigaWorld-Policy: `https://arxiv.org/abs/2603.17240`
  - UnifoLM-WLA-1.0: `https://github.com/unitreerobotics/unifolm-wla`
  - MolmoAct2: `https://github.com/allenai/molmoact2`；`https://arxiv.org/abs/2605.02881`
  - DreamZero: `https://arxiv.org/abs/2602.15922`；WALL-OSS-0.5: `https://arxiv.org/abs/2605.30877`
  - WAM vs VLA robustness: `https://arxiv.org/html/2603.22078v3`
- 新闻/背景：`https://www.163.com/dy/article/L1GDPSOM0556I485.html`（2026-07-10，DAPTO 2/32 任务/32000 样本/169h/五泛化）；`https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html`（2026-07-11）。
- 官方规则文档（仍不可读，待登录/人工）：中文 `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`；英文 `https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`。
- 访问说明：`curl` 直接访问官网 JSON/HTML 常返回 HTTP 567 人机验证；`leaderboard_data.json` 本轮 522。以上以 webfetch/搜索可核验结果为准；最终规则以官方登录页和 `challenge_support@unitree.com` 回复为准。

## 11. 下轮迭代计划与待核实

1. **A18/A19/A21/A23 + A6 邮件/规则**：一次问清相机标定/深度、episode 终止与成功后是否可重做、安全违规判罚、夹爪数值语义、外部模型/数据政策；更新本文件。
2. **C18**：实现 chunk 对齐采样与反转/随机负样本；先在 6 任务 pilot 上跑 E12（未来潜/Δprogress 排序/残差/延迟）；未过只留 M0 辅助；通过后接 M2 残差与 C3 v2。
3. **C19**：确认 G1 URDF 与头部双目标定；实现手/人体检测 + 整块正向运动学扫掠检查；先在本地回放/日志模式验证，再逐步开启限速/保持/修复；E13/E15 同时报告任务分与安全事件。
4. **C20**：完成夹爪语义核查与角色弱标签抽检；接入共享+残差+角色软调制；E14 在双臂重任务上 A/B；低置信必须回退基础头。
5. **C21**：先确认 A19；用 C18 残差+C14 进展在 ZipUp/FoldTowel/PlugCharger/Disconnect 的 human_1/human_4 条件回放/调试；E16 不通过则关闭。
6. **V0 保底**：无论模型线进展如何，先完成 C0/C15/C17 M0 的最小提交与 T-1 网络测试；拿到真实 task×condition 矩阵后，所有机制按实测单变量晋级/淘汰。
7. **数据审计**：把示例 episode 核对脚本扩展到全部 32 任务；排除 holdout；确认 5 条语言与 API 措辞（A4）；任何外部数据/权重未获书面确认不启用。

## 12. 一句话押注 + 当前最大风险

**押注：C18 BiSafe-WM——用官方 169h 训练轻量、动作条件、因果遮罩的双臂交互潜世界模型，把未来潜预测同时用于 C3 候选验证、C14 阶段进展与 C21 人因扰动重做，再叠加 C19 chunk 级人因安全盾与 C20 双臂角色-阶段协调头；在不生成视频、不突破固定 chunk 接口的前提下，把「安全交互 / 双臂协调 / 世界模型」合成一条能上真机消融的主线。**

**当前最大风险：C18/C19/C20 均依赖底座策略基本可用，且成功演示数据没有失败/人因样本；C18 可能学不到可校准扰动信号，C19 可能因 A18 标定失败或过度保守伤任务分，C20 角色弱标签可能噪声过大。纪律是先 M0 辅助/先记录后拦截/只软调制，E12/E13/E14 任一不过即回退 V0（C1+C15+C17M0）与 C14 门控基线。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 想法区 · R5 · 灵感词：**安全交互 / 双臂协调 / 世界模型**（2026-12-20）

> 本轮任务：用一届真实硬件挑战赛的约束，检验三个灵感词能否收敛成一条主线，而不是三张互不相干的「技术海报」。以下外部事实均在 2026-12-20 检索；完整设计、公式与实验见产物区 v6。

## 1. 先把灵感词压到比赛机制上

**安全交互**：这不是「加一个急停」。UniBot 的五类泛化条件包含「人为干扰」（[官方挑战页](https://unibot.unitree.com/challenges.html)，2026-12-20）；本轮实查的任务卡显示干扰有两种系统模式：抓取前/过程中移动物体（如 `place_photo_frames` 的「相框向上移动」、`plug_charger` 的「抓插头前进行移动」），以及**完成后人为撤销**（`zip_up`「拉上拉链之后拉开」、`fold_towel`「将叠完的毛巾翻开」、`plug_charger`「将插头拔起」；[ZipUp](https://unibot.unitree.com/tasks_v2/zip_up/info.json)、[FoldTowel](https://unibot.unitree.com/tasks_v2/fold_towel/info.json)、[PlugCharger](https://unibot.unitree.com/tasks_v2/plug_charger/info.json)）。更麻烦的是 `disconnect_ethernet` 的 human_4 是「移动道具手握网口」，同时其步骤 1 要求「夹住网口再夹住网线」——人就在任务对象旁边，不能一靠近就全面停机，必须「安全地继续做任务」（[DisconnectEthernet](https://unibot.unitree.com/tasks_v2/disconnect_ethernet/info.json)）。API 传进来的只有单条 `language`，没有 condition 标签，所以不能按条件硬编码；只能从观测里推断状态。

**双臂协调**：官方任务里大量是紧耦合的 hold-and-act：`disconnect_ethernet` 一手固定网口一手拔线、`plug_charger` 一手抓插排一手插插头、`fold_towel` 两手配合对折、`zip_up` 一手持包一手拉拉链。单臂 VLA 拼成双臂（TwinVLA，ICLR 2026，[arXiv:2511.05275](https://arxiv.org/abs/2511.05275)）和共享 token（CUBic，CVPR 2026，[arXiv:2605.13452](https://arxiv.org/abs/2605.13452)）都说明：协调需要显式结构；Co-VLA 的 shared/residual latent 把紧协调任务成功率提升 27%，但 OOD 仍高度依赖执行期调制（[arXiv:2606.20285](https://arxiv.org/abs/2606.20285)）。我们不重训两套 VLA，而是在同一主干上加轻量的「角色-阶段」协调头：**stabilize / manipulate / handover / co-move / idle**，并让非主导臂受「稳定目标」约束。

**世界模型**：不必在真机上跑 14B 视频扩散。GigaWorld-Policy 证明可以做成 action-centered：动作只依赖当前观测，未来视频是可选分支，推理可以只解码动作（[arXiv:2603.17240](https://arxiv.org/abs/2603.17240)）；VeriVLA 用 JEPA 潜世界模型预测未来视觉潜变量和 Δprogress，做候选动作验证（[arXiv:2610.21985](https://arxiv.org/abs/2610.21985)）；TapSampling 反转动作为负样本，训练任务进展 verifier（[PMLR v306](https://proceedings.mlr.press/v306/zhao26by.html)）。这给我们一条便宜得多的路：**训练时用未来潜预测作辅助 loss；推理时用同一预测头做进展打分和扰动残差，不生成像素、不跑视频扩散。**

## 2. 约束逼出来的设计事实

1. **执行是开环整块**：`get_action(obs)` 返回固定 `action_chunk_size` 的整块动作，评测端执行完才再调用（[提交模板 README](https://github.com/unitreerobotics/unibot_submission)）。`action_chunk_size` 在 metadata 中固定，不能按阶段切换。因此逐控制步的 QP 安全过滤（如 H1 的做法，[doi:10.5281/zenodo.24718071](https://doi.org/10.5281/zenodo.24718071)）无法直接搬用；我们只能对**整块 T_a 步**做预测式安全约束，或把 chunk 调小。块内早停只能阻止沿危险轨迹继续走，不能缩短「人到机器人下一次看到」的盲窗；盲窗 = T_a / f。按 30fps 估算：T_a=4/8/16 对应 0.13/0.27/0.53s。T_a 是安全交互的主旋钮，但必须和 E1 的精度/延迟一起扫。
2. **没有力/触觉，也没有显式深度**：观测是 4 路 480×640 RGB + 本体状态。头部左右相机在数据集中是 rectified stereo pair（HF 数据卡），但 API 未给内参/外参，标定是否可直接用是 A18。安全层若拿不到可靠 3D，就退化为保守的 2D 膨胀 + 速度限制，不能假装有精确几何。
3. **数据全是成功演示**：169.28h / 33,276 episodes / 18.28M 帧里没有失败、恢复、人因干扰视频。这决定了：人因扰动不能靠监督学习，只能靠**几何安全 + 无监督预测残差 + 任务卡评分步**。夹爪数值方向/单位也未确认（A23），角色弱标签不能直接假设「数值大 = 张开」。
4. **安全与成功是两回事，但 UniBot 只公布成功/步骤分**：SafeVLA-Bench 在 LIBERO 上发现成功率 >90% 的策略仍有 18–28% 的 unsafe rollout；RoboCasa-365 上 9 个策略的「成功但不安全」占比达 38.0–55.8%，成功率从 43.1% 升到 81.9% 时 Safety 仍在 48.9–52.0% 徘徊（[arXiv:2606.00773](https://arxiv.org/abs/2606.00773)）。我们不把「安全」当独立奖励去牺牲分数（官方是否对碰撞扣分未知，A21），而是用它保住「人因干扰下仍能拿分」。
5. **前轮主押注 C17 是保底，不是天花板**：多机编排/端口隔离/换电重连保证不因工程错误丢分，但不直接提高 32 个任务的平均成功率。C17 保留为 M0 服务基线，主押注回到模型侧能力。

## 3. 本轮收敛出的创新点

- **C18 · BiSafe-WM（主押注）**：轻量、动作条件、因果遮罩的双臂交互潜世界模型。输入当前观测/状态/语言/候选动作块，预测未来潜变量、每臂后果、Δprogress 与风险残差。训练时作为动作主干的辅助 loss；推理时驱动 C3 候选验证、C14 阶段进展和 C21 扰动检测。**不生成未来视频**，目标是额外开销 <20ms。
- **C19 · HACS（P0 安全交互）**：chunk 级人因安全层。用头部双目/近似深度 + 手部检测 + G1 正运动学，在返回的整块动作上检查人与机械臂/夹爪的扫掠距离和双臂自碰撞；遵守「保护人不等于停机」：人手靠近但仍需操作对象时，允许从自由侧低速接近；无安全候选才保持/后退。把老的 9.9「末端碰撞避免」升级为「整臂 + 双臂 + 人因 + 任务感知」。
- **C20 · BRPC（P0 双臂协调）**：从官方数据自动提取稳定/操作/交接角色弱标签，给动作头加共享协调潜变量 + 每臂残差 + 角色 token；稳定臂受保持约束，协调不确定时退回基础动作头。
- **C21 · HIRD（P1 扰动重做）**：C18 预测残差 + 进展回退检测人因扰动；重定位目标，按评分步从回退点重做。直接覆盖 ZipUp/FoldTowel 的完成后撤销和所有 human_1 物体移动。

**明确不做**：推理期视频扩散世界模型；无条件「人靠近就停」；按 condition 标签分支（API 不提供）；把未确认的外部预训练模型当默认底座（A6）；继续加新基础设施大工程。

## 4. 一句话押注

**最值得押注的是 C18 BiSafe-WM：用官方 169h 训练一个轻量、动作条件的双臂交互潜世界模型，把未来潜预测同时用于候选验证、阶段进展和扰动残差，再叠加 C19 chunk 级人因安全盾与 C20 双臂角色-阶段协调头——在不生成视频、不突破固定 chunk 接口的前提下，把「安全交互 / 双臂协调 / 世界模型」合成一条能上真机消融的主线。**
<!-- IDEA:END -->
