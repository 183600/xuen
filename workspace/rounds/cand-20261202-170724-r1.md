<!-- IDEA:START -->
**灵感词**：数据配比、视觉伺服、任务分解

**转向说明**：上一研究线停在 DVR-v41 的「触觉-微调-云边三角认证」。本轮不再沿 DVR 编号，转到可实测的 UniBot 世界挑战赛：Unitree G1、32 项桌面操作、单一通才模型、5 类泛化各 2 次、单次 180 秒、远程 API、自行部署。保留的方法论只有一条：先把「不知道」命名成显式对象，再为每个失败模式设计可验证的接口；但研究对象从「证书」换成「阶段、数据与接触误差」。赛事事实：32 个任务、33,276 条真机 episode、18,282,246 帧、169.28 小时、4 路 30fps 相机；任务 2–5 个评分步，共 94 步、每任务 100 分；难度为 12 Easy / 12 Medium / 8 Hard [S1–S8]。

**直觉 1（数据配比）**：数据不是均匀的，也不是「任务数均衡」就等于「监督均衡」。32 个任务的 episode 数只在 969–1533 之间，但单条时长从 HangCup 的 6.2 秒到 ToolboxStorage 的 37.6 秒；如果按帧均匀采样，最长任务相对最短任务的权重是 6.16 倍，而按 episode 均匀采样只有 1.58 倍。更关键的是，评测按「位置、干扰物、桌面背景、未见物品、人为干扰」五类各 2 次打分，训练集却主要是常规场景；按任务平均采样优化的是「平均任务」，不是「最差泛化轴」。所以数据配比应从 task-level 升级为 task × phase × axis 的立方体：先任务等权，再阶段回火，最后按泛化轴的验证缺口重加权。没有 axis 标签时，用增强来源（换背景、插干扰物、换物体外观、叠人手）做代理组，按最差组而不是平均值调权。数据利用率也有汇率：约 8 个仿真样本抵 1 个遥操作样本，约 10 个人类视频样本可能抵消 1 个遥操作样本的收益 [S10]；因此每条外部数据必须过「exchange-rate gate」，在留出真机上证明最差轴有增益才准入，不能因为「数据越多越好」而盲目混。

**直觉 2（视觉伺服）**：榜首成功率不到 30% 的公开快照只能算弱信号，因为该榜单页源码自述是随机生成的占位内容、官方仍标「即将发布」；但任务设置本身足以说明瓶颈不在「听不懂指令」，而在接触末段的对位、插入、拧开、拉拉链和扰动恢复。VLA 的动作块在两次 API 调用之间是开环的；腕部相机在接触末段提供局部误差，WM-VS 已用 DINOv2 的 4D servo 坐标把「动作是否让误差收缩」显式化，VGM-VS 在 USB-C/RAM 插入上做到 30Hz、亚毫米级终端精度 [S11–S12]。但它们是独立伺服器，不是通才 VLA。我们要的是「阶段门控的腕部伺服残差」：只在接触阶段叠加小幅修正，不接管整条轨迹；跟踪置信度低、目标不确定或相位不对时立刻回退给 VLA。远程 API 的延迟是硬约束，伺服频率不可能无限高；必须把 action chunk、图像分辨率、相机数和 p95 延迟一起设计，否则「视觉伺服」只是离线幻觉。

**直觉 3（任务分解）**：32 个任务共有 94 个评分步，每步 20–50 分；排名先看平均成功率，再按平均步骤分破平。这意味着「阶段」不仅是语义分解，也是评分单元。可以把赛题 rubric 当成弱监督：自动分割演示轨迹，把 2–5 个评分步对齐到轨迹段，训练阶段头与进度头；完成一步就推进，卡住就重试当前步。这样单模型也能获得「分解」的好处，而不违反「不得混合多个模型」的约束。PAMAE 的 phase-aware MoE、Move-Then-Operate 的双专家、RePlan-VLA 的外部进度 VLM 都证明了阶段/进度信号有效，但它们分别依赖额外专家或第二个模型 [S13–S15]；赛题要求一个模型，所以阶段必须是共享 token/head，而不是第二个模型。

**耦合洞见**：这三个词不是三个模块，而是同一个「阶段坐标系」的三种用法：数据配比按阶段分配监督，视觉伺服按阶段决定何时闭环，任务分解按阶段计算进度与重试。阶段错，三者一起错；阶段对，三者互相验证。这是本轮最想押注的结构性机会：与其再堆一个更大的 VLA，不如把「阶段」做成数据、控制、评分三者的共同坐标系。

**关键洞见**：

