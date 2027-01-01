# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 19 轮（灵感词：碰撞检测 / 在线学习 / 多模态大模型）

> 检索日期：2027-01-01。本轮承接第 18 轮 C47–C50（状态隔离 / 多机器人协作 / 场景理解），先做一次**清单修剪**（本轮灵感词的三个组件恰好构成「执行前物理前瞻 → 执行后语义反思 → 跨回合参数进化」的完整时间闭环，补上历代栈 C1–C50「只有当下、没有过去与未来」的盲区），再落地四个新创新点 C51–C54。

## 0. 一句话判断

**本轮先核实赛事再修剪清单：官网确认 32 任务 / 3.2 万演示 / 169 小时 / 步骤分满分 100，但排行榜仍显示「即将发布」（unibot.unitree.com/leaderboard.html，2027-01-01 检索），故「榜首成功率 <30%」暂无法从公开渠道核实，头部方案分析降级为「接口约束 + 数据集构成 + 官方开源生态」三重证据推断；修剪结论：C48/C50 多机器人协同与单机单端口赛制直接冲突（官方规范强制端口间状态隔离），移入赛后冰柜；C49 场景理解被多模态大模型反思器自然吸收；C47 状态隔离被官方接口规范印证并收缩为接口工程组件。三个灵感词各递来一道闸：碰撞检测说「块内开环的物理后果必须先知」；在线学习说「70% 失败回合不能白付学费」；多模态大模型说「语义层失败必须由语义层裁判」。**

## 1.1 赛事信息核实（全部注明来源与检索日期 2027-01-01）

1. **任务集与规模**：官网挑战赛页（https://unibot.unitree.com/challenges.html）确认 **32 项真实桌面任务**（抓取/放置/双手协调）、**32000 条演示、169 小时数据**、每任务「得分点（满分 100）」步骤分制。HuggingFace 集合页（https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset，更新 2026-09-11）列出全部 32 个数据集，均为 `G1_Dex1_*` 前缀、每任务约 0.97k–1.53k episodes：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine。**构成洞察：约六成任务为插拔/收纳/整理/叠放类接触丰富任务（PlugCharger、PlugInEthernet、StoreXxx、OrganizeXxx、PackXxx、StackBowls），另有倾倒（PourOutMedicine）、注射器吸水（SyringeWaterTransfer）、挂杯（HangCup）等流体/易碎场景——碰撞与接触管理是任务集的「分母级」瓶颈，本轮灵感词「碰撞检测」正中要害。**
2. **接口规范**（https://github.com/unitreerobotics/unibot_submission README §1–§6 + example/example_policy.py，检索 2027-01-01）：提交物为单个策略类，暴露 `metadata` / `get_action(obs)` / `reset()` 三成员；`control_space` 为 `joint` 或 `ee`（互斥）；观测含 4 路 480×640 RGB 相机（双高位 + 双腕部）、双臂 7-DoF 关节、双 ee 位姿 6D（xyz+rpy，gripper base 系）、双 gripper 开度、lower_body 15 维、`observation.language`（**回合内不变的常量字符串**——语义规划每回合只需做一次，可缓存）；`obs_delta_indices` 支持非连续时序堆叠（如 [-10,-5,-2,0]，**免费提供历史帧**）；`image_resize` 可降至 240×320 / 128×128；`action_chunk_size`（示例 T_a=8，**块内开环执行直到下次调用**）；token 在握手与每步双重校验。
3. **部署与可信度**：N 台机器人对应 8765..8765+N-1 连续端口，允许「每端口独立进程」或「共享后端」，但规范原文要求 **「each port's reset and history state must be kept mutually isolated and never shared」——第 18 轮 C47「状态隔离」直觉被官方接口规范逐字印证**；§6 明确每步响应延迟及其波动、返回动作的统计规律会被记录并可能随成绩展示——**延迟稳定性本身是评分相关项**。
4. **官方开源生态**：unitreerobotics 在 HF 上同时开源 UnifoLM-VLA-0（VLA 基座）、UnifoLM-WMA-0（世界模型）、`unitree_sim_isaaclab_usds`（IsaacLab 仿真数据，2026-12-03 更新）及 G1_Dex1_*_Sim 系列仿真数据（https://huggingface.co/api/datasets?author=unitreerobotics，检索 2027-01-01）——**官方自己给出了「VLA + 世界模型 + 仿真数据」的参考拼图，本轮 C51 直接取用**。
5. **待核实项（诚实声明）**：排行榜页显示「即将发布」，**「榜首成功率不足 30%」暂无法公开核实**，记为待榜单公布后复核；比赛规则文档（飞书：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 中文 / .../ZNHIdaGx0oPOlBxNVxkcswqqnnh 英文）需登录，本轮未能抓取，**「评测期间 / 两次测试预约之间能否更新模型」待规则核实——C52 因此设计为规则鲁棒双模式（见 1.4）**。

## 1.2 清单修剪（本轮迭代优先「深化 + 修剪」）

| 计划项 | 处置 | 理由 |
|---|---|---|
| C48 MRUCP / C50 MRUB（多机器人协同） | **移入赛后冰柜**（保留设计文档，不进部署栈，不计延迟、不计保险丝） | 官方规范强制端口间状态隔离且禁止跨端口共享 episode 状态，本届为单机单端口评测，多机协同零赛分收益 |
| C49 USE 场景语义嵌入 | **并入 C53**（MLLM 反思器天然是开放词汇场景理解器，独立 1.5B 网络冗余） | 避免重复建设，参数与延迟双省 |
| C47 SICF 四模态状态隔离 | **收缩为接口工程组件 IE-SI**（episode 级 reset 状态 / 端口级进程隔离 / 推理级缓存隔离三段式，不再是 1.45B 网络） | 官方接口规范的硬性要求，工程组件即可满足；「人机心智解耦」的学术部分退场 |
| R18 计划的 4 枚保险丝（sicf/mrucp/use/mrulb_guard） | **回收**（从未落地，不占名额） | 保险丝家族回到 R17 已部署的 28 枚，本轮净增 3 枚 → 31 枚 |

## 1.3 直觉与动机：三灵感词 = 过去/现在/未来的时间闭环

历代栈 C1–C50 全部聚焦「当下这一步怎么决策」，存在三个时间盲区，恰好被本轮三个灵感词逐一击穿：

