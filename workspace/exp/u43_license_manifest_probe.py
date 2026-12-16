#!/usr/bin/env python3
import json, urllib.request
from concurrent.futures import ThreadPoolExecutor

def get(url, timeout=45):
    return json.load(urllib.request.urlopen(url, timeout=timeout))

col=get('https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset')
ids=[it['id'] for it in col['items']]
def ds(i):
    try:
        d=get('https://huggingface.co/api/datasets/'+i)
        cd=d.get('cardData') or {}
        return i,{"license":cd.get('license'),"gated":d.get('gated'),"private":d.get('private')}
    except Exception as e:
        return i,{"error":repr(e)}
with ThreadPoolExecutor(max_workers=8) as ex:
    ds_res=dict(ex.map(ds,ids))
models=['UnifoLM-WMA-0-Base','UnifoLM-WMA-0-Dual','UnifoLM-VLM-Base','UnifoLM-VLA-Base','UnifoLM-VLA-Libero','UnifoLM-ER-1','UnifoLM-ER-Flow','UnifoLM-WLA-1.0-Base']
def md(m):
    try:
        d=get('https://huggingface.co/api/models/unitreerobotics/'+m)
        cd=d.get('cardData') or {}
        return m,{"license":cd.get('license'),"gated":d.get('gated'),"private":d.get('private')}
    except Exception as e:
        return m,{"error":repr(e)}
with ThreadPoolExecutor(max_workers=8) as ex:
    md_res=dict(ex.map(md,models))
repo=get('https://api.github.com/repos/unitreerobotics/unibot_submission')
repo_contents=[it['name'] for it in get('https://api.github.com/repos/unitreerobotics/unibot_submission/contents')]
repo_commit=get('https://api.github.com/repos/unitreerobotics/unibot_submission/commits/main')
ul=get('https://api.github.com/repos/unitreerobotics/unitree_lerobot')
ul_commit=get('https://api.github.com/repos/unitreerobotics/unitree_lerobot/commits/main')
out={"date":"2026-12-16","datasets":ds_res,"models":md_res,
 "datasets_apache_count":sum(1 for v in ds_res.values() if v.get('license')=='apache-2.0'),
 "models_apache_count":sum(1 for v in md_res.values() if v.get('license')=='apache-2.0'),
 "models_no_license":[k for k,v in md_res.items() if v.get('license') is None],
 "submission_repo":{"license_api":repo.get('license'),"root_contents":repo_contents,
   "commit":repo_commit['sha'][:12],"pushed_at":repo.get('pushed_at')},
 "unitree_lerobot":{"license_api":ul.get('license'),"stargazers":ul.get('stargazers_count'),
   "commit":ul_commit['sha'][:12],"pushed_at":ul.get('pushed_at')}}
json.dump(out,open('/home/runner/work/xuen/xuen/workspace/exp/u43_license_manifest_probe_results.json','w'),indent=1)
print(json.dumps({k:v for k,v in out.items() if k not in ('datasets','models')},indent=1))
print('datasets apache',out['datasets_apache_count'],'/',len(ds_res),'models apache',out['models_apache_count'],'/',len(md_res),'no_license',out['models_no_license'])
