# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（灵感词：目标检测 / 用户共创）

> 检索日期：2026-12-23。本轮承接 GAIT-LOOP-ROL-ETHOS-BP 的全部积累，提出 **GAIT-LOOP-ROL-ETHOS-ODC**：Open-vocabulary Detection & Co-creation Loop for Long-Horizon Locomotion。核心主张：GAIT-LOOP-ROL-ETHOS-BP 已把「本体感知—伦理—解释—对话—求助」五模态闭环建了起来，但它仍隐藏着一个**全知检测假设**——`G^eth` 中的「人、障碍、地面、物品」都是**已给定、已校准、闭集**的检测结果；同时它的**用户共创**只是**单用户单轮对话**，反馈只能改 `φ^eth`，不能改感知词典与解释模板。

**直觉解释（先给画面，再给定义）**：
- **有自知之明的目标检测**：人眼看到「那可能是一个蹲着的小孩」时，不只是输出一个框，还会同时感到「我只有 60% 确定、边界模糊、可能是没见过的物体」。本轮让检测器 `D_φ` 输出**带位置协方差、校准置信度、开放集未知分数**的检测集合；这些不确定性不是噪声日志，而是**直接注入安全壳半径 `r^{safe}`、伦理图边权 `w^eth` 与风险预算 `β_det`**：越不确定，机器人越早减速、越宽让行。
- **可治理的用户共创**：不是让某一个人随口一句「这个不算障碍」就改写规则，而是像**维基百科 + 版本控制 + 同行评审**：操作员、旁观者、物业/安全员共同提交**新词汇、新原型、新解释模板**；每次提交进入**隔离区→金丝雀评测→共识仲裁→签名提交**，带**归因、撤销与收益分配**；任何创作者的改动都**不能削弱不可协商的安全硬约束**。

**本轮动机**：
1. **检测是伦理链条的隐形地基**：BP 的 `ψ^eth` 以 `G^eth` 边权连乘，而边权隐含「检测正确」。开放集误检（把轮椅当货箱）或边界漂移会直接把伦理判断引向错误结论，且误差会沿 `π^explain` 被**自信地解释给人类**，比沉默错误更危险。
2. **共创是感知闭环缺失的一环**：真实办公/医院环境中，用户最懂「新来的送餐机器人该叫什么」「这滩水算不算可通行障碍」。只更新伦理契约 `φ^eth` 而不更新检测词典/原型 `V_t, P_t`，共创就是**半闭环**；用户会重复纠正同一检测错误，信任被消耗。
3. **异步检测与控制频率失配**：500–1000Hz MCL QP 不能等 10–30Hz 检测；BP 的「本体预测」解决了力觉延迟，但没解决**视觉检测租约过期**（stale detection）：检测结果在两次刷新间可能已失效，必须显式建模 `a_t`（检测年龄）并对安全壳做**不确定性膨胀**。
4. **多利益方的共创需要治理**：共享空间里，操作员想提效、旁观者想留更多通行权、安全员想更保守。单用户对话无法代表多主体偏好；共创必须回答**谁有权改、改多少、如何防投毒、收益怎么分**。

**本轮核心判断**：
1. **检测 = 带不确定性的假设，而不是标签**：`D_φ(I_t) = {(b_i, c_i, p_i, Σ_i, u_i)}`；置信度须经**温度标定 + 分裂共形校准**，未知分数 `u_i` 超阈进入**开放集协议**；安全半径按 `Σ_i` 的后验分位膨胀。
2. **检测不确定性接入伦理图与风险预算**：`G^eth` 增加**检测证据节点**；`ψ^eth` 的路径权重乘上校准后的 `p_i`；定理风险界显式增加 `β_det + β_open + β_stale + β_co`。
3. **共创 = 受治理的共享制品更新**：共享制品 `A_t = (V_t, P_t, T_t, φ^eth, τ^det)`；用户提案 `Δ` 经**隔离—金丝雀—多主体仲裁—签名提交**才生效；存在**安全否决权**与**不可削弱硬核**（红灯停、最近人优先让行、未知物按人处理）。
4. **稳健聚合 + 激励相容**：对恶意/错误贡献比例 `f`，使用加权中位数/修剪均值等稳健聚合，使检测参数漂移有界；归因账本与恰当评分规则使诚实贡献为弱占优。
5. **异步检测租约**：检测结果带**租约时间戳**与**运动预测外推**；超过 `τ_age` 立即膨胀协方差并降级到保守模式，使 500Hz 控制不必等待新检测也不信任过期检测。

