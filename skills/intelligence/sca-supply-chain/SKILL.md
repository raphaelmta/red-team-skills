---
name: sca-supply-chain
description: >
  Investigue dependências, SBOM, advisories e risco de supply chain em projeto; confirme
  versão e alcançabilidade antes de priorizar. Para uma CVE e seu patch use
  cve-patch-analysis.
---

# SCA e Supply Chain Skill

Metodologia para inventariar dependências, descobrir vulnerabilidades conhecidas, decidir quais
importam (alcançabilidade e exploração real), caçar sinais de supply chain e propor correções
verificáveis. Cada passo usa ferramentas públicas ou procedimento manual.

Ordem de trabalho: **inventário -> consulta de advisories -> alcançabilidade -> priorização ->
sinais de supply chain -> correção -> verificação**. Cada etapa tem um critério de saída.

---

## Quando usar e quando não usar

**Use** quando o objeto é a árvore de dependências de um projeto: lockfile ou manifest a auditar, SBOM
a cruzar com advisories, alerta de `npm audit`/Dependabot a triar, pacote a aprovar antes de instalar,
Action ou binário de CI sem pin.

**Não use:**

| Situação | Vai para |
|---|---|
| Um produto com versão única observado num alvo (banner, pacote de serviço) | `cve-watch` |
| Uma CVE específica: achar o commit, ler o patch, reproduzir a versão vulnerável | `cve-patch-analysis` |
| Quem fez o quê e quando no repositório público de uma dependência (commit forçado, release removida) | `oss-forensics` |
| Provar com trilha de dados que o achado alcançável é explorável | `exploitability-validation` |
| Amostra de pacote malicioso a classificar e extrair IOCs | `malware-analysis` |
| Fornecedor como empresa (cadastro, sócios, sanções), não como código | `investigation-intake` |

---

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Autorização para ler o projeto e escopo conforme `docs/engagement-contract.md` (repositório, imagens, se pode propor ou aplicar correção) | Pare e peça. Sem autorização de escrita, não aplique a 3.6: entregue só a proposta |
| O projeto: código-fonte com manifests e lockfiles, ou imagem, ou só um SBOM | Só SBOM: siga, com alcançabilidade `not_evaluated`. Sem lockfile: 3.1 passo 6. Nada disso: pare |
| Acesso de rede a OSV, KEV, EPSS e registries. As consultas enviam nome e versão de cada pacote: confirme que nomes de pacotes internos podem sair | Consulta que falha é veredito **indisponível**, nunca limpo; nome interno que não pode sair fica como lacuna registrada |
| Ferramentas da seção 2 instaladas, banco do `grype` atualizado | Use a API do OSV com `curl` e registre a fonte única |

---

## 1. Conceitos mínimos

- **Direta × transitiva**: dependência declarada no manifest × dependência puxada por outra. A
  profundidade vem do grafo (lockfile). Sem grafo, a direção é desconhecida: trate como direta
  (postura conservadora).
- **Manifest × lockfile**: o manifest declara faixas (`^1.2`, `>=2`); o lockfile fixa a versão
  resolvida. Vulnerabilidade se avalia sobre a versão **resolvida**, nunca sobre a faixa.
- **Package URL (purl)**: identidade canônica `pkg:<ecossistema>/<nome>@<versão>`. Advisory só casa
  com coordenada que tenha ecossistema, nome e versão. Componente sem purl fica no inventário mas
  **não é consultado**: registre como lacuna de cobertura.
- **Advisory × alias**: o mesmo problema aparece como GHSA, CVE, PYSEC etc. Deduplique por alias
  antes de contar.
- **Pacote de binário × pacote-fonte (distros)**: advisories de Debian/Ubuntu/Alpine são
  indexados pelo pacote-fonte e pela release. A "versão corrigida" é a do pacote-fonte e **não é
  comando de instalação**: precisa existir build binário correspondente da distro. Casar o pacote-fonte
  não prova que todo binário construído dele contém o código afetado (ex.: advisory do kernel-source
  associado a headers de desenvolvimento não prova que o container roda o kernel vulnerável).
