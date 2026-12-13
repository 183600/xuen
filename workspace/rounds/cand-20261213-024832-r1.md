# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v14 · LITESAFE+M²+L+R²（仿真到现实 × 失败恢复 × 失败感知模仿学习）

> 本产物区继承 U13（LITESAFE+M²+L v13），改进而非推倒重来：新增 **I18 R2S2R 数字孪生课程引擎**、**I19 F-REC 阶段感知失败恢复闭环（本轮主押注）**、**I20 FAIL-IL 失败感知模仿学习**；升级 I4/I6/I7/I8+I11/I10/I12/I14/I15/I16/I17；I1–I3/I5/I9/I13 继承。每条含 动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险；新增条目附【形式化】与伪代码。事实底座 F19–F24 见想法区 §0——**F19 全量榜单、F20 32 任务 info、F21 官方仿真平台、F22 许可与数据、F23 赛制口径、F24 文献，均检索于 2026-12-13**。

---

## 0. 方案概览：在 v13 主链上增加 R²

一句话：**v13 已解决“语言锚定 + 验证闭环 + 数据杠杆”；v14 不再加感知模块，而是补“仿真到现实的数据引擎（R2S2R）＋运行期失败恢复（F-REC）＋训练期失败感知（FAIL-IL）”——让同一套单模型权重在长程、扰动、未见物和人为干扰下“做错后能回来”，而不是只把成功轨迹模仿得更像。**

```
真机评测（N 端口 8765..8765+N-1，共享后端）
  ├─ v13 在线主链：I5 感知 → I15 语言锚 → I1/I10 VLA → I12 分割
  │                 → I9/I13 M² → I2 跟踪 → I3 沙盒 / I4 反射
  ├─ I19 F-REC 旁路：阶段估计 z_t → hazard 检测 q_φ
  │                 → 检查点回溯 → 恢复选项 Ω → 阶段验证 → 回主链
  ├─ I16 V-LOOP：CI 门 / 按需候选 / 榜单消融（扩展到 E20–E27）
  └─ 离线：I18 R2S2R（sysid + 相机标定 + 32 任务孪生 + 域随机化）
             → 失败/恢复/阶段数据 → I20 FAIL-IL 训练 → 同一模型权重
```

| 条目 | 名称 | 对应灵感词 | 状态 |
|---|---|---|---|
| I1 | 轻量 VLA 主干 + 块级流水线服务 | 低成本方案 | 继承 |
| I2 | 粗-细两层：VLA 路标 + 经典 EE 跟踪器 | 运动规划 × 低成本方案 | 继承 |
| I3 | 动作沙盒整流器 | 安全交互 | 继承 |
| I4 | 扰动反射（三票制） | 安全交互 | 升级（恢复选项库 ← I18/I19） |
| I5 | 感知降载工程 | 低成本方案 | 继承 |
| I6 | 数据配方 | 低成本方案 × 用户共创 | 升级（失败/恢复/孪生数据） |
| I7 | 步骤分导向（子指令阶段化） | 创新点 × 语言指令 | 升级（F20 阶段模板 + 阶段评测） |
| I8+I11 | 置信度与画像门 | 低成本方案 × 语言指令 | 升级（hazard 与阶段画像） |
| I9 | 运动规划层 M²（C1′） | 运动规划 × 动态避障 | 继承（兼恢复选项硬门） |
| I10 | 教师-学生自蒸馏 | 低成本方案 × 迭代验证 | 升级（恢复偏好 + hazard 蒸馏） |
| I12 | S-SEG 语义分割层 | 语义分割 | 升级（阶段/target 条件 ← I15） |
| I13 | 动态障碍预测层 | 动态避障 | 继承 |
| I14 | 结构化长期记忆槽 | 长期记忆 | 升级（failure 槽 = 阶段 × 模式 × 语义簇） |
| I15 | L-ANCHOR 语言锚定层 | 语言指令 | 升级（阶段序列 ← F20 模板） |
| I16 | V-LOOP 三级验证体系 | 迭代验证 | 升级（E20–E27 门禁 + real-only 回退） |
| I17 | O-COCO 开放共创杠杆 | 用户共创 | 升级（sim 数据 / human_4 / 官方视频仅验证） |
| **I18** | **R2S2R 数字孪生课程引擎** | **仿真到现实** | **★ 新增** |
| **I19** | **F-REC 阶段感知失败恢复闭环** | **失败恢复** | **★ 新增·主押注** |
| **I20** | **FAIL-IL 失败感知模仿学习** | **模仿学习** | **★ 新增** |

---

## 1. 新增创新点详细设计

### I18 R2S2R 数字孪生课程引擎 ★新增（对应「仿真到现实」）

**动机**：F20 表明 32 任务不是同质短程抓放：2/3/4/5 阶段模板分别覆盖 11/14/5/2 个任务，最低分集中在插拔、开锁、拉拉链、装笔盒、挂杯等长程/接触敏感任务；F21 的官方 Isaac Sim 6.2 / Isaac Lab 3.0 提供 G1 29-DoF、DDS、sysid、相机内外参、seeded reset、数据采集/回放/生成与 USD 任务创建；F22 的官方 sim 数据只有 2 个任务/216 集，远不足以覆盖 32 任务。真机 32k 成功演示可学“怎么做对”，却几乎没有“做错后怎么回来”的数据——这正是 I18 要补的。

**与现有方案差异**：不是“在仿真里训一个策略再 zero-shot 上真机”，而是 **Real→Sim→Real 的闭环数据引擎**：先用真机片段做 sysid、相机标定和回放对齐，得到可审计的孪生；孪生只用于 **生成失败/恢复/阶段数据、做课程与消融**，不直接替换真机策略；E24 保真门不过则降级为“仅生成恢复数据”，E20 负迁移门不过则完全回退 v13。

