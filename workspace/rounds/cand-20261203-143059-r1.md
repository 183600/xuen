<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B7（灵感循环 · 指标体系 / 智能体 / 模型量化）

**本轮随机灵感词**：指标体系、智能体、模型量化

**消歧说明**：本轮在线检索确认用户所指即「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1 挑战赛，32 真机桌面任务），无歧义对象。

**本轮定位与继承关系**：承接 UB-B6（OV-LoRA-VLA：开放词表物体泛化 / 接触代理多模态融合 / LoRA 数据飞轮），按“不推倒重来”原则顺延编号为 UB-B7（用户提示标注“灵感循环第 1 轮”，与状态文件既有轮次计数不一致；以状态文件研究线为准顺延编号，保留全部既有资产、编号体系与承诺）。开启「MESA（Metric-Emulated Score Agent，指标孪生驱动的步骤分智能体）」子线（命题 P-B701 起、风险 R-B701 起、事实 F-B701 起、实验 e-B70 系列）。三个灵感词的转译（转译依据为本轮在线核实事实 F-B701..F-B716，检索日期 2026-12-03）：

- **指标体系**→官方榜单按“平均成功率+步骤分”综合排序，且每任务 info.json 公开 30/30/40、50/50、20×5 等得分点与五类泛化字段（F-B714）；但 UniBot 榜单/运行记录仍 Coming Soon（F-B705），头部成绩不可见。正确转译是**官方指标数字孪生（OMDT）**：离线复刻“每任务成功率 + 步骤分 + 宏平均 + 并列排序 + 延迟/动作可信度”五层指标，用 info.json 得分点构建**步骤完成验证器**，把官方评分从“最后一次真机测试才知道”变成“每次离线回归都可估计”；指标同时驱动数据课程、失败归因与提交门禁。注意：本轮核实到最接近的公开真机通才榜 RoboChallenge Table30-V2 榜首为 43.33%（LoopWAM），并非“榜首<30%”；“<30%”只对长尾名次成立，不能作为事实前提（F-B705）。
- **智能体**→评测是“调用 get_action + 动作 chunk 执行”的闭环（F-B703；具体调用节奏 Q-B703），官方 WLA 是 6B 单骨干、无外部规划器（F-B707/F-B708）；正确转译是**部署时 Score-Agent**：单骨干 VLA 提议动作 chunk，轻量验证器（步骤验证器 + contact token + κ）在 chunk 边界监测风险，按“期望步骤分增益 − 延迟成本”选择恢复原语（继续/重试/换抓/调用 R-MPC/跳过/终止）；测试时联想记忆（TAM）从官方演示与自身 rollout 检索最近片段，作为条件 token 或残差先验；全部确定性、无在线权重更新、无外部 LLM 调用。另设**离线 Auto-Eval Agent**（IP-B705）自动跑指标孪生实验，属于研究侧加速器，不进提交链。
- **模型量化**→官方底座 UnifoLM-WLA-1.0-Base 实为 **6B**（12.46GB BF16，F-B707；上轮 3B 假设需修正），config 显示 VLM + DiT-L（16 层、4 步 flow、action_dim 54、horizon 30，F-B707）；官方微调冻结 VLM、只训 action expert/状态投影，单卡 24GB（F-B708）。正确转译是**动作敏感流步升精度量化（ASQ-FRMP）**：VLM 骨干 W4A8/W4A4 激进量化，DiT action expert 按 flow 步升精度（2/4→4/8 bit），动作输出头（尤其双臂/夹爪槽位）保持 fp16；用自身 rollout 做 on-policy 校准（LoopQ 式），再用官方 LoRA 路径做 QLoRA 恢复；目标是在成功率 ≤1–2pt 损失内把 6B 压到单卡多端口可服务。

**本轮核实到的赛事/资产事实（检索日期 2026-12-03，详见产物区 §1）**：
- 任务侧：32 任务 TASKS 数组 + 31/32 info.json 已抓取（`syring_water` 资源缺失/567）；得分点与泛化字段完整（F-B714）。
- 榜单侧：UniBot 排行榜与运行记录仍 “Coming Soon”；`leaderboard_data.json`/`runs_data.json` 无数据（567/404）；用户“榜首<30%”无法在 UniBot 核实；RoboChallenge Table30-V2 榜首 43.33%，仅长尾 <30%（F-B705）。LoopWAM 论文给出“3 轮部署→成功率 23.67%→43.33%、RoboChallenge Score 36.10→56.80（非 UniBot 步骤分）”的闭环改进实证（F-B706），是本轮最重要的外部参照。
- 底座侧：WLA-1.0-Base 6B、Apache-2.0、非 gated、12.46GB BF16；config：action_dim 54、horizon 30、DiT-L 16 层、4 flow steps；官方微调冻结 VLM、24GB 单卡；官方 LoRA 代码已开源（F-B707/F-B708）。
- 接口侧：WLA 官方 server 与挑战 API 高度同构但**不是零适配**：图像 3 路 vs 挑战 4 路、RGB vs BGR、EE rpy[6] vs xyz+rot6d[9]、lower_body[15] 拆分、缺失 base_rot/fig6d 需 mask、action 键名不同、`meta.token` 需补；官方 `action.pivot`[7] 为 vx,vy,vw,yaw,pitch,roll,height，挑战 `action.pivot`[7] 预期同义但待 Q-B702 确认；官方 `action.left/right_ee_rpy`[6] 与挑战 EE 绝对位姿[6] 预期同义，rpy 顺序/offset 待 Q-B704 确认（F-B703/F-B704/F-B709/F-B710）。
- 官方 server 默认 `image_size=[320,448]`、单帧（取最后一帧）、chunk T=30；挑战 `image_resize`/`obs_delta_indices` 应对齐单帧+320×448，而非上轮示例的 4 帧堆叠（F-B709）。
- 部署缺口：官方 issue #16 确认 EE offset 0.105m（Dex1/BrainCo）/0.1611m（Inspire）、base=pelvis；issue #17 确认无官方闭环仿真；issue #19/#20 反映臂关节省略与部署链路缺口；官方 `unifolm_wla_action_adapter.py` 的 Dex1 `_ACTIVE_SLOT_SPECS` 与 `active_rot6d_to_wbc50` 存在 `left_fig6d`/`base` 字段不一致（需自行修复/验证）（F-B711/F-B712）。
- 资产侧：WMA-0 现为 Apache-2.0（HF API）但仍 gated（上轮 CC BY-NC-SA 记录需修正）；VLA-0 仍 401/不可用；可用底座为 WLA-1.0/ER-1/ER-Flow（F-B713）。
- 规则手册仍为飞书 JS 文档，评分细则/测试次数无法核实；40ms 并非官方 README 明示，§6 只要求“平滑稳定”并记录延迟/动作统计，40ms 应标注为设计假设（F-B715）。

**直觉与动机**：

1. **指标是本届最被低估的“免费监督信号”**。官方把 32 任务的得分点、泛化字段、难度全部公开，却把榜单藏到 Coming Soon；大多数队伍只能“训完→约真机→看结果”。LoopWAM 的实证说明，真机 rollout 的闭环改进能把成功率从 23.67% 提到 43.33%——关键不是更多专家数据，而是**每次 rollout 的质量标注与失败归因**。如果我们用 info.json 构建步骤验证器与指标孪生，就能在离线阶段估计每个 checkpoint 的 32 任务成功率/步骤分，把真机测试从“探索”变成“确认”，并把每次测试的 rollout 变成高质量训练信号。
2. **智能体的价值不在“多一个 LLM”，而在“在正确的时间花正确的算力”**。6B WLA 的 chunk 推理不应假设 40ms 级；官方 server 默认 30 步 chunk、单帧、320×448，真正的问题是 chunk 边界停顿与多端口吞吐。Score-Agent 在 chunk 边界做验证/恢复，TAM 用检索提供动作先验，ASQ 在关键接触步升精度——三者共同把“算力”花在步骤分最高的地方。
3. **量化不是“压到 4bit 就完事”，而是“保护动作专家、量化语义骨干”**。官方微调只训 DiT action expert/状态投影，VLM 冻结；这意味着 VLM 可以激进量化，DiT 必须保守。4 步 flow 让“升精度”有明确落点：前 1–2 步粗粒度低精度，后 2 步接触关键高精度；输出头 fp16。再叠加 on-policy 校准与 QLoRA 恢复，才能在 6B 规模上做到 ≤1–2pt 损失。
4. **三者耦合点**：OMDT 的步骤验证器给 Score-Agent 提供风险信号；Score-Agent 的 TAM 检索键复用 OV-Obj 的属性向量与 B503 的 TaskSpec；ASQ 的精度调度由 OMDT 的步骤分权重驱动；B602 contact token 同时是验证器证据、恢复触发器与 R-MPC f_proxy；B603 LoRA 飞轮扩展为“质量加权 rollout 学习 + 量化校准 + QLoRA 恢复”。

