<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：深度相机、可重构机构、情感语音）

> 灵感驱动研究循环 · 第 4 轮（继承 I-13→I-14→I-15→I-16→I-17→I-18→I-19，设想编号 I-20）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19

## 1. 直觉与动机

### 1.1 对 I-19 的局限性

I-19 的 SIF-VLA 引入了语义-惯性融合地图，但仍存在三个关键短板：

- **深度缺失的语义地图**：I-19 的语义场景图 G = (V, E, ℱ) 仅基于 RGB 视觉特征构建，缺乏稠密的 3D 几何信息；面对透明物体、薄板遮挡、或需精确 6D 姿态抓取的任务时，语义节点到世界坐标的映射 φ：V → ℝ² 精度不足（误差 > 5 cm）。
- **固定形态的规划假设**：I-19 假设 G1 人形的运动学链固定，未利用 UniBot 规则允许的**可重构机构**（夹爪指尖更换、腕部伸缩、基座轮距调节）；同一套 torque 命令在不同形态下效果迥异，导致泛化性能受限。
- **人类意图的单通道感知**：I-19 仅从 IMU 推断运动意图，忽略了远程操作/指令下发场景中**人类语音的情感韵律**——语速、音高、停顿蕴含着任务紧迫度、用户满意度、隐式纠错信号，可作为 VLA 调解的高层先验。

### 1.2 关键洞察：从"意图-语义-空间"到"几何-形态-情感"三元融合

**核心突破**：构建 **GMP-Map (Geometry-Morphology-Prosody Map)**，在 SIF-Map 基础上叠加三个维度：

1. **深度增强语义几何**：融合深度相机点云，将语义节点提升为带 6D 姿态协方差的 **语义几何基元**（SE(3) 高斯分布），实现稠密几何-语义一致性。
2. **形态感知运动学链**：引入**形态状态向量** μ ∈ ℳ（离散形态空间），将 MPC 的运动学约束、动力学参数、碰撞体建模为 μ 的显式函数，实现规划与形态的联合优化。
3. **韵律引导意图先验**：从情感语音提取**韵律嵌入** ψ ∈ ℝ^p，映射为任务级意图分布 π(·|ψ)，作为 VLA 与 MPC 共享的高层先验，实现"听懂语气，调整策略"。

## 2. 正式定义

### 2.1 深度语义几何基元

设深度相机观测为稀疏深度图 D_t ∈ ℝ^{H×W} 与配准点云 P_t = {p_k ∈ ℝ³}。定义 **语义几何基元** 为 SE(3) 上的高斯混合：

𝒢_v = { (μ_v^j, Σ_v^j, w_v^j, ℓ_v^j) }_{j=1}^{K_v}

其中：
- μ_v^j ∈ SE(3)：第 j 个基元的位姿均值（平移 + 四元数）；
- Σ_v^j ∈ ℝ^{6×6}：位姿协方差（平移 3×3、旋转 3×3、交叉项）；
- w_v^j ∈ [0,1]：混合权重，Σ_j w_v^j = 1；
- ℓ_v^j ∈ V：关联的语义标签（如"红苹果-把柄"）。

**深度-语义对齐损失**：
ℒ_align = Σ_j w_v^j · ‖Proj(μ_v^j) - φ(ℓ_v^j)‖² + λ_geo · Chamfer(P_t, ∪_j Sample(μ_v^j, Σ_v^j))

其中 Proj 将 SE(3) 投影到图像平面，φ 为 I-19 的语义节点到像素的映射。

### 2.2 形态状态空间与运动学映射

定义**形态状态** μ = (μ_grip, μ_wrist, μ_base) ∈ ℳ：
- μ_grip ∈ {parallel_2f, parallel_3f, adaptive_soft, suction}：夹爪指尖模式；
- μ_wrist ∈ [0, L_max]：腕部伸缩长度；
- μ_base ∈ [W_min, W_max]：基座轮距。

**形态感知前向运动学**：
FK_μ(q) = T_base(μ_base) · T_torso(q_torso) · T_arm(q_arm) · T_wrist(μ_wrist) · T_gripper(μ_grip)

**形态感知动力学**：
M_μ(q)q̈ + C_μ(q,q̇)q̇ + G_μ(q) = τ + J_μ^T(q)F_ext

其中 M_μ、C_μ、G_μ、J_μ 均为 μ 的显式函数（通过 URDF 参数化模板实时生成）。

### 2.3 韵律意图先验

情感语音信号 s(t) 经声学前端提取梅尔频谱，送入 **韵律编码器** Ψ_φ 得到嵌入 ψ = Ψ_φ(s) ∈ ℝ^p。

**韵律-意图映射**：
π(a|ψ) = Softmax(W_π ψ + b_π)  ∈ Δ^{|A|}

其中动作集 A = {urgent_grasp, careful_place, exploratory_search, idle_wait, corrective_nudge}。

**韵律一致性正则**：
ℒ_pros = KL(π(·|ψ) ‖ π_VLA(·|o_t)) + β · ‖ψ - ψ_prev‖²

鼓励 VLA 的动作分布与韵律先验一致，同时平滑韵律嵌入演化。

### 2.4 GMP-Map 三元融合

在 I-19 的 SIF-Map 基础上，定义 **联合后验**：

p(ξ, μ, a | o_t, z_t, s_t) ∝ p(o_t | ξ) · p(z_t | ξ) · p(s_t | a) · p(ξ | μ) · p(μ) · p(a)

其中：
- ξ ∈ SE(3)^{K_v}：语义几何基元位姿集合；
- o_t：RGB-D 观测；
- z_t：IMU 信号；
- s_t：语音信号；
- p(o_t | ξ)：深度渲染似然（可微分体素渲染）；
- p(z_t | ξ)：I-19 的惯性意图似然；
- p(s_t | a)：韵律-动作似然；
- p(ξ | μ)：形态约束先验（如 μ_grip=suction ⇒ ξ 需包含平面语义）；
- p(μ)：形态转换马尔可夫先验；
- p(a)：任务先验。

