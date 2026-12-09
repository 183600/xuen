# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- ARTIFACT:START -->
# UB-V3-RL13 产物:UniBot-V1 参赛创新点清单 v13(R13 · 视觉感知 / 语音交互 / 视觉问答)

## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F89–F100 为本轮(检索日期 2026-12-09)公开来源核查;F1–F88 继承 R1–R12,本轮只做复核,不重复展开。
- **内部事实**:F77–F80 是内部探针/模拟结果,不是官方公开数据;引用时标注「内部」。
- **工作假设**:用户提供的「榜首成功率<30%」无法从公开榜单核实(官网 leaderboard/runs 均为 Coming Soon),本轮仅作为战略假设,不作为事实。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R12;本轮记 **R13**。
- **计数**:R12 活跃 23 项;本轮退役 I-25(按 R12 约定,E31 未跑),新增 I-29(SAVV,P0)/I-30(LIR,P1)→ 活跃 **24 项**(核心 24,无观察位)。
- **本轮主线**:R12 的 MPT 是「度量孪生」(放得准不准、稳不稳);R13 的 SAVV 是「语义孪生」(任务完成没有、该不该停、失败退哪步)。二者共用基座/物体 ID,不互相替代。

---

## 1. 事实库 v13

### 1.1 本轮新增/复核事实(F89–F100)

| ID | 公开事实 | 来源 |
|---|---|---|
| **F89** | 官网 leaderboard/runs 仍为「即将发布 / Coming Soon」;2026-07 媒体称首批评测结果预计 Q3 公布,但截至 2026-12-09 仍无公开排名/成功率/top 方案;「榜首<30%」无法独立核实,继续作为工作假设 | https://unibot.unitree.com/leaderboard.html ;https://unibot.unitree.com/runs.html ;https://post.smzdm.com/p/aom7nmp7/ |
| **F90** | 一个 policy 类:`metadata`/`get_action(obs)`/`reset()`;`observation.language` 是单个 `str`,episode 内不变;观测仅 4 路 RGB + 双臂关节/EE/夹爪/下机身;**无音频、无深度、无力/触觉**;`action_chunk_size≥1`;token 双校验;N 台机器人连续端口 8765..;逐步记录延迟/波动/动作统计 | https://github.com/unitreerobotics/unibot_submission |
| **F91** | 32 个 HF 数据集;单任务约 0.97k–1.53k 段,合计约 33k 段(逐 `info.json` 求和 33,276);LeRobot v3;G1+Dex1;4 相机 640×480@30fps;Apache-2.0;公开卡片未见子目标/失败标签 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| **F92** | VLA-0:Qwen2.5-VL-7B;VLM-Base 在通用图文 VQA + 开源机器人数据上微调,再挂 action head;12 类任务;单策略;LIBERO 平均 98.7;CC BY-NC-SA | https://github.com/unitreerobotics/unifolm-vla ;https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base ;https://huggingface.co/unitreerobotics/UnifoLM-VLM-Base |
| **F93** | WLA-1.0:6B;ER-1-4B 具身推理骨干 + MMDiT flow action expert;64 任务;Apache-2.0;WLA-1.0-Base 2026-09-28 发布;支持 action expert 微调/LoRA;数据清单含 UniBot-V1 | https://github.com/unitreerobotics/unifolm-wla ;https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base |
| **F94** | Guardian:VQA 形式化失败检测,成功 91%/失败 76%,「对象状态/放置错误」仅 61%;RoboJev:27B 成功 judge,域内 95.2% balanced acc、0.993 AUROC,跨域 0.890 AUROC;Progress Probes:VLA 激活线性探针,只用成功演示,AUROC≈0.78,比外部 VLM 监控快 5×–20,000×;PROVE:VLM judge 与人类一致率 86.12%,仿真谓词 69.09%;ViFailback:58,128 VQA 对,恢复提升 22.2%;Phantom Success:成功检查器本身有假成功/静默失败 | https://arxiv.org/abs/2512.01946 ;https://arxiv.org/abs/2610.33718 ;https://arxiv.org/abs/2610.31613 ;https://arxiv.org/abs/2611.33733 ;https://arxiv.org/abs/2512.02787 ;https://arxiv.org/abs/2611.25179 |
| **F95** | LIBERO-Para:改述导致 22–52pp 下降,对象级词汇变化是主因,80–96% 失败在规划层;Rephrase Before You Act:10–20 条规则、不重训,未见任务相对 +16–27%;RoVLA/GSR/APT:指令一致性、语义重绑定、action expert 预训练;多语言评测 30–50% 下降,navigation 占失败 53% | https://arxiv.org/abs/2603.28301 ;https://arxiv.org/abs/2610.10526 ;https://arxiv.org/abs/2605.19678 ;https://arxiv.org/abs/2608.02497 ;https://arxiv.org/abs/2606.12366 ;https://aclanthology.org/2026.acl-long.2066 |
| **F96** | ERVLA:显式 CoT 当自回归 action prefix 会复合误差/延迟,有效的是把语言推理落到具体动作/图像空间;HALO/CoT-VLA:文本推理+视觉子目标有效,但仍需与动作联合优化 | https://arxiv.org/abs/2606.03784 ;https://arxiv.org/abs/2602.21157 ;https://openaccess.thecvf.com/content/CVPR2025/papers/Zhao_CoT-VLA_Visual_Chain-of-Thought_Reasoning_for_Vision-Language-Action_Models_CVPR_2025_paper.pdf |
| **F97** | SoM:编号掩码显著提升 VLM grounding;clutter-robust 工作用 object-centric + SoM;MOKA 用 mark-based VQA 做 affordance;TrySee 用动态掩码把验证准确率 +19.5pp | https://arxiv.org/abs/2310.11441 ;https://arxiv.org/abs/2512.22519 ;https://arxiv.org/abs/2610.35687 ;https://arxiv.org/abs/2403.03174 |
| **F98** | 32 任务覆盖放置/插入/铰接/可变形/双臂;多阶段长程任务占相当比例;公开数据以成功轨迹为主,未见到子目标/失败标签;需要自动阶段分割与负例合成 | F91 + 任务名/数据卡 |
| **F99** | 飞书手册需登录/JS;步骤分公式、单模型定义、延迟上限、是否允许深度/3D/离线仿真、N 值均未公开;需邮件确认 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |
| **F100** | 未发现其他同名 UniBot 赛事;Unitree 另有「世界物理AI大赛」,UniBot 是其中挑战赛;继续按 Unitree UniBot 展开 | https://www.unitree.com/cn/challenge/World_Physical_AI_Competition |

