## 23. UniBot-V1 参赛创新点清单（U43 LabelCompiler × QuantDeploy × SensiLoop · 数据标注 × 模型量化）

**轮次定位**：U43 = 新循环第 7 轮（2026-12-16）。U42 把「不变性当正则、自知当路由、末段当经济」立起来；本轮两个灵感词把镜头拉到**数据与部署**两端：任务页/数据集给的是**结构化但无帧对齐的弱标签**（F55/F56），评测端给的是**N 端口 + §6 延迟审查**（F57）。总纲一句话：**标注编译成分布、量化编译成预算、敏感度把两者闭成环。**

---

### 23.0 事实核验台账（本轮检索日期均为 2026-12-16）

| # | 核实事实 | 来源 | 对方案的影响 |
|---|---|---|---|
| **F55** | 任务 JSON 结构化字段：`task_id/slug/difficulty/zh|en_name/zh|en_desc/robot/scoring_points(_en)/episodes[5]/score_steps[{zh,en,score}]`；`generalization` 逐任务异构（T30 仅 human_1/4_note；T10 另含 unseen_object_3）；T10=30/30/40、T30=50/50 | https://unibot.unitree.com/tasks_v2/remove_pinned_note/info.json ；…/plug_charger/info.json（webfetch） | 免费里程碑/分值/泛化轴/子目标文本；**无帧对齐、schema 异构** ⇒ C21 容错解析+时间对齐 |
| **F56** | parquet 特征全表：state/action（含 eval 没有的 torso/d435/leg/waist）+ `timestamp/frame_index/episode_index/index/task_index` + `recomputed_ee_valid(int8)`；**无 success/reward/phase/language 列** | https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics%2FG1_Dex1_PlugCharger&config=default&split=train（curl） | 唯一语义标签=task_index（数据集分仓）；相位/成功/子目标须自动推导；`recomputed_ee_valid` 当弱标签置信门 |
| **F57** | README 无模型规模/量化限制；requirements 仅 numpy/msgpack/websockets/Pillow；N 台机器人、N 连续端口、每端口一份模型对重模型昂贵；§6 记录每步延迟及方差并可能与结果一并展示 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md §4/§6 + requirements.txt（curl） | 量化合法且命中 N 端口内存/延迟稳定性；但须过行为等价门（B7 扩展） |
| **F58** | run_client 逐块 `get_action→env.step` 串行；每步记 mean/min/max 延迟；周期 C=T_a·Δ+L，Δ=1/30 s | example/run_client.py:38–59 + F46 复述（curl） | 量化降 L 的频率增益随 T_a 变小而放大；若 L<Δ 或循环解耦则退化为纯内存（R291） |
| **文献锚** | 弱监督标签模型 Dawid–Skene（1979）/ Snorkel（arXiv:1711.10160）；主动学习不确定采样；量化 QAT/PTQ、per-channel 量化；GPTQ（arXiv:2210.17323）、AWQ（arXiv:2306.00978）、SmoothQuant（arXiv:2211.10438） | 在线核验（见 23.12） | C21/C22 的方法锚；不引入外部依赖 |
| 旧账 | submission 树 9 文件/pushed_at 2026-08-21；HF 8 模型；32 数据集；七步流程；leaderboard/runs Coming Soon（F45） | GitHub/HF/官网（curl/webfetch） | F23–F26/F35/F45/F51 免重取维持 |

> **头部方案瓶颈演绎（仍无榜单可依，明确标注为推断）**：三瓶颈不变——①接触末段完成率；②干扰剧本连锁失败；③N 端口服务事故。本轮 C21/C23 服务①的「标注缺口」，C22 直接服务③的「内存/延迟」，并为①提供混合精度保护。

---

### 23.1 C21 LabelCompiler：弱标签编译器（I178 / 定义 91）

