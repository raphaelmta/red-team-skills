# Casos de exemplo: os vereditos aplicados

Serve à tabela de vereditos do `SKILL.md`. Dois padrões de incidente descritos de forma genérica, com
contas e repositórios substituídos por marcadores; ilustram o raciocínio e não são evidência de nada.

## Padrão 1: commit malicioso sob conta de automação

- Uma issue da conta `<ator>` tinha sido apagada. Título e corpo foram recuperados do `IssuesEvent` no GH
  Archive, e deram contexto de motivação. Veredito: conteúdo recuperado, item Verificado.
- A imprensa afirmava que `<ator>` abrira um PR malicioso no fim do mês anterior. A consulta de
  `PullRequestEvent` do ator no repositório, no período, voltou vazia, e a checagem de completude por
  hora passou. Veredito: afirmação refutada para o período.
- Um repositório de preparo de `<ator>`, já apagado, apareceu nos `CreateEvent` e `PushEvent`, com os
  commits de teste. Uma tag de preparo no repositório alvo teve criação e deleção preservadas
  (`CreateEvent`, `DeleteEvent`), o que delimitou a janela em que existiu.
- O commit malicioso foi enviado por `<conta-de-automacao>`. Não havia evento de workflow nos dez
  minutos em torno do push; a linha de base mostrou os workflows daquela conta, no mesmo dia, agrupados
  em outro horário. Antes de concluir, o "Passo 0" de `consultas-gh-archive.md` (automação × uso direto da API): o feed trazia eventos de workflow para o repositório.
  Veredito: consistente com uso direto da API (credencial da automação usada fora do workflow), com
  confiança média até haver segunda fonte.

## Padrão 2: segredo "apagado" por force-push

- Varredura dos `PushEvent` de zero commit de uma organização devolveu os SHAs `before` sobrescritos.
- Cada SHA ainda respondia na API; os `.patch` foram baixados e varridos com `--no-verification`.
- Um token de acesso apareceu num commit sobrescrito. O `PushEvent` original e o force-push delimitaram a
  janela de exposição; o ator do force-push ficou registrado.
- O token não foi testado: a confirmação de validade e a revogação cabem ao dono do repositório, que
  recebeu o SHA, o arquivo e a janela. Testar só com item nominal no contrato.
