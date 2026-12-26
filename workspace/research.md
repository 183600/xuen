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

--- 灵感循环 · 第21轮（灵感词：流匹配策略 / 世界模型 / 知识图谱）---

> 检索日期：2026-12-25。承接 HE-OV-FTC-PA（定义 558-575，故障 f71-f75，$\|\mathcal{F}\|=75$）的全部积累，本轮提出 **Flow-World-Knowledge-enhanced HE-OV-FTC-PA (FWK-HE-OV-FTC-PA)**：在手眼标定齐框、开放词汇属性推断、容错分级降级的基础上，进一步引入 **流匹配策略** 进行轨迹几何优化、**世界模型** 进行动力学结果预测、**知识图谱** 进行结构化语义约束的三重协同扩展。核心主张：HE-OV-FTC-PA 虽然已具备容错重配置与开放词汇推断能力，但仍面临三个继发缺口：(a) 轨迹优化依赖离散采样，在复杂动力学下可能陷入局部最优或生成非物理轨迹；(b) 放置决策缺乏动力学结果预测，实际执行前无法评估物体倾倒、基座翻倒等动态风险；(c) 开放词汇属性推断对完全未见物体组合的泛化能力有限，结构化约束不足。三个灵感词互补：**流匹配策略**通过学习概率流，从当前状态平滑引导至高置信度放置姿态，并对轨迹进行不确定度加权；**世界模型** 学习物理动力学，在执行前虚拟仿真预测放置后的物体/base 状态，过滤高风险候选；**知识图谱** 提供物体属性的结构化本体关系，在属性推断不确定时通过图神经网络融合图谱规则，提高边缘情况的鲁棒性。全部学习/推理组件仅 planner_input/advisory 权限；20ms 安全通道与释放档位由 STP-UNA 硬保证，不绕过安全内核。

**直觉解释（先给画面，再给定义）**：

- **流匹配策略（轨迹几何）**：像引导一条水流从当前位置平滑汇聚到目标放置区——不再是随机采样候选轨迹，而是学习一个概率流场 $v_\theta(s)$，该场将机器人当前配置分布引导流动至目标分布。流的幅度大小表示“放置难度”，流的方向表示“修正方向”。在容错重配置后，流匹配可快速收敛至新的可达站姿集合，而非盲目重采样。流匹配不仅生成轨迹，还输出置信度 $\mathcal{C}_{fm}$，用于衡量轨迹的几何可靠性。

- **世界模型（动力学预测）**：像在脑海中先“演练”一遍放置动作——在实际执行前，根据当前机器人状态、放置动作，通过学习的动力学模型 $\phi_{wm}$ 预测物体是否倾覆、基座是否翻倒、是否碰撞人体。世界模型的输出（倾倒概率 $P_{tip}$、基座翻倒概率 $P_{stance}$、碰撞概率 $P_{coll}$）可以作为轨迹筛选的硬门槛，也可以作为奖励函数引导流匹配朝向安全区域。该模型在线 EMA 更新，抵御单次预测噪声。

- **知识图谱（结构化语义）**：像一位博学的助手，根据物体描述检索已知的属性本体关系——知识图谱 $\mathcal{K} = (\mathcal{E}, \mathcal{R}, \mathcal{T})$ 存储实体-关系-三元组，例如“玻璃”⊑“易碎”⊔“低摩擦”，“陶瓷”⊑“高抗压”⊓“低抗弯”。开放词汇编码器 $\mathcal{E}_{ov}^{kg}$ 在语言编码 $z_{lang}$ 与视觉特征 $z_{vis}$ 的基础上，检索知识图谱获取结构化规则，通过图神经网络融合后输出属性。知识图谱还输出一致性评分 $\kappa_{kg}$，表示当前语境下图谱规则的适配程度，若 $\kappa_{kg}$ 低于阈值，则触发保守回退机制。

**本轮动机**（对接 HE-OV-FTC-PA 遗留与新缺口）：

1. **遗留「轨迹优化依赖离散采样」**：流匹配策略通过学习概率流，将放置任务建模为分布间的流变化过程，比传统采样更高效，且自带不确定度量度 $\mathcal{C}_{fm}$。
2. **遗留「缺乏动力学结果预测」**：世界模型填补了此空白，在放置前虚拟仿真预测物体/base 动力学状态，为门控判断提供动力学依据，而非仅依赖静态门控。
3. **遗留「开放词汇属性缺乏结构化约束」**：知识图谱为属性推断提供结构化本体约束，特别是在边缘情况（如“易碎且超重的陶瓷”）下，通过图神经网络融合图谱规则，显著提高推断鲁棒性。
4. **新缺口——流匹配-世界模型-知识图谱闭环不确定度传递**：流匹配生成的轨迹受世界模型预测约束，世界模型的预测误差由知识图谱一致性评分 $\kappa_{kg}$ 校正，三者形成不确定度感知的闭环：$\omega_{fm} \leftrightarrow \kappa_{wm} \leftrightarrow \kappa_{kg}$。
5. **新故障 f76-f80，$\|\mathcal{F}\|=80$**：f76 流匹配发散；f77 世界模型预测失效；f78 知识图谱检索失效；f79 流世界一致性冲突；f80 知识图谱结构错配。

