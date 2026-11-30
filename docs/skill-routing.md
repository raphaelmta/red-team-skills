# Roteamento das skills

Use o pedido, o artefato disponível e a fase do trabalho para escolher a primeira skill. A passagem indicada é uma próxima etapa possível, não autorização automática para executá-la. Antes de ações no alvo, confira o contrato do engajamento (`engagements/<id>/contract.md`, cópia preenchida de `docs/engagement-contract.md`); quando o alvo é pessoa ou empresa, vale o contrato do caso (`cases/<id>/case.md`, de `docs/investigation-case.md`) no lugar dele.

| Entrada observada | Primeira skill | Passagem quando houver evidência |
|---|---|---|
| Engajamento novo de alvo técnico, ou outra skill parou por campo do contrato vazio ou ativo fora do escopo | `engagement-recon` | `cve-watch`, `web-exploitation`, `active-directory` ou outra disciplina conforme o serviço; `progression` se não houver próximo passo |
| Contrato pronto e pedido de conduzir o engajamento em paralelo ou ponta a ponta | `engagement-orchestrator` | `report-retest`; `engagement-recon` se faltar contrato; `progression` se travar |
| Operador travou após enumeração ou novo acesso | `progression` | `privesc-linux`, `privesc-windows`, `pivoting-tunneling`, `post-exploitation` (par conta/serviço a testar), `active-directory`, `web-exploitation`, `php-exploitation`, `cve-watch` |
| Produto e versão conhecidos, CVE ainda não escolhida | `cve-watch` | `cve-patch-analysis` para uma CVE específica; `exploitability-validation` quando já há ambiente e PoC público a ler; `sca-supply-chain` se a pergunta for o inventário de um projeto |
| CVE específica, commit de correção a achar ou ler | `cve-patch-analysis` | `exploitability-validation` ou `code-understanding` |
| Dependências de um projeto, SBOM, alerta SCA ou pacote a aprovar | `sca-supply-chain` | `cve-patch-analysis` para um caso específico; `exploitability-validation` para dependência alcançável; `oss-forensics` ou `malware-analysis` se houver sinal de pacote malicioso |
| Saída bruta de Semgrep, CodeQL ou outro scanner | `static-analysis-triage` | `exploitability-validation` para achado candidato |
| Código-fonte sem mapa de entrada, confiança e sink; fluxo a seguir; variantes de um padrão por busca | `code-understanding` | `hypothesis-audit` para revisão sistemática; `exploitability-validation` para candidato de trace |
| Hipóteses de segurança sobre funções conhecidas, ou regra validada a escrever para um achado | `hypothesis-audit` | `exploitability-validation` para achado candidato |
| Achado candidato já triado | `exploitability-validation` | `binary-exploitation` se for bug nativo explorável; `web-exploitation` para confirmação em alvo web; `report-retest` com a rodada encerrada |
| Artefato compilado ou empacotado sem fonte | `reverse-engineering` | `crash-analysis` quando o binário cai com uma entrada; `frida-instrumentation` para observar em execução; `binary-exploitation` só com a causa raiz de `crash-analysis`; `mobile-android` para a avaliação do app |
| Crash reproduzível, core dump ou relatório de sanitizer, com ou sem fonte | `crash-analysis` | `binary-exploitation` se a causa raiz permitir controle relevante; `reverse-engineering` ou `frida-instrumentation` para completar o caminho sem fonte |
| Falha de memória explicada e pergunta de viabilidade | `binary-exploitation` | `exploitability-validation` quando o veredito responde a um achado em validação; `report-retest` depois do veredito |
| Aplicação web com injeção, traversal, SSRF ou upload | `web-exploitation` | `php-exploitation` quando o passo seguinte depende de PHP; `jwt-pentest` para JWT; `web-api-authorization` para autorização/fluxo; `cve-watch` para produto com versão; `payload-delivery` com execução provada e sessão por obter |
| Alvo PHP com phpinfo/SAPI a interpretar, unserialize ou phar, segredo de framework vazado, LFI já confirmada a levar a execução, PHP-CGI/FPM, ou framework/CMS PHP com versão conhecida | `php-exploitation` | `web-exploitation` para classe genérica sem ângulo PHP; `cve-watch` para produto fora do ecossistema ou backport; `payload-delivery` para sessão; `privesc-linux`/`privesc-windows` após execução |
| API, IDOR/BOLA, papéis ou lógica de negócio | `web-api-authorization` | `web-exploitation` se aparecer classe de injeção |
| Acesso confirmado a host; credencial a reusar em hosts nomeados | `post-exploitation` | `privesc-*`, `pivoting-tunneling`, `active-directory`; `web-exploitation` para serviço web alcançado; `progression` sem próximo passo |
| Alvo com harness ou parser a exercitar, campanha de fuzzing a planejar ou acompanhar | `fuzzing` | `crash-analysis` para cada crash reproduzível; `reverse-engineering` ou `frida-instrumentation` para entender o alvo sem fonte. |
| Processo ou app em execução a observar com hooks (nativos, Java, Objective-C), ou patch a verificar em runtime | `frida-instrumentation` | `mobile-android`, `mobile-ios` ou `reverse-engineering` conforme o que o hook revelar; `crash-analysis`, `fuzzing` ou `exploitability-validation` com a evidência colhida; `report-retest` para o veredito de correção |
| APK ou app Android autorizado a avaliar | `mobile-android` | `frida-instrumentation` para hooks; `web-api-authorization` ou `jwt-pentest` para o backend em escopo; `reverse-engineering` para nativo e ofuscação; `cve-watch` para SDK com versão |
| IPA ou app iOS autorizado a avaliar | `mobile-ios` | `frida-instrumentation` para hooks; `web-api-authorization` ou `jwt-pentest` para o backend em escopo; `reverse-engineering` para o binário; `cve-watch` para SDK com versão |
| Atividade suspeita em repositório OSS público (commit, release, mantenedor) | `oss-forensics` | `sca-supply-chain` se a pergunta virar dependência afetada; `malware-analysis` para amostra recuperada; `cve-patch-analysis` para commit de correção |
| Vetor de execução já provado e payload de teste a gerar e entregar em CTF ou red team autorizado | `payload-delivery` | `post-exploitation` após a sessão; `privesc-*` ou `pivoting-tunneling` conforme o acesso |
| Serviço em loopback ou sub-rede interna inalcançável a partir do atacante | `pivoting-tunneling` | `post-exploitation` ou a disciplina do serviço alcançado; `engagement-recon` se o destino não estiver no escopo |
| Shell de usuário em Linux e pergunta de elevação local | `privesc-linux` | `post-exploitation` depois do root; `cve-watch` para CVE por versão de pacote |
| Shell de usuário em Windows e pergunta de elevação local | `privesc-windows` | `active-directory` se o host for de domínio; `post-exploitation` depois do SYSTEM; `cve-watch` para CVE por build |
| Domínio Windows: Kerberos, ACL, ADCS, trusts; uma senha contra várias contas | `active-directory` | `post-exploitation` para movimento lateral genérico e reúso em hosts nomeados |
| Fluxo OAuth 2.0 ou OIDC, SSO ou login por provedor externo como artefato central | `oauth-oidc` | `jwt-pentest` se o token obtido é JWT e a pergunta é a assinatura ou os claims; `web-api-authorization` para o alcance do token; `web-exploitation` quando `redirect_uri` vira injeção ou SSRF; `cve-watch` para produto de IdP com versão |
| API GraphQL como artefato central (endpoint que responde a `{__typename}`) | `graphql-pentest` | `web-api-authorization` para autorização por objeto, papel ou tenant; `web-exploitation` quando um argumento chega a injeção, SSRF ou comando; `jwt-pentest` se o token é o assunto; `cve-watch` para servidor com versão |
| Serviço gRPC ou gRPC-Web como artefato central (`content-type: application/grpc` ou reflexão respondendo) | `grpc-pentest` | `web-api-authorization` para autorização por objeto, papel ou tenant; `reverse-engineering` para recuperar o `.proto` de um binário; `web-exploitation` quando um campo chega a injeção, SSRF ou comando; `jwt-pentest` se o token é o assunto; `cve-watch` para servidor com versão |
| Canal WebSocket como artefato central (resposta `101` com `Upgrade: websocket`, cliente que abre `ws://` ou `wss://`) | `websocket-pentest` | `web-exploitation` quando um campo de mensagem chega a injeção, SSRF ou comando; `web-api-authorization` para autorização por objeto, papel ou tenant em API com contas e objetos; `jwt-pentest` se o token é o assunto; `cve-watch` para servidor com versão |
| Proxy ou balanceador na frente de uma origem HTTP, com pergunta sobre onde o pedido termina (`Content-Length` contra `Transfer-Encoding`, H2 downgrade) | `request-smuggling` | `cache-poisoning` quando o efeito é resposta alterada guardada em cache; `web-exploitation` para injeção de cabeçalho sem diferença front e origem; `cve-watch` para produto e versão do proxy |
| Cache compartilhado na frente da aplicação (`Age`, `X-Cache: hit`, `CF-Cache-Status`), com pergunta sobre chaves de cache, cabeçalho refletido fora da chave ou página de conta guardada | `cache-poisoning` | `request-smuggling` quando o meio é a dessincronização entre front e origem; `web-exploitation` para injeção em parâmetro sem pergunta de cache; `web-api-authorization` para o controle de acesso ao dado de conta; `cve-watch` para produto e versão do cache |
| Operação de uso único ou com limite (cupom, resgate, saque, convite, voto) com endpoint que lê o estado, e pergunta sobre pedidos simultâneos | `race-condition` | `web-api-authorization` para lógica, etapa fora de ordem ou autorização sem janela de tempo; `web-exploitation` quando o parâmetro do pedido chega a injeção, SSRF ou comando; `jwt-pentest` se o token é o assunto; `cve-watch` para produto com versão |
| Subdomínio do escopo com CNAME para domínio de provedor, ou NS delegado, e a resposta indica recurso inexistente (registro pendente a confirmar) | `subdomain-takeover` | `engagement-recon` para enumerar subdomínios ou abrir o contrato; `oauth-oidc` quando a pergunta é o que o IdP aceita como `redirect_uri`; `cve-watch` para produto com versão |
| Token JWT como artefato central | `jwt-pentest` | `web-api-authorization` se a falha for de autorização; `web-exploitation` quando `kid` ou `jku` viram injeção ou SSRF |
| Amostra suspeita a classificar | `malware-analysis` | `reverse-engineering` se a triagem exigir aprofundamento; `oss-forensics` se a amostra veio de repositório ou pacote público |
| Evidências prontas ou correção a verificar | `report-retest` | Encerrar só com a tabela de alterações do `log.md` fechada; item aberto volta à skill que o criou ou, se foi entregue em uso (túnel, sessão), à dependente nomeada na linha |
| Pedido sobre pessoa ou empresa como alvo (candidato, parceiro, a própria pessoa, equipe de uma empresa) | `investigation-intake` | `identity-resolution`, depois a skill de coleta do plano do caso |
| Caso de investigação aberto: identificadores a normalizar ou achado a atribuir ao alvo | `identity-resolution` | A skill de coleta do plano; `evidence-assessment` ao fim da coleta |
| Pessoa já confirmada e caso que pede processos, sanções, diários, sociedades ou candidaturas | `person-records` | `identity-resolution` para cada achado; `connection-mapping` em `conexoes`; `evidence-assessment` |
| Empresa com CNPJ confirmado: cadastro, sócios, sanções, sinais de empresa fantasma | `company-records` | `identity-resolution` para cada achado; `connection-mapping` em `conexoes`; `evidence-assessment` |
| E-mail verificado ou domínio verificado: em que vazamentos aparece | `breach-exposure` | `digital-footprint` só em `exposicao` pedida pela própria pessoa; em `exposicao` corporativa e `exposicao-equipe`, o plano de coleta de `investigation-intake`; `evidence-assessment` |
| Contas e perfis públicos a partir de e-mail, telefone ou username; riscos agregados da equipe | `digital-footprint` | `identity-resolution` para cada conta; `breach-exposure` em `exposicao-equipe`; `evidence-assessment` |
| Achados atribuídos de pessoa e empresa a ligar em um grafo de um salto | `connection-mapping` | `evidence-assessment`, depois `investigation-report` |
| Evidências coletadas de pessoa ou empresa sem código Admiralty nem confiança por afirmação | `evidence-assessment` | `investigation-report` |
| Caso de investigação avaliado, pronto para o relatório | `investigation-report` | Encerramento e descarte conforme o contrato do caso |

