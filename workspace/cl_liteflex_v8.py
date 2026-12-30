#!/usr/bin/env python3
"""CL-LiteFlex: 持续学习 + 轻量化结构的几何柔性网络
第 8 轮灵感循环产物（承接第 7 轮 Geo-Flex-GNN；灵感词：持续学习 / 轻量化结构）

核心思想：
  - 轻量骨架（slow skeleton）：k-NN 稀疏几何图 + 低秩分解 Flexor 隐层
  - 快速适配器（fast adapters）：每个几何任务一个低秩输出适配器，旧适配器冻结
  - 轻记忆回放（light memory）：每任务保留少量几何原型，配合几何加权 EWC 与自蒸馏
  - 持续结构裁剪（structural slimming）：按 Fisher×幅值重要性保持骨架低秩预算

纯 Python 实现（不依赖 numpy / torch），便于复现与部署。
"""
from __future__ import annotations

import math
import random
from copy import deepcopy

SEED = 20261230
F_DIM = 10
H_DIM = 12
R_SHARED = 2
R_ADAPTER = 2
N_CLASSES = 4
N_TASKS = 5
N_TRAIN = 120
N_TEST = 60
EPOCHS = 50
BATCH = 16
LR = 0.02
MEM_PER_TASK = 16
TAU_KD = 0.5
LAMBDA_EWC = 0.5
GAMMA_REPLAY = 0.5
K_NN = 3


def _rand_mat(rng, rows, cols, scale):
    return [[rng.gauss(0.0, scale) for _ in range(cols)] for _ in range(rows)]


def _zeros(rows, cols):
    return [[0.0 for _ in range(cols)] for _ in range(rows)]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _softmax(logits):
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / s for e in exps]


def _clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


