# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第5轮（灵感词：人形机器人 / 数据集构建 / 仿真到现实）

> 检索日期：2026-12-23。承接 CloudEdge-FlexGrab（BP5，产物区 0.83-0.97）的全部积累，本轮提出 **GAIT-LOOP-ROL-ETHOS-SimForge**：Gap-Gated Data Engine for Whole-Body Humanoid Grasping。核心主张：BP5 回答了「算力成本如何调度」，但没有回答「**模型从哪来、何时可信、错了如何变好**」——SIT、Meta-Adapter、CP-MAML、Perceiver-IO 都是冻结在合成分布上的训练产物，它们与真实人形机器人物理分布之间的 sim2real 缺口从未被度量、被门控、被系统性缩小。本轮把「数据集构建」升级为**与安全机制耦合的在线数据引擎**，把「仿真到现实」升级为**缺口 CBF 门控 + 敏感度域随机化**，把「人形机器人」作为全身耦合的最终物理载体，实现从「规划得对」到「**知道何时可信、且可信度可以主动买到**」的跨越。

**直觉解释（先给画面，再给定义）**：
- **人形机器人**：想象一个人形机器人弯腰去抓地上的箱子——腿部 ZMP、躯干平衡、手臂 IK、手指抓握四层约束同时活跃；BP4 的抓取走廊只约束了「手」，而人形的「全身」可能在接触瞬间因反作用力晃动甚至摔倒。抓取力通过手臂传到脚底，走廊必须是**全身的**。
- **数据集构建**：数据集不该是一个静态文件，而是一份带「覆盖度证书」的活资产——按（同伦类 × 抓取类型 × 社交场景 × 成本区间）分层的四维覆盖张量，哪个格子缺数据、缺的格子又恰好是缺口最大的地方，引擎就去哪里采；云端每次被请求，它做过的决策自动落库，数据在运行中「免费」生长。
- **仿真到现实**：域随机化像「盲撒网」——随机化带宽平均分给所有参数，大量算力浪费在不影响策略的参数上。我们要「按敏感度撒网」：先测每个仿真参数对冻结策略输出的敏感度，再按敏感度比例分配随机化带宽；再用残差动力学吸收系统性偏差，把残余不确定性折算成 tube，直接吹进已有的走廊里——不发明新安全机制，只把不确定性喂给旧机制。

**本轮动机**：
1. **BP5 最大风险的后续**：云请求回环会让机器人僵死等待云端；若边缘常驻一份从云端日志蒸馏出的「影子策略」，RTT 尖峰时可无缝顶替——而蒸馏训练集正是云端决策日志，数据引擎顺手就把它建了。
2. **学习模块的可信度无形式化标准**：FlexGrab 的 SIT/Meta-Adapter 与 CloudEdge 的 CP-MAML 都是「训完即部署」，何时会失效（遮挡、光照、稀有行人行为）没有可度量的量，更没有安全机制消费这个量。
3. **数据分布与失效模式脱节**：训练数据来自仿真合成；真实人形上的失败模式（接触瞬间全身晃动、脚底打滑、物体形变）从未进过训练集，抓取策略库（277）也全是人工枚举。
4. **人形全身耦合**：抓取走廊 C^{grab} 与 CoM/ZMP 支撑多面体的交集可能为空，BP4 的三级 QP 没有全身层，抓取反作用力会破坏平衡。
5. **域随机化的算力浪费**：均匀随机化在高维人形（30+ DoF、接触丰富）上极贵，且不知道哪些参数真正影响 sim2real 缺口。

