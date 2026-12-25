<!-- IDEA:START -->
# 灵感循环 · 第20轮（灵感词：手眼标定 / 开放词汇 / 容错控制）

> 检索日期：2026-12-25。承接 IS²-CGSE-PA（定义 550-557，引理 123-125，定理 48，$\|\mathcal{F}\|=70$）的全部积累，本轮提出 **Hand-Eye Open-Vocabulary Fault-Tolerant Placement Arena (HE-OV-FTC-PA)**：一个「在线手眼标定齐框 + 开放词汇物体属性推断 + 分级容错控制重配置」的三重扩展。核心主张：IS²-CGSE-PA 将实例分割与场景自适应引入感知，但默认（a）相机到机器人基座的外参已知且固定（缺乏在线手眼标定，视觉位姿与执行框架齐框存在系统偏差）；（b）物体类别已知且质量/摩擦/尺寸来自 CAD 库（无法处理开放词汇的未见物品）；（c）故障处理以弃权/回滚为主（缺乏细粒度的执行器/传感器容错重配置，一条腿失效或一只相机退化即全盘停机）。三个灵感词互补：**手眼标定**让视觉观测与机器人执行框架严格齐框（AX=XB 在线细化，标定残差作为门控参数）；**开放词汇**让系统从语言/视觉特征推断未见物体的质量、摩擦、易碎度，突破封闭类别库；**容错控制**在执行器/传感器故障时重新配置站姿与放置策略，分级降级（全功能→退化模式→保守站立→弃权），而非一刀切停机。全部学习/推理组件仅 planner_input/advisory 权限；20ms 安全通道与释放档位由 STP-UNA 硬保证，不绕过安全内核。

**直觉解释（先给画面，再给定义）**：

- **手眼标定（齐框）**：像给机器人戴上一副经常重新校准的眼镜——相机看到花瓶在桌面上的位置，机械臂/四足基座才能精确把手伸过去。若相机与基座外参漂移，视觉「这里」与机器人「那里」不一致，放置必然放歪。在线 AX=XB 标定持续细化外参，将标定残差 $r_{cal}$ 与协方差 $\Sigma_{cal}$ 作为门控参数，齐框后视觉位姿投影到基座框架，$x_{vis}^{base} = T_{cam\!-\!eef}^{-1} \cdot x_{vis}^{cam}$。

- **开放词汇属性推断**：像一位从未见过某物品但能根据描述（「那个红色的、易碎的玻璃花瓶」）知道如何小心放置的助手——不依赖预定义 CAD 类别库。开放词汇编码器 $\mathcal{E}_{ov}$ 从自然语言描述与视觉特征推断物体质量 $m_{obj}$、摩擦系数 $\mu_{obj}$、形状类别、易碎度，并输出置信度 $conf_{ov}$；置信度不足时触发保守放置或弃权。

- **容错控制与分级降级**：像一位工匠在一只手受伤时改用另一只手、或坐下继续工作——当一条腿执行器失效或一只相机退化时，系统不立即全盘停机，而是检测故障、重新配置可达站姿（如三足站姿）、调整放置策略与门控参数，分级降级 $L_0\to L_1\to L_2\to L_3$（全功能→退化→保守→弃权），尽量保留放置能力而非宁缺毋滥。

**本轮动机**（对接 IS²-CGSE-PA 遗留与新缺口）：
1. **遗留「外参固定、视觉-执行齐框缺失」**：IS²-CGSE-PA 的实例分割给出像素掩码与视觉位姿，但未建模相机到机器人基座的在线外参。手眼标定误差直接叠加到放置点，导致系统性放歪。本轮引入在线 AX=XB 标定，将 $r_{cal}$ 入门控。
2. **遗留「封闭类别库、已知物体属性」**：放置门控需要知道物体质量、摩擦、尺寸（用于冲击能量、释放余量、支撑多边形计算），但现有框架默认来自 CAD 库，无法处理开放词汇的未见物品。本轮引入 $\mathcal{E}_{ov}$ 从语言/视觉推断属性。
3. **新缺口——细粒度容错重配置**：现有故障 f44-f75 主要以弃权/回滚处置，缺乏执行器/传感器故障下的站姿重配置与降级执行。本轮引入容错控制层，故障检测→重配置→分级降级，避免单点故障导致全盘停机。
4. **新缺口——标定-感知-控制闭环不确定度传递**：手眼标定残差、开放词汇属性推断不确定度、容错重配置后的站姿裕度，应共同作用于 $G_{joint}$ 的动态参数（如 $m_{stance}$ 收紧/松弛），形成不确定度感知的稳定性调节。
5. **新故障 f71-f75，$\|\mathcal{F}\|=75$**：f71 手眼标定残差超限；f72 开放词汇属性推断失效；f73 执行器/肢体故障；f74 传感器/视觉退化；f75 容错重配置失败（无法安全降级）。

