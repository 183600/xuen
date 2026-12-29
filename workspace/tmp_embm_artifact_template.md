# EMBM-EMBC 产物：混合关键性资源预算 + 移动操作 FMEA + 低磨损审计 + 在板标定

承袭第 1 轮 PR-EMBC（事件自动机 + FTO 地图 + 主动交互）、第 2 轮 ACMS-IG-EMBC（动作分块 + 材料选型 + 块验证回滚）、第 3 轮 LD-ROS-EMBC（延迟水位线 + deadline 约束）、第 4 轮 ERIM-EMBC（可靠性对数预算 + FMEA + 三级伦理审查 + 哈希链审计 + 痛点挖掘），本轮在嵌入式与移动操作约束下新增五项机制：**HI/LO 混合关键性调度 + 看门狗安全停止**、**可靠性-能量-时间三联预算（base_repose 一等升级）**、**移动操作 FMEA（out_of_reach/localization_drift → repose_base）**、**Merkle 批量锚定低磨损审计**、**在板/HIL 标定（r_k 与 WCET 保守校准）**。以下代码零第三方依赖，`python embm_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（关键模块全文，已实测）

```python
@@CODE@@
```

## 2. 关键算法细节

### (1) 混合关键性调度（定义 16 → `MixedCriticalityScheduler`）
块任务标注 `HI`（接触/安全关键：grasp/carry/place/handoff）或 `LO`（导航/探索），各有典型预算 `c_lo` 与最坏预算 `c_hi`。LO 模式下按实测执行；任一任务 `t > c_lo` 立即切 HI 模式：尚未执行的 LO 块被 shed，HI 块按 `c_hi`（可带标定安全系数）预留，单块 `t > 2·c_hi` 或累计越过 deadline 则看门狗触发 SAFE_STOP。实测（配对 MC N=5000、deadline=65、p_heavy=0.4）：非 MC HI 完成率 0.679 [0.666,0.692]、安全停止 0.321、能量 62.6；MC HI 完成率 1.000 [0.999,1.000]、安全停止 0、能量 43.0；LO 全块完成率 0.679→0.027，体现过载时主动牺牲 LO 的语义。

### (2) 可靠性-能量-时间三联预算（定义 17 → `ResourceBudgetAllocator`）
沿用 `b_k(n) = -log(1-(1-r_k)^{n_eff(n)})`，新增能量约束 `Σ(n_k e_k + rep_k e_k^rep) ≤ E_batt - E_reserve` 与时间约束 `Σ(n_k t_k + rep_k t_k^rep) ≤ D_task`；升级动作有两类：`retry: n→n+1` 与 `repose: rep:0→1`（把 r_k 提升 Δr_k，可与 retry 叠加）。贪心每轮选 `Δb/(ΔE+ΔT)` 最大的可行升级，若耗尽 `max_attempts` 仍 `usage > B=-log R_target` 则返回 `feasible=False` 并进入降级。实测（E≤105, T≤88, R_target=0.85）：三联预算分配 `approach(repose,1), grasp(repose,2), carry(2), place(2), handoff(2)`，`R=0.8562`、`usage=0.1553 ≤ B=0.1625`、`E=102.0`、`T=80.0`；第 4 轮 reliability-only 得到 `R=0.8663` 但 `E=112.0`、`T=91.0` 同时越界——说明忽略嵌入式资源预算会系统性透支。

### (3) 移动操作 FMEA 与 base_repose（定义 18 → `build_mobile_fmea` + `run_mobile_grasp_strategy`）
把握取成功条件扩展为 `in_reach ∧ grasp_ok`，在 FMEA 库新增 `out_of_reach (RPN=64)` 与 `localization_drift (RPN=84)`，缓解为 `repose_base`（能量 14、时间 10，移动基座进入可达环并重定位）；`wheel_slip` 缓解为 `degrade`。验证失败按 RPN 降序诊断：mislocalize 120 > slip 105 > overgrip 96 > localization_drift 84 > out_of_reach 64，命中即执行对应缓解，超预算 escalate。实测 100 场景（70 可达/30 不可达）：blind_retry 成功率 0.70、能量 16.0、时间 12.8、尝试 1.60；always_repose 成功率 1.00、能量 24.0、时间 18.0；FMEA+repose 成功率 1.00、能量 17.2、时间 13.4、尝试 1.30；不可达示例轨迹为 `out_of_reach → repose_base → passed=True`。

### (4) Merkle 批量锚定审计（定义 19 → `MerkleAuditSupervisor`）
每条记录含 `prev_leaf` 叶链；每 `batch_size=6` 条计算 Merkle 根，向 flash 写一个含 `prev_anchor` 链的锚点；`finalize()` 处理未满批，`verify()` 重算叶哈希、叶链、批次根、锚点链与覆盖区间。实测 50 回合 × 18 事件 = 900 条记录：naive 逐事件写 900 次 flash，Merkle 批量锚定仅 150 次（降低 83.3%）；记录篡改 18/18 检出，锚点篡改与截断也均检出；掉电最多丢失最后一个未锚定批次（≤6 条）。

### (5) 在板/HIL 标定（定义 20 → `OnDeviceCalibrator`）
用设备实测样本做保守校准：`r_hat=s/n`，`se=sqrt(r_hat(1-r_hat)/n)`，`r_cal=min(r_sim, max(0, r_hat - 1.28·se))`；WCET 取 `max(nominal, 1.10·max_sample)`。实测 5 块 × 200 次样本（仿真 0.98、真机 0.90）：校准 LCB 为 0.845/0.862/0.840/0.878/0.878；未校准 `n=[1,1,1,1,1]` 名义 `R=0.904` 但真实 `R=0.590`；校准后 `n=[3,3,2,3,3]` 校准 `R=0.855`、真实解析 `R=0.920`、MC(10000) `0.985`，`E=129.0≤130`、`T=104.0≤110`；WCET 名义 8.0 → 观测最大 10.40 → 校准 11.44。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 混合关键性调度（每回合）| O(K) | O(K) |
| 三联预算分配（每回合）| O(K·n_max) | O(K) |
| 在板标定（每块）| O(n_cal) 批量 / O(1) 流式 | O(n_cal) 或 O(1) |
| 移动 FMEA 诊断（每失败）| O(\|𝔉_k\|) | O(1) |
| base_repose 执行 | O(1) | O(1) |
| Merkle append（均摊）| O(1) | O(b) 每批 |
| Merkle finalize / verify | O(b) / O(N) | O(b) / O(1) |
| 硬伦理门（每块）| O(\|ℰ_hard\|) | O(1) |

总体由底层轨迹执行主导；三联预算、FMEA、Merkle 锚定与标定更新均为毫秒级，主要延迟风险来自 HI/LO 模式切换抖动与 R2 人工审批（沿用第 4 轮 DEFER 兜底）。

## 4. 验证方法

在工作目录（`workspace/`，与 `research.md` 同级）执行：

```bash
python embm_embc.py
```

应输出（实测通过，种子固定可复现）：

```text
[Demo 1] 混合关键性调度 + 看门狗（定义 16，配对蒙特卡洛 N=5000）
  nonmc: HI完成率=0.679 [0.666,0.692] 全块完成=0.679 HI缺失=0.321 安全停止=0.321 能量=62.6
  mc   : HI完成率=1.000 [0.999,1.000] 全块完成=0.027 HI缺失=0.000 安全停止=0.000 能量=43.0

