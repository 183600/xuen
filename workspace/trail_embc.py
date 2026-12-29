#!/usr/bin/env python3
"""TRAIL-EMBC: Transferable, Instruction-grounded, LAtIty-aware Embodied Multi-modal Behavioral Controller.

纯标准库实现，用于演示：
  1) 自然语言指令 -> 类型化任务 IR -> 可验证块序列（组合编译 + 歧义检测）
  2) 跨域技能迁移：不变量编码 + 领域适配器 + 负迁移门控
  3) 与 LD-ROS-EMBC 块执行/延迟/安全执行器的衔接（合成仿真）
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Callable, Any
import math
import re

# ---------------------------------------------------------------------------
# 基础数据结构
# ---------------------------------------------------------------------------

@dataclass
class Goal:
    verb: str                    # approach / grasp / carry / place / handoff / navigate
    obj: Optional[str] = None
    target: Optional[str] = None
    attrs: List[str] = field(default_factory=list)


@dataclass
class TaskIR:
    instruction: str
    goals: List[Goal]
    constraints: List[str]
    ambiguity: float
    confidence: float
    missing: List[str]
    paraphrase_key: str = ""


@dataclass
class Chunk:
    name: str
    kind: str
    obj: Optional[str]
    target: Optional[str]
    pre: Tuple[str, ...]
    eff: Dict[str, bool]
    verify_key: str
    material_domain: str = "any"
    passed: bool = False
    confidence: float = 0.0
    transfer_source: Optional[str] = None
    adapter: str = "invariant"
    transferred: bool = False


@dataclass
class SkillEntry:
    """源域上的可迁移技能条目：共享不变量策略 + 域适配参数。"""
    domain: str
    skill: str
    invariant_vec: List[float]
    error: float                 # 源域交叉验证误差
    samples: int = 200
    adapter_rank: int = 4
    risky: bool = False


# ---------------------------------------------------------------------------
# 1. 自然语言指令解析：NL -> 类型化 TaskIR
# ---------------------------------------------------------------------------

class InstructionParser:
    """规则化组合解析器（产物里替代 LLM 语义解析，接口可替换为指令微调模型）。

    支持中英文关键词、对象/属性抽取、时间顺序、安全约束与歧义检测。
    """

    KNOWN_OBJECTS = {
        "杯子": ("cup", ["fragile"]), "cup": ("cup", ["fragile"]),
        "玻璃杯": ("glass_cup", ["fragile"]), "玻璃": ("glass_cup", ["fragile"]),
        "瓶子": ("bottle", ["fragile"]), "bottle": ("bottle", ["fragile"]),
        "箱子": ("box", ["heavy"]), "box": ("box", ["heavy"]),
        "物体": ("object", []), "object": ("object", []), "它": ("pronoun", []),
        "积木": ("block", []), "block": ("block", []),
        "易碎杯子": ("glass_cup", ["fragile"]), "易碎品": ("fragile_item", ["fragile"]),
        "glass cup": ("glass_cup", ["fragile"]), "fragile item": ("fragile_item", ["fragile"]),
    }
    KNOWN_TARGETS = {
        "桌上": "table", "桌子": "table", "table": "table",
        "架子": "shelf", "架子上": "shelf", "shelf": "shelf",
        "右边的人": "person_right", "人": "person", "person": "person",
        "左边的人": "person_left", "托盘": "tray", "tray": "tray",
        "person on the right": "person_right", "person on the left": "person_left",
        "那边": "unspecified_region", "那里": "unspecified_region",
    }
    VERB_PATTERNS = [
        ("handoff", ["交接", "递给", "交给", "handoff", "hand over", "hand it over", "give"]),
        ("place", ["放到", "放在", "搬到", "移到", "put", "place", "move to"]),
        ("grasp", ["抓取", "抓住", "拿", "grasp", "pick", "grab"]),
        ("navigate", ["导航", "前往", "走到", "go to", "navigate", "move to"]),
        ("carry", ["搬运", "携带", "carry", "transport"]),
    ]
    CONSTRAINT_PATTERNS = [
        ("avoid_obstacle", ["不要碰", "别碰", "避开", "avoid", "don't hit"]),
        ("gentle", ["轻", "小心", "缓慢", "gentle", "careful", "slowly"]),
        ("secure", ["拿稳", "别掉", "抓稳", "secure", "don't drop"]),
        ("urgent", ["尽快", "马上", "紧急", "urgent", "asap", "quickly"]),
        ("fragile_guard", ["易碎", "fragile"]),
        ("heavy_guard", ["重物", "小心轻放", "heavy"]),
    ]

    def parse(self, text: str) -> TaskIR:
        norm = text.strip().lower()
        found_verbs: List[Tuple[int, str]] = []
        for verb, patterns in self.VERB_PATTERNS:
            for p in patterns:
                for m in re.finditer(re.escape(p), norm):
                    found_verbs.append((m.start(), verb))
        # 去重同一位置邻近重复，保留出现顺序
        found_verbs.sort()
        seq: List[str] = []
        for _, v in found_verbs:
            if not seq or seq[-1] != v:
                seq.append(v)

        # 规范动作序列
        goals: List[Goal] = []
        obj = self._extract_object(norm)
        target = self._extract_target(norm)
        attrs = self._extract_attrs(norm, obj)

        if "place" in seq or "carry" in seq:
            canonical = ["approach", "grasp", "carry", "place"]
        elif "handoff" in seq:
            canonical = ["approach", "grasp", "carry", "handoff"]
        elif "grasp" in seq:
            canonical = ["approach", "grasp"]
        elif "navigate" in seq:
            canonical = ["navigate"]
        else:
            canonical = []
        # 显式 handoff 追加在 place 之后（组合指令）
        if "handoff" in seq and "handoff" not in canonical:
            canonical.append("handoff")
        for v in canonical:
            goals.append(Goal(v, obj=obj, target=target if v in ("place", "handoff", "navigate") else None,
                              attrs=list(attrs)))

        constraints = [name for name, pats in self.CONSTRAINT_PATTERNS
                       if any(p in norm for p in pats)]
        # 属性蕴含约束
        if "fragile" in attrs and "fragile_guard" not in constraints:
            constraints.append("fragile_guard")
        if "heavy" in attrs and "heavy_guard" not in constraints:
            constraints.append("heavy_guard")

        missing = []
        if any(g.verb in ("grasp", "carry", "place", "handoff") for g in goals) and (obj is None or obj == "pronoun"):
            missing.append("object")
        if any(g.verb == "place" for g in goals) and target is None:
            missing.append("target")
        if any(g.verb == "handoff" for g in goals) and target in (None, "unspecified_region"):
            missing.append("handoff_recipient")
        if not goals:
            missing.append("action")
        if target == "unspecified_region":
            missing.append("deictic_target")

        # 歧义分数：缺失槽位、指代、欠指定目标
        ambiguity = min(1.0, 0.28 * len(missing) + (0.18 if "它" in norm or "那边" in norm else 0.0))
        if not goals:
            ambiguity = 1.0
        confidence = max(0.0, 1.0 - ambiguity - 0.03 * len(constraints))
        para = self._paraphrase_key(goals, constraints)
        return TaskIR(text, goals, constraints, round(ambiguity, 2),
                      round(confidence, 2), missing, para)

    def _extract_object(self, norm: str) -> Optional[str]:
        # 最长匹配优先，避免“杯子”抢先匹配“易碎杯子”
        for raw in sorted(self.KNOWN_OBJECTS, key=len, reverse=True):
            if raw in norm:
                return self.KNOWN_OBJECTS[raw][0]
        return None

    def _extract_attrs(self, norm: str, obj: Optional[str]) -> List[str]:
        attrs: List[str] = []
        if "易碎" in norm or "fragile" in norm:
            attrs.append("fragile")
        if "重" in norm or "heavy" in norm:
            attrs.append("heavy")
        if "热" in norm or "hot" in norm:
            attrs.append("hot")
        if obj:
            for raw, (canon, a) in self.KNOWN_OBJECTS.items():
                if raw in norm and canon == obj:
                    for x in a:
                        if x not in attrs:
                            attrs.append(x)
        return attrs

    def _extract_target(self, norm: str) -> Optional[str]:
        for raw in sorted(self.KNOWN_TARGETS, key=len, reverse=True):
            if raw in norm:
                return self.KNOWN_TARGETS[raw]
        if "那边" in norm or "那里" in norm:
            return "unspecified_region"
        return None

    @staticmethod
    def _paraphrase_key(goals: List[Goal], constraints: List[str]) -> str:
        g = "|".join(f"{x.verb}:{x.obj}:{x.target}:{','.join(sorted(x.attrs))}" for x in goals)
        c = ",".join(sorted(constraints))
        return f"{g}#{c}"


# ---------------------------------------------------------------------------
# 2. 组合编译器：TaskIR -> 可验证块序列
# ---------------------------------------------------------------------------

class ChunkCompiler:
    VERIFY = {
        "approach": "target_in_reach",
        "grasp": "grip_force_ok",
        "carry": "object_at_goal",
        "place": "pose_and_force_ok",
        "handoff": "handoff_ok",
        "navigate": "pose_reached",
    }
    EFF = {
        "approach": {"target_in_reach": True},
        "grasp": {"grasped": True, "grip_force_ok": True},
        "carry": {"object_at_goal": True},
        "place": {"placed": True, "pose_and_force_ok": True, "grasped": False},
        "handoff": {"handoff_ok": True, "grasped": False},
        "navigate": {"pose_reached": True},
    }

    def compile(self, ir: TaskIR) -> Tuple[List[Chunk], List[str]]:
        chunks: List[Chunk] = []
        errors: List[str] = []
        if not ir.goals:
            return chunks, ["empty_ir"]
        for idx, g in enumerate(ir.goals):
            kind = g.verb
            if kind not in self.VERIFY:
                errors.append(f"unsupported_skill:{kind}")
                continue
            pre = self._preconditions(kind)
            # 检查前驱效应是否满足（静态编译检查）
            achieved = set()
            for c in chunks:
                achieved.update(k for k, v in c.eff.items() if v)
            for p in pre:
                if p not in achieved and p not in ("target_known", "battery_ok", "material_ok"):
                    errors.append(f"unmet_pre:{idx}:{p}")
            params = {}
            if ir.constraints:
                params["guards"] = list(ir.constraints)
            chunks.append(Chunk(
                name=f"chunk_{idx}_{kind}",
                kind=kind,
                obj=g.obj,
                target=g.target,
                pre=pre,
                eff=dict(self.EFF[kind]),
                verify_key=self.VERIFY[kind],
                material_domain=self._material_domain(kind, g.attrs),
            ))
        return chunks, errors

    @staticmethod
    def _preconditions(kind: str) -> Tuple[str, ...]:
        return {
            "approach": ("target_known", "battery_ok"),
            "grasp": ("target_in_reach", "material_ok"),
            "carry": ("grasped",),
            "place": ("object_at_goal", "material_ok"),
            "handoff": ("object_at_goal", "material_ok"),
            "navigate": ("battery_ok",),
        }.get(kind, ())

    @staticmethod
    def _material_domain(kind: str, attrs: List[str]) -> str:
        if "fragile" in attrs:
            return "soft_or_low_impedance"
        if kind in ("carry", "place"):
            return "gripper_or_impedance"
        return "any"


# ---------------------------------------------------------------------------
# 3. 迁移学习：不变量编码 + 域适配 + 负迁移门控
# ---------------------------------------------------------------------------

def vec_dist(a: List[float], b: List[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def dot(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class SkillTransfer:
    """源域技能库与迁移门控。

    迁移误差上界估计：
      UCB_err(src->tgt) = err_src + d_H(feat_src, feat_tgt) + beta/sqrt(n_src) + lambda_safe*risk
    仅当 UCB_err < scratch_err 时允许迁移，否则回退到目标域从头学习/脚本基元。
    """

    def __init__(self, library: List[SkillEntry],
                 scratch_err: float = 0.42,
                 beta: float = 0.08,
                 lambda_safe: float = 0.25,
                 margin: float = 0.03):
        self.library = library
        self.scratch_err = scratch_err
        self.beta = beta
        self.lambda_safe = lambda_safe
        self.margin = margin
        self.stats = {"accepted": 0, "rejected_negative": 0, "fallback": 0}
        self.adapters: Dict[Tuple[str, str], List[float]] = {}

    def estimate(self, entry: SkillEntry, target_feat: List[float]) -> Dict[str, float]:
        d = vec_dist(entry.invariant_vec, target_feat)
        ucb = (entry.error + d + self.beta / math.sqrt(max(1, entry.samples))
               + (self.lambda_safe * 0.3 if entry.risky else 0.0))
        return {"distance": round(d, 4), "ucb_err": round(ucb, 4),
                "scratch_err": self.scratch_err, "gain": round(self.scratch_err - ucb, 4)}

    def select(self, skill: str, target_feat: List[float],
               target_domain: str) -> Tuple[Optional[SkillEntry], Dict[str, float], str]:
        best: Optional[SkillEntry] = None
        best_est: Dict[str, float] = {}
        best_key = -1e9
        candidates = [e for e in self.library if e.skill == skill]
        for e in candidates:
            est = self.estimate(e, target_feat)
            # 偏好低 UCB 且与目标域距离小的源技能
            key = -est["ucb_err"] - 0.1 * est["distance"]
            if key > best_key:
                best_key, best, best_est = key, e, est
        if best is None:
            self.stats["fallback"] += 1
            return None, {}, "fallback"
        if best_est["gain"] > self.margin:
            self.stats["accepted"] += 1
            self.adapters[(target_domain, skill)] = [0.0] * len(target_feat)
            return best, best_est, f"transfer:{best.domain}"
        self.stats["rejected_negative"] += 1
        return None, best_est, "negative_transfer_reject"

    def few_shot_adapt(self, source: SkillEntry, target_feat: List[float],
                       n_target_demos: int) -> float:
        """模拟轻量适配器: 少量目标域样本降低误差，收益随样本数边际递减。"""
        if source is None:
            # scratch 也需要样本，误差更高
            return max(0.05, self.scratch_err * math.exp(-0.10 * n_target_demos))
        base_ucb = self.estimate(source, target_feat)["ucb_err"]
        # 适配器只改小残差，不改变不变量编码
        adapted = base_ucb * math.exp(-0.35 * n_target_demos) + 0.01
        return max(0.02, adapted)


# ---------------------------------------------------------------------------
# 4. 语言条件化块编码与指令-块对齐
# ---------------------------------------------------------------------------

class InstructionChunkEncoder:
    """φ(chunk_type, IR, latency, embodiment): 用于块参数银行检索与一致性检查。"""

    def __init__(self, dim: int = 8):
        self.dim = dim

    def _hash_vec(self, tokens: List[str]) -> List[float]:
        out = [0.0] * self.dim
        for tok in tokens:
            h = sum(ord(ch) * (i + 1) for i, ch in enumerate(tok))
            for j in range(self.dim):
                out[j] += math.sin((h + 37 * j) * 0.017)
        norm = math.sqrt(sum(x * x for x in out)) + 1e-8
        return [x / norm for x in out]

    def encode(self, chunk: Chunk, ir: TaskIR, latency_feat: List[float],
               embodiment: str) -> List[float]:
        tokens = [chunk.kind, chunk.obj or "", chunk.target or "",
                  embodiment, "fragile" if "fragile_guard" in ir.constraints else ""]
        base = self._hash_vec(tokens)
        kinds = ["approach", "grasp", "carry", "place", "handoff", "navigate"]
        bias = [0.0] * self.dim
        if chunk.kind in kinds:
            idx = kinds.index(chunk.kind) % self.dim
            bias[idx] += 0.9
        lf = latency_feat[0] if latency_feat else 0.0
        return [round(base[i] * 0.35 + bias[i] + 0.15 * lf, 4) for i in range(self.dim)]

    @staticmethod
    def cosine(a: List[float], b: List[float]) -> float:
        na = math.sqrt(sum(x * x for x in a)) + 1e-8
        nb = math.sqrt(sum(x * x for x in b)) + 1e-8
        return dot(a, b) / (na * nb)


# ---------------------------------------------------------------------------
# 5. 集成控制器：解析 -> 澄清 -> 编译 -> 迁移 -> 执行/验证/语义核对
# ---------------------------------------------------------------------------

class TRAILController:
    def __init__(self, parser: InstructionParser, compiler: ChunkCompiler,
                 transfer: SkillTransfer, encoder: InstructionChunkEncoder,
                 target_domain: str = "dual_7dof", target_feat: Optional[List[float]] = None,
                 ambiguity_threshold: float = 0.30):
        self.parser = parser
        self.compiler = compiler
        self.transfer = transfer
        self.encoder = encoder
        self.target_domain = target_domain
        self.target_feat = target_feat or [0.9, 0.1, 0.2, 0.0]
        self.ambiguity_threshold = ambiguity_threshold
        self.chunks: List[Chunk] = []
        self.ir: Optional[TaskIR] = None
        self.chunk_idx = 0
        self.param_bank: Dict[str, List[float]] = {}
        self.trace: List[str] = []
        self.clarification_requested = False

    def plan(self, instruction: str) -> Dict[str, Any]:
        self.ir = self.parser.parse(instruction)
        self.clarification_requested = False
        if self.ir.ambiguity >= self.ambiguity_threshold or self.ir.missing:
            self.clarification_requested = True
            return {
                "status": "ASK_CLARIFY",
                "missing": self.ir.missing,
                "ambiguity": self.ir.ambiguity,
                "question": self._clarification_question(),
            }
        chunks, errors = self.compiler.compile(self.ir)
        if errors:
            self.clarification_requested = True
            return {"status": "COMPILE_ERROR", "errors": errors,
                    "ambiguity": self.ir.ambiguity}
        self.chunks = chunks
        self.chunk_idx = 0
        self.trace = []
        # 为每块做迁移选择与编码
        decisions = []
        for c in chunks:
            src, est, mode = self.transfer.select(c.kind, self.target_feat, self.target_domain)
            c.transfer_source = src.domain if src else "scratch"
            c.transferred = src is not None
            c.adapter = f"adapter:{src.domain}" if src else "scratch_script"
            code = self.encoder.encode(c, self.ir, [0.2, 0.05], self.target_domain)
            self.param_bank[c.name] = code
            decisions.append({"chunk": c.name, "mode": mode,
                              "source": c.transfer_source,
                              "est": est})
        return {"status": "PLANNED", "ir": self.ir, "chunks": self.chunks,
                "decisions": decisions}

    def _clarification_question(self) -> str:
        if "object" in (self.ir.missing if self.ir else []):
            return "你指的是哪个物体？请指出目标与可接受属性（如易碎/重）。"
        if "target" in (self.ir.missing if self.ir else []) or "deictic_target" in (self.ir.missing if self.ir else []):
            return "请明确放置/交接的位置或接收人。"
        if "handoff_recipient" in (self.ir.missing if self.ir else []):
            return "交接给谁？请说明接收人的位置。"
        return "指令不够明确，请补充动作对象和目的地。"

    def current_chunk(self) -> Optional[Chunk]:
        if self.chunk_idx < len(self.chunks):
            return self.chunks[self.chunk_idx]
        return None

    def verify_and_advance(self, world: Dict[str, Any],
                           success: Optional[bool] = None) -> bool:
        c = self.current_chunk()
        if c is None:
            return False
        ok = bool(world.get(c.verify_key, False)) if success is None else bool(success)
        c.passed = ok
        c.confidence = 1.0 if ok else 0.0
        if ok:
            self.trace.append(c.kind)
            self.chunk_idx += 1
        return ok

    def semantic_check(self) -> Dict[str, Any]:
        """执行轨迹是否满足 TaskIR 的目标序列与约束（临时逻辑校验的简化版）。"""
        if self.ir is None:
            return {"satisfied": False, "reason": "no_ir"}
        expected = [g.verb for g in self.ir.goals]
        got = self.trace
        # 允许导航等前缀被吸收，但核心序列必须按序出现
        it = iter(got)
        missing = [e for e in expected if not any(x == e for x in it)]
        sat = (len(missing) == 0) and len(got) == len(self.chunks)
        return {"satisfied": sat, "expected": expected, "achieved": got,
                "missing": missing, "constraints": self.ir.constraints}


# ---------------------------------------------------------------------------
# 合成自检
# ---------------------------------------------------------------------------

def build_library() -> List[SkillEntry]:
    return [
        SkillEntry("7dof_arm_tabletop", "grasp", [1.0, 0.0, 0.1, 0.0], 0.08, 500),
        SkillEntry("7dof_arm_tabletop", "place", [1.0, 0.0, 0.1, 0.0], 0.10, 500),
        SkillEntry("7dof_arm_tabletop", "handoff", [0.9, 0.0, 0.2, 0.1], 0.12, 400),
        SkillEntry("7dof_arm_tabletop", "approach", [1.0, 0.0, 0.0, 0.0], 0.06, 600),
        SkillEntry("7dof_arm_tabletop", "carry", [0.9, 0.0, 0.2, 0.1], 0.09, 400),
        SkillEntry("mobile_single_arm", "grasp", [0.2, 0.8, 0.5, 0.3], 0.25, 300),
        SkillEntry("old_sim_mismatch", "grasp", [0.0, 0.1, 1.0, 0.9], 0.02, 1000),
        SkillEntry("old_sim_mismatch", "place", [0.0, 0.1, 1.0, 0.9], 0.02, 1000),
        SkillEntry("old_sim_mismatch", "navigate", [0.0, 0.1, 1.0, 0.9], 0.02, 1000),
    ]


def demo() -> None:
    parser = InstructionParser()
    compiler = ChunkCompiler()
    library = build_library()
    transfer = SkillTransfer(library)
    encoder = InstructionChunkEncoder()

    print("=" * 78)
    print("[Demo 1] 自然语言指令 -> 类型化 TaskIR（组合解析 + 歧义检测）")
    instrs = [
        "请把易碎的杯子搬到桌上，然后交接给右边的人，途中不要碰花瓶",
        "Pick the bottle and place it on the tray, then hand it over to the person",
        "把它放到那边",
        "把积木放到架子上",
    ]
    for s in instrs:
        ir = parser.parse(s)
        seq = [g.verb for g in ir.goals]
        print(f"  instr: {s}")
        tgts = [g.target for g in ir.goals if g.target]
        print(f"    goals={seq} obj={ir.goals[0].obj if ir.goals else None} "
              f"target={tgts[0] if tgts else None}")
        print(f"    constraints={ir.constraints} ambiguity={ir.ambiguity} "
              f"missing={ir.missing}")

    print("=" * 78)
    print("[Demo 2] TaskIR -> 可验证块序列（组合编译）")
    ir = parser.parse(instrs[0])
    chunks, errors = compiler.compile(ir)
    for c in chunks:
        print(f"  {c.name:<20s} verify={c.verify_key:<20s} pre={c.pre} mat={c.material_domain}")
    print(f"  compile_errors={errors}")

    print("=" * 78)
    print("[Demo 3] 跨域技能迁移门控（正迁移接受 / 负迁移拒绝）")
    target_feat = [0.9, 0.1, 0.2, 0.0]
    for skill in ("grasp", "place", "handoff", "navigate"):
        src, est, mode = transfer.select(skill, target_feat, "dual_7dof")
        print(f"  skill={skill:<8s} mode={mode:<28s} est={est}")
    print(f"  transfer_stats={transfer.stats}")
    # 适配样本效率对比
    accepted = next(e for e in library if e.domain == "7dof_arm_tabletop" and e.skill == "grasp")
    print("  few-shot target error (n=0,2,5,10):",
          [round(transfer.few_shot_adapt(accepted, target_feat, n), 3)
           for n in (0, 2, 5, 10)],
          "| scratch:",
          [round(transfer.few_shot_adapt(None, target_feat, n), 3) for n in (0, 2, 5, 10)])

    print("=" * 78)
    print("[Demo 4] 完整回合：解析 -> 澄清门控 -> 编译 -> 迁移 -> 执行 -> 语义核对")
    # 歧义指令先触发澄清
    ctrl = TRAILController(parser, compiler, transfer, encoder)
    out_amb = ctrl.plan(instrs[2])
    print(f"  ambiguous status={out_amb['status']} question={out_amb.get('question')}")
    # 明确指令执行
    plan = ctrl.plan(instrs[0])
    print(f"  planned status={plan['status']} chunks={[c.name for c in plan['chunks']]}")
    for d in plan["decisions"]:
        print(f"    {d['chunk']:<20s} mode={d['mode']:<28s} source={d['source']}")
    world_by_chunk = [
        {"target_in_reach": True},
        {"grip_force_ok": False},   # 首次抓取失败，回滚当前块
        {"grip_force_ok": True},    # 重试成功
        {"object_at_goal": True},
        {"pose_and_force_ok": True},
        {"handoff_ok": True},
    ]
    # 处理回滚：失败块不推进，下一世界状态重试
    steps = 0
    for world in world_by_chunk:
        if ctrl.current_chunk() is None:
            break
        c = ctrl.current_chunk()
        ok = ctrl.verify_and_advance(world)
        print(f"    step={steps} chunk={c.name} verified={ok} "
              f"progress={ctrl.chunk_idx}/{len(ctrl.chunks)}")
        steps += 1
    print("  semantic_check=", ctrl.semantic_check())

    print("=" * 78)
    print("[Demo 5] 指令-块编码的释义不变性与技能区分度")
    test_ir1 = parser.parse(instrs[0])
    test_ir2 = parser.parse("把易碎的杯子搬到桌上再交给右边的人，路上避开花瓶")
    ch1 = Chunk("c1", "grasp", "glass_cup", None, (), {}, "grip_force_ok")
    ch2 = Chunk("c2", "place", "glass_cup", "table", (), {}, "pose_and_force_ok")
    e1 = encoder.encode(ch1, test_ir1, [0.2, 0.05], "dual_7dof")
    e2 = encoder.encode(ch1, test_ir2, [0.2, 0.05], "dual_7dof")
    e3 = encoder.encode(ch2, test_ir1, [0.2, 0.05], "dual_7dof")
    print(f"  same chunk, paraphrase cosine = {InstructionChunkEncoder.cosine(e1, e2):.3f}")
    print(f"  different chunk cosine          = {InstructionChunkEncoder.cosine(e1, e3):.3f}")

    print("=" * 78)
    print("[Demo 6] 合成留出组合评测（解析层 + 迁移门控层）")
    seen = [
        "把杯子放到桌上", "把瓶子搬到架子上", "把易碎杯子交接给右边的人",
        "Pick the cup and place it on the table", "把积木移到托盘",
    ]
    heldout = [
        "把易碎的玻璃杯搬到架子上再交接给左边的人",
        "Pick the heavy box and place it on the tray, then hand it over to the person",
        "把易碎品放到托盘，途中不要碰瓶子",
    ]
    seen_ok = sum(1 for s in seen if parser.parse(s).goals and not parser.parse(s).missing)
    held_ok = sum(1 for s in heldout if parser.parse(s).goals and not parser.parse(s).missing)
    # 释义一致性：手工列出语义等价对
    paraphrase_pairs = [
        ("把杯子放到桌上", "Put the cup on the table"),
        ("把玻璃杯交接给右边的人", "Hand over the glass cup to the person on the right"),
    ]
    id_match = sum(1 for a, b in paraphrase_pairs
                   if parser.parse(a).paraphrase_key == parser.parse(b).paraphrase_key)
    # 迁移门控在目标域上的接受率/负迁移拒绝率
    stats = transfer.stats
    print(f"  parse success seen={seen_ok}/{len(seen)} heldout={held_ok}/{len(heldout)}")
    print(f"  paraphrase semantic-key match={id_match}/{len(paraphrase_pairs)}")
    print(f"  transfer accepted={stats['accepted']} rejected_negative={stats['rejected_negative']} "
          f"fallback={stats['fallback']}")
    # 组合泛化：未见组合由已见技能块重排组成
    unseen_ir = parser.parse(heldout[0])
    unseen_chunks, unseen_err = compiler.compile(unseen_ir)
    print(f"  unseen composition chunks={[c.kind for c in unseen_chunks]} errors={unseen_err}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
