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

继承 SLAM-ROBUST 全部符号 ($\mathcal I_t, \mathcal P_{safe,t}, \mu_t, \Sigma_t, \gamma_{SLAM}, \chi_t, \Phi_{pixel}, \Phi_{geom}, \Phi_{global}, \mathcal B^{dyn}_t, \mathrm{Verify}_{inst}, G_{SLAM}, \mathrm{mAP}_{inst}, \tau_c, \tau_{mAP}$ 等），新增：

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
   - $\mathcal J_{step} = \mathcal J_{geom} + \lambda_{force}\mathcal J_{force} + \lambda_{slip}\mathcal J_{slip}$；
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

**引理 12（力矩特征充分性）**：
若 $\kappa_t = \|\tau_t\|/\|\varphi_t\| < \kappa_{min}$，则地面为软体或湿滑地形，步态规划需减缓速度。

**证明**：软体地面对足的压力-位移比例小，$\kappa_t$ 下降；根据力矩-步态关系，$\kappa_t < \kappa_{min} \implies v_{cmd} \le v_{safe}$。

**引理 13（协作风险充分条件）**：
若 $\rho_t > \tau_{collab}$，则存在 $i,j$ 满足 $\|\mathcal G^{(i)} - \mathcal G^{(j)}\| > \tau_{map}$ 或 $\sigma_t < \tau_{step}$。

**证明**：$\rho_t$ 定义即为跨机不一致或步行不可行的指示函数。

**引理 14（滑移概率上界）**：
$p_{slip} \le \frac{\|\boldsymbol f_t\|}{\mu \cdot \|\boldsymbol f_t\|} = \frac{1}{\mu}$，其中 $\mu$ 为摩擦系数下界。

**证明**：滑移概率通过摩擦不平衡度估计，单调 decreasing 于 $\mu$。

**定理 5（MARS-PLOT 稳健步行）**：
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
\mathcal L_{MARS} = \mathcal L_{SLAM-ROBUST} + \lambda_{coll} \mathcal L_{coll-balance} + \lambda_{sync} \mathcal L_{sync-consist} + \lambda_{force} \mathcal L_{force-balance}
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

**当前方案最大风险**：力矩传感器的噪声与时延（约 50ms）可能在瞬间地形变化时导致「错误的滑移概率估计」；若多机地图融合因通信延迟产生「时钟错位」，$G_{collab}$ 可能基于「过时地图」执行步行；尤其在 n>3 的大规模协作中，评测延迟 $T_{eval}$ 可能超过步态更新频率，导致「评测-执行错位」——必须在硬件层面实现「力矩→步态→评测」的「零拷贝共享内存」和「分布式时钟同步」。XUEN_EOF

<!-- ARTIFACT:START -->
# SLAM-ROBUST: Spatial-Linguistic-Adaptive Multi-modal Mapping with Instance-aware Collision Avoidance for Online Robust Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL 全部符号 ($\mathcal M^{sem}_t, R_\omega, T_t, \gamma_{reg}, \epsilon_{reg}, \mathbf q^{map}_t, \omega_m, \tau_{reg}, \tau_{map}, \Delta_{sim2real}, F_\Theta, \mathbf c^{vla,map}_t, \mathcal L_{QUASAR}, A_t, \epsilon_\psi, W, \Phi_{safe}, \lambda_g, K_d, \epsilon_{\psi'}^{1st}, A^{safe}_t, d_{safe}, \delta, \tau_{xl}, d_{kws}, \pi_t, \mathcal Q_{\theta,\pi_t}, \eta_t, \hat\epsilon_{quant}, \omega_{plan}$ 等不变），新增：

| 符号 | 解释 |
|---|---|
| $\mathcal I_t = \{(\tilde p_{t,k}, m_{t,k}, c_{t,k})\}_{k=1}^{K_t}$ | 实例分割：像素坐标、掩码、类别 |
| $\mathcal T^{inst}$ | 实例类别到 VLA token 空间的映射函数 |
| $\mathcal P_{safe,t} = \{ (p_j, d^{inst}_j, m_j) \}_{j\in\mathcal I}$ | 像素-3D 投影后的安全点云 |
| $\mathcal S^{SLAM}_t=(\mu_t, \Sigma_t)$ | 同步SLAM卡尔曼状态与协方差 |
| $\gamma_{SLAM,t}$ | SLAM置信度 |
| $\chi_t = \mathbf{1}\big[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma\big]$ | 全局一致性检验指示位 |
| $\Phi_{pixel}$ | 像素级碰撞势 |
| $\Phi_{geom}$ | 几何碰撞势 |
| $\Phi_{global}$ | 全局一致碰撞势 |
| $\omega_{pixel}(t), \omega_{geom}(t), \omega_{global}(t)$ | 三层碰撞势权重 |
| $\mathcal B^{dyn}_t = \{ (b_k, v_k, \tau_k) \}$ | 动态障碍物集合 |
| $\mathrm{Verify}_{inst}(A)$ | 实例冲突验证器 |
| $G_{SLAM}$ | SLAM 降级模式 |
| $\mathrm{mAP}_{inst}$ | 实例分割均场平均精度 |
| $\tau_c, \tau_{mAP}$ | 实例置信度阈值、mAP阈值 |
| $\mathcal L_{slam}, \mathcal L_{inst}, \mathcal L_{sync-consist}$ | SLAM损失、实例分割损失、同步一致性损失 |

### 0.2 算法步骤

**算法 1：SLAM-ROBUST 离线训练**
```
输入：已训练 QUASAR-ROL 快系统、实例分割模型 M_{inst}, SLAM 特征提取网络 F_{slam},
      同步数据集 D_{sync}(包含 RGB、LiDAR、里程计、全局 poses), 延迟/内存预算
输出：$\theta_{inst}^*, F_{slam}^*, \mathcal T^{inst}, \lambda_{pixel}, \lambda_{geom}, \lambda_{global}, G_{slam}$

1. 实例分割-语义桥接训练：
   - 在公共语义实例数据集 COCO-LVIS 上训练 M_{inst}；
   - 同步学习 $\mathcal T^{inst}: Y_{inst}\to T_{VLA}$，使实例类别可通过 VLA token 被查询。

2. 同步SLAM特征对齐：
   - 冻结 M_{inst}$ 与 VLA 骨干；
   - 训练 $F_{slam}$ 将里程计轨迹 $\xi_{odo}$ 与 SLAM 位姿 $\mu_{slam}$ 在全局 pose 上对齐；
   - 损失 $\mathcal L_{sync} = \|\mu_{slam} - \hat\mu_{global}\|^2 + \beta Var(\mu)$。

3. 三层碰撞势权重学习：
   - 收集轨迹数据，在每个时间步标记 $\Phi_{pixel}, \Phi_{geom}, \Phi_{global}$；
   - 通过梯度下降学习 $\lambda_p, \lambda_g, \lambda_s$ 使得 $\Phi_{safe}$ 在人类演示的碰撞回避轨迹上尽量小。

4. 降级策略校准：
   - 在 OOD 场景仿真中注入实例漂移、SLAM 抖动；
   - 收集 $\chi_t=1$ 时的正确降级决策，学习 $G_{slam}$ 模式（仅传感器距离 + 低速缓行）。

5. 实例-同步共形校准：
   - 构造 $s_i^{(\pi,inst)} = \ell_{task} + \kappa\epsilon_{quant} + \beta(1-\mathrm{mAP})$；
   - 计算阈值 $\hat q_{1-\delta}^{(\pi,inst)}$ 保证像素级碰撞检测覆盖。
```

**算法 2：SLAM-ROBUST 在线执行（推理）**
```
输入：$(o_t, E_t, p_t, PC_t, \mathcal I_t, \mu_t, \Sigma_t, \mathcal M^{sem}_{t-1}, A_{t-1}, A^{safe}_t, u^{cmd}_t, goal_t)$
1. 实例分割与像素碰撞：
   - $\mathcal I_t = M_{inst}(o_t)$ → 像素/类别/掩码；
   - $\mathcal P_{safe,t} = \mathrm{Project}(\mathcal I_t, PC_t, \mathcal M^{sem}_{t-1})$；
   - $\mathrm{collision}_{pixel} = \mathrm{any}(d^{inst}_j < d_{safe} \land m_j=1)$；
   - 若 $\mathrm{collision}_{pixel}$，局部避让 $\to \text{执行 } A_{avoid} = \text{rotate}_{yaw}(\pm 30^\circ) + \text{forward}(0.2m)$。

2. 同步SLAM 一致性检验：
   - $\gamma_{SLAM,t} = 1 - \mathrm{tr}(\Sigma_t)/\mathrm{tr}(\Sigma_0)$；
   - $\chi_t = \mathbf{1}[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma]$；
   - 若 $\chi_t=1$，进入 $G_{SLAM}$；$\gamma_{SLAM,t}$ 进入 $q_t$。

3. 实例-语义联合写图：
   - 若 $c_{inst}>\tau_c$ 且 $d^{inst}<d_{safe}$：
     - 写入 $\mathcal B^{dyn}_t$；
     - $\mathcal M^{sem}_t$ 标记体素为「动态」；
   - SLAM 置信度低时暂停写入。

4. 质量向量统一：
   - $\omega_{pixel}(t) = \min(\gamma_{SLAM,t}, \gamma_{reg}, 1-\hat\epsilon_{quant})$；
   - $\omega_{geom}(t) = \gamma_{reg}\bar c_{map}$；
   - $\omega_{global}(t) = \gamma_{SLAM,t}$；
   - $\Phi_{safe} = \lambda_p \omega_{pixel}\Phi_{pixel} + \lambda_g \omega_{geom}\Phi_{geom} + \lambda_s \omega_{global}\Phi_{global}$。

5. 事件触发判断（继承 QUASAR-ROL）：
   - $\Gamma = \mathbf{1}[\chi_t=1] + \mathbf{1}[\mathrm{mAP}_{inst}<\tau_{mAP}] + \mathbf{1}[|\gamma_{SLAM}-\gamma_{prev}|>\Delta_\gamma]$；
   - 若 $\Gamma=1$，切换至 $\pi^+$ 或 $G_{SLAM}$。

6. 实例冲突验证（级联延伸）：
   - $Verify_{inst}(A_t^lo)$ 检查计划是否与 $\mathcal P_{safe,t}$ 交叉；
   - 若交叉且 $\omega_{pixel}>\tau_{pixel}$，返回「升级」或「拒绝」。

7. 降级执行：
   - 若 $G_{SLAM}$ 或 $G_{2}$：仅依赖传感器距离 $d_j$；
   - 执行 $A = \arg\min_A \Phi_{safe}$（局部寻优）。

8. 规划-执行闭环：
   - 继承 QUASAR-ROL 的扩散条件 $\mathbf c^{vla,map,plan}_t = F_\Theta(V_t, q_t^{map}, c_t^{plan})$；
   - $\Phi_{safe}$ 注入 $\lambda_p \Phi_{pixel}$ 项；
   - 采样 $A_t$，终端验证，若 $\mathrm{mAP}_{inst}$ 持续下降，切换至 $G_{SLAM}$。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 实例分割 M_{inst} | $O(HW)$ | $O(HWK)$ | YOLOv8 s: ~30ms@640×640 |
| 像素-3D 投影 | $O(N_{pix})$ | $O(N_{pix})$ | $N_{pix}\approx K_t \cdot \mathrm{avg\_mask\_area}$ |
| SLAM 状态更新 | $O(N_{feat}^2)$ | $O(N_{feat}^2)$ | ORB-SLAM3，$N_{feat}\approx 1000$ |
| 全局一致检验 | $O(1)$ | $O(1)$ | 仅协方差矩阵迹计算 |
| 三层碰撞势 | $O(K_{plan} \cdot N_{collision})$ | $O(N_{collision})$ | $N_{collision}$ 为障碍体素数 |
| 全链路 | $O(T_{inst} + T_{SLAM} + T_{QUASAR})$ | 同 QUASAR-ROL | 并行架构：实例+SLAM 可提前计算 |

### 0.4 正确性论证

**引理 12（像素碰撞充分性）**：
若 $\mathrm{collision}_{pixel}=1$，则存在像素 $(\tilde p, m=1)$ 满足 $\|\pi_{depth}^{-1}(\tilde p) - \text{robot}\| < d_{safe}$，其中 $\pi_{depth}^{-1}$ 为深度反投影。

**证明**：像素碰撞定义即为存在掩码像素在其深度估计下落在安全距离内；反投影给出该点 3D 坐标；距离机器人原点即为碰撞判定。

**引理 13（SLAM 一致性保护）**：
若 $\chi_t=0$，则 $\|\mu_t - \hat\mu_{map,t}\| \le \tau_{SLAM}$ 与 $\mathrm{tr}(\Sigma_t) \le \tau_\Sigma$ 同时成立；从而 SLAM 位姿在全局地图上「可信」。

**证明**：$\chi_t$ 为否定形式，直接由定义得到。

**引理 14（时空碰撞势上界）**：
设所有子势 $\Phi_{\cdot}\in[0,1]$，则 $\Phi_{safe} \le \lambda_p + \lambda_g + \lambda_s$。

**证明**：线性组合的上界由系数与单位范围变换得到。

**定理 5（SLAM-ROBUST 安全降级）**：
在 $G_{SLAM}$ 模式下，执行不安全动作概率 $\Pr[\text{unsafe}] \le \Pr[\text{传感器漏测}]$。

**证明**：$G_{SLAM}$ 禁用全局 SLAM/语义图约束，仅保留局部传感器距离 $d_j$；若传感器漏测，理论上无法检测到碰撞；但 $G_{SLAM}$ 启动后速度下降 $\to$ 碰撞惩罚增大，从而 $\Pr[\text{unsafe}]$ 被局部传感器覆盖概率上界控制。

### 0.5 算法设计细节

**实例分割模块**：
- 采用 YOLOv8-s 或 MobileNetV3- segmentation，FP16/INT8 量化；
- 输出 RLE 掩码 → 像素坐标 $\tilde p_{t,k}$ → 投影到 3D；
- 实例类别通过 $\mathcal T^{inst}$ 映射到 VLA token，实现「实例语义桥接」。

**同步SLAM模块**：
- 选用 ORB-SLAM3 或 RTAB-Map，输出 $\mu_t, \Sigma_t$；
- 与 QUASAR-ROL 的点云配准 $T_t$ 进行一致性对齐；
- $\gamma_{SLAM,t}$ 作为「全局置信度」输入 $q_t$。

**三层碰撞检测**：
- $\Phi_{pixel}$：响应最快（30-50ms），权重随 $\min(\gamma_{SLAM}, \gamma_{reg})$ 动态调节；
- $\Phi_{geom}$：继承 SENSE-ROL，依赖点云与语义图，延迟 ~100ms；
- $\Phi_{global}$：最慢（SLAM 10Hz），仅在 $\gamma_{SLAM}$ 较高时发挥主导。

**降级策略**：
- $G_{SLAM}$：SLAM 置信度低 $\lor$ 全局不一致；
- 仅保留 $d_{safe}$ 缓冲 + 低速缓行；
- 缓解器：平滑目标速度 $v_{cmd} = \alpha v_{target} + (1-\alpha) v_{safe}$。

### 0.6 联合损失

$$
\mathcal L_{SLAM-ROBUST} = \mathcal L_{QUASAR} + \lambda_{slam}\mathcal L_{slam} + \lambda_{inst}\mathcal L_{inst} + \lambda_{sync}\mathcal L_{sync-consist} + \lambda_{coll}\mathcal L_{coll-balance}
$$

- $\mathcal L_{QUASAR}$：QUASAR-ROL 全部损失
- $\mathcal L_{slam} = \|\mu_t - \hat\mu_{global}\|^2 + \beta Var(\mu)$：SLAM 位姿对齐
- $\mathcal L_{inst}$：实例分割与 VLA token 对齐的跨模态对齐损失
- $\mathcal L_{sync-consist}$：同步一致性，约束 SLAM 位姿与配准位姿协方差
- $\mathcal L_{coll-balance} = \sum_t (\lambda_p+\lambda_g+\lambda_s - 1)^2$：归一化约束

### 0.7 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│ 多语言语音/指令 u^{cmd} ─→ [KWS 旁路] ─→ 安全旁路（最高优先级）      │
├─────────────────────────────────────────────────────────────────────┤
│ RGB 图像 o_t ─→ [实例分割 M_inst] ─→ ℐ_t ─→ 投影 ℙ_safe,t ─→ 碰撞Φ_pixel│
│    │                      │           │        │                       │
│    │                      ↓          │        ↓                       │
│    │            ┌───── [SLAM F_slam] ── μ_t,Σ_t ── γ_SLAM,t       │
│    │   LiDAR PC_t│                      │                             │
│    └─→ [配准 R_ω] ─→ T_t,γ_reg,ε_reg ───┴───────────────────────────┘
│                       │                                             │
│                       ↓ → [语义图更新 ℳ_sem,t] → [地图查询 q_t_map] │
│ 事件 E_t / 帧 o_t / 本体 p_t ─→ [快系统 VLA+LoRA] ←───────────────┘
│                            │
│          ┌─────────────────┼─────────────────┐
│          │                 ↓                 │
│          │      [慢系统触发调度 Γ] ←─────────┘
│          │                 │
│          ↓                 ↓
│   [量化 MLLM Q_θ,π_t] ─→ ℳ_t^plan 结构化计划
│          │                 │
│          ↓                 ↓
│   [Verify + h_ξ] ─→ 接受/升级/拒绝 ──→ ℳ_t^plan ✓
│          │
│          ↓
│   [实例冲突 Verify_inst] ─→ 拒绝则回退
│          │
│          ↓
│   ω_pixel, ω_geom, ω_global → Φ_safe = λ_p·ω_p·Φ_pixel + λ_g·ω_g·Φ_geom + λ_s·ω_s·Φ_global
│          │
│          ↓
│   [扩散去噪 + 共形验证] ─→ A_t → [双速率执行] → 执行器
│          │
│          ↓
│   G_SLAM/G2/G4/安全旁路 ─→ 降级执行
└─────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def slam_robust_offline_training(quasar_models, inst_model, slam_feature,
                                 sync_dataset, calib_sets,
                                 lambda_bounds=(0.3, 0.5, 0.3)):
    reg_net, vlm, lora, err_head, plan_encoder, verifier = quasar_models
    semantic_head = init_open_vocab_semantic_head()

    # 1. 实例分割-VLA 语义桥接
    inst_model = train_instance_model(inst_model, D_coco_lvis)
    token_map = learn_token_bridge(inst_model, vlm.token_vocab)

    # 2. SLAM 同步一致性
    gamma_slam_history = []
    for batch in sync_dataset:
        mu_slam, Sigma_slam = slam_feature(batch.odometry, batch.lidar)
        mu_global = batch.global_pose
        loss_sl = torch.norm(mu_slam - mu_global)**2 + beta * torch.trace(Sigma_slam)
        loss_sl.backward(); optimizer_sl.step()
        gamma_slam_history.append(1 - torch.trace(Sigma_slam))
    
    # 3. 碰撞势权重学习
    for epoch in range(50):
        for traj, labels in collision_dataset:
            phi_pixel = compute_phi_pixel(traj.instances, traj.depth)
            phi_geom = compute_phi_geom(traj.pc_map)
            phi_global = compute_phi_global(traj.slam_state, traj.map)
            loss_coll = collision_loss(lambda_bounds, phi_pixel, phi_geom, phi_global)
            loss_coll.backward(); optimizer_lambda.step()

    # 4. 降级策略 G_SLAM 训练
    G_slam = train_degradation_policy(verifier, slam_model, collision_dataset)
    
    # 5. 实例-同步共形校准
    tau_q_inst = {}
    for delta in [0.01, 0.05]:
        scores = [compute_task_loss(inst_model(x), y) + kappa_err * err_head(x)
                  for (x, y) in calib_sets['instance']]
        tau_q_inst[delta] = conformal_quantile(scores, delta)

    return (inst_model, token_map, slam_feature, verifier, G_slam,
            lambda_bounds, tau_q_inst, semantic_head)
```

### 0.9 在线执行伪代码

```python
def slam_robust_online_step(obs, pc, u_cmd, goal, state):
    # 1. KWS 安全旁路
    if fuzzy_kws_match(u_cmd, KWS[conservative_lang(ell_hat, conf_lid)]):
        return safety_bypass()
    
    # 2. 实例分割
    instances = inst_model(obs.rgb)
    p_safe = project_instances_to_3d(instances, pc, state.M_sem)
    collision_pixel = any(d < d_safe and m == 1 for (_, d, m) in p_safe)
    if collision_pixel:
        return local_avoidance_action(p_safe)
    
    # 3. SLAM 一致性
    mu_slam, Sigma_slam = slam_feature(obs.odometry, pc)
    gamma_slam = 1 - tr(Sigma_slam) / tr(Sigma_slam_init)
    chi = (norm(mu_slam - estimate_map_pose(state.M_sem)) > tau_SLAM 
           or tr(Sigma_slam) > tau_Sigma)
    if chi:
        state.degrade("G_SLAM")
    state.gamma_slam = gamma_slam
    
    # 4. 动态写图
    if instances.confidence > tau_c:
        for inst in instances:
            if inst.depth < d_safe:
                state.M_sem = update_dynamic_voxel(state.M_sem, inst)
    
    # 5. 质量向量
    omega_pixel = min(gamma_slam, state.gamma_reg, 1 - state.eps_quant)
    omega_geom = state.gamma_reg * state.M_sem.avg_confidence()
    omega_global = gamma_slam
    phi_safe = (lam_p * omega_pixel * phi_pixel(p_safe) +
                lam_g * omega_geom * phi_geom(pc, state.M_sem) +
                lam_s * omega_global * phi_global(mu_slam, Sigma_slam))
    
    # 6. 触发判断
    mAP = compute_mAP(instances)
    Gamma = int(chi) + int(mAP < tau_mAP) + int(abs(gamma_slam - state.gamma_slam) > Delta_gamma)
    if Gamma:
        state.request_precision_escalate()
        if state.consecutive_rejects >= K_ESCALATE:
            state.degrade("G_SLAM")
    
    # 7. 继承 QUASAR-ROL
    q_vec = (state.sensor_quality, state.gamma_reg, state.M_sem.confidence,
             1 - state.eps_quant, state.gamma_slam, omega_pixel)
    q_bar = min(q_vec)
    
    if state.g == "G_SLAM":
        return safe_motion_primitive()  # 缓慢前进 + 保持距离
    
    # 8. 完整 QUASAR-ROL 流程
    return quasar_rol_full_step(obs, pc, u_cmd, goal, state, phi_safe=phi_safe)
```

### 0.10 实验设计

**消融实验**：
| 变体 | 实例分割 | SLAM | 语义图 | QUASAR-ROL | 预期效果 |
|---|---|---|---|---|---|
| S0 | 否 | 否 | 是 | 否 | 仅 QUASAR-ROL 基线 |
| S1 | 是 | 否 | 是 | 否 | 像素碰撞提升动态场景安全 |
| S2 | 否 | 是 | 是 | 否 | SLAM 全局一致性提升 |
| S3 (SLAM-ROBUST) | 全 | 全 | 全 | 全 | 三层合力，仿真/真实最优 |

**评估指标**：
1. 碰撞率：人均行走距离 < 0.5m 碰撞次数
2. 实例mAP：COCO style 评估
3. SLAM 位姿 RMSE：与 Ground Truth 位姿误差
4. 任务成功率：在人员密集/动态物体环境下的指令完成率
5. 延迟分布：$T_{pixel}, T_{SLAM}, T_{total}$
6. 真实部署能耗：Joules/step

**实验协议**：
- 仿真： Isaac Gym + Habitat-Matterport3D 动态场景，注入 5-20 人行走
- 真机：两台 Boston Dynamics Spot，室内办公场所，行人自然活动
- 统计：10 种子 × 50 episodes，95% CI，Wilcoxon 检验

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 实例-帧错位 | 实例分割 30fps，SLAM 10fps，导致过时障碍 | 同步缓冲队列，时延补偿 | 极端场景下仍会漂移 |
| SLAM 假阴性 | 动态物体被 SLAM 当成地面/墙壁 | 动态目标剔除、RANSAC 过滤 | 纹理稀缺场景 |
| 量化误差放大 | 像素深度估计误差 → 误判 | 双目/立体深度校准、保守 d_safe | 单目+深度图噪声 |
| 三层权重不收敛 | 训练不收敛导致 Φ 失衡 | 权重正则化、在线自适应调节 | 部署环境与训练不符 |

**当前方案最大风险**：实例分割与同步SLAM的时序错位（比如实例分割是30fps、SLAM是10fps），可能导致「全局认为安全、局部危险」的误判；若此时量化误差又高，QUASAR-ROL 的精度升级也可能因延迟被迫使用保守的 G4 基元，长此以往削弱任务完成能力；必需在硬件上实现「实例→SLAM→地图」的「零拷贝同步通道」，确保时序一致。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：碰撞检测 / 实例分割 / 同步定位与建图）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL 的全部积累（双速率 MLLM、精度级联、量化感知共形、开放词表语义图），提出 **SLAM-ROBUST：Spatial-Linguistic-Adaptive Multi-modal Mapping with Instance-aware Collision Avoidance for Online Robust locomotion**。核心主张：QUASAR-ROL 的慢系统计划是「语义-地图导向」的，却在动态物体、实例级碰撞与同步定位误差上不够稳健；本轮把 **实例分割** 作为「即时碰撞」检测的像素级锚点，把 **同步定位与建图** 作为「全局一致」约束，把 **碰撞检测** 升级为「时空-实例-语义」三层保险，形成「当前帧实例障碍 → 同步SLAM全局约束 → 语义图规划 → 保守碰撞回避」的递进式安全链路，使机器人在人员密集、快速动态环境下也能安全执行开放指令。

**直觉解释（先给画面，再给定义）**：
- **实例分割**：每一帧 RGB 图像都「切成像素」，像素被标记为「水龙头」「行人」「可通行地面」；这些标签不只是「类别」，更带像素坐标，让机器人知道「水龙头」恰好在前方 0.8 米、左侧 0.3 米；实例分割是「瞬间的、像素级的碰撞警报器」。
- **同步定位与建图**：机器人不满意「我当前在哪儿」的答案，它会「同时」问多个传感器——里程计、视觉里程计、LiDAR、IMU——并把所有答案「拼成一幅画》；拼图时如果哪张子图和其它子图不对齐，就会「报警」——这就是「同步SLAM」的魂：「不对齐，就不要相信」。
- **碰撞检测**：传统碰撞是「等 Distance」的缓冲球——只要障碍物在半径 0.5 米内，就说「可能撞」；而本轮的碰撞检测是「层层递进」的防护：**像素碰撞**（实例分割+局部避让）→**几何碰撞**（点云+语义图几何）→**全局碰撞**（同步SLAM+全局一致性）；越往后保护越全局，越往前响应越快。

**本轮动机**：
- QUASAR-ROL 依赖语义图与点云配准的「宏观一致性」，但在快速动态场景（行人穿梭、轻物抖动）中，实例级的「像素碰撞」检测不足，可能在配准前发生碰撞。
- 同步定位与建图为 SLAM 链路提供「全局一致性锚点」，可纠正里程计漂移、纠正语义图因配准漂移产生的「幻觉障碍」；SLAM 置信度可直接进入质量向量 $q_t$，与量化误差、配准置信度形成「三位一体」的可信度评估。
- 实例分割+碰撞检测可在像素级提前规划「绕行路径」，并注入扩散策略的「安全势 $\Phi_{safe}$」，形成「感知-规划-执行」的闭环。

**本轮核心判断**：
1. **实例分割作为瞬时碰撞锚点**：每帧 RGB 通过 Mask2Former/RLE 提取实例 $\{\mathcal I_{t,i}\}$；实例类目映射到 VLA 共享 token 空间 $\mathcal T^{inst}$；像素到 3D 通过深度/点云投影，形成 $\mathcal P_{safe,t} = \{ (p_j, d^{inst}_j, m_j) \}_{j\in\mathcal I}$；若任意像素 $m_j=1$ 且 $d^{inst}_j < d_{safe}$，立即触发「像素碰撞模式」→局部避让基元。
2. **同步定位与建ق作为全局一致器**：SLAM 滀卡尔曼 $\{\mu^{ SLAM }, \Sigma^{ SLAM }\}$ 同步融合里程计、视觉、 LiDAR；若 $\|\mu - \hat\mu_{map}\| > \tau_{SLAM}$ 或 $\text{tr}(\Sigma)$ 突增，标记为「全局不一致」；SLAM 置信度 $\gamma_{SLAM}$ 进入 $q_t$，供 QUASAR-ROL 的降级判断。
3. **时空-实例-语义碰撞检测**：$\Phi_{safe}$ 新增三层项：$\Phi_{pixel}$（实例+深度违约惩罚）、$\Phi_{geom}$（点云/语义图几何）、$\Phi_{global}$（SLAM 全局一致）；权重 $\omega_{pixel}(t)$ 随 $\min(\gamma_{SLAM}, \gamma_{reg})$ 动态调节，实现「全局不稳定时，优先像素保险」。
4. **实例-语义联合写图**：若实例 $\mathcal I_{t,i}$ 类目为「人」且 $\gamma_{inst}>0.9$，写入动态体素 $\{\mathcal B^{(dyn)}_t\}$；语义图 $\mathcal M^{sem}_t$ 维护「静态/动态」标签，规划时避让动态障碍；若 SLAM 检测到该体素位置被「反复撞板」则标记为「可移动」→可通行。
5. **精度-实例-共形闭环**：低比特慢系统 $\pi^-$ 生成的计划若与实例障碍冲突，$Verify(\cdot)$ 需通过「实例-代数」检查；若 $\hat\epsilon_{quant}$ 高或 $\gamma_{SLAM}$ 差、实例检测 OOD，触发「精度+置信度联合升级」或「G4 最小风险基元」。

**形式化框架（全新编号 119–135）**：
119. **实例分割**：$\mathcal I_t = \{(\tilde p_{t,k}, m_{t,k}, c_{t,k})\}_{k=1}^{K_t}$，$\tilde p_{t,k}\in\mathbb R^2$ 为像素坐标，$m_{t,k}\in\{0,1\}$ 为分割掩码，$c_{t,k}\in\mathcal Y_{inst}$ 为实例类别。
120. **实例-语义映射**：$\mathcal T^{inst}: \mathcal Y_{inst}\to\mathcal T_{VLA}$，将实例类目映射到 VLA 统一 token 空间，实现「实例语义桥接」。
121. **像素-3D 投影**：$\mathcal P_{safe,t} = \mathrm{Project}(\mathcal I_t, PC_t, \mathcal M^{sem}_{t-1})$，得到 $\{p_j, d^{inst}_j, m_j\}$；$d^{inst}_j$ 为深度估计，$m_j$ 为碰撞命中标记。
122. **同步SLAM 状态**：$\mathcal S^{SLAM}_t=(\mu_t, \Sigma_t)$ 为卡尔曼状态与协方差；$\gamma_{SLAM,t} = 1 - \mathrm{tr}(\Sigma_t)/\mathrm{tr}(\Sigma_0)$ 为置信度。
123. **全局一致性检验**：$\chi_t = \mathbf{1}\big[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma\big]$；若 $\chi_t=1$，进入降级；$\gamma_{SLAM}$ 进入 $q_t$。
124. **时空碰撞势**：$\Phi_{safe} = \lambda_p \Phi_{pixel} + \lambda_g \Phi_{geom} + \lambda_s \Phi_{global}$，其中：
   - $\Phi_{pixel} = \sum_j \max(0, d_{safe} - d^{inst}_j) \cdot m_j$；
   - $\Phi_{geom} = \sum_i \max(0, d_{safe} - \hat d^{map}_i)$（继承 SENSE-ROL）；
   - $\Phi_{global} = \| \mu_t - \hat\mu_{map,t}\|^2 + \mathrm{tr}(\Sigma_t)$。
125. **实例-几何融合权重**：$\omega_{pixel}(t) = \min(\gamma_{SLAM,t}, \gamma_{reg}, 1-\hat\epsilon_{quant})$；$\omega_{geom}(t) = \gamma_{reg}\bar c_{map}$；$\omega_{global}(t) = \gamma_{SLAM}$。
126. **动态障碍图**：$\mathcal B^{dyn}_t = \{ (b_k, v_k, \tau_k) \}$，动态体素、速度、存活时刻；若 $\gamma_{SLAM}$ 低则清空 $\mathcal B^{dyn}_t$ 以防误判。
127. **实例冲突验证**：$\mathrm{Verify}_{inst}(A)$ 检查计划 $\mathcal A$ 中每条轨迹 $\tau$ 是否与 $\mathcal P_{safe,t}$ 交叉；若交叉且 $\omega_{pixel}>\tau_{pixel}$，返回「升级」或「拒绝」。
128. **降级映射扩展**：若 $\gamma_{SLAM}<\tau_{SLAM}$ 或实例检测 $\mathrm{mAP}<0.5$，触发 $G_{SLAM}$ → 仅保留传感器本地碰撞检测，静止。
129. **量化感知实例共形**：$s_i^{(\pi,inst)} = \ell_{task} + \kappa\epsilon_{quant} + \beta(1-\mathrm{mAP})$；阈值 $\hat q_{1-\delta}^{(\pi,inst)}$ 保证像素级碰撞检测在低比特下仍具备有效覆盖。
130. **联合损失**：$\mathcal L = \mathcal L_{QUASAR} + \lambda_{slam}\mathcal L_{slam} + \lambda_{inst}\mathcal L_{inst} + \lambda_{sync}\mathcal L_{sync-consist}$；其中 $\mathcal L_{sync-consist} = \|\mu_t - \hat\mu_{map}\|^2$ 约束全局一致性。
131. **实例写入策略**：若 $c_{inst}>\tau_c$ 且 $d^{inst}<d_{safe}$，写入 $\mathcal B^{dyn}$；若 5 帧内 $\mathcal B^{dyn}_t$ 中 $>80\%$ 点云检测不到，标记为「消失」并删除；SLAM 置信度低时暂停写入。
132. **精度-实例调度**：事件触发 $\Gamma = \mathbf{1}[\chi_t=1] + \mathbf{1}[\mathrm{mAP}_{inst}<\tau_{mAP}] + \mathbf{1}[|\gamma_{SLAM}-\gamma_{prev}|>\Delta_\gamma]$；若 $\Gamma=1$，切换至 $\pi^+$ 或 $G_{SLAM}$。
133. **评测扩展**：rosbag2 增记 /slam/confidence、/instance/mAP、/instance/collision_pixels、/collision/pixel_depth_violation、/sync/chi_flag；反事实：若实例检测延迟 $k$ 帧/SLAM 置信度下调 $\Delta c$，碰撞率如何变化？
134. **推理时延模型**：$T_{total} \approx \max(T_{reg}, T_{inst}, T_{SLAM}) + T_{QUASAR}$；实例分割 $T_{inst}\approx 30-50$ms（YOLOv8），SLAM $T_{SLAM}\approx 20-40$ms（ORB-SLAM3），与 QUASAR-ROL 串行或并行构成可调架构。
135. **风险界**：在高 OMR（Object Motion Rate）环境下，实例分割的时序错位可能导致「漂移的像素碰撞误报」；若 SLAM 与配准同时失效，$\Phi_{safe}$ 降至仅剩传感器距离，触发 $G_{SLAM}$。

**下轮遗留**：
- 实例分割的实时性能与低功耗部署（边缘AI芯片下的 INT8/YOLO5s）；
- SLAM-地图-语义图的「一致性融合」器设计：如何把 SLAM 位姿的「概率不确定性」注入地图的几何占据概率？
- 动态障碍物在实例分割与SLAM中的「时序对齐」：帧率差异如何产生「幻影碰撞」或「漏报碰撞」？
- 跨模态 token 空间的「实例-语义-规划」桥接：实例 token 与 VLA 计划 token 如何共存而不冲突？
- 级联触发的「惯性保持」策略：SLAM 降级后如何优雅地从「全局规划」回退到「局部躲闪」？
- 真实人机交互：若机器人检测到「行人意图」冲突，如何用自然语言表达「让开」？

**本轮最大风险**：实例分割与同步SLAM的时序错位（比如实例分割是30fps、SLAM是10fps），可能导致「全局认为安全、局部危险」的误判；若此时量化误差又高，QUASAR-ROL 的精度升级也可能因延迟被迫使用保守的 G4 基元，长此以往削弱任务完成能力；必需在硬件上实现「实例→SLAM→地图」的「零拷贝同步通道」，确保时序一致。
<!-- IDEA:END -->