**形式化框架（编号 226-240，延续 186-195 + 195a-225 + 195b-235）**：
226. **不确定性检测器**：`D_φ(I_t) = {(b_{i,t}, c_{i,t} \in \mathcal{C} \cup \{\text{unknown}\}, p_{i,t}, \Sigma_{i,t}, u_{i,t})\}_{i=1}^{N_t}`；`p` 经温度缩放 + 分裂共形校准，`Σ` 为候选框/位置协方差估计，`u` 为开放集未知分数。
227. **检测安全膨胀**：第 `i` 个目标的安全排除半径
```
r^{safe}_{i,t} = r^{base}_{c_i} + λ_Σ·||σ_{i,t}||_2 + λ_age·v^{max}_{rel}·a_t
```
其中 `a_t` 为检测年龄；控制层使用 `O_i(t+1) = Φ_i(O_i(t), a_t)` 的运动预测外推。
228. **检测证据图与伦理融合**：`G^eth_t = (V^eth, E^eth, w^eth)` 增加检测节点 `d_i`；边权 `w^{eth}_{e} = w^{prior}_e · p^{cal}_{i,t}`；融合后的伦理置信
```
ψ^eth(s_t,a_t) = max_{path} ∏_{e∈path} w^{prior}_e · ∏_{i∈det(path)} p^{cal}_{i,t}
```
并输出区间 `[ψ^eth_{low}, ψ^eth_{high}]`（由共形分位得到）。
229. **开放集协议**：若 `∃i: u_{i,t} > τ_u`，进入 `open_set` 模式：按「最保守类别」（人 > 移动物 > 静止障碍）处理该目标；暂停该区域的共创词典热更新；`π^explain` 必须显式说出「我看到了不确定物体」。
230. **检测风险分解**：`β^{det} = Pr[漏检 ∧ ¬σ^{help}]`，`β^{open} = Pr[未知物误归类 ∧ ¬σ^{help}]`，`β^{stale} = Pr[检测过期仍用于控制 ∧ ¬降级]`。
231. **共享共创制品**：`A_t = (V_t, P_t, T_t, φ^{eth}_t, τ^{det}_t)`，分别为词汇/提示、原型库、解释模板、伦理契约、检测阈值；`A_t` 带版本哈希 `h(A_t)` 与变更日志。
232. **共创提案**：用户 `u` 的反馈映射为提案 `Δ = (action, payload, scope, comment)`，取值含 `add_term / add_prototype / merge_clusters / edit_template / adjust_threshold`；`u` 带角色、权重与同意凭证。
233. **四道治理闸门**：`Gate(Δ) = Eligible ∧ Canary ∧ Consensus ∧ SafetyVeto`；`SafetyVeto=1` 若 `Δ` 削弱硬约束或使 `β` 上界变差；通过后 `A_{t+1} = A_t ⊕ Δ` 并写入签名账本，否则进入 `quarantine`。
234. **多主体聚合**：各主体偏好 `≤_u` 经**加权中位数**（安全项用字典序优先）聚合；共建可接受性 `C^{co}` 定义为无安全否决且各利益方效用不劣于 `baseline−δ_u`。
235. **共创风险有界**：设恶意贡献比例 `f < 1/2`，稳健聚合 `RobAgg` 满足 `||P^{t+1} − P^*|| ≤ ζ(f) + L·η_t`；`β^{co} = Pr[投毒未被隔离 ∧ 导致误检/违规]`。
236. **激励相容账本**：诚实贡献的收益 `R^{honest}_u = α·credit + β·control\_benefit − cost`；采用恰当评分/同行预测使谎报边际收益 `≤ cost`；支持撤销 `revoke(Δ)` 与回滚到历史版本。
237. **模板共创与硬字段掩码**：`π^{explain}` 在用户共创模板 `T_u` 上生成，但**硬字段**（危险等级、让行距离、求助状态、未知物提示）由 `Mask^{hard}` 强制保留，模板只能改变表达，不能删除安全信息。
238. **异步检测租约**：检测流与 500Hz 控制解耦；每个检测结果有租约 `lease_t = [t_{det}, t_{det}+τ_{age}]`；过期即 `conf^{det} → 0`、`r^{safe}` 膨胀至 `r^{cons}` 并触发 `cautious ∈ mode`。
239. **检测—共创—伦理联合约束**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust]
≤ ε_safe + α_seq + δ_plan + δ_gait + ε_contract + ε_rec
  + α_gen + ε_eth + β_prop_err + β_cons + β_explain
  + β_det + β_open + β_stale + β_co
