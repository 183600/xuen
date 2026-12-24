<!-- ARTIFACT:START -->
# 产物区（UniBot 主题 · 第 4 轮迭代 v5 · 检索日期 2026-12-24）

> 承接 r3 v4；本轮增量：官方 WLA-1.0 底座、官方提交 README 的接口/可信度细节、公开 found34 与 T06 细则；新增 C16/C17，合并 C10 入 C16，C6 降权，C15 换底座但不换主推方向。

## 0.010 执行摘要（先看这 8 行）

1. **主推不变**：C15 共享 DST 信念头 + C11 SceneKeeper-DM；C16 合规壳与 C17 离线任务合约编译器是新增支撑，不抢主推。
2. **底座换 WLA**：把官方 `UnifoLM-WLA-1.0-Base`（6B、Apache-2.0、约 2500h、64 任务）列为 E2 第一候选；榜单 8 个模型没有 WLA，官方又支持 G1 Dex1 的 24GB 微调，是最值得先试的未兑现资产。
3. **不把 WLA 当答案**：官方没有 32 任务成功率；其 G1 配置只吃 3 路图（左头+双腕）、状态 60D、动作 54D，且 server 假定 BGR，而挑战 obs 是 4 路 RGB、状态 43D、动作 `ee` 21D/`joint` 23D。E2 必须先过适配与延迟门槛。
4. **单模型合规是硬边界**：在线只允许一个 checkpoint；C15 必须并入同一权重的辅助头/蒸馏进 WLA，C14 只能同模型采样，C11 用确定性表/共享模式；found34 的 32 个任务 bundle 不复制。
5. **found34 是“有用但危险”的参照**：阶段/接触监督有效，T06 真机自报 100/100 最佳、近期 60/100；但其 supervisor 大量 inert/标定失配，32 任务 bundle 有合规灰区。它证明“学得信念”，也证明“逐任务手写阈值/路由”不可取。
6. **步骤分有官方语义但没有全量公开细则**：T06 第三方转述的官方细则是 3 个有序阶段 30/30/40，其余 31 个 scoring 文件是 inferred；C17 生成的标签/谓词必须分官方/第三方/推断，不能当真值。
7. **§6 可信度可直接工程化**：延迟 p50/p95/p99、jitter、动作幅值/跳变/NaN/重复、交互不规则都进 C16 日志与门控；“动作异常/人工干扰时安全 hold”比激进恢复更符合合规。
8. **许可证要分来源记账**：WLA Apache-2.0；found34 仓库/模型 MIT；live flights CC-BY-4.0；官方提交模板无 LICENSE；32 个 HF 数据集仅抽查 HangCup 为 Apache-2.0，其余 31 个待审计。

## 0.011 本轮新增证据卡

| 编号 | 来源 | 本轮事实（检索 2026-12-24） | 对设计的影响 |
|---|---|---|---|
| F1 | 官方榜单 `leaderboard_data.json` | 200；44,950B；SHA-256 `a2552742af9a614370168afda0398512cf305ed11a47b8d43a4a544de07e2dfd`，与 r3 逐字节一致；8 模型/32 任务；MolmoAct2 29.7%、平均步骤分 39.0、时长 44.02s | 无新分数；策略优先级仍由“显式状态监督 + 恢复/步骤分”驱动 |
| F2 | 官网 + 飞书手册 | challenges 页 200（42KB）；主手册链接今日 302 登录，FAQ 仍不可匿名读；r3 提取条款仍有效 | 规则事实继续引用 r3 快照；每任务得分点/N 机数/相机布置需登录后补 |
| F3 | 官方提交仓库 + issue #1 | 2 commits（`edd0a1c9`，2026-08-21）；7 stars、7 forks、**无 LICENSE**；issue #1（2026-12-22，0 评论）含 9 个 conformance 测试 | C16 直接用 9 测试做 CI 起点；模板无许可，保留归属、不擅自再分发 |
| F4 | 官方 README §2/§3/§6 | 4 相机 `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`，`[480,640,3]` RGB；状态 43 维、`joint` 23 维/`ee` 21 维；§6 记录延迟/变异性/动作统计规律并用于可信度评估 | C16 指标化；相机/动作/状态必须做显式适配；可见接口的“最小子集”声明 |
| F5 | HF 合集与数据集 API | 合集 32；author 数据集 478，217 个 2026-12 更新，最新可见 2026-12-18 `unitree_pingpong_datasets`；HangCup：Apache-2.0、LeRobot v3.0、1043 eps、194,564 frames、30fps、相机 `head_stereo_left/right`+`wrist_left/right` | 数据/接口命名不同；只抽查一个 license，31 个待审；接口只需声明实际用到的相机 |
| F6 | 官方 UnifoLM-WLA | Apache-2.0；6B；约 2500h；单模型 64 任务；2026-09-28 发布 Base；G1 `chunk_size=30`、`image_size=[336,448]`；G1 配置 3 路图（左头+双腕），忽略右头；动作专家/ LoRA 可单 24GB 微调；server 假定 BGR | 最强 E2 候选；但锁 3 路/WLA 60D/54D 与 challenge 43D/21D 的适配、颜色通道、pivot 语义与延迟/并发 |
| F7 | 公开 found34 | MIT 仓库+模型；32-task Brain Router + 3 phase engram/task + supervisor；T06 live 自报最佳 100/100、最近 60/100；25/32 有 flight data；审计多 supervisor inert/尺度失配；live flights CC-BY-4.0、31 eps | 支撑 C15 阶段监督；反对逐任务阈值/32 模型；仅先做评测诊断，训练使用待规则确认 |
| F8 | found34 T06 `scoring.json` | 标注“organizers 2026-12-22 提供的官方细则”；3 有序阶段 30/30/40；note：runtime 状态是 heuristic，视觉确认帧是 ground truth；其余任务 scoring 为 `inferred: true` | C17 需保留来源/置信；C16 坚持 evidence-gated 自评；步骤分按阶段累计可用 |
| F9 | found34 `manifest.json` / `router_index.json` | 32 任务；12 Easy/12 Medium/8 Hard；每任务 10 phrase（约 5 句转述 + 任务名 + 子阶段指令）；含手别/抓取周期统计 | C6 从“从零造转述”改为“留出转述评测”；C17 可用现成 phrase 做合约输入 |
| F10 | 官方任务 32 数据集合集（r3） | 32 任务/32000 episodes/169h；每任务 10 次；5 类泛化各 2 次；180s | E4/E13 仍按 5 类配额；C5 时间罚趋零、C11 修复收益上修 |

