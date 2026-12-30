#!/usr/bin/env python3
"""ELA-CRAM: Explainable LLM-guided Adaptive Control with Risk Assessment Model.

Round 1 implementation based on three inspiration words:
  - adaptive control (self-adjusting PID based on uncertainty)
  - explainability (chain-of-thought reasoning for decisions)
  - large language model (world model for risk prediction)

Core idea: LLM generates risk assessments and control rationales; 
a risk function R(s,a,c) drives adaptive PID parameter tuning;
each decision is accompanied by a verifiable reasoning chain.

Pure standard library implementation. Run: python ela_cram_r1.py
"""

import math
import random
import re

# 模型参数
ACTION_NAMES = ['forward', 'backward', 'stop']
TAU_BASE = 1.0    # 风险阈值
ALPHA = 0.5       # KL 散度权重  
BETA = 0.1        # 解释惩罚权重

def simulate_llm_reasoning(state_desc, goal_desc, candidates):
    """模拟 LLM 的 chain-of-thought 推理过程"""
    vel_match = re.search(r'velocity=([0-9.]+)', state_desc)
    pos_match = re.search(r'position=\(([0-9.]+),([0-9.]+)\)', state_desc)
    obs_match = re.search(r'obstacle_dist=([0-9.]+)', state_desc)
    
    velocity = float(vel_match.group(1)) if vel_match else 0.0
    position = (float(pos_match.group(1)), float(pos_match.group(2))) if pos_match else (0.0, 0.0)
    obstacle = float(obs_match.group(1)) if obs_match else 5.0
    
    goal_parts = goal_desc.split(';')
    goal_pos = tuple(map(float, goal_parts[0].split('(')[1].split(')')[0].split(',')))
    goal_tol = float(goal_parts[1].split('tol=')[1])
    
    results = {}
    explanations = []
    
    explanations.append(f"Step 1: Analyze state - velocity={velocity}, pos={position}, obstacle_dist={obstacle}")
    explanations.append(f"Step 2: Goal requirements - target={goal_pos}, tolerance={goal_tol}")
    
    for action in candidates:
        if action == 'forward':
            dx, dy = 0.5, 0.0
            risk = 2.0
            desc = f"forward: safe trajectory toward goal, moves closer to target"
        elif action == 'backward':
            dx, dy = -0.3, 0.0
            risk = 6.5
            desc = f"backward: moves away from goal, wastes energy"
        else:
            dx, dy = 0.0, 0.0
            risk = 4.0
            desc = f"stop: safe but no progress toward goal"
        
        new_pos = (position[0] + dx, position[1] + dy)
        dist_to_goal = math.hypot(new_pos[0] - goal_pos[0], new_pos[1] - goal_pos[1])
        
        if dist_to_goal < goal_tol:
            risk = max(0, risk - 3.0)
        
        if obstacle < 1.0 and action == 'forward':
            risk = min(10.0, risk + 4.0)
        
        results[action] = risk
        explanations.append(f"Action {action}: risk={risk:.1f}, reason: {desc}")
    
    explanations.append(f"Final: Assign numerical risk scores [0-10] for each action")
    
    return results, explanations


def encode_state(observation):
    vel_mag = math.hypot(observation['vx'], observation['vy'])
    position = (observation['x'], observation['y'])
    obstacle = observation.get('obstacle_dist', 5.0)
    return f"velocity={vel_mag:.2f}, position={position}, obstacle_dist={obstacle:.2f}"


def encode_goal(goal):
    pos = goal['target_pos']
    tol = goal.get('tolerance', 0.1)
    return f"target=({pos[0]:.1f},{pos[1]:.1f}); tol={tol:.2f}"


def compute_kl_divergence(pred_dist, goal_dist):
    kl = 0.0
    for p, q in zip(pred_dist, goal_dist):
        if p > 1e-10 and q > 1e-10:
            kl += p * math.log(p / q)
    return kl


def compute_risk(pred_dist, goal_dist, prev_expl_len):
    """风险评估函数：
    risk(s,a,c) = H(pred_dist) + alpha*KL(pred_dist || goal_dist) + beta*expl_penalty
    """
    entropy = -sum(p * math.log(p + 1e-12) for p in pred_dist if p > 1e-12)
    kl_div = compute_kl_divergence(pred_dist, goal_dist)
    expl_penalty = BETA * prev_expl_len
    return entropy + ALPHA * kl_div + expl_penalty


def compute_action_distribution(risks):
    """从风险值计算动作概率分布（风险越低概率越高）"""
    exp_risks = [math.exp(-risks[a] / TAU_BASE) for a in ACTION_NAMES]
    total = sum(exp_risks)
    return {a: exp_risks[i] / total for i, a in enumerate(ACTION_NAMES)}


