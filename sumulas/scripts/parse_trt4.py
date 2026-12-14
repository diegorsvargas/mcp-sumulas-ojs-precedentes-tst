"""Extrai as Súmulas do TRT da 4ª Região (RS) do PDF compilado e gera
data/trt4_sumulas.json."""
import json
import re
import subprocess
from comum import FONTES, DADOS, Vocabulario, espacos, unir_linhas, limpar_texto

PDF = FONTES / "Sumulas_TRT4.pdf"
TXT = subprocess.run(["pdftotext", str(PDF), "-"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
VOC = Vocabulario([TXT])
INICIO = re.compile(r"^Súmula\s+n[º°o]\s*(\d+)\s*[-–]\s*(.*)$")
PUBLICACAO = re.compile(r"^(Resolu[çc][ãa]o\s+Adm|Res\.\s*Adm)", re.I)
ITEM = re.compile(r"^([IVX]+\s*[-–]\s|[a-z]\)\s)")


def maiusculas(s):
    letras = [c for c in s if c.isalpha()]
    return letras and sum(c.isupper() for c in letras) / len(letras) > 0.85


def blocos():
    atual = None
    for ln in TXT.replace("\f", "\n").split("\n"):
        m = INICIO.match(espacos(ln))
        if m:
            if atual:
                yield atual
            atual = {"numero": int(m.group(1)), "linhas": [espacos(ln)]}
        elif atual:
            atual["linhas"].append(espacos(ln))
    if atual:
        yield atual


def paragrafos(linhas):
    pars, cur = [], []
    for ln in linhas:
        if not ln:
            if cur:
                pars.append(cur)
            cur = []
            continue
        if ITEM.match(ln) and cur:
            pars.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        pars.append(cur)
    return [unir_linhas(p, VOC) for p in pars if unir_linhas(p, VOC)]


def main():
    registros = []
    for b in blocos():
        ls = b["linhas"]
        # cabeçalho: linha "Súmula nº" + continuações em maiúsculas
        i = 1
        while i < len(ls) and ls[i] and maiusculas(ls[i]) and not ls[i].startswith("("):
            i += 1
        titulo = unir_linhas([INICIO.match(ls[0]).group(2)] + ls[1:i], VOC).strip()
        # nota de situação entre parênteses (cancelada/alterada/revisada)
        while i < len(ls) and not ls[i]:
            i += 1
        nota = []
        if i < len(ls) and ls[i].startswith("("):
            while i < len(ls):
                nota.append(ls[i])
                fechou = ")" in ls[i] and " ".join(nota).count("(") <= " ".join(nota).count(")")
                i += 1
                if fechou:
                    break
        situacao = unir_linhas(nota, VOC).strip("() ")
        resto = ls[i:]
        p = next((k for k, l in enumerate(resto) if PUBLICACAO.match(l)), len(resto))
        enun = paragrafos(resto[:p])
        cauda = resto[p:]
        q = next((k for k, l in enumerate(cauda) if l.startswith("Precedentes")), len(cauda))
        info = [l for l in cauda[:q] if l]
        pub, acordao = [], []
        for l in info:
            (acordao if l.startswith("Acórdão") or acordao else pub).append(l)
        precedentes = [l for l in cauda[q + 1:] if l and re.match(r"^\d", l)]
        sit = situacao.lower()
        cancel = sit.startswith("cancelad") or sit.startswith("revisada pela") or sit.startswith("revogad")
        registros.append({
            "id": f"trt4-sum-{b['numero']}",
            "tribunal": "TRT4",
            "tipo": "Súmula",
            "orgao": "TRT da 4ª Região (RS)",
            "sigla": f"TRT4-SUM-{b['numero']}",
            "numero": b["numero"],
            "titulo": titulo.rstrip("."),
            "situacao": situacao,
            "publicacao": unir_linhas(pub, VOC),
            "status": "Cancelada" if cancel else "Vigente",
            "cabecalho": f"Súmula nº {b['numero']} - {titulo}" + (f" ({situacao})" if situacao else ""),
            "enunciado": enun,
            "historico": ([{"tipo": "evento", "texto": unir_linhas(pub, VOC)}] if pub else [])
                         + ([{"tipo": "evento", "texto": unir_linhas(acordao, VOC)}] if acordao else [])
                         + ([{"tipo": "texto", "texto": "Precedentes: " + "; ".join(precedentes)}] if precedentes else []),
        })
    registros.sort(key=lambda r: r["numero"])
    (DADOS / "trt4_sumulas.json").write_text(json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8")
    ns = [r["numero"] for r in registros]
    print(len(registros), "súmulas TRT4; canceladas:", sum(r["status"] == "Cancelada" for r in registros),
          "; faltando:", sorted(set(range(1, max(ns) + 1)) - set(ns)), "; duplicadas:", len(ns) - len(set(ns)))


if __name__ == "__main__":
    main()
