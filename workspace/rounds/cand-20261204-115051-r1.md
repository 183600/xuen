<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B13（灵感循环 · 机械臂抓取 / 数据集构建 / 场景泛化）

**本轮随机灵感词**：机械臂抓取、数据集构建、场景泛化

**消歧与编号说明**：继续按「宇树科技 UniBot 世界挑战赛」理解（官网 unibot.unitree.com 已核实：32 任务 / 32000 episodes / 成功率+步骤分双指标 / 榜单 Coming Soon）。用户提示模板标「第 1 轮」，但状态文件中 UB-B12 已自标「新实例第 1 轮」→ 按跨轮连续性取**第 2 轮**，顺延编号 **UB-B13**；承接 UB-B12（SENTRY：PGT/RTC/MFD），开启「FORGE（熔炉）」子线——哨兵负责发现失败与兜底节奏，熔炉负责把失败与演示锻造成抓取鲁棒性与场景泛化。

**本轮定位**：B12 的 MFD 回答「失败之后怎么办」（检测+恢复）；B11 的 SLCE 曾设想「失败变训练数据」但被降级为 backlog（当时缺 base、缺微调通道）。本轮三个灵感词恰好接上这条断链：
①**机械臂抓取** → 32 任务几乎全部以「抓取」为原子动作（HangCup / FruitCollection / PlugCharger / PickOutBatteries / ToolboxStorage…），抓取是成功率第一杠杆 → 把 MFD 的事后诊断**前移**为事前/事中防护（GGF）；
②**数据集构建** → 本轮检索确认 unifolm-wla 的 LoRA 微调全流程开源（Base 权重+配置+model_server+评测 harness，F12），且暴露一个关键断层：**WLA-Base 的 Dex1 训练配置含 head_stereo 键，而评测 obs 只有 4 路 RGB（F13）** → 数据工程第一要务是「观测 schema 对齐」，其次才是几何一致增强与判决飞轮（DEX-Forge）；
③**场景泛化** → 规则手册不可达、5 类泛化场景细节未知 → 与其猜场景，不如把「场景偏移」参数化成 5 个物理轴做压力测试，并把增强引擎反用作体检生成器（SGS）。

**检索核实（新增 F11-F13；F1-F10 继承 B12，检索日期均 2026-12-04）**：

1. **F11（抓取语义在数据集中齐备）**：G1_Dex1_HangCup README——Dex1 夹爪单通道，量程 **5.5（全开）→ 0.0（全闭）**；obs 含 left/right_ee_pose_gripper_base（base 系 6-D EE 位姿）、state_d435（D435 相机位姿）、**recomputed_ee_valid**（重算 EE 有效性标志）；action 含 base 系**目标 EE 位姿**与夹爪指令 → 挖「进近轴/预抓取距离/闭合口径/闭合时机」所需信号齐备，且 recomputed_ee_valid 可做质量过滤。规模：1.04k episodes / 194,564 rows / 8.8GB / 30fps / 4 相机 AV1。
2. **F12（微调通道全流程确认）**：github unifolm-wla README + docs/train_action_expert_en.md——UnifoLM-WLA-1.0（6B，~2500h 真机数据，64 任务）**Base 权重 2026-09-28 开源**；微调默认冻结 VLM（qwen_vl_interface）只训 DiT action expert，**单张 24GB GPU 可跑**；**LoRA 双通道**（VLM 与 action_model 各自 r=16/α=32 配置块，产出 adapter-only checkpoint）；附 **model_server**（websocket/msgpack action server，Dex1 动作空间，`_ACTIVE_SLOT_SPECS`）与 **eval_local_episode.py**（chunk 逐块对比预测/真值动作的本地评测 harness）。
3. **F13（schema 断层实锤，本轮最重要的修正）**：unitree.yaml 数据配置中 **Dex1 源 image_keys=unitree_img_with_stereo（含 head_stereo_left/right）**，WBT 源才是无立体键 → WLA-Base 的 Dex1 训练分布含立体流，而评测 obs 目录只有 4 路 RGB（F2）。B12 只标注了「立体可离线学」；本轮升级为「**微调数据必须先做 schema 对齐**」。
4. **对 B12 的补强**：RTC 的「N 端口共享后端」从纯方案升级为「有官方参考实现」（model_server 端口可配、msgpack、Dex1-only adapter 与 UniBot-V1 夹爪一致）。

