<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 人形机器人 / 边缘计算 / 产学研合作）· session r1 · 第 6 轮

**本轮随机灵感词**：人形机器人、边缘计算、产学研合作（任务模板标「第 1 轮」，按状态文件实际进度记为第 6 轮）
**上一轮基础**：SC2M-5 全量继承——两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP/BPM、免疫层 DRG（P-18）/ 前瞻层 PHM（P-19）/ 恢复层 DRT（P-20）、零等价回退（定义 16）、地基 P-01–P-14 规格不变。**灵感词复用规则**：三词均为新词，各立一项；产学研合作兼作战略消费（资产分级借力=统一合规门 G5，收编 P-05）。本轮落地：人形机器人→**P-21 WBH 全身微位形**（空间边界层，承 E-pivot 轴正式立项）；边缘计算→**P-22 EIE 吞吐经济学**（时间边界层，**本轮押注**）；产学研合作→**P-23 OAI 资产分级供给**（数据边界层，条件立项于 G5）。**统一命题：SC2M-5 管「给定空间/时间/数据之内怎么调度」，SC2M-6 把空间、时间、数据三个边界本身变成决策变量。** 本轮新增运行时组件依旧零 arm/grip 通道写入（WBH 仅写 pivot 通道并补全链 FK oracle；EIE 零通道写入；OAI 离线）——命题 7 连续第二轮零重证。UB-G2 维持封存。

## 0. 赛事核实 v6（2026-12-05 第二遍复核；F1–F14 承同日第 4–5 轮核实，不重复列表）

| # | 本轮新增/复核事实 | 来源 |
|---|---|---|
| F15 | 提交模板 v2（unibot_submission @edd0a1c9，commit 未变，承 F14）**全文系统化读取**：metadata 为声明式旋钮面——①`obs_delta_indices` 的键决定**传输哪些观测**（未声明键不传输）+ 帧偏移堆叠（≤0、严格递增、不足补首帧）；②`image_resize` 由**评测端发送前缩放**（原生 480×640）；③`action_chunk_size=T_a` ≥1 **每提交固定**；`get_action` 为**串行调用**（chunk 按序执行完才被再次调用）；依赖 numpy/msgpack/websockets/Pillow（v2 commit 自述「修改传输前序列化」——图像编码推测存在，以实测为准） | github.com/unitreerobotics/unibot_submission README §1–§5，检索 2026-12-05 |
| F16 | 动作目录含 **`action.pivot` [7]（"Lower-body / pivot target"，shared 必返键，joint/ee 互斥之外恒需返回）**；观测含 `observation.state.lower_body` [15]；例程返回全零 | 同上 §2–§3 |
| F17 | UNICALIB v0.2.1 URDF 表：**G1(29 DoF) 运动链 = pelvis → waist yaw/roll/pitch → arm**（G1_D 为 AGV+lift+waist pitch+yaw；腰锁定版本不支持 eye-in-hand）；`g1_29dof_rev_1_0.urdf` 随仓可取——腰三自由度 + 全链 FK 的官方依据 | github.com/unitreerobotics/uni_calib README，检索 2026-12-05 |
| F18 | UnifoLM-WLA-1.0：6B、约 2,500h 真机数据、**单模型协调 64 任务（桌面操作+全身操作）**、tagline「One Model Driven, Whole-Body Coordination」；底座 starVLA + Qwen-Image；已发布 UnifoLM-ER-1/ER-Flow/WLA-1.0-Base；数据 collections：unibot-v1-challenge-dataset / **unifolm-wbt-dataset**（全身操作数据）/ unifolm-g1-dex1-dataset | github.com/unitreerobotics/unifolm-wla README @0a1aa87b，检索 2026-12-05 |
| F19 | **UnifoLM-WMA-0-Base / WMA-0-Dual 存在**（gated:auto，license tag Apache-2.0，创建 2025-09-17，lastModified 2026-09-13，68 likes；文件含 world_model_interaction.gif、unifolm_wma_base.ckpt）——官方世界模型系列（语义待卡验证，卡面 gated） | HF API api/models/unitreerobotics/UnifoLM-WMA-0-{Base,Dual}，检索 2026-12-05 |
| F20 | unibot-v1-challenge / unifolm-g1-dex1-diversemanip-dataset / unifolm-vla-0 直接 API 均返回 Invalid username or password——**数据集 gated/restricted**（存在性确认，获取需授权申请） | HF API，检索 2026-12-05 |
| F21 | unitreerobotics org 另有 ~30+ **公开**数据集（G1_Dex1/Dex3/Z1_Dual 系列，实机+仿真；`unitree_sim_isaaclab_usds` lastModified **2026-12-03**，3647 下载）——官方体系内 Embodiment 高度匹配的补充数据在持续更新 | HF API api/datasets?author=unitreerobotics，检索 2026-12-05 |
| F22 | 官网 unibot.unitree.com 本轮 HTTP 567（WAF）榜单页不可达；DuckDuckGo 检索见启动期媒体报道（32 任务/32k 样本口径一致），**无榜单更新信号**；排行榜状态承前（榜首 <30%，2026-12-05 同日早前核实） | curl + html.duckduckgo.com，检索 2026-12-05 |

（无新增动态假设：规则手册 §2.3–§6 仍未获取——G5 合规闸门维持未决，P-05/P-23 共用。）

## 1. 赛制洞察 v6（洞察 1–12 承第 5 轮；新增）

13. **官方把「人形」明码写进了协议**：`obs.lower_body[15]`（腿 12+腰 3 假设）+ `action.pivot[7]`（shared 必返）+ UNICALIB 的 G1 腰三自由度链 + WLA-1.0 本身就是「全身协调」底座（F18）——全身通道是官方留的免费变量；而 32k 桌面任务微调大概率把腰压成常量（演示数据以桌面坐姿/站姿为主）。用**脚手架层（非模型层）**在子目标边界重新激活腰部微位形，扩展可达集与腕姿包络——同质化底座下又一个「换模型买不到」的差异化轴，且与 DRT 的方位多样化正交叠加（位形偏移 ∈ 方位集的扩张）。
14. **提交模板 v2 的 metadata 就是「边缘计算」考卷的官方题面**：传输子集、端前缩放、chunk 节拍三个旋钮直接进「$d_t\times$duty cycle」乘积链，且全部声明式合规；串行调用协议（F15）使 duty $=T\Delta t/(\hat d_t+T\Delta t)$ 存在内点最优（命题 16）。头部方案大概率拿例程默认值一交了之（全键、原分辨率、默认 T_a）——这是**零模型风险**的步骤分杠杆：F5 使 d_t 可测量、可跨轮迭代，量化/部署位置纯服务器工程，全部不碰单模型合规（F6a）。
15. **产学研的真实形态是「资产分级借力」**：官方体系内（WLA/WBT/Dex1 collections、WMA-0 gated 世界模型、IsaacLab sim 数据两天前还在更新，F19–F21）→ 学界（DROID 跨 13 校协作类）→ 产业（AgiBot World 类）三级漏斗；32k 官方演示是地板不是天花板。合规唯一闸门是未核的 §5（G5）——**双轨预备**（α_ext=0/α_ext>0 两条分支）使任一分支都可部署；WMA-0 的 gated 申请本身就是零成本产学研动作，先排队再验证。

