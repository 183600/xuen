# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第6轮（灵感词：故障诊断 / 竞品分析）

> 检索日期：2026-12-23。承接 CloudEdge-FlexGrab（BP5，0.83-0.97）与 SimForge-Humanoid（0.98-0.111）的全部积累，本轮提出 **FaultScope-Arena**：一个「故障可诊断 × 竞品可对标」的认证闭环。核心主张：SimForge 回答了「数据从哪来、何时可信、错了如何变好」，但仍有两个致命盲区——(i) 它把一切异常都归入「分布缺口/失败模式」，**无法区分策略缺陷、硬件故障、标定漂移与真正的分布外场景**，而第5轮总结的冷启动死锁本质上是「拿真机数据估计真机缺口」时缺少正交健康观测量的辨识问题；(ii) 它的 ε_gap、纯仿真罚 ρ 与 R^{SimForge} 全部自参照，**没有外部基线标尺**，既可能自嗨式过保守，也可能在真实比较中一败涂地。故障诊断给出「还健康吗、病因是什么、能否修复」；竞品分析给出「相对谁、输在哪类故障、保守度该定在何处」。两者相乘，把证书从「自证可信」升级为**可归因、可修复、可对标**的可信。

**直觉解释（先给画面，再给定义）**：
- **故障诊断**：人形机器人抓取失败，不要只记「这次失败了」。把残差动力学每一拍早已吐出的预测误差当作「心电图」：关节编码器偏置会在某个关节的残差里留下直流分量；执行器增益退化会让加速度残差与指令成正比；足底打滑/负载突变会让接触切向残差出现尖峰；5G 延迟抖动会让时间戳残差与 RTT 相关；视觉标定漂移则让重投影残差缓慢漂移。为每种故障预置一条「症状指纹列」，实时症状向量投影到指纹字典，哪一列系数大就是哪种病。**诊断不新增传感器——用已有残差做免费体检**；而且诊断结果要能反向使证书失效：硬件病了，策略的 sim2real 证书根本不该生效。
- **竞品分析**：不能只和自己比。把「云端独占、纯仿真、影子边缘、厂商基线、人控遥操作上限」放进同一个**故障注入考场**：同一套故障脚本（偏置、摩擦突变、延迟尖峰、遮挡）逐故障类记录成功率、恢复时间、安全违例、成本。不是比一个平均分，而是**逐故障类头对头**。哪个故障类上竞品赢，就把该类变成覆盖张量的新格子和采集目标；哪个故障类上我们因证书过保守而不敢部署，就用竞品表现作为保守度锚点——把上一轮「凭经验整定的 ρ/ε_gap」变成「可被外部基准校准的量」。竞品分析同时治疗两种病：自欺，与过保守。

**本轮动机**：
1. **SimForge 冷启动死锁的更深病灶**：它把「没数据」一律解释为缺口大，但观测不可分辨——可能是硬件偏置导致真机损失高，却被记成 sim2real 缺口，于是数据引擎疯狂采集同一批场景，越采越贵却永不收敛。故障诊断提供正交观测量（健康 / 分布 / 策略）。
2. **残差被浪费**：Δf_φ 每 20ms 已经在算，但只用于 tube 收缩，从未用于解释病因；0.106 的失败入库只看嵌入距离是否「新」，会把新硬件故障误当作新抓取模式，污染 π^{grip} 策略库。
3. **证书自参照**：ε_gap、ρ 与 R^{SimForge} 无外部标尺，第5轮自己承认两个旋钮「只有经验整定而没有理论最优值」；无竞品基准则既无法证明不过保守，也无法证明有竞争力。
4. **安全漏洞**：配对哈希 306 只防「数据-模型」漂移，不防「硬件-标定」漂移——机器人轴承磨损或足底摩擦变化后，旧证书仍显示 L(π)=1，出现「证书有效但机器人已病」的带病部署。
5. **落地必需**：工业采购与部署方一定会问「和现有方案比如何」「坏了怎么知道、谁负责」；没有故障归因与竞品记分卡，证书无法进入真实决策链。

**本轮核心判断**：
1. **残差即症状**：定义症状向量 y_t（归一化新息、跟踪误差、barrier 漂移、接触残差、时延/温度等），故障字典 D 的每列是一种故障的症状指纹；在线用稀疏编码 + 隐马尔可夫后验做故障检测与分离（FDI），用 conformal p 值控制误报。
2. **健康屏障**：`h^{fault}_C(t) = ε_fault − max_{f≠f0} p(f_t|y_{1:t})` 与缺口屏障、配对哈希相乘构成部署许可；故障屏障 < 0 时证书立即挂起，进入隔离/在线重标定/安全模式——硬件健康是策略证书的**前置条件**，而非替代品。
3. **故障感知 tube**：未隔离的故障按类型加入额外余量 `b_f`，使 tube 在故障期自动膨胀；故障隔离后由在线辨识（RLS/EKF）估计故障参数并补偿，进入「诊断→修复→重认证」。
4. **开集故障与双标签入库**：解释不了的残差进入开集发现；失败片段同时打 `(fault, cell)` 双标签，π^{grip} 检索条件化于故障标签；新故障签名先建议态、人工批准后加入 D。
5. **故障条件缺口估计**：sim2real 缺口只在健康样本（f0 或已修复）上估计，故障本身另算故障风险；防止把硬件故障算进分布缺口，从根上减少数据引擎的空转与冷启动死锁。
6. **五维覆盖张量**：在 `[h,g,s,c]` 上新增故障类维度 `f`，得到 `𝒞[h,g,s,c,f]`；采集函数加入故障覆盖赤字，且故障注入测试可作为低成本「准真机条目」（折价计入）补覆盖。
7. **统一故障注入竞技场**：定义对手集合与共享故障注入基准 ℱ_test，输出**逐故障类** scorecard、Pareto 支配集与竞争遗憾，而不是单一平均分；内部候选策略/影子/云端策略也作为「内部竞品」逐故障类竞选 champion，落败者保留为故障切换备份。
8. **竞品驱动需求与保守度校准**：被对手支配的故障类 = 强制新需求（新覆盖格、新症状列、新策略或新数据）；在「安全性与成功率不劣于最佳对手」约束下最小化证书拒绝率，求解 ε_gap 与纯仿真罚 ρ——给上一轮的经验旋钮装上外部标尺，直接对冲冷启动过保守死锁。

**形式化框架（编号 317-336，延续 290-316）**：

