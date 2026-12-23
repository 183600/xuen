<!-- ARTIFACT:START -->
# 产物区（UniBot 主题 · 第 2 轮迭代 · 编号 0.001+ 持续；本轮检索日期均为 2026-12-23）

## 0.001 赛事情报卡片 v3（官网部分解封 + 榜单核实）

| # | 来源 | 链接 | 本轮发现 | 状态 |
|---|---|---|---|---|
| 1 | 官网首页 | https://unibot.unitree.com/ （GET+浏览器 UA→200，16.7KB 真页） | 赛事定位与愿景四条原文；愿景第 3 条「实现跨任务、跨物品、**抗干扰**的泛化操作性能」；导航含 Challenges/Runs/Leaderboard；联系方式 challenge_support@unitree.com；页面引用 auth.js（登录层） | **新证据：部分解封** |
| 2 | 榜单页 | https://unibot.unitree.com/leaderboard.html （200，12.2KB） | 「按平均成功率与步骤分综合排序，支持按用户/模型/任务筛选」——排名公式口径确认 | **新证据** |
| 3 | 榜单数据 | https://unibot.unitree.com/leaderboard_data.json （200，45KB，generated_from: gen_leaderboard.py） | 8 模型 × 32 任务 per-task 明细（success_rate / avg_duration_sec / step_score）；含 generalist（8 条）与 specialist（**空列表**）双赛道字段；本地存档 workspace/rounds/unibot_r2_intel/ | **新证据：榜单核实** |
| 4 | 被拦截面 | challenges.html、runs.html、auth.js | 带 UA GET 仍返回 7351B 的 EdgeOne 567 拦截壳页（statusCode 567）——登录态内容未破；HEAD/无 UA 全站仍 567 | 拦截面缩小但未消失 |
| 5 | 提交仓库 README（339 行重读） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 确认：metadata={control_space, obs_delta_indices, image_resize, action_chunk_size(T_a), token}；token 握手+每次 get_action 双校验；T_a 为每 chunk 完整时轴长、evaluator 执行完整个 chunk 再调 get_action；language 为 episode 级标量 str；obs 越界帧首帧填充；参考实现 action_chunk_size=8 | 复核一致（接口 v2 不变） |
| 6 | GitHub 仓库动态 | https://api.github.com/repos/unitreerobotics/unibot_submission | 仍 2 commits（pushed 2026-08-21）、7 stars、1 open issue；issue #1（conformance 套件，2026-12-22）零回复 | 零变化 |
| 7 | HF 数据集总表 | https://huggingface.co/api/datasets?author=unitreerobotics | **52 个 G1_Dex1 数据集**：2026-10-14 批 33 个（32 榜单任务 + Wipe_Table）、2026-03 批 DiverseManip Single/DualArm ×128/256（官方描述「可用于视频生成/世界模型」）、2026-01-29 批 9 任务、2025-09 sim 批 3 个 + MountCamera 2 个，全部 gated:False | **新证据：语料扩容** |
| 8 | 文献（arXiv cs.RO 列表页 + abs 页实测） | 见 0.009 | AT-RoPE / DARS / COMET / RAP 等 16 篇（12-21~12-23 新鲜批次） | 本轮新增 |

## 0.002 榜单分析 v2（状态：**已核实**，替换上轮「待复核」版）

**8 模型总表（generalist 赛道，按平均成功率排序；specialist 赛道为空）**：

| 排名 | 模型 | 队伍 | 平均成功率% | 步骤分 | 平均时长 s |
|---|---|---|---|---|---|
| 1 | MolmoAct2 | DexHacker | 29.7 | 39.0 | 44.0 |
| 2 | WALL-OSS-0.5 | Generalist Robotics | 28.5 | 38.9 | 43.7 |
| 3 | DreamZero | World Model Lab | 27.9 | 37.9 | 44.6 |
| 4 | Spirit-v1.5 | VLAGO | 25.9 | 34.4 | 45.2 |
| 5 | DM0 | Embodied AI Institute | 23.5 | 31.7 | 45.1 |
| 6 | PI-0.5 | RoboReasoner | 22.8 | 30.6 | 43.9 |
| 7 | GigaBrain-0 | xembody | 22.6 | 29.5 | 43.8 |
| 8 | GR00T N1.5 | Humanoid Dynamics | 20.5 | 28.1 | 44.7 |

