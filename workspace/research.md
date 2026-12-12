# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U6 轮产物区：UniBot 参赛创新点清单 v6

## 0. 方案概览 v6

### 名称：**PROGRESS-UNIBOT v6 · TWIN-TOOL**

主干不变：UnifoLM-VLA-Base 底座 + U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层 + U5 W1 FLEET-SERVE。杠杆由八升为**十一**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 | **W1 FLEET-SERVE** | U5 继承 + 微调 | 一份权重 + N 端口 + 微批合批（改 EDF 截止期调度） |
| L8' | **W2 底盘纪律** | **方向修正** | 31/32 任务 pivot 应照抄专家常量而非全零；新增主动 look_at |
| L9 | **W4 TWIN-LOOP**（仿真到现实） | **新增 P0** | 像素/协议/回放三层数字孪生 + 离线代理指标（排序器） |
| L10 | **W5 EMBED-EXEC**（嵌入式系统） | **新增 P0** | CPU 实时边缘执行器 + EDF + 降级链 + chunk 接缝连续性 |
| L11 | **W6 TOOL-API**（工具调用） | **新增 P0/P1** | 6 个带完成判据的动作原语，策略只做选择与衔接 |

**优先级**：W1 / W4 / W5 = P0（提测前必须完成，均不依赖未验证假设）；W6 = P0/P1（look_at 子项可独立上线）；W3 = P1。VIGIL **在线**集成仍冻结至 M1（新增理由：评测机配置未知，B18），**离线**验证因 TWIN-LOOP 自带真实图像与官方标定而解冻。

**本轮的方向纠偏**：官方流程是"选手自行部署、评测端远程接入"（F36）→ 「嵌入式」不等于上机器人本体；其真实落点是**我方部署栈的实时性与确定性** + **观测声明的资源优化** + **CPU 边缘执行器**。

---

## 1. 事实卡 v6

### 1.1 本轮新核实（F44-F60，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F44** | LeRobot v3.0，`robot_type=unitree_g1`；32 集合计 **33,276 episodes / 18,282,246 帧 @30fps = 169.3 h**（官网口径 32,000 / 169 h）；每任务 969–1533 eps | huggingface.co/datasets/unitreerobotics/G1_Dex1_*/meta/info.json |
| **F45** | 相机一一对应：数据集 `head_stereo_left/right`、`wrist_left/right` ↔ API `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist` | meta/info.json vs README §2 |
| **F46** | **官方公开标定**：头部双目 K_l/K_r（fx≈238.6/236.0, cx≈302.5/316.0, cy≈265.6/267.2）、5 项畸变、R、**T=[-46.42,3.47,-3.96]mm（基线 46.4mm）**、`rectified=true`；腕部 = **RealSense D435**（color+ir1+ir2） | meta/info.json `camera_params` |
| **F47** | 训练视频 = **AV1 / yuv420p（4:2:0）/ 480×640 / 30fps**；线上 = JPEG q95 **4:4:4**（F41）→ **色度分辨率不对称** | meta/info.json `features.*.info.video.*` |
| **F48** | 数据集动作 ≈50 维（legs12 / lower_body15 / waist3 / torso6 / d4356 / base_cmd4 / gripper_ctrl4 + 双臂）vs 评测 API ≈21 维 | meta/info.json vs README §3 |
| **F49** | `action.lower_body` ≡ `observation.state.lower_body`（max\|Δ\|=**0.0**）；`waist_state_joint` ≡ `lower_body[12:15]`（max\|Δ\|=**0.0**）→ **下半身 15 维是状态回显** | 本轮 parquet 逐帧比对 |
| **F50** | `pivot[0:3]` ≡ `base_command[0:3]`、`pivot[6]` ≡ `base_command[3]`（max\|Δ\|=**0.0**） | 同上 |
| **F51** | **pivot 语义**：pivot[3]=**躯干 yaw**（r=0.781/0.784/0.818 对 torso_act[5]/waist[0]/d435 y）；pivot[4]=**躯干 pitch**（r=0.836/0.822/0.837）；pivot[5]≡0 | 同上 |
| **F52** | **执行器增益**：waist_yaw ≈ **0.407**·pivot[3] − 0.023 (r=0.784)；waist_pitch ≈ **0.549**·pivot[4] + 0.123 (r=0.822)；`action.waist` ≠ `state.waist`（max 0.027） | 同上 |
| **F53** | **专家扫视**：31/32 任务 pivot 逐帧恒定 `[0,0,0,0,0.15,0,0.74]`；OrganizeTools 每 ep **yaw 幅度 P50=0.390 rad(22°)/P90=0.490**、**pitch P50=0.397 rad(23°)** | 同上 |
| **F54** | 每任务 1 个 task_index，指令 = **5 条同义改写**（`@` 分隔），全 episode 共用；评测为单串（可能未见过） | meta/tasks.parquet / meta/episodes |
| **F55** | 官方示例：3 路相机（**无 cam_right_high**）×4 帧 = **12 JPEG/请求**；resize 240×320 / 128×128 / 原生；chunk=8；**pivot 全零** | raw.githubusercontent.com/.../example/example_policy.py |
| **F56** | **JPEG 实测**（480×640 q95 4:4:4）：编码 1.60ms / **解码 1.35ms** / 68KB（平滑图）；噪声图 4.68/6.21ms/726KB；4 帧解码 5.41ms；4:2:0 变体 49KB/1.06ms | 本轮本地基准 |
| **F57** | G1 规格：**基础算力 8 核 CPU**，GPU 外接（Orin 等）；腰 G1=1 DOF / EDU=1+2 DOF；腰范围 Z±155°, X±30°, Y±30° | unitree.com/g1 |
| **F58** | 榜单/运行记录仍「Coming Soon」；DDG=CAPTCHA，Bing 结果不相关；官网对 curl 被 EdgeOne WAF 拦（webfetch 可通）→ **H-0 维持弱先验** | unibot.unitree.com + 失败记录 |
| **F59** | 官方仓库极简（无评测细则）；但 **`example/example_env.py` 是可复用严格校验器**、**`run_client.py` 是评测端模拟器** → 数字孪生的真值锚已就位 | api.github.com/.../git/trees/main |
| **F60** | **教训**：U5 的 E-U5.5 只模拟线上 JPEG 域、忽略训练侧 AV1 4:2:0 → 域差建模不完整，本轮修正为**双侧建模** | 本轮复盘 |

### 1.2 继承与修正
F1-F43 全部继承（F38/F41/F36/F37/F39/F40/F42 本轮逐条复验无变化）。H-2 升 **v6**：B16（确证）、B17、B18、B19 新增；B14 升级为"色度不对称 + 双线性 resize"；B13 因 F46 标定公开而**证据增强**（离线深度真值不再是假设）；B15 并入 B16。

---

## 2. 本轮已完成的实验（E-U6.0：事实核验实验）

### 2.1 数据采集路径（可复现）

```bash
# 32 个任务的 info/stats（全量统计，秒级）
https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<TASK>/resolve/main/meta/info.json
https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<TASK>/resolve/main/meta/stats.json
# 逐帧数据（每个 ~105MB，下载实测 1.1~1.4s）
https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<TASK>/resolve/main/data/chunk-000/file-000.parquet
https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<TASK>/resolve/main/meta/episodes/chunk-000/file-000.parquet
https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<TASK>/resolve/main/meta/tasks.parquet
```

### 2.2 结果 1：pivot 语义判定（逐帧相关，OrganizeTools 40 eps / 36,961 帧）

| pivot 维 | std | mean | 最优相关（候选通道） | 判定 |
|---|---|---|---|---|
| 0 | 0.0100 | +0.0004 | ≡ base_command[0]（max\|Δ\|=0.0） | 底盘平移 x |
| 1 | 0.0020 | +0.0001 | ≡ base_command[1] | 底盘平移 y |
| 2 | 0.0093 | +0.0001 | ≡ base_command[2] | 底盘平移 z（偶发 0.8） |
| **3** | **0.1255** | +0.0253 | torso_act[5] **0.781** / waist[0] **0.784** / d435_act[1] **0.818** | **躯干 yaw** |
| **4** | **0.1197** | +0.1813 | torso_act[4] **0.836** / waist[2] **0.822** / d435_act[4] **0.837** | **躯干 pitch** |
| 5 | 0.0000 | 0.0000 | — | 未使用 |
| 6 | 0.0051 | +0.7360 | ≡ base_command[3] | 基座参数（≈0.74 恒定，语义待确认） |

补充：pivot[3] 与躯干 y 位置相关 **−0.790**（负号来自几何：绕竖轴旋转使横向偏置产生 y 位移），pivot[4] 与 `waist[2]` **+0.822**。

### 2.3 结果 2：执行器增益（系统辨识，一阶模型）

| 拟合 | r | 残差 std | 解读 |
|---|---|---|---|
| `waist[0] ≈ +0.407·pivot[3] − 0.023` | 0.784 | 0.0405（信号 std 0.0652） | **yaw 只实现 41%**，且有偏置 |
| `waist[2] ≈ +0.549·pivot[4] + 0.123` | 0.822 | 0.0456（信号 std 0.0800） | **pitch 只实现 55%**，零点在 +0.123 |
| `action.waist_action_joint` vs `observation.state.waist_state_joint` | — | max\|Δ\|=0.0273 | 指令与实测存在跟踪误差 |

