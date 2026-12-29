```

## 2. 关键算法细节

### (1) 情感语音双通道估计与不确定性

`EmotionalSpeechEstimator.estimate` 将归一化声学特征 `[f0, energy, speech_rate, pause_ratio, jitter, asr_conf]` 映射到四类情感原型距离，经温度 `τ` 得到后验 `q_θ(e|u)`；`SpeechAffect` 导出归一化熵、ASR 置信补偿后的不确定性 `U = 0.7·H/log4 + 0.3·(1-c_asr)`，以及唤醒/效价/紧急度。所有控制参数均由后验期望加上不确定性惩罚聚合，而不是直接取 argmax：

- `speed_cap = clip(0.55 + 0.45·arousal - 0.30·U, 0.45, 1.10)`
- `margin_boost = clip(E[margin(e)] + 0.15·U, 0, 0.35)`
- `risk_budget = clip(E[B(e)] - 0.20·U, 0.08, 0.60)`
- `chunk_horizon = clip(sqrt(α(1+L)/(β)), 0.10, 0.50·speed_cap·(1-0.5·risk_budget))`

### (2) 韵律-语义联合分句 DP

`prosody_segment` 用停顿、音高重置计算间隙边界概率 `b_i`，再与语义黏合度 `g_i` 合成边界收益 `gain_i = b_i - g_i - penalty`；在最大段长 `max_len` 约束下用动态规划选切分集合 `S*`，将话语切为对齐验证谓词的子任务段。

### (3) 情感条件化任务分解

`PLANS` 定义三种粒度：`quick`（3 步、风险 0.50、成本 1.0）、`standard`（5 步、风险 0.25、成本 1.5）、`cautious`（8 步、风险 0.08、成本 2.3），每步绑定验证谓词与材料要求。`select_plan` 在风险预算 `B(u)`（受易碎/紧急文本线索进一步约束）下选择最小成本-时间方案；`proposed_decision` 计算后验期望损失（含风险违反惩罚），并与 VOI 澄清动作比较：`EU_ask = c_ask + λ_L·L + E_q[oracle cost]`，仅当 `U > 0.25` 且 `EU_ask < EU_act` 时向用户澄清。提问成本随上一轮的通信延迟 `L` 增大，因此高延迟时更倾向直接保守执行。

### (4) 语音条件化块编码

`SpeechChunkEncoder` 以块类型/指令哈希为正弦原型，叠加情感连续维度经随机投影的偏移；相同子任务跨情感保持高相似度，不同子任务保持低相似度，为跨指令参数复用提供检索基础。

### (5) 合成对比实验

`simulate_comparison` 在 600 回合中采样隐藏情感、物体易碎性、文本线索与有声学噪声/偶发抖动的语音特征，比较：
- `B1_text_only`：忽略语音情感，按中性预算静态分解；
- `B2_greedy_affect`：取后验 argmax 的情感预算，无不确定性/澄清；
- `B3_uncertainty_voi`：本方案的期望损失 + 不确定性 + VOI 澄清。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 情感语音估计 | O(|E|·d) | O(d) |
| 韵律-语义 DP 分句 | O(n·L_max) | O(n) |
| 任务分解选型 | O(|Π|) 常数 | O(1) |
| VOI 澄清决策 | O(|E|·|Π|) | O(1) |
| 块编码与相似度 | O(d) | O(d) |
| 合成实验（每回合） | O(|E|·|Π| + d) | O(1) |

## 4. 验证方法

```bash
python es_td_embc.py
```

### 实测输出（合成自检）

```text
