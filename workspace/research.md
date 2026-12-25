<!-- IDEA:START -->
# 灵感循环 · UniBot 赛道 · 第 1 轮（灵感词：场景驱动创新 / 对比实验 / 指令泛化）

> 检索日期：2026-12-25。本轮起研究纲领整体切换：由前 21 轮的「四足移动放置竞技场」（IS²-CGSE-PA → AMDA-RCF-PA，编号 1-589 已封存）转向 **宇树科技 UniBot 世界挑战赛**（Unitree G1 人形机器人 · 32 项真机桌面任务 · 通才模型赛道）。想法区与产物区自本轮起整体覆盖、重新编号。

## 0. 先核实再研究：本轮检索建立的事实基线

| # | 事实 | 来源（检索日期均为 2026-12-25） |
|---|---|---|
| F1 | 赛事为宇树官方「物理 AI UniBot 世界挑战赛」，2026-07-10 官宣；统一平台 Unitree G1；只设通才模型赛道：单一模型完成全部 32 任务，禁止按任务单独调优后组合；模型类型不限（VLA / World Model 均可） | 官网 unibot.unitree.com；参赛手册 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；官宣报道 https://news.qq.com/rain/a/20260710A09S2Q00 |
| F2 | 每任务 10 次独立运行 = 5 类泛化 × 各 2 次；五类泛化为：位置变化（物体随机摆放 ⭐⭐）、干扰物存在（桌面加无关物品 ⭐⭐⭐）、桌面背景差异（不同颜色/材质 ⭐⭐⭐）、未见物品（训练集未出现 ⭐⭐⭐⭐）、人为干扰（有人推/拍/挡 ⭐⭐⭐⭐⭐） | 参赛手册 §2.1（经 r.jina.ai 代理抓取正文至 2.1 节）；五类难度表 https://post.smzdm.com/p/aom7nmp7/ |
| F3 | 排行榜主排序 = 32 任务总平均成功率，次排序 = 总平均步骤分，再同则提交时间早者靠前；另有**不计分**的单任务测试通道（可作免费真机探针） | 参赛手册 §1.2 |
| F4 | 数据集：32 个任务数据集（每个约 1k episodes，合计 32000 演示样本 / 169 小时；第三方口径 33,276 episodes，轻微出入）；LeRobot v3.0 格式，30fps，4 相机（头部双目左右 + 双腕）AV1 640×480；Dex1 平行夹爪（开度 5.5→0.0，开→合）；状态含 lower_body[15]（双腿+腰 yaw/roll/pitch）、waist[3]、EE 位姿等；动作含 arm[7]×2、gripper[1]×2、pivot[7]（vx,vy,angle_z,…,height）、waist_action_joint[3] | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；单卡片样例 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ；https://unibot.unitree.com/challenges.html |
| F5 | 提交契约：模型以「observation→action」WebSocket+msgpack 服务接入，选手自部署、平台远程调用；`metadata` 声明 `control_space`（joint/ee 互斥）、`obs_delta_indices`（**键决定传哪些观测** + 值为帧偏移时序堆叠）、`image_resize`、`action_chunk_size`；观测目录仅 4 路 RGB + 双臂关节[7] + EE 位姿[6]×2 + 夹爪[1]×2 + lower_body[15] + 语言指令（每集一条字符串，无时间轴）；共享动作含 `action.pivot[7]`（腰/底盘/高度） | GitHub 提交模板 https://github.com/unitreerobotics/unibot_submission （README §1-§3） |
| F6 | 评测时 N 台机器人随机顺序运行，选手须开放 8765 起的 N 个连续端口：可 N 份模型拷贝，或多端口共享一个推理后端（须处理并发与**状态隔离**）；§6 明确：**每步响应延迟及其波动、动作统计规律会被记录**，并可能与成绩一同公示（可信度评估） | 同上 README §4-§6 |
| F7 | 官方同步开源基线 UnifoLM-VLA-0（Qwen2.5-VL-7B 架构，空间语义增强 + 动力学预测）；HF 另有 UnifoLM-VLA-Base / VLA-Libero / VLM-Base(8B) | https://post.smzdm.com/p/aom7nmp7/ ；https://huggingface.co/collections/unitreerobotics/unifolm-vla-0 |
| F8 | **官方排行榜与运行记录页截至 2026-12-25 均显示「即将发布 Coming Soon」**；首批评测结果原预计 2026Q3 公示（已逾期） | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html ；smzdm 报道 |