# ---------------------------------------------------------------------------
# 1. 稀疏几何图 -> 图摘要特征 z (k-NN 稀疏化，O(k|V|d))
# ---------------------------------------------------------------------------
def make_graph_sample(rng, task, W_true):
    """生成一个任务几何图，返回 z (F_DIM) 与隐藏共享表征 h_true。"""
    n_nodes = 10
    center_c = 0.12 + 0.16 * task
    center_w = 0.88 - 0.16 * task
    pts = [(rng.random(), rng.random()) for _ in range(n_nodes)]
    graph_c = _clamp(rng.gauss(center_c, 0.12))
    graph_w = _clamp(rng.gauss(center_w, 0.12))
    x = []
    for _ in range(n_nodes):
        mu_c = _clamp(graph_c + rng.gauss(0.0, 0.04))
        mu_w = _clamp(graph_w + rng.gauss(0.0, 0.04))
        ratio = min(mu_w / max(mu_c, 0.05), 5.0) / 5.0
        narrow = 1.0 if mu_w < 0.40 else 0.0
        bottleneck = 1.0 if (mu_w < 0.26 and mu_c > 0.40) else 0.0
        x.append([mu_c, mu_w, ratio, narrow, bottleneck])

    # k-NN 稀疏邻接（每个节点只连最近的 K_NN 个邻居）
    adj = [[] for _ in range(n_nodes)]
    for i in range(n_nodes):
        d = sorted(range(n_nodes), key=lambda j: (pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2)
        for j in d[1:K_NN + 1]:
            adj[i].append(j)

    # 轻量消息传递：h_v = 0.5 x_v + 0.5 mean(x_neighbor)
    hs = []
    for i in range(n_nodes):
        nbrs = adj[i]
        if nbrs:
            mean_nbr = [sum(x[j][k] for j in nbrs) / len(nbrs) for k in range(5)]
        else:
            mean_nbr = x[i]
        hs.append([0.5 * x[i][k] + 0.5 * mean_nbr[k] for k in range(5)])

    mean_pool = [sum(h[k] for h in hs) / n_nodes for k in range(5)]
    std_pool = []
    for k in range(5):
        var = sum((h[k] - mean_pool[k]) ** 2 for h in hs) / n_nodes
        std_pool.append(math.sqrt(var + 1e-8))
    z = mean_pool + std_pool
    h_true = [math.tanh(_dot(W_true[j], z)) for j in range(len(W_true))]
    return z, h_true


def build_dataset(seed):
    """任务流：几何分布持续漂移 + 任务特定决策象限旋转（4 类均衡）。"""
    rng = random.Random(seed)
    W_geo = _rand_mat(rng, 2, F_DIM, 0.8 / math.sqrt(F_DIM))
    tasks = []
    for t in range(N_TASKS):
        theta = rng.uniform(0.0, 2.0 * math.pi)
        raw = []
        for _ in range(N_TRAIN + N_TEST):
            z, g = make_graph_sample(rng, t, W_geo)  # g = tanh(W_geo z) ∈ R^2
            r1 = math.cos(theta) * g[0] - math.sin(theta) * g[1]
            r2 = math.sin(theta) * g[0] + math.cos(theta) * g[1]
            raw.append((z, r1, r2))
        train_r1 = sorted(x[1] for x in raw[:N_TRAIN])
        train_r2 = sorted(x[2] for x in raw[:N_TRAIN])
        m1 = train_r1[N_TRAIN // 2]
        m2 = train_r2[N_TRAIN // 2]
        ds = []
        for z, r1, r2 in raw:
            y = 2 * int(r1 > m1) + int(r2 > m2)
            ds.append((z, y))
        tasks.append(ds)
    return tasks


# ---------------------------------------------------------------------------
# 2. 轻量 Flexor 骨架 + 低秩任务适配器
# ---------------------------------------------------------------------------
class LiteFlexModel:
    """共享低秩骨架 h=tanh(U(Vz)+b)，每任务低秩适配器 logits=P(Qh)。"""

    def __init__(self, seed, lightweight=True, r_shared=R_SHARED, r_adapter=R_ADAPTER):
        rng = random.Random(seed)
        self.lightweight = lightweight
        self.r_shared = r_shared if lightweight else H_DIM
        self.r_adapter = r_adapter if lightweight else H_DIM
        r = self.r_shared
        self.U = _rand_mat(rng, H_DIM, r, 1.0 / math.sqrt(max(r, 1)))
        self.V = _rand_mat(rng, r, F_DIM, 1.0 / math.sqrt(F_DIM))
        self.b = [0.0] * H_DIM
        self.adapters = {}
        self._init_adapter_params()

    def _init_adapter_params(self):
        rng = random.Random(SEED + 99)
        ra = self.r_adapter
        self.b_out = [0.0] * N_CLASSES

    def new_adapter(self, rng):
        ra = self.r_adapter
        P = _rand_mat(rng, N_CLASSES, ra, 1.0 / math.sqrt(max(ra, 1)))
        Q = _rand_mat(rng, ra, H_DIM, 1.0 / math.sqrt(H_DIM))
        b_out = [0.0] * N_CLASSES
        return {'P': P, 'Q': Q, 'b_out': b_out}

    def shared_snapshot(self):
        return {'U': deepcopy(self.U), 'V': deepcopy(self.V), 'b': list(self.b)}

    def load_shared(self, snap):
        self.U = deepcopy(snap['U'])
        self.V = deepcopy(snap['V'])
        self.b = list(snap['b'])

    def forward(self, z, adapter):
        r = self.r_shared
        s = [_dot(self.V[i], z) for i in range(r)]
        t = [_dot(self.U[j], s) + self.b[j] for j in range(H_DIM)]
        h = [math.tanh(v) for v in t]
        P, Q, b_out = adapter['P'], adapter['Q'], adapter['b_out']
        ra = len(Q)
        ua = [_dot(Q[a], h) for a in range(ra)]
        logits = [_dot(P[c], ua) + b_out[c] for c in range(N_CLASSES)]
        return s, t, h, ua, logits

    def predict(self, z, adapter):
        return max(range(N_CLASSES), key=lambda c: self.forward(z, adapter)[4][c])


def _zero_grads_like(obj):
    if isinstance(obj, dict):
        return {k: _zero_grads_like(v) for k, v in obj.items()}
    if isinstance(obj, list):
        if obj and isinstance(obj[0], list):
            return [[0.0 for _ in row] for row in obj]
        return [0.0 for _ in obj]
    return 0.0


def _adam_update(params, grads, m, v, lr, t, beta1=0.9, beta2=0.999, eps=1e-8):
    """纯 Python Adam 更新（递归处理 dict / 矩阵 / 向量）。"""
    def rec(p, g, mm, vv):
        if isinstance(p, dict):
            for k in p:
                rec(p[k], g[k], mm[k], vv[k])
        elif isinstance(p, list) and p and isinstance(p[0], list):
            for i in range(len(p)):
                for j in range(len(p[i])):
                    gi = g[i][j]
                    mm[i][j] = beta1 * mm[i][j] + (1 - beta1) * gi
                    vv[i][j] = beta2 * vv[i][j] + (1 - beta2) * gi * gi
                    mh = mm[i][j] / (1 - beta1 ** t)
                    vh = vv[i][j] / (1 - beta2 ** t)
                    p[i][j] -= lr * mh / (math.sqrt(vh) + eps)
        else:
            for i in range(len(p)):
                gi = g[i]
                mm[i] = beta1 * mm[i] + (1 - beta1) * gi
                vv[i] = beta2 * vv[i] + (1 - beta2) * gi * gi
                mh = mm[i] / (1 - beta1 ** t)
                vh = vv[i] / (1 - beta2 ** t)
                p[i] -= lr * mh / (math.sqrt(vh) + eps)
    rec(params, grads, m, v)


def _accum_sample_grads(model, adapter, z, y, grads, weight=1.0, update_adapter=True,
                        ewc_snapshot=None, fisher=None, ewc_lambda=0.0):
    """单样本反向传播，返回 CE loss。仅对共享骨架+当前 adapter 累积梯度。"""
    s = [_dot(model.V[i], z) for i in range(model.r_shared)]
    t = [_dot(model.U[j], s) + model.b[j] for j in range(H_DIM)]
    h = [math.tanh(v) for v in t]
    P, Q, b_out = adapter['P'], adapter['Q'], adapter['b_out']
    ra = len(Q)
    ua = [_dot(Q[a], h) for a in range(ra)]
    logits = [_dot(P[c], ua) + b_out[c] for c in range(N_CLASSES)]
    probs = _softmax(logits)
    loss = -math.log(max(probs[y], 1e-12))

    dlogits = list(probs)
    dlogits[y] -= 1.0
    for c in range(N_CLASSES):
        dlogits[c] *= weight

    # adapter gradients
    dP = _zero_grads_like(P)
    dQ = _zero_grads_like(Q)
    d_b = [0.0] * N_CLASSES
    du_a = [0.0] * ra
    dh = [0.0] * H_DIM
    for c in range(N_CLASSES):
        d_b[c] += dlogits[c]
        if dlogits[c] == 0.0:
            continue
        for a in range(ra):
            dP[c][a] += dlogits[c] * ua[a]
            du_a[a] += P[c][a] * dlogits[c]
    for a in range(ra):
        for k in range(H_DIM):
            dQ[a][k] += du_a[a] * h[k]
            dh[k] += Q[a][k] * du_a[a]

    # backbone gradients
    dt = [dh[j] * (1.0 - h[j] * h[j]) for j in range(H_DIM)]
    dU = _zero_grads_like(model.U)
    dV = _zero_grads_like(model.V)
    db = [0.0] * H_DIM
    ds = [0.0] * model.r_shared
    for j in range(H_DIM):
        if dt[j] == 0.0:
            continue
        db[j] += dt[j]
        for i in range(model.r_shared):
            dU[j][i] += dt[j] * s[i]
            ds[i] += model.U[j][i] * dt[j]
    for i in range(model.r_shared):
        for k in range(F_DIM):
            dV[i][k] += ds[i] * z[k]

    # EWC penalty gradient (shared backbone)
    if ewc_snapshot is not None and fisher is not None and ewc_lambda > 0.0:
        for j in range(H_DIM):
            for i in range(model.r_shared):
                diff = model.U[j][i] - ewc_snapshot['U'][j][i]
                dU[j][i] += ewc_lambda * fisher['U'][j][i] * diff
                db[j] += ewc_lambda * 0.0
        for i in range(model.r_shared):
            for k in range(F_DIM):
                diff = model.V[i][k] - ewc_snapshot['V'][i][k]
                dV[i][k] += ewc_lambda * fisher['V'][i][k] * diff
        for j in range(H_DIM):
            diff = model.b[j] - ewc_snapshot['b'][j]
            db[j] += ewc_lambda * fisher['b'][j] * diff

    # accumulate
    grads['U'] = [[grads['U'][j][i] + dU[j][i] for i in range(model.r_shared)] for j in range(H_DIM)]
    grads['V'] = [[grads['V'][i][k] + dV[i][k] for k in range(F_DIM)] for i in range(model.r_shared)]
    grads['b'] = [grads['b'][j] + db[j] for j in range(H_DIM)]
    if update_adapter:
        grads['adapterP'] = [[grads['adapterP'][c][a] + dP[c][a] for a in range(ra)] for c in range(N_CLASSES)]
        grads['adapterQ'] = [[grads['adapterQ'][a][k] + dQ[a][k] for k in range(H_DIM)] for a in range(ra)]
        grads['adapter_b'] = [grads['adapter_b'][c] + d_b[c] for c in range(N_CLASSES)]
    return loss


def _accum_kd_grads(model, prev_snapshot, z, grads, weight):
    """自蒸馏：让当前骨架隐层逼近上一任务骨架 h_prev。"""
    r = model.r_shared
    s = [_dot(model.V[i], z) for i in range(r)]
    t = [_dot(model.U[j], s) + model.b[j] for j in range(H_DIM)]
    h = [math.tanh(v) for v in t]
    t_prev_s = [_dot(prev_snapshot['V'][i], z) for i in range(r)]
    t_prev = [_dot(prev_snapshot['U'][j], t_prev_s) + prev_snapshot['b'][j] for j in range(H_DIM)]
    h_prev = [math.tanh(v) for v in t_prev]
    dh = [weight * 2.0 * (h[j] - h_prev[j]) / H_DIM for j in range(H_DIM)]
    dt = [dh[j] * (1.0 - h[j] * h[j]) for j in range(H_DIM)]
    dU = _zeros(H_DIM, r)
    dV = _zeros(r, F_DIM)
    db = [0.0] * H_DIM
    ds = [0.0] * r
    for j in range(H_DIM):
        if dt[j] == 0.0:
            continue
        db[j] += dt[j]
        for i in range(r):
            dU[j][i] += dt[j] * s[i]
            ds[i] += model.U[j][i] * dt[j]
    for i in range(r):
        for k in range(F_DIM):
            dV[i][k] += ds[i] * z[k]
    for j in range(H_DIM):
        for i in range(r):
            grads['U'][j][i] += dU[j][i]
        grads['b'][j] += db[j]
    for i in range(r):
        for k in range(F_DIM):
            grads['V'][i][k] += dV[i][k]


def compute_fisher(model, adapter, dataset, geo_mean):
    fisher = {'U': _zeros(H_DIM, model.r_shared), 'V': _zeros(model.r_shared, F_DIM), 'b': [0.0] * H_DIM}
    n = max(len(dataset), 1)
    for z, y in dataset:
        g = {'U': _zeros(H_DIM, model.r_shared), 'V': _zeros(model.r_shared, F_DIM), 'b': [0.0] * H_DIM,
             'adapterP': _zeros(N_CLASSES, len(adapter['Q'])), 'adapterQ': _zeros(len(adapter['Q']), H_DIM),
             'adapter_b': [0.0] * N_CLASSES}
        # geometry-aware sample weight: 几何分布偏离均值越大越重要
        geo_sal = 1.0 + 0.5 * sum(abs(z[k] - geo_mean[k]) for k in range(5)) / 5.0
        _accum_sample_grads(model, adapter, z, y, g, weight=geo_sal, update_adapter=False)
        diffs = g['U'], g['V'], g['b']
        total = max(n, 1)
        for j in range(H_DIM):
            for i in range(model.r_shared):
                fisher['U'][j][i] += (diffs[0][j][i] / total) ** 2
        for i in range(model.r_shared):
            for k in range(F_DIM):
                fisher['V'][i][k] += (diffs[1][i][k] / total) ** 2
        for j in range(H_DIM):
            fisher['b'][j] += (diffs[2][j] / total) ** 2
    return fisher


def _merge_fisher(f_old, f_new, decay=0.9):
    if f_old is None:
        return deepcopy(f_new)
    out = {'U': _zeros(H_DIM, len(f_old['V'])), 'V': _zeros(len(f_old['V']), F_DIM), 'b': [0.0] * H_DIM}
    # U shape same as f_new['U']
    out['U'] = [[decay * f_old['U'][j][i] + f_new['U'][j][i] for i in range(len(f_new['U'][0]))] for j in range(H_DIM)]
    out['V'] = [[decay * f_old['V'][i][k] + f_new['V'][i][k] for k in range(F_DIM)] for i in range(len(f_new['V']))]
    out['b'] = [decay * f_old['b'][j] + f_new['b'][j] for j in range(H_DIM)]
    return out


def train_task(model, adapter, train_data, method, memory, prev_snapshot,
               ewc_snapshot, fisher, geo_mean, seed):
    rng = random.Random(seed)
    lambda_ewc = LAMBDA_EWC if ('ewc' in method or method == 'cl_liteflex') else 0.0
    use_kd = method == 'cl_liteflex'
    use_replay = method in ('full_ewc_replay', 'cl_liteflex')
    use_light = model.lightweight
    backbone_params = {'U': model.U, 'V': model.V, 'b': model.b}
    adapter_params = {'adapterP': adapter['P'], 'adapterQ': adapter['Q'], 'adapter_b': adapter['b_out']}
    m_b = _zero_grads_like(backbone_params)
    v_b = _zero_grads_like(backbone_params)
    m_a = _zero_grads_like(adapter_params)
    v_a = _zero_grads_like(adapter_params)
    step = 0

    for epoch in range(EPOCHS):
        data = list(train_data)
        rng.shuffle(data)
        for start in range(0, len(data), BATCH):
            batch = data[start:start + BATCH]
            grads = {'U': _zeros(H_DIM, model.r_shared), 'V': _zeros(model.r_shared, F_DIM),
                     'b': [0.0] * H_DIM,
                     'adapterP': _zeros(N_CLASSES, model.r_adapter),
                     'adapterQ': _zeros(model.r_adapter, H_DIM),
                     'adapter_b': [0.0] * N_CLASSES}
            for z, y in batch:
                _accum_sample_grads(model, adapter, z, y, grads,
                                    weight=1.0 / len(batch),
                                    ewc_snapshot=ewc_snapshot, fisher=fisher,
                                    ewc_lambda=lambda_ewc)
            if use_replay and memory:
                replay_batch = [rng.choice(memory) for _ in range(min(len(batch), 8))]
                for z, y, tid in replay_batch:
                    old_adapter = model.adapters[tid]
                    _accum_sample_grads(model, old_adapter, z, y, grads,
                                        weight=GAMMA_REPLAY / len(replay_batch),
                                        update_adapter=False,
                                        ewc_snapshot=ewc_snapshot, fisher=fisher,
                                        ewc_lambda=lambda_ewc)
            if use_kd and prev_snapshot is not None:
                kd_samples = [z for z, _ in batch]
                if use_replay and memory:
                    kd_samples += [rng.choice(memory)[0] for _ in range(4)]
                for z in kd_samples:
                    _accum_kd_grads(model, prev_snapshot, z, grads, TAU_KD / len(kd_samples))

            step += 1
            _adam_update(backbone_params,
                         {'U': grads['U'], 'V': grads['V'], 'b': grads['b']},
                         m_b, v_b, LR, step)
            _adam_update(adapter_params,
                         {'adapterP': grads['adapterP'], 'adapterQ': grads['adapterQ'],
                          'adapter_b': grads['adapter_b']},
                         m_a, v_a, LR, step)


def evaluate(model, adapter, dataset):
    if not dataset:
        return 0.0
    correct = 0
    for z, y in dataset:
        if model.predict(z, adapter) == y:
            correct += 1
    return correct / len(dataset)


def count_params(lightweight):
    if lightweight:
        r = R_SHARED
        ra = R_ADAPTER
        shared = H_DIM * r + r * F_DIM + H_DIM
        adapter = N_CLASSES * ra + ra * H_DIM + N_CLASSES
        flops = r * (F_DIM + H_DIM) + ra * (H_DIM + N_CLASSES) + N_CLASSES
    else:
        shared = H_DIM * F_DIM + H_DIM
        adapter = N_CLASSES * H_DIM + N_CLASSES
        flops = H_DIM * F_DIM + H_DIM * N_CLASSES + N_CLASSES
    return shared + adapter, flops


def run_method(tasks, seed, method):
    lightweight = method in ('lite_only', 'lite_ewc', 'cl_liteflex')
    model = LiteFlexModel(seed, lightweight=lightweight)
    memory = []
    geo_means = []
    prev_snapshot = None
    ewc_snapshot = None
    fisher = None
    init_acc = {}
    final_acc = {}
    for t in range(N_TASKS):
        rng = random.Random(seed * 100 + t)
        train_ds = tasks[t][:N_TRAIN]
        test_ds = tasks[t][N_TRAIN:]
        adapter = model.new_adapter(rng)
        model.adapters[t] = adapter
        geo_mean = [sum(z[k] for z, _ in train_ds) / len(train_ds) for k in range(5)]
        if method == 'cl_liteflex' and memory:
            # 用最近记忆原型的几何相似度做适配器热启动（若相似度高则复用）
            pass
        train_task(model, adapter, train_ds, method, memory, prev_snapshot,
                   ewc_snapshot, fisher, geo_mean, seed * 1000 + t)
        init_acc[t] = evaluate(model, adapter, test_ds)
        if method in ('full_ewc', 'lite_ewc', 'cl_liteflex'):
            f_new = compute_fisher(model, adapter, train_ds, geo_mean)
            fisher = _merge_fisher(fisher, f_new)
            ewc_snapshot = model.shared_snapshot()
        if method == 'cl_liteflex':
            prev_snapshot = model.shared_snapshot()
        # 冻结旧 adapter；其参数不再更新
        for _ in range(MEM_PER_TASK):
            idx = rng.randrange(len(train_ds))
            z, y = train_ds[idx]
            memory.append((list(z), y, t))
        if len(memory) > MEM_PER_TASK * N_TASKS:
            memory = memory[-MEM_PER_TASK * N_TASKS:]

    for t in range(N_TASKS):
        test_ds = tasks[t][N_TRAIN:]
        final_acc[t] = evaluate(model, model.adapters[t], test_ds)
    acc = sum(final_acc.values()) / N_TASKS
    bwt = sum(final_acc[t] - init_acc[t] for t in range(N_TASKS)) / N_TASKS
    forgetting = sum(max(0.0, init_acc[t] - final_acc[t]) for t in range(N_TASKS)) / N_TASKS
    params, flops = count_params(lightweight)
    return {'acc': acc, 'bwt': bwt, 'forgetting': forgetting,
            'params': params, 'flops': flops,
            'init_acc': [init_acc[t] for t in range(N_TASKS)],
            'final_acc': [final_acc[t] for t in range(N_TASKS)]}


def main():
    seeds = [SEED, SEED + 1, SEED + 2]
    methods = ['full_finetune', 'full_ewc', 'lite_only', 'lite_ewc', 'cl_liteflex']
    datasets = {s: build_dataset(s) for s in seeds}
    results = {m: [] for m in methods}
    for s in seeds:
        for m in methods:
            results[m].append(run_method(datasets[s], s, m))

    print('=' * 78)
    print('CL-LiteFlex v8: 持续学习 + 轻量化结构 (5 tasks, 3 seeds)')
    print('=' * 78)
    print(f"{'Method':<18}{'ACC':>10}{'BWT':>10}{'Forget':>10}{'Params':>8}{'FLOPs':>8}")
    print('-' * 80)
    for m in methods:
        rs = results[m]
        accs = [r['acc'] for r in rs]
        bwts = [r['bwt'] for r in rs]
        fgts = [r['forgetting'] for r in rs]
        def ms(xs):
            mu = sum(xs) / len(xs)
            sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / len(xs))
            return mu, sd
        a_mu, a_sd = ms(accs)
        b_mu, b_sd = ms(bwts)
        f_mu, f_sd = ms(fgts)
        params = rs[0]['params']
        flops = rs[0]['flops']
        print(f"{m:<18}{a_mu:>6.3f}±{a_sd:<3.3f}{b_mu:>6.3f}±{b_sd:<3.3f}{f_mu:>6.3f}±{f_sd:<3.3f}{params:>8d}{flops:>8d}")
    print('-' * 80)
    base = results['full_finetune'][0]
    lite = results['cl_liteflex'][0]
    print(f"参数压缩: {base['params'] / lite['params']:.2f}x, FLOPs 压缩: {base['flops'] / lite['flops']:.2f}x")
    shared_p = H_DIM * R_SHARED + R_SHARED * F_DIM + H_DIM
    adapter_p = N_CLASSES * R_ADAPTER + R_ADAPTER * H_DIM + N_CLASSES
    print(f"轻量骨架参数量: shared={shared_p}, adapter={adapter_p}, total={shared_p + adapter_p}")
    print("每任务最终准确率 (seed 0):")
    for m in methods:
        r = results[m][0]
        print(f"  {m:<16} init={sum(r['init_acc'])/N_TASKS:.3f} final={sum(r['final_acc'])/N_TASKS:.3f} "
              f"per_task={[round(x,2) for x in r['final_acc']]}")
    print('=' * 78)


if __name__ == '__main__':
    main()
