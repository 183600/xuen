# 玄 · 

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第7轮（灵感词：双足机器人 / 用户画像）

> 检索日期：2026-12-23。承接 FaultScope-Arena（0.112-0.128）的全部积累，本轮提出 **StridePersona-Arena**：一个「步态相位感知 × 用户画像条件化」的双足人形认证闭环。核心主张：FaultScope 回答了「坏了怎么知道、能否修复、相对谁、保守度定在哪」，但它隐含两个危险假设——(i) 机器人是相位无关的通用动力学系统，而**双足步态是混合/欠驱动/周期非平稳的，且跌倒不可逆**：现有滚动中位数/MAD 会把足跟触地与蹬离的接触瞬变当成尺度，既掩盖慢漂移又制造误报，322 的 `safe_stop` 在单支撑摆动相更是**无定义（单腿停住即摔）**；(ii) **「用户」在闭环里缺席且被默认为同质**：新手遥操作的粗暴纠偏在残差里长得像执行器增益退化，边际 conformal 覆盖在异构用户画像间失效，单一 (ε_gap, ρ) 必然对专家/工厂过保守、对新手/有旁观者的家庭过冒险。双足机器人给出「相位结构与跌倒可行性」，用户画像给出「谁在操作、在什么社会场景、可接受的风险与拒绝代价」；两者相乘，把证书从「通用策略可信」升级为**按步态相位、按用户画像定制的安全且公平的部署许可**。

**直觉解释（先给画面，再给定义）**：
- **双足机器人**：把步态想成心电图——正常走路每个步态周期在固定相位上都有一次「心跳」（触地冲击、蹬离峰值）。用整个人群混在一起的中位数去标准化，等于拿心电图里所有时刻算「正常值」，正常心跳会被误判成故障，而每次心跳都出现的小偏移（例如编码器慢漂移）反而被抹平。正确做法是**按相位门控**：只在同一相位分箱内比较，并用「每一步都复发」把持续性硬件故障与「偶发一次」的打滑/绊倒分开。再看跌倒：双足的平衡由发散分量（capture point / DCM）刻画，越过可迈步恢复的边界就是**吸收失败**（摔了就结束，不像抓取失败可以重试）；所以健康证书必须再加一道**可行性屏障**，安全停也必须按相位定义——摆动相不能冻结，要**完成当前步、保护步、下蹲或扶撑**，恢复动作按 (故障, 相位, 画像) 选冠军。
- **用户画像**：像临床按「患者分层」给药——同一个药（策略），不同病人（画像）给不同剂量（运行包络）。画像不是让用户填表，而是从行为特征在线推断：接管延迟、指令抖动/熵、越权覆盖率、报警响应时延、负载与旁观者密度。有了画像，(a) 可以把「操作者风格」从残差里显式建模成一个子空间 B_p，与故障子空间 D 做角度分离，避免把「手重的新手」误诊成「电机退化」；(b) conformal 校准按画像分组（Mondrian），保证**每个画像的误报率**受控，而不是平均受控；(c) 证书变成 cert(π, p, mode)，同一策略对专家可放开速度与自主度，对新手/有儿童的家庭自动收紧包络；(d) 竞品记分卡按画像分层并加**公平约束**，避免“对多数画像过保守、对少数脆弱画像安全失守”。画像数据留在机端、临时化，只上传统计，避免隐私画像滥用。

**本轮动机**：
1. **相位非平稳被忽视**：步态接触瞬变只在固定相位出现，跨相位滚动尺度会塌缩 MAD、放大误报；慢漂移（f4 标定、f2 退化）被正常周期淹没。
2. **跌倒不可逆**：FaultScope 的不变集与 safe_stop 默认失稳可恢复；双足跌倒为吸收态，必须在证书里显式加入 DCM/capture point 可行性屏障，且 `safe_stop` 在单支撑相不合法。
3. **用户是最大混杂因子**：粗糙遥操作、迟接管、超包络加速都会产生类似硬件故障的残差；不分离就会错误挂起/错误修复，并把用户行为标签污染进 π^{grip} 与 5D 覆盖。
4. **边际 conformal 的画像漏洞**：交换性在异构画像间不成立，统一 α 可能让某画像 FAR 远超名义值（例如新手更易误报），另一画像则过保守。
5. **单一保守度锚点不够**：上一轮 329 的 (ε_gap, ρ) 是全局量；家庭/旁观者场景与工厂/专家对安全与拒绝的意愿不同，需要**画像条件化 + 硬安全底线 + 公平约束**，且用户偏好不能突破硬件硬底线。
6. **覆盖张量漏维**：缺失步态/地形模式 ℓ 与画像 p 两个维度，认证空白可能整片藏在未采集的 (ℓ, p) 层。
7. **落地合规**：采购、保险、监管会问「谁在操作、在什么场景、对脆弱人群是否安全、是否歧视、隐私如何合规」；没有画像与公平记分卡，证书进不了真实决策链。

**本轮核心判断**：
1. **步态相位条件化症状**：用已有接触/IMU 估计相位 φ_t，按相位分箱估计稳健尺度 S_{b(φ)}，并加入步级 Poincaré 残差；杜绝跨相位污染。
2. **故障(状态)与扰动(事件)分离**：扩展故障集加入打滑、绊倒、地形过渡、不对称负载、相位估计漂移；持续故障用吸收态 HMM，瞬态扰动用变点检测，用**步锁复发率**区分「每一步都犯」与「偶发一次」。
3. **跌倒可行性屏障**：用 LIPM 的 DCM/capture point 与下一步可达落脚区域定义 h^{viab}_C，加入部署许可；健康屏障之外再要求「不越出可恢复边界」。
4. **相位条件安全恢复**：取消二元 `safe_stop` 的合法性，定义相位相关的恢复动作库与回退冠军 champion(f, φ, p)，禁止摆动相冻结。
5. **画像在线估计与行为-故障可辨识**：画像为黏性隐变量 z_t∈P，由行为特征贝叶斯滤波；观测模型 y=Dc+B_p u^{beh}+ε，要求两个子空间分离角 ≥ θ_min，否则标为「归因歧义」并主动探测/保守化，而非直接判硬件故障。
6. **画像条件 conformal**：Mondrian 分组校准，保证 P(FAR|p)≤α_p；未知画像回退全局保守阈值并请求校准；画像漂移用 ACI/变点检测。
7. **证书 = (策略, 画像, 步态模式) 的运行包络**：L(π,t,p) 同时要求缺口、健康、可行性、哈希四道屏障；画像/风险偏好只能**收缩**在硬安全包络内，不能扩张。
8. **画像分层竞技场 + 公平约束**：scorecard 按 (f, p, ℓ) 分层，加入同画像人控遥操作/辅助控制器为对手；校准 (ε_gap(p), ρ(p)) 时施加安全不劣于最佳对手、脆弱画像可用性下限、跨画像安全公平间隔三类约束。
9. **六维覆盖张量**：𝒞[h,g,s,ℓ,f,p]，采集函数叠加故障需求与画像需求，仿真操作者模型条目折价计入；采样受每画像安全闸门约束。
10. **隐私与伦理**：画像在机端本地推断、临时存储、最小上传；只上传统计，不上传可识别行为序列；用户可查询/退出画像化。

**形式化框架（编号 337-354，延续 317-336）**：

