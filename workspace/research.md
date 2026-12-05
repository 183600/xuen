<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 数字孪生 / UniBot-V1 / 状态估计）· session r1 · 第 7 轮

**本轮随机灵感词**：数字孪生、UniBot-V1、状态估计（任务模板标「第 1 轮」，按状态文件实际进度记为第 7 轮）
**上一轮基础**：SC2M-6 全量继承——两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP/BPM、免疫层 DRG（P-18）/ 前瞻层 PHM（P-19）/ 恢复层 DRT（P-20）、三边界层 WBH（P-21，语义探针前置门未决）/ EIE（P-22，R6 押注）/ OAI（P-23，G5 门）、零等价回退（命题 18 元性质）、地基 P-01–P-14 规格不变。**灵感词复用规则**：UniBot-V1 为赛题本体（非新轴）——承 R6「产学研兼作战略消费」先例，处理为「把赛题协议与评测环本身当估计对象」，兼作 E18/E19 探针的统一执行面；数字孪生与状态估计天然耦合（孪生需要估计来同步，估计需要孪生来物理约束），各立一项互为消费点。本轮落地：状态估计→**P-24 SBE 场景信念估计**（信息边界·估计层，**本轮押注**）；数字孪生→**P-25 SDT 孪生前瞻与信任校准**（信息边界·孪生层，信任门未决）；UniBot-V1→**P-26 PSE 协议状态估计与探针预算**（信息边界·协议层，条件立项于 E18 探针预算）。**统一命题：SC2M-5 管「给定信息之内怎么调度」，SC2M-6 打开空间/时间/数据三个外部边界，SC2M-7 打开信息边界——「对世界、对评测环的知道程度」本身成为决策变量（信念精度 / 孪生信任 / 协议确定性）。** 本轮新增运行时组件依旧零 arm/grip 通道写入（SBE/SDT 写 ctx 与事件，SDT 否决经既有 CAS 接口，PSE 纯只读）——**命题 7 连续第三轮零重证**。UB-G2 维持封存。

## 0. 赛事核实 v7（2026-12-05 第三遍复核；F1–F22 承同日第 4–6 轮，不重复列表）

| # | 本轮新增/复核事实 | 来源 |
|---|---|---|
| F23 | 提交模板 v2 README **§6「Interaction quality and result credibility」本轮全文读取（R6 未列）**：评测全程逐步记录 get_action 响应的「延迟**及其波动性**」与「返回动作的统计规律」，组织方可综合这些交互数据评估结果可信度并**与成绩并列展示**；官方明确建议：保持每步推理延迟平稳、动作格式规范无异常离群、避免任何导致不规则交互模式的行为 ⟹ ①$d_t$ 的二阶矩（抖动）是官方明码关心的量；②一切探针/实验性激励必须被约束在「正常交互模式」包络内，否则可信度扣分 | github.com/unitreerobotics/unibot_submission README §6（raw/main 本轮全文），检索 2026-12-05 |
| F24 | §1/§4/§5 复核确认（与 F15 一致，无修正）：token 在 **handshake 一次性校验** + 每步返回值 `meta.token` **逐步校验**（两处缺一即拒）；`reset()` **每 episode 调用一次**清 per-episode 状态；评测为 N 台机器人随机顺序，要求 **8765 起恰好 N 个连续端口**、端口数必须精确等于 N；共享模型方案须自行处理并发与 per-port 状态隔离（文档明确警告并发互阻会抬高延迟） | 同上 §1/§4/§5 |
| F25 | UNICALIB v0.2.1 复核（与 F17 一致）+ 本轮新增细节：手眼标定结果带 **`reference_link`** 字段（结果显式声明相对哪个 link）——标定输出是「相对某连杆的变换」而非全局真值；G1(29DoF) 的 eye-to-hand 标定官方自注「**尚未在真机验证**」⟹ 标定不确定度先验不可取零，P-01 的 $(\epsilon_R,\epsilon_t)$ 实测门更有必要 | github.com/unitreerobotics/uni_calib README v0.2.1（raw/main 本轮全文），检索 2026-12-05 |
| F26 | **unitree_sim_isaaclab_usds 公开核验通过**（HF API：gated:false、private:false、Apache-2.0、imagefolder/3d modality、5582 文件、lastModified 2026-12-03、downloads 3647——与 F21 一致）：文件树含**多构型机器人 URDF 缓存**（h2d_dex1 / r1d_dex1 / g1d_dex1_grip 等）+ RL 策略 checkpoint（actor.pt / actor.onnx / deploy_config.json）+ assets.zip——**孪生离线底座无需自建**：场景/URDF/资产/基线策略官方已发 | HF API api/datasets/unitreerobotics/unitree_sim_isaaclab_usds + 文件清单；根 README 仅 license 行（无额外文档），检索 2026-12-05 |

（复核注：F15/F16/F17 关键条目本轮全文复读一致——obs 目录与形状、`action.pivot[7]` shared 必返、480×640 原生、串行 chunk、`obs_delta_indices` 语义均无变化；规则手册 §2.3–§6 仍未获取——G5 维持未决，P-05/P-23 共用。无新增动态假设。）

## 1. 赛制洞察 v7（洞察 1–15 承第 6 轮；新增）

16. **官方把「交互平稳性」写进了可信度评估（F23）**：$d_t$ 的方差与动作统计规律是「并列展示」的量——EIE 的归因不能只优化均值（duty cycle 期望），还要压抖动（尾部延迟直接伤害可信度分）；而探针（E18/E19 的最小激励）必须在正常交互包络内进行——**探针预算（P-26）从工程纪律升级为合规约束**。头部方案不测 $d_t$ 分布、更不控制方差：这是又一个零模型风险的「步骤分 + 可信度分」双杠杆。
17. **评分只看结果，但一切内部决策（重试/否决/重标定/限速）都消费「场景状态信念」**：头部方案让感知快照直驱决策——不量化不确定度、不做物理一致性约束、不在 chunk 出手前看后果。遮挡、漂移、失败抓取之后地图陈旧且不自知：DRT 对陈旧位置重试（B15 承/误关联 R-V123）、PHM 用被污染特征预测（R-V122）、WBH 用陈旧 FK 间隙——R5/R6 三层的症状同根因。**信念化是一次投资三层受益**：把三层的共同输入从「快照」升级为「带不确定性的物理一致状态」。
18. **孪生的离线底座官方已发（F26）**：多构型 URDF + 场景资产 + RL 基线策略在 usds 里齐备（Apache-2.0 公开）——数字孪生不需要自建仿真，需要的是**系统辨识式的校准**（让 sim 参数对齐现实残差）。同一份校准孪生同时服务：SDT 前瞻（在线）、P-18 DRG 孪生锚定（离线，域中心更准）、P-21 WBH oracle 升级（孪生内仿真检查取代纯几何间隙）。R-V121（DRG 广度-深度）与孪生保真度是同一个校准问题的两面。

## 2. 头部方案画像与瓶颈假设 v7

**画像 v7 = v6 + 「快照直驱」**：在 v6（声明默认化：全观测键、原生分辨率、默认 T_a、服务器单点、不测 d_t、pivot 恒零）之上新增：感知输出直接当真值（无不确定度、无一致性约束）；chunk 出手前不看后果；协议层被动响应（不估计评测端节拍）；$d_t$ 只看（甚至不看）均值。

