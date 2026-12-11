<!-- ARTIFACT:START -->
## 0. 算法方案概览

### 名称:**SAR-FLY**(Step-Aligned Reward & Verifier-Fused Data Flywheel)

**核心思想**:在开源 VLA 底座上,以「奖励重标注即增强」为主线构建三支柱:
- **SAR 步骤对齐奖励**:9 级子任务阶梯 + 与官方「得分点满分 100」口径对齐的势函数 Φ,状态式计算抗刷分,potential-based shaping 保优
- **DCP 双通道进度估计**:本体感知状态机(精确但盲)+ VLM 验证器(看得见但粗)逆方差融合,解决 obs 无物体状态的奖励估计难题
- **DFW 数据飞轮**:rollout→四类分诊→HER 重标注→32×5 覆盖缺口主动采集→混训重训,失败数据全量回收

**与赛制指标的映射**:成功率 ← 终局 bonus+AWR;步骤分 ← SAR 直接对齐官方得分点口径;可信度 ← 异步 chunk 流水线+延迟稳定性守护。

### 架构图

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         SAR-FLY 主流程(离线 × 在线双环)                        │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【离线环】官方 32k episodes(LeRobot v3.0, 4 相机+全维 proprio, 169h)           │
│                                                                              │
│   ┌────────────────────────────────────────────────────────────────────┐    │
│   │ SAR 标注器(逐帧)                                                    │    │
│   │  ├── 通道A 状态机: proprio 阈值谓词 → κ^A(精确但盲)                   │    │
│   │  ├── 通道B VLM 验证器: 腕+高位相机 1fps 主动标注低置信帧 → κ^B        │    │
│   │  ├── 逆方差融合 κ̂(场景条件化 σ)                                      │    │
│   │  └── Φ(s)=Σw_k κ_k → r=γΦ(s′)−Φ(s)+r_succ(状态式, 抗刷分)            │    │
│   └────────────────────────────────────────────────────────────────────┘    │
│                                   │                                          │
│   奖励重标注数据集 (o, a, Φ, r) ──► AWR 离线强化(w=clip(exp(A/β)))            │
│   权重校准: 单调约束最小二乘 ◄── 官方「得分点满分100」锚点+规则手册              │
│                                   │                                          │
│ 【在线环】数据飞轮 DFW                                                          │
│   部署(3端口, 异步chunk流水线) → 采集500ep → 四类分诊 χ                          │
│     ├── succ/near → SAR 重标注入 buffer(权重1.0/0.8)                          │
│     ├── fail-attr → HER 重标注为替代目标正样本(权重0.5)                        │
│     └── fail-noise → 丢弃+复盘                                                │
│   32×5 覆盖缺口网格 → 缺口×不确定性 → 下一轮主动采集计划                         │
│   mix(official, buffer, λ=0.1t→0.3) → awr_update → 下一版 policy               │
├──────────────────────────────────────────────────────────────────────────────┤
│ 【部署接口】unibot_submission 规范(F153/F155)                                  │
│   metadata: control_space="ee" | 最小 obs 键集 | 240×320 | chunk K=16 | token  │
│   get_action: 异步流水线(返回K步同时后台推理下一chunk) + DCP 进度监视器          │
│   reset: 每 episode 状态隔离(端口↔episode 一一对应)                            │
└──────────────────────────────────────────────────────────────────────────────┘
```

**论文骨架(灵感词:论文创新点)**:题目《Reward-Annotated Demonstrations: Step-Aligned Offline RL for Humanoid Tabletop Manipulation》;Claim1=E93(重标注+AWR 超越 BC),Claim2=E92(双通道进度估计),Claim3=E94(飞轮迭代);消融即实验,工件(重标注数据集+验证器)可开源;对照基线:同 backbone BC 全量微调 / 纯 success offline RL / 单通道进度估计。

---

## 1. 符号定义(Formal Definition)

### 定义 35(步骤对齐奖励 SAR)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{K}=\{K_0,...,K_8\}$ | 9 级子任务阶梯 | approach/align/pregrasp/grasp/lift/transport/place/release/settle |
| $\kappa_k(s)\in\{0,1\}$ | 阶段谓词 | 由 $\hat{s}=(\text{proprio}, \text{VLM 物体跟踪})$ 计算;任务族(8 族)子阶梯允许替换/插入阶段 |
| $\Phi(s)=\sum_k w_k \kappa_k(s)$ | 进势函数 | $w$ 单调约束 $w_0\le...\le w_8$,对官方步骤分锚点做约束最小二乘 |
| $F(s,s')=\gamma\Phi(s')-\Phi(s)$ | potential-based shaping | 不改变最优策略;Φ 状态式→摆动往返净奖励 $(γ-1)Φ(s)<0$,抗刷分 |
| $r = F + r_{succ}\mathbb{1}[succ]$ | 总奖励 | 终局大额 bonus |
| $\text{ALIGN}(R_{cum}, S_{step})$ | 对齐度 | 累积奖励与官方步骤分 Pearson,门 >0.9 |

### 定义 36(双通道进度估计 DCP)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\kappa^{A}$ | 通道 A:本体感知状态机 | 精确但盲;置信 $c^A_k$、方差 $\sigma^A_k$ |
| $\kappa^{B}=\text{VLM}_\theta(I_{wrist}, I_{high}, \ell)$ | 通道 B:VLM 验证器 | 7B+LoRA;1fps 主动标注(仅 $\min_k c^A_k<\tau_{conf}$ 帧) |
| $\hat{\kappa}_k=\frac{\kappa^A_k/\sigma^{A2}_k+\kappa^B_k/\sigma^{B2}_k}{1/\sigma^{A2}_k+1/\sigma^{B2}_k}$ | 逆方差融合 | σ 按场景(标准/干扰物/人为干扰)校准;人为干扰场景 $\sigma^B$ 自动放大 |
| $\epsilon_{fuse}$ | 融合误差界 | 通道独立时 $\le\min(\sigma_A^2,\sigma_B^2)$(命题 94) |

### 定义 37(数据飞轮算子 DFW)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\chi(\tau)\in\{$succ, near, fail-attr, fail-noise$\}$ | 四类分诊 | Φ 终值+末段斜率;near=Φ 终值≥0.7 未成功 |
| $\rho(\tau): \tau\to\tau'$ | HER 重标注 | achieved goal $g'$ 替换原目标,失败→$g'$ 正样本,权重 0.5 |
| $C\in\mathbb{N}^{32\times5}$, $U=C^*-C$ | 覆盖缺口网格 | 任务×泛化维度 |
| $a(s)=\tilde{u}(s)\cdot\tilde{e}(s)$ | 主动采集打分 | 缺口归一×进度头方差 |
| $\lambda_t=\min(0.3, 0.1t)$ | buffer 混训比例 | 官方数据权重恒 1 |

### 定义 29/30/31(时序场景编码 SCPA++/软硬末端 EEDC++/分层奖励 RLFA++)——降级继承

R27/R28 组件转为辅助模块:RLFA++ 的分层 reward 定义由 SAR 替换(远/近/细三层置信度改为复用 SAR 阶梯),时序编码/记忆组件保留用于部署期诊断(IDX 因子)。底座统一收敛为开源 VLA(π0/GR00T 级 3B)微调。

---

## 2. 算法步骤(Algorithm Steps)

### 离线阶段

```
T1. SAR 标注器构建(E91):
    32 任务→8 任务族聚类(悬挂/插拔/摆放/堆叠/收纳/工具/拆解/精细),各配子阶梯;
    状态机规则库:EE-目标距离/夹爪开度(5.5→0.0)/高度变化/物体区域阈值谓词;
    全量 32k 自动标注(32 核 ≈1h);低置信帧(≈30%)VLM 主动标注(≈0.5 GPU·天);
    500 条人工抽检:状态机一致率>90%、融合后>95% 放行,否则回修规则库;

