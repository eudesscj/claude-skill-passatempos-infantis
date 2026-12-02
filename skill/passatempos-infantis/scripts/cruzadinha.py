#!/usr/bin/env python3
"""Cruzadinha de grade cheia, estilo Coquetel: as dicas ficam dentro da grade, com setas retas e dobradas.

Etapa 1 (montar): python3 cruzadinha.py montar --nivel 2 --dicionario palavras_cruzadinha.tsv --excluir excluir.txt --saida grade.json
  -> preenche a grade com o dicionário e lista as palavras escolhidas
Etapa 2 (desenhar): passatempos.py lê a grade e as dicas ("cruzadinha": {"grade": "grade.json", "dicas": {...}}) e chama cruzadinha_html.
"""
import argparse, base64, json, multiprocessing, os, random, re, sys, time, unicodedata


def normaliza(p):
    p = unicodedata.normalize("NFD", p.upper())
    return "".join(c for c in p if c.isalpha() and unicodedata.category(c) != "Mn")


# nível -> (linhas, colunas, maior palavra)
CZ_NIVEIS = {1: (9, 7, 6), 2: (12, 9, 8), 3: (12, 9, 9), 4: (13, 10, 9), 5: (13, 10, 10)}
DENS = 0.22  # fração de casas de dica no miolo da grade
# palavras de 2 letras que têm dica de verdade (PÉ, RÃ, NÓ, notas musicais...)
DUAS_REAIS = set("AR PE PO NO FE RA PA LA MI RE DO SI UM EU TU OI IR".split())
DUAS_ARTIF = set()  # pares de letras com dica de vogais, consoantes ou sílaba (montado a partir do dicionário)
EXCLUIR_SEMPRE = set("ODE ARA ATA TUA OVA SUMO APO URA UNI ABC ANA CAVO ROMA EGITO DUO ASPA USO ARRE ORA OBA UAU ALO EIA OPA "
                     "POS TAO QUAO ENTAO ISTO ISSO ESTE ESSE AQUELE AQUILO POIS CADA TAL APE HEM".split())
MAX_ARTIF = 6  # no máximo 6 pares de letras (vogais, consoantes, sílaba) por grade


# ---------- montar a grade ----------
def borda(r, c):
    """Linha 0 e coluna 0 alternam dica e letra. A dica da borda segura a palavra reta e a da letra vizinha (seta dobrada)."""
    if r == 0:
        return "Q" if c % 2 == 0 else "L"
    if c == 0:
        return "Q" if r % 2 == 0 else "L"
    return None


def runs(m, R, C):
    out = []
    for r in range(R):
        c = 0
        while c < C:
            if m[r][c]:
                s = c
                while c < C and m[r][c]:
                    c += 1
                if c - s >= 2:
                    out.append([(r, k) for k in range(s, c)])
            else:
                c += 1
    for c in range(C):
        r = 0
        while r < R:
            if m[r][c]:
                t = r
                while r < R and m[r][c]:
                    r += 1
                if r - t >= 2:
                    out.append([(k, c) for k in range(t, r)])
            else:
                r += 1
    return out


def valido(m, R, C, max_len, max_soltas):
    H = [[False] * C for _ in range(R)]
    V = [[False] * C for _ in range(R)]
    for x in runs(m, R, C):
        if len(x) > max_len:
            return False
        horiz = x[0][0] == x[1][0]
        for r, c in x:
            (H if horiz else V)[r][c] = True
    soltas = 0
    for r in range(R):
        for c in range(C):
            if m[r][c]:
                if not H[r][c] and not V[r][c]:
                    return False  # letra fora de qualquer palavra
                if (not H[r][c] or not V[r][c]) and r > 0 and c > 0:
                    soltas += 1
            else:
                dirr = c + 2 < C and m[r][c + 1] and m[r][c + 2]
                baixo = r + 2 < R and m[r + 1][c] and m[r + 2][c]
                dobra = (r == 0 and c + 1 < C) or (c == 0 and r + 1 < R and m[r + 1][1])
                if not (dirr or baixo or dobra):
                    return False  # casa de dica sem palavra
    return soltas <= max_soltas