## 0.012 创新点清单 v5

状态：**★主推** / **○候选/支撑** / **↓降权**。字段统一为：动机与差异、技术可行性、所需资源（数据/算力/接口）、落地步骤、主要风险。

### 0.012.1 新增/升级点详卡

| 点 | 动机与与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|
| **C16 合规即构造 PolicyService ★（P0，合并原 C10）** | 原 C10 只管服务存活；本项把手册单模型、README §6 可信度、状态隔离、安全、许可证与证据自评合成一个“可审计策略外壳”。差异：不加在线模型，不改接口，只包一层；found34/T06 提醒 heuristic 自评不可信 | 纯 CPU/Python 包装层：并发 worker、状态隔离、动作校验、延迟统计、确定性安全包络；9 个官方 conformance 测试可直接跑；无需新权重 | 0 GPU；约 1 工程师周；CPU、日志盘；原 interface 不变 | ① fork 模板并跑 9 测试；② 生成单 checkpoint manifest（WLA hash、数据集 revision、相机/动作映射、token）；③ 按端口隔离 reset/历史/并发；④ 记录 p50/p95/p99、jitter、动作统计；⑤ 加安全包络（幅值/速度/NaN/悬停/停机）；⑥ evidence-gated 自评+日检；⑦ 许可证/版本账本；⑧ CI 回归 | 安全阈值过严降成功率；隐藏的可信度阈值未知；异常时 fallback 必须安全；模板无 LICENSE 需保留归属 |
| **C17 离线任务合约编译器（TCC）○** | 官方任务细则只拿到 T06（第三方转述），31 个任务靠手工/推断；found34 每任务手写阈值被审计打穿。差异：用离线 LLM 把任务名+数据 phrase+演示+外观细则编译成结构化合约/谓词/测试，**不进入在线策略** | 本地 LLM/VLM + JSON schema + 规则校验；对 32 任务可离线批处理；用 T06 的 30/30/40 与轨迹事件做校验；人审兜底 | 1 张本地 GPU × 1–2 天；无需真机；不使用在线 API；不进入提交镜像 | ① 定义 contract schema（对象/目标/有序阶段/关键步骤/成功谓词/安全不变量/测试）；② 输入数据集 phrase 与 manifest；③ 生成 32 份 v0；④ 用 T06 官方细则与轨迹对齐；⑤ 标 `source/confidence`；⑥ 只将高置信项喂 C15/C11/C6/C16，低置信仅做测试候选 | 幻觉；31 个任务无官方细则；谓词不可执行/视觉不可判；绝不能把生成文本当真值 |
| **C15 DST 信念头 ★（主推，换 WLA 底座）** | 保持“显式阶段/接触/进度监督”；差异：从“独立小头+自动事件标签”升级为“WLA 同一 checkpoint 内的共享辅助头（或同一模型特征的轻头）”，32 任务共享，禁止 32 套 engram/路由；found34 的阶段监督支撑、其脆弱性反证需要共享信念 | WLA VLM/action-expert 特征 + GRU/2 层 transformer（≤30M）；每 chunk 决策点更新（可异步）；损失=相位 CE+步骤 BCE+进度回归+卡死/P_success；可先冻结 WLA 特征训练，再并入微调 | 32 数据集（约 169h/32k eps）；WLA 单 24GB 可微调；头训练约 20–50 GPU·h；E9 约 30 GPU·h | ① E1 生成事件里程碑 + C17 合约标签；② 先训轻头；③ E9 测相位准确率/步骤相关性；④ 对 C14/C5/C11 逐项消融；⑤ 并入 WLA 同一 checkpoint 或蒸馏；⑥ 真机调试 T06 验证 | 标签噪声（推断细则/视觉事件）；分布漂移（干净训练 vs 扰动评测）；WLA 特征是否够用；辅助头若独立权重会触单模型边界 |
| **C11 SceneKeeper-DM ★（重构）** | 保留 TOD 五层（NLU/DST/策略/NLG/记忆）与 SMDP；差异：去除 found34 式逐任务夹爪阈值/独立路由，模式按任务族共享，由 C15 信念触发，手写层只保留安全壳；修复/重定位动作因 180s 富余而上修 | 在 C15 信念上做有限模式查表/规则；无需额外神经网络；E5 离线回放；live flights 只做诊断 | 1 GPU·天回放；found34 live flights（CC-BY-4.0，31 eps，仅诊断）；接口不变 | ① 定 4–5 个共享模式（正常/重定位/重抓/安全 hold/恢复）；② 用 C15 相位/卡死/接触触发；③ 共享修复动作库；④ E5 回放拟合误报/切换；⑤ 接 C5/C14；⑥ 上线走 C16 安全壳 | 误报/模式抖动；人工干扰误判；修复库覆盖不足；live flights 只许 eval、许可待确认 |
| **C14 同模型候选选择 ★=** | 维持“候选选择在模型内部”；差异：在 WLA 6B 上明确 K=2/4、批处理、由 C15 重排、C16 限制延迟；不能跨模型装配 | 同一 WLA 多采样/前缀/温度；批处理可降单位成本；先离线评测候选多样性 | 1 GPU 基准；K 倍推理开销；原接口不变 | ① 统计同模型候选的成功/多样性；② 设计轻量 reranker（用 C15 b_t）；③ 测 K=1/2/4 的 p95；④ 设延迟上限；⑤ 失败回退 K=1 | 6B 下 4 倍延迟/抖动；候选高度相关；reranker 分布漂移 |
| **C5 chunk/延迟/预算 ★=** | WLA 原生 30-step chunk（约 1s）与挑战 180s、人工干扰；差异：从仅 OptimalStop 扩为“chunk 选择/截断 + 延迟平滑 + 超时尾部风险 + 干扰后不执行陈旧动作” | 先验证接口 T_a 是否可逐次变化；保守则离线选固定短 chunk；C16 做安全截断；WLA server 可输出/截断 chunk | 1 GPU 基准日；回放数据；无需重训 | ① 基准 T_a=8/12/15/30 的 p95 与成功率；② 干扰注入看陈旧动作危害；③ 180s 预算分档；④ C16 在异常时截断/hold；⑤ 选每族配置 | 短 chunk 增加调用和延迟；长 chunk 失去反馈；接口若固定 T_a 需用配置而非动态截断 |
| **C6 指令鲁棒性 ↓（重定义）** | 原“新增 paraphrase 增强”价值下降：manifest 显示每任务已有约 5 句转述+子阶段指令。差异：改为“留出转述集评测 + 官方措辞探测 + LLM 难转述仅作测试”，不再大量生成训练同义句 | 现成 manifest 即可构造 held-out；C17 可生成 hard paraphrase；无需重训大模型（除非评测暴露缺口） | 0–1 GPU·天；32 任务 phrase 表；测试集 | ① 从每任务留出 2–3 条 phrase；② 测 WLA/策略在留出措辞上的任务识别/成功率；③ 统计失败措辞；④ 必要时加入少量难样本；⑤ 与官方任务名对齐 | 过拟合测试集；官方评测措辞未知；把子阶段指令误当任务指令 |

