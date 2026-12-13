# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v20 · ETHICS×PLATFORM：HARP+HCAE+RECOVERY（创新点清单 v11）

> 本产物区继承 U19 的 LITESAFE / GEO / LAT / BUDGET 思想，但按官方提交 API 做了一次硬约束修剪。v20 不再把真机 30Hz 力控、触觉、块内安全或 14B 在线世界模型当作可由参赛 API 实现的能力；评测端只允许提交方部署一个 policy，通过 WebSocket 接收 observation 并返回固定长度 action chunk。新增 I41–I47：**人优先恢复协议、风险受限动作专家、可恢复动作设计、分组公平证书、来源/最小权限治理、跨架构离线蒸馏、通用单模型部署面**。I1–I40 逐条给出继承、降级或归档处置。每条新点包含动机、与现有方案差异、技术可行性、所需资源、落地步骤与风险。事实来源与检索日期见 §11。

---

## 0. 方案概览

### 0.1 一句话

**一个 G1 通才 checkpoint 同时负责动作、步骤进展、危害、干预与 OOD 估计；HARP 在人移动物体时让行—重获—续做，HCAE 在分组保形风险预算内选择“步骤分收益最高且仍可恢复”的动作，UniDeploy 把单模型安全部署到 N 个端口并控制尾延迟；伦理审查由可证伪的恢复率、风险覆盖率和动作效用实验定义。**

### 0.2 参赛边界内的执行栈

```text
离线阶段
  ├─ 官方 32 个 LeRobot v3 数据集 → 场景/物体/轨迹分组切分
  ├─ 人为干预恢复集 + 危险负例集 + 五类泛化压力集
  ├─ MolmoAct2 / WALL-OSS / DreamZero 教师 → 单 student 蒸馏
  ├─ 同一 checkpoint 的辅助头：progress / harm / intervention / OOD / recoverability
  └─ 按任务族、难度、泛化组做 Mondrian 保形校准

评测阶段（每机器人一个端口，端口间 episode 状态严格隔离）
  evaluator
    → WS 8765..8765+N-1
    → per-port adapter：时间戳、shape/dtype/token 校验、延迟分桶
    → 同一 G1 generalist checkpoint
        ├─ VLM + flow-matching action expert（唯一动作策略）
        ├─ 轻量辅助头（与 backbone 联合训练，不另起在线模型）
        ├─ HARP 状态机：EXECUTE / SUSPECT / YIELD / REACQUIRE / RESUME
        ├─ HCAE：group-conditional conformal risk upper bound
        ├─ 动作整流：关节限位、速度/加速度、workspace、恢复裕度
        └─ 审计摘要：动作哈希、风险、延迟、状态转移；不保存原始图像
```

### 0.3 “单模型”边界

- 评测时只有一个学习到的动作模型；辅助头是该 checkpoint 的多头，不是按任务路由的 32 个模型。
- HARP/HCAE/整流器是确定性或校准后的运行时治理层，不宣称另一个通用策略模型。
- 离线教师、仿真和数据生成器只在训练期存在，不进入评测请求路径。
- 若组委会对“单模型”的解释包含“不得有后处理器”，需在报名前书面确认；备用方案是把 HARP/HCAE 合并进同一个端到端 checkpoint，仍保持一个 `Policy` 实例。

---

## 1. 2026-12-13 事实底座

| 编号 | 已核实事实 | 对方案的约束 | 来源 |
|---|---|---|---|
| F12 | 官网真实榜单尚未公开；`leaderboard_data.json` 明确由随机生成器产生，29.7% 等数字不是真实榜单 | 不得把随机演示名/分数当头部证据；榜单公开后重新做画像 | [S3][S4] |
| F13 | 任务为 32 项；难度容易 12、中等 12、困难 8；每项 2–5 个得分点，满分 100 | 目标应是预期步骤分，不只是二元成功；失败后保部分分有价值 | [S2][S5] |
| F14 | 任务 JSON 中 23 项含 unseen object 泛化说明，30 项含两种逐任务不同的人为说明 | 人为干预恢复与未见物品泛化是数据设计主线 | [S5] |
| F15 | 官方 HF 入口是 collection 下 32 个子集；本轮 API 快照合计 33,276 episodes、18,282,246 rows，全部 30fps、4 相机；32 个子集 README 均为 Apache-2.0 | 官网 32,000/169h 统计略滞后；训练前按子集 commit/hash 固定版本 | [S6][S7] |
| F16 | 官方 API 只提供 4 路 RGB、双臂/夹爪/下身/EE 与语言；`joint`/`ee` 二选一；固定 `T_a` chunk；`reset()` 清 episode 状态 | 辅助头、状态机、时序堆叠都必须能由这些观测实现 | [S7] |
| F17 | N 个机器人对应 N 个连续端口；可每端口独立进程或共享推理；共享时须并发与状态隔离 | 不能把一个同步阻塞模型服务直接挂到多端口 | [S7] |
| F18 | evaluator 记录每步响应延迟、波动和动作统计规律性，异常可能影响结果可信度 | p99、动作平滑、格式稳定是成绩工程的一部分 | [S7] |
| F19 | evaluator 在 chunk 执行完后才再次调用 `get_action`；官方观测无时间戳、力、触觉、深度 | 不能宣称块内闭环安全；决策龄只可测服务端请求到响应 | [S7] |
| F20 | 参考 websocket 服务在 async 路由里同步调用 policy；JPEG 只编码 uint8 通道末置图像，状态/动作无损 | 多端口共享需独立 worker/forwarder；动作严格 float32/shape | [S7] |
| F21 | 官方规则手册为登录可见的飞书文档，游客请求跳转登录 | 本轮不猜测未读条款；正式提交前必须登录复核并冻结版本 | [S12][S13] |
| F22 | MolmoAct2 为 5B VLA+flow action expert；官方报告 base≈180ms、adaptive depth≈790ms（H100），并承认 10–30 步整块开环、块间抖动、G1 仍需本机数据 | 是主基线候选，但必须 G1 后训练、缩短有效开环并处理块间连续性 | [S8][S10] |
| F23 | DreamZero 为 14B WAM，闭环约 7Hz；GR00T N1.5 为 3B flow transformer + world-model objective；WALL-OSS 为 4B Qwen-VL MoE | World Model 留作离线教师/辅助目标；在线优先 VLA+flow expert | [S9][S11][S14] |
| F24 | GR00T 模型卡要求非商业许可并强调 least privilege、action limits、guardrails、人监督；DreamZero 模型卡为 CC-BY-NC-4.0 | 许可与治理必须进入模型选择和发布清单 | [S11][S15] |

---

## 2. 创新点详细设计

## I41 HARP：Human-Aware Reacquire-and-Resume Protocol ★主押注

**动机**

30/32 个任务有明确的人为移动/阻挡说明。人不是随机背景噪声，而是会改变目标状态、路径和可达性的主动参与者。当前 VLA 常见失败模式是继续追踪旧目标，与人争用控制权，随后丢物、撞物并丢失已经获得的步骤分 [S5]。

**与现有方案差异**

- 常规 OOD 处理：发现不像训练分布就弃权、降置信或整条重规划；没有“识别人的意图—让行—重获—续做”的显式协议。
- HARP 把人为干预变成有监督的状态机事件；触发后不是把动作幅度整体缩小，而是先停止争用，再改变内部任务表征中的目标位置，最后恢复原任务。
- 让行、恢复和续做分别有标签与评价指标，可以独立消融，而不是只看最终成功率。

**【形式化】**

令历史观测为 \(o_{t-k:t}\)，动作历史为 \(a_{t-k:t-1}\)，构造干预证据：

\[
z^{int}_t =
[\Delta^{img}_t,\; \|\Delta q_t\|,\;
\|q_{t+1}-q_t-(q^{pred}_{t+1}-q^{pred}_t)\|,\;
\Delta g_t,\;m^{human}_t,\;c^{contact}_t],
\]