1. **未来盲区（块内开环）**：接口以 chunk 交付动作（示例 T_a=8），块内 8 步开环执行不可回收。32 任务中六成为接触丰富任务，一次碰桌/碰干扰物/碰倒已放置物即不可逆丢分。而 VLA 是黑箱，不知道「这个 chunk 会撞哪里、撞了会怎样」。直觉：**碰撞检测不做成事后保险丝，而做成执行前的「物理前瞻」——轻量接触场世界模型对候选 chunk 预测碰撞点、接触力与后果（碰倒/滑落/脱位），执行前否决或修复；执行后用 G1 关节力矩残差确认实际接触，形成「预测-否决-确认-重规划」闭环（C51）。**
2. **过去盲区（学费白付）**：榜单头部成功率不足三成（待核实）意味着每个评测日 70% 的回合都是反面教材，但静态模型每天提交的都是同一个自己。评测流程是「选手部署服务→平台预约连入」，选手完全控制服务进程与日志。直觉：**在线学习不违反「评测中冻结」的保守假设也能做——推理期免梯度的经验记忆检索（kNN 对 chunk 重打分）+ 感知域测试时自适应；两次测试预约之间再做 KL 锚定 LoRA（成败对 DPO）。把评测日程本身变成数据引擎（C52）。**
3. **语义盲区（黑箱失败无人归因）**：未见物品/背景/人为干扰三类泛化轴的失败多发生在语义层（没认出、没理解、没发现），端到端 VLA 无法自诊。`observation.language` 回合内恒定 → 语义推理每回合一次即可；接口免费给历史帧 → 干扰物运动趋势可感知。直觉：**外挂一个冻结的 7B 级多模态大模型作异步反思器：chunk 前语义验证、人为干扰检测、episode 末失败归因——它同时是 C52 的标注器和 C51 的仲裁者（C53），三者首尾相接成「前瞻-反思-进化」闭环（C54）。**

## 1.4 四项核心创新点（C51–C54，叠加 C1–C47 保留项）

- **C51 碰撞接触前瞻世界模型（Contact-aware Collision World Model, CCWM）**：输入短历史帧观测 + 候选 chunk，输出每步每臂碰撞风险场 ρ_c、接触力分布、后果三分类（碰倒/滑落/脱位）。三层用法：①执行前 cost-sensitive 否决/修复；②力矩残差在线确认（r_τ = ‖τ_meas − τ_pred‖）；③为 C52 生成反事实负样本。数据：官方 IsaacLab 仿真数据穷举扰动 chunk 造标签 + 真实数据力矩残差观测器自动标注（零人工）。**动机：块内开环不可回收；差异：geo_guard 纯几何干涉检查 → 学习型接触场 + 后果预测 + 执行后验证；可行性：官方仿真数据现成，1 亿参数级 INT8 <1.2 ms；资源：8×A100 训练、仿真集群；步骤：标签流水线→训练→chunk 过滤 A/B→榜单；风险：sim2real 接触域差、误否决吃步骤分（用代价敏感阈值 τ* 控制）。**
- **C52 在线自进化（Online Self-Evolution, OSE）**：三组件。a) 端口内经验记忆库 M_i（键=观测嵌入，值=chunk+结局），推理期 kNN 检索对 chunk 重打分（免梯度，reset 边界内，满足状态隔离规范）；b) 感知域 TTA（归一化统计 + 有界熵最小化，专攻背景/光照泛化轴）；c) 测试间 KL 锚定 LoRA（C53 归因标签定向配比数据）。**动机：失败回合学费不能白付；差异：UDPO 离线 RLHF → 赛事日程感知的在线进化；可行性：FAISS 检索 <0.4 ms、LoRA 标准流程；资源：回合日志、测试间隙训练窗口；步骤：记忆库→检索 A/B→TTA→测试间 LoRA；风险：规则可能禁热更新（ose_guard 内置 rules_mode 双模式开关：保守模式=仅记忆检索；测试间模式=LoRA，每次预约前部署新版本）、记忆自毒化（质量过滤 + KL 锚）。**
- **C53 多模态大模型反思-重规划器（MLLM Critic-Reflector, MCR）**：冻结 7B 级 VLM 以 0.5–1 Hz 异步运行（不阻塞 get_action 关键路径，直接呼应官方 §6 延迟稳定性评估）。三职责：①chunk 前语义验证（预测下一状态 vs 子目标一致性打分 v，低分交 C51 仲裁）；②人为干扰检测（「工作区是否有人手闯入」与 IRTD 融合）；③episode 末失败归因五分类 {slip, collision, miss, place, interference} 供 C52 配比。**动机：语义层失败需语义层裁判；差异：ARP 策略内 CoT → 外挂显式图像级验证器，吸收 C49 USE；可行性：Qwen2.5-VL 级开源模型 + 选手侧 GPU（平台连入选手服务，算力自持）；资源：单卡 24G 推理；步骤：验证 prompt 工程→与 IRTD 融合→归因标注器→异步服务化；风险：幻觉（mlc_guard 强制与几何/接触证据交叉一致否则弃权）、延迟（异步 + 语言指令缓存）。**
- **C54 前瞻-反思-进化闭环（Foresight–Reflect–Evolve Loop, FRE）**：C51（前瞻：会撞吗）→ 执行 → C53（反思：为何败/子目标达成吗）→ C52（进化：写进记忆与权重）→ 回到 C51。形式化为三阶段固定点循环，cwm_guard / ose_guard / mlc_guard 各守一段，31 闸正交单调。

## 1.5 与第 17/18 轮的衔接与账本

- A1–A46 全部保留，R17 骨架不动；C48/C50 冻结、C49 并入 C53、C47 收缩为 IE-SI。参数量净变化：CCWM +0.1B、OSE 检索头 +0.02B、MCR 外挂冻结不计入、USE 计划项回收 −1.5B（从未落地）→ 有效栈 ≈ 1.5B。
- 保险丝：28 枚已部署 + cwm_guard、ose_guard、mlc_guard = **31 枚**（R18 计划 4 枚回收）。
- 能量账本：CCWM ≈ +1.2 ms、OSE 检索 ≈ +0.4 ms、MCR 异步均摊 ≈ +0.3 ms（关键路径外，走旁路）；修剪收益：geo_guard 与 CCWM 合并 −0.3 ms、演示缓存去重 −0.2 ms。**总计 ≈ 9.42 + 1.9 − 0.5 ≈ 10.8 ms < 12 ms（100 Hz 的 25% 截止）**；接口工程新增恒定延迟服务（固定速率令牌桶 + chunk 预取 + 观测最小声明），直接服务官方 §6 延迟稳定性评估。

## 2. 形式化定义（叠加全历代符号系）

### 2.1 碰撞接触前瞻世界模型（C51）

接触场与风险预测：
$$\begin{aligned}
(\Phi_c, F_c, y_c) &= \mathrm{CWM}_\theta(s_{t-3:t},\, a_{t:t+K}) \\
\rho_c &= \max_{x \in \mathcal{W}\setminus \mathcal{W}_{goal}} \Phi_c(x)
\end{aligned}$$

