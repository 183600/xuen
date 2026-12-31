## 1. 轮次迭代中的 Python 实现增量

在 DFV-SR 产物基础上，本轮新增 `memlang_dfv_r1.py`，围绕「语言指令」与「长期记忆」实现三个关键模块：

### (1) 组合式指令解析与约束接地（代理实现）

```python
SPLIT_SPECS = {  # split: (familiarity, novelty, clauses)
    "seen_comp": (1.0, 0.0, 1),
    "unseen_comp": (0.5, 1.0, 1),
    "paraphrase": (0.5, 0.5, 1),
    "long_horizon": (0.5, 0.5, 3),
}

def parse_success_prob(cfg, split):
    famili, novel, clauses = SPLIT_SPECS[split]
    if cfg["compositional"]:
        base = 0.56 + 0.10 * famili - 0.05 * novel - 0.03 * (clauses - 1)
    else:  # flat CLIP sentence embedding baseline
        base = 0.45 + (0.03 if cfg.get("flat_language") else 0.0)
        base -= 0.04 * novel + 0.04 * (clauses - 1)
    if cfg.get("procedural_memory"):
        base += 0.05 * famili + 0.015 * (1.0 - famili)
    if cfg.get("semantic_memory"):
        base += 0.05 * famili + 0.015 * (1.0 - famili)
    if not cfg.get("consolidation", True):
        base -= 0.04 * (0.4 + novel)
    ...
    return succ, constraint_satisfaction
```

### (2) 三层长期记忆与观察优先冲突消解

```python
def simulate_memory(cfg, seed):
    # store: obj -> (loc, last_seen_session)
    store, fifo = {}, []
    for s in range(N_SESSIONS):
        # 会话间漂移：20% 物体搬迁
        if s > 0:
            for obj in rng.sample(sorted(world), int(RELOCATE_FRAC * N_OBJ)):
                world[obj] = rng.choice([l for l in locs if l != world[obj]])
        visible = {o: (rng.random() < VISIBLE_FRAC) for o in world}

        if memory_enabled:
            for o in world:
                if not visible[o]:
                    continue
                if o not in store:          # 写入 / 有界容量 FIFO 淘汰
                    if capacity is not None and len(store) >= capacity:
                        store.pop(fifo.pop(0), None)
                    store[o] = (world[o], s)
                    if capacity is not None:
                        fifo.append(o)
                elif obs_dom:               # 观察优先：当前感知覆盖旧记忆
                    store[o] = (world[o], s)
        for _ in range(QUERIES_PER_SESSION):
            obj = rng.choice(sorted(world))
            if not memory_enabled:
                success if visible[obj] else search(SEARCH_SUCCESS)
            elif visible[obj] and obs_dom:
                success                    # 观测权威，过期错误为 0
            elif obj not in store:
                abstain_and_search()
            else:
                loc, last_seen = store[obj]
                conf = math.exp(-(s - last_seen) / TAU_SESSIONS) if temporal else 1.0
                if conf < CONF_MIN:        # 时效衰减 -> 不确定则主动搜索
                    abstain_and_search()
                else:
                    answer(loc)            # 若错误则计入 stale_error
```

### (3) 记忆容量与 ANN 检索延迟模型

```python
def retrieval_sweep():
    for M in (100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000):
        exact_ms = 0.5 + 2.2e-6 * M                 # 线性扫描 O(M d)
        ann_ms = 0.8 + 0.18 * math.log2(max(M, 2))  # ANN 对数索引
        recall = 0.995 if M <= 10_000 else (0.985 if M <= 100_000
                 else (0.970 if M <= 1_000_000 else 0.945))
        # storage = M * 512 * 2 bytes; ann_ok = ann_ms <= 15ms
```

### (4) 路线图 S4 门控与事件触发开销摊薄

```python
def roadmap_s4_check(rows, mem_rows):
    H_STEPS = 50
    event_full = 0.25 + 0.8 + 0.18 * math.log2(10_000)  # 指令解析+ANN 检索=3.44ms
    lat_dfv = 14.5
    lat_full = 14.5 + event_full / H_STEPS             # 控制步摊薄后 14.57ms
    ok = (ifs_macro >= 0.65 and mem_success >= 0.75 and lat <= 15.0)
```

