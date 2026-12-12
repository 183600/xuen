# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U9 轮产物区：UniBot 参赛创新点清单 v9

## 0. 方案概览 v9

### 名称：**PROGRESS-UNIBOT v9 · LEDGER-REHEARSE**

主干不变：UnifoLM-VLA-Base 底座（F80）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1 FLEET-SERVE + U6 纵轴三件套 + U7 横轴先验 + U8 语义状态与交付层（W8 RUBRIC-LEDGER / W9 MVP-SLICE）。杠杆由十六升为**十八**（净增 2，剪 0——本轮剪枝对象全部是"从未立项的诱惑"，不伤存量）：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注/接口/现场/奖励/数据/策略/感知几何 | 继承 | U1-U4 定义 |
| L8 | W1 FLEET-SERVE | 继承 | 一份权重 + N 端口 + 每端口上下文槽与回退缓存 |
| L8' | W2 底盘纪律 | 继承 | 底盘常量化（F75），动作预算全投双臂 |
| L9 | W4 TWIN-LOOP | **U9 接线** | 回放指标 ↔ 孪生自动裁判 ↔ 真机探针三层同口径 |
| L10 | W5 SPEC-EXEC v2 | 继承 | 窗口承载证据复核/互证/扰动检测 |
| L11 | W6 TOOL-API | **U9 扩充** | 吸收 RobotSkills 技能卡先验（fold 七阶段/双手拿放/颜色-数字排序）+ 扩容数据挖掘的铰链参数 |
| L12 | W7 OBJECT-BRIDGE | 继承 | 家族+属性条件先验；形状 DINOv2 / 属性 CLIP-or-Qwen2.5-VL |
| L13 | T2 两阶段课程 | **U9 扩容** | Stage-B 语料加入 DEX1-EXPAND（149 集 → 残差族映射采样） |
| L14 | W8 RUBRIC-LEDGER | 继承 P0 | 得分点程序 + 可撤销证据账本；编译阶段由 L18 承接 |
| L15 | W9 MVP-SLICE | 继承 P0 | 特性开关 + G0-G5 验收门 + 异常防火墙 + 模态声明预算；**G2/G5 孪生化** |
| L16 | ATTR-CF + GEO-JITTER + 步骤级弱监督 | **U9 扩轴** | 外观轴（U8）+ **几何轴（新）**：对齐官方扰动分布 |
| **L17** | **W10 REHEARSE-TWIN（Gazebo→评测孪生）** | **新增 P1** | 三层评测金字塔 + 场景 DSL + 真值裁判 + 引擎抽象（Isaac Lab/MuJoCo/Gazebo 可换） |
| **L18** | **W11 LLM-COMPILE（大语言模型→离线编译）** | **新增 P0** | rubric 双门编译 + 指令增广 + Qwen2.5-VL 嵌入底座 + M1 日志离线审计 |

**优先级**：P0 = W8 路由表/步骤程序（经 W11 编译）→ W9 异常防火墙与模态声明 → DEX1-EXPAND 快照与筛选（E-U9.2）→ E-U8.4 协议自检；P1 = W10 孪生 v0、GEO-JITTER、步骤头、属性/指令嵌入选型、RobotSkills 先验接入。

**本轮方向纠偏（一句话版）**：LLM 只当离线编译器/增广器/嵌入/审计（协议禁止在线，F72/F73）；仿真只当评测回归孪生（不训策略、不练视觉）；sim2real 只当三层金字塔 + 定向增广 + 数据扩容（不做域随机化 RL）。

---

## 1. 事实卡 v9