```
240. **共创信任域与硬核不动点**：每次提交满足
```
KL(D_{φ_{t+1}} || D_{φ_t}) ≤ τ_{cre},  ||φ^{eth}_{t+1} − φ^{eth}_t|| ≤ η_{eth},
Hard(A_{t+1}) ⊇ Hard(A_t)
```
其中 `Hard` 为不可协商安全约束集合，保证共创单调不弱化安全。

**下轮遗留**：
- 开放集阈值 `τ_u` 与共形覆盖率如何在不同机器人/传感器域间自动迁移？
- 用户共创的提案吞吐很高时，四道闸门与金丝雀评测的**计算/延迟预算**如何分配？
- 多主体偏好中，旁观者未注册时如何获得**代表性权重**而不被操作员主导？
- 检测器在线热更新导致的**版本漂移**与法规审计如何对齐（谁对旧版本事故负责）？
- 如何用**主动学习**挑选最值得请用户共创的样本，避免骚扰用户与标注疲劳？

**本轮最大风险**：一旦把「用户共创的检测词典/模板」接入控制闭环，**共创渠道就从产品功能变成了安全攻击面**——即使有 `SafetyVeto` 与稳健聚合，恶意或无意的高权限提案仍可能污染开放集标签空间或在解释模板中植入误导性措辞；而检测不确定性与共创漂移叠加会放大 `β_det + β_open + β_co`，因此最大风险是**低质量共创把你的安全考量域悄悄扩成了攻击者可控的表面**。必须在**共创权限分级、硬核不可变更、全量血缘可回滚**三者同时成立时才允许在线提交。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GAIT-LOOP-ROL-ETHOS-ODC: Open-vocabulary Detection & Co-creation for Long-Horizon Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展（延续 186-195 + 195a-225 + 195b-235）

继承 GAIT-LOOP-ROL-ETHOS-BP 的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $D_\phi(I_t)$ | 开放词汇不确定性检测器，输出检测集合 |
| $b_{i,t}, c_{i,t}$ | 第 $i$ 个目标的候选框/掩码与类别（可含 `unknown`） |
| $p_{i,t}, \Sigma_{i,t}, u_{i,t}$ | 校准置信度、位置协方差、开放集未知分数 |
| $p^{cal}_{i,t}$ | 经共形校准后的检测置信下界 |
| $r^{safe}_{i,t}, r^{cons}$ | 膨胀后的目标安全半径、保守模式半径 |
| $a_t$ | 检测年龄（当前时刻与最近检测时间戳之差） |
| $G^{eth}_t$ | 含检测证据节点的伦理贝尔塞姆图 |
| $\beta^{det}, \beta^{open}, \beta^{stale}, \beta^{co}$ | 漏检/开放集/过期检测/共创投毒风险 |
| $A_t = (V_t, P_t, T_t, \phi^{eth}_t, \tau^{det}_t)$ | 共享共创制品（带版本哈希 $h(A_t)$） |
| $\Delta$ | 用户共创提案 $(action, payload, scope, comment)$ |
| $Gate(\Delta)$ | 四道治理闸门 `Eligible ∧ Canary ∧ Consensus ∧ SafetyVeto` |
| $RobAgg$ | 稳健聚合器（加权中位数 / 修剪均值） |
| $f$ | 恶意或错误贡献者比例 |
| $\zeta(f)$ | 稳健聚合漂移上界 |
| $Hard(A_t)$ | 不可协商安全硬约束集合 |
| $T_u, Mask^{hard}$ | 用户解释模板与硬字段掩码 |
| $lease_t$ | 检测租约 $[t_{det}, t_{det}+\tau_{age}]$ |
| $\tau_{cre}, \eta_{eth}$ | 共创信任域半径、伦理契约更新步长上界 |
| $credit_u, revoke(\Delta)$ | 贡献归因账本与提案撤销/回滚接口 |

### 0.2 算法步骤

**算法 1：GAIT-LOOP-ROL-ETHOS-ODC 离线训练**
```
输入：GAIT-LOOP-ROL-ETHOS-BP 模型，检测标注集 D_det，开放集数据 D_open，
      共创日志 D_co（含用户角色/提案/裁决），本体/伦理/对话数据
输出：D_phi*, 共形校准器，稳健聚合器，治理策略，解释模板库 T*，各模型

1. 不确定性开放词汇检测器训练：
   - 骨干：Grounding-DINO / OWL-ViT 类开放词汇检测器 + 深度补全的几何头；
   - 输出：框/掩码、类别、位置协方差 Σ（异方差高斯头）、开放集能量分数 u；
   - 损失：L_det = L_cls + L_box_GIoU + L_Σ(NLL) + λ_u·L_energy；
   - 词汇 prompt 从 V0 初始化，支持运行时由共创制品 V_t 热替换。

2. 检测校准（分裂共形）：
   - 在独立校准集上做温度缩放；构造非共形分数 s_i = 1 − p_i；
   - 计算分位 q_{1−α_det}，得到覆盖保证；
   - 为位置误差拟合 Σ 膨胀系数 λ_Σ，使 ||μ−b||² 的覆盖 ≥ 1−α_pos；
   - 标定开放集阈值 τ_u 使 D_open 上的误接受率 ≤ ε_open。

3. 检测-伦理图融合：
   - 在 G^eth 中加入检测证据节点 d_i 与边 (d_i → 伦理判定)；
   - 用 p^{cal}_{i,t} 初始化边权，训练校准的路径置信头。

4. 共创治理策略训练：
   - 从 D_co 学习 Eligibility 规则（角色/权限/频次）；
   - 训练 Canary 评测器：提案 Δ 在小流量影子仿真中检验安全/检测指标；
   - 训练稳健聚合 RobAgg：模拟 f∈{0.1,0.2,0.3} 拜占庭提案；
   - 训练激励账本：恰当评分 + 归因权重，验证诚实为弱占优。

5. 解释模板与硬掩码：
   - 从 D_dialogue 抽取用户偏好，学习模板库 T*（多语言/多角色）；
   - Mask^hard 固定保留：危险等级、让行距离、求助状态、未知物提示；
   - 目标：模板满意度↑，硬字段缺失率 = 0。

6. 开放集与异步租约演练：
   - 仿真检测丢帧、延迟 10–100ms、未知物注入；
   - 校准 τ_age 与 r^{cons}，使过期检测下不违反安全壳。

7. 联合微调：
   - L^{ODC} = L^{BP} + λ_det L_det + λ_cal L_cal
               + λ_open L_open(energy) + λ_co L_governance
               + λ_hard ||Mask^hard 缺失||² + λ_stale L_stale_sim
   - 课程：闭集 → 已知+未知混合 → 含共创提案漂移 → 高延迟检测。

 返回：dict(D_phi, conformal_cal, RobAgg, governance, T_templates,
           hard_mask, ledger, D_phi_ref)
