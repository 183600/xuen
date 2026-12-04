<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B15（灵感循环 · 真机评测 / 多视角视觉 / 轨迹优化）

**本轮随机灵感词**：真机评测、多视角视觉、轨迹优化

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解（unibot.unitree.com，本轮四页复核无变化见下）。用户提示的 `HuggingFace unitreerobotics/unibot-v1-challenge` 单数据集仓库 API 实为 404——官方链接是 collection「unibot-v1-challenge-dataset」，32 任务集事实仍以 B13/B14 核实的 G1_Dex1_*（2026-10-14 批）为准。灵感循环顺延编号 UB-B15；B14 的 ARGO 子线（BOT/DM/EMB + OMS/EMF/BCA/PGT/RTC/MFD/SSM/CBF）整体继承，本轮开启「METEOR」子线：**执行闭环的三条注入路径**——多视角视觉 = 感知升级（MVC）、轨迹优化 = 动作升级（STO）、真机评测 = 评测纪律（RME）。

**本轮定位**：B14 建成了「结构闭环」——DM 离线挖结构 → BOT 运行时守护结构 → EMB 实验校准结构。但栈仍有三层缺口，恰被本轮三个灵感词一一命中：①**感知只有 2D 语义**——OMS 靠单目检测 + 先验抬升、CBF 只有 bbox 半径，而评测协议 §2 本来就提供 4 路相机（头左右 + 双腕），端到端方案把它们压进网络里平均掉了；②**动作只有「意图」**——base 输出的 8 步 chunk 直接经 RTC/CBF/OTG 后发，没有显式的可行性/平滑/块间连续优化，碰倒物体=步骤分损失；③**评测缺运行时纪律**——EMB 是「评测前」的实验纪律，而 §6 把「每步响应延迟及其波动性、返回动作的统计规律」写进了可信度评估，评测时缺一个预检-台账-统计门的常驻机制。三者闭成一条执行管线：**MVC 给 OMS/CBF 更准的 3D 状态 → STO 把 chunk 变成可行平滑轨迹 → RME 保证这一切在真机评测协议下可信**。

**检索核实与对 B14 的补充/修正**（全部 2026-12-04 检索）：

1. 官网四页复核（index/challenges/leaderboard/runs）：32 任务 / 32000 episodes / 169h 不变；提交流程七步不变；leaderboard 与 runs 仍 Coming Soon——对手情报（完整评测视频）仍不可得，「榜首 <30%」仍是用户先验（未核实）。
2. **（新，关键）提交仓库 git 全史**（HTML 抓取，绕过 API 限流）：unibot_submission 仅 2 个 commit——2026-07-10 first commit；2026-08-21 version 2「支持观测跳帧堆叠、评测端图像缩放、图像传输序列化改造」。README §2 的 obs_delta_indices/image_resize/msgpack 语义都来自 v2；**8-21 后零变更**——接口契约完全稳定，B14 结论维持。
3. **（新，关键）§2 观测目录复核**：评测 obs 目录本身含 4 路相机——cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist，全部原生 [480,640,3] RGB；而 example_policy.py 只声明 3 路（cam_right_high 未声明）。与数据集侧「head_stereo_left/right + wrist_left/right」对照：**评测给的是同款双目头 + 双腕的多视角配置**（左右 high 即双目对为推断，待 e-B1501 对极验证）。「多视角」是协议免费给的，只是没人显式消费。
4. **（新）§6 复核原文确认**：评测全程记录每步 get_action 延迟与内容，「每步响应延迟及其波动性、返回动作的统计规律」可能随成绩一并公示——动作统计是显式的评分/可信度对象，动作统计工程是条款而非玄学。
5. GitHub REST API 本轮两次限流（org repos 列表未刷新）；B14 的 F4 修正（unifolm-vla push=2026-01-29 等）无新证据推翻，维持。
6. **（新）HF 数据生态增量**：unitree_sim_isaaclab_usds（2026-12-03，Apache-2.0，modality:3d+image，imagefolder 格式，1.34GB assets.zip，README 仅 3 行）——官方首个公开仿真资产，内容待解包确认；若为 Isaac Lab 仿真数据可作 sim-to-real 训练补充（情报项，本轮不动）。另补录 B14 未单列的 G1_WBT_SMPL_{Brainco,Inspire}_* 全身移动操作数据批次（11-07/11-08）——同为训练资产，非挑战 32 任务集。
7. **（新）HF 模型家族全貌**（8 个）：UnifoLM-WLA-1.0-Base（09-28）、WMA-0-Dual/0-Base（09-13，world-model-action）、ER-Flow/ER-1（09-11）、VLA-Libero/VLA-Base/VLM-Base（03-06）。base 候选情报：WLA-1.0 仍是最新最大官方 base。
8. 规则手册（feishu）仍登录墙；collections API 枚举失败（返回无关内容），collection 内 32 任务清单本轮未能程序化枚举。

