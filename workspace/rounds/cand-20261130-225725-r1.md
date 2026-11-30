<!-- IDEA:START -->
**灵感词**：长期记忆、动态避障、通用机器人平台

**继承关系**：状态文件上一轮为第 6 轮（灵感词：实时性/边缘计算/云边协同，IP-U-01~19 有效 17 项）。本轮为第 7 轮，在其上「深化+修剪」：

1. **新增 IP-U-20「服务级分层长期记忆系统」（P1）**：官方提交接口的 `reset()` 钩子（README §1：每集开始调用一次、清除 per-episode 状态，F60①）把「episode 边界」从猜测变成显式信号——长期记忆从学术概念落到一个官方承认的生命周期钩子上；且接口明文存在「per-episode state」概念，服务跨集持久被架构性承认。
2. **IP-U-15 并入 IP-U-20（修剪 1 项）**：剧本库本质是预计算的「情节记忆」（L3 预演层），单列无谓——新增 1、修剪 1，有效仍 17 项。
3. **IP-U-13 升格改名**：「意图感知碰撞护栏」→「预测占据动态避障层」：静态球-AABB → TTC 门控 + CBF-QP + 三级阶梯 + 运动物体拦截（ConveyorSorting 是 32 任务实项，避障对象从人扩展到带速物体）。
4. **IP-U-19 重大修正**：unibot_submission README 精读证明 `action_chunk_size=T_a` 是 **metadata 自报字段（int ≥1，模板例 8）**，推翻上轮 F15「T_a 固定」假设——反应时延界从常量变成设计变量 L_react(T_a)，T_a* 扫描进 E25，§2.10 升级为 §2.13。
5. **IP-U-14 门全开**：UnifoLM-WLA-1.0-Base（2026-09-28 发布）**gated=False**（连接受条款都不需要）——开放问题 18 彻底关闭；config.yaml 实证动作专家 DiT-L 仅 **4 步推理**（T_infer 下修，R-U-33 饥饿风险降级）+ `max_delay=10` 待证（开放问题 27）。

**直觉与动机**：

1. **「长期记忆」→ 评测服务是一个跨 episode 持久进程，记忆是免费的、合规风险最低的测试时适应通道。** 官方 32000 episodes 只教「平均分布的世界」，自己的失败记忆是唯一在线私有数据；每任务多集评测 ⇒ 同任务的失败签名/干扰模式/物体实例位姿会重复出现。arXiv 2611 记忆簇（Mem-TTT 2611.35793、M²AdaptVLA 2611.34560、KeyMemVLA 2611.32081、TEEM 2611.37109、MotionMEM 2611.36715、MXI-MemICL 2611.32564 等 12 篇，F61）**全部在「模型内」做记忆**（TTT 快权重/上下文检索）：占上下文、读慢、有灾难遗忘、动权重。没有人用评测钩子在「服务级」做记忆：读预算 <1ms、不碰 6B 权重、reset() 即边界、统计先验形态（合规保守）——矩阵空白格③。LEAF（2611.36670）证明「重试+利用自身失败」是评测提升的真实来源，为 IP-U-20 的得分价值提供文献背书。
2. **「动态避障」→ 承接第 6 轮「防御必须预测式」，补上「预测之后怎么办」：从离散保护原语升级为连续避障阶梯。** SSM 外推→预测占据（不确定膨胀）→ TTC 门控（<0.8s 才激活，防抖）→ 梯1 chunk 内 CBF-QP 修正（ee 模式下直接改 `action.*_ee_pose_gripper_base` 目标，≤1.5ms）→ 梯2 保护行为原语（承前 IP-U-04）→ 梯3 SafeHold⊕TailContinue（承前 R-U-34）。上轮证明反应式防御在情景 A 物理不可行，本轮的 T_a 自报修正让预测窗口变成可调参数：T_a 小 ⇒ 准反应式窗口重开，避障与 §2.13 联动设计。ConveyorSorting 把避障从「人」扩展到「运动物体拦截」：导引点 = p_obj + v_obj·(t_reach+Δ)，速度不可辨识时退静态尝试（部分分 > 零分）。
3. **「通用机器人平台」→ 平台不变表示是跨端数据的入场券，而官方 README 亲自背书了这条路。** 接口 obs/action 均含 `*_ee_pose_gripper_base`（xyz+rpy，base 参考系，F60②），中间表示（SSM/KG/记忆/避障）全部可定义在平台无关坐标系；平台相关项只剩 54→23/21 投影 + 限位表 + 元数据声明。官方 README 明示「双指夹爪+多种五指灵巧手、跨任务与末端泛化」（F59）——跨端共训从「我们的私有策略」升为「官方路线」，IP-U-14 配比修订的依据链闭合；TCP4D（2611.23143）的工具中心点统一表示、OmniAct（2611.33158）的跨具身规模化均为表征层参照。战略收益：记忆/避障/KG/服务架构随平台全部复用（UniBot-V2/新机型只换投影+限位表）。