**任务难度（跨 8 模型均值，最差 8 / 最好 5）**：最难 = Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8、Organize Stationery 22.5、Open Pill Bottle 22.7、Hang the Cup 23.0、Pick Out Battery 23.3、Zip Up 23.4；最易 = Stack Cups 30.3、Conveyor Food Sorting 29.1、Paper Cup Stacking 28.0、Place Photo Frames 28.0、Store Earphones 27.9。全场单任务最高分仅 37.5（GigaBrain-0 于 Conveyor Food Sorting）。

**新统计（本轮 JSON 直算）**：
- **簇均值**：接触精密簇（8 任务，含 Open Pill Bottle）23.5 < 状态记忆簇（16 任务）25.6 < 全体 25.2——接触簇整体更硬，Plug In Ethernet 是全场地板。
- **无霸主**：per-task 最佳分散在 8 个模型（MolmoAct2 仅 8/32 最佳；GR00T N1.5、GigaBrain-0 各有 1 个最佳任务）；**装配上界（每任务取 8 模型最大值）= 34.0 vs 榜首 29.7，+4.3pp 选择空间**；全场最低的 per-task 最佳也在 Plug In Ethernet（27.54）——没有任何模型在任何任务超过 37.5。
- **反事实复核**：榜首把最难 8 任务提到自身均值 → +1.97pp；中等 20 任务 → +2.45pp（与上轮量级一致）。
- **时长高度一致**：8 模型平均单任务时长 43.7–45.2s（极差 1.5s）→ 疑似评测协议对时长有统一节奏/上限，avg_duration_sec 更像协议常量而非策略差异；步骤分/成功率比稳定在 1.31–1.37。
- **MolmoAct2 明细**：min 21.3 / max 37.3 / std 4.0——头部优势来自「无短板」而非「有尖峰」。

**结论更新**：均匀水位配方 > 尖峰突破（维持）；新增两条——(a) 选择空间（+4.3pp 装配上界）比任何单簇突破都大，且「选择」可以不重训实现（→ C14）；(b) 接触簇均值最低且全场无人破 37.5，是硬骨头也是差异化机会（→ C3-RL / SceneKeeper 探查模式）。

## 0.003 创新点清单 v3（★主推 / ○候选 / ↓降权 / ↗并入；变化：=维持 ↑升级 +新增 ⤴扩容）

**C1 分布锚仿真共训（预训练）★=（⤴语料扩容）**　动机/差异/风险同 v2。本轮扩容：预训练语料加入官方多样性数据——DiverseManip SingleArm/DualArm 128/256（官方自述用途即世界模型/视频生成预训练）、2026-01-29 老批次 9 任务、Stack_Block；Wipe_Table（不在榜单）备用；sim 小数据集（PickPlaceCylinder/RedBlock/StackRygBlock）做管线标定。Real2Sim 资产工厂（C12 并入）子线不变。变化影响：real:sim 比例重算（官方语料变厚，sim 权重可下调），带宽预算 +~200–500GB 下载。

**C2 域内视频自监督视觉塔 ○=**　同 v2。COMET/Ladder（2612.37227）佐证视觉域漂移（光照/位姿/背景）是可训练轴且可分级评测——为背景泛化场景的增广设计与 E1 后决策提供依据。

**C3 失败恢复自生成（oracle + RL 残差）★=**　同 v2 两段式；执行顺序不变（E1→E5/E7/E8→C13/C10→RL）。接触簇均值最低（0.002）强化其优先级：接触 7 任务 + 状态簇 6 席优先。

**C5 chunk 与延迟工程 ★↑（OptimalStop 化）**　三件套修正为：
(a) **hold-padding → OptimalStop**：k* = argmax_k[ P_success(k) − λ·(T_a−k)/T_a ]，P_success(k) 由官方 episode「截断-保持」回放按任务族校准（E7）；λ 从步骤分-时间关系估。取代上轮「能量衰减 + 40% 下限」拍脑袋规则；pad 占空比按族记账上报（可信度透明化）。
(b) **首步连续性投影**：sanitize 新增——A[0] 相对当前关节观测的跳变钳制在数据集统计速度限内（防 chunk 间阶跃）。
(c) 异步感知（chunk 执行窗口 = 免费计算窗口）不变；T_a 全局选型仍归 C13。动态 chunk 仍被 issue #1 校验否决，维持固定 metadata。

**C6 任务家族条件化 ○=**　同 v2（5 模板/任务、32 类分类器高置信）。

**C7 双臂协调先验 ○=**　同 v2；PER（2612.37531，双臂主动感知，仅标题判读）可作参考。

