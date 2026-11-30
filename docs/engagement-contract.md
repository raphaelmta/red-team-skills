# Contrato de engajamento e evidência

Preencha este contrato antes de executar ações no alvo. Em CTF, o regulamento da plataforma e o alvo da máquina fazem o papel de autorização. Um campo desconhecido não autoriza ampliar o teste: registre a lacuna e continue somente com ações já cobertas.

Este arquivo é o modelo e não se preenche. Cada engajamento tem uma pasta `engagements/<id>/` na raiz do projeto em uso, fora de qualquer repositório publicado, com `contract.md` (cópia preenchida deste contrato) e `log.md` (o registro único descrito abaixo: evidências, inventário, tentativas e alterações). Em CTF vale a mesma pasta, com o nome da máquina como `<id>`. `engagement-recon` cria a pasta, as skills técnicas acrescentam ao `log.md` e `report-retest` lê dele.

## Regras de abordagem

| Campo | Valor do engajamento |
|---|---|
| Identificador e objetivo | `<id e objetivo mensurável>` |
| Ativos e contas em escopo | `<IPs, domínios, aplicações, usuários de teste>` |
| Exclusões e terceiros | `<alvos proibidos e dependências fora do escopo>` |
| Janela e fuso | `<início, fim, fuso>` |
| Modalidade | `<CTF/lab, pentest, red team>` |
| Técnicas permitidas | `<enumeração, fuzzing, autenticação, exploração, persistência etc.>` |
| Limite de taxa | `<requisições/segundo, threads, horário de scans>` |
| Tentativas de autenticação | `<contas permitidas, máximo por conta/janela, margem de lockout>` |
| Dados e credenciais | `<o que pode ser lido, armazenado e por quanto tempo; cifragem e descarte>` |
| Persistência e modificações | `<permitidas? quais? plano de rollback>` |
| Provas OOB e cloud | `<listener aprovado; endpoints internos/metadata em escopo?>` |
| Contato de deconfliction | `<canal e responsável>` |
| Condições de parada | `<lockout, instabilidade, acesso a terceiro, objetivo atingido, horário>` |
| Relatório e reteste | `<destino, prazo, regra de severidade, janela de reteste>` |

**Regra de execução:** antes de uma ação, confirme alvo, técnica, janela e limite aplicáveis. Se a ação puder afetar contas, disponibilidade, dados ou configuração, use o menor experimento que responde à hipótese. Pare no limite acordado, no primeiro sinal de instabilidade ou quando a prova já for suficiente. Registre a decisão e o rollback.

## Escopo e limites estruturados

Forma numérica dos campos acima, lida por `tools/contract_scope.py` e pela conferência de achados. Copie para o `contract.md` do engajamento e preencha.

```yaml
scope:
  assets: ["PREENCHER"]
  exclusions: []
limits:
  requests_per_second: PREENCHER
  max_parallel_agents: PREENCHER
  auth_attempts: {per_account: PREENCHER, window_minutes: PREENCHER}
```

Exemplo de bloco preenchido (só ilustração; não é lido por `tools/contract_scope.py`):

```text
scope:
  assets: ["172.16.12.67", "10.0.0.0/24", "app.exemplo.test", "*.exemplo.test"]
  exclusions: ["10.0.0.5"]
limits:
  requests_per_second: 20
  max_parallel_agents: 3
  auth_attempts: {per_account: 3, window_minutes: 30}
```

- Enquanto houver `PREENCHER` no bloco yaml, a leitura recusa o bloco com erro e o engajamento volta a `engagement-recon`; o modelo não vale como escopo.
- Apagar o bloco inteiro também é permitido: o bloco é opcional.
- Ele repete em forma numérica os campos "Ativos e contas em escopo", "Exclusões e terceiros", "Limite de taxa" e "Tentativas de autenticação". Em divergência entre o bloco e a tabela, vale o mais restrito.
- Sem o bloco não há onda paralela: o trabalho segue em série, uma skill por vez.

## Registro de evidência por hipótese

Use uma entrada por hipótese. Não transforme um sinal de scanner em vulnerabilidade confirmada sem validação.

```text
ID / hipótese:
Alvo e por que está no escopo:
Fonte da hipótese (scan, código, CVE, observação):
Estado: suspeita | em validação | confirmada | descartada | inconclusiva
Horário e fuso:
Ação / comando / pedido HTTP (dados sensíveis redigidos):
Saída relevante / caminho do artefato / hash:
Observado (fato diretamente visto):
Inferido (explicação provável e sua base):
Desconhecido / limite da prova:
Impacto demonstrado, sem extrapolar:
Artefatos criados ou alterações no alvo:
Rollback e confirmação da restauração:
Próximo teste ou skill responsável:
```

## Estados e vereditos

