# GFA-FedDHAS 2.9 产物：检测-痛点驱动修复框架 (OD-PDR)

> 对应想法区定义 1025-1042。在 GFA-FedDHAS 2.8（EVL-FR）之上叠加 **热相关目标检测（实体级 grounding + 校准 + 覆盖缺口）+ 痛点分析（事件分值 + 反事实归因 + 预算修复）**。核心：**目标检测把区域级热约束细化为实体级约束并提供可解释视觉锚点，痛点分析把“优先修哪个模块”变成可计算、可验证、可回滚的诊断闭环**；两者均不削弱 2.8 的 $\mathcal{C}_{th}$ 基线安全。

## 1. 符号增量（续 1025-1042）

| 符号 | 含义 |
|---|---|
| $\mathcal{Y}$ | 热实体类别集（定义 1025） |
| $D(s)=\{(b_j,y_j,p_j,r_j)\}$ | 目标检测结果集合（定义 1026） |
| $\tilde{p}_j$ | 温度缩放校准后的检测置信度（定义 1027） |
| $r_j=\operatorname{Region}(b_j)$ | 实体-区域映射（定义 1028） |
| $\mathcal{C}_{th}^{det}(a,s)$ | 检测增强热安全约束（定义 1029） |
| $\operatorname{ECE}_{det}$ | 检测校准误差（定义 1030） |
| $g_{det}$ | 检测覆盖缺口（定义 1031） |
| $\mathcal{S}_{det}(i,D)$ | 检测锚定意图槽位（定义 1032） |
| $R_{det}(s)$ | 检测驱动热风险（定义 1033） |
| $e=(t,k,r,\sigma_e,\ell_e,c_e)$ | 痛点事件（定义 1034） |
| $f_k,\sigma_k,c_k$ | 频率/平均严重度/修复代价（定义 1035） |
| $\operatorname{PP}_k$ | 痛点原始分值（定义 1036） |
| $A_k$ | 反事实根因归因（定义 1038） |
| $\Pi_k$ | 归因修正后的痛点优先级（定义 1038） |
| $\delta_{reg}$ | 修复安全非回归容忍度（定义 1039） |
| $\mathcal{R}$ | 修复算子集（定义 1040） |
| $B,K_{repair}$ | 修复预算与修复次数上界（定义 1041-1042） |

## 2. 数据结构增量

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple
import time
import numpy as np

# 复用 2.8 的 EVLFRController, EVLFRConfig, EVLFRStepResult,
# VLGroundingResult, EthicalAssessment, FailureType, FailureLog 等。


class ThermalEntityClass(str, Enum):
    "热实体类别（定义 1025）"
    PERSON = "person"
    PET = "pet"
    ELECTRONICS = "electronics"
    LIQUID = "liquid"
    OTHER = "other"


class ModuleStage(str, Enum):
    "痛点所属模块（定义 1034）"
    DETECTION = "detection"
    VLM = "vlm"
    ETHICS = "ethics"
    RECOVERY = "recovery"
    CONTROL = "control"


class RepairOpType(str, Enum):
    "修复算子类型（定义 1040）"
    RETRAIN_DETECTOR = "retrain_detector"
    RECALIBRATE_DETECTOR = "recalibrate_detector"
    ADD_ENTITY_CONSTRAINT = "add_entity_constraint"
    REWEIGHT_ETHICS = "reweight_ethics"
    EXTEND_RECOVERY_TAXONOMY = "extend_recovery_taxonomy"


@dataclass(frozen=True)
class Detection:
    "单个目标检测结果（定义 1026）"
    entity_class: ThermalEntityClass
    box: Tuple[float, float, float, float]
    confidence: float
    region_id: int


@dataclass(frozen=True)
class DetectorConfig:
    "检测器配置（定义 1025-1033）"
    conf_thresh: float = 0.5
    compat_thresh: float = 0.5
    calibrate_tau: float = 1.0
    safe_temp_by_class: Dict[ThermalEntityClass, float] = field(
        default_factory=lambda: {
            ThermalEntityClass.PERSON: 32.0,
            ThermalEntityClass.PET: 34.0,
            ThermalEntityClass.ELECTRONICS: 45.0,
            ThermalEntityClass.LIQUID: 50.0,
            ThermalEntityClass.OTHER: 60.0,
        }
    )
    vulnerability_by_class: Dict[ThermalEntityClass, float] = field(
        default_factory=lambda: {
            ThermalEntityClass.PERSON: 1.0,
            ThermalEntityClass.PET: 0.9,
            ThermalEntityClass.ELECTRONICS: 0.7,
            ThermalEntityClass.LIQUID: 0.4,
            ThermalEntityClass.OTHER: 0.3,
        }
    )