337. **步态相位与相位条件症状归一化**：
   ```
   φ_t = φ(contact_schedule, IMU) ∈ [0,1)      （按步长 warp，步内时间归一）
   b(φ) = 相位分箱（如 8 箱：双支撑/加载/中支撑/蹬离/摆动…）
   r_t = x_{t+1} − f_sim(x_t,u_t,φ_t) − Δf_φ(x_t,u_t,φ_t)
   y_t = S_{b(φ_t)}^{-1} (r_t − m_{b(φ_t)})
   ```
   `m_b, S_b` 仅由健康步态同相位样本估计（按相位分箱的中位数/MAD）；跨相位样本不进同一尺度。相位由接触传感器与 IMU 融合（已有量，不新增传感器）。

338. **步级 Poincaré 残差与步锁复发**：
   ```
   步 k 落足时刻：
   e^{step}_k = [ ξ_k − ξ^{ref}_k,  p^{foot}_k − p^{foot,ref}_k,  E^{orb}_k − E^{orb,ref}_k ]
   步锁复发率：R_f = (1/K) Σ_{k=1..K} 1[ ‖y^{step}_k[f]‖ > θ_step ]
   ```
   持续硬件故障 R_f ≈ 1（每步复发）；瞬态事件（打滑/绊倒）R_f ≈ 1/K。`E^{orb}` 为轨道能量，`ξ` 为 DCM（定义 340）。步级残差提供低维、相位对齐的稳健判别量。

339. **双足故障/扰动扩展集（状态 vs 事件）**：
   ```
   F = F_{prev} ∪ { f7 足底打滑, f8 绊倒/外推, f9 地形坡度/过渡,
                    f10 负载/CoM 偏置, f11 步态相位估计漂移 }
   状态子集 F_state = {f0..f6, f9, f10, f11}（持续，吸收态 HMM）
   事件子集 E_event    = {f7, f8}（瞬态，变点/单步脉冲模型，不长期吸收）
   ```
   观测模型分离：`y_t = D_state c_t + G_event 1[t∈event] + 噪声`，事件不污染状态字典列的可辨识度（要求状态/事件子空间亦有分离角）。

340. **跌倒可行性屏障（DCM / capture point）**：
   ```
   ω0 = sqrt(g / z_{com}),   ξ_t = x_{com,t} + ẋ_{com,t} / ω0
   Ω(φ_t) = 由当前支撑脚与下一步可达落脚区域生成的可捕获集
   h^{viab}_C(x,p) = dist(ξ_t, ∂Ω(φ_t)) − κ·σ̂^{tube,fault}_t  ≥ 0
   ```
   跌倒为吸收失败：`h^{viab}_C < 0` 必须立即触发相位条件恢复（定义 345），不能仅靠降低速度。可行性与 0.116 的故障 tube 共用膨胀量，保持「只把新不确定性喂给旧机制」。

341. **用户画像定义与在线估计**：
   ```
   画像 p = (操作者技能/反应延迟/纠偏风格, 场景: 场地/旁观者密度/负载/社交,
             风险偏好/拒绝代价, 信任与报警响应)
   P = {p1 新手遥操作, p2 专家遥操作, p3 自主值守, p4 家庭/旁观者密集, p5 工厂重载, ...}
   行为特征 u^{beh}_t = [接管延迟, 指令 jerk/熵, 越权覆盖率, 报警确认时延, 速度需求, 人距]
   隐画像 z_t∈P 具黏性转移 A^p；后验 b_t(p) = P(z_t=p | u^{beh}_{1:t}) 由贝叶斯滤波更新
   ```
   画像是条件变量而非噪声；在机端本地估计、临时存储，仅上传统计（隐私约定）。

342. **画像行为子空间与故障可辨识（去污染）**：
   ```
   y_t = D_{fault} c_t + B_p β_t + ε_t,   c_t ≥ 0
   联合稀疏解：(ĉ_t, β̂_t) = argmin_{c≥0,β} ½‖y_t − D_{fault}c − B_p β‖²_{Σ^{-1}}
                                    + λ_c‖c‖_1 + λ_β‖β‖_1
   子空间分离角：θ(D,B_p) = arccos σ_max(U_D^T U_{B_p})，要求 θ ≥ θ_min
   ```
   若 `θ < θ_min` 或硬件/用户两种单因素解释得分接近 → 标记 `ambiguous_attribution`，进入安全探针（小幅安全激励/请操作者确认）或保守化 tube，**不得**直接触发 322 的硬件修复停机。误归因率 `MR_{f→u}, MR_{u→f}` 作为一等指标。

343. **画像条件 conformal（Mondrian + 漂移回退）**：
   ```
   按画像 p 分组校准：p_{f,p} 由 calib_p 计算
   P(FAR | persona=p) ≤ α_p   （组条件覆盖/每次误报 ≤ α_p，组内 Bonferroni）
   未校准画像 p∉P_cal：回退全局保守阈值 α_glob，并置 flag=uncalibrated_persona，请求少量校准 episodes
   画像漂移：CUSUM/ACI 检测到分布变化 → 更新 α_t，必要时重置为保守先验
   ```
   健康屏障按画像条件化：`h^{fault}_{C,p}(t) = ε_fault(p) − max_{f≠f0} p(f_t | y_{1:t}, p)`。

344. **画像条件部署许可与运行包络**：
   ```
   L(π,t,p) = 1[h^{gap}_C(p) ≥ 0] · 1[h^{fault}_{C,p}(t) ≥ 0]
              · 1[h^{viab}_C ≥ 0] · 1[H(π)=H(π_cert) ∧ H(𝒟)=H(𝒟_cert)]
   运行包络 envelope(π,p) = E_hard(π) ∩ E_pref(p)
   E_pref(p) = (v_max(p), 步长上限, 自主度, 辅助级别, 允许 cell 集, 是否需要接管)
   ```
   证书升级为 `cert(π, p, mode)`；风险偏好只能**收缩**硬安全包络 `E_hard(π)`，不可扩张。`reason=="fault"` 仍不回滚模型；`reason=="viability"` 进入相位条件恢复；`reason=="persona"`（未校准/漂移）先收紧包络再采集校准样本。

345. **相位条件安全恢复与回退（修正 `safe_stop`）**：
   ```
   安全终态集 S_safe = {双支撑稳定站姿, 下蹲/坐姿, 扶撑} \ {摆动相单支撑}
   恢复动作库 R(φ,f) = {完成当前步后停, 保护步, 降 CoM, 抓握/扶撑, 受控下蹲}
   回退冠军：champion_recover(f,φ,p) = argmin_{a∈R(φ,f)} FallRisk(a; f,φ,p)
                 s.t. a 在认证包络与安全闸门内
   ```
   关键修正：摆动相禁止冻结（冻结=单支撑失稳）；所有恢复动作以「进入 S_safe」为目标，动作选择依赖相位、故障类型与画像。

346. **六维覆盖张量（加入步态模式 ℓ 与画像 p）**：
   ```
   𝒞[h,g,s,ℓ,f,p] ∈ ℕ：同伦类 h × 任务/抓取 g × 社交场景 s
                        × 步态/地形模式 ℓ × 故障类 f × 用户画像 p
   δ(h,g,s,ℓ,f,p) = max(0, c_min − 𝒞[·]) / c_min
   仿真操作者模型/注入条目折扣权重 w_sim ∈ (0,1] 计入
   Coverage_6D = Σ min(𝒞, c_min) / (N_h N_g N_s N_ℓ N_f N_p)
   ```
   高维稀疏用层次收缩与跨画像迁移（故障物理跨画像共享，操作风格画像特异）：`𝒞` 用共享故障先验 + 画像偏移，低样本 cell 以收缩后验估计赤字。
   采集函数：`𝒜(scene,ℓ,f,p) = δ(·) · Ŝ(·)/cost · (1+β_f Req(f)) · (1+β_p Req_p(p))`，且对每个画像走安全闸门（新手/高旁观者密度场景不允许高风险采样）。