**工程结论**：若要"躯干转到目标 yaw θ\*"，应发 `pivot[3] = (θ\* + 0.023)/0.407`，并按 pitch 侧 `pivot[4] = (θ\*_p − 0.123)/0.549`；且必须闭环（读 `lower_body[12:15]` 修正），因为一阶模型的 R² 仅 ≈0.61~0.67。

### 2.4 结果 3：专家扫视包络与动作动力学

| 指标 | PlugCharger | OrganizeTools |
|---|---|---|
| pivot 每 ep 幅度 P50（yaw/pitch） | 0 / 0（恒定） | **0.390 / 0.397 rad（22°/23°）** |
| 同上 P90 | 0 / 0 | 0.490 / 0.450 rad |
| 左末端每帧位移 P50 / P90 / max | 0.48 / 4.03 / 24.1 mm | 2.94 / 7.30 / 28.1 mm |
| 对应速度 P50 | 0.015 m/s | 0.088 m/s |
| `\|cmd_ee − state_ee\|` P50 / P95 | 10.7 / 26.9 mm | 12.5 / 31.6 mm |
| episode 帧数 min/中位/max | 340 / **466 (15.6s)** / 784 | 711 / **915 (30.5s)** / 1196 |

**推导**：K=8 @30Hz → 每 episode 约 58~115 次调用；延迟若恒定增加 Δt，episode 墙钟时间增加 Δt×(58~115)。官方统计"每步延迟及其变异性"，故 Δt 与抖动都会被记录（呼应 F41 第 6 节）。

### 2.5 结果 4：编解码成本底数（嵌入式预算的输入）

| 图像（480×640） | 编码 | 解码 | 体积 |
|---|---|---|---|
| JPEG q95 4:4:4（平滑） | 1.60 ms | **1.35 ms** | 68 KB |
| JPEG q95 4:4:4（噪声） | 4.68 ms | 6.21 ms | 726 KB |
| 4 帧连续解码（平滑） | — | **5.41 ms** | 272 KB |
| JPEG q95 4:2:0（训练侧近似） | — | 1.06 ms | 49 KB |

**结论**：观测声明是延迟/带宽第一旋钮。官方示例 12 帧/请求 ≈ 16 ms CPU + ≈0.8 MB；我方目标档（4 路 ×2 帧=8 帧）≈ 11 ms + 0.55 MB；极限档（4 路 ×1 帧=4 帧）≈ 5.4 ms + 0.27 MB，但会丢失帧间分辨率（见 §5.2 权衡）。

---

## 3. W4 TWIN-LOOP 详设（仿真到现实）

### 3.1 为什么是"数字孪生"而不是"物理仿真"

目标函数不是"预测成功率"，而是**在消耗真机提测名额之前对候选做排序**。真值锚来自官方零件：校验器 `example_env.py`（F59）+ 协议 `README §1-§3` + 数据集观测/动作（F44-F50）。物理仿真（Isaac/MuJoCo + G1 资产）因投入巨大、且与"离散检查点计分"相关性弱而**显式剪枝**。

### 3.2 三层结构

```
┌─ 像素层 (Pixel Twin) ─────────────────────────────────────────────┐
│  训练侧: mp4(AV1,yuv420p) --ffmpeg解码--> YUV(limited,BT.709)--> RGB │
│  线上侧: 相机原始帧 --cv2.resize(INTER_LINEAR,评测端执行)--> JPEG q95 4:4:4 │
│  域算子: O1 AV1解码 O2 色度4:2:0 O3 limited/full range O4 双线性resize │
│           O5 JPEG q95 4:4:4 O6 传感器/ISP随机化(未知项→先验随机)    │
│  补偿算子: C1 色度分辨率不变性增广(主) C2 ChromaRestore(次,待测)     │
└───────────────────────────────────────────────────────────────────┘
┌─ 协议层 (Protocol Twin) ──────────────────────────────────────────┐
│  N 端口并发(F38) · chunk 执行语义(K步顺序执行后再次调用) · reset 边界│
│  obs_delta_indices 历史填充(不足用首帧) · image_resize 由评测端执行 │
│  /healthz 探活 · token 握手校验 · msgpack+自定义 ndarray/JPEG 编解码 │
└───────────────────────────────────────────────────────────────────┘
┌─ 回放层 (Replay Twin) ────────────────────────────────────────────┐
│  LeRobot 全量观测(4 路视频+全状态) + 专家动作 → 反事实回放          │
│  观测=录制轨迹(专家态) · 动作=我们的策略(反事实) → 代理指标        │
└───────────────────────────────────────────────────────────────────┘
```

### 3.3 像素域算子链（**修正 U5 的单侧建模**）

| 算子 | 作用侧 | 说明 | 证据 |
|---|---|---|---|
| O1 `av1_decode` | 训练侧 | ffmpeg 解 AV1/yuv420p；注意 limited range 与 BT.709 转换 | F47 |
| O2 `chroma_420` | 训练侧 | 色度 2×2 下采样；近似实现：YCbCr 下采样上采样 或 JPEG subsampling=2 | F47 / F56 |
| O3 `range_norm` | 训练侧 | limited(16-235)→full(0-255) 还原，避免亮度整体偏移 | 常见 AV1 管线行为 |
| O4 `resize_bilinear` | 双侧 | 与评测端 cv2.resize 默认 INTER_LINEAR 一致 | README §2 |
| O5 `jpeg_q95_444` | 线上侧 | 与官方 codec 逐位对齐（quality=95, subsampling=0） | F41 源码 |
| O6 `sensor_rand` | 线上侧 | ISP/噪声/白平衡随机化（未知项→先验随机，标定后收紧） | 推断，标为弱先验 |
| **C1 `chroma_invariance`** | 训练增广 | 随机把色度在 4:4:4/4:2:2/4:2:0 间抖动 → 模型对色度分辨率不变 | **主方案**：廉价、不会造假 |
| C2 `chroma_restore` | 训练增广 | 对 Cb/Cr 做匹配滤波上采样，逼近线上 4:4:4 → 缩小训练/线上色度差 | **次方案**：无法还原真色度，需 E 验证 |

**判据**：E-U6.3 测"同一帧经训练域链与线上域链后的表征距离"，C1 应使距离下降且下游动作一致率不降；若 C2 有效再加。

### 3.4 离线代理指标（**排序器，非预测器**）

| 指标 | 定义 | 对齐的官方量 |
|---|---|---|
| **P1 反事实一致性** | 我们的 chunk 末端 EE 位姿 vs 专家同帧 EE 位姿的中位误差（mm） | 动作正确性 |
| **P2 事件对齐率** | 抓爪闭合/张开事件时刻与专家相差 ≤3 帧的命中率 | 抓放节奏 |
| **P3 进度推进率** | 把我们的 EE 轨迹投影到专家 EE 轨迹上的**最远推进比例**（≤1） | **步骤分（离散检查点）** |
| **P4 平滑度** | chunk 接缝跳变 ‖a_first(t+1) − a_last(t)‖ 的 P99 + 关节 jerk | F23「动作统计规律性」 |
| **P5 延迟画像** | 回放+并发仿真下的 p50/p99/抖动 | F23 延迟及变异性 |

**校准协议**：每轮真机提测后，把 32 个任务的（真机成功/步骤分）与（P1..P5）做 **Kendall τ / Spearman** 统计，累积 ≥4 轮；τ<0.5 的代理指标降权或废弃（B19）。真机数据是校准集，不作训练集（避免污染泛化评估）。

### 3.5 伪代码

