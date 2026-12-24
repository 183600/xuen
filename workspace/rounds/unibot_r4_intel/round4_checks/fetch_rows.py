import json, urllib.request, concurrent.futures, os, time
tasks = sorted(os.path.basename(f)[len('G1_Dex1_'):-5] for f in __import__('glob').glob('../stats/*.json'))
def get(args):
    task, off = args
    url = f"https://datasets-server.huggingface.co/rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train&offset={off}&length=40"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=25) as r:
                d = json.load(r)
            return task, off, [x['row'] for x in d.get('rows',[])]
        except Exception as e:
            time.sleep(1.5)
    return task, off, None
jobs = [(t, off) for t in tasks for off in (0, 900)]
out = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
    for task, off, rows in ex.map(get, jobs):
        out.setdefault(task, {})[off] = rows
ok = sum(1 for t in out for o in out[t] if out[t][o])
print('fetched', ok, '/', len(jobs))
json.dump(out, open('sampled_rows.json','w'))
