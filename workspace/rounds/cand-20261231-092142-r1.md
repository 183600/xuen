# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：**目标检测 / 视觉问答 / 用户测试**）在 **PACE-32 + LATENT-PLAN** 基座上新增 **SCOPE-LOOP**，交付五类产物：

1. **事实核查**：赛制、接口、数据、公开最强方案（TabTabTab 31.6%/52.1）、Ant 赛可迁移证据、公开 UniBot 参考实现，全部标注来源与检索日期；
2. **SCOPE 架构**：W1 **SCOPE-G**（目标中心场景图 + 反向演示自动标注 + 目标突出/干扰抑制）、W2 **SCOPE-V**（清单式 VQA 完成度校验 + 概率融合）、W3 **USER-TEST**（人因红队 + operator-in-loop + API 交互质量门禁）、W4 **GROUND-ADAPTER**（把接地/校验蒸馏进单一 VLA/WAM）；
3. **算法与伪代码**：反向标注、多视角检测关联、VQA 状态机、融合公式、蒸馏损失、运行时调度；
4. **工程契约**：延迟预算、8 路并发部署、`unibot_submission` 接口字段与合规注意；
5. **验证与门禁**：假设、消融矩阵、统计功效、Go/No-Go、资源估算、4 周路线图与风险矩阵。

> 说明：本轮**不重训底座**即可先验证 W1/W2；W4 是降低延迟与「单模型」合规风险的后续出口。第 2 轮 VIT 保留，LACS/TSWP 降级为 lite（见 §9）。

---

## 1. 事实核查表（检索日期均为 2026-12-31）

| 事实 | 内容 | 来源 | 对设计的影响 |
|---|---|---|---|
| 赛事规模 | 32 项桌面任务、约 32,000 演示、169 小时；成功率 + 步骤分；5 类泛化（位置/干扰物/背景/未见物品/人为干扰） | <https://unibot.unitree.com/challenges.html> | 32 任务共享原语；检测/VQA 必须跨任务通用，不能按任务写死 |
| 官方榜单 | 页面仍显示「即将发布 Coming Soon」，未能核验“榜首<30%” | <https://unibot.unitree.com/leaderboard.html> | 以公开实战自报和消融实验为参照，避免追未公开排名 |
| 公开最强自报 | TabTabTab：31.6% 成功率、52.1 步骤分；32 任务中 19 项至少成功 1 次；8 台 G1 并行约 4h；每任务 10 次×180s | <https://tabtabtab.ai/blog/unibot-challenge>（2026-12-18） | 说明“单模型 32 任务”在真机 3 分钟内仍很难；步骤分重要 |
| 头部架构 | FLUX WAM（32 步内部计划）+ Qwen3.5-9B LoRA 子任务编排器；向评测器报 16 步、每 ~0.5s 重看；策略调用端到端 ~1s；8 路用 24×H20（2 策略 + 1 编排器/路） | 同上 | 验证“外挂慢模块/编排器”可被接受；延迟关键路径必须保持短 |
| 头部瓶颈 | 步骤命名 93.7%，但**步骤结束判定**早期仅 17% 正确、最终 90%；未做显式目标检测/分割；LLM Agent 推理太慢 | 同上 | SCOPE-V 直接对准“完成判定”；SCOPE-G 补“目标指代” |
| 训练配方 | 子任务提示远胜整任务提示（32 任务：progress 0.76 vs 0.19；完成 31/100 vs 0/100）；仅真实数据；按数据量平方根采样；128k 步、8×H100 约 21 天；相机/布局/归一化/0.69 rad 偏移等 serving bug 曾致 0% | 同上 | 提示/阶段词表要先统一；用户测试必须查训练-推理契约一致性 |
| 真实机器人平滑 | 机械臂对指令做四抽头滑动平均（0.4/0.3/0.2/0.1）；策略原始指令反向率 61–69%，遥操 <1% | 同上（引 Unitree xr_teleoperate / unitree_IL_lerobot） | 动作平滑/一致性检查纳入 USER-TEST；不要误把原始抖动当模型失败 |
| 提交接口 | 一个 policy 类：`metadata`/`get_action(obs)`/`reset()`；4 路 RGB 480×640；joint 或 ee 双动作空间；`action_chunk_size`；N 个连续端口 8765 起；token 双校验；记录延迟波动/动作统计 | <https://github.com/unitreerobotics/unibot_submission> | 所有 SCOPE 模块在 `get_action` 内预处理；不新增 obs key；状态按端口隔离；延迟需稳定 |
| 数据格式 | 32 个 repo、LeRobot v3、约 33,276 episodes / 811GB / 18.28M 帧；四路 480×640@30fps；头部双目已矫正；动作含关节/夹爪/EE | <https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>；<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup> | 可做“反向演示自动标注”；观测无深度 key，需验证评测双目/2D 兜底 |
| Ant 赛旁证（非 UniBot） | 48h 真机决赛：TARS 用千问识别干扰物并按背景色抹除；SST 用 DeepSeek+SAM3+倒放视频补标+微调 SAM3，50 步只执行 16 步；EVA 7 轮回流 700+ 接管数据 | <https://www.qbitai.com/2026/11/510610.html>（2026-11-17） | 支持“目标突出/干扰抑制/反向标注”可迁移，但任务/本体不同，必须自证 |
| 公开 UniBot 参考 | UnifoLM-WLA：Qwen-VL + DiT，30 步 horizon、4 步去噪、冻结 VLM 单卡 24GB 可调；LingBot-VLA 2.0 LoRA：6.3B、全 32 任务/33k eps、10k 步单卡 4090、50 步 chunk ~0.35s；found34：32 任务 brain router/phase engrams，审计发现 10 任务 supervisor 惰性、13 任务盲相位，ColorArrangement live 100/100→60/100 | <https://github.com/unitreerobotics/unifolm-wla>；<https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora>；<https://github.com/palontologist/unibot-muscle-memory>；<https://huggingface.co/palontologist/found34-unibot-live-flights> | 说明“阶段标签不可靠/完成判定差”是公开通病；小模型/VLM 外挂可行；单卡可做 LoRA/推理 |

**口径提醒**：TabTabTab 的数字是团队自报（2026-10-23 实测）；官方排行榜尚未发布。若官方实际榜首 <30%，与 31.6% 的差异可能来自官方截榜/不同提交/不同评测批次，本轮不依赖单一排名数字。

---

## 2. 32 任务机会地图（分组为研究假设，非官方难度标签）

| 组别（假设） | 任务（32） | SCOPE-G/V 的主要用点 |
|---|---|---|
| A. 接触/插拔/锁定（10） | Unlock, ZipUp, PlugInEthernet, DisconnectEthernet, PlugCharger, SyringeWaterTransfer, PourOutMedicine, PickOutBatteries, RemovePinnedNote, HangCup | VQA 判断“是否插入/旋转到位/拉链到顶/液体转移完成”；检测夹爪-目标对齐、目标位置；物理信号融合防早切 |
| B. 小物体/精细放置/计数（10） | ArrangeTestTubes, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, PaperCupStacking, StoreEarphones, PlacePhotoFrame, PackPhone | 小物体/遮挡/反光检测；计数与顺序 QA；目标容器识别；干扰物抑制 |
| C. 语义分类/长程整理/双臂（12） | ArrangePlates, ColorArrangement, ConveyorSorting, FruitCollection, FruitSorting, FoldTowel, OrganizeBookshelf, OrganizeTools, PackDoll, PackBag, ToolboxStorage, StorePaddle | 属性/类别 QA（颜色、水果种类、工具是否收齐）；计数/完成度；左右手与目标槽位跟踪；长程步骤切换 |

**五类泛化轴对应的 SCOPE 测试点**：

- 位置变化：目标检测框/3D 位置 → 目标槽位匹配与坐标回归鲁棒性；
- 干扰物：干扰物压暗/抹除、TSWP-lite 障碍盒、VQA “目标是否还在原位”；
- 背景：目标掩码不依赖背景颜色（随机背景/压暗增广）；
- 未见物品：开放词表检测 + VQA 对“拿到的是不是说明书里的目标”验证；
- 人为干扰：手/物体进入画面检测、目标位移 QA、缓存作废、恢复重抓。

---

## 3. SCOPE-LOOP 总体架构

```
                     ┌─────────────────── 异步、非关键路径 ───────────────────┐
 obs(4×RGB,state,lang)│  SCOPE-G: 目标/容器/干扰物/人手 检测 → 跟踪 → 3D/状态    │
        │            │      ↑ 反向演示伪标签 / 小检测器 / 开放词表              │
        │            │  SCOPE-V: 清单式 VQA（完成/计数/空间/干扰）→ 校准概率     │
        │            └───────────────┬──────────────────────────────────────┘
        ▼                            ▼
 [D-SKILL 子任务选择] ← 融合后验 p_t ← [物理信号: gripper/EE/VIT phase]
        │
        ▼
 [LACS-lite: 16 上报 / 32 内部缓存 + deadline/场景突变失效]
        │
        ▼
 [VLA / WAM policy] ← 原始图 + SCOPE-G 高亮/抑制图（门控双流）
        │ action chunk
        ▼
 [TSWP-lite 预压/走廊] → [VIT 变阻抗跟踪] → 关节命令
        │
        ▼
 [ENDURE: deadline / 恢复 / 熔断回退到纯策略]
```

**关键原则**：

1. **检测/验证不在动作关键路径**：动作始终由最近一次可用的策略 chunk 驱动；SCOPE 结果异步更新状态，超时/低置信度时回退。
2. **原始信息永不丢**：高亮图与原始图同时保留；任何 overlay 只在置信度足够时使用；默认提供 raw 回退。
3. **验证先于切换**：D-SKILL 的步骤切换必须有 SCOPE-V 或物理信号/原 critic 的一致证据；场景突变（人手/目标位移）先恢复再继续。
4. **单一策略合规**：SCOPE-G/V 作为任务无关的确定性/冻结感知与验证模块；同时准备 W4 蒸馏版（单模型）作为合规/延迟回退。

---

## 4. 符号与接口约定

| 符号 | 含义 | 维度/类型 | 来源 |
|---|---|---|---|
| $l$ | 任务语言指令（episode 开始固定） | `str` | `observation.language` |
| $s \in \mathcal{V}$ | 当前子任务/步骤 | 离散符号 | D-SKILL |
| $G_t$ | 对象槽集合 | 列表 | SCOPE-G |
| $q^{\text{tgt}}, q^{\text{goal}}$ | 目标物/目标容器指代查询 | 文本/嵌入 | 指令 + 子任务解析 |
| $b_i, m_i$ | 对象 2D 框/掩码 | 框/掩码 | SCOPE-G |
| $\hat{x}_i \in \mathbb{R}^3$ | 对象 3D 位置（若有双目/深度） | 3D 点/盒 | SCOPE-G |
| $\sigma_i \in [0,1]$ | 对象槽置信度 | 标量 | SCOPE-G |
| $\mathcal{Q}_s$ | 当前子任务的检查点问题集 | 列表 | SCOPE-V |
| $\hat{p}_{j,t}$ | 第 $j$ 个问题在时刻 $t$ 的“是/完成”校准概率 | 标量 | SCOPE-V |
| $L_t$ | 完成度对数几率证据 | 标量 | SCOPE-V 融合 |
| $\phi_t$ | 物理特征（夹爪宽度/变化、EE 速度、VIT 相位、接触 stall） | 向量 | 本体/VIT |
| $\tau_s, m_s$ | 子任务完成阈值/所需连续一致次数 | 标量/整数 | 参数表 |
| $d_{\text{scene}}$ | 场景变化分数（人手/目标位移/背景突变） | 标量 | SCOPE-G |
| $\pi_\theta$ | 单一通才策略（VLA/WAM） | 模型 | 基线/W4 |
| $\lambda_g,\lambda_p,\lambda_k$ | 蒸馏损失权重 | 标量 | W4 |

**评测接口约束（不可违反）**：`metadata` 的 `obs_delta_indices` 决定哪些观测被发送；`image_resize` 只对已声明 key 生效；`language` 的 offset 必须 `[0]`；`action_chunk_size >= 1`；返回必须含 `meta.token`；必须暴露 N 个连续端口并独立完成握手/重置；`reset()` 清空每路状态。**SCOPE 全部在 policy 内部做图像预处理，不要求评测器新增字段。**

---

## 5. W1：SCOPE-G — 目标中心场景图与目标/干扰物前端

### 5.1 查询生成

输入任务指令 $l$ 与当前子任务 $s$（D-SKILL），解析出：

```python
Q = parse_queries(l, s, task_meta)   # 输出:
# {
#   "target":   ["red block", "the syringe", "ethernet cable", ...],
#   "receptacle": ["rightmost slot", "small cup", "the toolbox", ...],
#   "distractor_policy": "suppress" | "erase" | "ignore",
#   "success_checks": [...]   # 传给 SCOPE-V
# }
```

实现：先用规则模板（32 任务 × 子任务词表）覆盖高频指代，再用一个离线 LLM 为未见措辞生成同义指代；**不依赖在线大模型**。

### 5.2 反向演示自动标注（对应 SST 思路，独立重实现）

```python
# 输入: 32 个 LeRobot 数据集（视频+状态+动作），本阶段只取少量分层 episode
for ep in stream_demos(tasks, frames_needed):
    x = decode_video(ep)                    # [T,480,640,3]
    l = task_instruction(ep)               # 若无文本，用任务名+任务卡描述
    Q = parse_queries(l, subtask="terminal")
    # 1) 终帧候选：最后稳定帧（避开抖动/离手瞬间）
    x_T = x[-1]
    masks_T = open_vocab_segment(x_T, Q.target + Q.receptacle, conf_thr=0.25)
    # 2) 反向跟踪（SAM2/3 风格或光流+检测重初始化）
    M = track_backward(x, masks_T)         # [T,H,W] 二值/实例掩码
    # 3) 物理一致性过滤：目标在终帧附近应被抓/放置稳定
    keep = check_contact_sequence(ep.actions, ep.gripper, M)
    if keep:
        save_pseudo_sample(ep.id, M, Q, t_contact=...)
```