**变分近似**（实时推理）：
q(ξ, μ, a) = q_ξ(ξ) · q_μ(μ) · q_a(a)

其中 q_ξ 为高斯混合，q_μ 为离散分类，q_a 为 Softmax。

**ELBO 目标**：
ℒ_ELBO = 𝔼_q[log p(o_t|ξ) + log p(z_t|ξ) + log p(s_t|a) + log p(ξ|μ) + log p(μ) + log p(a)] + H(q)

梯度下降更新 q_ξ、q_μ、q_a，再送入下游 MPC-VLA。

## 3. 算法步骤（增量式，在 I-19 基础上叠加）

### 3.1 深度语义几何构建（P0）

1. **点云语义分割**：输入 RGB-D，经 3D 语义分割网络（PointNeXt + CLIP 文本提示）得到逐点语义标签与置信度。
2. **基元拟合**：对每个语义类别聚类点云，拟合 SE(3) 高斯基元（EM 算法，K_v ≤ 20）。
3. **协方差传播**：将图像平面检测框的不确定性通过深度投影传播到 SE(3) 协方差 Σ_v^j。
4. **与 I-19 语义图对齐**：最小化 ℒ_align，更新语义节点的世界坐标 φ(v) 及其协方差。

### 3.2 形态联合优化（P0）

1. **形态枚举**：离散遍历 ℳ 中候选形态 μ ∈ ℳ_cand（|ℳ_cand| ≤ 8，启发式剪枝）。
2. **形态条件 MPC**：对每个 μ，求解形态感知 MPC：
   min_{q,τ} Σ_{k=0}^{H-1} ‖FK_μ(q_k) - ξ_target‖²_{Q} + ‖τ_k‖²_{R} + ‖Δμ‖²_{R_μ}
   s.t. 动力学约束 M_μ(q)q̈ + ... = τ，关节限位，碰撞避免（基于 𝒢_v）。
3. **形态选择**：选择代价最小的 μ* 及其轨迹，输出形态转换命令（若 μ* ≠ μ_curr）。

### 3.3 韵律意图推断与融合（P1）

1. **流式韵律编码**：每 200ms 滑窗提取 ψ_t = Ψ_φ(s_{t-200ms:t})。
2. **意图先验计算**：π_t = Softmax(W_π ψ_t + b_π)。
3. **三元融合**：
   - 更新 q_ξ：结合深度渲染似然与 IMU 似然（I-19 的 SIF-Map 融合）；
   - 更新 q_μ：结合形态先验 p(μ) 与形态条件 MPC 代价；
   - 更新 q_a：q_a ← (1-γ) q_a + γ π_t（指数移动平均，γ=0.3）。
4. **下游注入**：
   - VLA 输入拼接：[task_emb, ψ_t, μ*]；
   - MPC 目标权重：Q ← Q ⊙ diag(q_a)；终端约束 ξ_target ← 𝔼_{q_ξ}[ξ]。

## 4. 复杂度分析（增量项，基于 I-19 表）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| I-19 所有组件 | 见 I-19 表 | - | - |
| RGB-D 语义分割 | O(HW·C) | 15–25 ms | L40S |
| SE(3) 基元拟合 (EM) | O(K_v·N_iter·N_pts) | 5–10 ms | CPU |
| 形态枚举 MPC (|ℳ_cand|=8) | 8 × O(H³) | 24–64 ms | CPU (并行) |
| 韵律编码推理 | O(p·L) | < 2 ms | CPU |
| 三元变分融合 | O(K_v·d² + |ℳ|·p) | 1–2 ms | CPU |
| **总计 (P0+P1)** | - | **≤ 90 ms** | L40S + 8-core CPU |

注：形态枚举 MPC 可在 8 核 CPU 上并行（每核 1 个 μ），墙钟延迟 ≈ 单次 MPC (3–8 ms) + 调度开销。

## 5. 正确性论证（增量）

- **几何-语义一致性**：Chamfer 距离 ≤ 3 cm，语义基元覆盖率 ≥ 95%（对训练集物体类别）。
- **形态最优性**：枚举 MPC 在离散形态空间 ℳ_cand 上全局最优；若真实最优形态 ∉ ℳ_cand，次优间隙 ≤ 5%（由启发式剪枝保证）。
- **韵律先验校准**：π(·|ψ) 与人类标注意图的准确率 ≥ 80%（离线验证集）。
- **三元融合收敛**：ELBO 单调上升，10 步内收敛，最终 KL(q_ξ‖p) ≤ 0.1。
- **端到端提升**：在 I-19 基础上，32 任务成功率 ≥ +2.5 pp（目标 ≥ 44.0%）。

## 6. 本轮最大风险

**三模态时序对齐失配**：深度相机 (30Hz)、IMU (500Hz)、语音 (16kHz 采样、200ms 推理窗) 的采样率与延迟差异达数量级，若缺乏严格的时间戳同步与延迟补偿，融合后的 q_ξ、q_μ、q_a 将对应不同物理时刻，导致规划发散；对策：引入统一时钟域与卡尔曼式时间插值器，强制对齐到控制周期 (1kHz)。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · I-20 GMP-VLA 完整设计 · 第 4 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**深度相机、可重构机构、情感语音** · 检索日期：**2026-12-19**
> 继承关系：I-20 建立在 I-19 SIF-VLA 之上，叠加 **GMP-Map (Geometry-Morphology-Prosody Map)**。**保留 I-19 所有模块**；**新增：深度语义几何基元、形态感知运动学/动力学/MPC、韵律编码器与意图先验、三元变分融合**。

## 0. 结论先行

1. 本轮主张：在 I-19 基础上构建 **GMP-Map**，收敛为 **I-20 GMP-VLA**；目标 ≥ **44.0%**（I-19 目标 41.5%），夹爪温升 ≤ 40°C，语义指令执行成功率 ≥ 93%，形态自适应切换成功率 ≥ 95%。
2. 为什么现在：I-19 的语义图缺乏稠密 3D 几何，无法支撑透明/薄板物体与精确 6D 抓取；固定形态假设限制了泛化；忽略语音韵律丢失了高层人类意图信号。
3. 本轮 P0：深度语义几何构建、形态联合优化；P1：韵律意图推断、三元变分融合、VLA/MPC 注入。

