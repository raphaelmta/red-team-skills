---
name: web-api-authorization
description: >
  Teste autorização horizontal/vertical, IDOR/BOLA, papéis, tenants, sessão e lógica de
  negócio em web/API com contas e objetos de teste. Para injeção use web-exploitation;
  para assinatura JWT use jwt-pentest.
---

# Autorização e lógica de negócio em web e APIs

Verifica se uma identidade, papel ou tenant consegue ler ou alterar o que não devia, ou pular e
repetir etapa de um fluxo. Trabalha só com contas de teste e objetos criados por elas: dado de
terceiro não é usado para demonstrar acesso.

## Quando usar e quando não usar

**Use** quando há contas de teste e a pergunta é de autorização: objeto alheio (IDOR/BOLA), ação de
outro papel (vertical), fronteira de tenant, estado de sessão, ou etapa de processo de negócio.

| Situação | Vai para |
|---|---|
| Injeção, XSS, SSRF, traversal ou upload | `web-exploitation` |
| Assinatura, algoritmo ou aceitação do token JWT | `jwt-pentest` |
| Fluxo OAuth/OIDC: `redirect_uri`, `state`, PKCE, troca de código, SSO | `oauth-oidc`; volte com o token obtido |
| Superfície própria do GraphQL: introspecção, sugestão de campo, lote por alias, profundidade, mutation sem controle | `graphql-pentest`; volte com o schema e as contas |
| Serviço gRPC ou gRPC-Web: reflexão, nomes de método sem `.proto`, metadado de autenticação, entrada malformada | `grpc-pentest`; volte com o inventário de métodos e as contas |
| Agente de IA que chama a rota como ferramenta e a pergunta é o que o texto controlado faz o agente chamar | `agent-pentest`; volte com a ferramenta, a rota e a chamada registrada |
| Canal WebSocket: Origin no handshake, autenticação por mensagem, assinatura em canal alheio, sonda em mensagem | `websocket-pentest`; volte com o inventário de mensagens e as contas |
| Cupom, resgate, saque, convite ou voto de uso único que só falha com pedidos simultâneos (depende de janela de tempo) | `race-condition`; volte com o controle sequencial se a repetição em ordem já passa |
| Forjar cookie ou sessão a partir de segredo de framework PHP | `php-exploitation`; volte aqui para medir o alcance |
| Backend de app mobile ainda sem pedido capturado | `mobile-android` / `mobile-ios`; volte com os pedidos |
| Escopo, contas ou superfície indefinidos | `engagement-recon` |
| Sem próximo passo operacional | `progression` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com a aplicação, as contas de teste e o "Limite de taxa" | Pare: volte a `engagement-recon` |
| Contas que formem o par da pergunta: A e B do mesmo papel (horizontal), papéis diferentes (vertical), tenants separados (tenant) | Peça as contas; teste só o eixo coberto e dê `inconclusiva` ao resto |
| Objetos criados pelas próprias contas de teste | Crie-os antes (e anote, para remover); nunca objeto de usuário real |
| Pedido legítimo capturado e um meio de observar o estado do objeto depois | Capture o controle positivo primeiro; código HTTP sozinho não prova |
| Para ação que altera estado: "Persistência e modificações" respondido | Teste só leitura; registre a lacuna |
| Para ação com efeito externo (pagamento, e-mail, publicação): modo de teste ou objeto reversível autorizado | Interrompa antes do efeito real; `inconclusiva` |
| Veio de `jwt-pentest` ou `php-exploitation` com token ou sessão forjados | Use só a identidade de teste forjada; o método de forja vem registrado |

## Fluxo de decisão

1. **Montar a matriz** identidade × objeto × ação, com o acesso esperado em cada célula (modelo em "Procedimento"). Para cada endpoint: método, autenticação, identificadores, ação e efeito de estado.
2. **Controle positivo**: a conta dona executa o pedido legítimo; guarde pedido, resposta e estado do objeto.
3. **Escolher o eixo da pergunta** e trocar **uma variável por vez** em relação ao controle:
   - **Horizontal**: mesmo pedido com a sessão de B sobre o objeto de A; depois o identificador em cada lugar em que aparece (caminho, query, corpo, header).
   - **Vertical**: o pedido do papel maior enviado com a sessão do papel menor; depois o mesmo endpoint por outro método (`GET` no lugar de `POST`, `PUT`/`PATCH` direto) e o campo de papel ou de dono incluído no corpo de um pedido permitido.
   - **Tenant**: identificador de objeto do tenant Y com sessão do tenant X; depois o identificador de tenant em header, subdomínio ou corpo.
   - **Sessão**: o mesmo pedido após logout, troca de senha, rebaixamento de papel ou troca de tenant.
   - **Processo**: pular etapa, repetir etapa já concluída, alterar na etapa N um valor fixado na etapa N-1.
