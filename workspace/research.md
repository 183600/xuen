# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（UniBot-V1 挑战赛 · G1 桌面泛化操作）· 灵感循环轮 3

**本轮随机灵感词**：情感计算、LoRA、可靠性

## 0. 赛事核实与事实更新（检索日期 2026-12-04）

### 0.1 新增事实（编号接轮 2 的 F11-F17）

| # | 事实 | 来源 | 备注 |
|---|---|---|---|
| F18 | **评测桩源码证实：动作校验只有结构级四类**——token（hmac 比对）、键齐全/无多余、shape=(T_a,·)、dtype=float32，**对 pivot（及一切动作键）无任何取值校验**；且 README §5 明言该桩 "validates returned actions with the same checks as the production evaluator" | example/example_env.py 逐行核读 + README §5（raw 抓取） | **关闭轮 2 E4 的一半**：全零/常量 pivot 都不可能被「拒收」；剩余未知只有「生产评测器是否物理执行 pivot」 |
| F19 | `unitreerobotics/unibot-v1-challenge` 聚合数据集为 **gated/私有**（HF API 401；datasets-server 报 "private or gated"）；而 100 个 G1_Dex1_* 公开数据集仍全部可访问（API 200 + datasets-server /info /rows 正常） | HF API + datasets-server 双路实测 | 训练素材以 G1_Dex1 系列为事实基线；聚合版需注册审批——**尽早注册是时间线硬动作** |
| F20 | challenges 页数字卡确认：32 任务 / 32,000 episodes / 169 小时；参赛七步流程（注册→提交模型→预约测试→本地部署 API→评测系统自动连真机→成功率与步骤分自动计算→实时上榜） | unibot.unitree.com/challenges.html 重抓 | F7/F9 维持；「实时反映到排行榜」与 F17 口径一致 |
| F21 | 官网愿景第 2 条明示「实现跨任务、跨物品、**抗干扰**的泛化操作性能」 | unibot.unitree.com 首页重抓 | 干扰鲁棒性是官方明示评测愿景——「人为干扰」泛化场景（轮 1 手册）的正名交叉证据 |
| F22 | openpi（π0/π0-FAST/π0.5）官方支持 **LoRA 微调**：LoRA 路径显存 >22.5GB（单卡 RTX 4090 级），全量微调 >70GB（A100/H100）；底座预训练于 10k+ 小时机器人数据；注意 PyTorch 实现暂不支持 LoRA（仅 JAX 路径） | openpi README（raw 抓取） | IP-B1621 的工程可行性锚点；候选底座不必从零训练 |

### 0.2 战略态势（轮 1/2 结论保持与更新）

榜单本轮重抓仍 Coming Soon（F2/F17 维持）。五瓶颈维持（长尾偏科、步骤分激励、延迟可信度、贫观测无触觉、下身自由度接口盲区）。本轮新增**第六瓶颈：⑥ 干扰鲁棒性是训练数据与评测愿景之间的结构性缺口**——F21 表明官方明确考核「抗干扰」，但 32k 公开演示（F20）全部为干净遥操作、无干扰剧本，全行业 VLA 在该维度均为 OOD；这不是某家的弱点，是所有参赛者的共同盲区，谁先系统性补上谁吃增量。F18 同时退役一个风险（pivot 拒收风险不存在），防守层（IP-B1617）成本收益比进一步改善。

## 1. 修剪记录（本轮：1 处吸收式剪除、3 处合并声明）

- **吸收式剪除**：IP-B1616（人因多样性引擎）作为独立主线终止，整体并入 IP-B1620 的数据翼——它要解决的「数据里没有人因/干扰多样性」只有与运行时响应层配对才有分数意义；
- 合并 1：IP-B1615 机构库的 G_k 实现方式由「每族独立小模型」升级为「共享底座 + LoRA 族适配器」（IP-B1621），语义不变、实现升级；
- 合并 2：IP-B1613（进程内延迟确定性，热路径）与 IP-B1622（进程级可靠性：监督/校准/统计）划界写死，避免职责重叠；
- 合并 3：轮 2 的 gate_mode/安全降级判定阈值（IP-B1618 §2.4）改由 IP-B1622 的共形校准统一供给，不再各自手调。

## 2. 三个灵感词的映射（直觉 → 严格转译）

### 2.1 情感计算 → 「读人不读心」：干扰意图感知与社交响应层（本轮最大增量）