- 数据配比的目标不是「平均 loss 最低」，而是「最差 task × axis 单元最高」；任务等权、阶段回火、轴缺口重加权，三件事缺一不可。
- 伺服不是「替代 VLA」，而是「在 VLA 不确定的接触末段，用腕部视觉把误差压到插入容差内」；必须阶段门控、幅度裁剪、置信度回退。
- 分解不是「多模型编排」，而是「单模型内的阶段 token + 评分步进度头 + 受限重试」；不引入第二个模型。
- 三者共享同一个阶段标签，因此可以用一个便宜的阶段 F1 作为总开关：阶段不可信时，退回保守的 task-level 策略。

**本轮最大风险**：阶段坐标系错位——用评分文本自动对齐出的阶段与真实接触阶段不一致，导致数据配比放大错误样本、伺服在错误时刻介入、进度头提前宣告完成；离线指标越好，真机越差。缓解：多分割器投票 + 人工审计 94 个边界 + 阶段 F1 门控 + 伺服/重试可回退。

**新灵感词子轮**：下一轮引入「接触力/滑移」与「远程推理延迟」，检验阶段门控伺服在力觉缺失、网络抖动下的退化；若赛题不提供力觉，用夹爪电流/本体位移做代理。

**结尾一句话**：本轮最大的风险是——当我们把「阶段」当成数据、控制、评分三者的共同坐标系时，阶段标签一旦错位，配比、伺服、重试会同时把错误放大，而且离线指标会掩盖它。

来源：UniBot 官方站 https://unibot.unitree.com/ 、任务页 https://unibot.unitree.com/challenges.html 、参赛手册 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 、提交模板 https://github.com/unitreerobotics/unibot_submission 、数据集合 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；均检索于 2026-12-02。榜单页 https://unibot.unitree.com/leaderboard.html 源码自述为随机生成占位，未作为事实使用；完整来源表见产物区 §12。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 一句话主张

**PASS-VLA（Phase-Axis-Servo-Score VLA）**：把「评分步对齐的阶段」作为数据配比、腕部视觉伺服、进度重试的共同坐标系；只部署一个 checkpoint，完成 32 项任务、5 类泛化下的单一通才策略。它不是「再堆一个更大的 VLA」，而是把有限真机监督压到最差 task × phase × axis 单元上，并在接触末段用腕部闭环把误差压进插入容差。

本轮从上一研究线的 DVR-v41 转向 UniBot 赛题；不再沿用 DVR 的证书编号，只保留「把隐性失败模式显式化」的方法论。下面所有赛事事实均标注来源与检索日期（2026-12-02），来源表见 §12。

## 1. 事实核验

### 1.1 赛制与接口（已确认）

| 项目 | 事实 | 来源 |
|---|---|---|
| 平台 | Unitree G1 人形机器人，桌面操作 | [S1][S2] |
| 任务 | 32 项，统一多任务通才模型；单任务测试通道不计分 | [S2][S4] |
| 评测 | 每任务 10 次 = 5 类泛化 × 2 次；单次最长 180 秒 | [S4][S5] |
| 排名 | 先 32 任务总平均成功率，再总平均步骤分，仍相同则提交早者靠前 | [S4][S5] |
| 泛化 | 位置、干扰物、桌面背景、未见物品、人为干扰 | [S4][S5] |
| 部署 | 选手自行部署；官方通过远程 API 调用；不提供算力 | [S4][S5] |
| 数据 | 每队获得 32 个任务全部真机数据 | [S4][S5] |
| 接口 | 一个 policy 类：`metadata`、`get_action(obs)`、`reset()` | [S6] |
| 控制 | `control_space` 为 `joint` 或 `ee`，二者互斥；`action_chunk_size >= 1` | [S6] |
| 观测 | 4 路 480×640 RGB；语言指令；左右臂、夹爪、EE pose、lower body | [S6][S8] |
| 多机 | 评测使用 N 台测试机器人，需从 8765 起暴露恰好 N 个连续端口 | [S6] |

**接口域差**：训练数据相机键为 `head_stereo_left/right`、`wrist_left/right`；评测观测键为 `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`。训练数据还有 `state_torso`、`state_d435` 等，但评测只发送 `obs_delta_indices` 声明的键。提交前必须做键映射、分辨率一致性和时间对齐检查；不能假设训练相机与评测相机同名同内外参 [S6][S8]。

### 1.2 数据审计（32 个 HF 数据集求和 [S3][S7]）

| 指标 | 数值 |
|---|---|
| 任务数 | 32 |
| episode 总数 | 33,276 |
| 帧总数 | 18,282,246 |
| 总时长 | 169.28 小时 |
| 相机 | 4 路，480×640×3，30fps，AV1 |
| episode 范围 | 969（PaperCupStacking）–1533（ColorArrangement） |
| 单条时长范围 | 6.2 秒（HangCup）–37.6 秒（ToolboxStorage） |
| 评分步 | 94 步；11 个任务 2 步、14 个任务 3 步、5 个任务 4 步、2 个任务 5 步 |
| 难度 | 12 Easy / 12 Medium / 8 Hard；每任务 100 分 |

