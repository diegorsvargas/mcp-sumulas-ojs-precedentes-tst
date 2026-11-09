"""Extrai as Orientações Jurisprudenciais (TP/OE, SBDI-I, SBDI-I Transitória,
SBDI-II, SDC) e os Precedentes Normativos do TST a partir do arquivo .md
(texto do livro oficial) e gera data/tst_oj_pn.json."""
import json
import re
from comum import FONTES, DADOS, Vocabulario, espacos, limpar_texto

MD = (FONTES / "Sumulas_OJ_PN_TST.md").read_text(encoding="utf-8")
TXT = (FONTES / "Sumulas_TST.txt").read_text(encoding="utf-8")
VOC = Vocabulario([TXT, MD])

SERIES = {
    "OJ-TP/OE": ("Orientação Jurisprudencial", "Tribunal Pleno/Órgão Especial", "OJ TP/OE"),
    "OJ-SDI1T": ("Orientação Jurisprudencial", "SBDI-I Transitória", "OJ SBDI-I Transitória"),
    "OJ-SDI1": ("Orientação Jurisprudencial", "SBDI-I", "OJ SBDI-I"),
    "OJ-SDI2": ("Orientação Jurisprudencial", "SBDI-II", "OJ SBDI-II"),
    "OJ-SDC": ("Orientação Jurisprudencial", "SDC", "OJ SDC"),
    "PN": ("Precedente Normativo", "SDC", "PN"),
}
INICIO = re.compile(r"(?<![\w(/-])(OJ-(?:TP/OE|SDI1T|SDI1|SDI2|SDC)|PN)-(\d+)\s+(?=[A-ZÁÉÍÓÚÂÊÔÇÃÕ\"“*0-9])")
LIXO = re.compile(
    r"^(#.*|Orientação Jurisprudencial (da|do) .*|SBDI\s*[-–]\s*I+( Transitória)?|SDC|Precedentes Normativos|"
    r"PRECEDENTES NORMATIVOS|TRIBUNAL PLENO / ÓRGÃO ESPECIAL|[A-H]\s*-\s*\d+|Iterativa - Notória - Atual.*)$")
DATA = r"\d{1,2}(?:[./]\d{1,2})?[./]\d{1,2}[./]\d{4}"
INICIO_FRASE = re.compile(r"^(?:[A-Z]{2,}\s\d|[A-ZÁÉÍÓÚÂÊÔ][a-záéíóúâêôãõç]|[AOÉÀ] |[IVX]+\s*[-–]\s|Nº|\d+\.\s|\"|“)")
EVENTO = re.compile(
    r"(?<!\()\b(Redação original|Nova redação|Redação alterada|Republicad[ao]|"
    r"(?:OJ|Orientação Jurisprudencial|Precedente Normativo|Precedente|Súmula)\s+(?:alterad|cancelad|mantid|restabelecid|revisad)[ao]s?|"
    r"Ite(?:m|ns)\s+[IVX, e]+\s+(?:alterado|cancelado|acrescentado|inserido)|Cancelad[ao] pela|Inserid[ao] em)")


def texto_da_secao():
    fim = MD.index("# Índice Remissivo")
    ini = MD.index("TRIBUNAL PLENO / ÓRGÃO ESPECIAL")
    linhas = [espacos(l) for l in MD[ini:fim].split("\n")]
    linhas = [l for l in linhas if l and not LIXO.match(l)]
    out = ""
    for l in linhas:
        if out.endswith("-") and re.search(r"[A-Za-zÀ-ÿ]-$", out):
            out = VOC.juntar(out, l)
        else:
            out += (" " if out else "") + l
    return out


def hifeniza(t):
    return re.sub(r"([A-Za-zÀ-ÖØ-öø-ÿ]+-) ([A-Za-zÀ-ÖØ-öø-ÿ]+)",
                  lambda m: VOC.juntar(m.group(1), m.group(2)), t)


def corte_apos_data(t, exigir_balanco=True):
    """Posição onde termina o trecho de publicação (após uma data) e começa
    uma frase nova. Retorna None se não achar."""
    for m in re.finditer(DATA + r"\)?\.?", t):
        fim = m.end()
        prefixo = t[:fim]
        if exigir_balanco and prefixo.count("(") > prefixo.count(")"):
            continue
        resto = t[fim:].lstrip()
        if not resto or resto.startswith("Histórico:"):
            return fim
        if INICIO_FRASE.match(resto) and not re.match(r"^(Res|Republicad|Referência|Lei|DJ|DEJT)\b", resto):
            return fim
    return None