```python
class PixelTwin:
    """复刻线上观测像素域；训练侧则复刻数据集解码域。"""
    def __init__(self, side: str, seed: int = 0):
        self.side = side            # "online" | "dataset"
        self.rng = np.random.default_rng(seed)

    def online(self, frame_u8: np.ndarray, resize_hw=None) -> np.ndarray:
        # 评测端先 resize，再由官方 codec 编 JPEG q95 4:4:4；我方收到的是解码结果
        if resize_hw is not None:
            frame = cv2.resize(frame_u8, (resize_hw[1], resize_hw[0]),
                               interpolation=cv2.INTER_LINEAR)
        buf = io.BytesIO()
        Image.fromarray(frame).save(buf, format="JPEG", quality=95, subsampling=0)
        return np.asarray(Image.open(io.BytesIO(buf.getvalue())))

    def dataset_side(self, frame_u8: np.ndarray, resize_hw=None) -> np.ndarray:
        # 数据集侧：AV1 yuv420p 解码等价物（近似：JPEG subsampling=2 + range 归一）
        ycc = cv2.cvtColor(frame_u8, cv2.COLOR_RGB2YCrCb)
        h, w = ycc.shape[:2]
        ycc_small = cv2.resize(ycc, (w // 2, h // 2), interpolation=cv2.INTER_LINEAR)
        ycc = cv2.resize(ycc_small, (w, h), interpolation=cv2.INTER_LINEAR)
        out = cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)
        if resize_hw is not None:
            out = cv2.resize(out, (resize_hw[1], resize_hw[0]),
                             interpolation=cv2.INTER_LINEAR)
        return out

    def augment_train(self, frame_u8: np.ndarray) -> np.ndarray:
        """C1：色度分辨率不变性增广（主方案）+ 轻量传感器随机化。"""
        mode = self.rng.choice(["444", "422", "420"])
        ycc = cv2.cvtColor(frame_u8, cv2.COLOR_RGB2YCrCb)
        h, w = ycc.shape[:2]
        f = {"444": 1, "422": 2, "420": 4}[mode]
        if f > 1:
            ycc_small = cv2.resize(ycc, (w // f, h // f), interpolation=cv2.INTER_LINEAR)
            ycc = cv2.resize(ycc_small, (w, h), interpolation=cv2.INTER_LINEAR)
        out = cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)
        out = np.clip(out.astype(np.float32) *
                      self.rng.uniform(0.95, 1.05) + self.rng.uniform(-4, 4),
                      0, 255).astype(np.uint8)
        return out


class ProtocolTwin:
    """复刻官方评测协议：多端口并发、chunk 语义、reset、历史填充。"""
    def __init__(self, metadata: dict, n_ports: int = 3, phase: str = "staggered"):
        self.meta = metadata
        self.n_ports = n_ports
        self.phase = phase

    def build_obs(self, ep, t: int) -> dict:
        """按 metadata 精确构造观测：键选择、时间堆叠（不足用首帧填充）、resize。"""
        obs = {}
        for key, offs in self.meta["obs_delta_indices"].items():
            if key == "observation.language":
                obs[key] = ep.language; continue
            frames = []
            for o in offs:
                tt = max(0, t + o)            # 历史不足 → 用首帧填充
                frames.append(ep.frame(tt, key))
            arr = np.stack(frames)
            if key in self.meta["image_resize"]:
                hh, ww = self.meta["image_resize"][key]
                arr = np.stack([cv2.resize(f, (ww, hh), interpolation=cv2.INTER_LINEAR)
                                for f in arr])
            obs[key] = arr
        return obs

    def step(self, session, action: dict) -> int:
        """按 chunk 语义推进 K 步；校验器用官方 example_env 同款规则。"""
        K = self.meta["action_chunk_size"]
        validate_action(action, self.meta)     # 复用官方 example_env 规则
        session.t += K
        return session.t


class ReplayTwin:
    """反事实回放：观测来自专家轨迹，动作来自我们的策略。"""
    def run_episode(self, episode, policy, protocol: ProtocolTwin) -> dict:
        sess = Session(episode=episode, t=0)
        policy.reset()
        metrics = {k: [] for k in ("P1", "P2", "P3", "P4")}
        while sess.t < episode.length:
            obs = protocol.build_obs(episode, sess.t)
            act = policy.get_action(obs)                 # 我们的策略（反事实）
            metrics["P4"].append(seam_jump(act, sess.last))
            metrics["P1"].append(ee_error(act, episode, sess.t))
            metrics["P2"].append(event_hit(act, episode, sess.t))
            sess.last = act
            protocol.step(sess, act)
        metrics["P3"] = progress_ratio(sess.ee_track, episode.ee_track)
        return metrics
```

### 3.6 资源与工程量

| 项 | 量级 |
|---|---|
| 数据准备 | 32 任务 × (105MB parquet + 4 路视频) ≈ **1.2 TB 视频**，需按需流式（只取评测所需 episode 子集） |
| 像素孪生 | 纯 numpy/opencv，CPU 单帧 <3 ms（480×640） |
| 回放孪生 | 无 GPU 即可跑；VLA 前向占主耗时 |
| 协议孪生 | 复用官方 `example_env.py` 校验器 + 自写 N 端口调度器，≈2-3 人日 |
| 新增离线存储 | 每个 episode 的解码帧按需缓存（LRU，≤64 GB 内存盘） |

---

## 4. W5 EMBED-EXEC 详设（嵌入式系统）

### 4.1 定位纠偏

评测在**我方机器**上跑（F36），因此嵌入式不是"上本体"，而是：**把"观测声明 + 编解码 + 推理 + 执行"做成有界延迟、有界抖动、失效可预测的执行栈**。G1 本体 8 核 CPU / Orin 可选（F57）的事实只用于**评测机自检协议**（万一评测机本体参与计算）。

### 4.2 两级栈

```
┌ 端口进程 (N 个, 仅 I/O) ────────────────────────────────────────┐
│  asyncio 只做收发(F41① 修复) · msgpack/JPEG 解码 · 立刻入队      │
└───────────────┬────────────────────────────────────────────────┘
                │ EDF 队列 (deadline = t_call + T_call)
┌───────────────▼────────────────────────────────────────────────┐
│ Dispatcher: 微批组装(≤15ms) · 按 deadline 排序 · 超时单发         │
└───────────────┬────────────────────────────────────────────────┘
        ┌───────┴────────┐
┌───────▼─────────┐ ┌────▼───────────────────────────┐
│ GPU: VLA 提议者  │ │ CPU 实时边缘执行器 (SCHED_FIFO)   │
│ batched forward  │ │ · 几何伺服(VIGIL) · 工具执行      │
│ (stream A)       │ │ · 夹爪状态机 · pivot 增益映射      │
└───────┬─────────┘ │ · 限幅/指纹 · 接缝连续性投影       │
        │           │ WCET 目标 <8ms, 零热路径 malloc   │
        └───────┬────┘
                ▼
        action chunk (K 步) → 端口进程回包
```

### 4.3 截止期、降级链与接缝连续性

**截止期**：评测端执行完 K 步才再次调用 ⇒ 调用节奏 $T_{call}=K/30=267$ms（K=8）。我们的响应截止期取 $T_{dl}=T_{call}-\tau_{margin}$，$\tau_{margin}=20$ms（网络与调度余量）。

**降级链**（按剩余时间选择，保证**永不超时**，代价逐级升高）：

| 级别 | 触发 | 动作 | 成功率代价 | 延迟上界 |
|---|---|---|---|---|
| L0 正常 | 剩余 ≥ τ_vla | 完整工具链 + VLA 动作 | 基准 | τ_vla(B) |
| L1 连续降级 | 剩余 < τ_vla | **复用上一 chunk 的续段**（接缝连续性保证不跳变） | 低（轨迹继续但不自适应） | ~0 |
| L2 reflex-only | 剩余 < τ_reflex | 边缘执行器自算（几何伺服 + 保持 + 限幅） | 中 | τ_reflex ≈ 8ms |
| L3 保底 | 剩余 < 0 | 输出"上一 chunk 末步保持" | 高（可能失败）但**永不超时** | ~0.1ms |

**接缝连续性约束**：对相邻 chunk，$\|a_{first}(t+1)-a_{last}(t)\|_\infty\le\varepsilon$（$\varepsilon$ 由数据标定：取专家轨迹相邻 chunk 接缝差的 P99）。其作用是把"迟到的 chunk"从**动作跳变**降级为**安全停顿**，这正是嵌入式系统的"失效方式可预测"原则。

**命题 E1（延迟上界）**：任一请求的响应时间 $\le \tau_{codec}+\tau_{win}+\tau_{B}(N)+\tau_{margin}$，且降级链保证不超过 $T_{dl}$。*论证*：批等待有硬上界 $\tau_{win}$；批前向最长 $\tau_B(N)$；边缘执行器有 WCET 上界；三级降级以剩余时间为判据逐级缩短路径。∎

**命题 E2（接缝连续 ⇒ 无跳变）**：若满足接缝约束，则任意迟到只导致插入"保持"段，动作序列的最大二阶差分不因迟到而放大。*论证*：迟到期间执行的是上一 chunk 末步的保持（L3/L1），其与下一 chunk 首步的差已被约束在 ε 内。∎

### 4.4 观测声明预算模型（把 metadata 当资源分配问题）

设声明 $F$ 张图像帧（分辨率按 cam 分别定），则：

$$\tau_{codec}\approx F\cdot\tau_{dec}(h,w),\qquad B_{wire}\approx F\cdot s(h,w)$$

实测：$\tau_{dec}(480\times640)=1.35$ms、$s=68$KB（平滑图）。于是

| 档位 | 声明 | F | τ_codec | 载荷 | 适用 |
|---|---|---|---|---|---|
| A 全感知 | 4 路 ×2 帧 @480×640 | 8 | 10.8 ms | 0.54 MB | 默认档（几何伺服需要腕部原生分辨率，F40） |
| B 折中 | 头部 2 路 ×2 帧@480×640 + 腕部 2 路 ×1 帧@480×640 | 6 | 8.1 ms | 0.41 MB | 备选 |
| C 轻量 | 4 路 ×1 帧@240×320 | 4 | ≈2.7 ms(按面积折算) | 0.13 MB | 仅在 N 大/延迟吃紧时启用 |
| 官方示例 | 3 路 ×4 帧（2 路被 resize） | 12 | ≈16 ms | ≈0.8 MB | 参考 |

**决策规则**（写入配置）：在 $\tau_{codec}+\tau_{vla}+\tau_{exec}\le T_{dl}$ 且网络可用带宽 ≥ $N\cdot B_{wire}/T_{call}$ 的前提下，取**信息量最大**的档位；否则逐级降档。仿真由 TWIN-LOOP 协议层给出（E-U6.1）。

### 4.5 伪代码