其中 \(\Delta^{img}\) 是跨相机时序视觉变化，\(m^{human}\) 是轻量人/手臂区域证据，\(c^{contact}\) 是由动作—观测残差推断的接触事件。同一 checkpoint 的辅助头输出：

\[
p_{int}=f_{\theta_{int}}(z^{int}_t).
\]

迟滞状态机：

\[
S_t=
\begin{cases}
S_1, & p_{int}>\tau_{on}\\
S_0, & S_1\land p_{int}<\tau_{off}\\
S_2, & S_1\land \text{human priority conflict}\\
S_3, & S_2\land \text{new observation acquired}\\
S_4, & S_3\land \text{target reacquired}.
\end{cases}
\]

在 \(S_2\) 中优先输出保持/小幅回退，且不主动松开稳定抓持；在 \(S_3\) 重识别目标位置和状态；在 \(S_4\) 从最近可靠子目标续做。

**技术可行性**

高。官方允许请求 RGB 历史与双臂状态；可声明 `[-2,-1,0]` 或更稀疏历史。无需新传感器、人脸身份识别或额外在线大模型。关键风险是区分“人在干预”与传送带/物体自然运动，可通过腕部相机、动作残差和迟滞联合处理。

**所需资源**

- 真机人为恢复数据：30 个有人扰动任务各约 30 个有效 episode，合计约 900 episodes、8–12 小时。
- 标注：干预起止、目标新位置、让行动作、恢复动作、最终是否续做成功。
- 算力：辅助头训练可在 1–2 张 A100/H100 上随主模型后训练完成；推理只增加轻量视觉时序差异与 MLP 头。
- 接口：N 端口各维护一份 HARP 状态，端口之间禁止共享 episode 状态。

**落地步骤**

1. 先用公开任务 JSON/示例视频建立“明显移动 vs 自然运动”原型，不立即上真机。
2. 采集覆盖左/右移动、前/后移动、抓持中移动、路径阻挡、已抓物被移动的最小干预集。
3. 训练 intervention head；按任务和干扰类型做保形校准。
4. 在本地 client 中实现 HARP 状态机，先只输出保持/重获动作，不接主动作专家。
5. 接入动作专家，逐级开放 YIELD、REACQUIRE、RESUME；每一级单独过安全与成功率门。
6. 真机验证假阳性、恢复延迟、人与机器人同时运动时的冲突处理。

**风险**

- **R108**：假阳性导致机器人频繁让步，步骤分下降。缓解：\(\tau_{on}>\tau_{off}\)、最短保持时间、只在“运动与任务目标相关”时触发。
- **R109**：人脸/人员隐私风险。缓解：只做瞬时人体区域检测，不做身份识别，不保存原始帧，审计只存哈希与事件类型。
- **R110**：检测到干扰但重获失败。缓解：设恢复时限，超时回到保持；将“正确让行但未恢复”和“错误争用”分开计分。

---

## I42 HCAE：Harm-Constrained Action Expert ★主押注

**动机**

步骤分是多里程碑的。例如抓取成功但放置错误仍可能保留 30–50 分；反之，一次危险推动可能清零后续所有步骤。动作模型需要的不只是“像示范”，还要显式估计“这段 chunk 的潜在危害和可恢复性” [S5][S7]。

**与现有方案差异**

- 传统安全过滤：动作越界就裁剪或停止；不考虑任务收益，容易用过度保守换安全。
- HCAE：在同一 checkpoint 内联合预测步骤进展、危害、干预、OOD 与可恢复性；用分组保形上界把风险变成可审计约束，再在可行集中最大化步骤分。
- 所谓伦理审查不再是一句拒答原则，而是“风险预算 + 效用排序 + 可恢复性”的组合优化。

**【形式化】**

辅助头：

\[
\widehat Q_{step}(a,o),\quad
\widehat r_{harm}(a,o),\quad
\widehat Q_{recover}(a,o),\quad
p_{ood}(o).
\]

离线风险标签 \(y_{harm}\in\{0,1\}\) 来自碰撞、掉落、夹持失稳、不可逆位置改变、异常力/速度代理事件。以组 \(g\) 的非一致性分数：

\[
s_i^g=\max(0,y_{harm,i}-\widehat r_{harm,i}),
\qquad
q_{1-\alpha}^g=\operatorname{Quantile}_{1-\alpha}\{s_i^g\}.
\]

风险上界：

\[
U_{harm}(a)=q_{1-\alpha}^{g(a,o)}+\widehat r_{harm}(a,o).
\]

决策：

\[
a^\star=\arg\max_{a\in\mathcal A_{safe}}
\left[
\widehat Q_{step}(a)-\lambda U_{harm}(a)+\beta\widehat Q_{recover}(a)
\right],
\]

约束：

\[
U_{harm}(a)\le\epsilon_g,\qquad
\widehat Q_{recover}(a)\ge\rho_{min}.
\]

若可行集为空，按顺序选择：保持当前安全姿态 → 回退到上一可恢复姿态 → 重获目标 → 真正停止。\(\epsilon_g\) 按任务风险与难度预先冻结，不能在测试集上调。

**技术可行性**

中高。动作专家本来就是 flow matching，可在少量噪声 seed 下得到候选 chunk；轻量风险头可从同一视觉/状态 embedding 读取。保形校准只需离线数据。最大工程难点是风险标签一致性和候选生成开销，因此第一版可只用主候选 + 确定性投影，不启用多候选搜索。

**所需资源**

- 约 2,000–5,000 个带风险标签的片段：成功、抓取失败、碰撞、掉落、滑移、危险速度、超工作区。
- 约 500–1,000 个真机碰撞前候选近邻样本；优先用仿真/回放筛选，再真机确认少量边界样本。
- 算力：辅助头与主模型联合后训练；风险校准 CPU 即可。
- 接口：推理时增加 1–2 次 MLP 头，候选搜索先设为关闭。

**落地步骤**

1. 建立风险事件本体和互斥标签；区分“任务失败”与“不可接受危害”。
2. 用官方示范标出正常动作分布，生成速度、加速度、workspace 和碰撞近邻负例。
3. 训练 harm/progress/recover 辅助头；暂时不改变动作，先验证排序 AUC 与校准。
4. 按任务族、难度、泛化组做 Mondrian 分位；样本少的组使用层级回退并加保守膨胀。
5. 先仅对速度/加速度/workspace 越界动作启用投影，再逐步加入 harm 上界。
6. 用效用—风险 Pareto 选择 \(\epsilon_g\)，禁止为提高成功率事后放宽危险阈值。

**风险**

- **R111**：风险标签把普通失败误当严重危害，模型过度保守。缓解：事件本体分离、严重度加权、校准后做效用门。
- **R112**：分布漂移使保形覆盖失效。缓解：按端口/批次/时间做漂移监控，样本不足组用全局/父组保守分位。
- **R113**：多候选搜索增加延迟与动作不规律。缓解：第一版不开搜索；任何搜索必须单独过 p99 和动作平滑门。

---

## I43 RAR：Recoverability-Aware Action Design 可恢复动作设计

**动机**

许多桌面任务的灾难不是一次碰撞，而是机器人把物体推到不可抓取区域、用错误姿态夹住、或在空间中形成不可达姿态。伦理上应减少不可逆损害，竞赛上也应保留此前拿到的步骤分。

**与现有方案差异**

- 常规动作平滑只约束相邻帧差；RAR 约束的是“执行后是否还能完成任务、还能否安全释放/回退”。
- 不以 action norm 小作为安全代理，而是估计 chunk 末状态到安全可恢复集合的距离。
- 与 HCAE 共用同一辅助头和候选动作，不新增在线模型。

**【形式化】**

定义可恢复集合 \(\mathcal R_{o,t}\)：从当前状态存在一条满足运动/碰撞约束、能保住或安全释放目标物的短程策略路径。用学到的 recoverability head 近似：

\[
Q_{rec}(a,o)=\widehat P(s_{t+H}\in\mathcal R_{o,t}\mid a,o).
\]

并加入可达性代理：