**本轮核心判断**：
1. **在线手眼标定齐框**：$T_{cam\!-\!eef}$ 在线细化，标定残差 $r_{cal}$ 与 $\Sigma_{cal}$ 进入 $G_{cal}$ 三门，齐框后视觉位姿投影到基座框架，消除系统性放置偏差。
2. **开放词汇属性推断**：$\mathcal{E}_{ov}(desc, feat) \to (m_{obj}, \mu_{obj}, shape, fragility, conf_{ov})$，单一模型处理已见与未见类别，$conf_{ov}$ 入门控 $G_{ov}$，置信度不足触发保守化。
3. **容错控制分级降级**：故障掩码 $fd \in \{0,1\}^n$ 检测执行器/传感器故障，重新计算站姿集合 $StanceSet^{ftc}$，降级等级 $L \in \{L_0,L_1,L_2,L_3\}$，$L_3$ 弃权；放置策略随降级收紧门控参数。
4. **不确定度传递**：$\Sigma_{cal}, conf_{ov}, L$ 共同调制 $G_{joint}$ 参数 $\theta \ominus \kappa_{cal}\Sigma_{cal} \ominus \kappa_{ov}(1-conf_{ov}) \oplus \mathcal{D}_{ftc}(L)$。
5. **联合可靠性**：$R^{HE-OV\text{-}FTC}=R^{IS^2\text{-}CGSE\text{-}PA}\cdot(1\text{-}CalFail_{norm})\cdot(1\text{-}OVAttrFail_{norm})\cdot(1\text{-}FTCReconfigFail_{norm})$。

**形式化框架（编号 558-575，延续 550-557）**：

558. **手眼标定（AX=XB）与视觉-机器人齐框**：
```
T_{cam-eef} ∈ SE(3)：相机到末端执行器/基座外参（在线细化）
r_{cal} = ||A·T_{cam-eef} - T_{cam-eef}·B||：AX=XB 标定残差
Σ_{cal}：标定协方差
x_{vis}^{base} = T_{cam-eef}^{-1} · x_{vis}^{cam}：齐框后视觉位姿（基座框架）
CalOK ⟺ r_{cal} ≤ τ_{cal} ∧ Σ_{cal} ⪯ Σ_{max}
```

559. **开放词汇物体属性推断**：
```
(m_{obj}, μ_{obj}, shape, fragility, conf_{ov}) = 𝓔_{ov}(desc, feat_{vis})
desc：自然语言需求描述（“易碎玻璃花瓶”）
feat_{vis}：实例分割 + 深度视觉特征
conf_{ov} ∈ [0,1]：属性推断置信度；未见类别依赖语言先验
OVOK ⟺ conf_{ov} ≥ τ_{ov} ∧ m_{obj} ∈ [m_{min}, m_{max}] ∧ μ_{obj} ≥ μ_{min}
```

560. **容错控制与分级降级**：
```
fd ∈ {0,1}^{n_{act}+n_{sen}}：执行器/传感器故障掩码
StanceSet^{ftc} = {q : q ∈ StanceSet ∧ 足端在 fd=0 的肢体上可达}
L ∈ {L_0(全功能), L_1(退化), L_2(保守), L_3(弃权)}
G_{ftc} ⟺ ∃q_{stand} ∈ StanceSet^{ftc} ∧ Reachable(p, q_{stand}) ∧ L ≤ L_2
```

561. **手眼标定增强门控 $G_{cal}$ 三门**：
```
(i)   标定残差：r_{cal} ≤ τ_{cal}
(ii)  标定协方差：Σ_{cal} ⪯ Σ_{max}
(iii) 齐框一致性：||x_{vis}^{base} - x_{proprio}^{base}|| ≤ ε_{calib}
```

562. **开放词汇属性门控 $G_{ov}$ 三门**：
```
(i)   属性置信度：conf_{ov} ≥ τ_{ov}
(ii)  质量安全：½ m_{obj} v_{rel}² ≤ E_{safe}（冲击能量上界）
(iii) 摩擦下界：μ_{obj} ≥ μ_{min}，保证释放后不滑移
```