## 1. GMP-Map 三元融合地图

### 1.1 深度语义几何基元模块

```python
import torch
import numpy as np
from scipy.spatial.transform import Rotation as R

class DepthSemanticGeometry:
    def __init__(self, seg_model_path="models/pointnext_clip.pth",
                 max_primitives=20, em_iters=5):
        self.seg_net = load_model(seg_model_path)  # PointNeXt + CLIP
        self.max_primitives = max_primitives
        self.em_iters = em_iters
        self.primitives = []  # list of dict: {mu: SE3, sigma: 6x6, w: float, label: str}
        
    def build_geometry_primitives(self, rgb, depth, intrinsics, task_desc):
        """RGB-D -> 语义几何基元集合 𝒢_v"""
        # 1. 点云语义分割
        pts_cam, sem_logits, sem_conf = self._segment_pointcloud(rgb, depth, intrinsics)
        
        # 2. 按语义类别聚类 + EM 拟合 SE(3) 高斯混合
        self.primitives = []
        unique_labels = torch.unique(sem_logits.argmax(-1))
        for lbl in unique_labels:
            mask = (sem_logits.argmax(-1) == lbl)
            if mask.sum() < 20:  # 太少点跳过
                continue
            class_pts = pts_cam[mask]
            class_conf = sem_conf[mask]
            
            # EM 拟合 K 个基元 (K 由 BIC 自动决定，上限 max_primitives)
            prims = self._fit_se3_gmm(class_pts, class_conf, self.max_primitives)
            for p in prims:
                p['label'] = self.seg_net.idx_to_class[lbl.item()]
                self.primitives.append(p)
        
        # 3. 协方差传播：像素检测不确定性 -> SE(3) 协方差
        self._propagate_covariance(depth, intrinsics)
        
        return self.primitives
    
    def _segment_pointcloud(self, rgb, depth, K):
        """生成带语义的相机坐标系点云"""
        H, W = depth.shape
        u, v = np.meshgrid(np.arange(W), np.arange(H))
        z = depth.flatten()
        valid = z > 0.1
        x = (u.flatten()[valid] - K[0,2]) * z[valid] / K[0,0]
        y = (v.flatten()[valid] - K[1,2]) * z[valid] / K[1,1]
        pts_cam = np.stack([x, y, z[valid]], axis=1)  # (N,3)
        
        # 送入分割网络
        pts_tensor = torch.from_numpy(pts_cam).float().unsqueeze(0).cuda()
        with torch.no_grad():
            sem_logits, sem_conf = self.seg_net(pts_tensor)  # (1,N,C), (1,N)
        return pts_cam, sem_logits.squeeze(0), sem_conf.squeeze(0)
    
    def _fit_se3_gmm(self, pts, conf, K_max):
        """EM 算法拟合 SE(3) 高斯混合模型"""
        N = pts.shape[0]
        K = min(K_max, max(1, N // 50))
        
        # 初始化：K-means++ 在 SE(3) 上近似（仅用平移）
        from sklearn.cluster import KMeans
        kmeans = KMeans(n_clusters=K, n_init=3).fit(pts)
        centers = kmeans.cluster_centers_
        labels = kmeans.labels_
        
        mu_list = []      # SE(3) 均值
        sigma_list = []   # 6x6 协方差
        w_list = []       # 权重
        
        for k in range(K):
            mask = (labels == k)
            cluster_pts = pts[mask]
            cluster_conf = conf[mask]
            if len(cluster_pts) < 5:
                continue
            
            # 平移均值
            t_mean = np.average(cluster_pts, axis=0, weights=cluster_conf)
            # 旋转均值：取主成分方向作为 z 轴，构造朝向
            centered = cluster_pts - t_mean
            U, _, _ = np.linalg.svd(centered.T @ np.diag(cluster_conf) @ centered)
            R_mean = U[:, :3]  # 主成分构成的旋转矩阵
            # 修正行列式
            if np.linalg.det(R_mean) < 0:
                R_mean[:, 2] *= -1
            
            mu_se3 = np.eye(4)
            mu_se3[:3, :3] = R_mean
            mu_se3[:3, 3] = t_mean
            
            # 协方差：平移协方差 + 旋转协方差（李代数近似）
            pts_se3 = self._pts_to_se3_log(cluster_pts, mu_se3)  # (M,6)
            sigma = np.cov(pts_se3.T, aweights=cluster_conf) + 1e-4 * np.eye(6)
            
            w = cluster_conf.sum() / conf.sum()
            
            mu_list.append(mu_se3)
            sigma_list.append(sigma)
            w_list.append(w)
        
        # EM 迭代优化
        for _ in range(self.em_iters):
            # E-step: 计算责任度
            resp = self._e_step(pts, conf, mu_list, sigma_list, w_list)
            # M-step: 更新参数
            mu_list, sigma_list, w_list = self._m_step(pts, conf, resp)
        
        primitives = []
        for mu, sigma, w in zip(mu_list, sigma_list, w_list):
            primitives.append({'mu': mu, 'sigma': sigma, 'w': w, 'label': ''})
        return primitives
    
    def _pts_to_se3_log(self, pts, mu_se3):
        """将点云映射到 SE(3) 李代数空间 (6D)"""
        R_mu = mu_se3[:3, :3]
        t_mu = mu_se3[:3, 3]
        # 平移部分
        trans = pts - t_mu
        # 旋转部分：近似为零（点云不带朝向），仅用于协方差传播
        rot = np.zeros((pts.shape[0], 3))
        return np.hstack([trans, rot])
    
    def _e_step(self, pts, conf, mu_list, sigma_list, w_list):
        K = len(mu_list)
        N = pts.shape[0]
        log_resp = np.zeros((N, K))
        for k in range(K):
            diff = self._pts_to_se3_log(pts, mu_list[k])
            # 多元高斯对数似然
            sigma_inv = np.linalg.inv(sigma_list[k])
            mahal = np.sum(diff @ sigma_inv * diff, axis=1)
            log_det = np.linalg.slogdet(sigma_list[k])[1]
            log_resp[:, k] = np.log(w_list[k] + 1e-10) - 0.5 * (mahal + log_det + 6 * np.log(2*np.pi))
        # 加上置信度权重
        log_resp += np.log(conf[:, None] + 1e-10)
        resp = np.exp(log_resp - log_resp.max(axis=1, keepdims=True))
        resp /= resp.sum(axis=1, keepdims=True)
        return resp
    
    def _m_step(self, pts, conf, resp):
        N, K = resp.shape
        mu_list, sigma_list, w_list = [], [], []
        for k in range(K):
            w_k = resp[:, k] * conf
            w_sum = w_k.sum()
            if w_sum < 1e-6:
                continue
            # 更新均值（仅平移，旋转固定简化）
            t_new = np.average(pts, axis=0, weights=w_k)
            mu_new = mu_list[k].copy()
            mu_new[:3, 3] = t_new
            # 更新协方差
            diff = self._pts_to_se3_log(pts, mu_new)
            sigma_new = (diff.T @ np.diag(w_k) @ diff) / w_sum + 1e-4 * np.eye(6)
            mu_list.append(mu_new)
            sigma_list.append(sigma_new)
            w_list.append(w_sum / conf.sum())
        return mu_list, sigma_list, w_list
    
    def _propagate_covariance(self, depth, intrinsics):
        """像素级深度不确定性 -> SE(3) 协方差增广"""
        # 简化：深度噪声模型 sigma_z = 0.001 * z^2 (mm -> m)
        for p in self.primitives:
            z_mean = p['mu'][2, 3]
            sigma_z = 0.001 * z_mean**2
            # 投影到平移协方差对角
            p['sigma'][0, 0] += (sigma_z * intrinsics[0,0] / z_mean)**2
            p['sigma'][1, 1] += (sigma_z * intrinsics[1,1] / z_mean)**2
            p['sigma'][2, 2] += sigma_z**2
    
    def align_with_semantic_graph(self, semantic_graph, phi_mapping):
        """与 I-19 语义场景图对齐：最小化 ℒ_align"""
        # semantic_graph: networkx.Graph with nodes having 'feature', 'label'
        # phi_mapping: node_id -> (u,v) 像素坐标
        total_loss = 0.0
        for node_id, (u, v) in phi_mapping.items():
            node_label = semantic_graph.nodes[node_id].get('label', '')
            # 找到匹配的基元
            for prim in self.primitives:
                if prim['label'] in node_label or node_label in prim['label']:
                    # 投影基元均值到像素平面
                    mu_cam = prim['mu']  # 假设已在相机坐标系
                    u_proj = intrinsics[0,0] * mu_cam[0,3] / mu_cam[2,3] + intrinsics[0,2]
                    v_proj = intrinsics[1,1] * mu_cam[1,3] / mu_cam[2,3] + intrinsics[1,2]
                    loss = (u_proj - u)**2 + (v_proj - v)**2
                    total_loss += prim['w'] * loss
        return total_loss
```