情感计算的可操作内核不是识别情绪标签，而是**从可观测信号推断他人内部状态并做出恰当的社会性响应**。对桌面操作评测，唯一有分数意义的人机交互就是「人为干扰」泛化场景（F21 官方愿景明示「抗干扰」）。转译链完整：评测有人为干扰（轮 1 手册 + F21）→ 训练数据零干扰（F20）→ 所有 VLA 对干扰 OOD、行为不可控（可能继续执行撞人/甩飞/丢物体）→ **外挂一个「感知-冻结-恢复」监督层，把 OOD 失败转化为「暂停后重试」**。三层递进：
1. **感知层**：头显相机（视野最宽）跑轻量手部/人体检测 + 工作空间多边形判定 + 朝被操作物体/机械臂的接近速度与 TTC（time-to-contact）——意图即几何：手在工作空间内、朝目标闭合运动 = 干扰前兆；异步旁路线运行，零关键路径开销；
2. **响应层（FSM）**：NORMAL→ALERT（收缩实际执行步数、提高重推理频率）→FREEZE（保持当前安全位姿；未持物时沿 −z 微撤；停发指令即不与人「抢」）→RESUME（无风险窗口后**用新鲜观测重新推理**，绝不回放陈旧 chunk）；物体被拿走→重规划抓取（目标仍可见）或 PARK 保已得步骤分（与 1618 安全降级对齐）；
3. **校准层**：触发阈值不做手调魔法数，由共形校准（IP-B1622）供给，误触发预算显式化（每回合假触发 ≤0.1 次），灵敏度做成可独立摘除的开关。

### 2.2 LoRA → 「适配器矩阵」：训练经济学 + 机构库实例化 + 实验血统管理

LoRA 的严格转译不是「用 LoRA 训个模型」（常识），而是三个结构性用法：
1. **训练经济学**：F22 表明 LoRA 微调单卡 4090 级可跑（4-12 GPU·h/run），全量微调需 A100/H100 多卡数天——在边际分数成本纪律（IP-B1618）下，单次实验成本压低一个数量级，同一资源预算下 A/B 轮次多一个数量级；
2. **机构库实例化**：IP-B1615 的族构型 G_k 不再是 K 个独立模型，而是「共享底座 + K 个 LoRA 族适配器 + 语言路由器」——显存从 K×模型坍缩为 1×模型 + K×适配器（每个约 1-3% 参数），README §5 方案二（共享后端）成为唯一合理架构；
3. **实验血统管理**：每个候选改动 = 固定底座上的一个 LoRA delta；赢家 merge 进下一版底座，输家丢弃即回滚——CI-10「与基线逐位一致」从测试项变成结构性质。

### 2.3 可靠性 → 三层可靠性工程（官方明示的「可信度」条款，不是洁癖）

README §6 明言组织方记录每步延迟与波动、动作统计规律，「可能随成绩一同公示」；§5 要求 N 端口各自「独立、可靠地完成全部交互」——**可靠性是评分邻近项**。三层转译：
1. **部署可靠性**：进程监督（看门狗/自动重启/健康心跳）、GPU OOM 自愈降档、deadline-guarded inference（强制部分=按期产出合法 chunk；可选部分=模型精细化；超时输出回退 chunk，永不违约）；
2. **校准可靠性**：全方案所有置信阈值（骨架回放 τ_v、路由 margin、干扰恢复、gate_mode）从手调改为 split conformal 校准，给出分布无关的覆盖保证；
3. **统计可靠性**：仿真 A/B 用配对种子、真机小样本用 Wilson 区间、提交配置预注册冻结——榜单样本少，模型选择纪律比模型本身更容易漏分。

### 一句话动机

三个灵感词分别命中：一个所有参赛者共同 OOD、官方明示要考的结构性盲区（干扰响应，全榜单独一份的免费增量）；一个把迭代速度放大一个数量级、并把机构库从愿景变成部署现实的训练经济学（LoRA 适配器矩阵）；一个把 §5/§6 可信度条款从被动接受变成主动工程、并把全方案手调阈值升级为有统计保证的校准门控（可靠性）。

## 3. 新主线直觉与动机

### 3.1 IP-B1620：InterferSense 干扰感知-响应监督层（情感计算）

直觉见 2.1。与 IP-B1616（数据翼）合并：1616 的合成干扰增强同时喂两处——VLA 底座的鲁棒性 delta 微调 + 检测器训练。与 IP-B1618 协同：干扰触发时按 gate_mode 重估完成概率。与 IP-B1619 协同：FREEZE/RESUME 是兜底链上又一种「弃用当前 chunk」路径，共用同一弃用机制。成本 3-5 人日 + 仿真改造，真机时段零消耗（全部 L0-L2 可验）。

### 3.2 IP-B1621：LoRABank 适配器矩阵（LoRA）

直觉见 2.2。它同时兑现三条既有主线：1615 的实现升级、1618 的执行引擎、1619 CI-10 的结构性保障。底座锚点 F22（openpi JAX LoRA 路径）；PyTorch 路径暂不支持 LoRA 的事实决定工程路线（JAX 训练，备选训后导出推理）。

### 3.3 IP-B1622：ReliaCore 生产可靠性 + 共形门控 + 统计协议（可靠性）

直觉见 2.3。产物四件：看门狗 + 故障注入测试套件（CI-11..14）、deadline-guarded 推理包装器、共形校准器（供全方案阈值）、统计纪律协议（配对种子/Wilson/预注册）。