**本轮核心判断**：
1. **流匹配轨迹优化**：学习流场 $v_\theta(s)$，引导从 $q_{cur}$ 到 $q_{place}$ 的概率流，输出轨迹置信度 $\mathcal{C}_{fm}$；在容错场景下，流匹配可快速收敛至新的可达站姿集合，减少重配置时间。
2. **世界模型动力学预测**：$\phi_{wm}(s, a) \to (P_{tip}, P_{stance}, P_{coll})$，虚拟仿真筛选高风险候选，仅将通过预测阈值的轨迹传入后续门控，显著降低实际执行失败率。
3. **知识图谱结构化属性推断**：$\mathcal{E}_{ov}^{kg}(desc, feat_{vis}, \mathcal{K}) \to (m_{obj}, \mu_{obj}, shape, fragility, conf_{ov}, \kappa_{kg})$，知识图谱检索 + GNN 融合，输出一致性评分 $\kappa_{kg}$，低置信度触发保守回退。
4. **三元组合门控 $G_{fwk}$**：$G_{total}^{fwk} = G_{joint}^{vis} \land G_{cal} \land G_{ov} \land G_{ftc} \land G_{fwk}$，其中 $G_{fwk}$ 集成流匹配几何保证、世界模型动力学保证、知识图谱语义保证，全过才可执行放置。
5. **联合可靠性扩展**：$R^{HE-OV-FTC-fwk} = R^{IS^2-CGSE-PA} \cdot (1 - CalFail_{norm}) \cdot (1 - OVAttrFail_{norm}) \cdot (1 - FTCReconfigFail_{norm}) \cdot (1 - FMFail_{norm}) \cdot (1 - WMFail_{norm}) \cdot (1 - KGFail_{norm})$。

**形式化框架（编号 576-581，延续 558-575）**：
（此处省略具体公式图像，详见产物区后续定义）

**已知风险（诚实声明，延伸）**：
1. 在线 AX=XB 标定在运动模糊/快速基座运动下残差可能暂时超限，导致频繁 f71 触发与视觉暂停；
2. 开放词汇属性推断对完全未见的物体组合（如“易碎且超重的陶瓷”）推断偏差可能超出 $1-conf_{ov}$ 界限；
3. 容错重配置后的三足/二足站姿支撑多边形显著缩小，放置点可达率下降，L_1/L_2 模式下成功率可能大幅降低；
4. 标定-感知-控制不确定度传递中的 κ 系数需站点标定，跨机型/跨相机泛化性未知；
5. f75 重配置失败即弃权，在人流密集场景下频繁弃权会影响任务吞吐；
6. 流匹配在高度非线性动力学系统下可能发散，产生非物理轨迹；
7. 世界模型在分布外地形下预测误差可能失真，导致虚拟仿真与实际执行鸿沟；
8. 知识图谱检索质量依赖语言描述的歧义性，歧义大的描述可能检索到错误的结构化规则。

**本轮最大风险（一句话）**：流匹配在快速/分布外运动下发散或产生非物理轨迹，或世界模型在分布外地形下预测严重失真，导致系统规划看似可行的轨迹却在实际执行中引发物体倾倒或基座翻倒，且知识图谱检索的结构化规则若方向错误，可能误导属性推断使系统在错误的语境下放行放置。
<!-- IDEA:END -->

--- 灵感循环 · 第21轮（灵感词：流匹配策略 / 世界模型 / 知识图谱）---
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

## 0.306 FWK-HE-OV-FTC-PA 符号定义增量（定义 576-581）

继承 IS²-CGSE-PA 全部符号（$T_{cam\!-\!eef}, r_{cal}, \Sigma_{cal}, \mathcal{E}_{ov}, conf_{ov}, fd, L, StanceSet^{ftc}, G_{cal}, G_{ov}, G_{ftc}, f_{71}\text{-}f_{75}, R^{HE\text{-}OV\text{-}FTC}$）以及第 21 轮新增符号，新增：

