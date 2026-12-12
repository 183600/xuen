# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# SOC-MVP v1：最小可行的社会感知单模型方案
# Single-model · Open-loop-aware · Compliance-first · MVP

> 继承自 CARE-LOOP v1（保留执行器 + 可靠性层 + 封闭部署），本轮**做减法**：1 个检测器 + 2 个修复原语 + 1 个让行行为 + 1 套接口硬化。
> 目标：两周内交付第一个可提交版本；把 25% 量级基座推到 33–38%；优先夺回"人为干扰"轴。

---

## 0. 方案摘要（一页版）

```
                      ┌──────────────── 评测端（真机 / 机器人 N 台） ────────────────┐
                      │  obs(4 cams JPEG + arm/EE/gripper/lower_body + language)     │
                      └───────────────┬──────────────────────────────────────────────┘
                                      │ websocket + msgpack (一请求一响应, 严格同步)
┌─────────────────────────────────────▼─────────────────────────────────────────────┐
│ EXECUTOR（唯一 policy）  UnifoLM-WLA-1.0-Base + LoRA                               │
│   54 维统一动作（相对 EE / 夹爪 / 腰 / 躯干 / 基座 vx,vy,ωz / 相对基座位姿 / 高度 / 腿）│
│   chunk H=30（约 1s@30fps），逐维 mask 掉评测端不可控/不可观测的槽位                  │
└─────────────────────────────────────┬─────────────────────────────────────────────┘
                                      │ action chunk
┌─────────────────────────────────────▼─────────────────────────────────────────────┐
│ REZ 哨兵（零训练统计量）  臂关节残差 / EE-运动学自洽残差 / 夹爪-物体耦合残差 / 视觉残差 │
│   → 两级判定：SOFT(降权/减速) / HARD(触发修复)                                       │
└───────────────┬─────────────────────────────────────────────────────────────────────┘
                │ HARD
                ▼
   修复原语(2) : REGRASP · REAPPROACH          人扰分支(1) : YIELD-P（会话内个性化）
   降级阶梯 L0 纯基座 → L1 只监控 → L2 +REGRASP → L3 +REAPPROACH → L4 +YIELD-P
```

三条设计律（对应本轮三个灵感词）：

1. **最小可行产品**：任何模块必须满足"①零/低训练成本 ②可离线验证 ③可一键关闭且不改变基座行为"。不满足 → 不进 MVP。
2. **个性化交互**：个性化只发生在**会话内**、只调 3 个标量参数、只影响"人扰分支"，不动策略权重、不跨端口、不跨 episode 学习。
3. **社会影响**：人扰轴当"社会适应"轴做（数据共训 + 可读让行 + 审计日志）；但**最终以成功率为准绳**——社会性只通过提高人扰轴成功率兑现为分数。

---

## 1. 硬约束与实测接口事实（2026-12-12 核实）

| 类别 | 事实 | 状态 | 来源 |
|---|---|---|---|
| 平台 | Unitree G1 + Dex1 夹爪 | 已核实 | [S1][S8] |
| 任务 | 32 桌面任务；32,000 演示；169h；5 泛化轴（位置/干扰物/背景/未见物品/人为干扰） | 已核实 | [S1][S2][S13] |
| 控制空间 | `joint`（双臂 7+7）或 `ee`（双臂 6+6），**互斥** | 已核实 | [S6] |
| 共享动作键 | `action.left_gripper[1]`、`action.right_gripper[1]`、**`action.pivot[7]`** | 已核实 | [S6] |
| pivot 语义 | 数据集 `action.pivot = [vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]` → **基座线速度/偏航率/高度可控** | 已核实（`pivot_3..5` 语义未明） | [S8] |
| 观测 | 4 路 480×640×3 相机 + 双臂关节 + 双 EE(base 系) + 双夹爪 + `lower_body[15]` + `language` | 已核实 | [S6] |
| 观测缺口 | **无 IMU / 基座惯性 / 全局位姿 / torso / 腿独立字段** | 已核实 | [S6] |
| 传输 | websocket + msgpack；图像 **JPEG q=95, subsampling=0（有损）**；数值数组无损原始 buffer；一请求一响应 | 已核实 | [S6] |
| chunk | `action_chunk_size` 全局固定；返回的 T_a 步被**全部执行**后才回调 | 已核实 | [S6] |
| 端口 | 从 8765 起连续 N 个，端口数须精确等于机器人数；每端口状态隔离 | 已核实 | [S6] |
| 可信度 | 组委会看 per-step 延迟、波动与动作统计规律性 | 已核实 | [S6] |
| 基座 | UnifoLM-WLA-1.0：6B / ~2500h / 64 任务 / Apache-2.0 / 附 LoRA 与模型服务代码 | 已核实 | [S9][S10] |
| 榜单 | 仍 "Coming Soon"；curl 被 EdgeOne（HTTP 567）拦截；**"榜首<30%" 仅为工作假设 A1** | 未核实 | [S3][S5] |

### 1.1 实测载荷与延迟预算（本轮用官方编码器实测，2026-12-12）

使用 `unibot_submission/policy/web_policy.py` 的 `_to_portable` / `_encode_jpeg` 与 `msgpack.Packer` 实测（合成桌面场景帧，非真实图像；真实场景 JPEG 体积会有波动，数量级可靠）：

| 项目 | 实测值 |
|---|---|
| 单帧 480×640 JPEG(q95,4:4:4) | **≈ 73–75 KB**（纯随机噪声上界 727 KB） |
| 单帧 240×320 JPEG(q95,4:4:4) | ≈ 28 KB |
| 单帧 JPEG **解码**耗时（本机 CPU） | 480×640: **3.3 ms/帧**；240×320: 1.0 ms/帧 |
| 一次 get_action 上行载荷（4 相机 × 2 帧堆叠 + 状态 + 语言） | **580 KB** |
| 同上，4 相机 × 1 帧 | ≈ 292 KB |
| 同上，4 相机 × 2 帧 @240×320 | 230 KB |
| 同上，2 相机 × 2 帧 @480×640 | 292 KB |
| 动作下行（T_a=30, joint 模式） | **3.04 KB/回调**（可忽略） |

按上行带宽折算（一次回调的纯传输耗时）：

| 配置 | 10 Mbps | 20 Mbps | 100 Mbps |
|---|---:|---:|---:|
| 4 cam @480×640, 2 帧堆叠 | 475 ms | **238 ms** | 48 ms |
| 4 cam @480×640, 1 帧 | 238 ms | 119 ms | 24 ms |
| 4 cam @240×320, 2 帧 | 188 ms | 94 ms | 19 ms |
| 2 cam @480×640, 2 帧 | 239 ms | 120 ms | 24 ms |

**由此得到三条硬结论**（直接进方案）：

1. **图像时序堆叠是隐藏的带宽税**：官方允许 `obs_delta_indices` 声明多帧偏移，每多堆一帧就多付一份 JPEG。**图像只取 1 帧（偏移 `[0]`），时序信息靠状态堆叠与模型内部历史提供**。
2. **T_a 越大越省时**：每次回调的固定成本 = 解码（8 帧 × 3.3 ms ≈ 26 ms）+ 传输（20 Mbps 下 94–238 ms）+ 推理。单位动作步的固定成本 ≈ 固定成本 / T_a。T_a=30 时约 4–9 ms/步；T_a=8 时约 15–35 ms/步（吃掉半个控制周期）。
3. **必须先测链路**：评测端到我们服务器的带宽/抖动未知。MVP 第一件事是测——若 <30 Mbps，则只能 2 相机 @240×320 或 1 帧。

---

## 2. 执行器：UnifoLM-WLA-1.0 + LoRA

### 2.1 为什么换基座

| 候选 | 判断 |
|---|---|
| **UnifoLM-WLA-1.0-Base（选）** | 6B；~2500h；64 任务（54 桌面 + 10 全身）；Unitree 原生、含 G1 真机；Apache-2.0；**官方提供 LoRA/全参微调脚本、统计生成、Unitree 专用 websocket/msgpack 模型服务与适配器**；其 ER-Flow 骨干自带"未来动态区域预测"，为第 3 轮预判留接口 |
| π0.5 / GR00T N1.5 | 能力强但**动作空间与 G1 Dex1/本 API 不匹配**，适配成本高于收益 → 仅作对照 |
| UnifoLM-VLA-0（上轮主选） | 降级为备选（官方更新更强且许可/代码更全） |

### 2.2 官方训练路径（MVP 直接复用，不自研训练栈）

