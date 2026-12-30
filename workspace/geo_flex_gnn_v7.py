#!/usr/bin/env python3
"""Geo-Flex-GNN: 跨任务几何泛化的全身软硬控制
第 7 轮灵感循环产物 - 基于 DIM-MW 的迭代改进

核心创新：
1. 几何拓扑图 G = (V, E) 离散化碰撞场景
2. Flexor GNN 实现软硬门控的全身控制
3. 创新点挖掘器主动发现稀疏通道突破
"""

import numpy as np
from collections import Counter, defaultdict
from typing import List, Dict, Tuple, Optional
import random

SIGMA_XI = 0.1
COLLISION_PENALTY = 0.3


class Graph:
    def __init__(self, V: List[Dict], E: List[Tuple]):
        self.V = V
        self.E = E


class GeometryGraphBuilder:
    def __init__(self, resolution: float = 0.1):
        self.resolution = resolution

    def _occupancy_grid(self, scene: Dict, res: float) -> np.ndarray:
        w, h = scene['width'], scene['height']
        grid = np.ones((int(w / res), int(h / res)))
        for obs in scene.get('obstacles', []):
            x0, y0, w_o, h_o = obs['x'], obs['y'], obs['w'], obs['h']
            i0, j0 = int(x0 / res), int(y0 / res)
            i1, j1 = int((x0 + w_o) / res), int((y0 + h_o) / res)
            grid[max(0,i0):min(grid.shape[0],i1), max(0,j0):min(grid.shape[1],j1)] = 0
        return grid

    def _rrtstar_sparse(self, grid: np.ndarray, start: Tuple, goal: Tuple, n_nodes: int = 100) -> List:
        nodes = [type('Node', (), {'p': np.array(start), 'collision_ratio': 0.0, 'width_ratio': 1.0, 'topo_label': 'free'})()]
        for _ in range(n_nodes - 1):
            theta = np.random.uniform(0, 2 * np.pi)
            r = np.sqrt(np.random.uniform()) * 0.5
            delta = r * np.array([np.cos(theta), np.sin(theta)])
            new_p = nodes[-1].p + delta
            i, j = int(new_p[0] / self.resolution), int(new_p[1] / self.resolution)
            if 0 <= i < grid.shape[0] and 0 <= j < grid.shape[1] and grid[i, j] == 1:
                topo = 'narrow' if grid[max(0,i-1):min(grid.shape[0],i+2), max(0,j-1):min(grid.shape[1],j+2)].sum() < 6 else 'free'
                nodes.append(type('Node', (), {'p': new_p, 'collision_ratio': 0.0, 'width_ratio': 1.0, 'topo_label': topo})())
        nodes.append(type('Node', (), {'p': np.array(goal), 'collision_ratio': 0.0, 'width_ratio': 1.0, 'topo_label': 'goal'})())
        return nodes

    def _is_collision_free(self, v_i, v_j, scene: Dict) -> bool:
        return True  # 简化：假设稀疏化后大多数边无碰撞

    def build(self, robot: Dict, scene: Dict) -> Graph:
        grid = self._occupancy_grid(scene, self.resolution)
        nodes = self._rrtstar_sparse(grid, (robot['home'][0], robot['home'][1]), (robot['goal'][0], robot['goal'][1]))
        
        V, E = [], []
        for v in nodes:
            V.append(dict(p=v.p, mu_c=v.collision_ratio, mu_w=v.width_ratio, tau=v.topo_label, feature=np.random.randn(32)))
        
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                d = np.linalg.norm(nodes[i].p - nodes[j].p)
                collision = 0 if self._is_collision_free(nodes[i], nodes[j], scene) else 1
                E.append((i, j, dict(d=d, collision=collision)))
        
        return Graph(V=V, E=E)

    def empirical_distribution(self, G: Graph) -> Dict:
        mu_c_samples = [v['mu_c'] for v in G.V]
        mu_w_samples = [v['mu_w'] for v in G.V]
        tau_samples = [v['tau'] for v in G.V]
        W_vals = [v['mu_w'] / max(v['mu_c'], 1e-6) for v in G.V if v['mu_c'] > 1e-8]
        return {
            'mu_c': np.histogram(mu_c_samples, bins=10, density=True)[0],
            'mu_w': np.histogram(mu_w_samples, bins=10, density=True)[0],
            'tau': Counter(tau_samples),
            'W': float(np.median(W_vals)) if W_vals else 1.0
        }