def separa_cabecalho(t):
    k = corte_apos_data(t)
    if k is None:
        k = corte_apos_data(t, exigir_balanco=False)
    if k is None:
        # sem data: cabeçalho termina no fechamento do último parêntese de situação
        m = None
        for m2 in re.finditer(r"\)", t[:400]):
            pre = t[:m2.end()]
            if pre.count("(") == pre.count(")") and INICIO_FRASE.match(t[m2.end():].lstrip()):
                m = m2
                break
        k = m.end() if m else None
    if k is None:
        return t, ""
    return t[:k].strip(), t[k:].strip()


def itens(t):
    partes = re.split(r"\s(?=(?:[IVX]+)\s*[-–]\s+[A-ZÁÉÍÓÚÂÊÔ\"“])", t)
    return [limpar_texto(p) for p in partes if p.strip()]


def historico(t):
    if not t:
        return []
    pos = [m.start() for m in EVENTO.finditer(t)]
    if not pos or pos[0] != 0:
        pos = [0] + pos
    segs = [t[a:b].strip() for a, b in zip(pos, pos[1:] + [len(t)])]
    out = []
    for s in segs:
        if not s:
            continue
        if EVENTO.match(s):
            k = corte_apos_data(s, exigir_balanco=False)
            if k is not None and k < len(s):
                out.append({"tipo": "evento", "texto": limpar_texto(s[:k])})
                for p in itens(s[k:]):
                    out.append({"tipo": "texto", "texto": p})
            else:
                out.append({"tipo": "evento", "texto": limpar_texto(s)})
        else:
            for p in itens(s):
                out.append({"tipo": "texto", "texto": p})
    return out


def analisa(cab, sigla):
    corpo = re.sub(r"^\S+\s*", "", cab, count=1)
    m = re.search(r"\s\(", corpo)
    m2 = re.search(r"\s[-–—]\s*(Res\.|RA\b|DJ\b|Inserida)", corpo)
    corte = min([x.start() for x in (m, m2) if x] or [len(corpo)])
    titulo = corpo[:corte].strip(" .-–")
    parens = re.findall(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", corpo[corte:])
    situacao = "; ".join(p for p in parens if not re.match(r"^(DJ|DEJT)\b", p))
    cancel = bool(re.search(r"\(\s*(cancelad[ao](?! (a parte|o item|os itens))|cancelamento mantido)", corpo, re.I))
    return titulo, situacao, cancel


def main():
    texto = hifeniza(texto_da_secao())
    marcas = list(INICIO.finditer(texto))
    registros, vistos = [], set()
    for i, m in enumerate(marcas):
        serie, num = m.group(1), int(m.group(2))
        bloco = texto[m.start(): marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)].strip()
        if (serie, num) in vistos:
            continue
        vistos.add((serie, num))
        h = bloco.find("Histórico:")
        principal, hist = (bloco, "") if h < 0 else (bloco[:h].strip(), bloco[h + len("Histórico:"):].strip())
        cab, corpo = separa_cabecalho(principal)
        tipo, orgao, rotulo = SERIES[serie]
        titulo, situacao, cancel = analisa(cab, serie)
        registros.append({
            "id": f"tst-{serie.lower().replace('/', '')}-{num}",
            "tribunal": "TST",
            "tipo": tipo,
            "orgao": orgao,
            "sigla": f"{serie}-{num}",
            "rotulo": rotulo,
            "numero": num,
            "titulo": titulo,
            "situacao": situacao,
            "publicacao": "",
            "status": "Cancelada" if cancel else "Vigente",
            "cabecalho": limpar_texto(cab.lstrip("*")).replace(f"{serie}-{num} *", f"{serie}-{num} "),
            "enunciado": itens(corpo),
            "historico": historico(hist),
        })
    (DADOS / "tst_oj_pn.json").write_text(json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in SERIES:
        ns = sorted(r["numero"] for r in registros if r["sigla"].rsplit("-", 1)[0] == s)
        falt = sorted(set(range(1, max(ns) + 1)) - set(ns)) if ns else []
        canc = sum(1 for r in registros if r["sigla"].rsplit("-", 1)[0] == s and r["status"] == "Cancelada")
        print(f"{s}: {len(ns)} (máx {max(ns) if ns else 0}), canceladas {canc}, faltando {falt[:30]}{'...' if len(falt) > 30 else ''}")


if __name__ == "__main__":
    main()