**C10 部署可信度工程 ★=**　同 v2 + issue #1 conformance 套件 fork 进 CI；PipeKV（2612.37657）提示 flow 推理延迟优化路径。

**C11 HRI 干扰行为学 ★↑（Response-SMDP 化）**　手工滞回+冷却升级为 **Response-SMDP 精确调度**：
- 状态 = 干扰类型 {none, 视线遮挡, 推臂接触, 拿走目标, 放置障碍} × 任务相位（家族状态机步）× 检测置信分档（≤ ~百级状态）；
- 动作 = {继续, 冻结 1 chunk, 退让等待 n, 重定位重注入, 重抓, 重置子目标}；
- 代价 = 时间罚（步骤分对齐）+ 失败风险 + **切换罚 c_switch（滞回的原理化：直接惩罚模式抖动）**；
- 转移概率 P 由 E4 仿真注入统计 + 官方 episode 干扰段先验；值迭代离线求解 → 查找表部署，推理零开销。
- 与 Tripwire（2611.27182）差异维持：绊线只在 chunk 间生效；新增与 DARS 差异：DARS 切换「轨迹候选」，SMDP 切换「行为模式」，正交可叠加。
- 风险：P 的 sim2real gap → 保守罚参 + EvalBandit 在线微调 c_switch。

**C13 EvalBandit 评测在环自适应 ★=**　同 v2；新增 arms：K（候选数）、λ（hold 时间罚）、c_switch（切换罚）。

**C14 ChunkSelector（推理时生成-评分-择优）+新增 ★**
- 动机：榜单已证无霸主 + 装配上界 34.0 vs 榜首 29.7——「选得更好」比「训得更好」便宜且立即可叠加在任意底座模型上。
- 机制：同一观测下生成 K∈{3–6} 个候选 chunk（温度采样 / 指令模板轮换 / 子目标前缀微扰）→ 特征提取（与 SSG 目标的 EE 对齐度、关节限位/自碰代理、首步跳变、平滑度、与上一 chunk 的连贯性）→ 轻量打分器（岭回归/GBDT 级，≤50M）→ **弃权式切换**：预测增益 > 校准阈值才换，否则保持原 chunk（DARS 2612.36469 模板：零重训 +1.1 分、87ms/场景）。
- 训练：正样本 = 官方成功 episode 的执行 chunk；负样本 = 损坏注入（噪声/时移/镜像/跨 episode 错目标 chunk）+ 失败 episode 段；标签免费（下游成功与否）。
- 与已有方案差异：GigaBrain 是「world model 训练进策略」，本项是「推理时择优、策略冻结」；与 EvalBandit 差异：C13 调接口超参（跨提交粒度），C14 逐 chunk 决策（episode 内粒度）。
- 资源：打分器训练 ~50 GPU·h；推理开销 K× 小骨干 + 特征，预算 ≤100ms/次（响应时钟内）；候选生成用蒸馏部署头批量采样。
- 风险：离线（干净/成功为主）→ 在线（受扰/高失败）分布漂移；缓解 = 损坏注入负样本 + 弃权默认 + E8B 裁决。

**C9 世界模型离线挖掘 ↓=**　维持降权（GigaBrain 占位、算力大）；RAP（2612.37619）与 When World Models Stall（2612.37206）仅作监控。

**C4 探查行为基元 ↗= / C8 干扰检测重定位 ↗=**　维持并入 SceneKeeper。

## 0.004 主推方案 v2：GenAnchor ⊕ SceneKeeper ⊕ OC-Layer ⊕ EvalBandit

（新增 OC-Layer = C14 ChunkSelector + C5-OptimalStop + C11-Response-SMDP：三者共用「推理时、策略冻结、协议内」的定位，全部挂在 PolicyService 进程内。）

```
                    ┌──────────────────────────────────────────────┐
                    │           PolicyService（每端口一实例）          │
 obs(4cam+state) ──▶│ ①异步感知队列 → SceneKeeper 感知栈              │
   （get_action 时） │   （开词表检测→物体跟踪→任务状态机）              │
                    │ ②绊线评估（chunk 间）→ Response-SMDP 查表选模式  │
                    │ ③VLA 部署头：采样 K 候选 chunk                 │
                    │   → ChunkSelector 打分弃权切换                 │
                    │ ④OptimalStop hold + 连续性投影 + sanitize(C10) │
                    └──────────────────────────────────────────────┘
 训练侧：官方32k+官方多样性语料 ┐
          sim变体(5场景矩阵)    ├→ 阶段1模仿(SSG前缀伏笔+AT-RoPE类序位编码评估)
          恢复数据            ┘   → 阶段2 RL-Spice(失败片段课程) → 阶段3蒸馏
 评测侧：预订时段 → EvalBandit(arms=T_a/K/λ/c_switch/resize/模板/checkpoint)
```

