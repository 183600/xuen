# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 5 轮（灵感词：地形适应 / 少样本学习 / 消融实验）

> 检索日期：2027-01-01，全部来源当日复核（与第 4 轮同日，事实层稳定，增量见 §0.7–0.9）。用户提示模板写「第 1 轮」，按状态文件连续轮次处理：本轮为第 5 轮，承接 SLIM-MB（第 4 轮），**不推翻、只叠加 + 修剪**。本轮叠加层命名 **SOfA**（**So**ft-base compensation × **F**ew-shot in-context **A**daptation × **A**blation-probe governance）。已再次确认用户所指即 unibot.unitree.com 赛事，无其他 UniBot 歧义。

## 0. 本轮检索核实的关键事实（含来源与日期）

1. 官网首页/挑战赛页复核：32 项真实桌面任务（抓取/放置/双手协调）、单模型多任务通才评测；数据规模 **32000 episodes / 169h**；每任务「**得分点（满分 100）**」+ 步骤分独立计列；流程 = 注册→提交模型→预约时段→评测系统自动连接你的 API 服务上真机→自动计分上实时榜单。[https://unibot.unitree.com（index.html）与 /challenges.html，2027-01-01]
2. 排行榜页与运行记录页复核：**仍为「Coming Soon」**——公开榜单截至 2027-01-01 未上线；「榜首 <30%」仍按用户简报的工作假设采纳（公开渠道不可核实）。[https://unibot.unitree.com/leaderboard.html、/runs.html，2027-01-01]
3. 提交模板 README 全文复核：control_space **joint/ee 互斥**；obs 仅含 4 路相机（480×640）+ 双臂关节(7×2) + **EE base 系(6×2)** + 夹爪(1×2) + lower_body(15) + language（**评测 obs 不含 torso 系 EE、不含 state_torso**）；动作含共享 gripper(1×2) + **pivot[7]** + 所选空间双臂键；N 个连续端口（8765 起，N 另行公布，Approach 2 共享后端须并发 + 状态隔离）；§6 明文：逐步延迟及其方差、返回动作统计规律被记录、计入结果可信度、**可能随结果一并展示**。[https://github.com/unitreerobotics/unibot_submission README，2027-01-01]
4. 数据集卡片复核（G1_Dex1_HangCup 为样本）：LeRobot v3.0、30fps、AV1、4 相机（头部双目 L/R + 双腕）、单任务 8.8GB / 约 19.5 万帧 / 约 1k episodes；**lower_body(15) = 双腿(hip×3, knee, ankle×2)×2 + 腰(yaw, roll, pitch)**；**pivot[7] = (vx, vy, angle_z, pivot_3..5, height)**；base_command[4]=(vx,vy,angle_z,height)；**obs 与 action 均同时提供 base 系与 torso 系两套 EE** + state_torso(6) + **recomputed_ee_valid 标志**；Dex1 夹爪 5.5(开)→0.0(合)。[https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup；32 任务集合 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 当日复核，每任务 969–1.53k episodes，2027-01-01]
5. UnifoLM-VLA-Base 复核：单策略完成 12 类复杂操作；**卡片正文明确 CC BY-NC-SA 4.0**。[https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base，2027-01-01]
6. UnifoLM-WMA-0-Base 复核：世界模型两大功能 = (a) 交互式仿真器合成数据；(b) **Policy Enhancement——与动作头连接、通过预测未来交互过程优化决策（即官方支持推理期前瞻）**；代码库存在（HTTP 200）。[https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base、https://github.com/unitreerobotics/unifolm-world-model-action，2027-01-01]
7. **本轮新发现①（许可矛盾）**：WMA-0-Base 页面许可徽章显示 **apache-2.0**，但卡片正文写 **CC BY-NC-SA 4.0**——官方表述自相矛盾，采用官方基座前必须书面确认（已更新风险表）。
8. **本轮新发现②（可观测性线索）**：`recomputed_ee_valid` 字段暗示官方 EE 位姿是重算/标定产物 → base/torso 双系一致性可在数据上直接审计（N7a 的落点）。
9. 检索渠道说明：DuckDuckGo/Bing 通用搜索在本环境返回空（脚本受限），公开新闻渠道未获增量信息；以上事实全部来自官方一手页面；规则手册（飞书）仍需注册后读取，不阻塞分析。

## 1. 思考过程（三个灵感词的碰撞）

### 1.1 「地形适应」→ 重释：桌面人形操作里，真正的「地形」是机器人自己

**直觉**：桌面任务没有崎岖地形，但 legged 领域的地形适应方法论（扰动观测、支撑面变化下的不变量、移位后的镇定过渡）恰好对应三个被所有头部方案忽视的失败源：
- **软基座**：双臂的「基座」是可动、柔性、受负载扰动的躯干+腿。插拔（PlugCharger / PlugInEthernet / DisconnectEthernet）、双手负载转移（FoldTowel / SyringeWaterTransfer / PourOutMedicine）、放置对准（StackBowls / ArrangePlates / PaperCupStacking / PlacePhotoFrame）都会让 base 系 EE 相对真实躯干位姿漂移——**「地面」在动**。堆叠任务 1–2mm 的系统偏差就足以毁掉第二只杯子的放置。
- **支撑面/站位变化**：评测机位、站位偏移、场地地面软硬差异——N1 的 torso 系不变量已覆盖「静态站位」，本轮补「pivot 移位后的振荡镇定」这一动态缺口。
- **可观测性审计优先**：数据集同时给 base/torso 双系 EE + recomputed_ee_valid → 可直接量化「晃动」是否可观测、量级多大。**用消融思维先做廉价证伪再决定投入**（N7a → N7b/N7c 的 go/no-go 闸门）。

**关键技术判断**：若审计发现双系 EE 残差 ≈ 0（纯运动学重算、无柔性信息），则评测期同样不可观测 → 转向 **N7c chunk 重锚定**：以每步新观测做闭环阻尼修正，吸收「模型开环误差 × 躯干漂移 × 机器个体差异」的复合偏差。这是地形适应「反馈镇定」思想在操作里的等价物——legged 机器人靠足底反馈在未知地形上镇定，我们靠 EE 观测反馈在「漂移的基座」上镇定。control_space=ee 时动作本身就是目标位姿，修正零模型改动。

### 1.2 「少样本学习」→ 评测期不能训练，但 k 条演示可以做「非参数外挂」

**直觉**：5 类泛化场景（位置/干扰物/背景/未见物/人为干扰）本质是 few-shot 泛化考题，而官方公开的 3.2 万条演示就是现成的「支持集（support set）」。评测期权重冻结，但**检索是推理不是训练**：
- **R2P（Retrieval-to-Parameters，检索→执行参数）**：以指令+首帧嵌入检索 top-k 演示，提取**低维执行参数**（夹爪闭合宽度 w_c、闭合时刻偏移 τ_g、接近高度 Δz、预抓取偏移、重试预算），按当前检测物体位姿重定向到 torso 系，只覆盖参数、不覆盖轨迹——不与策略对抗，失败模式温和。「未见物」由开放词汇检测映射到最近 seen 类别再取参数：检索解决「见过类似物体怎么办」，VLM 底座解决「完全没见过怎么办」，两者正交。
- **会话内在线标定（k≈1–5 的元学习）**：评测开始后最初几个 episode 的观测是免费信息：夹爪实际闭合 stall 宽度、腕相机外参偏差、延迟画像——在线更新每端口标定向量。这是「k=1 的地形适应」：把机器个体差异当作需要 few-shot 适应的「地形」。
- 与 N4 的 WMA-0 合成互补：合成数据在训练期解决分布覆盖，检索在推理期解决实例级对齐。

### 1.3 「消融实验」→ 从论文仪式升级为「实验预算治理」

**直觉**：评测名额稀缺、规则手册未读全、三个关键假设（pivot 保持值接受度 / 步分计分规则 / 晃动量级）全部未验证——消融不是论文收尾动作，而是**赛前的主要信息获取手段**：
- **本地因子化消融流水线**：在 example_env 桩 + 数据回放 + WMA-0 rollout 上跑预注册 2^k 因子矩阵，先在本地杀掉伪创新，再花真机名额。
- **校准型提交（N9）**：第一次真机提交设计成信息最大化实验——多数任务跑全配置保排名，少数任务按因子矩阵切开关；obs 的 language 指令即任务身份，逐任务切换配置技术上可行（合规性注册后核对）。
- **清单治理**：每个创新点必须写明 kill-metric（什么消融结果会导致删掉它）——用消融纪律修剪清单本身，防止灵感循环只增不减。

### 1.4 三词交叉产物

- 地形 × 少样本 = **会话内标定**（k=1 的在线地形适应）；
- 消融 × 少样本 = E7（检索参数是否优于全局均值参数，一次 A/B 定生死）；
- 地形 × 消融 = **E6 晃动可观测性审计**（N7 的立项闸门）；
- 三者共同指向一个执行顺序：**先证伪、再提交、后堆能力**——这正是第 4 轮「最小可提交模型 + 一次真机校准优先」的形式化升级。

## 2. 本轮结论

SOfA 层 = 「软基座补偿（N7：审计→镇定→重锚定）+ 少样本非参数外挂（N8：R2P + 会话标定）+ 消融治理（N9：校准型提交 + kill-metric）」，叠加在 SLIM-MB 之上。优先级重排：**N9（执行顺序元规则）> N2（可信度地板）> N1 + N7c（分解 + 重锚定）> N8（R2P/标定）> N3 > N4 > N7b > N5/N6**。一句话押注见产物区结尾。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 5 轮：创新点清单 v5（SOfA：软基座 × 少样本 × 消融治理）

> 检索日期 2027-01-01，来源同想法区 §0，全部当日核验：[官网](https://unibot.unitree.com) · [挑战赛页](https://unibot.unitree.com/challenges.html) · [提交模板](https://github.com/unitreerobotics/unibot_submission) · [数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [G1_Dex1_HangCup 卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) · [UnifoLM-VLA-Base](https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base) · [UnifoLM-WMA-0-Base](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base)。承接第 4 轮 SLIM-MB（v4 清单）；本轮以「叠加 N7/N8/N9 + kill-metric 治理」为主，冻结项维持冻结。

## 0. 创新点清单（持续迭代；状态：NEW / DEEPEN / KEEP / PRUNE）

### N1（DEEPEN）Torso 系动作分解 + 事件触发底盘重定位
- 继承 v4 全部内容（torso 系不变量、事件触发式 pivot、近似 FK 恢复）。本轮深化两点：
  ① **control_space 定为 `ee`**（README 允许 joint/ee 二选一）：动作即 base 系 EE 目标位姿，为 N7c 重锚定提供可直接修正的动作形态，也为 R2P 的 torso 系重定向提供自然接口；
  ② **kill-metric**：E2 站位平移 5cm 重放中 torso 系动作误差无优势 → 降级为「随机站位偏移增广」兜底。
- 风险不变：pivot 保持值接受度需首测（N9 假设 H2）。

### N2（DEEPEN，仍为地板）可信度工程：恒定延迟 + 动作良构
- 继承 v4（chunk 摊销 T_a=8、CUDA Graph 固定步时、超时返回上帧动作×0.98、护栏中间件、Approach 2 端口分桶队列）。
- 本轮新增论据：**恒定延迟是消融可比性的前提**——延迟不稳定会让 A/B 读数混杂执行时间差异，N9 因子矩阵必须跑在 N2 之上。

### N3（DEEPEN）步分最大化行为策略（永不空转 / 时间盒 / 恢复）
- 继承 v4（保守接近、腕相机确认×3 帧失败即注入回退子目标、重试预算）。
- 本轮深化：R2P（N8）为重试逻辑提供**按物体类别的参数化**——小件（电池/试管）与易倾倒物（药水/水杯）的重试阈值、闭合速度、回退子目标不同，由检索参数区别对待。

### N4（DEEPEN）低成本基座路线：官方数据 + UnifoLM-VLA-Base LoRA + WMA-0 增强
- 继承 v4（LeRobot v3.0 管道 → LoRA SFT → WMA-0 合成干扰数据 ≤20% 混入 → 蒸馏小动作头保延迟 → 首版锁先发）。
- 本轮新增：训练语料做**指令复述增广**（同任务 3–5 种说法模板），对冲评测指令措辞漂移（few-shot 精神，成本≈0）。
- 许可更新：VLA-Base 正文确认 CC BY-NC-SA 4.0；**WMA-0-Base 徽章 apache-2.0 与正文 CC BY-NC-SA 4.0 矛盾** → 注册时书面确认，备选 π0 / OpenVLA 系。

### N5 / N6（KEEP）动作护栏层 / 五泛化场景对策映射
- 不变（N5 并入 N2 中间件；N6 的场景映射保持）。N6 一处更新：人为干扰场景追加「**重锚定冻结窗口**」——干扰瞬间暂停 N7c 闭环修正（防止把外部推扰「修正」进动作），干扰消退后恢复。

### N7（NEW · 地形适应）软基座补偿三层：审计 → 镇定 → 重锚定
- **动机**：双臂的基座（躯干+腿）是柔性可动结构；插拔/负载转移/放置类任务中 base 系 EE 相对真实躯干位姿漂移；堆叠/插拔精度是 <30% 成功率的主要失分面之一。legged 地形适应方法论（扰动观测、移位镇定、反馈镇定）直接移植。
- **与现有方案差异**：头部方案把整身当刚体端到端学；本方案显式处理「基座非刚性」，且先审计再立项。
- **N7a 审计（先做，≈0.5 天，CPU）**：在 32 任务数据上计算 $T_{base\leftarrow torso} = \mathrm{EE}_{base} \circ \mathrm{EE}_{torso}^{-1}$ 的残差分布及其与 lower_body 速度/夹爪负载的相关性；若残差≈0（纯运动学重算）→ N7b 降级，N7c 照做（漂移在评测期来自机器个体/控制器差异，反馈修正仍有效）。
- **N7b settle guard**：pivot 重定位后监视 lower_body 速度，超阈值期间冻结臂 chunk，防振荡期抓取。
- **N7c chunk 重锚定（主推）**：每控制步 $a_t \leftarrow a_t + K\cdot\Pi_{\varepsilon}(\mathrm{EE}^{cmd}_{k} - \mathrm{EE}^{meas}_{t})$（仅平移分量；$K\in[0, 0.3]$ 阻尼、ε 限幅 5mm、单侧），吸收开环模型误差与躯干漂移；EE 空间下零模型改动。
- **kill-metric**：E8 消融中重锚定使动作误差/成功率代理恶化 → 删。
- **风险**：修正与策略意图冲突产生震荡 → K 随误差自适应衰减 + 单侧限幅；干扰场景需冻结窗口（见 N6）。

### N8（NEW · 少样本学习；**本轮押注**）检索增强执行参数 R2P + 会话内在线标定
- **动机**：评测期不能训练，但官方 3.2 万条演示是现成支持集；<30% 格局下丢分大项是「未见物/位置泛化」——R2P 用「见过类似物体」的低维执行先验直接补这块；会话内标定用 k≈1–5 episodes 对冲评测机个体差异（夹爪 stall 宽度、腕相机外参、延迟画像）。
- **与现有方案差异**：头部方案把一切烧进权重；本方案权重冻结、参数热插拔。检索只输出**低维执行参数**（不覆盖轨迹，不与策略对抗）：闭合宽度 $w_c$、闭合时刻偏移 $\tau_g$、接近高度 $\Delta z$、预抓取偏移、重试预算；参数融合 $\theta_{exec} = \sum_j \mathrm{softmax}(sim(q, d_j)/\tau)\,\theta(d_j)$，$\theta(d_j)$ 从演示 $d_j$ 的夹爪/EE 轨迹统计提取；「未见物」经开放词汇检测映射到最近 seen 类别；会话标定 $w_c^{(m+1)} = \lambda w_c^{(m)} + (1-\lambda)\,\mathrm{stall}(\mathrm{ep}_m)$（λ≈0.7，抓取成功帧触发）。
- **技术可行性**：FAISS + SigLIP/DINOv2 索引 32k episodes（首帧+指令嵌入）构建一次（单 GPU 数小时）；查询 <20ms（每 reset 一次，零稳态延迟负担）；参数提取为数据统计脚本；会话标定为标量 EMA。
- **kill-metric**：E7 中 R2P 参数在 held-out 扰动验证集上不优于全局均值参数 → 删，退回 N5 全局阈值。
- **风险**：开放词汇检测错配 → 置信度加权、低置信回退全局值；「检索改行为」合规性 → 同一模型权重仅推理配置，注册后核对。

### N9（NEW · 消融实验；战略元规则）校准型提交：预注册因子化消融
- **动机**：评测名额稀缺 + 三个未验证假设（pivot 保持值接受度 / 步分计分规则 / 晃动可观测性）→ 第一次真机提交应设计成信息最大化实验，而不是「跑一遍看分数」。
- **设计**：全配置跑多数任务保底；选 8 个任务按 2³ 因子矩阵切换 {护栏 on/off} × {重锚定 on/off} × {pivot HOLD vs 零}（同族任务两两配对各吃一个组合）；预注册假设：**H1** 重锚定使放置类任务步骤分 +≥5；**H2** pivot HOLD 无 ACTION REJECTED；**H3** 护栏关闭 → 动作统计异常率显著上升。obs 的 language 指令即任务身份，逐任务切换技术上可行。
- **清单治理**：每个创新点必须写 kill-metric（N1: E2；N7a: E6；N7c/N2/N3: E8；N8: E7）——用消融纪律修剪清单本身。
- **风险**：按任务切配置若违反规则 → 退化为跨次提交逐因子校准；per-task 结果可见性未知 → 自记录日志与官方步骤分交叉对账。

### PRUNE（本轮）
- π_base 的「RL 重定位双实现」降级为「脚本式预设站位失败后才立项」（第 4 轮预留 → 本轮降成本）。
- 「WMA-0 物体移植合成」标记为探索性，不入主路线（sim-to-real 裂缝未量化前不动）。
- 维持第 4 轮冻结：IASN 演示压缩、HRT 独立实时调度、自建 10k 对抗数据集。

## 1. 核心伪代码：SOfA Policy 主循环（v4 SLIM 基础上的增量）

```
# 会话级（每端口独立，N8b + N2 状态隔离）
on reset(task_id, instruction):
    θ_exec   ← R2P.retrieve(embed(instruction), embed(cam_head_left))   # k=5，<20ms
    θ_session ← 默认标定向量（w_c、外参偏差、延迟画像）
    obs_hist.clear()；重锚定状态清零

# 每步（N2 恒定节奏，T_a=8，CUDA Graph 固定步时）
每 8 控制步：
    x_t ← Normalize(obs) ∪ FK_torso(lower_body)      # N1：恢复 torso 系量
    chunk ← VLA_LoRA(x_t, Q)                          # 输出双臂 EE(base 系) + 夹爪
    for k in 0..7:
        e ← EE_cmd(chunk[k]) − EE_meas                # N7c 重锚定（仅平移）
        a_arm ← clip(chunk[k] + K·e, [−ε, +ε])
        a_arm ← Guard(a_arm, θ_exec, θ_session)       # N2/N5/N8：限幅/NaN/w_c/τ_g
        if 刚发生 pivot 且 ‖q̇_lower‖ > 阈值:
            freeze chunk（N7b 镇定期，重锚定同样冻结）
        elif ReachMargin(torso_ee_k) < δ_reach:
            a_pivot ← π_base(q_lower)                 # N1 事件触发（低频）
        else:
            a_pivot ← HOLD
        yield a_arm ∪ a_pivot
    # N8b：腕相机确认抓取成功 → 用夹爪停滞值 EMA 更新 w_c（每端口隔离）

异常分支：
    推理超时 → 上帧动作 × 衰减 0.98（N2 良构、N3 不空转）
    腕相机目标缺失 ×3 帧 → 注入 R2P 回退子目标，重试预算 θ_exec.retry（N3+N8）
    外部干扰检测（N6）→ 冻结重锚定窗口，干扰消退后恢复
```

## 2. 实验设计（E1–E9；E6–E9 为本轮新增，全部可本地先行）

| 实验 | 内容 | 判据 |
|---|---|---|
| E1 接口基线 | ExamplePolicy 双终端全流程 | token 逐步通过、无 ACTION REJECTED、延迟分布 |
| E2 torso 系消融（N1 kill-metric） | base vs torso 同数据同预算 | 站位平移 5cm 重放动作误差 |
| E6 晃动可观测性审计（N7a 闸门） | 32 任务上 ‖EE_base ∘ EE_torso⁻¹ 残差‖ 分布，及其与 lower_body 速度/夹爪负载的相关 | 残差 >1mm 且相关显著 → N7b 立项；否则 N7b 降级、N7c 照做 |
| E7 R2P 离线 A/B（N8 kill-metric） | held-out 扰动验证集：R2P 参数 vs 全局均值参数 | 动作误差与成功判据代理改善 ≥2pt |
| E8 因子消融矩阵（N9 本地版） | {护栏, 重锚定, torso 系, R2P, T_a∈{4,8,16}} 在回放桩 2^k | 每因子对步骤分代理的边际贡献；剔除负贡献因子 |
| E9 probe 评审 | N9 提交前 checklist | 假设预注册、回滚配置、逐任务日志齐全 |
| E3/E4/E5/首次真机 | 继承 v4：护栏影响 / WMA-0 增强对比 / 3 端口压测 / 最小可提交模型 | 同 v4 |

## 3. 部署拓扑（不变，引自 v4）

```
评测器 ──8765/8766/8767──> [轻量端口进程 ×N]（独立 obs 环形缓冲 / reset 隔离 / θ_session 每端口一份）
                                   │ 并发队列（按端口分桶）
                                   ▼
                        [共享推理后端 ×1]（VLA-LoRA，CUDA Graph，恒定节奏）
                                   │
                        [护栏中间件]（限幅/NaN/夹爪守卫/重锚定/pivot 保持）
                                   ▲
                        [R2P 索引（FAISS）+ 会话标定器]（reset 时查询，每端口隔离）
```

## 4. 风险表（增量；继承 v4 全部条目）

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 按任务切配置被判定违规 | N9 首测 | 注册后核对规则；退化为跨次提交逐因子校准 |
| WMA-0 许可徽章与正文矛盾 | 采用官方基座 | 注册时书面确认；备选 π0/OpenVLA |
| 开放词汇检测错配致参数污染 | E7 | 置信度加权 + 低置信回退全局值 |
| 重锚定与策略意图冲突（震荡） | E8 | K 自适应衰减 + 单侧限幅 + 干扰冻结窗口 |
| 通用搜索渠道受限（新闻盲区） | 持续 | 每轮直查官方四页；注册后跟踪 Discord/飞书手册 |
| 继承 v4：pivot 接受度 / 计分规则 / 并发阻塞 / CC BY-NC-SA 合规 | 同 v4 | 同 v4 表 |

## 5. 本轮最大风险

**三个灵感词都指向「先获取信息再投入」：E6/E7/E8 的结果会重塑 N7/N8 的形态甚至删掉它们；在审计未完成前不要为 N7/N8 写任何真机代码。最大风险仍然是把未验证假设（pivot 接受度、计分规则、晃动量级）当事实堆叠技术栈——N9 校准型提交就是为此而设的闸门。**

**一句话押注：本轮最值得押注的是 N8 的低风险子集——R2P 检索执行参数 + 会话内在线标定：唯一同时吃「未见物/位置泛化」两个丢分大项、权重零改动、且可经 N9 校准型提交低成本验证的创新点；N2 仍是地板，N7c 重锚定是免费顺手的第二杠杆。**
<!-- ARTIFACT:END -->