- **Presente × usado × explorável**: ter o pacote na árvore não é usá-lo; usá-lo não é chamar a
  função vulnerável; chamar não é ser alcançável por entrada do atacante. Cada degrau reduz risco e
  aumenta o custo de provar.

---

## 2. Ferramentas essenciais

| Ferramenta | Uso |
|---|---|
| `osv-scanner` | Varredura de lockfiles/diretórios/imagens contra OSV.dev |
| `pip-audit` | Auditoria de ambiente ou requirements Python (PyPI/OSV) |
| `npm audit` | Auditoria de árvore npm; `npm audit signatures` verifica assinaturas e provenance |
| `trivy` | Varredura de fs, imagem de container, SBOM; vuln, secret, license |
| `syft` | Gera SBOM (CycloneDX/SPDX) de diretório ou imagem |
| `grype` | Casa um SBOM/diretório/imagem contra o banco de vulnerabilidades |
| `rg`, `git`, `jq` | Alcançabilidade por busca de imports, histórico e filtro de JSON |
| `curl` | APIs: OSV, EPSS (FIRST), feed KEV (CISA), registries |
| `gh` | Postura de repositório e verificação de attestations |

Instalação: `pip install pip-audit`; demais pelos releases oficiais de cada projeto
(osv-scanner, trivy, syft, grype) ou gerenciador do sistema. Atualize o banco do grype antes de
usar: `grype db update`.

**Estado de verificação (2026-11-26).** `conferido` (opções batem com `--help`, sem execução contra alvo) em Kali Rolling: `npm` 12.2.0, `pip` 26.2.2, `rg` 15.2.0, `git` 2.53.0, `curl` 8.22.0, `jq` 1.8.2, `tar` 1.35, `unzip` 6.00.
`não instalado` no sistema de conferência: `osv-scanner`, `pip-audit`, `trivy`, `syft`, `grype`, `gh`, `cargo`. `não verificado`: os comandos dessas
ferramentas e as respostas das APIs (OSV, KEV, EPSS, PyPI). Em outro sistema ou versão, confira `--help` antes de usar.

---

## 3. Metodologia

### 3.1 Inventário de dependências

**Objetivo**: lista completa e versionada do que o alvo realmente carrega.

1. Localize manifests e lockfiles (varra a árvore inteira; monorepos têm vários). A tabela de
   arquivos por ecossistema e o comando de busca estão em
   [arquivos-de-dependencia.md](arquivos-de-dependencia.md).
2. Procure também fora dos manifests (a dependência instalada em script não aparece no lockfile):
   `.gitmodules`, Helm (`Chart.yaml`, `Chart.lock`), Docker Compose, GitLab CI,
   `.pre-commit-config.yaml`, `Dockerfile*`/`Containerfile*`, `devcontainer.json`, `*.sh`, e
   `run:` dos workflows em `.github/workflows/`. Instalações inline: `pip`, `pipx`, `uv pip`,
   `apt(-get)`, `yum`, `dnf`, `apk`, `npm`, `npx`, `yarn`, `pnpm`, `cargo install`,
   `gem install`, `brew install`, `go install`.
   O comando de busca está em [arquivos-de-dependencia.md](arquivos-de-dependencia.md).
   `--hidden` é obrigatório nele: sem ele o `rg` pula `.github/` e `.devcontainer/`, e o gate abaixo
   passaria falsamente. Dependências em linhas comentadas (`# pkg==1.0`) não são dependências;
   se quiser listá-las, trate como informativo.
3. Imagens base: liste `FROM` (Dockerfile), `image:` (compose, k8s, GitLab CI). Elas trazem um
   inventário próprio (ver 3.2, imagem).
4. Gere um SBOM como evidência do inventário:
   ```bash
   syft scan dir:. -o cyclonedx-json=sbom.cdx.json -o spdx-json=sbom.spdx.json
   ```
   (`dir:` lê um diretório; `-o FORMATO=ARQUIVO` grava em arquivo; para versão SPDX use
   `-o spdx-json@2.3`.)
