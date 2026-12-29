from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set
import math, random, itertools, heapq

# ==================== 基础工具（纯标准库） ====================
def vadd(a, b): return [a[0]+b[0], a[1]+b[1]]
def vsub(a, b): return [a[0]-b[0], a[1]-b[1]]
def vmul(a, s): return [a[0]*s, a[1]*s]
def vdot(a, b): return a[0]*b[0] + a[1]*b[1]
def vnorm(a): return math.hypot(a[0], a[1])
def vclip(a, cap):
    n = vnorm(a)
    return vmul(a, cap/n) if n > cap and n > 1e-12 else list(a)
def dist(a, b): return math.hypot(a[0]-b[0], a[1]-b[1])
def clamp(x, lo, hi): return max(lo, min(hi, x))

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8
    @property
    def margin_boost(self):
        return {"calm":0.05,"anxious":0.18,"excited":0.08,"fatigued":0.12}[self.label]
    @property
    def speed_cap(self):
        return {"calm":1.0,"anxious":0.55,"excited":1.1,"fatigued":0.7}[self.label]
    @property
    def beta(self):
        return {"calm":0.0,"anxious":-0.3,"excited":0.2,"fatigued":-0.1}[self.label]

@dataclass
class ChunkSpec:
    cid: int
    name: str
    pos: Tuple[float, float]
    service: float
    deps: List[int] = field(default_factory=list)
    kind: str = "navigate"

def build_chunks():
    # 三条交叉支路（路径在中心区域交汇，用于触发群体避碰/CBF）
    return [
        ChunkSpec(0, "approach_A", (2.0,2.0), 0.4, [], "approach"),
        ChunkSpec(1, "grasp_A",    (2.0,2.0), 0.8, [0], "grasp"),
        ChunkSpec(2, "place_A",    (8.0,8.0), 0.7, [1], "place"),
        ChunkSpec(3, "approach_B", (2.0,8.0), 0.4, [], "approach"),
        ChunkSpec(4, "grasp_B",    (2.0,8.0), 0.8, [3], "grasp"),
        ChunkSpec(5, "place_B",    (8.0,2.0), 0.7, [4], "place"),
        ChunkSpec(6, "approach_C", (8.0,5.0), 0.4, [], "approach"),
        ChunkSpec(7, "grasp_C",    (8.0,5.0), 0.8, [6], "grasp"),
        ChunkSpec(8, "place_C",    (2.0,5.0), 0.7, [7], "place"),
    ]

@dataclass
class Robot:
    rid: int
    x: List[float]
    affect: Affect
    base_speed: float
    material: str
    q: List[float] = field(default_factory=lambda: [0.6, -0.8])
    v: List[float] = field(default_factory=lambda: [0.0, 0.0])
    bundle: List[int] = field(default_factory=list)
    done: Set[int] = field(default_factory=set)

# ==================== 1. 群体块分配：分布式共识拍卖 ====================

def chunk_cost(robot: Robot, chunk: ChunkSpec, last_pos: Tuple[float,float],
               pher_bonus: float = 0.0, latency_hat: float = 0.0) -> float:
    v_eff = max(0.05, robot.base_speed * robot.affect.speed_cap)
    travel = dist(last_pos, chunk.pos) / v_eff
    service = chunk.service / max(0.3, robot.affect.speed_cap)
    energy = 0.15 * dist(last_pos, chunk.pos) / 10.0
    risk = 0.25 if (robot.affect.label == "excited" and chunk.kind in ("grasp","place")) else 0.1
    affect_pen = 0.15 * robot.affect.margin_boost
    mat_pen = 0.0
    if chunk.kind in ("grasp","place") and robot.material == "hard_gripper":
        mat_pen = 0.25
    if chunk.kind == "place" and robot.material == "impedance":
        mat_pen = 0.15
    lat_pen = 0.1 * latency_hat
    return travel + service + energy + risk + affect_pen + mat_pen + lat_pen - pher_bonus