**事实核查的三点诚实声明**：
1. 用户先验「榜首成功率不到 30%」**暂无法从官方渠道验证**（榜单未公开）。本轮按工作假设处理：真机五类泛化评测远未饱和。旁证：另一套 G1 真机基准（非 UniBot）上 SOTA 的 LingBot-VA 平均 66.7%、单任务最低 50 分（https://www.sota2.com/research/sota/robot-manipulation-on-unitree-g1-real-world ）。若日后榜单公布且榜首已 >50%，本轮系统层创新的边际价值需要重估。
2. 「DAPTO 2 任务集」的说法仅见于第三方转述（zhizaozx.cn），官方页面未确认，不采信。
3. 参赛手册正文只抓到 §2.1（飞书页面懒加载），得分点定义、控制频率、是否允许策略服务内部挂载检测/检索子模块等细节待下轮补全（可从 GitHub 提交模板与官方 Discord 求证）。

## 1. 三个灵感词到得分函数的映射

把比赛抽象成一个得分函数：每次提交 = 32 任务 × 10 次运行，主指标是**总平均成功率**，次指标是**总平均步骤分**（每任务得分点满分 100）。三个灵感词恰好对应得分函数的三个杠杆：

- **场景驱动创新** → 评测矩阵本身就是场景驱动的：五类泛化的难度有公开排序，且每类占每次提交 20% 的运行（各 2/10）。通才 VLA 的失败**不是均匀分布的**，而是集中在尾部三类（未见物品、人为干扰，可能加上干扰物）。把「场景类型」从隐式协变量提升为**显式条件变量**——训练时按场景分层增强、推理时按场景类型路由适配——是把平均成功率往上抬的最短路径。这就是「场景驱动创新」的操作化定义。
- **对比实验** → 双关。方法论上：真机评测预算极贵（一次完整提交 = 320 次真机运行），本地没有归因体系就是盲飞；每个创新点必须经过小规模、成对、预注册的 A/B 才准进主线。技术上：干扰物/背景不变性天然适合对比学习目标——同任务同指令在不同干扰/背景下的片段拉近、跨任务推远——正好吃掉 F4 里 169 小时无标注视频的表示红利。
- **指令泛化** → F5 的契约里 `observation.language` 是每集一条自由文本指令（官方示例 "move the block to the target position."）。官方示例措辞规整，但评测实际措辞未公开；措辞改写是**零硬件成本的隐形泛化维度**。指令规范化器 + 改写增强是全方案里性价比最高的单点。

## 2. 核心判断：瓶颈更可能在「场景尾部 + 接口工程」，而非底座容量

五条可检验的判断（下轮用榜单与单任务通道数据校准）：

1. **尾部场景占 40% 运行**：未见物品（2/10）+ 人为干扰（2/10）合计每次提交 40% 的运行量。纯微调 VLA 对这两类没有机制性解法（没见过的物体外观、没见过的扰动动力学），是平均成功率最大的失分池。
2. **人为干扰是纯 VLA 范式的结构盲区**：被推/拍/挡后的正确行为（停、稳、重新观察、重新接近）是短时序控制问题，而 action chunk 一旦下发就会整段执行（README §3：返回 T_a 步按序执行完才再次调用 `get_action`）——**chunk 越长，对干扰的反应越迟钝**。用一个本体感知触发的恢复层在 chunk 边界接管，比把干扰数据烘进模型便宜且可控。
3. **步骤分给系统层留了生存空间**：每任务 100 分的得分点分解意味着「不完全成功也有分」。一个知道当前任务得分点清单的执行器（步骤进度估计 + 卡死检测 + 保分策略）能把「差一点」的 episode 变成分数，而这是排行榜并列时的决胜项。
4. **接口工程被写进了可信度评估**：F6 的 §6 说明延迟稳定性与动作统计规律参与成绩可信度。多数队伍会按 README 的「方式一」部署 N 份模型拷贝——7B 级 VLA × N 份的显存与延迟波动会很糟糕。共享后端 + 连续批处理 + chunk 预取是确定性收益。
5. **指令措辞是免费的泛化维度**：指令规范化器（检索式映射到 32 任务模板 + 步骤清单）同时服务指令泛化与步骤分意识，两周一能做完。