**直觉与动机**：

1. **多视角视觉 → MVC（Multi-View Consistency）**：评测协议给双目头 + 双腕四视角，数据 schema（B14 F7）给 torso 系 ee 位姿——两者拼成「免训练 3D 感知升级包」：①离线从 32k 演示挖标定资产（立体内外参、手眼外参、头-躯干外参——DM 的第三用途：标定挖掘）；②在线校正双目 → SGBM → 真实立体深度（CBF 从「bbox 半径」升级为「点云半平面」，避碰质变）；③腕相机手眼在线 EKF 自标定（OMS 地标当标定场，应对 mount 漂移）；④跨视角交叉验证——头视角被手臂遮挡时腕视角接管、单视角消失而腕视角确认=掉落/挪动证据（EMF 免费事件源）。
2. **轨迹优化 → STO（Short-horizon Trajectory Optimizer）**：base 的 chunk 是「意图」不是「轨迹」。STO 把每个 8 步 chunk 当参考解一个 ~1ms 稠密 QP：分相位跟踪 + 加加速度平滑 + 块间 C¹ 连续 + CBF 半平面（含 BOT 已 placed 资产 keep-out 球——B14 记忆记账首次获得几何执行力）+ DM per-phase 速度包络 + 夹爪时机约束（闭合时 ee 必须慢——抓空主因之一）。成功率（可行）、步骤分（少碰倒）、§6 统计（jerk 有界且类人）三点同时受益，全 base 通用、零训练。
3. **真机评测 → RME（Real-Machine Evaluation discipline）**：评测是网络服务不是离线基准——§5 的 N 连续端口/并发/状态隔离、§6 的延迟与动作统计都是「评测即工程」的条款。RME 四件事：episode 预检（帧到达/曝光/ee FK 有效率/立体健康/token 双处）+ 降级矩阵；延迟台账（p50/p95/p99，warm-up 消毛刺）；动作统计对齐（与 DM 人类演示分布比 JS 散度——DM 第四消费方）；发布门（EMB 回归绿 ∧ 预检绿 ∧ 统计门 ∧ 延迟门 → 才提交）。

**直觉核心洞见**：

- **多视角是协议自带的，标定数据是免费的**：32k 演示里的 torso 系 ee 位姿就是标定真值锚点；别人拿数据训策略，我们把数据再当「标定靶场」用一次。
- **chunk 是意图，轨迹才是交付物**：端到端方案把平滑性/可行性交给低层执行器兜底；谁把可行性显式写进 chunk 后处理的凸优化里，谁白拿步骤分。
- **§6 是出题人把「可信度」写进了规则**：延迟台账 + 类人动作统计，既是合规也是稳定器——它约束所有提交者，做得好的就是差异化。

**形式化骨架**：STO = 严格凸 QP（跟踪 + Δ²/Δ³ 平滑 + 块间连续项；约束 = CBF 半平面 ∩ 速度包络 ∩ 工作空间盒 ∩ 夹爪时机），唯一解 = 到可行集的最近投影，jerk 有上界；MVC = 立体深度误差 δz≈z²δd/(Bf)（标定挖掘定 B,f）+ 手眼 EKF（OMS 地标为标定场、激励可观测）；RME = D_JS(P_act‖P_human^DM) 统计门 + 延迟分位数台账。

**最大风险 R-B1501**：cam_left/right_high 即数据集 head_stereo 左右目是**推断**，且低纹理/反光桌面立体深度会失效 → e-B1501 先用对极残差裁决配对假设；运行时健康门控（纹理熵/有效视差比/左右一致性），不达标自动回退 mono + dm.scales 半径（= B13 行为，无净损失）。次级风险 R-B1502：STO 过平滑滞后 base 意图 → per-phase 权重 + EMB 配对 A/B + 一键回退 OTG。