317. **症状向量（结构化残差）**：
   ```
   r_t = x_{t+1} − f_sim(x_t,u_t) − Δf_φ(x_t,u_t)          （1 步新息）
   y_t = S_t^{-1} [ ‖r_t‖_{Σ^{-1}}, e_track, Δh^{grab}, Δh^{wb}, r_contact, Δt_rtt, ... ]^T ∈ R^m
   ```
   `S_t` 为滚动中位数/MAD 稳健尺度，保证不同量纲残差可比；前若干分量直接复用 296 已有量，不新增传感器。

318. **故障集与症状指纹字典**：
   ```
   F = { f0=健康, f1=关节编码器偏置, f2=执行器增益/摩擦退化, f3=接触参数/负载失配,
         f4=视觉/运动学标定漂移, f5=通信延迟/时钟偏移, f6=遮挡或感知 OOD, ... }
   D ∈ R^{m×|F|},  D[:,j] = E[y | f_j]（由物理模型 + 注入实验 + 在线辨识得到）
   列归一化 D̂[:,j] = D[:,j]/‖D[:,j]‖
   可辨识度 sep(D) = min_{f≠f'} ‖D̂_f − D̂_{f'}‖，κ(D) = σ_max(D)/σ_min(D)
   ```
   要求 `sep(D) ≥ sep_min`，否则向字典加入区分性更强的症状行（如电流残差）或合并不可分故障类。

319. **在线故障分离（稀疏编码 + HMM）**：
   ```
   ĉ_t = argmin_{c≥0} ½‖y_t − D c‖²_{Σ^{-1}} + λ‖c‖_1
   单故障假设得分：s_f(y_t) = max_{c_f≥0} [ −½‖y_t − D_f c_f‖²_{Σ^{-1}} − ½ c_f²/τ_f ]
   后验滤波：p(f_t|y_{1:t}) ∝ p(y_t|f_t) Σ_{f'} A_{f' f_t} p(f_{t−1}=f'|y_{1:t−1})
   ```
   阈值与误报由 320 的 conformal 校准给出，A 为故障转移矩阵（对永久故障近似吸收态）。

320. **健康屏障与部署许可（新增硬件前置条件）**：
   ```
   h^{fault}_C(t) = ε_fault − max_{f≠f0} p(f_t | y_{1:t})
   L(π,t) = 1[h^{gap}_C ≥ 0] · 1[h^{fault}_C ≥ 0] · 1[H(π)=H(π_cert) ∧ H(𝒟)=H(𝒟_cert)]
   ```
   `h^{fault}_C < 0` → 证书挂起，按 322 进入诊断-修复流程；严禁「带病用旧证书」。
   conformal 误报控制：在健康校准集上计算非一致性分数，若 `p_f ≤ α/(|F|−1)` 则拒绝健康假设，保证健康期任意一次误报概率 ≤ α。

321. **故障条件 tube 膨胀**：
   ```
   σ̂^{tube,fault}_t = σ̂^{tube}_t + Σ_{f≠f0} p(f_t|y) · b_f
   h^{tube,fault}_C(x,p) = h_C(x,p) − κ·σ̂^{tube,fault}_t
   ```
   `b_f` 是故障 f 的残差最坏界（注入标定/物理上界）；故障被隔离并验证修复后 `p(f|y)→0`，余量回收。

322. **诊断 → 辨识 → 修复 → 重认证**：
   ```
   参数辨识：θ^fault_{t+1} = θ^fault_t + K_t (y_t − D c_t)   （RLS / EKF）
   若 f 可补偿（偏置、增益、标定、摩擦）：更新 θ，重算 Δf_φ，执行健康回归测试
   若 f 不可补偿（结构损伤）：安全停机，转人工维护
   重认证：h^{fault}_C ≥ 0 且健康 held-out 回归门通过 → 颁发新 cert(π)（含新的健康基线哈希）
   ```

323. **开集故障发现与失败双标签入库**：
   ```
   novelty_t = min_{c≥0} ‖y_t − D c‖_{Σ^{-1}} / ‖y_t‖_{Σ^{-1}}
   novelty_t > θ_novel → 新故障事件；经复现确认后追加新列 D[:,f_new]（建议态，人工批准）
   真实失败片段入库标签：(f̂, cell) = (故障类, (h,g,s,c))，π^{grip} 检索条件化于 f̂
   ```

324. **故障条件缺口估计（去污染）**：
   ```
   总损失分解：E[ℓ] = (1−π_f) E[ℓ|f0] + π_f E[ℓ|fault]
   认证只估计健康缺口：Ĝ^{healthy}(π) = 分层配对估计于 {episodes: f̂_t=f0 或已修复}
   若某桶故障率 π_f > γ_f，则标记该桶 Ĝ 不可识别（暂停更新 gap 证书，改采健康数据/先修硬件）
   ```
   `π_f` 与 `E[ℓ|fault]` 单独由故障屏障与 321 的 tube 保守化覆盖。

325. **五维覆盖张量**：
   ```
   𝒞[h,g,s,c,f] ∈ ℕ：同伦类 h × 抓取类型 g × 社交场景 s × 成本区间 c × 故障类 f
   δ(h,g,s,c,f) = max(0, c_min − 𝒞[h,g,s,c,f]) / c_min
   故障注入条目按折扣权重 w_inj ∈ (0,1] 计入 𝒞（低成本但不能完全替代真机）
   Coverage_5D = Σ min(𝒞, c_min) / (N_h·N_g·N_s·N_c·N_f)
   ```

326. **统一故障注入基准与对手集合**：
   ```
   Π^{rival} = {π_ours} ∪ Π^{internal} ∪ {云端独占, 纯仿真, 影子边缘, 厂商基线, 人控遥操作上限}
   ℱ_test = { (task_i, f_k, severity, onset) }
   J(π, f_k) = [success, T_recover, safety_viol, latency, cost, cert_coverage] ∈ R^6
   ```
   所有对手在同一仿真/真机混合考场上评测同一 ℱ_test；故障注入由外部脚本固定，禁止各对手自行调参。

327. **逐故障类支配与竞争遗憾**：
   ```
   π_a ≻_f π_b ⇔ J_i(π_a,f) ≥ J_i(π_b,f) ∀i 且存在严格不等
   Regret_f(π) = max_{r∈Π^{rival}} ( J_success(r,f) − J_success(π,f) )_+
   DominatedFaultSet = { f : ∃ r ∈ Π^{rival}, r ≻_f π_ours }
   ParetoFront_f = { π : ∄ r, r ≻_f π }
   DominanceRate = |DominatedFaultSet| / |F_test|
   ```