代价敏感否决（Neyman–Pearson 式 Bayes 风险最小阈值）：
$$\mathbb{E}[\mathrm{loss}(a_{chunk})] = c_{col}\, P(\mathrm{damage} \mid \rho_c) + c_{hes}\, P(\text{误否决})，\quad \tau^* = \frac{c_{hes}}{c_{col}\, \bar{p}}$$

力矩残差确认与重规划：
$$r_\tau(t) = \|\tau_{meas}(t) - \tau_{pred}(t)\|_2,\qquad r_\tau > \tau_r \Rightarrow \text{碰撞确认} \Rightarrow \text{局部重规划}$$

训练损失：
$$\mathcal{L}_{cwm} = \mathrm{BCE}(\Phi_c, \Phi^*) + \lambda_1 \mathrm{Huber}(F_c, F^*) + \lambda_2 \mathrm{CE}(y_c, y^*) + \lambda_3 \|\nabla_t \Phi_c\|^2$$

### 2.2 在线自进化（C52）

端口内记忆检索与 chunk 重打分（免梯度）：
$$\begin{aligned}
\mathcal{M}_i &= \{(k_j, v_j, y_j)\}_{j=1}^{N_i}, \quad s_{mem}(a) = \frac{1}{k}\sum_{j \in \mathrm{kNN}(\phi(s_t), \mathcal{M}_i)} y_j \cdot \cos(\phi(s_t,a), k_j) \\
a^* &= \arg\max_a \left[ \log \pi_{VLA}(a \mid s_t) + \beta\, s_{mem}(a) \right]
\end{aligned}$$

感知域 TTA（有界）：
$$\theta_{tta} \leftarrow \theta_{tta} - \eta \nabla H(p_{cwm})，\quad \text{s.t.} \|\theta_{tta} - \theta_0\|_2 \le \epsilon_{tta}$$

测试间 KL 锚定 LoRA：
$$\mathcal{L}_{ose} = \mathcal{L}_{BC}(\text{成功回合}) + \lambda_{dpo}\, \mathcal{L}_{DPO}(\text{成功} \succ \text{失败}) + \lambda_{kl}\, \mathrm{KL}(\pi_\theta \| \pi_{frozen})$$

### 2.3 多模态大模型反思器（C53）

语义验证与干扰检测：
$$\begin{aligned}
v &= \mathrm{MCR}(I_t,\, \hat{I}_{t+K},\, g_{sub}) \in [0,1]，\quad v < \tau_v \Rightarrow \text{交 C51 仲裁} \\
\hat{i}_{final} &= \mathrm{fuse}(\hat{i}_{int}^{IRTD},\, h_{int}^{MCR})，\quad h_{int} = \mathrm{MCR}(I_{t-3:t},\, \text{prompt}_{int})
\end{aligned}$$

失败归因（episode 末，reset() 边界内）：
$$y_{fail} \in \mathcal{Y} = \{slip,\ collision,\ miss,\ place,\ interference\}$$

### 2.4 前瞻-反思-进化闭环（C54）

chunk 选择固定点：
$$c^* = \arg\max_{c}\left[ \log \pi_{VLA}(c \mid s_t) + \beta\, s_{mem}(c) + \lambda_v\, v(c) - \lambda_c\, \rho_c(c) \right]$$

三段式状态隔离（IE-SI，C47 收缩版，对应官方规范）：
$$\mathrm{IE\text{-}SI} = \underbrace{\text{episode 级：reset() 清空 } \mathcal{M}_i^{ep}}_{\text{接口要求}} \oplus \underbrace{\text{端口级：进程/权重只读共享}}_{\text{接口要求}} \oplus \underbrace{\text{推理级：KV/缓存键含 port\_id}}_{\text{工程要求}}$$

## 3. 当前最大风险（一句话）

**CCWM 在 sim2real 接触域差下可能产生系统性误否决（每误否决一次吃一步骤分，τ* 若按仿真标定会过保守，导致头部任务步骤分反而下降）；OSE 记忆检索在「未见物品」轴上检索到的近邻可能全是否定样本形成自证循环（越检索越不敢抓），且规则文档未能核实，测试间 LoRA 的合法性存在被判定违规的尾部风险；MCR 7B 级 VLM 的幻觉若与接触证据同向错误（都把布料误判为刚体），三重验证将共谋失效——mlc_guard 的交叉一致性检验必须假设「MLLM 与几何证据相关失效」而非独立失效。**

## 4. 本轮最值得押注（一句话）

**C51 碰撞接触前瞻世界模型——它同时踩中「六成任务为接触丰富型」的数据证据、官方「VLA+世界模型+仿真数据」的生态背书、以及块内开环这一接口级结构性缺陷，是三个灵感词中唯一「证据最硬、且失败模式可被力矩残差客观标注」的赌注。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 19 轮设计产物（CCWM-OSE-MCR-FRE：碰撞接触前瞻世界模型、在线自进化、多模态大模型反思器、前瞻-反思-进化闭环，承接 UATP-MDHRIQE-UBL-UDPO）

> 赛事信息核实（检索日期 2027-01-01）：unibot.unitree.com（32 任务/3.2 万演示/169 小时/步骤分满分 100，榜单「即将发布」）；github.com/unitreerobotics/unibot_submission（接口 §1–§6）；huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset（32 数据集全集）。规则文档（飞书）未能抓取，C52 按规则鲁棒双模式设计。

## 0. 算法伪代码

### 算法 24：DMF-ARP-PEEC-UATP-MDHRIQE-UBL-UDPO-CCWM-OSE-MCR-FRE 部署主循环（继承算法 23 骨架，★ 标注 R19 增量）

