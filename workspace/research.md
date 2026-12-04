<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B13（灵感循环 · 多模态融合 / 多机协作 / SLAM）

**本轮随机灵感词**：多模态融合、多机协作、SLAM

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解——官网（unibot.unitree.com，检索 2026-12-04）确认：UniBot-V1、32 项真机桌面任务、32000 episodes、169h、成功率+步骤分双指标、榜单与运行记录页均仍「Coming Soon」。新证据澄清：新浪科技（2026-07-10）报道原文「挑战赛任务共有两个」实指 ①基于 G1 的通才模型泛化评测（五类泛化场景）②32 项任务集——**不存在第二个多机器人赛道**；「多机」在赛事语境 = 愿景中的「多机评测集群」（N 台真机并行评测同一模型，README §5）+ 任务内「双手协调」。灵感循环新实例第 1 轮，顺延编号 UB-B13；承接 UB-B12（SENTRY），开启「ATLAS」子线。

**本轮定位**：B12 建成执行栈三条腿——度量（PGT）、节奏（RTC）、自诊（MFD）。本轮三个灵感词共同指向缺失的**认知层**：①SLAM → 桌面物体级持久地图（事件从「像素位移」升级为「地图差分」语义）；②多模态融合 → 证据级融合（把 ad-hoc 事件融合升级为带状态可靠度的原则化融合，替代 DIP）；③多机协作 → 双臂仲裁（零标定 FK/ee 精确几何）+ 集群服务工程（归 RTC 继承）。全部仍是 base 无关 wrapper 组件，与 B11/B12 拼成完整栈。

**检索核实与对 B12 的修正**（全部 2026-12-04 检索）：

1. **榜单/运行记录均未开放**：leaderboard.html 与 runs.html 均 Coming Soon；但 runs 页说明将发布「完整评测视频」（按用户/模型/任务过滤）→ 头部方案逐次评测录像将成为未来最直接的对手情报源，设为常驻监控点。
2. **修正（重要）**：评测动作目录含 `action.pivot`（7 维下肢/腰部目标），obs 含 `lower_body`（15 维 = 双腿 + 腰 yaw/roll/pitch）→ **躯干/腰运动在评测中真实存在且由策略控制** → B12 标注的「base/躯干移动改变外参」不是边缘风险而是预期工作条件：PGT 必须有腰运动门控（staleness）与触桌重锚机制。
3. **数据侧相机位姿被记录**：数据集 README 复核确认含 `state_d435`（头部 D435 相机 6D 位姿）、`action_d435`、`base_command`（vx,vy,angle_z,height）、`pivot`(7) → 腰/底盘-相机运动模式可离线从数据学习，用于 PGT 腰补偿先验。
4. **最小键声明是官方示范**：example_policy 的 obs_delta_indices 不含 `cam_right_high` → 声明哪些键是策略自由；bi-H 高度探针需显式加回右头相机（带宽换几何）。
5. **数据规模**：挑战页 32000 episodes / 169h；unitree.com/data 写「超 160 小时、3.3 万段」→ 以挑战页为准（B12 写法维持）。
6. **开源资产更新**：unifolm-wla（Apache-2.0）、unifolm-world-model-action（NOASSERTION）确认；新发现 unifolm-vla 仓库（2026-11-30 更新、暂无 license 文件）→ 候选 base 情报更新（GitHub API）。
7. **规则手册仍不可达**：zh/en 两个 feishu 链接均 302 登录墙；「榜首 <30%」仍为用户先验，未核实。

**直觉与动机**：

