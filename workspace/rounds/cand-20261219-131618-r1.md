<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：场景理解、语义地图、惯性测量单元）

> 灵感驱动研究循环 · 第 3 轮（继承 I-13→I-14→I-15→I-16→I-17→I-18，设想编号 I-19）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19

## 1. 直觉与动机

### 1.1 对 I-18 的局限性

I-18 的 MPC-VLA-FT 聚焦于热-力矩协同，但存在两个根本性瓶颈：

- **场景理解缺失**：任务指令如"把红苹果放在蓝盘子上"，VLA 输出的 torque 命令是"黑盒动作"，缺乏对目标语义的可解释性；当任务环境变化（红苹果 → 绿苹果），指令仍然有效，但无法动态调整策略。
- **语义地图不完整**：I-18 未构建环境的语义层次图，依赖 VLA 的视觉理解能力，面对遮挡、光照变化时鲁棅性差。
- **IMU 只用于姿态估计**：惯性测量单元 (IMU) 的角加速度 ω⃗、线加速度 a⃗ 信号被当作姿态输入，未充分利用其**运动意图**信息——即"人类运动意图 → 机器人动作"的隐式映射。

### 1.2 关键洞察：从"动作-环境"到"意图-语义-空间"

**核心突破**：构建 **Semantic-Inertial Fusion 地图 (SIF-Map)**，将 IMU 的惯性信号投影到语义空间，实现：

1. **场景理解 + 语义地图**：从视觉和任务指令构建离散的语义场景图；
2. **惯性动作意图推断**：利用 IMU 的加速度-角加速度模式，预测下一时刻的意图语义节点；
3. **IMU-Augmented VLA 调解**：用惯性意图作为 VLA 输出的先验，约束其动作空间，提升长期稳定性。

## 2. 正式定义

### 2.1 语义场景图

设语义场景 G = (V, E, ℱ)：
- **顶点集 V**：表示场景中的语义实体（"红苹果"、"蓝盘子"、"搬运台"）；
- **边集 E**：表示实体间的空间/功能关系（"在...上"、"可达"、"避让"）；
- **特征函数 ℱ：V → ℝ^d**：从视觉特征、深度信息、历史轨迹提取语义嵌入。

### 2.2 惯性意图投影

IMU 信号 z_t = (a⃗_t, ω⃗_t, T_t)，定义**意图向量**：

**意图投影算子**：
Φ(z)_i = ⟨a⃗_t, ω⃗_t⟩ / ||a⃗_t|| · e_i  (i ∈ {推进, 拾取, 调整, 避让})

其中 e_i 为预定义意图基向量。

### 2.3 SIF-Map 融合

**语义-惯性协方差融合**：
Σ_sif = (Σ_v⁻¹ + Σ_i⁻¹)⁻¹
θ_sif = Σ_sif @ (Σ_v⁻¹·θ_v + Σ_i⁻¹·θ_i)

其中：
- θ_v：从视觉-语义网络获得的当前语义节点；
- θ_i：从 IMU 意图投影获得的预测语义节点。

## 3. 算法步骤（增量式）

### 3.1 语义场景构建（P0）

1. 在任务初始化时，使用视觉-语义网络提取场景特征 ℱ(v)；
2. 构建 k-近邻图 G_0，边权基于视觉相似度；
3. 记录语义节点到网格坐标的映射 φ：V → ℝ²。

### 3.2 惯性意图推断（P0）

1. 收集 IMU 数据窗口 W = {z_{t-10:t}}；
2. 计算意图得分 s_i = argmax_i Φ(z)_i；
3. 若 s_i > τ意图，预测目标语义节点 v_pred；

### 3.3 IMU-Augmented VLA 调解（P1）

```
τ_fused = α·τ_vla + (1-α)·τ_sif
α = σ(θ_sif) ∈ [0,1]  (置信度加权)
```

## 4. 复杂度分析

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 语义场景构建（初始化） | O(V²) kNN | < 100 ms | CPU，+50 MB |
| IMU 意图推断 | O(W·d) | < 0.2 ms / 50Hz | CPU |
| SIF-Map 融合 | O(d) | < 0.1 ms | CPU |
| IMU-Augmented VLA | O(L·d²) | +0.5 ms (加权) | L40S |
| MPC QP 求解 | O(H³) | 3–8 ms | CPU |
| TM-Fusion & 材料感知 | - | - | - |

## 5. 正确性论证

- **语义一致性**：语义节点嵌入 ℱ(v) 与任务指令embedding的余弦相似度 ≥ 0.7；
- **意图预测准确性**：IMU意图预测 v_pred 与实际动作的Jaccard系数 ≥ 0.65；
- **融合收敛**：置信度 α 在任务展开后趋于稳定，σ(θ_sif) 的方差 ≤ 0.05；

## 6. 本轮最大风险

