<!-- IDEA:START -->
**灵感词**：中间件、跌倒恢复、并发推理

**继承关系**：状态文件上一轮为第 10 轮（灵感词：需求洞察/联邦学习/快速原型，新增 IP-U-25/26、修剪 0、有效 20 项）。本轮为「灵感驱动研究循环」新循环第 1 轮（研究进程第 11 轮），在其上「深化+修剪」：

1. **新增 IP-U-27「并发推理服务层：异步流水线+预提交候选验证」（P0，服务层）**：官方协议=评测系统发 obs、我方回 action chunk（F82 七步第 5 步「部署为 observation→action 的 API 服务」）——chunk 执行期我方推理服务器 100% 空闲，这是全场地唯一免费资源。PACT-VLA（2610.28019）指出异步生成的 chunk 条件于过期 obs、提交时须以最新 obs 对多候选验证选择；SR-VLA（2611.22356）给 predicted-input lookahead+选择性 KV 修复；FlowPAC（2611.28256）给动态视觉剪枝+动作缓存；TrailBlazer-R/VSpark/Zora 给投机解码；DelayOPSD（2611.30534）量化 stale-obs 退化并给在策略自蒸馏——八篇积木齐备（F87）而全部假设本地部署，无人在「远程评分 API×步分目标」内组装。三杠杆：①stall 隐藏（450ms→180ms，墙钟 −7~18%）、②L_infer 压缩（投机/剪枝）、③K 路候选搜索（p=0.55 的 oracle 上界 1−(1−p)^K≈0.96，验证器后 ~0.89）——全程零权重变更，完全绕开开放问题 35 的合规雷区。
2. **新增 IP-U-28「防跌门+物体扶正+跌后续跑」（P1，安全/恢复层）**：「跌倒」在 UniBot 有两层——本体失稳（低频高损：集死+0 步分+烧配额）与物体倾倒（高频中损：干扰轴与 stack/onto 的主场景）。官方把人为干扰单列五轴之一（承前），恢复能力是被显式计分的。设计三层：COM-proxy 几何防跌门（fail-closed 拦截器，<1ms，不需全身控制权）→ 扶正原语 re-erect（推-停-推→直立确认→恢复 place 子程序）→ SSM 重定位续跑（视协议暴露度，开放问题 37）。Kintsugi-VLA（2609.31048）证明失败 rollout 可转恢复训练数据——恢复段与 IP-U-03 失败锚定队列共享资产，恢复既是得分项也是免费数据。恢复文献（ReLoco 2611.23916/ROOF 2610.42097/RISE 2610.30061，F88）全是全身运动假设，桌面协议内版本空白。
3. **新增 IP-U-29「EvalBus：评测中间件拦截器链」（P0，架构）**：第 6 轮洞见「服务架构=模型」的本轮形式化——SRS 否决门（22）、nudge 门（13）、OOD 路由（24）、联邦统计钩子（26）、遥测、令牌桶/重试/UA 退避（F89 官网反爬现场旁证）、回放日志（25）全是同一条链上的拦截器。契约化：每拦截器 (in/out schema, 延迟上界, fail 语义) + 集边界热切换 + 会话内 canary + SRS 触发自动回滚。IP-U-05（接口/延迟/信用分工程）整体并入（修剪）。
4. **深化 6 处**：IP-U-01/09 承异步引擎的墙钟-步分联动与 E41~E45 演练；IP-U-03 承 Kintsugi-VLA 失败段→恢复演示库；IP-U-04 干扰检测事件触发恢复子程序；IP-U-19 双速架构由 EvalBus 承载；IP-U-22 SRS 契约化为 fail-closed 拦截器。
5. **修剪 1 项**：IP-U-05 并入 IP-U-29（其全部内容成为链上三个拦截器：ratelimiter、重试幂等、遥测）。新增 3、修剪 1，有效 **22 项**。

**直觉（先给直觉）**：

1. **「中间件」——官方定义了边界，边界内侧的一切都是我们的中间件。** 七步流程第 5 步把参赛者钉在「部署一个 observation→action 的 API 服务」上（F82）：评测系统看不见模型、只看见服务。于是路由、否决、裁剪、重试、记账……每一个决策点都是拦截器。散装工程的问题是 22 个创新点在真机时段里同时在线时互相踩；契约化中间件链让「新增创意」从改服务降级为插插件——尤其是并发推理和联邦聚合这类会改变服务行为的组件，没有 canary 和回滚就不敢上真机。
2. **「跌倒恢复」——官方单列干扰轴，等于把「被搞之后的行为」写进了计分表。** 恢复在这场比赛里主要不是机器人起身（协议大概率锁下半身、且 F84 榜单空无先例可查），而是物体被碰倒后的扶正与被干扰后的续作——高频、显式计分、而现有恢复文献全是全身运动假设（F88），无人做桌面协议内的版本。更妙的是恢复数据免费：我们本来就在做失败归因（IP-U-25），失败段+自动接管=恢复演示（Kintsugi-VLA 语义，F88），跌倒恢复与数据引擎共享同一套资产。
3. **「并发推理」——远程 API 比赛里，唯一不花钱的资源是执行期的空闲 GPU。** 评测系统发 obs、等 action、执行 chunk；这几秒里我方推理服务器在空转。把它变成候选生成+边界预提交验证（PACT-VLA 语义），stall 从 450ms 降到 180ms、K=4 候选把成功率上界从 p 推向 1−(1−p)^K——这是全场唯一「零模型风险」的成功率杠杆：不动权重、不碰合规雷区（开放问题 35）、可回退、可孪生预演。