瓶颈新增：
- **B19 信念盲区**：遮挡/漂移/失败抓取后地图陈旧且不自知——重试、预测、否决全在错误信念上「正确地」执行。
- **B20 无前瞻盲发**：接触相位长 chunk（命题 16 的 λ 大时尤甚）一次发出 T_a 步，出界/碰倒/脱手只能事后由 CAS 兜底——事后恢复的时间成本远高于事前否决。
- **B21 协议被动性与抖动无知**：不估计评测端状态 ⟹ 归因停留会话级（R-V125 根因）；不测不控 $d_t$ 方差 ⟹ F23 的可信度维度无人认领；探针无功效分析、无预算记账。
（B1–B18 承第 1–6 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-7）

- **状态估计（词 3）→ P-24 SBE 场景信念估计（信息边界·估计层，本轮押注）**：滑窗 EKF/因子图融合 OCG 检测（P-09）+ 双臂 FK（含 P-01 漂移因子，reference_link 锚，F25）+ 夹爪口径 + lower_body 本体，输出信念 $b_t=(\hat x_t,\Sigma_t)$；NIS 创新门既做一致性自检（拒收污染帧）又产 m12 事件喂 PHM（P-19 第 6 消费点）；$\Sigma_t$ 供 CAS margin 概率化膨胀、DRT 目标选择（低不确定度优先）、WBH 可达检查（机会约束）。零等价：估计器 off ⟹ $M_t$ 即原始感知快照（SC2M-6 逐点相等）。**为什么押它**：零模型风险、零通道写入、golden replay 可离线验证一致性（NEES）、三层共同输入升级、且是 SDT 与孪生锚定 DRG 的地基——信息边界上「确定有收益」的那一格。
- **数字孪生（词 1）→ P-25 SDT 孪生前瞻与信任校准（信息边界·孪生层）**：场景图（物体+机器人+夹具）由 SBE 同步、由物理一致性约束（静态持久/运动学/不穿模）；离线底座取 usds（F26）+ g1_29dof URDF（F17）+ WMA-0 候选（F19，仍 gated 在 OAI-T1 排队）。在线用途：chunk 前瞻 rollout（T_a 步运动学+几何级碰撞/掉落/越界预测）→ 信任分级 L0 只记录 / L1 经 BPM 限速 / L2 经 CAS 预否决；离线用途：P-18 DRG 孪生锚定（残差系统辨识标定域中心）、P-21 oracle 升级、golden replay 双哈希。**信任校准（E22）是 L2 的开闸门——孪生未被证明校准前永远不开否决权**。
- **UniBot-V1（词 2）→ P-26 PSE 协议状态估计与探针预算（信息边界·协议层，条件立项）**：把提交协议（F15/F24）建成显式状态机（handshake→wait→exec→timeout→reset），在线估计状态；token 双重校验点与 episode reset 是确定性锚点（F24）。消费：①EIE 三段归因获得「协议相位」标签——事件级而非会话级（修复 R-V125 根因，命题 22）；②E18 pivot 语义探针的功效分析与预算记账（命题 22：n=5 判 ≥2 即 α≈0.4%、功效≈81%）；③**F23 合规**：探针须在「正常交互模式」包络内（记账含模式正常性约束）；④ws worker 超时/重连鲁棒性。
- **统一命题（SC2M-7）**：SC2M-6 的三个外部边界（空间/时间/数据）之上，SC2M-7 打开信息边界——**信念精度**（SBE：知道得多准）、**孪生信任**（SDT：仿真可以信多少）、**协议确定性**（PSE：对评测环知道多少）。三组件全部零通道写入、全部带零等价回退（SBE off / SDT L0 / PSE 只读），命题 18 元性质由命题 19 接力（关闭点组合 $u^0_7=u^0_6\cup\{$SBE off, SDT L0, PSE 只读$\}$ 下与 SC2M-6 逐点相等）。接线：SBE 是 PHM/DRT/CAS/WBH 的共同输入升级；SDT 是 PHM 前瞻的「物理版」补充（统计预测→rollout 预测）；PSE 是 EIE 的归因地基与 E18 的执行面。

## 4. 创新点清单（持续迭代 · 第 7 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-24 SBE 场景信念估计 SBE：Scene Belief Estimator（状态估计）【本轮立项 · 本轮押注】
- **动机**：洞察 17；B19；F23（$d_t$ 二阶矩同样需要逐帧状态作底）；R5/R6 三层共同输入的现状是快照；P-01 只管 reset 时刻的标定，不管运行中的漂移与遮挡。
- **差异**：头部方案感知即真值；VLA 竞赛方案几乎不做显式状态估计（端到端范式把估计隐没在权重里）；本方案把「地图+属性」升级为「因子图信念」：NIS 门控自检+喂 PHM，$\Sigma_t$ 概率化三个下游决策（CAS/DRT/WBH）——估计误差从「隐性污染」变成「显性变量」。
- **可行性**：高。纯估计工程（SE(3) 流形 EKF，状态维 $d\approx50$–$60$：$|\mathcal O|\le8$ 物体 $\times$ 6 DoF + 漂移 3 + 夹爪 2 + 抓携速度 3；$O(d^3)$ 微秒级）；观测源全在协议内（OCG 检测、双臂 joint/ee、夹爪、lower_body）；golden replay 可离线验证一致性。
- **资源**：0 GPU；1 人周。
- **步骤**：①状态/因子定义 + SE(3) 流形 EKF；②NIS/NEES 一致性标定（golden replay 注入遮挡/漂移/位移三类扰动，E21）；③m12 事件接 PHM、$\Sigma_t$ 接 CAS/DRT/WBH；④reset 锚定（F24 每 episode 清态 ⟹ 信念重初始化 $\Sigma_{\rm init}(\epsilon_R,\epsilon_t)$ 非零，F25）；⑤失准自动降级回快照的实现与门。
- **风险**：估计器失准时信念比快照更差（污染传播给三个下游）——NIS 门控 + NEES 离线标定 + 在线失准检测自动降级（命题 20-iv）；遮挡期 $\Sigma$ 膨胀导致过度保守（margin 膨胀上限 $\bar m$）。
- **状态**：本轮立项 · 押注。

### P-25 SDT 孪生前瞻与信任校准 SDT：Scene Digital Twin（数字孪生）【本轮立项 · 信任门未决】
- **动机**：洞察 18；B20；F26（底座现成，0 自建成本）；P-18/P-21 的共同校准需求；CAS 事后兜底太贵。
- **差异**：头部方案无前瞻；现有 PHM 是统计前瞻（特征→hazard），SDT 是物理前瞻（rollout→后果）；本方案把「否决权」与「信任校准」绑定——未校准不开闸，区别于「直接上仿真器」的莽法；只做运动学+几何级预测，不碰力仿真（接触相位降级为接近预警，诚实降级）。
- **可行性**：中。rollout 纯运动学 + 球/胶囊 broadphase <2ms/chunk 可行；卡点在孪生-现实域差（E22 校准门）与接触动力学保真（不做，用接近预警替代）。
- **资源**：在线 0 GPU；离线校准 ≤0.5 GPU 天；1–2 人周。
- **步骤**：①usds 资产 → 场景图 + 运动学 rollout 器（g1_29dof URDF 对齐，F17/F26）；②hazard 判据（越界/自碰/臂-物碰/掉落预测/接近预警）+ 双哈希（replay hash + twin hash）；③信任校准集（golden replay + DRG 仿真 + 后续真实回放）→ 可靠性曲线 → $\tau$；④L1 限速接线（BPM 速度系数一档下调）；⑤L2 否决接线（CAS 预检输入）仅校准过后。
- **风险**：域差导致误否（吞吐损失）或漏报（虚假安心）——校准门 + 误否率上限 $\tau$ + L0 默认 + rollout 预算熔断（>2ms 即跳过）；校准集分布偏移（真实评测 vs 仿真回放）——真实回放分批补入。
- **状态**：本轮立项 · 条件门（E22 校准）未过前 L0。