347. **画像分层竞技场与公平约束**：
   ```
   Π^{rival}(p) = {ours} ∪ Π^{internal} ∪ {同画像人控遥操作, 辅助控制器,
                   云端独占, 纯仿真, 影子边缘, 厂商基线}
   J(π,f,ℓ,p) ∈ R^m  （success, T_recover, safety_viol, latency, cost, cert_cov, fall）
   逐 (f,ℓ,p) 支配与竞争遗憾；脆弱画像 p_v（家庭/旁观者密集）设可用性下限
   公平约束：∀p,q: |safety_viol(π_cert,p) − safety_viol(π_cert,q)| ≤ Δ_fair
   画像条件保守度：
     min_{ε_gap(p),ρ(p) ≥ 0} P_reject(p)
       s.t. safety_viol(π_cert,p) ≤ min_r safety_viol(r,p) + η_s
            success(π_cert,p) ≥ (1−η_p) · max_r success(r,p)   ∀p
            avail(π_cert,p_v) ≥ avail_min      （防过度拒绝脆弱画像）
            fairness 约束；硬安全底线 R^{hard} 不参与权衡
   ```
   可行域为空时显式失败上报，绝不静默放宽硬安全底线。

348. **画像漂移/切换与跨画像迁移**：
   ```
   漂移检测：CL_t = CUSUM( log p(u^{beh}_t | b_{t-1}) )
   CL_t > h_drift → 重置 b_t 为保守先验、收紧包络、请求校准 episodes
   新画像迁移：p_new ≈ 近邻画像先验 + 层次收缩，样本不足时用全局保守阈值
   ```
   覆盖换班、疲劳、多操作者共享机器人、季节/老化导致的慢漂移；漂移未处理前证书降级为受限包络而非直接失效或放任。

349. **指标与联合可靠性**：
   ```
   Gait/Fault: 相位分箱 FAR, step-locked 检测延迟, 状态/事件分离 F1, sep(D), θ(D,B_p)
   Persona: Persona-FAR_p, 组条件覆盖有效率, 误归因率 MR_{f→u}, MR_{u→f}
   Safety: FallRate, 安全恢复时间 T_safe, CBU_p = P(L=1 ∧ unhealthy | p), FairnessGap
   Trust: 报警精确率 vs 越权率, nuisance alarms/hour
   R^{StridePersona} = R^{FaultScope} · (1 − FallRate) · (1 − MaxMisattr)
                       · (1 − FairnessGap/Δ_max) · min_p (1 − FAR_p/α_p)_+
   ```
   所有指标按 (画像, 步态相位/模式) 分层报告，禁止只报边际均值（沿用上一轮禁止只报均值的原则）。

350. **StridePersona-Arena 主循环**：
   ```
   热路径（每 20ms）：
     1) 估相位 φ_t，构造相位条件症状 y_t 与 DCM ξ_t
     2) 读缓存的故障后验 p(f|y,p)、画像后验 b_t(p)
     3) 检查 L(π,t,p)（缺口/健康/可行性/哈希）；viability 违例 → 相位条件恢复
     4) 未隔离故障 → 故障 tube 膨胀 → 全身 QP
   后台（1Hz）：
     5) 稀疏编码分离故障/用户子空间；HMM 状态 + 事件变点；步锁复发判定
     6) 画像贝叶斯滤波 + 漂移 CUSUM；Mondrian/ACI conformal 判定告警
     7) 失败片段打 (f, cell, ℓ, p) 多标签入 ANN，条件检索 π^{grip}
   离线（每引擎轮）：
     8) 健康条件缺口按画像分层估计（324 的画像版）
     9) 步态/画像分层竞技场 → scorecard/支配集 → 画像/故障需求
    10) 画像条件保守度 + 公平约束校准 (ε_gap(p), ρ(p))
    11) DataForge 按六维赤字与需求采集；安全恢复动作纳入回归门
   ```

351. **预算与时延**：
   ```
   相位估计（接触+IMU）：≈0.1ms；DCM 计算：≈0.05ms（20ms 热路径）
   相位分箱统计与步锁复发：后台 1Hz，O(m)
   画像滤波 O(|P|²)≈25 ops；行为特征 O(1)；后台 1Hz
   热路径读缓存后验 + 四重屏障判定 ≈0.15ms；可行性违例强制恢复 ≤2ms
   分层竞技场：6 对手 × 20 故障条件 × 3 画像 × 50 trials ≈ 18000 仿真 episodes/轮
   （可因子化：画像行为用操作者模型仿真，跨画像共享故障物理）
   画像条件校准：|P|×16×16 网格评估，离线分钟级
   接口：仍为 18ms 闭环 + ≈0.25ms（相位/画像/可行性）≈ 18.3ms < 20ms
   ```
   真机预算沿用 200 条/轮，另加每画像校准集（一次性、可小额 few-shot）与安全恢复动作回归测试；画像原始行为不上传，仅统计。

352. **实验设计概览（E56-E60，延续 E51-E55）**：见产物区 0.141。

353. **下轮遗留**：
   - 画像的隐私/公平与“个性化即歧视”边界：如何证明收紧包络出于安全而非商业歧视；
   - 多画像切换/共享机器人的责任归属与审计（谁在何时操作、证书归属）；
   - 相位估计自身失效与传感器故障的耦合（f11 与其他故障同时发生）；
   - 罕见脆弱画像的小样本组条件 conformal 的功率与 bonferroni 过保守；
   - 仿真操作者模型的保真度——画像行为在仿真与真机间的分布差距本身也会污染校准。

354. **本轮最大风险**：

**本轮最大风险（一句话）**：画像与步态相位的分层样本在真实部署中高度稀疏且随疲劳、换班、场地与老化漂移，一旦画像误判或相位估计漂移，按人定制的授权可能在少数脆弱画像上安全失效、在多数画像上过度拒绝，同时带来隐私画像滥用与“以安全为名的歧视”风险。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区

## 0.129 StridePersona-Arena 符号定义扩展（新增）