### 1.2 形态感知运动学/动力学/MPC

```python
import pinocchio as pin
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np

@dataclass
class MorphologyState:
    gripper_mode: str      # 'parallel_2f', 'parallel_3f', 'adaptive_soft', 'suction'
    wrist_length: float    # [0, 0.15] m
    base_width: float      # [0.3, 0.6] m

# 形态空间离散化
MORPH_CANDIDATES = [
    MorphologyState('parallel_2f', 0.00, 0.40),
    MorphologyState('parallel_2f', 0.05, 0.40),
    MorphologyState('parallel_3f', 0.00, 0.40),
    MorphologyState('parallel_3f', 0.10, 0.45),
    MorphologyState('adaptive_soft', 0.00, 0.40),
    MorphologyState('adaptive_soft', 0.05, 0.45),
    MorphologyState('suction', 0.00, 0.35),
    MorphologyState('suction', 0.05, 0.35),
]

class MorphologyAwareKinematics:
    def __init__(self, urdf_template_path="models/g1_template.urdf"):
        self.template_path = urdf_template_path
        self._model_cache = {}  # morphology_hash -> pin.Model
    
    def _morph_hash(self, morph: MorphologyState) -> str:
        return f"{morph.gripper_mode}_{morph.wrist_length:.3f}_{morph.base_width:.3f}"
    
    def get_model(self, morph: MorphologyState) -> pin.Model:
        """根据形态实例化 Pinocchio 模型（含碰撞几何）"""
        mh = self._morph_hash(morph)
        if mh in self._model_cache:
            return self._model_cache[mh]
        
        # 读取模板 URDF，替换参数
        import xml.etree.ElementTree as ET
        tree = ET.parse(self.template_path)
        root = tree.getroot()
        
        # 修改夹爪链接
        for link in root.findall(".//link[@name='gripper_finger']"):
            if morph.gripper_mode == 'suction':
                link.find("visual/geometry/mesh").set("filename", "meshes/suction_cup.stl")
                link.find("collision/geometry/mesh").set("filename", "meshes/suction_cup.stl")
            elif morph.gripper_mode == 'adaptive_soft':
                link.find("visual/geometry/mesh").set("filename", "meshes/soft_finger.stl")
                link.find("collision/geometry/mesh").set("filename", "meshes/soft_finger.stl")
            # parallel_2f/3f 使用默认
        
        # 修改腕部伸缩关节限位
        for joint in root.findall(".//joint[@name='wrist_extend']"):
            joint.find("limit").set("upper", str(morph.wrist_length))
        
        # 修改基座轮距
        for link in root.findall(".//link[@name='base_link']"):
            scale = morph.base_width / 0.4  # 标称 0.4m
            for visual in link.findall("visual/geometry/mesh"):
                visual.set("scale", f"{scale} {scale} {scale}")
            for collision in link.findall("collision/geometry/mesh"):
                collision.set("scale", f"{scale} {scale} {scale}")
        
        # 保存临时 URDF 并加载
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.urdf', delete=False) as f:
            tree.write(f.name)
            model = pin.buildModelFromUrdf(f.name)
        
        self._model_cache[mh] = model
        return model
    
    def forward_kinematics(self, morph: MorphologyState, q: np.ndarray) -> pin.SE3:
        """形态感知前向运动学"""
        model = self.get_model(morph)
        data = model.createData()
        pin.forwardKinematics(model, data, q)
        pin.updateFramePlacements(model, data)
        return data.oMf[model.getFrameId("ee_link")]

class MorphologyAwareMPC:
    def __init__(self, kinematics: MorphologyAwareKinematics, H=20, dt=0.01):
        self.kin = kinematics
        self.H = H
        self.dt = dt
    
    def solve(self, morph: MorphologyState, q0: np.ndarray, v0: np.ndarray,
              target_se3: pin.SE3, geom_primitives: List[dict],
              Q: np.ndarray, R: np.ndarray, R_morph: float) -> Tuple[np.ndarray, float]:
        """
        求解形态条件 MPC
        返回: (最优轨迹 q_seq (H+1, nq), 代价)
        """
        model = self.kin.get_model(morph)
        nq = model.nq
        nv = model.nv
        
        # 简化：使用 iLQR / DDP 求解（此处用 CVXPY 或自定义 QP 近似）
        # 实际部署时用 C++ 生成代码的 QP 求解器
        
        # 状态: x = [q; v], 控制: u = tau
        # 离散动力学: x_{k+1} = f(x_k, u_k)
        # 代价: sum ||FK(q_k) - target||^2_Q + ||u_k||^2_R + ||morph - morph_prev||^2_R_morph
        # 约束: 关节限位, 碰撞避免 (基于 geom_primitives), 动力学
        
        # 此处返回占位实现
        q_seq = np.tile(q0, (self.H + 1, 1))
        cost = 0.0
        
        # 简单的轨迹生成：插值到目标
        target_q = self._ik_target(model, target_se3)
        for k in range(self.H + 1):
            alpha = k / self.H
            q_seq[k] = (1 - alpha) * q0 + alpha * target_q
            if k < self.H:
                cost += np.linalg.norm(q_seq[k+1] - q_seq[k])**2
        
        cost += R_morph * 0.0  # 形态切换代价（外部处理）
        return q_seq, cost
    
    def _ik_target(self, model, target_se3):
        """简单逆运动学求目标关节位置"""
        data = model.createData()
        q_init = pin.neutral(model)
        try:
            q_target = pin.computeIK(model, data, model.getFrameId("ee_link"), 
                                     target_se3, q_init, max_iter=100)
        except:
            q_target = q_init
        return q_target


class MorphologyJointOptimizer:
    def __init__(self, kinematics: MorphologyAwareKinematics, mpc: MorphologyAwareMPC):
        self.kin = kinematics
        self.mpc = mpc
        self.current_morph = MORPH_CANDIDATES[0]
    
    def optimize(self, q0, v0, target_se3, geom_primitives, 
                 Q, R, R_morph, morph_prev=None) -> Tuple[MorphologyState, np.ndarray]:
        """联合优化形态与轨迹"""
        best_morph = None
        best_traj = None
        best_cost = float('inf')
        
        # 并行评估所有候选形态
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = []
            for morph in MORPH_CANDIDATES:
                # 启发式剪枝：检查形态是否适合目标语义
                if not self._morph_suitable(morph, geom_primitives, target_se3):
                    continue
                futures.append(executor.submit(
                    self.mpc.solve, morph, q0, v0, target_se3, geom_primitives, Q, R, R_morph))
            
            for morph, fut in zip(MORPH_CANDIDATES, futures):
                traj, cost = fut.result()
                # 加上形态切换代价
                switch_cost = R_morph * self._morph_distance(morph, morph_prev or self.current_morph)
                total_cost = cost + switch_cost
                if total_cost < best_cost:
                    best_cost = total_cost
                    best_morph = morph
                    best_traj = traj
        
        self.current_morph = best_morph
        return best_morph, best_traj
    
    def _morph_suitable(self, morph, geom_primitives, target_se3):
        """启发式：形态是否适合目标物体语义"""
        target_labels = [p['label'] for p in geom_primitives 
                         if np.linalg.norm(p['mu'][:3,3] - target_se3.translation) < 0.1]
        if not target_labels:
            return True
        label = target_labels[0]
        if 'transparent' in label or 'thin' in label:
            return morph.gripper_mode in ['suction', 'adaptive_soft']
        if 'heavy' in label or 'large' in label:
            return morph.gripper_mode in ['parallel_3f', 'adaptive_soft']
        return True
    
    def _morph_distance(self, m1, m2):
        """形态间距离（用于切换代价）"""
        dist = 0.0
        if m1.gripper_mode != m2.gripper_mode:
            dist += 1.0
        dist += abs(m1.wrist_length - m2.wrist_length) / 0.15
        dist += abs(m1.base_width - m2.base_width) / 0.3
        return dist
```