## 3. 本轮提出：SGC-Stack（Scenario-routed, Grounded, Instruction-canonicalized Competition Stack）

一个**围绕任意基础 VLA 的比赛外壳**（不是从零造模型），五个组件自下而上：

1. **底座**：UnifoLM-VLA-0（或 pi0 类流匹配 VLA）在 32k episodes 上微调，配场景分层增强数据（见产物 A8）；
2. **IC 指令规范化器**：句子嵌入 + 改写对比训练，把自由文本指令映射到 (task_id, goal_params, scoring_steps)，低置信时 fail-open 直传原串（A5）；
3. **STR 场景类型路由器**：reset 后若干帧判断五类场景（+干净基线），路由到轻量适配器：干扰物→开放词汇重定位与注意力掩码；背景→靠训练增强覆盖；未见物品→形状先验 + 抓取配置检索；位置变化→目标区域先验 + 腰部/高度（pivot）适配（A6）；
4. **HIRL 人为干扰恢复层**：本体感知残差（EE 位姿预测残差、lower_body/腰部异常、夹爪打滑）触发「停→重观察→重接近/重抓」状态机，在 chunk 边界接管动作输出（A7）；
5. **SGE 步骤分感知执行器**：维护当前任务的得分点清单与步骤进度估计，卡死时重试/重观察，尽力把部分完成转化为步骤分（并入 A6/A7 的主循环）。

与「直接微调 UnifoLM-VLA-0」的公开常规做法相比，SGC-Stack 的差异点在于：**把五类泛化从「希望数据覆盖」改为「机制性处理」**，且全部组件都包在同一个 PolicyService 内（满足 F1 的「单一模型服务」约束；是否允许服务内子模块需与组委会确认，见 §5 风险 5）。

## 4. 归因先验（待对比实验证伪）

工作假设：若榜首平均成功率 <30%，失分分布大致为——未见物品场景 ~15-20pp、人为干扰场景 ~10-15pp、干扰物/背景 ~5-10pp、其余为精度插入类任务（Plug*/Unlock/Syringe）的视觉伺服不足。验证手段：单任务测试通道（不计分、免费）按场景类型分层跑失败分类学（失败 × 场景 × 任务 × 得分点），产物 A9 的预注册 A/B 矩阵逐项检验每个组件的边际贡献。

## 5. 已知风险（诚实声明）

1. 榜单未公开，「<30%」先验与头部方案做法均为推断，可能系统性误判竞争格局；
2. STR 若误分类场景会引入新故障源，所有路由必须 fail-open（低置信 → 默认路径）；
3. HIRL 与 VLA chunk 输出的边界切换可能引起动作抖动，需在 chunk 边界做速度连续性约束；
4. 本地若无真机，对比实验退化为「离线评测 + 单任务通道」，样本量小、统计功效低，结论外推风险高；
5. 「同一模型」的规则边界未确认：若组委会只允许端到端单网络、禁止服务内挂载检测/检索模块，IC/STR/HIRL 需要改为蒸馏进底座或撤下——这是整个方案最大的规则风险，必须在正式提交前书面确认；
6. action chunk 大小与反应性存在硬张力（chunk 期间无法干预），HIRL 的实际增益受 chunk 策略制约。

## 6. 本轮最大风险（一句话）

**本轮最大风险（一句话）**：组委会对「单一模型」的解释若禁止策略服务内部的场景路由/指令检索/恢复子模块，SGC-Stack 的系统层创新将被迫蒸馏进底座或整体失效，而在此之前所有本地 A/B 结论都可能建立在不被规则承认的架构上。

