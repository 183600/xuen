# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 7 轮（灵感词：通用操作 / 抓取 / 多轮对话）

> 检索日期：2027-01-01。注：用户消息再次称「第 1 轮」，状态文件已含第 6 轮（FORGE）成果；按「迭代优先、不推倒重来」原则，本轮记为**第 7 轮**，承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-DP-IL-FSE-VCDFC-D^4RTC-FSTAR-ASTRA-FORGE 全栈。本轮先做**事实重锚定**（§0），本轮检索带来三个此前未掌握的一手事实（**静态语言通道、rectified 双目、gripper_controls 双语义**），据此把灵感词落成 **STAGE**（Stereo-depth, grAsp-verification, Event-dialogue Engine）：**不推翻 FORGE 的 KFR/SRS/RAP，只把 SRS 升格为事件总线中枢，新增深度、抓取验证、内部对话三个增量**；同时轻修剪 RAP 的辨识项。

## 0. 本轮事实重锚定（一手来源，检索日期 2027-01-01）

| # | 事实 | 来源 |
|---|---|---|
| F1 | `observation.language` 为**整回合不变**的静态字符串（"unchanged throughout, no time axis"）——评测框架内**不存在外部对话轮**；语言是策略输入而非交互接口 | github.com/unitreerobotics/unibot_submission README §2（本轮重读） |
| F2 | 官方数据集 README 完整 schema：头双目为 **rectified stereo**（可在线立体匹配）；状态含 state_torso(6)/state_d435(6)/waist_state_joint(3)/recomputed_ee_valid(1)；动作含 action_torso(6)、**base_command(4: vx,vy,angle_z,height)**、**pivot(7: vx,vy,angle_z,pivot_3..5,height)**、**gripper_controls(4: left/right_trigger + left/right_squeeze)**；每轨迹带 task_index；LeRobot v3.0，30 fps，AV1，480×640 | huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup README |
| F3 | API 透传目录 ⊊ 数据集 schema：obs 仅 4 相机 RGB + 双臂 7 关节 + EE(6) + 夹爪开度(1) + lower_body(15)；**gripper_controls 的 trigger/squeeze 双语义、torso/d435 通道均未透传**——API 是数据集的有损视图，离线数据里的富通道可作在线量的监督/蒸馏目标 | F1 与 F2 对照 |
| F4 | UnifoLM-WMA-0 = 视频生成世界模型（DynamiCrafter 谱系）+ 动作头（Diffusion Policy/ACT/HPT 谱系），官方定位即「世界模型预测未来交互过程以增强决策」；另有 G1_Dex1_DiverseManip 128/256 同源数据 | github.com/unitreerobotics/unifolm-world-model-action README |
| F5 | UnifoLM-VLA-0（2026-01-29 发布训练/推理/权重）骨干 Qwen2.5-VL，代码谱系 openvla-oft/Isaac-GR00T/InternVLA-M1——**单目 RGB + 静态语言条件，无深度、无力觉**（榜单头部方案的代理画像） | github.com/unitreerobotics/unifolm-vla README |
| F6 | 挑战赛页：32 任务 / 32000 episodes / 169 h；每任务「得分点（满分 100）」步骤分结构（明细 JS 渲染不可抓取，结构确认、明细待核实）；参赛流程 = 注册→提交模型→预约测试→真机自动连→实时上榜 | unibot.unitree.com/challenges.html |
| F7 | 榜单页与运行记录页**仍为 Coming Soon**（本轮复查）——「榜首 <30%」继续按用户侧情报作工作假设 | unibot.unitree.com/leaderboard.html, /runs.html |
| F8 | 第三方数据档案：33,276 episodes / 169 h / 2026-06（kineticblocks）；开源 2026-10-15（superdata）——与官网 32,000 有出入，以官网口径为准 | kineticblocks.com/open-data/unitree-unibot-v1-challenge；superdata-robotai.com/en/datasets/unibot-v1-challenge/ |
| F9 | 32 任务全名单（集合页逐项核实）：HangCup / ArrangePlates / ArrangeTestTubes / ZipUp / ColorArrangement / Unlock / DisconnectEthernet / ConveyorSorting / FruitCollection / FoldTowel / OrganizeBookshelf / FruitSorting / SpellRobot / OrganizePencilCase / OrganizeStationery / StackBowls / StoreCups / OrganizeTools / PackDoll / PackBag / PackPhone / StoreEarphones / StorePaddle / PaperCupStacking / PickOutBatteries / ToolboxStorage / PlugCharger / SyringeWaterTransfer / PlugInEthernet / PlacePhotoFrame / RemovePinnedNote / PourOutMedicine——**约 24/32 任务以抓取开局** | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F10 | 规则手册在飞书（JS 门禁），5 类泛化场景细节继续标「待核实」 | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |

