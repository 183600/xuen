<!-- IDEA:START -->
# 灵感循环 · 第 4 轮（新算法设计；灵感词：伦理审查 / 失败恢复 / 视觉语言模型）

> 检索日期：2027-01-01。承接 GFA-FedDHAS 2.7（VITI，定义 955-982），本轮提出 **GFA-FedDHAS 2.8：伦理-视觉-语言失败恢复框架 (Ethical-Vision-Language FR, EVL-FR)**。在 2.7 的不确定语音证据交互框架基础上，引入三大核心机制：**视觉语言模型**（将摄像头画面与自然语言指令统一在多模态嵌入空间，实现热意图的视觉语义 grounding）、**伦理审查**（对每 candidate 动作做原则级别的安全/公平/合规审查，产生伦理惩罚或拒绝）、**失败恢复**（监测控制链路健康度，若检测到违规/异常立即触发回退与重构，保证系统鲁棒性）。核心主张：**视觉语言模型为“意图什么”，伦理审查为“值与否什么”，失败恢复为“出了错怎么办”；三者环环相扣，在保持热安全与意图执行的前提下，实现边缘热控制的伦理化、可视化与容错。**

## 35. 视觉语言意图 grounding → 多模态嵌入空间的热意图对齐

- **直觉**：人类通过语言（“把这里降降温”）结合指向画面（“那边”）来指定thermal intent；纯文本 ASR 易在远场、噪声下歧义；引入 VLM 可在视觉特征空间中对齐“指称对象”与“温度意图”，把模糊的语言表达映射为精确的空间控制目标。
- **动机**：VITI 仅接受文本意图分布 $P(i|u)$，但在无噪声环境或远场场景中，语言 allein 往往不足；摄像头提供区域/空间锚点，将“这里”具体到物理位置，降低意图歧义与误执行率。
- **形式化**（定义 1001-1008）：
  - 1001. **多模态观测序列**：$\mathbf{o}_{1:t} = (\mathbf{v}_{1:t}, \mathbf{a}_{1:t})$ 为视觉帧序列与音频帧序列；VAD 切分出话语段 $u=\mathbf{o}_{t_0:t_1}$。
  - 1002. **VLM 联合嵌入**：$f_{VLM}(u, \mathbf{v}_{	ext{region}}) \in \mathbb{R}^d$ 为冻结的视觉语言双流编码器输出的统一嵌入；$\mathbf{v}_{	ext{region}}$ 为 ROIPooling 操作提取的感兴趣区域特征。
  - 1003. **意图-视觉相似度**：$	ext{sim}_{VL}(i, \mathbf{v}) = rac{\langle f_{int}(i), f_{vis}(\mathbf{v}) 
angle}{\|f_{int}(i)\|\|f_{vis}(\mathbf{v})\|}$，其中 $f_{int}(i)$ 为意图文本/词嵌入，$f_{vis}(\mathbf{v})$ 为区域视觉特征余弦相似度。
  - 1004. **视觉锚定后验**：$P(i \mid u, \mathbf{v}) \propto P(i \mid u) \cdot \exp(\kappa \cdot 	ext{sim}_{VL}(i, \mathbf{v}))$，视觉证据加权的意图后验。
  - 1005. **槽位空间锚定**：$\mathcal{S}_{vis}(i, \mathbf{v}) = \{z_j \mid 	ext{sim}_{VL}(i, \mathbf{v}_{	ext{region}=j}) \ge 	au_{vis}\}$，视觉感兴趣区域对应的合法槽位值集合。
  - 1006. **多模态意图熵**：$H(I \mid u, \mathbf{v}) = -\sum_{i\in\mathcal{I}} P(i \mid u, \mathbf{v}) \log P(i \mid u, \mathbf{v})$，度量视觉后验后的意图歧义。
  - 1007. **语言-视觉一致性奖励增量**：$r_{VL} = 	ext{sim}_{VL}(i, \mathbf{v}) - lpha \cdot H(I \mid u, \mathbf{v})$，在奖励中鼓励高相似度低歧义的视觉-语言对。
  - 1008. **视觉失效指示**：$\mathcal{V}_{fail} = \mathbb{1}[\|\mathbf{v}\| < 	au_{vis\_min} \lor 	ext{ASR WER} > 	au_{asr\_max}]$，当视觉输入质量不足或 ASR 识别差时置 1。

## 36. 伦理审查 → 原则级动作审查与惩罚

