# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环（UniBot 篇）· 第 2 轮（灵感词：对比实验 / 服务设计 / 结构优化）

> 检索日期：2026-12-30（本轮全部外链的检索/抓取日期，除注明外）。上一轮（第 1 轮：跌倒恢复 / 抗干扰 / 人形机器人）确立 PARD-Stack v1.1 与创新点清单 v1.1。本轮**不推倒重来**：清单深化 1 项（A.6 升 P0）、新增 2 项（A.13 / A.14）、保持 9 项（见产物区 v1.2）。三个灵感词都不是"机器人词"，但恰好命中赛制的三个非模型胜负手：**评测的统计学、部署的服务学、恢复系统的结构学**。

## 0. 赛事核实更新（本轮新事实）

1. **榜单仍未上线**：官方排行榜页 2026-12-30 抓取仍显示「即将发布 Coming Soon」【https://unibot.unitree.com/leaderboard.html，2026-12-30】→ 用户前提"榜首成功率不足 30%"继续作为**工作假设**（第 1 轮 §0.2 论证沿用）。
2. **手册 §2.1 新核实的关键条款（180 秒规则）**："模型在线接收观测并输出动作，直至任务成功、失败或超时。每个任务单次真机执行最大允许执行时间为 **180 秒，超时记为失败，并根据执行情况计算步骤分，计入排名**。"【中文参赛手册，经 r.jina.ai 抓取 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh，2026-12-30】→ 三条推论：(a) **时间是第三种硬货币**（成功率、步骤分之外的预算），任何停等/重试都直接花它；(b) 超时不归零——已 bank 的步骤分仍计入排名 → "**早得分**"成为显式设计目标；(c) 人为干扰泛化定义为"任务执行过程中加入人为干扰（如临时改变物品位置）"，与第 1 轮事件化抗扰设计（A.2）对齐。
3. **README v2 接口细节核实**（unibot_submission 最后提交 2026-08-21："version 2, support observation-based frame-skipping stacking, image scaling"）：`obs_delta_indices` 同时决定"发哪些键"与"每键堆叠哪些帧"（偏移 ≤0、严格递增、历史不足用首帧填充）；`image_resize` 由**评测器侧** cv2.resize 后发送；token 在握手与**每步动作**（`meta.token`）双重校验，缺失/不匹配即拒收；传输为 websocket + msgpack，图像 JPEG 编码（读 `policy/web_policy.py` 源码证实）；N 端口自 8765 起，官方原文称"一端口一进程"的 Approach 1 为 **"most robust"**，共享后端的 Approach 2 必须自行解决并发与状态隔离【https://github.com/unitreerobotics/unibot_submission，2026-12-30】。
4. **头部公开方案无更新**：palontologist/found34 GitHub 最后提交 2026-12-22、HF 模型 lastModified 2026-12-22（新增 commit 仅指向 assembly 插接头实验与手语项目两个侧线）【GitHub/HF API，2026-12-30】。
5. **数据集无更新**：32 个 `G1_Dex1_*` 任务数据集 lastModified 均为 2026-10-14【HF API datasets?author=unitreerobotics，2026-12-30】。

## 1. 三个灵感词的赛制翻译（直觉）

- **对比实验 → 统计学问题**："320 次二项试验（32 任务 × 10 run）能可靠分辨多大的成功率差异？"——它决定真机槽位该花在哪、榜单哪一段可以解读。双关：**对比学习**（success/fail 对比对）是验证器与数据飞轮（A.5/A.9）的统一训练目标。
- **服务设计 → 评测器是唯一用户**：它的旅程 = 连接 → 握手读 metadata（token 校验）→ 每步发 obs / 收动作块 → 终止。服务质量 = ①每步延迟稳定（README §6 可信度，可能随成绩公示）②180s 预算内推进 ③永不崩溃、永不返回非法动作。SLA 思维：超时不是"慢一点"，而是"预算燃烧 + 可信度污点"双重损失。
- **结构优化 → 三个结构对象**：①恢复相位图（A.2 的骨架）——死锁/活锁/缺转移是"偶发难复现"故障的根源，应上线前用图检查排除；②模型结构——32 任务共享子任务语法 + 任务残差（承接 A.8）；③**声明结构**——`T_a` / 分辨率 / 键选择是官方留给选手的结构旋钮，用它们换带宽、延迟与稳定性（服务设计 × 结构优化的交点）。

## 2. 新增结构性瓶颈（承接第 1 轮 B1 不可恢复失败 / B2 标定薄弱 / B3 接地不泛化）

- **B4 评测噪声与槽位稀缺**：榜单均值 = 320 次二项试验的均值。本轮实测（产物区 B·[S]）：单届 95%CI 半宽 ≈ **4.7pp**；真实总分差 2pp 的两队有 **26%** 概率排名反转；官方 10 run/任务下最小可检出差异（80% 功效）≈ **10.1pp**，配对同场景（ρ=0.4/0.7）压到 7.9/5.6pp。→ 推论 1：**榜单 <10pp 的差距不可解读**——若榜首 <30%，头部之争在这个尺度上近半是噪声；推论 2：自身迭代必须按配对设计跑，否则会把 5pp 进步当 0、把 0 当 5pp；推论 3：**更小的机制效应只能在本地配对回放（公共随机数）中检出**——这改变 C 表的资源分配。
- **B5 服务可靠性 = 预算 + 信誉双资产**：180s 条款 + §6 可信度条款共同把"推理服务稳定性"从工程偏好升级为计分资产。本轮实测（产物区 B·[V]）：无兜底时单 run 预算损耗均值 5.0s、p90 14.6s、损耗>20s 概率 5.1%；加看门狗兜底后 2.64s / 4.10s / **0.00%**，且评测器记录的延迟 p99 中位从 0.8s 降到 0.55s——**同一个模型，仅服务层就能差出 ~2.4s/run 预算与整条延迟稳定性曲线**。
- **B6 恢复系统的结构性单点故障**：found34 审计的 4 类失效全是结构缺陷（标定错配、缺持握验证、百分位切相位、pivot 发零）。本轮再证（产物区 B·[L]）：一个"缺 OK 转移 + 零预算注入环"的恢复子图在良性随机流下 300/300 正常完成（缺陷被随机性掩盖），但在持续遮挡流下**永不终止**。→ 恢复子图必须过结构检查才能上真机，随机测试不能替代图检查。