> 以上检索日期均为 **2026-12-09**。F89/F99 的不确定性直接决定本轮所有合规结论都必须挂「待规则确认」。

### 1.2 继承核心事实(压缩版;F1–F88)

| 项 | 事实 | 来源 |
|---|---|---|
| 任务/规模 | 32 项真实世界桌面操作;32,000 演示;169 小时;成功率+步骤分自动计算、综合排名 | https://unibot.unitree.com/challenges.html |
| 观测/动作 | 4 路 RGB(左右高位+左右腕部,480×640×3 uint8)、双臂关节、EE 位姿、夹爪、下机身、语言;动作含夹爪/pivot/双臂关节或 EE 位姿;`action_chunk_size≥1`;joint/ee 互斥 | https://github.com/unitreerobotics/unibot_submission |
| 多机/合规 | N 台机器人随机顺序;连续端口 8765..8765+N−1;端口数必须等于 N;共享后端须并发+状态隔离;token 在 metadata 与每步双重校验;逐步记录延迟/波动/动作统计 | 同上 |
| 数据 | 32 个 HF 数据集,约 33,276 段;LeRobot v3;G1+Dex1;4 相机 640×480@30fps;Apache-2.0;成功轨迹为主 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| 基座 | VLA-0(Qwen2.5-VL-7B,VQA 原生,CC BY-NC-SA);WLA-1.0(6B,64 任务,Apache-2.0,Base 2026-09-28) | F92/F93 |
| 双指标 | 官方同时计成功率与步骤分;重试提成功率但拖步骤分;早停省步数但假成功扣成功率 | F89/F90 |

**32 任务清单(按数据集名)**:

| # | 任务 | # | 任务 | # | 任务 | # | 任务 |
|---|---|---|---|---|---|---|---|
| 1 | HangCup | 2 | ArrangePlates | 3 | ArrangeTestTubes | 4 | ZipUp |
| 5 | ColorArrangement | 6 | Unlock | 7 | DisconnectEthernet | 8 | ConveyorSorting |
| 9 | FruitCollection | 10 | FoldTowel | 11 | OrganizeBookshelf | 12 | FruitSorting |
| 13 | SpellRobot | 14 | OrganizePencilCase | 15 | OrganizeStationery | 16 | StackBowls |
| 17 | StoreCups | 18 | OrganizeTools | 19 | PackDoll | 20 | PackBag |
| 21 | PackPhone | 22 | StoreEarphones | 23 | StorePaddle | 24 | PaperCupStacking |
| 25 | PickOutBatteries | 26 | ToolboxStorage | 27 | PlugCharger | 28 | SyringeWaterTransfer |
| 29 | PlugInEthernet | 30 | PlacePhotoFrame | 31 | RemovePinnedNote | 32 | PourOutMedicine |

**任务族归类(按任务名,官方未给分类)**:刚性放置/堆叠/收纳 22;插入/连接 3(PlugCharger、PlugInEthernet、DisconnectEthernet);铰接/精细 4(ZipUp、Unlock、RemovePinnedNote、HangCup);可变形/包装 3(FoldTowel、PackDoll、PackBag)。约 **25/32** 涉及放置/入位终局——这是 R12 MPT 的覆盖面,也是 R13 SAVV 的主要验证场景。

---

## 2. 痛点 v13(P-43~P-48,继承 P-1~P-42)

| 痛点 | 证据 | 失败模式 | 本轮对策 |
|---|---|---|---|
| **P-43 语义成功不可观测** | F90/F91/F94 | API 无 reward/成功信号;成功-only 数据;VLM judge 对「对象状态/放置错误」只有 61%;模型可能「做完了但不知道」或「没做完就停」 | I-29 SAVV:checklist+grounded VQA+progress probe+校准融合 |
| **P-44 成功率-步骤分错位** | F89/F90 | 早停省步数但假成功扣成功率;重试提成功率但拖步骤分;需要校准的 `q_success` 与风险敏感阈值 | I-29 命题 11;E38 双指标闸门;PSV 一次恢复上限 |
| **P-45 长程多阶段无子目标标签** | F91/F96/F98 | 多阶段任务多;公开数据无子目标/失败标签;把 CoT 当 action prefix 会复合误差/延迟 | 自动阶段分割+checklist;旁路 progress/verification;不做 action prefix |
| **P-46 指令文本敏感/歧义** | F95 | 改述 22–52pp、多语言 30–50% 下降;对象词汇是主因;干扰物/未见物体下指代歧义;API 无音频,语音只能走文本侧 | I-30 LIR:改述/ASR 噪声+一次 canonicalization+属性 VQA 消歧;否则并入 I-18 |
| **P-47 校验算力/延迟/单模型** | F90/F94/F99 | 每步跑 27B/8B judge 不可行;N 端口并发;外部 judge 可能被认定为第二模型 | 共享骨干/头、低频 VQA、probe 快路径、热降级;规则不明时退 probe-only/仅 episode 末 |
| **P-48 任务族异质性** | F98 | 放置、插入、折叠、铰接、倾倒、双臂的「完成」定义不同;单一 VQA prompt 覆盖不足 | 按任务族生成 checklist 模板;覆盖度指标;按族校准与回退 |