## 2. 头部方案画像与瓶颈假设 v6

**画像 v6 = v5 + 「声明默认化」**：在 v5（裸 chunk 执行 + 被动恢复 + 32k 演示原样微调）之上新增：metadata 取例程默认（全观测键、原生分辨率、默认 T_a=8），服务器单点部署、不测量不标定 d_t；把官方给的三个声明旋钮当固定常量；`action.pivot` 恒零（例程即如此）。

瓶颈新增：
- **B16 固定位形可达性墙**：腰三自由度闲置，深桌心/远端目标的抓取位姿包络受限；DRT 的方位偏移集也被限制在同一位形族内（方位多样性上限=位形多样性上限）。
- **B17 延迟-吞吐乘积被忽视**：d_t 未测量未优化，duty cycle 里「等延迟」的时间份额无人认领；180s×每任务 10 次的吞吐损耗稳定复利；串行协议下 T_a 过短则每次调用都付一次 d_t，过长则末端动作陈旧——两端都错。
- **B18 数据天花板**：32k 官方演示 + 无增广（B15）+ 无体系内/外部资产共训；官方 WBT/Dex1/sim 资产与 WMA-0 世界模型在头部方案中大概率同样闲置。
（B1–B15 承第 1–5 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-6）

- **人形机器人（词 1）→ P-21 WBH 全身微位形（空间边界层）**：把「桌面任务的位形自由度」当作决策变量——在子目标边界安全态（PHM 维护窗口，P-19 深化复用）施加腰部 $(q_{\rm yaw},q_{\rm roll},q_{\rm pitch})$ 微位形，准静态过渡、过渡期 arm/grip 通道零写入（保持末态）、全链 FK 间隙 oracle（uni_calib g1_29dof URDF）逐点检查。增益面：可达集扩张 $I^+=\bigcup_{p}R(p)\setminus R(p^0)$（命题 15-ii 给严格正增益）；DRT 方位集由位形集扩张（$P\text{-}21\times P\text{-}20$ 交叉）。**前置门**：`action.pivot` 执行语义未经证实（例程恒零）——首轮评测零 pivot 探针确认语义后再启用；安全侧若 pivot 被静默丢弃则收益归零但风险同归零，非对称可控。
- **边缘计算（词 2）→ P-22 EIE 吞吐经济学（时间边界层）**：三段归因（传输/排队/推理）后对旋钮面 $K=$(obs 键子集, image_resize, $T_a^*$, 量化 W8A8/KV-cache/批处理, 部署区域) 做静态联合优化：$T_a^*=\arg\max_T\sum_v\pi_v\Theta_v(T)$，$\Theta_v(T)=\frac{T\Delta t}{\hat d_t+T\Delta t}e^{-\lambda_{\phi(v)}(\hat d_t+T\Delta t)}$（相位混合 $\pi_v$ 来自 golden replay）；命题 16 给内点最优与延迟单调性（$d_t$ 越大 chunk 越长、接触相位 λ 大则 chunk 短）。EIE 是**声明式+服务器工程**，运行时零新增延迟（<0.05ms 查表）；与 PHM 的 $\hat d_t$ EMA 直接咬合（P-19 第 5 消费点），与 BPM 速度缩放正交（协议级 vs 动作级）。
- **产学研合作（词 3）→ P-23 OAI 资产分级供给（数据边界层）**：三级漏斗 T1 官方体系内（WBT/Dex1 collections、IsaacLab sim、WMA-0 gated 申请）→ T2 学界公开（DROID 类跨校桌面数据）→ T3 产业公开（AgiBot World 类），统一过 G5 合规门（许可证审计 + 条款原文核验）+ Embodiment 过滤（双臂/G1/Dex1 类、桌面、成功率标签）+ 质量过滤（CLIP/DINOv2 相似度筛选），仅进 stage-1（不污染 stage-2 任务 LoRA）；配套**代理基准回归套件**（LIBERO 类，官方已发 UnifoLM-VLA-Libero 先例）作评测窗口间的快速回归，相关性门 ρ≥0.6 才启用选型。α_ext=0 零等价。
- **统一命题（SC2M-6）**：SC2M-5 = 主链 + 免疫/前瞻/恢复三层（管理给定空间/时间/数据内的调度）；SC2M-6 打开三个边界——**空间**（WBH：工作空间是决策变量）、**时间**（EIE：延迟是杠杆不是约束）、**数据**（OAI：32k 是地板不是天花板）。三词各占一层：人形机器人=空间、边缘计算=时间、产学研=数据。全部带零等价回退（WBH $p\equiv p^0$ / EIE $T{=}T_0$,全键,全分辨率,fp16 / OAI $\alpha_{\rm ext}{=}0$），命题 18 元性质；WBH 唯一通道写入在 pivot（非 arm/grip，命题 7 结构保持 + E18 扩展 oracle 覆盖）。

## 4. 创新点清单（持续迭代 · 第 6 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-21 WBH 全身微位形 WBH：Whole-Body postural Harness（人形机器人）【本轮立项 · 前置门未决】
- **动机**：洞察 13；B16；F16/F17/F18 三重官方依据（pivot 通道、腰三自由度 URDF、全身协调底座）；DRT 方位集的扩张需求。
- **差异**：头部方案把 G1 当固定基座双臂用（pivot 恒零）；VLA 微调文献几乎不把「位形」当运行时决策变量；本方案在子目标边界安全态做**准静态微位形规划**，配全链 FK 间隙 oracle——把「全身」从观测维度变成可控自由度。
- **可行性**：中。FK/IK/仿真离线为主（uni_calib URDF 现成）；卡点在 pivot 执行语义未证实（E18 探针）与真实 ZMP 余量（硬件 sanity）。
- **资源**：0 GPU；1 人周（IK/仿真/URDF）；硬件 sanity 若有条件 +0.5 人周。
- **步骤**：① URDF 全链 FK + $P_{\rm safe}$ 规格（腰限位 ∩ ZMP 余量 ∩ 自碰 margin）；② 32 任务桌面场景仿真测 $|I^+|$ 与腕姿包络扩张；③ pivot 语义探针（首轮评测零 pivot 确认基线 → 下一评测轮最小激励）；④ 与 DRT 接线（位形偏移进方位集）；⑤ 全链间隙 oracle 实现。
- **风险**：pivot 被评测端静默丢弃（收益 0、沉没 1 人周）；误发全身命令触发安全停机（默认 $p\equiv p^0$ 关闭 + 限幅 + 准静态 + oracle）；规则 §5/§6 若禁止位形调整则永久封存（G5 同门核查）。
- **状态**：本轮立项 · 条件门（语义探针）未过前不启用。

