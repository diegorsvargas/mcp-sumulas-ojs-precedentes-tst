# Estado atual do projeto

_Atualizado em 14/12/2026, na passagem da nuvem para o VS Code._

## No ar

- **Site:** https://slimlegaltech.me/sumulas/ (GitHub Pages, domínio no Namecheap).
- **Conector MCP:** https://sumulas-mcp.slimlegaltech.workers.dev/mcp, cadastrado no Claude como "Súmulas Trabalhistas TST e TRT4". Ferramentas: `buscar_por_numero`, `buscar_por_palavras` e `ler_historico`.
- **Monitor semanal:** GitHub Actions, toda segunda às 08h17 de Brasília. Consulta o Juslaboris e abre uma issue se o TST publicar resolução nova.

## Base de dados

| Fonte | Registros | Origem | Atualizada até |
|---|---|---|---|
| Súmulas TST | 463 | Livro oficial em RTF | 14/12/2026 (inclui Res. 225/2025) |
| OJs TP/OE, SBDI-I, SBDI-I Transitória, SBDI-II e SDC | 13 + 421 + 79 + 158 + 38 | idem | idem |
| Precedentes Normativos | 120 | idem | idem |
| Teses de IRR (dentro dos enunciados) | 56 enunciados | idem (texto em azul) | idem |
| Julgados do Pleno/SDI-Plena (processos suspensos) | 216 | CSV exportado do site do TST | 14/12/2026 |
| Súmulas TRT4 | 142 | PDF do TRT4 | RA 22/2024 |

## Pull requests

- **PR 2:** mergeado (conector, versão inicial).
- **PR 3:** aguarda merge (conector revisado: usa a última versão boa da base se o site cair; 14 testes). Depois do merge: `npm run deploy` em `mcp/`.
- **PR 4:** aguarda merge. Está como rascunho; clique em "Ready for review". Traz:
  - o livro do TST em RTF;
  - as Súmulas 164, 316, 317 e 434 corrigidas para "canceladas";
  - as teses de IRR;
  - os itens cancelados em vermelho no site;
  - o filtro "Tipo de decisão";
  - os 216 julgados do Pleno;
  - o monitor do Juslaboris;
  - esta documentação.

## Próxima etapa

**Fase 1 — Painel de busca e "Você sabia?"**: `docs/fases/FASE-1-PAINEL-DE-BUSCA.md`. A especificação está pronta e aguarda a aprovação do dono.

## Pendências e ideias (fora de fase)

- Conector: mostrar as teses de IRR e os julgados do Pleno, ganhando uma fonte `julgados-pleno`. Depende do merge do PR 3.
- Atualização automática, nível 2: o robô lê resoluções de cancelamento no Juslaboris e abre um PR com `atualizacoes_tst.json` já preenchido.
- Atualização automática, nível 3: um workflow que roda os geradores sozinho quando algo muda em `sumulas/fontes/`.
- TRT4: atualizar com o PDF mais recente quando o dono baixar.
- Julgados do Pleno: 143 links apontam para o sistema antigo do TST e podem não abrir. Vale refazer a partir do número, se o TST tiver consulta para numeração antiga.
- Repositório agora público: o dono decide se volta a ser privado (Settings → General → Change visibility). O GitHub Pages continua funcionando nos dois casos, no plano atual.
- Projeto civil (STJ/STF), planejado num documento à parte, aguarda aprovação.