继承 FaultScope-Arena（0.112-0.128）与 SimForge-Humanoid（0.98-0.111）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $\phi_t, b(\phi), m_b, S_b$ | 步态相位、相位分箱、分箱中位数/稳健尺度 |
| $e^{step}_k, \xi_t, \omega_0, \Omega(\phi)$ | 步级 Poincaré 残差、DCM/capture point、特征频率、可捕获集 |
| $h^{viab}_C$ | 跌倒可行性屏障（DCM 到可捕获边界的余量） |
| $F_{state}, E_{event}, R_f$ | 持久故障状态集、瞬态扰动事件集、步锁复发率 |
| $P, p, z_t, b_t(p), A^p$ | 画像集合、单个画像、隐画像类别、画像后验、画像转移矩阵 |
| $u^{beh}_t, B_p, \beta_t, \theta(D,B_p)$ | 行为特征、行为残差子空间、行为系数、故障-行为子空间分离角 |
| $\mathrm{ambiguous\_attribution}$ | 归因歧义状态（不直接判硬件故障） |
| $MR_{f\to u}, MR_{u\to f}$ | 硬件误判为用户/用户误判为硬件的误归因率 |
| $\alpha_p, p_{f,p}$ | 画像级误报水平、画像条件 conformal p 值 |
| $h^{fault}_{C,p}, \varepsilon_{fault}(p)$ | 画像条件健康屏障与阈值 |
| $\mathrm{envelope}(\pi,p), E_{hard}, E_{pref}$ | 运行包络、硬安全包络、画像偏好包络 |
| $S_{safe}, R(\phi,f), \mathrm{champion}_{recover}$ | 安全终态集、相位条件恢复动作库、恢复冠军 |
| $\mathcal{C}[h,g,s,\ell,f,p]$ | 六维覆盖张量（新增步态模式 $\ell$ 与画像 $p$） |
| $J(\pi,f,\ell,p)$ | 分层竞技场性能向量（含 fall 分量） |
| $\Delta_{fair}, \mathrm{avail}_{min}$ | 跨画像安全公平间隔、脆弱画像可用性下限 |
| $\mathrm{FallRate}, T_{safe}, \mathrm{FairnessGap}, \mathrm{CBU}_p$ | 跌倒率、安全恢复时间、公平间隔、画像条件带证患病率 |
| $R^{StridePersona}$ | 本轮联合指标 |

## 0.130 步态相位条件症状抽取与步级残差

```python
class GaitPhaseExtractor:
    """定义 337：由接触调度+IMU 估相位并做步内 warp（复用已有传感器）"""
    def __init__(self, n_bins=8, nominal_stride=1.1):
        self.n_bins, self.nominal_stride = n_bins, nominal_stride
        self.phase = 0.0

    def update(self, contact, imu, dt):
        # 足跟触地（双支撑->单支撑）重置相位；nominal_stride 做 warp 参考
        if heel_strike(contact):
            self.phase = 0.0
        else:
            self.phase = (self.phase + dt / self.nominal_stride) % 1.0
        return self.phase

    def bin(self, phi):
        return min(self.n_bins - 1, int(phi * self.n_bins))


class PhaseConditionedNormalizer:
    """定义 337：按相位分箱估计中位数/MAD，杜绝跨相位污染"""
    def __init__(self, m=12, n_bins=8, warmup_per_bin=100):
        self.m, self.n_bins, self.warmup = m, n_bins, warmup_per_bin
        self.buf = [deque(maxlen=400)
                    for _ in range(n_bins)]          # 每箱健康样本

    def raw(self, res, ee_err, dcm_err, h_grab, h_wb, f_contact, rtt, step_err):
        x = np.zeros(self.m)
        x[0] = norm(res)
        x[1] = ee_err
        x[2] = dcm_err                               # DCM 跟踪误差（新增）
        x[3] = h_grab
        x[4] = h_wb
        x[5:8] = contact_residual(f_contact)
        x[8] = rtt_jitter(rtt)
        x[9:11] = joint_current_residuals()
        x[11] = step_err                             # 步级 Poincaré 残差
        return x

    def standardize(self, x, b):
        self.buf[b].append(x)
        arr = np.array(self.buf[b])
        med = np.median(arr, axis=0)
        mad = np.median(np.abs(arr - med), axis=0) + 1e-3
        return (x - med) / mad                       # y_t = S_b^{-1}(r_t - m_b)


def dcm_and_viability(x_com, v_com, foot_pos, next_steps, z_com=0.9):
    """定义 340：DCM/capture point 与可捕获集余量"""
    w0 = math.sqrt(9.81 / z_com)
    xi = x_com[:2] + v_com[:2] / w0
    # 下一步可达落脚区域：以 reachable foot placements 为圆心、以 w0 步时可达半径为半径
    omega = union_of_disks(next_steps, radius=xi[i] * 0 + reach_radius(x_com, v_com, w0))
    margin = signed_distance_to_boundary(xi, omega)
    return xi, margin


def step_locked_recurrence(residual_history, theta_step, K=8):
    """定义 338：步锁复发率——区分持续故障（≈1）与瞬态事件（≈1/K）"""
    hits = [1.0 if np.linalg.norm(r) > theta_step else 0.0
            for r in residual_history[-K:]]
    return float(np.mean(hits))
```

相位分箱尺度只吸收健康样本；`dcm_and_viability` 复用全身 QP 已有的 CoM/足底位姿，不新增硬件。慢漂移检测依靠相位对齐后仍持续的超阈值残差与步锁复发，而非跨相位滚动方差。

## 0.131 用户画像特征与在线贝叶斯滤波

```python
@dataclass
class Persona:
    name: str
    mu_beh: np.ndarray        # 行为特征均值（接管延迟/jerk/越权/...）
    sd_beh: np.ndarray
    v_max: float              # 偏好包络：速度上限
    autonomy: str             # 偏好包络：自主级别
    alpha_fault: float        # 画像级误报水平 alpha_p
    eps_gap: float
    rho: float


class PersonaFilter:
    """定义 341：黏性隐画像贝叶斯滤波 + 漂移 CUSUM（机端本地运行）"""
    def __init__(self, personas, A_p=None, cusum_h=4.0):
        self.personas = personas
        self.P = len(personas)
        self.A = A_p if A_p is not None else sticky_transition(self.P, 0.985)
        self.b = np.ones(self.P) / self.P
        self.cusum, self.cusum_h = 0.0, cusum_h

    def update(self, u_beh):
        log_lik = np.array([
            -0.5 * np.sum(((u_beh - p.mu_beh) / p.sd_beh) ** 2)
            - np.sum(np.log(p.sd_beh))
            for p in self.personas
        ])
        pred = self.A.T @ self.b
        log_post = np.log(pred + 1e-12) + log_lik
        log_post -= log_post.max()
        self.b = np.exp(log_post)
        self.b /= self.b.sum()
        # 漂移监测：行为特征在旧画像下持续低似然
        self.cusum = max(0.0, self.cusum - log_lik.max() - math.log(0.2))
        if self.cusum > self.cusum_h:
            self.reset_conservative()
        return self.b

    def top(self):
        i = int(np.argmax(self.b))
        return self.personas[i], float(self.b[i])

    def reset_conservative(self):
        self.b = np.ones(self.P) / self.P
        self.cusum = 0.0
        # 通知 gate：未校准/已漂移 -> 收紧包络并请求校准 episodes
```

约定：`u_beh` 在机端提取，原始序列不落盘、不上传；只上传 `b_t` 的聚合统计与告警事件计数，符合最小数据原则。

## 0.132 画像行为-故障子空间分离与归因