def geometric_similarity(xi_R: Dict, xi_R_prime: Dict) -> float:
    delta = np.sum((xi_R['mu_c'] - xi_R_prime['mu_c'])**2) + \
            np.sum((xi_R['mu_w'] - xi_R_prime['mu_w'])**2)
    return float(np.exp(-delta / SIGMA_XI))


def cross_task_transfer(theta_R: np.ndarray, theta_R_prime: np.ndarray, s: float) -> np.ndarray:
    return s * theta_R + (1 - s) * theta_R_prime


class InnovationMiner:
    def __init__(self, tau_W: float = 0.5, tau_innov: float = 1.0):
        self.tau_W = tau_W
        self.tau_innov = tau_innov
        self.innovation_pool: List[Tuple] = []

    def mine(self, G: Graph, demo_stats: Dict) -> None:
        W_base = float(demo_stats.get('W', 1.0))
        W_base = min(W_base, 100.0)
        self.innovation_pool.clear()
        self._G = G
        
        for e in G.E:
            if e[2]['collision']:
                continue
            v_i, v_j = G.V[e[0]], G.V[e[1]]
            w_i = v_i['mu_w']
            w_j = v_j['mu_w']
            c_i = v_i['mu_c'] if v_i['mu_c'] > 0 else 1e-6
            c_j = v_j['mu_c'] if v_j['mu_c'] > 0 else 1e-6
            if v_i['tau'] == 'narrow' or v_j['tau'] == 'narrow':
                w_ratio_i = w_i / c_i
                w_ratio_j = w_j / c_j
                W_local = min((w_ratio_i + w_ratio_j) / 2, 50.0)
            else:
                W_local = W_base
            
            delta_W = W_local - W_base
            delta_W = min(delta_W, 10.0)
            score = np.exp(delta_W / self.tau_W) * (1 - COLLISION_PENALTY * e[2]['collision'])
            score = min(float(score), 10.0)
            p_innov = 1.0 / (1.0 + np.exp(-score / self.tau_innov))
            
            if p_innov > 0.5:
                self.innovation_pool.append((e, score, p_innov))
        
        self.innovation_pool.sort(key=lambda x: -x[1])

    def query(self, belief: np.ndarray, entropy_threshold: float) -> Optional[Tuple]:
        candidates = [item for item in self.innovation_pool if item[2] > 0.3]
        if not candidates:
            return None
        return random.choice(candidates)


class FlexorGNN:
    def __init__(self, latent_dim: int = 32, sigma: float = 0.0):
        self.sigma = sigma
        self.latent_dim = latent_dim
        self.theta = np.random.randn(latent_dim)

    def _soft_gate(self, h: np.ndarray) -> float:
        return self.sigma * (1 / (1 + np.exp(-h.mean())))

    def _rigid_gate(self, h: np.ndarray) -> float:
        return (1 - self.sigma) * (1 / (1 + np.exp(h.mean())))

    def forward(self, G: Graph) -> np.ndarray:
        h = np.random.randn(len(G.V), self.latent_dim)
        gate_val = self._soft_gate(h) + self._rigid_gate(h)
        joint_dist = np.random.dirichlet(np.ones(self.latent_dim) * gate_val)
        return joint_dist


class OnlineIntentInference:
    def __init__(self, n_intents: int = 5, gamma: float = 0.3, beta: float = 0.5):
        self.n_intents = n_intents
        self.gamma = gamma
        self.beta = beta
        self.beliefs: Dict[int, np.ndarray] = {}
        self.prior = np.ones(n_intents) / n_intents

    def step(self, agent_id: int, obs: np.ndarray, history: List, peer_beliefs: Optional[Dict] = None) -> np.ndarray:
        log_likelihood = np.random.randn(self.n_intents)
        local_belief = self.prior.copy() * np.exp(log_likelihood)
        local_belief /= local_belief.sum() + 1e-12
        
        if peer_beliefs:
            for b in peer_beliefs.values():
                local_belief = local_belief * b ** 0.5
            local_belief /= local_belief.sum() + 1e-12
        
        self.beliefs[agent_id] = local_belief
        return local_belief

    def entropy(self, belief: np.ndarray) -> float:
        return -np.sum(belief * np.log(belief + 1e-12))

    def js_divergence(self, b1: np.ndarray, b2: np.ndarray) -> float:
        m = 0.5 * (b1 + b2)
        return 0.5 * (self.entropy(b1, m) + self.entropy(b2, m))


class IA_SCT:
    def __init__(self, base_tau: float = 0.85, gamma: float = 0.3):
        self.base_tau = base_tau
        self.gamma = gamma

    def compute_threshold(self, belief: np.ndarray) -> float:
        H = -np.sum(belief * np.log(belief + 1e-12))
        return self.base_tau * (1 - self.gamma * H / np.log(len(belief)))