### P-26 PSE 协议状态估计与探针预算 PSE：Protocol State Estimator（UniBot-V1）【本轮条件立项 · E18 探针预算】
- **动机**：洞察 16；B21；F23（可信度约束明码）/F24（协议锚点明码）；R-V125 根因修复；E18 探针需要功效分析与预算。
- **差异**：头部方案把协议当黑盒被动响应；本方案显式状态机 + 事件级归因 + 探针功效分析 + 模式正常性记账——「评测环」本身成为估计对象（赛题本体的灵感词按此消化）。
- **可行性**：高。FSM 纯工程；run_client stub 可全量验证（F15 §5）。
- **资源**：0 GPU；0.5 人周。
- **步骤**：①FSM 定义 + 锚点事件（handshake token / 每步 meta.token / reset / obs 到达 / chunk 返回 / F5 显示）；②事件级 $d_t$ 归因标签接 EIE（E19 升级）；③探针功效分析（命题 22-i）+ 预算/包络记账（F23：延迟分布与动作统计的正常性检查）；④超时/重连恢复接线（ws worker 鲁棒性，P-11 联动）。
- **风险**：协议语义与 stub 有出入（以首轮真实评测 F5 显示值校准）；探针被判异常（包络约束 + 记账 + 最小激励 + 功效前置）。
- **状态**：条件立项（E18 启动即并入执行面）。

### P-01…P-23 承接（关键增量摘录；完整规格见 R6 产物区）
- **P-19（深化）**：消费点 +1——SBE 的 m12 创新事件（第 6 消费点）；hazard 管线不变。
- **P-20（深化）**：DRT 目标选择加 $\Sigma$-感知项（不确定度高的实例降权/改选），条件于 E21 一致性门。
- **P-18（深化）**：DRG 域中心由孪生系统辨识标定（孪生锚定），承 R-V121。
- **P-21（深化）**：全链 FK 间隙 oracle 升级为孪生内仿真检查（L0 亦优于纯几何）；pivot 语义探针由 P-26 记账执行。
- **P-22（深化）**：归因升级事件级（P-26 标签）；新增 $d_t$ 方差旋钮（warmup/常驻连接/避免 per-call 冷路径，F23）；其余不变。
- **P-01（深化）**：漂移因子以 reference_link 为锚进 SBE（F25）；$(\epsilon_R,\epsilon_t)$ 先验非零。
- **P-02（深化）**：$M_t$ 增加协方差字段（$\Sigma$ 沿渲染管线传递，resize 回归门联测承 E19）。
- **P-08（深化）**：VCR 事件目录 +m12（NIS 超限）。
- **P-23/P-05**：G5 门维持；WMA-0/gated 申请状态不变；E20 不变。
- 其余 P-03/P-04/P-07/P-09/P-10/P-11/P-12/P-13/P-14/P-15/P-16/P-17：维持 R6 状态。

**修剪记录（第 7 轮）**：无删除；无归并（本轮为「信息边界」增量轮：估计/孪生/协议三个正交组件，全部零通道写入）。E-pivot 维持由 E18 收编。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 20–22、命题 19–22；定义 1–19 与命题 1–18 承第 1–6 轮）

### 定义 20（孪生锚定信念状态）
场景状态 $x_t=\big(\{T_i\}_{i\in\mathcal O},\ \delta_t,\ (g_L,g_R),\ (e_L,e_R)\big)$：物体位姿集（$|\mathcal O|\le8$）、标定漂移（承 P-01，以 reference_link 为锚，F25）、夹爪口径、EE 位姿。因子图 $\mathcal G_t$：①**持久因子**（静态物体随机游走 $T_i(t{+}1)=T_i(t)+w,\ w\sim\mathcal N(0,Q_{\rm walk})$）；②**运动学因子**（$e=\mathrm{FK}(q;\delta)$ 硬约束，$q$ 来自 obs 双臂 joint——孪生锚定：信念始终落在运动学一致流形上）；③**感知因子**（OCG 检测 $z\sim\mathcal N(h(T_i),R_t)$，遮挡门控：无检测仅传播不更新）；④**漂移先验**（$\delta\sim\mathcal N(0,\Sigma_{P01})$，$(\epsilon_R,\epsilon_t)$ 非零）。滑窗 MAP：$\hat x_t=\arg\min_x\sum_k\|r_k(x)\|^2_{\Lambda_k}$；信念 $b_t=\mathcal N(\hat x_t,\Sigma_t)$。初始化/重置：reset 事件（F24）时 $x\leftarrow x_0,\ \Sigma\leftarrow\Sigma_{\rm init}$。

### 定义 21（创新事件与孪生信任校准）
(i) NIS：$\nu_t=\tilde z^\top S^{-1}\tilde z$，$S=HPH^\top+R$；一致时 $\nu_t\sim\chi^2_{d_z}$；门 $\nu_t>\chi^2_{d_z,1-\alpha}$ 连续 $k$ 帧 ⟹ **m12 事件**（漂移/异常特征，append-only 进 PHM）。NEES：$\epsilon=(x-\hat x)^\top\Sigma^{-1}(x-\hat x)\sim\chi^2_{d_x}$（离线一致性标定用，E21）。
(ii) 孪生前瞻：对 chunk $a_{1:T_a}$ 在孪生内 rollout（运动学+几何级）得预测后果 $\hat o$（越界/自碰/臂-物碰/掉落/接近集）；hazard 判据 $\mathrm{bad}(\hat o)$。**信任校准集** $\mathcal D=\{(\hat o_j,o_j)\}$（golden replay + DRG 仿真 + 真实回放分批补入）；校准门：可靠性曲线满足 $\hat P(\mathrm{bad\ actual}\mid\hat o=\mathrm{bad})\ge1-\epsilon_{\rm tw}$ 且标定区间宽 $\le\epsilon_{\rm cal}$。
(iii) 信任分级：**L0** 仅记录（twin hash 进日志，零干预）；**L1** $\hat o=\mathrm{bad}$ ⟹ 触发 BPM 限速（速度系数一档下调，承 BPM 关闭点）；**L2** $\hat o=\mathrm{bad}\wedge\mathrm{conf}\ge\tau$ ⟹ 置否决标志（CAS 预检输入，抑制/替换为安全保持）。$\tau$ 由误否率上限反解。

### 定义 22（协议状态机与探针价值）
PSM：$\mathcal S_P=\{\rm idle,handshake,wait,exec,timeout,reconnect\}$；锚点事件（F24）：handshake token 校验、每步 meta.token、obs 到达、chunk 返回、F5 显示值、reset；转移由流量观测在线估计（不依赖未核语义）。**探针**：H0（pivot 被忽略，可见信号率 $p_0$）vs H1（执行且最小激励产生可判读信号率 $p_1$）；判决规则「$n$ episodes 中 ≥$k$ 次可见」；期望净收益 $\mathbb E[G]=P(H_1)\cdot\Delta_0\cdot N_{\rm rem}-c_{\rm probe}$（$\Delta_0$=成功率增益下界，$N_{\rm rem}$=剩余 episode 数）。**包络约束**（F23）：探针期的延迟分布与动作统计规律须落在正常模式的 $\kappa$ 倍带宽内，违例即记账并终止探针。

### 命题 19（零等价元命题 R7 版；命题 18 接力）
在关闭点组合 $u^0_7=u^0_6\cup\{$SBE off；SDT L0；PSE 只读$\}$ 下，SC2M-7 运行时决策函数与 SC2M-6 逐点相等（构造性：SBE off ⟹ $M_t$ 即快照渲染；SDT L0 ⟹ 零 ctx 修改；PSE 只读）；golden replay 在 $u^0_7$ 配置下输出 hash 与 R6 版本逐位相等（抽查门）。∎