def consensus_auction(robots: List[Robot], chunks: List[ChunkSpec],
                      adjacency: Dict[int,List[int]], pher_field=None,
                      latency_hat: float = 0.0):
    """同步 max-consensus 竞标：每轮对可用块传播最优出价，直到分配完成。"""
    unassigned = set(c.cid for c in chunks)
    assigned: Dict[int,int] = {}
    for r in robots:
        r.bundle = []; r.done = set()
    last_pos = {r.rid: (r.x[0], r.x[1]) for r in robots}
    cdict = {c.cid: c for c in chunks}
    msg_count = 0; consensus_rounds = 0
    while unassigned:
        available = [c for c in chunks if c.cid in unassigned
                     and all(d in assigned for d in c.deps)]
        if not available:
            break
        local_best: Dict[int, Dict[int, Tuple[float,int]]] = {}
        for r in robots:
            lb = {}
            for c in available:
                pb = 0.0 if pher_field is None else pher_field.get(c.cid, 0.0)
                cost = chunk_cost(r, c, last_pos[r.rid], pb, latency_hat)
                lb[c.cid] = (cost, r.rid)
            local_best[r.rid] = lb
            msg_count += len(available)
        # 传播 diameter 轮（小规模图用 n 作上界）
        for _ in range(len(robots)):
            new_best = {}
            for r in robots:
                merged = dict(local_best[r.rid])
                for nb in adjacency.get(r.rid, []):
                    for cid, val in local_best[nb].items():
                        cur = merged.get(cid)
                        if cur is None or val[0] < cur[0] or (val[0] == cur[0] and val[1] < cur[1]):
                            merged[cid] = val
                new_best[r.rid] = merged
                msg_count += len(merged)
            local_best = new_best
            consensus_rounds += 1
        global_best = local_best[robots[0].rid]
        chosen = None; best_val = None
        for c in available:
            val = global_best[c.cid]
            if best_val is None or val[0] < best_val[0]:
                best_val, chosen = val, (c.cid, val[1], val[0])
        if chosen is None:
            break
        cid, rid, cost = chosen
        assigned[cid] = rid
        unassigned.discard(cid)
        r = next(x for x in robots if x.rid == rid)
        r.bundle.append(cid)
        last_pos[rid] = cdict[cid].pos
    return assigned, msg_count, consensus_rounds

def total_route_cost(robots: List[Robot], chunks: List[ChunkSpec],
                     assignment: Dict[int,int], pher_field=None,
                     latency_hat: float = 0.0) -> float:
    cdict = {c.cid: c for c in chunks}
    total = 0.0
    for r in robots:
        tasks = sorted([cid for cid, rid in assignment.items() if rid == r.rid])
        pos = (r.x[0], r.x[1])
        for cid in tasks:
            c = cdict[cid]
            pb = 0.0 if pher_field is None else pher_field.get(cid, 0.0)
            total += chunk_cost(r, c, pos, pb, latency_hat)
            pos = c.pos
    return total

def centralized_opt(robots: List[Robot], chunks: List[ChunkSpec],
                    latency_hat: float = 0.0):
    n = len(chunks); R = len(robots)
    best = float("inf"); best_assign = None
    for combo in itertools.product(range(R), repeat=n):
        assign = {i: combo[i] for i in range(n)}
        cost = total_route_cost(robots, chunks, assign, None, latency_hat)
        if cost < best:
            best, best_assign = cost, assign
    return best, best_assign

# ==================== 2. 运动控制：整身 QP + CBF 安全滤波 ====================

L1, L2 = 0.35, 0.30
DT = 0.05
D_MIN = 0.70
R_FORM = 4.0
GAMMA_CBF = 2.5

def ee_pos(q):
    q1, q2 = q
    return [L1*math.cos(q1) + L2*math.cos(q1+q2),
            L1*math.sin(q1) + L2*math.sin(q1+q2)]

def ee_jac(q):
    q1, q2 = q
    return [[-L1*math.sin(q1) - L2*math.sin(q1+q2), -L2*math.sin(q1+q2)],
            [ L1*math.cos(q1) + L2*math.cos(q1+q2),  L2*math.cos(q1+q2)]]

def mat2_inv(A):
    a,b = A[0]; c,d = A[1]
    det = a*d - b*c
    if abs(det) < 1e-9:
        det = 1e-9 if det >= 0 else -1e-9
    return [[d/det, -b/det], [-c/det, a/det]]

