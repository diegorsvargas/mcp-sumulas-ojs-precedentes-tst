"""Gera a base unificada (data/base.json) e os arquivos .md formatados."""
import json
from datetime import date
from atualizacoes import aplicar
from comum import DADOS, RAIZ, sem_acento

ENTREGAS = RAIZ / "entregas"
TST_FONTE = ("Texto extraído do livro oficial do TST (versão RTF, atualizada até 14/12/2026): cabeçalho em "
             "destaque, teses reafirmadas em IRR e histórico de redação com as redações anteriores em itálico.")
TRT4_FONTE = ("Texto reconstruído a partir da extração do PDF oficial: quebras de linha e hifenizações "
              "desfeitas, cabeçalho em destaque, histórico de redação com as redações anteriores em itálico.")
SEP = "\n\n\n"  # duas linhas em branco entre um enunciado e outro


def carregar():
    sum_tst = json.loads((DADOS / "tst_sumulas.json").read_text(encoding="utf-8"))
    oj_pn = json.loads((DADOS / "tst_oj_pn.json").read_text(encoding="utf-8"))
    trt4 = json.loads((DADOS / "trt4_sumulas.json").read_text(encoding="utf-8"))
    for r in sum_tst:
        r["rotulo"] = "Súmula TST"
    for r in trt4:
        r["rotulo"] = "Súmula TRT4"
    print("atualizações aplicadas:", aplicar(sum_tst + oj_pn))
    return sum_tst, oj_pn, trt4


def bloco_md(r):
    linhas = [f"### {r['cabecalho']}", ""]
    for p in r["enunciado"]:
        linhas += [p, ""]
    for x in r.get("irr", []):
        linhas += [f"**Tese reafirmada em {x['cabecalho']}**", ""]
        for p in x["texto"]:
            linhas += [p, ""]
    if r["historico"]:
        linhas += ["**Histórico:**", ""]
        for h in r["historico"]:
            if h["tipo"] == "evento":
                linhas += [h["texto"], ""]
            else:
                linhas += [f"> *{h['texto'].replace('*', '')}*", ""]
    return "\n".join(linhas).rstrip()


def escrever_md(nome, titulo, registros, nota="", fonte_txt=TST_FONTE):
    vig = sum(r["status"] == "Vigente" for r in registros)
    cab = [
        f"# {titulo}", "",
        f"Total: **{len(registros)}** enunciados ({vig} vigentes e {len(registros) - vig} cancelados).", "",
        fonte_txt, "",
    ]
    if nota:
        cab += [nota, ""]
    cab += [f"Gerado em {date.today():%d/%m/%Y}.", "", "---"]
    corpo = SEP.join(bloco_md(r) for r in registros)
    (ENTREGAS / nome).write_text("\n".join(cab) + SEP + corpo + "\n", encoding="utf-8")


def texto_busca(r, com_historico=False):
    partes = [r["sigla"], r["titulo"], r["situacao"], " ".join(r["enunciado"])]
    partes += [x["cabecalho"] + " " + " ".join(x["texto"]) for x in r.get("irr", [])]
    if com_historico:
        partes += [h["texto"] for h in r["historico"]]
    return sem_acento(" ".join(partes)).lower()


def main():
    ENTREGAS.mkdir(exist_ok=True)
    sum_tst, oj_pn, trt4 = carregar()
    escrever_md("Sumulas_TST_formatadas.md", "Súmulas do Tribunal Superior do Trabalho", sum_tst)
    escrever_md("OJs_e_Precedentes_Normativos_TST.md",
                "Orientações Jurisprudenciais e Precedentes Normativos do TST", oj_pn,
                "Ordem: Tribunal Pleno/Órgão Especial, SBDI-I, SBDI-I Transitória, SBDI-II, SDC e Precedentes Normativos.")
    escrever_md("Sumulas_TRT4.md", "Súmulas do TRT da 4ª Região (RS)", trt4, fonte_txt=TRT4_FONTE)
    arq_julg = DADOS / "tst_julgados.json"
    julgados = json.loads(arq_julg.read_text(encoding="utf-8")) if arq_julg.exists() else []
    base = sum_tst + oj_pn + trt4 + julgados
    for r in base:
        r.setdefault("rotulo", r["tipo"])
    (DADOS / "base.json").write_text(json.dumps(base, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("base:", len(base), "registros")


if __name__ == "__main__":
    main()