T2. 校准与验证(E92):
    w_k 单调约束最小二乘,锚点=规则手册得分点+T00 示例;
    VLM 验证器校准(Pearson>0.75)+对抗探针集(背景替换/贴纸)筛查画面捷径;
    双通道 vs 单通道消融(标准/干扰物/人为干扰分场景);

T3. 奖励重标注+AWR(E93):
    32k 重标注为 (o, a, Φ, r) 轨迹库;V(s) 回归头;AWR 3 seeds;
    对照组:BC 全量微调 / 纯 success offline RL / IQL;

T4. 部署栈压测(E95):
    ee 控制空间+最小 obs 键集+K=16 chunk+异步流水线;3 端口共享后端 24h 连跑;
    P99<200ms、波动<30ms、0 ACTION REJECTED 才上线;
```

### 在线阶段(Python伪代码)

```python
def flywheel_iteration(policy, buffer, it, budget=500):
    rollouts = deploy_and_collect(policy, budget)          # 自有 G1 或测试时段回收
    for r in rollouts:
        kind = triage(r, dcp_monitor)                      # χ(τ)
        if kind in ('success', 'near'):
            r.reward = sar_annotate(r); buffer.add(r, 1.0 if kind=='success' else 0.8)
        elif kind == 'fail_attr' and r.achieved_goal is not None:
            r2 = her_relabel(r); r2.reward = sar_annotate(r2); buffer.add(r2, 0.5)
    gaps = coverage_target - (coverage(official) + coverage(buffer))
    next_plan = active_sample(gaps, policy.progress_variance)
    lam = min(0.3, 0.1 * it)
    policy = awr_update(policy, mix(official, buffer, lam), beta)
    return policy, next_plan

def sar_annotate(traj):
    for t in range(len(traj)):
        k_a = stage_state_machine(traj.proprio[t], traj.task_family)
        if k_a.min_confidence < tau_conf:
            k_b = vlm_verifier(traj.frames[t], traj.language)
            k_hat = inverse_variance_fuse(k_a, k_b)        # 场景条件化 σ
        else:
            k_hat = k_a
        traj.Phi[t] = sum(W[k] * k_hat[k] for k in STAGES)
    traj.reward = gamma*shift(traj.Phi,-1) - traj.Phi + R_SUCC*(traj.Phi[-1] >= PHI_MAX)
    return traj

def awr_update(policy, dataset, beta):
    for batch in dataset.shuffle():
        A = batch.Phi_end - v_net(batch.s)                 # 进度增量 advantage
        w = clip(exp(A / beta), max=W_MAX)
        loss = -(w * log_pi(policy, batch.a | batch.o, batch.lang)).mean()
        loss.backward(); opt.step()                        # 加权 BC,保守无外推

class UniBotPolicy:                                        # 部署:unibot_submission 规范
    def metadata(self):
        return dict(control_space='ee',
                    obs_delta_indices={'observation.language': [0],
                        'observation.images.cam_right_wrist': [0],
                        'observation.images.cam_left_high': [-2, 0],
                        'observation.state.left_arm': [-2, 0], '...': '...'},
                    image_resize={'observation.images.cam_right_wrist': [240, 320]},
                    action_chunk_size=16, token=TOKEN)
    def get_action(self, obs):
        with self.lock:
            chunk = self.next_chunk or self.infer(obs)     # 异步流水线
            self.prefetch_async(obs)
        self.stage_monitor.update(obs, chunk)              # DCP/IDX 诊断因子
        return {'meta.token': TOKEN,
                'action.left_ee_pose_gripper_base': chunk.left,
                'action.right_ee_pose_gripper_base': chunk.right,
                'action.left_gripper': chunk.g_l, 'action.right_gripper': chunk.g_r,
                'action.pivot': chunk.pivot}
    def reset(self):
        self.stage_monitor.reset()
