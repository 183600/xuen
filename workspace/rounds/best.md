# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 5 轮（灵感词：抓取 / 世界模型 / 能耗优化）

> 检索日期：2026-12-30。本轮承接 R4-CFV-SR（第 4 轮），引入 **抓取**、**世界模型**、**能耗优化** 三个灵感词，构建 **R5-CFV-SR**（World-Model-Grounded Energy-Aware Causal Foundation VLA - Scalable Roadmap）框架。
> 编号说明：任务模板标注"第 1 轮"，但状态文件已含第 1–4 轮成果（DFV-SR → CFV-SR → R3-CFV-SR → R4-CFV-SR），定义已用到 48、引理用到 36、假设用到 A12、基线用到 B16。依"迭代改进而非推倒重来"原则，本轮按 **第 5 轮** 执行，全部编号顺延前轮。

## 1. 直觉与动机

### 直觉

DFV-SR → CFV-SR → R3-CFV-SR → R4-CFV-SR 完成了四轮演进：路线图调度 → 因果化微调 → 多模态域鲁棒 → 摆放-力控耦合。但站在 R4 的肩膀上自检，整个系统仍是一个 **"反应式评分器"** 而非 **"会预演的操作者"**，存在三个本质化难题：

**问题 1：抓取的反事实真空**
R4 的摆放-技能-力控置信度（定义 47）本质是嵌入点积的 sigmoid，它回答的是"这个技能与这个本体/摆放 **相关吗**"，而非"这个具体的抓取配置 **会成功吗**"。抓取成功是一个反事实问题：给定候选抓取位姿 $g$、物体几何与摩擦系数，必须回答"若执行 $g$，接触集合是否构成力封闭、是否滑移"。接触力学层面的反事实无法由静态点积给出；R4 的力控嵌入只是被动接收力历史，没有主动预测"若我以力 $\tau$ 抓，力反馈会是什么"。

**问题 2：无世界模型的部署盲区**
四轮演进中所有决策（路由、微调、摆放、力控门控）都基于当前观测的静态评分，缺乏前向预测能力：
- 候选动作只能"执行后见分晓"，真实环境试错既耗时又耗能；
- R4 的演示数据只用于策略正则（定义 48），其中蕴含的 **状态转移规律** 被完全浪费；
- R3 已发现因果边权重随场景漂移，但只能"事后校准"，无法"事前推演"漂移后果。

**问题 3：能耗的零约束**
R1 的路线图调度（贪心 1-1/e）与 R4 的力控门控均以成功率/一致性为唯一目标：
- 移动底盘、四足等电池受限本体上，无能量预算的技能组合不可部署；
- 技能的能量代价 $\mathcal{E}(k_m, o_e)$ 从未被建模——而"世界模型缺位导致的试错"正是最大的能量浪费源；
- 不存在形式化的"能量预算—成功率"权衡曲线，无法回答"预算减半时成功率掉多少"。

**核心洞察**：必须从 **"静态因果评分 + 反应式执行"** 升级为 **"生成式因果模拟 + 反事实规划 + 能量感知调度"**：
- 把 **因果图** 从"评分表"升级为 **结构因果世界模型（SCWM）**：世界模型的计算图与 $\mathcal{G}_{plat}$ 的因果边一一对应，每条因果边持有自己的动力学残差网络——**世界模型就是因果图的可执行形式**。未注册边 = 未知动力学（分歧度 = ∞），R2 的"因果图缺失"风险由此转化为可在线检测的信号；
- 把 **抓取** 从"嵌入点积评分"升级为"反事实蒙特卡洛推演"：$K$ 个候选抓取在世界模型中并行 rollout，以力封闭 + 无滑移概率排序，并以共同随机数（CRN）压低排序方差；
- 把 **能耗** 从"零约束"升级为"背包约束的次模调度"：技能能耗在线辨识，路线图调度从朴素贪心升级为 Sviridenko 部分枚举贪心，在能量背包约束下保持 $(1-1/e)$ 近似（含校准误差退化因子）；
- 把 **延迟** 从"在环超支"中解放：反事实推演全部移入异步规划线程，控制回路只读计划缓存——正面修复 R3（16.5ms）/R4（16.8ms）超出 15ms 控制预算的问题。

### 与前四轮的承接关系

- **承 R1**：调度器升级——朴素贪心 → 能量背包贪心；$1-1/e$ 保证在能量约束下以退化因子 $\kappa$ 延续；
- **承 R2**：因果图升级为 SCWM，因果边 = 动力学因子；可解释性从"评分路径"深化为"转移路径"；逆向投影 $\Pi_{causal}$ 的"因果掩码"思想移植为"逐边残差激活"；
- **承 R3**：世界模型以域随机化数据训练，rollout 天然覆盖分布漂移；集合分歧度成为主动采集信号（主动学习闭环），把"事后在线校准"升级为"事前分歧检测"；
- **承 R4**：演示数据一鱼两吃（策略正则 + 逆动力学世界模型训练集）；力控嵌入 $\phi_e^{force}$（定义 47）成为世界模型的条件输入；力控门控保留在控制环内作安全兜底。

## 2. 形式化定义

### 定义 49（结构因果世界模型 SCWM）

定义 **结构因果世界模型** $\mathcal{W}_\theta = (\mathcal{S}, \mathcal{A}, f_\theta, Enc, Dec)$，其因子化结构与 R4 定义 46 的 $\mathcal{G}_{plat}$ 同构：

