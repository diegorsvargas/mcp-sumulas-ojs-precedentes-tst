"""Lê fontes/TST_julgados_pleno_processos_suspensos.csv (tabela "Processos Suspensos
para o Tribunal Pleno - Julgados" do site do TST, exportada pelo Claude in Chrome)
e gera data/tst_julgados.json.

São julgamentos do Tribunal Pleno e da SDI-Plena em IUJ, incidentes de
inconstitucionalidade e revisão/cancelamento de súmulas e OJs. Cada registro
traz o tema, o resultado (coluna "observações") e o link para o processo."""
import csv
import json
import re
from datetime import date

from comum import DADOS, FONTES, espacos

CSV = FONTES / "TST_julgados_pleno_processos_suspensos.csv"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main():
    regs, vistos = [], set()
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        for ln in csv.DictReader(f):
            classe, num = espacos(ln["classe"]), espacos(ln["numero_processo"])
            base_id = f"tst-julg-{slug(classe)}-{slug(num)}"
            rid, k = base_id, 2
            while rid in vistos:
                rid, k = f"{base_id}-{k}", k + 1
            vistos.add(rid)
            data_iso = ln["data_julgamento"].strip()
            data_br = date.fromisoformat(data_iso).strftime("%d/%m/%Y") if data_iso else ""
            orgao = espacos(ln["orgao"])
            tema = espacos(ln["tema"])
            obs = espacos(ln["observacoes"])
            situacao = f"{orgao} · julgado em {data_br}" if data_br else f"{orgao} · data de julgamento não informada"
            regs.append({
                "id": rid, "tribunal": "TST", "tipo": "Julgado do Pleno", "orgao": orgao,
                "sigla": f"{classe} {num}", "rotulo": "Julgados Pleno TST", "numero": None,
                "titulo": tema, "situacao": situacao, "publicacao": "",
                "status": "Julgado", "cabecalho": f"{classe} {num} — {tema} ({situacao})",
                "enunciado": [f"Resultado / observações: {obs}"] if obs else [],
                "historico": [], "data": data_iso, "numero_cnj": ln["numero_cnj"].strip(),
                "link": ln["link_processo"].strip(),
                "link_legado": "legada" in ln["tipo_link"],
                "links_adicionais": [u for u in re.split(r"\s*[|;]\s*|\s+", ln["links_adicionais"].strip()) if u.startswith("http")],
            })
    regs.sort(key=lambda r: r["data"] or "0000", reverse=True)
    (DADOS / "tst_julgados.json").write_text(json.dumps(regs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Julgados do Pleno/SDI-Plena: {len(regs)} ({sum(bool(r['link']) for r in regs)} com link, "
          f"{sum(r['link_legado'] for r in regs)} em sistema antigo)")


if __name__ == "__main__":
    main()