### 0.012.2 保留/降权点（字段同前，压缩）

| 点 | 动机与差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|
| **C1 数据/版本/许可证侦察 ★（保留，扩 WLA）** | 语料 478、合集 32；差异：增加 WLA 原生 schema、相机映射、所有 32 数据集 license/revision 审计；不再盲目全下 | 高；API/文件可批处理；一般只读 | 2 工程师日、磁盘缓存、HF 访问 | ① 32 全下并记录 revision/license；② 抽 2–3 个 G1_WBT/Dex3/Brainco/Z1_Dual；③ 生成相机/状态/动作对照表；④ 记录 WLA 训练配置；⑤ 输出语料配比 | 478 全下成本失控；license 不明；版本漂移 |
| **C2 背景/外观泛化 ○** | 手册 5 类泛化含桌布颜色/纹理；差异：沿用，不引入新模型；优先感知归一化/轻量增强 | 中高；离线图像增广简单；Sim2Real 待验 | 0 GPU 训练增量；变体库；E4 评估算力 | ① 按手册 5 类×每任务≥2 建变体；② 测 WLA 对背景/干扰物变化；③ 必要时增广微调；④ 与 E4 配额对齐 | 变体过易/过难；只改纹理不泛化；与真实桌面不符 |
| **C3 RL 残差 ↓（候补）** | 修复/重试收益上修，但 WLA 6B 上在线 RL 太重；差异：降为离线 action-expert 残差/偏好优化，且仅在 E2 基线稳定后启用 | 中；需奖励/失败数据；离线训练可行但成本高 | 多 GPU·天；失败课程；WLA 动作专家 | ① 先完成 WLA 模仿微调；② 收集失败回放；③ 离线偏好/残差；④ 只对同模型动作专家；⑤ 消融收益 | 奖励投机；训练成本失控；与 C15 标签循环依赖 |
| **C9 世界模型 ↓（维持）** | WLA 自带 interaction-centric world modeling/动态区域预测；差异：不独立建世界模型，避免重复与延迟 | 无需：直接用 WLA 内部特征；只做价值评估 | 0 额外模型；仅评测 | ① 在 E2 记录 WLA 世界建模特征/辅助输出；② 只把可用信息接 C15；③ 不建独立视频模型 | 重复计入收益；WLA 内部特征不稳定；延迟 |
| **C12 仿真复刻 ○（低优先）** | 只在 E3 缺口出现时做；差异：SpellRobot 字母块先验试点，不上升为主线；WLA 后优先级下降 | 中；Chamfer/重投误差可评估；Sim2Real 风险 | 1 GPU·天级；模拟器；人工映射 | ① 估价：先看 E1/E2 是否真有缺口；② 复刻 1 个任务；③ 测外观误差；④ 不成立即止 | 仿真-真机差；投入产出低；占用数据/训练时间 |
| **C13 EvalBandit ★（保留，增 WLA 日历）** | 每日 1 时段、多次取最优、调试通道 10 eps；差异：arms 为 WLA checkpoint/提交日历/T_a/K/λ/c_switch/模板；离线为主 | 高；仿真+日志；少量真机探针 | 日志/算力、调试通道；真机时段 | ① 定义 arms 与可追溯配置；② 离线 dry-run；③ 调试通道探针；④ 计分日按日历选 checkpoint；⑤ 规则快照重算 | 真机时段稀少；方差误判；规则修订；只报喜不报忧 |

### 0.012.3 归档/并入

- **C4/C8**：继续作为 SceneKeeper-DM 组件/参考，不单列。
- **C7**：双臂协调先验拆并：语料进 C1，状态进 C15；不单列在线模块。
- **C10**：并入 C16；保留服务守护/断线重连/9 项 conformance 测试为硬指标。
- **found34 结构**：不复制；其 32-task bundle 与独立任务路由只作为反例/审计对象。

## 0.013 主推方案 v4：WLA-1.0 单模型合规栈

```
                     PolicyService（每端口一实例，状态隔离）
obs(4 cams+state+lang) ─▶ C16.validate / RGB-BGR规则 / token
                       ├─▶ WLA adapter：
                       │     images: cam_left_high→head_left,
                       │             cam_left_wrist→wrist_left,
                       │             cam_right_wrist→wrist_right
                       │             cam_right_high: 先不声明；E2 测4路
                       │     state: EE xyz+rpy→xyz+rot6d, gripper, lower_body;
                       │            state_mask 标可用分量
                       │     action: WLA EE xyz+rpy+gripper+pivot→challenge ee 21D
                       ├─▶ WLA-1.0 单 checkpoint（可选 LoRA/动作专家微调）
                       │     ├─ 特征/辅助头 → C15 DST b_t（同 checkpoint 或蒸馏）
                       │     └─ 同模型采样 K 候选 → C14 选择
                       ├─▶ C11 SceneKeeper-DM：共享模式表/修复库（确定性；
                       │     用 b_t 触发；无独立在线模型）
                       ├─▶ C5 选 chunk/截断 + 180s 预算
                       └─▶ C16 安全包络/sanitize/日志/evidence → pack(action, token)

离线（不进入 get_action）：
  E1 数据/许可/版本 ─▶ C17 TCC（离线 LLM 合约/测试）─▶ C15 标签提案
  find34 live flights（CC-BY）─▶ 仅 E5/E6 诊断回放
```