**定义 91（标注函数与标签模型）**：帧空间 X、标签空间 Y（τ 任务、φ 相位、m 里程碑）。标注函数 λ_j:X→Δ(Y)∪{⊥}；覆盖率 cov_j=P(λ_j≠⊥)；一致矩阵 A_{jk}=P(λ_j=λ_k|两者不弃权)。条件独立下 P(y|x)∝p(y)∏_j[P(λ_j=y)/P(λ_j)]^{w_j}，w_j 由 A 估计；标注缺口 Gap=H(Y)−I(Y;{λ_j})。

- **动机**：F55/F56 实锤——标签不是「没有」，而是**结构化但未对齐**：task_index 完美但粗；score_steps 精确但只有文本+分值；human_note 富语义但稀疏；30Hz 轨迹稠密但无标签。把它们编译成帧级后验，是零人工拿到相位/里程碑标签的唯一路径。
- **与现有方案的差异**：相对「人工标几百条」——用自由标签覆盖大部分帧，只对缺口做主动核验；相对「单源启发式」——显式建模覆盖/一致/条件独立，输出**带置信度的软标签**并量化 Gap；相对「端到端黑箱」——标签模型与任务头解耦，可审计、可回退。
- **四类标注函数（本轮冻结）**：
  1. **τ 源（完美）**：数据集分仓 → task_index（F51/F56），cov=1；
  2. **m 源（几何谓词）**：从 EE 轨迹+夹爪事件判定「抓住/插入/拔出/放入」等里程碑（复用 C15 谓词库），高精度低召回；
  3. **φ 源（事件边界）**：夹爪开合变化、EE 速度极小值、接触后停顿 → 相位边界，高召回低精度；
  4. **文本源（子目标）**：score_steps/human_note 的 en 文本与任务页 `en_desc` 对齐到最近事件段，稀疏高精度。
  附加 **质量门**：`recomputed_ee_valid=0` 的帧不产生几何/事件标签（F56）。
- **技术可行性**：高（全部离线 CPU；标签模型是闭式/EM，任务头沿用 C20 trunk）。
- **所需资源**：CPU 离线 2–3 天；无 GPU 训练新增（任务头复用 C20/E341 的 0.5×A100×0.5 天）。
- **落地步骤**：①解析器容错（缺字段/异构 generalization）→②事件分段+几何谓词→③一致矩阵与权重估计→④Gap 图（按任务/相位）→⑤主动核验接口（E347）→⑥软标签进 E342/E334 训练。
- **风险**：R290 几何谓词在遮挡/接触帧系统性失效（→一致矩阵会暴露，主动核验兜底）；R294 核验预算被低估（→先做 0 人工基线，再按 Gap 排序）。

### 23.2 C22 QuantDeploy：部署感知混合精度（I180 / 定义 93）

**定义 93（部署感知混合精度）**：b=(b_1..b_M)，b_m∈{4,8,16,32}；R(b)=Σ_φ w_φ E[‖π_b(o)−π*(o)‖²|φ]+λΩ(b)；约束 E[latency p95]≤L_max、Mem≤M_max、Jitter≤J_max；按 sensitivity-per-byte 贪心，action head/接触模块 b≥16，backbone 校准后允许 8。

- **动机**：F57 明写 N 端口、重模型每副本昂贵、§6 记录延迟及方差；F58 给出量化→墙钟收益的定量入口。E-P4 显示 action head 对精度极敏感（INT4 端点误差 12.7%），而 backbone INT8 + head FP16 已接近误差地板（0.70%）。⇒ **不是「全模型 INT8」，而是「按敏感度分配位宽」。**
- **与现有方案的差异**：相对「一律 FP16」——不省内存/延迟；相对「一律 INT8」——末段动作精度受损；相对「纯 PTQ」——分布偏移下误差不可控；相对「为快而假快」——本方案以行为等价门约束（B7）。
- **量化配方（建议）**：
  - 视觉 encoder / transformer backbone：**INT8 per-channel weight + per-token activation**，校准集=每任务 200–500 帧（用 C21 软标签分层采样）；
  - action head / flow-matching 最后一步 / LayerNorm / 归一化统计：**FP16 或 FP32**；
  - 夹爪/接触相关输出：**FP16 起步**，仅在 E345 证明安全后试点 INT8；
  - INT4：仅 backbone 试点，必须 QAT + per-channel + 行为等价门。