## 2. 更新后的复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 组合指令解析（事件触发） | O(L·d_lang² + n·d) | O(L·d_lang) |
| 指代接地与约束检查 | O(n·\|O\|·d + m·H) | O(n·d + \|O\|·d) |
| 记忆检索（精确 / ANN） | O(\|M\|·d) / O(log\|M\|·d·k_m) | O(\|M\|·d) |
| 记忆交叉注意力（top-k_m） | O(k_m·d²) 或低秩 O(k_m·d·r) | O(k_m·d + d·r) |
| 情景写入与新颖性门控 | O(d²) | O(d) |
| 周期整合/淘汰 | 摊薄 O(B_c·d²) | O(C_mem·d) |
| **在线控制步（摊薄后）** | **O((N+kρN)d + H d² + M d + k_m d r)** | **O(N+MρN+E d_adapt+\|M\|d)** |

典型设置：MoFE 基础控制步 14.5ms；指令解析 + ANN@10k 记忆单次事件 3.44ms，摊薄到 H=50 个控制步后仅 +0.069ms，总计 14.57ms < 15ms；记忆规模从 10^2 增至 10^7 时 ANN 检索从 2.00ms 增至 4.99ms（精确扫描在 10^7 时需 22.50ms，超预算）。

## 3. 验证结果

运行命令：

```bash
cd /home/runner/work/xuen/xuen/workspace
PYTHONPATH=.pylibs python3 memlang_dfv_r1.py
```

固定种子 `SEED=20261230`，结果如下。

### 3.1 组合式指令跟随（每 split 4000 次 Monte-Carlo）

| Policy | Seen | Unseen | Paraphrase | Long(3-clause) | IFS-Macro | C-Seen | C-Long |
|--------|------|--------|------------|----------------|-----------|--------|--------|
| B1 DFV-SR（无语言解析） | 0.340 | 0.287 | 0.314 | 0.210 | 0.296 | 0.369 | 0.368 |
| B2 + 扁平 CLIP 指令嵌入 | 0.386 | 0.329 | 0.358 | 0.245 | 0.338 | 0.369 | 0.368 |
| B3 MemLang w/o 长期记忆 | 0.671 | 0.518 | 0.557 | 0.458 | 0.567 | 0.702 | 0.509 |
| B4 MemLang w/o 记忆整合 | 0.781 | 0.532 | 0.603 | 0.505 | 0.628 | 0.763 | 0.548 |
| B5 MemLang w/o 观察优先 | 0.799 | 0.574 | 0.636 | 0.539 | 0.658 | 0.651 | 0.414 |
| B6 MemLang w/o 时效衰减 | 0.799 | 0.590 | 0.643 | 0.547 | 0.665 | 0.763 | 0.548 |
| **B7 MemLang Full** | **0.799** | **0.621** | **0.658** | **0.564** | **0.679** | **0.763** | **0.548** |
| B8 MemLang 随机检索 | 0.727 | 0.526 | 0.565 | 0.466 | 0.592 | 0.763 | 0.548 |

### 3.2 跨会话长期记忆（16 物体 × 6 会话 × 24 查询，30 种子平均）

| Policy | TaskSucc | Recall | StaleErr | Abstain | Entries |
|--------|----------|--------|----------|---------|---------|
| DFV-SR（无记忆） | 0.632 | 0.508 | 0.000 | 0.492 | 0.0 |
| MemLang w/o 整合（cap=8 FIFO） | 0.671 | 0.553 | 0.014 | 0.433 | 8.0 |
| MemLang w/o 观察优先 | 0.526 | 0.402 | 0.095 | 0.502 | 15.9 |
| MemLang w/o 时效衰减 | 0.789 | 0.752 | 0.095 | 0.153 | 15.9 |
| **MemLang Full（episodic+semantic）** | **0.774** | **0.726** | **0.073** | **0.201** | **15.8** |

关键观察：

- 组合解析+长期记忆把指令跟随宏平均从 DFV-SR 的 0.296 提升到 0.679（+0.383）；unseen 组合从 0.287 提升到 0.621，长指令从 0.210 提升到 0.564。
- 无长期记忆（B3）seen=0.671/unseen=0.518，完整方案（B7）seen=0.799/unseen=0.621，说明语义/程序记忆主要补足指代与技能先验；但组合泛化仍然受解析器限制（unseen 明显低于 seen）。
- 无观察优先时，记忆任务成功从 0.774 降到 0.526，过期错误率升至 0.095；说明“当前观测覆盖旧记忆”是长期记忆安全性的关键。（无时效衰减方案任务成功率 0.789 略高，但过期错误率 0.095 显著高于完整方案的 0.073，体现“少答错/多搜索”的安全权衡。）
- 受限容量（cap=8 FIFO）无法保存全部 16 个物体，任务成功仅 0.671、条目被截断为 8；整合与容量管理是长期运行的必要条件。