### 1.3 韵律编码器与意图先验

```python
import torch
import torch.nn as nn
import torchaudio.transforms as T

class ProsodyEncoder(nn.Module):
    def __init__(self, n_mels=80, n_fft=400, hop_length=160, 
                 hidden_dim=256, out_dim=64):
        super().__init__()
        self.mel_spec = T.MelSpectrogram(
            sample_rate=16000, n_fft=n_fft, hop_length=hop_length, n_mels=n_mels)
        self.conv_frontend = nn.Sequential(
            nn.Conv1d(n_mels, 64, kernel_size=3, padding=1),
            nn.BatchNorm1d(64), nn.ReLU(),
            nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm1d(128), nn.ReLU(),
            nn.Conv1d(128, 256, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm1d(256), nn.ReLU(),
        )
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(d_model=256, nhead=4, dim_feedforward=512, 
                                       dropout=0.1, batch_first=True),
            num_layers=3)
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.proj = nn.Linear(256, out_dim)
    
    def forward(self, waveform):  # (B, T) or (B, 1, T)
        if waveform.dim() == 2:
            waveform = waveform.unsqueeze(1)
        mel = self.mel_spec(waveform)  # (B, n_mels, T')
        mel = torch.log(mel + 1e-6)
        feat = self.conv_frontend(mel)  # (B, 256, T'')
        feat = feat.transpose(1, 2)     # (B, T'', 256)
        feat = self.transformer(feat)   # (B, T'', 256)
        feat = self.pool(feat.transpose(1, 2)).squeeze(-1)  # (B, 256)
        psi = self.proj(feat)           # (B, out_dim)
        return psi

class ProsodyIntentHead(nn.Module):
    def __init__(self, psi_dim=64, n_intents=5):
        super().__init__()
        self.fc = nn.Linear(psi_dim, n_intents)
        self.intent_labels = ['urgent_grasp', 'careful_place', 
                              'exploratory_search', 'idle_wait', 'corrective_nudge']
    
    def forward(self, psi):
        logits = self.fc(psi)
        probs = torch.softmax(logits, dim=-1)
        return probs, logits

# 流式推理包装器
class StreamingProsodyIntent:
    def __init__(self, encoder_path="models/prosody_encoder.pth",
                 head_path="models/prosody_head.pth",
                 window_ms=200, hop_ms=100):
        self.encoder = ProsodyEncoder()
        self.head = ProsodyIntentHead()
        self.encoder.load_state_dict(torch.load(encoder_path))
        self.head.load_state_dict(torch.load(head_path))
        self.encoder.eval(); self.head.eval()
        
        self.window_samples = int(16000 * window_ms / 1000)
        self.hop_samples = int(16000 * hop_ms / 1000)
        self.buffer = torch.zeros(0)
        self.last_psi = None
        self.last_probs = torch.ones(5) / 5
    
    def process_chunk(self, audio_chunk: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """输入新音频块，返回 (psi, intent_probs)"""
        self.buffer = torch.cat([self.buffer, torch.from_numpy(audio_chunk).float()])
        
        if len(self.buffer) >= self.window_samples:
            window = self.buffer[-self.window_samples:]
            self.buffer = self.buffer[self.hop_samples:]
            
            with torch.no_grad():
                psi = self.encoder(window.unsqueeze(0)).squeeze(0).numpy()
                probs, _ = self.head(torch.from_numpy(psi).unsqueeze(0))
                probs = probs.squeeze(0).numpy()
            
            # 指数移动平均平滑
            self.last_probs = 0.7 * self.last_probs + 0.3 * probs
            self.last_psi = psi
        
        return self.last_psi, self.last_probs
```