**严谨定义（再给定义）**：

1. **EvalBus（评测中间件拦截器链）**：主链 [obs_adapter → router(24) → backend(19/27) → SRS(22) → nudge(13) → anti-fall(28) → ratelimiter → api_client] + 旁路 [telemetry → replay_logger(25) → fed_hooks(26 统计侧)]；契约四元组 (in_schema, out_schema, latency_ub, fail_semantics)；fail-closed=SRS/nudge/anti-fall（否决宁停不撞），fail-open=遥测/联邦钩子（绝不阻塞控制）；治理=集边界热切换+会话内 canary（前 m 集试运行）+SRS 触发自动回滚；延迟预算主链 ≤30ms（E44 审计）。
2. **并发推理引擎**：执行期以 obs_t 批量预生成 K 候选 chunk（GPU 空闲期，串行成本为零）；边界 obs 到达后以 L_verify(K)+L_kv+L_net 完成预提交重打分与选择性 KV 修复，选最优提交；K 随任务速度自适应（快任务 K=1 退化为纯流水线）；T_step = T_chunk + stall'（stall'≈180ms vs 串行 450ms）；三杠杆正交可叠加。
3. **恢复层**：防跌门 κ(a)=COM_proxy(a; stance, payload)∈{pass, clip}（几何包络，IP-U-17 供输入）；扶正原语 reerect(obj)=push→直立检测→resume place（IP-U-23 子程序复用）；续跑=SSM 重定位→状态一致性检查→低速恢复；恢复段成功演示与失败段一并入 IP-U-25 记分卡与 IP-U-03 恢复演示库。

**关键洞见**：第 6~10 轮依次证明「服务架构=模型」「元数据=模型」「训练信号可设计」「协议=可对齐分布」「评测运营=信息资产」；本轮补第六块——**边界内侧的每一毫秒与每一次失败都可经营**：远程 API 把我方智能压缩成一个服务进程，中间件链是这个进程的宪法（IP-U-29）；执行期空闲 GPU 是唯一免费资源，异步并发把它变成成功率（IP-U-27）；「跌倒」是被显式计分的干扰场景，恢复既是得分项也是免费数据（IP-U-28）。三者共居一个服务进程，EvalBus 是宿主。

**一句话押注**：押 **IP-U-27（异步流水线+预提交候选验证）托管于 IP-U-29（EvalBus）**——执行期空闲 GPU 是全场地唯一免费资源，best-of-K 候选搜索是唯一零权重变更的成功率杠杆（绕开开放问题 35），八篇 2026-10~11 文献（F87）把积木备齐、只差「远程评分协议内组装」这一步；EvalBus 让其余 21 项在真机时段安全共存，是所有其他项的宿主。

**本轮最大风险（一句话）**：异步候选的 obs 过期可能反噬——验证器弱时 best-of-K 会系统性选中「对新状态自信但错」的 chunk（PACT-VLA 的动机恰是修这个），必须先过 E41 并发探测门与 E42 验证器增益门（staleness 扫描、K 自适应、快任务退化 K=1）才准上线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 11 轮（新循环第 1 轮；灵感：中间件 / 跌倒恢复 / 并发推理）

> 轮次说明：上一轮为第 10 轮（灵感：需求洞察/联邦学习/快速原型，新增 IP-U-25/26，有效 20 项）。本轮在其上「深化+修剪」：新增 IP-U-27（并发推理服务层）、IP-U-28（防跌门与恢复层）、IP-U-29（EvalBus 评测中间件拦截器链）；修剪 IP-U-05（整体并入 IP-U-29）；深化 IP-U-01/03/04/09/13/17/19/22/24/25/26。新增 3、修剪 1，有效 **22 项**。§2.1~2.28、E1~E40、R-U-01~48、开放问题 1~36 承前有效，不再重述。

## 0. 本轮核查更新（新增 F82~F89，检索日 2026-12-01）