---

## 3. 假设区 v13(A35–A39,继承 A1–A34)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A35** | SAVV 离线可用:grounded VQA+probe+融合在 8–12 任务上 AUROC≥0.90、balanced acc≥0.85、ECE≤0.10、FPR≤5%、子目标 acc≥0.85、probe AUROC≥0.80、VQA 增量 p99≤30ms | 中 | E37 | probe-only;或仅 episode 末校验 |
| **A36** | LIR 能显著降低改述敏感:相对 canonical 下降≤10pp、歧义消解≥0.9、canonical 不回退>2pt | 中 | E39 | 并入 I-18,不做推理时改写 |
| **A37** | SAVV 在线同时改进成功率与步骤分:+3pt 成功率、−5% 步数、false stop≤2%、恢复≥50%、p99≤150ms、抖动<20ms | 中 | E38/E40 | 关闭早停,仅做 failure detection |
| **A38** | SAVV 在五轴压力下可校准:FPR≤8%、FNR≤20%、主动 re-look 增益≥2pt、成本≤1 步/子目标 | 中 | E41 | VQA 只做 failure detection |
| **A39** | SAVV 可在单模型/单工件内落地:共享骨干/头或零样本,不引入第二策略;p99 达标 | 中低(规则未明) | E37/E40 + 规则确认 | probe-only;零样本;仅 episode 末 |

> 继承假设中,A23–A26 已通过;A27–A30 仍挂 E28–E31;A12–A15 仍挂 E9/E16/E17/E18;A31–A34(MPT)仍挂 E32–E36。E31 未跑,I-25 按 R12 约定退役。R13 不重新裁决这些,只在其上叠加 SAVV/LIR。

---

## 4. 基线 v13(BL-22~BL-26)

| 基线 | 定义 | 用途 |
|---|---|---|
| **BL-22** | R12 完整栈:MPT(M3D+R2S-PT+PSV)+R11 仲裁/治理/评分,**无 SAVV/LIR** | R13 归因基线;注意它本身仍未经 E32–E36 验证,只作内部对照 |
| **BL-23** | BL-22 + 线性 progress probe(仅高频廉价监控,无 VQA) | 隔离 probe 贡献 |
| **BL-24** | BL-22 + 零样本 grounded VQA(仅阶段边界/episode 末) | 隔离 VQA 贡献 |
| **BL-25** | BL-22 + SAVV(probe+VQA+校准融合+风险敏感早停+有界恢复) | SAVV 全栈 |
| **BL-26** | BL-25 + LIR(canonicalization+改述/歧义) | 隔离语言支线 |
| 外部参考 | 微调 WLA-1.0-Base / VLA-0;π0.5/GR00T-N1.5 只作文献对照 | 不承诺跑;用于基座选择 |

> 归因设计:E38 跑 5 臂(BL-22/23/24/25/26)×8 任务×30 episode;若算力只允许两臂,先 BL-22 vs BL-25,再补 BL-23。BL-22 是「MPT 但无语义校验」,正好检验 SAVV 的增量。

---

## 5. 创新点清单 v13

### 5.1 I-29 SAVV:Self-Ask Visual Verification 自问自答视觉校验【P0 · 新核心】

**动机**：R12 的 MPT 把「放置」做成了可计算的度量问题,但 32 项任务的官方指标是成功率+步骤分,而成功信号在 API 中不可见、训练数据几乎全是成功轨迹、VLM judge 对「对象状态/放置错误」只有 61%。因此真正稀缺的不是更大的 VLA,而是一个**可校准地回答「任务完成了吗、现在该停吗、失败退哪步」的语义校验层**。

**直觉**：传统 RLHF 把成功判定留给奖励模型，但在桌面操作中成功信号全被遮蔽（API 不提供 reward）。SAVV 用视觉问答在「放得对」的基础上，继续判断「放得对不、放得稳不、放得够不」——这正是「课程学习」的自然延续：先学会「放对」，再学会「放稳」，最后学会「放完」与「该停了」。

**形式化定义**：

设任务指令 $\ell \in \mathcal{L}$，观测序列 $o_{1:T} = \{(I_t^1, \dots, I_t^4, s_t)\}_{t=1}^T$，其中 $I_t^j$ 为第 $j$ 路相机图像，$s_t$ 为机械臂状态。

**定义 1 (阶段分割)**：从 $o_{1:T}$ 中自动提取阶段序列 $\{T_i\}_{i=1}^m$，其中 $T_1=1, T_m=T$，每个阶段 $i$ 对应子目标 $\tau_i = \text{ParseSubgoal}(\ell, i)$。

**定义 2 (检查清单)**：$\mathcal{C} = \{(g_i, \phi_i, w_i)\}_{i=1}^m$，其中 $g_i$ 为子目标描述，$\phi_i$ 为可验证谓词，$w_i$ 为风险权重。

**定义 3 (grounded VQA)**：给定当前观测 $o_t$ 与 MPT 提供的物体图 $G_t = (O_t, E_t)$，问题 $Q_i$ 基于 $\phi_i$ 生成。回答通过 SoM 掩码编号：$\text{answer} = \text{VLM}(Q_i, \text{SoM}(I_t, G_t))$。

**定义 4 (校准概率)**：$\mathbf{p} = \text{Calibrate}(\text{logit}(a_1), \dots, \text{logit}(a_k))$，其中 Calibrate 为温度标定或 isotonic 回归。

**定义 5 (progress probe)**：从共享特征 $h_t$ 提取进度分数：$r_t = \text{Calibrate}(\text{Probe}(h_t))$。

**定义 6 (融合成功概率)**：
$$q_{\text{task}} = \sigma\Big(b + \sum_i w_i \cdot \text{logit}(p_i) + w_r \cdot \text{logit}(r_t) + w_g \cdot g^{\text{geo}}_t\Big)$$

