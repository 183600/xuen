<!-- IDEA:START -->
**灵感词**：能耗优化、碰撞检测、产学研合作

**继承关系**：状态文件实际已推进至第 2 轮（灵感词：排行榜/仿真到现实，IP-U-01~11；用户消息中粘贴的第 1 轮快照已被覆盖）。本轮为第 3 轮，不推倒重来，做四处结构性调整：

1. **IP-U-07 重新定位为「子目标进度判别器」**：本轮核实 `observation.language` 是标量且全程不变（F14）——策略必须自行推断「现在进行到哪个得分点」，第 1 轮把它当自评估器、第 2 轮降为观测模型，本轮因这条接口事实价值回升（仍列 P2，因为依赖 SSM）。
2. **IP-U-04 从 P2 升 P1**：它的 alert 通道不再只服务「chunk 中断」，同时成为 IP-U-12「内容级防御」的风险信号 ρ。
3. **IP-U-05 收缩**：v2 提交已把 JPEG 编码与 resize 放在评测端（F20），该模块重心退回「p95 延迟稳定 + N 端口共享后端」。
4. **IP-U-09 数字孪生升级为公共底座**：官方 unitree_mujoco 开源 g1_29dof.xml + STL meshes（BSD-3，F19），使孪生同时服务三件事——L2 反事实评测（第 2 轮）、IP-U-13 的碰撞标签发生器、IP-U-15 的预演引擎。三个新灵感词共享同一底座，是本届最重要的结构决定。

**直觉与动机**：

1. **「能耗优化」→ 规则里没有能耗分，但能耗在本赛题可以翻译成三个真正的稀缺资源。** 检索确认榜单只按平均成功率与步骤分综合排序（F1/F12），无任何能耗/功率计分项。但只要换三个翻译口径，它就重新变成一等优化目标：

   - **(a) episode 暴露时间**：PlugCharger 463,451 帧/1022 episodes ≈ **453 个控制步/episode（30fps ≈ 15.1s）**（F17）。human 干扰变体会撤销已完成得分点（F3），所以期望损失 ≈ Σ_k S_k·p_k·λ·T_k（§2.1 推导）——**缩短 episode 在线性区内就是线性买分**，把 episode 压 20%≈期望损失降 20%。
   - **(b) 推理算力**：forwards/episode = 453/T_a；T_a 在握手时声明且 episode 内不可变（F15），但「档位预选 × 模型尺寸」直接决定单卡能否承接 N 台机器人的整场评测（§2.2 算力账）。
   - **(c) 本体能量与安全**：G1 35kg、膝扭矩 90/120N·m、续航约 2h（F18），平滑短轨迹同时是电池友好与低碰撞风险。

   三者共同收敛为一条训练目标：**步效塑形（更快完成、更平滑动作）**——它在本赛题里一份投资换来「抗干扰 + 低算力 + 低风险」三份收益，这是常规 SFT 目标（纯模仿）完全不给的。

2. **「碰撞检测」→ 评测观测里没有任何力/力矩/触觉，而 G1 是 29-DoF 全身 + 0.45m 臂展的桌面机。** 本轮逐一核对评测观测目录：4×RGB、双臂 7、EE 位姿 6、夹爪 1、下体 15、语言，**无扭矩、无力、无触觉**（F14）；数据集 action 侧同样没有 effort 键。两个硬结论：(a) 碰撞检测只能走**运动学（URDF/FK）+ 视觉语义 + 仿真**路线（好在 g1_29dof.xml 开源，F19）；(b) 朴素避障会把 PlugCharger/ZipUp/FoldTowel 这类**得分步骤本身就是有意接触**的任务打残——护栏必须**意图感知**：只防自碰撞、台沿碰撞、人体接触，放行当前子目标白名单内的接触。学术界的 CBF/cuRobo 安全层早已成熟，但 UniBot 的 VLA 提交普遍没有安全层；而 35kg 机器人在桌沿自碰撞=机器人损伤=退出比赛的物理 DNF，护栏同时是参赛资格保险。第 2 轮的孪生在这里第二次变现：**用 MuJooco 回放 32K 演示自动生成碰撞标签**，这是纯真机数据给不了的监督信号。

3. **「产学研合作」→ 本轮核实出一条完整、license 干净、与官方数据同管线的开源资产链（F19）。** openpi（π0/π0-FAST/π0.5 预训练权重，Apache-2.0）、DROID 的 LeRobot 版镜像（IPEC-COMMUNITY/droid_lerobot，Apache-2.0，与官方 LeRobot v3.0 数据同管线，且含大量插拔/整理先验）、MimicGen（利用 32 任务天然的得分点切分做仿真数据增广）、unitree_mujoco 的 g1_29dof.xml + meshes（BSD-3）、cuRobo（Apache-2.0，带碰撞约束的运动生成）、Isaac-GR00T N1.7 / OpenVLA-OFT / RDT-1B（备选 backbone）。「学」提供先验、工具与评测纪律（第 2 轮的贝叶斯方法论），「产」（宇树）提供真机、数据与孪生底座。方法论核心一句话：**把学术时间换成真机配额**——预训练、数据增广、孪生预演、护栏全部离线完成，真机只做最终适配与定向失败挖掘。

**关键洞见**：三个词在本赛题里不是三件事，而是同一件事的三个面：**评测 episode 的「时间」与「物理安全」是比 GPU 更硬的约束**。453 步的暴露窗口决定干扰翻盘概率（能耗词），0.45m 臂展的全身决定撞机/撞人风险（碰撞词），而把这两个约束同时工程化的唯一便宜路径是开源生态（产学词）。因此本轮把「时间-安全-生态」写进策略骨架（Policy_Step v3：步效塑形 + 内容级防御 + 意图护栏 + 孪生预演），而不是当作赛后补救；第 2 轮的「多保真排行榜爬山」则继续作为这些模块的验收仪器。