def joint_control(q, affect: Affect, rho=0.12):
    """q̇* = (JᵀJ+ρI)⁻¹(Jᵀẋ_des + ρ(Φ_p(q_nom)-q))，速度按情感裁剪。"""
    des = ee_pos(q)
    target = [0.22, 0.08]
    err = [target[0]-des[0], target[1]-des[1]]
    xdot_des = [2.0*err[0], 2.0*err[1]]
    J = ee_jac(q)
    A = [[J[0][0]*J[0][0]+J[1][0]*J[1][0]+rho, J[0][0]*J[0][1]+J[1][0]*J[1][1]],
         [J[0][0]*J[0][1]+J[1][0]*J[1][1],       J[0][1]*J[0][1]+J[1][1]*J[1][1]+rho]]
    Ai = mat2_inv(A)
    jtx = [J[0][0]*xdot_des[0]+J[1][0]*xdot_des[1],
           J[0][1]*xdot_des[0]+J[1][1]*xdot_des[1]]
    q_nom = [0.6, -0.8]
    phi = [q_nom[k]*(1.0 + 0.5*affect.beta) for k in range(2)]
    rhs = [jtx[k] + rho*(phi[k]-q[k]) for k in range(2)]
    qdot = [Ai[0][0]*rhs[0]+Ai[0][1]*rhs[1],
            Ai[1][0]*rhs[0]+Ai[1][1]*rhs[1]]
    cap = 1.5 * affect.speed_cap
    return [clamp(qdot[0], -cap, cap), clamp(qdot[1], -cap, cap)]

def safe_radius(ri: Robot, rj: Robot, L_hat: float, inflate: bool) -> float:
    if not inflate:
        return D_MIN
    rel_v = ri.base_speed*ri.affect.speed_cap + rj.base_speed*rj.affect.speed_cap
    aff_infl = 0.12 * (ri.affect.margin_boost/0.18)
    return D_MIN + rel_v*L_hat + aff_infl

def cbf_safe_velocity(i, robots: List[Robot], v_des, L_hat: float,
                      inflate: bool = True, use_cbf: bool = True):
    if not use_cbf:
        return vclip(v_des, robots[i].base_speed*robots[i].affect.speed_cap)
    ri = robots[i]; v = list(v_des)
    for j, rj in enumerate(robots):
        if j == i: continue
        dx = [ri.x[0]-rj.x[0], ri.x[1]-rj.x[1]]
        d = vnorm(dx)
        if d < 1e-9:
            dx = [1.0, 0.0]; d = 1e-9
        n = [dx[0]/d, dx[1]/d]
        d_safe = safe_radius(ri, rj, L_hat, inflate)
        h = d - d_safe
        a_min = vdot(n, rj.v) - GAMMA_CBF * h
        if vdot(n, v) < a_min:
            v = vadd(v, vmul(n, a_min - vdot(n, v)))
        if d < D_MIN * 1.05:
            v = vadd(v, vmul(n, (D_MIN*1.05 - d)*4.0))
    return vclip(v, ri.base_speed * ri.affect.speed_cap)

