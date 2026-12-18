<!-- IDEA:START -->
# 想法区 · C1（灵感词：模仿学习 / 扩散策略 / 视觉编码器）

> 灵感驱动研究循环 · UniBot 参赛创新点研究 · 第 1 轮（2026-12-18）· 模拟人类研究者思考过程

**直觉驱动**：UniBot-V1（宇树 UniBot 世界挑战赛，unibot.unitree.com）是「通才模型 + 真机泛化评测」的赛制：单模型完成 32 项真机桌面任务（抓取/放置/双手协调），按平均成功率与步骤分排名，测试含 5 类泛化扰动（位置/干扰物/背景/未见物品/人为干扰）。榜首成功率据称不足 30%（待验证，见来源 S9）。核心判断：**这不是「单任务刷分赛」，而是「短板赛 + 延迟赛 + 泛化赛」三合一**——平均分被尾部任务拖垮、每步网络往返延迟与方差被官方记录（README §6）用于可信度评估、5 类扰动专打 BC 过拟合的软肋。三个灵感词（模仿学习、扩散策略、视觉编码器）恰好构成参赛方案的「数据范式 × 动作头 × 表征层」三层栈。

## 一、赛事硬约束（先核实，再创新）

| # | 约束 | 来源 |
|---|---|---|
| A1 | 32 真机桌面任务，单模型，平均成功率 + 步骤分综合排名 | S1, S2 |
| A2 | 32000 演示样本 / 169 小时；32 个 HF 数据集每任务 ~1k episodes（0.97k–1.53k） | S2, S4 |
| A3 | 观测：4 相机（左上/右上高位 + 左/右腕，480×640 RGB）+ 双臂 7DoF + 双 EE 位姿(base 系) + 双夹爪 + 下身 15 维 + 语言指令；`obs_delta_indices` 自选 key 与历史叠帧；`image_resize` 可降分辨率 | S3 |
| A4 | 动作：joint（双臂 7+7）或 ee（双 EE pose 6+6）互斥单选；共享键含 `action.pivot[7]`（底盘/腰/高度）；`action_chunk_size` 自选 | S3 |
| A5 | 传输：WebSocket + msgpack，图像 JPEG q95 4:4:4 有损编码 | S3 |
| A6 | 部署：选手本地部署，评测系统远程接入；N 机器人 = N 连续端口（8765 起）并发，须处理并发与状态隔离 | S3 |
| A7 | 每步响应延迟及其方差被记录，可能随成绩一并展示（可信度评估） | S3 §6 |
| A8 | 数据：LeRobot v3.0 格式，AV1 480×640×3@30fps；Dex1 夹爪开度域 5.5–0.0；任务含柔性（FoldTowel）、流体（PourOutMedicine/SyringeWaterTransfer）、精密插入（PlugCharger/PlugInEthernet/ZipUp/Unlock）、动态（ConveyorSorting）、精细摆放（PlacePhotoFrame）等 | S5 |
| A9 | 榜单当前「即将发布」；规则手册（飞书）需 JS 渲染未能抓取全文 | S1, S8 |

**从约束推出的瓶颈假设**（榜首 <30% 的可能归因，待榜单公布后验证）：
1. 尾部任务（插入/柔性/流体）在纯 IL 下成功率近 0，拉垮 32 任务均值；
2. 5 类扰动测试分布 ∉ 演示分布：背景/未见物品靠视觉表征，位置/干扰物靠条件鲁棒性，人为干扰靠闭环反应速度；
3. chunk 开环执行（主流 VLA 默认 16–50 步）与「人为干扰」直接冲突；
4. 大模型每步 >200ms 的推理延迟拖慢步骤分并拉高延迟方差（可信度扣分）；
5. 训练数据（AV1 演示帧）与线上链路（JPEG q95 解码帧）的编码域分布差。

## 二、灵感词 → 创新方向映射

- **模仿学习**：创新空间不在「更大 BC」，而在 (a) 检索增强——把 32k 演示库当外存（C2）；(b) 失败尾部与任务难度重加权（C6）；(c) 本体感知免费历史帧的利用（C5）。
- **扩散策略**：扩散/流匹配头在真机上的死穴是去噪步数 × chunk 长度 = 开环时间。创新在 (a) 一致性蒸馏到 1–2 步（C3）；(b) 扰动检测触发的 chunk 内重规划门控（C3）；(c) 语言/检索条件注入方式（C2 联动）。
- **视觉编码器**：(a) 冻结 DINOv3 + 轻量动作头的解耦架构，直击「背景/未见物品」泛化轴且省显存延迟（C1）；(b) 编码域对齐增广 AV1↔JPEG（C7）；(c) 多相机（2 高位 + 2 腕）非对称融合（C5 联动）。