```python
class EdgeExecutor:                       # CPU 实时线程（SCHED_FIFO, 预分配缓冲）
    def __init__(self, sess, cfg):
        self.sess = sess
        self.buffers = [np.empty((K, 7), np.float32) for _ in range(2)]  # 预分配
        self.cfg = cfg

    def execute(self, plan, deadline_ns) -> np.ndarray:
        t_end = deadline_ns
        if time.monotonic_ns() > t_end - self.cfg.tau_reflex_ns:
            return self.hold_last()                       # L3
        out = self.buffers[0]
        for i, step in enumerate(plan):                   # step: 工具原语展开的动作
            if time.monotonic_ns() > t_end - self.cfg.tau_reflex_ns:
                return self.hold_from(i, out)             # L2/L1
            out[i] = self.apply_tool(step, self.sess)
        self.buffers[0], self.buffers[1] = self.buffers[1], self.buffers[0]
        return self.enforce_seam(out, self.sess.last_chunk)  # 接缝连续性

    def apply_tool(self, step, sess):
        if step.tool == "look_at":
            yaw_cmd, pitch_cmd = sess.gain.map(step.target)   # 0.407/0.549 增益
            return sess.pivot_cmd(yaw_cmd, pitch_cmd)
        if step.tool == "servo_to":
            return sess.vigil.servo(step.anchor, step.ee, sess.theta_servo)
        if step.tool == "grasp":
            return sess.gripper.step("close", step.ee)
        ...


class DeadlineDispatcher:                 # N 端口共享后端 + EDF 微批
    def __init__(self, workers, tau_win_ms=15, n_ports=8):
        self.q = []                       # heapq: (deadline, port_id, seq)
        self.workers = workers
        self.tau_win = tau_win_ms

    def submit(self, port_id, obs, deadline):
        heapq.heappush(self.q, (deadline, port_id, obs))
        fut = Future(); self.q[-1] += (fut,)
        return fut

    def loop(self):
        while True:
            deadline, port_id, obs, fut = heapq.heappop(self.q)
            now = time.monotonic()
            # 微批：等 tau_win 收集同批请求，但绝不越过最早 deadline
            batch = [ (port_id, obs, fut) ]
            while len(batch) < self.n_ports and (time.monotonic() - now) < self.tau_win/1e3:
                try:
                    d2, p2, o2, f2 = heapq.heappop(self.q)
                    if d2 < deadline:      # 更紧急 → 单独发，本批立即走
                        heapq.heappush(self.q, (d2, p2, o2, f2)); break
                    batch.append((p2, o2, f2))
                except IndexError:
                    break
            actions = self.workers.forward_batch([b[1] for b in batch])
            for (pid, _, f), act in zip(batch, actions):
                f.set_result(self.edge.execute(act, self.deadline_of(pid)))
```

---

## 5. W6 TOOL-API 详设（工具调用）

### 5.1 动作通道 → 工具原语映射（基于 F50-F52 的实证）

| 评测 API 通道 | 语义（实证） | 在工具层中的角色 |
|---|---|---|
| `action.pivot[0:3]` | 底盘平移指令（≡ base_command[0:3]） | `base_nudge` 的执行量（罕见使用） |
| `action.pivot[3]` | 躯干 yaw 指令（增益 0.407，偏置 −0.023） | `look_at` 的 yaw 分量 |
| `action.pivot[4]` | 躯干 pitch 指令（增益 0.549，偏置 +0.123） | `look_at` 的 pitch 分量 |
| `action.pivot[5]` | 未使用 | 保留 |
| `action.pivot[6]` | 基座参数（≈0.74，语义待确认） | **照抄专家常量**（不发明） |
| `action.left/right_arm` 或 `left/right_ee_pose_gripper_base` | 臂关节 / 末端位姿 | `servo_to`、`grasp`、`release`、`place_at` 的执行量 |
| `action.left/right_gripper` | 夹爪目标开度（实测范围 0.01–4.50） | `grasp`/`release` 的执行量 |
| `observation.state.lower_body[12:15]` | 腰部关节状态（**可观测**） | `look_at` 的闭环反馈 |
| `observation.state.*_ee_pose_gripper_base` | 末端位姿（可观测） | 所有工具的反馈信号 |
| `observation.images.*` | 四路相机 | `detect`/`verify_goal` 的输入 |

### 5.2 工具 schema

```python
@dataclass
class ToolCall:
    tool: str                      # look_at | servo_to | grasp | release | place_at | base_nudge | verify_goal
    args: dict
    budget: dict = field(default_factory=dict)   # {"max_steps": int, "deadline_ms": int}

@dataclass
class ToolResult:
    ok: bool
    progress: float                # 完成度 0..1（几何量）
    evidence: dict                 # 判据证据（距离、开度差、图像一致性）
    fallback: str                  # 未完成时的回退策略名
```

| 工具 | 输入 | 完成判据（可验证） | 回退 |
|---|---|---|---|
| `look_at` | 目标 3D 点 / 期望 yaw,pitch | `\|waist_state − 目标带\| < tol`（读 `lower_body[12:15]`）+ 目标在头部双目视野内 | 超时→保持当前姿态，标记该任务"无主动扫视能力" |
| `servo_to` | 锚点 id、末端目标位姿 | 锚点-末端距离 < ε（米制，U4 VIGIL） | 退回上一稳定位姿 |
| `grasp` | 锚点 id | 夹爪开度收敛到闭合阈 + 末端速度骤降（接触判据） | 松爪 + 重新 `servo_to` |
| `release` | — | 开度 ≥ 阈值 | 保持夹持 |
| `place_at` | 锚点 id（容器口/目标面） | 末端到目标点距离 < ε 且开度已张 | 保持夹持重试一次 |
| `base_nudge` | 速度指令（限专家包络内） | 视觉特征位移达预期 | 归零 |
| `verify_goal` | 子目标描述 | 目标几何一致（容器-物体相对位姿） | 继续原计划 |

### 5.3 `look_at` 闭环控制器（含增益标定与可用性自检）

```python
class TorsoCalib:
    """由官方数据集标定的一阶执行器模型（F52）+ 运行时闭环修正。"""
    def __init__(self, gain_yaw=0.407, off_yaw=-0.023,
                 gain_pitch=0.549, off_pitch=0.123):
        self.gy, self.oy, self.gp, self.op = gain_yaw, off_yaw, gain_pitch, off_pitch

    def command(self, yaw_goal, pitch_goal):
        return ((yaw_goal - self.oy) / self.gy,
                (pitch_goal - self.op) / self.gp)

    def feedback(self, waist_state):
        """waist_state = observation.state.lower_body[12:15]"""
        return waist_state[0], waist_state[2]     # 实测 yaw, pitch


class LookAtTool:
    def run(self, call: ToolCall, sess, deadline) -> ToolResult:
        yaw_goal, pitch_goal = call.args["yaw"], call.args["pitch"]
        # 1) 可用性自检：若评测机腰 DOF 不足或指令无效（腰部状态无响应），永久禁用
        if not sess.torso_available:
            return ToolResult(False, 0.0, {"reason": "torso_unavailable"}, "fallback_static")
        # 2) 增益标定 + 分段下发（避免一次大角度导致遮挡/碰撞）
        for _ in range(call.budget.get("segments", 3)):
            yaw_cmd, pitch_cmd = sess.calib.command(yaw_goal, pitch_goal)
            sess.write_pivot(yaw_cmd, pitch_cmd)
            sess.settle()
            y, p = sess.calib.feedback(sess.waist_state())
            if abs(y - yaw_goal) < 0.02 and abs(p - pitch_goal) < 0.02:
                return ToolResult(True, 1.0, {"waist": (y, p)}, "none")
        return ToolResult(False, 0.5, {"waist": sess.waist_state()}, "keep_current")
```

**可用性自检协议**（写入 M1 探针）：发一个**极小**的 yaw 指令（如 +0.02 rad），观察 `lower_body[12]` 是否变化：变化 → 腰可动；不变 → 评测机为 1 DOF 腰（只有 pitch）或关节不可动 → 永久禁用 `look_at` 并改用腕部相机/头部微动替代策略（B18）。

### 5.4 "何时扫视"的数据挖掘（数据集自带的监督信号）

专家在 31/32 任务恒定不动、只在 OrganizeTools 大幅扫视（F53）——说明"是否需要扫视"是**任务属性 + 场景状态**的函数。我们可以从 33,276 episodes 中挖掘：

1. 标注每 episode 的躯干轨迹（pivot[3:5] 已给出 yaw/pitch 的**命令序列**，实测 waist 状态可作为真值代理）；
2. 对每 episode 计算"扫视触发前 1 秒"的可观测特征：目标是否离开头部视野（用头部双目 + 标定做重投影）、腕部是否被遮挡（纹理一致性突变）、是否处于多目标扫描阶段（I2 进度头）；
3. 得到一个**判别式先验** $p(\text{scan}\mid\text{features})$，作为工具调用策略的 gating；先验 + 在线几何检测（目标出视野）双触发。

**收益量化**：扫视成本 = 额外帧数（直接吃掉步骤分的时间预算）；扫视收益 = 目标可见率与抓取成功率提升。E-U6.4 用回放层做**反事实扫描实验**：在同一 episode 上，分别用"扫视/不扫视"两种工具策略执行，比较 P3 进度推进率与"目标可见帧占比"。

### 5.5 工具调用策略层（planner 接口）

策略不直接输出连续动作，而是输出工具调用序列；执行器把调用展开为合法 chunk：