## 1. 思考过程（直觉 → 修剪 → 形式化）

### 1.1 三个灵感词的诚实映射

1. **多轮对话 → 反转：评测里没有对话，所以要自己造对话**。F1 判死「与评测器多轮交互」的幻想：语言整回合静态。但 get_action(obs) 每次都把 obs 交给**我们的策略服务**——喂给 VLA 的语言条件是内部自由组装的。把「多轮对话」内化为 IMD（Inner Multi-turn Dialogue）：维护内部对话状态 {原始指令, 子目标栈, 事件日志}，事件（抓取失败/滑动/干扰/子目标完成）触发子目标重写，以**指令后缀注入**（不改原句）更新 VLA 条件。这是 Inner Monologue（Huang et al., CoRL 2022, arXiv:2207.05608）的本地化改写：把「人类给的成功/失败反馈」换成 KFR+视觉+GVP 自重构的反馈——第 6 轮 SRS 检测事件，本轮 IMD 解释事件。
2. **抓取 → 第一漏斗的显式化**。F9 显示约 24/32 任务以抓取开局；若「<30%」成立，抓取段是最大的步骤分漏斗。F2 的 gripper_controls(trigger/squeeze) 双语义提示官方采集端本就区分「闭合到位」与「持续夹紧」——**抓取成败有免费监督可挖**。GVP（Grasp-Verification Prefix）：三重证据从 32k episodes 自动标注抓取成败，训轻量验证头，推理时 p_grip 低 → 交 SRS。
3. **通用操作 → 技能词表 + 立体深度两个结构杠杆**。32 任务 = 共享技能词表（reach/grasp/lift/transfer/place/insert/pour/deform/zip/bimanual）的组合；task_index + 分段器可免费产出阶段标注，用于课程加权与技能跟踪（C1 深化）。另一个被榜单忽视的杠杆是 F2 的 **rectified 双目**：单目 VLA（F5）没有深度，我们有两路头相机——240×320 下轻量立体匹配即得近场深度先验，直接加强「未见物品」轴与抓取定位（SDP）。

### 1.2 三个新创新点（C11–C13；清单全表见产物区 §0）

- **C11 SDP 立体深度先验**：头双目 rectified → GPU SGBM/轻量蒸馏网络（240×320，10 Hz 节流）→ 桌面平面 RANSAC 自检 → 稀疏深度 token 注入 VLA + 为 GVP 提供目标距离 z*。与 KFR 互补：KFR 管接触期（近场力），SDP 管接近期（远场几何）。标定不可信时自动降级单目（命题 74）。
- **C12 GVP 抓取验证前缀（+GPC 抓取优先课程）**：三重证据（夹持签名 e1/EE 上升 e2/腕相机目标消失 e3）自动标注 32k episodes 抓取成败 → 轻量验证头（≤5M，蒸馏）输出 p_grip；低 p_grip 触发 SRS 重试库；训练期抓取段上采样。监督全免费、推理 <1 ms。
- **C13 IMD 内部多轮对话**：事件总线（Event(type,payload,conf)）订阅 SRS/KFR/GVP/SDP 输出；事件触发子目标重写（受约束解码：技能词表 V_s ∪ 恢复短语 R_s，|V_s∪R_s|≈64；小 LLM 或 VLA 骨干文本头，异步线程、下一 chunk 生效）；**后缀注入保原句**；退化预案 = 纯查表（事件→短语），LLM 只做泛化增强。训练期必须做同轨迹多后缀增强，否则推理期注入是分布外。

