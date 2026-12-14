"""Aplica sobre a base os atos publicados depois do Livro de Súmulas usado em
fontes/ (cancelamentos totais ou de itens), listados em
fontes/atualizacoes_tst.json. Chamado por gerar_md.py; não altera os
arquivos de fontes/ nem os JSON gerados pelos parsers."""
import json
import re

from comum import FONTES

ARQUIVO = FONTES / "atualizacoes_tst.json"


def _arquivo():
    if not ARQUIVO.exists():
        return {}
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def carregar_atos():
    return _arquivo().get("atos", [])


def handles_conhecidos():
    """Atos já incorporados ou conferidos sem alteração (usado pelo monitor)."""
    d = _arquivo()
    return {a["handle"] for a in d.get("atos", []) + d.get("conferidos_sem_alteracao", [])}


def _genero(r):
    return "cancelado" if r["tipo"].startswith("Precedente") else "cancelada"


def _situacao_anterior(r):
    """O que vinha depois do título no cabeçalho original: '(mantida) - Res. ...'."""
    inicio = f"{r['sigla']} {r['titulo']}"
    cab = r["cabecalho"]
    resto = cab[len(inicio):] if cab.startswith(inicio) else cab
    return resto.lstrip(" .").strip()


def _registrar_anterior(r, rotulo):
    anterior = _situacao_anterior(r)
    if anterior:
        r["historico"].insert(0, {"tipo": "evento", "texto": f"{rotulo}: {anterior}"})


def _cancelar(r, ato, alt):
    _registrar_anterior(r, "Situação anterior ao cancelamento")
    r["historico"].insert(0, {
        "tipo": "evento",
        "texto": f"{r['tipo']} {_genero(r)} ({alt['motivo']}) - {ato['publicacao']}",
    })
    r["status"] = "Cancelada"
    r["situacao"] = _genero(r)
    r["publicacao"] = ato["publicacao"]
    r["cabecalho"] = f"{r['sigla']} {r['titulo']} ({r['situacao']}) - {ato['publicacao']}"


def _cancelar_itens(r, ato, alt):
    marcados = set()
    for i, p in enumerate(r["enunciado"]):
        for item in alt["itens"]:
            romano, _, alinea = item.partition("-")
            if not re.match(rf"{romano}\s*[-–]\s", p):
                continue
            if alinea:
                r["enunciado"][i] = f"[Alínea \"{alinea}\" cancelada - {ato['ato']}] {p}"
            else:
                r["enunciado"][i] = f"[Item cancelado - {ato['ato']}] {p}"
            marcados.add(item)
    faltando = set(alt["itens"]) - marcados
    if faltando:
        raise ValueError(f"{r['id']}: itens não encontrados {sorted(faltando)}")
    rotulo = alt["rotulo_itens"]
    plural = "cancelados" if "itens" in rotulo else "cancelado"
    _registrar_anterior(r, "Situação anterior")
    r["historico"].insert(0, {
        "tipo": "evento",
        "texto": f"{rotulo[0].upper() + rotulo[1:]} {plural} ({alt['motivo']}) - {ato['publicacao']}",
    })
    r["situacao"] = f"{rotulo} {plural}"
    r["publicacao"] = ato["publicacao"]
    r["cabecalho"] = f"{r['sigla']} {r['titulo']} ({r['situacao']}) - {ato['publicacao']}"


ACOES = {"cancelar": _cancelar, "cancelar_itens": _cancelar_itens}


def aplicar(registros):
    """Aplica os atos em ordem cronológica. Retorna quantas alterações fez."""
    por_id = {r["id"]: r for r in registros}
    total = 0
    for ato in sorted(carregar_atos(), key=lambda a: a["data"]):
        for alt in ato["alteracoes"]:
            r = por_id.get(alt["id"])
            if r is None:
                raise KeyError(f"{ato['ato']}: id inexistente na base: {alt['id']}")
            ACOES[alt["acao"]](r, ato, alt)
            total += 1
    return total