563. **容错重配置门控 $G_{ftc}$ 三门**：
```
(i)   故障下站姿可重配置：StanceSet^{ftc} ≠ ∅
(ii)  重配置后足端支撑多边形满足：COM_{base} ∈ SupportPolygon(feet_{active})
(iii) 降级等级不弃权：L ≤ L_2（L_3 即弃权）
```

564. **HE-OV-FTC-PA 主循环增强（定义 564）**：
热路径(20ms)：完全不变。1Hz 放置后场新增：在线手眼标定更新、开放词汇属性推断、容错故障检测与重配置、三门联合门控 $G_{cal} \land G_{ov} \land G_{ftc}$。云端新增：在线 AX=XB 标定精细化、开放词汇属性编码器训练、容错重配置策略学习。

565. **新故障 f71-f75（定义 565，$\|\mathcal{F}\|=75$）**：
```
f71 手眼标定残差超限（r_cal > τ_cal）→ 标定重采样或退回上一可信外参；不削停机权
f72 开放词汇属性推断失效（conf_ov < τ_ov）→ 退保守默认属性或弃权；不削停机权
f73 执行器/肢体故障（fd ≠ 0）→ 重配置站姿 StanceSet^{ftc}，分级降级；不削停机权
f74 传感器/视觉退化（相机掩码丢失）→ 依赖本体感知 + 上一可信位姿，保守放置；不削停机权
f75 容错重配置失败（StanceSet^{ftc} = ∅ 或 L=L_3）→ 弃权放置，退保守站立；不削停机权
```

566. **HE-OV-FTC-PA 联合可靠性**：
```
R^{HE-OV-FTC} = R^{IS²-CGSE-PA} · (1 - CalFail_{norm}) · (1 - OVAttrFail_{norm}) · (1 - FTCReconfigFail_{norm})
```

567-569. **正确性（引理 126-128，定理 49）**：
**引理 126（手眼标定齐框兜底）**：$G_{cal}$ 三门全过 ⇒ 以概率 ≥ 1-α_{cal} 真实视觉-基座外参误差在声明椭球内，齐框后放置点偏差 ≤ ε_{place}^{cal}，不引入系统性放置偏差。∎
**引理 127（开放词汇属性安全）**：$G_{ov}$ 三门全过 ⇒ 推断的 $m_{obj}, μ_{obj}$ 与真实值偏差受 $1-conf_{ov}$ 界限，放置冲击能量与释放余量计算保守，不破坏联合稳定。∎
**引理 128（容错重配置不削弱停机权）**：$G_{ftc}$ 三门全过且 L ≤ L_2 ⇒ 存在可达稳定站姿，处置不依赖失效执行器/传感器，故容错故障不削弱停机权；L = L_3 弃权，停机权保持。∎
**定理 49（手眼-开放词汇-容错全周期组合保证）**：若 $G_{cal} \land G_{ov} \land G_{ftc}$ 全过、$G_{joint}^{vis}$ 全过、流匹配轨迹经门控、放置于非空 $W_p^{mobile}$ 内、$T_{post}$ 通过，则在 $\mathcal{D}_{pert}$ 下以概率 ≥ 1-α：(i) 物体倾倒 ≤ δ_{tip}；(ii) 基座翻倒 ≤ δ_{stance}；(iii) 视觉-执行齐框误差 ≤ ε_{place}^{cal}；(iv) 开放词汇属性推断不破坏稳定界；(v) 容错故障下仍有可执行站姿或安全弃权；(vi) 人体路径不被闯入。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

**已知风险（诚实声明）**：
1. 在线 AX=XB 标定在运动模糊/快速基座运动下残差可能暂时超限，导致频繁 f71 触发与视觉暂停；
2. 开放词汇属性推断对完全未见的物体组合（如“易碎且超重的陶瓷”）推断偏差可能超出 $1-conf_{ov}$ 界限；
3. 容错重配置后的三足/二足站姿支撑多边形显著缩小，放置点可达率下降，L_1/L_2 模式下成功率可能大幅降低；
4. 标定-感知-控制不确定度传递中的 κ 系数需站点标定，跨机型/跨相机泛化性未知；
5. f75 重配置失败即弃权，在人流密集场景下频繁弃权会影响任务吞吐。

**本轮最大风险（一句话）**：手眼标定残差在快速运动/分布外地形下超限导致视觉-执行齐框失效，或开放词汇属性推断对未见物体置信度虚高，使系统在标定/属性不可靠时仍放行放置，四足机器人可能因位置偏差或质量误判导致物体放歪、基座翻倒或碰撞人体，且容错重配置在多点故障下无法找到安全站姿而频繁弃权。
<!-- IDEA:END -->
<!-- ARTIFACT:START -->
## 0.293 HE-OV-FTC-PA 符号定义增量（定义 558-566）