```
输入：全历代栈（算法 1–23），CCWM 增量（A51），OSE 增量（A52），MCR 增量（A53），FRE 调度（A54），
      政策集 P、账本 D、N 路相机标定、SBOM、E_ov/D_ov、mw_guard、st_cache、geo_guard（并入 CCWM）、dc_guard、
      ml_guard、demo_guard、chunk_guard、unibot_guard、hdmo_guard、icfa_guard、dmf_guard、arp_guard、peec_guard、
      ummse_guard、laj_guard、hcig_guard、uccf_guard、dau_guard、irt_guard、dgp_guard、ucl_guard、
      uatp_guard、hriqe_guard、ubl_guard、udpo_guard、
      ★cwm_guard、★ose_guard、★mlc_guard、★M_i（端口内记忆库）、★MCR 服务（异步 7B VLM）、★rules_mode
输出：τ_t^{final}, …, ★c*（重打分后 chunk）、★v_sem、★h_int、★y_fail、★cwm_trip、★ose_trip、★mlc_trip

// ── 阶段 0：离线预训练（一次性，GPU 集群）──
 0: D_mix ← HDMO.OptimizeMixture({D_sim, D_real, D_demo, D_web, D_human,
                                  D_dexsim, D_dexreal, D_dexhuman,
                                  D_hri_usability, D_hri_rlhf,
                                  ★D_cwm_sim})                    // ★官方 IsaacLab 仿真数据 + 扰动 chunk 穷举
 1: Θ* ← UniBotDMF.Pretrain(D_mix, L_arp + L_prim + L_tactile + L_align^data
                            + L_intent + L_grasp + L_uq + L_diffuse)
 2: Θ_frozen ← Θ*；导出 ONNX/TensorRT + CoT + QP + 扩散 + 意图 + 抓取 + 规划
 3: UATP.PreTrain(D_hri_usability, L_uplan)；MDHRIQE.PreTrain(·)；UDPO.PreTrain(·)   // R17
 4: UBL.Infrastructure.Deploy()                                        // R17
 5: ★CCWM.PreTrain(D_cwm_sim, L_cwm)；INT8 量化导出                    // ★A51 接触场世界模型
 6: ★MCR.Deploy(model=VLM-7B-frozen, freq=0.5–1 Hz, bypass=true)      // ★A53 异步反思服务（关键路径外）
 7: ★OSE.Init(M_i^read=∅, rules_mode='conservative')                  // ★A52 记忆库初始化（保守模式）

// ── 阶段 1：会话启动（一次性）──
 1–25: 同算法 23 第 1–25 行（全栈启动）
26: cwm_guard ← CWMGuard.init(Θ_frozen)；ose_guard ← OSEGuard.init(rules_mode)；
    mlc_guard ← MLCGuard.init(VLM_hash)                                // ★三枚新保险丝
27: SBOM_0 ← Hash(含 cwm_guard 接触头哈希、ose_guard 记忆库哈希、
    mlc_guard VLM 哈希 + prompt 版本哈希) 入账本头                     // ★增量
★27b: IE-SI 三段隔离自检：每端口独立 M_i / reset() 边界 / KV 缓存键含 port_id   // ★C47 收缩版，对应官方规范

// ── 阶段 2：部署主循环（100 Hz 低层 / 1-2 Hz 高层 / 0.5-1 Hz 思维链 / 0.1 Hz 可用性评估 / ★0.5-1 Hz MCR 旁路）──
★28a: if t mod T_cot == 0: 同算法 23 ★28（ARP 思维链 + IRTD 意图）
★28b: if t mod T_mcr == 0:                                            // ★A53 MCR 旁路（异步，不阻塞）
        fut ← MCR.AsyncVerify(I_{t-3:t}, Ī_{t+K}, g_sub, prompt_int)   // 语义验证 + 干扰检测
        // 语言指令每回合缓存：observation.language 回合内恒定 → 语义解析 LRU 命中率 ≥ 99%
★28c: if t mod T_chunk == 0:                                          // ★A54 FRE 固定点选 chunk
        O_hist ← EncodeHistory(obs_{t-H_hist:t})
        x_t ← DMF.Tokenize([v_t, l_t, p_t, g_t, a_hist, t_t, C_t, cot_t])
        C_cand ← DMF.ProposeChunks(x_t, n_cand=3)                     // ★候选 chunk 集合
        for c in C_cand:                                              // ★A51 物理前瞻
            (Φ_c, F_c, y_c) ← CCWM.Predict(s_{t-3:t}, c)              // 接触场/力/后果
            ρ_c ← max_{x∉W_goal} Φ_c(x)；cwm_guard.verify(Φ_c, F_c, y_c)
        for c in C_cand:                                              // ★A52 免梯度记忆重打分
            s_mem(c) ← OSE.Retrieve(φ(s_t, c), M_i, k=8)
        v_sem ← Poll(fut, timeout=1/chunk_period)                     // ★A53 语义验证分（未就绪则弃权）
        mlc_guard.crosscheck(v_sem, ρ_c, F_c)                         // ★与接触证据交叉一致，否则弃权
        c* ← argmax_c [log π_VLA(c|s_t) + β·s_mem(c) + λ_v·v_sem(c) − λ_c·ρ_c(c)]   // ★FRE 固定点
        if ρ_{c*} > τ*: c* ← CCWM.Repair(c*) or C_cand[argmin ρ]      // ★否决→修复→次优替换
        chunk_guard.verify(c*)；ose_guard.verify(s_mem 分布)          // ★A52 防自证循环
★29–34: 同算法 23 ★29–34（DDS 指令 / MLSG / 几何认证 / 云容灾）
★35: τ_t ← PEEC.ControlStep(·)；peec_guard.verify(τ_t, E_tank, c)     // R16
★36–44: 同算法 23 ★36–44（D4RTC / UMMSE / LA-JI / HC-IG / UCCF / DAUP / IRTD / DGP / UCLC）
★45: if t mod T_uplan == 0: UATP 可用性规划（R17，î_int 换为 î_final）  // ★î_final 融合 MCR 干扰检测
★46: if t mod T_hriqe == 0: MDHRIQE 五维评估（R17）
★45b: // ★A51 力矩残差确认（100 Hz，与 PEEC 同频）
      r_τ ← ‖τ_meas(t) − τ_pred(t)‖_2
      if r_τ > τ_r and not CCWM.Expected(ρ_c, t):
          触发局部重规划 + cwm_guard.confirm_collision(t)             // ★预测外碰撞 → 立即回收
★47: if t mod T_udpo == 0 and training_mode: UDPO.UpdatePolicy(·)      // R17
★48a: if episode_end:                                                 // ★A53 失败归因 + A52 记忆写入
        y_fail ← MCR.Attribute(episode_buffer, τ_hist, ρ_hist)         // {slip,collision,miss,place,interference}
        OSE.Write(M_i, k=φ(s_t), v=c*, y=outcome)；ose_guard.verify_entry(质量过滤)
        trajectory_buffer.append(CollectMetrics(·))；ubl_guard.verify_submission_ready(·)   // R17
★48b: if between_tests and rules_mode=='inter_test':                  // ★A52 测试间模式（待规则核实合法性）
        Δθ ← OSE.LoRAUpdate(log_buffer, L_ose, λ_kl)；ose_guard.verify_Δθ(KL 界)
        if ose_guard.trip: OSE.RollbackToFrozen()                     // ★回滚锚定
★49–54: 同算法 23 ★49–54（多视角位姿融合 / sim2real 衰减 / 证书交集 / TrustLadder / MLSG / geo+cache+raft）
★55: demo_guard.monitor_distribution_shift()；hdmo_guard.monitor_mixture_drift()
★56–70: 同算法 23 ★56–70（各代 guard 在线监控，geo_guard 监控项并入 cwm_guard）
★71a: cwm_guard.monitor_veto_calibration()                            // ★误否决率标定（每 episode）
★71b: ose_guard.monitor_memory_health()                               // ★记忆质量/KL 界/遗忘度量
★71c: mlc_guard.monitor_vlm_consistency()                             // ★弃权率/交叉一致率/幻觉检测
72: if 异常: 探试动作限 L0∩L1∩U_pose∩U_L2^conf∩U_L2^geo 最大边际子集
73: (s*, k_eff, info/J) ← π_sched^E(·)；if T_go·ē_worst > E_t − E_rsv: 强制 dock
74: return τ_t^{final}, …, ★c*, ★v_sem, ★h_int, ★y_fail,
       ★cwm_trip, ★ose_trip, ★mlc_trip
```