**修剪**：B13 OTG → 吸收进 STO（tail-hold 为回退路径）；B12「立体蒸馏」backlog → 并入 MVC 免训练路线（去 GPU 依赖）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B15 产物：METEOR —— 多视角证据 × 短时程轨迹优化 × 真机评测纪律

> 承接 UB-B14（ARGO）。本轮新增 3 个核心点（IP-B1501 MVC / IP-B1502 STO / IP-B1503 RME），升级 4 个继承点（PGT→v3、OMS→v2、CBF3D→点云版、DM→+标定挖掘+统计参照），合并/吸收 2 个旧点（OTG→STO 回退路径；B12 立体蒸馏→MVC 免训练路线）。B14 BOT/DM/EMB 主线维持。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | 官网四页复核不变：32 任务/32000 episodes/169h；提交流程（注册→登录→提交模型→申请测试→本地部署 API→自动连真机→成功率+步骤分实时上榜）不变；leaderboard/runs 仍 Coming Soon | unibot.unitree.com（index/challenges/leaderboard/runs.html） | 2026-12-04 |
| F2 | **unibot_submission git 全史仅 2 commits**：2026-07-10 first commit；2026-08-21 v2「观测跳帧堆叠 + 评测端图像缩放 + 传输序列化改造」；其后零变更——接口契约稳定 | github.com/unitreerobotics/unibot_submission/commits/main（HTML 抓取） | 2026-12-04 |
| F3 | README §1-§6 复核一致；**§2 obs 目录含 4 路相机**（cam_left/right_high + cam_left/right_wrist，原生 480×640 RGB）；§3 control_space=joint/ee 互斥、chunk=T_a；§5 N 连续端口 8765..8765+N−1（数量必须恰为 N，并发+状态隔离）；§6 每步延迟及波动、返回动作统计规律可能随成绩公示 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 2026-12-04 |
| F4 | example_policy.py 复核：只声明 3 路相机（**cam_right_high 未声明**）；图像栈 [-10,-5,-2,0]、lower_body [-4,-2,0]、image_resize {cam_left_high:[240,320], cam_left_wrist:[128,128]}、chunk=8 | 同上 example/example_policy.py | 2026-12-04 |
| F5 | GitHub REST API 限流（org repos 未刷新；B14 F4 unifolm 修正无新证据推翻，维持） | api.github.com | 2026-12-04 |
| F6 | **新仿真资产**：unitree_sim_isaaclab_usds（2026-12-03，Apache-2.0，modality:3d+image，imagefolder，assets.zip 1.34GB，README 仅 license，downloads 3219）——内容待解包 | HF datasets API + tree | 2026-12-04 |
| F7 | HF 数据生态补录：G1_WBT_SMPL_{Brainco,Inspire}_* 全身移动操作批次（2026-11-07/11-08）；G1_Dex1_*/G1_Brainco 批次与 B14 一致；**挑战 32 任务集（10-14 批）未变** | HF datasets API（lastModified 排序 limit=50） | 2026-12-04 |
| F8 | HF 模型家族 8 个：UnifoLM-WLA-1.0-Base(09-28)、WMA-0-Dual/0-Base(09-13)、ER-Flow/ER-1(09-11)、VLA-Libero/VLA-Base/VLM-Base(03-06)——base 候选情报 | HF models API | 2026-12-04 |
| F9 | `unitreerobotics/unibot-v1-challenge` 单数据集 API 404/401；官方实为 collection「unibot-v1-challenge-dataset」；collections API 枚举失败（返回无关内容） | HF API | 2026-12-04 |
| F10 | 「榜首成功率 <30%」仍为用户先验，未核实（榜单 Coming Soon） | — | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1501 MVC：多视角一致性引擎（Multi-View Consistency）

**一句话**：把评测协议自带的「双目头 + 双腕」四视角（F3/F4）与 32k 演示的 torso 系 ee 真值锚点（B14 F7）接成一条免训练 3D 感知管线——离线挖标定，在线出深度/可见性/手眼健康，喂养 OMS/CBF/PGT/EMF/RME 五个消费方。