def padrao(R, C, rnd, max_len, max_soltas):
    for _ in range(5000):
        m = [[borda(r, c) != "Q" if borda(r, c) else True for c in range(C)] for r in range(R)]
        alvo = int(DENS * (R - 1) * (C - 1))
        cand = [(r, c) for r in range(1, R) for c in range(1, C)]
        rnd.shuffle(cand)
        n = 0
        for r, c in cand:
            if n >= alvo:
                break
            if any(0 <= r + dr < R and 0 <= c + dc < C and not m[r + dr][c + dc] and borda(r + dr, c + dc) is None
                   for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))):
                continue
            m[r][c] = False
            n += 1
        for _ in range(40):
            longa = [x for x in runs(m, R, C) if len(x) > max_len]
            if not longa:
                break
            x = longa[0]
            k = rnd.randint(2, len(x) - 3) if len(x) >= 5 else 2
            m[x[k][0]][x[k][1]] = False
        if valido(m, R, C, max_len, max_soltas):
            return m
    return None


def preencher(R, C, seed, banco, max_len, max_soltas, max_nos=3000, m=None):
    """Preenche o padrão palavra por palavra, sempre pela que tem menos opções. Sem padrão, sorteia um (lento)."""
    rnd = random.Random(seed)
    m = m or padrao(R, C, rnd, max_len, max_soltas)
    if not m:
        return None
    slots = runs(m, R, C)
    por_casa = {}
    for i, sl in enumerate(slots):
        for k, cell in enumerate(sl):
            por_casa.setdefault(cell, []).append(i)
    letra, usadas, feito = {}, set(), [None] * len(slots)
    st = {"nos": 0, "artif": 0}
    idx, porlen, pref = banco["idx"], banco["porlen"], banco["pref"]

    def candidatos(i):
        sl = slots[i]
        conj = None
        for k, cell in enumerate(sl):
            ch = letra.get(cell)
            if ch:
                s2 = idx.get((len(sl), k, ch), set())
                conj = s2 if conj is None else conj & s2
                if not conj:
                    return []
        base = porlen.get(len(sl), set()) if conj is None else conj
        return [w for w in base if w not in usadas]

    def dfs():
        st["nos"] += 1
        if st["nos"] > max_nos:
            return False
        livres = [i for i in range(len(slots)) if feito[i] is None]
        if not livres:
            return True
        best, bc = None, None
        for i in livres:
            cs = candidatos(i)
            if not cs:
                return False
            if best is None or len(cs) < len(bc):
                best, bc = i, cs
                if len(cs) == 1:
                    break
        rnd.shuffle(bc)
        bc.sort(key=lambda w: (0 if w in pref else 1 if len(w) > 2 or w in DUAS_REAIS else 2) + rnd.random() * 0.8)
        sl = slots[best]
        for w in bc[:30]:
            art = w in DUAS_ARTIF
            if art and st["artif"] >= MAX_ARTIF:
                continue
            novos = [cell for cell in sl if cell not in letra]
            for k, cell in enumerate(sl):
                letra[cell] = w[k]
            feito[best] = w
            usadas.add(w)
            st["artif"] += art
            if all(candidatos(j) for cell in novos for j in por_casa[cell] if feito[j] is None) and dfs():
                return True
            st["artif"] -= art
            usadas.discard(w)
            feito[best] = None
            for cell in novos:
                del letra[cell]
            if st["nos"] > max_nos:
                return False
        return False

    if not dfs():
        return None
    return [[letra[(r, c)] if m[r][c] else "Q" for c in range(C)] for r in range(R)]