**本轮最大风险**：①**T_a 握手后固定**（F15，example_env.py:164 强制形状），「自适应 chunk 调度」违规——必须降级为「档位预选 + 内容级防御」；若生产评测器还按 §6 量化「动作统计规律性」（重复帧保持/急停会被视为异常），内容级防御也要重设计，这是本轮最大的未验证接口假设；②碰撞护栏误报直接伤害接触密集任务，误报率必须卡死 <2%（E13 门）；③DROID/π0 的 Franka/ALOHA 域 → G1+Dex1 的域差与适配算力可能超预期，生态杠杆要先做小规模消融再all-in。

**一句话押注**：押 **IP-U-14（生态杠杆）+ IP-U-13（意图感知护栏）**：前者用 openpi/DROID/MimicGen/官方 g1_29dof 孪生把分数上限一次性抬起，后者守住把分数拿到手的物理资格——F19 这条现成资产链正是让这两件事在本轮首次变得便宜的原因。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 3 轮（灵感：能耗优化 / 碰撞检测 / 产学研合作）

> 轮次说明：状态文件上一轮为第 2 轮（灵感词：排行榜/仿真到现实，IP-U-01~11）。本轮在其上「深化+修剪」，不推倒重来。

## 0. 本轮核查更新（新增 F12~F21，均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F12 | 官网经 webfetch 出口可读：**排行榜与 runs 正文仍为「即将发布 / Coming Soon」**；榜单列 = 排名 / 模型·用户 / 平均成功率 / 步骤分 / 详情；runs 列 = 模型·用户 / 任务 / 成功率 / 步骤分 / 详情，且「**点击详情查看完整评测视频**」。curl 直连仍被 EdgeOne 拦截（567），第 2 轮 F8 的「不可读」在 webfetch 出口下解除，但「无成绩」结论不变 | [leaderboard](https://unibot.unitree.com/leaderboard.html) / [runs](https://unibot.unitree.com/runs.html) |
| F13 | 提交流程官方化且闭环：邮件申请注册 → 我的主页「提交模型」登记 →「提交测试」预约评测时段 → 本地部署为 observation→action API → **时段到达后评测系统自动连接模型服务，在真机完成测试** → 成功率与步骤分自动计算、「实时反映到排行榜」。详细规则仍只在「参赛手册」（飞书，注册后可见） | [challenges.html](https://unibot.unitree.com/challenges.html) |
| F14 | 评测观测目录确认：4×RGB(480×640×3)、left/right_arm[7]、left/right_ee_pose_gripper_base[6]、left/right_gripper[1]、lower_body[15]、language(str)。**无关节扭矩 / 外力 / 触觉**。`observation.language` 为标量、**全程不变**、偏移必须恰为 [0]；`obs_delta_indices` 同时决定「传哪些键 + 各键叠帧」；`image_resize` 由评测端发送前缩放 | [README.zh §1~§2](https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md) / [example_env.py:14-27](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py) |
| F15 | **action_chunk_size 在握手 metadata 声明，episode 内不可变**：example_env.py:164 强制 `action[k].shape == (metadata.action_chunk_size, *spec)`，不匹配即 ACTION REJECTED。joint/ee 互斥；`action.pivot[7]` 与双臂夹爪为共用键；token 握手 + 每步双重校验 | [example_env.py:150-168](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py) / README §3 |
| F16 | 数据集 `meta/info.json` **公开完整 camera_params**：head_stereo 已校正双目（左右内参/畸变/R/T，`rectified: true`），wrist_left/right 彩色内参 + 畸变（含 ir 外参）。第 1 轮「数据集域双目免标定」假设坐实；第 2 轮担心的评测域标定仍是开放问题（F14 不含任何标定字段） | [G1_Dex1_PlugCharger meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/blob/main/meta/info.json) |
| F17 | 规模定量：PlugCharger = 1022 episodes / 463,451 帧 / 30fps ⇒ **≈453 控制步·episode⁻¹（15.1s）**；i.e. 一次 episode ≈450 次 get_action（T_a=1 时）。这是「chunk 算力账」与「暴露时间模型」的共同基数 | 同 F16 |
| F18 | G1 官方参数：35kg（含电池）、1320×450×200mm、臂展 ≈0.45m、臂负载 2(G1)/3(G1-EDU) kg、膝扭矩 90/120 N·m、总 DoF 23~43（单臂 5+可选 2 腕、腰 1+可选 2）、13 串 9000mAh、**续航约 2h**、双编码器；官方安全提示要求人与机器人保持足够距离 | [unitree.com/g1](https://www.unitree.com/g1) |
| F19 | 开源资产链（license 均可用）：[unitree_mujoco](https://github.com/unitreerobotics/unitree_mujoco)（BSD-3，含 **g1_23dof.xml / g1_29dof.xml + STL meshes**）、[Mujoco Menagerie unitree_g1](https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1)、[openpi](https://github.com/Physical-Intelligence/openpi)（Apache-2.0，π0/π0-FAST/π0.5 预训练权重）、[droid_lerobot](https://huggingface.co/datasets/IPEC-COMMUNITY/droid_lerobot)（Apache-2.0，LeRobot 版 DROID）、[MimicGen](https://github.com/NVlabs/mimicgen)、[cuRobo](https://github.com/NVlabs/curobo)（Apache-2.0）、[Isaac-GR00T N1.7](https://github.com/NVIDIA/Isaac-GR00T)（Apache-2.0）、[OpenVLA-OFT](https://github.com/moojink/openvla-oft)（MIT）、[RDT-1B](https://github.com/thu-ml/RoboticsDiffusionTransformer)（MIT）、[IsaacLab](https://github.com/isaac-sim/IsaacLab)。HF 集合确认仍为 32 个 G1_Dex1_* 数据集 | GitHub/HF API（各仓库元数据） |
| F20 | 提交仓库 v2（2026-08-21）已把「图像 JPEG 序列化 + 测试端 resize + 跳帧堆叠」纳入链路（web_policy.py 对 uint8 图像走 JPEG 编解码）——带宽问题已被模板部分解决，剩余瓶颈是解码延迟与 N 端口并发 | [unibot_submission](https://github.com/unitreerobotics/unibot_submission) commits/web_policy.py |
| F21 | arXiv 无 UniBot 相关论文；Bing/DDG/百度本轮检索不可用或无有效结果（中文检索词被改写为无关内容）。外部二手分析缺失，一切以一手页面为准 | arXiv API / 检索尝试记录 |

**上一轮结论的存废**：F6/F8/F10/F11 继续有效；F9 补充——数据集侧双目标定已公开（F16），但评测侧仍无标定信息，IP-U-02 的「深度来源三选一」维持。

## 1. 三个灵感词 → 赛题内可优化对象（先翻译，再创新）

| 灵感词 | 规则侧事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 能耗优化 | 无能耗/功率计分项（F1/F12） | (a) episode 暴露时间 = 453 步 × Δt（F17）；(b) forwards/episode = 453/T_a（F15/F17）；(c) 本体能量/安全（F18） | IP-U-12：步效塑形 + 档位预选 + 内容级防御 |
| 碰撞检测 | 无力/力矩/触觉观测（F14）；29-DoF 全身（F18） | 只能运动学+语义+仿真；且「有意接触」是得分步骤本身 | IP-U-13：意图感知护栏（白名单机制） |
| 产学研合作 | 官方数据窄分布（F11） | 现成开源资产链（F19）覆盖 backbone/共训数据/仿真资产/碰撞求解 | IP-U-14：生态杠杆（门级实验）；IP-U-15 复用其底座 |

**诚实的边界**：能耗不是计分项，因此 IP-U-12 无法直接「刷能耗分」；它的全部价值必须经过 §2.1/§2.2 的传导路径（暴露时间→抗干扰、算力→可承接性）兑现。若下轮从手册核实出干扰事件率 λ≈0（human 变体实际不撤销得分点），IP-U-12 的收益预期需下调到只剩算力维度。

## 2. 三条定量推导（本轮的「物理」）

### 2.1 暴露时间 × 人为干扰 = 期望步分损失

设第 k 个得分点分值 S_k，在其完成后、episode 结束前被 human 撤销的概率模型为：干扰到达率 λ（次/秒），每次以 p_k 撤销该点。撤销只可能发生在「第 k 点完成后」的窗口 T_k = (N_step − n_k)·Δt 内：

```text
E[loss] ≈ Σ_k S_k · p_k · (1 − e^{−λ·T_k}) ≈ Σ_k S_k · p_k · λ · T_k   (λT_k ≪ 1)
```

⇒ **期望损失对 episode 总步数 N_step 近似线性**。把 453 步压到 360 步（−20%）≈期望损失 −20%；把得分点完成时刻提前（先拿 50 分再慢慢收尾 vs 慢慢起步）差别极大：先完成的点暴露窗口更长，所以**得分点顺序本身也是风险决策**（「先易后难」在 human 变体里是风控最优，而非仅仅是学习最优）。这是 IP-U-12 训练权重与「进度判别器」（IP-U-07）提供子目标顺序信息的直接依据。

### 2.2 chunk 档位 × 模型尺寸 = 整场评测的算力账

```text
forwards/episode      = ceil(N_step / T_a) = ceil(453 / T_a)
全场 get_action 次数   = N_robots × 32 任务 × episodes/task × forwards/episode
单卡承接条件          = 全场次数 × 单次前向 ≤ 时段预算，且 p95(时延) < 控制周期(≈33ms@30Hz)
```

| T_a | forwards/ep | 相对算力 | 反应性 | 适用 |
|---:|---:|---:|---|---|
| 1 | 453 | 100% | 最高 | 小模型(≤1B)+Isolated chunk 防呆 |
| 4 | 114 | 25% | 高 | 默认档（建议） |
| 8 | 57 | 13% | 中 | 大模型/带宽紧张时 |
| 16 | 29 | 6% | 低 | 仅在 detect-to-be-static 场景（human 变体禁用） |

**T_a 握手后固定（F15）** ⇒ 该表是「提交前一次性决策」，组合 IP-U-08 的延迟日志在下次提交时修订；human 变体占比 30/32（F3）是反对大 T_a 的主要理由。

### 2.3 碰撞面的可达性分析（为什么护栏必须存在）

由 F18：臂展 0.45m + 夹爪 ≈0.1m ⇒ 末端可达半径 ≈0.55m；站立高 132cm，桌面典型高 0.75m；下身 15 DoF（12 腿 + 3 腰）+ 双臂 7×2 = 29 DoF（与 g1_29dof.xml 一致，F19）。腰前探+深前探姿态下：

- **自碰撞对**：肘-躯干、腕-头部/立体相机、腕-对侧腕（双手协调任务）、臂-腿（坐下/蹲伏取物）；
- **环境碰撞**：杯架/书架/台沿（hang_the_cup、organize_bookshelf 等高处任务天然逼近边界）；
- **人体**：human 变体有人在场，官方安全提示要求保持距离（F18）。

且**无力觉**（F14）⇒ 发生自碰撞时机器人不会「喊疼」，只会损坏或被评测端记录到异常动作统计（§6）。护栏是唯一在 0.5cm 精度上可辩护的安全机制。

## 3. 创新点清单 v3（继承第 2 轮 IP-U-01~11；新增 IP-U-12~15；本轮无整项裁撤，但重定位 1 项、升级 1 项、收缩 1 项）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备/低优先。

| 编号 | 名称 | 优先级 | v3 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | 加 T_a 固定约束与暴露时间目标 |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 数据集域双目标定公开（F16）；新增 contact/human 槽位类型 |
| IP-U-03 | 失败挖掘 + 语言改写数据引擎 | P0 | runs 页官方确认含完整评测视频（F12）→ 链路成立 |
| IP-U-04 | SSM 驱动干扰检测与 chunk 中断 | **P1↑** | alert 通道同时喂 IP-U-12 的风险信号 ρ |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | JPEG/resize 已由模板端侧完成（F20），重心= p95 + N 端口共享 |
| IP-U-06 | VLA + 位姿伺服抓取兜底 | P2 | 兜底改走 cuRobo/关节模式，与 IP-U-13 共享运动学 |
| IP-U-07 | 步分自评估器 | P2 | **重定位**：language 全程不变（F14）⇒ 子目标进度判别器，服务 §2.1 与 IP-U-15 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 日志 schema 加 latency/T_a/算力字段 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | **升级为公共底座**：官方 g1_29dof.xml（F19）使启动成本大降 |
| IP-U-10 | sim-to-real 排序风险控制与提交策略 | P1 | 不变（验收仪器） |
| IP-U-11 | 任务级 sim-to-real gap 预测器 | P2 | 不变 |
| **IP-U-12** | **★ 暴露时间最小化 + 算力预算内的步效塑形** | P1 | 新增（能耗优化） |
| **IP-U-13** | **★ 意图感知碰撞护栏** | P1 | 新增（碰撞检测） |
| **IP-U-14** | **★ 产学研生态杠杆（backbone/共训/增广/官方孪生）** | **P0（门）** | 新增（产学研合作） |
| **IP-U-15** | **★ 孪生内预演：可行性过滤 + 价值重排** | P2 | 新增（三词交叉） |

### IP-U-01 MVP 步分套利与任务分层（保留，P0）

- **动机**：公开得分点表 + 综合排序 → 步骤分地板；先上榜收集真实漏斗。第 2 轮的 α-鲁棒判据保留。
- **v3 修订**：MVP 的元数据一次性决策加入 §2.2 的 T_a 表（默认 T_a=4）；训练目标加入 §2.1 的暴露时间项（见 IP-U-12）；MVP 同时是 IP-U-14 生态微调的对照组。
- **风险**：不变（α 未知 + 榜单未上线；MVP 不浪费，因为它同时是成功率基线与生态消融基线）。

### IP-U-02 桌面语义槽位地图 SSM（修订，P1）

- **动机**：五轴泛化=像素分布漂移；槽位中间表示对背景/位置/干扰物天然不变。
- **v3 修订**：①深度来源——数据集域已校正双目标定已公开（F16），离线训练/标定阶段可直接用；评测域仍按第 2 轮三选一（在线自标定/单目/腕部优先）；②槽位类型扩展为 `object / subgoal_target / contact（接触状态: open-closed-grasped） / human（人体存在与接近度）`——后两者是 IP-U-13 白名单与 IP-U-04 检测的输入。
- **风险**：透明/细长物体；门控融合退化回端到端。

### IP-U-03 失败挖掘 + 语言改写数据引擎（保留，P0）

- **动机**：评测刻意偏离训练分布；官方数据只有成功轨迹与固定话术。
- **v3 修订**：runs 页确认「每次运行含完整评测视频」（F12）⇒ 失败挖掘链路官方背书成立；新增第三个样本源：孪生反事实失败（须经 IP-U-10 的有效性验证）。语言增广仍是最便宜杠杆。
- **风险**：评测配额有限；语言变体须与评测指令分布对齐（开放问题 3）。

### IP-U-04 SSM 驱动干扰检测与 chunk 中断（P2→P1）

- **动机**：human 变体含 mid-episode 移动与撤销（F3）；T_a 开环执行对干扰钝感。
- **v3 修订（关键）**：T_a 固定后「中断 chunk」不可直行，改为**风险信号 ρ_t 服务两级防御**：①内容级——高风险时输出保守增量 chunk（低速率、尾帧预减速、目标姿态回正）；②元级——把连续高风险 episode 记入 IP-U-08 日志，驱动下次提交的 T_a 降档。检测条件与第 2 轮一致（槽位位移>阈值持续 W 帧 ∨ 已完成子目标被撤销 ∨ 人手分割∩目标槽位变化）。
- **风险**：误触发；§6「动作统计规律性」可能惩罚保守/保持型 chunk（开放问题 4，未验证）。

### IP-U-05 接口/延迟/信用分工程（收缩，P1）

- **动机**：README §6 官方确认每步时延及其波动、动作统计规律性会被记录并可能随成绩展示。
- **v3 修订**：模板 v2 已做 JPEG+resize（F20），本模块退化为：感知端 JPEG 解码耗时、N 端口共享后端并发与 per-port 状态隔离、p50/p95 长稳、§6 合规性自检（无离群动作）。
- **风险**：过度工程挤占模型时间（由 P0 backlog 约束）。

### IP-U-06 VLA + 位姿伺服抓取兜底（保留，P2）

- **v3 修订**：兜底执行器从「自研伺服元语」改为 **cuRobo（F19，Apache-2.0）**的关节模式轨迹生成——它与 IP-U-13 共用运动学与碰撞模型，一份资产两用；路由门控信号加入碰撞护栏裕度（安全裕度低时不信任 VLA 输出）。
- **风险**：不变（标定误差、评审口径）。

### IP-U-07 基于 SSM 的步分自评估器（重定位，P2）

- **动机（v3 重定位）**：`observation.language` 全程不变（F14）⇒ 策略没有外部指令推进器，**必须自行推断「现在在第几个得分点」**。该判别器同时服务：IP-U-12 的得分点顺序风控（§2.1）与 IP-U-15 的子目标价值估计。
- **落地**：从演示轨迹按 score_steps 规则自动切分标签（32 个 info.json 提供得分点文本），训练轻量进度头（输入：SSM tokens + 短历史臂/夹爪状态）。
- **风险**：标签切歧义（如「抓住」与「挂上」的边界帧）→ 人工抽检 32 任务×10 条。

### IP-U-08 排行榜贝叶斯估计与评测预算分配（保留，P0）

- **v3 修订**：日志 schema 增加 latency/p95/T_a/当步算力/护栏拦截标志——这些正是 §6 可能公开的「交互数据」，本地先建同构日志，等于预演官方视角的信用审计。
- 其余（分层贝叶斯、α-鲁棒、冠军-挑战者）不变。

### IP-U-09 可回放数字孪生与多保真评估阶梯（升级为底座，P1）

- **v3 修订**：**官方 g1_29dof.xml + meshes 开源（F19）** ⇒ 「real→sim」从零资产变成「配场景」：桌面/物体资产可从官方 episodes 帧中重建（同场景反复出现），相机用 F16 的 camera_params。三个消费方：L2 反事实评测（第 2 轮）、IP-U-13 的碰撞标签发生器、IP-U-15 的预演引擎。
- **风险**：接触参数可辨识性（30fps）不变；新增 Dex1 夹爪模型需自建（URDF 里 g1_29dof 可能不含 Dex1 mesh——需检查，开放问题 7）。

### IP-U-10 sim-to-real 排序风险控制与提交策略（保留，P1）

- 不变。作为一切孪生结论的验收仪器（τ 止损门、LCB、冠军-挑战者）。

### IP-U-11 任务级 sim-to-real gap 预测器（保留，P2）

- 不变；本轮新增特征候选：物体细长比、透明度、接触步数、任务得分点数、T_a 敏感度。

### IP-U-12 ★ 暴露时间最小化 + 算力预算内的步效塑形（新增，P1）

- **动机**：§2.1/§2.2——暴露时间线性传导为抗干扰买分；T_a×模型尺寸决定整场评测可承接性；规则侧无能耗分（诚实边界见 §1）。
- **与现有方案差异**：常规 SFT 只最小化演示模仿损失；本方案加三项：①**时长加权**（按 episode 完成步数给演示加权，或显式 duration-conditioned 训练）——奖励更短的等价轨迹；②**平滑/能耗正则**（jerk/加速度/关节速度幅度惩罚，作为 G1 电池与关节友好的代理）；③**发布前算力门**（按 §2.2 表定 T_a 与量化档位，p95 延迟 < 控制周期）。
- **技术可行性**：高（训练侧只是 loss 加权；T_a 是一次性 metadata 决策）。真正的风险在「内容级防御」是否被 §6 接受（开放问题 4）。
- **所需资源**：官方 32K、IP-U-04 的 ρ 信号、IP-U-05 的延迟日志。
- **落地步骤**：①统计各任务演示时长分布（N_step）与得分点完成帧位置；②加时长加权+平滑正则重训 MVP；③孪生 L1/L2 注入 λ 验证 §2.1 公式（E14）；④按 §2.2 定 T_a=4 提交，p95 监测。
- **风险**：R-U-16（T_a 固定⇒无自适应）、R-U-21（演示普遍偏慢，时长加权可能学出「跳步」跳过得分点——需得分点进度判别器 IP-U-07 把关，宁慢勿跳）。

### IP-U-13 ★ 意图感知碰撞护栏（新增，P1）

- **动机**：F14 无力觉 + F18 全身参数 + F3 human 在场 + §2.3 可达性分析 ⇒ 自碰撞/台沿/人体风险真实存在，且现有 VLA 提交无安全层；撞坏 35kg 机器人 = 物理 DNF。
- **核心洞见（差异化）**：朴素避障是负分项——PlugCharger/ZipUp/FoldTowel/OpenPillBottle 的得分步骤本身就是接触。护栏必须是**意图感知**的：防「自碰撞、台沿碰撞、人体接触」三类，放行「当前子目标白名单内的物体接触」。白名单由 SSM 的 subgoal_target/contact 槽位提供（IP-U-02），即安全层继承任务语义。
- **与现有方案差异**：学术 CBF/curobo 只做运动学安全、不懂任务意图，也不接 VLA；端到端 VLA 无安全层。本方案 = VLM 语义白名单 × URDF 运动学屏障 × 人体优先级，作为 policy 内部 action filter，**接口完全合规**（仍返回规定形状的 chunk，F15）。
- **技术可行性**：高。上身 FK 由 g1_29dof.xml（F19）给出；胶囊体/凸包近似 SelfPairs + 台沿平面 + 人体（视觉分割近似）→ 距离检查 + cuRobo 式梯度投影，预算 <5ms/chunk 帧全量。**无力觉 ⇒ 接触发生只能事后推断**（指令-实际位姿残差 + 视觉），这是「检测」而非「预感」的边界。
- **标签来源（产学变现）**：在 IP-U-09 孪生里回放 32K 演示（数据集 action 子集）+ 对抗扰动（chunk 末端外推 5~20cm、pivot 过冲），自动生成碰撞/安全标签，训练轻量预筛器，或用规则直接跑 FK。
- **所需资源**：g1_29dof.xml、SSM 白名单、孪生场景、cuRobo（可选）。
- **落地步骤**：①搭 FK+胶囊碰撞检查（先只查上身自碰撞 + 台沿平面）；②SSM 白名单接口（接触物从障碍集移除）；③人体优先级分支（腕/躯干接近人体分割 <0.15m → 减速至 0.05m/s 并停止接近）；④E13 孪生内验证漏报/误报/耗时；⑤与 IP-U-06 兜底共享运动学模块。
- **风险**：R-U-17 误报伤害接触任务（门：对原始演示动作误报 <2%）；URDF-真机误差（胶囊膨胀 1cm 保守化）；人体分割失败⇒过度保守。

### IP-U-14 ★ 产学研生态杠杆（新增，P0 门）

- **动机**：官方 32K 窄分布；F19 资产链让「能力上限」第一次可以外包。四个杠杆，按 ROI 排序：
  - **L1 backbone 迁移**：openpi π0/π0-FAST（预训练 10k+ 小时，Apache-2.0）或 RDT-1B/Isaac-GR00T N1.5~1.7；G1+Dex1（平行夹爪、腕视）与 DROID/ALOHA 几何相似 ⇒ reach-grasp 先验直接抬 11 个 50 分首步（F2）。
  - **L2 跨数据共训**：DROID LeRobot 版（droid_lerobot，Apache-2.0，含插拔/收纳任务先验）与 32K 混合；相似度加权，避免稀释。
  - **L3 仿真数据增广**：MimicGen 的路数与 32 任务天然契合——**info.json 已给出得分点切分**，正好是 MimicGen 的「子任务分割格式」；先选 11 个抓放型任务在孪生里增广，喂 IP-U-03。
  - **L4 仿真/求解底座**：unitree_mujoco g1_29dof.xml + cuRobo ⇒ 同时服务 IP-U-09/13/15/06。
- **与现有方案差异**：一般提交 = 只用官方数据 SFT；本方案把「学术时间」换成「真机配额」：预训练/共训/增广/护栏/预演全部离线，真机只做最终适配与定向挖掘。
- **技术可行性**：中。主要成本在域差适配（相机位形 4 路 vs π0 的腕视+第三人称、动作空间 joint/ee+pivot[15 下体] vs π0 的 7+1）与工程工期。
- **所需资源**：单节点 8×A100 级（LoRA 微调 4090 可启）；DROID 子采样（TB 级）策略；Apache/MIT 优先的合规审查。
- **落地步骤**：①**门实验（2 周）**：同一 MVP 结构下 {32K only, 32K+DROID 子集, 32K+MimicGen 增广} 在留出 split + 语言改写集上比，按泛化轴（unseen/human/rephrase）出结论；②backbone 定型后做接口适配层（obs_delta_indices 对齐、pivot/下体策略固定或单独小头）；③生态模块按 IP-U-09→13→15 顺序接入。
- **风险**：R-U-19 域差/工期/license；先消融再 all-in；π0 对 DROID 的官方管线（openpi examples/droid）可作适配参照。

### IP-U-15 ★ 孪生内预演：可行性过滤 + 价值重排（新增，P2）

- **动机**：评测配额稀缺（第 2 轮中心论点）⇒ 把「试错」搬进孪生：VLA 一次前向出 n=4~8 个候选 chunk，在 MuJooco（g1_29dof + 场景）里做 rollout，按「无碰撞（IP-U-13 的仿真版）/ 子目标进度增益（IP-U-07 的价值头）/ 剩余期望步数（IP-U-12 的能耗项）」重排，输出 argmax。
- **合规边界（重要）**：规则口径是「通才、单模型」。本方案不引入第二个「策略模型」——世界/孪生不生成动作，只**过滤与重排主 head 自己解码出的候选**，整体对外仍是同一 policy 类的同一 get_action。是否被接受列为开放问题 8；若从手册确认口径严格，降级方案 = 关掉重排、只保留可行性过滤（纯安全语义，与 IP-U-13 合并）。
- **与现有方案差异**：VLA 提交普遍单次前向直出；本方案把测试时算力换成样本效率，且完全不增加 episode 内的真机试错。
- **技术可行性**：中。MuJooco 453 步全 episode rollout 贵，但只 rollout 到「下一个子目标完成或 T_plan=40 步」即可；桌面准静态场景实时率 >10×。无纹理碰撞包络先上，视觉保真留给孪生二期。
- **所需资源**：IP-U-09 孪生 + 场景资产 + 进度/价值头。
- **落地步骤**：①碰撞包络场景（无纹理）跑通候选过滤；②接入价值头做重排；③E17：VLA 直出 vs +预演的碰撞类失败率与步分；④若收益为正且合规存疑，冻结为「仅可行性过滤」。
- **风险**：R-U-22 延迟（n×rollout 与 §2.2 预算冲突）——rollout 用粗时间步（5Hz 规划、候选共享前缀）缓解；价值头不准时重排反伤（用 IP-U-10 的 LCB 纪律验收）。

## 4. 算法骨架（Policy_Step v3；★=本轮新增/改写）

```text
Algorithm: SSM_Update_v3（异步 1~5Hz；IP-U-02/04）
Input: I_head_L/R, I_wrist_L/R, s_arm(7,7), lower(15), l_instr, SSM_{t-1}
Output: SSM_t, ρ_t(干扰风险), progress p_t(子目标进度)
1.  D ← Depth(I_head_L/R)                       # 数据集域用 F16 已校正双目；评测域按第 2 轮三选一
2.  M ← OpenVocabSeg(I_head_L/R, I_wrist, l_instr_objects)
3.  for slot k in SSM_{t-1}: p_k ← Track(M,D,s_arm); ε_k ← ||p_k − Pred(k)||   # 位姿一致性自检
4.  new ← Reconcile(M, SSM_{t-1}, l_instr)      # 未见/缺失物品重识别
5.  human ← HumanSeg(I_head_L/R)                # 人体槽位（IP-U-13/04 消费）
6.  SSM_t ← AssignSlots(M, D, new, human, ε_k < τ_pose)
7.  p_t ← ProgressHead(l_instr, SSM_t, hist)    # ★ IP-U-07：language 全程不变 ⇒ 子目标必须自推断
8.  ρ_t ← InterferenceRisk(SSM_t vs SSM_{t-1}, p_t, human)   # ★ IP-U-04：槽位异常∧子目标相关∧人手在场
9.  return SSM_t, ρ_t, p_t

Algorithm: Policy_Step_v3（每个 get_action；T_a 握手时固定，F15）
Input: obs, SSM_t, ρ_t, p_t
Output: 形状 (T_a, ...) 的动作 chunk（joint/ee 二选一，token 每步校验）
1.  s ← FK(lower[15], arms[7,7])                        # g1_29dof.xml 正运动学（F19）
2.  tokens ← SlotTokens(SSM_t, p_t)
3.  if ρ_t < ρ_lo:                                       # 低风险：密集轨迹
4.      z ← VLA(obs.resized, tokens, l_instr)            # 唯一一次前向（IP-U-14 backbone）
5.      cand[1..n] ← VLA.decode(z, n)                    # 同一前向的 n 个解码头候选
6.  else:                                                # ★ 高风险：内容级防御（T_a 不可变，F15）
7.      cand[1] ← VLA(obs.resized, tokens, l_instr, conservative=True)  # 低速率+尾帧预减速
8.      cand[2] ← SafeHold(s, p_t)                       # 近似保持：尾帧回正当前子目标中点
9.      n ← 2
10. for c in 1..n:
11.     feas[c] ← Twin_Rollout(cand[c], SSM_t, horizon ≤ T_plan)   # ★ IP-U-15：MuJooco 预演
12. chunk ← ★CollisionShield(argmax_c FeasFilter(feas[c]) · Value(feas[c], p_t))   # ★ IP-U-13
13. LogStep(latency, T_a, ρ_t, shield_events, action_stats)        # IP-U-05/08：§6 合规自检
14. return chunk                                              # p95 延迟受 §2.2 预算约束（IP-U-12）

Algorithm: ★CollisionShield（<5ms，纯运动学+语义白名单）
Input: chunk(T_a × 29), s0(当前关节), W(非碰撞白名单: 当前子目标接触物体), M_env(桌/架/台沿), human
1.  for τ in 1..T_a:
2.      s_τ ← s0 ⊕ chunk[τ]                              # 关节目标积分/FK
3.      for pair in SelfPairs(s_τ) ∪ M_env:              # 胶囊距离
4.          if d(pair, s_τ) < d_safe ∧ pair ∉ W:         # ★ 白名单放行「有意接触」
5.              chunk ← ProjectToSafe(chunk, τ; ∇d, 步长 ≤0.5cm)   # cuRobo 式投影
6.      if human_dist(wrists/torso, human) < 0.15m:      # ★ 人体最高优先级（F18 安全提示）
7.          chunk ← Brake(chunk, τ, v_max=0.05m/s)
8.  return chunk

Algorithm: ★EnergyProfile（提交前一次性决策；§2.2）
1.  T_a ← 4（默认；human 变体占 30/32 反对大 T_a，F3）
2.  model_size / 量化 ← argmin 前向时延 s.t. p95 < 33ms − margin
3.  image_resize ← 240×320（带宽与 §6 稳定性折中，F20）
4. 若 p95 超预算：降 backbone 规模 或 升 T_a（仅在确认干扰率低时）
```

## 5. 实验设计（E1~E12 继续有效；本轮新增 E13~E18）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E13 碰撞护栏 | IP-U-13 | 孪生（g1_29dof.xml+场景）回放 32 任务演示（数据集 action 子集）+ 对抗扰动（chunk 末端外推 5~20cm、pivot 过冲、人体模块注入） | 漏报率、误报率（对原始演示）、Shield 耗时 | 漏报 <5%；**误报 <2%**；p95 <5ms |
| E14 暴露时间→干扰损失 | IP-U-12 | §2.1 公式的孪生验证：L1/L2 注入 λ，对比 base vs 步效塑形模型 | E[loss] 实测 vs 公式预测；episode 步数 | 公式线性区预测误差 <15%；步数 −≥15% |
| E15 算力/延迟预算 | IP-U-12/05 | grid：backbone 规模 × T_a × resize × N 端口；单卡长稳 | forwards/ep、p50/p95、GPU 利用率、§6 动作统计 | p95 <25ms；单卡承接 N=3 全程 |
| E16 生态杠杆消融 | IP-U-14 | {32K / 32K+DROID子集 / 32K+MimicGen增广} × {MVP / π0-mini 微调}；留出 split + 语言改写集 + unseen 物体集 | 各泛化轴成功率/步分 | 至少一个组合在 unseen+human 轴 +≥10% |
| E17 孪生预演收益 | IP-U-15 | L2 内 VLA 直出 vs +可行性过滤 vs +价值重排 | 碰撞类失败率、步分、决策时延 | 碰撞类失败 −≥50%；时延增量 <10ms |
| E18 进度判别器 | IP-U-07 | 演示轨迹按 score_steps 自动切分标签，训练/评测进度头 | 子目标切换点检测 F1 | F1 >0.85（32 任务×10 条人工抽检） |

## 6. 风险表 v3（R-U-01~15 见第 2 轮，继续有效）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-16 | **T_a 握手后固定（F15）**，「自适应 chunk 调度」违规，只能内容级防御 | 中高 | 档位按 §2.2 预选；内容级防御=低速率+预减速+安全保持；提交前用 IP-U-08 日志复核 p95 |
| R-U-17 | 碰撞护栏误报直接伤害接触密集任务（PlugCharger/ZipUp/FoldTowel） | 中高 | 白名单机制 + 保守膨胀；E13 误报门 <2% 才启用 |
| R-U-18 | 无力觉（F14）：插拔「已插入」只能靠位姿残差/视觉事后推断，接触事件检测滞后 | 中 | 腕相机 + SSM 接触槽位 + 进度判别器；插拔任务以「保持力/深度」替代判定 |
| R-U-19 | 生态资产域差与工期/license 超预期（π0/DROID → G1+Dex1） | 中高 | 先 L1/L2 小规模消融（E16）再 all-in；只用 Apache/MIT；参照 openpi examples/droid 适配管线 |
| R-U-20 | 孪生场景/物体资产重建工作量大（Dex1 夹爪模型可能不在官方 URDF） | 中 | 先用无纹理碰撞包络（可动体积近似）；官方 episodes 同场景帧可做资产来源 |
| R-U-21 | 时长加权训练可能学出「跳步」跳过得分点 | 中 | 进度判别器（IP-U-07）把关；训练时对「未检测到子目标完成就推进」加惩罚 |
| R-U-22 | 预演 n×rollout 与 §2.2 延迟预算冲突；价值头不准时重排反伤 | 中 | 粗时间步规划（5Hz）；候选共享前缀；按 IP-U-10 LCB 纪律验收，不达标则仅留可行性过滤 |
| R-U-23 | §6「动作统计规律性」对保守/保持型 chunk 的量化惩罚未公开 | 中 | 开放问题 4 优先核实；本地日志先建同构指标（IP-U-05/08）自检 |

## 7. 开放问题（下轮验证钩子，按 ROI 排序）

1. **手册正文**：排名公式权重 α、是否按难度加权、规则对「单模型/通才」的界定与 safety/急停条款（注册邮件制；本轮 curl 与 webfetch 均未取到正文）。
2. **生产评测器的 chunk 执行细节**：T_a 是否全程严格固定；「重复帧/保持型 chunk」是否被 §6 惩罚；episode 最大步数与超时规则（影响 453 步假设与 §2.1/2.2）。
3. **控制周期与 episode 长度**：是否 30Hz；每任务评测 episode 数与任务抽样方式（决定 IP-U-08 分辨率与暴露模型）。
4. **评测指令措辞**与训练指令的一致性（原 H4；IP-U-03 语言增广的收益上限）。
5. **human 干扰的执行方式**：真人/脚本；是否计入安全距离规则；安全员/急停一票否决条款（IP-U-13 人体优先级的规则依据）。
6. **官方 G1 URDF 是否含 Dex1 夹爪模型**（已 unofficial 解决：unitree_mujoco g1_29dof.xml + meshes，BSD-3）；是否另有桌面/物体资产包。
7. **通用 VLA 基线**在官方数据上的公开复现成绩（IP-U-14 的对标锚点；仍未检索到）。
8. **「通才」评审口径**对 policy 内部含孪生/护栏/进度头/世界模型的接受度（IP-U-13/15 的前置）。
9. 榜单/runs 上线时间与视频获取方式（IP-U-03 链路依赖；目前「即将发布」）。
10. Unitree 自有 UniFoLM 大模型是否对参赛者开放（产学研的「产」侧上限）。

## 8. 信息来源汇总（检索日期均为 2026-11-30；本轮新增以 ★ 标注）

- ★ 官网三页（leaderboard/runs/challenges，含提交流程与榜单列结构）：https://unibot.unitree.com/leaderboard.html · /runs.html · /challenges.html （webfetch 出口；curl 直连仍被 EdgeOne 拦截）
- ★ 任务详情 JSON（T01 hang_the_cup 复核，结构不变）：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json
- ★ 提交仓库中文 README（§1~§6 接口全量、§6 交互质量条款）：https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md
- ★ 参考实现（观测目录、T_a 形状强制、token 校验）：https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py
- ★ 数据集完整特征表与 camera_params：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/blob/main/meta/info.json
- ★ G1 官方参数页（质量/臂展/负载/扭矩/续航/安全提示）：https://www.unitree.com/g1
- ★ unitree_mujoco（g1_23dof/29dof.xml + meshes，BSD-3）：https://github.com/unitreerobotics/unitree_mujoco
- ★ Mujoco Menagerie unitree_g1：https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1
- ★ openpi（π0/π0-FAST/π0.5，Apache-2.0）：https://github.com/Physical-Intelligence/openpi
- ★ DROID LeRobot 版（Apache-2.0）：https://huggingface.co/datasets/IPEC-COMMUNITY/droid_lerobot
- ★ cuRobo（Apache-2.0）：https://github.com/NVlabs/curobo ；MimicGen：https://github.com/NVlabs/mimicgen
- ★ Isaac-GR00T N1.7（Apache-2.0）：https://github.com/NVIDIA/Isaac-GR00T ；OpenVLA-OFT（MIT）：https://github.com/moojink/openvla-oft ；RDT-1B（MIT）：https://github.com/thu-ml/RoboticsDiffusionTransformer
- 承前：数据集合集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （确认仍 32 个）；规则手册（未取到正文）https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（中）
- 承前（第 1~2 轮的 sim-to-real 与评测统计参考）：PolySim arxiv 2510.01708；VIRAL CVPR 2026；Kress-Gazit et al. "Robot Learning as an Empirical Science" arxiv 2409.09491

**本轮一句话押注**：押 **IP-U-14 × IP-U-13** 的组合——用 openpi/DROID/MimicGen/官方 g1_29dof 孪生把分数上限一次性抬起（后者首次变得便宜，F19），同时用意图感知碰撞护栏守住「把分数拿到手」的物理资格；IP-U-12 的暴露时间最小化则把「能耗」翻译成抗干扰的真分，三者共同服务于 IP-U-01/03 的步分漏斗与 IP-U-08/10 的验收仪器。
<!-- ARTIFACT:END -->