---
name: subdomain-takeover
description: >
  Verifique tomada de subdomínio em escopo: CNAME ou NS pendente para serviço desativado, impressão digital do provedor e prova benigna. Enumerar subdomínios é de engagement-recon.
---

# Subdomain takeover

Verifica se um subdomínio do escopo aponta, por CNAME ou NS, para um recurso de terceiro que deixou de existir e que outra conta pode reivindicar. Primeiro confirma o registro pendente só por leitura; só reivindica com campo nominal do contrato e prova com um arquivo inofensivo, que remove ao fim.

## Quando usar e quando não usar

**Use** quando já há um subdomínio nomeado no escopo, com CNAME para domínio de provedor ou NS delegado, e a resposta indica recurso inexistente. Achar os subdomínios é outro trabalho.

| Situação | Vai para |
|---|---|
| Só o domínio é conhecido e falta listar subdomínios, ou o contrato não está preenchido | `engagement-recon` |
| A pergunta é o que o IdP aceita como `redirect_uri`, sem registro pendente | `oauth-oidc` |
| Produto e versão do serviço apontado já identificados, e a pergunta é a CVE | `cve-watch` |
| O subdomínio responde com aplicação viva do cliente e a pergunta é uma falha dela | `web-exploitation` |
| Reivindicar recurso em conta do cliente, ou emitir certificado, sem campo nominal | Não testa; `engagement-recon` para o contrato |
| Contrato ou escopo indefinidos | `engagement-recon` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com o subdomínio em "Ativos e contas em escopo" e "Técnicas permitidas" nomeando verificação de registro DNS pendente, mais "Limite de taxa" | Pare: volte a `engagement-recon`; `inconclusiva` |
| Para reivindicar, "Persistência e modificações" nomeando provedor, conta do operador, tipo e nome do recurso, arquivo de prova, janela máxima e a remoção | Só os passos de leitura (1 a 5); sem prova, o veredito é `em validação` |
| "Exclusões e terceiros" tratando o provedor como terceiro: só a conta própria do operador, nunca a do cliente | Não reivindique |
| Para provedor que emite certificado ao receber o domínio, a emissão coberta nos mesmos campos | Escolha outro recurso ou não reivindique nesse provedor |
| "Contato de deconfliction" | Sem canal, o aviso do passo 9 vai só no `log.md` |
| Lista de subdomínios nomeados, no máximo 20 por rodada | Peça; nenhum subdomínio é adivinhado |

## Fluxo de decisão

1. **Gate.** Confira a tabela de entrada. Falta escopo, técnica ou limite: pare e registre `inconclusiva`. Falta só o campo de modificações: siga só em leitura, até o passo 5.
2. **Registro.** Para cada subdomínio nomeado, leia CNAME, NS e a resposta do resolvedor. Recurso: [prova-e-remocao.md](prova-e-remocao.md).
3. **Cadeia.** Siga o CNAME até o nome final e anote o domínio do provedor. Cadeia que termina em nome do próprio cliente fica fora; nome de provedor sem registro (NXDOMAIN) é pendência do tipo "nome livre".
4. **Impressão do provedor.** Um pedido HTTP, com controle em subdomínio vivo do mesmo provedor se houver. A mensagem de recurso inexistente só vale para o provedor cuja documentação oficial a traz. Recurso: [impressoes-por-provedor.md](impressoes-por-provedor.md).
5. **Proteção do provedor.** Leia o que o provedor documenta sobre posse do domínio (TXT de verificação, domínio único por app, reserva do nome). Domínio já verificado por outra conta ou reservado: `descartada` por provedor.
6. **NS.** Para delegação, consulte cada servidor delegado pela zona: REFUSED ou SERVFAIL é sinal. Reivindicar é criar a zona no provedor de DNS e muda todos os nomes abaixo, por isso exige o nome da zona no contrato. Mesmo recurso de prova e remoção.
7. **Prova benigna.** Só com o gate do passo 1 inteiro: reivindique o recurso pela conta do operador, sirva um único arquivo de texto no caminho `/<token>.txt` com um token do `log.md`, leia-o pelo subdomínio com controle antes e depois e registre o horário. Recurso: [prova-e-remocao.md](prova-e-remocao.md).
8. **Remoção.** Dentro da janela nominal, remova o recurso ou a zona pelo comando inverso do provedor e confirme que o arquivo deixou de ser servido.
9. **Registrar e avisar.** A remoção devolve o subdomínio ao estado pendente: o achado continua aberto para o cliente corrigir o registro. Avise o contato do contrato e registre um veredito por subdomínio.