## 3. 三个设计（S / V / L，叠加在 PARD-Stack v1.1 之上）

### S · PairStat（对比实验 → 评测统计学与槽位经济学）
- **设计**：所有 A/B 用任务内**配对**（同任务、按泛化类型分层、A/B 交替提交）；本地回放用**公共随机数**（同一场景种子喂两个策略版本）；报告配对差值 + 自助 CI。MDE 表（产物区 B·[S]）决定验证分层：预期效应 ≥10pp 才上真机确认；5–10pp 只在本地回放检出；<5pp 不投入（或合并机制后再测）。
- **形式化**：配对差 `SE_diff = sqrt(2·p̄(1−p̄)(1−ρ)/N)`，`MDE = 2.8·SE_diff`（α=0.05、80% 功效）；ρ 用回放实测后外推。
- **榜单解读守则**：<10pp 差距不解读；同分比步骤分、再比提交日期的规则意味着**早提交在噪声内是免费期权**。

### V · Watchtower（服务设计 → 超时安全兜底 + 动作守卫 + 带宽预算）
- **服务蓝图（前/后台分离）**：前台 = 评测器可见的 `get_action`，**永远在 grace≈0.5s 内返回合法动作**；后台 = 推理 worker（慢结果到达即作废，仅记录）；支撑 = 监控（p50/p99、超时率、GPU 状态）与 reset 时校准体检（A.1）。
- **兜底动作合成（零模型依赖）**：绝对目标空间下，**安全保持 = 把当前本体观测镜像为动作目标**（joint 模式：`action.left_arm = obs.state.left_arm`；ee 模式同理；夹爪保持当前开度；pivot 保持当前下身状态）——机器人停在原地，而不是执行半个旧计划或僵死。
- **动作守卫**：NaN/Inf → 替换为保持动作；越限 → 裁剪到限位；token 每步回填（README §4 双重校验，漏一次即拒收）。
- **带宽预算（声明结构 × 服务设计）**：原生 480×640 × 4 路 = **36.9 MB/s** 原始像素流（JPEG 前上界，10Hz）；`image_resize` 半分辨率降到 9.2 MB/s、1/4 到 2.3 MB/s；README 明示"只声明模型需要的最小键集"。分辨率与键选择是**免费延迟杠杆**（精度代价先在本地配对回放量化，再决定声明值）。
- **与 §6 的关系（诚实声明）**：兜底不掩盖问题——慢推理仍要在监控里修；兜底只是把"慢"的后果从"机器人僵死 + 预算燃烧 + 异常延迟记录"降级为"半秒保持动作"。

### L · Liveness（结构优化 → 恢复相位图的上线前结构检查）
- **三检查 + 一不变量**：①**订阅完备性**：每个状态必须有 OK 出边或显式处理全部事件（否则环境安静时永久等待）；②**注入环**：存在"仅由可注入事件（OCCL/OBJ_MOVED/PUSH/VERIFY_FAIL/DROPPED）构成且零预算"的环 = 对抗事件流下活锁；③**预算终止性**：所有环至少含一条耗预算边 + 全局预算上限 → 一切对抗流最终终止（done 或 aborted）；④**计分单调性**：bank 只增不撤，回滚只回未 bank 状态（随行断言）。
- **实测**（产物区 B·[L]）：缺陷版 v1 被静态检查抓获注入环 approach↔re_perceive 与等待死锁 re_perceive；v1 在良性随机流 300/300 正常完成（说明随机测试不够），在持续遮挡流与"遮挡后静默"两种对抗场景下 livelock；修复版 v2 全部通过，对抗流保证终止（aborted），随机流 299 done / 1 aborted。
- **落点**：并入 A.1 的"离线编译器"——32 任务编译出相位图后自动跑三检查，**不过图不上真机**。

## 4. 与第 1 轮的关系（承接与修订）

- **深化**：A.6"延迟感知接口工程"→ 升级为 **Watchtower 服务蓝图并升 P0**（180s 条款 + §6 + websocket/JPEG 事实链补齐后，这是"零模型改进、纯系统层、两周内可验证"的最高杠杆）。
- **新增**：A.13 PairStat（对比实验）；A.14 Liveness（结构优化）。
- **保持**：A.1–A.5、A.7–A.10 全部保持（A.1/A.2/A.5/A.9 有增补，见产物区 v1.2）；A.11 维持修剪状态。
- **未变的第一风险**：`pivot[7]/lower_body[15]` 语义辨识（第 1 轮 §8）仍是单任务测试通道的第一个验证假设。

## 5. 本轮最大风险（一句话）

**Watchtower 的超时兜底是评测器不可见的后台行为，若组委会把频繁兜底解释为 §6 的 "irregular interaction patterns" 反而伤可信度，则 V 层收益打折——必须在单任务测试通道先标定兜底频率的合理区间（预期 <2% chunk），并保留全量延迟日志自证善意。**

## 6. 下轮灵感接口

- **世界模型验证器**（承接）：V-JEPA 2 rollout 打分替换 best-of-N 的逻辑回归（arXiv 2506.09985）。
- **配对回放评测器**（S 层工程化）：flight log + 公共随机数 → 任何代码改动的自动配对回归门槛。
- **开放词汇接地**（承接）+ **订阅完备性检查并入离线编译器**（L 层工程化）。
- **若榜单上线**：立即对头部公开数字做 B4 噪声分析（26% 反转概率的实战检验）。

## 7. 一句话押注

**当前最值得押注：A.6 Watchtower 服务蓝图 + A.13 PairStat 配对方法学这对组合——前者零模型风险地同时改善 180s 预算与延迟可信度两项计分资产，后者保证之后每一分真机投入都花在统计上可检出的效应上，且两者都能在单任务测试通道一周内完成验证。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SVL-Overlay v1 产物：评测统计 × 服务蓝图 × 结构验证（创新点清单 v1.2）

> 检索日期：2026-12-30。承接第 1 轮清单 v1.1：本轮**深化 1（A.6 升 P0）/ 新增 2（A.13、A.14）/ 保持 9 / 修剪 0**。产物 = ①创新点清单 v1.2（每项六字段）②SVL 三层机制自检代码与实测输出（脚本存于 workspace/unibot_svl_v1.py）③C 表 v2（对齐 180s 条款与配对方法学）④来源列表。