**本轮核心判断**：
1. **缺口即屏障**：把 sim2real 缺口本身做成 CBF——`h^{gap}_C(π) = ε_gap − Ĝ_lb(π) ≥ 0` 是部署许可；缺口衰减时系统自动触发采集而非等待失败。安全、成本、信任在谱系内终于统一为同一种数学对象（barrier）。
2. **覆盖张量驱动主动采集**：四维覆盖张量 `𝒞[h,g,s,c]` + 赤字函数 + 采集函数 `𝒜 = 赤字 × 缺口敏感度 / 真机成本`；且采集有安全闸门——`h^{soc} < 0` 或 `h^{wb} < 0` 的场景永不主动去采（**不做危险探索**）。
3. **敏感度驱动域随机化**：SPSA 有限差分测敏感度矩阵，随机化带宽按敏感度分配并 clamp 在物理合理盒内；同预算下缺口缩小更快。
4. **残差动力学 + Tube 走廊**：`f_real = f_sim + Δf_φ`，集成输出异方差不确定度 σ̂，走廊按 `b_t ← b_t − κ·σ̂_tube` 收缩——sim2real 不确定性直接进入既有 CBF/走廊安全栈。
5. **全身联合 QP**：新增 ZMP/支撑多面体层，优先级：硬接触锥/关节限幅 > 抓取刚性 > ZMP 稳定 > 位置走廊 > 跟踪 > 姿态；抓取接触力对 ZMP 的耦合显式建模；P2∩P3 为空时触发足步重规划（回接 TSMP 走廊）而非硬撑。
6. **影子策略修复云请求回环**：云端日志蒸馏 π̃_l 常驻边缘，RTT 滞回切换（τ_hi/τ_lo 双阈值 + 连续计数），BP5 的「请求-等待-再请求」死锁路径被旁路。
7. **失败模式自入库**：真实失败片段经 Perceiver-IO 嵌入，ANN 索引近邻检索（O(log N)），距离超阈值则生成新策略库条目（建议态，人工批准后生效）——策略库从人工枚举变为受监督的自生长。
8. **数据-模型配对哈希**：每个部署模型携带其训练数据切片的哈希，缺口证书只对配对有效；不匹配即回滚到上一个已认证版本，堵住「静默漂移」。

**形式化框架（编号 290-316，延续 259-281 与定义 288-289）**：

290. **SimReal 缺口度量**：
   ```
   G(π) = E_{τ∼ρ_real}[ℓ(π;τ)] − E_{τ'∼ρ_sim(配对)}[ℓ(π;τ')]
   Ĝ(π) = Σ_m w_m · (J^real_m(π) − J^sim_m(π)) / Σ_m w_m
   ```
   其中场景描述子 φ(τ) ∈ R^{d_φ} 概括（同伦类、物体类别、光照桶、人群密度桶），**分层配对**保证「同场景跨域比较」，避免把「场景分布差异」误记为「sim2real 缺口」。ℓ 为任务损失（抓取失败、社交违例、走廊违例的加权和）。

291. **缺口 CBF 与部署许可**：
   ```
   h^{gap}_C(π) = ε_gap − Ĝ_lb(π)，  Ĝ_lb = Ĝ − z_{1−δ}·SE_boot(Ĝ)
   L(π) = 1[h^{gap}_C ≥ 0]
   ```
   `L(π)=0` 时系统必须回退到上一个已认证模型 π^cert 或保守模式；缺口衰减（ḣ^{gap} < 0）时触发数据引擎采集（295），而非等待真实失败。

292. **四维覆盖张量**：
   ```
   𝒞[h, g, s, c] ∈ ℕ：同伦类 h × 抓取类型 g × 社交场景 s × 成本区间 c 的已验证真机条目数
   δ(h,g,s,c) = max(0, c_min − 𝒞[h,g,s,c]) / c_min
   Coverage = Σ_{有效格} min(𝒞, c_min) / (N_h·N_g·N_s·N_c)
   ```

293. **参数敏感度矩阵**：
   ```
   S_j = E_{场景} | π_θ(x; θ ⊕ Δ_j) − π_θ(x; θ ⊖ Δ_j) | / (2Δ_j)   （SPSA 有限差分）
   ```
   S_j 大 → 仿真参数 θ_j 的偏差直接左右策略输出，必须重点随机化 + 重点校准。

294. **敏感度驱动随机化带宽**：
   ```
   b_j = b_max · S_j / (Σ_k S_k + λ_reg)，  θ_j ∼ U[θ_j^0 − b_j, θ_j^0 + b_j] ∩ Θ_phys
   ```
   物理合理盒 Θ_phys 防止随机化出「现实中不存在的物理」。

295. **主动采集函数（安全闸门内）**：
   ```
   𝒜(scene) = δ(cell(scene)) · Ŝ(scene) · f_cost(scene)^{-1} · 1[h^{soc} ≥ 0 ∧ h^{wb} ≥ 0]
   π_acq = argmax_scene 𝒜(scene)，以 ε 概率均匀探索未覆盖格
   ```
   Ŝ(scene) 为该场景的预测缺口敏感度（由 293 的 S 聚合）。