**直觉与动机**：

1. **机械臂抓取 → 从诊断到防护**：MFD 的 MISS/SLIP/DROP 都在「失败已发生」后触发；但抓取失败的前因——进近轴偏、预抓取距离错、闭合口径不匹配、闭合时机错——在**闭合指令发出前**就已可观测。32k 演示把「专家怎么抓」写得明明白白：base 系 EE 目标轨迹 + 已知量程的夹爪开度（F11）。把抓取段聚类成**对象级基元库**（进近轴 vMF 分布 / 预抓取距离 / 口径 / 时机），运行时只做最小必要干预：base 的进近落在基元分布 kσ 之外才用 OTG 微调到分布内；口径按腕相机量出的对象宽度（B12 近场几何）设定；闭合后 300ms 做封装校验，失败立即走 MFD 既有恢复路径。wrapper 级「抓取先验注入」，不重训 base 也生效。
2. **数据集构建 → schema 对齐优先于数据增量**：常见错误是先堆数据再发现训练/评测观测对不上（F13 正是这个坑）。DEX-Forge 三段式：**A 段**从官方 32k 挖基元库与场景难度聚类（一次性离线）；**B 段**构造「schema 对齐 + 几何一致增强」微调集——砍掉/蒸馏立体键使训练观测=评测观测，再用 B12 的单应 H 做「相机外参抖动」warp 增强（桌面点标签严格保持，命题 1）+ 光度抖动 + 度量一致的干扰物合成，按 F12 的 LoRA 配置微调；**C 段飞轮**：MFD/DSR 判决自动标注我们自己的 rollout（成功/失败/恢复段），置信门控 + 人工审计子集 + 回放验证门后才允许 adapter 合入——这就是 SLCE 从 backlog 复活的具体形态。
3. **场景泛化 → 把未知场景变成已知参数**：5 类泛化场景细节未知（手册不可达），但场景偏移的物理维度有限：光照/色温、相机外参、背景桌布、干扰物密度位形、指令措辞。SGS 两件事：①增强引擎反用作压力测试生成器，赛前出「泛化体检报告」定位脆弱轴，反哺 B 段增强配比；②可选 **canon 模式**——用 H 把高相机图像矫正成规范俯视桌面视角，喂给「训练时见过 canon」的自微调 adapter，收窄输入分布；对原始 base 默认关闭（分布漂移风险）。

**直觉核心洞见**：

- **抓取是 wrapper 的「最后一厘米」**：B11/B12 解决了「知道发生了什么、如何回滚、如何恢复」，抓取质量本身仍完全交给 base。GGF 用数据集统计先验 + PGT 度量接管这一厘米，且干预最小化（分布内不碰），避免 wrapper 过度自信。
- **飞轮的唯一免费标签源就是 MFD**：r_obj/r_pose 残差每步都在算，判成功/失败几乎零边际成本；缺的只是「把判决持久化成训练样本」的管道与噪声控制。B12 备好残差，B13 只补管道——数据复利的入口。
- **泛化的最大杠杆在输入分布收窄**：与其让 base 硬扛外观变化，不如把「桌面上发生了什么」规范化（canon 视角 + base 系坐标 + 指令基元路由），把外观变化留在 wrapper 几何层消化。

**形式化骨架**：