## 三、创新点清单（持续迭代 · 第 1 版 v1，广撒网待修剪）

> 每条含：动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险。优先级 P0 > P1 > P2。

### C1 · 冻结 DINOv3 表征 + 轻量流匹配动作头（P0）
- **动机**：32 任务单模型需要通用视觉表征；从零训编码器数据不足（每任务 ~1k episodes），fine-tune 7B VLA 延迟与显存双高（A7 约束）。DINOv3 frozen patch 特征在背景变化、未见物品语义上强（S6, S7），直击「背景」「未见物品」两个泛化轴。
- **差异**：主流参赛猜想是 fine-tune SmolVLA/OpenVLA/GR00T 或从头训 ACT+ResNet；本方案「冻结强编码器 + 100–300M 生成式头」在延迟（<80ms 可蒸馏到 <40ms）、显存（单 4090 可跑 N 实例或共享后端）、泛化（自监督表征抗分布漂移）三点同时占优。
- **可行性**：高。LeRobot 生态原生支持换 backbone；DINOv3 权重公开（S7）。
- **资源**：训练 4×A100 × 1–2 天（32000 episodes 一次全量）；推理 1×4090/A10 起。
- **步骤**：① DINOv3-B/S 冻结抽 4 路相机 patch 特征 → ② 特征级拼接 + 状态/语言 token 化 → ③ 流匹配头（类 π₀ 但 10× 小）→ ④ 32 任务全量训练。
- **风险**：任务关键细节（杯沿、按钮）可能被自监督特征抹平 → 缓解：LoRA 轻调最后 4 层或加高位相机特征蒸馏探针。

### C2 · 检索增强模仿（Retrieval-Augmented IL）（P0）
- **动机**：32 任务存在强家族结构（Organize*/Pack*/Store*/Arrange* 各 3–6 个）；测试的「未见物品/新位置」可通过检索最相似演示片段获得行为先验，等效把 32k 演示变成外存记忆，突破单模型参数容量的任务干扰限制。
- **差异**：榜单方案（推测）与开源 VLA 均为「一次训练、推理只看当前 obs」；本方案在训练与推理两侧都接入 FAISS 检索记忆库，语言+视觉联合 key。
- **可行性**：中高。检索开销 <5ms（FAISS IVF）；难点是训练检索空间——用 task_index 做 supervised contrastive 对齐。
- **资源**：复用 C1 编码器；FAISS 索引 ~2GB；无需额外数据。
- **步骤**：① 离线为全部演示帧建 DINOv3 特征库 → ② 训练对比检索头 → ③ 检索 top-k 片段的「后续动作统计量 + 任务嵌入」以 cross-attention 注入扩散头 → ④ 门控融合（检索置信度低时自动降权，防人为干扰下先验过时）。
- **风险**：干扰物测试中检索被干扰物特征带偏 → 缓解：检索 key 只用任务目标区 crop + 语言指令。

### C3 · 一致性蒸馏短 chunk + 扰动触发重规划门控（P0）
- **动机**：扩散/流匹配头 20 步去噪 + 50 步 chunk 在 30Hz 下开环 ~1.7s，「人为干扰」测试必败（A7 记录延迟）。蒸馏到 1–2 步后单次推理 <40ms，chunk 缩到 4–6 步实现「伪闭环」，同时压低延迟方差。
- **差异**：π₀/开源复现默认长 chunk 开环；一致性蒸馏（LCM 系）在机器人动作头上少有人系统性用于赛制延迟约束。
- **可行性**：高。teacher（20 步欧拉）伪标签 + 2 步调度蒸馏，训练成本为基线 ~1.3×。
- **资源**：同 C1 训练集群；推理时省 60% 显存带宽。
- **步骤**：① 训好 C1 teacher → ② 2 步调度（t=1.0→0.5→0.0）蒸馏 student → ③ 延迟预算推导定 chunk 长度（见产物区推导）→ ④ 门控：本体状态与 chunk 内预测偏差 > 阈值即废弃剩余 chunk 立即重推理。
- **风险**：蒸馏损精度（插入类任务敏感）→ 缓解：按任务分桶蒸馏损失加权；门控误触发拉高延迟方差 → 缓解：触发频率上限 + 滞回。