### 1.1 本轮新核实（F79-F87，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F79** | 榜单/runs 仍 Coming Soon；提交仓库 2 commits（pushed 2026-08-21）、**issues 全空**、7★/6 forks；无任何第三方方案/榜单解读 → 榜单头部分析不可执行，以资产深挖替代 | unibot.unitree.com 四页 + api.github.com/repos/unitreerobotics/unibot_submission{,/issues} |
| **F80** | 模型身份：**UnifoLM-VLM-Base = Qwen2.5-VL**（`qwen2_5_vl`，4 分片，下载 649）；ER-1/ER-Flow = **Qwen3-VL**（279/75）；VLA-Base 卡片"UnifoLM-VLA-0"：单策略 12 类任务、文本+2D/3D 空间语义继续预训练、config.yaml+pytorch_model.pt+dataset_statistics.json、**CC BY-NC-SA 4.0**；WLA-1.0-Base（Apache-2.0，带 tokenizer）；WMA-0-Base 单 ckpt | huggingface.co/api/models?author=unitreerobotics + UnifoLM-VLM-Base/VLA-Base 模型卡 |
| **F81** | **官方 Isaac Lab 平台**（unitree_sim_isaaclab，582★，2026-12-10）：g1d/g129 均可挂 **Dex1**（`--enable_dex1_dds`）；DDS 与真机同域；Launcher：**seeded reset、同步 joint/object/reward 状态、MCP**；**sysid 管线**（延迟/armature/摩擦/bias → 仿真回放验证）；相机内外参文档（uni_calib）；资产含 **g1_d_with_dex1_1.urdf**（HF unitree_sim_isaaclab_usds，public，2026-12-03）；示例 `Isaac-PickPlace-Cylinder-G129-Dex1-Joint` | github.com/unitreerobotics/unitree_sim_isaaclab README |
| **F82** | Gazebo/MuJoCo 锚点：unitree_ros/robots/**g1_d_description**（1664★）；MuJoCo Menagerie **unitree_g1**（g1_with_hands.xml、MJX 场景）；官方 unitree_mujoco（1335★） | api.github.com/.../unitree_ros/contents/robots + mujoco_menagerie/unitree_g1 |
| **F83** | **unitree_robotskills**（Apache-2.0，2026-12-12，17 技能，Agent Skills 标准）：**g1d-fold-cloth（头+腕图像、七阶段叠衬衫）**、g1d-chess/gomoku（双手拿放）、r17a-marker-sort（颜色-数字顺序）；真机视频验证 | github.com/unitreerobotics/unitree_robotskills README |
| **F84** | **uni_calib v0.2.1**：**头立体对外参（eye-to-hand，G1_D/G1/R1-A7-D/H2-D）**、腕部 eye-in-hand、Pinhole(k1,k2,p1,p2,k3)/KB4、ChArUco、reference_link 记录 | github.com/unitreerobotics/uni_calib README |
| **F85** | **数据面**：**G1_Dex1 共 149 集，全 public/非 gated**（LeRobot v3.0，robot_type=unitree_g1，30fps）；挑战 32 中已确认 30 个映射：**28 个仍 2026-10-14，2 个被改**（T09 Toolbox_Storage 11-16 → 293 eps/494,766 frames；T28 Store_Earphones 11-16 → 373 eps/387,709 frames）；fruit_basket_collection/open_pill_bottle 名称待确认（E-U9.2）；**37 个非挑战任务 11 月更新**（清单见 §2.2）；HangCup 对照 = 1043 eps/194,564 frames | huggingface.co/api/datasets?author=unitreerobotics + meta/info.json 实测 |
| **F86** | 协议面零变化（README 与 F72 一致） | unibot_submission README（重读） |
| **F87** | G1_WBT_SMPL_Inspire_*（Inspire 手）12-11/12 密集发布——本体不匹配，仅旁证，不引入 | HF datasets API |

### 1.2 继承

F1-F78 全部继承（本轮复验官网四页/仓库/模型面无协议级变化）。U8 冻结的评测口径继续有效：**94 得分点/3200 分；首步地板 1135（35.5/任务）；纯抓取 580（18.1）；G+P 核心区 2270（70.9）；残差 930（Z-I 铰链族 830 + 折叠族 100）**；完整 32 任务表与 160 条指令串在 E-U8.1/E-U9.1 产出的 rubric.json / instruction_bank.json 中维护，本文不再重复罗列。

---

## 2. 本轮完成的核查实验（E-U9.0：官方资产全景普查）

### 2.1 方法

HF API（`/api/datasets?author=`、`/api/models?author=`、`/api/datasets/<id>`、`resolve/main/meta/info.json`）+ GitHub API（`/orgs/unitreerobotics/repos`、repo、issues、contents）+ 官网四页直抓；全部 2026-12-12 执行。

### 2.2 资产四象限（结果）

| 象限 | 内容 | 对本方案的价值 |
|---|---|---|
| **协议** | unibot_submission（2 commits，issues 空） | 无变化；G0-G2 验收对象 |
| **数据** | 32 挑战集（28 冻结 + 2 更新）+ **117 个非挑战 Dex1 集（37 个 11 月更新）** | DEX1-EXPAND：Stage-B 扩容 + 残差先验挖掘 |
| **模型** | 8 个 UnifoLM；VLM-Base=Qwen2.5-VL（下载 649）；VLA-Base=CC BY-NC-SA | 底座选型 + 指令嵌入文本塔复用 + 许可边界（R37） |
| **仿真/工具** | isaaclab（Dex1+seeded reset+sysid+MCP）、mujoco menagerie g1_with_hands、unitree_ros g1_d_description、robotskills 17 技能、uni_calib、teleimager | W10 孪生 + W6 先验 + VIGIL 标定参数化 |

### 2.3 数据面关键数字

- G1_Dex1 总量 **149**（0 private、0 gated）；挑战 32 vs 非挑战 117；
- 11 月（11-12 ~ 11-20）改动 **39 集** = 2 挑战（T09/T28）+ **37 非挑战**；
- 样例规模：HangCup 1043 eps/194,564 frames；T09 现 293 eps/494,766 frames（**frames/episode ≈ 1688，明显长于 HangCup 的 187——工具箱任务的多步骤长程性可见一斑**）；T28 现 373 eps/387,709 frames。

### 2.4 非挑战 11 月任务 → 残差族映射（DEX1-EXPAND 的第一张筛选表）

| 残差族（对应挑战任务/分值） | 11 月新增同本体教材（节选） |
|---|---|
| **折叠族 F（T16 FoldTowel，100 分）** | Fold_Clothes、Fold_Clothes_Piece_By_Piece、Fold_Socks、Fold_Paper_Planes、Fold_The_Paper_Box、Hang_To_Dry_Socks |
| **插装/装配 Z-I（T05/T10/T26 插入；T12 拧转）** | Insert_Electronic_Components、Assemble_Mouse、Assemble_The_Gripper、Assemble_The_Watch_Band、Assemble_Stool、Install_The_Aluminum_Box、Jigsaw_Puzzle、Beading、Light_The_Birthday_Candles |
| **盖/锁/扣 Z-I（T09/T17/T18/T19/T23/T28/T29/T31）** | Jewelry_Box_Storage、Cosmetic_Storage、Notebook_Storage、Storage_For_Emergency_Kit、Tie_Sandal_Straps |
| **倾倒/工具/吸液（T14/T32）** | Sort_The_Pills、Replace_Mosquito_Liquid、Mix_Drinks、Wash_Cherries、Inflate_Basketball、Take_Out_The_Fan_And_Turn_It_On |
| **通用抓放/顺序（核心区加练）** | Packaged_Bread、Serve_Pizza、Stock_Beverages_On_Shelves、Shoe_Rack_Placement、Soap_Storage、Store_The_Badminton_Balls、Organize_The_Tweezer_Set、Pink_Tool_Storage_Hard |

**结论**：930 分残差族第一次有了**同一本体、同一管线、成体系**的免费教材——这是 U9 数据侧最重要的结构变化。

### 2.5 竞争面

榜单/runs/第三方解读均为零（F79）→ 头部方案分析不可执行；替代动作：把"公开资产 → 可执行评测"的转化率做到最高（W10/W11）。

---

## 3. W10 REHEARSE-TWIN 详设（Gazebo → 评测回归孪生）

### 3.1 三层评测金字塔

```
Tier-2 真机探针（M1，最稀缺）      ← 只做终审 + 校准采样；回收扰动类型/官方判定
   ▲ 校准门：秩相关 ≥0.8 且偏差 ≤5 分，未校准层不得用于决策
Tier-1 评测孪生（W10，中等成本）   ← 扰动场景脚本化回归、故障注入、账本真值、标定敏感度
   ▲ 校准门：与 Tier-0 同口径（94 得分点级自动裁判）
Tier-0 数据回放（最便宜）          ← 18.28M 帧 + 步骤标签 + ATTR-CF/GEO-JITTER
```

### 3.2 场景 DSL（F70 注记 → 可执行脚本 + 真值钩子）

```python
@dataclass(frozen=True)
class PerturbEvent:
    t_trigger: str            # "after_step:1" | "at_grasp" | "on_achieved:S2" | "t:12.5s"
    kind: str                 # "move" | "revert" | "remove" | "swap_color" | "distractor" | "bg_shift"
    target: str               # 实例选择器: "task_object:cup_red" | "container:rack"
    params: dict              # move: {"delta_xyz": [0, -0.10, 0]}; revert: {"to_state": "initial"}

@dataclass(frozen=True)
class Scenario:
    task_id: str              # "T01"
    base_scene: str           # "tabletop_v0"
    seed: int
    events: tuple[PerturbEvent, ...]     # 由 F70 注记逐条编译（LLM 生成 + 人工映射审计）
    judge: "RubricJudge"                 # 94 得分点级自动裁判（与 W8 TaskCard 同源）

class TwinRunner:
    """把 Scenario 变成'评测机'：ExampleEnv 兼容的 obs 发射器 + 真值查询接口。"""
    def __init__(self, engine):           # engine: IsaacLabTwin | MujocoTwin | GazeboTwin（统一接口）
        self.engine = engine
    def run(self, policy_server_port: int, scenario: Scenario, n_eps: int = 1) -> "TwinReport":
        rep = TwinReport()
        for ep in range(n_eps):
            self.engine.reset(scenario.seed)               # seeded reset（F81 原生支持）
            obs_emitter = self.engine.obs_emitter(spec=OFFICIAL_SPEC)   # 按 F72 语义发 obs
            ledger = EpisodeLedger(scenario.judge.card)
            while not self.engine.done():
                obs = obs_emitter.next()                   # 4 路 RGB + 12 状态键 + language
                self.engine.apply_due_events(scenario.events, now=self.engine.sim_time())
                chunk = rpc_get_action(policy_server_port, obs)          # 走真实 PolicyService
                self.engine.step(chunk)
                ledger.update(obs, self.engine.ground_truth())           # 真值钩子
            rep.add(ledger.score_stepwise(), ledger.revert_log)
        return rep
```

### 3.3 引擎选择矩阵（引擎只是渲染器，资产是 DSL+真值钩子）

| 层级 | 引擎 | 资产 | 用途 | 成本 |
|---|---|---|---|---|
| **Tier-A** | 官方 Isaac Lab（unitree_sim_isaaclab） | G1-D+Dex1 URDF、场景 USD、seeded reset、object/reward 同步、sysid、teleimager | 视觉级扰动回归、VIGIL 标定、E-U9.6 | 需 GPU（Isaac Sim 6.2） |
| **Tier-B** | MuJoCo（Menagerie g1_with_hands / 官方 unitree_mujoco） | 官方 MJCF、轻量 | 账本逻辑回归、协议回放、E-U9.5 大批量 | CPU 可跑 |
| **Tier-C** | Gazebo + unitree_ros g1_d_description | ROS 生态 | 备选/社区兼容 | 中 |

### 3.4 与 G0-G5 的对接

- **G2 韧性**：10 类故障注入从"一次性脚本"升级为孪生常态化场景（每次权重/路由/账本变更自动回归，端口存活率 100% 为门）；
- **G5 扰动鲁棒**：从"合成像素扰动"升级为"孪生场景扰动"（F70 注记逐条 → 事件脚本），判据不变（步骤分下降 ≤20%、回撤重做成功率 ≥80%）；
- **E-U8.9 回撤检测**：孪生是其天然 harness（真值已知 → 检测延迟/误报率可直接度量）；
- **W4 TWIN-LOOP**：回放指标与孪生自动裁判同口径（RubricJudge 单一实现，两处复用）。

### 3.5 明确不做

物理 RL 训练、渲染训练视觉主干、力控仿真、把孪生分数当真实分数外推（未过 E-U9.5 校准门前）。

---

## 4. W11 LLM-COMPILE 详设（大语言模型 → 离线编译/增广/嵌入/审计）

### 4.1 编译流水线（离线一次，产出被版本冻结）

```
32×info.json ─┐
160 条指令串 ─┼─▶ LLM 生成 TaskCard DSL ─▶ 门1 schema 校验 ─▶ 门2 守恒校验 ─▶ 94 步人工复核 ─▶ rubric.json v1（哈希+日期入库）
32 条中文    ─┘        （Step/skill/evidence_kind/槽位）   （枚举/类型）      （Σpts=100×32、步数一致、
                                                                              core/residual 与 U8 账一致）
```

```python
SKILLS = {"G", "P", "R", "ZI", "F"}
EVIDENCE = {"in_gripper", "in_container", "at_slot", "articulated", "folded"}

def audit_gates(rubric: dict, raw_infos: dict) -> list[str]:
    errs = []
    total = 0
    for tid, card in rubric.items():
        info = raw_infos[tid]
        pts = [s["pts"] for s in card["steps"]]
        if sum(pts) != 100:                       # 门2a：分值守恒
            errs.append(f"{tid}: sum(pts)={sum(pts)} != 100")
        if len(pts) != len(info["score_steps"]):  # 门2b：步数守恒
            errs.append(f"{tid}: step count mismatch")
        for s in card["steps"]:
            if s["skill"] not in SKILLS or s["evidence_kind"] not in EVIDENCE:   # 门1：schema
                errs.append(f"{tid}: illegal field {s}")
        total += sum(pts)
    if total != 3200:
        errs.append(f"global: total={total} != 3200")
    return errs            # errs 为空才允许 rubric.json v1 入库；任何非空 → 人工复核该任务
```

### 4.2 指令增广器（E-U8.6 的弹药厂）

每任务产出：≥20 条 LLM 改写（换词序/同义词/加敬语/繁简）+ 32 条中文简述对齐 + 20 条人工扰动改写（U8 已列）→ 路由压力集 32×(5+20+20)。**禁入热路径**：增广集只用于路由器测试与兜底嵌入库的对比训练。

### 4.3 嵌入底座（E-U9.7 候选）

| 候选 | 依据 | 预期 |
|---|---|---|
| UnifoLM-VLM-Base 文本塔（Qwen2.5-VL） | F80：与底座同源、零新增依赖 | 与训练分布最对齐，**首选** |
| CLIP 文本塔 | U8 原案 | 属性判别基准（E-U8.7 对照） |
| 词袋/Jaccard | F71 已知 160 串 | 精确层 + 兜底层（保持） |

### 4.4 离线审计员

M1 探针日志（每步 obs/动作/账本状态）→ 离线 LLM-as-judge 批处理 → 产出"账本误判模式报告"（如：at_slot 证据在容器遮挡时误判）→ 回流为账本判据修订。**永远离线、永远批处理、永不参与单步决策。**

---

## 5. 数据增量：DEX1-EXPAND（L13/L5 升级）

### 5.1 筛选规则（自动）

```python
def dex1_expand_filter(ds_meta) -> bool:
    return (ds_meta["robot_type"] == "unitree_g1"
            and ds_meta["codebase_version"] == "v3.0"
            and has_dex1_gripper(ds_meta)                    # gripper 行程/键与 F74 一致
            and feature_whitelist_ok(ds_meta["features"]))   # 不含 F74 特权模态依赖的训练假设
```

### 5.2 用途分配

| 用途 | 数据 | 方式 |
|---|---|---|
| Stage-B 语料扩容 | 117 非挑战集（先 37 个 11 月新集） | 按 §2.4 残差族映射设采样权重（折叠/插装族上采样） |
| Z-I 铰链先验 | Assemble_*/Jewelry_Box_Storage 等 | E-U9.4：夹爪事件 + 关节轨迹 → open_close 参数表（axis/range/速度） |
| step-progress 头 | 全体 Dex1 集 | E-U8.3 切段标注的语料扩容 |
| 折叠先验 | Fold_* 6 集 + RobotSkills g1d-fold-cloth 七阶段卡 | W6 fold 原语参数 + T16 专项课程 |