**关键洞见**：本轮三个词指向同一个被所有人忽略的事实——**评测接口本身是可设计的**：T_a 自报（反应速度自己定）、obs_delta_indices（观测子集与历史堆叠自己选）、image_resize（带宽自己裁，111→28MB/s）、reset()（记忆边界官方给）。权重 gated=False 人人可得、DiT 专家只有 4 步推理之后，模型与算力都不再稀缺；把元参数调到与自家服务架构共振（T_a*×滚动计划×TTC 避障×分层记忆）就是榜差。第 6 轮说「服务架构就是模型」，本轮补全：**元数据也是模型的一部分**。

**本轮最大风险**：①**跨集记忆的规则口径**：接口未禁止 ≠ 规则允许，手册仍 302 读不到（F55）——保守按「统计先验」设计 + 首集纯观测 + 按指令哈希分层（R-U-35）；②**max_delay=10 语义未证**：若是训练期帧偏移增广上界，则 T_a*/obs 声明要与之联动；若不是，滚动计划的观测陈旧度无底座背书（开放问题 27）；③**CBF 抖动**：感知噪声→约束振荡→梯1 反复切换（R-U-36，E29 验证）；④T_infer≈150ms 仍是 config 反推（DiT-L×4），未实测——E27 mock 网格不变，E25 首日校准。

**一句话押注**：押 **IP-U-20（服务级分层长期记忆）× IP-U-19（元数据-服务协同：T_a 自报 + 滚动计划）**——权重完全开放、DiT 专家仅 4 步推理之后，稀缺的不再是模型而是「把官方给的 reset() 钩子变成跨 episode 失败记忆、把 T_a 从常量变成与滚动计划共振的设计变量」，这两件事都写在官方 README 里、却没有一篇文献做过（矩阵空白格③④），先做先得。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 7 轮（灵感：长期记忆 / 动态避障 / 通用机器人平台）

> 轮次说明：上一轮为第 6 轮（实时性/边缘计算/云边协同，有效 17 项）。本轮「深化+修剪」：新增 IP-U-20（服务级分层长期记忆）；IP-U-15 并入 IP-U-20（剧本库=预演记忆层）；IP-U-13 升格「预测占据动态避障层」；IP-U-19 因「T_a 自报」修正反应时延模型（§2.13 修正 §2.10）；IP-U-14 因 WLA-1.0-Base gated=False 门全开。有效仍 17 项。§2.1~2.12、E1~E27、R-U-01~34 承前有效（E25 升级），不再重述。

## 0. 本轮核查更新（新增 F54~F64，均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F54 | challenges.html 复查：32 任务 / 32000 episodes / 169 小时、七步参赛流程、「评测系统自动连接你的模型服务、真机测试」——与 F46 一致（页脚 © 2026 UniBot World Challenge） | https://unibot.unitree.com/challenges.html |
| F55 | leaderboard.html 仍「Coming Soon」；runs.html 返回 HTTP 567；手册仍 302 登录墙（→accounts.feishu.cn）——榜单头部方案仍无法从官网验证 | leaderboard.html / runs.html / curl -I |
| F56 | HF collections 复查：列表 API 返回 10 个集合；UniBot-V1 Challenge Dataset = 32 项、全部 G1_Dex1_*（与 F47 名单逐项一致）；UnifoLM_G1_Dex1_Dataset = 110 项（F47a 复核）。注：今日列表未见 Dex3/Brainco/Z1_Arm 独立集合（上轮 F47a 的 13 集合口径应以今日 10 集合为准，跨端引用改按数据集粒度） | HF collections API（list + detail） |
| F57 | **UnifoLM-WLA-1.0-Base（2026-09-28 发布，212 下载）详情 API：gated=False、license apache-2.0**——无需任何条款接受，开放问题 18 彻底解除；文件含 config.yaml / dataset_statistics.json / tokenizer（chat_template） | https://huggingface.co/api/models/unitreerobotics/UnifoLM-WLA-1.0-Base |
| F58 | **config.yaml 实证底座规格**：framework=QwenMMDiT（Qwen-VL 骨干 + flash_attention_2）；动作专家 DiT-L（16 层、hidden 1024、cross_attn 2560）：**action_dim=54、action_horizon=30、num_inference_timesteps=4、max_delay=10**；robot_state_projector input_dim=120；dataset_statistics.json 含 UnifoLM_G1_Dex1 动作/状态统计 | 同上 config.yaml |
| F59 | **unifolm-wla README + 项目页**：6B 参数、≈2500h 真机数据、**单模型 64 任务（桌面+全身）**、「双指夹爪+多种五指灵巧手、跨任务与末端强泛化」；ER-1=Embodied Reasoner（5M+ 样本、16 基准 7 项开源第一、含 future dynamic-region prediction）；时间线：ER-1/ER-Flow 权重 9-11、WLA-1.0-Base+微调代码 9-28；docs 仍 4 份无部署文档（F50 复核） | https://github.com/unitreerobotics/unifolm-wla · https://unigen-x.github.io/unifolm-wla.github.io/ |
| F60 | **unibot_submission README 全文精读（339 行，v2）**：①`reset()` 钩子「每集开始调用一次、清 per-episode 状态」=显式 episode 边界，接口承认服务跨集持久；②动作目录：shared=左右夹爪[1]×2+**pivot[7]（下躯干/支点目标）**，joint 模式=双臂[7]×2 ⇒ **23 维/步**（「23 维接口」实锤），ee 模式=双 `*_ee_pose_gripper_base`[6]×2 ⇒ 21 维/步；③**`action_chunk_size`=T_a 是 metadata 自报字段（int ≥1，模板例 8）——F15「T_a 固定」被修正**；④`obs_delta_indices` 键=观测过滤（只传声明的键）、值=帧偏移堆叠（≤0、严格递增、不足补首帧）；⑤`image_resize` 评测端代为缩放后下发；⑥`observation.language` 集内不变、无时间轴；⑦token 双重校验（handshake + 每步 meta.token）；⑧PolicyService：策略类实例化于选手机、评测端为 client | https://github.com/unitreerobotics/unibot_submission（README.md §1~§4） |
| F61 | **arXiv 长期记忆簇（12 篇，2611.*）**：Mem-TTT 2611.35793（预训练 VLA 插件式情景记忆/测试时训练）、M²AdaptVLA 2611.34560（多模态记忆+预测式测试时适应）、TEEM 2611.37109、KeyMemVLA 2611.32081、MotionMEM 2611.36715、MXI-MemICL 2611.32564、LEAF 2611.36670（失败自修评估：重试+利用自身失败可提升）、Stage-by-Stage 2611.35981、RoboHarness 2611.34778 / 2611.32016、2611.34014、2611.31240——**全部为模型内记忆，无服务级/reset() 通道** | arXiv API |
| F62 | **arXiv 动态避障簇**：BARE 2611.32642（人形反射规避）、Humanoid Dodgeball 2610.40003（快速动态避障）、VLA-Stem 2610.37378（VLA 轻量安全外挂）、CBF 系 2611.01814 / 2610.24149 / 2611.21309 / 2611.12378——均为全身运动控制或规划层，无固定接口 chunk 评测约束 | arXiv API |
| F63 | **arXiv 跨具身簇**：OmniAct 2611.33158（One Policy, One Million Embodiments）、RoboMorpher 2611.24816（形态表征扩展）、FunGrasp-Zero 2611.29195、TCP4D 2611.23143（工具中心点统一跟踪生成——平台不变表示参照）、Co-World Model 2611.34302、2611.30667（门控 LoRA 专家持续学习） | arXiv API |
| F64 | unibot_submission 仍 v2（2026-08-21）；unifolm-wla pushed 2026-09-29（279★）；unitree_robotskills pushed 2026-11-30（33★，F49 复核） | GitHub API |