**关键洞见**：
- **A-B701（指标体系→步骤验证器+指标孪生，而非只看最终成功率）**：官方得分点结构（30/30/40、50/50、20×5）是天然的稠密监督；用几何谓词+轻量学习验证器复刻，可把离线评估与真机步骤分对齐，驱动数据课程与提交门禁。
- **A-B702（智能体→指标感知的恢复与算力分配，而非外部 LLM 规划）**：在 chunk 边界做 verify-recover，按“期望步骤分增益/延迟成本”选择恢复原语；TAM 检索提供动作先验；全部单骨干、确定性、无在线更新。
- **A-B703（量化→动作专家保护 + 流步升精度，而非全模型统一 4bit）**：VLM W4A8/W4A4，DiT 2/4→4/8bit 随 flow 步上升，输出头 fp16；on-policy 校准 + QLoRA 恢复；6B 单卡多端口。
- **A-B704（接口适配是“第 0 个创新点”）**：官方 server 与挑战 API 的图像路数/色彩空间/EE 表示/状态键/动作键/token 全部有差异；一个经过回放验证的 adapter 比任何算法都先决定“能不能得分”。
- **A-B705（合规底线延续）**：无外部数据、无在线训练、无 per-task 专家、无外部 LLM 测试时调用；量化/检索/验证全部离线或纯观测计算；单权重单策略。
- **A-B706（质量加权 rollout 学习，修正 B603 的“失败过采样”）**：LoopWAM 的实证支持“全质量谱 rollout + 质量加权监督”优于仅用专家数据/简单过滤失败；B603 飞轮应改为：失败/次优 rollout 用于训练验证器/世界模型与困难样本挖掘，动作模仿只取高质量段，避免把失败动作学进策略。

**本轮最大风险**：**步骤验证器的离线-真机偏差**——info.json 得分点是给人/评测器的语义谓词（“插入到位”“锁打开”“毛巾叠好”），纯几何复刻可能高估或低估；若验证器与官方步骤分相关性低，OMDT 会误导数据课程与 Score-Agent。缓解：①每个得分点至少一个几何代理 + 一个学习验证器，二者一致性低于阈值时降级为“仅成功率”；②用官方数据集末端状态与人工抽检 32×5 episode 校准；③Score-Agent 的恢复触发阈值保守（高精度、低召回），宁可少触发；④首轮真机结果回收后做 B307 归因，校准验证器。

**子轮预告与灵感词预案**：本轮预埋三个承接方向：①若出现“数据/仿真/世界模型”类词，激活 WMA-0 离线合成数据（IP-B605，许可证已修正为 Apache-2.0，但仍 gated）；②若出现“记忆/检索/适应”类词，深化 TAM 与测试时适应；③若出现“部署/系统/实时”类词，深化异步 chunk 预取与多端口调度。

**结尾一句话**：本轮最值得押注的创新点是“**官方指标数字孪生 + 步骤分智能体（MESA，IP-B701/IP-B702）**”——用 info.json 的 32 任务得分点构建离线步骤验证器与指标孪生，把每次真机测试变成可归因的确认实验；Score-Agent 在 chunk 边界按期望步骤分增益做验证/恢复，TAM 用检索提供动作先验，ASQ-FRMP 把 6B WLA 的 VLM 激进量化、action expert 流步升精度——三者共同把长程失败拆成可检测、可恢复、可负担的步骤级问题，且全部单骨干、零在线训练、全链路可回退。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · MESA（官方指标数字孪生 / 步骤分智能体 / 动作敏感流步升精度量化 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 OV-LoRA-VLA（UB-B6）线上推进，开启「MESA」子线；整体覆盖上轮产物，继承全部骨架资产。主清单每点含动机、与现有方案差异、技术可行性、所需资源、落地步骤与风险；状态列标注本轮动作（新增/深化/保留/修剪/搁置）。

### 0.1 本轮新增核心点

**IP-B701 官方指标数字孪生（OMDT）与步骤完成验证器（指标体系主投注；升级 B404/B503/B306/B307）**
- 动机：UniBot 榜单/运行记录仍 Coming Soon（F-B705），真机测试按次预约；但 32 任务 info.json 已公开得分点（30/30/40、50/50、20×5）与五类泛化字段（F-B714）。若没有离线指标，每次测试只能看最终成功率，无法归因、无法排序 checkpoint、无法把 rollout 变成训练信号。LoopWAM 的实证（F-B706：3 轮部署把成功率 23.67%→43.33%、RoboChallenge Score 36.10→56.80（非 UniBot 步骤分））说明“质量标注 + 失败归因”比“更多专家数据”更能提升通才模型。
- 与现有方案差异：不是“训练日志面板”，而是**五层指标数字孪生**：①每任务成功率 ŝ_i；②每任务步骤分 p̂_i=Σ_k w_ik φ̂_ik；③32 任务宏平均 Ŝ/P̂；④官方未知排序键下的 Pareto 前沿（S 优先、P 并列）；⑤§6 可信度 C=[P50,P95,P99,jitter,anomaly_rate]。步骤验证器把 info.json 的语义得分点转成可计算的几何/学习谓词，让“步骤分”在离线阶段可估计。
- 技术可行性：高。31/32 info.json 已抓取（F-B712）；每个得分点可定义 1 个几何代理（物体位移/夹爪闭合/插入深度/堆叠高度/折叠角） + 1 个轻量学习验证器（VLM 特征 + 本体 + contact token 上的多任务头，~100 个谓词共享骨干）。官方 32k episodes 可自动生成阶段标签；160 episodes（32×5）人工抽检校准。无外部数据。
- 所需资源：3–5 天工程；验证器训练单卡 1 天；CPU 回放/评估 1–2 天；人工抽检 1 天。
- 落地步骤：①解析 info.json → TaskSpec v2（得分点/权重/泛化变体/语言模板）；②为每个得分点写几何谓词 φ^geo；③用官方演示的阶段/末端状态自动标注 φ^geo，训练多任务验证器 φ̂；④校准 φ̂ 与 φ^geo 的一致性，低一致项降级为“仅成功率”；⑤构建 OMDT：回放/教师强制/可选世界模型 rollout → Ŝ/P̂/C；⑥接入 B404（预算）、B503（红队）、B307（归因）、B603（质量加权）；⑦e-B70/e-B71。
- 风险：验证器离线-真机偏差（R-B701，本轮最大风险）；得分点语义不可几何化；官方排序键未知（Q-B701）；过拟合 32 任务。缓解见 §3.6。

**IP-B702 部署时 Score-Agent（智能体主投注；统一 B404/B406/B501/B602/B306）**
- 动机：长程任务失败集中在“子任务切换/接触失败/物体滑落”，而官方评测是逐步调用 get_action、按 chunk 执行（F-B703）；纯 VLA 没有“我做到哪一步、要不要重试”的显式状态。LoopWAM 的 subtask switching 与 failure recovery 是公开通才榜第一的关键工程（F-B706）。
- 与现有方案差异：不做外部 LLM 规划器、不做每步 best-of-N；做**单骨干、确定性、指标感知的 verify-recover**：在每个 chunk 边界，用步骤验证器 φ̂、contact token z_c、κ 计算风险 r_t；按“期望步骤分增益 − 延迟成本 − 风险惩罚”从恢复原语集 A_rec={continue, re-approach, re-grasp, R-MPC, skip, abort, home} 选动作；用迟滞/冷却/每子任务最多 2 次重试防振荡。恢复原语全部复用 B403/B501/B406，不引入新模型。
- 技术可行性：高。验证器与 contact token 已在 IP-B701/B602；恢复原语已有；决策是规则+小型价值头，<1ms；无在线权重更新。
- 所需资源：3–5 天（风险模型 1 天、恢复策略 1 天、TAM 2 天、集成/回放 1 天）。
- 落地步骤：①在 OMDT 回放中标注“失败前兆→有效恢复”对；②训练风险/价值头（输入 φ̂,z_c,κ,phase；输出 r_t 与 A_rec 的期望增益）；③接入 chunk 边界状态机；④加入 TAM（IP-B706）；⑤e-B72/e-B73。
- 风险：误触发/振荡（R-B702）；恢复动作本身失败；TAM 分布偏移（R-B703）；恢复增加延迟。缓解：高精度低召回阈值、最多 2 次重试、恢复后用验证器确认、失败则回退 continue/skip。