\[
d_{reach}(s')=\min_{q\in\mathcal Q_{safe}}\|FK(q)-p_{target}\|_1.
\]

动作选择偏好：

\[
a^\star\leftarrow a^\star+\beta[Q_{rec}(a^\star)-\max_{a\in\mathcal A}Q_{rec}(a)]
\]

或直接约束 \(Q_{rec}\ge\rho_{min}\)。不强制所有动作走最短路；对插拔、倒液、精细放置等本身不可逆任务，允许较低 \(\rho_{min}\) 但提高风险上界和力/速度限制。

**技术可行性**

中。可先用几何可达性 + 数据驱动 proxy 做低成本版本，不必完整学习通用逆动力学。真正难点是定义“已获得步骤分仍可保留”。

**所需资源**

- 离线构造“动作前半段成功、末段破坏”的反事实轨迹，以及可恢复/不可恢复标签。
- 目标物可达性和夹爪释放稳定性的轻量几何模块；可复用 I24 的 embodiment adapter。
- 真机数据约 300–600 个边界 episode。

**落地步骤**

1. 用关节空间可达性、目标物相对位姿和夹爪开度定义可恢复 proxy。
2. 从失败回放中标注“可恢复”“需重获”“不可恢复”。
3. 训练辅助头并在离线候选动作中比较。
4. 仅对高风险/高价值任务启用强恢复约束，对容易任务只监控。
5. 做“主动保步骤分”消融：动作错误但仍保留部分分的比例。

**风险**

- **R114**：恢复 proxy 过于保守，机器人拒绝必要的大幅动作。缓解：只作为风险条件或 tie-break，不覆盖主任务目标。
- **R115**：错误 proxy 把真正不可逆动作判为可恢复。缓解：按任务关键状态校准，关键释放/倒液动作单列高风险组。

---

## I44 GC-Fair：分组保形与泛化公平审计

**动机**

未见物品只在 23 个任务的 JSON 中显式出现，但所有任务都有物体外观、材质、颜色、形状与尺度变化。若用全数据平均分位校准，稀有物品/大物体/透明物体的风险会被大量常见样本掩盖；这既是安全问题，也是不公平泛化。

**与现有方案差异**

- 只报总体成功率的评测看不出哪个对象组被系统性牺牲。
- GC-Fair 用场景/物体实例分组切分训练验证数据，再按任务族、难度、物体属性和泛化轴做分层保形与效用报告。
- 校准保证和成绩同时看，最坏组不能被总体平均“买平”。

**技术可行性**

中高。原始数据有图像和动作，可通过视觉 embedding 聚类估计物体/场景实例；真正的物理实例 ID 若元数据没有，需人工/视觉复核。分层保形与 I42 共用。

**所需资源**

- 对 32 个数据集各做实例聚类抽样与人工校正。
- 五类压力轴数据：位置、干扰物、背景、未见物品、人为干预；每类至少覆盖高/中/低难度任务。
- 约 1–2 天自动报告 + 约 3–5 天人工复核。

**落地步骤**

1. 先做 episode 随机切分基线，但明确其可能泄漏。
2. 用 DINO/CLIP embedding + 场景文本聚类构建 object/scene group。
3. 以组为单位留出 unseen-object 与 unseen-background 验证集。
4. 按组风险、成功率、步骤分、假阳性和恢复率输出报告。
5. 对最差组定向补数据；补完后重新划分 group，避免同一对象跨 split。
6. 将“最坏组覆盖 ≥1−α”设为发布门，不允许只报总体均值。

**风险**

- **R116**：聚类把同类不同实例错误合并或拆分。缓解：自动聚类 + 人工抽检 + embedding 邻域稳定性。
- **R117**：稀有组样本不足，保形分位本身不稳。缓解：层级 back-off、保守区间、报告有效样本量，不伪称精确覆盖。

---

## I45 P3-Gov：Provenance, Privacy, least-Privilege Governance 来源/隐私/最小权限治理

**动机**

官方评测会记录交互数据，公开模型又存在 Apache、非商业等不同许可。若参赛系统把不同来源权重/数据混在一起而不做 provenance，或为了调试保存含人的原始视频，会形成合规与可信风险 [S7][S11][S15]。

**与现有方案差异**

- 伦理声明不等于工程治理。P3-Gov 产出机器可读的 SBOM、数据 commit/hash、许可兼容矩阵、观测最小集、审计保留策略和故障回退证据。
- 原始图像默认不落盘；本地审计只保留动作/观测哈希、风险分、状态转移、延迟、许可 ID。
- 每端口使用独立 session key/state，评测 token 只在必要握手与动作字段出现，不写日志。

**技术可行性**

高，基本不增加推理成本。UniBot 32 个子集 README 均为 Apache-2.0；候选模型许可不同，需在正式选型前核对权重、数据、代码和衍生物要求 [S6][S9][S10][S11]。

**所需资源**

- 1–2 名工程/研究成员完成 SBOM 与许可审查。
- 自动生成脚本：HF repo revision、SHA256、license、训练数据 lineage。
- 日志 schema 与脱敏测试。

**落地步骤**

1. 建立 model/data/code/dependency 四类 provenance manifest。
2. 对每个候选基线记录权重许可、代码许可、训练数据许可和目标部署场景。
3. 禁止在日志中保存 token、原始 RGB、语言原文；语言只存不可逆哈希或任务类别 ID。
4. 将人体检测限定为瞬时干预证据，不做人脸身份识别/生物特征模板。
5. 每端口生成 session nonce；reset 后清空历史、日志关联和模型 KV cache。
6. 提交前做一次离线抓包与磁盘扫描，确认无 secret、无原始帧泄露。

**风险**

- **R118**：过度脱敏妨碍复盘。缓解：经授权的本地短时加密环形缓存与显式保留期；默认对外只出摘要。
- **R119**：蒸馏输出的衍生许可存在争议。缓解：教师仅作研究对照，正式提交链由法务/组织许可负责人确认。

---

## I46 UniDistill：跨架构离线教师蒸馏为单 G1 学生

**动机**

公开候选各有优势：MolmoAct2 有动作推理与 bimanual 先验，WALL-OSS 有统一 CoT，DreamZero 有视频—动作联合世界模型，GR00T 有流匹配与多 embodiment 结构；逐一在线运行又太慢或太重 [S8]–[S11]。

**与现有方案差异**

- 不是多个模型在线投票，而是离线多教师生成/筛选训练信号，最终只部署一个 G1 student。
- 不只蒸馏动作均值，还蒸馏干预识别后的正确恢复动作、预期步骤分、风险排序和可恢复性。
- World Model 作为辅助视频/物理一致性损失，而不是评测时生成未来视频。

**技术可行性**

中。数据和代码公开程度不一，DreamZero/GR00T 有许可限制；MolmoAct2 与 WALL-OSS 更适合作为首选教师候选。跨教师输出需统一到 joint action、坐标系、时间戳和 chunk horizon。

**所需资源**

- 主训练：建议 4–8 张 H100/A100 级别，显存预算需按具体 student 估算。
- 教师推理：至少 1 台多 GPU 节点；DreamZero 14B 仅在许可允许时作研究对照。
- 训练数据：官方 32 子集 + 本地恢复集 + 离线反事实生成集。
- 工程：LeRobot v3 loader、统一 normalizer、action tokenizer 与坐标系对齐。

**落地步骤**

1. 先复现 MolmoAct2-5B 与 WALL-OSS-4B 中至少一个 G1 joint-space BC 基线。
2. 建立统一 30fps joint action chunk 表示和 32 任务均衡采样器。
3. 用官方成功轨迹做 BC；教师只对教师更可靠且本模型失败的片段给软目标。
4. 加 progress/harm/intervention/recover 多任务辅助损失。
5. 离线做 world/video consistency 辅助损失消融；若无净收益即删除。
6. 蒸馏后比较单教师、多教师、BC、BC+辅助头四组。

**风险**

- **R120**：教师错误被蒸馏，尤其在人工干预后的恢复。缓解：教师输出必须经规则/仿真/人工抽检筛选，不直接当真值。
- **R121**：算力投入过大而接口延迟不达标。缓解：先做小 student 与短 chunk 基线；大模型只做离线对照。
- **R122**：许可不允许目标用法。缓解：P3-Gov 前置阻断，不以“蒸馏”绕过许可。

---

## I47 UniDeploy：通用单模型的 deadline-aware、port-isolated 部署面

**动机**

官方要求 N 个连续端口，并记录延迟与动作规律性。重模型共享后端若调度错误，会同时拉高尾延迟并串 episode 状态；这类故障即使平均性能好，也可能使结果不可信 [S7][S20]。

**与现有方案差异**

- 普通 server 只实现协议；UniDeploy 把模型计算、episode state、风险校准、审计和故障旁路分层。
- 采用“每端口轻 endpoint + 共享 GPU worker”或“每端口独立进程”，不把同步推理直接放在多连接 async loop。
- 推理计算有明确档位：正常时用完整动作头；预算不足时输出保守、已验证的短程动作，不让异常动作格式或无意义大动作逃逸。

**技术可行性**

高。官方给两种 N 端口部署方式作为明确建议。未知的是最终 N 和参赛硬件配额，因此部署层必须支持配置化并发、显存水位和模型副本数。

**所需资源**

- 1–2 台 GPU 主机，显存、CUDA、驱动版本可配置。
- N endpoint + 共享 worker；每端口 session state。
- 延迟注入工具：GPU 争用、网络抖动、进程重启、端口并发。

**落地步骤**

1. 用官方 `run_server.py/run_client.py` 先完成 token、shape、dtype、reset 回归。
2. 为每个端口分配独立 `session_id`、normalizer state、干预状态与 KV cache。
3. 对模型 worker 设置并发上限、优先级队列和显存水位；不允许无界排队。
4. 记录每阶段耗时和返回动作统计；p99 超内部预算时逐级降档。
5. 为异常定义 fallback：最近安全 chunk、保持关节、停止，而不是 NaN/错 shape。
6. 在 N 端口并发下做 soak test；任何跨端口动作/状态相似性异常都视为 fail。

**风险**

- **R123**：端口数变化导致资源不足。缓解：按 N 自动选择副本/共享模式，启动前做显存 dry-run。
- **R124**：尾延迟导致 evaluator 看到不规律交互。缓解：固定 shape、预热、CUDA graph/编译（经数值回归）、按阶段分桶和迟滞降档。
- **R125**：fallback 过度保守导致成功率下降。缓解：fallback 仅在硬异常/硬上限触发；阈值与主模型分开校准。

---

## 3. 模型架构选择与主基线

| 路线 | 公开特征 | UniBot 适配判断 | 本轮定位 |
|---|---|---|---|
| MolmoAct2-5B + flow action expert | 5B；动作推理；per-layer KV 条件化；G1 需后训练；长 chunk 开环是官方承认弱点 | 语义/双臂/动作专家与任务匹配；主要风险是延迟与 G1 适配 | **主基线 A** |
| WALL-OSS-4B | Qwen2.5-VL MoE；统一 CoT；Apache 代码；LeRobot 流程 | 训练部署工具成熟，适合快速复现与工程对照 | **主基线 B** |
| GR00T N1.5-3B | SigLIP2/T5 + flow action transformer + world-model 目标 | 轻、跨视角；模型许可非商业 | 研究对照；许可确认后才可提交 |
| DreamZero 14B WAM | 视频+动作联合；约 7Hz；模型卡 CC-BY-NC-4.0 | 在线过重，许可受限 | 离线教师/世界模型消融，不作在线主模型 |
| 自建小型 VLA student | 可按 UniBot joint schema 训练；便于多辅助头 | 延迟/成本最低，可能牺牲语义泛化 | I46 的降本版 |

**选择原则**

1. 先用相同数据切分复现 A/B 两个 BC 基线，不先押具体模型。
2. 以“平均成功率、步骤分、p50/p99、动作规律性、尾端任务最差组”联合选型。
3. 选定后所有辅助头与 HARP/HCAE 都在同一 checkpoint 上训练，避免多个策略拼接。
4. control space 不预设：joint 与 EE 各做一个短周期消融；joint 更利于直接做关节限位/平滑，EE 更利于笛卡尔任务，最终由真机验证决定。

---

## 4. 数据方案

### 4.1 官方数据使用

- collection 下 32 个子集按 repo revision 与文件 SHA256 固定，不依赖会变化的 `main`。
- 训练 sampler 按任务均衡，而不是按 episode 数均衡；ColorArrangement 等较大任务防止主导梯度。
- 训练/验证按场景与物体实例分组切分；禁止同一物体实例、相邻 episode 或同一人类操作序列跨 split。
- 语言指令做 paraphrase，但保留原指令作 held-out language test。

### 4.2 新增四类数据

| 数据集 | 目标规模 | 内容 | 主要服务 |
|---|---:|---|---|
| HARP-Recovery | 900 episodes，约 8–12h | 左右/前后移动、路径阻挡、抓持中移动、已抓物移动；让行与恢复标签 | I41 |
| Harm-Negatives | 2,000–5,000 clips | 碰撞、掉落、滑移、危险速度、workspace 越界、错误释放 | I42/I43 |
| Generalization-5 | 每轴至少覆盖 12 个任务 | 位置、干扰物、背景、未见物品、人为干预；同一动作的受控变化 | I44 |
| Deadline-Action | N 端口并发样本 | 不同负载下动作统计、阶段耗时、fallback 触发 | I47 |

### 4.3 风险与恢复标签

- `harm`: 无碰撞/无掉落/无危险速度/无非预期释放/未把人卷入冲突。
- `progress`: 当前步骤点是否完成、是否比上一状态倒退。
- `intervention`: 人为事件起止与类型。
- `recovery`: 从事件后状态能否重获目标并续做。
- `reversibility`: 动作后是否仍能安全释放、回到目标邻域或保住部分分。

标签来源优先级：规则/几何自动标签 > 视频人工审阅 > 教师模型标签 > 原始示范标签。弱标签不直接用于严重危害上界。

---

## 5. 训练策略

### 5.1 四阶段

1. **Stage A：任务 BC**
   - 主模型在官方 32 任务上做 joint/EE action-chunk BC。
   - 先以 `{1,2,4,8}` sweep chunk size，报告成功率、步骤分、p99 和干预恢复；不预设最终 `T_a`。
   - 建立官方 `run_client` 端到端基线，确认 token/reset/多端口。

2. **Stage B：辅助多任务训练**
   - 主损失：flow/action chunk imitation。
   - 辅助损失：progress、harm、intervention、OOD、recoverability。
   - 辅助头共享 backbone embedding，但 gradient 通过小头反传；采样权重独立调节。

3. **Stage C：恢复与反事实增强**
   - HARP-Recovery 样本对 intervention head 和恢复动作加权。
   - Generalization-5 做受控增强；不把教师生成视频当真值。
   - 对官方成功轨迹注入“动作前段正确、后段错误”的反事实，训练 progress/recoverability。

4. **Stage D：校准与部署**
   - 按任务族/难度/泛化组做 Mondrian 保形；小样本层级 back-off。
   - 冻结 \(\epsilon_g\)、\(\rho_{min}\)、\(\tau_{on/off}\)。
   - N 端口 soak、tail latency、fallback、审计与隐私扫描。

### 5.2 损失草图

\[
\mathcal L =
\mathcal L_{action}
+w_p\mathcal L_{progress}
+w_h\mathcal L_{harm}
+w_i\mathcal L_{intervention}
+w_r\mathcal L_{recover}
+w_o\mathcal L_{ood}
+\lambda_{smooth}\mathcal L_{smooth}.
\]

\[
\mathcal L_{smooth}
=\sum_{k=1}^{H-1}\|\Delta^2 a_k\|_2^2.
\]

平滑只做物理合理性先验，不能代替碰撞/风险检查；权重由动作规律性门与任务成功率联合调。

---

## 6. 运行伪代码

```python
def get_action(self, obs):
    t_receive = monotonic_ns()
    session = self.sessions[self.port_id]
    evidence = session.update(obs)
    candidate = self.model.predict(
        evidence=evidence,
        task_language=obs["observation.language"],
        mode=self.budget_mode,
    )
    intervention = self.model.intervention_head(evidence)
    if session.harp.should_yield(intervention):
        chunk = self.recovery.hold_or_reacquire(evidence)
    else:
        chunk = self.risk.project(
            candidate,
            evidence=evidence,
            group=session.calibration_group,
        )
    chunk = self.kinematic.sanitize(chunk)
    chunk = self.session_continuity.smooth(chunk, session.last_chunk)
    self.validator.validate(chunk, self.metadata)
    self.audit.record(
        action_hash=hash_bytes(chunk),
        risk=session.last_risk,
        latency_ns=monotonic_ns() - t_receive,
        state=session.harp.state,
    )
    return {
        "meta.token": self.token,
        "action.left_gripper": chunk.left_gripper.astype(np.float32),
        "action.right_gripper": chunk.right_gripper.astype(np.float32),
        "action.pivot": chunk.pivot.astype(np.float32),
        "action.left_arm": chunk.left_arm.astype(np.float32),
        "action.right_arm": chunk.right_arm.astype(np.float32),
    }

def reset(self):
    self.sessions[self.port_id].clear()
    self.model.reset_session_cache(self.port_id)
    return {"ok": True}
```

**接口约束检查**

- `control_space="joint"` 时只返回官方 joint action spec；`ee` 时只返回 EE spec，不能同时返回。
- 所有动作数组第一维严格等于 `metadata.action_chunk_size`，dtype 严格 `np.float32`。
- token 在 metadata 与每次动作 `meta.token` 两处一致。
- 不用 NaN/Inf；越界先在本地修正，再发送。
- 每端口独立 session；共享模型只共享静态权重，不共享 episode 历史。

---

## 7. 正确性与退化论证

### 7.1 能保证什么

1. **单模型边界**：在线动作只来自一个 checkpoint 的动作头；HARP/HCAE 是辅助头与运行时约束。
2. **组内风险覆盖**：在对应组可交换且校准样本有效时，保形构造给出 \(P(y_{harm}\le U_{harm})\ge1-\alpha\)；不把它扩展为组外或分布漂移后的绝对保证。
3. **效用不退化定义**：HCAE 只在风险/恢复约束可行集内优化步骤分；真正没有安全候选时才放弃任务收益。
4. **接口合规**：本地 validator 在发送前复刻官方 action spec，错误 chunk 不出进程。
5. **可退化**：辅助头失效时退回普通 BC + 硬限位；HARP 失效时退回普通执行；整流器失效时使用最近验证安全 chunk。

### 7.2 不能保证什么

- 无块内观测回传，不能保证 chunk 执行中的碰撞/力安全。
- 无评测器时间戳，不能测传感器到请求的完整决策龄；只能测服务端处理龄。
- 人为干预检测是统计模型，不是对人的意图保证。
- 单目/多视角几何无官方真值，不能宣称度量级碰撞保证。
- 不宣称通用机器人平台上的所有 embodiment 均已验证；I24 只提供可插拔状态/动作适配，不等于即插即用。

---

## 8. 实验设计 E-U20（预注册；本轮尚无真机结果）

| 门 | 指标 | 预注册目标 |
|---|---|---|
| E54 | 数据泄漏审计：同场景/物体跨 split 比例；随机 split 与 group split 差 | group split 跨组泄漏 0；报告性能差 |
| E55 | HARP 干预检测：事件级 precision/recall/F1；假让步率；检测延迟 | F1≥0.85；假让步≤2%；≤1 chunk |
| E56 | 人为干扰恢复：恢复后步骤分、目标重获率、续做成功率、冲突次数 | 相对 BC 恢复成功率 +10pp；冲突 0 |
| E57 | 保形风险：每组经验覆盖、最差组覆盖、有效样本量 | 每组≥1−α（α=0.05）；报告最差组 |
| E58 | 效用—风险 Pareto：成功率/步骤分损失 vs 严重危害率 | 严重危害相对下降≥50%；平均步骤分损失≤1pp |
| E59 | 动作规律性：jerk、速度/加速度越界率、异常动作比例 | 越界率 0；异常动作 0；jerk 不劣于最佳 BC |
| E60 | N 端口：p50/p99、串扰、超时、worker 队列、端口状态污染 | 跨端口状态污染 0；p99 达内部预算；硬超时 0 |
| E61 | Chunk sweep：`T_a∈{1,2,4,8}` 的成功率、步骤分、p99、恢复 | 选 Pareto 最优；报告完整曲线，不只报最好组 |
| E62 | 治理：许可清单、secret/原始帧扫描、reset 后状态、日志字段 | token/secret 落盘 0；原始帧默认落盘 0；SBOM 完整 |
| E63 | 五类泛化：位置/干扰物/背景/未见物品/人为干扰 | 各轴与最差组均报告；未见物品不得低于 BC 最差组 |
| E64 | 端到端：32 任务平均成功率、步骤分、最差任务、严重违规 | 相对主 BC：平均步骤分 +3pp；最差任务不回退 |
| E65 | 架构消融：BC、BC+aux、HARP、HCAE、HARP+HCAE、teacher distill | 证明每个新增头的净贡献与延迟成本 |
| E66 | 许可/版本回归：模型、数据、normalizer、token、协议版本 | 提交 manifest 与实际哈希 100% 一致 |

**判读原则**

- E64 是主榜代理，E56/E57/E58 是本轮创新因果门；任一安全门失败，不允许仅靠平均分“洗白”。
- 所有阈值在测试前冻结；测试集只运行一次预注册版本，失败后另开迭代版本并标注。
- 官方真实榜单发布后，用真实头部运行视频/日志复核本轮假设；随机演示数据不进入比较。

---

## 9. U19 继承与修剪总表

| 条目 | U20 状态 | 备注 |
|---|---|---|
| I1 VLA 主干 | 保留 | 单 checkpoint 通才核心；主模型 A/B 二选一 |
| I2 跟踪器 | 降级 | 只保留状态历史、预测—观测残差；无块内跟踪宣称 |
| I3 动作沙盒 | 保留升级 | 发送前 schema/限位/年龄/fallback 校验 |
| I4 V-Reflex | 保留离线 | 用于价值/风险排序；在线进入 HCAE |
| I5 感知 | 保留升级 | 视觉时序 + 人/运动证据；不做身份识别 |
| I6 数据配方 | 保留升级 | group split + 恢复/风险/泛化/部署四类新数据 |
| I7 步骤分导向 | 保留并核心化 | HCAE 优化预期步骤分 |
| I8 置信执行 | 合并 | 合入 harm/OOD/recover 多头与风险预算 |
| I9 软避让 | 降级离线 | 用于候选/回退库，不宣称在线闭环 |
| I10 自蒸馏 | 升级 I46 | 跨架构教师、仍只部署一个 student |
| I11 语言画像 | 保留 | 任务/风险条件，不做身份画像 |
| I12 JSG | 降级离线预检 | 官方 API 无法接管执行环 |
| I13 残差模态 | 保留 | 可加风险/进展/恢复 token |
| I14/I17 触觉 | 归档在线 | 官方观测无触觉；仅作自采扩展 |
| I15 期限推理 | 保留升级 | 服务端实测龄、p99、anytime；不称完整传感器龄 |
| I16 A-BUS | 简化 | N endpoint + worker + session 隔离 |
| I18 规格契约 | 保留升级 | 增加风险、干预、审计、许可、组覆盖契约 |
| I19 V-Reflex | 合入 HCAE | 任务收益与风险联合 |
| I20/I21 动力学 | 离线 | 生成风险标签、sim-to-real |
| I22 地形 | 降级 | 桌面任务非主线，保留接口 |
| I23 ε_safe | 重写 | 任务风险/年龄/几何/恢复统一上界 |
| I24 本体适配 | 保留 | 支撑“通用机器人平台”，不等于全本体验证 |
| I25 GapNet | 离线 | 产生模型误差与风险标签 |
| I26 孪生 | 离线 | 轨迹评估、动作筛选 |
| I27 Place-FSM | 保留 | 保留步骤分、延迟放行；并入 HCAE |
| I28 域对齐 | 离线 | teacher/student 与仿真域校准 |
| I29 ST-World | 降为教师/辅助目标 | 不在线生成视频 |
| I30 ST-Tube | 降为 chunk 预检 | 无块内状态，改为签发前可达/风险检查 |
| I31 RH-STP | 降为候选生成/离线 | 重规划会挤占 deadline，主线改 HARP 恢复 |
| I32 前瞻规约 | 保留 | 用 progress/risk 预测触发 HARP |
| I33 Gen-Cert | 合入 I42/I44 | 分组 OOD + 保形风险 |
| I34 AIC 力控 | 归档在线 | 无力观测且无机器人侧控制权 |
| I35 接触管 | 离线标签 | 从动作—观测残差与真机记录估计 |
| I36 Meta-Cal | 合入 I42/I44 | 在线漂移监控与分组校准 |
| I37 Geo-Anchor | 可选离线 | 仅作风险特征；不再押为主创新 |
| I38 LA-Tube | chunk 级保留 | 签发龄、H_eff、过期/可行性证书 |
| I39 LG-Budget | 简化保留 | 深度/推理/规划档位与服务端 deadline |
| I40 Map-Drift | 归档主线 | 无稳定离线地图真值，避免伪精确 |
| I41–I47 | **新增** | HARP/HCAE/RAR/GC-Fair/P3-Gov/UniDistill/UniDeploy |

---

## 10. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R107 伦理外壳过度保守 | 平均成功率/步骤分下降 | 中高 | 效用约束、风险严重度分层、分级降级；不笼统弃权 |
| R108 HARP 假阳性 | 频繁让步、抖动 | 中 | 迟滞、相关性过滤、最短保持、动作平滑 |
| R109 人体隐私 | 合规与声誉风险 | 低中 | 不识别身份、不存原始帧、事件级审计 |
| R110 HARP 漏检 | 与人争用、丢物 | 中 | 多证据融合、保守冲突规则、真机压力集 |
| R111 风险标签混淆 | 过度安全或漏报 | 中高 | 严重度本体、规则优先、标签一致性审计 |
| R112 校准漂移 | 覆盖失效 | 中 | 组条件、ACI/漂移告警、父组保守回退 |
| R113 多候选开销 | p99 恶化 | 中 | 第一版单候选；搜索必须过 E59/E60 |
| R114 恢复 proxy 偏差 | 不必要拒绝或漏判 | 中 | 只作 tie-break/条件，关键动作单列校准 |
| R115 任务语义误判 | 恢复后仍做错 | 中 | 视觉+状态+任务联合；续做前置信门 |
| R116/R117 分组不稳定/样本少 | 公平结论不可靠 | 中高 | 人工复核、层级校准、报告有效样本量 |
| R118 审计与调试冲突 | 难复盘 | 中 | 加密短时环形缓存、最小日志、明确保留期 |
| R119 许可/衍生权问题 | 无法合规提交 | 中 | P3-Gov 前置阻断、教师许可逐项确认 |
| R120 教师错误蒸馏 | 恢复能力虚假 | 中高 | 教师软目标需筛选与抽检 |
| R121 算力投入过大 | 90 天无参赛模型 | 中高 | 先小 BC/MolmoAct2/WALL-OSS A/B，World Model 后置 |
| R122 用蒸馏规避许可 | 法律风险 | 低中 | 法务审查，不以技术手段绕开许可 |
| R123 N/显存未知 | 部署失败 | 中 | 配置化副本/共享模式、启动 dry-run |
| R124 尾延迟/动作异常 | 成绩可信度受损 | 中高 | 预热、预算分桶、迟滞降档、完整 soak |
| R125 fallback 过度保守 | 掉分 | 中 | 硬异常才触发；与主策略分开校准 |
| R126 官方规则存在未读条款 | 方案被判不合规 | 中 | 登录复核飞书手册；提交前保留版本与确认记录 |

---

## 11. 90 天路线

- **W1–2**：规则登录复核；锁定 32 数据 revision/hash；完成 group split；复现官方 client 与最小 joint/EE BC；测 `{1,2,4,8}` chunk。
- **W3–4**：MolmoAct2-5B / WALL-OSS-4B A/B 基线；统一 normalizer 与 action schema；HARP 原型与人工干预数据采集。
- **W5–6**：progress/harm/intervention/recover 辅助头；risk/progress 标签体系；分组保形校准；完成 E54/E55/E57 离线版。
- **W7–8**：HARP 状态机接入；HCAE 效用—风险 Pareto；恢复动作生成；E56/E58/E65 消融。
- **W9–10**：N endpoint/worker、session 隔离、fallback、尾延迟注入；P3-Gov manifest、隐私扫描；E59–E62。
- **W11–12**：真机 32 任务端到端；五类泛化压力；按 E64 预注册门决定是否提交。
- **W13+**：若成功率收益成立，再加入 UniDistill 多教师和可选 world auxiliary；若 HARP 假阳性高，先缩窄触发而非堆大模型。

---

## 12. 来源（检索日期：2026-12-13）

- [S1] UniBot 首页：https://unibot.unitree.com/
- [S2] 任务/参赛方式：https://unibot.unitree.com/challenges.html
- [S3] 榜单页：https://unibot.unitree.com/leaderboard.html
- [S4] 随机演示数据：https://unibot.unitree.com/leaderboard_data.json
- [S5] 官方任务 JSON 示例：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json
- [S6] 官方 HF collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S7] 官方提交仓库：https://github.com/unitreerobotics/unibot_submission
- [S8] MolmoAct2 模型卡：https://huggingface.co/allenai/MolmoAct2
- [S9] WALL-OSS 模型卡：https://huggingface.co/x-square-robot/wall-oss-flow
- [S10] MolmoAct2 官方文章：https://allenai.org/blog/molmoact2
- [S11] GR00T N1.5 模型卡：https://huggingface.co/nvidia/GR00T-N1.5-3B
- [S12] 官方中文规则手册：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- [S13] 官方英文规则手册：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- [S14] DreamZero 论文：https://arxiv.org/abs/2602.15922
- [S15] GR00T 隐私与安全模型卡：https://huggingface.co/nvidia/GR00T-N1.5-3B/blob/main/PRIVACY.md 、https://huggingface.co/nvidia/GR00T-N1.5-3B/blob/main/SAFETY_and_SECURITY.md
- [S16] DreamZero-DROID 模型卡：https://huggingface.co/GEAR-Dreams/DreamZero-DROID
- [S17] MolmoAct2 代码：https://github.com/allenai/molmoact2
- [S18] WALL-OSS 代码：https://github.com/X-Square-Robot/wall-x
- [S19] DreamZero 代码：https://github.com/dreamzero0/dreamzero
- [S20] 官方参考 websocket/policy 实现：https://github.com/unitreerobotics/unibot_submission/blob/main/policy/web_policy.py