```bash
# 1) 权重
hf download unitreerobotics/UnifoLM-WLA-1.0-Base \
  --local-dir playground/Pretrained_models/UnifoLM-WLA-1.0-Base

# 2) 数据：官方数据集本身就是 LeRobot v3，可直接进官方 dataloader 配置
export DATA_ROOT=/path/to/unibot_data
for t in G1_Dex1_HangCup G1_Dex1_PlugCharger ... ; do
  hf download unitreerobotics/$t --repo-type dataset --local-dir $DATA_ROOT/UnifoLM_G1_Dex1_Dataset/$t
done
# 编辑 unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml：32 个任务全上

# 3) LoRA 微调（VLM 冻结，只训 action expert 适配器）
base_model_dir=playground/Pretrained_models/UnifoLM-WLA-1.0-Base \
  bash examples/unifolm_wla/train_files/run_lora_finetune_mmdit_frozen_vlm.sh
# 产物：steps_<n>_adapter.safetensors（仅 lora_* 张量，推理分发用）
# 或全参（默认单卡 24GB，只训 action expert + state projector）
base_model_dir=... bash examples/unifolm_wla/train_files/run_finetune_mmdit_frozen_vlm.sh
```

### 2.3 动作映射：WLA 54 维 ↔ UniBot API（**本方案最关键的接口工程**）

| WLA 统一动作切片 | 维度 | 语义 | 评测 API 是否可控 | 本方案处理 |
|---|---:|---|---|---|
| `[0:6]` 左 EE | 6 | 相对当前左 EE 的 xyz + 旋转矢量 | ✅（`ee` 模式下输出绝对目标，需与当前 EE 复合） | **用 `ee` 控制空间**；动作专家内部保留相对量，适配器做 `p_abs = p_cur ⊕ Δp` |
| `[6:7]` 左夹爪 | 1 | 夹爪指令（5.5→0，open→close） | ✅ | 直接输出；训练按数据集约定做二值化 |
| `[7:13]` 左灵巧手 | 6 | 手部控制 | ❌（本赛为 Dex1 两指） | mask=0 |
| `[13:19]` 右 EE | 6 | 相对当前右 EE | ✅ | 同左 |
| `[19:20]` 右夹爪 | 1 | 夹爪指令 | ✅ | 直接输出 |
| `[20:26]` 右灵巧手 | 6 | 手部控制 | ❌ | mask=0 |
| `[26:29]` 腰 | 3 | 腰动作 | ❌（API 无腰动作键） | mask=0（腰由底座控制器执行） |
| `[29:32]` 躯干 | 3 | 躯干动作 | ❌ | mask=0 |
| `[32:34]` 基座平移 | 2 | `vx, vy` | ✅（映射进 `action.pivot[0:2]`） | 直接输出；**让行时用它横移** |
| `[34:35]` 基座旋转 | 1 | `omega_z` | ✅（映射进 `action.pivot[2]` = `angle_z`） | 直接输出；**转位取视角/侧身让行** |
| `[35:41]` 基座相对位姿 | 6 | 相对当前基座位姿 | ⚠️ 与 `[32:35]` 语义重叠，API 只暴露 pivot | mask=0（或仅用于内部统计） |
| `[41:42]` 高度 | 1 | 高度指令 | ✅（`action.pivot[6] = height`） | 直接输出 |
| `[42:48]/[48:54]` 双腿 | 12 | 腿关节动作 | ❌（API 无腿动作键） | mask=0 |

**因此本方案的实际 API 输出向量 = `left_ee_pose_gripper_base[6]` + `right_ee_pose_gripper_base[6]` + `left_gripper[1]` + `right_gripper[1]` + `pivot[7]`（其中 pivot = vx, vy, angle_z, pivot_3..5, height）= 21 维。**

- `control_space = "ee"`（相对 EE 复合后转绝对目标），**不选 joint**：数据集里 EE 目标与手臂关节目标同时存在，但 EE 模式在位姿类任务（插充电器/网线、开锁、叠杯）上有更直接的监督，且避免关节顺序/单位口径误差。
- ⚠️ 待核：评测端 `action.left_ee_pose_gripper_base` 的**位姿表示是 rpy 还是 6D**，README 写 `xyz(3)+rpy(3)`，但 WLA 内部用旋转矢量/6D → **适配器必须做表示转换**，并用 `recomputed_ee_valid` 与数据集对齐验证（首轮必查项）。
- ⚠️ 待核：`pivot_3..5` 到底是什么（基座额外自由度？腰？占位？）→ 若与腰相关，mask 策略要改。

### 2.4 状态映射：WLA 60 维 ↔ API 观测

| WLA 状态切片 | 语义 | API 可得性 | 处理 |
|---|---|---|---|
| 臂关节 14 / 夹爪 2 / 腿 12 / 腰 3 / 双 EE(base) 12 | — | ✅（腿+腰合并在 `lower_body[15]`） | 直接填 |
| 躯干 3 | 躯干关节 | ❌ | mask=0 |
| `[41:47]` 基座惯性 | 重力方向 + 归一化角速度 | ❌（**API 不给 IMU**） | mask=0；**这直接决定了 REZ 必须用指令残差而非基座惯性** |
| EE 旋转 6D | 6D 旋转 | ⚠️ API 给 rpy | 转换后再填 |
| `recomputed_ee_valid` | EE 有效性 | ❌ | 训练时按 0 填充 |

### 2.5 训练增广（**对应 H1，确定性收益**）

| 增广 | 做法 | 目的 |
|---|---|---|
| **JPEG 复刻** | 用官方同款参数（q=95, subsampling=0, RGB）随机重编码训练帧，概率 p=0.5；并混合 q∈{85,95} | 抹平训练(AV1)→评测(JPEG) 的有损域差 |
| **resize 复刻** | 复刻 `cv2.resize(frame,(w,h))` 的默认双线性插值，在 [0.4×,1.0×] 随机缩放 | 匹配评测端 `image_resize` 行为 |
| 相机视角 | 四路相机名映射 + 单路 dropout + 小角度旋转/平移 | 抹平 `head_stereo_*` ↔ `cam_*_high` 安装差异 |
| 语言 | 任务名 + LLM 生成的 3–5 条同义改写（离线生成，固定） | 提升语言跟随鲁棒性（DemoShift 显示规格变化会掉点） |
| 背景/干扰物 | 合成背景替换与桌面干扰物贴图（离线，固定种子） | 直接对齐"背景/干扰物"两轴 |

### 2.6 推理服务与端口

```text
评测器 ──ws──▶ [端口 8765+i 的轻量转发] ──本地 IPC/队列──▶ [共享推理后端]
                                                            ├─ UnifoLM-WLA-1.0 + LoRA
                                                            ├─ REZ 哨兵（CPU）
                                                            └─ 原语/YIELD-P（CPU）
```
- 共享后端 + 端口分发（README Approach 2）：N 个端口各自独立 `reset()` 与历史（状态隔离硬要求），模型权重共享；推理后端必须**并发**（多端口同时调用），否则 p95 延迟被排队放大。
- 预热：握手后立即跑 2–3 次 dummy 推理（不阻塞首帧太久），把 CUDA kernel/编译成本挡在评测前。
- 看门狗：单次推理超时（建议 2.0s）→ 回退到"保持上一 chunk 末端 + 夹爪保持"的保底动作，并记录一次超时事件；绝不抛异常（异常会被评测端判失败并断连）。
- `/healthz` 探针：提交前用官方 `run_client.py` 做端到端自检，要求**全程无 ACTION REJECTED**。

---

## 3. REZ 指令残差哨兵（本轮主力，零训练）

### 3.1 定义

记 $t$ 时刻我们发出的最后一个动作块为 $u_{t-k:t}$（$k$ = 评测端执行滞后，1–2 步）。观测到 $q_t^\text{arm}$、$p_t^\text{ee}$、$g_t^\text{grip}$、$w_t^\text{lower}$。

**R1 臂关节跟踪残差**（人推手臂 / 物体被抢 / 抓空后乱动）：

$$r_1(t)=\max_{h\in\{L,R\}}\big\|q^\text{arm}_{t,h}-q^\text{cmd}_{t-k,h}\big\|_2$$

**R2 EE-运动学自洽残差**（底座被推 / 腰被撞 / 机器人被拖动）：
用当前臂关节角 + 腰角（`lower_body[12:15]`）做简化正运动学，得 $\hat p^\text{ee}_t$（base 系）；与实测 $p^\text{ee}_t$ 的差：

$$r_2(t)=\max_{h\in\{L,R\}}\big\|p^\text{ee}_{t,h}-\hat p^\text{ee}_{t,h}\big\|_2$$

（注意：若整机被平移，base 系下的 EE 位姿不变 → r2 不敏感；**整机被推**主要靠 R1（臂被带着偏）与 R4（视觉流）暴露。这是一个诚实的局限，写进风险表。）

**R3 夹爪-物体耦合残差**（滑落 / 没抓住 / 物体被抽走）：
夹爪已闭合但末端速度不为零且与重力方向一致 → 物体不在手上：

$$r_3(t)=\mathbb{1}[g_t<\tau_g]\cdot\big\|p^\text{ee}_t-p^\text{ee}_{t-1}\big\|_2$$