Pedido parcial ("esse CNAME está pendente?") executa 1 a 5 e informa que a reivindicação não foi tentada.

## Regras e limites

- **Ler antes de tocar.** Os passos 2 a 6 são leitura: no máximo 20 subdomínios por rodada, um pedido HTTP por subdomínio e o "Limite de taxa" do contrato, o que for menor. Sem registro nem resposta, não há o que reivindicar.
- **Reivindicar é modificar.** Criar recurso, domínio personalizado ou zona no provedor muda o que o subdomínio serve para qualquer visitante. Só com "Persistência e modificações" nominal, na conta do operador, e remoção ao fim; o inverso de cada ação está ao lado do comando no recurso.
- **Menor exposição.** Arquivo único de texto, token sem dado do cliente, sem página inicial, sem formulário, sem script. Não leia, não registre nem responda a tráfego de visitantes; o que chegar de terceiro fica sem coleta.
- **Janela curta.** A reivindicação dura o mínimo para a leitura de controle, teste e controle; passou a janela nominal do contrato, remova e registre `inconclusiva` para a prova.
- **Certificado e e-mail ficam fora.** Não peça certificado, não receba e-mail (MX) e não monte login. Provedor que emite certificado ao receber o domínio só se o contrato cobrir a emissão.
- **Zona inteira só nominal.** Delegação NS ou CNAME curinga afeta todos os nomes abaixo; sem a zona nomeada, fica em leitura.
- **Limpeza é parte do teste.** Recurso, domínio ou zona criados saem pelo comando inverso e entram em "Alterações no alvo" no momento em que são criados; remoção que falhou fica como item aberto com o motivo e o aviso ao contato no mesmo dia.
- **Impressão não é prova.** A mensagem de recurso inexistente, sozinha, é sinal; só o arquivo servido pelo subdomínio prova controle.
- **Resultado negativo vale por provedor e data.** Provedores mudam regras de posse do domínio.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| CNAME ou NS aponta para domínio de provedor, sem resposta lida ainda | Sinal | `suspeita` |
| Resposta de recurso inexistente com a impressão documentada, sem reivindicação (gate ausente, ou só leitura pedida) | Pendente, não provado | `em validação` |
| Arquivo de prova servido pelo subdomínio com controle antes e depois, e remoção confirmada | Tomada possível | `confirmada` |
| Domínio já verificado ou reservado por outra conta, ou recurso existente e vivo | Sem tomada possível agora | `descartada` por provedor e data |
| Provedor recusou a reivindicação sem motivo de posse (limite de conta, política) | Não provado | `inconclusiva`, com a mensagem |
| Timeout, SERVFAIL do resolvedor, falha de rede, impressão sem fonte oficial, gate faltando, janela vencida | Não testado | `inconclusiva`, com o motivo |

**Estado de verificação (2026-11-30).** **Executados** contra um servidor local em 127.0.0.1: o controle sem serviço, o controle com caminho inexistente, o arquivo de prova servido e lido com `--resolve`, a remoção e a nova leitura sem serviço.

`dig` e `curl` foram **conferidos** com `--help` nesta máquina (dig 9.18, curl 8.21). O laço de leitura e os comandos por provedor estão `não verificado`, salvo o que a documentação oficial consultada afirma; não houve laboratório com conta de provedor. Detalhe nos recursos.

## O que o revisor exige

Prova mínima é o arquivo de prova benigno servido pelo subdomínio e a remoção confirmada: CNAME ou NS lido com horário, resposta de controle antes, o token lido pelo subdomínio, o comando de remoção do provedor e a leitura depois da remoção sem o arquivo.