**上一轮结论存废**：F45~F53 复查成立（F54/F55/F56/F64）；**开放问题 18 彻底解除**（gated=False，F57）；**F15 重大修正**（T_a 为自报字段，F60③）；**开放问题 24 部分解除**（reset() 显式边界，F60①）。新增开放问题 25~27（§7）。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 长期记忆 | reset() 显式边界（F60①）；2611 记忆簇全在模型内（F61）；语言集内不变（F60⑥） | 服务是持久进程 ⇒ 记忆=免费测试时适应：L0 工作/L1 情景/L2 语义/L3 预演四层，reset() 即边界、指令哈希即索引 | IP-U-20 新增；IP-U-15 并入 |
| 动态避障 | 预测式防御结论（承前 §2.10）；T_a 可调（F60③）；pivot[7] shared 键（F60②）；ConveyorSorting 在任务清单（F56）；BARE/Dodgeball/VLA-Stem（F62） | 避障=预测占据+TTC 门控+chunk 内 CBF-QP 修正+三梯级+运动物体拦截；对象=干扰者+带速物体 | IP-U-13 升格；IP-U-04 梯级统一 |
| 通用机器人平台 | 官方 README 跨末端泛化背书（F59）；obs/action 均含 EE 位姿（F60②）；OmniAct/TCP4D（F63） | 平台不变表示：中间量全在桌面/物体中心系+EE 位姿；平台相关只剩 54→23/21 投影+限位表+元数据 | §2.16；IP-U-14 配比修订 |

## 2. 定量推导（承前 §2.1~2.12；本轮 §2.13~2.16，其中 §2.13 修正 §2.10）

### 2.13 反应时延界 v2：T_a 是设计变量（修正 §2.10）

