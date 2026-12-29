#!/usr/bin/env python3
"""SC-GAM-CCG：共享控制水平线 + 全局姿态记忆 + 协同成本引导
基于第 4 轮 ERIM-EMBC 设计：共享控制 / 位姿估计 / 成本控制
"""
from __future__ import annotations
import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from collections import defaultdict

# ==================== 0. 共享材料库 ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    status: str = "verified"
    hash: str = field(init=False)
    def __post_init__(self):
        self.hash = hashlib.sha256(f"{self.name}".encode()).hexdigest()[:12]

# ==================== 1. 全局姿态记忆（GAM - Global Attitude Memory）====================

@dataclass
class PathMemory:
    """记忆块：连续姿态片段及其置信度"""
    mem_id: str
    start_idx: int
    end_idx: int
    path_hash: str
    confidence: float
    failure_modes: List[str] = field(default_factory=list)
    
    @property
    def weight(self) -> float:
        return self.confidence
    
    def merge(self, other: 'PathMemory') -> 'PathMemory':
        new_conf = min(1.0, (self.confidence + other.confidence) / 2)
        new_id = hashlib.sha256(f"{min(self.start_idx, other.start_idx)}-{max(self.end_idx, other.end_idx)}".encode()).hexdigest()[:16]
        combined_failures = list(set(self.failure_modes + other.failure_modes))
        return PathMemory(new_id, min(self.start_idx, other.start_idx),
                         max(self.end_idx, other.end_idx), 
                         hashlib.sha256(f"merged-{self.path_hash}-{other.path_hash}".encode()).hexdigest()[:12],
                         new_conf, combined_failures)

class GlobalAttitudeMemory:
    """全局姿态知识库：多任务共享连续姿态信息"""
    
    def __init__(self, sigma: float = 0.3):
        self.memories: Dict[str, PathMemory] = {}
        self.sigma = sigma
        self.current_idx = 0
    
    def _distance(self, idx1: int, idx2: int) -> float:
        return abs(idx1 - idx2)
    
    def _weight(self, idx: int, mem: PathMemory) -> float:
        d = min(self._distance(idx, mem.start_idx),
                self._distance(idx, mem.end_idx))
        return math.exp(-d / self.sigma) if d < 3*self.sigma else 0.0
    
    def fuse_pose(self, idx: int, pose_estimate: Dict[str, Any],
                  confidence: float, failure_mode: Optional[str] = None) -> Dict[str, Any]:
        """基于 GMS 融合姿态估计"""
        weights = []
        for mem in self.memories.values():
            w = self._weight(idx, mem)
            if w > 0.01:
                weights.append((w, mem))
        
        if not weights:
            new_mem = PathMemory(
                mem_id=hashlib.sha256(str(self.current_idx).encode()).hexdigest()[:16],
                start_idx=idx, end_idx=idx,
                path_hash=hashlib.sha256(str(pose_estimate).encode()).hexdigest()[:12],
                confidence=confidence
            )
            if failure_mode:
                new_mem.failure_modes.append(failure_mode)
            self.memories[new_mem.mem_id] = new_mem
            return {"pose": pose_estimate, "confidence": confidence, "source": "new_memory"}
        
        total_w = sum(w for w, _ in weights)
        fused_conf = min(1.0, confidence + total_w * 0.5)
        
        best_mem = max(weights, key=lambda x: x[0])[1]
        if confidence > best_mem.confidence + 0.1:
            new_mem = PathMemory(
                mem_id=hashlib.sha256(str(self.current_idx).encode()).hexdigest()[:16],
                start_idx=idx, end_idx=idx,
                path_hash=hashlib.sha256(str(pose_estimate).encode()).hexdigest()[:12],
                confidence=fused_conf
            )
            if failure_mode:
                new_mem.failure_modes.append(failure_mode)
            self.memories[new_mem.mem_id] = new_mem
        
        return {"pose": pose_estimate, "confidence": fused_conf, "source": f"fused_idx_{idx}", "memory_id": best_mem.mem_id}
    
    def query_nearby(self, idx: int, radius: int = 2) -> List[PathMemory]:
        """查询索引附近的记忆块"""
        result = []
        for mem in self.memories.values():
            if self._distance(idx, mem.start_idx) <= radius or self._distance(idx, mem.end_idx) <= radius:
                result.append(mem)
        return result

# ==================== 2. 共享控制水平线（SCT - Shared Control Threshold）===================

@dataclass
class ControllerState:
    controller_id: str
    base_success_rate: float = 0.85
    allocated_retries: int = 1
    attempts: int = 0
    is_isolated: bool = False
    last_failure_modes: List[str] = field(default_factory=list)
    
    @property
    def reliability(self) -> float:
        n_eff = 1.0 if self.attempts == 0 else self.attempts / (1 + (self.attempts - 1) * 0.3)
        return 1.0 - (1.0 - self.base_success_rate) ** min(n_eff, 3)