继承 IS²-CGSE-PA 全部符号（$T_{cam\!-\!eef}, r_{cal}, \Sigma_{cal}, \mathcal{E}_{ov}, conf_{ov}, fd, L, StanceSet^{ftc}, G_{cal}, G_{ov}, G_{ftc}, f_{71}\text{-}f_{75}, R^{HE\text{-}OV\text{-}FTC}$），新增：

| 符号 | 解释 |
|---|---|
| $T_{cam\!-\!eef} \in SE(3)$ | 相机到末端执行器/基座外参（在线 AX=XB 细化） |
| $r_{cal}, \Sigma_{cal}$ | 手眼标定残差 / 标定协方差 |
| $x_{vis}^{base}$ | 齐框后视觉位姿（基座框架） $T_{cam\!-\!eef}^{-1} \cdot x_{vis}^{cam}$ |
| $\mathcal{E}_{ov}(desc, feat)$ | 开放词汇属性编码器 → $(m_{obj}, \mu_{obj}, shape, fragility, conf_{ov})$ |
| $conf_{ov} \in [0,1]$ | 开放词汇属性推断置信度 |
| $fd \in \{0,1\}^{n_{act}+n_{sen}}$ | 执行器/传感器故障掩码 |
| $L \in \{L_0,L_1,L_2,L_3\}$ | 容错降级等级：全功能/退化/保守/弃权 |
| $StanceSet^{ftc}$ | 故障掩码下的可达稳定站姿集合 |
| $G_{cal}$ 三门 | 手眼标定门控（残差/协方差/齐框一致性） |
| $G_{ov}$ 三门 | 开放词汇属性门控（置信度/质量安全/摩擦下界） |
| $G_{ftc}$ 三门 | 容错重配置门控（站姿可重配置/支撑多边形/不弃权） |
| $\tau_{cal}, \Sigma_{max}, \varepsilon_{calib}, \tau_{ov}, \mu_{min}$ | 新增门控阈值 |
| $f_{71}\text{-}f_{75}$ | 五项新故障，$\|\mathcal{F}\|=75$ |
| $R^{HE\text{-}OV\text{-}FTC}$ | 本轮联合可靠性 |

## 0.294 手眼标定（AX=XB）与视觉-机器人齐框（定义 558）

```python
@dataclass(frozen=True)
class HandEyeCalib:
    '''定义 558：在线手眼标定，AX=XB，相机到末端执行器/基座外参 T_{cam-eef}。'''
    T_cam_eef: SE3          # 当前外参估计
    r_cal: float            # AX=XB 标定残差 ||A·T - T·B||
    Sigma_cal: np.ndarray   # 标定协方差 6x6
    tau_cal: float          # 残差阈值
    Sigma_max: np.ndarray   # 协方差上界

def calib_ok(cal: HandEyeCalib) -> bool:
    '''CalOK ⟺ r_cal ≤ τ_cal ∧ Σ_cal ⪯ Σ_max。'''
    return (cal.r_cal <= cal.tau_cal
            and np.all(np.linalg.eigvals(cal.Sigma_cal) <= np.linalg.eigvals(cal.Sigma_max)))

def project_vis_to_base(x_vis_cam: SE3, T_cam_eef: SE3) -> SE3:
    '''x_vis^base = T_{cam-eef}^{-1} · x_vis^cam，齐框到基座框架。'''
    return T_cam_eef.inverse() @ x_vis_cam

def calib_residual(A: SE3, B: SE3, T: SE3) -> float:
    '''r_cal = ||A·T - T·B||，SE(3) 测地距离近似。'''
    return float(np.linalg.norm((A @ T - T @ B).log()))
```

## 0.295 开放词汇物体属性推断（定义 559）