1. **SLAM → 桌面是地图，物体是路标**：SLAM 的本质不是「机器人移动」，而是「在噪声观测上维护一张带身份的持久地图」。桌面任务是其镜像问题：相机不动、物体动——路标会自己走。B12 的 PGT 给了 cm 级位置流，但没有身份、没有记忆：人把两个杯子对调，位移检测只看到「两个东西都动了」，DSR 无法表达「对调」。物体级地图把事件从「像素位移」升级为「地图差分」：MOVE / REMOVE / SWAP / ADD / RETURN 五类，恰好覆盖人为干扰轴的全部基本操作；遮挡后重见（loop closure）保住 ID 与历史；大扰动后全局重定位（relocalization）；同形物体（StackBowls 同色碗）自动降级为簇级事件。地图还是「已完成步骤」的物理账本：placed 地标 = 已得分资产，CBF 保护它 = 步骤分防守；语言指令经轻量 grounding 关联到地标 → 目标集 T，非目标地标即干扰物（KNOCK 判别、WRONG_TARGET 校验的前提）。
2. **多模态融合 → 在证据层融合，而不是像素层**：像素级/特征级融合要动 base 或加重型网络，违反 wrapper 轻量与 base 无关原则；证据级融合（log-odds × 可靠度 + N 源确认）把 B11-B12 所有检测器（头相机×2、腕相机×2、本体残差、地图动力学）统一成「带权投票」，B11 的双帧确认只是其特例（两个时间片 → 推广为 M 个源/片的加权确认）。关键增量是**状态条件化可靠度**：运动模糊 → 视觉降权、目标被手遮挡 → 腕相机接管、曝光/背景阶跃 → 外观降权几何保持、冻结帧 → 权重归零、腰运动 → H 失稳降权——直接攻击整条 wrapper 线最大的历史风险（误报，R-B1101/R-B1207）。副产物「双单应高度探针」：两个头相机各有桌面单应 H_L/H_R，同一高度 h 的点经两个 H 反投影到桌面得到两个不同交点，视差 ‖p_L−p_R‖=ρ(h) 随 h 单调增长，用 ee 已知高度（本体精确给出）两点标定即可免深度测高——HangCup/PlacePhotoFrame 这类「悬空/竖立」任务从「腕相机兜底」升级为「头相机直接量」。
3. **多机协作 → 双臂是两个共享地图的智能体**：双臂 ee_pose 均在 obs 中以 base 系直接给出 → 臂-臂距离是**零标定的精确几何**，双臂对约束（pairwise CBF）比 B8/B12 的「臂-物 CBF」更免费更可靠（后者还要靠 PGT）。再叠：目标物互斥锁（地图上同一地标同一时刻只允许一只臂持有，防双臂抢同一杯）；交接 watch（双 ee 接近 + 夹爪状态互补 → 进入交接段：r_obj 阈值收紧、tail-hold 强化、抑制被持物的 MOVE 误报——交接是合法移动）。N 机并行评测一侧归 RTC 继承（Approach 2 共享后端 + 严格端口状态隔离）；「跨端口统计共享」疑似触碰状态隔离红线 → 隔离进 backlog，默认关闭。

**直觉核心洞见**：

- **SLAM → 事件语义化**：五类泛化场景（位置/干扰物/背景/未见物品/人为干扰）在「地图差分」视角下统一成一个问题——「地图哪里变了、变得可解释吗」。这是把五个评测轴折叠成一个机制的统一抽象，也是 OMS 最值得押注的理由。
- **融合 → 可靠度是免费信息**：每一步观测里已经藏着「哪个模态现在可信」的信号（模糊度/遮挡接近度/曝光漂移/帧冻结/腰运动），不利用它，所有阈值只能按最坏情况设置 → 要么迟钝要么误报。
- **协作 → 最便宜的几何先放最前**：本体 ee 位姿与关节都是评测白送的精确几何，应先于任何学习型感知使用；学习型感知（外观描述子）只用于几何无法分辨的身份问题。

**形式化骨架**：

- 地图：L_t = {(id_i, p_i∈R², d_i(外观), σ_i, state_i∈{free,held_L,held_R,placed,gone})}；关联代价 c(i,j) = 马氏距离²(p̂_j, l_i) + β·外观距离²；匈牙利 + χ² 门。
- SWAP 可辨识性：跨匹配残差均 < δ_in 且原位匹配残差 > δ_out → SWAP 成立；同形物 δ_in ≈ δ_out → 不可辨识 → 簇级事件降级。
- 证据融合：S(h) = Σ_s w_s(x_t)·ℓ_s(h)；触发需 S(h) > τ ∧ 独立源计数 ≥ n_min（源多样性约束：至少一个非地图源）。
- 双单应高度：ρ(h) = ‖p_L(h) − p_R(h)‖ 在两相机光轴不平行于桌面法线时严格递增（h=0 时 ρ=0）；ee 已知高度两点标定后单调反演。
- 双臂对约束：h(q) = ‖p_L − p_R‖² − d_min²；最小范数修正仅作用于次臂，单步位置扰动 ≤ v_sec·Δt。