### 0.013.1 接口适配契约（E2 必须先填完）

| 项 | 挑战接口 | WLA-1.0 / G1 配置 | 适配/验证 |
|---|---|---|---|
| 图像路数 | 4 路：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`，RGB `[480,640,3]` | G1 配置 3 路：`head_stereo_left`、`wrist_left`、`wrist_right`；`image_size=[336,448]` | 基线只声明 3 路并忽略右头；4 路需改 `image_roles`+微调，不能只改 key；用红/绿块测颜色通道 |
| 颜色顺序 | 官方 obs 明示 RGB | server `_decode_one_image` 假定输入 BGR 并做 BGR→RGB | 二选一：adapter 先 RGB→BGR 再喂原 server，或改 server 为不转色；必须用已知红/绿/蓝块 smoke test |
| 状态 | 43D：left/right_arm 14 + EE 12 + gripper 2 + lower_body 15 | 60D unified state；server 以 `state_mask` 标可用；G1 还需 `left_ee_6d/right_ee_6d` | `xyz+rpy`→`xyz+rot6d`；gripper/lower_body 直映；检查 `state_mask`；不把缺失 base pose 误填活性值 |
| 动作 | `ee`：左右 EE 12 + gripper 2 + pivot 7 =21；或 `joint` 23 | 54D unified action；server 输出 EE xyz+rpy、gripper、lower_body、base_command、pivot 7 | 选 `control_space=ee`；丢掉 `lower_body/base_command`，返回左右 EE+gripper+pivot；**验证 challenge `pivot` 与 WLA `pivot` 语义一致** |
| 指令 | `observation.language`，episode 级标量 | `lang` 字段 | 原样传；用 manifest phrase 测转述鲁棒性 |
| chunk | `action_chunk_size` 由 metadata 声明；每次返回 `(T_a,…)` | 默认 30 步（30fps≈1s） | 基准 T_a=8/12/15/30；先验证接口是否允许逐次截断；不允许则用固定短配置 |

### 0.013.2 单模型合规检查表（提交前逐项打勾）

- [ ] 在线 `get_action` 只调用一个 checkpoint；C15 若为独立权重，必须先并入 WLA 同一 checkpoint 或蒸馏；不得加载第二套任务模型。
- [ ] C14 候选只来自同一 WLA 的不同采样/前缀/温度，不跨模型。
- [ ] C11 只含确定性查表/规则/共享模式，不含独立神经网络；若有学习策略，先蒸馏进同一 checkpoint。
- [ ] C17 的 LLM 只在离线训练/分析环境运行，不进入提交镜像的 import 路径、不需要网络；其输出标 `source/confidence`。
- [ ] 不复制 found34 的 32 任务 bundle；不按任务加载独立权重；不保存“每任务专用模型”。
- [ ] 单 checkpoint manifest 可追溯到 WLA commit、LoRA/微调配置、数据集 revision、相机/动作映射、token 校验逻辑。
- [ ] 如有“辅助头是否算第二模型”的疑义：以书面方式向组委会确认并留存回复；未确认前按最严解释（同 checkpoint/同前向）实现。

### 0.013.3 一票否决的 Go/No-Go 门槛

- **G1（E2 WLA 适配）**：本地 Mock 5 步通过；9 项 conformance 通过；红/绿/蓝颜色 smoke 通过；3 路/4 路对比完成；目标 GPU 上 p95 ≤200ms 且 p95−p50 ≤50ms（自定目标；不达标则 K=1/T_a 降低或换底座）；N 端口并发显存与状态隔离通过。
- **G2（E9 C15）**：相位准确率 >70%，步骤进度与事件标签相关性 >0.6；不达标降级为连续进度分。
- **G3（E5 C11）**：误报 <5%，状态机回放一致率 >80%；否则退回纯确定性安全壳+无模式预测。
- **G4（E8 C14）**：K 候选净增益 >0 且不牺牲 p95；否则 K=1。
- **G5（C16）**：安全包络回放无危险动作漏检；若安全壳误杀成功动作 >2%，重调阈值而不是关闭安全。

## 0.014 实验计划 v4（E1–E10，先零真机成本）

| 编号 | 实验 | 产出/判据 | 依赖 |
|---|---|---|---|
| E1 | 数据/许可/版本审计 + 登录后补官方细则；抓 T06 官方文本、N 端口、相机布置；C17 合约 schema v0 | 32 数据集 license/revision 表；相机/状态/动作对照表；许可账本；官方/第三方/inferred 标签清单 | 无 |
| E2 | **WLA 适配 spike + 底座选型**：接口 smoke、颜色通道、3 vs 4 路、pivot 语义、p95/p95−p50、并发、24GB 微调可行性；不达标再比较 N1.7-3B / wall-oss-flow / MolmoAct-7B-D | 适配契约填完；G1 通过；WLA vs 备选打分卡；选型结论 | E1 部分 |
| E3 | C12 仿真复刻 spike（仅当 E1/E2 暴露明确缺口）；SpellRobot 字母块 | Chamfer/重投误差；no-go 则停止 | 无 |
| E4 | 变体生成器 v2：5 类泛化×每任务≥2 配额；干扰注入 | 干扰变体库；P(s'\|s,a) 转移统计 | E1 |
| E5 | SceneKeeper-DM 离线回放 + SMDP；found34 live flights 仅诊断 | 误报<5%；状态机一致率>80%（G3） | E4 |
| E6 | EvalBandit dry-run + 提交日历 + C16 CI | 每 arm trials；提交日历方差收益；9 测试全过 | E2/E1 |
| E7 | chunk/latency 校准 v3：T_a=8/12/15/30；180s 预算；延迟 jitter；干扰陈旧动作 | 每任务族 T_a/p95 表；干扰策略 | E2 |
| E8 | C14 同模型候选选择离线+在线回放（K=1/2/4；C15 重排；C16 限流） | top-1/净增益；p95；G4 | E2/E9 |
| E9 | **C15 DST 离线可行性**：WLA 特征 + 小头；C17 标签+事件标签；初训与消融 | 相位准确率>70%、步骤相关性>0.6（G2）；否则降级 | E1/E2 |
| E10 | C16 对抗与安全测试：NaN/Inf/缺失相机/token 错/超时/并发串状态/动作突变/人工干扰/低速 hold；证据化自评 | 9 测试+扩展测试；动作异常门控；安全包络回放 | E2 |

## 0.015 资源与算力估算（计划值，需 E2 实测修正）

| 项 | 估算 | 说明 |
|---|---|---|
| 数据 | 32 数据集约 169h / 32,000 episodes；约 18M 帧级样本（官方已披露口径） | 先只下合集 32；478 池按任务族抽样，不全下 |
| WLA 适配与推理基准 | 1 张 24GB GPU 可跑微调文档；推理显存/并发待测 | 官方默认配置面向单 24GB；6B 权重 + 多端口需要压测 |
| WLA 微调 | LoRA/动作专家小规模优先；32 任务全量成本待估 | 不先做从头训；先冻结 VLM 动作专家 |
| C15 信念头 | ~20–50 GPU·h（冻结特征） + E9 ~30 GPU·h | 并入 WLA 联合训练另计；避免独立权重上线 |
| C17 离线 LLM | 1 张本地 GPU × 1–2 天 | 可用开源本地模型；禁止在线 API；输出需校验 |
| C16 | 0 GPU；约 1 工程师周 CPU/日志/CI | 9 项 conformance + 扩展安全测试 |
| 真机 | 调试通道 10 eps/任务/日；计分时段每日 1 个 | 先离线，真机只做 G1/G2 后续验证与提交日历 |

## 0.016 风险与开放问题

| 风险 | 影响 | 触发/缓解 |
|---|---|---|
| WLA 32 任务成功率未知 | 高：可能不如榜前模型 | E2 先小规模真机/调试验证；预设 N1.7/MolmoAct/wall-oss 回退 |
| 6B 延迟与多端口并发 | 高：§6 可信度、180s、用户干扰 | E2 实测 p95/jitter/并发；K=1、短 T_a、共享后端批处理；C16 限流 |
| 相机/颜色/动作映射错误 | 高：红绿互换、右头缺失、pivot 语义错 | E2 颜色/动作 smoke；3 vs 4 路；manifest 锁定映射 |
| 单模型边界解释 | 高：辅助头/C11 学习表可能被认定多模型 | 同 checkpoint/蒸馏；书面询问并留档；不做 found34 式 bundle |
| 官方得分点表不可得 | 中：C15 标签质量 | T06 第三方细则有限；事件标签先行；C17 标 confidence；E9 go/no-go |
| 飞书登录墙 | 中：规则/入口信息过期 | r3 快照可用；E1 注册留档；不声称今日重取 |
| 许可证 | 中：模板无 LICENSE、数据集不全是 Apache | C16 许可证账本；不擅自再分发；found34 live 仅 eval |
| C17 幻觉/错误谓词 | 中：错误训练信号 | LLM 提案+轨迹/视觉/官方文本三重校验；低置信仅作测试 |
| 安全壳过度保守 | 中：成功率下降 | 回放调阈值；仅危险动作拦截；C16 不替策略做保守停止 |
| found34 数据/自报偏差 | 中：只 T06、非官方 | 不作为 SOTA 证据；live flights 只作诊断；不复制其结构 |
| 规则修订 | 低/中 | EvalBandit 配置可追溯、可重算；关注官方公告 |

## 0.017 来源（全部检索于 2026-12-24；标注 r3 的为前轮快照）

1. 官方榜单：https://unibot.unitree.com/leaderboard_data.json
2. 官方挑战页：https://unibot.unitree.com/challenges.html
3. 主手册（r3 2026-12-23 提取；今日 302）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
4. FAQ 文档（r3 不可匿名读；今日仍不可）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
5. 官方提交仓库：https://github.com/unitreerobotics/unibot_submission
6. 提交 README（接口/§6）：https://github.com/unitreerobotics/unibot_submission/blob/main/README.md
7. 官方 issue #1（9 项 conformance）：https://github.com/unitreerobotics/unibot_submission/issues/1
8. HF 官方合集：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
9. HF 数据集 API（478）：https://huggingface.co/api/datasets?author=unitreerobotics
10. HangCup 数据集：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
11. UnifoLM-WLA 仓库：https://github.com/unitreerobotics/UnifoLM-WLA
12. WLA-1.0-Base：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
13. WLA 微调文档：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/docs/train_action_expert_en.md
14. WLA G1 配置：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml
15. WLA Unitree action server：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/model_server/action_server_wbc_msgpack_unitree.py
16. found34 仓库：https://github.com/palontologist/unibot-muscle-memory
17. found34 模型：https://huggingface.co/palontologist/found34-muscle-memory
18. found34 live flights：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
19. T06 评分文件（第三方转述官方细则）：https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/tasks/G1_Dex1_ColorArrangement/scoring.json
20. found34 任务索引：https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/router_index.json

> 说明：3、4、7、19、20 的非官方/受限内容需在 E1 用登录态或组委会回复复核；本轮不将第三方自报成绩写成官方榜单事实。

## 0.018 本轮一句话押注

**本轮最值得押注 = 以 UnifoLM-WLA-1.0-Base 为唯一在线底座，把 C15 共享 DST 信念头并入同一 checkpoint、由 C11 SceneKeeper-DM 共用阶段/修复决策，再用 C16 合规包络与 C17 离线任务合约编译器把“单模型合规、稳定延迟、可验证标签”做成硬门槛；先执行 E2 的 WLA 适配/颜色/延迟 spike 与 E9 的 C15 消融，再决定 go/no-go。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 主题 v4（承接第 3 轮；灵感词：伦理与合规 / 大语言模型 / UniBot-V1）

> 检索日期：2026-12-24。状态文件实际承接第 3 轮（2026-12-23）；本任务提示称“第 1 轮”，若按本次任务计为第 1 轮，本文仍按“承接 r3 的增量迭代”处理，不推倒重来。
> 本轮不改变主推方向（C15 DST 信念头 + C11 SceneKeeper-DM），但给它换一个更强的官方底座，并补上“伦理与合规”对应的工程外壳与“大语言模型”对应的离线数据/合约工具。

## 一、先给结论

1. **榜单仍是冻结的 8 模型 × 32 任务**：`leaderboard_data.json` 与 r3 存档逐字节一致（44,950B，SHA-256 `a2552742af9a614370168afda0398512cf305ed11a47b8d43a4a544de07e2dfd`），MolmoAct2 仍以 29.7% 排第一。没有“新对手”或“新分数”改变判断。
2. **真正的新变量是官方开源了 UnifoLM-WLA-1.0-Base**：Unitree 自家的 6B 通才模型，Apache-2.0，2026-09-28 发布，约 2,500 小时真机数据、单模型覆盖 64 个任务，明确支持 G1 Dex1，且仓库提供单张 24GB GPU 的动作专家微调脚本。榜单 8 个模型没有一个是 WLA，这比“再发明一个推理模块”更可能直接抬高基线。
3. **数据与提交接口之间存在硬 schema 差**：HF 的 `G1_Dex1_HangCup` 抽查显示 LeRobot v3.0、30fps、4 路相机使用 `head_stereo_left/right` 与 `wrist_left/right` 命名；提交侧是 `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`，RGB、`[480,640,3]`，状态 43 维、动作 `joint` 23 维或 `ee` 21 维。更具体地，WLA 的 G1 配置只取 `head_stereo_left + wrist_left + wrist_right` 三路，忽略右头相机；其 server 还假定输入 BGR 并做 BGR→RGB，而官方 obs 明示 RGB。**这些是必须先过的工程门槛，不是论文级创新。**
4. **公开方案 `found34` 是本轮最好的“反面教材 + 侧面验证”**：它用 32-task Brain Router + 每任务 3 个 phase engram + 手写 gripper supervisor，T06 单任务真机调试最佳 100/100、最近 60/100；但审计显示大量 supervisor 是 inert/尺度失配，且 32 个任务 bundle 有“多模型”合规灰区。它同时说明：显式阶段监督确实有用（支撑 C15），但逐任务手工状态机/阈值不可靠（反对照搬，强化 C11 的“共享学得信念 + 轻量确定性安全壳”）。
5. **“伦理与合规”不是单独写安全声明，而是三件可验证的事**：单模型合规边界、慢/抖/异常动作的可信度管理、数据/许可证/版本可追溯；“大语言模型”只在离线使用（任务合约、标签提案、测试生成），不进入在线策略链路；“UniBot-V1”要求版本与 schema 锁定。

## 二、核实到的事实（证据表见产物区）

### 2.1 榜单、官网、规则

- 2026-12-24 GET `https://unibot.unitree.com/leaderboard_data.json` 返回 200，44,950 字节，SHA-256 与 r3 存档完全一致；8 模型、32 任务，榜首 MolmoAct2 29.7% / 平均步骤分 39.0 / 平均时长 44.02s。
- 官网 `challenges.html` 本轮 200 可取（42KB 真页）；主手册飞书链接本轮 302 跳登录，第二 FAQ 文档仍不可匿名读。**因此 r3 提取的手册条款继续有效**（32 任务、每任务 10 次真机、5 类泛化各 2 次、180 秒上限、失败仍计关键步骤分、排名成功率→步骤分→提交时间、多次提交取最优、每日一个测试时段、仅通才模型、不得混合多模型、只改 `example_policy.py`），但不能声称今天重新拿到了全文。末轮仍需登录后复核每任务得分点表、N 台机器人数与相机物理布置。
- 官方提交仓库 `unitreerobotics/unibot_submission` 仍 2 commits（最新 `edd0a1c9`，pushed 2026-08-21），7 stars、7 forks、**无 LICENSE**；issue #1（2026-12-22 创建，0 评论）给出 9 个 conformance 测试：metadata schema、观测形状、动作 schema、WebSocket 往返、token、超时等。它可以直接成为 C16 的 CI 起点，但“9/9 通过”不等于安全或合规。
- 官方 README §6 是本轮把合规转成技术指标的锚点：评测会记录每次 `get_action` 的延迟与内容，**延迟变异性/统计规律性可能影响结果可信度**；参与者应保持每步延迟稳定、动作 well-formed、避免异常离群值和交互不规则。r3 只知道“延迟要稳”，现在可以把它写成 p50/p95/p99、jitter、动作幅值/跳变/NaN/重复率等可测指标。