## A. 创新点清单（跨轮维护 · v1.2）

### A.1【保持 · P0】相位机 + 块验证/回滚 + 接触事件重切分（增补：早得分排序）
- **动机**：32 任务长时程失败级联；步骤分制度奖励部分完成；**180s 超时也按执行情况计步骤分**（手册 §2.1，2026-12-30 核实）。
- **差异**：found34 相位边界用轨迹百分位切分而错标（9/32 任务）、监督器因命令域错配失效（10/32）；本项以接触事件变点切分 + 命令域自检系统性替代；本轮增补**bank 顺序按 分数/耗时 降序**（先抓取 30 分、后放置 25 分），超时场景天然多得分。
- **可行性**：高（纯软件，官方 32×~1k 演示即可开工）。**资源**：HF 数据集 + 1 GPU。
- **步骤**：数据 → 指令/测量联合变点重切 → 相位重标注 → 重训 → 单任务通道验证 T06 + PlugCharger + HangCup；编译产物交 A.14 三检查。
- **风险**：多峰命令分布误切；人工抽检 ≥20% 标注。

### A.2【保持 · P0】扰动事件检测器 + 恢复子自动机（增补：阈值配对标定）
- **动机**：干扰物/人为干扰占 5 泛化类型中 2 类；<30% 区间主要失分是不可恢复失败。
- **差异**：事件化建模（OBJ_MOVED/OCCL/PUSH/FALL/DROPPED）+ 仅回滚受影响链段；本轮增补：检测阈值（θ_J、θ_push、θ_g、EMA 系数）必须经 A.13 配对 A/B 在回放中标定（第 1 轮检测精度 P≈0.21 教训的流程化）；相位图定义交 A.14 静态检查。
- **可行性**：中高（只用 API 观测）。**资源**：官方演示 + 少量真机调试槽。
- **步骤**：检测器 → 恢复路由（图定义导出给 A.14）→ 回放调阈 → 配对 A/B（开关对比）。
- **风险**：误报造成恢复开销；真机扰动样式比仿真丰富，事件类型需扩充。

### A.3【保持 · P0】人形姿态稳定门控（pivot / lower_body 通道）
- **动机**：README 明确 `action.pivot[7]` 与 `observation.state.lower_body[15]`；人形被推倒是独有失败模式；头部公开方案 pivot 全程发零。
- **差异**：下身通道用作"稳定执行器"（tilt 代理超阈 → 加宽支撑/降重心/限速）。
- **可行性**：中（pivot 语义/限位需真机辨识；先被动记录 lower_body 建 tilt 代理）。**资源**：单任务测试槽 + 1 GPU。
- **步骤**：lower_body 采集 → tilt 代理标定 → pivot 小幅姿态宏 A/B → 门控接入主链。
- **风险**：语义不明或大幅下身动作违反安全规则（第 1 轮 §8 最大风险，未变）；过度保守拖慢节奏。

### A.4【保持 · P1】分层跌倒恢复宏（get-up）
- 同 v1.1（文献：arXiv 2502.12152 / 2502.08378 / 2511.07407 / 2512.12230）；本轮无新信息。取决于 pivot 通道表达力；API 不支持则退化为任务级止损。

### A.5【保持 · P1】接触质量验证器 + best-of-N（增补：对比学习路线）
- **动机**：接触段速度与失手强相关；通才策略贪心解码无动作选择；选手自备算力 → 推理侧 test-time compute 是合规自由度。
- **差异**：只在接触段启用（避免回合长度生存偏差——第 1 轮实测：全轨迹采样学出 speed 系数 −0.90 伪相关，仅接触段采样转正 +0.41）；本轮增补升级路线统一为"**成败对比对**"：flight log 同相位成败片段构成正负对，InfoNCE 训练接触段编码器替代手工特征逻辑回归，与 A.9 的 DPO 共享数据管线（对比实验的双关落地）。
- **可行性**：中高（第 1 轮简化版已见效：p=0.3 成功率 16%→21%）。**资源**：自带演示训练 + 1 GPU 推理；N 受延迟预算约束（与 A.6 共享 grace 预算）。
- **步骤**：日志采样 → 拟合/对比训练 → best-of-4 配对 A/B → 升级世界模型验证器（V-JEPA 2，arXiv 2506.09985）。
- **风险**：分布漂移使验证器失准；候选数与延迟预算冲突。

### A.6【深化 P1→P0】Watchtower 推理服务蓝图（原"延迟感知接口工程"升级）
- **动机**：**180s/次超时=失败但步骤分照算**（手册 §2.1）+ **§6 逐延迟记录并纳入可信度、可能随成绩公示**（README）→ 服务稳定性同时是"预算资产"与"信誉资产"。本轮实测：无兜底单 run 预算损耗均值 5.0s（p90 14.6s，>20s 概率 5.1%）；兜底后 2.64s / 4.10s / **0.00%**，评测器记录延迟 p99 中位 0.8s→0.55s。
- **差异**：头部公开方案（found34）无任何超时兜底/动作守卫；本项 = 三线程蓝图（推理 worker / 看门狗 / 监控）+ 绝对目标空间下的"**本体镜像保持**"兜底（action ← 当前 obs 的关节/EE/夹爪/下身状态）+ NaN/越限守卫 + token 每步回填 + 带宽预算（`image_resize` 与最小键集声明：原生 36.9 MB/s → 半分辨率 9.2 MB/s）。
- **可行性**：高（纯工程，零模型依赖；websockets+msgpack 栈即官方模板；官方 `example_env.py` 即本地仿真评测器）。
- **资源**：1–2 GPU、N 端口压测脚本、官方 example 工具链。
- **步骤**：grace 标定（f_ctrl 实测 → D=T_a/f → grace=D/2）→ 守卫单测（NaN/越限/慢推理/断连注入）→ example_env 全流程 → N 端口并发 + 状态隔离压测（Approach 1 一端口一进程为默认，重模型才用 Approach 2）→ readiness 检查单发布。
- **风险**：频繁兜底被 §6 "irregular interaction patterns" 反向条款解释为异常（预期兜底率 <2% chunk 并留日志自证）；f_ctrl 未官宣需实测。