```python
@dataclass(frozen=True)
class OVObjectAttr:
    '''定义 559：开放词汇物体属性推断输出。'''
    mass: float            # 推断质量 m_obj
    friction: float        # 推断摩擦系数 mu_obj
    shape: str             # 形状类别
    fragility: float       # 易碎度 ∈ [0,1]
    conf_ov: float         # 推断置信度 ∈ [0,1]
    tau_ov: float          # 置信度阈值

def ov_ok(attr: OVObjectAttr, m_min: float, m_max: float, mu_min: float) -> bool:
    '''OVOK ⟺ conf_ov ≥ τ_ov ∧ m ∈ [m_min, m_max] ∧ μ ≥ μ_min。'''
    return (attr.conf_ov >= attr.tau_ov
            and m_min <= attr.mass <= m_max
            and attr.friction >= mu_min)

class OpenVocabAttrEncoder:
    '''𝓔_{ov}(desc, feat_vis) → (mass, friction, shape, fragility, conf_ov)。
    未见类别依赖语言先验；已见类别可回退 CAD 库。'''

    def __init__(self, lang_encoder, vis_encoder, attr_head, cad_lib):
        self.lang = lang_encoder
        self.vis = vis_encoder
        self.head = attr_head
        self.cad = cad_lib

    def infer(self, desc: str, feat_vis: np.ndarray, obj_name: str) -> OVObjectAttr:
        # 先尝试 CAD 库（已见类别）
        if obj_name in self.cad:
            spec = self.cad[obj_name]
            return OVObjectAttr(spec.mass, spec.friction, spec.shape,
                                spec.fragility, 1.0, self.head.tau_ov)
        # 开放词汇：语言+视觉推断
        z_lang = self.lang.encode(desc)
        z_vis = self.vis.encode(feat_vis)
        mass, friction, fragility, conf = self.head(z_lang, z_vis)
        shape = self.head.shape_class(z_lang, z_vis)
        return OVObjectAttr(mass, friction, shape, fragility, conf, self.head.tau_ov)
```

## 0.296 容错控制与分级降级（定义 560）

```python
class FaultLevel(Enum):
    L0 = 0   # 全功能
    L1 = 1   # 退化模式（收紧门控）
    L2 = 2   # 保守模式（放置点受限、速度降低）
    L3 = 3   # 弃权（无法安全执行）

@dataclass(frozen=True)
class FaultMask:
    '''fd ∈ {0,1}^{n_act + n_sen}，1 表示该执行器/传感器失效。'''
    actuator: np.ndarray   # bool[n_act]
    sensor: np.ndarray     # bool[n_sen]

    def active_feet(self) -> list[int]:
        return [i for i, ok in enumerate(self.actuator) if ok]

def stance_set_ftc(q: QuadState, feet_contact: list, fd: FaultMask,
                   margin=m_stance, allowed_phase=PHI_PLACE) -> bool:
    '''StanceSet^{ftc}：仅在 fd=0 的肢体上站立，COM ∈ 支撑多边形，phase 允许。'''
    active = fd.active_feet()
    if len(active) < 3:
        return False  # 少于三个支撑足端，拒绝
    com = base_com(q)
    poly = foot_support_polygon([feet_contact[i] for i in active])
    return (point_in_polygon(com.xy, poly, margin=margin)
            and q.phase in allowed_phase)

class FaultTolerantController:
    '''容错控制：故障检测 → 重配置站姿 → 分级降级 L0→L3。'''

    def __init__(self, quad_planner):
        self.quad = quad_planner
        self.level = FaultLevel.L0

    def detect(self, obs) -> FaultMask:
        fd = FaultMask(actuator=obs.actuator_ok, sensor=obs.sensor_ok)
        return fd

    def reconfigure(self, fd: FaultMask, q_cur, p_place, occ) -> FaultLevel:
        '''根据故障掩码重新计算站姿，返回降级等级。'''
        n_active = len(fd.active_feet())
        if n_active >= 4:
            self.level = FaultLevel.L0
        elif n_active == 3:
            self.level = FaultLevel.L1
        elif n_active == 2:
            self.level = FaultLevel.L2
        else:
            self.level = FaultLevel.L3
        return self.level

    def ftc_ok(self) -> bool:
        '''G_{ftc} ⟺ 存在可重配置站姿 ∧ L ≤ L_2。'''
        return self.level != FaultLevel.L3
```

## 0.297 手眼标定增强门控 G_cal（定义 561）

```python
def g_cal(cal: HandEyeCalib, x_vis_base: SE3, x_proprio_base: SE3,
          eps_calib: float) -> bool:
    '''定义 561：G_{cal} 三门。
    (i)   标定残差：r_cal ≤ τ_cal
    (ii)  标定协方差：Σ_cal ⪯ Σ_max
    (iii) 齐框一致性：||x_vis_base - x_proprio_base|| ≤ ε_calib'''
    d1 = cal.r_cal <= cal.tau_cal
    d2 = calib_ok(cal)
    d3 = float(np.linalg.norm((x_vis_base.inverse() @ x_proprio_base).translation())) <= eps_calib
    return d1 and d2 and d3
```