**IP-B703 动作敏感流步升精度量化（ASQ-FRMP；模型量化主投注；升级 B502/B603）**
- 动机：官方底座 WLA-1.0 是 **6B**（12.46GB BF16，F-B707），不是上轮假设的 3B；官方微调冻结 VLM、只训 DiT action expert 与状态投影（F-B708）。6B 在单卡多端口部署时需要量化/共享后端；量化是吞吐与显存的关键杠杆，但动作专家对精度敏感，统一 4bit 会伤接触精度。
- 与现有方案差异：不做“全模型统一 4bit”；做**动作敏感 + 流步升精度**：VLM 骨干 W4A8/W4A4 激进量化；DiT action expert 按 flow 步升精度（前 1–2 步 2/4bit，后 2 步 4/8bit）；动作输出头（双臂 EE/夹爪槽位）与 robot-state projector 保持 fp16；pivot 可 8bit。叠加 on-policy 校准（LoopQ 式）与官方 LoRA 路径的 QLoRA 恢复。
- 技术可行性：高。官方 LoRA 代码已开源（`mmdit_lora_frozen_vlm.yaml`、`run_lora_finetune_mmdit_frozen_vlm.sh`，VLM 冻结、action head LoRA、24GB 单卡，F-B708）；GPTQ/AWQ/SmoothQuant 工具成熟；4 步 flow 让“升精度”只有 4 个落点，调度简单。
- 所需资源：量化敏感性扫描 1–2 天；校准 0.5 天；QLoRA 恢复 1–2 天/轮；评估 1 天；单卡 24–48GB。
- 落地步骤：①在官方数据上做逐层/逐 flow 步敏感性（动作 MSE、验证器分数）；②分配 q(l,s)：VLM W4A8、DiT 2/4→4/8、输出头 fp16；③静态校准 + 自身 rollout on-policy 校准；④QLoRA 恢复 action expert；⑤合并 LoRA→再量化→回归门禁；⑥e-B74/e-B75。
- 风险：动作漂移（R-B704）；on-policy 校准偏移（R-B705）；QLoRA 遗忘（R-B706）；2bit 过于激进。缓解：先 W8A8/W4A8 保底，FRMP 逐步放开；≤1pt 目标、≤2pt 可接受、否则回滚；输出头 fp16；每轮用 OMDT 回归。

**IP-B704 WLA 原生动作/观测适配器（接口工程底座；第 0 个必过点；升级 B201/B402/B405）**
- 动机：官方 `action_server_wbc_msgpack_unitree.py` 与挑战 API 高度同构，但**不是零适配**（F-B709/F-B710）：图像 3 路 vs 挑战 4 路；官方按 BGR 解码再转 RGB，挑战直接给 RGB；官方状态要 `left_ee_6d`[9]（xyz+rot6d），挑战给 `left_ee_pose_gripper_base`[6]（xyz+rpy）；官方动作输出 `left_ee_rpy`[6]/`right_ee_rpy`[6]/`pivot`[7]，挑战要 `left_ee_pose_gripper_base`[6]/`right_ee_pose_gripper_base`[6]/`pivot`[7]；挑战还要 `meta.token`。任一映射错误（尤其 RGB/BGR、rpy 顺序、pivot 语义、token）都会直接零分或颜色任务失败。
- 与现有方案差异：不是“粘合代码”，而是**带回放验证的 adapter + 单元测试 + 失败清单**：图像映射/色彩空间/尺寸/单帧；状态映射/缺失键 mask；动作映射/键名/token；控制空间/ chunk；多端口状态隔离。
- 机制（具体）：
  - 图像：挑战 `cam_left_high`→官方 `head_left`；`cam_left_wrist`/`cam_right_wrist` 直映；`cam_right_high` 不送 VLA，留给 OV-Obj/步骤验证器做深度/侧视。挑战 RGB→先转 BGR（`img[..., ::-1]`）再交给官方 server（其内部 BGR→RGB），或直接 patch `_decode_one_image` 跳过转换。尺寸统一 `image_resize={...:[320,448]}`（官方 server 默认 [320,448]）；`obs_delta_indices` 全部 `[0]`（官方 server 取最后一帧；按单帧接口对齐）。
  - 状态：`left_ee_pose_gripper_base`[6] 用 `pose_to_xyz_rot6d_from_format(..., "xyz_rpy")` 转 `left_ee_6d`[9]；右臂同理；`left/right_gripper`[1] 直映；`lower_body`[15] 按 `left_leg(6)+right_leg(6)+waist(3)` 拆分（官方 server 同序）；缺失的 `base_rot`/`fig6d`/`torso`/`height` 置 0 且 mask=0（官方 server 本身也只填 EE/gripper/lower_body）；`left_arm/right_arm`[7] 不送 WLA，留给 B402 FK-视觉一致性校验。
  - 动作：官方 `left_ee_rpy`[1,T,6]→挑战 `action.left_ee_pose_gripper_base`[T,6]（squeeze batch）；右臂同理；`left/right_gripper`[1,T,1]→[T,1]；`action.pivot`[1,T,7]→[T,7]（官方 pivot 已是 vx,vy,vw,yaw,pitch,roll,height，与挑战“lower-body/pivot target”高度一致，Q-B702 待确认）；忽略 `lower_body`[15]/`base_command`[4]（挑战不接受）；每个返回 dict 加 `meta.token`。
  - 控制/时序：`control_space="ee"`（与 WLA 原生相对 EE→官方绝对 EE 链一致；不要用 joint，避免额外 IK 误差）；`action_chunk_size=30`（WLA 原生 horizon 30；同时测 8/15/30）；`image_resize` 320×448；`obs_delta_indices` 单帧。
  - 多端口：WLA 无状态，可共享后端；TAM/Score-Agent 状态按端口/episode 隔离；每端口 `reset()` 清空。
  - 延迟：官方 server 单次推理返回 T=30 chunk；官方数据 30fps；若控制 30Hz，chunk≈1s（Q-B703 待确认）。设计目标是“chunk 推理 < chunk 时长 − 安全余量”，并用**异步 chunk 预取**（当前 chunk 执行时用当前 obs 预计算下一 chunk，缓存；下次调用若 obs 一致则直接返回，再后台刷新）隐藏延迟；预取为 option，需 e-B77 验证动作连续性。
- 技术可行性：高。官方 server/adapter 代码可复用；官方数据集可做回放；2–3 天工程 + 1 天测试。
- 落地步骤：①写 `ChallengePolicyAdapter`（图像/状态/动作/token）；②用官方 `eval_local_episode_wbc_msgpack_server_only.py` 做离线回放，比较预测 vs GT 的 EE 位置/姿态；③用 `example_env.py`/本地 client 做接口单元测试（形状/dtype/token/端口）；④e-B76。
- 风险：RGB/BGR 搞反（颜色任务全错）；rpy 顺序/rot6d 约定错；pivot 语义错；`lower_body` 顺序错；token 漏加；官方 adapter 的 `left_fig6d`/`base` 字段不一致（F-B709）导致 Dex1 路径异常。缓解：逐项单测 + 官方数据回放 + 首轮真机只跑 adapter+base 保底。

**IP-B705 离线 Auto-Eval Agent（研究侧智能体；期权，默认开启；升级 B307/B503）**
- 动机：官方测试按次预约、每次 32 任务×5 变体，信息量极大但次数有限；需要把“测试→归因→下一版”的循环自动化，最大化每次测试的信息量。
- 与现有方案差异：不是测试时 LLM 规划器，而是**离线实验编排器**：解析 info.json → 生成扰动套件（换色/换材质/缺件/遮挡/位置）→ 跑 OMDT 回放/世界模型 → 归因失败步骤 → 提出数据配比/超参/代码补丁 → 人工审核后进入下一轮。LLM 只做“实验建议”，不直接部署。
- 技术可行性：高。全部离线；不碰提交链；可用现有 Python/实验跟踪/LLM API；3–5 天。
- 风险：LLM 幻觉/错误建议；必须人工门禁；实验噪声导致过拟合。缓解：所有建议先在 OMDT 回归门禁验证；保留实验日志与回滚。