**采样偏斜的硬数字**：若按帧均匀采样，ToolboxStorage（1,199,136 帧，11.10h）相对 HangCup（194,564 帧，1.80h）的权重是 **6.16×**；若按 episode 均匀采样，ColorArrangement（1533 条）相对 PaperCupStacking（969 条）只有 **1.58×**。两者都不是「阶段均衡」：一个被长任务主导，一个被短任务主导。PASS-VLA 先任务等权，再阶段回火，最后按泛化轴缺口重加权，避免这两种偏斜。

**泛化标注缺口**：32 个任务中，23 个任务的 `info.json` 有 `unseen_object_3` 备注，30 个任务有 `human_1_note` / `human_4_note`；T31（pencil_case）与 T32（syring_water）没有这些备注。位置、干扰物、桌面背景三类没有逐任务明细，只能从数据与评测说明推断。因此「5 类泛化」在训练集中不是 5 个有标签的域，而是需要用增强/仿真/扰动构造的代理域；不能把测试集当训练集。

### 1.3 榜单可信度

官方排行榜页面显示「即将发布」，但 HTML/JS 源码自述榜单行是「randomly-generated leaderboard ... purely to sit (blurred) behind the ... overlay」；当前 8 行（20.5%–29.7%）是前端随机占位，不是官方成绩 [S9]。因此：

- 「榜首不到 30%」只能作为**弱信号**，不能作为 baseline 或事实引用。
- 真正的难度证据来自赛制：32 任务 × 5 类泛化 × 单模型 × 180 秒；这已经足以支持「接触末段与最差轴是瓶颈」的判断。
- 任何「超过某榜单模型」的表述都应避免；应使用官方提交后的真实成绩。

## 2. 瓶颈假设

| 编号 | 假设 | 可观测证据 | 对应模块 |
|---|---|---|---|
| H1 | 任务平均成功掩盖最差泛化轴 | 5 类泛化各 2 次；训练集无 axis 标签 | PAM |
| H2 | 接触末段样本/监督不足 | 8 个 Hard 任务多为插入、拧开、折叠、装包；长任务帧多但接触段占比未知 | PAM + WSR |
| H3 | 动作块开环 + 远程延迟导致扰动后无法回拉 | API 按 chunk 调用；human_1/human_4 会移动物体 | WSR + PAR |
| H4 | 长程误差累积，失败后不会重试 | 94 个评分步；180 秒硬超时 | SAPI + PAR |
| H5 | 训练/评测相机域差与接口差异 | 训练键 `head_stereo_*`/`wrist_*` vs 评测 `cam_*`；N 端口并发 | Runtime |

这些假设不要求全部成立才推进；每个模块都设「离线代理 → 小规模真机 → 官方提交」三级门控。

## 3. 总体架构

```
language + static rubric plan
          |
4 cameras + proprio -> shared VLM/ER backbone -> action expert -> action chunk
                              |                        |
                              |-> phase head --------->|-> phase token / gate
                              |-> progress head ------>|-> advance / retry
                              |-> wrist servo head --->|-> residual blend
                                                       |
                                                 one checkpoint, no task-specific weights
```

**单模型约束的实现方式**：

- 一个 checkpoint；32 个任务只通过 `observation.language` 条件化，不训练 32 个 task head。
- 阶段计划来自赛题 rubric 的离线解析表（32 条指令 → 2–5 个阶段），是任务元数据，不是第二个模型。
- 阶段头、进度头、伺服头都是共享 backbone 上的轻量 head；若组织方对「辅助模块」解释严格，则把阶段/进度蒸馏进 action expert，伺服退化为确定性预处理/控制器，仍保持一个学习模型。
- 不做 task-specific LoRA 路由；若做 LoRA，也只做全局一个，避免「多模型」争议。

## 4. 模块一：阶段-泛化轴数据配比（PAM）

### 4.1 定义

设训练集 `D = {(o_t, a_t, τ, p_t)}`，`τ` 为任务，`p_t` 为 SAPI 产生的阶段。对任务 `i`、阶段 `p`、代理泛化组 `g`，定义：

- `N_{i,p}`：该任务该阶段的帧数；
- `s_{i,p,g}`：自然采样份额；
- `b_{i,p}`：困难/接触阶段指示（Hard 任务、插入/对位/折叠/拧开等）；
- `d_{i,p}`：留出集上的阶段失败率或动作误差分位数；
- `gap_{i,p,g}`：该单元相对目标成功率的缺口。

采样权重：

```
B_i = B / 32
q_i(p) ∝ N_{i,p}^ρ · (1 + λ·b_{i,p}) · (1 + μ·d_{i,p})
q_i(g | p) ∝ exp(η · gap_{i,p,g})
w_{i,p,g} = clip(q_i(p)·q_i(g|p) / s_{i,p,g}, 0.25, 3.0)
```