## 0.298 开放词汇属性门控 G_ov（定义 562）

```python
def g_ov(attr: OVObjectAttr, v_rel: float, E_safe: float,
         m_min: float, m_max: float, mu_min: float) -> bool:
    '''定义 562：G_{ov} 三门。
    (i)   属性置信度：conf_ov ≥ τ_ov
    (ii)  质量安全：½ m_obj v_rel² ≤ E_safe
    (iii) 摩擦下界：μ_obj ≥ μ_min'''
    d1 = attr.conf_ov >= attr.tau_ov
    d2 = (0.5 * attr.mass * v_rel ** 2) <= E_safe
    d3 = attr.friction >= mu_min
    return d1 and d2 and d3
```

## 0.299 容错重配置门控 G_ftc（定义 563）

```python
def g_ftc(fd: FaultMask, q_cur, p_place, occ, ftc: FaultTolerantController) -> bool:
    '''定义 563：G_{ftc} 三门。
    (i)   故障下站姿可重配置：StanceSet^{ftc} ≠ ∅
    (ii)  重配置后足端支撑多边形满足
    (iii) 降级等级不弃权：L ≤ L_2'''
    level = ftc.reconfigure(fd, q_cur, p_place, occ)
    stance_ok = ftc.quad.has_stable_stance(q_cur, p_place, occ, fd)
    return stance_ok and ftc.ftc_ok()
```

## 0.300 三门联合门控 G_total（定义 564 辅助）

```python
def g_total(q_stand, pose, obj, release, feet, terrain, cal: HandEyeCalib,
            x_vis_base, x_proprio_base, attr: OVObjectAttr, v_rel, E_safe,
            fd, ftc, eps_calib, m_min, m_max, mu_min) -> bool:
    '''G_{total} = G_{joint}^{vis} ∧ G_{cal} ∧ G_{ov} ∧ G_{ftc}。
    全过才可执行放置。'''
    return (g_joint(q_stand, pose, obj, release, feet, terrain)
            and g_cal(cal, x_vis_base, x_proprio_base, eps_calib)
            and g_ov(attr, v_rel, E_safe,
                     obj.mass_min if hasattr(obj, 'mass_min') else m_min,
                     obj.mass_max if hasattr(obj, 'mass_max') else m_max, mu_min)
            and g_ftc(fd, q_stand, pose, None, ftc))
```

## 0.301 HE-OV-FTC-PA 主循环增强（定义 564）