```
离线一次（DM 管线扩展, 16 核 ~2h, 推断）:
  对 32 子集抽样 episodes:
    静态段帧对 → 特征匹配 → 立体标定 (K_L, K_R, R, T, 基线 B)
    torso 系 ee FK 轨迹 ↔ 头/腕视角观测 → 手眼外参/头-躯干外参 (AX=XB 批式)
    质量门: 重投影残差分位; 产出 calib_assets/{stereo, hand_eye, head_pose, f}
    （标定挖掘 = DM 第三用途; 32k 演示就是标定靶场）

在线每 chunk (Algorithm MVC-Update):
  1. 立体深度: 校正(cam_left/right_high @ [0], 用挖掘标定) → SGBM → 视差 → 深度
     质量门: 纹理熵 / 有效视差比 / 左右一致性 → conf_st
     conf_st < θ → mono 回退（bbox + dm.scales 半径 = B13 行为, 无净损失）
  2. 手眼 EKF: 状态 E_w(6); 测量 = OMS 已确认地标在腕相机重投影残差
     激励度量 ρ_exc(方向余弦张成) < 阈值 → 冻结更新（防发散）
  3. 跨视角交叉验证: 每地标 l → 投影三视角(head L/R + wrist 可用时)
     可见集 V(l) + per-view 置信; 单视角消失 ∧ 腕视角确认 → 掉落/挪动证据 → EMF
     头视角遮挡预测: ee FK 投影为遮挡代理 → 该区域置信转腕视角
  输出: obstacle_pts(桌面 ROI 内降采样点云), V(l), conf, E_w 健康
```

**消费方**：OMS-v2（视角置信更新地图）、CBF3D（点云半平面，半径回退）、PGT-v3（ROI/测高/健康）、EMF（跨视角消失=事件证据）、RME（立体健康入预检）。

**动机**：CBF3D 现在只有 bbox 半径——立体点云给真 3D 避碰；遮挡是桌面任务误检主因之一——跨视角验证免费解决；mount 漂移无法离线标死——在线 EKF 兜住。

### 1.2 IP-B1502 STO：短时程轨迹优化器（Short-horizon Trajectory Optimizer）

**一句话**：base 的 8 步 chunk 是「意图」不是「轨迹」——STO 把每个 chunk 当参考，解 ~1ms 稠密 QP 输出可行平滑块：分相位跟踪 + jerk 平滑 + 块间 C¹ 连续 + CBF 半平面（含 BOT placed keep-out）+ DM 速度包络 + 夹爪时机。

```
Algorithm STO-Solve (每 chunk, 预算 ≤2ms):
输入: 参考块 r_1..r_H (ee 绝对位姿目标 + 夹爪), H=8 (chunk_size, F3/F4)
      已执行尾部 (x̄_1, Δx̄_1) ← 上一块最后 2 waypoint
      障碍球 {(c_j, ρ_j)} ← OMS 地标(dm.scales) + BOT placed 球 + MVC 立体点云聚类
      速度包络 v̄(phase) ← DM per-phase p95; 夹爪时机 v_grip ← DM grasp 统计
变量: x_1..x_H ∈ R³ (+ 旋转增量 u_i 线性化)
min  Σ w_i(phase)||x_i − r_i||² + λ_R Σ||u_i||²
   + λ2 Σ||Δ²x_i||² + λ3 Σ||Δ³x_i||²
   + λ_c (||x_1 − x̄_1 − Δx̄_1||² + ||Δx_1 − Δx̄_1||²)
s.t. CBF 半平面(2 次扫掠线性化): n_ijᵀ(x_i − c_j) ≥ ρ_j + margin
     ||x_i − x_{i−1}|| ≤ v̄(phase)·Δt      （DM 包络, Δt 运行时实测）
     工作空间盒(OMS 桌面 ROI); ||u_i|| ≤ κ_max（旋转步长帽）
     夹爪时机: toggle_i ⇒ ||x_i − x_{i−1}|| ≤ v_grip·Δt
     （违反时默认放慢 ee 而非改夹爪序列——修改最小化原则）
求解: 稠密 QP(OSQP, warm start, 2×CBF 扫掠)
回退: 逐点速度钳制 + CBF 球投影 + tail-hold（= B13 OTG 行为零损失保留）
输出: 平滑可行块
```

**接口契约（防多级过滤冲突）**：STO=可行性整形（上游）、CBF=最后一级安全、BCA=协议层；每级过滤归因入日志（R-B1503 缓解）。