### 2.2 数据集与许可证

- 官方合集仍 32 个 `G1_Dex1_*` 数据集；`author=unitreerobotics` 的 HF 数据集总数仍 478，其中 217 个在 2026-12 更新，最新可见 2026-12-18 的 `unitree_pingpong_datasets`。
- 抽查 `unitreerobotics/G1_Dex1_HangCup`：`license=apache-2.0`，LeRobot `v3.0`，1043 episodes，194,564 frames，30fps，4 路相机 `head_stereo_left/right`、`wrist_left/right`。其余 31 个数据集的许可证/版本尚未逐个核实，不能把“一个 Apache-2.0”外推成“32 个都 Apache-2.0”。
- `found34` 的公开真机失败数据 `palontologist/found34-unibot-live-flights` 为 CC-BY-4.0、31 episodes，可作为“真实评测分布上的诊断/回放”来源；是否允许用于训练、是否算第三方数据，需按比赛规则与归属要求另行确认。**默认先只做评测，不做训练。**
- 官方模板仓库无 LICENSE；使用/ fork 时保留版权与来源说明，不把“无许可证”误读为“随便再分发”。WLA 为 Apache-2.0，found34 仓库与模型为 MIT，live flights 为 CC-BY-4.0：三种来源要在 C16 的许可证账本里分开记录。

