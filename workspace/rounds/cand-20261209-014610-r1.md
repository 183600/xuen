# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL9 参赛创新研究(灵感循环 R9 · 流匹配策略 / 传感器标定 / LoRA)· session v3 · 第 9 轮

**本轮随机灵感词**:流匹配策略、传感器标定、LoRA
**上一轮基础**:UB-V3-RL8(灵感词:可解释性/腕部相机/电池管理)。事实库 F1–F66、痛点 P-1~P-25、清单 I-1~I-20、假设 A1–A18、协议 E0–E20、风险登记簿全部继承。**但 R8 的 F63/P-24(实机无腕部相机)被本轮官方接口直接证伪,已撤回**;R8 中依赖该前提的 I-3②(Sim wrist-cam 弱监督)、I-6(模态缺口补偿)、I-13(wrist 仅训练)全部改写。事实库以 F67 为准,不继续在错误前提上打补丁。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 RL1–RL8 完整记录,本轮记 **R9**,以状态文件实际状态为准。

**指向性复核**:2026-12-09 检索仍指向「宇树科技 UniBot 世界挑战赛」;官网、HF 数据集、`unibot_submission` 均无破坏性变更;排行榜/Runs 仍「即将发布」。用户简报「榜首成功率<30%」暂无法独立核实,本轮把它当作先验而非事实。

## 0. 本轮思考过程(研究日志)

1. **先核实接口,而不是先想模型。** 我重新抓取 `unibot_submission` README §2,发现评测观测目录明确列出 4 路 RGB:`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`。这直接推翻 R8 的 F63(「无 wrist camera」)和 P-24。R8 的「腕部相机缺失→Sim2Real 模态缺口→仿真弱监督」整条推理链建立在错误前提上,必须撤回,而不是继续打补丁。

2. **修正后,真正的缺口浮出来:不是「没有腕部相机」,而是「没有内外参 + N 台机器人 + 训练/评测视角命名不一致」。** 评测接口只给 RGB 和本体状态,不提供任何相机内参/外参;README 又说评测在 N 台测试机器人上随机顺序进行。训练数据卡是 `head_stereo_left/right + wrist_left/right`,评测是 `cam_left_high/right_high + wrist`。无论 `high` 是外部高位相机还是头部相机改名,**相机-基座外参、腕部安装误差、关节零位、基座相对桌面的位置**都是每台机器人不同的隐藏变量。传感器标定从「锦上添花」变成「系统性泛化变量」。

3. **以官方底座为锚,流匹配不是新架构,而是底座的原生动作头。** UnifoLM-VLA-0 = Qwen2.5-VL-7B + DiT flow-matching action head,4 步 Euler 采样,action chunk 16(配置)/25(G1 常量)。所以「流匹配策略」这个灵感词的创新点不在「换一个生成模型」,而在**源分布(history-conditioned source)、采样调度(schedule)、时域(adaptive horizon/commitment)、少步化**这四个可控旋钮;它们直接对应延迟、抖动、步骤分和闭环频率。

4. **LoRA 是 7B 底座在有限算力下的主线。** 32 任务、单策略、禁止逐任务专家组合;全量微调 7B 成本高。证据显示 LoRA r=32 已饱和,均匀分配到 VLM+action expert 足够,但**冻结 VLM 或只给视觉编码器 LoRA 会显著掉点**;PhaseLoRA 进一步证明「相位条件化低秩方向」比静态 LoRA 高 12.2pt。把 I-1 相位/I-3 接触描述符注入 LoRA,正好把控制阶段与适配方向绑定。

5. **三个词交叉成一条栈,而不是三个孤立模块:** 标定(估计每台机器人的相机/基座/时延)→ 规范化(把图像/状态/动作变换到 canonical frame)→ 流匹配(history source + 少步 + 自适应承诺)→ 相敏 LoRA(按阶段/接触调制低秩更新)→ 治理与日志(置信度门控、速率限制、§6 统计)。这条栈的每一层都能独立消融,也能独立失败回退。

6. **榜单未公开,头部方案只能推断。** 截至 2026-12-09,官方 leaderboard/runs 仍是「Coming Soon」;媒体曾预期 2026 Q3 公示,但未兑现。因此「榜首<30%」只能作为用户先验。结合官方底座与 2026 年文献,头部方案最可能是:官方/开源 flow VLA 微调 + 腕部多视角 + action chunk + 测试时搜索/验证器。共同瓶颈按影响排序:**跨机器人/视角标定 > 接触丰富任务精度 > 长时程复合误差 > 遥操作数据伪影 > 延迟/抖动可信度**。

7. **修剪比堆叠更重要。** 撤回 R8 的腕部缺失假设;I-14(语料协同)合并进 I-18(泛化轴工具包);I-15(通道不对称蒸馏)拆入 I-3(接触标签)与 I-17(动作空间);I-8(世界模型)降为 P2 离线支线;新增 I-21(标定感知几何)、I-22(流匹配加速/平滑)、I-23(相敏 LoRA 策略)。活跃清单从 17 项变为 18 项,但结构更干净。

## 1. 第九轮核实增量(检索日期 2026-12-09)

