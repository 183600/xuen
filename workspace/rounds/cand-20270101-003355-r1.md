# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 4 轮（灵感词：竞赛策略 / 低成本方案 / 移动底盘）

> 检索日期：2027-01-01（下列来源均于当日核验）。本轮承接 D^4RTC（第 3 轮）与 VCDFC（第 2 轮），但按灵感词要求做一次**战略转向：从「堆能力」转向「每单位成本换多少期望分」**。本轮叠加层命名 **SLIM-MB**（Strategy–Latency–Integrity–Maximization on a Mobile-Base decomposition）——**不推翻前层，而是修剪 + 重排优先级 + 换低成本实现**。

## 0. 本轮检索核实的关键事实（含来源与日期）

1. 官网首页确认：UniBot-V1 挑战赛 = 32 项真实桌面任务（抓取/放置/双手协调）、单模型多任务通才评测、真机统一评测。[https://unibot.unitree.com（index.html），2027-01-01]
2. 挑战赛页确认：数据规模 **32000 episodes / 169 小时 / 32 任务**；每任务有「**得分点（满分 100）**」与独立「步骤分」→ **部分分赛制**；参赛流程：注册→提交模型→预约时段→评测系统自动连接你的 API 服务上真机→自动计分上实时榜单。[https://unibot.unitree.com/challenges.html，2027-01-01]
3. **排行榜与运行记录页均为「Coming Soon」**——公开榜单截至 2027-01-01 尚未上线；「榜首成功率不足 30%」来自用户简报（推测为赛事方内测信息），公开渠道暂无法核实，按工作假设采纳（量级与 VLA 在 32 任务×5 泛化场景的已知表现一致）。[https://unibot.unitree.com/leaderboard.html 与 /runs.html，2027-01-01]
4. GitHub 提交模板确认接口细节：control_space 为 joint/ee 二选一；obs 含 4 路相机（480×640 RGB）+ 双臂关节(7×2) + EE 位姿 base 系(6×2) + 夹爪(1×2) + **lower_body(15)** + 语言指令；动作含共享的 left/right_gripper(1×2) 与 **action.pivot[7]（下身/枢转目标）**；action_chunk_size 支持分块执行；部署需暴露 **N 个连续端口（8765 起，N≈3）**，要求并发处理与 per-port 状态隔离；**每步响应延迟及其方差、返回动作的统计规律会被记录，用于结果可信度评估并可能随结果展示（README §6）**。[https://github.com/unitreerobotics/unibot_submission README + example_policy.py，2027-01-01]
5. HuggingFace 集合确认 **32 个任务数据集全部公开**：unitreerobotics/G1_Dex1_<Task>（HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine），每任务约 1k episodes（970–1.53k），LeRobot v3.0，30fps，AV1，4 相机（头部双目 L/R + 双腕）；**观测/动作直接提供 EE 位姿的 torso 系坐标（left/right_ee_pose_gripper_torso）、state_torso、waist、base_command[4]=(vx,vy,angle_z,height)、pivot[7]**；Dex1 夹爪单通道 5.5(开)→0.0(合)。[https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 及 G1_Dex1_HangCup 卡片，2027-01-01]
6. 宇树自研模型开源可作低成本基座：**UnifoLM-VLA-Base**（VLA，2D/3D 空间语义增强，单策略完成 12 类复杂操作；CC BY-NC-SA 4.0）与 **UnifoLM-WMA-0-Base/Dual**（世界模型：交互式仿真器生成合成数据 + 世界模型预测增强策略决策；含开源代码库）。[https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base、https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base，2027-01-01]

（规则手册为飞书文档，需 JS/登录，脚本不可得——注册后补齐；不阻塞本轮分析。已核实用户所指即 unibot.unitree.com 赛事，无其他 UniBot 歧义。）

## 1. 思考过程（三个灵感词的碰撞）

### 1.1 「竞赛策略」→ 得分函数重构：从 P(success) 到 E[Score]

**直觉**：前三轮都在回答「怎么让机器人更会做」，没回答「怎么在计分规则下多拿分」。挑战赛页明示每任务 100 分制得分点 + 步骤分独立成列 → 部分分赛制。榜首 <30% 的世界里，胜负手不是把成功率推高 5 个点，而是把「灾难性失败」换成「部分分」。

**形式化**：任务 t 有得分点集 S_t，点 s 分值 w_s。随机化场景下：
$$E[\text{Score}(\pi)] = \sum_t \sum_{s \in S_t} w_s \cdot P_\pi(\text{达成 } s), \quad \text{s.t. } \mathrm{Var}(\text{latency}) \le \sigma^2_{max},\ P(\text{动作违例}) \le \varepsilon_{max}$$
优化目标由 $\max P(\text{全成功})$ 改为 $\max E[\text{Score}]$。三条策略级推论：
- **P1 消灭「0 分回合」**：空转/卡死是纯损失；失败后重试的边际成本为负（每个动作时段都有机会保住已达成步骤的分）。
- **P2 方差是敌人**：对「稳定平庸」的期望分梯度大于「偶发高光」——一切设计先保下限。
- **P3 前置步骤是乘性因子**：接近/预抓取等高分密度低难度步骤必须 ~100% 可靠，它是后续所有分的乘子。

### 1.2 「低成本方案」→ 修剪前层：官方数据 + 官方基座 + 世界模型增强

**直觉**：D^4RTC 计划自建 10k 对抗示范 + IASN + HRT——在官方放出全量 32×1k 数据、宇树开源自家 VLA 与世界模型的现实下，这属于重复造轮子且成本错配。169h 官方数据已覆盖全部 32 任务的专家演示。

**修剪决定**（对第 3 轮清单）：
- 自建 10k 对抗数据集 → **删除**，改为「官方数据 + WMA-0 世界模型合成干扰 rollout」（成本降约一个数量级）
- IASN 演示方案抽取/压缩 → **冻结**（接口上无直接得分面）
- HRT 三级实时调度 → **降维合并**入 N2「可信度工程」：比赛要的不是自适应算力调度，是**恒定低延迟 + 动作良构**
- VCDFC 混合力位控/碰撞投影 → **保留并简化**为动作护栏（关节限幅、夹爪时序守卫、NaN/突变拦截）

**低成本主路线**：LeRobot v3.0 官方数据（32 任务）→ UnifoLM-VLA-Base（或 π0 级开源 VLA）LoRA 微调 → WMA-0 世界模型合成「干扰物/未见物/背景变化」增强数据 → 蒸馏小动作头保延迟。预算：单机 8×A100（或 4090）级、约 2 周出第一版可提交模型。

### 1.3 「移动底盘」→ 意外发现：接口与数据都为「底盘/腰部分解」留了后门

**直觉**：G1 是人形而非轮式底盘，桌面任务的「移动」该作何解？核对接口发现：提交动作表有共享的 **action.pivot[7]**；数据集动作表有 **base_command[4]** 与 **pivot[7]**，且 EE 位姿**同时给 base 系与 torso 系两套坐标**——官方把「全身控制」拆成「底盘/腰 + 双臂」的直接证据。

**关键洞察（本轮最大杠杆）**：不训练 15+7+7+1+1 维的整身 VLA，做**分解**：
- $\pi_{arm}$：在 **torso 系**学双臂技能（数据已给 torso 系 EE 轨迹）→ 对底盘位姿不变，天然抗「机器人站位偏移」这一泛化维度；
- $\pi_{base}$：**事件触发**的低频腰部/枢转重定位模块，仅在可达性裕度不足时发 action.pivot，平时输出保持指令；
- 收益：臂技能在不同站位重复出现 → torso 系下天然对齐，数据利用率更高；pivot 只占时间轴 ~5%，模型容量花在刀刃上；「人为干扰」场景下底盘不动 = 干扰面更小。

**形式化**：$a_t = (a^{arm}_t, a^{pivot}_t)$，触发器：
$$\text{Trigger}(q_t) = \mathbb{1}\left[\min_k \|T^{torso}_{ee,k}(q_t) - W^{torso}_k\| > \delta_{reach}\right]$$
（任一末端离躯干系工作空间中心裕度不足时才重定位。）评测 obs 只提供 base 系 EE 与 lower_body(15)，torso 系量需由 lower_body 经近似 FK 恢复，或以「随机站位偏移增广」兜底（见产物区 N1 步骤/风险）。

### 1.4 「竞赛策略」×接口：可信度是明牌得分维度

README §6 明文：每步响应延迟与方差、返回动作统计规律会被记录并「可能随结果一并展示」，建议保持延迟稳定、动作良构。前三轮完全没覆盖该维度，而它是**零训练成本**的得分面（详见产物区 N2）。

## 2. 本轮结论

SLIM-MB 层 = 「期望分重构 + torso/底盘分解 + 可信度工程 + 低成本基座」四件事。优先级：**N2（可信度）> N1（分解）> N3（步分行为）> N4（基座路线）**——N1/N2 是零训练成本的纯工程/数据红利，先锁下限分，再谈成功率上限。持续创新点清单（v4，含新增/深化/修剪状态）见产物区。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 4 轮：创新点清单 v4（SLIM-MB：竞赛策略 × 低成本方案 × 移动底盘）

> 检索日期 2027-01-01，所有来源当日核验。来源：[官网](https://unibot.unitree.com) · [挑战赛页](https://unibot.unitree.com/challenges.html) · [提交模板 GitHub](https://github.com/unitreerobotics/unibot_submission) · [数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [UnifoLM-VLA-Base](https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base) · [UnifoLM-WMA-0-Base](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base)。承接 VCDFC/D^4RTC；本轮以「修剪 + 重排」为主。

## 0. 创新点清单（持续迭代；状态：NEW / DEEPEN / PRUNE）

### N1（NEW · 本轮押注之一）Torso 系动作分解 + 事件触发底盘重定位
- **动机**：提交接口动作表含共享 `action.pivot[7]`（下身/枢转目标），官方数据集动作含 `base_command[4]=(vx,vy,angle_z,height)`、`pivot[7]`，且 EE 位姿同时提供 base 系与 torso 系两套坐标 → 官方数据/接口结构本身就支持「腰/枢转 + 双臂」分解；整身 15+7+7+1+1 维联合 VLA 的维度灾难是 <30% 成功率的结构性原因之一。
- **与现有方案差异**：头部方案大概率端到端学全身动作；本方案把 15 维下身从 VLA 动作空间剥离，臂技能在 torso 系学成「站位不变量」，底盘/腰降为事件触发的低频重定位模块。
- **技术可行性**：纯数据变换 + 控制层工程；官方 LeRobot 数据含全部所需字段（torso 系 EE、state_torso、waist、lower_body）；无新数据采集。
- **所需资源**：开发 CPU 级；数据变换 1 张 GPU 即可；推理不增延迟（pivot 常态为保持值）。
- **落地步骤**：① 从 32 任务数据抽取 torso 系 EE/臂轨迹，重训 VLA 动作头（或对 base 系训练做「随机站位偏移增广」兜底）② 实现可达性触发器与 pivot 保持指令（评测 obs 仅给 base 系 EE + lower_body，torso 系量用近似 FK 从 lower_body 恢复）③ example_env 桩（run_client）验证 ④ 首次真机测验证「不退化」。
- **风险**：评测器对 pivot 恒为保持值的接受度未知（需首测确认）；若真机站位与演示差异大，π_base 需真正学会移位（预留脚本式预设站位 → RL 双实现）。

### N2（NEW · 本轮押注之二）可信度工程：恒定延迟服务 + 动作护栏
- **动机**：README §6 明文记录每步响应延迟及方差、动作统计规律并计入结果可信度、可能随结果展示 → **明牌得分维度，且纯工程零训练**；前三轮未覆盖。
- **差异**：头部方案重模型轻工程；N2 用 chunk 摊销（T_a=8，模型调用频率 1/8）、CUDA Graph/torch.compile 固定步时、无 GC 抖动、动作 NaN/限幅/夹爪时序守卫；将 VCDFC 的碰撞/力控护栏吸收为轻量「正则化中间件」。
- **技术可行性**：websockets+msgpack 参考实现已给桩（run_server/run_client）；延迟稳定化是成熟工程。
- **所需资源**：无额外算力；N 端口部署按 README Approach 2「1 模型实例共享后端 + 并发队列 + per-port 状态隔离」实现。
- **落地步骤**：① run_client 基线测延迟分布 ② 服务端恒定节奏化（预取观测、流水线化、超时返回上帧动作×衰减 0.98——良构平稳、绝不返回异常）③ 护栏中间件（只拦统计离群，不重写正常动作）④ 3 端口并发压测。
- **风险**：过度正则可能削动作峰值性能 → 护栏仅拦离群；共享后端并发阻塞 → 按端口分桶队列 + 超时降级。

### N3（NEW）步分最大化行为策略（永不空转 / 时间盒 / 恢复）
- **动机**：每任务「得分点（满分 100）」+ 步骤分独立计列；E[Score] 重构下，「失败回合」的分差主要在放弃式空转。
- **差异**：头部方案优化成功率；N3 优化部分分：接近/预抓取做保守高可靠版本；抓取失败（腕部相机目标确认缺失×3 帧）立即注入回退子目标重试而非停止；episode 时间盒内持续尝试。
- **技术可行性**：轻量规则层叠加在 VLA 输出之上（腕部相机局部确认 + 夹爪 5.5→0.0 时序守卫 + 重试预算 2 次）。
- **所需资源**：零训练；需注册后爬取挑战页全 32 任务的得分点结构做校准。
- **落地步骤**：① 评测桩上统计各任务得分点 ② 实现重试/时间盒规则层 ③ 首测校准计分规则。
- **风险**：评测器对「重复尝试」的计分规则未知（如步分是否按首达计）→ 首测校准后再定重试策略强度。

### N4（NEW）低成本基座路线：官方数据 + UnifoLM-VLA-Base LoRA + WMA-0 世界模型增强
- **动机**：官方全量 32×~1k episodes（169h、LeRobot v3.0、AV1、30fps、4 相机）已公开；宇树自家 VLA（单策略 12 类操作）与世界模型（交互式仿真器合成数据 + 策略增强）开源 → 起点不是零。
- **差异**：不自采数据、不预训练；把 D^4RTC 的「对抗数据集」需求转嫁给 WMA-0 世界模型 rollout（干扰物插入/背景变化/未见物形变合成）。
- **技术可行性**：LeRobot v3.0 标准管道；LoRA 微调 8B 级 VLM 底座单机可行；WMA-0 有开源代码库（github.com/unitreerobotics/unifolm-world-model-action）。
- **所需资源**：约 8×A100 × 1–2 周（LoRA + 蒸馏小动作头保 5–10Hz 级延迟）；存储约 300GB（32 任务合计，单任务 8.8GB 量级）。
- **落地步骤**：① 数据管道（LeRobot→训练格式，含 N1 torso 系变换）② LoRA SFT ③ 混入 WMA-0 合成干扰数据再训 ④ 蒸馏/量化保延迟 ⑤ 提交首版锁先发排名（榜单未上线 = 早期提交锁定基线排名的窗口）。
- **风险**：UnifoLM 权重许可 CC BY-NC-SA 4.0（非商业；赛事用途需注册时书面确认，备选 π0/OpenVLA 系基座）；WMA-0 合成数据的 sim-to-real 裂缝 → 按 ≤20% 比例混入。

### N5（DEEPEN，继承自 VCDFC/D^4RTC）动作护栏层
- 动机/差异：把原「混合力位控 + 碰撞投影」压缩为推理侧轻量约束：关节限幅、双臂最小间距、夹爪时序守卫（数据集约定 open=5.5→close=0.0）。
- 资源/可行性：并入 N2 中间件实现，零训练。
- 风险：约束过紧导致抓不住 → 按任务族分组标定阈值。

### N6（DEEPEN，继承并重组）五泛化场景对策映射
- 位置泛化 → N1 torso 系不变量天然覆盖；干扰物/背景 → N4 世界模型合成增强；未见物品 → VLM 底座开放词汇能力；人为干扰 → 「腕部相机局部 servo + chunk 短暂冻结（干扰期不闭合夹爪）」。

### PRUNE（本轮移出主路线，冻结备查）
- IASN 演示方案抽取/压缩（第 3 轮）：无直接得分面，冻结。
- HRT 分层实时调度（第 3 轮）：降维并入 N2 恒定延迟服务。
- 自建 10k 对抗示范数据集（第 3 轮）：删除，由官方 169h 数据 + WMA-0 合成替代。

## 1. 部署拓扑（N 端口，README Approach 2）

```
评测器 ──8765/8766/8767──> [轻量端口进程 ×N]（每端口独立 obs 历史环形缓冲 / reset 状态隔离）
                                   │ 并发队列（按端口分桶）
                                   ▼
                        [共享推理后端 ×1]（VLA-LoRA，CUDA Graph，恒定节奏）
                                   │
                        [动作护栏中间件]（限幅 / NaN / 夹爪守卫 / pivot 保持）
```
- 决策：N=3 时若显存可容 2 份模型则「2+1」折中，否则全共享 + 批处理，保证单步 P99 < Δt；README 明示端口数必须与机器人数 N 完全一致。
- 状态隔离：每端口独立维护 obs_delta_indices 历史与 reset 钩子，严禁跨端口共享。

## 2. 核心伪代码：SLIM Policy 服务主循环

```
输入：obs_t（4 路相机、双臂关节、EE base 系、夹爪、lower_body、语言 Q）
输出：动作 chunk（T_a=8）：{left/right_gripper, pivot, arms|ee}

# 恒定节奏（N2）：每 8 个控制步调用一次模型
每 8 步执行：
  x_t ← Normalize(obs) ∪ FK_torso(lower_body)     # N1：恢复 torso 系量
  chunk ← VLA_LoRA(x_t, Q)                         # 只输出 双臂+夹爪
  for k in 0..7:
      a_arm ← Guard(chunk[k])                      # N2/N5：限幅/NaN/双臂间距/夹爪时序
      if ReachMargin(torso_ee_k) < δ_reach:        # N1 事件触发（低频）
          a_pivot ← π_base(q_lower, margin)        # 腰/枢转重定位（脚本或 RL）
      else:
          a_pivot ← HOLD                           # 冻结枢转（常态）
      yield a_arm ∪ a_pivot
异常分支：
  推理超时 → 返回上帧动作 × 衰减 0.98（良构、平稳，N3 不空转）
  腕相机目标确认缺失 ×3 帧 → 注入回退子目标，重试预算 2 次（N3）
  重复失败超预算 → 退回「接近—悬停—再尝试」保守子程序
```

## 3. 实验设计（本地先行，真机最小化）

| 实验 | 内容 | 判据 |
|---|---|---|
| E1 接口基线 | ExamplePolicy + run_client 全流程双终端 | token 校验逐步通过、无 ACTION REJECTED、记录延迟分布 |
| E2 torso 系消融 | base 系 vs torso 系动作空间，同数据同预算 | 验证集动作误差；「站位平移 5cm 重放」鲁棒性对比 |
| E3 护栏影响 | 开/关 N2+N5 护栏 | 成功率下降 ≤1pt、动作统计离群率显著下降 |
| E4 数据增强 | 官方数据 vs +WMA-0 合成干扰（≤20% 混入） | 未见物/干扰物场景模拟成功率 |
| E5 部署压测 | 3 端口并发 30min | P99 延迟达标、无跨端口状态串扰 |
| 首次真机 | N4 ② 步最小可提交模型 | 校准 N1 pivot 接受度、N3 计分规则、语言指令分布 |

## 4. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| pivot 保持值不被评测接受 / 真机需真实移位 | 首测 | 双实现预留：脚本式预设站位 → RL 重定位 |
| 公开榜单未上线，<30% 假设有偏 | 持续 | 每轮重查 leaderboard/runs 页并更新清单 |
| 规则手册未读全（飞书需登录） | 注册后 | 立即核对计分规则、端口 N、时段、指令分布 |
| 许可合规（CC BY-NC-SA 非商业） | 采用官方基座 | 赛事用途注册时书面确认；备选 π0/OpenVLA 系 |
| 共享后端并发阻塞 | E5 压测 | 端口分桶队列 + 超时降级返回 |

## 5. 本轮最大风险

**在公开榜单与规则手册均不可核验的窗口期，N1/N3 的两个关键假设（评测器对 pivot 的处理、步分计分规则）只能靠首测校准；若首测机会有限，必须把「最小可提交模型 + 一次真机校准」置于一切优化之前，避免在未验证假设上堆叠完整技术栈。**

**一句话押注：最值得押注的创新点是 N2 可信度工程——唯一「明牌计分、零训练成本、立刻可做」的维度，与榜首 <30% 的成功率格局正交：先稳住下限分，再谈成功率上限。**
<!-- ARTIFACT:END -->