**最大风险 R-B1301**：同形/高相似物体（StackBowls、同色纸杯、SpellRobot 字块）使外观描述子失去分辨力，密集场景中关联身份漂移 → MOVE/SWAP 事件误语义。缓解：运动门控主导 + 簇级事件降级 + 歧义显式标记（宁可少说不可说错，误报直接烧步骤分）。次级风险 R-B1302：可靠度权重失准 → shadow 影子模式先行、保守回退 B12 双帧确认。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B13 产物：ATLAS —— 物体级桌面地图 × 证据融合 × 双臂仲裁

> 承接 UB-B12（SENTRY）。本轮新增 3 个核心点（IP-B1301/IP-B1302/IP-B1303），升级 1 个继承点（PGT→v2），替代 1 个（DIP→EMF），修剪 1 项（立体蒸馏）。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | 官网：32 任务 / 32000 episodes / 169h；提交流程=主页登记模型→预约测试时段→评测系统自动连真机→成功率+步骤分实时上榜单 | unibot.unitree.com（index/challenges.html） | 2026-12-04 |
| F2 | leaderboard.html 与 runs.html 均 Coming Soon；runs 页将发布逐次评测的「完整评测视频」（可按用户/模型/任务过滤）→ 未来头部方案情报源 | 同上（leaderboard/runs.html） | 2026-12-04 |
| F3 | README §1-§6 复核一致；§5：N 台测试机随机顺序评测、须暴露 8765..8765+N−1 连续端口、每端口独立完成全流程、共享后端必须并发+状态隔离 | github unibot_submission README | 2026-12-04 |
| F4 | example_policy.py：chunk=8、图像栈 [-10,-5,-2,0]、resize 240×320/128×128、声明键**不含 cam_right_high**（最小键声明是官方示范）、reset 清回合态 | 同上 example/example_policy.py | 2026-12-04 |
| F5 | 评测动作目录含 `action.pivot`(7)（下肢/腰部目标）；obs `lower_body`(15)=双腿+腰(yaw,roll,pitch) → 躯干运动评测中真实存在且可控 | README §2/§3 | 2026-12-04 |
| F6 | 数据集含 `state_d435`(6)（头部相机位姿）、`action_d435`、`base_command`(4)、head_stereo rectified | HF G1_Dex1_HangCup README | 2026-12-04 |
| F7 | HF collection 32 个 G1_Dex1_* 子集，各 0.97k-1.53k episodes（合计≈32.2k），2026-10-14 更新 | HF collection | 2026-12-04 |
| F8 | 新浪科技（2026-07-10）：「两个任务」=①G1 通才模型评测（五类泛化场景）②32 任务集；**无第二多机赛道**；愿景含「多机评测集群」 | news.sina.cn | 2026-12-04 |
| F9 | unitree.com/data 写「超 160 小时、3.3 万段」与挑战页 32000/169h 并存 → 以挑战页为准 | unitree.com/data | 2026-12-04 |
| F10 | GitHub API：unifolm-wla（Apache-2.0）、unifolm-world-model-action（NOASSERTION）、**unifolm-vla（新，2026-11-30 更新，无 license 文件）** | api.github.com/orgs/unitreerobotics | 2026-12-04 |
| F11 | 规则手册 zh/en（feishu 两链接）均 302 登录墙 | challenges.html 外链实测 | 2026-12-04 |
| F12 | 「榜首成功率 <30%」：用户先验，仍未核实（榜单 Coming Soon） | — | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1301 OMS：物体级桌面地图（Object-map & Relocalization System）

