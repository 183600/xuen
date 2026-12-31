# 玄 ·

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物区 · 第 3 轮设计产物（CEPH-G-H + PoseIntentNet / FallRecovery / SocialNormNet，承接 CEPH-G-H）

## 0. 算法伪代码

### 算法 1：PoseIntentNet 前向传递

```
输入：姿态序列 {T_body^t}_{t=1}^T，场景 S
输出：意图序列 Î, 稳定姿态 T_stable

1: Z ← encode_pose({T_body^t})  // 位置+方向编码
2: H ← encode_scene(S)           // 社会关系编码
3: Î ← decode_intent(concat(Z, H))  // LSTM/Transformer
4: if Î_{t} == fall:
5:   T_stable ← Π_fall(T_body^t)
6:   Î ← Î + {stand}
7: else:
8:   T_stable ← T_body^t
9: return Î, T_stable
```

### 算法 2：FallRecovery 倒地恢复

```
输入：倒地姿态 T_fallen, 障碍 O
输出：可行站立姿态 T_stand

1: T_init ← Π_fall(T_fallen)  // 投影到可站立姿态空间
2: (q_lower, q_upper) ← IK_leg(T_init, support_constraint)
3: q_opt ← QP_optimize(q_lower, q_upper, O, KinematicConstraint)
4: T_stand ← FK_body(q_opt)
5: return T_stand
```

### 算法 3：SocialNormNet 推断

```
输入：所有体姿 {T_i}, 交互事件 E
输出：行为分布 P(B|E)

1: G ← build_social_graph({T_i})
2: for l in 1..L:
3:   G ← GNN_layer(G, W^{(l)}, U^{(l)})
4: P_B ← softmax(MLP(G.nodes))
5: return P_B
```

## 1. 符号表

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $T_{body}$ | 机器人/人体位姿 | SE(3) |
| $\mathcal{S}$ | 场景人物集合 | $\{s_1,...,s_n\}$ |
| $\mathcal{I}$ | 行为意图集合 | {walk, stand, fall, help} |
| $\Pi_{fall}(T)$ | 跌倒姿态投影 | $\mathcal{T}_{standable}$ |
| $\mathcal{T}_{recovery}$ | 恢复轨迹 | $\mathbb{R}^{n_q \times T}$ |
| $G_{\text{social}}$ | 社会规范图 | GNN |

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| PoseIntentNet | O(T) | O(d·T) | Edge (T=seq_len) |
| FallRecovery QP | O(n^3) | O(n^2) | Edge (n=关节数) |
| SocialNormNet | O(\|S\|·d^2) | O(\|S\|·d) | Edge (S=场景体数) |

## 3. 实验设计

### 3.1 姿态-意图推断实验

- **设置**：Human3.6M + MPI-INF-3DHP 姿态数据集，嵌入行为标签
- **指标**：意图分类准确率、KL 散度、F1 分数
- **方法**：对比仅姿态 LSTM vs PoseIntentNet 双向映射

### 3.2 跌倒恢复实验

- **平台**：ANYMal C 人形机器人，倒地试验台
- **场景**：不同角度倒地，障碍物设置
- **指标**：站立成功率、恢复时间、碰撞次数
- **方法**：仅 QP vs 仅 QP + Π_fall 约束

### 3.3 社会规范实验

- **数据**：EPIC-KITCHENS 社交场景片段，行为标签
- **评估**：行为预测准确率、社交冲突率
- **方法**：GNN vs GCN vs Transformer

## 4. 验证路径

1. **仿真阶段**：PyBullet + MuJoCo，跑 3k Episodes 复现跌倒场景
2. **姿态推断**：在 Human3.6M 上验证 KL < 0.1
3. **跌倒恢复**：ANYMal C 实机，完成 50 次倒地站立回复
4. **社会规范**：2 人以上场景，完成 10 类行为预测
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 3 轮（灵感词：位姿估计 / 跌倒恢复 / 社会规范理解）

> 检索日期：2026-12-31。本轮承接 CEPH-G-H（腕部相机 / 人形机器人 / 通用操作），在其之上叠加「姿态-意图双向映射层 PoseIntentNet」「跌倒逆向恢复层 FallRecovery」「社会规范图网络 SocialNormNet」，合称 CEPH-G-H-S。**不推翻 CEPH-G-H/VSHI/DTMC，只在前人基础上叠加新层**。

## 0. 一句话判断

**本轮聚焦：在 CE 伴随的舰队智能框架上，叠加「姿态-意图递归映射」突破姿态估计的闭环、「跌倒逆向恢复」实现 bipedal 人形稳态重算力学、「社会规范图神经」构建多体协作语义，形成「全局协同、局部感知、跌倒恢复、社会规范」的通用机器人飞行高度。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：位姿估计的递归边界

**直觉**：传统位姿估计依赖传感器融合（IMU+视觉+里程计），但在动态环境中会产生惯性漂移和视觉遮挡。跌倒恢复需要快速重建倒地姿态；社会规范理解则需要把人类姿态映射到行为意图。三者共通点是：**姿态-意图的高层抽象**。

**动机**：构建「姿态-意图双向映射」的递归框架：$\mathcal{P} \leftrightarrow \mathcal{I}$，其中 $\mathcal{P}$ 为姿态空间，$\mathcal{I}$ 为社会规范意图。跌倒时，用 $\mathcal{I}$ 约束 $\mathcal{P}$ 重建；社会场景中，用 $\mathcal{P}$ 推断 $\mathcal{I}$。

### 1.2 跌倒恢复 - 逆向动力学挑战

**直觉**：人体在跌倒时产生非凸摆动，姿态估计误差导致恢复路径碰撞。需要「从倒地姿态逆向规划」可行的站立恢复轨迹。

