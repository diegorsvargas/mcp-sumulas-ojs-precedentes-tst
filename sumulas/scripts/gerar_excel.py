"""Gera a planilha Excel com painel de busca (aba "Busca"), abas de leitura
por tipo e uma aba-base oculta que alimenta as fórmulas.

As fórmulas usam apenas funções clássicas (INDEX, MATCH, SEARCH, SUBSTITUTE),
então funcionam no Excel 2010+, Excel 365, LibreOffice e Google Planilhas."""
import json
import math
import sys
import xlsxwriter
from comum import DADOS, RAIZ, sem_acento

SAIDA = RAIZ / "entregas" / "Sumulas_TST_Banco_de_Busca.xlsx"
if len(sys.argv) > 1:
    SAIDA = sys.argv[1]
LIM = 32000  # limite prático de caracteres por célula no Excel
N_RES = 200  # linhas de resultado no painel
FONTES = ["Todas", "Súmula TST", "OJ SBDI-I", "OJ SBDI-II", "OJ SBDI-I Transitória", "OJ SDC", "OJ TP/OE",
          "PN", "Súmula TRT4"]

base = json.loads((DADOS / "base.json").read_text(encoding="utf-8"))
# a planilha cobre os enunciados; os julgados do Pleno ficam só no site
base = [r for r in base if r["tipo"] != "Julgado do Pleno"]


def textos_irr(r):
    return ["TESE REAFIRMADA EM " + x["cabecalho"] + "\n" + "\n".join(x["texto"]) for x in r.get("irr", [])]


def enunciado(r):
    return "\n\n".join(r["enunciado"] + textos_irr(r))[:LIM]


def historico(r):
    t = "\n\n".join(("• " if h["tipo"] == "evento" else "      ") + h["texto"] for h in r["historico"])
    return t[:LIM] + ("…" if len(t) > LIM else "")


def busca(r):
    return sem_acento(" ".join([r["sigla"], r["titulo"], r["situacao"], " ".join(r["enunciado"] + textos_irr(r))])).lower()[:LIM]


wb = xlsxwriter.Workbook(str(SAIDA))
wb.set_properties({"title": "Banco de Súmulas Trabalhistas", "subject": "Súmulas, OJs e PNs do TST e Súmulas do TRT4",
                   "comments": "Painel de busca por número e palavras-chave"})
wb.set_calc_mode("auto")

AZUL, AZUL_CL, CINZA, VERM = "#1F3A5F", "#E8EEF6", "#F4F5F7", "#B42318"
f = {
    "titulo": wb.add_format({"bold": True, "font_size": 18, "font_color": "white", "bg_color": AZUL, "valign": "vcenter", "indent": 1}),
    "sub": wb.add_format({"italic": True, "font_color": "#44546A", "text_wrap": True, "valign": "top"}),
    "rot": wb.add_format({"bold": True, "align": "right", "valign": "vcenter", "font_color": AZUL}),
    "inp": wb.add_format({"bg_color": "#FFF8DC", "border": 2, "border_color": "#C9A227", "font_size": 12, "valign": "vcenter"}),
    "dica": wb.add_format({"font_color": "#667085", "italic": True, "font_size": 9, "valign": "vcenter", "text_wrap": True}),
    "kpi": wb.add_format({"bold": True, "font_size": 22, "font_color": AZUL, "align": "center", "valign": "vcenter", "bg_color": AZUL_CL}),
    "kpirot": wb.add_format({"font_color": "#44546A", "align": "center", "valign": "vcenter", "bg_color": AZUL_CL, "text_wrap": True}),
    "sec": wb.add_format({"bold": True, "font_color": "white", "bg_color": "#2E5C8A", "indent": 1, "valign": "vcenter"}),
    "leit_cab": wb.add_format({"bold": True, "text_wrap": True, "valign": "top", "font_size": 11, "bg_color": AZUL_CL, "border": 1, "border_color": "#B8C7DB"}),
    "leit": wb.add_format({"text_wrap": True, "valign": "top", "font_size": 11, "border": 1, "border_color": "#B8C7DB"}),
    "leit_hist": wb.add_format({"text_wrap": True, "valign": "top", "font_size": 9, "font_color": "#475467", "border": 1, "border_color": "#D0D5DD", "bg_color": "#FAFAFA"}),
    "th": wb.add_format({"bold": True, "font_color": "white", "bg_color": AZUL, "text_wrap": True, "valign": "vcenter", "align": "center", "border": 1}),
    "td": wb.add_format({"text_wrap": True, "valign": "top", "font_size": 10, "border": 1, "border_color": "#E4E7EC"}),
    "tdc": wb.add_format({"text_wrap": True, "valign": "top", "align": "center", "font_size": 10, "border": 1, "border_color": "#E4E7EC"}),
    "link": wb.add_format({"font_color": "#1D4ED8", "underline": 1, "valign": "top", "align": "center", "font_size": 10, "border": 1, "border_color": "#E4E7EC"}),
    "wrap": wb.add_format({"text_wrap": True, "valign": "top", "font_size": 10}),
    "wrap_b": wb.add_format({"text_wrap": True, "valign": "top", "font_size": 10, "bold": True}),
    "wrap_h": wb.add_format({"text_wrap": True, "valign": "top", "font_size": 9, "font_color": "#475467"}),
    "ctr": wb.add_format({"valign": "top", "align": "center", "font_size": 10, "bold": True}),
    "verm": wb.add_format({"valign": "top", "font_size": 10, "bold": True, "font_color": VERM, "text_wrap": True}),
}

