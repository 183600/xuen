# 想法区 · U45（灵感词：低成本方案 / 真机评测 / 数据集构建）

> 灵感驱动研究循环 · 第 1 轮（2026-12-16）· 模拟人类研究者思考过程 · 承接 U44

**直觉驱动**：U44 给了具身执行层完整的安全叙事——深度给地面真值、平衡给身体真值、共创给长尾策略——但换三个视角审视，它「贵」且「证据薄」：CFO 看到全时深度 + 1kHz QP-CBF + MPC 的旗舰硬件账单；实验室主任看到三段验证里「真地从没被物理验证过」的证据空洞（U44 自认的最大风险恰是「仿真好看、真地未验证」）；数据科学家看到 BalanceLedger 每天写入上万条近失/跌倒记录却只当追责账本用——数据在睡觉。本轮三个灵感词是三把互相咬合的钥匙，拼成一个飞轮：

- **低成本方案** 像把实验室仪器变成家电：本体感知（IMU/编码器/足底接触）近乎免费且 1kHz 全时可用，昂贵的深度只需「按需突发」；教师栈（EKF+QP-CBF+MPC）可蒸馏成 $50 NPU 上 <0.1ms 的学生守卫。安全不该是大厂特权。
- **真机评测** 像药理学的临床试验分期：把「预测余量 $\hat\beta$ vs 实测 $\beta$」校准曲线从论文插图升级为准入门槛。标准化的「平衡应力梯」——分级地形瓷砖 + 标定推扰摆锤 + 统计功效公式——让每个技能/配置上真地前先拿成绩单，试验量由公式给出而非拍脑袋。
- **数据集构建** 像把账本变成公共基础设施：$\ell_b$ 的 $\zeta$ 记录天然就是数据集原料；加同意分层、指纹去重、版本化，沉淀为 BalanceEventDataset；新共创技能先在真实数据上「回放门控」（CPU 分钟）再进影子（真机小时），验证成本降一个量级；跌倒负样本经 U43 激励总线加倍偿付（跌倒保险池）。

飞轮闭环：**便宜栈 → 部署面广 → 真机数据多 → 回放验证便宜 → 新技能更便宜地安全上线 → 部署更广**。它直接攻击 U44 最大风险：玻璃/强光盲区里「未验证的恢复技能」，现在必须先过真实数据回放与真机应力梯两道物理证据门。

**问题归纳**（继承 U44 定义 89–95，聚焦其成本与证据缺口）:
1. **全时感知贵**: 深度融合按最坏情况常开（<8ms/帧 @ VGA 全时），功耗/热/成本三重罚；而 ~95% 时间地面平凡，本体感知足以维持信念。
2. **教师栈贵**: QP-CBF/MPC 需要实时求解器、调参专家与旗舰算力，中小团队覆盖率上不去。
3. **真地证据缺失**: 三段验证（DR/影子/灰度）不产生标定的物理事实；$\beta_{min}$ 校准与恢复成功率无统一测量协议，各家自说自话。
4. **账本数据沉睡**: $\ell_b$ 只用于追责与在线辨识，近失/跌倒分布没有变成可复用资产；每个新共创技能都走全流程真机灰度，边际成本高。
5. **跌倒样本稀缺无激励**: 全行业最珍贵的负样本（跌倒前 0.5s 的身体+地形+动作三元组）无人贡献、无处汇集。

**解法构想**:
- **I182 FrugalBalanceStack 节俭平衡栈**: 本体全时 + 深度按需突发（地形类后验熵触发）+ 蒸馏学生守卫 $g_\theta$，安全栈从旗舰下沉到 $50 NPU。
- **I183 BalanceStressBench 平衡应力梯**: 地形梯 × 标定推扰协议 × 功效公式的真机基准，成绩单即准入门槛。
- **I184 BalanceEventDataset 平衡事件数据集**: $\ell_b$ → 同意分层的公共数据集 $\mathcal D_{bal}$，版本化、指纹去重、可回放。
- **I185 ReplayGate 回放门控**: 三段验证升级为四段（DR→回放→影子→灰度），回放成功率带 Clopper–Pearson 置信下界。
- **I186 SafetyPerDollar 帕累托协议**: 以 $/W/算力为成本轴、应力梯成绩为安全轴，交付「每美元安全」前沿曲线。

**形式化定义**（继承 U38 定义 57–62 / U39 63–68 / U42–U43 69–88 / U44 89–95）

定义 96（节俭感知与按需深度）: 传感套件 $\mathcal S=\{\text{IMU}_{1kHz},\text{编码器},\text{足底接触}\times4,\text{深度}_{按需}\}$，模态成本 $c_s=(\$,W,\text{lat})$。本体信念 $\theta_{bal}^{-}=(c,\dot c,\xi,\beta_{bal})$ 全时 $O(1)$ 可用；地形类后验熵 $\mathcal H_{terr}(t)=H[p(\text{class}\mid s^{\text{proprio}}_{1:t})]$。深度突发触发
$$\text{burst}(t)\iff \mathcal H_{terr}(t)>H_{th}\ \vee\ \beta_{bal}(t)<\beta_{caution}\ \vee\ t_{footfall}<\Delta_f$$
触发器设计为「假阳性便宜、假阴性保守」：漏触发时候选落脚集退化为 $\mathcal F_{safe}=\emptyset$（未知=不可踏），错误方向是高估风险而非低估风险。