**R4 视觉-运动失配残差**（物体被人挪走 / 被遮挡）：
腕部相机光流幅度显著大于末端自身运动所解释的幅度：

$$r_4(t)=\mathrm{flowMag}(\text{wrist})-k\cdot\|\Delta p^\text{ee}\|_2$$

**R5 人体存在信号**（可选，弱）：腕/头相机的人手检测（零样本）→ 只作为**升级到 HARD 的辅助条件**，不单独触发。

### 3.2 标定（不需要失败数据）

关键技巧：**残差的"正常分布"可以直接从数据集算出来**——数据集里逐帧给出动作与下一时刻状态，因此可复算同样的 $r_1$（命令 vs 下一状态），得到天然基线（控制器滞后造成的残差）。

1. 从 32 任务数据集按 episode 划分，统计 $r_1..r_4$ 的分布（按任务族分别统计，允许阈值随任务族略有差异，但**不按单任务调参**）。
2. 阈值取分位数：HARD 阈值 = 正常分布的 99.5% 分位（并要求**连续 2 帧**或**单帧且幅度 >3× 分位**）；SOFT 阈值 = 95% 分位。
3. **正样本**用合成扰动构造（离线）：从数据集帧做物体平移/遮挡/背景替换，或对动作序列加噪声/延迟，观测残差分布 → 算 AUROC 与检测延迟。
4. **conformal** 校准：保证正常片段上的误触发率 ≤5%（目标 ≤2%）。

### 3.3 判定与动作

```
s = max( r1/θ1_HARD, r2/θ2_HARD, r3/θ3_HARD, r4/θ4_HARD )   # 各残差先用自身分位标准化
if 人为检测 or (r1 超 SOFT 且 r4 超 SOFT)            → HARD_HUMAN  → YIELD-P
elif s ≥ 1 且 (连续2帧 或 单帧>3×)                  → HARD       → 选原语
elif s ≥ SOFT                                      → SOFT       → 降速/缩短有效执行/重观测
else                                                → OK
```

**SOFT 的处理必须零风险**：只把该 chunk 的运动幅度按 $\lambda=\text{clip}(1-\alpha s,0.3,1)$ 缩放（不动抓取意图），并把该 chunk 的后段替换为"保持"——在 T_a=30 的 1 秒开环里，这能把"半程发散"损失掉。

---

## 4. 最小修复原语（2 个）

| 原语 | 动作序列 | 触发 | 步数代价 | 风险控制 |
|---|---|---|---|---|
| **REGRASP** | 张开夹爪 → 沿当前 EE 方向后退 3–5cm → 重新对准（由策略自身完成对准，仅靠"后退 + 张开"把状态交回策略） | R1/R3 抓取类失败 | 20–40 步 | 只在"夹爪已闭合且未带起物体"时用；物体可能已被推走 → 让策略重规划 |
| **REAPPROACH** | 后退 + 抬高 2–3cm + 略微重置到规范起始位姿 | R1/R4 接近类失败（碰倒/偏了） | 10–20 步 | 限速；执行前先确认无人处于撤退路径 |

实现方式：**原语不是第二套策略**——它们只产生一小段"撤退/松手"的开环动作，随后**交还执行器**继续用同一套权重完成剩余任务。合规论证：固定运动模板 + 无任务特定学习 + 可一键关闭（L0/L1 降级）。

**恢复预算**：每集 HARD 触发 ≤2 次；第 3 次不再动作（防止来回抖动耗尽时限与步数）。

---

## 5. YIELD-P：会话内个性化让行（人扰分支）

### 5.1 参数（只有 3 个标量）

$$\theta=(\texttt{d},\ \texttt{tau},\ \texttt{s})$$

- `d`：退让距离（底座横移 + 手臂后撤的合成量），初值 0.08 m；
- `tau`：让行后等待时长，初值 0.5 s；
- `s`：恢复后的速度缩放（安全起见 <1），初值 0.6。

### 5.2 在线更新律（会话内、episode 级、有界）

每发生一次人扰事件后，估计**人的反应** $r\in[-1,1]$：

- $r>0$（人继续靠近/伸手）→ 人更强势或更着急 → 增大 `d`、`tau`，减小 `s`；
- $r<0$（人后退/离开）→ 空间已释放 → 减小 `d`、`tau`，恢复 `s→1`。

实现：$r$ 由腕部/头部相机中人手的**尺度变化与光流方向**估计（手变近变大 → $r>0$）；估计不可靠时取 $r=0$（中性）。

$$\theta \leftarrow \mathrm{clip}\big(\theta + \eta\,r\,\Delta_{\max},\ \theta_{\min},\ \theta_{\max}\big),\qquad \eta=0.3$$

**严格边界**：$\theta$ 只在 episode 内更新（`reset()` 清零）；不写盘、不跨端口、不改权重 → 不违反"端口状态隔离"与"单一 policy class"。

### 5.3 硬安全规则（优先级高于一切，任何时候生效）

1. 检测到人进入工作空间且仍在靠近 → **立即停**（手臂保持、底座停），不允许"边躲边继续抓"。
2. 退让方向必须**远离**人（用相机估计人相对工作空间的方向，误差大时只做"后退+抬高"，不做横移）。
3. 人未离开工作空间且手部仍在移动时，**不恢复高速动作**。
4. 不在人的手部上方释放物体；人正在取物时，不与之争抢（保守让出）。
5. 若 `action.pivot` 的 `vx/vy/angle_z` 语义与预期不符（待核），退让只用**手臂后撤 + 速度归零**，不用底座横移。

### 5.4 为什么不是"表演"

功能性共情 = **建模他人意图 + 让自身意图可读**。可读性在本赛没有人类评分，只能用代理指标：
- 让行**可预测性**：撤退轨迹的 jerk 更低、速度更小（人容易预判）；
- **可恢复性**：恢复后成功率不降、平均恢复延迟 ≤2s；
- **不伤害**：碰撞代理（r1 超阈次数）、物体掉落率不升。

> VESPER 的结论支持"专门仲裁器"路线：20 个通用 VLM 在"人突然进入危险区"时普遍判错继续/停下 → 因此**安全仲裁必须独立于 VLA 主干**，由规则 + 残差信号构成（本方案正是如此），而不能指望 VLA 自己意识到。

---

## 6. 运行时伪代码

```python
# policy.py —— 单 policy class；所有端口共享权重，状态按端口隔离
import numpy as np

class SOCMVPPolicy:
    def __init__(self, backend, primitive_lib, rez, yield_p):
        self.backend, self.prim, self.rez, self.yield_p = backend, primitive_lib, rez, yield_p
        self._state = None          # episode 级状态；每端口一份实例（或 key=port_id）

    # ---- 接口要求的三件套 ----
    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high":  [0],     # 图像只取当前帧：每多一帧多付一份 JPEG
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_arm":  [-4, -2, 0],   # 状态才做时序堆叠（字节可忽略）
                "observation.state.right_arm": [-4, -2, 0],
                "observation.state.left_ee_pose_gripper_base": [-2, 0],
                "observation.state.right_ee_pose_gripper_base": [-2, 0],
                "observation.state.left_gripper": [0],
                "observation.state.right_gripper": [0],
                "observation.state.lower_body": [-4, -2, 0],
            },
            "image_resize": {k: [240, 320] for k in (
                "observation.images.cam_left_high", "observation.images.cam_right_high",
                "observation.images.cam_left_wrist", "observation.images.cam_right_wrist")},
            "action_chunk_size": 30,
            "token": TOKEN,
        }

    def reset(self):                       # 每个 episode 开始调用一次；不得跨端口共享
        self._state = dict(cmd=None, theta=self.yield_p.theta0(),
                           hard_budget=2, last_stage="approach", pending_primitive=None)

    def get_action(self, obs):
        st = self._state
        # 1) 组装模型输入：60 维状态（缺失槽位 mask）、4 图、语言
        state = self.adapter.pack_state(obs)          # 缺失 IMU/torso → mask=0
        chunk = self.backend.act(obs, state, obs["observation.language"])   # (30, 21) 绝对目标

        # 2) REZ 哨兵：命令 vs 观测
        sig = self.rez.score(obs, st["cmd"], st["theta"])
        verdict = self.rez.decide(sig)

        # 3) 人扰分支（最高优先级）
        if verdict == "HARD_HUMAN":
            act = self.yield_p.yield_chunk(obs, st["theta"])       # 撤退/停止 chunk
            st["theta"] = self.yield_p.update(st["theta"], sig)    # 会话内个性化更新
            st["cmd"] = act[-1]
            return self._pack(act)

        # 4) 失败分支
        if verdict == "HARD" and st["hard_budget"] > 0:
            prim = self.prim.select(sig, st["last_stage"])         # REGRASP / REAPPROACH
            act = self.prim.run(prim, obs, st["last_stage"])
            st["hard_budget"] -= 1
            st["cmd"] = act[-1]
            return self._pack(act)

        # 5) 正常执行（SOFT 时降速/缩短有效执行）
        if verdict == "SOFT":
            chunk = self.rez.soften(chunk, sig)                    # 幅度缩放 + 后段保持
        st["cmd"] = chunk[-1]
        st["last_stage"] = self.stage_tracker.update(obs, chunk)  # 通用四阶段，仅做日志维度
        return self._pack(chunk)

    def _pack(self, chunk):
        # chunk: (T_a,21) -> API 键：EE×2 + gripper×2 + pivot×7
        return {
            "meta.token": TOKEN,
            "action.left_ee_pose_gripper_base":  chunk[:, 0:6].astype(np.float32),
            "action.right_ee_pose_gripper_base": chunk[:, 6:12].astype(np.float32),
            "action.left_gripper":  chunk[:, 12:13].astype(np.float32),
            "action.right_gripper": chunk[:, 13:14].astype(np.float32),
            "action.pivot":         chunk[:, 14:21].astype(np.float32),
        }
```

