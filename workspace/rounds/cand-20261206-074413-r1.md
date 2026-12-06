<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 竞赛策略 / 创新点 / 姿态估计）· session r1 · 第 9 轮

**本轮随机灵感词**：竞赛策略、创新点、姿态估计（任务模板标「第 1 轮」，按状态文件实际进度记为第 9 轮）
**上一轮基础**：SC2M-8 全量继承——SC2M-6 资源三边界（空间/时间/数据）、SC2M-7 信息三边界（统计/符号/记忆）、SC2M-8 动作三边界（载体 MBX-P-27 G6 门 / 语境 SYL-P-28 / 来源 FSM-P-29 上轮押注）、两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层、SGP'/BPM'、免疫-前瞻-恢复三层（DRG/PHM/DRT）、三边界层（WBH/EIE/OAI）、UAD/SGV/CRM、地基 P-01–P-14。**灵感词复用规则**：①「竞赛策略」与 P-11 运营学同族，**不重开运营轴**，增量立为「情报-计分轴」——P-11 扩容 CSP 子模块（计分学映射 / 提交时序 / G7 情报门 / 资源分配先验）；②「创新点」为元词，不立组件，产出**创新空间矩阵 v1**（资源/信息/动作/感知/指令五组边界的开合清单）——结论：感知精度轴是最后一个高价值未开轴，交由词 3 开启；③「姿态估计」新词，**不重开 P-09 检测轴**（P-09 管检测/关联/obb 粗定位），增量轴立为「感知精度轴」——F42 实证官方数据含 rectified 双目 + 腕部 IR×4（位姿伪 GT 原料）+ F41 官方 HF 新增任务同构数据集，立 **P-30 SIX**（**本轮押注**，v0 零训练）。**统一命题：SC2M-6 把资源、SC2M-7 把信息、SC2M-8 把动作的边界变成决策变量；SC2M-9 把感知的精度边界变成决策变量——感知从「检测级定位」升级为「约束化 6D 位姿 + 不确定性 + 观察验证」；并把竞赛情报从被动运营升级为主动策略输入（1pp≈1 名次的边际映射）。**新增组件写通道：SIX 只写 M_t.attributes.pose6d（地图属性），CSP 只写离线先验与运营决策——无新增动作写入者（命题 7 修订版维持，命题 28-iii）。UB-G2 维持封存。

## 0. 赛事核实 v9（2026-12-06 第五遍复核；F1–F39 承 R1–R8，不重复列表）

本轮核实要点：官网榜单第四遍复核无变化；runs 明细 JS 数据端点被 WAF 拦截（G7 门新立）；**官方 HF 于 2026-11-16/20 新增一批任务同构真机数据集（LeRobot v3.0，非 gated）**，其 README 完整披露传感器与动作通道结构——pivot 语义与位姿 GT 原料双证据落地。

| # | 本轮新增/复核事实 | 来源 |
|---|---|---|
| F40 | **榜单第四遍复核（r.jina.ai 通道稳定）**：8 队全量与 R8 完全一致（1 MolmoAct/DexHacker 29.7%/39.0 → 8 gr00t 20.5%/28.1）——**相邻名次间距 0.6–1.4pp（1↔2 差 1.2pp、5↔6 差 0.7pp、6↔7 差 0.2pp）**；details.html?model=X&user=Y 详情页结构首次读取：每队 32 任务各一个评测视频位，**全部为「测试视频占位，后续可替换为真实视频文件」**——官方已建好评测视频公开通道，未来上线即情报面再升级（G7 观察点）；32 任务英文名全清单与 F33 中文清单对齐（Hang the Cup/Disconnect Ethernet/Plug Charger/Conveyor Food Sorting/Syringe Water Transfer…） | r.jina.ai → unibot.unitree.com/leaderboard.html + details.html?model=MolmoAct2&user=DexHacker，检索 2026-12-06 |
| F41 | **官方 HF 新增任务同构真机数据集（11 月中批量上传，全非 gated）**：G1_Dex1_Toolbox_Storage（≈T09 工具箱收纳）、G1_Dex1_Store_Earphones（≈T28 装耳机）、G1_Dex1_Store_The_Badminton_Balls（≈T23 球拍收纳）、G1_Dex1_Fold_Clothes（≈T16 叠毛巾）、G1_Dex1_Sort_The_Pills（≈T14 倒药品）、G1_Dex1_Wash_Cherries、G1_Dex1_Pink_Tool_Storage_Hard、G1_Dex1_Tie_Sandal_Straps、G1_Dex1_Assemble_Stool、G1_Dex1_Take_Out_The_Fan_And_Turn_On、G1_Dex1_Store_Emergency_Kit、G1_Dex1_Stock_Beverages_On_Shelves、G1_Brainco_Make_Sandwich 等——与 32 任务高度同构的公开真机演示数据，人人可得；tags 确认 LeRobot 库格式、size 100K<n<1M | HF api/datasets?author=unitreerobotics + datasets/unitreerobotics/G1_Dex1_Toolbox_Storage，检索 2026-12-06 |
| F42 | **官方数据集传感器/动作结构全披露（G1_Dex1_Toolbox_Storage README，LeRobot v3.0）**：①视觉 = head_stereo_left/right（**raw + rectified 双目**）+ wrist RGB×2 + **wrist IR×4（每腕 2 路红外，infrared_valid 标志位）**；②状态 = arms[7]×2/gripper[1]×2/**lower_body[15]（双腿+腰 yaw-roll-pitch）/legs[6]×2/state_torso[6]（躯干 x-y-z-r-p-y 位姿）/state_d435[6]**/ee_pose_gripper_base 与 _torso[6]×2（双参考系）；③动作 = 同构 + **action_torso[6]（躯干目标位姿）+ action_d435[6] + waist_action_joint[3]**——**pivot[7] 评测端语义与 action_torso[6]（+waist 或 gripper 1 维）高度收敛（G6 证据 ++）**；**rectified 双目 + IR = 离线立体匹配造 6D 位姿伪 GT 的完整原料（P-30 数据侧）** | HF datasets/unitreerobotics/G1_Dex1_Toolbox_Storage/raw/main/README.md，检索 2026-12-06 |
| F43 | **arXiv 新锚点（cs.RO 近月，pose/manipulation 前沿）**：OV-PEAR「Observation-Verified Pose-Scale Estimation and Reconstruction for Unknown Industrial Manipulation」（2610.25840——**观察验证式位姿估计**，P-30 方法锚点）；HumanoidPose「Monocular 3D Pose Estimation for Humanoid Robots」（2611.27181）；VOKE「Visual Object Kinematics Estimator for Dexterous In-Hand Manipulation」（2611.16423）；UA-Depth「Uncertainty-Aware Depth Restoration for Material-Agnostic Manipulation」（2611.01645——**无深度恢复深度**的方法先例）；**Leaning Over to Reach Far-Away Objects（2611.19100——学习策略实现「倾身够远处物体」的全身延伸，P-27 MBX 文献锚点 +）**；Wrist-Camera Video Diffusion as Generalizable Robot Policies（2611.31079——P-06 腕相机轴锚点 +） | arXiv API cat:cs.RO（pose estimation × manipulation，submittedDate 降序），检索 2026-12-06 |
| F44 | **MolmoAct2（榜单 #1 模型）HF 资产确认**：allenai/MolmoAct2（下载 2318）+ MolmoAct2-FAST-Tokenizer（**动作 FAST 离散 token 化**）+ MolmoAct2-Think（思考变体）+ MolmoAct2-BimanualYAM/SO100_101/LIBERO/DROID 微调族——**F38 修正：榜首动作头是离散 token 自回归解码，非扩散/流匹配**；头部 8 队动作头范式至少三种（离散 token / 流匹配 / 世界模型），唯一共同点仍是 **K=1 确定性用法**（B24 强化：范式多样、用法同质） | HF api/models?author=allenai&search=MolmoAct + details 页 model=MolmoAct2，检索 2026-12-06 |
| F45 | **runs 明细数据门（G7 新立）**：runs.html 表格由 JS 动态渲染，r.jina.ai 只得空表头；站点疑似数据端点（api/runs、data/runs.json 等）直连均 HTTP 567（WAF）；details 页只有视频位无分数——**任务×队伍得分矩阵这一竞争情报核心数据暂不可得**；与 G5（手册 §3+ 原文）、G6（pivot 评测端语义）同批向官方申请（runs 是否有公开 API/导出） | curl 直连 unibot.unitree.com/runs.html + 端点探测，检索 2026-12-06 |