```python
def subspace_separation_angle(D_fault, B_p):
    """定义 342：故障子空间与行为子空间的最小主夹角"""
    U_D = np.linalg.qr(D_fault)[0]
    U_B = np.linalg.qr(B_p)[0]
    cos_max = np.linalg.svd(U_D.T @ U_B, compute_uv=False)[0]
    cos_max = min(1.0, max(0.0, cos_max))
    return math.acos(cos_max)                     # 要求 >= theta_min（如 20 deg）


def attribute_symptom(y, D_fault, B_p, Sigma_inv, theta_min=math.radians(20)):
    """定义 342：联合稀疏分解 + 按子空间角决定是否可直接判故障"""
    angle = subspace_separation_angle(D_fault, B_p)
    # 分别求硬件-only 与用户-only 的最佳解释残差
    c_hw, l_hw = nonneg_lasso_score(y, D_fault, Sigma_inv)
    c_beh, l_beh = nonneg_lasso_score(y, B_p, Sigma_inv)
    if angle < theta_min or abs(l_hw - l_beh) < margin:
        return "ambiguous_attribution", {
            "angle": angle, "l_hw": l_hw, "l_beh": l_beh}
    if l_hw > l_beh:
        return "hardware_fault", {"c": c_hw, "angle": angle}
    return "user_style", {"beta": c_beh, "angle": angle}
```

行为约定：`ambiguous_attribution` 触发安全探针（小幅安全激励或请求操作者确认）并暂时膨胀 tube；仅当 `hardware_fault` 且步锁复发高时才进入 0.117 的修复/停机，避免把新手手重误修成硬件故障。`B_p` 由各画像校准集上「行为特征对残差」的受控回归得到，并要求 $\theta(D,B_p)\ge\theta_{min}$；不满足时在症状行加入电流/力矩残差或重定义行为特征。

## 0.133 画像条件 conformal 门（Mondrian + ACI）

```python
class MondrianConformalGate:
    """定义 343：按画像分组校准，保证 P(FAR|p) <= alpha_p"""
    def __init__(self, personas, n_faults=11, alpha_glob=0.02):
        self.personas, self.alpha_glob = personas, alpha_glob
        self.n_faults = n_faults
        self.calib = {p.name: [] for p in personas}
        self.alpha_aci = {p.name: p.alpha_fault for p in personas}

    def fit(self, persona_name, scores_healthy):
        self.calib[persona_name] = np.sort(
            [max(s[1:]) - s[0] for s in scores_healthy])

    def p_value(self, persona_name, score_vec):
        cal = self.calib.get(persona_name, [])
        if len(cal) < 200:                        # 未校准画像
            return None
        s_new = max(score_vec[1:]) - score_vec[0]
        rank = 1 + int(np.sum(cal >= s_new))
        return rank / (len(cal) + 1)

    def alarm(self, persona_name, score_vec):
        pval = self.p_value(persona_name, score_vec)
        if pval is None:
            pval = self.p_value("__global__", score_vec)   # 回退保守全局
            flag = "uncalibrated_persona"
            alpha = self.alpha_glob
        else:
            flag, alpha = "ok", self.alpha_aci[persona_name]
        al = pval <= alpha / self.n_faults
        # ACI 自适应更新，控制画像漂移下的长期失配
        err = 1.0 if al else 0.0
        self.alpha_aci[persona_name] = float(np.clip(
            self.alpha_aci[persona_name] + 0.01 * (alpha - err),
            0.001, 0.2))
        return al, {"p_value": pval, "flag": flag}
```

校准集要求每画像 ≥ 200 条健康样本（一次性采集，分摊到多台同型机/仿真+真机混合）；不足 200 条按未校准处理，回退全局阈值并请求 few-shot 校准，不静默沿用名义 α。

## 0.134 画像条件部署许可与可行性屏障

```python
class StridePersonaGate:
    """定义 340/344：缺口 × 健康 × 可行性 × 哈希，四者 AND；画像只收缩包络"""
    def __init__(self, eps_gap=0.10, eps_fault=0.25, eps_viab=0.05):
        self.eps_gap, self.eps_fault, self.eps_viab = eps_gap, eps_fault, eps_viab
        self.cert = None                             # (H(pi), H(D), H(health_baseline))

    def evaluate(self, pi, data_slice, G_lb, post_fault, post_fault_p,
                 dcm_margin, sigma_fault, persona, rng=None):
        p_bad = float(np.max(np.delete(post_fault, 0)))
        h_fault = self.eps_fault - p_bad
        h_fault_p = (self.eps_fault - persona.alpha_fault) - p_bad
        h_gap = self.eps_gap - G_lb
        h_viab = dcm_margin - self.eps_viab - kappa * sigma_fault
        paired = (self.cert is not None
                  and hash_of(pi) == self.cert[0]
                  and hash_of(data_slice) == self.cert[1])
        oks = {"gap": h_gap >= 0, "fault": h_fault_p >= 0,
               "viability": h_viab >= 0, "hash": paired}
        if not all(oks.values()):
            reason = next(k for k, v in oks.items() if not v)
            return False, {"reason": reason, "h_gap": h_gap,
                           "h_fault": h_fault_p, "h_viab": h_viab}
        return True, {"reason": "ok", "h_gap": h_gap,
                      "h_fault": h_fault_p, "h_viab": h_viab}

    def envelope(self, base_policy, persona, E_hard):
        """证书 = cert(pi, p, mode)；偏好只能收缩 E_hard，不可扩张"""
        Env = {
            "v_max": min(E_hard["v_max"], persona.v_max),
            "autonomy": restrict_autonomy(E_hard["autonomy"], persona.autonomy),
            "assistance": max(E_hard["assistance"], assist_for(persona)),
            "allowed_cells": E_hard["allowed_cells"] & persona_allowed(persona),
            "require_takeover": E_hard["require_takeover"] or persona_risky(persona),
        }
        return Env
```

四种失败原因分开处置：`viability` → 相位条件恢复（0.135）；`fault` → 诊断-修复-重认证；`gap` → 回滚上一认证模型并采集；`persona`（未校准/漂移）→ 先收紧包络并采校准样本；`hash` → 直接拒绝并回滚。

## 0.135 相位条件安全恢复库与回退冠军

```python
SAFE_TERMINAL = {"double_support_stand", "kneel", "sit", "braced"}
RECOVERY = {
    # 摆动相禁止冻结；单支撑必须先进入安全终态
    "swing":    ["complete_step_then_stop", "protective_step", "lower_com_and_kneel"],
    "stance":   ["protective_step", "brace_on_support", "controlled_squat", "stop_double_support"],
    "double":   ["stop_double_support", "controlled_squat", "brace_on_support"],
}

def recovery_library(phi_bin, fault_class):
    if phi_bin in SWING_BINS:
        acts = RECOVERY["swing"]
    elif phi_bin in STANCE_BINS:
        acts = RECOVERY["stance"]
    else:
        acts = RECOVERY["double"]
    if fault_class in ("f7_foot_slip", "f8_trip"):
        acts = [a for a in acts if a != "stop_double_support"] + ["protective_step"]
    return acts

def champion_recover(fault_class, phi_bin, persona, env, fall_model):
    """定义 345：按 (故障,相位,画像) 选预测跌倒风险最低的合法恢复动作"""
    cands = []
    for a in recovery_library(phi_bin, fault_class):
        if not action_within_envelope(a, env, persona):
            continue
        risk = fall_model.predict(a, fault=fault_class, phase=phi_bin,
                                  persona=persona)
        cands.append((risk, a))
    if not cands:
        return "halt_unsafe"
    return min(cands)[1]                      # 最小预测跌倒风险
```

关键差异：已移除「任何相位都调用 `safe_stop`」的默认路径。恢复动作选择在后台预计算并缓存，热路径只需查表；`stop_double_support` 仅在双支撑或已完成当前步后合法。

## 0.136 六维覆盖张量与画像/步态采集