---

### 5.2 SAVV 算法步骤

```
Algorithm: SAVV - Self-Ask Visual Verification
Input: observation o_t = (I_t, s_t, ℓ), previous state ψ
Output: action a_t, updated state ψ', log

1:  G_t, M_t, F_place, q_stable ← MPT.update(o_t)
2:  h_t ← BACKBONE.encode(o_t)
3:  r_t ← CALIBRATE(PROBE(h_t))
4:  if 阶段边界 or r_t < τ_r or VERIFY or t = T:
5:      I_S ← SoM(I_t, G_t, 2 frames)
6:      for each 活跃子目标 g_i:
7:          Q_i ← GENERATE_QUESTION(φ_i, g_i, G_t)
8:          a_i, logit_i ← VLM(Q_i, I_S)
9:          p_i ← CALIBRATE(logit_i)
10:     q_task ← FUSE(p, r_t, g_geo)
11:  if q_task ≥ q_stop and q_stable ≥ q_s and 关键子目标全完成:
12:     return DONE, log
13:  elif q_task < q_fail and recovery_budget > 0:
14:     recovery_action ← DIAGNOSE_AND_RECOVER(最低 q_i)
15:     return recovery_action, log
16:  else:
17:     return NEXT_ACTION, log
```

**子目标问题生成模板**：
- `in(obj, container)` → "Is the {obj} inside the {container}?"
- `on(obj, surface)` → "Is the {obj} placed on the {surface}?"
- `upright(obj)` → "Is the {obj} upright or upright enough?"
- `folded(cloth)` → "Is the {cloth} folded flat?"
- `inserted(plug, port)` → "Is the {plug} fully inserted into the {port}?"

---

### 5.3 复杂度分析

| 组成部分 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| MPT 提取 | $O(H \times W)$ | $O(H \times W)$ | 5-10Hz, H=480, W=640 |
| Probe | $O(d)$ | $O(d)$ | d=特征维度, <1ms |
| VQA (2帧) | $O(2 \times H \times W)$ | $O(2 \times H \times W)$ | 仅阶段边界, ~30ms |
| Fusion | $O(k)$ | $O(k)$ | k=子目标数, <1ms |

**总复杂度**：在线 $O(H \times W)$，离线训练 $O(N \times H \times W)$，其中 $N$ 为轨迹数。

---

### 5.4 正确性论证

**命题 1 (校准一致性)**：若每个 VQA 问题的校准误差满足 $|p_i - p_i^*| \leq \varepsilon_i$，则融合成功概率的误差上界为：
$$|q_{\text{task}} - q_{\text{task}}^*| \leq \frac{1}{4\delta(1-\delta)}\Big(\sum_i w_i \varepsilon_i + w_r \varepsilon_r\Big)$$

**命题 2 (风险敏感早停)**：设停止价值 $S(q) = q R_s + (1-q) R_f$，继续一步成本 $c$，则停止当且仅当：
$$q \geq 1 - \frac{c}{R_s - R_f}$$
这是「继续仍可能成功」的保守阈值，偏向不早停。

**命题 3 (假成功上界)**：若每个子目标被误判完成的概率为 $\alpha_i$，则整体假成功概率上界：
$$P(\text{假成功}) \leq \sum_{i=1}^m \alpha_i$$

**命题 4 (收益正性)**：设基础失败率 $P_{\text{fail}}$，校验检出率 $\rho$，恢复成功率 $r$，误报率 $\alpha$，则净收益：
$$G = \rho \cdot r \cdot P_{\text{fail}} - \alpha \cdot P_{\text{succ}} \cdot L - c_v$$
仅当 $G > 0$ 时启用 SAVV。

---

### 5.5 已知风险

| 风险 | 描述 | 缓解方案 |
|---|---|---|
| **VQA 幻觉** | 大语言模型可能给出错误答案 | SoM+物体ID  grounding；交叉视角一致性检查 |
| **Phantom Success** | 成功检查器本身会产生假成功 | 负例合成（近似成功、错误状态）；校准 ECE ≤ 0.10 |
| **规则口径风险** | VQA judge 可能被认定为「第二模型」 | 优先共享骨干；若违规退 probe-only |
| **延迟风险** | p99 超过 150ms | 热降级机制：全量 → probe-only → 仅几何 |

---

## 6. 下轮计划

1. **E37 校验离线闸门(0.5 GPU·天)**：8–12 任务验证 SAVV，目标 AUROC≥0.90、ECE≤0.10。
2. **E38 在线 A/B(0.5 GPU·天+机时)**：对比 BL-22 与 BL-25，验证 +3pt 成功率、false stop≤2%。
3. **E39 语言鲁棒性(0.3 GPU·天)**：验证 LIR 对改述的鲁棒性。
4. **E40 全 32 任务 A/B(1.0 GPU·天+机时)**：全任务覆盖验证。
5. **E41 校验压力(0.3 GPU·天)**：五轴分布偏移下的 FPR/FNR 控制。

---

**最大风险**：若 E37 AUROC<0.80 或 ECE>0.15，或 E38 false stop>3%，则退化为「probe-only + failure detection」，不做早停。

**一句话结论**：SAVV 用 grounded VQA 与 progress probe 构建「语义孪生」，与 R12 的「度量孪生」 MPT 互补, 通过校准融合与风险阈值实现成功率与步骤分的协同优化。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# UB-V3-RL13 参赛创新研究(灵感循环 R13 · 视觉感知 / 语音交互 / 视觉问答)· session v3 · 第 13 轮