**与 B14 的耦合**：BOT memory 的 placed 集合 → STO keep-out 球（结构记账首次获得几何执行力）；SSM phase → 跟踪/平滑权重与包络分相位；DM → 包络/时机/（恢复片段的）重抓偏移先验。

### 1.3 IP-B1503 RME：真机评测纪律（Real-Machine Evaluation discipline）

**一句话**：评测是网络服务（§5 N 端口/并发/状态隔离、§6 延迟与动作统计）——RME 做预检、降级、台账、统计门四件事，并给出发布门。

```
preflight (reset 时, 异步, 预算 ≤3 步):
  warm-up: 假观测推理 1 次(预编译/预分配); N 端口本机 listen 自检(8765..8765+N−1)
  检查: 帧到达/时间戳间隔; 曝光/模糊; ee FK 有效率(F7 recomputed_ee_valid 启示);
        关节盒; 立体健康(对极残差+有效视差比); token 双处就绪(F3 §4)
  降级矩阵: 立体差→mono+dm.scales; 腕相机死→视图集收缩;
            FK 无效突发→BCA 跳对约束; 延迟毛刺→RTC 集成降档
每步: 台账 {t_infer, t_wrap, ‖Δp‖, jerk, gripper toggle, pause}
每 episode 汇总: p50/p95/p99; D_JS(P_act || P_human^DM) per task-family
发布门: EMB 回归绿 ∧ preflight 绿 ∧ D_JS<θ_6 ∧ 延迟 p99<deadline → 才提交
部署: 默认 per-port 独立进程(README §5 称最稳健); 资源紧时共享后端+并发/状态隔离
```

**合规立场（R-B1504）**：只做真实平滑（STO）与延迟稳定（warm-up/缓冲/无 GC 停顿），不触碰上报通道；台账全程透明可审计。

### 1.4 继承点升级

1. **OTG → 吸收进 STO**：tail-hold 成为 STO 失败回退路径（B13 行为零损失）。
2. **PGT-v2 → v3**：+立体深度通道、per-landmark 可见集、外参/健康门控输入。
3. **OMS → v2**：per-landmark 视角置信（跨视角重投影残差）；障碍点云输出。
4. **CBF3D → 点云版**：立体障碍点 → 半平面约束优先，dm.scales 半径回退。
5. **DM → 第三/第四用途**：标定挖掘资产（MVC）；正常动作统计参照（RME 的 D_JS 分布）。
6. **EMB → +RME 发布门**：回归绿 ∧ 预检绿 ∧ 统计门 ∧ 延迟门四条件。
7. B14 BOT/EMF/BCA/RTC/MFD/SSM：维持（BCA 消费 ee 无效帧条款不变）。

## 2. 集成：PolicyWrapper v5

```python
class MeteorPolicy:
    def __init__(self, base_policy, assets="dm_assets/", calib="calib_assets/"):
        self.base = base_policy
        self.pgt = PGTv3(calib=calib)      # v3: 立体深度/可见集/外参健康
        self.mvc = MVC(calib=calib)        # IP-B1501: 立体+手眼EKF+交叉验证
        self.oms = OMSv2(prior=assets)     # 视角置信 + 障碍点云
        self.emf = EMF(); self.bca = BCA()
        self.mfd = MFD(ref=assets); self.ssm = SSM()
        self.cbf = CBF3D(radii=assets)     # 点云半平面优先, 半径回退
        self.sto = STO(envelopes=assets)   # IP-B1502: 吸收 OTG
        self.rtc = RTC(); self.bot = BOT(dm=assets)
        self.rme = RME()                   # IP-B1503: 预检/台账/统计门

    @property
    def metadata(self):
        m = dict(self.base.metadata)       # 收窄透传同 B14
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.lower_body": [-4, -2, 0],
            "observation.images.cam_right_high": [0]}   # MVC 立体对右目(F4)
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high":  [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [128, 128]}
        return m

    def get_action(self, obs):
        self.rme.tick_begin(obs)           # 台账+在线检查(异步不阻塞)
        m  = self.pgt.update(obs)          # v3: +立体深度/可见集
        mv = self.mvc.update(obs, m)       # 手眼EKF/交叉验证/障碍点
        mp = self.oms.update(m, obs, mv)   # 地图+map-diff(视角置信)
        f  = self.mfd.residuals(obs, mp, self.rtc.pending)
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health)
        self.bca.sync(mp, e)
        d  = self.bot.tick(mp, e, self.ssm.phase)
        c, u = self.ssm.update(mp, e, hint=d.stage_hint)
        if e or d.diverge: self.rtc.invalidate()
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=2 * self.rtc.p95)
        chunk = self.sto.solve(chunk, mp, d, mv,      # QP 整形
                               placed=self.bot.placed_set(),
                               phase=self.ssm.phase)
        chunk = self.cbf.filter3d(chunk, mp, points=mv.obstacle_pts)
        chunk = self.bca.filter(chunk, obs, valid=self.pgt.ee_valid)
        self.rme.tick_end(chunk, obs)      # 动作统计/延迟入账
        return chunk                       # OTG tail-hold 已内化于 STO 回退

    def _infer(self, obs, c, u):
        return self.rtc.ensemble(self.base.get_action(obs, context=(c, u)))

    def reset(self):
        self.rme.preflight()               # warm-up + 预检(异步)
        for mod in (self.mvc, self.oms, self.emf, self.bca, self.mfd,
                    self.ssm, self.rtc, self.bot, self.cbf, self.sto):
            mod.reset()
        self.pgt.reset_episode(); self.base.reset()   # 官方语义(F3/F4)
        return {"ok": True}
```