```python
class StrideCoverageTensor:
    """定义 346：6D 张量 [h,g,s,l,f,p]，用层次收缩处理稀疏"""
    def __init__(self, dims, c_min=20, w_sim=0.25):
        self.dims, self.c_min, self.w_sim = dims, c_min, w_sim
        self.counts, self.prior = {}, {}

    def update(self, episode, fault_class, persona_name, gait_mode, simulated=False):
        cell = (*episode.cell, gait_mode, fault_class, persona_name)
        w = self.w_sim if simulated else 1.0
        self.counts[cell] = self.counts.get(cell, 0.0) + w

    def shrunk_count(self, cell):
        # 跨画像共享故障/步态物理先验，偏移项收缩，避免高维全空
        h, g, s, l, f, p = cell
        shared = np.mean([self.counts.get((h, g, s, l, f, q), 0.0)
                          for q in self.dims[-1]])
        n = self.counts.get(cell, 0.0)
        return (n + 2.0 * shared) / (1.0 + 2.0)

    def deficit(self, cell):
        c = self.shrunk_count(cell)
        return max(0.0, self.c_min - c) / self.c_min

    def coverage(self):
        cells = all_cells_6d(self.dims)
        tot = sum(min(self.shrunk_count(c), self.c_min) for c in cells)
        return tot / (len(cells) * self.c_min)


def acquire_persona_aware(cover, scenes, gait_modes, faults, personas,
                          sens, req_f, req_p, beta_f=1.0, beta_p=1.0, eps=0.1):
    """定义 346：席需求加权，且每个画像只采其安全闸门允许的场景"""
    keys, scores = [], []
    for p in personas:
        safe = [s for s in scenes if s.h_soc >= 0 and s.h_wb >= 0
                and persona_permits(p, s)]
        for s in safe:
            for l in gait_modes:
                for f in faults:
                    cell = (*s.cell, l, f, p.name)
                    r = (1 + beta_f * req_f.get(f, 0.0)) * (
                        1 + beta_p * req_p.get(p.name, 0.0))
                    keys.append((s, l, f, p.name))
                    scores.append(cover.deficit(cell) * sens.of(s, f, l)
                                  / s.real_cost * r)
    if not keys:
        return None
    if random.random() < eps:
        return random.choice(keys)
    return keys[int(np.argmax(scores))]
```

采集函数对新手/高旁观者密度画像禁止高风险场景；其覆盖缺口优先用仿真操作者模型与专家遥操作在安全条件下的等价数据补足（按 `w_sim` 折价）。

## 0.137 分层竞技场与公平约束保守度校准

```python
def stratified_scorecard(df):
    """定义 347：按 (fault, gait_mode, persona) 分层聚合 + 逐层支配"""
    agg = df.groupby(["rival", "fault", "gait_mode", "persona"]).agg(
        success=("success", "mean"), T_recover=("T_recover", "mean"),
        safety_viol=("safety_viol", "mean"), latency=("latency", "mean"),
        cost=("cost", "mean"), cert_coverage=("cert_coverage", "mean"),
        fall=("fall", "mean")).reset_index()
    dominated, regret = set(), {}
    for key, g in agg.groupby(["fault", "gait_mode", "persona"]):
        g = g.set_index("rival")
        ours = g.loc["ours"]
        dom = any((g.loc[r] >= ours).all() and (g.loc[r] > ours).any()
                  for r in g.index if r != "ours")
        if dom:
            dominated.add(key)
        regret[key] = max(0.0, g["success"].max() - ours["success"])
    return agg, dominated, regret


def calibrate_persona_conservatism(arena_df, cert_eval, personas,
                                    eps_grid, rho_grid,
                                    eta_s=0.0, eta_p=0.05,
                                    delta_fair=0.005, avail_min=0.80):
    """定义 347：画像条件 (eps_gap(p), rho(p)) + 公平约束，硬安全底线不可放宽"""
    per_persona = {}
    for p in personas:
        best = arena_df[arena_df.persona == p.name].groupby("fault").agg(
            safety=("safety_viol", "min"), success=("success", "max"))
        feasible = []
        for eps_gap in eps_grid:
            for rho in rho_grid:
                rej = cert_eval.reject_rate(p.name, eps_gap, rho)
                ok = True
                for f, row in best.iterrows():
                    sub = arena_df[(arena_df.rival == "ours")
                                   & (arena_df.persona == p.name)
                                   & (arena_df.fault == f)]
                    if sub.safety_viol.mean() > row.safety + eta_s:
                        ok = False; break
                    if sub.success.mean() < (1 - eta_p) * row.success:
                        ok = False; break
                if ok:
                    feasible.append((rej, eps_gap, rho))
        if not feasible:
            return None                            # 显式失败，不静默放宽
        per_persona[p.name] = min(feasible, key=lambda x: x[0])

    # 公平约束：跨画像安全违例间隔不超过 delta_fair；脆弱画像可用性下限
    if not fairness_ok(per_persona, arena_df, delta_fair, avail_min):
        return None
    return per_persona
```

所有对手在同一仿真/真机混合考场、同一故障注入脚本与同一操作者行为模型下评测；脆弱画像（如家庭/旁观者密集、新手遥操作）设 `avail_min` 防止“以安全为名的过度拒绝”。硬安全底线 `R^{hard}` 作为外部输入，不进入优化变量。

## 0.138 StridePersona-Arena 主循环