**本轮随机灵感词**:UniBot-V1、课程学习、桌面操作
**上一轮基础**:UB-V3-RL12(灵感词:三维感知/仿真到现实/放置)。事实库 F1–F88、痛点 P-1~P-42、清单 I-1~I-28(23 项活跃)、假设 A1–A34、协议 E0–E36、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。
**本轮新增判断**:R12 的 MPT 解决了「放到哪、放得稳不稳」的度量问题,但没有解决「任务到底做完没有、什么时候该停、失败后该退哪一步」。32 项任务以多阶段长程为主,官方同时计成功率与步骤分,训练数据又几乎全是成功轨迹;因此真正稀缺的不是又一个更大的 VLA,而是一个**可校准的语义校验层**。三个灵感词正好拼出它:视觉感知给 grounded 场景,语音交互(在无音频 API 下)退化为指令文本侧,视觉问答给「是/否/哪一个」的校验接口。本轮把它做成 **SAVV(Self-Ask Visual Verification,自问自答视觉校验)**,与 R12 的 MPT 组成「度量孪生 + 语义孪生」;语音交互不硬做 ASR/TTS,而是做成 **LIR(指令文本鲁棒性)** 的条件支线。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 RL1–RL12 完整记录,本轮记 **R13**,以状态文件实际状态为准。

**指向性复核**:第十三轮外部检索仍只匹配「宇树科技 UniBot 世界挑战赛」;官网 challenges 仍为 32 任务/32,000 演示/169 小时,leaderboard 与 runs 仍为 Coming Soon;未发现其他 UniBot 赛事。继续按 Unitree G1 平台展开。

## 0. 本轮方法

1. **增量核实(第十三轮外部核查,检索日期 2026-12-09)**:
   - **赛事/榜单**:官网仍为 32 任务、32,000 演示、169 小时;排行榜与运行记录仍为「即将发布」;2026-07 媒体曾称首批评测结果预计 Q3 公布,但截至 2026-12-09 仍无公开结果。用户提供的「榜首<30%」继续作为工作假设,不作事实。
   - **接口**:README 复核:一个 policy 类、`metadata`/`get_action`/`reset`;`observation.language` 是单个 `str`,整个 episode 不变;**没有音频、深度、力/触觉通道**;4 路 RGB 原生 480×640;token 在握手与每步双重校验;N 台机器人连续端口 8765..,N 官方另告;逐步记录延迟/波动/动作统计。
   - **数据**:32 个 HF 数据集,单任务约 0.97k–1.53k 段,合计约 33k 段;4 相机 640×480@30fps;Apache-2.0;公开卡片未见子目标/失败标签,成功轨迹为主。
   - **官方模型**:VLA-0 为 Qwen2.5-VL-7B,VLM-Base 明确在通用图文 VQA + 机器人数据上微调,再挂 action head;WLA-1.0 为 6B(ER-1-4B + MMDiT flow action expert),64 任务,Apache-2.0,WLA-1.0-Base 2026-09-28 发布,并已把 UniBot-V1 数据集列入其数据清单。
   - **验证文献**:Guardian 把失败检测形式化为 VQA,成功/失败识别 91%/76%,但「对象状态/放置错误」只有 61%;RoboJev 成功判定在域内 95.2% balanced acc、0.993 AUROC,跨域 0.890 AUROC;Progress Probes 用 VLA 激活上的线性探针、只用成功演示,AUROC≈0.78,比外部 VLM 监控快 5×–20,000×;PROVE 显示 VLM judge 与人类一致率 86.12%,高于仿真谓词 69.09%;ViFailback 用 5.8 万 VQA 对做失败诊断,恢复提升 22.2%;Phantom Success 指出成功检查器本身会「假成功/静默失败」。
   - **语言文献**:LIBERO-Para 报告改述导致 22–52pp 下降,对象级词汇变化是主因,80–96% 失败发生在规划层;Rephrase Before You Act 用 10–20 条改写规则、不重训,在未见任务上相对 +16–27%;RoVLA/GSR/APT 分别从指令一致性、语义重绑定、action expert 预训练角度缓解;多语言评测报告 30–50% 下降,navigation 占失败 53%。
   - **CoT 证据**:ERVLA 发现把显式 CoT 当自回归 action prefix 不可靠(复合误差/延迟),应把语言推理落到具体动作/图像空间;HALO/CoT-VLA 用文本推理+视觉子目标。结论:SAVV 必须做「旁路校验器/控制器」,不做 action prefix。
   - **视觉提示**:SoM 用编号掩码显著提升 VLM grounding;clutter-robust 工作用 object-centric + SoM 抗干扰;TrySee 用动态掩码把验证准确率提升 19.5pp;MOKA 用 mark-based VQA 做 affordance。结论:SAVV 的 VQA 应吃 MPT 的物对象 ID/掩码,而不是裸图。
2. **词汇交叉**:
   - **视觉感知**:保留「grounded 语义感知 + 度量几何分工」;弃用「再跑一个重型 3D 感知栈」(与 R12 MPT 重复、延迟高)、「纯 VLM 端到端替代策略」(单模型/延迟风险)。视觉感知在 R13 的角色是给校验器提供对象 ID、掩码、可验证区域;主动 re-look 只作为低置信时的 bounded 子机制。
   - **语音交互**:先做接口事实核查——API 只有 `observation.language` 字符串,无音频输入/输出;因此**字面意义的 ASR/TTS 本轮不立项**,否则是死代码并可能违反标准接口。把「语音交互」映射为**指令文本侧交互**:改述/同义替换/ASR 式噪声/指代歧义/多语言;推理时一次 canonicalization + 属性 VQA 消歧;若未来规则加入音频,再把 ASR 接到同一 LIR 管线。
   - **视觉问答**:保留「结构化 yes/no/which 校验」;弃用「自由问答当奖励」「把 VQA 当 ground truth」「每步都跑 7B judge」。VQA 的正确用法是:低频、grounded、校准、与几何/进度/稳定信号融合;它只能 veto 或触发复查,不能单独宣布成功。
   - **三词共振**:视觉感知(grounded 对象/掩码)→ 语音交互(指令→子目标问题)→ 视觉问答(答案→校准成功概率)= **SAVV**。它不替代 MPT,而是把 MPT 的「几何正确」升级为「任务完成」;MPT 给 `G_t`/掩码/支撑/containment,SAVV 给 `q_task`/`q_subgoal`/`q_stable`,两者共用基座与物体 ID。