## 4. 风险表（新增主线级）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R-C13 | 干扰检测误触发（FP）在干净场景白丢时间/步骤分 | TTC+工作空间多边形双条件、共形阈值、每回合 FP 预算 ≤0.1、灵敏度独立开关 |
| R-C14 | 「冻结-恢复」恢复成功率 P_resume 只有仿真证据 | E5 参数化干扰谱先行；真机首战遇干扰按失败记账、不追加冒险动作；FP 趋零渐近关闭 |
| R-C15 | LoRA 对双手协调类任务欠拟合（低秩瓶颈） | rank 扫描 {16,32,64}；最重要任务族终局预留一次全量微调预算 |
| R-C16 | LoRA 路由误选族适配器，反而差于通用适配器 | margin < τ 共形门控即回退 G0；τ 由 1622 标定 |
| R-C17 | 适配器热插拔/三路合批引入延迟抖动，触碰 §6 可信度条款 | 族切换限定 episode 边界或改判时；E3 加 3 路并发合批压测；SLO 仪表自动降档 |
| R-C18 | JAX 工程栈（openpi）与自研服务层集成成本 | 提前 1 周 POC；备选：JAX 训练→导出推理（放弃热插拔、保留训练侧收益） |

## 5. 实验设计（增量）

- **E5（新增）干扰仿真谱系**：MuJoCo 桌面注入参数化干扰（伸向物体/推臂/遮挡相机三类 × 速度/时机网格），测 TPR/FPR、with/without 完成率、恢复成功率；导出共形标定集；通过线 d≥0.8、FP≤0.1/回合、配对 CI 下界 Δ>0；
- **E6（新增）LoRA 消融**：rank 扫描 × {G0-only, G0+K 族} ×（小子集）全量 FT 对照；L0 开环一致性 + L2 配对种子 A/B；输出「哪些任务族值得族适配器」清单回填 1615；
- **E7（新增）故障注入套件**：CI-11/12/14 脚本化 + 24h 浸泡（3 端口合成负载、内存泄漏监视、MTTR 统计）；通过线 MTTR<10s、违约 0、适配器确定性逐位一致；
- E0-E3 继承；E4 缩减：拒收半问已由 F18 关闭，仅保留「物理执行与否」观察项。

## 6. 创新点清单状态（持续迭代表）

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1620 InterferSense | F20/F21：官方考抗干扰、数据零干扰、全行业 OOD | 从「祈祷 VLA 稳」到「感知-冻结-恢复」监督层 | 中-高 | 3-5 人日 | ①检测器 ②TTC/FSM ③E5 谱系 ④共形阈值 | R-C13/14 | **新增·主线** |
| IP-B1621 LoRABank | F22：训练经济学+机构库实例化+血统管理 | K 模型 → 1 底座+K 适配器；实验=delta | 高 | 2-3 人日+GPU | ①底座 POC ②数据转换 ③K 族训练 ④热插拔服务 | R-C15/16/17/18 | **新增·主线** |
| IP-B1622 ReliaCore | §5/§6 可信度条款+全方案阈值校准需求 | 手调阈值→共形门控；无监督→看门狗+故障注入 | 高 | 2 人日 | ①看门狗 ②deadline guard ③共形器 ④统计协议 | R-C17 | **新增·主线** |
| IP-B1617 TrunkPivotStack | （继承） | F18 后防守层拒收风险退役，收益比再升 | 高 | 已计 | E4 缩减为执行观察项 | R-C8/9/12 | 维持·主线 |
| IP-B1618 ScoreDecomposition | （继承） | gate_mode 阈值改由 1622 共形供给 | 高 | 已计 | 合并校准 | R-C11 | 深化 |
| IP-B1619 EvalMirror | （继承） | 骨架门控改共形；CI-11..14 入列 | 高 | 已计 | 合并 | R-C10 | 深化 |
| IP-B1613 延迟服务 | （继承） | +deadline guard 热路径部分 | 高 | 已计 | 合并 | R-C4 | 深化 |
| IP-B1614 伪触觉栈 | （继承） | 不变 | 中-高 | 已计 | - | R-C1/2 | 主仓维持 |
| IP-B1615 软机构库 | （继承） | G_k 由 1621 适配器实现 | 中 | 已计 | 实现升级 | R-C3 | 深化 |
| IP-B1616 人因多样性引擎 | 数据无干扰多样性 | 并入 1620 数据翼 | - | 已计 | 作为 1620① 数据源 | R-C5 | **独立线终止（吸收）** |
| IP-B1610 离线因果审计 | （继承） | 不变 | 高 | 已计 | - | - | 保留 |
| PivotExplore | （继承） | 不变 | 低 | 待估 | - | R-C8 | 观察项·关 |

## 7. 来源清单（本轮新增，检索日期 2026-12-04）

1. example/example_env.py 源码：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py （F18）
2. HF API /datasets/unitreerobotics/unibot-v1-challenge（401 gated）+ datasets-server /info 报错（F19）
3. HF API /datasets?author=unitreerobotics&search=G1_Dex1（200，100 个公开；F19 对照面）
4. unibot.unitree.com/challenges.html 重抓（F20）
5. unibot.unitree.com 首页重抓（F21 抗干扰愿景）
6. openpi README：https://raw.githubusercontent.com/Physical-Intelligence/openpi/main/README.md （F22）
7. 轮 1/轮 2 来源全部继承