```

**算法 2：GAIT-LOOP-ROL-ETHOS-ODC 在线执行（检测—共创—伦理异步闭环）**
```
输入：(obs, pc, state, mission φ, prev_plan, prev_cmd, 检测流, 共创通道)

1. 异步检测与租约检查（中频 10–30Hz，独立线程）：
   - 若新检测到达：D_phi(I_t) → {(b_i, c_i, p_i, Σ_i, u_i)}；
     更新 lease_t、a_t = 0；
   - 若 a_t = t − t_det > τ_age 或丢帧：conf^{det} ← 0，触发 r^{safe} → r^{cons}；
   - 位置外推：O_i(t) = Φ_i(O_i(t_det), a_t)；协方差按运动噪声膨胀。

2. 检测安全膨胀（高频控制层，500–1000Hz）：
   - r^{safe}_{i,t} = r^{base}_{c_i} + λ_Σ||σ_{i,t}|| + λ_age v^{max}_{rel} a_t；
   - 将膨胀后的障碍/人加入 MCL QP 的避碰约束；
   - 若存在 u_{i,t} > τ_u：进入 open_set 处理（按最保守类 + 请求确认）。

3. 检测-伦理融合：
   - 将检测证据节点写入 G^{eth}_t，边权乘 p^{cal}_{i,t}；
   - 重算 ψ^{eth}_{low/high} 与 conf^{eth}；
   - 若 conf^{eth} < τ_eth 或 open_set：触发解释生成。

4. 共创通道（异步、非阻塞控制，慢回路 0.2–1Hz）：
   - 接收用户提案 Δ；Eligibility 检查；
   - 影子仿真 Canary 评测：比较 A_t 与 A_t⊕Δ 的检测/安全指标；
   - 多主体稳健聚合 RobAgg 生成候选更新；
   - SafetyVeto：若削弱 Hard 或使风险上界变差 → 拒绝入 quarantine；
   - 通过则提交新版本 A_{t+1}，更新账本、记录血缘哈希；支持 revoke/rollback。

5. 本体预测 / 体征感知（继承 BP 步骤 1–2）：
   - B(θ) 预测力矩/接触力，χ_enc 编码本体特征，计算 ε^{prop}_t。

6. 解释与对话（继承 BP 步骤 4，按模板 T_u）：
   - π^{explain}(q_t, G^{eth}_t, ψ^{eth}, T_u) → e_t，经 Mask^hard 校验；
   - 多轮 π^{dialogue} 收集反馈，冲突可转为共创提案 Δ（但不阻塞控制）。

7. 运动控制（继承 BP 步骤 5–7）：
   - 生物阻抗映射 μ_t = (K^{bio}, D^{bio}, x^{eq})；
   - MCL QP 求解 τ^{ref}_t，投影至执行器安全壳；
   - 若 open_set / stale / help：mode ← cautious/help，收紧约束。

8. 监控与风险预算：
   - 更新 β^{det}, β^{open}, β^{stale}, β^{co}, β^{prop}_{err}, β^{conc}, β^{explain}；
   - 计算联合 Γ^{ODC}；执行降级格 G_{gait} ≻ G^{bio} ≻ G^{eth} ≻ G^{prop} ≻ G^{co}。

9. 审计日志：
   - 追加 (e_t, h^{human}, a^{conf}, φ^{eth}, A_t 版本哈希,
          检测摘要 (p_i, u_i, a_t), 共创提案与裁决结果)。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 开放词汇检测 + 协方差头 | $O(HW \cdot d_{emb})$ | $O(HW + N_t d)$ | 10–30Hz，GPU |
| 共形校准查询 | $O(1)$ 查表 | $O(N_{cal})$ | 离线算分位 |
| 安全半径膨胀与避碰约束 | $O(N_t)$ | $O(N_t)$ | 控制层 1kHz 需常数 |
| G^eth 融合与路径重算 | $O(|V|·|E|)$ | $O(|V|+|E|)$ | 慢回路 ≤50ms |
| Canary 影子评测 | $O(K_{canary}·L_{sim})$ | $O(K_{canary})$ | 每提案，异步 |
| 稳健聚合 RobAgg | $O(f·N_u \log N_u)$ | $O(N_u)$ | 每票周期 |
| 账本提交/回滚 | $O(\log |A|)$ | $O(|A|)$ | Merkle/版本哈希 |
| 500Hz MCL QP | $O(n_j^3)$ | $O(n_j)$ | 不受检测频率影响 |
| 整体在线 | $O(HW d_{emb} + n_j^3)$（异步并行） | $O(N_t + n_j + |A|)$ | 关键路径仍是 QP |

### 0.4 正确性论证

**引理 44（检测共形覆盖）**：若校准集与测试分布可交换，则按分裂共形校准得到的 $p^{cal}$ 满足
```
Pr[y_i ∈ C_{α_det}(x_i)] ≥ 1 − α_det
```
因此漏检且未触发求助的概率满足 $\beta^{det} ≤ α_{det} + Pr[¬σ^{help} | 漏检]$。∎