**【形式化：孪生与保真】**
- 真机校准集 \(D_r=\{(o_t,a_t,s_t)\}\)；仿真参数 \(\theta=(\text{延迟},\text{电枢},\text{摩擦},\text{偏置},\text{相机内外参},\text{物体位姿})\)，由 sysid 与标定得到后验 \(p(\theta\mid D_r)\)。
- 孪生 \(M_\theta\)；保真向量 \(\phi(M_\theta,D_r)=(\text{物体位姿误差},\text{朝向误差},\text{重投影误差},\text{接触一致率})\)。
- 接受条件：\(\phi\le(2\text{cm},5^\circ,5\text{px})\) 且接触一致率 \(\ge80\%\)，且 sim-real 任务排序相关 \(\rho\ge0.7\)（E24）。
- 课程：按任务难度 × 阶段 × 扰动类型（位置/干扰物/背景/未见物/人为 undo）采样 \(p_\xi\)，生成 \(D_{sim}=\{(o,\ell,z,a,y,h,\text{failure mode})\}\)，其中 \(y\) 成功、\(h\) 失败、\(z\) 阶段。
- 数据用途：\(D_{fail}\) 训 hazard 头（I19/I20），\(D_{rec}\) 训恢复选项（I19/I20），\(D_{near}\) 做近失败加权（I20）；**不把 \(D_{sim}\) 直接当评测真值**。

**【伪代码】**
```python
def build_twin(task, real_eps):
    theta = sysid(real_eps) + calibrate_cameras(real_eps)
    twin = load_usd(task); apply_params(twin, theta)
    for ep in real_eps:
        align_and_replay(ep, twin)          # 只做对齐/校准，不训练策略
    return twin if fidelity(twin, real_eps) >= FID_THR else None

def generate(task, twin, base_policy):
    data = []
    for z in stages(task):                  # F20 的 2/3/4/5 段模板
        for xi in randomize(p_xi):          # 位置/光照/纹理/干扰/undo
            for ep in rollout(twin, base_policy, z, xi):
                if ep.failed:
                    data.append(label_failure(ep, z))   # 失败态+模式+阶段
                    data.append(extract_recovery(ep))   # 恢复动作块
    return data
```

**【复杂度/资源】**：先做 6 个低分任务试点（Plug In Ethernet、Unlock、Spell robot、Organize Stationery、Open Pill Bottle、Hang the Cup），每任务孪生 1–2 天、sysid/标定 0.5–1 天；10k 集生成约 2–4 GPU·天；存储 1–2TB。32 任务推广前必须过 E24，否则不扩。

**【正确性论证】**：孪生只增数据不改主链；拒绝路径（fidelity 失败）→ 仅恢复数据；E20 失败 → real-only；所有生成数据带来源/参数/许可证标签，可追溯；E24/E20 是硬门，避免“仿真里涨、真机掉”。

**【已知风险】**：R64 孪生过拟合/负迁移（E24/E20 双门 + real-only 回退）；R67 官方视频逐帧监督的合规/过拟合（只做验证/对齐，不训练）；R71 算力/时间（6 任务试点 + 分阶段门）。

**【落地步骤】**：①复现官方 sim + G1 模型 + DDS；②6 任务 sysid/相机标定；③USD 任务搭建与真机回放对齐；④域随机化与 undo 扰动注入；⑤生成 \(D_{fail}/D_{rec}/D_{near}\)；⑥E24 保真门；⑦E20 小样本真机门；⑧通过后扩 32 任务。

---

### I19 F-REC 阶段感知失败恢复闭环 ★新增·主押注（对应「失败恢复」）

**动机**：F20 的 human_4 注记明确给出“人为撤销/移走”这一失败模式：T10 插头被拔起、T16 毛巾被翻开、T17 笔盒合上后打开、T19 拉链拉上后拉开、T27 第二个碗被拿走、T29 外壳盖移开；另有 T12 锁被拿走、T26 网口移开、T24 食品放回传送带起点。F19 的低分任务又恰是长程接触任务。v13 的 I4 只有“三票制反射”，能躲/让位，却没有“回到上一个可信阶段再重试”的闭环——一旦在后期阶段失败，整个 episode 归零。

**与现有方案差异**：Backtrack/SAVER 类工作做“失败检测 + 回滚”；本条把回滚做成 **阶段感知 + 检查点 + 恢复选项库 + 阶段验证器** 的四段闭环，并与 I15 阶段序列、I14 失败记忆、I4 快速反射分工：反射负责毫秒级避碰，F-REC 负责秒级“回到哪、用哪个技能、何时放弃”。单模型权重不按任务调参，恢复选项是共享技能库。

**【形式化：阶段 POMDP + 恢复选项】**
- 阶段 POMDP：\(M=(S,A,O,T,\Omega,\ell)\)，阶段 \(z_t\in\{1..K\}\)，历史 \(h_t=(o_{1:t},a_{1:t})\)。
- hazard：\(q_\phi(h_t)\approx P(\exists\,\text{failure within }H\mid h_t)\)，失败模式 \(m_t\in\{\text{滑脱},\text{错位},\text{掉落},\text{被移走},\text{卡住},\text{超时}\}\)。
- 检查点：在阶段边界与“验证通过”时刻存 \(c_i=(o_i,a_i,\text{EE 位姿},\text{夹爪},\text{物体位姿})\)；只回滚到最近的安全检查点 \(c^{\star}=\arg\max_{c_i:z_i<z_t}c_i\)。
- 触发：\(\tau_t=\mathbb{1}[q_\phi(h_t)>\theta_h\land z_t\ge2\land \text{cooldown}=0\land n_{rec}<2]\)；触发后回滚并执行恢复选项 \(\omega\in\Omega\)（回撤、重抓、重对准、重新放置、清障），每项带 initiation/termination 条件。
- 验证：\(V(z_t,\omega)=\mathbb{1}[\text{阶段前进}\land\text{目标掩码一致}\land\text{接触/力在界}]\)；失败则下一选项；预算耗尽 → 安全停机/回主链，绝不带故障继续。

**【伪代码】**
```python
def f_rec_tick(obs, hist, stage, ckpt_buf):
    q, mode = hazard_head(hist)                  # 2–5ms，小头
    if q > THETA and stage >= 2 and can_recover():
        ck = ckpt_buf.nearest_safe(stage)
        if ck is None:
            return safe_hold()                   # 无安全点，不冒险回滚
        rollback_to(ck)
        for omega in options_for(mode, stage):   # 共享技能库，非 per-task 调参
            execute_option(omega, budget=REC_T)
            if stage_verifier(obs, stage, omega):
                return resume_base_policy()      # 阶段前进才恢复
        return safe_stop_or_base()               # 预算耗尽，安全降级
    return base_policy(obs)
```