## 8. 本轮最大风险（一句话）

最大风险：InterferSense 的恢复成功率 P_resume 只有仿真证据——E5 的 d≥0.8/FP≤0.1 通过线若在真机失效，该模块从净收益退化为净噪声，必须靠高精度门控（宁可漏检不可误触发）+ 独立灵敏度开关 + 「FP 趋零渐近关闭」回退路径保底。

## 9. 押注结论（一句话）

当前最值得押注的创新点：**IP-B1620 InterferSense 干扰感知-响应层**——官方愿景明示考核「抗干扰」而 32k 训练数据零干扰、全行业 VLA 结构性 OOD，一个不依赖训练数据、可独立摘除的外挂监督层是全榜单独一份的确定性分数增量（工程仓位维持 1617/1614，迭代引擎交由 1621 LoRABank，门控纪律交由 1622 ReliaCore）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-C3 产物：UB-P-LPS v3（Latency-deterministic Pseudo-haptic Soft-mechanism system + InterferSense / LoRABank / ReliaCore）

> 承接 UB-B16-C2。本轮新增三主线：**IP-B1620 InterferSense**（情感计算的严格转译：干扰感知-响应监督层）、**IP-B1621 LoRABank**（LoRA 适配器矩阵训练/服务策略）、**IP-B1622 ReliaCore**（生产可靠性 + 共形门控 + 统计协议）。**IP-B1616 吸收进 1620 数据翼，独立线终止**（本轮唯一剪除）。事实底座新增 F18-F22（检索日期 2026-12-04）。延迟预算 B≈267ms @ T_a=8 口径继承 v1/v2。

## 0. 事实底座 v3（F18-F22 新增，F1-F17 继承）

| # | 事实 | 来源 | 对设计的影响 |
|---|---|---|---|
| F18 | 评测桩四类结构校验（token hmac / 键齐全 / shape=(T_a,·) / dtype=float32），**无任何取值校验**；README §5：桩与生产评测器 "same checks" | example_env.py 逐行核读 | pivot 常量不可能被拒收；E4 缩减为「是否物理执行」观察项 |
| F19 | unibot-v1-challenge gated（API 401）；100 个 G1_Dex1_* 公开可用（API 200 + datasets-server 正常） | HF API / datasets-server | 训练基线=G1_Dex1 系列；注册审批尽早 |
| F20 | 32 任务 / 32,000 episodes / 169h；七步参赛流程；评分自动计算实时上榜 | challenges.html | 与 F7/F9/F17 一致 |
| F21 | 官方愿景明示「实现跨任务、跨物品、**抗干扰**的泛化操作性能」 | 首页 | InterferSense 的正名依据 |
| F22 | openpi 官方支持 LoRA 微调（JAX 路径）：LoRA >22.5GB 单卡、全量 >70GB；PyTorch 暂不支持 LoRA | openpi README | 1621 工程路线锚点 |

**评测形态→设计约束直译表 v3（增量行）**：

| 评测事实 | 设计约束 | 对应模块 |
|---|---|---|
| F21 官方考核抗干扰 | 必须有显式干扰响应机制，不能指望 VLA 自发鲁棒 | IP-B1620 |
| F20 数据零干扰 | 响应层不可端到端学习 → 感知+规则+共形校准 | IP-B1620 |
| F22 LoRA 单卡可训 | 每个候选改动 = LoRA delta 的实验血统制 | IP-B1621 |
| §5 N 端口各自可靠 | 看门狗+故障注入为提交前置条件 | IP-B1622 |
| §5 N 端口共享后端 | 串行后端必违约（命题 4）→ batch 并发/分片 | 1621+1622 |
| §6 延迟波动可公示 | 延迟 SLO 仪表 + deadline guard | 1613+1622 |

## 1. IP-B1620：InterferSense 干扰感知-响应监督层

### 1.1 感知层（异步旁路线，零关键路径开销）

```
线程 I（CPU，~10Hz，头显左目降采样 240×320）：
  d_hands, kps ← HandDetector(frame)            # 轻量检测器（MediaPipe/YOLO-nano 级）
  p_wrist  ← project(kps.wrist, depth_proxy)    # 复用 1614 立体深度栈反投影到 base 系
  in_ws    ← point_in_workspace_polygon(p_wrist)
  v_hand   ← d(p_wrist)/dt                      # 指数平滑 closing 速度
  target   ← argmin_{o∈{held_obj, arm_ee}} ‖p_wrist − o‖
  TTC      ← ‖p_wrist − target‖ / max(v_closing, ε)
  occ      ← occlusion_ratio(frame, last_scene)  # 相机被遮挡比例
  事件 e = (in_ws, TTC, target, occ) → 共享环形缓冲；FSM 每控制步非阻塞读最新事件
```

### 1.2 响应 FSM（与调度器 / gate_mode 联动）