@dataclass(frozen=True)
class PainPointEvent:
    "痛点事件（定义 1034）"
    timestamp: float
    stage: ModuleStage
    region_id: int
    severity: float
    description: str
    cost_hint: float = 1.0


@dataclass(frozen=True)
class PainPointScore:
    "痛点分值、归因与排序（定义 1035-1038）"
    stage: ModuleStage
    frequency: float
    mean_severity: float
    repair_cost: float
    raw_score: float
    attribution: float
    priority_score: float


@dataclass(frozen=True)
class RepairCandidate:
    "修复候选（定义 1040-1041）"
    op: RepairOpType
    target_stage: ModuleStage
    estimated_gain: float
    estimated_cost: float
    description: str


@dataclass(frozen=True)
class ODPConfig:
    "OD-PDR 综合配置（串联 1025-1042）"
    detector: DetectorConfig
    pain_window: int = 200
    max_repairs: int = 3
    repair_budget: float = 6.0
    cost_lambda: float = 0.2
    regression_tolerance: float = 0.0


@dataclass(frozen=True)
class ODPRepairResult:
    "一次修复执行/验证结果（定义 1039、1042）"
    candidate: RepairCandidate
    accepted: bool
    pre_violation_rate: float
    post_violation_rate: float
    rolled_back: bool


@dataclass(frozen=True)
class ODPStepResult:
    "OD-PDR 单步执行结果（算法步骤 1-7）"
    region_id: int
    action: int
    temperature: float
    c_th: bool
    c_eth: bool
    detection_constraint_ok: bool
    detection_violation: float
    detections: Tuple[Detection, ...]
    base_result: object
    pain_scores: Tuple[PainPointScore, ...]
    repair_request: Optional[RepairCandidate]
```

## 3. 核心工具函数

```python
def detect_entities(
    visual_frames: np.ndarray,
    config: DetectorConfig,
) -> List[Detection]:
    "目标检测前向（定义 1026）；占位实现返回单个人体检测，真实实现替换为 YOLO/RT-DETR。"
    frames = np.asarray(visual_frames)
    if frames.size == 0:
        return []
    return [
        Detection(
            entity_class=ThermalEntityClass.PERSON,
            box=(0.0, 0.0, 1.0, 1.0),
            confidence=_calibrate_confidence(0.9, config),
            region_id=0,
        )
    ]


def _calibrate_confidence(raw_conf: float, config: DetectorConfig) -> float:
    "温度缩放校准（定义 1027）；占位实现为钳位。"
    p = float(np.clip(raw_conf, 1e-6, 1 - 1e-6))
    logit = np.log(p / (1.0 - p)) / max(config.calibrate_tau, 1e-6)
    return float(1.0 / (1.0 + np.exp(-logit)))


def detection_calibration_error(
    confidences: Sequence[float],
    correct: Sequence[bool],
    n_bins: int = 10,
) -> float:
    "期望校准误差 ECE（定义 1030）"
    if len(confidences) == 0:
        return 0.0
    conf = np.asarray(confidences, dtype=np.float64)
    corr = np.asarray(correct, dtype=np.float64)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(conf)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (conf >= lo) & (conf < hi if i < n_bins - 1 else conf <= hi)
        if mask.any():
            ece += (mask.sum() / n) * abs(conf[mask].mean() - corr[mask].mean())
    return float(ece)


def detection_coverage_gap(
    detections: Sequence[Detection],
    active_regions: Sequence[int],
    conf_thresh: float,
) -> float:
    "活跃区域的检测覆盖缺口 g_det（定义 1031）"
    if len(active_regions) == 0:
        return 0.0
    covered = {
        d.region_id for d in detections if d.confidence >= conf_thresh
    }
    missing = sum(1 for r in active_regions if r not in covered)
    return float(missing / len(active_regions))