### F67 评测观测目录:4 路 RGB,含左右腕部相机,但不提供内外参
- `observation.images.cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`,均 `[480,640,3] uint8`;
- 本体:`left_arm[7]`、`right_arm[7]`、`left/right_ee_pose_gripper_base[6]`、`left/right_gripper[1]`、`lower_body[15]`;语言指令 `observation.language`;
- **没有相机内参/外参、没有 depth、没有 `pivot` 观测、没有 torso/d435 状态**;动作却要求 `action.pivot[7]` 和双臂(gripper_base 系)或关节目标。
- 来源:[unibot_submission README §2](https://github.com/unitreerobotics/unibot_submission)(检索 2026-12-09;repo 最新 commit `edd0a1c`,2026-08-21)。
- **修正**:R8 F63「零 wrist 字段/实机无腕部相机」错误;P-24 撤回。腕部相机是评测一等输入,不是 Sim2Real 缺口。

### F68 训练数据:4 相机(head stereo + wrist),32 任务,schema 与评测有差异
- 挑战数据集卡(如 FoldTowel/ToolboxStorage)为 Codebase v3.0:4 路 AV1 480×640×3 @30fps,`head_stereo_left/right` + `wrist_left/right`;
- 状态/动作:双臂 7 维、gripper、lower_body 15、EE 位姿(gripper_base 与 torso 两套)、state_d435、`recomputed_ee_valid`、`gripper_controls[4]`(trigger/squeeze)、`pivot[7]`、`base_command[4]`;
- 挑战集合恰好 32 个数据集(2026-09-11 更新);全组织 263 个数据集,2026-11/12 仍有新数据(Assemble_Stool、Fold_Clothes、Pink_Tool_Storage_Hard、Wash_Cherries、Toolbox_Storage、`unitree_sim_isaaclab_usds` 2026-12-03、`unitree_pingpong_datasets` 2026-12-08)。
- 来源:[FoldTowel 数据卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel)、[ToolboxStorage 数据卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ToolboxStorage)、[挑战集合 API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset)、[全组织数据集 API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000&sort=lastModified&direction=-1)(检索 2026-12-09)。
- 含义:腕部近场监督可直接从真实数据获得;训练有 head stereo、评测是 high + wrist,**视角/外参差异需要显式处理**;`pivot` 动作无对应观测,需从 lower_body/策略内部状态构造。

### F69 提交接口 v2 的硬约束
- `metadata`:`control_space`(joint/ee 二选一)、`obs_delta_indices`(选观测键 + 时间堆叠)、`image_resize`(评测端 cv2.resize)、`action_chunk_size`(静态 T_a)、`token`;
- `get_action` 每次返回 T_a 步;评测执行完整个 chunk 才再次调用;**T_a 不能逐次自适应**;
- 评测在 N 台机器人上随机顺序进行,必须暴露 N 个连续端口(8765…),共享后端需并发与状态隔离;
- §6 记录每步延迟及其波动、动作统计规律性,作为可信度参考。
- 来源:同上 README §1–§6(检索 2026-12-09)。
- 含义:GeoAAC 式「自适应 horizon」不能直接改 T_a,只能做「内部承诺 + 安全填充」或选小 T_a;`obs_delta_indices`/`image_resize` 是延迟-精度杠杆;校准状态必须按端口隔离。

### F70 官方底座 UnifoLM-VLA-0 是流匹配 VLA
- Qwen2.5-VL-7B 主干 + DiT flow-matching action head;16 层、hidden 1024、cross-attn 2048、32 heads;`num_inference_timesteps=4`;action chunk 16(配置)/25(G1 常量);约 340h 真机数据、12 类任务;LIBERO 98.7% 为厂商自报;CC BY-NC-SA 4.0;无正式技术报告。
- 来源:[unifolm-vla GitHub](https://github.com/unitreerobotics/unifolm-vla)、[项目页](https://unigen-x.github.io/unifolm-vla.github.io)、[AY-Robots 拆解](https://www.ay-robots.com/arena/unifolm-vla-0)、[VLA-Handbook 代码解读](https://github.com/sou350121/VLA-Handbook/blob/main/theory/vla-core/unifolm_vla_0_unitree_2026.md)(检索 2026-12-09)。
- 含义:挑战赛最自然的底座;流匹配的少步化/源分布/调度可直接在 action head 上做;LoRA 可同时打在 VLM 与 action expert。

### F71 流匹配 2026 的三个可用旋钮
- **Δ-flow**(arXiv 2610.15794,2026-10-11):用近期动作历史+轻噪声构造源,学习小残差,支持单步推理;π0.5 上 1.54× 加速、ImageWAM 2.49×、Fast-WAM 4.45×;动作 jerk 降低 4.5×;π0.5+LoRA 一个 epoch 超过基线五个 epoch;历史源可无重训用于预训练 WAM。
- **GeoAAC**(arXiv 2609.20776,2026-09-17):用 flow 去噪轨迹的 prefix 几何变化估计可靠性,自适应选择执行 horizon;仿真最高 +8.7pt,真实任务 53.3%→74.4%。
- **GYS**(arXiv 2611.34148,2026-11-25):训练-free 的采样 schedule 优化,固定 NFE 下让生成 chunk 分布贴近示范;π0.5/GR00T N1.7 +2.8pt,真实最高 +3.3pt。
- 来源:[Δ-flow](https://arxiv.org/html/2610.15794)、[GeoAAC](https://arxiv.org/html/2609.20776)、[GYS](https://arxiv.org/html/2611.34148)(检索 2026-12-09)。
- 含义:流匹配不只有「多步去噪」一种用法;I-22 可以把 Δ-flow(源)、GYS(调度)、GeoAAC(承诺长度)组合成一套低延迟、低抖动、可回退的采样器。

### F72 LoRA 的实证边界
- **2607.10172**(2026-07-11):π0 flow VLA,UR5e 精密装配;LoRA r=32 饱和;均匀 VLM+AE 足够;冻结 VLM 或仅视觉 LoRA 显著掉点;推荐 r=32 + 视觉编码器全量微调;静态显存 36.2→10.8 GiB(参数+优化器,不含激活)。
- **PhaseLoRA**(arXiv 2608.15285,2026-08-15):按 fine-control tendency 与 event/boundary intensity 条件化 LoRA 左因子;LIBERO 比匹配参数的高秩 LoRA +12.2pt;随机调制/标量门控不能复现。
- **LoRA-SP**(arXiv 2603.07404):秩自适应/输入-层间容量;多任务比标准 LoRA 最高 +31.6%;VLA 的 OOD embodiment 迁移可能需要 r≈128 或近满秩。
- **2611.23676**(2026-11-18):在 dexterous VLA + DSRL 场景,LoRA 是最不可 steer 的适配方式;冻结 VLM + 全量 action expert 更利于后续 RL/steering;SFT 成功率与 post-DSRL 成功率相关性弱。
- 来源:[LoRA 效率](https://arxiv.org/html/2607.10172)、[PhaseLoRA](https://arxiv.org/html/2608.15285)、[LoRA-SP](https://arxiv.org/html/2603.07404)、[dexterous fine-tuning](https://arxiv.org/html/2611.23676)(检索 2026-12-09)。
- 含义:纯 SFT 场景下 r=32+视觉全量是稳妥起点;相敏 LoRA 是有证据的增量;但不能指望 LoRA 单独解决视角/具身差异;若后续做 RL/steering,需重新选适配方式。

### F73 标定是可测量、可落地的系统性变量
- **WACO**(arXiv 2611.24360,2026-11-18):把相机移位与基座移位统一为 camera-to-base 外参变化;用机械臂 FK 作米制标定靶、静态场景作 world anchor;训练-free 估计 + 通道分离规范化,未改 π0.5 架构即可在 LIBERO-PoseShift 与 4 个真实 UR5e 任务上恢复大部分差距。
- **G3VLA**(arXiv 2606.24472):把内参/外参以 ray embedding、PRoPE、跨视角融合注入 VLA 视觉 token;在相机移位 LIBERO-Goal 与真机上提升;温和标定扰动下稳定。
- **WARP-VLA**(arXiv 2610.11508,2026-10-13):腕部相机视角扰动用 MoE 低秩专家 + 隐式路由;π0.5 在扰动视角平均 78.3% vs 74.8%。
- **SyncHeC**(arXiv 2611.02999,2026-11-02):无标记时空手眼标定,6.5s 运动、0.21cm 平移误差、2.7ms 时延误差;训练/部署补偿时延偏移,六类任务平均 +8.1pt。
- **AnchorHEC**(arXiv 2611.02884,2026-11-02):腕部+固定相机统一无靶标手眼标定,平均平移误差降 86.4%、旋转降 71.6%。
- **OmniCalib**(arXiv 2609.19582,2026-09-17):人形机器人无靶标自标定,含 14 个臂关节零位 + 腕/胸相机外参;左腕修正 10.56mm/1.740°、右腕 6.33mm/1.245°(相对 CAD)。
- **MVUCF**(arXiv 2608.01826,2026-08-03):训练时注入多视角深度/对应几何,部署保持 RGB-only;LIBERO-Plus +22.4pt、RoboTwin +23.3pt,真机人形验证。
- 来源:[WACO](https://arxiv.org/html/2611.24360)、[G3VLA](https://arxiv.org/html/2606.24472)、[WARP-VLA](https://arxiv.org/html/2610.11508)、[SyncHeC](https://arxiv.org/html/2611.02999)、[AnchorHEC](https://arxiv.org/html/2611.02884)、[OmniCalib](https://arxiv.org/html/2609.19582)、[MVUCF](https://arxiv.org/html/2608.01826)(检索 2026-12-09)。
- 含义:标定不是「调相机」的脏活,而是能直接抬成功率的表征/规范化问题;G1 的腕部相机+FK 足以做米制自标定;时延也要标定。

### F74 榜单与规则状态
- 官方 leaderboard/runs 仍「即将发布 Coming Soon」(检索 2026-12-09);用户「榜首<30%」无法独立核实。
- 媒体(2026-07-10/11/13)确认:32 任务、32000 演示、169h、五类泛化、平均成功率+平均步骤分、多台 G1 真机;并称「单一策略完成全部任务,禁止逐任务单独调优后组合」;首批结果曾预期 2026 Q3,但未公示。
- ITU 2026-10-17 演讲:UnifoLM-WLA-1.0 单模型支持 64 桌台/全身任务,ER-1/ER-Flow 为世界模型方向;可作为离线教师/数据源,但在线成本高。
- 来源:[官网首页](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[新浪](https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml)、[凤凰](https://tech.ifeng.com/c/8ueO0H1KMK7)、[什么值得买摘要](https://post.smzdm.com/p/aom7nmp7/)、[ITU PDF](https://www.itu.int/en/ITU-T/Workshops-and-Seminars/2026/1016/Documents/Yuchen%20Xiao%20-%20_Session%201.pdf)(检索 2026-12-09)。
- 含义:不要基于臆想的榜单做设计;把「单策略、跨机器人、五轴泛化、延迟可信度」作为硬约束。

## 2. 新增/修正痛点(P-26~P-30)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-26 跨机器人/视角的相机-基座外参漂移,评测不提供内外参** | F67/F68/F73 | N 台 G1、每台腕部安装/关节零位/基座位置不同;训练 head stereo、评测 high+wrist;策略会把外参记成隐变量;精密插入/放置先偏几厘米。 |
| **P-27 时空标定缺失:传感器-控制时延未建模** | F69/F73 | 评测记录每步延迟但不提供时延参数;动态任务中观测与动作错位;SyncHeC 显示补偿时延可 +8.1pt。 |
| **P-28 流匹配 4 步 + 静态 T_a:延迟/抖动/尾部低置信** | F69/F70/F71 | 7B VLM + 4 步 DiT;chunk 固定;低置信尾部仍被执行;§6 统计延迟波动/动作规律性;GeoAAC 式自适应 horizon 受接口限制。 |
| **P-29 单策略 32 任务 + 静态 LoRA:相位异质与多任务干扰** | F68/F70/F72 | 接近/接触/运输/放置需要不同适配方向;静态 LoRA 对所有阶段同一更新;逐任务专家被规则禁止;秩/放置/合并策略决定上限。 |
| **P-30 接口语义缺口:pivot 动作无 pivot 观测,EE 只有 base 系** | F67/F69 | 动作要求 pivot[7];观测只有 lower_body[15];无 torso/d435 状态;EE 只给 gripper_base;动作映射/坐标系一致性是工程风险。 |

> P-24 撤回;P-25(热漂移)保留但降级为 I-5 子项;P-26 取代 P-24 成为新的系统性痛点。

## 3. 灵感词交叉:三种「杠杆」而不是三个模块

### 3.1 流匹配策略:把「采样器」当成一等公民
- 底座已经是 flow matching,所以不改架构,改**采样路径**:
  1. **源**:Δ-flow 用 `x_1 = a_{t-1} + σ ε` 替代纯高斯;目标速度 `v = a − x_1`;单步 `â = x_1 + v_θ(x_1,0,c)`;高不确定时回退 2–4 步。
  2. **调度**:GYS 在固定 NFE 下优化 `t_k`,让生成 chunk 分布贴近示范;按任务族离线选表,在线查表。
  3. **时域**:GeoAAC 用去噪轨迹 prefix 几何变化估计可靠性;由于 T_a 固定,做「内部承诺长度 + 安全填充」:高置信时执行完整 T_a;低置信时把尾部替换为减速/保持/上一 chunk 重叠,避免执行坏动作。
  4. **平滑**:jerk 惩罚 + 重叠混合 + 速率限制,直接服务 §6「动作统计规律性」。
- 预期收益:p99 延迟下降、jerk 下降、同预算下更多闭环重规划;风险是单步损伤接触精度,故必须保留回退。

### 3.2 传感器标定:把「每台机器人」变成可观测变量
- 需要估计的量:腕部相机到 EE 的外参 `T_ee_cam`、高位/头部相机到基座 `T_base_cam`、基座到桌面/世界 `T_world_base`、关节零位偏差、传感器-控制时延 `Δt`。
- 可用信号:腕部 RGB + FK + 已知/标称内参 + 静态场景锚点;不需要标定板、不需要深度。
- 估计时机:reset 后的自然接近运动,或极短的低幅激励;不单独增加「标定动作」以免扣步骤分;若必须探测,限制在 0.5–1s 并记录成本。
- 使用方式:①几何 token(每相机 ray/pose)注入 VLM;②把图像/状态/动作规范化到 canonical 基座/桌面系;③低置信时退回标称外参 + 保守动作;④把标定置信度写入日志。
- 训练:对外参/基座/时延做域随机化,用「估计值」而非真值训练,匹配部署;加 wrist/high/FK 重投影一致性损失(MVUCF/I-13)。
- 预期收益:跨机器人/视角鲁棒性,精密任务先对齐再动作;风险是低纹理/遮挡导致估计失败,必须有回退。

### 3.3 LoRA:从「一个适配器」到「相敏适配 + 合并单模型」
- 基线配方:r=32,均匀 VLM+action expert,视觉编码器全量微调;若显存不足,冻结 VLM 是下策(证据掉点)。
- 相敏 LoRA:用 I-1 相位 `φ_t` 与 I-3 接触/滑移描述符 `κ_t` 调制 LoRA 左因子 `A_t = A_0 + g(φ_t,κ_t)ΔA`;接近/接触/运输/放置用不同低秩方向;弱监督描述符来自数据统计与接触头。
- 任务族适配器:按抓取-放置、双臂、可变形、工具/关节物体分 K 个 adapter;训练时用语言嵌入路由;**提交前合并/蒸馏进单一 checkpoint**,避免「多模型组合」违规。
- 与 Δ-flow 联用:Δ-flow+LoRA 已被证明一个 epoch 可超基线五 epoch;可作为低成本消融。
- 风险:LoRA 对视角/具身差异容量不足;相位描述符噪声;adapter 合并掉点;许可/合规。

### 3.4 组合栈:CalibFlow-LoRA
```
观测(4 RGB + proprio + language)
  → [I-21] 时空自标定 + canonicalization
  → [I-6] 观测预算/分辨率/堆叠
  → [I-23] 相敏 LoRA 的 VLM 编码
  → [I-22] Δ-flow/少步/调度/自适应承诺
  → [I-11] 治理 + 置信度门控 + 日志
  → action chunk(T_a 固定)
```
这条栈的每一层都可单独关闭;默认配置是「标定开、Δ-flow 单步开、相敏 LoRA 开、低置信回退 4 步」。

## 4. 头部方案与瓶颈推断(榜单未公开,明确标注为推断)
- **最可能的头部做法**:官方 UnifoLM-VLA-0/π0.5/GR00T N1.x 微调;4 路相机(尤其腕部)输入;action chunk 16–25;大规模 32 任务混合训练;测试时搜索/验证器/轨迹重排;数据增强覆盖五轴。
- **为什么榜首也可能<30%**:
  1. 32 任务 × 5 轴,长尾极宽;单策略难以全覆盖;
  2. 跨机器人/视角标定未处理,精密任务系统性偏移;
  3. 接触丰富任务(插拔、注射器、拉链、折叠)对腕部近场与力/滑移要求高;
  4. 长时程复合误差 + 固定 chunk 尾部低置信;
  5. 遥操作数据伪影/速度不一致,BC 学到抖动;
  6. §6 可信度对延迟/动作规律性的隐性约束。
- **VLA vs WMA vs 混合**:VLA+flow 是当前最稳的在线选择;WMA/ER-1 更适合离线数据增广、后果验证器、失败挖掘;混合在线成本高,除非延迟预算充足。官方 WLA-1.0(64 任务)是方向信号,但不是现成可提交权重。
- **创新切入点映射**:标定→P-26/P-27;流匹配→P-28;LoRA→P-29;接口→P-30;接触→I-3;长时程→I-1/I-10/I-11;数据伪影→I-19。

## 5. 深化与修剪决定
- **新增**:I-21 CalibGeo(P0)、I-22 FlowAccel(P0)、I-23 PhaseLoRA(P1)。
- **改写**:I-3(腕部直接输入,删除 Sim 弱监督)、I-6(4 相机预算,删除「腕部缺失补偿」)、I-13(在线 wrist+high+FK 一致性,删除「仅训练 wrist」)、I-5(加入流加速/时延标定)、I-11(加入标定/流置信度门控)、I-1(相位描述符供 LoRA)、I-17(EE/joint 与 pivot 映射)、I-20(腕部双臂)。
- **合并/降级**:I-14→I-18;I-15→I-3/I-17;I-8 降 P2;I-16 保持 P3。
- **活跃清单**:18 项(I-1,3,4′,5,6,8,10,11,12,13,16,17,18,19,20,21,22,23)。

## 6. 下轮计划(E21–E23)
1. **E21 标定探针**(0.5–1 GPU·天 + CPU):离线对 32 任务注入外参/基座/时延扰动;比较标称 vs 自标定 vs 几何条件化;测动作误差/成功率代理/标定误差/耗时。
2. **E22 流匹配探针**(1 GPU·天):1/2/4 NFE × 高斯/历史源 × GYS 调度 × 自适应承诺;测 MSE/jerk/p99/接触段成功率;真机 3–5 任务小样本。
3. **E23 LoRA 探针**(1–2 GPU·天):r∈{16,32,64,128}、均匀/偏置、冻结/全量视觉、静态/相敏、adapter 合并;测 32 任务/五轴平均成功率与步骤分、干扰矩阵。
4. **继承闸门**:E19 可信度(热/延迟)、E20(退役,改为 E21 的标定子项)、E16 伪影、E18 双臂、E17 世界模型离线。
5. **通道**:规则问答(确认 high 相机定义、N、reset 时限、单模型是否允许 LoRA bank、CC BY-NC-SA 许可)、runs 上线监控、HF 新数据监控。

## 7. 风险(本轮新增)
- 标定估计在低纹理/遮挡/快速运动下失败;回退标称外参 + 置信度门控。
- reset 时间/步骤预算未知;优先用自然运动标定,不额外加探测动作。
- 单目尺度歧义;用 FK 米制运动消歧,多帧鲁棒。
- Δ-flow 单步损伤接触精度;保留 2–4 步回退,接触敏感层 FP16。
- 自适应 horizon 受 T_a 固定限制;用「承诺前缀 + 安全填充」,不违反接口。
- 相敏 LoRA 描述符噪声/过拟合;弱监督 + 保守门控 + 消融。
- adapter bank 可能被判定多模型;提交前合并,规则问答确认。
- 官方底座 CC BY-NC-SA;若规则不允许,改用 π0.5/GR00T 等许可更宽松底座。
- 榜单/规则仍不明;不把「<30%」当事实,按硬约束设计。

**本轮结论(一句话)**:当前最值得押注的是 **I-21 标定感知的多视角几何层**——它修正了 R8 的腕部相机误判,直接命中「评测不提供内外参 + N 台机器人 + 训练/评测视角差异」这一系统性变量,且能用腕部相机+FK+静态锚点低成本落地;I-22(Δ-flow 少步/自适应承诺)与 I-23(相敏 LoRA)是它的两个倍增器。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL9 产物:UniBot-V1 参赛创新点清单 v9(R9 · 流匹配 / 传感器标定 / LoRA)

## 0. 本轮摘要

- **重大修正**:R8 的 F63/P-24「实机无腕部相机」被官方提交接口证伪;评测观测目录含 `cam_left_wrist`/`cam_right_wrist`。R8 的「Sim wrist-cam 弱监督」管线(I-3②)退役,改为腕部相机直接输入 + 近场接触/滑移监督。**真正的系统性缺口是「评测不提供相机内外参 + N 台机器人 + 训练/评测视角命名不一致」**。
- **新增 3 个创新点**:I-21 标定感知的多视角几何层(P0)、I-22 流匹配加速与平滑(P0)、I-23 相敏 LoRA 适配策略(P1)。
- **修剪**:I-14 合并进 I-18;I-15 拆入 I-3/I-17;I-8 降为 P2;活跃清单 18 项。
- **榜单状态**:截至 2026-12-09 官方 leaderboard/runs 仍「Coming Soon」;用户「榜首<30%」作为先验,不作为已核实事实。
- **核心栈**:CalibFlow-LoRA = 时空自标定 → canonicalization → 相敏 LoRA VLM → Δ-flow 少步/自适应承诺 → 治理与日志。

---

## 1. 事实库 v9(F1–F66 继承 R1–R8;F67–F74 本轮新增;检索日期 2026-12-09)

### 1.1 继承与撤回

- F1–F62 见 RL1–R7;F63–F66 见 R8。
- **F63 撤回**:R8 称「HF 数据卡仅 head binocular、零 wrist 字段」不成立。R8 的核查遗漏了数据卡 `Video Streams` 中的 `wrist_left/right` 与提交 README 的 `cam_*_wrist`。以本轮 F67/F68 为准。
- **P-24 撤回**(实机无腕部相机、Sim2Real 模态缺口);R8 的 I-3②、I-6 模态缺口补偿、I-13 跨模态 wrist 仅训练等表述全部改写。
- P-25(热漂移)保留,但降级为 I-5 的子项;本轮不新增热管理主线。

### 1.2 新事实

#### F67 评测观测/动作目录:4 路 RGB,含腕部,但不提供内外参

| 类别 | 键 | 形状/类型 | 说明 |
|---|---|---|---|
| 图像 | `observation.images.cam_left_high` | `[480,640,3] uint8` | 左上/高位相机,RGB |
| 图像 | `observation.images.cam_right_high` | `[480,640,3] uint8` | 右上/高位相机,RGB |
| 图像 | `observation.images.cam_left_wrist` | `[480,640,3] uint8` | 左腕相机,RGB |
| 图像 | `observation.images.cam_right_wrist` | `[480,640,3] uint8` | 右腕相机,RGB |
| 本体 | `observation.state.left_arm` / `right_arm` | `[7] float32` | 双臂关节 |
| 本体 | `left/right_ee_pose_gripper_base` | `[6] float32` | EE 位姿,base 系,xyz+rpy |
| 本体 | `left/right_gripper` | `[1] float32` | 夹爪开合 |
| 本体 | `lower_body` | `[15] float32` | 腿+腰 |
| 语言 | `observation.language` | `str` | episode 指令 |
| 动作 | `action.left/right_gripper` | `[1] float32` | 共享 |
| 动作 | `action.pivot` | `[7] float32` | 共享,下半身/云台目标 |
| 动作 | `action.left/right_arm` | `[7] float32` | `joint` 模式 |
| 动作 | `action.left/right_ee_pose_gripper_base` | `[6] float32` | `ee` 模式 |

关键缺口:**没有相机内参/外参、没有 depth、没有 `pivot` 观测、没有 torso/d435 状态**;`ee` 动作只在 base 系,没有 torso 系。来源:[unibot_submission README §2–§3](https://github.com/unitreerobotics/unibot_submission)(检索 2026-12-09;最新 commit `edd0a1c`,2026-08-21)。

#### F68 训练数据:4 相机(head stereo + wrist),32 任务,schema 与评测有差异

- 数据卡(以 FoldTowel、ToolboxStorage 为例)为 Codebase v3.0:4 路 AV1 `480×640×3` @30fps,`head_stereo_left/right` + `wrist_left/right`;
- 状态/动作含:双臂 7、gripper、lower_body 15、EE 位姿(gripper_base 与 torso 两套)、`state_d435`、`recomputed_ee_valid`、`gripper_controls[4]`(left/right trigger/squeeze)、`pivot[7]`、`base_command[4]`;
- 挑战集合恰好 32 个数据集(2026-09-11 更新);组织总数据集 263 个;2026-11/12 仍有新数据:`G1_Dex1_Assemble_Stool`、`Fold_Clothes`、`G1_Brainco_Make_Sandwich`、`Pink_Tool_Storage_Hard`、`Wash_Cherries`、`Toolbox_Storage`、`unitree_sim_isaaclab_usds`(2026-12-03)、`unitree_pingpong_datasets`(2026-12-08)。
- 来源:[FoldTowel](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel)、[ToolboxStorage](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ToolboxStorage)、[挑战集合 API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset)、[全组织数据集 API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000&sort=lastModified&direction=-1)(检索 2026-12-09)。

**32 任务名单(挑战集合 API,检索 2026-12-09)**:
`HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine`.

按能力粗分:
- 抓取/放置/整理(约 18):HangCup、ArrangePlates、ArrangeTestTubes、ColorArrangement、StackBowls、StoreCups、OrganizeBookshelf、OrganizePencilCase、OrganizeStationery、OrganizeTools、ToolboxStorage、PlacePhotoFrame、FruitCollection、FruitSorting、PackDoll、PackBag、PackPhone、PickOutBatteries;
- 精细/工具/关节物体(约 9):ZipUp、Unlock、DisconnectEthernet、PlugInEthernet、PlugCharger、SyringeWaterTransfer、PourOutMedicine、SpellRobot、PaperCupStacking;
- 可变形/动态/双手(约 5):FoldTowel、ConveyorSorting、RemovePinnedNote、StoreEarphones、StorePaddle。

#### F69 提交接口 v2 的硬约束

- `metadata`:`control_space`(joint/ee 互斥)、`obs_delta_indices`(决定哪些观测被发送 + 时间堆叠)、`image_resize`(评测端 `cv2.resize`)、`action_chunk_size`(静态 T_a ≥1)、`token`;
- `get_action` 每次返回 T_a 步;评测执行完整个 chunk 才再次调用;**T_a 不能逐次自适应**;
- 评测在 **N 台测试机器人**上随机顺序进行,提交方必须暴露 **N 个连续端口(8765…)**;共享后端需并发与每端口状态隔离;
- §6:记录每步响应延迟及其波动、返回动作的统计规律性,作为可信度参考。
- 来源:同上 README §1–§6(检索 2026-12-09)。
- **接口推论**:GeoAAC 式自适应 horizon 不能直接改 T_a,只能「内部承诺 + 安全填充」或选小 T_a;`obs_delta_indices`/`image_resize` 是延迟-精度杠杆;校准/历史/热状态必须按端口隔离。

#### F70 官方底座 UnifoLM-VLA-0 是流匹配 VLA

- Qwen2.5-VL-7B 主干 + DiT flow-matching action head;16 层、hidden 1024、cross-attn 2048、32 heads;`num_inference_timesteps=4`;action chunk 16(配置)/25(G1 常量);约 340h 真机数据、12 类任务;LIBERO 98.7% 为厂商自报;CC BY-NC-SA 4.0;无正式技术报告。
- 来源:[unifolm-vla GitHub](https://github.com/unitreerobotics/unifolm-vla)、[项目页](https://unigen-x.github.io/unifolm-vla.github.io)、[AY-Robots 拆解](https://www.ay-robots.com/arena/unifolm-vla-0)、[VLA-Handbook 代码解读](https://github.com/sou350121/VLA-Handbook/blob/main/theory/vla-core/unifolm_vla_0_unitree_2026.md)(检索 2026-12-09)。
- 含义:挑战赛最自然的底座;flow 的源/调度/时域/少步可直接在 action head 上做;LoRA 可同时打在 VLM 与 action expert。

#### F71 流匹配 2026 的三个可用旋钮

- **Δ-flow**(arXiv 2610.15794,2026-10-11):近期动作历史+轻噪声构造源,学习小残差,支持单步推理;π0.5 1.54×、ImageWAM 2.49×、Fast-WAM 4.45× 加速;jerk 降低 4.5×;π0.5+LoRA 一个 epoch 超过基线五个 epoch;历史源可无重训用于预训练 WAM。
- **GeoAAC**(arXiv 2609.20776,2026-09-17):用去噪轨迹 prefix 几何变化估计可靠性,自适应选择执行 horizon;仿真最高 +8.7pt,真实 53.3%→74.4%。
- **GYS**(arXiv 2611.34148,2026-11-25):训练-free 的采样 schedule 优化,固定 NFE 下让生成 chunk 分布贴近示范;π0.5/GR00T N1.7 +2.8pt,真实最高 +3.3pt。
- 来源:[Δ-flow](https://arxiv.org/html/2610.15794)、[GeoAAC](https://arxiv.org/html/2609.20776)、[GYS](https://arxiv.org/html/2611.34148)(检索 2026-12-09)。

#### F72 LoRA 的实证边界

- **2607.10172**(2026-07-11):π0 flow VLA,UR5e 精密装配;LoRA r=32 饱和;均匀 VLM+AE 足够;冻结 VLM 或仅视觉 LoRA 显著掉点;推荐 r=32 + 视觉编码器全量微调;静态显存 36.2→10.8 GiB(参数+优化器,不含激活)。
- **PhaseLoRA**(arXiv 2608.15285,2026-08-15):按 fine-control tendency 与 event/boundary intensity 条件化 LoRA 左因子;LIBERO 比匹配参数的高秩 LoRA +12.2pt;随机调制/标量门控不能复现。
- **LoRA-SP**(arXiv 2603.07404):秩自适应/输入-层间容量;多任务比标准 LoRA 最高 +31.6%;VLA 的 OOD embodiment 迁移可能需要 r≈128 或近满秩。
- **2611.23676**(2026-11-18):dexterous VLA + DSRL 场景,LoRA 最不可 steer;冻结 VLM + 全量 action expert 更利于后续 RL/steering;SFT 成功率与 post-DSRL 成功率相关性弱。
- 来源:[LoRA 效率](https://arxiv.org/html/2607.10172)、[PhaseLoRA](https://arxiv.org/html/2608.15285)、[LoRA-SP](https://arxiv.org/html/2603.07404)、[dexterous fine-tuning](https://arxiv.org/html/2611.23676)(检索 2026-12-09)。

#### F73 标定是可测量、可落地的系统性变量

- **WACO**(arXiv 2611.24360,2026-11-18):相机移位与基座移位统一为 camera-to-base 外参变化;机械臂 FK 作米制标定靶、静态场景作 world anchor;训练-free 估计 + 通道分离规范化,未改 π0.5 架构,在 LIBERO-PoseShift 与 4 个真实 UR5e 任务上恢复大部分差距。
- **G3VLA**(arXiv 2606.24472):内参/外参以 ray embedding、PRoPE、跨视角融合注入 VLA 视觉 token;相机移位 LIBERO-Goal 与真机提升;温和标定扰动下稳定。
- **WARP-VLA**(arXiv 2610.11508,2026-10-13):腕部相机视角扰动,MoE 低秩专家 + 隐式路由;π0.5 扰动视角平均 78.3% vs 74.8%。
- **SyncHeC**(arXiv 2611.02999,2026-11-02):无标记时空手眼标定,6.5s 运动、0.21cm 平移、2.7ms 时延误差;训练/部署补偿时延偏移,六类任务平均 +8.1pt。
- **AnchorHEC**(arXiv 2611.02884,2026-11-02):腕部+固定相机统一无靶标手眼标定,平均平移误差降 86.4%、旋转降 71.6%。
- **OmniCalib**(arXiv 2609.19582,2026-09-17):人形机器人无靶标自标定,含 14 个臂关节零位 + 腕/胸相机外参;左腕修正 10.56mm/1.740°、右腕 6.33mm/1.245°(相对 CAD)。
- **MVUCF**(arXiv 2608.01826,2026-08-03):训练时注入多视角深度/对应几何,部署保持 RGB-only;LIBERO-Plus +22.4pt、RoboTwin +23.3pt,真机人形验证。
- 来源:[WACO](https://arxiv.org/html/2611.24360)、[G3VLA](https://arxiv.org/html/2606.24472)、[WARP-VLA](https://arxiv.org/html/2610.11508)、[SyncHeC](https://arxiv.org/html/2611.02999)、[AnchorHEC](https://arxiv.org/html/2611.02884)、[OmniCalib](https://arxiv.org/html/2609.19582)、[MVUCF](https://arxiv.org/html/2608.01826)(检索 2026-12-09)。

#### F74 榜单与规则状态

- 官方 leaderboard/runs 仍「即将发布 Coming Soon」(检索 2026-12-09);用户「榜首<30%」无法独立核实。
- 媒体(2026-07-10/11/13)确认:32 任务、32000 演示、169h、五类泛化、平均成功率+平均步骤分、多台 G1 真机;并称「单一策略完成全部任务,禁止逐任务单独调优后组合」;首批结果曾预期 2026 Q3,但未公示。
- ITU 2026-10-17 演讲:UnifoLM-WLA-1.0 单模型支持 64 桌台/全身任务,ER-1/ER-Flow 为世界模型方向;可作为离线教师/数据源,但在线成本高。
- 来源:[官网首页](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[新浪](https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml)、[凤凰](https://tech.ifeng.com/c/8ueO0H1KMK7)、[什么值得买摘要](https://post.smzdm.com/p/aom7nmp7/)、[ITU PDF](https://www.itu.int/en/ITU-T/Workshops-and-Seminars/2026/1016/Documents/Yuchen%20Xiao%20-%20_Session%201.pdf)(检索 2026-12-09)。

---

## 2. 痛点 v9(P-1~P-23 继承 R7;P-24 撤回;P-25 降级;P-26~P-30 新增)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| P-1~P-23 | 继承 R1–R7 | 任务长尾、接触、双臂、数据伪影、延迟、接口等;详见 R7。 |
| P-24(撤回) | F63 被证伪 | 「实机无腕部相机」不成立;腕部相机为评测一等输入。 |
| P-25(降级) | F64 | 热积累导致延迟漂移;保留为 I-5 子项,不再单列主线。 |
| **P-26 跨机器人/视角的相机-基座外参漂移** | F67/F68/F73 | N 台 G1;每台腕部安装、关节零位、基座位置不同;训练 head stereo、评测 high+wrist;策略把外参记成隐变量;精密插入/放置先偏几厘米。 |
| **P-27 时空标定缺失** | F69/F73 | 评测记录延迟但不提供时延参数;观测与动作错位;SyncHeC 显示补偿时延 +8.1pt。 |
| **P-28 流匹配 4 步 + 静态 T_a** | F69/F70/F71 | 7B VLM + 4 步 DiT;chunk 固定;低置信尾部仍被执行;§6 统计延迟波动/动作规律性;GeoAAC 式自适应 horizon 受接口限制。 |
| **P-29 单策略 32 任务 + 静态 LoRA** | F68/F70/F72 | 接近/接触/运输/放置需要不同适配方向;静态 LoRA 同一更新;逐任务专家被规则禁止;秩/放置/合并决定上限。 |
| **P-30 接口语义缺口** | F67/F69 | `pivot[7]` 动作无 `pivot` 观测;观测只有 `lower_body[15]`;无 torso/d435 状态;EE 只有 base 系;动作映射/坐标系一致性风险。 |

---

## 3. 假设区 v9(A1–A18 继承;A19–A23 新增)

| 假设 | 内容 | 闸门 | 判定 |
|---|---|---|---|
| A1–A18 | 继承 R7/R8(A2 榜首<30% 仍不可核;A13/A14/A15/A16/A17/A18 挂对应探针) | E16–E20 | 同前 |
| **A19** | 时空自标定 + canonicalization,在模拟外参/基座/时延扰动下,使平均成功率相对标称外参基线 +≥5pt,标定开销 <100ms/次,reset 额外开销 <2s | E21 | 通过则 I-21 升 P0;失败降为「仅训练增强」 |
| **A20** | Δ-flow 历史源 + 1–2 NFE + GYS 调度 + 自适应承诺,使 p99 延迟 −≥30%、jerk −≥2×,成功率损失 ≤1pt;接触段保留 4 步回退后不劣于基线 | E22 | 通过则 I-22 默认开启;失败退回 4 步+GYS |
| **A21** | r=32 相敏 LoRA(均匀 VLM+AE、视觉全量微调)在 32 任务/五轴上比静态 LoRA +≥3pt;adapter 合并后掉点 ≤0.5pt;提交为单一 checkpoint | E23 | 通过则 I-23 升 P1;失败只用静态 LoRA |
| **A22** | 移除腕部相机(只 high/head)会使接触丰富子集成功率 −≥5pt;腕部相机对精密任务是一等输入 | E21/E22 消融 | 通过则 I-3 腕部输入锁定;失败则重新评估 |
| **A23** | CalibFlow-LoRA 组合栈相对 BL-12(官方底座微调,无标定/无流加速/静态 LoRA)在本地代理上 +≥8pt,且各模块可独立消融 | E21–E24 | 通过则作为主提交;失败按模块回退 |

---

## 4. 基线 v9(BL-1~BL-11 继承;BL-12/BL-13 新增)

- BL-1~BL-11 同 R7/R8(BL-8=朴素 serving;BL-9=双臂无协调;BL-10=无可解释日志;BL-11=无热感知)。
- **BL-12(新)= 官方 UnifoLM-VLA-0 在 32 任务上微调**:4 步高斯 flow、静态 LoRA r=32、4 路相机、无标定/无 canonicalization、固定 T_a、无相敏 LoRA。作为本轮主基线。
- **BL-13(新)= BL-12 去掉腕部相机**(只 high/head),用于 A22 腕部贡献消融。
- 归因:
  - I-21 vs BL-12(标定);
  - I-22 vs BL-12(流加速/承诺);
  - I-23 vs BL-12(相敏 LoRA);
  - A23 vs BL-12(组合栈)。

---

## 5. 创新点清单 v9(活跃 18 项)

### I-21 标定感知的多视角几何层(CalibGeo)【P0 · 新增】

**动机**
- F67:评测给 4 路 RGB,但不给内参/外参;F68:训练是 head stereo+wrist,评测是 high+wrist;F74:评测在 N 台 G1 上随机顺序进行。每台机器人的腕部安装、关节零位、基座相对桌面位置都可能不同;策略会把 camera-to-base 外参记成隐变量,精密任务系统性偏移。
- F73:WACO/G3VLA/AnchorHEC/OmniCalib/SyncHeC 证明标定/规范化能直接抬成功率;G1 的腕部相机+FK 足以做无靶标米制自标定。

**设计**
1. **估计量**:`T_ee_cam`(腕部到 EE)、`T_base_high`(高位/头部到基座)、`T_world_base`(基座到桌面/世界)、关节零位偏差、`Δt`(传感器-控制时延)。
2. **估计时机**:reset 后的自然接近运动或极短低幅激励;不单独加「标定动作」以免扣步骤分;若必须探测,限制 0.5–1s 并记录成本。
3. **估计方法**:
   - 腕部:RGB 特征匹配 + PnP + `AX=XB` 手眼;FK 提供米制尺度;多帧鲁棒;
   - 高位/头部:用腕部+FK 三角化米制场景点,再 PnP/注册到高位相机(AnchorHEC 思路);或用机械臂作为标定靶、静态场景作为 world anchor(WACO 思路);
   - 基座/桌面:估计桌面平面/世界锚点;基座移位视为「物体在桌面上移动」的规范化变换;
   - 时延:命令运动与 optical flow/关节状态的互相关,估计 `Δt`;对齐历史。
4. **使用方式**:
   - 几何 token:每相机 ray/Plücker 嵌入 + `T_base_cam` + 标称内参;PRoPE-lite 跨视角融合(G3VLA/MVUCF 思路);
   - canonicalization:把图像/EE 状态/动作变换到 canonical 基座/桌面系(WACO 思路);
   - 置信度门控:低置信退回标称外参 + 保守动作/降速;
   - 日志:外参、置信度、重投影误差、`Δt` 写入 I-5⑨ 结构化日志。
5. **训练**:
   - 对外参/基座/时延做域随机化,用「估计值」而非真值训练,匹配部署;
   - 加 wrist/high/FK 重投影一致性损失(MVUCF/I-13);训练时可注入深度/对应几何,部署保持 RGB-only。
6. **接口**:只使用 README 允许的观测键;不请求内外参;校准状态按端口隔离;不改变 T_a。

**与现有方案的差异**
- 多数队伍默认「相机已标定」,只做数据增强;I-21 显式估计并补偿每台机器人的外参/基座/时延,并把几何注入策略表征。
- 与 I-13 的区别:I-13 是身体图式自洽(运动学/镜像/限位),I-21 是相机-机器人-世界的外部标定;两者共享重投影一致性,但估计对象不同。

**技术可行性**
- 高。全部使用现有传感器(RGB+FK),无需标定板/深度;经典几何 + 轻量优化,CPU 可跑;训练侧只需外参随机化与几何辅助损失。

**所需资源**
- 数据:32 任务数据 + 仿真外参扰动;无需新采集。
- 算力:E21 0.5–1 GPU·天(训练增强/消融)+ CPU 标定;在线 <100ms/次。
- 接口:无新增;日志字段扩展。

**落地步骤**
1. 离线统计:32 任务 ×100 段,注入平移 ±2–10cm、旋转 ±1–5°、时延 0–100ms,测 BL-12 动作误差/成功率代理;
2. 实现腕部手眼 + 高位注册 + 桌面锚点;测标定误差/耗时;
3. 训练几何 token/canonicalization;与 BL-12 对比;
4. 低置信回退/门控;真机或仿真 A/B;
5. E21 判定,决定是否默认开启。

**风险**
- 低纹理/遮挡/快速运动导致估计失败;回退标称 + 置信度门控;
- reset/步骤预算未知;优先自然运动,不额外探测;
- 单目尺度歧义;FK 米制运动消歧,多帧;
- 评测 `high` 相机定义未确认;规则问答确认,先按「外部高位」与「头部改名」两种假设做鲁棒训练。

---

### I-22 流匹配加速与平滑(FlowAccel)【P0 · 新增】

**动机**
- F70:官方底座是 4 步 DiT flow;7B VLM + 4 步采样带来延迟;§6 关注延迟波动/动作规律性。
- F71:Δ-flow 单步、GYS 调度、GeoAAC 自适应 horizon 都已在 2026 年给出可复现增益;F69:T_a 固定,不能直接改 horizon。

**设计**
1. **源**:`x_1 = a_{t−1} + σ ε`(Δ-flow);目标速度 `v = a − x_1`;单步 `â = x_1 + v_θ(x_1,0,c)`;高不确定回退 2–4 步。
2. **调度**:GYS 在固定 NFE 下按任务族离线优化 `t_k`;在线查表;4 步回退时用优化表。
3. **时域/承诺**:GeoAAC 用去噪轨迹 prefix 几何变化估计可靠性;T_a 固定,做「内部承诺长度 + 安全填充」:
   - 高置信:执行完整 T_a;
   - 中置信:前缀执行,尾部用减速/保持/上一 chunk 重叠;
   - 低置信:短承诺 + 请求下一 chunk(若 T_a 小)或安全保持。
4. **平滑**:jerk 惩罚、重叠混合、速率限制(I-5④/I-11②);日志记录 NFE、承诺长度、jerk、p99。
5. **接口**:T_a 在 metadata 固定;不返回非法形状;不改变 token/控制空间。

**与现有方案的差异**
- 不是蒸馏小模型;直接在 flow 采样器上做源/调度/时域优化,训练-free 部分可先用,再 LoRA 微调;
- 与 I-10 测试时搜索联动:少步采样让 K 候选搜索在预算内可行;
- 与 I-5 联动:NFE/承诺长度是延迟预算的执行器。

**技术可行性**
- 高。官方 action head 已是 flow;Δ-flow 历史源可先训练-free 试;GYS 只需离线表;GeoAAC 只需去噪轨迹统计。

**所需资源**
- 算力:E22 1 GPU·天(离线回放 + 小样本真机);训练 Δ-flow/LoRA 另计 1–2 GPU·天。
- 数据:32 任务示范中的动作历史;无需新数据。
- 接口:无新增;日志字段扩展。

**落地步骤**
1. 离线回放:1/2/4 NFE × 高斯/历史源 × GYS 表;测 MSE/jerk/p99;
2. 接触丰富子集单独看;确定回退阈值;
3. 真机/仿真 3–5 任务 A/B;
4. 与 I-5 deadline、I-10 K 搜索联调;
5. E22 判定。

**风险**
- 单步损伤接触精度;保留 4 步回退,接触敏感层 FP16;
- 历史源分布偏移;训练时混合高斯/历史源;
- T_a 固定限制自适应;用承诺+安全填充,必要时选小 T_a;
- 调度表过拟合任务;按任务族而非单任务。

---

### I-23 相敏 LoRA 适配策略(PhaseLoRA)【P1 · 新增】

**动机**
- F70:7B VLM + action head;F72:LoRA r=32 饱和、均匀 VLM+AE、视觉全量微调是稳妥配方;PhaseLoRA 证明相位条件化 +12.2pt;LoRA-SP 证明多任务秩自适应 +31.6%。
- P-29:32 任务单策略,接近/接触/运输/放置需要不同适配方向;逐任务专家被禁止。

**设计**
1. **基线**:r=32,均匀 VLM+action expert,视觉编码器全量微调;rank sweep 16/32/64/128;若多任务干扰严重,用 LoRA-SP 秩自适应。
2. **相敏**:`A_t = A_0 + g(φ_t, κ_t) ΔA`,`W' = W + (α/r) B A_t`;`φ_t` 来自 I-1 相位,`κ_t` 来自 I-3 接触/滑移/事件强度;`g` 为小 MLP/门控;只调制 action expert 的 LoRA 左因子(PhaseLoRA 做法),VLM 侧保持静态 LoRA。
3. **任务族 adapter**:抓取-放置、双臂、可变形、工具/关节物体分 K 个 adapter;训练时语言嵌入路由;提交前 TIES/DARE 合并或蒸馏进单一 checkpoint。
4. **与 Δ-flow 联用**:Δ-flow 目标 + LoRA;利用「一个 epoch 超五 epoch」的低成本特性快速迭代。
5. **合规**:提交只有一个 policy class、一个合并后的 checkpoint;不在线切换多模型;adapter bank 仅训练期使用。

**与现有方案的差异**
- 从「静态 LoRA/全量微调」升级为「相位条件化低秩方向 + 任务族合并」;把控制阶段语义注入适配器,而不是让一个静态适配器覆盖所有阶段。
- 与 I-1/I-3 直接联动,不是额外模型。

**技术可行性**
- 高。标准 PEFT;PhaseLoRA 已有公开结果;合并工具成熟;7B 模型单卡可跑 r=32。

**所需资源**
- 算力:E23 1–2 GPU·天(rank/placement/merge 扫描);训练数据 32 任务。
- 数据:无需新增;相位/接触描述符从现有数据统计 + I-3。
- 接口:无新增;提交前合并。

**落地步骤**
1. rank/placement 扫描;确认 r=32 + 视觉全量;
2. 静态 vs 相敏;测 32 任务/五轴;
3. adapter bank 训练 + 合并;测掉点;
4. 与 I-21/I-22 组合;E23 判定。

**风险**
- LoRA 对视角/具身差异容量不足;视觉全量 + I-21 补;
- 相位描述符噪声;弱监督 + 保守门控 + 消融;
- adapter 合并掉点;TIES/DARE + 小学习率修复;
- 单模型合规;合并后再提交,规则问答确认。

---

### I-3 本体接触推断器【P0 · 改写】

- **删除** R8 的「Sim wrist-cam 弱监督」管线(前提错误)。
- **新设计**:腕部相机直接作为近场输入;融合 `gripper_controls`(trigger/squeeze)、EE 位姿、关节电流/力矩(若可得)、视觉滑移;输出 9 状态(`free/contact/slip` × 双臂)联合分布 + 熵;高熵/高滑移概率驱动 I-11⑦ 冻结/限速;接触概率作为 I-23 的 `κ_t` 描述符;标定置信度低时降低接触头权重。
- **差异**:从「离线弱监督补模态」变为「在线腕部近场 + 本体信号融合」;零额外模态假设。
- **资源/风险**:腕部图像分辨率/延迟;接触标签噪声;用数据中的 squeeze/trigger 与视觉滑移弱标签,人工抽检。

### I-6 观测预算【P0 · 改写】

- **删除**「腕部缺失补偿/推理头部-only」。
- **新设计**:4 路相机(high×2 + wrist×2)+ 本体;用 `obs_delta_indices` 选键与时间堆叠;`image_resize` 做非均匀分辨率(高位 240×320,腕部 320×240 或原生 480×640);训练时对 head stereo→high 做视角/外参增强;按任务阶段动态选择腕部权重(接近/接触用腕部,运输用高位);带宽/延迟与精度联合调优。
- **差异**:从「模态缺口」转为「多视角预算与几何对齐」。
- **资源/风险**:评测端 resize 成本;腕部高分辨率带来带宽;用 E21/E22 定标。

### I-13 身体图式自洽与本体不变性【P1 · 改写】

- 保留七机制;第八机制改为**在线三方一致性**:`T_ee_high`(高位观测推导)vs `T_ee_wrist`(腕部观测推导)vs `T_ee_FK`;不再有「wrist 仅训练」;一致性误差作为 I-21 标定置信度与 I-11 门控的信号;训练时加 MVUCF 式深度/对应辅助,部署 RGB-only。
- **差异**: wrist 从「训练时辅助」变为「在线校验/标定锚点」。

### I-5 交互可信度工程【P0 · 深化】

- 九件套保留;新增/强化:
  - **流加速预算**:`deadline_t` 同时约束 NFE/承诺长度/K 候选;
  - **时延标定**:`Δt` 进入历史对齐与 deadline;
  - **标定预算**:reset/前几步的标定开销纳入预算,低置信不阻塞;
  - **日志扩展**:`T_base_cam`、`calib_conf`、`Δt`、`NFE`、`commit_len`、`jerk`、`thermal_state`;
  - 热管理(P-25)保留为子项。
- **差异**:从「延迟/热/日志」扩展为「延迟+时空标定+流采样」的统一预算。

### I-11 块级治理层【P0 · 深化】

- 八机制保留;新增:
  - **标定门控**:`calib_conf < τ` → 降速/短承诺/保守动作;
  - **流不确定门控**:高熵/高几何变异 → 短承诺/回退 4 步;
  - **接口守卫**:T_a 形状、pivot 良构、EE base 系一致性;
  - 决策日志加入 `calib_conf/NFE/commit_len`。
- **差异**:治理对象从动作扩展到「标定/采样/接口」三类不确定性。

### I-1 阶段化再标注【P1 · 微扩】

- 相位时钟 `φ_t` 显式输出;新增**相位描述符**供 I-23:`fine_control = f(|Δa|, jerk, 接触概率)`,`event_intensity = f(接触切换/滑移)`;双臂 `Δφ` 保留。
- **差异**:从「可解释相位」升级为「可消费的适配条件」。

### I-17 动作空间工程【P1 · 微扩】

- EE vs joint 选型(E14)加入**标定鲁棒性**维度:EE base 系依赖 FK/基座标定,joint 依赖关节零位;用 E21 比较;
- `pivot[7]` 无观测:从 `lower_body[15]` + 历史动作 + 平滑先验构造;速率限制/良构性;
- 双参考系(gripper_base/torso)训练时可用,评测只用 base;做参考系增强。
- **差异**:接口语义缺口(P-30)纳入动作空间设计。

### I-20 双臂协调先验包【P1 · 微扩】

- 五件套保留;腕部相机直接输入近场;`Δpose`/lead-lag 相位显式;标定置信度低时退化松耦合;双臂接触联合分布(9 状态)驱动同步。
- **差异**:腕部在线 + 标定感知。

### 继承项(简)

- **I-4′ 检查点感知分层(ER-1)**:P1;语言/子目标分层;E4。
- **I-8 世界模型双腿**:降 P2;WMA/ER-1 仅离线(数据增广/后果验证器/失败挖掘);E17;不在线。
- **I-10 测试时块搜索**:P1;少步 flow 让 K 候选可行;s6 后果头/I-12 一致性;E2/E17/E19。
- **I-12 本体锚定检索**:P1;指令键/任务指纹;reset 预热;E9。
- **I-16 情报与差异化**:P3;监控/任务画像;≤1 人日。
- **I-18 泛化轴工具包**:P1;五轴 + 第六轴(相机/基座/时延) + 轴级记分卡;吸收 I-14 语料协同。
- **I-19 遥操作伪影挖掘**:P1;矫正事件/恢复标签/BC 降权;E16。

### 退役/合并

- I-2、I-9 已退役(R7 前)。
- **I-14 → I-18**(语料协同并入泛化轴工具包,含新数据集)。
- **I-15 → I-3/I-17**(通道不对称蒸馏拆入接触标签与动作空间)。
- **R8 I-3② Sim wrist-cam 弱监督 → 退役**(前提错误)。

---

## 6. 方案、伪代码与推导

### 6.1 CalibFlow-LoRA 在线循环(伪代码)

```python
class CalibFlowLoRAPolicy:
    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.T_a = 8                      # metadata 固定;E22 选 8/16/25
        self.nominal = load_nominal_calib()  # 4 相机标称内参/外参
        self.calib = self.nominal
        self.calib_conf = 0.0
        self.latency = 0.0
        self.prev_action = None
        self.hist = deque(maxlen=8)
        self.phase = 0.0
        self.contact = zeros(9)
        self.thermal = ThermalState()

    def reset(self, obs=None):
        self.calib = self.nominal
        self.calib_conf = 0.0
        self.latency = 0.0
        self.prev_action = None
        self.hist.clear()
        self.phase = 0.0
        self.contact = zeros(9)
        self.thermal.reset()
        # reset 内只做轻量预热/缓存;标定放到自然运动,避免 reset 超时

    def get_action(self, obs):
        # 1) 时延对齐
        obs = align_history(obs, self.hist, self.latency)

        # 2) 时空自标定(必要时更新;自然运动触发)
        if self.need_calib(obs):
            est = self.calibrator.update(
                wrist=(obs["cam_left_wrist"], obs["cam_right_wrist"]),
                high=(obs["cam_left_high"], obs["cam_right_high"]),
                q=(obs["state.left_arm"], obs["state.right_arm"]),
                fk=self.fk, scene_anchor=self.scene_anchor,
                nominal=self.nominal)
            self.calib, self.calib_conf, self.latency = est

        # 3) canonicalization:图像/状态/动作到 canonical 基座/桌面系
        obs_c, state_c, frame_T = canonicalize(obs, self.calib)

        # 4) 相敏 LoRA 的 VLM 编码 + 几何 token
        geom = self.calib.geom_token()          # ray/Plücker + T_base_cam
        tokens = self.vlm.encode(obs_c, obs["language"], geom)

        # 5) 流匹配采样:历史源、少步、GYS 表、相敏 LoRA
        nfe = self.choose_nfe(self.T_a, self.calib_conf, self.thermal)
        a_chunk, info = self.action_head.sample(
            tokens, state_c, prev_action=self.prev_action,
            nfe=nfe, schedule=self.gys_table(task_family(obs["language"])),
            lora=self.phase_lora(self.phase, self.contact))

        # 6) 固定 T_a 下的承诺 + 安全填充
        a_exec = commit_prefix(a_chunk, self.T_a, info,
                               calib_conf=self.calib_conf)

        # 7) 治理:速率/良构/标定/流不确定/pivot
        a_exec = self.governance(a_exec, info, self.calib_conf)

        # 8) 日志(异步)
        self.log(phase=self.phase, contact=self.contact,
                 calib=self.calib, calib_conf=self.calib_conf,
                 latency=self.latency, nfe=nfe,
                 commit=info.commit_len, jerk=info.jerk,
                 thermal=self.thermal.state())

        self.prev_action = a_exec[-1]
        self.hist.append(obs)
        return pack_actions(a_exec, self.token, self.control_space)
```

### 6.2 标定估计器(伪代码)

```python
def calibrate(wrist_imgs, high_imgs, q, fk, nominal, scene_anchor):
    # A. 腕部手眼:多帧 RGB + FK -> T_ee_cam (AX=XB)
    feats = match_features(wrist_imgs)
    T_ee_cam = solve_hand_eye(feats, fk(q), K=nominal.wrist_K)

    # B. 米制场景点:腕部位姿 + FK 三角化
    pts3d = triangulate(feats, T_ee_cam, fk(q), K=nominal.wrist_K)

    # C. 高位/头部注册:PnP + RANSAC + 多帧优化
    T_base_high = register(high_imgs, pts3d, nominal.high_K)

    # D. 桌面/世界锚点:平面/静态点 -> T_world_base
    T_world_base = fit_world_anchor(pts3d, scene_anchor)

    # E. 时延:命令运动与光流/关节互相关
    dt = estimate_latency(feats, q)

    # F. 置信度:内点率 + 重投影误差 + 条件数
    conf = gate(inliers, reproj_err, cond_number)
    return Calib(T_ee_cam, T_base_high, T_world_base, dt), conf, dt
```

> 说明:单目尺度由 FK 的米制运动消歧;无深度/无标定板;低纹理/遮挡时回退标称外参,`conf` 驱动 I-11 门控。

### 6.3 流匹配推导与三个旋钮

标准 flow matching:

```
x_t = (1−t) ε + t a,  ε ~ N(0,I),  t ~ U(0,1)
目标速度 u = a − ε
L_FM = E || v_θ(x_t, t, c) − u ||²
推理: a^(k+1) = a^(k) + Δt · v_θ(a^(k), t_k, c),  Δt = 1/N
```

Δ-flow(history source):

```
x_1 = a_{t−1} + σ ε,  σ 小
u_Δ = a − x_1
单步: â = x_1 + v_θ(x_1, 0, c)
```

GYS:固定 NFE 下选 `{t_k}`,最小化生成 chunk 与示范 chunk 的分布能量距离;按任务族离线求解表。

GeoAAC:对每个 prefix `h`,计算去噪轨迹几何变异 `G(h)`;选累计相对增长超过阈值的最小 `h` 作为可靠 horizon。

**接口映射**:T_a 固定;把 `h` 映射为「承诺前缀」;尾部用减速/保持/上一 chunk 重叠填充,保证返回形状 `(T_a, D)`。

### 6.4 相敏 LoRA

```
W' = W + (α/r) B A_t
A_t = A_0 + g(φ_t, κ_t) ΔA
φ_t: 相位 ∈ [0,1] (I-1)
κ_t: [fine_control, event_intensity, contact_prob, slip_prob] (I-1/I-3)
g: 小 MLP / 门控,输出标量或低秩系数
```

- 只调制 action expert 的 LoRA 左因子(PhaseLoRA);VLM 侧静态 LoRA;
- 训练时弱监督 `κ_t`;推理时由 I-1/I-3 在线给出;
- 提交前把 adapter 合并进 base,保持单一 checkpoint。

### 6.5 接口映射表

| 接口字段 | 选择 | 理由 |
|---|---|---|
| `control_space` | ee 或 joint,二选一 | EE 在 base 系,依赖标定;joint 依赖零位;E14/E21 比较 |
| `obs_delta_indices` | 4 相机 + 双臂/EE/gripper/lower_body/language;腕部堆叠 2–4 帧 | 腕部近场/滑移需要短历史;高位可单帧 |
| `image_resize` | 高位 240×320;腕部 320×240 或原生 | 降带宽/延迟;腕部保精度 |
| `action_chunk_size` | 8/16/25(T_a 固定) | 与底座 chunk 对齐;E22 决定;承诺+安全填充 |
| `pivot` | 从 lower_body+历史+平滑构造 | 无 pivot 观测;良构性守卫 |
| N 端口 | 共享后端 + 每端口状态隔离 | F69;并发/热/显存 |
| §6 | 延迟 p50/p99/抖动、jerk、日志 | 可信度 |

### 6.6 合规检查

- **单策略**:一个 policy class;LoRA/adapter 提交前合并;不在线切换多模型;标定是确定性几何模块,不是独立策略。
- **单 trunk**:Qwen2.5-VL-7B + 一个 flow action head;相敏 LoRA 是同一 head 的参数调制;接触头/相位头为轻量辅助头或确定性后处理。
- **推理计算**:Δ-flow/GYS/GeoAAC 都是采样/后处理;K 搜索是推理时计算;不引入外部在线大模型。
- **离线工件**:WMA/ER-1 只离线;数据增广/伪影挖掘/检索索引/调度表/校准表均离线。
- **许可**:UnifoLM-VLA-0 为 CC BY-NC-SA 4.0;提交前核对规则;备选 π0.5/GR00T/SmolVLA。

---

## 7. 实验设计与预期结果(E21–E23,待跑)

### E21 标定探针(0.5–1 GPU·天 + CPU)

**目的**:验证 A19/A22;确定 I-21 的默认开关与回退阈值。

**设计**
- a) 离线注入:32 任务 ×100 段;平移 ±2/5/10cm、旋转 ±1/3/5°、时延 0/20/50/100ms、内参 ±2%;比较 BL-12(标称)、BL-12+自标定、BL-12+几何 token+canonicalization;
- b) 腕部消融:BL-13(去腕部)vs BL-12,测接触丰富子集;
- c) 估计器:手眼/高位注册/时延误差、内点率、耗时;低纹理/遮挡子集;
- d) 训练增强:用估计值 vs 真值训练,测部署一致性。

**指标**:动作 MSE/成功率代理、标定误差、重投影误差、耗时、reset 开销。

**判定**:A19 成功 = 平均成功率代理 +≥5pt 或动作误差 −≥20%,耗时 <100ms;A22 成功 = 去腕部 −≥5pt。否则 I-21 降级为仅训练增强。

### E22 流匹配探针(1 GPU·天)

**目的**:验证 A20;确定 NFE/T_a/回退策略。

**设计**
- a) 离线回放:1/2/4 NFE × 高斯/历史源 × GYS 表;测 MSE/jerk/p99;接触段单独;
- b) 承诺策略:固定 T_a=8/16/25;高/中/低置信的承诺+安全填充;测尾部坏动作率;
- c) 真机/仿真 3–5 任务 ×20 trials;A/B BL-12 vs FlowAccel;
- d) 与 I-5 deadline、I-10 K 搜索联调。

**指标**:成功率、步骤分、p50/p99 延迟、jerk、回退率、接触段成功率。

**判定**:A20 成功 = p99 −≥30%、jerk −≥2×、成功率损失 ≤1pt;否则保留 4 步+GYS,仅用承诺策略。

### E23 LoRA 探针(1–2 GPU·天)

**目的**:验证 A21;确定 rank/placement/相敏/合并方案。

**设计**
- a) r∈{16,32,64,128};均匀 vs AE-heavy/VLM-heavy;冻结 VLM vs 视觉全量;
- b) 静态 vs 相敏(PhaseLoRA);弱监督 vs 人工 `κ_t`;
- c) 任务族 adapter bank + TIES/DARE 合并;测合并掉点;
- d) 32 任务/五轴平均成功率、步骤分、干扰矩阵;与 I-21/I-22 组合。

**指标**:平均成功率、步骤分、训练显存/时间、合并掉点、接触丰富子集。

**判定**:A21 成功 = 相敏比静态 +≥3pt,合并掉点 ≤0.5pt;否则只用静态 LoRA r=32。

### E24 组合消融(可选,0.5 GPU·天)

- BL-12 + I-21 / I-22 / I-23 单开与全开;验证 A23;输出各模块贡献与交互;决定主提交配置。

---

## 8. 统一部署架构 v9(单模型合规视图 + 标定/流/日志)

```
【云侧 · 离线一次性】
  32 数据集(约 32000 段,169h) + 263 数据集中的辅助数据
  → E10 通道审计(4 相机/EE 双参考系/pivot/gripper_controls)
  → I-19 伪影挖掘(恢复三元组/BC 降权/风格)
  → I-1 阶段再标注(φ_t;fine_control/event_intensity 描述符)
  → I-3 接触/滑移标签(腕部近场 + squeeze/trigger + 视觉滑移)
  → I-18 五轴+第六轴(相机/基座/时延)增强 + 轴级记分卡
  → I-21 训练增强(外参/基座/时延随机化;几何辅助/MVUCF)
  → I-23 LoRA 训练(r=32;相敏;任务族 adapter)→ 合并为单 checkpoint
  → I-22 调度表/Δ-flow 微调/承诺阈值
  → 量化校准(E19b)/工件打包

【边缘 · 在线】(评测机旁;N 端口共享后端;每端口状态隔离)
reset():
  指令嵌入缓存 + 任务指纹 + I-12 检索预热 + I-5 热重置
  (标定不在此处强制;自然运动触发)

get_action(obs):
  时延对齐(I-21 Δt) → 时空自标定(I-21,低置信回退)
  → canonicalization → 4 相机观测预算(I-6)
  → Qwen2.5-VL-7B + 相敏 LoRA(I-23)
  → flow action head:Δ-flow/GYS/NFE 选择(I-22)
  → 承诺前缀 + 安全填充(固定 T_a)
  → 治理(I-11:速率/良构/标定/流不确定/pivot/双臂同步)
  → 结构化日志(I-5⑨:calib_conf/Δt/NFE/commit/jerk/thermal)
  → action chunk + meta.token
§6 统计:延迟 p50/p99/抖动、jerk、动作规律性、标定置信度分布
```

**合规**:单 policy class、单 trunk、单合并 checkpoint;标定为经典几何/优化;LoRA 合并;流采样为推理计算;世界模型仅离线。

---

## 9. 优先级矩阵 v9

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | **I-21 标定感知多视角几何(新)** | 高(F67/F73) | 高(跨机器人/视角系统性变量) | 低中 | E21 |
| P0 | **I-22 流匹配加速/平滑(新)** | 高(F70/F71) | 高(延迟/抖动/步骤分) | 中 | E22 |
| P0 | I-3 腕部接触/滑移推断(改写) | 高(F67/F68) | 高(接触丰富任务) | 低 | E21/E22 |
| P0 | I-5 交互可信度(九件套+流/时延) | 高(§6) | 高(可信度/延迟) | 低 | E19/E22 |
| P0 | I-6 观测预算(4 相机/分辨率/堆叠) | 高 | 中高(延迟-精度) | 低 | E21/E22 |
| P0 | I-11 治理层(标定/流/接口门控) | 高 | 高(稳定性) | 极低 | E3 |
| P1 | **I-23 相敏 LoRA(新)** | 中高(F72) | 高(多任务/接触) | 中 | E23 |
| P1 | I-13 身体图式(在线 wrist+high+FK) | 中高 | 高(一致性/标定) | 低 | E21 |
| P1 | I-1 阶段化再标注(描述符) | 高 | 高 | 低 | — |
| P1 | I-17 动作空间(EE/joint/pivot) | 中高 | 高 | 中 | E14/E21 |
| P1 | I-20 双臂协调(腕部/标定) | 中高 | 高(三大任务类) | 低 | E18 |
| P1 | I-18 五轴+第六轴增强 | 高 | 高 | 低中 | E15 |
| P1 | I-19 伪影挖掘 | 高 | 中高 | 极低 | E16 |
| P1 | I-10 测试时搜索(少步联动) | 高 | 中高 | 中 | E2/E22 |
| P1 | I-12 检索记忆库 | 中高 | 高 | 低 | E9 |
| P1 | I-4′ 检查点分层(ER-1) | 中高 | 高 | 中 | E4 |
| P2 | I-8 世界模型双腿(离线) | 中 | 中(增广/验证器) | 中高 | E17 |
| P3 | I-16 情报与差异化 | 高 | 中 | ≤1 人日 | — |

变化 vs R8:I-21/I-22/I-23 新增;I-3/I-6/I-13 改写;I-14/I-15 合并;I-8 降 P2;I-5/I-11/I-1/I-17/I-20 深化。

---

## 10. 风险登记簿 v9(增量)

| 风险 | 影响 | 缓解 |
|---|---|---|
| 标定估计低纹理/遮挡失败 | I-21 | 多帧/RANSAC;回退标称;`calib_conf` 门控;降速 |
| reset 时间/步骤预算未知 | I-21 | 自然运动标定;不额外探测;记录开销;规则问答 |
| 单目尺度歧义 | I-21 | FK 米制运动消歧;多帧;已知内参 |
| `high` 相机定义未确认 | I-21 | 规则问答;按外部/头部两种假设鲁棒训练 |
| Δ-flow 单步损伤接触 | I-22 | 2–4 步回退;接触敏感层 FP16;E22 门控 |
| T_a 固定限制自适应 | I-22 | 承诺前缀+安全填充;选小 T_a;不违反形状 |
| 相敏 LoRA 描述符噪声 | I-23 | 弱监督+人工抽检;保守门控;消融 |
| LoRA 容量不足/合并掉点 | I-23 | 视觉全量;r 扫描;LoRA-SP;TIES/DARE;小学习率修复 |
| adapter bank 被判多模型 | I-23 | 提交前合并;规则问答;只保留单 checkpoint |
| 官方底座 CC BY-NC-SA | 合规 | 核对规则;备选 π0.5/GR00T/SmolVLA |
| 榜单/规则未公开 | 策略 | 不把<30%当事实;按硬约束设计;runs 上线监控 |
| 评测延迟/抖动被 §6 捕获 | I-5/I-22 | deadline/少步/日志/热管理;E19/E22 |
| 腕部高分辨率带宽 | I-6 | 非均匀 resize;按阶段权重;E22 定标 |
| 世界模型离线成本/许可 | I-8 | 仅离线;gated 申请;不阻塞主线 |
| 数据伪影/风格不一致 | I-19/I-18 | 伪影检测/降权/风格分层;轴级记分卡 |

---

## 11. 下轮迭代议程

1. **E21 标定探针**:离线扰动 + 估计器 + 腕部消融;判定 A19/A22;决定 I-21 默认开关。
2. **E22 流匹配探针**:NFE/源/调度/承诺;判定 A20;决定 T_a/回退。
3. **E23 LoRA 探针**:rank/placement/相敏/合并;判定 A21;决定提交配方。
4. **E24 组合消融**:I-21/I-22/I-23 单开/全开;判定 A23;输出主提交配置。
5. **继承闸门**:E19 可信度(热/延迟)、E16 伪影、E18 双臂、E17 世界模型离线;E20 退役(并入 E21)。
6. **通道**:规则问答(high 相机定义、N、reset 时限、LoRA bank 合规、许可)、runs/leaderboard 上线监控、HF 新数据监控、Google Patents/GitHub 监控。
7. **按探针结果修剪**:A19 失败→I-21 降训练增强;A20 失败→回退 4 步+GYS;A21 失败→静态 LoRA;A22 失败→重评腕部;A23 失败→按模块回退。

---

## 12. 结论与押注

**本轮最重要的事实修正**:腕部相机存在,且是评测一等输入;R8 的「腕部缺失/Sim 弱监督」线全部退役。**真正的系统性变量是标定**:评测不提供内外参、N 台机器人、训练/评测视角命名不一致。

**当前最值得押注的一句话**:最值得押注的是 **I-21 标定感知的多视角几何层**——用腕部相机+FK+静态锚点做时空自标定与 canonicalization,直接命中跨机器人/视角这一系统性瓶颈;I-22(Δ-flow 少步/自适应承诺)与 I-23(相敏 LoRA)是它的两个倍增器,E21–E23 三个探针下轮定生死。
<!-- ARTIFACT:END -->