class SharedControlThreshold:
    """共享控制水平线：决定哪些控制器可以共享资源"""
    
    def __init__(self, target_reliability: float = 0.85, tolerance: float = 0.05):
        self.target = target_reliability
        self.tolerance = tolerance
        self.controllers: Dict[str, ControllerState] = {}
        self.global_threshold: float = target_reliability
    
    def register(self, ctrl_id: str, base_rate: float = 0.85) -> None:
        self.controllers[ctrl_id] = ControllerState(ctrl_id, base_rate)
    
    def update_result(self, ctrl_id: str, passed: bool, 
                      failure_modes: Optional[List[str]] = None) -> None:
        if ctrl_id not in self.controllers:
            return
        ctrl = self.controllers[ctrl_id]
        if passed:
            ctrl.attempts = 0
        else:
            ctrl.attempts += 1
            if failure_modes:
                ctrl.last_failure_modes = failure_modes
    
    def compute_global_threshold(self) -> float:
        """计算共享水平线：R^T = (ΠᵢRᵢ)^(1/n)"""
        if not self.controllers:
            return self.target
        log_prod = sum(math.log(max(1e-9, c.reliability)) for c in self.controllers.values())
        n = len(self.controllers)
        self.global_threshold = math.exp(log_prod / n)
        return self.global_threshold
    
    def get_shared_status(self) -> Dict[str, Dict[str, Any]]:
        """返回每个控制器的共享状态"""
        self.compute_global_threshold()
        result = {}
        for ctrl_id, ctrl in self.controllers.items():
            is_shared = ctrl.reliability >= self.global_threshold - self.tolerance
            result[ctrl_id] = {
                "reliability": ctrl.reliability,
                "is_isolated": not is_shared,
                "gap_to_threshold": self.global_threshold - ctrl.reliability,
                "provides_evidence": ctrl.is_isolated and ctrl.attempts > 0
            }
            ctrl.is_isolated = not is_shared
        return result
    
    def get_shared_controllers(self) -> List[str]:
        """获取可共享资源的控制器列表"""
        return [cid for cid, st in self.get_shared_status().items() if not st["is_isolated"]]
    
    def get_isolated_controllers(self) -> List[str]:
        """获取隔离模式下的控制器，提供 FMEA 诊断"""
        status = self.get_shared_status()
        return [cid for cid, st in status.items() if st["is_isolated"]]

# ==================== 3. 协同成本引导（CCG - Cost-Constrained Guidance）===================

@dataclass
class Task:
    task_id: str
    weight: float
    base_duration: float
    required_controllers: List[str]
    deadline: float = float('inf')