### C4 · 双速系统：事件驱动 VLM 慢脑 + 扩散快脑（P1）
- **动机**：「未见物品」「人为干扰」需要语义推理；但 VLM 每步在线不可行（A7）。
- **差异**：GR00T N1.5 双系统是每步常驻；本方案把 VLM 触发事件化——episode 开始时做一次任务分解/目标描述，运行中仅在「抓取失败/物体丢失」事件唤醒，摊销延迟近零。
- **可行性**：中。Qwen2.5-VL-3B 单卡可驻留；事件判据来自 C3 门控信号。
- **资源**：+1 张推理卡或与共享后端合并。
- **步骤**：① episode 开局 VLM 生成子目标描述/关键点提示 → ② 语言条件注入 C1 头 → ③ 事件触发时 VLM 重估。
- **风险**：VLM 错误分解误导快脑 → 缓解：VLM 输出仅作 soft 提示（FiLM 调制），可被门控关闭。

### C5 · 非对称观测工程：本体历史帧 + 多相机非对称融合（P0，纯增益）
- **动机**：A3 允许自选叠帧——本体（EE pose/关节/夹爪）叠 4–8 帧历史几乎零成本，可显式提供速度/接触信息；动态与插入任务受益最大。
- **差异**：主流配置图像 1 帧 + 状态 1 帧；本方案「图像 1 帧（省带宽）+ 状态 8 帧（免费时序）+ 腕相机 crop 高分辨率 + 高位相机降采样全局」。
- **可行性**：极高（metadata 一行 + dataloader 调整）。
- **资源**：≈0。
- **步骤**：obs_delta_indices = 状态 [-7,-5,-3,-1,0]、图像 [0]；消融验证。
- **风险**：几乎无；注意历史不足时官方用首帧 padding 的边界行为。

### C6 · 任务难度重加权 + 失败尾部合成微调（P1）
- **动机**：平均分被尾部任务支配；BC 对演示全场景均匀拟合，对难任务欠拟合。
- **差异**：纯 IL 均匀采样；本方案按「任务-场景难度先验」（插入/柔性/流体 × 泛化轴）上采样 + 演示轨迹扰动增广（初始状态 ±、抓取点 ± 构造近失败分布）。
- **可行性**：中。无真机反馈环（真机在主办方），失败分布只能靠数据增广与仿真（G1 桌面仿真域差大）。
- **资源**：增广管线 CPU 集群即可。
- **步骤**：① 难度分桶 → ② 轨迹级增广（时移/空间抖动/物体位姿重渲染）→ ③ loss 加权训练。
- **风险**：增广分布偏离真机物理 → 缓解：小幅扰动 + 混合比例退火。

### C7 · 编码域对齐增广（AV1↔JPEG）（P0，零成本高确定性）
- **动机**：训练数据是 AV1 帧（S5），线上观测是 JPEG q95 4:4:4 解码帧（S5, A5）；编码伪影差异对视觉编码器是系统性分布差，可能白丢 1–3 个点。
- **差异**：公开方案未见有人处理此 gap。
- **可行性**：极高：训练时对图像先 JPEG q95(4:4:4) 再进编码器（一行代码）；或预转换全数据集。
- **资源**：≈0。
- **步骤**：dataloader 加 `cv2.imencode('.jpg', frame, [IMWRITE_JPEG_QUALITY, 95])`。
- **风险**：≈0（增广只会更鲁棒）。

### C8 · 多机并发推理服务：连续批处理 + 状态隔离（P1）
- **动机**：A6 要求 N 端口并发且延迟稳定（A7 记录方差）；每端口独立副本浪费显存且无批处理收益。
- **差异**：常见做法是 N 份模型副本；本方案单后端 continuous batching（类 vLLM）+ 每端口独立 KV/隐藏状态池 + 优先级调度防单端口饥饿。
- **可行性**：高（工程）。
- **资源**：1 台多卡推理机。
- **步骤**：① 端口→会话管理器 → ② 批处理调度器（对齐到控制节拍）→ ③ 压测 p50/p95 与方差。
- **风险**：批处理抖动转化为延迟方差 → 缓解：节拍对齐 + 超时降级（上一 chunk 外推）。

