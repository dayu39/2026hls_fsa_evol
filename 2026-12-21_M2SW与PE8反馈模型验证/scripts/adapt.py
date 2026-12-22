from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
prev=Path(sys.argv[1])
def emit(name,s): (root/'scripts'/name).write_bytes(s.encode())
s=(prev/'run_matrix.sh').read_text().replace('&& pwd)','/.." && pwd)') if False else (prev/'run_matrix.sh').read_text()
s=s.replace('$(dirname "$0")" && pwd','$(dirname "$0")/.." && pwd').replace('cd "$root/$v"','cd "$root/src/$v"').replace('export FSA_SPLIT_D_PE_DIM=16','r=16; [[ $v != *_PE8 ]] || r=8\nexport FSA_SPLIT_D_PE_DIM=$r').replace('FSA_RTL_TIMELINE_LENGTH=16','FSA_RTL_TIMELINE_LENGTH=$r').replace('FSA_RTL_TIMELINE_LENGTH=17','FSA_RTL_TIMELINE_LENGTH=$((r+1))')
emit('run_matrix.sh',s)
s=(prev/'local_check.sh').read_text().replace('$(dirname "$0")" && pwd','$(dirname "$0")/.." && pwd').replace('cd "$root/$v"','cd "$root/src/$v"\nr=16; [[ $v != *_PE8 ]] || r=8').replace('DFSA_SPLIT_D_PE_DIM=16','DFSA_SPLIT_D_PE_DIM=$r').replace('FSA_RTL_TIMELINE_LENGTH=16','FSA_RTL_TIMELINE_LENGTH=$r').replace('FSA_RTL_TIMELINE_LENGTH=17','FSA_RTL_TIMELINE_LENGTH=$((r+1))')
emit('local_check.sh',s)
s=(prev/'collect.sh').read_text().replace('$(dirname "$0")"','$(dirname "$0")/.."').replace('H1 direct M1 M2','M2_SW H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8').replace('s="$v/','s="src/$v/').replace("-name 'fsa_stream_split_d.v'","-name '*mux*.v' -o -name 'fsa_stream_split_d.v'")
emit('collect.sh',s)
s=(prev/'batch.sh').read_text().replace('$(dirname "$0")"','$(dirname "$0")/.."').replace('H1 direct M1 M2','M2_SW H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8').replace('bash run_matrix.sh','bash scripts/run_matrix.sh').replace('pids=()','sha256sum -c predictions/prediction.sha256 > evidence/frozen_check.txt\nsha256sum predictions/prediction.sha256 > evidence/frozen_seal.sha256\ndate -Is > evidence/frozen_time.txt\npids=()')
emit('batch.sh',s)
s=(prev/'local_batch.sh').read_text().replace('$(dirname "$0")"','$(dirname "$0")/.."').replace('H1 direct M1 M2','M2_SW H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8').replace('bash local_check.sh','bash scripts/local_check.sh')
emit('local_batch.sh',s)