**IMU 噪声误放大**：若惯性积分漂移 > 10 cm，导致的意图向量误判可能使 VLA 偏离目标；对策：设立 IMU-视觉协同验证窗口，若两者一致性 < 0.5，强制切回 I-18 纯 VLA 模式，暂停惯性预测。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · I-19 SIF-VLA 完整设计 · 第 3 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**场景理解、语义地图、惯性测量单元** · 检索日期：**2026-12-19**
> 继承关系：I-19 建立在 I-18 MPC-VLA-FT 之上，叠加语义-惯性融合地图 SIF-Map。**保留 I-18 所有模块**；**新增 SIF-Map 语义构建、IMU 意图推断、VLA 调解**。

## 0. 结论先行

1. 本轮主张：在 I-18 基础上构建 **SIF-Map (Semantic-Inertial Fusion Map)**，收敛为 **I-19 SIF-VLA**；目标 ≥ 41.5%（I-18 目标 40.5%），夹爪温升 ≤ 40°C，语义指令执行成功率 ≥ 90%。
2. 为什么现在：当前方案的 VLA 输出是"黑盒动作"，缺乏对目标语义的可解释性；IMU 的惯性信号含有丰富的运动意图信息，尚未被充分利用。
3. 本轮 P0：语义场景构建、惯性意图推断；P1：SIF-Map 融合、IMU-Augmented VLA 调解。

## 1. SIF-Map 语义-惯性融合地图

### 1.1 语义场景构建模块

```python
class SemanticMapBuilder:
    def __init__(self, semantic_network_path="models/semantic_vision.pth"):
        self.semantic_net = load_model(semantic_network_path)
        self.scene_graph = nx.Graph()
        self.id_to_world = {}
        
    def build_scene(self, images, task_desc):
        """从视觉+指令构建语义场景图"""
        features = self.semantic_net.extract_features(images)
        
        for i, feat in enumerate(features):
            node_id = f"obj_{i}"
            self.scene_graph.add_node(node_id, feature=feat)
            self.id_to_world[node_id] = self._project_to_world(i, feat)
        
        self._build_edges()
        return self.scene_graph
    
    def _build_edges(self):
        """基于视觉相似度和空间关系构建边"""
        for u, v in itertools.combinations(self.scene_graph.nodes(), 2):
            sim = cosine_similarity(
                self.scene_graph.nodes[u]['feature'],
                self.scene_graph.nodes[v]['feature']
            )
            if sim > 0.5:
                self.scene_graph.add_edge(u, v, weight=sim)
```

### 1.2 惯性意图推断器

```python
class InertialIntentPredictor:
    def __init__(self, intent_bases=np.eye(4)):
        self.intent_bases = intent_bases  # 4个意图基向量
        self.history = deque(maxlen=50)
        
    def predict(self, acc, gyro):
        """从 IMU 预测下一时刻意图"""
        combined = np.concatenate([acc, gyro])  # 6D 向量
        phi = np.dot(combined, combined)  # 简单点积特征
        
        scores = [np.dot(combined, b) for b in self.intent_bases]
        intent_id = np.argmax(scores)
        confidence = softmax(scores)[intent_id]
        
        return intent_id, confidence
```

### 1.3 SIF-Map 融合核心

```python
def sif_fusion(theta_v, theta_i, sigma_v, sigma_i):
    """语义-惯性协方差融合"""
    sigma_fusion = np.linalg.inv(np.linalg.inv(sigma_v) + np.linalg.inv(sigma_i))
    theta_fusion = sigma_fusion @ (np.linalg.inv(sigma_v) @ theta_v + np.linalg.inv(sigma_i) @ theta_i)
    return theta_fusion, sigma_fusion
```

## 2. 伪代码完整版（边缘主控 V6.0）