### C9 · 语言条件任务家族 MoE（LoRA 路由）（P2）
- **动机**：32 任务异质（刚体抓放 vs 柔性 vs 插入）；单主干容量冲突。
- **差异**：不是 32 个 LoRA 独立模型（违单模型精神且路由易错），而是语言条件门控的 4–8 专家 LoRA 组（家族共享）。
- **可行性**：中。训练稳定性与路由正确性需验证。
- **资源**：与 C1 同集群。
- **风险**：路由错误导致灾难性错动作 → 缓解：路由熵正则 + 检索任务先验（与 C2 联动）作路由辅助。

### C10 · 指令/物品改写增广 + 未见物品开放词汇探针（P2）
- **动机**：测试指令措辞与物品可能与训练不同（泛化轴 4）。
- **差异**：常规不做语言侧增广；本方案指令改写（同义/详细化）+ 用 DINOv3 特征做「物品可交换性」评测探针（离线量化未见物品泛化能力，指导数据补采）。
- **可行性**：中。图像级换物（inpaint）会破坏接触几何，只用于探针不用于训练。
- **风险**：合成质量低误导判断 → 仅作诊断信号。

## 四、迭代计划（下一轮）

- **深化**：C1/C2/C3 的组合拳细化——蒸馏损失设计、检索注入的注意力结构、门控阈值学习；
- **修剪标准**：每条按「模拟评测增益（本地 stub 回放）× 工程成本」二维排序，删除增益 <1% 或成本 >2 天的项；
- **待验证**：榜单公布后（S9）核对瓶颈假设 1–5；确认规则手册（S8）中是否限制模型参数量/预训练权重来源；
- **下一轮灵感词接口预留**：若为「世界模型 / RL / 仿真」，C6 的失败尾部合成可升级为世界模型滚动微调。

## 五、来源（检索日期 2026-12-18）

- S1 官网首页/挑战赛页：https://unibot.unitree.com/ ，/challenges.html ——32 任务、32000 episodes、169h、5 类泛化场景（challenges 页「泛化场景」见任务描述，页面 JS 渲染部分经 webfetch 获取）
- S2 排行榜页：https://unibot.unitree.com/leaderboard.html ——「即将发布 Coming Soon」
- S3 提交模板 README（接口/传输/端口/延迟可信度）：https://github.com/unitreerobotics/unibot_submission （README.md / README.zh.md / policy/web_policy.py）
- S4 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ——32 数据集，每任务 ~1k episodes
- S5 任务数据卡示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ——LeRobot v3.0、AV1 480×640×3@30fps、Dex1 夹爪 5.5–0.0、状态/动作 schema
- S6 π₀：VLA 流匹配模型，arXiv:2410.24164（2024-10-31），https://arxiv.org/abs/2410.24164 ；开源 openpi：https://github.com/Physical-Intelligence/openpi ；LeRobot 集成（2025-02-04）：https://huggingface.co/blog/pi0
- S7 DINOv3：arXiv:2508.10104（2025-08-13），https://arxiv.org/abs/2508.10104 ；实现：https://github.com/facebookresearch/dinov3
- S8 比赛规则（中/英，飞书，JS 渲染未能抓取全文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 、https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- S9 「榜首成功率 <30%」：来自任务描述，公开渠道（官网/Bing 检索）未见榜单数据，标记为**待验证前提**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## C1. UniBot-V1 参赛创新点方案 v1 · 「快慢解耦的检索增强模仿学习栈」

> 产物区 · 第 1 轮（2026-12-18）· 覆盖上一研究线（HTRS/U59）· 所有外部事实来源与检索日期见想法区第五节（S1–S9）

### 0. 方案总览（五层栈）

```
┌─ 服务层 L5：N 端口并发网关 + 连续批处理 + 延迟稳定化        (C8, P1)
├─ 执行层 L4：短 chunk 伪闭环 + 扰动触发重规划门控             (C3, P0)
├─ 策略层 L3：流匹配扩散头（一致性蒸馏 1–2 步）+ 检索条件注入  (C3+C2, P0)
├─ 表征层 L2：冻结 DINOv3 + 非对称观测（本体历史/多相机融合）  (C1+C5, P0)
└─ 数据层   L1：编码域对齐 JPEG(q95) 增广 + 难度重加权 + 指令增广 (C7+C6+C10)
```

