#!/usr/bin/env python3
"""Passatempos infantis -> dois PDFs A4: jogos (para imprimir) e respostas (arquivo separado).
Jogos: cruzadinha, caça-palavras, criptograma, desafio de contas, palavras embaralhadas, labirinto.
Uso: python3 passatempos.py entrada.json passatempos.pdf --assets fe/assets
     (gera passatempos.pdf e passatempos_respostas.pdf)
"""
import argparse, base64, itertools, json, os, random, re, shutil, subprocess, sys, tempfile, unicodedata

# ---------- comum ----------
def normaliza(p):
    p = unicodedata.normalize("NFD", p.upper())
    return "".join(c for c in p if c.isalpha() and unicodedata.category(c) != "Mn")


def svg_path(assets, nome):
    d = os.path.join(assets, nome, "Color")
    if not os.path.isdir(d):
        return None
    f = sorted(x for x in os.listdir(d) if x.endswith(".svg"))
    return os.path.join(d, f[0]) if f else None


def uri(assets, nome):
    return "data:image/svg+xml;base64," + base64.b64encode(open(svg_path(assets, nome), "rb").read()).decode()


CREDITO = '<p class="foot">Ilustrações: Fluent Emoji (Microsoft, licença MIT)</p>'

# ---------- cruzadinha ----------
# Grade cheia estilo Coquetel: o código fica em cruzadinha.py (seção "Código da cruzadinha").
from cruzadinha import cruzadinha_html


def cruzadinha(cfg, assets, tentativas=None):
    return cruzadinha_html(cfg, assets)


# ---------- caça-palavras ----------
DIRS8 = {"H": (0, 1), "V": (1, 0), "D": (1, 1), "AD": (-1, 1), "HR": (0, -1), "VR": (-1, 0), "DR": (-1, -1)}
CP_NIVEIS = {1: (["H", "V"], (12, 12)), 2: (["H", "V", "D"], (17, 18)), 3: (["H", "V", "D", "AD"], (18, 18)),
             4: (["H", "V", "D", "AD"], (18, 19)), 5: (["H", "V", "D", "AD", "HR", "VR", "DR"], (19, 20))}
CP_ALTURA = {1: 150, 2: 165, 3: 160, 4: 155, 5: 140}  # altura máxima da grade (mm), deixando espaço para o texto
FILL = "BCDFGHJKLMNPQRSTVWXZ" * 3 + "AEIOU"
CORES = ["#ffd8a8", "#b2f2bb", "#a5d8ff", "#fcc2d7", "#ffec99", "#d0bfff", "#99e9f2", "#ffc9c9", "#c0eb75", "#eebefa"]