（G5/G6 维持：F42 使 G6 证据++但评测端语义仍需探针确认；G7 新立并与 G5/G6 同批申请。FoundationPose（NVlabs，3734★，CVPR 2024 Highlight，最后 push 2026-04）与 MegaPose（RGB-only render-and-compare，381★）作为 P-30 候选栈继续在案。）

## 1. 赛制洞察 v9（洞察 1–22 承 R1–R8；新增）

23. **1pp 成功率 ≈ 1 个名次**：8 队相邻间距 0.6–1.4pp（F40）+ 排序规则成功率优先（F34）⟹ 任一全局 +1pp 的机制改进即可期望换 1 个名次；而插入/对齐类任务在 32 任务中占 ≥10 个（F33），若此类任务因位姿精度断层整体失分，修复它一次即可贡献 10/32 × Δsucc_t 的全局增益——**位姿精度是单点杠杆率最高的机制假设**（与洞察 21「差距在用法层」互证）。
24. **评测视频是官方预告的情报升级**：details 页视频位全部为占位（F40）⟹ 官方已建评测视频公开通道，上线后可逐任务复盘头部失败模式——竞赛策略应预设「视频情报管线」（G7 门的观察点 + 解析预研）。
25. **数据同构公开件是「数据面前人人平等」的补充条款**：F34 承诺的 32 任务全量数据是注册发放，F41 的任务同构数据集则是无门槛公开——对未注册阶段（当前）是唯一真机数据源；其 README 披露的传感器结构（F42）同时是注册后数据的格式预告（双目/IR/torso 通道在评测 obs 中不出现，但训练侧可用）。

## 2. 头部方案画像与瓶颈假设 v9

**画像 v9 = v8 + F44 修正 + F40 榜单确认**：8 队基座系范式三种（MolmoAct2 离散 token 自回归 / WALL-OSS、π0.5、GR00T N1.5 流匹配 / DreamZero 世界模型），动作用法全部 K=1 确定性；承 v8：裸 chunk 执行 + 被动恢复 + 检测框级感知 + pivot 恒零 + 无显式 OOD/验证/跨运行机制。
瓶颈新增：
- **B25 位姿精度断层**：插入/对齐类任务（T01 挂杯/T05 拔网线/T07 相框/T10 插头/T12 开锁/T14 药瓶/T26 插网线/T28 耳机/T29 手机/T30 便签/T32 针管，≥10/32）的成败分界在 mm–cm 级对齐容差；检测框（obb）级定位误差 1–3cm 与 VLA 端到端视觉条件均不保证该精度，且头部无任何显式精位姿组件（画像 v8/v9）——这类任务的成功率上限被感知精度封顶，与 B22/B23/B24 正交（B22 管够不着、B23 管被人打断、B24 管选不出好动作、B25 管对不准）。
（B1–B24 承 R1–R8。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-9）

- **姿态估计（词 3）→ P-30 SIX 约束化 6D 位姿精化层（感知精度边界）**：定义对齐类触发 $\tau(o)\in\mathcal T_{\rm align}$（language 谓词类型）∧ 接近前相位 ⟹ 一次性精化：粗初始化（P-09 obb + 类别级先验位姿库）→ RGB-only render-and-compare 迭代（MegaPose 类）→ **任务级约束降维**（桌面平面/安装面法向/轴对称 → SO(2)×R² 或更低维子流形）→ 观察验证门（渲染-观测一致性 $s_v$，OV-PEAR 锚点，不过门回退 obb 级）。输出 $T_o^{6d}+\Sigma_{6d}$ 写 M_t.attributes.pose6d；消费者：SGV 插入前置谓词、AGC 接触预期、FSM critic 新增位姿不确定度特征、VCR ρ10 成功判定——全部既有消费者，无新增动作写入者。数据侧：F42 rectified 双目 + IR → 离线立体匹配位姿伪 GT（E28 对照集 + v1 轻量回归头训练集）。关闭点 pose6d≡obb 中心 ⟹ 零等价。
- **竞赛策略（词 1）→ P-11 CSP 增量（情报-计分轴）**：①计分学映射：1pp≈1 名次（洞察 23），步骤分比同源（F32）⟹ 不投步骤分专项、全部资源对准成功率；②提交时序：tie-break 提交早者优先（F34）⟹ 每个可用增量尽早提交占位；③G7 情报门：runs 明细矩阵 + 评测视频公开节奏（F40/F45）同批申请；④资源分配先验：任务类别 × 失败可归因性矩阵（E27），指导 DRG/数据/组件优先级。
- **创新点（词 2）→ 创新空间矩阵 v1（元方法产物）**：五组边界开合清单——资源三边界（R6 开）/信息三边界（R7 开）/动作三边界（R8 开）/**感知精度轴（R9 本轮开，P-30）**/指令轴（language 单字符串全程不变，F35；策略侧指令编译已由 SGV 谓词编译覆盖、语言增广已由 P-18 DRG 语言半边覆盖——**登记不开，不重立**）。矩阵确认：感知精度是最后一个高价值未开轴，本轮由「姿态估计」词开启——「创新点」词的方法论价值即在于此（用矩阵系统化找空白，而非随机撞点）。
- **统一命题（SC2M-9）**：SC2M-8 ⊕ 感知精度边界——**SIX 把「对不准」从系统常数变成可修的决策变量**（粗定位 → 约束化精位姿 + 不确定度 + 观察验证），同时 CSP 把「投入哪里」从直觉变成矩阵先验。全部带零等价回退（pose6d≡obb / CSP 情报不消费）；无新增绕过后置管线的写入者（命题 28-iii）。UB-G2 维持封存。

