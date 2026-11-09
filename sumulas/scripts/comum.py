"""Funções compartilhadas pelos parsers: limpeza de espaços, reconstrução de
palavras hifenizadas na quebra de linha e montagem de parágrafos."""
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FONTES = RAIZ / "fontes"
DADOS = RAIZ / "data"

PALAVRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:-[A-Za-zÀ-ÖØ-öø-ÿ]+)*")
# Pronomes oblíquos e terminações que sempre mantêm o hífen (conta-se, aplica-lhe...)
CLITICOS = {"se", "lhe", "lhes", "o", "a", "os", "as", "lo", "la", "los", "las",
            "no", "na", "nos", "nas", "á", "ão", "ia", "iam", "ão-se"}
DATA_FIM = re.compile(r"\d{1,2}[./]\d{1,2}[./]\d{2,4}\)?\.?\s*$")


def espacos(s: str) -> str:
    return re.sub(r"[ \t ]+", " ", s).strip()


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


class Vocabulario:
    """Conjunto de palavras vistas inteiras no meio das linhas do corpus,
    usado para decidir se 'pa-' + 'gamento' vira 'pagamento' ou se
    'pré-' + 'avisado' mantém o hífen."""

    def __init__(self, textos):
        self.palavras, self.hifenizadas = set(), set()
        for t in textos:
            for linha in t.split("\n"):
                linha = espacos(linha)
                if linha.endswith("-"):
                    linha = linha.rsplit(" ", 1)[0] if " " in linha else ""
                # tokens no meio de linhas com espaço normal (" pa- gamento" não conta)
                for m in PALAVRA.finditer(linha):
                    w = m.group(0).lower()
                    fim = m.end()
                    if fim < len(linha) and linha[fim] == "-" and (fim + 1 >= len(linha) or linha[fim + 1] == " "):
                        continue
                    if "-" in w:
                        self.hifenizadas.add(w)
                    else:
                        self.palavras.add(w)

    def juntar(self, esquerda: str, direita: str) -> str:
        """Une o fim de uma linha terminada em hífen com o início da seguinte."""
        m1 = re.search(r"([A-Za-zÀ-ÖØ-öø-ÿ]+)-$", esquerda)
        m2 = re.match(r"([A-Za-zÀ-ÖØ-öø-ÿ]+)", direita)
        if not m1 or not m2:
            return esquerda + direita  # ex.: "TST-IRR-849-" + "83.2013" ou "(ex-" + "OJ"
        e, d = m1.group(1), m2.group(1)
        if e[-1].islower() and d[0].isupper():
            return esquerda + direita  # ex-Súmula, anti-Hipótese etc.
        hif = f"{e}-{d}".lower()
        jun = f"{e}{d}".lower()
        if hif in self.hifenizadas and jun not in self.palavras:
            return esquerda + direita
        if jun in self.palavras:
            return esquerda[:-1] + direita
        if d.lower() in CLITICOS:
            return esquerda + direita
        if hif in self.hifenizadas:
            return esquerda + direita
        return esquerda[:-1] + direita


def unir_linhas(linhas, voc: Vocabulario) -> str:
    texto = ""
    for ln in linhas:
        ln = espacos(ln)
        if not ln:
            continue
        if not texto:
            texto = ln
        elif re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]-$", texto):
            texto = voc.juntar(texto, ln)
        elif ln in {".", ",", ";", ":", ")"}:
            texto += ln
        else:
            texto += " " + ln
    return limpar_texto(texto)


def limpar_texto(t: str) -> str:
    t = espacos(t)
    t = re.sub(r"\s+([,;.:)])(?=\s|$)", r"\1", t)
    t = re.sub(r"\(\s+", "(", t)
    # Marcadores de item: "I  -   Texto" -> "I - Texto"
    t = re.sub(r"^([IVXL]+)\s*([-–—])\s*", r"\1 \2 ", t)
    return t


def hifen_inline(texto: str, voc: Vocabulario) -> str:
    """Para textos já unidos com 'pa- gamento' (arquivo .md)."""
    def troca(m):
        return voc.juntar(m.group(1) + "-", m.group(2))
    return re.sub(r"([A-Za-zÀ-ÖØ-öø-ÿ]+-) ([A-Za-zÀ-ÖØ-öø-ÿ]+)",
                  lambda m: troca_md(m, voc), texto)


def troca_md(m, voc):
    e = m.group(1)[:-1]
    d = m.group(2)
    r = voc.juntar(e + "-", d)
    return r