```
状态转移（每控制步；输入：最新事件 e、任务阶段 phase、gate_mode）：
  NORMAL ──(in_ws ∧ TTC<τ_ttc)──────────────▶ ALERT
  ALERT  ──(TTC<τ_freeze ∨ occ>τ_occ)───────▶ FREEZE
  ALERT  ──(¬in_ws 持续 T_calm)─────────────▶ NORMAL
  FREEZE ──(held ∧ held_obj 从期望位姿消失)──▶ REACQUIRE   # 目标可见 → VLA 全新推理
  FREEZE ──(held_obj 离开工作空间)──────────▶ PARK        # 保已得步骤分（1618 §2.4 对齐）
  FREEZE ──(¬in_ws 持续 T_calm)─────────────▶ RESUME
行为映射：
  NORMAL : 调度器全速执行 chunk
  ALERT  : k_exec ← min(k_exec, ⌈T_a/2⌉)，重推理频率 ×2（提前索取新观测）
  FREEZE : 停发新指令（不与人「抢」）；未持物 → 上一目标位姿 + 沿 −z 撤 δ=2cm；持物 → 保持
  RESUME : 丢弃当前 chunk 残余 → 新鲜 obs 重推理 → 回 NORMAL（绝不回放陈旧 chunk）
  REACQUIRE/PARK : 语言指令语义重估；PARK 输出安全 home 位姿、gripper 保持
```

### 1.3 校准层（阈值全部由 IP-B1622 共形器供给）

τ_ttc、τ_freeze、T_calm 非手调常数：以 E5 仿真谱为标定集，在「每回合误触发 ≤0.1」与「漏检率 ≤α_miss」双约束下共形定标；真机首战回填后重标定。InterferSense 整体为独立开关：关闭时主策略行为与 v2 逐位一致（CI-10 回归口径）。

### 1.4 数据翼（原 IP-B1616，并入本模块）

- VLA 鲁棒性 delta（叠在 1621 通用适配器上）：对 32k 干净 episodes 做帧级增强（随机贴入半透明手/臂遮罩 + 物体位姿抖动）与轨迹级增强（在 approach/transport 段插入 2-5 步「暂停-重试」模式，教 VLA 停住等待是合法行为）；
- 检测器训练：公开手部数据集预训练（100DOH 一类）+ 仿真渲染 G1 视角微调；
- 诚实边界：增强不得引入系统性色彩/几何偏差以致深度与模板匹配链路退化（E1 消融把关）。

**命题 3（InterferSense 期望分不等式）** 设回合内干扰事件概率 q；无监督层开环续行完成率 P_cont；监督层检出率 d、事件级误触发率 f、冻结-恢复后完成率 P_res（≤ 无干扰完成率 P_0）；每事件暂停机会成本 c。则
ΔE = q·[d·(P_res − P_cont) − f·(P_0 − P_res) − c] ≥ 0 ⟺ d·(P_res − P_cont) ≥ f·(P_0 − P_res) + c。
取 P_cont≈0.2P_0（OOD 开环大概率失败）、P_res≈0.7P_0、d≈0.85、f≈0.1、c≈0.05P_0：
左 0.85×0.5P_0 = 0.425P_0 ≥ 右 0.1×0.3P_0 + 0.05P_0 = 0.08P_0，净增益 ≈ 0.35q·P_0。
量级参照：若「人为干扰」桶占综合分 1/5、该桶基线成功率 30%，理论上限 ≈ 桶内 +10pt，折合综合均分 ~2pt 量级。诚实边界：P_cont/P_res 无公开数据，全部依赖 E5 仿真标定与真机首战回填。∎

## 2. IP-B1621：LoRABank 适配器矩阵训练/服务策略

### 2.1 底座与训练配置

```
底座：π0.5（openpi，flow-matching 头，10k+ h 预训练）[F22]
  备选：π0（更快，延迟旋钮）/ GR00T N1.5（其 LoRA 支持待验证后再议）
训练：openpi JAX LoRA 路径（PyTorch 暂不支持 LoRA [F22] → 工程路线定为 JAX 训练）
  rank 扫描 {16, 32, 64}；目标模块 attention qkv/o 先行，MLP 视欠拟合追加
  显存：LoRA >22.5GB → 单卡 4090/A6000 级；单 run ≈ 4-12 GPU·h（全量需 A100/H100×多卡×天）
数据：G1_Dex1 系列 32k episodes → LeRobot 格式 → openpi 管道
  动作侧映射（control_space=joint）：双臂 14 维 + 双 gripper 2 维 = 评测动作目录
  pivot 不进模型（1617 防守层常量负责），不为恒定输出浪费模型容量
```

### 2.2 任务族划分与路由

```
族划分（与 1615 机构库同一分类学，K≈6 预设）：
  G1 单臂抓放 / G2 双臂交接 / G3 插入按压 / G4 倾倒翻转 / G5 布料柔性 / G0 通用（全量数据）
路由器：observation.language → 底座 VLM 文本嵌入（复用，零额外编码器）→ 最近族质心 + margin
  margin < τ_r → 回退 G0；τ_r 共形标定（1622）
训练预算：G0 全量 LoRA 1 次 + 每族 delta 各 1 次 ≈ 7 runs ≈ 3-5 GPU·天（单卡可排期）
```

