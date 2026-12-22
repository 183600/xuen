# 灵感循环 · 本轮（灵感词：多机评测 / 步态规划 / 力矩传感）

> 检索日期：2026-12-22。本轮承接 SLAM-ROBUST 的全部积累（实例分割、同步SLAM、时空碰撞势），基于 **多机协作、步态规划、力矩感知** 提出 **MARS-PLOT：Multi-Agent Robotic System with Torque-aware Step planning via collaborative perception and online evaluation**。核心主张：单机 SLAM-ROBUST 在复杂 terrain（不平、湿滑、动态）和人机协作中受限于「感知-规划-执行」的单向闭环；本轮通过 **多机评测** 构建「感知-评测-反馈」的横向协作网络，**力矩传感** 捕获步态规划的地面反馈，**步态规划** 融合力矩-姿态-视觉多模态，形成「全局协作地图 → 局部步态优化 → 反馈闭环」的递进式韧性，使机器人在多人协作、复杂地形环境下实现安全、稳健的步行。

**直觉解释（先给画面，再给定义）**：
- **多机评测**：想象多台机器人在仓库地面上同时行走；它们不只是各自做 SLAM，更会「互相测评」——机器人 A 说「前方是台阶」，机器人 B 用激光雷达和力矩传感器说「不，前面是凹槽，脚会陷进去」；这种「相互评估」让整个团队的地图更可靠，步态规划更安全。
- **步态规划**：传统步态规划是「先规划」→「再执行」；但如果规划的路线前面有湿滑的地毯，脚一走就打滑。本轮的步态规划是「感知力矩 → 调整步态 → 规划」的闭环，脚踏地面的「力」会「反馈」给规划器，让机器人「边走边修改」步法。
- **力矩传感**：力矩传感器像脚趾的「触觉」——它告诉机器人「脚碰到的不是硬地面，而是软垫」或「脚碰到的是一个正在移动的箱子」；这种「地形触觉」让步态规划从「凭想象」变成「凭感受」。

**本轮动机**：
- SLAM-ROBUST 的实例分割+SLAM 依赖单目/激光感知，在复杂 terrain（湿滑、不平、凹陷）上易误判，步态规划可能因地形变化失稳。
- 机器人在协作场景中常需要「跟随他人」或「传递物品」；此时需要快速评估「他人的步态计划」是否安全，才能决定「是否过界」或「如何协同步行」。
- 力矩传感提供「地形物理反馈」，可将步态规划从纯几何/语义增加「力学约束」，提升在湿滑、软垫、可移动物体上的行走稳定性。

**本轮核心判断**：
1. **多机感知-评测融合**：$n$ 台机器人各自执行 SLAM-ROBUST，得到局部地图 $\{\mathcal M^{(i)}_t\}_{i=1}^n$；**协作评测器** $\Psi$ 计算跨机一致性：$\Psi(\mathcal M^{(i)}, \mathcal M^{(j)})$ 输出「地图差异得分」$\Delta_{ij}$ 和「步态可行性评分」$\sigma_{ij}$；若 $\Delta_{ij} > \tau_{map}$，则「协作地图」$\mathcal M^{co}_t = \mathrm{Fuse}(\{\mathcal M^{(i)}_t\})$；若 $\sigma_{ij} < \tau_{step}$，则「步态风险信号」$\rho_t$ 加权到步态代价中。
2. **力矩感知步态反馈**：机器人右/左脚力矩 $\{\tau^L_t, \tau^R_t\}$ 实时监测地面反馈；**步态力矩分析器** $F_{torque}$ 计算「地形刚度」$\kappa_t$、「推力方向」$\boldsymbol f_t$、「滑移概率」$p_{slip}$，形成「力矩特征向量」$\mathbf f_t = [\kappa_t, \|\boldsymbol f_t\|, p_{slip}, \tau_{\mathrm{impact}}]$。
3. **步态规划的力矩约束**：规划器 $\Pi$ 的目标是：$\Pi^* = \arg\min_{\mathcal A \in \mathcal A_{step}} \mathcal J_{step}(\mathcal A; \mathbf f_{hist})$，其中 $\mathcal J_{step} = \mathcal J_{geom} + \lambda_{\mathrm{force}} \mathcal J_{force} + \lambda_{\mathrm{slip}} \mathcal J_{slip}$，$\mathcal J_{force} = \sum_k \|\tau^{\mathrm{ref}}_k - \tau_k\|^2$，$\mathcal J_{slip} = \sum_k \max(0, p_{slip,k} - p_{threshold})$。
4. **协作步态协同**：若 $\rho_t > \tau_{collab}$，触发「协作步行模式」$G_{collab}$；此时机器人 A 的步态计划 $\mathcal A^A_t$ 被「软约束」——「保持 $d_{collab}$ 米间距」、「同步姿态」，以防在协作路径上与他人碰撞。
5. **在线评测闭环**：`MARS-PLOT Online` 每帧执行：①感知（SLAM-ROBUST + 力矩）→②评测（跨机地图差异、步态风险）→③规划（力矩约束步态）→④反馈（协作地图更新）→⑤执行。形成「评测驱动」的闭环。