`ρ = 0.5` 用于回火：既不让短阶段被淹没，也不让长阶段被过度采样。`clip` 防止某个单元被放大到过拟合；下限 0.25 防止灾难性遗忘。`gap` 用留出真机或代理验证估计；没有 `g` 标签时，用增强来源（背景替换、干扰物插入、物体外观替换、人手叠加）作为代理组。

### 4.2 外部数据准入

数据利用率定律给出量级：约 8 个仿真样本 ≈ 1 个遥操作样本；约 10 个人类视频样本可能抵消 1 个遥操作样本的收益 [S10]。因此：

- 外观保持的增强（换背景、颜色、压缩、裁剪、干扰物贴图）可免费使用，但必须在留出真机上验证不改变动作语义。
- 几何/物理变化（新物体形状、新位置、新接触）优先用仿真；按 8:1 汇率折算后，只有 `ΔS_worst / GPU_hour` 超过阈值才准入。
- 人类视频只用于阶段先验/语义特征，不直接当动作监督；若最差轴验证下降，立即剔除。
- 合成数据权重上限 20%；Hard/接触阶段可到 30%，但必须通过消融证明。

### 4.3 算法骨架

```
PAM_Epoch:
  for i in 1..32:
    B_i = B / 32
    for j in 1..B_i:
      p ~ q_i(p)
      g ~ q_i(g | p)
      t ~ Uniform(frames(i, p, g))
      add (i, p, g, t)
  loss = L_action + λ1·L_phase + λ2·L_progress + λ3·L_rank
```

`L_phase` 为阶段分类/软标签损失；`L_progress` 为评分步完成度损失；`L_rank` 为阶段内进度单调性排序损失。三者共享 backbone，不增加部署模型数。

### 4.4 与现有工作的差异

SARI 用「仿真 approach + 真机 contact」的 phase-split 共训，DEED 用演示扩展 + 分层采样，PAMAE 用 phase-aware MoE；它们分别证明了「按阶段分配数据/专家」有效 [S13][S16][S19]。PASS-VLA 的差异是：不依赖数字孪生或额外专家，而是在 32 任务真实赛题上做 task × phase × axis 的三维重加权，并把评分 rubric 作为阶段标签与进度监督；同时用 exchange-rate gate 防止合成数据负迁移。

## 5. 模块二：评分步对齐的阶段归纳（SAPI）

### 5.1 从 rubric 到阶段边界

每个任务的 `info.json` 给出 2–5 个 `score_steps`，每步 20–50 分；32 任务共 94 步。SAPI 的流程：

1. **解析 rubric**：把每个评分步转成「动作 + 对象 + 目标状态」的三元描述，例如「夹住网口再夹住网线」「把网线拔出」。
2. **自动分割**：对每条演示计算 EE 线速度/角速度、夹爪开合、头部/腕部光流、目标物体关键点；用 PELT/变点检测得到候选边界；候选段数约束为 rubric 步数 `K_i`。
3. **多分割器投票**：速度分割、夹爪事件分割、VLM 关键帧描述三个来源投票；冲突边界进入人工审计。
4. **人工审计**：94 个边界，按每任务 2–5 个边界计，约 2–3 小时可完成；审计后冻结标签，训练/验证按 episode 划分，避免同轨迹帧泄漏。
5. **阶段词表**：除任务内步索引外，再映射到 12 个任务无关语义阶段：`approach, grasp, lift, transport, align, insert, rotate, press, fold, release, regrasp, recover`。步索引用于进度，语义阶段用于伺服门控。

### 5.2 进度头

进度头输入当前观测、语言、当前步索引与语义阶段，输出当前评分步的完成概率 `c_k`。训练标签：

- 边界之后、下一步之前的帧为正；边界之前为负；
- 用评分点 `points_k` 加权，使 50 分步骤的进度误差比 20 分步骤更重要；
- 加单调性排序损失：同一步内后一帧的 `c_k` 不应显著低于前一帧。

运行时用滞回：`c_k > 0.8` 连续 3 步才推进；`c_k` 的斜率连续 5 步 ≤0 或步内耗时超过预算，则触发重试。这样避免 VLM 单帧误判导致提前跳步。

### 5.3 受限重试状态机

```
k = 1
while k <= K:
  execute current phase with VLA + optional servo
  if progress(c_k) > 0.8 for 3 steps:
    k = k + 1
  elif stalled for 5 steps or time_in_step > budget_k:
    if retry[k] < 2:
      retry[k] += 1
      move to safe pre-phase; replan
    else:
      abort trial; keep earned step score
  if elapsed > 180s: abort
```

