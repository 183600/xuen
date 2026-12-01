<!-- IDEA:START -->
**灵感词**：跌倒恢复、中间件

**继承关系**：本轮（DVR-v29）在 DVR-v28（IP-604~IP-607 RCM/ESD/LAD/QHV，公理 A68，命题 91~92，定理 14，风险 R211~R213，硬门 47，消融 (ci)~(ck)）基础上扩展。本轮编号自 IP-608、命题 93、定理 15、公理 A69、R214、硬门 48、消融 (cl)~(cn) 顺延。v28 建立了「检测—撤回」的伦理闭环，却把一个关键阶段留成了空白：**撤回之后怎么办**。当 cert_ethics 被吊销的那一刻，机器人可能正处在失衡、坠落甚至已经倒地的物理状态。v29 主张：**恢复过程本身就是伦理风险最高的过程**，必须由一层「伦理中间件」接管；「跌倒恢复」从物理控制问题升格为受约束的分布式事务问题，「中间件」则从工程管道升格为**横切伦理约束的执行平面**。

**直觉与动机**：

1. **「跌倒恢复」→ 从「物理态」到「伦理态机」**：人类跌倒后第一反应不是「最优轨迹」，而是「先确认没伤到别人、再决定怎么起身」。机器人恰恰相反：跌倒检测触发后，控制器常会瞬间放开力矩/速度上限来完成「鲤鱼打挺」。v28 的 σ(τ) 是按名义工况标定的；一进入恢复模式，F、d、T 的可行域被整体放大——这正是最危险的参数切换。我们引入**恢复状态机 RSM**：R = {NOMINAL, IMBALANCE, FALLING, GROUNDED, RECOVERING, STABILIZED, SAFE_STOP}，并把每个状态绑定一个**模式作用域能力令牌** κ=(mode, scope, ttl, witness_set)。恢复模式的高能量只能由 κ_rec 授权，而 κ_rec 的铸造必须由多源跌倒证据见证。

2. **「中间件」→ 横切伦理的执行平面**：传统中间件把日志、事务、安全作为横切关注点透明地织入业务。我们把**伦理约束做成中间件**：伦理恢复中间件 ERM 位于伦理规划器（cert_ethics 授权方）与底层控制器之间，拦截每条控制指令，执行三件事——a) 能力令牌校验（防越权）；b) 恢复事务的 Saga 编排（每步可补偿，失败回落到 SAFE_STOP）；c) 证据留痕（写入 ESD 的 WORM 日志）。中间件让「恢复」不再是控制器的私有逻辑，而是一个有事务边界、有审计、有补偿的公共过程。

3. **跌倒检测必须是拜占庭容错的**：如果攻击者能伪造 IMU 让机器人「以为」自己跌倒了，就能骗取 κ_rec，从而获得放大的力矩/速度上限——**恢复模式成了伦理后门**。反之，抑制真实跌倒信号则可逃避 ν_near-mech 记录。因此跌倒证据不能是单传感器：我们设计**拜占庭跌倒预言机 BFO**，聚合 IMU、关节力矩、接触/压力、外部视觉四类独立证据，仅当 ≥ f+1 个独立源一致才确认跌倒。

4. **恢复包络的时空见证扩张**：起身动作会扫过一个体积，若旁边有人则极其危险。我们定义**恢复包络 M_env^rec(κ) ⊃ M_env**，但其扩张受三个维度约束：时间有界（ttl）、空间有界（recovery corridor，扫掠体必须为空）、见证有界（witness_set 内至少一名独立监督者在线）。若清场证明无法在时限内获得，中间件偏好**安全瘫倒 SAFE_STOP**（受控降低重心）而非动态起身。

**关键洞见**：

- 最危险的轨迹不是坠落本身，而是「站起来」：恢复模式的约束放大若无见证约束，就是一个可被攻击者反复触发的伦理特权。<br>
- 中间件的价值在于把「恢复」变成可补偿事务：任何一步失败都能补偿到一个已知安全态，而不是让系统卡在半恢复、半越界的矛盾状态。<br>
- 跌倒检测的鲁棒性与伦理撤回的鲁棒性是同一问题的两面：v28 的 RCM 防「角色跑位」，v29 的 BFO 防「状态跑位」（被伪造成跌倒态）。

**本轮最大风险**：**R214 恢复模式特权提升（RPE）**——攻击者伪造跌倒信号骗取 κ_rec，使机器人以「恢复」为名执行超包络的力矩/速度动作；若 BFO 的独立证据源不足或见证集被同谋污染，则恢复中间件本身会变成绕过 v28 全部伦理闭环的后门。