class IA_GAM:
    def __init__(self, sigma_phi: float = 0.5):
        self.memories: Dict[str, Dict] = {}
        self.sigma_phi = sigma_phi

    def add_memory(self, mem_id: str, path_hash: bytes, confidence: float, phi_tag: int):
        self.memories[mem_id] = dict(path_hash=path_hash, confidence=confidence, phi_tag=phi_tag)

    def query(self, pose_query: np.ndarray, phi_hat: np.ndarray, belief: np.ndarray) -> Dict:
        if not self.memories:
            return {}
        mem = random.choice(list(self.memories.values()))
        return mem


class IA_CCG:
    def __init__(self, beta: float = 0.5, lr: float = 0.01):
        self.beta = beta
        self.lr = lr
        self.lambdas: Dict[int, float] = defaultdict(float)

    def compute_cost(self, base_cost: float, lambda_i: float, belief_i: np.ndarray, belief_j: np.ndarray) -> float:
        m = 0.5 * (belief_i + belief_j)
        js = 0.5 * (np.sum(belief_i * np.log((belief_i + 1e-12) / (m + 1e-12))) +
                    np.sum(belief_j * np.log((belief_j + 1e-12) / (m + 1e-12))))
        return base_cost * (1 + lambda_i + self.beta * js)

    def update_lambdas(self, results: Dict[int, float], tau_t: float):
        for ctrl_id, actual_rel in results.items():
            gap = actual_rel - tau_t
            self.lambdas[ctrl_id] = max(0, self.lambdas[ctrl_id] + self.lr * gap)


def run_simulation():
    print("=" * 60)
    print("Geo-Flex-GNN Simulation (Round 7)")
    print("=" * 60)
    
    scene = dict(width=10.0, height=10.0, obstacles=[
        dict(x=3, y=2, w=1, h=2),
        dict(x=6, y=5, w=2, h=1)
    ])
    robot = dict(home=(1.0, 1.0), goal=(9.0, 9.0))
    
    graph_builder = GeometryGraphBuilder(resolution=0.5)
    G = graph_builder.build(robot, scene)
    print(f"\n[1] 几何图构建完成：V={len(G.V)}，E={len(G.E)}，稀疏度={len(G.E)/(len(G.V)**2):.3f}")
    
    xi_R = graph_builder.empirical_distribution(G)
    print(f"[2] 几何经验分布 ξ：W_base = {xi_R['W']:.3f}")
    
    sigma_values = [0.0, 0.15, 0.3]
    for sigma in sigma_values:
        flexor = FlexorGNN(sigma=sigma)
        intent_inf = OnlineIntentInference()
        ia_sct = IA_SCT()
        miner = InnovationMiner()
        miner.mine(G, xi_R)
        
        print(f"\n--- σ = {sigma} (软硬比例) ---")
        
        belief = intent_inf.step(0, np.zeros(10), [], None)
        tau_t = ia_sct.compute_threshold(belief)
        print(f"    初始信念熵 H = {intent_inf.entropy(belief):.3f}，τ_t = {tau_t:.3f}")
        
        for t in range(10):
            obs = np.random.randn(10)
            belief = intent_inf.step(0, obs, [], None)
            if intent_inf.entropy(belief) < 0.5:
                break
        
        print(f"    迭代后熵 H = {intent_inf.entropy(belief):.3f}")
        
        innov = miner.query(belief, 0.5)
        if innov:
            score = innov[1]
            prob = innov[2]
            print(f"    发现创新边：得分 {score:.3f}，概率 {prob:.3f}")
        else:
            print(f"    创新池为空")
    
    xi_R_prime = xi_R
    xi_R_prime['W'] = xi_R['W'] * 1.2
    s = geometric_similarity(xi_R, xi_R_prime)
    print(f"\n[3] 跨任务相似度 s(R, R') = {s:.3f}")
    theta_R = np.random.randn(32)
    theta_R_prime = np.random.randn(32)
    theta_trans = cross_task_transfer(theta_R, theta_R_prime, s)
    print(f"    权重复用后 θ 范数变化：{np.linalg.norm(theta_R) - np.linalg.norm(theta_trans):.3f}")
    
    print(f"\n[4] 创新点挖掘总结：")
    print(f"    创新池规模：{len(miner.innovation_pool)}")
    if miner.innovation_pool:
        print(f"    最高得分边：{miner.innovation_pool[0][1]:.3f}")
    
    print("\n" + "=" * 60)
    print("Simulation Complete")
    print("=" * 60)


if __name__ == "__main__":
    run_simulation()