3. **深化**:
   - **I-29(新增 P0)——SAVV**:任务 checklist 生成(指令+阶段分割)→ grounded VQA(SoM+2 帧)→ 基座激活上的快速 progress probe → 校准融合 `q_task`;接入 PSV VERIFY、早停、bounded recovery;高风险时只做 failure detection,不做早停。
   - **I-30(新增 P1)——LIR**:改述/ASR 噪声增强 + 指令一致性;推理时一次 canonicalization + 指代消歧(属性 VQA 绑定 MPT 物体 ID);仅在官方指令存在变体/歧义时启用,否则并入 I-18。
   - **升级**:I-8 增加 progress/success/stable 三头(共享 trunk);I-28 的 VERIFY 改为「几何稳定 + 语义完成」双检;I-21 RAMP-D3 节点加 verification predicate;I-10 评分加 `V_task`/`V_prog`;I-5 增加 VQA 预算与热降级;I-18 增加改述/ASR 噪声;I-1 阶段标签同时用于问题生成;I-23 用 verified success/failure 做偏好标签;I-11 增加「不得在 q<q_stop 时宣布成功」硬规则;I-6 VQA 只用 2 张图。
4. **修剪**:
   - **退役 I-25(两轮审议)**:按 R12 约定,未跑 E31 即退役;其延迟预算与 SAVV 竞争,不再保留观察位。
   - **不新增「语音交互」独立项**:API 无音频,独立 ASR/TTS 是死代码;只保留 LIR 条件支线。
   - **不新增「主动视觉」独立项**:主动 re-look 作为 I-29 的子机制(每子目标最多 1 次,受步骤分约束),不占独立编号。
   - **不推翻 MPT**:MPT 仍是 P0;SAVV 复用其物体图/掩码/几何检查,二者是「双孪生」而非替代。
   - 活跃 23→**24 项**(退役 I-25、新增 I-29/I-30;核心 24)。

## 1. 核实增量(检索日期 2026-12-09,第十三轮)

### F89 榜单仍未发布
- 官网 leaderboard/runs 仍显示「即将发布 / Coming Soon」;2026-07 媒体称首批评测结果预计 Q3 公布,但截至 2026-12-09 仍无公开排名/成功率/top 方案;用户「榜首<30%」无法独立核实,继续作为工作假设。
- 来源:https://unibot.unitree.com/leaderboard.html ;https://unibot.unitree.com/runs.html ;https://post.smzdm.com/p/aom7nmp7/ ;检索日期 2026-12-09。

### F90 接口与「无音频」事实
- 一个 policy 类:`metadata`/`get_action(obs)`/`reset()`;`observation.language` 是单个 `str`,episode 内不变;观测仅 4 路 RGB + 双臂关节/EE/夹爪/下机身;无音频、无深度、无力/触觉;`action_chunk_size≥1`;token 双校验;N 台机器人连续端口 8765..;逐步记录延迟/波动/动作统计。
- 来源:https://github.com/unitreerobotics/unibot_submission ;检索日期 2026-12-09。

### F91 数据集
- 32 个 HF 数据集;单任务约 0.97k–1.53k 段,合计约 33k 段;LeRobot v3;G1+Dex1;4 相机 640×480@30fps;Apache-2.0;公开卡片未见子目标/失败标签。
- 来源:https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ;检索日期 2026-12-09。

### F92 VLA-0 的 VQA 能力
- Qwen2.5-VL-7B;VLM-Base 在通用图文 VQA + 开源机器人数据上微调,再挂 action head;12 类任务;单策略;LIBERO 平均 98.7;CC BY-NC-SA。
- 来源:https://github.com/unitreerobotics/unifolm-vla ;https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base ;https://huggingface.co/unitreerobotics/UnifoLM-VLM-Base ;检索日期 2026-12-09。

### F93 WLA-1.0
- 6B;ER-1-4B 具身推理骨干 + MMDiT flow action expert;64 任务;Apache-2.0;WLA-1.0-Base 2026-09-28 发布;支持 action expert 微调/LoRA;数据清单含 UniBot-V1。
- 来源:https://github.com/unitreerobotics/unifolm-wla ;https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base ;检索日期 2026-12-09。

### F94 VLM 成功/失败校验证据
- Guardian:VQA 形式化失败检测,成功 91%/失败 76%,「对象状态/放置错误」仅 61%;RoboJev:27B 成功 judge,域内 95.2% balanced acc、0.993 AUROC,跨域 0.890 AUROC;Progress Probes:VLA 激活线性探针,只用成功演示,AUROC≈0.78,比外部 VLM 监控快 5×–20,000×;PROVE:VLM judge 与人类一致率 86.12%,仿真谓词 69.09%;ViFailback:58,128 VQA 对,恢复提升 22.2%;Phantom Success:成功检查器本身有假成功/静默失败。
- 来源:https://arxiv.org/abs/2512.01946 ;https://arxiv.org/abs/2610.33718 ;https://arxiv.org/abs/2610.31613 ;https://arxiv.org/abs/2611.33733 ;https://arxiv.org/abs/2512.02787 ;https://arxiv.org/abs/2611.25179 ;检索日期 2026-12-09。