`budget_k` 按任务平均时长与剩余步数分配；短任务允许更多重试，长任务更保守。重试只回退到当前步的安全预阶段，不清空已完成步骤；这直接服务于「成功率优先、步骤分破平」的排名规则。

### 5.4 与现有工作的差异

PAMAE 在仿真中验证 phase-aware MoE；Move-Then-Operate 用双专家做 move/operate 两阶段；RePlan-VLA 用外部进度 VLM + 冻结 VLA 做重规划 [S13][S14][S15]。PASS-VLA 的差异是：阶段来自赛题评分 rubric（94 步），进度头在单 checkpoint 内，重试受 180 秒和评分点约束；不引入第二个 VLM，也不把任务拆给多个模型。

## 6. 模块三：腕部视觉伺服残差（WSR）

### 6.1 4D servo 坐标

对腕部图像中的目标区域，用冻结 DINOv2 特征做对应，得到 4D 坐标：

```
z_t = [u_t, v_t, log s_t, θ_t]
e_t = z*_t - z_t
```

`u,v` 为平移，`s` 为尺度（近似深度），`θ` 为平面内旋转；`z*` 来自当前评分步结束时的演示关键帧或 rubric 目标区域。WM-VS 已证明这种 target-centric、progress-aligned 的坐标可用于闭环视觉伺服，且不需要在线轨迹优化 [S11]；VGM-VS 进一步用视觉几何模型在 USB-C/RAM 插入上做到 30Hz、亚毫米级终端精度 [S12]。PASS-VLA 不重复造独立伺服器，而是把 4D 误差作为 VLA 的残差修正。

### 6.2 残差融合

```
Δξ_t = λ · J^+ (z_t) · e_t
a_t = a_t^VLA + κ(p_t, c_t) · clip(Δξ_t, δ_max)
```

- `J` 为腕部相机图像雅可比；若标定不可靠，用演示对训练一个小残差头，输入腕部特征 + 当前 EE pose + `e_t`，输出 `Δξ`。
- `κ` 为阶段门控：`align/insert/rotate/press/fold` 为 1，`transport/approach` 为 0；`c_t` 为跟踪置信度，低于阈值时 `κ=0`，回退 VLA。
- `δ_max` 每 chunk 限制在约 2cm / 0.1rad；对动作块内第 `j` 步用 `γ^j` 衰减（`γ≈0.7`），避免开环段过度修正。
- 若 `get_action` 每步调用，则 `chunk=1` 可做全闭环；若每 chunk 调用，则 `chunk=4`，伺服装在 chunk 边界，仍比纯开环多一次反馈。
- 目标不可信（未见物体、遮挡、跟踪漂移）时，不用学习残差硬猜；退回 VLA 或经典 IBVS，并降低该步的 κ。

### 6.3 训练与回退

- **Stage A（零样本）**：用标定 + 经典 IBVS 做兜底，先在本地 example_env 验证符号与尺度。
- **Stage B（学习残差）**：冻结 VLA，采集演示中的「当前帧 → 当前步目标」对；对图像做裁剪/亮度/遮挡/物体位移扰动，训练残差头预测专家 `Δξ`；用验证集检查残差是否在 transport 阶段被误激活。
- **Stage C（联合微调）**：只解冻 action expert 的最后几层，联合 `L_action + λ_servo L_servo`；若真机抖动，回退 Stage B。

### 6.4 与现有工作的差异

WM-VS 是独立的 7-DoF eye-to-hand 伺服框架；VGM-VS 是独立的 PBVS 管线 [S11][S12]。PASS-VLA 的差异是：把 4D 伺服残差嵌入一个 32 任务通才 VLA，用阶段/进度门控，只用腕部相机，且受远程 API chunk 与延迟约束；目标是「在 VLA 不确定的接触末段补一刀」，不是替代 VLA。

## 7. 单模型与远程 API 运行时

### 7.1 metadata 建议

```python
{
  "control_space": "ee",
  "obs_delta_indices": {
    "observation.language": [0],
    "observation.images.cam_left_high": [0],
    "observation.images.cam_right_high": [0],
    "observation.images.cam_left_wrist": [-2, 0],
    "observation.images.cam_right_wrist": [-2, 0],
    "observation.state.left_arm": [-4, -2, 0],
    "observation.state.right_arm": [-4, -2, 0],
    "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
    "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
    "observation.state.left_gripper": [-4, -2, 0],
    "observation.state.right_gripper": [-4, -2, 0],
    "observation.state.lower_body": [0]
  },
  "image_resize": {
    "observation.images.cam_left_high": [180, 240],
    "observation.images.cam_right_high": [180, 240],
    "observation.images.cam_left_wrist": [180, 240],
    "observation.images.cam_right_wrist": [180, 240]
  },
  "action_chunk_size": 4,
  "token": "<issued-token>"
}
```

