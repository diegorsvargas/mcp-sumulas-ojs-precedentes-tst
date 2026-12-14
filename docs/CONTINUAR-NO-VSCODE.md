# Como continuar o projeto no VS Code (Windows)

Guia passo a passo para trabalhar com o Claude Code dentro do VS Code, no seu computador. Faça uma vez a **Parte 1** (instalação); depois, no dia a dia, use a **Parte 3**.

## Antes de começar: merges pendentes

No GitHub (https://github.com/diegorsvargas/mcp-sumulas-ojs-precedentes-tst/pulls):

1. Faça o merge do **PR 3** (conector revisado).
2. No **PR 4**, clique em **Ready for review** e faça o merge. Ele traz o livro do TST de 14/12/2026, as teses de IRR, os julgados do Pleno, o filtro por tipo e esta documentação.
3. Feche o PR 2 se ainda estiver aberto. Ele já foi mergeado e está superado pelo PR 3.

Assim a `main` fica com tudo. Você vai clonar a `main`.

## Parte 1 — Instalar (uma vez só)

Abra o **PowerShell** e rode um comando por vez. O `winget` já vem no Windows 10/11.

```powershell
winget install --id Git.Git -e
```

```powershell
winget install --id Microsoft.VisualStudioCode -e
```

```powershell
winget install --id Python.Python.3.12 -e
```

```powershell
winget install --id OpenJS.NodeJS.LTS -e
```

```powershell
winget install --id TheDocumentFoundation.LibreOffice -e
```

Feche e abra o PowerShell de novo (para ele enxergar os programas novos) e instale a biblioteca da planilha:

```powershell
py -m pip install xlsxwriter
```

**Opcional (só para atualizar o TRT4):** o `pdftotext` vem no pacote Poppler. Baixe o .zip em https://github.com/oschwartz10612/poppler-windows/releases, extraia em `C:\poppler` e adicione `C:\poppler\Library\bin` ao PATH. Isso só é necessário quando você trocar o PDF do TRT4.

### Claude Code no VS Code

1. Abra o VS Code → Extensões (Ctrl+Shift+X) → procure **Claude Code** (da Anthropic) → Instalar.
2. Clique no ícone do Claude na barra lateral e entre com a sua conta Claude.

## Parte 2 — Baixar o projeto (uma vez só)

**Importante:** não use pasta do Google Drive ou do OneDrive. Isso corrompe o git, e foi o erro `bad object refs/desktop.ini` de antes.

```powershell
mkdir C:\Projetos
```

```powershell
cd C:\Projetos
```

```powershell
git clone https://github.com/diegorsvargas/mcp-sumulas-ojs-precedentes-tst.git
```

```powershell
git config --global user.name "Diego Vargas"
```

```powershell
git config --global user.email "SEU-EMAIL-DO-GITHUB"
```

No VS Code: **Arquivo → Abrir Pasta → `C:\Projetos\mcp-sumulas-ojs-precedentes-tst`**. Na primeira vez que fizer push, o Git abre o navegador para você entrar no GitHub.

### Conferir se está tudo funcionando

No terminal do VS Code (Ctrl+'):

```powershell
cd sumulas\scripts
```

```powershell
py gerar_site.py
```

Deve aparecer `index.html: 1.77 MB`. Depois abra `sumulas\index.html` com dois cliques: o site funciona offline.

Para testar a leitura do livro do TST, que usa o LibreOffice:

```powershell
py parse_tst_livro.py
```

Deve mostrar `TST: 463 súmulas, 829 OJs/PNs, ...`, sem a palavra ERRO.

## Parte 3 — Trabalhar com o Claude (dia a dia)

1. Abra a pasta do projeto no VS Code e atualize: no terminal, `git pull`.
2. Abra o painel do Claude Code. Ele lê sozinho o `CLAUDE.md` com as regras do projeto.
3. Use os dois agentes:
   - **Planejar:** "Use o agente **arquiteto** para preparar a especificação da próxima fase: [descreva o que quer]". Ele escreve `docs/fases/FASE-N-....md`. Leia, peça ajustes e aprove.
   - **Implementar:** "Use o agente **executor** para implementar a `docs/fases/FASE-N-....md` aprovada". Ele cria a branch, programa, testa e faz os commits.
   - **Revisar:** "Use o agente **arquiteto** para revisar o que o executor fez".
4. Para ver o resultado, abra `sumulas\index.html` no navegador.
5. Se estiver bom, peça ao Claude para fazer push e abrir o PR. Depois faça o merge no GitHub. O site em https://slimlegaltech.me/sumulas/ atualiza em 1 ou 2 minutos.

### Primeira mensagem sugerida para o Claude no VS Code

> Leia o CLAUDE.md, o docs/ESTADO-ATUAL.md e o docs/fases/FASE-1-PAINEL-DE-BUSCA.md. Use o agente arquiteto para revisar essa especificação comigo antes de começarmos.

## Conector (Cloudflare)

Só é preciso quando mudar o **código** do conector (pasta `mcp/`). Mudanças nos dados chegam ao conector sozinhas.

```powershell
cd C:\Projetos\mcp-sumulas-ojs-precedentes-tst\mcp
```

```powershell
npm test
```

```powershell
npm run deploy
```

Na primeira vez, o `wrangler` abre o navegador para você entrar na conta Cloudflare.