### 1.3 与第 6 轮的衔接与修剪

- **SRS 升格为事件总线中枢**：KFR（力签名）、GVP（p_grip）、SDP（平面自检）的异常输出统一为 Event；重试库条目升级为「运动恢复动作 ⊕ 语义恢复后缀」对——运动层与语义层恢复同发。
- **RAP 轻修剪**：删除 β·Δlogdet F 主动辨识目标（KFR 已在线辨识，保留为监控指标），调度目标回归任务收益+风险。
- **延迟零加性**：三个增量全部异步或 <5 ms 同步（命题 77），主循环延迟预算不变，信誉审计安全。
- **C2 转产方向更新**：为 IMD 产「干扰事件→子目标短语」语料、为 GVP 产抓取失败段增广、为 SDP 产渲染双目对。

## 2. 形式化设定（命题 74–77，详证见产物区 §3）

- 命题 74（短基线立体深度近场误差界）：z=fb/d，σ_z=z²σ_d/(fb)；设 f≈320 px、b≈8 cm（均待实测）、σ_d≈0.2 px → z∈[0.5,0.8] m 内 σ_z≈2–5 mm，满足抓取预定位；平面自检失败即降级。
- 命题 75（GVP 三重证据标签噪声界）：证据按物体类别分桶后每证据误标 ε_i≤0.15，两票一致标签 η≈3ε²≈7%；500 段人工抽检校准 + 鲁棒损失。
- 命题 76（IMD 有界语义漂移）：受约束解码 u∈V_s∪R_s、|E|≤E_max=10/回合、L⊕u 分布内（训练期后缀增强）→ 条件输出漂移有界且逐事件可审计。
- 命题 77（延迟零加性）：SDP 2–4 ms@10 Hz 节流 + GVP <1 ms + IMD 异步 0 ms → 同步增量 <5 ms ≪ VLA 推理（数十 ms）。

## 3. 当前最大风险与本轮押注

**风险：GVP 自动标签的系统性偏差——「夹持成功」的代理证据（开度带内 + EE 上升 + 腕相机目标消失）在变形物（FoldTowel）、透明物、小物（电池）上系统性失效；若验证头学到的是「代理证据」而非「真实抓持」，真机上失效且评测侧无真值可察觉。缓解链：按物体类别分桶校准 ε_i → 集成分歧度作不确定度输出 → 低置信只记录不触发重试 → 本地 F/T 真值校验集复核——把第 6 轮「KFR 校准传递性」的洋葱再剥一层：这次是「免费标签的可信度」。**

**本轮押注：C12 GVP（抓取验证前缀）+ C11 SDP 深度先验注入其输入——32 任务共享的抓取第一漏斗，监督全免费、信息差最硬（立体深度 + 夹持力签名双通道，纯单目 VLA 榜单主流均不具备）、推理近零成本，同时兑现成功率与步骤分。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 7 轮设计产物（STAGE：Stereo-depth × Grasp-verification × Event-dialogue，承接 FORGE）

## 0. 持续迭代的创新点清单（第 7 轮版：3 新增、2 深化、1 简化、7 保留）