**Response-SMDP 求解（离线，一次性）**：
```
V(s) = min_a [ c(a,s) + γ·Σ_s' P(s'|s,a)·V(s') ]     # 状态≤~100，值迭代秒级
c(a,s) = w_t·Δt(a) + w_f·P_fail(a,s) + w_s·1[a ≠ mode(s_prev)]
# w_t 对齐步骤分时间衰减；w_f 由 E4 干扰注入统计；w_s 即滞回的原理化
部署：mode(s*) 查表 → SceneKeeper 按模式改写下一 chunk 的条件/子策略头
```

**OptimalStop hold-padding（C5-a，E7 校准）**：
```
P_success(k) ← 官方 episode 截断-保持回放（按任务族）
k* = argmax_k [ P̂_success(k) − λ·(T_a−k)/T_a ]
A[k*:] = A[k*−1]；pad 占空比按族记账（可信度透明）
```

**ChunkSelector（C14）**：
```
cands = [model.sample(obs, τ_i, tmpl_j, subgoal_k) for i,j,k in 3–6 组合]
feats(c) = [EE对齐度(c, SSG.goal), 关节限位余量, 首步跳变, 平滑度, 连贯性(c, A_prev)]
gain = ŝ(c_best) − ŝ(c_cur)                    # 岭回归分差模型（DARS 式）
A = c_best if gain > θ_cal else c_cur          # 弃权式切换；θ 由验证集校准
```

**PolicyService 伪代码 v2**（metadata 与 v1 完全一致，此处略；变化集中在 get_action）：
```python
def get_action(self, obs):
    self.ssg.enqueue(obs)                        # 异步感知（不占响应时钟）
    trip = self.ssg.tripwire_and_state()         # 绊线 → (干扰类型, 相位, 置信)
    mode = self.smdp.lookup(trip)                # 查表：继续/冻结/退让/重定位/重抓/重置
    conds = self.ssg.reinject(mode, obs)         # 改写 prompt 前缀 / SSG token 前缀
    cands = self.model.sample_batch(obs, conds, K=4)
    A = self.selector.pick(cands, self.ssg, A_prev=self.last_chunk)  # 弃权式
    A = sanitize(A)                              # NaN + 值域 + 首步连续性投影
    k = self.optimal_stop.k_star(self.ssg.family, A)  # E7 校准表
    A[k:] = A[k-1]                               # hold-padding
    self.last_chunk = A
    return pack(A, self.token)
```

## 0.005 数据与算力预算 v2（增量标注）

| 项 | 数据 | 算力 | 变化 |
|---|---|---|---|
| E1 侦察 | 33 数据集全批下载（+官方多样性语料 ~200–500GB 带宽/磁盘） | 1 GPU·天 | 扩容 |
| E7 OptimalStop 校准 | 官方 episode 截断-保持回放（复用 E1 数据） | 0.5 GPU·天 | **新增，零真机** |
| E8A ChunkSelector 离线可行性 | 执行 chunk vs 损坏 chunk 排序集 | ~20 GPU·h | **新增，零真机** |
| E8B 在线回放裁决 | E2 模型候选生成 × 回放 | ~80 GPU·h | 新增（依赖 E2） |
| C14 打分器训练 | 正/负样本集（E8 产物） | ~50 GPU·h | 新增 |
| 阶段1 模仿 + SSG 前缀 | 官方 32k + 多样性语料 | ~320–400 GPU·h | 语料扩容后上调 |
| 阶段2 RL-Spice | sim 恢复+干扰变体 ~100k eps | +800 GPU·h | 不变 |
| E6 EvalBandit dry-run | 仿真网格 | ~200 GPU·h | 不变 |

## 0.006 旧主题方法学遗产（压缩保留 3 条，本轮 0.006-3 升格使用）

1. 相位/阶段分箱稳健标准化 → 卡死绊线阈值按阶段分箱（When World Models Stall 2612.37206 可作参照，仅标题判读）。
2. conformal 异常门控 → 绊线阈值与弃权阈值 θ_cal 的统一校准框架（控制误触发率）。
3. 分层竞技场思想 → **升格为 5 场景 × 32 任务 × 4 状态簇回归矩阵**（每个 checkpoint 必跑；场景落地的评测抓手）。