```

---

## 3. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| 状态机全量标注(32k) | ≈1h/32 核 | 纯 CPU 阈值谓词 |
| VLM 主动标注(≈30% 帧,1fps) | ≈0.5 GPU·天 | 7B+LoRA 批量推理 |
| AWR 单 run(3B VLA 1 epoch) | ≈0.33 GPU·天 | 加权 BC 同构;主实验 12 runs≈4 GPU·天 |
| DFW 单轮 | 500 ep 采集(≈10h)+重训 0.5 GPU·天 | 与评测时段错峰 |
| 部署推理(K=16 chunk) | chunk<150ms;流水线后等效每步<10ms | 可信度预算内(F155) |
| 参数/显存 | <3.2B+<50M | 底座+验证器 LoRA/V(s) 头/融合器 |
| R30 新增总算力 | ≈12 GPU·天(E91–E96) | P0 主线 E91→E92→E93 ≈6.5 |

---

## 4. 正确性论证

- **命题 92(SAR 保优与抗刷分)**:Φ 为当前物理状态的状态函数,F=γΦ(s′)−Φ(s) 为势函数差分,依据 Ng et al.(1999)不改变最优策略;摆动往返净奖励 (γ−1)Φ(s)<0,不可刷分。实测门 E92:ALIGN>0.9;刷分探针奖励增量<0.1%。
- **命题 93(AWR 单调改进)**:AWR 等价于加权 BC 的 EM 单调改进(Peng et al. 2019),分布内期望回报不劣于 BC 初始;β→∞ 退化均匀 BC。实测门 E93:AWR≥BC−1pp 且目标 +6pp。
- **命题 94(双通道融合误差界)**:通道误差独立时,逆方差融合方差 $(1/\sigma_A^2+1/\sigma_B^2)^{-1}\le\min(\sigma_A^2,\sigma_B^2)$;场景条件化 σ 实现人为干扰下视觉自动降权。实测门 E92:融合误差<50% 最优单通道。
- **命题 95(HER 有效条件)**:失败轨迹实际达到 g′,则 (s,a,g′) 为 g′ 有效正样本(Andrychowicz et al. 2017);fail-attr 分诊门过滤不可归因失败。实测门 E94:等量数据增益≥2×,伪正样本率<5%。

---

## 5. 实验设计(E91–E96,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E91 | SAR 标注器构建+一致性验证(1.0 GPU·天) | 奖励重标注地基 | 状态机一致率>90%,融合后>95% |
| E92 | 步骤分对齐校准+VLM 验证器+双通道消融(1.5 GPU·天) | 奖励口径与估计精度 | ALIGN>0.9;验证器 Pearson>0.75;融合误差<50% 单通道 |
| E93 | 重标注+AWR 主实验:BC/AWR/IQL×3 seeds(4.0 GPU·天) | 论文 C1 | 平均成功率 +6pp、步骤分 +8% vs BC;AWR≥BC−1pp |
| E94 | DFW 轮次迭代+HER 消融(3.0 GPU·天) | 数据采集闭环 | 每轮 +3pp;HER 增益≥2×;伪正样本率<5% |
| E95 | 部署栈 3 端口 24h 压测(1.0 GPU·天) | 接口可信度 | P99<200ms;波动<30ms;0 拒绝 |
| E96 | 五泛化维度分解+论文消融定稿(1.0 GPU·天) | 证据链完整 | 未见物品/干扰物 +8pp;消融表齐 |

---

## 6. 风险登记簿 v30(增量,继承 R29)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| R-SAR-1 官方步骤分口径未完全公开 | 校准过拟合 | 规则手册逐条核对+榜单公开后二次回归;退路:success+单调进度保守版 |
| R-SAR-2 精细任务阶梯拟合差 | 标注噪声 | 任务族子阶梯;退路:全局阶梯 |
| R-SAR-3 VLM 1fps 漏检瞬时阶段 | 标注漏检 | 状态机优先+事件插值;退路:降置信门 |
| R-DCP-1 VLM 画面捷径 | 验证器偏见 | 背景随机化+对抗探针;退路:纯状态机 |
| R-DCP-2 人为干扰场景误报 | 奖励错误 | 场景条件化 σ;退路:真值回放校验 |
| R-DFW-1 真机时长不足 | 飞轮断链 | 纯离线路线(E93 零真机);退路:测试时段回收 |
| R-DFW-2 HER 噪声 | 策略退化 | 分诊门+5% 抽检;退路:关闭 HER |
| R-AWR-1 AWR 增益不足 | C1 落空 | β 调度+w_max;退路:IQL/加权 BC |
| R-INF-1 共享后端延迟抖动 | 可信度扣分 | 异步流水线;退路:每端口独立进程 |
| R-INF-2 数据合规边界未确认 | 参赛资格 | 书面确认官方;退路:仅官方数据集 |
| R-INF-3 obs 键集过大 | 延迟波动 | 最小键集消融;退路:240×320 |
| 继承 R29 风险 | — | GPAL/BRF/JTC 系随冻结转赛后档案 |

---

## 7. 本轮结论

**一句话押注**:押注「奖励重标注即增强」——用与官方得分点满分 100 口径对齐的 SAR(状态机+VLM 双通道估计、势函数式抗刷分)把官方 32k 成功演示离线重标注为带稠密步骤奖励的轨迹,再以零真机成本的 AWR 离线强化,同时拉动成功率与步骤分,并直接构成论文核心贡献《Reward-Annotated Demonstrations》。

**最大风险**:官方步骤分口径未完全公开导致校准过拟合;重标注质量不足时 AWR 的 advantage 噪声放大策略偏差。**可观测前兆**:E91 一致率<90%;E92 探针下 Pearson 骤降;E93 AWR 不敌 BC;E94 伪正样本率>5%。退路:保守版 SAR→加权 BC→R28/R29 底座兜底。

**信息来源**(检索日期均为 2026-12-11):
- 官网首页/挑战赛/排行榜/运行记录:https://unibot.unitree.com (index/challenges/leaderboard/runs.html)——32 任务、32000 episodes/169h、得分点满分 100、榜单暂「Coming Soon」
- 参赛规则手册:https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh(中文)/ZNHIdaGx0oPOlBxNVxkcswqqnnh(英文)
- 提交接口规范:https://github.com/unitreerobotics/unibot_submission
- 数据集:https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 及任务子集样例 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- 榜首成功率 <30%:用户提供口径(F152),待官方榜单公开后核实
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V3-RL30 参赛创新研究(灵感循环 R30 · 论文创新点 / 数据采集 / 奖励设计)· session v4 · 第 30 轮

**本轮随机灵感词**:论文创新点、数据采集、奖励设计
**上一轮基础**:UB-V3-RL29(灵感词:通用机器人平台、基线复现、关节空间控制)。事实库 F1–F149、痛点 P-1~P-100、清单 I-1~I-54(活跃 45、冻结 2)、假设 A1–A115、协议 E0–E90、风险登记簿全部继承;本轮做「重新锚定→奖励重标注→数据飞轮」的深化与修剪。

**本轮核心洞察**:
1. **赛道错位校正(修剪 R29)**:R30 外部核查(F150–F158,检索日期 2026-12-11)确认赛制硬约束——单一本体 Unitree G1、标准化动作级 API(joint/ee 互斥、动作 chunk 顺序执行至下次调用)、N 台测试机随机顺序、每步响应延迟与动作统计规律计入结果可信度。R29 的 GPAL(跨本体抽象)对固定本体是零收益复杂度;JTC(1kHz 关节力矩 QP)无法穿过「位置级动作 chunk」接口,且会放大延迟抖动、损害可信度分。本轮将 I-52/I-54 冻结(工程积累保留作赛后扩展,清单不删除)、I-53 收窄为内部评测协议。
2. **<30% 天花板的归因转向「数据-监督信号」**:官方数据集为 32 任务×≈1000 episodes(合计 32000 条/169 小时),全部为成功演示——它只教「怎么做对」,5 类泛化维度(位置/干扰物/背景/未见物品/人为干扰)的失败模式在数据中近乎空白;榜首成功率 <30%(用户口径,榜单官方页面暂未公开,F152)说明单纯 BC 吸收 32k 演示已到顶。突破口不在更大模型,而在把监督信号从 0/1 成功改为与官方「得分点满分 100」步骤分对齐(F151)的稠密进度信号——这正是本轮灵感词「奖励设计」的用武之地。
3. **奖励重标注即增强(本轮最高杠杆)**:官方 32k episodes 均含 4 相机视频+全维本体感知(F157),可离线自动重标注逐帧「步骤进度」Φ——等价于把 169 小时演示变成 169 小时「带稠密奖励的轨迹」,再用 AWR(advantage-weighted regression,本质是保守的加权 BC)离线强化:零真机成本、无分布外动作风险。这是当前性价比最高、且可直接写成论文核心贡献的一步(工作名《Reward-Annotated Demonstrations: Step-Aligned Offline RL for Humanoid Tabletop Manipulation》)。
4. **论文贡献防线**:头部方案大概率同质化(开源 VLA+全量微调)。本轮三位一体贡献——(C1) 与官方步骤分对齐的 SAR 奖励重标注+AWR 离线强化;(C2) 状态机+VLM 双通道进度估计(解决 obs 无物体状态的奖励估计难题,F154);(C3) 失败分诊+HER 重标注数据飞轮——每一环独立可消融、直接映射赛制双指标(成功率+步骤分),且 C1/C2 产出的「奖励重标注数据集+验证器」本身是可复用工件。

**本轮新增结构**:
- **SAR (Step-Aligned Reward) 步骤对齐奖励**:9 级通用子任务阶梯(approach→align→pregrasp→grasp→lift→transport→place→release→settle);32 任务按 8 个任务族聚类(悬挂/插拔/摆放/堆叠/收纳/工具/拆解/精细)各配子阶梯;Φ(s)=Σ w_k κ_k(s) 由当前物理状态计算(抗刷分),w_k 用官方步骤分口径做单调约束回归校准;potential-based shaping F=γΦ(s′)−Φ(s) 保证不改变最优策略。
- **DCP (Dual-Channel Progress) 双通道进度估计**:通道 A=本体感知状态机(精确但「盲」,obs 无物体状态);通道 B=VLM 验证器(看得见物体但粗,主动标注仅用于状态机低置信帧);按场景逆方差融合,人为干扰场景自动降视觉信任。
- **DFW (Data Flywheel) 数据飞轮**:rollout→四类分诊(成功/近成功/可归因失败/不可归因失败)→HER 重标注+近成功稠密化→32×5 覆盖缺口网格驱动的主动采集→混训重训;真机不足时退化为「纯离线+测试时段数据回收」模式。
- **论文骨架**:题目暂定《Reward-Annotated Demonstrations: Step-Aligned Offline RL for Humanoid Tabletop Manipulation》;三个 claim 分别对应 E93/E92/E94 消融;对照基线:同 backbone 的 BC 全量微调、纯 success 奖励 offline RL、单通道进度估计。

**本轮新增假设(A116–A123)**:
- A116 状态机标注器与人工步骤标注一致率>90%,融合 VLM 校验后>95%(E91)
- A117 SAR 重标注+AWR 使 32 任务平均成功率比 BC +6pp、步骤分 +8%(E93)
- A118 SAR 累积奖励与官方步骤分口径 Pearson>0.9(E92)
- A119 VLM 验证器与人工进度评分 Pearson>0.75(E92)
- A120 双通道融合的进度估计误差比最优单通道低>50%(E92)
- A121 DFW 每轮迭代平均成功率 +3pp(E94)
- A122 HER 重标注使等量新数据的增益≥2×(E94)
- A123 部署栈 P99 单步延迟<200ms、波动<30ms,可信度零扣分(E95)

**轮次编号**:本轮记 **R30**。

## 0. 本轮方法

1. **增量核实(R30 外部核查,检索日期 2026-12-11)**——F150 官网确认 32 项真机桌面任务(抓取/放置/双手协调)、数据集 32000 episodes/169 小时、评测流程「提交模型→预约时段→平台自动连接真机→成功率+步骤分实时上榜」;F151 每任务设「得分点(满分 100)」步骤分制(挑战赛页 T00 卡片);F152 官网首页/排行榜/运行记录页当前显示「Coming Soon」,榜单未公开挂出,<30% 为用户提供口径;F153 提交接口规范:policy 类实现 metadata{control_space∈{joint,ee} 互斥, obs_delta_indices(声明观测键+帧堆叠), image_resize, action_chunk_size≥1, token}, get_action(obs)→动作 chunk, reset();F154 观测目录:4 相机(高位左右/腕部左右,480×640 RGB)+双臂关节[7]+EE 位姿[6]+夹爪[1]+下身[15]+语言指令(全 episode 不变),**无物体状态**;F155 部署要求:N 端口(8765 起)、共享后端需并发分发+状态隔离,每步延迟与动作统计规律计入结果可信度;F156 数据集为 HF collection「UniBot-V1 Challenge Dataset」32 个任务子集(每任务 0.97k–1.53k episodes),LeRobot v3.0 格式、AV1 480×640×3 30fps、Apache-2.0;F157 单任务规模(HangCup 例):1.04k episodes/194,564 帧/8.8GB,状态含 legs/torso/d435/waist/recomputed_ee_valid,Dex1 夹爪 5.5(开)→0.0(合);F158 unitreerobotics 另维护 UnifoLM-WLA/VLA-0/WMA-0 系列,官方自研路线可作对照基线。
2. **动态交叉校准(保留/修剪)**——修剪:I-52 GPAL 冻结(单本体赛制零收益)、I-54 JTC 冻结(位置级动作接口不符+延迟可信度风险)、I-53 BRF 降 P2(收窄为内部 32×5 评测协议,与官方 runs 机制对齐)。保留:SER++ 承载底座收敛为「开源 VLA(π0/GR00T 级,3B)微调+轻量任务头」,R27/R28 时序编码/记忆组件降为辅助;SAR/DCP/DFW 全部与底座解耦、即插即用。I-51 增量(F153/F155):异步 chunk 流水线(返回 K 步的同时后台推理下一 chunk)、N 端口共享后端+按端口状态隔离、最小 obs 键集、延迟稳定性守护。
3. **深化**:I-55 SAR+DCP(奖励设计)、I-56 离线强化管线(论文创新点 C1 载体)、I-57 DFW(数据采集)三条 P1 级清单新增(七字段全录);活跃 45→**46 项**(P0 9,P1 35,P2 2;冻结 4)。
4. **修剪与合规**:冻结计数 2→4;主干哈希不变,SAR/DCP 为标注与损失层增量、DFW 为数据管线增量、AWR 为训练目标增量,均不动底座结构。

## 1. 新增痛点(P-101~P-104)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-101 演示数据「只见成功」,泛化维度覆盖空白** | F156/F157(32k 全为成功演示)、F152(<30% 天花板) | 5 类泛化维度的失败模式(位置偏/干扰物/背景/未见物品/人为干扰)在官方数据中近乎空白;BC 只能内插训练分布,泛化维度成为失分主区 |
| **P-102 监督信号与评分函数错位** | F151(每任务得分点满分 100)、F152(双指标排序) | 训练用 0/1 稀疏成功信号,赛制按稠密步骤分+成功率综合排序;模型「做对最后一步才有梯度」,中间进度无监督,长时程任务(折叠/收纳/堆叠)中途漂移无法纠正 |
| **P-103 观测无物体状态,稠密奖励/进度估计缺输入** | F154(obs 目录无物体位姿/接触力) | 部署期无法从本体感知直接判定「抓没抓住/放没放准」,奖励与进度必须引入视觉估计;单通道(纯状态机或纯 VLM) either 盲 or 粗 |
| **P-104 头部方法同质化,接口延迟计入可信度** | F152、F155(延迟/动作统计规律随成绩公布) | 开源 VLA+全量微调难以构成论文贡献防线;共享后端并发下延迟抖动会直接损害结果可信度评分 |

## 2. 动态交叉分析(保留/弃用与理由)

- **SAR**:保留 BC 主干、底座结构与官方 32k 数据主库地位;弃用「纯 success 0/1 监督」「事件计数式奖励(重复摆动可刷分)」「EE 中心进度(无物体参照时退化)」。
- **DCP**:保留状态机的精确性优先地位;弃用「单一通道估计」「全帧 VLM 标注(成本失控)」「场景无关的固定融合权重」。
- **DFW**:保留官方数据主库+失败数据全量回收;弃用「失败轨迹丢弃」「均匀采集」「无分诊直接混入 buffer」。
- **继承修剪**:I-52/I-54 冻结理由如核心洞察 1;两者退路(手写绑定/纯任务空间)同时退役,不影响 R30 主线。

## 3. 清单条目 I-55/I-56/I-57(七字段全录)

**I-55 SAR+DCP(步骤对齐奖励+双通道进度估计)** [P1]
- **动机**:P-102、P-103;F151(得分点满分 100 步骤分制)、F154(obs 无物体状态)、F152(双指标排序)。
- **与现有方案的差异**:现有训练仅 0/1 成功监督;SAR 把监督信号对齐官方评分口径(9 级阶梯+单调权重回归),Φ 为当前物理状态函数(抗刷分),potential-based shaping 保优;DCP 以「状态机为主、VLM 补盲、逆方差按场景融合」解决无物体状态下的进度估计,替代纯视觉或纯本体单通道。
- **技术可行性**:状态机规则库基于 proprio 阈值(EE-目标距离由数据集 EE 位姿+演示视频标注粗校准)、可微难度低;VLM 验证器用 7B 级开源 VLM+LoRA,输入腕部+高位相机 1fps 抽帧;权重校准为带单调约束的最小二乘,凸问题。
- **所需资源**:数据=官方 32k(主库)+500 条人工步骤标注(校准/验证);算力=E91 1.0 GPU·天+E92 1.5 GPU·天;模型增量=状态机规则库<800 行+VLM LoRA<30M+融合器<5M。
- **落地步骤**:S1 32 任务→8 任务族聚类与子阶梯设计(E91)→S2 状态机规则库+全量自动标注(E91)→S3 VLM 验证器 LoRA(主动标注低置信帧)(E91)→S4 权重校准与步骤分对齐回归(E92)→S5 双通道融合消融(E92)。
- **风险**:R-SAR-1 官方步骤分口径未完全公开(仅 T00 示例+规则手册)导致校准过拟合;R-SAR-2 精细任务(ZipUp/SpellRobot)阶梯拟合差;R-DCP-1 VLM 画面捷径;R-DCP-2 人为干扰场景状态机误报。

**I-56 奖励重标注+AWR 离线强化(论文 C1 载体)** [P1]
- **动机**:P-101、P-102;F156/F157(32k 全成功演示+完整 proprio/视频可离线重标注)、命题 92/93(保优+单调改进)。
- **与现有方案的差异**:社区常规是「BC 全量微调」;本条把 32k 演示重标注为带稠密 Φ 奖励的轨迹后,用 AWR(加权 BC,保守、无分布外动作)离线强化——「奖励重标注即增强」,零真机成本、零接口风险;与 IQL/CQL 相比无 Q 函数外推风险,与 RL 微调相比无真机依赖。
- **技术可行性**:AWR 即加权 BC,训练管线与 BC 完全同构仅加样本权重;V(s) 回归头<10M;β 与 w_max 调度成熟;3B VLA 单 epoch≈0.33 GPU·天。
- **所需资源**:数据=I-55 产出的奖励重标注数据集;算力=E93 **4.0 GPU·天**(BC/AWR/IQL×3 seeds≈12 runs);存储≈+120GB(重标注元数据)。
- **落地步骤**:S1 V(s) 头与 advantage 计算(E93)→S2 AWR 主实验 3 seeds(E93)→S3 与 IQL/纯 success RL 对照(E93)→S4 任务族分解分析(E96)→S5 论文消融表定稿(E96)。
- **风险**:R-AWR-1 AWR 增益不足(β 敏感);R-AWR-2 重标注噪声经 advantage 放大;R-AWR-3 算力超预算(砍 seeds 至 2)。

**I-57 DFW 数据飞轮(数据采集)** [P1]
- **动机**:P-101;F152(泛化维度失分)、F155(测试时段可回收数据);HER(Andrychowicz 2017)先例。
- **与现有方案的差异**:常规是「官方数据一锤子买卖」;DFW 构建部署→采集→分诊→重标注→缺口驱动采集→混训的闭环,失败数据(尤其可归因失败)经 HER 转为替代目标正样本;覆盖率缺口(32 任务×5 泛化维度网格)驱动主动采集,替代均匀采集;无自有 G1 时退化为「测试时段数据回收+纯离线」模式,与 I-56 兼容。
- **技术可行性**:分诊器复用 I-55 的 SAR+DCP(进度终值即可判类);HER 重标注对 pick-place 族天然成立;混训比例调度(0.1→0.3)经验成熟;采集依赖自有 G1 或评测时段回收,均为增量工程。
- **所需资源**:数据=每轮 500 episodes 采集预算;算力=E94 **3.0 GPU·天**(2 轮迭代+HER 消融);人力=每轮 1 天遥操作/复盘。
- **落地步骤**:S1 分诊器接入(E94)→S2 HER 重标注算子(E94)→S3 覆盖缺口网格与主动采集计划(E94)→S4 轮次迭代实验(E94)→S5 泛化维度分解验证(E96)。
- **风险**:R-DFW-1 无自有 G1/真机时长不足;R-DFW-2 HER 噪声污染 buffer;R-DFW-3 主动采集加剧分布偏移(与均匀 1:1 混合缓解)。

## 4. 形式化定义

### 定义 35(步骤对齐奖励 SAR)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\mathcal{K}=\{K_0,...,K_8\}$ | 9 级子任务阶梯 | approach/align/pregrasp/grasp/lift/transport/place/release/settle |
| $\kappa_k(s)\in\{0,1\}$ | 阶段谓词 | 由估计状态 $\hat{s}=(\text{proprio}, \text{VLM 物体跟踪})$ 计算,任务族子阶梯允许替换/插入 |
| $\Phi(s)=\sum_k w_k \kappa_k(s)$ | 进势函数 | $w$ 满足单调约束 $w_0\le...\le w_8$,与官方步骤分口径做约束最小二乘校准 |
| $F(s,s')=\gamma\Phi(s')-\Phi(s)$ | potential-based shaping | 不改变最优策略(Ng et al. 1999);Φ 为状态式,重复摆动不累积奖励(抗刷分) |
| $r = F(s,s') + r_{succ}\mathbb{1}[s'=s_{succ}]$ | 总奖励 | 终局成功大额 bonus |
| $\text{ALIGN}(R_{cum}, S_{step})$ | 步骤分对齐度 | 累积奖励与官方步骤分的 Pearson 相关,校准目标 >0.9 |

### 定义 36(双通道进度估计 DCP)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\kappa^{A}$ | 通道 A:本体感知状态机 | 精确但盲(无物体状态);输出各阶段置信 $c^A_k$ 与方差 $\sigma^A_k$ |
| $\kappa^{B}=\text{VLM}_\theta(I_{wrist}, I_{high}, \ell)$ | 通道 B:VLM 验证器 | 7B 级+LoRA;1fps 主动标注(仅状态机低置信帧, $\min_k c^A_k<\tau_{conf}$ 触发) |
| $\hat{\kappa}_k=\frac{\kappa^A_k/\sigma^{A2}_k+\kappa^B_k/\sigma^{B2}_k}{1/\sigma^{A2}_k+1/\sigma^{B2}_k}$ | 逆方差融合 | $\sigma$ 按场景(标准/干扰物/人为干扰)校准;人为干扰场景 $\sigma^B$ 自动放大 |
| $\epsilon_{fuse}$ | 融合误差界 | 两通道误差不相关时,逆方差融合误差≤最优单通道(命题 94) |

### 定义 37(数据飞轮算子 DFW)——新增

| 符号 | 含义 | 备注 |
|---|---|---|
| $\chi(\tau)\in\{$succ, near, fail-attr, fail-noise$\}$ | 四类分诊 | 依据 $\Phi$ 终值与末段斜率;near=Φ 终值≥0.7 但未成功 |
| $\rho(\tau): \tau\to\tau'$ | HER 重标注 | 以实际达成目标 $g'$ 替换原目标,失败轨迹转为 $g'$ 的正样本;权重 0.5 |
| $C\in\mathbb{N}^{32\times5}$ | 覆盖缺口网格 | 任务×泛化维度;缺口 $U=C^*-(C_{official}+C_{buffer})$ |
| $a(s)=\tilde{u}(s)\cdot\tilde{e}(s)$ | 主动采集打分 | 缺口归一化×模型不确定性(进度头方差) |
| $\lambda_t$ | buffer 混训比例 | $\min(0.3,\ 0.1t)$,官方数据权重恒为 1 |

## 5. 算法步骤

### 离线阶段

```
T1. SAR 标注器构建(E91):
    32 任务→8 任务族聚类,各配 9 级子阶梯变体;
    状态机规则库:proprio 阈值谓词(EE-目标距离/夹爪开度/高度变化/物体区域);
    全量 32k 自动标注(32 核并行,≈1h);低置信帧(≈30%)VLM 主动标注(≈0.5 GPU·天);
    500 条人工抽检:状态机一致率>90%、融合后>95% 才放行;