4. **Ler antes de alterar.** Se a leitura indevida já responde à hipótese, não teste a escrita. Escrita e exclusão só com "Persistência e modificações", sobre objeto de teste.
5. **Verificar o efeito no objeto**, não na resposta: releia com a conta dona. Ação com efeito externo para antes do efeito real.
6. **Reverter** toda alteração feita (inclusive a que não devia ter funcionado): desfaça com a conta dona ou de administração de teste, confira, e anote na tabela de alterações do `log.md`.
7. **Endpoints vizinhos** que usam o mesmo identificador ou a mesma checagem: um pedido em cada, para saber se a falha é do endpoint ou do componente. Pare quando a hipótese estiver confirmada ou descartada.
8. **Registrar o veredito** por célula da matriz, com a fronteira atravessada e a regra que deveria ter barrado o pedido, e passar adiante.

## Regras e limites

- **Só contas e objetos de teste.** Identificador de objeto real que apareça numa resposta não é consultado de novo nem enumerado; registre que apareceu e pare.
- **Sem enumeração.** A prova é um objeto alheio de teste, não uma faixa de IDs. Identificador sequencial ou previsível se registra como agravante, sem varrer.
- **Limite de taxa conta operações.** Batching e aliases de GraphQL, e endpoints de lote em REST, põem várias operações num pedido: cada operação conta contra o "Limite de taxa". Usar o lote para passar do limite é o que o contrato proíbe, mesmo que o servidor permita; a ausência de limite por operação é achado e se prova com duas ou três operações.
- **Tentativa de login não é desta skill.** Teste de credencial, inclusive por lote, segue "Tentativas de autenticação" e pertence a `post-exploitation` ou `active-directory`.
- **Quem altera reverte.** Objeto criado, campo mudado, papel elevado em conta de teste: tudo entra no `log.md` na hora, com o pedido que desfaz. Exclusão de objeto é irreversível: só de objeto criado para o teste, e a entrada diz `irreversível`.
- **Corrida e repetição em volume** (condição de corrida, replay) só com limite de taxa que comporte e plano de reversão escrito.
- **Pare** em condição de parada do contrato, quando o teste exigiria objeto de usuário real, ou quando a ação teria efeito externo não autorizado.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Diferença de código HTTP ou de tamanho, sem efeito conferido no objeto | Sinal | `suspeita` |
| Pedido enviado, efeito ainda não conferido | Em teste | `em validação` |
| Conta ou papel de teste leu ou alterou o que a matriz proibia, com pedido, resposta, estado final e controle positivo guardados | Confirmado | `confirmada` |
| O servidor aplicou a regra em todos os caminhos testados daquela célula | Descartado | `descartada`, listando endpoints e identidades cobertos, sem alegar cobertura universal |
| Falta conta ou objeto comparável; o efeito não pode ser observado com segurança; a ferramenta ou o ambiente falhou | Inconclusivo | `inconclusiva`, com o teste que falta |
| Pedido parcial (um endpoint, um eixo) | O veredito daquela célula | O estado correspondente; as outras células ficam em branco, não descartadas |

## O que o revisor exige

Prova mínima é o estado do objeto depois do pedido, não o código HTTP: conta ou papel de teste leu ou alterou o que a matriz proibia, com pedido, resposta, estado final e controle positivo (o dono executando a mesma ação) guardados.

- Os dois lados da comparação precisam estar nos artefatos: o objeto de A visto por A e o mesmo conteúdo ou a mesma alteração obtida por B.
- Falsos positivos típicos: 200 com corpo vazio ou filtrado, 404 por objeto inexistente, diferença de tamanho sem efeito no objeto, objeto de teste compartilhado entre as duas contas, resposta em cache entregue a B, campo extra aceito mas ignorado.
- Achado em objeto de usuário real, ou que dependa de faixa de IDs varrida, não é aceito como prova.
- Descarte só vale para os endpoints e identidades listados, sem alegar cobertura universal.
- Pode reexecutar em leitura: GET do objeto com a sessão da conta de teste B e com a de A, desde que a conta conste no contrato. Não reexecuta alteração, exclusão, lote nem corrida.
- Sem controle positivo ou sem o estado final, o veredito é `inconclusiva`.