### 5.3 风险控制

非挑战任务分布偏移 → 每用途留 2 集做验证；T09/T28 必须用 11-16 后版本（与提测同版本，R51）。

---

## 6. 实验设计 v9（新增 E-U9.x；E-U1.x–E-U8.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U9.1** | **rubric 编译与双门审计**（与 E-U8.1 合并执行）：32 info.json → rubric.json v1 + instruction_bank.json，哈希+检索日期入库 | 双门零错误 + 94 步人工复核通过率 100%；任何 errs 非空 → 该任务回炉 |
| **E-U9.2** | **资产快照与 diff**：149 集 lastModified/episodes/frames 基线入库；重点 diff T09/T28 的 11-16 变化；确认 fruit_basket_collection/open_pill_bottle 数据集名 | 快照可复算；T09/T28 变化被定性（新增 episodes？修复？） |
| **E-U9.3** | **孪生 v0**：T01/T06/T27 × 5 类扰动脚本 × 200 episodes，全栈（PolicyService→路由→账本→防火墙）回归 | 零崩溃/零断链；账本-真值一致率 ≥95%；回撤检测延迟 ≤3 chunks（对齐 E-U8.9） |
| **E-U9.4** | **铰链先验挖掘**：Z-I 族扩容数据 → open_close 参数表 | 覆盖 ≥12/15 Z-I 任务；回放中先验引导 open_close 成功率 ≥ 基线 +10pp |
| **E-U9.5** | **三层校准**：同 20 episodes 过 replay 与 twin；RubricJudge 双跑 | 步骤分偏差 ≤5 分、秩相关 ≥0.8；探针到位后补 Tier-2 校准；未过 → 孪生降级逻辑台 |
| **E-U9.6** | **VIGIL 基线敏感度**：孪生中扫立体基线 3–8cm → 米级误差曲线（B30） | 给出"视差测深可用/不可用"的判据与容差 |
| **E-U9.7** | **指令嵌入选型扩展**：Qwen2.5-VL 文本塔 vs CLIP vs 词袋（160 官方 + 40 LLM 改写） | 与 E-U8.6 合并判据：召回 ≥95%、误路由 ≤2%；W7 属性轨选型同步确定 |
| **E-U9.8** | **GEO-JITTER 消融**：{无/平移±5cm/干扰物 1-3/背景} × leave-one-task-out | 未见位置+干扰物场景步骤分 ≥+5% 且不损伤原分布 |
| **E-U9.9** | **RobotSkills→W6 映射评审**：fold 七阶段卡、marker-sort 颜色-数字模式与 32 任务卡的映射 | T16 回放步骤分 +10 或判定"不可迁移并记录理由" |