- 抓取基元 g=(a, d_pre, w, t_c)：a∈S² 进近轴（base 系）、d_pre 预抓取距离、w 闭合口径、t_c 闭合时机；对象类 c 的基元分布 G_c：a~vMF(μ_c,κ_c)，d_pre~N(d̄_c,σ_d²)，w~N(w̄_c,σ_w²)。
- 基元偏差 D(b,G_c)=arccos(a_b·μ_c)·√(κ_c/2) + |d_b−d̄_c|/σ_d；D>k（默认 3）→ 投影修正 b′=argmin‖b′−b‖_{Σ_c⁻¹}（b′∈G_c 的 kσ 椭球）。
- 口径设定 w_cmd=clip(w_obj+m, 0, w_max·scale)，m 取 G_c 的 w 分布高分位。
- warp 增强的标签保持与抛物差：平面点严格保持（命题 1）；平面外一阶抛物差 ‖δx‖≤f_pix·(‖Δω‖·h/z + ‖Δt⊥‖·h/z²)，随高度线性增长（命题 2）→ 高物体限幅。
- 飞轮数据价值门：判决精确率 p̂（审计估计）→ 恢复 LoRA 混入权重 λ_rec=λ_max·max(0,(p̂−p₀)/(1−p₀))，p₀=0.5；回放验证门为独立硬门（命题 3）。

**最大风险 R-B1302×R-B1303 复合**：飞轮标签噪声（MFD 误判把「错误恢复」当「正确示范」写进恢复集）叠加 schema 断层（带立体预期的微调模型在评测第一步就缺键失效）——两者都可能让本轮投入变成负收益。对策先行：schema 对照实验（eval_local_episode 双配置，F12 harness）必须先于任何微调；飞轮侧置信门控 + 5% 审计 + 回放验证门。次级风险：基元库过拟合原始场景 → 泛化场景下错误修正（仅 kσ 外干预 + PGT 有效性门控 + 直通回退，R-B1301）。

## 本轮灵感词关联与设计启发

### 机械臂抓取 对 GGF 的启发
1. **分割信号来自通道语义（F11）**：抓取段 = gripper 通道斜率 < −κ（闭合中）∧ 其后 1s 物体随手动（PGT 回放跟踪验证）——不依赖人工标注。
2. **与 B12 恢复动作同通道**：GGF 的修正与 MFD 的 re-approach/re-grasp 共用 OTG 生成与 RTC 事件失效，避免两套运动原语。
3. **规则门控先行、学习门控殿后**：先用统计基元规则版上线，同时用挖掘段离线训练轻量「抓取质量头」g_q（腕相机裁剪 + 夹爪状态 → 闭合成功概率），验证后并行投票（见产物 §11）。

### 数据集构建 对 DEX-Forge 的启发
1. **schema 对齐是第 0 步**（F13）：微调配置 image_keys=评测 4 路 RGB；若 WLA-Base 对缺键敏感，立体帧离线蒸馏为深度先验图后丢弃立体流。
2. **质量过滤白拿**：recomputed_ee_valid==1（F11）作挖掘与训练样本硬过滤——官方已替我们标注了「哪些 EE 重算可信」。
3. **残差即标签**：B12 的「残差即信号」推进为「残差即标签」；失败样本天然稀缺（别人丢掉的信息我们捡走），飞轮边际采集成本≈0。
4. **验证门借用官方 harness**：eval_local_episode.py（F12）逐块对照，既测 schema 对齐代价又当飞轮合入门。

### 场景泛化 对 SGS 的启发
1. **PGT 的第三次乘法扩张**：H 从「感知度量（B12）」→「增强 warp 源 + canon 视角源（本轮）」——一个标定参数都没有的系统里，H 是唯一免费的几何不变量。
2. **物理轴穷举代替场景猜测**：5 轴（光照/外参/背景/干扰物/措辞）的覆盖度可用报告退化曲线交叉验证。
3. **榜单未开 → 只做相对排序**：体检报告的绝对数字无锚，但「哪条轴最脆」的排序可以直接指导增强配比与验证集设计。