- **弱监督质量**：只保留“终帧目标清晰 + 反向跟踪面积连续 + 接触事件一致”的片段；每任务抽 1–2% 人工审核（共 ~1k 帧）估计 mIoU/召回并校准阈值。
- **输出**：① 训练小分割/检测器的掩码/框；② 每任务的目标物/容器参考图库（给 W2 当少样本参考）；③ 可供 W4 用的 grounding 伪标签。
- **优先级**：先做 5 个代表任务（ColorArrangement、Unlock、PlugInEthernet、ZipUp、SyringeWaterTransfer）验证伪标签质量，再扩 32。

### 5.3 多视角检测、跟踪与 3D

- 在**头左/头右 + 当前活跃腕相机**上跑开放词表检测/分割（2–4 Hz）；对象槽与上一帧按 IoU/外观/位置关联（ByteTrack/Kalman）。
- 3D 提升：若头双目可标定 → 视差三角化得目标中心/盒；否则退化：
  1. 用桌面平面 + 已知相机外参（需估计/标定）把 2D 框底边投到桌面；
  2. 或只用 2D 框做高亮与相对位置判断，TSWP-lite 禁用 3D 避障，仅保留预压路点。
- 状态机：`on_table / held_left / held_right / at_goal / occluded / moved_by_human / lost`；状态与夹爪宽度、EE 位姿、VIT 相位交叉检查。
- 人手检测：专用手部检测器或开放词表类 “human hand” + 运动线索；触发 `d_scene` 上升与缓存作废。

### 5.4 目标突出 / 干扰物抑制（门控双流）

对 VLA 输入提供两种视图：

- `raw`：原始 4 相机；
- `focused`：目标/目标容器保持原始像素，其余区域按置信度压暗（α=0.25–0.4）或对小型干扰物用桌面颜色/局部 inpainting 抹除。

使用规则：

```
if max(sigma_target, sigma_goal) > 0.6 and no_human_hand:
    views = {"raw": raw, "focused": focused}
else:
    views = {"raw": raw}            # 回退，避免高亮错对象
```

**分布偏移处理**（关键）：

1. **推理-only 备选**：仅在 5 任务离线/仿真闭环先测 `raw` vs `focused` vs 双流集成；若掉点则只用训练增广；
2. **训练增广**：在 W4/W1 微调时随机把 30–50% 样本替换为 focused 视图（含错误/抖动掩码合成），让模型学会利用高亮也能读原始图；
3. **置信度门控**：低置信/遮挡/反光时绝不叠加；掩码多帧一致（≥2 帧）才启用。

### 5.5 复杂度与输出

- 时间：小检测器 60–200ms/帧（2 视图，L20/L4 级）；跟踪/融合 <20ms；主要异步，不占动作关键路径。
- 空间：检测器/分割器模型 + 每路对象槽 <1MB 状态；视频帧按需解码。
- 输出接口（内部）：`G_t`（对象槽列表）、`focused` 视图、`d_scene`、给 TSWP-lite 的障碍盒列表（置信度 ≥0.6）。

---

## 6. W2：SCOPE-V — 清单式 VQA 完成度校验器

### 6.1 任务清单生成（从得分点/演示/子任务）

每个任务一份 json：`task_id → stages[]`，每个 stage 对应 D-SKILL 子技能，含 1–4 个原子检查点问题：

```json
{
  "task": "PlugInEthernet",
  "stages": [
    {"skill": "reach_grasp_cable",
     "questions": [
       {"id": "q1", "type": "mc", "text": "夹爪是否夹住网线插头？", "options": ["是", "否", "不确定"], "gate_skill": "reach_grasp_cable"},
       {"id": "q2", "type": "mc", "text": "网线插头是否离开桌面并被抬起？", "options": ["是", "否", "不确定"]}
     ]},
    {"skill": "align_insert",
     "questions": [
       {"id": "q3", "type": "mc", "text": "插头是否正对网口？", "options": ["是", "否", "不确定"]},
       {"id": "q4", "type": "mc", "text": "插头是否完全插入网口（卡扣到位）？", "options": ["是", "否", "不确定"]}
     ]}
  ]
}
```

问题类型：`yes/no/uncertain`、多选（颜色/物体 id/左右手）、计数（0/1/2/3+）、空间关系（左/右/中/上/内）、前后帧变化（目标是否被移动/是否有人手）。问题银行来源：① 官方任务得分点/说明；② 演示终帧与倒放片段；③ 失败卡片（W3）。**题目与选项封闭化**，避免小模型自由生成。

### 6.2 校准与时序融合

1. **模型与蒸馏**：小型 VLM（2B–4B 级，如 Qwen 系列；优先本地部署/量化）做多选题；输出 logits → 温度缩放 $p = \text{softmax}(z/T)$，在边界标注集上拟合 $T$ 并报告 ECE；训练时可用 W1 参考图/裁剪 ROI 作为输入，减少背景干扰。
2. **证据融合**：

$$
L_{t+1} = \gamma L_t + \sum_{j \in \mathcal{Q}_s} w_j \,\log\frac{\hat{p}_{j,t}}{1-\hat{p}_{j,t}} + \eta^\top \phi_t
$$

其中 $\gamma \in (0,1)$ 为遗忘因子，$w_j$ 为问题权重（可人工/验证集拟合），$\phi_t$ 为物理证据（夹爪宽度差、EE 速度、VIT 相位、接触 stall）。切换条件：