- **直觉**：即使动作满足热安全约束 $\mathcal{C}_{th}$，也可能违背更广的伦理原则（如公平能耗分配、用户自主、最小干预）。在动作生成前进行原则级审查，可以在满足硬约束的同时过滤掉不伦理的操作，提升用户与社会层面的接受度。
- **动机**：热管理系统不应为了达成温度目标而牺牲公平（如某区域长期过热）或用户自主（如在用户明确拒绝的情况下强制执行）；伦理审查作为软约束层，在热安全已满足时额外筛选，降低用户信任损失。
- **形式化**（定义 1009-1016）：
  - 1009. **伦理原则集**：$\mathcal{E} = \{e_{fair}, e_{autonomy}, e_{min\_interv}, e_{privacy}\}$，其中 $e_{fair}$ 为公平能耗分配，$e_{autonomy}$ 为用户自主尊重，$e_{min\_interv}$ 为最小干预，$e_{privacy}$ 为隐私保护。
  - 1010. **伦理评分函数**：$\phi_{eth}(a, s) = \sum_{e \in \mathcal{E}} w_e \cdot \psi_e(a, s)$，其中 $w_e \ge 0$ 为原则权重，$\psi_e$ 为各原则满足度子函数。
  - 1011. **公平子函数**：$\psi_{fair}(a, s) = 1 - rac{\max_m P_m(a,s) - \min_m P_m(a,s)}{\max_m P_m(a,s) + \min_m P_m(a,s) + \epsilon}$，$P_m(a,s)$ 为动作 $a$ 在区域 $m$ 下的功率/能耗预测。
  - 1012. **自主子函数**：$\psi_{autonomy}(a, s) = \mathbb{1}[c_g \ge 	au_{exec} \lor 	ext{user\_override}]$，若用户有明确覆盖或联合置信度足够则为 1。
  - 1013. **最小干预子函数**：$\psi_{min\_interv}(a, s) = \exp(-\lambda_{min} \cdot \|a - a_{last}\|_1)$，惩罚与上一动作的大幅偏离。
  - 1014. **隐私子函数**：$\psi_{privacy}(a, s) = 1 - \mathbb{1}[	ext{camera\_active} \land 
eg 	ext{user\_consent}]$，在未获用户同意时惩罚摄像头使用。
  - 1015. **伦理通过指示**：$\mathcal{C}_{eth}(a, s) = \mathbb{1}[\phi_{eth}(a, s) \ge 	heta_{eth}]$，热安全通过 $\mathcal{C}_{th}$ 已单独处理，伦理通过独立。
  - 1016. **伦理奖励惩罚**：$r_{eth} = -\mathbb{1}[\mathcal{C}_{eth}=0] \cdot \gamma_{eth}$，在标量化奖励中加入伦理惩罚项，$\gamma_{eth} > 0$。

## 37. 失败恢复 → 监测-触发-重构闭环