### 2.3 WLA 的关键细节

- `unitreerobotics/UnifoLM-WLA`（Apache-2.0，2026-09-11 创建，2026-09-29 最后 push）与 `UnifoLM-WLA-1.0-Base`（Apache-2.0）。官方 README 明示 6B、约 2,500 小时真机数据、单模型协调 64 个桌面/全身操作任务、支持两指夹爪与多指灵巧手、强调 interaction-centric world modeling。
- G1 Dex1 配置 `unitree.yaml`：`chunk_size: 30`（30fps 下约 1 秒）、`image_size: [336,448]`、只用 3 路图（`head_stereo_left`、`wrist_left`、`wrist_right`），状态用 60 维统一布局，动作 54 维统一布局。`action_server_wbc_msgpack_unitree.py` 把 `cam_left_high` 映射到 `head_left`，输出绝对 EE xyz+rpy、夹爪、`lower_body`、`base_command`、`pivot`（7 维）；它**不读取 `cam_right_high`**，且假定输入 BGR。
- 官方微调文档提供两种路径：冻结 VLM、只训 action expert/robot-state projector（单张 24GB GPU），以及 LoRA（VLM 冻结、action expert 做 LoRA）。这比“从零训 6B”现实得多，但 32 任务全量微调仍需自测显存、吞吐与多端口并发。
- **重要限制**：官方未公布 WLA 在 UniBot 32 任务上的成功率；也未证明其 60D 状态/54D 动作、`pivot` 7 维与挑战接口逐项等价。WLA 是“最值得做 E2 适配 spike 的候选”，不是“已证实的答案”。