- **技术可行性**：中-高（PTQ 先跑；QAT 并入 P2 LoRA 管线，1×A100×1 天）。
- **所需资源**：校准 CPU/单卡；QAT 1×A100×1 天；N 端口压测复用 F23–F26。
- **落地步骤**：①E345 敏感度图（逐模块/逐相位）→②PTQ 校准集构建（C21 分层）→③混合精度配置→④E346 延迟/内存/jitter→⑤QAT（含 C18 一致性项）→⑥行为等价门→⑦N 端口金丝雀。
- **风险**：R289 末段精度退化（→head/接触模块保高精度+相位加权风险）；R291 延迟收益不兑现（→E346 先证 L 在关键路径）；R292 共享后端并发争用（→每端口独立或异步批处理+隔离）；R295 §6 抖动（→固定位宽配置，禁在线切换）。

### 23.3 C23 SensiLoop：敏感度↔标注闭环（I179 / 定义 92 / 假设 H1）

**定义 92（敏感度加权主动标注）**：V(x)=H[p(y|x)]·S_q(x)·G(x)，S_q 为量化敏感度，G 为里程碑分值加权的相位价值；选 top-k 的 V(x) 做人工核验。**假设 H1**：∂²R/∂b∂n<0（位宽越低，标注边际收益越高）。

- **动机**：I179 的双向闭环——敏感度是免费显著图（无需标签），标签置信是降精度许可证；I178 的缺口×敏感度决定标注落点；H1 把「标注」与「量化」从两个工程变成一个可证伪的研究命题。
- **与现有方案的差异**：相对「先标注后量化」的串联——闭环少一轮返工；相对「均匀主动学习」——按量化敏感与分值加权，把预算压到末段；相对「固定位宽」——位宽随区域置信调整（离线一次性，不在线抖动）。
- **技术可行性**：高（敏感度用校准集上的重构误差/梯度范数即可；主动核验是小样本）。
- **所需资源**：CPU + 单卡校准；人工核验按 E347 的 k 预算（目标 ≤200 帧/任务）。
- **落地步骤**：①E345 得 S_q→②E347 得 Gap/一致矩阵→③E348 对比「均匀 vs 敏感度加权」核验→④按 H1 做 (b,n) 联合消融→⑤把最优 (b,n) 写入 C22 配置与 C21 采样策略。
- **风险**：R290 弱标签偏差放大（→先验证 S_q 与真实误差的秩相关）；R293 QAT 过拟合孪生对（→留出真机/留出任务）；R294 核验成本超预算（→硬上限+提前停止）。

---

### 23.4 继承机制（U42 → U43 逐条）