**【复杂度/延迟】**：hazard 头 2–5ms（与 VLA 并行，不占主关键路径）；检查点缓存 <100MB；回滚 <1s；恢复选项 1–3 次、每次 ≤3s，总恢复预算 ≤10s；正常 episode 无回滚/恢复选项开销（hazard 头与 VLA 并行 +2–5ms）。E25 约束 p99 ≤150ms 不破。

**【正确性论证】**：触发条件含阶段下限/冷却/次数上限，避免早期误触发；回滚只到已验证阶段，绝不回滚到未验证状态；阶段验证器通过才恢复主链，否则安全停机；hazard 头关掉即严格回退 v13（I4 反射仍在）；单模型约束下恢复选项共享。

**【已知风险】**：R65 误报/触发风暴（AUC/阈值/冷却/上限 + E21）；R66 恢复超时或破坏阶段（阶段验证 + 预算 + 安全停机 + E22）；R67 官方视频过拟合/合规（视频只验证）；R69 单模型合规（一套权重，不做 per-task 微调）。

**【落地步骤】**：①用 I18 的 \(D_{fail}\) 训 hazard 头并校准；②阶段检查点缓存与回滚接口；③恢复选项库（先 5 类通用技能）；④阶段验证器（几何 + 掩码 + 接触）；⑤E21 仿真失败注入；⑥E22 human_4 undo 子集真机验证；⑦E25 延迟/单模型门；⑧保守上线（每集最多 1 次恢复）。

---

### I20 FAIL-IL 失败感知模仿学习 ★新增（对应「模仿学习」）

**动机**：v13 的 I6/I10 主要模仿 32k 成功演示；失败片段、human_4 撤销、仿真近失败样本没有进入损失。头部长程任务在后期阶段一错到底，根因不是“没学过正确动作”，而是“没见过错误前兆、没学过恢复动作、阶段标签太弱”。I20 把 I18 生成的失败/恢复数据和 I19 的在线恢复轨迹，蒸馏进同一个单模型：**训练时学会识别失败前兆并偏向可恢复动作，推理时给 I19 提供 hazard 与恢复先验。**

**与现有方案差异**：不是给 I19 单独训一个“恢复策略”（会违反单模型/增加切换风险），也不是只做数据增广；而是 **阶段条件 + hazard 辅助 + 恢复加权 BC + 一致性正则** 的多任务训练，辅助头可整体关闭严格回退 v13。恢复数据只来自许可明确的数据源（自采/官方 sim/官方 HF 数据），不把评测视频当训练集。

**【形式化：数据混合与损失】**
- 数据集 \(D=D_s\cup D_r\cup D_n\)：成功 \(D_s\)、恢复 \(D_r\)（I18 生成 + 真实演示可挖片段）、近失败 \(D_n\)。
- 样本 \((o,\ell,z,a,y,h,m)\)：\(z\) 阶段，\(y\) 成功，\(h\) 未来 H 步失败，\(m\) 失败模式。
- 损失：
  \[
  \mathcal{L}=\mathbb{E}_{D_s}[w_s\mathcal{L}_{BC}]+\lambda_r\mathbb{E}_{D_r}[\mathcal{L}_{BC}]+\lambda_n\mathbb{E}_{D_n}[w_n\mathcal{L}_{BC}]+\lambda_h\mathcal{L}_{BCE}(q_\phi,h)+\lambda_z\mathcal{L}_{CE}(z)+\lambda_c\mathcal{L}_{cons}(\pi,\pi_{EMA})
  \]
  其中 \(w_s=1\)，\(w_n=1+\alpha\cdot\mathbb{1}[\text{近失败}]\)，恢复样本权重按阶段/模式平衡；\(\mathcal{L}_{BC}\) 为 action-chunk 的 L1/流匹配损失（沿用 I1/I10）。
- 单模型：VLA 主干 + 阶段 token + hazard 头 + 恢复动作头（均为小头）；推理时主链只用主干，I19 用 hazard 头，恢复头只在回滚后作为先验。
- 校准：hazard 头在 held-out 真机/孪生上做 temperature scaling，阈值按 E21 的误报/漏报约束选。

**【伪代码】**
```python
def train_fail_il(batches):
    for o, ell, z, a, y, h, m in batches:
        pred = policy(o, ell, z_token=z)          # 同一 VLA 主干
        loss = w_s * bc_loss(pred, a)
        if is_recovery:  loss += LAMBDA_R * bc_loss(pred, a)
        if is_near:      loss += LAMBDA_N * w_n * bc_loss(pred, a)
        loss += LAMBDA_H * bce(hazard_head(pred.feat), h)
        loss += LAMBDA_Z * ce(stage_head(pred.feat), z)
        loss += LAMBDA_C * consistency(pred, ema_policy(o, ell, z))
        loss.backward()
```

**【复杂度/正确性】**：新增参数 <8%，训练 +10–20%，推理 hazard/阶段头 +2–3ms；辅助头/恢复数据关闭时严格等价 v13 的 BC；不做 RL、不引入不可审计奖励；恢复样本带来源标签，许可证逐项过 E27；阶段标签来自 F20 模板与仿真真值，弱标签用一致性正则降噪。

**【已知风险】**：R64 孪生数据负迁移（E20/E24）；R67 数据合规（只许可源）；R68 步骤分口径误读（E23，不把榜单 step_score 当阶段监督）；R70 WMA 许可（不引入）。**落地步骤**：①\(D_s/D_r/D_n\) 清单与许可审计；②阶段/hazard 标签管线；③加头训练 + 校准；④E21 检测门；⑤E22 undo 子集；⑥E20 真机不降门；⑦单变量上线。

---

## 2. 升级条目（继承 v13，本轮改动）