### 2.4 公开方案 found34 与 T06 评分细则

- `palontologist/unibot-muscle-memory`（MIT）和 HF `palontologist/found34-muscle-memory`（MIT）自报：32-task Brain Router、每任务 3 个 phase engram、gripper supervisor、ColorArrangement 视觉伺服；公开 live flights 中 T06 最佳 100/100，最近 60/100。**这是第三方自报，不是官方榜单成绩。**
- 仓库 `scoring.json` 对 T06 标注“official scoring rubric supplied by organizers 2026-12-22”，3 个有序阶段：红块放最右 30 分、绿块放中间 30 分、黄块放最左 40 分；其余任务的 scoring 文件写明 `inferred: true`，是推断而非官方。注意它不是官方发布页面，需登录/官方复核；但它至少提供了一个“步骤分确实按有序阶段累计”的具体样本。
- 其 manifest 每个任务含 10 条 phrase（含 5 条左右模板化转述 + 任务名 + 子阶段指令），并给出难度/手别/抓取周期等统计。**这修正了 r3 的一个信息缺口：训练数据自带多条指令转述，C6 的“从零做 paraphrase 增强”价值下降，改为“留出转述鲁棒性评测 + 覆盖官方措辞”。**
- 审计文档显示：25/32 任务有 flight data、7 个没有；多个 supervisor 为 inert 或夹爪宽度标定失配。它支持“阶段/接触监督有用”，但反驳“用每任务手写阈值/每任务单独模型”。另外，32 个独立任务 bundle 是否触碰“不得混合多个模型”的规则灰区，**不能靠自述 MIT 许可解决，需按手册和组委会解释处理**；我们不复制该结构。

### 2.5 T06 细节带来的工程启示

- T06 的 30/30/40 说明：即使任务失败，已完成的阶段仍可能拿到部分步骤分；因此“早失败后快速恢复/重试”有价值，C11 的修复动作收益上修仍成立。
- `scoring.json` 的 note 明确说 runtime 状态只是 heuristic，**视觉确认飞行帧才是 ground truth**。这直接支持 C16 的“证据化自评”：不要让模型/规则自己给自己打分，要用可复核的观测证据和阶段谓词。
- 由于官方 31 个任务的细则仍不可得，C17 生成的阶段/谓词必须带 `source` 与 `confidence`，并把“官方/第三方/推断”分开；不能把 `inferred` 的分数当成训练真值。

## 三、灵感词翻译

- **伦理与合规 → 三个工程约束，而不是一篇伦理声明。**
  1. **单模型合规**：在线只允许一个 checkpoint。C15 的信念头必须作为同一权重的辅助头/蒸馏进 WLA，不另起在线分类器；C14 的 K 候选必须来自同一模型的采样；found34 那种 32 个任务 bundle 不能照搬；所有异常检测/安全壳尽量用确定性规则或同一模型内部特征。离线阶段用 LLM/标注工具不属于在线多模型，但要留档。
  2. **可信度/安全**：把 §6 的“延迟稳定、动作规律、交互不异常”做成可观测指标：p95/p99、jitter、动作增量、速度/加速度上限、NaN/Inf、突变、重复、无进展；遇到人工干扰或异常时优先“稳定 hold/受控撤回/安全停机”，而不是输出更激进的动作。参与者原因造成的中断不补测，因此服务要多端口状态隔离、断线重连、超时保护。
  3. **证据与许可**：每个提交/每个实验记录模型 hash、数据集 revision、相机/动作映射、配置、许可证；评分/自评要能回到图像或状态证据；不把 heuristic 当 ground truth。许可证账本覆盖 WLA Apache-2.0、found34 MIT、live flights CC-BY-4.0、模板仓库无 LICENSE、32 数据集逐个核实。
- **大语言模型 → 只做离线“任务合约编译器”（C17），不做在线大脑。**
  - 在线调用外部 LLM 会同时带来“多模型合规”“延迟/抖动”“隐私/网络”“输出不可复现”四重问题，且挑战明确要求单模型与稳定交互；因此禁止进入 `get_action` 路径。
  - 离线可以把任务名、数据集自带 phrase、演示轨迹、T06 官方细则、手册文字编译成结构化“任务合约”：对象/目标、有序阶段、关键步骤、成功/失败谓词、安全不变量、测试用例。它给 C15 供标签提案、给 C11 供模式/修复约束、给 C16 供 conformance 测试、给 C6 供留出转述集。LLM 输出是假设，必须用轨迹/视觉/官方文本验证，且不把生成结果当真实标签直接训练。
- **UniBot-V1 → 版本与 schema 锁定。**
  - 锁：提交 README 版本/commit、HF 数据集 revision、LeRobot 版本、WLA commit/config、相机映射表、状态/动作 encoder、leaderboard 快照 hash。
  - 特别要锁“颜色通道”：官方 obs 是 RGB，WLA server 假定 BGR；如果直接套 server，红绿会互换，T06/ColorArrangement 这种任务会系统性失败。这个 bug 比模型结构更致命，必须在 E2 的首个 smoke test 里用已知颜色块验证。
  - 还要锁“右头相机”：WLA G1 配置只吃 3 路；若坚持用官方 4 路输入，需要改 `image_roles` 并重新训练/微调，不能只改 key 名。