```text
# 端口侧（N 个端口，状态隔离）
for port in 8765..8765+N-1:
    spawn(port -> PolicyService(SOCMVPPolicy(shared_backend, ...), port))
# shared_backend：单模型多并发；每端口各自 policy 实例（reset/历史互不共享）
# 启动即预热 dummy 推理；挂 /healthz；单请求超时 2s → 保底 chunk + 记录
```

---

## 7. 量化模型与预期增益

### 7.1 恢复收益（一集成功率）

$$p' \approx p + (1-p)\,d\,q - p\,a\,(1-q)$$

$p=0.25$、$a=0.05$：

| $d$ | $q$ | $p'$ | 相对 |
|---:|---:|---:|---:|
| 0.50 | 0.25 | 33.6% | +8.6 |
| 0.60 | 0.30 | 37.7% | +12.7 |
| 0.70 | 0.30 | 39.2% | +14.2 |
| 0.80 | 0.40 | 49.0% | +24.0 |

误报敏感性：$a=0.10$ → 基准 35.9%；$a=0.20$ → 34.2%。**阈值保守是硬约束（FAR≤5%，目标≤2%）。**

### 7.2 分轴预期（等权假设）

| 轴 | 基座(估) | 手段 | 预期 | 贡献 |
|---|---:|---|---:|---:|
| 位置 | 30% | REZ + REAPPROACH | 38% | +1.6 |
| 干扰物 | 25% | REZ + REAPPROACH | 33% | +1.6 |
| 背景 | 35% | 增广 + HARDEN | 41% | +1.2 |
| 未见物品 | 15% | REZ + REGRASP(弱) | 23% | +1.6 |
| 人为干扰 | 10% | 共训 + YIELD-P + REZ | 35% | +5.0 |
| **合计** | **25%** | | **34%** | **+9** |

加接口硬化的确定性收益（+2–4，若 H1 成立）→ **33–38%**。步骤分代价：约 35% episode 触发 1 次恢复，每次 +8–15% 步数 → 平均 +3–5% 步数（步骤分约 −3~−5），可接受。

### 7.3 延迟/带宽预算（基于 §1.1 实测）

| 项 | 取值 | 说明 |
|---|---:|---|
| 图像载荷/回调 | 230 KB（4 cam @240×320, 1 帧） | 若链路 100Mbps → 19 ms；20Mbps → 94 ms |
| JPEG 解码/回调 | 4–13 ms（4 帧 @240×320 / @480×640） | 可并行或交由后端线程 |
| 推理 p95 目标 | ≤180 ms（6B + LoRA + 量化，单卡 A100 级） | **需实测校准** |
| 每动作步固定成本 | (94+180+13)/30 ≈ 9.5 ms @20Mbps, T_a=30 | 若 T_a=8 → 36 ms/步（不可接受） |
| 结论 | **T_a=30（官方默认）**；图像 1 帧 + 240×320 起测 | T_a=16 作 B 臂对照 |

---

## 8. 实验设计与验收门

| # | 实验 | 设置 | 指标 | 通过门 | 不通过怎么办 |
|---|---|---|---|---|---|
| E0 | 数据/接口对齐 | 32 任务抽样解码 | 动作维度/相机名/夹爪方向/EE 表示一致 | 100% 一致 | 阻断项，先修 |
| E1 | **JPEG/视角增广消融** | 同 ckpt，clean vs JPEG(q95) vs 视角扰动 | 动作误差 Δ、EE 轨迹误差 | 增广后误差回到 clean 的 ≤1.2× | 追加缩放/裁剪增广；若仍高，改为"训练即用 JPEG 编码"（离线预编码） |
| E2 | **REZ 分布与 AUROC** | 数据集正常片段 + 合成扰动正样本 | AUROC、FAR、检测延迟 | AUROC ≥0.80，FAR ≤5%，延迟 ≤0.5s | 降级为 L1（只监控不修复）或弃用 |
| E3 | 阶段/进度分类（仅日志） | 通用四阶段 + 线性探针（可选） | F1 | ≥0.7 才启用阶段化原语选择 | 保持阶段无关的通用原语 |
| E4 | **T_a 敏感性** | 离线 chunk rollout 误差 + 真机 A/B（8/16/30） | 步级精度、推理占比 | 选误差最小且每步成本 ≤10ms 的 | 固定 30（官方默认） |
| E5 | **YIELD-P 对照** | 脚本化推/拍/挡，各 20 次 | 干扰后成功率、碰撞代理、恢复延迟 | 优于固定让行 ≥5 点；碰撞代理 ≤5% | 退回固定阶梯 + 视觉检测兜底 |
| E6 | **共训消融** | 主任务 vs 主任务+human-present | 人扰轴成功率、其他轴不回退 | 人扰轴 +8 点且其他轴 ≥−1 点 | 数据不可得则 H4 记为失败并移除 |
| E7 | 端到端真机 A/B | 基座 vs SOC-MVP 全量 | 平均成功率、步骤分、per-task | 成功率 +8 点以上；步骤分 ≥ −10% | 逐轴定位，按 E2/E5 结论回滚对应模块 |
| E8 | **压测与合规** | N 端口并发 30 分钟 | p50/p95、抖动、载荷、无拒绝、无跨端口泄漏 | p95 ≤250ms、抖动 ≤50ms、0 次 ACTION REJECTED | 降分辨率/相机数/量化/T_a |
| E9 | 社会影响审计 | 全量日志 | 让行次数、碰撞代理、恢复延迟 | 记录完整（不设阈值，作为调参依据） | — |

**消融阶梯（提交顺序）**：L0 基座 → L1 +REZ 监控 → L2 +REGRASP → L3 +REAPPROACH → L4 +YIELD-P → +HARDEN → +共训。
**先提交 L0+HARDEN**（拿到第一份真实 per-task 榜单与视频），再逐级加模块（每次都拿到反馈）。这是 MVP 的核心纪律：**先要反馈，再要复杂度**。

---

## 9. 里程碑（14 天 MVP + 4 周增强）

| 天 | 交付 | 验收 |
|---|---|---|
| D1–D2 | 数据与接口对齐：动作映射表落地、相机映射、JPEG/resize 复刻工具 | E0 通过 |
| D3–D4 | REZ v0：残差计算 + 数据集基线分布 + 合成扰动正样本 | E2 出数 |
| D5–D6 | YIELD-P v0：退让阶梯 + 硬安全规则（不依赖学习） | 规则自测通过 |
| D7–D9 | LoRA 微调启动（8×H100 或 4×A100，冻结 VLM，只训 action expert） | 训练曲线正常 |
| D10–D11 | 推理服务 + 端口扇出 + 预热 + 看门狗；官方 `run_client.py` 端到端自检 | 0 次 ACTION REJECTED |
| D12–D13 | 压测（E8）+ 增广消融（E1）+ A/B 预案 | p95 ≤250ms |
| D14 | 提交模型信息 + 预约评测时段（L0+HARDEN 版） | 拿到评测档期 |
| W3–W6 | 依次上 L2→L4、共训消融、真机 A/B、per-task 归因、第二次提交 | 成功率 ≥ +8 点 |

---

## 10. 风险与缓解