## 3.1 灵感词细化与落地

### 痛点分析 → B25 与感知精度轴的正交映射
头部把「感知」当作检测框常量，而 32 任务的失败模式中有一整类（对齐失败）由框级精度直接决定。SIX 与既有组件正交：P-09 管框、SIX 管框内的 6D；SGV 管谓词、SIX 供谓词的几何精度；FSM 管动作多样性、SIX 供 critic 一个新特征；MBX 管够不着、SIX 管够得着但对不准。四瓶颈（B22–B25）现已各自有组件承接，剩余未承接的失败模式（如流体/动态任务的本质难度）登记为 UB-G2 封存观察项。

### 价值对齐 → 考纲逐项对应
(1) 5 类泛化 ×2（F34）：SIX 主要改善「位置泛化」（目标位姿变化 ⟹ 精位姿需求恒在）与「未见物品」（MegaPose 类 novel-object 设计 + 单参考图模板退路）；(2) 步骤分部分信用（F33）：对齐任务插入前的位姿确认可避免「插歪-拔出-重插」烧 180s；(3) §6 延迟审计（F35）：SIX 事件触发单次 0.5–2s、每回合 ≤2 次（接近前 + 重试后），duty 入 EIE 核算；(4) 单任务测试通道（F34）：E28-b 的合法试验场；(5) tie-break（F34）：CSP 提交时序的直接依据。

### 推理延迟 → 事件触发票据
SIX：接近前相位一次性触发 0.5–2s（render-and-compare ~10–20 次迭代），持物/插入相位不再触发；约束降维使迭代数下降 ~30–50%（SO(2)×R² 比全 6D 少 3 自由度）；常开关键路径（UAD→PHM→VCR→选择 <10ms/tick）零变更；EIE duty +SIX 单次事件项。

## 4. 创新点清单（持续迭代 · 第 9 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-30 SIX 约束化 6D 位姿精化层 SIX：SiX-dof pose refinement（姿态估计）【本轮立项 · 本轮押注】
- **动机**：B25；F33（插入/对齐类 ≥10/32 任务，步骤分满分 100 的部分信用结构下「插歪重试」双重烧分）；F42（rectified 双目 + IR = 位姿伪 GT 原料人人可得但无人用——「用法不平等」第二实例）；F43（OV-PEAR 观察验证位姿估计的直接方法先例、UA-Depth 无深度恢复先例）；洞察 23（1pp≈1 名次，杠杆率最高）。
- **差异**：头部感知止步检测框（画像 v9）；P-09 管框级粗定位、P-30 管框内精位姿——不重开检测轴；约束降维（平面/轴/对称）是任务先验的免费精度增益，通用 zero-shot 6D 文献不做的赛事特化；观察验证门把「位姿估计错误不放大」形式化（OV-PEAR 对齐）。
- **可行性**：高（v0）。MegaPose（RGB-only，381★）成熟开源；32 任务物体集合固定 ⟹ 模板/参考图离线制作；0 训练；v1 可选双目伪 GT 轻量回归头。
- **资源**：v0 0 GPU 训练；1.5–2 人周（模板库 + 接入 + E28）；单卡事件触发推理；v1 +1–2 GPU 天。
- **步骤**：① 32 任务物体模板库（官方数据帧 + 挑战页视频截图 + F41 同构数据集渲染物体制参考图，E28-a）；② 立体伪 GT 管线：F42 rectified 双目 → SGBM + 手眼标定 → 物体位姿伪 GT（E28-c 校准集）；③ MegaPose 接入 + 约束降维改造（E28-b：重投影误差 vs γ/3 门）；④ 观察验证门 $s_v$ 校准（误验率门）；⑤ 消费者接线：SGV 插入前置谓词 / AGC 接触预期 / FSM critic 特征 / VCR ρ10；⑥ duty 入 EIE + §6 延迟对照。
- **风险**：RGB-only 精度不足（透明针管/金属反光电池——约束降维 + 多视角（4 相机）融合 + 伪 GT 微调缓解）；推理延迟触发 §6 注意（事件触发 + 每回合 ≤2 次缓解）；未见物品模板缺失（novel-object 模式 + obb 退路）；位姿错估引导错误接近（观察验证门 + SGV 前置复检兜底）。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-11 竞赛运营学（增量子模块 CSP：Competitive Strategy & intelligence Planning）【扩容】
- **动机**：洞察 23/24/25；F40（名次间距 0.6–1.4pp）；F34（tie-break 提交早者优先）；F45（G7 情报门）。
- **差异**：前轮 P-11 是注册/部署/接口运营；本轮增量为「计分学 × 时序 × 情报 × 资源分配」四件套——把参赛从工程问题升级为策略问题。
- **可行性**：高。纯分析与运营动作，0 GPU。
- **资源**：0.5 人周 + 持续跟踪。
- **步骤**：① 名次边际映射表（当前 8 队间距 → 各机制改进的目标 pp）；② 提交时序策略（增量就绪即提交占位；确认更新提交规则条款——G7 申请内容）；③ G7 三件套申请（runs 数据 API/导出 + 手册 §3+ 原文 + 评测视频公开时间表）；④ E27 任务×失败模式归因矩阵（runs 明细可得后 → 共性瓶颈 × 我方边际成本 → 资源分配先验；不可得时用 F33 任务结构 + B1–B25 先验替代）。
- **风险**：runs 明细长期不可得（先验矩阵退路）；视频情报上线节奏未知（预研解析管线即可）。
- **状态**：扩容（非破坏性）。

