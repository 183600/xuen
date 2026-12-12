# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# SOC-PCS v2：感知-协同外挂栈（在 SOC-MVP v1 执行器之上）

> 继承 v1：执行器 = UnifoLM-WLA-1.0-Base + LoRA（ee 模式，21 维 API 输出 = EE 6+6 + 夹爪 1+1 + pivot[7]）；REZ 哨兵、2+1 修复原语、YIELD-P、HARDEN 接口硬化、端口扇出与看门狗全部保留。本轮新增三层零/低训练外挂 **PCS = VIRT-SENS + OV-LEDGER + BIMAN-LOCK（含 REACH-BASE / HOLD-TAIL）**及其标定/验证设施。所有外部信息检索日期 2026-12-12；沿用 v1 事实编号（F-N1…F-N12），新增 F-N13…F-N16。

---

## 0. 版本不变量与新核实事实

**不变量（本轮所有设计不得违反）**：
1. 接口键与形状以 v1 附录 A 为准（4 相机 JPEG q95 4:4:4 / 双臂 EE 6+6 / 双夹爪 / pivot[7] / 语言单 str）。
2. **chunk 全执行**："index 0 is executed first, then the rest in order, until the evaluator calls get_action again" [S6']（F-N14）→ 一切反应式干预的延迟下界 = T_a 步。
3. 端口数 = 机器人数 N，8765 起连续；每端口状态隔离（reset/历史不共享）[S6']。
4. 组委会审查 per-step 延迟、波动与动作统计规律性 [S6'] → 任何模块不得引入延迟尖峰或异常动作分布。
5. 单 policy 类；无跨 episode/跨端口学习；每模块带 kill-switch（L 阶梯可降级）。

**新核实事实**：

| # | 事实 | 来源 |
|---|---|---|
| F-N13 | 语言指令为英文示例（"move the block to the target position."）、整集不变 | [S6'] |
| F-N14 | chunk 全执行语义原文确认（反应式干预延迟下界 = T_a 步） | [S6'] |
| F-N15 | 榜单/运行记录仍 Coming Soon（A1 未核实） | [S3'] |
| F-N16 | 上轮账本抽查通过（ReflexShield/REUSE 复核一致）；HABIT 无公开仓库 | [S17][S22][N15] |

## 1. PCS 总架构

```
                      ┌──────────── 评测端（真机 ×N，端口 8765+i） ────────────┐
                      │ obs: 4×cam(JPEG) + 双臂关节 + 双EE + 双爪 + lower_body │
                      └───────────────┬──────────────────────────────────────┘
                                      │ websocket+msgpack（一请求一响应，chunk 全执行）
┌─────────────────────────────────────▼────────────────────────────────────────────┐
│ EXECUTOR（唯一 policy）UnifoLM-WLA-1.0 + LoRA → 原始 chunk(T_a=30, 21 维)         │
└───────────────┬──────────────────────────────────────────────────────────────────┘
                │ 原始 chunk（返回前整形）
┌───────────────▼──────────────────────────────────────────────────────────────────┐
│ BIMAN-LOCK 约束整形层（零训练几何，可整体关闭）                                    │
│   ①共持段相对位姿刚体投影 ②chunk 自碰前瞻缩放 ③REACH-BASE 门控（默认关）           │
│   ④HOLD-TAIL 相位条件视界（默认关：高风险段 活动16+保持14）                        │
└───────────────┬──────────────────────────────────────────────────────────────────┘
                │ 整形后 chunk → 评测端执行 T_a 步后才回调
┌───────────────▼──────────────────────────────────────────────────────────────────┐
│ VIRT-SENS 软件定义传感器层（回调时计算，零训练）                                   │
│   S1 关节残差 · S2 EE-FK 自洽残差 · S3 腕部附着 · S4 跨视角共视一致 · S5 chunk-预言 │
│   2-of-k 融合仲裁 → 分型 → YIELD-P / REGRASP / REAPPROACH / SOFT 降速             │
└───────────────┬──────────────────────────────────────────────────────────────────┘
                │ 异步（不占关键路径）
┌───────────────▼──────────────────────────────────────────────────────────────────┐
│ OV-LEDGER 侧车线程：量化 OV 检测器 → 场景账本（track/bbox/类别锚定）               │
│   → 逐回调差分（TARGET_MOVED/NEW_OBJ/TARGET_LOST/IN_GRIPPER）→ 喂仲裁与修复        │
└──────────────────────────────────────────────────────────────────────────────────┘
```

**Kill-switch 阶梯（提交顺序 = 降级顺序的逆）**：L0 基座 → L0.5 +HARDEN → L1 +REZ 单信号 → L2 +VIRT-SENS 融合 → L3 +OV-LEDGER → L4 +BIMAN-LOCK → L5 +YIELD-P/人扰分支 →（长线）共训。

## 2. VIRT-SENS：把"自己发的指令"当传感器

### 2.1 传感器清单（评测端全部可得，硬件零改动）

| # | 传感器 | 内容 | 触觉/力代理角色 |
|---|---|---|---|
| V1 | 4 路相机 | 头 L/R + 腕 L/R，480×640 JPEG | 外视 + 近接（腕视≈接触通道；[N3] 证明腕视与触觉信息高度可互换） |
| V2 | 双臂关节 | 7+7 | 跟踪误差 = 外力代理 |
| V3 | 双 EE 位姿（base 系） | 6+6 | 残差 = 交互力代理（WrenchVLA"由运动学恢复力"的反向 [N4]） |
| V4 | 双夹爪 | 1+1 | 闭合状态 + 开度 |
| V5 | lower_body[15] | 腿 12 + 腰 3 | S2 自洽性的第三信息源 |
| V6 | 语言 | 单 str（英文） | 目标语义 → OV 词汇表 |
| V7 | **自身 chunk** | 上次返回的 T_a×21 | **模型对未来 1s 的预测 = 内置世界模型**（零训练） |

### 2.2 信号定义（全部零训练；正常分布从数据集复算）

记上次返回 chunk 的 EE 绝对目标序列为 $\{p^*_{t+k}\}_{k=1..T_a}$（base 系），执行滞后 $k_0\approx1$。

- **S1 关节跟踪残差**（步级快照，抓瞬时冲击）：
$$r_1(t)=\max_h\|q^\text{arm}_{t,h}-q^\text{cmd}_{t-k_0,h}\|_2$$
- **S2 EE-FK 自洽残差**（"物理规格能算的就算，只学它留白的" [N5]）：用臂关节 + 腰角（lower_body[12:15]）简化 FK 得 $\hat p^\text{ee}$：
$$r_2(t)=\max_h\|p^\text{ee}_{t,h}-\hat p^\text{ee}_{t,h}\|_2$$
（局限沿用 v1：整机被平移时 base 系 EE 不变 → 不敏感；靠 S1/S5/S4 兜底。）
- **S3 腕部附着残差**（视觉接触代理）：
$$\text{attach}(h)=\mathbb{1}[g_h<\tau_g]\cdot\mathbb{1}[\text{目标 track 在腕视中且随 EE 平移}]$$
随动检验：腕视 track 质心位移与 $\Delta p^\text{ee}$ 的相关系数 >0.7（5 帧滑窗）。**"夹爪闭合但 attach 由真变假" = 滑落/被抽走**；"闭合但从未 attach" = 抓空。
- **S4 跨视角共视一致残差**（零外参标定）：EE 与目标距离 <12cm 时，目标 track 应同时可见于头视与腕视：
$$r_4=\mathbb{1}[\text{head 有 track}]\oplus\mathbb{1}[\text{wrist 有 track}]$$
（⊕=异或异常；只依赖 OV 检测器跨相机 track ID 一致，不需要相机外参。）
- **S5 chunk-预言残差**（chunk 级积分证据）：
$$r_5=\max_{k\in[1,T_a-k_0],\,h}\big\|p^\text{ee}_{t^\text{next},h}-p^*_{t+k,h}\big\|_2$$
语义：模型自己预测的 EE 轨迹 vs 执行后实测轨迹的偏差。无扰动时 = 控制器跟踪误差（数据集可复算基线分布）；物体被挪/人推/滑落时系统性增大。
**定位（诚实版）**：ContactGuard 是"执行前预判"（需训练 latent world model [N1]），ForeAct3D 是"策略内预测头" [N2]；S5 是"执行后审计"——不做预判、只做检测。**步级 vs chunk 级分工：S1 抓瞬时冲击（响应快），S5 抓慢漂移与积分证据（T_a=30 步的证据积分，信噪比高）。**这是 v1 I9（世界模型打分）的零训练替代：先把 S5 做出数，再决定是否值得训练显式预测头。

### 2.3 融合仲裁与分型路由

仲裁律：**类型证据 2-of-k**——残差信号（S1/S2/S5 之一）与类型证据（{S3 attach 变化, S4 共视异常, OV 账本差分}之一）同时越阈才 HARD；单一信号越阈只给 SOFT。SOFT = chunk 运动幅度缩放 λ=clip(1−αs, 0.3, 1)（不动抓取意图）。

| 失败类型（φ 为 MC 估计） | 检测证据（2-of-k） | 响应 | d(v1→v2) | q(v1→v2) | π(v2) |
|---|---|---|---|---|---|
| 抓空（φ=0.30） | S1/S5 & S3=未附着 | REGRASP（账本 bbox 引导重对准） | 0.50→0.60 | 0.27→0.38 | 0 |
| 滑落（φ=0.15） | S3 attach 真→假 & EE 速度沿重力 | REGRASP | 0.50→0.70 | 0.27→0.40 | 0 |
| 物体被挪（φ=0.15） | 账本 TARGET_MOVED & S5 | REAPPROACH（账本 bbox 引导） | 0.50→0.75 | 0.27→0.45 | 0 |
| 人扰（φ=0.15） | S1 & (S5 \| R5 人检测) | YIELD-P（个性化让行） | 0.40→0.60 | 0.25→0.35 | 0 |
| 双臂失协（φ=0.15） | 刚体残差 & 双侧 attach | RESYNC（I21 门控）/SOFT | 0.30→0.55 | 0.27→0.30 | **0.35（预防）** |
| 接近碰撞（φ=0.10） | S1 & 阶段=approach | REAPPROACH | 0.50→0.50 | 0.27→0.30 | 0.20（SOFT 减速预防） |

### 2.4 标定（零失败数据，v1 方法扩展）

1. 从 32 任务数据集按"上一回调 chunk 目标 vs 下一回调状态"复算 S1/S2/S5 正常分布（按任务族分位数，不按单任务调参）。
2. S3/S4 依赖 OV 检测器 → 先在数据集帧离线跑检测器，统计"在持段 attach 真值率 / 近距共视一致率"的正常分布。
3. 正样本：合成扰动（物体平移/消失/干扰物贴图/动作噪声/延迟注入），逐信号与融合后算 AUROC、FAR、检测延迟（E10）。
4. conformal 定阈：正常片段 FAR ≤5%（目标 ≤2%）；HARD 需连续 2 帧或单帧 >3× 分位。

## 3. OV-LEDGER：开放词汇场景账本（异步侧车，关键路径零开销）

### 3.1 侧车时序

```
get_action(obs) ──┬─ 主线程：EXECUTOR → BIMAN-LOCK → 返回 chunk（不含任何 OV 计算）
                  └─ 投递 head L/R 帧 + 语言 → 队列（无界丢弃策略：积压>2 则丢旧）
侧车线程：检测（INT8，~60-120ms）→ 两段式验证（[N7]：检索→top-1 裁剪复验）→ 更新账本 → 事件环形缓冲
下次 get_action：主线程仅读事件缓冲（O(1)，<0.1ms）
```

### 3.2 账本 schema

```json
{
  "tracks": [{"id": 3, "label": "sponge", "anchor": "block",
              "bbox_head_L": [x, y, w, h], "bbox_wrist_R": null,
              "last_seen": 412, "vel": [0.02, -0.11, 0.0]}],
  "target_id": 3,
  "gripper_ids": {"L": 3, "R": null},
  "events": ["TARGET_MOVED{id=3, disp=0.18m}", "NEW_OBJ{id=9, label=unseen}", "TARGET_LOST{id=3}"]
}
```

- 词汇表：32 任务目标物 + 容器 + 常见干扰物（**英文**，F-N13）；由语言解析出的目标名词优先。
- **类别锚定**：未见物体标签 → 与训练物词汇表做 CLIP 余弦最近邻 → `anchor` 字段；用途之一是把语言输入改写为"已知类别短语"（语言锚定，**默认关闭的消融项**——收益不确定，E12 附带 A/B）。
- **两段式**（[N7]）：检索（快）→ 对 top-1 裁剪再验证 → 通过才入账本；NEW_OBJ / TARGET_LOST 事件必须经验证段确认（压假阳性）。

### 3.3 差分规则（每回调一次）

| 事件 | 判定 | 消费者 |
|---|---|---|
| TARGET_MOVED | 目标 track 质心位移 >θ_m（数据集分位）且非随 EE 移动 | 仲裁（"物体被挪"类型证据）+ REAPPROACH 重对准目标 |
| NEW_OBJ | 工作空间出现新 track（验证段确认） | 仅告警（干扰物轴证据）；**不触发清物**（I8 维持剪） |
| TARGET_LOST | 目标连续 3 回调不可见且未在爪 | 仲裁 + 阻止 REGRASP 盲夹 |
| IN_GRIPPER | 目标 track 与夹爪闭合同现 | S3 attach 交叉验证 |

### 3.4 预算

| 项 | 取值 | 说明 |
|---|---|---|
| 模型 | YOLO-World-S / GroundingDINO-T 量化 INT8 | <300MB |
| 频率 | 每回调 1 次（≈每 0.3-1s），4 相机 ~90ms/帧 | 后台线程 |
| 关键路径开销 | **0ms**（只读事件缓冲） | E16 专测 GPU 争用不抬高 p95 |
| 显存 | +~0.3GB（6B fp16 ≈13GB，24GB 卡可行） | 争用则降频/CPU 化 |

## 4. BIMAN-LOCK / REACH-BASE / HOLD-TAIL（协同控制约束层）

### 4.1 共持段相对位姿刚体投影（I18 核心）

触发：双侧 attach=真 且双侧夹爪闭合（共持）。chunk 第 k 步双 EE 目标 $T_L^k, T_R^k$（base 系），共持起始相对位姿 $T_{L\to R}^0=(T_L^0)^{-1}T_R^0$。若
$$d_\text{se3}\big(T_{L\to R}^k,\ T_{L\to R}^0\big)>\varepsilon$$
则投影 follower：$T_R^k \leftarrow T_L^k \cdot T_{L\to R}^0$（leader 保持模型原意图）。

- leader = chunk 前半段位移更大的一侧（默认主手）。
- ε = 数据集双臂任务共持段相对位姿波动的 99 分位（**零标定**；允许翻腕/弯肘类自然变化不误伤）。
- 投影只改 follower 臂 6 维 EE 目标；旋转用 SLERP 限幅（单步 ≤2°）。
- 依据：双臂动作 chunk 集中于观测条件化结构化流形 [N10]；显式协调表示有效 [N8]。

### 4.2 自碰前瞻

简化几何：双臂各 2 胶囊（上臂/前臂，关节角 FK）+ 躯干盒 + 对侧臂。对 chunk 逐步检查最小距离 $d_k$；若 $d_k<d_\text{min}$（0.05m 起步）→ 侵入侧幅度缩放 $\lambda=\text{clip}((d_k-d_\text{min})/\Delta,\,0.3,\,1)$（SOFT 级，不硬改目标）。CPU 微秒级/步。

### 4.3 REACH-BASE（底座-臂协调，默认关）

可达包络 $R_{95}$ = 数据集 EE-in-base 半径 95 分位。chunk 中 EE 目标超 $R_{95}$ → 允许 `pivot.vx, vy` 以 0.3×差值向目标补偿（限幅 ≤ 数据集基座速度 95 分位）；否则把 chunk 基座平移/旋转分量压回数据分布分位内（防基座乱动）。`pivot[3..5]` 语义未明（上轮遗留），恒置 0。**E13 过门后才启用。**

### 4.4 HOLD-TAIL（相位条件开环视界，默认关）

metadata 固定 `action_chunk_size=30`，内容按相位调整：

| 相位 | 判定 | chunk 内容 | 最差干预延迟 |
|---|---|---|---|
| 接近段 | attach=假 且距目标 >15cm | 全 30 步活动 | ~1.0s |
| 接触/运输段 | attach=真 或距目标 <8cm | **前 16 步活动 + 后 14 步保持**（末端目标冻结 + 夹爪保持 + pivot 速度置 0） | **~0.53s** |

代价：保持段浪费步数（步数分）。**E14 通过后才启用**；"保持"是规律动作，不触碰组委会的动作统计规律性审查。

### 4.5 训练期数据增广（LoRA 微调可选项，RoboSTD 路线 [N9]）

对单臂演示做矢状面镜像构造对侧伪演示 + LLM 生成时空协调标注，扩充双臂任务 LoRA 数据（不改动作空间与接口）。

## 5. 预算约束 Monte Carlo（本轮定量核心；代码可在本地复现）

### 5.1 模型

episode：p0=0.25 直接成功；否则抽取失败类型 t（φ 分布）；v2 的预防概率 π_t 直接转成功（零步数成本）；否则每 chunk 以 $a_c=1-(1-a_{ep})^{1/40}$ 出假警报消耗预算（≤2）；真失败被检出（d_t）且预算>0 → 修复成功（q_t）转成功。每次修复/假警报计入步数开销（episode≈120 步）。

### 5.2 代码

```python
import random
TYPES = {  # phi, v1=(d,q,pi), v2=(d,q,pi), v2c=保守, v2n=去账本
 "grasp_miss": dict(phi=.30, v1=(.50,.27,0), v2=(.60,.38,0), v2c=(.50,.30,0), v2n=(.60,.30,0)),
 "slip":       dict(phi=.15, v1=(.50,.27,0), v2=(.70,.40,0), v2c=(.60,.32,0), v2n=(.70,.40,0)),
 "moved":      dict(phi=.15, v1=(.50,.27,0), v2=(.75,.45,0), v2c=(.65,.37,0), v2n=(.50,.27,0)),
 "human":      dict(phi=.15, v1=(.40,.25,0), v2=(.60,.35,0), v2c=(.50,.27,0), v2n=(.60,.35,0)),
 "bump":       dict(phi=.10, v1=(.50,.27,0), v2=(.50,.30,.20), v2c=(.40,.22,.10), v2n=(.50,.30,.20)),
 "bimanual":   dict(phi=.15, v1=(.30,.27,0), v2=(.55,.30,.35), v2c=(.45,.22,.18), v2n=(.55,.30,.35)),
}
EP=40000; CHUNKS=40; BUDGET=2; P0=0.25
def run(ver, a_ep=.02, seed=7):
    rnd=random.Random(seed); succ=rep=fa=steps=0
    for _ in range(EP):
        if rnd.random()<P0: succ+=1; continue
        r=rnd.random(); acc=0
        for k,v in TYPES.items():
            acc+=v["phi"]
            if r<=acc: t=k; break
        d,q,pi=TYPES[t][ver]
        if rnd.random()<pi: succ+=1; continue          # 预防式约束：失败未发生
        budget=BUDGET; a_c=1-(1-a_ep)**(1.0/CHUNKS)
        for c in range(CHUNKS):                        # 假警报消耗预算
            if rnd.random()<a_c:
                fa+=1; budget-=1; steps+=15 if ver=="v1" else 10
                if budget<=0: break
        if rnd.random()<d and budget>0:                # 真失败：检出且预算可用
            rep+=1; steps+=25 if ver=="v1" else 22
            if rnd.random()<q: succ+=1
    return succ/EP, rep/EP, fa/EP, steps/EP
```

### 5.3 实算结果（本机运行，2026-12-12，40000 集/配置）

| 配置（a_ep=0.02） | 成功率 | 相对基座 | 修复/集 | 假警报/集 | 步数开销 |
|---|---:|---:|---:|---:|---:|
| 无修复基线 | 25.0% | — | 0 | 0 | 0 |
| v1（REZ 单信号 + 盲修复） | 34.3% | +9.3 | 0.34 | 0.015 | +8.8 |
| v2c（PCS 保守参数） | 38.9% | +13.9 | 0.38 | 0.013 | +8.4 |
| v2n（PCS 去掉 OV 账本） | 43.6% | +18.6 | 0.41 | 0.013 | +9.1 |
| v2（PCS 全量假设） | 46.9% | +21.9 | 0.43 | 0.014 | +9.6 |

a 敏感性：v1 在 a=0.02/0.05/0.10/0.20 下为 34.3/34.1/34.0/33.7%；v2 全量为 46.9/47.1/47.0/46.7%。**预算=2 下 a 的边际代价 ≤0.6 点**——修正上轮"误报是隐形大头"的判断。

### 5.4 归因与局限

- 收益排序（MC 分解）：**分型 q↑（约 +5~7 点）> 预防 π（约 +4~5）> 融合 d↑（约 +2~3）> 压 a（+0~1）**。资源按此排序投入：先把"有目标修复 + 分型路由"做扎实，融合仲裁其次，压 a 最后。
- v2 全量 vs 保守档差 8 点 → 参数不确定性主导；**对外声索以保守档 38.9% 为下界**，中性档 43-47% 需 E10-E13 实测后替换参数再声明。
- 局限：φ/d/q/π 全为估计；未建模"修复引发二次失败"、人扰轴 episode 级结构、跨轴任务分布差异；E10-E13 的作用就是把估计换成测量。

## 6. T_a / HOLD-TAIL Pareto（带宽沿用 v1 实测：4×cam 240×320 单帧 ≈230KB/回调）

| 方案 | 单步固定成本@20Mbps* | 最差干预延迟 | 步数浪费 | 适用 |
|---|---:|---:|---:|---|
| T_a=8 全活动 | ~36ms | 0.27s | 0 | 带宽富余且人扰轴权重高 |
| T_a=16 全活动 | ~18ms | 0.53s | 0 | 折中 |
| T_a=30 全活动 | ~9.6ms | **1.0s** | 0 | **默认**（吞吐最优） |
| T_a=30 + HOLD 16/30 | ~17ms/活动步 | 0.53s | 47%（仅接触/运输段） | E14 过门后高危段启用 |

*固定成本 = (传输 94ms + 推理 ~180ms + 解码 13ms)/T_a；HOLD 行按活动步折算。

## 7. 运行时伪代码 v2（差异部分；metadata 三件套与 21 维输出与 v1 一致）

```python
class SOCPolicy:  # 单 policy 类；N 端口共享权重、各自实例与 reset
    def reset(self):
        self.state = dict(cmd_chunk=None, theta=YIELD.theta0(), budget=2,
                          phase="approach", ledger=OVLedger())

    def get_action(self, obs):
        # ① 执行器
        chunk = self.backend.act(obs, self.adapter.pack_state(obs),
                                 obs["observation.language"])

        # ② BIMAN-LOCK 约束整形（零训练几何，可整体关闭）
        chunk = self.biman.shape(chunk, obs, self.state)      # 刚体投影 + 自碰缩放
        chunk = self.reach.gate(chunk, obs)                   # REACH-BASE（默认关）
        chunk = self.hold_tail.apply(chunk, self.state["phase"])  # HOLD-TAIL（默认关）

        # ③ VIRT-SENS 仲裁（上次 cmd_chunk vs 本次 obs）
        sig = self.virtsens.score(obs, self.state["cmd_chunk"])       # S1..S5
        ev  = self.state["ledger"].poll_events()                      # 异步账本，O(1)
        verdict, ftype = self.arbiter.fuse(sig, ev)                   # 2-of-k 分型

        # ④ 分型响应
        if verdict == "HARD_HUMAN":
            act = self.yield_p.chunk(obs, self.state["theta"])
            self.state["theta"] = self.yield_p.update(self.state["theta"], sig)
        elif verdict == "HARD" and self.state["budget"] > 0:
            act = self.prim.run(self.prim.select(ftype, ev), obs,
                                guided_by=self.state["ledger"])       # 有目标修复
            self.state["budget"] -= 1
        else:
            act = self.virtsens.soften(chunk, sig) if verdict == "SOFT" else chunk

        # ⑤ 记账 + 异步账本更新（不占关键路径）
        self.state["cmd_chunk"] = act
        self.state["phase"] = self.phase_est(obs, sig)
        self.state["ledger"].update_async(obs, obs["observation.language"])
        return self._pack(act)   # EE 6+6 + 夹爪 1+1 + pivot[7]，float32
```

## 8. 实验计划（E10-E16 新增；E0-E9 沿用 v1）

| # | 实验 | 设置 | 指标 | 通过门 | 不通过 |
|---|---|---|---|---|---|
| E10 | VIRT-SENS 信号消融 | 数据集正常段 + 合成扰动（位移/消失/遮挡/噪声） | 逐信号与融合 AUROC/FAR/延迟 | 融合 AUROC≥0.80、FAR≤5% | 砍最弱信号，退 L1 |
| E11 | OV-LEDGER bench | 200 帧/类合成扰动（新增干扰物/目标位移/目标消失） | 事件 F1、假触发/episode、单帧延迟 | F1≥0.8、假触发≤2%、≤150ms | 只做日志不做触发；换模型 |
| E12 | 分型修复回放 | 注入扰动后：盲修复 vs 账本引导修复（含语言锚定 A/B） | q、步数 | 引导 q − 盲 q ≥0.10 | 修复退回盲版（v1） |
| E13 | BIMAN-LOCK | 数据集双臂共持段重投影 + 真机 A/B（≥20 集/组） | 投影误差、正常段改动率、失协失败率 | 正常段改动≤5%；失协 −30% | 降为仅监测（SOFT） |
| E14 | T_a × HOLD-TAIL 推扰对照 | 真机脚本化推扰 × 随机 chunk 相位，{8,16,30}×{hold,full} | 恢复成功率、步数开销 | HOLD +≥5 点且步数 ≤+8% | 维持全 30 |
| E15 | 端到端 A/B | v1 vs v2（每轴 ≥50 集） | 平均成功率、步骤分、per-task | 成功率 +≥8 点 | 逐层回滚定位 |
| E16 | 压测与合规 | N 端口并发 30min + OV 侧车开启 | p50/p95、抖动、VRAM、REJECTED 计数 | p95≤250ms、抖动≤50ms、0 REJECTED | 侧车降频/CPU 化/砍 HOLD-TAIL |

**MC 参数校准闭环**：E10/E11/E12 实测值替换 §5 的 (d,q) 假设后重跑 MC → 更新对外声索区间（保守/中性/乐观三档随实验收敛）。

## 9. 里程碑（21 天；承接 v1 的 D14 首次提交节点）

| 周 | 交付 | 验收 |
|---|---|---|
| W3（离线） | S1-S5 标定 + E10；OV-LEDGER + E11；MC 参数校准 | E10/E11 过门 |
| W4（集成） | BIMAN-LOCK + 分型路由 + 侧车集成；E12/E13；E16 压测 | E12/E13/E16 过门 |
| W5（真机+提交） | E14 推扰对照 + E15 A/B → **提交 L2**；per-task 视频复盘 → RESYNC（I21）门控决策 | 首份 per-task 榜单/视频 |
| W6 | **提交 L4**（+BIMAN-LOCK）；I12 预测式让行原型；共训（I3）可得性复查 | 成功率 ≥ +8 点 |

## 10. 风险表（新增行）

| 风险 | 可能性 | 影响 | 缓解 |
|---|---|---|---|
| OV 检测器在评测光照/视角下漂移 | 中 | 中 | 两段式验证 + 账本事件仅作 2-of-k 之一 + kill-switch |
| 刚体投影误伤翻腕/弯肘类双臂任务 | 中 | 高 | ε 取任务族分位 + 双侧 attach 门控 + E13 正常段改动 ≤5% 门 |
| HOLD-TAIL 步数浪费被判低效 | 中 | 中 | 仅接触/运输段；E14 步数门 +8%；默认关 |
| OV 侧车 GPU 争用抬高 p95 | 中 | 高 | 独立流/限频/CPU 化；E16 专测 |
| 假设 A1 不成立（榜首 >30%） | 中 | 中 | 增益叙事不变；MC 三档汇报；排名目标重估 |
| 修复引发二次失败（MC 未建模） | 低 | 中 | 原语"先退后进" + 预算 2 + 审计日志复盘 |
| RESYNC/账本被判"第二策略" | 低 | 高 | 固定模板 + 一键关 + 合规说明（LabFixer [N12] 为 policy-agnostic 外挂先例） |

## 11. 创新点清单 v3 详表（I1-I21）

| ID | 创新点 | 动机 | 与现有方案差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|---|
| I1 | REZ 残差哨兵 | 零失败数据/无 IMU/无力触觉下的外部扰动信号 | v2→并入 VIRT-SENS，成为 S1 | 高 | 低 | E10 标定 | 控制器滞后混淆 → 同源数据标定 | **保留·深化** |
| I2 | YIELD-P 会话内个性化让行 | 人扰轴社会适应 | 增加"预测式让行"注记（I12 联动） | 中高 | 低 | v1 方案不变 | 人手检测不稳 → 固定阶梯兜底 | 保留 |
| I3 | human-present 共训 | 人扰轴结构性缺口 | HABIT 摘要复核通过但无公开仓库 | 中低 | 高 | W6 复查可得性 | 数据不可得 → 收益归零 | **保留·降级** |
| I4 | HARDEN 接口硬化（含隐私默认配置） | 唯一确定性收益 | 吸收 I14 | 很高 | 极低 | v1 方案不变 | H1 不成立则增益小 | 保留 |
| I5 | 修复原语 2+1 | MVP 纪律 | 不变 | 高 | 低 | 不变 | 覆盖窄 | 保留 |
| I6 | 32 份阶段图+探针 | — | — | — | — | — | — | 维持剪 |
| I7 | 本地 VLM 验证器 | — | 诊断职能由 I17 接管 | — | — | — | — | 维持剪 |
| I8 | CLEAR/RESET | — | NEW_OBJ 只告警不清物 | — | — | — | — | 维持剪 |
| I9 | K 候选+世界模型 | — | 被 S5 零训练版部分替代 | — | — | — | — | **降级·部分吸收** |
| I10 | CDS 式测试时转向 | 个性化第二通道 | Steer-S1 [N14] 印证方向活跃 | 中 | 中 | 长线 | 合规风险 | 长线 |
| I11 | 阶段语义批判器 | 拒绝坏 chunk | ContactGuard/LabFixer 加强证据 | 中 | 中高 | 长线（先落证据源） | 延迟 | 长线 |
| I12 | ER-Flow 动态区域预测 | 预判人从哪边来 | chunk 边界反应律使其价值↑ | 中 | 中高 | W6 原型 | 推理成本 | **上调** |
| I13 | REUSE 抓取-用途一致 | 隐性失败 | 维持 | 中 | 中 | 长线 | 标签成本 | 长线 |
| I14 | 封闭边缘部署/隐私 | — | 合并入 I4 | — | — | — | — | **合并** |
| I15 | 社会影响审计包 | 社会性可测 | 不变 | 高 | 极低 | 不变 | 代理相关性 | 保留 |
| I16 | **VIRT-SENS 软件定义传感器层** | 融合在无传感器约束下的唯一路径 | 把指令/腕视/跨视角/chunk 全部当传感器；2-of-k 分型仲裁 | 高（S1/S2 零标定；S3/S4 需检测器） | 低（CPU + 侧车） | W3 标定 → W4 集成 | S3/S4 依赖检测器质量 | **新增·主力** |
| I17 | **OV-LEDGER 开放词汇账本** | 未见物品/干扰物轴的语义缺口 | 异步侧车 + 差分事件 + 有目标修复；两段式压假阳性 | 中高 | 低中（<300MB + 后台线程） | E11 → E12 → 集成 | 评测域漂移 | **新增·主力** |
| I18 | **BIMAN-LOCK 双臂约束层** | 双手协调隐式化 | 零训练几何投影 vs 重训协调表示（Coordi-pi 路线） | 中高 | 低 | E13 → 限定双臂子集启用 | 误伤非刚体交互 | **新增** |
| I19 | REACH-BASE 底座-臂协调 | 基座-臂协调未利用 | 可达包络门控 + 数据分布限幅 | 中 | 低 | E13 后启用 | 基座扰动风险 | 新增·默认关 |
| I20 | HOLD-TAIL 相位条件视界 | chunk 边界反应律 | 不改 metadata、只改内容 | 高 | 低 | E14 后启用 | 步数浪费 | 新增·默认关 |
| I21 | RESYNC 双臂重同步原语 | 交接/失协修复 | 等视频证据 | 中 | 低 | W5 复盘后决定 | 越界风险 | 新增·候选（门控） |

## 12. 来源（检索日期均为 2026-12-12；[S1]-[S22] 为上轮来源，编号沿用）

**本轮复核/新增：**

| ID | 来源 | 链接 |
|---|---|---|
| S1' | UniBot 官方主页（复核） | https://unibot.unitree.com/ |
| S3' | 排行榜页（复核：Coming Soon） | https://unibot.unitree.com/leaderboard.html |
| S6' | unibot_submission README（raw，复核 + F-N13/F-N14） | https://github.com/unitreerobotics/unibot_submission |
| S9' | UnifoLM-WLA-1.0-Base HF 页（复核） | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base |
| N1 | ContactGuard：Pre-Contact Execution Monitoring with Action-Conditioned Latent World Models | https://arxiv.org/abs/2608.13438 |
| N2 | ForeAct3D：Policy-Grounded Future World Modeling for VLA Policies | https://arxiv.org/abs/2610.04607 |
| N3 | Tactile Sensors Are an Effective Substitute for Wrist Cameras in Contact-Rich or Occluded Manipulation | https://arxiv.org/abs/2611.10490 |
| N4 | WrenchVLA：Learning Direct Wrench Control from Motion Demonstrations | https://arxiv.org/abs/2612.12116 |
| N5 | EXSM：A Compiled Physical Self-Model Framework for Embodied Foundation Models | https://arxiv.org/abs/2612.14455 |
| N6 | ReasonGrasp：Grounded Vision-Language Reasoning for Constraint-Aware and Multi-Stage Task-Oriented Grasping | https://arxiv.org/abs/2612.16436 |
| N7 | Fast and Reliable Open-Vocabulary Object Search with Absence Detection from Robot Memory | https://arxiv.org/abs/2611.07493 |
| N8 | Coordi-pi：Coordination-Aware Dual-Hand Action Representation for Bimanual Dexterous Manipulation | https://arxiv.org/abs/2610.19753 |
| N9 | RoboSTD：Zero-Shot Single-to-Dual Transfer via Sagittal Mirroring for Bimanual Learning | https://arxiv.org/abs/2610.36685 |
| N10 | Direct Action-Manifold Modeling for Efficient and Robust Bimanual Manipulation（DMAT） | https://arxiv.org/abs/2610.41643 |
| N11 | Many Senses, One World：Hierarchical Multimodal World Representations for Bimanual Dexterous Manipulation（HiMoDex） | https://arxiv.org/abs/2611.31782 |
| N12 | LabFixer：A Policy-Agnostic Execution Framework for Reliable Embodied Manipulation | https://arxiv.org/abs/2612.16223 |
| N13 | Act with Sight, Verify by Touch：Adapting VLAs to Object Insertion via Tactile Memory Retrieval（TACMI） | https://arxiv.org/abs/2612.05625 |
| N14 | Steer-S1：Scaling World-Action Models via Steerability Pretraining | https://arxiv.org/abs/2612.15277 |
| N15 | HABIT：Human-Aware Behavior and Interaction Training Dataset（v2；GitHub 无公开仓库） | https://arxiv.org/abs/2606.31682 |
| N16 | TouchWAM：Unification Unlocks Scale for Tactile Dexterous World Action Models | https://arxiv.org/abs/2612.09653 |
| S17 | ReflexShield（上轮来源，本轮复核可达一致） | https://arxiv.org/abs/2612.16264 |
| S22 | REUSE（上轮来源，本轮在最新列表复核再现） | https://arxiv.org/abs/2612.16579 |

**上轮沿用来源**：[S1]-[S16]、[S18]-[S21]（v1 §12 全表；赛事口径、接口契约、数据集、WLA 基座、CDS/VESPER/DemoShift/Pass-Critic 等），本轮未发现与其矛盾的新证据。

---

**结论**：v2 的赌注从"更会检测失败"升级为"**失败发生前预防一部分（BIMAN-LOCK/REACH-BASE），发生后按类型修得准（VIRT-SENS 分型 + OV-LEDGER 有目标修复）**"。MC 把收益归因排序为 q > π > d > a——因此本周第一件事不是调阈值，而是 **E10/E11/E12：把 S3/S5 两个新信号和账本引导修复的 q 增益测出来**。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 第 2 轮 · 灵感词：多传感器融合 / 开放词汇 / 协同控制 —— 从"REZ 残差哨兵"升级为"感知-协同外挂栈 PCS"

> 编号说明：任务模板标注"第 1 轮"，但想法区已含一轮完整日志（灵感词：个性化交互 / 社会影响 / 最小可行产品）。按日志连续性顺延为第 2 轮，延续其事实账本（F-N1…F-N12）与创新点清单（I1…I15）。所有检索日期均为 2026-12-12。

## 0. 本轮结论（先给答案）

三个灵感词在 UniBot 的四条硬约束下——**不能加传感器、不能改评测接口、单一 policy 类、chunk 全执行后才回调**——不是三个新功能，而是同一个结构性缺口的三个投影：**6B 基座之外，我们没有任何"状态-语义-协调"层**。本轮把它补成一个统一外挂栈 PCS（Perception-Coordination Stack），插在执行器与修复骨架之间，全部零/低训练、可一键关闭：

1. **多传感器融合 → 软件定义传感器（VIRT-SENS，I16）**。评测端只给 4 路相机 + proprio，无 F/T、无触觉、无 IMU，硬件融合路线被封死。唯一可行的融合是**把"我们发出的动作块"当第 7 类传感器**。由此得到五个虚拟信号：关节跟踪残差（上轮 R1）、EE-FK 自洽残差（EXSM 的"物理规格能算的就算，只学它留白的" [N5]）、**腕部附着残差**（夹爪闭合 + 腕视物体随动 = 视觉接触代理；[N3] 证明触觉与腕视在接触任务上高度可互换——反向同样成立）、跨视角共视一致残差（头/腕 track 一致性，零外参标定）、**chunk-预言残差**（chunk 本身就是模型对自己未来 1s 的预测；预测-实测偏差 = 零训练"世界模型惊异度"，ContactGuard/ForeAct3D 的训练版已被证明有效 [N1][N2]）。
2. **开放词汇 → 语义账本（OV-LEDGER，I17）**。未见物品轴与干扰物轴的失败根源是"策略不知道场景里有什么、少什么、动没动"。量化小检测器（<300MB）以**异步侧车线程**建场景账本，每回调差分一次，关键路径零开销；差分事件（目标被挪 / 新物体入场 / 目标丢失 / 目标在爪）既给融合仲裁提供类型证据（压误报），又把修复原语从"盲退"升级为"有目标重对准"（提 q）——ReasonGrasp（OV 分段+几何候选 [N6]）、缺席检测两段式（检索+验证 [N7]）、LabFixer（training-free、policy-agnostic 的 grounding-monitor-correct 执行框架 [N12]）分别提供可行性背书。
3. **协同控制 → 约束整形层（BIMAN-LOCK，I18 + REACH-BASE，I19 + HOLD-TAIL，I20）**。双手协调是官方明示的任务维度，但拼接式动作表示让跨手协调隐式化（Coordi-pi 的诊断 [N8]）。零训练对策：共持运输段对 chunk 做**相对位姿刚体投影**（leader 保持、follower 校正）+ **chunk 自碰前瞻**（胶囊体 FK）+ **底座-臂协调门控**（EE 超可达包络才允许 pivot 平移补偿，平时把基座动作压回数据分布）。DMAT 的"双臂动作集中在观测条件化结构化流形" [N10] 为约束合法性提供直接证据；RoboSTD 的矢状面镜像 + LLM 协调标注 [N9] 提供 LoRA 训练期数据增广选项。

**对上轮的两处关键修正（认账）**：

- **chunk 边界反应律**：README 原文 "index 0 is executed first, then the rest in order, until the evaluator calls get_action again" [S6'] → 一切反应式干预的延迟下界 = T_a 步（T_a=30 ≈ 1s）。上轮 SOFT"缩短该 chunk 的有效执行"只在返回前改内容时成立，**不能中止执行中的 chunk**；上轮 H5（T_a=30 优于 8）只算了带宽/吞吐，没算干预延迟。三个对策进本轮方案：① HOLD-TAIL 相位条件视界（metadata 固定 T_a=30，接触/运输相位返回"活动 16 步 + 保持 14 步"）；② T_a 选择改为带宽×反应性双目标 Pareto；③ 让行从反应式转向**预测式**（I12 ER-Flow 动态区域预测上调）。
- **误报 a 不是大头**：上轮闭式公式把 a 的代价写成线性项 p·a·(1−q)，得出"误报是隐形大头"。本轮用**预算约束 Monte Carlo** 实算（修复预算 2/集）：a 从 0.02 升到 0.20，成功率只掉 0.2–0.6 点——误报的真实代价被"预算消耗"部分吸收后，线性近似显著高估；收益大头是**分型修复 q↑ 与预防式约束 π↑**（归因：分型 q +5~7 > 预防 π +4~5 > 融合 d +2~3 > 压 a +0~1）。阈值保守仍是对的（预算不能在真失败到来前被浪费），但设计重心从"压 a"转向"分型"。

**复核与可得性**：榜单与运行记录仍 "Coming Soon"（[S1'][S3']）→ "榜首 <30%"继续作为工作假设 A1，所有增益推算做保守/中性/乐观三档。上轮关键引用在本轮检索环境抽查通过（ReflexShield [S17] abs 页可达、摘要一致；REUSE [S22] 在最新列表再现）。HABIT [N15] v2 摘要确认存在与主张（human-present 数据诱发人感知行为），但 GitHub 检索仍无公开仓库 → I3（human-present 共训）可获得性风险维持"高"。

**一句话押注：不换基座、不加重训，在 SOC-MVP 骨架上叠加 VIRT-SENS + OV-LEDGER + BIMAN-LOCK 三层零训练外挂（PCS），把收益重心从"压误报"转向"分型修复与预防式约束"——MC 保守档 25%→38.9%、去账本档 43.6%、全量假设档 46.9%——并用 HOLD-TAIL 解决 1s 开环反应窗口。**

---

## 1. 检索日志（检索日期均为 2026-12-12）

| 目标 | 动作 | 结果 | 来源 |
|---|---|---|---|
| 赛事主页复核 | webfetch `unibot.unitree.com/` | 任务口径不变（抓取/放置/双手协调）；榜单摘要区仍"即将发布" | [S1'] |
| 榜单页复核 | webfetch `leaderboard.html` | 表头 + "Coming Soon"，仍无任何真实成绩数据 | [S3'] |
| 提交仓库复核 | webfetch raw README.md | 接口契约与上轮一致；**新确认 F-N13（语言示例为英文）、F-N14（chunk 全执行语义原文）** | [S6'] |
| 官方基座复核 | webfetch HF 模型页 | UnifoLM-WLA-1.0-Base 在列（Apache-2.0，collection "UnifoLM-WLA-1.0" 7 items，Updated Sep 28）；模型卡正文为空 → 技术细节沿用上轮 [S10]-[S12] | [S9'] |
| 上轮引用抽查 | webfetch arXiv abs/2612.16264 | ReflexShield 可达（v1，2026-12-10 提交），摘要与上轮记录一致 → 上轮账本可信 | [S17] |
| HABIT 可获得性 | GitHub API 仓库搜索 | 无公开仓库 → I3 数据可得性仍未核实 | [N15] |
| 灵感词·融合 | arXiv API：VLA+force；wrist+contact | 命中 WrenchVLA、TouchWAM、TACMI、"触觉可替代腕视"、ContactGuard、ForeAct3D、EXSM | [N1]-[N5][N13][N16] |
| 灵感词·开放词汇 | arXiv API：open-vocabulary+manipulation | 命中 ReasonGrasp、缺席检测（两段式）、CLARO、iAm.md | [N6][N7] |
| 灵感词·协同控制 | arXiv API：bimanual+relative/synchronization | 命中 Coordi-pi、RoboSTD、DMAT、HiMoDex、APM 蒸馏 | [N8]-[N11] |
| 执行外挂先例 | LabFixer、ContactGuard 摘要精读 | "training-free、policy-agnostic 的 grounding-monitor-correct 执行框架"与 PCS 同型；chunk 级监控有效 | [N1][N12] |

## 2. 事实账本（本轮新增 / 修正）

### 2.1 新增已核实事实

| # | 事实 | 来源 |
|---|---|---|
| F-N13 | 语言指令为英文示例（"move the block to the target position."）且整集不变 → 语言锚定/改写、OV 词汇表均以英文为主 | [S6'] |
| F-N14 | chunk 语义原文确认："index 0 is executed first, then the rest in order, until the evaluator calls get_action again" → **反应式干预延迟下界 = T_a 步**（chunk 边界反应律） | [S6'] |
| F-N15 | 榜单/运行记录复核：仍 Coming Soon，公开榜单与 per-task 结果继续不可核实 | [S3'] |
| F-N16 | 上轮账本抽查通过：ReflexShield（2612.16264）abs 可达且摘要一致；REUSE（2612.16579）在最新 arXiv 列表再现；HABIT（2606.31682 v2）存在但无公开仓库 | [S17][S22][N15] |

### 2.2 对上一轮的修正

| 上一轮表述 | 本轮修正 | 影响 |
|---|---|---|
| H5：T_a=30 在带宽/吞吐上优于 8 | H5 只覆盖带宽维度；加入"干预延迟下界 = T_a 步"后，T_a=30 的反应窗口最差 ~1s，人扰轴可能因此失分 | 新增 HOLD-TAIL（I20）与 T_a 双目标重估（E14） |
| "误报是隐形大头（a=0.20 时掉 3.5 点）" | 预算约束 MC：a 0.02→0.20 仅 −0.2~−0.6 点（预算吸收效应）；线性近似高估 a、掩盖 q/π | 设计重心从"压 a"转向"分型 q 与预防 π"（I16/I17/I18 的价值排序） |
| I7 本地 VLM 验证器：剪 | 维持剪，但其"失败诊断"职能由 OV-LEDGER 小模型侧车部分接管（角色是证据源，不是仲裁器） | 无 |
| I14 隐私作为独立创新点 | 合并入 I4（HARDEN 默认配置），清单收敛 | 无 |

### 2.3 仍未核实（延续上轮 + 本轮新增）

- 步骤分公式、单集时限、每轮任务数与重复次数、提交次数上限（上轮遗留）。
- `action.pivot[3..5]` 语义（上轮遗留；REACH-BASE 恒置 0 规避）。
- 榜单头部方案与真实成功率分布（A1 未核实）。
- HABIT 数据可得性（GitHub 无仓库；本轮新增）。
- OV 检测器在评测光照/视角下的漂移幅度（需 E11 实测）。

## 3. 本轮假设（全部可证伪）

| # | 假设 | 依据 | 证伪方式 | 不成立时怎么办 |
|---|---|---|---|---|
| H7 | 腕部附着信号（夹爪闭合 + 腕视物体随动）检测"在持/脱手" AUROC ≥0.85 | [N3]：触觉可替代腕视 → 两者信息高度重叠，反向应成立 | 数据集抓取段 + 合成"物体消失"正样本 | 退回纯 R3（EE 重力方向残差） |
| H8 | chunk-预言残差对"物体被挪/人推" AUROC ≥0.75，且对慢漂移比步级 S1 信噪比更高 | [N1][N2]：action-conditioned 预测监控有效（训练版）；零训练版用模型自身 chunk | 数据集 + 注入位移扰动，逐信号 AUROC/延迟 | 只保留 S1/S3，S5 降为日志维度 |
| H9 | OV 账本差分事件 F1 ≥0.8、假触发 ≤2%/episode | [N7]：两段式"检索+验证"可达高特异性；[N12] 同型框架有效 | 合成扰动帧 bench（E11） | 账本只做日志与修复引导，不做触发 |
| H10 | 账本 bbox 引导的修复比盲修复 q +≥0.10 | [N6]：OV 分段+几何候选是任务级抓取的有效路径 | 离线回放对比（E12） | 修复维持盲退版 |
| H11 | 共持运输刚体投影不劣化成功率（正常段改动 ≤5%）且双臂失协失败 −30% | [N8][N10]：双臂动作集中于结构化流形；显式协调有效 | 数据集共持段 ε 分位 + 真机 A/B（E13） | 投影降为监测（SOFT），不做整形 |
| H12 | HOLD-TAIL（活动 16/30）在脚本化推扰下恢复成功率 +≥5 点、步数代价 ≤8% | chunk 边界反应律（F-N14） | 真机对照（E14） | 维持全 30 步，改走预测式让行 |

## 4. 创新点清单 v3（相对 v2 的深化与修剪；九列详表见产物区 §11）

| ID | 创新点 | 状态（v2→v3） | 说明 |
|---|---|---|---|
| I1 | REZ 残差哨兵 | 保留·深化 → 并入 I16 | 升级为 VIRT-SENS 的 S1；新增 S2-S5 信号与融合仲裁 |
| I2 | YIELD-P 会话内个性化让行 | 保留 | 增加"预测式让行"注记（与 I12 联动；受 chunk 边界反应律约束） |
| I3 | human-present 共训 | 保留·降级 | HABIT 摘要复核通过但无公开仓库；维持"可失败项" |
| I4 | HARDEN 接口硬化 | 保留 | 吸收 I14（隐私默认配置） |
| I5 | 修复原语 2+1 | 保留 | RESYNC（I21）仍门控：等首批 per-task 视频证据 |
| I6 | 32 份阶段图 + 探针 | 维持剪 | 无新证据 |
| I7 | 本地 VLM 验证器 | 维持剪 | 诊断职能由 I17 部分接管 |
| I8 | CLEAR/RESET 原语 | 维持剪 | 账本 NEW_OBJ 事件只告警，不清物 |
| I9 | K 候选 + 世界模型打分 | 降级·部分吸收 | S5（chunk-预言残差）是其零训练版本；K 候选留长线 |
| I10 | CDS 式测试时转向 | 长线 | Steer-S1 [N14] 表明 steerability 是活跃方向；合规论证不变 |
| I11 | 阶段语义批判器 | 长线 | ContactGuard/LabFixer 加强证据 [N1][N12]；先落 OV-LEDGER 型证据源 |
| I12 | ER-Flow 动态区域预测 | 上调 | chunk 边界反应律使"预测式让行"价值上升 |
| I13 | REUSE 抓取-用途一致 | 长线 | 维持 |
| I14 | 封闭边缘部署/隐私 | 合并入 I4 | 清单收敛 |
| I15 | 社会影响审计包 | 保留 | 无改动 |
| I16 | **VIRT-SENS 软件定义传感器层** | **新增·主力** | S1-S5 五信号 + 2-of-k 仲裁 + 分型路由；零训练 |
| I17 | **OV-LEDGER 开放词汇场景账本** | **新增·主力** | 异步侧车 + 差分事件 + 有目标修复 +（消融项）语言锚定 |
| I18 | **BIMAN-LOCK 双臂协同约束层** | **新增** | 刚体投影 + 自碰前瞻；仅双臂任务子集启用 |
| I19 | REACH-BASE 底座-臂协调门控 | 新增·默认关 | 超包络才补偿 + 基座幅度限幅；E13 过门后才启用 |
| I20 | HOLD-TAIL 相位条件开环视界 | 新增·默认关 | metadata 不变、内容相位化；与 E14 绑定 |
| I21 | RESYNC 双臂重同步原语 | 新增·候选 | 等 per-task 视频证据后再启用（门控） |

**MVP 增量纪律**：本轮必做只有 I16 + I17（离线先行）与 I18（限定双臂子集）；I19/I20 是带 kill-switch 的可选项；I21 等证据。三层全部满足上轮设计律"①零/低训练 ②可离线验证 ③可一键关闭"。

## 5. 定量直觉（本轮改为预算约束 Monte Carlo；代码与参数见产物区 §5）

失败类型分布 φ（估计）：抓空 0.30 / 滑落 0.15 / 物体被挪 0.15 / 人扰 0.15 / 双臂失协 0.15 / 接近碰撞 0.10。p0=0.25（A1）、修复预算 2/集、episode≈120 步、40 chunk。

| 配置（a_ep=0.02） | 成功率 | 相对基座 | 修复次数/集 | 步数开销 |
|---|---:|---:|---:|---:|
| 无修复基线 | 25.0% | — | 0 | 0 |
| v1（REZ 单信号 + 盲修复） | 34.3% | +9.3 | 0.34 | +8.8 步 |
| v2c（PCS 保守参数） | 38.9% | +13.9 | 0.38 | +8.4 步 |
| v2n（PCS 去掉 OV 账本） | 43.6% | +18.6 | 0.41 | +9.1 步 |
| v2（PCS 全量假设） | 46.9% | +21.9 | 0.43 | +9.6 步 |

归因读法（诚实版）：
- v2 全量与保守档相差 8 点 → 参数不确定性主导；**先信保守档 38.9%**，中性档 43-47% 需 E10-E13 逐一校准后才可声索。
- 去掉账本掉 3.3 点（v2→v2n）→ OV-LEDGER 的贡献主要来自"物体被挪"的分型检测与"有目标修复"。
- a 从 0.02→0.20 在预算=2 下只掉 0.2-0.6 点 → 修正上轮"误报是大头"的判断；但 MC 未建模"假警报浪费预算后真失败无法修复"的次生损失，保守仍是纪律。
- 步数开销 +8-9% ≈ 步骤分 −3~−5（若线性），与上轮判断一致；成功率优先，交易仍划算。

## 6. 本轮押注

**押注**：PCS 三层外挂（I16 VIRT-SENS + I17 OV-LEDGER + I18 BIMAN-LOCK）叠加在 SOC-MVP 执行器上：W3 离线标定 → W4 集成 → W5 提交 L2（+VIRT-SENS）→ W6 提交 L4（+BIMAN-LOCK）。不换基座、不加重训。

**当前最值得押注的创新点**：**I16 的"chunk 即世界模型"信号（S5 chunk-预言残差）+ I17 的"有目标修复"**——前者把上轮 I9（世界模型打分）从高成本长线变成零训练、本周就能出数的方法（ContactGuard/ForeAct3D 的训练版已验证该信号通路有效 [N1][N2]）；后者是把修复成功率 q 从 0.27 抬到 0.4+ 的最短路径（MC 显示分型 q 是收益大头）。
<!-- IDEA:END -->