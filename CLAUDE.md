# Banco de Súmulas Trabalhistas — instruções para o Claude

Projeto de **Diego Vargas** (advocacia trabalhista). Converse e escreva **em português do Brasil**, em linguagem simples: o dono do projeto não é programador.

## Regra de ouro (não negociável)

Nada que custe dinheiro ou que dependa do dono para continuar funcionando: **nenhuma** linguagem, biblioteca, banco de dados, serviço ou plataforma paga. Hoje tudo é gratuito: Python, LibreOffice, GitHub Pages, GitHub Actions (cota grátis), Cloudflare Workers (plano grátis).

## O que é o projeto

Sistema de busca de **Súmulas, Orientações Jurisprudenciais (OJs) e Precedentes Normativos (PNs) do TST**, **teses de IRR** (recursos repetitivos), **julgados do Pleno/SDI-Plena** e **Súmulas do TRT da 4ª Região**.

| Peça | Onde | Como chega ao usuário |
|---|---|---|
| Site de busca | `sumulas/index.html` (gerado a partir de `sumulas/app/template.html`) | GitHub Pages → **https://slimlegaltech.me/sumulas/** |
| Planilha Excel com painel de busca | `sumulas/entregas/Sumulas_TST_Banco_de_Busca.xlsx` | download no rodapé do site |
| Textos formatados (.md) | `sumulas/entregas/*.md` | download no rodapé do site |
| Conector MCP para o Claude | `mcp/` (Cloudflare Worker) | **https://sumulas-mcp.slimlegaltech.workers.dev/mcp** |

Repositório: `diegorsvargas/mcp-sumulas-ojs-precedentes-tst` (público; antes se chamava `diegorsvargas.github.io`). O domínio `slimlegaltech.me` está no Namecheap apontando para o GitHub Pages (arquivo `CNAME`).

## Como os dados fluem

```
sumulas/fontes/  ──parse_*.py──►  sumulas/data/*.json  ──gerar_md.py──►  data/base.json
                                                                         ├─ gerar_excel.py ► entregas/*.xlsx
                                                                         ├─ gerar_site.py  ► index.html (dados embutidos)
                                                                         └─ conector MCP lê base.json do site publicado
```

- **TST:** `fontes/Livro_TST_Sumulas_OJs_PNs.rtf` (livro oficial em RTF; cancelados em **vermelho**, teses de IRR em **azul**) → `parse_tst_livro.py` (usa LibreOffice via `rtf_paragrafos.py`).
- **Julgados do Pleno:** `fontes/TST_julgados_pleno_processos_suspensos.csv` (exportado pelo Claude in Chrome, porque o site do TST bloqueia robôs) → `parse_tst_julgados.py`.
- **TRT4:** `fontes/Sumulas_TRT4.pdf` → `parse_trt4.py` (usa `pdftotext`).
- **Atos posteriores ao livro:** `fontes/atualizacoes_tst.json` → aplicados por `atualizacoes.py` dentro de `gerar_md.py`.
- **Monitor:** `.github/workflows/monitor-juslaboris.yml` roda `monitorar_juslaboris.py` toda segunda e abre issue se o TST publicar resolução nova no Juslaboris.

### Regerar tudo (a partir de `sumulas/scripts`)

```bash
python parse_tst_livro.py && python parse_tst_julgados.py && python parse_trt4.py
python gerar_md.py && python gerar_excel.py && python gerar_site.py
```

Para mexer **só no site** (template), basta `python gerar_site.py` — não precisa LibreOffice nem pdftotext.

### Formato de um registro (`data/base.json`)

`id` (ex.: `tst-sum-331`, `tst-oj-sdi1-394`, `tst-pn-5`, `trt4-sum-50`, `tst-julg-...`), `tribunal`, `tipo` (Súmula | Orientação Jurisprudencial | Precedente Normativo | Julgado do Pleno), `orgao`, `sigla`, `rotulo` (fonte exibida), `numero` (null nos julgados), `titulo`, `situacao`, `publicacao`, `status` (Vigente | Cancelada | Julgado), `cabecalho`, `enunciado[]`, `historico[{tipo: evento|texto, texto}]`. Opcionais: `marcas[{p, trechos[]}]` (itens/alíneas cancelados), `irr[{cabecalho, texto[]}]`, e nos julgados `data`, `numero_cnj`, `link`, `link_legado`, `links_adicionais[]`.

**Não renomeie campos nem ids**: o site, a planilha, o conector e links já compartilhados (`#id`) dependem deles.

## Convenções

- **Dois agentes**: `arquiteto` (planeja e revisa, não escreve código) e `executor` (implementa e testa). Veja `.claude/agents/`. Fluxo: arquiteto escreve a especificação em `docs/fases/` → dono aprova → executor implementa → arquiteto revisa → dono testa e faz o merge.
- Decisões de arquitetura vão em `docs/DECISOES.md` (uma entrada curta por decisão).
- Estado do projeto e pendências: `docs/ESTADO-ATUAL.md` — **atualize ao fim de cada tarefa**.
- Git: trabalhe sempre numa branch (`claude/<assunto>`), nunca direto na `main`. Commits em português, explicando o porquê. Abra PR; o dono faz o merge.
- Arquivos gerados (`index.html`, `data/*.json`, `entregas/*`) **são versionados**: rode os geradores e faça commit deles junto com a mudança.
- Site: HTML/CSS/JS puro, sem framework e sem build; tema claro/escuro por variáveis CSS; precisa funcionar no celular (sem rolagem horizontal) e offline (abrindo o `index.html` direto).
- Antes de dizer que terminou: rode os geradores, abra o `index.html` no navegador (ou Playwright), teste a busca por número e por palavras, e confira o console sem erros.
- Textos jurídicos: nunca "corrija" a redação oficial dos enunciados; só ajuste extração (quebras de linha, hifenização, lixo de cabeçalho de página).
- **Nunca** guarde o repositório dentro do Google Drive/OneDrive (corrompe o `.git`). Use `C:\Projetos\`.

## Limitações conhecidas

- `tst.jus.br` e `trt4.jus.br` bloqueiam acesso automatizado (servidores e GitHub). Atualizações dessas fontes chegam por arquivo baixado pelo dono (RTF do livro, CSV exportado pelo Claude in Chrome, PDF do TRT4). O **Juslaboris** (`juslaboris.tst.jus.br`) aceita acesso automatizado.
- O conector MCP mantém cache de 1 h da `base.json`; mudanças no site chegam a ele sozinhas, sem novo deploy. Mudanças no **código** do conector exigem `npm run deploy` em `mcp/` (conta Cloudflare do dono).
