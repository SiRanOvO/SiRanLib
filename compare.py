"""Compare two SiRanLib diagnosis directories without launching the game again."""
import argparse
import json
from pathlib import Path


def timings(stage):
    return {(p['client'], label):row for p in stage['profiles'] for label,row in p['samples'].items()}


def compare(old, new):
    if any(r['issues'] or not r['runs'] or not all(x.get('complete') for x in r['runs']) for r in (old,new)):
        raise ValueError('Both reports must have completed without errors')
    if old['steam_build'] != new['steam_build'] or old['scenario'] != new['scenario']:
        raise ValueError('Different game builds, probes, languages or save fixtures')
    if [r['stage'] for r in old['runs']] != [r['stage'] for r in new['runs']]:
        raise ValueError('Launch stages do not match')
    lines = [f"Steam {new['steam_build']}，前一次 → 后一次"]
    for name in sorted(old['sha256'].keys() | new['sha256'].keys()):
        if name not in old['sha256']:
            lines.append('新增  '+name)
        elif name not in new['sha256']:
            lines.append('移除  '+name)
        elif old['sha256'][name] != new['sha256'][name]:
            lines.append('包内容变化  '+name)
    for a,b in zip(old['runs'],new['runs']):
        lines.append('重启' if a['stage']=='reload' else '启动')
        if a['memory'] and b['memory']:
            for field,label in [('peak_working_set_bytes','峰值工作集'),('private_bytes','采样最大私有内存')]:
                x,y = (max(s[field] for s in run['memory']) / 1048576 for run in (a,b))
                lines.append(f'  {label}  {x:.1f} → {y:.1f} MiB（{y-x:+.1f}）')
        left,right = timings(a),timings(b)
        for key in sorted(left.keys() & right.keys()):
            x,y = left[key],right[key]
            lines.append(f"  {key[0]} / {key[1]}  平均 {x['mean_us']/1000:.3f} → {y['mean_us']/1000:.3f} ms，"
                         f"最长 {x['max_us']/1000:.3f} → {y['max_us']/1000:.3f} ms，次数 {int(x['calls'])} → {int(y['calls'])}")
    lines.append('内存来自整个游戏进程。单次差异不能直接归因于某个 Mod。')
    return chr(10).join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path)
    parser.add_argument('after',type=Path)
    args = parser.parse_args()
    print(compare(*(json.loads((d/'diagnosis.json').read_text(encoding='utf-8')) for d in [args.before,args.after])))