### P-22 EIE 吞吐经济学 EIE：Edge-Inference Economics（边缘计算）【本轮立项 · 本轮押注】
- **动机**：洞察 14；B17；F15 官方声明式旋钮面 + F5 延迟计入展示；串行协议下的 duty cycle 结构性损耗。
- **差异**：头部方案「例程默认一交了之」；本方案把 metadata 当**优化变量**：三段归因（传输/排队/推理）→ 旋钮面联合优化（$T_a^*$ / resize / obs 子集 / 量化 / 部署位置）；命题 16 给解析最优与「优先减 $d_t$ 还是调 $T$」的边际决策规则（$|\partial\ln\Theta/\partial d|=\lambda+1/(\hat d_t+u)$）。
- **可行性**：高。纯服务器工程 + 声明式改动；d_t 由 F5 显示 + 服务器端计时即可归因；量化对照一次即可。
- **资源**：0 GPU（量化对照 ≤0.5 GPU 天）；0.5 人周。
- **步骤**：① d_t 三段归因插桩（recv/send 计时 + F5 显示值比对）；② $\pi_v$ 相位混合统计（golden replay）+ $T_a^*$ 计算 + λ 分相位标定；③ resize/子集感知回归（BEV/OCG 指标 + golden replay 成功率）；④ W8A8 量化对照 + 部署位置 A/B（P-11 运维面）；⑤ 跨评测轮重声明迭代。
- **风险**：resize/子集伤感知（E19 感知回归门）；d_t 被评测端带宽/排队主导时旋钮收益误标（归因先行）；λ 标错致接触期 chunk 过长（相位上限 + AGC/CAS 兜底）。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-23 OAI 资产分级供给 OAI：Open-Asset Integration（产学研合作）【本轮条件立项 · G5 门】
- **动机**：洞察 15；B18；F18–F21 官方体系内资产清点；P-05 的 G5 统一。
- **差异**：头部方案只吃 32k 官方演示；本方案三级漏斗 + Embodiment/质量过滤 + 仅 stage-1 共训 + 代理基准回归套件（UnifoLM-VLA-Libero 为官方先例）；WMA-0 世界模型作为「想象力增广/验证」候选列入 T1（gated 申请零成本先行）。
- **可行性**：中。T1 资产 Embodiment 高度匹配（G1+Dex1）且多为公开；gated 三项需申请；外部 T2/T3 域差与许可需审计；§5 条款未核是总闸门。
- **资源**：数据工程 1–2 人周；若启用 stage-1 增训 4×A100×2 天（与 DRG 训练轨合批）；WMA-0 申请 0 成本。
- **步骤**：① 资产分级清单 + 许可审计表（G5 前置材料）；② WMA-0 / gated 数据集授权申请提交；③ T1 过滤管线 + stage-1 ±α_ext 对照（承 E14 协议）；④ 代理基准相关性检查（≥6 checkpoints，Spearman≥0.6 才启用选型）；⑤ G5 条款原文到手后决定启用/封存。
- **风险**：gated 不可得/许可冲突（审计表 + 双轨）；域差稀释（α_ext 扫描 + E20 门）；代理基准与真榜脱钩（ρ 门 + golden replay 终审）。
- **状态**：条件立项（G5 门）。

### P-01…P-20 承接（关键增量摘录；完整规格见 R5 产物区）
- **P-19（深化）**：消费点 +1——$\hat d_t$ EMA 直接供 EIE 的 $T_a^*$ 标定与归因比对（第 5 消费点）；hazard 管线不变。
- **P-20（深化）**：DRT 方位偏移集扩为 $\{$方位偏移$\}\cup\{$位形偏移$\}$，位形偏移条件于 E18 通过；其余不变。
- **P-05（归并）**：评测数据飞轮触发条件统一指向 G5（与 P-23 同门同记录，ID 保留）。
- **P-11（深化）**：竞赛运营学新增「部署/边缘位置」运维面，归 P-22 第 5 旋钮。
- **P-17/P-08/P-12/P-13/P-14/P-15/P-16/P-01–P-04/P-07/P-09**：维持 R5 状态（P-03 的训练数据供给在 P-23 启用后换增广+共训版，E20 门控）。
- 其余 P-06/P-10 维持并入状态。

**修剪记录（第 6 轮）**：无删除；P-05 触发条件归并到 G5（ID 保留，同 R4 P-13/P-14 与 R5 P-04 归并先例）。本轮为「边界打开」增量轮：空间、时间、数据三个正交边界；EIE/OAI 零通道写入，WBH 仅 pivot 通道 + 全链 oracle。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 17–19、命题 15–18；定义 1–16 与命题 1–14 承第 1–5 轮）

### 定义 17（位形扩展可达集与静态稳定域）
位形变量 $p=(q_{\rm waist}^{\rm yaw},q_{\rm waist}^{\rm roll},q_{\rm waist}^{\rm pitch})$，安全域 $P_{\rm safe}=\{p\in B(p^0,\delta):{\rm CoM}_{xy}(p)\in(1-\eta)S,\ {\rm URDF 限位},\ {\rm 自碰 margin}\}$（双足支撑多边形 $S$ 固定；$\|{\Delta{\rm CoM}}_{xy}\|\le(m_{\rm ub}/m_{\rm tot})\max|\Delta x_{\rm rel}|$ 由 URDF 质量可算）。位形 $p$ 下可达抓取位姿集 $R(p)=\{g:{\rm IK 可行}\wedge{\rm 全链 FK 间隙}\ge{\rm margin}\}$（g1_29dof 链：pelvis→waist→arm）。扩展目标集 $I^+=\bigcup_{p\in P_{\rm safe}}R(p)\setminus R(p^0)$。

