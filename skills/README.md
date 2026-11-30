# Catálogo de skills

Arquivo gerado por `python3 tools/skill_framework.py index`; não edite à mão.
Fonte de verdade: `manifest.json` e `<grupo>/<slug>/SKILL.md`. Roteamento em
`docs/skill-routing.md`, manutenção em `docs/skill-maintenance.md`.

## analysis (10)

| Skill | Quando usar |
|---|---|
| [`binary-exploitation`](analysis/binary-exploitation/SKILL.md) | Avalie a viabilidade de explorar bug de memória já explicado em binário nativo ELF: mitigações, primitivas, gadgets e veredito. Para explicar o crash use crash-analysis; para artefato sem fonte use reverse-engineering. |
| [`code-understanding`](analysis/code-understanding/SKILL.md) | Mapeie a superfície de um código-fonte, siga um dado da entrada ao sink, ache outras ocorrências de um bug ou entenda um mecanismo desconhecido. Revisão função a função é hypothesis-audit; candidato segue para exploitability-validation. |
| [`crash-analysis`](analysis/crash-analysis/SKILL.md) | Investigue a causa raiz de crash nativo (segfault, sanitizer, core dump): com fonte, ASAN, gdb/rr e cobertura; sem fonte, gdb no binário ou no core. Viabilidade de exploit segue para binary-exploitation. |
| [`exploitability-validation`](analysis/exploitability-validation/SKILL.md) | Valide se um achado candidato já triado é alcançável e explorável, com estágios, gates e veredito baseado em prova. Saída bruta de scanner vai primeiro para static-analysis-triage; crash concreto vai para crash-analysis. |
| [`frida-instrumentation`](analysis/frida-instrumentation/SKILL.md) | Instrumente processo ou app com Frida para observar comportamento em runtime ou verificar patch. Use para frida-trace e hooks nativos, Java e Objective-C; análise mobile ampla usa mobile-android ou mobile-ios. |
| [`fuzzing`](analysis/fuzzing/SKILL.md) | Planeje fuzzing coverage-guided, escolha harness e corpus, acompanhe cobertura e triae crashes com AFL++, libFuzzer ou equivalentes. Crash reproduzível segue para crash-analysis. |
| [`hypothesis-audit`](analysis/hypothesis-audit/SKILL.md) | Revise funções conhecidas de um código-fonte por hipótese e checker determinístico, ou escreva regra validada para um achado. Código sem mapa e caça de variantes por busca: code-understanding; achado: exploitability-validation. |
| [`reverse-engineering`](analysis/reverse-engineering/SKILL.md) | Analise estaticamente artefato sem fonte (ELF/PE, Electron, .NET, Python empacotado, lib nativa de APK, firmware). App Android vai para mobile-android; amostra suspeita, malware-analysis; crash, crash-analysis. |
| [`smart-contract-audit`](analysis/smart-contract-audit/SKILL.md) | Audite contrato inteligente EVM com fonte ou endereço em escopo: reentrância, controle de acesso, contabilidade, oráculos, assinaturas e upgrade, com prova em fork local. Nunca transaciona em rede principal. |
| [`static-analysis-triage`](analysis/static-analysis-triage/SKILL.md) | Rode scanners como Semgrep, CodeQL e Joern ou triae a saída bruta deles: deduplique, priorize e contextualize. Um candidato segue para exploitability-validation, não vira finding por estar no SARIF. |

## coordination (4)

| Skill | Quando usar |
|---|---|
| [`engagement-orchestrator`](coordination/engagement-orchestrator/SKILL.md) | Conduza pentest ou CTF com contrato pronto em ondas de subagentes: sinais, plano por tabela, executores em paralelo, revisor independente e auditoria de cobertura. Abrir contrato é engagement-recon. |
| [`engagement-recon`](coordination/engagement-recon/SKILL.md) | Abra um pentest ou CTF autorizado de alvo técnico: pasta do engajamento, contrato, rota e mapa inicial. Use também quando outra skill parar por campo do contrato vazio ou ativo fora do escopo. Trabalho travado vai para progression. |
| [`progression`](coordination/progression/SKILL.md) | Destrave CTF ou pentest autorizado sem próximo passo: reveja o log, reenumere o que o contexto novo abriu, ordene hipóteses e entregue à skill dona (privesc, pivoting, web, active-directory). Não autentica: testar credencial é de post-exploitation. |
| [`report-retest`](coordination/report-retest/SKILL.md) | Consolide evidências de pentest em relatório reproduzível, justifique severidade e verifique correções no reteste. Use após validação técnica; hipótese ainda aberta volta à skill técnica. |