**IP-B706 检索增强/初始化 flow 的测试时记忆（TAM；期权，默认开启；与 IP-B702 联动）**
- 动机：官方 32k 演示 + 自身 rollout 是免费的动作先验；4 步 flow 可以用检索到的相似动作初始化/条件化，减少 flow 步数、提升未见变体下的动作合理性。
- 与现有方案差异：不是简单的“检索后拼接”，而是**按任务/物体属性/阶段检索**，默认作为 cross-attention 条件 token（TAM-C，安全），可选初始化 flow 噪声（TAM-F，激进）；检索键复用 OV-Obj 属性向量 + B503 phase + VLM 视觉 token；失败恢复记忆（failure→recovery）单独建库。
- 技术可行性：高。FAISS/余弦检索 <5ms；记忆 1–2 条/任务/阶段/变体 ≈1–2k 条（~8–16MB）；保留更多 rollout 可到 ~10k 条/40MB；无权重更新。
- 风险：检索错配（R-B703）；TAM-F 造成模式坍塌/动作不连续；记忆过时。缓解：相似度门控、TAM-C 默认、TAM-F 仅离线验证通过后启用、每轮用新 rollout 更新记忆。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B601 | 开放词表实例-属性双通道物体泛化栈（OV-Obj） | **深化** | 属性向量成为 TAM 检索键与步骤验证器特征；absent 分支成为 Score-Agent 的 skip/scan 恢复原语；补丁特征/两级匹配保留 |
| IP-B602 | 接触代理多模态令牌（Contact-Token） | **深化** | z_c 同时作为步骤验证器证据、Score-Agent 恢复触发器、B501 f_proxy；三重确认监督保留 |
| IP-B603 | LoRA 数据飞轮与合并部署栈 | **深化/修正** | 6B 底座；改为“质量加权 rollout 学习”（失败用于验证器/世界模型，动作模仿只取高质量段，A-B706）；加入 ASQ 校准与 QLoRA 恢复；官方 LoRA 路径 |
| IP-B604 | 观测条件化 LoRA-MoE 路由 | 保留期权 | 合规歧义未决（Q-B601）；默认关闭，不进提交链 |
| IP-B605 | 官方 WMA-0 世界模型离线合成数据 | 保留期权/修正 | 许可证改为 Apache-2.0（仍 gated，F-B713）；算力/质量风险仍在；本轮不激活 |
| IP-B606 | 观测条件化特征缓存 | 保留 | 与 TAM 记忆互补；跨任务切换清缓存 |
| IP-B607 | 合成数据质量审计与权重重采样 | 保留期权 | 若 WMA-0 激活则复用；本轮不投入 |
| IP-B404 | 步骤分感知的任务级排序与预算分配 | **深化为 OMDT/Score-Agent** | E_r 先验直接用 info.json 官方分值；新增步骤验证器与恢复预算 |
| IP-B306 | κ 可信度门控 | **深化** | 加入验证器置信度 κ_ver 与延迟可信度；六信号→七信号（可选） |
| IP-B501 | 接触段退化 MPC 微规划器 | 保留/升级 | f_proxy 换源 contact token；成为 Score-Agent 的 R-MPC 恢复原语 |
| IP-B502 | 三层轻量化可回退部署栈 | **深化为 ASQ-FRMP** | 量化链插入 flow-rising 调度与 on-policy 校准；QLoRA 恢复走同一回归门禁 |
| IP-B503 | LLM 离线规格工厂 | **深化** | TaskSpec Schema 新增 scoring_points/generalization_variants/step_predicates；红队套件由 info.json 自动生成 |
| IP-B304 | 官方同源扩展数据共训（全局主投注） | 保留 | 质量加权课程；D_ext 增量来自官方数据重组/变体 |
| IP-B401 | 干扰后实例级重定位套件 | 保留 | 注册表 v2 与 OV-Obj 不变；TAM 复用属性向量 |
| IP-B402 | 头-腕-本体一致性在线外参自校准 | 保留 | 用挑战 `left_arm/right_arm` 与 EE 位姿做 FK 校验（WLA 不吃的键） |
| IP-B403 | 接触段几何微规划库 / R-MPC 底座 | 保留 | 作为 Score-Agent 恢复原语库 |
| IP-B405 | 合规-安全双审查层 | 保留/扩红队 | 新增“接口适配/量化/token/动作异常”红队用例 |
| IP-B406 | 体验-感知的协同恢复层 | **深化** | 与 Score-Agent 合并；缺件/滑落/卡死三类恢复 |
| IP-B101/B204/B203 | 三大主投注头 | 保留/冻结蒸馏 | depth token 可给 OMDT/验证器提供几何；路标条件化与 TaskSpec 对齐 |
| IP-B106/B107/B105/B202/B301/B302/B303/B307 | 骨架模块 | 保留 | B303 登记量化/LoRA 版本；B307 归因喂 OMDT/TAM/质量加权 |

**specialist 期权**：维持登记不投入；**LoRA-MoE 期权**（IP-B604）与 **WMA-0 合成数据期权**（IP-B605）同状态。

### 0.3 本轮修剪（明确不做）

- **测试时外部 LLM 规划器/对话智能体**：延迟、合规、非确定性；智能体只做确定性 verify-recover。
- **每步 best-of-N / 大候选集**：延迟不可控；只在 chunk 边界、关键接触阶段做 N≤3 的小候选，且需 e-B72 验证。
- **全模型统一 W2A4/W4A4**：先 W8A8/W4A8 保底，FRMP 逐步放开；2bit 只做 VLM/早期 flow 的实验项。
- **per-task 量化 / per-task 适配器 / task-ID 路由**：违反“单权重单策略”；统一模型 + 观测条件化。
- **官方测试期间在线量化校准/在线权重更新**：只回收 obs/rollout，离线校准，下一轮提交。
- **WMA-0 测试时世界模型 rollout**：算力/延迟/许可证（gated）三重顾虑；仅离线 OMDT/合成数据期权。
- **大规模多模态预训练 / 自训视觉编码器 from scratch**：维持修剪。
- **超大 World-as-Prompt 类生成器**：太重，与 6B 单卡多端口目标冲突。
- **新类别零样本操作 / 外部 3D 资产**：官方变体是同类内属性题，维持 B601 路线。
- **力觉/触觉硬件加装**：平台固定，维持修剪。
- **4 帧图像堆叠**：官方 WLA server 只取最后一帧；堆叠浪费带宽，若训练为单帧还可能 OOD。
- **把 40ms 当官方硬红线**：官方 README §6 未明示 40ms；改为“chunk 节奏 + P99 稳定 + 无异常”设计目标，具体阈值 Q-B703 待澄清。