O campo `Estado` tem cinco valores e toda skill usa estes. Uma skill pode ter vereditos mais finos (por exemplo "pré-condição presente, não disparada"), desde que diga a qual estado cada um corresponde.

| Estado | Quando |
|---|---|
| `suspeita` | Há sinal (scanner, versão, leitura de código) e nenhum teste próprio |
| `em validação` | O teste começou e ainda não respondeu à hipótese |
| `confirmada` | O efeito foi observado no alvo ou em réplica fiel, com o artefato guardado |
| `descartada` | Um teste que cobre a hipótese deu negativo, com o artefato guardado |
| `inconclusiva` | O teste não pôde ser feito ou não respondeu; a lacuna está escrita |

O estado responde à hipótese da entrada. "O bug dispara" e "esta técnica de exploração funciona" são hipóteses diferentes, com entradas diferentes: a primeira pode estar `confirmada` e a segunda `descartada`. Candidato recebido de outra skill chega com o estado que ela registrou e não é herdado como fato; quem valida abre a própria entrada.

## Tentativas de autenticação

Toda tentativa de login conta contra o campo "Tentativas de autenticação", venha de onde vier: reúso de credencial, spraying, `su` local, enumeração que autentica, ferramenta automática com modo de força bruta. Antes de cada tentativa, some a linha no `log.md`; a skill seguinte parte do saldo, não do zero.

```text
Conta | Serviço e host | Tentativas nesta janela | Máximo do contrato | Última (horário e fuso) | Resultado
```

- **Reúso** é uma credencial já obtida contra hosts ou serviços nomeados; quem autentica é `post-exploitation`.
- **Spraying** é uma senha contra várias contas; só em `active-directory`, com lista de contas e margem de lockout do contrato.
- `progression` prioriza e registra o par conta/serviço a testar; não testa credencial.
- Usar de novo uma credencial **já comprovada no mesmo serviço** (reenumerar autenticado, reabrir a sessão) não é teste de credencial: qualquer skill pode fazê-lo, somando ao saldo.
- Senha achada no host e testada em `su` ou `sudo` **nesse mesmo host** é vetor de elevação local, de `privesc-linux`: uma tentativa por conta com indício, somada ao saldo. No Windows, credencial achada segue para `post-exploitation`.
- Pedido com token ou cookie forjado não é tentativa de autenticação: conta no "Limite de taxa".

## Alterações no alvo

Tudo que a operação cria ou muda no alvo ou na máquina de ataque entra no `log.md` **no momento em que é feito**, com o comando que desfaz. Quem cria remove antes de passar adiante. A exceção é o que a skill seguinte precisa em pé (um túnel, uma sessão, um listener): fica como item aberto, com o comando de remoção completo (os dois lados, na ordem de fechamento) e a skill que depende dele. Se o trabalho passar a outra skill que ainda o usa, troca-se o nome da dependente na linha. Quem encerra o último uso remove antes o que criou nos hosts que só alcança por ele e então executa o comando. O que não puder ser removido fica como pendência com o motivo. `report-retest` só confere a lista: não executa rollback de outra skill, e não se chega a ela com item aberto sem motivo escrito.

```text
O quê (arquivo, conta, serviço, túnel, regra, configuração) | Onde | Criado em | Comando de remoção | Removido em / pendência
```

Ação **irreversível** não tem comando de remoção: troca de senha de conta real, exclusão, sobrescrita sem cópia e extração em massa de credenciais (base do domínio inteira, ou SAM, LSA e memória do LSASS de um host), porque o que foi extraído não volta. Só se executa com item nominal em "Persistência e modificações" ou "Dados e credenciais", e a entrada diz `irreversível`.

**Exemplo nunca mais largo que o gate:** se a skill limita a ação a hosts nomeados, a uma conta ou a uma taxa, todo comando escrito nela obedece ao mesmo limite. Comando que escreve, extrai em massa, autentica ou varre cita ao lado o campo do contrato que o libera.

## Passagem entre skills

Entregue o `log.md` atualizado (evidências, inventário de ativos, saldo de tentativas, alterações pendentes) e diga o artefato que a skill seguinte recebe. A skill seguinte não repete enumeração já concluída e não herda uma hipótese como fato. Se ela exigir uma entrada que a anterior não produz, a lacuna é registrada e resolvida antes de continuar, não contornada. Em onda paralela, cada executor escreve só em `engagements/<id>/waves/<onda>/<agente>.md`; apenas o orquestrador escreve no `log.md`, ao fechar a onda. A cota de tentativas de autenticação é fechada por executor antes da onda (`max_parallel_agents` divide o saldo), e nenhum executor ultrapassa a sua.

Ao chegar ao relatório, cada achado confirmado deve apontar para as entradas e artefatos que sustentam seus passos e impacto.
