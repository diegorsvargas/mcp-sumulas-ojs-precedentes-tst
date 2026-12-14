"""Extrai Súmulas, Orientações Jurisprudenciais e Precedentes Normativos do TST
do livro oficial em RTF (fontes/Livro_TST_Sumulas_OJs_PNs.rtf, baixado em
tst.jus.br/web/guest/livro-de-sumulas-ojs-e-pns, com os cancelados em vermelho)
e gera data/tst_sumulas.json e data/tst_oj_pn.json.

Além do texto, aproveita a formatação do livro:
- vermelho: enunciado, item ou alínea cancelado (vira `marcas` no registro);
- azul: tese reafirmada em IRR (vira `irr` no registro);
- itálico no histórico: redação antiga (tipo "texto"); o resto é evento."""
import json
import re
import sys

from comum import DADOS, FONTES, espacos
from rtf_paragrafos import paragrafos

RTF = FONTES / "Livro_TST_Sumulas_OJs_PNs.rtf"

SERIES = {  # chave do livro -> (tipo, órgão, rótulo, prefixo do id, sigla)
    "SÚMULA": ("Súmula", "", "Súmula TST", "tst-sum", "SUM"),
    "OJ-TP/OE": ("Orientação Jurisprudencial", "Tribunal Pleno/Órgão Especial", "OJ TP/OE", "tst-oj-tpoe", "OJ-TP/OE"),
    "OJ-SDI1T": ("Orientação Jurisprudencial", "SBDI-I Transitória", "OJ SBDI-I Transitória", "tst-oj-sdi1t", "OJ-SDI1T"),
    "OJ-SDI1": ("Orientação Jurisprudencial", "SBDI-I", "OJ SBDI-I", "tst-oj-sdi1", "OJ-SDI1"),
    "OJ-SDI2": ("Orientação Jurisprudencial", "SBDI-II", "OJ SBDI-II", "tst-oj-sdi2", "OJ-SDI2"),
    "OJ-SDC": ("Orientação Jurisprudencial", "SDC", "OJ SDC", "tst-oj-sdc", "OJ-SDC"),
    "PN": ("Precedente Normativo", "SDC", "PN", "tst-pn", "PN"),
}
ESPERADO = {"SÚMULA": 463, "OJ-TP/OE": 13, "OJ-SDI1T": 79, "OJ-SDI1": 421,
            "OJ-SDI2": 158, "OJ-SDC": 38, "PN": 120}
CABECALHO = re.compile(r"^(S\s?ÚMULA|OJ-SDI1T|OJ-SDI1|OJ-SDI2|OJ-SDC|OJ-TP/OE|PN)\s?-\s?(\d+)(?!\d)\s*")
IRR = re.compile(r"^IRR\s?-\s?\d+")
LIXO = re.compile(
    r"^([A-H]\s?-\s?\d+|Orientaç(ão|ões) Jurisprudencia(l|is)\b.*|ORIENTAÇÕES JURISPRUDENCIAIS.*|"
    r"Precedentes Normativos.*|Súmulas|SÚMULAS|Legenda:?|SBDI\s?[-–]?\s?I+|SDC|[-–]\s?Transitória\s?[-–]|"
    r"do|(do )?Tribunal Superior do Trabalho.*|Iterativa\s?-\s?Notória\s?-\s?Atual.*)$")
EVENTO = re.compile(
    r"^(Redação original|Súmula|Item|Itens|Inserid|Orientação|Precedente|OJ|Cancelad|Republicad|"
    r"Incorporad|Mantid|Alterad|Nova|Revista pela|Letra|Título|Conversão|Ex-|Editada|Res\.|DJ|DEJT|\(|-)")


def _grupos(texto):
    """Parênteses de primeiro nível: lista de (início, fim, conteúdo)."""
    grupos, nivel, ini = [], 0, 0
    for i, c in enumerate(texto):
        if c == "(":
            if nivel == 0:
                ini = i
            nivel += 1
        elif c == ")" and nivel:
            nivel -= 1
            if nivel == 0:
                grupos.append((ini, i + 1, texto[ini + 1:i].strip()))
    return grupos


def _eh_situacao(conteudo):
    c = conteudo.lstrip("\"“'")
    if re.match(r"^(arts?\.|lei\b|Lei\b|ex-|DL\b)", c):
        return False
    return bool(re.match(r"^([a-zà-ú]|DJ\b|DEJT\b|Inserid|Res\.)", c))


def analisa_cabecalho(corpo):
    """'PRAZO JUDICIAL (mantida) – Res. 121/2003, DJ ...' -> título, situação, publicação."""
    sit = [g for g in _grupos(corpo) if _eh_situacao(g[2])]
    m2 = re.search(r"\s[-–—]\s*(Res\.|RA\b|DJ\b|DEJT\b)", corpo)
    corte = min([x for x in (sit[0][0] if sit else None, m2.start() if m2 else None) if x is not None]
                or [len(corpo)])
    titulo = corpo[:corte].strip(" .-–")
    textuais = [g[2] for g in sit if not re.match(r"^(DJ|DEJT)\b", g[2])]
    situacao = espacos("; ".join(textuais))
    depois = corpo[sit[-1][1]:] if sit else corpo[corte:]
    publicacao = espacos(depois).strip(" .-–—")
    if not publicacao:
        datas = [g[2] for g in sit if re.match(r"^(DJ|DEJT)\b", g[2])]
        publicacao = datas[-1] if datas else ""
    return titulo, situacao, publicacao