| # | 事实 | 来源 |
|---|---|---|
| F82 | challenges.html 复查：32 任务/32000 演示/169h 不变；七步流程第 5 步「按示例提交仓库，将模型部署为 observation→action 的 API 服务」、第 7 步「成功率与步骤分自动计算，结果实时反映到排行榜」原文在位（F80 维持）；页面含「得分点（满分 100）Scoring Steps」区域与 T00 示例任务卡——步分制 UI 已固化；参赛手册仍为外链（登录墙承 F73） | https://unibot.unitree.com/challenges.html |
| F83 | runs.html 复查：「Execution Log · Runs…支持按用户、模型、任务过滤，点击详情查看完整评测视频」原文在位，表格「即将发布 Coming Soon」（F78 维持） | https://unibot.unitree.com/runs.html |
| F84 | leaderboard.html 复查：副标题「Ranking · Live」+ 按用户/模型筛选 +「即将发布 Coming Soon 排行榜」——榜单仍无任何模型；「头部 <30%」为承前 F71 系信息，本轮无新头部数据可更新 | https://unibot.unitree.com/leaderboard.html |
| F85 | GitHub API：unibot_submission 最新 commit 仍 edd0a1c9（2026-08-21，"version 2, support observation-based frame-skipping stacking"），无新提交（F74 维持） | api.github.com/repos/unitreerobotics/unibot_submission |
| F86 | HF datasets API：unitreerobotics 命名空间 G1_Dex1_*/G1_Brainco_* 系列约 20 个数据集 2026-11-14~11-23 批量更新（Store/Stock/Sort/Storage/Shoe Rack Placement/Packaged Bread 等），另有 unitree_sim_isaaclab_usds（2026-11-23）——底座语料持续灌入且近期任务名高度放置/收纳主导，place-dominant（F75）再获佐证 | huggingface.co/api/datasets?author=unitreerobotics |
| F87 | **arXiv 并发推理簇（2026-10~11，8 篇）**：PACT-VLA 2610.28019（异步执行期生成的 chunk 条件于过期 obs，提交时以最新 obs 对多候选验证选择）、SR-VLA 2611.22356（predicted-input lookahead+选择性 KV cache 修复，降 stall）、FlowPAC 2611.28256（流引导视觉 token 剪枝+动作缓存，动态资源分配）、TrailBlazer-R 2611.36064（轻量 drafter 并行候选动作路径）、VSpark 2611.22666（AR-VLA 投机解码）、Zora 2611.11098（检索式投机+软硬件协同设计）、DelayOPSD 2611.30534（异步策略 stale-obs 退化的在策略自蒸馏）、2611.36009（世界动作模型投机动作生成） | arXiv API（2026-12-01） |
| F88 | **arXiv 跌倒恢复簇（2026-08~11，6 篇）**：ReLoco 2611.23916（行走+任意姿态起身+指令恢复统一本体感知策略）、ROOF 2610.42097（头顶约束下起身：先腾空再组织支撑）、RISE 2610.30061（感知恢复的测试时运动转向——同一倒伏姿态多种起身路线按任务目标选择）、KungfuAthleteBot 2610.03388、GigaBrain-WBC-0.5 2608.18234（全身跟踪行为世界模型）、I-BFM 2610.06129（鲁棒人形交互）；**Kintsugi-VLA 2609.31048：失败 rollout 经 interventional recoverability 转为针对性恢复训练数据（失败段=恢复监督，非丢弃）** | arXiv API（2026-12-01） |
| F89 | 官网反爬现场：curl 无浏览器头/高频时间歇返回 7KB 动画占位页，带 UA 的抓取稳定可达——情报脚本需 UA+退避；同时是「我方 API 客户端必须重试幂等+退避」的现场旁证（并入 IP-U-29） | 本轮抓取日志 |

**上一轮结论存废**：F78/F80/F81/F74 复核全部维持（F82~F85）；上轮 §2.26~2.28、E38~E40、R-U-46~48、开放问题 34~36 全部保留。新事实不推翻上轮，只扩展（并发推理簇、跌倒恢复簇、语料更新明细、步分 UI 固化、反爬旁证）。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 中间件 | 官方七步第 5 步「部署为 observation→action 的 API 服务」（F82）；F89 反爬旁证重试幂等必要性 | 协议边界由官方定，边界内侧的一切由我们定：路由/否决/裁剪/重试/记账全是拦截器；散装工程→有契约的中间件链 | IP-U-29 新增；IP-U-05 并入；§2.31 |
| 跌倒恢复 | 干扰轴被官方单列计分（承前五轴）；ReLoco/ROOF/RISE 全是全身运动假设（F88）；Kintsugi-VLA 失败段→恢复数据（F88） | 两种「跌倒」：本体失稳（低频高损：集死+配额浪费）与物体倾倒（高频中损：干扰轴主场景）；恢复=显式计分项+免费数据源 | IP-U-28 新增；IP-U-03/04 深化；§2.30 |
| 并发推理 | PACT-VLA/SR-VLA/FlowPAC/DelayOPSD 等 8 篇积木齐备（F87）；chunk 执行期我方推理服务器 100% 空闲 | 远程 API 比赛中唯一免费资源=执行期空闲 GPU：候选预生成+边界预提交验证，把墙钟换成功率，零权重变更（绕开开放问题 35） | IP-U-27 新增（P0）；§2.29 |

## 2. 定量推导（承前 §2.1~2.28；本轮 §2.29~2.31）