```text
L_react(T_a) = T_a_remaining/f_s + Δ_net + T_infer + T_first_step
关键修正（F60③）：action_chunk_size=T_a 是我们 metadata 里的自报字段（int ≥1，模板例 8）
⇒ §2.10 的情景 A/B 只是设计空间两端点，不是给定条件：
  T_a=30（1.0s）：刷新慢、推理摊薄——承前最坏 2.3s 的情景
  T_a=8（0.27s）：刷新快 3.75×，单位时间推理次数 ×3.75
滚动计划（§2.11）隐藏 T_infer 后，T_a 的真实代价只剩推理占空比与网络往返：
  占空比 D = T_infer/(T_a·f_s⁻¹)；D≤1 零 stall；D>1 饥饿（R-U-33，ER-1 小头备臂）
  T_a* = argmin { L_react(T_a) : D(T_a) ≤ 1 }；建议从 8~12 起测
    （与 config max_delay=10 的「训练期帧偏移上界」假说吻合，开放问题 27）
数字：T_infer≈150ms（DiT-L×4 从 config 反推，F58，待 E25 实测）、f_s=30
  ⇒ T_a≥5 即零饥饿；T_a=8 无流水线最坏 ≈ 0.27+0.27+0.15 ≈ 0.69s，
    有滚动计划 ≈ 0.27+Δ_net+边缘核 —— 比 T_a=30 的 2.3s 缩短 3~4×
Δ_net 组成：下行 obs（带宽由 image_resize/obs_delta_indices 决定）+ 上行 action
  （≤23×T_a×4B <1KB，可忽略）+ 序列化。下行：原生 4 相机 4×640×480×3≈3.7MB/帧
  ⇒ 高频调用下逼近千兆线速；image_resize [240,320] ⇒ ≈0.92MB/帧（÷4）——
  **带宽是一等公民元参数**（IP-U-05 首日清单）
防御设计联动：T_a 小 ⇒ 预测窗缩短、准反应式（梯1/梯2 逐步可行）重开；
  E29 按 T_a∈{8,30} 分档重跑避障消融。
```

### 2.14 服务级分层长期记忆（IP-U-20 的预算账）

```text
L0 工作记忆（集内，秒级）：SSM 状态/槽位/计划队列——已有 IP-U-02/19，μs 级
L1 情景记忆（跨集，episode 粒度）：reset() 触发 episode_id++（F60① 显式信号）
   摘要 = (instruction_hash, 对象清单, keyframes, 结果估计, 失败签名, 干扰者统计)
   写：下集 reset() 到来时异步落盘 O(10KB)/集，不阻塞服务
   读：开局 embedding NN（≤1e3 条，GPU）< 1ms —— 与 §2.12 边缘核预算兼容
L2 语义记忆（永久）：OG-KG 属性/程序卡（IP-U-16 即本层，μs 查表承前）
L3 预演剧本（预计算）：孪生批量预演「状态→top-k 策略」查表（原 IP-U-15 并入）
证据流用途：①L1 失败签名/抓取偏置 → 策略先验与初始位姿（贝叶斯收缩，IP-U-08）
   ②L1 干扰者行为统计 → SSM 外推参数（IP-U-04/13：干扰若脚本化重复则外推收益放大）
   ③L1 失败签名 → IP-U-03 数据引擎（在线私有数据，官方 32000 episodes 之外唯一来源）
   ④L3 查表 → 原重排接口
合规设计：接口明文存在「per-episode state」概念（reset() 的语义对象），跨集状态
   未被禁止；保守起见记忆只做「统计先验」形态，不做黑盒 test-time 训练/权重更新
   （规避规则灰区；规则口径待手册，开放问题 24 改写）
容量：评测期每任务 O(10) 集、32 任务 ⇒ L1 ≤ 1e3 条，NN 检索与存储均免费量级。
```

### 2.15 预测占据动态避障（IP-U-13 的三级阶梯）

```text
预测占据：SSM 外推干扰者/运动物体 ō(t+k), k∈[0, 0.5s]；不确定膨胀
   O_inflate(t+k) = ō(t+k) ⊕ B(k_σ·σ_v·k)（95% 包络，点估计换成包络防漏检）
TTC 门控：仅当 min_k d(arm_capsule(t+k), O_inflate(t+k)) / ‖v_rel‖ < θ_ttc=0.8s
   才激活——远处人体不触发，防抖（R-U-36 的第一道闸）
三级阶梯（替代上轮二元 void/SafeHold，削 R-U-34 过度失效）：
   梯1（TTC<0.8s）：chunk 内修正——ee 模式直接改 action.*_ee_pose_gripper_base 目标
      （CBF-QP：任务空间降维 EE+肘点，warm-start ≤1.5ms，23 维限位约束 F60②）；
      激活时顶替静态校验预算，边缘核合计仍 ≤10ms
   梯2（TTC<0.4s 或 QP 不可行）：保护行为原语（承前 IP-U-04：护物/减速/暂停伸取/回中）
   梯3（违反持续 >2 chunk）：SafeHold ⊕ TailContinue（承前 R-U-34）
运动物体拦截（ConveyorSorting，F56 任务清单实项）：
   导引点 = p_obj + v_obj·(t_reach+Δ)；v_obj 由 SSM 滤波（过程噪声 σ_proc）；
   速度置信 <θ_v 时退静态抓取尝试（部分分 > 零分，R-U-37）
pivot[7]（F60② shared 键实锤）：梯2 的回中/护物可用下躯干位移放大规避幅度
   （platform 视角：pivot 是第 23 维里的「全身豁免权」）
对照：BARE(2611.32642) 反射规避、Dodgeball(2610.40003) 快速避障、
   VLA-Stem(2610.37378) VLA 安全外挂——均无「固定接口 chunk 评测」约束（§3 矩阵 v4）。
```

### 2.16 平台不变表示（「通用平台」词的收敛）