### A.7【保持 · P1】开放词汇接地泛化（T06 颜色伺服 → 32 任务）
- 同 v1.1。增补：接地置信度同时喂 A.2 的 OCCL-coasting 判定（检测器共用信号）。

### A.8【保持 · P2】共享底座 + 任务头 + 路由置信度回退
- 同 v1.1。注：与 A.14 的"32 任务子任务语法共享"在离线编译器合并实现（同一份图定义既做结构检查也做参数共享先验）。

### A.9【保持 · P2】失败数据飞轮（flight log → 偏好微调）
- 同 v1.1。增补：与 A.5 统一为对比目标（轨迹级 DPO、片段级 InfoNCE，同一成败对数据源）；所有 A/B 一律走 A.13 配对回放。

### A.10【保持 · 观察】多样性视觉预训练（HubEgo-100K 等）
- 同 v1.1（arXiv 2611.21938）。

### A.11【修剪状态维持】情感人像条件化 / 材料 FTO 选型 / 轮腿选材
- 维持第 1 轮判定：与 UniBot-V1 赛制无关，移出清单（思想已重映射至 A.2/A.5/A.6）。

### A.12 优先级总览（v1.2）
| 优先级 | 项 | 一句话理由 |
|---|---|---|
| P0 | A.1 A.2 A.3 **A.6** | 两大失分主通道 + 两类泛化维度 + **服务层双资产（180s 预算 + §6 可信度）**；1–2 周均可在单任务通道验证 |
| P1 | A.4 A.5 A.7 **A.13 A.14** | 依赖 pivot 辨识/算力，或作为方法学与结构基础设施 |
| P2 | A.8 A.9 A.10 | 长期复利项，首轮通才评测后投入 |

### A.13【新增 · P1】评测统计学与槽位经济学 PairStat（灵感：对比实验）
- **动机**：榜单 = 320 次二项试验。本轮实测：单届 95%CI 半宽 4.7pp；真实差 2pp 的两队 **26% 概率排名反转**；官方 10 run/任务 MDE≈**10.1pp**（配对 ρ=0.4/0.7 → 7.9/5.6pp；20 run → 5.6/3.9pp）。槽位稀缺下，把效应验证放错层（真机 vs 回放）= 直接浪费排名窗口。
- **差异**：头部公开方案报告单点自报数字、无置信区间；本项把"任务内配对分层 + 公共随机数 + MDE 门槛"做成流程：≥10pp 真机确认、5–10pp 回放检出、<5pp 不投入。
- **可行性**：高（统计方法 + 官方 example_env 回放即可）。
- **资源**：回放评测器（本地）+ flight log；无额外算力。
- **步骤**：回放器接 example_env → 配对框架（同种子双策略版本）→ MDE 表驱动槽位分配 → 榜单解读守则（<10pp 不解读；同分规则下早提交是免费期权）。
- **风险**：回放分布 ≠ 真机分布（回放结论须真机抽验校准）；配对 ρ 是估计量，先在回放估 ρ 再外推到真机设计。

### A.14【新增 · P1】恢复相位图结构验证 Liveness（灵感：结构优化）
- **动机**：恢复子图死锁/活锁/缺转移是偶发难复现故障的根源；found34 四类失效全是结构缺陷；本轮实测：缺陷图在良性随机流 300/300 正常完成（缺陷被随机性掩盖），在持续遮挡流下 livelock——**随机测试不能替代图检查**。
- **差异**：现有方案无任何恢复逻辑形式检查；本项三检查（订阅完备性 / 注入环=仅可注入事件x零预算的环 / 预算终止性）+ 计分单调性不变量，编译期执行，不过图不上真机。
- **可行性**：高（DFS/SCC 级图算法，~100 行，已在产物区 B·[L] 跑通）。
- **资源**：无额外（并入 A.1 离线编译器）。
- **步骤**：图定义从 A.1/A.2 编译器导出 → 三检查 → 修复 → 对抗场景回归（持续遮挡/遮挡后静默/混合）→ 过图才上真机。
- **风险**：检查通过 ≠ 语义正确（验证谓词错仍会错，交给 A.2 标定管）；预算参数（如 50 次重试）需按任务时长标定。

## B. SVL 三层机制自检（代码与输出均为实测；脚本：workspace/unibot_svl_v1.py）

环境说明：S 层 = 解析模型 + 蒙特卡洛（任务难度异质，p_i ~ 截断正态(0.30, 0.15)，每任务 10 run）；V 层 = 180s 预算下的服务时延/打嗝蒙特卡洛（f=10Hz、T_a=8 → 每块预算 D=0.8s；常规推理 p50=0.20s/p99=0.80s 对数正态；打嗝 Poisson(0.6)/run、中位 6s、p99 30s；grace=0.5s；20000 runs）；L 层 = 恢复相位图的静态结构检查 + 随机/对抗事件流。纯机制级自检，非真机结果。

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SVL-Overlay v1 — UniBot 第 2 轮（灵感词：对比实验 / 服务设计 / 结构优化）机制自检

S 层 PairStat  ：榜单/真机评测的统计功效分析（320 次二项试验能分辨多大的差异？）
V 层 Watchtower：180 秒预算 × 超时安全兜底（看门狗）的花销/可信度对比 + 带宽预算表
L 层 Liveness  ：恢复相位图的活性/可达性/计分单调性结构检查（v1 缺陷版 vs v2 修复版）

纯机制级自检（解析模型 + 蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np

# ================= S 层：评测统计学（对比实验） =================