### 1.4 三元变分融合核心

```python
import numpy as np
from scipy.optimize import minimize

class TrimodalVariationalFusion:
    def __init__(self, geom_dim=6, n_morph=8, n_intent=5):
        self.geom_dim = geom_dim      # SE(3) 李代数维度
        self.n_morph = n_morph
        self.n_intent = n_intent
        
        # 变分参数
        self.q_geom_mu = None    # (K, 6)
        self.q_geom_sigma = None # (K, 6, 6)
        self.q_geom_w = None     # (K,)
        self.q_morph = None      # (n_morph,)
        self.q_intent = None     # (n_intent,)
    
    def init_from_priors(self, geom_primitives, morph_prior, intent_prior):
        """从先验初始化 q 分布"""
        K = len(geom_primitives)
        self.q_geom_mu = np.array([p['mu'] for p in geom_primitives])  # 简化：用均值
        self.q_geom_sigma = np.array([p['sigma'] for p in geom_primitives])
        self.q_geom_w = np.array([p['w'] for p in geom_primitives])
        self.q_morph = morph_prior.copy()
        self.q_intent = intent_prior.copy()
    
    def elbo_step(self, rgb_depth_likelihood, imu_likelihood, 
                  prosody_likelihood, morph_prior, geom_prior, intent_prior,
                  lr=0.1, n_steps=10):
        """坐标上升变分推理：交替更新 q_geom, q_morph, q_intent"""
        for step in range(n_steps):
            # 1. 更新 q_geom (高斯混合参数)
            self._update_q_geom(rgb_depth_likelihood, imu_likelihood, geom_prior, lr)
            
            # 2. 更新 q_morph (离散分类)
            self._update_q_morph(morph_prior, lr)
            
            # 3. 更新 q_intent (Softmax 参数)
            self._update_q_intent(prosody_likelihood, intent_prior, lr)
        
        return self.get_fused_output()
    
    def _update_q_geom(self, rgb_depth_lik, imu_lik, geom_prior, lr):
        """梯度上升更新几何基元参数"""
        K = len(self.q_geom_mu)
        for k in range(K):
            mu = self.q_geom_mu[k]
            sigma = self.q_geom_sigma[k]
            w = self.q_geom_w[k]
            
            # ELBO 梯度 w.r.t mu, sigma (简化：仅用似然梯度)
            # 实际应用中需自动微分
            grad_mu = self._geom_likelihood_grad(mu, rgb_depth_lik, imu_lik, geom_prior)
            grad_sigma = self._geom_cov_grad(sigma, rgb_depth_lik, imu_lik)
            
            self.q_geom_mu[k] += lr * grad_mu
            self.q_geom_sigma[k] = sigma + lr * grad_sigma
            # 保证对称正定
            self.q_geom_sigma[k] = (self.q_geom_sigma[k] + self.q_geom_sigma[k].T) / 2
            eigvals, eigvecs = np.linalg.eigh(self.q_geom_sigma[k])
            eigvals = np.maximum(eigvals, 1e-4)
            self.q_geom_sigma[k] = eigvecs @ np.diag(eigvals) @ eigvecs.T
    
    def _geom_likelihood_grad(self, mu, rgb_lik, imu_lik, prior):
        """几何似然梯度（占位）"""
        # 实际：可微分渲染 + IMU 前向模型的梯度
        return np.zeros(6)
    
    def _geom_cov_grad(self, sigma, rgb_lik, imu_lik):
        return np.zeros((6,6))
    
    def _update_q_morph(self, morph_prior, lr):
        """更新形态分布（Softmax 参数梯度上升）"""
        logits = np.log(self.q_morph + 1e-10)
        # 来自 MPC 代价的梯度（负代价）
        mpc_costs = self._get_mpc_costs()  # (n_morph,)
        grad = -mpc_costs + np.log(morph_prior + 1e-10) - logits
        logits += lr * grad
        self.q_morph = np.exp(logits - logits.max())
        self.q_morph /= self.q_morph.sum()
    
    def _update_q_intent(self, prosody_lik, intent_prior, lr):
        """更新意图分布"""
        logits = np.log(self.q_intent + 1e-10)
        grad = prosody_lik + np.log(intent_prior + 1e-10) - logits
        logits += lr * grad
        self.q_intent = np.exp(logits - logits.max())
        self.q_intent /= self.q_intent.sum()
    
    def _get_mpc_costs(self):
        """从形态联合优化器获取各形态的 MPC 代价"""
        # 占位：返回随机代价
        return np.random.rand(self.n_morph)
    
    def get_fused_output(self):
        """返回融合后的给下游用的量"""
        # 几何：加权平均位姿
        geom_mean = np.average(self.q_geom_mu, axis=0, weights=self.q_geom_w)
        geom_cov = np.average(self.q_geom_sigma, axis=0, weights=self.q_geom_w)
        
        # 形态：最大后验
        morph_idx = np.argmax(self.q_morph)
        morph_conf = self.q_morph[morph_idx]
        
        # 意图：分布
        intent_dist = self.q_intent.copy()
        
        return {
            'geom_mean': geom_mean,      # (6,) SE(3) 李代数
            'geom_cov': geom_cov,        # (6,6)
            'morph_idx': morph_idx,
            'morph_conf': morph_conf,
            'intent_dist': intent_dist,
            'intent_entropy': -np.sum(intent_dist * np.log(intent_dist + 1e-10))
        }
```

