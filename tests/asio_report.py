"""Compare a Windows ASIO run with a full replay of the same workload.

Pass the same module, input file, automation, block size and length to both
host runs. This reports measured timings, not CPU frequencies or audible gaps.
"""
import argparse
import csv
from itertools import zip_longest
import json
from math import ceil, isfinite
from pathlib import Path


def distribution(data):
    data.sort()
    n=len(data)
    return dict(p50=data[n//2],p99=data[n*99//100],p999=data[n*999//1000],maximum=data[-1])


def report(live,replay,frames,seconds,*,control=False):
    if frames<32 or seconds<1:
        raise ValueError('Invalid workload')
    def module(path):
        return json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    if control!=(replay is None):
        raise ValueError('Only a standalone control run omits the VST3 replay')
    meta=None if control else module(live)
    if not control and (meta!=module(replay) or meta['rate']!=48000):
        raise ValueError('Use the same plugin and rate for both runs')
    key='control_us' if control else 'process_us'
    over_key='control_overruns' if control else 'process_overruns'
    def pairs():
        with live.open(newline='') as audio:
            rows=csv.DictReader(audio)
            if key not in (rows.fieldnames or []):
                raise ValueError(f'Expected {key} timing column')
            if control:
                for row in rows:
                    yield row,None
            else:
                with replay.open(newline='') as offline:
                    yield from zip_longest(rows,csv.DictReader(offline))
    deadline=frames*1e6/48000.
    blocks=ceil(seconds*48000/frames)
    cycles=[]
    replay_cycles=[]
    by_cpu={}
    max_gap=0.
    long_gaps=0
    changes=0
    callback_times=[]
    elapsed=0.
    worst=[]
    misses=[]
    over=0
    callback_over=0
    flags=0
    for i,(a,b) in enumerate(pairs()):
        if a is None or i!=int(a['block']) or (not control and (b is None or i!=int(b['block']))):
            raise ValueError(f'Unmatched block {i}')
        dt=float(a['interval_us'])
        duration=float(a[key])
        callback=float(a['callback_us'])
        callback_times.append(callback)
        repeat=0. if control else float(b['process_us'])
        if not all(isfinite(x) and x>=0 for x in (dt,duration,callback,repeat)) or callback<duration:
            raise ValueError(f'Invalid timing at {i}')
        elapsed+=dt
        max_gap=max(max_gap,dt)
        long_gaps+=dt>2*deadline
        cycles.append(int(a['thread_cycles']))
        if not control:
            replay_cycles.append(int(b['thread_cycles']))
        before,after=int(a['cpu_before']),int(a['cpu_after'])
        if min(before,after)<0:
            raise ValueError(f'Invalid CPU number at {i}')
        by_cpu.setdefault(before,[]).append(duration)
        moved=before!=after
        changes+=moved
        over+=duration>deadline
        callback_over+=callback>deadline
        flags+=bool(int(a['status'])&12)  # paOutputUnderflow | paOutputOverflow
        if callback>deadline or len(worst)<10 or callback>worst[-1]['callback_us']:
            entry=dict(block=i,callback_us=callback,cycles=cycles[-1],
                       cpu_before=before,cpu_after=after,cpu_changed=moved)
            entry[key]=duration
            if not control:
                entry.update(replay_us=repeat,replay_cycles=replay_cycles[-1])
            if callback>deadline and len(misses)<100:
                misses.append(entry)
            worst.append(entry)
            worst.sort(key=lambda r:r['callback_us'],reverse=True)
            del worst[10:]
    if len(cycles)!=blocks or abs(elapsed-(blocks-1)*deadline)>blocks*deadline*.02:
        raise ValueError('Incomplete workload or wrong block size')
    per_cpu={cpu:{'blocks':len(times),'over_500us':sum(t>500 for t in times),
                  over_key:sum(t>deadline for t in times),key:distribution(times)}
             for cpu,times in sorted(by_cpu.items())}
    result=dict(workload='control' if control else 'vst3',frames=frames,blocks=blocks,
                elapsed_s=round(elapsed/1e6,3),callback_overruns=callback_over,
                callback_us=distribution(callback_times),per_cpu=per_cpu,
                max_gap_us=max_gap,gaps_over_2_blocks=long_gaps,xruns_reported=flags,
                thread_cycles=distribution(cycles),slowest_callbacks=worst,first_100_misses=misses)
    result[over_key]=over
    result[key]=distribution([t for ts in by_cpu.values() for t in ts])
    result['cpu_changes_in_control' if control else 'cpu_changes_in_process']=changes
    if not control:
        result.update(module=meta['path'],version=meta['version'],replay_cycles=distribution(replay_cycles))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('live',type=Path)
    parser.add_argument('replay',type=Path,nargs='?')
    parser.add_argument('--control',action='store_true',help='No VST3 or replay, only --asio-control data')
    parser.add_argument('--frames',type=int,default=64)
    parser.add_argument('--seconds',type=int,default=600)
    args=parser.parse_args()
    if args.control!=(args.replay is None):
        parser.error('Provide either a VST3 replay or --control')
    result=report(args.live,args.replay,args.frames,args.seconds,control=args.control)
    print(json.dumps(result,indent=2))
    if result['control_overruns' if args.control else 'process_overruns'] or result['callback_overruns'] or result['xruns_reported']:
        raise SystemExit(1)