### 定义 18（吞吐经济学与声明式节拍）
串行协议下子目标 $v$ 的每秒有效动作吞吐 $\Theta_v(T)=\frac{T\Delta t}{\hat d_t+T\Delta t}\,q_v(s(T))$，陈旧度 $s(T)=\hat d_t+T\Delta t$（chunk 末端观测年龄），相位质量衰减 $q_v(s)=\exp(-\lambda_{\phi(v)}s)$（自由空间 $\lambda\approx0$，接触/预抓取 $\lambda$ 大）。声明式静态最优 $T_a^*=\arg\max_{T\in[T_{\min},T_{\max}]}\sum_v\pi_v\Theta_v(T)$（$\pi_v$=golden replay 相位占比）。旋钮面 $K=(\text{obs 键子集},\text{image\_resize},T_a^*,\text{量化/KV/批处理},\text{部署区域})$；$d_t=t_{\rm net}+t_{\rm queue}+t_{\rm inf}$ 三段归因（E19 插桩）。关闭点：$T_a{=}T_0\wedge$全键$\wedge$全分辨率$\wedge$fp16。

### 定义 19（资产分级供给与代理门）
三级漏斗：T1 官方体系内（WBT/Dex1/IsaacLab sim/WMA-0 gated）→ T2 学界公开 → T3 产业公开；每级过 Embodiment 过滤（双臂、G1/Dex1 类末端、桌面、成功率标签）与质量过滤（CLIP/DINOv2 任务域相似度）；外部资产仅经 G5（许可审计 + §5 条款原文）进 stage-1，配比 $\alpha_{\rm ext}$。代理选型门：仅当 proxy-golden Spearman $\rho\ge0.6$（≥6 checkpoints）才以 proxy 选型，否则 golden replay 终审。

### 命题 15（全身微位形的安全与逐点增益）
(i) 安全：过渡仅发生于子目标边界安全态，过渡期 arm/grip 通道零写入（保持末态）、腰部准静态（$\dot q_{\rm waist}\le v_w$ 有界）；全链 FK 间隙 oracle 对过渡轨迹稠密采样逐点检查，采样离散化误差 $\le v_w\Delta t_{\rm sample}\cdot\max\|J_{\rm EE}\|$ 由 margin 覆盖 ⟹ 与 R4 CAS 同级的间隙保证类；pivot 写者不触碰 arm/grip 通道，命题 7 结构保持（pivot 侧由本 oracle 扩展覆盖，E18 验证）。
(ii) 增益：$\forall i\in I^+$：$p^0$ 下成功率 $=0$（不可达），最优位形 $p^*$ 下 $\ge p_{\min}>0$（IK 可行+间隙+抓取基元先验）——严格正；$\forall i\in R(p^0)$：位形不变 ⟹ 逐点相等。
(iii) 关闭点：$p\equiv p^0$ ⟹ 与 SC2M-5 逐点相等。∎

### 命题 16（最优 chunk 长度与延迟弹性）
令 $u=T\Delta t$，$\ln\Theta=\ln u-\lambda(\hat d_t+u)-\ln(\hat d_t+u)+{\rm const}$；一阶条件 $\frac1u-\lambda-\frac1{\hat d_t+u}=0\Rightarrow u(\hat d_t+u)=\hat d_t/\lambda\Rightarrow u^*=\frac{\sqrt{\lambda\hat d_t(\lambda\hat d_t+4)}-\lambda\hat d_t}{2\lambda}$。性质：$\partial u^*/\partial\hat d_t>0$（延迟越高 chunk 越长）；$\lambda\to0\Rightarrow u^*\to\infty$（自由空间取长 chunk）；$\lambda\hat d_t\gg1\Rightarrow u^*\to1/\lambda$（接触相位节拍由反应性主导）；$\lambda\equiv0\wedge T$ 固定 ⟹ 回 SC2M-5。边际决策：$|\partial\ln\Theta/\partial\hat d_t|=\lambda+1/(\hat d_t+u)$ ——高 λ（接触相位）与高 $d_t$ 时「减 $d_t$」边际收益大，优先量化/传输优化；低 λ 时优先调 $T$。∎

### 命题 17（供给分层与代理门的决策规则）
(i) $\alpha_{\rm ext}=0$ ⟹ 训练配置与 SC2M-5 逐点相等（构造性）。(ii) 代理选型仅在 $\rho\ge0.6$ 门通过后启用：以 proxy 排序选型的选择错误率受测量相关门约束，未过门时一律 golden replay 终审——规则可证伪、可执行。(iii) 所有外部资产过 G5 审计表（许可证/条款/来源）方可入 stage-1；审计表是合规可追溯件。∎

### 命题 18（零等价元命题）
在关闭点组合 $u^0=\{p\equiv p^0;\ T_a{=}T_0,\text{全键},\text{全分辨率},\text{fp16};\ \alpha_{\rm ext}{=}0\}$ 下，SC2M-6 运行时决策函数与 SC2M-5 逐点相等；golden replay 在 $u^0$ 配置下输出 hash 与 R5 版本逐位相等（抽查门）。∎

### 命题 1–14（承第 1–5 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）、模糊测试统计界（P-18 验证轨）、hazard 折减稳定性（P-19）、多样化重试优势（P-20）、预测止损盈亏平衡（P-19）、零等价元命题（R5 版，由命题 18 接力）。全部维持；**命题 7 连续第二轮零重证**（本轮无新 arm/grip 写者——WBH 写 pivot、EIE 零写入、OAI 离线）。

## 6. 本轮最大风险

**一句话**：WBH 与 EIE 都押在「官方通道按 README 语义真实执行」上——`action.pivot` 的执行语义与执行学（限幅/平滑/是否被评测端忽略）无任何公开证据（例程恒零），若评测端对 pivot 静默丢弃则全身层收益归零（安全风险亦随之归零，非对称可控，但 1 人周沉没）；EIE 的 $d_t$ 弹性若被评测端带宽/排队主导，则旋钮收益会被误归因到模型侧——因此 E19 必须先做「$d_t$ 三段归因」再动旋钮，P-21 必须以「零 pivot 首轮探针 + 语义确认」为前置门；两者都保持零等价回退，G5 未决前 P-23 只做申请与审计不动训练。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-05）：
   - github.com/unitreerobotics/unibot_submission README §1–§5（@edd0a1c9，commit 未变——metadata 旋钮面/pivot 通道/串行协议/msgpack+Pillow 依赖）
   - github.com/unitreerobotics/uni_calib README v0.2.1（G1 29DoF 腰三自由度链、g1_29dof URDF）
   - github.com/unitreerobotics/unifolm-wla README @0a1aa87b（6B/2500h/64 任务桌面+全身/WBT-Dataset/ER-1/ER-Flow）
   - HF API：UnifoLM-WMA-0-Base/Dual 模型卡元数据（gated、Apache-2.0 tag、2025-09-17 创建）；org 数据集清单（unitree_sim_isaaclab_usds 2026-12-03）；三个数据集 401（gated）
   - 官网 567（WAF）+ DuckDuckGo 媒体检索（无榜单更新信号）