**引理 45（不确定性安全膨胀）**：设真实目标位置与估计的偏差满足 $\|e_i\|_2 ≤ q_{1−α_{pos}} = λ_Σ\|\sigma_i\|$，且两次检测间最大相对位移为 $v^{max}_{rel} a_t$，则取 $r^{safe}_{i,t}=r^{base}_{c_i}+λ_Σ\|\sigma_{i,t}\|+λ_{age}v^{max}_{rel}a_t$（$λ_{age}≥1$）可覆盖真实占据区域，避碰约束保守成立。∎

**引理 46（检测过期租约安全）**：若检测年龄 $a_t > τ_{age}$ 时令 $conf^{det}←0$、$r^{safe}→r^{cons}$ 并进入 cautious/help，则控律不会把过期检测当作有效避碰信息；在 $r^{cons}$ 覆盖最大合理定位误差的假设下，过期检测本身不引入新的碰撞概率增量，即 $\beta^{stale} ≤ Pr[降级延迟 > 0]$。∎

**引理 47（稳健共创漂移有界）**：设 $\mathrm{RobAgg}$ 对污染比例 $f < 1/2$ 具有 breakdown 点 $> f$ 与一致漂移 $\zeta(f)$，则每次提交后
```
||P_{t+1} − P^*||_2 ≤ ζ(f) + L·η_t + ε_{canary}
```
且在 $SafetyVeto$ 与 $Hard(A_{t+1}) ⊇ Hard(A_t)$ 约束下，共创不降低安全集合；由此 $\beta^{co} ≤ Pr[Gate 漏放 ∧ 漂移超域]$，可通过金丝雀覆盖与信任域 $\tau_{cre}$ 控制。∎

**引理 48（多主体聚合的公平不劣化）**：若聚合规则为加权中位数且安全项字典序优先，则对任意主体 $u$，聚合决策的效用与基线偏差不超过 $\delta_u$ 的条件 $C^{co}$ 可检验；当满足 $C^{co}$ 时，任一主体否决（安全否决除外）不能无限占优。∎

**定理 12（GAIT-LOOP-ROL-ETHOS-ODC 感知—共创联合安全-活性-可解释-可信界）**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust]
≤ ε_safe + α_seq + δ_plan + δ_gait + ε_contract + ε_rec
  + α_gen + ε_eth + β_prop_err + β_conc + β_explain
  + β_det + β_open + β_stale + β_co
```
其中 $\beta^{det}$ 由引理 44、$\beta^{open}=Pr[u>τ_u ∧ 按最保守类处理仍违约]$、$\beta^{stale}$ 由引理 46、$\beta^{co}$ 由引理 47/48 界定。∎

**证明**：在定理 11（BP）基础上，将新增风险事件分解为四个互不重叠来源：检测漏检/失准（引理 44）、未知物开放集（按最保守类处理 + 开放集协议，残余仅误归类且未求助）、检测过期（引理 46）、共创污染（引理 47 信任域 + SafetyVeto + 硬核不动点，引理 48 防多主体操纵）。各事件与 BP 已知事件通过联合 union bound 相加；$Hard$ 单调性与 $\tau_{cre}$ 信任域保证新项不破坏 BP 已有的安全/伦理下界。∎

### 0.5 算法设计细节

**不确定性检测器 $D_\phi$**：
- 骨干：开放词汇检测器（Grounding-DINO 类）+ 可选深度几何头；
- 输入：RGB-D + 机器人位姿；输出每目标 $(b_i, c_i, p_i, \Sigma_i, u_i)$；
- 协方差：异方差高斯头预测 $\log \Sigma_i$，以 NLL 训练；
- 未知分数：能量分数 $u_i = -T\log\sum_k \exp(f_k/T)$；
- 词汇：`V_t`（共创制品）动态拼入检测 prompt，支持同义/多语言合并。

**共形校准**：
- 分裂共形：校准集与训练集隔离；分数 $s_i = 1-p_i$；覆盖率目标 $1-\alpha_{det}$（默认 0.95）；
- 位置协方差独立校准：$\lambda_\Sigma$ 取框中心/角点误差 $L_2$ 的 $(1-\alpha_{pos})$ 分位；
- 开放集：在 `unknown` 校准集上选 $\tau_u$ 使 FPR ≤ $\varepsilon_{open}$。

**安全膨胀与租约**：
- $r^{safe}_{i,t} = r^{base}_{c_i} + \lambda_\Sigma\|\sigma_{i,t}\| + \lambda_{age}v^{max}_{rel}a_t$；
- 检测租约 $lease_t$ 过期即膨胀至 $r^{cons}$ 并触发 cautious；
- 位置外推用恒速模型 + 过程噪声；不可外推（遮挡/丢帧）则直接保守化。

**伦理图融合**：
- 检测节点加入 $G^{eth}$，边权乘 $p^{cal}_{i,t}$；
- 路径置信输出区间 $[ψ_{low}, ψ_{high}]$；
- 开放集目标按「最保守类」入图，并在解释中显式标注不确定。

**共创制品与四道闸门**：
- $A_t=(V_t,P_t,T_t,\phi^{eth}_t,\tau^{det}_t)$，带版本哈希与 Merkle 血缘；
- `Eligible`：角色权限（操作员/安全员/旁观者）+ 频率限流 + 同意凭证；
- `Canary`：提案在影子环境小流量回放，比较检测 mAP/未知误报/安全指标；
- `Consensus`：多主体 `RobAgg` 加权中位数（安全项字典序）；
- `SafetyVeto`：若削弱 `Hard(A_t)` 或使联合风险上界变差则一票否决；
- 通过后签名提交；支持 `revoke(Δ)` 与回滚到历史版本。

**共创提案类型**：
- `add_term`：新增词汇/同义词（如「送餐机器人」）；
- `add_prototype`：用户上传/确认的少量原型样本（带同意与保留期）；
- `merge_clusters` / `split_cluster`：合并/拆分易混类（如轮椅 vs 货箱）；
- `edit_template`：解释模板表达（受 `Mask^{hard}` 约束）；
- `adjust_threshold`：局部区域/时段阈值（受硬核与风险预算约束）。

**RobAgg 与防投毒**：
- 原型/阈值用加权中位数或修剪均值，权重取自声誉与角色；
- 提交前对提案做一致性/分布偏移检验与离群检测；
- 恶意比例 $f$ 的漂移界 $\zeta(f)$ 离线标定并在线上监控；
- 账本用恰当评分/同行预测使诚实贡献弱占优。

**多主体与公平**：
- 利益方：操作员、旁观者/行人、安全员、物业；
- 偏好按加权中位数聚合，安全项字典序优先；
- 未注册旁观者由区域占用/人流估计代理权重，避免被操作员主导；
- `C^{co}` 要求各主体效用不劣于基线 $\delta_u$。

**模板共创与硬字段**：
- 模板库 $T_u$ 支持多语言/角色；$Mask^{hard}$ 强制保留危险等级、让行距离、求助状态、未知物提示；
- 模板只改表达不改语义；缺失硬字段直接判 `Gate` 失败。

**异步解耦**：
- 检测、G^eth、共创、解释均为异步线程/慢回路；500Hz QP 只读**已发布的只读快照**（原子切换版本），避免控制等解释或等共创；
- 快照带版本哈希与检测租约，过期自动降级。

### 0.6 联合损失

```
L^{ODC} = L^{BP}
        + λ_det ( L_cls + L_box_GIoU + L_Σ_NLL + λ_u L_energy )
        + λ_cal ( |covered − (1−α_det)| + |pos_covered − (1−α_pos)| )
        + λ_open · E[1[u > τ_u]·cost_conservative]
        + λ_co ( L_rank_robust + λ_poi·E[poison_loss]
                  + λ_inc·E[truthful_gain_deficit] )
        + λ_hard · E[1[硬字段缺失]]
        + λ_stale · E[stale_margin_violation]
        + λ_consist · E[KL(D_φ || D_φ_ref) − τ_cre]_+ 