## 3. 形式化

**定义 4（STO）**：J(x)=Σ w_i||x_i−r_i||² + λ_RΣ||u_i||² + λ2Σ||Δ²x_i||² + λ3Σ||Δ³x_i||² + λ_c(||x_1−x̄_1−Δx̄_1||²+||Δx_1−Δx̄_1||²)；可行集 F = CBF 半平面 ∩ 速度球(v̄·Δt) ∩ 工作空间盒 ∩ 夹爪时机 ∩ 旋转帽。

**命题 4（唯一性与 jerk 上界）**：F 凸、J 严格凸（w_i>0, λ2,λ3>0）⇒ x* 唯一；若参考块 r∈F 则 x*=r（跟踪零损失）。对任意可行 x，‖Δ³x_i‖∞ ≤ 2·v̄(phase)/Δt（速度球约束的差分推论，半形式化）⇒ STO 输出 jerk 有界且落回 DM 包络支撑集 → §6 统计有界。□（数值验证留 e-B1502）

**定义 5（立体深度误差）**：z=Bf/d ⇒ δz=z²·δd/(Bf)。标定挖掘估计 (B,f)（推断：G1 头双目 B~6cm、f~300px @240×320）；z=0.6m、δd=0.5px ⇒ δz≈1cm 量级——满足桌面 CBF 需求；不达标即门控回退。□（参数实测留 e-B1501）

**定义 6（手眼在线标定）**：状态 E_w∈SE(3)（腕相机←夹爪），测量 z_l,t=π(K·(E_w⊕p_l^base))−u_l,t，p_l^base 取 OMS 已确认地标（标定场）；EKF 标准更新，激励度量 ρ_exc=地标方向余弦张成维数。

**命题 6（可观测性条件，半形式化）**：滑动窗口内地标方向张成 ≥4 维且 ee 姿态变化 ≥2 轴 ⇒ E_w 六维可观测；reaching 阶段自然满足；RME 监控 ρ_exc，不满足冻结更新（先验协方差下限防发散）。□

**定义 7（§6 统计距离）**：D_JS(P_act‖P_human^DM)，维度 {‖Δp‖, jerk, gripper toggle rate, pause ratio}，per task-family；门限 θ_6 取 DM 跨演示分位（如 p75，e-B1503 校准）。

**命题 7（构造性 §6 满足，半形式化）**：STO（jerk 有界 + 速度 ∈ DM 包络支撑集）∧ RME 台账（p99 ≤ deadline 且稳定）⇒ D_JS ≤ θ_6 可达。□

## 4. 复杂度

| 模块 | 耗时 | 硬件 |
|---|---|---|
| MVC 立体（校正+SGBM @240×320） | 4-10ms（推断） | CPU |
| MVC 手眼 EKF + 交叉验证 | <0.5ms | CPU |
| STO QP（H=8, 2 次扫掠, warm start） | 0.5-2ms | CPU |
| RME 台账 | <0.2ms/步 | CPU |
| B14 栈（PGT/OMS/EMF/MFD/BCA/CBF/BOT） | 12-19ms | CPU |
| base 推理（RTC 集成） | 50-150ms | GPU |