## Procedimento: o que decide

### Matriz

| Pedido de teste | Esperado | Prova de falha |
|---|---|---|
| A lê ou edita objeto de A | Permitido | É o controle positivo |
| B lê ou edita objeto de A | Negado | Conteúdo devolvido ou alteração real |
| Papel comum executa ação de administração | Negado | Ação concluída |
| Tenant X usa identificador de Y | Negado | Dado ou efeito cruzou a fronteira |
| Sessão encerrada ou rebaixada repete o pedido | Negado | Pedido ainda aceito |

### O que costuma enganar

- **403 em um caminho não cobre os outros**: a mesma ação pode existir em outra versão da API, em endpoint de exportação, em rota de administração ou em operação de lote, com checagem diferente.
- **200 com corpo vazio ou filtrado** pode ser negação silenciosa; **404** pode ser negação ou objeto inexistente. Só o estado do objeto decide.
- **Campo extra aceito** (papel, dono, tenant, preço, status) num pedido de criação ou edição é atribuição em massa: teste um campo, em objeto de teste, e reverta.
- **Claims de papel no token** não substituem a checagem no servidor; se a pergunta virar a validação do token, é de `jwt-pentest`.
- **Resposta em cache** pode devolver o objeto de A a B sem falha de autorização no backend: repita com parâmetro que fure o cache antes de concluir.

### GraphQL

O endpoint único concentra a autorização, e os mesmos eixos valem.

- Com introspection habilitada, o schema lista queries e mutations ausentes do front; mapeie antes de testar. Introspection aberta em produção se registra à parte.
- IDOR por `id` ou `node`: a mesma query com o `id` do objeto de A na sessão de B. Campos sensíveis de um tipo (token, e-mail, papel) podem ser alcançáveis por outro caminho do grafo que não reavalia a propriedade: teste o campo, não só a query raiz.
- Mutations seguem o eixo vertical: a de administração enviada pelo papel comum.

## Critério de saída

- A matriz está preenchida com esperado e observado para cada célula testada.
- Cada hipótese tem veredito e estado no `log.md`, com pedido e resposta redigidos, estado final do objeto e o controle positivo.
- Toda alteração de teste foi revertida e conferida; o que não pôde ser revertido está na tabela de alterações como pendência.
- **Pedido parcial**: basta a célula pedida com controle positivo, veredito e reversão.
- Saia antes em condição de parada do contrato, se o teste exigir objeto de usuário real, ou se a ação tiver efeito externo não autorizado.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Apareceu classe de injeção, XSS ou SSRF | `web-exploitation` | Pedido e parâmetro |
| A falha está na assinatura ou na aceitação do token | `jwt-pentest` | Token da conta de teste e endpoint |
| A falha está no fluxo de autorização ou no login por provedor | `oauth-oidc` | Fluxo capturado e contas de teste |
| A pergunta é a superfície do GraphQL (schema, lote, profundidade, mutation sem controle) | `graphql-pentest` | Endpoint, consulta capturada e contas de teste |
| A pergunta é a superfície do gRPC (reflexão, métodos sem `.proto`, metadado, entrada malformada) | `grpc-pentest` | Endereço, chamada capturada e contas de teste |
| A pergunta é o canal WebSocket (Origin, autenticação por mensagem, assinatura em canal alheio) | `websocket-pentest` | Handshake capturado, mensagem de controle e contas de teste |
| A pergunta é a chamada de ferramenta que um agente faz por texto controlado (abuso de ferramenta, memória, servidor de ferramentas) | `agent-pentest` | Rota chamada, contas de teste e o pedido direto que já passou ou falhou |
| A falha só aparece com pedidos simultâneos na mesma operação (uso único, limite ultrapassado) | `race-condition` | Operação, item e conta de teste, controle sequencial |
| Achado confirmado, ou matriz concluída | `report-retest` | Matriz e entradas do `log.md` |
| Próximo passo incerto | `progression` | Matriz, sem expandir os testes para objetos reais |

## Recursos

Esta skill não tem arquivos de recurso: o procedimento cabe no corpo e não há comandos de ferramenta.

## Referências

Consultadas em 2026-11-27.

- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
- [OWASP WSTG, Authorization Testing](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/05-Authorization_Testing/README)
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