5. Declarações **executáveis** não são lidas com segurança: dependências dentro de `setup.py`
   exigem rodar o script. Não o execute em alvo não confiável; peça/derive metadado declarativo
   (`pyproject.toml`) ou lockfile.
6. Sem lockfile, resolva as transitivas no resolvedor nativo **numa cópia temporária** do projeto
   (por exemplo `pip install --dry-run --only-binary=:all: -r requirements.txt` ou
   `npm install --package-lock-only --ignore-scripts` na cópia). `--only-binary=:all:` impede que o
   pip rode `setup.py`/backend de build de sdist: dependência só-sdist **falha alto**, e isso
   cai na regra de confiança baixa abaixo. Se o resolvedor falhar (rede restrita, toolchain ausente), liste as transitivas como
   **confiança baixa** e deixe a decisão explícita; não finja confiança.

**Registrar**: arquivos encontrados, ecossistema, direta/transitiva (ou "desconhecida"), versão
resolvida, origem (manifest, inline, imagem), componentes sem purl (lacuna).

**Gate de saída**: toda fonte de dependência da lista acima foi procurada, e cada lacuna
(arquivo não parseável, `setup.py`, componente sem purl) está anotada. Sem isso, "zero
vulnerabilidades" não significa nada.

### 3.2 Consulta de vulnerabilidades

**Objetivo**: advisories conhecidos por coordenada (ecossistema, nome, versão resolvida).

Fonte primária é o OSV.dev. Os comandos por ferramenta (`osv-scanner`, `pip-audit`, `npm audit`,
`trivy`, `syft` + `grype`) e a consulta manual à API do OSV estão em
[comandos-consulta-advisories.md](comandos-consulta-advisories.md).

Em cada item do OSV: `affected[].ranges` dá as versões afetadas e a corrigida; `affected[]`
pode trazer `ecosystem_specific` com funções/símbolos afetados (usado no 3.3).

**Cuidados**:
- Use **duas fontes** quando a decisão importa (por exemplo osv-scanner e grype/trivy). Bancos
  divergem; a união dos achados é a base, a divergência é um ponto a investigar.
- **Cobertura de C/C++ é fraca**: OSV indexa bem projetos do OSS-Fuzz (curl, openssl, libpng, sqlite,
  ffmpeg...); bibliotecas de cauda longa podem não retornar nada mesmo com CVE upstream. Não
  conclua "limpo"; confira o repositório/changelog do upstream.
- **Casamento por CPE/NVD é ruidoso**: não use "nome parecido" no NVD como prova de vulnerabilidade.
- **Falha de consulta não é limpo**: timeout, cache frio offline, registro de advisory ausente =
  veredito **indisponível**. Registre quantos pacotes foram realmente checados × indisponíveis.
- Em imagens/distros: confirme a release (Debian 12 × 11, Ubuntu LTS × FIPS/Pro são fluxos
  distintos) e consulte pelo pacote-fonte. Release desconhecida = cobertura incompleta, e não
  motivo para consulta ampla entre releases.
- Identifique o que é achado de **versão** (pacote afetado) e o que é só **higiene** (ver 3.5).

**Registrar**: ID + aliases, pacote e versão instalada, faixa afetada, versão corrigida
(e se cruza major), fonte consultada, pacotes sem resultado.

**Gate de saída**: contagem checados/indisponíveis registrada; achados deduplicados por alias.

### 3.3 Alcançabilidade (antes de priorizar)

**Objetivo**: separar "presente" de "usado". Atenção: o resultado é **sinal de triagem, nunca
prova** de que a vulnerabilidade não dispara. Reflexão dinâmica, carga de plugins, geração de
código, despacho dinâmico, árvore de fontes incompleta ou entrada só de SBOM reduzem a confiança.
Sem o código-fonte (SBOM isolado) a alcançabilidade fica **não avaliada**, e deve ser dita assim.

Dois degraus:

**Degrau 1: módulo/pacote.** O código de produção importa/requer a dependência?
1. Descubra o nome de **importação** (difere do nome do pacote: `PyYAML` -> `yaml`,
   `beautifulsoup4` -> `bs4`). Com o pacote instalado: `pip show -f <pacote>` lista os arquivos (veja o
   diretório de topo). Sem instalar (caso comum, offline ou alvo não confiável): leia
   `top_level.txt` na pasta `*.dist-info` do wheel baixado (ver 3.5, inspeção sem pip).
