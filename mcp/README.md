# Conector MCP — Súmulas Trabalhistas

Servidor MCP que deixa o Claude consultar a base de Súmulas, OJs e Precedentes Normativos do TST e Súmulas do TRT4. Roda no **Cloudflare Workers, plano gratuito** (100 mil consultas por dia), sem bibliotecas externas.

Os dados vêm de `https://slimlegaltech.me/sumulas/data/base.json`, a mesma base do site. Atualizou o site, o conector acompanha em até 2 horas (1 hora de cache da Cloudflare mais 1 hora de memória do conector). Se o site ficar fora do ar, o conector tenta continuar respondendo com a última versão que já tinha carregado.

## Ferramentas oferecidas ao Claude

| Ferramenta | O que faz |
|---|---|
| `buscar_por_numero` | Texto integral pelo número; com ou sem fonte (`sumula-tst`, `oj-sbdi-1`, `oj-sbdi-2`, `oj-sbdi-1-transitoria`, `oj-sdc`, `oj-tp-oe`, `pn`, `sumula-trt4`) |
| `buscar_por_palavras` | Palavras, `"trecho exato"`, `-exclusão`, filtros de fonte e situação |
| `ler_historico` | Histórico de redação de um enunciado |

## Publicar na Cloudflare (uma vez só)

Pré-requisitos: [Node.js](https://nodejs.org) instalado e uma conta gratuita na [Cloudflare](https://dash.cloudflare.com/sign-up).

No terminal do VS Code, dentro desta pasta:

```bash
cd mcp
```

```bash
npx wrangler@4 login
```

O navegador abre pedindo para autorizar o Wrangler na sua conta Cloudflare. Autorize e volte ao terminal.

```bash
npm test
```

```bash
npm run deploy
```

Na primeira publicação, a Cloudflare pede para escolher um subdomínio `workers.dev` (por exemplo, `slimlegaltech`). No final aparece o endereço do conector:

```
https://sumulas-mcp.<seu-subdominio>.workers.dev
```

Abra esse endereço no navegador: deve aparecer o texto "Servidor MCP" com o endereço completo terminado em `/mcp`.

## Adicionar no Claude

1. No claude.ai, vá em **Configurações → Conectores**.
2. Clique em **Adicionar conector personalizado**.
3. Nome: `Súmulas Trabalhistas`. URL: `https://sumulas-mcp.<seu-subdominio>.workers.dev/mcp`
4. Salve. O conector não pede login.
5. Numa conversa, ative o conector no menu de ferramentas e pergunte, por exemplo: "O que diz a Súmula 331 do TST?"

O conector aparece também no app de desktop e no celular, na mesma conta.

## Atualizar o conector

- **Mudou só a base de súmulas:** nada a fazer.
- **Mudou o código em `src/`:** rode `npm test` e depois `npm run deploy`.

## Testes

`npm test` simula o Claude chamando o servidor com a base local (`sumulas/data/base.json`): 14 verificações, incluindo Súmula 331, OJ 394, busca sem acento, trecho exato e tratamento de erros.

## Observações

- O conector é público, como o site: qualquer pessoa com o endereço pode consultar. Os dados são públicos.
- Os textos foram extraídos automaticamente dos documentos oficiais; o próprio conector orienta o Claude a recomendar conferência no site do tribunal antes de citar em peças.
