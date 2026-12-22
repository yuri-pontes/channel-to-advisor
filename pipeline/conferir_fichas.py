# Confere cada fichamento contra a transcrição do mesmo vídeo.
# Para cada [mm:ss] citado na ficha, checa se cai dentro da duração da transcrição e se existe parágrafo
# da transcrição até 60 s antes (a transcrição carimba a cada ~30 s). Ficha com muitas citações fora = suspeita de arquivo trocado.
# Uso: python3 -I conferir_fichas.py <pasta do corpus, ex. <corpus>>
import re, sys, pathlib
base = pathlib.Path(sys.argv[1])
def seg(t):
    p = t.split(':'); return int(p[0]) * 60 + int(p[1]) if len(p) == 2 else int(p[0]) * 3600 + int(p[1]) * 60 + int(p[2])
ruins = []; total = 0
pasta_fichas = base / 'fichamentos'
fichas = sorted(f for f in pasta_fichas.glob('*.md') if f.is_file())
if not fichas:
    sys.exit(f'Erro: nenhuma ficha .md encontrada em {pasta_fichas}')
for f in fichas:
    vid = f.stem
    tr = list((base / 'transcricoes').glob(f'{vid}-*.txt')) or [p for p in (base / 'transcricoes').glob('*.txt') if p.name.startswith(vid)]
    if not tr: ruins.append((vid, 'sem transcrição', 0, 0)); continue
    marcas = sorted(seg(m) for m in re.findall(r'^\[(\d+:\d\d(?::\d\d)?)\]', tr[0].read_text(encoding='utf-8'), re.M))
    fim = marcas[-1] + 60 if marcas else 0
    cits = [seg(m) for m in re.findall(r'\[(\d{1,3}:\d\d(?::\d\d)?)\]', f.read_text(encoding='utf-8'))]
    fora = [c for c in cits if c > fim]
    total += 1
    if cits and len(fora) / len(cits) > 0.05:
        ruins.append((vid, 'citações após o fim do vídeo', len(fora), len(cits)))
    if not cits:
        ruins.append((vid, 'ficha sem nenhuma citação', 0, 0))
print(f'{total} fichas conferidas; {len(ruins)} suspeitas')
for r in ruins: print('  ', *r)
