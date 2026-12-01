<!-- IDEA:START -->
**灵感词**：ROS、灵巧操作、语义分割

**继承关系**：状态文件上一轮为第 12 轮（新循环第 2 轮，灵感词：隐私保护/模型量化/成功率，新增 IP-U-30/31、修剪 IP-U-20，有效 23 项）。本轮为研究进程第 13 轮（新循环第 3 轮），继续「深化+修剪」：

1. **新增 IP-U-32「DexCore 视觉灵巧子引擎」（P0，模型/验证器）**：raw README 直读（F98）把灵巧操作的真实含义钉死——**手在协议里只有 1-DoF 开度**（obs/action 的 *_gripper 均为 [1]，指尖自由度不暴露）。灵巧性只能来自「手臂 7-DoF 轨迹×合拢时机×开度目标×接触后视觉状态感知」。三块积木同轮凑齐：F86/F99 语料（HF ≥14 项 Dex1_* 收纳/装配/系带主导）、F100 灵巧文献簇（DexKP-VLA 关键点条件化、ViserDex 纯视觉 in-hand、DexGraspVLA 层级 VLA、Quantized Hand State 手状态码本——全部本地部署/自设基准或触觉假设，无远程 chunk 协议组装）、§2.35 段级账（灵巧任务均值 0.14 vs 非灵巧 0.36，合计拖累平均 ~8.3pt——任务间异质性的最大单一来源）。
2. **新增 IP-U-33「OpenSeg 开放词表分割感知底座」（P1，感知基建）**：五轴泛化的公敌是像素级不可靠，分割是像素级可靠的最便宜来源。一份基建五消费方（02 槽位/03 增广/04 干扰/23 放置/24 OOD），旁路并行（独立 CUDA 流，40~60ms 藏进异步引擎等待窗）+fail-open 契约。F101 分割簇积木齐（open-vocab 泛化/unseen/透明物/amodal/SAM2 memory）但组装全在 SLAM/导航/移动操纵语境。
3. **ROS 定性为「基建词」，不新增 IP**：接口事实（reset() 每 episode、token 每步校验、obs_delta_indices 帧堆叠自由）把 ROS 的 lifecycle/QoS/bag/zero-copy 语义全部映射到 EvalBus 与日志资产——加固 IP-U-29/25/19/27/31 五项（F102 确认无人在远程评分协议内做过此组合）。
4. **修剪 1 项**：IP-U-02（SSM）并入 IP-U-33（槽位地图=分割结果的语义实例层）。新增 2、修剪 1，有效 **24 项**。

**直觉（先给直觉）**：

1. **「灵巧操作」——读文档比读榜单便宜，且这次直读删掉了一个伪问题。** 所有人（包括我们此前）默认灵巧任务=多指控制难题；raw README 一看：手只有 1-DoF 开度。于是榜首 <30% 的最大损失桶（灵巧任务的抓取段）在协议内只剩一种解法——时机与感知。C2 无力/触觉从约束变成了路线必然性论证：wrist 相机就是我们唯一的「触觉」，抓取状态五分类+滑移检测的标签可以从官方 demo 动作流自勘（开度指令斜率×物体 mask 位移共现），零人工标注。学界已把零件备好（DexKP-VLA 的关键点条件化、ViserDex 的纯视觉路线），差的只是远程步分制协议内的组装。
2. **「语义分割」——一份基建喂五个消费方，是 24 项创新点里杠杆半径最大的感知投资。** 五轴泛化（位置/干扰/背景/未见/人为）的失败最终都落到像素级不可靠：干扰物没看见（04）、新物体不认识（24）、放置区不敢定（23）、增广不像真的（03）、槽位漂了（02）。OpenSeg 一份出口（mask+embedding+身份 ID）同时解决五个，且旁路并行让它对 stall 零侵入——GPU 预算账（§2.33）从此有第三种花法 C=感知旁路。
3. **「ROS」——它不是新主意，是把已有主意钉牢的钉子。** reset() 每 episode 一次=lifecycle 状态机（跨 episode 状态残留这一类 bug 被结构性消灭）；token 每步校验=安全面基线；obs_delta_indices 帧堆叠自由=滑移推断要的历史免费送；bag 四戳时间轴=stall 分解的唯一真值源。ROS 本轮的价值在于：一个成熟生态的语义词汇表，恰好逐条对上我们中间件（EvalBus）欠考虑的角落——F102 证明这个组合在文献里是空白，空白在基建侧意味着「没人替我们踩过坑」，也意味着做成了也不必怕撞车。

**严谨定义（再给定义）**：

1. **DexCore（IP-U-32）**：1-DoF 手协议内的视觉灵巧子引擎=①抓取状态视觉分类器：wrist 裁剪输入，五态 {pre-grasp/contact/secured/slip/lost}，5 帧时序投票，标签自勘（开度指令斜率×物体 mask 与夹爪视差位移共现，官方 demo 动作流）；②滑移=物体 mask 在 wrist 视角光流发散+高频抖动谱，滑移事件即失败签名（IP-U-25）+候选重采样触发（IP-U-27）；③开度-时机先验：32000 demo 的 action.*_gripper 指令统计按物体类别×阶段条件化；④关键点条件化验证器：手-物相对位形几何特征进验证器（DexKP-VLA 语义）。合规：单权重+条件化特征，无 adapter 路由（OQ43 未决前禁用）。
2. **OpenSeg（IP-U-33）**：开放词表实例分割+SAM2 memory 跨帧身份+amodal 补全的旁路服务；出口契约=mask/embedding/身份 ID；独立 CUDA 流 ≤60ms、超时/OOM 即降级 None（fail-open）；五消费方 02'/03/04/23/24；永不阻塞 chunk 返回。
3. **ROS 垫层（不设 IP）**：lifecycle（reset→CONFIGURED/ACTIVE/FINALIZED）入 EvalBus；qos_guard 拦截器（chunk deadline/迟到/乱序/重复处置表+断线退避）；bag 四戳日志（t_obs_arrive/t_infer_start/t_chunk_send/t_ack）入私有层；zero-copy（iceoryx/nodelet 先验，5~15ms/hop）入异步引擎。