def simulate(affects: List[str], assignment: Dict[int,int],
             chunks: List[ChunkSpec], L_hat: float = 0.02,
             use_cbf: bool = True, inflate: bool = True,
             fail: Optional[Tuple[int,int]] = None,
             reassign: Optional[Dict[int,int]] = None,
             max_time: float = 120.0, pher_field=None):
    robots = [Robot(i, [5.0, 1.0 + 4.0*i], Affect(affects[i]), 1.1,
                    ["soft_gripper","hard_gripper","impedance"][i])
              for i in range(len(affects))]
    cdict = {c.cid: c for c in chunks}
    done: Set[int] = set()
    queues: Dict[int, List[int]] = {r.rid: sorted([cid for cid, rid in assignment.items() if rid == r.rid])
                                    for r in robots}
    current: Dict[int, Optional[int]] = {r.rid: None for r in robots}
    arrive_time: Dict[int, float] = {}
    failed_once: Set[Tuple[int,int]] = set()
    min_d = float("inf"); phys_viol = 0; barrier_viol = 0
    cbf_active_steps = 0; energy = 0.0; max_pair_dist = 0.0
    steps = int(max_time / DT); t = 0.0; all_done = False
    for step in range(steps):
        # 选块与服务计时/完成判定
        for r in robots:
            if current[r.rid] is None:
                for cid in list(queues[r.rid]):
                    c = cdict[cid]
                    if all(d in done for d in c.deps):
                        current[r.rid] = cid
                        arrive_time[cid] = None
                        break
            cid = current[r.rid]
            if cid is None: continue
            c = cdict[cid]
            d_target = dist(r.x, c.pos)
            if fail is not None and fail == (r.rid, cid) and (r.rid, cid) not in failed_once:
                if d_target < 0.30:
                    failed_once.add((r.rid, cid))
                    queues[r.rid].remove(cid)
                    current[r.rid] = None
                    if reassign and cid in reassign:
                        queues[reassign[cid]].append(cid)
                    continue
            if d_target < 0.30:
                if arrive_time[cid] is None:
                    arrive_time[cid] = t
                if t - arrive_time[cid] >= c.service:
                    done.add(cid)
                    current[r.rid] = None
                    queues[r.rid].remove(cid)
        if all(c.cid in done for c in chunks):
            all_done = True; break
        # 期望速度：任务追踪 + 活跃成员间弱凝聚
        v_des_list = []
        active = {r.rid for r in robots if current[r.rid] is not None}
        for r in robots:
            cid = current[r.rid]
            if cid is None:
                vdes = [0.0, 0.0]
            else:
                c = cdict[cid]
                dx = [c.pos[0]-r.x[0], c.pos[1]-r.x[1]]
                d = vnorm(dx)
                cap = r.base_speed * r.affect.speed_cap
                vdes = vmul(dx, min(cap, 4.0*d)/max(d, 1e-9)) if d > 0.30 else [0.0,0.0]
            if r.rid in active and (cid is None or dist(r.x, cdict[cid].pos) > 1.0):
                for rj in robots:
                    if rj.rid == r.rid or rj.rid not in active: continue
                    dx = [rj.x[0]-r.x[0], rj.x[1]-r.x[1]]
                    d = vnorm(dx)
                    if d > R_FORM:
                        vdes = vadd(vdes, vmul(dx, 0.08*(d-R_FORM)/max(d,1e-9)))
            v_des_list.append(vdes)
        new_v = []
        for i, r in enumerate(robots):
            before = list(v_des_list[i])
            v = cbf_safe_velocity(i, robots, v_des_list[i], L_hat, inflate, use_cbf)
            if dist(v, before) > 1e-6:
                cbf_active_steps += 1
            new_v.append(v)
        for i, r in enumerate(robots):
            r.v = new_v[i]
            r.x = [r.x[0] + r.v[0]*DT, r.x[1] + r.v[1]*DT]
            qdot = joint_control(r.q, r.affect)
            r.q = [clamp(r.q[0]+qdot[0]*DT, -2.5, 2.5),
                   clamp(r.q[1]+qdot[1]*DT, -2.5, 2.5)]
            energy += (vdot(r.v, r.v) + 0.1*vdot(qdot, qdot)) * DT
        for i in range(len(robots)):
            for j in range(i+1, len(robots)):
                d = dist(robots[i].x, robots[j].x)
                min_d = min(min_d, d)
                if d < D_MIN: phys_viol += 1
                if d < safe_radius(robots[i], robots[j], L_hat, inflate): barrier_viol += 1
        max_pair_dist = max(max_pair_dist,
                            max(dist(robots[i].x, robots[j].x)
                                for i in range(len(robots)) for j in range(i+1, len(robots))))
        t += DT
    return {
        "all_done": all_done, "time": round(t,2), "done": len(done),
        "min_distance": round(min_d,3), "phys_viol_steps": phys_viol,
        "barrier_viol_steps": barrier_viol, "cbf_active_steps": cbf_active_steps,
        "energy": round(energy,2), "max_pair_distance": round(max_pair_dist,2),
    }

