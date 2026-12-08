"""Sample the archived H2 queue probe at every rising ap_clk edge."""
import json
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:3])
stage = 'gatherQueryTile_U0' if len(sys.argv)>3 and sys.argv[3]=='B' else 'packQueryTile_U0'
top = '/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d'
q = top + '/grp_run_fu_161/grp_runController_fu_106/grp_runQueryTile_fu_142'
paths = {
    'clk': top + '/ap_clk', 'top_start': top + '/ap_start',
    'top_ready': top + '/ap_ready',
    'top_done': top + '/ap_done', 'tile_start': q + '/ap_start',
    'tile_done': q + '/ap_done', 'tile_rst': q + '/ap_rst',
    'fifo_count': q + '/output1_num_data_valid',
    'fifo_full_n': q + '/output1_full_n',
    'fifo_empty_n': q + '/output1_empty_n',
    'worker_start': q + '/runQueryBlock_1_U0/ap_start',
    'worker_done': q + '/runQueryBlock_1_U0/ap_done',
    'packer_start': q + '/' + stage + '/ap_start',
    'packer_done': q + '/' + stage + '/ap_done',
    'write': q + '/runQueryBlock_1_U0/output1_write',
    'read': q + '/' + stage + '/output1_read',
    'fifo_reset': q + '/output1_U/reset',
    'fifo_count_port': q + '/output1_U/if_num_data_valid',
}
scope, ids, values = [], {}, {}
events = {key: [] for key in paths if key not in ('clk','fifo_count','fifo_count_port')}
occupancy = []
header, time_ps, first_edge, last_clk = True, 0, None, 'x'
last_level = {}
samples = {}

def value(key): return values.get(ids.get(key,''), 'x')
def number(key):
    bits = value(key)
    return int(bits, 2) if bits and all(c in '01' for c in bits) else None

def sample(t):
    global first_edge, last_clk
    clk = value('clk')
    if clk == '1' and last_clk == '0':
        if first_edge is None: first_edge = t
        cycle = (t-first_edge)//10000
        count = number('fifo_count')
        if count is not None and (not occupancy or count != occupancy[-1][1]):
            occupancy.append([cycle, count])
        samples[cycle] = {'count':count, 'full_n':value('fifo_full_n'),
                          'empty_n':value('fifo_empty_n'), 'rst':value('fifo_reset'),
                          'tile_rst':value('tile_rst')}
        for key in events:
            current = value(key)
            if key == 'write':
                if current == '1' and value('fifo_full_n') == '1': events[key].append(cycle)
            elif key == 'read':
                if current == '1' and value('fifo_empty_n') == '1': events[key].append(cycle)
            elif current == '1' and last_level.get(key) != '1':
                events[key].append(cycle)
            last_level[key] = current
    last_clk = clk

with source.open(encoding='ascii', errors='replace') as stream:
    for line in stream:
        line = line.strip()
        if header:
            if line.startswith('$scope '): scope.append(line.split()[2])
            elif line.startswith('$upscope'): scope.pop()
            elif line.startswith('$var '):
                fields = line.split()
                path = '/' + '/'.join(scope+[fields[4].split('[')[0]])
                for key, wanted in paths.items():
                    if path == wanted: ids[key] = fields[3]
            elif line.startswith('$enddefinitions'): header = False
            continue
        if not line or line.startswith('$'): continue
        if line.startswith('#'):
            sample(time_ps); time_ps=int(line[1:])
        elif line[0] in '01xXzZ': values[line[1:]]=line[0].lower()
        elif line[0] in 'bB':
            bits, code=line.split(); values[code]=bits[1:].lower()
sample(time_ps)
missing=(set(paths)-{'top_ready'})-set(ids)
if missing: raise SystemExit('missing signals '+repr(missing))
origin=events['top_start'][0]
for key in events: events[key]=[x-origin for x in events[key]]
occupancy=[[x-origin,n] for x,n in occupancy]
samples={x-origin:v for x,v in samples.items()}
tail_writes=[x for x in events['write'] if x>20000]
checkpoints={
    'eighth_tail_write':tail_writes[7],
    'first_top_done':events['top_done'][0],
    'last_tile_done':events['tile_done'][-1] if events['tile_done'] else None,
    'last_top_done':events['top_done'][-1],
}
if len(events['top_start'])>1:
    checkpoints['second_top_start']=events['top_start'][1]
if len(events['top_done'])>1:
    checkpoints['second_top_done']=events['top_done'][1]
for index, cycle in enumerate(events['tile_start']):
    checkpoints[f'tile_{index+1}_start']=cycle
for index, cycle in enumerate(events['tile_done']):
    checkpoints[f'tile_{index+1}_done']=cycle
result={'signal_ids':ids, 'events':events, 'occupancy_changes':occupancy,
        'checkpoints':{k:{'cycle':v,'sample':samples.get(v),
                          'next_sample':samples.get(v+1)} for k,v in checkpoints.items()}}
target.write_text(json.dumps(result,indent=2),encoding='utf-8')
print('tile starts',events['tile_start'],'tile dones',events['tile_done'])
print('worker starts',events['worker_start'],'worker dones',events['worker_done'])
print('packer starts',events['packer_start'],'packer dones',events['packer_done'])
print('writes',len(events['write']),'reads',len(events['read']),'tail writes',len(tail_writes))
print('top starts',events['top_start'],'top dones',events['top_done'])
print('top ready',events['top_ready'])
print('resets',events['fifo_reset'],'tile resets',events['tile_rst'])
print('checkpoints',json.dumps(result['checkpoints']))