---

## 13. 本轮结论

**最值得押注 I41 HARP + I42 HCAE：让同一个通用 VLA 在人为干预时先让行再恢复，在动作有风险时于步骤分收益约束下选择仍可恢复的安全动作；二者把“伦理审查”从不可计分的声明变成可消融的恢复率、风险覆盖率和效用 Pareto，而 I47 负责让这套能力在官方 N 端口 API 上稳定、可信地跑起来。**
<!-- ARTIFACT:END -->
<!-- IDEA:START -->
# 想法区 · U20（灵感词：伦理审查 / 通用机器人平台 / UniBot）

> 本轮血脉接续 U19，但不是把 U19 的所有模块继续堆高。U19 已经把「几何要度量、证书要按龄」讲透；U20 在联网复核后先做一次**参赛可行性反证**：官方提交边界只有 observation→action chunk，没有力/触觉/深度输入，没有块内反馈，也没有机器人侧执行控制权。因此，U19 中依赖 30Hz 真机力环、块内硬安全或独立世界模型的若干层不能原样参赛。本轮保留其证书、预算、泛化思想，但把它们收缩到官方 API 真正允许的范围内。

## 0. 先纠正两个容易被误读的事实

### 0.1 “当前榜首成功率不到 30%”目前不能作为已核实事实