| 机制 | U43 决定 | 关键变更 |
|---|---|---|
| C1 TwinStack | 维持四层两轴 | L_A 增加「量化前后」一轴（行为等价门） |
| C2 SkillVocab | +「里程碑标签词表」 | score_steps 文本→谓词/相位标签（C21） |
| C3 SkillSeq FSM | +量化敏感挂点 | 末段状态机在低位置宽下强制保守（C22） |
| C4 SkillFactor | +QAT 一致性项 | C18 表征一致性扩展到量化前后（C22） |
| C5 EvalBudget | +量化压测门 | 预约真机前 E345/E346 必须绿灯 |
| C6 TwinLedger | +延迟 p50/p95/jitter | N 端口与 §6 遥测同源（F57/F58） |
| C7 RealForensics | 维持 | 仅自家数据；量化前后对照 |
| C8 OpenKit-Twin | +2 开源件 | 标签编译器配置、混合精度 recipe（Apache-2.0） |
| C9 AnomalySpec | 异常源+1 | 量化输出漂移/饱和（动作越界、夹爪抖动） |
| C10 AnomalyTwin | 维持 | 孪生对同时服务 C18 与 QAT |
| C11 FleetTwin | 第 6 表 | 量化敏感度表 + 标注覆盖/一致矩阵 + 延迟分位 |
| B7 AntiGaming | +1 条 | 量化不得伪造延迟；行为等价门（端点误差/谓词通过率/孪生漂移） |
| C12 NeedsMatrix | +T10/T30 | 里程碑分值（30/30/40、50/50）进 G(x) |
| C13 ProtoChain | +P10/P11 | P10=量化敏感度探针、P11=标签编译器探针 |
| C14 IntentFace | 维持 | 事件检测与 C21 的 φ 源共享 |
| C15 RewardForge | 谓词库共享 | score_steps→谓词（F55）；标签与奖励同源 |
| C16 KinemoGuard | 维持 | 声明式历史（F49）；量化不改通道 |
| C17 PostureReach | 维持 | lower_body[15]（F48）；量化不改通道 |
| C18 ConsisRole | 升级 | 一致性正则→QAT 量化一致性（C22） |
| C19 DexEndgame | 升级 | 相位价值 G(x) 进标注与位宽分配（C23） |
| C20 OmniSelf | 复用 | task_index+语言锚做 τ 源；解析器共享（C21） |

---

### 23.5 创新点清单（C1–C23 按四维度归位；C21–C23 本轮新增，五字段见 23.1–23.3）

- **数据维度**：任务页结构化弱标签（F55）、parquet 行级无监督信号（F56）、四源标签编译器（C21）、敏感度加权主动核验（C23）、`recomputed_ee_valid` 质量门。
- **模型架构维度**：坚持「开源权重微调（P2 LoRA）+小头（任务/相位/里程碑共享 trunk）+检索」，反对从零通才大模型；量化只改推理精度不改架构（C22）。
- **训练策略维度**：QAT + C18 一致性正则（量化前后/孪生对）、软标签训练、分层校准集；H1 的 (b,n) 联合消融。
- **接口工程维度**：N 端口内存/延迟预算（F57）、§6 延迟稳定性与行为等价门（B7）、T_a-L 墙钟曲线（E346/F58）、声明式历史最小键集（F49 沿用）。

---

### 23.6 关键伪代码

**C21 标签编译器（离线，零人工）**

```text
for task in 32_datasets:                     # τ 源：分仓即标签（F51/F56）
    for ep in task.episodes:
        frames = load(ep)                    # state/action/timestamp/frame_index
        valid  = frames.recomputed_ee_valid == 1        # 质量门（F56）
        seg    = segment(frames[valid])      # 夹爪开合/EE 速度极小/接触停顿
        lam_tau = task.id
        lam_m   = geometric_predicates(frames, seg)     # C15 谓词库
        lam_phi = event_boundaries(frames, seg)         # 高召回低精度
        lam_txt = align(score_steps.en, human_note, seg) # 文本→最近段
        post    = label_model([lam_tau, lam_m, lam_phi, lam_txt])  # Dawid–Skene
        emit(ep, post, coverage=cov, agreement=A)       # 软标签+缺口图
```

**C23 敏感度加权主动核验（小样本人工）**

```text
S = quant_sensitivity(calib_set)             # 每模块/每相位；E345
for x in unlabeled_pool:
    H   = entropy(label_model.posterior(x))
    G   = milestone_value(x, score_steps)    # 末段=高分（F55）
    V   = H * S[phase(x)] * G
for x in top_k(V, budget):                   # 人工核验（目标≤200/任务）
    label_model.update(x, human_label(x))
    refit_task_head(soft_labels + verified)
```

**C22 混合精度 + QAT 一致性**