2. **承前**：F1–F14 及全部前轮来源（unibot.unitree.com / 规则手册 §1–§2.2 / HF collections / unibot_submission API 复核），检索日期 2026-12-05 同日早前。
3. **理论锚点**（公开文献，仅作方法定位）：duty cycle / receding-horizon 控制的标准结果；ZMP 静态稳定域（Vukobratović）；Spearman 秩相关；Apache-2.0 许可义务（各仓 LICENSE）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R6 产物：SC2M-6 = SC2M-5 ⊕ WBH ⊕ EIE ⊕ OAI（空间边界 + 时间边界 + 数据边界）

> **灵感循环**：人形机器人 / 边缘计算 / 产学研合作（session r1 · 第 6 轮）
> **算法名称**：SC2M-6（SC2M-5 的边界打开增量：两条公理化管线、GRC 分层、SGP'/BPM' 规格不变，叠加三个边界层——**空间边界 WBH**（子目标边界腰部微位形，pivot 通道 + 全链 FK oracle）、**时间边界 EIE**（metadata 声明式旋钮联合优化 + d_t 三段归因 + 量化/部署工程）、**数据边界 OAI**（三级资产漏斗 + G5 门 + 代理基准回归））
> **核心思想**：SC2M-5 的「意图-预算管线 → VLA → 动作中间件管线」主链与免疫/前瞻/恢复三层不动，在其外把三个被头部方案当常量的量变成决策变量——**工作空间**（腰三自由度微位形扩展可达集与腕姿包络）、**延迟-吞吐**（串行协议下 duty cycle 的解析最优 $T_a^*$ 与传输/推理旋钮）、**数据供给**（官方体系内→学界→产业三级漏斗，32k 是地板不是天花板）。全部新组件带零等价回退（命题 18）；WBH 唯一通道写入在 pivot（非 arm/grip，命题 7 连续第二轮零重证）。
> **对接赛事**：Unitree UniBot-V1。F1–F14 承同日第 4–5 轮核实；F15–F22 本轮新增（2026-12-05 第二遍复核）：F15 metadata 声明式旋钮面 + 串行 get_action 协议、F16 pivot[7] 必返 + lower_body[15]、F17 G1 腰三自由度 URDF 链、F18 WLA-1.0 全身协调底座 + WBT 数据集、F19 WMA-0 gated 世界模型、F20 三个数据集 gated、F21 org 公开 Dex1/sim 数据集（usds 2026-12-03 更新）、F22 官网 WAF 榜单不可达（无新信号）。

---

## 0. 赛事事实 → 设计决策映射（第 6 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F15 metadata 旋钮面（obs 键子集 / image_resize / action_chunk_size 固定）+ 串行协议 | EIE 的全部杠杆均为**官方声明式合规面**；命题 16 的 duty cycle 模型以串行语义成立 |
| F16 `action.pivot[7]`（Lower-body/pivot target，shared 必返）+ `lower_body[15]` | WBH 的执行通道存在性；例程恒零 ⟹ 头部默认关闭 ⟹ 差异化空间；语义探针为前置门 |
| F17 G1(29DoF) pelvis→waist(yaw/roll/pitch)→arm 链 + g1_29dof URDF | WBH 的位形变量定义（定义 17）与全链 FK oracle 的实现依据 |
| F18 WLA-1.0 全身协调底座 + unifolm-wbt-dataset | WBH 非「反底座先验」——底座本身见过全身操作，脚手架层只是重新激活；WBT 列 OAI-T1 |
| F19 WMA-0 gated 世界模型系列 | OAI-T1 候选（想象力增广/验证）；授权申请零成本先行 |
| F20/F21 gated 数据集 + org 公开 Dex1/sim 数据集 | OAI 分级漏斗的可得性地图：T1 公开件先行、gated 件申请、外部件过 G5 |
| F22 官网 WAF、无榜单新信号 | P-11 运营维持；排行榜画像（<30%）承前不更新 |
| F5 延迟计入展示 / F6c 180s / F13 双通道计分 | EIE 的吞吐-步骤分换算可计价（命题 16 边际规则）；d_t 可测量可跨轮迭代 |

## 1. 系统总览（SC2M-6）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s）
   │  obs（按 metadata 声明传输）：4×RGB(原生 480×640，可 resize) + 双臂 7-DOF
   │     + EE pose + 夹爪(1ch) + lower_body[15] + language；串行 get_action(chunk 末才再次调用)
   ▼
┌────────────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 三边界层 · 单模型合规）──────────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                                      │
│  [A] 自标定与典范化（reset 1–2s；PHM 漂移触发的维护窗口重标定）〔R5〕                                         │
│  [B] 感知闭环 10Hz → M_t(+attributes/obb/宽度/方位)              [I] SIG → (G_s, β_t, κ_t, frontier)        │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                                        │
│  │ [M] PHM 监视：hazard + 溢出头 + 漂移分 → m10        〔R5；R6：d̂_t 第 5 消费点→EIE〕                          │
│  │ [P-f] SGP'(hazard 折减) → BPM'(预测止损 θ*)          〔R5，不变〕                                          │
│  └────────────────────────┬──────────────────────────────────────┘                                        │
│                           ▼                                                                                  │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径                     〔R4，不变〕                                 │
│      → chunk(T_a*, 相对 EE 位姿)   ★T_a* 由 EIE 静态标定（声明式）〔R6〕                                     │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                                        │
│  │ [P-a] CCM(m8) → LCM → AGC(m7) → CAS(m6, 安全末位)   〔R4，零变更〕                                        │
│  └────────────────────────┬──────────────────────────────────────┘                                        │
│                           ▼                                                                                  │
│  [H''] VCR：m1–m10 → 滞回仲裁 → ρ1–ρ9 + DRT 差异化重试〔R5；R6：方位集∪位形偏移〕                            │
│  [W] WBH 位形规划器：子目标边界安全态 → 腰部微位形 chunk（pivot 写入，arm/grip 冻结，全链 FK oracle）〔R6 新增〕│
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（WBH 激活时非零，默认恒 p0）