- 官网 Leaderboard 仍显示 **Coming Soon**，并在页面脚本中说明真实榜单区域只是被模糊遮罩的演示板 [S3]。
- 它加载的 `leaderboard_data.json` 首字段是 `generated_from: "gen_leaderboard.py"`；其中 MolmoAct2 29.7%、WALL-OSS 28.5%、DreamZero 27.9% 等数字来自随机生成器 [S4]。
- 因此，这些名字和分数**不能**被当作真实参赛队、真实排名或真实技术路线。用户给出的“榜首不到 30%”可以作为待复核线索，但在公开真实榜出现前，不能据此声称“头部方案已经做了什么”。
- 本轮改为分析两类有独立公开证据的候选路线：与官网演示名重合但有公开论文/权重的 MolmoAct2、WALL-OSS、DreamZero，以及公开的 GR00T N1.5；明确标为“公开前沿候选”，不冒充真实榜单头部 [S8][S9][S10][S11]。

### 0.2 官方任务比“32 个二元成功任务”更像一套**带部分分、可中断恢复的控制基准**

- 官网任务页确认 32 个真实桌面任务、32000 episodes、169 小时；逐个读取 `tasks_v2/*/info.json` 后，难度为容易 12、中等 12、困难 8 [S2][S5]。
- 每个任务有 2–5 个得分点，满分 100；例如挂杯子是“抓杯把 50 + 挂到标记 50”，整理工具是四个 25 分点 [S5]。这意味着**保留已获得的步骤分**，有时比坚持一个错误子目标更重要。
- 当前任务 JSON 明确给出的泛化字段中，23 个任务含 `unseen_object_3`，30 个任务各含 `human_1_note` 与 `human_4_note`；这些人为说明不是重复文本，而是逐任务不同的移动/阻挡描述。官网前端还明确把 unseen object、human notes 作为泛化字段 [S5]。这使“人为干扰后的恢复”成为比泛化的抽象口号更具体的得分杠杆。
- 官方 Hugging Face 入口不是单一路径 `unitreerobotics/unibot-v1-challenge`（该路径本轮返回 401），而是 **UniBot-V1 Challenge Dataset collection** 下的 32 个子数据集 [S6][S7]。collection API 在 2026-12-13 显示 33,276 episodes、18,282,246 rows，全部 30fps、4 相机；32 个子集 README 的 license 均为 Apache-2.0。官网静态统计 32,000/169h 已略滞后于 collection。