```text
全部中间表示定义在平台无关坐标系：桌面/物体中心系 + 官方双端 EE 位姿
   （obs 与 action 均含 *_ee_pose_gripper_base = xyz+rpy，base 参考系，F60②）
平台相关项收敛到三处：①54→23/21 投影（IP-U-17，E23 验证 joint=23 / ee=21 双候选）
   ②限位/速度表（JointValidity）③元数据声明（obs 子集/分辨率/T_a）
官方背书：README 明示「双指夹爪+多种五指灵巧手、跨任务与末端强泛化」（F59）
   ⇒ 跨端共训从「表征辅助」升为「官方路线」——IP-U-14 配比修订依据链闭合；
   TCP4D(2611.23143) 的 TCP 统一表示、OmniAct(2611.33158) 跨具身规模化 = 表征层参照
战略收益：SSM/KG/记忆/避障/服务架构全部随平台复用——UniBot-V2 或新机型只换
   投影+限位表+元数据（「平台=可替换投影层」），本轮投入不折旧。
```

## 3. 研究空白矩阵 v4（新增 ~15 篇；承前结论不变：无 ≥3 命中）

约束口径承前：**C1** 固定接口 chunk 评测；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文簇 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| 记忆簇 6 篇（Mem-TTT 2611.35793 / M²AdaptVLA 2611.34560 / KeyMemVLA 2611.32081 / TEEM 2611.37109 / MotionMEM 2611.36715 / MXI-MemICL 2611.32564） | ✗ | ✗ | ◐ | ✗ | ◐ | 全部模型内记忆（TTT 快权重/上下文）——无服务级、无 reset() 通道、不碰评测 API |
| 2611.36670 LEAF | ✗ | ✗ | ◐ | ✗ | ◐ | 评估「重试+自身失败利用」提升——IP-U-20 得分价值的文献背书，非方法 |
| 记忆簇其余（2611.35981 / 2611.34778 / 2611.32016 / 2611.34014 / 2611.31240） | ✗ | ✗ | ◐/✗ | ✗ | ◐ | 长时程编排/agent harness/小样本模仿——单一维度借鉴 |
| 避障簇（BARE 2611.32642 / Dodgeball 2610.40003 / VLA-Stem 2610.37378 / CBF 系 2611.01814·2610.24149·2611.21309·2611.12378） | ✗ | ✗ | ◐/✗ | ✗ | ◐ | 全身反射规避/快速避障/VLA 安全外挂——运动控制或规划层，无 chunk 评测接口 |
| 跨具身簇（OmniAct 2611.33158 / RoboMorpher 2611.24816 / FunGrasp-Zero 2611.29195 / TCP4D 2611.23143 / Co-WM 2611.34302 / 2611.30667） | ✗ | ✗ | ◐ | ✗ | ◐ | 形态表征/TCP 统一表示——表征层参照，无评测协议 |

**矩阵结论 v4**：仍无 ≥3 命中；**C3∩C4、C1∩C4 依然为空**。空白格更新为四个：①「官方开源底座→挑战赛接口适配」（承前，IP-U-14/19）；②「评测 API 调度节奏未知下的提交级服务架构」（承前，IP-U-19）；③**「reset() 评测协议下的服务级跨 episode 记忆」**——文献全在模型内做记忆（F61），没人用评测钩子做服务级记忆（IP-U-20 独占）；④**「T_a 自报下的 L_react 设计空间 + 元数据带宽杠杆」**——T_a/obs 子集/分辨率全是自报字段（F60），无文献把元参数当作策略设计变量（IP-U-19/05）。

## 4. 创新点清单 v7（17 项有效；★=本轮深化/改写）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v7 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | 不变 |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | ★ 增设摘要线程：集末输出 L1 情景记忆条目（§2.14）；外推参数接受 L1 干扰统计回流 |
| IP-U-03 | 失败挖掘 + 语言改写数据引擎 | P0 | ★ 接入 L1 失败签名自动入库（记忆→数据闭环，评测期在线私有数据唯一来源） |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | ★ 防御阶梯与避障梯级统一：保护原语=梯2（§2.15）；T_a 小时准反应式窗口重开，E29 分档验证 |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | ★ 首日清单升级：T_a∈{8,15,30} 扫描、obs_delta_indices 最小声明、image_resize [240,320] 带宽对照、max_delay 语义试探 |
| IP-U-07 | 子目标进度判别器 | P2 | 不变（结果估计供 L1 摘要） |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | ★ L1 证据流接入后验更新：策略候选后验按集迭代（收缩先验防 R-U-35） |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ 新增职责：E28~E30 的 reset 注入/干扰轨迹库/传送带模拟平台 |
| IP-U-10 | sim-to-real 排序风险控制与提交策略 | P1 | 不变 |
| IP-U-12 | 暴露时间最小化 + 步效塑形 | P1 | 不变（T_a* 调优即宏观暴露控制，与 §2.13 衔接） |
| IP-U-13 | ★ 预测占据动态避障层（原：意图感知碰撞护栏） | P1 | 升格重写见下 |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | ★ WLA-1.0-Base gated=False 门全开（F57）；T_infer 下修（DiT-L×4，F58）；跨端共训升格官方路线（F59），配比：挑战 32 + Dex1 族 110 项为主 + DiverseManip 多样性 + WBT 全身辅助，跨端（Brainco/Dex3/Z1/R1）按 §2.16 以 EE 轨迹形态升为共训语料 |
| IP-U-16 | 跨任务操作知识图谱 OG-KG | P1 | 定位改写为 L2 语义记忆层（本貌不变，μs 查表承前） |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | ★ E23 扩展为 joint(23)/ee(21) 双控制空间候选（F60②）；ee 模式是梯1 CBF-QP 的直接作用面 |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v4（§3）：新增空白格③④ |
| IP-U-19 | 云边协同双速服务架构 | P0 | ★ T_a 自报修正：L_react(T_a) 设计空间 + T_a* 扫描（§2.13/E25）；image_resize 带宽杠杆；max_delay 假说挂钩 θ_serve |
| IP-U-20 | ★ 服务级分层长期记忆系统（新增；并入原 IP-U-15） | **P1** | 重写见下 |
| ~~IP-U-06~~（并入 17） / ~~IP-U-11~~（退役） / ~~IP-U-15~~（并入 20） | — | — | 承前+本轮 |