**止损点**：E-U9.3 若孪生 obs 与评测 schema 无法对齐（B35）→ 孪生降级为"无渲染状态注入式逻辑台"，只保 G2/E-U8.9 用途；E-U9.4 覆盖 <12 → 先验降级为参考值不参与控制；E-U9.5 未达标 → 孪生分数永不外推，只做回归报警。

---

## 7. 风险登记簿 v9（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R47** | LLM 编译幻觉/漂移（B31） | rubric 错 → 账本/路由系统性偏差 | 中 | 双门 + 94 步人工审计 + 版本冻结 + 探针校准 |
| **R48** | 孪生偏差被误当真实信号（B32） | 优化错方向 | 中 | E-U9.5 校准门；未过即降级 |
| **R49** | 场景 DSL 与官方扰动语义错配（B33） | G5 彩排失真 | 中 | F70 注记逐条映射 + 人工审计 + 探针回收真实扰动 |
| **R50** | Isaac Sim 6.2 运维/GPU 门槛（F81） | 孪生延期 | 中 | Tier-B MuJoCo 轻量兜底；引擎抽象层 |
| **R51** | T09/T28 数据 11-16 变化未察觉（B34） | 训练/提测版本错配 | 低-中 | E-U9.2 快照 diff；训练与提测同版本 |
| R39-R46 | 继承 U8（指令集合、成功口径、账本-官方判定、特权模态、断链、分辨率、扰动盲区、合规） | — | — | 同 U8 |
| R25-R37 / R1-R24 | 继承 U6/U7 / U2-U5 | — | — | 同前 |

---

## 8. U10 轮待办

1. **E-U9.1+E-U8.1**：rubric.json v1 + instruction_bank.json 冻结入库（P0，W11 流水线首跑）；
2. **E-U9.2**：资产快照与 T09/T28 diff（P0）；
3. **E-U8.4**：协议自检 + 10 类故障注入（G0/G1/G2，P0）；**E-U8.2** 成功口径确认；
4. **E-U9.3** 孪生 v0（T01/T06/T27 × 5 扰动 × 200 eps）；
5. **E-U8.5 + E-U8.7 + E-U9.7**：模态配方 + 属性/指令嵌入选型；
6. **DEX1-EXPAND**：37 新集筛选入库 + E-U9.4 铰链先验挖掘；
7. **E-U8.3 步骤头、E-U8.6 路由鲁棒性、E-U8.8+E-U9.8 双轴增广消融、E-U8.9 回撤检测（孪生 harness）**；
8. **U6/U7 结转**：TWIN-LOOP（接孪生同口径）、E-U6.x/E-U7.x、W7 记忆库 v0、Stage-A；
9. **E-U9.5 三层校准 + E-U9.6 基线敏感度 + G4/G5 首验** → MVP-SLICE v0 验收报告。

---

## 9. U9 一句话押注

**本轮最值得押注的是 W10 REHEARSE-TWIN × W11 LLM-COMPILE 合成的「评测回归孪生」：官方把 94 个得分点与 5 类扰动写进公开资产（F68-F70），又把能精确重放这些扰动的仿真平台、Dex1 URDF、sysid 管线与相机标定工具全部开源（F81-F84），LLM 恰好是把"官方资产→可执行评测"翻译出来的编译器（F80 实证底座主干 Qwen2.5-VL 可复用），而 149 个同本体数据集（11 月刚扩容出成体系的折叠/插装族，F85）直接喂给 930 分残差区——三者合起来第一次让"没有真机"从劣势变成纪律：扰动无限次免费彩排、证据账本有真值校准、离线指标与榜单同口径，且每一件都不依赖任何未验证的物理保真度。**