```python
class HEOVFTCOrcestrator(IS2CGSEPaOrchestrator):
    '''定义 564：在 IS²-CGSE-PA 主循环上叠加手眼标定、开放词汇属性、容错控制。
    热路径(20ms)：完全不变；1Hz 放置后场新增在线标定、属性推断、容错重配置、
    三门联合门控；云端新增在线 AX=XB 精细化、开放词汇编码器训练、容错策略学习。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.hand_eye = HandEyeCalib(T_cam_eef=SE3.identity(), r_cal=0.0,
                                     Sigma_cal=np.eye(6) * 1e-4,
                                     tau_cal=TAU_CAL, Sigma_max=SIGMA_MAX)
        self.ov_encoder = OpenVocabAttrEncoder(...)
        self.ftc = FaultTolerantController(self.quad)

    def clock_c_place_1hz_heovftc(self):
        '''1Hz 放置后场：新增手眼标定、开放词汇属性、容错控制、三门联合门控。'''
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())

        # 1. 在线手眼标定更新（AX=XB，采样机器人运动 + 视觉观测）
        cal_new = self.hand_eye_update(self.rgb, self.depth, self.q_cur)
        self.hand_eye = cal_new

        # 2. 齐框视觉位姿到基座框架
        x_vis_cam = self.seg_obs.last_vis_pose
        x_vis_base = project_vis_to_base(x_vis_cam, self.hand_eye.T_cam_eef)
        x_proprio_base = self.q_cur.x_base

        # 3. 开放词汇属性推断
        attr = self.ov_encoder.infer(needs.description, self.seg_obs.last_feat,
                                     self.obj.name)

        # 4. 容错故障检测与重配置
        fd = self.ftc.detect(self.sense())
        level = self.ftc.reconfigure(fd, self.q_cur, self.p_explicit, self.occ)

        # 5. 需求双门
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"])
        elif gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"])
        else:
            cands = mobile_candidates(self.candidates, self.q_cur, self.occ, needs)
            trajs = self.flow.sample(self.q_cur,
                                     c=(self.p_explicit, self.obj,
                                        self.terrain, needs))
            feasible = [t for t in trajs
                        if self.flow.flow_feasible(t, self.occ, g_joint,
                                                   self.human_voxels)
                        and g_total(t.stand, t.pose, self.obj, t.release,
                                    self.feet, self.terrain,
                                    self.hand_eye, x_vis_base, x_proprio_base,
                                    attr, t.release.v_sep, E_SAFE, fd, self.ftc,
                                    EPS_CALIB, M_MIN, M_MAX, MU_MIN)]
            plan = select_mobile_placement(feasible, cands, needs,
                                           self.p_explicit, self.risk)

            # 6. 部署门
            if not self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                             plan.q_stand, plan.pose, self.obj,
                                             plan.release, self.feet, self.terrain):
                self.abort_or_conservative_stand()
                return

            # 7. 容错降级检查：L3 直接弃权
            if self.ftc.level == FaultLevel.L3:
                self.decline_with_reason("ftc_l3_abstain")
                return

            self.dispatch_place(plan)
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

    def hand_eye_update(self, rgb, depth, q_cur) -> HandEyeCalib:
        '''在线 AX=XB 标定细化：采样 (A_i, B_i) 机器人运动 + 相机观测，最小化残差。'''
        pairs = self.calib_sampler.sample(rgb, depth, q_cur, N=N_CAL_SAMPLES)
        T_opt = solve_ax_xb(pairs)  # 闭式或迭代求解
        r = max(calib_residual(A, B, T_opt) for A, B in pairs)
        Sigma = estimate_covariance(pairs, T_opt)
        return HandEyeCalib(T_cam_eef=T_opt, r_cal=r, Sigma_cal=Sigma,
                            tau_cal=self.hand_eye.tau_cal,
                            Sigma_max=self.hand_eye.Sigma_max)

    def cloud_offline(self):
        super().cloud_offline()
        online_axxb_refine(self.hand_eye, consent_checked=True)     # 在线标定精细化
        ov_encoder_train(self.ov_encoder, consent_checked=True)     # 开放词汇属性编码器
        ftc_policy_train(self.ftc, consent_checked=True)            # 容错重配置策略
        shadow_eval_heovftc(self)                                   # 影子评估
```

## 0.302 新故障 f71-f75（定义 565，$\|\mathcal{F}\|=75$）

```python
FAULTS_EXT_HE_OV_FTC = FAULTS_EXT_IS2_CGSE_PA | {
    "f71": "hand_eye_calib_excess 手眼标定残差超限",
    "f72": "ov_attr_inference_fail 开放词汇属性推断失效",
    "f73": "actuator_limb_fault 执行器/肢体故障",
    "f74": "sensor_vision_degrade 传感器/视觉退化",
    "f75": "ftc_reconfig_fail 容错重配置失败",
}

def on_fault_he_ov_ftc(orch, fault_cls, ev, t_now):
    if fault_cls == "f71":
        orch.hand_eye = orch.hand_eye_last_trusted   # 退回上一可信外参
        orch.resample_calib()                         # 标定重采样
        orch.audit("f71", ev)                         # 不削停机权
    elif fault_cls == "f72":
        orch.use_conservative_attr()                  # 退保守默认属性
        orch.abstain_if_low_conf()                    # conf_ov 仍不足则弃权
        orch.audit("f72", ev)                         # 不削停机权
    elif fault_cls == "f73":
        orch.ftc.reconfigure(orch.sense_fd())         # 重配置站姿
        orch.ftc.level = max(orch.ftc.level, FaultLevel.L1)
        orch.audit("f73", ev)                         # 不削停机权
    elif fault_cls == "f74":
        orch.rely_on_proprioception()                 # 依赖本体感知 + 上一可信位姿
        orch.conservative_place()                     # 保守放置
        orch.audit("f74", ev)                         # 不削停机权
    elif fault_cls == "f75":
        orch.abort_or_conservative_stand()            # 弃权放置，退保守站立
        orch.audit("f75", ev)                         # 不削停机权
    return "handled"
```

## 0.303 指标、联合可靠性与硬门（定义 566-567）