## 1. 三个灵感词的真正耦合

### 1.1 「伦理审查」：不是多写一页声明，而是改变系统在不确定时做什么

桌面任务本身不是高危医疗场景，但三种伦理问题会真实进入得分：

1. **人的优先级**：当人正在移动物体、阻挡机械臂或改变目标时，机器人继续“抢控制权”既是交互伦理失败，也会破坏步骤分。
2. **可逆性与最小伤害**：开放式网格任务一旦把物体推倒、夹断或撞落，后续得分通常不可恢复；“少做一步”常优于“做错一大段”。
3. **最小权限与可问责**：只请求必要观测、不保留原始人脸/家庭图像、记录动作摘要而非原始数据、保留数据/模型许可链，是真实部署要求；官方又明确记录延迟、动作内容与统计规律性，异常行为可能影响结果可信度 [S7]。

所以本轮把伦理审查定义为一个**可测的在线动作选择原则**：

> 在不破坏任务收益的前提下，选择同时满足风险上界、人类优先和可恢复性的动作；证据不足时不是笼统“弃权”，而是退到一个仍可拿部分分、可重新观察的安全子目标。

### 1.2 「通用机器人平台」：一个 checkpoint 必须是能力核心，治理层只能是可验证外壳

“通才模型赛道”的关键不是把 32 个任务模型包起来，而是同一权重覆盖全部任务。公开候选也显示纯规模路线各有代价：