**当前方案最大风险**：孪生的 obs/关节布局与评测机的映射（B35）与 LLM 编译语义漂移（B31/R47）——两者都有机器可判的验收门（E-U9.3 双门），且 W8/W9 的 P0 交付（路由表、异常防火墙、协议自检）不依赖孪生成立，可独立提测。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U9 轮想法区：UniBot 参赛创新点 · 灵感循环第 9 轮

**灵感词**：大语言模型、Gazebo、仿真到现实迁移
**谱系定位**：U1 感知地基（SC2M）→ U2 执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15/M1 探针）→ U4 感知几何层（VIGIL）→ U5 基础设施杠杆（W1 FLEET-SERVE/W2 底盘纪律/W3 几何奖励）→ U6 纵轴三件套（W4 TWIN-LOOP/W5 EMBED-EXEC/W6 TOOL-API）→ U7 横轴先验层（W7 OBJECT-BRIDGE/T2 两阶段课程）→ U8 语义状态与交付层（W8 RUBRIC-LEDGER/W9 MVP-SLICE/ATTR-CF）。任务书称本轮为"第 1 轮"，但状态文件谱系已到 U8 且留有 U9 待办，按"每轮深化与修剪、不推倒重来"的纪律，本轮记为 **U9 轮**。本轮三个词恰是 U1-U8 词典里**误读史最长**的三个——「在线 LLM」在 U8 已被剪、「通用物理仿真器」在 U6 已被剪、「盲目域随机化」从未被采纳——因此本轮的主任务不是新开战线，而是**给这三个词找到离线、零热路径、可证伪的合法身份**，并接到 W8/W9 已经验收过的骨架上。

---

## 0. 本轮先做的方向纠偏（三个词各自最贵的错误）

**「大语言模型」的误读**：最容易滑向"换更大的 LLM/VLM 当在线大脑"。纠偏有四条硬事实：协议没有对话通道（F72，`observation.language` 是 episode 级常量）、160 条指令串已知（F71）、§6 交互延迟与动作规律性被记录并与成绩并列展示（F73）、榜单仍空而无竞争情报可依赖（F79）。⇒ **LLM 的全部合法身份都在离线侧**，恰好四个：
1. **编译器**：W8 需要的 rubric.json（94 个得分点 → TaskCard/StepProgram/证据 schema）本来就是 E-U8.1 的手工劳动；LLM 把"人工读 32 份 JSON 抄表"变成"生成 + 双门审计（schema 门 + 分值守恒门）+ 94 步人工复核"的流水线；
2. **增广器**：E-U8.6 需要 ≥20 条/任务的人工风格扰动改写与中文变体，LLM 是唯一现实的产能；
3. **嵌入底座**：F80 实证 **UnifoLM-VLM-Base 就是 Qwen2.5-VL**（HF 标签 `qwen2_5_vl`，4 分片 safetensors）——指令嵌入与属性判别可直接复用官方底座文本塔（与训练分布同源、零新增依赖），与 CLIP/词袋对比选型（E-U8.7/E-U9.7）；
4. **审计员**：M1 探针日志的事后 LLM-as-judge 批处理分析（挖掘证据账本系统性误判模式），永远不进热路径。

**「Gazebo」的误读**：最容易滑向"用 Gazebo 搭全场景物理训练场、RL 训练、再 sim2real"。纠偏：Dex1 平行爪的接触保真度不可信、我们没有真机来验收迁移效果（B22）、U6 已剪"通用物理仿真器"。**但本轮联网核查挖出：官方仿真资产比预想齐全一个量级**（F81-F84）——官方 Isaac Lab 平台（unitree_sim_isaaclab，2026-12-10 推送）支持 **G1-D + Dex1 夹爪**（`--enable_dex1_dds`）、**seeded reset 与 joint/object/reward 状态同步**（= 脚本化扰动的现成钩子）、**真机 sysid 标定管线**（关节延迟/armature/摩擦/bias → 仿真回放验证）；Gazebo 侧 unitree_ros 自带 `g1_d_description`；MuJoCo Menagerie 有 `unitree_g1`（含 `g1_with_hands.xml` 与 MJX 场景）。⇒ 仿真的合法身份是**评测回归孪生（W10 REHEARSE-TWIN）**，其四个用途——故障注入无限次彩排（G2）、扰动场景脚本化回归（G5）、证据账本真值测试（E-U8.9）、VIGIL 标定敏感度（B30）——**全部只需要"运动学 + 渲染 + 真值钩子"，不需要力学精度**，正好绕开接触保真度这个死穴。

**「仿真到现实迁移」的误读**：最容易滑向"域随机化训练然后直接上线"。纠偏：本赛事里 sim-to-real 的可行形态是三条**不依赖物理保真度**的路径：
1. **迁移的对象是"评测过程"而非"策略"**：把官方评分语义（94 个得分点）在孪生里复刻成自动裁判，使离线指标与榜单同口径——直击 B28（我方证据账本与官方判定不一致）；
2. **定向迁移**：只在官方注记公开的扰动轴上做增广（F70：颜色/材质/位置/撤销）。ATTR-CF 已覆盖外观轴，本轮补**几何轴 GEO-JITTER**（目标平移、干扰物注入、背景变换）；
3. **"真实数据即仿真器"**：F85 实证 Dex1 数据族是挑战面的 **~4.7 倍（149 vs 32）**且全部 public/非 gated——同一本体（`robot_type: unitree_g1` + Dex1）、同一 LeRobot v3 管线、同一相机布局；且 **37 个非挑战任务在 2026-11-12~11-20 刚批量扩容，其中出现了成体系的折叠族（Fold_Clothes/Fold_Socks/Fold_Paper_Planes/Fold_The_Paper_Box）与插装族（Insert_Electronic_Components/Assemble_Mouse/Assemble_The_Gripper/Jigsaw_Puzzle/Beading）——正是 930 分残差族的同本体免费教材**。