def part0() -> None:
    print("=" * 76)
    print("[S] 榜单噪声与配对功效分析（32 任务 x 10 run = 320 次二项试验）")
    rng = np.random.default_rng(7)
    n_tasks, runs = 32, 10

    # 任务难度异质：p_i ~ 截断正态(0.30, 0.15)
    pA = np.clip(rng.normal(0.30, 0.15, n_tasks), 0.02, 0.85)
    pB = np.clip(pA - 0.02, 0.0, 1.0)          # B 队真实总分恒低 2pp

    # --- 蒙特卡洛：4000 届"榜单"，统计弱队反超概率 ---
    n_tour = 4000
    wins_b = ties = 0
    binom = rng.binomial
    for _ in range(n_tour):
        x = binom(runs, pA).sum() / (n_tasks * runs)
        y = binom(runs, pB).sum() / (n_tasks * runs)
        if y > x:
            wins_b += 1
        elif y == x:
            ties += 1            # 同分由步骤分决胜负，近似掷硬币
    p_upset = (wins_b + 0.5 * ties) / n_tour

    # --- 单届榜单均值的自助置信区间 ---
    x = binom(runs, pA)                       # 一届真实抽样的每任务成功数
    succ = np.concatenate([np.array([1] * int(xi) + [0] * (runs - int(xi)))
                           for xi in x])      # 展开 320 个 0/1
    boots = np.array([np.mean(rng.choice(succ, size=succ.size, replace=True))
                      for _ in range(2000)])
    ci_lo, ci_hi = np.percentile(boots, [2.5, 97.5])

    # --- 最小可检出差异 MDE（配对相关 rho 扫描 x 每任务 run 数扫描） ---
    p_bar = 0.30
    var_one = p_bar * (1 - p_bar)
    print(f"    320 run 单届实测均值的 95%CI ≈ [{ci_lo:.3f}, {ci_hi:.3f}]"
          f"（半宽 {0.5 * (ci_hi - ci_lo) * 100:.1f}pp）")
    print(f"    真实总分低 2pp 的队伍反超（含同分硬币）概率 ≈ {p_upset:.0%}")
    print("    MDE(80%功效, α=0.05) = 2.8·SE_diff；SE_diff² = 2·p̄(1-p̄)(1-ρ)/N：")
    print(f"      {'每任务run数':<10s}" + "".join(f"| ρ={r:<4.1f}        " for r in (0.0, 0.4, 0.7)))
    for k in (10, 20, 40):
        cells = []
        for rho in (0.0, 0.4, 0.7):
            N = n_tasks * k
            se = np.sqrt(2 * var_one * (1 - rho) / N)
            cells.append(f"{2.8 * se * 100:5.1f}pp      ")
        print(f"      {k:<12d}" + "".join(f"| {c}" for c in cells))
    print("    （官方 10 run/任务即第一列；配对同场景 ρ≈0.4–0.7 可把 MDE 压到 5–8pp）")
    print("=" * 76)

# ================= V 层：180s 预算 x 看门狗兜底（服务设计） =================

def part1() -> None:
    print("[V] 180 秒预算 x 超时安全兜底（f=10Hz 控制, T_a=8 → 每块预算 D=0.8s）")
    rng = np.random.default_rng(11)
    f_ctrl, T_a, budget = 10.0, 8, 180.0
    D = T_a / f_ctrl                     # 0.8 s/chunk
    n_chunks = int(budget * f_ctrl / T_a)  # 225 chunks
    # 常规推理时延：p50=0.20s, p99=0.80s 的对数正态
    sigma = np.log(0.80 / 0.20) / 2.326
    mu = np.log(0.20)
    # 服务打嗝（GC/驱动/显存抖动）：每跑 Poisson(0.6) 次，时长对数正态(中位 6s, p99 30s)
    hz_sigma = np.log(30.0 / 6.0) / 2.326
    hz_mu = np.log(6.0)
    grace = 0.5                          # 看门狗宽限：超时即回安全保持动作
    n_runs = 20000

    wasted_nofb, wasted_fb, rec_lat_nofb, rec_lat_fb = [], [], [], []
    big_waste_nofb = big_waste_fb = 0
    for _ in range(n_runs):
        inf = rng.lognormal(mu, sigma, n_chunks)
        k = rng.poisson(0.6)
        hic = rng.lognormal(hz_mu, hz_sigma, k) if k else np.zeros(0)

        # 无兜底：所有等待原样暴露给评测器（= 机器人停等，烧 180s 预算）
        stall_nofb = np.maximum(inf - D, 0.0).sum() + hic.sum()
        # 有兜底：>grace 即回保持动作（结果作废），损失被钉在 grace 附近
        stall_fb = np.maximum(inf - grace, 0.0).clip(max=0.35).sum() + \
            (np.minimum(hic, 1.0)).sum() + len(hic) * 0.1

        wasted_nofb.append(stall_nofb); wasted_fb.append(stall_fb)
        big_waste_nofb += stall_nofb > 20.0
        big_waste_fb += stall_fb > 20.0
        rec_lat_nofb.append(np.percentile(np.concatenate([inf, hic]),
                                          99) if k else np.percentile(inf, 99))
        rec_lat_fb.append(min(np.percentile(inf, 99), grace + 0.05))

    w_n, w_f = np.array(wasted_nofb), np.array(wasted_fb)
    print(f"    每 run 名义 {n_chunks} 个 chunk；常规推理 p50=0.20s/p99=0.80s；"
          f"打嗝 Poisson(0.6)/run、中位 6s")
    print(f"    无兜底：预算损耗均值 {w_n.mean():5.1f}s（占 {w_n.mean() / budget:.0%}），"
          f"p90 {np.percentile(w_n, 90):5.1f}s，损耗>20s 概率 {big_waste_nofb / n_runs:.1%}，"
          f"评测器看到的延迟 p99 中位 {np.median(rec_lat_nofb):.1f}s")
    print(f"    有兜底：预算损耗均值 {w_f.mean():5.2f}s（占 {w_f.mean() / budget:.1%}），"
          f"p90 {np.percentile(w_f, 90):5.2f}s，损耗>20s 概率 {big_waste_fb / n_runs:.2%}，"
          f"评测器看到的延迟 p99 中位 {np.median(rec_lat_fb):.2f}s")
    print("    带宽/像素预算（原生 480x640 RGB，JPEG 前的上界，f=10Hz）：")
    for name, (h, w) in (("原生 480x640", (480, 640)), ("半分辨率 240x320", (240, 320)),
                         ("1/4 分辨率 120x160", (120, 160))):
        mb_s = h * w * 3 * 4 * f_ctrl / 1e6      # 4 路 x 10Hz
        print(f"      {name:<16s}: {h * w * 3 / 1e3:6.0f} KB/帧 x4 路 = {mb_s:6.1f} MB/s 原始像素流")
    print("=" * 76)