```python
class ToolPolicy:
    """VLA/LLM 只负责在工具层做选择与衔接；执行细节由 EdgeExecutor 负责。"""
    def __init__(self, vla, toolset, planner_prompt):
        self.vla, self.toolset, self.prompt = vla, toolset, planner_prompt

    def get_action(self, obs):
        sess = self.sess
        calls = self.vla_propose(obs, sess)          # 每次调用至多 1 个新工具调用
        plan = []
        for c in calls:
            plan.extend(self.toolset.expand(c, sess))  # 展开成 K 步内的动作序列
        plan = self.toolset.trim_to(plan, K=self.K, sess=sess)
        return self.postprocess(plan, sess)            # pivot 增益映射 + 限幅 + 指纹

    def vla_propose(self, obs, sess):
        """强制的工具语法：输出 JSON 工具调用；非法调用被丢弃并回退到安全原语。"""
        out = self.vla.generate(self.prompt, obs, sess.tool_state())
        try:
            call = ToolCall(**json.loads(out))
        except Exception:
            return [ToolCall("verify_goal", {})]
        return [call] if call.tool in self.toolset else [ToolCall("verify_goal", {})]
```

### 5.6 与官方计分的对齐

- 官方：每任务"得分点（满分 100）"，排行榜含"平均成功率"与"步骤分"（F36）→ **离散检查点计分**；
- 工具完成判据 = 离散子目标达成 → **把策略目标从"轨迹相似度"切换为"检查点达成数"**；
- 实现层：`I2 进度`（视频进度头）+ **工具完成事件流**共同构成每步的进度估计，供（a）奖励函数（b）步分预测（c）离线代理指标 P3 使用；
- **风险**：若步骤分实际是连续量（如"专家动作的相似度"），工具化仍有效（工具是达成手段），但代理指标 P3 需重定义 → M1 探针须确认步骤分语义（并入 F17-F20 复核）。

---

## 6. 推导与预算汇总

### 6.1 延迟预算（N=8 并发，K=8，30Hz）

$$\tau_{total}=\underbrace{\tau_{codec}}_{F\cdot1.35\text{ms}}+\underbrace{\tau_{win}}_{\le15\text{ms}}+\underbrace{\tau_B(B)}_{\text{GPU 批前向}}+\underbrace{\tau_{exec}}_{\le8\text{ms}}+\underbrace{\tau_{wire}}_{\sim\text{RTT}}$$

以 A 档（F=8）为例：10.8 + 15 + τ_B(8) + 8 + RTT ≤ 267ms ⇒ **τ_B(8) ≤ 233ms − RTT**；若 RTT=20ms，则 τ_B(8) ≤ 213ms，对应单请求批前向预算宽松——这修正了 U5 §2.1 里"τ_1=80ms 压线"的悲观估计（前提：N=8、K=8、30Hz）。**但 N 未公布（R20）**，且若 K 减小或 N 增大，需重新求解；该式可直接作为 E-U6.1 的验收判据。

### 6.2 并发吞吐（继承 U5 命题 F4）

$u=\frac{N}{B_{avg}}\cdot\frac{\tau_B(B_{avg})}{T_{call}}<1$；降级链保证了 $u\ge1$ 时**系统不崩、只是精度下降**（L1 复用续段），这是 U5 未有的**优雅失效**。

### 6.3 像素域距离（待测量的关键量）

定义训练-线上域距离 $D_{pix}=\|\phi(I_{train})-\phi(I_{online})\|$（$\phi$ 为编码器特征）。C1（色度不变性增广）应使 $D_{pix}$ 下降，判据见 E-U6.3。

### 6.4 扫视收益模型

$$\Delta P3 = P3(\text{scan}) - P3(\text{no-scan}),\qquad \Delta C_{scan}\approx \frac{\text{scan 帧数}}{\text{episode 帧数}}$$

OrganizeTools 中位 episode 915 帧 → 一次 22° 扫视若耗时 30 帧，代价 ≈3.3% 的时间预算；收益需 ≥3.3% 的进度推进才划算（E-U6.4 定量）。

---

## 7. 实验设计 v6（新增 E-U6.x；E-U1.x-E-U5.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U6.1** | **并发+截止期压测**（A/B/C 三档观测声明 × N∈{1,3,8} × 三种相位：错峰/半对齐/全对齐），实测 p50/p99/抖动、τ_B(B) 拟合、τ_codec、u；注入 GPU 慢化（×3）验证降级链 | p99 ≤ T_dl(=247ms)；抖动(P99−P50) ≤ 40ms；慢化下 0 次超时、100% 走降级且接缝跳变 ≤ ε；u<1 或正确分卡 |
| **E-U6.2** | **离线代理指标 vs 真机秩相关**：每轮真机提测后回灌 32 任务 (P1..P5) 与真机 (成功率, 步骤分) 做 Kendall τ；累积 ≥4 轮 | τ ≥ 0.5 的指标保留为排序器；τ<0.3 的废弃 |
| **E-U6.3** | **双侧像素域实验**（修正 E-U5.5）：同一帧分别过 {AV1 4:2:0 近似链 / 线上 JPEG q95 4:4:4 链 / +C1 色度增广 / +C2 ChromaRestore}，测 $D_{pix}$ 与下游动作一致率 | C1 使 $D_{pix}$ 下降 ≥20% 且动作一致率不降；C2 若优于 C1 则采用 C2 |
| **E-U6.4** | **扫视反事实实验**：OrganizeTools + 多目标收纳任务上对比 {不扫视 / 专家扫视 / 判别式先验扫视} | 进度推进率 P3 提升 ≥5%；扫视时间代价 ≤5% episode 帧数 |
| **E-U6.5** | **躯干可用性自检协议**：在回放层模拟 {腰 3 DOF / 腰 1 DOF / 指令无效} 三种评测机，验证自检与降级 | 三种情形下 `look_at` 均能正确启用/禁用，误启用率 0 |
| **E-U6.6** | **工具完成判据校准**：在 33,276 eps 上验证各判据（夹爪开度、接触检测、锚点距离、容器-物体相对位姿）与人工/专家事件的一致性 | 各判据 F1 ≥ 0.9（夹爪事件），几何判据误差 < 10mm |
| **E-U6.7** | **工具 vs 直出基线**：回放层对比 {直出连续 chunk / 工具展开} 的 P1..P4 | P3 提升 ≥5% 且 P1 不劣于 5% |
| **E-U6.8** | **增益标定跨任务一致性**：32 任务上重跑 pivot↔waist 拟合，检验 (0.407/0.549) 的跨任务稳定性 | 跨任务斜率变异系数 <20%；否则按任务分别标定 |
| **E-U6.9** | **端侧栈 WCET 实测**：EdgeExecutor 在最坏输入下的单步耗时分布（P99.9） | P99.9 ≤ 8ms；零 malloc（热路径无分配） |

**止损点**：E-U6.1 若 p99 超标 → 先降观测档位（§4.4），仍超 → 分卡；E-U6.4 若扫视无收益 → `look_at` 降级为仅"目标出视野时被动微调"；E-U6.6 若判据 F1 < 0.8 → 对应工具退回"超时即回退"，不进入在线；E-U6.8 若跨任务不稳定 → 每任务标定表 + 运行时小样本自标定。

---

## 8. 风险登记簿 v6（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R25** | 评测机器人腰 DOF/外参与数据采集机不同（B18）→ `look_at` 无效或视角变化与训练不符 | 主动感知失效 | 中高 | E-U6.5 自检 + 永久降级 + 腕部/头部微动替代 |
| **R26** | 回放代理与真机秩相关弱（B19）→ 离线选型误导 | 浪费提测名额 | 中 | E-U6.2 持续校准；代理只用于粗筛，边界样本仍用真机 |
| **R27** | 像素域建模错误（AV1/ISP 参数未公开） | 增广收益为负 | 中 | C1 不依赖未知参数（不变性优先）；E-U6.3 以 D_pix 实测为准 |
| **R28** | 工具判据误判引发连锁失败 | 单任务崩溃 | 中 | 每工具强制回退 + 连续失败计数熔断（连续 2 次失败 → 退化为纯 VLA 直出） |
| **R29** | 降级链长期被触发（L1 常态） | 精度隐性下降 | 中 | E-U6.1 注入慢化后统计降级占比；占比 >20% 视为部署不达标 |
| **R30** | N 未公布导致容量规划反复（R20 继承） | 部署返工 | 高 | 端口/分卡/档位全部参数化；启动脚本按 N 自动选档 |
| **R31** | 步骤分语义若为连续量，代理指标 P3 需重定义 | 离线度量失效 | 中低 | M1 探针确认（F17-F20 复核）；工具化本身不依赖该假设 |
| **R32** | 视频数据 1.2TB 存储/带宽压力 | 回放层不可行 | 中 | 只回放评测所需 episode 子集；LRU 缓存；按任务分片 |
| **R33** | 指令改写未见过 → 工具选择错 | 泛化失败 | 中 | 工具策略以视觉几何为主、指令仅弱条件；E-U6.7 用留出改写做泛化测试 |
| R15-R24 | 继承 U4/U5（R15-R19 U4；R20-R24 U5） | 同前 | — | 同前 |
| R1-R14 | 继承 U2-U3 | 同前 | — | 同前 |

---

## 9. U7 轮待办

1. **TWIN-LOOP 骨架**（像素链 + 协议层 + 回放层）并跑通 32 任务；
2. **EdgeExecutor 原型 + E-U6.1/E-U6.9**（含降级链与接缝连续性）；
3. **TOOL-API v1**：`look_at`（含 E-U6.5 自检）、`servo_to`/`grasp`/`release`/`verify_goal` 判据（E-U6.6）；
4. **增益标定跨任务复验**（E-U6.8）与 `TorsoCalib` 参数固化；
5. **"何时扫视"判别式先验挖掘**（33k eps）+ E-U6.4；
6. **E-U6.3 双侧像素域实验**（含 C1/C2）与 E-U5.5 的修正结案；
7. **F17-F20 复核**（提测次数/超时/步骤分语义）→ 修正 P3 与风险 R31；
8. **W1 与 W5 合并实现**（EDF 微批 + 降级链一套代码），产出提测版部署包。