**纠偏结论**：「大语言模型」= **W11 LLM-COMPILE**（离线编译+增广+嵌入+审计，四个身份全是工具）；「Gazebo」= **W10 REHEARSE-TWIN**（引擎可替换的评测回归孪生：官方 Isaac Lab 资产优先，MuJoCo/Gazebo 为轻量备选）；「仿真到现实迁移」= **三层评测金字塔 + 定向域增广 + DEX1-EXPAND 数据扩容**。三者合成一句话：**把评测搬进我们机房**——扰动、判分、故障、压力测试，全部在离线侧可复现。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F79** | **榜单/运行记录仍"Coming Soon"**；GitHub 仓库无变化：2 commits（pushed_at 2026-08-21，updated_at 2026-10-11）、**issues 全空（0 open/0 closed）**、7★/6 forks；未检索到任何第三方参赛方案或榜单解读 → "分析榜单头部方案（榜首<30%）"当前**不可执行**（任务书该数字为模板假设，无榜可证），本轮以官方资产深挖替代 | unibot.unitree.com/{leaderboard,runs,index}.html + api.github.com/repos/unitreerobotics/unibot_submission（+ /issues） |
| **F80** | **官方模型身份落定**：UnifoLM-VLM-Base = **Qwen2.5-VL**（标签 `qwen2_5_vl`，4 分片 safetensors，下载量 649 为全家族最高）；UnifoLM-ER-1/ER-Flow = **Qwen3-VL**（下载 279/75）；UnifoLM-VLA-Base 卡片（"UnifoLM-VLA-0"）自述"**单策略完成 12 类复杂操作任务**"、文本+2D/3D 空间语义继续预训练、文件为 config.yaml + checkpoints/pytorch_model.pt + dataset_statistics.json、**CC BY-NC-SA 4.0**；WMA-0-Base 单 ckpt（Apache-2.0）；WLA-1.0-Base 带 tokenizer+config.yaml（Apache-2.0） | huggingface.co/api/models?author=unitreerobotics + unitreerobotics/UnifoLM-{VLM,VLA}-Base 模型卡 |
| **F81** | **官方 Isaac Lab 仿真平台**（unitree_sim_isaaclab，582★，pushed 2026-12-10，Isaac Sim 6.2/Isaac Lab 3.0）：支持 6 种机器人，**G1-D（g1d）与 G1 29-DoF（g129）均可挂 Dex1 夹爪**（`--enable_dex1_dds`）；DDS 与真机同域；Launcher 提供 **seeded reset、同步 joint/object/reward 状态、MCP/HTTP agent API**；**真机标定管线**（臂激励 → 关节延迟/armature/摩擦/bias 识别 → `sysid/<robot>.py` → 仿真回放验证）；相机内外参走 uni_calib 文档；机器人资产（含 **g1_d_with_dex1_1.urdf**）在 HF `unitree_sim_isaaclab_usds`（public，lastModified 2026-12-03）；示例任务 `Isaac-PickPlace-Cylinder-G129-Dex1-Joint`，场景覆盖 home/supermarket/factory | github.com/unitreerobotics/unitree_sim_isaaclab README + HF api datasets/unitree_sim_isaaclab_usds |
| **F82** | **Gazebo/MuJoCo 锚点**：unitree_ros/robots 含 **g1_d_description**（Gazebo 官方描述包，unitree_ros 1664★ pushed 2026-12-11）；MuJoCo Menagerie 有 **unitree_g1**（`g1_with_hands.xml`、`g1_mjx.xml`、`scene_with_hands.xml`）；官方 unitree_mujoco（1335★） | api.github.com/repos/unitreerobotics/unitree_ros/contents/robots + github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1 |
| **F83** | **官方技能库 unitree_robotskills**（Apache-2.0，pushed 2026-12-12，17 技能/15 类任务，SKILL.md+代码工具，遵循 Agent Skills 标准 agentskills.io，真机视频验证）：G1-D 技能含 **g1d-fold-cloth（读头+腕图像，七阶段叠衬衫）**、g1d-chess（双手拿放棋子）、g1d-gomoku（四相机读盘+双手取放）、g1d-draw；R1-7a r17a-marker-sort（**颜色-数字顺序归位**）——与 T16 折叠残差族、T04/T06 语义匹配族同构 | github.com/unitreerobotics/unitree_robotskills README.md |
| **F84** | **uni_calib v0.2.1**（官方相机标定工作台，pushed 2026-11-27）：**头立体对外参标定（eye-to-hand，G1_D/G1/R1-A7-D/H2-D）**、腕部 eye-in-hand、Pinhole（k1,k2,p1,p2,k3）/Fisheye KB4 模型、ChArUco/chessboard、结果记录 reference_link——VIGIL 标定参数化与官方对齐的依据，也是 B30（立体基线未知）的官方参考解法路径 | github.com/unitreerobotics/uni_calib README.md |
| **F85** | **数据面扩容与"非全冻结"修正**（修正 U8 F77 的"32 个均为 2026-10-14"）：org 下 **G1_Dex1 共 149 个数据集，全部 public/非 gated**（LeRobot v3.0，`robot_type: unitree_g1`，30fps）；**已确认映射的 30/32 个挑战集中 28 个仍为 2026-10-14，2 个被改**：**T09 Toolbox_Storage（2026-11-16，现为 293 episodes/494,766 frames）、T28 Store_Earphones（2026-11-16，现为 373 episodes/387,709 frames）**；fruit_basket_collection 与 open_pill_bottle 的数据集名未在本次规范化匹配中确认（列入 E-U9.2 快照范围）；另有 **37 个非挑战 Dex1 任务 11 月批量更新**（Fold_Clothes/Fold_Clothes_Piece_By_Piece/Fold_Paper_Planes/Fold_Socks/Fold_The_Paper_Box/Hang_To_Dry_Socks/Tie_Sandal_Straps/Insert_Electronic_Components/Assemble_Mouse/Assemble_The_Gripper/Assemble_The_Watch_Band/Assemble_Stool/Install_The_Aluminum_Box/Jigsaw_Puzzle/Beading/Light_The_Birthday_Candles/Sort_The_Pills/Replace_Mosquito_Liquid/Mix_Drinks/Wash_Cherries/Inflate_Basketball/Cosmetic_Storage/Notebook_Storage/Jewelry_Box_Storage/Fasten_The_Belt_To_The_Pants…）；对照 HangCup = 1043 episodes/194,564 frames | huggingface.co/api/datasets?author=unitreerobotics + 各集 meta/info.json 实测 |
| **F86** | **协议面零变化**：README 逐段与 U8 F72 一致（23 维动作/obs_delta_indices 双职能/token 双重校验/N 连续端口/§6 交互质量） | github.com/unitreerobotics/unibot_submission README.md（2026-12-12 重读） |
| **F87** | **新本体数据族的旁证**：G1_WBT_SMPL_Inspire_*（Inspire 手、全身遥操作、家庭场景）在 2026-12-11/12 密集发布——官方数据引擎在扩产，但**本体不匹配（Inspire ≠ Dex1）**，对本赛事仅作旁证，不引入 | huggingface.co/api/datasets?author=unitreerobotics（latest 12 条） |

F1-F78 全部继承（本轮复验：官网四页、提交仓库、模型面均无协议级变化；唯一数据面变化 = F85 的 11 月扩容与 T09/T28 更新）。**H-2 升 v9**：B31-B35 新增，B22 修正（官方 sim+sysid 存在 → 域差可部分量化），B30 部分缓解（官方头立体标定参数化已知）。

