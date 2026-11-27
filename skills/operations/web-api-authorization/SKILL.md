---
name: web-api-authorization
description: >
  Teste autorização horizontal/vertical, IDOR/BOLA, papéis, tenants, sessão e lógica de
  negócio em web/API com contas e objetos de teste. Para injeção use web-exploitation;
  para assinatura JWT use jwt-pentest.
---

# Autorização e lógica de negócio em web e APIs

Esta skill começa com **identidades de teste e objetos próprios**. Não use dados
de terceiros para demonstrar acesso horizontal; uma dupla de contas de teste
com objetos criados por você é suficiente. Siga o contrato em
`docs/engagement-contract.md` e registre pedido/resposta redigidos.

## Quando usar e quando não usar

**Use** quando há contas de teste e a pergunta é se uma identidade, papel ou tenant
consegue ler ou alterar objeto alheio, executar ação de outro papel, ou pular e
repetir etapa de um fluxo de negócio (IDOR/BOLA, vertical, tenant, sessão).

**Não use:**

| Situação | Vai para |
|---|---|
| Injeção, XSS, SSRF, traversal ou upload | `web-exploitation` |
| Assinatura, algoritmo ou aceitação do token JWT | `jwt-pentest` |
| Escopo, contas ou superfície ainda indefinidos | `engagement-recon` |
| Não há próximo passo operacional claro | `progression` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Contrato de `docs/engagement-contract.md` com a aplicação, as contas de teste e o limite de taxa | Pare: preencha o contrato ou volte a `engagement-recon` |
| Contas de teste que formem o par da pergunta: A e B do mesmo papel (horizontal), papéis diferentes (vertical), tenants separados (tenant) | Peça as contas; teste só o eixo coberto e dê `inconclusivo` ao resto (seção 4) |
| Objetos criados pelas próprias contas de teste | Crie-os antes; nunca use objeto de usuário real |
| Pedido legítimo capturado e um meio de observar o estado do objeto depois | Capture o controle positivo primeiro; só código HTTP não prova |
| Para ação com efeito externo (pagamento, e-mail, publicação): modo de teste ou objeto reversível autorizado | Interrompa antes do efeito real; registre a lacuna |

## 1. Matriz de identidades e objetos

Mapeie contas A e B do mesmo papel, uma conta de papel diferente e, se houver,
tenants separados. Registre quais objetos cada conta criou e qual acesso é
esperado. Para cada endpoint, anote método, autenticação, identificadores de
objeto, ação e efeito de estado.

| Pedido de teste | Esperado | Prova de falha |
|---|---|---|
| A lê/edita objeto de A | Permitido | Controle positivo do fluxo |
| B lê/edita objeto de A | Negado | Resposta ou alteração real indevida |
| Papel comum executa ação de admin | Negado | Ação concluída sem autorização |
| Tenant X usa identificador de Y | Negado | Dado ou efeito cruzou fronteira |

Uma diferença de código HTTP isolada não prova autorização quebrada. Compare
conteúdo, estado do objeto e logs disponíveis. Use IDs de objetos de teste, sem
enumeração em massa.

## 2. Fluxo de teste

1. Capture um pedido legítimo da conta A e seu resultado. Identifique a decisão
   de autorização: identidade, papel, tenant, propriedade do objeto e estado.
2. Reenvie o mesmo pedido com a sessão B, alterando **uma variável por vez**:
   ID no caminho, query, corpo ou cabeçalho; método; papel; tenant.
3. Verifique no objeto de teste se ocorreu leitura ou mutação. Para ações com
   efeitos externos (pagamento, e-mail, publicação), use modo de teste ou objeto
   reversível e interrompa antes do efeito real se isso não estiver autorizado.
4. Registre a fronteira atravessada e a regra que deveria ter barrado o pedido.
5. Revise endpoints vizinhos que usam o mesmo identificador ou ação; pare quando
   a hipótese estiver confirmada ou descartada com evidência suficiente.

### GraphQL (quando a API for GraphQL)

Um endpoint único concentra a autorização; os mesmos testes valem, com armadilhas próprias:

- **Introspection** (`{__schema{types{name fields{name args{name}}}}}`) lista todas as queries e
  mutations, inclusive as ausentes do front. Mapeie o schema antes de testar.
- **IDOR por id/node:** queries como `user(id:N){email token role}` muitas vezes não reavaliam a
  propriedade — troque o `id` com a conta B ou sem papel e veja se volta dado de outro. Objeto de
  teste, sem enumeração em massa.
- **Batching fura rate limit:** um array JSON de operações num só POST conta como **um** request
  para limitadores que contam requests, não operações — bypass clássico para enumerar ids ou testar
  credenciais sob limite. **Aliases** fazem o mesmo num único documento
  (`a:user(id:1){token} b:user(id:2){token}`). Use só o necessário para provar, respeitando o limite
  do contrato; não varra.

## 3. Estado de sessão e processo de negócio

Verifique se logout, troca de senha, mudança de papel e troca de tenant mudam
imediatamente o que a sessão pode fazer. Em fluxos de múltiplas etapas, compare
o estado permitido antes/depois de cada transição: pular etapa, repetir ação ou
alterar parâmetro só é achado quando produz um efeito não autorizado. Evite
concorrência ou repetição em volume sem limite de taxa e plano de reversão.

JWT pode carregar claims de papel, mas a autorização deve ser avaliada no
servidor; para investigar falhas de assinatura e aceitação do token, passe para
`jwt-pentest`. Para injeção, XSS e SSRF, passe para
`web-exploitation`.

## 4. Veredito

- **Confirmado:** conta ou papel de teste realizou ação ou leu objeto que a
  matriz proibia; guarde pedido, resposta, estado final e controle positivo.
- **Descartado:** o servidor aplicou a regra em todos os caminhos testados;
  registre os endpoints e identidades cobertos, sem alegar cobertura universal.
- **Inconclusivo:** falta conta/objeto comparável, ou o efeito não pode ser
  observado com segurança; descreva o teste necessário.

## 5. Critério de saída

- A matriz da seção 1 está preenchida com esperado e observado para cada par
  identidade × endpoint testado.
- Cada hipótese tem veredito da seção 4 no registro de evidência, com pedido e
  resposta redigidos, estado final do objeto e o controle positivo.
- Objetos e alterações de teste foram revertidos, ou estão listados com o que
  falta reverter.
- Pare antes disso quando: uma condição de parada do contrato for atingida; o
  teste exigir objeto de usuário real; ou a ação tiver efeito externo não
  autorizado.

## 6. Próxima skill

| Resultado | Vai para |
|---|---|
| Achado confirmado | `report-retest` |
| Apareceu classe de injeção, XSS ou SSRF | `web-exploitation` |
| A falha está na assinatura ou na aceitação do token | `jwt-pentest` |
| Próximo passo operacional não está claro | `progression`, com o inventário, sem expandir os testes para objetos de usuários reais |

## Referências

- `docs/engagement-contract.md` — escopo, limites e evidência.
- `web-exploitation` — classes de vulnerabilidade web.
- `jwt-pentest` — falhas específicas de JWT.