class CostGuidedDistribution:
    """协同成本引导分配器：最小化总完成时间"""
    
    def __init__(self, sct: SharedControlThreshold, learning_rate: float = 0.1):
        self.sct = sct
        self.lr = learning_rate
        self.lambda_penalty: Dict[str, float] = defaultdict(float)
    
    def _controller_cost(self, ctrl_id: str, task: Task) -> float:
        """估计控制器完成任务的耗时"""
        ctrl = self.sct.controllers.get(ctrl_id)
        if ctrl is None:
            return float('inf')
        base = task.base_duration
        if ctrl.is_isolated:
            base *= 2.0
        penalty = self.lambda_penalty[ctrl_id]
        return base * (1 + penalty)
    
    def allocate_tasks(self, tasks: List[Task]) -> Dict[str, List[Task]]:
        """为每个控制器分配任务"""
        shared_ctls = self.sct.get_shared_controllers()
        isolated_ctls = self.sct.get_isolated_controllers()
        all_ctls = shared_ctls + isolated_ctls
        
        allocation: Dict[str, List[Task]] = {cid: [] for cid in all_ctls}
        
        for task in tasks:
            best_ctl = None
            best_cost = float('inf')
            
            for req_ctl in task.required_controllers:
                if req_ctl in all_ctls:
                    cost = self._controller_cost(req_ctl, task)
                    if cost < best_cost:
                        best_cost = cost
                        best_ctl = req_ctl
            
            if best_ctl is None and all_ctls:
                best_ctl = min(all_ctls, key=lambda c: self._controller_cost(c, task))
            
            if best_ctl and best_ctl in allocation:
                allocation[best_ctl].append(task)
        
        pending = [t for t in tasks if not any(t in alloc for alloc in allocation.values())]
        for ctrl_id in all_ctls:
            allocation[ctrl_id].extend(pending[:len(pending)//max(1, len(all_ctls))])
            pending = pending[len(pending)//max(1, len(all_ctls)):]
        
        return allocation
    
    def update_lambdas(self, results: Dict[str, float]) -> None:
        """Robbins-Monro 更新拉格朗日乘子"""
        for ctrl_id, actual_reliability in results.items():
            gap = actual_reliability - self.sct.global_threshold
            self.lambda_penalty[ctrl_id] += self.lr * gap
            self.lambda_penalty[ctrl_id] = max(0, self.lambda_penalty[ctrl_id])

# ==================== 4. 核心控制器 ====================

@dataclass  
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    base_success_rate: float = 0.85
    max_retries: int = 1
    attempts: int = 0
    passed: bool = False

class ControlAllocator:
    """基于共享水平线和成本的控制器分配"""
    
    def __init__(self, shared_threshold: SharedControlThreshold, 
                 cost_guidance: CostGuidedDistribution):
        self.sct = shared_threshold
        self.cc = cost_guidance
    
    def distribute_chunks(self, chunks: List[Chunk], num_controllers: int = 2) -> Dict[str, List[Chunk]]:
        """将块分配给控制器"""
        ctrl_ids = [f"controller_{i}" for i in range(num_controllers)]
        for cid in ctrl_ids:
            self.sct.register(cid)
        
        for i, chunk in enumerate(chunks):
            ctrl_id = ctrl_ids[i % num_controllers]
            chunk.max_retries = 1 if self.sct.controllers[ctrl_id].is_isolated else 0
            self.sct.controllers[ctrl_id].base_success_rate = chunk.base_success_rate
        
        self.sct.compute_global_threshold()
        
        assignment: Dict[str, List[Chunk]] = {cid: [] for cid in ctrl_ids}
        for i, chunk in enumerate(chunks):
            ctrl_id = ctrl_ids[i % num_controllers]
            assignment[ctrl_id].append(chunk)
        
        return assignment

# ==================== 5. 仿真与测试 ====================

def demo_scenario():
    print("=" * 60)
    print("[SC-GAM-CCG] 共享控制 + 位姿估计 + 成本控制")
    print("=" * 60)
    
    print("\n[Demo 1] 全局姿态记忆（GAM）")
    gam = GlobalAttitudeMemory(sigma=0.25)
    
    pose1 = {"x": 1.0, "y": 0.0, "theta": 0.1}
    result1 = gam.fuse_pose(0, pose1, 0.9)
    print(f"  索引 0：{result1['pose']} 置信度={result1['confidence']:.2f} 来源={result1['source']}")
    
    pose2 = {"x": 1.9, "y": 0.1, "theta": 0.15}
    result2 = gam.fuse_pose(1, pose2, 0.85)
    print(f"  索引 1：{result2['pose']} 置信度={result2['confidence']:.2f} 来源={result2['source']}")
    
    nearby = gam.query_nearby(1, radius=1)
    print(f"  索引 1 附近记忆块数: {len(nearby)}")
    
    print("\n[Demo 2] 共享控制水平线（SCT）")
    sct = SharedControlThreshold(target_reliability=0.85)
    
    ctrl_a = "controller_A"
    ctrl_b = "controller_B"
    sct.register(ctrl_a, 0.88)
    sct.register(ctrl_b, 0.90)
    
    status = sct.get_shared_status()
    for cid, st in status.items():
        print(f"  {cid}: R={st['reliability']:.3f}, is_isolated={st['is_isolated']}, "
              f"gap={st['gap_to_threshold']:.3f}")
    
    shared = sct.get_shared_controllers()
    print(f"  可共享控制器: {shared}")
    
    print("\n[Demo 3] 成本引导分配（CCG）")
    cc = CostGuidedDistribution(sct, learning_rate=0.15)
    
    tasks = [
        Task("T1", 1.0, 5.0, ["controller_A"]),
        Task("T2", 1.5, 8.0, ["controller_B"]),
        Task("T3", 0.8, 3.0, ["controller_A", "controller_B"])
    ]
    
    allocation = cc.allocate_tasks(tasks)
    for cid, tsks in allocation.items():
        print(f"  {cid} 分配任务: {[t.task_id for t in tsks]}")
    
    cc.update_lambdas({ctrl_a: 0.86, ctrl_b: 0.89})
    print(f"  学习后 λ: A={cc.lambda_penalty[ctrl_a]:.4f}, B={cc.lambda_penalty[ctrl_b]:.4f}")

def run_consistency_check():
    print("\n" + "=" * 60)
    print("[Consistency Check] 全局水平线不变性")
    sct = SharedControlThreshold(target_reliability=0.85)
    
    for i in range(3):
        sct.register(f"ctrl_{i}", 0.9 - i*0.03)
    
    threshold = sct.compute_global_threshold()
    
    prod = 1.0
    for cid, c in sct.controllers.items():
        prod *= c.reliability
        print(f"  {cid} R={c.reliability:.3f}, is_isolated={c.is_isolated}")
    
    print(f"  全局水平线: {threshold:.4f}")
    expected_threshold = prod ** (1/len(sct.controllers))
    print(f"  理论值: {expected_threshold:.4f}")
    print(f"  一致性: {abs(threshold - expected_threshold) < 1e-6}")
    print("  风险：若控制器间存在协同效应，独立乘积低估整体可靠性")

if __name__ == "__main__":
    demo_scenario()
    run_consistency_check()
    print("\n" + "=" * 60)
    print("[风险] 本轮最大风险：共享水平线依赖全局结果收集，")
    print("        网络分区时可能出现误判的协同分配；")
    print("        同时 GMS 融合的 α 参数更新需维持一致性。")
    print("=" * 60)