### P-01…P-29 承接（关键增量摘录；完整规格见 R8 产物区）
- **P-09 OGC（接口澄清）**：与 P-30 分工固定——P-09 出检测/关联/obb（粗），P-30 消费 obb 出 6D（精）；P-30 观察验证失败 ⟹ 回退 P-09 obb 级（错误不放大）。
- **P-25 SGV（协同 +）**：插入前置谓词新增几何精度消费（pose6d 协方差 $\Sigma_{6d}$ 进入谓词置信度，E28-d 联测）。
- **P-19 PHM / P-29 FSM（协同 +）**：位姿不确定度 $\mathrm{tr}\,\Sigma_{6d}$ 成为 hazard 特征与 FSM critic 新增特征（验证器特征栈 +1）。
- **P-27 MBX（G6 证据 ++）**：F42 的 action_torso[6]/state_torso[6]/waist_action_joint[3] 使 pivot[7] 语义收敛于躯干通道；F43 Leaning Over（2611.19100）为全身延伸提供学习策略文献锚点——E24-a 数据挖掘原料与假设更具体（torso 6-DOF + waist 3-DOF 的通道-效应回归）。
- **P-23 OAI（供给 +）**：F41 任务同构公开数据集入 T1/T2 供给面（未注册阶段的唯一真机源）。
- **P-06（锚点 +）**：F42 确认官方数据含 wrist IR×4——腕部触觉/近距感知的训练侧资产登记（评测端不可用，训练可用）。
- **P-24 UAD / P-26 CRM / P-22 EIE**：规格不变；EIE duty 范围 +SIX 事件项。
- **P-28 SYL / P-29 FSM**：维持 R8 状态（E25/E26 待执行；FSM 上轮押注转「深化待实验」，押注位让渡 P-30——理由：FSM 的增益面是全任务平均 +5pp 量级但依赖 A-F1 校准假设，SIX 的增益面是对齐类任务结构化封顶的解除，机制更确定、验证更快（E28 可离线先行））。
- 其余 P-01–P-08/P-10/P-12–P-18/P-20/P-21 维持。

**修剪记录（第 9 轮）**：无删除；两处接口澄清（P-09/P-30 粗精分工、SGV 谓词精度消费）与三处锚点强化（P-27 torso 证据、P-23 供给、P-06 IR 资产）均为非破坏性修订；P-11 扩容 CSP 子模块（范围扩大非重立）。本轮为「感知精度边界打开」增量轮：一个新组件（SIX）+ 一个运营扩容（CSP）+ 一个元方法产物（创新空间矩阵 v1）。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 26、命题 27–28；定义 1–25 与命题 1–26 承 R1–R8）

### 定义 26（约束化位姿与观察验证）
对齐类任务谓词类型集 $\mathcal T_{\rm align}$（由 language 谓词编译给出：插入/挂载/贴合/对孔）。任务级位姿流形 $\mathcal M_T\subseteq SE(3)$：桌面/安装面平面约束（法向固定 → 姿态降 1 维）+ 轴对称降维（$\theta\to\theta\bmod(2\pi/n)$）+ 对孔类平面内 2 平移 ⟹ 典型 $\dim\mathcal M_T\le3$。精化输出 $T_o^{6d}\in\mathcal M_T$、协方差 $\Sigma_{6d}$（流形上局部参数化）。观察验证：$s_v(T)=\phi(\mathrm{render}(T),\mathrm{obs})\in[0,1]$（渲染-观测特征一致性）；门 $s_v\ge\theta_v$ 通过、否则回退 obb 级 $T_o^{\rm obb}$。

### 命题 27（位姿精度-成功单调界与观察验证不放大）
(i) 设对齐成功 ⟺ 初始接触位姿误差 $\|\varepsilon\|<\gamma$（任务间隙容差），误差分布中心化于估计位姿 ⟹ $P_{\rm succ}=P(\|\varepsilon\|<\gamma)$ 随不确定度 $\sigma$ 严格单调降；SIX 使 $\sigma_{6d}<\sigma_{\rm obb}$ ⟹ $P_{\rm succ}^{\rm SIX}\ge P_{\rm succ}^{\rm obb}$，且增益 $\Delta P$ 在 $\gamma/\sigma\approx1$ 段最大（两侧饱和）——对齐类任务恰好处于该段（框级 $\sigma_{\rm obb}\sim$ cm，$\gamma\sim$ mm–cm）。(ii) 观察验证门：$s_v<\theta_v$ 回退 obb ⟹ $\Pr({\rm 错误精化})\le\Pr(s_v<\theta_v)$ 段的行为 = 原行为 ⟹ 错误不放大（承命题 24-iii 形式）。(iii) 增益上界 = 对齐类任务失败中可归因于位姿误差的占比 $\rho_{\rm pose}$（E28 归因估计）。∎

### 命题 28（CSP 名次边际与写入者封闭）
(i) 总分 $S=\frac1{32}\sum_t s_t$，名次序由 $S$ 决定（F34）⟹ 邻位差 $\Delta S\in[0.2,1.4]$pp（F40）；对机制 $m$ 的全局增益 $\Delta S_m=\frac1{32}\sum_t\Delta s_{t,m}$ ⟹ 攻击「受影响任务数 × 单任务增益」乘积最大的机制——B25 的乘积 = $\rho_{\rm pose}\times$ 10/32 任务 × 对齐类低基线，为当前最高（洞察 23）。(ii) tie-break：等分时提交早者优先（F34）⟹ 增量就绪即提交占位为占优策略（若允许更新提交，G7 条款确认）。(iii) **写入者封闭**：SIX 只写 M_t.attributes（地图属性），CSP 只写离线先验/运营决策——动作写入者仍是主 VLA 与 DRT/恢复发生器且经 CAS 末位，命题 7 修订版（25-iii）维持。(iv) 关闭点 pose6d≡obb 中心 ∧ CSP 情报不消费 ⟹ SC2M-8 逐点相等。∎

### 命题 1–26（承第 1–8 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15 → 25-iii 修订版）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）、模糊测试统计界（P-18）、hazard 折减稳定性（P-19）、多样化重试优势（P-20）、预测止损盈亏平衡、全身微位形（命题 15）、吞吐经济学（命题 16）、供给分层（命题 17）、保形告警（命题 19）、双通道验证（命题 20）、跨运行先验收敛（命题 21）、零等价元命题（R5–R8 版，由命题 26 接力）、pivot 扩展安全性与零等价（命题 23）、礼让盈亏平衡与恢复单调性（命题 24）、best-of-K 单调性与延迟合规（命题 25）、零等价元命题 R8 版（命题 26）。全部维持。

## 6. 本轮最大风险