### 2.29 并发推理的延迟与候选账（IP-U-27）

```text
协议约束（承 F82 第 5 步）：评测系统发 obs ⇒ 我方回 action chunk。
执行期（T_chunk 内）推理服务器空闲 = 全场地唯一免费资源。

杠杆① stall 隐藏（纯工程）：
  串行：每边界 stall = L_infer + L_net（先验 350+100=450ms，E41 实测校准）
  预提交候选：执行期以 obs_t 预生成 K 候选；边界 obs 到达后仅做
    验证+选择性 KV 修复（SR-VLA 语义）：
    stall' = L_verify(K) + L_kv + L_net ≈ 15ms×4 + 20 + 100 = 180ms
  数字例：T_chunk=2.0s ⇒ T_step 2.45→2.28s（预提交）⇒ 墙钟 −7%；
    若协议允许多在途请求（E41 探测，OQ38）：T_step=max(T_chunk, stall') ⇒ −18%
  集内步数余量同比例放大 ⇒ 步分联动（IP-U-01）
杠杆② L_infer 压缩（互补，离线标定后启用）：
  投机解码（TrailBlazer-R/VSpark/Zora）+ 视觉剪枝/动作缓存（FlowPAC）
  先验可再压 L_infer 30~50%
杠杆③ K 路候选搜索（换成功率）：
  oracle：p_K* = 1−(1−p)^K；p=0.55, K=4 ⇒ 0.959
  验证器 (tpr=0.85, fpr=0.08)：p_K ≈ p_K*·P(pick good|≥1 good) ≈ 0.89
  验证器=SSM 可达性 + SRS + 失败签名判别器（IP-U-25 记分卡当训练数据）
staleness 对冲（PACT-VLA 动机）：候选条件于过期 obs——预提交重打分
  （最新 obs）+ 选择性 KV 修复 + K 随任务速度自适应（快任务 K=1）；
  DelayOPSD 式自蒸馏在离线训练侧做，不占评测时段
合规性：全程零权重变更 ⇒ 完全绕开 OQ35；候选与打分日志照常入 IP-U-25 资产
```

### 2.30 防跌/恢复的期望值账（IP-U-28）

```text
三层翻译（跌倒恢复 → 桌面协议）：
① 本体防跌门（fail-closed 拦截器）：
  κ(a)=COM_proxy(a; stance, payload)，几何包络计算 <1ms（IP-U-17 供输入）
  EV_clip = P_fall·P_clip·L_rem − ε_reach·L_norm
  先验：P_fall=0.02（干扰轴 ~0.08）、P_clip=0.8、L_rem≈4 步、
        ε_reach=0.5%、L_norm≈5 步
  ⇒ ID 轴 +0.064−0.025 ≈ +0.04 步/集（≈+0.6%）；干扰轴 ≈ +0.23 步/集（≈+4%）
  另有配额保险价值：一次跌倒的复位时间摊销=烧稀缺评测时段（C5）
② 物体扶正原语（fail-soft）：
  干扰轴与 stack/onto 场景 P_knock≈0.12，扶正成功率 s_r（孪生先验 0.6）
  × 挽救 Δ≈2 步 ⇒ EV_re-erect ≈ 0.12×0.6×2 = +0.14 步/集 ≈ +2.3% 相对（E45 实测）
③ 跌后续跑（尾部 salvage，最低优先）：
  EV_resume = P_fall_res·s_resume·L_rem，s_resume=SSM 重定位成功率×保守折扣 0.5；
  仅在协议暴露本体状态时启用（OQ37）；协议安全子集=默认只做①②
数据联动：恢复段成功演示 + 失败归因队列（IP-U-25）→
  Kintsugi-VLA 语义的恢复训练数据（失败段=恢复监督）→ IP-U-03
```

### 2.31 EvalBus 拦截器链的预算账（IP-U-29）

```text
主链（每步，fail 语义标注）：
  obs_adapter(5ms) → router(3ms, IP-U-24 三档) → backend(双速 19 / 异步引擎 27)
  → SRS(8ms, fail-closed) → nudge(2ms, fail-closed) → anti-fall(1ms, fail-closed)
  → ratelimiter(1ms) → api_client(重试+幂等+UA 退避，F89 旁证)
旁路（fail-open，绝不阻塞主链）：
  telemetry → replay_logger(IP-U-25) → fed_hooks(IP-U-26 统计侧)
延迟预算：主链拦截总开销 ≤30ms（占 L_infer 350ms 的 8.6%；E44 实测审计）
契约：每拦截器 (in_schema, out_schema, latency_ub, fail_semantics)
治理：集边界热切换（配置/权重）+ 会话内 canary（前 m 集试运行）
  + SRS 触发自动回滚 + 回放日志全量入资产
工程等式：22 项创新点 = 1 条链上 ≤10 个拦截器 + 3 个后端；
  A/B=拦截器配置 diff 而非代码分叉；新增创意=插插件，不是改服务
```

## 3. 研究空白矩阵 v8（新增并发推理簇/跌倒恢复簇；承前结论：无 ≥3 命中）