[Demo 2] 可靠性-能量-时间三联预算 vs 第4轮可靠性-only（定义 17）
  approach  r=0.92 repose=1 attempts=1
  grasp     r=0.85 repose=1 attempts=2
  carry     r=0.88 repose=0 attempts=2
  place     r=0.90 repose=0 attempts=2
  handoff   r=0.86 repose=0 attempts=2
  三联预算: feasible=True R=0.8562 usage=0.1553<=B=0.1625 E=102.0<=105 T=80.0<=88
  第4轮 reliability-only: feasible=True R=0.8663 E=112.0 T=91.0 -> E/T 越界=True

[Demo 3] 在板/HIL 标定：域差距下 r_k 与 WCET 再校准（定义 20）
  块  仿真r  实测r_hat  校准r_lcb
  b0  0.98   0.875      0.845
  b1  0.98   0.890      0.862
  b2  0.98   0.870      0.840
  b3  0.98   0.905      0.878
  b4  0.98   0.905      0.878
  未校准: n=[1, 1, 1, 1, 1] feasible=True 名义R=0.904 真实R=0.590
  已校准: n=[3, 3, 2, 3, 3] feasible=True 校准R=0.855 真实R=0.920 E=129.0 T=104.0
  已校准 MC(独立重试, N=10000) 真实端到端成功率=0.985
  WCET 标定: nominal=8.0 observed_max=10.40 -> calibrated=11.44 (safety=1.10)

[Demo 4] 移动操作 FMEA：out_of_reach -> repose_base（定义 18）
  blind_retry   : success=0.70 能量=16.0 时间=12.8 尝试=1.60
  always_repose : success=1.00 能量=24.0 时间=18.0 尝试=1.00
  fmea_repose   : success=1.00 能量=17.2 时间=13.4 尝试=1.30
  FMEA 示例轨迹（不可达块）: [{'mode': 'out_of_reach', 'action': 'repose_base'}] passed= True

[Demo 5] Merkle 批量锚定审计：低磨损 + 篡改检测（定义 19）
  写次数: naive=900 merkle=150 降低=83.3%
  记录篡改检出: 18/18 锚点篡改检出=True 截断检出=True

[Demo 6] 端到端：硬伦理门 + FMEA + 审计（定义 21）
  未同意人体近旁: BLOCK (hard rule E1)
  已同意低速脆弱物: ACT (preflight ok)
  抓取: passed=True attempts=2 energy=34 mitigations=[{'mode': 'out_of_reach', 'action': 'repose_base'}]
  审计条数=4 flash写=1 verify=True
```

消融/对照建议：A1 去混合关键性；A2 去能量/时间约束（退化为第 4 轮 reliability-only）；A3 去 base_repose（盲重试）；A4 去 Merkle 批量锚定（逐事件写 flash）；A5 去在板标定（用仿真先验）；A6 去看门狗；A7 去硬伦理门。比较 HI 完成率（含 95% CI）、SAFE_STOP 率、能量与储备保持、时间、抓取成功率、flash 写次数、篡改检出率与端到端可靠度校准。

## 5. 本轮结论一句话

把嵌入式实时系统的混合关键性双预算、能量/时间/可靠性三联分配、移动操作基座-机械臂耦合 FMEA、Merkle 低磨损审计与在板标定编译进同一「可信块生命周期」，使控制器在真实移动操作平台上从「能干活、抗延迟、可审计」进一步进化为「过载先保关键、重试算能量、失效查基座、审计省 flash、先验靠实测」的嵌入式可信协作者。