单模型 = 一个 policy 类（满足赛制 A1），内部可含检索库、门控与可选 VLM 慢脑（C4）。

---

### 1. 核心架构（C1：编码器-策略解耦）

**观测编码**（metadata 实际取值示例）：
```python
metadata = {
  "control_space": "ee",   # 待 A/B：joint 保留演示臂型（利于插入），ee 平滑（利于抓放）→ §5 E1
  "obs_delta_indices": {
    "observation.language":                   [0],
    "observation.images.cam_left_high":       [0],   # 降采样 240×320（image_resize），全局场景
    "observation.images.cam_right_high":      [0],
    "observation.images.cam_left_wrist":      [0],   # 保持 480×640，操作细节
    "observation.images.cam_right_wrist":     [0],
    "observation.state.left_ee_pose_gripper_base":  [-7,-5,-3,-1,0],  # C5：免费时序
    "observation.state.right_ee_pose_gripper_base": [-7,-5,-3,-1,0],
    "observation.state.left_gripper":  [-7,-5,-3,-1,0],
    "observation.state.right_gripper": [-7,-5,-3,-1,0],
    "observation.state.lower_body":    [0],
  },
  "image_resize": {"observation.images.cam_left_high": [240,320],
                   "observation.images.cam_right_high": [240,320]},
  "action_chunk_size": 5,   # 由 §3 延迟推导确定
  "token": TOKEN,
}
```

**网络结构**：
```python
class UniBotPolicy:                                  # 单模型，内部模块化
    def __init__(self):
        self.encoder = frozen_dinov3("dinov3_vits16")      # L2，冻结；LoRA 于最后 2 块（可选）
        self.retrieve = FaissMemoryBank(k=8)               # C2
        self.head    = FlowHead(d_model=512, layers=12,    # L3：~150M 流匹配头
                                cond=feat_dim + retrieved_dim + lang_dim)
        self.distill = TwoStepSchedule(t=[1.0, 0.5, 0.0])  # C3：2 步生成
        self.gate    = PerturbationGate(eps_pos=0.02, eps_vel=0.05,
                                        cooldown_ms=150)   # C3 门控
        self.vlm     = None                                # C4 可选：事件驱动 Qwen2.5-VL-3B

    def reset(self): per_episode_state_clear()

    def get_action(self, obs):
        f = self.encoder.encode4cams(obs)                  # 4 路 patch 池化特征
        r = self.retrieve.query(f, obs["observation.language"])   # top-k 片段先验
        a = self.head.generate(f, obs.state_hist, obs.lang, r, steps=2)
        return chunk(a)                                    # (T_a, dim) 动作
```

---

### 2. 检索增强模仿（C2）——机制与训练目标

**记忆库**：对全部 32k 演示帧离线计算
$$k_i = [\,P_{\text{high}}(\phi(I_i^{\text{high,L/R}})),\; W(\phi(I_i^{\text{wrist,L/R}})),\; e_{\text{lang}}(\ell_{t(i)})\,] \in \mathbb{R}^{d}$$
（$P$=任务目标区池化，$W$=腕相机 patch 池化；排除干扰物区域以抗 C2 风险）。值侧存 $v_i = (\text{task\_embed}_{t(i)},\ \bar a_{i:i+H},\ \text{phase}_i)$。

**推理**：FAISS IVF top-k（k=8，<5ms）→ 检索片段的后续动作统计量 $\bar a$ 与任务嵌入经 cross-attention 注入：
$$c_t = \mathrm{MHA}(q=\text{policy token},\ K=V=[v_{(1)},\dots,v_{(k)}])$$

**训练**：检索头用任务监督对比损失
$$\mathcal L_{\text{ret}} = -\log \frac{\exp(\langle q_i, k_i^+\rangle/\tau)}{\sum_j \exp(\langle q_i, k_j\rangle/\tau)}$$
正例为同任务同 phase 帧，负例跨任务。扩散头总损失 $\mathcal L = \mathcal L_{\text{flow}} + \lambda_1 \mathcal L_{\text{ret}} + \lambda_2 \|\Delta \theta_{\text{enc}}\|^2$（编码器近冻结正则）。