## 7. 本轮最值得押注的创新点（一句话）

**人为干扰恢复层 HIRL（创新点 P2）**：它针对难度最高的五类场景（⭐⭐⭐⭐⭐）且固定占每次提交 20% 的运行量，纯 VLA 在此结构性失灵，而本体感知触发的恢复状态机与底座解耦、不依赖重训、可用不计分的单任务通道低成本验证——是当前「确定性 × 回报」乘积最大的单点。
<!-- IDEA:END -->
<!-- ARTIFACT:START -->
## A1. 赛事情报卡（Verified Facts · 检索 2026-12-25）

```text
赛事      宇树科技 UniBot 世界挑战赛（物理 AI UniBot World Challenge）
平台      Unitree G1 人形机器人 + Dex1 平行夹爪（开度 5.5→0.0，开→合）
赛道      仅通才模型赛道：单一模型 × 全部 32 任务；禁止按任务单独调优后组合
评测      每任务 10 次运行 = 5 类泛化 × 各 2 次
          ① 位置变化（物体随机摆放，⭐⭐）
          ② 干扰物存在（桌面加无关物品，⭐⭐⭐）
          ③ 桌面背景差异（不同颜色/材质，⭐⭐⭐）
          ④ 未见物品（训练集未出现，⭐⭐⭐⭐）
          ⑤ 人为干扰（有人推/拍/挡，⭐⭐⭐⭐⭐）
排序      总平均成功率 → 总平均步骤分 → 提交时间早者
数据      32 数据集 × ~1k episodes ≈ 32k episodes / 169h；LeRobot v3.0；30fps；
          4 相机（头双目左右 + 双腕）AV1 640×480
接入      选手自部署 PolicyService（WebSocket+msgpack），平台远程调用；
          N 台机器人 → 8765 起连续 N 端口；延迟与波动被记录并影响可信度
基线      UnifoLM-VLA-0（Qwen2.5-VL-7B 架构）官方开源
榜单      官方排行榜/运行记录 2026-12-25 仍显示「即将发布 Coming Soon」
```

来源：参赛手册 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ｜官网 https://unibot.unitree.com/challenges.html ｜提交模板 https://github.com/unitreerobotics/unibot_submission ｜数据集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ｜难度表 https://post.smzdm.com/p/aom7nmp7/ ｜官宣 https://news.qq.com/rain/a/20260710A09S2Q00 ｜榜单 https://unibot.unitree.com/leaderboard.html

## A2. 32 任务清单（HF collection 逐一核对）与结构分组

```text
插拔/连接（精度插入，视觉伺服关键）  PlugCharger, PlugInEthernet, DisconnectEthernet,
                                    Unlock, ZipUp
排列/堆叠                          ArrangePlates, ArrangeTestTubes, ColorArrangement,
                                    StackBowls, PaperCupStacking, SpellRobot
收纳/悬挂                          OrganizeBookshelf, OrganizePencilCase, OrganizeStationery,
                                    OrganizeTools, StoreCups, StoreEarphones, StorePaddle,
                                    ToolboxStorage, HangCup
分拣/收集                          FruitCollection, FruitSorting, ConveyorSorting,
                                    PickOutBatteries
打包/装箱                          PackDoll, PackBag, PackPhone
精细/柔性体                        FoldTowel, SyringeWaterTransfer, PourOutMedicine,
                                    RemovePinnedNote, PlacePhotoFrame
```

结构洞察：精度插入类（5 项）对腕相机闭环伺服的依赖远高于其他组；柔性体与液体转移（FoldTowel / Syringe / Pour）大概率是全局失分重灾区；Dex1 是平行夹爪，「双手协调」= 双臂协同而非灵巧指——抓取位姿检索比手指内建模更有杠杆。

## A3. 评测契约关键约束（来自提交模板 README，逐条可执行）