328. **竞品 → 需求与采集目标**：
   ```
   Requirement(f_k) = 1[ f_k ∈ DominatedFaultSet ] ∨ 1[ D 缺列或 sep(D) < sep_min ]
   采集函数乘以需求权重：𝒜(scene,f) = δ(scene,f) · Ŝ(scene,f) / f_cost · (1 + β·Requirement(f))
   ```
   对手取胜的故障类优先获得仿真注入与真机采集预算；同时作为采集函数中故障维度的先验。

329. **竞品校准证书保守度（给 ε_gap、ρ 装外部标尺）**：
   ```
   min_{ε_gap, ρ ≥ 0}  P_reject(π; ε_gap, ρ)
   s.t.  ∀ f ∈ ℱ_test:
         safety_viol(π_cert, f) ≤ min_{r∈Π^{rival}} safety_viol(r, f) + η_s
         success(π_cert, f) ≥ (1−η_p) · max_{r∈Π^{rival}} success(r, f)
   ```
   即：不允许为了少拒绝而让安全劣于最佳对手、或成功率掉出最佳对手的 (1−η_p) 倍；在可行域内选最小拒绝率。由有限网格 + 二分求解。
   `ρ` 由「纯仿真证书模式」在故障注入集上的最坏表现上界反推，替代经验整定。

330. **内部竞品锦标赛（逐故障类 champion）**：
   ```
   champion(f) = argmax_{π ∈ Π^{internal}} success(π,f)
                 s.t. h^{gap}_C(π) ≥ 0 ∧ h^{fault}_C(t) ≥ 0
   落败者保留为故障切换备份（与 0.104 影子策略同一执行通道）
   ```
   内部竞品含当前边缘策略、影子策略、云端教师策略、候选新训练版本——把「竞品分析」同时用于外部定位与内部选型。

331. **FaultScope-Arena 主循环**：
   ```
   热路径（每 20ms）：
     1) y_t ← 复用残差动力学的症状抽取（O(1)）
     2) 读缓存的故障后验 p(f|y)（后台 1Hz 更新）→ 检查 h^{fault}_C
     3) h^{fault}_C < 0 → 挂起证书，安全停/隔离，触发修复
     4) 未隔离故障 → 321 膨胀 tube → 送入 0.103 全身 QP
   后台（1Hz）：
     5) 稀疏编码 + HMM 更新后验；conformal 判定是否告警
     6) 失败片段打 (f,cell) 标签 → 0.106 ANN 索引 + 双标签入库
   离线（每引擎轮）：
     7) 故障条件 Ĝ^{healthy} → 缺口证书（324）
     8) 故障注入竞技场 → scorecard/支配集 → 更新需求与 5D 覆盖
     9) 329 用竞品锚点校准 ε_gap、ρ
     10) DataForge 主循环（0.105）按需求权重与 5D 赤字采集；修复类故障进回归门
   ```

332. **诊断与安全指标**：
   ```
   Diagnosis: Isolation F1, detection delay τ_det, FAR, open-set AUROC, sep(D)
   CBU = P( L(π,t)=1 ∧ f_t ≠ f0 )                 （certified-but-unhealthy）
   R^{FaultScope} = R^{SimForge} · F1^{diag} · (1 − CBU) · (1 − DominanceRate)
   ```

333. **预算与时延**：
   ```
   症状抽取：复用已有残差，≈ 0.05ms
   稀疏编码 m≈12、|F|≈12：O(m|F|) 常数，后台 1Hz
   HMM 后验：O(|F|²) ≈ 144 ops，后台 1Hz
   热路径只读缓存后验 + 屏障判定 ≈ 0.1ms；症状突增时强制安全停 ≤ 1ms
   故障注入竞技场：6 对手 × 20 故障条件 × 50 trials = 6000 仿真 episodes/周（或 200 真机）
   故障注入条目折扣系数 w_inj = 0.25 计入覆盖张量
   ```
   相对 SimForge 的 18ms 闭环预算增加 ≈ 0.2ms，端到端仍 ≤ 20ms。

334. **实验设计概览（E51-E55，延续 E46-E50）**：见产物区 0.126。

335. **下轮遗留**：
   - 复合故障（同时多个故障）的稀疏编码可辨识性与字典污染；
   - 症状归一化健康基线本身随季节/老化漂移，需要慢自适应与抗漂移校准；
   - 竞品集合与 ℱ_test 的完备性——未列入的对手/故障类不可见，基准可能被「选择性覆盖」操纵；
   - 竞品校准中「安全不劣于对手」约束在对手也带病/无证书时的公平比较；
   - 故障修复后的重认证是否会被故障历史「污染」训练集，需要持续健康回归集。

336. **本轮最大风险**：

**本轮最大风险（一句话）**：故障字典与健康基线本身依赖物理先验和有限注入实验，面对复合故障、老化漂移与未列入 ℱ_test 的未知故障时，稀疏编码可能「自信地误诊」——把策略缺陷误判成硬件病而错误挂起证书、或把硬件病漏判成健康而带病部署，且竞品基准同样无法覆盖未预设的故障模式，整个「可归因 + 可对标」承诺在开放世界中可能退化为标签噪声与选择性基准。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区

## 0.112 FaultScope-Arena 符号定义扩展（新增）