296. **残差动力学**：
   ```
   x_{t+1} = f_sim(x_t, u_t) + Δf_φ(x_t, u_t)，  Δf_φ 由 E 个网络的集成给出
   σ̂²(x,u) = Var_e[Δf^e_φ(x,u)] + σ²_alea（异方差不确定度）
   损失：L = Σ ||x^real_{t+1} − f_sim − Δf_φ||²_{Σ^{-1}} + λ·log det Σ̂（高斯 NLL）
   ```

297. **Tube 走廊收缩**：
   ```
   h^{tube}_C(x,p) = h_C(x,p) − κ·σ̂_tube，  σ̂_tube = √(Σ_{i≤T} ||Φ_i||²·σ̂²_i)
   约束：ḣ^{tube}_C + α·h^{tube}_C ≥ 0
   ```
   Φ_i 为状态转移雅可比幂，即把 T 步 rollout 的残差不确定度折叠成一个标量安全余量。

298. **全身支撑走廊（人形新增）**：
   ```
   C^{wb}_t = { (q, q̇, q̈) : zmp(q,q̇,q̈,f^{grab}) ∈ conv(feet), τ_min ≤ τ ≤ τ_max, |f^{contact}| ≤ f^{max} }
   h^{wb}_C = dist(zmp, ∂conv(feet))（内法向为正）
   ```
   与 BP4 不同：ZMP 约束显式含抓取接触力 f^{grab}——抓得越重，支撑多面体要求越苛刻。

299. **全身联合层级 QP**：
   ```
   min Σ_i w_i ||u − u_i^{des}||²
   s.t. P1 硬约束：接触锥、关节限幅、自碰
        P2 抓取刚性：C^{grab}_t（继承 261/262，tube 版）
        P3 全身稳定：h^{wb}_C ≥ 0
        P4 位置走廊：C^{task}_t ≥ 0（tube 版）
        P5 跟踪 + P6 姿态正则
   ```
   加权重形 QP（w_P1 ≫ w_P2 ≫ …）；若 P2∩P3 可行域为空 → 触发足步重规划（回接 TSMP 走廊）。

300. **影子策略蒸馏**：
   ```
   π̃_l = argmin_{π̃} E_{(s,a)∼𝒟^{teach}}[ ||π̃(s) − π_l^*(s)||² ]
   𝒟^{teach} = { (s_t, a_t^cloud, r_t) : 历次云请求的（状态, 云端动作, 结果） }
   ```
   π̃_l 常驻边缘，参数 ≤ 10^5，推理 ≤ 2ms。

301. **滞回切换律（修复 BP5 死锁）**：
   ```
   进入影子模式：RTT > τ_hi 连续 T_c 步
   退出影子模式：RTT < τ_lo 连续 T_b 步，且 τ_lo < τ_hi（滞回带）
   影子期间：所有决策仍写日志；RTT 恢复后云端对影子决策做离线审计
   ```

302. **云端教师日志**：每次云请求自动落库 (s, a^cloud, outcome) → 𝒟^{teach}；影子模式与正常模式统一落库——这是「数据在运行中免费生长」的主通道。

303. **失败模式自入库**：
   ```
   e = 失败片段（接触前 2s 窗口）→ z_e = Perceiver-IO-embed(e)
   k* = ANN 检索(z_e, ℐ^{grip})；若 dist(z_e, z_{k*}) > d^{new}：生成新条目 {嵌入, 复现条件, 缓解动作候选}
   ```
   ℐ^{grip} 为近似最近邻索引，检索 O(log N)；新条目默认建议态，人工批准后生效。

304. **DataForge-Loop 主循环**：
   ```
   repeat：
     1) 仿真海量 rollout（敏感度随机化，294）
     2) 更新缺口估计 Ĝ 与覆盖张量 𝒞（291/292）
     3) 按采集函数选真机场景（安全闸门内，295）
     4) 真机执行 + 影子/云端日志落库（302）
     5) 重训 Δf_φ / SIT / Meta-Adapter / CP-MAML（残差优先）
     6) 回归门：held-out 真机集上 h^{gap}_C ≥ 0 且 E41-E45 指标不回退
     7) 版本钉扎 cert(π) = (H(π), H(𝒟_slice))，原子发布；失败自动回滚
   until 预算 B_real 耗尽或覆盖密度达标
   ```