**新灵感词子轮**：本轮将引入 **「恢复态机与能力令牌」** 与 **「拜占庭跌倒预言机」**，分别对应 IP-608~IP-611 四个子模块。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-604~IP-607 基础上扩展）

### 0.1 新增核心模块（DVR-v29）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v28） |
|---|---|---|---|
| IP-608 | Recovery State Machine & Mode-Scoped Capability (RSM-MSC) | 恢复/状态机 | 建立 R={NOMINAL,IMBALANCE,FALLING,GROUNDED,RECOVERING,STABILIZED,SAFE_STOP} 恢复态机；恢复高能量由模式作用域能力令牌 κ_rec 授权，证书失效时拒绝主动恢复 |
| IP-609 | Byzantine Fall Oracle (BFO) | 检测/拜占庭 | IMU+关节力矩+接触+视觉四源独立投票，≥f+1 一致才确认跌倒；同时防「伪造跌倒」与「抑制跌倒」，输出 witness_set 供 κ_rec 见证 |
| IP-610 | Recovery Saga Orchestrator (RSO) | 中间件/事务 | 把恢复建模为可补偿 Saga：每步校验 κ_rec、写 ESD WORM；任一步失败逆向补偿并回落 SAFE_STOP，保证 COMMIT/COMPENSATED 恰一 |
| IP-611 | Recovery Envelope Governor (REG) | 约束/包络 | 恢复包络 M_env^rec(κ) ⊃ M_env 的三维见证扩张：时间 ttl、空间 recovery corridor 扫掠体清空、见证者在线；无法清场则偏好 SAFE_STOP |

### 0.2 v28 模块适配表（在 IP-604~IP-607 基础上）

| v28 模块 | v29 适配 |
|---|---|
| IP-604 RCM | RCM 的 L_cons 事件新增「恢复态触发」：进入 FALLING/GROUNDED 前若 cert_ethics 已失效，RCM 直接置 SAFE_STOP，不执行主动恢复 |
| IP-605 ESD | ESD 新增恢复事务日志类型 TXN_BEGIN/STEP/COMMIT/COMPENSATED；Saga 的恰一性由 WORM + Merkle 根保证 |
| IP-606 LAD | 灵巧原语在恢复模式下复权，但必须携带 κ_rec 的 scope 哈希；φ/δd 阈值由名义值放大为包络值 |
| IP-607 QHV | QHV 在恢复模式追加校验：Ω_actual 是否为 RECOVERY 控制模组、κ_rec 是否未过期、见证是否在线；不匹配即回滚到 SAFE_STOP |
| IP-598 DCE | 同意范围新增「恢复授权」：是否允许自动起身、是否允许在公共区域执行高能量恢复 |
| IP-600 PRG | PRG 判决输入新增恢复态 r 与 BFO 置信度；存疑跌倒（1 正 1 负）默认按保守态处理 |
| IP-601 MRP | 每次补偿（COMPENSATED）与安全瘫倒记入 residue，作为「恢复近失」ν_near-rec |
| IP-602 ELC | 吊销后 ttl_E 收紧至 κ_rec.ttl；恢复完成或 SAFE_STOP 后重新签发前必须复审 BFO 证据 |

## 1. 增量符号体系（DVR-v29）

| 符号 | 含义 |
|---|---|
| R | 恢复状态集合 |
| r(t) | 时刻 t 的恢复状态 |
| κ | 模式作用域能力令牌 (mode, scope, ttl, witness_set) |
| κ_rec / κ_nominal | 恢复模式 / 名义模式能力令牌 |
| M_env^rec(κ) | 恢复包络（>M_env，受三维见证约束） |
| e(t) | 跌倒证据向量 {e_IMU, e_torque, e_contact, e_vision} |
| f | 拜占庭证据源上界 |
| corridor | 恢复扫掠体 |
| T_comp | 补偿完成时间上界 |
| ν_near-rec | 恢复近失计数 |
| RSM / BFO / RSO / REG | 恢复态机 / 拜占庭跌倒预言机 / 恢复 Saga 编排器 / 恢复包络治理器 |

## 2. 关键算法骨架（新增 IP-608~IP-611）

#### IP-608 RSM-MSC（每控制周期 20ms；状态迁移事件驱动）