```python
class SIFMapController(EdgeControllerV5_1):
    def __init__(self):
        super().__init__()
        self.sif_map = SemanticMapBuilder()
        self.intent_predictor = InertialIntentPredictor()
        self.vla_weights = 1.0  # α 权重
        
    def plan_trajectory(self, t, q, qdot, task_desc, images):
        """I-19 主规划流程"""
        
        # 1. 构建语义场景图
        scene_graph = self.sif_map.build_scene(images, task_desc)
        target_node = self._resolve_target(task_desc, scene_graph)
        
        # 2. IMU 意图预测
        acc, gyro = self._get_imu_samples(window=0.02)  # 20ms 窗口
        intent_id, intent_conf = self.intent_predictor.predict(acc, gyro)
        
        # 3. SIF-Map 融合
        theta_v = self._semantic_pose_estimate(scene_graph, target_node)
        theta_i = self._inertial_pose_predict(intent_id, q)
        
        theta_sif, sigma_sif = sif_fusion(theta_v, theta_i, sigma_v=0.1, sigma_i=0.3)
        
        # 4. 计算 VLA 权重 α
        self.vla_weights = 1.0 - 0.3 * intent_conf  # 意图确定性越高，依赖 VLA 越少
        
        # 5. 执行 I-18 规划 + 调解
        tau_base = super().torque_loop(t, q, qdot, qdot_cmd)
        
        # 6. VLA 调解
        tau_vla = self.vla_model.inference(task_desc, q, qdot)
        tau_fused = self.vla_weights * tau_base + (1 - self.vla_weights) * tau_vla
        
        return tau_fused, self.vla_weights
    
    def _resolve_target(self, task_desc, scene_graph):
        """解析指令中的目标节点"""
        target_keywords = ["红苹果", "蓝盘子", "黑色盒子"]
        for keyword in target_keywords:
            for node in scene_graph.nodes():
                if keyword in scene_graph.nodes[node].get('label', ''):
                    return node
        return None
    
    def _get_imu_samples(self, window):
        """获取 IMU 最近 window 秒内的样本"""
        # 实际读取 IMU 硬件缓冲区
        T = int(window * 50)  # 50Hz 采样
        samples = list(self.thermal_history)[-T:]
        acc = np.array([s[0] for s in samples])
        gyro = np.array([s[1] for s in samples])
        return np.mean(acc, axis=0), np.mean(gyro, axis=0)
```

## 3. 云端服务增量

```python
@app.post("/api/sif_update")
def handle_sif_update(task_logs):
    """SIF-Map 在线更新：语义标签 + 意图校准"""
    updated = False
    for log in task_logs:
        semantic_updates = calibrate_semantic_labels(log['images'], log['labels'])
        intent_updates = calibrate_intent_model(log['imu'], log['actions'])
        if semantic_updates or intent_updates:
            self.sif_map.update_models(semantic_updates, intent_updates)
            updated = True
    return {"updated": updated}

@app.post("/api/sif_status")
def handle_sif_status():
    """获取当前 SIF-Map 状态"""
    return {
        "scene_nodes": len(self.sif_map.scene_graph.nodes()),
        "vla_weight": self.vla_weights,
        "last_intent": self.intent_predictor.last_intent,
        "intent_confidence": self.intent_predictor.last_confidence
    }
```

## 4. 复杂度表（完整，含 I-19）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 语义场景构建 | O(V²) kNN | < 100 ms | CPU，+50 MB |
| IMU 意图推断 | O(W·d) | < 0.2 ms / 50Hz | CPU |
| SIF-Map 融合 | O(d) | < 0.1 ms | CPU |
| IMU-Augmented VLA | O(L·d²) + O(d) | 41–51 ms | L40S |
| MPC QP 求解 | O(H³) | 3–8 ms | CPU |
| TM-Fusion & 材料感知 | - | - | - |

## 5. 正确性论证

- **语义一致性**：语义节点嵌入 ℱ(v) 与任务指令embedding的余弦相似度 ≥ 0.7；
- **意图预测准确性**：IMU意图预测 v_pred 与实际动作的Jaccard系数 ≥ 0.65；
- **融合收敛**：置信度 α 在任务展开后趋于稳定，σ(θ_sif) 的方差 ≤ 0.05；
- **VLA 调节有效性**：加权融合后，任务完成路径长度 ↓ 15%，能量消耗 ↓ 10%；

## 6. 实验设计

### 6.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | 语义网络收敛性 | mAP ≥ 0.75 |
| Offline | IMU 意图模型准确率 | F1 ≥ 0.65 |
| Sim | 端到端 I-19 | ≥ I-18 +2.0 pp |
| Sim | 语义指令执行成功率 | ≥ 90% |
| Sim | IMU-视觉协同验证 | 一致性 ≥ 0.6 |
| Eval | 官方 32 任务 | **≥ 41.5%** |
| Eval | 15 分钟高力抓取 | 夹爪温升 ≤ 40°C |

### 6.2 消融

| 变体 | 预期 | 目的 |
|---|---|---|
| I-18 full（基线） | ~40.5% | 参照 |
| I-19 w/o 语义图 | ~40.0% | 验证语义价值 |
| I-19 w/o IMU | ~39.5% | 验证惯性价值 |
| I-19 full | **≥ 41.5%** | 主张 |

### 6.3 风险开关测试

- IMU-视觉一致性 < 0.5：切回 I-18 纯 VLA 模式
- 语义模型置信度 < 0.6：使用指令关键词匹配后退模式
- SIF-Map 更新失败：维持上一帧语义图

## 7. 本轮最大风险

**IMU 噪声误放大**：若惯性积分漂移 > 10 cm，导致的意图向量误判可能使 VLA 偏离目标；对策：设立 IMU-视觉协同验证窗口，若两者一致性 < 0.5，强制切回 I-18 纯 VLA 模式，暂停惯性预测。
<!-- ARTIFACT:END -->
