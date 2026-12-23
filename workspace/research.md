<!-- ARTIFACT:START -->
# 产物区（UniBot 主题 · 第 1 轮迭代 · 编号 0.001+ 持续；本轮检索日期均为 2026-12-23）

## 0.001 赛事情报卡片 v2（本轮复核 + 新证据）

| # | 来源 | 链接 | 本轮发现 | 状态 |
|---|---|---|---|---|
| 1 | 官网（全部页面） | https://unibot.unitree.com/leaderboard.html 等 | **HTTP 567 腾讯 EdgeOne 拦截**（curl 与浏览器 UA 均被挡）；Wayback 仅 2026-08-15 页面壳快照（http://web.archive.org/web/20260815124101/https://unibot.unitree.com/leaderboard.html）；CDX 显示 leaderboard_data.json **从未被存档** | 上轮已核、**本轮不可复核** |
| 2 | 提交仓库 README | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 接口规范 v2 与上轮一致；2 commits 未变（最后 push 2026-08-21，api.github.com 实测）；7 stars、1 open issue | 本轮复核一致 |
| 3 | **issue #1（新）** | https://github.com/unitreerobotics/unibot_submission/issues/1 | 2026-12-22 社区提交「policy interface conformance test suite」：透出 evaluator 硬校验——chunk 长度与 metadata 不符=REJECTED、obs offsets 须含最新帧、language 必须 [0]、token 每步校验；「live policy 集成失败」措辞佐证参赛队正在真机集成 | **新证据** |
| 4 | HF 数据集总表 | https://huggingface.co/api/datasets?author=unitreerobotics | **32 任务数据集 gated:False（解除 Gating）**，2026-10-14 批次恰好 32 个 G1_Dex1_*：HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, Unlock, ColorArrangement, ConveyorSorting, DisconnectEthernet, FoldTowel, FruitCollection, FruitSorting, OrganizeBookshelf, OrganizePencilCase, SpellRobot, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackBag, StoreEarphones, PackDoll, PackPhone, StorePaddle, ToolboxStorage, PaperCupStacking, PickOutBatteries, SyringeWaterTransfer, PlugCharger, PlacePhotoFrame, PlugInEthernet, PourOutMedicine, RemovePinnedNote | **新证据** |
| 5 | SpellRobot 数据集 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_SpellRobot | info.json：**1018 episodes / 951,972 帧 / 30fps / LeRobot v3.0**；README 含完整状态/动作目录（比评测 API 更丰富：torso 系 EE pose、state_d435、base_command 等）；meta/tasks.parquet：**每任务 5 条指令改写、`@` 分隔**（官方模板实证） | **新证据** |
| 6 | 文献（arXiv API 实测） | 见 0.009 检索日志 | PlanSpan / Tripwire / HATSUNE / Q-Chunking 系 / GigaBrain-R0 等 | 本轮新增 |
| 7 | 参赛手册 | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 仍未获取正文（需注册登录） | 未变，**待办最高优先** |

## 0.002 榜单与任务分析（复核受阻 + 状态性分层）

**榜单快照（上轮，标注待复核）**：8 模型 × 32 任务；榜首 MolmoAct2（std/min 4.0/21.3，最均匀）；无任务跨模型均值 >31%；跨模型 per-task 相关 r≈0.10（失败模式高度特异）；反事实：榜首补齐最难 8 任务至自身均值仅 +0.4pp，中等 20 任务各 +3pp 得 +1.9pp——**均匀水位配方 > 尖峰突破**。头部方案画像：开源 VLA 家族微调（MolmoAct 2508.07917 / GR00T N1 2503.14734 / π0.5 / GigaBrain-0 2510.19430 / DreamZero）；EdgeOne 拦截后 runs.html 监控同样受阻。

**新增：任务状态性分层**（依据 HF 任务名一手清单 + 上轮难度均值，32 任务全覆盖）：
- **状态记忆型（16）**：SpellRobot, ColorArrangement, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, PackBag, PackPhone, PackDoll, StoreEarphones, StorePaddle, ToolboxStorage, ArrangePlates, ArrangeTestTubes, PaperCupStacking——多步序列，成败取决于「记住了什么、下一步是什么」；上轮最难 12 中占 6 席。
- **接触精密型（7）**：PlugInEthernet, DisconnectEthernet, PlugCharger, Unlock, ZipUp, SyringeWaterTransfer, RemovePinnedNote——最难 12 中占 5 席（PlugInEthernet 17.7 全场最低）。
- **反应/流式型（4）**：ConveyorSorting, FruitSorting, FruitCollection, PickOutBatteries。
- **混合型（5）**：HangCup, PlacePhotoFrame, FoldTowel, PourOutMedicine, OrganizeTools。