T2. 校准与验证(E92):
    w_k 单调约束最小二乘:对齐官方「得分点满分 100」锚点(规则手册逐条核对+T00 示例);
    VLM 验证器校准:与人工进度评分 Pearson>0.75;对抗探针集(背景替换/贴纸)筛查画面捷径;
    双通道 vs 单通道消融:干扰物/人为干扰场景分报告;

T3. 奖励重标注+AWR(E93):
    全量 32k 重标注为 (o, a, Φ, r) 轨迹库;
    V(s) 回归头训练;AWR: w=clip(exp(A/β), w_max),加权 BC 更新 3 seeds;
    对照:BC 全量微调 / 纯 success offline RL / IQL;

T4. 部署栈压测(E95):
    ee 控制空间+最小 obs 键集;K=16 chunk;异步流水线;3 端口共享后端 24h 连跑;
    P99<200ms、波动<30ms、0 ACTION REJECTED;
```

### 在线阶段(Python伪代码)

```python
def flywheel_iteration(policy, buffer, budget=500):
    rollouts = deploy_and_collect(policy, budget)          # 自有 G1 或测试时段回收
    for r in rollouts:
        kind = triage(r, dcp_monitor)                      # χ(τ):四类分诊
        if kind in ('success', 'near'):
            r.reward = sar_annotate(r)                     # SAR 逐帧重标注
            buffer.add(r, weight=1.0 if kind == 'success' else 0.8)
        elif kind == 'fail_attr' and r.achieved_goal is not None:
            r2 = her_relabel(r)                            # 失败→替代目标正样本
            r2.reward = sar_annotate(r2)
            buffer.add(r2, weight=0.5)
        # fail-noise: 丢弃并计入采集复盘
    gaps = coverage_target - (coverage(official) + coverage(buffer))   # 32×5 网格
    next_plan = active_sample(gaps, policy.progress_variance)          # 缺口×不确定性
    policy = awr_update(policy, mix(official, buffer, lam=min(0.3, 0.1*iter)), beta)
    return policy, next_plan