**本轮最大风险一句话**：飞轮标签噪声与观测 schema 断层若不先行验证，自产数据可能毒化 base——先跑 schema 对照与回放验证门，再谈数据复利。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B13 产物：FORGE —— 抓取守卫 GGF × 数据熔炉 DEX-Forge × 泛化压力舱 SGS

> 承接 UB-B12（SENTRY）。本轮新增 3 个核心点（IP-B1301/IP-B1302/IP-B1303），升级 4 个继承点（PGT/MFD/RTC/SLCE 复活）。事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 检索事实底座（增量；F1-F10 继承 B12）

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F11 | Dex1 夹爪单通道 5.5(开)→0.0(闭)；obs 含 ee_pose_gripper_base(6D)/state_d435/recomputed_ee_valid；action 含 base 系目标 EE 位姿+夹爪指令；HangCup 1.04k eps/194,564 rows/8.8GB/30fps/4 相机 AV1 | HF G1_Dex1_HangCup README | 2026-12-04 |
| F12 | UnifoLM-WLA-1.0（6B/~2500h/64 任务）Base 权重+微调代码开源（2026-09-28）；冻结 VLM 训 action expert（单 24GB GPU）；LoRA 双通道 r=16/α=32 出 adapter-only ckpt；model_server（websocket/msgpack，Dex1）；eval_local_episode.py 逐块对照评测 | github unifolm-wla README + docs/train_action_expert_en.md | 2026-12-04 |
| F13 | unitree.yaml：Dex1 源 image_keys=unitree_img_with_stereo（含 head_stereo_left/right）→ WLA-Base Dex1 训练分布含立体流而评测无（F2）→ schema 断层 | 同上（dataloader 配置说明） | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1301 GGF：抓取守卫（Grasp Guardian Fabric）

**一句话**：把 32k 演示里的「专家抓法」蒸馏成对象级基元库，运行时对 base 的进近轴/预抓取距离/闭合口径/闭合时机做**最小必要修正**，把 MFD 的 MISS/SLIP 从事后检测前移为事前防护。

**符号**：见想法区形式化骨架；运行时输入 p̂_obj（PGT 桌面系/近场腕相机，B12 已有）、ee 轨迹、gripper 读数（0–5.5 已知量程；评测侧 scale 与数据集约定是否一致未核实，推断，R-B1307）。

**离线：基元挖掘**
```
Algorithm PrimitiveMiner (offline, per task dataset):
  1. 硬过滤: 保留 recomputed_ee_valid == 1 的帧 (F11)
  2. 抓取段分割: gripper 通道斜率 < −κ（闭合中）且其后 1s 内
     物体随手动（回放 PGT 跟踪验证）→ 段 [t_close−T_pre, t_close+T_post]
  3. 每段提取 g = (a, d_pre, w, t_c):
     a ← normalize(ee(t_pre) − ee(t_close))          # base 系进近轴
     d_pre ← ‖ee(t_pre) − p_obj‖                     # p_obj 数据集侧度量
     w ← t_close 前最后开度读数                       # 0–5.5 已知量程
     t_c ← 闭合触发时指尖-物体距离分位规则
  4. 按对象/指令聚类 → G_c = (vMF(μ,κ), N(d̄,σ_d), N(w̄,σ_w), t_c 规则)
  5. 覆盖审计: 支撑 < 5 episodes 的类不入库（宁缺勿错）
Output: L = {(c, G_c)}
```

**运行时（<4ms CPU）**：
```
进近段（SSM ∈ {APPROACH} 且 PGT valid）:
  b ← (a_b, d_b)（ee 轨迹差分 + p̂_obj）
  if D(b, G_c) > k（默认 3）:
     b′ ← Π_{G_c}(b)          # kσ 椭球内最小 Mahalanobis 投影
     发 GRASP_CORRECT 事件 → OTG 重生成后续 chunk（复用 RTC 失效/集成停止）
闭合前: w_cmd ← clip(w_obj + m, 0, 5.5·scale)，m ← G_c 的 w 高分位
闭合后 300ms: 封装校验（gripper 读数 vs w_obj 预期 + r_obj 位移一致性）
  → 失败即触发 MFD MISS 路径（re-approach ≤2 次继承 B12）
```