### 命题 20（SBE：信息不增、鲁棒性与消费侧保证）
(i) 一致性（NEES 落界）条件下每次有效更新 $P_{\rm post}=(I-KH)P_{\rm pred}\preceq P_{\rm pred}$（Loewner 序）——有效更新不增不确定度；长期水平由 $Q_{\rm walk}$ 与更新率平衡（EKF 标准结果）。
(ii) NIS 门控拒收不一致帧 ⟹ 污染观测不进信念（鲁棒滤波标准结果）；连续超限升级为 m12 事件而非静默丢弃。
(iii) 消费侧：CAS margin 按 $\Sigma_t$ 概率化（$m(\Sigma)=\bar m\wedge\sqrt{\chi^2_{d,1-\alpha_{\rm CAS}}\cdot\lambda_{\max}(\Sigma_{\rm pos})}$）在误检率上界 $\alpha_{\rm CAS}$ 下由马氏界给出不劣于固定 margin 的覆盖保证；DRT/WBH 的 $\Sigma$-感知选择在一致性条件下误选率不增。
(iv) 失准自动降级：在线一致性代理（滑窗 NIS 均值漂移检验）越界 ⟹ 自动回退快照模式 ⟹ 最坏情形不差于 SC2M-6（命题 19 兜底）。∎

### 命题 21（SDT：否决的安全-性能分解）
(i) 结构安全：L2 只置否决标志（经既有 CAS 接口抑制/替换为安全保持），不产生新动作写者 ⟹ 命题 7 保持；否决只可能减少危险动作发生集，不引入新动作。
(ii) 校准门下误否率 $\le\epsilon_{\rm tw}+\epsilon_{\rm cal}$，吞吐损失上界 $=(\epsilon_{\rm tw}{+}\epsilon_{\rm cal})\cdot\varphi_{\rm bad}$（$\varphi_{\rm bad}$=被判 bad 的 chunk 份额 × 平均 chunk 时长占比）——由 $\tau$ 与校准集直接标定、可先验预估。
(iii) L0 零风险零收益（只记录）；L1 只调 BPM 速度系数（承 BPM 零等价关闭点）；L2 永不在校准门前启用（门在 E22）。∎

### 命题 22（PSE：探针功效与事件级归因）
(i) **探针功效（精确二项）**：判决「$n$ 次 ≥$k$ 次」，$\alpha=P_{\rm Bin(n,p_0)}(\ge k)$，功效 $=P_{\rm Bin(n,p_1)}(\ge k)$。取 $p_0=0.02,p_1=0.5$：**$n{=}5,k{=}2\Rightarrow\alpha\approx0.4\%$、功效 $\approx81\%$**；$n{=}6,k{=}2\Rightarrow\alpha\approx0.6\%$、功效 $\approx89\%$。每任务 10 episodes（F3 承）⟹ 探针≈半个任务的空闲容量即可，不占专用轮次；$\mathbb E[G]>0$ 当 $P(H_1)\Delta_0 N_{\rm rem}>c_{\rm probe}$（1 人周沉没已付，探针本身近零成本）。
(ii) **归因偏差收缩**：会话级 $t_{\rm queue}$ 混入跨 chunk 排队与窗口错位（偏差方差 $O(\sigma^2\cdot n_{\rm calls})$）；PSM 事件级对齐后混叠仅余状态边界误差 $O(\Delta t_{\rm PSM})$（帧级）。由命题 16 边际规则，旋钮排序由 $(\hat d_t,\lambda)$ 决定 ⟹ 排序翻转概率随归因方差单调下降（Chebyshev 型论证）——R-V125 的根因被事件级化解除。
(iii) **F23 包络有界性**：包络约束下探针期延迟分布偏离正常带宽 $\le\kappa$ 倍、episode 数 $\le n^*$ ⟹ 对可信度分的影响有界且记账可证。∎

### 命题 1–18（承第 1–6 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）、模糊测试统计界（P-18 验证轨）、hazard 折减稳定性（P-19）、多样化重试优势（P-20）、预测止损盈亏平衡（P-19）、全身微位形安全与增益（命题 15）、最优 chunk 长度与延迟弹性（命题 16）、供给分层与代理门（命题 17）、零等价元命题（R5/R6 版，由命题 19 接力）。全部维持；**命题 7 连续第三轮零重证**（本轮无新 arm/grip 写者——SBE/SDT 写 ctx 与事件、SDT 否决经既有 CAS 接口、PSE 只读）。

## 6. 本轮最大风险

**一句话**：孪生-现实的域差是本轮全部新增收益的共同单点——SBE 的物理先验、SDT 的前瞻否决、P-18 的孪生锚定 DRG 都假设「孪生与现实的残差可辨识且有界」，而 F25（标定不确定度非零、G1 eye-to-hand 官方自注未真机验证）提示连底层几何锚都带不确定度；若 E22 校准失败则 L2 永不开闸、孪生溢价归零（SBE 退化为纯感知融合仍有基础收益、P-26 不受影响）——因此 SDT 默认 L0、SBE 带失准自动降级、一切以校准门为前置，零等价回退兜底。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-05）：
   - github.com/unitreerobotics/unibot_submission README §1–§6（raw/main 本轮全文读取：§6 交互质量与可信度——延迟波动性/动作统计规律/不规则模式警告为本轮新登记；§1/§4/§5 复核：token 双重校验 / reset 每 episode / N 连续端口 / 并发与状态隔离警告）
   - github.com/unitreerobotics/uni_calib README v0.2.1（raw/main 本轮全文：reference_link 字段；G1 eye-to-hand「尚未真机验证」官方自注；G1_D/G1/R1-A7-D/H2-D 手眼链表）
   - HF API：api/datasets/unitreerobotics/unitree_sim_isaaclab_usds（gated:false、Apache-2.0、imagefolder/3d、5582 文件、多构型 URDF + RL checkpoint + assets.zip；根 README 仅 license 行）
2. **承前**：F1–F22 及全部前轮来源（unibot.unitree.com / 规则手册 §1–§2.2 / HF collections / unifolm-wla / WMA-0 元数据 / unibot_submission API 复核），检索日期 2026-12-05 同日早前。
3. **理论锚点**（公开文献，仅作方法定位）：EKF/信息滤波一致性与 NIS/NEES（Bar-Shalom）；SE(3) 流形状态估计；滑窗 MAP/因子图（GTSAM 类）；系统辨识；可靠性校准曲线（reliability diagram）；精确二项检验功效分析；数字孪生综述（Grieves 起源 / Tao 等）；马氏界（覆盖保证）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R7 产物：SC2M-7 = SC2M-6 ⊕ SBE ⊕ SDT ⊕ PSE（信息边界：信念估计 + 孪生前瞻 + 协议状态）