# ---------------------------------------------------------------- abas de leitura
ABAS = [
    ("Súmulas TST", lambda r: r["rotulo"] == "Súmula TST" and r["status"] == "Vigente"),
    ("Súmulas TST Canceladas", lambda r: r["rotulo"] == "Súmula TST" and r["status"] == "Cancelada"),
    ("OJs TST", lambda r: r["tipo"] == "Orientação Jurisprudencial" and r["status"] == "Vigente"),
    ("Precedentes Normativos", lambda r: r["tipo"] == "Precedente Normativo" and r["status"] == "Vigente"),
    ("Súmulas TRT4", lambda r: r["tribunal"] == "TRT4" and r["status"] == "Vigente"),
    ("OJs-PNs-TRT4 Canceladas", lambda r: r["rotulo"] != "Súmula TST" and r["status"] == "Cancelada"),
]

painel = wb.add_worksheet("Busca")
local = {}  # id -> referência da linha na aba de leitura


def altura(textos_larguras):
    linhas = 1
    for t, larg in textos_larguras:
        n = sum(max(1, math.ceil(len(p) / (larg * 1.15))) for p in (t or "").split("\n"))
        linhas = max(linhas, n)
    return min(409, 13.5 * linhas + 6)


for nome, filtro in ABAS:
    ws = wb.add_worksheet(nome)
    regs = [r for r in base if filtro(r)]
    com_fonte = nome in ("OJs TST", "OJs-PNs-TRT4 Canceladas")
    cols = (["Fonte"] if com_fonte else []) + ["Nº", "Sigla", "Título", "Situação / publicação", "Enunciado", "Histórico de redação"]
    larg = ([16] if com_fonte else []) + [6, 14, 34, 30, 80, 60]
    ws.write(0, 0, f"{nome} — {len(regs)} registros", wb.add_format({"bold": True, "font_size": 14, "font_color": AZUL}))
    ws.write_url(0, len(cols) - 1, "internal:'Busca'!A1", string="← Voltar ao painel de busca")
    for i, w in enumerate(larg):
        ws.set_column(i, i, w)
    linhas = []
    for r in regs:
        sit = r["situacao"] or ""
        if r.get("publicacao"):
            sit = (sit + " — " if sit else "") + r["publicacao"]
        linhas.append(([r["rotulo"]] if com_fonte else []) + [r["numero"], r["sigla"], r["titulo"], sit, enunciado(r), historico(r)])
    ws.add_table(1, 0, 1 + len(linhas), len(cols) - 1, {
        "data": linhas, "style": "Table Style Light 9", "autofilter": True,
        "columns": [{"header": c, "header_format": f["th"]} for c in cols],
        "name": "T_" + "".join(ch for ch in sem_acento(nome) if ch.isalnum()),
    })
    off = 1 if com_fonte else 0
    for i, (r, ln) in enumerate(zip(regs, linhas)):
        lin = 2 + i
        ws.set_row(lin, altura([(ln[off + 3], larg[off + 3]), (ln[off + 4], larg[off + 4]), (ln[off + 5], larg[off + 5] * 1.2)]))
        ws.write(lin, off + 0, ln[off + 0], f["ctr"])
        ws.write(lin, off + 1, ln[off + 1], f["wrap_b"])
        ws.write(lin, off + 2, ln[off + 2], f["wrap_b"])
        ws.write(lin, off + 3, ln[off + 3], f["verm"] if r["status"] == "Cancelada" else f["wrap"])
        ws.write(lin, off + 4, ln[off + 4], f["wrap"])
        ws.write(lin, off + 5, ln[off + 5], f["wrap_h"])
        if com_fonte:
            ws.write(lin, 0, ln[0], f["wrap"])
        local[r["id"]] = f"'{nome}'!A{lin + 1}"
    ws.freeze_panes(2, off + 3)
    ws.set_row(1, 30)