### F95 语言指令鲁棒性证据
- LIBERO-Para:改述导致 22–52pp 下降,对象级词汇变化是主因,80–96% 失败在规划层;Rephrase Before You Act:10–20 条规则、不重训,未见任务相对 +16–27%;RoVLA/GSR/APT:指令一致性、语义重绑定、action expert 预训练;多语言评测 30–50% 下降,navigation 占失败 53%。
- 来源:https://arxiv.org/abs/2603.28301 ;https://arxiv.org/abs/2610.10526 ;https://arxiv.org/abs/2605.19678 ;https://arxiv.org/abs/2608.02497 ;https://arxiv.org/abs/2606.12366 ;https://aclanthology.org/2026.acl-long.2066 ;检索日期 2026-12-09。

### F96 CoT 的边界
- ERVLA:显式 CoT 当自回归 action prefix 会复合误差/延迟,有效的是把语言推理落到具体动作/图像空间;HALO/CoT-VLA:文本推理+视觉子目标有效,但仍需与动作联合优化。
- 来源:https://arxiv.org/abs/2606.03784 ;https://arxiv.org/abs/2602.21157 ;https://openaccess.thecvf.com/content/CVPR2025/papers/Zhao_CoT-VLA_Visual_Chain-of-Thought_Reasoning_for_Vision-Language-Action_Models_CVPR_2025_paper.pdf ;检索日期 2026-12-09。

### F97 grounded 视觉提示证据
- SoM:编号掩码显著提升 VLM grounding;clutter-robust 工作用 object-centric + SoM;MOKA 用 mark-based VQA 做 affordance;TrySee 用动态掩码把验证准确率 +19.5pp。
- 来源:https://arxiv.org/abs/2310.11441 ;https://arxiv.org/abs/2512.22519 ;https://arxiv.org/abs/2610.35687 ;https://arxiv.org/abs/2403.03174 ;检索日期 2026-12-09。

### F98 任务/标签结构
- 32 任务覆盖放置/插入/铰接/可变形/双臂;多阶段长程任务占相当比例;公开数据以成功轨迹为主,未见到子目标/失败标签;需要自动阶段分割与负例合成。
- 来源:F91 + 任务名/数据卡;检索日期 2026-12-09。

### F99 规则仍不可读
- 飞书手册需登录/JS;步骤分公式、单模型定义、延迟上限、是否允许深度/3D/离线仿真、N 值均未公开;需邮件确认。
- 来源:https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ;检索日期 2026-12-09。

### F100 指向性
- 未发现其他同名 UniBot 赛事;Unitree 另有「世界物理AI大赛」,UniBot 是其中挑战赛;继续按 Unitree UniBot 展开。
- 来源:https://www.unitree.com/cn/challenge/World_Physical_AI_Competition ;检索日期 2026-12-09。

## 2. 新增痛点(P-43~P-48,接 R12 的 P-1~P-42)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-43 语义成功不可观测** | F90/F91/F94 | API 无 reward/成功信号;成功-only 数据;VLM judge 对「对象状态/放置错误」只有 61%;模型可能「做完了但不知道」或「没做完就停」。 |
| **P-44 成功率-步骤分错位** | F89/F90 | 官方双指标;早停省步数但假成功扣成功率;重试提成功率但拖步骤分;需要一个校准的 `q_success` 和风险敏感阈值。 |
| **P-45 长程多阶段无子目标标签** | F91/F96/F98 | 32 任务中多阶段任务多;公开数据无子目标/失败标签;把 CoT 当 action prefix 会复合误差/延迟;需要旁路 progress/verification。 |
| **P-46 指令文本敏感/歧义** | F95 | 改述 22–52pp、多语言 30–50% 下降;对象词汇是主因;干扰物/未见物体下指代歧义;API 无音频,语音只能走文本侧。 |
| **P-47 校验算力/延迟/单模型** | F90/F94/F99 | 每步跑 27B/8B judge 不可行;N 端口并发;外部 judge 可能被认定为第二模型;需要共享骨干、低频、校准、可降级。 |
| **P-48 任务族异质性** | F98 | 放置、插入、折叠、铰接、倾倒、双臂的「完成」定义不同;单一 VQA prompt 覆盖不足;需要 checklist 生成与覆盖度指标。 |

## 3. 灵感词交叉分析

- **视觉感知(UniBot-V1 视觉输入)**:直读为「grounded 语义感知」——用 MPT 的物对象 ID/掩码/3D 位姿给 VQA 提供对象 ID 与空间关系;VQA 负责语义属性(是否竖起、是否折叠、是否插入、是否在容器内),几何检查负责度量(支撑、containment、clearance)。**课程学习**:从 R12 的放置子任务循序渐进学习「几何正确+语义正确」的校验能力。
- **语音交互(桌面操作的人机交互)**:先核实接口——无音频;字面 ASR/TTS 本轮不立项。映射为「指令文本侧交互」:改述/同义/ASR 式噪声/指代歧义/多语言;推理时一次 canonicalization + 属性 VQA 消歧;若未来规则加入音频,再把 ASR 接到同一 LIR 管线。
- **视觉问答**:直读为「结构化校验」——yes/no/which/ordinal/before-after;低频、grounded、校准、融合;用于 PSV VERIFY、早停、失败诊断与 bounded recovery。
- **三词共振**:视觉感知(对象/掩码/关系)→ 语音交互(指令→子目标问题;无音频则文本侧)→ 视觉问答(答案→校准成功概率)= **SAVV**。它与 MPT 组成双孪生:MPT 度量「放得对不对」,SAVV 判断「任务成没成、该不该停、失败退哪步」。
- **课程学习视角**:R13 采用「从易到难」的阶段化学习策略:首先在放置任务上验证 SAVV+MPT 的协同验证能力,然后逐步覆盖插入/铰接/可变形等异质任务;通过阶段标签 I-1 与问题生成器 I-1 实现任务族的循序渐进。

## 4. 深化与修剪记录