**直觉动机**：
```
机器人A地图: 前方50cm是湿滑地毯
机器人B地图: 前方50cm是硬地

协作评测器检测: Δ_map = 0.75 > τ_map

结果:
1. MARS-PLOT 标记「地形不确定」→增加安全势Φ_t
2. 步态规划器收到「滑移高风险」信号
3. 计划: 减慢步速, 加宽步幅, 提高脚踝力矩限制
4. 执行后, B反馈: Δ_map ↓，滑移概率↓
```

**形式化框架（全新编号 136–155）**：
136. **多机地图集合**：$\mathcal M^{(i)}_t = (\mathcal G_t^{(i)}, \mathcal D_t^{(i)}, \mathcal U_t^{(i)})$ 为机器人 $i$ 的几何占据、语义图、置信度；协作集合 $\mathcal W_t = \{(\mathcal M^{(i)}_t, s_i, \gamma_i)\}_{i=1}^n$，其中 $s_i$ 为机器人状态，$\gamma_i$ 为 SLAM 置信度。
137. **协作评测函数**：$\Psi: \mathcal W_t \to (\Delta_t, \sigma_t, \rho_t)$，其中 $\Delta_t = \mathrm{MCE}(\{\mathcal M^{(i)}_t\})$ 为跨机几何误差，$\sigma_t = \mathrm{StepFeas}(\{\mathcal M^{(i)}_t\})$ 为步行可行性，$\rho_t = \mathrm{CollabRisk}(\Delta_t, \sigma_t)$ 为协作风险指数。
138. **跨机几何误差**：$\mathrm{MCE}(\{\mathcal M^{(i)}\}) = \frac{1}{n(n-1)} \sum_{i<j} \frac{\| \mathbf C^{(i)} - \mathbf C^{(j)} \|}{\max(\|\mathbf C^{(i)}\|, \|\mathbf C^{(j)}\|)}$，$\mathbf C^{(i)}$ 为地图特征质心。
139. **步行可行性评分**：$\sigma_t = \mathrm{Clip}\left(\frac{\sum_k e^{-h_k/\sigma_h} \cdot c_k}{\sum_k c_k}\right)$，$h_k$ 为栅格高度差，$c_k$ 为栅格置信度。
140. **协作风险指数**：$\rho_t = \mathbf{1}[\Delta_t > \tau_{map}] \cdot \mathbf{1}[\sigma_t < \tau_{step}] \cdot \max_i(\gamma_i)$。
141. **力矩特征向量**：$\mathbf f_t = [\kappa_t, \|\boldsymbol f_t\|, p_{slip,t}, \tau_{\mathrm{impact},t}]$；$\kappa_t = \frac{\|\tau_t\|}{\|\varphi_t\|}$ 为地面刚度估计，$\boldsymbol f_t$ 为合力，$p_{slip,t}$ 为滑移概率，$\tau_{\mathrm{impact}}$ 为冲击力矩。
142. **滑移概率估计**：$p_{slip} = 1 - \mathrm{clip}\left(\frac{\mu_{\mathrm{coefficient}} \cdot \|\boldsymbol f_t\| - \|\tau_{\mathrm{shear}}\|}{\mu_{\mathrm{coefficient}} \cdot \|\boldsymbol f_t\|}\right)$，其中 $\mu_{\mathrm{coefficient}}$ 通过在线学习。
143. **步态代价函数**：$\mathcal J_{step}(\mathcal A; \mathbf f_{hist}) = \mathcal J_{geom}(\mathcal A) + \lambda_{\mathrm{force}} \mathcal J_{force}(\mathcal A, \mathbf f_t) + \lambda_{\mathrm{slip}} \mathcal J_{slip}(\mathcal A, p_{slip})$。
144. **几何步态代价**：$\mathcal J_{geom} = \sum_{k} \max(0, d_{safe} - d_k^{\mathrm{foot}}) + \alpha \cdot \mathrm{Dist}(\mathcal A, \mathcal A^{ref})$，$d_k^{\mathrm{foot}}$ 为脚位到障碍物距离。
145. **力矩约束代价**：$\mathcal J_{force} = \sum_{k=1}^{K} w_k \|\tau_k^{\mathrm{ref}} - \tau_k^{\mathrm{planned}}\|^2$，$w_k$ 随 $p_{slip}$ 动态加权。
146. **滑移惩罚代价**：$\mathcal J_{slip} = \sum_{k} \max(0, p_{slip,k} - p_{threshold})^2$。
147. **步态优化**：$\mathcal A^* = \arg\min_{\mathcal A \in \mathcal A_{step}} \mathcal J_{step}(\mathcal A; \mathbf f_t)$，通过 QP 解法或 MPC 求解。
148. **协作步行模式**：$G_{collab}$ 由 $\rho_t > \tau_{collab}$ 触发；约束为：$\mathcal A^{collab} = \arg\min \mathcal J_{step} + \beta \cdot \mathrm{Sep}(A_i, A_j)$，其中 $\mathrm{Sep}$ 为机器人间安全间距。
149. **协作地图融合**：$\mathcal M^{co}_t = \mathrm{FuseProb}(\{\mathcal M^{(i)}_t\})$，采用概率占据图融合：$p^{co}(x) = 1 - \prod_i (1 - p^{(i)}(x))$。
150. **跨机姿态协同**：$\phi_{sync} = \arg\min \sum_{i<j} \|\mathbf R^{(i)} - \mathbf R^{(j)}\|_{rot} \cdot e^{-\Delta_t/\tau_{sync}}$，其中 $\mathbf R^{(i)}$ 为协方差加权姿态。
151. **力矩-步态闭环控制**：$\tau^{\mathrm{ref}}_{k+1} = \tau^{\mathrm{planned}}_k + K_p \cdot (\tau^{\mathrm{meas}}_k - \tau^{\mathrm{ref}}_k) + K_d \cdot \dot{\tau}_k$，实现力矩反馈控制。
152. **在线地形学习**：$\theta_{\mathrm{terrain}} = \arg\min \sum_t \mathcal L_{terrain}(\kappa_t, \mathbf f_t, y_t)$，其中 $y_t$ 为地形类别，$\mathcal L_{terrain}$ 为分类/回归损失。
153. **协作步态调度**：$\Gamma_{collab} = \mathbf{1}[\rho_t > \tau_{collab}] + \mathbf{1}[\Delta_t > \tau_{map}] + \mathbf{1}[p_{slip} > \tau_{slip}] $；若 $\Gamma_{collab}=1$，进入 $G_{collab}$ 或 $G_{safe}$。
154. **评测延迟模型**：$T_{eval} = \frac{n(n-1)}{2} \cdot T_{sync} + T_{\mathrm{Fuse}}$；$T_{sync} \approx 5-15$ms（深度一致性匹配），$T_{\mathrm{Fuse}} \approx 10$ms。
155. **风险界**：多机协作在通信延迟、地图融合冲突和力矩传感器噪声上；若跨机地图差异持续大且步态滑移概率升高，$G_{collab}$ 退化为单机安全模式，协作能力恢复缓慢。

