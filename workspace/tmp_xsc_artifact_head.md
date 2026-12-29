# XSC-EMBC 产物：可解释步骤分块级情感控制器（解释证书 + Shapley 归因 + EVSI 主动交互 + 最小回滚）

承袭 LD-ROS-EMBC（事件时间水位线、延迟自适应块长、FTO 选材、ROS 2 QoS/Action/lifecycle）与情感-关节空间扩展（`Φ_p`、块内冗余优化、因子对照实验），本轮产物把 **步骤分（Step Score）** 与 **可解释性（Interpretability）** 落成可运行、可验证的最小系统。完整脚本位于 `workspace/xsc_embc.py`（纯标准库实现，无第三方依赖），可直接执行 `python xsc_embc.py` 复现全部自检输出。

> 说明：第 2 节嵌入的是实际运行脚本全文；第 3 节为本机实测输出；所有数值均为**合成模拟自检**，只验证不变量与预期方向，不代表真实机器人或官方赛事结果。

## 1. 总体架构与数据流

```text
事件流(带源时间戳) ──水位线重排──▶ 自动机里程碑 ──▶ 块生成 c_k
                                                    │
                    ┌───────────────────────────────┴───────────────────────────────┐
                    ▼                                                               ▼
       步骤分评分表 w^τ / 子项 φ_k                            候选块决策枚举 (material, horizon,
       \tilde s_k = clip(w·φ,0,1)                                    interaction, joint)
       s_k = g_k\tilde s_k + (1-g_k)ρ_partial\tilde s_k                      │
                    │                                                         ▼
                    │                                       约束余量 ξ / 绑定约束 b* / 被拒候选 A^rej
                    │                                       反事实增量 Δ_cf / 精确 Shapley φ (2^4=16)
                    │                                                         │
                    │                                                         ▼
                    │                                              解释证书 E_k
                    │                                                         │
                    │                              ┌──────────────────────────┼──────────────────────┐
                    │                              ▼                          ▼                      ▼
                    │                      Verify(E_k) 验证器        EVSIGate (步骤分单位)     受限自然语言渲染
                    │                              │                          │                 (模板 / LLM+逐句核验)
                    │                    失败▶禁止渲染/降级           仅 EVSI>0 且 deadline 可行才 ASK
                    ▼                                                          ▼
               步骤分账本 𝔏_T (哈希链) ◀──────── 块末对账: cal(\hat s_k) vs s_k, 更新校准器
                    │
                    └──▶ 失败时最小回滚 R_k={k} (保留已通过前缀步骤分) ──▶ 重试/次优候选
```

核心对象与职责：

| 模块 | 关键函数/类 | 作用 |
|------|-------------|------|
| 步骤分评分表 | `RUBRIC`, `raw_step_score` | 计算块级原始步骤分（progress/safety/efficiency/affect） |
| 决策因子 | `FACTORS`, `BASELINE`, `CHOICES` | 材料、块长、交互、关节配置四因子联合决策 |
| Shapley 归因 | `shapley_exact`, `shapley_mc` | 精确 16 子集枚举；跨块用蒙特卡洛置换采样 |
| 解释证书 | `Certificate`, `make_certificate`, `verify_certificate` | 绑定约束、被拒候选、反事实增量、归因、验证器 5 项检查 |
| EVSI 交互 | `prior_from_uncertainty`, `evsi_ask` | 步骤分单位的期望信息价值，含 deadline 硬约束 |
| 校准 | `ece`, `calibrate` | 线性校准 + 5-bin ECE 对账 |
| 最小回滚 | `simulate_rollback` | 对比最小回滚与全量重启的步骤分保留 |
| 对照实验 | `run_variant`, `gen_episode` | B1–B4 合成因子实验 |

## 2. 完整可运行实现（`workspace/xsc_embc.py`）

```python