2. Busque imports fora de testes:
   ```bash
   rg -n -e '^\s*(import|from)\s+yaml\b' --glob '!**/tests/**' --glob '!**/test_*' -t py
   rg -n -e "require\(['\"]lodash['\"]\)" -e "from ['\"]lodash" --glob '!**/test/**' --glob '!node_modules'
   ```
3. Se a dependência é transitiva, descubra **quem a puxa** e se esse pai é usado:
   `npm ls <pacote>`, `pip show <pacote>` (campo "Required-by"), `cargo tree -i <crate>`,
   `go mod why -m <módulo>`.

**Degrau 2: função.** Quando o advisory nomeia funções/símbolos afetados:
1. Leia a lista no registro OSV (`affected[].ecosystem_specific`, quando existir) ou no texto do
   advisory/commit de correção.
2. Procure chamadas a esses símbolos no código do projeto: `rg -n '\bnome_da_funcao\s*\('`.
3. Verifique se o ponto de chamada é código vivo (não morto, não só em teste) e se recebe dado
   controlado pelo atacante. Para trilha de dados completa, use a skill
   `exploitability-validation`; para mapear chamadas, `code-understanding`.

**Veredito de alcançabilidade** (rótulos para registrar):

| Veredito | Significado |
|---|---|
| `likely_called` | Evidência de chamada, a partir do código do projeto, de função/símbolo listado no advisory |
| `imported` | Pacote importado/requerido em código não-teste; chamada específica não provada |
| `not_function_reachable` | Pacote presente/importado, mas as funções afetadas listadas não aparecem nas chamadas do projeto |
| `not_reachable` | Nenhuma evidência de import/uso em produção |
| `called_in_dead_code` | Há chamada, mas o ponto parece código morto/inalcançável |
| `not_evaluated` | Sem base confiável (ecossistema, forma da entrada, só SBOM) |

Como ler: *Alcançável/provavelmente usado* (`likely_called`, `imported`) sobe na fila; *Presente, a
revisar* (`not_evaluated`, `called_in_dead_code`) exige olho humano; *Provavelmente inalcançável*
(`not_reachable`, `not_function_reachable`) desce, **sem sair do relatório**.

Limitações a lembrar: dado de função/símbolo no OSV é irregular. Python e Go são os mais bem
cobertos; npm, Maven e outros costumam ficar no veredito `imported`. Em Java/C#, despacho
virtual/interface que a análise estática não consegue estreitar cai em `not_function_reachable`;
trate-o com cuidado. Quando o pacote Python é marcado `not_reachable`, reconfirme o nome de
import pelos metadados do wheel (passo 1) antes de aceitar.

**Registrar**: veredito, arquivos/linhas que sustentam, e o que não pôde ser avaliado.

**Gate de saída**: todo achado tem veredito; nenhum `not_reachable` foi descartado sem checar
nome de importação, plugin/reflexão e o caso de dependência transitiva usada via o pai.

### 3.4 Priorização

**Ordem proposta pela skill (ordenação manual por sinais de KEV/EPSS/Exploit-DB/
Metasploit/SSVC, sem score calibrado).** Os grupos de
alcançabilidade do 3.3 vêm primeiro (Alcançável/provavelmente usado,
Presente a revisar, Provavelmente inalcançável). Dentro de cada grupo, ordene pelos sinais abaixo.
Um achado KEV em pacote `not_reachable` **não é descartado**: vira item "revisar" (reconfira
nome de importação, plugins, reflexão) e fica acima dos demais do seu grupo.

1. **CISA KEV**: está no catálogo de vulnerabilidades exploradas? Máxima prioridade, mesmo abaixo
   do corte de severidade.
2. **EPSS** (FIRST): probabilidade de exploração; aceita lista de CVEs separados por vírgula.
3. **Evidência de exploit público** (Exploit-DB, módulo Metasploit, PoC em GitHub) e decisão SSVC
   do CISA Vulnrichment (`active` / `poc` / `none`), quando você as consultar manualmente.