| 条目 | v14 改动 | 资源/风险 |
|---|---|---|
| I4 扰动反射 | 恢复动作从 v13 技能库扩展为 I18/I19 的 **阶段感知恢复选项**；I4 仍负责毫秒级避碰，I19 负责秒级重试 | 复用 I4 触发；R65/R66 |
| I6 数据配方 | + \(D_{fail}/D_{rec}/D_{near}\)（I18）；+ human_4 undo 仅作扰动设计与验证；+ 官方 sim 数据（Apache-2.0） | 存储/算力；R64/R67 |
| I7 步骤分导向 | + F20 的 2/3/4/5 段模板；本地阶段评测器；**不把榜单 step_score 当阶段分**（F19 常数比） | 标注/审计；R68 |
| I8+I11 置信/画像 | + hazard \(q_\phi\) 与阶段画像；触发 I19 时取更保守门；UNKNOWN 回退 v13 | 小头；R65 |
| I10 自蒸馏 | + 恢复偏好/ hazard 蒸馏：教师对“恢复 vs 继续”排序，学生学 hazard/恢复先验 | 教师算力；R64/R68 |
| I12 分割 | target/held_obj 条件接 I15；阶段掩码只做验证，不新增分割模型 | 继承；R60 |
| I14 记忆 | failure 槽 key = 语义簇 × 阶段 × 失败模式；恢复结果写回，供 I19 选项排序 | <1ms；R65 |
| I15 语言锚 | 阶段序列优先用 F20 模板，解析失败回退 LLM 通用模板；整集缓存不变 | 继承；R59 |
| I16 V-LOOP | CI 扩到 E20–E27；新增 real-only 回退开关与单变量榜单档案 | 工程；R68/R69 |
| I17 O-COCO | + 官方 sim 数据/WLA（Apache-2.0）；WMA 明示 CC BY-NC-SA 不引入；官方评测视频只验证 | 许可审计；R67/R70 |
| I1/I2/I3/I5/I9/I13 | 不变；I9 兼恢复选项硬门；I3 沙盒仍是最后安全出口 | 继承 |

---

## 3. 与 v13 条目的继承与升级对照

| v13 条目 | v14 处置 | 理由 |
|---|---|---|
| I1 轻量 VLA | 继承 | 单模型主干不变 |
| I2 粗-细两层 | 继承 | 阶段门触发重规划不变 |
| I3 动作沙盒 | 继承 | 恢复失败后的最后安全出口 |
| I4 扰动反射 | 升级 | 接 I18/I19 恢复选项，反射/恢复分工 |
| I5 感知降载 | 继承 | 无新增带宽 |
| I6 数据配方 | 升级 | 失败/恢复/孪生数据进入训练 |
| I7 步骤分 | 升级 | F20 阶段模板 + 本地阶段评测 |
| I8+I11 置信/画像 | 升级 | hazard/阶段画像，触发更保守 |
| I9 M² | 继承 | 恢复选项可行性硬门 |
| I10 自蒸馏 | 升级 | 恢复偏好 + hazard 蒸馏 |
| I12 分割 | 升级 | 阶段/target 条件，不新增模型 |
| I13 动态障碍 | 继承 | 不变 |
| I14 记忆 | 升级 | failure 槽加阶段/模式 |
| I15 L-ANCHOR | 升级 | 阶段序列接 F20 |
| I16 V-LOOP | 升级 | E20–E27 + real-only 回退 |
| I17 O-COCO | 升级 | sim/WLA 许可数据；WMA 排除 |
| I18 R2S2R | 新增 | 响应「仿真到现实」 |
| I19 F-REC | 新增 | 响应「失败恢复」（★ 主押注） |
| I20 FAIL-IL | 新增 | 响应「模仿学习」 |

---

## 4. 部署拓扑（v13 + R²，单模型）

```
选手机（1×A6000 48G 或 2×4090）
  port 8765..8765+N-1
    └→ 共享推理后端
         ├─ v13 主链：L-ANCHOR → VLA 学生 → 分割 → M² → IK/沙盒/反射
         ├─ I19 F-REC 旁路：hazard 头（2–5ms）→ 检查点缓存 → 恢复选项 → 阶段验证
         ├─ I8/I11 门：d(x) + hazard + 阶段画像，任一保守即降级
         └─ I16 档案：E20–E27 结果与回退开关（离线）
离线（训练/数据）：I18 孪生集群 + sysid/标定 + 域随机化 + I20 训练
```

延迟预算：主链 ≈75ms；hazard 并行后关键路径 +2–5ms；恢复仅在触发时（≤10s，每集 ≤2 次）；p99 ≤150ms、σ ≤30ms 维持。**单模型**：主链/恢复共享同一 VLA 权重，I19 的选项是共享技能，不做 per-task 微调或 per-task 路由。

---

## 5. 实验设计 E-U14（预注册，继承 E1–E19，新增 E20–E27）

| 门 | 指标 | 阈值/判定 |
|---|---|---|
| E1–E19 | 继承 v13（回放/延迟/降级/分割/动态/记忆/语言/恢复库） | 同 v13 |
| **E20 仿真-真机门** | 加入 I18 数据后真机 SR 差；32 任务 sim-real 排序相关 | 差 ≥0（不降）；ρ ≥0.7；否则 real-only |
| **E21 F-REC 检测/闭环** | hazard AUC；检测延迟；误报率；失败注入恢复成功率；SR 增益 | ≥0.85；≤0.5s；≤20%；≥60%；≥+10pt |
| **E22 human_4/扰动** | undo 子集 SR 增益；全任务不降；恢复时间 | ≥+8pt；≥0；≤10s |
| **E23 阶段分审计** | 阶段分类与 100 段人工标注一致率；本地阶段分与人工阶段完成度相关 | ≥85%；ρ ≥0.7；榜单 step 分只作参考（R68） |
| **E24 孪生保真** | 物体位姿/朝向/重投影/接触一致率；sim-real 排序相关 | ≤2cm/5°/5px；≥80%；ρ ≥0.7 |
| **E25 单模型/延迟** | checkpoint 数；p99/σ；恢复时长；per-task 适配 | 1 套；≤150ms/≤30ms；≤10s；0 个 |
| **E26 缺失目标安全** | 目标不存在/被移走时的安全停机率；碰撞/越界 | 100%；0 次 |
| **E27 恢复数据审计** | 100 段恢复片段人工正确率；许可清单 | ≥80%；全过 |

---

