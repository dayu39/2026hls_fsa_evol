"""Compare two accepted AXI transactions from B and H2 VCD event JSON."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent / 'evidence'
data = {n: json.loads((root / f'{n}_two_axi_events.json').read_text(encoding='utf-8'))
        for n in ('B','H2')}
expected = (1088, 1024)

def transaction_events(trace, first, last, name):
    return [x for x in trace[name] if first <= x['cycle'] <= last]

def beat_addresses(bursts):
    return [burst['address'] + 8 * offset
            for burst in bursts for offset in range(burst['len'] + 1)]

for name, trace in data.items():
    print(name, 'ap_start', trace['ap_start'], 'ap_done', trace['ap_done'],
          'W', len(trace['w']), 'AW', len(trace['aw']))
    starts = trace['ap_start']
    dones = trace['ap_done']
    for i in range(min(len(starts), len(dones), 2)):
        w = transaction_events(trace, starts[i], dones[i], 'w')
        aw = transaction_events(trace, starts[i], dones[i], 'aw')
        print(name, 'tx', i+1, 'cycles', dones[i]-starts[i],
              'W', len(w), 'AW', len(aw), 'bursts', sum(x['last'] for x in w),
              'address beats', len(beat_addresses(aw)),
              'unique addresses', len(set(beat_addresses(aw))))
        if len(w) != expected[i]:
            print(name, 'tx', i+1, 'unexpected W count', len(w))
            raise SystemExit(1)
        addresses = beat_addresses(aw)
        if len(addresses) != len(w) or len(set(addresses)) != len(w):
            raise SystemExit(f'{name} tx {i+1}: missing or repeated beat address')

if all(len(data[n]['ap_done']) >= 2 for n in data):
    for i in (0,1):
        pair = []
        for name in ('B','H2'):
            trace = data[name]
            start, done = trace['ap_start'][i], trace['ap_done'][i]
            w = transaction_events(trace, start, done, 'w')
            aw = transaction_events(trace, start, done, 'aw')
            pair.append((w,aw))
        (bw,baw),(hw,haw) = pair
        differences = [(j,a['data'],b['data']) for j,(a,b) in enumerate(zip(bw,hw))
                       if a['data'] != b['data']]
        addresses_equal = [(x['address'],x['len']) for x in baw] == [
            (x['address'],x['len']) for x in haw]
        beat_address_equal = beat_addresses(baw) == beat_addresses(haw)
        print('compare tx',i+1,'different WDATA',len(differences),
              'first difference',differences[:1], 'AW equal',addresses_equal,
              'beat addresses equal',beat_address_equal)
        if len(bw) != len(hw) or differences or not beat_address_equal:
            raise SystemExit(f'tx {i+1}: B/H2 output or address mismatch')
else:
    print('Two completed RTL transactions were not observed on both versions.')
    raise SystemExit(1)