结构解读：r≈0.10 + 两簇最难任务 → 榜单头部是「在 32 任务上取均匀水位的配方竞争」，**状态簇与接触簇是两块未被结构性处理的硬骨头**——分别对应 SceneKeeper（本轮主推）与 RL-Spice（次主推）。本轮情报更新：GigaBrain 家族确认为 world-model+RL 谱系（0.5M* 2602.12099、R0 2612.26856）→ RL 后训练方向**部分被占**，留白在「接口级 RL + 语义记忆」，不在「泛泛 RL」。

## 0.003 创新点清单 v2（深化与修剪版；★主推 / ○候选 / ↓降权 / ↗并入；变化：=维持 ↑升级 +新增）

**C1 分布锚仿真共训（预训练）★=**　动机/差异/资源/风险同上轮 v1（官方 32×1k 是唯一分布锚，5 类泛化场景零覆盖而评测全考；IsaacLab 复刻 6 家族；real:sim≈1:3；sim2real gap 是主风险）。本轮变化：**吸收 C12 资产工厂**作为保真度子管线——「复刻保真度不足」风险获得结构性缓解。

**C2 域内视频自监督视觉塔 ○=**　同 v1。补充：SpellRobot 实测 4 流 AV1 480×640@30fps，32 任务 × ~1k eps 语料规模充足；维持可选、E1 后决策。

**C3 失败恢复自生成 ★↑**　从「oracle 轨迹模仿」升级为「**oracle 初始化 + RL 残差精修**」两段式：oracle（RRT/IK+抓取合成）给恢复分布先验；第二段 Q-chunking 式 RL 仿真内精修（HATSUNE 2612.34118 佐证：只练失败片段、时域局部化残差，省样本且减少人类复位依赖）。oracle 风格失配风险被 RL 段吸收。依赖 C1 仿真栈成熟，排在便宜项之后执行。

**C4 探查行为基元 ↗**　并入 SceneKeeper（作为接触精密任务的探查模式数据增强与辅助头），不再单列。

**C5 chunk 与延迟工程 ★↑（设计修正）**　**修正**：动态 chunk_n 被 evaluator 校验否决（issue #1：chunk 长度与 metadata 不符=REJECTED；metadata 握手固定），上轮 v0 伪代码作废。修正后三件套：(a) **hold-padding**：T_a 全局固定，返回有效段 [0,k) + 尾段复制末帧——k 由模型预测轨迹的能量衰减点（速度趋零）确定，pad 是「预测已收敛」的显式化而非浪费；诚实账本：pad 占空比会被主办方统计看到，约束 ≤40% 且值域合法；(b) 全局 T_a 选型交给 C13；(c) **异步感知**：chunk 执行窗口（30Hz×T_a ≈ 0.27–1.07s）是免费计算窗口，SceneKeeper 检测/状态机在窗口内跑，下个 get_action 直接取结果。

**C6 任务家族条件化 ○=**　同 v1，合规性待手册。补充：tasks.parquet 实证 5 模板/任务 → 32 类指令分类器可行性升级为「高置信」；家族信息供 SceneKeeper 状态机与 EvalBandit 分层使用。

**C7 双臂协调先验 ○=**　同 v1，小增益项。

**C8 干扰检测-重定位-恢复 ↗**　全部能力并入 SceneKeeper（0.004），不再单列。

**C9 世界模型离线挖掘 ↓**　降权：与 RL-Spice 重叠、算力大、GigaBrain 已占 world-model+RL 位。保留「离线失败模式挖掘」子项，第 3 轮后再评估。

**C10 部署可信度工程 ★=**　同 v1（动作裁剪、超时回退、并发压测）。新增落地捷径：issue #1 的 conformance 套件（stdlib unittest、9 tests、不动 tests/ 外文件）可直接 fork 为 CI 门。

