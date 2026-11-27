# Casos de exemplo: como os vereditos foram usados

Serve à seção 5 (Critérios de veredito) do `SKILL.md`: dois casos reais, como exemplo de aplicação de
5.1, 5.2 e 5.3. Relatos de terceiros; não reconferidos nesta revisão (`não verificado` em
2026-11-26).

- **Amazon Q (`aws/aws-toolkit-vscode`, julho/2025).** O conteúdo de uma issue apagada da conta
  `lkmanka58` foi recuperado do GH Archive (título e corpo, com reclamações sobre o Amazon Q). A
  afirmação da imprensa de um PR malicioso no fim de junho foi **refutada**: nenhum
  `PullRequestEvent` da conta no período. O repositório `lkmanka58/code_whisperer`, apagado depois,
  aparece criado em 13/06 com 3 commits de tentativas de assumir papel IAM da AWS. A tag `stability`
  teve criação e deleção preservadas (`CreateEvent`/`DeleteEvent`), mostrando a janela de preparação.
  O commit `678851bbe9776228f55e0460e66a6167ac2a1685`, enviado em 13/07/2025 20:30:24 UTC por
  `aws-toolkit-automation`, não teve nenhum `WorkflowRunEvent`/`WorkflowJobEvent` entre 20:25 e
  20:35; a linha de base mostrou 18 workflows da conta naquele dia, todos entre 20:48 e 21:02. A
  investigação concluiu uso direto da API, não workflow comprometido (hoje, aplique antes o passo 0).
- **Istio (Sharon Brizinov).** Varredura dos `PushEvent` de zero commit desde 2020 → SHAs `before`
  → `.patch` pela API → TruffleHog achou um PAT do GitHub com acesso de admin a todos os repositórios
  do Istio → permissões confirmadas pelo endpoint `/user` → reportado e revogado. A técnica rendeu
  US$ 25 mil em bug bounties. Usar o token achado, como no endpoint `/user`, só dentro de escopo
  autorizado.