| 风险 | 可能性 | 影响 | 缓解 |
|---|---|---|---|
| 评测端 EE 位姿表示与我们的复合假设不符 | 中 | 极高（动作全错） | E0 必查；首轮同时准备 joint 模式作为备份（joint 无需复合） |
| `pivot_3..5` 语义未知 | 中 | 中 | 让行只用 `vx/vy/angle_z` 的保守子集；必要时全用 0 |
| 端口数 N 未知 | 高 | 中 | 服务端动态绑定端口（按需开 N 个），预留 8765–8775 |
| 链路带宽不足导致 p95 爆炸 | 中 | 高 | 图像 1 帧 + 240×320 起；实测后动态降级；必要时只用腕部 2 路 |
| REZ 误报拖累成功率 | 中 | 高 | FAR ≤2–5%；连续 2 帧或 3× 幅度；恢复预算 2；一键关（L1/L0） |
| 修复动作造成二次破坏 | 中 | 高 | 先退后进、限速、SOFT 优先于 HARD |
| 6B 推理 p95 超标 | 中 | 高 | 量化 + LoRA + T_a=30 + 少相机；若仍超 → 退到 3B 方案或换 UnifoLM-ER-Flow 蒸馏 |
| human-present 数据不可得/形态不匹配 | **高** | 中 | H4 预设为可失败项；替代：自采 50 条脚本化人扰片段做轻量 co-train |
| 阶段图/原语被判"按任务调优" | 中 | 高 | 本轮**不用**阶段图；原语为固定模板且可一键关闭；提交说明合规论证 |
| 人扰安全事故 | 低 | 极高 | 硬安全规则优先于一切；人未离开不恢复；不确定性时选择等待 |
| 数据/模型许可 | 低 | 中 | 官方数据与 WLA 均 Apache-2.0；第三方数据逐个核对 |

---

## 11. 社会影响审计包（随提交附带，非计分项）

逐 episode 记录（不含原始图像）：让行事件数、让行持续时间、r1 超阈次数（碰撞代理）、恢复次数与恢复延迟、抓取重试次数、最终状态标签。可导出 CSV，用于：(a) 调参（哪一轴掉分、哪种失败最多）；(b) 叙事差异化（"我们的方案在被人推时会让开并恢复"）；(c) 后续若组委会开放人评，可直接给出可解释的行为证据。

---

## 12. 来源（检索日期均为 2026-12-12）

| ID | 来源 | 链接 |
|---|---|---|
| S1 | UniBot 官方主页 | https://unibot.unitree.com/ |
| S2 | 挑战赛任务集/参赛方式 | https://unibot.unitree.com/challenges.html |
| S3 | 排行榜页（Coming Soon） | https://unibot.unitree.com/leaderboard.html |
| S4 | 运行记录页（Coming Soon） | https://unibot.unitree.com/runs.html |
| S5 | 站点直连被 EdgeOne 拦截（HTTP 567） | https://unibot.unitree.com/leaderboard.html |
| S6 | 提交模板仓库（README / example_env / policy.web_policy） | https://github.com/unitreerobotics/unibot_submission |
| S7 | UniBot-V1 数据集集合（32 任务） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| S8 | 示例数据集（G1_Dex1_HangCup；meta/info.json 与数据卡） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup |
| S9 | UnifoLM-WLA-1.0 项目页 | https://unigen-x.github.io/unifolm-wla.github.io |
| S10 | UnifoLM-WLA-1.0 仓库（LoRA/微调/模型服务） | https://github.com/unitreerobotics/unifolm-wla |
| S11 | UnifoLM-WLA-1.0-Base 权重（Apache-2.0） | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base |
| S12 | 机器人动作/状态/统计处理规范（54 维动作、60 维状态、chunk=30） | https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md |
| S13 | 腾讯新闻：赛事启动与 5 类泛化 | https://news.qq.com/rain/a/20260710A09S2Q00 |
| S14 | Kinetic Blocks 数据汇总（169h / 33,276 eps / Apache-2.0） | https://kineticblocks.com/open-data/unitree-unibot-v1-challenge |
| S15 | Superdata：数据集 2026-10-15 开源 | https://superdata-robotai.com/datasets/unibot-v1-challenge/ |
| S16 | HABIT：人类共处操作数据集与行为 | https://arxiv.org/abs/2606.31682 |
| S17 | ReflexShield：proprio 交互信号 + 冻结策略上的柔顺混合 | https://arxiv.org/abs/2612.16264 |
| S18 | Pass-Critic：部署期阶段语义批判器 | https://arxiv.org/abs/2612.05317 （代码 https://github.com/dreamkeeperhu/Pass-Critic） |
| S19 | CDS：flow-matching 空间的可复用测试时转向 | https://arxiv.org/abs/2611.39249 |
| S20 | VESPER：VLM 的人身安全停机判断基准 | https://arxiv.org/abs/2612.00917 |
| S21 | DemoShift-Bench：五类分布偏移 | https://arxiv.org/abs/2612.08887 |
| S22 | REUSE：抓取-用途一致性与重抓 | https://arxiv.org/abs/2612.16579 |

---

## 附录 A：数据集 ↔ 评测 API 差异映射总表（本轮核心工程产物）

| 项 | 数据集（训练） | 评测 API（推理） | 差异处理 |
|---|---|---|---|
| 相机名 | `head_stereo_left/right`、`wrist_left/right` | `cam_left_high/right_high/left_wrist/right_wrist` | 建立映射表 + camera ID embedding + 单路 dropout + 视角增广 |
| 相机编码 | AV1 视频（解码帧） | **JPEG q95 4:4:4** | 训练期 JPEG 复刻增广（离线预编码亦可） |
| 分辨率 | 480×640 | 原生 480×640，`image_resize` 可改 | 固定训练分辨率 + 随机缩放增广；提交时声明与训练一致 |
| 时序 | 逐帧 30fps | 由 `obs_delta_indices` 声明；每多一帧多付一份 JPEG | **图像只取 [0]**，状态取 [-4,-2,0] |
| 动作（双臂） | `action.left_arm/right_arm`（7+7，关节角） | `ee` 模式：EE base 位姿 6+6 | **选 ee 模式**，内部相对量 → 绝对目标；或退回 joint 模式（更简单，作为备份） |
| 动作（夹爪） | `left/right_gripper` 1 通道，5.5(open)→0(close) | `action.left/right_gripper` 1 通道 | 直通；二值化 |
| 动作（底座） | `action.pivot[7]` = vx,vy,angle_z,pivot_3..5,height | `action.pivot[7]`（同名同维） | 直通；pivot_3..5 语义待核，先置 0 或按数据集原值 |
| 动作（腰/躯干/腿） | 有（lower_body 15、torso、leg 6+6） | **无对应动作键** | 训练时 mask=0；动作专家的对应输出丢弃 |
| 状态（IMU） | 官方 WLA 60 维含 base 惯性 6 维 | **API 不提供** | mask=0；REZ 用指令残差替代 |
| 状态（腿/腰） | 独立字段 | 合并在 `lower_body[15]` | 拆分映射；腿序 hip_pitch,hip_roll,hip_yaw,knee,ankle_pitch,ankle_roll |
| 状态（EE 旋转） | 6D / rpy | rpy（README） | 转换后填入；训练期统一到 6D |
| 语言 | 任务名 | 自然语言指令（每集固定） | 离线生成同义改写；episode 内不变 |
| 夹爪/手型 | Dex1 两指 | Dex1 两指 | 一致（灵巧手槽位 mask=0） |

## 附录 B：创新点清单摘要（与想法区一致）

| ID | 点 | 状态 | 一句话 |
|---|---|---|---|
| I1 | REZ 指令残差哨兵 | 保留·升级 | 无失败数据/无 IMU/无力触觉下，唯一的零训练真机外部扰动信号源 |
| I2 | YIELD-P 会话内个性化让行 | 新增 | 3 个标量、episode 内自适应，把"个性化交互"落到人扰分支 |
| I3 | human-present 共训 | 新增 | 把让行行为从规则下沉到权重（数据不可得则删除） |
| I4 | HARDEN 接口硬化 | 新增 | JPEG/相机/预热/端口/看门狗/延迟统计：唯一确定性收益 |
| I5 | 原语库 7→2+1 | 保留·降级 | 少即是多：REGRASP / REAPPROACH / YIELD-P |
| I6 | 32 份阶段图 + 探针 | 剪（降级为通用四阶段） | MVP 禁止未验证复杂度 |
| I7 | 本地 3B VLM 验证器 | 剪 | 延迟尖峰，第 2 轮用更小分类头替代 |
| I8 | CLEAR / RESET | 剪 | 步数代价与越界风险 |
| I9 | K 候选 + 世界模型 | 长线·降级 | 第 2 轮，限 1–2 关键阶段 |
| I10 | CDS 式测试时转向 | 长线·新增 | 个性化第二通道；合规风险需备解释 |
| I11 | 阶段语义批判器 | 长线·新增 | 第 2–3 轮，+15 分证据 |
| I12 | 动态区域预测预判人 | 长线·新增 | 第 3 轮，ER-Flow 已开源 |
| I13 | 抓取-用途一致预判 | 长线·新增 | 第 3 轮 |
| I14 | 封闭边缘部署/隐私 | 保留·降级 | 作为默认配置，不再作为卖点 |
| I15 | 社会影响审计包 | 新增 | 让社会性可测、可调参、可叙事 |

---