**C11 HRI 干扰行为学 +新增 ○**
- 动机：人为干扰是 5 类评测场景之一，官方数据零覆盖；干扰后的步骤分保护是直接得分手段（回到正轨则步骤分不塌）。
- 内容：干扰者行为分类（挡视线/推臂/拿走目标物/放置障碍/持续逗留）× 响应模式库（冻结保持/退让-等待/绕行重抓/放弃-重置子目标）× 仿真人形注入（动捕重定向到人形 mesh，与 C1 管线共享）。
- 与 Tripwire（2611.27182）的差异：Tripwire 是「agent 每步自写绊线」的训练无关 harness；我们落进 UniBot 接口现实——绊线只在 chunk 间生效，响应切换通过下一 chunk 的目标/提示/子策略选择实现。Tripwire 是方法论来源非竞品。
- 可行性：中。风险：响应切换抖动（频繁冻结/恢复浪费时长扣步骤分）→ 滞回 + 冷却期防误触发。

**C12 Real2Sim 资产工厂 +新增 ○→并入 C1**
- 动机：C1 最大风险是复刻保真度；同一物体在千级 episodes 反复出现（SpellRobot 字母块 ×1018 eps × 4 相机 × 千次位姿变化），足以做物体级重建（Gaussian Splatting/NeRF，位姿锚定来自数据集 state_ee/torso 标定）。
- 差异：不是通用场景重建，是**物体级资产库自动生产**：按检测框裁剪 + 位姿聚合 + 每物体一次重建，可扩展至 32 任务物体全集。
- 可行性：中高；单物体试点 1 周；难点为反光/遮挡物体的多视角配准、AV1 压缩伪影、腕相机运动模糊。步骤：E3 试点（SpellRobot 字母块）→ Chamfer/重投误差判 go/no-go → 批量。物理属性（质量/摩擦）仍需手标。

**C13 EvalBandit 评测在环自适应 +新增 ★**
- 动机：真机评测时段是唯一有真实 reward 的环境（per-task 成功/步骤分/runs 日志）；把接口超参当 arms 是全场最便宜、最独占的 RL 落点，顺带校准可信度指标（延迟/动作统计）。
- arms（v0）：T_a ∈ {8,16,32}（每次提交一档，跨提交探索）、image_resize 档位、帧堆叠配置（head 相机 [-2,0] 与否）、指令模板改写（tasks.parquet 5 模板池外改写的稳健性）、checkpoint 选型。
- 机制：按任务族分层的 Thompson/UCB；每评测时段 = 一批 trials；先仿真 dry-run 估方差与每 arm 所需 trials。多端口异构配置（不同端口不同 T_a）作为灰色选项**待手册确认，默认不用**。
- 风险：评测时段昂贵、trials 少；官方若限提交次数则预算紧；过拟合评测机器人状态。

## 0.004 主推方案 v1：GenAnchor ⊕ SceneKeeper ⊕ RL-Spice ⊕ EvalBandit

（分工：GenAnchor=训练侧数据引擎（C1+C3+C12）；SceneKeeper=推理侧语义记忆与绊线监督（C5 修正+C8+C11+C4）；RL-Spice=训练侧 RL 精修（C3-RL+C9 残留）；EvalBandit=接口侧评测在环（C13+C10）。）

```
                    ┌────────────────────────────────────────────┐
                    │            PolicyService（每端口一实例）      │
 obs(4cam+state) ──▶│ ①异步感知队列 → SceneKeeper 感知栈           │
   （get_action 时） │   （开词表检测→物体跟踪→任务状态机）           │
                    │ ②绊线评估（chunk 间）→ 响应模式选择           │
                    │ ③VLA 部署头（蒸馏量化）→ chunk 生成          │
                    │ ④hold-padding + sanitize（C10）             │
                    └────────────────────────────────────────────┘
 训练侧：官方32k ┐
          sim变体 ├→ 阶段1模仿（埋 SSG 注释前缀伏笔）→ 阶段2 RL-Spice
          恢复数据 ┘        （Q-chunking 残差，失败片段课程）→ 阶段3蒸馏
                         ▲ 资产工厂(C12) 喂 sim 保真度
 评测侧：预订时段 → EvalBandit(arms=T_a/resize/堆叠/模板/checkpoint) → 回写部署配置
```

**SceneKeeper 细节设计**：