```text
b = greedy_bits(sensitivity_per_byte,          # 定义 93
                fixed={"action_head":16, "layernorm":32, "contact":16})
model_q = ptq(model, bits=b, calib=stratified(calib_set))   # C21 分层
for (ep, op) in twin_pairs(...):
    o1, o2 = render(ep, identity), render(ep, op)
    loss = bc(pi_q(o1), demo) + lam_c*||pi_q(o1)-pi_q(o2)||
           + lam_q*||pi_q(o1)-pi(o1)||          # 量化一致性
    step(loss)
assert behavioral_equiv(model_q, model,            # B7 扩展
        max_endpoint_err=eps, phase_pred_drop=<=2pt, twin_drift=<=eps)
```

**C22 部署预算（N 端口）**

```text
for cfg in {fp32, fp16, int8_backbone+fp16_head, int8_all}:
    measure(latency_p50, latency_p95, jitter, mem_per_port)
    N_max = floor(mem_budget / mem_per_port)
    f_replan(T_a) = 1 / (T_a/30 + latency_p95)   # F58
choose cfg maximizing expected_score s.t. N_max>=N, jitter<=J
```

---

### 23.7 实验设计（E345–E349；E317–E344 沿 U39–U42 口径）

| 门 | 指标 | 阈值（初值，真机校准后修订） |
|---|---|---|
| E345 量化敏感度图 | 逐模块/逐相位 INT8/INT4 端点误差、末端加权误差、与真实误差的秩相关 | head INT8 端点 ≤1%；INT4 head >5% 则禁；敏感度秩相关 ρ_s≥0.6 |
| E346 延迟/内存/jitter | FP32/FP16/INT8/混合的 p50/p95、jitter、每端口内存；换算 N_max 与 f_replan(T_a) | p95 ↓≥30%；jitter 不劣化；N_max≥N |
| E347 标签编译器 | 覆盖率/一致矩阵/Gap；任务头零人工准确率；相位 PR-AUC vs 人工核验 k | τ 零人工 ≥90%；相位 PR-AUC≥0.70@k≤200/任务 |
| E348 敏感度加权 vs 均匀核验 | 同 k 下相位 PR-AUC 增益；H1 的 (b,n) 交互 | 加权 ≥均匀 +5% AP；∂²R/∂b∂n<0 显著 |
| E349 行为等价门 | 量化前后端点误差、相位谓词通过率、孪生漂移、异常率 | 端点 ≤1%；谓词通过率降 ≤2pt；漂移增量 ≤ε；异常率不升 |

---

### 23.8 风险登记（R289–R295）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R289 量化末段精度退化 | 40 分里程碑静默失败 | 中-高 | head/接触模块保 FP16；相位加权风险；E345/E349 门 |
| R290 弱几何标签系统性偏差 | 相位头学错边界 | 中 | 一致矩阵暴露；主动核验兜底；质量门 |
| R291 延迟收益不兑现 | 量化只省内存，不增重规划 | 中 | E346 先证 L 在关键路径；否则改押 N 端口内存/稳定性 |
| R292 N 端口并发争用 | 共享后端延迟抖动 | 中 | 每端口独立或异步批处理+状态隔离（F57） |
| R293 QAT 过拟合孪生对 | 真机泛化下降 | 中 | 留出任务/真机；只对无关轴对施加；小 λ |
| R294 核验预算超支 | 标注成本失控 | 中 | 硬上限 k；按 Gap 提前停止；0 人工基线先行 |
| R295 §6 抖动/可信度 | 结果被审查 | 低-中 | 固定位宽、禁在线切换；延迟分位入 C6 ledger |

---

### 23.9 本轮可复算的实测结果（E-P4，2026-12-16；stylized 探针，非真实策略）

> 脚本：`exp/u43/u43_probe.py`（CPU/numpy，种子 20261216）。**声明**：这是结构探针，不是对真实模型的测量；E345/E346 必须在真实权重上重做。

**E-P4-1 量化敏感度（低秩 action head，T_a=32，D=7，12 seeds，相对端点误差）**