## intelligence (4)

| Skill | Quando usar |
|---|---|
| [`cve-patch-analysis`](intelligence/cve-patch-analysis/SKILL.md) | Ache e analise o commit que corrigiu uma CVE específica e, quando preciso, reproduza a versão vulnerável em laboratório. Para descobrir CVEs a partir de versão use cve-watch; para dependências de projeto use sca-supply-chain. |
| [`cve-watch`](intelligence/cve-watch/SKILL.md) | Descubra e priorize CVEs aplicáveis a produto e versão usando fontes atuais como NVD, KEV, EPSS e advisories. Registre data da consulta. Para commit de correção de uma CVE conhecida use cve-patch-analysis. |
| [`oss-forensics`](intelligence/oss-forensics/SKILL.md) | Investigue atividade suspeita em repositório OSS público com linha do tempo, atribuição, intenção e impacto sustentados por evidências GitHub, git e arquivos históricos. Para dependências vulneráveis use sca-supply-chain. |
| [`sca-supply-chain`](intelligence/sca-supply-chain/SKILL.md) | Investigue dependências, SBOM, advisories e risco de supply chain; confirme versão e alcançabilidade antes de priorizar. Produto com versão única vai para cve-watch; uma CVE e seu patch, cve-patch-analysis. |

## investigation (9)

| Skill | Quando usar |
|---|---|
| [`breach-exposure`](investigation/breach-exposure/SKILL.md) | Verifique em quais vazamentos um e-mail ou domínio verificado aparece: nome, data e tipos de dado, nunca o conteúdo. Pedido de testar senha vazada ou de baixar a base cai aqui e é recusado. Perfis públicos ficam em digital-footprint. |
| [`company-records`](investigation/company-records/SKILL.md) | Levante cadastro, quadro societário, histórico, sanções e sinais de empresa fantasma de empresa com CNPJ confirmado em caso aberto, com fonte e data. Ligações entre várias entidades vão para connection-mapping. |
| [`connection-mapping`](investigation/connection-mapping/SKILL.md) | Monte o grafo de vínculos entre pessoas e empresas já levantadas, uma aresta por vínculo permitido com evidência, período e confiança, em um salto. Levantar cada entidade fica em company-records e person-records. |
| [`digital-footprint`](investigation/digital-footprint/SKILL.md) | Ache contas e perfis públicos a partir de e-mail, telefone ou username em caso aberto, só conteúdo público sem login, e entregue riscos agregados no modo exposicao-equipe. Registros oficiais ficam em person-records. |
| [`evidence-assessment`](investigation/evidence-assessment/SKILL.md) | Avalie evidências já coletadas de pessoa ou empresa: código Admiralty, origem comum e confiança 0-5 por afirmação, por tabela e nunca por opinião. Rode antes de investigation-report; coleta fica nas skills de fonte. |
| [`identity-resolution`](investigation/identity-resolution/SKILL.md) | Decida se perfil, processo ou registro achado é do alvo: normalize CPF, CNPJ, e-mail, telefone e username, aplique a regra dos dois identificadores e marque possível homônimo. Não recoleta; coleta fica nas skills de fonte. |
| [`investigation-intake`](investigation/investigation-intake/SKILL.md) | Abra qualquer investigação de pessoa ou empresa: verifique o solicitante, defina tipo de caso, limite de saída e plano de coleta, e recuse monitoramento. Alvo técnico (IP, domínio, aplicação) vai para engagement-recon. |
| [`investigation-report`](investigation/investigation-report/SKILL.md) | Redija o relatório de investigação de pessoa ou empresa por tipo de caso: afirmação com citação e confiança, lacunas, o que não se coletou, CPF mascarado, sem senha. Pentest e reteste ficam em report-retest. |
| [`person-records`](investigation/person-records/SKILL.md) | Colete registros públicos de pessoa já confirmada: processos, diários oficiais, sanções, sociedades, candidaturas. Só fontes dentro do limite de saída do caso. Contas e perfis online ficam em digital-footprint. |

## mobile (2)

| Skill | Quando usar |
|---|---|
| [`mobile-android`](mobile/mobile-android/SKILL.md) | Avalie APK ou app Android autorizado: manifesto, DEX, IPC, deep links, armazenamento, proxy e execução em device de teste. Para hooks aprofundados use frida-instrumentation. |
| [`mobile-ios`](mobile/mobile-ios/SKILL.md) | Avalie IPA ou app iOS autorizado: assinatura, plist, Keychain, armazenamento, proxy e comportamento em device de teste. Para hooks aprofundados use frida-instrumentation. |

## operations (31)