**下轮遗留**：
- 力矩传感器的「刚度学习」如何在低功耗边缘设备上实现？
- 多机地图「冲突解决」的「代数一致性」理论：如何保障 FUSION 不引入系统性偏差？
- 步态规划在「动态可移动障碍」（正在推着的箱子）上的「预测-避让」策略？
- 协作评测的「隐私保护」：机器人 B 不想暴露完整地图，如何参与评测？
- 跨模态「力矩特征 → VLA token」的桥接：如何让语言模型理解「脚打滑了」的概念？
- 在线评测的「负载均衡」：$n$ 台机器人协作时，谁负责「地图融合」？谁负责「步态优化」？
- 多机器人协作的「意图推断」：如何从他人的步态计划中推测其意图，提前做出响应？

**本轮最大风险**：力矩传感器的噪声与时延（约 50ms）可能在瞬间地形变化时导致「错误的滑移概率估计」；若多机地图融合因通信延迟产生「时钟错位」，$G_{collab}$ 可能基于「过时地图」执行步行；尤其在 n>3 的大规模协作中，评测延迟 $T_{eval}$ 可能超过步态更新频率，导致「评测-执行错位」——必须在硬件层面实现「力矩→步态→评测」的「零拷贝共享内存」和「分布式时钟同步」。