def cancelado_pelo_texto(situacao):
    for parte in situacao.lower().split("; "):
        if re.match(r"^(cancelad[ao](?! (a parte|o item|os itens))|cancelamento mantido)", parte):
            return True
    return False


def eh_historico_texto(p):
    t = p["texto"]
    if re.match(r"^(Nº\s?\d|\d+\s?[.-]\s|\(\.\.\.\))", t):
        return True
    if p["italico"]:
        # eventos curtos às vezes vêm em itálico ("Redação original - Res. ...")
        curto = len(t) < 160 and re.search(r"\b(Res\.|RA|DJ|DEJT|Inserida)\b", t)
        return not (curto and EVENTO.match(t))
    return not EVENTO.match(t) and len(t) > 200 and not re.search(r"\b(Res\.|DEJT)\s", t[:120])


def montar(serie, numero, cab_p, corpo):
    tipo, orgao, rotulo, prefixo, sigla = SERIES[serie]
    cab = CABECALHO.sub(lambda m: f"{serie}-{numero} ", cab_p["texto"]).strip()
    titulo, situacao, publicacao = analisa_cabecalho(cab[len(f"{serie}-{numero} "):])
    enunciado, marcas, irr, historico = [], [], [], []
    no_hist = False
    for p in corpo:
        t = p["texto"]
        if t.startswith("Histórico"):
            no_hist = True
            continue
        if p["azul"] > 0.5:  # tese de IRR
            if IRR.match(t) or not irr:
                irr.append({"cabecalho": t, "texto": []})
            else:
                irr[-1]["texto"].append(t)
            continue
        if no_hist:
            historico.append({"tipo": "texto" if eh_historico_texto(p) else "evento", "texto": t})
        else:
            if p["vermelho"] > 0.9:
                marcas.append({"p": len(enunciado), "trechos": []})
            elif p["trechos_vermelhos"]:
                trechos = [x for x in p["trechos_vermelhos"] if len(x) > 3 and x in t]
                if trechos:
                    marcas.append({"p": len(enunciado), "trechos": trechos})
            enunciado.append(t)
    cancelado = cancelado_pelo_texto(situacao)
    reg = {
        "id": f"{prefixo}-{numero}", "tribunal": "TST", "tipo": tipo, "orgao": orgao,
        "sigla": f"{sigla}-{numero}", "rotulo": rotulo, "numero": numero, "titulo": titulo,
        "situacao": situacao, "publicacao": publicacao,
        "status": "Cancelada" if cancelado else "Vigente",
        "cabecalho": cab, "enunciado": enunciado, "historico": historico,
    }
    if marcas and not cancelado:
        reg["marcas"] = marcas
    if irr:
        reg["irr"] = irr
    # conferência: o vermelho do cabeçalho deve bater com o texto "(cancelada)"
    reg["_vermelho_cab"] = cab_p["vermelho"] > 0.5
    return reg


def main():
    pars = paragrafos(RTF)
    inicio = next(i for i, p in enumerate(pars) if re.match(r"^S\s?ÚMULA\s?-\s?1(?!\d)", p["texto"]))
    registros, atual = [], None
    for p in pars[inicio:]:
        t = p["texto"]
        if t.startswith("Índice Remissivo"):
            break
        m = CABECALHO.match(t)
        if m:
            serie = m.group(1).replace(" ", "")
            atual = [serie, int(m.group(2)), p, []]
            registros.append(atual)
        elif atual and not LIXO.match(t):
            atual[3].append(p)
    regs = [montar(*r) for r in registros]

    problemas = []
    for serie, n in ESPERADO.items():
        nums = [r["numero"] for r in regs if r["sigla"].startswith(SERIES[serie][4] + "-")]
        faltam = sorted(set(range(1, n + 1)) - set(nums))
        if len(nums) != n or faltam:
            problemas.append(f"{serie}: {len(nums)} lidos, esperado {n}, faltam {faltam}")
    divergentes = [r["id"] for r in regs if r["_vermelho_cab"] != (r["status"] == "Cancelada")]
    for r in regs:
        del r["_vermelho_cab"]

    sumulas = [r for r in regs if r["tipo"] == "Súmula"]
    ojpn = [r for r in regs if r["tipo"] != "Súmula"]
    ordem = list(SERIES)
    ojpn.sort(key=lambda r: (ordem.index(next(k for k, v in SERIES.items() if v[3] == r["id"].rsplit("-", 1)[0])),
                             r["numero"]))
    sumulas.sort(key=lambda r: r["numero"])
    (DADOS / "tst_sumulas.json").write_text(json.dumps(sumulas, ensure_ascii=False, indent=1), encoding="utf-8")
    (DADOS / "tst_oj_pn.json").write_text(json.dumps(ojpn, ensure_ascii=False, indent=1), encoding="utf-8")

    canc = sum(r["status"] == "Cancelada" for r in regs)
    print(f"TST: {len(sumulas)} súmulas, {len(ojpn)} OJs/PNs, {canc} cancelados, "
          f"{sum('marcas' in r for r in regs)} com itens cancelados, {sum('irr' in r for r in regs)} com tese de IRR")
    if divergentes:
        print("Atenção: cor do cabeçalho diverge do texto em", len(divergentes), "registros:", ", ".join(divergentes))
    if problemas:
        print("ERRO:", *problemas, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