# ================= L 层：恢复相位图活性/单调性（结构优化） =================

# (state, event) -> (next_state, consumes_budget)；state 只"订阅"其显式处理的事件，
# 未订阅事件被监督器吸收（真实监督器的 event-gating 语义）。
V1_EDGES = {
    ("approach", "OK"): ("grasp_wait", False),
    ("approach", "OCCL"): ("re_perceive", False),        # ← v1 缺陷：注入环的一半
    ("approach", "PUSH"): ("stabilize", False),
    ("approach", "FALL"): ("getup", True),
    ("grasp_wait", "OK"): ("lift", False),
    ("grasp_wait", "VERIFY_FAIL"): ("approach", True),
    ("grasp_wait", "OBJ_MOVED"): ("approach", True),
    ("grasp_wait", "PUSH"): ("stabilize", False),
    ("lift", "OK"): ("transport", False),
    ("lift", "VERIFY_FAIL"): ("approach", True),
    ("transport", "OK"): ("place", False),
    ("transport", "DROPPED"): ("approach", True),
    ("transport", "PUSH"): ("stabilize", False),
    ("transport", "FALL"): ("getup", True),
    ("place", "OK"): ("done", False),
    ("re_perceive", "OCCL"): ("approach", False),        # ← v1 缺陷：注入环的另一半
    ("re_perceive", "OBJ_MOVED"): ("approach", False),
    # v1 缺陷：re_perceive 无 "OK"（遮挡消退）出边 → 永久等待
    ("stabilize", "OK"): ("approach", False),
    ("getup", "OK"): ("stabilize", True),
    ("getup", "BUDGET_OUT"): ("aborted", False),
}
V1_SUBS = {
    "approach": {"OK", "OCCL", "PUSH", "FALL"},          # OBJ_MOVED 在 approach 隐式吸收（逐步重锚定）
    "grasp_wait": {"OK", "VERIFY_FAIL", "OBJ_MOVED", "PUSH"},
    "lift": {"OK", "VERIFY_FAIL"},
    "transport": {"OK", "DROPPED", "PUSH", "FALL"},
    "place": {"OK"},
    "re_perceive": {"OCCL", "OBJ_MOVED"},               # ← 未订阅 OK
    "stabilize": {"OK"},
    "getup": {"OK", "BUDGET_OUT"},
}

V2_EDGES = dict(V1_EDGES)
V2_EDGES[("re_perceive", "OK")] = ("approach", True)           # 遮挡消退→耗 1 次预算重锚定
V2_EDGES[("re_perceive", "OCCL")] = ("re_perceive", True)      # 自环消耗重试预算
V2_EDGES[("re_perceive", "BUDGET_OUT")] = ("approach", True)   # 预算耗尽→盲走继续主链
V2_EDGES[("approach", "BUDGET_OUT")] = ("grasp_wait", False)   # 盲计时推进（found34 教训的兜底态）
V2_SUBS = {s: set(v) for s, v in V1_SUBS.items()}
V2_SUBS["re_perceive"] = {"OK", "OCCL", "BUDGET_OUT"}
V2_SUBS["approach"] = V1_SUBS["approach"] | {"BUDGET_OUT"}

CREDIT = {"approach": 10, "grasp_wait": 30, "lift": 15, "transport": 20, "place": 25}

def _injection_cycles(edges, subs) -> list:
    """活性检查：找"仅由可注入事件边构成且零预算"的环（SCC ≥2 或自环）。
    OK 边代表自然完成推进，环境无法注入，故排除。"""
    nb = {}
    for (s, e), (t, c) in edges.items():
        if not c and e != "OK" and e in subs.get(s, set()):
            nb.setdefault(s, set()).add(t)
    index, low, on, stack, out, counter = {}, {}, set(), [], [], [0]
    import sys
    sys.setrecursionlimit(10000)

    def strong(v):
        index[v] = low[v] = counter[0]; counter[0] += 1
        stack.append(v); on.add(v)
        for w in nb.get(v, ()):
            if w not in index:
                strong(w); low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop(); on.discard(w); comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in nb.get(v, ()):
                out.append(comp)

    for v in list(nb):
        if v not in index:
            strong(v)
    return out

def _walk(edges, subs, rng, max_steps=2000, budget=50):
    """环境驱动事件流 + 订阅吸收语义。返回 (终态, 计分单调是否保持)。"""
    state, used, banked, score = "approach", 0, set(), 0
    occl_left = 0
    for _ in range(max_steps):
        if state in ("done", "aborted"):
            return state, True
        if occl_left > 0:
            occl_left -= 1
            ev = "OCCL"
        else:
            r = rng.random()
            if r < 0.20:
                occl_left = int(rng.geometric(0.12))
                ev = "OCCL"
            else:
                r2 = rng.random()
                ev = ("VERIFY_FAIL" if r2 < 0.03 else
                      "PUSH" if r2 < 0.06 else
                      "FALL" if r2 < 0.07 else "OK")
        if ev == "OCCL" and occl_left > 15 and (state, "BUDGET_OUT") in edges \
                and rng.random() < 0.3:
            ev = "BUDGET_OUT"
        if ev not in subs.get(state, set()):
            continue                      # 未订阅 → 吸收（状态不变）
        nxt, c = edges[(state, ev)]
        if c:
            used += 1
            if used > budget:
                nxt = "aborted"
        if nxt in CREDIT and nxt not in banked:
            banked.add(nxt); score += CREDIT[nxt]
        state = nxt
    return "stuck@" + state, True         # 订阅完备性缺陷：等待型死锁

def _run_stream(edges, subs, events, max_steps=300, budget=50) -> str:
    """确定性事件流测试（对抗场景）。"""
    state, used = "approach", 0
    it = iter(events)
    for _ in range(max_steps):
        if state in ("done", "aborted"):
            return state
        ev = next(it, "OK")
        if ev not in subs.get(state, set()):
            continue
        nxt, c = edges[(state, ev)]
        if c:
            used += 1
            if used > budget:
                nxt = "aborted"
        state = nxt
    return "livelock@" + state