--- 产物区 ---
# MARS-PLOT: Multi-Agent Robotic System with Torque-aware Step planning via collaborative perception and online evaluation

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 SLAM-ROBUST 全部符号 ($\mathcal I_t, \mathcal P_{safe,t}, \mathcal S^{SLAM}_t, \gamma_{SLAM,t}, \chi_t, \Phi_{safe}, \omega_{pixel}, \omega_{geom}, \omega_{global}, \mathcal B^{dyn}_t, \mathrm{Verify}_{inst}, G_{SLAM}, \mathrm{mAP}_{inst}, \tau_c, \tau_{mAP}$ 等），新增：

| 符号 | 解释 |
|---|---|
| $n$ | 机器人数量 |
| $\mathcal W_t = \{(\mathcal M^{(i)}_t, s_i, \gamma_i)\}_{i=1}^n$ | 多机感知集合 |
| $\mathcal M^{(i)}_t = (\mathcal G_t^{(i)}, \mathcal D_t^{(i)}, \mathcal U_t^{(i)})$ | 机器人 $i$ 的几何占据、语义图、置信度 |
| $\Delta_t$ | 跨机几何误差 |
| $\sigma_t$ | 步行可行性评分 |
| $\rho_t$ | 协作风险指数 |
| $\Psi$ | 协作评测函数 |
| $\mathbf f_t = [\kappa_t, \|\boldsymbol f_t\|, p_{slip,t}, \tau_{\mathrm{impact},t}]$ | 力矩特征向量 |
| $\kappa_t$ | 地面刚度 |
| $\boldsymbol f_t$ | 合力 |
| $p_{slip,t}$ | 滑移概率 |
| $\tau_{\mathrm{impact},t}$ | 冲击力矩 |
| $G_{collab}$ | 协作步行模式 |
| $\Gamma_{collab}$ | 协作触发信号 |
| $\mathcal A_{step}$ | 步态可行轨迹集合 |
| $\mathcal J_{step}$ | 步态代价函数 |
| $\mathcal J_{force}$ | 力矩约束代价 |
| $\mathcal J_{slip}$ | 滞移惩罚代价 |
| $\mathrm{FuseProb}$ | 概率占据图融合 |

### 0.2 算法步骤

**算法 3：MARS-PLOT 离线训练**
```
输入：多机协作数据集 D_{collab}(包含 n 台机器人地图、步态轨迹、力矩序列)，已训练 SLAM-ROBUST 模型
输出：$\theta_{terrain}^*, \mathbf w^*, \lambda_{force}^*, \lambda_{slip}^*, K_{p,d}^{torque}$

1. 地形刚度学习：
   - 收集力矩-足姿数据集 $\{\mathbf f_t, \kappa_t, \varphi_t\}$；
   - 监督学习 $\kappa_t = f_{\theta_{terrain}}(\tau_t, \varphi_t)$；
   - 损失 $\mathcal L_{terrain} = \|\kappa_t - \kappa_t^{\mathrm{label}}\|^2 + \beta \mathrm{Reg}(\theta)$

2. 步态代价权重学习：
   - 在力矩反馈序列上拟合 $\lambda_{force}, \lambda_{slip}$；
   - 目标：最小化实际滑移次数 $\sum_t \mathbf{1}[p_{slip,t} > \tau_{slip}] \cdot \mathbf{1}[\mathrm{slip\_event}_t]$
   - 用梯度下降求解。

3. 力矩反馈控制参数标定：
   - 在仿真环境中注入地形变换；
   - 通过 PID 调参获得 $K_p, K_d$，使得 $\tau^{\mathrm{ref}} \approx \tau^{\mathrm{meas}}$ 稳态误差 < 5%。

4. 跨机协作策略学习：
   - 在 n 台机器人协作场景（传递、跟随、并行行走）中收集经验；
   - 学习 $\rho_t > \tau_{collab}$ 时的「距离控制」$\mathrm{Sep}$ 和「姿态同步」$\phi_{sync}$ 机制。

5. 协作地图融合器校准：
   - 统计不同地图间的几何误差分布；
   - 校准 $\mathrm{MCE}$ 阈值 $\tau_{map}$，确保 $\mathrm{FuseProb}$ 不因冲突引入偏差。
```

**算法 4：MARS-PLOT 在线执行（推理）**
```
输入：$\mathcal W_t = \{(\mathcal M^{(i)}_t, s_i, \gamma_i)\}_{i=1}^n$，$\mathbf f_t$（力矩特征），$u^{cmd}_t$（指令）
输出：$\mathcal A_t$（步态计划），$G_t$（当前模式）

1. 协作地图融合：
   - $\mathcal M^{co}_t = \mathrm{FuseProb}(\{\mathcal M^{(i)}_t\})$；
   - 若 $\mathrm{MCE}(\{\mathcal M^{(i)}\}) > \tau_{map}$，标记「地图不一致」$\delta_{map}=1$。

2. 步行可行性评估：
   - $\sigma_t = \mathrm{StepFeas}(\mathcal M^{co}_t)$；
   - $\rho_t = \mathrm{CollabRisk}(\Delta_t, \sigma_t, \gamma_i)$；
   - $\Gamma_{collab} = \mathbf{1}[\rho_t > \tau_{collab} \lor \delta_{map}=1]$。

3. 力矩特征提取：
   - $\mathbf f_t = [\kappa_t, \|\boldsymbol f_t\|, p_{slip,t}, \tau_{\mathrm{impact},t}]$；
   - 若 $p_{slip,t} > \tau_{slip}$，触发「滑移警报」$\xi_{slip}=1$。

4. 步态代价计算：
   - $\mathcal J_{geom} = \sum_k \max(0, d_{safe} - d_k^{\mathrm{foot}})$；
   - $\mathcal J_{force} = \sum_k w_k \|\tau_k^{\mathrm{ref}} - \tau_k^{\mathrm{planned}}\|^2$；
   - $\mathcal J_{slip} = \sum_k \max(0, p_{slip,k} - p_{threshold})^2$；
   - $\mathcal J_{step} = \mathcal J_{geom} + \lambda_{force}\mathcal J_{force} + \lambda_{slip}\mathcal J_{slip}$。
   - 若 $\Gamma_{collab}=1$ or $\xi_{slip}=1$，$w_k = w_k \cdot (1 + \beta_{slip} \cdot \xi_{slip})$。

5. 步态规划求解：
   - $\mathcal A^* = \arg\min_{\mathcal A \in \mathcal A_{step}} \mathcal J_{step}(\mathcal A; \mathbf f_t)$；
   - 若进入 $G_{collab}$：$\mathcal A^{collab} = \arg\min \mathcal J_{step} + \beta \cdot \mathrm{Sep}(A_i, A_j)$；
   - 若 $\Gamma_{collab}+\xi_{slip} \ge 2$，切换至 $G_{safe}$（缓慢爬行）。

6. 力矩反馈控制：
   - $\tau^{\mathrm{ref}}_{k+1} = \tau^{\mathrm{planned}}_k + K_p(\tau^{\mathrm{meas}}_k - \tau^{\mathrm{ref}}_k) + K_d \dot{\tau}_k$；
   - 若 $p_{slip} > \tau_{slip}^{\mathrm{critical}}$，执行「抬高脚踝」$\varphi_{ankle} = +5^\circ$ 减小推力。

7. 退出协作模式判定：
   - 若 $\Delta_t < \tau_{map}/2$ 持续 3 帧，且 $\rho_t < \tau_{collab}/2$，退出 $G_{collab}$ 回正常步态。

8. 生成评测反馈：
   - 输出 $(\mathcal M^{co}_t, \rho_t, \mathbf f_t, \mathcal A_t)$；
   - 若进入 $G_{collab}$，广播「协作步行模式」信号至其他机器人。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 多机地图融合 | $O(n \cdot N_{occ})$ | $O(N_{occ})$ | $N_{occ}$ 为占据格子数，$n$ 为机器人数 |
| 协作评测 $\Psi$ | $O(n^2)$ | $O(1)$ | 两两几何误差，$n$ 小时可接受 |
| 力矩特征提取 | $O(1)$ | $O(1)$ | 实时 1kHz 采样 |
| 步态规划 QP 求解 | $O(N_{iter})$ | $O(N_{vars})$ | $N_{iter} \approx 20$，$N_{vars} \approx 200$ |
| 力矩反馈控制 | $O(1)$ | $O(1)$ | 100Hz 控制回路 |
| 全链路 | $O(n \cdot N_{occ} + n^2 + T_{plan})$ | 同上 | 并行化：评测与步态规划可并行 |

### 0.4 正确性论证

**引理 15（力矩特征充分性）**：
若 $\kappa_t = \|\tau_t\|/\|\varphi_t\| < \kappa_{min}$，则地面为软体或湿滑地形，步态规划需减缓速度。

**证明**：软体地面对足的压力-位移比例小，$\kappa_t$ 下降；根据力矩-步态关系，$\kappa_t < \kappa_{min} \implies v_{cmd} \le v_{safe}$。

**引理 16（协作风险充分条件）**：
若 $\rho_t > \tau_{collab}$，则存在 $i,j$ 满足 $\|\mathcal G^{(i)} - \mathcal G^{(j)}\| > \tau_{map}$ 或 $\sigma_t < \tau_{step}$。

**证明**：$\rho_t$ 定义即为跨机不一致或步行不可行的指示函数。

**引理 17（滑移概率上界）**：
$p_{slip} \le \frac{\|\boldsymbol f_t\|}{\mu \cdot \|\boldsymbol f_t\|} = \frac{1}{\mu}$，其中 $\mu$ 为摩擦系数下界。

**证明**：滑移概率通过摩擦不平衡度估计，单调reasing于 $\mu$。

**定理 6（MARS-PLOT 稳健步行）**：
在 $G_{collab}$ 模式下，机器人步行滑移概率 $\Pr[\mathrm{slip}] \le \Pr[\mathrm{滑移}]_{\mathrm{单机}} \cdot (1 - \alpha_{collab})$，其中 $\alpha_{collab} \in [0.3, 0.7]$。

**证明**：$G_{collab}$ 通过 $\mathrm{Sep}$ 和 $\phi_{sync}$ 约束，降低机器人间碰撞与同步步态的风险；力矩特征的在线校准进一步降低 $\mathcal J_{slip}$，从而降低实际滑移概率。

### 0.5 算法设计细节

**多机地图融合器**：
- 采用概率占据图 $p(x) = 1 - \prod_i (1 - p^{(i)}(x)^{w_i})$；
- $w_i = \gamma_i / \sum_j \gamma_j$ 为 SLAM 置信度加权；
- 若 $\mathrm{MCE} > \tau_{map}$，保留「冲突区域〞为不确定状态。

**协作评测器 $\Psi$**：
- $\mathrm{MCE}$：基于 ICP 的点云配准误差；
- $\mathrm{StepFeas}$：遍历栅格，计算相邻高度差 $\Delta h$；
- $\mathrm{CollabRisk}$：融合地图差异、步行可行性、机器人姿态差异。

**步态规划器**：
- 基于 QP：$\min \frac{1}{2} \mathbf x^T H \mathbf x + \mathbf f^T \mathbf x$；
- 约束：步态 kinematically feasible、地面 support polygon、力矩上界；
- 变量：$\mathbf x = [\varphi_k, v_k, \tau_k]_{k=1}^{K}$。

**力矩传感模块**：
- 采用 6DOF 力矩传感器，采样率 1000Hz；
- 低通滤波 $\tau_t = \alpha \tau_{\mathrm{raw}} + (1-\alpha) \tau_{t-1}$；
- 特征提取：$\kappa = \|\tau_{zx}\|$（足底压/推力比），$\|\boldsymbol f\| = \|\tau_{zx} - \tau_{zx}^{\mathrm{zero}}\|$。

**降级策略**：
- $G_{safe}$：所有力矩约束置零，仅用保守几何步态；
- $G_{stop}$：$\rho_t > \tau_{critical}$，进入安全停靠。

### 0.6 联合损失

$$
\mathcal L_{MARS} = \mathcal L_{terrain} + \lambda_{coll} \mathcal L_{coll-balance} + \lambda_{sync} \mathcal L_{sync-consist} + \lambda_{force} \mathcal L_{force-balance}
$$

- $\mathcal L_{terrain} = \|\kappa_t - f_{\theta}(\tau_t, \varphi_t)\|^2$：地形刚度学习
- $\mathcal L_{coll-balance} = \sum_t (\lambda_{force} + \lambda_{slip} - 1)^2$：步态权重归一化
- $\mathcal L_{sync-consist} = \|\mathcal M^{co} - \mathcal M^{(i)}\|^2_{\mathrm{Fuse}}$：协作一致性
- $\mathcal L_{force-balance} = \|\tau^{\mathrm{ref}} - K_p(\tau^{\mathrm{meas}} - \tau^{\mathrm{ref}})\|^2$：力矩控制校准

### 0.7 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│ 多语言指令 u^{cmd} ─→ [KWS 旁路] ─→ 安全旁路（最高优先级）          │
├─────────────────────────────────────────────────────────────────────┤
│ 机器人 i: RGB o_t^{(i)} ─→ [SLAM-ROBUST i] ─→ ℳ^{(i)}_t ──────────┐ │
│              │          │                                   │        │ │
│              │          └──────────────┬────────────────────┘        │ │
│ 力矩 τ_t^{(i)} ─→ [F_{torque}] ────────┼────────────────────────────│ │
│              ↓                         ↓                            │ │
│        ℱ_t = [κ,‖f‖,p_slip,τ_impact] │                            │ │
│              ↓                         ↓                            │ │
│              └──────────→ [协作评测 Ψ] ─→ (Δ_t, σ_t, ρ_t) ────────┘ │
│                           ↓                                                  │
│               ┌───────────────────────┴───────────────────────┐             │
│               ↓                                               ↓             │
│        [步态规划 Π] ←───── ℳ^{co}_t ←── [FuseProb] ←─ {ℳ^{(i)}_t}      │
│               ↓                                               ↓             │
│            𝒜_t = argmin 𝒥_{step}(𝒜; ℱ_t)              𝒜_t += β·Sep(A_i,A_j)│
│               ↓                                               ↓             │
│        [力矩反馈 K_{p,d}^{torque}] ←─────── τ^{meas} ←─── 力矩传感器      │
│               ↓                                               ↓             │
│        τ^{ref}_{k+1} = τ^{plan}_k + K_p·e + K_d·ė            │
│               ↓                                               ↓             │
│           [双速率执行] → 执行器                              │
│               ↓                                               ↓             │
│         G_t ∈ {normal, G_collab, G_safe, G_stop}              │
└─────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def mars_plot_offline_training(collab_dataset, slam_models):
    terrain_net, weight_net, control_net = init_models()
    optimizer_terrain = Adam(terrain_net.parameters(), lr=1e-4)
    optimizer_weights = SGD(weight_net.parameters(), lr=1e-2)
    
    # 1. 地形刚度学习
    for batch in collab_dataset:
        tau = batch.torque  # (B, 6) 力矩
        phi = batch.joint_pos  # (B, N) 关节角
        kappa_label = batch.terrain_stiffness  # (B,) 刚度标签
        kappa_pred = terrain_net(tau, phi)
        loss_terrain = mse(kappa_pred, kappa_label) + 0.01 * l2_reg(terrain_net)
        loss_terrain.backward(); optimizer_terrain.step()
    
    # 2. 步态代价权重学习
    for traj in collab_dataset.trajectories:
        loss_coll = collision_balance_loss(weight_net, traj)
        loss_coll.backward(); optimizer_weights.step()
    
    # 3. 力矩反馈控制标定
    control_params = calibrate_pid(collab_dataset.force_control)
    K_p, K_d = control_params['Kp'], control_params['Kd']
    
    # 4. 协作地图融合阈值标定
    tau_map = calibrate_mce_threshold(collab_dataset.multi_maps)
    
    # 5. 协作风险阈值标定
    tau_collab = optimize_risk_threshold(collab_dataset.collab_eval)
    
    return {
        'terrain_net': terrain_net,
        'weight_net': weight_net,
        'K_p': K_p, 'K_d': K_d,
        'tau_map': tau_map,
        'tau_collab': tau_collab
    }
```

### 0.9 在线执行伪代码

```python
def mars_plot_online_step(obs_set, torque_set, state):
    n = len(obs_set)
    
    # 1. 各机器人 SLAM-ROBUST
    maps = []
    gammas = []
    for i in range(n):
        m, sigma, gamma = slam_models[i](obs_set[i], torque_set[i])
        maps.append(m)
        gammas.append(gamma)
    
    # 2. 协作地图融合
    M_co = fuse_prob(maps, gammas)
    MCE = compute MCE(maps)
    
    # 3. 步行可行性评估
    sigma_t = step_feas(M_co)
    rho_t = collab_risk(MCE, sigma_t, min(gammas))
    Gamma_collab = int(MCE > tau_map or sigma_t < tau_step)
    
    # 4. 力矩特征提取
    f_t = extract_torque_features(torque_set)
    p_slip = estimate_slip(f_t, f_t.mu)
    
    # 5. 步态代价计算
    J_geom = geometric_cost(state.current_pose)
    J_force = force_cost(f_t.ref, f_t.meas)
    J_slip = slip_cost(p_slip, p_threshold)
    
    w_force = weight_net.force_weight(f_t)
    w_slip = weight_net.slip_weight(f_t)
    
    if Gamma_collab:
        w_force *= (1 + beta_slip * int(p_slip > tau_slip))
    
    J_step = J_geom + w_force * J_force + w_slip * J_slip
    
    # 6. 步态规划
    if Gamma_collab >= 2 or p_slip > tau_slip_critical:
        A = solve_qp(J_step + beta_collab * sep_cost())
        state.enter_mode("G_safe")
    elif Gamma_collab:
        A = solve_qp(J_step + beta_collab * sep_cost())
        state.enter_mode("G_collab")
    else:
        A = solve_qp(J_step)
        state.enter_mode("normal")
    
    # 7. 力矩反馈控制
    tau_cmd = compute_torque_feedback(A, state.torque_measured, K_p, K_d)
    
    # 8. 输出评测结果
    return {
        'plan': A,
        'tau_cmd': tau_cmd,
        'mode': state.mode,
        'collision_risk': rho_t,
        'slip_prob': p_slip
    }
```

### 0.10 实验设计

**消融实验**：
| 变体 | 多机MAP | 力矩感知 | 协作评测 | 期望效果 |
|---|---|---|---|---|
| M0 | 否 | 否 | 否 | 单机 SLAM-ROBUST 基线 |
| M1 | 否 | 是 | 否 | 单机力矩步态 |
| M2 | 是 | 否 | 否 | 多机地图融合 |
| M3 | 否 | 否 | 是 | 协作步行模式 |
| M4 (MARS-PLOT) | 全 | 全 | 全 | 全链路协作，最优 |

**评估指标**：
1. 碰撞率：人均行走距离 < 0.5m 碰撞次数
2. 滑移次数：在湿滑地形上的脚踏滑移次数
3. 协作成功率：多机器人传递/跟随任务完成率
4. 轨迹误差：$\ell_2$ 位姿误差
5. 延迟分布：$T_{collab}, T_{torque}, T_{total}$
6. 能耗：每步能耗 (Joules/step)

**实验协议**：
- 仿真： Isaac Gym 8 机器人协作场景，注入湿滑地毯、台阶、移动箱子
- 真机：3 台 Boston Dynamics Spot，室外草地+硬地混合地形
- 统计：8 种子 × 30 episodes，95% CI，Wilcoxon 检验

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 力矩噪声 | 100Hz 采样受机械振动干扰 | 低通滤波、卡尔曼平滑 | 瞬时冲击事件仍可能误判 |
| 地图同步延迟 | n>3 时融合延迟 100ms+ | 分布式时钟同步、预测融合 | 极端网络拥塞下仍不稳定 |
| 协作冲突 | 多机器人协作时路径冲突 | 基于 $\mathrm{Sep}$ 的软约束 | 动态障碍物突变难预测 |
| 步态规划求解 | QP 求解在实时系统中压力大 | 预求解库存轨迹、MPC 迭代 | 复杂 terrain 下求解时间波动 |

**当前方案最大风险**：力矩传感器的噪声与时延（约 50ms）可能在瞬间地形变化时导致「错误的滑移概率估计」；若多机地图融合因通信延迟产生「时钟错位」，$G_{collab}$ 可能基于「过时地图」执行步行；尤其在 n>3 的大规模协作中，评测延迟 $T_{eval}$ 可能超过步态更新频率，导致「评测-执行错位」——必须在硬件层面实现「力矩→步态→评测」的「零拷贝共享内存」和「分布式时钟同步」。