4. Contexto: dependência direta × transitiva, produção × dev/teste, exposta à rede ou a entrada
   não confiável (a alcançabilidade já definiu o grupo).
5. CVSS/severidade do advisory como desempate.

As consultas ao feed KEV e à API do EPSS estão em
[comandos-consulta-advisories.md](comandos-consulta-advisories.md).

Calibre a confiança: o topo da lista (KEV, EPSS alto, exploit público) é confiável; a ordem no
meio e no fim da lista é **consultiva**. Não finja precisão numérica.

**Gate de saída**: lista ordenada com a razão de cada posição (KEV/EPSS/exploit/alcance).

### 3.5 Sinais de supply chain

Mesmo sem CVE, a dependência pode ser o ataque. Verifique:

**Nome (typosquatting / slopsquatting / dependency confusion)**
- *Typosquat*: nome a 1-2 edições de um pacote popular (`reqeusts`, `colourama`). Compare
  cada dependência com a lista dos pacotes mais baixados do ecossistema.
- *Slopsquat*: nome com cara de plausível mas inventado, do tipo que um LLM alucina
  (`flask-jwt-helper-utils`). Pacote com poucas versões, publicação recente e sem repositório
  consistente.
- *Dependency confusion*: dependência **interna** cujo nome não está reservado no registry público.
  Verifique se o nome existe publicamente e se o gerenciador pode preferir o público.
- Consulte metadados de registry antes de aprovar:
  ```bash
  pip index versions <pacote>                       # versões publicadas (PyPI)
  curl -s https://pypi.org/pypi/<pacote>/json | jq '.info | {summary, home_page, project_urls}, (.urls|map(.filename))'
  npm view <pacote> time maintainers repository.url scripts
  ```
- Um suspeito de typosquat **só vira confirmado com decisão humana** (compare repositório,
  mantenedores, contagem de downloads, data de criação). Nome parecido sozinho é heurística.

**Hooks de instalação**
- npm: `scripts.preinstall`/`install`/`postinstall` (veja `npm view <pacote> scripts` e o
  `package.json` do tarball). Python: `setup.py` executa na instalação de sdist. Revise o conteúdo
  (rede, `curl | sh`, leitura de env/credenciais, ofuscação).
- **Inspecione sem executar nada do pacote.** Não use `pip download` de sdist nem `pip install`
  (ambos podem rodar o backend de build). Para PyPI, pegue a URL do arquivo no JSON e leia-o:
  ```bash
  curl -s https://pypi.org/pypi/<pacote>/<versão>/json | jq -r '.urls[] | [.packagetype,.url] | @tsv'
  curl -sO <url-do-arquivo>
  tar tzf <arquivo>.tar.gz    # sdist; para wheel: unzip -l <arquivo>.whl
  ```
  Para npm: `npm pack <pacote>@<versão>` baixa o tarball sem instalar nem rodar scripts; liste com
  `tar tzf` e leia `package.json` e os arquivos citados em `scripts`. Extraia em diretório novo e
  vazio e nunca execute o que extraiu.

**Sinais de abandono e de mudança**
- Poucos mantenedores (baixo *bus factor*), publicação muito recente, **troca de mantenedor** entre
  versões, anomalia de **tamanho do payload** (versão nova muito maior que a anterior), dependência
  que aponta para **commit órfão** (commit que não pertence a nenhum branch/tag do repositório),
  pacote *deprecated*/yanked/removido do registry, pacote "sentinela" (nome de pacote malicioso
  conhecido).
- Ao ver deprecação em npm: só aceite como inofensiva se for aviso conhecido e revisado por humano,
  com texto e data registrados; texto novo, remoção do registry ou advisory de malware voltam para
  revisão.

**Pin por hash e integridade**
- Dependências sem pin exato ou sem lockfile (faixas soltas, `latest`, `*`) = higiene ruim: o build
  de amanhã pode trazer outro código. Dependência declarada no escopo errado (dev em produção) também.