# ==================== 3. 水位线重排 vs 朴素接收序 ====================
def watermark_demo():
    true_events = [(1.0,"approach"),(2.0,"grasp"),(2.4,"carry"),(3.0,"place")]
    delays = {1.0:0.05, 2.0:0.90, 2.4:0.10, 3.0:0.20}
    arrivals = sorted([(ts+delays[ts], ts, ev) for ts, ev in true_events])
    naive_order = [ev for _,_,ev in arrivals]
    Lmax = max(delays.values())
    buf = []; wm_order = []
    for recv_t, ts, ev in arrivals:
        heapq.heappush(buf, (ts, ev))
        W = recv_t - Lmax
        while buf and buf[0][0] <= W:
            wm_order.append(heapq.heappop(buf)[1])
    while buf:
        wm_order.append(heapq.heappop(buf)[1])
    return naive_order, wm_order, arrivals

# ==================== 4. 合成自检 ====================
def run_all():
    chunks = build_chunks()
    affects = ["calm", "anxious", "excited"]
    robots = [Robot(i, [5.0, 1.0+4.0*i], Affect(affects[i]), 1.1,
                    ["soft_gripper","hard_gripper","impedance"][i]) for i in range(3)]
    adj = {0:[1], 1:[0,2], 2:[1]}
    assign, msgs, rounds = consensus_auction(robots, chunks, adj)
    print("="*72)
    print("[1] 群体块分配（分布式共识拍卖）")
    print("  assignment:", assign)
    print("  bundles:", {r.rid: sorted(r.bundle) for r in robots})
    print(f"  consensus_rounds={rounds} messages={msgs}")
    cost = total_route_cost(robots, chunks, assign)
    opt_cost, opt_assign = centralized_opt(robots, chunks)
    print(f"  consensus_cost={cost:.3f} centralized_opt={opt_cost:.3f} gap={(cost-opt_cost)/opt_cost:.3%}")
    print("  centralized_opt_assign:", opt_assign)

    print("="*72)
    print("[2] 群体运动控制 + CBF 安全滤波（3 robots, 9 chunks）")
    res_map = {
        "LAN+CBF+inflate": simulate(affects, assign, chunks, L_hat=0.02, use_cbf=True, inflate=True),
        "Congested no-CBF": simulate(affects, assign, chunks, L_hat=0.80, use_cbf=False, inflate=False),
        "Congested CBF+inflate": simulate(affects, assign, chunks, L_hat=0.80, use_cbf=True, inflate=True),
        "Congested CBF no-inflate": simulate(affects, assign, chunks, L_hat=0.80, use_cbf=True, inflate=False),
    }
    for name, res in res_map.items():
        print(f"  {name:26s} done={res['done']}/9 time={res['time']:.1f}s "
              f"min_d={res['min_distance']:.3f} phys_viol={res['phys_viol_steps']} "
              f"barrier_viol={res['barrier_viol_steps']} energy={res['energy']}")

    print("="*72)
    print("[3] 块失败 -> 共识重分配")
    failed_robot = assign.get(0, 0)
    other = next(rid for rid in range(len(robots)) if rid != failed_robot)
    res_fail = simulate(affects, assign, chunks, use_cbf=True, inflate=True,
                        fail=(failed_robot, 0), reassign={0: other})
    print(f"  chunk0 fail on robot {failed_robot} -> reassigned to robot {other}; "
          f"done={res_fail['done']}/9 time={res_fail['time']:.1f}s "
          f"phys_viol={res_fail['phys_viol_steps']} energy={res_fail['energy']}")

    print("="*72)
    print("[4] 水位线重排 vs 朴素接收序")
    naive, wm, arrivals = watermark_demo()
    print("  arrivals(recv,src,event):", [(round(a,2),b,c) for a,b,c in arrivals])
    print("  naive_order:", naive)
    print("  watermark_order:", wm)
    print("  naive_correct:", naive == ["approach","grasp","carry","place"],
          " watermark_correct:", wm == ["approach","grasp","carry","place"])

    print("="*72)
    print("[5] 情感调制：速度上限/安全边际/关节 nominal")
    for lab in ["calm","anxious","excited","fatigued"]:
        a = Affect(lab)
        q = joint_control([0.6,-0.8], a)
        print(f"  {lab:9s} speed_cap={a.speed_cap} margin_boost={a.margin_boost} "
              f"beta={a.beta:+.1f} qdot={[round(x,3) for x in q]}")
    print("="*72)

if __name__ == "__main__":
    run_all()