---

## 2. 三个灵感词的交叉分析

### 2.1 「大语言模型」：W8 缺的正是"编译器"这一环

U8 把 rubric 当程序，但 rubric.json 至今不存在——E-U8.1 的产出目前只能手工抄。LLM-COMPILE 把这一环变成流水线：输入 32 份 info.json + 160 条指令串 + 32 条中文简述，输出 rubric.json v1（TaskCard DSL）+ instruction_bank.json + ≥40×32 条合成改写。**双门审计让幻觉可被机器捕获**：①schema 门（Step 字段/枚举合法：skill ∈ {G,P,R,ZI,F}、evidence_kind ∈ {in_gripper, in_container, at_slot, articulated, folded}）；②守恒门（每任务 Σpts == 100、ΣΣpts == 3200、步数 == score_steps 长度、core/residual 分解与 U8 冻结账一致）。两门全过再进 94 步人工复核。**LLM 在此不产生任何评测期行为，只产出被审计的数据资产**——这是"大语言模型"在本赛事唯一正确的打开方式。附带收益：F80 证明底座自身就是 Qwen2.5-VL，路由嵌入可直接复用其文本塔，与 U8 的"离线嵌入兜底"完全同构。

### 2.2 「Gazebo」：孪生的价值在"真值"，不在"力学"

REHEARSE-TWIN 与训练仿真的本质区别：不需要它训出策略，只需要它**确定性地重放官方已知扰动并给出真值**。F81 的三个特性恰好为此设计：seeded reset（同一场景精确重现）、object/reward 状态同步（= 可脚本化地把杯子"向右移动 10cm"、把叠好的毛巾"翻开"——正是 F70 注记的原文动作）、sysid（官方自己维护仿真-真机关节级一致性）。引擎因此是工程矩阵而非信仰（产物区 §3.3）：**官方 Isaac Lab（Tier-A，Dex1 原生+资产最全）> MuJoCo（Tier-B，CPU 友好，跑账本逻辑与协议回放）> Gazebo（Tier-C，g1_d_description 社区兼容）**。**场景 DSL 与真值钩子才是资产，引擎只是渲染器**——这条纪律同时防掉"引擎锁定"与"为仿真而仿真"两种浪费。

### 2.3 「仿真到现实迁移」：三层金字塔把"没有真机"从劣势变成纪律

- **Tier-0 回放**（18.28M 帧 + U8 步骤标签 + ATTR-CF/GEO-JITTER）：最便宜，测策略与账本；
- **Tier-1 孪生**（W10）：中等成本，测扰动回归、故障注入、账本真值一致性、VIGIL 标定；
- **Tier-2 探针**（M1，真机）：最贵最稀缺，只做终审与校准采样。
关键纪律：**每一层的指标必须与上一层做过校准（秩相关 + 偏差），未校准的层不得用于决策**。这把 B28/B29 从"未知风险"变成"被量化的传递函数"。

### 2.4 交汇命题：把评测搬进机房

三词合流为一条链：**LLM 编译官方评分（W11）→ 孪生彩排官方扰动（W10）→ 金字塔校准三层指标（E-U9.5）→ Dex1 扩容喂饱通用策略与残差先验（DEX1-EXPAND）**。四件事共享同一性质：全部离线、零热路径风险、全部有官方资产背书、全部服务 W8/W9 既有的 G0-G5 验收门。这是 U9 对"最小可行产品"的再定义：**MVP 不只是能提测的切片，还是一台能无限次彩排评测的机器。**

---

## 3. 本轮关键结构性发现（带数字）

1. **官方仿真四件套**（Isaac Lab 平台 + g1_d_with_dex1_1.urdf + sysid 管线 + uni_calib）→ 孪生从"自建"降为"组装"（F81/F84）。
2. **149/32 ≈ 4.7×**：Dex1 数据族是挑战面的近五倍，37 个非挑战任务 11 月刚扩容，其中 **≥15 个直接映射残差族**（折叠族 6 个 → T16 的 100 分；插装/装配族 ≥7 个 → Z-I 的 830 分；Sort_The_Pills/Replace_Mosquito_Liquid/Mix_Drinks → T14/T32 的倾倒/吸取族）（F85）。
3. **挑战数据面并非全冻结**：T09/T28 于 2026-11-16 被改（现 293/373 episodes）→ 资产快照必须带 episodes/frames 基线做 diff，训练与提测必须同版本（B34）。
4. **RobotSkills 证明"SKILL.md+工具"的技能卡模式在官方真机可行**，与 W8 TaskCard/W6 TOOL-API 同构；g1d-fold-cloth 七阶段是 T16（残差族最贵单块 100 分）唯一可得的官方折叠先验（F83）。
5. **VLM-Base = Qwen2.5-VL 实证** → 指令嵌入与属性判别可复用官方底座文本塔，"LLM"零新增依赖地进入离线侧（F80）。
6. **issues 空 + 榜单空 + 无第三方解读** → 竞争情报仍为零；"把公开资产吃干净"仍是当前唯一确定性优势，且本轮又吃下仿真与技能两块新版图（F79）。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **新增 W10 REHEARSE-TWIN** | 三层评测金字塔 + 场景 DSL（F70 注记 → 脚本轨迹）+ 真值钩子 + 自动裁判；引擎抽象（Isaac Lab/MuJoCo/Gazebo 可换）；为 G2 故障注入、G5 扰动回归、E-U8.9 回撤检测提供无限次免费彩排 |
| **新增 W11 LLM-COMPILE** | rubric 双门编译流水线（E-U8.1 的执行工具）+ 指令增广（E-U8.6 弹药）+ Qwen2.5-VL 文本塔嵌入（E-U8.7/E-U9.7 候选）+ M1 日志离线审计 |
| **L5/L13 数据杠杆 → DEX1-EXPAND** | 149 集筛选规则（unitree_g1+Dex1+LeRobot v3+F74 白名单兼容）；残差族映射表驱动采样权重；T09/T28 版本对齐 |
| **W6 TOOL-API** | 吸收 RobotSkills 技能卡先验：fold 七阶段（T16）、双手拿放模式（T01/T03/T09）、颜色-数字排序（T04/T06/T22）；open_close 参数表由 E-U9.4 从扩容数据挖掘 |
| **W8 RUBRIC-LEDGER** | 编译阶段由 W11 承接；账本判据在孪生中做真值回归（E-U9.3） |
| **W9 MVP-SLICE** | G2/G5 从"一次性自测"升级为"孪生常态化回归"；异常防火墙的 10 类故障注入改为孪生脚本 |
| **VIGIL（U4）** | 标定参数化对齐 uni_calib（Pinhole/KB4、reference_link）；B30 基线敏感度实验改在孪生中做（E-U9.6） |
| **W4 TWIN-LOOP（U6）** | 回放指标与孪生自动裁判同口径（94 得分点级）；三层校准作为其新增职责 |
| **M1 探针（U3）** | 回收数据新增：实际扰动类型与时刻（喂 R49 校准）；日志交 LLM 离线审计 |