---

## 10. U6 一句话押注

**本轮最值得押注的是 W6 TOOL-API：数据已经把 `action.pivot` 判决为「躯干 yaw/pitch 指令」并给出可辨识的执行器增益（0.407 / 0.549），评测 API 因此允许我们在真机上改变躯干朝向——「主动视角」第一次成为可用、可验证、可归因的工具；把策略从连续轨迹模仿改造成「工具调用 + 离散检查点完成」，既对齐官方 100 分步骤分，又用测得几何而非外观记忆去吃「未见物品」类泛化，而 TWIN-LOOP 提供离线度量、EMBED-EXEC 提供截止期内的确定性交付——这是谱系中第一个由「官方未文档化能力 + 官方计分方式 + 官方数据集监督信号」三重事实同时支撑的差异化杠杆。**

**当前方案最大风险**：W6 的前提是**评测机器人腰部可动**（F51/F52 来自数据采集机），而评测机硬件配置未知（B18、R25）——若评测机为 1 DOF 腰或躯干指令无效，`look_at` 整条线作废，工具化只剩"几何伺服 + 夹爪事件"这一半；缓解已内建（E-U6.5 运行时自检 + 永久降级 + 腕部替代策略），且 TWIN-LOOP/EMBED-EXEC 两个 P0 独立成立、不依赖该前提。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U6 轮想法区：UniBot 参赛创新点 · 灵感循环第 6 轮

**灵感词**：仿真到现实、嵌入式系统、工具调用
**谱系定位**：U1 立感知地基（SC2M）→ U2 立执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15、探针飞轮）→ U4 立感知几何层（VIGIL）→ U5 立基础设施杠杆（W1 FLEET-SERVE / W2 底盘纪律 / W3 几何奖励）。本轮三个词合围的，是 U1-U5 一条**始终无人认领的纵轴：把"不可见的真机评测"变成"可离线推演、可实时执行、可工具化分解"的系统**。状态文件谱系已到 U5，故按**第 6 轮深化**处理（延续而非推倒）。

---

## 0. 本轮先做的方向纠偏（避免把预算烧错地方）

灵感词「嵌入式系统」最容易被误读成"把 VLA 塞进 G1 本体"。但官方流程写得很清楚（F36 第 5 步）：**模型由选手自行部署，评测系统通过网络远程接入我们的服务**。也就是说：

- **本体算力不是我们的约束**——评测跑在我们的机器上，机器配置自选；
- 那么"嵌入式"到底指什么？本轮给出的答案是三条**确实成立**的落点：
  1. **我方部署栈的实时性/确定性**：官方会统计"每步响应延迟及其变异性"（F41 第 6 节、F38），这在工程上就是实时系统的 WCET 与抖动问题；
  2. **CPU 边缘执行器**：几何伺服、夹爪状态机、限幅与指纹这类**确定性算法**根本不需要 GPU，把它们放在预分配内存、CPU 亲和、无锁队列的实时线程里，既降延迟又降方差；
  3. **观测声明即资源分配**：官方协议里 `obs_delta_indices` 与 `image_resize` 是**我们填的表**，它同时决定网络载荷和我方 JPEG 解码 CPU 成本——这是一个必须被当作嵌入式资源问题来优化的接口旋钮，而不是照抄示例。
- 顺带一条 G1 硬件事实（F57）：官方规格写明 G1 **基础算力只有 8 核 CPU**，GPU 需外接（"High Computing Power Module ... such as Orin"）；腰关节 G1 为 1 DOF / EDU 为 1+2 DOF。评测机器人配置未知 → 任何"依赖特定腰 DOF 数"的方案都必须带运行时自检。

**纠偏结论**：本轮的「嵌入式」= **截止期驱动的实时执行栈（在我方机器上）**；「仿真到现实」= **用官方同源校验器 + 官方数据集搭出的赛事级数字孪生（不是通用物理仿真器）**；「工具调用」= **把未文档化的动作通道抽象成可验证的工具原语**。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F44** | 数据集为 **LeRobot v3.0**，`robot_type=unitree_g1`；32 个任务集合计 **33,276 episodes / 18,282,246 frames @30fps = 169.3 小时**（官网口径"32000 演示样本 / 169 数据小时"，本轮给出精确值）；每任务 969–1533 episodes | huggingface.co/datasets/unitreerobotics/G1_Dex1_*/meta/info.json（本轮全 32 个数据集遍历） |
| **F45** | 相机命名映射：数据集视频键为 `observation.images.head_stereo_left / head_stereo_right / wrist_left / wrist_right`；评测 API 键为 `cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist` —— **一一对应**，训练与评测的相机拓扑相同 | meta/info.json `features` vs README §2 观测目录 |
| **F46** | **官方公开了相机标定**（`meta/info.json → camera_params`）：头部双目 `camera_matrix_left/right`（fx≈238.6/236.0, cx≈302.5/316.0, cy≈265.6/267.2）、`dist_coeffs`(5)、`R`、**`T=[-46.42, 3.47, -3.96] mm`（基线≈46.4mm）**、`rectified=true`；腕部为 **RealSense D435**（color + ir1 + ir2，`distortion.inverse_brown_conrady`） | 同上 |
| **F47** | **训练视频编码 = AV1 / yuv420p（4:2:0 色度下采样）/ 480×640 / 30fps**；而线上传输是 JPEG q95 **4:4:4**（F41）→ **训练侧与线上侧存在色度分辨率不对称**（U5 未察觉） | meta/info.json `features.*.info.video.*` |
| **F48** | 数据集动作空间**远大于**评测 API：数据集有 `left_leg/right_leg(6)`、`lower_body(15)`、`waist_action_joint(3)`、`action_torso(6)`、`action_d435(6)`、`base_command(4)`、`gripper_controls(4)`；评测 API 只有 `pivot(7)` + 双臂 + 双夹爪 | meta/info.json `features` vs README §3 动作目录 |
| **F49** | **`action.lower_body` 与 `observation.state.lower_body` 逐帧完全相等**（max\|Δ\|=0.0）；`observation.state.waist_state_joint` ≡ `lower_body[12:15]`（max\|Δ\|=0.0）；`lower_body[0:6]=left_leg`、`[6:12]=right_leg` → **15 维下半身是状态回显，不是独立指令通道** | 本轮 parquet 逐帧比对（PlugCharger/OrganizeTools） |
| **F50** | **`action.pivot[0:3]` ≡ `action.base_command[0:3]`、`action.pivot[6]` ≡ `action.base_command[3]`（max\|Δ\|=0.0）** | 同上 |
| **F51** | **pivot 语义判定（逐帧相关，OrganizeTools 40 eps / 36,961 帧）**：`pivot[3]` ↔ 躯干 yaw（`torso_act[5]` r=**0.781**、`waist[0]` r=**0.784**、D435 横向偏移 r=**0.818**）；`pivot[4]` ↔ 躯干 pitch（`torso_act[4]` r=**0.836**、`waist[2]` r=**0.822**、`d435_act[4]` r=**0.837**）；`pivot[5]` 恒 0 | 同上 |
| **F52** | **执行器增益（系统辨识，一阶模型）**：`waist_yaw ≈ 0.407·pivot[3] − 0.023`（r=0.784）、`waist_pitch ≈ 0.549·pivot[4] + 0.123`（r=0.822）→ **发 0.15 实际只到 ≈0.205**；且 `action.waist_action_joint` ≠ `observation.state.waist_state_joint`（max\|Δ\|=0.027，典型跟踪误差） | 同上 |
| **F53** | **专家主动扫视分布**：31/32 任务 pivot **逐帧恒定**（PlugCharger 40 eps 全为 `[0,0,0,0,0.15,0,0.74]`）；OrganizeTools 每 episode **躯干 yaw 幅度 P50=0.390 rad(22°)、P90=0.490 rad**，**pitch 幅度 P50=0.397 rad(23°)** | 同上 |
| **F54** | **每任务 1 个 task_index，指令串是 5 条同义改写**（以 `@` 连接），所有 episode 共用同一串 → 语言鲁棒性是数据集的**显式设计维度**；评测时 `observation.language` 为单串 → 可能是未见改写 | meta/tasks.parquet + meta/episodes/chunk-000/file-000.parquet |
| **F55** | 官方 `example_policy.py`：声明 **3 路相机**（`cam_left_high`/`cam_left_wrist`/`cam_right_wrist`，**无 `cam_right_high`**），各 `[-10,-5,-2,0]` → **每请求 12 张 JPEG**；`image_resize`：left_high→240×320、left_wrist→128×128、right_wrist 原生 480×640；`action_chunk_size=8`；**pivot 全零** | raw.githubusercontent.com/.../example/example_policy.py |
| **F56** | **JPEG 编解码实测（本地，同 q95/4:4:4）**：480×640 平滑图 编码 1.60ms / **解码 1.35ms**、68KB/帧；噪声图 4.68/6.21ms、726KB/帧；4 帧解码 5.41ms；4:2:0 变体 49KB、解码 1.06ms | 本轮本地基准（Pillow/libjpeg-turbo） |
| **F57** | G1 官方规格：**基础算力 8 核高性能 CPU**，GPU 需外接（Orin 等）；腰关节 G1=1 DOF / EDU=1+2 DOF；腰关节范围 Z±155°、X±30°、Y±30°；传感含 Depth Camera + 3D LiDAR | unitree.com/g1 |
| **F58** | 榜单页与运行记录页仍为「**即将发布 Coming Soon**」（2026-12-12）；DuckDuckGo 返回 CAPTCHA、Bing 结果不相关；官网对 curl 被腾讯 EdgeOne WAF 拦截（webfetch 渲染通道可通）→ **H-0（榜首<30%）仍无法程序化核实，维持弱先验** | unibot.unitree.com/{leaderboard,runs}.html + 搜索失败记录 |
| **F59** | 官方提交仓库极简（README×2 + example×4 + policy×2 + requirements），**无评测细则文档**；但 `example/example_env.py` 是**可复用的严格校验器**（metadata/动作形状/dtype/token 全检），`run_client.py` 是**评测端模拟器** —— 官方亲手给了我们"仿真评测台"的两个零件 | api.github.com/repos/unitreerobotics/unibot_submission/git/trees/main |
| F38/F41/F36/F37/F39/F40/F42 | U5 已核实，**本轮逐条复验无变化**（多机 N 端口条款、参考实现事件循环内同步推理、官网 7 步流程、榜单未发布、32 任务清单、示例实现、轮足方法论） | 同 U5 来源 |