每 get_action 增量 ≈6-13ms，wrapper 总开销 ≈ base 推理的 10-20%，RTC deadline（2×p95）预算内。离线标定挖掘摊销（DM 管线顺带，16 核 ~2h，推断）。DM-Mine（B14）一次性 ~3.5 CPU·h 不变。

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1501 | cam_right_high 配对假设错误 / 立体低纹理反光（**最大**） | e-B1501 对极验证先行；运行时健康门控（纹理熵/有效视差比/左右一致性） | mono + dm.scales 半径（=B13 行为，无净损失） |
| R-B1502 | STO 过平滑/滞后 base 意图 | per-phase 权重（transport 重跟踪、pregrasp 重平滑）；EMB 配对 A/B | 一键回退 OTG tail-hold |
| R-B1503 | STO/CBF/BCA 多级过滤冲突 | 接口契约：可行性/安全/协议分层；过滤归因日志 | 关 STO（OTG 路径） |
| R-B1504 | §6 统计工程被误读「表演」 | 只做真实平滑与延迟稳定，不触碰上报通道；台账透明 | 仅台账记录，不做统计门 |
| R-B1505 | 手眼 EKF 发散 | 激励监控 ρ_exc + 先验协方差下限 | 冻结在线更新，用离线挖掘外参 |
| R-B1506 | USDS 仿真资产内容未知 | 解包评估后另立决策 | 仅情报，不进本轮管线 |
| R-B1401~05 / R-B1301~07 | B14/B13 全表维持 | 不变 | 不变 |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B13 OTG | **合并 → STO** | tail-hold 成为 STO 回退路径；B13 行为零损失保留 |
| B12 立体蒸馏 | **修剪 → 并入 MVC** | 免训练 SGBM + 标定挖掘取代学习蒸馏（去 GPU 依赖） |
| B13 PGT-v2 | 升级 → v3 | +立体深度/可见集/外参健康 |
| B13 OMS | 升级 → v2 | +视角置信/障碍点云输出 |
| B13 CBF3D | 升级 | 点云半平面优先，半径回退 |
| B14 DM | 升级 | 第三用途=标定挖掘；第四消费方=RME 统计参照 |
| B14 BOT | 维持·新消费方 | placed 集 → STO keep-out（结构↔几何首次耦合） |
| B14 EMB | 升级 | +RME 发布门四条件 |
| B12 SLCE / 跨端口统计共享 | 维持 backlog | 不变（R-B1306） |
| B14 unifolm 时间情报 | 维持（F5 无新证据） | push=2026-01-29 |

## 7. 实验设计

### e-B1501 标定与多视角质量（离线，先行——配对假设的裁决实验）
- 数据：32 子集 held-out episodes（标定挖掘用训练 split）
- 假设：①对极残差确认 cam_left/right_high=双目对（中位残差 <1px，**裁决 R-B1501**）；②标定资产重投影残差 p95 <2px；③立体深度在 ee FK 有效帧锚点上中位误差 <2.5cm @z≤0.8m；④遮挡事件（单视角消失+腕确认）检出 F1 ≥0.8
- 指标：对极残差、重投影残差、深度误差分布、F1、mono 回退触发率

### e-B1502 STO 端到端（回放注入）
- 数据：B13/B14 扰动注入库 × {B14 栈+OTG, +STO}；≥2 base（EMB 条款）
- 假设：成功率 Δ≥3pt 且配对 p<0.05（EMB 门）；步骤分代理 ≥+3pt；块边界不连续度 ‖Δx_1−Δx̄_1‖ 下降 ≥50%；jerk 对 DM 人类参照的 D_JS 下降 ≥50%；CBF 干预次数下降（STO 预避开障）
- 指标：成功率/步骤分代理/不连续度/D_JS/CBF 干预计数/回退触发率