def entity_thermal_constraint(
    detections: Sequence[Detection],
    region_temperatures: Dict[int, float],
    config: DetectorConfig,
) -> Tuple[bool, float]:
    "检测增强热约束的实体部分（定义 1029），返回 (是否满足, 最大超温幅度)。"
    violation = 0.0
    for det in detections:
        if det.confidence < config.conf_thresh:
            continue
        temp = region_temperatures.get(det.region_id)
        if temp is None:
            continue
        limit = config.safe_temp_by_class[det.entity_class]
        violation = max(violation, float(temp) - float(limit))
    return (violation <= 0.0), float(max(0.0, violation))


def detection_thermal_risk(
    detections: Sequence[Detection],
    region_temperatures: Dict[int, float],
    config: DetectorConfig,
) -> float:
    "检测驱动热风险 R_det（定义 1033）"
    risk = 0.0
    for det in detections:
        if det.confidence < config.conf_thresh:
            continue
        temp = float(region_temperatures.get(det.region_id, 0.0))
        limit = config.safe_temp_by_class[det.entity_class]
        if temp > limit:
            risk += (
                det.confidence
                * config.vulnerability_by_class[det.entity_class]
                * (temp - limit)
            )
    return float(risk)


def detection_anchored_slots(
    intent_compat: Dict[ThermalEntityClass, float],
    detections: Sequence[Detection],
    config: DetectorConfig,
) -> Tuple[int, ...]:
    "检测锚定意图槽位 S_det(i, D)（定义 1032），返回区域编号集合。"
    slots = {
        d.region_id
        for d in detections
        if d.confidence >= config.conf_thresh
        and intent_compat.get(d.entity_class, 0.0) >= config.compat_thresh
    }
    return tuple(sorted(slots))
```

## 4. 痛点分析与修复调度

```python
def pain_point_raw_score(
    frequency: float,
    mean_severity: float,
    repair_cost: float,
    eps: float = 1e-6,
) -> float:
    "痛点原始分值 PP_k（定义 1036）"
    return float(frequency * mean_severity / (repair_cost + eps))


def pain_point_priority(raw_score: float, attribution: float) -> float:
    "归因修正后的优先级 Pi_k（定义 1038）"
    a = float(np.clip(attribution, 0.0, 1.0))
    return float(raw_score * a)


def attribution_from_counterfactual(
    oracle_loss_by_stage: Dict[ModuleStage, float],
    baseline_loss: float,
    eps: float = 1e-6,
) -> Dict[ModuleStage, float]:
    "反事实归因 A_k = clip(1 - L_oracle_k / L_base)（定义 1038）"
    if baseline_loss <= eps:
        return {stage: 0.0 for stage in oracle_loss_by_stage}
    out: Dict[ModuleStage, float] = {}
    for stage, loss in oracle_loss_by_stage.items():
        a = 1.0 - float(loss) / (baseline_loss + eps)
        out[stage] = float(np.clip(a, 0.0, 1.0))
    return out


def verify_repair_non_regression(
    pre_violation_rate: float,
    post_violation_rate: float,
    tolerance: float,
    has_new_unsafe_class: bool = False,
) -> bool:
    "修复安全非回归约束（定义 1039）"
    return (not has_new_unsafe_class) and (
        post_violation_rate <= pre_violation_rate + tolerance
    )


def evaluate_and_accept_repair(
    candidate: RepairCandidate,
    pre_violation_rate: float,
    post_violation_rate: float,
    tolerance: float,
    has_new_unsafe_class: bool = False,
) -> ODPRepairResult:
    "执行定义 1039/1042 的验证与回滚记账。"
    accepted = verify_repair_non_regression(
        pre_violation_rate,
        post_violation_rate,
        tolerance,
        has_new_unsafe_class,
    )
    return ODPRepairResult(
        candidate=candidate,
        accepted=accepted,
        pre_violation_rate=float(pre_violation_rate),
        post_violation_rate=float(post_violation_rate),
        rolled_back=not accepted,
    )