**结论**：SOC-MVP 的赌注不是"更聪明的模型"，而是"**在最容易被忽略的地方（接口）与最容易被放弃的地方（人扰轴）各拿一点确定收益**"。第一个实验不是训练，而是 **E0/E1：把接口对齐与 JPEG 增广做对**——因为在这一赛道，它比任何模型创新都更可能是榜首与普通队伍的差距所在。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 第 1 轮（本轮）· 灵感驱动研究日志：从"大而全的 CARE-LOOP"收缩为"SOC-MVP"

## 0. 本轮结论（先给答案）

三个随机灵感词（个性化交互 / 社会影响 / 最小可行产品）不是让我加功能，而是逼我**做一次硬收缩 + 一次事实纠错**：

- **最小可行产品** → 上一轮 CARE-LOOP 是 7 个修复原语 + 32 份阶段图 + 阶段探针 + 本地 VLM 验证器的"完整平台"，那是 4 周计划，不是 MVP。本轮砍成 **1 个检测器 + 2 个修复原语 + 1 个让行行为 + 1 套接口硬化**，两周可交付、可回滚、每一步都有 kill criterion。
- **个性化交互** → 赛事里没有"用户画像"这种个性化素材；唯一可个性化的对象是**与机器人共处的人**（人扰轴）以及**指令本身**。本轮把个性化限定为**会话内（episode 内）在线个性化**：让行的退让距离/时长/速度按人的实时反应自适应；**不做**跨端口、跨 episode 的在线学习（规则要求端口状态隔离，评测期自适应也有可信度风险）。
- **社会影响** → 人为干扰轴本质是**社会适应评测**，而官方 32 任务数据全部是"无人场景"，人扰轴必然 OOD。本轮新增一条此前完全缺失的数据线：**human-present 共训**（HABIT：10K episodes / 160h / 60 tasks，论文明确指出"只用机器人数据训练不会产生让行行为"）。
- **事实纠错**（本轮新核实，直接推翻上轮三处表述）：
  1. 评测动作空间不是"双臂 14 维 / EE 6D + 夹爪"，而是 **双臂 + 双夹爪 + `action.pivot[7]`**，其中 `pivot = [vx, vy, angle_z, pivot_3..5, height]`，**底座线速度与偏航率可控**（可"挪身让行/转位取视角"）。
  2. 观测里**没有 IMU/基座惯性**，上轮"失败可从内部信号全面检测"需要改写成"以指令-观测残差为主"。
  3. 传输层是 **websocket + msgpack，图像走 JPEG(q=95, 4:4:4) 有损编码**；动作 chunk 长度由 metadata **全局固定**，不能按阶段动态改变。
- **基座换代**：官方已开源 **UnifoLM-WLA-1.0**（6B、~2500h、64 任务含 54 桌面任务、G1 真机、Apache-2.0、2026-09-28 发布权重 + LoRA/全参微调代码 + Unitree 专用 msgpack 模型服务）。上轮押的 UnifoLM-VLA-0 降级为备选。

**一句话押注：用「官方基座 + 接口硬化 + proprio 指令残差哨兵 + 两个最小修复原语 + 会话内个性化让行 + human-present 共训」这一最小可行组合，把 25% 量级基座推到 33–38% 区间，并优先夺回人扰轴。**

---

## 1. 检索日志（检索日期均为 2026-12-12）

| 目标 | 动作 | 结果 | 来源 |
|---|---|---|---|
| 赛事主页 | webfetch `unibot.unitree.com/` | 32 任务 / 3.2 万演示 / 169h / 5 类泛化；榜单"Coming Soon" | [S1] |
| 挑战页 | webfetch `challenges.html` | 任务集口径一致；规则仍指向飞书（登录墙）；提交流程：注册→提交模型信息→预约时段→本地部署 API→真机评测→实时上榜 | [S2] |
| 榜单页 | webfetch `leaderboard.html` | 只有表头与"即将发布" | [S3] |
| 运行记录页 | webfetch `runs.html` | 支持按用户/模型/任务筛选、看完整评测视频；当前无数据 | [S4] |
| 站点直连 | curl 三个页面 | 全部 **HTTP 567**（TencentEdgeOne 拦截），脚本/JSON 均取不到 → 公开榜单与 per-task 结果**不可核实** | [S5] |
| 提交模板 | git clone `unibot_submission` + 读 README/`example_env.py`/`policy/web_policy.py` | 完整接口契约（见 §2 F-N1…F-N5、F-N11、F-N12）；最近提交 2026-08-21 "version 2, support observation-based frame-skipping stacking, image scaling at the test end, and modifies the serialization method before image transmission" | [S6] |
| 数据集集合 | HF API collection | 32 个任务仓库，任务名全表；`G1_Dex1_*` 命名 | [S7] |
| 数据集样例 | 读 `meta/info.json` + 数据卡 | HangCup 1043 ep / 194,564 frames；PlugCharger 1022 ep / 463,451 frames；30fps；LeRobot v3；AV1；**license apache-2.0**；Dex1 夹爪 1 通道，**范围 5.5→0，open→close**；动作/状态字段全表（见附录 A） | [S8] |
| 官方基座 | HF 模型列表 + 项目页 + README + 两份技术文档 | UnifoLM-WLA-1.0-Base（6B, apache-2.0, 2026-09-28）、ER-1（Qwen3-VL-4B）、ER-Flow（动态区域预测 + 离散动作）；**54 维统一动作 / 60 维统一状态 / 默认 chunk=30 / 相对 EE 动作 / 全局统计 / LoRA 与全参微调脚本 / Unitree 模型服务** | [S9][S10][S11][S12] |
| 中文报道 | DuckDuckGo 检索 | 多源一致：32 任务、32,000 样本、169h、DAPTO 2、5 类泛化、按平均成功率+步骤分排序；数据集 2026-10-15 开源 | [S13][S14][S15] |
| 人机共处数据 | arXiv 2606.31682 (HABIT) | 10K+ episodes / 160h / 60 tasks；Collaborator/Coworker/Supervisor 三角色；**仅机器人数据训不出 yielding**，human-present 数据可诱发让行/手势 grounding，并可快速适配新 HRI 任务。⚠ abs 页未给出可下载仓库链接 → 可获得性待核实 | [S16] |
| 柔顺安全层 | arXiv 2612.16264 (ReflexShield) | 冻结名义策略 + 学习安全层；**从 proprio 历史估计 7 维交互信号**、预测逐关节 action-authority 系数、与放松目标混合；实现"手臂沿受力方向让位"与"受击后恢复" | [S17] |
| 部署期批判器 | arXiv 2612.05317 (Pass-Critic) | 阶段语义四分类（Progressing/Premature/Redundant/Infeasible），仅放行 Progressing，其余触发带上限重试；π0.5 **+15.0 分**；跨 episode 记忆再 +2.1（59.0→61.1） | [S18] |
| 测试时转向 | arXiv 2611.39249 (CDS) | 在 flow-matching 动作表示空间学可复用"转向方向"，推理时由**人或 VLM 指定目标位置**来选择方向；LIBERO 3.7–7.8×，RoboLab-120 相对 +25%，真机 Franka 32%→79% | [S19] |
| 安全停机判断 | arXiv 2612.00917 (VESPER) | 458 段"人突然进入危险区"视频；20 个 VLM **普遍无法正确决定继续还是停下**（安全应优先于指令） | [S20] |
| 分布偏移 | arXiv 2612.08887 (DemoShift-Bench) | 5 类 shift 下策略平均掉 **12–14 个点**；普遍仍不会"重复任务、避碰、变速" | [S21] |
| 抓取-用途一致性 | arXiv 2612.16579 (REUSE) | 先判"当前抓取是否适配后续用途"再决定重抓：成功率从 ~50% 提到 89.7–99.7% | [S22] |

> 榜单仍不可读，因此"榜首成功率不到 30%"继续作为 **工作假设 A1**，全部增益推算都做敏感性分析。

---

## 2. 事实账本（本轮新增 / 纠正）

### 2.1 新增已核实事实