**一句话**：在 PGT 的 cm 级度量地基上维护一张带身份、带记忆的物体级地图，把 DSR 事件从「像素位移」升级为「地图差分」五类语义（MOVE/REMOVE/SWAP/ADD/RETURN），并以 placed 地标保护与语言 grounding 服务于步骤分防守与干扰判别。

**地图与关联**：
```
Algorithm OMS-Update (每步，事件驱动全量关联):
  landmarks L = {l_i = (id, p∈R²(base系), h(高度,可空), d(外观),
                        σ², state∈{free,held_L,held_R,placed,gone}, c)}
  1. detections Z ← 2 头相机 ROI 跟踪 + 腕相机近场（经 PGT-v2 反投影/高度）
  2. cost(i,j) = (p̂_j−p_i)ᵀΣ_ij⁻¹(p̂_j−p_i) + β·d_app²(ẑ_j, d_i)
     → 匈牙利匹配，χ² 门拒绝；开销 O(n³), n≤20 → <1ms
  3. 未匹配检测 → 候选新路标（连续 K=3 帧确认 → ADD）
     未匹配路标 → lost 计数 > T_lost → gone（REMOVE 候选）
  4. 地图差分事件（对比上一稳定地图）:
     MOVE(id, p_old→p_new)   非持有时位移>τ_k   → 人挪动目标/干扰物
     REMOVE(id)              非持有时消失       → 人拿走
     ADD(id_new)             新物体出现         → 放入干扰物
     SWAP(id_a,id_b)         双向位移 + 外观跨匹配确认（d_a 出现在 b 旧位、
                             d_b 出现在 a 旧位，残差<δ_in 且原位匹配>δ_out）
     RETURN(id)              lost 路标重关联（loop closure）→ 保 ID 保历史
  5. 重定位：lost 比例 > θ_r → 全局外观优先重关联；
     匹配率 < θ_m → 整图重建（丢 ID 重来）
  6. 歧义标记：两路标外观距离 < δ_in 且空间接近 → 结成簇，
     事件降级为 CLUSTER_MOVE（宁少说不错说）
```

**语言 grounding**：解析 `observation.language` → 目标物提及列表 → 与路标外观匹配 → 目标集 T；非目标路标 = 干扰物/受保护；KNOCK 判别（protected/placed 位移）与 WRONG_TARGET 校验（持物 ∉ T）由此获得语义。

**事件 → DSR 动作映射**：MOVE(placed) → 步骤分防守（CBF 重新避让）；SWAP → 目标语义位置更新（重指认）；REMOVE(target) → 任务可能不可达 → DSR 重调度；ADD → 干扰物登记 → CBF 避让区扩张；RETURN → 恢复历史、抑制重复 ADD。

**动机**：五类泛化场景在地图差分视角下统一为「地图哪里变了、可解释吗」；SWAP/RETURN 语义是任何像素位移方案表达不了的。

**资源**：无新传感器；描述子用 HSV 直方图 + 64×64 模板 NCC（可选 128-d 小模型 embedding），<1ms/路标；纯 CPU。

**风险**：R-B1301 同形物身份漂移（最大）；R-B1307 关联超预算 → 事件驱动全量关联 + ROI。

### 1.2 IP-B1302 EMF：证据级多模态融合（Evidence-level Multimodal Fusion）

**一句话**：把全部检测器统一为「log-odds 证据 × 状态条件化可靠度 + N 源确认」的原则化融合，替代 B12 的 ad-hoc DIP；B11 双帧确认成为其特例；直接攻击整条 wrapper 线的最大历史风险（误报）。

