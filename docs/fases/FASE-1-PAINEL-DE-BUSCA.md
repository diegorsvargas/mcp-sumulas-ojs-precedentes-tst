# Fase 1 — Painel de busca e quadro "Você sabia?"

**Status:** rascunho, aguardando aprovação do dono.
**Arquivo principal:** `sumulas/app/template.html`. Depois de editar, rode `python gerar_site.py`.

## Objetivo

Trocar a tela inicial, que hoje mostra uma lista solta de decisões, por um **painel de busca e pesquisa** padronizado. As decisões aparecem só quando o usuário pesquisa ou escolhe um tipo. Um quadro **"Você sabia?"** mostra, de tempos em tempos, o resumo de uma decisão sorteada.

## O que muda para o usuário

### 1. Tela inicial = painel (sem lista de decisões)
- **Cabeçalho:** nome do sistema, totais (enunciados, vigentes, julgados) e a barra de busca em destaque.
- **Indicadores por tipo de decisão**, em cartões clicáveis. Cada cartão mostra o número de vigentes e o de cancelados.
  - Súmulas TST
  - OJs TST, com o detalhe por órgão
  - Precedentes Normativos
  - Teses de IRR
  - Julgados do Pleno e da SDI-Plena
  - Súmulas TRT4

  Clicar num cartão abre a lista daquele tipo. É o modo "explorar".
- **Pesquisas rápidas:** exemplos clicáveis (`331`, `oj 394`, `horas extras`, `"dano moral"`, `terceiriz -cancelada`, `trt4 50`).
- **Como pesquisar:** um resumo curto das dicas que hoje estão no rodapé.

### 2. Filtros padronizados numa coluna lateral
- Ficam à esquerda no computador. No celular, viram um botão **"Filtros"** que abre e fecha.
- Ordem dos filtros:
  1. **Tipo de decisão** (lista de opções com contagem: Todos, Súmulas, OJs, PNs, Teses de IRR, Julgados do Pleno);
  2. **Fonte/órgão** (os chips de hoje);
  3. **Situação** (Vigentes, Canceladas, Todas);
  4. **Buscar também no histórico**.
- Botão **"Limpar filtros"**.
- O mesmo estilo de controle em todo lugar: mesmo raio, mesmas cores e mesmo tamanho de letra.

### 3. Resultados
- Aparecem só quando há texto na busca ou um tipo/fonte escolhido. Sem isso, volta o painel.
- Barra de resumo com o número de resultados, os filtros ativos e um botão **"← Painel"**.
- Os cards de resultado continuam como estão: itens cancelados em vermelho, quadro azul de IRR, botões de histórico, copiar e abrir processo.

### 4. Quadro "Você sabia?"
- Um cartão fixo no canto inferior direito. No celular, ocupa a largura da tela, embaixo.
- Mostra **uma decisão sorteada**: sigla, título e um resumo de até cerca de 280 caracteres. O resumo vem do enunciado, da tese de IRR ou, nos julgados, do resultado.
- Sorteio só entre:
  - enunciados **vigentes**;
  - julgados que tenham resultado informado.
- Quando aparece:
  - cerca de 20 segundos depois de abrir a página;
  - depois, **a cada 15 minutos**.
- Botões:
  - **"Ler íntegra"**: abre o card completo pelo link `#id`;
  - **"Outra"**: sorteia de novo;
  - **"×"**: fecha. O quadro volta no próximo ciclo de 15 minutos.
- No rodapé, uma opção **"Mostrar 'Você sabia?'"** (ligado ou desligado), guardada no navegador (localStorage). Se o localStorage falhar, o padrão é ligado.
- Não deve tapar a barra de busca nem os botões dos cards. No celular, não aparece enquanto o teclado está aberto, ou seja, com o foco na busca.

## Fora do escopo
- Mudar os dados, os parsers, a planilha ou o conector.
- Contas de usuário, favoritos ou histórico de buscas.
- Bibliotecas externas: continua tudo em HTML, CSS e JS puros.

## Critérios de aceite
1. [ ] Ao abrir a página sem `#id` e sem busca, aparece o painel e **nenhum** card de decisão.
2. [ ] Cada cartão de tipo mostra contagens corretas, que batem com as do filtro, e ao ser clicado lista aquele tipo.
3. [ ] Digitar na busca mostra os resultados. Limpar a busca e os filtros volta ao painel.
4. [ ] Links `#id` antigos, como `#tst-sum-331`, continuam abrindo o card direto.
5. [ ] Os filtros ficam na coluna lateral no computador (≥ 900 px) e no botão "Filtros" no celular (390 px), sem rolagem horizontal.
6. [ ] O "Você sabia?" aparece cerca de 20 s depois de abrir a página e a cada 15 min. Para testar, use uma constante de intervalo fácil de reduzir. Os botões Ler íntegra, Outra e × funcionam.
7. [ ] Ligar e desligar "Você sabia?" no rodapé é respeitado ao recarregar a página.
8. [ ] O sorteio nunca mostra enunciado cancelado nem julgado sem resultado.
9. [ ] Tema claro e escuro corretos. Console sem erros. Funciona abrindo o `index.html` direto (offline).
10. [ ] Busca por número e por palavras dá os mesmos resultados de antes: `331`, `oj 394`, `pn 5`, `trt4 50` e `horas extras`.

## Tarefas (um commit cada)
1. Reorganizar o HTML: cabeçalho com a busca; a área principal dividida em `aside#filtros` e `section` com `#painel` e `#resultados`. Mover os filtros para o aside; manter os ids usados pelo JS.
2. Trocar o `<select id="tipo">` por uma lista de opções com contagem (o estado continua em `estado.tipo`).
3. Criar o `#painel`: cartões por tipo, com cliques que definem `estado.tipo`/`estado.fontes` e mostram os resultados; pesquisas rápidas; dicas.
4. `render()`: decidir entre painel e resultados (função `temConsulta()`: busca com texto, tipo escolhido, fonte escolhida ou `#id`). Botão "← Painel" limpa a busca e os filtros.
5. Layout responsivo: grade de 2 colunas a partir de 900 px; botão "Filtros" no celular.
6. Quadro "Você sabia?": HTML, CSS e JS (sorteio, temporizador de 15 min, botões, preferência no localStorage com try/catch).
7. Padronização visual: revisar espaçamentos, raios e cores para que botões, chips e cartões sigam as mesmas variáveis CSS.
8. Rodar `gerar_site.py`, testar todos os critérios (Playwright a 1000 px e 390 px, nos temas claro e escuro), marcar os critérios aqui e atualizar `docs/ESTADO-ATUAL.md`.

## Riscos
- O painel com muitos cartões pode ficar pesado no celular. Use cartões compactos em 2 colunas.
- O temporizador não deve rodar com a aba em segundo plano. Use `document.visibilityState` para não acumular avisos.
