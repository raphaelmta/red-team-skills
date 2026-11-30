---
name: progression
description: >
  Destrave CTF ou pentest autorizado sem próximo passo: reveja o log, reenumere o que o
  contexto novo abriu, ordene hipóteses e entregue à skill dona (privesc, pivoting, web,
  active-directory). Não autentica: testar credencial é de post-exploitation.
---

# Progressão

Quando o trabalho para, quase sempre falta usar algo que já foi coletado ou reenumerar com o contexto que
não existia no começo. Esta skill revê o `log.md`, reenumera o que o contexto novo abriu, ordena as
hipóteses e entrega a próxima à skill que a executa. Ela prioriza e registra; não autentica e não explora.

## Quando usar e quando não usar

**Use** quando já há enumeração ou acesso inicial em CTF ou pentest autorizado e não há próximo passo claro, ou quando outra skill devolveu "esgotado", "bloqueio legítimo" ou "sem rota".

| Situação | Vai para |
|---|---|
| O engajamento está começando, sem escopo, rede ou mapa inicial; ou falta campo do contrato | `engagement-recon` |
| O vetor já está identificado e falta executá-lo | A skill do vetor (`privesc-linux`, `privesc-windows`, `pivoting-tunneling`, `web-exploitation`, …) |
| Há pergunta definida sobre um acesso confirmado: impacto, credenciais, reúso, lateral | `post-exploitation` |
| Uma senha a testar em várias contas, ou trabalho de domínio | `active-directory` |
| As evidências estão prontas e falta relatar | `report-retest` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com ativos, limite de taxa, tentativas de autenticação e condições de parada | Pare e volte a `engagement-recon` |
| `engagements/<id>/log.md` com o que já existe: enumeração, acessos, credenciais, arquivos, versões, hipóteses descartadas, saldo de tentativas | Sem nenhuma enumeração não é travamento: `engagement-recon`. Com material fora do log, o passo 1 é trazê-lo para o log |
| Acesso à máquina de ataque e, se houver, ao foothold | Sem acesso, faça só a revisão do log (passos 1, 2 e 7) |

## Fluxo de decisão

1. Ponha o `log.md` em dia: cada host, serviço, credencial, arquivo e versão conhecidos, e para cada um "já usado onde" e "ainda não usado onde" (seção "Fila de hipóteses").
2. Para cada artefato obtido desde a última enumeração, responda as quatro perguntas, nesta ordem:
   a. O que ele deixa enumerar que antes era negado?
   b. Onde mais ele é plausivelmente aceito? (só registra o par; não testa)
   c. Ele revela superfície interna (porta em loopback, outra interface, outra rede)?
   d. Ele aponta para mais arquivos ou credenciais?
3. Reenumere o que a pergunta (a) abriu, e só isso, dentro do limite de taxa: portas completas se a primeira passada foi parcial, conteúdo web com a extensão e o vhost que agora se conhecem, serviço com a credencial já comprovada nele. Recurso: [reenumeracao.md](reenumeracao.md).
4. Releia respostas que foram tratadas como parede: `401`, `403`, `302`, tamanho de resposta divergente, porta filtrada. Cada uma é uma hipótese a registrar, não um fim.
5. Nada novo? Troque de classe de vetor em vez de insistir: versão exata conhecida, camada de autenticação, código ou binário disponível, outro host do escopo.
6. Há base local de notas ou writeups (`docs/environment.md` diz se existe)? Consulte pelo nome da tecnologia, versão e comportamento observado. Se não há, pule.
7. Ordene a fila de hipóteses (regra "Prioridade") e atribua o veredito.
8. Entregue a primeira hipótese da fila à skill dona, com o artefato que ela pede. Volte aqui quando ela devolver.

## Regras e limites

**Não autentica.** Esta skill não envia credencial a serviço nenhum além de reusar, no passo 3, uma credencial já comprovada no próprio serviço em que foi comprovada (e isso soma ao saldo).

Descobrir onde mais uma credencial entra é reúso, de `post-exploitation`; testar uma senha em várias contas é spraying, de `active-directory`. Aqui o resultado é a linha na fila: conta, serviço, host e por que é plausível.

**Não explora.** Vetor identificado vai para a skill dele. Se você está montando payload, túnel ou comando de elevação, saiu desta skill.

**Reenumeração restrita.** Só o que o contexto novo abriu; repetir a varredura inicial igual não é reenumerar. Toda varredura cita "Limite de taxa". Força bruta de conteúdo é o último recurso e usa lista de contexto, não a maior lista disponível.

**Prioridade.** Ordene por: (1) evidência direta já em mãos, (2) menor ação necessária para testar, (3) menor consumo de saldo e menor alteração no alvo, (4) proximidade do objetivo do contrato. Severidade teórica de uma CVE não entra antes desses quatro.

**Sinais de beco.** Mesma prova repetida com variação mínima mais de três vezes sem mudança de resposta; força bruta onde nada indica que a resposta está atrás de credencial; um serviço aprofundado por muito tempo sem que os outros tenham sido olhados. Ao reconhecer, registre o beco com o motivo e volte ao passo 2.