约束口径承前：**C1** 固定接口 chunk 评测（远程 API）；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文簇 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| 并发推理/异步执行簇（PACT-VLA 2610.28019 / SR-VLA 2611.22356 / FlowPAC 2611.28256 / TrailBlazer-R 2611.36064 / VSpark 2611.22666 / Zora 2611.11098 / DelayOPSD 2611.30534 / 2611.36009） | ◐ | ✗ | ◐ | ✗ | ◐ | 全部假设本地部署/边缘平台、模型自身控制执行节奏；无远程评分 API 内的 stall-步分换算、预提交验证×失败签名判别器组合 |
| 跌倒恢复/全身控制簇（ReLoco 2611.23916 / ROOF 2610.42097 / RISE 2610.30061 / KungfuAthleteBot 2610.03388 / GigaBrain-WBC-0.5 2608.18234 / I-BFM 2610.06129） | ✗ | ✗ | ◐ | ✗ | ◐ | 恢复=全身运动/仿真特权专家假设；无桌面协议内「防跌几何门+物体扶正原语+干扰轴计分」组合 |
| 失败→恢复数据（Kintsugi-VLA 2609.31048） | ✗ | ✗ | ◐ | ✗ | ◐ | 仿真特权专家管线；UniBot 场景恢复数据来自真机失败归因队列（IP-U-25→03），无力觉/特权 |
| 联邦 VLA 簇、TTA 风险簇、失败归因簇、放置/轨迹先验簇等（F76/F79/F69/F61/F62/F63 承前） | ✗/◐ | ✗/◐ | ◐ | ✗ | ◐ | 承前结论不变（空白格⑨⑩维持） |

**矩阵结论 v8**：仍无 ≥3 命中；C1∩C4、C2∩C4 依然为空。空白格更新为十二个（承前①~⑩）：⑪**「远程评分 API 内的异步流水线×预提交候选验证×步分目标」**——并发簇全部是本地部署假设，协议内 stall-步分换算无人做（IP-U-27 独占）；⑫**「桌面协议内防跌几何门×物体扶正恢复原语×五轴干扰计分」**——恢复文献全是全身控制假设（IP-U-28 独占）。

## 4. 创新点清单 v11（22 项有效；★=本轮深化/改写/新增）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v11 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | ★ 异步引擎墙钟节省直接放大步数余量（§2.29 杠杆①③联动） |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 不变（扶正/续跑复用 SSM 重定位） |
| IP-U-03 | 失败挖掘 + 五轴协议对齐增广数据引擎 | P0 | ★ Kintsugi-VLA 收据：失败 rollout→恢复数据；接管库扩为恢复演示库（与 28 共享） |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | ★ 干扰检测事件→触发扶正/续跑子程序（恢复层事件源） |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 不变（榜单实时承前 F80） |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ 速度0 职责+E41~E45 演练（并发审计/验证器/防跌/扶正） |
| IP-U-13 | 预测占据动态避障层 | P1 | ★ nudge 门与 anti-fall 门同链级联（filters 顺序固定 fail-closed） |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | 不变（语料更新承 F81/F86） |
| IP-U-16 | 跨任务操作知识图谱 OG-KG v2 | P1 | 不变 |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | ★ 关节空间执行层为 anti-fall 门提供 COM-proxy 几何输入 |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v8：新增空白格⑪⑫ |
| IP-U-19 | 云边协同双速服务架构 | P0 | ★ EvalBus 承载；云层宿主异步引擎（backend 二选一切换） |
| IP-U-20 | 服务级分层长期记忆系统 | P1 | 不变（L1=联邦服务器承前） |
| IP-U-21 | KG 模式归纳-巩固引擎 SICE | P0 | 不变（MDL 准入门承前） |
| IP-U-22 | KG 编译的符号运行时监督器 SRS | P1 | ★ SRS=fail-closed 拦截器，契约化进 EvalBus |
| IP-U-23 | 放置闭环原语 PLC | P1 | 不变（扶正后 resume place 复用其子程序） |
| IP-U-24 | OOD 感知路由与跨集边际化 | P0 | ★ router=EvalBus 主链首个决策拦截器 |
| IP-U-25 | 失败归因记分卡与评测日志资产化 | P0 | ★ 归因分类学增加 recovery 原语（扶正/续跑段也入记分卡） |
| IP-U-26 | Episode 级联邦聚合 | P1 | ★ 统计侧钩子=EvalBus 旁路拦截器；参数侧三关承前 |
| IP-U-27 | ★ 并发推理服务层（新增） | **P0** | 重写见下 |
| IP-U-28 | ★ 防跌门与恢复层（新增） | **P1** | 重写见下 |
| IP-U-29 | ★ EvalBus 评测中间件拦截器链（新增） | **P0（架构）** | 重写见下 |
| ~~IP-U-05~~（并入 29） / ~~IP-U-07~~（并入 22） / ~~IP-U-12~~（并入 19） / ~~IP-U-10~~（并入 08） | — | — | 承前+本轮退役 |

