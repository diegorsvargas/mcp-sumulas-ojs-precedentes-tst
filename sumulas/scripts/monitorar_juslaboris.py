"""Procura no Juslaboris (biblioteca digital do TST) resoluções sobre súmulas,
OJs e precedentes normativos que ainda não estão na base.

Uso:  python3 monitorar_juslaboris.py [--saida novidades.md]

Sai com código 0 e não escreve nada quando não há novidade. Quando há, imprime
um resumo (e grava em --saida, em Markdown) com título, data, link, ementa e o
texto extraído de cada ato, para alguém conferir e registrar as mudanças em
fontes/atualizacoes_tst.json. Usa só a biblioteca padrão do Python.
"""
import argparse
import html
import json
import re
import sys
import urllib.parse
import urllib.request

from atualizacoes import handles_conhecidos
from comum import FONTES

BASE = "https://juslaboris.tst.jus.br"
# Só interessam atos posteriores à data do livro oficial usado em fontes/.
CORTE = json.loads((FONTES / "atualizacoes_tst.json").read_text(encoding="utf-8")).get("livro_atualizado_ate", "2017-12-31")
CONSULTAS = [
    'dc.type.ato:Resolução AND dc.type.genre:Jurisprudência',
    'subject:Súmula AND author:"Tribunal Superior do Trabalho" AND dateIssued:[2025 TO 2100]',
    'subject:"Orientação jurisprudencial" AND dateIssued:[2025 TO 2100]',
    'subject:"Precedente normativo" AND dateIssued:[2025 TO 2100]',
]
AGENTE = "monitor-banco-sumulas/1.0 (GitHub Actions; consulta semanal)"


def baixar(url, json_=False, tentativas=3):
    cab = {"User-Agent": AGENTE}
    if json_:
        cab["Accept"] = "application/json"
    erro = None
    for _ in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=60) as r:
                dados = r.read().decode("utf-8", "replace")
                return json.loads(dados) if json_ else dados
        except Exception as e:  # rede instável: tenta de novo
            erro = e
    raise RuntimeError(f"falha ao acessar {url}: {erro}")


def buscar(consulta):
    """Itera (handle, título, data) de todas as páginas de uma consulta."""
    inicio = 0
    while True:
        q = urllib.parse.urlencode({"query": consulta, "rpp": 100, "start": inicio})
        xml = baixar(f"{BASE}/open-search/discover?{q}")
        entradas = re.findall(r"<entry>(.*?)</entry>", xml, re.S)
        for e in entradas:
            titulo = html.unescape(re.search(r"<title>(.*?)</title>", e, re.S).group(1)).strip()
            handle = re.search(r"hdl\.handle\.net/([^\"<]+)", e).group(1)
            data = re.search(r"<dc:date>(.*?)<", e)
            yield handle, titulo, data.group(1)[:10] if data else ""
        total = int(re.search(r"totalResults>(\d+)", xml).group(1))
        inicio += 100
        if not entradas or inicio >= total:
            return


def detalhes(handle):
    item = baixar(f"{BASE}/rest/handle/{handle}?expand=metadata,bitstreams", json_=True)
    md = {}
    for m in item.get("metadata", []):
        md.setdefault(m["key"], []).append(m["value"])
    texto = ""
    for b in item.get("bitstreams") or []:
        if b["name"].endswith(".pdf.txt"):
            texto = baixar(BASE + "/rest" + b["retrieveLink"])
            break
    return md, texto


def eh_do_tst(md):
    autores = " ".join(md.get("dc.contributor.author", []))
    return "Tribunal Superior do Trabalho" in autores


def novidades():
    conhecidos = handles_conhecidos()
    candidatos = {}
    for consulta in CONSULTAS:
        for handle, titulo, data in buscar(consulta):
            if data > CORTE and handle not in conhecidos and titulo.startswith(("Resolução", "Ato")):
                candidatos[handle] = (titulo, data)
    achados = []
    for handle, (titulo, data) in sorted(candidatos.items(), key=lambda x: x[1][1]):
        md, texto = detalhes(handle)
        if not eh_do_tst(md):
            continue
        ementa = " ".join(md.get("dc.description.abstract", []))
        if not re.search(r"s[úu]mula|orienta[çc][ãa]o jurisprudencial|precedente normativo", ementa + texto, re.I):
            continue
        achados.append({"handle": handle, "titulo": titulo, "data": data,
                        "ementa": ementa, "texto": texto.strip()})
    return achados


def relatorio(achados):
    linhas = ["Atos do TST publicados no Juslaboris que ainda não estão em "
              "`sumulas/fontes/atualizacoes_tst.json`:", ""]
    for a in achados:
        linhas += [f"## {a['titulo']} ({a['data']})", "",
                   f"Link: https://hdl.handle.net/{a['handle']}", "",
                   f"**Ementa:** {a['ementa']}", "",
                   "<details><summary>Texto extraído</summary>", "", "```", a["texto"][:60000], "```",
                   "", "</details>", ""]
    linhas += ["Para incorporar: registre as mudanças em `sumulas/fontes/atualizacoes_tst.json` "
               "(em `atos`, com o `handle` acima) e rode os geradores. Se o ato não muda nenhum "
               "enunciado, registre-o em `conferidos_sem_alteracao`. Um ato registrado deixa de aparecer aqui."]
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida")
    args = ap.parse_args()
    achados = novidades()
    if not achados:
        print("Nenhuma novidade no Juslaboris.")
        return 0
    texto = relatorio(achados)
    print(texto)
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            f.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
