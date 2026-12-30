#!/usr/bin/env python3
"""UniBot 新循环 R1（总第 4 轮）痛点量化 + 成本-功效统计。

输入: workspace/unibot_leaderboard_2026-12-30.json（与 2026-12-30 线上 JSON 逐字节一致，
      published 2026-10-08 15:35 GMT，本轮已复核 identical）。
输出: /tmp/opencode/lean_pain_stats.out
口径提醒: per-task success_rate 非 10% 整数倍，官方聚合权重不透明；
         名义口径 = 每模型每任务 10 run（5 类泛化各 2）。所有推断按该口径的保守近似解读。
"""
import json
import math
import numpy as np

SRC = '/home/runner/work/xuen/xuen/workspace/unibot_leaderboard_2026-12-30.json'
OUT = '/tmp/opencode/lean_pain_stats.out'

d = json.load(open(SRC))
models = d['models']            # 8 entries, task_metrics: 32 each
tasks = d['tasks']              # 32 names
assert len(models) == 8 and all(len(m['task_metrics']) == 32 for m in models)

S = np.array([[tm['success_rate'] for tm in m['task_metrics']] for m in models])   # [8,32]
D = np.array([[tm['avg_duration_sec'] for tm in m['task_metrics']] for m in models])
P = np.array([[tm['step_score'] for tm in m['task_metrics']] for m in models])
names = [m['model_name'] for m in models]

lines = []
def w(s=''):
    lines.append(str(s))

w('=== 0. 复核（与第 3 轮一致才算通过） ===')
x = S.mean(axis=1)  # per-model overall (check vs avg_success_rate)
w('per-model overall from task grid: ' + ', '.join(f'{n}:{v:.2f}' for n, v in zip(names, x)))
w('declared avg_success_rate:        ' + ', '.join(f'{m["model_name"]}:{m["avg_success_rate"]}' for m in models))
# step/success collinearity
X = np.column_stack([np.ones(S.size), S.ravel()])
coef, *_ = np.linalg.lstsq(X, P.ravel(), rcond=None)
pred = X @ coef
r2 = 1 - ((P.ravel() - pred) ** 2).sum() / ((P.ravel() - P.ravel().mean()) ** 2).sum()
w(f'step = {coef[0]:.3f} + {coef[1]:.4f} x success  (R2={r2:.4f})')
ps = (P / np.maximum(S, 1e-9))
w(f'P/S ratio range: {ps.min():.3f}..{ps.max():.3f}')
w(f'duration: mean={D.mean():.2f}s min={D.min():.2f} max={D.max():.2f} P90={np.percentile(D,90):.2f}; corr(S,D)={np.corrcoef(S.ravel(), D.ravel())[0,1]:.4f}')

w()
w('=== 1. 失败质量（痛点 P0：~75% 的 run 失败，且逐任务均匀困难） ===')
w(f'8 模型 × 32 任务全部单元平均成功率 = {S.mean():.2f}%  → 失败质量占 {100-S.mean():.1f}%')
pt_mean = S.mean(axis=0)
pt_oracle = S.max(axis=0)
top1 = S[0]
w(f'逐任务跨模型均值: min={pt_mean.min():.2f}%({tasks[int(pt_mean.argmin())]}) max={pt_mean.max():.2f}%({tasks[int(pt_mean.argmax())]})')
w(f'没有任何任务跨模型均值 ≥ 30%（最高 {pt_mean.max():.2f}%）→ 不存在"速赢任务族"')
for th in (20, 25, 30):
    w(f'  跨模型均值 <{th}% 的任务数: {(pt_mean < th).sum()}/32')
w(f'逐任务 oracle(8 取 1) 平均 = {pt_oracle.mean():.2f}%  vs Top1 {top1.mean():.2f}%  → 上限差 {pt_oracle.mean()-top1.mean():.2f}pp')