- Python: exija hashes. `pip install --require-hashes -r requirements.txt` falha se algum item não
  tiver pin exato e hash; `pip-audit -r requirements.txt --require-hashes --disable-pip` audita sem
  resolver nada novo. Para gerar o arquivo com hashes use `pip-compile --generate-hashes`
  (pip-tools).
- Node: o lockfile guarda `integrity`; instale com `npm ci` (respeita o lockfile) e verifique
  assinaturas/provenance com `npm audit signatures`.
- Binários baixados em CI/scripts (`curl`, release do GitHub): precisa de versão **e** SHA-256 e
  tamanho; confira com `sha256sum --check`. Fixe o tag e o hash dos assets juntos.

**GitHub Actions e CI**
- Ação de terceiros referenciada por **tag ou branch** (`uses: org/acao@v3`, `@main`) é mutável: um
  atacante que comprometa o repositório da ação move o tag. Pin por **SHA de commit completo**
  (40 hex), conferindo que o SHA é do repositório da ação e não de um fork.
  ```bash
  rg -n 'uses:\s*[^./][^@\s]+@' .github/workflows | rg -v '@[0-9a-f]{40}\b'
  ```
- Revise também as permissões do `GITHUB_TOKEN`, gatilhos como `pull_request_target`, e
  `run:` que interpolam entrada do usuário (`${{ github.event... }}`).
- Postura do repositório: assinatura de releases/artefatos (attestations), proteção de branch.
  `gh attestation verify <arquivo> --repo <dono/repo>` valida a assinatura de um artefato; só
  depois confira os hashes com `sha256sum --check`. Compare o digest da imagem/artefato com o
  que você pretende usar (relatório autêntico de uma versão antiga não descreve a atual).
  Attestation autentica o **workflow produtor**; não prova a origem do código upstream.

**Uma dependência isolada (veredito antes de instalar)**: os rótulos são
Clean / Review / Block, e consulta de advisory falha é veredito **indisponível**, nunca Clean
(saída de erro, sem inventar 0/1). Typosquat suspeito exige confirmação humana. O veredito cobre
**só aquele pacote**: as transitivas têm limite de cobertura. Os critérios da tabela abaixo são
**regra prática da skill**; consulte o advisory (3.2) na versão exata e rode os
sinais acima:

| Veredito | Critério (regra prática da skill) |
|---|---|
| Clean | Sem advisory na versão, sem sinais de supply chain |
| Review | Advisory não explorado, ou sinal heurístico (nome parecido, mantenedor novo, hook) a decidir por humano |
| Block | Advisory de malware, KEV na versão, hook malicioso confirmado, ou typosquat confirmado por humano |
| Indisponível | Consulta de advisory falhou: **não é Clean** |

### 3.6 Correção

**Objetivo**: menor mudança que fecha o achado, sem trocar um problema por outro.

1. Alvo: a **menor versão corrigida acima da instalada** que o advisory aponta (menor risco de
   quebra). Atualizar "tudo para o último" é um modo separado de endurecimento, não de correção de CVE.
2. **Mudança de major**: não aplique automaticamente. Revise as chamadas do projeto contra o
   changelog/breaking changes; documente o que quebra e onde. Se for CI sem revisão humana, trate
   major como alerta que falha o pipeline.
3. **Compare exposição entre versões** antes de mudar: rode a mesma consulta (3.2) para a versão
   atual e para cada candidata. Anote advisories **resolvidos**, **remanescentes** e **introduzidos**;
   escolha a menor candidata sem advisories conhecidos. Candidato que não é verificado fica "não
   verificado"; isso não equivale a disponível, compatível ou livre de outras falhas.
   Sem lockfile do candidato, consulte a coordenada por versão na API (3.2, `curl ... /v1/query`
   com `"version"` de cada candidata) ou gere o lockfile numa cópia temporária (3.1 passo 6).
   ```bash
   osv-scanner scan -L lock-atual.json
   osv-scanner scan -L lock-candidato.json
   ```
