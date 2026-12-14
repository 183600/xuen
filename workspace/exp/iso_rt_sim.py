#!/usr/bin/env python3
"""U-C1 (状态隔离 / 嵌入式系统) 的两个最小可复现实验。

A) 状态泄漏差分回放：一个带 history / reflex latch / RNG / running-stat /
   slow-cache 的小策略，在共享全局状态 vs 每 episode 胶囊下的输出差异。
B) 实时预算：用公开 VLA 延迟量级算 T_a 下限；并模拟慢通道 GPU 非抢占
   段长度对快通道 deadline miss 的影响。
"""
import json, math, random, statistics
from collections import deque

TAU = 1/30.0  # 数据集 30fps -> 33.33ms
H = 4

# ---------------- A. state leakage ----------------
class GlobalState:
    def __init__(self):
        self.hist = deque(maxlen=H)
        self.latch = 0
        self.rng = random.Random(12345)
        self.n = 0
        self.mean = 0.0
        self.slow_cache = 0.0

class Capsule:
    def __init__(self, seed):
        self.hist = deque(maxlen=H)
        self.latch = 0
        self.rng = random.Random(seed)
        self.n = 0
        self.mean = 0.0
        self.slow_cache = 0.0

def step(st, x, cmd, driver):
    if not st.hist:                       # 空历史 warm-up：用当前帧填满
        for _ in range(H):
            st.hist.append(x)
    st.hist.append(x)
    err = abs(cmd - x)
    if err > 1.2 and st.latch == 0:
        st.latch = 3                      # 接触反射锁存
    base = math.tanh(sum(st.hist)/len(st.hist) - x)
    noise = 0.10 * st.rng.gauss(0, 1)     # 采样噪声
    a = base + noise + (2.0 if st.latch > 0 else 0.0)
    if st.latch > 0:
        st.latch -= 1
    st.n += 1
    st.mean += (x - st.mean) / st.n       # running stat
    if driver: st.slow_cache = 0.5*st.slow_cache + 0.5*x
    return a

def ep_seq(name, T=12):
    out=[]
    for t in range(T):
        if name=="A":
            x = 0.6*math.sin(0.5*t) + (1.8 if t==5 else 0.0)
            cmd = 0.0
        else:
            x = -0.7 + 0.2*math.cos(0.3*t)
            cmd = 0.0
        out.append((x,cmd))
    return out

A, B = ep_seq("A"), ep_seq("B")

def run_serial():
    sa, sb = Capsule(1), Capsule(2)
    ya = [step(sa,x,c,False) for x,c in A]
    yb = [step(sb,x,c,False) for x,c in B]
    return ya, yb

def _run(schedule, make_state):
    states = {"A": make_state(1), "B": make_state(2)}
    outs = {"A": [], "B": []}
    seqs = {"A": A, "B": B}
    idx = {"A":0,"B":0}
    for name in schedule:
        i = idx[name]
        if i < len(seqs[name]):
            x,c = seqs[name][i]
            outs[name].append(step(states[name],x,c,False))
            idx[name]+=1
    return outs["A"], outs["B"]

def run_naive(schedule):
    shared = GlobalState()
    return _run(schedule, lambda seed: shared)

def run_capsule(schedule):
    return _run(schedule, lambda seed: Capsule(seed))

ya_s, yb_s = run_serial()
inter = []
for t in range(12):
    inter += ["A","B"]
naive = run_naive(inter)
caps  = run_capsule(inter)

def diff(a,b):
    n=min(len(a),len(b))
    d=[abs(a[i]-b[i]) for i in range(n)]
    return max(d) if d else 0.0, sum(x>1e-9 for x in d)/max(n,1)

naive_d = {"A": diff(naive[0], ya_s), "B": diff(naive[1], yb_s)}
caps_d  = {"A": diff(caps[0],  ya_s), "B": diff(caps[1],  yb_s)}