离线（不占运行时）：
┌──────────── EIE 工程面（P-22，本轮押注） ────────────┐   ┌──────────── OAI 供给面（P-23，G5 门） ────────────┐
│ d_t 三段归因（net/queue/inf）→ 旋钮面联合优化：       │   │ T1 官方体系内（WBT/Dex1/sim/WMA-0 gated 申请）     │
│ T_a*（命题 16）/ resize / obs 子集 / W8A8 / 部署位置  │   │ T2 学界公开 → T3 产业公开；Embodiment+质量过滤     │
│ 感知回归门（E19）+ 量化对照 + 跨评测轮重声明迭代       │   │ → stage-1 共训 α_ext（E20 门）；代理基准 ρ≥0.6 门  │
└──────────────────────────────────────────────────────┘   └──────────────────────────────────────────────────┘
┌──────────── WBH 离线面（P-21） ────────────┐
│ g1_29dof URDF 全链 FK/IK；P_safe 规格；32 任务仿真 |I⁺|；语义探针协议；oracle 实现 │
└────────────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-w（新增）：WBH 全身位形规划器
| 项 | 规格 |
|---|---|
| 位形变量 | $p=(q_{\rm waist}^{\rm yaw},q_{\rm waist}^{\rm roll},q_{\rm waist}^{\rm pitch})$，安全域 $P_{\rm safe}=B(p^0,\delta)\cap$URDF 限位 $\cap\{{\rm CoM}_{xy}\in(1-\eta)S\}\cap$自碰 margin（定义 17） |
| 触发 | 子目标边界安全态（复用 PHM 维护窗口调度，P-19 深化）；同一位形保持至下一维护窗口（无运行中位形切换） |
| 过渡 | 准静态（$\dot q_{\rm waist}\le v_w$）；过渡期 **arm/grip 通道零写入**（保持末态 chunk），EE 被动位移由全链 FK 间隙 oracle 逐点检查（稠密采样 + margin ≥ $v_w\Delta t_{\rm sample}\max\|J_{\rm EE}\|$） |
| 目标选择 | 对当前子目标 $v$：若 $v$ 的目标实例 $i\in I^+\setminus R(p^0)$ → 选达 $i$ 的最小位形偏移；否则 $p=p^0$（不动） |
| 接线 | DRT 方位集扩为 $\{$方位偏移$\}\cup\{$位形偏移$\}$（条件于 E18）；m11 位形事件（append-only，进归因日志） |
| 关闭点 | $p\equiv p^0$ ⟹ SC2M-5 逐点相等；**默认关闭**（语义探针未过前恒 p0，pivot 通道回显 obs.lower_body 腰部分量作保持值） |
| 成本 | O(|I⁺候选|) IK 查表 <0.1ms；规划离线预计算 |

### 模块 P-e（新增）：EIE 吞吐经济学治理器
| 项 | 规格 |
|---|---|
| 归因 | $d_t=t_{\rm net}+t_{\rm queue}+t_{\rm inf}$：服务器端 recv/send 计时（net+inf）+ F5 显示值比对（queue=总减服务器侧）；按会话 EMA 聚合 |
| 声明式旋钮 | ① obs 键子集：裁剪未消费键（感知回归门内）；② image_resize：$\{480,320,240\}$ 档，BEV/OCG 回归门内；③ $T_a^*=\arg\max_T\sum_v\pi_v\Theta_v(T)$（命题 16，$\lambda_{\phi}$ 分相位标定，接触相位设硬上限 $T_{\rm contact}^{\max}$）；④ 服务器：W8A8 量化 / KV-cache / 跨端口批处理；⑤ 部署区域（P-11 运维面） |
| 联合优化 | 按 $|\partial\ln\Theta/\partial d_t|=\lambda+1/(\hat d_t+u)$ 的边际规则排序旋钮收益：传输主导→先 resize/子集；推理主导→先量化；协议主导→先 $T_a^*$ |
| 迭代 | metadata 每提交固定（保守假设，handshake 语义 E19 复核）→ 跨评测轮重声明迭代；单轮内静态 |
| 关闭点 | $T_a{=}T_0(16)$、全键、全分辨率、fp16 ⟹ SC2M-5 逐点相等 |
| 成本 | 运行时零新增（<0.05ms 查表）；工程在握手与服务器侧 |

### 模块 P-s（新增）：OAI 资产分级供给（离线）
| 项 | 规格 |
|---|---|
| 漏斗 | T1 官方体系内：unifolm-wbt-dataset / unifolm-g1-dex1-dataset collections、~30+ org 公开 Dex1/sim 数据集、unitree_sim_isaaclab_usds、WMA-0（gated 申请）；T2 学界公开（DROID 类）；T3 产业公开（AgiBot World 类） |
| 过滤 | Embodiment：双臂、G1/Dex1 类末端、桌面、成功率标签；质量：CLIP/DINOv2 与 32 任务域相似度阈值 |
| 合规 | 统一 G5 门：许可审计表（许可证/条款/来源/哈希）+ §5 条款原文核验；外部资产仅进 stage-1（不污染 stage-2 任务 LoRA）；审计表随提交存档 |
| 代理基准 | LIBERO 类回归套件（官方 UnifoLM-VLA-Libero 为先例）：≥6 checkpoints 上 proxy-golden Spearman≥0.6 才启用选型（定义 19） |
| 关闭点 | $\alpha_{\rm ext}=0$ ⟹ 训练配置与 SC2M-5 逐点相等 |
| 成本 | 0 GPU（工程 1–2 人周）；启用后 4×A100×2 天（与 DRG 训练轨合批） |

### 承接模块
A/B/C/F/I'/L/P-a：R5 规格零变更；SGP'/BPM'/PHM/VCR 承 R5（PHM 消费点 +1：$\hat d_t$→EIE；VCR 新增 m11 位形事件）；E-pivot 实验件由 P-21 正式收编升级。

## 3. 伪代码（WBH / EIE / OAI / 主策略）