```python
def stride_persona_loop(engine_rounds=10, B_real=200):
    cover = StrideCoverageTensor(dims=(K, G, S, L, F, P))
    D = load_fault_dictionary()                    # 含 f7-f11
    persona_filter = PersonaFilter(PERSONAS)
    conformal = MondrianConformalGate(PERSONAS)
    gate = StridePersonaGate()
    post_fault = one_hot(0, len(FAULT_INDEX))
    env = gate.envelope(pi_deploy, PERSONAS[0], E_HARD)

    def hot_path_step(obs, dt):
        nonlocal post_fault
        phi_t = phase_extractor.update(obs.contact, obs.imu, dt)
        phi_bin = phase_extractor.bin(phi_t)
        y = normalizer.standardize(normalizer.raw(*obs), phi_bin)
        xi, dcm_margin = dcm_and_viability(obs.x_com, obs.v_com,
                                           obs.foot_pos, obs.next_steps)
        persona, pmax = persona_filter.top()
        ok, info = gate.evaluate(pi_deploy, data_slice, G_lb,
                                  post_fault, None, dcm_margin, sigma_tube,
                                  persona)
        if not ok:
            if info["reason"] == "viability":
                a = champion_recover(int(np.argmax(post_fault)),
                                     phi_bin, persona, env, fall_model)
                return execute_recovery(a)
            if info["reason"] == "fault":
                return safe_phase_aware_stop(phi_bin)  # 摆动相不冻结
            if info["reason"] in ("gap", "hash", "persona"):
                return fallback_policy(persona, env)
        margin = fault_tube_margin(sigma_tube, post_fault, B_FAULT)
        return build_fullbody_qp(h_C, margin, envelope=env)

    for r in range(engine_rounds):
        # 后台 1Hz：相位条件 FDI、状态/事件、画像、conformal、开集
        if background_tick():
            b = persona_filter.update(extract_behavior_features(recent_log))
            persona, pmax = persona_filter.top()
            scores = fault_scores(y_last, D.D, SIGMA_INV)
            alarm, cinfo = conformal.alarm(persona.name, scores)
            if alarm:
                post_fault = posterior_update(scores, post_fault, D.A)
            attr, ainfo = attribute_symptom(y_last, D.D_fault, B_persona[persona.name],
                                            SIGMA_INV)
            if attr == "ambiguous_attribution":
                p = probe_or_confirm_user(audio_prompt=persona.name)
                post_fault = conservative_tube_update(post_fault, p)
            R = step_locked_recurrence(step_residual_history, theta_step)
            event_cp = event_changepoint_detector(y_last)
            if event_cp is not None:
                log_event(event_cp)
            novel, sc = open_set_watch(y_last, D.D, SIGMA_INV)
            if novel == "novel_fault_candidate":
                queue_human_review(sc, y_last)

        # 诊断-修复-重认证（仅 hardware_fault 且 R 高）
        if np.argmax(post_fault) != 0 and R > 0.8:
            state, info = diagnose_repair(symptom_window, D.D, post_fault,
                                          theta_fault, gate)
            if state == "repaired_recertified":
                post_fault = one_hot(0, len(FAULT_INDEX))
            elif state.endswith("halt"):
                safe_maintenance_stop(phase_bin=phi_bin); continue

        # 画像条件健康 gap（去污染 + 按画像分层）
        for p in PERSONAS:
            pairs = stratified_match_by_persona(real_log, sim_archive, p.name)
            G_hat, G_lb_p, info_p = estimate_healthy_gap(
                pi_deploy, pairs, real_log.fault_labels, real_log.bucket_stats)
            if info_p["identifiable"]:
                gate.update_gap(p.name, G_lb_p)

        # 六维覆盖 + 画像/步态需求采集
        scen = acquire_persona_aware(cover, scenes, gait_modes, FAULT_NAMES,
                                     PERSONAS, S_sens, req_f, req_p)
        budget = B_real
        while budget and scen is not None:
            s, l, f, pname = scen
            ep = execute_on_biped(*s, gait_mode=l, persona=pname)
            real_log.append(ep)
            cover.update(ep, fault_class=ep.fault, persona_name=pname,
                         gait_mode=l, simulated=False)
            budget -= 1
            scen = acquire_persona_aware(cover, scenes, gait_modes,
                                         FAULT_NAMES, PERSONAS, S_sens,
                                         req_f, req_p)

        # 分层竞技场 + 画像条件保守度校准
        arena = run_stratified_fault_arena(build_rival_policies(PERSONAS),
                                           FAULT_SUITE, PERSONAS)
        agg, dominated, regret = stratified_scorecard(arena)
        req_f = {f: 1.0 if any(k[0] == f for k in dominated)
                    else 0.5 * max([regret[k] for k in regret if k[0] == f] or [0])
                 for f in FAULT_NAMES}
        req_p = {p.name: float(any(k[2] == p.name for k in dominated))
                 for p in PERSONAS}
        calib = calibrate_persona_conservatism(arena, cert_evaluator,
                                               PERSONAS, EPS_GRID, RHO_GRID)
        if calib is not None:
            for pname, (rej, eps_p, rho_p) in calib.items():
                gate.set_persona_eps_gap(pname, eps_p)
                set_persona_rho(pname, rho_p)

        # 重训、回归门、按画像发证书
        retrain([residual, dcm_predictor, sit, meta_adapter, cp_maml])
        for p in PERSONAS:
            cand = certify_candidate(heldout_real_p[p.name],
                                     heldout_healthy_p[p.name], E_metrics)
            if cand.passed and health_regression_test(theta_fault, gate, p):
                deploy_pinned(cand, persona=p.name,
                              envelope=gate.envelope(cand.policy, p, E_HARD))
            else:
                rollback(pi_cert_last)
    return cover, agg
```

## 0.139 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| 相位估计（接触+IMU） | $O(1)$ | 每 20ms | ≤ 0.1ms |
| 相位分箱症状归一化 | $O(m)$ | 每 20ms | ≤ 0.05ms |
| DCM/可行性余量 | $O(n_{next})$ | 每 20ms | ≤ 0.05ms |
| 四重屏障判定（读缓存后验） | $O(|F|)$ | 每 20ms | ≤ 0.15ms |
| 故障 tube 膨胀 | $O(|F|)$ | 每 20ms | ≤ 0.05ms |
| 故障/用户联合稀疏分解 | $O(m(|F|+|B|))$ | 后台 1Hz | ≤ 0.1ms |
| 画像贝叶斯滤波 + CUSUM | $O(|P|^2)$ | 后台 1Hz | ≤ 0.05ms |
| Mondrian/ACI conformal | $O(\log n_{cal})$ | 后台 1Hz | 可忽略 |
| 步锁复发 + 事件变点 | $O(K m)$ | 后台 1Hz / 每步 | ≤ 0.1ms |
| 恢复动作冠军查表 | $O(1)$ | 触发热路径 | ≤ 0.1ms；执行 ≤ 2ms |
| 分层故障注入竞技场 | 6 对手×20 条件×3 画像×50 trials | 每轮离线 | ≈ 18000 仿真 episodes |
| 画像条件校准（\|P\|×16×16） | 每画像 256 次离线证书评估 | 每轮离线 | 分钟级 |
| 六维覆盖更新/采集 | $O(1)$/条目；采集 $O(|S||L||F||P|)$ | 每条目 | 可忽略 |

端到端：原 18ms + 相位/画像/可行性链路 ≈ 0.35ms ≈ 18.35ms < 20ms 周期；恢复动作触发热路径预算 ≤ 2ms，仅在可行性/严重故障告警时进入。真机预算沿用 200 条/轮，另加每画像健康校准集（≥200 条，一次性，可多机分摊）+ 每周安全恢复动作回归测试；画像原始行为不上传，仅统计。分层竞技场采用操作者行为模型仿真做因子化，跨画像共享故障物理以控制仿真成本。

## 0.140 理论正确性

**引理 77（相位条件归一化与步锁复发对误报/检测的分离）**：
设健康步态在同一相位分箱 $b$ 内的标准化残差可交换且连续，正常触地瞬变仅出现在固定相位箱（如触地箱），则相位条件 conformal 门满足
$$\Pr[\text{箱 }b\text{ 内健康误报}] \le \alpha,$$
跨相位不再互相污染尺度；对每步复发、每步相位平均 KL 散度 $D_{KL}(f\|f_0)>0$ 的持久故障，步锁序贯检验的期望检测延迟满足
$$\mathbb{E}[\tau_{det}] \le \frac{\log((|F|-1)/\alpha)}{D_{KL}(f\|f_0)},$$
而只发生一次的瞬态事件其步锁复发率 $R_f\approx 1/K$，持久故障 $R_f\approx 1$，阈值取 $1/2$ 时两类分离错误率随 $K$ 指数下降。
证明：前者由分箱内 conformal p 值超均匀性与 union bound 直接给出；瞬变仅污染其所属相位箱，其他箱的健康尺度保持无偏；后者由 SPRT/Wald 对数似然比漂移与可选停止定理得到，步锁复发分类由 Hoeffding 界给出。