def sar_annotate(traj):                                    # 定义35/36 的落地
    for t in range(len(traj)):
        k_a = stage_state_machine(traj.proprio[t], traj.task_family)   # 通道A
        if k_a.min_confidence < tau_conf:
            k_b = vlm_verifier(traj.frames[t::1], traj.language)       # 通道B(1fps)
            k_hat = inverse_variance_fuse(k_a, k_b)                    # 场景条件化 σ
        else:
            k_hat = k_a
        traj.Phi[t] = sum(W[k] * k_hat[k] for k in STAGES)             # 状态式 Φ,抗刷分
    traj.reward = gamma * shift(traj.Phi, -1) - traj.Phi \
                  + R_SUCC * (traj.Phi[-1] >= PHI_MAX)
    return traj

class UniBotPolicy:                                        # 部署:符合 unibot_submission 接口(F153/F155)
    def metadata(self):
        return dict(control_space='ee',                    # 与训练/数据空间一致
                    obs_delta_indices={'observation.language': [0],
                        'observation.images.cam_right_wrist': [0],
                        'observation.images.cam_left_high': [-2, 0],
                        'observation.state.left_arm': [-2, 0], ...},   # 最小键集
                    image_resize={'observation.images.cam_right_wrist': [240, 320]},
                    action_chunk_size=16, token=TOKEN)
    def get_action(self, obs):
        with self.lock:
            chunk = self.next_chunk or self.infer(obs)     # 异步流水线:后台已备则直取
            self.prefetch_async(obs)                       # 返回 K 步同时推理下一 chunk
        self.stage_monitor.update(obs, chunk)              # DCP 进度/IDX 诊断因子
        return {'meta.token': TOKEN, 'action.left_ee_pose_gripper_base': chunk.left,
                'action.right_ee_pose_gripper_base': chunk.right,
                'action.left_gripper': chunk.g_l, 'action.right_gripper': chunk.g_r,
                'action.pivot': chunk.pivot}
    def reset(self):
        self.stage_monitor.reset()                         # 每 episode 隔离状态