| # | 创新点 | 状态 | 动机（与现有方案差异） | 可行性 | 资源（数据/算力/接口） | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| C1 | 元域差通才底座（CEPH/VCDFC/D^4RTC 全栈） | **保留+深化** | F9/F2 免费结构：32 任务=技能词表组合；task_index+分段器产阶段标注 → 技能条件化训练与课程加权 | 栈内已验证 | 官方 32k episodes + 阶段标注管线 | 分段器→词表聚类→人工校 1k 段→课程训练 | 词表粒度选择 |
| C2 | 对抗增强泛化样本 | 保留→转产（更新） | 干扰/未见物品轴尾部覆盖 | 成熟 | 渲染+域随机化 | 产 IMD 事件语料、GVP 失败段、SDP 双目对 | 仿真-真实缝隙 |
| C3 | 分层实时保障 HRT | 保留（重锚完成） | API≈30 Hz 口径 | 已验证 | — | — | 网络抖动 |
| C4 | FSTAR 分解-探试-门控 | 保留（输入域+SDP） | sim2real 适配骨架 | 已验证 | — | 深度通道+深度不确定度进 DRO 椭圆 | 结构外域差 |
| C5 | DRO 门控 | 保留 | 集合信任防高置信错误适配 | 已验证 | — | 覆盖 ŵ 与深度双输入 | 椭圆覆盖 |
| C6 | 信任阶梯 | 保留 | 分级授权 | 已验证 | — | 与事件总线对接升降级 | 误升级 |
| C7 | 移动即辨识 + 探试调度 | 已搬家关闭 | 已并入 C10 | — | — | — | — |
| C8 | KFR 力觉重构 | 保留 | 第 6 轮押注继续；e1 证据供 GVP | 高 | 本地 G1-Dex1 + F/T 台 | 见第 6 轮 F1 | 校准传递性 |
| C9 | SRS 自主恢复状态机 | **深化（升格事件总线中枢）** | KFR/GVP/SDP 异常统一为 Event；重试库=运动动作⊕语义后缀对 | 高 | C2 数据 | 见算法 14/F7 | 误检死循环 |
| C10 | RAP 重定位即探试 | **简化** | KFR 已在线辨识，Δlogdet F 降为监控项；调度回归任务收益+风险 | 中 | IK/可达性模型 | Score 去辨识项 | 规则限制待核实（F10） |
| C11 | SDP 立体深度先验 | **新增** | F2 rectified 双目；榜单主流单目 VLA（F5）无深度——接近期信息差 | 高（CUDA SGBM 现成） | 4 相机 API（双目在 obs 内）+ 下采 240×320 | 见算法 F5 | 在线标定未知；基线短 |
| C12 | GVP 抓取验证前缀 + GPC 课程 | **新增** | F9 第一漏斗；F3 trigger/squeeze 双语义提示免费监督；纯 VLA 把抓取当隐式子问题 | 高（标签自动挖掘） | 32k episodes 回放标注 + 本地 F/T 校验集 | 见算法 F6 | 标签系统性偏差（§6） |
| C13 | IMD 内部多轮对话 | **新增** | F1 静态语言 → 对话内化；事件触发子目标后缀注入；Inner Monologue 的自重构反馈版 | 中（需训练期后缀增强） | C2 事件语料；VLA 骨干文本头或 3B LLM | 见算法 F7 | 后缀 OOD/敏感度不足 |

## 1. 算法伪代码

### 算法 14：STAGE 部署主循环（FORGE 算法 13 的增量视图，≈30 Hz）