def analisar(g):
    """Lista as palavras e diz em que casa de dica fica cada uma (seta reta ou dobrada)."""
    R, C = len(g), len(g[0])
    pal = []
    for r in range(R):
        c = 0
        while c < C:
            if g[r][c] != "Q":
                s = c
                while c < C and g[r][c] != "Q":
                    c += 1
                if c - s >= 2:
                    pal.append({"palavra": "".join(g[r][s:c]), "dir": "A", "r": r, "c": s})
            else:
                c += 1
    for c in range(C):
        r = 0
        while r < R:
            if g[r][c] != "Q":
                t = r
                while r < R and g[r][c] != "Q":
                    r += 1
                if r - t >= 2:
                    pal.append({"palavra": "".join(g[i][c] for i in range(t, r)), "dir": "D", "r": t, "c": c})
            else:
                r += 1
    for p in pal:
        if p["dir"] == "A":
            if p["c"] == 0:
                p.update(q=[p["r"] - 1, 0], seta="dobrada", saida="baixo")
            else:
                p.update(q=[p["r"], p["c"] - 1], seta="reta", saida="dir")
        else:
            if p["r"] == 0:
                p.update(q=[0, p["c"] - 1], seta="dobrada", saida="dir")
            else:
                p.update(q=[p["r"] - 1, p["c"]], seta="reta", saida="baixo")
    carga = {}
    for p in pal:
        carga.setdefault(tuple(p["q"]), []).append(p)
    qs = [(r, c) for r in range(R) for c in range(C) if g[r][c] == "Q"]
    mudou = True
    while mudou:  # casa de dica vazia puxa uma palavra vizinha com seta dobrada
        mudou = False
        for q in qs:
            if carga.get(q):
                continue
            r, c = q
            for p in pal:
                orig = tuple(p["q"])
                if len(carga.get(orig, [])) < 2:
                    continue
                if p["dir"] == "A" and (p["r"], p["c"]) == (r + 1, c):
                    p.update(q=[r, c], seta="dobrada", saida="baixo")
                elif p["dir"] == "D" and (p["r"], p["c"]) == (r, c + 1):
                    p.update(q=[r, c], seta="dobrada", saida="dir")
                else:
                    continue
                carga[orig].remove(p)
                carga[q] = [p]
                mudou = True
                break
    return pal, [q for q in qs if not carga.get(q)]


VG = set("AEIOU")
GRUPOS = {"BR", "CR", "DR", "FR", "GR", "PR", "TR", "VR", "BL", "CL", "FL", "GL", "PL", "TL", "CH", "LH", "NH", "QU", "GU", "RR", "SS"}


def fontes_pares(palavras):
    """Para cada par de letras, palavras conhecidas que servem de dica: vogais, consoantes, 1ª ou última sílaba."""
    f = {}
    for w in palavras:
        if not 3 <= len(w) <= 7:
            continue
        v = "".join(c for c in w if c in VG)
        k = "".join(c for c in w if c not in VG)
        if len(v) == 2:
            f.setdefault(v, []).append(("VOGAIS DE", w))
        if len(k) == 2 and "H" not in k and "Q" not in k:
            f.setdefault(k, []).append(("SEM VOGAIS", w))
        if len(w) >= 4:
            a, b, c, d = w[0], w[1], w[2], w[3]
            if a not in VG and b in VG and c not in VG and d in VG and a not in "QH":
                f.setdefault(a + b, []).append(("1ª SÍLABA DE", w))  # BO-LA
            if a in VG and b not in VG and c not in VG and d in VG and (b + c) not in GRUPOS:
                f.setdefault(a + b, []).append(("1ª SÍLABA DE", w))  # AR-CO
            x, y, z = w[-3], w[-2], w[-1]
            if x in VG and y not in VG and z in VG and y not in "HQ":
                f.setdefault(y + z, []).append(("FIM DE", w))  # SA-PO
    return f


_CTX = None


def _tentar(seed):
    """Uma tentativa (roda num processo separado): escolhe um padrão, preenche e dá a nota."""
    R, C, max_len, max_soltas, banco, padroes, pref = _CTX
    m = random.Random(seed).choice(padroes) if padroes else None
    g = preencher(R, C, seed, banco, max_len, max_soltas, m=m)
    if not g:
        return None
    pal, vazias = analisar(g)
    return nota_grade(pal, vazias, pref), g, pal