**源与可靠度**：
```
sources s ∈ {HL, HR, WL, WR, PROP(本体残差), MAP(地图动力学), SHADOW(可选阴影base)}
ℓ_s(h) = log P(evidence_s | h) / P(evidence_s | ¬h)     # 各检测器原生分数的 z 化
w_s(x_t) ∈ [0,1] 由可观测健康特征调制:
  运动模糊(帧差/Laplacian 方差大) → 视觉源降权
  目标接近 ee（遮挡）→ 头相机降权、腕相机升权
  曝光/背景直方图阶跃 → 外观通道降权、几何通道保持
  冻结帧（哈希不变）→ 该相机权重=0
  |Δwaist| 大（lower_body）→ PGT/头相机源降权直至重锚   # 新增 F5 修正
  SHADOW：异步第二 base 对上一 chunk 的一致度（GPU 允许时）
融合: S(h) = Σ_s w_s·ℓ_s(h)
触发: S(h) > τ_h  且  #{s: w_s·ℓ_s(h)>0} ≥ n_min(默认2)
      且源多样性约束（至少一个非 MAP 源）
```
双帧确认 = n_min=2、两源取同一检测器的两个时间片 → 被自然包含。

**标定健康三元组**（跨模态自诊断）：MAP（头-H）vs 腕相机几何 vs 本体 ee 三者一致性残差 r_cal → H 漂移检测 → 触发 PGT 重锚（喂 PGT-v2）。

**动机**：阈值按最坏情况设置必然「迟钝或误报」二选一；可靠度信息免费地藏在 obs 里。

**风险**：R-B1302 权重失准 → shadow 模式先行 + 回退双帧确认。

### 1.3 IP-B1303 BCA：双臂协作仲裁（Bimanual Collaboration Arbitration）

**一句话**：把双臂视为共享一张 OMS 地图的两个智能体：零标定臂-臂对约束（ee 位姿白送）+ 目标物互斥锁 + 交接 watch；N 机评测侧归 RTC 继承，跨端口共享隔离进 backlog。

```
Algorithm BCA-Filter (每 chunk，最小干预):
  1. 臂-臂对约束: h = ‖p_L_ee − p_R_ee‖² − d_min²
     （p_L,p_R 直接取 obs 双臂 ee_pose_gripper_base —— 零标定精确几何；
       肘部代理需 G1 URDF FK，公开可获，作为增强不作为依赖）
     若 ḣ<0 且 h<margin → 最小范数修正使 ḣ ≥ −αh，只作用于「次臂」
     （次臂 = 当前 SSM 阶段非执行臂）
  2. 目标互斥锁: 双臂 SSM 上下文指向同一 OMS 地标 → 次臂 hold 直至主臂完成
  3. 交接 watch: d_ee < d_c(≈12cm) 且夹爪状态互补（一闭一开）
     → 交接段：r_obj 阈值×0.5、tail-hold 强化、抑制被持物 MOVE 事件
  4. 触发率日志：被修改动作步比例监控（目标 ≤5%）
```

**集群服务（继承深化）**：RTC Approach 2 共享后端 + per-port 状态隔离（F3 硬规则）；**跨端口统计共享/异构 per-port 配置 → backlog，默认关闭**，待规则确认（R-B1306）。

**风险**：R-B1303 BCA 与 base 意图冲突（「打架」）→ 最小干预 + 触发率日志 + 阈值放宽。

### 1.4 PGT-v2（继承点升级）

1. **腰运动门控**：监控 lower_body 腰部三轴，|Δ| > ε_w → H 标记 stale（EMF 同步降权），下次 ee 触桌重锚；触桌间隙可用「腰补偿刚体变换」预测 H'——相机-腰刚体外参由 ≥3 个不同腰角下的 H 估计（hand-eye 式）离线解出，数据集侧用 state_d435 + 腰状态直接学习（F6）。
2. **双单应高度探针**：H_L、H_R 各自反投影同一点到桌面 → ρ(h)=‖p_L−p_R‖ 单调（光轴不平行于桌面法线时），h=0 时 ρ=0；用 ee 已知高度（本体精确）在 5/10/15/20cm 四档标定 ρ⁻¹ → 免深度测高，服务 HangCup/PlacePhotoFrame 类悬空/竖立任务；头相机近共线致 SNR 不足时回退腕相机近场几何（R-B1305，B12 已有）。
3. **跨模态标定健康**（见 EMF）喂重锚触发。

## 2. 集成：PolicyWrapper v3