### IP-U-27 ★ 并发推理服务层：异步流水线+预提交候选验证（新增 P0）

- **动机**：F82（远程 obs→action API、执行期服务器空闲=唯一免费资源；步分 UI 固化=墙钟联动）+ F87（8 篇积木：PACT-VLA 预提交验证、SR-VLA KV 修复、FlowPAC 剪枝缓存、TrailBlazer-R/VSpark/Zora 投机、DelayOPSD 自蒸馏）。候选搜索把墙钟换成功率，零权重变更绕开 OQ35。
- **与现有方案差异**：并发簇全在本地部署假设（模型自控执行节奏）；本项在远程评分协议内做 stall→步分换算，且验证器用 IP-U-25 失败签名判别器训练——候选选择器与归因记分卡共享数据资产；K 自适应（快任务 K=1）是对 staleness 的任务级对冲。
- **技术可行性**：高（杠杆①纯工程；②需离线标定；③判别器冷启动先用 SSM 可达性+SRS 规则版）；核心不确定=协议是否允许多在途请求与 obs 到达节奏（E41 探测，OQ38）。
- **所需资源**：自有 GPU 服务器（已部署）；无新数据（判别器冷启动用孪生+历史日志）。
- **落地步骤**：①E41 协议探测+流水线审计；②预提交验证 MVP（规则验证器，K=2 起步）；③失败签名判别器训练；④投机/剪枝离线标定（杠杆②）；⑤K 自适应策略（任务速度分档）。
- **风险**：R-U-49（staleness 反噬）；R-U-51（与 EvalBus 集成复杂度）。

### IP-U-28 ★ 防跌门与恢复层：本体防跌+物体扶正+跌后续跑（新增 P1）

- **动机**：干扰轴显式计分（承前五轴）；跌倒两种形态=本体失稳（集死+配额浪费）与物体倾倒（高频中损，F86 语料 place/收纳主导下 stack/onto 高频）；Kintsugi-VLA（F88）给「失败段→恢复数据」范式，恢复演示与 IP-U-03 失败锚定共享队列。
- **与现有方案差异**：恢复簇全是全身运动控制/仿真特权专家（F88）；本项是桌面协议内的几何防跌门（不需全身控制权）+扶正操作原语（不需 locomotion）+SSM 重定位续跑；恢复数据来源=真机失败归因而非特权专家。
- **技术可行性**：防跌门高（几何计算，IP-U-17 供输入）；扶正中（新原语需孪生训练）；续跑低优先（依赖 OQ37）。
- **所需资源**：无新数据（孪生扰动谱）；扶正原语需少量孪生训练算力。
- **落地步骤**：①COM-proxy 防跌门进 EvalBus（E43 膝点校准）；②扶正原语孪生训练（E45）；③恢复段入 IP-U-03 演示库与 IP-U-25 记分卡；④续跑子程序（视 OQ37 结论）。
- **风险**：R-U-50（过保守/协议不可行）；扶正二次碰撞（E45 门 <10%）。

### IP-U-29 ★ EvalBus：评测中间件拦截器链（新增 P0·架构）

- **动机**：F82 第 5 步「部署为 observation→action 的 API 服务」——我方全部智能住在边界内侧进程；第 6 轮「服务架构=模型」的本轮形式化。22 项创新点需安全共存：SRS 否决、nudge、路由、联邦钩子、遥测、回放——统一为契约化拦截器链；并发推理（27）与联邦聚合（26）这类改变服务行为的组件没有 canary/回滚就不敢上真机。
- **与现有方案差异**：机器人中间件（ROS/DDS）解决通信与消息传递；本项是**策略服务中间件**：拦截器=策略决策点，带 fail 语义（fail-open/fail-closed）、延迟预算、契约测试、集边界热切换、会话内 canary+自动回滚——ROS 无「策略否决权」概念。
- **技术可行性**：高（全部为既有组件重组）；成本在契约测试与演练纪律（E44）。
- **所需资源**：无新数据/算力；1 人周级工程。
- **落地步骤**：①拦截器接口+契约测试定稿；②主链/旁路编排落地（IP-U-05 内容迁入：ratelimiter、重试幂等、UA 退避——F89 旁证）；③canary+回滚演练（E44）；④每拦截器延迟审计（≤30ms 总预算）。
- **风险**：R-U-51（复杂度反噬：拦截器叠加引入 bug 面/延迟）。

### 其余项 v11 修订摘要