rng = random.Random(7)
fuzz_naive=[]; fuzz_caps=[]
for _ in range(200):
    sched=[]
    for t in range(12): sched += ["A","B"]
    rng.shuffle(sched)
    nv = run_naive(sched); cp = run_capsule(sched)
    fuzz_naive.append(max(diff(nv[0],ya_s)[0], diff(nv[1],yb_s)[0]))
    fuzz_caps.append(max(diff(cp[0],ya_s)[0], diff(cp[1],yb_s)[0]))


# ---------------- A2. reset() 串扰：官方 reset 无 episode/robot 标识 ----------------
def reset_state(st):
    # 模拟“只清了一部分”的 reset：清 hist/latch/统计，漏掉 RNG
    st.hist.clear(); st.latch = 0; st.n = 0; st.mean = 0.0; st.slow_cache = 0.0

def run_A_with_reset(shared, target):
    sts = {"A": shared(1), "B": shared(2)}
    ya=[]
    for i,(x,c) in enumerate(A):
        if i == 6:
            reset_state(sts[target])       # B 的 episode 开始 -> 调 reset()
        ya.append(step(sts["A"],x,c,False))
    return ya

# naive: 单例 policy, B.reset() 清的是共享状态 -> 清到 A 头上
_shared = GlobalState()
naive_A = run_A_with_reset(lambda seed: _shared, "B")
# capsule router: B.reset() 只清 B 的胶囊
caps_A  = run_A_with_reset(lambda seed: Capsule(seed), "B")
_sA = Capsule(1)
yA_serial = [step(_sA,x,c,False) for x,c in A]
_, frac_naive = diff(naive_A, yA_serial)
_, frac_caps  = diff(caps_A,  yA_serial)
reset_x = {
  "describe":"A 跑 6 步后 B 开始 episode 并调用 reset()；比较 A 的 12 步轨迹与 A 单独跑",
  "naive_shared_object_max_abs_diff":round(diff(naive_A,yA_serial)[0],4),
  "naive_contaminated_frac":round(frac_naive,4),
  "capsule_router_max_abs_diff":round(diff(caps_A,yA_serial)[0],6),
  "capsule_contaminated_frac":round(frac_caps,6),
}

# ---------------- B1. T_a lower bound from public latency ----------------
lat = [
 ("OpenVLA-7B BF16 / Jetson AGX Orin", 955.2),
 ("OpenVLA-7B INT8 / Jetson AGX Orin", 573.6),
 ("OpenVLA-7B INT4 / Jetson AGX Orin", 374.7),
 ("OpenVLA-7B ActionFlow / AGX Orin (~3.20FPS)", 312.5),
 ("OpenVLA-7B BF16 / RTX 5090 (~7.62FPS)", 131.2),
 ("OpenVLA-7B ActionFlow / RTX 5090 (~19.45FPS)", 51.4),
]
COMM = 10.0
feas=[]
for name,c in lat:
    ta_min = math.ceil((c+COMM)/(TAU*1000.0))
    P4 = 4*TAU*1000.0
    feas.append({"platform":name,"C_f_ms":c,"Ta_min":ta_min,"Ta4_feasible":ta_min<=4,
                 "react_exp_Ta4_ms":round(P4/2 + c + COMM,1),
                 "react_worst_Ta4_ms":round(P4 + c + COMM,1)})
# B3: slow-mode utilization feasibility
P4 = 4*TAU*1000.0; C_f = 51.4; C_s = 300.0
U_slack = (P4 - C_f - COMM)/P4
util=[]
for K in [2,3,4,5,6,8]:
    U_s = C_s/(K*P4)
    util.append({"K":K,"U_s":round(U_s,3),"U_slack":round(U_slack,3),
                 "feasible":U_s <= U_slack})