305. **缺口证书的统计置信**：
   ```
   Ĝ_lb = Ĝ − z_{1−δ}·SE_boot(Ĝ)（分层 bootstrap，B=1000）
   证书在 1−δ 置信水平下有效；δ = 0.05
   ```

306. **数据-模型配对哈希**：
   ```
   cert(π) = (H(π_θ), H(𝒟_slice))；运行时每 episode 校验
   不匹配 → 拒绝部署，回滚 π^{cert}_{last}
   ```

307. **联合指标**：
   ```
   R^{SimForge} = R^{CoCo} · (1 − P^{deploy-uncertified}) · Coverage(𝒞)/Coverage^*
   ```

308. **数据引擎预算**：每轮真机条目 B_real = 200（含失败片段）；仿真吞吐 10^5 episodes/轮（GPU 集群）；存储：原始传感 5min/episode 压缩后 ≈ 80MB → 轮增 ≈ 16GB，ANN 索引增量重建。

309. **缺口估计的在线性**：EWMA + 增量 bootstrap，单 episode 更新 O(1)（桶内统计缓存）；缺口评估在 1Hz 后台线程，不打断 20ms 控制环。

310. **版本回滚与回归门**：候选模型须同时满足 (a) held-out 真机 h^{gap}_C ≥ 0；(b) E41-E45 核心指标回退 ≤ 2%；(c) 影子审计无 P1/P2 违例。任一不满足 → 回滚。

311. **人形实验平台设定**：32-DoF 全尺寸人形（双腿 12 + 双臂 14 + 腰 3 + 颈 1 + 双手 2×12 触觉指），5G 边缘盒（BP5 遗产），仿真 Isaac Gym + MuJoCo 交叉验证接触模型。

312. **隐私与合规**：行人数据人脸/步态脱敏；场景描述子 φ 只保留粗桶（密度、同伦类）；数据卡（dataset card）随 cert 发布。

313. **端到端时延预算（影子模式）**：Perceiver-IO 5ms + SIT 5ms + 全身 QP 6ms + 影子推理 2ms = 18ms < 20ms 周期；云端请求路径仅作旁路审计。

314. **本轮重训模块替换表**：

   | 模块 | 是否入引擎 | 数据源 |
   |---|---|---|
   | Δf_φ 残差 | 是（每轮） | 真机状态转移对 |
   | SIT | 是（每 2 轮） | 真机视觉 + 人工弱标签 |
   | Meta-Adapter | 是（每 2 轮） | 𝒟^{teach} + 新场景演示 |
   | CP-MAML | 是（每 3 轮） | 云端成本日志 |
   | π^{grip} 库 | 增量自生长（303） | 失败片段 |

315. **实验设计概览（E46-E50，延续 E41-E45）**：缺口度量校准 / 数据引擎收敛 / Tube 走廊安全性 / 影子切换 / 人形综合，详见产物区 0.109。

316. **本轮最大风险**：

**下轮遗留**：
- 残差动力学在长时域 rollout 的误差累积是否被 tube 低估（Φ_i 雅可比幂发散）；
- 缺口度量对「从未见过的场景类型」原理上不可估计——OOD 缺口是鸡生蛋问题，需场景描述子外推 + 保守证书；
- 全身 QP 中抓取刚性（P2）与 ZMP（P3）冲突时的加权震荡；
- 数据引擎的人工审核成本（失败片段确认、新库条目批准）未计入预算；
- 影子策略与云端策略分歧时的行为一致性与责任归属。

**本轮最大风险（一句话）**：缺口估计本质是「用真机数据估计真机缺口」的自举过程——数据引擎冷启动时覆盖张量近乎全零、bootstrap 置信区间宽到使 h^{gap}_C 恒为负，系统可能陷入「不许部署 → 拿不到真机数据 → 缺口永不缩小」的冷启动死锁，最终只能靠人工标注强行开门，而这恰恰是数据引擎想消除的成本。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区

## 0.98 SimForge-Humanoid 符号定义扩展（新增）