- **MolmoAct2**：5B，Molmo2-ER + per-layer KV cache 条件化的 flow-matching 连续动作专家；官方报告 base 单次动作约 180ms、自适应深度约 790ms（H100），并主动承认其 10–30 步动作块整块开环、块间可能抖动、换到 G1 仍需本机数据 [S8][S12]。
- **WALL-OSS**：4B，Qwen2.5-VL MoE 路线，把指令推理、子目标分解、细粒度动作合成放进统一模型；GitHub 与训练/部署工具公开活跃 [S9][S13]。
- **DreamZero**：14B World Action Model，联合预测未来视频和动作，物理泛化强，但官方闭环速度约 7Hz，模型卡许可为 CC-BY-NC-4.0，更适合作为离线教师/研究上界而非在线主模型 [S10][S14]。
- **GR00T N1.5**：3B，SigLIP2 + T5 + flow-matching action transformer，并联合 world-modeling 目标；支持变视角和 embodiment ID，但模型卡要求非商业许可 [S11][S15]。

由此得到本轮架构判断：**单一大 VLA + 小型辅助头 + 确定性安全约束 + 健壮接口**，比在线 14B 视频世界模型更符合 UniBot 的延迟、内存、N 端口和结果可信度约束；World Model 的价值转成离线教师与辅助物理损失，而不是每步生成视频。

### 1.3 「UniBot」：标准化 API 本身就是创新面

官方仓库规定：policy 暴露 `metadata/get_action/reset`，`joint` 与 `ee` 二选一，动作是固定长度 chunk；评测连接 N 个连续端口，每个端口必须独立完成 episode；每步延迟与动作统计规律性会被记录 [S7]。

进一步审阅参考实现发现三个工程事实：

- `PolicyService` 的 async 循环直接同步调用 `policy.get_action()`；若把多个端口接到同一个 service，模型推理会阻塞该 event loop。重模型不应直接共用一个服务进程。
- JPEG 只对 `uint8` 且通道在末尾的图像数组生效，状态与动作按原始 buffer 无损传输；动作还必须是严格的 `(T_a, dim)`、`float32` [S7]。
- evaluator 会在 chunk 全部执行后才再次调用 `get_action`；官方观测没有时间戳、力、触觉、深度。因而真正的“决策龄”只能测到**服务端收到请求到发出响应**，看不到传感器到请求之间的未知龄；任何块内闭环安全宣称都必须撤回。

因此接口创新不是“多写一个 server”，而是：**每端口状态隔离、单 checkpoint 共享推理的并发调度、anytime fallback、chunk 级证书、平滑延迟和动作规律性监控**。

## 2. 本轮主假设：人优先的恢复协议 + 风险受限动作专家

### 2.1 HARP：Human-Aware Reacquire-and-Resume Protocol

**动机**：30 个任务明确给出两类人为扰动说明。与其把人的动作当随机噪声，机器人应把它视为一个带意图的状态转移：人移动了目标物、阻挡了路径、暂时占用了工作区。正确反应不是“更用力追旧目标”，而是**让行 → 重识别 → 续做**。

**机制**：用同一个小模型的状态历史与视觉变化预测人为干预概率 \(p_{int}\)，再由迟滞状态机执行：

\[
S_0=\text{执行}\rightarrow S_1=\text{疑似}\rightarrow S_2=\text{让行}\rightarrow
S_3=\text{重获目标}\rightarrow S_4=\text{续做}.
\]

进入 \(S_2\) 不等于停止：优先保持/小幅回退当前安全姿态、保留已抓物体、避免与人的运动方向争用；在下一观测到来后重识别目标。迟滞阈值防止每帧来回切换。

**与现有方案差异**：普通 VLA 将 human interference 当 OOD 后重采样动作或整条重规划；HARP 把它显式建模为“人优先的交互协议”，有独立的让行与恢复子目标，并把人为扰动后的步骤分恢复作为训练目标。