## 6. 风险登记（接 v13 R48–R63，新增 R64–R71）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| **R64 孪生过拟合/负迁移** | sim 涨、真机掉；恢复数据误导 | 中高 | E24 保真 + E20 真机门；不过则仅恢复数据/real-only；6 任务试点 |
| **R65 失败误报/触发风暴** | 正常流程被回滚，延迟/成功率下降 | 中 | hazard 校准 + 阈值/冷却/每集上限 + E21 误报门 + 关闭开关 |
| **R66 恢复超时/破坏阶段** | 回滚后更差或卡死 | 中 | 只回滚已验证检查点；阶段验证；≤10s 预算；安全停机 |
| **R67 官方视频过拟合/合规** | 评测泄漏或过拟合 5 条视频 | 中 | 视频只做验证/对齐；不逐帧训练；E27 数据来源审计 |
| **R68 榜单步骤分口径误读** | 优化错目标；阶段分自嗨 | 高 | F19 常数比只作诊断；E23 本地阶段审计；向赛方确认公式 |
| **R69 单模型/赛道合规** | 成绩无效 | 中 | 一套权重、无 per-task 微调/路由；保留配置证据；核对 specialist 空数组与规则 |
| **R70 WMA 许可证** | 不能用于主路径/再分发 | 高 | WMA 明示 CC BY-NC-SA，仅研究备选；主路径 WLA（Apache-2.0）/自采数据 |
| **R71 算力/时间不足** | 孪生/训练做不完 | 中高 | 6 任务试点 + 门控扩 32；复用 WLA 初始化；恢复数据优先于全量孪生 |

继承风险 R48–R63 不重复列出；R59（语言变体）/R61（候选延迟）/R63（恢复误挖）在 I19/I20 下仍需原缓解。

---

## 7. 90 天路线与 Go/No-Go

- **W1–2 基线**：复现 v13 主链 + 32 仓数据体检 + F20 阶段模板入库 + 榜单/规则审计（R68/R69）。
- **W3–4 孪生底座**：官方 sim 环境、G1 模型、DDS、6 任务 sysid/相机标定、真机回放对齐。
- **W5–6 孪生/数据**：6 任务 USD + 域随机化 + undo 扰动 + \(D_{fail}/D_{rec}/D_{near}\)；**Gate A（E24）**：不过 → 孪生只产恢复数据，不碰主策略。
- **W7–8 I19**：hazard 头 + 检查点 + 5 类恢复选项 + 阶段验证；仿真失败注入。
- **W9–10 I20**：数据混合 + 阶段/hazard/恢复辅助 + 校准；**Gate B（E21）**：不过 → 关闭在线恢复，保留离线数据。
- **W11 E20/E22**：真机不降门 + human_4 undo 子集；**Gate C（E20）**：不过 → 回退 v13 权重。
- **W12 E23/E25/E26/E27**：阶段审计、单模型/延迟、安全停机、数据许可；**Gate D（E25/E27）**：不过 → 去掉恢复头/换数据源。
- **W13 首次打榜（保守）**：v13 主链 + 仅 I18 数据增广；I19 先关或每集 1 次；单变量记录。
- **W13.5–14 第二次打榜**：只开 I19 或只开 I20 辅助，二选一消融；通过后扩 32 任务孪生与恢复选项。
- **W14+**：按 E23 阶段审计迭代 I7；按榜单档案每次只动一个模块（I16c）。

---

## 8. 本轮最值得押注

**I19 F-REC 阶段感知失败恢复闭环** —— 它是本轮唯一同时被“公开榜单低分任务结构（F19）＋32 任务阶段/undo 注记（F20）＋官方仿真能力（F21）”三条事实直接支撑的主线：低分集中在插拔/开锁/拉拉链/装盒/挂杯等长程接触任务，human_4 又明确给出“被拔起/被翻开/被拿走”等失败模式；v13 的反射只能避碰，不能回到上一个可信阶段。F-REC 用 hazard 检测 + 检查点 + 共享恢复选项 + 阶段验证，把“失败”从 episode 终止变成可恢复事件；I18 供数据、I20 内化先验，三者闭环。**最大风险 R64：孪生过拟合/ sim-to-real 负迁移——E24 保真门 + E20 真机门 + real-only 回退是硬保险；E24/E20 任一不过，I18 降级为仅恢复数据，I19 关闭在线恢复，主链回到 v13。**
<!-- ARTIFACT:END -->



<!-- IDEA:START -->
# 想法区 · U14（灵感词：仿真到现实 / 失败恢复 / 模仿学习）

> 灵感循环继续，血脉上接 U13（LITESAFE+M²+L，PROGRESS-UNIBOT v13）。本轮不是再加一层感知，而是先用**全量榜单 + 32 任务 info + 官方仿真平台**三组新证据重新定位问题：
> - 榜单 8 个通才模型差距只有 9.2pt，逐任务 oracle 路由也仅比榜首高 4.26pt，且每模型 `step_score/success_rate` 在 32 任务上是常数——**“per-task 路由/刷步骤分”不是主矛盾**；
> - 最低分集中在插拔、开锁、拉拉链、装笔盒、挂杯等**长程/接触敏感**任务，human_4 又明确给出“插头被拔起、毛巾被翻开、拉链被拉开、碗被拿走”等**人为撤销**——**失败恢复**才是单模型最缺的能力；
> - 官方 Isaac Sim/Isaac Lab、sysid、相机标定、USD 任务创建、数据生成与 32 任务阶段模板，使 **real→sim→real 的失败/恢复数据引擎**第一次可落地。
> 因此 U14 的三词映射为：**仿真到现实 → I18 R2S2R；失败恢复 → I19 F-REC（主押注）；模仿学习 → I20 FAIL-IL**。所有外部事实附来源与检索日期 2026-12-13，推断严格受限于 F19–F24。

---

## 0. 事实底座（继承 F1–F18，U14 增补 F19–F24；全部于 2026-12-13 复核）