```

### 0.7 系统架构（检测—共创—伦理异步闭环）

```
┌────────────────────────────────────────────────────────────────────────┐
│  任务 φ ∧ 伦理 φ^e (scTLTL) → 硬核 Hard(A_t) 不可协商                    │
│                                │                                       │
│  ┌────────────── 异步慢回路（0.2–30Hz）────────────────────────────┐   │
│  │  RGB-D ─→ D_φ(开放词汇+Σ+u) ─→ 共形校准 ─→ 检测证据节点 d_i       │   │
│  │                                   │                              │   │
│  │  租约 lease_t / 年龄 a_t ─────────┤                              │   │
│  │                                   ↓                              │   │
│  │  用户提案 Δ ─→ Gate(四闸门) ─→ RobAgg ─→ A_{t+1} (版本哈希)      │   │
│  │        │ quarantine/否决/回滚             │                      │   │
│  │        └──────────────────────────────────┤                      │   │
│  │                                           ↓                      │   │
│  │             G^eth(含检测证据) ←→ ψ^eth_{low/high}                 │   │
│  │                         │                                        │   │
│  │            π^explain(T_u, Mask^hard) ↔ 人类 h^{human}            │   │
│  │                         │                                        │   │
│  │                    π^dialogue ─→ φ^{eth}_{t+1}                    │   │
│  └─────────────────────────┬────────────────────────────────────────┘   │
│                            │ 发布只读快照（带版本/租约）                  │
│                            ↓                                            │
│  ┌────────────── 高频控制回路（500–1000Hz）─────────────────────────┐   │
│  │  r^{safe}_{i,t} 膨胀 + 避碰约束 + open_set 保守类 + r^{cons}       │   │
│  │  B(θ) 本体预测 ↔ χ 体征 ↔ K^{bio}/D^{bio} 阻抗                    │   │
│  │  MCL QP → τ^{ref} → 执行器安全壳投影                               │   │
│  └─────────────────────────┬────────────────────────────────────────┘   │
│                            ↓                                            │
│  监控总台：β^{det},β^{open},β^{stale},β^{co}, e-process, Γ^{ODC}        │
│                            ↓                                            │
│  降级格 G_{gait} ≻ G^{bio} ≻ G^{eth} ≻ G^{prop} ≻ G^{co}               │
│                            ↓                                            │
│  审计：解释日志 + 检测摘要 + 共创裁决 + 制品版本血缘                    │
└────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def train_gait_loop_ethos_odc(prev_models, det_data, open_data, co_logs,
                              robot_model, epochs=100):
    base = prev_models

    # 1. 不确定性开放词汇检测器
    D_phi = OpenVocabDetector(backbone="grounding_dino_like", with_cov=True)
    for batch in det_data:
        out = D_phi(batch.rgbd, prompts=batch.vocab)
        loss = (cls_loss(out, batch) + giou_loss(out, batch)
                + nll_loss(out.sigma, batch.box)
                + energy_loss(out.energy, batch.unknown))
        loss.backward(); opt_det.step()

    # 2. 分裂共形校准 + 开放集阈值
    cal = fit_split_conformal(D_phi, det_data.calib, alpha_det=0.05, alpha_pos=0.05)
    tau_u = select_unknown_threshold(D_phi, open_data, eps_open=0.01)

    # 3. 检测-伦理图融合
    graph_head = calibrate_det_ethos_path_head(D_phi, prev_models.G_eth_prior)

    # 4. 共创治理与稳健聚合
    governance = Governance(eligible_rules=learn_eligibility(co_logs),
                            canary=CanarySimulator(prev_models, K=8))
    robagg = RobustAggregator(rule="weighted_median_trimmed")
    robagg.calibrate_drift(poison_ratios=[0.1, 0.2, 0.3])

    # 5. 模板库与硬字段掩码
    templates = learn_templates(co_logs, multilingual=True)
    hard_mask = HardFieldMask(fields=["danger", "yield_dist",
                                      "help_state", "unknown_alert"])

    # 6. 异步租约与保守参数
    tau_age, r_cons = calibrate_lease_and_conservative(
        D_phi, robot_model, latency_grid=[10, 30, 100], v_max_rel=1.5)

    # 7. 联合微调（含课程）
    for epoch in range(epochs):
        for batch in joint_odc_curriculum(epoch):
            loss = (base.loss(batch)
                    + lam_det * det_loss(D_phi, batch)
                    + lam_cal * conformal_gap(D_phi, batch, cal)
                    + lam_open * conservative_cost(D_phi.open, batch)
                    + lam_co * (roth_loss(robagg, batch.proposals)
                                + poison_loss(robagg, batch.adversarial)
                                + incentive_deficit(batch.ledger))
                    + lam_hard * hard_field_missing(explain_model(batch), hard_mask)
                    + lam_stale * stale_margin_violation(D_phi, batch))
            loss.backward(); opt_all.step()

    return dict(D_phi=D_phi, cal=cal, tau_u=tau_u, graph_head=graph_head,
                governance=governance, robagg=robagg, templates=templates,
                hard_mask=hard_mask, tau_age=tau_age, r_cons=r_cons,
                ledger=ContributionLedger(), D_phi_ref=copy(D_phi))