选择 `ee` 的理由：伺服残差天然在 EE 空间叠加；训练数据同时有 EE pose 与 joint action，EE 可直接监督。`action.pivot`、`action.left/right_gripper` 仍按共享键返回；若真机上 joint 更稳，则把 EE 残差经 IK 转 joint，做 A/B。

### 7.2 带宽与延迟预算

- 4 路 180×240×3 uint8 ≈ 518,400 字节/帧；若每 4 步调用一次（chunk=4，30Hz），约 3.9MB/s/机器人；若每步调用，约 15.6MB/s/机器人。
- 目标：p50 推理 <80ms，p95 <150ms；超过 200ms 时降级到 3 路相机（左高 + 双腕）或 160×213，必要时 chunk=8。
- `metadata` 在 episode 中固定，不能动态改相机数；降级方案要提前做多套配置并在本地验证，官方提交时选一套。
- 只声明模型真正需要的键，减少网络与序列化开销；`observation.language` 的 offset 必须为 `[0]`。

### 7.3 N 端口与状态隔离

README 明确：评测使用 N 台测试机器人，需从 8765 起暴露恰好 N 个连续端口；不同端口可能并发调用，且每个端口对应独立 episode，`reset` 和历史状态必须隔离 [S6]。

运行时设计：

- 一个共享推理后端 + N 个轻量端口；或 N 个独立进程（若显存允许）。共享后端必须支持并发批处理，按端口维护 `history / phase / progress / servo tracker / last_action`。
- 每端口独立 `reset()`，不共享 KV cache、不共享阶段状态。
- 启动时做 100 次 dummy 推理预热；固定显存分配；启用 FP16/INT8；监控 p95。
- 返回动作必须无 NaN/Inf、形状正确、token 正确（`metadata.token` 与每步 `meta.token` 双重校验）；避免异常动作被组织方记为不可信。
- 超时/异常时返回上一 chunk 的安全保持动作，而不是随机动作；保证服务不崩。

## 8. 训练与落地计划

### 8.1 基座选择

- **首选**：UnifoLM-WLA-1.0-Base（6B，G1 原生，约 2,500 小时真机、64 任务，Apache-2.0，已开放 action expert 微调代码）[S17]。它已经具备 G1/夹爪/桌面操作先验，适合作为赛题初始化。
- **备选**：MolmoAct 2（开放权重、action reasoning + flow matching、LeRobot 集成）[S18]；或 π0.5 / GR00T N1.5 作为跨基座对照。
- **选择规则**：用同一份 32 任务数据做 1–2 天小规模适配，比较「零样本 + 少量微调」的 held-out 成功率；不因榜单名字选基座。

### 8.2 阶段计划

| 阶段 | 内容 | 产出 | 门控 |
|---|---|---|---|
| 0 | 数据审计、相机键映射、SAPI 分割与 94 边界审计、episode 划分 | 阶段标签、代理泛化集 | 阶段 F1 ≥0.75 |
| 1 | 多任务微调；任务等权 + 阶段回火；action/phase/progress 辅助损失 | 单 checkpoint v1 | 留出任务成功率不低于 task-uniform baseline |
| 2 | Hard/接触阶段上采样；轴增强；最差组重加权 | v2 | 最差 axis 代理提升 ≥1pp，平均不降 |
| 3 | 腕部伺服残差；扰动训练；阶段门控 | v3 | 9 个精确插入/对位任务提升，transport 不降 |
| 4 | 运行时：N 端口、并发、chunk、图像 resize、p95 延迟 | 可提交服务 | p95 <150ms，无非法动作 |
| 5 | 本地 shadow eval + 官方提交；失败切片复盘 | 榜单成绩与错误报告 | 逐轴分析，不只看平均 |

### 8.3 算力与数据

- 6B 全参微调：约 8×H100 80GB，batch 8–16，1–2 个 epoch；若资源不足，冻结 VLM，只训 action expert + LoRA。
- 轻量方案：2×A100 80GB 或 4×RTX 4090，LoRA + action expert；推理 1×H100（6B FP16）或 1×4090（4B/INT8）。
- 数据划分：按 episode 90/10；代理泛化集按「未见物体/背景/干扰物/初始位置」分组，确保同一场景不跨 split；不允许同轨迹相邻帧泄漏。
- 增强只做外观保持变换；几何变化用仿真并过 exchange-rate gate；人类干扰用脚本化物体位移 + 恢复演示，不直接把测试干扰当训练。

## 9. 实验设计与通过/淘汰标准

### 9.1 离线代理指标