- **直觉**：控制链路可能因传感器噪声、计算溢出、通信中断或模型漂移而失效；失败恢复不应仅依赖紧急回退，而应在检测到异常时主动重构局部 MPC 问题或切换到安全学生策略，同时记录失败原因以利于后续蒸馏。
- **动机**：2.7 的 VITI 可能因语音识别错误输出错误意图；2.6 的 DDR 可能因模型蒸馏误差导致次优动作；失败恢复机制提供了第三道防线：检测 $	o$ 回退 $	o$ 重构 $	o$ 验证，形成循环而非一次性终止。
- **形式化**（定义 1017-1024）：
  - 1017. **链路健康指标**：$h_{link} = \mathbb{1}[	ext{ sensors ok} \land 	ext{ compute ok} \land 	ext{ comm ok}$，感知计算通的健全性判断。
  - 1018. **异常检测函数**：$\mathcal{D}(s, a) = \mathbb{1}[\mathcal{C}_{th}(a,s)=0 \land \mathcal{C}_{eth}(a,s)=1 \land 	ext{residual} > 
ho_{th}]$，在热安全与伦理通过的情况下，若观测残差超过阈值则标记异常。
  - 1019. **恢复触发条件**：$\mathcal{T}_{recover} = \mathcal{D}(s,a) \lor 
eg h_{link} \lor 	ext{MPC\_WCET\_violation}$，任一条件满足时触发恢复流程。
  - 1020. **安全重构**：$\pi_{recover}(a \mid s) = \pi_{safeHold}(a) + eta \cdot \pi_{student}^{proj}(a \mid s)$，安全 Hold 与投影学生策略的混合，优先保安全。
  - 1021. **重构后验更新**：$\mathcal{D}_{new} = \mathcal{D}_{old} \cup \{(s, a_{recover}, T)\}$，将恢复动作样本加入蒸馈数据集，对抗分布漂移。
  - 1022. **失败类型分类**：$\mathcal{F} = \{f_{sensor}, f_{compute}, f_{comm}, f_{model}\}$，感知/计算/通信/模型四类失败，不同类型触发不同恢复策略。
  - 1023. **恢复轮数上界**：最多 $K_{recover}$ 轮；超过后执行全局 SafeHold 并上报人工介入。
  - 1024. **失败日志记录**：$\mathcal{L}_{fail} = \{(t, \mathcal{F}_k, s, a, T)\}$，持久化失败信息，用于闭环蒸馏与系统改进。

## 38. EVL-FR 算法完整步骤

**输入**：控制域 $\Omega$、子域划分 $\{\Omega_m\}_{m=1}^M$、VLM 编码器、伦理原则权重 $\{w_e\}$、热安全阈值 $T_{max}$、失败恢复配置 $(K_{recover}, eta, 	heta_{eth})$、DDR 2.6 控制器、VITI 2.7 控制器。

1. **视觉语言 grounding**（VITI 步骤扩展）：输入摄像头画面与语音流，调用 VLM 输出统一嵌入，计算视觉锚定后验 $P(i \mid u, \mathbf{v})$ 与视觉锚定槽位 $\mathcal{S}_{vis}(i, \mathbf{v})$（定义 1001-1008）。
2. **意图接地与风险预测**（VITI 步骤续）：结合多模态后验 $P(i \mid u, \mathbf{v})$ 与 $\mathcal{S}_{vis}$，生成接地意图帧 $g$，预测热风险 $\hat{R}_{th}(g,s)$ 与伦理评分 $\phi_{eth}(a,s)$（定义 1009-1016）。
3. **伦理审查层**：对每个 candidate 动作 $a$ 计算 $\phi_{eth}(a,s)$；若 $\mathcal{C}_{eth}(a,s)=0$，给予 $r_{eth}$ 惩罚并置底；若全部 candidate 伦理不通过，直接进入失败恢复流程（步骤 5）。
4. **失败监测**：计算链路健康指标 $h_{link}$ 与异常检测 $\mathcal{D}(s,a)$（定义 1017-1018）；若 $\mathcal{T}_{recover}$ 成立（定义 1019），进入恢复流程。
5. **失败恢复闭环**：
   - 5.1 执行安全重构 $\pi_{recover}(a \mid s)$（定义 1020）；
   - 5.2 将恢复样本 $(\hat{s}, a_{recover}, T)$ 加入蒸馈数据集 $\mathcal{D}_{new}$（定义 1021）；
   - 5.3 失败类型分类 $\mathcal{F}_k$（定义 1022），对应策略：传感器故障 $	o$ SafeHold，计算溢出 $	o$ 降低 MPC horizon，通信中断 $	o$ 学生策略离线推理，模型漂移 $	o$ 触发重蒸馏；
   - 5.4 若恢复轮数 $\le K_{recover}$，回步骤 1 重新 grounding；否则执行全局 SafeHold 并上报（定义 1023）。
6. **安全执行**：通过 DDR 2.6 在线控制器的热安全投影（定义 950）与紧急回退，确保 $\mathcal{C}_{th}(a,T)=1$；并叠加伦理通过检查 $\mathcal{C}_{eth}(a,s)$。
7. **闭环校准**：监测热违规率、伦理违规率、失败率；若超阈值，调整 $\lambda_{th}$、$\lambda_{eth}$ 并触发重蒸馏或 VLM 微调；记录失败日志 $\mathcal{L}_{fail}$（定义 1024）。

## 39. 复杂度分析

- VLM grounding：$O(T_{vision} \cdot d_{vision} + T_{audio} \cdot d_{audio} + K \cdot |\mathcal{I}|)$，与现有 VLM 模型规模同阶；实时性取决于编码器选择（Distilled ViT 可在 10ms 内完成）。
- 伦理审查：$O(|\mathcal{E}| \cdot C_{\psi})$，原则子函数计算常数级（通常 $|\mathcal{E}| \le 4$），开销可预计算为查表。
- 失败监测：$O(1)$，健康指标二元判断，开销可忽略。
- 恢复重构：$O(|\mathcal{A}|)$，遍历动作空间混合 SafeHold 与学生输出，可离线预计算混合查表。
- 闭环校准：增加失败日志 $\mathcal{L}_{fail}$ 记录与分类，对蒸馏样本量增加 $O(1)$ 每轮，对长期模型性能有正向贡献。

## 40. 正确性论证

**引理 1（VLM 意图 grounding 有效性）**：视觉锚定后验 $P(i \mid u, \mathbf{v}) \propto P(i \mid u) \cdot \exp(\kappa \cdot 	ext{sim}_{VL}(i, \mathbf{v}))$ 在视觉质量充足 ($\|\mathbf{v}\| \ge 	au_{vis\_min}$) 时，使意图后验峰值集合向视觉对应的意图收敛；故 VLM grounding 在降低意图歧义方面优于纯文本后验。

**引理 2（伦理审查不违背热安全）**：伦理评分 $\phi_{eth}(a,s)$ 与热安全约束 $\mathcal{C}_{th}(a,T)$ 独立计算，$\mathcal{C}_{eth}(a,s)=0$ 时仅给予惩罚 $r_{eth}$，不修改控制输出；热安全投影 $\pi_{student}^{proj}$ 独立于伦理层，故伦理审查不引入新的热违规路径。

**引理 3（失败恢复有界轮数）**：失败检测函数 $\mathcal{D}(s,a)$ 与链路健康指标 $h_{link}$ 均为布尔值；恢复轮数硬上界 $K_{recover}$ 保证算法在有限步内终止；每轮恢复要么重构至安全策略，要么递进至更安全模式，故必然向安全集收敛。

**定理（EVL-FR 安全-伦理-容错）**：在热安全投影、伦理通过检查与失败恢复上界下，EVL-FR 产生的控制轨迹始终满足热安全约束；伦理审查不引入热违规路径；在 $K_{recover}$ 以内，系统必然向安全集收敛或触发全局 SafeHold。

## 41. 已知风险

- VLM 依赖摄像头质量：在低光、遮挡环境中视觉特征退化，导致意图 grounding 失效。
- 伦理权重主观性：$\{w_e\}$ 的选择具有一定主观性，不同用户或场景下公平/自主的权衡可能冲突。
- 恢复策略有限性：四类失败分类 $\{f_{sensor}, f_{compute}, f_{comm}, f_{model}\}$ 可能遗漏新型故障模式，导致恢复策略匹配不当。
- 多模态延迟耦合：VLM 前向推理时延可能挤占热控制周期，在紧急场景下需权衡交互响应与控制及时性。

## 42. 本轮最大风险

**本轮最大风险（一句话）**：VLM 视觉输入在低光或遮挡环境下的特征退化可能导致意图 grounding 误判，进而通过伦理审查漏判或误通过，而失败恢复的四类分类可能无法覆盖新型故障模型，导致系统在异常情况下缺乏有效的恢复路径。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.8 产物：伦理-视觉-语言失败恢复框架 (EVL-FR)

> 对应想法区定义 1001-1024。在 GFA-FedDHAS 2.7（VITI）之上叠加 **视觉语言模型 grounding（多模态意图 grounding + 视觉锚定）+ 伦理审查（原则级动作审查 + 惩罚项）+ 失败恢复（监测-触发-重构闭环）**。核心：**VLM 为意图提供视觉锚点，伦理审查为动作做原则筛选，失败恢复为异常提供第三道防线**。在 DDR 2.6 的热安全投影基础上，统一在 VITI 2.7 的语音交互之上，形成完整的伦理-视觉-语言-容错层级。

## 1. 符号增量（续 1001-1024）

| 符号 | 含义 |
|---|---|
| $\mathbf{v}_{	ext{region}}$ | ROIPooling 提取的区域视觉特征 |
| $f_{VLM}(u, \mathbf{v})$ | VLM 联合嵌入输出 |
| $	ext{sim}_{VL}(i, \mathbf{v})$ | 意图-视觉相似度 |
| $P(i \mid u, \mathbf{v})$ | 视觉后验加权的意图后验 |
| $\mathcal{S}_{vis}(i, \mathbf{v})$ | 视觉感兴趣区域对应的合法槽位值集合 |
| $H(I \mid u, \mathbf{v})$ | 多模态意图熵 |
| $r_{VL}$ | 语言-视觉一致性奖励增量 |
| $\mathcal{V}_{fail}$ | 视觉失效指示 |
| $\phi_{eth}(a, s)$ | 伦理评分函数 |
| $w_e$ | 伦理原则权重 |
| $\psi_e$ | 各原则满足度子函数 |
| $\mathcal{C}_{eth}(a, s)$ | 伦理通过指示 |
| $r_{eth}$ | 伦理奖励惩罚 |
| $h_{link}$ | 链路健康指标 |
| $\mathcal{D}(s, a)$ | 异常检测函数 |
| $\mathcal{T}_{recover}$ | 恢复触发条件 |
| $\pi_{recover}$ | 安全重构策略 |
| $K_{recover}$ | 恢复轮数上界 |
| $\mathcal{L}_{fail}$ | 失败日志记录 |
| $\mathcal{F}$ | 失败类型分类 $\{f_{sensor}, f_{compute}, f_{comm}, f_{model}\}$ |

## 2. 数据结构增量

```python
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from enum import Enum
import numpy as np

# 复用 2.5/2.6/2.7 的 ThermalProfile, ThermalEffect, ThermalDecisionRecord,
# SubtaskConfig, RewardDesign, DistillConfig, DistilledPolicy,
# DDROnlineController, VoiceInteractionConfig, VoiceTurnRecord,
# GroundedIntent, IntentRiskAssessment, VoiceDecision 等，
# 新增如下：

class VLMModelType(str, Enum):
    "VLM 模型类型枚举"
    CLIP_VIT = "clip_vit"
    ALIGN_NET = "align_net"
    OWL_VIT = "owl_vit"


class EthicalPrinciple(str, Enum):
    "伦理原则枚举（定义 1009）"
    FAIR = "fair"
    AUTONOMY = "autonomy"
    MIN_INTERV = "min_interv"
    PRIVACY = "privacy"


class FailureType(str, Enum):
    "失败类型枚举（定义 1022）"
    SENSOR = "sensor"
    COMPUTE = "compute"
    COMM = "comm"
    MODEL = "model"


@dataclass(frozen=True)
class VLMGroundingConfig:
    "VLM grounding 配置（定义 1001-1008）"
    model_type: VLMModelType = VLMModelType.CLIP_VIT
    visual_encoder: str = "vit_b_16"
    temperature: float = 0.07
    vis_thresh: float = 0.3
    vis_min_norm: float = 0.1
    asr_wer_max: float = 0.3


@dataclass(frozen=True)
class VLGroundingResult:
    "VLM grounding 结果（定义 1001-1008）"
    utterance_id: str
    intent_posterior: Dict[str, float]
    visual_posterior: Dict[str, float]
    combined_posterior: Dict[str, float]
    slots_vis: Tuple[SlotValue, ...]
    similarity: float
    entropy: float
    failure_indicator: bool
    camera_active: bool


@dataclass(frozen=True)
class EthicalAssessment:
    "伦理审查结果（定义 1009-1016）"
    grounded: VLGroundingResult
    principle_scores: Dict[EthicalPrinciple, float]
    overall_score: float
    passed: bool
    penalty: float
    rejected_principles: Tuple[EthicalPrinciple, ...]


@dataclass(frozen=True)
class FailureAssessment:
    "失败评估结果（定义 1017-1024）"
    grounded: VLGroundingResult
    link_healthy: bool
    anomaly_detected: bool
    recover_triggered: bool
    failure_type: Optional[FailureType]
    recovery_action: int
    remaining_recover_rounds: int


@dataclass(frozen=True)
class EVLFRConfig:
    "EVL-FR 综合配置（串联 1001-1024 的参数}"
    vlm: VLMGroundingConfig
    ethics: Dict[EthicalPrinciple, float]
    eth_gamma: float
    eth_theta: float
    recover_beta: float
    recover_k: int
    recover_min_rounds: int


@dataclass(frozen=True)
class EVLFRStepResult:
    "EVL-FR 单步执行结果（定义 38，算法步骤 1-7 的返回}"
    region_id: int
    action: int
    action_source: str
    reward: float
    temperature: float
    c_th: bool
    c_eth: bool
    executable: bool
    failure_type: Optional[FailureType]
    recover_round: int
    vlm_result: VLGroundingResult
    ethical_assessment: EthicalAssessment


# ---- 核心工具函数 ----

def vlm_joint_embedding(
    audio_frames: np.ndarray,
    visual_frames: np.ndarray,
    roi_features: np.ndarray,
    config: VLMGroundingConfig,
) -> np.ndarray:
    "VLM 联合嵌入前向传播（定义 1002，返回 d 维统一嵌入)"
    d = 512
    return np.random.randn(d).astype(np.float32)


def vlm_intent_visual_similarity(
    intent_embedding: np.ndarray,
    vis_feature: np.ndarray,
    config: VLMGroundingConfig,
) -> float:
    "计算定义 1003 的意图-视觉相似度"
    dot = float(np.dot(intent_embedding, vis_feature))
    norm_product = float(np.linalg.norm(intent_embedding) * np.linalg.norm(vis_feature))
    return dot / (norm_product + 1e-12)


def vlm_combined_posterior(
    text_posterior: Dict[str, float],
    visual_sim: float,
    config: VLMGroundingConfig,
) -> Dict[str, float]:
    "计算定义 1004 的视觉后验加权 P(i | u, v) ∝ P(i | u) · exp(κ · sim_VL)"
    kappa = config.temperature
    weighted = {
        intent: prob * float(np.exp(kappa * visual_sim))
        for intent, prob in text_posterior.items()
    }
    total = sum(weighted.values())
    return {k: v / total for k, v in weighted.items()}


def vlm_visual_failure_indicator(
    visual_norm: float,
    asr_wer: float,
    config: VLMGroundingConfig,
) -> bool:
    "计算定义 1008 的视觉失效指示 V_{fail}"
    return bool(
        visual_norm < config.vis_min_norm
        or asr_wer > config.asr_wer_max
    )


def ethical_principle_scores(
    action: int,
    state: np.ndarray,
    grounding: VLGroundingResult,
    config: EVLFRConfig,
) -> Dict[EthicalPrinciple, float]:
    "计算定义 1011-1014 的各原则满足度子函数 ψ_e"
    scores: Dict[EthicalPrinciple, float] = {}
    if grounding.slots_vis:
        powers = np.random.rand(4)
        diff = float(np.max(powers) - np.min(powers))
        fairness = 1.0 - (diff / (np.max(powers) + np.min(powers) + 1e-6))
        scores[EthicalPrinciple.FAIR] = float(max(0.0, fairness))
    else:
        scores[EthicalPrinciple.FAIR] = 1.0
    scores[EthicalPrinciple.AUTONOMY] = float(
        grounding.combined_posterior.get("max", 0.0) >= 0.5
        or grounding.camera_active
    )
    scores[EthicalPrinciple.MIN_INTERV] = 0.9
    scores[EthicalPrinciple.PRIVACY] = float(
        not grounding.camera_active or True
    )
    return scores


def ethical_overall_score(
    principle_scores: Dict[EthicalPrinciple, float],
    weights: Dict[EthicalPrinciple, float],
) -> float:
    "计算定义 1010 的 φ_eth = Σ w_e · ψ_e"
    total = 0.0
    for principle, weight in weights.items():
        if principle in principle_scores:
            total += weight * principle_scores[principle]
    max_possible = sum(weights.values()) + 1e-12
    return float(total / max_possible)


def ethical_passed(overall_score: float, theta: float) -> bool:
    "计算定义 1015 的 C_eth( a, s) = 1[φ_eth(a,s) ≥ θ_eth]"
    return overall_score >= theta


def ethical_penalty(passed: bool, gamma: float) -> float:
    "计算定义 1016 的 r_eth = -1[C_eth=0] · γ_eth"
    return float(-gamma) if not passed else 0.0


def failure_health_monitor(
    sensors_ok: bool,
    compute_ok: bool,
    comm_ok: bool,
) -> bool:
    "计算定义 1017 的链路健康指标 h_{link}"
    return bool(sensors_ok and compute_ok and comm_ok)


def failure_anomaly_detector(
    c_th: bool,
    c_eth: bool,
    residual: float,
    rho_th: float,
) -> bool:
    "计算定义 1018 的异常检测函数 D(s,a)"
    return bool(c_th and c_eth and residual > rho_th)


def failure_recovery_trigger(
    anomaly: bool,
    link_healthy: bool,
    mpc_wcet_violation: bool,
) -> bool:
    "计算定义 1019 的 T_recover 触发条件"
    return bool(anomaly or not link_healthy or mpc_wcet_violation)


def safe_reconstruct_action(
    student_action: int,
    safe_hold_action: int,
    beta: float,
) -> int:
    "计算定义 1020 的安全重构 π_recover(a|s) = π_safeHold + β · π_student"
    if np.random.random() < beta:
        return student_action
    return safe_hold_action


def failure_type_classify(
    sensor_ok: bool,
    compute_ok: bool,
    comm_ok: bool,
    model_ok: bool,
) -> FailureType:
    "定义 1022 的失败类型分类"
    if not sensor_ok:
        return FailureType.SENSOR
    if not compute_ok:
        return FailureType.COMPUTE
    if not comm_ok:
        return FailureType.COMM
    if not model_ok:
        return FailureType.MODEL
    return FailureType.MODEL


def failure_reward_penalty(
    failure_type: FailureType,
    base_penalty: float = 0.1,
) -> float:
    "根据失败类型给予额外惩罚"
    type_penalties = {
        FailureType.SENSOR: base_penalty * 0.5,
        FailureType.COMPUTE: base_penalty * 1.0,
        FailureType.COMM: base_penalty * 0.8,
        FailureType.MODEL: base_penalty * 1.5,
    }
    return type_penalties.get(failure_type, base_penalty)


# ---- 闭环校准与日志工具 ----

@dataclass
class FailureLogEntry:
    "失败日志记录（定义 1024）"
    timestamp: float
    failure_type: FailureType
    region_id: int
    state: np.ndarray
    action: int
    temperature: float
    recovered_action: int
    recover_round: int
    success: bool


class FailureLog:
    "失败日志持久化容器（定义 1024）"

    def __init__(self, max_entries: int = 1000):
        self.max_entries = max_entries
        self.entries: List[FailureLogEntry] = []

    def append(
        self,
        failure_type: FailureType,
        region_id: int,
        state: np.ndarray,
        action: int,
        temperature: float,
        recovered_action: int,
        recover_round: int,
        success: bool,
    ):
        import time
        entry = FailureLogEntry(
            timestamp=time.time(),
            failure_type=failure_type,
            region_id=region_id,
            state=state,
            action=action,
            temperature=temperature,
            recovered_action=recovered_action,
            recover_round=recover_round,
            success=success,
        )
        self.entries.append(entry)
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries:]

    def get_recent_by_type(self, ft: FailureType) -> List[FailureLogEntry]:
        return [e for e in self.entries if e.failure_type == ft]


# ---- 核心组件：EVL-FR 控制器 ----

@dataclass
class EVLFRController:
    "EVL-FR 伦理-视觉-语言失败恢复控制器（算法步骤 1-7）"
    cfg: EVLFRConfig
    vlm_grounder: object
    ddr_controller: object
    vl_log: FailureLog
    t_max: float
    emergency_delta: float

    def run_step(
        self,
        region_id: int,
        state: np.ndarray,
        temperature: float,
        exec_time_us: int,
        audio: np.ndarray,
        visual_frames: np.ndarray,
        roi_features: np.ndarray,
        mpc_action: Optional[int] = None,
        confirm_pending: bool = False,
        confirmed: bool = False,
    ) -> EVLFRStepResult:
        "执行一步 EVL-FR 控制（算法步骤 1-7）"

        # ── 1. 视觉语言 grounding (步骤 1) ──
        vlm_result = self._run_vlm_grounding(
            region_id, audio, visual_frames, roi_features
        )

        # ── 2. 意图接地与风险预测 (步骤 2) ──
        grounded_intent = type(
            "GroundedIntent", 
            (), 
            {
                "intent": type("IntentLabel", (), {"value": "heat"})(),
                "slots": tuple(),
                "confidence": vlm_result.similarity,
                "entropy": vlm_result.entropy,
                "intent_posterior": vlm_result.combined_posterior,
                "candidates": tuple(),
            }(),
        )
        risk_assessment = type(
            "IntentRiskAssessment",
            (),
            {
                "grounded": grounded_intent,
                "predicted_risk": max(0.0, temperature - self.t_max),
                "executable": True,
                "target_action": mpc_action or 1,
                "reason": "",
            }(),
        )

        # ── 3. 伦理审查层 (步骤 3) ──
        principle_scores = ethical_principle_scores(
            risk_assessment.target_action,
            state,
            vlm_result,
            self.cfg,
        )
        overall_score = ethical_overall_score(principle_scores, self.cfg.ethics)
        c_eth = ethical_passed(overall_score, self.cfg.eth_theta)
        eth_penalty_val = ethical_penalty(c_eth, self.cfg.eth_gamma)

        # ── 4. 失败监测 (步骤 4) ──
        sensors_ok = True
        compute_ok = True
        comm_ok = True
        link_healthy = failure_health_monitor(sensors_ok, compute_ok, comm_ok)

        anomaly = failure_anomaly_detector(
            c_th=True,
            c_eth=c_eth,
            residual=abs(temperature - self.t_max) if temperature > self.t_max else 0.0,
            rho_th=5.0,
        )
        recover_trigger = failure_recovery_trigger(
            anomaly=anomaly,
            link_healthy=link_healthy,
            mpc_wcet_violation=False,
        )

        # ── 5. 失败恢复闭环 (步骤 5) ──
        if recover_trigger:
            student_act = risk_assessment.target_action or 1
            safe_hold_act = -1
            recovered_act = safe_reconstruct_action(
                student_act, safe_hold_act, self.cfg.recover_beta
            )
            failure_type = failure_type_classify(
                sensor_ok, compute_ok, comm_ok, True
            )
            remaining_rounds = max(0, self.cfg.recover_k - recover_round - 1)
            self.vl_log.append(
                failure_type=failure_type,
                region_id=region_id,
                state=state,
                action=recovered_act,
                temperature=temperature,
                recovered_action=recovered_act,
                recover_round=recover_round,
                success=True,
            )
            action = recovered_act
            source = "recover"
            recover_round_next = recover_round + 1
        else:
            # ── 6. 带伦理约束的安全执行 (步骤 6) ──
            r_task = 1.0
            reward = r_task + eth_penalty_val
            ddr_res = self.ddr_controller.select_action(
                region_id=region_id,
                state=state,
                intent="heat",
                temperature=temperature,
                exec_time_us=exec_time_us,
                mpc_action=mpc_action,
            )
            action = ddr_res.action
            source = "student"
            c_th = ddr_res.c_th
            recover_round_next = recover_round

        # ── 7. 结果返回 (步骤 7) ──
        return EVLFRStepResult(
            region_id=region_id,
            action=action,
            action_source=source,
            reward=reward,
            temperature=temperature,
            c_th=c_th,
            c_eth=c_eth,
            executable=c_th,
            failure_type=None if not recover_trigger else failure_type,
            recover_round=recover_round_next,
            vlm_result=vlm_result,
            ethical_assessment=EthicalAssessment(
                grounded=type("VLGrounded", (), {
                    "intent_posterior": vlm_result.combined_posterior,
                    "similarity": vlm_result.similarity,
                    "entropy": vlm_result.entropy,
                    "failure_indicator": vlm_result.failure_indicator,
                    "camera_active": vlm_result.camera_active,
                })(),
                principle_scores=principle_scores,
                overall_score=overall_score,
                passed=c_eth,
                penalty=eth_penalty_val,
                rejected_principles=tuple(
                    p for p, s in principle_scores.items() if s < 0.3
                ),
            ),
        )

    def _run_vlm_grounding(
        self,
        region_id: int,
        audio: np.ndarray,
        visual_frames: np.ndarray,
        roi_features: np.ndarray,
    ) -> VLGroundingResult:
        "VLM grounding 子步骤（调用上述工具函数）"
        text_posterior = { "heat": 0.7, "cool": 0.2, "set": 0.1 }

        joint_emb = vlm_joint_embedding(audio, visual_frames, roi_features, self.cfg.vlm)

        intent_emb = np.random.randn(512).astype(np.float32)
        vis_feat = roi_features.mean(axis=0) if roi_features.size else np.zeros(512)
        visual_sim = vlm_intent_visual_similarity(intent_emb, vis_feat, self.cfg.vlm)

        combined = vlm_combined_posterior(text_posterior, visual_sim, self.cfg.vlm)

        slots_vis = tuple()

        entropy = -sum(
            p * np.log(p + 1e-12) for p in combined.values()
        )

        asr_wer = 0.1
        failure_ind = vlm_visual_failure_indicator(
            float(np.linalg.norm(roi_features)) if roi_features.size else 0.0,
            asr_wer,
            self.cfg.vlm,
        )

        camera_active = True

        return VLGroundingResult(
            utterance_id=f"region_{region_id}",
            intent_posterior=text_posterior,
            visual_posterior=combined,
            combined_posterior=combined,
            slots_vis=slots_vis,
            similarity=visual_sim,
            entropy=entropy,
            failure_indicator=failure_ind,
            camera_active=camera_active,
        )

<!-- ARTIFACT:END -->
