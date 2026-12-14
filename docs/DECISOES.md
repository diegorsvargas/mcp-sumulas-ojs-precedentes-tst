# Registro de decisões

Uma entrada por decisão. A mais nova fica no topo. Formato: **data · decisão**, seguida de motivo e alternativa descartada.

---

**14/12/2026 · Desenvolvimento passa para o VS Code, com dois agentes (arquiteto e executor)**
Motivo: o dono quer acompanhar e testar localmente; separar planejamento de implementação reduz retrabalho.
Alternativa descartada: continuar só na nuvem. Lá, o site do TST e a extensão do Chrome não ficam acessíveis.

**14/12/2026 · Julgados do Pleno entram na base com `numero: null` e `status: "Julgado"`**
Motivo: a busca por número, a planilha e o conector ignoram registros sem número, então nada quebra. O filtro de situação não se aplica a eles.
Alternativa descartada: um arquivo e uma página separados, que obrigariam o usuário a buscar em dois lugares.

**14/12/2026 · Fonte do TST = livro oficial em RTF, lido via LibreOffice**
Motivo: o RTF preserva parágrafos e cores. O vermelho marca os cancelados e o azul marca as teses de IRR. O texto vem limpo, sem hifenização de PDF. O LibreOffice é gratuito.
Alternativa descartada: o PDF/txt antigo, que parava em 2017 e exigia remontar linhas e desfazer hifenizações.

**14/12/2026 · Monitor de atualizações pelo Juslaboris, que abre issue e não altera dados sozinho**
Motivo: o site do TST bloqueia robôs, e o Juslaboris (biblioteca do TST) aceita consultas. Um cancelamento lido errado viraria erro jurídico no site, por isso há conferência humana.
Alternativa descartada: aplicar as mudanças automaticamente.

**11/2026 · Conector MCP no Cloudflare Workers, lendo a `base.json` do site**
Motivo: plano gratuito e sem banco de dados. Os dados se atualizam sozinhos quando o site muda.
Alternativa descartada: Vercel ou Supabase, que exigiriam conta e limites a mais e não trariam ganho.

**11/2026 · Site estático com os dados embutidos e busca no navegador**
Motivo: custo zero, funciona offline e não tem servidor para manter. A busca leva cerca de 3 ms com 1,4 mil registros e continua aceitável até dezenas de milhares.
Alternativa descartada: um banco de dados com servidor, que tem custo e manutenção.