- **IP-U-01**：异步引擎墙钟节省放大集内步数余量，步分联动（§2.29）；提交纪律承三速阶梯。
- **IP-U-03**：Kintsugi-VLA（2609.31048）收据——失败 rollout→恢复训练数据；接管脚本库扩为恢复演示库，与 IP-U-28 共享队列。
- **IP-U-04**：干扰检测事件（碰撞/倾倒/遮挡）成为恢复层触发源；防御策略承前。
- **IP-U-09**：速度0 职责新增 E41 并发审计、E42 验证器增益、E43 防跌膝点、E45 扶正校准。
- **IP-U-13**：nudge 门与 anti-fall 门同链级联，顺序固定（SRS→nudge→anti-fall），全部 fail-closed。
- **IP-U-17**：关节空间执行层输出 COM-proxy（stance+payload 几何包络）供防跌门，<1ms。
- **IP-U-19**：双速架构由 EvalBus 承载；云层宿主异步引擎，边缘仅执行合并结果（承 §2.11 双速语义）。
- **IP-U-22**：SRS=主链 fail-closed 拦截器，契约化（in/out schema+8ms 上界+否决语义）；安全冻结承 R-U-47。
- **IP-U-24**：router=主链首个决策拦截器，三档路由承前；路由配置=EvalBus A/B 的一等公民。
- **IP-U-25**：归因分类学增加 recovery 原语（扶正成功/续跑成功也是过程分资产）；候选打分日志（IP-U-27）一并入资产。
- **IP-U-26**：统计侧 fed_hooks=EvalBus 旁路拦截器（fail-open）；参数侧维持三关（MDL 门+SRS 冻结+E38 ID 回退）承前。

## 5. 算法骨架（Policy_Step v11；★=本轮新增/改写）

```text
Algorithm: ★EvalBus_v11（每步主链；边缘进程）
Input: obs_t, ctx, C=[adapter, router, backend, SRS, nudge, fallgate, ratelimit, api]
1.  o' ← adapter(obs_t, ctx)                     # resize/metadata 承前
2.  route ← router(o', L1_buckets)               # IP-U-24 三档
3.  a_raw ← backend(route, o')                   # 双速 19 / 异步引擎 27
4.  for f in [SRS, nudge, fallgate]:             # 顺序固定，fail-closed
5.      a_raw ← f(a_raw, o'); if veto: return SAFE_ACTION
6.  ratelimit.wait(); api.submit(a_raw)          # 重试+幂等+UA 退避（F89）
7.  spawn: telemetry→replay_logger(25); fed_hooks(26 统计侧)   # 旁路 fail-open

Algorithm: ★AsyncChunkEngine_v11（云层；承 PACT-VLA 2610.28019 / SR-VLA 2611.22356 语义）
1.  while executing chunk_n:
2.      Cands ← batch_generate(policy, obs_t, K)         # 空闲 GPU 并行预生成
3.  on boundary obs_{t+Δ} arrives:
4.      scores ← [verifier(c, obs_{t+Δ}) for c in Cands] # SSM 可达+SRS+判别器
5.      chunk_{n+1} ← argmax scores; KV.repair(selective)
6.  submit chunk_{n+1}; log(Cands, scores) → replay(25)
# K 自适应：任务速度档位（快 K=1 退化为纯流水线；慢/放置类 K=4）

Algorithm: ★FallGuard_ReErect_v11
1.  fallgate: κ(a) ← COM_proxy(a; stance, payload)       # 几何包络 <1ms
2.  if κ(a) > τ_clip: return clip_to_envelope(a)        # fail-closed
3.  on disturbance_event(IP-U-04) or knock_detect(SSM):
4.      if obj_toppled: reerect(obj) → confirm_upright → resume place (IP-U-23)
5.  on fall_detected (若协议暴露本体状态，OQ37):
6.      getup_if_allowed() → SSM.relocalize() → conservative_resume()
7.  recovery_segments → IP-U-03 恢复演示库（Kintsugi-VLA 语义）

Algorithm: FedAggregator_v10 / FailureAttributor_v10 / PlacementCloser_v10 /
           OODRouter_v10 / EdgeKernel / AsyncWorker / Consolidator / MemoryManager
  承前 v10，仅：①backend 接口统一为 EvalBus 拦截器契约；②MemoryManager 的
  L1 桶更新走 EvalBus 旁路 fed_hooks；③归因分类学加 recovery 原语。
# metadata 声明模板承前（T_a*、obs 最小键集、image_resize[240,320]）
```

## 6. 实验设计（E1~E40 承前；新增 E41~E45）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E41 并发探测与流水线审计 | IP-U-27/29 | 孪生+真机首时段：串行 vs 预提交候选 vs 全流水线；探测 API 多在途请求约束、超时、信用分（OQ38） | T_serial/T_pipe 实测、stall 节省、API 拒绝率、步分差 | stall 节省 ≥30%；API 拒绝率=0；无步分回退 |
| E42 候选验证器增益 | IP-U-27/25 | 孪生五轴偏移 × K∈{1,2,3,4} × 验证器 {SRS-only, SSM 可达性, +失败签名判别器}；obs 过期时间 Δ 扫描 | 成功率 vs oracle best-of-K、墙钟、staleness 退化曲线 | K=4 且判别器 ≥K=1 +3pt；墙钟不涨；重退化 <2pt |
| E43 防跌门阈值扫描 | IP-U-28/17 | 孪生注入扰动谱（推力/负载/远距）× τ_clip 梯度 | 拦截率、reach 成功率损失、膝点 | 膝点处 ε_reach ≤0.5% 且拦截率 ≥70% |
| E44 EvalBus 开销与回滚演练 | IP-U-29 | 全链契约测试+链路计时+canary 回滚演练（集边界热切换） | 各拦截器延迟、总开销、回滚用时 | 总开销 ≤30ms；契约 100% 通过；回滚 ≤1 集 |
| E45 扶正原语校准 | IP-U-28/23 | 孪生：{瓶/盒/杯}×倒伏 4 朝向×扶正策略{推-停-推, 钩拉}×干扰注入 | 扶正成功率、二次碰撞率、用时 | 2 次尝试内成功率 ≥50%；二次碰撞 <10% |