| Skill | Quando usar |
|---|---|
| [`active-directory`](operations/active-directory/SKILL.md) | Use para pentest autorizado de domínio Windows: Kerberos, BloodHound, ACL, ADCS, trusts, DCSync e password spraying com contas/limites definidos. Para privilégio local use privesc-windows; para movimento lateral genérico use post-exploitation. |
| [`agent-pentest`](operations/agent-pentest/SKILL.md) | Teste agente de IA com ferramentas em escopo: abuso de ferramenta, agência excessiva, sequestro de objetivo por conteúdo, envenenamento de memória e confiança entre agentes ou servidores de ferramentas. |
| [`aspnet-exploitation`](operations/aspnet-exploitation/SKILL.md) | Teste superfície específica de ASP.NET e IIS em escopo: ViewState e machineKey, trace e elmah, nomes curtos, deserialização .NET e CVEs por versão. Classe web genérica fica em web-exploitation. |
| [`cache-poisoning`](operations/cache-poisoning/SKILL.md) | Teste envenenamento e engano de cache web em escopo: chaves de cache, cabeçalhos não chaveados, cache deception e parâmetros ocultos, sempre com cache buster próprio. Dessincronização HTTP é request-smuggling. |
| [`ci-cd-pentest`](operations/ci-cd-pentest/SKILL.md) | Avalie pipeline de CI/CD em escopo: gatilhos por pull request, injeção em workflow, segredos e tokens, runners compartilhados e envenenamento de artefato ou cache. Dependência vulnerável é sca-supply-chain. |
| [`cloud-pentest`](operations/cloud-pentest/SKILL.md) | Avalie conta AWS, Azure ou GCP em escopo com credencial de teste: identidade e políticas, caminhos de elevação, storage público, metadata e segredos. Cluster é kubernetes-pentest; pipeline é ci-cd-pentest. |
| [`container-escape`](operations/container-escape/SKILL.md) | Avalie fuga de contêiner para o host a partir de shell dentro dele: capabilities, modo privilegiado, socket do runtime, montagens do host, namespaces e kernel. RBAC e API do cluster: kubernetes-pentest. |
| [`graphql-pentest`](operations/graphql-pentest/SKILL.md) | Teste API GraphQL em escopo: introspecção, sugestões de campo, batching e aliases, profundidade, mutations sem controle e injeção via resolvers. Autorização por objeto fica em web-api-authorization. |
| [`grpc-pentest`](operations/grpc-pentest/SKILL.md) | Teste serviço gRPC ou gRPC-Web em escopo: reflexão, descoberta de métodos sem .proto, metadados de autenticação, métodos sem controle e entrada malformada. Autorização por objeto: web-api-authorization. |
| [`iot-pentest`](operations/iot-pentest/SKILL.md) | Avalie dispositivo IoT ou embarcado em escopo: serviços de rede, UART e JTAG, extração de firmware, atualização, MQTT/CoAP e app companheiro. Análise do firmware extraído fica em reverse-engineering. |
| [`jwt-pentest`](operations/jwt-pentest/SKILL.md) | Teste falhas de autenticação JWT: alg none/confusion, JKU, KID, segredo fraco, assinatura e claims. Use quando o artefato central for um token JWT; outras classes web vão para web-exploitation. |
| [`kubernetes-pentest`](operations/kubernetes-pentest/SKILL.md) | Avalie cluster Kubernetes em escopo: API e kubelet expostos, RBAC, service accounts, secrets, pods privilegiados e políticas de rede. Sair do contêiner para o nó é container-escape. |
| [`llm-pentest`](operations/llm-pentest/SKILL.md) | Teste aplicação com LLM em escopo: injeção de prompt direta e indireta, vazamento de prompt de sistema e de dados, saída não tratada que vira XSS ou comando, e abuso de custo. Agente com ferramentas: agent-pentest. |
| [`malware-analysis`](operations/malware-analysis/SKILL.md) | Analise defensivamente amostra suspeita ou artefato de incidente (executável, documento, script): contenção, triagem estática/dinâmica, veredito com família e IOCs. Para reverter uma rotina a fundo use reverse-engineering; não é geração de payload. |
| [`nextjs-exploitation`](operations/nextjs-exploitation/SKILL.md) | Teste superfície específica de Next.js e Node em escopo: middleware e rotas, Server Actions, dados em _next/data, SSRF de imagem, prototype pollution e CVEs por versão. Classe web genérica: web-exploitation. |
| [`oauth-oidc`](operations/oauth-oidc/SKILL.md) | Teste fluxos OAuth 2.0 e OIDC em escopo: redirect_uri, state, PKCE, troca de código, escopos, mistura de IdP e SSO. Assinatura e claims de token ficam em jwt-pentest; papéis e IDOR, em web-api-authorization. |
| [`payload-delivery`](operations/payload-delivery/SKILL.md) | Planeje geração, entrega e validação de payload de teste com vetor de execução já provado em CTF ou red team autorizado: listener, formato e limpeza. Amostra suspeita vai para malware-analysis; após a sessão use post-exploitation. |
| [`php-exploitation`](operations/php-exploitation/SKILL.md) | Teste a superfície específica de PHP em escopo autorizado: phpinfo/SAPI, type juggling, unserialize/phar, LFI até execução, PHP-CGI/FPM, segredo de framework vazado (Laravel, Symfony), CMS e CVEs recentes. Classe web genérica fica em web-exploitation. |
| [`pivoting-tunneling`](operations/pivoting-tunneling/SKILL.md) | Alcance serviço ou rede interna em escopo a partir de host já comprometido com SSH, SOCKS, chisel, ligolo ou proxychains. Use para porta em loopback, sub-rede interna ou falta de rota; registre e reverta túneis. |
| [`post-exploitation`](operations/post-exploitation/SKILL.md) | Após acesso confirmado em host de pentest autorizado, avalie impacto, credenciais, reúso de uma credencial em hosts nomeados, movimento lateral, persistência e rollback. Elevação local é de privesc-linux/windows; uma senha em várias contas, active-directory. |
| [`privesc-linux`](operations/privesc-linux/SKILL.md) | Avalie elevação local user→root em Linux após foothold: sudo, SUID, capabilities, cron, serviços, credenciais e kernel. Priorize configuração antes de exploit de kernel; depois use post-exploitation. |
| [`privesc-windows`](operations/privesc-windows/SKILL.md) | Avalie elevação local user→SYSTEM em Windows após foothold: tokens, serviços, ACLs, UAC, tarefas e AlwaysInstallElevated. Para domínio use active-directory; depois use post-exploitation. |
| [`race-condition`](operations/race-condition/SKILL.md) | Teste condição de corrida em web ou API em escopo: uso único repetido, limites ultrapassados e estados intermediários, com envio sincronizado e contas de teste. Lógica sem janela de tempo: web-api-authorization. |
| [`request-smuggling`](operations/request-smuggling/SKILL.md) | Teste dessincronização HTTP entre proxy e origem em escopo: CL.TE, TE.CL, H2 downgrade e CL.0, com detecção por tempo antes de qualquer prova que afete outros usuários. Envenenar cache é cache-poisoning. |
| [`spring-exploitation`](operations/spring-exploitation/SKILL.md) | Teste superfície específica de Spring e Spring Boot em escopo: Actuator exposto, heapdump, env e refresh, SpEL, binding de propriedades e CVEs por versão. Classe web genérica fica em web-exploitation. |
| [`subdomain-takeover`](operations/subdomain-takeover/SKILL.md) | Verifique tomada de subdomínio em escopo: CNAME ou NS pendente para serviço desativado, impressão digital do provedor e prova benigna. Enumerar subdomínios é de engagement-recon. |
| [`web-api-authorization`](operations/web-api-authorization/SKILL.md) | Teste autorização horizontal/vertical, IDOR/BOLA, papéis, tenants, sessão e lógica de negócio em web/API com contas e objetos de teste. Para injeção use web-exploitation; para assinatura JWT use jwt-pentest. |
| [`web-exploitation`](operations/web-exploitation/SKILL.md) | Teste classes web como SQLi, XSS, LFI, SSRF, command injection, SSTI, deserialization e upload em escopo autorizado. Passo específico de PHP vai para php-exploitation; autorização para web-api-authorization; JWT para jwt-pentest. |
| [`websocket-pentest`](operations/websocket-pentest/SKILL.md) | Teste WebSocket em escopo: handshake e Origin (CSWSH), autenticação por mensagem, autorização por canal e injeção em mensagens. Classe de injeção já identificada segue em web-exploitation. |
| [`wireless-pentest`](operations/wireless-pentest/SKILL.md) | Avalie rede Wi-Fi em escopo com adaptador em modo monitor: inventário, captura de handshake e PMKID, WPA2/WPA3, Enterprise com AP de teste e segmentação. Deauth só com item nominal no contrato. |
| [`wordpress-exploitation`](operations/wordpress-exploitation/SKILL.md) | Teste WordPress em escopo: versão do core, plugins e temas com CVE, xmlrpc, REST de usuários, upload e editor após acesso de administrador de teste. Técnica de PHP sem ângulo WordPress: php-exploitation. |