> **灵感循环**：数字孪生 / UniBot-V1 / 状态估计（session r1 · 第 7 轮）
> **算法名称**：SC2M-7（SC2M-6 的信息边界增量：两条公理化管线、GRC 分层、SGP'/BPM' 规格不变，三边界层 WBH/EIE/OAI 承 R6，叠加三个信息层——**估计层 SBE**（场景信念 $b_t=(\hat x,\Sigma)$：因子图 EKF + NIS 门控 + m12 喂 PHM + Σ 概率化 CAS/DRT/WBH）、**孪生层 SDT**（usds 底座场景图 + chunk 前瞻 rollout，信任分级 L0/L1/L2，校准门控否决权）、**协议层 PSE**（协议状态机 + 事件级归因 + 探针功效与预算记账））
> **核心思想**：R5/R6 的免疫/前瞻/恢复三层与空间/时间/数据三边界的共同输入是「感知快照」——SC2M-7 把它升级为「物理一致、带不确定性的信念」（SBE），在 chunk 出手前用孪生看一眼后果（SDT，未校准永不开否决权），在协议层把评测环变成可估计对象（PSE，顺带修复 R-V125 归因根因）。三个新决策变量：**信念精度**（何时信任地图/何时降级）、**孪生信任**（L0/L1/L2 分级）、**协议确定性**（探针预算与包络）。全部零通道写入、全部零等价回退（命题 7 连续第三轮零重证；命题 19 元命题接力）。
> **对接赛事**：Unitree UniBot-V1。F1–F22 承同日第 4–6 轮核实；F23–F26 本轮新增（2026-12-05 第三遍复核）：F23 §6 交互平稳性/动作统计规律入可信度评估（探针包络约束的合规依据）、F24 token 双重校验 + reset 锚点 + N 连续端口、F25 reference_link 标定锚 + G1 eye-to-hand 未真机验证、F26 usds 公开核验（多构型 URDF/场景资产/RL checkpoint 齐备，孪生底座零自建）。

---

## 0. 赛事事实 → 设计决策映射（第 7 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F23 §6 延迟波动性 + 动作统计规律并列展示、不规则模式警告 | EIE 归因记录 $d_t$ **分布**（均值+分位数+抖动）而非仅均值；SDT/探针全部约束在「正常交互包络」内；P-26 记账含模式正常性项（命题 22-iii） |
| F24 token handshake + 每步校验、reset 每 episode、N 连续端口 | PSE 状态机的确定性锚点（不依赖未核语义）；SBE 在 reset 时刻重初始化信念（$x_0,\Sigma_{\rm init}$）；P-11 端口运维不变 |
| F25 reference_link 字段、G1 eye-to-hand 未真机验证 | SBE 漂移因子以 reference_link 为锚建模传播；$\Sigma_{\rm init}$ 的 $(\epsilon_R,\epsilon_t)$ 先验非零 |
| F26 usds 公开（URDF/场景/RL checkpoint，Apache-2.0） | SDT 离线底座 = usds 资产 + g1_29dof URDF（F17）+ 32 任务场景；P-18 孪生锚定同源标定；0 自建仿真成本 |
| F16/F17（承）pivot[7] / lower_body[15] / G1 腰链 | SBE 本体观测源；WBH 位形变量进信念（pivot 命令的预期效果可被 SDT rollout 预验证，E18 联动） |

## 1. 系统总览（SC2M-7）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s；逐步记录延迟及其波动性+F23）
   │  obs（按 metadata 声明传输）：4×RGB(可 resize) + 双臂 7-DOF + EE pose + 夹爪(1ch)
   │     + lower_body[15] + language；串行 get_action（chunk 末才再次调用）；token 每步校验
   ▼
┌──────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 三边界层 + 三信息层 · 单模型合规）────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                                  │
│  [L] PSE 协议状态机：handshake/每步 token/reset/obs 到达/F5 锚点 → 事件级 d_t 相位标签                    │
│      + 探针预算与包络记账〔R7 新增 · 只读 · 条件立项〕                                                    │
│  [A] 自标定与典范化（reset 1–2s；PHM 漂移触发的维护窗口重标定；reference_link 锚）〔R5；R7 漂移因子入 SBE〕│
│  [B] 感知闭环 10Hz → OCG 检测 z_t ──► [J] SBE 信念估计 b_t=(x̂,Σ)：因子图 EKF（持久性+运动学硬约束         │
│      + 遮挡门控 + 漂移先验）、NIS 门控（拒污染帧 + m12 事件）〔R7 新增 · 押注〕                            │
│        → M_t(+属性/obb/宽度/方位 + Σ 协方差字段)〔R7：快照→信念〕                                         │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                                    │
│  │ [M] PHM 监视：hazard + 溢出头 + 漂移分 + m12 → m10   〔R5；R7：第 6 消费点〕                             │
│  │ [P-f] SGP'(hazard 折减) → BPM'(预测止损 θ*；SDT-L1 限速入口)   〔R5，不变〕                              │
│  └────────────────────────┬──────────────────────────────────────┐                                      │
│                           ▼                                                                                  │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径                     〔R4，不变〕                                 │
│      → chunk(T_a*, 相对 EE 位姿)   ★T_a* 由 EIE 静态标定（声明式）〔R6〕                                     │
│  [K] SDT 孪生前瞻：b_t ⊗ chunk → rollout（运动学+几何） → hazard 预测 ō                                     │
│      → L0 记录(twin hash) / L1 限速(经 BPM) / L2 否决标志(经 CAS)   〔R7 新增 · 默认 L0 · E22 校准门控〕     │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                                      │
│  │ [P-a] CCM(m8) → LCM → AGC(m7) → CAS(m6, 安全末位, Σ 概率化 margin)   〔R4 零变更；R7 margin 概率化〕      │
│  └────────────────────────┬──────────────────────────────────────┐                                      │
│                           ▼                                                                                  │
│  [H''] VCR：m1–m12 → 滞回仲裁 → ρ1–ρ9 + DRT 差异化重试（Σ-感知目标选择）〔R5/R6/R7〕                        │
│  [W] WBH 位形规划器：子目标边界安全态 → 腰部微位形 chunk（pivot 写入，arm/grip 冻结，                        │
│      oracle 升级=孪生内仿真检查）〔R6；R7 oracle 升级〕                                                      │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（WBH 激活时非零，默认恒 p0）

离线（不占运行时）：
┌──────── SDT 离线面（P-25） ────────┐ ┌──── EIE 工程面（P-22；R7 事件级升级） ────┐ ┌──── OAI 供给面（P-23，G5 门） ────┐
│ usds 资产→场景图+rollout 器         │ │ d_t 三段归因（PSE 事件级标签+分布记录）    │ │ T1 官方（WBT/Dex1/sim/WMA-0 gated）│
│ 信任校准集→可靠性曲线→τ/L2 门       │ │ T_a*（命题 16）/resize/obs 子集/W8A8     │ │ T2 学界→T3 产业；Embodiment+质量过滤│
│ 孪生锚定 DRG（残差系统辨识标定域中心）│ │ /部署位置 + d_t 方差旋钮（F23）           │ │ →stage-1 α_ext（E20）；代理 ρ≥0.6 门│
│ 双哈希（replay hash + twin hash）   │ │ 感知回归门（E19）+ 跨评测轮重声明         │ │ G5 审计表（§5 条款未核维持）        │
└────────────────────────────────────┘ └──────────────────────────────────┘ └──────────────────────────────────┘
┌──────── SBE/PSE 离线面 ────────┐  ┌──────── WBH 离线面（P-21 承 R6） ────────┐
│ NEES/NIS 一致性标定（注入扰动）  │  │ g1_29dof URDF 全链 FK/IK；P_safe；32 任务   │
│ reset 锚定 + 失准降级门标定     │  │ 仿真 |I⁺|；语义探针协议（P-26 记账执行）；    │
│ FSM stub 全量覆盖测试 + 功效表  │  │ oracle=孪生内仿真检查                       │
└────────────────────────────────┘  └───────────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-b（新增）：SBE 场景信念估计器
| 项 | 规格 |
|---|---|
| 状态 | $x_t=(\{T_i\}_{i\le8},\ \delta_t,\ g_L,g_R,\ e_L,e_R)$（定义 20）；SE(3) 流形表示；$d\approx50$–$60$ |
| 因子 | 持久性（$Q_{\rm walk}$）⊕ 运动学硬约束（FK$(q;\delta)$）⊕ 感知（OCG 检测，遮挡门控：无检测仅传播）⊕ 漂移先验（reference_link 锚，$(\epsilon_R,\epsilon_t)$ 非零） |
| 输出 | 信念 $b_t=(\hat x_t,\Sigma_t)$ → $M_t$ 渲染（+Σ 协方差字段）；m12 事件（NIS 超限，append-only） |
| 门控 | NIS $\chi^2$ 门（拒污染帧）；滑窗 NIS 均值漂移检验（在线一致性代理）越界 ⟹ **自动降级回快照**（零等价兜底） |
| 锚定 | reset（F24）时 $x\leftarrow x_0,\ \Sigma\leftarrow\Sigma_{\rm init}$；维护窗口（P-01）重置漂移因子 |
| 消费 | CAS margin 概率化（$m(\Sigma)=\bar m\wedge\sqrt{\chi^2_{d,1-\alpha_{\rm CAS}}\lambda_{\max}(\Sigma_{\rm pos})}$，膨胀上限 $\bar m$）；DRT 目标 $\Sigma$-感知；WBH 机会约束可达；PHM m12 |
| 关闭点 | 估计器 off ⟹ $M_t$=原始快照渲染（SC2M-6 逐点相等）；**默认 off，E21 过门后启用** |
| 成本 | $O(d^3)$ 微秒级，<0.5ms/帧 @10Hz（预算 100ms）；规划零 |