### IP-U-20 ★ 服务级分层长期记忆系统（新增 P1，并入原 IP-U-15）

- **动机**：F60①（reset() 显式边界+服务跨集持久被接口承认）+ F61（文献全在模型内做记忆，无服务级先例）+ LEAF（2611.36670：重试+利用自身失败可提升）。官方 32000 episodes 教的是「平均世界」，自己的失败记忆是评测期唯一在线私有数据；每任务多集评测 ⇒ 失败签名/干扰模式/物体实例位姿重复出现。
- **与现有方案差异**：Mem-TTT/M²AdaptVLA 等做模型内记忆（快权重/上下文，占算力、有遗忘、读慢）；本项做服务级：L0 工作/L1 情景/L2 语义/L3 预演四层（§2.14），不碰 6B 权重、读预算 <1ms、reset() 即边界、统计先验形态（合规保守）。原 IP-U-15 的剧本库=L3 预演层，原重排接口不变。
- **技术可行性**：高（纯工程+孪生验证）；核心不确定 = 跨集记忆的规则口径（开放问题 24 改写）与归因正确性（R-U-35）。
- **所需资源**：RAM/SSD（≤1e3 条 ×10KB）、embedding 索引（免费量级）、IP-U-09 孪生（E28/E30）；无新算力。
- **落地步骤**：①reset() 钩子接 episode_id；②SSM 摘要写线程（集末异步落盘）；③开局检索+贝叶斯收缩先验（IP-U-08）；④干扰者统计→SSM 外推参数回流（IP-U-04/13）；⑤E28 归因验证→E30 消融后决定是否全量开启。
- **风险**：R-U-35（归因错误/负迁移）、R-U-38（服务重启丢态）。

### IP-U-13 ★ 预测占据动态避障层（升格重写）

- **动机**：承前 §2.10（反应式防御物理不可行）＋T_a 可调（F60③）＋ConveyorSorting 实项（F56）——避障对象从「人」扩展到「运动物体」，防御粒度从「事件→原语」细化到「连续轨迹修正」。
- **与现有方案差异**：上轮 CollisionShield=静态球-AABB 事后校验；本版=SSM 预测占据（不确定膨胀）→TTC 门控→梯1 chunk 内 CBF-QP（ee 目标直改，≤1.5ms）→梯2 保护原语→梯3 SafeHold⊕TailContinue 三级阶梯；拦截模式处理带速物体（导引点=p+v·t，置信门退静态）。
- **技术可行性**：中高（QP 降维+warm-start 工程成熟；不确定=感知噪声下抖动，R-U-36）。
- **所需资源**：SSM 外推（已有）、ee/joint 双空间投影（IP-U-17/E23）、E29 孪生干扰轨迹库。
- **落地步骤**：①TTC 门控+包络膨胀；②CBF-QP 降维核（EE+肘点）；③梯级状态机（滞后阈值）；④拦截模式（ConveyorSorting 专项）；⑤E29 消融定参（θ_ttc、θ_v）。
- **风险**：R-U-36（抖动/不可行降梯）、R-U-37（速度不可辨识）。

### 其余项 v7 修订摘要

- **IP-U-05（P1）**：首日实测清单升级为「元参数五件套」——Δ 分布直读日志、T_a∈{8,15,30} 三档扫描（每次预约合法改 metadata）、obs_delta_indices 最小声明（只传必需键）、image_resize [240,320] 带宽对照（111→28MB/s 量级）、超时行为观察；替换语义探测仍锁赛末。
- **IP-U-14（P0 门）**：开放问题 18 关闭（gated=False，F57）；微调用官方 train_action_expert 配方承前；跨端数据升格（§2.16）。
- **IP-U-19（P0）**：承前双速架构不变；本轮新增 T_a* 设计变量（§2.13）、带宽杠杆、max_delay 假说（开放问题 27）挂钩 θ_serve 与 obs 声明。