- **I-29 新增 P0(核心)**:SAVV;完整形式化/算法/命题 10–13 见产物区 §6.1。
- **I-30 新增 P1**:LIR;先做 E39,若官方指令无变体则并入 I-18。
- **I-8 升级**:共享 trunk 增加 progress/success/stable 三头;progress 头即 SAVV 快路径;success 头用 VQA/几何标签校准。
- **I-28 升级**:PSV VERIFY = 几何稳定 + 语义完成;`q_task` 与 `q_stable` 同时过阈才 DONE。
- **I-21 升级**:RAMP-D3 节点加 verification predicate;边代价加 `V_task`/验证风险。
- **I-10 升级**:评分加 `V_task`/`V_prog`;早停价值进 `S_plan`;保留 R12 放置场项。
- **I-5 升级**:VQA 预算:probe 每 chunk,VQA 只在阶段边界/低置信;热降级:全量→仅 probe→仅 PSV→R9。
- **I-18 升级**:改述/ASR 噪声/指代歧义;与 LIR 共用数据管线。
- **I-1 升级**:阶段标签同时用于 checklist 问题生成。
- **I-23 升级**:verified success/failure 作为偏好标签;w_v≤0.15。
- **I-11 升级**:硬规则「`q_task<q_stop` 不得宣布成功」;安全早停。
- **I-6 升级**:VQA 只用 2 张图(当前+关键帧),控制带宽。
- **退役 I-25**:R12 约定未跑 E31 即退役;不保留观察位。
- 活跃 23→**24 项**(核心 24)。

## 5. 下轮计划

1. **E37 校验离线闸门(0.5 GPU·天)**:8–12 任务、2–5k episode;自动阶段分割+问题生成;零样本 VQA vs LoRA vs 线性 probe vs 融合;SoM/2 帧/多相机消融;测 AUROC/balanced acc/ECE/FPR/子目标 acc/延迟;闸门:AUROC≥0.90、balanced acc≥0.85、ECE≤0.10、FPR≤5%、子目标≥0.85、probe AUROC≥0.80、VQA 增量 p99≤30ms;失败→probe only/仅 episode 末校验。
2. **E38 在线 A/B(0.5 GPU·天+机时)**:5 臂(BL-22 MPT / +probe / +zero-shot VQA / +SAVV / +SAVV+LIR)×8 任务×30 episode;测成功率、步骤分、false stop、重试、恢复、p99、抖动;闸门:+3pt 成功率、−5% 步数、false stop≤2%、恢复≥50%、p99≤150ms;失败→关闭早停,仅做 failure detection。
3. **E39 语言鲁棒性(0.3 GPU·天)**:32 任务×10 改述×3 seeds;canonical/paraphrase/ASR-noise/歧义;PRIDE;闸门:相对 canonical 下降≤10pp、歧义消解≥0.9、canonical 不回退>2pt;失败→并入 I-18,不做推理时改写。
4. **E40 全 32 任务 A/B(1.0 GPU·天+机时)**:BL-22 vs BL-25;3 seeds/robots;按任务族分层;闸门:+3pt 成功率、−5% 步数、无族回退>5pt、p99≤150ms;失败→按族回退。
5. **E41 校验压力/主动 re-look(0.3 GPU·天)**:5 轴(位置/干扰/背景/未见/人为)×8 任务×20 episode;测 VQA FPR/FNR、re-look 增益与成本;闸门:FPR≤8%、FNR≤20%、re-look≥2pt、成本≤1 步/子目标。
6. **规则/数据通道**:读飞书手册;邮件问单模型定义、步骤分公式、延迟上限、N、是否允许深度/3D/离线仿真/音频;下载 8–12 任务;监控 leaderboard/runs。
7. **基座选型**:优先 WLA-1.0-Base(Apache-2.0,64 任务);若其 ER-1 不便做 VQA,再评估 VLA-0(Qwen2.5-VL,VQA 原生,但 CC BY-NC-SA);**不要在同一提交里混两个策略**,除非规则确认;先跑通接口/延迟/VQA logits。
8. **按闸门修剪**:E37 失败→probe-only/仅 episode 末;E38 失败→关早停;E39 失败→LIR 并入 I-18;E40 失败→族级回退;E41 失败→VQA 只做 failure detection;规则若判第二模型→共享骨干/零样本/仅 episode 末。
9. **资源**:E37–E41 合计约 2.6 GPU·天(离线)+机时;可并行;先离线后在线,避免机时浪费。

---

**本轮核心洞察**:R12 把「放置」做成了可计算的度量问题,但 32 项任务的官方指标是「成功率+步骤分」,而成功信号在 API 里不可见、训练数据又几乎全是成功轨迹——**真正稀缺的不是更大的 VLA,而是一个能校准地回答「任务完成了吗、现在该停吗、失败退哪步」的语义校验层**。SAVV 用 grounded VQA(SoM+MPT 物体 ID)做低频语义检查,用基座激活上的线性 progress probe 做高频廉价监控,用风险敏感阈值把两者融合进 PSV 的 VERIFY/早停/有界恢复;它不替代 MPT,而是把「几何正确」升级为「任务完成」,并直接服务步骤分。

**本轮最大风险**:VQA 的幻觉/域偏移与「早停假成功」可能同时发生;若 E37 AUROC<0.80 或 ECE>0.15、E38 false stop>3% 或步数反升、E41 FPR>10%,立即退化为「probe-only + failure detection」,不做早停;若规则把校验器判为第二模型,退化为共享骨干/零样本/仅 episode 末校验。**最大风险的可观测前兆**:VQA 在背景/干扰/未见物体上 FPR 明显上升,或 `q_task` 与真实成功严重失配。

**一句话押注**:最值得押注的是 **SAVV——用 MPT 的物对象 ID/掩码做 grounded VQA,用基座激活上的线性 progress probe 做高频监控,用校准融合与风险敏感阈值同时抓住成功率与步骤分;它是模型无关的「语义孪生」,与 R12 的 MPT「度量孪生」互补,且不依赖不存在的音频通道**。
<!-- IDEA:END -->