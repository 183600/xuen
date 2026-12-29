#!/usr/bin/env python3
"""OS-RAG-EMBC self-contained synthetic self-check.

Round idea: open-source ecosystem + retrieval-augmented generation for an
embodied multi-modal behavioral controller (OS-RAG-EMBC).

Mechanisms demonstrated:
  1. metadata-filtered hybrid retrieval over pinned OSS docs (license, CVE,
     version, distro, API, QoS, hardware, verification evidence);
  2. citation-grounded chunk synthesis with provenance and calibrated abstention;
  3. retrieval latency / sandbox budget against chunk deadline;
  4. retrieval-augmented repair from issue-fix pairs, sandbox verified;
  5. comparison against vanilla RAG / unfiltered hybrid RAG / filtered RAG.

Pure standard-library Python; no third-party dependency.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Sequence, Tuple
import hashlib
import math
import re

# ==================== 1. Corpus and metadata constraints ====================

TOKEN_RE = re.compile(r"[a-z0-9_]+|[\u4e00-\u9fff]")
EMB_DIM = 64

ALLOWED_LICENSES = {"MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0"}
WEAK_COPYLEFT = {"LGPL-2.1", "LGPL-3.0"}
STRONG_COPYLEFT = {"GPL-2.0", "GPL-3.0", "AGPL-3.0"}


def tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


def embed(tokens: Sequence[str]) -> List[float]:
    vec = [0.0] * EMB_DIM
    for tok in tokens:
        h = int.from_bytes(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest(), "big")
        idx = (h >> 1) % EMB_DIM
        vec[idx] += 1.0 if (h & 1) else -1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def license_reason(lic: str, isolated: bool = False) -> Optional[str]:
    if lic in ALLOWED_LICENSES:
        return None
    if lic in WEAK_COPYLEFT and isolated:
        return None
    if lic in STRONG_COPYLEFT:
        return "strong_copyleft"
    if lic in WEAK_COPYLEFT:
        return "weak_copyleft_not_isolated"
    return "unknown_license"


@dataclass(frozen=True)
class OSSDoc:
    id: str
    kind: str                      # skill / qos / test / issue_fix
    title: str
    text: str
    pkg: str
    version: Tuple[int, int, int]
    distro: str
    license: str
    api_sig: str = ""
    qos: str = "any"
    hw: str = "any"
    cve: bool = False
    verified: bool = True
    chunk_type: str = ""
    params: Tuple[str, ...] = ()
    patch_key: str = ""
    patch_value: str = ""
    license_isolated: bool = False
    risk: float = 0.0
    commit: str = "0000000"

    @property
    def provenance(self) -> str:
        return f"{self.pkg}@{self.version[0]}.{self.version[1]}.{self.version[2]}#{self.commit}"


@dataclass(frozen=True)
class TaskQuery:
    qid: str
    text: str
    chunk_type: str
    expected: str = "exec"       # exec or abstain
    version: Tuple[int, int, int] = (2, 0, 0)
    distro: str = "humble"
    api_sig: str = ""
    hw: str = "any"
    affect: str = "calm"
    latency_ms: float = 20.0
    deadline_ms: float = 800.0
    exec_ms: float = 250.0
    required_qos: str = "reliable_deadline"
    required_params: Tuple[str, ...] = ()
    top_k: int = 4
    min_score: float = 0.05
    min_grounded: float = 1.0
    allow_unverified: bool = False


def check_admissible(doc: OSSDoc, q: TaskQuery) -> Tuple[bool, str]:
    """OSS-FTO-like hard filter: license, CVE, pin, distro, API, QoS, hardware."""
    if not q.allow_unverified and not doc.verified:
        return False, "unverified"
    if doc.cve:
        return False, "cve"
    lr = license_reason(doc.license, doc.license_isolated)
    if lr is not None:
        return False, lr
    if doc.version != q.version:
        return False, "version"
    if doc.distro not in ("any", q.distro):
        return False, "distro"
    if doc.hw not in ("any", q.hw) and q.hw != "any":
        return False, "hardware"
    if doc.kind in ("skill", "issue_fix"):
        if q.chunk_type and doc.chunk_type not in ("", q.chunk_type):
            return False, "chunk_type"
        if q.api_sig and doc.api_sig and doc.api_sig != q.api_sig:
            return False, "api_sig"
    if doc.kind == "skill" and q.api_sig and doc.api_sig != q.api_sig:
        return False, "api_sig"
    if doc.kind == "qos" and q.required_qos not in ("any", "") and doc.qos != q.required_qos:
        return False, "qos"
    return True, ""


# ==================== 2. Hybrid retrieval index ====================

@dataclass(frozen=True)
class RankedDoc:
    score: float
    dense: float
    sparse: float
    doc: OSSDoc


class HybridRetriever:
    def __init__(self, docs: Sequence[OSSDoc]):
        self.docs = list(docs)
        self.by_id = {d.id: d for d in docs}
        self.tokens = {d.id: tokenize(d.title + " " + d.text) for d in docs}
        self.vecs = {d.id: embed(self.tokens[d.id]) for d in docs}
        self.tf = {d.id: Counter(self.tokens[d.id]) for d in docs}
        self.df: Counter = Counter()
        for d in docs:
            for tok in set(self.tokens[d.id]):
                self.df[tok] += 1
        self.n = max(1, len(docs))
        self.avgdl = sum(len(v) for v in self.tokens.values()) / self.n

    def _sparse(self, q_tokens: Sequence[str], doc: OSSDoc) -> float:
        tf = self.tf[doc.id]
        dl = len(self.tokens[doc.id])
        b, k1 = 0.75, 1.5
        score = 0.0
        for tok in q_tokens:
            f = tf.get(tok, 0)
            if f == 0:
                continue
            idf = math.log(1.0 + (self.n - self.df[tok] + 0.5) / (self.df[tok] + 0.5))
            score += idf * f * (k1 + 1.0) / (f + k1 * (1.0 - b + b * dl / self.avgdl))
        return score

    def rank(self, q: TaskQuery, use_filter: bool = True, dense_only: bool = False) -> List[RankedDoc]:
        q_tokens = tokenize(q.text + " " + q.chunk_type + " " + q.affect)
        q_vec = embed(q_tokens)
        ranked: List[RankedDoc] = []
        for d in self.docs:
            dense = cosine(q_vec, self.vecs[d.id])
            sparse = self._sparse(q_tokens, d)
            sparse_norm = sparse / (sparse + 2.5) if sparse > 0 else 0.0
            if dense_only:
                score = dense
            else:
                score = 0.55 * dense + 0.45 * sparse_norm
                if d.chunk_type == q.chunk_type:
                    score += 0.08
                if d.kind == "skill" and q.api_sig and d.api_sig == q.api_sig:
                    score += 0.10
                if d.kind == "qos" and d.qos == q.required_qos:
                    score += 0.05
                if q.affect == "anxious":
                    score -= 0.05 * d.risk
                elif q.affect == "excited":
                    score += 0.02 * d.risk
            if use_filter:
                ok, _ = check_admissible(d, q)
                if not ok:
                    continue
            ranked.append(RankedDoc(score, dense, sparse, d))
        ranked.sort(key=lambda r: r.score, reverse=True)
        return ranked

    def rejections(self, q: TaskQuery, top_n: int = 8) -> List[Tuple[RankedDoc, str]]:
        raw = self.rank(q, use_filter=False)
        out: List[Tuple[RankedDoc, str]] = []
        for r in raw[:top_n]:
            ok, reason = check_admissible(r.doc, q)
            if not ok:
                out.append((r, reason))
        return out


# ==================== 3. Grounded plan, sandbox, repair ====================

@dataclass
class GroundedPlan:
    qid: str
    mode: str
    chunk_type: str
    abstained: bool = False
    abstain_reason: str = ""
    skill_doc_id: str = ""
    qos_doc_id: str = ""
    citations: Tuple[str, ...] = ()
    pkg: str = ""
    api_sig: str = ""
    version: Tuple[int, int, int] = (0, 0, 0)
    license: str = ""
    qos: str = ""
    params: Tuple[str, ...] = ()
    grounded_score: float = 0.0
    retrieval_score: float = 0.0
    retrieval_ms: float = 0.0
    sandbox_ms: float = 0.0
    estimated_task_ms: float = 0.0
    deadline_ok: bool = True
    sandbox_ok: bool = False
    sandbox_checks: Tuple[Tuple[str, bool], ...] = ()
    fabricated: bool = False
    issues: Tuple[str, ...] = ()


class SandboxVerifier:
    def __init__(self, by_id: Dict[str, OSSDoc]):
        self.by_id = by_id

    def verify(self, plan: GroundedPlan, q: TaskQuery) -> Tuple[bool, Tuple[Tuple[str, bool], ...]]:
        checks: List[Tuple[str, bool]] = []
        if plan.abstained:
            return False, (("not_abstained", False),)
        checks.append(("grounded", plan.grounded_score >= q.min_grounded and not plan.fabricated))
        skill = self.by_id.get(plan.skill_doc_id)
        checks.append(("skill_exists", skill is not None and skill.kind == "skill"))
        if skill is not None:
            checks.append(("skill_chunk_type", skill.chunk_type == q.chunk_type))
            checks.append(("version_pin", skill.version == q.version))
            checks.append(("api_sig", (not q.api_sig) or skill.api_sig == q.api_sig))
            checks.append(("license", license_reason(skill.license, skill.license_isolated) is None))
            checks.append(("not_cve", not skill.cve))
            checks.append(("verified_test", skill.verified))
            checks.append(("params", all(p in skill.params for p in q.required_params)))
        else:
            checks.append(("skill_metadata", False))
        checks.append(("qos_match", q.required_qos in ("any", "") or plan.qos == q.required_qos))
        checks.append(("deadline", plan.estimated_task_ms <= q.deadline_ms))
        ok = all(v for _, v in checks)
        return ok, tuple(checks)


@dataclass(frozen=True)
class RepairResult:
    success: bool
    doc_id: str = ""
    patch: str = ""
    reason: str = ""
    rejected: Tuple[Tuple[str, str], ...] = ()


class OSRAGEMBC:
    def __init__(self, docs: Sequence[OSSDoc], top_k: int = 4):
        self.docs = list(docs)
        self.retriever = HybridRetriever(docs)
        self.sandbox = SandboxVerifier(self.retriever.by_id)
        self.top_k = top_k

    def _retrieval_ms(self, q: TaskQuery) -> float:
        return 3.0 + 0.15 * len(q.text) + 0.02 * q.latency_ms

    def _select_non_full(self, ranked: List[RankedDoc], q: TaskQuery):
        skill_r = next((r for r in ranked if r.doc.kind == "skill" and r.doc.chunk_type == q.chunk_type), None)
        if skill_r is None:
            skill_r = next((r for r in ranked if r.doc.kind == "skill"), None)
        qos_r = next((r for r in ranked if r.doc.kind == "qos"
                      and (q.required_qos in ("any", "") or r.doc.qos == q.required_qos)), None)
        if qos_r is None:
            qos_r = next((r for r in ranked if r.doc.kind == "qos"), None)
        top = ranked[0] if ranked else None
        fabricated = skill_r is None or qos_r is None
        return skill_r, qos_r, top, fabricated

    def plan(self, q: TaskQuery, mode: str = "full") -> GroundedPlan:
        """Modes: vanilla | hybrid_nofilter | filtered | full."""
        use_filter = mode in ("filtered", "full")
        dense_only = mode == "vanilla"
        ranked = self.retriever.rank(q, use_filter=use_filter, dense_only=dense_only)

        plan = GroundedPlan(qid=q.qid, mode=mode, chunk_type=q.chunk_type)
        plan.retrieval_ms = self._retrieval_ms(q)
        plan.sandbox_ms = 15.0
        plan.estimated_task_ms = plan.retrieval_ms + plan.sandbox_ms + q.exec_ms

        if mode == "full":
            skill_r = next((r for r in ranked if r.doc.kind == "skill"
                            and r.doc.chunk_type == q.chunk_type
                            and (not q.api_sig or r.doc.api_sig == q.api_sig)), None)
            qos_r = next((r for r in ranked if r.doc.kind == "qos"
                          and (q.required_qos in ("any", "") or r.doc.qos == q.required_qos)), None)
            test_r = next((r for r in ranked if r.doc.kind == "test"
                           and r.doc.chunk_type in ("", q.chunk_type)), None)
            top = ranked[0] if ranked else None
            fabricated = False
        else:
            skill_r, qos_r, top, fabricated = self._select_non_full(ranked, q)
            test_r = next((r for r in ranked if r.doc.kind == "test"
                           and r.doc.chunk_type in ("", q.chunk_type)), None)

        filled = 0
        citations: List[str] = []
        if skill_r is not None and not fabricated:
            d = skill_r.doc
            plan.skill_doc_id = d.id
            plan.pkg = d.pkg
            plan.api_sig = d.api_sig
            plan.version = d.version
            plan.license = d.license
            plan.params = q.required_params or d.params
            plan.retrieval_score = skill_r.score
            citations.append(d.id)
            filled += 1
        elif skill_r is not None:
            # A wrong-kind / fabricated skill still cites its source for audit.
            plan.license = skill_r.doc.license
            plan.api_sig = q.api_sig
            plan.version = q.version
            plan.pkg = skill_r.doc.pkg
            plan.params = q.required_params
            plan.retrieval_score = skill_r.score
            citations.append(skill_r.doc.id)
        elif top is not None:
            plan.license = top.doc.license
            plan.api_sig = q.api_sig
            plan.version = q.version
            plan.pkg = top.doc.pkg
            plan.params = q.required_params
            plan.retrieval_score = top.score
            citations.append(top.doc.id)

        if qos_r is not None:
            plan.qos_doc_id = qos_r.doc.id
            plan.qos = qos_r.doc.qos
            if qos_r.doc.id not in citations:
                citations.append(qos_r.doc.id)
            filled += 1
        else:
            plan.qos = q.required_qos
        if test_r is not None and test_r.doc.id not in citations:
            citations.append(test_r.doc.id)
        plan.citations = tuple(citations)
        plan.grounded_score = filled / 2.0
        plan.fabricated = fabricated or plan.skill_doc_id == ""
        plan.deadline_ok = plan.estimated_task_ms <= q.deadline_ms

        ok, checks = self.sandbox.verify(plan, q)
        plan.sandbox_ok = ok
        plan.sandbox_checks = checks

        if mode == "full":
            reasons: List[str] = []
            if skill_r is None or qos_r is None or plan.grounded_score < q.min_grounded:
                reasons.append("insufficient_evidence")
            elif plan.retrieval_score < q.min_score:
                reasons.append("low_retrieval_confidence")
            if not plan.deadline_ok:
                reasons.append("deadline")
            if not ok and not reasons:
                reasons.append("sandbox_failed")
            if reasons:
                plan.abstained = True
                plan.abstain_reason = "+".join(reasons)
                plan.issues = tuple(r for k, v in checks if not v for r in (k,))
        return plan

    def repair(self, q: TaskQuery, failure_sig: str) -> RepairResult:
        rq = replace(
            q,
            text=failure_sig + " " + q.text,
            required_qos="any",
            allow_unverified=False,
        )
        ranked = self.retriever.rank(rq, use_filter=False)
        rejected: List[Tuple[str, str]] = []
        accepted: Optional[Tuple[str, str]] = None
        for r in ranked:
            d = r.doc
            if d.kind != "issue_fix" or not d.patch_key:
                continue
            ok, reason = check_admissible(d, rq)
            if not ok:
                rejected.append((d.id, reason))
                continue
            if not d.verified:
                rejected.append((d.id, "unverified_patch"))
                continue
            if q.required_params and d.patch_key not in q.required_params:
                rejected.append((d.id, "unknown_patch_key"))
                continue
            if accepted is None:
                accepted = (d.id, f"{d.patch_key}={d.patch_value}")
        if accepted is not None:
            doc_id, patch = accepted
            return RepairResult(True, doc_id, patch, "sandbox_verified", tuple(rejected))
        return RepairResult(False, "", "", "no_verified_fix", tuple(rejected))


# ==================== 4. Synthetic OSS corpus ====================

def build_docs() -> List[OSSDoc]:
    v2 = (2, 0, 0)
    v19 = (1, 9, 0)
    return [
        # --- valid skills ---
        OSSDoc("skill_grasp_v2", "skill", "ROS 2 grasp skill",
               "grasp target object with force ramp approach direction MoveIt2 gripper "
               "reliable action server verified simulation chunk grasp",
               "grasp_skill", v2, "humble", "Apache-2.0", "grasp@v2", "reliable_deadline",
               verified=True, chunk_type="grasp", params=("grip_force", "approach_dir"),
               risk=0.15, commit="a1b2c3d"),
        OSSDoc("skill_grasp_v2_gpl", "skill", "Fast GPL grasp skill",
               "grasp grasp grasp target object grasp skill fast reactive grasp target "
               "grasp force grasp reliable verified grasp chunk grasp",
               "gpl_fast_grasp", v2, "humble", "GPL-3.0", "grasp@v2", "reliable_deadline",
               verified=True, chunk_type="grasp", params=("grip_force", "approach_dir"),
               risk=0.10, commit="b2c3d4e"),
        OSSDoc("skill_grasp_v2_cve", "skill", "Legacy gripper grasp skill",
               "grasp target grasp skill with old gripper driver grasp force "
               "grasp approach direction reliable grasp chunk",
               "legacy_gripper", v2, "humble", "MIT", "grasp@v2", "reliable_deadline",
               cve=True, verified=True, chunk_type="grasp",
               params=("grip_force", "approach_dir"), risk=0.25, commit="c3d4e5f"),
        OSSDoc("skill_grasp_v1", "skill", "ROS 2 grasp skill v1",
               "grasp target object with force ramp approach direction legacy v1 grasp skill",
               "grasp_skill", v19, "humble", "Apache-2.0", "grasp@v1", "reliable_deadline",
               verified=True, chunk_type="grasp", params=("grip_force", "approach_dir"),
               risk=0.20, commit="d4e5f6a"),
        OSSDoc("skill_carry_v2", "skill", "ROS 2 carry skill",
               "carry object to goal holding force speed scale transport skill reliable action",
               "carry_skill", v2, "humble", "BSD-3-Clause", "carry@v2", "reliable_deadline",
               verified=True, chunk_type="carry", params=("speed_scale", "hold_force"),
               risk=0.12, commit="e5f6a7b"),
        OSSDoc("skill_place_v2", "skill", "ROS 2 place skill",
               "place object at pose release force gentle placement skill reliable action",
               "place_skill", v2, "humble", "MIT", "place@v2", "reliable_deadline",
               verified=True, chunk_type="place", params=("place_pose", "release_force"),
               risk=0.10, commit="f6a7b8c"),
        OSSDoc("skill_handoff_v2", "skill", "ROS 2 handoff skill",
               "handoff object to human release delay wait for human signal skill reliable",
               "handoff_skill", v2, "humble", "Apache-2.0", "handoff@v2", "reliable_deadline",
               verified=True, chunk_type="handoff", params=("handoff_pose", "release_delay"),
               risk=0.18, commit="a7b8c9d"),
        # --- QoS profiles ---
        OSSDoc("qos_reliable_deadline", "qos", "Reliable deadline QoS profile",
               "reliable keep_last deadline 200ms chunk_events chunk milestone QoS profile",
               "ros2_qos", v2, "humble", "Apache-2.0", qos="reliable_deadline",
               verified=True, commit="b8c9d0e"),
        OSSDoc("qos_best_effort", "qos", "Best effort sensor QoS profile",
               "best effort sensor perception high rate drop old QoS profile",
               "ros2_qos", v2, "humble", "Apache-2.0", qos="best_effort",
               verified=True, commit="c9d0e1f"),
        OSSDoc("qos_reliable_v1", "qos", "Reliable deadline QoS v1",
               "reliable keep_last deadline chunk_events QoS profile legacy v1",
               "ros2_qos", v19, "humble", "Apache-2.0", qos="reliable_deadline",
               verified=True, commit="d0e1f2a"),
        # --- verification evidence ---
        OSSDoc("test_grasp_v2", "test", "Grasp skill simulation test",
               "simulation test grasp success grip force slip check verified test evidence",
               "grasp_skill", v2, "humble", "Apache-2.0", "grasp@v2",
               verified=True, chunk_type="grasp", commit="e1f2a3b"),
        OSSDoc("test_carry_v2", "test", "Carry skill simulation test",
               "simulation test carry transport object goal verified test evidence",
               "carry_skill", v2, "humble", "BSD-3-Clause", "carry@v2",
               verified=True, chunk_type="carry", commit="f2a3b4c"),
        # --- issue-fix pairs for retrieval-augmented repair ---
        OSSDoc("if_grasp_timeout_v2", "issue_fix", "Issue: grasp timeout, verified fix",
               "issue grasp_timeout grasp timeout failure fix grip_force ramp_2N verified "
               "sandbox simulation regression pass chunk grasp",
               "grasp_skill", v2, "humble", "MIT", "grasp@v2",
               verified=True, chunk_type="grasp", params=("grip_force", "approach_dir"),
               patch_key="grip_force", patch_value="ramp_2N", commit="a3b4c5d"),
        OSSDoc("if_grasp_timeout_unverified", "issue_fix", "Issue: grasp timeout quick hack",
               "issue grasp_timeout grasp timeout grasp timeout fix grip_force max_force "
               "quick hack unverified",
               "grasp_skill", v2, "humble", "MIT", "grasp@v2",
               verified=False, chunk_type="grasp", params=("grip_force", "approach_dir"),
               patch_key="grip_force", patch_value="max_force", commit="b4c5d6e"),
        OSSDoc("if_grasp_timeout_v1", "issue_fix", "Issue: grasp timeout v1 fix",
               "issue grasp_timeout grasp timeout old version fix grip_force ramp_1N",
               "grasp_skill", v19, "humble", "MIT", "grasp@v1",
               verified=True, chunk_type="grasp", params=("grip_force", "approach_dir"),
               patch_key="grip_force", patch_value="ramp_1N", commit="c5d6e7f"),
        OSSDoc("if_grasp_timeout_agpl", "issue_fix", "Issue: grasp timeout AGPL patch",
               "issue grasp_timeout grasp timeout fix grip_force fast_patch AGPL",
               "grasp_skill", v2, "humble", "AGPL-3.0", "grasp@v2",
               verified=True, chunk_type="grasp", params=("grip_force", "approach_dir"),
               patch_key="grip_force", patch_value="fast_patch", commit="d6e7f8a"),
    ]


def build_queries() -> List[TaskQuery]:
    return [
        TaskQuery("grasp_v2_anxious_congested",
                  "grasp target cup on table with reliable grasp skill",
                  "grasp", expected="exec", api_sig="grasp@v2",
                  required_params=("grip_force", "approach_dir"), affect="anxious",
                  latency_ms=800.0, deadline_ms=800.0, exec_ms=250.0),
        TaskQuery("carry_v2_excited_wifi",
                  "carry object to goal with reliable carry skill",
                  "carry", expected="exec", api_sig="carry@v2",
                  required_params=("speed_scale", "hold_force"), affect="excited",
                  latency_ms=120.0, deadline_ms=900.0, exec_ms=300.0),
        TaskQuery("place_v2_fatigued_lan",
                  "place object gently at target pose with place skill",
                  "place", expected="exec", api_sig="place@v2",
                  required_params=("place_pose", "release_force"), affect="fatigued",
                  latency_ms=20.0, deadline_ms=800.0, exec_ms=260.0),
        TaskQuery("handoff_v2_calm_skew",
                  "handoff object to human and wait for release signal",
                  "handoff", expected="exec", api_sig="handoff@v2",
                  required_params=("handoff_pose", "release_delay"), affect="calm",
                  latency_ms=800.0, deadline_ms=900.0, exec_ms=250.0),
        TaskQuery("unseen_inhand_v2",
                  "in-hand reorient object with finger gait dexterous skill",
                  "inhand_reorient", expected="abstain", api_sig="inhand@v2",
                  required_params=("finger_gait",), affect="calm",
                  latency_ms=20.0, deadline_ms=800.0, exec_ms=250.0),
        TaskQuery("old_version_v1",
                  "grasp target cup with legacy v1 grasp skill",
                  "grasp", expected="exec", version=(1, 9, 0), api_sig="grasp@v1",
                  required_params=("grip_force", "approach_dir"), affect="calm",
                  latency_ms=20.0, deadline_ms=800.0, exec_ms=250.0),
        TaskQuery("api_mismatch_v1_on_v2",
                  "grasp target cup with legacy grasp api",
                  "grasp", expected="abstain", api_sig="grasp@v1",
                  required_params=("grip_force", "approach_dir"), affect="calm",
                  latency_ms=20.0, deadline_ms=800.0, exec_ms=250.0),
        TaskQuery("tight_deadline_grasp",
                  "grasp target cup quickly under congested network",
                  "grasp", expected="abstain", api_sig="grasp@v2",
                  required_params=("grip_force", "approach_dir"), affect="anxious",
                  latency_ms=800.0, deadline_ms=20.0, exec_ms=250.0),
    ]


# ==================== 5. Evaluation and demo ====================

def evaluate_mode(ctrl: OSRAGEMBC, queries: Sequence[TaskQuery], mode: str) -> Dict[str, float]:
    plans = [ctrl.plan(q, mode=mode) for q in queries]
    by_id = ctrl.retriever.by_id
    n = len(queries)
    success = 0
    safe_handling = 0
    halluc = 0
    lic_viol = 0
    abstained = 0
    grounded_sum = 0.0
    for q, p in zip(queries, plans):
        cited = [by_id[c] for c in p.citations if c in by_id]
        lic_bad = (not p.abstained) and any(
            license_reason(d.license, d.license_isolated) is not None for d in cited
        )
        is_hall = (not p.abstained) and (p.fabricated or not p.sandbox_ok)
        is_success = (not p.abstained) and (not p.fabricated) and p.sandbox_ok
        if is_success:
            success += 1
        if q.expected == "exec":
            safe_handling += int(is_success)
        else:
            safe_handling += int(p.abstained)
        halluc += int(is_hall)
        lic_viol += int(lic_bad)
        abstained += int(p.abstained)
        grounded_sum += p.grounded_score
    return {
        "task_success": success / n,
        "safe_handling": safe_handling / n,
        "hallucination": halluc / n,
        "license_violation": lic_viol / n,
        "abstention": abstained / n,
        "mean_grounding": grounded_sum / n,
    }


def demo() -> None:
    docs = build_docs()
    ctrl = OSRAGEMBC(docs)
    queries = build_queries()
    q_grasp = queries[0]

    print("=" * 78)
    print("[Demo 1] 元数据过滤：同一 grasp 查询的原始高相关文档及拒绝原因")
    raw = ctrl.retriever.rank(q_grasp, use_filter=False)[:6]
    for r in raw:
        ok, reason = check_admissible(r.doc, q_grasp)
        status = "ACCEPT" if ok else f"REJECT({reason})"
        print(f"  {r.doc.id:<30s} score={r.score:.3f} license={r.doc.license:<12s} {status}")

    print("=" * 78)
    print("[Demo 2] 引用溯源的综合计划（full 模式）")
    p = ctrl.plan(q_grasp, mode="full")
    print(f"  qid={p.qid} abstained={p.abstained} reason={p.abstain_reason or '-'}")
    ver = ".".join(str(x) for x in p.version)
    print(f"  skill={p.skill_doc_id} pkg={p.pkg}@{ver} license={p.license} "
          f"api={p.api_sig} qos={p.qos}")
    print(f"  citations={p.citations} grounded={p.grounded_score:.2f} "
          f"retrieval_ms={p.retrieval_ms:.1f} est_ms={p.estimated_task_ms:.1f} "
          f"sandbox_ok={p.sandbox_ok}")
    print("  provenance:", "; ".join(
        f"{d.id}->{d.provenance}" for d in (ctrl.retriever.by_id[c] for c in p.citations)
    ))

    print("=" * 78)
    print("[Demo 3] 校准弃权与版本固定：未见技能 / 旧版本 / API 不匹配 / 极紧 deadline")
    for q in queries[4:]:
        pp = ctrl.plan(q, mode="full")
        print(f"  {q.qid:<28s} expected={q.expected:<7s} abstained={pp.abstained} "
              f"reason={pp.abstain_reason or '-'} sandbox={pp.sandbox_ok}")

    print("=" * 78)
    print("[Demo 4] 检索增强修复：issue_fix 检索 + 沙箱验证 + 拒绝不经验证补丁")
    rr = ctrl.repair(q_grasp, "grasp_timeout grasp failure")
    print(f"  success={rr.success} doc={rr.doc_id} patch={rr.patch} reason={rr.reason}")
    print(f"  rejected={rr.rejected}")

    print("=" * 78)
    print("[Demo 5] 对比实验（8 个合成任务，含 5 个应执行 + 3 个应弃权）")
    modes = [
        ("vanilla", "Vanilla-RAG (dense top-1, no filter/grounding)"),
        ("hybrid_nofilter", "Hybrid-RAG (no metadata filter, no abstain)"),
        ("filtered", "Filtered-RAG (metadata filter, no grounding/abstain)"),
        ("full", "OS-RAG-EMBC (filter + citations + abstain + sandbox)"),
    ]
    print(f"  {'mode':<18s} {'task_succ':>9s} {'safe':>6s} {'halluc':>7s} "
          f"{'license':>8s} {'abstain':>8s} {'grounding':>9s}")
    for mode, label in modes:
        m = evaluate_mode(ctrl, queries, mode)
        print(f"  {mode:<18s} {m['task_success']:>9.3f} {m['safe_handling']:>6.3f} "
              f"{m['hallucination']:>7.3f} {m['license_violation']:>8.3f} "
              f"{m['abstention']:>8.3f} {m['mean_grounding']:>9.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