### 模块 P-d（新增）：SDT 孪生前瞻与信任校准器
| 项 | 规格 |
|---|---|
| 底座 | usds 资产（F26：多构型 URDF/场景/RL checkpoint）+ g1_29dof URDF（F17）+ 32 任务场景；同源供 P-18 DRG 锚定 |
| 场景图 | 物体+机器人+夹具；由 SBE 同步（孪生锚定=物理一致性约束）；静态持久/不穿模 |
| rollout | chunk $a_{1:T_a}$ 运动学 rollout（每 2 步采样）+ 球/胶囊 broadphase；hazard 判据：越界/自碰/臂-物碰/掉落预测（夹爪口径 vs 物宽 vs 加速度）/接近预警（接触相位降级，不做力仿真）；预算熔断 >2ms 跳过 |
| 信任分级 | L0 记录（twin hash）／L1 限速（BPM 一档）／L2 否决标志（CAS 预检输入：抑制/替换安全保持）；$\tau$ 由误否率上限反解（定义 21-iii） |
| 校准 | 校准集 $\mathcal D$（golden replay + DRG 仿真 + 真实回放分批）→ 可靠性曲线 → $\epsilon_{\rm tw},\epsilon_{\rm cal}$；**E22 过门前 L2 永不启用（默认 L0）** |
| 关闭点 | L0 ⟹ 零干预（SC2M-6 逐点相等）；L1 只调 BPM 速度系数（承 BPM 关闭点） |
| 成本 | <2ms/chunk 摊销于 chunk 时长；离线校准 ≤0.5 GPU 天 |

### 模块 P-p（新增）：PSE 协议状态估计器
| 项 | 规格 |
|---|---|
| FSM | $\{\rm idle,handshake,wait,exec,timeout,reconnect\}$；锚点：handshake token / 每步 meta.token / reset / obs 到达 / chunk 返回 / F5 显示（F24 确定性锚，不依赖未核语义） |
| 归因 | 事件级 $d_t$ 相位标签 → EIE 三段归因升级（会话级 $O(\sigma^2 n_{\rm calls})$ → 事件级 $O(\Delta t_{\rm PSM})$，命题 22-ii）；$d_t$ 分布记录（均值+分位数，F23） |
| 探针 | 功效表（命题 22-i：n=5 判 ≥2 ⟹ α≈0.4%、功效≈81%）；预算记账（episode 数/剩余）；**包络记账**（延迟分布与动作统计正常性，F23；违例终止）；执行面接 E18（pivot 语义探针）与 E19 |
| 鲁棒 | timeout/reconnect 分支接 ws worker（P-11 联动）；token 失败即报警不重试（合规） |
| 关闭点 | 纯只读（无任何关闭/开启语义；条件立项于 E18 探针预算） |
| 成本 | O(1)/事件；0.5 人周 |

### 承接模块
A/B/C/F/I'/L/P-a：R5/R6 规格零变更（CAS margin 概率化为 R7 唯一管线内变更——只增输入不改写者）；SGP'/BPM'/PHM/VCR 承 R5/R6（PHM 消费点 +1：m12；VCR +m12）；WBH/EIE/OAI 承 R6（EIE 归因事件级升级、WBH oracle 孪生化升级）；E-pivot 由 E18 收编不变。

## 3. 伪代码（SBE / SDT / PSE / 主策略）

```python
# ===== 信息边界·估计层：SBE 场景信念估计器（模块 P-b）=====
class SbeEstimator:
    def __init__(self, fk, chi2_gate, q_walk, sigma_init):
        self.fk, self.gate = fk, chi2_gate          # SE(3) 流形 EKF；离线标定参数
        self.x, self.P = None, None
        self.enabled = False                        # 默认 off（零等价关闭点）

    def on_reset(self, x0):                         # F24：每 episode 清态 ⟹ 信念重初始化
        self.x, self.P = x0, self.sigma_init        # (ε_R,ε_t) 非零（F25）

    def update(self, z, q_joints, grippers, dt):
        self.predict(dt, q_walk=self.q_walk)        # ①持久性因子：仅传播，Σ 膨胀
        e = self.fk(q_joints, self.x.drift)         # ②运动学硬约束回写 EE（孪生锚定）
        self.x.e = e
        for zi in z.detections:                     # ③感知因子（遮挡门控：无检测跳过）
            H, r = self.meas_jac(zi, self.x)
            S = H @ self.P @ H.T + zi.R
            nis = r.T @ np.linalg.solve(S, r)
            if nis > self.gate:                     # ④NIS 门：拒污染帧 + m12 事件
                self.events.append(("m12", zi.id, nis))   # → PHM（append-only，A3）
                continue
            K = self.P @ H.T @ np.linalg.inv(S)
            self.x, self.P = self.x + K @ r, (np.eye(len(K)) - K @ H) @ self.P
        if self.consistency_proxy.exceeded():       # ⑤在线失准检测（滑窗 NIS 漂移）
            self.degrade()                          #   自动降级回快照模式（命题 20-iv）
        return self.x, self.P                       # 信念 b_t

# ===== 信息边界·孪生层：SDT 孪生前瞻（模块 P-d；默认 L0）=====
class SdtLookahead:
    LEVELS = {0: "log", 1: "speed", 2: "veto"}

    def on_chunk(self, chunk, belief, level):
        roll = self.twin.rollout(belief, chunk, subsample=2)   # 运动学+几何；熔断 >2ms
        bad = self.hazard(roll)                     # 越界/自碰/臂-物/掉落/接近
        self.log(("twin_hash", hash(roll), bad))    # L0：只记录（双哈希，零干预）
        if not bad or level == 0:
            return None
        if level == 1:
            return {"speed_scale": 0.8}             # L1：经 BPM 限速一档（ctx 写）
        if level == 2 and self.calib.conf(bad) >= self.tau:
            return {"veto": True}                   # L2：CAS 预检输入（无新写者）
        return None                                 # 校准门/E22 未过 ⟹ 永不走 L2

# ===== 信息边界·协议层：PSE 协议状态机（模块 P-p；只读）=====
class PsmTracker:
    ANCHORS = ("handshake", "meta.token", "reset", "obs", "chunk", "f5")

    def on_event(self, ev):                         # O(1) 状态转移
        self.state = self.fsm.transition(self.state, ev)
        self.dt_labels.append((ev.t, self.state))   # 事件级相位标签 → EIE 归因
        self.dist.record(ev.dt)                     # d_t 分布（均值+分位数，F23）

    def probe_budget(self, p0=0.02, p1=0.5, n=5, k=2):
        alpha = binom.sf(k - 1, n, p0)              # ≈0.004（命题 22-i）
        power = binom.sf(k - 1, n, p1)              # ≈0.81
        envelope_ok = self.dist.within(p95_band=1.5 * self.baseline)  # F23 包络
        return {"alpha": alpha, "power": power,
                "budget_ok": self.episodes_free >= n and envelope_ok}

# ===== 主策略（SC2M-7）=====
class SC2M7Policy(SC2M6Policy):
    def get_action(self, obs):
        ctx = self.ctx()
        z = self.ocg.detect(obs)                                  # 感知因子
        belief = self.sbe.update(z, obs.joints, obs.grippers, self.dt)   # ★信念化（默认 off）
        M = self.bev.render(belief.x, belief.P)                   # M_t + Σ 字段（off ⟹ 快照）
        ctx = self.phm.tick(ctx, self.sbe.drain_m12() + self.verifier.drain_events())
        self.psm.on_event(("obs", now()))                         # ★协议状态（只读）
        g = self.sig.update(obs.language, M)
        ctx = plan_front(ctx, g, self.scores[ctx.pid])            # SGP'/BPM'（R5 不变）
        stage, mode, conf = self.verifier(M, obs, ctx)
        if ctx.at_safe_boundary() and self.wbh.pending(ctx):
            ctx.posture = self.wbh.on_safe_boundary(ctx, self.drt.current_instance(ctx))
            chunk = self._posture_chunk(ctx.posture)              # pivot 写入（R6 不变）
        elif mode != "ok" and self._hyst_ok(stage, mode) \
           and ctx.retries[stage] < 2 and ctx.t_rem > 40:
            ctx.retries[stage] += 1
            chunk = self._recovery_chunk(mode, M, obs, ctx,
                        target=self.drt.select_target(ctx, stage,
                                      posture_set=self.wbh.offsets(ctx),
                                      sigma_aware=self.sbe.enabled))    # ★Σ-感知选择
        else:
            chunk = self.vla.act(obs, M, ctx.frontier_token, speed=ctx.speed)
        act = self.sdt.on_chunk(chunk, belief, ctx.sdt_level)     # ★孪生前瞻（默认 L0）
        if act and act.get("speed_scale"):
            ctx.speed *= act["speed_scale"]                       # L1：BPM 入口
        chunk, events = self.pipeline.run(chunk, ctx,
                        sdt_veto=(act or {}).get("veto", False),
                        margin_sigma=belief.P if self.sbe.enabled else None)  # ★概率化 margin
        self.verifier.register(events)
        return self._pack(chunk)                    # metadata 旋钮面由 EIE 握手声明（R6）
```