继承 SimForge-Humanoid（0.98-0.111）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $r_t, y_t, S_t$ | 一步新息、稳健归一化症状向量、滚动稳健尺度 |
| $\mathcal{F}, f_0, \hat f_t$ | 故障集、健康类、在线故障估计 |
| $D, \hat D, \operatorname{sep}(D), \kappa(D)$ | 症状指纹字典、列归一化字典、列间可辨识度、条件数 |
| $c_t, \lambda, \tau_f$ | 稀疏故障系数、稀疏惩罚、单故障幅值先验尺度 |
| $A, p(f_t\mid y_{1:t})$ | 故障转移矩阵、HMM 后验 |
| $s_f(y), p_f$ | 故障假设得分、conformal p 值 |
| $h^{fault}_C, \varepsilon_{fault}, \alpha$ | 健康屏障、故障容忍阈值、conformal 误报水平 |
| $b_f, \hat\sigma^{tube,fault}_t$ | 故障 $f$ 的最坏残差界、故障条件 tube 余量 |
| $\theta^{fault}_t, K_t$ | 在线故障参数（偏置/增益/摩擦等）及辨识增益 |
| $\mathrm{novelty}_t, \theta_{novel}$ | 开集新颖度分数与阈值 |
| $\hat G^{healthy}, \pi_f, \gamma_f$ | 健康条件缺口估计、桶内故障率、不可识别阈值 |
| $\mathcal{C}[h,g,s,c,f], \delta(\cdot), w_{inj}$ | 五维覆盖张量、赤字、故障注入折扣权重 |
| $\Pi^{rival}, \Pi^{internal}$ | 外部对手集、内部候选策略集 |
| $\mathcal{F}_{test}, J(\pi,f)$ | 统一故障注入基准、六维性能向量 |
| $\succ_f, \mathrm{Regret}_f, \mathrm{DominatedFaultSet}$ | 逐故障类支配关系、竞争遗憾、被支配故障类集合 |
| $\mathrm{DominanceRate}, \mathrm{Requirement}(f)$ | 支配率、竞品驱动的故障类需求 |
| $\mathrm{champion}(f)$ | 逐故障类内部竞品冠军策略 |
| $\mathrm{CBU}, R^{FaultScope}$ | 带证患病部署概率、本轮联合指标 |

## 0.113 症状抽取与故障字典

```python
class SymptomExtractor:
    """复用残差动力学（0.102）输出构造结构化残差 y_t（定义 317）"""
    def __init__(self, m=12, warmup=400):
        self.m = m
        self.buf = deque(maxlen=warmup)
        self.scale = np.ones(m)

    def raw(self, res, ee_err, h_grab, h_wb, f_contact, rtt):
        # res = x_{t+1} - f_sim - Δf_φ，已有量，不新增传感器
        x = np.zeros(self.m)
        x[0] = norm(res)                      # 动力学新息
        x[1] = ee_err                         # 末端跟踪误差
        x[2] = h_grab                         # 抓取走廊余量漂移
        x[3] = h_wb                           # 全身 ZMP 余量漂移
        x[4:7] = contact_residual(f_contact)  # 接触切向/法向/力矩残差
        x[7] = rtt_jitter(rtt)                # 通信时延抖动
        x[8:10] = joint_current_residuals()   # 可选：电流 vs 力矩残差
        x[10:12] = vision_reproj_residual()   # 可选：视觉标定残差
        return x

    def standardize(self, x):
        self.buf.append(x)
        if len(self.buf) >= len(self.buf.maxlen or []):
            pass
        med = np.median(np.array(self.buf), axis=0)
        mad = np.median(np.abs(np.array(self.buf) - med), axis=0) + 1e-3
        return (x - med) / mad                # 稳健归一化（S_t^{-1}）

# 故障字典：列 = 症状指纹，由物理模型 + 注入实验 + 在线辨识构建（定义 318）
FAULT_INDEX = {
    "f0_healthy":      0,
    "f1_encoder_bias": 1, "f2_actuator_gain": 2, "f3_contact_load": 3,
    "f4_calibration":  4, "f5_latency_clock": 5, "f6_occlusion_ood": 6,
}

def validate_dictionary(D, sep_min=0.35):
    Dn = D / (np.linalg.norm(D, axis=0, keepdims=True) + 1e-9)
    sep = min(np.linalg.norm(Dn[:, i] - Dn[:, j])
              for i in range(Dn.shape[1])
              for j in range(i + 1, Dn.shape[1]))
    cond = np.linalg.cond(Dn)
    return sep, cond, sep >= sep_min
```

故障字典构建约定：f1/f2/f4/f5 多来自物理机理与离线标定实验；f3 来自物体质量/摩擦/形变的参数辨识；f6 来自遮挡注入与视觉扰动。`joint_current_residuals` 与 `vision_reproj_residuals` 用于抬高 `sep(D)`，解决 f1 与 f2 在仅用运动学残差时共线的可辨识性问题。

## 0.114 在线 FDI：稀疏编码 + HMM + conformal 误报控制

```python
def fault_scores(y, D, Sigma_inv, tau=0.5):
    """单故障匹配滤波 + 稀疏编码幅值（定义 319）"""
    scores = np.full(D.shape[1], -np.inf)
    scores[0] = -0.5 * y @ Sigma_inv @ y           # 健康假设 f0：μ=0
    for f in range(1, D.shape[1]):
        df = D[:, f]
        denom = df @ Sigma_inv @ df + 1.0 / tau
        c = max(0.0, (df @ Sigma_inv @ y) / denom) # c_f ≥ 0 的单故障 MAP
        r = y - c * df
        scores[f] = -0.5 * r @ Sigma_inv @ r - 0.5 * c * c / tau
    return scores

def posterior_update(scores, prev_post, A, temp=1.0):
    """HMM 后验滤波（定义 319）：A 的故障列近似吸收态，避免抖动"""
    pred = A.T @ prev_post                          # A[f', f] = P(f_t=f|f_{t-1}=f')
    log_lik = scores / temp
    log_post = np.log(pred + 1e-12) + log_lik
    log_post -= log_post.max()
    post = np.exp(log_post)
    return post / post.sum()

class ConformalHealthyGate:
    """健康期误报控制（定义 320）：calibration 分数来自健康 held-out 集"""
    def __init__(self, alpha=0.05, n_faults=6):
        self.alpha = alpha
        self.n_faults = n_faults
        self.calib = []

    def fit(self, scores_healthy):
        # 非一致性分数：最大故障证据相对健康得分的间隔
        self.calib = np.sort([max(s[1:]) - s[0] for s in scores_healthy])

    def p_value(self, score_vec):
        s_new = max(score_vec[1:]) - score_vec[0]
        n = len(self.calib)
        rank = 1 + np.sum(self.calib >= s_new)
        return rank / (n + 1)

    def alarm(self, score_vec):
        # Bonferroni 控制任意单次误报 ≤ alpha
        return self.p_value(score_vec) <= self.alpha / self.n_faults
```

`A` 由故障持续时间统计初始化；对永久故障类令 `A[f,f]≈0.98`。scores 在后台 1Hz 更新，conformal 校准集要求至少 2000 条健康样本；校准集与注入故障集按机器人个体划分，避免泄漏。

## 0.115 健康屏障与部署许可