1. **感知栈**（跑在 chunk 执行窗口，不占响应时钟）：
   - 高位双相机 480×640 → 开词表检测（YOLO-World/GroundingDINO 蒸馏 ≤50M 小模型，TensorRT）→ IoU+外观 embedding 跟踪（ByteTrack 级）；
   - 腕相机在抓取前做目标验证（框内视觉变化 = 夹取成功证据）；
   - 无深度通道 → 物体平面位置用「高位相机桌面单应 + 桌面标定」近似（误差 ±1–2cm，对重定位触发足够）。
2. **记忆 schema（episode 内，reset() 清空）**：
   ```
   SSG = {
     objects: [{id, cls, bbox2d, xy_plane, confidence, last_seen_t}],
     task_state: 家族状态机当前步（如 stack: [base_done, level_1_done, ...]），
     events: [{t, type: moved|removed|human_enter|grasp_fail, evidence}],
     budget: {elapsed, est_remaining}
   }
   ```
   状态机由 language → 家族分类（32 类）→ 家族模板库驱动；模板库从 tasks.parquet + 官方数据 episode 段结构离线构建（E1）。
3. **绊线集（训练无关，借 Tripwire 思想落进 chunk 间隙）**：
   - 目标物消失/位移超阈（跟踪框跳变或消失）；
   - 人手/新物体进入工作区（开词表 person/unknown 类）；
   - 意图-场景失配（VLA 上一 chunk 的 EE 轨迹指向 vs 目标物当前平面位置偏差超阈）；
   - 卡死检测（连续 n chunk EE 位移 < ε 而任务状态未推进，阈值按阶段分箱——旧主题遗产 0.006-1）。
4. **响应模式库（chunk 间切换，滞回防抖）**：冻结保持（默认 1 chunk）/ 退让-等待 / 重定位-重注入（改写下一 chunk 的 language 前缀如「the {obj} was moved.」+ 恢复子策略头）/ 放弃-重置子目标。切换需连续 2 个绊线触发（滞回）+ 冷却期。
5. **重注入两条通道**（E5 先离线验证）：(a) language 通道：episode 级常量由评测器下发，但策略进程内部可改写自己模型的 prompt（评测器不感知）；(b) 状态通道：SSG 摘要编码为 token 前缀注入部署头——**前提是阶段 1 训练时以 ~5% 概率加入「SSG 注释前缀」数据**（训练时埋伏笔、部署时才可用；这是 GenAnchor 阶段 1 就要做的决定）。

**hold-padding（C5 修正核心）**：
```
metadata.action_chunk_size = T_a（全局固定，握手声明；T_a∈{8,16,32} 由 EvalBandit 定）
get_action(obs):
    A = model.infer(obs)                 # (T_a, d)
    k = energy_decay_horizon(A)          # 预测轨迹速度趋零点（收敛即 hold）
    k = max(k, int(T_a * 0.60))          # pad 占空比 ≤40%
    A[k:] = A[k-1]                       # 尾段保持
    return sanitize(A)
```

**RL-Spice（次主推，排在 GenAnchor 之后）**：
- 形态：非对称 actor-critic（critic 吃特权观测：真实物体位姿/接触状态），actor = 冻结 VLA + 低秩残差头；动作块级信用分配（Factored Q-Chunking 2612.30343）。
- 奖励：步骤分对齐的里程碑（每任务家族 3–6 个里程碑，从官方数据 episode 段结构自动提取，E1）+ 终局成功 − 时间罚（Vision-Language Judges 2612.33811 提示：VLM 判据可防 reward hacking，作后备）。
- 课程：C3 恢复数据行为克隆预热残差头 → 只对失败片段在线精修（HATSUNE 式）→ 接触型 7 任务 + 状态型 6 席优先。
- 算力：共享 C1 仿真栈后增量约 800 GPU·h/轮。

**EvalBandit 接入点**：每次真机评测时段产出 per-task 成功/步骤分 → 按任务族更新后验 → 回写 T_a/resize/checkpoint。E6 先估每 arm trials 需求。

