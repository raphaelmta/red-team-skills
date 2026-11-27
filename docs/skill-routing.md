# Roteamento das skills

Use o pedido, o artefato disponível e a fase do trabalho para escolher a primeira skill. A passagem indicada é uma próxima etapa possível, não autorização automática para executá-la. Antes de ações no alvo, confira `docs/engagement-contract.md`; quando o alvo é pessoa ou empresa, vale `docs/investigation-case.md` no lugar dele.

| Entrada observada | Primeira skill | Passagem quando houver evidência |
|---|---|---|
| Engajamento novo, escopo e superfície ainda indefinidos | `engagement-recon` | `cve-watch`, `web-exploitation`, `active-directory` ou outra disciplina conforme o serviço |
| Operador travou após enumeração ou novo acesso | `progression` | `privesc-linux`, `privesc-windows`, `pivoting-tunneling`, `post-exploitation` |
| Produto e versão conhecidos, CVE ainda não escolhida | `cve-watch` | `cve-patch-analysis` para uma CVE específica |
| CVE e commit de correção específicos | `cve-patch-analysis` | `exploitability-validation` ou `code-understanding` |
| Dependências de um projeto, SBOM ou alerta SCA | `sca-supply-chain` | `cve-patch-analysis` para um caso específico |
| Saída bruta de Semgrep, CodeQL ou outro scanner | `static-analysis-triage` | `exploitability-validation` para achado candidato |
| Código-fonte sem mapa de entrada, confiança e sink | `code-understanding` | `hypothesis-audit` para revisão sistemática |
| Hipóteses de segurança sobre funções conhecidas | `hypothesis-audit` | `exploitability-validation` para achado candidato |
| Achado candidato já triado | `exploitability-validation` | `binary-exploitation` se for bug nativo explorável |
| Artefato compilado ou empacotado sem fonte | `reverse-engineering` | `crash-analysis`, `frida-instrumentation` ou `binary-exploitation` conforme evidência |
| Crash reproduzível ou relatório de sanitizer | `crash-analysis` | `binary-exploitation` se a causa raiz permitir controle relevante |
| Falha de memória confirmada e pergunta de viabilidade | `binary-exploitation` | `report-retest` depois do veredito |
| Aplicação web com injeção, traversal, SSRF ou upload | `web-exploitation` | `php-exploitation` quando o passo seguinte depende de PHP; `jwt-pentest` para JWT; `web-api-authorization` para autorização/fluxo |
| Alvo PHP com phpinfo/SAPI a interpretar, unserialize ou phar, segredo de framework vazado, LFI já confirmada a levar a execução, PHP-CGI/FPM, ou framework/CMS PHP com versão conhecida | `php-exploitation` | `web-exploitation` para classe genérica sem ângulo PHP; `cve-watch` para produto fora do ecossistema ou backport; `privesc-linux`/`privesc-windows` após execução |
| API, IDOR/BOLA, papéis ou lógica de negócio | `web-api-authorization` | `web-exploitation` se aparecer classe de injeção |
| Acesso confirmado a host | `post-exploitation` | `privesc-*`, `pivoting-tunneling`, `active-directory` |
| Alvo com harness ou parser a exercitar, campanha de fuzzing a planejar ou acompanhar | `fuzzing` | `crash-analysis` para cada crash reproduzível |
| Processo ou app em execução a observar com hooks, ou patch a verificar em runtime | `frida-instrumentation` | `mobile-android`, `mobile-ios` ou `reverse-engineering` conforme o que o hook revelar |
| APK ou app Android autorizado a avaliar | `mobile-android` | `frida-instrumentation` para hooks; `web-api-authorization` ou `jwt-pentest` para o backend |
| IPA ou app iOS autorizado a avaliar | `mobile-ios` | `frida-instrumentation` para hooks; `web-api-authorization` ou `jwt-pentest` para o backend |
| Atividade suspeita em repositório OSS público (commit, release, mantenedor) | `oss-forensics` | `sca-supply-chain` se a pergunta virar dependência afetada |
| Payload de teste a gerar e entregar em CTF ou red team autorizado | `payload-delivery` | `post-exploitation` após acesso confirmado |
| Serviço em loopback ou sub-rede interna inalcançável a partir do atacante | `pivoting-tunneling` | `post-exploitation` ou a disciplina do serviço alcançado |
| Shell de usuário em Linux e pergunta de elevação local | `privesc-linux` | `post-exploitation` depois do root |
| Shell de usuário em Windows e pergunta de elevação local | `privesc-windows` | `active-directory` se o host for de domínio; `post-exploitation` depois do SYSTEM |
| Domínio Windows: Kerberos, ACL, ADCS, trusts | `active-directory` | `post-exploitation` para movimento lateral genérico |
| Token JWT como artefato central | `jwt-pentest` | `web-api-authorization` se a falha for de autorização |
| Amostra suspeita a classificar | `malware-analysis` | `reverse-engineering` se a triagem exigir aprofundamento |
| Evidências prontas ou correção a verificar | `report-retest` | Encerrar somente após rollback e limites documentados |
| Pedido sobre pessoa ou empresa como alvo (candidato, parceiro, a própria pessoa, equipe de uma empresa) | `investigation-intake` | `identity-resolution`, depois a skill de coleta do plano do caso |
| Caso de investigação aberto: identificadores a normalizar ou achado a atribuir ao alvo | `identity-resolution` | A skill de coleta do plano; `evidence-assessment` ao fim da coleta |
| Pessoa já confirmada e caso que pede processos, sanções, diários, sociedades ou candidaturas | `person-records` | `identity-resolution` para cada achado; `connection-mapping` em `conexoes`; `evidence-assessment` |
| Empresa por CNPJ: cadastro, sócios, sanções, sinais de empresa fantasma | `company-records` | `connection-mapping` em `conexoes`; `evidence-assessment` |
| E-mail verificado ou domínio verificado: em que vazamentos aparece | `breach-exposure` | `digital-footprint` só em `exposicao` pedida pela própria pessoa; em `exposicao` corporativa e `exposicao-equipe`, o plano de coleta de `investigation-intake`; `evidence-assessment` |
| Contas e perfis públicos a partir de e-mail, telefone ou username; riscos agregados da equipe | `digital-footprint` | `identity-resolution` para cada conta; `breach-exposure`; `evidence-assessment` |
| Achados atribuídos de pessoa e empresa a ligar em um grafo de um salto | `connection-mapping` | `evidence-assessment`, depois `investigation-report` |
| Evidências coletadas de pessoa ou empresa sem código Admiralty nem confiança por afirmação | `evidence-assessment` | `investigation-report` |
| Caso de investigação avaliado, pronto para o relatório | `investigation-report` | Encerramento e descarte conforme o contrato do caso |

## Critério de escolha

Escolha a skill mais específica para o **trabalho pedido agora**. Uma palavra de ferramenta isolada não decide o fluxo: `frida` pode ser instrumentação, análise mobile ou apoio a um crash; `CVE` pode significar consulta de versão, patch de um caso ou dependência de um projeto. Se duas skills forem necessárias, execute a primeira até seu critério de saída, registre o resultado e então passe para a segunda.

Pessoa ou empresa como alvo começa sempre em `investigation-intake`, mesmo que o pedido já nomeie o que coletar ("veja os vazamentos dele", "quem são os sócios"): nenhuma consulta sobre o alvo acontece antes do contrato do caso. Alvo técnico (IP, domínio, aplicação) continua em `engagement-recon`; a diferença é pessoa ou empresa de um lado e infraestrutura do outro.