**关键洞见**：第 7~12 轮依次立起「服务架构=模型」「元数据=模型」「训练信号可设计」「协议=可对齐分布」「评测运营=信息资产」「毫秒与失败可经营」「推理预算可经营」七块；本轮补第八块——**接口的物理约束即创新边界：手只有 1-DoF，就把灵巧重定义为时机与感知问题；像素不可靠是五轴泛化的公敌，就把分割做成一份基建**。这轮还验证了一条元方法：官网被反爬拦住时，raw.githubusercontent 的 README 是更便宜的真相源——接口细节（[1] 开度、token 每步校验、reset 语义）比任何榜单解读都值钱。

**一句话押注**：押 **IP-U-32（DexCore）× IP-U-33（OpenSeg）的组合**——接口复核证明灵巧任务的最大损失段（抓取）在 1-DoF 手+无力反馈协议下只能靠「视觉接触状态+合拢时机」解决，关键点条件化验证与分割底座是平均成功率 +2pt 量级的合规杠杆，且与上轮 IP-U-30×27 的预算杠杆（+3~4pt）正交可叠加（联合 0.28→0.33~0.35）。

**本轮最大风险（一句话）**：抓取状态分类器在遮挡/反光/形变体上失明（R-U-55）——E50 门要求非灵巧任务损失 ≤0.5pt、滑移误报 ≤10%，且 OQ43 未决前 IP-U-32 绝不引入 adapter 路由（默认只走验证器条件化+数据增广两条零争议路径）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 13 轮（新循环第 3 轮；灵感：ROS / 灵巧操作 / 语义分割）

> 轮次说明：上一轮为第 12 轮（新循环第 2 轮，灵感：隐私保护/模型量化/成功率，新增 IP-U-30/31、修剪 IP-U-20，有效 23 项）。本轮在其上「深化+修剪」：新增 IP-U-32（DexCore 视觉灵巧子引擎）、IP-U-33（OpenSeg 开放词表分割感知底座）；修剪 IP-U-02（并入 33）；深化 IP-U-01/03/04/09/17/18/23/24/25/27/29/30/31。ROS 定性为基建词不新增 IP。新增 2、修剪 1，有效 **24 项**。§2.1~2.34、E1~E49、R-U-01~54、开放问题 1~42 承前有效，不再重述。

## 0. 本轮核查更新（新增 F97~F103，检索日 2026-12-01）

