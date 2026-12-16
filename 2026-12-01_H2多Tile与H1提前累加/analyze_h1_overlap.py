"""Measure first H1 PV group's PE launches and output_acc write on worker 0."""
import json
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:3])
scope, ids, values = [], {}, {}
wanted = {
    'pe_start': 'grp_runPeArray_fu_4050_ap_start_reg',
    'acc_start': 'grp_runAccumulatorColumns_fu_4016_ap_start_reg',
    'output_write': 'output_acc_we0',
}
events = {key: [] for key in wanted}
events['ap_start'] = []
events['worker1_output_write'] = []
last_signal = {key: '0' for key in events}
header, time_ps, first_edge, last_clock = True, 0, None, 'x'

def value(name): return values.get(ids.get(name, ''), 'x')

def sample(t):
    global first_edge, last_clock
    clock = value('clock')
    if clock == '1' and last_clock == '0':
        if first_edge is None: first_edge = t
        cycle = (t - first_edge) // 10000
        for name in events:
            current = value(name)
            if current == '1' and last_signal[name] != '1': events[name].append(cycle)
            last_signal[name] = current
    last_clock = clock

with source.open(encoding='ascii', errors='replace') as stream:
    for line in stream:
        line = line.strip()
        if header:
            if line.startswith('$scope '): scope.append(line.split()[2])
            elif line.startswith('$upscope'): scope.pop()
            elif line.startswith('$var '):
                fields = line.split()
                name = fields[4].split('[')[0]
                path = '/' + '/'.join(scope + [name])
                if path == '/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/ap_clk':
                    ids['clock'] = fields[3]
                if path == '/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/ap_start':
                    ids['ap_start'] = fields[3]
                if '/runQueryBlock_0_U0/' in path and 'Pipeline_VITIS_LOOP_373_33_fu_' in path:
                    for key, suffix in wanted.items():
                        if path.endswith('/' + suffix): ids[key] = fields[3]
                if '/runQueryBlock_1_U0/' in path and 'Pipeline_VITIS_LOOP_373_33_fu_' in path and path.endswith('/output_acc_we0'):
                    ids['worker1_output_write'] = fields[3]
            elif line.startswith('$enddefinitions'): header = False
            continue
        if not line or line.startswith('$'): continue
        if line.startswith('#'):
            sample(time_ps)
            time_ps = int(line[1:])
        elif line[0] in '01xXzZ': values[line[1:]] = line[0].lower()
        elif line[0] in 'bB':
            bits, code = line.split()
            values[code] = bits[1:].lower()
sample(time_ps)
missing = set(wanted) - set(ids)
if missing: raise SystemExit('Missing H1 signals: ' + repr(missing))
origin = events['ap_start'][0]
for key in events: events[key] = [x-origin for x in events[key]]
first_pe = events['pe_start'][0]
group_pe = [x for x in events['pe_start'] if first_pe <= x < first_pe+24*10]
group_acc = [x for x in events['acc_start'] if first_pe <= x < first_pe+24*10]
group_write = [x for x in events['output_write'] if first_pe <= x < first_pe+24*10+20]
result = {'first_pe': first_pe, 'first_group_pe_starts': group_pe,
          'first_group_acc_starts': group_acc,
          'first_group_output_writes': group_write,
          'last_pe_start': events['pe_start'][-1],
          'last_output_acc_write': events['output_write'][-1],
          'last_worker1_output_acc_write': events['worker1_output_write'][-1],
          'all_event_counts': {k: len(v) for k, v in events.items()}}
target.write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