```text
obs 选择     obs_delta_indices 的键决定传哪些观测（不声明不传输）→ 只声明最小集；
             值为帧偏移（≤0，严格递增）→ 廉价时序堆叠，如 wrist 相机 [-3,-2,-1,0]
obs 目录     4 路 RGB 480×640（无深度！）+ left/right_arm[7] + ee_pose[6]×2
             + gripper[1]×2 + lower_body[15]（双腿+腰）+ language（每集一条 str）
动作         共享：left/right_gripper[1]、pivot[7]（vx,vy,angle_z,…,height）
             joint 模式：left/right_arm[7]；ee 模式：left/right_ee_pose[6]；二者互斥
chunk        action_chunk_size = T_a ≥ 1；返回的 T_a 步按序执行完才再次调用
             → chunk 期间策略无法干预（HIRL 反应性上界 = chunk 长度）
部署         N 端口 8765..8765+N-1；方式一 N 份模型拷贝（稳但贵）/ 方式二共享后端
             （须并发 + 每端口状态隔离）
可信度       §6：逐步延迟及其波动、动作统计规律被记录，可能与成绩一同公示
```

## A4. SGC-Stack 总体架构与主循环伪代码

```python
class SGCStackPolicy:
    """提交入口：实现 unibot_submission 的 metadata / reset / get_action 契约。
    IC=指令规范化器, STR=场景类型路由器, HIRL=人为干扰恢复层, SGE=步骤分感知执行器。
    全部子模块包在同一个 PolicyService 内，对外仍是『单一模型服务』。"""

    def __init__(self):
        self.vla = load_vla("UnifoLM-VLA-0-finetuned")   # 底座：流匹配/自回归 VLA
        self.ic = InstructionCanonicalizer()             # A5
        self.str = ScenarioTypeRouter()                  # A6
        self.hirl = HumanInterferenceRecovery()          # A7
        self.sge = StepScoreGuide(self.ic.step_checklists)
        self.cfg = dict(control_space="joint",          # joint vs ee 由 A9 对照实验定
                        obs_delta_indices={
                            "observation.language": [0],
                            "observation.images.cam_left_high":  [-2, 0],
                            "observation.images.cam_right_high": [-2, 0],
                            "observation.images.cam_left_wrist": [-3, -2, -1, 0],
                            "observation.images.cam_right_wrist": [-3, -2, -1, 0],
                            "observation.state.left_ee_pose_gripper_base": [-3, 0],
                            "observation.state.right_ee_pose_gripper_base": [-3, 0],
                            "observation.state.left_gripper":  [0],
                            "observation.state.right_gripper": [0],
                            "observation.state.lower_body":    [-3, 0]},
                        image_resize={"observation.images.cam_left_high":  [224, 224],
                                      "observation.images.cam_right_high": [224, 224],
                                      "observation.images.cam_left_wrist":  [224, 224],
                                      "observation.images.cam_right_wrist": [224, 224]},
                        action_chunk_size=4,            # 小 chunk：给 HIRL 反应性
                        token=os.environ["UNIBOT_SUBMISSION_TOKEN"])

    def reset(self):
        self.hirl.reset(); self.sge.reset(); self.buf.clear()
        self.canon = self.ic.canonicalize(self.last_language)   # (task_id, goal, steps)
        self.scene = self.str.classify(self.buf.first_k_frames)  # 5+1 类，fail-open

    def get_action(self, obs):
        if self.hirl.triggered(obs):                    # 本体感知残差触发（A7）
            return self.hirl.recover(obs, self.cfg)     # 停→重观察→重接近，chunk 边界接管
        chunk = self.vla.act(obs, cond=(self.canon, self.scene))
        chunk = self.str.adapt(self.scene, chunk, obs)  # 干扰物掩码/伺服辅助/pivot 微调
        self.sge.update(self.canon, obs, chunk)          # 步骤进度 + 卡死检测
        if self.sge.stuck():                             # 卡死→换抓取位姿/重观察建议
            chunk = self.sge.recovery_chunk(obs)
        return postprocess(chunk, self.cfg)              # token、dtype、shape 校验
```

## A5. 指令规范化器 IC（指令泛化主承载）