def cp_montar(palavras, dirs, R, C, seed):
    rnd = random.Random(seed)
    g, pos, gd = {}, {}, {}
    uso = {d: 0 for d in dirs}
    for w in sorted(palavras, key=len, reverse=True):
        opts = []
        for d in dirs:
            dr, dc = DIRS8[d]
            for r in range(R):
                for c in range(C):
                    if not (0 <= r + dr * (len(w) - 1) < R and 0 <= c + dc * (len(w) - 1) < C):
                        continue
                    cells = [(r + dr * i, c + dc * i) for i in range(len(w))]
                    if all(g.get(k, w[i]) == w[i] and gd.get(k) not in ((dr, dc), (-dr, -dc))
                           for i, k in enumerate(cells)):
                        over = sum(1 for k in cells if k in g)
                        opts.append((over * 2 + rnd.random() * 2 - uso[d] * 3, cells, d))
        if not opts:
            return None
        opts.sort(key=lambda x: x[0], reverse=True)
        _, cells, dsel = rnd.choice(opts[:max(3, len(opts) // 10)])
        uso[dsel] += 1
        dd = DIRS8[dsel]
        for i, k in enumerate(cells):
            g[k] = w[i]
            gd[k] = dd
        pos[w] = cells
    for r in range(R):
        for c in range(C):
            g.setdefault((r, c), rnd.choice(FILL))
    for w in palavras:  # cada palavra exatamente 1 vez, em qualquer das 8 direções
        n = sum(1 for dr, dc in DIRS8.values() for r in range(R) for c in range(C)
                if all(g.get((r + dr * i, c + dc * i)) == ch for i, ch in enumerate(w)))
        if n != 1:
            return None
    return g, pos


def caca(cfg, assets):
    nivel = int(cfg.get("nivel", 2))
    dirs, (R, C) = CP_NIVEIS[nivel]
    palavras = [normaliza(w) for w in re.findall(r"\*\*(.+?)\*\*", cfg["texto"])]
    if len(set(palavras)) != len(palavras):
        sys.exit("ERRO caça-palavras: palavra destacada repetida no texto.")
    sub = [(a, b) for a in palavras for b in palavras if a != b and a in b]
    if sub:
        sys.exit(f"ERRO caça-palavras: palavra contida em outra: {sub}")
    for s in range(3000):
        res = cp_montar(palavras, dirs, R, C, s)
        if res:
            break
    else:
        sys.exit("ERRO caça-palavras: não coube. Use menos palavras ou palavras menores.")
    g, pos = res
    print(f"CAÇA-PALAVRAS - {len(palavras)} palavras | direções {dirs} | grade {R}x{C}")
    print("  " + ", ".join(palavras))
    figs = [f for f in cfg.get("figuras", []) if svg_path(assets, f)]
    cell = min(180 / C, 9.5, CP_ALTURA[nivel] / R)
    destaque = re.sub(r"\*\*(.+?)\*\*", r'<b class="hl">\1</b>', cfg["texto"])
    deco = "".join(f'<img class="deco" src="{uri(assets, n)}">' for n in figs)

    def grade(resp):
        cor = {}
        if resp:
            for i, (w, cells) in enumerate(pos.items()):
                for k in cells:
                    cor.setdefault(k, CORES[i % len(CORES)])
        return "".join("<tr>" + "".join(
            f'<td style="background:{cor[(r, c)]}">{g[(r, c)]}</td>' if (r, c) in cor else f"<td>{g[(r, c)]}</td>"
            for c in range(C)) + "</tr>" for r in range(R))

    css = f""".cp .banner {{ background:#1c4a8c; color:#fff; border-radius:3.5mm; text-align:center; padding:1.2mm 5mm 1.6mm; }}
.cp .banner h1 {{ margin:0; font-size:16pt; color:#ffd43b; text-shadow:2px 2px 0 #0b2a55; }}
.cp .banner p {{ margin:0.2mm 0 0; font-size:9.5pt; }}
.cp h2 {{ text-align:center; color:#2b8a3e; font-size:14pt; margin:3mm 0 2mm; }}
.cp .txt {{ font-size:13pt; line-height:1.55; text-align:justify; margin:0 4mm 4mm; }}
.cp .hl {{ color:#e03131; }}
.cp .decos {{ text-align:center; margin:4mm 0; }} .cp .deco {{ width:20mm; height:20mm; margin:0 6mm; }}
.cp .box {{ background:#1c4a8c; border-radius:5mm; padding:4mm; width:fit-content; margin:0 auto; }}
.cp table {{ border-collapse:separate; border-spacing:0; background:#fff; border-radius:3mm; }}
.cp td {{ width:{cell:.2f}mm; height:{cell:.2f}mm; text-align:center; font-weight:bold; font-size:{cell*0.55:.2f}mm; font-family:'DejaVu Sans',sans-serif; border-radius:1.5mm; padding:0; }}"""
    titulo = cfg["titulo"]
    instr = "Procure e marque, no diagrama de letras, as palavras em destaque no texto."
    jogo = (f'<div class="sec cp"><div class="banner"><h1>Caça-palavras</h1><p>{instr}</p></div><h2>{titulo}</h2>'
            f'<p class="txt">{destaque}</p>'
            f'<div class="box"><table>{grade(False)}</table></div></div>')
    resp = (f'<div class="sec cp"><div class="banner"><h1>Respostas</h1><p>Caça-palavras</p></div><h2>{titulo}</h2>'
            f'<p class="foot" style="font-size:12pt">Palavras: {" · ".join(sorted(palavras))}</p>'
            f'<div class="box"><table>{grade(True)}</table></div></div>')
    return css, jogo, resp, palavras


# ---------- criptograma ----------
CR_NIVEIS = {1: (6, 0), 2: (4, 0), 3: (3, 0), 4: (2, 0), 5: (0, 3)}  # letras reveladas na frase, letras escondidas na chave
SIMBOLOS = list("★●▲■◆♥♣♠☀☂✿☾✚✱⬢♪✈☘⚑☎✂⚓♛☯")


def criptograma(cfg, assets, seed=None):
    rnd = random.Random(seed)
    nivel = int(cfg.get("nivel", 2))
    revel, esconde = CR_NIVEIS[nivel]
    frase = normaliza_frase(cfg["frase"])
    letras = sorted(set(c for c in frase if c.isalpha()))
    if len(letras) > len(SIMBOLOS):
        sys.exit("ERRO criptograma: frase com letras demais.")
    sims = SIMBOLOS[:]
    rnd.shuffle(sims)
    chave = dict(zip(letras, sims))
    dadas = set(rnd.sample(letras, min(revel, len(letras))))
    ocultas_chave = set(rnd.sample([l for l in letras if l not in dadas], min(esconde, len(letras))))
    print(f"CRIPTOGRAMA - N{nivel} | {len(frase.split())} palavras | {len(letras)} letras | reveladas {sorted(dadas)}"
          f"{' | fora da chave ' + str(sorted(ocultas_chave)) if ocultas_chave else ''}")
    print("  " + frase)

    def corpo(resp):
        pals = []
        for p in frase.split():
            cels = "".join(
                f'<div class="cc"><div class="sym">{chave[ch] if ch.isalpha() else ""}</div>'
                f'<div class="let{" dada" if ch in dadas and not resp else ""}">'
                f'{ch if (resp or ch in dadas or not ch.isalpha()) else ""}</div></div>' for ch in p)
            pals.append(f'<div class="pal">{cels}</div>')
        key = "".join(f'<div class="kc"><div class="sym">{chave[l]}</div><div class="kl">'
                      f'{"?" if (l in ocultas_chave and not resp) else l}</div></div>' for l in letras)
        figs = "".join(f'<img src="{uri(assets, f)}">' for f in cfg.get("figuras", []) if svg_path(assets, f))
        extra = " As letras com ? você descobre pelo contexto." if ocultas_chave else ""
        dica = ("Dica: algumas letras já estão no lugar para ajudar." if dadas else "Sem letras de ajuda: é com você!") + extra
        return (f'<div class="banner"><h1>{"Respostas" if resp else "Criptograma"}</h1>'
                f'<p>{"Criptograma" if resp else "Use a chave secreta para descobrir a mensagem. Troque cada símbolo pela letra certa!"}</p></div>'
                f'<h3>Chave secreta</h3><div class="key">{key}</div>'
                f'<h3>Mensagem escondida</h3><div class="msg">{"".join(pals)}</div>'
                f'{"" if resp else f"<p class=dica>{dica}</p>"}')

    css = """.cr .banner { background:#6741d9; color:#fff; border-radius:3.5mm; text-align:center; padding:1.2mm 5mm 1.6mm; }
.cr .banner h1 { margin:0; font-size:16pt; color:#ffd43b; text-shadow:2px 2px 0 rgba(0,0,0,.35); }
.cr .banner p { margin:0.2mm 0 0; font-size:9.5pt; }
.cr h3 { color:#e8590c; font-size:11.5pt; margin:2.5mm 0 1.5mm; text-align:center; }
.cr .key { display:flex; flex-wrap:wrap; justify-content:center; gap:2mm; }
.cr .kc { border:1.5px solid #6741d9; border-radius:2mm; width:11.5mm; text-align:center; background:#f3f0ff; }
.cr .kc .sym { font-size:15pt; line-height:1.25; color:#6741d9; } .cr .kc .kl { font-size:12.5pt; font-weight:bold; border-top:1px solid #6741d9; }
.cr .msg { display:flex; flex-wrap:wrap; justify-content:center; gap:3mm 6mm; margin:0 4mm; }
.cr .pal { display:flex; gap:1mm; } .cr .cc { width:9.5mm; text-align:center; }
.cr .cc .sym { font-size:15pt; color:#6741d9; line-height:1.2; height:7mm; }
.cr .cc .let { height:8.5mm; border-bottom:2px solid #333; font-size:14pt; font-weight:bold; color:#1c7ed6; line-height:8.5mm; }
.cr .cc .let.dada { color:#e03131; }
.cr .dica { text-align:center; color:#555; font-size:10.5pt; margin:3mm 0 0; }
.cr .decos { text-align:center; margin:2mm 0 0; } .cr .decos img { width:13mm; height:13mm; margin:0 5mm; }"""
    jogo = f'<div class="sec cr">{corpo(False)}</div>'
    resp = f'<div class="sec cr">{corpo(True)}</div>'
    return css, jogo, resp, frase


def normaliza_frase(f):
    f = unicodedata.normalize("NFD", f.upper())
    f = "".join(c for c in f if unicodedata.category(c) != "Mn")
    return " ".join("".join(c for c in w if c.isalpha() or c in ",.!?") for w in f.split())


# ---------- desafio de contas (quadrado mágico) ----------
QD_NIVEIS = {1: ("+-", 3), 2: ("+-×÷", 5), 3: ("+-×÷", 6), 4: ("+-×÷", 7), 5: ("+-×÷", 7)}  # operações, casas vazias


def _ev(a, o, b):
    if o == "+": return a + b
    if o == "-": return a - b
    if o == "×": return a * b
    return a // b if b and a % b == 0 else None


def _linha(a, o1, b, o2, c):
    x = _ev(a, o1, b)
    if x is None or x <= 0:
        return None
    y = _ev(x, o2, c)
    return y if y is not None and 0 < y <= 99 else None


def _quadrado(rnd, ops, vazias):
    for _ in range(200000):
        n = rnd.sample(range(1, 10), 9)
        orow = [[rnd.choice(ops), rnd.choice(ops)] for _ in range(3)]
        ocol = [[rnd.choice(ops), rnd.choice(ops)] for _ in range(3)]
        calc = lambda t: ([_linha(t[i*3], orow[i][0], t[i*3+1], orow[i][1], t[i*3+2]) for i in range(3)],
                          [_linha(t[j], ocol[j][0], t[3+j], ocol[j][1], t[6+j]) for j in range(3)])
        rr, rc = calc(n)
        if None in rr or None in rc:
            continue
        if not all(any(op in o for o in orow + ocol) for op in ops):  # todas as operações do nível aparecem
            continue
        # sem ambiguidade de precedência: × ou ÷ na 2ª conta só se a 1ª também for × ou ÷
        if any(o2 in "×÷" and o1 in "+-" for o1, o2 in orow + ocol):
            continue
        oc = rnd.sample(range(9), vazias)
        faltam = [n[k] for k in oc]
        sols = 0
        for p in itertools.permutations(faltam):
            t = n[:]
            for k, v in zip(oc, p):
                t[k] = v
            if calc(t) == (rr, rc):
                sols += 1
                if sols > 1:
                    break
        if sols == 1:
            return n, orow, ocol, rr, rc, set(oc)
    sys.exit("ERRO desafio de contas: não encontrei quadrado com solução única.")


def contas(cfg, seed=None):
    rnd = random.Random(seed)
    nivel = int(cfg.get("nivel", 2))
    ops, vazias = QD_NIVEIS[nivel]
    qs = [_quadrado(rnd, ops, vazias) for _ in range(int(cfg.get("quantidade", 2)))]
    print(f"DESAFIO DE CONTAS - N{nivel} | {len(qs)} quadrados | operações {ops} | {vazias} casas vazias")

    def tab(q, resp):
        n, orow, ocol, rr, rc, oc = q
        cel = lambda k: (f'<td class="n vazio"></td>' if (k in oc and not resp)
                         else f'<td class="n{" rv" if k in oc else ""}">{n[k]}</td>')
        op = lambda o: f'<td class="op">{o}</td>'
        rows = []
        for i in range(3):
            rows.append("<tr>" + cel(i*3) + op(orow[i][0]) + cel(i*3+1) + op(orow[i][1]) + cel(i*3+2) + op("=")
                        + f'<td class="res">{rr[i]}</td></tr>')
            if i < 2:
                rows.append("<tr>" + "".join(op(ocol[j][i]) + "<td></td>" for j in range(3)) + "<td></td></tr>")
        rows.append("<tr>" + "".join(op("=") + "<td></td>" for _ in range(3)) + "<td></td></tr>")
        rows.append("<tr>" + "".join(f'<td class="res">{rc[j]}</td><td></td>' for j in range(3)) + "<td></td></tr>")
        return f'<table class="q">{"".join(rows)}</table>'

    def corpo(resp):
        blocos = "".join(f'<div class="qb">{f"<h3>Quadrado {i+1}</h3>" if len(qs) > 1 else ""}{tab(q, resp)}</div>' for i, q in enumerate(qs))
        enun = ("Complete com os números de <b>1 a 9</b>, sem repetir em cada quadrado, para que todas as contas deem certo. "
                "Faça as contas da esquerda para a direita e de cima para baixo.")
        return (f'<div class="banner"><h1>{"Respostas" if resp else "Desafio de contas"}</h1>'
                f'{"<p>Desafio de contas</p>" if resp else ""}</div>'
                f'{"" if resp else f"<p class=enun>{enun}</p>"}<div class="qs">{blocos}</div>')

    css = """.qd .banner { background:#2b8a3e; color:#fff; border-radius:3.5mm; text-align:center; padding:1.2mm 5mm 1.6mm; }
.qd .banner h1 { margin:0; font-size:16pt; color:#ffd43b; text-shadow:2px 2px 0 rgba(0,0,0,.35); }
.qd .banner p { margin:0.2mm 0 0; font-size:9.5pt; }
.qd .enun { text-align:center; font-size:12pt; margin:3mm 8mm 1mm; }
.qd h3 { color:#e8590c; font-size:11.5pt; margin:2mm 0 1mm; text-align:center; }
.qd .qs { display:flex; flex-direction:row; justify-content:space-evenly; align-items:flex-start; flex-wrap:wrap; }
.qd table.q { margin:0 auto; border-collapse:separate; border-spacing:0.5mm; }
.qd table.q td { width:9.5mm; height:9.5mm; text-align:center; font-size:15pt; font-weight:bold; padding:0; }
.qd td.n { border:2px solid #333; border-radius:2mm; background:#fff3bf; }
.qd td.n.vazio { background:#fff; } .qd td.n.rv { background:#fff; color:#1c7ed6; }
.qd td.op { color:#c2255c; font-size:15pt; }
.qd td.res { border:2px solid #2b8a3e; border-radius:2mm; background:#d3f9d8; color:#2b8a3e; }"""
    jogo = f'<div class="sec qd">{corpo(False)}</div>'
    resp = f'<div class="sec qd">{corpo(True)}</div>'
    return css, jogo, resp, None


# ---------- palavras embaralhadas ----------
# nível -> tipo de ajuda: N1 figura + 1ª letra, N2 a N4 pista em texto, N5 nenhuma
EM_NIVEIS = {1: "figura", 2: "pista", 3: "pista", 4: "pista", 5: "nada"}


def embaralhadas(cfg, assets, seed=None):
    rnd = random.Random(seed)
    nivel = int(cfg.get("nivel", 2))
    ajuda = EM_NIVEIS[nivel]
    itens = []
    for it in cfg["itens"]:
        if ajuda == "figura" and not svg_path(assets, it.get("figura", "")):
            print("EMBARALHADAS - SEM DESENHO (ignorado):", it.get("figura")); continue
        if ajuda == "pista" and not it.get("pista"):
            print("EMBARALHADAS - SEM PISTA (ignorado):", it["resposta"]); continue
        w = normaliza(it["resposta"])
        for _ in range(500):
            l = list(w); rnd.shuffle(l); e = "".join(l)
            if e != w and e[:2] != w[:2] and e[-2:] != w[-2:]:
                break
        itens.append((w, it, e))
    itens = itens[:int(cfg.get("total", 6))]
    if len(itens) % 2:
        itens = itens[:-1]
    print(f"EMBARALHADAS - N{nivel} ({ajuda}) | {len(itens)} palavras: " + ", ".join(w for w, *_ in itens))

    def corpo(resp):
        cards = []
        for w, it, e in itens:
            tiles = "".join(f'<span class="tile">{c}</span>' for c in e)
            revela = ajuda == "figura"
            boxes = "".join(f'<span class="box{" dada" if (revela and i == 0 and not resp) else ""}">'
                            f'{c if (resp or (revela and i == 0)) else ""}</span>' for i, c in enumerate(w))
            fig = f'<img src="{uri(assets, it["figura"])}">' if ajuda == "figura" else ""
            pista = f'<div class="pista">{it["pista"].upper()}</div>' if ajuda == "pista" else ""
            cards.append(f'<div class="card">{fig}<div>{pista}<div class="tiles">{tiles}</div>'
                         f'<div class="boxes">{boxes}</div></div></div>')
        sub = {"figura": "As letras se misturaram! Olhe a figura e escreva a palavra certa.",
               "pista": "As letras se misturaram! Use a pista e descubra a palavra.",
               "nada": "As letras se misturaram! Descubra cada palavra."}[ajuda]
        return (f'<div class="banner"><h1>{"Respostas" if resp else "Palavras embaralhadas"}</h1>'
                f'<p>{"Palavras embaralhadas" if resp else sub}</p></div>'
                f'<div class="grid2">{"".join(cards)}</div>')

    css = """.em .banner { background:#e8590c; color:#fff; border-radius:3.5mm; text-align:center; padding:1.2mm 5mm 1.6mm; }
.em .banner h1 { margin:0; font-size:16pt; color:#ffd43b; text-shadow:2px 2px 0 rgba(0,0,0,.35); }
.em .banner p { margin:0.2mm 0 0; font-size:9.5pt; }
.em .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:2.5mm 5mm; margin-top:3mm; }
.em .card { display:flex; align-items:center; gap:3mm; border:2px dashed #ffa94d; border-radius:4mm; padding:1.5mm 3mm; background:#fff9db; }
.em .card img { width:16mm; height:16mm; }
.em .pista { font-size:8.5pt; font-weight:bold; color:#c2255c; margin-bottom:0.8mm; letter-spacing:0.3px; }
.em .tiles { display:flex; gap:0.8mm; margin-bottom:1mm; flex-wrap:wrap; }
.em .tile { width:6.2mm; height:6.2mm; background:#e8590c; color:#fff; border-radius:1.2mm; font-weight:bold; font-size:11pt; display:flex; align-items:center; justify-content:center; }
.em .boxes { display:flex; gap:0.8mm; }
.em .box { width:6.2mm; height:7.5mm; border-bottom:2px solid #333; font-weight:bold; font-size:12pt; color:#1c7ed6; text-align:center; line-height:7.5mm; }
.em .box.dada { color:#e03131; }"""
    return css, f'<div class="sec em">{corpo(False)}</div>', f'<div class="sec em">{corpo(True)}</div>', [w for w, *_ in itens]


# ---------- labirinto ----------
LB_NIVEIS = {1: 10, 2: 6.5, 3: 6, 4: 5.5, 5: 4.5}  # mm por célula (menor = mais corredores = mais difícil)
LB_IC = 12  # tamanho das figuras de entrada/saída (mm)
LB_PARES = [("Mouse", "Cheese wedge"), ("Rabbit", "Carrot"), ("Dog", "Bone"), ("Honeybee", "Blossom"),
            ("Monkey", "Banana"), ("Rocket", "Ringed planet"), ("Penguin", "Fish"), ("Bear", "Honey pot")]


def labirinto(cfg, assets, seed=None, altura_svg=None):
    rnd = random.Random(seed)
    nivel = int(cfg.get("nivel", 2))
    s = LB_NIVEIS[nivel]
    MW = int((186 - 2 * LB_IC - 6) // s)
    MH = int((altura_svg - 2 * LB_IC - 6) // s) if altura_svg else 6  # 6 = tamanho mínimo para medir; depois cresce
    ini, fim = cfg.get("inicio"), cfg.get("fim")
    if not (ini and fim and svg_path(assets, ini) and svg_path(assets, fim)):
        pares = [p for p in LB_PARES if svg_path(assets, p[0]) and svg_path(assets, p[1])]
        ini, fim = rnd.choice(pares)
    frase = cfg.get("frase") or "Encontre o caminho da entrada até a saída!"
    aberto, vis = set(), set()
    pilha = [(0, 0)]
    vis.add((0, 0))
    while pilha:  # DFS iterativo: labirinto perfeito (um único caminho entre dois pontos)
        r, c = pilha[-1]
        viz = [(r + dr, c + dc) for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
               if 0 <= r + dr < MH and 0 <= c + dc < MW and (r + dr, c + dc) not in vis]
        if not viz:
            pilha.pop(); continue
        v = rnd.choice(viz)
        aberto.add(frozenset({(r, c), v})); vis.add(v); pilha.append(v)
    ant, fila, fimc = {(0, 0): None}, [(0, 0)], (MH - 1, MW - 1)
    while fila:
        u = fila.pop(0)
        for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            v = (u[0] + dr, u[1] + dc)
            if v not in ant and frozenset({u, v}) in aberto:
                ant[v] = u; fila.append(v)
    caminho, u = [], fimc
    while u:
        caminho.append(u); u = ant[u]
    caminho.reverse()
    print(f"LABIRINTO - N{nivel} | {MW}x{MH} | {ini} -> {fim} | caminho com {len(caminho)} casas")

    def svg(resp):
        L = []
        for r in range(MH):
            for c in range(MW):
                x, y = c * s, r * s
                if r == 0 and c != 0: L.append((x, y, x + s, y))
                if c == 0 and r != 0: L.append((x, y, x, y + s))
                if (c == MW - 1 or frozenset({(r, c), (r, c + 1)}) not in aberto) and not (r == MH - 1 and c == MW - 1):
                    L.append((x + s, y, x + s, y + s))
                if r == MH - 1 or frozenset({(r, c), (r + 1, c)}) not in aberto:
                    L.append((x, y + s, x + s, y + s))
        els = [f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="#1c4a8c" stroke-width="0.9" stroke-linecap="round"/>'
               for a, b, c, d in L]
        if resp:
            d = "M " + " L ".join(f"{c * s + s / 2} {r * s + s / 2}" for r, c in caminho)
            els.insert(0, f'<path d="{d}" fill="none" stroke="#f08c00" stroke-width="{s * 0.28:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')
        W, H = MW * s, MH * s
        ic = LB_IC
        els.append(f'<image href="{uri(assets, ini)}" x="{-ic}" y="{-ic * 0.9}" width="{ic}" height="{ic}"/>')
        els.append(f'<image href="{uri(assets, fim)}" x="{W}" y="{H - ic * 0.1}" width="{ic}" height="{ic}"/>')
        return (f'<svg viewBox="{-ic - 2} {-ic - 2} {W + 2 * ic + 4} {H + 2 * ic + 4}" '
                f'width="{W + 2 * ic + 4:.0f}mm" height="{H + 2 * ic + 4:.0f}mm">{"".join(els)}</svg>')

    def corpo(resp):
        return (f'<div class="banner"><h1>{"Respostas" if resp else "Labirinto"}</h1>'
                f'<p>{"Labirinto" if resp else frase}</p></div><div class="svgwrap">{svg(resp)}</div>')

    css = """.lb .banner { background:#5c940d; color:#fff; border-radius:3.5mm; text-align:center; padding:1.2mm 5mm 1.6mm; }
.lb .banner h1 { margin:0; font-size:16pt; color:#ffd43b; text-shadow:2px 2px 0 rgba(0,0,0,.35); }
.lb .banner p { margin:0.2mm 0 0; font-size:9.5pt; }
.lb .svgwrap { text-align:center; margin-top:3mm; }"""
    return css, f'<div class="sec lb">{corpo(False)}</div>', f'<div class="sec lb">{corpo(True)}</div>', MH * s + 2 * LB_IC + 4


# ---------- main ----------
# jogos que dividem a mesma folha (para economizar impressão)
PAGINAS = [["cruzadinha"], ["caca_palavras"], ["criptograma", "contas"], ["embaralhadas", "labirinto"]]


def chrome():
    for b in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(b):
            return shutil.which(b)
    sys.exit("ERRO: Chrome/Chromium não encontrado para gerar o PDF.")


def pdf(html, saida):
    with tempfile.TemporaryDirectory() as tmp:
        h = os.path.join(tmp, "p.html")
        open(h, "w", encoding="utf-8").write(html)
        subprocess.run([chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={os.path.abspath(saida)}", h], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


ALTURA_UTIL = 270  # mm úteis na folha A4 com margem de 12 mm (folga de 3 mm)
GAP = 9


def medir(css_base, css, partes):
    """Mede a altura real (mm) de cada seção renderizando no Chrome."""
    blocos = "".join(f'<div class="m" data-n="{n}" style="width:186mm">{h}</div>' for n, h in partes.items())
    js = ("<script>document.querySelectorAll('.m').forEach(e=>{e.setAttribute('data-h',"
          "(e.getBoundingClientRect().height/3.7795).toFixed(1))});</script>")
    html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css_base}\n' + "\n".join(css) +
            f'</style></head><body>{blocos}{js}</body></html>')
    with tempfile.TemporaryDirectory() as tmp:
        h = os.path.join(tmp, "m.html")
        open(h, "w", encoding="utf-8").write(html)
        out = subprocess.run([chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--dump-dom", h],
                             capture_output=True, text=True).stdout
    return {n: float(v) for n, v in re.findall(r'data-n="(\w+)"[^>]*data-h="([\d.]+)"', out)}


def empacotar(alturas, presentes):
    """Agrupa em folhas na ordem de PAGINAS; separa o grupo se não couber."""
    folhas = []
    for grupo in PAGINAS:
        atual, alt = [], 0
        for n in grupo:
            if n not in presentes:
                continue
            h = alturas.get(n, ALTURA_UTIL)
            if atual and alt + GAP + h > ALTURA_UTIL:
                folhas.append(atual); atual, alt = [], 0
            alt = h if not atual else alt + GAP + h
            atual.append(n)
        if atual:
            folhas.append(atual)
    return folhas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("saida"); ap.add_argument("--assets", required=True)
    ap.add_argument("--tentativas", type=int, default=4000)
    a = ap.parse_args()
    cfg = json.load(open(a.entrada, encoding="utf-8"))
    geradores = {
        "cruzadinha": lambda c: cruzadinha(c, a.assets, a.tentativas),
        "caca_palavras": lambda c: caca(c, a.assets),
        "criptograma": lambda c: criptograma(c, a.assets),
        "contas": lambda c: contas(c),
        "embaralhadas": lambda c: embaralhadas(c, a.assets),
        "labirinto": lambda c: labirinto(c, a.assets),
    }
    css, jog, res, info = {}, {}, {}, {}
    for nome, g in geradores.items():
        if cfg.get(nome):
            c, j, r, x = g(cfg[nome])
            css[nome] = c; jog[nome] = j; res[nome] = r; info[nome] = x
    if not jog:
        sys.exit("ERRO: informe ao menos um jogo: " + ", ".join(geradores))
    base = """@page { size:A4; margin:12mm; }
body { font-family:'Comic Sans MS','Comic Neue','DejaVu Sans',sans-serif; margin:0; color:#222; }
.page { page-break-after:always; } .page:last-child { page-break-after:auto; }
.page .sec + .sec { margin-top:9mm; }
.sec { overflow:hidden; }
.foot { text-align:center; font-size:10pt; color:#555; margin-top:4mm; }"""

    if "labirinto" in jog:  # o labirinto cresce para ocupar o espaço livre da folha dele
        alt = medir(base, css.values(), jog)
        folha = next(f for f in empacotar(alt, jog) if "labirinto" in f)
        outros = sum(alt[n] + GAP for n in folha if n != "labirinto")
        banner = alt["labirinto"] - info["labirinto"]
        disp = ALTURA_UTIL - outros - banner - 3
        c, j, r, x = labirinto(cfg["labirinto"], a.assets, altura_svg=disp)
        css["labirinto"], jog["labirinto"], res["labirinto"] = c, j, r
    css = list(css.values())

    def doc(partes, credito):
        alt = medir(base, css, partes)
        print("  alturas (mm):", {k: v for k, v in alt.items()})
        pags = [f'<div class="page">{"".join(partes[n] for n in f)}</div>' for f in empacotar(alt, partes)]
        if credito:
            pags[-1] = pags[-1][:-6] + CREDITO + "</div>"
        return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base}\n' + "\n".join(css) +
                '</style></head><body>' + "".join(pags) + '</body></html>'), len(pags)

    raiz, ext = os.path.splitext(a.saida)
    saida_resp = f"{raiz}_respostas{ext or '.pdf'}"
    h1, n1 = doc(jog, False)
    h2, n2 = doc(res, True)
    pdf(h1, a.saida)
    pdf(h2, saida_resp)
    print(f"PDF JOGOS: {a.saida} ({n1} folhas)")
    print(f"PDF RESPOSTAS: {saida_resp} ({n2} folhas)")


if __name__ == "__main__":
    main()