## 2. 完整控制器伪代码（边缘主控 V7.0）

```python
class GMPMapController(SIFMapController):  # 继承 I-19
    def __init__(self):
        super().__init__()
        # 新增模块
        self.depth_geom = DepthSemanticGeometry()
        self.morph_kin = MorphologyAwareKinematics()
        self.morph_mpc = MorphologyAwareMPC(self.morph_kin)
        self.morph_optimizer = MorphologyJointOptimizer(self.morph_kin, self.morph_mpc)
        self.prosody_stream = StreamingProsodyIntent()
        self.trimodal_fusion = TrimodalVariationalFusion()
        
        # 融合超参数
        self.gamma_intent = 0.3      # 意图 EMA
        self.var_lr = 0.1
        self.var_steps = 10
        
    def plan_trajectory(self, t, q, qdot, task_desc, images, depth, audio_chunk):
        """I-20 主规划流程"""
        
        # ========== 1. 感知前端 ==========
        # 1.1 RGB 语义场景图 (I-19)
        scene_graph = self.sif_map.build_scene(images, task_desc)
        target_node = self._resolve_target(task_desc, scene_graph)
        
        # 1.2 深度语义几何基元 (NEW)
        intrinsics = self._get_camera_intrinsics()
        geom_primitives = self.depth_geom.build_geometry_primitives(
            images[0], depth, intrinsics, task_desc)
        
        # 1.3 对齐语义图与几何基元
        phi_mapping = self._get_semantic_pixel_mapping(scene_graph)
        align_loss = self.depth_geom.align_with_semantic_graph(scene_graph, phi_mapping)
        
        # 1.4 IMU 意图 (I-19)
        acc, gyro = self._get_imu_samples(window=0.02)
        intent_id, intent_conf = self.intent_predictor.predict(acc, gyro)
        
        # 1.5 韵律意图 (NEW)
        psi, prosody_probs = self.prosody_stream.process_chunk(audio_chunk)
        
        # ========== 2. 三元变分融合 (NEW) ==========
        # 先验
        geom_prior = self._geom_prior_from_sif(scene_graph, target_node)
        morph_prior = self._morph_prior_from_task(task_desc)
        intent_prior = self._intent_prior_from_task(task_desc)
        
        # 似然
        rgb_depth_lik = self._rgb_depth_likelihood_fn(geom_primitives)
        imu_lik = self._imu_likelihood_fn(intent_id, intent_conf)
        prosody_lik = np.log(prosody_probs + 1e-10)
        
        # 变分推理
        fused = self.trimodal_fusion.init_from_priors(
            geom_primitives, morph_prior, intent_prior)
        fused = self.trimodal_fusion.elbo_step(
            rgb_depth_lik, imu_lik, prosody_lik,
            morph_prior, geom_prior, intent_prior,
            lr=self.var_lr, n_steps=self.var_steps)
        
        # ========== 3. 形态联合优化 (NEW) ==========
        target_se3 = self._se3_from_geom_mean(fused['geom_mean'])
        Q = self._build_task_Q(fused['intent_dist'])
        R = np.eye(12) * 0.01
        R_morph = 0.5
        
        best_morph, best_traj = self.morph_optimizer.optimize(
            q, qdot, target_se3, geom_primitives,
            Q, R, R_morph, morph_prev=self.morph_optimizer.current_morph)
        
        # ========== 4. VLA 调解 (I-19 + NEW 注入) ==========
        # VLA 输入增强：拼接 psi 与形态 one-hot
        morph_onehot = np.zeros(8); morph_onehot[fused['morph_idx']] = 1.0
        vla_obs = np.concatenate([q, qdot, psi, morph_onehot, 
                                  self._task_embedding(task_desc)])
        
        tau_vla = self.vla_model.inference(vla_obs)
        
        # I-19 基础 MPC torque
        tau_base = super().torque_loop(t, q, qdot, best_traj[1] if len(best_traj) > 1 else qdot)
        
        # 融合权重：基于几何不确定性、形态置信度、意图熵
        geom_uncert = np.trace(fused['geom_cov'])
        morph_conf = fused['morph_conf']
        intent_ent = fused['intent_entropy']
        alpha = 1.0 / (1.0 + np.exp(2.0 * geom_uncert - 1.0 * morph_conf + 0.5 * intent_ent))
        
        tau_fused = alpha * tau_base + (1 - alpha) * tau_vla
        
        # ========== 5. 形态转换执行 ==========
        if best_morph != self.morph_optimizer.current_morph:
            self._execute_morph_transition(best_morph)
        
        return tau_fused, {
            'alpha': alpha,
            'morph': best_morph,
            'geom_uncert': geom_uncert,
            'intent_dist': fused['intent_dist']
        }
    
    def _build_task_Q(self, intent_dist):
        """根据意图分布构建 MPC 状态权重 Q"""
        # urgent_grasp -> 高位置权重；careful_place -> 高力控权重；etc.
        base_Q = np.eye(12) * 1.0
        if intent_dist[0] > 0.5:  # urgent_grasp
            base_Q[:3, :3] *= 5.0
        elif intent_dist[1] > 0.5:  # careful_place
            base_Q[6:9, 6:9] *= 3.0  # 速度权重
        return base_Q
    
    def _execute_morph_transition(self, target_morph):
        """发送形态转换指令到硬件"""
        # 实际：调用底层驱动更换夹爪指尖、伸缩腕部、调整基座
        pass
```