### 2.3 服务：共享底座 + 适配器热插拔（README §5 方案二的正确打开方式）

```
部署：1×推理后端进程（底座 bf16 常驻）+ N=3 轻量端口（8765-8767）转发
  有界队列 + 按端口状态隔离（1613 CI-8 已有）；三路请求 batch 合批并发（见命题 4）
适配器：K+1 个 LoRA 权重常驻 host 内存，族切换时 H2D 热加载（≈0.2ms，命题 4）
切换频率约束：族在 episode 内不切换（语言指令恒定）；仅 episode 边界或路由改判时发生
显存账：3B 级底座 bf16 ≈ 6-8GB + K=7 适配器 ≈ 0.15-0.25GB/个 + 激活/合批余量
  → 单卡 24GB 可行、48GB 从容（对照方案一：3×模型副本的显存爆炸）
```

**命题 4（共享后端的最坏排队与适配器预算）** N=3 端口共享单后端：最坏三路 get_action 同时到达，若串行执行，队尾延迟 ≈ 3×t_inf ≈ 3×250ms = 750ms > 0.9B（240ms）——**串行后端在 §5 方案二下必然违约**。故后端必须 batch 合批：JAX/XLA 下 batch=3 延迟 ≈ t_inf×(1.1~1.2)，最坏 ≈ 300ms 仍压线，需组合降档旋钮：π0 更小底座 / fp8-int8 量化 / 双后端分片（8765→A，8766-8767→B）。适配器热加载 = 2ρP_b/BW：P_b=3B、ρ=3% → 180MB / 1TB/s ≈ 0.2ms，可忽略；「族切换仅限 episode 边界」规避 §6 波动条款。∎

### 2.4 实验血统管理（模型注册表）

```
registry: base_v0（openpi 官方底座）→ delta_d1, delta_d2, …
  每个 delta = {data_slice, config_hash, rank, eval_report（L0/L2 结果）}
晋升规则：L0 开环一致性 → L2 配对种子 A/B（1622 统计协议）→ 赢家 merge 进 base_v(k+1) 或保留为族适配器
回滚：删除 delta 即回滚；CI-10（关开关=基线逐位一致）由结构保证
纪律：任何「直接改底座权重」的改动必须新开 base_v(k+1) 并重跑全量 CI——禁止无血统热改
```

**改进动机**：把 IP-B1618 的「边际分数成本」从账本变成可执行机制——LoRA 让每个候选改动的实验成本进入「人人做得起」区间，迭代速度而非单次训练质量成为竞争力来源；同时 LoRABank 是 1615 机构库的部署形态、1619 CI-10 的结构保障。

## 3. IP-B1622：ReliaCore 生产可靠性 + 共形门控 + 统计协议

### 3.1 部署可靠性（进程级）

```
supervisor（每端口一个 worker 子进程 + 共享后端进程）：
  心跳：worker 每次 get_action 后 touch health 文件（mtime 即心跳）
  看门狗：mtime 超龄 > 5×B → kill -9 → 重启 worker → 状态目录隔离复验（CI-8）
  后端 OOM 自愈：捕获 CUDA OOM → 重启后端 → 降档（fp8/int8 量化档）→ 仍失败 → 降级方案一（每端口独立进程，显存换稳健）
deadline-guarded inference（不精确计算模式）：
  强制部分：T_inf = 0.85B 硬闹钟；超时 → 输出回退 chunk：
    chunk_fb = 前一 chunk 未执行步的前向外推（EE 匀速 + gripper 保持）或安全微位姿
    永远 shape/dtype 合法、永不违约（CI-12 验证）
  可选部分：模型在窗内完成 → 用模型结果替换回退 chunk 的未执行步
延迟 SLO 仪表：每端口每回合 p50/p99/σ 实时记录；p99 > 0.9B 连续 2 回合 → 告警 + 自动降档
  （§6「延迟与波动可能随成绩公示」的主动对冲）
```

### 3.2 共形门控（全方案统一阈值供给）

```
split conformal（每个门控点独立标定）：
  标定集 D_cal = {(s_j, y_j)}：s=门控分数（场景相似度/路由 margin/TTC 逆），y=成功与否
  τ ← D_cal 中「成功样本」分数的第 ⌈(n+1)(1−α)⌉/n 经验分位点
  保证：交换性假设下 P(y=1 | s ≥ τ) ≥ 1−α（分布无关）
门控点清单：
  ① 骨架回放 τ_v（1619 MVP）            α=0.2
  ② LoRA 路由 margin τ_r（1621）        α=0.2，fallback=G0
  ③ 干扰阈值 τ_ttc/τ_freeze/T_calm（1620） 双约束（FP 预算 ∧ α_miss）
  ④ gate_mode 切换阈值（1618 §2.4）      α=0.3（保守）
诚实边界：交换性在「标定条件 ≠ 评测条件」时被破坏（泛化场景）→ 按条件分桶标定；
  条件缺数据时退化为保守阈值 + 人工复核；CI-13 校验留出集覆盖不达标禁止上线。
```