4. Ferramentas que propõem a mudança (revise o diff):
   ```bash
   pip-audit -r requirements.txt --fix --dry-run     # audita e mostra, sem alterar
   npm audit fix --dry-run --json                    # plano; sem --dry-run aplica
   ```
   `npm audit fix --force` aceita mudança fora da faixa declarada, inclusive major: evite sem revisão.
5. Manifests que não dá para reescrever com segurança (propriedades do Maven, especificadores npm
   calculados) são **ignorados e registrados**, e não alterados na marra.
6. **Não edite manifests de fixtures/testes**: pins antigos ali são afirmações de teste. Exclua
   `tests/`, `fixtures/`, `testdata/` do conjunto de escrita (a varredura continua reportando).
7. Distros/imagens: a correção é reconstruir a imagem com o pacote da distro já corrigido; a versão
   do pacote-fonte do advisory não é um comando de instalação.
8. Binários baixados: atualize tag + hashes + tamanhos **juntos**, e só depois de rodar o veredito
   do 3.5 sobre a nova versão. "Clean" não significa binário sem vulnerabilidades.

**Gate de saída**: cada correção tem versão-alvo, o que ela resolve, o que muda de major e o que
ficou não verificado.

### 3.7 Verificação da correção

1. Reconstrua/reinstale a partir do lockfile novo e **gere um SBOM novo** (3.1) e **rode a
   consulta de novo** (3.2) sobre o resultado, nunca sobre o plano.
2. Compare antes × depois, por identidade de pacote:
   - **Resolvido** só quando o pacote continua listado, com cobertura de consulta positiva, e o
     advisory sumiu. Pacote que **não aparece mais** não prova remoção do arquivo; advisory ausente
     por consulta indisponível é "não observado", não "resolvido".
   - **Arquivos de supressão/ignore enviados pelo alvo não são aplicados por padrão**
     (`.osv-scanner.toml`, `.trivyignore`, regras de ignore do grype, listas de `--ignore-vuln`,
     overlays). Em alvo não confiável eles podem esconder achados: liste-os como achados e aplique
     só por decisão do operador. Mesma regra para arquivo de política de licença do repositório.
   - **Suprimir não é resolver**: achado suprimido/ignorado (`--ignore-vuln`, overlay) continua
     existindo. Aceitar supressão pede justificativa de segurança registrada; casar a supressão
     não valida a justificativa.
   - Achado novo pode vir de atualização do feed, sem relação com a sua mudança.
   - Versão igual ou acima do alvo cumpre o mínimo; **compatibilidade não está provada**: rode testes.
3. Em CI, o corte (gate) sobre o resultado persistido: falhar a partir de uma severidade
   (`npm audit --audit-level=high`, `trivy ... --exit-code 1`, `grype ... --fail-on high`), em
   achado KEV, e falhar também quando a cobertura estiver incompleta, senão "0 achados" esconde
   pacotes não checados. Para PRs, escaneie a base e o merge, compare, e reprove só **achados novos**
   acima do corte (item resolvido não penaliza o PR).

---

## 4. Fluxo resumido

```
manifests + lockfiles + inline installs + imagens + CI
        |  (gate: todas as fontes + lacunas anotadas)
        v
inventário / SBOM (syft, purl, direta x transitiva)
        v
consulta OSV (+ segunda fonte)  -- falha de consulta = indisponível
        |  (gate: checados x indisponíveis; dedup por alias)
        v
alcançabilidade: módulo -> função  (sinal de triagem, não prova)
        v
priorização: KEV > EPSS > exploit público > alcance > severidade
        v
sinais de supply chain: nome, hooks, mantenedor, pin/hash, Actions por SHA
        v
correção mínima (major = revisão) -> comparar versões
        v
rebuild + novo SBOM + nova consulta -> resolvido x remanescente x novo
```

---

## 5. Armadilhas e erros comuns

- **"Zero vulnerabilidades" com cobertura parcial.** Sempre reporte checados × indisponíveis; sem
  isso o resultado limpo não vale.
- **Tratar `not_reachable` como "seguro".** É sinal de triagem; reflexão, plugins, código gerado,
  árvore incompleta e SBOM isolado derrubam a confiança.