| 配置 | 相对误差 | 端点误差 | 末段加权误差 |
|---|---|---|---|
| FP32 | 0 | 0 | 0 |
| head INT8 per-tensor | 1.39% | 1.12% | 1.27% |
| head INT8 per-channel | 0.70% | 0.70% | 0.70% |
| head INT4 per-channel | **12.68%** | **12.65%** | **12.68%** |
| backbone INT8 only | 0.70% | 0.70% | 0.70% |
| backbone INT8 + head INT8 | 0.99% | 0.99% | 0.99% |
| backbone INT8 + head FP16 | 0.70% | 0.70% | 0.70% |

**判定**：①per-channel 把 per-tensor 误差减半；②INT4 head 灾难性（12.7%），禁；③head 精度主导，backbone INT8+head FP16 已接近地板；④支持「混合精度+head 保护」而非全 INT8。

**E-P4-2 延迟预算（C=T_a/30+L；L 在关键路径时）**

| T_a | L=10ms f_rep | L=60ms f_rep | L 10→60 的掉速 | 量化 60→20ms 的增益 |
|---|---|---|---|---|
| 4 | 6.98 Hz | 5.17 Hz | −25.9% | **+26.1%**（5.17→6.52 Hz） |
| 8 | 3.61 Hz | 3.06 Hz | −15.3% | **+14.0%**（3.06→3.49 Hz） |
| 16 | 1.84 Hz | 1.69 Hz | −8.4% | +7.2%（1.69→1.81 Hz） |
| 32 | 0.93 Hz | 0.89 Hz | −4.4% | +3.7%（0.89→0.92 Hz） |

**判定**：L 的墙钟惩罚在 T_a 小时最大；量化对「小 T_a 高频重规划」的增益最大（I180）。若评测循环与推理解耦或 L<Δ，收益退化为内存（R291）。

**E-P4-3 弱标签+主动核验（二值相位，64 维，12 seeds，AP）**

| 场景 | 弱标签 AP | +50 随机 | +50 主动 | +100 随机 | +100 主动 | +200 随机 | +200 主动 |
|---|---|---|---|---|---|---|---|
| 对称噪声 | 0.990 | 0.991 | 0.991 | 0.990 | 0.991 | 0.991 | 0.992 |
| 系统性偏差（25% 子群，55% 翻转） | 0.728 | 0.742 | **0.747** | 0.755 | **0.770** | 0.780 | **0.806** |

**判定**：①源误差对称时，自由标签几乎饱和，人工核验边际≈0；②源误差系统性偏置（现实：几何谓词在遮挡/接触子群失效）时，主动核验显著优于随机，且随 k 增大差距拉大（+200 时 +2.6 AP）。⇒ 标注预算应投在「分歧×敏感×高分」，而非均匀撒（I178/定义 92）。

**E-P4-4 事实核验（本轮）**

| 编号 | 探针 | 结果 | 判定 |
|---|---|---|---|
| E-P4-4a | T30/T10 info.json（webfetch） | 结构化 score_steps+异构 generalization | F55 |
| E-P4-4b | PlugCharger first-rows（curl） | 无 success/reward/phase/language；有 task_index/recomputed_ee_valid | F56 |
| E-P4-4c | README §4/§6 + requirements | 无量化限制；N 端口；§6 延迟审查 | F57 |
| E-P4-4d | run_client 复读 | 串行消费；逐块延迟 mean/min/max | F58 |

---

### 23.10 资源与里程碑（4 周计划：标注编译器与量化部署插入）

