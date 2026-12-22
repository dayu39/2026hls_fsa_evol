from pathlib import Path as P
p=P('scripts/figures.py')
s=p.read_text()
s=s.replace(r"f'{count} ports\n{unique} states'", "f'{count} ({unique})'")
s=s.replace("ax.set_xlabel('Read MUX input index')","ax.set_xlabel('Read MUX input · label: ports (states)')")
s=s.replace("ax.set_xticks(range(9),[*range(8),'?']);ax.set_xlim(-.65,8.65)","ax.set_xticks(range(8));ax.set_xlim(-.65,7.65)")
p.write_bytes(s.encode())