## 7. 风险表 v11（R-U-01~48 承前；新增 R-U-49~51）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-49 | **异步候选的 obs 过期反噬**：验证器弱时 best-of-K 系统性选中「对新状态自信但错」的 chunk（PACT-VLA 动机即此）；快任务退化超过收益 | 中高 | 预提交重打分（最新 obs）+选择性 KV 修复+E42 staleness 扫描门+K 随任务速度自适应（快任务 K=1 退化为纯流水线） |
| R-U-50 | **防跌门过保守/协议不可行**：工作空间收缩伤 reach；API 可能不暴露本体状态（跌倒判定不可知） | 中 | E43 膝点校准+默认仅扶正不做本体恢复（协议安全子集）+OQ37 首时段核查 |
| R-U-51 | **EvalBus 复杂度反噬**：拦截器叠加引入 bug 面/延迟；canary 期间浪费评测集 | 中 | 契约测试+fail-open/closed 显式语义+E44 回滚演练 ≤1 集+配置 diff 审查 |

## 8. 开放问题（承前 1~36；新增 37~39 按 ROI 排序）

37. **本体状态暴露与跌倒判定规则**：API 是否暴露 IMU/腰腿关节/平衡状态？跌倒后 episode 终止还是可续跑？——手册（登录墙承 F73）+ 首时段实测（决定 IP-U-28 第③层的存废）。
38. **评测会话内的并发语义**：是否允许多在途 API 请求（全流水线）？obs 到达节奏（仅边界 vs 连续流）？速率与信用分上限？——E41 探测（先孪生模拟协议行为，再真机验证）。
39. **集边界热切换的合规边界**（承 OQ35 细化）：模型版本/拦截器配置在集边界的变更 vs 权重变更，协议如何区分？——首次评测与主办方确认。

## 9. 信息来源汇总（检索日 2026-12-01；★=本轮新增）

- 官网复查（webfetch，带 UA）：https://unibot.unitree.com/challenges.html（32/32000/169h 不变；★ 七步第 5 步 API 服务定义、第 7 步实时上榜 F80 维持；★「得分点（满分 100）Scoring Steps」UI+T00 示例卡）· runs.html（F78 维持）· ★ leaderboard.html（「Ranking · Live」副标题+Coming Soon）
- ★ GitHub API：unibot_submission 最新 commit edd0a1c9（2026-08-21）无变化
- ★ HF datasets API：unitreerobotics 命名空间 G1_Dex1_*/G1_Brainco_* 约 20 个数据集 2026-11-14~11-23 批量更新 + unitree_sim_isaaclab_usds（2026-11-23）（F86）
- ★ arXiv API（2026-12-01）：并发推理簇 2610.28019 PACT-VLA / 2611.22356 SR-VLA / 2611.28256 FlowPAC / 2611.36064 TrailBlazer-R / 2611.22666 VSpark / 2611.11098 Zora / 2611.30534 DelayOPSD / 2611.36009；跌倒恢复簇 2611.23916 ReLoco / 2610.42097 ROOF / 2610.30061 RISE / 2610.03388 KungfuAthleteBot / 2608.18234 GigaBrain-WBC-0.5 / 2610.06129 I-BFM；★ 2609.31048 Kintsugi-VLA（失败 rollout→恢复数据）
- ★ 工程备注：官网 curl 直连间歇返回反爬占位页（需 UA+退避，F89）——并入 IP-U-29 重试幂等设计
- 承前：F1~F81（官网四页、tasks_v2、WLA config、submission README、arXiv 记忆/避障/跨具身/神经符号/放置/steering/联邦/失败归因/TTA 簇）

**本轮一句话押注**：押 **IP-U-27（异步流水线+预提交候选验证）× IP-U-29（EvalBus 中间件链）**——执行期空闲 GPU 是全场地唯一免费资源，best-of-K 候选搜索是唯一零权重变更的成功率杠杆（绕开开放问题 35），八篇 2026-10~11 文献（F87）把积木备齐、只差「远程评分协议内组装」这一步；EvalBus 让 22 项创新点在真机时段安全共存，是所有其他项的宿主；IP-U-28 的扶正原语与防跌门作为干扰轴的廉价保险随链上线。
<!-- ARTIFACT:END -->