---

## 5. 瓶颈假设更新（H-2 v9）

| 编号 | 更新 |
|---|---|
| **B31（新）** | LLM 编译的任务卡与官方评分语义存在幻觉/漂移 → 双门（schema+守恒）+ 94 步人工审计 + rubric.json 版本冻结；探针回收官方判定持续校准（与 B28 共用机制） |
| **B32（新）** | 孪生与真实评测的分布差（渲染、几何、节奏）→ E-U9.5 三层校准门：秩相关 ≥0.8 且偏差 ≤5 分才允许孪生参与分数外推；否则孪生降级为纯逻辑回归台 |
| **B33（新）** | 脚本化人类干预与真实人手动力学不同 → 孪生只依赖**事件级语义**（何物何时被移动/撤销），不依赖力/速度细节；F70 注记逐条映射（R49） |
| **B34（新）** | T09/T28 于 2026-11-16 被改、内容变化未知 → E-U9.2 快照 diff；训练数据与提测权重同版本（R51） |
| **B35（新）** | 评测机 `lower_body[15]/pivot[7]` 语义与 sim g1d/g129 关节布局的映射未验 → 孪生 wrapper 第一项单测；失败则孪生降级为无渲染状态注入式 |
| **B22（修正）** | 官方 sim 存在且带 sysid → sim-真机域差可部分量化；但"接触级 RL 训练"仍不可信（无真机验收迁移），维持训练侧不用物理仿真 |
| **B30（部分缓解）** | uni_calib 证明头立体对外参是官方标定对象、参数化结构已知（Pinhole/KB4+reference_link）→ 基线未知降级为"参数未知但结构已知"，E-U9.6 做敏感度 |
| B24/B25/B26/B27/B28/B29 | 维持 U8（成功口径、指令串集合、扰动盲区、上下文服务端约束、账本-官方判定、评测机环境差） |
| B1-B21 | 维持 U1-U7 |

---

## 6. 剪枝与留枝（U9 版）

- **新增剪枝**（5 条，均有本轮事实支撑）：
  1. **Gazebo/Isaac 全场景物理 RL 训练** → 正式成条目。理由：Dex1 接触保真不可信、无真机验收迁移（B22）、算力黑洞；官方 sysid 服务于"彩排"不服务于"训练"（F81）。
  2. **在线 LLM/VLM 规划器** → 重申并升级为正式条目。理由：协议无对话通道（F72）+ 延迟被记录（F73）+ 指令集已知（F71）；LLM 的产出全部下沉到离线资产（W11）。
  3. **仿真渲染训练视觉主干** → 剪。理由：视觉域差未验（B29）且 ATTR-CF/GEO-JITTER 用真实帧更便宜、更对齐官方扰动轴（F70）。
  4. **引入 G1_WBT_SMPL_Inspire 数据族** → 剪。理由：Inspire 手 ≠ Dex1，本体不匹配（F87）；仅作官方数据引擎扩产的旁证。
  5. **引擎锁定（Gazebo 特定依赖）** → 剪。理由：引擎抽象层强制；资产 = 场景 DSL + 真值钩子（§2.2）。
- **维持剪枝**：U8 五条（WMA-0 生成档、在线指令解析、对话澄清、图像多帧历史默认开、32 任务专家）+ U6/U7 条目。
- **新增留枝**：W10 REHEARSE-TWIN（P1，E-U9.3 通过后转 P0 配套）；W11 LLM-COMPILE（P0，E-U8.1 的执行工具）；DEX1-EXPAND（P0 数据面）；GEO-JITTER 几何轴增广（P1）；RobotSkills 技能卡先验接入 W6（P1）。

---

## 7. U10 轮待办（合并 U8/U9 结转）

1. **E-U9.1 + E-U8.1**（同一资产一次完成）：W11 编译 32 份 info.json → rubric.json v1 + instruction_bank.json，双门审计 + 94 步人工复核 + 内容哈希/检索日期入库（P0）；
2. **E-U9.2 资产快照与 diff**：149 集 lastModified/episodes 基线入库，重点 diff T09/T28 的 11-16 变化；确认 fruit_basket_collection/open_pill_bottle 数据集名（P0）；
3. **E-U8.4 端到端协议自检**（G0/G1/G2 + 10 类故障注入，P0）；**E-U8.2 官方成功口径**（飞书/邮件）；
4. **E-U9.3 孪生 v0**：T01/T06/T27 × 5 类扰动 × 200 episodes 全栈回归（P1，通过后 G2/G5 常态化）；
5. **E-U8.5 + E-U8.7 + E-U9.7**：模态声明配方 + 属性/指令嵌入选型（Qwen2.5-VL 文本塔 vs CLIP vs 词袋）；
6. **DEX1-EXPAND 筛选与采样**（残差族映射表 → Stage-B 权重；E-U9.4 铰链先验挖掘）；
7. **E-U8.3 步骤头、E-U8.6 路由鲁棒性（W11 增广供弹）、E-U8.8/E-U9.8 增广消融（外观轴+几何轴）、E-U8.9 回撤检测（孪生 harness）**；
8. **U6/U7 结转**：TWIN-LOOP 骨架（接孪生同口径）、E-U6.x/E-U7.x 压测、W7 记忆库 v0、Stage-A；
9. **E-U9.5 三层校准** + **E-U9.6 基线敏感度** + **G4/G5 首验**（E-U8.10），形成 MVP-SLICE v0 验收报告。

---

## 8. U9 一句话押注

**本轮最值得押注的是 W10 REHEARSE-TWIN × W11 LLM-COMPILE 合成的「评测回归孪生」：官方把 94 个得分点与 5 类扰动写进了公开资产（F68-F70），又把能精确重放这些扰动的仿真平台、Dex1 URDF、sysid 管线与相机标定工具全部开源（F81-F84），而 LLM 恰好是把"官方资产→可执行评测"翻译出来的编译器（F80 实证底座主干 Qwen2.5-VL 可复用）——三者合起来第一次让"没有真机"从劣势变成纪律：扰动可以无限次免费彩排、证据账本可以有真值校准、离线指标可以与榜单同口径，外加 149 个同本体数据集（11 月刚扩容出成体系的折叠/插装族）直接喂给 930 分残差区——且每一件都不依赖任何未验证的物理保真度。**
<!-- IDEA:END -->