**本轮最重要的三个事实**：**F51+F52+F53**（pivot 是躯干 yaw/pitch 指令，且有可辨识的增益，专家会主动扫视）、**F47+F56**（训练/线上像素域不对称 + 编解码成本可测）、**F59**（官方同源校验器可复用 → 数字孪生的真值锚已就位）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「仿真到现实」：不造通用物理仿真器，造**赛事级数字孪生**

绝大多数"sim2real"思路在机器人赛场上会滑向 Isaac/MuJoCo + G1 资产重建物理仿真。本轮判定**这条路应当剪掉**，理由有三：(a) 投入巨大且与真机评测相关性弱；(b) 桌面操作的成败主导因素是**几何对准 + 物体状态**，而非接触动力学精度；(c) 我们的真正痛点不是"没有仿真"，而是**"没有提测名额"**——官方流程要邮件审批 + 预约时段（F36），迭代预算极稀缺。

于是「仿真到现实」被重新定义为：**用官方数据集 + 官方校验器 + 官方协议，重建一个"评测协议的数字孪生"，把每一次真机提测之前能做的选择全部前置到离线**。三层结构：

- **像素层孪生**：训练侧是 AV1 4:2:0 解码（F47），线上侧是 JPEG q95 4:4:4（F41）。U5 的 E-U5.5 只模拟了线上侧，**这是上一轮实验设计的偏差**（本轮记为教训 F60）。正确做法是把**两侧都建模**，并提出"色度分辨率补偿算子"把训练域对齐到线上域；
- **协议层孪生**：N 端口并发（F38）、chunk 执行语义（README §3：返回 K 步，依次执行完才再次调用）、`reset()` 的 episode 边界、`obs_delta_indices` 的历史填充规则（历史不足时用首帧填充）、`image_resize` 由**评测端**用 cv2.resize 双线性完成（README §2）——这些全部可以在本地精确复刻；
- **回放层孪生**：LeRobot 数据集自带全量观测（4 路视频 + 全状态）与全量专家动作 → 可以把"我们的策略"挂到录制的观测序列上，做**反事实回放**（观测来自专家轨迹，动作来自我们的策略）。

必须清醒的一点：**回放是开环代理**，闭环误差会累积。所以数字孪生的定位不是"预测成功率"，而是**排序器**——在多个候选（模型权重、伺服参数、观测声明、工具组合）之间做相对选择。其有效性靠"与真机的秩相关"校准，而不是绝对值。

### 2.2 「嵌入式系统」：把评测协议当作**硬实时调度问题**

评测协议有三个被忽视的实时性质：

1. **chunk 语义**：一次 `get_action` 返回 K 步，评测端**全部执行完**才再次调用。若 K=8、30Hz，则调用节奏 ≈ **267ms**，我们必须在 267ms 内交付下一个 chunk，否则机器人**停顿**。注意：停顿不改变"机器人做了几步"，但会拖长 episode、并被计入官方统计的延迟分布。
2. **参考实现把推理放在 asyncio 事件循环里同步执行**（F41①）→ 单请求就把整个服务阻塞；N 端口并发下 p99 ≈ N·τ。U5 的 W1 解决了吞吐与显存，本轮补上它没解决的两件事：**① 推理没在截止期内怎么办（降级链）② 观测声明的成本是多少（资源旋钮）**。
3. **每步延迟及其变异性会被统计并可能与结果并列展示**（F41 第 6 节）→ 抖动的代价和均值一样真实。确定性来自：预分配缓冲（热路径零 malloc）、CPU 亲和、固定线程优先级、批窗口固定上界、以及**降级动作的硬上界**。

由此得到一条反直觉但可验证的设计原则：**"迟到的 chunk"应该表现为"安全的停顿"，而不是"动作跳变"**。做法是给相邻 chunk 加**接缝连续性约束**：下一 chunk 的首步与上一 chunk 的末步的差 ≤ ε，于是即使下一个 chunk 迟到 200ms，机械臂也只是"停住再继续"，而不是跳到一个新位姿。这一条把延迟问题转成了轨迹质量问题，属于典型的嵌入式思维（不追求快，追求**失效方式可预测**）。

### 2.3 「工具调用」：把**未文档化的动作通道**变成可验证原语

U1-U5 一直把 `action.pivot` 当"未知语义、可能全零即可"的通道（F32/F40/F55）。本轮数据直接把它判了刑（F50/F51）：

| pivot 维 | 判定 | 证据 |
|---|---|---|
| pivot[0:3] | 底盘平移指令 ≡ `base_command[0:3]` | max\|Δ\|=0.0 |
| pivot[3] | **躯干 yaw 指令** | r=0.78~0.82 对躯干 yaw/腰 yaw/D435 横向偏移 |
| pivot[4] | **躯干 pitch 指令** | r=0.82~0.84 对躯干 pitch/腰 pitch/D435 pitch |
| pivot[5] | 恒 0（未使用） | 全 32 任务 std=0 |
| pivot[6] | ≡ `base_command[3]`，≈0.74 恒定（疑似基座高度/模式参数，语义待确认） | max\|Δ\|=0.0，std 0.003~0.012 |

**这意味着评测 API 允许我们在真机上改变躯干朝向，也就是改变所有相机的视角**。U4 的 VIGIL 一直把"主动扫视（APW）"压在"语义未确认"的冻结区里，本轮可以解冻，而且**数据集自带监督信号**：OrganizeTools 的专家每 episode 扫视 yaw 22°、pitch 23°（F53），31/32 任务专家一动不动——"何时该扫视"完全可以从数据里反推。

再叠加一条被忽略的事实：**`observation.state.lower_body[12:15]` 就是腰部关节状态**（F49），也就是说**躯干当前姿态在评测时是可观测的** → 闭环的 `look_at` 控制器完全可实现：发指令 → 读腰部关节 → 判断是否到位 → 再发修正。

于是"工具调用"在本赛道的正确形态不是 LLM 调 API，而是：**把动作空间拆成一组"带完成判据的原语"，策略只负责选择与衔接原语，原语内部用闭环几何/状态伺服执行**。工具集（初步）：

| 工具 | 展开为 | 完成判据 | 失败回退 |
|---|---|---|---|
| `look_at(dyaw,dpitch)` | pivot[3:4] 指令（经增益标定） | 腰部关节状态到达目标带 | 超时则保持当前姿态并标记不可用 |
| `servo_to(anchor, ee)` | 臂关节/末端位姿 | 锚点-末端距离 < ε | 退回上一稳定位姿 |
| `grasp(anchor)` | 末端位姿 + 夹爪闭合 | 夹爪开度收敛 + 末端微位移 | 松爪并重规划 |
| `release()` | 夹爪张开 | 开度达阈值 | 保持夹持 |
| `base_nudge(v)` | pivot[0:3] | 视觉特征位移达预期 | 归零 |
| `verify_goal()` | 纯观测 | 子目标几何一致 | 继续原计划 |

工具化的三个实质收益：

1. **泛化**：工具依赖**测得的几何**，不依赖学习到的外观 → 对"未见物品"这一类泛化场景天然更稳（5 类泛化场景里的硬骨头）；
2. **计分对齐**：官方是"得分点（满分 100）"的**离散检查点**计分（F36），工具的完成判据与检查点天然同构 → 优化目标从"像专家"切换为"完成更多检查点"；
3. **可归因**：提测名额稀缺，必须知道"是哪一步、哪个工具失败"。工具化让每次动作都带归因标签，这是把有限真机试错变成**可累积信息**的唯一办法。

### 2.4 交汇命题：**"离线度量 → 实时执行 → 工具分解"三层闭环**

三个词不是并列，而是有依赖方向的链：

- **TOOL-API（工具层）** 提供**可分解、可验证、可归因**的动作语义；
- **TWIN-LOOP（孪生层）** 提供**离线度量**，使工具组合、伺服参数、观测声明可以在不消耗真机名额的前提下被排序选择；
- **EMBED-EXEC（执行层）** 提供**截止期内的确定性交付**，让工具调用在 N 端口并发下仍然平稳。

没有孪生，工具层无法选型；没有执行层，工具层在真机上会被延迟抖动打碎；没有工具层，前两层只是在优化一个"模仿得像"的分数，而官方计分是离散的。