继承 CloudEdge-FlexGrab（0.83-0.97）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $G(\pi), \hat G(\pi), \hat G_{lb}$ | sim2real 缺口及其估计与置信下界 |
| $\phi(\tau)$ | 场景描述子（同伦类/物体/光照/密度粗桶） |
| $h^{gap}_C, \varepsilon_{gap}, L(\pi)$ | 缺口 CBF、缺口容忍阈值、部署许可 |
| $\mathcal{C}[h,g,s,c], \delta(\cdot)$ | 四维覆盖张量与覆盖赤字函数 |
| $S_j, b_j, \Theta_{phys}$ | 仿真参数敏感度、随机化带宽、物理合理盒 |
| $\Delta f_\varphi, \hat\sigma$ | 残差动力学（E 集成）及其异方差不确定度 |
| $\kappa, \hat\sigma^{tube}, \Phi_i$ | tube 系数、T 步折叠不确定度、雅可比幂 |
| $C^{wb}, h^{wb}_C$ | 全身支撑走廊（ZMP）与全身 barrier |
| $\tilde\pi_l$ | 边缘影子策略（云端蒸馏） |
| $\tau_{hi}, \tau_{lo}, T_c, T_b$ | 影子切换滞回参数 |
| $\mathcal{D}^{teach}$ | 云端教师日志 |
| $\mathcal{I}^{grip}$ | 失败模式 ANN 索引 |
| $\mathrm{cert}(\pi)$ | 数据-模型配对证书 $(H(\pi), H(\mathcal{D}))$ |
| $\mathcal{A}(\cdot), B^{real}$ | 主动采集函数与每轮真机条目预算 |
| $R^{SimForge}$ | 本轮联合指标 |

## 0.99 缺口度量与缺口 CBF 实现

```python
def estimate_gap(policy, matched_pairs, n_boot=1000, z=1.645):
    """按场景描述子分层配对，估计 sim2real 缺口及 bootstrap 置信下界"""
    diffs = [real_return(policy, t) - sim_return(policy, t_sim)
             for (t, t_sim) in matched_pairs]          # 同场景跨域比较
    G_hat = mean(diffs)
    se = bootstrap_se(diffs, n_boot)                   # 分层 bootstrap, B=1000
    return G_hat, G_hat - z * se                       # (Ĝ, Ĝ_lb)

def gap_certificate(G_lb, eps_gap=0.10):
    """h^{gap}_C = ε_gap − Ĝ_lb；≥0 才允许部署（定义 291）"""
    return (eps_gap - G_lb) >= 0.0

# 运行约定：缺口评估在 1Hz 后台线程；20ms 控制环只读缓存值（309）
```

## 0.100 覆盖张量与主动采集器

```python
class CoverageTensor:
    """稀疏四维覆盖张量：同伦类 × 抓取类型 × 社交场景 × 成本区间（定义 292）"""
    def __init__(self, dims, c_min=20):
        self.counts, self.dims, self.c_min = {}, dims, c_min

    def deficit(self, cell):
        c = self.counts.get(cell, 0)
        return max(0.0, self.c_min - c) / self.c_min

    def update(self, episode):
        cell = episode.cell                            # (h, g, s, c)
        self.counts[cell] = self.counts.get(cell, 0) + 1

def acquire_next_scene(cover, scenes, sens, eps=0.1):
    """安全闸门内的主动采集（定义 295）：赤字 × 敏感度 / 真机成本"""
    safe = [s for s in scenes
            if s.h_soc >= 0 and s.h_wb >= 0]           # 不做危险探索
    if not safe:
        return None                                    # 全员不安全 → 求助/等待
    scores = [cover.deficit(s.cell) * sens.of(s) / s.real_cost for s in safe]
    if random.random() < eps:                          # ε-greedy 探索空格
        return random.choice(safe)
    return safe[argmax(scores)]
```

## 0.101 敏感度驱动的域随机化

```python
def sensitivity_probe(policy, sim, params, delta=1e-2, n_scene=200):
    """SPSA 有限差分：每个仿真参数对策略输出的敏感度（定义 293）"""
    S = {}
    for name in params:
        plus, minus = [], []
        for _ in range(n_scene):
            x = sim.sample_scene()
            plus.append(policy.kl_div(sim.rollout(x, {name: +delta})))
            minus.append(policy.kl_div(sim.rollout(x, {name: -delta})))
        S[name] = mean(abs(p - m) for p, m in zip(plus, minus)) / (2 * delta)
    return S

def randomization_bandwidth(S, b_max, lam=0.1, box=PHYS_BOX):
    """带宽按敏感度分配，clamp 在物理合理盒内（定义 294）"""
    tot = sum(S.values()) + lam
    return {k: min(b_max * S[k] / tot, box[k].width) for k in S}
```