```python
# ===== 空间边界：WBH 位形规划器（模块 P-w）=====
class WbhPlanner:
    def __init__(self, urdf_fk, p_safe, reach_index):
        self.fk, self.psafe, self.idx = urdf_fk, p_safe, reach_index  # 离线预计算

    def on_safe_boundary(self, ctx, target_instance):
        if not self.enabled:                       # 语义探针未过 ⟹ enabled=False
            return ctx.p0                          # 关闭点：恒 p0（pivot 回显保持值）
        if target_instance not in ctx.reach_index.plus_set:   # i ∈ I⁺ 才动
            return ctx.p0
        p = ctx.reach_index.min_posture(target_instance)      # 最小位形偏移
        traj = self.quasi_static(ctx.p0, p, v_max=self.vw)
        assert self.fk.clearance(traj) >= MARGIN_ALLCHAIN    # 全链 FK 间隙 oracle
        ctx.events.append(("m11", p))              # 位形事件（append-only，A3）
        return p                                    # pivot 写入；arm/grip 冻结至过渡完成

# ===== 时间边界：EIE 治理器（模块 P-e；握手/离线为主）=====
class EieGovernor:
    def attribute_dt(self, session):               # ①三段归因
        net, inf = self.server_timers(session)     # recv/send 计时
        total = session.f5_displayed_latency       # F5 显示值
        return {"net": net, "inf": inf, "queue": total - net - inf}

    def declare_metadata(self, dt_stats, phase_mix, perception_gate):
        K = {"obs_keys": FULL_KEYS, "resize": NATIVE, "T_a": T0}   # 关闭点
        if not perception_gate.passed():
            return K                                # 感知回归不过 ⟹ 不动
        lam = calib_lambda(phase_mix)               # 分相位标定
        if dt_stats.inf_dominant: K["quant"] = "W8A8"          # 推理主导
        if dt_stats.net_dominant: K["resize"], K["obs_keys"] = 320, pruned_keys  # 传输主导
        u_star = (sqrt(lam*dt*(lam*dt+4)) - lam*dt) / (2*lam)   # 命题 16 内点最优
        K["T_a"] = clip(int(u_star/DT_CTRL + 0.5), T_MIN, min(T_MAX, T_CONTACT_MAX))
        return K                                    # 跨评测轮重声明迭代

# ===== 数据边界：OAI 漏斗（模块 P-s；离线）=====
def oai_pipeline(tiers, g5_gate, task_domain_emb):
    assets = []
    for tier in tiers:                              # T1 官方体系内 → T2 学界 → T3 产业
        for a in tier.list():
            if not (a.bimanual and a.gripper_like_dex1 and a.tabletop and a.has_success_label):
                continue                            # Embodiment 过滤
            if sim(a) < TAU_DOMAIN: continue        # CLIP/DINOv2 域相似度
            if not g5_gate.audit(a):                # 许可/条款审计表（G5）
                assets.append(("quarantine", a)); continue
            assets.append(("stage1", a))            # 仅 stage-1 共训
    return assets                                   # α_ext=0 ⟹ 空集 = SC2M-5

# ===== 主策略（SC2M-6）=====
class SC2M6Policy(SC2M5Policy):
    def get_action(self, obs):
        ctx = self.ctx()
        M = self.maps[ctx.pid].latest()
        g = self.sig.update(obs.language, M)
        ctx = self.phm.tick(ctx, self.verifier.drain_events())
        ctx = plan_front(ctx, g, self.scores[ctx.pid])          # SGP'/BPM'（R5 不变）
        stage, mode, conf = self.verifier(M, obs, ctx)
        if ctx.at_safe_boundary() and self.wbh.pending(ctx):
            ctx.posture = self.wbh.on_safe_boundary(ctx, self.drt.current_instance(ctx))
            chunk = self._posture_chunk(ctx.posture)            # ★pivot 写入；arm/grip 冻结
        elif mode != "ok" and self._hyst_ok(stage, mode) \
           and ctx.retries[stage] < 2 and ctx.t_rem > 40:
            ctx.retries[stage] += 1
            chunk = self._recovery_chunk(mode, M, obs, ctx,
                        target=self.drt.select_target(ctx, stage,
                                      posture_set=self.wbh.offsets(ctx)))  # ★方位∪位形
        else:
            chunk = self.vla.act(obs, M, ctx.frontier_token, speed=ctx.speed)
        chunk, events = self.pipeline.run(chunk, ctx)           # 后置管线（R4 零变更）
        self.verifier.register(events)
        return self._pack(chunk)                     # metadata 旋钮面由 EIE 握手声明
```

## 4. 形式化要点（定义 17–19、命题 15–18 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7（安全末位）连续第二轮零重证**：WBH 只写 pivot 通道（过渡期 arm/grip 冻结，EE 被动位移由全链 FK oracle 覆盖）；EIE/OAI 零通道写入。
- **命题 15（WBH）**：安全=准静态+冻结+oracle 三件套；增益=不可达集上 0→p_min 的严格正；关闭点=p⁰。采样离散化误差由 margin 显式覆盖。
- **命题 16（EIE）**：$u^*=(\sqrt{\lambda d(\lambda d+4)}-\lambda d)/(2\lambda)$，$\partial u^*/\partial d>0$、$\lambda\to0\Rightarrow u^*\to\infty$、$\lambda d\gg1\Rightarrow u^*\to1/\lambda$；边际规则 $|\partial\ln\Theta/\partial d|=\lambda+1/(d+u)$ 给旋钮优先序。
- **命题 17（OAI）**：α_ext=0 零等价；代理选型 ρ≥0.6 门（可证伪决策规则）；G5 审计表为合规可追溯件。
- **命题 18（元命题）**：$u^0$ 下 SC2M-6 ≡ SC2M-5 逐点相等，golden replay hash 抽查（承 R5 抽查门）。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| WBH 规划 | O(\|I⁺候选\|) IK 查表 <0.1ms（规划离线预计算） |
| EIE 运行时 | 0（握手声明 + <0.05ms 查表） |
| PHM/DRT/SGP'/BPM'/后置管线 | 承 R5：<1.5ms/chunk 不变 |
| EIE 归因/标定、OAI 漏斗、WBH FK/IK | 离线，不占运行时 |

## 5. 实验设计（E1–E17 承前；新增 E18–E20）

### E19 EIE 归因与旋钮回归（本轮第一优先级，先于 E18 因零风险）
(a) d_t 三段归因插桩（run_client 本地 stub + 首次真实评测 F5 显示值）→ 判定主导段；(b) $\pi_v$ 相位混合统计 + λ 分相位标定（golden replay）；(c) $T_a^*$ 计算与敏感性（$T_{\rm contact}^{\max}$ 硬上限）；(d) resize $\{480,320,240\}$ × obs 子集的感知回归（BEV/OCG 指标 + golden replay 成功率）；(e) W8A8 量化对照 + 部署区域 A/B。判定门：clean 回退 ≤1pp 且吞吐净增 >0（步骤分代理）；不过 → 逐旋钮回退到关闭点。

### E18 WBH 三段验证（前置门：语义探针）
(a) **合规位**：G5 记录中核查规则 §5/§6 是否涉及位形限制（原文到手前维持默认关闭）；(b) 仿真：g1_29dof URDF + 32 任务桌面场景，测 $|I^+|$、腕姿包络扩张、$p_{\min}$ 下界；(c) **语义探针**：首轮评测零 pivot（纯基线）确认执行面 → 下一评测轮最小激励（单轴 ±5% 限幅）确认 pivot 执行学；(d) 硬件 sanity（若有条件）：ZMP 余量实测 η 校准。判定门：非扩展任务零回退（p⁰ 时 hash 等价）、$|I^+|$ 非空任务 +≥2pp、全链 oracle 零违例；不过 → 永久封存 pivot 轴（收益 0 风险 0）。