**PolicyService 伪代码 v1**（替换上轮 0.004 v0 的动态 chunk 版）：
```python
class AnchorPolicyV1:
    def __init__(self):
        self.model = load_distilled_vla()        # 量化部署头
        self.ssg  = SceneKeeperStack()           # 感知栈+状态机+绊线（线程池异步）
        self.pad_limit = 0.40
        self.hist = {}                           # 每端口独立状态（reset 隔离）
    @property
    def metadata(self):                          # 全程固定（issue #1 校验）
        return {"control_space": "joint",
                "obs_delta_indices": {
                    "observation.language": [0],
                    "observation.images.cam_left_high":  [0],
                    "observation.images.cam_right_high": [0],
                    "observation.images.cam_left_wrist": [0],
                    "observation.images.cam_right_wrist":[0],
                    "observation.state.left_arm":  [-3, 0],
                    "observation.state.right_arm": [-3, 0],
                    "observation.state.left_gripper":  [-3, 0],
                    "observation.state.right_gripper": [-3, 0]},
                "image_resize": {"observation.images.cam_left_high":  [240, 320],
                                 "observation.images.cam_right_high": [240, 320]},
                "action_chunk_size": 16, "token": TOKEN}
    def reset(self):
        self.ssg.reset(self.last_lang)           # 家族分类→状态机初始化
    def get_action(self, obs):
        self.ssg.enqueue(obs)                    # 异步感知（不阻塞本步响应）
        mode = self.ssg.tripwire_and_mode()      # 绊线→响应模式（chunk 间决策）
        A = self.model.infer(self.ssg.reinject(mode, obs))
        A = sanitize(A)                          # NaN 防护+值域裁剪（C10）
        k = max(energy_decay_horizon(A),
                int(len(A) * (1 - self.pad_limit)))
        A[k:] = A[k - 1]                         # hold-padding
        return {"meta.token": TOKEN,
                "action.left_arm":  A[:, 0:7],  "action.right_arm": A[:, 7:14],
                "action.pivot":     A[:, 14:21],
                "action.left_gripper":  A[:, 21:22], "action.right_gripper": A[:, 22:23]}
```

## 0.005 数据与算力预算 v1（增量标注）

| 项 | 数据 | 算力 | 变化 |
|---|---|---|---|
| E1 侦察 | 3 个数据集 ~60GB（**gating 已解除，立即可做**） | 1 GPU·天 | 解除阻塞 |
| E3 仿真 spike + C12 试点 | SpellRobot 字母块重建 | 8 GPU × 4 天 | +1 天 |
| 阶段1 模仿 + SSG 前缀伏笔 | 官方 32k 全量 | ~320 GPU·h | +5% |
| 阶段2 RL-Spice | sim 恢复+干扰变体 ~100k eps | +800 GPU·h（共享栈后） | 新增 |
| SceneKeeper 感知栈 | 32 任务物体类别表 + 2k 框标注 | ~50 GPU·h（蒸馏） | 新增 |
| E6 EvalBandit dry-run | 仿真网格 | ~200 GPU·h | 新增 |

## 0.006 旧主题方法学遗产（压缩保留 3 条）

1. 相位/阶段分箱稳健标准化 → 任务阶段条件化的异常检测（卡死绊线阈值按阶段分箱）。
2. conformal 异常门控 → 绊线阈值校准（按家族×阶段分组的 conformal 分位数，控制误触发率）。
3. 分层竞技场思想 → 自建 sim 泛化竞技场按（5 场景 × 32 任务 × 4 状态簇）分层报告，拒绝边际均值。

## 0.007 实验计划（第 2 轮执行，E1–E6）

| 编号 | 实验 | 产出/判据 |
|---|---|---|
| E1 | 数据侦察（gating 已解除）：下载 SpellRobot/PlugInEthernet/StackBowls；核对榜单名↔HF 名（Open Pill Bottle/Stack Cups 两处存疑）；统计指令模板、episode 段结构（里程碑提取）、相机命名比对（head_stereo_left↔cam_left_high 帧内容）、**物体出现频率表**（C12 选目标） | 模板表×32；里程碑库 v0；命名映射表 |
| E2 | 基线复现：官方数据微调小型 VLA（先仿真管线） | 32 任务 sim 成功率基线；失败模式分类（对照状态簇/接触簇预测） |
| E3 | 仿真复刻 spike + **C12 试点**：SpellRobot 字母块跨 episode 多视角重建 | 重建质量（Chamfer/重投误差）；go/no-go |
| E4 | 变体生成器 v0 + **C11 人形干扰注入**（动捕重定向 4 类干扰 × 50 变体） | 干扰变体库；恢复触发率统计 |
| E5 | **SceneKeeper 离线回放评测**（零真机成本）：官方数据回放测检测精度/跟踪 ID 保持/状态机推进正确率/绊线误报率；两条重注入通道的扰动量化 | 误报率<5% 且状态机正确率>80% 为 go |
| E6 | EvalBandit dry-run + conformance 套件集成（issue #1 代码 fork 进 CI） | 每 arm trials 需求估计；CI 全绿 |