```python
class AtlasPolicy:
    def __init__(self, base_policy):
        self.base = base_policy          # WLA-1.0 / unifolm-vla / π0.5 ...
        self.pgt = PGTv2()               # H_L/H_R + 腰门控 + bi-H 高度 + 标定健康
        self.oms = OMS()                 # IP-B1301 物体地图 + map-diff 事件
        self.emf = EMF()                 # IP-B1302 证据融合（替代 DIP）
        self.bca = BCA()                 # IP-B1303 双臂仲裁
        self.mfd = MFD(); self.ssm = SSM()
        self.cbf = CBF3D(); self.otg = OTG(); self.rtc = RTC()

    @property
    def metadata(self):
        m = dict(self.base.metadata)     # 透传 base 契约并收窄
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.lower_body": [-4, -2, 0],      # 腰门控（F5）
            "observation.images.cam_right_high": [0]}         # bi-H 需双头相机
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high":  [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [128, 128]}
        return m

    def get_action(self, obs):
        m  = self.pgt.update(obs)                      # H 状态 + 像素/高度流
        mp = self.oms.update(m, obs)                   # 地图 + 关联 + map-diff
        f  = self.mfd.residuals(obs, mp, self.rtc.pending)
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health)  # 证据级融合
        self.bca.sync(mp, e)                           # 目标锁 + 交接 watch
        c, u = self.ssm.update(mp, e)
        if e: self.rtc.invalidate()                    # 弃用剩余 chunk、停集成
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=2 * self.rtc.p95)
        chunk = self.bca.filter(chunk, obs)            # 臂-臂最小干预
        chunk = self.cbf.filter3d(chunk, mp)           # 物体级限幅（保护 placed 地标）
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        a = self.base.get_action(obs, context=(c, u))
        return self.rtc.ensemble(a)                    # 事件时停用

    def reset(self):
        self.oms.reset(); self.emf.reset(); self.bca.reset()
        self.mfd.reset(); self.ssm.reset(); self.rtc.reset()
        self.pgt.reset_episode()   # H 与腰门控跨回合自愈保留；地图/跟踪/缓冲清空
        self.base.reset()          # 官方语义：清每回合状态（F4）
        return {"ok": True}
```

## 3. 形式化

**定义 1（物体地图与关联）**：L_t 如上；关联代价 c(i,j) = (p̂_j−p_i)ᵀΣ_ij⁻¹(p̂_j−p_i) + β·d_app²(ẑ_j,d_i)，匈牙利最小化，χ² 门拒绝劣匹配。

**命题 1（SWAP 可辨识性）**：若描述子满足类内距 < δ_in、类间距 > δ_out（可由数据集统计标定），则 SWAP 判定充分条件为跨匹配残差 < δ_in 且原位匹配残差 > δ_out；同形物 δ_in ≈ δ_out 时不可辨识 → 必须降级簇事件。证明：跨匹配是两类间最近邻配对的置换检验，δ_in<δ_out 是置换可检测的充要间隙；δ_in→δ_out 时检验功效→0。□

**命题 2（双单应高度单调性）**：对桌面上方高度 h 的点 X，相机 c 的视线与 π_z=0 的交点 p_c(h) 满足 ρ(h)=‖p_L(h)−p_R(h)‖，h=0 时 ρ=0；当两相机中心连线在桌面法向分量非零（即两相机不互为对方的桌面镜像）时 ρ 严格递增 → ee 已知高度两点（h₁,h₂）线性标定即可反演。证明：视线-平面交点对高度仿射，视差向量 = (I−Π)·B·h/(深度因子)，B 为基线的水平-法向耦合项，法向分量非零保证耦合非零。□

**定义 2（证据融合）**：S(h)=Σ_s w_s(x_t)·ℓ_s(h)；触发当且仅当 S(h)>τ_h ∧ 独立源计数 ≥ n_min ∧ 源多样性满足。

**命题 3（FP 抑制，非正式）**：若各源证据在给定 h 下条件弱相关、w_s 只衰减幅度不翻转符号，则「加权门限 + n_min 源确认」的 FP 率被单源 FP 的组合积上界控制（≲ max_s q_s^{n_min}·C），随 n_min 指数下降；代价是少量召回，由 e-B1302 定标 τ。闭式留待实验拟合替代。□