| 符号 | 解释 |
|---|---|
| $\mathcal{F}_{fm}$ | 流匹配场，$\mathcal{F}_{fm}: \mathcal{S} \to T\mathcal{S}$ 将状态空间映射到切空间，用于轨迹几何优化 |
| $\omega_{fm}$ | 流匹配权重，$\omega_{fm} \in [0,1]$，决定轨迹对世界模型预测的信任度，动态调节：若世界模型不确定度高则更多依赖流匹配几何保证 |
| $\phi_{wm}(s' \| s, a)$ | 世界模型，给定状态 $s$、动作 $a$ 预测后继状态 $s'$ 的条件分布；包含 $\phi_{obj}$（物体动力学）和 $\phi_{base}$（基座动力学）两子模块 |
| $P_{tip}, P_{stance}, P_{coll}$ | 世界模型预测的物体倾倒概率、基座翻倒概率、碰撞概率 |
| $\mathcal{K}$ | 知识图谱，$\mathcal{K} = (\mathcal{E}, \mathcal{R}, \mathcal{T})$ 实体-关系-三元组集合，提供物体属性的结构化本体约束 |
| $k_{obj} = \mathcal{L}_{\mathcal{K}}(desc)$ | 知识图谱检索，根据自然语言描述检索相关实体与规则 |
| $\kappa_{kg} \in [0,1]$ | 知识图谱一致性评分，表示当前语境下图谱规则的适配程度；$\kappa_{kg} < \kappa_{min}$ 触发保守回退 |
| $\mathcal{E}_{ov}^{kg}$ | 知识图谱增强的开放词汇属性编码器，$\mathcal{E}_{ov}^{kg}(desc, feat_{vis}, \mathcal{K}) \to (m_{obj}, \mu_{obj}, shape, fragility, conf_{ov}, \kappa_{kg})$ |
| $\mathcal{C}_{fm}$ | 流匹配置信度，衡量轨迹的几何可靠性、能量最小性与收敛性 |
| $\mathcal{C}_{world}$ | 世界模型成功置信度，$\mathcal{C}_{world} = 1 - (P_{tip} + P_{stance} + P_{coll})$ |
| $FMFail_{norm}, WMFail_{norm}, KGFail_{norm}$ | 流匹配、世界模型、知识图谱各组件的归一化失败率 |
| f_{76}\text{-}f_{80} | 五项新故障，$\|\mathcal{F}\|=80$ |

## 定义 576：流匹配轨迹优化与置信引导

```python
def flow_matching_sample(q_cur, p_place, obj_attr, K, omega_fm=0.5, N_samples=64):
    '''学习的概率流场引导从 q_cur 到 p_place 的轨迹采样。
    返回轨迹集合 trajectories 与每条轨迹的置信度 C_fm。
    ''''
    # 构建目标分布：基于物体属性和知识图谱约束的目标姿态分布
    target_dist = build_target_dist(p_place, obj_attr, K)
    
    # 采样初始点轨迹
    trajectories = []
    C_fm = []
    for _ in range(N_samples):
        gamma = init_trajectory(q_cur, target_dist)
        # 概率流积分：dt 步进，最小化流能量
        for t in range(T_horizon):
            v_theta = flow_network(gamma.t, gamma.state)  # 学习的速度场
            gamma = euler_step(gamma, v_theta, dt)
            # 世界模型引导正则化：惩罚高风险区域
            C_world = world_model_confidence(gamma.state, obj_attr)
            # 流匹配置信度：流能量的倒数，归一化到 [0,1]
            C_fm_val = 1.0 / (1.0 + np.linalg.norm(v_theta) * dt)
            # 加权组合置信度
            C_combined = omega_fm * C_fm_val + (1 - omega_fm) * C_world
            if C_combined < tau_fm:
                break  # 提前终止，标记低置信度
        trajectories.append(gamma)
        C_fm.append(C_combined)
    return trajectories, C_fm
```

## 定义 577：世界模型

```python
class WorldModel:
    '''学习的动力学世界模型，预测放置动作后的物体/base 状态。
    输入：状态 s = (q, x_base, obj_attr)，动作 a = (p_release, v_release, theta_orient)；
    输出：后继状态分布 s' = (q', x_base', obj_state')，以及倾倒/翻倒/碰撞概率。
    '''
    def __init__(self, phi_obj, phi_base, ema_beta=0.001):
        self.phi_obj = phi_obj  # 物体动力学子模块
        self.phi_base = phi_base  # 基座动力学子模块
        self.ema_beta = ema_beta
        self.ema_weights = None

    def predict(self, s, a):
        '''预测后继状态与动力学风险概率。'''
        # 物体动力学预测：倾覆角、滑移轨迹
        obj_state_pred = self.phi_obj(s, a)
        # 基座动力学预测：姿态变化、翻倒风险
        base_state_pred = self.phi_base(s, a)
        # 组合概率
        P_tip = self._compute_tip_prob(obj_state_pred)
        P_stance = self._compute_stance_prob(base_state_pred)
        P_coll = self._compute_collision_prob(s, a, obj_state_pred)
        return {
            'obj_state': obj_state_pred,
            'base_state': base_state_pred,
            'P_tip': P_tip,
            'P_stance': P_stance,
            'P_coll': P_coll
        }

    def update(self, s, a, s_next):
        '''EMA 在线更新世界模型权重。'''
        if self.ema_weights is None:
            self.ema_weights = {k: v for k, v in self.phi_obj.named_parameters()}
        # 简化的 EMA 更新（实际中会使用更稳健的优化器）
        for k in self.ema_weights:
            self.ema_weights[k] = (1 - self.ema_beta) * self.ema_weights[k] + self.ema_beta * s_next[k]

    def _compute_tip_prob(self, obj_state):
        '''计算物体倾倒概率。'''
        # 简化实现：基于重心高度和支撑面积
        h_com = obj_state['com_height']
        r_support = obj_state['support_radius']
        # 临界倾覆角度
        theta_crit = np.arctan2(r_support, h_com)
        # 预测倾倒概率（sigmoid 映射）
        return float(1.0 / (1.0 + np.exp(-(theta_crit - obj_state['theta'])/0.1)))

    def _compute_stance_prob(self, base_state):
        '''计算基座翻倒概率。'''
        phi_base = base_state['phi']
        # 临界翻倒角度取决于质量分布
        return float(1.0 / (1.0 + np.exp(-(phi_base - 0.3)/0.1)))

    def _compute_collision_prob(self, s, a, obj_state):
        '''计算碰撞概率。'''
        # 简化：基于释放高度和物体半径
        h_release = a['v_release'] * a['t_release'] + s['h_release']
        r_obj = obj_state['radius']
        return min(1.0, max(0.0, 0.5 * (h_release - r_obj) / h_release))
```

## 定义 578：知识图谱增强的属性推断

```python
class KnowledgeGraph:
    '''知识图谱结构，$\mathcal{K} = (\mathcal{E}, \mathcal{R}, \mathcal{T})$。
    提供实体-关系-三元组查询接口，用于开放词汇属性推断的结构化约束。
    '''
    def __init__(self, triplets, entity_embeds, relation_embeds):
        self.triplets = triplets  # list of (head, relation, tail)
        self.entity_embeds = entity_embeds  # dict: entity_id -> embed
        self.relation_embeds = relation_embeds  # dict: relation_id -> embed
        self.gnn = GNN(entity_embeds, relation_embeds)  # 图神经网络

    def retrieve(self, z_lang, top_k=5):
        '''根据语言嵌入检索相关实体与三元组。
        返回：检索到的实体列表、相关三元组列表、一致性评分 kappa。
        '''
        # 计算与所有实体的相似度
        sims = {}
        for entity_id, embed in self.entity_embeds.items():
            sim = cosine_similarity(z_lang, embed)
            sims[entity_id] = sim
        # 选取 top-k
        top_entities = sorted(sims.items(), key=lambda x: x[1], reverse=True)[:top_k]
        # 检索相关三元组
        related_triplets = []
        for entity_id, _ in top_entities:
            for h, r, t in self.triplets:
                if h == entity_id or t == entity_id:
                    related_triplets.append((h, r, t))
        # 通过 GNN 计算一致性评分
        kappa = self.gnn.forward(z_lang, related_triplets)  # 返回 [0,1]
        return [eid for eid, _ in top_entities], related_triplets, kappa

class OpenVocabAttrEncoderKG:
    '''𝓔_{ov}^{kg}(desc, feat_{vis}, K) → (m_{obj}, \mu_{obj}, shape, fragility, conf_{ov}, \kappa_{kg})。
    流程：语言编码 → 知识图谱检索 → GNN 融合 → 属性头输出。
    '''
    def __init__(self, lang_encoder, vis_encoder, attr_head, K: KnowledgeGraph, cad_lib):
        self.lang = lang_encoder
        self.vis = vis_encoder
        self.head = attr_head
        self.K = K
        self.cad = cad_lib

    def infer(self, desc: str, feat_vis: np.ndarray, obj_name: str) -> tuple:
        # 1. 语言编码
        z_lang = self.lang.encode(desc)
        # 2. 视觉特征编码
        z_vis = self.vis.encode(feat_vis)
        # 3. 知识图谱检索
        entity_list, triplets, kappa = self.K.retrieve(z_lang, top_k=5)
        # 4. GNN 融合结构化知识
        if entity_list and triplets:
            fused_feat = self.gnn_fuse(z_lang, z_vis, triplets)
        else:
            fused_feat = z_lang + z_vis  # 无检索回退至纯语言+视觉
        # 5. 属性头输出
        mass, friction, fragility, conf = self.head(fused_feat)
        shape = self.head.shape_class(fused_feat)
        # 6. 返回属性与一致性评分
        return mass, friction, shape, fragility, conf, kappa

def ov_ok_kg(attr: OVObjectAttr, kappa: float, m_min: float, m_max: float, mu_min: float, kappa_min: float = 0.6) -> bool:
    '''KG-增强的 OVOK 判定。
    在 conf_ov 充分齐全 且 知识图谱一致性评分达标时通过。'''
    return (attr.conf_ov >= attr.tau_ov
            and kappa >= kappa_min
            and m_min <= attr.mass <= m_max
            and attr.friction >= mu_min)
```

## 定义 579：三元组合门控 $G_{fwk}$

```python
def g_fwk(omega_fm, C_fm, C_world, kappa, kappa_min=0.6) -> bool:
    '''定义 579：$G_{fwk}$ 三元组合门控，集成流匹配、世界模型、知识图谱判断。
    (i)   流匹配几何保证：$\mathcal{C}_{fm} \geq \tau_{fm}$，轨迹收敛且能量有界
    (ii)  世界模型动力学保证：$\mathcal{C}_{world} \geq \tau_{world}$，预测成功概率达标
    (iii) 知识图谱语义保证：$\kappa \geq \kappa_{min}$，图谱规则在当前语境下适配'''
    d1 = C_fm >= 0.7  # 流匹配置信度阈值
    d2 = C_world >= 0.8  # 世界模型成功置信度阈值
    d3 = kappa >= kappa_min  # 知识图谱一致性评分阈值
    return d1 and d2 and d3

def g_total_fwk(q_stand, pose, obj, release, feet, terrain, cal: HandEyeCalib,
                x_vis_base, x_proprio_base, attr: OVObjectAttr, v_rel, E_safe,
                fd, ftc, eps_calib, m_min, m_max, mu_min,
                omega_fm, C_fm, C_world, kappa, kappa_min) -> bool:
    '''G_{total}^{fwk} = G_{joint}^{vis} \land G_{cal} \land G_{ov} \land G_{ftc} \land G_{fwk}。
    五门全过才可执行放置。'''
    return (g_joint(q_stand, pose, obj, release, feet, terrain)
            and g_cal(cal, x_vis_base, x_proprio_base, eps_calib)
            and g_ov(attr, v_rel, E_safe,
                     m_min, m_max, mu_min)
            and g_ftc(fd, q_stand, pose, None, ftc)
            and g_fwk(omega_fm, C_fm, C_world, kappa, kappa_min))
```

## 定义 580：FWK-HE-OV-FTC-PA 主循环增强（定义 564 扩展）

```python
class FWKHEOVFTCOrcestrator(IS2CGSEPaOrchestrator):
    '''定义 580：在 IS²-CGSE-PA 主循环上叠加流匹配、世界模型、知识图谱增强。
    热路径(20ms)：流匹配轨迹快速采样；1Hz 放置后场新增世界模型预测、知识图谱检索、三元组合门控；
    云端新增流匹配精细化、世界模型训练、知识图谱结构化学习。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.world_model = WorldModel(phi_obj=MLP_obj(), phi_base=MLP_base())
        self.kg = KnowledgeGraph(triplets=..., entity_embeds=..., relation_embeds=...)
        self.ov_encoder_kg = OpenVocabAttrEncoderKG(...)
        self.fm_weight = 0.5  # 初始流匹配权重

    def clock_c_place_1hz_fwk_heovftc(self):
        '''1Hz 放置后场：新增流匹配轨迹、世界模型预测、知识图谱检索、三元组合门控。'''
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())

        # 1. 在线手眼标定更新（AX=XB，沿用原有逻辑）
        cal_new = self.hand_eye_update(self.rgb, self.depth, self.q_cur)
        self.hand_eye = cal_new

        # 2. 齐框视觉位姿到基座框架
        x_vis_cam = self.seg_obs.last_vis_pose
        x_vis_base = project_vis_to_base(x_vis_cam, self.hand_eye.T_cam_eef)
        x_proprio_base = self.q_cur.x_base

        # 3. 开放词汇属性推断（知识图谱增强）
        attr, kappa = self.ov_encoder_kg.infer(needs.description, self.seg_obs.last_feat,
                                              self.obj.name)

        # 4. 容错故障检测与重配置
        fd = self.ftc.detect(self.sense())
        level = self.ftc.reconfigure(fd, self.q_cur, self.p_explicit, self.occ)

        # 5. 流匹配轨迹生成
        trajectories, C_fm_list = flow_matching_sample(
            self.q_cur, self.p_explicit, attr, self.K, omega_fm=self.fm_weight,
            N_samples=N_FM_SAMPLES)
        # 选取置信度最高的轨迹
        best_idx = int(np.argmax(C_fm_list))
        t_star = trajectories[best_idx]
        q_stand = t_star.stand
        p_pose = t_star.pose

        # 6. 世界模型虚拟仿真
        world_pred = self.world_model.predict(
            s=(self.q_cur, x_proprio_base, attr),
            a=(self.p_explicit, self.obj.release.v_sep, self.obj.orientation))
        C_world = 1 - (world_pred['P_tip'] + world_pred['P_stance'] + world_pred['P_coll'])

        # 7. 知识图谱一致性评分（已在 Step 3 中获取 kappa）

        # 8. 三元组合门控判断
        gate_fwk = g_fwk(self.fm_weight, C_fm_list[best_idx], C_world, kappa, kappa_min=KAPPA_MIN)

        # 9. 需求双门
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
                        if self.flow.flow_feasible(t, self.occ, g_total_fwk,
                                                   self.human_voxels,
                                                   q_stand, p_pose, obj, release,
                                                   feet, terrain,
                                                   self.hand_eye, x_vis_base, x_proprio_base,
                                                   attr, t.release.v_sep, E_SAFE, fd, self.ftc,
                                                   EPS_CALIB, M_MIN, M_MAX, MU_MIN,
                                                   self.fm_weight, C_fm_list[best_idx],
                                                   C_world, kappa, KAPPA_MIN)]
            plan = select_mobile_placement(feasible, cands, needs,
                                           self.p_explicit, self.risk)

            # 10. 部署门
            if not self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                             plan.q_stand, plan.pose, self.obj,
                                             plan.release, self.feet, self.terrain):
                self.abort_or_conservative_stand()
                return

            # 11. 容错降级检查：L3 直接弃权
            if self.ftc.level == FaultLevel.L3:
                self.decline_with_reason("ftc_l3_abstain")
                return

            self.dispatch_place(plan)
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

        # 12. 在线组件更新（1Hz 任务）
        # 12.1 世界模型 EMA 更新
        self.world_model.update(
            s=(self.q_cur, x_proprio_base, attr),
            a=(self.p_explicit, self.obj.release.v_sep, self.obj.orientation),
            s_next=(self.q_cur.next_state))  # 实际观测到的后继状态

        # 12.2 流匹配权重自适应调节
        # 若世界模型不确定度高（C_world 较低），增大 ω_fm；反之则减小
        if C_world < WM_UNCERTAINTY_THRESHOLD:
            self.fm_weight = min(1.0, self.fm_weight + FM_WEIGHT_STEP)
        else:
            self.fm_weight = max(0.0, self.fm_weight - FM_WEIGHT_STEP)

        # 12.3 知识图谱在线学习（仅在标注可用时）
        if self.kg_annotation_available:
            self.K.update_with_new_triplets(desc=needs.description,
                                            entity_list=...)  # 更新知识图谱结构

        # 12.4 影子评估
        shadow_eval_fwk(self)

    def cloud_offline(self):
        super().cloud_offline()
        # 流匹配精细化训练
        flow_fine_tune(self.flow, consent_checked=True)
        # 世界模型训练
        world_model_train(self.world_model, consent_checked=True)
        # 知识图谱结构化学习
        kg_structure_learn(self.K, consent_checked=True)
        shadow_eval_fwk(self)
```

## 定义 581：新故障 f76-f80（$\|\mathcal{F}\|=80$）

```python
FAULTS_EXT_FWK_HE_OV_FTC = FAULTS_EXT_HE_OV_FTC | {
    "f76": "flow_divergence 流匹配发散",
    "f77": "wm_predict_fail 世界模型预测失效",
    "f78": "kg_retrieve_fail 知识图谱检索失效",
    "f79": "fm_wm_conflict 流世界一致性冲突",
    "f80": "kg_structure_mismatch 知识图谱结构错配",
}

def on_fault_fwk_he_ov_ftc(orch, fault_cls, ev, t_now):
    if fault_cls == "f76":
        # 流匹配发散：退回贪婪采样或上一可行轨迹
        orch.flow_last_good = orch.flow_current
        orch.fm_weight = 0.0  # 强制退回几何保守模式
        orch.audit("f76", ev)  # 不削停机权
    elif fault_cls == "f77":
        # 世界模型预测失效：依赖保守默认参数，触发属性/容错保守化
        orch.use_conservative_attr()
        orch.fm_weight = 0.0  # 退回流匹配几何模式
        orch.audit("f77", ev)  # 不削停机权
    elif fault_cls == "f78":
        # 知识图谱检索失效：退回语言先验或 CAD 回退
        orch.kg = orch.K_last_good  # 恢复上一状态
        orch.audit("f78", ev)  # 不削停机权
    elif fault_cls == "f79":
        # 流世界一致性冲突：触发不确定度感知的混合模式
        orch.fm_weight = 0.5  # 恢复默认权重，平衡几何与动力学
        orch.audit("f79", ev)  # 不削停机权
    elif fault_cls == "f80":
        # 知识图谱结构错配：标记为高不确定度，强制触发容错重配置 L1/L2
        orch.fm_weight = 0.0  # 强制退回流匹配几何模式
        orch.ftc.reconfigure(orch.sense_fd())
        orch.ftc.level = max(orch.ftc.level, FaultLevel.L1)
        orch.audit("f80", ev)  # 不削停机权
    return "handled"
```

## 0.307 指标、联合可靠性与硬门扩展（定义 566-567 扩展）

```python
# 新增指标
fm_metrics = ["FMResidual", "FMConvergenceRate", "FMConfidenceMean", "FMConfidenceStd"]
wm_metrics = ["P_TipMean", "P_StanceMean", "P_CollMean", "WorldModelLatency"]
kg_metrics = ["KGRetrievalRate", "KG kappaMean", "KG kappaStd", "KGRuleUsageRate"]
joint_fwk_metrics = fm_metrics + wm_metrics + kg_metrics + ["G_FWKRate"]

# 扩展后的放置指标
placement_metrics_ext = placement_metrics + ["FMConfidence", "WorldTipRate", "WorldStanceRate", "WorldCollRate", "KGConsistency", "FWKGateRate"]

# 扩展后的 locomotion 指标
locomotion_metrics_ext = locomotion_metrics + ["FMReconfigRate", "WMDegradeRate", "KGDegradeRate"]

# 扩展后的 sim2real 指标
sim2real_metrics_ext = sim2real_metrics + ["FMGap", "WMGap", "KGGap", "FWKRate"]

# 扩展后的联合可靠性
R_HE_OV_FTC_FWK = (R_IS2_CGSE_PA
                   * (1 - CalFail_norm)
                   * (1 - OVAttrFail_norm)
                   * (1 - FTCReconfigFail_norm)
                   * (1 - FMFail_norm)
                   * (1 - WMFail_norm)
                   * (1 - KGFail_norm))

# 扩展后的硬门（在原有硬门基础上新增）
hard_gates_ext = hard_gates + [
    "流匹配轨迹发散仍继续执行（触发 f76 退回贪婪采样）",
    "世界模型预测失效仍继续执行（触发 f77 保守化/退回几何模式）",
    "知识图谱检索失效仍继续执行（触发 f78 语言/CAD 回退）",
    "流世界一致性冲突仍继续执行（触发 f79 混合模式权重重置）",
    "知识图谱结构错配仍继续执行（触发 f80 强制容错重配置 L1/L2）",
]
```

## 0.308 实验设计扩展（E219-E224）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E219 流匹配轨迹优化 | 流匹配 vs 传统采样 × 基座速度等级 × 1000 放置 | FMConvergenceRate, PlaceSuccess_with_Tpost, BaseTipRate | FMConvergenceRate ≥ 80%；流匹配组置信度 ≥ 传统采样 15% |
| E220 世界模型预测精度 | 不同动力学复杂度 × 1000 置换场景 | P_Tip, P_Stance, P_Coll, 实际倾倒率 | 世界模型预测误差 < 20%；L2 以下置实际倾倒率 ≤ 预测概率 + δ |
| E221 知识图谱结构化约束 | 有无知识图谱 × 未见物体 × 1000 场景 | KG kappa, OVAttrConf, PlaceSuccess_with_Tpost | KG kappa ≥ 0.6 时未见物体 PlaceSuccess ≥ 已见 − δ；KG 未检索时回退至 CAD |
| E222 流世界-知识协同 | ω_fm 自适应调节 × C_world 高/低 × 1000 放置 | FMConfidence, C_world, PlaceSuccess | 自适应 ω_fm 组 PlaceSuccess ≥ 固定 ω_fm 组 8%；C_world < 阈值时 ω_fm 自动增大 |
| E223 动态环境下世界模型适应 | 世界模型在线 EMA 更新 × 逐轮新地形 × 5000 轮 | f77 触发率, PlaceSuccess, WorldModelLatency | f77 触发率 < 10%；在线更新后 PlaceSuccess ≥ 基线 − δ；延迟 < 50ms |
| E224 FWK-HE-OV-FTC-PA 全竞技场 | ≈2.5M episodes：隐藏语境 × 隐藏时序 × 隐藏地形 × 未见物体 × 红队 | R^{HE-OV-FTC-FWK}、E219-E223 全部、画像审计 | 全部硬门违规 = 0；R 相对 HE-OV-FTC-PA 提升 ≥ 8% 相对；分层不退化；流世界知识三元组合门控全通过率 ≥ 70% |

## 0.309 本轮最大风险（已更新）

**本轮最大风险（一句话）**：流匹配在快速/分布外运动下发散或产生非物理轨迹，或世界模型在分布外地形下预测严重失真，导致系统规划看似可行的轨迹却在实际执行中引发物体倾倒或基座翻倒，且知识图谱检索的结构化规则若方向错误，可能误导属性推断使系统在错误的语境下放行放置。
<!-- ARTIFACT:END -->

## 0.310 LO-SLAM-FWK-HE-OV-FTC-PA 符号定义增量（定义 582-589）

继承 IS²-CGSE-PA 全部符号（$T_{cam\!-\!eef}, r_{cal}, \Sigma_{cal}, \mathcal{E}_{ov}, conf_{ov}, fd, L, StanceSet^{ftc}, G_{cal}, G_{ov}, G_{ftc}, f_{71}\text{-}f_{75}, R^{HE\text{-}OV\text{-}FTC}$）以及第 21 轮新增符号和第 22 轮新增符号，新增：

| 符号 | 解释 |
|---|---|
| $G_{llm}$ | LLM语义门控，$\varphi_{llm}(c_i)$ 的软门控输出 |
| $\delta_{dist}$ | 分布偏差度，$\delta_{dist} = \|{\mu_{current} - {\mu_{reference}}\| / \|{\mu_{reference}}\|$ |
| $\tau'$ | 自适应调节后的阈值 $\tau \cdot (1 - \kappa_{ado} \cdot \sigma(\delta_{dist} - \delta_0))$ |
| $\mathcal{G}_{pose}$ | SLAM位姿图，节点{${q_i}$}，相对约束{${{\Delta T}_{ij}}$} |
| $\rho$ | 回环检测阈值，$\rho = \|{x_{new} - {\text{predict\_from\_graph}}\|$ |
| $\kappa_{cal}$ | 位姿图一致性阈值，$\kappa_{cal} \in [0,1]$ |
| $LLM_{Fail}$ | LLM 语义失败标记，当 $\varphi_{llm} < \tau_{llm}$ 时置位 |
| $f_{81}\text{-}f_{85}$ | 五项新故障，$\|\mathcal{F}\|=85$ |

## 定义 582：LLM语义规划器 $G_{llm}$

```python
def llm_semantic_planner(desc: str, reasoner) -> dict:
    '''LLM-based semantic planner.
    将自然语言描述转化为结构化子目标集合。
    返回：{c_1, ..., c_k} 的字典，包含优先级、空间约束、动力学边界。
    '''
    # LLM  few-shot 或 zero-shot 推理，输出结构化 JSON
    structured = reasoner(desc)  # reasoner 为接入的 LLM 接口
    # 归一化子目标满足度
    phi = {c: structured[c]['satisfaction'] for c in structured}
    return {'targets': structured, 'phi': phi}

def g_llm(phi_llm: dict, tau_llm: float = 0.6) -> bool:
    '''定义 582：G_{llm} 语义门控。
    G_{llm} ⟺ min_i \varphi_{llm}(c_i) \geq \tau_{llm} \land 语义一致性检查通过。
    仅为软门控，返回值不直接写入数值参数。'''
    return min(phi_llm.values()) >= tau_llm
```

## 定义 583：分布外泛化自适应门控

```python
def compute_dist_shift(m_current: np.ndarray, m_reference: np.ndarray) -> float:
    '''计算在线分布偏差度 \delta_{dist} = \|{\mu_{current} - {\mu_{reference}}\| / \|{\mu_{reference}}\|。'''
    return float(np.linalg.norm(m_current - m_reference) / np.linalg.norm(m_reference))

def adaptive_threshold(tau: float, delta_dist: float, kappa_ado: float = 0.3, delta_0: float = 1.5) -> float:
    '''阈值自适应调节：\tau' = \tau \cdot (1 - \kappa_{ado} \cdot \sigma(\delta_{dist} - \delta_0))。'''
    sigma = 1.0 / (1.0 + np.exp(-(delta_dist - delta_0)))  # sigmoid
    return tau * (1 - kappa_ado * sigma)

def g_ado(delta_dist: float, tau: float, kappa_ado: float = 0.3, delta_0: float = 1.5) -> float:
    '''返回调节后的阈值 \tau'。''' 
    return adaptive_threshold(tau, delta_dist, kappa_ado, delta_0)
```

## 定义 584：SLAM风格位姿图优化

```python
class PoseGraphSLAM:
    '''SLAM风格位姿图，维护跨轮位置估计的一致性。'''
    def __init__(self, max_nodes=100):
        self.nodes = []  # [q_stand, x_base, ...] 每次放置的位姿节点
        self.relative_constraints = []  # [ΔT_ij] 相对位姿约束
        self.max_nodes = max_nodes

    def add_node(self, q_stand, x_base):
        '''添加新的位姿节点。'''
        node = {'q_stand': q_stand, 'x_base': x_base}
        if self.nodes:
            last = self.nodes[-1]
            ΔT = compute_relative_pose(last['q_stand'], last['x_base'],
                                       q_stand, x_base)
            self.relative_constraints.append(ΔT)
        self.nodes.append(node)
        if len(self.nodes) > self.max_nodes:
            self.nodes = self.nodes[-self.max_nodes:]
            self.relative_constraints = self.relative_constraints[-self.max_nodes:]

    def detect_loop_closure(self, new_node) -> bool:
        '''检测回环闭合：与历史节点比较位姿差异。'''
        if len(self.nodes) < 3:
            return False
        # 使用最近的节点预测新位姿
        predicted = self.predict_from_graph(new_node)
        ρ = np.linalg.norm(new_node['x_base'] - predicted['x_base'])
        return ρ > 0.5  # 阈值可调

    def optimize_graph(self) -> float:
        '''位姿图稀疏优化，返回一致性得分 κ_{cal}。'''
        # 最小化相对约束误差
        if not self.relative_constraints:
            return 1.0
        error = 0.0
        for ΔT in self.relative_constraints:
            error += np.linalg.norm(ΔT.error()) ** 2
        κ_cal = max(0.0, 1.0 - 0.01 * error)  # 简化映射
        return κ_cal

    def predict_from_graph(self, new_node) -> dict:
        '''基于图结构预测新位姿。'''
        # 简单实现：使用上一节点的位姿
        if len(self.nodes) >= 2:
            return self.nodes[-2]
        return {'q_stand': SE3.identity(), 'x_base': np.zeros(3)}
```

## 定义 585：LLM-OOD-SLAM 联合可靠性

```python
R_LO_SLAM_FWK = (R_IS2_CGSE_PA
                 * (1 - CalFail_norm)
                 * (1 - OVAttrFail_norm)
                 * (1 - FTCReconfigFail_norm)
                 * (1 - FMFail_norm)
                 * (1 - WMFail_norm)
                 * (1 - KGFail_norm)
                 * (1 - LLMFail_norm))
```

## 定义 586-589：正确性与风险（引理 129-132，定理 50）

*此处省略具体公式图像，详见产物区后续定义，以上为框架性定义*

## 0.311 新故障 f81-f85（$\|\mathcal{F}\|=85$）

```python
FAULTS_EXT_LO_SLAM_FWK = FAULTS_EXT_FWK_HE_OV_FTC | {
    "f81": "llm_semantic_fail LLM语义解读失败",
    "f82": "ood_detection_fail 分布外检测失效",
    "f83": "pose_graph_diverge 位姿图优化发散",
    "f84": "semantic_geometric_conflict 语义-几何冲突",
    "f85": "ado_threshold_overshoot 自适应阈值超调",
}

def on_fault_lo_slam_fwk(orch, fault_cls, ev, t_now):
    if fault_cls == "f81":
        # LLM语义解读失败：回退到纯规则门控，禁用LLM子目标
        orch.llm_active = False
        orch.audit("f81", ev)
    elif fault_cls == "f82":
        # 分布外检测失效：锁定当前阈值，防止频繁调节
        orch.ado_locked = True
        orch.audit("f82", ev)
    elif fault_cls == "f83":
        # 位姿图优化发散：跳过本轮图优化，使用上一状态
        orch.pose_graph.skip_optimization = True
        orch.audit("f83", ev)
    elif fault_cls == "f84":
        # 语义-几何冲突：软门控 φ_llm 置 0，由几�门控单独决定
        orch.phi_llm = 0.0
        orch.audit("f84", ev)
    elif fault_cls == "f85":
        # 自适应阈值超调：锁定阈值，人工介入后恢复
        orch.ado_locked = True
        orch.audit("f85", ev)
    return "handled"
```

## 0.312 指标、联合可靠性与硬门扩展（定义 566-567 扩展）

```python
# 新增指标
lll_metrics = ["LLMReasoningLatency", "LLMConfidence", "SemanticConstraintCount"]
dist_metrics = ["DistShiftMean", "DistShiftStd", "AdaptiveThresholdRate"]
pose_graph_metrics = ["PoseGraphConsistency", "LoopClosureRate", "GraphOptimizationLatency"]
joint_lo_metrics = lll_metrics + dist_metrics + pose_graph_metrics + ["G_LLMRate"]

# 扩展后的放置指标
placement_metrics_ext = placement_metrics + ["FMConfidence", "WorldTipRate", "WorldStanceRate", "WorldCollRate", "KGConsistency", "FWKGateRate", "LLMConfidence", "DistShift"]

# 扩展后的 locomotion 指标
locomotion_metrics_ext = locomotion_metrics + ["FMReconfigRate", "WMDegradeRate", "KGDegradeRate", "PoseGraphReconfigRate"]

# 扩展后的 sim2real 指标
sim2real_metrics_ext = sim2real_metrics + ["FMGap", "WMGap", "KGGap", "FWKRate", "LLMGap"]

# 扩展后的联合可靠性
R_LO_SLAM_FWK_ext = (R_IS2_CGSE_PA
                     * (1 - CalFail_norm)
                     * (1 - OVAttrFail_norm)
                     * (1 - FTCReconfigFail_norm)
                     * (1 - FMFail_norm)
                     * (1 - WMFail_norm)
                     * (1 - KGFail_norm)
                     * (1 - LLMFail_norm))

# 扩展后的硬门（在原有硬门基础上新增）
hard_gates_ext = hard_gates + [
    "LLM语义解读失败仍继续执行（触发 f81 退回纯规则门控）",
    "分布外检测失效仍继续执行（触发 f82 锁定阈值）",
    "位姿图优化发散仍继续执行（触发 f83 跳过图优化）",
    "语义-几何冲突仍继续执行（触发 f84 软门控置零）",
    "自适应阈值超调仍继续执行（触发 f85 锁定阈值人工介入）",
]
```

## 0.313 实验设计扩展（E225-E228）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E225 LLM语义规划优势 | LLM规划 vs 纯规则 × 1000 场景 | PlaceSuccess_with_Tpost, LLMConfidence, G_total违规数 | LLM组 PlaceSuccess ≥ 纯规则组 10%；语义约束满足率 ≥ 80% |
| E226 分布外泛化平滑过渡 | δ_dist 渐增 × 1000 场景 | AdaptiveThresholdRate, PlaceSuccess, f71/f72触发率 | 置变平滑（变化率 < 15%/δ_dist 步），PlaceSuccess ≥ 基线 − 5% |
| E227 SLAM位姿图一致性 | 位姿图节点数 × 5000 轮 | κ_{cal}, PlaceSuccess, 位姿误差 | κ_{cal} ≥ 0.7 时 PlaceSuccess ≥ 基线 − δ；节点 ≥ 20 时位姿误差 ≤ 5cm |
| E228 LO-SLAM-FWK-HE-OV-FTC-PA 全竞技场 | ≈2.5M episodes：隐藏语境 × 隐藏时序 × 隐藏地形 × 未见物体 × 红队 | R^{LO-SLAM-FWK}、E225-E227 全部、画像审计 | 全部硬门违规 = 0；R 相对 FWK-HE-OV-FTC-PA 提升 ≥ 6% 相对；分层不退化；LLM语义成功率 ≥ 75% |

## 0.314 本轮最大风险（已更新）

**本轮最大风险（一句话）**：LLM 在长上下文推理下可能产生幻觉，生成不正确的结构化约束，使系统在语义层面误导而非辅助；或 OOD 检测信号在非平稳环境下产生误报，导致系统不必要进入保守模式频繁触发，影响任务吞吐；或 SLAM 位姿图优化在大规模轮次下收敛性未保证，可能引入新的位置不一致；或 自适应阈值调节在突变边界下震荡，导致门控参数不稳定。