**门控融合**：检索得分 softmax 熵 $H_r$ 过高（场景与训练分布不符，如人为干扰重排后）时，融合权重 $w=\exp(-H_r/H_0)$ 退化为无条件模式，防过时先验。

---

### 3. 一致性蒸馏 + 延迟-重规划权衡推导（C3）

**延迟模型**。设单次 `get_action` 端到端延迟 $L = L_{\text{net}} + L_{\text{codec}} + L_{\text{enc}} + L_{\text{head}} + L_{\text{post}}$，控制节拍 $f_c=30\text{Hz}$（数据 30fps，A8），chunk 长 $T_a$。

(a) **摊销推理约束**（避免机器人「走走停停」）：chunk 执行时间须 ≥ 推理时间（流水线可重叠）：
$$\frac{T_a}{f_c} \ge \rho^{-1} L \;\Rightarrow\; T_a \ge \lceil \rho^{-1} L f_c \rceil,\quad \rho\in(0,1]\ \text{为允许占用率}$$
取 $\rho=0.5$（留一半节拍给抖动）：蒸馏后 $L\approx 80\text{ms}$ ⇒ $T_a \ge 1.2$；未蒸馏 teacher $L\approx 600\text{ms}$ ⇒ $T_a \ge 9$。

(b) **扰动反应上界**：扰动在 chunk 内均匀发生时平均反应延迟
$$\bar\tau_{\text{react}} = \frac{T_a}{2f_c} + L \quad\text{（最坏 } \tau^{\max}=T_a/f_c + L\text{)}$$
teacher（$T_a{=}16$，$L{=}600$ms）：$\bar\tau \approx 567\text{ms}$，最坏 1.13s；蒸馏+门控（$T_a{=}5$，$L{=}80$ms）：$\bar\tau \approx 163\text{ms}$，最坏 247ms，且门控可在扰动事件（本体偏差越界）时立刻废弃剩余 chunk，期望反应再降至 $\approx L + \mathcal O(\text{检测延迟})$。

(c) **结论**：$T_a^\* = 4\text{–}6$（ee 空间 21 维 × 5 步 = 105 维/次，msgpack 负载 <1KB，网络可忽略）。门控滞回 + 冷却期（150ms）防止频繁重推理造成延迟方差（A7 可信度风险）。

**蒸馏目标**。teacher：流匹配 $v_\theta$，20 步欧拉积分得伪标签 $x_0^{\text{tea}}$；student $F_\psi$ 直接映射：
$$\mathcal L_{\text{cd}} = \mathbb E_{t\in\{0.5,1.0\},\,x_t}\big\| F_\psi(x_t, t) - \mathrm{sg}\,x_0^{\text{tea}}(x_t, t)\big\|^2$$
推理调度 $t: 1.0 \to 0.5 \to 0.0$（2 步）。对插入类任务（PlugCharger/ZipUp 等，A8）按任务桶加权 $\lambda_{\text{task}}$ 防蒸馏精度损失。

---

### 4. 数据层（C7+C6+C10）

1. **C7 编码域对齐**：dataloader 中对每帧先 `JPEG(q95, 4:4:4)` 编解码再进编码器，对齐线上链路（A5 vs A8）。成本≈0，先做（消融 E2 单独验证）。
2. **C6 难度重加权**：任务桶权重 $w_{\text{task}} \propto (1 - \bar s_{\text{task}})$（模拟评测成功率的递增权重，自举）；轨迹级增广：初始状态 ±2cm/±5°、抓取点 ±1cm、时移 ±3 帧。
3. **C10 指令增广**：模板改写 ×3（"move the block to the target position" ↔ "put the block at the target"）；DINOv3 物品交换探针仅作诊断。

---

### 5. 实验设计

**评测基础设施**（无真机）：官方 `example_env.py` 本地 stub（S3）+ 演示回放 teacher-forcing 滑窗（模型在演示初始状态接管，测动作与真值偏差 MAD）+ 视觉探针（任务分类 acc、DINOv3 线性探针物体定位）。代理指标 → 排行榜的相关性在榜单公布（S9）后校准。