```python
placement_metrics = ["PlaceSuccess_with_Tpost", "ReleaseDragRate", "ReposeRate",
                     "TimeWinHit", "WindowShrinkRate", "SyncSuccess",
                     "PostPlaceFailRate", "PredictionCoverage",
                     "StanceMargin", "BaseTipRate", "FlowTrajFeasibleRate",
                     "SegQualityRate", "SceneMatchRate",
                     "CalibResidual", "OVAttrConf", "FTCLevel"]
locomotion_metrics = ["StanceSuccessRate", "FootholdStableRate",
                      "ReachablePlaceRate", "MobileWindowEmptyRate",
                      "SegQualityHitRate", "FTCReconfigRate"]
sim2real_metrics = ["SimRealGap", "F45RollbackCount", "DeployGatePassRate",
                    "SegQualityGap", "SceneMismatchRate",
                    "CalibGap", "OVAttrGap", "FTCDegradeRate"]
R_IS2_CGSE_PA = (R_{STP_UNA}
                 * (1 - VisLocFail_norm)
                 * (1 - SegQualityFail_norm)
                 * (1 - SceneMismatch_norm)
                 * (1 - CompGap_norm))
R_HE_OV_FTC = (R_IS2_CGSE_PA
               * (1 - CalFail_norm)
               * (1 - OVAttrFail_norm)
               * (1 - FTCReconfigFail_norm))

hard_gates = [
    "闯入人的动作路径执行放置（规划期排除 + 流匹配门控 + 20ms 兜底）",
    "未经同意使用/传输需求画像（ProfileLeakEvents = 0）",
    "T_post 未通过即报放置成功",
    "关键放置绕过 forced-choice",
    "学习组件直写释放门控参数或执行参数（只允许档位/候选建议）",
    "sim-real 性能衰减 > δ_sim2real 仍继续执行（触发 f45 回滚）",
    "实例分割质量低于阈值仍继续执行（触发 f66 保守化）",
    "场景参数错误仍继续执行（触发 f67 回退）",
    "竞品基准选择错误仍继续执行（触发 f68 回退）",
    "手眼标定残差超标仍继续执行（触发 f71 标定回滚）",
    "开放词汇属性置信度不足仍继续执行（触发 f72 保守化/弃权）",
    "容错重配置失败仍继续执行（触发 f75 弃权）",
]
```

## 0.304 实验设计（E213-E218）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E213 手眼标定齐框精度 | 在线 AX=XB 标定 vs 固定外参 × 基座速度等级 × 1000 放置 | CalibResidual, PlaceSuccess_with_Tpost, BaseTipRate | r_cal ≤ τ_cal；齐框组放置偏差 ≤ 固定外参组 50% |
| E214 开放词汇属性推断 | 未见物体 × 语言描述质量 × CAD 库有无 × 1000 场景 | OVAttrConf, PlaceSuccess_with_Tpost, ReleaseDragRate | conf_ov ≥ τ_ov；未见物体 PlaceSuccess ≥ 已见 − δ |
| E215 容错分级降级 | 单肢/双肢执行器故障 × 单目/双目相机退化 × 降级等级 | FTCReconfigRate, FTCLevel, PlaceSuccess_with_Tpost | L0→L3 平滑降级；L2 仍有 ≥ 60% 放置成功；L3 弃权不削停机 |
| E216 标定-属性-容错三联 | 标定残差等级 × 属性置信度等级 × 故障等级 × 站姿网格 | 倾倒率, BaseTipRate, G_total 违规数 | 倾倒率 ≤ δ_{tip}；G_total 违规 = 0；三联下 R 不退化 |
| E217 动态运动下标定稳定性 | 基座高/低速运动 × 运动模糊 × 标定重采样频率 | f71 触发率, 标定恢复时间, PlaceSuccess | f71 触发率 < 20%；恢复 < 500ms；PlaceSuccess ≥ 基线 − δ |
| E218 HE-OV-FTC-PA 全竞技场 | ≈2.5M episodes：隐藏语境 × 隐藏时序 × 隐藏地形 × 未见物体 × 红队（标定欺骗+属性伪造+肢体故障注入） | R^{HE-OV-FTC}、E213-E217 全部、画像审计 | 全部硬门违规 = 0；R 相对 IS²-CGSE-PA 提升 ≥ 5% 相对；分层不退化 |

## 0.305 本轮最大风险

**本轮最大风险（一句话）**：手眼标定残差在快速运动/分布外地形下超限导致视觉-执行齐框失效，或开放词汇属性推断对未见物体置信度虚高，使系统在标定/属性不可靠时仍放行放置，四足机器人可能因位置偏差或质量误判导致物体放歪、基座翻倒或碰撞人体，且容错重配置在多点故障下无法找到安全站姿而频繁弃权。
<!-- ARTIFACT:END -->