### e-B1503 RME 与 §6 合规
- 数据：1000 步长跑 ×5 种子 × {正常, 故障注入（模糊帧/陈旧帧/腕相机失效/FK 无效率升高/延迟毛刺）}
- 假设：①延迟 p99 ≤ deadline 且集间相对标准误 <20%；②全部故障注入走正确降级路径（100%）；③正常路径 D_JS<θ_6（θ_6=DM p75 分位）；④N 端口并发+状态隔离冒烟通过
- 指标：p50/p95/p99、降级正确率、D_JS、端口冒烟结果

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1502 STO | chunk 是意图非轨迹；碰倒=步骤分损失；§6 统计 | 榜单端到端把可行性交低层兜底 | 高（稠密 QP 纯 CPU） | 无数据无训练；16 核+本地 base | ①QP+包络 ②CBF/keep-out 接入 ③EMB A/B | 过平滑 R-B1502/冲突 R-B1503 | **新增·主线·押注** |
| IP-B1501 MVC | 协议自带 4 视角未消费；CBF 需真 3D | 免训练立体+手眼自标定+跨视角验证 | 高（标定挖掘先行裁决） | 32 子集数据（已有） | ①标定挖掘 ②SGBM 管线 ③EKF/交叉验证 | 配对假设 R-B1501 | **新增·主线** |
| IP-B1503 RME | §6 把延迟/动作统计写进可信度；评测即工程 | 调参 → 预检+台账+统计门+发布门 | 高 | 本地 CPU | ①预检/降级矩阵 ②台账 ③统计门 | 误读 R-B1504 | **新增·主线** |
| IP-B1402 DM（B14） | 演示的结构/标定/统计三重第二用途 | 头部方案把演示只当训练燃料 | 高 | 已有 | 维持+标定挖掘扩展 | R-B1401/02 | 继承·升级 |
| IP-B1401 BOT（B14） | 任务级结构+记账 | placed→STO keep-out（结构↔几何耦合） | 高 | 无 | 维持 | R-B1401/03 | 继承·维持 |
| IP-B1403 EMB（B14） | 显著性纪律 | +RME 发布门 | 高 | 本地 CPU | 维持 | R-B1404 | 继承·升级 |
| PGT-v3/OMS-v2/CBF 点云/EMF/BCA/RTC/MFD/SSM（B13） | 主线维持+多视角升级 | — | 高 | — | — | — | 继承·升级/维持 |
| OTG（B13）/ 立体蒸馏（B12） | — | 已合并/修剪 | — | — | — | — | 合并→STO·MVC |
| SLCE / 跨端口统计共享 | 维持 backlog | — | 低 | — | — | R-B1306 | backlog |
| USDS 仿真资产利用（F6） | 官方首个仿真资产（12-03） | sim-to-real 训练补充候选 | 待解包 | 1.34GB 下载 | ①解包 ②内容评估 | 内容未知 R-B1506 | 新增·情报 |

## 9. 来源清单（检索日期均为 2026-12-04）

1. 官网四页（index/challenges/leaderboard/runs.html）：https://unibot.unitree.com
2. unibot_submission README §1-§6：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
3. example_policy.py：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py
4. **unibot_submission git 提交史（全史 2 commits，2026-08-21 v2 后零变更）**：https://github.com/unitreerobotics/unibot_submission/commits/main
5. HF datasets API（author=unitreerobotics，lastModified 排序 limit=50；USDS 2026-12-03 居首）：https://huggingface.co/api/datasets?author=unitreerobotics
6. USDS 数据集元数据与文件树（assets.zip 1.34GB / README 3 行）：https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds
7. HF models API（UnifoLM 家族 8 个）：https://huggingface.co/api/models?author=unitreerobotics
8. GitHub REST API（本轮限流，org repos 未刷新）：https://api.github.com/orgs/unitreerobotics/repos
9. 「榜首成功率 <30%」：用户先验，仍未核实（榜单 Coming Soon）

## 10. 本轮最值得押注

**STO（短时程轨迹优化器）**——把 base 的 8 步 chunk 从「意图」变成「可行平滑轨迹」的 ~1ms 稠密 QP：全 base 通用、零训练零数据，同时改善成功率（速度包络+夹爪时机防抓空）、步骤分（CBF 半平面+placed keep-out 防碰倒）与 §6 可信度（jerk 有界、类人统计），并把 B14 的 DM 包络与 BOT 记账变成几何约束——三个灵感词（轨迹优化/真机评测/多视角）中它同时兑现两个，且 e-B1501 的标定挖掘是它和 MVC 共同的免费地基。
<!-- ARTIFACT:END -->