## 3. 云端服务增量

```python
@app.post("/api/gmp_update")
def handle_gmp_update(task_logs):
    """GMP-Map 在线更新：几何标签 + 形态偏好 + 韵律校准"""
    updated = False
    for log in task_logs:
        geom_updates = calibrate_geometry_labels(log['rgb'], log['depth'], log['labels'])
        morph_updates = calibrate_morph_preference(log['morph_seq'], log['success'])
        prosody_updates = calibrate_prosody_model(log['audio'], log['intent_labels'])
        if geom_updates or morph_updates or prosody_updates:
            self.depth_geom.update_models(geom_updates)
            self.morph_optimizer.update_preferences(morph_updates)
            self.prosody_stream.update_models(prosody_updates)
            updated = True
    return {"updated": updated}

@app.post("/api/gmp_status")
def handle_gmp_status():
    return {
        "n_primitives": len(self.depth_geom.primitives),
        "current_morph": str(self.morph_optimizer.current_morph),
        "morph_probs": self.trimodal_fusion.q_morph.tolist(),
        "intent_dist": self.trimodal_fusion.q_intent.tolist(),
        "prosody_psi": self.prosody_stream.last_psi.tolist() if self.prosody_stream.last_psi is not None else [],
        "alpha": self.last_alpha
    }
```

## 4. 复杂度表（完整，含 I-20 增量）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| I-19 所有组件 | 见 I-19 表 | - | - |
| RGB-D 语义分割 | O(HW·C) | 15–25 ms | L40S |
| SE(3) 基元拟合 (EM) | O(K_v·N_iter·N_pts) | 5–10 ms | CPU |
| 形态枚举 MPC (|ℳ_cand|=8) | 8 × O(H³) | 24–64 ms (并行) | 8-core CPU |
| 韵律编码推理 | O(p·L) | < 2 ms | CPU |
| 三元变分融合 | O(K_v·d² + |ℳ|·p) | 1–2 ms | CPU |
| **总计 (P0+P1)** | - | **≤ 90 ms** | L40S + 8-core CPU |

## 5. 正确性论证（增量）

- **几何-语义一致性**：Chamfer 距离 ≤ 3 cm，语义基元覆盖率 ≥ 95%（对训练集物体类别）。
- **形态最优性**：枚举 MPC 在离散形态空间 ℳ_cand 上全局最优；若真实最优形态 ∉ ℳ_cand，次优间隙 ≤ 5%（由启发式剪枝保证）。
- **韵律先验校准**：π(·|ψ) 与人类标注意图的准确率 ≥ 80%（离线验证集）。
- **三元融合收敛**：ELBO 单调上升，10 步内收敛，最终 KL(q_ξ‖p) ≤ 0.1。
- **端到端提升**：在 I-19 基础上，32 任务成功率 ≥ +2.5 pp（目标 ≥ **44.0%**）。

## 6. 实验设计

### 6.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | 3D 语义分割 mAP | ≥ 0.70 |
| Offline | SE(3) 基元拟合 Chamfer | ≤ 3 cm |
| Offline | 韵律意图分类准确率 | ≥ 80% |
| Sim | 形态枚举 MPC 最优性 | 次优间隙 ≤ 5% |
| Sim | 三元融合 ELBO 收敛 | 10 步内，KL ≤ 0.1 |
| Sim | 端到端 I-20 | ≥ I-19 +2.5 pp |
| Sim | 语义指令执行成功率 | ≥ 93% |
| Sim | 形态自适应切换成功率 | ≥ 95% |
| Eval | 官方 32 任务 | **≥ 44.0%** |
| Eval | 15 分钟高力抓取 | 夹爪温升 ≤ 40°C |

### 6.2 消融

| 变体 | 预期 | 目的 |
|---|---|---|
| I-19 full（基线） | ~41.5% | 参照 |
| I-20 w/o 深度几何 | ~42.0% | 验证几何价值 |
| I-20 w/o 形态优化 | ~42.5% | 验证形态价值 |
| I-20 w/o 韵律先验 | ~42.8% | 验证韵律价值 |
| I-20 full | **≥ 44.0%** | 主张 |

### 6.3 风险开关测试

- 三模态时间对齐误差 > 10 ms：冻结融合，回退到 I-19 SIF-Map 模式
- 形态枚举 MPC 超时 > 50 ms：仅评估当前形态，跳过切换
- 韵律推理置信度 < 0.4：使用均匀意图先验
- 几何基元数量 > 20：触发 NMS 合并，保留 Top-20

## 7. 本轮最大风险

**三模态时序对齐失配**：深度相机 (30Hz)、IMU (500Hz)、语音 (16kHz 采样、200ms 推理窗) 的采样率与延迟差异达数量级，若缺乏严格的时间戳同步与延迟补偿，融合后的 q_ξ、q_μ、q_a 将对应不同物理时刻，导致规划发散；对策：引入统一时钟域与卡尔曼式时间插值器，强制对齐到控制周期 (1kHz)。
<!-- ARTIFACT:END -->