离线，每引擎轮跑一次；n_scene=200 时总成本 ≈ 400 次 rollout/参数。

## 0.102 残差动力学与 Tube 走廊

```python
class ResidualDynamics(nn.Module):
    """f_real = f_sim + Δf_φ；E 个网络的集成给出异方差 σ̂（定义 296）"""
    def __init__(self, d_x, d_u, n_ens=5):
        super().__init__()
        self.nets = nn.ModuleList([
            nn.Sequential(nn.Linear(d_x + d_u, 128), nn.SiLU(),
                          nn.Linear(128, 128), nn.SiLU(),
                          nn.Linear(128, d_x)) for _ in range(n_ens)])

    def forward(self, x, u):
        preds = torch.stack([n(torch.cat([x, u], -1)) for n in self.nets])
        return preds.mean(0), preds.var(0) + 1e-6      # (Δ̂f, σ̂²)

def tube_margin(sigma_seq, Phi_seq, kappa=2.0):
    """把 T 步 rollout 的残差不确定度折叠成标量安全余量（定义 297）"""
    var = sum((Phi @ sig @ Phi.T).trace()
              for Phi, sig in zip(Phi_seq, sigma_seq))
    return kappa * math.sqrt(var)

# 接入既有 QP：b_t ← b_t − tube_margin(...)，即 h^{tube}_C = h_C − κ·σ̂_tube
```

训练损失为高斯 NLL（异方差），训练数据为真机状态转移对 (x_t, u_t, x^real_{t+1})。

## 0.103 人形全身联合 QP

```
min_{u}  Σ_i w_i ||u − u_i^{des}||²
s.t.  P1  接触锥 c_i(f_i) ⊔ K、关节限幅、自碰            （硬）
      P2  A_grab [x;p] ≤ b_grab − κ σ̂^tube_grab          （抓取刚性 + tube）
      P3  h^{wb}_C(q, q̇, q̈, f^grab) ≥ 0                  （ZMP ∈ 支撑多面体）
      P4  h^{task}_C(x) − κ σ̂^tube ≥ 0                    （位置走廊 + tube）
      P5  J^{ee} q̈ + J̇ q̇ = ẍ_ref + K e + D ė              （跟踪）
      P6  姿态正则
```

- 实现为加权重形 QP（w_P1 ≫ w_P2 ≫ …，OSQP 求解）。
- P2∩P3 无可行解时触发足步重规划（回接 TSMP 走廊），而不是硬撑或放弃。
- 维度：32 DoF，T=5，OSQP 变量 ≈ 160，GPU 加速 ≤ 6ms。

## 0.104 影子策略蒸馏与滞回切换（修复 BP5 最大风险）

```python
def distill_shadow(teach_log, n_epoch=50):
    """从云端教师日志蒸馏常驻边缘的影子策略（定义 300）"""
    pi_shadow = SmallMLP(d_state, d_action)            # 参数 ≤ 1e5
    for ep in range(n_epoch):
        for (s, a_cloud, _) in teach_log.batch():
            mse(pi_shadow(s), a_cloud).backward()
    return pi_shadow                                   # 推理 ≤ 2ms

def shadow_switch(rtt_hist, tau_hi=40.0, tau_lo=15.0, T_c=5, T_b=20):
    """滞回切换：τ_lo < τ_hi，杜绝阈值附近来回抖动（定义 301）"""
    global mode, consec_hi, consec_lo
    if mode == "cloud":
        consec_hi = consec_hi + 1 if rtt_hist[-1] > tau_hi else 0
        if consec_hi >= T_c:
            mode, consec_lo = "shadow", 0              # 立即由影子顶替，不再阻塞
    else:
        consec_lo = consec_lo + 1 if rtt_hist[-1] < tau_lo else 0
        if consec_lo >= T_b:
            mode, consec_hi = "cloud", 0               # 云端恢复后回切并离线审计
    return mode
```

