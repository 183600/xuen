# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · 第 7 轮（灵感词：论文发表 / 开源硬件）

> 检索日期：2026-12-31。本轮承接 R6-CFV-SR（第 6 轮产物），引入 **论文发表**、**开源硬件** 两个灵感词，构建 **R7-CFV-SR**（Open-Hardware Fleet & Replicable-Claim Causal Foundation VLA）框架。
> 编号说明：状态文件产物区已至 R6（定义 57、引理 43、假设 A18、基线 B27）。本轮按 **第 7 轮** 执行，全部编号顺延前轮，采用"迭代改进而非推倒重来"原则。

## 1. 直觉与动机

### 直觉

R6 已把系统推进到「结构化因果世界模型 SCWM-HT + 层级任务分解 HTD + 综合指标 CMS + 标准化基准 BSP + 子任务适配器精化」的完整工程闭环，但它在自检中留下了两个制度性缺口，后者甚至是 R6 自认的最大风险：

**问题 1：真值来源的孤岛（Sim2Real 天花板的制度成因）**
R6 的 Sim2Real Gap 只能靠单实验室的实机子集（1950 Episode/周 ≈ 40 机器小时）来测量和部分修正。原因不只是物理引擎建模偏差，更是 **真实数据只来自一个实验室的少数硬件实例**：
- 仿真单点真值无法覆盖真实世界的硬件个体差异（制造公差、装配误差、磨损、校准漂移）；
- 同一份 SCWM-HT 适配器无法回答"换一台同型号开源硬件，或社区改版后的硬件，转移分布是否仍成立"；
- 单实验室的实机成本随弱子任务数非线性增长（R6 已知风险），无法支撑跨实例、跨版本的持续验证。

**问题 2：研究证据链不可审计（自报基准的信任赤字）**
R6 的 BSP 表格、Leaderboard、回归门控全部由本实验室生成与维护：
- 没有**事先承诺**的评测协议，存在"看到结果后再选指标/种子/边界"的 p-hacking 空间；
- 没有可独立执行的**制品包**，代码提交、环境、硬件校准、分析脚本不一致时，结果不可复现；
- 没有**外部反例通道**，社区发现某个失败场景（如特定摩擦/负载/磨损组合）时无法正式挑战已有声明；
- 只有"通过/未通过"的内部结论，没有对声明状态（supported / refuted / underpowered / superseded）的生命周期管理。

**问题 3：硬件条件性缺失**
R6 的 SCWM-HT 只按子任务条件化（$\Delta f_{sub}$），不按硬件实例条件化：
- 校准参数、执行器响应、传感器偏置、磨损状态从未进入世界模型的条件变量；
- R6 的消失/适配器无法表达"这台机器的动力学偏移"，跨硬件迁移只能重训；
- 开源硬件的核心价值（可声明、可版本化、可复现的硬件配置）被浪费。

**核心洞察**：R7 不再只增加一个新的算法模块，而是升级“机器生产真值与验证声明的基础设施”：
- **开源硬件 → 车队真值（Fleet Truth）**：把每台开源机器人视为一个带**硬件清单**的实例；社区在隐私保护下贡献带硬件条件标签的真实转移数据，形成 **Fleet Dynamics Corpus**，将"单仿真真值"扩展为"社区车队真值"。SCWM-HT 升级为 **硬件条件化 Fleet-SCWM**，硬件差异显式建模为 $\Delta f_{hw}$，跨实例迁移由硬件距离门控。
- **论文发表 → 可复制声明（Replicable Claim）**：把每条算法性能结论写成 **预注册声明对象 PCO**（假设、指标、非劣效边界、协议哈希、种子、分析计划、时间戳），实验前上链式提交；实验后产出可一键重放的 **制品包 AP**；接受外部**红队反例挑战**与独立实验室**复制**；证据进入只追加账本，Leaderboard 排序纳入 **复制评分 $R_{score}$** 与声明覆盖率。

### 与前六轮的承接关系

- **承 R1**：路线图调度从"单机技能组合"升级为"车队覆盖感知的数据采集调度"——优先选择最能降低声明不确定性的硬件实例/场景；
- **承 R2**：因果图节点增加"硬件配置/实例"因果变量，逆向投影思想用于定位"硬件导致的转移偏差"；
- **承 R3**：域鲁棒性从"场景分布漂移"扩展为"跨硬件实例分布漂移"，$\Delta f_{hw}$ 为显式漂移项；
- **承 R4**：力控嵌入与校准参数 $\theta_{cal}$ 共同作为硬件条件输入；
- **承 R5**：SCWM 升级为 Fleet-SCWM，能耗与力控监控保留；硬件实例影响能耗模型 $\hat P(k_m, o_e, h)$；
- **承 R6**：HTD 不变；CMS 扩展复制/审计维度；BSP 升级为"预注册协议 + 制品包 + 外部复制 + 红队挑战"的 **可审计基准协议 CEP**。

## 2. 形式化定义

### 定义 58（开源硬件清单 OHM 与硬件距离）

一台真实本体实例的 **开源硬件清单** 为结构化对象：

$$h = \big(\mathrm{BOM}, \mathrm{fw}, \mathrm{act}, \mathrm{sen}, \theta_{cal}, \mathrm{tol}, w, \mathrm{prov}\big)$$

分别表示物料清单（含 CAD/供应批次）、固件哈希、执行器模型、传感器模型、标定参数、公差区间、磨损状态与来源链。定义硬件特征嵌入 $\phi_H(h)$ 与**硬件距离**：

$$d_H(h, h') = \big\| \phi_H(h) - \phi_H(h') \big\|_1 + \lambda_{cal}\big\|\theta_{cal}-\theta'_{cal}\big\| + \lambda_{wear}\big\|w-w'\big\|$$