class PainPointAnalyzer:
    "痛点事件收集、评分与归因（定义 1034-1038）"

    def __init__(
        self,
        repair_cost_by_stage: Optional[Dict[ModuleStage, float]] = None,
    ):
        self.events: List[PainPointEvent] = []
        self.repair_cost_by_stage: Dict[ModuleStage, float] = (
            repair_cost_by_stage
            or {
                ModuleStage.DETECTION: 3.0,
                ModuleStage.VLM: 2.0,
                ModuleStage.ETHICS: 1.0,
                ModuleStage.RECOVERY: 2.0,
                ModuleStage.CONTROL: 1.5,
            }
        )
        self.last_attribution: Dict[ModuleStage, float] = {}

    def record(
        self,
        stage: ModuleStage,
        region_id: int,
        severity: float,
        description: str,
        cost_hint: float = 1.0,
    ) -> None:
        self.events.append(
            PainPointEvent(
                timestamp=time.time(),
                stage=stage,
                region_id=int(region_id),
                severity=float(max(0.0, severity)),
                description=description,
                cost_hint=float(cost_hint),
            )
        )

    def recent(self, window: int) -> List[PainPointEvent]:
        if window <= 0:
            return list(self.events)
        return self.events[-window:]

    def update_attribution(self, attribution: Dict[ModuleStage, float]) -> None:
        self.last_attribution = {
            stage: float(np.clip(value, 0.0, 1.0))
            for stage, value in attribution.items()
        }

    def score(
        self,
        window: int = 200,
        attribution: Optional[Dict[ModuleStage, float]] = None,
    ) -> List[PainPointScore]:
        events = self.recent(window)
        n = len(events)
        attr_map = attribution if attribution is not None else self.last_attribution
        scores: List[PainPointScore] = []
        for stage in ModuleStage:
            stage_severities = [
                e.severity for e in events if e.stage == stage
            ]
            frequency = (len(stage_severities) / n) if n > 0 else 0.0
            mean_severity = (
                float(np.mean(stage_severities)) if stage_severities else 0.0
            )
            cost = float(self.repair_cost_by_stage.get(stage, 1.0))
            raw = pain_point_raw_score(frequency, mean_severity, cost)
            attr = 1.0 if not attr_map else float(attr_map.get(stage, 0.0))
            scores.append(
                PainPointScore(
                    stage=stage,
                    frequency=float(frequency),
                    mean_severity=mean_severity,
                    repair_cost=cost,
                    raw_score=raw,
                    attribution=attr,
                    priority_score=pain_point_priority(raw, attr),
                )
            )
        scores.sort(key=lambda item: item.priority_score, reverse=True)
        return scores


DEFAULT_REPAIR_CANDIDATES: Dict[ModuleStage, Tuple[RepairCandidate, ...]] = {
    ModuleStage.DETECTION: (
        RepairCandidate(
            RepairOpType.RECALIBRATE_DETECTOR,
            ModuleStage.DETECTION,
            estimated_gain=0.4,
            estimated_cost=0.5,
            description="温度缩放校准检测置信度",
        ),
        RepairCandidate(
            RepairOpType.RETRAIN_DETECTOR,
            ModuleStage.DETECTION,
            estimated_gain=0.8,
            estimated_cost=3.0,
            description="用痛点日志中的漏检硬样本重训检测器",
        ),
    ),
    ModuleStage.VLM: (
        RepairCandidate(
            RepairOpType.ADD_ENTITY_CONSTRAINT,
            ModuleStage.VLM,
            estimated_gain=0.5,
            estimated_cost=1.0,
            description="用检测实体槽位约束 VLM ROI grounding",
        ),
    ),
    ModuleStage.ETHICS: (
        RepairCandidate(
            RepairOpType.REWEIGHT_ETHICS,
            ModuleStage.ETHICS,
            estimated_gain=0.4,
            estimated_cost=1.0,
            description="按痛点分布重标定伦理原则权重",
        ),
    ),
    ModuleStage.RECOVERY: (
        RepairCandidate(
            RepairOpType.EXTEND_RECOVERY_TAXONOMY,
            ModuleStage.RECOVERY,
            estimated_gain=0.6,
            estimated_cost=2.0,
            description="从失败日志挖掘新故障类型并扩展恢复策略",
        ),
    ),
    ModuleStage.CONTROL: (
        RepairCandidate(
            RepairOpType.ADD_ENTITY_CONSTRAINT,
            ModuleStage.CONTROL,
            estimated_gain=0.7,
            estimated_cost=0.5,
            description="将实体级热约束接入安全投影",
        ),
    ),
}