def nota_grade(pal, vazias, pref):
    """Nota da grade: palavras do nível contam a favor; de 2 letras, de apoio, letras soltas e dicas vazias contam contra."""
    cob = {}
    for p in pal:
        for k in range(len(p["palavra"])):
            cell = (p["r"], p["c"] + k) if p["dir"] == "A" else (p["r"] + k, p["c"])
            cob[cell] = cob.get(cell, 0) + 1
    soltas = sum(1 for (r, c), n in cob.items() if n == 1 and r > 0 and c > 0)
    nota = -len(vazias) * 6 - soltas * 1.5
    for p in pal:
        w = p["palavra"]
        if len(w) == 2:
            nota -= 1.5 if w in DUAS_ARTIF else 1
        elif w in pref:
            nota += len(w) + (2 if len(w) >= 4 else 0)
        else:
            nota -= 3
    return nota


def _um_padrao(arg):
    nivel, seed = arg
    R, C, max_len = CZ_NIVEIS[nivel]
    m = padrao(R, C, random.Random(seed), max_len, int((R - 1) * (C - 1) * 0.12))
    return "".join("1" if x else "0" for linha in m for x in linha) if m else None


def gerar_padroes(a):
    """Gera a biblioteca de desenhos de grade (onde fica letra e onde fica dica). Não depende das palavras."""
    R, C, max_len = CZ_NIVEIS[a.nivel]
    chave = f"{R}x{C}x{max_len}"
    lib = json.load(open(a.saida, encoding="utf-8")) if os.path.exists(a.saida) else {}
    novos, t0 = set(lib.get(chave, [])), time.time()
    with multiprocessing.get_context("fork").Pool(max(1, os.cpu_count() or 1)) as pool:
        for m in pool.imap_unordered(_um_padrao, [(a.nivel, s) for s in range(a.seed, a.seed + a.qtd * 4)]):
            if m:
                novos.add(m)
            if len(novos) >= a.qtd:
                pool.terminate()
                break
    lib[chave] = sorted(novos)
    json.dump(lib, open(a.saida, "w", encoding="utf-8"))
    print(f"PADRÕES {chave}: {len(novos)} ({time.time() - t0:.0f}s) -> {a.saida}")