## 0.008 风险与开放问题（更新）

1. **规则黑箱（最高优先）**：模块化管线（SceneKeeper 在策略进程内）是否合规、评分公式、多端口异构配置——全在飞书手册。降险预案：若「单模型」解释为纯端到端，SceneKeeper 降级为训练时辅助任务形态（SSG 前缀训练、部署时模型自含），增益预期减半但仍保留。
2. 榜单不可复核（EdgeOne 拦截 + JSON 无存档）——0.002 快照时效存疑；runs.html 监控同样受阻，待浏览器会话。
3. hold 占空比 ≤40% 是拍脑袋值，E6 仿真里扫；pad 段动作统计会被主办方看到，观感风险。
4. 重注入可能扰动策略分布（E5 量化）；进程内改写 prompt 的合规边界待手册。
5. 异步感知算力并发：N 端口 × 检测器 + VLA 推理显存预算（检测器 ≤50M 蒸馏是硬要求）。
6. RL-Spice 依赖 C1/C12 成熟、链路长——执行顺序：E1 → E5（SceneKeeper go/no-go）→ C13/C10 先落地 → RL-Spice 最后。
7. 任务名两处对不上（Open Pill Bottle / Stack Cups），E1 核对；若榜单含 HF 之外任务，C1 复刻清单要补。

## 0.009 本轮检索日志（全部一手链接，检索日期 2026-12-23）

- 官网拦截证据：`curl -I https://unibot.unitree.com/leaderboard.html` → HTTP/2 567，server: TencentEdgeOne（含浏览器 UA 复测同结果）；Wayback 壳快照 http://web.archive.org/web/20260815124101/https://unibot.unitree.com/leaderboard.html；CDX http://web.archive.org/cdx/search/cdx?url=unibot.unitree.com/leaderboard_data.json → 空（未存档）。
- GitHub：https://api.github.com/repos/unitreerobotics/unibot_submission（2 commits，pushed 2026-08-21）；README v2（https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md）；issue #1（https://github.com/unitreerobotics/unibot_submission/issues/1，创建于 2026-12-22）。
- HF：数据集总表 https://huggingface.co/api/datasets?author=unitreerobotics（32 任务 gated:False，批次 2026-10-14）；G1_Dex1_SpellRobot meta（info.json 1018 eps/951,972 帧；tasks.parquet 5 模板）。
- arXiv（API 实测，https://export.arxiv.org/api/query）：PlanSpan 2612.36206（2026-12-22，RL 训练执行时域）；Tripwire 2611.27182（2026-11-20，人为干扰自编程中断）；HATSUNE 2612.34118（2026-12-21，失败片段残差 RL）；Factored Q-Chunking 2612.30343（2026-12-18）；Adaptive Q-Chunking 2605.05544（2026-05-07）；ExRL 2611.13482（2026-11-10，长 chunk 执行长度控制）；One Advantage Many Denoising Steps 2612.30083（2026-12-18，Flow-VLA RL 信用分配）；Scaling RL in World Models 2612.35592（2026-12-21）；Rehearsal 2612.34257（2026-12-21）；Vision-Language Judges 2612.33811（2026-12-21，防 reward hacking）；ForceSteer 2612.37085（2026-12-22）；GigaBrain-0 2510.19430 / 0.5M* 2602.12099 / R0 2612.26856 / 0.7 2608.15875；MolmoAct 2508.07917；GR00T N1 2503.14734 / N1.7 2609.18108；OGScene3D 2603.16301；ANCHOR 2604.25323；语义地图综述 2501.05750。
- 搜索引擎（DuckDuckGo html/lite）返回 202 挑战页不可用——文献检索改走 arXiv API。

**本轮一句话押注**：最值得押注的创新点 = **SceneKeeper（语义工作台记忆 × 绊线中断 × chunk 间重注入）**——唯一不依赖 sim2real 突破即可在真机兑现的结构性留白，E5 离线回放可零真机成本给出 go/no-go。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 主题 第 1 轮（灵感词：人机交互 / 语义地图 / 强化学习）