## 1. 赛事事实核查表（检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B701 | UniBot 官网 challenges.html 内嵌 32 任务 TASKS 数组；31/32 `tasks_v2/<slug>/info.json` 可抓取，`syring_water` 资源缺失/567；每任务含难度、得分点（30/30/40、50/50、20×5 等）、generalization 字段 | unibot.unitree.com/challenges.html + tasks_v2/*/info.json | 新增/修正 |
| F-B702 | UniBot 排行榜与运行记录仍 “Coming Soon”；`leaderboard_data.json`/`runs_data.json` 无数据（567/404）；无法在线核实 UniBot 头部成绩 | unibot.unitree.com/leaderboard.html, /runs.html, 数据端点 | 变更（重要） |
| F-B703 | 挑战提交接口：4 路 RGB（cam_left/right_high、cam_left/right_wrist，480×640）+ 关节/EE/gripper/lower_body 状态 + language；EE 动作 `[6]`（xyz+rpy，base 系）；joint/ee 互斥；`action.pivot`[7]；`meta.token` 每步校验；§6 记录每步延迟/波动/动作统计 | github.com/unitreerobotics/unibot_submission README | 继承/复核 |
| F-B704 | 官方 WLA server 只送 3 路图（cam_left_high + 双腕），按 BGR 解码后转 RGB；默认 `image_size=[320,448]`；取最后一帧；动作输出 `left_ee_rpy`[6]/`right_ee_rpy`[6]/gripper/pivot[7]（vx,vy,vw,yaw,pitch,roll,height）/lower_body[15]/base_command[4]；状态只填 EE/gripper/lower_body，其余 mask=0 | github.com/unitreerobotics/unifolm-wla `model_server/action_server_wbc_msgpack_unitree.py` | 新增 |
| F-B705 | 最接近的公开真机通才榜 RoboChallenge Table30-V2：LoopWAM 43.33%/56.80 第一，VLA-DM0.5 40.67%，前四名均 ≥30%（ambase/my16 约 31–33%/30.67%）；仅第 5 名及以后 <30%。因此“榜首<30%”不成立于该榜；UniBot 本身无数据 | robochallenge.ai/benchmark_detail/table30_v2, /leaderboard | 新增/纠错 |
| F-B706 | LoopWAM（arXiv:2610.18873，2026-10-13）：3 轮部署-训练把 Table30-V2 成功率 23.67%→43.33%（+19.7pt），RoboChallenge Score 36.10→56.80（非 UniBot 步骤分）；质量加权监督、subtask switching、failure recovery 是关键 | arxiv.org/abs/2610.18873 | 新增 |
| F-B707 | UnifoLM-WLA-1.0-Base：Apache-2.0、非 gated、safetensors 12.46GB（BF16≈6B）；config：action_dim 54、action_horizon 30、DiT-L 16 层/32 头、`num_inference_timesteps=4`；上轮“3B”需修正为 6B | huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base（API+config.yaml） | 新增/修正 |
| F-B708 | 官方微调：冻结 VLM（`trainer.freeze_modules: qwen_vl_interface`），只训 action expert（DiT）与 robot-state projector，默认单卡 24GB；官方 LoRA 路径 `mmdit_lora_frozen_vlm.yaml` / `run_lora_finetune_mmdit_frozen_vlm.sh`（VLM 冻结、action head LoRA） | github.com/unitreerobotics/unifolm-wla docs/train_action_expert_en.md | 新增 |
| F-B709 | 官方 `unifolm_wla_action_adapter.py` 的 Dex1 `_ACTIVE_SLOT_SPECS` 不含 `left_fig6d`/`right_fig6d`/`base`，但 `active_rot6d_to_wbc50` 引用 `layout["left_fig6d"]`/`layout["base"]`；Dex1 路径存在字段不一致，需自行修复/验证 | 同上 `model_server/unifolm_wla_action_adapter.py` | 新增 |
| F-B710 | 官方 WLA 原生动作：54 维统一动作；EE/base 用相对当前状态的 SE(3)（xyz+rotvec），gripper/waist/torso/base velocity/height/legs 保留源语义；chunk 30、target_fps=30（数据帧率；控制频率待 Q-B703）；EE 绝对位姿在 base 系（x 前、y 左、z 上） | 同上 docs/robot_action_state_processing_en.md | 新增 |
| F-B711 | EE 约定：Dex1/BrainCo 的 `gripper_base` 相对 `wrist_yaw_link` 偏移 0.105m，Inspire 0.1611m；base 系 = pelvis；官方 issue #16 回复确认 | github.com/unitreerobotics/unifolm-wla/issues/16 | 新增 |
| F-B712 | 官方无闭环仿真：issue #17 询问是否有 Isaac Lab/仿真评测，官方未给出；当前只有离线动作预测评估（对比 GT 动作） | github.com/unitreerobotics/unifolm-wla/issues/17 | 新增 |
| F-B713 | WMA-0 现为 Apache-2.0（HF API）但仍 gated（auto）；VLA-0 仍 401/不可用；可用底座为 WLA-1.0/ER-1/ER-Flow；上轮 WMA-0“CC BY-NC-SA”记录需修正 | huggingface.co/api/models/unitreerobotics/{UnifoLM-WMA-0-Base,UnifoLM-VLA-0,UnifoLM-ER-1,UnifoLM-ER-Flow} | 变更（重要） |
| F-B714 | 32 任务得分点/泛化字段代表核实：T10 插插头 30+30+40（缺其他颜色插排）；T12 开锁 30+30+40（缺绿锁）；T26 插网线 30+30+40（不同网线/端口）；T14 倒药 50+50（缺不同颜色药盒）；T16 叠毛巾 20×5；T27 碗具堆叠 30+30+40（除塑料类型）；T19 拉拉链 50+50 | unibot.unitree.com/tasks_v2/*/info.json | 继承/复核 |
| F-B715 | 官方 README §6 只要求“交互时延平滑、稳定、动作无异常”，并记录每步时延/波动/动作统计；未明示 40ms 硬阈值；规则手册飞书 JS 文档抓取仅得壳，评分细则/测试次数无法核实 | unibot_submission README §6；feishu 文档 curl 实测 | 新增/修正 |
| F-B716 | 官方数据集合：32 个 G1_Dex1_* 数据集，约 32k episodes/169h，LeRobot v3.0，AV1 480×640@30fps，Apache-2.0；head stereo 为已校正立体对 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 继承/复核 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B701 | 官方 server 3 路图（左高位+双腕），挑战 4 路（双高位+双腕） | VLA 只吃 3 路：左高位+双腕；右高位留给 OV-Obj/步骤验证器/深度，不浪费 |
| D-B702 | 官方 server 按 BGR 解码再转 RGB；挑战给 RGB | 必须在 adapter 把挑战 RGB 转 BGR（或 patch server），否则颜色任务（绿锁/红杯/彩插排）红蓝互换 |
| D-B703 | 官方状态要 EE xyz+rot6d[9]；挑战给 EE xyz+rpy[6] | 用官方 `pose_to_xyz_rot6d_from_format(..., "xyz_rpy")` 转换；注意 rpy 顺序与 rot6d 列约定 |
| D-B704 | 官方 server 只填 EE/gripper/lower_body，其余 mask=0；挑战正好只给这些 + 双臂关节 | 缺失 `base_rot/fig6d/torso/height` 置 0+mask=0；`left_arm/right_arm`[7] 不送 WLA，用于 B402 FK 校验 |
| D-B705 | 官方 `action.pivot`[7] = vx,vy,vw,yaw,pitch,roll,height；挑战 `action.pivot`[7] 预期为 lower-body/pivot target（Q-B702）；官方 EE 绝对 xyz+rpy[6] 与挑战 EE[6] 预期同义（Q-B704） | 按官方语义映射 pivot/EE/gripper（Q-B702/Q-B704 待确认）；忽略官方 `lower_body`[15]/`base_command`[4]；每步补 `meta.token` |
| D-B706 | 官方模型原生 chunk 30、数据 target_fps=30；挑战 `action_chunk_size` 可 1..T | 默认 30（原生）；同时测 8/15/30；chunk 越长越省调用，但开环误差/恢复粒度变粗 |
| D-B707 | 官方 server 默认 320×448、取最后一帧；挑战 `image_resize`/`obs_delta_indices` 可控 | 设 `image_resize=[320,448]`、`obs_delta_indices=[0]`；不要 4 帧堆叠（浪费带宽；若训练为单帧还可能 OOD） |
| D-B708 | 官方 §6 记录每步时延/波动；README 未给 40ms；若控制 30Hz，chunk 30≈1s（Q-B703） | 延迟预算按“chunk 推理 < chunk 时长 − 余量”设计；目标 P99 稳定、无尖峰；异步预取隐藏延迟；40ms 仅作旧假设/Q-B703 |
| D-B709 | 6B 底座、12.46GB BF16；VLM 冻结、DiT 可训；4 步 flow | 量化优先 VLM（语义、冻结），保护 DiT/输出头；FRMP 只 4 个落点；单卡 24GB 可推理，多端口需 int4/共享后端 |
| D-B710 | info.json 得分点/泛化字段公开；榜单隐藏 | 步骤验证器 + OMDT 是唯一离线估计；泛化字段直接生成扰动套件；步骤分是天然稠密信号 |
| D-B711 | LoopWAM 3 轮部署 23.67%→43.33%；质量加权/子任务切换/恢复 | B603 改为质量加权 rollout 学习；Score-Agent 的 subtask/recovery 有公开实证；每次测试 rollout 都要回收 |
| D-B712 | 官方无闭环仿真（issue #17） | OMDT 不能假装真仿真：离线动作误差 + 教师强制 + 步骤验证器 + 可选世界模型；置信度用首轮真机校准 |
| D-B713 | EE offset 0.105m（Dex1/BrainCo）/0.1611m（Inspire）；base=pelvis | adapter/IK 必须用同一 offset/base；否则 EE 目标整体偏移，接触任务全错 |
| D-B714 | WMA-0 Apache-2.0 但 gated；VLA-0 401 | WMA-0 可作离线 OMDT/合成数据期权；本轮不激活；不要依赖 VLA-0 |

## 3. 形式化定义

### 3.1 符号（在 UB-B6 §3.1 基础上新增/修订）

- **任务规格**：T_i = {O_i（物体）, K_i（得分点集）, w_ik（分值，Σ_k w_ik=100）, G_i（泛化变体）, L_i（语言模板）}；i=1..32。
- **步骤谓词/验证器**：φ_ik(o_t) ∈ {0,1} 为几何谓词；φ̂_ik(o_t) ∈ [0,1] 为学习验证器；步骤分 p̂_i = Σ_k w_ik φ̂_ik；任务成功 ŝ_i = 1[Π_k φ̂_ik ≥ θ_succ]（或官方成功条件）。
- **官方指标**：Ŝ = (1/32)Σ_i ŝ_i；P̂ = (1/32)Σ_i p̂_i；排序键未知，报告 Pareto：J_λ = Ŝ + λ·P̂/100，λ∈[0,1]；默认 λ=0.1（S 优先、P 并列）。
- **可信度**：C = [P50_lat, P95_lat, P99_lat, jitter, anomaly_rate]；anomaly_rate = 异常动作步/总步（NaN、越界、跳变、token 错、形状错）。
- **OMDT**：M = {Ŝ_i, P̂_i, C_i, conf_i}；conf_i 由验证器一致性、回放覆盖、历史真机残差估计。
- **Score-Agent 状态**：s_t = (task i, phase k, φ̂_{i,k}, z_c, κ, κ_ver, latency, attempt_count)；风险 r_t = 1 − progress_t，progress_t = 当前子任务 φ̂ 的滑动平均；恢复价值 Q(a) = E[ΔP̂ | a] − λ_lat·Δt(a) − λ_risk·r(a)，a∈A_rec。
- **TAM**：记忆 M_T = {(i, a_obj, k, v_tok, a_chunk, q)}；检索 sim = cos(v_tok, v_q) + λ_a·cos(a_obj, a_obj^q) + λ_k·1[k=k_q]；top-1 且 sim>θ_mem 才用；TAM-C 作为 cross-attention 条件 token；TAM-F 用检索动作加噪后初始化 flow z_0。
- **ASQ-FRMP**：量化策略 q(l,s)∈{2,4,8,16}，l 为层、s∈{0,1,2,3} 为 flow 步；VLM q=4/8（W4A8 或 W4A4），DiT q(s)=[2/4,2/4,4/8,4/8]，输出头/状态投影 q=16；校准目标 min_q E_{o~D_cal∪D_policy} ||π_q(a|o)−π(a|o)||²；QLoRA 恢复 Δθ_DiT。
- **Adapter**：I: 挑战 RGB→官方 3 图（RGB→BGR、320×448、单帧）；S: 挑战 EE rpy[6]+gripper+lower_body[15]→官方 60 维 state+mask；A: 官方 EE rpy[6]+gripper+pivot[7]→挑战 action dict+meta.token；控制空间 ee、chunk 30。
- 继承：R_τ, ΔT, κ_t, c_t, ŵ_t, PP_i, σ_i, x_t/u_t/QP（B501 R-MPC）、ψ_*（B502）、TaskSpec/MicroPlanParams/RedTeamCases（B503）、OV 注册表 v2/contact token/LoRA 合并（B601-B603）等全部保留。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ,q} E_D[1{success} + λ·Σ_k w_k·1{得分点 k}] + β·E_{D_var}[1{success}] + η·E[φ̂ 一致性] − γ·E[latency]
s.t. 单权重单策略；无外部数据；无在线权重更新；无 per-task 专家；动作安全/工作空间/速度硬约束；adapter 形状/token/色彩空间正确；量化后成功率 ≥ BF16 − 2pt（目标 −1pt）；OMDT 置信度低于阈值时只用于排序不用于绝对结论；Score-Agent 每子任务最多 2 次恢复；TAM 相似度门控；WMA-0 仅离线期权；官方 §6 时延平滑、动作无异常；人手安全优先。

训练分解（新增⑲⑳㉑；其余①..⑱继承 UB-B6）：
⑲ **步骤验证器辅助训练**（几何谓词自动标签 + 人工抽检 160 episodes；多任务头共享 VLM 特征）；
⑳ **质量加权 rollout 学习**（质量 q∈[0,1] 由 OMDT 步骤分/成功/动作平滑度给出；失败段只进验证器/世界模型，不进动作模仿；高质量段进 BC/QLoRA）；
㉑ **ASQ 校准/恢复**（静态官方数据 + 自身 rollout 的 on-policy 校准；QLoRA 只训 DiT/投影，VLM 冻结）。

### 3.3 算法伪代码

**Algorithm 15: OMDT 离线指标孪生（每轮 checkpoint 回归）**

```
for task i in 1..32:
    spec ← parse_info_json(i)                     # K_i,w_ik,G_i,L_i
    for episode e in official_demos[i] ∪ variants[i]:
        for t in episode:
            φ_geo ← geometric_predicates(spec, o_t)   # 位移/夹爪/插入/堆叠/折叠
            φ_hat ← verifier(o_t, z_c, κ; θ_v)        # 多任务头
            p_hat ← Σ_k w_ik φ_hat_ik
        ŝ_i,e ← success_rule(φ_hat_final, spec)
    Ŝ_i,P̂_i ← mean_e(ŝ_i,e), mean_e(p_hat_i,e)
    conf_i ← consistency(φ_hat, φ_geo) · coverage(e) · (1 − residual_i)
Ŝ,P̂ ← macro_mean(Ŝ_i), macro_mean(P̂_i)
C ← latency/anomaly_lint(policy logs)
report Pareto(J_λ), per-task failure attribution, low-conf tasks
gate: 新 checkpoint 在 Ŝ 或 P̂ 上不劣于基线，且 C 无异常，才允许提交
```

**Algorithm 16: Score-Agent 部署循环（每个 chunk 边界）**

```
reset(): phase←0; attempt←0; TAM_state←empty; κ←1
each get_action(obs):
    o_t ← adapt(obs)                                # IP-B704: RGB/BGR, EE rpy→rot6d, lower_body, token
    a_vla ← WLA(o_t)                                # T=30 chunk, ee space
    φ_hat ← verifier(o_t, z_c, κ); progress ← EMA(φ_hat[phase])
    r ← 1 − progress
    if r > θ_r and κ < θ_κ and attempt < 2:
        a_rec ← argmax_{a∈A_rec} Q(a; φ_hat, z_c, κ, latency)
        if a_rec ≠ continue:
            a_vla ← recovery_primitive(a_rec)       # re-approach/re-grasp/R-MPC/skip/abort/home
            attempt ← attempt + 1
    if φ_hat[phase] > θ_done: phase ← phase + 1; attempt ← 0
    if TAM gate passes: a_vla ← blend(a_vla, TAM_C(obs), α(sim))
    return to_challenge(a_vla) + meta.token
```

**Algorithm 17: ASQ-FRMP 量化 + QLoRA 恢复（离线）**

```
for config in {W8A8, W4A8(VLM), W4A8+FRMP, W4A4+FRMP}:
    q ← sensitivity_allocate(layer, flow_step)      # VLM 4/8; DiT [2/4,2/4,4/8,4/8]; head 16
    calibrate(q, D_official ∪ D_policy)             # on-policy activation ranges
    θ_q ← quantize(θ_base, q)
    θ_lora ← QLoRA(θ_q, D_high_quality; VLM frozen, DiT LoRA)   # 官方 LoRA 路径
    θ* ← merge(θ_q, θ_lora); θ* ← requantize(θ*, q)
    evaluate(θ*): action MSE, OMDT Ŝ/P̂, P99 latency, peak memory
    if Ŝ/P̂ ≥ BF16 − 1pt and P99 stable: accept
    elif ≥ BF16 − 2pt: accept as fallback
    else: rollback W8A8
```

**Algorithm 18: WLA Adapter 回放验证（首轮必过）**

```
for episode e in official_demos:
    obs ← challenge_format(e)                       # 4 RGB, EE rpy, lower_body
    obs_wla ← adapt_obs(obs)                        # 3 RGB (RGB→BGR), EE xyz+rot6d, lower_body split
    a_wla ← WLA(obs_wla)                            # official left_ee_rpy/right_ee_rpy/gripper/pivot
    a_ch ← adapt_action(a_wla) + meta.token         # challenge EE[6]/gripper/pivot[7]/token
    assert shapes/dtypes/ranges/token
    err_pos ← ||a_ch.ee_xyz − GT.ee_xyz||; err_rot ← angle(a_ch.R, GT.R)
    if err_pos > 5mm or err_rot > 2°: log failure case
```

### 3.4 复杂度

| 项目 | UB-B6 | UB-B7 (MESA) | 说明 |
|---|---|---|---|
| **运行时新增** | 上轮 40ms 假设内吸收 | **chunk 边界 +<5ms** | 验证器/风险/恢复/TAM 检索均在 chunk 边界；WLA 推理仍是主开销 |
| **WLA 推理** | 3B int4 ~12–18ms（旧假设） | **6B：BF16 12.46GB；int4 ~3–4GB 权重** | 若控制 30Hz，30 步 chunk≈1s；目标 P99 稳定、无尖峰；多端口共享后端 |
| **验证器** | 无 | **多任务头 ~100 谓词，<2ms** | 共享 VLM 特征；CPU/GPU 均可 |
| **TAM** | 无 | **FAISS top-1 <5ms；~1–2k 条/8–16MB（可扩到 ~10k/40MB）** | 每任务/阶段 1–2 条；可离线重建 |
| **量化** | int4 统一 | **VLM W4A8/W4A4 + DiT FRMP + head fp16** | 4 个 flow 落点；QLoRA 恢复 |
| **训练新增** | 属性/contact/LoRA | **验证器 + 质量加权 + ASQ 校准 + QLoRA** | 单卡 24–48GB；无全参重训 |
| **工程新增** | +4–6 天 | **+10–15 天**（adapter 3、OMDT 4、Score-Agent 4、ASQ 3、TAM 2，部分并行） | 可压缩至 2–3 周 |
| **合规** | 单权重 | **单权重；无在线更新；无外部数据；无 per-task 专家** | 红线维持 |

### 3.5 正确性论证（简版命题）

- **P-B701（OMDT 有效）**：若步骤验证器与官方步骤分的 Spearman 相关 ≥0.8、任务成功率排序与首轮真机 Kendall τ ≥0.6，则 OMDT 可用于 checkpoint 排序与数据课程；否则降级为“仅动作误差/成功率”并标注低置信。∎（e-B70/e-B71）
- **P-B702（Score-Agent 增益）**：若验证器误触发率 <5%、恢复原语在失败前兆下的条件成功率 ≥30%，则长程任务步骤分 ≥ 基线 +10pt、成功率 ≥ +3pt，且延迟增加 <5ms/chunk。∎（e-B72）
- **P-B703（ASQ 无损）**：若 FRMP 在官方回放 + OMDT 上成功率下降 ≤1pt（可接受 ≤2pt）、动作 MSE 增幅 ≤5%、P99 延迟稳定，则量化配置可提交；否则回滚 W8A8。∎（e-B74/e-B75）
- **P-B704（Adapter 正确）**：若官方数据回放的 EE 位置误差 <5mm、姿态误差 <2°，且接口单测（形状/dtype/token/端口/色彩）全过，则 adapter 可进入首轮真机；否则不提交。∎（e-B76）
- **P-B705（质量加权优于失败过采样）**：若质量加权 rollout 学习的动作 MSE/OMDT 步骤分不劣于“失败×3 过采样”，且失败动作模仿率下降，则采用质量加权（A-B706）。∎（e-B75）
- **P-B706（TAM 安全）**：若 TAM-C 在相似度门控下不降低 OMDT 分数、TAM-F 在 2 步 flow 下达到 4 步基线，则启用；否则只保留 TAM-C 或关闭。∎（e-B73）
- **P-B707（合规）**：单权重、无在线权重更新、无外部数据、无 per-task 专家、无测试时外部 LLM；量化/检索/验证均离线或纯观测。∎（过程性）

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B701** | **步骤验证器离线-真机偏差（本轮最大风险）** | 几何+学习双通道一致性门控；160 episodes 人工抽检；首轮真机后 B307 归因校准；低置信降级为仅成功率 |
| R-B702 | Score-Agent 误触发/振荡/恢复失败 | 高精度低召回阈值；迟滞+冷却；每子任务最多 2 次；恢复后验证器确认；失败回退 continue/skip |
| R-B703 | TAM 检索错配/分布偏移/模式坍塌 | 相似度门控；TAM-C 默认；TAM-F 仅离线通过；每轮更新记忆；失败恢复记忆单独库 |
| R-B704 | ASQ 动作漂移（尤其接触/夹爪） | 输出头 fp16；VLM 激进、DiT 保守；W8A8 保底；OMDT+动作 MSE 双门禁；≤2pt 回滚 |
| R-B705 | on-policy 校准偏移/过拟合自身错误 | 混合官方数据+自身 rollout；分位数裁剪；每轮重校准；保留静态校准回退 |
| R-B706 | QLoRA 恢复遗忘/合并退化 | 官方 LoRA 路径；20% 原始数据回放；TIES 合并；回归门禁不过回滚 |
| R-B707 | Adapter 映射错（RGB/BGR、rpy、pivot、lower_body、token） | 逐项单测+官方回放；首轮只跑 adapter+base 保底；颜色任务专项测试；F-B709 字段不一致自行修复 |
| R-B708 | chunk 边界停顿/延迟尖峰/多端口争用 | 异步预取（option）；共享后端+请求队列；P99 监控；chunk 8/15/30 消融；§6 lint |
| R-B709 | 6B 显存/吞吐不足 | int4/FRMP；共享后端；每 GPU 1–2 端口起测；图像 320×448+单帧；必要时降 chunk |
| R-B710 | 官方测试次数少/rollout 噪声大 | 首轮 adapter 保底；每次测试固定对照；质量加权；OMDT 置信度；不把单次波动当结论 |
| R-B711 | 指标过拟合 32 任务/步骤谓词作弊 | 只做真实步骤谓词；红队/人工审核；不使用评测器内部信息；泛化变体留出 |
| R-B712 | 继承风险维持 | R-B401..R-B409、R-B501..R-B509、R-B601..R-B611 全部维持；R-B701 为新增最高优先级 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B70 | OMDT 校准：官方 32 任务回放，步骤验证器 vs 几何谓词/人工标签；首轮真机后 vs 官方步骤分 | 验证器 Spearman ≥0.8；任务排序 Kendall τ ≥0.6；否则降级 |
| e-B71 | 步骤验证器消融：几何 only / 学习 only / 几何+学习 / +contact token / +κ_ver | 宏 F1 ≥0.85；步骤分 MAE ≤5；低置信任务可识别 |
| e-B72 | Score-Agent 离线回放：失败前兆注入（滑落/未插入/缺件/卡死），对比 continue/规则恢复/价值恢复 | 步骤分 +10pt、成功率 +3pt；误触发 <5%；延迟 +<5ms |
| e-B73 | TAM：TAM-C/TAM-F vs 无记忆；2 步 flow vs 4 步；未见变体（换色/换材质/缺件） | TAM-C 不降分；TAM-F 2 步≈4 步；未见变体 +3pt；检索 <5ms |
| e-B74 | ASQ 敏感性/配置扫描：W8A8、W4A8(VLM)、W4A8+FRMP、W4A4+FRMP；静态 vs on-policy 校准 | 成功率 ≥BF16−1pt（可接受 −2pt）；动作 MSE +≤5%；P99 稳定 |
| e-B75 | 质量加权 vs 失败过采样：QLoRA/BC 两种数据策略；失败动作模仿率 | 质量加权不劣于失败×3；失败动作模仿率下降；OMDT 步骤分 + |
| e-B76 | Adapter 回放/接口单测：官方数据 EE 位置/姿态误差；RGB/BGR、rpy、pivot、lower_body、token、端口 | 位置 <5mm、姿态 <2°；单测全过；无 ACTION REJECTED |
| e-B77 | 延迟/吞吐：BF16/int4/FRMP × chunk 8/15/30 × 1/2/4 端口；异步预取 on/off | P99 稳定；无尖峰；端口数/GPU 达标；动作连续性无异常 |
| e-B78 | Auto-Eval Agent：实验吞吐、归因 top-1、建议采纳率 | 实验数/周 ≥3×；归因 top-1 ≥70%；建议经人工门禁 |
| e-B50..e-B53 | 继承 UB-B5（蒸馏/量化/R-MPC 标定/规格工厂） | 判定沿用；e-B52 加入 contact token f_proxy |
| e-B40..e-B45、e-B30..e-B32、e-B60..e-B65 | 继承 UB-B4/B5/B6 全部 | 判定沿用；e-B60 变体分布加入 OMDT 质量标签 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 本轮新增工程（B701/B702/B703/B704/B705/B706） | 10–15 天（可并行压缩至 2–3 周） |
| WLA 6B 推理 | BF16 12.46GB 权重；int4 ~3–4GB；单卡 24GB 可 1 端口，40/80GB 可 2–4 端口；图像 320×448×3、单帧、chunk 30 |
| 官方微调（action expert，VLM 冻结） | 单卡 24GB（官方默认）；QLoRA 恢复 24–48GB |
| 步骤验证器训练 | 单卡 1 天；多任务头 ~100 谓词 |
| OMDT 回放/评估 | CPU 1–2 天；可选 WMA-0/轻量世界模型（期权） |
| Score-Agent/TAM | 单卡 0–1 天（规则/小价值头）；FAISS CPU |
| ASQ 扫描 + QLoRA | 2–4 天/轮；单卡 24–48GB |
| 人工抽检 | 160 episodes（32×5），1 天 |
| 官方测试 | 4–6 次（首轮 adapter+base 保底；后续逐步加 MESA） |
| 数据 | 官方 32k episodes/169h；无外部数据；校准 1–2k episodes |
| 总周期 | 离线 6–8 周（新增项与既有管线并行；首轮真机后按归因调整） |

## 6. 官方测试节奏（更新）

①**第 1 次提交（保底）**：WLA-1.0-Base + IP-B704 adapter + 多端口 + 安全/格式 lint + OMDT 离线基线（不上 Score-Agent/ASQ 激进配置）。目标：验证接口/颜色/EE/pivot/token 全链路，回收首批真机 rollout；这是信息量最大的一次。
②**第 2 次**：+步骤验证器/OMDT 校准 + Score-Agent（保守阈值）+ 质量加权数据课程；目标：验证步骤分增益与恢复安全性。
③**第 3 次**：+ASQ-FRMP（先 W4A8 VLM + W8A8 DiT，再 FRMP）+ QLoRA 恢复；目标：在不掉分前提下提升吞吐/端口数。
④**第 4 次**：+TAM-C（默认）/TAM-F（离线通过才启用）+ 完整红队（换色/换材质/缺件/遮挡/滑落）；目标：未见变体与长程恢复。
⑤**第 4 次后**：每次测试间隙执行“质量加权 rollout 学习 + ASQ 校准 + QLoRA + TAM 更新”，按 B303 登记版本/数据谱系/回归报告；每轮提交前跑 e-B50..e-B53、e-B60..e-B65、e-B70..e-B78 回归；不过门禁即回滚。

## 7. 待官方澄清（新增）

- **Q-B701（本轮新增）**：官方“平均成功率+步骤分综合排序”的具体权重/并列规则；步骤分是二值得分点求和还是部分分；成功是否要求全部得分点。
- **Q-B702（本轮新增）**：挑战 `action.pivot`[7] 的精确语义/顺序是否与官方 WLA server 的 [vx,vy,vw,yaw,pitch,roll,height] 完全一致；`lower_body`[15] 是否恒为 left_leg(6)+right_leg(6)+waist(3)。
- **Q-B703（本轮新增）**：评测器调用 `get_action` 的节奏（每步/每 chunk/固定频率）、单次调用超时、chunk 执行与下一次调用的间隔；§6 延迟是否影响成绩/展示；是否存在 40ms 类硬阈值。
- **Q-B704（本轮新增）**：挑战 EE `rpy` 的 Euler 顺序/单位、`gripper_base` 相对 `wrist_yaw_link` 的 offset 是否与官方 0.105m 一致、base 系是否 pelvis。
- **Q-B705（本轮新增）**：辅助验证器/TAM/量化是否属于“单模型单策略”；Score-Agent 的规则恢复是否被允许（预期允许，但需确认）。
- **Q-B706（本轮新增）**：官方 `dataset_statistics.json` 的 `unnorm_key` 在 32 任务间是否共享；挑战是否允许按任务选择不同 norm stats（若不允许，需统一）。
- **Q-B707（本轮新增）**：挑战图像是否严格 RGB、相机内外参/立体校正是否与官方数据一致；`cam_right_high` 是否与 `cam_left_high` 构成校正立体对。
- **Q-B708（本轮新增）**：单卡/单端口显存/算力上限；是否允许多端口共享一个推理后端；是否允许异步预取/缓存动作。
- **Q-B709（本轮新增）**：`syring_water` 的 info.json/数据是否缺失；32 任务是否全部开放。
- **Q-B710（本轮新增）**：规则手册（飞书）中的评分细则、测试次数、提交频率、模型大小/量化限制。
- 继承：Q-B501/Q-B502（测试环境 GPU/进程间共享）、Q-B401（训练数据范围，最高优先）、Q-B402..Q-B405、Q-B601/Q-B602/Q-B603/Q-B611 全量。

## 8. 来源清单（本轮全部为在线核实，检索日期 2026-12-03）

1. UniBot 官网首页（赛事愿景/榜单入口）：https://unibot.unitree.com
2. 挑战赛页（32 任务 TASKS 数组、数据统计 32/32000/169）：https://unibot.unitree.com/challenges.html
3. 任务 info.json（T10/T12/T14/T16/T19/T26/T27 等 31 个）：https://unibot.unitree.com/tasks_v2/{slug}/info.json
4. 排行榜/运行记录（Coming Soon）：https://unibot.unitree.com/leaderboard.html , https://unibot.unitree.com/runs.html
5. 提交接口 README（obs/action 目录、EE[6]、pivot[7]、token、§6 延迟统计）：https://github.com/unitreerobotics/unibot_submission
6. HF 数据集合（32 个 G1_Dex1_*，32k/169h）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
7. UnifoLM-WLA-1.0-Base（Apache-2.0、12.46GB、config）：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
8. WLA 官方仓库/文档（action-state 规范、模型 server、LoRA 微调）：https://github.com/unitreerobotics/unifolm-wla
9. WLA 官方 server 代码（3 图/BGR→RGB/320×448/pivot）：https://github.com/unitreerobotics/unifolm-wla/blob/main/model_server/action_server_wbc_msgpack_unitree.py
10. WLA 官方 adapter 代码（EE rpy/rot6d、lower_body、字段不一致）：https://github.com/unitreerobotics/unifolm-wla/blob/main/model_server/unifolm_wla_action_adapter.py
11. 官方 issue #16（EE offset 0.105/0.1611、base=pelvis）：https://github.com/unitreerobotics/unifolm-wla/issues/16
12. 官方 issue #17（无闭环仿真）：https://github.com/unitreerobotics/unifolm-wla/issues/17
13. 官方 issue #19/#20（臂关节省略/部署链路缺口）：https://github.com/unitreerobotics/unifolm-wla/issues/19 , https://github.com/unitreerobotics/unifolm-wla/issues/20
14. RoboChallenge Table30-V2 榜单（LoopWAM 43.33% 第一）：https://robochallenge.ai/benchmark_detail/table30_v2 , https://robochallenge.ai/leaderboard
15. LoopWAM 论文（3 轮部署 23.67%→43.33%、质量加权/子任务/恢复）：https://arxiv.org/abs/2610.18873
16. WMA-0（Apache-2.0、gated）/VLA-0（401）：https://huggingface.co/api/models/unitreerobotics/UnifoLM-WMA-0-Base , https://huggingface.co/api/models/unitreerobotics/UnifoLM-VLA-0
17. 规则手册（飞书，JS 渲染仅得壳）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
18. 近期 arXiv 参考（部署时智能体/验证/量化/测试时记忆）：https://arxiv.org/abs/2612.03897（Deployment-Time Intelligence survey）、https://arxiv.org/abs/2611.40769（RoboVerify）、https://arxiv.org/abs/2612.02556（SageVLA-D0）、https://arxiv.org/abs/2611.40505（T4CT）、https://arxiv.org/abs/2612.03290（MetricBridge）、https://arxiv.org/abs/2611.30178（LoopQ）、https://arxiv.org/abs/2611.41603（W2A4 VLA）、https://arxiv.org/abs/2611.24234（Precision-rising flow）、https://arxiv.org/abs/2612.03472（World-as-Prompt）、https://arxiv.org/abs/2612.02981（ANCHOR）、https://arxiv.org/abs/2612.03777（handoff）
19. 注：`unitreerobotics/unibot-v1-challenge` 数据集 API 返回 401（可能私有/改名）；实际数据以集合内 32 个 G1_Dex1_* 为准；curl 直连官网被 CDN 反爬拦截（HTTP 567），统一走 webfetch/raw。

## 9. 下轮预告与押注

- 优先顺序：**e-B76 adapter 回放/单测（首轮必过）→ e-B70/e-B71 OMDT/验证器 → e-B72 Score-Agent → e-B74/e-B75 ASQ/质量加权 → e-B73 TAM → e-B77 延迟/多端口 → e-B78 Auto-Eval**；主投注 B304 共训并行。
- 修剪维持：上轮全部 + 本轮新增（测试时外部 LLM、每步 best-of-N、全模型 W2A4、per-task 量化/适配器、在线校准、WMA-0 测试时 rollout、4 帧堆叠、40ms 硬红线）。
- 子轮方向预案（不硬猜词）：①WMA-0 离线 OMDT/合成数据（许可证已修正，gated）；②TAM/测试时适应；③异步 chunk 预取/多端口调度；④步骤验证器与官方评测器对齐。

**本轮最值得押注（一句话）**：把“**官方指标数字孪生 + 步骤分智能体（MESA，IP-B701/IP-B702）**”作为唯一主投注前锋——用 info.json 的 32 任务得分点构建离线步骤验证器与指标孪生，把每次真机测试变成可归因的确认实验；Score-Agent 在 chunk 边界按期望步骤分增益做验证/恢复，TAM 用检索提供动作先验，ASQ-FRMP 把 6B WLA 的 VLM 激进量化、action expert 流步升精度——三者共同把长程失败拆成可检测、可恢复、可负担的步骤级问题，且全部单骨干、零在线训练、全链路可回退。
<!-- ARTIFACT:END -->
