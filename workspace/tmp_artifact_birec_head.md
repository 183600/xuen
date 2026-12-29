# BiRec-EMBC 产物：双臂失败恢复块级控制器（失效锥回滚 + 恢复选项库 + 可恢复性角色分配）

承袭第 1–4 轮的 PR-EMBC / UniBot-EMBC-RD / ACMS-IG-EMBC / LD-ROS-EMBC（事件自动机 + 动作分块 + 材料选型 + 指令泛化 + 通信延迟 + 情感-关节空间控制），本轮在块级上新增三项机制：**失效锥检查点回滚**、**跨臂恢复选项库**、**可恢复性感知角色分配**。

## 1. Python 实现骨架（关键模块）

```python
__CODE_PLACEHOLDER__
```

## 2. 关键算法细节

### (1) 双臂耦合块与里程碑验证
`build_stages` 定义垂直耦合任务链：`reach_both → grasp_both → lift_both → carry_both → place_both → release_both`，每块验证谓词同时要求左右臂满足（如 `grip_L ∧ grip_R`）并带 `durability` 标记（已提交且可保留的里程碑）。耦合块在任何单臂状态不满足时不可提交。

### (2) 失败检测与分类
`FailureDetector.detect` 按优先级识别 `COLLISION / ARM_FAULT / SLIP / TIMEOUT / STALE / BLOCKED`，输出带臂别与步号的 `Failure` 签名；恢复选项选择按失败类型过滤，可扩展为多标签/置信度门控。

### (3) 失效锥回滚与事务检查点
`INVALIDATES` 给出每类失败的失效阶段集合；`CheckpointLedger.rollback_target(current_idx, failure_kind)` 找到最早被污染的已提交阶段 `j*`，回滚到 `j*` 之前的最近检查点 `d*`；若失败不破坏物理状态（`TIMEOUT/STALE`），`d*` 取最新已提交检查点而不丢进度。`commit` 仅在验证通过后写入账本，`reset_after` 丢弃回滚后缀，`restore` 恢复联合世界状态。

### (4) 恢复选项库与跨臂恢复
`build_recovery_library` 覆盖：
- `regrasp_same_arm`（SLIP，同臂重抓，成本 1.0，成功率 0.90）
- `cross_arm_assist`（SLIP，另一臂稳定协助，成本 1.3，成功率 0.95，`uses_backup_arm=True`）
- `cross_arm_takeover`（ARM_FAULT，角色交换由另一臂接管，成本 1.8，成功率 0.92，`uses_backup_arm=True`）
- `retreat_and_realign`（COLLISION）、`resync_replan`（TIMEOUT/STALE）、`ask_human`（BLOCKED）

`RecoverabilityEstimator` 对 `(failure_kind, backup_arm)` 维护 Beta 后验，`select` 以 `p̂_r - 0.15·cost_r` 评分并检查 `Pre_r` 与备份臂可用性；观测后以 `update` 在线校准。

### (5) 可恢复性感知角色分配与预算
`allocate_roles` 为耦合块保留双臂角色，为可替代阶段保留备份臂；`BiRecController` 用恢复预算 `budget` 限制重试次数，预算耗尽进入显式失败/HOLD。当前产物中 `allocate_roles` 为骨架（双臂块固定 `L,R`），完整版应结合 `RecoverabilityEstimator` 在角色映射上最大化 `p_task + λ_rec·R - λ_c·C_collab`。

### (6) 消融基线
- `LocalRollbackController`：仅回滚当前块、同臂重试，`allow_backup=False`，无跨块检查点恢复；
- `ResetToStartController`：失败即清空检查点、世界状态归零并从任务起点重做；
- 二者用于验证「跨臂恢复」与「精确回滚」的独立贡献。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 失败检测 | O(1) / 周期 | O(1) |
| 失效锥回滚定位 | O(|L|)（前缀表可 O(1)） | O(|L|) |
| 检查点提交/回滚 | O(1) 均摊 | O(|L|·|s|) |
| 恢复选项选择 | O(|ℛ|) | O(|ℛ|) |
| 角色分配 | O(3^{|S|})（`|A|=2` 可多项式） | O(|S|) |
| 双臂耦合约束检查 | O(1)/周期 | O(1) |
| 失败条件化编码 | O(d + |param_bank|) | O(d) |

总体由底层接触/轨迹执行主导，块级恢复决策开销为毫秒级。

## 4. 验证方法

```bash
PYTHONPATH=.pylibs python3 birec_embc.py
```

实测输出（2026-12-29，`numpy 2.5.4`）：

1. **失败恢复策略对比**（SLIP→COLLISION→TIMEOUT→ARM_FAULT 四连失败）：
   - `ResetToStart`：success=True，6/6 块，但 4 次恢复 `rollback_to` 全为 0（每次从起点重做）；
   - `LocalRollback`：success=False，仅通过 4/6 块——第 13 步 `ARM_FAULT` 无跨臂选项，恢复失败；
   - `BiRec`：success=True，6/6 块，恢复选项依次为 `regrasp_same_arm / retreat_and_realign / resync_replan / cross_arm_takeover`，回滚目标 `[0, 1, 1, 0]`（碰撞后仅回滚到 grasp 检查点，而非重置起点）。
2. **检查点账本映射**（idx=4 处失败）：`TIMEOUT→4`（不丢物理进度）、`COLLISION→1`、`SLIP→0`、`ResetToStart` 恒为 `0`。
3. **可恢复性后验**（初始 Beta 先验）：`regrasp_same_arm=0.821`、`cross_arm_assist=0.821`（备份臂选项被正确标记 `backup=True`）。
4. **失败条件化块编码**：`sim(grasp|SLIP, grasp|SLIP)=1.000`、`sim(grasp|SLIP, grasp|COLLISION)=0.857`、`sim(grasp|SLIP, carry|SLIP)=-0.179`，满足「同块同失败高相似、不同失败/不同块低相似」。

**消融建议**（对应实验设计 A1–A8）：无失效锥回滚（一律重置）、无事务检查点（丢耐久进度）、无可恢复性角色分配、禁用跨臂协助/接管、无失败条件化编码、无恢复预算/拉格朗日约束、无失败分类（统一恢复选项）、无幂等 goal_id/补偿动作；对比任务成功率、恢复成功率、回滚深度/重做成本、过度回滚率、跨臂恢复占比、安全违反率与留一失败类型泛化率。

## 5. 本轮结论一句话

把失败当作耦合失效锥上的事务性回滚、把双臂冗余当作可量化的恢复资源，BiRec-EMBC 用失效锥检查点回滚、跨臂恢复选项库与可恢复性感知角色分配，使双臂机器人从「失败即重试/重做」进化为「局部补偿、跨臂接续、进度可保」的自愈型块级协作者。