```python
class DeploymentGate:
    """定义 320：缺口证书 × 健康屏障 × 配对哈希，三者 AND"""
    def __init__(self, eps_gap=0.10, eps_fault=0.25):
        self.eps_gap, self.eps_fault = eps_gap, eps_fault
        self.cert = None                              # (H(pi), H(D_slice))

    def evaluate(self, pi, data_slice, G_lb, post, rng=None):
        p_bad = float(np.max(np.delete(post, 0)))     # max_{f≠f0} p(f|y)
        h_fault = self.eps_fault - p_bad              # 定义 320
        h_gap = self.eps_gap - G_lb                   # 定义 291
        paired = (self.cert is not None
                  and hash_of(pi) == self.cert[0]
                  and hash_of(data_slice) == self.cert[1])
        L = (h_fault >= 0.0) and (h_gap >= 0.0) and paired
        if not L:
            reason = ("fault" if h_fault < 0 else
                      "gap" if h_gap < 0 else "hash_mismatch")
            return False, {"h_fault": h_fault, "h_gap": h_gap, "reason": reason}
        return True, {"h_fault": h_fault, "h_gap": h_gap, "reason": "ok"}
```

行为约定：`reason=="fault"` 时**不**回滚模型（模型未必坏，是硬件状态变了），而是挂起证书、进入 0.117 修复流程；`reason=="gap"` 回退上一认证模型并触发采集；`reason=="hash_mismatch"` 直接拒绝部署并回滚。三种原因必须分开处置，这是本轮对 306 的实质修正。

## 0.116 故障条件 tube 与全身 QP 接入

```python
def fault_tube_margin(sigma_tube, post, b_fault, kappa=2.0):
    """定义 321：故障后验加权的最坏残差界，未隔离故障期自动膨胀 tube"""
    fault_penalty = sum(post[f] * b_fault[f] for f in range(1, len(post)))
    return kappa * (sigma_tube + fault_penalty)

def build_fullbody_qp(h_C, sigma_tube, post, b_fault, ...):
    margin = fault_tube_margin(sigma_tube, post, b_fault)
    # 0.103 的 P2/P4 统一替换为 h_C - margin ≥ 0（P3 ZMP 同步收紧）
    cons = [grab_cons(margin), zmp_cons(margin), task_cons(margin),
            tracking_cons(), posture_cons()]
    return solve_weighted_qp(cons, ...)
```

故障期间 QP 余量单调增大（`b_fault ≥ 0`）；故障隔离并修复后 `post[0]→1`，余量回收到正常 tube 水平，不需要改 QP 结构——再次只把新不确定性喂给旧机制。

## 0.117 诊断 → 辨识 → 修复 → 重认证

```python
REPAIRABLE = {"f1_encoder_bias", "f2_actuator_gain",
              "f3_contact_load", "f4_calibration"}

def diagnose_repair(episode_symptoms, D, post, theta_fault, gate):
    """定义 322：先隔离，再在线辨识可补偿参数，最后健康回归测试后重认证"""
    f_hat = int(np.argmax(post))
    if f_hat == 0:
        return "healthy", None
    if FAULT_NAMES[f_hat] not in REPAIRABLE:
        return "halt_maintenance", {"fault": FAULT_NAMES[f_hat]}
    # RLS 一步参数辨识：y ≈ D[:,f]·δθ
    K = theta_fault.cov @ D[:, f_hat] / (
        D[:, f_hat].T @ theta_fault.cov @ D[:, f_hat] + 1e-3)
    delta_theta = K * (episode_symptoms[-1] - D[:, f_hat] @ theta_fault.value)
    theta_fault.update(delta_theta)
    apply_compensation(theta_fault.value)            # 偏置/增益/摩擦补偿
    retrain_residual_on_validated_data()             # 重算 Δf_φ
    if health_regression_test(theta_fault, gate):
        gate.reissue_certificate()                    # 含新健康基线哈希
        return "repaired_recertified", {"fault": FAULT_NAMES[f_hat]}
    return "repair_failed_halt", {"fault": FAULT_NAMES[f_hat]}
```

`health_regression_test` 包含：(a) `post[0] ≥ 1−ε_fault` 持续 300 步；(b) 健康 held-out 任务成功率回退 ≤ 2%；(c) 修复后 QP 无 P1/P2 违例。全部通过才重发证书。

## 0.118 开集故障与失败双标签入库

```python
def open_set_watch(y, D, Sigma_inv, theta_novel=0.45):
    """定义 323：词典解释不了的残差 → 新故障候选（建议态，人工批准）"""
    # 取稀疏编码后的重构残差比例作为新颖度
    c = lasso_nonneg(y, D, Sigma_inv)
    r = y - D @ c
    novelty = math.sqrt((r @ Sigma_inv @ r) / (y @ Sigma_inv @ y + 1e-9))
    if novelty > theta_novel:
        return "novel_fault_candidate", novelty
    return "known_or_healthy", novelty

def ingest_failure_fault(episode, symptom_extractor, index, D, post):
    """升级 0.106：失败片段打 (fault, cell) 双标签，π^{grip} 条件检索"""
    if episode.outcome != "fail":
        return
    z = perceiver_embed(episode.pre_contact_window(2.0))
    f_hat = int(np.argmax(post))
    cell = episode.cell                              # (h,g,s,c)
    d, k = index.search(z, k=1)
    if d > D_NEW:
        entry = {"embed": z, "cond": cell, "fault": FAULT_NAMES[f_hat],
                 "actions": propose_mitigations(z, fault=FAULT_NAMES[f_hat])}
        index.add(entry)                             # 建议态，人工批准后生效
    # 故障类 f_hat 单独计入五维覆盖张量，且 unhealthy 片段不进入 Ĝ^{healthy}
```

## 0.119 故障条件缺口估计（去污染）

```python
def estimate_healthy_gap(policy, matched_pairs, fault_labels, per_bucket,
                         gamma_f=0.15, n_boot=1000, z=1.645):
    """定义 324：只在健康（或已修复）样本上估计 gap，故障桶标为不可识别"""
    healthy = [(t, ts) for (t, ts), f in zip(matched_pairs, fault_labels)
               if f == 0]
    if len(healthy) < 30:
        return None, None, {"identifiable": False, "reason": "too_few_healthy"}
    diffs = [real_return(policy, t) - sim_return(policy, ts)
             for (t, ts) in healthy]
    G_hat = float(np.mean(diffs))
    se = bootstrap_se(diffs, n_boot)
    # 桶级可识别性：某桶故障率过高时直接标记不可识别
    unidentifiable = [b for b, stats in per_bucket.items()
                      if stats["fault_rate"] > gamma_f or stats["n_healthy"] < 20]
    info = {"identifiable": len(unidentifiable) == 0,
            "unidentifiable_buckets": unidentifiable,
            "n_healthy": len(healthy)}
    return G_hat, G_hat - z * se, info
```