```python
class InstructionCanonicalizer:
    """离线：LLM 为 32 个任务模板各生成 ~200 条英文改写（评测指令大概率为英文，
    见 README 示例 'move the block to the target position.'），
    构建 (paraphrase -> task_id, goal_params, scoring_steps) 库；
    训练：InfoNCE 对比目标——同任务改写互为正对、跨任务为负对，
    编码器用 Qwen2.5-VL 文本塔（与底座共享词表，免加载第二个大模型）；
    在线：embed(obs.language) → 最近邻检索 + 阈值；
    低置信 → fail-open：直接把原串喂给 VLA，不做任何改写。"""

    def canonicalize(self, language: str) -> Canon:
        z = self.text_tower.encode(language)
        task_id, sim = self.index.search(z, k=1)
        if sim < self.tau_ic:                        # 未见措辞：fail-open
            return Canon(raw=language, task_id=None, goal=None, steps=None)
        return Canon(raw=language, task_id=task_id,
                     goal=self.goals[task_id],       # 目标区域/数量等参数
                     steps=self.step_checklists[task_id])  # 100 分得分点清单
```

价值链：指令泛化（措辞鲁棒）+ 步骤分意识（SGE 的输入）+ 日志归因（按任务 ID 统计失败）。三收益一个模块，成本两周、无需真机。

## A6. 场景类型路由器 STR（场景驱动创新主承载）

```python
class ScenarioTypeRouter:
    """reset 后 K 帧头相机图像 → {clean, pos_jitter, distractor, background,
    unseen_object, human} 六分类；置信度 < τ_scene → 一律按 clean 处理（fail-open）。
    适配器只做轻量修饰，不改底座权重：
      distractor:  GroundingDINO+SAM2 找非任务物体 → 对 VLA 注意力区域打掩码
      unseen_obj:  开放词汇检测 + 形状先验（盒/柱/片）→ 夹爪开度与抓取位姿检索
      pos_jitter:  目标区域先验失效 → 提高腕相机伺服权重 + pivot 高度/俯仰微调
      background:  无运行时操作（靠 A8 训练增强覆盖）
      human:       交由 HIRL 运行时处理（此类在 reset 时无法从画面判定）"""
```

训练该分类器无需真机标签：按 A8 的增强流水线反向生成「场景类型已知」的合成帧即可，一天出 v0。

## A7. 人为干扰恢复层 HIRL（本轮押注点）

```python
class HumanInterferenceRecovery:
    """触发（任一超阈即 SUSPECT）：
      r_ee   = ||ee_pose_obs - ee_pose_pred(chunk 内推演)||   > τ_ee
      r_waist= ||lower_body[-1] - lower_body[-2] 预测||        > τ_waist
      slip   = |gripper_cmd - gripper_obs| 持续 > τ_slip（夹爪打滑/被拔物）
    状态机（全部在 chunk 边界生效，配合 action_chunk_size=4）：
      NORMAL → SUSPECT(冻结 1 chunk，只返回维持当前位姿的 chunk)
             → RECOVER(停 200ms → 头相机重观察 → 重新接近/重抓当前步骤)
             → 恢复失败 ≥2 次 → CONSERVE(放慢速度保住剩余得分点，不追求满分)
    约束：RECOVER 动作与被中断 chunk 在速度空间做连续性混合，防抖动。"""
```

依据：每任务 10 次运行中人为干扰占 2 次（20%）；被推/拍/挡后的「停-稳-重试」是短时序控制问题，VLA 微调覆盖它的数据效率极低，而本体感知残差检测不需要看懂「谁在推」。

## A8. 场景分层增强流水线（数据维度的场景驱动创新）