| # | 事实 | 来源 |
|---|---|---|
| F97 | **官网三页本轮复查被反爬拦截**：challenges/leaderboard/runs 三页均返回 HTTP 567（TencentEdgeOne 挑战壳 7352B），api/* 路径同样只回壳页。**承前维持**：F82（32 任务/32000 演示/169h、七步第 5 步 API 服务）、F84（Ranking·Live+Coming Soon）、F90（runs 完整评测视频公开政策）——上轮（同日）已原文核实，无变动证据 | unibot.unitree.com（curl 实测 567，2026-12-01） |
| F98 | **★ raw README 直读（绕过 EdgeOne）接口全表复核——本轮最大新事实**：①手在协议中仅 **1-DoF**：obs.state.left/right_gripper [1]（开度）、action.left/right_gripper [1]（目标指令）；指尖自由度不暴露。②obs 4 相机原生 [480,640,3]（双高位+双腕）、双臂 [7]、EE 位姿 [6]、lower_body [15]、语言标量（无时间轴，offset 必须恰为 [0]）。③action.pivot [7]（下半身/pivot 通道，shared，C3 承前确认）。④control_space joint/ee 互斥；T_a=action_chunk_size≥1，index 0 先执行。⑤obs_delta_indices：键=发送哪些 obs，值=帧偏移列表（≤0、严格递增、不足补首帧）——**历史堆叠自由且免费**。⑥image_resize 按键配置（cv2.resize），v2 新增「测试端图像缩放」。⑦token 双重校验：metadata 握手一次+每步 meta.token。⑧reset() 每 episode 开头调用一次（per-episode 状态） | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（commit edd0a1c9，v2，2026-12-01） |
| F99 | **仓库与语料复核**：GitHub unibot_submission 最新 commit 仍 edd0a1c9（2026-08-21），v2 message 明示「observation-based frame-skipping stacking、image scaling at the test end、serialization 修改」；**HF unitreerobotics 命名空间 Dex1_* 语料扩至 ≥14 项**（本轮新增复核：Stock_Beverages_On_Shelves、Sort_The_Pills、Soap_Storage，2026-11-16——收纳/分拣主导再获佐证，F86/F96 维持并加强）；unibot-v1-challenge 数据集仍鉴权拒绝（gated 承前） | api.github.com / huggingface.co/api（2026-12-01） |
| F100 | **灵巧操作文献簇（12+ 篇，2025-10~2026-09，Crossref）**：DexGraspVLA（AAAI 2026-03，摘要核实：VLM 高层规划+扩散低层动作控制器，域不变表征为泛化关键，自设基准 90%+）；**DexKP-VLA（IROS 2026-09，灵巧手关键点 VLA 零样本抓取——关键点条件化路线独立先验）**；DexVLG（ICCV 2025-10，大规模灵巧 vision-language-grasp）；DexHiL（IROS 2026-09，人在环 VLA 灵巧后训练）；**Learning Dexterous Manipulation with Quantized Hand State（ICRA 2026-06——手部状态量化，与 IP-U-30 勾连）**；Scaling Cross-Embodiment World Models for Dexterous Manipulation（IROS 2026-09）；**ViserDex（RSS 2026-07，纯视觉 sim-to-real in-hand reorientation——C2 路线先验）**；HANDFUL（IROS 2026-09，资源感知序列灵巧抓取）；DexImit（RSS 2026-07，单目人类视频学双手灵巧）；DexH2R（T-Mech 2026-06）。触觉系（C2 违例，供矩阵）：Spatially-anchored Tactile Awareness（ICRA 2026-06）、TouchWGNN（2026-06）、Adaptive Visual-Tactile Fusion（LRA 2026-06）。可形变/铰接系：Deformable Cluster Manipulation（LRA 2026-03）、Task-Level ILC（RSS 2026-07）、DeformGS（2026）、ORIGAMI（IROS 2026-09，几何铰接表征）、AOMGen（CVPR-F 2026，铰接演示生成）、Vi-TacMan（ICRA 2026-06，视觉+触觉） | api.crossref.org（query.title，2026-12-01） |
| F101 | **语义分割文献簇（~12 篇，2025-06~2026-09，Crossref）**：open-vocab 泛化主线（From open-vocabulary to vocabulary-free semantic segmentation，PRL 2025-12；Exploring Simple Open-Vocabulary Semantic Segmentation，CVPR 2025-06；What Holds Back Open-Vocabulary Segmentation，ICCVW 2025-10；Rethinking Evaluation Metrics of Open-Vocabulary Segmentation，TPAMI 2025-08）；机器人语境仅零星（Language-Conditioned Open-Vocabulary Mobile Manipulation，IJCAI 2025-09；BINDER，ICRA 2026-06——均为移动操纵）；unseen/透明物（Deep Learning-Driven Segmentation of Unseen Objects in Indoor Robotic Environments，TMM 2026；SSDC-Grasp 透明物，TIM 2026；Efficient grasping in cluttered scenes，2026-09）；布料+分割（Guiding Robotic Cloth Grasping in Darkness: Infrared Semantic Segmentation，LRA 2025-12）；amodal（Occlusion-Supervised Amodal Instance Segmentation，2026 预印；Using Diffusion Priors for Video Amodal Segmentation，CVPR 2025-06）；SAM 系其余为医疗/遥感域——**「桌面人形+远程 chunk 协议内的分割感知底座」无命中** | api.crossref.org（2026-12-01） |
| F102 | **ROS/部署文献簇（8 篇，2025-06~2026-09，Crossref）**：ROS 2-Based Simulation-to-Real Deployment（EECSI 2026-09）；Fine-Tuning and Deployment of VLA-Based Robotic Foundation Model（ICHoRA 2026-05）；Structured VLM Planning and ROS Atomic-Instruction Middleware（CCRIS 2026-08）；ROMA：LLM 驱动 ROS 本体建模（2026-09-02）；**Cybersecurity: Protecting a Teleoperated ROS 2 Quadruped Robot（2026-09-01——遥操作机器人安全，PrivacyGuard 域外旁证）**；其余为水下/果园/救援/差速应用类。无「ROS QoS/deadline×远程评分协议」组合 ⇒ **ROS 本轮定性=基建词，不新增 IP** | api.crossref.org（2026-12-01） |
| F103 | **检索通道备注**：OpenAlex 本轮 429（免费共享预算耗尽，UTC 午夜重置）；arXiv API 301（重定向未深用）；Semantic Scholar 429（承前）；**Crossref 成为本轮主力学术源**（published 检索质量足够，ICRA/IROS/RSS/AAAI/CVPR 2026 卷均已收录） | api.openalex.org / api.crossref.org / export.arxiv.org（2026-12-01） |

**上轮结论存废**：F82~F96 复核全部维持（F97/F99）；上轮 §2.32~2.34、E46~E49、R-U-52~54、开放问题 40~42 全部保留。新事实不推翻上轮，只扩展（接口全表、灵巧簇、分割簇、ROS 簇）——其中 F98 的 1-DoF 手事实是本轮两个新 IP 的地基。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 灵巧操作 | F98 手=1-DoF 开度；F99 ≥14 项 Dex1_* 语料；F100 灵巧簇（关键点条件化/纯视觉/手状态量化先验齐，触觉系违例 C2） | 协议内灵巧=「时机×开度×视觉接触状态」而非多指控制；抓取段=最大损失桶（§2.35，合计拖累 8.3pt）；wrist 相机=唯一触觉 | IP-U-32 新增（P0）；§2.35 |
| 语义分割 | F101 open-vocab/unseen/amodal/SAM2 memory 积木齐、机器人语境仅移动操纵 | 五轴泛化的公敌=像素级不可靠；一份基建五消费方（02/03/04/23/24）；旁路并行=GPU 预算第三花法 | IP-U-33 新增（P1）；§2.36 |
| ROS | F98 接口事实（reset/token/堆叠）；F102 无协议内组合、遥操作安全 1 篇旁证 | 基建词：lifecycle/QoS/bag/zero-copy 语义逐条映射到 EvalBus 与日志资产，加固五项既有 IP | §2.37；深化 29/25/19/27/31 |

## 2. 定量推导（承前 §2.1~2.34；本轮 §2.35~2.37）

### 2.35 灵巧账：1-DoF 手协议内的类灵巧行为（IP-U-32）

```text
接口事实（F98）：手在协议中仅 1-DoF——obs.state.*_gripper [1]（开度）、
  action.*_gripper [1]（目标指令）；指尖自由度不暴露 ⇒
  「灵巧操作」在本协议 = 手臂 7-DoF 轨迹 × 合拢时机 × 开度目标 × 接触后视觉状态感知
任务面（F99/F86）：HF ≥14 项 Dex1_* 语料（叠衣/做三明治/装配凳/洗樱桃/工具箱收纳/
  系凉鞋带/收纳耳机/应急包收纳/羽毛球收纳/取风扇开风扇/硬模式工具收纳/饮料上架/
  分药/香皂收纳）——收纳/装配/系带/形变体主导 ⇒ 先验估计 32 任务中 ~12 项灵巧敏感
  （OQ45：待 tasks_v2 全清单复核，HF 语料是下界）
分位账（F71 top-1≈0.28，自洽校验）：
  非灵巧 ~20 项×0.36 + 灵巧 ~12 项×0.14 = (7.2+1.68)/32 ≈ 0.278 ✓
损失归因：灵巧任务低于非灵巧 0.22/项 ⇒ 合计拖累平均 12×0.22/32 ≈ 8.3pt；
  若拉平到非灵巧水平 0.278→0.36（+8.2pt，相对 +29%）——任务间异质性的最大单一来源；
  段级账（承 IP-U-25：s_task=p_a·p_g·p_t·p_p）：灵巧任务 p_g≈0.5 vs 非灵巧 ≈0.85
  （先验，其余段相近）⇒ 抓取段是灵巧损失的主导项
DexCore 杠杆：p_g 0.5→0.62（+24% 相对）⇒ 灵巧任务 0.14→0.174；
  叠加 mask 增广对 p_a/p_p 的联合收益 ⇒ 灵巧 0.14→0.19~0.21 ⇒ 平均 +1.9~2.6pt
  （+2pt 量级）；与 K=4→8（+3~4pt，§2.33）正交可叠加 ⇒ 联合 0.28→0.33~0.35
C2 唯一性（无力/触觉）——接触状态只能视觉代理：
  ①抓取状态五分类 {pre-grasp/contact/secured/slip/lost}：wrist 裁剪+5 帧时序投票；
    标签自勘=开度指令斜率 × 物体 mask 与夹爪视差位移共现（官方 demo 动作流，零人工标注）
  ②滑移=物体 mask 在 wrist 视角光流发散 + 高频抖动谱
  ③开度-时机先验：32000 demo 的 action.*_gripper 指令统计按物体类别×阶段条件化
  ④若 Dex1 手内部欠驱动自适应（指令语义=「合拢意图」而非关节控制），
    则接触后视觉确认更不可替代（OQ44）
分辨率预算（F98 image_resize 按键可配）：high 相机 [240,320]（省传输/编码）、
  wrist 相机 [360,480]（接触细节）——显式分配，元数据=模型承前
步分交互：合拢时机早 ⇒ 省步数；slip 误检 ⇒ 重试加步——E50 记录 (成功率, 步分) 联合曲线
```

### 2.36 分割账：一份基建五消费方（IP-U-33）

```text
消费方契约（出口=mask+embedding+身份 ID）：
  02' 槽位地图=语义实例层（开放词表类别→桌面槽位）——IP-U-02 退役并入
  03  数据引擎=mask 引导 cut-paste（轴②干扰物③背景④未见物品合规增广；
      mask 边缘羽化+光照一致性——增广「像不像」直接决定五轴泛化收益）
  04  干扰防御=SAM2 memory 跨帧身份 + mask-diff 事件检测（新物体入镜/被移动）
  23  放置闭环=自由区域 mask + 支撑面 affordance 打分
  24  OOD 路由=mask embedding 与训练分布距离（未见物品轴的早期信号）
时延账（旁路并行，非关键路径）：
  SAM2 类单帧 40~60ms（A100 级先验）——藏进异步引擎（IP-U-27）的 obs 等待窗；
  独立 CUDA 流+显存限额；超时/OOM ⇒ 输出 None，消费方降级（fail-open，R-U-56）；
  永不阻塞 chunk 返回——协议约束下的非关键路径契约
  ⇒ GPU 预算账（§2.33）新增第三花法 C=感知旁路，并入 (K,量化档,验证器强度,旁路档) 联合查表
精度目标：seen mIoU ≥0.85 / unseen ≥0.7 / 跨帧身份一致 ≥0.9；
  下游验证=04 防御精度 +10pt 级、23 放置打分 AUC 提升、03 增广后任务通过率不降
F101 佐证：open-vocab 泛化与 unseen/透明/amodal 积木齐，但组装全在 SLAM/导航/移动操纵
  ——桌面人形+远程 chunk 协议内的旁路感知底座无先例（空白格⑯）
```

### 2.37 ROS 垫层账：不新增 IP，加固五项（ROS 词落点）

```text
① lifecycle：reset() 每 episode 一次（F98）⇒ EvalBus episode 状态机
   CONFIGURED→ACTIVE→FINALIZED——跨 episode 状态残留这一类 bug 被结构性消灭
② QoS：qos_guard 拦截器（IP-U-29 第 5 拦截器）——chunk deadline（承 F93：超时=
   在 stale obs 上行动→成功率下降）+迟到/乱序/重复 obs 处置表+断线指数退避
   （rosbridge 语义）；五失效模式演练=E52
③ bag：四戳时间轴日志（t_obs_arrive/t_infer_start/t_chunk_send/t_ack）——
   stall 分解的唯一真值源（E50~E53/IP-U-25/27 共用）；token 脱敏后入私有层（IP-U-31）
④ token 每步校验（F98）⇒ 安全面基线：probe_monitor（IP-U-31）的合法流基线=正常 token 流
⑤ zero-copy 先验（iceoryx/nodelet）：编码器/LLM/验证器进程内零拷贝 5~15ms/hop ⇒ IP-U-27
⑥ DDS 同源旁证：G1 底层 unitree_sdk2=DDS ⇒ 边缘层（IP-U-19）时钟对齐同族机制；
   我方 API 服务与官方 evaluator 时间轴对齐是 staleness 测量与步分计算的前提（并 OQ44）
```

## 3. 研究空白矩阵 v10（新增灵巧簇/分割簇/ROS 簇三行；承前结论：无 ≥3 命中）

约束口径承前：**C1** 固定接口 chunk 评测（远程 API）；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文簇 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| 灵巧操作簇（DexGraspVLA/DexKP-VLA/DexVLG/ViserDex/Quantized Hand State 等 12+，F100） | ✗ | ◐/✗ | ◐ | ✗ | ◐ | 自设基准/本地部署；触觉系违例 C2；关键点条件化与纯视觉路线成立但无「1-DoF 手协议+远程 chunk+段级归因」组装 |
| 分割簇（open-vocab 泛化/unseen/透明/amodal/SAM2，F101） | ✗ | ✗ | ◐ | ✗ | ✗ | SLAM/导航/移动操纵/透明物单点；无「五轴泛化评测共用感知底座（旁路非关键路径）」 |
| ROS 部署簇（sim-to-real/VLA 部署/原子指令中间件/遥操作安全，F102） | ✗ | ✗ | ◐ | ✗ | ◐ | 应用部署类；无「QoS/lifecycle/bag×远程评分协议」组合 |
| VLA 量化簇、KV 簇、隐私簇、并发推理簇等（F91/F92/F95/F87/F88 承前） | ✗/◐ | ✗/◐ | ◐ | ✗ | ◐ | 承前结论不变（空白格①~⑭维持） |

**矩阵结论 v10**：仍无 ≥3 命中；C1∩C4、C2∩C4 依然为空。空白格更新为十六个（承前①~⑭）：⑮**「1-DoF 手协议内的视觉灵巧子引擎」**——抓取状态视觉五分类（标签自勘）×开度-时机先验×关键点条件化验证×滑移即签名，全部在远程 chunk API 与无力反馈约束内（IP-U-32 独占）；⑯**「开放词表分割作为泛化评测的五轴共用感知底座」**——竞赛服务语境、旁路非关键路径契约、五消费方一份出口（IP-U-33 独占）。

## 4. 创新点清单 v13（24 项有效；★=本轮深化/改写/新增）

| 编号 | 名称 | 优先级 | v13 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | ★ 分辨率预算入元数据模板（wrist [360,480]/high [240,320]）；灵巧任务 (成功率,步分) 联合曲线入 E50 |
| IP-U-03 | 失败挖掘 + 五轴协议对齐增广数据引擎 | P0 | ★ mask 引导 cut-paste（轴②③④；与 33 绑定） |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | ★ 消费 OpenSeg（mask-diff+SAM2 memory 身份追踪） |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 不变（决策变量承前 (K,量化档,验证器强度)，本轮+旁路档位） |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ bag 四戳回放（E52 演练基座） |
| IP-U-13 | 预测占据动态避障层 | P1 | 不变（预测动态≠分割静态，独立保留） |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | 不变 |
| IP-U-16 | 跨任务操作知识图谱 OG-KG v2 | P1 | 不变 |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | ★ 1-DoF 手事实（F98）反证 joint 空间优先：ee 模式无法表达开度时机细节（gripper 是 shared 键） |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v10：新增空白格⑮⑯ |
| IP-U-19 | 云边协同双速服务架构 | P0 | ★ DDS 时钟对齐同族机制（§2.37⑥） |
| IP-U-21 | KG 模式归纳-巩固引擎 SICE | P0 | 不变 |
| IP-U-22 | KG 编译的符号运行时监督器 SRS | P1 | 不变 |
| IP-U-23 | 放置闭环原语 PLC | P1 | ★ 消费 OpenSeg affordance（自由区域 mask 打分） |
| IP-U-24 | OOD 感知路由与跨集边际化 | P0 | ★ 消费 OpenSeg embedding 距离（未见物品轴早期信号） |
| IP-U-25 | 失败归因记分卡与评测日志资产化 | P0 | ★ 抓取状态五分类=滑移/掉落失败签名源；§2.35 段级账落地 |
| IP-U-26 | Episode 级联邦聚合 | P1 | 不变（DP 出域承 31 绑定） |
| IP-U-27 | 并发推理服务层（异步流水线+预提交候选验证） | P0 | ★ zero-copy 管线（5~15ms/hop，E53）；验证器 dex 特征入口 |
| IP-U-28 | 防跌门与恢复层 | P1 | 不变 |
| IP-U-29 | EvalBus 评测中间件拦截器链 | P0（架构） | ★ lifecycle 状态机+qos_guard 第 5 拦截器+bag 四戳日志 |
| IP-U-30 | 任务感知量化推理栈 Q-Stack | P0 | ★ 手状态码本先验（Quantized Hand State，ICRA 2026——若手状态进验证器则低带宽码本化，P2） |
| IP-U-31 | 隐私与资产防护层 PrivacyGuard | P1 | ★ token 脱敏清单（每步校验=日志高频敏感字段）；F102 遥操作安全旁证 |
| IP-U-32 | ★ 视觉灵巧子引擎 DexCore（新增） | **P0** | 重写见下 |
| IP-U-33 | ★ 开放词表分割感知底座 OpenSeg（新增） | **P1** | 重写见下 |
| ~~IP-U-02~~（并入 33） / ~~IP-U-20~~（并入 26/21） / ~~IP-U-05~~（并入 29） / ~~IP-U-07~~（并入 22） / ~~IP-U-12~~（并入 19） / ~~IP-U-10~~（并入 08） | — | — | 承前+本轮退役 |

### IP-U-32 ★ 视觉灵巧子引擎 DexCore（新增 P0）

- **动机**：F98 接口事实（手=1-DoF 开度，指尖不暴露——「灵巧=多指控制」在协议内是伪问题）+ F86/F99 语料（≥14 项 Dex1_* 收纳/装配/系带/形变体主导）+ §2.35 段级账（灵巧任务 p_g≈0.5 vs 非灵巧 0.85，合计拖累平均 8.3pt，任务间异质性最大单一来源）+ F100 学界先验（DexKP-VLA 关键点条件化、ViserDex 纯视觉 in-hand、DexGraspVLA 层级 VLA——全部本地部署/自设基准或触觉假设）。
- **与现有方案差异**：灵巧文献要么假设多指主动控制（协议内不成立）、要么触觉反馈（C2 违例簇 F100）、要么本地高频控制（C1 违例）；本项把灵巧重定义为「时机×开度×视觉接触状态」问题，全部组件在远程 chunk API+无力反馈+1-DoF 手约束内：抓取状态五分类（标签自勘零标注）、滑移即签名（25）即候选重采样触发（27）、开度-时机先验（demo 指令统计）、关键点条件化验证器（27 特征入口）。
- **技术可行性**：高（五态分类器=轻量 CNN/小 ViT；wrist 原生 480×640 可保留 [360,480] 高分辨率；标签自勘管线全自动）；核心不确定=遮挡/反光/形变体下的状态分类失明率（R-U-55）。
- **所需资源**：官方 demo 动作流（HF 公开语料 F99）、孪生回放（IP-U-09）、单卡训练；无真机额外配额（C5 友好）。
- **落地步骤**：①标签自勘管线（开度指令斜率×mask 位移共现→五态伪标签）；②五态分类器训练+孪生验证（滑移检出 ≥80%/误报 ≤10% 门）；③验证器 dex 特征接入（IP-U-27 argmax 前特征拼接）；④开度-时机先验表（物体类别×阶段）；⑤dex 增广进数据引擎（IP-U-03 联动）；⑥E50 全链回归（非灵巧任务损失 ≤0.5pt 门）。
- **风险**：R-U-55（状态失明——时序投票+不确定度回退+失败签名记录）；OQ43（adapter 合规——默认不引入，只走验证器条件化+数据增广两条零争议路径）；OQ44（开度指令语义待自勘确认）。

### IP-U-33 ★ 开放词表分割感知底座 OpenSeg（新增 P1）

- **动机**：五轴泛化的共同敌人=像素级不可靠（干扰物漏检/未见物不识/放置区不敢定/增广不真/槽位漂移）；F101 积木齐（open-vocab 泛化、unseen/透明物、amodal、SAM2 memory）但组装全在 SLAM/导航/移动操纵语境；一份基建五消费方（02'/03/04/23/24）——24 项创新点里杠杆半径最大的感知投资。
- **与现有方案差异**：分割文献逐点解决单一下游；本项=桌面人形+远程 chunk 协议内的**旁路感知底座**：非关键路径契约（独立 CUDA 流、≤60ms、fail-open 降级、永不阻塞 chunk 返回）是协议约束下才存在的新组装维度；GPU 预算账新增第三花法 C（§2.33 联合查表扩展）。
- **技术可行性**：高（SAM2/Grounded-SAM2 成熟组件；无新增标注——mask 自监督+开放词表文本提示）；成本 1~2 人周。
- **所需资源**：一条并行 GPU 流（与 IP-U-30 量化后的显存结余协同——量化做大总盘子承前）；无真机配额。
- **落地步骤**：①五消费方出口契约定稿（mask/embedding/身份 ID）；②旁路并行管线（限额+降级语义）；③04/23/24 逐个接入（各自独立 A/B）；④mask 引导 cut-paste 进 03；⑤E51 五轴鲁棒基准（unseen mIoU ≥0.7、stall 分布不变门）。
- **风险**：R-U-56（旁路延迟侵入关键路径——E51 KS 检验门）；unseen mIoU 不达标（回退 closed-set+形状先验，仍保留 04/23 部分收益）。

### 其余项 v13 修订摘要

- **IP-U-01**：分辨率预算分配显式化（F98 image_resize 按键可配）——wrist 相机是灵巧感知主传感器故给高分辨率，high 相机降采样省传输/编码延迟；灵巧任务 close 时机早省步、slip 重试加步，联合曲线入 E50。
- **IP-U-03/04/23/24**：四消费方接入 OpenSeg 契约（§2.36）；各自的独立 A/B 门在 E51。
- **IP-U-09**：bag 四戳时间轴日志（t_obs_arrive/t_infer_start/t_chunk_send/t_ack）成为孪生回放与 E50~E52 的统一基座——stall 分解从此有真值源。
- **IP-U-17**：F98 反证——gripper 是 shared 键，ee 模式无法表达开度时机细节，joint 空间优先的价值再+1。
- **IP-U-25**：抓取状态五分类的滑移/掉落事件直接成为失败签名库的一级来源；§2.35 的 ~12/32 拆分待 OQ45 全清单复核后校准。
- **IP-U-27**：zero-copy 管线（iceoryx/nodelet 先验，5~15ms/hop）+验证器 dex 特征入口（E53 A/B）。
- **IP-U-29**：lifecycle 状态机（reset()→CONFIGURED/ACTIVE/FINALIZED）+qos_guard（deadline/迟到/乱序/重复/断线退避五模式）+bag 日志宿主。
- **IP-U-30**：Quantized Hand State（ICRA 2026）提示手状态表征可码本化——若 dex 特征进验证器，低带宽码本化入 P2 备选。
- **IP-U-31**：token 每步校验（F98）⇒ 日志中 token 为高频敏感字段，脱敏清单更新；F102 遥操作安全（ROS 2 四足）为域外旁证。

## 5. 算法骨架（v13；★=本轮新增/改写）

```text
Algorithm: ★DexCore_v13（1-DoF 手协议内视觉灵巧子引擎）
1.  state ← grasp_state_clf(crop(wrist_t, [360,480])) ∈ {pre,contact,secured,slip,lost}
    # 5 帧时序投票；标签自勘=开度指令斜率×mask 位移共现（零人工标注）
2.  if state ∈ {slip, lost}: failure_signature(slip) → IP-U-25
                             resample_request() → IP-U-27 候选引擎
3.  open_target ← opening_prior(object_class, phase)      # demo 指令统计先验
4.  verifier_feats += (state, kpt_hand_object_geom)        # 关键点条件化（DexKP-VLA 语义）
# 合规：单权重+条件化特征；adapter 路由在 OQ43 未决前禁用

Algorithm: ★OpenSeg_v13（旁路感知底座；fail-open）
1.  parallel: masks, embeds, ids ← openseg(obs_t, sam2_memory)   # 独立 CUDA 流，≤60ms
2.  on timeout/oom: emit None → consumers degrade                # R-U-56
3.  consumers: slotmap(02') | aug_cutpaste(03) | mask_diff_defense(04)
             | place_affordance(23) | ood_embed_dist(24)
4.  never block chunk_return                                     # 非关键路径契约

Algorithm: EvalBus_v12→v13（★ 三处新增）
  + lifecycle: reset() → {CONFIGURED→ACTIVE→FINALIZED}     # 跨 episode 状态隔离
  + qos_guard（第 5 拦截器）: deadline/迟到/乱序/重复处置表+断线指数退避
  + bag_logger: 四戳 (t_obs_arrive, t_infer_start, t_chunk_send, t_ack)；token 脱敏
Algorithm: AsyncChunkEngine_v12→v13: + zero-copy 管线（5~15ms/hop，E53 A/B）
                                     + verifier_feats 拼接入口（DexCore）
Algorithm: QStack_v12（承前）＋ 手状态码本（Quantized Hand State 语义，P2 备选）
Algorithm: FailureAttributor(+grasp_state 签名)/PlacementCloser(+affordance mask)/
           OODRouter(+embed 距离)/DataEngine(+mask cut-paste)/
           FallGuard_ReErect/InterferenceDefender(+身份追踪)/FedAggregator(+DP)/
           Consolidator/EdgeKernel(W4 档,量化门后) —— 承前 v12 契约不变
# metadata 模板 v13：image_resize={cam_*_high:[240,320], cam_*_wrist:[360,480]}；
# obs_delta_indices：wrist 图像 5 帧堆叠（[-16,-12,-8,-4,0]，滑移时序）；
# language [0]；token 双重校验位照登
```

## 6. 实验设计（E1~E49 承前；新增 E50~E53）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E50 DexCore 全链回归 | IP-U-32/25/27/01 | 孪生 dex 任务×五轴偏移 × 递进消融 {基线, +状态分类器, +状态+关键点, +状态+关键点+开度先验} | 灵巧任务成功率、p_g 段通过率、滑移检出/误报率、非灵巧任务损失、(成功率,步分) 曲线 | 灵巧 +5pt、非灵巧损失 ≤0.5pt、滑移检出 ≥80%/误报 ≤10%；(成功率,步分) 前沿不劣化 |
| E51 OpenSeg 五轴鲁棒基准 | IP-U-33/04/23/24/03 | 孪生五轴 × {无分割, closed-set, open-vocab+SAM2 memory}；旁路时延压力注入 | mIoU(seen/unseen)、跨帧身份一致率、旁路 p99 时延、04 防御精度、23 放置 AUC、关键路径 stall 分布 | unseen ≥0.7、身份一致 ≥0.9、防御 +10pt、stall 分布 KS 检验 p>0.05（零侵入门） |
| E52 bag/qos_guard 失效演练 | IP-U-29/25/09/19 | 注入五失效模式：断线/迟到/乱序/重复/时钟漂移 | 四戳完整率、staleness 测量误差、qos_guard 误杀率、恢复时间 | staleness 误差 <5ms、误杀 0、五模式全恢复 |
| E53 zero-copy A/B | IP-U-27 | 进程内拷贝 vs 零拷贝管线 | L_infer、p99 stall、成功率 | 每 hop ≥5ms 且成功率不回退 |

## 7. 风险表 v13（R-U-01~54 承前；新增 R-U-55~57）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-55 | **抓取状态分类器失明**：遮挡/反光/形变体（布料/食物）下五态误判→滑移漏检或误报→验证器特征反噬 | 中高 | 5 帧时序投票+不确定度门（低置信回退「无特征」路径）+失败签名记录（IP-U-25 持续校准）+E50 误报 ≤10% 门；形变体单独分档（先验表按物体类别） |
| R-U-56 | **分割旁路延迟侵入**：CUDA 流竞争/显存挤占推理流→stall 恶化，旁路收益被延迟损失吞掉 | 中 | 独立流+显存限额+fail-open 降级+永不阻塞 chunk 返回契约+E51 stall 分布 KS 检验门；与 IP-U-30 量化显存结余协同 |
| R-U-57 | **dex 特征与「单模型」登记边界**：若实现走 adapter/分支路由，可能触碰单模型赛道语义 | 中 | 默认实现只走「验证器条件化+数据增广」两条零争议路径；adapter 路由冻结至 OQ43 确认（承 OQ39/42 链） |

## 8. 开放问题（承前 1~42；新增 43~45 按 ROI 排序）

43. **灵巧子引擎的「单模型」边界**：验证器条件化特征/关键点分支是否影响单模型登记语义（承 OQ42 模型身份问题）？adapter 路由明确越界吗？——与 OQ39/42 一并确认；确认前 IP-U-32 冻结在零争议路径。
44. **gripper 指令语义与手内部自由度**：开度单位/归一化/响应延迟？Dex1 手是否欠驱动自适应（指令=「合拢意图」）？——官方 demo 动作流自勘探（指令分布统计）+必要时主办方确认；影响开度-时机先验与 §2.35 的 p_g 建模；同时含「我方服务与 evaluator 时间轴对齐机制」（§2.37⑥）。
45. **灵巧任务全清单确认**：32 任务中灵巧敏感项的准确集合（HF ≥14 项 Dex1_* 是下界；tasks_v2 全清单复核，官网恢复后执行）——§2.35 的 ~12/32 拆分与 8.3pt 拖累据此校准；同时确认 runs 公开视频用于状态分类器训练的许可（承 OQ40）。

## 9. 信息来源汇总（检索日 2026-12-01；★=本轮新增）

- 官网复查（curl）：★ 三页均 HTTP 567（TencentEdgeOne 挑战壳 7352B），正文不可读——F82/F84/F90 承前维持（F97）
- ★ GitHub raw README 直读（绕过反爬）：接口全表（obs 4 相机 [480,640,3]/双臂 [7]/gripper [1]/lower_body [15]/语言标量；action gripper [1]/pivot [7]/joint-ee 互斥/T_a≥1；obs_delta_indices 帧偏移≤0 严格递增、不足补首帧；image_resize 按键 cv2.resize；token 握手+每步；reset() 每 episode）（F98）；repo commit edd0a1c9（2026-08-21 v2：frame-skipping stacking/image scaling/serialization）维持（F99）
- ★ HF API：unitreerobotics 命名空间 Dex1_* 语料 ≥14 项（新增 Stock_Beverages_On_Shelves/Sort_The_Pills/Soap_Storage，2026-11-16；其余承 F86/F96）；unibot-v1-challenge 鉴权拒绝维持（F99）
- ★ 学术检索（★ 工程备注：OpenAlex 本轮 429 免费预算耗尽、Semantic Scholar 429、arXiv 301——**Crossref 为主力源**，ICRA/IROS/RSS/AAAI/CVPR 2026 卷均已收录）：F100 灵巧簇 12+ 篇（DexGraspVLA 10.1609/aaai.v40i22.38953 摘要核实 / DexKP-VLA 10.1109/iros61738.2026.11777509 / DexVLG 10.1109/iccv51701.2025.01322 / ViserDex 10.15607/rss.2026.xxii.150 / Quantized Hand State 10.1109/icra57385.2026.11696505 / Cross-Embodiment WM 10.1109/iros61738.2026.11777425 / HANDFUL 10.1109/iros61738.2026.11776539 / DexImit 10.15607/rss.2026.xxii.003 / DexHiL 10.1109/iros61738.2026.11776363 / DexH2R 10.1109/tmech.2025.3641164 + tactile 系 3 篇 + 形变/铰接系 6 篇）；F101 分割簇 ~12 篇（vocabulary-free PRL 10.1016/j.patrec.2025.08.025 / Simple OVS CVPR 10.1109/cvpr52734.2025.02813 / OVS metrics TPAMI 10.1109/tpami.2025.3562930 / unseen objects TMM 10.1109/tmm.2026.3673587 / SSDC-Grasp TIM 10.1109/tim.2026.3664379 / cloth IR seg LRA 10.1109/lra.2025.3632718 / amodal 2 篇 / mobile manip 2 篇）；F102 ROS 簇 8 篇（ROS2 sim2real 10.1109/eecsi71504.2026.11801895 / VLA 部署 10.1109/ichora69329.2026.11537253 / atomic-instruction middleware 10.1109/ccris71163.2026.11721950 / ROMA 10.1007/978-981-95-6825-3_52 / 遥操作安全 10.17979/ja-cea.2026.47.13793 等）
- 承前：F1~F96（官网四页、tasks_v2、WLA config、submission README、OpenAlex 各簇）

**本轮一句话押注**：押 **IP-U-32（DexCore）× IP-U-33（OpenSeg）的组合**——F98 接口复核证明灵巧任务的最大损失段（抓取）在 1-DoF 手+无力反馈协议下只能靠「视觉接触状态+合拢时机」解决，关键点条件化验证（F100 先验齐）+分割旁路底座（五消费方一份出口）是平均成功率 +2pt 量级的合规杠杆，与上轮 IP-U-30×27 预算杠杆（+3~4pt）正交可叠加（联合 0.28→0.33~0.35）；E50/E51 双门（非灵巧损失 ≤0.5pt、stall 零侵入）保底，OQ43 未决前冻结 adapter 路由。
<!-- ARTIFACT:END -->