**一句话**：SIX 的增益押在「RGB-only 位姿精化能把对齐类误差压到 γ/3 以下」这一未实测假设上（A-S1）——透明/反光物体与单帧歧义可能使 E28 重投影门不过（缓解：4 相机融合 + 约束降维 + 双目伪 GT 微调 v1 + $s_v$ 门回退 obb 零等价）；G7 情报门未开使 CSP 的资源分配先验暂时只能用结构先验替代（退路已内置）；G5/G6 门维持未闭合（F42 是证据++但非条款原文）；手册 §3+ 原文申请仍是运营第一动作。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-06）：
   - r.jina.ai → unibot.unitree.com/leaderboard.html（第四遍复核：8 队与 R8 一致；相邻间距 0.6–1.4pp）+ details.html?model=MolmoAct2&user=DexHacker（32 任务视频位全部为占位；任务英文名全清单）
   - curl 直连 unibot.unitree.com/runs.html（JS 空表头）+ 端点探测 api/runs、data/runs.json 等均 HTTP 567（G7 门）
   - HF api/datasets?author=unitreerobotics：11 月新增 G1_Dex1_* 任务同构数据集（Toolbox_Storage/Store_Earphones/Store_The_Badminton_Balls/Fold_Clothes/Sort_The_Pills 等，全非 gated，LeRobot 格式）
   - HF datasets/unitreerobotics/G1_Dex1_Toolbox_Storage/raw/main/README.md：head_stereo raw+rectified、wrist RGB×2 + IR×4、lower_body[15]/legs[6]×2/state_torso[6]/action_torso[6]/waist_action_joint[3]/ee_pose 双参考系（F42）
   - HF api/models?author=allenai&search=MolmoAct：MolmoAct2 + MolmoAct2-FAST-Tokenizer（离散动作 token）+ MolmoAct2-Think + 微调族（F44）
   - arXiv API：OV-PEAR 2610.25840；HumanoidPose 2611.27181；VOKE 2611.16423；UA-Depth 2611.01645；Leaning Over 2611.19100；Wrist-Camera Video Diffusion 2611.31079（F43）
   - GitHub api：NVlabs/FoundationPose（3734★，pushed 2026-04）；megapose6d/megapose6d（381★，pushed 2024-12）——P-30 候选栈现状
2. **承前**：F1–F39 及全部前轮来源（检索日期 2026-12-05 及更早）；F38 修正见 F44、F40 榜单复核、F28/F32 状态不变。
3. **理论锚点**（公开文献）：OV-PEAR（观察验证位姿估计）；MegaPose/FoundationPose（novel-object 6D）；UA-Depth（无深度恢复）；Leaning Over（全身延伸学习策略）；RoboMonkey（test-time 采样验证，P-29 承接锚点）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R9 产物：SC2M-9 = SC2M-8 ⊕ SIX ⊕ CSP（感知精度边界 + 竞赛情报轴）

> **灵感循环**：竞赛策略 / 创新点 / 姿态估计（session r1 · 第 9 轮）
> **算法名称**：SC2M-9（SC2M-8 的感知精度边界打开增量：两条公理化管线、GRC 分层、SGP'/BPM'、PHM/DRT/DRG、WBH/EIE/OAI、UAD/SGV/CRM、动作边界三层 MBX/SYL/FSM 规格不变，叠加——**感知精度边界 SIX**（约束化 6D 位姿精化层：粗初始化 → RGB-only render-and-compare → 任务级约束降维 → 观察验证门，**本轮押注**）+ **竞赛情报轴 CSP**（P-11 增量：1pp≈1 名次计分映射 / tie-break 提交时序 / G7 情报门 / 资源分配先验））
> **核心思想**：SC2M-6/7/8 分别把资源、信息、动作的边界变成决策变量；SC2M-9 把**感知的精度边界**变成决策变量——32 任务中 ≥10 个插入/对齐类任务的成败分界在 mm–cm 级容差，而头部 8 队感知全部止步检测框（画像 v9 + F44：榜首 MolmoAct2 动作头实为 FAST 离散 token 自回归，范式三种、K=1 用法同质）⟹ 对齐类成功率被框级精度封顶。SIX 用「约束降维 + 渲染比对 + 观察验证」在 0 训练预算内解除该封顶（F42 实证官方数据 rectified 双目 + IR×4 = 位姿伪 GT 完整原料——「数据人人平等、差距在用法」的第二实例）；CSP 把「投入哪里」变成矩阵先验（F40：相邻名次间距 0.6–1.4pp ⟹ 1pp≈1 名次）。全部新组件带零等价回退（pose6d≡obb / CSP 不消费，命题 28-iv）；SIX 只写地图属性、CSP 只写离线先验——无新增动作写入者（命题 28-iii）；SIX 事件触发每回合 ≤2 次对齐 §6 延迟审计（F35）。
> **对接赛事**：Unitree UniBot-V1。F1–F39 承 R1–R8；F40–F45 本轮新增（2026-12-06 第五遍复核）：F40 榜单复核 + details 视频占位页、F41 官方 HF 新增任务同构数据集、F42 数据集传感器/动作结构全披露（torso 通道 = G6 证据++；双目+IR = 位姿 GT 原料）、F43 arXiv 姿态/全身新锚点、F44 榜首动作头范式修正、F45 G7 runs 情报门。