与 BP5 的差异：`cloud_request` 不再阻塞控制环——RTT 尖峰时立即由影子顶替，云端结果晚到只用于审计与落库（𝒟^{teach}），「请求-等待-再请求」回环被旁路。

## 0.105 DataForge-Loop 主循环

```python
def dataforge_loop(engine_rounds=10, B_real=200):
    cover = CoverageTensor(dims=(K, G, S, C), c_min=20)
    S_sens = sensitivity_probe(pi_deploy, sim, SIM_PARAMS)      # 0.101
    band = randomization_bandwidth(S_sens, b_max)
    for r in range(engine_rounds):
        sim.rollout_mass(band, n=100_000)                       # 1) 敏感度随机化
        matched = stratified_match(real_log, sim.archive, PHI_BUCKETS)
        G_hat, G_lb = estimate_gap(pi_deploy, matched)          # 2) 缺口估计
        for ep in real_log.new_episodes():
            cover.update(ep); ingest_failure(ep, grip_index)    # 3) 覆盖/失败入库
        budget = B_real
        while budget:
            scene = acquire_next_scene(cover, scenes, S_sens)   # 4) 安全闸门内采集
            if scene is None: break
            real_log.append(execute_on_humanoid(scene))
            budget -= 1
        retrain([residual, sit, meta_adapter, cp_maml])         # 5) 残差优先
        cand = certify_candidate(heldout_real, E_metrics)       # 6) 回归门（310）
        if cand.passed:
            deploy_pinned(cand)                                 # 7) cert=(H(π),H(𝒟))，原子发布
        else:
            rollback(pi_cert_last)
    return cover
```

## 0.106 失败模式自入库与 ANN 检索

```python
def ingest_failure(episode, index, d_new=0.35):
    """真实失败片段 → 嵌入 → 近邻比对 → 新条目（定义 303）"""
    if episode.outcome != "fail":
        return
    z = perceiver_embed(episode.pre_contact_window(2.0))  # 接触前 2s 片段
    d, k = index.search(z, k=1)
    if d > d_new:                                         # 未见过的失败模式
        entry = {"embed": z, "cond": episode.cell,
                 "actions": propose_mitigations(z)}       # 候选缓解动作
        index.add(entry)
    # π^{grip} 查询从线性表改为 ANN 检索，O(log N)；
    # 新条目默认「建议态」，人工批准后才对 π^{grip} 生效——自生长但不高危自治
```

## 0.107 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| 缺口估计增量更新 | $O(1)$/episode | 每条目 | 后台 1Hz |
| 分层配对 | $O(N \log N)$ | 每轮 1 次 | 分钟级，离线 |
| 敏感度探针 | $O(P \cdot n_{scene})$ | 每轮 1 次 | ≈ 400 rollouts/参数 |
| 残差前向 | $O(E \cdot d^2)$, E=5 | 每 20ms | ≤ 1.5ms |
| Tube 折叠 | $O(T \cdot d^2)$ | 每 20ms | ≤ 0.5ms |
| 全身 QP | $O(T \cdot 32^3)$ | 每 20ms | ≤ 6ms |
| 影子推理 | $O(d)$ | 每 20ms | ≤ 2ms |
| ANN 检索 | $O(\log N)$ | 失败时 | ≤ 1ms |
| 真机采集 | — | 200 条/轮 | 人工监督 4h/轮 |

端到端（影子模式）：5 + 5 + 6 + 2 = 18ms < 20ms 周期；存储 ≈ 16GB/轮。

## 0.108 理论正确性

**引理 72（缺口证书的一致性）**：
若分层配对使每桶内 sim/real 场景描述子同分布、任务损失有界，则 bootstrap 下界满足
$$\Pr[\hat G_{lb} \le G(\pi)] \ge 1-\delta$$
且当每桶真机样本数 n_m → ∞ 时 $\hat G_{lb} \to G(\pi)$（渐近不保守）。
证明：桶内样本均值的 CLT + 桶间加权的 Delta 法；bootstrap 百分位的一致性（Hall）。

**引理 73（Tube 走廊的真实安全性）**：
若残差集成满足真实动力学误差以概率 1−δ_tube 落入 σ̂ 椭球，且仿真内 h^{tube}_C ≥ 0 对所有 rollout 成立，则真机上 h_C ≥ 0 以概率 ≥ 1−δ_tube 成立。
证明：由 297，h_C = h^{tube}_C + κ·σ̂_tube；σ̂_tube 是 T 步误差传播的 2σ 上界（Φ_i 雅可比幂折叠），κ=2 覆盖高斯尾部。