**与现有差异**：B12 MFD 答「抓失败了怎么办」，GGF 答「怎么让它别失败」；修正走 RTC 事件通道，天然获得 chunk 失效与集成停止。

### 1.2 IP-B1302 DEX-Forge：数据熔炉（三段式）

**一句话**：schema 对齐第 0 步、几何一致增强次之、MFD 判决飞轮兜底——把「数据集构建」做成 base 能力的锻造线，同时让 B11 SLCE 复活。

```
Stage A（离线一次性）: PrimitiveMiner → L；场景难度聚类（亮度/色偏/背景复杂度分桶）
Stage B（schema 对齐 + 增强微调集）:
  1. schema 对齐: image_keys = 评测 4 路 RGB（去 head_stereo_*，F13）
     若 base 对缺键敏感: 立体帧离线蒸馏为深度先验图后丢弃立体流
  2. 几何一致增强（复用 B12 的 H）:
     I′ = I ∘ W(ΔH)，ΔH ~ 外参微扰（平移 ≤2cm / 旋转 ≤3° 投影到桌面平面）
     桌面点标签严格保持（命题 1）；h 估计 >3cm 区域按命题 2 线性限幅，>10cm 跳过
     + 光度抖动（亮度 ±25%/色温/Gamma）+ 干扰物合成（PGT 度量尺度一致贴片）
  3. LoRA 微调: unifolm-wla mmdit_lora_frozen_vlm.yaml（F12 默认 r=16/α=32）
     训练课程按 Stage A 难度聚类（易→难）；基元一致性正则 L_prim（见 §11）
Stage C（在线飞轮）:
  每步追加日志: MFD 判决 f / DSR 事件 e / 残差快照 / (chunk, SSM 阶段)
  回合结束: 成功回合整条 + 失败回合「失败段+恢复段」切片
  置信门控 q = 判决路径完整 ∧ 非 watchdog 类 ∧ 残差余量 > τ_q → recovery_pool
  q ≤ τ_q → audit_pool（5% 人工抽检估计 p̂）
  合入门（硬门）: 候选 recovery-LoRA 必须过 eval_local_episode 回放续接
  （F12 harness）步骤分不降 + 旧任务 10% 重放不遗忘（R-B1306）→ 才允许替换线上 adapter
```

**与现有差异**：B11 SLCE 只有概念与算力假设；F12 把通道全部落实（配置/脚本/harness），数据来源从「重新采集」变为「零成本判决标注」。

### 1.3 IP-B1303 SGS：泛化压力舱（Scene Generalization Suite）

**一句话**：把未知的「5 类泛化场景」参数化为 5 个物理偏移轴，用增强引擎生成压力集出赛前体检报告；可选 canon 规范视角收窄自微调 adapter 的输入分布。

**5 轴**：光照/色温、相机外参微扰（warp）、背景桌布外观、干扰物密度位形、指令措辞改写（同义模板聚类，映射到 GGF/恢复策略的动词槽）。

```
canon 模式（默认关）:
  I_canon = W(H→H₀) ∘ I    # 规范俯视虚拟相机 H₀，固定分辨率
  仅当 base = 自微调 adapter（训练时见过 canon）才开启（R-B1305）
  原始 base 直通
产出: 体检报告（每轴成功率/步骤分/事件率退化曲线）
  → 定位脆弱轴 → 反哺 Stage B 增强配比（数据引擎闭环）
```

## 2. 集成：PolicyWrapper v3