```
输入：FORGE 全栈（VLA_θ, KFR, SRS, RAP, HRT, DRO, 信任阶梯）+ STAGE 增量
     （事件总线 B、SDP F5、GVP F6、IMD F7）、T_free=8、阈值 {τ_g, τ_cal, ε_c}
输出：每步 action chunk {action.*_arm 或 *_ee, action.*_gripper, action.pivot}

 1: reset(): 清空缓冲（继承 13）；GVP 缓存清零；
    IMD 状态 s_0 = {L:=obs.language（只读原句）, U:=parse(L)→技能词表子目标栈, E:=∅}；u_next:=ε
 2-4: 缓冲更新 + KFR(q,q̇,q_c,o) → (ŵ, s_grip, p^c)                    // 继承 13
 4b: chunk 交界或每 ⌈f_api/10⌉ 步：depth ← SDP(head_L, head_R)        // 算法 F5
     平面自检失败 → depth:=None 且 B.publish(Event(depth_degraded))
 5-9: Ξ 在线辨识、外力分类、push 让步、SRS、HRT                        // 继承 13；SRS 输入新增 p_grip 与 depth 质量
10b: if phase ∈ {approach, close}: p_grip ← GVP(I_wrist, q, s_grip, z*)  // 算法 F6；transfer 相位跳过
11-12: T_a ← AdaptiveChunk(p^c, phase)；chunk ← VLA_θ(I, 状态, L ⊕ sep ⊕ u_next; z_f, depth_token)
12b: 事件汇总 → B.publish：
     grasp_fail(p_grip<τ_g 持续 k 帧) / push·slip(KFR) / subgoal_done(阶段分段器) / depth_degraded
12c: if B 有新事件 e：IMD 异步改写 u_next ← F7(s, e)（主循环不等待，下一 chunk 生效）；
     SRS 同步选「运动恢复动作 ⊕ 语义恢复后缀」对
13-15: SRS/RAP 覆写、q_c 展开、返回 chunk（含 meta.token）              // 继承 13
```

### 算法 F5：SDP 立体深度先验（接近期远场几何）

```
 1: I_L, I_R ← 头双目 RGB 下采 240×320（INTER_AREA）
 2: d ← CUDA_SGBM(I_L, I_R)（SAD 窗 5，亚像素插值；或 RAFT-Stereo arXiv:2210.04478 蒸馏小网络）
 3: z(x,y) ← f·b/(d+ε)（f,b 在线标定值，初始化自本地同构台）
 4: P ← RANSAC 拟合桌面平面；median|res| > τ_cal → 返回 None（降级单目）+ Event(depth_degraded)
 5: z* ← 腕相机 ROI 投影深度图的 25% 分位（去离群）；输出 z 稀疏 token（ROI 8×8 分位网格）+ z*
 6: 消费方：VLA（FiLM/前缀注入）、GVP（z* 输入）、RAP（IK 余量评估）
```

### 算法 F6：GVP 抓取验证前缀（离线标注 + 在线验证）

```
离线（一次性，全 32k episodes 回放）：
 A1: 分段：夹爪开合事件 + EE 速度拐点 + s_grip 拐点 → 阶段序列（reach/close/lift/transfer/place/…）
 A2: 抓取段末标签：e1 夹持签名带内稳定 ∧ e2 Δz_EE>δ 后保持 ∧ e3 腕相机目标面积变化>ρ
     ≥2 证据一致 → y=1，否则 y=0；按物体类别分桶统计 ε_i
 A3: 500 段人工抽检校准 ε_i 与阈值 {δ, ρ}；本地 F/T 台真值集季度复核
在线：
 B1: p_grip ← Head([I_wrist 224², q, s_grip, z*, 任务嵌入])（≤5M，可蒸馏自 20M 教师头）
 B2: p_grip < τ_g 持续 k 帧 → Event(grasp_fail, payload=失败签名∈{空夹, 滑落, 偏抓})
 B3: 训练：抓取段上采样 λ=2；损失 = 对称CE + label smoothing 0.1；集成 3 头分歧度作不确定度 u_g
     u_g > τ_u → p_grip 只记录不触发（低置信防误检）
```

### 算法 F7：IMD 内部多轮对话（事件触发 + 受约束解码 + 查表兜底）

```
状态：s = {L（原句，只读）, U（子目标栈，V_s 短语）, E（事件日志，≤10）}
 1: 订阅总线：{grasp_fail, push, slip, subgoal_done, depth_degraded}
 2: 事件 e 到达 → 异步线程：
    a) u' ← LLM_constrained(s)（系统提示=任务模板；输出空间=V_s∪R_s；beam≤4；超时 200 ms）
       失败/超时 → u' ← LOOKUP[e.type, 当前阶段]（查表覆盖全部事件类型，100% 兜底）
    b) 校验：u'∈V_s∪R_s ∧ |E|<10 ∧ 距上次改写 ≥ Δt_min → U 压栈/替换；E.append(e,u')
    c) 原子写 u_next（单写者；主循环 chunk 边界读取，无竞态）
 3: VLA 语言条件 = L ⊕ sep ⊕ u_next（后缀注入，原句永在——任务指代不被破坏）
 4: 训练期配套（必须）：同轨迹随机后缀增强 {子目标短语 / ε / 干扰短语} → 保证 L⊕u 分布内；
    消融预检：VLA 对后缀敏感度不足 → IMD 降级为 SRS 语义日志 + 查表动作对，不硬注入
```