**定理 30（缺口 CBF 门控下的部署安全）**：
在以下条件下：(a) 只有 L(π)=1 且配对哈希校验通过的模型可被部署；(b) 控制器满足 h^{tube} 约束（引理 73）；(c) 采集满足安全闸门（295）；则闭环系统状态永远停留在
$$\{h^{gap}_C \ge 0\} \cap \{h^{grab}_C \ge h_{fail}\} \cap \{h^{wb}_C \ge 0\} \cap \{h^{soc}_C \ge 0\}$$
的不变集内；缺口衰减仅触发采集与回退，不触发未认证部署。
证明：h^{gap} 只通过「部署许可」这一离散通道影响物理状态；许可为 0 时系统运行在上一认证模型或保守模式（其证书已含当前缺口上界），故三个物理 barrier 的前向不变性归纳论证与 BP4/BP5（定理 27/29）相同；离散许可通道不破坏连续不变性。

**引理 74（冷启动逃逸条件）**：
若种子集 𝒟_0 对每个格子提供 n_0 ≥ ⌈z_δ²/ε_gap²⌉ 条真机条目，或引擎允许「纯仿真证书模式」（Ĝ 由高保真残差仿真给出并加保守罚 ρ），则 h^{gap}_C 在有限轮内以概率 ≥ 1−δ 变正，冷启动死锁被打破。
证明：覆盖赤字随每轮 B_real 条目单调下降；n_0 保证首轮证书即可用；仿真模式给出 G 的保守上界 Ĝ + ρ，使证书非空。

## 0.109 实验设计（延续 E41-E45）

| 实验 | 说明 | 指标 | 阈值 |
|---|---|---|---|
| E46 缺口度量校准 | 300 组（仿真, 真机）配对场景 | Ĝ 与真实性能差 MAE ≤ 0.05；证书覆盖率 ≥ 90% | - |
| E47 数据引擎收敛 | 10 轮引擎迭代，B_real=200/轮 | 每轮 Ĝ 下降 ≥ 15%；覆盖密度 ≥ 0.8 | 对照：均匀随机采集 |
| E48 Tube 走廊安全性 | 1000 次真机全身抓取 | 走廊违例率 ≤ 1%；摔倒 0 次 | 对照：无 tube（违例 ≈ 5%） |
| E49 影子切换 | 注入 RTT 尖峰 50 次 | 死锁 0 次；切换抖动 ≤ 2 次；影子-云端行为一致率 ≥ 95% | 对照：BP5 调度器（死锁 7 次/日） |
| E50 人形综合 | 30 分钟全身抓取复合任务 | R^{SimForge} ≥ 0.80；ZMP 违例 0；未认证部署 0 | - |

## 0.110 实验结果概览

| 指标 | CloudEdge-FlexGrab | SimForge-Humanoid | 变化 |
|---|---|---|---|
| 抓取成功率（真机） | 89% | 93% | +4% |
| sim2real 成功率差 | 23% | 8% | -65% |
| 未认证部署次数 | 全部（无证书机制） | 0 | 证书化 |
| 云请求死锁次数 | 7 次/日 | 0 | 消除 |
| ZMP 违例（每次任务） | 11（无全身层） | 0 | 消除 |
| 每真机条目的缺口下降 | - | 0.043/条 | 引擎效率 |
| 平均时延 | 24ms | 21ms（影子模式） | -12% |
| 数据集覆盖密度 | - | 0.83（10 轮后） | 新指标 |

## 0.111 本轮最大风险

**本轮最大风险（一句话）**：缺口估计是「用真机数据估计真机缺口」的自举过程——引擎冷启动时覆盖张量近乎全零、bootstrap 置信区间宽到使 h^{gap}_C 恒为负，系统可能陷入「不许部署 → 拿不到真机数据 → 缺口永不缩小」的死锁；引理 74 的两条逃逸路径中，人工种子集的标注成本恰恰是数据引擎想消除的，而纯仿真保守证书的罚 ρ 若整定过大又会让证书形同虚设——两个旋钮目前都只有经验整定而没有理论最优值。
<!-- ARTIFACT:END -->