# ---------------------------------------------------------------- base oculta
bs = wb.add_worksheet("Base")
cab_base = ["ID", "Fonte", "Nº", "Sigla", "Título", "Status", "Situação", "Enunciado", "Histórico", "TextoBusca", "Corresponde", "Acumulado", "Local", "Cabeçalho"]
bs.write_row(0, 0, cab_base, f["th"])
N = len(base)
ULT = N + 1  # última linha (1-based)
P = "Busca"
for i, r in enumerate(base):
    lin = i + 1  # 0-based
    L = lin + 1  # 1-based
    bs.write_row(lin, 0, [r["id"], r["rotulo"], r["numero"], r["sigla"], r["titulo"], r["status"], r["situacao"],
                          enunciado(r), historico(r), busca(r)])
    cond = (f'=IF(AND(OR({P}!$D$5="",C{L}=IFERROR(VALUE({P}!$D$5),-1)),'
            f'OR({P}!$Z$6="",ISNUMBER(SEARCH({P}!$Z$6,J{L}))),'
            f'OR({P}!$Z$7="",ISNUMBER(SEARCH({P}!$Z$7,J{L}))),'
            f'OR({P}!$Z$8="",ISNUMBER(SEARCH({P}!$Z$8,J{L}))),'
            f'OR({P}!$D$9="Todas",B{L}={P}!$D$9),'
            f'OR({P}!$D$10="Todas",AND({P}!$D$10="Vigentes",F{L}="Vigente"),AND({P}!$D$10="Canceladas",F{L}="Cancelada"))),1,0)')
    bs.write_formula(lin, 10, cond, None, 1)
    bs.write_formula(lin, 11, f"=K{L}" if lin == 1 else f"=L{L - 1}+K{L}", None, lin)
    bs.write(lin, 12, local.get(r["id"], ""))
    bs.write(lin, 13, r["cabecalho"])
bs.hide()

# ---------------------------------------------------------------- painel de busca
def normaliza(ref):
    expr = f"LOWER(TRIM({ref}))"
    for a, b in [("á", "a"), ("à", "a"), ("â", "a"), ("ã", "a"), ("é", "e"), ("ê", "e"), ("í", "i"), ("ó", "o"),
                 ("ô", "o"), ("õ", "o"), ("ú", "u"), ("ü", "u"), ("ç", "c")]:
        expr = f'SUBSTITUTE({expr},"{a}","{b}")'
    return "=" + expr