### 算法 A51：CCWM.Foresight（碰撞接触前瞻，每 chunk 决策步 + 100 Hz 残差确认）

```
状态：冻结 CCWM 参数 θ_cwm（0.1B，INT8）、代价系数 (c_col, c_hes)、目标区掩码 W_goal、τ_r
输入：短历史观测 s_{t-3:t}（含官方免费时序堆叠帧）、候选 chunk C_cand = {a_{t:t+K}^{(i)}}
 1: for c in C_cand:
  2:   (Φ_c, F_c, y_c) ← CCWM_θcwm(s_{t-3:t}, c)        // 逐点接触概率/接触力/后果三分类
  3:   ρ_c ← max_{x ∈ W \ W_goal} Φ_c(x)                 // 非目标区峰值风险
  4:   if ρ_c > τ*:                                      // τ* = c_hes/(c_col·p̄)（命题 122）
  5:       c_repaired ← CCWM.Repair(c, ∇_a Φ_c)          // 沿风险场负梯度修复
  6:       if ρ(c_repaired) > τ*: c ← C_cand[argmin ρ]   // 修复失败 → 次优替换
  7: return c*, {(Φ_c, F_c, y_c)}                        // 供 FRE 固定点与 MCR 交叉验证
// 100 Hz 执行后确认（与 PEEC 同频）：
 8: r_τ ← ‖τ_meas − τ_pred‖_2
 9: if r_τ > τ_r and not Expected(ρ_c, t): trigger_replan(); cwm_guard.confirm_collision(t)
输出：重打分/修复后 chunk、接触场、力、后果、残差确认事件
```

### 算法 A52：OSE.SelfEvolve（在线自进化，推理期免梯度 + 测试间 LoRA）

```
状态：端口内记忆库 M_i（≤50k 条，FAISS）、TTA 参数 θ_tta、LoRA 适配器、rules_mode ∈ {conservative, inter_test}
输入：观测嵌入 φ(s_t)、候选 chunk 打分、episode 日志 log_buffer
// 推理期（每 chunk 决策步，免梯度，reset 边界内，满足端口状态隔离）：
 1: N_knn ← FAISS.Search(M_i, φ(s_t), k=8)
 2: s_mem(c) ← (1/k) Σ_j y_j · cos(φ(s_t,c), k_j)        // 结局加权相似度
 3: ose_guard.verify_entry: if 检索近邻否定率 > 0.9 → 标记 self-doubt loop，β 衰减   // 防自证循环
// 感知域 TTA（每 episode 内有界小步）：
 4: θ_tta ← θ_tta − η∇H(p_cwm)；if ‖θ_tta − θ_0‖ > ε_tta: 投影回球域       // 有界熵最小化
// 测试间模式（仅在两次测试预约之间，合法性待规则核实）：
 5: if rules_mode == 'inter_test':
 6:   D_pair ← MCR.AttributionPairs(log_buffer)          // 失败归因定向配比（成功≻失败）
 7:   L_ose ← L_BC(成功) + λ_dpo·L_DPO(D_pair) + λ_kl·KL(π_θ‖π_frozen)
 8:   Δθ ← LoRAStep(L_ose)；ose_guard.verify_Δθ(KL ≤ δ, 遗忘度量 ≤ τ_forget)
 9:   if trip: RollbackToFrozen()
输出：s_mem 打分、更新后 θ_tta/LoRA、回滚标志
```

### 算法 A53：MCR.Reflect（多模态大模型反思器，0.5–1 Hz 异步旁路）

```
状态：冻结 7B VLM、验证/干扰/归因三组 prompt（版本化入 SBOM）、LRU 指令缓存
输入：I_{t-3:t}（4 路相机历史帧）、Ī_{t+K}（预测下一状态）、g_sub、episode_buffer（末次）
 1: // ① chunk 前语义验证（异步 Future，超时弃权）
 2: v ← VLM(I_t, Ī_{t+K}, g_sub; prompt_verify) ∈ [0,1]
 3: mlc_guard.crosscheck(v, ρ_c, F_c)：若 v 与接触证据矛盾 → v ← abstain（弃权，λ_v 项置 0）
 4: // ② 人为干扰检测（与 IRTD 融合）
 5: h_int ← VLM(I_{t-3:t}; prompt_int)                    // 「工作区是否有人手/新物体闯入 + 运动趋势」
 6: î_final ← fuse(î_int^IRTD, h_int)                    // 融合权重由 UMMSE 不确定性调制
 7: // ③ episode 末失败归因（reset() 边界内，供 C52 配比）
 8: if episode_end:
 9:   y_fail ← VLM(episode_buffer, τ_hist, ρ_hist; prompt_attr) ∈ {slip,collision,miss,place,interference}
10: mlc_guard.monitor_vlm_consistency(弃权率, 交叉一致率)  // 幻觉 → 降频 → 冻结 → 切换先验
输出：v_sem、h_int、î_final、y_fail
```

### 算法 A54：FRE.FixedPoint（前瞻-反思-进化闭环调度）

```
输入：π_VLA、s_mem、v_sem、ρ_c
 1: c* ← argmax_c [log π_VLA(c|s_t) + β·s_mem(c) + λ_v·v_sem(c) − λ_c·ρ_c(c)]
 2: 执行 c* → 力矩残差确认（A51.8-9）→ 失败归因（A53.9）→ 记忆/LoRA 写入（A52）
 3: 三 guard（cwm/ose/mlc）任一 trip → 对应降级路径：cwm→回退 geo 纯几何检查；
    ose→β=0 冻结记忆；mlc→v_sem 置先验值。降级均单调收缩 U_exec。
输出：FRE 闭环选中的 chunk 及全链路审计信号
```

### 算法 A51-guard / A52-guard / A53-guard（三枚新保险丝，ACI 同型模板复用）