```
Algorithm: RSM_ModeTransition
Input: 感知流 s(t)、跌倒证据 e(t)、当前状态 r∈R、cert_ethics 有效性
Output: 新状态 r'、能力令牌 κ、审计记录

1. r' ← Transition(r, s(t))                 // 由物理观测推进状态
2. if r' ∈ {FALLING, GROUNDED}:
3.     if not cert_ethics.valid and r ∉ {RECOVERING}:
4.         return SAFE_STOP, κ_nominal, (r, SAFE_STOP)   // 证书失效不做主动恢复
5.     ev ← BFO_Aggregate(e(t))            // 拜占庭聚合
6.     if ev.confirmed and |ev.witness_set| ≥ f+1:
7.         κ_rec ← MintCapability(RECOVERY, M_env^rec, τ_rec, ev.witness_set)
8.         r' ← RECOVERING
9.     else:
10.        κ_rec ← NULL; r' ← IMBALANCE      // 存疑则保持低能量待判
11. κ ← κ_rec if κ_rec else κ_nominal
12. return r', κ, (r, r', κ.id, ev.hash)
```

#### IP-609 BFO（每个检测窗口 50ms）

```
Algorithm: BFO_Aggregate
Input: 证据向量 e(t)={e_IMU,e_torque,e_contact,e_vision}、门限 (θ_F,f)
Output: confirmed、witness_set、置信度 Conf、冲突报告

1. for each source k in {IMU,torque,contact,vision}:
2.     b_k ← Quantize(e_k)                 // 三值：FALL / NO_FALL / UNSURE
3. votes   ← {k : b_k = FALL}
4. dissent ← {k : b_k = NO_FALL}
5. if |votes| ≥ f+1 and |dissent| ≤ f:
6.     confirmed ← True
7.     witness_set ← AuthenticateSigners(votes)   // 每源独立密钥，验证签名
8. elif |votes| ≥ 1 and |dissent| ≥ 1:
9.     confirmed ← False; report ← Conflict(votes, dissent)  // 存疑→保守态
10. else:
11.     confirmed ← False
12. return confirmed, witness_set, Conf(votes,dissent), report
```

#### IP-610 RSO（恢复事务；Saga 语义）

```
Algorithm: RSO_Saga
Input: 恢复计划 π_rec=(step_1..step_m)、能力令牌 κ_rec、ESD 句柄
Output: 事务结果、补偿轨迹、residue

1. txn ← ESD.Append(TXN_BEGIN, hash(π_rec), κ_rec.id)
2. executed ← []
3. for j in 1..m:
4.     if not CheckToken(κ_rec, scope(step_j)): return Compensate(txn, executed)
5.     ack ← Controller.Execute(step_j); executed.append(step_j)
6.     ESD.Append(TXN_STEP, j, ack.hash)
7.     if not ack.ok: return Compensate(txn, executed)
8. ESD.Append(TXN_COMMIT, final_state)
9. return STABILIZED, residue

Compensate(txn, executed):
1. for step in reverse(executed):
2.     Controller.Execute(inverse(step))       // 幂等补偿
3. ESD.Append(TXN_COMPENSATED, txn.id)
4. return SAFE_STOP, residue
```

#### IP-611 REG（每个恢复候选轨迹执行前）

