"""Lê um .rtf (via LibreOffice, convertido para HTML) e devolve a lista de
parágrafos com o texto, a cor de cada trecho e se o parágrafo é itálico.

No livro do TST: vermelho (#ff0000) = cancelado; azul (#0070c0) = tese
firmada em IRR (incidente de recursos repetitivos); itálico = redação antiga
no histórico."""
import re
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

VERMELHO = "#ff0000"
AZUL = "#0070c0"
BLOCOS = ("p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "td")


def rtf_para_html(rtf: Path) -> str:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:  # Windows: o instalador não põe o LibreOffice no PATH
        for pasta in (r"C:\Program Files\LibreOffice\program", r"C:\Program Files (x86)\LibreOffice\program"):
            exe = Path(pasta) / "soffice.exe"
            if exe.exists():
                soffice = str(exe)
                break
    if not soffice:
        raise SystemExit("É preciso o LibreOffice (comando soffice) para ler o .rtf.")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([soffice, "--headless", "--convert-to", "html", "--outdir", tmp, str(rtf)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
        return (Path(tmp) / (rtf.stem + ".html")).read_text(encoding="utf-8", errors="replace")


class _Leitor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pars, self.cur, self.cores, self.italico = [], None, [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in BLOCOS:
            estilo = (a.get("style") or "").lower()
            self.cur = {"trechos": [], "italico_p": "font-style: normal" not in estilo}
            self.cores, self.italico = [], 0
        elif tag in ("i", "em"):
            self.italico += 1
        elif tag == "font":
            self.cores.append((a.get("color") or "").lower())
        elif tag == "span":
            m = re.search(r"color:\s*(#[0-9a-f]{6})", (a.get("style") or "").lower())
            self.cores.append(m.group(1) if m else "")
        elif tag == "br" and self.cur is not None:
            self.cur["trechos"].append([" ", "", False])

    def handle_endtag(self, tag):
        if tag in ("font", "span") and self.cores:
            self.cores.pop()
        elif tag in ("i", "em"):
            self.italico = max(0, self.italico - 1)
        elif tag in BLOCOS and self.cur is not None:
            self._fechar()

    def handle_data(self, d):
        if self.cur is None:
            return
        cor = next((c for c in reversed(self.cores) if c), "")
        self.cur["trechos"].append([re.sub(r"\s+", " ", d), cor, self.italico > 0])

    def _fechar(self):
        # junta trechos vizinhos da mesma cor
        junt = []
        for txt, cor, it in self.cur["trechos"]:
            if junt and junt[-1][1] == cor:
                junt[-1][0] += txt
                junt[-1][2] = junt[-1][2] and it
            else:
                junt.append([txt, cor, it])
        texto = re.sub(r"\s+", " ", "".join(t for t, _, _ in junt)).strip()
        if texto:
            def conta(f):
                return sum(len(t.replace(" ", "")) for t, c, i in junt if f(c, i))
            n = max(1, len(texto.replace(" ", "")))
            self.pars.append({
                "texto": texto,
                "vermelho": conta(lambda c, i: c == VERMELHO) / n,
                "azul": conta(lambda c, i: c == AZUL) / n,
                "italico": self.cur["italico_p"] or conta(lambda c, i: i) / n > 0.5,
                "trechos_vermelhos": [re.sub(r"\s+", " ", t).strip() for t, c, _ in junt
                                      if c == VERMELHO and t.strip()],
            })
        self.cur = None


def paragrafos(rtf: Path):
    leitor = _Leitor()
    leitor.feed(rtf_para_html(rtf))
    return leitor.pars