## 四、对 v4 清单的修剪（v5）

**不推倒重来：C15 仍是主推；C11/C5/C14 是它的下游；C1–C3/C9/C12/C13 保留但重新排序。本轮新增 C16、C17；C10 并入 C16；C6 降权；C3 降为候选。**

- **+C16 Compliance-by-Construction PolicyService（合规即构造，P0 必做，非性能主推）**：吸收原 C10 的服务可靠性，增加：单 checkpoint manifest、两套动作空间二选一、token 校验、多端口状态隔离、延迟统计（p50/p95/p99/jitter）、动作离群/NaN/突变监控、安全包络、人工干扰/卡死时的安全 hold、许可证与版本账本、evidence-gated 自评、issue #1 的 9 个 conformance 测试进 CI。它是 WLA 6B 上线的前提，不是论文卖点。
- **+C17 Task Contract Compiler（离线 LLM，低成本候选）**：把 32 任务编译成结构化合约/阶段谓词/测试；不进入在线策略。它解决“官方得分点不可得 + 手工状态机不可扩展 + found34 每任务阈值脆弱”的共同瓶颈。若 E1/E9 证明合约质量不足，它只留在测试生成，不强行喂给 C15。
- **C15 ↑（主推，改底座）**：从“VLA 视觉主干 + 外挂头”升级为“WLA-1.0 单 checkpoint 内共享 DST 辅助头/同一模型特征上的小头”，标签源从“纯手工事件”升级为“C17 合约提案 + 轨迹事件 + T06 官方细则对齐”。仍是零真机 E9 可 go/no-go。
- **C11 ↑（SceneKeeper-DM）**：保留 TOD 五层/SMDP；把 found34 的教训写进设计：**不采用逐任务 gripper 阈值、不采用 32 套独立路由权重**；模式库按任务族共享，用 C15 信念触发；手写部分只保留确定性的安全包络。外部 live flights 只做 replay 诊断。
- **C5 =**：WLA 30-step（约 1s）chunk 与 4 步 flow 推理下，重点变成“chunk 长度/截断 + 延迟平滑 + 180s 预算”；时间罚仍趋零，但要把“别让 1s 的旧动作在人工干扰后继续执行”做成 C16 安全触发。
- **C14 =**：候选仍是同一 WLA 的 K 次采样/不同前缀，不跨模型；6B 下 K=4 的成本和延迟抖动必须实测，C16 设 K 上限和批处理。
- **C6 ↓**：已有数据自带多条转述，停止“大面积同义改写训练”；改为“留出转述集 + 官方措辞/任务名对齐 + LLM 生成 hard paraphrase 仅做评测”。
- **C3 ↓/候补**：LLM/RL 残差在 6B WLA 上训练成本高；仅在 E2 微调后有稳定 baseline 再考虑离线 action-expert 残差/偏好优化，不做在线 RL。
- **C9 ↓ 维持**：WLA 本身带 interaction-centric world modeling；不独立建世界模型，避免重复。
- **C1/C2/C12/C13 保留**；C1 新增 WLA 数据/原生 schema/许可证盘点；C13 增加 WLA checkpoint 的提交日历；C12 仍只在 E3 缺口出现时试。
- **归档不变**：C4/C7/C8 继续作为 SceneKeeper 组件/参考，不单列；C10 并入 C16。

## 五、主推方案 v4 的逻辑

**一句话：把 WLA-1.0 作为唯一在线模型，把 C15/C11 做成同一 checkpoint 内的小头/轻量决策层，用 C16 把合规/延迟/安全做成硬门，用 C17 离线把标签/测试做便宜。**

为什么是它：

1. **与榜单信号一致**：榜首 MolmoAct2 的优势来自显式中间监督，WLA 是官方 6B 大底座 + interaction-centric world modeling；C15 在 WLA 特征上加共享信念头，是“显式状态监督”的最便宜实现，且不违反单模型。
2. **与 found34 证据一致**：显式阶段/接触监督有用，但每任务手工阈值/独立 bundle 脆弱且有合规风险；C15 共享 + C11 学得信念 + C16 安全壳正好取其长去其短。
3. **与比赛规则一致**：步骤分按关键步骤；180s 预算富余；多次提交取最优；每日一个时段；单模型；§6 延迟/规律性。C16/C5/C13 全部围绕这些硬约束，不做“赌规则”的设计。
4. **与工程现实一致**：WLA 的 24GB 微调文档、6B 规模和 30-step chunk 使“全量从零重训”不现实；LoRA/action-expert 微调 + 冻结特征小头 + 离线 LLM 是成本可控路径。

## 六、仍未解决的问题 / 下一轮前置

1. WLA 在 32 任务上的真实成功率未知；E2 必须先做“接口 smoke test + 4 路/3 路对比 + 动作/状态/颜色通道验证 + 延迟 p95 + 并发显存”再决定是否主推。
2. 飞书主手册/FAQ 今日为登录墙；官方每任务评分细则（除第三方转述的 T06 外）未拿到；N 台机器人数、obs 相机物理布置仍未知。E1 需要注册并保存快照。
3. WLA 的 `pivot` 7 维是否与挑战接口的 `pivot` 语义一致、`cam_right_high` 是否值得改 4 路重训，尚未验证。
4. 单模型条款对“同一 checkpoint 内辅助头/蒸馏”的边界需书面确认；found34 的 32 任务是灰区案例，不应复制。
5. 所有 32 个数据集的许可证/版本未审计；found34 live flights 是否可用于训练未确认；初步只做诊断。
6. C17 的 LLM 合约会幻觉；需要以轨迹/视觉/官方文本三重证据验证；对 31 个 `inferred` 任务只给低置信标签。

## 七、检索与核验备注

- 本轮外部信息均核验于 2026-12-24，除非明确标注“r3 提取”。所有链接见产物区“来源”。
- 工具小故障：一次把 `pipe + heredoc` 拼成错误语法导致 JSON 解析失败；一次访问 found34 的 T06 scoring 漏了 `G1_Dex1_` 前缀而 404；均已在后续请求修正。没有因故障改变结论。
<!-- IDEA:END -->