## 5. 算法骨架（Policy_Step v7；★=本轮新增/改写）

```text
Algorithm: ★MemoryManager_v7（事件驱动 + 异步线程；服务级，不占边缘核预算）
Input: reset_signal, obs, SSM_t, mem_store(L1/L3), priors
1.  on reset():  episode_id += 1; SSM.reset()
2.    ctx ← mem_store.load(instruction_hash(obs.language))      # L1/L3 开局检索 <1ms
3.    priors ← Shrink(ctx.priors, τ_decay)                      # 贝叶斯收缩（R-U-35）
4.    playbook_topk ← L3.Lookup(SSM_state_vec)                  # 原 IP-U-15 接口
5.    grasp_offsets, interferer_stats ← ctx                     # 下发 SSM/抓取偏置
6.  on episode_end(=下次 reset 前最后一次出队): AsyncWriter.persist(
      summary: keyframes, outcome_est(IP-U-07), failure_signatures,
      interferer_stats)                                         # O(10KB) 异步落盘
7.  on failure_signature: enqueue → IP-U-03 数据引擎

Algorithm: ★EdgeKernel_v7（每个 get_action；确定路径 ≤10ms 不变）
1-6.  承前 v6（Δ 直读 / SSM 更新 5–10Hz / 事件失效+滞后 / 队列 / SafeHold⊕TailContinue）
7.    chunk ← CollisionShield_static(chunk)                     # ≤2ms（承前 IP-U-13 静态部分）
7.5   if TTC(chunk, Ō_pred) < θ_ttc:                            # ★ 预测占据（§2.15）
          chunk, ok ← CBF_QP(chunk, Ō_inflate)                  # ≤1.5ms，ee 目标直改
          if not ok: chunk ← 原语(梯2); if 持续>2chunk: 梯3
8.    chunk ← JointValidity(chunk, s0, F27, prev_tail)          # <1ms（承前）
9.    chunk ← Resample(chunk, T_a)                              # MinJerk+接缝 <1ms
10.   LogStep(Δ, τ_stale, T_a, TTC_events, mem_hits, ...)       # IP-U-05/08
11.   return chunk

Algorithm: AsyncWorker_v7（云层；对 v6 增量）
1-8.  承前 v6（滚动计划/SSM 预测末态/骨干缓存/54→23 投影/入队）
9.    生成期同样过梯1 预计算；开局消费 MemoryManager 下发的 priors/playbook_topk
# Policy_Step_v7 = MemoryManager_v7 ∥ EdgeKernel_v7 ∥ AsyncWorker_v7
# metadata 声明模板：obs_delta_indices 最小键集+偏移 ≤max_delay 假说上界；
# image_resize [240,320]；action_chunk_size=T_a*（E25 扫描后锁定）
```

## 6. 实验设计（E1~E27 承前；E25 升级；新增 E28~E30）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E25 首日实测（升级） | IP-U-05/19 | 第 1~2 次预约以观测+元参数扫描为主：自家日志记录 Δ 分布与超时行为；**T_a∈{8,15,30} 三档 metadata 扫描**；image_resize 开/关带宽对照；max_delay 语义试探（声明 [-10,0] 偏移看是否异常）；赛末低风险 episode 才做替换语义探测 | Δ 直方图、T_a*-L_react 曲线、带宽实测、替换语义 | Δ 落入 §2.8 情景；锁定 T_a* 与 θ_serve 初值；验证 §2.13 不等式 |
| E28 边界检测与记忆归因 | IP-U-20/09 | 孪生注入 reset（位置重采样/物体替换/干扰重现）；主检测=reset() 钩子，备检测=SSM 瞬移（≥70% 跟踪物一步位移 >0.5m 且违背速度先验）；跨集归因按 instruction_hash 分层 | episode 分割查准/查全、归因正确率、L1 检索时延 | 查准 ≥0.98（误并会污染记忆）、查全 ≥0.9；检索 <1ms；L1 schema 定稿 |
| E29 避障阶梯消融 | IP-U-13/04 | 孪生干扰轨迹库（相位均匀、速度分布承前 human_note）× 模式 ∈ {仅原语(v6 基线), TTC+原语, TTC+CBF-QP+原语} × T_a∈{8,30} 分档 | human 轴成功率、碰撞率、SafeHold 占空比、梯级切换抖动率 | human 轴相对基线 +≥5pt；碰撞率 <1%；抖动不升；无 SafeHold 死循环 |
| E30 记忆消融 + 拦截 | IP-U-20/13 | (a) 跨集先验 on/off × 任务轴（重点 unseen 物体轴），按第 1/3/5 集分段统计；(b) 传送带速度 {0.1, 0.2, 0.4 m/s} 拦截 vs 静态尝试，含置信门 θ_v 扫描 | 分段成功率增量、负迁移率、拦截成功率、误退静态率 | (a) 第 ≥5 集 unseen 轴 +≥3pt 且首集无负迁移；(b) 拦截 +≥10pt，或置信门在不可辨识档正确退静态 |