```

## 6. 复杂度分析

| 项目 | 量级 | 说明 |
|---|---|---|
| 状态机全量标注(32k) | ≈1h/32 核 | 纯 CPU 阈值谓词,<2min/episode 单核 |
| VLM 主动标注(低置信≈30% 帧,1fps) | ≈0.5 GPU·天 | 7B+LoRA,批量抽帧推理 |
| AWR 单 run(3B VLA 1 epoch) | ≈0.33 GPU·天 | 加权 BC,与 BC 同构;主实验 12 runs≈4 GPU·天 |
| DFW 单轮迭代 | 采集 500 ep(≈10h 自主/遥操作)+重训 0.5 GPU·天 | 与评测时段错峰 |
| 部署推理(3B VLA,K=16) | chunk<150ms;异步流水线后等效每步<10ms | 位于可信度预算内(F155) |
| 参数/显存 | <3.2B+<50M | VLA 底座+验证器 LoRA/V(s) 头/融合器 |

## 7. 正确性论证

- **命题 92(SAR 保优与抗刷分)**:Φ 为当前物理状态的状态函数,shaping F=γΦ(s′)−Φ(s) 由势函数差分构成,依据 Ng et al.(1999)不改变最优策略;重复摆动产生的 (s,s′) 往返对奖励净贡献为 (γ−1)Φ(s)<0,无法刷分。实测门 E92:ALIGN>0.9;刷分探针(注入摆动轨迹)奖励增量<0.1%。
- **命题 93(AWR 单调改进)**:AWR 等价于对加权 BC 的 EM 单调改进(Peng et al. 2019),在数据覆盖训练分布内时,策略期望回报不劣于 BC 初始;β→∞ 退化为均匀 BC,β→0 退化为贪心加权。实测门 E93:AWR 3 seeds 平均成功率不低于 BC−1pp 且目标 +6pp。
- **命题 94(双通道融合误差界)**:设两通道误差独立、方差 $\sigma_A^2,\sigma_B^2$,逆方差融合估计的方差为 $(1/\sigma_A^2+1/\sigma_B^2)^{-1}\le\min(\sigma_A^2,\sigma_B^2)$,即融合不劣于最优单通道;场景条件化 σ 保证人为干扰场景下视觉通道自动降权。实测门 E92:融合误差比最优单通道低>50%。
- **命题 95(HER 重标注有效条件)**:失败轨迹 τ 实际达到状态 g′(achieved goal),则 (s,a,g′) 为目标 g′ 的有效正样本(Andrychowicz et al. 2017 的 replay buffer 分布论证);分诊门 fail-attr(Φ 末段斜率>0 且存在稳定 held 状态)过滤不可归因失败,使 buffer 中伪正样本率<5%。实测门 E94:开启 HER 后等量新数据增益≥2×,人工抽检伪正样本率<5%。

## 8. 实验设计(E91–E96,判定门)

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E91 | SAR 标注器构建+一致性验证(1.0 GPU·天) | 奖励重标注地基 | 状态机一致率>90%,融合后>95%(500 条人工抽检) |
| E92 | 步骤分对齐校准+VLM 验证器+双通道消融(1.5 GPU·天) | 奖励口径与估计精度 | ALIGN>0.9;验证器 Pearson>0.75;融合误差<50% 单通道 |
| E93 | 奖励重标注+AWR 主实验:BC vs AWR vs IQL×3 seeds(4.0 GPU·天) | 论文 C1 主张 | 平均成功率 +6pp、步骤分 +8% vs BC;AWR≥BC−1pp(单调性) |
| E94 | DFW 轮次迭代+HER 消融(3.0 GPU·天) | 数据采集闭环 | 每轮 +3pp;HER 使等量数据增益≥2×;伪正样本率<5% |
| E95 | 部署栈 3 端口 24h 压测(1.0 GPU·天) | 接口可信度 | P99<200ms;波动<30ms;0 ACTION REJECTED |
| E96 | 五泛化维度分解评测+论文消融定稿(1.0 GPU·天,复用 I-53 内部协议) | 论文 C1/C2/C3 证据链 | 未见物品/干扰物维度 +8pp;消融表完整 |

优先级:E91→E92→E93 为 P0 主线(奖励重标注即增强);E94/E95 为 P1;E96 随榜单/runs 公开后补充外部对照。

## 9. 风险登记簿 v30(增量,继承 R29)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-SAR-1 官方步骤分口径未完全公开**(仅 T00 示例+Feishu 规则手册) | 校准过拟合假设口径 | 规则手册逐条核对+榜单/runs 公开后二次回归;退路:仅 success+单调进度奖励 |
| R-SAR-2 精细任务(ZipUp/SpellRobot)9 阶段拟合差 | 标注噪声 | 任务族聚类子阶梯;退路:全局阶梯 |
| R-SAR-3 VLM 1fps 遗漏瞬时阶段 | 标注漏检 | 状态机优先+事件插值;退路:降置信门 |
| R-DCP-1 VLM 画面捷径(背景/桌面纹理) | 验证器偏见 | 背景随机化+对抗探针集;退路:纯状态机 |
| R-DCP-2 人为干扰场景状态机误报 | 奖励错误 | 场景条件化 σ(视觉自动降权);退路:人工干扰场景仅用真值回放校验 |
| R-DFW-1 无自有 G1/真机时长不足 | 飞轮断链 | 纯离线路线(E93 零真机);退路:测试时段回收数据 |
| R-DFW-2 HER 噪声污染 buffer | 策略退化 | 分诊门+5% 人工抽检;退路:关闭 HER |
| R-AWR-1 AWR 增益不足(β 敏感) | C1 落空 | β 调度+w_max 裁剪;退路:IQL 或纯加权 BC |
| R-INF-1 共享后端延迟抖动损害可信度 | 结果可信度扣分 | 异步 chunk 流水线;退路:每端口独立进程(内存换稳) |
| R-INF-2 规则对自采/外部数据合规边界未确认 | 参赛资格风险 | 报名时向 challenge_support@unitree.com 书面确认;退路:仅官方数据集 |
| R-INF-3 obs 键集过大传输延迟 | 延迟波动 | 最小键集消融;退路:240×320 降采样 |
| 继承 R29 风险(R-GPAL/BRF/JTC 系列随冻结转入赛后档案) | — | 保持原有退路文档 |

## 10. 本轮结论

**一句话押注**:押注「奖励重标注即增强」——用与官方得分点满分 100 口径对齐的 SAR(状态机+VLM 双通道估计、势函数式抗刷分)把官方 32k 成功演示离线重标注为带稠密步骤奖励的轨迹,再以零真机成本的 AWR 离线强化,同时拉动成功率与步骤分,并直接构成论文核心贡献《Reward-Annotated Demonstrations》。

**最大风险**:官方步骤分口径(得分点定义)未完全公开,权重校准可能过拟合我们对 T00 示例与规则手册的解读,E92 的 ALIGN>0.9 门外还须防「对齐了错误口径」;AWR 的 +6pp 假设依赖重标注质量,若状态机一致率跌破 90%,advantage 噪声将放大而非改善策略。**可观测前兆**:E91 人工抽检一致率<90%;E92 对抗探针下验证器 Pearson 骤降;E93 AWR 不敌 BC;E94 伪正样本率>5%。退路:口径不确定时 SAR 退化为「success+单调进度」保守版;AWR 退化为加权 BC;DFW 退化为纯离线+测试时段回收;R28/R29 底座继续兜底。
<!-- IDEA:END -->