### E20 OAI 供给对照（G5 门后）
(a) 资产分级清单 + 许可审计表；(b) WMA-0 / gated 数据集授权申请提交并记录时效；(c) stage-1 ±α_ext 对照（承 E14 协议：5 任务 × clean+扰动）；(d) 代理基准相关性（≥6 checkpoints，Spearman≥0.6 才启用选型）。判定门：clean ≤1pp 且扰动 +≥3pp；代理门不过则 golden replay 终审；G5 不放行 → T1 公开件内自持（org 公开数据集无需外部许可动作）。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体）、E11/E15（AMP 矩阵 + 模糊测试）、E12（LCL 等价门）、E13（SGP 截断）、E14（DRG 训练轨对照）、E16（PHM 校准）、E17（DRT 多实例）、E5（m 事件统计，新增 m11）、E-pivot 由 E18 收编。

## 6. 资源预算（第 6 轮增量）

| 项 | 量 |
|---|---|
| EIE（归因插桩 + 旋钮标定 + 感知回归 + 量化对照） | 0 GPU（量化对照 ≤0.5 GPU 天）；0.5 人周 |
| WBH（URDF FK/IK + 仿真 + oracle + 探针协议） | 0 GPU；1 人周（硬件 sanity 若有条件 +0.5 人周） |
| OAI（清单/审计/过滤管线/代理基准；不含启用后训练） | 0 GPU；1–2 人周；启用后 4×A100×2 天（与 DRG 合批） |
| 运行时延迟 | 脚手架增量 <0.1ms；EIE 目标为降 d_t 本身 |

## 7. 创新点状态表（跨轮维护 · 第 6 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | (ε_R,ε_t) 实测 + 维护窗口联调 |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结（resize 回归门依赖） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → DRG/OAI 数据 → stage-2 GRC |
| P-04 | 3D 一致增广 | 已并入 P-18 训练轨 | E14 |
| P-05 | 评测数据飞轮 | **归并 G5 触发** | §5 条款原文（与 P-23 同门） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot→E18） | 立项 | E18 收编 |
| P-08 | VCR（m1–m11, ρ1–ρ9） | 深化 | E5 + m11 统计 |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6（resize 回归联测） |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学（+部署面） | 深化 | E7 dry-run + 部署区域 A/B |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 + E9 |
| P-13 | AGC | 深化 | v0 挖掘 + E10 |
| P-14 | CAS | 深化 | E8 |
| P-15 | AMP 动作中间件管线 | 深化 | E15 模糊测试 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化 | E13 + E16 联测 |
| P-18 | DRG 域随机化程序 | 深化（R5 押注） | oracle 三件套 + E15/E14 |
| P-19 | PHM 在线风险预测 | 深化（+EIE 消费点） | 特征管线 + E16 |
| P-20 | DRT 差异化重试定位 | 深化（方位∪位形） | 实例记忆 + E17（+位形集） |
| P-21 | WBH 全身微位形 | **本轮立项 · 前置门未决** | URDF/仿真 + 语义探针（E18） |
| P-22 | EIE 吞吐经济学 | **本轮立项 · 押注** | d_t 归因 + E19 |
| P-23 | OAI 资产分级供给 | **本轮条件立项（G5）** | 审计表 + gated 申请 + E20 |

## 8. 风险表（新增 R-V124–R-V126；R-V101–123 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V124 | pivot 执行语义未知：被静默丢弃（收益 0）或误执行触发安全停机 | 默认 $p\equiv p^0$ 关闭 + 零 pivot 首轮探针 + 最小激励升级协议 + 准静态/限幅/全链 oracle | 永久封存 pivot 轴（收益 0 风险 0，沉没 1 人周） |
| R-V125 | EIE 归因错误（d_t 被评测端带宽/排队主导，旋钮收益误标）或 resize/子集伤感知 | 三段归因先行 + 感知回归门（clean ≤1pp）+ $T_{\rm contact}^{\max}$ 硬上限 + 逐旋钮独立门 | 关闭点（$T_0$/全键/全分辨率/fp16）= SC2M-5 逐点相等，hash 抽查 |
| R-V126 | OAI：gated 不可得 / 许可冲突 / 域差稀释 / 代理基准与真榜脱钩 | G5 审计表 + 分级漏斗（T1 公开件自持）+ α_ext 扫描 + 代理 ρ≥0.6 门 + golden replay 终审 | α_ext=0（训练配置零等价）；代理基准只作回归不作选型 |
| （承）R-V121–123 | DRG 广度-深度 / PHM 失准 / DRT 误关联 | 同 R5（E14/E16/E17 门） | 同 R5 零等价关闭点 |
| （承）R-V112 | §5 条款未核实 | G5 统一门（P-05/P-23） | 双轨预备，任一分支可部署 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-22 EIE 吞吐经济学**——它是 F15 官方明码给出的声明式合规杠杆（obs 子集/image_resize/T_a）与纯服务器工程的组合，0 GPU、0.5 人周、零模型风险、零通道写入、零等价回退，直接作用于「d_t × duty cycle」乘积链换步骤分（命题 16 解析最优 + 边际决策规则），且 F5 使 d_t 可测量、可跨评测轮复利迭代——在同质化底座（F8/F9）下这是头部方案大概率没领走的分；次级押注 P-21 的语义探针（零 pivot 首轮确认执行学），它是全身差异化轴的唯一前置成本（约 0 评测代价）。

## 10. 来源（检索日期 2026-12-05；F1–F14 承同日第 4–5 轮）

1. https://github.com/unitreerobotics/unibot_submission README §1–§5（@edd0a1c9，2026-08-21，本轮全文读取：metadata 旋钮面/pivot 通道/串行协议/Pillow 依赖）
2. https://github.com/unitreerobotics/uni_calib README v0.2.1（G1 29DoF 腰三自由度链、g1_29dof URDF）
3. https://github.com/unitreerobotics/unifolm-wla README @0a1aa87b（6B/2500h/64 任务桌面+全身/WBT-Dataset/ER 系列/starVLA+Qwen-Image）
4. HF API（huggingface.co）：UnifoLM-WMA-0-Base/Dual 元数据（gated、Apache-2.0、2025-09-17/2026-09-13）；api/datasets?author=unitreerobotics（30+ 公开件，usds 2026-12-03）；三数据集 401 gated
5. https://unibot.unitree.com（HTTP 567 WAF）+ html.duckduckgo.com 媒体检索（无榜单更新信号）
6. 承前来源：规则手册 §1–§2.2（feishu）、HF collections、UnifoLM-WLA-1.0-Base、UNICALIB（承 R1–R5）
7. 理论锚点（公开文献）：ZMP 静态稳定域（Vukobratović）、duty cycle / receding-horizon 标准结果、Spearman 秩相关、Apache-2.0 许可义务
<!-- ARTIFACT:END -->