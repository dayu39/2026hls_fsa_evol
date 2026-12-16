"""Check accepted AXI WDATA and AW address/length sequences from VCD JSON."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent / 'evidence'

def load(name):
    return json.loads((root / name).read_text(encoding='utf-8'))

def compare(label, first, second, expected_words):
    a, b = load(first), load(second)
    aw_a = [(x['address'], x['len']) for x in a['aw']]
    aw_b = [(x['address'], x['len']) for x in b['aw']]
    data_a = [x['data'] for x in a['w']]
    data_b = [x['data'] for x in b['w']]
    assert len(data_a) == len(data_b) == expected_words
    assert all(x is not None for x in data_a + data_b)
    assert aw_a == aw_b
    assert [x['last'] for x in a['w']] == [x['last'] for x in b['w']]
    errors = [i for i, pair in enumerate(zip(data_a, data_b)) if pair[0] != pair[1]]
    print(label, 'words', expected_words, 'different', len(errors),
          'AW_equal', aw_a == aw_b,
          'burst_count', sum(x['last'] for x in a['w']))
    assert not errors

compare('B_vs_H2_L17', 'B_axi_events.json', 'H2_axi_events.json', 1088)
compare('B_vs_H1_L16', 'B_L16_axi_events.json', 'H1_axi_events.json', 1024)

h2 = load('H2_axi_events_with_read.json')
accepted = h2['worker1_accepted']
reads = h2['worker1_read_accepted']
# The two query tiles have a gap of over 15,000 cycles in the producer trace.
largest_gap_index = max(range(len(accepted)-1), key=lambda i: accepted[i+1]-accepted[i])
print('H2_worker1_producer_accepted_by_query_tile',
      largest_gap_index+1, len(accepted)-largest_gap_index-1)
print('H2_worker1_consumer_reads', len(reads),
      'last_read_cycle', reads[-1])