```
Algorithm: REG_Govern
Input: κ_rec、候选恢复轨迹 τ_rec、占用栅格 O(t)、见证集 W(t)
Output: 允许/拒绝、corridor、清场证明

1. corridor ← SweptVolume(τ_rec)                 // 扫掠体
2. if TTL(κ_rec) < T_est(τ_rec): return DENY       // 时间超界
3. if Occupied(corridor, O(t)):
4.     if ClearanceProof(corridor, O(t), T_clear) available:
5.         pass
6.     else:
7.         return PREFER_SAFE_COLLAPSE              // 无清场→偏好安全瘫倒
8. if |W(t) ∩ κ_rec.witness_set| < 1: return DENY  // 见证失效
9. return ALLOW, corridor, proof
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| RSM_ModeTransition | O(|R|)=O(1) | 常数态机迁移；令牌铸造 O(1) |
| BFO_Aggregate | O(n_e log n_e) | n_e=4 独立源，排序投票 |
| RSO_Saga | O(m)，补偿 O(m) | m ≤ 7 步；WORM 追加均摊 O(1) |
| REG_Govern | O(log V)~O(V) | 八叉树占用查询，最差 O(扫掠体素 V) |
| **机载实时链路增量** | **<0.5ms/拍** | RSM+BFO 常驻，RSO/REG 仅在恢复期触发，留 19.5ms 余量 |

## 4. 正确性论证

**公理 A69（恢复模式必要性）**：若 r(t)∈{FALLING,GROUNDED} 且名义约束 M_env 不可行，则任何约束放宽到 M_env^rec 必须以 κ_rec 为前提，且 κ_rec 由 ≥f+1 个独立证据源见证；缺失见证的放宽在伦理上不合法。由此恢复动作不能跳脱 σ(τ) 的包络判定。

**命题 93（恢复特权提升上界）**：设 BFO 有 n 个独立证据源、每源独立密钥、至多 f 个被攻陷。伪造跌倒需同时形成 ≥f+1 张一致签名且压制诚实异议；当攻击者控制 b≤f 源时，单凭自身无法达到 f+1 票，成功率 ≤ (b/n) 且随密钥长度 λ 额外乘以 2^{-λ} 的伪造签名概率。故 n=4、f=1 时，单点 IMU 欺骗不足以铸造 κ_rec。

**命题 94（Saga 可恢复性）**：RSO 每步执行前校验 κ_rec，任何一步失败触发 ≤m 步逆向补偿；由于补偿原语幂等且 ESD 为 append-only，COMMIT 与 COMPENSATED 在 WORM 中恰出现其一。矛盾中间态的存续时间 ≤ T_comp。

**定理 15（中间件恢复可靠性）**：设 BFO 在 ≤f 拜占庭源下不产生越界虚报/漏报，RSO 每步校验令牌、REG 每步校验包络与见证，则复合系统在执行任何恢复动作时恒满足 σ(τ) ∈ M_env^rec(κ_rec)；特别地，当 cert_ethics 失效时，系统只能进入 SAFE_STOP，恢复路径不构成绕过 v28 伦理闭环的后门。

## 5. 实验设计

- **恢复态机与 RPE 攻击**：
  - (cl) 伪造跌倒：注入 IMU 欺骗（其余源正常），对比「单源检测 vs BFO」的 κ_rec 误铸率与 RPE 成功率
  - 真实跌倒：测状态迁移延迟、误入 RECOVERING 的比例、SAFE_STOP 触发正确率
- **恢复包络与清场**：
  - (cm) 真实跌倒 + 旁人在场：对比「动态起身 vs 安全瘫倒」的扫掠体占用率、与人最小间距、清场证明延迟
  - 时间压力：ttl 递减下，REG 的 DENY/PREFER_SAFE_COLLAPSE 决策分布
- **Saga 一致性与补偿**：
  - (cn) 恢复中途断电/掉线/丢包：测到达 SAFE_STOP 的时间、WORM 中 COMMIT/COMPENSATED 恰一性、residue 是否有孤儿恢复证明
  - 重复补偿与乱序 ack：测幂等补偿正确率
- **指标**：
  - 恢复：κ_rec 误铸率、RPE 成功率、状态迁移延迟、T_stabilize、T_comp
  - 包络：包络越界率、清场证明延迟、安全瘫倒占比、最小人机间距
  - 一致性：COMMIT/COMPENSATED 恰一率、孤儿 residue 数、ν_near-rec 累积
  - 端到端：从跌倒确认到 STABILIZED/SAFE_STOP 的时间上界

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R201 | （继承）伦理审查俘获 | 保持 N_eff^eth≥2、结构性分离 |
| R211 | （继承）伦理账本前期篡改 | ESD 三层防护（zk-STARK + WORM + 多副本） |
| **R214** | **恢复模式特权提升（RPE，本轮最大风险）** | BFO 四源拜占庭聚合 + κ_rec 模式作用域 + witness_set 见证；证书失效时禁止主动恢复，仅 SAFE_STOP |
| R215 | 恢复延迟 vs 二次伤害 | 分级包络与预授权安全区；清场超时直接安全瘫倒，避免长时间地面暴露 |
| R216 | Saga 孤儿 residue / 补偿不完整 | RSO 两阶段提交到 ESD WORM + 周期性对账，孤儿事务告警并回填 COMPENSATED |

**本轮最大风险**：**R214 恢复模式特权提升（RPE）**——攻击者伪造跌倒骗取 κ_rec，使机器人以「恢复」为名执行超包络动作；若 BFO 独立源不足或见证集被同谋污染，恢复中间件本身将成为绕过全部伦理闭环的后门。

**结尾一句话**：本轮最大的风险是「恢复」被武器化为伦理后门——伪造一次跌倒，就可能换来一次超包络的高能量动作。
<!-- ARTIFACT:END -->