def montar(a):
    global DUAS_ARTIF
    R, C, max_len = CZ_NIVEIS[a.nivel]
    excluir = set(EXCLUIR_SEMPRE)
    if a.excluir and os.path.exists(a.excluir):
        excluir |= {normaliza(w) for w in re.split(r"[\s,|]+", open(a.excluir, encoding="utf-8").read()) if w}
    niveis = {}
    for linha in open(a.dicionario, encoding="utf-8").read().splitlines()[1:]:
        partes = linha.split("\t")
        if len(partes) >= 2 and partes[0] not in excluir:
            niveis[partes[0]] = int(partes[1])
    pref = {w for w, nv in niveis.items() if nv <= a.nivel}
    fontes = fontes_pares([w for w, nv in niveis.items() if nv <= min(a.nivel, 2)])  # do mais comum para o menos comum
    DUAS_ARTIF = set(fontes) - DUAS_REAIS
    apoio = {w for w, nv in niveis.items() if nv <= a.nivel + 2} - pref
    todas = pref | apoio | DUAS_REAIS | DUAS_ARTIF
    idx, porlen = {}, {}
    for w in todas:
        porlen.setdefault(len(w), set()).add(w)
        for k, ch in enumerate(w):
            idx.setdefault((len(w), k, ch), set()).add(w)
    banco = {"idx": idx, "porlen": porlen, "pref": pref}
    print(f"CRUZADINHA - N{a.nivel} | grade {R}x{C} | {len(pref)} palavras do nível + {len(apoio)} de apoio | excluídas {len(excluir)}")
    global _CTX
    chave = f"{R}x{C}x{max_len}"
    lib = json.load(open(a.padroes, encoding="utf-8")).get(chave, []) if a.padroes and os.path.exists(a.padroes) else []
    padroes = [[[ch == "1" for ch in linha[i * C:(i + 1) * C]] for i in range(R)] for linha in lib]
    if not padroes:
        print("CRUZADINHA - AVISO sem biblioteca de padrões para esta grade: vai sortear na hora (bem mais lento)")
    _CTX = (R, C, max_len, int((R - 1) * (C - 1) * 0.12), banco, padroes, pref)
    nproc = max(1, os.cpu_count() or 1)
    melhores, t0, t_melhor, melhor = [], time.time(), time.time(), None
    with multiprocessing.get_context("fork").Pool(nproc) as pool:
        prox = a.seed
        pend = []
        while True:
            parar = (time.time() - t0 > a.tempo or len(melhores) >= a.grades
                     or (len(melhores) > 0 and time.time() - t_melhor > a.paciencia))
            while not parar and len(pend) < 2 * nproc:
                pend.append(pool.apply_async(_tentar, (prox,)))
                prox += 1
            prontos = [x for x in pend if x.ready()]
            for x in prontos:
                pend.remove(x)
                res = x.get()
                if res:
                    melhores.append(res)
                    if melhor is None or res[0] > melhor:
                        melhor, t_melhor = res[0], time.time()
            if parar:
                break
            if not prontos:
                time.sleep(0.02)
        pool.terminate()
    if not melhores:
        sys.exit("ERRO cruzadinha: nenhuma grade fechou. Aumente --tempo.")
    nota, g, pal = max(melhores, key=lambda x: x[0])
    json.dump({"nivel": a.nivel, "grade": g, "palavras": pal}, open(a.saida, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"ESCOLHIDA entre {len(melhores)} grades | nota {nota:.0f} | {time.time() - t0:.0f}s, {nproc} processos -> {a.saida}")
    for row in g:
        print("  " + " ".join("#" if x == "Q" else x for x in row))
    print("PALAVRAS (escreva uma dica para cada uma):")
    for p in sorted(pal, key=lambda p: (len(p["palavra"]), p["palavra"])):
        extra = "" if p["palavra"] in pref or len(p["palavra"]) == 2 else "  (apoio, nível acima)"
        duo = "  (divide a casa)" if sum(1 for o in pal if o["q"] == p["q"]) == 2 else ""
        sug = "  dica: " + " | ".join(f"{t} {w}" for t, w in fontes[p["palavra"]][:4]) if p["palavra"] in DUAS_ARTIF else ""
        print(f"  {p['palavra']:<11} {'→' if p['dir'] == 'A' else '↓'}{extra}{duo}{sug}")


# ---------- desenhar ----------
FONTE_MIN = 2.29  # mm (6,5 pt)
LARG = 0.72
PASTEL = ["#cfe8ff", "#d6f5d6", "#ffe0b3", "#f9d0e6", "#fff3a8", "#e3d7ff", "#c8f0ec"]
SETA_BA = ('<svg class="sb" viewBox="0 0 10 10"><path d="M2.5 0 V6.5 H8" fill="none" stroke="#c2255c" stroke-width="1.6"/>'
           '<path d="M7 4 L10 6.5 L7 9 Z" fill="#c2255c"/></svg>')
SETA_BD = ('<svg class="sb" viewBox="0 0 10 10"><path d="M0 2.5 H6.5 V8" fill="none" stroke="#c2255c" stroke-width="1.6"/>'
           '<path d="M4 7 L6.5 10 L9 7 Z" fill="#c2255c"/></svg>')


def _svg(assets, nome):
    d = os.path.join(assets, nome, "Color")
    if not os.path.isdir(d):
        return None
    f = sorted(x for x in os.listdir(d) if x.endswith(".svg"))
    return os.path.join(d, f[0]) if f else None


def cruzadinha_html(cfg, assets):
    dados = json.load(open(cfg["grade"], encoding="utf-8"))
    dicas = {normaliza(k): v for k, v in cfg["dicas"].items()}
    g, pal = dados["grade"], dados["palavras"]
    R, C = len(g), len(g[0])
    faltam = [p["palavra"] for p in pal if p["palavra"] not in dicas]
    if faltam:
        sys.exit("ERRO cruzadinha: faltam dicas para: " + ", ".join(faltam))
    sem = [k for k, v in dicas.items() if v["tipo"] == "figura" and not _svg(assets, v["figura"])]
    if sem:
        sys.exit("ERRO cruzadinha: figura não encontrada para: " + ", ".join(sem))
    longas = [v["texto"] for v in dicas.values() if v["tipo"] == "texto"
              and max(len(x) for x in v["texto"].replace("___", "XX").split()) > 7]
    if longas:
        print("CRUZADINHA - AVISO dica com palavra longa:", " | ".join(longas))
    cm = min(186 / C, 240 / R, 24)
    uri = lambda n: "data:image/svg+xml;base64," + base64.b64encode(open(_svg(assets, n), "rb").read()).decode()
    porq, marca = {}, {}
    for p in pal:
        porq.setdefault(tuple(p["q"]), []).append(p)
        if p["seta"] == "dobrada":
            marca[(p["r"], p["c"])] = SETA_BA if p["dir"] == "A" else SETA_BD

    def conteudo(p, meia):
        d = dicas[p["palavra"]]
        alt = cm * (0.5 if meia else 1) - (0.8 if meia else 1.2)
        if d["tipo"] == "figura":
            sz = min(cm * 0.7, alt)
            return f'<img src="{uri(d["figura"])}" style="width:{sz:.2f}mm;height:{sz:.2f}mm">'
        t = d["texto"]
        pals = t.replace("___", "XX").split()
        larg, altt = cm - 3.2, (cm / 2 - 1.8) if meia else (cm - 3.0)
        fs = 2.0
        for x in range(int(cm * (15 if meia else 17)), 199, -1):  # maior fonte (em centésimos de mm) em que o texto cabe
            f = x / 100
            linhas, atual = 1, 0.0
            for w in pals:
                lw = (len(w) + (1 if atual else 0)) * LARG * f
                if atual and atual + lw > larg:
                    linhas, atual = linhas + 1, len(w) * LARG * f
                else:
                    atual += lw
            if max(len(w) for w in pals) * LARG * f <= larg and linhas * f * 1.08 <= altt:
                fs = f
                break
        return f'<div class="tx" style="font-size:{fs:.2f}mm">{t.replace("___", chr(60) + "span class=lac></span>")}</div>'

    def seta(p):
        if p["seta"] == "dobrada":
            return ""
        return '<span class="ar ra">&#9654;</span>' if p["saida"] == "dir" else '<span class="ar rd">&#9660;</span>'

    def tabela(resp):
        out = []
        for r in range(R):
            out.append("<tr>")
            for c in range(C):
                if g[r][c] != "Q":
                    out.append(f'<td class="L"><div class="in">{marca.get((r, c), "")}{g[r][c] if resp else ""}</div></td>')
                    continue
                bg = PASTEL[(r * 3 + c * 5) % len(PASTEL)]
                ps = porq.get((r, c), [])
                if not ps:
                    out.append(f'<td class="Q V" style="background:{bg}"><div class="in"></div></td>')
                elif len(ps) == 1:
                    p = ps[0]
                    out.append(f'<td class="Q" style="background:{bg}"><div class="in"><div class="h1 {p["saida"]}">'
                               f'{conteudo(p, False)}</div>{seta(p)}</div></td>')
                else:
                    cima = next((p for p in ps if p["saida"] == "dir"), ps[0])
                    baixo = next(p for p in ps if p is not cima)
                    bg2 = PASTEL[(r * 3 + c * 5 + 3) % len(PASTEL)]
                    out.append(f'<td class="Q" style="background:{bg}"><div class="in duo">'
                               f'<div class="h2 {cima["saida"]}">{conteudo(cima, True)}{seta(cima)}</div>'
                               f'<div class="h2 {baixo["saida"]}" style="background:{bg2}">{conteudo(baixo, True)}{seta(baixo)}</div>'
                               f'</div></td>')
            out.append("</tr>")
        return "\n".join(out)

    print(f"CRUZADINHA - grade {R}x{C} | {len(pal)} palavras | figuras {sum(1 for v in dicas.values() if v['tipo'] == 'figura')}")
    css = f""".cz table {{ border-collapse:collapse; margin:0 auto; table-layout:fixed; width:{cm*C:.2f}mm; border:2px solid #222; }}
.cz td {{ width:{cm:.2f}mm; height:{cm:.2f}mm; padding:0; border:1px solid #444; overflow:hidden; box-sizing:border-box; }}
.cz td.L {{ background:#fff; font-size:{cm*0.55:.2f}mm; font-weight:bold; color:#1c7ed6; text-align:center; }}
.cz .in {{ width:100%; height:{cm-0.3:.2f}mm; position:relative; display:flex; align-items:center; justify-content:center; overflow:hidden; }}
.cz .in.duo {{ flex-direction:column; }}
.cz .h1 {{ width:100%; height:100%; display:flex; align-items:center; justify-content:center; box-sizing:border-box; }}
.cz .h2 {{ width:100%; height:50%; position:relative; display:flex; align-items:center; justify-content:center; box-sizing:border-box; }}
.cz .h2 + .h2 {{ border-top:1px solid #444; }}
.cz .dir {{ padding-right:2.2mm; }} .cz .baixo {{ padding-bottom:1.8mm; }}
.cz .h2.dir {{ padding-right:2mm; }} .cz .h2.baixo {{ padding-bottom:1.4mm; }}
.cz .tx {{ font-weight:bold; line-height:1.05; text-align:center; padding:0 0.4mm; }}
.cz .lac {{ display:inline-block; width:1.7em; border-bottom:0.3mm solid #222; }}
.cz .ar {{ position:absolute; color:#c2255c; font-size:{cm*0.18:.2f}mm; line-height:1; }}
.cz .ra {{ right:0.2mm; top:50%; transform:translateY(-50%); }} .cz .rd {{ bottom:0; left:50%; transform:translateX(-50%); }}
.cz .sb {{ position:absolute; left:0.3mm; top:0.3mm; width:{cm*0.3:.2f}mm; height:{cm*0.3:.2f}mm; }}
.cz td.V {{ background-image:radial-gradient(#ffffff 18%, transparent 19%); background-size:3mm 3mm; }}
.cz .banner {{ background:#c2255c; color:#fff; border-radius:3.5mm; text-align:center; padding:1.2mm 5mm 1.6mm; margin-bottom:4mm; }}
.cz .banner h1 {{ margin:0; font-size:16pt; color:#ffd43b; text-shadow:2px 2px 0 rgba(0,0,0,.35); }}
.cz .banner p {{ margin:0.2mm 0 0; font-size:9.5pt; }}"""
    titulo = cfg.get("titulo", "Cruzadinha")
    instr = cfg.get("instrucao") or "Escreva o nome de cada definição nos quadradinhos seguindo as setas."
    jogo = f'<div class="sec cz"><div class="banner"><h1>{titulo}</h1><p>{instr}</p></div><table>{tabela(False)}</table></div>'
    resp = f'<div class="sec cz"><div class="banner"><h1>Respostas</h1><p>{titulo}</p></div><table>{tabela(True)}</table></div>'
    return css, jogo, resp, [p["palavra"] for p in pal]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    m = sp.add_parser("montar")
    m.add_argument("--nivel", type=int, default=2)
    m.add_argument("--dicionario", default="palavras_cruzadinha.tsv")
    m.add_argument("--excluir")
    m.add_argument("--saida", default="grade.json")
    m.add_argument("--seed", type=int, default=1)
    m.add_argument("--grades", type=int, default=300)
    m.add_argument("--tempo", type=int, default=90, help="tempo máximo (s)")
    m.add_argument("--paciencia", type=int, default=30, help="para se a melhor grade não melhorar por N segundos")
    m.add_argument("--padroes", default="padroes.json")
    p = sp.add_parser("padroes", help="gera a biblioteca de desenhos de grade (uma vez)")
    p.add_argument("--nivel", type=int, default=2)
    p.add_argument("--qtd", type=int, default=150)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--saida", default="padroes.json")
    a = ap.parse_args()
    montar(a) if a.cmd == "montar" else gerar_padroes(a)