**命题 5（共形覆盖）** 交换性假设下，split conformal 阈值 τ 使新样本（s≥τ）的期望覆盖率 ≥ 1−α（τ 取成功分数的 (n+1)(1−α)/n 经验分位点，标准 split conformal 论证）。∎

### 3.3 统计可靠性协议

```
① 仿真 A/B：配对种子（同 scene/干扰/初始位姿种子对比两配置）→ 方差缩减；
   报告配对差均值 ± 95% CI；「均值高 2pt 但 CI 跨零」不晋级
② 真机小样本：Wilson 95% 区间；<10 episodes/任务时只做方向性判断、不做晋级决策
③ 预注册：每次提交配置 hash 冻结（metadata+模型版本+开关组合），防事后挑配置
④ 记分口径：内部成功率先行（F17 权重未知），步骤分同步记录为次级指标
```

### 3.4 CI 扩展（CI-11..14，接 v2 的 CI-1..10）

```
CI-11 故障注入-进程：episode 中途 kill -9 worker → MTTR <10s、重启后该端口继续可服务、跨端口零泄漏
CI-12 故障注入-延迟：注入 2×T_inf 推理停顿 → 回退 chunk 过校验、零超时违约、恢复后正常
CI-13 共形校准报告：留出集经验覆盖 ≥ 1−α−ε（ε=0.05），不达标禁止该门控上线
CI-14 适配器确定性：同一 obs + 同一适配器，热加载前后输出逐位一致
```

## 4. 集成：UnibotPolicyWrapper v3（增量部分）

```python
class UnibotPolicy:
    # v2 全部保留：PIVOT_CONST / trunk(FK 补偿) / ci(CI-1..10) / fallback(骨架回放)
    def __init__(self):
        ...
        self.interferon = InterferSense(cfg="conformal_1620.json")      # 1620：异步感知线程 + FSM
        self.router     = LoRARouter(adapters="lorabank_v1/",
                                     tau="conformal_1621.json")          # 1621：margin 共形门控
        self.guard      = DeadlineGuard(T_inf=0.85*B, fb=self._fb_chunk) # 1622：CI-12

    def get_action(self, obs):
        ev   = self.interferon.latest()                      # 非阻塞读最新干扰事件
        st   = self.stacks.get(obs, trunk=self.trunk.feed(
                              obs.get("observation.state.lower_body")))
        mode = self.interferon.mode(ev, self.gate_mode)      # NORMAL/ALERT/FREEZE/RESUME/PARK
        if mode == "FREEZE": return self.interferon.freeze_chunk(obs, self.T_a)
        if mode == "PARK":   return self.interferon.park_chunk(obs, self.T_a)
        k, margin = self.router.route(obs["observation.language"])   # margin<τ → G0
        chunk = self.guard.run(                              # deadline-guarded（命题 4 合批后端）
            lambda: self.backend.infer(obs, k, st.scalars))
        if mode == "ALERT":  self.sched.shrink()             # 实际执行步数减半 + 提前重查
        chunk = self.mech.shape(chunk, k, st)
        out   = self._wrap_actions(chunk)
        out["action.pivot"] = np.tile(self.PIVOT_CONST, (self.T_a, 1))  # F11/F13/F18
        self.ci.assert_actions(out, obs)                     # CI-1..10（1622 扩至 14）
        self.interferon.post_step(out, st)                   # 喂 FSM 下一帧事件
        return out
```

## 5. 复杂度/延迟预算增量（B≈267ms @ T_a=8）

| 新增模块 | 耗时 | 备注 |
|---|---|---|
| 干扰感知线程 | 0（异步旁路） | CPU ~10Hz、240×320；只与 FSM 交换事件 |
| FSM 判定 | <0.1ms | 标量阈值比较 |
| LoRA 路由 | ~1-2ms | 复用底座 VLM 文本嵌入 + 余弦 |
| 适配器热加载 | ~0.2ms/次 | 仅 episode 边界或改判时（命题 4） |
| batch 合批（3 路） | 单次推理 +10-20% | 最坏同时到达的保障（命题 4）；E3 实测校准 |
| deadline guard | ≈0 | 闹钟+分支；超时才走回退路径 |
| 共形门控 | <0.1ms | 查表比较 |

p99 目标维持 <240ms；新增最大不确定项 = batch=3 合批的实际推理延迟，E3 新增 3 路并发合批压测。其余行继承 v2 §6。

## 6. 风险表 v3

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-C1..C12 | （继承 v2 全表） | 不变 | 不变 |
| R-C13 | 干扰误触发白丢分 | TTC+多边形双条件、共形阈值、FP 预算、独立灵敏度开关 | 关闭=纯 VLA（模块可独立摘除） |
| R-C14 | P_resume 仿真外推失真 | 高精度门控（宁漏检不误触）、真机首战回填重标定 | FP→0 渐近关闭 |
| R-C15 | LoRA 欠拟合双手协调 | rank 扫描；终局预留 1 次全量微调（A100 租用） | 全量底座 |
| R-C16 | 路由误选族适配器 | margin 共形门控 + fallback G0 | 恒 G0 |
| R-C17 | 热插拔/合批延迟抖动 | episode 边界切换；E3 3 路合批压测；SLO 仪表自动降档 | fp8 量化档 / 分片后端 / 方案一 |
| R-C18 | JAX 栈集成成本 | 提前 1 周 POC | JAX 训→导出推理（保训练收益弃热插拔） |