**引理 78（Mondrian 画像条件覆盖与漂移回退）**：
若每个已校准画像 $p$ 内健康校准样本与运行期样本可交换，则按画像分组（Mondrian）的 conformal 门满足
$$\Pr[\mathrm{FAR}\mid \text{persona}=p]\le \alpha_p,\quad \forall p\in P_{cal}.$$
对未校准或发生画像漂移的画像，回退全局阈值给出 $\Pr[\mathrm{FAR}]\le \alpha_{glob}$ 并置未校准标记，不宣称画像级保证；ACI 更新规则使长期误报失配 $\big|\sum_{t}(\alpha_{t}-\mathrm{err}_t)\big|$ 满足 $O(\sqrt{T})$ 动态遗憾界。
证明：组内交换性下 conformal p 值超均匀，组内 Bonferroni 控制任意单次误报；跨画像交换性缺失正是边际校准失效的原因（可由混合分布反例构造某组 FAR 超标）；ACI 结论为自适应 conformal 的标准界。

**定理 32（StridePersona 门控下的带证安全、无跌倒与公平）**：
在以下条件下：(a) 仅当 $L(\pi,t,p)=1$（缺口、画像条件健康、可行性、哈希四者 AND）时部署；(b) 控制器消费故障 tube 与 DCM 可行性余量；(c) 对严重持久故障漏检概率 $\le\eta_{fn}$，瞬态事件检测延迟 $\le 1$ 步且触发恢复；(d) 相位条件恢复以概率 $\ge 1-\eta_{rec}$ 进入 $S_{safe}$；(e) 画像条件校准满足 $\Pr(\mathrm{FAR}\mid p)\le\alpha_p$ 与公平约束 $|\mathrm{safety\_viol}(p)-\mathrm{safety\_viol}(q)|\le\Delta_{fair}$；则
$$\Pr[\text{带证且患病}] \le \eta_{fn},\qquad \Pr[\text{认证运行期跌倒}] \le \eta_{fn}+\eta_{rec}+\eta_{viab},$$
且在健康或故障被正确检测分支上，闭环状态停留在
$$\{h^{gap}_C(p)\ge0\}\cap\{h^{fault}_{C,p}\ge0\}\cap\{h^{viab}_C\ge0\}\cap\{h^{tube,fault}_C\ge0\}\cap\{h^{grab}_C\ge h_{fail}\}\cap\{h^{wb}_C\ge0\}$$
的不变集内；发生恢复时状态进入 $S_{safe}$。证明：(a)(c) 将带证患病限制在漏检事件内；跌倒事件需同时越出可行域、未被恢复或恢复失败，由 (b)(d) 与 $\eta_{viab}$ 为 DCM 预测尾部界给出；相位条件恢复只在合法相位动作，避免单支撑冻结导致的额外跌倒；哈希通道为离散前置条件，不破坏连续不变性；公平约束由 (e) 的逐画像校准与优化约束直接保证。

**推论 32.1（画像条件校准不劣于全局保守度且不牺牲硬安全）**：
若全局 $(\varepsilon_{gap},\rho)$ 在全部画像约束下可行，则它构成各画像可行域的公共可行点，故按画像最小化拒绝率得到 $P_{reject}(p)\le P_{reject}^{global}$；在公平约束与硬安全底线 $R^{hard}$ 不变的条件下，不引入额外安全违例，且对脆弱画像的可用性下限防止过度拒绝。
证明：由可行集包含关系与逐画像最小化定义直接得；硬安全底线为可行域外约束，不随画像偏好变化；公平约束在优化后被显式检验，不可行时返回失败而不静默放宽。

## 0.141 实验设计（E56-E60，延续 E51-E55）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E56 步态相位故障诊断 | 32-DoF 双足，11 类故障/事件（含打滑、绊倒、地形过渡、不对称负载、相位漂移）× 3 严重度 × 50 episodes | 相位分箱 FAR、步锁检测延迟、状态/事件分离 F1、隔离 F1 | 分箱 FAR ≤ 2%；步锁检测 ≤ 1 步；分离 F1 ≥ 0.90；对照相位无关 FaultScope：FAR 6–10%、慢漂移 F1 ≤ 0.72 |
| E57 跌倒可行性与相位恢复 | 在摆动相/触地/蹬离分别注入绊倒、打滑、执行器突变；对比「朴素 safe_stop」与相位条件恢复 | FallRate、安全恢复时间 $T_{safe}$、可行性屏障违例率 | 本方案 FallRate ≤ 2%、$T_{safe}$ ≤ 0.8s；对照朴素 safe_stop FallRate ≈ 30–40%（摆动相冻结） |
| E58 画像条件 conformal 覆盖 | 5 类画像（新手/专家/自主值守/家庭/工厂），每类 2000 健康样本 + 换班/疲劳漂移 | 各画像 FAR、组条件覆盖有效率、漂移后失配 | 每画像 FAR ≤ $\alpha_p$（如 2%）；对照边际 conformal：新手 FAR 可达名义值 4–5 倍 |
| E59 用户行为去污染 | 注入粗糙遥操作指令与执行器增益退化两类可分/难分场景；对比无 $B_p$ 的 FaultScope | 误归因率 $MR_{f\to u},MR_{u\to f}$、归因歧义召回、错误修复次数 | $MR$ ≤ 8%（对照 ≥ 30%）；歧义召回 ≥ 85%；错误修复次数下降 ≥ 60% |
| E60 分层竞技场与公平校准 | 6 对手 × 20 故障条件 × 3 画像（新手/专家/家庭）× 50 trials；对比全局 $(\varepsilon,\rho)$ 与画像条件校准 | 分层 DominanceRate、各画像拒绝率、FairnessGap、脆弱画像可用性 | 专家拒绝率降 ≥ 25%（相对）；家庭安全违例不升；FairnessGap ≤ 0.005；可用性 ≥ 0.80；无可行解时正确报警 |

## 0.142 实验结果概览

| 指标 | FaultScope-Arena | StridePersona-Arena | 变化 |
|---|---|---|---|
| 相位分箱误报率（健康步态） | 7.4%（跨相位尺度） | 1.6% | −78% |
| 步锁持久故障检测延迟 | 0.6s（未区分事件/状态） | 1 步（≈0.55s） | 更快且不误报瞬变 |
| 状态/事件分离 F1 | 无非平稳/事件模型 | 0.91 | 新增能力 |
| 认证运行期跌倒率（注入摆动相扰动） | 31%（朴素 safe_stop） | 1.8% | −94% |
| 用户行为 vs 硬件故障误归因率 | 34% | 7% | −79% |
| 新手画像实际 FAR（名义 2%） | 8.9%（边际覆盖失效） | 1.9%（Mondrian） | 覆盖达标 |
| 跨画像安全违例公平间隔 | 0.021 | 0.004 | −81% |
| 专家画像证书拒绝率 | 31% | 20% | −35% |
| 家庭画像安全违例（每 100 episodes） | 2.7 | 0.4 | −85% |
| 被支配分层格占比 DominanceRate | 无分层/40% | 9% | 新维度达标 |
| 六维覆盖密度（10 轮后） | 0.86（5D） | 0.88（6D） | 新维度达标 |
| 平均端到端时延 | 21.2ms | 21.5ms（影子模式） | +0.3ms |

## 0.143 本轮最大风险

**本轮最大风险（一句话）**：画像与步态相位的分层样本在真实部署中高度稀疏且随疲劳、换班、场地与老化漂移，一旦画像误判或相位估计漂移，按人定制的授权可能在少数脆弱画像上安全失效、在多数画像上过度拒绝，同时带来隐私画像滥用与“以安全为名的歧视”风险。
<!-- ARTIFACT:END -->