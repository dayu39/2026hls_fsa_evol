"""Extract top transaction and exact AXI output words from a replayed XSim VCD."""
import json
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:3])
prefix = '/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/'
signals = { 'ap_clk', 'ap_start', 'ap_ready', 'ap_done',
    'm_axi_o_gmem_WVALID', 'm_axi_o_gmem_WREADY', 'm_axi_o_gmem_WDATA',
    'm_axi_o_gmem_WLAST', 'm_axi_o_gmem_BVALID', 'm_axi_o_gmem_BREADY',
    'm_axi_o_gmem_AWVALID', 'm_axi_o_gmem_AWREADY',
    'm_axi_o_gmem_AWADDR', 'm_axi_o_gmem_AWLEN' }
scope, ids, values = [], {}, {}
event = {'ap_start': [], 'ap_ready': [], 'ap_done': [], 'bvalid': [], 'w': [], 'aw': [],
         'backpressure': [], 'worker1_accepted': [], 'worker1_read_accepted': []}
header, time_ps, first_edge, last_clock, last_start = True, 0, None, 'x', 'x'

def val(name):
    return values.get(ids.get(name, ''), 'x')

def integer(name):
    bits = val(name)
    return None if not bits or any(c not in '01' for c in bits) else int(bits, 2)

def sample(t):
    global first_edge, last_clock, last_start
    clock = val('ap_clk')
    if clock == '1' and last_clock == '0':
        if first_edge is None:
            first_edge = t
        cycle = (t - first_edge) // 10000
        start = val('ap_start')
        if start == '1' and last_start != '1': event['ap_start'].append(cycle)
        last_start = start
        if val('ap_ready') == '1': event['ap_ready'].append(cycle)
        if val('ap_done') == '1': event['ap_done'].append(cycle)
        if val('m_axi_o_gmem_BVALID') == '1': event['bvalid'].append(cycle)
        if val('m_axi_o_gmem_AWVALID') == '1' and val('m_axi_o_gmem_AWREADY') == '1':
            event['aw'].append({'cycle': cycle, 'address': integer('m_axi_o_gmem_AWADDR'),
                                'len': integer('m_axi_o_gmem_AWLEN')})
        if val('m_axi_o_gmem_WVALID') == '1':
            if val('m_axi_o_gmem_WREADY') == '1':
                event['w'].append({'cycle': cycle, 'data': integer('m_axi_o_gmem_WDATA'),
                                   'last': val('m_axi_o_gmem_WLAST') == '1'})
            elif val('m_axi_o_gmem_WREADY') == '0':
                event['backpressure'].append(cycle)
        if val('worker1_write') == '1' and val('worker1_full_n') == '1':
            event['worker1_accepted'].append(cycle)
        if val('worker1_read') == '1' and val('worker1_empty_n') == '1':
            event['worker1_read_accepted'].append(cycle)
    last_clock = clock

with source.open(encoding='ascii', errors='replace') as stream:
    for line in stream:
        line = line.strip()
        if header:
            if line.startswith('$scope '): scope.append(line.split()[2])
            elif line.startswith('$upscope'): scope.pop()
            elif line.startswith('$var '):
                fields = line.split()
                path = '/' + '/'.join(scope + [fields[4].split('[')[0]])
                if path.startswith(prefix) and path[len(prefix):] in signals:
                    ids[path[len(prefix):]] = fields[3]
                if '/runQueryBlock_1_U0/output1_write' in path and path.endswith('/output1_write'):
                    ids['worker1_write'] = fields[3]
                if '/runQueryBlock_1_U0/output1_full_n' in path and path.endswith('/output1_full_n'):
                    ids['worker1_full_n'] = fields[3]
                if '/packQueryTile_U0/output1_read' in path and path.endswith('/output1_read'):
                    ids['worker1_read'] = fields[3]
                if '/packQueryTile_U0/output1_empty_n' in path and path.endswith('/output1_empty_n'):
                    ids['worker1_empty_n'] = fields[3]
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
missing = sorted((signals - {'ap_ready'}) - ids.keys())
if missing: raise SystemExit('Missing signals: ' + repr(missing))
origin = event['ap_start'][0]
for key, events in event.items():
    if key in ('w', 'aw'):
        for item in events: item['cycle'] -= origin
    else: event[key] = [cycle - origin for cycle in events]
target.write_text(json.dumps(event, indent=2), encoding='utf-8')
print('done', event['ap_done'][-1], 'W beats', len(event['w']),
      'bursts', sum(item['last'] for item in event['w']),
      'AW', len(event['aw']), 'first/last W', event['w'][0]['cycle'], event['w'][-1]['cycle'],
      'last B', event['bvalid'][-1], 'backpressure', len(event['backpressure']))
