import json, re, collections
SRC="/home/runner/work/xuen/xuen/workspace/exp/u43_task_semantic_map.json"
d=json.load(open(SRC))
tasks=d["tasks"]
def toks(s): return re.findall(r"[A-Za-z0-9']+", s.lower())
# 1. instruction corpus inventory
verbs=collections.Counter(); total_tokens=0
has_then=has_order=has_color=has_count=has_spatial=has_deictic=0
ordering_re=re.compile(r"\b(order|from .* to|left to right|right to left|then|first)\b")
colors=re.compile(r"\b(red|green|blue|yellow|pink|orange|purple|black|white|brown|matching)\b")
counts=re.compile(r"\b(two|three|four|five|all|each|one by one)\b")
spatial=re.compile(r"\b(left|right|front|behind|top|bottom|on|into|onto|to the|on the)\b")
deictic=re.compile(r"\b(marked spot|matching color|in front of you|first socket|right to left|right side|left side|upright)\b")
step_types=collections.Counter(); total_steps=0; total_score=0; last_is_max=0
contact_re=re.compile(r"\b(grab|pick|unplug|plug|zip|unlock|stack|fold|pour|unscrew|hang|place|put|pack|store|sort|arrange|remove|open|close|straighten|transfer|spell|lock)\b")
for t in tasks:
    desc=t["en_desc"]; st=t["steps"]
    tt=toks(desc); total_tokens+=len(tt); verbs[tt[0]]+=1
    has_then += bool(re.search(r"\bthen\b", desc.lower()))
    has_order += bool(ordering_re.search(desc.lower()))
    has_color += bool(colors.search(desc.lower()))
    has_count += bool(counts.search(desc.lower()))
    has_spatial += bool(spatial.search(desc.lower()))
    has_deictic += bool(deictic.search(desc.lower()))
    scores=[s["score"] for s in st]
    total_score += sum(scores); total_steps += len(st)
    if len(scores)>1 and scores[-1]==max(scores): last_is_max+=1
    for s in st:
        txt=s["en"].lower()
        if re.search(r"\b(grab|pick|unplug|plug|zip|unlock|unscrew|remove|open|fold|stack)\b", txt): step_types["contact_or_manip"]+=1
        elif re.search(r"\b(put|place|hang|pack|store|sort|arrange|pour|transfer|spell|lock|close|straighten)\b", txt): step_types["place_or_order"]+=1
        else: step_types["other"]+=1
# sequential words in score_steps
steps_then=sum(1 for t in tasks for s in t["steps"] if re.search(r"\b(then|after|again)\b", s["en"].lower()))
# task variants in gen
gen_keys=collections.Counter()
for t in tasks:
    g=t.get("gen") or {}
    for k in g: gen_keys[k]+=1
# slug vs dataset mapping
print(json.dumps({
 "n_tasks":len(tasks),
 "n_unique_en_desc":len(set(t["en_desc"] for t in tasks)),
 "instruction_tokens_total":total_tokens,
 "mean_tokens":round(total_tokens/len(tasks),2),
 "unique_first_verbs":len(verbs),
 "first_verbs":dict(verbs.most_common()),
 "desc_with_then":has_then,
 "desc_with_ordering_word":has_order,
 "desc_with_color":has_color,
 "desc_with_count_quantifier":has_count,
 "desc_with_spatial_rel":has_spatial,
 "desc_with_deictic_or_order_anchor":has_deictic,
 "n_score_steps_total":total_steps,
 "score_step_count_hist":dict(collections.Counter(len(t["steps"]) for t in tasks)),
 "all_total_scores_100":all(sum(s["score"] for s in t["steps"])==100 for t in tasks),
 "last_step_is_max_count":last_is_max,
 "step_semantic_type_counts":dict(step_types),
 "score_steps_with_temporal_word":steps_then,
 "gen_key_counts":dict(gen_keys),
},ensure_ascii=False,indent=1))