- Falsos positivos típicos: página de erro do próprio cliente confundida com a do provedor; CNAME para recurso que existe e responde; impressão de provedor sem fonte oficial; domínio protegido por verificação de posse; resposta de proxy ou WAF; SERVFAIL transitório do resolvedor tratado como delegação pendente.
- Reivindicar com conta do cliente, sem a janela nominal ou com conteúdo além do arquivo de prova invalida a prova.
- Só a impressão, sem arquivo servido, fica `em validação`; nunca `confirmada`.
- Pode reexecutar em leitura: as consultas de CNAME e NS, o pedido de controle e a leitura do caminho da prova (que deve devolver a ausência após a remoção). Não reivindica recurso de novo sem o campo do contrato e a janela ao alcance.
- Sem registro lido, arquivo servido e remoção registrados, o veredito é `inconclusiva`.

## Procedimento: o que decide

- **A pendência está no DNS do cliente.** O recurso morto é do provedor; quem corrige é o cliente, apagando o registro. Por isso o relatório fala do registro, não do provedor.
- **CNAME e NS não são iguais.** CNAME pendente toma um nome; NS pendente pode tomar a zona inteira. Trate NS com o dobro de cautela.
- **Mesmo texto, outro dono.** Páginas de erro parecidas aparecem em provedores diferentes e em proxies do cliente; confirme o provedor pelo nome final da cadeia, não pela página.
- **Cache do resolvedor.** Leitura logo após criar ou remover pode mostrar o estado antigo; confira com uma segunda leitura e o TTL do registro antes de concluir.
- **Impacto se lê, não se coleta.** Cookies com escopo do domínio pai, `redirect_uri` e CORS que aceitam o subdomínio são análise do que o cliente configurou, não coleta de tráfego.

## Critério de saída

- Cada subdomínio da lista tem registro lido, veredito e estado, ou o motivo de não ter sido testado.
- Todo recurso, domínio ou zona criados foram removidos e a leitura confirma que o arquivo de prova não é mais servido, ou há item aberto em "Alterações no alvo" com o motivo e o aviso ao contato.
- O subdomínio pendente ficou registrado como achado aberto para o cliente, com o registro DNS a apagar.
- **Pedido parcial**: bastam o gate, o registro, a cadeia e a impressão, com a reivindicação marcada como não tentada.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Subdomínios a enumerar, ou campo do contrato vazio | `engagement-recon` | Domínio, campo faltando |
| O IdP aceita o subdomínio como `redirect_uri` | `oauth-oidc` | Subdomínio e fluxo em teste |
| Produto e versão do serviço apontado identificados | `cve-watch` | Nome, versão e de onde saíram |
| Achado confirmado, ou subdomínios testados e descartados | `report-retest` | Registro DNS, arquivo de prova, remoção e entradas do `log.md` |
| Nada cedeu e não há outro caminho | `progression` | Lista de subdomínios e vereditos |

## Recursos

- [prova-e-remocao.md](prova-e-remocao.md) — abra nos passos 2, 6, 7 e 8: leitura de CNAME e NS, controle e teste do arquivo de prova, remoção e reconferência, com o laboratório local.
- [impressoes-por-provedor.md](impressoes-por-provedor.md) — abra nos passos 4 e 5: o que a documentação oficial de cada provedor diz sobre posse do domínio e liberação, e o que está `não verificado`.

## Referências

Consultadas em 2026-11-30.

- [Microsoft Learn, Prevent dangling DNS entries and avoid subdomain takeover](https://learn.microsoft.com/en-us/azure/security/fundamentals/subdomain-takeover) — registro pendente, CNAME como o mais exposto, TXT `asuid` de verificação, reserva de nome.
- [Heroku Dev Center, Custom Domain Name for Apps](https://devcenter.heroku.com/articles/custom-domains) — risco de registro desatualizado, domínio único por app, `domains:remove`.
- [GitHub Docs, Verifying your custom domain for GitHub Pages](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages) — verificação por TXT, liberação do domínio.
- [GitHub Docs, Securing your GitHub Pages site with HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https) — certificado automático ao definir o domínio.
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