```python
AUG_PER_TYPE = {
  "pos_jitter":  目标/起始位姿程序化重采样（对 6-DoF 位姿标签同步变换），
  "distractor":  分割出桌面空区 → 合成贴放 DINOv2 特征检索的无关物体渲染图，
  "background":  桌面分割 + 颜色/材质迁移（LaMa 修补 + 纹理重着色），
  "unseen_obj":  目标物体分割 → 换贴 3D 资产/真实扫描物渲染（配 Dex1 可抓尺寸过滤），
  "instruction": LLM 改写指令替换原语言字段（与 A5 共用改写库），
  "human":       不做合成（动力学不真）→ 依赖 HIRL + 未来真机回收数据 }
配比：原始 : 增强 = 1 : 3，按五类分层采样；每类场景在 batch 内显式标注
（同时喂给 STR 分类器做监督）。
```

## A9. 对比实验协议（预注册 A/B 矩阵）

```python
ABLATION_MATRIX = [          # 每次只开一个开关；主线 = 上一轮获胜配置 + 新开关
  "B0 底座微调 only（UnifoLM-VLA-0 + 32k 原始数据）",
  "B1 = B0 + A8 场景分层增强",
  "B2 = B1 + IC 指令规范化",
  "B3 = B2 + STR 场景路由",
  "B4 = B3 + HIRL 恢复层",
  "B5 = B4 + SGE 步骤分执行器 + chunk=4 vs 8 vs 16",
  "B6 = B* control_space: joint vs ee（互斥，需两次部署）"]

协议：优先用不计分的【单任务测试通道】做真机探针；每配置 × 每任务 5 次
（每泛化类型 1 次）× 4 个代表任务（PlugCharger/FoldTowel/FruitSorting/HangCup）；
成对设计：同一场景配置下 A/B 交替运行；统计：McNemar 检验 + bootstrap 95% CI。
通过准则：平均成功率 ≥ +2pp 且 CI 不含 0，且任何单任务下降 < 5pp；
不达标 → 该开关只进「可选项」，不进主线。
本地配套：LeRobot 回放 + 离线动作误差评测（A8 增强集作验证集）做零真机初筛。
```

## A10. 创新点清单 v0.1（第 1 轮建立；后续轮次深化/修剪）

```text
P1 场景类型路由器 STR（A6）
   动机   五类泛化占 100% 评测运行，尾部三类是主要失分池
   差异   常规做法指望数据覆盖；本方案显式分类场景并条件化推理
   可行性 高：分类器可用合成数据训练；适配器均为轻量模块
   资源   1×A100（GroundingDINO+SAM2 推理）+ 合成流水线（A8）
   步骤   合成帧训练分类器 → 离线评测 → 单任务通道验证 → 接入主线
   风险   误分类引入新故障；必须 fail-open 且 τ_scene 偏保守
P2 人为干扰恢复层 HIRL（A7）【本轮押注】
   动机   ⭐⭐⭐⭐⭐ 场景固定占 20% 运行；纯 VLA 结构性失灵
   差异   不重训模型，本体感知残差触发，chunk 边界接管
   可行性 高：只用契约内观测（lower_body/ee/gripper）；不依赖额外传感
   资源   几乎为零（规则引擎 + 少量真机标定阈值）
   步骤   阈值标定（自推/自碰数据）→ 单任务通道 A/B → 全任务接入
   风险   chunk 期间不可干预（反应性上界）；恢复动作本身可能触发新异常
P3 指令规范化器 IC（A5）
   动机   指令措辞是零成本隐形泛化维度；同时供 SGE 得分点清单
   差异   检索式 + fail-open，而非指望 VLA 语言塔泛化
   可行性 极高：纯文本侧，两周可交付
   资源   1×GPU 推理 + LLM 改写 API 费用
   步骤   改写库 → 对比训练 → 阈值标定 → 接入
   风险   评测指令风格未知；fail-open 保底使其下限风险≈0
P4 场景分层增强流水线（A8）
   动机   32k episodes 全部为「干净」演示，尾部场景零覆盖
   差异   按官方五类泛化显式配比，而非盲目增强
   可行性 中高：位姿重采样/贴图/修补均为成熟技术；human 类除外
   资源   4×A100 数天 + 3D 资产库
   步骤   流水线 → LeRobot 格式回写 → B1 对照实验
   风险   合成-真实差距（尤其 distractor 贴图）；需离线初筛验证有效
P5 对比实验归因闭环（A9）
   动机   真机预算极贵（完整提交=320 次运行），无归因即盲飞
   差异   预注册 A/B + 成对统计 + 单任务通道当免费探针
   可行性 高：协议本身零训练成本
   资源   单任务通道额度（未知，需申请确认）+ 4 代表任务
   步骤   先跑 B0 基线建失败分类学 → 逐开关加压
   风险   样本量小统计功效低；结论外推到全 32 任务有偏差
P6 干扰/背景不变对比预训练（对比学习读法）
   动机   169h 视频的表示红利未被利用；尾部场景需要不变特征
   差异   同任务同指令跨场景正对，而非通用视频对比
   可行性 中：需要从 LeRobot 视频流构建配对，工程量中等
   资源   8×A100 数天（或 LoRA 于底座视觉塔）
   步骤   配对挖掘 → InfoNCE 预训练 → 底座微调对比
   风险   与指令对比（P3）收益重叠；优先级排在 P1-P5 之后
P7 多机共享推理服务与延迟稳定工程（README §4-§6）
   动机   N 端口 × 7B VLA 拷贝成本高；延迟波动影响可信度评分
   差异   共享后端 + 连续批处理 + chunk 预取 + 每端口状态隔离
   可行性 高：纯系统工程，契约文档已给全部约束
   资源   1-2×A100/H100 推理机 × N 端口复用
   步骤   msgpack 服务压测 → 批处理调度 → N=3 演练 → 延迟分布达标
   风险   并发下尾部延迟毛刺；需预留降级（端口独占拷贝）预案
```