| 指标 | 用途 | 通过线 |
|---|---|---|
| 阶段 F1 / 边界误差 | 阶段标签质量 | F1 ≥0.75；边界误差 ≤0.5s |
| 进度 AUC / 提前完成率 | 进度头可信度 | AUC ≥0.8；提前完成率 ≤10% |
| 分阶段动作 MSE | 阶段条件化是否伤害动作 | 接触阶段下降，transport 不升 |
| 终端位姿误差 | 伺服增益 | 9 个精确任务中 ≥6 个下降 |
| 代理泛化成功率 | 最差轴 | 最差 axis 提升 ≥1pp |

### 9.2 在线评测

- 官方：32 任务 ×10 次 = 320 trials；记录成功率、步骤分、每轴成功率、p50/p95 延迟、非法动作数。
- 本地 shadow：用脚本化位置偏移、背景替换、干扰物、物体替换、物体中途移动模拟 5 轴；只作为筛选，不替代官方。
- 统计：10 次/任务的方差很大；用 bootstrap 给置信区间，避免把 1–2 个任务的小波动当全局提升。

### 9.3 消融

| 消融 | 比较 |
|---|---|
| 数据配比 | episode-uniform / frame-uniform / task-equal / +phase / +axis |
| 阶段 | 无阶段 token / oracle 阶段 / 预测阶段 |
| 伺服 | 关 / 全程开 / 阶段门控 / 阶段+置信度门控 |
| 进度 | 无重试 / 固定重试 / 进度触发重试 |
| 相机 | 4 路 / 3 路 / 2 路；180×240 / 240×320 |
| chunk | 1 / 4 / 8 |
| 基座 | WLA / MolmoAct2 / π0.5 |

### 9.4 淘汰标准（kill criteria）

- 阶段 F1 <0.75：关闭伺服门控与进度重试，只保留数据配比；先修标签。
- 伺服使 transport 任务平均下降 >2pp：限制到 9 个精确任务，或只保留经典 IBVS 兜底。
- 轴增强在留出真机下降：剔除该增强源；不接受「离线好、真机差」。
- p95 延迟 >200ms 且降级后仍不达标：减相机/降分辨率/换更小基座；不提交不稳定服务。
- 官方前 64 次 trial 中非法动作 >0：暂停提交，修接口与动作裁剪。

## 10. 风险与缓解

| 编号 | 风险 | 概率/影响 | 缓解 | 触发信号 |
|---|---|---|---|---|
| R1 | 阶段标签错位，三模块同时放大错误 | 高/高 | 多分割器投票 + 94 边界人工审计 + F1 门控 + 可回退 | 阶段 F1 <0.75；进度头提前完成 |
| R2 | 伺服与 VLA 冲突，接触时抖动 | 中/高 | 阶段门控、幅度裁剪、置信度回退、低通 | transport 退化；EE 振荡 |
| R3 | 远程延迟/带宽使伺服名存实亡 | 高/高 | chunk=4、180×240、3 路降级、p95 监控 | p95 >200ms；动作块积压 |
| R4 | N 端口并发/状态串扰 | 中/高 | 每端口独立状态；共享后端加锁/批处理；压测 | 不同端口动作相同；reset 未清 |
| R5 | 增强改变动作语义 | 高/中 | 只做外观保持增强；几何变化走仿真；留出真机验证 | 代理提升但真机下降 |
| R6 | 单模型规则解释风险 | 中/高 | 一个 checkpoint；辅助头共享 backbone；不部署第二模型 | 组织方规则更新 |
| R7 | 榜单占位数据误导选型 | 高/中 | 只信官方成绩；基座用本地 held-out 选 | 引用随机榜单 |
| R8 | 训练/评测相机域差 | 高/中 | 键映射、分辨率/裁剪一致、颜色/压缩增强、腕部相对伺服 | 本地换相机即崩 |
| R9 | 未见物体泛化不足 | 高/中 | 语言/affordance 目标、部件级匹配、leave-one-object-out | unseen 轴明显低 |
| R10 | 10 次 trial 方差大 | 高/中 | bootstrap、按轴报告、保守提交 | 单任务波动大 |

## 11. 与现有工作的差异

| 工作 | 已证明 | 与 PASS-VLA 的区别 |
|---|---|---|
| 数据利用率定律 [S10] | 遥操作/仿真/人类视频有可量化汇率 | 只给数据源汇率；PASS-VLA 把它变成 task×phase×axis 的准入规则与最差组目标 |
| PAMAE [S13] | phase-aware MoE 在仿真多阶段任务提升 | PAMAE 依赖额外专家与粗阶段；PASS-VLA 用单 checkpoint + 评分步标签 + 数据配比，不靠 MoE 取胜 |
| Move-Then-Operate [S14] | move/operate 双专家阶段解耦 | 双专家是结构解耦；PASS-VLA 把阶段作为共享 token/head，并加入腕部伺服与评分重试 |
| DEED [S19] | 演示扩展 + 分层采样 + 闭环执行 | 面向 5 个 MetaFine 任务；PASS-VLA 面向 32 任务、5 轴泛化与评分步 |
| SARI [S16] | 仿真 approach + 真机 contact 的 phase-split 共训 | 需要数字孪生/场景重建；PASS-VLA 以真实 32 任务为主，用汇率门控合成数据 |
| WM-VS [S11] / VGM-VS [S12] | 4D servo / PBVS 可做到 30Hz、亚毫米 | 独立伺服器；PASS-VLA 把残差嵌进通才 VLA，阶段门控，受 API chunk 约束 |
| RePlan-VLA [S15] | 外部进度 VLM + 冻结 VLA 可重规划 | 需要第二个 VLM；PASS-VLA 用单模型内进度头 + rubric 计划，避免多模型 |