---

## 3. 本轮关键结构性发现（带数字）

1. **动作通道"信息坍缩"**（F48/F49/F50）：数据集动作空间 ≈ 50 维，评测 API 只有 ~21 维，且 15 维下半身是状态回显。**这说明数据集的动作分布不能直接照搬到评测接口**——任何"在数据集上训一个 50 维动作头"的方案在评测时无法表达。这是 U1-U5 未曾明说的一条**接口-数据错配**。
2. **官方示例在 31/32 任务上 pivot 全零是分布外动作**（F53/F55）：专家恒为 `[...,0.15,...,0.74]`，示例发全零 → B15 从"可疑"升级为**确证**（B16）。不过要注意：由于 pivot[3:5] 是躯干指令，全零 = "命令躯干 pitch 回 0"，会把手臂高度基准改变 → 对需要桌面作业的任务，姿态变化会直接改变可达域。
3. **指令的 5 改写结构**（F54）：数据集刻意做了语言扩增，评测给的是其中一条或新改写 → **策略不能依赖对指令字符串的精确解析**；工具层必须以视觉几何为主判据，指令只作弱条件。
4. **运动学基线**（本轮实测）：PlugCharger 左末端每帧位移 P50=0.48mm、P90=4.03mm、最大 24.1mm（P50 速度 0.015 m/s）；OrganizeTools P50=2.94mm/帧（0.088 m/s）；`\|cmd_ee − state_ee\|` P50=10.7mm、P95=26.9mm（存在稳定的跟踪滞后）；episode 时长中位数 466 帧(15.6s) / 915 帧(30.5s) → **K=8 时每 episode 约 58~115 次调用**，这是延迟统计的样本量，也是"慢"的代价被稀释的地方。
5. **接口成本已经可量化**（F56）：解码 1.35ms/帧（480×640 平滑图）→ 官方示例的 12 帧/请求 ≈ 16ms CPU + ≈0.8MB 载荷；我们若要 4 路相机 ×2 帧 = 8 帧 ≈ 11ms + 0.55MB。**观测声明是延迟预算的第一顺位旋钮**，且它由我们自己填表（F55）。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **W1 FLEET-SERVE** | 保留架构；微批窗口改为**截止期优先队列（EDF）**：批内按 deadline 排序，超时立即单独发；新增"截止期未达 → 降级链" |
| **W2 底盘纪律** | **方向修正**：原"专家统计量模仿"降级为**常量回退**（31/32 任务的正确做法其实是照抄专家常量 `[0,0,0,0,0.15,0,0.74]` 而非全零）；新增**主动 look_at 工具**（仅在目标离视野/被遮挡时启用），且必须过增益标定 |
| **W3 G-in-R** | 继承；几何真值管线改为在 TWIN-LOOP 的回放层上批量跑（F46 标定已就位，深度真值更准） |
| **U4 VIGIL** | 几何主体不变；**离线验证解冻**（TWIN-LOOP 有真实图像 + 官方标定，不必等 M1 探针）；在线集成仍冻结至 M1（新增理由：评测机配置未知，需先确认 waist 可观测/可动） |
| **U2 执行内核（I2/I9/I10）** | I2 进度估计由"视频进度头"扩展为"**工具完成判据 + 几何进度**"双通道；I9 接口层新增工具层抽象；I10 奖励端接入工具级稀疏奖励 |
| **U3 策略件（I12-I15）** | **I12 pivot 语义问题本轮结案**（F51/F52，附增益模型）；I12 改名为"躯干/底盘执行器标定"，职责从"语义猜测"变为"增益标定 + 运行时自检"；I13 探针新增"躯干指令可用性探测"（评测机器人可能是 1 DOF 腰，F57）；I14 指纹保留（工具化后指纹对象从"整段动作"改为"工具调用序列"） |
| **新增 W4** | **TWIN-LOOP**：像素/协议/回放三层数字孪生 + 离线代理指标 + 与真机的秩相关校准 |
| **新增 W5** | **EMBED-EXEC**：CPU 实时边缘执行器 + GPU 批推理提议者 + EDF 截止期调度 + 降级链 + chunk 接缝连续性约束 + 观测声明预算模型 |
| **新增 W6** | **TOOL-API**：6 个工具原语 + 完成判据 + 回退 + 工具调用策略层 + 与离散步骤分的对齐 |
| **新增 F60（教训）** | U5 的 E-U5.5 只模拟线上 JPEG 域、忽略训练侧 AV1 4:2:0 → 域差建模不完整，本轮修正为双侧建模 |

---

## 5. 瓶颈假设更新（H-2 v6）

| 编号 | 更新 |
|---|---|
| **B16（新·确证）** | 官方示例的 pivot 全零在 31/32 任务上是分布外（专家恒 `[0,0,0,0,0.15,0,0.74]`）；且 pivot[3:5] 是躯干指令 → 全零会改变姿态基准与可达域 |
| **B17（新）** | 接口-数据错配：数据集 ~50 维动作 vs 评测 API ~21 维有效通道（下半身为状态回显）→ 直接在数据集上训动作头会浪费容量甚至学到不可表达的行为 |
| **B18（新）** | 评测机器人硬件配置未知（腰 DOF 1 vs 3、GPU 有无、相机外参个体差异）→ 任何依赖特定硬件能力的策略必须带运行时自检与优雅降级 |
| **B19（新）** | 回放域代理指标与真机的秩相关未经验证 → TWIN-LOOP 只能当排序器，不能当预测器 |
| **B14（升级）** | 编码域差从"只有 JPEG"升级为"**训练 AV1 4:2:0 vs 线上 JPEG 4:4:4 的色度不对称 + 双线性 resize**" |
| **B15（升级）** | 底盘通道风险升级为 B16；新增"躯干指令可用性"子风险 |
| **B13 深度歧义** | 维持 U4；本轮补强：F46 已公开双目外参（基线 46.4mm，已校正），离线深度真值精度大幅提升（不再是假设） |
| **B6 延迟可信度** | 扩展：新增"截止期未达"与"chunk 接缝跳变"两个子项 |
| B1-B5/B7-B13 | 维持 U3-U4 |

---

## 6. 剪枝与留枝（U6 版）

- **新增留枝**：W4 TWIN-LOOP（P0，离线可开）、W5 EMBED-EXEC（P0，提测前必做）、W6 TOOL-API（P0/P1，核心差异化）。
- **显式剪枝**：
  1. **通用物理仿真器（Isaac/MuJoCo + G1 资产）**——投入产出比极低，且与"离散检查点计分"的相关性弱；由数据驱动孪生替代；
  2. **把 VLA 部署到 G1 本体**——官方流程是选手自部署，本体算力不是约束（F36 + F57）；
  3. **在数据集 50 维动作空间上直接训动作头**——B17 判定不可表达；
  4. **对指令字符串做精确解析/槽位填充**——F54 表明评测指令是同义改写甚至新改写；
  5. **换 RL 算法 / 自研 VLA 架构**——维持 U3 剪枝。
- **降格**：U4 VIGIL 的**在线**集成仍冻结至 M1；**离线**验证解冻（TWIN-LOOP 自带真实图像与标定）；W3 仍为 P1。

---

## 7. U7 轮待办

1. **TWIN-LOOP 骨架落地**：像素域算子链（AV1 4:2:0 → 可选色度补偿 → cv2 双线性 resize → JPEG q95 4:4:4）+ 官方 `example_env.py` 校验器复用 + 回放层驱动器；
2. **E-U6.2 离线代理指标**与"真机秩相关"校准协议（每轮真机提测后回灌校准样本）；
3. **EMBED-EXEC 原型**：CPU 实时执行器（预分配 + 亲和 + EDF）+ 降级链 + 接缝连续性约束；E-U6.1 并发/截止期压测；
4. **TOOL-API v1**：`look_at` 闭环控制器（含增益标定与"评测机器人不可用"探测）、`servo_to`/`grasp`/`release`/`verify_goal` 的完成判据；
5. **"何时扫视"的数据挖掘**：从 32 任务专家 torso 轨迹反推触发条件（目标离视野/遮挡/多目标扫描），作为工具调用的策略先验；
6. **I12 收尾**：增益模型跨任务一致性检查（32 任务 × pivot 语义复验）、评测机自检协议写入 M1；
7. **F17-F20 复核**（提测次数/时段/超时）与 **E-U5.5 修正为双侧像素域实验**（含色度补偿算子）；
8. **W1 FLEET-SERVE 与 EMBED-EXEC 的合并实现**（EDF 微批 + 降级链一套代码）。

---

## 8. U6 一句话押注

**本轮最值得押注的是 W6 TOOL-API：数据已经把 `action.pivot` 的语义判决为「躯干 yaw/pitch 指令」并给出可辨识的执行器增益（0.407 / 0.549），而评测 API 允许我们在真机上改变躯干朝向——于是「主动视角」第一次成为一项可用、可验证、可归因的工具；把策略从连续轨迹模仿改造成「工具调用 + 离散检查点完成」，既对齐官方的 100 分步骤分，又用测得的几何而非外观记忆去吃「未见物品」类泛化，而 TWIN-LOOP 提供离线度量、EMBED-EXEC 提供截止期内的确定性交付——这是谱系中第一个「由官方未文档化能力 + 官方计分方式 + 官方数据集监督信号」三重事实同时支撑的差异化杠杆。**
<!-- IDEA:END -->