### 3.3 记忆容量 vs 检索延迟（精确扫描 vs ANN）

| M | Exact(ms) | ANN(ms) | ANN ≤ 15ms | Recall@5 | Storage(MB) |
|---|-----------|---------|------------|----------|-------------|
| 10^2 | 0.50 | 2.00 | True | 0.995 | 0.1 |
| 10^3 | 0.50 | 2.59 | True | 0.995 | 1.0 |
| 10^4 | 0.52 | 3.19 | True | 0.995 | 10.2 |
| 10^5 | 0.72 | 3.79 | True | 0.985 | 102.4 |
| 10^6 | 2.70 | 4.39 | True | 0.970 | 1024.0 |
| 10^7 | 22.50 | 4.99 | True | 0.945 | 10240.0 |

### 3.4 路线图 S4 `Instructed Open-world` 门槛

S4 目标：instruction ≥ 0.65、memory_consistency ≥ 0.75、control latency ≤ 15ms（指令解析+记忆检索在指令事件触发，按 H=50 控制步摊薄：3.44ms → 0.069ms/步）。

| Variant | IFS-Macro | MemSucc | Lat(ms) | S4 Pass |
|---------|-----------|---------|---------|---------|
| DFV-SR（上一轮） | 0.296 | 0.632 | 14.50 | False |
| **MemLang-DFV Full** | **0.679** | **0.774** | **14.57** | **True** |

### 3.5 与 DFV-SR 的增量对比

| 维度 | DFV-SR（上轮） | MemLang-DFV（本轮） |
|------|----------------|----------------------|
| **语言接口** | CLIP 级全局句子相似度 | 组合解析（goal/referents/constraints）+ 指代接地 |
| **组合泛化** | 无结构化组合能力 | unseen 组合 0.621、长指令 0.564、paraphrase 0.658 |
| **经验记忆** | 仅当前会话/回放缓冲，无跨会话持久记忆 | 情景+语义+程序三层记忆，带时间戳与可靠性 |
| **过期冲突** | 无记忆即无过期问题但也无长期收益 | 观察优先 + 时效衰减 + abstain-and-search，StaleErr 0.073 |
| **容量可扩展** | MoFE 解决专家/适配器计算扩展 | 追加 ANN 检索使记忆规模对数延迟，10^7 条 4.99ms |
| **路线图** | S0-S3 达标 | 新增 S4 指令-记忆门槛并达到（代理仿真） |
| **主要风险** | 缩放律分布外失效、稀疏路由坍塌 | 错误/过期记忆被高置信复用，语言误解与感知置信失配 |

## 4. 本轮新增已知风险

- **组合解析误差在长句/否定/歧义指代上放大**：代理模型中 long-horizon 的 IFS 仅 0.564、约束满足 0.548，远低于 seen 的 0.799；需交互式澄清与确定性安全规则兜底。
- **记忆错误自我强化**：写回环节若把失败/误判标为成功，后续检索会复用并放大；需来源可靠性、置信度上限与盲测审计。
- **观察优先依赖感知置信**：深度遮挡/误检时“当前观测优先”可能污染正确记忆；需多模态置信校准与保守更新。
- **时效衰减与动态性失配**：τ_mem 固定导致快速变化场景过期、静态场景过度遗忘；需在线估计环境变化率并自适应。
- **ANN 仅提供期望对数延迟**：真实端侧索引重建、内存带宽与并发查询可能抖动；需硬件 profiling 与异步缓存/预取。
- **记忆残差可能破坏几何安全**：交叉注意力注入可能把流策略拉离可行域；需硬约束投影与残差范数上界。
- **隐私与存储安全**：长期存储场景/轨迹可能包含敏感信息或过期危险事实；需可删除机制与权限隔离。
- **S4 门槛与指标代理性**：IFS/记忆成功率由代理参数生成，真实用户语言分布与长期部署可能不同；需真实用户研究与分布外指令测试。

---
**本轮产物文件**：`memlang_dfv_r1.py`（组合指令解析代理 + 三层长期记忆仿真 + 观察优先/衰减/整合 + ANN 容量延迟扫描 + S4 路线图与消融，含完整可复现结果）
**下一轮灵感建议**：交互式澄清与指令纠错 / 记忆因果一致性与反事实回放 / 跨本体语言技能蒸馏 / 真实端侧记忆索引 profiling

**当前方案最大风险**：错误或过期的长期记忆会被语言指令高置信检索并复用，若观察优先与感知置信校准失效，系统会“自信地记错并做错”，危害大于没有记忆。