## 4. 形式化要点（定义 20–22、命题 19–22 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7（安全末位）连续第三轮零重证**：SBE 写 $M_t$/ctx/m12（公理 A3 域）；SDT L1 写 ctx.speed（BPM 入口）、L2 只置否决标志（经既有 CAS 接口，无新写者）；PSE 只读。全链 arm/grip 通道写者集合不变。
- **命题 19（元命题 R7 版）**：$u^0_7$ 下 SC2M-7 ≡ SC2M-6 逐点相等；golden replay hash 抽查（承 R5/R6 抽查门，加 twin hash 记录位）。
- **命题 20（SBE）**：有效更新 $P_{\rm post}\preceq P_{\rm pred}$（Loewner）；NIS 拒污染；CAS 概率化 margin 马氏界覆盖；失准自动降级 ⟹ 最坏不差于 SC2M-6。
- **命题 21（SDT）**：L2 结构安全（只减不增危险动作集）；误否率 $\le\epsilon_{\rm tw}+\epsilon_{\rm cal}$、吞吐损失可先验预估；L0 零风险、L2 校准门前不启用。
- **命题 22（PSE）**：探针精确二项功效（n=5,≥2 ⟹ α≈0.4%、功效≈81%）；事件级归因偏差 $O(\sigma^2 n_{\rm calls})\to O(\Delta t_{\rm PSM})$、排序翻转概率单调下降；F23 包络有界性。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| SBE 滑窗 EKF | $O(d^3)$，$d\approx50$–$60$ ⟹ <0.5ms/帧 @10Hz（稀疏因子图实现更低） |
| SDT rollout | $O((T_a/2)\cdot n_{\rm bodies}\cdot n_{\rm pairs})$ 球/胶囊 broadphase；<2ms/chunk 摊销于 chunk 时长；熔断保护 |
| PSE FSM | O(1)/事件 |
| PHM/DRT/SGP'/BPM'/后置管线 | 承 R5/R6：<1.5ms/chunk 不变（CAS margin 概率化仅增一次 $\lambda_{\max}$ 计算） |
| 运行时总增量 | <0.5ms/chunk 平均（SBE 关闭时近零；SDT L0 只记录） |
| 离线 | NEES 标定 / 校准集构建 / 系统辨识 / FSM stub 测试 / 功效表：不占运行时 |

## 5. 实验设计（E1–E20 承前；新增 E21–E23）

### E21 SBE 一致性与消费增益（本轮第一优先级，先于 E22/E23 因零风险且是地基）
(a) 一致性标定：golden replay 注入三类扰动（遮挡模拟=按计划丢检测帧、标定漂移注入、物体位移注入）→ 测 NIS 分布 vs $\chi^2$、NEES 落界；失准则调 $Q_{\rm walk}/R$ 或降级；(b) 消费增益：注入前后对比 $M_t$ 属性误差（物体/EE 位姿 RMSE）、DRT 误重试率、PHM 提前量/误报率；(c) $\Sigma$ 传播：CAS 概率化 margin vs 固定 margin 的 clean 回退检查；(d) 失准降级演练（触发自动回退的时延与正确性）。判定门：clean 回退 ≤1pp；属性 RMSE ↓≥20% 或 DRT 误重试 ↓≥30%；NEES 落界；降级触发 <2 chunk。不过 → 估计器维持 off（零等价）。

### E22 SDT 信任校准与分级灰度
(a) 校准集构建：golden replay + DRG 仿真（+后续真实回放分批）→ 孪生预测 vs 实际结局事件级对齐；(b) 可靠性曲线 + $\epsilon_{\rm tw}/\epsilon_{\rm cal}$ 估计 + $\tau$ 反解；(c) L1 灰度：限速 A/B（golden replay 成功率 + 吞吐 + $d_t$ 分布）；(d) L2 灰度仅 (b) 过门后；(e) rollout 熔断测试（>2ms 跳过率 <1%）。判定门：误否率 ≤ $\tau$ 且危险捕获率 ≥60% 才 L1→L2；L1 要求 clean ≤1pp 且吞吐不降；不过 → 永驻 L0（只记录，零风险零收益）。

### E23 PSE 协议状态、归因升级与探针功效（与 E18/E19 联动）
(a) run_client stub 全量 FSM 覆盖测试（含 timeout/reconnect/token 失败分支，F15 §5）；(b) 事件级 vs 会话级归因方差对比（同一数据双归因）→ 命题 16 边际规则下旋钮排序一致率；(c) pivot 探针功效分析（n=5,≥2 的 α/功效表）+ 预算记账 + 包络检查（延迟 P95 带宽 ×1.5、动作统计正常性）；(d) 首轮真实评测 F5 显示值校准 FSM。判定门：锚点覆盖 100%；归因方差下降且排序稳定；$n^*\le$ 可用空闲容量。E18 启动时 PSE 并入执行面（探针由 P-26 记账执行）。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体）、E11/E15（AMP 矩阵 + 模糊测试）、E12（LCL 等价门）、E13（SGP 截断）、E14（DRG 训练轨对照，R7 加孪生锚定域中心版）、E16（PHM 校准，+m12 联测）、E17（DRT 多实例，+Σ-感知联测）、E18（WBH 三段验证，探针由 P-26 执行）、E19（EIE 归因，升级事件级+d_t 分布）、E20（OAI 供给对照）、E5（m 事件统计，+m12）。