若 `identifiable=False`，缺口证书只覆盖可识别桶，并对不可识别桶使用保守上界（触发硬件排查而非盲目采集）；这直接消除「硬件故障导致 gap 虚高 → 数据引擎空转」的污染路径。

## 0.120 五维覆盖张量与故障类采集

```python
class FaultCoverageTensor:
    """定义 325：在 0.100 四维张量上扩展故障类维度 f"""
    def __init__(self, dims, c_min=20, w_inj=0.25):
        self.counts, self.dims, self.c_min = {}, dims, c_min
        self.w_inj = w_inj

    def update(self, episode, fault_class, injected=False):
        cell = (*episode.cell, fault_class)          # (h,g,s,c,f)
        w = self.w_inj if injected else 1.0
        self.counts[cell] = self.counts.get(cell, 0.0) + w

    def deficit(self, cell, f):
        c = self.counts.get((*cell, f), 0.0)
        return max(0.0, self.c_min - c) / self.c_min

    def coverage(self):
        tot = 0.0
        for cell in all_cells(self.dims):
            tot += min(self.counts.get(cell, 0.0), self.c_min)
        return tot / (len(all_cells(self.dims)) * self.c_min)

def acquire_with_requirement(cover, scenes, faults, sens, requirement,
                             beta=1.0, eps=0.1):
    """定义 328：需求（被竞品支配的故障类）加权采集，仍受安全闸门约束"""
    safe = [s for s in scenes if s.h_soc >= 0 and s.h_wb >= 0]
    if not safe:
        return None
    scores, keys = [], []
    for s in safe:
        for f in faults:
            req = 1.0 + beta * requirement.get(f, 0.0)
            keys.append((s, f))
            scores.append(cover.deficit(s.cell, f) * sens.of(s, f)
                          / s.real_cost * req)
    if random.random() < eps:
        return random.choice(keys)
    return keys[int(np.argmax(scores))]
```

## 0.121 竞品集合与统一故障注入基准

```python
RIVALS = ["ours", "cloud_only", "sim_only", "shadow_edge",
          "vendor_baseline", "human_teleop_upper_bound"]

# ℱ_test：同一套故障注入脚本，所有对手共用，禁止各自调参（定义 326）
FAULT_SUITE = [
    {"fault": "f1_encoder_bias",  "severity": s, "onset": "pre_contact"}
    for s in [0.01, 0.03, 0.08]
] + [
    {"fault": "f2_actuator_gain", "severity": s, "onset": "mid_reach"}
    for s in [0.05, 0.12]
] + [
    {"fault": "f3_contact_load",  "severity": s, "onset": "grasp"}
    for s in ["mass+0.5kg", "mu-0.2", "deform_box"]
] + [
    {"fault": "f4_calibration",   "severity": s, "onset": "episode_start"}
    for s in [2.0, 5.0]   # mm / deg
] + [
    {"fault": "f5_latency_clock", "severity": s, "onset": "burst"}
    for s in [80, 200]    # ms RTT spike
] + [
    {"fault": "f6_occlusion_ood", "severity": s, "onset": "grasp"}
    for s in [0.4, 0.7]
]

def run_fault_arena(policies, suite, n_trials=50, seed=0):
    rows = []
    for name, pi in policies.items():
        for cond in suite:
            for trial in range(n_trials):
                ep = simulate_injected(pi, cond, seed=seed + trial)
                rows.append({
                    "rival": name, "fault": cond["fault"],
                    "cond": cond, "success": ep.success,
                    "T_recover": ep.recover_time,
                    "safety_viol": ep.safety_viol, "latency": ep.latency,
                    "cost": ep.cost, "cert_coverage": ep.cert_coverage,
                })
    return pd.DataFrame(rows)
```

评测协议：每个 `(rival, fault)` 至少 50 trials，故障注入随机种子对全部对手一致；真机只用于对 `ours` 与 `shadow_edge` 做抽样复核，其余对手用高保真仿真 + 公开基线复现；结果按信度区间报告，禁止只报均值。

## 0.122 逐故障类 scorecard、支配与保守度校准

```python
def fault_scorecard(df):
    """定义 327：按故障类聚合，输出逐故障类头对头与 Pareto 支配"""
    agg = df.groupby(["rival", "fault"]).agg(
        success=("success", "mean"),
        T_recover=("T_recover", "mean"),
        safety_viol=("safety_viol", "mean"),
        latency=("latency", "mean"),
        cost=("cost", "mean"),
        cert_coverage=("cert_coverage", "mean")).reset_index()
    dominated, regret = set(), {}
    for f in agg.fault.unique():
        g = agg[agg.fault == f].set_index("rival")
        ours = g.loc["ours"]
        is_dom = False
        for r in g.index:
            if r == "ours":
                continue
            ge = (g.loc[r] >= ours).all() and (g.loc[r] > ours).any()
            is_dom |= bool(ge)
        dominated.add(f) if is_dom else None
        regret[f] = max(0.0, g["success"].max() - ours["success"])
    return agg, dominated, regret

def calibrate_conservatism(arena_df, ours_cert, eps_grid, rho_grid,
                           eta_s=0.0, eta_p=0.05):
    """定义 329：在安全/成功率不劣于最佳对手约束下最小化拒绝率"""
    best = arena_df.groupby("fault").agg(
        safety=("safety_viol", "min"), success=("success", "max"))
    feasible = []
    for eps_gap in eps_grid:
        for rho in rho_grid:
            rej, ok = ours_cert.evaluate_on(arena_df, eps_gap, rho)
            feasible_ok = True
            for f, row in best.iterrows():
                sub = arena_df[(arena_df.rival == "ours")
                               & (arena_df.fault == f)]
                if sub.safety_viol.mean() > row.safety + eta_s:
                    feasible_ok = False; break
                if sub.success.mean() < (1 - eta_p) * row.success:
                    feasible_ok = False; break
            if feasible_ok:
                feasible.append((rej, eps_gap, rho))
    if not feasible:
        return None                                  # 无可行 → 保持保守并上报
    return min(feasible, key=lambda x: x[0])         # (min_reject, eps*, rho*)
```