```
CWMGuard（在线）：误否决率标定（每 episode：被否决但执行后成功的反事实比例 ≤ 3%）、
  力矩残差-预测外碰撞一致性、INT8 量化误差漂移（KL(Φ_int8 ‖ Φ_fp) ≤ τ_q）、
  否决-步骤分联合损失监控（若周均步骤分下降 > 2% → τ* 自动上调）。
OSEGuard（在线）：检索自证循环检测（近邻否定率 > 0.9 → β 衰减）、记忆条目质量过滤
  （来源置信度、结局标签可信度）、TTA 参数漂移界 ‖θ_tta − θ_0‖ ≤ ε_tta、
  LoRA KL 界与遗忘度量、rules_mode 合规检查（conservative 模式下禁一切梯度更新）。
MLCGuard（在线）：弃权率 ∈ [10%, 60%]（全弃权=失效，零弃权=过度自信）、交叉一致率
  （v_sem 与 ρ_c 符号一致比例 ≥ 0.6）、prompt 版本哈希入账本、VLM 推理延迟方差
  （旁路不得反压主循环，队列深度 > 2 → 丢帧弃权）。
离线（每日/每周）：CWMGuard 更新 τ* 标定；OSEGuard 审计记忆库分布；MLCGuard 重校准 prompt。
```

## 1. 集合与模型规格（第 19 轮增量）

**碰撞接触前瞻世界模型规格（CCWM）**：

| 项 | 规格 | 说明 |
|---|---|---|
| 输入 | 历史帧 3×{2 高位 240×320 + 1 腕部 128×128} + 候选 chunk（T_a=8） | obs_delta_indices 免费时序堆叠 [-3,-2,0] |
| 骨干 | 点云编码（256 采样点）+ 3 层 point transformer | 参数量 0.1B，INT8 |
| 输出 | 每步每臂接触场 Φ_c(x)、接触力 F_c、后果三分类 y_c | {碰倒, 滑落, 脱位} |
| 否决阈值 | τ* = c_hes/(c_col·p̄)，在线标定 | 命题 122 |
| 残差确认 | r_τ > τ_r（τ_r ≈ 3σ(正常跟踪误差)） | 100 Hz，与 PEEC 同频 |
| 训练数据 | 官方 unitree_sim_isaaclab_usds + G1_Dex1_*_Sim 扰动 chunk 穷举 + 真实力矩残差自动标注 | 零人工标注 |
| 部署格式 | TensorRT INT8 | 单次前瞻 ≈ 1.2 ms @ A100 |

**在线自进化规格（OSE）**：

| 项 | 规格 | 说明 |
|---|---|---|
| 记忆库 | 每端口独立 M_i ≤ 50k 条，FAISS IVF | 检索 <0.4 ms；键 φ(s_t)∈R^256 |
| 重打分 | β ∈ [0, 0.5]，自证循环时 β 衰减 ×0.8/次 | 免梯度，reset 边界内 |
| TTA | 归一化统计 + 熵最小化，‖θ_tta−θ_0‖ ≤ ε_tta | 仅感知编码器 |
| 测试间 LoRA | rank=16，λ_kl=0.05，KL ≤ δ=0.03 | rules_mode='inter_test'，合法性待规则核实 |
| 合规开关 | ose_guard.rules_mode：conservative（默认）/ inter_test | 保守模式零梯度更新 |

**多模态大模型反思器规格（MCR）**：

| 项 | 规格 | 说明 |
|---|---|---|
| 模型 | 冻结 7B 级 VLM（Qwen2.5-VL 级开源权重） | 选手侧单卡 24G，不计入主栈参数 |
| 频率 | 0.5–1 Hz 异步旁路，Future 超时弃权 | 不阻塞 get_action 关键路径 |
| 语言缓存 | observation.language 回合内恒定 → LRU | 语义解析命中率 ≥ 99% |
| 三职责 | 验证 v / 干扰 h_int / 归因 y_fail | prompt 版本化入 SBOM |
| 部署格式 | 独立推理服务 + 队列深度 ≤ 2 | 队列溢出丢帧弃权 |

**FRE 接口工程规格（含 C47 收缩版 IE-SI）**：

| 项 | 规格 | 说明 |
|---|---|---|
| chunk 策略 | T_a=8–16；块内置信度低时以「最后安全动作重复」填充至固定形状 | 形状必须恒定（接口要求），截断不减步数 |
| 观测声明 | obs_delta_indices 最小化 + image_resize 240×320 / 128×128 | 带宽↓ → 每步延迟稳（官方 §6 可信度评估） |
| 恒定延迟服务 | 固定速率令牌桶 + chunk 预取 + msgpack 批序列化 | 延迟方差进入 SBOM 审计 |
| N 端口部署 | Approach 1：每端口独立进程 + 独立 M_i；模型权重 mmap 只读共享 | 满足官方「状态隔离，永不共享」原文 |
| 三段隔离 | episode reset / 端口进程 / KV 缓存键含 port_id | C47 收缩版 |

## 2. 符号表（第 19 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\Phi_c(x)$ | 候选 chunk 的接触风险场 | $[0,1]$ |
| $\rho_c$ | 非目标区峰值碰撞风险 | $[0,1]$ |
| $y_c$ | 接触后果三分类 | {碰倒, 滑落, 脱位} |
| $r_\tau = \|\tau_{meas} - \tau_{pred}\|_2$ | 力矩残差 | $\mathbb{R}_{\ge 0}$ |
| $\tau^* = c_{hes}/(c_{col}\bar{p})$ | 代价敏感否决阈值 | $[0,1]$ |
| $\mathcal{M}_i$ | 端口 i 内经验记忆库 | $\{(k,v,y)\}$，$\le 50$k |
| $s_{mem}(c)$ | 检索重打分 | $[-1,1]$ |
| $\beta$ | 记忆打分权重（自证循环时衰减） | $[0, 0.5]$ |
| $\theta_{tta}$ | TTA 参数（球域约束） | $\|\cdot - \theta_0\| \le \epsilon_{tta}$ |
| $\lambda_{kl}$ | LoRA KL 锚定权重 | 0.05 |
| $v = \mathrm{MCR}(I_t, \hat{I}_{t+K}, g_{sub})$ | 语义验证分 | $[0,1] \cup \{abstain\}$ |
| $h_{int}$ | MCR 干扰检测输出 | $[0,1]$ |
| $y_{fail}$ | 失败归因五分类 | $\mathcal{Y}$ |
| $c^*$ | FRE 固定点选中 chunk | $\mathcal{A}^K$ |
| $\mathrm{rules\_mode}$ | OSE 合规模式 | {conservative, inter_test} |
| $\mathrm{trip}_{cwm}, \mathrm{trip}_{ose}, \mathrm{trip}_{mlc}$ | 三枚新保险丝熔断 | {0,1} |

## 3. 复杂度分析（修剪后账本）