$$
\text{switch}(s\to s') \iff L_t > \tau_s \;\text{连续 } m_s \text{ 次} \;\wedge\; \text{physical\_gate}_s(\phi_t)
$$

否则保留 D-SKILL 原进度 critic 兜底；人为干扰/遮挡/目标位移触发 `L_t ← γ' L_t`（重置部分证据）并进入恢复检查（如“目标是否还在原桌面位置？”）。

### 6.3 异步查询调度（不阻塞动作）

```python
class ScopeV:
    def on_chunk_request(self, obs, skill, frame_buf):
        # 1) 取最近帧（头 + 活跃腕），缩放到 VLM 分辨率
        # 2) 仅在触发条件下发问：
        #    - 子任务开始/进入新阶段
        #    - 距上次查询 >= 16 ticks ≈0.5s
        #    - 检测到场景变化 / 人手 / 目标位移
        #    - 进度接近阈值（p_t in [0.6,0.95]）
        if not self.should_ask(skill, obs):
            return
        # 异步队列，不等待；超时 0.8s 丢弃（带时间戳）
        self.async_submit(make_questions(skill), frame_buf.latest())
        # 主循环只读取最近一次有效结果；staleness > 1.0s 则降权/丢弃
```

- 关键路径只读缓存结果，不调用 VLM；每路每秒最多 2 次查询，8 路可批处理；超时/忙时直接回退。
- `reset()` 清空每路证据 $L_t$、缓存、问题历史；端口间绝不共享状态。

### 6.4 输出与指标

- 输出：`p_complete(s_t)`、`p_interference`、`recommended_switch`、`evidence`（问题 id/答案/置信度/时间戳）供日志与调试。
- 指标：边界 F1/完成判定准确率、早切率（未完成就切）、晚切率（完成后迟迟不切）、ECE、假完成率、步骤分变化、异步 p95 延迟。

---

## 7. W3：USER-TEST — 人因红队、操作者在环与交互质量门禁

### 7.1 测试矩阵

| 测试 | 对象 | 脚本/变量 | 主要指标 |
|---|---|---|---|
| T1 五轴泛化 | 策略+SCOPE | 位置随机、干扰物、背景、未见物品、人手干扰 | 成功率/步骤分分轴；目标接地召回；VQA 假完成率 |
| T2 人为干扰注入（HDUT） | 全栈 | L1 目标推 5–20cm；L2 增/减干扰物；L3 遮挡相机 1–2s；L4 人手递物/换物；L5 交换相似物 | 恢复成功率、恢复时间、重试/掉落、误切换、缓存作废次数 |
| T3 operator-in-loop | D-SKILL/SCOPE-V | 人类菜单选下一步（oracle）vs 自动；人类接管纠错 | headroom（人类上限）、自动选步准确率、完成判定误差；接管片段回流 |
| T4 API/交互质量 | 提交服务 | 8 路×4h、延迟抖动注入、随机 reset、token 错误、动作异常注入 | 0 掉线/崩溃；状态隔离 0 串扰；p50/p95/p99；动作反向率/NaN/幅度 |
| T5 训练-推理契约 | 工程 | 相机布局、prompt 模板、归一化统计、控制空间、action chunk、平滑滤波、坐标/符号 | 逐项 checklist 通过；同帧动作差异；已知陷阱复现 |
| T6 语言变体（可选） | 语言鲁棒性 | 5 名非建模用户改写任务指令 | 语言变体下成功率；仅用于训练增广/鲁棒性，不改评测口径 |

> 无自有机时的降级：T1/T2 在仿真/回放 + 公开 live failure（found34 31 episodes）上做离线版；T4/T5 完全本地可做；真机 slot 只做定向 A/B。

### 7.2 操作者在环数据回流

- 模仿 EVA 的 RSI 思路但小规模：每轮失败后由人接管/纠正，记录 `(obs, 人工动作/子任务选择, 失败类型, 恢复结果)`；用失败分类学（目标错、抓取错、放置错、早切、晚切、人为干扰未恢复、接口异常）裁剪后：
  - 目标/干扰片段 → SCOPE-G 硬负例与训练增广；
  - 完成判定边界/反例 → SCOPE-V 负 QA 与校准集；
  - 动作接管片段 → 恢复策略微调（可选，不阻塞本轮）。
- 去偏：测试集按场景/任务 holdout，避免把用户测试样本原样进训练；monitor train/test 泄漏。

### 7.3 训练-推理契约 checklist（源自公开复盘）

- [ ] serving prompt 与训练 prompt 一致（子任务模板/阶段词表版本化）；
- [ ] 相机名/顺序/朝向/分辨率与训练一致（eval 是 `cam_left_high/right_high`；数据是 head_stereo/wrist）；
- [ ] 归一化统计按 32 任务/正确子集加载（避免默认指向别的任务）；
- [ ] 控制空间 joint vs ee、相对/绝对、符号/单位一致；
- [ ] 真实机械臂的 4-tap 平滑 vs 仿真/推理 rollout 对齐；
- [ ] action chunk 长度与执行步数（16 上报 / 32 内部）一致；
- [ ] 端口/state 隔离、token、reset、并发队列与超时。

### 7.4 输出

`USER-TEST` 报告（每轮版本化）：干扰恢复曲线、失败卡片库、契约检查表、API 压测报告、硬负例/QA 数据包。

---

## 8. W4：GROUND-ADAPTER — 把接地与校验蒸馏进单一 VLA/WAM

**目标**：推理时去掉外挂检测/VQA（或只保留低频复核），同时保持目标接地与完成判定能力，降低延迟与合规风险。

### 8.1 三条路线

- **A. 推理 wrapper（先做，不训练）**：SCOPE-G `focused` 双流 + SCOPE-V 异步结果，零底座改动；验证增益。
- **B. 辅助监督微调（单模型）**：在 VLA 的 VLM 隐层加轻量 grounding head（目标框/掩码/目标槽热图）与 progress head（阶段完成概率），用 W1 伪标签 + W2 QA 软标签监督：

$$
\mathcal{L} = \mathcal{L}_{\text{action}} + \lambda_g \mathcal{L}_{\text{ground}} + \lambda_p \mathcal{L}_{\text{progress}} + \lambda_k \mathrm{KL}\!\left(p_{\text{VQA}}^{\text{teacher}} \,\|\, p_{\text{head}}\right)
$$

  仅用 LoRA / 小 head；在冻结 VLM 的 UnifoLM-WLA 上单卡 24GB 即可试；LingBot 全量 LoRA 10k 步单卡 4090 也说明成本可控。
- **C. WAM / 混合条件化（探索）**：给 WAM 增加目标裁剪/目标掩码 token 或目标参考图条件；用短时域 imagined frames 做自检（“预测中目标是否进入容器？”），或把 VQA 作为 imagined future 的判别器。**P2**，不阻塞 A/B。

### 8.2 落地与判据

- 先在 1 个任务（ColorArrangement 或 Unlock）验证 aux head 不伤动作损失；再 5 任务对照「外挂 SCOPE vs 单模型蒸馏」：成功率、步骤分、p95 延迟、是否仍需要外部模型。
- Go：蒸馏模型 grounding top-1 ≥80%，成功率不低于 wrapper −2pp，且无额外关键路径延迟；否则保留 wrapper 并重新评估合规。

---

## 9. 与 LATENT-PLAN / PACE 的集成与清单修剪

### 9.1 保留/降级/删除

| 第 2 轮组件 | 本轮决策 | 理由与改法 |
|---|---|---|
| VIT 变阻抗 | **保留（P1）** | 接触任务仍强、无需力传感；相位输出 $\phi_t$ 供 SCOPE-V 融合 |
| LACS 延迟调度 | **降级 LACS-lite（P2）** | 头部 16 上报/32 内部已验证；只留 deadline、缓存失效（场景变化/人手/目标位移）、抖动 EMA 与稳定优先 |
| TSWP 路径规划 | **降级 TSWP-lite（P2）** | 障碍盒来自 SCOPE-G 且需置信门控；仅做预压路点/走廊采样；低置信退回 VLA 隐式路径 |
| LATENT-V4 集成 | **保留执行壳** | 集成 SCOPE 调用点、异步队列、熔断回退 |
| CONTACT（U6） | **并入 SCOPE-V 融合** | 物理 stall/相位作为证据，不再单独硬门控 |
| AXIS（U4） | **并入 SCOPE-G** | 开放词表检测 + 反向演示自动标注统一 |
| RETRO（U3） | **保留为参考图/历史片段检索** | 为 SCOPE-V 提供每任务成功终帧/干扰片段作为少样本参考 |

### 9.2 运行时伪代码（集成）

```python
class ScopeLoopPolicy:
    def __init__(self, vla, dskill, vit, scope_g, scope_v, lacs, user_cfg):
        ...
    def reset(self):
        self.vla.reset(); self.vit.reset()
        self.scope_g.reset(); self.scope_v.reset()
        self.cache = None; self.cache_valid = False
        self.skill = None; self.last_vqa = None

    def get_action(self, obs):
        t = now()
        # 1) 异步感知/验证（不阻塞）
        g = self.scope_g.update_async(obs)           # 对象槽、d_scene、focused 视图（取最近有效）
        # 2) 物理/场景触发缓存失效
        if g.d_scene > 0.4 or g.human_hand or self.scope_v.interference:
            self.cache_valid = False
        # 3) 子技能选择/切换：只在证据一致时切换
        if self.skill is None or self.scope_v.switch_ready(self.skill, g, obs, self.vit.phase):
            self.skill = self.dskill.next(obs, g, self.scope_v.posterior)
            self.cache_valid = False
        # 4) 策略请求（缓存 16 步，内部 32 步规划；LACS-lite 只做 deadline/失效）
        if not self.cache_valid or self.lacs.should_replan(obs, g, self.cache):
            views = self.scope_g.views(obs)          # {"raw":..., "focused":...} 门控
            chunk = self.vla.get_action(obs, self.skill, views)
            self.cache = chunk; self.cache_valid = True
        # 5) 触发异步 VQA（不等待）
        self.scope_v.maybe_ask_async(obs, self.skill, g, self.cache)
        # 6) 读取最近 VQA 结果（带 staleness 权重），更新进度/恢复判断
        self.scope_v.fuse_latest(obs, self.skill, g, self.vit.phase)
        # 7) 执行层：动作参考 + TSWP-lite + VIT；deadline 兜底
        action = self.vit.step(obs, self.cache, self.skill, self.scope_v, g)
        return self.lacs.deadline_guard(action, t, self.scope_v, g)
```

**恢复逻辑**：`human_hand` 或 `moved_by_human` 时，暂停当前 chunk、清除旧路点、VQA 问“目标是否还在原位/是否被拿走”；若目标位移则重定位并重规划；若只是遮挡短暂出现，等待 2–3 帧后继续（避免无谓重试）。

---

## 10. 延迟预算与 8 路并发

| 模块 | 频率 | 硬件（估算） | 延迟预算（估算） | 关键路径 |
|---|---|---|---|---|
| SCOPE-G 检测/分割 | 2–4 Hz | 1×L20/L4 服务 2–4 路，或每路共享批处理 | 60–200 ms/次 | 否 |
| 跟踪/3D/对象槽 | 30 Hz（轻量）/ 每帧 | CPU/GPU | <20 ms | 否 |
| `focused` overlay | 每 chunk 请求 | CPU/GPU | <10 ms | 是（极小） |
| SCOPE-V 小 VLM | ≤2 Hz/路；可批处理 | 1–2×24GB 服务 8 路（批）或 2–4 张 | 0.15–0.5 s/次（p95 目标 ≤0.8s） | 否（异步，超时丢弃） |
| VLA / WAM policy | 每 16 ticks (~0.53s) 或按需 | 2×H20/路（头部经验）或 1×4090 级 LoRA | 0.35–1.0 s/次 | **是** |
| LACS-lite / ENDURE | 每次请求/30Hz | CPU | <2 ms | 是 |
| TSWP-lite | 事件触发 | CPU | <10 ms | 否/可隐藏 |
| VIT | 30 Hz | CPU | <5 ms | 是 |

**并发设计**：

- 每端口独立 policy 实例/状态；如共享推理后端，必须做请求级状态隔离与批处理队列，`reset()` 不跨端口污染（接口文档明确要求）。
- 验证器队列设置**最大 staleness**（如 1.0s）与丢弃策略；8 路同时触发时批处理或降频，绝不反压动作请求。
- 延迟指标按端到端 `get_action` 统计 p50/p95/p99；同时记录 VLA-only 与加 SCOPE 后的差值；若 p95 明显上升，关闭同步 overlay/蒸馏（W4）。
- 目标：不劣于头部 ~1s/call 的公开经验；在无官方阈值前，把“稳定、无长尾尖峰、动作连续”作为第一 SLA。

---

## 11. 正确性、安全与合规

### 11.1 感知错误与回退

- **检测错**：置信度门控 + 多帧一致 + 对象槽与本体状态一致性（如夹爪闭合但目标槽仍在桌面 → 不信检测）；失败则回 raw。
- **VQA 幻觉**：限定封闭选项 + “不确定”选项 + 温度校准 + 弃权阈值 + 物理门控；VQA 与物理信号冲突时以物理/保守为准（不早切）。
- **人为干扰**：手/目标位移检测触发缓存作废与恢复；若无法恢复，ENDURE 优先保步骤分（完成已做部分、避免破坏性动作）。

### 11.2 合规性

- 规则/公开材料强调“one model for 32 tasks”，但 TabTabTab 公开使用独立 Qwen 编排器且完成评测，说明**任务无关的外挂组件在实践中可接受**；但条文原文未核验。措施：
  1. 向 `challenge_support@unitree.com` 书面确认检测/分割/VQA 是否可作为 policy 内部感知模块；
  2. 所有辅助模型**任务无关、冻结/通用**，不做 32 个任务专属权重；
  3. 保留 W4 单模型蒸馏版，确保可切换；
  4. 保证 `reset()` 隔离、确定性/稳定动作输出，避免触发“交互质量/异常动作”负面记录（接口 README §6）。

### 11.3 数据与评测卫生

- 反向伪标签和 QA 生成均只用训练集；用户测试集/官方场景保持 holdout；版本化问题银行与阈值。
- 报告所有数字时注明是否单任务/全 32 任务、哪些泛化轴、多少 episodes、是否配对场景；避免把单次幸运 run 当结论（TabTabTab 实测 17% flip rate）。

---

## 12. 实验设计与 Go/No-Go

### 12.1 假设

- **H1**：显式目标接地（SCOPE-G）能提升干扰物/未见物品/背景轴的成功率或步骤分，且只在 confidence 高时生效、低置信回退不伤原基线。
- **H2**：低频清单式 VQA（SCOPE-V）能把完成判定边界错误与早切步降下来，从而提升步骤分与成功率，且不显著增加端到端 p95 延迟。
- **H3**：用户测试（W3）产生的硬负例/干扰数据能在一轮回流后带来可测增益；同时 API 契约测试先消除工程性 0 分。
- **H4**：W4 蒸馏可在不牺牲（或极小牺牲）成功率的前提下消除外挂延迟/合规风险。

### 12.2 消融矩阵

| 配置 | 组成 | 目的 |
|---|---|---|
| R0 | 单 VLA/WAM + D-SKILL + ENDURE（现有基线；可选 VIT） | 基线 |
| R1 | R0 + W1-G（门控双流/高亮，不重训） | 纯推理接地收益 |
| R2 | R1 + W2-V（异步清单 VQA + 融合） | 完成判定收益 |
| R3 | R2 + W3（硬负例/干扰数据/恢复策略） | 数据回流收益 |
| R4 | R0 + W4（接地/校验蒸馏单模型） | 单模型合规/延迟 |
| R5 | 完整 SCOPE-LOOP（W1+W2+W3，W4 作为 fallback） | 系统级 |

**评估分层**：

1. **离线**：目标接地 top-1/mIoU、反向伪标签质量、VQA 准确率/ECE/边界 F1（5 任务 × 200 边界点）；
2. **仿真/回放**：5 代表任务×5 泛化轴×≥100 episodes，配对场景多种子；
3. **真机**：先 2 任务 1 slot 定向 A/B（R0 vs R1 vs R2），再 5 任务，最后全 32；
4. **全量**：32 任务×10 次×5 轴，报告 success/progress 与分轴 CI。

### 12.3 统计功效

- 引用 TabTabTab 实测：场景级 success/failure 翻转率约 17%；100 episodes/策略时，可信最小差异约 11.5–12 分（5% 假阳性、80% 功效）。故：
  - 开发期只追 ≥10 分的大效应；小效应（3–5pp）必须配对场景 + ≥300–400 episodes 或仅作探索；
  - 所有对照使用同一冻结场景/评估版本、固定随机种子/初始布局；
  - 报告 95% CI 与配对差异，不只报均值。

### 12.4 Go/No-Go 门禁

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G1 | SCOPE-G 离线 | 1k 人工帧目标 top-1 ≥85%、mask mIoU ≥0.70；错目标率 <5%；额外 p95 ≤100ms 或完全异步 | 缩到 2D/高置信场景；先修自动标注；不进入真机 |
| G2 | SCOPE-G 闭环 | 5 任务离线/仿真干扰物+未见物品轴相对 R0 提升 ≥5pp 或至少不降；真机 2 任务 ≥+10pp progress 或无退化 | 改用训练增广/蒸馏；禁用推理 overlay |
| G3 | SCOPE-V | 边界/完成 F1 ≥0.80；ECE ≤0.05；假完成率 <5%；5 任务步骤分 ≥+3；异步 p95 ≤0.8s | 降级为诊断/日志工具，不参与切换 |
| G4 | USER-TEST | 8 路×4h 0 崩溃/掉线、0 状态串扰；≥500 失败卡片；延迟抖动注入下 p95 可控；契约 checklist 全过 | 先修工程再跑模型；不把工程故障算模型失败 |
| G5 | W4 蒸馏 | grounding top-1 ≥80%；成功率 ≥wrapper−2pp；无额外关键路径延迟 | 保留 wrapper；继续合规确认 |

---

## 13. 资源估算与 4 周落地

### 13.1 资源

- **数据**：33,276 episodes / 811GB（流式读取，不需要全量落盘）；人工审核 1k 帧；问题银行 300–1000 题；用户测试 100–300 条真机干扰/接管（若有机器）+ 31 条公开 live failure 起步。
- **算力（估算，需按现场硬件复测）**：
  - 开发/微调：1–2×24GB 做检测/小 VLM 推理与 LoRA；可选 1–4×24GB 做 grounding aux head；
  - 全量 WAM 训练：约 8×H100×21 天（TabTabTab 经验，非本轮必需）；
  - 评测推理：8 路约需 16 张策略卡 + 3 张编排卡（头部经验）+ 2–4 张共享检测/VQA 卡；预算紧张时把检测/VQA 批处理/降频，优先保动作 p95。
- **人力/工程**：3 条工作流（感知/数据、策略/蒸馏、测试/基础设施），约 2–3 人 4 周。

### 13.2 路线图

| 周 | 里程碑 | 产出 |
|---|---|---|
| W1 | 数据/接口审计 + 问题银行 v0 + 反向标注原型 | 32 任务 query 模板、5 任务伪标签抽检报告、契约 checklist |
| W2 | SCOPE-G wrapper + SCOPE-V 离线评测 + API 压测 | 门禁 G1/G3 初步结果；USER-TEST T4 报告；阈值初版 |
| W3 | 离线/仿真消融 R0–R2 + 用户测试 T1/T2/T3 | 5 任务×5 轴结果；硬负例/QA 数据包；真机 slot 申请与 A/B 方案 |
| W4 | 真机 2 任务 A/B + W4 单任务蒸馏试点 + 决策 | G2/G4/G5 结论；全 32 任务扩展开关（go/no-go）与资源计划 |

---

## 14. 风险矩阵（本轮新增）

| 风险 | 概率/影响 | 早期信号 | 缓解 |
|---|---|---|---|
| 检测错/漏导致高亮错对象 | 中/高 | 目标 top-1 低、掩码抖动、focused 后动作更差 | 置信门控、多帧一致、raw 回退、训练增广、先 2D 后 3D |
| 透明/反光/小物体/未见物品失败 | 高/中 | 掩码面积异常、跟踪丢失 | 腕相机近景、参考图少样本、VQA 交叉确认、硬负例回流 |
| VQA 幻觉/过度自信误判完成 | 中/高 | ECE 高、假完成率升、步骤分降 | 封闭题、不确定选项、校准、滞回、物理门控、teacher 蒸馏验证 |
| 额外模块拉高 p95 延迟 | 中/高 | 8 路并发下队列堆积、staleness 超限 | 异步非关键路径、批处理/降频、超时丢弃、W4 蒸馏、兜底 raw |
| 训练-推理不一致（相机/prompt/归一化/平滑） | 中/高 | 离线好真机 0、动作反向率高 | USER-TEST T5 checklist、回放对齐、真机小步验证 |
| 「单模型」合规争议 | 低/极高 | 审核/规则疑问 | 邮件确认、任务无关冻结模块、准备 W4 单模型版、保留纯基线 |
| 测试噪声/过拟合用户测试 | 高/中 | 小样本大幅波动、测试集分数虚高 | 100+ episodes、配对场景、holdout 测试轴、固定评测版本、flip rate 监测 |
| 真机/数据不可得 | 中/中 | 无机时无法做 T1/T2/T3 | 公开 live failure + 仿真/回放先做；集中真机 slot 做关键 A/B |

---

## 15. 来源与检索日期

所有链接均于 **2026-12-31** 检索：

1. UniBot 挑战赛任务集（32 任务、32,000 演示、169h、评分维度）：<https://unibot.unitree.com/challenges.html>
2. UniBot 官方排行榜（截至检索日显示「即将发布」）：<https://unibot.unitree.com/leaderboard.html>
3. UniBot Runs 页（截至检索日显示「即将发布」）：<https://unibot.unitree.com/runs.html>
4. TabTabTab 实战复盘（2026-12-18；31.6%/52.1、FLUX+Qwen 编排器、32/16 chunk、步骤完成检测、真实平滑滤波器、训练配方、8 路 24×H20）：<https://tabtabtab.ai/blog/unibot-challenge>
5. 官方提交模板/接口/交互质量说明：<https://github.com/unitreerobotics/unibot_submission>
6. UniBot-V1 数据集集合（32 repos）：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>
7. 数据格式示例（HangCup；双目矫正、480×640@30fps、states/actions）：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup>
8. 量子位：蚂蚁灵波首届具身大模型挑战赛决赛（2026-11-17；TARS/SST/EVA 方法；**非 UniBot**）：<https://www.qbitai.com/2026/11/510610.html>
9. UnifoLM-WLA 仓库（Qwen-VL+DiT、30 步 horizon、冻结 VLM 单卡 24GB、LoRA）：<https://github.com/unitreerobotics/unifolm-wla>
10. LingBot-VLA 2.0 UniBot LoRA 模型卡（6.3B、32 任务/33,276 eps、10k steps 单卡 4090、50 步 0.35s）：<https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora>
11. found34 肌肉记忆 UniBot 提交与 PROGRESS（32 任务 brain router、phase engram 审计、ColorArrangement live 结果）：<https://github.com/palontologist/unibot-muscle-memory>
12. found34 真实运行失败/遮挡数据（31 episodes）：<https://huggingface.co/palontologist/found34-unibot-live-flights>

---

## 16. 本轮结论（一句话）

**押注 SCOPE 闭环（W1 目标检测接地 + W2 低频清单式 VQA 校验）：以零重训 wrapper 先验证“看对目标、判对完成”对五轴泛化与步骤分的增益，再用用户测试数据回流和 W4 单模型蒸馏把工程/延迟/合规风险收敛。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 3 轮（灵感词：目标检测 / 视觉问答 / 用户测试）

> 检索日期：2026-12-31。承接第 2 轮 **LATENT-PLAN**（LACS + VIT + TSWP）与第 1 轮 **PACE-32**（D-SKILL + ENDURE + LEDT），本轮把重心从「执行层物理/通信」转到「**目标接地与任务状态验证**」：用目标检测把策略注意力钉在任务对象与目标位置上，用低频、清单式的视觉问答判定子任务是否真的完成，用「用户测试/人因红队」把人为干扰、遮挡与接口交互质量变成可复现的数据与门禁。三者组成 **SCOPE-LOOP**（Scene-Centric Object-grounded Progress Estimator）。

## 0. 一句话判断

公开最强实战方案 TabTabTab（自报 31.6% 成功率、52.1 步骤分）已经用「Qwen3.5-9B LoRA 子任务编排器 + FLUX 世界动作模型 + 32 步计划/16 步上报缓存」解决了「下一子任务选什么」（步骤命名准确率 93.7%），但**没有显式解决「目标在哪里」和「这一步到底做完没有」**：其自述完成检测从 17% 提升到 90% 仍是主要难点，且未使用目标检测/分割做注意力对齐。**SCOPE 的赌注是：在 5 类泛化（尤其干扰物/未见物品/人为干扰）和步骤分上，显式目标接地 + 清单式 VQA 校验，比继续堆端到端动作数据更便宜、更快、更可证伪。**

## 1. 赛事情报与事实核查（检索日期均为 2026-12-31）

- **官方赛事页**：32 项真实桌面任务、约 32,000 条演示、169 小时数据；评分按平均成功率与步骤分，覆盖位置/干扰物/背景/未见物品/人为干扰五类泛化。来源：<https://unibot.unitree.com/challenges.html>（2026-12-31 检索）。
- **官方排行榜状态**：页面仍显示「即将发布 Coming Soon」，无法从官方核验「榜首 <30%」的精确数字。<https://unibot.unitree.com/leaderboard.html>（2026-12-31 检索）。**口径说明**：本轮把用户所述「榜首 <30%」与公开可核验的 TabTabTab 自报「31.6% 成功率 / 52.1 步骤分」同时作为参照；两者可能因官方截榜、评测批次或自报口径不同而有差异，不把 31.6% 当作官方最终排名。
- **TabTabTab 实战复盘**（2026-12-18 发布）：8 台 G1 并行约 4 小时；每任务 10 次×180 秒；32 任务中 19 项至少成功一次；总成功率 31.6%、步骤分 52.1。方案：FLUX 世界动作模型（WAM）+ Qwen3.5-9B LoRA 编排器（每 16 ticks ≈0.5 秒跑一次）；FLUX 内部规划 32 步但向评测器只报 16 步，靠缓存每 0.5 秒重看；策略调用端到端约 1 秒；8 路共 24 张 H20（每路 2 张跑策略 + 1 张跑编排器）。关键教训：子任务提示在 32 任务时远超整任务提示（0.76 vs 0.19 progress；完成率 31% vs 0%）；**步骤命名容易（93.7%）、判断步骤结束难（从 17% 改到 90%）**；LLM Agent 方案推理太慢，无法在 180 秒内完成；真实机械臂会做四抽头滑动平均平滑，策略原始指令反向率 61–69% 而遥操 <1%；仅用真实数据训练。来源：<https://tabtabtab.ai/blog/unibot-challenge>（2026-12-31 检索）。
- **接口与数据**：提交是单个 policy 类，暴露 `metadata` / `get_action(obs)` / `reset()`；观测含 4 路 RGB（左/右头、左/右腕 480×640，无显式深度 key）、双臂关节、末端位姿、夹爪、下身、单条 language 字符串；动作可选 joint 或 ee；`action_chunk_size` 控制 chunk；需暴露 N 个连续端口（8765 起）且状态隔离；**官方会记录每步延迟、延迟波动与动作统计规律，作为结果可信度的一部分展示**。来源：<https://github.com/unitreerobotics/unibot_submission>（2026-12-31 检索）。数据为 LeRobot v3、32 个 repo、约 33,276 episodes / 811 GB / 18.28M 帧；头部双目已矫正，四路 480×640@30fps。来源：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset> 与 <https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup>（2026-12-31 检索）。
- **重要外部旁证（不是 UniBot，不能直接等同规则/任务）**：2026-11 蚂蚁灵波具身大模型挑战赛（48 小时真机决赛，任务为水果摆放/化妆品入架/双人清扫，与 UniBot 不同）。冠军 TARS 82 分：用千问识别干扰物，再按背景颜色把干扰物从图像抹除，让 VLA 看清目标与目的地；季军 SST 65.87 分：DeepSeek 解析指令 → SAM 3 分割目标、压暗背景 → 用倒放视频自动补分割标注并微调 SAM 3（约 1 小时）→ 模型每次 50 步只执行前 16 步；亚军 EVA 73.83 分：7 轮数据回流、额外 700 多条示范/接管数据。来源：<https://www.qbitai.com/2026/11/510610.html>（2026-12-31 检索）。这些结果支持「目标检测/分割重标注 + 目标突出/干扰抑制」在真机任务上有效，但属于不同本体、不同任务，只能作为可迁移假设。
- **UniBot 公开基线/参考实现**：UnifoLM-WLA-1.0-Base 为 Qwen-VL + DiT 动作专家（30 步 horizon、4 步去噪；冻结 VLM 可在单卡 24GB 微调；支持 LoRA），来源 <https://github.com/unitreerobotics/unifolm-wla>；LingBot-VLA 2.0 在全部 32 任务/33,276 episodes 上做 LoRA（6.3B，10k steps，单卡 4090；50 步 chunk 在 4090 上约 0.35 秒；仅报告 open-loop MAE 0.176），来源 <https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora>；公开的 found34「肌肉记忆」方案（32 任务 brain router + vision phase engrams + 夹爪 supervisor；ColorArrangement 单任务 live 最好 100/100、最近 60/100；审计发现 10 个任务 supervisor 从未触发、13 个任务仍在盲相位），来源 <https://github.com/palontologist/unibot-muscle-memory> 与 <https://huggingface.co/palontologist/found34-unibot-live-flights>（均为 2026-12-31 检索）。

**对策略的直接含义**：官方榜单未出，不要围着未公开排名做过度拟合；公开的最强 recipe 是「子任务规划器 + WAM/VLA + 缓存」，其已知短板集中在「目标指代」与「完成判定」；检测/分割 + 结构化 VQA 正好补这两块，而用户测试负责把人为干扰与接口稳定性变成可训练、可验收的闭环。

## 2. 思考过程（可审计摘要）

1. **先修正前提**：第 2 轮把「通信延迟、阻抗控制、路径规划」当作主杠杆，但 10 月实战与 12 月公开复盘显示：头部已用「32 步内部计划 / 16 步上报 + 每 0.5 秒重看」把延迟问题工程化解决，且策略调用 ~1 秒仍可跑完 8 路 4 小时；真正未解的是**语义注意力（看错对象）**、**状态判定（该不该切步/算不算完成）**、**人为干扰下的恢复**。所以第 3 轮不再加更多底层控制器，而是补「感知-验证」层。

2. **拆「目标检测」**：在 32 个任务和五类泛化里，检测不是「识别 32 个类别」这么简单，而是三个具体问题：
   - **任务目标指代**：同一任务可能有多块积木/多个杯子/多种水果，语言只给任务级指令；需要把指令 + 当前子任务解析成「目标物体指代 + 目标区域/容器」。
   - **干扰物与背景抗性**：桌面杂物、未见过物品、背景颜色/材质变化会改变 VLA 注意力；Ant 赛的 TARS（抹除干扰物）与 SST（压暗非目标区、SAM 3 跟踪）证明「视觉前端聚焦」真机有效，但也暴露 SAM 3 零样本不稳定（SST 必须倒放视频自动补标 + 微调）。
   - **状态与几何**：目标是否被抓住、是否在目标位置、是否被人在中途移动、干扰物包络盒在哪里——这些既服务完成判定，也能给第 2 轮的 TSWP 提供可信障碍盒；UniBot 观测没有显式深度，但数据里头部双目已矫正，可先验证评测头相机是否仍为可标定双目，否则退化为 2D 框/桌面假设。
   - **关键设计**：检测/分割不能只做「推理时伪影叠加」——VLA 在原始图像上训练，直接叠加高亮/抹除是分布偏移。因此要么用「原始 + 高亮」双流并带置信度门控，要么把高亮作为训练增广，要么把接地监督蒸馏进 VLA（第 4 点）。标注则优先用**倒放演示自动标注**（终帧目标/目标容器 → 反向跟踪整段），把 33k 演示变成弱监督，再用少量人工审核校偏。

3. **拆「视觉问答」**：VQA 在这里不该做「慢思考规划器」——TabTabTab 明确说 LLM Agent 推理太慢，180 秒等不起。应做**低频、结构化、可校准的验证器（verifier）**：
   - 把每个任务的「步骤/得分点」变成一张**清单**：多个二选一/多选/计数/空间关系问题，例如「红块是否在最右格？」「拉链头是否到顶？」「插头是否完全插入？」「工具箱里现在有几把工具？」「是否有人的手进入工作区/移动了目标？」
   - **只问关键节点**，如当前子任务开始、疑似完成、场景突变、人为干扰、缓存过期时；每 16 ticks 左右异步跑一次，结果带时间戳；不让 VQA 阻塞动作关键路径。
   - **验证而非决策**：VQA 证据与物理信号（夹爪宽度/EE 位置/速度/接触相位）融合成状态机；高不确定性时保留 D-SKILL 原进度 critic 兜底；多帧一致性 + 滞回才允许切换。这样直接攻击 TabTabTab 的「完成检测 17%→90%」痛点，也能把「步骤分」从碰运气变成可验收。
   - **为什么不用大 VLM 直接输出下一步**：大模型判断力强但延迟高、并发成本高；小 VLM/清单式 QA 可在 0.2–0.5 秒级完成，且问题可审计、可蒸馏进单一模型（见 W4）。TabTabTab 的 Qwen3.5-9B 编排器说明 VLM 判断子任务可行，但它没有验证「这一步是否结束」的显式 query，也没有对象级证据；SCOPE-V 是「把开放 VQA 改成封闭清单 + 概率校准 + 时序融合」。

4. **拆「用户测试」**：UniBot 评测没有现场人类纠错，但第 5 类泛化就是「人为干扰」，而且官方公开接口说明明确会看延迟波动与动作异常。所以「用户测试」有三层可落地含义：
   - **人因红队协议（HDUT）**：标准化人为干扰（移动目标/增减干扰物/遮挡相机/人手递物/换未见物品/换背景），记录恢复时间、重试次数、丢物、误切换；把「人为干扰」从第 5 类泛化轴变成可重复实验，而不是等官方评测碰运气。
   - **操作者在环（operator-in-the-loop）测试**：像 TabTabTab 的「人工菜单选步骤」、Ant 赛 EVA 的「人工接管纠错」那样，先量出「人类选步/纠错」相对自动编排的 headroom，再把人工接管片段作为恢复数据回流——这是用户测试直接产出训练数据的路径。
   - **交互质量与接口一致性测试**：8 端口并行、token/状态隔离、动作 chunk 时序、延迟抖动注入、训练/推理一致性（相机布局、prompt、归一化统计、平滑滤波器复现、动作正负号），这些是 TabTabTab 复盘里真实踩过的坑（初始 0% 多由 serving/归一化/Isaac 偏移 bug 造成；真实机械臂有 4-tap 平滑）。用户测试不只是「看机器人做任务」，还应包括「像用户一样使用这个远程策略 API」。
   - 若队伍没有自有机/遥操条件：用公开的 live failure 数据（found34 31 个真实失败/遮挡 episodes）做离线红队与检测/VQA 硬负例；在仿真/回放里合成遮挡与干扰；把真机 slot 集中留给少数关键 A/B，不浪费在无假设的试跑上。

5. **与第 2 轮的关系（深化与修剪，不推倒）**：
   - **保留 V2 VIT**：无力传感下的变阻抗跟踪仍是接触任务的强杠杆，且与 SCOPE 正交（SCOPE 负责「看对、判对」，VIT 负责「做柔顺」）。
   - **V1 LACS 降级为 LACS-lite**：采用头部已验证的「16 步上报 + 32 步内部计划 + 缓存」，只保留 deadline 保护、场景变化/人为干扰时立即作废缓存、延迟抖动 EMA；不再做复杂 P99 优化，因为官方更可能惩罚延迟不稳定而非要求极限吞吐。
   - **V3 TSWP 降级为 TSWP-lite**：完整 SE(3) BIT* 依赖障碍物包围盒，而检测正是其最脆弱输入；改为「SCOPE-G 提供的 3D 盒子 + 预压路点 + 直线/走廊采样」，仅在抓取/插入且检测置信度高时启用，检测不可靠则退回 VLA 隐式路径。
   - **V4 集成**：保留为执行壳；把 D-SKILL 的「进度 critic」升级为 SCOPE-V 的融合证据，把 AXIS（U4）的开放词表检测并入 SCOPE-G，把 LEDT 扩展到 USER-TEST 工具链。

6. **统一架构**：SCOPE-LOOP = 感知前端（SCOPE-G）+ 验证器（SCOPE-V）+ 用户测试/数据引擎（USER-TEST）+ 执行层（D-SKILL/ENDURE/VIT/TSWP-lite/LACS-lite）+ 蒸馏出口（GROUND-ADAPTER）。先做不重训底座的 wrapper 版本拿快速信号，再把接地/校验监督蒸馏进单一 VLA/WAM，降低延迟与「单模型」合规风险。

## 3. 硬约束更新（增量）

| 维度 | 第 2 轮认知 | 第 3 轮修正/新增 |
|---|---|---|
| 官方排名 | 未细究 | 官方榜单页仍「即将发布」；公开最强自报为 TabTabTab 31.6%/52.1（2026-10-23 评测）；不把自报当官方榜首 |
| 头部流水线 | 以为纯 VLA | 公开最强为 **WAM(FLUX) + VLM 编排器(Qwen3.5-9B LoRA) + 32/16 chunk 缓存**；纯 VLA（UnifoLM-WLA、LingBot-VLA LoRA）也有公开权重/微调路径 |
| 观测 | 4 相机 + 本体 | **API 无显式深度 key**；数据集头部双目已矫正，需在评测端确认标定可用性；language 是单条任务指令，无时间轴 |
| 延迟 | 未知阈值、P99 为重尾 | 头部策略调用端到端 ~1s，16 步上报（~0.5s 重看）可工作；**官方会展示每步延迟及其波动、动作统计规律**；稳定 > 极限 |
| 通才约束 | 担心 wrapper 被算多模型 | 头部公开使用独立 VLM 编排器仍被评测；但规则原文未核实「辅助检测/VQA 是否算多模型」——把 W4 单模型蒸馏作为合规回退 |
| 交互/用户 | 未定义 | 第 5 泛化轴「人为干扰」；且接口文档强调交互质量（延迟波动、动作异常）；用户测试需覆盖人因红队 + API 并发/一致性 |
| 数据/算力 | 33k 演示可用 | 33,276 eps / 811GB / 18.3M 帧；公开 LoRA 可在单卡 24GB/4090 完成；完整 WAM 训练约 8×H100×21 天（TabTabTab 经验） |

## 4. 瓶颈诊断：第 2 轮遗留 → 第 3 轮新杠杆

| 遗留瓶颈 | 第 2 轮应对 | 第 3 轮新杠杆 |
|---|---|---|
| B1 指令到几何目标不落地 | D-SKILL 词表 + TSWP 规划 | **SCOPE-G 把指令/子任务解析为目标物 + 目标容器 + 2D/3D 位置**；目标高亮/干扰抑制直接喂 VLA |
| B2 步骤边界/完成判定（头部最大痛点） | 视觉进度 critic $p_t$ | **SCOPE-V 清单式 VQA 校验** + 物理信号融合 + 滞回状态机；异步、可校准、可蒸馏 |
| B3 阶段标签噪声（found34 审计：多个任务 90%+ 分位切分） | 事件分段重标注 | **倒放视频自动分割 + 终帧目标定位**，为检测/VQA 生成像素级弱监督与阶段证据 |
| B4 干扰物/背景/未见物品泛化 | 数据增广、AXIS | **目标突出/干扰物压暗或抹除 + 随机 overlay 训练增广**；检测硬负例来自用户测试 |
| B5 180s + 8 路并发 | LACS 动态调度 | **LACS-lite + 异步验证器**：验证器不占动作关键路径；稳定 chunk 16/内部 32 |
| B6 接触/抖动 | VIT 变阻抗 | 保留 VIT；SCOPE-V 用物理信号做完成门控，避免只靠视觉误判「已完成」 |
| B7 人为干扰与评测工程风险 | LEDT 契约/延迟注入 | **USER-TEST：HDUT 干扰脚本 + operator-in-loop + 8 路 4h API 一致性/抖动压测 + 失败回流** |

## 5. 本轮创新点清单（增量）

### W1（P0，旗舰）SCOPE-G：目标中心场景图与目标/干扰物视觉前端

- **动机**：五类泛化中有三类（干扰物、背景、未见物品）本质是「注意力被非任务信息吸走」；公开头部方案用子任务提示缓解但未显式定位目标；Ant 赛冠军/季军分别用「VLM 识别干扰物并抹除」「SAM 3 分割目标+压暗背景+倒放标注微调」拿到高名次。UniBot 尚无公开同类方案，且检测还能给 TSWP 提供障碍盒、给 SCOPE-V 提供对象证据。
- **与现有方案差异**：不训练新 VLA 底座，也不按 32 任务训 32 个检测器；采用**通用开放词表检测/分割 + 反向演示自动标注 + 多视角跟踪**，输出统一对象槽（target / receptacle / distractor / human-hand）+ 3D 盒/位姿；对 VLA 采用「原始+高亮双流 + 置信度门控」，避免 SST/TARS 那样直接改图造成原始图像分布偏移。
- **技术可行性**：高。检测/分割/跟踪均可用现成模型（需验证许可证与本地部署）；数据已有 33k 演示与矫正双目；核心新增是自动标注与门控逻辑。需确认评测端双目是否可三角化（无深度 key）。
- **所需资源**：数据——33k 演示流式读取 + 1k 帧人工审核；算力——1 张 L20/L4 级 GPU 可服务 2–4 路检测（2–4Hz），小分割/检测器微调 1 张 24GB；接口——在 `get_action` 内预处理图像，无需新增 obs key，但要保证 p95 延迟增益可控。
- **落地步骤**：① 32 任务指令→目标/容器 query 模板 + 子任务词表对齐；② 终帧检测 + 倒放跟踪生成掩码/框伪标签，人工抽检 1k 帧并校正；③ 离线评测目标 top-1 召回、掩码质量、干扰物抑制对 VLA 动作的影响（原图 vs 高亮 vs 双流）；④ 真机 2 个干扰物任务 A/B（不重训 / 增广微调 / LoRA 蒸馏）。
- **主要风险**：检测错/漏导致高亮错对象、直接叠加造成分布偏移、透明/反光/小物体失败（SST 已证实零样本 SAM 不稳）、双目若未标定则 3D 退化、额外 GPU/延迟在 8 路并发下放大。缓解：raw+overlay 双流、置信度门控、多帧一致、训练增广、2D 兜底、异步与超时降级。

### W2（P0）SCOPE-V：清单式 VQA 完成度校验器

- **动机**：TabTabTab 明确「子任务命名容易、判断结束难」（17%→90% 是最大工程改进）；found34 审计显示阶段标签多为分位切分且 supervisor 常失效；步骤分只给部分进展，误切换/漏切换直接丢分。VQA 提供任务语义级「是否完成」证据，且可对人为干扰（目标被移动/遮挡）发问。
- **与现有方案差异**：不是让大 VLM 直接输出下一步（慢且不可审计），而是把每个任务的得分点转成**封闭式清单问题**（是/否、多选、计数、空间关系、前后帧变化），用小型 VLM 低频回答；输出概率经校准后与物理信号（夹爪/EE/VIT 相位）融合成 HMM/对数几率状态机；**异步、带时间戳、不阻塞动作**。
- **技术可行性**：中高。小 VLM（2B–4B 级）在 224–448px 上通常可 0.15–0.5s/次；问题银行可离线生成；可用演示终帧、倒放片段、人工干扰片段自动构造正负 QA；需处理小物体/遮挡/多对象计数与 VLM 过度自信。
- **所需资源**：数据——每任务 10–30 个检查点问题（32 任务约 300–1000 题），从得分点/演示自动生成 + 人工抽检；训练——小 VLM LoRA 或仅用现成模型 + 温度校准；算力——1–2 张 24GB/推理卡，8 路可批处理/共享；接口——仅读 obs 图像与本体，不新增动作 key；运行在策略之外异步。
- **落地步骤**：① 从官方任务得分点/演示终帧生成问题银行与答案选项；② 在 5 个代表任务（ColorArrangement、Unlock、PlugInEthernet、ZipUp、SyringeWaterTransfer）标 200 个边界点，测小 VLM 准确率/校准/延迟；③ 接入 D-SKILL 进度融合，做「视觉-only vs 视觉+VQA vs 视觉+VQA+物理」消融；④ 5 任务 × 5 泛化轴真机 A/B（≥100 episodes/配置）。
- **主要风险**：VQA 错判「已完成」导致早切步、遮挡/小物体看不准、问题覆盖不到长尾步骤、多对象计数幻觉、额外模型合规争议；缓解：不确定时弃权回退物理/进度 critic、多帧滞回、问题银行版本化、teacher-student 蒸馏到单一模型（W4）、提前向主办方确认。

### W3（P1）USER-TEST：人因红队、操作者在环与交互质量门禁

- **动机**：第 5 泛化轴「人为干扰」在公开复盘中仍是空白；Ant 赛 EVA 用 7 轮人工接管/回流提分、TabTabTab 用人工菜单先跑通编排器再蒸馏；接口文档明确会展示延迟波动/动作异常。没有系统化用户测试，就无法区分「模型不行」还是「服务/归一化/相机/平滑不一致」。
- **与现有方案差异**：第 2 轮 LEDT 是仿真/回放环境；本轮增加**人因协议与真实交互质量门禁**：HDUT 干扰脚本、naive operator 测试、operator-in-loop 菜单/接管数据、8 路并发延迟抖动与状态隔离压测、训练/推理契约检查表（相机/prompt/归一化/控制空间/平滑滤波/符号约定）。并明确用户测试数据的回流格式与去偏规则（防测试集泄漏）。
- **技术可行性**：中。若有自有机/合作机可做全量；若无，则用公开 live failure 数据 + 仿真遮挡/干扰 + 官方真机 slot 少量定向 A/B；API 压测可完全本地完成。人因实验需 3–5 名非建模成员/同行，成本可控。
- **所需资源**：数据——公开 found34 live flights（31 episodes）+ 自采/接管 100–300 条（若有真机）；算力——CPU/本地推理 + 一台小 GPU 做 8 路压测；接口——严格按 `unibot_submission` 的端口/token/state 隔离；工具——LEDT 新场景脚本、失败卡片、延迟注入器。
- **落地步骤**：① 写 HDUT 协议与失败分类（目标错/抓取错/放置错/早切步/晚切步/人为干扰未恢复/接口异常）；② 8 路 4h 压测 + 延迟抖动注入，先找工程 bug；③ 5 名非建模测试者按 5 泛化轴跑（或离线视频测试），产出失败卡片；④ 将失败片段转成 SCOPE-G 硬负例与 SCOPE-V 负 QA，回流一次迭代。
- **主要风险**：测试者行为不一致、样本量小导致噪声、真机时间昂贵、把测试场景过拟合进训练。缓解：标准化脚本 + 配对场景 + 预留 holdout 轴、记录 flip rate、只回流训练/验证不碰最终测试、公开数据与自采数据分域报告。

### W4（P1）GROUND-ADAPTER：把接地与校验蒸馏进单一 VLA/WAM

- **动机**：推理时外挂检测/VQA 会增加延迟、多模型合规不确定（尽管 TabTabTab 使用独立编排器被接受）；若能把「目标在哪里、当前阶段是否完成」变成单一模型的辅助监督/内部表示，可在不增加关键路径延迟的前提下泛化。
- **与现有方案差异**：不改变「one policy for 32 tasks」的合规性，把 SCOPE 当 teacher：用倒放自动标注的掩码/框 + SCOPE-V 的 QA 软标签，给 VLA 的 VLM 隐层加轻量 grounding head / progress head（或给 WAM 加目标裁剪/掩码条件），LoRA 微调；推理时可去掉外挂，或仅在不确定时调用外挂复核。相比「只做提示/编排器」，这是把对象级监督写进动作模型。
- **技术可行性**：中。UnifoLM-WLA 支持冻结 VLM + LoRA/动作头微调（单卡 24GB），LingBot LoRA 已在全量数据上单卡 4090 完成；额外 aux head 成本小。难点是伪标签噪声、灾难性遗忘、以及 WAM 的条件注入需改架构。
- **所需资源**：数据——W1 伪标签 + W2 QA 软标签 + 演示；算力——1–4 张 24GB/40GB 做 LoRA/aux head（完整底座微调需 8×H100 级，非本轮必须）；接口——保持原 metadata/动作格式，辅助头只在训练/内部使用。
- **落地步骤**：① 在单任务（ColorArrangement 或 Unlock）验证 grounding aux loss 是否提升目标相关动作与泛化；② 扩到 5 任务，比较「外挂 SCOPE」vs「蒸馏单模型」的成功率/延迟/合规；③ 若蒸馏可靠，再扩 32 任务 LoRA；④ 保留外挂作为 fallback/上限参照。
- **主要风险**：辅助任务干扰动作学习、伪标签偏差被放大、WAM 条件注入破坏预训练先验、训练成本超支。缓解：LoRA + 小权重 warmup、只在关键层加 head、先在子集验证、双基线对照。

### 清单修剪（第 2 轮 → 第 3 轮）

- **V2 VIT：保留（P1）**，不与 SCOPE 抢资源，作为接触任务底座。
- **V1 LACS：降级 LACS-lite（P2）**，只做「16 上报/32 内部 + 缓存失效 + deadline 保护 + 抖动平滑」，砍掉复杂在线优化。
- **V3 TSWP：降级 TSWP-lite（P2）**，依赖 SCOPE-G 盒子的置信度；优先预压路点/走廊，不做全空间 BIT*。
- **V4 集成：保留为执行壳**，新增 SCOPE 调用点与熔断回退。
- **AXIS（U4）**：并入 SCOPE-G 的开放词表检测/自动标注；**RETRO（U3）**：作为问题银行/参考图检索先验；**CONTACT（U6）**：物理信号并入 SCOPE-V 融合，不单独做硬门控。

## 6. 优先级与组合判断

| 创新点 | 预期收益 | 证据强度 | 成本 | 风险 | 优先级 | 依赖 |
|---|---|---|---|---|---|---|
| W1 SCOPE-G | 高：干扰物/未见物品/背景泛化、目标错抓 | 高（Ant 真机案例 + 头部未做显式接地） | 低–中（检测 + 伪标签 + 前端） | 中（检测错/分布偏移） | **P0** | 33k 演示、双目/2D 标定、GPU |
| W2 SCOPE-V | 高：完成判定、步骤分、人为干扰 | 高（TabTabTab 完成检测痛点、found34 审计） | 低–中（问题银行 + 小 VLM + 校准） | 中（VQA 幻觉/延迟） | **P0** | W1 对象证据、物理信号、边界标注 |
| W3 USER-TEST | 中–高：人为干扰恢复、接口稳定、数据回流 | 中高（TabTabTab 人工菜单/接口约束；EVA 回流） | 低（协议/压测）–中（真机） | 中（样本噪声/成本） | **P1** | LEDT、公开 live failure、可选真机 |
| W4 GROUND-ADAPTER | 极高：单模型合规、零额外延迟 | 中（LoRA 可行，效果待证） | 中（LoRA 1–4 GPU） | 中高（遗忘/伪标签） | **P1（W1 后）** | W1/W2 标签、底座微调 |

**组合判断**：先上 **W1+W2 的 wrapper 版本**（不改底座，最快拿信号），并行跑 **W3** 的 API 压测与失败数据；只有当 W1/W2 证明有效且延迟/合规成为瓶颈时，才投入 W4 蒸馏。**最值得押注：W1 + W2 = SCOPE 闭环**（目标检测把注意力钉住，清单式 VQA 把「是否完成」钉住）。

## 7. 当前最大风险

**科学风险**：检测/分割与 VQA 都会在分布外（未见物品、透明/反光、遮挡、人为干扰）出错，而「高亮错对象」或「误判已完成」会让 VLA/状态机比原始方案更自信地错；且额外模型在 8 路并发/180 秒预算下可能被延迟与合规放大。**缓解**：原始/高亮双流与置信度门控、VQA 弃权与物理信号兜底、多帧滞回、100 episode 配对 A/B 与预设 Go/No-Go、保留 B5/LATENT 纯策略熔断回退、提前做单模型蒸馏与合规确认。

## 8. 下一轮待验证

1. 官方排行榜是否发布、头部成功率的官方口径；辅助检测/VQA 模型是否被允许（邮件向 challenge_support 确认）。
2. 评测端 `cam_left_high` / `cam_right_high` 是否仍为可标定双目；无深度时 3D 盒子退化策略的精度。
3. 倒放自动标注在 32 任务上的 mIoU/召回（抽 1k 帧人工校验）；透明/小物体/反光失败率。
4. 小 VLM 在 5 代表任务边界问题上的准确率、ECE、p95 延迟；问题银行覆盖度。
5. 推理时高亮 vs 训练增广 vs 蒸馏哪种真机增益最大；双流是否影响既有 VLA 基线。
6. 公开 live failure 数据集（found34，31 episodes）能否作为人为干扰/遮挡的初始验证集；自采干预数据的成本。
7. 100 episode 配对实验的统计功效（TabTabTab 17% flip rate → 约 12 分可检测差异；小效应需更多或配对设计）。

---

## 与第 2 轮的对应关系表

| 第 2 轮产物 | 第 3 轮继承/扩展 |
|---|---|
| D-SKILL 子技能词表 | SCOPE-G 的 query 模板来源；SCOPE-V 问题银行的阶段键 |
| 进度 critic $p_t$ | 升级为 D-SKILL + SCOPE-V + 物理信号的融合后验；VQA 弃权时回退原 critic |
| ENDURE Deadline Scheduler | 消费 LACS-lite；SCOPE-V 发现人为干扰/场景突变时触发恢复与缓存作废 |
| LACS | 降级 LACS-lite：16/32 + 缓存失效 + deadline 保护 + 抖动；不再做复杂在线优化 |
| VIT | 保留；物理相位（自由/预压/插入/保持）作为 SCOPE-V 融合证据 |
| TSWP | 降级 TSWP-lite；障碍盒来自 SCOPE-G，置信度低则退回 VLA 隐式路径 |
| LEDT | 扩展为 USER-TEST 工具链：8 路压测、延迟抖动、人为干扰脚本、失败卡片、QA 标注 |
| AXIS（U4） | 并入 SCOPE-G 开放词表检测 + 倒放自动标注 |
| RETRO（U3） | 检索相似任务的成功终帧/干扰片段，作为目标与目标状态参考图 |
| CONTACT（U6） | 物理信号并入 SCOPE-V 状态融合，不再单独硬门控 |

> 本轮不推倒第 2 轮：执行层继续沿用 LATENT-PLAN 的核心（尤其 VIT），把系统复杂度预算集中投向「感知接地 + 状态验证 + 用户测试」；SCOPE 为纯运行时 wrapper，可先于任何重训验证，再选择是否蒸馏进单一模型。

**一句话收束：当前最值得押注的创新点是 SCOPE 闭环（W1 目标检测接地 + W2 低频清单式 VQA 完成校验）——先以零重训 wrapper 命中头部方案最痛的『看错对象』与『何时算完成』，再决定是否用 W4 蒸馏进单一 VLA/WAM。**
<!-- IDEA:END -->

## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：需求洞察 / 演示方案 / 续航能力）输出四类产物：

1. **证据台账**：规则、接口、数据、榜单快照、公开团队实践与物理续航约束；
2. **问题形式化**：32 任务通才策略在 180 秒、单模型、五类泛化轴、自托管推理下的优化目标；
3. **旗舰方案 PACE-32**：U1 D-SKILL（演示驱动的共享子技能与进度编译器）+ U2 ENDURE（时限感知运行时），配套 U5 LEDT（本地评测数字孪生）；
4. **验证与路线图**：离线/回放/单任务真机/全量评测门禁、消融矩阵、12 周计划与风险登记。

> 说明：本题按新赛道第 1 轮重新立项，不继承旧 R7-CFV-SR 的定义与编号。所有外部信息检索日期均为 2026-12-31；对无法在官方实时页面复核的数字明确标注置信度。

---

## 1. 证据台账

### 1.1 赛制、接口与数据

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 赛题与赛道 | 32 个桌面操作任务；仅多任务通才模型赛道；单一模型完成全部 32 任务，禁止按任务混用多个模型；架构不限；单任务测试通道不计分 | 规则手册（中/英） | 高；官方文档 |
| 评测次数与泛化 | 每任务 10 次；五类泛化各 2 次：位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰 | 规则手册 | 高 |
| 时间与排序 | 单次最大 180 秒，超时失败；按 32 任务平均成功率排序，其次平均步骤分，再按提交时间早者靠前 | 规则手册 | 高 |
| 部署与接口 | 选手自托管推理服务；官方通过远程 API 调用；官方提供 `unibot_submission` 模板与文档；在线推理需稳定 | 规则手册 + 官方提交仓库 | 高 |
| 接口形状 | 提交 policy 类提供 `metadata`、`get_action(obs)`、`reset()`；观测含 4 路相机（head stereo L/R、wrist L/R）与关节/末端状态等；可配置 resize、temporal stacking、action chunk length；评测器从连续端口起服、共享模型后端但状态隔离 | `unibot_submission` README 与公开摘要 | 中高；实现前需以最新模板复核字段名与端口 |
| 数据规模 | 32 任务集合；33,276 episodes；约 18.28M frames；官方口径约 32,000 episodes / 169 小时遥操作 | Hugging Face 集合与数据卡 | 中高；集合汇总口径，单任务卡如 HangCup 为 1043 episodes / 194,564 frames |
| 数据格式 | LeRobot v3.0；4 路相机 640×480×3、30fps、AV1；Apache-2.0 | 数据卡/`meta/info.json` | 高 |
| 任务清单 | HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | 赛事页/规则 | 高；32 项 |
| 步骤分细则 | 官方称按执行情况计算步骤分并计入排名；每任务细则在任务介绍 wiki | 规则手册 + 任务 wiki | 低–中；本轮未读全 100 分细则，需下轮补齐 |

### 1.2 榜单与公开实践

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）；#2 WALLOSS/Generalist Robotics 28.5%；#3 DreamZero/World Model Lab 27.9% | 官方排行榜页（静态页显示 Coming Soon；名次来自搜索索引） | 低–中；实时页需 JS/登录，必须复核 |
| TabTabTab 成绩 | 自报平均成功率 31.6%、平均步骤分 52.1；32 任务中 19 个至少成功一次，其余 13 个展示最佳部分运行 | TabTabTab 博客（2026-12-18） | 中；自报，且博客口径与官方 10 次/任务需区分 |
| 评测规模 | 8 台 G1 并行约 4 小时；每台调用其远程推理；曾用 24 张 H20 服务 8 台（每条 lane：策略 2 张 + 编排器 1 张）；单次策略调用约 1 秒 | TabTabTab 博客 | 中高；自报但细节具体 |
| 模型组合 | FLUX 3 Action（7B WAM，开放权重）+ Qwen3.5-9B LoRA 编排器；编排器每 16 control ticks（约 0.5 秒）看相机并选择下一个子任务 | TabTabTab 博客 | 中高 |
| 训练成本 | FLUX 训练 128k steps；8×H100 约 21 天（508 小时，约 $6,700 spot）；18.3M frames / 约 667GB 视频；提交 81k checkpoint；最终只用真实演示，sim replay 增益未迁移到真机 | TabTabTab 博客 | 中；自报成本与配置 |
| 子任务提示消融 | 32 任务下：整任务提示 0/100 完成 ColorArrangement，子任务提示 31/100；10 任务下整任务 53/109 vs 子任务 16/99（不同 checkpoint，非严格同条件）；32 任务 FLUX+子任务在 ColorArrangement 达 1.00 | TabTabTab 博客 | 中高；注意 10 任务对照不完全对等 |
| 编排器瓶颈 | 选对下一步 93.7%；早期版本仅 17% 会离开已完成步骤（机器人会保持完成姿态超过一分钟），最终版 90%；策略每 32 步规划约 1 秒，但向评测器报 16 步，使机器人每 0.5 秒重问，FLUX 隔次运行、其余用缓存计划 | TabTabTab 博客 | 中高；重要工程技巧 |
| 抖动与平滑 | 策略指令方向反转率 61–69%，人类遥操 0.3–0.7%；真机仍有约 97% 净运动，因 Unitree 遥操/部署栈有四抽头加权移动平均（0.4,0.3,0.2,0.1）与 IK 平滑；仿真加回平滑后关节加速度从 979–1582 降到 310–489 deg/s² | TabTabTab 博客 + `xr_teleoperate` / `unitree_IL_lerobot` 代码 | 中高；代码可查，官方评测栈仍以实际为准 |
| 评测波动 | 相同 checkpoint/场景重复运行约 17% 场景成功/失败翻转；需要约 100 episodes 的冻结基准才能可靠区分约 12 个百分点差异 | TabTabTab 博客 | 中高；统计设计必须考虑 |
| 仿真差距 | 模型视角下真实帧与其同刻仿真回放余弦相似度 0.67，低于两个不同真实 episode 的 0.77；约一半差距来自相机位置 | TabTabTab 博客 | 中；单模型/单任务测量 |
| LLM agent | Agentic LLM 推理/思考时间过长，无法在 180 秒内完成真机任务，被放弃 | TabTabTab 博客 | 中高；定性结论 |
| 低成本基线 | `ezhoureal/lingbot-vla-v2-unibot-lora`：LingBot-VLA 2.0（约 6.3B，Qwen3-VL-4B + action expert MoE），LoRA rank 64（q/v/o），10k steps，单张 RTX 4090，val loss 0.085；约 0.35s/50-step chunk；含 UniBot 提交 wrapper | Hugging Face 模型卡 | 中；需实测复现 |
| 社区失败审计 | `palontologist/unibot-muscle-memory` 首交 `muscle-memory-17t` 为纯本体 17/32 部分完成；32 任务 Brain Router 每任务 3 阶段（approach / grasp&lift / place&release）；审计发现 10 个任务 supervisor 从未触发 close、9 个任务用分位数切阶段导致标签错误、13 个任务后两阶段无视觉；T06 ColorArrangement 7 次长跑 2×100、4×60、1×30 | GitHub `PROGRESS.md`（2026-12-22） | 中高；公开自报，可作负面证据 |
| 公开 live 数据 | 31 条真机飞行记录（frames + telemetry + MCAP + tools）已开源 | Hugging Face `found34-unibot-live-flights` | 中高 |

### 1.3 续航与运行条件

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| G1 电池 | 官方标称约 2 小时；9000mAh 快拆电池；54V 5A 充电 | Unitree G1 官网/支持页 | 中高；具体评测机配置/换电流程未在已读规则中说明 |
| 第三方实测 | 混合使用约 1 小时 49 分，站立约 2 小时 49 分 | 第三方评测（二手来源） | 低–中；仅作量级参考 |
| 执行器热约束 | 社区讨论称连续主动工作约 5–15 分钟后需 10–30 分钟冷却 | 社区来源（二手） | 低；需以真机/官方手册复核 |
| 评测节奏 | 8 台并行约 4 小时；按 32 任务×10 次×最长 180 秒估算，单台累计主动操作时间可达小时级，换电/充电/轮换不可避免 | TabTabTab + 规则推算 | 中；换电细节待核实 |
| 推理能耗 | 头部 8 路并发用 24×H20；若以 8×H100 训 FLUX 约 21 天，算力成本与电力成本必须计入方案可行性 | TabTabTab 博客 | 中；自报成本 |

> **外部数据规则**：规则明确提供官方 33k 演示，但未在已读章节说明是否允许额外外部数据（如 2026-09 Unitree 额外 Dex1 数据、HubEgo-100K、UnifoLM-WLA 预训练权重）。在未确认前，不把外部数据作为主方案前提，只列为 U4 的条件性增强。

---

## 2. 问题形式化

### 2.1 基本对象

- 任务集合 $\mathcal{T}=\{1,\dots,32\}$，每个任务 $\tau$ 的评测场景来自五类泛化 $g\in\{\text{pos},\text{distract},\text{bg},\text{unseen},\text{human}\}$，每类 2 次，共 10 次。
- 一条演示轨迹 $D_i=\{(o_t,a_t)\}_{t=0}^{T_i}$，其中 $o_t=(I^h_L,I^h_R,I^w_L,I^w_R,s_t)$ 为 4 路图像与本体状态（关节、夹爪宽度/命令、末端位姿等），$a_t$ 为动作/动作块。原始演示只有任务标签，没有步骤标签。
- 单任务时间预算 $T_{\max}=180$ 秒；一次运行的成功收益为 $y\in\{0,1\}$，步骤分为 $r_{\text{step}}\in[0,100]$（细则待补）。
- 策略 $\pi_\theta(a_{t:t+K-1}\mid o_{\le t}, c_t)$ 输出长度为 $K$ 的动作块；$c_t$ 为任务/子任务上下文。

### 2.2 D-SKILL 分段与共享技能

对每类任务演示做事件分段：

$$
\mathcal{S}(D_i)=\{(l_{ik},r_{ik},s_{ik})\}_{k=1}^{K_i},\qquad s_{ik}\in\mathcal{V}
$$

其中 $l,r$ 为片段起止，$\mathcal{V}$ 为跨 32 任务共享技能词表（初始种子如 reach、grasp、lift、transport、place、release、turn、insert、pour、fold，可由聚类与 VLM 约束标注扩展）。分段器使用可观测事件特征：

- 夹爪命令/宽度变化与 stall（闭合、持续夹持、释放）；
- 末端速度/高度/姿态变化、抬升事件；
- 双臂协调/物体位移代理（光流或分割变化）；
- 接触代理（夹爪宽度与命令差、位置误差、参考电流若可得）。

对新演示或在线观测，边界检测器给出候选边界；分类器将其映射到 $\mathcal{V}$。目标是在 held-out 演示上最大化边界 F1 与片段标签一致性。

### 2.3 进度 critic 与终止

对当前子任务 $s$，进度 critic 输出

$$
p_t = P_\phi(\text{子任务 }s\text{ 已完成}\mid o_{\le t}, s)\in[0,1]
$$

完成判定为 $\hat{y}_t=\mathbb{1}[p_t\ge \eta_s]$，并以连续多帧确认避免抖动。其监督来自 D-SKILL 片段边界（片段末端为正，起始/中段为负），在 held-out 任务上以 ECE 与完成时刻误差评估。下游使用方式：

- 作为编排器/策略的子任务切换信号（「何时换」），而非只做「下一步选什么」；
- 作为运行时时间预算估计与安全收尾依据。

### 2.4 运行时约束与目标

在线时刻 $t$ 的剩余时间为 $B_t=180-t$。运行时观测延迟历史 $\hat{\ell}$、动作块缓存年龄 $a_{\text{cache}}$、场景变化分数 $d_{\text{scene}}$（检测人为干扰/物体被移动）。优化目标可写为

$$
\max_{\pi,\text{exec}} \; \mathbb{E}\left[\sum_{\tau=1}^{32}\frac{1}{10}\sum_{j=1}^{10}\Big(y_{\tau j}+\lambda\, r_{\text{step},\tau j}\Big)\right]
\quad \text{s.t.}\quad t_{\text{episode}}\le 180,\; \ell_{p95}\le L_{\text{SLA}},\; \text{单通才系统}.
$$

其中 $\lambda$ 由排行榜「先成功率、后步骤分」的字典序近似为小权重；$L_{\text{SLA}}$ 由自托管服务与官方调用超时决定（目标 P95 端到端约 1 秒级，需按实测调整）。

### 2.5 时间预算估计

对当前子任务 $s$ 与进度 $p_t$，用历史片段时长分布估计剩余时间：

$$
\hat{T}_{\text{rem}}(t)=\big(1-p_t\big)\,\hat{\mu}_{s}+\hat{\sigma}_{s}
$$

若 $B_t<\hat{T}_{\text{rem}}(t)+m_{\text{safe}}$，ENDURE 触发：切换到「可完成的最后子步骤/安全收尾」、降低重规划频率或启用更快动作块；若 $d_{\text{scene}}$ 超过阈值或缓存过期，则立即作废缓存并重规划。

---

## 3. 旗舰架构 PACE-32

```
离线：33k 演示
  └─ D-SKILL：事件分段 → 共享技能词表 → 片段标签 → 进度 critic
         ├─ 训练/提示：子任务条件策略（单一通才底座）
         └─ 评测资产：冻结基准 + 失败分类

在线：观测（4 相机 + 本体）
  └─ ENDURE Executive
        ├─ 编排器/缓存：任务→下一共享技能
        ├─ 策略：子任务提示 → action chunk
        ├─ 进度 critic：p_t / 完成确认 → 切换
        ├─ Deadline Scheduler：剩余时间/延迟/缓存/干扰 → continue|replan|switch|fallback|finalize
        └─ 安全门控：夹爪 stall / 场景突变 / 超时前收尾
  └─ 动作 → 真机或 LEDT 回放
```

### 3.1 D-SKILL 算法步骤

```text
输入：32 任务演示 D（4 相机 + 本体状态 + 动作），可选小规模人工种子词表 V0
1. 预处理：统一 30fps、相机键顺序与分辨率；计算夹爪宽度/命令、
   末端速度/高度、关节速度、图像嵌入（降采样）与物体运动代理。
2. 事件检测：对每条轨迹检测夹爪 close/open/stall、抬升、释放、
   运输起止、接触异常候选边界；合并过短片段（<0.4s），去除抖动边界。
3. 片段切分：在每个候选边界处切分，得到片段集合；记录切分置信度。
4. 跨任务聚类：用片段视觉/运动/状态特征聚类；按 V0 种子对齐，
   形成共享技能词表 V（每个技能可有任务相关别名但共享底层提示模板）。
5. 约束标注：用 VLM 对小批代表片段生成候选标签，限制在 V 内；
   人工抽检高置信片段，纠正系统性错误（尤其接触密集任务）。
6. 训练进度 critic：以片段边界构造正负样本；轻量视觉编码器 +
   本体 MLP/时序头，输出完成概率；做温度校准与多帧确认。
7. 下游打包：为每条演示生成子任务提示序列与进度标签；
   产出冻结的 held-out 分段基准与边界/进度评估脚本。
```

**关键实现约束**：

- 不在 32 个任务上各训一个专家策略；共享词表与单一底座策略是满足「通才模型」约束的核心；
- 对比例/位置/背景/未见物品/人为干扰五轴分别留出 held-out 演示，避免 D-SKILL 只在同分布上自嗨；
- 对 palontologist 暴露的失败模式（分位数切阶段导致 99.9% 标签集中）设置审计：每任务片段时长分布、夹爪事件覆盖率、阶段标签熵必须单独打印。

### 3.2 ENDURE 在线运行时

```text
输入：obs, session_state, model_serving_metrics
状态：当前任务 τ、当前技能 s、进度 p、剩余时间 B=180-t、
      缓存动作计划 C（age, chunk_len, 场景快照）、延迟历史
1. 场景变化检测：
   用低维图像嵌入/物体区域变化比较当前帧与缓存快照；
   若 d_scene > θ_scene（疑似人为干扰/物体被移动）→ 清空缓存，置 replan。
2. 子任务选择：
   若尚无技能或 p ≥ η_s 连续 m 帧已确认完成 → 调编排器选下一个技能；
   否则保持当前技能。编排器可每 h 个 control ticks 调用一次，
   其余请求复用当前技能/缓存计划。
3. 策略请求：
   按技能提示生成动作块；若模型一次规划 K 步而评测器期望较小 chunk，
   可向评测器只暴露 h<K 步并在内部缓存 K 步计划，
   仅在缓存未过期且无场景变化时复用（模拟头部 16/32 步技巧）。
4. Deadline 调度：
   计算 T_rem_hat = (1-p)*mu_s + sigma_s；
   若 B < T_rem_hat + m_safe：
     若任务有可独立得分的后续子步骤，切换到最短/最高价值步骤；
     否则进入 finalize（完成当前抓取/放置/释放并安全停止）；
   若预测延迟 p95 > L_SLA 或连续调用超时 → 降低重规划频率/
     启用更快缓存/备用轻量策略（若规则允许且仍为同一系统）。
5. 动作与安全门控：
   输出动作 chunk；监测夹爪命令-宽度差与位置误差，
   检测到 stall（夹住/卡住）时有限次微调/重试，超限则进入下一阶段或结束。
6. 记录：每步动作、p、缓存命中、重规划原因、延迟、
   预估剩余时间、实际结果，用于回放与失败分类。
```

### 3.3 接口与测试清单（LEDT）

以下清单基于官方模板与公开 README，提交前以最新仓库版本为准：

- 模型类：`metadata`（观测/动作空间、图像 resize、temporal stacking、chunk length 等）、`get_action(obs)`、`reset()`；
- 观测键：`head_stereo_left/right`、`wrist_left/right` 相机与关节/末端/夹爪状态；确认键名、顺序、单位与归一化；
- 服务：连续端口起服（公开信息为从 8765 起，具体以模板为准）；共享模型后端、每 session 隔离状态；msgpack 编解码；
- 并发：N 路同时请求、独立 reset、不串状态；超时/重试/健康检查；
- 代码契约：输入 dtype/shape、NULL/缺帧处理、动作裁剪、异常不崩溃；
- 回放：本地录制观测 → 请求 → 记录动作与延迟；8 路并发 4 小时 soak；
- 可信度：记录延迟分布、动作规律性/抖动指标与异常原因，不能通过刷异常请求规避评测。

---

## 4. 创新点卡片（详细版）

### U1 D-SKILL（P0，旗舰）

- **要解决的问题**：整任务提示在 32 任务下退化；步骤切换和终止判定是公开瓶颈；已有分段存在错误标签。
- **可证伪假设**：自动事件分段 + 共享技能词表 + 进度 critic，能比整任务提示/人工粗分段显著提高下游任务步骤分与完成率。
- **实验**：同一底座、同一训练预算下比较 B1 整任务提示、B2 人工固定子任务脚本、B3 D-SKILL 提示、B4 D-SKILL + 进度 critic。
- **成功门槛**：held-out 边界 F1 ≥0.80；片段标签审计通过；下游在固定基准上步骤分提升 ≥3 分或完成率提升 ≥3 个百分点，且不显著增加延迟。
- **失败回退**：保留人工种子词表与规则分段；只把 D-SKILL 用作数据审计工具。

### U2 ENDURE（P0）

- **要解决的问题**：180 秒超时、8 路并发延迟、步骤切换/缓存过期、无效绕路。
- **可证伪假设**：显式时间预算+进度估计+场景变化缓存失效，可降低超时率并提高步骤分，同时保持/提升成功率。
- **实验**：固定策略下开/关 ENDURE；压测 8 路 4h；注入人为干扰与延迟抖动；A/B 缓存策略。
- **成功门槛**：超时率下降 ≥30%；P95 ≤1.2s 或满足官方预算；8 路无状态串扰/崩溃；成功率不降。
- **风险**：过早 finalize 丢步骤分；缓存遇到人为干扰会错；保守调度可能降低探索。

### U3 RETRO（P1）

- **机制**：基于 D-SKILL 片段的检索记忆，为当前观测检索最近/最相似片段，提供子目标、下一步技能建议或失败恢复候选；仅作为提示/重排/回退，不做低层动作硬混合。
- **评估**：top-k 技能纯度、OOD 检索校准、步骤分增益、额外延迟 <50ms。
- **风险与门禁**：OOD 检索自信错误；若检索在 held-out 五轴上无稳定增益或延迟超预算，则不进主路径。

### U4 AXIS（P1）

- **机制**：按五类泛化轴审计演示覆盖，生成定向增广（背景替换、干扰物、颜色/材质/形状扰动、手部遮挡/移动模拟），对缺口任务重采样；不改变评测协议。
- **评估**：分轴成功率、每轴覆盖率、合成伪影检测；与标准训练同预算对比。
- **风险与门禁**：物理不真实的增广可能伤接触任务；先只做视觉增广，接触类增广需真机小样本验证。

### U5 LEDT（P0 先决设施）

- **机制**：本地评测数字孪生 + 接口契约测试 + 冻结回放基准 + 8 路并发压测；把「服务/配置错误」与「模型错误」分离。
- **评估**：契约测试通过率、回放-真机排序相关性、配置错误拦截率、8 路稳定性。
- **风险**：代理指标偏差；需持续用真机 slot 校准。

### U6 CONTACT（P2）

- **机制**：任务无关的接触/夹爪 stall/抬升/滑移监测与释放门控，覆盖 Unlock、PlugInEthernet、SyringeWaterTransfer、ZipUp、PickOutBatteries 等接触密集任务。
- **评估**：接触任务成功率、stall 恢复率、误触发率；全系统仍为单一通才模型+通用运行时。
- **风险与门禁**：G1 无直接力/触觉；需先确认规则接受「通用反射层」；若只能靠任务硬编码则放弃。

---

## 5. 实验设计与门禁

### 5.1 基线与消融

| 编号 | 系统 | 目的 |
|---|---|---|
| B0 | 公开低成本基线（LingBot-VLA LoRA / 可达底座） | 建立可复现基线 |
| B1 | 整任务提示 | 验证指令粒度瓶颈 |
| B2 | 人工/规则固定子任务脚本 | 上界参考与无自动分段对照 |
| B3 | D-SKILL 子任务提示（无进度 critic） | 验证自动分段/共享词表价值 |
| B4 | B3 + 进度 critic | 验证「何时切换」价值 |
| B5 | B4 + ENDURE | 验证时间预算/缓存/并发价值 |
| B6 | B5 + RETRO / AXIS / CONTACT（按失败分类逐个加） | 增益模块消融 |

### 5.2 指标

- **离线**：边界 F1/精度/召回、片段标签一致率、跨任务聚类 NMI/纯度、下一步子任务准确率、进度 ECE/Brier、预计完成时刻误差、每任务事件覆盖率。
- **在线**：平均成功率、平均步骤分、超时率、任务完成时间、时间-进度曲线下面积、重规划次数、缓存命中率、P50/P95/P99 延迟、动作方向反转率/急动度、invalid action 率。
- **系统**：8 路并发 4h 掉线率、超时错误率、session 状态串扰、内存/显存增长、重启恢复。
- **统计**：按 TabTabTab 的 17% flip rate 教训，冻结基准至少 ~100 episodes/配置；配对同场景/多种子；报告置信区间，不用单次跑分下结论。

### 5.3 分阶段 Go/No-Go

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G0 | LEDT 契约与回放 | 官方模板契约测试全过；8 路 4h 稳定；配置错误可拦截 | 先修基础设施，不训模型 |
| G1 | D-SKILL 离线 | held-out 边界 F1 ≥0.80；5 个代表任务进度 ECE 达标；标签审计无系统性错误 | 回退人工词表/规则分段 |
| G2 | 回放/仿真/小样本 | 相对 B1/B2 步骤分 +3 或完成率 +3pp；超时率下降 | 分析失败分类，缩到 5 任务迭代 |
| G3 | 单任务真机 slot | 至少 2 个代表任务（如 HangCup + ColorArrangement/Unlock）复现方向正确；无工程致命 bug | 不放行全量 |
| G4 | 32 任务评测 | 成功率/步骤分相对基线提升且无超时/稳定性回归；消融可解释 | 只提交已验证版本，保留回退 |

---

## 6. 路线图与算力档位

### 6.1 12 周路线图（可按赛程压缩）

| 阶段 | 周 | 任务 | 产物 |
|---|---|---|---|
| P0 | W1–2 | 规则/任务 wiki/模板审计；跑通官方接口；复现低成本基线；搭 LEDT 最小闭环 | 契约测试、回放基准、基线分数 |
| P1 | W3–5 | D-SKILL 事件分段原型（先 5 任务：HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）；审计片段；训练进度 critic | 分段数据、词表、critic、G1 报告 |
| P2 | W6–8 | 子任务提示/策略适配；ENDURE 调度、缓存与 8 路压测；A/B 固定检查点 | B3/B4/B5 对比结果 |
| P3 | W9–10 | 按失败分类决定 RETRO/AXIS/CONTACT；真机单任务 slot 校准 | 选中的增益模块与真机报告 |
| P4 | W11–12 | 全量 32 任务评测、消融、稳定性复测、提交包与回退清单 | 最终提交与复现报告 |

### 6.2 算力与「算力续航」

- **低算力档（推荐先做）**：1–8 张 4090/H20；用于 LoRA 微调、片段编码器、进度 critic、LEDT 并发；重点验证 U1/U2/U5。
- **中算力档**：8×H100 级别才考虑 WAM 全量训练（参考 TabTabTab 21 天/$6.7k）；必须先有离线/回放证据再投入。
- **能耗记录**：每次训练/评测记录 GPU 小时与峰值显存；把推理延迟、并发数与单位任务算力成本纳入「续航」指标，避免只追模型规模。

---

## 7. 风险登记

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| D-SKILL 边界标签在接触密集任务上不可靠 | 中/高 | 5 任务 F1 <0.75；片段时长/标签熵异常 | 事件阈值按任务校准；仅对高置信段用自动标签；回退人工词表 |
| 进度 critic 过/欠切换 | 中/高 | 完成前切换率或完成后 stall 率高；步骤分低 | 多帧确认、温度校准、按任务设定 η_s 下限/上限；用回放调参 |
| 真机评测波动淹没增益 | 高/中 | 同检查点翻转率约 17%；小样本 CI 过宽 | 冻结基准、配对场景、~100 episodes、预注册阈值；不因单次好运冒进 |
| 缓存被干扰/场景变化污染 | 中/高 | 人为干扰轴成功率掉；场景变化分数上升 | 场景嵌入变化检测 + 缓存立即失效；保守时直接重规划 |
| 接口/服务 bug 造成假 0% | 中/高 | 本地成功、远程失败；动作/相机不匹配 | LEDT 契约测试 + 8 路 soak + 提交前 dry-run |
| 过度保守 finalize 丢步骤分 | 中/中 | 超时少但步骤分下降 | 用步骤分-超时联合目标调阈值；保留探索预算 |
| 规则不接受多组件/外部数据 | 低–中/高 | 官方答复或审核拒绝 | 以单一通才策略为核心；外部数据仅作可选实验；提前向官方确认 |
| 物理续航/热限制影响长测 | 中/中 | 单台 4h 评测中出现降频/掉电/夹爪异常 | 缩短单次空闲/无效动作；监控温度/电量（若接口可见）；准备轮换与冷却计划 |
| 算力成本失控 | 中/中 | 单次训练超过预算仍无离线增益 | 门槛制：G1/G2 未过不跑大训练；优先 LoRA/小模型/缓存 |

---

## 8. 未决问题（下轮补齐）

1. **官方步骤分细则**：每任务 100 分如何拆分？是否存在可独立得分的中间步骤？需读全任务介绍 wiki 与挑战页。
2. **完整榜单与头部方法**：4–10 名是谁？头部是否已自动分段/共享子任务？需登录态/公开技术报告核实。
3. **接口精确字段**：相机键、状态维度、单位、归一化、动作 chunk 语义、端口与超时、metadata 字段；以最新 `unibot_submission` 为准。
4. **规则边界**：外部数据/预训练权重是否允许；通用底座 + 通用编排器 + 通用反射层是否算「单一模型」；多进程/多服务如何计。
5. **评测运行时序**：换电/充电/复位耗时是否计入 180 秒；人为干扰的具体触发方式；任务失败判定与允许重试次数。
6. **物理续航与热数据**：G1 实测电池/热节流/夹爪故障率；官方是否允许模型读取电量/温度并影响策略。

---

## 9. 参考来源

1. 赛事主页：https://unibot.unitree.com/index.html
2. 挑战页（32 任务）：https://unibot.unitree.com/challenges.html
3. 排行榜：https://unibot.unitree.com/leaderboard.html
4. 参赛手册中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 参赛手册英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. UniBot-V1 任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
7. 官方提交模板：https://github.com/unitreerobotics/unibot_submission
8. 数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 示例任务数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
10. TabTabTab 参赛复盘：https://tabtabtab.ai/blog/unibot-challenge
11. palontologist 实践与审计：https://github.com/palontologist/unibot-muscle-memory
12. palontologist 公开真机数据：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
13. LingBot-VLA UniBot LoRA 基线：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
14. Unitree G1 产品页：https://www.unitree.com/g1
15. Unitree G1 开发者支持：https://support.unitree.com/home/en/G1_developer
16. Unitree 遥操作平滑实现：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py
17. Unitree 真机策略运行栈：https://github.com/unitreerobotics/unitree_IL_lerobot
18. MolmoAct：https://github.com/allenai/molmoact
19. WALL-OSS：https://github.com/X-Square-Robot/wall-oss
20. DreamZero：https://dreamzero0.github.io/

## 10. 新产物：Tool Call / End-Effector Pose / Concurrent Inference 实物卡

### 10.1 问题形式化扩展

#### 10.1.1 技能函数契约

每个共享技能 \(v \in \mathcal{V}\) 对应一个函数契约：

$$
\text{SkillFunc}(v) = (\text{name}_v,\; \mathcal{I}_v,\; \mathcal{O}_v,\; T^{\max}_v,\; \mathcal{P}_v)
$$

其中：
- \(\text{name}_v\)：技能名称（如 `grasp_lift`）
- \(\mathcal{I}_v = (o_{\text{init}}, g_{\text{pose}})\)：输入，初始末端位姿 \(o_{\text{init}}\) 与目标抓取位姿 \(g_{\text{pose}} \in SE(3)\)
- \(\mathcal{O}_v = (s_{\text{grasp}}, s_{\text{release}})\)：输出，夹爪闭合状态与释放状态的标志位
- \(T^{\max}_v\)：最大可接受时长（秒），由 D-SKILL 片段时长分布的 p95 估计
- \(\mathcal{P}_v\)：前置条件，如「夹爪当前张开」、「当前高度在 \(h \pm \delta\)」等

在编排器输出时强制使用 JSON 函数调用格式：

```json
{
  "name": "grasp_lift",
  "arguments": {
    "target_pose": [x, y, z, roll, pitch, yaw],
    "max_duration": 8.0
  }
}
```

运行时工具调用成功标记为 \(\mathbb{1}[\text{pose_residual} < \theta_{\text{pose}} \land \text{time} < T^{\max}_v]\)。

#### 10.1.2 末端位姿反射

对当前 skill chunk \(k\) 的最后一帧，使用正向运动学从本体关节状态 \(s_t\) 计算末端位姿 \(p_t = \text{FK}(s_t)\)。与目标位姿 \(g_k\) 比较：

$$
\Delta p_k = \| p_t - g_k \|_{SE(3)} = \sqrt{ \|\mathbf{p}_t - \mathbf{p}_g\|^2 + \lambda_{\text{rot}} \cdot \arccos^2(|\mathbf{R}_t \cdot \mathbf{R}_g^\top|) }
$$

若 \(\Delta p_k > \theta_k\)（任务自适应阈值），则触发反射事件 \(r_k = \text{true}\)，原因分类：
- ** overshoot**：位姿超前，加速减速平滑
- ** undershoot**：位姿滞后，重试或切换至相邻skill
- ** drift**：累计偏差超过阈值，请求编排器重规划

#### 10.1.3 并行技能假设管理

在运行时 \(t\)，为当前子任务 \(s\) 维持 \(K\) 个并行假设 \(H_{t}^{1:K}\)。每个假设独立观测、决策和执行：

- 假设 \(k\) 的状态：\((\pi_k, p_t^{(k)}, a_t^{(k)}, \text{cache}_k, \text{age}_k)\)
- 假设融合：\(p_t^{\text{fused}} = \text{softmax}_k(w_k \cdot p_t^{(k)})\)，权重 \(w_k \propto \exp(-\text{age}_k / \tau)\)
- Any-time 输出：在截止时间 \(B_t\) 前，输出置信度最高的假设的当前动作块；若无假设达标，输出「安全收尾」动作。

### 10.2 算法伪码：集成的 ENDURE + I1–I3

```text
输入：当前观测 obs_t, 当前子任务 s, K 并行假设, 技能函数词典 SkillFuncDict
状态：当前假设集 {H_t^k}_{k=1}^K, 每个假设的进度 p_t^{(k)}, pose残差 Δp^{(k)}

1. // Tool call 输出（I1）
   func_output = Encoder(obs_t, s) → JSON {name, arguments}
   校验：若 func_output.name ∉ SkillFuncDict → 置为 'noop'，返回上一动作块

2. // Pose-Reflect 校验（I2）
   forall k ∈ {1..K} 并行：
     p_k = FK(joint_state_from_obs(obs_t))
     Δp_k = SE3_dist(p_k, func_output.arguments.target_pose)
     if Δp_k > θ_{func_output.name}:
       reflection_k = true; reason_k = classify(Δp_k)
     else:
       reflection_k = false

3. // 假设更新与融合（I3）
   forall k:
     if reflection_k:
       // 当前假设失败，基于残差决定重试/切换
       if reason_k == "overshoot": age_k += 1; w_k *= 0.9
       elif reason_k == "undershoot": 
         if age_k < max_retries: 重试当前技能；else: 标记假设淘汰
       elif reason_k == "drift": 标记假设淘汰
     else:
       // 进度 critic 更新
       p_t^{(k)} = ProgressCritic(obs_t, s)
       age_k = 0; w_k = 1.0 (重置权重)

   w_k ← exp(-age_k/τ) / Σ_j exp(-age_j/τ)  // 融合权重

4. // Any-time 输出决策
   if Σ_k w_k · 𝟙[p_t^{(k)} ≥ η_s] > 0:
     // 至少有一个假设认为当前子任务完成
     选择置信度最高的已完成假设 k* → 输出生动作块 a_t = a_t^{k*}
   else:
     // 无假设完成，进入 deadline scheduler（ENDURE）
     计算 T_rem_hat = (1 - p_t^{fused})·μ_s + σ_s
     若 B_t < T_rem_hat + m_safe: finalize / 安全收尾
     否则: 继续当前 chunk

5. // 动作输出与安全门控
   输出 a_t；监测夹爪 stall / pose drift；若连续 m 帧 reflection 触发 → 请求编排器重规划
```

### 10.3 实验设计：I1–I3 原型验证矩阵

| 编号 | 组合 | 目的 | 指标 |
|---|---|---|---|
| I0 | B4 (D-SKILL+progress critic) | 基线 | 边界 F1、ECE、成功率、步骤分 |
| I1 | B4 + ToolCall-Skill 输出格式 | 验证函数契约可执行性 | 函数调用正确率、Pose 误差 |
| I2 | B4 + Pose-Reflect 校验 | 验证物理反射回路 | Pose残差 p95、反射触发后成功率恢复、额外延迟 |
| I3 | B4 + Concurrent-Skill (K=3) | 验证并行假设 any-time 保证 | P95 延迟、并行覆盖率、相对成功率提升 |
| I12 | I1 + I2 | 工具+反射联合 | 同上，检查契约是否降低反射误触发 |
| I13 | I1 + I3 | 工具+并行联合 | 同上，检查函数契约是否缩短 any-time 收尾 |
| I23 | I2 + I3 | 反射+并行联合 | 同上，检查 pose 校验是否提高并行假设质量 |
| I123 | I1 + I2 + I3 | 完整集成 | 目标：成功率 ≥ 基线 + 5pp，步骤分 + 5，P95 ≤ 1.2s |

> **验证路线图**：
> 1. 在公开 33k 演示的 5 任务原型（HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）上分别跑 I0–I123；
> 2. 量化每个指标的分布；通过 Go/No-Go 门禁（见下文）决定哪些进入旗舰 PACE-32；
> 3. 保留可复用的资产：SkillFuncDict、pose阈值库、并行假设管理器代码，供后续全量 32 任务评测使用。

### 10.4 Go/No-Go 门禁（针对 I1–I3）

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G5 | ToolCall-Skill 契约 | 函数调用正确率 ≥ 95%；5 任务上 Pose 误差 p95 < 解析度阈值（抓取 50mm，置位 30deg） | 回退到纯文本自然语言提示 |
| G6 | Pose-Reflect 校验 | Pose残差 p95 < 任务自适应阈值；反射触发后任务成功率不低于 80% 的情况下保持；额外延迟 < 20ms/步 | 移除 pose 校验，仅依赖策略提示 |
| G7 | Concurrent-Skill any-time | 8路并发 4h 压测中 P95 ≤ 1.2s；任务覆盖率（至少 1 个假设在截止前完成） ≥ 70%；相对 B4 成功率提升 ≥ 2pp | K 缩减至 2，或回退到单假设线性调度 |

> **合规提醒**：三者均在单通才底座下实现，不额外训练 7B/32B 底座；ToolCall 仅通过提示工程强制函数格式；Pose-Reflect 使用已有正向运动学库（Unitree IK 已开源）；Concurrent-Skill 通过状态机复用相同观测，不增加推理轮次。

> **资产产出**：
> - `SkillFuncDict.json`：跨 32 任务的技能函数契约词典
> - `pose_thresholds.json`：任务自适应的 SE(3) 距离阈值
> - `concurrent_hypothesis_manager.py`：并行假设状态机实现
> - `integrated_endure_pseudo.py`：伪码中的集成 ENDURE + I1–I3 实现
> - `i123_experiment_matrix.md`：实验设计与门禁报告