**定义 3（双臂对约束）**：h(q)=‖p_L−p_R‖²−d_min²；滤波为最小范数修正使 ḣ ≥ −αh，仅作用次臂。

**命题 4（最小干预界）**：单步位置扰动 ≤ v_sec·Δt·cosθ（θ 为修正方向与原运动夹角），且次臂单步 ≤ 1 帧步长 → 语义轨迹偏移有界。□

## 4. 复杂度

| 模块 | 耗时 | 硬件 |
|---|---|---|
| PGT-v2 跟踪+反投影+bi-H | 2-4ms | CPU |
| OMS 关联（事件驱动全量）+描述子 | 2-4ms | CPU |
| EMF 融合 | <0.5ms | CPU |
| MFD 残差 | <3ms | CPU |
| BCA 对约束+滤波 | 1-2ms | CPU |
| CBF3D + OTG tail-hold | 3-5ms | CPU |
| wrapper 总计（不含 base） | ~12-19ms | CPU |
| base 推理 | 50-150ms | GPU |

说明：wrapper 每 get_action 调用一次（摊销到 8 步 chunk），20ms 级开销占比可接受；OMS 关联仅检测变化时全量运行（R-B1307）。

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1301 | 同形物身份漂移（**最大**） | 运动门控主导 + 簇级降级 + 歧义标记 | 只做簇级事件 |
| R-B1302 | EMF 权重失准 | shadow 影子模式先行、离线标定 | 回退 B12 双帧确认 |
| R-B1303 | BCA 与 base 冲突 | 最小干预 + 触发率日志 ≤5% | 关闭滤波只留 watch |
| R-B1304 | 腰运动致 H 失效 | 腰门控 + 数据集学腰补偿 | 触桌重锚 + 2D 退化 |
| R-B1305 | bi-H 探针 SNR 不足 | 实测验证 | 腕相机近场几何（B12） |
| R-B1306 | 跨端口共享违反状态隔离 | 默认关闭 | 规则确认前不做 |
| R-B1307 | 关联超预算 | 事件驱动 + ROI | 降频至每 2 帧 |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B12 PGT | **升级 → PGT-v2** | +腰门控/腰补偿、+bi-H 高度探针、+标定健康输出；成为 OMS 度量地基 |
| B11 DSR | **升级** | 事件语义：像素位移 → 地图差分（MOVE/REMOVE/SWAP/ADD/RETURN） |
| B12 MFD | **升级** | r_obj 接入地图速度场；交接段阈值×0.5 |
| B12 DIP | **被替代 → EMF** | ad-hoc 融合（双帧+简单合并）→ log-odds×可靠度+N 源确认 |
| B12 RTC | 维持 | 集群服务细节继承；跨端口共享隔离进 backlog（R-B1306） |
| B11 SSM/LAW | 维持 | wrapper 骨架扩为 v3 八模块 |
| B12 SLCE | 维持 backlog | base 未定；MFD/OMS 事件继续是其天然标签源 |
| B12 立体深度蒸馏 | **修剪 → 可选 backlog** | bi-H 探针若成立则优先级进一步下降；GPU 成本高 |
| B8/B12 CBF3D | 维持 | 物体级限幅；BCA 补「臂-臂」轴（FK/ee 精确零标定） |

## 7. 实验设计

### e-B1301 OMS 地图与事件（含 bi-H 探针）
- **数据**：32 子集回放采样 + 程序化扰动注入（对调/搬走/加入/遮挡后归还各 ≥100 例）
- **基线**：B12 像素位移 + 双帧确认
- **假设**：事件宏 F1 ≥ 基线 +15pt（SWAP/ADD 召回 ≥75%）；遮挡后 ID 保持率 ≥90%；重定位成功率 ≥85%；歧义簇场景误报 ≤2/100 步；bi-H 静物测高误差 ≤2cm（若 SNR 不足则记录并归入腕相机路线）
- **指标**：关联 ID 保持率（MOTA 式）、事件 P/R/F1、重定位成功率、测高误差