| 模块 | 时间 | 空间 | 部署频率 |
|---|---|---|---|
| CCWM 前瞻 A51 | ≈ 1.2 ms（INT8，256 点） | 0.1B ≈ 0.1 GB（INT8） | 每 chunk 决策步 × n_cand=3 |
| 力矩残差确认 A51 | ≈ 0.02 ms | — | 100 Hz |
| OSE 检索 A52 | ≈ 0.4 ms（FAISS，k=8） | 50k × 256d ≈ 50 MB/端口 | 每 chunk 决策步 |
| MCR 反思 A53 | 旁路，关键路径 0；均摊 ≈ 0.3 ms | 冻结 7B ≈ 16 GB（独立卡） | 0.5–1 Hz 异步 |
| FRE 调度 A54 | ≈ 0.05 ms | — | 每 chunk 决策步 |
| R19 新增均摊 | ≈ +1.9 ms | — | — |
| R19 修剪收益 | ≈ −0.5 ms（geo_guard 并入 CCWM −0.3、演示缓存去重 −0.2） | — | — |
| **全链路总延迟** | **≈ 10.8 ms < 12 ms（100 Hz 的 25% 截止）** | 主栈 ≈ 1.5B + 外挂 7B 冻结 | 恒定延迟服务保障方差 |

## 4. 正确性论证（命题 121–126）

**命题 122（代价敏感否决的 Bayes 最优性）**：设单次碰撞损失 $c_{col}$、单次误否决（含步骤分惩罚）损失 $c_{hes}$，预测器给出校准概率 $P(\mathrm{damage} \mid \rho_c) = \bar{p} \cdot \rho_c$。期望损失 $L(\tau) = c_{col} \bar{p} \int_\tau^1 \rho f(\rho) d\rho + c_{hes} \int_0^\tau f(\rho) d\rho$ 对 $\tau$ 求导置零得 $\tau^* = c_{hes}/(c_{col} \bar{p})$，且 $L(\tau^*) \le L(\tau)\ \forall \tau$。校准误差 $\epsilon_{cal}$ 下次优性 $\le c_{col} \epsilon_{cal}$。**阈值闭式最优、校准误差次优性有界、在线标定闭环。**

**命题 123（检索增强动作的改进界）**：设记忆库中存在近邻成功上下文 $k^+$ 与当前状态满足 $\|\phi(s_t) - k^+\| \le r$，策略在嵌入空间的 Lipschitz 常数为 $L_\phi$，则重打分后期望价值改进满足 $\mathbb{E}[Q(s_t, a^*)] - \mathbb{E}[Q(s_t, a_{VLA})] \ge \beta \Delta y_{k^+} - \beta L_\phi r - \lambda_{kl} \mathrm{KL}$ 权衡项；当 $r \to 0$ 且 $\Delta y_{k^+} > 0$ 时改进严格为正。**近邻质量换改进幅度、Lipschitz 给出误差传播、自证循环由否定率监控截断。**

**命题 124（KL 锚定 LoRA 的单调改进界）**：沿用 PPO-KL 框架（命题 120 同型），测试间更新满足 $\mathbb{E}[\mathrm{KL}(\pi_{new} \| \pi_{frozen})] \le \delta$ 时，$J(\pi_{new}) \ge J(\pi_{frozen}) - \frac{2\gamma\epsilon}{(1-\gamma)^2}\sqrt{2\delta}$；又失败归因 $y_{fail}$ 若与真实失败原因一致率 $\ge p_{attr}$，则 DPO 项的偏好方向正确概率 $\ge p_{attr}$，成功配对下期望改进方向为正。**KL 界防灾难遗忘、归因准确率决定改进方向、回滚机制提供下界保护。**

**命题 125（MLLM 弃权级联的精度下界）**：设 MLLM 验证准确率 $p > 0.5$，与接触证据一致率 $\gamma$，不一致时弃权。则弃权后参与仲裁的验证假阳性率 $\le \frac{(1-p)(1-\gamma)}{p + (1-p)\gamma} \le 1 - p$，即弃权机制单调不增假阳性率；当 MLLM 与几何证据相关失效（共同把布料判为刚体）时，上界失效——故 mlc_guard 额外监控「同类误判聚类」，检测到相关失效簇即整簇降权。**弃权单调降低假阳性、相关失效须按簇监控而非假设独立。**

**命题 126（三十一闸正交单调性，更新）**：$U_{exec} = \bigcap_{i=1}^{31} U_{guard_i}$。R19 增量：CWMGuard 门控（误否决标定/残差一致性/量化漂移/步骤分联合损失）、OSEGuard 门控（自证循环/记忆质量/TTA 漂移界/KL 界/合规模式）、MLCGuard 门控（弃权率窗口/交叉一致率/队列深度/相关失效簇）；R18 计划 4 枚回收。各闸触发条件互不包含、触发动作均为 $U_{exec}$ 收缩或回滚（单调）、降级路径预定义（cwm→纯几何、ose→β=0、mlc→先验 v）。**三十一闸正交单调，降级路径完备，无共谋失效单点。**

## 5. 实验设计

**平台**：继承 R17 全部 + 官方 IsaacLab 仿真数据管线（unitree_sim_isaaclab_usds）、每端口独立评测容器（N=3 起步，8765–8767）、MCR 独立推理卡、步骤分模拟器（按官网「得分点满分 100」规则复刻）。

**任务**：
- T1–T45：继承 R16/R17；
- T46（新增碰撞前瞻）：CCWM 否决精确率/召回率、误否决率、碰撞致败回合占比、力矩残差确认延迟、sim2real 校准差；
- T47（新增在线自进化）：记忆命中率与增益、kNN 重打分 A/B、TTA 对背景/光照轴提升、测试间 LoRA 提升曲线、遗忘度量；
- T48（新增 MLLM 反思）：v_sem 与人工标注相关性、干扰检测 P/R（人为干扰轴）、归因五分类准确率、弃权率窗口合规性；
- T49（新增 FRE 闭环 + 接口工程）：总 SR 与步骤分联合提升、每步延迟 P50/P99 与方差（官方 §6 可信度指标）、N 端口并发一致性。

**K-shot/规模曲线**：继承维度 + 新增 **CCWM 训练扰动密度 {1e3, 1e4, 1e5} chunk/任务**、**记忆库规模 {1k, 5k, 50k}**、**β ∈ {0.1, 0.2, 0.3, 0.5}**、**MCR 频率 {0.5, 1, 2} Hz**、**T_a ∈ {8, 12, 16}**、**LoRA 偏好对 {1k, 5k, 20k}**。

**基线**：
- B0–B65：继承 R17；
- B66 = 关闭 CCWM（回退纯几何 geo 检查）；
- B67 = 关闭 OSE（静态冻结模型）；
- B68 = 关闭 MCR（v_sem 置常数）；
- B69 = B65 + 仅 CCWM；
- B70 = R19 完整（B65 + CCWM + OSE + MCR + FRE）。