- **Auditar a faixa do manifest.** Audite a versão resolvida no lockfile.
- **Executar `setup.py` ou resolvedores que rodam build backend em alvo não confiável.** Resolva
  só por metadado, em cópia temporária.
- **Confundir versão corrigida de distro com comando de instalação**, e achar que casar o
  pacote-fonte prova que o binário afetado roda.
- **Casar CVE por CPE/nome parecido.** Ruído estrutural; use advisories por coordenada.
- **C/C++ "sem achados".** A cobertura do OSV para cauda longa é fraca; confira o upstream.
- **Aprovar typosquat só por nome parecido** (ou rejeitar só por isso): decisão humana com
  metadados de repositório e mantenedor.
- **Pin de Action por tag/branch.** Mutável; pin por SHA completo do repositório da ação (não de fork).
- **`npm audit fix --force`/atualizar tudo.** Cruza major sem revisão; prefira a menor versão corrigida.
- **Chamar "resolvido" o que foi suprimido ou o que sumiu da lista.** Exija pacote ainda listado,
  cobertura positiva e advisory ausente.
- **Considerar um relatório/attestation antigo como descrição do artefato atual.** Compare digests.
- **Fazer merge de resultados de runs de formatos de coordenada diferentes** (ex.: Maven
  `group/artifact` × `group:artifact`): reescaneie em vez de mesclar.
- **Pin de binário só por versão.** Sem hash + tamanho, o tag pode ser trocado.

---

## Critério de saída

- Inventário e SBOM gravados, com cada lacuna anotada (gate da 3.1).
- Contagem de pacotes checados × indisponíveis registrada e achados deduplicados por alias (gate da 3.2).
- Todo achado tem veredito de alcançabilidade com arquivo e linha, ou `not_evaluated` com o motivo (3.3).
- Lista ordenada com a razão de cada posição (3.4) e veredito Clean / Review / Block / Indisponível
  para cada sinal de supply chain examinado (3.5).
- Se a correção está no escopo: versão-alvo por achado (gate da 3.6) e reconsulta sobre o resultado
  reconstruído, com resolvido × remanescente × novo (3.7). Se não está, a proposta diz isso.

---

## Próxima skill

- Um achado merece o patch lido ou a versão vulnerável reproduzida: `cve-patch-analysis`.
- Achado `likely_called` ou `imported` a provar com trilha de dados: `exploitability-validation`;
  para mapear as chamadas antes, `code-understanding`.
- Sinal de comprometimento no repositório upstream (mantenedor trocado, commit órfão, release
  divergente): `oss-forensics`.
- Pacote com hook malicioso confirmado, a analisar como amostra: `malware-analysis`.
- Achados e correções verificados, prontos para o relatório: `report-retest`.

---

## Recursos

- [arquivos-de-dependencia.md](arquivos-de-dependencia.md) — abra nos passos 1 e 2 da 3.1, para a
  lista de manifests e lockfiles por ecossistema e os comandos que acham arquivos e instalações inline.
- [comandos-consulta-advisories.md](comandos-consulta-advisories.md) — abra na 3.2 (e ao reconsultar
  na 3.6 e 3.7) para o comando exato de cada scanner ou da API do OSV, e na 3.4 para KEV e EPSS.

---

## 6. Referências

- OSV: https://google.github.io/osv.dev/ (API `POST /v1/query`, `POST /v1/querybatch`, `GET /v1/vulns/{id}`).
- osv-scanner: https://google.github.io/osv-scanner/usage/
- pip-audit: https://github.com/pypa/pip-audit
- npm audit: https://docs.npmjs.com/cli/v10/commands/npm-audit
- Trivy: https://trivy.dev/latest/docs/references/configuration/cli/trivy_filesystem/
- Syft: https://oss.anchore.com/docs/reference/syft/cli/ ; Grype: https://oss.anchore.com/docs/reference/grype/cli/
- CISA KEV: https://www.cisa.gov/known-exploited-vulnerabilities-catalog ; EPSS: https://www.first.org/epss/
- GitHub Actions hardening: https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
- Skills relacionadas: `exploitability-validation`, `code-understanding`, `cve-patch-analysis`.