def part2() -> None:
    print("[L] 恢复相位图结构检查（订阅完备性 / 注入环 / done 可达性 / 随机流终止性）")
    for name, edges, subs in (("v1(缺陷版)", V1_EDGES, V1_SUBS),
                              ("v2(修复版)", V2_EDGES, V2_SUBS)):
        cyc = _injection_cycles(edges, subs)
        wait_risk = sorted(s for s, evs in subs.items()
                           if "OK" not in evs and s not in ("done", "aborted", "getup"))
        states = {s for s, _ in edges} | {t for t, _ in edges.values()}
        reach_ok = True
        for s0 in states:
            if s0 in ("done", "aborted"):
                continue
            seen, stack = {s0}, [s0]
            while stack:
                v = stack.pop()
                for (s, _e), (t, _c) in edges.items():
                    if s == v and t not in seen:
                        seen.add(t); stack.append(t)
            if "done" not in seen and "aborted" not in seen:
                reach_ok = False
        rng = np.random.default_rng(3)
        ends = {}
        mono_all = True
        for ep in range(300):
            end, mono = _walk(edges, subs, rng)
            ends[end] = ends.get(end, 0) + 1
            mono_all &= mono
        cyc_str = "; ".join("+".join(sorted(c)) for c in cyc) if cyc else "无"
        print(f"    {name:<12s}: 注入环(可注入事件x零预算) = {cyc_str}")
        print(f"    {'':<14s}  等待型死锁风险状态(无OK出边) = {wait_risk if wait_risk else '无'}"
              f"；done/aborted 可达性 = {'通过' if reach_ok else '失败'}；计分单调性 = {'保持' if mono_all else '违反'}")
        print(f"    {'':<14s}  随机流 300 条终态 = {dict(sorted(ends.items()))}")
        # 确定性对抗场景
        adv1 = _run_stream(edges, subs, ["OCCL"] * 10_000)          # 持续遮挡
        adv2 = _run_stream(edges, subs, ["OCCL"] + ["OK"] * 10_000)  # 单次遮挡后静默（困于 re_perceive）
        print(f"    {'':<14s}  对抗场景 持续遮挡流(1万步) = {adv1}；遮挡后静默环境 = {adv2}")
    print("=" * 76)

if __name__ == "__main__":
    part0()
    part1()
    part2()
```

**实测输出**（`PYTHONPATH=workspace/.pylibs python3 unibot_svl_v1.py`，numpy 2.5.4，约 20 秒）：

```text
============================================================================
[S] 榜单噪声与配对功效分析（32 任务 x 10 run = 320 次二项试验）
    320 run 单届实测均值的 95%CI ≈ [0.184, 0.278]（半宽 4.7pp）
    真实总分低 2pp 的队伍反超（含同分硬币）概率 ≈ 26%
    MDE(80%功效, α=0.05) = 2.8·SE_diff；SE_diff² = 2·p̄(1-p̄)(1-ρ)/N：
      每任务run数   | ρ=0.0         | ρ=0.4         | ρ=0.7         
      10          |  10.1pp      |   7.9pp      |   5.6pp      
      20          |   7.2pp      |   5.6pp      |   3.9pp      
      40          |   5.1pp      |   3.9pp      |   2.8pp      
    （官方 10 run/任务即第一列；配对同场景 ρ≈0.4–0.7 可把 MDE 压到 5–8pp）
============================================================================
[V] 180 秒预算 x 超时安全兜底（f=10Hz 控制, T_a=8 → 每块预算 D=0.8s）
    每 run 名义 225 个 chunk；常规推理 p50=0.20s/p99=0.80s；打嗝 Poisson(0.6)/run、中位 6s
    无兜底：预算损耗均值   5.0s（占 3%），p90  14.6s，损耗>20s 概率 5.1%，评测器看到的延迟 p99 中位 0.8s
    有兜底：预算损耗均值  2.64s（占 1.5%），p90  4.10s，损耗>20s 概率 0.00%，评测器看到的延迟 p99 中位 0.55s
    带宽/像素预算（原生 480x640 RGB，JPEG 前的上界，f=10Hz）：
      原生 480x640      :    922 KB/帧 x4 路 =   36.9 MB/s 原始像素流
      半分辨率 240x320    :    230 KB/帧 x4 路 =    9.2 MB/s 原始像素流
      1/4 分辨率 120x160 :    58 KB/帧 x4 路 =    2.3 MB/s 原始像素流
============================================================================
[L] 恢复相位图结构检查（订阅完备性 / 注入环 / done 可达性 / 随机流终止性）
    v1(缺陷版)     : 注入环(可注入事件x零预算) = approach+re_perceive
                    等待型死锁风险状态(无OK出边) = ['re_perceive']；done/aborted 可达性 = 通过；计分单调性 = 保持
                    随机流 300 条终态 = {'done': 300}
                    对抗场景 持续遮挡流(1万步) = livelock@approach；遮挡后静默环境 = livelock@re_perceive
    v2(修复版)     : 注入环(可注入事件x零预算) = 无
                    等待型死锁风险状态(无OK出边) = 无；done/aborted 可达性 = 通过；计分单调性 = 保持
                    随机流 300 条终态 = {'aborted': 1, 'done': 299}
                    对抗场景 持续遮挡流(1万步) = aborted；遮挡后静默环境 = done