```python
class ForgePolicy(SentryPolicy):      # 继承 B12 v2 全部六模块
    def __init__(self, base_policy):
        super().__init__(base_policy)
        self.ggf = GGF(self.pgt)            # IP-B1301（读 PGT 度量与 SSM 阶段）
        self.forge = ForgeLogger()          # IP-B1302 Stage C（<0.5ms 追加写）
        self.canon = CanonWarp(self.pgt)    # IP-B1303（默认关）

    def _preprocess_images(self, obs):      # 并入 B12 RTC 预算表
        if self.canon.enabled:              # 仅自微调 adapter 时开
            return self.canon(obs.images)   # H→H₀ warp，+3-5ms/高相机
        return obs.images

    def get_action(self, obs):
        m = self.pgt.update(obs)
        f = self.mfd.residuals(obs, self.rtc.pending)
        g = self.ggf.gate(m, self.ssm.phase)          # 基元门控 + 口径设定
        e = self.dip.fuse(m.events, f.faults, g.events)
        c, u = self.ssm.update(m, e)
        if e: self.rtc.invalidate()
        chunk = self.rtc.next_chunk(
            lambda: self._infer(self._preprocess_images(obs), c, u),
            deadline=2 * self.rtc.p95)
        chunk = self.ggf.apply(chunk, g)              # 口径写入/OTG 修正
        chunk = self.cbf.filter3d(chunk, m)
        out = self.otg.tail_hold(chunk, phase=self.ssm.phase)
        self.forge.log(obs, out, m, f, g, self.rtc)   # Stage C 数据管道
        return out
```

## 3. 形式化（符号定义与正确性论证）

**定义 1（抓取基元与基元分布）**：g=(a,d_pre,w,t_c)，a∈S²；G_c：a~vMF(μ_c,κ_c)、d_pre~N(d̄_c,σ_d²)、w~N(w̄_c,σ_w²)、t_c 为分位规则。

**定义 2（偏差与最小投影）**：D(b,G_c)=arccos(a_bᵀμ_c)·√(κ_c/2)+|d_b−d̄_c|/σ_d；b′=argmin_{b′∈E_c}‖b′−b‖_{Σ_c⁻¹}，E_c 为 G_c 的 kσ 置信椭球。

**命题 1（warp 增强的平面标签保持）**：设外参微扰诱导单应 H→H′。对 π_z=0 上任意点 X，像素 x=HX；用 W=H′H⁻¹ 变换图像、用 H′ 变换坐标，则桌面点标签严格保持。证明：单应由平面到像平面的映射唯一决定；warp 与坐标重映射是同一映射的两种读法，桌面上不存在视差项。□

**命题 2（平面外抛物差一阶界）**：高度 h 的点对 warp 的响应含视差项，‖δx_parallax‖ ≤ f_pix·(‖Δω‖·h/z + ‖Δt⊥‖·h/z²)，随 h 线性增长；示例（推断，e-B1302 标定）：f≈550px、z≈0.6m、Δω=3°、h=10cm → ≈5px 额外偏移。规则：h 估计 >3cm 线性限幅、>10cm 跳过几何 warp 只做光度。□

**命题 3（飞轮数据价值门）**：设 MFD 判决精确率 p̂（审计估计），恢复集纯度≈p̂；混入权重 λ_rec=λ_max·max(0,(p̂−p₀)/(1−p₀))，取 p₀=0.5——精确率不过半的数据一律不合入（噪声主导时少胜于多）；回放验证门为独立硬门：任一旧任务回放步骤分下降 >2% 即拒绝候选 adapter。□

**定义 3（最小必要干预）**：GGF 触发当且仅当 D(b,G_c)>k ∧ PGT valid ∧ SSM∈{APPROACH}；干预率作为遥测指标（预期 <15% chunk，e-B1301 验证）。

## 4. 复杂度