| 阶段 | 周 | 主要产出 | 算力（估） |
|---|---|---|---|
| W0 资产与地板 | 0–0.75 | 任务 JSON 全量抓取+容错解析；P0 48h 门；E338 声明栈探针；校准集分层采样 | CPU |
| W0.5 标签编译器 | 0.75–1.5 | E347 事件分段+四源标签模型+Gap 图；`recomputed_ee_valid` 质量门 | CPU |
| W1 敏感度与量化 | 1.5–2.25 | E345 敏感度图；PTQ 混合精度；E346 延迟/内存/jitter；N 端口压测 | 1×A100×1 天 |
| W2 闭环与 QAT | 2.25–3 | E348 敏感度加权核验；QAT+C18 一致性；E349 行为等价门 | 1×A100×1 天 |
| W3 整合 | 3–3.5 | 软标签进 C19/C20 头；混合精度+末段保护；FleetTwin 第 6 表 | 4×A100 |
| W4 真机轮 | 3.5–4 | 真机量化金丝雀；N 端口并发；§6 延迟分位对账；语义探针（E337） | 真机时段 |

- **存储**：状态 14.89 GB（F29 沿用）+ 标签/校准/敏感度表（<2 GB）。
- **人力**：算法 1 人（标签模型/敏感度/QAT）+ 工程 1 人（N 端口/量化/压测）+ 兼职 0.5 人（核验/资产/时段）。

---

### 23.11 本轮明确「不做」的事（剪枝记录）

1. **人工全量标注**：成本不可行；改「自由标签+主动核验」，核验硬上限 ≤200 帧/任务。
2. **INT4 全模型直接上线**：E-P4 head INT4 端点误差 12.7%；只允许 backbone INT4+QAT+校准+行为等价门试点。
3. **无校准 per-tensor PTQ**：E-P4 per-tensor 1.39% vs per-channel 0.70%；必须 per-channel+校准集。
4. **为快而假快**：缓存/常量动作/在线动态位宽切换——§6 可信度审查；量化须过行为等价门（B7）。
5. **从零训练标注模型/通才大模型**：沿旧禁项（资源不可行+gated）。
6. **把数据集多出的 torso/d435/leg 通道当在线可用**：F48/F56 明确评测 obs 不含。
7. **沿 U39–U42 禁项**：表情识别本体、统计化妆、gated 资产依赖、模仿/蒸馏他人评测内容、非 potential-based 奖励塑形。

---

### 23.12 来源与检索记录（全部 2026-12-16）

| 信息 | 来源链接 | 用途 |
|---|---|---|
| T30/T10 任务 JSON（score_steps/generalization） | https://unibot.unitree.com/tasks_v2/remove_pinned_note/info.json ；…/plug_charger/info.json（webfetch） | F55 |
| PlugCharger parquet 行级特征 | https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics%2FG1_Dex1_PlugCharger&config=default&split=train（curl） | F56 |
| README §4/§6 + requirements | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md ；…/requirements.txt（curl） | F57 |
| run_client.py 延迟/串行 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/run_client.py（curl） | F58 |
| 32 数据集 collection | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset（curl） | F51 沿用 |
| Dawid–Skene | https://doi.org/10.2307/2346806（Crossref 在线核验） | C21 方法锚 |
| Snorkel 弱监督 | https://arxiv.org/abs/1711.10160（curl 标题核验） | C21 方法锚 |
| GPTQ | https://arxiv.org/abs/2210.17323（webfetch） | C22 方法锚 |
| AWQ | https://arxiv.org/abs/2306.00978（webfetch） | C22 方法锚 |
| SmoothQuant | https://arxiv.org/abs/2211.10438（webfetch） | C22 方法锚 |
| 本轮可复算脚本 | exp/u43/u43_probe.py + u43_results.json | E-P4 |

---

**最值得押注（一句话）**：**C23 SensiLoop 的「覆盖缺口 × 量化敏感 × 里程碑分值」主动核验**——用量化敏感度当免费显著图，把 C21 的零人工弱标签编译器与 C22 的混合精度绑成闭环，只在接触末段与压缩脆弱处花极少人工；一周内可纯离线验证（E347/E348），零真机、零训练，且直接服务 N 端口部署。

**本轮最大风险（一句话）**：接触末段的弱几何标签最不可靠、而量化误差在末段最致命——平均指标可能掩盖 40 分里程碑的静默失败。