> 检索日期：2026-12-23。本轮为 UniBot 主题灵感循环第 1 轮，承接产物区种子情报（上轮 0.001–0.008：接口规范、榜单 8 模型快照、C1–C10 清单、GenAnchor-Arena v0）。工作方式：先复核赛事信息 → 把灵感词「翻译」进 UniBot 约束框架 → 用缺口深化/修剪 C 清单（不推倒重来）→ 产出主推方案 v1 与第 2 轮实验计划。

## 一、先核实：本轮情报的三个状态变化（证据见产物区 0.001 / 0.009）

1. **官网被拦截，榜单无法复核。** unibot.unitree.com 现对所有非浏览器指纹请求返回 HTTP 567（腾讯 EdgeOne 安全策略；实测 curl、带完整浏览器 UA 均被挡）。Wayback 只有 2026-08-15 的页面壳快照，且 CDX 索引显示 leaderboard_data.json 从未被存档。上轮 0.002 的 8 模型榜单快照是唯一工作基线，时效性存疑，本轮降级为「待复核」。教训入库：官网数据抓到后立即存本地副本；后续轮次改用注册账号的浏览器会话取数。
2. **HF 数据集解除 Gating——本轮最大的好消息。** 上轮记录「数据集 Gating、API 401」；本轮实测 `gated: False`，且 2026-10-14 批次恰好 32 个任务数据集（HangCup…RemovePinnedNote）。SpellRobot 实测 1018 episodes / 951,972 帧 / 30fps。E1 侦察的阻塞解除；且**任务清单获得 HF 侧一手印证**：上轮榜单可见的 18 个任务名中 16 个与 HF 数据集对齐，2 处存疑（Open Pill Bottle 无对应数据集、Stack Cups vs StoreCups 命名冲突），记入 E1 核对项。另外 meta/tasks.parquet 里有**官方指令模板：每任务 5 条改写句、`@` 分隔**（如 SpellRobot 的 5 种说法）——任务分类器（C5/C6/C13 的前提）可行性从「待验证」升级为「有实证」。
3. **GitHub 透出校验细节，推翻上轮一处设计。** 仓库代码 2 commits 未变（最后 push 2026-08-21），但 2026-12-22（昨天）出现 issue #1：社区在写接口一致性测试套件，透出 evaluator 硬校验——**返回 action 的 chunk 长度必须与 metadata 声明一致，否则 ACTION REJECTED**；obs offsets 必须含最新帧；token 每步校验；「live policy 集成失败」的措辞佐证参赛队正在真机集成（比赛是活的）。这直接推翻上轮 0.004 伪代码「reset 时按任务动态改 chunk_n」：metadata 握手时固定、全程校验一致，**动态 chunk 不可行**。工程修正见产物区 0.004 v1（hold-padding 方案）。

## 二、三个灵感词的「翻译」：从词到 UniBot 约束框架

（翻译原则：灵感词本身没有价值，价值在于它指向的**结构性缺口**。UniBot 约束框架：obs 无力/触觉通道；chunk 内开环不可中断；language 是 episode 级常量；延迟与动作统计计入可信度；通才单模型按平均成功率+步骤分排名。）