- **F19（全量榜单 JSON，2026-12-13 实取）**：`https://unibot.unitree.com/leaderboard_data.json`（44,950 B，保存 `/tmp/lb.json`）含 8 个 `generalist`、32 任务、`specialist: []`。按平均成功率：MolmoAct2 29.7 / 39.0 / 44.02s；WALL-OSS-0.5 28.5 / 38.9 / 43.74s；DreamZero 27.9 / 37.9 / 44.59s；Spirit-v1.5 25.9 / 34.4 / 45.19s；DM0 23.5 / 31.7 / 45.11s；PI-0.5 22.8 / 30.6 / 43.88s；GigaBrain-0 22.6 / 29.5 / 43.76s；GR00T N1.5 20.5 / 28.1 / 44.71s。**8 模型极差仅 9.2pt，平均时长 43.7–45.2s**。
- **F19 续（任务级结构）**：单任务最高 42.0%（DreamZero/Place Photo Frames），最低 6.3%（GR00T/Unlock），跨模型任务 SD 最高 9.5（Hang the Cup）；逐任务冠军 MolmoAct2 8、WALL 7、DreamZero 6、Spirit 5、DM0 2、PI 2、Giga 1、GR00T 1；**逐任务 oracle 路由均值 33.96%，仅比榜首 29.7 高 4.26pt**（诊断值，未必合规）。每模型在 32 个任务上的 `step_score/success_rate` 均为同一常数：1.3131 / 1.3649 / 1.3584 / 1.3282 / 1.3489 / 1.3421 / 1.3053 / 1.3707，任务级 std ≤0.0002 ⇒ **榜单 step_score 疑似模型级常数缩放，不是 info.json 阶段分；不能拿它当阶段监督（R68）**。
- **F20（32 任务 info.json，2026-12-13 全取）**：`https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07`。难度 Easy 12 / Medium 12 / Hard 8；阶段模板 **2 段 50/50（11 任务）、3 段 30/30/40（14）、4 段 25×4（5）、5 段 20×5（2）**；**30/32 有 human_1/human_4 注记，23/32 有 unseen_object_3，T31（pencil_case）/T32（syring_water）无泛化注记**。组均成功率：难度 26.05/24.67/24.61；阶段数 25.73/24.95/25.35/23.27（标签/阶段数解释力弱）。
- **F20 续（低分与撤销证据）**：最低任务均值 Plug In Ethernet 17.73、Unlock 20.11、Spell robot 21.82、Organize Stationery 22.47、Open Pill Bottle 22.73、Hang the Cup 22.95、Pick Out Battery 23.31、Zip Up 23.39、Pack Phone 23.88、Organize Pencil Case 24.08；最高 Stack Cups 30.32、Conveyor Food Sorting 29.12、Paper Cup Stacking 28.05、Place Photo Frames 27.98、Store Earphones 27.88、Fruit Basket Collection 27.79、Remove Pinned Note 27.30。human_4 明确给出撤销/移走：T10 `plug_charger` 插头被拔起、T16 `fold_towel` 毛巾被翻开、T17 `organize_stationery` 笔盒合上后打开、T19 `zip_up` 拉链拉上后拉开、T27 `stack_bowls_three` 第二个碗被拿走、T29 `pack_iphone` 外壳盖移开；另有 T12 `unlock` 锁被拿走、T26 `plug_in_ethernet` 网口移开、T24 `sort_food_conveyor` 食品放回传送带起点。每任务 5 条公开评测 episode+视频，**只作验证/对齐，不逐帧训练（R67）**。
- **F21（官方仿真平台，README/仓库，2026-12-13）**：`github.com/unitreerobotics/unitree_sim_isaaclab` 基于 **Isaac Sim 6.2 / Isaac Lab 3.0**；G1 29-DoF 固定底座 `g129` + Dex1/Dex3，另列 G1-D/H2-D/R1；DDS domain 1；**sysid**（关节延迟/电枢/摩擦/偏置，`robots/sysid/<robot>.py`）；相机内外参与标定；seeded reset；关节/物体/奖励同步；数据采集/回放/生成；USD 任务创建；Sim Launcher；MCP/Agent；RSI 目标能力。⇒ 自建 32 任务孪生、注入失败/撤销、生成恢复数据在工程上可行。
- **F22（模型/数据许可与规格，HF/README，2026-12-13）**：`UnifoLM-WLA-1.0-Base` **Apache-2.0**，6B，12.47GB，2026-09-28，约 2500h/64 任务；**54 维 action / 60 维 state、相对 EE SE(3)、chunk 30@30fps**；有 fine-tune/LoRA/model server 文档（`github.com/unitreerobotics/unifolm-wla`）。`UnifoLM-WMA-0-Base` **模型卡明示 CC BY-NC-SA 4.0**（HF API cardData 标 apache-2.0，冲突，按严格者），27.26GB/gated，**不进主路径**。官方 sim 数据 `G1_Dex1_PickPlaceRedBlock_Dataset_Sim` **Apache-2.0**，216 集/163,330 帧/2 任务/648 视频/30fps/LeRobot v2.1/3 相机/4.24GB；另有 PickPlaceCylinder、StackRygBlock。
- **F23（官网/赛制口径，2026-12-13）**：官网称**单模型多任务**；“按平均成功率与步骤分综合排序”；五类泛化=**位置变化、干扰物、桌面背景差异、未见物品、人为干扰**（媒体 2026-07-10，`tech.ifeng.com/c/8ueO0H1KMK7`）。榜单 JSON 有 `specialist` 空数组，单模型/赛道细则仍待确认；飞书规则（中文 `Uz7OdFBcDoqP1dxgH62cHW1CnMh` / 英文 `ZNHIdaGx0oPOlBxNVxkcswqqnnh`）不可抓取，步骤分精确公式未知（R68/R69）。
- **F24（文献复核，2026-12-13）**：Backtrack `arXiv:2610.32941`（冻结 VLA + 0.48–0.88% 失败头 + 回溯，LIBERO-Long +7.4pt）；SAVER `2612.16278`；RePO-VLA `2605.09410`；FLARE `2608.26645`；LIBERO-Recover `2609.05178`；real-to-sim：Agentic RSR `2610.10479`、Real2Worlds2Real `2611.31098`、ConCent `2606.30268`、SyncTwin `2601.09920`、AutoRSR `2610.20336`。⇒ “失败检测+回滚”和“real2sim2real 数据引擎”均有 2026 年工作支撑，但**阶段感知 + 单模型 + 32 任务赛制**的组合仍是空位。
- **来源**：[榜单 JSON](https://unibot.unitree.com/leaderboard_data.json)、[任务 info 模板](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07)、[官方仿真](https://github.com/unitreerobotics/unitree_sim_isaaclab)、[WLA](https://github.com/unitreerobotics/unifolm-wla)、[WLA 模型卡](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base)、[WMA 模型卡](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base)、[sim 数据](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PickPlaceRedBlock_Dataset_Sim)、[官网 challenges](https://unibot.unitree.com/challenges.html)、[五类泛化报道](https://tech.ifeng.com/c/8ueO0H1KMK7)；检索日期均为 2026-12-13。以下推断严格受限于此事实集。

---

## 1. 头部方案画像与瓶颈（U14 追加三条 + 一条评分盲区）

U10–U13 已列 11 个结构性瓶颈（开环块复合误差、延迟抖动、无恢复、步骤分欠优化、黑盒末端、成本、动态盲区、感知失忆、语义-感知失联、验证闭环缺失、数据孤岛）。U14 基于 F19–F24 追加：

| 瓶颈 | 机制 | 对应灵感词 |
|---|---|---|
| ⑫ 仿真-现实断层 | 官方 sim 已具备 sysid/相机/数据生成，但头部方案仍“真机成功轨迹 BC + 真机试错”；孪生不做校准就会负迁移，做了不设保真门更危险；32 任务的长尾接触（插拔/开锁/拉链）在 sim 中难以自动对齐 | 仿真到现实 |
| ⑬ 失败不可恢复 | 阶段 2–5 的长程任务一旦后期滑脱/错位/被移走，episode 直接归零；v13 的 I4 只有毫秒级反射，没有“回到上一个可信阶段再试”的检查点与恢复选项；human_4 的 undo 正是这类失败 | 失败恢复 |
| ⑭ 模仿学习只学成功 | 32k 演示以成功为主，失败前兆、近失败、恢复动作没有进入损失；hazard 头没有标签；阶段标签弱；单模型无法靠“多训几个任务”补齐恢复能力 | 模仿学习 |
| ⑮ 评分口径盲区（诊断） | F19 显示榜单 step_score 与 success_rate 每模型成常数比，说明公开 step_score 可能不是阶段分；若拿它做阶段监督会优化错目标；需本地阶段评测 + 向赛方确认（R68） | 迭代验证（继承） |

---

## 2. 三个灵感词的映射（一条因果链：孪生供数据 → 恢复保长程 → 模仿内化）

### 2.1 「仿真到现实」→ I18 R2S2R：给失败恢复造数据（因）

F21 说明官方 sim 不是玩具：sysid、相机内外参、seeded reset、USD 任务创建、数据生成都已提供；F22 说明官方 sim 数据只有 2 个任务/216 集，覆盖不了 32 任务。I18 的做法不是“sim 训完直接上真机”，而是 **Real→Sim→Real 闭环**：真机片段做 sysid/标定/回放对齐 → 6 个低分任务先建孪生 → 过 E24 保真门 → 域随机化 + human_4 undo 注入 → 生成失败/恢复/近失败/阶段数据 → I20 训练与 I19 调参 → 过 E20 真机不降门才扩 32 任务。孪生不通过就降级为“仅生成恢复数据”，绝不拿 sim 指标替代真机。

### 2.2 「失败恢复」→ I19 F-REC：把 episode 终止变成可恢复事件（机制）

F20 的 human_4 与低分任务给出明确失败模式：插头被拔、毛巾被翻、拉链被拉、碗被拿走、锁被拿走、网口被移开。I19 在 v13 主链旁加一个 **阶段感知恢复旁路**：阶段估计 \(z_t\)（来自 I15/I7）→ hazard 头 \(q_\phi\) 判断“未来 H 步是否会失败”与失败模式 → 回滚到最近**已验证阶段检查点** → 执行共享恢复选项（回撤/重抓/重对准/重新放置/清障）→ 阶段验证器确认前进 → 回主链；预算耗尽则安全停机。I4 仍做毫秒级避碰，I19 做秒级重试，二者分工。每集最多 1–2 次恢复，避免“恢复风暴”。

### 2.3 「模仿学习」→ I20 FAIL-IL：把恢复内化进同一套权重（果）

如果 I19 只是运行时补丁，策略本身仍“没见过失败”，hazard 头也不准。I20 用 I18 的 \(D_{fail}/D_{rec}/D_{near}\) + 真机成功演示，训练 **阶段条件 BC + hazard 辅助 + 恢复加权 + 一致性正则**：同一 VLA 主干多出阶段 token、hazard 头、恢复动作头（小头），辅助头关闭时严格回退 v13。这样 I19 的触发器、回滚后的恢复先验都来自同一模型，满足单模型约束；训练数据全部带来源/许可标签，官方评测视频只做验证（R67）。

三者关系一句话：**I18 造“错与恢复”的数据，I20 把“错与恢复”学进权重，I19 在运行时把“错”变成“回到上一个可信阶段再试”。**

---

## 3. 形式化草图（U14 三个核心新概念）

### 3.1 阶段 POMDP 与 F-REC

- 阶段 POMDP \(M=(S,A,O,T,\Omega,\ell)\)；阶段 \(z_t\in\{1..K\}\)（F20：K=2/3/4/5）；历史 \(h_t=(o_{1:t},a_{1:t})\)；语言 \(\ell\) 整集不变（F15/F16c）。
- hazard：\(q_\phi(h_t)\approx P(\exists\,\text{failure within }H\mid h_t)\)；失败模式 \(m_t\in\{\text{滑脱},\text{错位},\text{掉落},\text{被移走},\text{卡住},\text{超时}\}\)。
- 检查点 \(c_i=(o_i,a_i,\text{EE 位姿},\text{夹爪},\text{物体位姿})\) 存在阶段边界/验证通过点；回滚目标 \(c^{\star}=\arg\max_{c_i:z_i<z_t}c_i\)。
- 触发 \(\tau_t=\mathbb{1}[q_\phi>\theta_h\land z_t\ge2\land\text{cooldown}=0\land n_{rec}<2]\)；恢复选项 \(\omega\in\Omega\) 有 initiation/termination；验证 \(V=\mathbb{1}[\text{阶段前进}\land\text{目标掩码一致}\land\text{接触/力在界}]\)。
- 目标：\(\max \mathbb{E}[\text{SR}+\lambda_s\cdot\text{stage progress}]\)，约束恢复时间 \(\le10s\)、每集恢复次数 \(\le2\)、无安全违规；不可恢复时安全停机。

### 3.2 R2S2R 孪生与保真

- 真机校准 \(D_r\)；仿真参数 \(\theta=(\text{延迟},\text{电枢},\text{摩擦},\text{偏置},\text{相机内外参},\text{物体位姿})\sim p(\theta\mid D_r)\)；孪生 \(M_\theta\)。
- 保真 \(\phi=(\text{物体位姿误差},\text{朝向误差},\text{重投影误差},\text{接触一致率})\)；E24 接受：\(\le(2\text{cm},5^\circ,5\text{px})\)、接触 \(\ge80\%\)、sim-real 排序 \(\rho\ge0.7\)。
- 课程按任务 × 阶段 × 扰动（位置/干扰物/背景/未见物/undo）采样；生成 \((o,\ell,z,a,y,h,m)\)；\(D_{fail}\) 训 hazard，\(D_{rec}\) 训恢复，\(D_{near}\) 做加权；**sim 不当评测真值**。

### 3.3 FAIL-IL 损失

- \(D=D_s\cup D_r\cup D_n\)；样本 \((o,\ell,z,a,y,h,m)\)；\(y\) 成功、\(h\) 未来 H 步失败、\(m\) 失败模式。
- \(\mathcal{L}=\mathbb{E}_{D_s}[w_s\mathcal{L}_{BC}]+\lambda_r\mathbb{E}_{D_r}[\mathcal{L}_{BC}]+\lambda_n\mathbb{E}_{D_n}[w_n\mathcal{L}_{BC}]+\lambda_h\mathcal{L}_{BCE}(q_\phi,h)+\lambda_z\mathcal{L}_{CE}(z)+\lambda_c\mathcal{L}_{cons}(\pi,\pi_{EMA})\)。
- \(w_n=1+\alpha\mathbb{1}[\text{near-failure}]\)；恢复样本按阶段/模式平衡；\(\mathcal{L}_{BC}\) 沿用 action-chunk L1/流匹配；辅助头关闭 = v13 BC；不做 RL、不引入不可审计奖励。

---

## 4. 数据侧洞察（U14 追加，继承 U13 §4）

- **榜单的低分结构比“平均分”更有信息**：最低 10 个任务里多数是插拔/开锁/拉拉链/装盒/挂杯/装手机/电池取出等接触敏感或长程任务；Hang the Cup 跨模型 SD 9.5，说明同一任务对不同策略的失败模式差异极大——统一的大而全策略不如“能检测失败并恢复”的单模型。
- **32 任务阶段模板是免费的结构先验**：2 段 50/50、3 段 30/30/40、4 段 25×4、5 段 20×5；阶段边界天然是检查点位置，阶段权重天然是恢复优先级（后段失败代价更高）。F20 的 30/32 human 注记 + 23/32 unseen 注记可直接转成扰动/验证用例，不需要额外标注。
- **human_4 是“恢复场景”的公开设计说明书**：T10/T16/T17/T19/T27/T29 的 undo 与 T12/T26/T24 的移走，给出 9 个可复现的失败注入模式；用 I18 在孪生里批量注入，用 I19 验证恢复，用 I20 学恢复先验；官方 5 条评测视频只做端到端验证，不逐帧训练（R67）。
- **仿真数据缺口是明确的**：官方 sim 数据仅 2 任务/216 集/163,330 帧，而真机 HF 有 32 任务（HangCup 单仓 1,043 集/194,564 行/4 相机），WLA 预训练约 2500h/64 任务。⇒ I18 不必从零造 32 任务，先 6 个低分任务试点；I20 以真机成功数据为主、孪生失败/恢复数据为辅，避免 sim 数据比例过高（R64）。
- **步骤分口径要单独审计**：F19 的 step/success 常数比说明公开 step_score 不是阶段分；E23 用 100 段人工阶段标注审计本地阶段器，阶段分只作内部诊断，不拿榜单 step_score 做监督（R68）。若赛方后续给出真实阶段公式，再替换 E23 的标签源。
- **数据预算**：I18 6 任务孪生 2–4 周、10k 集 2–4 GPU·天、1–2TB；I19 hazard 头训练 <1 GPU·天；I20 在 WLA/自训主干上 +10–20% 训练时间；I19 在线仅触发时 ≤10s。相比“重训 32 任务大模型”，这是低成本、可回退的加法。

---

## 5. 本轮最大风险与最值得押注

**R64：孪生过拟合 / sim-to-real 负迁移。** 如果 sysid/相机/接触对齐不足，孪生里的“失败-恢复”分布会偏离真机；若把 sim 数据直接混入主策略，可能“sim 涨、真机掉”。缓解是三层硬保险：**E24 孪生保真门**（位姿/朝向/重投影/接触/排序相关）不过 → 孪生只生成恢复数据、不碰主策略；**E20 真机不降门**不过 → 完全回退 v13 real-only；**I19 在线恢复可一键关闭**，且每集最多 1–2 次、预算 ≤10s、无安全点不回滚。R65（误报）、R66（恢复超时/破坏阶段）、R67（视频过拟合/合规）、R68（步骤分误读）、R69（单模型合规）、R70（WMA 许可）、R71（算力）在产物区 §6 逐项登记。

**本轮最值得押注：I19 F-REC 阶段感知失败恢复闭环。** 它是唯一同时被“榜单低分任务结构（F19）＋32 任务阶段/undo 注记（F20）＋官方仿真能力（F21）”三条事实直接支撑的主线：低分任务天然是长程接触任务，human_4 天然给出失败注入用例，官方 sim 天然能批量生成恢复数据；而 v13 的反射只能避碰，不能回到上一个可信阶段。I18 供数据、I20 内化先验、I19 运行时闭环——**一句话：押注“做错后能回到上一个可信阶段再试”的单模型恢复能力，而不是继续卷平均成功率的小数点。**
<!-- IDEA:END -->