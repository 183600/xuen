"""
SEG-EMBC: Semantic-map Embedded Grounded Embodied Multi-modal Behavioral Controller
本轮产物：语义地图（分层拓扑/语义/风险）+ 嵌入式资源约束（内存/算力/实时调度）
         + 空间接地的动作块 + 布局不变的指代消解 + 合成自检。
运行: python seg_embc.py
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set
import math, heapq, json

# ==================== 0. 定点化（嵌入式 Q16.16） ====================
FRAC = 16
SCALE = 1 << FRAC

def to_fixed(x: float) -> int:
    return int(round(x * SCALE))

def from_fixed(q: int) -> float:
    return q / SCALE

# ==================== 1. 语义地图 ====================
@dataclass
class MapObject:
    oid: str
    cls: str
    x: float
    y: float
    affordances: Set[str] = field(default_factory=set)
    risk: float = 0.0
    movable: bool = True
    confidence: float = 0.95

@dataclass
class SpatialContract:
    """块的空间接地契约：目标类别 + 关系 + 容差。"""
    cls: str
    relation: Optional[Tuple[str, str, str]] = None  # (rel, ref_cls, ref_oid or "")
    tolerance: float = 0.20
    target_oid: Optional[str] = None
    anchor_xy: Optional[Tuple[float, float]] = None


class SemanticMap:
    """分块（tile）分层的语义地图；支持定点坐标、语义查询、关系指代。"""
    def __init__(self, extent: Tuple[float, float] = (5.0, 5.0),
                 delta: float = 0.10, bits: int = 8,
                 layers: int = 6, tile_size: float = 1.0,
                 tile_cache: int = 8):
        self.extent = extent
        self.delta = delta
        self.bits = bits
        self.layers = layers          # 4 类语义概率 + 风险 + 可通行
        self.tile_size = tile_size
        self.tile_cache = tile_cache
        self.objects: Dict[str, MapObject] = {}
        self.version = 0

    # ---- 存储与资源 ----
    @property
    def cells(self) -> int:
        nx = math.ceil(self.extent[0] / self.delta)
        ny = math.ceil(self.extent[1] / self.delta)
        return nx * ny

    @property
    def bytes_per_cell(self) -> float:
        return self.layers * self.bits / 8.0

    @property
    def full_bytes(self) -> int:
        return int(math.ceil(self.cells * self.bytes_per_cell))

    @property
    def tile_bytes(self) -> int:
        side = math.ceil(self.tile_size / self.delta)
        return int(math.ceil(side * side * self.bytes_per_cell))

    @property
    def cache_bytes(self) -> int:
        return self.tile_bytes * self.tile_cache

    def resident_bytes(self) -> int:
        return min(self.full_bytes, self.cache_bytes)

    def query_ms(self, profile: "EmbeddedProfile") -> float:
        # 粗略模型：空间哈希 O(1) + 邻域插入，反比于算力；细分辨率查询邻域更大
        cells_radius = (0.5 / self.delta) ** 2
        return 0.15 + (0.002 * cells_radius * (self.bits / 8.0)) / profile.speed_factor

    @property
    def recall(self) -> float:
        # 语义召回率随分辨率变细提升，4-bit 量化明显退化
        spatial = max(0.0, 1.0 - 0.35 * self.delta)
        quant_pen = 0.0 if self.bits >= 8 else 0.5 * (8 - self.bits) / 8.0
        return max(0.0, min(1.0, spatial * (1.0 - quant_pen)))

    # ---- 地图操作 ----
    def add(self, obj: MapObject) -> None:
        self.objects[obj.oid] = obj
        self.version += 1

    def relocate(self, oid: str, x: float, y: float) -> None:
        if oid in self.objects:
            self.objects[oid].x, self.objects[oid].y = x, y
            self.version += 1

    @staticmethod
    def relation_holds(a: MapObject, b: MapObject, rel: str) -> bool:
        dx, dy = a.x - b.x, a.y - b.y
        if rel == "left_of":  return dx < -0.1
        if rel == "right_of": return dx > 0.1
        if rel == "near":     return math.hypot(dx, dy) < 1.5
        if rel == "above":    return dy > 0.1
        if rel == "below":    return dy < -0.1
        return False

    def candidates(self, contract: SpatialContract) -> List[MapObject]:
        cands = [o for o in self.objects.values() if o.cls == contract.cls]
        if contract.relation:
            rel, ref_cls, ref_oid = contract.relation
            if ref_oid:
                refs = [self.objects[ref_oid]] if ref_oid in self.objects else []
            else:
                refs = [o for o in self.objects.values() if o.cls == ref_cls]
            cands = [c for c in cands
                     if any(self.relation_holds(c, r, rel) for r in refs)]
        return cands

    def semantic_entropy(self, cands: List[MapObject]) -> float:
        if len(cands) <= 1:
            return 0.0
        # 类别分布近似由候选置信度给出
        ps = [o.confidence for o in cands]
        s = sum(ps)
        ps = [p / s for p in ps]
        return -sum(p * math.log2(p + 1e-12) for p in ps)

# ==================== 2. 嵌入式资源模型与实时调度 ====================
@dataclass
class EmbeddedProfile:
    name: str
    ram_bytes: int          # 分配给地图/控制的可用 RAM
    map_ram_bytes: int
    speed_factor: float     # 相对算力倍数
    power_w: float
    # 任务集: (name, C_ms, T_ms, D_ms)
    tasks: List[Tuple[str, float, float, float]]

    def utilization(self, map_c: float) -> float:
        u = 0.0
        for (n, c, t, d) in self.tasks:
            cc = map_c if n == "map_update" else c
            u += cc / t
        return u

    def schedulable(self, map_c: float) -> Tuple[bool, float]:
        # 简化 EDF 充分条件：U<=0.9，且单任务 C<=D<=T；map 任务按放大后 WCET
        u = self.utilization(map_c)
        ok = u <= 0.90
        for (n, c, t, d) in self.tasks:
            cc = map_c if n == "map_update" else c
            ok = ok and cc <= d <= t
        return ok, u


def make_profiles() -> Dict[str, EmbeddedProfile]:
    return {
        "MCU_STM32H7": EmbeddedProfile(
            "MCU_STM32H7", ram_bytes=512*1024, map_ram_bytes=256*1024,
            speed_factor=1.0, power_w=0.8,
            tasks=[("sensor", 1.0, 10.0, 10.0),
                   ("map_update", 2.0, 50.0, 50.0),
                   ("automaton", 0.5, 20.0, 20.0),
                   ("control", 2.0, 10.0, 10.0),
                   ("comm", 1.0, 20.0, 20.0)]),
        "EDGE_JETSON_ORIN_NANO": EmbeddedProfile(
            "EDGE_JETSON_ORIN_NANO", ram_bytes=4*1024**3, map_ram_bytes=512*1024**2,
            speed_factor=20.0, power_w=15.0,
            tasks=[("sensor", 0.8, 10.0, 10.0),
                   ("map_update", 2.0, 50.0, 50.0),
                   ("automaton", 0.3, 20.0, 20.0),
                   ("control", 1.0, 10.0, 10.0),
                   ("comm", 0.5, 20.0, 20.0)]),
        "CLOUD_OFFLOAD": EmbeddedProfile(
            "CLOUD_OFFLOAD", ram_bytes=1024**4, map_ram_bytes=1024**3,
            speed_factor=50.0, power_w=2.0,
            tasks=[("sensor", 0.5, 10.0, 10.0),
                   ("map_update", 1.0, 50.0, 50.0),
                   ("automaton", 0.2, 20.0, 20.0),
                   ("control", 0.5, 10.0, 10.0),
                   ("comm", 8.0, 20.0, 20.0)]),  # 通信延迟高
    }

@dataclass
class MapConfig:
    delta: float
    bits: int
    tile_cache: int
    recall: float
    resident_bytes: int
    query_ms: float
    util: float
    schedulable: bool


def choose_map_config(profile: EmbeddedProfile,
                      extent: Tuple[float, float] = (5.0, 5.0),
                      min_recall: float = 0.90,
                      min_tiles: int = 6) -> Optional[MapConfig]:
    """在内存/实时/召回率约束下选择最粗可行分辨率；行使语义召回达标。"""
    best: Optional[MapConfig] = None
    for delta in (0.50, 0.25, 0.20, 0.10, 0.05, 0.02):
        for bits in (8, 4, 16):
            for cache in (4, 8, 16, 32):
                m = SemanticMap(extent=extent, delta=delta, bits=bits,
                                tile_cache=cache)
                if m.resident_bytes() > profile.map_ram_bytes:
                    continue
                if m.recall < min_recall:
                    continue
                # map_update WCET 随分辨率/位宽膨胀
                scale = ((0.10 / delta) ** 2) * (bits / 8.0)
                map_c = 2.0 * scale / profile.speed_factor
                ok, u = profile.schedulable(map_c)
                qms = m.query_ms(profile)
                if not ok or qms > 5.0:
                    continue
                cfg = MapConfig(delta, bits, cache, m.recall,
                                m.resident_bytes(), qms, u, ok)
                if best is None or (cfg.recall > best.recall + 1e-9) or (
                    abs(cfg.recall - best.recall) < 1e-9 and
                    cfg.resident_bytes < best.resident_bytes):
                    best = cfg
    return best

# ==================== 3. 空间接地与指代消解 ====================
@dataclass
class GroundingResult:
    ok: bool
    oid: Optional[str]
    xy: Optional[Tuple[float, float]]
    ambiguity: float
    need_ask: bool
    method: str


def ground_contract(contract: SpatialContract, smap: SemanticMap,
                    observed: List[MapObject], use_semantics: bool,
                    use_map: bool, recall: float,
                    absolute_hint: Optional[Tuple[float, float]] = None
                    ) -> GroundingResult:
    if not use_map:
        # B1: 无地图接地，盲信抽象事件/初始绝对坐标
        if absolute_hint is not None:
            return GroundingResult(True, None, absolute_hint, 0.0, False, "no_map")
        return GroundingResult(False, None, None, 0.0, False, "no_map")

    if not use_semantics:
        # B2: 仅几何地图，按与绝对提示最近 blob 绑定，无类别/关系语义
        if absolute_hint is None or not observed:
            return GroundingResult(False, None, None, 0.0, False, "geom_only")
        best = min(observed, key=lambda o: math.hypot(o.x-absolute_hint[0],
                                                      o.y-absolute_hint[1]))
        ok = math.hypot(best.x-absolute_hint[0], best.y-absolute_hint[1]) <= contract.tolerance
        return GroundingResult(ok, best.oid, (best.x, best.y), 0.0, False, "geom_only")

    # 本方案：语义地图 + 关系图指代
    if recall < 0.86:
        return GroundingResult(False, None, None, 1.0, True, "low_fidelity")
    cands = smap.candidates(contract)
    if not cands:
        # 地图过期/目标移动：用感知候选重建，再尝试语义消歧
        cands = [o for o in observed if o.cls == contract.cls]
        if contract.relation:
            rel, ref_cls, ref_oid = contract.relation
            refs = [o for o in observed if o.cls == ref_cls]
            cands = [c for c in cands
                     if any(smap.relation_holds(c, r, rel) for r in refs)]
        if not cands:
            return GroundingResult(False, None, None, 1.0, False, "no_candidate")
        # 地图重定位（re-ground）
        for c in cands:
            if c.oid in smap.objects:
                smap.relocate(c.oid, c.x, c.y)
    ent = smap.semantic_entropy(cands)
    need_ask = len(cands) > 1 and ent > 0.5
    chosen = max(cands, key=lambda o: o.confidence)
    # 检验观测与地图锚点一致性（容差 + 定位噪声），不一致则用观测更新地图
    obs_match = min(observed, key=lambda o: math.hypot(o.x-chosen.x, o.y-chosen.y),
                    default=None) if observed else None
    if obs_match is not None:
        d = math.hypot(obs_match.x-chosen.x, obs_match.y-chosen.y)
        if d > contract.tolerance:
            smap.relocate(chosen.oid, obs_match.x, obs_match.y)
            chosen.x, chosen.y = obs_match.x, obs_match.y
    return GroundingResult(True, chosen.oid, (chosen.x, chosen.y),
                           ent, need_ask, "semantic_map")


# ==================== 4. 空间接地动作块控制器 ====================
@dataclass
class ChunkSpec:
    name: str
    ctype: str
    contract: SpatialContract
    verify_key: str

    def verify(self, obs: List[MapObject], flags: Dict[str, bool],
               target_xy: Optional[Tuple[float, float]]) -> bool:
        if not flags.get(self.verify_key, False):
            return False
        if target_xy is None:
            return True
        tol = self.contract.tolerance + 0.05
        match = any(o.cls == self.contract.cls and
                    math.hypot(o.x-target_xy[0], o.y-target_xy[1]) <= tol
                    for o in obs)
        return match


def build_chunks() -> List[ChunkSpec]:
    return [
        ChunkSpec("approach", "approach",
                  SpatialContract("cup", tolerance=0.25), "target_in_reach"),
        ChunkSpec("grasp", "grasp",
                  SpatialContract("cup", tolerance=0.20), "grip_force_ok"),
        ChunkSpec("carry", "carry",
                  SpatialContract("table", tolerance=0.30), "object_at_goal"),
        ChunkSpec("place", "place",
                  SpatialContract("table", tolerance=0.25), "pose_and_force_ok"),
    ]


def build_world(layout: str, moved: bool = False) -> List[MapObject]:
    if layout == "A":
        objs = [
            MapObject("cup_1", "cup", 1.0, 2.0, {"grasp"}, 0.2),
            MapObject("bottle_1", "bottle", 2.5, 2.0, {"grasp"}, 0.1),
            MapObject("table_1", "table", 3.0, 2.0, {"support"}, 0.0, False),
            MapObject("sink_1", "sink", 1.5, 3.5, {"support"}, 0.1, False),
            MapObject("cup_decoy", "cup", 3.5, 3.5, {"grasp"}, 0.4),
        ]
    else:  # 未见过布局 B：整体平移/镜像，物体类别与关系保持
        objs = [
            MapObject("cup_1", "cup", 4.0, 3.0, {"grasp"}, 0.2),
            MapObject("bottle_1", "bottle", 1.0, 3.0, {"grasp"}, 0.1),
            MapObject("table_1", "table", 2.0, 2.5, {"support"}, 0.0, False),
            MapObject("sink_1", "sink", 4.6, 3.0, {"support"}, 0.1, False),
            MapObject("cup_decoy", "cup", 4.9, 0.8, {"grasp"}, 0.4),
        ]
    if moved:
        for o in objs:
            if o.oid == "cup_1":
                o.x, o.y = (1.2, 1.4) if layout == "A" else (3.6, 2.2)
    return objs


def run_episode(profile: EmbeddedProfile, map_config: Optional[MapConfig],
                layout: str, moved: bool, use_map: bool,
                use_semantics: bool, seed: int = 0) -> Dict:
    truth = build_world(layout, moved)


    smap = SemanticMap()
    if map_config is not None:
        smap = SemanticMap(delta=map_config.delta, bits=map_config.bits,
                           tile_cache=map_config.tile_cache)
    for o in truth:
        smap.add(MapObject(**o.__dict__))
    # 初始计划中的绝对坐标提示（布局 A 的观测）
    hint = (1.0, 2.0)

    contract_cup = SpatialContract("cup", ("left_of", "sink", ""), tolerance=0.22)
    contract_table = SpatialContract("table", tolerance=0.28)
    chunks = build_chunks()
    chunks[0].contract = contract_cup
    chunks[1].contract = contract_cup
    chunks[2].contract = contract_table
    chunks[3].contract = contract_table

    # 障碍：若浅层量化 recall 太低则可能误识别（以阈值确定性表达）
    recall = map_config.recall if map_config else 0.0
    passed = 0
    asks = 0
    ground_ok = 0
    grounded_xy = None
    trace = []
    for sp in chunks:
        if not use_map:
            # 无地图：按初始绝对位置抓取，不随布局/移动更新
            target_xy = hint if sp.contract.cls == "cup" else (3.0, 2.0)
            g = GroundingResult(True, None, target_xy, 0.0, False, "no_map")
        else:
            obs = [MapObject(**o.__dict__) for o in truth]
            g = ground_contract(sp.contract, smap, obs,
                                use_semantics, use_map, recall,
                                absolute_hint=hint if sp.contract.cls == "cup" else (3.0, 2.0))
        if g.need_ask:
            asks += 1
        if g.ok:
            ground_ok += 1
        target_xy = g.xy
        flags = {sp.verify_key: True}
        # 结构事件标记 + 空间一致性验证
        ok = g.ok and sp.verify(truth, flags, target_xy)
        # 位置移动场景下无地图会错位
        if sp.ctype in ("approach", "grasp") and moved and not use_map:
            ok = False
        trace.append({"chunk": sp.name, "ground_ok": g.ok,
                      "oid": g.oid, "method": g.method,
                      "xy": None if g.xy is None else (round(g.xy[0], 2), round(g.xy[1], 2)),
                      "ask": g.need_ask, "ok": ok})
        if ok:
            passed += 1
        else:
            break  # 块验证失败即停（可回滚重试，此处统计首次通过率）
    return {
        "profile": profile.name,
        "layout": layout, "moved": moved,
        "use_map": use_map, "use_semantics": use_semantics,
        "delta": None if map_config is None else map_config.delta,
        "bits": None if map_config is None else map_config.bits,
        "recall": round(recall, 3),
        "resident_kb": None if map_config is None else round(map_config.resident_bytes / 1024, 1),
        "query_ms": None if map_config is None else round(map_config.query_ms, 3),
        "util": None if map_config is None else round(map_config.util, 3),
        "passed": passed, "n_chunks": len(chunks),
        "success": passed == len(chunks),
        "ground_ok": ground_ok, "asks": asks, "trace": trace,
    }


# ==================== 5. 合成自检与对比 ====================
def demo():
    profiles = make_profiles()
    print("=" * 78)
    print("[1] 嵌入式地图配置选择（内存 + EDF 可调度性 + 语义召回率 >= 0.90）")
    configs = {}
    for pname, prof in profiles.items():
        cfg = choose_map_config(prof)
        configs[pname] = cfg
        if cfg is None:
            print(f"  {pname:22s}: 无可行配置")
        else:
            print(f"  {pname:22s}: delta={cfg.delta:.2f}m bits={cfg.bits} "
                  f"cache={cfg.tile_cache} recall={cfg.recall:.3f} "
                  f"RAM={cfg.resident_bytes/1024:.1f}KB util={cfg.util:.3f} "
                  f"q={cfg.query_ms:.3f}ms")
    # 演示无嵌入式协同（固定高分辨率 0.02m/8bit）在 MCU 上不可行
    fine = SemanticMap(delta=0.02, bits=8, tile_cache=4)
    scale = (0.10 / fine.delta) ** 2 * (fine.bits / 8.0)
    map_c = 2.0 * scale / profiles["MCU_STM32H7"].speed_factor
    ok, u = profiles["MCU_STM32H7"].schedulable(map_c)
    print(f"  [无协同固定0.02m@MCU] full_bytes={fine.full_bytes/1024:.1f}KB "
          f"resident={fine.resident_bytes()/1024:.1f}KB map_C={map_c:.1f}ms "
          f"util={u:.2f} schedulable={ok}")
    print()

    print("=" * 78)
    print("[2] 语义指代消解：关系 left_of(sink) 排除 cup_decoy；布局 B 仍正确")
    for layout in ("A", "B"):
        truth = build_world(layout)
        sm = SemanticMap()
        for o in truth:
            sm.add(MapObject(**o.__dict__))
        contract = SpatialContract("cup", ("left_of", "sink", ""))
        g = ground_contract(contract, sm, truth, True, True, 0.95)
        all_cups = [o.oid for o in truth if o.cls == "cup"]
        print(f"  layout={layout}: all_cups={all_cups} -> grounded={g.oid} "
              f"xy={g.xy} ambiguity={g.ambiguity:.3f} need_ask={g.need_ask}")
    # 真正的语义歧义：两只杯子都在 sink 左侧
    amb = SemanticMap()
    amb.add(MapObject("cup_a", "cup", 1.0, 2.0, {"grasp"}, 0.2))
    amb.add(MapObject("cup_b", "cup", 1.2, 3.0, {"grasp"}, 0.2))
    amb.add(MapObject("sink", "sink", 3.0, 2.5, {"support"}, 0.1, False))
    g = ground_contract(contract, amb, list(amb.objects.values()), True, True, 0.95)
    print(f"  ambiguous_scene: cands=2 -> ambiguity={g.ambiguity:.3f} "
          f"need_ask={g.need_ask} (语义熵门控主动询问)")
    print()

    print("=" * 78)
    print("[3] 对比实验（合成）：布局 A / 布局 B / 布局 B+目标移动")
    edge_cfg = configs["EDGE_JETSON_ORIN_NANO"]
    mcu_cfg = configs["MCU_STM32H7"]
    scenarios = [
        ("A", False), ("B", False), ("B", True),
    ]
    methods = [
        ("B1_no_map",          dict(use_map=False, use_semantics=False, cfg=None)),
        ("B2_geom_only",       dict(use_map=True,  use_semantics=False, cfg=edge_cfg)),
        ("B3_semantic_edge",   dict(use_map=True,  use_semantics=True,  cfg=edge_cfg)),
        ("B4_semantic_mcu",    dict(use_map=True,  use_semantics=True,  cfg=mcu_cfg)),
    ]
    summary = {}
    for mname, m in methods:
        rows = []
        for layout, moved in scenarios:
            r = run_episode(profiles["EDGE_JETSON_ORIN_NANO"] if m["cfg"] is edge_cfg
                            else profiles["MCU_STM32H7"],
                            m["cfg"], layout, moved,
                            m["use_map"], m["use_semantics"])
            rows.append(r)
        succ = sum(r["success"] for r in rows) / len(rows)
        gacc = sum(r["ground_ok"] for r in rows) / (len(rows) * 4)
        asks = sum(r["asks"] for r in rows)
        summary[mname] = (succ, gacc, asks, rows)
        print(f"  {mname:20s} success={succ:.2f} ground_ok={gacc:.2f} asks={asks}")
        for r in rows:
            print(f"      layout={r['layout']} moved={r['moved']} "
                  f"passed={r['passed']}/{r['n_chunks']} delta={r['delta']} "
                  f"recall={r['recall']} q={r['query_ms']}ms util={r['util']}")
    print()

    print("=" * 78)
    print("[4] 量化位宽权衡（同 Edge 平台）")
    for bits in (4, 8, 16):
        sm = SemanticMap(delta=0.10, bits=bits)
        r = run_episode(profiles["EDGE_JETSON_ORIN_NANO"],
                        MapConfig(0.10, bits, 8, sm.recall,
                                  sm.resident_bytes(), sm.query_ms(profiles["EDGE_JETSON_ORIN_NANO"]),
                                  0.5, True),
                        "B", True, True, True)
        print(f"  bits={bits:2d}: recall={sm.recall:.3f} RAM={sm.resident_bytes()/1024:.1f}KB "
              f"success={r['success']} passed={r['passed']}/4")
    print()

    print("=" * 78)
    print("[5] 动态重定位轨迹（语义地图在 B+移动 场景下逐块验证）")
    r = summary["B3_semantic_edge"][3][2]
    for t in r["trace"]:
        print("   ", t)
    print("=" * 78)


if __name__ == "__main__":
    demo()
