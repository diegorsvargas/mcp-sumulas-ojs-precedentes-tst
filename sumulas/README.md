# Banco de Súmulas Trabalhistas

Sistema de busca de **Súmulas, Orientações Jurisprudenciais e Precedentes Normativos do TST** e das **Súmulas do TRT da 4ª Região**, com 1.434 enunciados (vigentes e cancelados).

## Como usar

**Site (recomendado):** abra `index.html` — publicado pelo GitHub Pages em `/sumulas/`. Também funciona offline: basta abrir o arquivo no navegador.

- Digite um número (`331`) para buscar pela numeração em todas as fontes.
- Use prefixos para restringir: `sum 9`, `oj 394`, `oj sdi2 10`, `oj sdc 5`, `pn 5`, `trt4 50`.
- Ou digite palavras: `horas extras`. Todas as palavras precisam aparecer; não diferencia acentos nem maiúsculas.
- `"dano moral"` (entre aspas) busca o trecho exato; `-cancelada` exclui uma palavra.
- Filtros por fonte, por situação (vigentes, canceladas ou todas) e opção de buscar também no histórico de redação.
- Cada resultado tem: íntegra, histórico de redação, **Copiar texto** (citação pronta) e **Copiar link** direto para o enunciado.

**Planilha:** `entregas/Sumulas_TST_Banco_de_Busca.xlsx`
- Aba **Busca**: painel com campos de número, até 3 palavras/trechos, fonte e situação. Mostra quantos resultados, uma lista com prévia e link "Abrir", e um leitor com a íntegra e o histórico do resultado escolhido.
- Abas de leitura: Súmulas TST, **Súmulas TST Canceladas** (separadas), OJs TST, Precedentes Normativos, Súmulas TRT4, e OJs-PNs-TRT4 Canceladas.
- Fórmulas clássicas (sem FILTRO dinâmico): funciona no Excel 2010+, Excel 365, LibreOffice e Google Planilhas.

**Textos formatados (.md):** `entregas/Sumulas_TST_formatadas.md` (pedido principal), `entregas/OJs_e_Precedentes_Normativos_TST.md` e `entregas/Sumulas_TRT4.md`. Quebras de linha e hifenizações do PDF foram desfeitas; cabeçalho em destaque; histórico com as redações anteriores em itálico; duas linhas em branco entre um enunciado e outro.

## Arquitetura

Sem servidor, sem banco pago, sem login: os dados ficam embutidos na própria página (JSON de ~1,5 MB) e a busca roda no navegador. Hospedagem gratuita no GitHub Pages.

```
fontes/     livro oficial do TST em RTF (+ cópia .txt para leitura) e PDF do TRT4
scripts/    parsers e geradores (Python 3, sem dependências pagas)
data/       base estruturada em JSON (um registro por enunciado)
app/        modelo da página
entregas/   .md formatados e planilha .xlsx
index.html  sistema de busca (gerado)
```

### Regerar tudo

```bash
cd sumulas/scripts
python3 parse_tst_livro.py && python3 parse_tst_julgados.py && python3 parse_trt4.py
python3 gerar_md.py && python3 gerar_excel.py && python3 gerar_site.py
```

Requer LibreOffice (para ler o .rtf), `pdftotext` (poppler-utils) e o pacote Python `xlsxwriter`, todos gratuitos.

### Fonte do TST: livro oficial em RTF

A fonte do TST é o livro oficial de Súmulas, OJs e PNs na **versão RTF** (tst.jus.br/web/guest/livro-de-sumulas-ojs-e-pns), salvo em `fontes/Livro_TST_Sumulas_OJs_PNs.rtf`, com os cancelados marcados em vermelho. O parser `scripts/parse_tst_livro.py` usa a própria formatação do livro:
- **vermelho:** enunciado, item ou alínea cancelado. No site, o trecho aparece em vermelho, e a súmula vigente com partes canceladas recebe a etiqueta "Itens cancelados".
- **azul:** tese reafirmada em IRR (recurso repetitivo). No site, aparece num quadro abaixo do enunciado.
- **itálico no histórico:** redação antiga.

Ao final, o parser confere se todas as séries estão completas e se a cor do cabeçalho bate com o texto "(cancelada)".

**Para atualizar o TST:** baixe a versão RTF nova do livro, substitua o .rtf em `fontes/`, ajuste `livro_atualizado_ate` em `fontes/atualizacoes_tst.json` e rode os comandos acima. Atos publicados depois do livro e ainda não incorporados a ele podem ser registrados em `atos`, no mesmo arquivo. O script `scripts/atualizacoes.py` aplica esses atos.

### Julgados do Pleno e da SDI-Plena (processos suspensos)

O arquivo `fontes/TST_julgados_pleno_processos_suspensos.csv` contém a tabela "Processos Suspensos para o Tribunal Pleno – Julgados" (tst.jus.br/web/guest/processos-suspensos-pleno/julgados). São 216 julgamentos de IUJ, incidentes de inconstitucionalidade e revisão ou cancelamento de súmulas e OJs. A tabela foi exportada pelo Claude in Chrome, porque o site do TST bloqueia acesso automatizado. `scripts/parse_tst_julgados.py` gera `data/tst_julgados.json`.

No site, os julgados aparecem como o tipo de decisão "Julgados do Pleno e da SDI-Plena", com o tema, o resultado e o botão "Abrir processo no TST". 143 processos antigos só têm link para o sistema antigo do TST, que pode não abrir. Os julgados não entram na planilha. Para atualizar, exporte a tabela de novo com as mesmas colunas, substitua o CSV e rode `parse_tst_julgados.py` e os geradores.

**Monitor automático:** toda segunda-feira o GitHub Actions (`.github/workflows/monitor-juslaboris.yml`) consulta o Juslaboris, a biblioteca digital do TST, que aceita acesso automatizado (o site do TST e o do TRT4 bloqueiam). Se houver resolução nova sobre súmulas, OJs ou PNs, ele abre uma issue com o texto do ato. Para incorporar, baixe o livro RTF atualizado do TST ou registre o ato em `atualizacoes_tst.json`, e rode os geradores. Se o ato não muda nada, registre-o em `conferidos_sem_alteracao`. Para rodar o monitor à mão: `python3 scripts/monitorar_juslaboris.py`.

**TRT4:** o site do TRT4 bloqueia robôs. Para atualizar, baixe o PDF de súmulas, substitua `fontes/Sumulas_TRT4.pdf` e rode os comandos acima.

O conector MCP lê `data/base.json` do site publicado. Depois do merge, ele passa a responder com a base nova em até 1 hora, sem novo deploy.

> Os textos vêm da extração automática dos documentos oficiais. Confira a redação no site do tribunal antes de citar em peças.