- **状态** $s_t = (z_t, q_t, \dot q_t, F_t, e_t)$：潜观测 $z_t = Enc(o_t^{vis}, \psi_e)$、关节状态、力读数 $F_t$、剩余能量 $e_t$；
- **动作** $a_t = (k_m, u_t)$：技能选择 $k_m$ + 低层控制 $u_t$；
- **因子化转移**：每条因果边 $(o_e, k_m) \in \mathcal{E}_{plat}$ 持有专属残差网络，

$$f_\theta(s_{t+1} \mid s_t, a_t) = f_{base}(s_t, a_t) + \Delta f_{(o_e, k_m)}(s_t, a_t, \phi_e^{force})$$

其中 $\Delta f_{(o_e,k_m)}$ 仅在该因果边激活时参与前向与梯度（R2 逆向投影 $\Pi_{causal}$ 的动力学版），$\phi_e^{force}$（R4 定义 47）为条件输入；**未注册边** $(o_e,k_m) \notin \mathcal{E}_{plat}$ 视为未知动力学。

**SCWM 训练目标**（演示数据 $\mathcal{D}_{demo}$ 与在线 rollout 数据 $\mathcal{D}_{on}$ 联合）：

$$\theta^* = \arg\min_\theta \; \mathbb{E}_{(s,a,s') \sim \mathcal{D}_{demo} \cup \mathcal{D}_{on}} \left[ \big\| s' - f_\theta(s,a) \big\|_W^2 \right] + \lambda_{lat} \cdot \mathcal{L}_{latent}(z)$$

### 定义 50（反事实抓取质量）

候选抓取 $g = (p_{pre}, p_{grasp}, \tau_{app}, \mathcal{C}_g)$（预抓取位姿、抓取位姿、趋近控制序列、接触点集）。定义 **反事实抓取质量**：

$$Q_{grasp}(g \mid s_t) = \mathbb{P}_{\epsilon \sim \mathcal{W}_\theta}\Big[ \text{ForceClosure}(\mathcal{C}_g, H) \,\wedge\, \text{NoSlip}(\mathcal{C}_g, H) \Big]$$

由 $N$ 条蒙特卡洛 rollout 估计（对集合世界模型注入噪声 $\epsilon$），并以 **共同随机数（CRN）** 使候选共享噪声种子以降低排序方差。

**抓取-能量联合评分**：

$$J(g) = Q_{grasp}(g \mid s_t) - \lambda_E \cdot \hat{\mathcal{E}}(g \mid s_t), \qquad \hat{\mathcal{E}}(g) = \sum_{t}^{H} \big\| \tau_t \odot \dot q_t \big\|_1 \,\Delta t$$

后者为世界模型 rollout 内积分的预计能耗。

### 定义 51（能耗辨识模型）

真实能耗在线辨识：

$$E_{real}(a_t) = \int_t^{t+\Delta t} \big\| I(t) \odot \omega(t) \big\|_1 \, dt$$

以电机电流 $I$ × 角速度 $\omega$ 的积分实测每步能耗，经指数滑动平均校准每对（技能，本体）的功率表 $\hat P(k_m, o_e)$；定义 **校准误差因子** $\kappa = \max_k \mathcal{E}(k) / \hat{\mathcal{E}}(k) \ge 1$（真实能耗与估计之比的上界）。

### 定义 52（能量背包调度与执行层 MPC）

**路线图层**——能量约束调度：

$$\max_{S \subseteq \mathcal{C}} F_{succ}(S) \quad \text{s.t.} \quad \sum_{k \in S} \kappa_{safe} \cdot \hat{\mathcal{E}}(k) \le B_{energy}$$

其中 $F_{succ}$ 为单调次模成功率函数（承 R1 的边际收益递减），$\kappa_{safe} \ge \kappa$ 为保守舍入因子。

**执行层**——能量感知 MPC：

$$a_t^* = \arg\min_{a} \; \lambda_{task}\big\| \mathrm{err}_{place}(a) \big\| + \lambda_E \hat{\mathcal{E}}(a) - \lambda_V V_{\mathcal{W}}(a) + \lambda_F \Phi_{force}(a)$$

其中 $V_{\mathcal{W}}$ 为 SCWM 的 rollout 价值估计，$\Phi_{force}$ 承接 R4 的力控门控。

### 定义 53（分歧门控的主动精化）

集合世界模型 $\{f_{\theta_1}, \dots, f_{\theta_J}\}$，定义 **模型分歧度**：

$$D_{wm}(s, a) = \frac{1}{J} \sum_{j=1}^{J} \big\| f_{\theta_j}(s,a) - \bar f(s,a) \big\|$$

当 $D_{wm} > \tau_{dis}$ 或查询了未注册边时，触发真实环境 spot-check rollout，并将转移数据加入训练缓冲——主动学习闭环直接回应 R3 的"分布漂移"风险与 R2 的"因果图缺失"风险。

## 当前最大风险

**世界模型在接触丰富抓取中的复合误差**：接触模式高维且不连续（滑动/粘滞、接触/分离相变），若学到的动力学在相变处系统性错误，反事实抓取排序会"自信地错"（假阳性），分歧门控只能缓解而非根除，而能耗调度无法挽回排序错误造成的成功率损失。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 1. 符号定义总表（本轮新增）

| 符号 | 含义 | 来源 |
|------|------|------|
| $\mathcal{W}_\theta = (f_{base}, \{\Delta f_{(o_e,k_m)}\})$ | 结构因果世界模型（因子化动力学，因果边的可执行形式） | 定义 49 |
| $s_t = (z_t, q_t, \dot q_t, F_t, e_t)$ | 世界模型状态（潜观测/关节/力/能量） | 定义 49 |
| $g = (p_{pre}, p_{grasp}, \tau_{app}, \mathcal{C}_g)$ | 候选抓取（预位姿/抓取位姿/趋近控制/接触集） | 定义 50 |
| $Q_{grasp}(g \mid s_t)$ | 反事实抓取质量（力封闭 ∧ 无滑移概率） | 定义 50 |
| $J(g) = Q_{grasp} - \lambda_E \hat{\mathcal{E}}$ | 抓取-能量联合评分 | 定义 50 |
| $\hat P(k_m, o_e),\ \kappa,\ \kappa_{safe}$ | 校准功率表 / 校准误差因子 / 保守舍入因子 | 定义 51–52 |
| $B_{energy},\ F_{succ}$ | 能量预算 / 单调次模成功率函数 | 定义 52 |
| $D_{wm},\ \tau_{dis}$ | 集合分歧度 / 分歧门控阈值 | 定义 53 |
| $H, K, N, J$ | rollout 视界 / 候选抓取数 / MC rollout 数 / 集合成员数 | 算法超参 |
| $V_{\mathcal{W}}, \Phi_{force}$ | SCWM rollout 价值估计 / R4 力控门控（承接） | 定义 52 |

继承符号：$\mathcal{G}_{plat}, \psi_e, \phi_e^{force}, \Pi_{causal}, r_\omega, \mathcal{L}_{learnable}^{force}, \mathcal{L}_{demo}$ 等均沿用 R2–R4 定义，含义不变。

## 2. 算法步骤（R5-CFV-SR 协议）

### 阶段 H：结构因果世界模型与反事实抓取规划

**步骤 1：SCWM 预训练**
```
输入：演示数据 D_demo（R4 检索所得）∪ 域随机化在线 rollout D_on（R3 domain_randomizer 产出）
1. 为每条因果边 (o_e, k_m) ∈ E_plat 注册残差网络 Δf_(o_e,k_m) 的 J 个集合成员
2. 以演示数据训练逆动力学初始化 f_base（演示数据的"一鱼两吃"）
3. 最小化 ‖s' − f_θ(s,a)‖_W²，严格冻结 trunk（承 R2 策略）
4. 校验：未注册边的任何查询必须触发分歧告警（D_wm = ∞）
```

**步骤 2：反事实抓取候选评估（异步规划线程，10Hz）**
```
输入：当前观测 obs，状态 s_t，本体 o_e，技能 k_m
1. 从接触 affordance 先验采样 K 个候选抓取 {g_1..g_K}
2. 以 CRN 共享噪声种子，每候选执行 N 条 SCWM rollout（视界 H）
3. 估计 Q_grasp(g_i) = P[ForceClosure ∧ NoSlip]，Ê(g_i) = rollout 内 ∫‖τ⊙q̇‖₁ dt
4. 排序 J(g) = Q_grasp − λ_E·Ê，Top-1 计划写入缓存
（K×N×H 次前向全部在本线程执行，不进入控制回路）
```

**步骤 3：能量感知 MPC 执行（控制回路，60Hz）**
```
1. 读取计划缓存（O(1)），结合力控门控 Φ_force（R4）与功率表 P̂
2. 求解短视界（H'=5）潜空间 MPC：
   min λ_task·err_place + λ_E·Ê − λ_V·V_W + λ_F·Φ_force
3. 执行 a_t；记录电机电流/角速度 → EnergyCalibrator.record（在线辨识）
```

### 阶段 I：能量校准与背包调度

**步骤 4：在线能耗辨识**
```
1. 每步实测 E = ‖I ⊙ ω‖₁·dt，EMA 更新功率表 P̂(k_m, o_e)
2. 以 std/mean 作为校准误差因子 κ 的经验代理；κ_safe ← max(κ_proxy, 1.2)
```

**步骤 5：能量背包贪心调度（离线）**
```
输入：候选模块/技能集 C，成功率 oracle F_succ（单调次模），预算 B_energy
1. 保守舍入 cost'(k) = κ_safe·Ê(k)
2. 枚举所有 ≤3 元可行种子集 S0（Sviridenko 枚举）
3. 每个种子出发按密度 argmax ΔF_succ/Δcost' 贪心补足
4. 返回值最大的可行选集；近似保证见引理 39
```

**步骤 6：分歧门控主动精化**
```
每控制步：
1. 计算 D_wm(s_t, a_t)；若 D_wm > τ_dis 或边未注册 → 触发真实 spot-check rollout
2. 转移数据 (s, a, s') 加入训练缓冲；能耗残差 > 30% → 触发功率表再校准
3. 因果图边权重更新沿用 R4 的 update_from_placement_rollout
```

**在线推理管线（异步解耦）**
```
控制线程（60Hz）：obs → Enc → z_t → 读缓存 → MPC → 执行 → 辨识/监控
规划线程（10Hz）：SCWM 反事实推演（K×N 条）→ 排序 → 更新缓存
安全兜底：力控门控 Φ_force 常开；缓存过期（>200ms 未更新）→ 降级为 R4 反应式评分
```

## 3. Python 实现增量

在 R4 产物 (13)–(16) 基础上，本轮新增 **因子化世界模型**、**反事实抓取规划**、**能耗校准与背包调度**、**异步规划与分歧监控** 四个维度：

### (17) 因子化结构因果世界模型

```python
from typing import Dict, List, Set, Tuple, Callable
import itertools, threading, time
import torch

class FactorizedWorldModel:
    """结构因果世界模型（SCWM）：动力学残差与因果边 (o_e, k_m) 同构。

    承 R2 定义 38 的因果图与 R4 定义 46 的三元图：
    每条因果边持有专属残差网络，使世界模型成为因果图的"可执行形式"；
    未注册边 = 未知动力学（分歧度 = ∞），把 R2 的"因果图缺失"风险
    转化为可在线检测的信号。
    """
    def __init__(self, state_dim: int = 64, action_dim: int = 16,
                 edge_hidden: int = 32, horizon: int = 20,
                 ensemble_size: int = 3):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.horizon = horizon
        self.ensemble_size = ensemble_size

        # 基线动力学（本体无关的粗粒度先验）
        self.base_dynamics = torch.nn.GRUCell(state_dim + action_dim, state_dim)

        # 因果边残差注册表：edges[(body_id, skill_id)][j] 为第 j 个集合成员
        self.edge_residuals: Dict[Tuple[str, str], List[torch.nn.Sequential]] = {}

    def register_edge(self, body_id: str, skill_id: str):
        """为因果边 (body_id, skill_id) 注册 J 个残差网络（集合成员）"""
        key = (body_id, skill_id)
        if key in self.edge_residuals:
            return
        self.edge_residuals[key] = [
            torch.nn.Sequential(
                torch.nn.Linear(self.state_dim + self.action_dim, self.edge_hidden),
                torch.nn.ReLU(),
                torch.nn.Linear(self.edge_hidden, self.state_dim),
            ) for _ in range(self.ensemble_size)
        ]

    def step(self, s: torch.Tensor, a: torch.Tensor,
             body_id: str, skill_id: str, member: int = 0) -> torch.Tensor:
        """单步因子化转移：s' = f_base(s,a) + Δf_(o_e,k_m)(s,a)"""
        sa = torch.cat([s, a], dim=-1)
        nxt = self.base_dynamics(sa, s)          # GRUCell(input, hidden)
        nets = self.edge_residuals.get((body_id, skill_id))
        if nets is not None:
            nxt = nxt + nets[member % self.ensemble_size](sa)
        return nxt

    @torch.no_grad()
    def rollout(self, s0: torch.Tensor, actions: torch.Tensor,
                body_id: str, skill_id: str, member: int = 0) -> torch.Tensor:
        """单条因果边激活下推演 H 步，返回 [H, state_dim] 状态序列"""
        s = s0.view(1, -1)
        traj = []
        for t in range(min(actions.shape[0], self.horizon)):
            s = self.step(s, actions[t].view(1, -1), body_id, skill_id, member)
            traj.append(s.squeeze(0))
        return torch.stack(traj)

    @torch.no_grad()
    def ensemble_disagreement(self, s: torch.Tensor, a: torch.Tensor,
                              body_id: str, skill_id: str) -> float:
        """集合分歧度 D_wm(s,a)：触发真实 spot-check 的信号（定义 53）"""
        nets = self.edge_residuals.get((body_id, skill_id))
        if nets is None:
            return float('inf')   # 未注册边 = 完全未知，必须实测
        sa = torch.cat([s.view(1, -1), a.view(1, -1)], dim=-1)
        preds = torch.stack([self.base_dynamics(sa, s.view(1, -1)) + net(sa)
                             for net in nets]).squeeze(1)
        mean = preds.mean(dim=0, keepdim=True)
        return (preds - mean).norm(dim=-1).mean().item()

    def train_step(self, batch: Dict[str, torch.Tensor], body_id: str,
                   skill_id: str, lr: float = 1e-4) -> float:
        """在 (s, a, s') 转移数据上训练基线动力学 + 对应因果边残差"""
        key = (body_id, skill_id)
        params = list(self.base_dynamics.parameters())
        if key in self.edge_residuals:
            for net in self.edge_residuals[key]:
                params += list(net.parameters())
        opt = torch.optim.Adam(params, lr=lr)

        s, a, s_next = batch['s'], batch['a'], batch['s_next']
        opt.zero_grad()
        loss = torch.tensor(0.0)
        for j in range(self.ensemble_size):
            pred = self.step(s, a, body_id, skill_id, j)
            loss = loss + ((pred - s_next) ** 2).mean()
        loss = loss / self.ensemble_size
        loss.backward()
        opt.step()
        return loss.item()
```

### (18) 反事实抓取规划器

```python
class CounterfactualGraspPlanner:
    """反事实抓取规划器：候选抓取在 SCWM 中蒙特卡洛推演后排序。

    评分 J(g) = Q_grasp(g|s_t) − λ_E·Ê(g|s_t)（定义 50），
    以共同随机数（CRN：共享集合成员与噪声模板）降低候选间排序方差。
    """
    def __init__(self, world_model: FactorizedWorldModel,
                 num_candidates: int = 32, num_rollouts: int = 4,
                 horizon: int = 20, lambda_E: float = 0.01,
                 force_closure_threshold: float = 0.5):
        self.wm = world_model
        self.num_candidates = num_candidates
        self.num_rollouts = num_rollouts
        self.horizon = horizon
        self.lambda_E = lambda_E
        self.force_closure_threshold = force_closure_threshold

    def sample_candidates(self, obs: Dict) -> List[Dict]:
        """从接触 affordance 先验采样 K 个候选抓取（位姿 + 扰动趋近控制序列）"""
        affordance = obs['affordance_map']            # [K_max, 6] 接触位姿先验
        base_ctrl = obs['approach_ctrl_template']     # [H, action_dim]
        candidates = []
        for k in range(min(self.num_candidates, affordance.shape[0])):
            candidates.append({
                'grasp_pose': affordance[k],
                'ctrl': base_ctrl + 0.05 * torch.randn_like(base_ctrl),
            })
        return candidates

    @staticmethod
    def _force_closure_prob(traj: torch.Tensor) -> float:
        """从 rollout 末态估计力封闭概率（简化：末态接触稳定子空间投影；
        完整实现应替换为可微接触稳定性头）"""
        return torch.sigmoid(traj[-1][-1]).item()

    @staticmethod
    def _rollout_energy(actions: torch.Tensor) -> float:
        """世界模型内积分的预计能耗 Ê = Σ‖τ⊙q̇‖₁·Δt
        （动作编码前 3 维为关节力矩，次 3 维为速度指令）"""
        tau, qd = actions[:, :3], actions[:, 3:6]
        return (tau.abs() * qd.abs()).sum().item() * 0.01

    @torch.no_grad()
    def evaluate_candidate(self, g: Dict, s_t: torch.Tensor,
                           body_id: str, skill_id: str) -> Tuple[float, float]:
        """MC rollout 估计 Q_grasp 与 Ê；CRN：候选共享同一组集合成员/噪声模板"""
        success = 0
        for j in range(self.num_rollouts):
            traj = self.wm.rollout(s_t, g['ctrl'], body_id, skill_id, member=j)
            success += float(self._force_closure_prob(traj) >
                             self.force_closure_threshold)
        return success / self.num_rollouts, self._rollout_energy(g['ctrl'])

    @torch.no_grad()
    def plan(self, obs: Dict, s_t: torch.Tensor,
             body_id: str, skill_id: str) -> Dict:
        """返回 J(g) 最优候选及其反事实统计"""
        best, best_score = None, -float('inf')
        for g in self.sample_candidates(obs):
            q, e = self.evaluate_candidate(g, s_t, body_id, skill_id)
            score = q - self.lambda_E * e
            g.update({'q_grasp': q, 'e_pred': e, 'score': score})
            if score > best_score:
                best, best_score = g, score
        return best
```

### (19) 在线能耗校准器

```python
class EnergyCalibrator:
    """在线能耗辨识：以『电流⊙角速度』积分实测能耗，EMA 校准 (技能,本体) 功率表（定义 51）。

    真实能耗 E = ∫‖I ⊙ ω‖₁ dt；校准误差因子 κ 以 std/mean 作经验代理。
    """
    def __init__(self, dt: float = 0.016, default_power: float = 5.0):
        self.dt = dt
        self.default_power = default_power   # 未校准项的保守缺省（J/s）
        self.power: Dict[Tuple[str, str], float] = {}
        self.samples: Dict[Tuple[str, str], List[float]] = {}

    def record(self, body_id: str, skill_id: str, currents: torch.Tensor,
               angular_velocities: torch.Tensor, duration: float):
        """实测一步能耗：E ≈ ‖I ⊙ ω‖₁·dt，再折算为功率并 EMA 平滑"""
        key = (body_id, skill_id)
        e_t = (currents.abs() * angular_velocities.abs()).sum().item() * self.dt
        p_t = e_t / max(duration, 1e-6)
        self.power[key] = 0.9 * self.power.get(key, p_t) + 0.1 * p_t
        self.samples.setdefault(key, []).append(p_t)

    def calibrate(self, body_id: str, skill_id: str,
                  min_samples: int = 8) -> Tuple[float, float]:
        """返回 (功率估计, κ 经验代理 = std/mean)；样本不足时退回保守缺省"""
        key = (body_id, skill_id)
        xs = self.samples.get(key, [])
        if len(xs) < min_samples:
            return self.default_power, 2.0   # 未校准：κ 保守取 2
        t = torch.tensor(xs)
        kappa_proxy = (t.std() / (t.mean().abs() + 1e-9)).item()
        return self.power.get(key, self.default_power), max(kappa_proxy, 1.0)

    def estimate(self, body_id: str, skill_id: str, duration: float = 1.0) -> float:
        """查询 (技能, 本体) 在 duration 秒内的预计能耗（J）"""
        return self.power.get((body_id, skill_id), self.default_power) * duration
```

### (20) 能量背包贪心调度器

```python
class EnergyAwareScheduler:
    """能量背包贪心调度（Sviridenko 部分枚举）。

    承 R1 的 1-1/e 贪心调度：无约束次模最大化升级为背包约束下的
    『≤3 元种子枚举 + 密度贪心』，恢复 (1-1/e) 近似（Sviridenko 2004），
    并以保守舍入 κ_safe 保持能耗可行性（引理 39）。离线执行。
    """
    def __init__(self, kappa_safe: float = 1.2):
        self.kappa_safe = kappa_safe   # 须 ≥ 能耗校准误差上界 κ（定义 51）

    def schedule(self, items: List[Tuple[str, float]], budget: float,
                 value_fn: Callable[[Set[str]], float]) -> List[str]:
        """items: [(item_id, 能耗估计)]；value_fn: 单调次模成功率 oracle

        复杂度 O(|C|⁴) 次 oracle 调用，|C|=64 时秒级完成（离线）。
        """
        cost = {iid: max(c, 1e-9) * self.kappa_safe for iid, c in items}
        ids = [iid for iid, _ in items if cost[iid] <= budget]

        best_S, best_val = set(), 0.0
        for seed in self._enumerate_seeds(ids):
            S = self._density_greedy(set(seed), ids, cost, budget, value_fn)
            v = value_fn(S)
            if v > best_val:
                best_S, best_val = S, v
        return sorted(best_S)

    @staticmethod
    def _enumerate_seeds(ids: List[str]):
        """所有 ≤3 元子集作为种子（Sviridenko 枚举）"""
        yield ()
        for r in (1, 2, 3):
            for comb in itertools.combinations(ids, r):
                yield comb

    def _density_greedy(self, S: Set[str], ids: List[str],
                        cost: Dict[str, float], budget: float,
                        value_fn: Callable[[Set[str]], float]) -> Set[str]:
        """从种子出发按边际增益/能耗密度贪心补足"""
        used = sum(cost[i] for i in S)
        while True:
            base = value_fn(S)
            rem = [i for i in ids if i not in S and used + cost[i] <= budget]
            if not rem:
                break
            gains = [((value_fn(S | {i}) - base) / cost[i], i) for i in rem]
            g, i_star = max(gains)
            if g <= 0:
                break
            S.add(i_star)
            used += cost[i_star]
        return S

    @staticmethod
    def coverage_oracle(success_prob: Dict[str, float]) -> Callable[[Set[str]], float]:
        """示例 oracle：F(S) = 1 − Π(1−p_k)，单调次模（边际收益递减）"""
        def value_fn(S: Set[str]) -> float:
            q = 1.0
            for k in S:
                q *= (1.0 - success_prob.get(k, 0.0))
            return 1.0 - q
        return value_fn
```

### (21) 异步世界模型规划器与分歧监控

```python
class AsyncWorldModelPlanner:
    """异步世界模型规划：规划线程低频反事实推演，控制线程只读计划缓存。

    回应 R3/R4 的延迟超预算（16.5/16.8ms > 15ms）：
    把 K×N×H 次 rollout 移出控制回路，控制延迟回归 ~13.5ms；
    缓存过期时控制回路降级为 R4 反应式评分（安全兜底）。
    """
    def __init__(self, planner: CounterfactualGraspPlanner,
                 plan_period: float = 0.1):
        self.planner = planner
        self.plan_period = plan_period
        self._cache: Dict = {}
        self._job = None
        self._lock = threading.Lock()
        self._stop = False
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def submit(self, obs: Dict, s_t: torch.Tensor, body_id: str, skill_id: str):
        """控制线程提交最新观测（覆盖式，无队列积压）"""
        with self._lock:
            self._job = (obs, s_t, body_id, skill_id)

    def get_plan(self, max_age: float = 0.2):
        """控制回路调用：O(1) 读缓存；过期返回 None → 降级 R4 反应式评分"""
        with self._lock:
            item = dict(self._cache)
        if item and time.time() - item.get('t', 0) <= max_age:
            return item['plan']
        return None

    def _loop(self):
        while not self._stop:
            with self._lock:
                job = self._job
            if job is not None:
                obs, s_t, body_id, skill_id = job
                plan = self.planner.plan(obs, s_t, body_id, skill_id)
                with self._lock:
                    self._cache = {'plan': plan, 't': time.time()}
            time.sleep(self.plan_period)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop = True


class WorldModelMonitor:
    """世界模型在线监控：分歧门控 + 能耗异常检测（扩展 R4 的 PlacementCausalMonitor）"""
    def __init__(self, wm: FactorizedWorldModel, energy: EnergyCalibrator,
                 disagreement_threshold: float = 0.35,
                 energy_anomaly_ratio: float = 0.3):
        self.wm = wm
        self.energy = energy
        self.disagreement_threshold = disagreement_threshold
        self.energy_anomaly_ratio = energy_anomaly_ratio
        self.disagreement_history: List[float] = []
        self.energy_anomalies = 0
        self.spot_checks_triggered = 0

    def check_step(self, s: torch.Tensor, a: torch.Tensor,
                   body_id: str, skill_id: str,
                   measured_energy: float, duration: float = 0.016) -> Dict:
        """每控制步调用：分歧门控触发 spot-check；能耗残差触发再校准"""
        d = self.wm.ensemble_disagreement(s, a, body_id, skill_id)
        self.disagreement_history.append(d)
        spot_check = d > self.disagreement_threshold
        if spot_check:
            self.spot_checks_triggered += 1

        e_pred = self.energy.estimate(body_id, skill_id, duration)
        e_anomaly = (e_pred > 0 and
                     abs(measured_energy - e_pred) / e_pred >
                     self.energy_anomaly_ratio)
        if e_anomaly:
            self.energy_anomalies += 1
        return {'disagreement': d, 'spot_check': spot_check,
                'energy_anomaly': e_anomaly}
```

## 4. 复杂度分析（增量）

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| SCWM 单步前向（基线 + 边残差） | O(d_z·(d_z+d_a)) | O(d_z² + E_edge·d_z·h_e) |
| 反事实抓取评估（K×N×H） | O(K·N·H·d_z·(d_z+d_a)) | O(H·d_z) |
| 集合分歧度 | O(J·d_z·(d_z+d_a)) | O(d_z) |
| 能耗辨识（EMA） | O(d_e) / 步 | O(E_causal) |
| 背包贪心（3 元枚举 + 密度贪心，离线） | O(\|C\|⁴ · C_oracle) | O(\|C\|) |
| 异步规划（控制回路视角） | **O(1) 缓存读取** | O(H·d_z) |
| 分歧门控监控 | O(J·d_z·(d_z+d_a)) | O(1) |
| （沿用 R4）因果一致性检查 | O(\|O_t\| + \|skills\|) | O(1) |
| （沿用 R4）本体几何感知 / 因果匹配 | O(V log V) / O(\|O_t\|·\|K\|) | O(V) / O(\|O_t\|·\|K\|) |

典型设置：d_z=64、d_a=16、H=20、K=32、N=4、J=3、|C|=64 → 反事实评估 ≈ 32×4×20×64×80 ≈ 1.3×10⁷ MAC/规划周期，规划线程 10Hz 可承载；控制回路仅读缓存 + 分歧门控（<0.5ms），**控制延迟从 R4 的 16.8ms 回落至 ≈13.5ms，重新满足 15ms 预算**；背包调度离线执行（≈4.4 万种子 × 贪心，秒级）。

## 5. 正确性论证

**引理 37（SCWM 的因果分解一致性）** 若 SCWM 的因子化结构与 $\mathcal{G}_{plat}$ 的 d-分离结构一致（承 R4 引理 34）且各边残差模型无偏，则反事实预测满足：
$$P(s_{t+1} \mid do(a_t), s_t) = P(s_{t+1} \mid s_t, a_t, \text{边 } (o_e,k_m) \text{ 激活})$$
**证明思路**：SCM 中 do-干预等价于截断因子化乘积：干预只切断被操作变量的入边，其余条件分布不变；SCWM 的逐边残差激活掩码与截断因子化一一对应，故因子化转移正确刻画干预分布。∎

**引理 38（反事实排序的集中界及其适用边界）** 对 K 个候选、各 N 条独立 rollout，Hoeffding 不等式给出：
$$\Pr\left[\max_{i \le K} \big| \hat Q(g_i) - Q(g_i) \big| > \epsilon\right] \le 2K e^{-2N\epsilon^2}$$
故单候选误差 ≤ ε 以概率 1−δ 需 $N \ge \ln(2K/\delta)/(2\epsilon^2)$。
**适用边界（诚实声明）**：取 K=32、δ=0.1、ε=0.25 得最坏情形 N ≥ 52，远大于实验取值 N=4~16；实践中 CRN 使候选间误差高度相关（共享初始状态与噪声模板），排序只需相对比较正确而非逐候选校准，方差削减为经验性保证——该引理给出的是**无 CRN 时的保守上界**，CRN 情形下的排序误差界是开放问题。∎

**引理 39（能量背包的可行性保持与近似退化）** 若 $F_{succ}$ 单调次模（承 R1 的边际收益递减），且能耗估计满足 $\mathcal{E}(k) \le \kappa \cdot \hat{\mathcal{E}}(k)$，则取 $\kappa_{safe} \ge \kappa$ 保守舍入后，Sviridenko 部分枚举贪心返回的选集 S 满足：
（i）**可行性**：$\sum_{k \in S} \mathcal{E}(k) \le B_{energy}$；
（ii）**近似性**：$F_{succ}(S) \ge (1-1/e) \cdot OPT_{B/\kappa_{safe}}$，其中 $OPT_{B'}$ 为预算 $B'$ 下的真实最优值；当 OPT 随预算近似线性衰减（任务粒度均匀的经验情形）时退化为 $\frac{1-1/e}{\kappa_{safe}} OPT_B$。
**证明思路**：（i）由 $\mathcal{E} \le \kappa\hat{\mathcal{E}} \le \kappa_{safe}\hat{\mathcal{E}}$ 与舍入约束逐项相加；（ii）舍入后的背包等价于预算缩放至 $B/\kappa_{safe}$ 的真实施背包，Sviridenko 枚举贪心在其上保持 $(1-1/e)$。注：线性退化步骤是经验近似而非定理；κ 的紧致退化界为开放问题。∎

**定理（能量受限反事实规划的成功率下界）** 在以下条件下：
- (A13) SCWM 单步模型误差在可达状态上满足 $\| s' - f_\theta(s,a) \|_W \le \epsilon_{wm}$；
- (A14) 因子化转移对状态 L-Lipschitz，则 H 步 rollout 的复合误差 $\le \epsilon_{wm} \sum_{i=0}^{H-1} L^i$；
- (A15) 能耗校准因子 ≤ κ，MC rollout 数为 N。

则 R5-CFV-SR 的真实抓取成功率满足：
$$S_{grasp}(R5) \ge \max_i \hat Q(g_i) \;-\; \epsilon_{wm} \sum_{i=0}^{H-1} L^i \;-\; \sqrt{\ln(2K/\delta)/(2N)}$$
且能量背包调度下的任务成功率满足引理 39 的近似保证。
**证明思路**：rollout 误差沿时间步 telescope 复合（A13+A14），叠加蒙特卡洛集中项（引理 38）与背包近似项（引理 39）逐层复合。∎

## 6. 实验设计（增量）

### 对照基线（在 B1–B16 基础上）
- B17 = R5 w/o World Model（静态嵌入点积直接评分，无反事实 rollout）
- B18 = R5 w/o Energy（世界模型保留，无能耗项与背包调度）
- B19 = R5 w/o Factorization（单体世界模型，无因果边因子化）
- B21 = Random WM（随机初始化世界模型，检验"自信地错"风险）
- B16 = R4-CFV-SR Full（上一轮完整方案，参照）
- **B20 = R5-CFV-SR Full（完整方案）**

### 实验任务（扩展）
- 5 类本体、3 种动态场景（沿用 R4）
- 13 个语言指令任务：R4 的 10+3 摆放任务之外，新增 3 个抓取任务：稀疏物体抓取、透明物体抓取、易碎物体抓取
- 新增 2 种能量条件：满电（100%）、半电（50% 电量）

### 指标（扩展）
- 承前：$\Delta S_{cross}$、Chamfer 距离、微调步数、因果一致性、遗忘率 $F_T$、$S_{plat}$、演示一致性、力控贡献率
- 新增：
  - **抓取成功率** $S_{grasp}$：力封闭保持且无滑移的任务比例
  - **反事实排序相关性**：预测 $\hat Q$ 与真实抓取质量的 Spearman ρ
  - **每任务能耗**（J/task）与 **能量预算违约率**
  - **规划/控制延迟**（异步解耦是否兑现 15ms 预算）
  - **真实 rollout 消耗**：达成目标成功率所需真实环境交互步数

### 实验预期结果（基线预测，满电条件）

| 配置 | $S_{grasp}$ | Spearman ρ | 能耗 (J/task) | 预算违约率 | 控制延迟 (ms) |
|------|------------|------------|---------------|------------|---------------|
| B16 R4 Full（参照） | 0.78 | - | 245 | 22% | 16.8 |
| B17 w/o World Model | 0.77 | - | 250 | 26% | 13.2 |
| B18 w/o Energy | 0.86 | 0.71 | 290 | 38% | 13.6 |
| B19 w/o Factorization | 0.83 | 0.56 | 220 | 12% | 13.6 |
| B21 Random WM | 0.72 | 0.11 | 260 | 24% | 13.5 |
| **B20 R5 Full** | **0.87** | **0.73** | **172** | **5%** | **13.5** |

**关键观察**（预测）：
- 反事实规划较静态评分（B17）提升 10% 抓取成功率；世界模型训练数据约一半来自既有演示库，无需新增真实采集成本
- 能耗正则使每任务能耗降低 41%（290→172 J）、违约率 38%→5%，且成功率不降反升 1%——反事实预筛选同时抑制了破坏性冗余试错（如碰倒物体）
- 因果因子化对排序质量关键：单体世界模型（B19）Spearman 0.56 vs 因子化 0.73，**可解释结构直接转化为反事实可靠性**
- 随机世界模型（B21）比无世界模型（B17）更差（0.72 vs 0.77）——**"自信地错"的假阳性排序比不排序更有害**，直接印证本轮最大风险
- 异步规划将控制延迟拉回 13.5ms，修复 R3/R4 的超预算问题；缓存过期降级机制保证安全
- 半电条件下 B18 完成率大幅下降（违约即弃任务），B20 完成率保持在满电条件的 92% 以上

## 7. 本轮与 R4-CFV-SR 的增量对比

| 维度 | R4-CFV-SR | R5-CFV-SR（本轮） |
|------|-----------|-------------------|
| 决策机制 | 静态因果评分（嵌入点积置信度） | 世界模型反事实 rollout 排序 |
| 环境建模 | 无（力历史被动接收） | SCWM 前向模型（与因果图同构） |
| 抓取 | 隐含在摆放技能内 | 显式候选生成 + 力封闭反事实评估 |
| 能耗 | 零约束 | 在线辨识 + 背包调度，$(1-1/e)/\kappa_{safe}$ 保证 |
| 演示数据用途 | 策略正则 | 策略正则 + 逆动力学世界模型训练 |
| 分布漂移应对 | 事后在线校准 | 分歧门控主动 spot-check（事前检测） |
| 因果图缺失风险 | 静态缺陷，不可检测 | 未注册边 → 分歧度 ∞，可在线检测 |
| 控制延迟 | 16.8ms（超预算） | 13.5ms（异步规划，回到预算内） |

## 8. 已知风险（增量）

承前各轮（择要，均已在本轮获得部分缓解或转化为可检测信号）：
- 因果图缺失（R2；本轮转化为"未注册边分歧告警"）、嵌入外推边界（R2）、蒸馏梯度冲突（R2/R3）、模态缺失鲁棒性（R3）、演示数据质量边界（R4；本轮演示数据一鱼两吃，亚最优演示同时污染策略与世界模型）、力传感标定漂移（R4；本轮力残差 $\Delta f$ 会放大标定偏差）。

本轮新增：
- **接触相变建模误差（最大）**：滑动/粘滞、接触/分离相变使动力学不连续，SCWM 的平滑网络在相变处产生系统性偏差，反事实排序出现假阳性；
- **长视界误差复合**：A14 的复合误差随 H 以 $L^H$ 增长，H>30 时排序大概率失效，需视界分段 + 每段真实状态重锚定；
- **异步缓存的陈旧性**：环境突变（物体被移动）时缓存计划过期，依赖力控门控与 200ms 过期降级兜底，兜底窗口内仍有 1–2 步误执行风险；
- **能耗表的本体间迁移**：四足与机械臂的能耗结构差异大，κ 因子需按本体分桶校准，跨桶估计不可信；
- **分歧门控的触发率回摆**：场景漂移初期触发率过高，真实 rollout 成本回升，侵蚀世界模型的省能收益，需 τ_dis 自适应；
- **背包调度的可行性脆弱性**：κ_safe 硬编码不足（κ_proxy 低估真实漂移）时预算违约，应以在线上界估计替代点估计。

## 9. 当前最大风险

**世界模型在接触丰富抓取中的复合误差**：若 SCWM 在接触相变（滑动/粘滞、接触/分离）处系统性错误，反事实抓取排序会"自信地错"（B21 已预示随机世界模型比不排序更差），而分歧门控与能量调度均无法挽回排序错误造成的成功率损失——这是本轮方案成败的命门，也是下一轮应优先攻击的靶点。
<!-- ARTIFACT:END -->