w()
w('=== 2. 逐任务 oracle−Top1 差距 top8（任务条件化机制的目标清单） ===')
gap = pt_oracle - top1
order = np.argsort(-gap)
for i in order[:8]:
    w(f'  {tasks[i]:<24} oracle={pt_oracle[i]:5.2f} top1={top1[i]:5.2f} gap={gap[i]:+5.2f}pp  (best={names[int(S[:,i].argmax())]})')
w(f'  ... gap 中位数 {np.median(gap):.2f}pp, 总和 {gap.sum():.1f}pp/32 任务')

w()
w('=== 3. 情境泛化杠杆算术（8/10 run 属 4 类情境偏移） ===')
w('规则: 每任务 10 run = 位置/干扰物/背景/未见物品/人为干扰 各 2 → 情境偏移 run 占 80%')
w('若 nominal 成功率 f0、情境 run 比 nominal 低 g pp，则 overall = f0 − 0.8·g')
for f0 in (0.35, 0.40):
    for g in (0.15, 0.10, 0.05, 0.0):
        w(f'  f0={f0:.0%}, g={g:.0%} → overall={f0-0.8*g:.1%}')
w('  即: 把情境 gap 从 15pp 收到 5pp ⇒ overall +8pp; 收到 0 ⇒ +12pp —— 单一机制达到 MDE 可见量级')

w()
w('=== 4. 模型×任务交互复核（机制应作用于"交互残差"） ===')
C = np.corrcoef(S)
iu = np.triu_indices(8, 1)
w(f'跨模型逐任务相关: mean={C[iu].mean():.3f} range=[{C[iu].min():.3f},{C[iu].max():.3f}]')
gm, gt = S.mean(axis=0), S.mean(axis=1)
ss_task = ((pt_mean - S.mean()) ** 2).sum() * 8
ss_model = ((gt - S.mean()) ** 2).sum() * 32
ss_tot = ((S - S.mean()) ** 2).sum()
w(f'二因子方差分解: task={ss_task/ss_tot:.1%} model={ss_model/ss_tot:.1%} interaction+noise={1-ss_task/ss_tot-ss_model/ss_tot:.1%}')

w()
w('=== 5. 成本-功效换算（LEAN → 配对 run 数 → MDE） ===')
w('配对二值 MDE = 2.8016*sqrt(2*p(1-p)*(1-rho)/n), p=0.27 (贴近当前头部水平)')
p = 0.27
for n in (320, 640, 1280, 2560):
    row = [f'n={n:>5}: '] + [f'rho={r}: {2.8016*math.sqrt(2*p*(1-p)*(1-r)/n)*100:4.1f}pp' for r in (0.0, 0.4, 0.7)]
    w('  ' + '  '.join(row))
w('  → 算力若使可负担配对 run 数翻倍，MDE 缩至 1/√2；4 倍 → 一半。省钱=统计功效。')

w()
w('=== 6. 部署经济学常数（官方 README §5/§6 + web_policy.py） ===')
raw = 640*480*3
w(f'单帧原始 {raw/1e6:.2f}MB; 4 视角/次调用 {4*raw/1e6:.2f}MB; 2 次/s ≈ {8*raw/1e6:.1f}MB/s')
w(f'JPEG q95(4:4:4) 经验压缩 ~10-20x; 4 视角 JPEG 后估计 ~{4*raw/1e6/15:.2f}MB/次')
rs = 240*320*3
w(f'resize 240×320: 4 视角原始 {4*rs/1e6:.2f}MB/次; JPEG q95 后估计 ~{4*rs/1e6/15:.2f}MB/次')
w('模型显存(近似, 推理 fp16≈2B/参数, fp8≈1B/参数): 8B→16/8GB, 4B→8/4GB, 32B→64/32GB')
w('N=3 端口 Approach 1(每端口独立进程): fp16-8B×3=48GB(1×A10080 或 3×24G); fp8-4B×3=12GB(单 4090 余量)')
w('官方 §6: 每步延迟与其波动、动作统计规律会被记录并可能与成绩一并公示 → 低方差推理本身是计分相关资产')

open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