```

### 0.9 在线执行伪代码

```python
def gait_loop_ethos_odc_online_step(obs, pc, state, mission, det_msg, proposals):
    # 0) 异步更新只读快照：检测
    if det_msg is not None:
        dets = state.D_phi(det_msg.rgbd, prompts=state.A.V_t)
        dets = state.cal.apply(dets)          # p_cal, sigma, u
        state.snapshot = publish_dets(dets, t_det=det_msg.t)
        state.a_t = 0
    else:
        state.a_t += dt
        if state.a_t > state.tau_age:
            state.snapshot.stale = True

    # 1) 安全膨胀（控制层读快照，不阻塞）
    dets = state.snapshot.dets if not state.snapshot.stale else []
    for d in dets:
        d.r_safe = base_radius(d.cls) + state.lam_sigma * norm(d.sigma) \
                   + state.lam_age * V_MAX_REL * state.a_t
        if d.u > state.tau_u:
            d.r_safe = max(d.r_safe, base_radius("person"))  # 最保守类
            state.open_set_flag = True
    if state.snapshot.stale or state.open_set_flag:
        state.mode = "cautious" if state.mode == "normal" else state.mode
        add_avoidance(state.qp, radius=state.r_cons)

    # 2) 检测-伦理融合
    G_eth = merge_detection_evidence(state.G_eth_prior, dets,
                                     p_cal=state.cal, graph_head=state.graph_head)
    psi_low, psi_high = compute_psi_interval(G_eth, state.task_conf)
    if psi_high < state.tau_eth_low or state.open_set_flag:
        state.explain_needed = True

    # 3) 共创通道（异步非阻塞；每控制步最多处理一个）
    for prop in proposals:
        if not governance.eligible(prop, state.actor_ctx):
            ledger.reject(prop, "eligible"); continue
        if not governance.canary_pass(prop, state.A, state.snapshot):
            ledger.quarantine(prop, "canary"); continue
        cand = robagg.aggregate(state.A, prop)
        if safety_veto(cand, state.A, hard_mask=state.hard_mask) \
           or kl(cand.D_phi_candidate, state.D_phi_ref) > state.tau_cre:
            ledger.reject(prop, "safety_veto/trust_region"); continue
        state.A = commit_version(state.A, cand, signature=prop.actor)
        ledger.credit(prop, state.A.version_hash)

    # 4) 本体预测与体征（继承 BP）
    pred_dist = state.B_theta.predict(state.history)
    conf_prop = state.chi_enc.confidence(pred_dist, obs)
    if conf_prop < state.tau_low or state.help_flag:
        return execute_help_policy(state.help_policy, state)

    # 5) 解释与多轮对话（异步；硬字段掩码校验）
    if state.explain_needed:
        e_t = state.pi_explain.generate(state.q, G_eth, (psi_low, psi_high),
                                        template=state.A.T_u,
                                        hard_mask=state.hard_mask)
        if not mask_hard_ok(e_t, state.hard_mask):
            e_t = state.pi_explain.fallback(G_eth, state.hard_mask)
        state.display(e_t)
        state.explain_needed = False

    # 6) 生物阻抗与运动控制（继承 BP）
    K_bio, D_bio = adjust_impedance_from_confidence(
        state.K_mcl, state.K_learned, conf_prop, state.alpha)
    zeta = (K_bio, D_bio, state.x_eq)
    tau_ref = solve_mcl_qp(state.x, state.mpc_sol, zeta, state.bounds,
                           extra_constraints=state.qp)
    action = state.mcl_policy(state.x, state.phase, tau_ref)
    action = project_to_safety_shell(action, state.shell_bounds)

    # 7) 监控与降级
    update_risk_budget(state, conf_prop, psi_high, dets,
                       beta_det=state.cal.est_miss,
                       beta_open=float(state.open_set_flag),
                       beta_stale=float(state.snapshot.stale),
                       beta_co=robagg.drift_estimate(state.A))
    update_degradation_lattice(state)
    state.audit_log.append(dict(e_t=state.last_e if state.explain_needed else None,
                                human=state.last_human,
                                action=action,
                                phi_eth=state.A.phi_eth,
                                version=state.A.version_hash,
                                det_summary=summarize(dets),
                                a_t=state.a_t,
                                proposal_verdicts=state.drain_verdicts()))
    return step_robot(action, state.x)