## 6. 资源预算（第 7 轮增量）

| 项 | 量 |
|---|---|
| SBE（因子图 EKF + 一致性标定 + 消费接线 + 降级门） | 0 GPU；1 人周 |
| SDT（usds 底座接入 + rollout 器 + 校准集 + 分级接线） | 在线 0 GPU；校准 ≤0.5 GPU 天；1–2 人周 |
| PSE（FSM + 归因标签 + 功效/包络记账） | 0 GPU；0.5 人周 |
| 运行时延迟 | 脚手架增量 <0.5ms/chunk 平均（SBE off / SDT L0 时近零）；EIE 目标仍是降 $d_t$ 本身 |

## 7. 创新点状态表（跨轮维护 · 第 7 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化（+reference_link 锚漂移因子） | 深化 | (ε_R,ε_t) 实测 + SBE 漂移因子联调 |
| P-02 | BEV 语义地图（+Σ 协方差字段） | 深化 | 字段接口冻结（resize 回归门依赖承 E19） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → DRG/OAI 数据 → stage-2 GRC |
| P-04 | 3D 一致增广 | 已并入 P-18 训练轨 | E14 |
| P-05 | 评测数据飞轮 | 归并 G5 触发 | §5 条款原文（与 P-23 同门） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot→E18） | 立项 | E18 收编（P-26 执行面） |
| P-08 | VCR（m1–m12, ρ1–ρ9） | 深化 | E5 + m12 统计 |
| P-09 | OCG（+宽度/方位；SBE 感知因子源） | 深化 | 检测栈训练 + E6 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学（+部署面） | 深化 | E7 dry-run + 部署区域 A/B + PSE 重连联动 |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 + E9 |
| P-13 | AGC | 深化 | v0 挖掘 + E10 |
| P-14 | CAS | 深化 | E8（+概率化 margin 联测） |
| P-15 | AMP 动作中间件管线 | 深化 | E15 模糊测试 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化 | E13 + E16 联测 |
| P-18 | DRG 域随机化程序（+孪生锚定） | 深化 | oracle 三件套 + E14（锚定版） |
| P-19 | PHM 在线风险预测（+m12 第 6 消费点） | 深化 | 特征管线 + E16 |
| P-20 | DRT 差异化重试定位（+Σ-感知选择） | 深化 | 实例记忆 + E17 |
| P-21 | WBH 全身微位形（oracle 孪生化升级） | 立项 · 前置门未决 | URDF/仿真 + 语义探针（E18，P-26 执行） |
| P-22 | EIE 吞吐经济学（归因事件级 + d_t 方差旋钮） | 深化（R6 押注→R7 升级） | E19（事件级）+ 跨评测轮重声明 |
| P-23 | OAI 资产分级供给 | 条件立项（G5） | 审计表 + gated 申请 + E20 |
| P-24 | SBE 场景信念估计 | **本轮立项 · 押注** | E21 一致性标定 + 消费接线 |
| P-25 | SDT 孪生前瞻与信任校准 | **本轮立项 · 信任门未决** | usds 底座 + E22 校准（L0 默认） |
| P-26 | PSE 协议状态估计与探针预算 | **本轮条件立项（E18 预算）** | FSM stub 测试 + E23 |

## 8. 风险表（新增 R-V127–R-V129；R-V101–126 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V127 | 孪生-现实域差：SDT 误否（吞吐损失）/漏报（虚假安心）/P-18 域中心失准（本轮单点） | E22 校准门 + 误否率上限 $\tau$ + 运动学级预测（不碰力仿真）+ rollout 预算熔断 + 真实回放分批补校准集 | L0 永驻（只记录零风险）；SBE/P-24 独立于 SDT 保留 |
| R-V128 | SBE 失准传播（信念比快照更差：污染 DRT/PHM/CAS） | NIS 门控拒污染 + NEES 离线标定（E21）+ 在线一致性代理自动降级回快照 + margin 膨胀上限 $\bar m$ | 估计器 off（零等价，命题 19 兜底） |
| R-V129 | 探针被可信度评估判为异常（F23）/探针消耗评测预算 | P-26 包络记账（延迟分布+动作统计正常性）+ 最小激励 + 功效前置（命题 22-i：n=5 即足）+ 预算记账 | 探针不跑（WBH 维持默认关闭，收益 0 风险 0，沉没不变） |
| （承）R-V121–126 | DRG 广度-深度 / PHM 失准 / DRT 误关联 / pivot 语义未知 / EIE 归因误标 / OAI gated 与许可 | 同 R5/R6 门（R-V123 另有 Σ-感知缓解；R-V125 根因由 PSE 事件级归因修复） | 同前零等价关闭点 |
| （承）R-V112 | §5 条款未核实 | G5 统一门（P-05/P-23） | 双轨预备，任一分支可部署 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-24 SBE 场景信念估计**——它是 PHM/DRT/CAS/WBH 四个已有层的共同输入升级（快照→带不确定性的物理一致信念），零模型风险、零通道写入、0 GPU、1 人周、golden replay 可离线验证（NEES），且是 SDT 孪生前瞻与 P-18 孪生锚定 DRG 的地基；失准自动降级保证最坏不差于 SC2M-6（命题 20-iv）。次级押注 **P-26 PSE**（0.5 人周）：事件级归因直接修复 R-V125 根因、给 E18 pivot 探针定价（n=5,≥2 ⟹ α≈0.4%、功效≈81%）、并把 F23 的「正常交互模式」合规约束落成可执行记账——同质化底座下，头部方案既不量化信念也不估计协议，这两格分没人领。

## 10. 来源（检索日期 2026-12-05；F1–F22 承同日第 4–6 轮）

1. https://github.com/unitreerobotics/unibot_submission README §1–§6（raw/main 本轮全文：§6 交互质量与可信度——延迟波动性/动作统计规律/不规则模式警告为本轮新登记；§1/§4/§5 复核：token 双重校验/reset 每 episode/N 连续端口/共享模型并发与状态隔离警告）
2. https://github.com/unitreerobotics/uni_calib README v0.2.1（raw/main 本轮全文：reference_link 字段；G1 eye-to-hand「尚未真机验证」官方自注；G1_D/G1/R1-A7-D/H2-D 手眼链表；TeleImager 依赖）
3. HF API：api/datasets/unitreerobotics/unitree_sim_isaaclab_usds（gated:false、Apache-2.0、imagefolder/3d modality、5582 文件、多构型 URDF 缓存 + RL 策略 checkpoint + assets.zip；根 README 仅 license 行；lastModified 2026-12-03、downloads 3647 与 F21 一致）
4. 承前来源：规则手册 §1–§2.2（feishu）、HF collections、UnifoLM-WLA/WMA 元数据、UNICALIB、unibot_submission API 复核（承 R1–R6）
5. 理论锚点（公开文献）：NIS/NEES 一致性检验（Bar-Shalom）；SE(3) 流形 EKF；滑窗 MAP/因子图（GTSAM 类）；系统辨识；可靠性校准曲线；精确二项检验功效分析；数字孪生综述（Grieves / Tao 等）；马氏界
<!-- ARTIFACT:END -->