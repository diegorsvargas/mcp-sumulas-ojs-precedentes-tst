"""Reconstrói as Súmulas do TST a partir do .txt extraído do PDF oficial
(quebras de linha do PDF preservadas) e gera data/tst_sumulas.json."""
import json
import re
from comum import FONTES, DADOS, Vocabulario, espacos, unir_linhas, limpar_texto, DATA_FIM

TXT = (FONTES / "Sumulas_TST.txt").read_text(encoding="utf-8")
MD = (FONTES / "Sumulas_OJ_PN_TST.md").read_text(encoding="utf-8")
VOC = Vocabulario([TXT, MD])

LIXO = {"Súmulas", "SÚMULAS"}
ITEM = re.compile(r"^([IVXL]+\s*[-–—.]\s*\S|[a-z]\)\s|\(\.\.\.\)|Nº\s*\d|\d+\.\s+[A-ZÁÉÍÓÚ])")
EVENTO = re.compile(
    r"^(Redação original|Redação alterada|Nova redação|Súmula\s+(alterada|mantida|cancelada|restabelecida|"
    r"restaurada|incorporada|revisada|republicada)|Revista pela|Cancelada pela|Republicad|Incorporad|"
    r"Ite(?:m|ns)\s+[IVXL, e]+\s+(alterad|cancelad|acrescentad|inserid|incluíd)|Letra\s+\S+\s+alterad|"
    r"Res\.\s*\d|RA\s+\d|\(redação\s)", re.I)


def linhas_limpas():
    out = []
    for ln in TXT.split("\n"):
        s = espacos(ln)
        if s in LIXO:
            continue
        # "nº" + "s" quebrados em linhas separadas -> "nºs"
        if s == "s" and out and espacos(out[-1]).endswith("nº"):
            out[-1] = out[-1].rstrip() + "s"
            continue
        ln = re.sub(r"(Nº\s*\d+)([A-ZÁÉÍÓÚ])", r"\1 \2", ln)
        out.append(ln.rstrip())
    return out


def blocos():
    """Divide o arquivo em blocos, um por súmula."""
    atual = None
    for ln in linhas_limpas():
        m = re.match(r"^SUM-(\d+)(\s|$)", ln)
        if m:
            if atual:
                yield atual
            atual = {"numero": int(m.group(1)), "linhas": [ln]}
        elif atual is not None:
            atual["linhas"].append(ln)
    if atual:
        yield atual


def fim_cabecalho(linhas):
    """Índice (exclusivo) da última linha do cabeçalho em negrito."""
    acum = ""
    for i, ln in enumerate(linhas[:14]):
        s = espacos(ln)
        tem_data = re.search(r"\d{1,2}[./]\d{1,2}[./]\d{4}", acum)
        aberto = acum.count("(") - acum.count(")")
        if i > 0 and tem_data and aberto <= 0 and re.match(r"^([A-ZÁÉÍÓÚÂÊÔ][a-záéíóúâêôãõç]|[AOÉÀ]\s)", s) \
                and not re.match(r"^(Res|Republicad|Referência|Lei|Pleno|Tribunal)\b", s):
            return i
        acum += " " + s
        aberto = acum.count("(") - acum.count(")")
        if DATA_FIM.search(s) and aberto <= 0 and not s.endswith(")"):
            return i + 1
    # fallback: cabeçalho até a primeira linha que começa com maiúscula+minúscula
    for i, ln in enumerate(linhas[1:6], 1):
        if re.match(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]", espacos(ln)):
            return i
    return 1


def largura(linhas):
    tam = sorted(len(espacos(l)) for l in linhas if espacos(l))
    if not tam:
        return 70
    return tam[int(len(tam) * 0.9)] if len(tam) > 3 else max(tam)


def paragrafos(linhas, historico=False):
    """Agrupa linhas em parágrafos usando marcadores de item, eventos de
    histórico e o comprimento da linha (a última linha de um parágrafo
    justificado é mais curta)."""
    w = largura(linhas)
    pars, cur, cur_evento = [], [], False

    def fecha():
        nonlocal cur, cur_evento
        if cur:
            pars.append({"evento": cur_evento, "linhas": cur})
        cur, cur_evento = [], False

    for ln in linhas:
        s = espacos(ln)
        if not s:
            continue
        if s in {".", ")", ";"} and cur:
            cur.append(s)
            continue
        e_evento = historico and bool(EVENTO.match(s))
        if (ITEM.match(s) or e_evento) and cur:
            # "Res." logo após um evento ainda aberto é continuação do evento
            if not (cur_evento and re.match(r"^(Res\.|RA\s)", s) and not DATA_FIM.search(espacos(cur[-1]))):
                fecha()
        if not cur:
            cur_evento = e_evento
        cur.append(s)
        curta = len(s) < w * 0.8 and not s.endswith("-")
        if cur_evento and DATA_FIM.search(s):
            fecha()
        elif curta and (re.search(r"[.;:)]$", s) or (historico and not cur_evento)):
            fecha()
    fecha()
    out = []
    for p in pars:
        t = unir_linhas(p["linhas"], VOC)
        if t:
            out.append({"tipo": "evento" if p["evento"] else "texto", "texto": t})
    return out


def analisa_cabecalho(cab, numero):
    corpo = re.sub(r"^SUM-\d+\s*", "", cab)
    m = re.search(r"\s\(", corpo)
    m2 = re.search(r"\s[-–—]\s*(Res\.|RA\b|DJ\b)", corpo)
    corte = min([x.start() for x in (m, m2) if x] or [len(corpo)])
    titulo = corpo[:corte].strip(" .-–")
    resto = corpo[corte:].strip()
    paren = re.match(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", resto)
    situacao = paren.group(1) if paren else ""
    publicacao = resto[paren.end():].strip(" -–—") if paren else resto.strip(" -–—")
    sit = situacao.lower()
    cancelada = bool(re.match(r"^(cancelad[ao](?! (a parte|o item|os itens))|cancelamento mantido)", sit))
    return titulo, situacao, publicacao, cancelada


def main():
    registros = []
    for b in blocos():
        ls = b["linhas"]
        k = fim_cabecalho(ls)
        cab = unir_linhas(ls[:k], VOC)
        corpo = ls[k:]
        hi = next((i for i, l in enumerate(corpo) if espacos(l) == "Histórico:"), None)
        enun = corpo if hi is None else corpo[:hi]
        hist = [] if hi is None else corpo[hi + 1:]
        titulo, situacao, publicacao, cancelada = analisa_cabecalho(cab, b["numero"])
        registros.append({
            "id": f"tst-sum-{b['numero']}",
            "tribunal": "TST",
            "tipo": "Súmula",
            "orgao": "",
            "sigla": f"SUM-{b['numero']}",
            "numero": b["numero"],
            "titulo": titulo,
            "situacao": situacao,
            "publicacao": publicacao,
            "status": "Cancelada" if cancelada else "Vigente",
            "cabecalho": cab,
            "enunciado": [p["texto"] for p in paragrafos(enun)],
            "historico": paragrafos(hist, historico=True),
        })
    DADOS.mkdir(exist_ok=True)
    (DADOS / "tst_sumulas.json").write_text(json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8")
    nums = [r["numero"] for r in registros]
    faltam = sorted(set(range(1, max(nums) + 1)) - set(nums))
    print(len(registros), "súmulas;", sum(r["status"] == "Cancelada" for r in registros), "canceladas; faltando:", faltam)


if __name__ == "__main__":
    main()