## 2. 接口工程与延迟预算（零加性论证）

| 组件 | 策略 | 同步延迟 | 依据/合规 |
|---|---|---|---|
| SDP | 10 Hz 节流（每 chunk ≤1 次）+ chunk 交界执行 | 2–4 ms（CUDA SGBM@240×320，待实测） | README §6：延迟平稳；节流防方差 |
| GVP 头 | 仅 approach/close 相位 | <1 ms（≤5M 前向） | 蒸馏保精度 |
| IMD | 事件触发 + 异步线程（利用两次调用间网络等待）+ 预取 | ≈0 ms（读缓存） | 单写者原子缓存 |
| KFR/SRS/RAP/HRT | 继承第 6 轮 | <0.5 ms | 算法 13 |
| 总计 | — | **<5 ms ≪ VLA 推理（数十 ms）** | 命题 77；KS 检验 p>0.05 |

部署口径继承 README §5：N=3 连续端口 8765–8767，共享后端 + 连续批处理，状态按端口严格隔离（IMD/GVP/SDP 状态全部入端口隔离的状态对象）。

## 3. 正确性论证（命题 74–77）

**命题 74（短基线立体深度近场误差界）**：z = fb/d ⇒ σ_z = z²σ_d/(fb) + 校准项。取 f≈320 px（240×320，FOV≈90° 量级）、b≈8 cm（G1 头双目基线，**待实测**）、SGBM 亚像素 σ_d≈0.2 px：z=0.5 m → σ_z≈2 mm；z=0.8 m → σ_z≈5 mm。桌面工作距（0.4–0.9 m）内满足抓取预定位（夹爪开口 cm 级）。桌面平面 RANSAC 残差中位数 > τ_cal 即判标定失效，降级单目——深度只作先验/门控不作唯一信号，误差被上界吸收；深度不确定度并入 DRO 椭圆（C4/C5 扩展）。

**命题 75（GVP 三重证据标签噪声界）**：证据按物体类别分桶后每证据误标 ε_i ≤ 0.15（人工抽检校准），两票一致标签下 η ≤ 3ε²(1−ε)+ε³ ≈ 7%；对称 CE + LS(0.1) 对 η≤10% 噪声鲁棒（常规配置）；集成 3 头分歧度 u_g 作不确定度，低置信不触发重试，误检代价被 SRS 重试上限兜底（第 6 轮 F3）。

**命题 76（IMD 有界语义漂移）**：受约束解码 u ∈ V_s∪R_s（|·|≈64，训练分布内短语）；后缀注入不改原句 ⇒ 条件嵌入在原句邻域内，KL(π(·|L) ‖ π(·|L⊕u)) ≤ L_g·d_emb(u,∅) 有界；E_max=10 事件/回合 + Δt_min 间隔 ⇒ 漂移次数有限且逐事件写入 epi 日志可审计；查表兜底覆盖 100% 事件类型 ⇒ LLM 故障不阻断。

**命题 77（延迟零加性）**：同步路径新增 = SDP（2–4 ms，10 Hz 节流摊销 <0.5 ms/步）+ GVP（<1 ms，相位门控）+ 总线/查表（<0.1 ms）< 2 ms/步均值；IMD 异步不占主循环。延迟分布 vs B0 做 KS 检验（H10）。信誉审计口径（README §6）：无不稳定行为、无异常动作模式。