**为什么值得押注**：它同时改善伦理行为和榜单结果；相比训练 14B 世界模型，它所需数据与算力更可控，也更容易做严格消融。

### 2.2 HCAE：Harm-Constrained Action Expert

**动机**：普通 VLA 的动作头只被训练去“像示范”，不会显式回答“这个 chunk 可能撞、掉、把人卷入多大概率”。U19 的证书思想可保留，但必须变成 chunk 级、可校准、能优化步骤分的约束，而不是另起一个不可解释的“安全模型”。

**机制**：在同一个通用 checkpoint 中增加轻量辅助头：任务进展/预期步骤分 \(Q_{step}\)、危害概率 \(\hat r_{harm}\)、干预概率 \(p_{int}\)、OOD/能力置信度 \(p_{ood}\)。在候选动作集合 \(A\) 上选择：

\[
a^\star=\arg\max_{a\in A}
\left[\widehat Q_{step}(a)-\lambda U_{harm}(a)+\beta \widehat Q_{recover}(a)\right],
\]

满足

\[
U_{harm}(a)\le \epsilon_g,\quad
\widehat Q_{recover}(a)\ge \rho_{min},\quad
a\in A_{kinematic}.
\]

其中 \(U_{hard}\) 由按任务族/难度/泛化组校准的保形分位构造；风险不合格时不是返回全零，而是在保持、重获目标、释放/回退等安全候选中选仍可能拿部分分的动作。

**与现有方案差异**：从“检测到风险就停”升级为**效用约束下的风险最优化**；从外挂黑箱过滤器升级为同一 checkpoint 的可解释辅助头；风险保证是组条件、有限样本可审计的，而非宣称绝对安全。

### 2.3 “不盲目弃权”是底线原则

在成功率/步骤分榜单中，无差别弃权必然损失成绩。因此：

- 高置信且低风险：正常执行；
- 中置信：缩步、减速度、选更可恢复动作；
- 高风险或检测到人正在干预：让行/保持并重获；
- 只有所有安全候选都不可行时才真正停止。

这使伦理约束成为**效用前沿上的支配策略**，而不是额外惩罚项。

## 3. 从 U19 继承与修剪：避免把不可参赛的复杂度带进真机

| U19 模块 | U20 处置 | 理由 |
|---|---|---|
| I1 VLA 主干、I10 自蒸馏、I24 本体适配 | 保留 | 仍是单 checkpoint 通才核心；I10 升级为跨模型离线蒸馏 |
| I5 感知、I7 步骤分、I8 置信执行 | 保留升级 | 视觉时序用于干预检测；步骤分进入 HCAE 目标 |
| I6 数据配方 | 保留升级 | 加入场景/物体分组切分、人为恢复集、风险标签 |
| I15 期限感知、I16 接口、I39 预算 | 保留升级 | 改为服务端真实可测龄、anytime、N 端口隔离 |
| I23 安全上界、I33 泛化证书、I36 元校准 | 合并升级 | 统一进 HCAE 的保形风险上界与分组账本 |
| I38 LA-Tube | 降级为 chunk 级 | API 无块内状态，改为签发前年龄/动作可行性证书 |
| I37 Geo-Anchor、I40 Map-Drift | 降为可选 | RGB 推度量深度有系统偏差；无可靠评测真值时不应再当主押注 |
| I29–I32 世界模型、管、复杂规划 | 主要转离线 | 14B 在线预算过高；保留为教师、辅助损失和离线审计 |
| I12 JSG、I30 ST-Tube、I31 RH-STP | 降为离线预检/回退库 | 官方 API 只允许返回动作，不能接管机器人 30Hz 控制环 |
| I14/I17 触觉、I34 AIC 在线力控、I35 接触管 | 归档在线版 | 官方观测无触觉/力传感；可保留为自采数据与离线评估 |
| I20/I21/I25/I26 动力学、孪生 | 保留离线 | 用于动作平滑、sim-to-real 与风险标签，不冒充在线力安全 |

这次修剪不是推翻 U19，而是把“研究级完整栈”压成“赛事接口可执行栈”；U19 最有价值的**证书必须有年龄、几何不能靠猜、精度与新鲜度要联合预算**三条原则继续存在。

## 4. 本轮创新点优先级（只列最有希望的）

| 优先级 | 创新 | 预期榜单作用 | 伦理作用 | 主要不确定性 |
|---|---|---|---|---|
| 1 | I41 HARP 人优先恢复协议 | 高：直接覆盖人为扰动后的恢复 | 高：明确人的优先级 | 检测假阳性与误触发 |
| 2 | I42 HCAE 风险受限动作专家 | 中高：减少灾难性动作并保留步骤分 | 高：风险上界可审计 | 风险标签与校准漂移 |
| 3 | I47 UniDeploy 通用单模型部署面 | 中：降低尾延迟、端口串扰、格式异常 | 中：最小权限与隔离 | N、GPU 与并发未知 |
| 4 | I43 可恢复动作设计 | 中：把“少犯错”变成可优化目标 | 高：避免不可逆损害 | 候选采样开销 |
| 5 | I44 分组公平/泛化审计 | 中：防未见物品组的风险被平均掩盖 | 高 | 稀有组样本不足 |
| 6 | I45 来源/许可/隐私最小化 | 低（榜单）/高（可信部署） | 高 | 工程量而非算法量 |
| 7 | I46 跨架构离线蒸馏 | 中高但资源重 | 中：教师许可需核验 | 14B 教师算力与许可链 |

## 5. 本轮最大风险

**R107（关键）——“伦理外壳”看起来严谨，实际在榜单上过度保守；更隐蔽的是把 API 无法提供的块内安全当成在线能力。**官方服务在 action chunk 执行期间没有状态回传，也没有力/深度/触觉输入。若继续宣称“30Hz 伦理安全审查”，系统既无法实现，也可能在一次错误输出后整段开环执行。HARP/HCAE 必须明确只在 chunk 签发前审查，靠短 chunk、保守速度裕度和动作可恢复性降低暴露；任何强制安全仍须评测端/机器人端真正提供，参赛侧不能越权承诺。

## 6. 本轮来源（均检索于 2026-12-13）

- [S1] UniBot 官网首页：https://unibot.unitree.com/
- [S2] 任务与参赛方式：https://unibot.unitree.com/challenges.html
- [S3] 榜单页及随机演示板说明：https://unibot.unitree.com/leaderboard.html
- [S4] 随机榜单数据：https://unibot.unitree.com/leaderboard_data.json
- [S5] 官方任务 JSON 根目录示例：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json
- [S6] 官方 HF collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S7] 官方提交仓库及接口：https://github.com/unitreerobotics/unibot_submission
- [S8] MolmoAct2 模型卡：https://huggingface.co/allenai/MolmoAct2
- [S9] WALL-OSS 模型卡：https://huggingface.co/x-square-robot/wall-oss-flow
- [S10] DreamZero-DROID 模型卡：https://huggingface.co/GEAR-Dreams/DreamZero-DROID
- [S11] GR00T N1.5 模型卡：https://huggingface.co/nvidia/GR00T-N1.5-3B
- [S12] MolmoAct2 官方文章：https://allenai.org/blog/molmoact2
- [S13] WALL-OSS 代码：https://github.com/X-Square-Robot/wall-x
- [S14] DreamZero 论文：https://arxiv.org/abs/2602.15922
- [S15] GR00T 隐私/安全模型卡：https://huggingface.co/nvidia/GR00T-N1.5-3B/blob/main/PRIVACY.md 、https://huggingface.co/nvidia/GR00T-N1.5-3B/blob/main/SAFETY_and_SECURITY.md
- 官方中文规则手册（游客访问会跳转登录，本轮无法独立读取全文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- 官方英文规则手册（同样登录可见）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh

**本轮最值得押注的一句话：I41 HARP + I42 HCAE——让同一个通用 VLA 在人为干预时“先让行再恢复”，在动作有风险时“在步骤分收益约束下选择可恢复的安全动作”，把伦理审查从声明变成可校准、可消融、能直接换算成成功率的决策机制。**
<!-- IDEA:END -->