**Escopo.** Host, rede ou conta que apareceu durante o trabalho e não está no contrato entra no log como "visto, fora do escopo" e vai a `engagement-recon`; não entra na fila.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| Há ao menos uma hipótese nova na fila, com evidência e skill dona | Próximo passo definido | A hipótese entra como `suspeita`; quem a testa muda o estado |
| Um ramo foi descartado com evidência ("testei X e Y, a resposta foi sempre Z por este motivo") | Beco registrado | `descartada` |
| Todos os artefatos passaram pelas quatro perguntas, a reenumeração não trouxe nada e a troca de classe não se aplica | Travamento legítimo | Objetivo `inconclusiva`, com a lista do que foi percorrido |
| A fila só tem hipóteses que dependem de gate fechado (saldo esgotado, técnica ou ativo fora do contrato) | Bloqueado por contrato | `inconclusiva`, com o gate; vai a `engagement-recon` ou ao operador |
| Pedido parcial ("o que faço com esta credencial?", "só reveja o web") | Fila parcial | Só os artefatos pedidos passam pelo passo 2; o resto fica "não revisto" |
| Ferramenta de reenumeração falhou ou a saída veio truncada | Sem resposta | `inconclusiva`; repita antes de registrar que não há nada |

Travamento legítimo é raro. Só ele justifica escalar ao operador, e vai com o log e a lista do que foi percorrido.

## Fila de hipóteses

Fica no `log.md`, junto do inventário. Uma linha por hipótese:

```text
ID | Artefato de origem | Hipótese (entrada → efeito esperado) | Evidência | Skill dona | Custo (tentativas, alteração) | Estado
```

E, para cada credencial do inventário:

```text
Conta | Tipo (senha, hash, chave, token) | Origem | Comprovada em | Pares plausíveis ainda não testados (serviço@host, motivo)
```

Os "pares plausíveis" são o que `post-exploitation` recebe. Plausível tem motivo escrito: mesmo dono, mesmo serviço em outro host, nome de conta que aparece em outro lugar, chave cujo fingerprint está num `authorized_keys` coletado. "Pode ser que funcione" não é motivo.

## Para onde cada achado vai

| O que apareceu | Skill dona |
|---|---|
| Tarefa agendada, serviço, SUID, regra de sudo, privilégio no token | `privesc-linux` / `privesc-windows` |
| Porta em loopback, segunda interface, sub-rede interna | `pivoting-tunneling` |
| Credencial com pares plausíveis; acesso confirmado a outro host | `post-exploitation` |
| Conta de domínio, SPN, ACL, uma senha para várias contas | `active-directory` |
| Parâmetro, upload, inclusão de arquivo, vhost novo | `web-exploitation` |
| Alvo PHP com segredo de framework, `phpinfo`, desserialização | `php-exploitation` |
| Token JWT | `jwt-pentest` |
| Objeto de outro usuário acessível, papel, fluxo de negócio | `web-api-authorization` |
| Produto e versão exatos | `cve-watch` |
| Código-fonte ou binário obtido | `code-understanding`, `static-analysis-triage`, `reverse-engineering` |

**Estado de verificação (2026-11-27).** Opções de `nmap`, `ffuf`, `feroxbuster`, `gobuster` e `curl` conferidas com `--help`; nada foi executado contra alvo. Detalhe em [reenumeracao.md](reenumeracao.md).

## Critério de saída

- **Pedido completo:** o `log.md` está em dia, todo artefato novo passou pelas quatro perguntas e há um veredito da tabela.
- **Pedido parcial:** os artefatos pedidos passaram pelas quatro perguntas; os outros estão marcados "não revisto".
- **Em qualquer caso:** a hipótese entregue tem skill dona, evidência e o artefato que a skill pede; o saldo de tentativas está atualizado; nada foi criado no alvo por esta skill (se a reenumeração deixou arquivo de saída no foothold, foi removido).
- Pare antes disso numa condição de parada do contrato.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Vetor de elevação local | `privesc-linux` / `privesc-windows` | Host, conta, sinal observado |
| Porta em loopback ou rede interna | `pivoting-tunneling` | Host de salto, destino, evidência de escopo |
| Credencial com pares plausíveis, ou acesso a outro host | `post-exploitation` | Credencial, pares, saldo de tentativas |
| Trabalho de domínio ou uma senha para várias contas | `active-directory` | Credencial ou lista, saldo |
| Vetor web | `web-exploitation`, `php-exploitation`, `jwt-pentest` ou `web-api-authorization` | URL, parâmetro, resposta observada |
| Versão exata conhecida | `cve-watch` | Produto, versão, origem da informação |
| Código ou binário | `code-understanding`, `static-analysis-triage` ou `reverse-engineering` | O artefato e de onde veio |
| Ativo ou técnica fora do contrato | `engagement-recon` | A lacuna, campo a campo |
| Operador pede para conduzir o restante em ondas de subagentes | `engagement-orchestrator` | `log.md` com a fila de hipóteses |
| Travamento legítimo | Operador | `log.md` e a lista do que foi percorrido |
| Objetivo atingido | `report-retest` | `log.md` |

## Recursos

- [reenumeracao.md](reenumeracao.md) — comandos de reenumeração por contexto novo (portas, conteúdo web, vhosts, leitura local no foothold), com limite de taxa, e o estado de verificação das ferramentas. Abra no passo 3.

## Referências

Consultadas em 2026-11-27.

- [Nmap — guia de referência](https://nmap.org/book/man.html)
- [ffuf](https://github.com/ffuf/ffuf), [feroxbuster](https://github.com/epi052/feroxbuster), [gobuster](https://github.com/OJ/gobuster)
- [PTES — Technical Guidelines](http://www.pentest-standard.org/index.php/PTES_Technical_Guidelines) (o site só responde por HTTP)
- `docs/engagement-contract.md` — campos do contrato, estados, saldo de tentativas e passagem entre skills.
- `docs/environment.md` (opcional) — se a instalação tem base local de notas.