| 模块 | 耗时 | 硬件 |
|---|---|---|
| PrimitiveMiner（离线一次性） | <30min/任务（194k rows 向量化） | CPU |
| GGF 运行时 | <4ms | CPU |
| canon warp（可选） | 3-5ms/高相机 | CPU |
| ForgeLogger | <0.5ms（缓冲追加） | CPU |
| Stage B LoRA 微调 | 单 24GB GPU（F12 默认配置） | GPU |
| Stage C 飞轮 | 运行时 0 增量；训练同 Stage B | — |

wrapper v3 总计（不含 base）：12-20ms（canon 开时 +10ms，仍在 B12 预算表内）。

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1301 | 基元库过拟合原场景 | kσ 门外不干预 + PGT/SSM 门控 | 关闭 GGF 直通 |
| R-B1302 | 飞轮标签噪声毒化 | 置信门控 + 5% 审计 + 命题 3 价值门 | 停飞轮保 Stage B |
| R-B1303 | schema 断层（F13） | 4 路配置微调 + 深度先验图 + 对照实验 | 无立体从头训（F12 通道） |
| R-B1304 | warp 破坏高物体标签 | 命题 2 限幅 | 只光度增强 |
| R-B1305 | canon 对陌生 base 漂移 | 默认关，仅配自微调 adapter | 直通 |
| R-B1306 | recovery-LoRA 遗忘 | 旧任务 10% 重放 + 回放硬门 | adapter 回滚 |
| R-B1307 | 评测夹爪量程/单位与数据集不一致（推断） | 首回合空闭合自校准 scale | 固定 B12 口径逻辑 |
| R-B1308 | 压力轴与真实 5 类场景错位 | 报告只做相对排序 | 只报退化曲线 |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B12 PGT | **升级** | H 的第 4/5 个消费者：warp 增强源 + canon 视角源 |
| B12 MFD | **升级** | 判决新增持久化输出（喂飞轮）；恢复动作被 GGF 复用 |
| B12 RTC | **升级** | model_server（F12）成为 N 端口后端参考实现；日志管道扩容 |
| B12 DSR/SSM/LAW | 维持 | 事件语法/阶段门控/base 无关骨架不变 |
| B11 SLCE | **复活·升级** | DEX-Forge Stage C 即其实例化（F12 LoRA 通道落实） |
| B8/B12 CBF 限幅 | 维持 | 不变 |
| B12「SLCE 待 base 确定」表述 | 修剪 | 由复活项取代 |

## 7. 实验设计

### e-B1301 基元挖掘与 GGF 防护
- 数据：8 个代表任务回放（HangCup/FruitCollection/PlugCharger/PickOutBatteries/StackBowls/StoreCups/ArrangePlates/ToolboxStorage），harness=eval_local_episode（F12）
- 假设：对象类覆盖 ≥80% 任务；注入 ±10° 进近轴扰动后，GGF 修正使抓取段 EE 误差较真值下降 ≥30%；干预率 <15% chunk；误修正率 <2%
- 指标：类覆盖率、κ 拟合优度、EE 误差降幅、干预率、误修正率

### e-B1302 schema 对齐与增强消融
- 同一 WLA-Base，四种训练集对照：①原始含立体键 ②去立体 ③去立体+光度 ④去立体+几何 warp+光度+干扰物
- 假设：② vs ① 在 4 路输入下量化 schema 断层代价；④ 在外参扰动轴下退化 ≤②的 50%
- 指标：各轴成功率/步骤分退化曲线、命题 2 抛物差实测标定、构建耗时

### e-B1303 飞轮数据价值
- 数据：本地桩 rollouts ≥500 回合，MFD 自动标注；人工审计 200 段估 p̂
- 假设：MISS/SLIP 类 p̂ ≥0.85；带飞轮 LoRA 的恢复成功率 delta ≥+10%；回放硬门至少拦截 1 个劣化候选（证明门有效）
- 指标：p̂、恢复成功率 delta、门拦截率、遗忘审计