> **本轮灵感词落地映射**：
> - 痛点分析 → B25（位姿精度断层）与 B22/B23/B24 正交补全（够不着/被打断/选不好/**对不准**——四失败模式各有组件承接）；创新空间矩阵 v1 确认感知精度轴为最后高价值未开轴
> - 价值对齐 → 对齐类任务 ×5 泛化中「位置/未见物品」两类直接受益；插入前置位姿确认避免「插歪重插」双重烧分；§6 延迟合规（事件触发）；tie-break 时序；单任务测试通道为 E28-b 合法试验场
> - 推理延迟 → 常开关键路径 <10ms/tick 零变更；SIX 事件触发 0.5–2s/次、每回合 ≤2 次（接近前 + 重试后）；约束降维使迭代数降 30–50%；duty 入 EIE

---

## 0. 赛事事实 → 设计决策映射（第 9 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F40 名次间距 0.6–1.4pp + tie-break 提交早优先（F34） | CSP 计分映射：1pp≈1 名次；增量就绪即提交占位；步骤分比同源 ⟹ 零步骤分专项 |
| F40 details 页 32 视频位全占位 | CSP 视频情报管线预研 + G7 观察点（上线即逐任务复盘头部失败模式） |
| F41 官方 HF 任务同构数据集（非 gated） | P-23 OAI 供给 +1（未注册阶段唯一真机源）；SIX 模板参考图来源之一 |
| F42 action_torso[6]/state_torso[6]/waist[3] + rectified 双目 + IR×4 | G6 证据++（pivot 语义收敛躯干通道，E24-a 回归假设具体化）；SIX 数据侧（立体伪 GT 管线）+ P-06 IR 资产登记 |
| F43 OV-PEAR / UA-Depth / Leaning Over | P-30 方法锚点（观察验证 + 无深度恢复）；P-27 文献锚点 + |
| F44 榜首 = FAST 离散 token 自回归 | F38 修正：头部范式三种、K=1 同质 ⟹ B24 强化 + P-29「拼用法不拼范式」定位不变 |
| F45 runs 明细被 WAF 拦 | G7 情报门新立，与 G5/G6 同批申请；E27 先验矩阵退路（用 F33 任务结构 + B1–B25 先验） |

## 1. 系统总览（SC2M-9，仅列增量；其余承 SC2M-8 总览）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次 = 5 类泛化 × 2，单次 ≤180s）──不变
选手服务器增量：
│  [B] 感知闭环 10Hz → M_t ──────┬─ [B+P-09] 检测/关联/obb（粗，不变）
│                                └─ [B'] SIX 精化（事件触发，接近前 + 重试后，≤2 次/回合）：
│                                     obb+类别先验 → RGB render-and-compare → 约束降维(SO(2)×R²)
│                                     → 观察验证门 s_v → 写 M_t.attributes.pose6d(+Σ_6d)  〔R9 新增〕
│  [G] SGV 谓词编译器：+插入前置几何精度消费（Σ_6d 入谓词置信度）                    〔协同〕
│  [Q] FSM critic 特征栈：+位姿不确定度 tr Σ_6d                                     〔协同〕
│  [M] PHM hazard 特征：+Σ_6d                                                       〔协同〕
│  [P-a] CCM→LCM→AGC(+Σ_6d 接触预期)→CAS 末位 ── 写入者封闭不变（命题 28-iii）      〔不变〕
│  离线（不占运行时）：
│  ├─ SIX 离线面：32 任务物体模板库 / 立体伪 GT 管线 / 约束流形库 / E28              〔R9 新增〕
│  └─ CSP 运营面：名次边际映射表 / 提交时序 / G7 三件套申请 / E27 归因矩阵          〔R9 新增〕
│  （MBX/SYL/FSM/CRM/CRM 离线面：R8 规格不变，E24/E25/E26 待执行）
```

## 2. 模块规格

### 模块 P-x（新增）：SIX 约束化 6D 位姿精化层
| 项 | 规格 |
|---|---|
| 触发 | language 谓词类型 ∈ $\mathcal T_{\rm align}$（插入/挂载/贴合/对孔，由 SGV 编译输出）∧ 相位 = 接近前（或 DRT 重试后重触发）；每回合 ≤2 次 |
| 粗初始化 | P-09 obb 中心 + 类别级先验位姿库（32 任务物体固定集合 → 离线模板：F41 同构数据集渲染 + 挑战页视频帧） |
| 精化 | RGB-only render-and-compare（MegaPose 类，10–20 次迭代）；4 相机特征融合；**约束降维**：任务级位姿流形 $\mathcal M_T$（平面法向 + 轴对称 + 对孔 → $\dim\le3$），迭代数降 30–50% |
| 观察验证 | $s_v(T)=\phi(\mathrm{render}(T),\mathrm{obs})$ 一致性门（OV-PEAR 锚点）；$s_v<\theta_v$ ⟹ 回退 obb 级（错误不放大，命题 27-ii） |
| 输出 | $T_o^{6d}\in\mathcal M_T$ + 协方差 $\Sigma_{6d}$ 写 M_t.attributes.pose6d——**只写地图属性** |
| 消费者 | SGV 插入前置谓词（Σ_6d 入置信）/ AGC 接触预期 / FSM critic 特征 +1 / VCR ρ10 成功判定 |
| 数据侧 | F42 rectified 双目 → SGBM 立体匹配 + 手眼标定 → 物体位姿伪 GT（E28-c 校准集；v1 轻量回归头训练集 +1–2 GPU 天） |
| 延迟 | 事件触发单次 0.5–2s；常开路径零变更；duty 入 EIE（§6 合规） |
| 关闭点 | pose6d≡obb 中心 ⟹ SC2M-8 逐点相等 |
| 成本 | v0 0 GPU 训练；1.5–2 人周；单卡推理；v1 +1–2 GPU 天 |

### 模块 P-11 CSP（增量子模块）：竞赛策略与情报
| 项 | 规格 |
|---|---|
| 计分映射 | 名次边际表：ΔS∈[0.2,1.4]pp/位（F40）⟹ 各机制改进折算期望名次（B25 乘积 = ρ_pose × 10/32 × 对齐类低基线，当前最高，命题 28-i） |
| 提交时序 | 增量就绪即提交占位（tie-break 早者优先，F34）；更新提交条款确认入 G7 申请 |
| G7 情报门 | 三件套申请：runs 数据 API/导出 + 手册 §3+ 原文（G5/G6 条款）+ 评测视频公开时间表（challenge_support@unitree.com，F33） |
| E27 归因矩阵 | runs 明细可得后：任务×队伍成功率矩阵 → 共性瓶颈 × 我方边际成本 → DRG/数据/组件优先级先验；不可得时用 F33 结构 + B1–B25 先验替代（0 GPU，0.5–1 天） |
| 关闭点 | CSP 情报不消费 ⟹ 运营回到 R8 状态 |

### 承接模块
A/B/C/F/I/G/M/P-f/P-a/H''/W/Y/T/S/Q：R8 规格零变更；SGV +Σ_6d 置信消费（R9）；AGC +Σ_6d 接触预期（R9）；PHM/FSM critic 特征栈 +1（R9）；OAI 供给 +F41 数据集（R9）；P-06 腕 IR 资产登记（R9）；EIE duty +SIX 事件项（R9）；其余承 R8。

## 3. 伪代码（SIX / CSP 先验 / 主策略增量）

```python
class SixRefiner:                                  # ===== 感知精度边界：模块 P-x =====
    def refine(self, ctx, M, cams):                # 事件触发：接近前 / 重试后，≤2 次/回合
        if ctx.task_type not in ALIGN_TYPES or ctx.pose_refined:
            return M                                   # 关闭点：pose6d≡obb
        manifold = self.constraint_lib[ctx.task_type]  # 平面/轴对称/对孔 → dim≤3
        T0 = self.prior_lib.init(M.target_obb, ctx.obj_class)   # 模板先验粗初始化
        T, r = self.render_compare.refine(T0, cams, manifold, iters=15)  # RGB-only
        s_v = self.verifier.score(self.render(T), cams)          # 观察验证门（OV-PEAR）
        if s_v < THETA_V or r > GAMMA_THIRD:           # 不过门 ⟹ 回退 obb（错误不放大）
            return M
        M.attributes.pose6d = (T, self.cov(r, manifold))         # 只写地图属性
        ctx.pose_refined = True
        return M

class CspPlanner:                                  # ===== 竞赛情报轴：P-11 增量（离线）=====
    def priority_matrix(self, runs_data=None):     # E27；runs 明细 = G7 门，先验退路
        fail = runs_data or self.prior_from_B1_B25()           # F33 结构 + B1–B25 先验
        return rank(attack_gain = tasks_affected * per_task_gain * cost_inv(fail))

class SC2M9Policy(SC2M8Policy):
    def get_action(self, obs):
        ctx = self.uad.tick(self.ctx(), obs)                       # R8：≤3ms/tick
        ctx = self.syl.tick_event(ctx, obs.cams)                   # R8
        M = self.maps[ctx.pid].latest()
        if self._pre_approach(ctx):                                # ★R9：SIX 事件触发
            M = self.six.refine(ctx, M, obs.cams)                  #   pose6d(+Σ) 入地图
        self.pred[ctx.pid] = self.pred[ctx.pid] or self.sgv.compile(obs.language)
        # ……（R8 主链：PHM/MBX/SGV/FSM/DRT/恢复 不变）……
        if self.sgv.insert_precheck(self.pred[ctx.pid], M):        # ★R9：Σ_6d 入前置置信
            chunk = self.vla.act(obs, M, self.sgv.frontier_token(ctx), speed=ctx.speed)
        chunk, events = self.pipeline.run(chunk, ctx)              # CAS 末位不变
        return self._pack(chunk)
```

## 4. 形式化要点（定义 26、命题 27–28 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7 修订版维持**：SIX 只写 M_t.attributes（地图属性层）、CSP 只写离线先验/运营决策——动作写入者仍是主 VLA 与 DRT/恢复发生器且经 CCM→LCM→AGC→CAS 末位；无新增绕行写入者（命题 28-iii）。
- **命题 27（SIX）**：对齐成功 ⟺ ‖ε‖<γ 下 P_succ 随 σ 单调降；σ_6d<σ_obb ⟹ 单调不降；增益在 γ/σ≈1 段最大（对齐类恰在段内）；观察验证门 ⟹ 错误不放大；上界 = ρ_pose 归因占比。
- **命题 28（CSP）**：1pp≈1 名次的边际映射；tie-break ⟹ 就绪即提交占优；机制选择 = 任务数 × 单任务增益 × 成本倒数排序（E27 矩阵）。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| SIX 精化 | 事件触发 0.5–2s/次（≤2 次/回合；约束降维后迭代 10–20 次）；常开路径零变更 |
| SGV/AGC/PHM/FSM 特征消费 | +O(1) 属性读取，<0.1ms |
| CSP | 离线 0 运行时 |
| 承接层 | R8：<10ms/tick 常开不变 |

## 5. 实验设计（E1–E26 承前；新增 E27–E28）

### E27 CSP 归因矩阵与名次映射（0 GPU，0.5–1 天；G7 门内先行）
(a) 名次边际映射表（8 队间距 × 各机制 ΔS 折算）；(b) 归因矩阵：runs 明细可得（G7 开）→ 任务×队伍成功率矩阵 → 每任务失败模式聚类；不可得 → F33 任务结构 + B1–B25 先验替代版；(c) 输出：组件/数据/DRG 优先级先验表，校验「对齐类是共性瓶颈」假设（B25 的矩阵证据）。判定门：先验版矩阵与后续真实数据（G7 开或视频上线）一致性抽查；偏离 → 修订优先级。

### E28 SIX 精度与下游增益（本轮押注实验；离线先行 → 测试通道实测）
(a) 模板库：32 任务物体参考图（F41 同构数据集渲染 + 挑战页视频帧 + 官方数据帧），每物体 ≤10 分钟离线制作；(b) 精度评测：官方数据帧（E28-c 伪 GT 对照）上约束化 render-and-compare 的重投影误差分布 vs 框级基线，目标 **误差中位数 < γ/3**（γ=对齐容差，插头/网线类 ~2–5mm、挂杯/相框类 ~10–20mm）；(c) 立体伪 GT 管线：rectified 双目 SGBM + 手眼标定 → 位姿伪 GT，与人工标注抽查互验；(d) 下游回放：SGV 插入前置判定精度（Σ_6d 条件 vs obb 条件）+ VCR ρ10 成功判定误报率；(e) 观察验证门校准：s_v 误验率门；(f) 延迟与 §6：单次耗时分布 + 重试期 vs 常规期方差对照；(g) 单任务测试通道实测（不计分，F34）：插入类任务 1 个（T26 插网线）端到端 A/B（SIX on/off）。判定门：E28-b 中位误差 < γ/3 且 E28-d 前置判定精度提升 ≥15pp 且 E28-f 方差达标 且 (g) 任务成功率 +≥10pp；不过 → pose6d≡obb 零等价，v1（伪 GT 回归头）作为条件复活路径。

### 承接
E1–E23 承前（E10 +pivot 注入、E18/E24 共享探针、E19 +SIX/SYL/FSM duty、E20 +F41 供给、E21–E23 承 R7）；E24（MBX，G6 证据++后假设具体化：torso[6]+waist[3] 通道-效应回归）；E25（SYL）；E26（FSM）。

## 6. 资源预算（第 9 轮增量）

| 项 | 量 |
|---|---|
| SIX（模板库 + 管线 + 接入 + E28） | v0 0 GPU 训练；1.5–2 人周；单卡事件触发推理；v1 可选 +1–2 GPU 天 |
| CSP（映射表 + 申请 + E27） | 0 GPU；0.5 人周 + 持续跟踪 |
| 运行时延迟增量 | 常开 <10ms/tick 不变；SIX 事件触发 ≤2 次/回合（0.5–2s/次）；EIE duty +SIX |
| 运营四件套（P-11） | 账号 + 全量数据 + 手册 §3+（G5/G6）+ **runs 数据/视频时间表（G7，新增）** 同批邮件（F33） |

## 7. 创新点状态表（跨轮维护 · 第 9 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | uni_calib v0.2.1 参考实现（F30 承） |
| P-02 | BEV 语义地图 | 深化 | +SYL 重锚消费（E25-b） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → 全量数据（F34）→ stage-2 GRC |
| P-04 | 3D 一致增广 | 已并入 P-18 | E14 |
| P-05 | 评测数据飞轮 | 归并 G5 触发 | §3+ 原文申请 |
| P-06 | 腕相机微策略 | 已并入 P-09 · **IR 资产登记（R9）** | wrist IR×4 训练侧用途评估（F42） |
| P-07 | 服务工程 | 立项 | E18/E24 共享探针基建 |
| P-08 | VCR | 深化 | E5 + E22 + **ρ10 消费 Σ_6d（E28-d）** |
| P-09 | OCG | 深化 · **粗精分工固定（R9）** | 检测栈训练 + E6 + P-30 obb 消费接口 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学 + **CSP（R9 扩容）** | 深化 | 四件套邮件（G7 新增）+ E27 矩阵 + 提交时序 |
| P-12 | SIG | 深化 | E9 |
| P-13 | AGC | 深化 | E10 + pivot 监视面（E24-d）+ **Σ_6d 接触预期（R9）** |
| P-14 | CAS | 深化 | E8 |
| P-15 | AMP 动作中间件管线 | 深化 | E15 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化 | E13 + E16 |
| P-18 | DRG 域随机化程序 | 深化 | E14/E15 |
| P-19 | PHM 在线风险预测 | 深化 | E16/E21 + **Σ_6d 特征（R9）** |
| P-20 | DRT 差异化重试定位 | 深化 | E17 + FSM 池（E26） |
| P-21 | WBH 全身微位形 | 立项 · 前置门未决 | E18（与 E24 共享写入器） |
| P-22 | EIE 吞吐×公信力 | 立项 | E19 + **duty +SIX（R9）** |
| P-23 | OAI 资产分级供给 | 条件立项（G5）· 扩容 | +ER-Flow（F37）+ **F41 同构数据集（R9）** |
| P-24 | UAD 统一异常总线 | 深化 | E21；③→SYL 输入 |
| P-25 | SGV 符号成功谓词 | 深化（R7 押注） | E22 + **插入前置几何精度消费（E28-d）** |
| P-26 | CRM 跨运行记忆 | 条件立项（G5） | E23 |
| P-27 | MBX pivot 工作空间扩展 | 立项（G6 门）· **证据++（R9）** | E24-a torso[6]+waist[3] 回归假设 + 探针；Leaning Over 锚点（F43） |
| P-28 | SYL 人因规范层 | 立项 | E25 |
| P-29 | FSM 候选-验证采样源 | 立项 · 深化待实验（R8 押注让渡） | E26 |
| P-30 | **SIX 约束化 6D 位姿精化层** | **本轮立项 · 押注** | E28 + 模板库 + 伪 GT 管线 |

**修剪记录（第 9 轮）**：无删除；P-09/P-30 粗精分工、SGV/AGC/PHM/FSM 的 Σ_6d 消费接线均为非破坏性修订；P-11 扩容 CSP；P-29 押注位让渡 P-30（理由：机制确定性——SIX 解除的是结构化封顶且可离线先行验证，FSM 依赖 A-F1 校准假设）。UB-G2 封存维持。

## 8. 风险表（新增 R-V138–R-V141；R-V101–137 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V138 | SIX：RGB-only 精度不足（透明针管/反光电池/单帧歧义）⟹ E28 门不过 | 4 相机融合 + 约束降维 + s_v 门 + v1 双目伪 GT 回归头 | pose6d≡obb ⟹ SC2M-8 逐点相等（零成本） |
| R-V139 | SIX：位姿错估引导错误接近/插入 | 观察验证门（不过回退）+ SGV 插入前置复检 + AGC 接触预期 + 首次插入低速 | obb 级行为 |
| R-V140 | G7 情报门长期不开 ⟹ E27 用先验替代失真 | 先验矩阵 + 一致性抽查门；视频上线（F40 伏笔）即升级复盘 | 结构先验（B1–B25）维持 |
| R-V141 | SIX 延迟（0.5–2s/次）在重试密集回合被 §6 审计注意 | 每回合 ≤2 次硬上限 + E28-f 方差对照 + duty 核算 | 关闭精化重触发（仅接近前 1 次） |
| （承）R-V133–137 | MBX/SYL/FSM/手册条款风险 | 同 R8 | 同 R8 零等价关闭点 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-30 SIX 约束化 6D 位姿精化层**——本轮三项核实使它从「可能」变「结构性必做」：32 任务中 ≥10 个插入/对齐类的成败分界在 mm–cm 级而头部感知全部止步检测框（F33 + 画像 v9 + F44）、官方数据 rectified 双目 + IR×4 提供了人人可得但无人用的位姿伪 GT 原料（F42，「用法不平等」第二实例）、OV-PEAR/UA-Depth/MegaPose 给出成熟方法栈（F43，v0 零训练）；1pp≈1 名次（F40）下它是对齐类封顶解除的最高杠杆，观察验证门 + obb 回退保证错误不放大（命题 27-ii）、pose6d≡obb 零等价（命题 28-iv）；CSP（E27）为 0 GPU 的同批先行件，P-27 MBX 获 torso 语义实证（F42）后 G6 探针价值上升为次优先。

## 10. 来源（检索日期 2026-12-06；F1–F39 承 R1–R8）

1. r.jina.ai → https://unibot.unitree.com/leaderboard.html（第四遍复核：8 队不变，相邻间距 0.6–1.4pp）+ /details.html?model=MolmoAct2&user=DexHacker（32 任务视频位全占位 + 任务英文名全清单）
2. curl 直连 https://unibot.unitree.com/runs.html（JS 空表头）+ 端点探测（api/runs、data/runs.json 等 → HTTP 567，G7 门）
3. https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Toolbox_Storage/raw/main/README.md（LeRobot v3.0：head_stereo raw+rectified、wrist RGB×2+IR×4、state/action_torso[6]、waist_action_joint[3]、lower_body[15]、ee_pose 双参考系）+ HF api/datasets?author=unitreerobotics（11 月新增 G1_Dex1_* 任务同构族，非 gated）
4. https://huggingface.co/api/models?author=allenai&search=MolmoAct（MolmoAct2 / MolmoAct2-FAST-Tokenizer / MolmoAct2-Think / 微调族——F44 榜首范式修正）
5. arXiv：OV-PEAR 2610.25840（观察验证位姿-尺度估计）；HumanoidPose 2611.27181；VOKE 2611.16423；UA-Depth 2611.01645（材质无关深度恢复）；Leaning Over 2611.19100（倾身够远处物体）；Wrist-Camera Video Diffusion 2611.31079
6. GitHub api：NVlabs/FoundationPose（3734★，CVPR 2024 Highlight，pushed 2026-04）；megapose6d/megapose6d（381★，RGB-only render-and-compare）——P-30 候选栈
7. 承前来源：F1–F39（unibot.unitree.com / 规则手册 feishu / HF collections / unibot_submission @edd0a1c9 / uni_calib / UnifoLM-WLA-1.0-Base / UnifoLM-ER-Flow，检索日期 2026-12-05 及更早）
8. 理论锚点（公开文献）：novel-object 6D pose（MegaPose/FoundationPose）；观察验证估计（OV-PEAR）；无深度恢复（UA-Depth）；test-time 采样验证（RoboMonkey，P-29 承接）
<!-- ARTIFACT:END -->