ws = painel
ws.hide_gridlines(2)
ws.set_column("A:A", 2)
ws.set_column("B:B", 6)
ws.set_column("C:C", 22)
ws.set_column("D:D", 30)
ws.set_column("E:E", 12)
ws.set_column("F:F", 46)
ws.set_column("G:G", 14)
ws.set_column("H:H", 70)
ws.set_column("I:I", 10)
ws.set_column("Z:Z", 20, None, {"hidden": True})
ws.set_row(0, 40)
ws.merge_range("B1:I1", "Banco de Súmulas Trabalhistas — Painel de Busca", f["titulo"])
ws.set_row(1, 30)
ws.merge_range("B2:I2", "Preencha os campos amarelos (todos são opcionais e se combinam). A lista abaixo atualiza sozinha. "
               "Para ler o texto completo de um resultado, digite o número dele (coluna #) em \"Ler resultado nº\".", f["sub"])

campos = [
    (4, "Nº do enunciado", "", "Ex.: 331 (deixe em branco para buscar só por palavra)"),
    (5, "Palavra ou trecho 1", "", "Ex.: horas extras — sem diferença entre maiúsculas e acentos"),
    (6, "Palavra ou trecho 2", "", "Opcional: o resultado precisa conter as duas"),
    (7, "Palavra ou trecho 3", "", "Opcional"),
    (8, "Fonte", "Todas", "Súmula TST, OJ SBDI-I, PN, Súmula TRT4…"),
    (9, "Situação", "Todas", "Todas, Vigentes ou Canceladas"),
    (10, "Ler resultado nº", 1, "Número da coluna # da lista abaixo"),
]
for lin, rot, val, dica in campos:
    ws.set_row(lin, 22)
    ws.merge_range(lin, 1, lin, 2, rot, f["rot"])
    ws.write(lin, 3, val, f["inp"])
    ws.write(lin, 5, dica, f["dica"])
ws.data_validation("D9", {"validate": "list", "source": FONTES})
ws.data_validation("D10", {"validate": "list", "source": ["Todas", "Vigentes", "Canceladas"]})
ws.data_validation("D11", {"validate": "integer", "criteria": ">=", "value": 1,
                           "input_title": "Ler resultado", "input_message": "Digite o nº (coluna #) do resultado que deseja ler."})
ws.data_validation("D5", {"validate": "any", "input_title": "Número", "input_message": "Digite só o número. Ex.: 85"})
for z, linha in ((6, 6), (7, 7), (8, 8)):
    ws.write_formula(f"Z{z}", normaliza(f"D{linha}"), None, "")

# indicadores
ws.merge_range("G5:G7", "", f["kpi"])
ws.write_formula("G5", f"=Base!L{ULT}", f["kpi"], N)
ws.merge_range("G8:G9", "resultados encontrados", f["kpirot"])
ws.merge_range("H5:H11", "", f["sub"])
ws.write("H5", "Dicas:\n• Busque por número + fonte (ex.: 9 + Súmula TST).\n• Combine até 3 palavras/trechos (todos devem aparecer).\n"
         "• Use * como curinga: \"terceiriz*\".\n• As abas ao lado trazem o texto integral com histórico, "
         "e o link \"Abrir\" leva direto ao enunciado.\n• Canceladas ficam em abas próprias.", f["sub"])
ws.write_formula("Z11", f"=IFERROR(MATCH(D11,Base!$L$2:$L${ULT},0),\"\")", None, 1)

# leitor
ws.set_row(12, 22)
ws.merge_range("B13:I13", "Leitura do resultado selecionado", f["sec"])
ws.set_row(13, 48)
ws.set_row(14, 230)
ws.set_row(15, 150)
r0 = base[0]


def idx(col, z="$Z$11"):
    return f'=IF({z}="","",INDEX(Base!${col}$2:${col}${ULT},{z}))'