### e-B1304 泛化体检报告
- 假设：canon（自微调 adapter）在外参轴退化比直通少 ≥30%；报告能定位最脆弱轴
- 指标：5 轴退化曲线、canon on/off 差值

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1301 GGF | 抓取是 32 任务原子动作；失败前因可观测 | MFD 事后→事前；基元先验注入 | 高 | 无新传感器 | ①挖掘 ②回放门控 ③在线修正 | 过拟合 R-B1301 | **新增·主线** |
| IP-B1302 DEX-Forge | F13 schema 断层；MFD 判决零成本标签 | SLCE 概念→全流程落地 | 中高 | 1×24GB GPU | ①对齐对照 ②增强 ③飞轮门 | 噪声 R-B1302 | **新增·主线** |
| IP-B1303 SGS | 泛化场景未知→参数化体检 | 增强引擎双用；canon 可选 | 高 | 复用 B | ①5 轴生成 ②报告 ③配比闭环 | 错位 R-B1308 | **新增·主线** |
| B12 PGT/MFD/RTC | — | — | 高 | — | — | — | 继承·升级 |
| B12 DSR/SSM/LAW、CBF 限幅 | — | — | 高 | — | — | — | 继承·维持 |
| B11 SLCE | — | — | 中高 | LoRA 算力已证实 | =Stage C | 遗忘 R-B1306 | **复活** |

## 9. 来源清单（检索日期均 2026-12-04）

1-8 继承 B12（官网三页 / unibot_submission README+example_policy / HF collection / HangCup README / org repos / 规则手册 / 榜首先验）
9. unifolm-wla README + docs/train_action_expert_en.md（LoRA/model_server/eval_local_episode）：https://github.com/unitreerobotics/unifolm-wla
10. unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml 说明（unitree_img_with_stereo，F13）：同仓库

## 10. 本轮最值得押注

**DEX-Forge Stage C（MFD 判决飞轮 + 回放硬门）**——唯一把「失败经济学」变成「数据复利」的环节：标签零边际成本、通道被 F12 证实、失败样本天然稀缺（别人丢掉的信息我们捡走）；且硬门保证「宁可不学，不可学错」。

## 11. 本轮灵感词增强设计

### 机械臂抓取 的深度增强：学习门控
- **抓取质量头 g_q**：输入腕相机抓取框裁剪 + 夹爪状态 + p̂_obj 尺寸 → 输出闭合成功概率；训练数据=挖掘段（正）与 MFD 判 MISS 的段（负）。规则门控先行，g_q 验证（AUC>0.85 于留出任务）后并行投票：g_q<0.3 → 闭合前直接触发 re-approach（把「抓后恢复」再前移为「闭合前放弃」）。

### 数据集构建 的深度增强：基元一致性正则
- **L_prim**：Stage B 损失加 λ‖â_t − Π_{G_c}(â_t)‖²（仅抓取段样本），LoRA 动作头输出的进近轴分布向基元流形收缩——把 GGF 的运行时修正需求在训练期就消化掉一部分（修正率预期从 15% 降至 <8%，e-B1301 复测）。

### 场景泛化 的深度增强：指令基元路由
- language 键经轻量模板聚类映射到动词槽 {grasp, insert, pour, stack, fold, unplug…}；未见指令先路由动词槽，再由槽位选择 GGF/恢复策略——语言层泛化与几何层泛化解耦，手册未知的「5 类场景」中指令变化轴被此机制单独兜住。

### 消融方案
w/o GGF / w/o schema 对齐（直接立体配置微调）/ w/o 几何增强 / w/o 飞轮 / w/o canon——8 代表任务 × 300 episodes，报告成功率/步骤分绝对与相对下降 + p95 延迟 + 干预率，配误差条与配对 bootstrap 显著性检验。

**本轮最大风险一句话**：飞轮标签噪声与观测 schema 断层若不先行验证，自产数据可能毒化 base——先跑 schema 对照（e-B1302 ②vs①）与回放硬门，再谈数据复利。
<!-- ARTIFACT:END -->