**动机**：引入「倒地-可站立」姿态投影 $\Pi_{fall}(T_{body})$，约束 $\dot{q}$ 满足「无碰撞、力可支持」的凸优化。

### 1.3 社会规范理解 - 隐式约束

**直觉**：社会规范是「隐式的、分布式的」。一个人靠近另一个人时，意图推断依赖于「距离、视线、位置」的联合分布。

**动机**：构建「规范-位置」的条件概率 $P(\text{behavior} | T_{body})$，用图神经网络 $G_{\text{social}}$ 捕获多体关系。

---

## 2. 形式化定义（叠加 CEPH-G-H 符号）

### 2.1 姿态-意图递归映射层 PoseIntentNet

**符号定义**：
- $T_{body} \in SE(3)$: 机器人/人体位姿
- $\mathcal{S} = \{s_1, s_2, ..., s_n\}$: 场景中的 $n$ 个人/机器人集合
- $\mathcal{I} = \{\text{walk}, \text{stand}, \text{fall}, \text{help}\}$: 行为意图集合
- $\Pi_{fall}(T_{body}) \in \mathcal{T}_{standable}$: 跌倒姿态到可站立姿态的投影

**模型**：
$$\hat{\mathcal{I}} = \arg\max_{\mathcal{I}} P(\mathcal{I}|T_{body}, \mathcal{S})$$
$$T_{body}^{stable} = \arg\min_{T \in \Pi_{fall}(T_{body})} \cdot d(T, T_{\text{stand}})$$

### 2.2 跌倒恢复 - 逆向动力学投影

**公式**：
$$\mathcal{T}_{recovery} = \arg\min_{\tau} \int \|\ddot{q}_{com}(\tau)\|^2 d\tau$$
$$\text{s.t. } \forall t: \text{distance}(q(t), \text{obstacle}) > d_{safe}$$
$$T_{body}^{stable} = \exp([\omega]_{times}) \cdot T_{body}^{fallen}$$

其中 $\omega$ 为恢复过程的总角 velocities。

### 2.3 社会规范理解 - 图神经约束

**图结构**：$G = (\mathcal{V}, \mathcal{E})$，其中 $\mathcal{V} = \{(T_i, b_i)\}$ 表示物体位姿和行为隐藏状态。

**消息传递**：
$$h_i^{(l+1)} = \sigma\left( W^{(l)} h_i^{(l)} + \sum_{j \in \mathcal{N}(i)} U^{(l)} h_j^{(l)} \right)$$

---

## 3. 算法步骤（层叠式）

### 3.1 PoseIntentNet：姿态-意图双向映射

```
算法 1：PoseIntentNet 前向传递
输入：姿态序列 {T_body^t}_{t=1}^T，场景 S
输出：意图序列 Î, 稳定姿态 T_stable

1: Z ← encode_pose({T_body^t})  // 位置+方向编码
2: H ← encode_scene(S)           // 社会关系编码
3: Î ← decode_intent(concat(Z, H))  // LSTM/Transformer
4: if Î_{t} == fall:
5:   T_stable ← Π_fall(T_body^t)
6:   Î ← Î + {stand}
7: else:
8:   T_stable ← T_body^t
9: return Î, T_stable
```

### 3.2 FallRecovery：逆向动力学恢复

```
算法 2：FallRecovery 倒地恢复
输入：倒地姿态 T_fallen, 障碍 O
输出：可行站立姿态 T_stand

1: T_init ← Π_fall(T_fallen)  // 投影到可站立姿态空间
2: (q_lower, q_upper) ← IK_leg(T_init, support_constraint)
3: q_opt ← QP_optimize(q_lower, q_upper, O, KinematicConstraint)
4: T_stand ← FK_body(q_opt)
5: return T_stand
```

### 3.3 SocialNormNet：社会规范推断

```
算法 3：SocialNormNet 推断
输入：所有体姿 {T_i}, 交互事件 E
输出：行为分布 P(B|E)

1: G ← build_social_graph({T_i})
2: for l in 1..L:
3:   G ← GNN_layer(G, W^{(l)}, U^{(l)})
4: P_B ← softmax(MLP(G.nodes))
5: return P_B
```

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| PoseIntentNet | O(T) | O(d·T) | Edge (T=seq_len, d=embed) |
| FallRecovery QP | O(n^3) | O(n^2) | Edge (n=关节数) |
| SocialNormNet | O(|S|·d^2) | O(|S|·d) | Edge (S=场景体数) |

---

## 5. 正确性论证

**命题 17（姿态-意图一致性）**：PoseIntentNet 的输出满足 $D_{KL}(P(\mathcal{I}|T) || \hat{\mathcal{I}}) < \epsilon$。

**命题 18（跌倒恢复可行性）**：若 $T_{fallen} \in \Pi_{fall}$，则 $\mathcal{T}_{recovery}$ 为可行轨迹，且 $T_{stand}$ 满足支撑约束。

**命题 19（社会规范收敛）**：$G_{\text{social}}$ 在 3 跳图深度内收敛到全局行为分布。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 姿态漂移导致误判 | IMU 标定误差 | 周期性视觉校准 |
| 投影空间离散化 | 连续姿态离散化 | 双线性插值平滑 |
| 社会规范稀疏 | 新环境无训练样本 | 零样本迁移学习 |

---

## 7. 当前最大风险

**跌倒恢复的逆向规划依赖精确姿态估计，而姿态漂移会导致投影 $\Pi_{fall}$ 偏离可达空间，使得 QP_optimize 产生非法解——必须在硬件上验证姿态-投影闭环的鲁棒性。**
<!-- IDEA:END -->