## 4. 实验设计（锚定官方基准）

**平台/数据**：继承第 6 轮——本地同构 G1-Dex1 + F/T 标定夹具 + Isaac/MuJoCo；官方 32 任务集（32k episodes，LeRobot v3.0，30 fps）。

**基线**：B0 = UnifoLM-VLA-0 官方权重微调（榜单主流代理）；B1 = WMA-0 微调；B2 = 第 5 轮全栈；B3 = B2+FORGE；B7a = B3+SDP；B7b = B3+GVP；B7c = B3+IMD（查表）；B7d = B3+IMD（LLM）；B7 = B3+STAGE 完整；B8 = B7 去立体（单目降级）；B9 = B7 GVP 标签去 KFR 证据（纯视觉两票）；B10 = B7 去后缀增强（检验命题 76 前提）。

**预注册假设**：
- H7：未见物品轴 B7 ≥ B0 + 10 pt（SDP 主兑现）；
- H8：抓取开局任务前 3 得分点通过率 B7 ≥ B3 + 15%（GVP 主兑现；步骤分直接口径）；
- H9：干扰后复归成功率 B7c ≥ B3 + 8 pt（IMD 叠加 FORGE H2 之上的增量）；
- H10：每步延迟分布 vs B0 KS 检验 p>0.05（零加性验证）；
- H11：GVP 滑落/空夹二分类 AUC ≥ 0.88、触发重试的误报率 ≤ 8%；
- H12：IMD 后缀敏感度预检：去后缀增强（B10）使 H9 增量损失 ≥ 一半（验证训练期增强必要性）。

**消融**：SDP 分辨率（240/160）与 SGBM vs 蒸馏网络；GVP 头大小（1M/5M/20M）与三证据各自去留；IMD E_max、V_s 规模、查表 vs LLM；技能词表粒度（8/16 原语）对 C1 课程的影响。

## 5. 风险表（含监控指标）

| 风险 | 触发条件 | 监控 | 缓解 |
|---|---|---|---|
| SDP 在线标定漂移/基线未知 | 评测机双目质量差、f/b 实测偏离 | 每回合平面自检残差中位数 | RANSAC 自检 + τ_cal 门控降级单目；深度只作先验 |
| GVP 标签系统性偏差 | 变形/透明/小物类别 ε_i 超标 | 分桶 ε_i、500 段抽检、集成 u_g 分布 | 类别分桶校准 + 低置信只记录不触发 + 本地 F/T 真值复核 |
| IMD 后缀 OOD / 敏感度不足 | B10 消融增量消失 | 后缀前后动作分布 KL、事件复归率 | 训练期后缀增强；降级为语义日志+查表动作对 |
| 异步竞态 | IMD 写 vs 主循环读 | 缓存版本号 | 单写者原子缓存、chunk 边界读取 |
| 延迟方差超标 | SDP/GVP 触发密集 | 每步延迟均值/方差（README §6 口径） | 节流+蒸馏+相位门控；KS 检验 |
| 事件风暴（SRS×IMD 连锁） | 干扰密集场景 | 事件率、重试次数分布 | E_max=10、Δt_min、重试上限继承 |
| （继承）KFR 校准传递 / SRS 误检 / pivot 规则限制 | 同第 6 轮 | 同第 6 轮 | 缓解链同第 6 轮 |

## 6. 当前最大风险

**GVP 免费标签的可信度：三重代理证据（夹持签名/EE 上升/腕相机目标消失）在变形物、透明物、小物上系统性失效——偏差直接进入验证头，而评测机无任何真值可供察觉，验证头可能「高置信地错」，错误触发重试反而损耗步骤分。缓解链（类别分桶校准 ε_i → 集成分歧度不确定度 → 低置信只记录不触发 → 本地 F/T 真值校验集季度复核）把第 6 轮「KFR 校准传递性」的洋葱再剥一层：这一次的风险不在传感器缺失，而在「免费午餐的成色」。**
<!-- ARTIFACT:END -->