```

### 0.10 实验设计

**新增实验维度**：

| 实验 | 说明 | 关键指标 |
|---|---|---|
| E6 检测校准与开放集 | 在已知/未知混合目标、轮椅/货箱等易混类上评估 `p_cal, Σ, u` | ECE, 共形覆盖率, 开放集 AUROC/FPR@ε, 误检致险率 |
| E7 共创有效性 | 模拟操作员/安全员/旁观者提交词汇/原型/模板提案 | 采纳率, 纠错效率, 任务完成时间, 共识满足率 |
| E8 共创抗投毒 | 注入 f=0.1/0.2/0.3 恶意提案（误标/降阈值/删硬字段） | 漂移 ||P−P*||, 投毒拦截率, SafetyVeto 触发率, 安全违规 |
| E9 检测租约与异步 | 注入 10–100ms 延迟、丢帧、遮挡 | 过期检测率, 碰撞/近碰次数, 延迟对控制周期影响 |
| E10 多主体公平 | 不同权重/角色冲突偏好 | 各主体效用偏差 δ_u, 被操作员主导程度, 满意度 |
| E11 模板硬字段合规 | 多语言/多角色模板编辑 | 硬字段缺失率(目标=0), 理解正确率, 误导率 |

**人类实验**：
- 12 位受试者（操作员 4 / 安全员 4 / 旁观者 4），30 场共享办公场景任务；
- 场景：轮椅通行、送餐机器人新词汇、湿滑地面未知物、紧急疏散；
- 指标：信任度（7-point Likert）、共创参与意愿、满意度、任务时长、伦理违规次数、硬字段缺失率。

**消融**：
- 去共形校准（仅 softmax 置信）；
- 去安全膨胀（仅固定半径）；
- 去 SafetyVeto/硬核不动点；
- 去检测租约（信任最新检测）；
- 去 RobAgg（普通平均聚合）；
- 去模板硬掩码。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 开放集漏检 | 未知物被归入已知类且置信高 | 共形校准 + 能量分数 + 最保守类处理 + 解释显式提示 | 极端 OOD 仍误判 |
| 协方差失准 | Σ 头在域外欠估 | 分裂共形 λ_Σ 校准 + 多重保险 `r_cons` | 分布剧变时欠估 |
| 共创投毒 | 恶意/错误提案污染词典或模板 | 四道闸门 + RobAgg + 信任域 + 硬核不动点 + 回滚 | 低权限高影响提案 |
| 硬字段被绕过 | 模板编辑删除安全信息 | `Mask^{hard}` 强制校验 + fallback 模板 | 表达误导但字段在 |
| 检测过期 | 异步延迟致用旧框避障 | 租约 + 年龄膨胀 + 过期保守化 | 突发事件突现 |
| 代理权重不公 | 未注册旁观者被操作员主导 | 区域占用代理权重 + 安全项字典序 | 权重估计偏差 |
| 版本漂移与追责 | 热更新后事故归因困难 | Merkle 血缘 + 签名账本 + 版本快照审计 | 跨机构取证 |

**当前方案最大风险**：检测不确定性与共创治理同时上线后，**最脆弱的耦合点不是检测误差本身，而是「共创提案到在线检测器的热更新链路」**——即便有 `SafetyVeto`，金丝雀仿真与真实部署之间的**分布差**仍可能让一个通过评测的提案在真实开放环境中放大误检或弱化开放集阈值；若同时发生检测过期，`β^{open}+β^{stale}+β^{co}` 会耦合触发而非简单相加。因此必须把**信任域 KL 约束、硬核不可变更与可一键回滚的版本血缘**作为上线前置条件，并对所有热更新做**在线影子对比 + 自动回滚阈值**；若无法保证，则应将共创限制在**离线审批后批量发布**而非在线热更新。
<!-- ARTIFACT:END -->