## Critério de escolha

Escolha a skill mais específica para o **trabalho pedido agora**. Uma palavra de ferramenta isolada não decide o fluxo: `frida` pode ser instrumentação, análise mobile ou apoio a um crash; `CVE` pode significar consulta de versão, patch de um caso ou dependência de um projeto. Se duas skills forem necessárias, execute a primeira até seu critério de saída, registre o resultado e então passe para a segunda.

Pessoa ou empresa como alvo começa sempre em `investigation-intake`, mesmo que o pedido já nomeie o que coletar ("veja os vazamentos dele", "quem são os sócios"): nenhuma consulta sobre o alvo acontece antes do contrato do caso. Alvo técnico (IP, domínio, aplicação) continua em `engagement-recon`; a diferença é pessoa ou empresa de um lado e infraestrutura do outro.

Exceção: com o caso **já aberto** e o pedido dentro do plano de coleta, a primeira skill é a do plano (`digital-footprint`, `breach-exposure`, `person-records`, `company-records`), não `investigation-intake`.

## Fronteiras que se confundem

| Dúvida | Regra |
|---|---|
| Credencial obtida, onde testar | Uma credencial contra hosts ou serviços nomeados é reúso: `post-exploitation`. Uma senha contra várias contas é spraying: `active-directory`. `progression` só prioriza e registra o par a testar |
| Crash em binário sem fonte | `crash-analysis` (gdb no binário ou no core dump). `reverse-engineering` é leitura estática do artefato |
| Outras ocorrências de um bug | Busca e leitura: `code-understanding`. Regra validada por fixtures: `hypothesis-audit`. Rodar scanner com regras prontas: `static-analysis-triage` |
| Veredito de exploração | `static-analysis-triage` para em candidato; `exploitability-validation` prova alcance; `binary-exploitation` avalia viabilidade de bug de memória |
| Pacote dentro de imagem | Um produto com versão: `cve-watch`. Inventário de dependências: `sca-supply-chain` |
| Arquivo recuperado de repositório ou pacote público | A história do repositório é de `oss-forensics`; o que o arquivo faz é de `malware-analysis` |
| APK | Avaliação do app (manifesto, componentes, tráfego, armazenamento): `mobile-android`. Biblioteca nativa, JNI e ofuscação: `reverse-engineering`. Hook pontual: `frida-instrumentation` |
| Upload ou execução de comando em web | Prova por marcador: `web-exploitation` ou `php-exploitation`. Listener e artefato de sessão: `payload-delivery` |
| Rollback | Quem cria remove antes de passar adiante. O que a skill seguinte precisa em pé (túnel, sessão, listener) segue como item aberto e quem encerra o último uso remove. `report-retest` só confere a tabela de alterações |