定义 97（蒸馏平衡守卫与支持集证书）: 教师 $\Pi_T$=（EKF+QP-CBF+MPC-LIPM，U44 定义 89/93/94）；学生 $g_\theta=\arg\min_\theta\ \mathbb E_{s\sim\mathcal D_{bal}^{train}}\|\Pi_T(s)-g_\theta(s)\|_2^2$（DAgger 交互式蒸馏消除复合误差）。证书：取 $\beta$-临界状态集 $\mathcal K=\{s:\beta_{bal}(s)<2\beta_{caution}\}$ 的 $\epsilon$-网 $\mathcal K_\epsilon$，若 $\forall s\in\mathcal K_\epsilon:\ h_{CBF}(g_\theta(s))\ge\delta$ 且 $\operatorname{Lip}(h\circ g_\theta)\le L$，则支持集 $\operatorname{supp}(\mathcal D_{bal})$ 内屏障裕度 $\ge\delta-L\epsilon$；证书以 $\varepsilon_{cert}$ 发布并绑定数据集版本 $D_{bal}.vN$。

定义 98（平衡应力梯与成绩单）: 地形梯 $\mathcal T=\{(t_k,d_k)\}_{k=1}^K$（干/湿瓷砖→砾石→地毯→玻璃+强光），$d_k$ 为可量化难度（摩擦 $\mu$、坡度、不连续 $\Delta z$、反光率）；推扰协议 $\mathcal P=\{(J_j,t_j)\}$ 为标定冲激（摆锤冲击头+力传感闭环，冲激精度 ±5%）。被测配置 $q$ 的成绩单 $\mathrm{card}(q)=(\hat p_{fall},\hat p_{near},\hat p_{rec},\mathrm{ECE}_\beta,t_{rec})_k$；每格试验量由 Wilson 半宽反解 $n_k\ge z_{\alpha/2}^2\hat p(1-\hat p)/\epsilon_w^2$（$\hat p{=}1\%,\epsilon_w{=}1\%,\alpha{=}0.05\Rightarrow n\approx380$）。

定义 99（平衡事件数据集）: $\zeta=(\text{traces}_{proprio},\beta(\cdot),\text{depth\_hash}/\text{稀疏点云},\text{contact},y\in\{\text{stand},\text{near},\text{fall},\text{rec}\},\chi_{id},\text{prov},\text{consent}\in\{0,1,2\},\text{fingerprint})$；fingerprint=（地形类，天气代理，平台型号，任务模式）；按 fingerprint 分组划分 train/val/replay-test 防泄漏；端侧脱敏（人脸/车牌/室内布局），许可分 public/licensed/private，版本化 $D_{bal}.vN$。

定义 100（回放门控与四段验证）: 在触发子集 $\text{trig}(\mathcal D_{bal})=\{\zeta:y\in\{\text{near},\text{fall}\}\vee\beta<\beta_{caution}\}$ 上，$\hat R_{rep}(\chi)=\sum_i w_i\mathbb 1[\text{Rollforward}(\zeta_i,\chi)\ \text{可捕获}]$，$w_i\propto\pi_{target}(\text{fp}_i)/\pi_{fleet}(\text{fp}_i)$ 修正机队分布偏差；Rollforward = 从触发点以记录状态+指纹选型的高保真模型前滚 $\chi$。门控：Clopper–Pearson 下界 $\underline R\ge\theta_{rep}$ 方可进影子；四段 union bound $P_{danger}\le\varepsilon_1+\varepsilon_{rep}+\varepsilon_2+\varepsilon_3$（U44 命题 5 升级）。

定义 101（每美元安全帕累托）: 配置成本 $C(q)=C_{hw}+T\cdot C_{power}+C_{compute}$（$/W$/算力三口径），安全分 $S(q)=\sum_k d_k(1-\hat p_{fall}(q,t_k))$；前沿 $\mathcal Q^*=\{q:\nexists q',\,S(q')\ge S(q)\wedge C(q')\le C(q)\}$，交付 $S/C$ 曲线与推荐配置点。

**复杂度分析**: 本体信念+熵触发 $O(1)$/tick；深度突发按需，占空比目标 ≤10%（对比 U44 全时深度省 ~90% 感知能耗）；学生守卫 $O(1)$ <0.1ms @ $50 NPU（教师 QP <2ms @ 旗舰）；蒸馏离线 $O(|D_{bal}|\cdot E)$；回放门控离线 $O(|\text{trig}|)$（CPU 分钟级）；应力梯单格 $n\approx380$ 次由公式定。

**风险**: 学生证书仅覆盖数据支持集（OOD 静默失效）；回放数据由幸存机队采集（幸存者偏差）；应力梯可被过拟合（teaching to the test）；飞行相 ZMP 未定义致 $\beta$ 虚高；同意分层执行不严。

**最大风险**: 回放门控的幸存者偏差——$\mathcal D_{bal}$ 由「活着回家的机器人」在「已学会的路线」上采集，最致命地形与最危险恢复失败恰好系统性缺席；$\chi$ 在回放中得高分，可能只因为它从未见过真正的失败面。