### e-B1302 EMF 误报抑制
- **数据**：回放注入模态退化（运动模糊/遮挡/冻结帧/曝光阶跃）× 真实事件，各 ≥50 例
- **假设**：同等召回 ≥85% 下 FP ≤1/1000 步（基线 ~10/100 步量级 → 100× 改善）；消融：无可靠度 vs 有；SHADOW 消融（GPU 允许时）
- **指标**：FP/千步、召回、检测延迟、消融差

### e-B1303 BCA 双臂仲裁
- **数据**：双臂任务回放（StackBowls/StoreCups/ArrangePlates/PackBag）+ 注入交接掉落 ≥50 例
- **假设**：滤波后臂-臂距离违规 = 0；被修改动作步 ≤5%；交接段 DROP 检出召回 ≥80%；与 B12 相比步骤分回归测试无回退
- **指标**：违规数、修改率、交接检出 P/R、端到端步骤分回归

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1301 OMS | 五类泛化轴统一为地图差分；SWAP/RETURN 语义独有 | 像素位移方案无身份无记忆 | 高 | 无新传感器 | ①关联实现 ②扰动注入评测 ③重定位 | 同形物 R-B1301 | **新增·主线·押注** |
| IP-B1302 EMF | 误报是 wrapper 线最大历史风险 | DIP ad-hoc → 原则化证据融合 | 高 | 无（SHADOW 需 2×GPU） | ①可靠度特征 ②log-odds 融合 ③消融 | 权重失准 R-B1302 | **新增·主线** |
| IP-B1303 BCA | 双臂协调被评分；ee 零标定精确 | 臂-物 CBF 之外的「臂-臂」轴+互斥锁+交接 | 高 | 无（肘 FK 需公开 URDF） | ①对约束 ②锁/watch ③交接评测 | 与 base 冲突 R-B1303 | **新增·主线** |
| PGT-v2（继承） | 腰动是预期条件（F5）；悬空物需高度 | B12 无腰门控无测高 | 高 | 数据集离线 | ①腰门控 ②bi-H 标定 | SNR R-B1304/05 | 继承·升级 |
| DSR/MFD（继承） | 事件语义化后检测与恢复更准 | — | 高 | — | — | — | 继承·升级 |
| RTC/SSM/LAW/SLCE/CBF3D | — | — | — | — | — | — | 继承·维持 |
| 跨端口统计共享 | 多机协作的直接外推 | 疑违反状态隔离 | 低 | — | 规则确认后评估 | 违规 R-B1306 | 隔离·backlog |
| 立体深度蒸馏 | 悬空物深度 | GPU 成本；bi-H 可替代 | 中 | 1×GPU | 待 bi-H 结论 | 成本 | 修剪·backlog |

## 9. 来源清单（检索日期均为 2026-12-04）

1. 官网首页/挑战赛/榜单/运行记录：https://unibot.unitree.com（index/challenges/leaderboard/runs.html）
2. unibot_submission README §1-§6：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
3. example_policy.py：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py
4. HF collection「UniBot-V1 Challenge Dataset」：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
5. G1_Dex1_HangCup README：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md
6. GitHub org repos API（unifolm-wla / unifolm-world-model-action / unifolm-vla）：https://api.github.com/orgs/unitreerobotics/repos
7. 新浪科技 2026-07-10 报道（「两个任务」澄清）：https://www.sina.cn/news/detail/5319217530274059.html
8. 宇树官方数据页（33k/160h 口径）：https://www.unitree.com/data/
9. 规则手册 zh/en（feishu，302 登录墙）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh / https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
10. 「榜首成功率 <30%」：用户先验，未核实（榜单 Coming Soon）

## 10. 本轮最值得押注

**OMS（物体级桌面地图）**——它把五类泛化评测轴折叠成一个统一的「地图差分」机制，SWAP/RETURN 等语义是所有像素位移方案表达不了的，且完全骑乘在已建成的 PGT 度量地基上。
<!-- ARTIFACT:END -->