ws.merge_range("B14:I14", "", f["leit_cab"])
ws.write_formula("B14", f'=IF($Z$11="","Nenhum resultado para os critérios informados.",INDEX(Base!$B$2:$B${ULT},$Z$11)&"  |  "&INDEX(Base!$N$2:$N${ULT},$Z$11)&"  |  Situação: "&INDEX(Base!$F$2:$F${ULT},$Z$11))',
                 f["leit_cab"], f"{r0['rotulo']}  |  {r0['cabecalho']}  |  Situação: {r0['status']}")
ws.merge_range("B15:I15", "", f["leit"])
ws.write_formula("B15", idx("H"), f["leit"], enunciado(r0))
ws.merge_range("B16:I16", "", f["leit_hist"])
ws.write_formula("B16", f'=IF($Z$11="","","HISTÓRICO DE REDAÇÃO:"&CHAR(10)&INDEX(Base!$I$2:$I${ULT},$Z$11))', f["leit_hist"],
                 "HISTÓRICO DE REDAÇÃO:\n" + historico(r0))

# lista de resultados
ws.set_row(17, 22)
ws.merge_range("B18:I18", f"Resultados (até {N_RES} primeiros; refine a busca se houver mais)", f["sec"])
ws.set_row(18, 28)
heads = {1: "#", 2: "Fonte", 3: "Sigla", 4: "Nº", 5: "Título", 6: "Situação", 7: "Prévia do enunciado", 8: "Abrir"}
# colunas: B=#, C=Fonte, D=Sigla, E=Nº, F=Título, G=Situação, H=Prévia, I=Abrir
for c, t in heads.items():
    ws.write(18, c, t, f["th"])
for k in range(1, N_RES + 1):
    lin = 18 + k  # 0-based
    L = lin + 1
    r = base[k - 1] if k <= N else None
    ws.set_row(lin, 54)
    ws.write_formula(lin, 25, f'=IF(B{L}="","",MATCH(B{L},Base!$L$2:$L${ULT},0))', None, k)
    ws.write_formula(lin, 1, f'=IF({k}<=Base!$L${ULT},{k},"")', f["tdc"], k)
    z = f"$Z{L}"
    ws.write_formula(lin, 2, f'=IF({z}="","",INDEX(Base!$B$2:$B${ULT},{z}))', f["td"], r["rotulo"] if r else "")
    ws.write_formula(lin, 3, f'=IF({z}="","",INDEX(Base!$D$2:$D${ULT},{z}))', f["td"], r["sigla"] if r else "")
    ws.write_formula(lin, 4, f'=IF({z}="","",INDEX(Base!$C$2:$C${ULT},{z}))', f["tdc"], r["numero"] if r else "")
    ws.write_formula(lin, 5, f'=IF({z}="","",INDEX(Base!$E$2:$E${ULT},{z}))', f["td"], r["titulo"] if r else "")
    ws.write_formula(lin, 6, f'=IF({z}="","",INDEX(Base!$F$2:$F${ULT},{z}))', f["tdc"], r["status"] if r else "")
    prev = (enunciado(r)[:280] + ("…" if len(enunciado(r)) > 280 else "")) if r else ""
    ws.write_formula(lin, 7, f'=IF({z}="","",LEFT(INDEX(Base!$H$2:$H${ULT},{z}),280)&IF(LEN(INDEX(Base!$H$2:$H${ULT},{z}))>280,"…",""))', f["td"], prev)
    ws.write_formula(lin, 8, f'=IF({z}="","",IF(INDEX(Base!$M$2:$M${ULT},{z})="","",HYPERLINK("#"&INDEX(Base!$M$2:$M${ULT},{z}),"Abrir")))', f["link"], "Abrir" if r else "")

# destaque de canceladas na lista
ws.conditional_format(f"B20:I{19 + N_RES}", {"type": "formula", "criteria": '=$G20="Cancelada"',
                                               "format": wb.add_format({"font_color": VERM})})
ws.conditional_format("B14:I14", {"type": "formula", "criteria": '=ISNUMBER(SEARCH("Cancelada",$B$14))',
                                  "format": wb.add_format({"font_color": VERM})})
ws.activate()
ws.set_first_sheet()
wb.close()
print("Excel gerado:", SAIDA)