## 7. 实验设计 v3（E5/E6/E7 新增，E0-E4 继承/缩减）

- **E5 干扰仿真谱系**：MuJoCo 桌面 + 参数化干扰臂（3 类干扰 {伸向物体, 推臂, 遮挡相机} × 速度 {0.3,0.6,1.0} m/s × 时机 {approach,grasp,transport,place}）；指标：TPR/FPR、with/without 完成率（配对种子 CI）、恢复成功率；导出 1620/1622 共形标定集；通过线：d≥0.8、FP≤0.1/回合、配对 CI 下界 Δ>0；
- **E6 LoRA 消融**：{rank 16/32/64} × {G0-only, G0+K 族} ×（小子集）全量 FT 对照；L0 开环一致性 + L2 配对种子 A/B；输出「哪些任务族值得族适配器」清单回填 1615；
- **E7 故障注入**：CI-11/12/14 脚本化 + 24h 浸泡（3 端口合成负载、内存泄漏监视、MTTR 统计）；通过线：MTTR<10s、违约 0、适配器确定性逐位一致；
- **E3 扩展**：3 路并发合批压测（在原 N=3 并发压测上加 batch 语义）；
- **E4 缩减**：拒收半问已由 F18 关闭；仅保留「生产评测器是否物理执行 pivot」观察项（真机首战常量-vs-全零单回合对照不变）。

## 8. 创新点清单状态 v3

| 点 | 实现要点 | 证据依赖 | 状态 |
|---|---|---|---|
| IP-B1620 InterferSense | 异步检测线程+TTC+FSM+共形阈值；数据翼=合成干扰增强（1616 并入） | F20/F21；E5 | **新增·主线** |
| IP-B1621 LoRABank | openpi JAX LoRA；K+1 适配器；热插拔；实验=delta 血统制 | F22；E6 | **新增·主线** |
| IP-B1622 ReliaCore | 看门狗+deadline guard+共形器+统计协议；CI-11..14 | §5/§6；E7 | **新增·主线** |
| IP-B1617 TrunkPivotStack | 常量+FK 补偿（v2 已定） | F11/F13/F15/F18 | 维持（R-C9 拒收半问退役） |
| IP-B1618 ScoreDecomposition | 阈值由 1622 共形供给 | F9/F17 | 深化 |
| IP-B1619 EvalMirror | 骨架门控改共形 | F7/F8 | 深化 |
| IP-B1613 延迟服务 | +deadline guard 热路径 | F4/F6 | 深化 |
| IP-B1614 伪触觉栈 | 不变（主仓） | - | 主仓维持 |
| IP-B1615 软机构库 | G_k=1621 族适配器 | - | 深化（实现升级） |
| IP-B1616 人因多样性 | 并入 1620 数据翼 | - | **独立线终止（吸收）** |
| IP-B1610 离线因果审计 | 不变 | - | 保留 |
| PivotExplore | 不变 | - | 观察项·关 |

## 9. 来源清单 v3（本轮新增均检索于 2026-12-04）

1. example_env.py：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py （F18）
2. HF API /datasets/unitreerobotics/unibot-v1-challenge（401 gated）+ datasets-server 报错（F19）
3. HF API /datasets?author=unitreerobotics&search=G1_Dex1（100 个公开，F19 对照面）
4. challenges.html（F20）：https://unibot.unitree.com/challenges.html
5. 首页（F21 抗干扰愿景）：https://unibot.unitree.com/
6. openpi README（F22）：https://raw.githubusercontent.com/Physical-Intelligence/openpi/main/README.md
7. 轮 1/轮 2 来源全部继承（官网/challenges/飞书手册/HF datasets-server/Page 1954/RAFT-Stereo 等）

## 10. 本轮最大风险（一句话）

最大风险：InterferSense 的恢复成功率 P_resume 只有仿真证据——E5 的 d≥0.8/FP≤0.1 通过线若在真机失效，模块退化为噪声源，因此其上线开关必须独立于主策略、灵敏度可调、并预设「FP 趋零渐近关闭」的回退路径。

## 11. 押注结论（一句话）

当前最值得押注的创新点：**IP-B1620 InterferSense**——官方愿景明示「抗干扰」而 32k 训练数据零干扰、全行业 VLA 结构性 OOD，一个可独立摘除的外挂感知-冻结-恢复层是当前唯一不依赖训练资源、纯靠公开材料交叉推理得出的确定性分数增量（工程仓位维持 1617/1614，迭代引擎 = 1621 LoRABank，门控纪律 = 1622 ReliaCore）。
<!-- ARTIFACT:END -->