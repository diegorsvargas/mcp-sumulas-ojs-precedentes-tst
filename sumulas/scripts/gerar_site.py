"""Monta a página do sistema de busca com os dados embutidos.

Gera sumulas/index.html (GitHub Pages, funciona também offline abrindo o
arquivo) e, opcionalmente, uma versão sem cabeçalho HTML para Artifact."""
import json
import re
import sys
from comum import DADOS, RAIZ

tpl = (RAIZ / "app" / "template.html").read_text(encoding="utf-8")
dados = (DADOS / "base.json").read_text(encoding="utf-8")
json.loads(dados)  # valida
dados = dados.replace("</", "<\\/")
corpo = tpl.replace("/*__DADOS__*/", dados)

pagina = ("<!doctype html>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"utf-8\">\n"
          "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
          "</head>\n<body>\n" + corpo + "\n</body>\n</html>\n")
(RAIZ / "index.html").write_text(pagina, encoding="utf-8")
print("index.html:", round(len(pagina.encode()) / 1e6, 2), "MB")

if len(sys.argv) > 1:  # versão Artifact: sem links de download (bloqueados no visualizador)
    art = re.sub(r"<!--REPO-ONLY-->.*?<!--/REPO-ONLY-->", "", corpo, flags=re.S)
    open(sys.argv[1], "w", encoding="utf-8").write(art)
    print("artifact:", sys.argv[1])