| # | 事实 | 来源 |
|---|---|---|
| F-N1 | 评测动作键：双臂（joint 7+7 或 EE 6+6，二者互斥）+ 双夹爪 1+1 + **`action.pivot[7]`**；数据集 `action.pivot` 语义 = `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]` → **底座线速度、偏航率与高度指令可控** | [S6][S8] |
| F-N2 | 评测观测键：4 路相机（`cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`，原生 480×640×3）+ 双臂关节 + 双 EE(base 系 xyz+rpy) + 双夹爪 + `lower_body[15]` + `language`；**不含 IMU / 基座惯性 / 全局位姿 / torso / 腿独立字段** | [S6] |
| F-N3 | `lower_body[15]` = 双腿 12 关节（hip×3, knee, ankle×2 ×2）+ 腰 yaw/roll/pitch → 腰部姿态可观测，**可做运动学自洽性校验** | [S8] |
| F-N4 | 传输层：websocket + msgpack；图像 **JPEG(q=95, subsampling=0) 有损**；浮点/整型数组无损原始 buffer；一连接一请求一响应；握手先推 metadata；提供 `/healthz` 存活探针 | [S6] |
| F-N5 | `action_chunk_size` 为 metadata 全局固定值，评测端按 `(T_a, …)` 校验形状 → **chunk 长度不能按阶段动态切换**；且每次调用返回的 T_a 步会被**全部执行**后再回调 | [S6] |
| F-N6 | N 个机器人、随机顺序、每个机器人固定连一个端口；需从 **8765 起连续暴露 N 个端口**，端口数必须与机器人数精确相等；可"一进程一端口"或"共享后端 + 端口分发"；**每端口状态隔离、reset 与历史不得共享** | [S6] |
| F-N7 | 组委会会综合 per-step 延迟、延迟波动、动作统计规律性判断结果可信度 | [S6] |
| F-N8 | 官方基座 **UnifoLM-WLA-1.0**：6B、~2500h、64 任务（54 桌面 + 10 全身）、支持两指夹爪与多款五指手、G1 真机演示、Apache-2.0；2026-09-28 发布 Base 权重 + 微调代码；另发 ER-1（Qwen3-VL-4B）与 ER-Flow | [S9][S10] |
| F-N9 | WLA 统一动作 **54 维**：EE 相对位姿（xyz + 旋转矢量，**相对当前 EE**）、夹爪、灵巧手、腰、躯干、基座 vx/vy、基座 ω_z、基座相对位姿、高度、双腿；统一状态 **60 维**，其中 `[41:47]` 是**基座惯性（重力方向 + 归一化角速度）**；默认 `chunk_size=30`（≈1s@30fps）；统计用全局 mean/std 或 minmax_q | [S12] |
| F-N10 | 官方提供：整模型微调（冻结 VLM、只训 action expert + state projector，**默认单卡 24GB**）、LoRA（VLM 与 action head 可独立开启，r=16）、`model_server/action_server_wbc_msgpack_unitree.py`（Unitree websocket/msgpack 模型服务）、`unifolm_wla_action_adapter.py`（观测/动作协议适配） | [S10][S11] |
| F-N11 | 数据集 Apache-2.0、LeRobot v3、AV1、30fps；Dex1 夹爪 1 通道，5.5(open)→0(close)；动作含 `base_command[4]=vx,vy,angle_z,height` 与 `pivot[7]` | [S8] |
| F-N12 | 评测流程：邮件注册 → 提交模型信息 → 预约时段 → 本地部署 observation→action API → 评测系统自动连入真机 → 成功率/步骤分自动计算并实时上榜 | [S2] |

### 2.2 对上一轮（v1）的纠正

| 上一轮表述 | 本轮纠正 | 影响 |
|---|---|---|
| "state 23 维；action joint 14 维或 EE 6D" | 真实接口：双臂 + 双夹爪 + `pivot[7]`；obs 含 EE-in-base(6×2)、lower_body(15)，**不含 IMU** | "力/触觉缺失"的结论仍成立，但"可用内部信号"必须落到**指令-观测残差**而非基座惯性 |
| "chunk=16, overlap=8，按阶段动态" | `action_chunk_size` 全局固定、每块全执行 → 只能全局选 T_a；"重叠"无接口意义 | 延迟-开环权衡变成一个**全局超参**，必须 A/B（8/16/30） |
| "数据集 head_stereo_* ↔ 评测 cam_*_high 视角近似对应" | 命名差异确认；且**传输是 JPEG 有损**、数据集是 AV1 → 双重域差 | 必须做 JPEG 复刻增广，否则基线白丢分 |
| "本地 VLM 验证器（3B）做失败诊断" | 与 MVP 冲突、且增加延迟尖峰 | **剪**，第 2 轮再议 |
| "UnifoLM-VLA-0 为主基座" | 官方更新更强且**自带微调/服务代码**，许可清晰（Apache-2.0） | 换基座，MVP 才成立 |

### 2.3 仍是未知（下一轮优先问组委会/在本地复核）

- 步骤分公式、单集时限、每轮评测任务数与重复次数、是否允许多次提交。
- `action.pivot` 中 `pivot_3..5` 的确切语义（基座额外自由度？腰？占位？）→ 直接决定"让行时能否用底座横移"。
- 评测端 `cam_left_high` 与数据集 `head_stereo_left` 的**物理安装差异**（俯仰/外参）。
- 人为干扰是脚本化还是自然发生；是否允许接触；是否记录碰撞。
- 外部数据/模型使用规则（是否允许 HABIT 等第三方数据共训）；评测数据能否用于阈值标定。
- 端口数 N 的确切值（示例 N=3）。

---

## 3. 本轮假设（全部可证伪）

| # | 假设 | 依据 | 证伪方式 | 不成立时怎么办 |
|---|---|---|---|---|
| H1 | 接口隐性损失（相机命名 + JPEG 伪影 + 端口/延迟抖动）≥3–6 个成功率点 | F-N1…F-N5 | 离线：同一 checkpoint 在 clean vs JPEG(q95) vs 视角扰动图像上的动作误差差值 | 增广收益归零，预算转给共训 |
| H2 | **proprio 指令残差**能以 AUROC≥0.8、FAR≤5% 检测"人为推/挡/物体被推走" | ReflexShield 用 proprio 历史估计交互信号并做柔顺混合 [S17]；残差基线可由数据集自算 | 离线：在数据集上注入物体位移/遮挡/动作噪声扰动，测 AUROC | 退回"纯视觉 + 动作一致性"哨兵 |
| H3 | **会话内个性化让行**优于固定让行：干扰后成功率 +5–10 点 | HABIT 证明人态数据能诱发让行 [S16]；VESPER 证明通用 VLM 不能独立做安全仲裁 [S20] | 真机脚本化推/拍/挡对照 | 固定退让 + 硬安全规则 |
| H4 | **human-present 共训**补人扰轴：人扰轴 +8–20 点，其他轴不劣化 | [S16] | 留一轴消融 | 数据不可得则改为自采 50 条脚本化人扰片段 |
| H5 | T_a=30（官方默认）在严格 request-response 下优于 T_a=8 | F-N5：推理延迟只在每次回调时产生，单位步时延 = (infer+net)/T_a | 离线 chunk rollout 误差 + 真机 A/B | 取 16 折中 |
| H6 | 榜单侧"社会影响"不直接计分，但它**可作为调参代理指标**并形成叙事差异化 | S2/S3：排序只有成功率 + 步骤分 | 无需验证，作为设计选择 | 仍保留审计日志（成本极低） |

---

## 4. 创新点清单（迭代版 v2：沿用 + 修剪 + 新增）

> 状态含义：**保留·升级** / **保留·降级** / **新增** / **剪** / **长线**。每项含动机、与现有方案差异、可行性、资源、落地步骤、风险。