- **人机交互 → 「chunk 之间才是决策点」。** UniBot 里「人」有两个身份：干扰者（5 类泛化场景之一「人为干扰」）与评分者（延迟/动作统计即印象分）。chunk 内开环无法回避，但 evaluator 执行 chunk 的时间（30Hz × T_a ≈ 0.27–1.07s）是策略侧的**免费计算窗口**——响应时钟只在 get_action 调用时计时，chunk 执行期间我们可以随便算——且 chunk 之间的调用点是唯一的重规划时机。HRI 文献恰好有对口新工作：**Tripwire**（arXiv 2611.27182）——训练无关、事件驱动的「自编程中断」harness：每次调用时预设绊线（目标物消失、人手进入、位姿偏差超阈），绊线触发才打断。它与「chunk 内不可中断」精确互补：**把监督做成绊线，而不是把监督做成每步检查**。
- **语义地图 → 「桌面任务的本质是状态机」。** 榜单最难 12 任务里 SpellRobot（21.8）/ Organize Stationery（22.5）/ Stack Bowls（24.1）这类任务，难的从来不是抓取运动（官方演示里都有），而是**记状态**：哪个块已放、下一个放哪、杯子叠到第几层。VLA 是无记忆的 reactive 映射（chunk 内开环放大了这一点），上轮 C8 只做了「期望 vs 视觉一致性检测」，本轮升格为完整的**语义工作台记忆**：开词表检测 + 物体级跟踪 + 任务状态机 + chunk 间重注入。组件成熟度有文献背书（OGScene3D 2603.16301、ANCHOR 2604.25323、语义地图综述 2501.05750），缺的只是在「固定桌面 + 4 固定相机 + 32 已知任务」这个封闭场景里把它做轻、做稳、做进 API 约束内。
- **强化学习 → 三个落点按性价比排序，且要绕开已占位者。** (i) **评测在环**：榜单反馈本身就是 reward——把真机评测时段当 bandit 环境，调接口超参（T_a、resize、帧堆叠、指令模板），最便宜、独占性最强；(ii) **chunk 同构的 RL**：Q-Chunking 系列（Factored Q-Chunking 2612.30343、Adaptive Q-Chunking 2605.05544、ExRL 2611.13482）与 API 的 chunk 强约束天然同构；HATSUNE（2612.34118）证明只练「失败片段」的时域局部化残差策略大幅省交互与人类复位；(iii) **RL 学执行时域**：PlanSpan（2612.36206，前天刚出）用 RL 训练 horizon 策略——方向刚热，但没人结合「metadata 固定 + hold-padding」的接口现实。**警戒**：GigaBrain 家族（榜单在列）本身就是 world-model + RL 路线（GigaBrain-0.5M* 2602.12099、GigaBrain-R0 2612.26856 递归自我提升在线 RL）——RL 不是无人区，我们的差异化必须落在「接口级 RL + 场景记忆条件化」，而非泛泛的「我们也用 RL」。

## 三、缺口 → 对 C 清单的深化与修剪

1. **C8 升格为主推核心 SceneKeeper**（语义工作台记忆 + 绊线中断 + chunk 间重注入）：从上轮的「干扰检测-重定位」扩展为带状态机、记忆 schema、异步免费计算窗口结构的完整推理侧系统。主攻「状态记忆型」任务簇（16 个任务，含最难 12 中的 6 席）。
2. **C5 拆解修正**：动态 chunk 被接口校验否决 → 保留三件套：(a) hold-padding 模拟变时域（有效段 k + 尾段保持）；(b) 全局 T_a 选型交给 EvalBandit；(c) 异步感知利用 chunk 执行窗口。
3. **新增 C11 HRI 干扰行为学**：干扰者分类（挡视线/推臂/拿走目标物/放置障碍）× 响应模式库（冻结/退让/绕行重抓）× 仿真人形注入（动捕重定向）。与 C3 恢复数据共用管线，与 Tripwire 差异化为「绊线只在 chunk 间生效」。
4. **新增 C12 Real2Sim 资产工厂**：同一物体在千级 episodes 反复出现（SpellRobot 字母块 ×1018 eps），跨 episode 多视角聚合做物体级重建 → 直接喂 C1 的复刻保真度（上轮 C1 最大风险「复刻保真度不足」的结构性缓解）。
5. **新增 C13 EvalBandit 评测在环自适应**：真机评测时段 = 探索预算；arms = 接口超参 + checkpoint 选型；先仿真 dry-run 估样本需求。
6. **C3 升级为 RL 化**：oracle 模仿 → RL 残差两段式（HATSUNE 式失败片段训练），oracle 只保留为初始策略/奖励塑形来源。
7. **修剪**：C9 世界模型降权（与 RL-Spice 重叠、算力大、GigaBrain 已占位）；C4 并入 SceneKeeper 探查模式；C2 维持可选；C6/C7 维持待手册。

## 四、本轮最大风险（一句话）

SceneKeeper 的全部增量押在「模块化管线合法 + 语言/记忆重注入不扰动策略分布 + 异步检测算力够用」三个未验证假设上——而规则手册（模块化是否合规、评分公式）仍未读到，若「单模型」被解释为纯端到端，SceneKeeper 必须降级为「训练时辅助任务」形态（SSG 注释前缀在阶段 1 埋伏笔、部署时模型自含），增益预期减半但仍保留。

## 五、一句话押注

**本轮最值得押注：SceneKeeper（语义工作台记忆 × 绊线中断 × chunk 间重注入）**——它是榜单头部「均匀 VLA 微调」结构性留白中唯一不依赖 sim2real 突破即可在真机兑现的增量，三个灵感词在它身上汇成同一个架构，且 E5 离线回放实验（零真机成本）可在下一轮直接给出 go/no-go。
<!-- IDEA:END -->