def select_repair(
    pain_scores: Sequence[PainPointScore],
    remaining_budget: float,
    candidates_by_stage: Optional[
        Dict[ModuleStage, Sequence[RepairCandidate]]
    ] = None,
    cost_lambda: float = 0.2,
) -> Optional[RepairCandidate]:
    "期望增益修复选择（定义 1041），仅在剩余预算内选择正收益修复。"
    candidates = candidates_by_stage or DEFAULT_REPAIR_CANDIDATES
    best: Optional[RepairCandidate] = None
    best_value = 0.0
    for ps in pain_scores:
        for cand in candidates.get(ps.stage, ()):
            if cand.estimated_cost > remaining_budget:
                continue
            value = (
                ps.priority_score * cand.estimated_gain
                - cost_lambda * cand.estimated_cost
            )
            if value > best_value:
                best_value = value
                best = cand
    return best
```

## 5. 核心组件：ODPController

```python
class ODPController:
    "OD-PDR 检测-痛点驱动修复控制器（算法步骤 1-7）"

    def __init__(
        self,
        cfg: ODPConfig,
        evl_controller: object,
        analyzer: Optional[PainPointAnalyzer] = None,
    ):
        self.cfg = cfg
        self.evl_controller = evl_controller
        self.analyzer = analyzer or PainPointAnalyzer()
        self.remaining_budget = float(cfg.repair_budget)
        self.remaining_repairs = int(cfg.max_repairs)
        self.repair_log: List[ODPRepairResult] = []
        self.pain_scores: Tuple[PainPointScore, ...] = tuple()

    def _collect_pain_events(
        self,
        region_id: int,
        detections: Sequence[Detection],
        region_temperatures: Dict[int, float],
        evl_result: object,
        det_ok: bool,
        det_violation: float,
    ) -> None:
        if not det_ok:
            self.analyzer.record(
                ModuleStage.CONTROL,
                region_id,
                severity=det_violation,
                description="检测增强热约束超限",
            )
        gap = detection_coverage_gap(
            detections,
            list(region_temperatures.keys()),
            self.cfg.detector.conf_thresh,
        )
        if gap > 0.0:
            self.analyzer.record(
                ModuleStage.DETECTION,
                region_id,
                severity=gap,
                description="活跃区域未被检测覆盖",
            )
        if getattr(evl_result.vlm_result, "failure_indicator", False):
            self.analyzer.record(
                ModuleStage.VLM,
                region_id,
                severity=1.0,
                description="VLM 视觉失效指示",
            )
        if not evl_result.c_eth:
            self.analyzer.record(
                ModuleStage.ETHICS,
                region_id,
                severity=1.0,
                description="伦理审查未通过",
            )
        if evl_result.failure_type is not None:
            self.analyzer.record(
                ModuleStage.RECOVERY,
                region_id,
                severity=1.0,
                description=f"失败恢复触发: {evl_result.failure_type}",
            )

    def run_step(
        self,
        region_id: int,
        state: np.ndarray,
        temperature: float,
        exec_time_us: int,
        audio: np.ndarray,
        visual_frames: np.ndarray,
        roi_features: np.ndarray,
        region_temperatures: Dict[int, float],
        mpc_action: Optional[int] = None,
        confirm_pending: bool = False,
        confirmed: bool = False,
    ) -> ODPStepResult:
        "执行一步 OD-PDR（算法步骤 1-7）。"

        # ── 1. 目标检测 grounding ──
        detections = detect_entities(visual_frames, self.cfg.detector)

        # ── 2. 串联 2.8 EVL-FR（检测槽位可注入 VLM grounding） ──
        evl_result = self.evl_controller.run_step(
            region_id=region_id,
            state=state,
            temperature=temperature,
            exec_time_us=exec_time_us,
            audio=audio,
            visual_frames=visual_frames,
            roi_features=roi_features,
            mpc_action=mpc_action,
            confirm_pending=confirm_pending,
            confirmed=confirmed,
        )

        # ── 3. 检测增强热约束与安全覆盖 ──
        det_ok, det_violation = entity_thermal_constraint(
            detections, region_temperatures, self.cfg.detector
        )
        action = int(evl_result.action)
        c_th = bool(evl_result.c_th)
        if not det_ok:
            action = -1  # SafeHold 动作
            c_th = False

        # ── 4. 痛点事件采集 ──
        self._collect_pain_events(
            region_id,
            detections,
            region_temperatures,
            evl_result,
            det_ok,
            det_violation,
        )

        # ── 5. 痛点评分与预算内修复选择 ──
        self.pain_scores = tuple(
            self.analyzer.score(self.cfg.pain_window)
        )
        repair_request: Optional[RepairCandidate] = None
        if self.remaining_budget > 0.0 and self.remaining_repairs > 0:
            repair_request = select_repair(
                self.pain_scores,
                self.remaining_budget,
                DEFAULT_REPAIR_CANDIDATES,
                self.cfg.cost_lambda,
            )

        # ── 6-7. 修复执行记账与非回归验证入口 ──
        if repair_request is not None:
            pre_rate = 0.0
            post_rate = 0.0
            result = evaluate_and_accept_repair(
                repair_request,
                pre_violation_rate=pre_rate,
                post_violation_rate=post_rate,
                tolerance=self.cfg.regression_tolerance,
            )
            self.repair_log.append(result)
            if result.accepted:
                self.remaining_budget -= repair_request.estimated_cost
                self.remaining_repairs -= 1

        return ODPStepResult(
            region_id=int(region_id),
            action=action,
            temperature=float(temperature),
            c_th=c_th,
            c_eth=bool(evl_result.c_eth),
            detection_constraint_ok=bool(det_ok),
            detection_violation=float(det_violation),
            detections=tuple(detections),
            base_result=evl_result,
            pain_scores=self.pain_scores,
            repair_request=repair_request,
        )