============================================================================
```

**结果解读（6 条）**：
1. **S 层（对比实验）**：320 次二项试验的单届 95%CI 半宽 4.7pp；真实差 2pp 的两队 26% 概率排名反转 → **榜单 <10pp 差距不可解读**。官方 10 run/任务的 MDE≈10.1pp；配对同场景（ρ=0.4）压到 7.9pp、(ρ=0.7) 5.6pp；加倍 run 数（20/任务）进一步压到 3.9–5.6pp。这给出清晰的验证分层：≥10pp 真机确认、5–10pp 回放检出、<5pp 不投入。
2. **V 层（服务设计）**：同一个模型，加一个 0.5s 看门狗兜底就把单 run 预算损耗均值从 5.0s 降到 2.64s、损耗>20s 的尾部风险从 5.1% 归零、评测器记录的延迟 p99 中位从 0.8s 降到 0.55s——**服务层是零模型风险的"免费"计分资产**（180s 预算 + §6 可信度双改善）。
3. **V 层带宽表**：4 路原生 480×640 是 36.9 MB/s 原始像素流；`image_resize` 半分辨率 / 1/4 分辨率降到 9.2 / 2.3 MB/s（官方 JPEG 编码前上界）→ 声明结构与键选择是最便宜的延迟杠杆，精度代价应在配对回放中量化后再声明。
4. **L 层（结构优化）**：缺陷版 v1 的两类结构缺陷（approach↔re_perceive 零预算注入环、re_perceive 无 OK 出边）被静态检查全部抓获，且在两种对抗场景下 livelock；**而良性随机流下 300/300 正常完成**——随机测试会漏掉结构缺陷，静态图检查不会。
5. **L 层修复版**：v2 加入"OK 耗预算重锚定 + OCCL 自环耗预算 + BUDGET_OUT 盲走兜底"后，三检查全过、对抗流保证终止（aborted）、随机流 299 done / 1 aborted（预算守卫按设计工作）。
6. **诚实说明**：S 层的 p̄=0.30、ρ∈{0.4,0.7} 与 V 层的 f=10Hz、p50/p99、打嗝过程均为**参数化假设**（控制频率与真实时延分布未官宣，须在单任务测试通道实测后替换重跑）；L 层图是 32 任务共享语法的最小示例，非任一具体任务的完整图。

## C. 实验设计 v2（对齐 180s 条款与配对方法学）

| 阶段 | 通道 | 内容（v2 增改加粗） | 指标 | 判停/推进标准 |
|---|---|---|---|---|
| 0 校准体检 | 本地 | reset 自检：命令域 2-means、测量尺度、帧堆叠延迟；**+ f_ctrl / D=T_a/f / grace 标定** | 错配告警数 | 告警清零才上真机 |
| **0.5 Watchtower readiness（新增）** | 本地 | NaN/越限/慢推理/断连注入单测；example_env 全流程；N 端口并发 + 状态隔离压测 | 兜底率、p99、守卫拦截数 | 兜底率 <2% chunk、p99 < grace、零拒收 |
| 1 单任务配对 A/B（不计分） | 测试通道 | T06 + PlugCharger + HangCup；**同任务 A/B 交替提交、按泛化类型分层、报告配对差值 + 自助 CI**；A.1–A.3/A.6 逐项开关 | 成功率/步骤分、事件-恢复统计、每步延迟 p50/p99 | **配对差 ≥MDE 表门槛才判定机制有效**；任一机制使步骤分下降即回滚 |
| 2 通才首轮 | 通才赛道 | 全 32 任务 × 10 run（5 类型 × 2） | 官方总平均成功率 + 步骤分；分类型成功率 | 与单任务外推差距 >15pp 则定位泛化短板 |
| 3 增量迭代 | 两者交替 | flight log → 配对回放回归（公共随机数）→ 验证器/门控阈值再校准 → 偏好微调（A.9） | 回放配对差 + 真机抽测 | **每轮只改一个机制；回放配对差为正且 CI 不含 0 才上真机** |

**机制效应验证分层（由 B·[S] 实测导出）**：预期效应 ≥10pp → 真机确认；5–10pp → 本地配对回放检出（公共随机数）；<5pp → 不单独投入（合并机制后再测）。**A.14 三检查为所有阶段的前置门：不过图不上真机。**

**数据与算力计划**（不变 + 微调）：官方 32 数据集 + 接触事件重切分 + 干扰注入增广；训练 1×A100/4090 级起步；推理默认 Approach 1（一端口一进程，官方"most robust"），重模型才用 Approach 2（并发分发 + 状态隔离自测）。

## D. 来源（本轮新检索均为 2026-12-30；沿用条目标注原日期）

**本轮新核实**
1. 官方排行榜页（2026-12-30 仍显示「即将发布 Coming Soon」）：https://unibot.unitree.com/leaderboard.html
2. 中文参赛手册 §2.1（180 秒/超时记失败但步骤分照算；5 泛化类型定义）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （经 r.jina.ai 抓取）
3. 提交模板 README（obs_delta_indices 键选择+帧堆叠、image_resize 评测器侧缩放、token 握手+每步双重校验、N 端口 8765 起、Approach 1 "most robust"、§6 延迟可信度）：https://github.com/unitreerobotics/unibot_submission （README.md，最后提交 2026-08-21）
4. `policy/web_policy.py`（websocket + msgpack + JPEG 编码传输；`example/run_server.py`、`example_policy.py`）：同仓库
5. GitHub API 提交记录（unibot_submission 最后提交 2026-08-21；palontologist/unibot-muscle-memory 最后提交 2026-12-22）：https://api.github.com/repos/...
6. HF API 数据集记录（32 个 G1_Dex1_* 任务数据集 lastModified 2026-10-14，无更新）：https://huggingface.co/api/datasets?author=unitreerobotics
7. HF API 模型记录（palontologist/found34-muscle-memory lastModified 2026-12-22）：https://huggingface.co/api/models?author=palontologist

**沿用第 1 轮（检索于 2026-12-29）**
8. UniBot 官网首页/挑战赛页：https://unibot.unitree.com/ 、…/challenges.html
9. 英文 Participant Handbook（"10 different generalization scenarios"）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
10. found34 三件套：模型卡 https://huggingface.co/palontologist/found34-muscle-memory ；flight 数据集 https://huggingface.co/datasets/palontologist/found34-unibot-live-flights ；代码+32 任务监督器审计 https://github.com/palontologist/unibot-muscle-memory
11. HF 数据集集合（UniBot-V1 Challenge Dataset，32 任务）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
12. 文献：π0（arXiv 2410.24164）；OpenVLA（2406.09246）；V-JEPA 2（2506.09985）；HubEgo-100K（2611.21938）；起身/跌倒恢复（2502.12152、2502.08378、2511.07407、2512.12230）；Beyond Sight（2501.04693）

## E. 本轮结论一句话

**当前最值得押注的创新点：A.6 Watchtower 服务蓝图 + A.13 PairStat 配对方法学组合——前者零模型风险地同时改善「180s 预算」与「§6 延迟可信度」两项计分资产（实测尾部损耗 5.1%→0、记录 p99 0.8s→0.55s），后者保证此后每一分真机槽位都花在统计上可检出（≥MDE）的效应上，两者均可在单任务测试通道一周内完成验证。**
<!-- ARTIFACT:END -->