| # | 实验 | 变量 | 指标 | 假设 |
|---|---|---|---|---|
| E1 | 控制空间 A/B | joint vs ee（同架构） | 全任务 MAD、模拟成功率 | ee 优任务 ≥20 个，joint 优插入类 ≤4 个 → 单选 ee |
| E2 | 编码域对齐 | ± C7 增广 | MAD、背景扰动鲁棒性 | C7 使扰动下 MAD ↓ ≥5% |
| E3 | 编码器消融 | ResNet-10 / DINOv2-B / DINOv3-S/B / SigLIP | 未见物品/背景轴模拟分 | DINOv3-B 冻结 ≥ fine-tune ResNet-10 +8% |
| E4 | 蒸馏 | teacher 20 步 vs student 2 步 | 成功率差、L、延迟方差 | 成功率损失 <2%，L 600→80ms，方差 ↓ 50% |
| E5 | chunk/门控 | $T_a\in\{4,5,8,16\}$ × 门控 ± | 模拟人为干扰反应延迟、步骤分 | $T_a{=}5$+门控 反应 <200ms，步骤分 +10% |
| E6 | 检索 | ± C2（k=1,8,32） | 全任务均值、未见物品轴 | +4% 均值，未见物品轴 +8% |
| E7 | 重加权 | ± C6 | 尾部任务（插入/柔性/流体桶）分 | 尾部桶 +6%，头部桶损失 <1% |
| E8 | 服务压测 | N 副本 vs 共享后端批处理 | p50/p95 延迟、方差、N=3 并发 | 共享后端 p95 <150ms，方差 <20ms |
| E9 | 全量 | C1+C2+C3+C7 完整栈 vs 各消融 | 模拟平均成功率 | 完整栈相对基线 ACT +12%，相对 π₀ 复现 +6% |

**里程碑**：W1–2 基线复现（LeRobot ACT/Diffusion，8 任务子集）；W3–4 C1+C7+E3；W5–6 C3 蒸馏+E4/E5；W7–8 C2+E6、全量 32 任务；W9–10 C8 服务压测与提交流程演练（N 端口 + token + run_client 验证，S3）。

---

### 6. 风险登记（v1）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| R1 | DINOv3 抹平任务关键细节（杯沿/按钮） | 插入/精细任务失败 | 中 | LoRA 轻调末 2 块；腕相机高分辨率分支 |
| R2 | 蒸馏损失插入类精度 | 尾部任务崩 | 中 | 任务桶加权蒸馏；插入类保留 4 步 teacher 分支 |
| R3 | 门控误触发拉高延迟方差 | 可信度扣分（A7） | 中 | 滞回+冷却+触发频率上限 |
| R4 | 检索被干扰物带偏 | 干扰物轴失分 | 中 | 检索 key 排除干扰物区 + 熵门控退化 |
| R5 | 榜单未发布，代理指标与真机脱节 | 优化方向错 | 高 | 榜单公布后校准（S9）；保守叠加多项独立增益 |
| R6 | joint/ee 选择错误 | 全局损失 | 低 | E1 在 W2 内完成 A/B |
| R7 | 规则手册未读（S8 JS 渲染失败） | 违规（参数量/预训练限制未知） | 中 | 换渠道抓取/咨询官方 Discord（S1 尾链接）后再定 C4 |
| R8 | 共享后端并发竞态 | 端口间状态串扰 | 中 | 每端口独立会话状态池 + 集成测试 |
| R9 | 数据许可/权重许可（DINOv3 商用许可） | 赛事合规 | 低 | 核对 DINOv3 license 与赛事条款 |
| R10 | 32 任务语言指令与训练措辞漂移 | 未见指令失败 | 低 | C10 指令增广 |

**最大风险**：R5——榜单与规则全文不可得（S2「即将发布」、S8 抓取失败），当前全部优化基于约束反推的瓶颈假设；榜首 <30%（S9）为待验证前提。缓解：本栈各创新点增益相互独立（表征/延迟/检索/数据四轴），单一假设证伪不推翻全局。

---

### 7. 本轮结论

三个灵感词合成为一个可落地的参赛栈：**冻结 DINOv3 表征（泛化）× 检索增强模仿（任务广度）× 一致性蒸馏短 chunk 扩散头（延迟+伪闭环）**，辅以编码域对齐（C7）与非对称观测（C5）两个零成本项。下一轮按 E 系列实验结果修剪清单，并优先核实 S8 规则全文与 S9 榜单数据。
<!-- ARTIFACT:END -->