# ---------------- B2. slow path non-preemptible GPU segment ----------------
def sim_scheduler(q_slow, T_a=4, K=4, horizon=60.0, jitter=0.0, seed=3):
    """单 GPU 离散时间模拟。快任务周期 T_a*tau、硬 deadline=arrival+period；
    慢任务每 K*period 到达、工作量 C_s，以 q_slow ms 为不可抢占段运行。
    慢段内快任务到达只能等到段尾（模拟 CUDA kernel 不可抢占）。"""
    rnd = random.Random(seed)
    C_f = 51.4; C_s = 300.0; period = T_a*TAU*1000.0
    fast_next = 0.0; slow_next = 0.0
    fast_q = []; fast_resp = []
    slow_work_left = 0.0; slow_active=False; slow_start=None; slow_done=[]
    seg_left = 0.0; t = 0.0; dt = 1.0
    while t < horizon*1000.0:
        while fast_next <= t + 1e-9:
            fast_q.append([fast_next, C_f*(1+(rnd.uniform(-jitter,jitter) if jitter else 0))])
            fast_next += period
        if not slow_active and slow_work_left <= 0 and slow_next <= t + 1e-9:
            slow_active=True; slow_work_left=C_s; slow_start=t; slow_next += K*period
        if slow_active and seg_left <= 1e-9:
            if fast_q:
                arr, wl = fast_q[0]
                run = min(dt, wl); fast_q[0][1]-=run
                if fast_q[0][1] <= 1e-9:
                    fast_resp.append(t+run-arr); fast_q.pop(0)
            elif slow_work_left > 0:
                run = min(q_slow, slow_work_left)
                seg_left = run; slow_work_left -= run
        elif slow_active and seg_left > 0:
            run = min(dt, seg_left); seg_left -= run
            if seg_left <= 1e-9 and slow_work_left <= 1e-9:
                slow_done.append(t+run-slow_start); slow_active=False
        t += dt
    miss = sum(1 for r in fast_resp if r > period+1e-9)/max(len(fast_resp),1)
    p99 = sorted(fast_resp)[max(0,math.ceil(0.99*len(fast_resp))-1)] if fast_resp else 0
    return {"q_slow_ms":q_slow,"fast_n":len(fast_resp),"fast_miss_rate":round(miss,4),
            "fast_p99_ms":round(p99,1),
            "fast_max_ms":round(max(fast_resp),1) if fast_resp else None,
            "slow_mean_ms":round(statistics.mean(slow_done),1) if slow_done else None,
            "slow_done_n":len(slow_done)}

sched=[sim_scheduler(q) for q in [300,150,50,20,10,5,1]]

out={
 "A2_reset_crosstalk":reset_x,
 "A_state_leakage":{
   "interleaved_schedule":"A,B alternating, 12 steps each",
   "naive_max_abs_diff":{"A":round(naive_d['A'][0],4),"B":round(naive_d['B'][0],4)},
   "naive_contaminated_frac":{"A":round(naive_d['A'][1],4),"B":round(naive_d['B'][1],4)},
   "capsule_max_abs_diff":{"A":round(caps_d['A'][0],6),"B":round(caps_d['B'][0],6)},
   "fuzz200_naive_max_diff":round(max(fuzz_naive),4),
   "fuzz200_capsule_max_diff":round(max(fuzz_caps),6),
   "note":"B 在 naive 下继承 A 的 history/latch/RNG/running-stat；capsule 逐位一致。"
 },
 "B1_Ta_feasibility":feas,
 "B2_slow_interference":sched,
 "B3_slow_utilization":{"P_Ta4_ms":round(P4,1),"U_slack":round(U_slack,3),
                        "C_s_ms":C_s,"rows":util},
 "assumptions":{"tau_ms":round(TAU*1000,2),"C_f_ms":51.4,"C_s_ms":300.0,"K":4,"comm_ms":COMM,
                "note":"C_f 取自公开 OpenVLA 量级；C_s 为示例 progress/VQA 头量级，需实测。"}
}
print(json.dumps(out,ensure_ascii=False,indent=2))