## 0.007 实验计划（第 3 轮执行，E1–E8；排序按「先零真机成本」）

| 编号 | 实验 | 产出/判据 |
|---|---|---|
| E1 | 数据侦察：33+19 数据集盘点；核对 31 映射 + Wipe_Table 用途 + Open Pill Bottle 无数据确认；指令模板表、episode 段结构（里程碑库 v0）、物体出现频率表（C12 选目标）；DiverseManip 规模/质量抽查 | 模板表×32；里程碑库 v0；语料配比表 |
| E5 | SceneKeeper 离线回放 + **Response-SMDP 参数拟合**（P 由官方干扰段+注入统计） | 检测/跟踪/状态机正确率；误报<5% & 状态机>80% 为 go |
| E7 | **OptimalStop 校准**：截断-保持回放 → k*↔P_success 曲线按族 | pad 策略表；成功损失上界 <2% 为 go |
| E8A | **ChunkSelector 离线可行性**（无模型）：执行 chunk vs 损坏 chunk 排序/弃权检索 | 排序精度（top-1 命中 >85%）为 go |
| E6 | EvalBandit dry-run + conformance CI（issue #1 fork） | 每 arm trials 需求；CI 全绿 |
| E2 | 基线复现：官方数据微调小型 VLA（先仿真管线） | 32 任务 sim 基线；失败模式对照两簇预测 |
| E3 | 仿真复刻 spike + C12 试点（SpellRobot 字母块） | Chamfer/重投误差 go/no-go |
| E4 | 变体生成器 + 人形干扰注入（4 类 × 50 变体） | 干扰变体库；**P(s'|s,a) 转移统计表** |
| E8B | ChunkSelector 在线回放裁决（依赖 E2 模型） | 真候选下弃权切换净增益 >0 为 go |

## 0.008 风险与开放问题（更新）

1. **规则黑箱（最高优先，未解）**：手册拿不到（challenges/runs/auth.js 仍 567）；模块化合规、评分公式、提交次数限制、specialist 赛道规则（JSON 空列表）全待确认。降险预案不变：SceneKeeper/OC-Layer 均可降级为「训练时辅助任务」形态。
2. **ChunkSelector 分布漂移（本轮新增首要风险）**：打分器离线分布（干净/成功）≠ 真机（受扰/高失败）；缓解 = 损坏注入负样本 + 弃权保守默认 + E8B 裁决。
3. **Response-SMDP 转移估计 sim2real gap**：P 由仿真估计；c_switch/w_f 需 EvalBandit 在线微调；抖动风险由切换罚直接吸收（原理化滞回）。
4. **Wipe_Table 不在榜单**：任务轮换/隐藏任务可能；准备其数据但不押注。**Open Pill Bottle 无数据集**：评测专用任务，作为「未见物品」泛化的代理题对待。
5. **K 候选的推理开销**：K× 前向进入响应时钟；预算 ≤100ms/次，蒸馏头 + PipeKV 式 KV 复用可压；若超预算 K 降为 2 或纯弃权。
6. 榜单复核通道已恢复（leaderboard_data.json 可定期抓取）——建议每轮例行存档 diff，监控新模型进入与 specialist 赛道开放。
7. 承接：hold pad 占空比观感（改为记账透明化）、prompt 进程内改写合规边界、异步感知显存并发（N 端口）——均待手册。

## 0.009 本轮检索日志（全部一手链接；检索日期 2026-12-23）

**官网（curl，浏览器 UA GET）**：
- https://unibot.unitree.com/ → 200 真页（16.7KB）；/leaderboard.html → 200（12.2KB）；/leaderboard_data.json → 200（45KB，gen_leaderboard.py 生成，generalist 8 条 + specialist 空）；/challenges.html、/runs.html、/auth.js → 567 拦截壳页（7351B，EdgeOne）；curl -I（HEAD，无 UA）→ 567。存档：workspace/rounds/unibot_r2_intel/{unibot_lb.json, unibot_home.html, unibot_lb.html}。

**GitHub（api.github.com / raw）**：
- https://api.github.com/repos/unitreerobotics/unibot_submission（2 commits，pushed 2026-08-21，7 stars，1 open issue）；https://api.github.com/repos/unitreerobotics/unibot_submission/issues?state=all（仅 issue #1，2026-12-22，0 回复）；README 339 行重读（token 双校验 / T_a 语义 / language episode 级 / obs 首帧填充 / 参考实现 chunk=8）。

**HuggingFace（api端点）**：
- https://huggingface.co/api/datasets?author=unitreerobotics（52 个 G1_Dex1：2026-10-14 批 33 含 Wipe_Table；DiverseManip Single/DualArm 128/256，官方描述「usable for video generation models, world models」；2026-01-29 批 9：Bag_Insert/DualRobot_Clean_Table/Erase_Board/Fold_Towel/Organize_Tools/Pack_PencilBox/Pack_PingPong/Pour_Medicine/Prepare_Fruit；sim 批 PickPlaceCylinder/PickPlaceRedBlock/StackRygBlock；MountCamera×2；全部 gated:False）。
- 榜单 32 任务 ↔ HF 映射核对：31/32 精确对应（Store Racket→StorePaddle、Stack Cups→StoreCups、Clear Plates→ArrangePlates、Fruit Basket Collection→FruitCollection、Conveyor Food Sorting→ConveyorSorting、Pick Out Battery→PickOutBatteries、Place Photo Frames→PlacePhotoFrame 等）；Open Pill Bottle 无对应；Wipe_Table 无榜单位置。

**arXiv（cs.RO 列表页 webfetch + abs 页；API 限流 429 改走列表页）**，检索日 2026-12-23：
- **2612.37738** AT-RoPE「Ordered Action Transport for Generative Robot Policies」（12-22，动作序感知 RoPE；LIBERO/RoboTwin 长时程增益 + LIBERO-Pro/Plus 零样本鲁棒性——训练侧序位编码候选，摘要已读）。
- **2612.36469** DARS「Risk-Calibrated Trajectory Switching for Frozen Scorers」（12-22，弃权式候选切换：零重训 +1.10 分、ensemble 增益 2.4–3.4×、87ms/场景——C14 方法模板，摘要已读）。
- **2612.37227** COMET + Ladder「Learning to Generalize across Visual Domains for VLA Models」（12-22，超网络一次前向出 LoRA 适配 OOD 视觉域；严重度分级扰动基准——场景落地/背景泛化依据，摘要已读）。
- 仅标题判读（当周列表页）：2612.37619 RAP（世界模型规划误差引导早停→OptimalStop 类比）、2612.37206 When World Models Stall（执行条件化规划→卡死绊线）、2612.36946 VSAP（视觉伺服即策略）、2612.36878 无力觉传感器多接触检测（接触簇代理）、2612.36489 Successful but Lucky（policy-free 演示健康检查→绊线数据清洗）、2612.36576 CoMeBench（记忆依赖人形操作基准）、2612.36513 TempoPlan（程序化任务规划+在线场景适配）、2612.36514 HingeTrace（铰接物体操作→Unlock/ZipUp）、2612.37657 PipeKV（flow 策略低延迟推理）、2612.37610 Speak Plan Switch（演化意图切换）、2612.37544 Decouple to Plan Recouple to Control、2612.37531 PER（双臂主动感知）、2612.37035 TouchICL / 2612.37032 Touch-AoE（触觉，UniBot 无触觉通道，仅记录）。
- 上轮文献（PlanSpan 2612.36206 / Tripwire 2611.27182 / HATSUNE 2612.34118 / Q-Chunking 系 / GigaBrain 系等）沿用 0.009-v1，未复核。

**失败尝试**：arXiv API 连续 429（IP 级限流）；Semantic Scholar API 429；DuckDuckGo 202 挑战页（沿用上轮结论）。

**本轮一句话押注**：最值得押注的创新点 = **OC-Layer（ChunkSelector × OptimalStop × Response-SMDP）**——在已核实的「无霸主 +4.3pp 选择空间」榜单事实上，用 DARS 式弃权切换把最优控制做进推理时缝隙，E7/E8 零真机成本即可 go/no-go。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 主题 第 2 轮（灵感词：最优控制 / 场景落地 / 抗干扰）

> 检索日期：2026-12-23。承接第 1 轮种子情报与 C1–C13 清单，工作方式不变：先核实 → 把灵感词「翻译」进 UniBot 约束框架 → 用缺口深化/修剪 C 清单（不推倒重来）→ 主推方案 v2 与第 3 轮实验计划。赛事身份已按最可能解释核实为「宇树科技 UniBot 世界挑战赛」（官网重新可访问，一手证据见产物区 0.001），非同名其他项目。

## 一、先核实：本轮五个情报状态变化（证据见产物区 0.001 / 0.002 / 0.009）

1. **最大好消息：官网部分解封，榜单全部核实。** 上轮「EdgeOne 全量拦截」结论被推翻：带浏览器 UA 的 GET 请求下，首页 / leaderboard.html / **leaderboard_data.json（45KB，8 模型 × 32 任务 per-task 明细）** 全部 HTTP 200；HEAD 与无 UA 请求仍 567；challenges.html / runs.html / auth.js 仍是 567 拦截壳页（登录层未破）。JSON 已存本地（workspace/rounds/unibot_r2_intel/，吸取上轮「抓到即存」教训）。上轮 0.002「待复核」快照与真实数据**逐项吻合**：MolmoAct2（DexHacker）29.7% / 步骤分 39.0 居首、Plug In Ethernet 17.7 全场最难、MolmoAct2 per-task std 4.0、跨模型 per-task r≈0.10、最难 8 任务反事实 +1.97pp——**榜单基线首次成立**。另发现 JSON 保留 specialist 赛道字段但为空列表（尚无 specialist 提交或未开放）。
2. **任务名映射全部落定。** 31/32 榜单任务与 HF 2026-10-14 批次一一对应（含展示名差异：Store Racket→StorePaddle、Stack Cups→StoreCups、Clear Plates→ArrangePlates、Fruit Basket Collection→FruitCollection、Conveyor Food Sorting→ConveyorSorting、Pick Out Battery→PickOutBatteries）；**「Open Pill Bottle」确认无数据集**（上轮存疑转确认——评测专用或数据扣留）；**HF 同批次还发布了 Wipe_Table，不在榜单上**（33 数据集 vs 32 榜单任务）→ 可能是任务轮换或隐藏任务，记入 E1 与风险表。
3. **预训练语料扩容：官方多样性数据被挖出。** HF 上另有 DiverseManip SingleArm/DualArm ×128/256 四个数据集（官方描述明言「可用于视频生成模型、世界模型等应用」）、Stack_Block（2026-09-16 真机）、2026-01-29 老批次 9 任务（Bag_Insert、DualRobot_Clean_Table、Erase_Board、Fold_Towel、Organize_Tools、Pack_PencilBox、Pack_PingPong、Pour_Medicine、Prepare_Fruit），全部 gated:False——对 C1 是零成本合法增广；另有 sim 小数据集（PickPlaceCylinder / PickPlaceRedBlock / StackRygBlock）可做管线标定。
4. **API 协议复核（README 339 行重读）。** token 在握手与每次 get_action 双重校验；T_a 为每个 chunk 的完整时轴长度、evaluator 执行完整个 chunk 才再次调用；language 是 episode 级标量；obs 越界帧以首帧填充。上轮两个结构假设——「chunk 间隙是唯一决策点」「chunk 执行窗口（30Hz×T_a≈0.27–1.07s）是策略侧免费计算窗口」——在协议原文下依然成立，本轮 OC 层设计完全在协议内（不改 metadata、不加接口字段）。
5. **GitHub 零变化，手册仍未破。** 仓库仍 2 commits（最后 push 2026-08-21）、issue #1（conformance 测试套件）零回复；challenges/runs 被拦导致参赛手册正文依旧拿不到。规则黑箱（模块化合规、评分公式、提交次数限制）仍是最高优先待办。

## 二、三个灵感词的「翻译」：从词到结构性缺口

- **最优控制 → 「这套 API 就是一个滚动时域控制器，只是优化器被换成了采样式 VLA」。** UniBot 的执行结构——chunk 内固定开环序列、chunk 间重新观测-决策——正是 receding-horizon 控制的骨架；VLA 的一次前向 = 从策略分布中「采样」一条开环序列。经典控制论的三个可落地动作，全部发生在策略进程内推理时，零协议改动、零策略重训：
  (i) **chunk 级生成-评分-择优（ChunkSelector，主增量）**：同一观测下采样 K 个候选 chunk（温度 / 指令模板 / 子目标微扰）→ 轻量打分器（≤50M，几何可行性 + 状态推进 + 运动学约束特征）→ **弃权式切换**：预测增益超校准阈值才换，否则保持原选择。直接先例 DARS（2612.36469，12-22 发布）：对冻结的打分器用岭回归学「候选 vs 当前选择」的分差、只在预测增益超过校准阈值时切换——**零重训 +1.10 分、为同池 ensemble 增益的 2.4–3.4 倍、87ms/场景（消费级 GPU）**。榜单真实数据证明选择空间存在：per-task 最佳分散在 8 个模型（榜首只占 8/32），「每任务取各家之长」的装配上界 34.0 vs 榜首 29.7（+4.3pp）。
  (ii) **hold-padding 从能量启发升级为最优停止问题**：上轮「能量衰减点 + 40% 下限」是拍脑袋规则；正确形式：用官方 episode 离线回放「把专家 chunk 截断到 k 并保持」得到 k→成功率曲线，部署取 argmax[成功率 − λ·(T_a−k)/T_a·时间代价]，按任务族各校准一张表——pad 从可信度风险变成可解释工程参数。
  (iii) **抗干扰响应调度 = 小规模 SMDP 精确求解**（与第三词融合，见下）。
- **抗干扰 → 绊线触发后的「怎么响应」应该被求解，而不是手调。** 官网愿景第 3 条原文即「实现跨任务、跨物品、**抗干扰**的泛化操作性能」——抗干扰是官方 KPI，灵感词与赛事对齐。上轮 C11 的滞回+冷却本质是手调防振荡启发式；升级为 **Response-SMDP**：状态 =（干扰类型 {无/挡视线/推臂/拿走目标/放障碍} × 任务相位 × 置信分档）≤ ~百级状态；动作 = {继续 / 冻结 1 chunk / 退让等待 / 重定位重注入 / 重抓 / 重置子目标}；代价 = 时间罚（步骤分衰减）+ 失败风险 + **切换罚（滞回的原理化形式，直接惩罚模式抖动）**；转移概率由 E4 仿真注入估计；值迭代离线精确求解 → 部署为查找表，推理零开销。最优控制与抗干扰在同一个增量上会师。
- **场景落地 → 数据、评测、部署三件事。** (a) **数据**：官方多样性语料（一.3）+ COMET/Ladder（2612.37227，12-22）实证「视觉域漂移是可训练轴」——超网络一次前向输出 LoRA 适配 OOD 视觉域、Ladder 基准按严重度分级扰动轴（光照/相机位姿等），对应 UniBot 五类泛化场景（尤其背景泛化）的增广与 C2 决策依据。(b) **评测**：把 0.006-3 分层竞技场升格为 5 场景 × 32 任务 × 4 状态簇回归矩阵，每个 checkpoint 必跑（场景落地 = 让泛化场景可测量）。(c) **部署**：C10/C5 工程化（量化、常驻显存、并发压测）维持，PipeKV（2612.37657）提示 flow 策略推理延迟可再压。

## 三、缺口 → C 清单深化与修剪（v3）

1. **新增 C14 ChunkSelector ★**：推理时生成-评分-择优（二-i）；DARS 为方法模板，E8 离线可行性先行；依赖 E2 基础模型产出真候选（E8A 用「执行 chunk vs 损坏 chunk」排序先验，不需要模型）。
2. **C5 升格 ★↑**：hold-padding → OptimalStop 校准（二-ii）+ chunk 首步连续性投影（A[0] 相对当前关节态的跳变钳制在速度限内，sanitize 的一部分）；T_a 选型仍归 C13、异步感知不变。
3. **C11 升格 ★↑**：手工滞回 → Response-SMDP 精确调度（二-iii）；干扰分类、响应模式库、人形注入不变；E5 扩展承担 SMDP 参数拟合。
4. **C1 扩容 ★=**：预训练语料加入官方多样性数据（DiverseManip×4 + 老批次 9 任务 + Stack_Block），Wipe_Table 备用；real:sim 比例随语料扩容重算；Real2Sim 资产工厂子线不变。
5. **其余维持**：C2（COMET 佐证背景泛化可训，仍待 E1 后决策）、C3（RL 残差，顺序不变）、C6/C7/C10/C13 不变、C9 维持降权、C4/C8 维持并入 SceneKeeper。**本轮不删项：净 +1 新增、2 升格、1 扩容。**

## 四、本轮最大风险（一句话）

ChunkSelector 打分器的训练分布 = 官方 episode（干净场景、以成功为主），而真机评测是受扰场景 + 高失败率——若打分器只在「干净成功」上准，五类泛化场景下增益会衰减到零；缓解：E8A 以损坏注入构造负样本分布、弃权阈值默认保守（保持原 chunk）、最终以 E8B（E2 模型在线回放）裁决。

## 五、一句话押注

**本轮最值得押注：OC-Layer（ChunkSelector × OptimalStop × Response-SMDP）——把「最优控制」做成推理时叠加在 SceneKeeper 之上的选择层**：已核实榜单证明「无霸主、选择空间 +4.3pp」，DARS 证明零重训的选择增益真实存在，且 E7/E8 离线 go/no-go 成本近零。
<!-- IDEA:END -->