## 7. 风险表 v7（R-U-01~34 承前；R-U-33 因 DiT-L×4 下修降级；新增 R-U-35~38）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-35 | **跨集归因错误/负迁移**：instruction 相同而场景随机化不同，旧记忆误导新集（抓取偏置错位、先验过强） | 中高 | 贝叶斯收缩+时间衰减；首集纯观测不写入；按 instruction_hash+对象清单联合分层；E30 门控通过才全量开启 |
| R-U-36 | **CBF-QP 抖动/约束冲突**：感知噪声→约束振荡→梯1 反复切换→轨迹抖动扣步分 | 中 | TTC 门控（远离不激活）+约束平滑（指数滑窗）+滞后阈值；不可行即降梯2；E29 抖动率判据 |
| R-U-37 | **传送带速度不可辨识**：SSM 速度估计置信不足时导引点发散 | 中 | 速度置信门 θ_v（E30 扫描）；不可辨识退静态抓取尝试（部分分>零分） |
| R-U-38 | **评测重启服务丢内存态**：PolicyService 生命周期未知（开放问题 26），若每集重启则 L1 内存态清零 | 低 | 摘要即时落盘+启动幂等加载；冷启动预算进 §2.13 账 |

## 8. 开放问题（下轮验证钩子；承前 1~20 不变；18 关闭；24 改写；新增 25~27 按 ROI 排序）

24. **跨集状态合规口径**（部分解除后改写）：reset() 证明边界显式、服务跨集持久被接口承认（F60①），但手册是否允许跨集记忆/统计适应？——手册 + 保守按「统计先验」设计 + E30 门控。
25. **运动物体与干扰脚本参数**：ConveyorSorting 传送带速度范围/方向随机化；human 干扰是否脚本化重复（重复 ⇒ L1 干扰统计外推收益放大）——手册 + 首日观察。
26. **服务生命周期**：PolicyService 评测全程单实例还是每 episode 重启（reset() 语义暗示单实例；决定记忆持久化方式与冷启动成本）——手册 + E25 日志。
27. **max_delay=10 语义**（F58）：是否训练期帧偏移增广上界？若是 ⇒ obs_delta_indices 声明与 T_a* 联动（偏移 ≤10），滚动计划陈旧度获底座背书——unifolm-wla 训练代码核实。

## 9. 信息来源汇总（检索日期均为 2026-11-30；★=本轮新增）

- 官网复查：https://unibot.unitree.com/challenges.html（32/32000/169h、七步流程）· leaderboard.html（Coming Soon）· runs.html（HTTP 567）
- ★ unibot_submission README 全文（v2，339 行）：https://github.com/unitreerobotics/unibot_submission —— reset() 钩子、动作目录（pivot[7]/23 维 joint/21 维 ee）、T_a 自报、obs_delta_indices、image_resize、token 双校验、PolicyService
- ★ HF models API + config.yaml：https://huggingface.co/api/models/unitreerobotics/UnifoLM-WLA-1.0-Base（gated=False、apache-2.0、2026-09-28）；config.yaml（QwenMMDiT/DiT-L/action_dim=54/horizon=30/**num_inference_timesteps=4/max_delay=10**/projector 120）
- ★ unifolm-wla README + 项目页：https://github.com/unitreerobotics/unifolm-wla · https://unigen-x.github.io/unifolm-wla.github.io/（6B/2500h/64 任务/跨末端泛化；ER-1 5M+ 样本；docs 仍 4 份）
- ★ HF collections API（list+detail）：UniBot-V1 Challenge Dataset 32 项全 G1_Dex1_*；UnifoLM_G1_Dex1_Dataset 110 项；UnifoLM-WLA-1.0 集合（WLA-1.0-Base+ER-Flow+ER-1）
- ★ arXiv API（2026-11-30 检索）：记忆簇 2611.35793 / 2611.34560 / 2611.37109 / 2611.32081 / 2611.36715 / 2611.32564 / 2611.36670 / 2611.35981 / 2611.34778 / 2611.32016 / 2611.34014 / 2611.31240；避障簇 2611.32642 / 2610.40003 / 2610.37378 / 2611.01814 / 2610.24149 / 2611.21309 / 2611.12378；跨具身簇 2611.33158 / 2611.24816 / 2611.29195 / 2611.23143 / 2611.34302 / 2611.30667
- 复查：GitHub API（unibot_submission v2；unifolm-wla 2026-09-29；unitree_robotskills 2026-11-30）；手册 302（→accounts.feishu.cn）
- 承前：F1~F53（官网四页、tasks_v2 info.json、HF collections、arXiv F32/F43/F51、robotskills、WMA-0 gate）

**本轮一句话押注**：押 **IP-U-20（服务级分层长期记忆）× IP-U-19（元数据-服务协同：T_a 自报 + 滚动计划）**——权重 gated=False、DiT 专家仅 4 步推理之后，模型与算力都不再稀缺；稀缺的是把官方给的 reset() 钩子变成跨 episode 失败记忆、把 T_a 从常量变成与滚动计划共振的设计变量——这两件事都写在官方 README 里、文献里却一片空白（矩阵空白格③④），先做先得。
<!-- ARTIFACT:END -->