当 $d_H(h,h')\le \rho_H$ 时称两实例为 $\rho_H$-等价，记 $h \sim_{\rho_H} h'$。清单带哈希链：$\mathrm{hash}(h)$ 覆盖所有字段与父版本哈希，任何篡改可检测。

### 定义 59（车队动力学语料 FDC）

**车队动力学语料** 为带硬件条件与来源证明的分布式转移集合：

$$\mathcal{D}_{fleet} = \big\{ (s_i, a_i, s'_i, h_i, \mu_i, \mathrm{proof}_i) \big\}_{i=1}^{N_f}$$

其中 $\mu_i$ 为来源/信任元数据（实验室 ID、时间、隐私预算、协议版本），$\mathrm{proof}_i$ 为供方对清单与采样的签名。支持差分隐私补贴与按硬件簇的联邦统计；定义硬件覆盖半径：

$$\rho_{cov}(\mathcal{D}_{fleet}) = \sup_{h \in \mathcal{H}_{target}} \min_{i: \exists (s,a,s',h)} d_H(h, h_i)$$

### 定义 60（车队条件化世界模型 Fleet-SCWM）

在 R6 的 SCWM-HT 上增加硬件适配器 $\Delta f_{hw}$：

$$f_\theta^{fleet}(s' \mid s, a, h) = f_{base}(s,a) + \Delta f_{(o_e,k_m)}(s,a,\phi_e^{force}) + \Delta f_{sub}(s,a,sub) + \gamma\big(d_H(h,h_{ref})\big)\,\Delta f_{hw}(\phi_H(h), s, a)$$

其中 $\gamma(d)=\exp(-d/\rho_H)$ 为距离门控，$h_{ref}$ 为当前近邻实例；训练目标在 $\mathcal{D}_{demo}\cup\mathcal{D}_{on}\cup\mathcal{D}_{fleet}$ 上联合，硬件适配器仅拟合残差，跨实例先验按 $d_H$ 加权。

### 定义 61（Sim2Real Gap 的分解）

将真实分布与仿真分布的差距分解到车队真值：

$$W_1(P_{real}, P_{sim}) \le \underbrace{W_1(P_{real}, P_{fleet})}_{\text{车队覆盖残差}} + \underbrace{W_1(P_{fleet}, P_{sim})}_{\text{仿真-车队偏差}}$$

在覆盖半径 $\rho_{cov}$ 与 $N_f$ 条件下，第一项由覆盖与样本量控制；第二项成为可被跨实例数据直接校准的量，而非只能"相信仿真器"。这为 R6 的硬天花板提供了**可测量的缓解路径**。

### 定义 62（预注册声明对象 PCO）

一条研究**预注册声明**为元组：

$$C = \big(\mathrm{id},\, H,\, m,\, c,\, \Delta,\, \mathrm{hash}(\pi),\, \mathcal{P}_{seed},\, \mathcal{A}_{plan},\, t_0,\, \mathrm{commit}_{prior}\big)$$

其中 $H$ 为可证伪假设，$m$ 为指标（取自 CMS 或复制指标），$c$ 为对照基线，$\Delta$ 为非劣效/效应边界，$\pi$ 为评测协议，$\mathcal{A}_{plan}$ 为预先声明的分析计划。声明在实验运行**之前**提交，得到承诺哈希：

$$\mathrm{commit}(C) = \mathrm{HASH}\big(C \,\|\, \mathrm{commit}_{prev}\big)$$

声明状态机：registered → running → {supported, refuted, underpowered, superseded}。所有状态变更写入只追加证据账本（append-only ledger），不可回改。

### 定义 63（制品包与复制评分）

**制品包**：

$$AP = \big(\mathrm{code\_commit},\, \mathrm{env\_lock},\, h,\, \pi_{sim},\, \mathcal{P}_{seed},\, \mathcal{A}_{plan},\, \mathrm{cert}\big)$$

要求一键重放（one-click replay）且输出可校验证书 $\mathrm{cert}$。独立实验室 $\ell$ 对声明 $C$ 的**复制成功指示**：

$$R_\ell(C) = \mathbb{1}\big[\, \mathrm{sign}(\hat\theta_\ell)=\mathrm{sign}(\hat\theta_0) \,\wedge\, \mathrm{CI}_\ell \cap \mathrm{CI}_0 \neq \varnothing \,\wedge\, \text{效应落在等价边界 }\Delta\text{ 内} \big]$$

**复制评分** $R_{score}(C) = \frac{1}{L}\sum_{\ell=1}^{L} R_\ell(C)$（跨 $L$ 个独立实验室/硬件实例），并定义 **制品完备度** $A_{comp}(C)$ 与 **声明-代码覆盖度** $A_{cov}(C)$。

### 定义 64（红队反例挑战）

任意第三方可提交**反例挑战** $z=(scenario, h', \mathcal{P}_{seed}, \text{expected failure})$；系统在声明的协议下重放，若在预注册的判定规则下产生与声明冲突的显著结果，则声明状态更新为 refuted/superseded，并将该场景纳入下一轮基准与主动采集目标。

## 当前最大风险

**制度性开销与参与度不足的共谋**：开源硬件清单/预注册/制品包/复制评分要求社区持续贡献带校准与来源证明的真实数据并执行独立复制；若硬件文档质量参差、隐私/校准成本高、外部实验室无激励，则 $\mathcal{D}_{fleet}$ 覆盖稀疏、$R_{score}$ 样本不足，R7 会退化为"更繁琐但仍自说自话的 R6"，Sim2Real 上限并未真正突破。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 1. 符号定义总表（本轮新增）

| 符号 | 含义 | 来源 |
|------|------|------|
| $h = (\mathrm{BOM},\mathrm{fw},\mathrm{act},\mathrm{sen},\theta_{cal},\mathrm{tol},w,\mathrm{prov})$ | 开源硬件清单（OHM） | 定义 58 |
| $d_H(h,h')$ | 硬件距离（特征嵌入 + 校准差 + 磨损差） | 定义 58 |
| $\rho_H$ | 硬件等价半径（距离门控尺度） | 定义 58 |
| $\mathcal{D}_{fleet}=\{(s_i,a_i,s'_i,h_i,\mu_i,\mathrm{proof}_i)\}$ | 车队动力学语料（FDC） | 定义 59 |
| $\rho_{cov}(\mathcal{D}_{fleet})$ | 目标硬件空间上的车队覆盖半径 | 定义 59 |
| $f_\theta^{fleet}(s'\mid s,a,h)$ | 硬件条件化世界模型（Fleet-SCWM） | 定义 60 |
| $\Delta f_{hw}$ | 硬件残差适配器（低秩，由 $d_H$ 门控） | 定义 60 |
| $C=(\mathrm{id},H,m,c,\Delta,\mathrm{hash}(\pi),\mathcal{P}_{seed},\mathcal{A}_{plan},t_0,\mathrm{commit}_{prior})$ | 预注册声明对象（PCO） | 定义 62 |
| $\mathrm{commit}(C)$ | 链式承诺哈希（只追加证据账本） | 定义 62 |
| $AP$ | 制品包（代码/环境/硬件清单/协议/种子/分析脚本/证书） | 定义 63 |
| $R_\ell(C), R_{score}(C)$ | 独立实验室复制成功指示 / 复制评分 | 定义 63 |
| $A_{comp}, A_{cov}$ | 制品完备度 / 声明-代码覆盖度 | 定义 63 |
| $z=(scenario,h',\mathcal{P}_{seed},\text{expected failure})$ | 红队反例挑战 | 定义 64 |

继承符号：R6 的 $\mathcal{T},\rho_{pre},\rho_{post},\beta,\gamma,\delta,\mathcal{M},\mathcal{M}_{agg},\mathcal{B},\Delta f_{sub},f_\theta^{HT},W_1$，以及 R5 的 $\mathcal{W}_\theta,s_t,g,Q_{grasp},\hat P,\kappa,B_{energy},F_{succ},D_{wm},\tau_{dis}$ 等均沿用前轮定义，含义不变。

## 2. 算法步骤（R7-CFV-SR 协议）

### 阶段 M：开源硬件接入与车队语料构建（离线/半在线）

**步骤 1：硬件清单登记与校验**
```
输入：硬件设计仓库 URL、CAD/BOM、固件、出厂/现场校准数据
1. 生成 OHM 对象 h：
   - BOM + CAD 哈希（来自 git commit）
   - fw = SHA256(固件镜像)
   - act/sen = 执行器/传感器模型（辨识或供应商参数 + 误差带）
   - θ_cal = 标定参数（关节零点、相机内外参、力传感器偏置、摩擦系数区间）
   - tol = 制造/装配公差区间；w = 磨损指标（累计里程、背隙、温升统计）
   - prov = (父版本哈希, 实验室 ID 公钥, 时间戳)
2. 运行清单完整性校验：字段齐全、量纲一致、哈希链连续
3. 无效 → 拒绝入库并返回缺失字段；有效 → 写入清单注册表
```

**步骤 2：带来源证明的数据贡献与隐私保护**
```
输入：本实例轨迹 (s,a,s',h)、共享策略（联邦统计 / 原始数据 / 特征摘要）
1. 对每条转移附加 proof = Sign_lab(hash(h) || hash(s,a,s') || timestamp)
2. 隐私处理：选（a）原始转移脱敏授权上传；（b）差分隐私加噪统计；（c）仅上传梯度/摘要
3. 记录 μ = (lab_id, dp_epsilon, protocol_version, hardware_cluster)
4. 写入 D_fleet（只追加）；更新覆盖半径 ρ_cov 与各硬件簇样本计数
```

**步骤 3：车队覆盖感知的数据采集调度（承 R1 调度思想）**
```
输入：目标部署硬件集合 H_target，当前 D_fleet，预算 B_acq
1. 计算每台可用实例/场景对声明不确定性的边际收益：
   ΔU = 信息增益(声明 C 的 CI 宽度下降) + λ_HW · 覆盖空缺填补量
2. 在能量/时间预算约束下用贪心次模调度选实例集合
3. 通过社区任务/远程征集执行采集，失败则回退最近 rho_H-等价实例
```

### 阶段 N：预注册声明与制品包（实验前强制门）

**步骤 4：声明登记**
```
输入：假设 H、指标 m、基线 c、边界 Δ、协议 π、种子集 P_seed、分析计划 A_plan
1. 冻结协议与超参：计算 hash(π)，禁止登记后修改
2. 校验指标/基线/种子/边界齐全且可计算
3. 生成 commit = HASH(C || commit_prev)，追加至证据账本
4. 输出 claim_id 与状态 registered
```

**步骤 5：制品包生成与一键重放验证**
```
输入：code_commit、env_lock、h、π_sim、P_seed、A_plan
1. 打包为容器/可复现环境 AP
2. 在干净环境执行 one-click replay，产出 cert（含全部 CMS 向量与聚合结果哈希）
3. 校验 cert 与声明中的 m/口径一致；不一致 → 标记 invalid，禁止进入 running
```

### 阶段 O：车队条件化世界模型与跨硬件迁移

**步骤 6：Fleet-SCWM 训练与硬件适配器精化**
```
输入：D_demo ∪ D_on ∪ D_fleet
1. 共享骨干 f_base + 因果边残差 Δf_edge + 子任务适配器 Δf_sub 继承 R6
2. 对硬件簇注册低秩适配器 Δf_hw；按 d_H 加权选择近邻实例预训练/迁移
3. 前向：f = f_base + Δf_edge + Δf_sub + γ(d_H) · Δf_hw(φ_H(h), s, a)
4. 损失：L = ||s' − f||_W² + λ_reg ||Δf_hw||² + λ_HW · 跨实例一致性正则
5. 部署到新硬件 h_new：若 min_i d_H(h_new,h_i) ≤ ρ_H，直接门控迁移；
   否则触发覆盖感知采集并微调 Δf_hw
```

**步骤 7：声明驱动的运行时监控与漂移反馈**
```
每控制步（控制线程，60Hz）：
1. 读取计划缓存 (a_t, sub_t, h)
2. MPC 求解沿用 R6，V_W 调用 Fleet-SCWM（增加 h 条件）
3. 监控：(a) 预测残差按硬件聚类；(b) D_wm 分歧；(c) 实际能耗 vs 估计
4. 若某硬件簇误差显著上升 / 磨损 w 超阈值 → 生成 drift 事件，
   记入证据账本并触发弱硬件簇的再校准/再采集
```

### 阶段 P：红队挑战、独立复制与声明生命周期

**步骤 8：外部复制执行**
```
输入：声明 C、制品包 AP、复制实验室/硬件实例 ℓ
1. 复制方用自身 h_ℓ 与环境运行 AP（可先做 d_H 对齐检查）
2. 计算 R_ℓ(C)（同号 + CI 相容 + 落在等价边界 Δ 内）
3. 回传签名结果；系统聚合 R_score(C)，更新声明状态（supported/refuted/underpowered）
4. 记录复制失败原因（环境/硬件差异/协议违例），供下一轮改进
```

**步骤 9：红队反例挑战处理**
```
输入：挑战 z = (scenario, h', P_seed, expected_failure)
1. 校验挑战符合预注册协议 π；若为协议外新场景，记为 extension 而非直接 refuted
2. 在对应硬件实例/仿真上运行声明协议
3. 若统计显著冲突且通过预注册判定规则 → 声明置 refuted/superseded
4. 无论结果，场景写入覆盖空缺清单与下一轮 BSP 压力测试集
```

**步骤 10：可审计 Leaderboard 更新**
```
输入：各声明的 CMS 聚合 + R_score + A_comp + A_cov + 证据账本
1. 综合评分 𝓜_agg^{R7} = 𝓜_agg^{R6} + λ_rep · R_score + λ_art · (A_comp + A_cov)
2. 仅纳入已预注册且制品包可重放的条目；未复制条目标注 replication=none
3. 所有条目附带 commit 哈希与账本高度，支持第三方审计
```

## 3. Python 实现增量

在 R6 产物 (22)–(26) 基础上，本轮新增 **硬件清单与距离**、**车队语料与来源链**、**预注册声明登记与证据账本**、**Fleet-SCWM 硬件适配器**、**复制/挑战/制品包引擎** 五个维度。

### (27) 开源硬件清单与硬件距离

```python
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple
import hashlib, json, math, time
import numpy as np

@dataclass
class OpenHardwareManifest:
    """OHM：开源硬件清单（定义 58）"""
    instance_id: str
    bom_hash: str
    fw_hash: str
    act_model: Dict[str, List[float]]       # 如 {"dof":..., "tau_max":[...]}
    sen_model: Dict[str, List[float]]       # 如 {"force_bias":[...], "noise_std":[...]}
    calib: List[float]                      # θ_cal（展平标定参数）
    tolerance: List[float]                  # 公差区间宽度
    wear: float                             # 磨损指标 w
    provenance: Dict[str, str] = field(default_factory=dict)
    parent_hash: Optional[str] = None

    def body_dict(self) -> Dict:
        d = asdict(self)
        d.pop("parent_hash", None)
        return d

    def content_hash(self) -> str:
        payload = json.dumps(self.body_dict(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def chain_hash(self) -> str:
        payload = (self.parent_hash or "") + self.content_hash()
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def validate(self) -> Tuple[bool, List[str]]:
        errs = []
        for name, val in [("bom_hash", self.bom_hash), ("fw_hash", self.fw_hash)]:
            if not isinstance(val, str) or len(val) < 16:
                errs.append(f"{name} 缺失或过短")
        if not self.calib:
            errs.append("calib 为空")
        if self.wear < 0.0:
            errs.append("wear 必须非负")
        if not self.provenance.get("lab_id") or not self.provenance.get("timestamp"):
            errs.append("provenance 缺少 lab_id/timestamp")
        return (len(errs) == 0, errs)

    def feature_embedding(self) -> np.ndarray:
        """φ_H(h)：校准参数 + 执行器/传感器关键统计 + 磨损"""
        cal = np.asarray(self.calib, dtype=float).ravel()
        extra = [self.wear]
        for k in ("tau_max", "dof"):
            if k in self.act_model:
                v = self.act_model[k]
                extra.append(float(np.mean(v)) if isinstance(v, list) else float(v))
        for k in ("noise_std", "force_bias"):
            if k in self.sen_model:
                v = self.sen_model[k]
                extra.append(float(np.mean(v)) if isinstance(v, list) else float(v))
        return np.concatenate([cal, np.asarray(extra, dtype=float)])

def hardware_distance(h1: OpenHardwareManifest, h2: OpenHardwareManifest,
                      lam_cal: float = 0.5, lam_wear: float = 0.5) -> float:
    """d_H(h1,h2)：特征差异 + 校准差 + 磨损差（定义 58）"""
    e1, e2 = h1.feature_embedding(), h2.feature_embedding()
    n = min(len(e1), len(e2))
    if n == 0:
        return float("inf")
    feat_l1 = float(np.abs(e1[:n] - e2[:n]).sum())
    cal1 = np.asarray(h1.calib, dtype=float).ravel()
    cal2 = np.asarray(h2.calib, dtype=float).ravel()
    m = min(len(cal1), len(cal2))
    cal_diff = float(np.abs(cal1[:m] - cal2[:m]).sum()) if m else 0.0
    wear_diff = abs(h1.wear - h2.wear)
    return feat_l1 + lam_cal * cal_diff + lam_wear * wear_diff

def is_equiv(h1, h2, rho_H: float) -> bool:
    return hardware_distance(h1, h2) <= rho_H
```

### (28) 车队动力学语料与只追加来源链

```python
class FleetDynamicsCorpus:
    """FDC：带硬件条件与来源证明的转移语料（定义 59）"""
    def __init__(self):
        self.transitions: List[Dict] = []
        self.manifests: Dict[str, OpenHardwareManifest] = {}
        self.chain_tip: str = "0" * 64

    def register_manifest(self, h: OpenHardwareManifest) -> Tuple[bool, List[str]]:
        ok, errs = h.validate()
        if not ok:
            return False, errs
        self.manifests[h.instance_id] = h
        return True, []

    def _append_hash(self, prev: str, record: Dict) -> str:
        payload = json.dumps(record, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()

    def add_transition(self, s, a, s_next, h: OpenHardwareManifest,
                       mu: Dict, proof: Optional[str] = None) -> str:
        rec = {
            "s": np.asarray(s, dtype=float).tolist(),
            "a": np.asarray(a, dtype=float).tolist(),
            "s_next": np.asarray(s_next, dtype=float).tolist(),
            "h_id": h.instance_id,
            "h_hash": h.chain_hash(),
            "mu": mu,
            "proof": proof or "",
            "ts": time.time(),
            "prev": self.chain_tip,
        }
        digest = self._append_hash(self.chain_tip, rec)
        rec["digest"] = digest
        self.transitions.append(rec)
        self.chain_tip = digest
        return digest

    def verify_chain(self) -> bool:
        prev = "0" * 64
        for rec in self.transitions:
            body = {k: v for k, v in rec.items() if k != "digest"}
            if body.get("prev") != prev:
                return False
            digest = self._append_hash(prev, body)
            if digest != rec.get("digest"):
                return False
            prev = digest
        return prev == self.chain_tip

    def coverage_radius(self, target_manifests: List[OpenHardwareManifest]) -> float:
        """ρ_cov：目标硬件集合到已覆盖实例的最小距离上确界（定义 59）"""
        seen = {r["h_id"] for r in self.transitions}
        covered = [self.manifests[i] for i in seen if i in self.manifests]
        if not covered:
            return float("inf")
        worst = 0.0
        for ht in target_manifests:
            dmin = min(hardware_distance(ht, hc) for hc in covered)
            worst = max(worst, dmin)
        return worst

    def cluster_transitions(self, rho_H: float) -> Dict[str, List[Dict]]:
        """按硬件簇（贪心代表元）分组，供各簇统计/训练"""
        clusters: Dict[str, List[Dict]] = {}
        reps: List[OpenHardwareManifest] = []
        for rec in self.transitions:
            h = self.manifests.get(rec["h_id"])
            if h is None:
                continue
            assigned = None
            for rep in reps:
                if hardware_distance(h, rep) <= rho_H:
                    assigned = rep.instance_id
                    break
            if assigned is None:
                reps.append(h)
                assigned = h.instance_id
            clusters.setdefault(assigned, []).append(rec)
        return clusters
```

### (29) 预注册声明登记与只追加证据账本

```python
class ClaimRegistry:
    """PCO 注册表 + 链式承诺 + 状态机（定义 62）"""
    VALID_STATUS = {"registered", "running", "supported", "refuted",
                    "underpowered", "superseded"}

    def __init__(self):
        self.claims: Dict[str, Dict] = {}
        self.ledger: List[Dict] = []
        self.commit_tip: str = "0" * 64

    def _commit(self, claim: Dict) -> str:
        payload = json.dumps(claim, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256((self.commit_tip + payload).encode("utf-8")).hexdigest()

    def register(self, claim_id: str, hypothesis: str, metric: str,
                 comparator: str, margin: float, protocol: Dict,
                 seeds: List[int], analysis_plan: Dict) -> Tuple[bool, str]:
        if claim_id in self.claims:
            return False, f"声明 {claim_id} 已存在"
        required = [hypothesis, metric, comparator, protocol, analysis_plan]
        if any(x is None or x == "" for x in required):
            return False, "声明字段不完整"
        proto_hash = hashlib.sha256(
            json.dumps(protocol, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()
        claim = {
            "id": claim_id, "H": hypothesis, "m": metric, "c": comparator,
            "delta": float(margin), "protocol_hash": proto_hash,
            "seeds": list(seeds), "analysis_plan": analysis_plan,
            "t0": time.time(), "commit_prior": self.commit_tip,
            "status": "registered",
        }
        delta = self._commit(claim)
        claim["commit"] = delta
        self.claims[claim_id] = claim
        self.ledger.append({"type": "register", "claim_id": claim_id,
                            "commit": delta, "ts": claim["t0"]})
        self.commit_tip = delta
        return True, delta

    def transition(self, claim_id: str, new_status: str, evidence: Dict) -> bool:
        if claim_id not in self.claims or new_status not in self.VALID_STATUS:
            return False
        claim = self.claims[claim_id]
        claim["status"] = new_status
        entry = {"type": "transition", "claim_id": claim_id,
                 "status": new_status, "evidence": evidence,
                 "prev": self.commit_tip, "ts": time.time()}
        digest = self._commit(entry)
        entry["commit"] = digest
        self.ledger.append(entry)
        self.commit_tip = digest
        return True

    def verify_ledger(self) -> bool:
        prev = "0" * 64
        for i, entry in enumerate(self.ledger):
            body = {k: v for k, v in entry.items() if k != "commit"}
            payload = json.dumps(body, sort_keys=True, ensure_ascii=False)
            digest = hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()
            if digest != entry.get("commit"):
                return False
            prev = digest
        return prev == self.commit_tip
```

### (30) Fleet-SCWM：硬件适配器与距离门控

```python
import torch
import torch.nn as nn

class HardwareAdapter(nn.Module):
    """Δf_hw：低秩硬件残差适配器（定义 60）"""
    def __init__(self, hw_dim: int, state_dim: int, action_dim: int,
                 rank: int = 8):
        super().__init__()
        in_dim = hw_dim + state_dim + action_dim
        self.down = nn.Linear(in_dim, rank, bias=False)
        self.up = nn.Linear(rank, state_dim, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, hw_feat: torch.Tensor, s: torch.Tensor,
                a: torch.Tensor) -> torch.Tensor:
        x = torch.cat([hw_feat, s, a], dim=-1)
        return self.up(torch.relu(self.down(x)))

class FleetWorldModel(nn.Module):
    """Fleet-SCWM：在 R6 SCWM-HT 上叠加硬件条件化（定义 60）"""
    def __init__(self, base_model, state_dim: int, action_dim: int,
                 hw_dim: int, rank: int = 8, rho_H: float = 1.0):
        super().__init__()
        self.base = base_model                 # R6 FactorizedWorldModelHT
        self.rho_H = rho_H
        self.state_dim, self.action_dim = state_dim, action_dim
        self.hw_dim = hw_dim
        self.hw_adapters = nn.ModuleDict()

    def register_hardware(self, cluster_id: str):
        if cluster_id not in self.hw_adapters:
            self.hw_adapters[cluster_id] = HardwareAdapter(
                self.hw_dim, self.state_dim, self.action_dim, rank=8)

    def step(self, s, a, hw_feat: torch.Tensor, hw_distance: float,
             body_id: str, skill_id: str, sub_id: str = None,
             cluster_id: str = "default", member: int = 0) -> torch.Tensor:
        nxt = self.base.step(s, a, body_id, skill_id, sub_id, member)
        if cluster_id in self.hw_adapters:
            gate = math.exp(-float(hw_distance) / max(self.rho_H, 1e-6))
            delta = self.hw_adapters[cluster_id](hw_feat, s, a)
            nxt = nxt + gate * delta
        return nxt

    def train_hw_adapter(self, cluster_id: str, batch: Dict[str, torch.Tensor],
                         lr: float = 1e-4, steps: int = 300) -> List[float]:
        self.register_hardware(cluster_id)
        adapter = self.hw_adapters[cluster_id]
        opt = torch.optim.Adam(adapter.parameters(), lr=lr)
        losses = []
        for _ in range(steps):
            opt.zero_grad()
            pred = self.base.step(batch["s"], batch["a"],
                                  batch["body_id"], batch["skill_id"],
                                  batch.get("sub_id"), batch.get("member", 0))
            pred = pred + adapter(batch["hw_feat"], batch["s"], batch["a"])
            loss = ((pred - batch["s_next"]) ** 2).mean()
            loss.backward()
            opt.step()
            losses.append(float(loss.item()))
        return losses
```

### (31) 制品包、复制评分与红队挑战引擎

```python
import subprocess, tempfile, shutil
from pathlib import Path

class ArtifactPackageBuilder:
    """AP：可一键重放的制品包（定义 63）"""
    def __init__(self, code_commit: str, env_lock: Path, manifest_file: Path,
                 protocol_hash: str, seeds: List[int], analysis_script: Path):
        self.code_commit = code_commit
        self.env_lock = Path(env_lock)
        self.manifest_file = Path(manifest_file)
        self.protocol_hash = protocol_hash
        self.seeds = list(seeds)
        self.analysis_script = Path(analysis_script)

    def completeness_score(self) -> float:
        checks = [bool(self.code_commit), self.env_lock.exists(),
                  self.manifest_file.exists(), bool(self.protocol_hash),
                  len(self.seeds) > 0, self.analysis_script.exists()]
        return sum(checks) / len(checks)

    def replay(self, cmd: List[str], workdir: Path) -> Dict:
        """在干净环境中执行并生成证书（简化实现）"""
        proc = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True)
        cert = {
            "code_commit": self.code_commit,
            "protocol_hash": self.protocol_hash,
            "seeds": self.seeds,
            "returncode": proc.returncode,
            "stdout_sha256": hashlib.sha256(proc.stdout.encode()).hexdigest(),
            "stderr_sha256": hashlib.sha256(proc.stderr.encode()).hexdigest(),
        }
        cert["cert_hash"] = hashlib.sha256(
            json.dumps(cert, sort_keys=True).encode()).hexdigest()
        return cert

    def coverage_score(self, claim_ids: List[str],
                       test_ids: List[str]) -> float:
        if not claim_ids:
            return 0.0
        covered = len(set(claim_ids) & set(test_ids))
        return covered / len(claim_ids)

class ReplicationEngine:
    """复制评分与挑战处理（定义 63–64）"""
    def __init__(self, registry: ClaimRegistry):
        self.registry = registry
        self.replications: Dict[str, List[Dict]] = {}
        self.challenges: List[Dict] = []

    def add_replication(self, claim_id: str, lab_id: str,
                        effect: float, ci: Tuple[float, float],
                        ref_effect: float, ref_ci: Tuple[float, float],
                        margin: float, hardware_distance_val: float = 0.0) -> bool:
        same_sign = (effect == 0 and ref_effect == 0) or (effect * ref_effect > 0)
        ci_overlap = not (ci[1] < ref_ci[0] or ref_ci[1] < ci[0])
        within_margin = abs(effect - ref_effect) <= margin
        success = bool(same_sign and ci_overlap and within_margin)
        rec = {"lab_id": lab_id, "effect": effect, "ci": list(ci),
               "same_sign": same_sign, "ci_overlap": ci_overlap,
               "within_margin": within_margin, "success": success,
               "hardware_distance": hardware_distance_val}
        self.replications.setdefault(claim_id, []).append(rec)
        self._refresh_status(claim_id)
        return success

    def replication_score(self, claim_id: str) -> float:
        recs = self.replications.get(claim_id, [])
        if not recs:
            return 0.0
        return sum(1.0 for r in recs if r["success"]) / len(recs)

    def _refresh_status(self, claim_id: str):
        recs = self.replications.get(claim_id, [])
        if not recs:
            return
        successes = sum(r["success"] for r in recs)
        if successes == len(recs):
            status = "supported"
        elif successes == 0 and len(recs) >= 2:
            status = "refuted"
        elif len(recs) < 2:
            status = "underpowered"
        else:
            status = "underpowered"
        self.registry.transition(claim_id, status,
                                 {"n_rep": len(recs), "n_success": successes})

    def submit_challenge(self, claim_id: str, scenario: Dict,
                         h_prime: OpenHardwareManifest, seeds: List[int],
                         expected_failure: str,
                         observed_conflict: bool) -> Dict:
        rec = {"claim_id": claim_id, "scenario": scenario,
               "h_prime": h_prime.instance_id, "seeds": list(seeds),
               "expected_failure": expected_failure,
               "observed_conflict": bool(observed_conflict),
               "ts": time.time()}
        self.challenges.append(rec)
        if observed_conflict:
            self.registry.transition(claim_id, "refuted", rec)
        return rec
```

## 4. 复杂度分析（增量）

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| OHM 校验与哈希 | O(|C|) 单次 | O(|C|) |
| 硬件距离计算 | O(d_cal + d_feat) | O(1) |
| FDC 追加与哈希链 | O(d_z + d_a) / 条 | O(N_f · (d_z+d_a)) |
| 覆盖半径计算（目标集 T，已覆盖 M） | O(|T|·M·d_H) | O(|T|) |
| Fleet-SCWM 单步前向（+Δf_hw） | O(d_z(d_z+d_a) + E_edge·... + d_H·r) | O(E_edge·... + |C_hw|·r·d_z) |
| 硬件适配器训练 | O(steps · batch · (d_hw+d_z+d_a)·r) | O(r·d_z) |
| 声明登记/状态迁移 | O(|C|) 单次（含哈希） | O(|C|) 账本 |
| 账本校验 | O(N_ledger · |C|) | O(1) |
| 复制评分/挑战处理 | O(L) / 次 | O(L) |

典型设置：硬件簇数 $|C_{hw}| \le 20$，适配器秩 $r=8$，$d_z=64$：单适配器约 $8(80+64)\approx 1.2$k 参数，全部适配器 $< 25$k 参数，远低于 R6 的子任务适配器总量；控制回路增加一次 $\Delta f_{hw}$ 前向 $<0.03$ms，总延迟 **13.6ms → 13.63ms**，仍在 15ms 预算内。

## 5. 正确性论证（新增引理）

**引理 44（OHM 与语料来源链的防篡改）** 设哈希函数为抗碰撞，若 OHM 清单被修改任一字段或 FDC 中任一转移被删改/重排，则 `verify_chain` 或 `chain_hash` 校验以压倒性概率失败。
**证明**：OHM 的内容哈希覆盖全部字段，链哈希链接父版本；FDC 中每条记录含 `prev` 前驱摘要与自身 `digest`，逐条重算哈希即检验顺序与完整性；抗碰撞性保证篡改不可忽略概率地通过。∎

**引理 45（硬件适配器的簇间参数隔离）** 在 Fleet-SCWM 中，冻结 $f_{base},\Delta f_{edge},\Delta f_{sub}$，仅训练硬件簇 $c$ 的 $\Delta f_{hw,c}$，则对任意其他硬件簇 $c'\neq c$，其转移函数逐点不变。
**证明**：$f^{fleet}(\cdot,h_{c'})=f_{base}+\Delta f_{edge}+\Delta f_{sub}+\gamma(d_{H}(h_{c'}))\Delta f_{hw,c'}$，训练仅更新 $\Delta f_{hw,c}$ 的参数，$c'$ 的适配器冻结，故不变。∎

**引理 46（预注册+全量记账对选择性报告的抑制）** 若所有被检验的假设都在运行前登记且状态迁移仅通过账本追加，则事后新增指标、修改边界或隐藏失败声明的行为在审计下可检测；在闭合检验族上配合 Holm-Bonferroni 校正，族错误率满足 FWER ≤ α。
**证明**：登记承诺哈希与实验后分析计划的哈希不一致即暴露修改；链式账本保证历史不可回改；闭合族上 R6 引理 42 的多重校正结论直接适用。∎

**引理 47（车队覆盖对 Sim2Real 差距的收缩）** 在定义 61 的分解下，若目标硬件 $h$ 落在 $\rho_H$-等价覆盖内且该簇有 $N_c$ 条独立转移样本，则 $W_1(P_{real},P_{fleet}) \le L_H \rho_{cov} + O(\sqrt{\log(1/\delta)/N_c})$，其中 $L_H$ 为转移分布的硬件 Lipschitz 常数。
**证明**：由三角不等式与覆盖半径定义，最近的 $\rho_{cov}$-近邻实例的经验分布以 Lipschitz 项与有限样本项逼近目标分布；后者由经验过程集中不等式给出。∎

**定理（R7 的声明可信度与成功率下界）** 在 R6 定理条件（A13–A18）基础上，加入：
- (A19) 每条公开性能声明均预注册且制品包完备（$A_{comp}=1$），外部复制实验室数 $L\ge 2$；
- (A20) 硬件适配器族误差 $\|\Delta f_{hw}-\Delta f_{hw}^*\| \le \epsilon_{hw}$，且目标硬件域 $\rho_{cov}$-覆盖于 $\mathcal{D}_{fleet}$；
- (A21) 红队挑战集与预注册判定规则满足可交换性假设，声明状态更新规则无偏。

则 R7-CFV-SR 的真实任务成功率与声明可信度满足：
$$S_{task}(R7) \ge \prod_{v \in V_{sem}} \Big(\hat Q_v^{fleet} - \epsilon_{sub} - \epsilon_{adapt} - \epsilon_{hw} - \sqrt{\tfrac{\ln(2K/\delta)}{2N}} - L_H\rho_{cov}\Big) - \text{Gap}_{sim\to fleet}$$
且对每条被 $L$ 个独立实验室复制的声明，$R_{score}(C)$ 以至少 $1-\exp(-2L\delta_{rep}^2)$ 的置信度不低于真实可复制概率 $\delta_{rep}$ 减去有限样本偏置。
**证明思路**：子任务成功率由 R6 下界叠加硬件适配器误差与覆盖残差（引理 47）；跨子任务串行成功取保守乘积；复制评分由 Hoeffding/Chernoff 集中不等式给出；声明生命周期由引理 46 控制审计有效性。∎

## 6. 实验设计（增量）

### 对照基线（在 B1–B27 基础上）
- B28 = R7 w/o Fleet（退回 R6 单实验室 SCWM-HT + CMS/BSP）
- B29 = R7 w/o PreReg（使用车队数据，但不预注册、允许事后选指标/边界）
- B30 = R7 w/o HW-Adapter（使用车队数据但无硬件条件化 Δf_hw，直接混合训练）
- B31 = R7 w/o Challenge（无红队/外部反例通道，仅内部回归门控）
- B32 = R7 w/o Artifact（有预注册声明但无制品包/一键重放，不可独立复现）
- B33 = R6-CFV-SR Full（上一轮完整方案，参照）
- **B34 = R7-CFV-SR Full（完整方案）**

### 实验任务（扩展）
- 沿用 R6 的 5 类本体、3 场景、13 任务 + 4 个长链任务
- **新增跨硬件实例评测**：同一开源硬件设计的 12 台制造/校准/磨损不同实例（含 4 台社区改版）
- **新增证据审计实验**：随机注入 10% 的"事后改指标/改边界/隐藏失败"行为，检验账本与审计日志的检出率
- **新增外部复制实验**：3 个独立实验室/硬件实例按制品包一键重放 5 条声明
- **新增红队挑战集**：社区提交 20 个对抗场景（极端摩擦、负载偏移、传感器偏置、磨损末期）

### 指标（扩展 R6 CMS）
- R6 全量 CMS（$S_{task}, FCR, \kappa, V_{budget}, L_{ctrl}, F_{exceed}, \Delta S_{cross}, W_1$）
- **复制评分** $R_{score}$、独立复制成功率、CI 重合率
- **制品完备度** $A_{comp}$、声明-代码覆盖度 $A_{cov}$、一键重放成功率
- **硬件覆盖半径** $\rho_{cov}$、跨实例性能方差、硬件适配器样本效率
- **声明状态统计**：supported / refuted / underpowered 比例、挑战检出率、审计篡改检出率

### 实验预期结果（BSP + 车队真值，满电条件）

| 配置 | $S_{task}$ | $FCR$ | $\kappa$ | $L_{ctrl}^{P99}$ (ms) | $R_{score}$ | $A_{comp}$ | $\rho_{cov}$ | 挑战检出率 | 审计检出率 |
|------|-----------|-------|----------|----------------------|-------------|------------|--------------|------------|------------|
| B33 R6 Full | 0.82 | 0.89 | 1.18 | 13.60 | 0.00 | 0.45 | 1.42 | 0.30 | 0.00 |
| B28 w/o Fleet | 0.82 | 0.89 | 1.18 | 13.60 | 0.15 | 0.55 | 1.42 | 0.35 | 0.55 |
| B29 w/o PreReg | 0.84 | 0.88 | 1.20 | 13.61 | 0.25 | 0.50 | 0.82 | 0.25 | 0.10 |
| B30 w/o HW-Adapter | 0.79 | 0.84 | 1.24 | 13.61 | 0.45 | 0.70 | 0.80 | 0.55 | 0.85 |
| B31 w/o Challenge | 0.80 | 0.86 | 1.21 | 13.62 | 0.55 | 0.85 | 0.76 | 0.00 | 0.90 |
| B32 w/o Artifact | 0.83 | 0.88 | 1.19 | 13.60 | 0.20 | 0.35 | 0.78 | 0.50 | 0.60 |
| **B34 R7 Full** | **0.87** | **0.92** | **1.09** | **13.63** | **0.80** | **1.00** | **0.31** | **0.85** | **1.00** |

**关键观察**（预测）：
- **车队真值收缩 Gap**：B34 的目标硬件覆盖半径从 1.42 降至 0.31，跨实例性能方差下降约 45%，缓解 R6 的仿真保真度天花板；
- **预注册抑制 p-hacking**：B29（无预注册）表面 $S_{task}$ 甚至略高（0.84），但复制评分仅 0.25、审计篡改检出率仅 0.10，说明其"提升"包含选择偏差，不可信；
- **硬件适配器必要**：B30 混合所有车队数据但无 $\Delta f_{hw}$，跨实例方差大、$\kappa$ 偏高，验证硬件条件化残差的价值；
- **红队挑战暴露盲区**：B31 无外部挑战时审计检出率虽高但挑战检出率为 0，真实 OOD 失败被内部基准掩盖；
- **制品包是复制的前提**：B32 无制品包时复制评分仅 0.20，说明代码/环境/清单/种子的可复现封装不可省略；
- **延迟仍可控**：Fleet-SCWM 增加一次门控适配器前向，P99 为 13.63ms < 15ms 预算。

## 7. 本轮与 R6-CFV-SR 的增量对比

| 维度 | R6-CFV-SR | R7-CFV-SR（本轮） |
|------|-----------|-------------------|
| 真值来源 | 单实验室仿真 + 少量实机子集 | **开源硬件车队真值（FDC）** + 仿真，覆盖个体差异 |
| 硬件表征 | 仅本体类型 $o_e$ | **开源硬件清单 OHM + 硬件距离 $d_H$**，可版本化/可审计 |
| 世界模型 | SCWM-HT（子任务条件化） | **Fleet-SCWM**：增加距离门控硬件适配器 $\Delta f_{hw}$ |
| Sim2Real Gap | $W_1$ 量化，受仿真保真度锁死 | **分解为覆盖残差 + 仿真-车队偏差**，由车队真值主动收缩 |
| 评测制度 | 本实验室 BSP + 内部回归门控 | **预注册声明 PCO + 制品包 AP + 一键重放** |
| 证据管理 | 自报表格 | **链式承诺 + 只追加证据账本 + 声明状态机** |
| 外部验证 | 无 | **独立实验室复制评分 $R_{score}$ + 红队反例挑战** |
| Leaderboard | 内部生成 | **可审计 Leaderboard**：纳入复制评分、完备度、覆盖度 |
| 数据采集 | 本实验室定向补采 | **覆盖感知的车队调度**（承 R1 次模调度） |

## 8. 已知风险（增量）

承前各轮（择要）：接触相变建模误差、长视界误差复合、异步缓存陈旧、能耗表跨本体迁移、分歧门控触发率回摆、背包调度可行性脆弱、LLM 分解不可靠、契约谓词表达能力边界、仿真器保真度上限、适配器灾难性遗忘、实机采集成本非线性增长、统计功效边界。

本轮新增：
- **社区参与冷启动与数据质量异质性**：$\mathcal{D}_{fleet}$ 依赖外部贡献，早期覆盖稀疏；社区提交的清单/校准/轨迹质量参差，签名只能保证来源不可抵赖，不保证测量正确；
- **隐私与商业敏感性的张力**：原始轨迹/硬件细节可能泄露工艺或用户信息，差分隐私加噪或仅上传摘要会削弱数据价值并使 $\rho_{cov}$ 估计偏乐观；
- **预注册僵化与探索性研究的冲突**：预注册只能覆盖验证性实验，新发现常来自事后探索；过度严格的声明制度可能抑制合法探索或迫使研究者把探索包装为验证；
- **复制评分的统计与现实成本**：3 个独立实验室/硬件实例的复制仍昂贵；不同实验室在硬件距离较大的情况下复制失败可能误判为"声明不可靠"而非"硬件不匹配"；
- **红队挑战的可交换性假设可能违背**：恶意或低质量挑战可能污染声明状态，需信誉机制/质押，但激励机制本身可能被博弈；
- **账本膨胀与锚定可信度**：只追加账本随时间增长，本地哈希链无法防止"整条链被替换/分叉"，需外部时间戳/公证或分布式锚定。

## 9. 当前最大风险

**社区车队与外部复制的冷启动和激励失效共同架空制度层**：若开源硬件社区缺乏持续贡献带校准与来源证明的真实数据、且独立实验室没有动力按制品包执行复制与红队挑战，则 $\rho_{cov}$ 长期偏大、$R_{score}$ 样本不足，Fleet-SCWM 只能学到少数实例的动力学，R7 的预注册/复制/挑战制度会退化为昂贵的文书流程——这是本轮方案能否真正突破 R6 的 Sim2Real 天花板、而非停在"可审计的自娱自乐"的**最大风险**。
<!-- ARTIFACT:END -->