def adaptive_pid(base_params, risk_level, tau=1.0):
    """基于风险动态调节 PID 参数"""
    gamma = math.exp(-risk_level / tau)
    Kp = base_params['Kp'] * (0.5 + 0.5 * gamma)
    Ki = base_params['Ki'] * (0.3 + 0.7 * gamma)
    Kd = base_params['Kd'] * (0.5 + 0.5 * gamma)
    return {'Kp': Kp, 'Ki': Ki, 'Kd': Kd, 'gamma': gamma}


def pid_control(current_error, integral, derivative, params):
    return params['Kp'] * current_error + params['Ki'] * integral + params['Kd'] * derivative


class ControlAgent:
    """ELA-CRAM 控制智能体"""
    def __init__(self, agent_id, base_pid=None):
        self.id = agent_id
        self.base_pid = base_pid or {'Kp': 1.0, 'Ki': 0.5, 'Kd': 0.1}
        self.integral = 0.0
        self.prev_error = 0.0
        self.expl_len = 0
        self.current_action = None
        self.risk_history = []
    
    def step(self, observation, goal):
        """执行一次控制决策"""
        state_desc = encode_state(observation)
        goal_desc = encode_goal(goal)
        
        risks, explanations = simulate_llm_reasoning(state_desc, goal_desc, ACTION_NAMES)
        
        action_dist = compute_action_distribution(risks)
        pred_dist = [action_dist[a] for a in ACTION_NAMES]
        goal_dist = [0.0] * len(ACTION_NAMES)
        goal_dist[2] = 1.0 if goal['tolerance'] < 0.5 else 0.5
        
        max_risk = max(risks.values())
        risk = compute_risk(pred_dist, goal_dist, self.expl_len)
        self.risk_history.append(risk)
        
        params = adaptive_pid(self.base_pid, max_risk, TAU_BASE)
        self.expl_len = len(explanations)
        
        self.current_action = min(risks, key=risks.get)
        
        error = goal['target_pos'][0] - observation['x']
        self.integral += error
        derivative = error - self.prev_error
        control_signal = pid_control(error, self.integral, derivative, params)
        self.prev_error = error
        
        return {
            'action': self.current_action,
            'control': control_signal,
            'params': params,
            'explanations': explanations,
            'risk': risk
        }


def run_simulation():
    """运行 ELA-CRAM 模拟"""
    print("=" * 60)
    print("ELA-CRAM: Explainable LLM-guided Adaptive Control")
    print("=" * 60)
    print()
    
    agents = [ControlAgent(i) for i in range(3)]
    
    goals = [
        {'target_pos': (5.0, 0.0), 'tolerance': 0.2} for _ in range(3)
    ]
    
    positions = [(0.0, 0.0) for _ in range(3)]
    obstacles = [2.5, 3.0, 2.8]
    
    for step in range(5):
        print(f"--- Step {step + 1} ---")
        total_risk = 0
        
        for i, agent in enumerate(agents):
            obs = {
                'x': positions[i][0],
                'y': positions[i][1],
                'vx': 0.3 if agent.current_action == 'forward' else -0.2 if agent.current_action == 'backward' else 0.0,
                'vy': 0.0,
                'obstacle_dist': obstacles[i]
            }
            
            result = agent.step(obs, goals[i])
            total_risk += result['risk']
            
            print(f"\nAgent {agent.id}:")
            print(f"  Action: {result['action']} (Risk: {result['risk']:.3f})")
            print(f"  PID params: Kp={result['params']['Kp']:.3f}, Ki={result['params']['Ki']:.3f}, Kd={result['params']['Kd']:.3f}")
            print(f"  γ_adapt={result['params']['gamma']:.3f}")
            print("  Explanations:")
            for line in result['explanations']:
                print(f"    {line}")
            
            if result['action'] == 'forward':
                positions[i] = (positions[i][0] + 0.5, positions[i][1])
        
        print(f"\n  Average Risk: {total_risk / 3:.3f}")
        print(f"  Positions: {[f'({p[0]:.1f},{p[1]:.1f})' for p in positions]}")
        
        if all(abs(p[0] - g['target_pos'][0]) < g['tolerance'] for p, g in zip(positions, goals)):
            print("\n  *** All agents reached goal! ***")
            break
        print()
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    all_risks = []
    for agent in agents:
        all_risks.extend(agent.risk_history)
    avg_risk = sum(all_risks) / len(all_risks) if all_risks else 0
    print(f"Average Final Risk: {avg_risk:.3f}")
    
    final_errors = [abs(p[0] - g['target_pos'][0]) for p, g in zip(positions, goals)]
    print(f"Final Errors to Goal: {[f'{e:.2f}' for e in final_errors]}")
    completion = sum(1 for e in final_errors if e < 0.2) / len(goals) * 100
    print(f"Task Completion: {completion:.0f}%")


if __name__ == "__main__":
    run_simulation()