**指标**：继承全部 + 新增：**否决 P/R 与误否决率 (%)**、**碰撞致败占比 (pp)**、**记忆增益 (ΔSR@kNN)**、**TTA 域增益**、**归因准确率 (5 类 macro-F1)**、**干扰轴 SR (pp)**、**延迟 P99 与方差 (ms)**、**步骤分损失 ≤ 2% 约束达成**。

**消融**：C51（去否决/去修复/去残差确认/去后果预测）、C52（去记忆/去 TTA/去 LoRA/去自证循环防护）、C53（去验证/去干扰/去归因/去弃权机制）、C54（去固定点联合项，逐项贪心）逐项关闭；τ*、β、ε_tta、MCR 频率、T_a 扫描。

**预注册假设（R19 新增）**：
- H19：T46 下 B70 否决精确率 ≥ 85%、误否决率 ≤ 3%、碰撞致败回合占比相对 B66 下降 ≥ 40%；
- H20：T47 下 B70 记忆增益 ΔSR ≥ +2 pp（保守模式）、测试间 LoRA 累计提升 ≥ +4 pp（inter_test 模式，若规则允许）、遗忘度量 ≤ 0.05；
- H21：T48 下 B70 干扰轴 SR ≥ B67 + 8 pp、归因 macro-F1 ≥ 0.75、弃权率 ∈ [10%, 60%]；
- H22：T49 下 B70 总 SR 相对 B65 提升 ≥ +5 pp、步骤分损失 ≤ 2%、每步延迟 P99 ≤ 12 ms 且方差 CV ≤ 10%、三十一闸并发触发下安全违规 = 0。

## 6. 风险表（R19 新增项）

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| CCWM sim2real 接触域差 | 仿真标定 τ* 在真机过保守/过激进 | 误否决率、残差-真值一致性、量化漂移 KL | 每 episode 在线标定 τ*、力矩残差自动标注补充真机域、INT8 前后 KL 审计 |
| 误否决吃步骤分 | 高碰撞风险但实际安全的关键操作被拦 | 周均步骤分、否决-成功反事实率 | 步骤分联合损失监控 → τ* 自动上调（命题 122 次优性界内） |
| 记忆自证循环 | 未见物品检索近邻全为否定样本 → 越检索越不敢抓 | 近邻否定率、β 衰减轨迹、新物品首次尝试率 | 否定率 > 0.9 → β 衰减 ×0.8、探索配额（每 episode 强制 ≥ 1 次零记忆先验尝试） |
| 测试间更新违规风险 | 规则文档未核实，inter_test 模式可能被判定违规 | rules_mode 合规检查、规则文档人工复核记录 | 默认 conservative（零梯度）；每轮预约前人工核对飞书规则最新版；ose_guard 硬编码合规开关 |
| MLLM 相关性幻觉 | MLLM 与几何证据同向错误（布料判刚体） | 交叉一致率、同类误判聚类、弃权率窗口 | 弃权机制（命题 125）、相关失效按簇降权、prompt 版本化回滚 |
| MCR 反压主循环 | VLM 推理抖动拖慢 get_action | 队列深度、Future 超时率、每步延迟 P99 | 旁路 + 队列深度 ≤ 2 丢帧弃权 + 恒定延迟令牌桶 |
| 端口隔离破坏 | 共享后端下跨端口状态泄漏（违反官方规范原文） | IE-SI 自检日志、跨端口缓存键审计、reset 覆盖率 | 每端口独立 M_i + KV 键含 port_id + reset() 全量清空断言 |
| 榜单基线未知 | 榜单「即将发布」，<30% 说法无法核实，目标设定可能失准 | 官网榜单页轮询、Runs 页运行记录 | 目标全部以「相对内部基线 B65/B67」表述；榜单公布后 48h 内重标定 H19–H22 数值 |

## 7. 当前最大风险

**CCWM 的误否决-步骤分权衡是本方案的「阿喀琉斯之踵」：六成任务为接触丰富型，否决阈值 τ* 每保守一分就损失一分步骤分，而 sim2real 接触域差使仿真标定系统性偏保守；若在线标定闭环（每 episode 反事实回放）收敛慢于评测节奏，FRE 固定点将退化为「永远选最安全 chunk」的怯懦策略——因此第一优先实验不是提升碰撞检测精度，而是误否决率 ≤ 3% 的标定收敛速度。**

---

## 附：创新点清单（第 19 轮迭代版：深化 + 修剪）

| 编号 | 名称 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|---|
| C51 | CCWM 碰撞接触前瞻世界模型 | 块内开环 8 步不可回收，六成任务接触丰富 | geo_guard 事后几何 → 学习型前瞻+后果预测+残差确认闭环 | 高（官方仿真数据现成） | 8×A100 训练、仿真集群、1.2 ms 推理 | 标签流水线→训练→否决 A/B→榜单 | sim2real 域差、误否决吃步骤分 | **本轮落地（算法 A51）** |
| C52 | OSE 在线自进化 | 失败回合学费不能白付 | UDPO 离线 RLHF → 记忆检索+TTA+测试间 LoRA 三层 | 高（FAISS/LoRA 标准件） | 回合日志、测试间隙训练窗口 | 记忆库→检索 A/B→TTA→LoRA | 规则合法性未核实、记忆自毒化 | **本轮落地（算法 A52，双模式）** |
| C53 | MCR 多模态大模型反思器 | 语义层失败需语义层裁判 | ARP 策略内 CoT → 外挂冻结 VLM 显式验证/干扰/归因 | 高（开源 7B VLM） | 选手侧单卡 24G | prompt 工程→IRTD 融合→归因→异步服务化 | 相关性幻觉、反压主循环 | **本轮落地（算法 A53）** |
| C54 | FRE 前瞻-反思-进化闭环 | 三灵感词首尾相接成时间闭环 | 单点 guard → 三器固定点联合调度 | 中（联合项调参敏感） | 复用 C51–C53 | 固定点联合项→消融→联调 | 联合权重互锁退化 | **本轮落地（算法 A54）** |
| C47 | SICF 状态隔离 | 官方规范强制端口隔离 | 四模态大网络 → 三段工程隔离 IE-SI | 高 | 复用 | reset/端口/缓存三段自检 | — | **收缩落地（并入接口工程）** |
| C49 | USE 场景语义嵌入 | 未见场景需语义先验 | — | — | — | — | — | **并入 C53** |
| C48/C50 | 多机器人协同/基准 | — | 与单机单端口赛制冲突 | — | — | — | — | **赛后冰柜（冻结）** |
| C43–C46 | UATP/MDHRIQE/UBL/UDPO | R17 主线 | — | — | — | — | — | 保留（A43–A46） |
| C1–C42 | 历代栈 | — | — | — | — | — | — | 保留（A1–A42） |
<!-- ARTIFACT:END -->