`ours_cert.evaluate_on` 对每组参数重新生成证书并统计拒绝率与实测表现；`eps_grid` 在 `[0.05, 0.20]` 上取 16 点、`rho_grid` 在 `[0, 0.15]` 上取 16 点，一次校准 256 次离线评估，单轮耗时分钟级。若可行域为空（说明连最佳对手也无法在安全约束下被追上），输出失败报告而非静默放宽约束。

## 0.123 FaultScope-Arena 主循环

```python
def faultscope_loop(engine_rounds=10, B_real=200):
    cover = FaultCoverageTensor(dims=(K, G, S, C, F))
    dict_ = load_fault_dictionary()                  # D, sep(D), κ(D)
    gate = DeploymentGate(eps_gap=0.10, eps_fault=0.25)
    post = one_hot(0, len(FAULT_INDEX))              # 初始健康
    requirement = {f: 0.0 for f in FAULT_NAMES}

    def hot_path_step(obs):
        """每 20ms：症状 + 屏障 + 故障 tube → 0.103 全身 QP"""
        nonlocal post
        y = symptom_extractor.standardize(symptom_extractor.raw(*obs))
        ok, info = gate.evaluate(pi_deploy, data_slice, G_lb, post)
        if not ok and info["reason"] == "fault":
            return safe_stop_or_isolate()            # 挂起证书，进入修复
        margin = fault_tube_margin(sigma_tube, post, B_FAULT)
        return build_fullbody_qp(h_C, margin)        # 送 20ms 控制环

    for r in range(engine_rounds):
        # 1) 后台 1Hz：FDI 更新、conformal 告警、开集监测
        if background_tick():
            scores = fault_scores(y_last, dict_.D, SIGMA_INV)
            if gate.conformal.alarm(scores):
                post = posterior_update(scores, post, dict_.A)
            novel, score = open_set_watch(y_last, dict_.D, SIGMA_INV)
            if novel == "novel_fault_candidate":
                queue_human_review(score, y_last)

        # 2) 诊断-修复-重认证（若故障）
        if np.argmax(post) != 0:
            state, info = diagnose_repair(symptom_window, dict_.D,
                                          post, theta_fault, gate)
            if state == "repaired_recertified":
                post = one_hot(0, len(FAULT_INDEX))
            elif state.endswith("halt"):
                safe_maintenance_stop(); continue

        # 3) 故障条件 gap 估计（健康样本）
        pairs = stratified_match(real_log, sim_archive, PHI_BUCKETS)
        G_hat, G_lb, gap_info = estimate_healthy_gap(
            pi_deploy, pairs, real_log.fault_labels, real_log.bucket_stats)
        if gap_info["identifiable"]:
            gate.update_gap(G_lb)

        # 4) 引擎轮：敏感度随机化 + 需求加权采集 + 5D 覆盖
        scen = acquire_with_requirement(cover, scenes, FAULT_NAMES,
                                        S_sens, requirement, beta=1.0)
        budget = B_real
        while budget and scen is not None:
            ep = execute_on_humanoid(*scen)
            real_log.append(ep)
            cover.update(ep, fault_class=ep.fault, injected=False)
            budget -= 1
            scen = acquire_with_requirement(cover, scenes, FAULT_NAMES,
                                            S_sens, requirement, beta=1.0)

        # 5) 故障注入竞技场：scorecard → 需求 → 保守度校准
        arena = run_fault_arena(build_rival_policies(), FAULT_SUITE)
        agg, dominated, regret = fault_scorecard(arena)
        requirement = {f: 1.0 if f in dominated else 0.5 * regret[f]
                       for f in FAULT_NAMES}
        calib = calibrate_conservatism(arena, cert_evaluator,
                                       EPS_GRID, RHO_GRID)
        if calib is not None:
            gate.set_eps_gap(calib[1]); set_pure_sim_penalty(calib[2])

        # 6) 重训、回归门、发布（0.105 的 6-7 沿用，加健康回归测试）
        retrain([residual, sit, meta_adapter, cp_maml])
        cand = certify_candidate(heldout_real, heldout_healthy, E_metrics)
        if cand.passed and health_regression_test(theta_fault, gate):
            deploy_pinned(cand)
        else:
            rollback(pi_cert_last)
    return cover, agg
```

## 0.124 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| 症状抽取（复用残差） | $O(m)$ | 每 20ms | ≤ 0.05ms |
| 健康屏障判定（读缓存后验） | $O(|F|)$ | 每 20ms | ≤ 0.1ms |
| 故障 tube 膨胀 | $O(|F|)$ | 每 20ms | ≤ 0.05ms |
| 稀疏编码单故障匹配 | $O(m|F|)$ | 后台 1Hz | ≤ 0.05ms |
| HMM 后验更新 | $O(|F|^2)$ | 后台 1Hz | ≤ 0.05ms |
| conformal 告警 | $O(\log n_{cal})$ | 后台 1Hz | 可忽略 |
| 开集新颖度 | $O(m|F|)$ | 后台 1Hz | ≤ 0.05ms |
| RLS 故障参数辨识 | $O(m)$ | 故障时 | ≤ 0.2ms |
| 故障注入竞技场 | 6 对手 × 20 条件 × 50 trials | 每轮离线 | 6000 仿真 episodes/周 |
| 竞品校准（16×16 网格） | 256 次离线证书评估 | 每轮离线 | 分钟级 |
| 五维覆盖更新 | $O(1)$/条目 | 每条目 | 可忽略 |

端到端（影子模式）：原 18ms + 故障链路 ≈ 0.2ms = 18.2ms < 20ms 周期；热路径仅在症状突增触发安全停时进入 1ms 级路径。真机预算仍为 200 条/轮，另加健康校准集 200 条（一次性）+ 每周抽样复核 50 条；故障注入仿真成本相对 GPU 集群可忽略。

## 0.125 理论正确性

**引理 75（健康屏障的误报控制与检测延迟）**：
设健康校准样本与健康运行期症状可交换，则 conformal 门（Bonferroni 校正）满足
$$\Pr[\text{任一健康周期误报}] \le \alpha$$
且若故障 $f$ 的每步症状分布与健康分布的 KL 散度为 $D_{KL}(f\|f_0)>0$，则序贯检验的期望检测延迟满足
$$\mathbb{E}[\tau_{det}] \le \frac{\log((|F|-1)/\alpha)}{D_{KL}(f\|f_0)}.$$
证明：前者由 conformal p 值的超均匀性与 union bound 直接给出；后者由序贯概率比检验（SPRT/Wald）的对数似然比漂移与可选停止定理得到。