| ID | 创新点 | 动机 | 与现有方案的差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|---|
| I1 | **REZ 指令残差哨兵**（臂关节残差 / EE-运动学自洽残差 / 夹爪-物体耦合残差） | 需要零失败数据、零额外感知即可判"人推了我 / 物体被挪走 / 自己没抓稳" | 常规方案用视觉人检测器（假阳性高、受视角遮挡）或专用失败分类器；本项只用"我发的指令 vs 我收到的状态"，基线分布直接来自数据集 | 高：纯统计量 + 分位数阈值；F-K 残差需 G1 臂 FK（可用简化连杆） | 低：CPU + 1 人日 | ①在数据集上按"上一动作 vs 下一状态"复算残差分布 ②构造合成扰动正样本 ③conformal 定阈 ④接入运行时 | 控制器跟踪滞后混淆残差 → 必须用同源数据标定；阈值需保守 | **保留·升级（本轮主力）** |
| I2 | **YIELD-P 会话内个性化让行**（退让距离/时长/速度按人的反应 EMA 更新） | "个性化交互"在无用户画像的比赛里唯一落点是"与人共处的风格"；固定退让在人反复伸手时会显得"鲁莽" | 现有做法：固定安全行为树 / 纯 RL 让行；本项把"人是否继续靠近"作为在线反馈，做有界参数自适应（不含学习权重） | 中高：参数只有 3 个，EMA 更新 + 硬安全规则；不触碰权重 | 低 | ①定 4 级退让阶梯 ②用手部光流趋势估计"人是否继续靠近" ③episode 内 EMA ③真机脚本化对照 | 人手检测在腕部视角下不稳 → 退回固定阶梯 + 视觉检测兜底 | **新增** |
| I3 | **human-present 共训（HABIT 路线）** | 官方数据全是无人场景，人扰轴必 OOD；论文明确"机器人数据训不出让行" | 常规方案：只做视觉增广/RL；本项把社会行为**下沉到策略权重** | 中：需数据可得（⚠ 论文 abs 页未给下载链接）+ 机器人形态不匹配（HABIT 非 G1）→ 只能走"行为先验 + 形态无关表征"的弱迁移 | 数据（160h 级）+ 算力（与主训练同量级） | ①核实数据可获得性 ②筛"让位/避让/交接"子集并做形态无关化（只留视觉语义 + 粗动作） ③与 32 任务混合 co-train，权重 5–15% | 数据不可得/形态不匹配 → 收益归零；共训也可能稀释主任务 | **新增（风险最高，收益路径最清晰）** |
| I4 | **HARDEN 接口硬化套件** | 榜首 <30% 的赛道里，接口/JPEG/相机错配造成的白丢分可能与模型差距同量级；而这是**唯一 100% 确定性的收益** | 常规方案：把接口当"包装"；本项把接口当一等公民：JPEG 复刻增广、相机名与视角对齐、预热、限流、端口扇出、看门狗、延迟与载荷统计 | 很高：全部是工程 | 极低（1–2 人日 + 0 算力） | ①离线复刻 JPEG(q95,4:4:4) 与 cv2.resize 行为做增广 ②建立相机映射表 ③预热 + 常驻池 ④N 端口压测 | 增益可能比想象小（H1 若被证伪） | **新增（第一个做，最低风险）** |
| I5 | **最小修复原语库：7 → 2 + 1** | MVP：原语越多越难标定、越难验证、越容易越界 | 常规：多原语 + 规则选择器 | 高 | 低 | 只保留 REGRASP / REAPPROACH，加 YIELD-P 作人扰分支 | 覆盖面窄 → 漏检类型无法恢复 | **保留·降级** |
| I6 | 32 份阶段图 + 阶段探针 | 阶段化协调有正面证据（上轮 [S14]） | 但人工成本高、探针 F1 未验证，违反 MVP | 中 | 高（16h 人工 + 训练） | 本轮**只做通用四阶段**（approach/contact/transport/release）作为注释与日志维度，不训练探针 | 分支判别粗 | **剪（降级为通用四阶段）** |
| I7 | 本地 3B VLM 验证器 | 未知失败诊断 | 增加延迟尖峰与显存占用，MVP 不允许 | 中 | 中 | 第 2 轮再评估（可换更小的分类头） | 延迟尖峰被组织方关注 | **剪** |
| I8 | CLEAR / RESET 原语 | 清障、复位 | 步数代价高、易二次破坏、语义越界（移走干扰物可能改变任务） | 中 | 低 | 第 3 轮 | 步骤分与安全 | **剪** |
| I9 | 关键阶段 K 候选 + 世界模型打分 | 长程选择的显式推断 | 本轮预算不足 | 中 | 高（推理 ×K） | 第 2 轮（限 1–2 个关键阶段、候选 ≤3） | 延迟 | **长线·降级** |
| I10 | **CDS 式测试时转向**（动作表示空间的固定"转向方向"，由人或 VLM 指定目标） | 个性化交互的另一条通道：把"换目标/换路线"变成可控偏置而非重训 | 现有方案多是重训或提示工程；CDS 无权重更新、可复用方向、真机 32%→79% | 中：需在 flow-matching 动作空间里学方向（可从数据集自监督得到若干方向） | 中（训练+算力） | 第 2 轮：先做 3 个方向（绕行/换手/放回） | **合规风险**：可能被判"第二策略" → 必须备好"仅做动作后处理偏置"的合规解释与关闭开关 | **长线·新增** |
| I11 | 阶段语义批判器（Pass-Critic 式） | "一个错阶段的 chunk 就能葬送整集"，+15.0 分证据 | 上轮只做"检测失败→修复"，没有"拒绝坏 chunk" | 中 | 中高 | 第 2–3 轮：先做四分类（Progressing/Premature/Redundant/Infeasible）的轻量版 | 需候选采样 → 延迟 | **长线·新增** |
| I12 | ER-Flow 式"未来动态区域预测"预判人从哪边来 / 物体会不会掉 | 人扰轴若能**提前 0.5–1s** 预判，反应质量质变 | 现有：纯反应式让行 | 中：ER-Flow 已开源（动态区域 token） | 中高 | 第 3 轮 | 推理成本 | **长线·新增** |
| I13 | REUSE 式"抓取是否适配后续用途"预判 | 多任务里"抓错但抓住了"是隐性失败 | 现有：重抓靠失败检测 | 中 | 中 | 第 3 轮 | 用途标签获取成本 | **长线·新增** |
| I14 | 封闭边缘部署与隐私 | 端口隔离 + 不落盘原图 | 上轮把隐私当卖点 | 高 | 低 | 保留为默认配置 | 无 | **保留·降级（不再作为卖点）** |
| I15 | **社会影响审计包**（让行次数、碰撞代理、恢复延迟、人机距离代理的逐集日志） | 榜单不测社会性，但社会性决定人扰轴得分与叙事差异化；没有日志就只能盲调 | 常规：只看成功率 | 高 | 极低 | ①定义 5 个可从现有观测/动作算出的代理量 ②逐集落 CSV | 代理指标与真实碰撞的相关性未验证 | **新增** |

### 4.1 裁剪记账（相对上一轮 v1）

| 组件 | v1 计划 | 本轮 | 理由 |
|---|---|---|---|
| 阶段图（32 份） | 人工 16h + 探针训练 | **删**（只留通用四阶段） | MVP 禁止未验证的复杂度；阶段化证据可第 2 轮低成本补 |
| 阶段探针 | 必做 | **删** | 若 REZ 成立，它已提供阶段无关的异常信号 |
| 本地 VLM 验证器 | 可选 3B | **删** | 延迟尖峰 + 显存；第 2 轮以更小分类头替代 |
| 修复原语 | 7 个 | **2 + 1** | 每多一个原语，标定与越界风险线性上升 |
| 人扰让行 | 固定行为树 | **个性化 EMA 阶梯** | 本轮灵感词落点；且 VESPER 表明"固定安全"不够，要会读人 |
| 数据 | 仅官方 32 任务 | **官方 + human-present 共训** | 人扰轴的结构性缺口 |
| 基座 | UnifoLM-VLA-0 | **UnifoLM-WLA-1.0** | 官方、同硬件、开源许可、附微调与服务代码 |
| 接口 | 备注级 | **一等公民（I4）** | 唯一确定性收益来源 |

---

## 5. 定量直觉（分轴，非承诺）

基座 p=0.25（A1）。残差哨兵灵敏度 d、修复转化 q、误触发 a：

\[
p' \approx p + (1-p)\,d\,q - p\,a\,(1-q)
\]

取 a=0.05：d=0.5/q=0.25 → 33.6%；d=0.6/q=0.3 → 37.7%；d=0.7/q=0.3 → 39.2%。误报是隐形大头：a=0.20 时基准场景从 37.7% 掉到 34.2% → **阈值必须保守，宁可漏检不可乱触发**。

分轴预期（等权假设，实际权重未知）：

| 轴 | 基座（估计） | 本轮手段 | 预期 | 整体贡献 |
|---|---|---|---|---|
| 位置偏移 | 30% | REZ + REAPPROACH | 38% | +1.6 |
| 干扰物 | 25% | REZ + REAPPROACH（不清物） | 33% | +1.6 |
| 背景变化 | 35% | 增广 + HARDEN | 41% | +1.2 |
| 未见物品 | 15% | REZ + REGRASP（弱） | 23% | +1.6 |
| 人为干扰 | 10% | **共训 + YIELD-P + REZ** | 35% | +5.0 |
| 合计 | 25% | | **34%** | +9 |

再加上接口硬化的确定性收益（+2–4，若 H1 成立），落在 **33–38%**。步骤分代价：约 35% 的 episode 触发 1 次恢复，每次 +8–15% 步数 → 平均 +3–5% 步数 → 若步骤分线性则代价 3–5 分；榜单先比成功率，这笔交易值得。

一个容易被忽略的收益：**失败早停**。评测端不提供"结束 episode"的接口，失败后只能把时限耗满 → 步数分被拖垮。REZ 触发后尽快做一次最小修复（哪怕失败）比"僵住不动耗到超时"在步数分上更划算。

---

## 6. 本轮押注

**押注**：SOC-MVP —— 官方基座（UnifoLM-WLA-1.0 LoRA）+ 接口硬化 + REZ proprio 残差哨兵 + 2 个修复原语 + 会话内个性化让行（+ 人类共处共训作为长线）；两周内交付第一个可提交版本。

**当前最值得押注的创新点**：**REZ 指令残差哨兵（I1）+ HARDEN 接口硬化（I4）**——前者是唯一能在"没有失败数据、没有力/触觉、没有 IMU"的约束下拿到真机外部扰动信号的零训练方法，后者是唯一 100% 确定性的收益来源。
<!-- IDEA:END -->