## 12. 来源与检索日期

| 编号 | 来源 | 链接 | 检索日期 | 用途/备注 |
|---|---|---|---|---|
| S1 | UniBot 官方站 | https://unibot.unitree.com/ | 2026-12-02 | 赛事入口、平台 |
| S2 | 任务页 | https://unibot.unitree.com/challenges.html | 2026-12-02 | 32 任务与 slug |
| S3 | 任务 info 示例 | https://unibot.unitree.com/tasks_v2/fold_towel/info.json | 2026-12-02 | 评分步、难度、泛化备注；32 个均已抓取 |
| S4 | 参赛手册（中文） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 2026-12-02 | 赛道、泛化、180s、排名；经代理仅读到 2.2，后续章节未验证 |
| S5 | 参赛手册（英文） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 2026-12-02 | 规则交叉核对；同样可能截断 |
| S6 | 提交模板 README | https://github.com/unitreerobotics/unibot_submission | 2026-12-02 | policy 接口、观测/动作、chunk、token、N 端口 |
| S7 | HF 数据集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-02 | 32 数据集、episodes/frames 汇总 |
| S8 | 数据 README | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-02 | LeRobot v3.0、4 相机、30fps、state/action 字段 |
| S9 | 排行榜 | https://unibot.unitree.com/leaderboard.html | 2026-12-02 | 页面标「即将发布」，源码自述随机占位；不作事实 |
| S10 | CVPR 2026 数据利用率定律 | https://openaccess.thecvf.com/content/CVPR2026F/papers/Shi_Teleoperation_Simulation_or_Human_Video_Data_Utilization_Law_for_Robot_CVPRF_2026_paper.pdf | 2026-12-02 | 8:1 仿真/遥操作、人类视频负迁移量级 |
| S11 | WM-VS | https://arxiv.org/abs/2609.20892 | 2026-12-02 | DINOv2 4D servo、progress-aligned 闭环 |
| S12 | VGM-VS | https://arxiv.org/abs/2609.28312 | 2026-12-02 | 30Hz PBVS、USB-C/RAM 插入、亚毫米 |
| S13 | PAMAE | https://arxiv.org/abs/2606.27144 | 2026-12-02 | phase-aware MoE、仿真多阶段任务 |
| S14 | Move-Then-Operate | https://arxiv.org/abs/2604.23620 | 2026-12-02 | move/operate 双专家、MLLM 阶段标注 |
| S15 | RePlan-VLA | https://arxiv.org/abs/2611.23843 | 2026-12-02 | 外部进度 VLM + 冻结 VLA 重规划 |
| S16 | SARI | https://arxiv.org/abs/2610.02804 | 2026-12-02 | phase-split sim-real 共训 |
| S17 | UnifoLM-WLA-1.0 | https://github.com/unitreerobotics/unifolm-wla | 2026-12-02 | 6B、G1、2500h、64 任务、Apache-2.0、微调代码 |
| S18 | MolmoAct 2 | https://allenai.org/blog/molmoact2 | 2026-12-02 | 开放 action reasoning + flow matching 基座；备选 |
| S19 | DEED | https://arxiv.org/abs/2610.40430 | 2026-12-02 | 演示扩展 + 分层采样 + 闭环执行 |

**来源限制**：Feishu 手册经代理只读到 2.2「比赛资源」，后续评测流程/资源限制/提交细则未验证；任务介绍 wiki 几乎不可读，任务细节以 32 个 `info.json` 为准。排行榜是占位内容，不能作为 baseline。官方 N、测试机器人配置、相机标定与评测调用节奏未公开；这些必须在提交前用官方模板和本地 stub 复核。

## 13. 本轮结论

最值得押注的是：用「评分步对齐的阶段」作为数据配比、腕部视觉伺服、进度重试的共同坐标系，把 32 项任务、5 类泛化的有限真机监督压到最差 task × axis 单元上；最大的风险是阶段标签一旦错位，配比、伺服、重试会同时放大错误，而离线指标会掩盖它。
<!-- ARTIFACT:END -->