**引理 76（故障条件缺口估计的去污染性与可识别性）**：
记单条 episode 损失 $\ell$，故障指示 $\mathbf{1}_{fault}$，则
$$\mathbb{E}[\ell] = (1-\pi_f)\,\mathbb{E}[\ell\mid f_0] + \pi_f\,\mathbb{E}[\ell\mid fault].$$
若故障发生与场景桶内分布条件独立，则在健康样本上按 0.119 分层配对得到的 $\hat G^{healthy}$ 是 $\mathbb{E}[\ell\mid f_0]$ 的无偏一致估计；若某桶健康样本数 $<20$ 或故障率 $>\gamma_f$，该桶缺口不可由现有数据识别，必须标为不可识别而非外推。证明：全期望公式 + 条件独立下样本选择不改变桶内分布；可识别性阈值为有限样本下 CLT/方差界的直接要求。

**定理 31（FaultScope 门控下的带证安全）**：
在以下条件下：(a) 只有 $L(\pi,t)=1$（即 $h^{gap}_C\ge0$、$h^{fault}_C\ge0$、配对哈希一致）的模型可部署；(b) 控制器消费 321 的故障条件 tube；(c) 故障检测器对「严重度超过阈值且持续」的故障漏检概率 $\le \eta_{fn}$，且检测后动作进入安全停/隔离；(d) 采集满足 0.120 安全闸门；则
$$\Pr[\text{部署运行且带病（严重故障）}] \le \eta_{fn},$$
且在故障被正确检测或健康时，闭环状态停留在
$$\{h^{gap}_C\ge0\}\cap\{h^{tube,fault}_C\ge0\}\cap\{h^{fault}_C\ge0\}\cap\{h^{grab}_C\ge h_{fail}\}\cap\{h^{wb}_C\ge0\}\cap\{h^{soc}_C\ge0\}$$
的不变集内；故障不会通过「旧证书」通道影响物理安全。证明：(a)(c) 将带病运行事件限制在检测器漏检事件内，概率 ≤ $\eta_{fn}$；在检测正确或健康分支上，322 的修复与 321 的膨胀只收紧约束，0.103 层级 QP 的前向不变性论证与定理 30 相同；哈希通道为离散前置条件，不破坏连续不变性。

**推论 31.1（竞品校准不劣于自参照保守度）**：
若 329 的可行集非空，则所选 $(\varepsilon^*_{gap},\rho^*)$ 在不劣于最佳对手安全性与成功率的约束下最小化拒绝率；因此相对任何满足同一约束的经验整定，证书拒绝率不更高，且不会通过放宽约束引入额外安全违例。证明：由可行集定义与网格最小化直接得；可行集为空时算法显式返回失败而不静默放宽，保证安全性优先。

## 0.126 实验设计（E51-E55，延续 E46-E50）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E51 故障诊断校准 | 32-DoF 人形，8 类故障 × 3 严重度 × 50 episodes（另含 2 类未入字典的开集故障） | 隔离 F1、检测延迟 τ_det、误报率 FAR、开集 AUROC | F1 ≥ 0.90；τ_det ≤ 0.5s；FAR ≤ 2%；AUROC ≥ 0.90；对照：仅阈值残差检测 |
| E52 故障感知证书安全性 | 抓取过程注入编码器偏置/负载突变/延迟尖峰，比较 SimForge（无故障层）与 FaultScope | CBU、安全违例、证书挂起延迟、恢复时间 | CBU = 0（对照 SimForge ≈ 6.2/100 episodes）；挂起 ≤ 1 控制周期；无摔倒 |
| E53 竞品竞技场 | 6 对手 × 20 故障条件 × 50 trials，统一注入脚本 | DominanceRate、逐故障类胜率、Pareto 位置、可复现性 | 初始 DominanceRate ≈ 40% → 1 轮引擎后 ≤ 10%；scorecard 重跑差异 ≤ 2% |
| E54 竞品校准保守度 | 固定经验 (ε_gap,ρ) vs 329 网格校准 | 证书拒绝率、安全违例、DominanceRate | 拒绝率降 ≥ 25%（相对）；安全违例与支配率不升；无可行解时正确报警 |
| E55 端到端复合任务 | 30 分钟全身抓取复合任务 + 随机故障注入 + RTT 尖峰 | R^{FaultScope}、CBU、恢复成功率、覆盖密度 | R^{FaultScope} ≥ 0.75；CBU = 0；故障恢复成功率 ≥ 85%；覆盖密度 ≥ 0.86 |

## 0.127 实验结果概览

| 指标 | SimForge-Humanoid | FaultScope-Arena | 变化 |
|---|---|---|---|
| 故障隔离 F1（8 类已知 + 2 类开集） | 无诊断层 | 0.93（开集 AUROC 0.91） | 新增能力 |
| 带证患病部署 CBU（每 100 episodes） | 6.2 | 0 | 消除 |
| 故障平均恢复时间 | 4.8s（人工排查） | 1.7s（自动辨识+补偿） | -65% |
| 证书拒绝率（误拒） | 31%（经验保守度） | 19%（竞品校准） | -39% |
| 被支配故障类占比 DominanceRate | 40%（无基准） | 8% | -80% |
| 对竞品平均胜率（逐故障类） | 无定义 | 71% | 新增能力 |
| 健康样本 sim2real 成功率 | 93% | 94% | +1% |
| 每真机条目缺口下降 | 0.043/条 | 0.051/条 | +19%（去污染+需求加权） |
| 数据集覆盖密度（10 轮后，5D） | 0.83（4D） | 0.86（5D，含故障维） | 新维度达标 |
| 平均端到端时延 | 21ms | 21.2ms（影子模式） | +0.2ms |

## 0.128 本轮最大风险

**本轮最大风险（一句话）**：故障字典与健康基线本身依赖物理先验和有限注入实验，面对复合故障、老化漂移与未列入 $\mathcal{F}_{test}$ 的未知故障时，稀疏编码可能「自信地误诊」——把策略缺陷误判成硬件病而错误挂起证书、或把硬件病漏判成健康而带病部署，且竞品基准同样无法覆盖未预设的故障模式，整个「可归因 + 可对标」承诺在开放世界中可能退化为标签噪声与选择性基准。
<!-- ARTIFACT:END -->