## A11. 90 天路线图与资源预算

```text
D1-14   复现基线 B0：UnifoLM-VLA-0 套 submission 模板跑通 run_server/run_client；
        ACT/Diffusion-Policy 小模型对照（本地 LeRobot 训练）；确认规则边界（§风险5）
D15-30  A8 增强流水线 v1 + IC v1 → B1/B2 对照（离线初筛 + 单任务通道）
D31-45  HIRL v1 阈值标定与 A/B（押注点，优先真机额度）
D46-60  STR 接入 + SGE + chunk/joint-ee 对照（B3-B6）；失败分类学 v1 报告
D61-90  全量提交调优：P7 共享服务 N=3 演练、延迟分布达标、
        第一次正式通才赛道提交 → 等榜单首批公示后校准全部先验
预算    训练 8×A100×~2 周（含消融）+ 推理机 1×H100（或 2×A100）
        + 单任务测试通道额度（免费但需预约）+ 0-1 台真机（可选）
```

## A12. 本轮最大风险（一句话）

**组委会对「单一模型」的规则边界未确认**——若禁止策略服务内部的场景路由/指令检索/恢复子模块，P1/P3/P5 的架构形态需要重估；此问题必须在第一次正式提交前经官方渠道书面确认，否则后续所有迭代都可能建立在不被规则承认的结构上。

## A13. 来源清单（全部检索于 2026-12-25）

```text
[1] 官网首页/挑战赛/榜单/运行记录  https://unibot.unitree.com(/challenges.html,/leaderboard.html,/runs.html)
[2] 参赛手册（飞书，正文抓取至 §2.1）  https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
[3] 提交模板（接口/观测/动作/部署/可信度）  https://github.com/unitreerobotics/unibot_submission
[4] 数据集合集与任务清单（32 项）  https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
[5] 单数据集卡片（LeRobot v3/Dex1/pivot 等）  https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
[6] 五类泛化难度表/UnifoLM-VLA-0/Q3 公示预期  https://post.smzdm.com/p/aom7nmp7/
[7] 官宣报道（2026-07-10）  https://news.qq.com/rain/a/20260710A09S2Q00
[8] 第三方 G1 真机基准（参考，非 UniBot）  https://www.sota2.com/research/sota/robot-manipulation-on-unitree-g1-real-world
[9] UnifoLM-VLA-0 模型合集  https://huggingface.co/collections/unitreerobotics/unifolm-vla-0
```
<!-- ARTIFACT:END -->