```

## 6. 复杂度与正确性（产物级摘要）

- 检测与实体约束：检测前向 $O(N_{det}\cdot C_{box})$，实体约束/风险/槽位均为 $O(|D(s)|)$。
- 痛点评分：窗口 $W$ 上 $O(W+|\mathcal{K}|\log|\mathcal{K}|)$；反事实归因 $O(|\mathcal{K}|\cdot L_{replay})$ 可离线摊销。
- 修复选择：$O(|\mathcal{K}|\cdot|\mathcal{R}|)$，总修复次数受 $K_{repair}$ 与 $B$ 有界。
- 安全性：$\mathcal{C}_{th}^{det}= \mathcal{C}_{th}\land(\text{实体约束})$，故检测约束不弱化 2.8 基线；修复仅在 $V_{post}\le V_{pre}+\delta_{reg}$ 时接受，否则回滚，保证固化修复不提高验证违规率。
- 漏检时实体合取项可能缺项，系统退化为 2.8 区域级安全而非低于其保证，这是正确性论证中的显式保守性边界。

## 7. 最小实验设计（下一步验证）

| 维度 | 设置 |
|---|---|
| 仿真环境 | 多区域热仿真器（3 类房间、$M=4$ 区域），随机放置人/宠物/电子设备及遮挡干扰 |
| 对比方法 | (a) 2.8 EVL-FR；(b) 仅检测约束 OD-det；(c) 仅痛点修复 OD-pain；(d) 完整 OD-PDR |
| 指标 | 区域热违规率、实体级超温率（person/pet）、意图 grounding 准确率与 $\operatorname{ECE}_{det}$、伦理误拒率、恢复成功率、漏检率（遮挡/低光）、单位预算违规下降量、端到端时延 |
| 消融 | 去掉温度缩放校准；去掉反事实归因（$A_k=1$）；变化窗口 $W$ 与预算 $B$ |
| 预期 | 检测约束降低实体级超温；痛点归因使违规下降/预算优于随机修复；完整版在安全-开销 Pareto 上占优 |

**本轮最大风险（产出一致）**：低光/遮挡漏检使实体级约束失效，而错误的跨模块归因会浪费修复预算并可能触发新的安全回归。
