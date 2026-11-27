---
name: progression
description: >
  Destrave CTF ou pentest autorizado quando não há próximo passo: reenumere com contexto
  novo, credenciais, portas internas, loot e hipóteses. Roteie para privesc, pivoting,
  web ou post-exploitation conforme evidência.
---

# Progression Skill

Guia de decisão para quando o progresso para. "Travado" quase nunca significa que não há vetor —
significa que o vetor não foi enumerado ainda, ou que uma informação já coletada não foi usada.
Esta skill é um roteiro de **o que reexaminar e em que ordem**, e aponta para a skill específica
que executa cada passo.

A regra central: **antes de concluir que não há saída, prove que reenumerou com o contexto novo
que você não tinha no começo** (um usuário, uma senha, um diretório, um host interno, uma versão).

---

## Quando usar e quando não usar

**Use** quando um CTF ou pentest autorizado já tem enumeração ou acesso inicial e não há próximo passo claro: o operador "travou" com credenciais, portas internas, loot ou hipóteses que ainda não foram reexaminados.

| Não use quando | Vai para |
|---|---|
| O engajamento está começando, sem escopo, rede ou mapa inicial | `engagement-recon` |
| O vetor já está identificado e falta executá-lo | A skill do vetor (`privesc-linux`, `privesc-windows`, `pivoting-tunneling`, `web-exploitation`…) |
| Há pergunta definida sobre um acesso confirmado: impacto, credenciais ou movimento lateral | `post-exploitation` |
| As evidências estão prontas e falta relatar | `report-retest` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Escopo e limites de `docs/engagement-contract.md` (ativos, tentativas de autenticação, condições de parada) | Pare: volte a `engagement-recon` |
| O que já existe: enumeração feita, acessos, credenciais, arquivos e versões coletados | Sem nenhuma enumeração, não é travamento: `engagement-recon` |
| Inventário vivo (seção 7) | Monte-o com o que já foi coletado antes de entrar na árvore da seção 3 |
| Acesso ao Kali e, se houver, ao foothold | Peça ao operador; sem acesso, só a revisão do inventário é possível |

---

## 1. Conceitos mínimos

- **Contexto muda a enumeração.** O scan inicial foi feito sem credenciais, sem shell, sem saber a
  versão exata. Cada coisa que você obtém (um login, um arquivo, uma porta interna) reabre toda a
  enumeração com um ângulo que antes não existia. Travar é, quase sempre, não ter reenumerado.
- **Nada se joga fora.** Toda credencial, hash, nome de usuário, caminho, versão e string de
  configuração vira insumo para o próximo passo. Mantenha um inventário vivo (seção 7).
- **Largura antes de profundidade.** Quando travar, não aprofunde o mesmo buraco: varra em largura
  as classes de vetor que ainda não tocou (seção 3). O custo de uma passada larga é baixo; o custo
  de insistir num beco é alto.
- **Um foothold não é o objetivo.** Shell de usuário sem privilégio, um arquivo lido, um redirect —
  cada um é um degrau. A pergunta certa não é "cheguei?", é "o que isto me deixa enumerar agora?".

---

## 2. Ferramentas essenciais

| Ferramenta | Uso no desbloqueio |
|---|---|
| `nmap -p- -sV` / `-sC`, depois `nmap --script` por serviço | Reenumerar **todas** as portas (a passada rápida inicial some com serviços altos) |
| `ffuf`, `feroxbuster`, `gobuster` | Fuzzing de diretórios/vhosts/parâmetros com wordlist adequada ao contexto |
| `nmap`/`ss`/`netstat`, `ss -tlnp` | Portas internas visíveis só de dentro do host (gatilho de pivot) |
| `linpeas.sh`, `winPEASx64.exe` | Enumeração automatizada pós-foothold (privesc + loot) |
| `crackmapexec`/`netexec`, `hydra` | Reúso de credencial contra outros serviços/hosts |
| Base local de writeups ou notas, se houver (`docs/environment.md`) | Consultar técnicas já documentadas para a tech/serviço achado |
| `curl -s`, `wfuzz` | Reexaminar respostas HTTP (headers, códigos, tamanhos divergentes) |

Wordlists: prefira as de contexto (`seclists`) à força bruta cega. `rockyou.txt` inteiro sem filtro
raramente é o passo certo — brute force é último recurso e segue os limites de `docs/engagement-contract.md`.

> **Estado de verificação (2026-11-26).** `conferido` (opções batem com `--help`, sem execução contra alvo) em Kali Rolling: `nmap` 7.991 (`-p`, `-sV`, `-sC`, `--script`, `--top-ports`), `ffuf` 2.3.0, `feroxbuster` 2.13.1, `gobuster` 3.8.2, `ss` (iproute2 7.3.0; `-tlnp`), `netstat` (net-tools 2.10), `netexec` 1.5.1, `hydra` 9.7, `curl` 8.22.0, `wfuzz` 3.1.0, `linpeas.sh` e `winPEASx64.exe` (pacote `peass` 20261019, em `/usr/share/peass/`), `seclists` 2025.3 e `rockyou.txt.gz` em `/usr/share/wordlists/`. `não instalado` no sistema de conferência: `crackmapexec` (o sucessor `netexec`/`nxc` está). `não verificado`: o formato da lista de extensões do `ffuf -e` e qualquer resultado contra alvo. Em outro sistema ou versão, confira `--help` antes de usar.

---

## 3. Árvore de decisão — quando travar, nesta ordem

Percorra os ramos de cima para baixo. Pare assim que um ramo render algo novo e volte a trabalhar;
só desça ao próximo ramo quando o anterior não produzir nada.

### 3.1 Reenumeração com o contexto atual
- Rodou `nmap -p-`? A passada inicial rápida (`--top-ports`) esconde serviços em portas altas.
- Reescaneou **com credenciais** os serviços que aceitam auth (SMB, SNMP, HTTP, DB, WinRM)?
- Rodou fuzzing de diretório com extensão certa (`-x php,txt,bak,old` no `gobuster`/`feroxbuster`; no `ffuf` a opção é `-e`) e procurou `.bak`, `.git`,
  `backup`, `~` (swap/editor)?
- Enumerou **vhosts** (`Host:` header) e subdomínios? Um vhost novo é uma aplicação nova.
- Releu as respostas: um `403`, um `302`, um tamanho de resposta divergente é um vetor escondido.

### 3.2 Reúso do que você já tem
- Para cada credencial/senha/hash, quais serviços e contas **dentro do escopo** têm
  indício de aceitá-la? Teste primeiro a combinação mais provável, respeitando o
  limite de tentativas e a janela do engajamento; pare ao confirmar ou ao atingir
  a condição de parada. Ver `post-exploitation` e `docs/engagement-contract.md`.
- Nomes de usuário coletados viraram lista para auth em SSH/SMB/web/DB?
- Chaves SSH, tokens, cookies e strings de conexão achados foram usados onde aceitam?

### 3.3 Superfície interna (gatilho de pivot)
- No host com shell, há portas em `127.0.0.1` que não aparecem de fora (`ss -tlnp`)? Serviço interno
  = nova superfície. → `pivoting-tunneling`.
- Há outras interfaces de rede / sub-redes alcançáveis a partir do host? → pivoting.
- Há containers, DBs locais, filas, caches (redis, memcached) escutando só local?

### 3.4 Loot deixado para trás
- Histórico de shell (`~/.bash_history`, `.zsh_history`, PowerShell `ConsoleHost_history.txt`).
- Arquivos de config com segredo (`.env`, `config.php`, `web.config`, `wp-config.php`, `.git/config`).
- Home de usuários, `/var/www`, `/opt`, `/tmp`, shares SMB, `C:\Users\*`, Desktop/Documents.
- Tarefas agendadas, serviços e scripts (cron, systemd, Scheduled Tasks) — caminho de privesc e de
  credencial. → `privesc-linux` / `privesc-windows`.

### 3.5 Troca de classe de vetor
Se um buraco não cede, mude de classe em vez de insistir:
- Web parado → tente a camada de autenticação (JWT: `jwt-pentest`), injeção
  (`web-exploitation`), ou upload/LFI.
- Binário/serviço parado → análise estática (`code-understanding`,
  `static-analysis-triage`) ou fuzzing (`fuzzing`).
- Versão conhecida → procurar CVE pública da versão exata (`cve-watch`).

### 3.6 Consultar precedente
- Consulte a base local de writeups com o nome da tech, da versão e do comportamento observado. Máquinas e
  challenges repetem padrões; alguém já pode ter documentado o truque.

---

## 4. Loop de reenumeração (o hábito que destrava)

A cada novo artefato obtido, rode este loop antes de declarar "travado":

```
novo artefato (cred / arquivo / porta / versão / usuário)
        │
        ▼
1. Onde mais este artefato é aceito?  (reúso — 3.2)
2. O que ele me deixa enumerar que antes era negado?  (reenumerar com auth — 3.1)
3. Ele revela superfície interna nova?  (pivot — 3.3)
4. Ele aponta para loot/credencial adicional?  (3.4)
        │
        ▼
atualizar inventário (seção 7) → repetir
```

Só quando os quatro ramos saírem vazios para **todos** os artefatos conhecidos é que a conclusão
"não há vetor com o contexto atual" fica honesta.

---

## 5. Sinais de que você está insistindo no beco errado

- Repetiu o mesmo exploit/payload com variações mínimas mais de 3–4 vezes sem mudança de resposta.
- Está forçando brute force onde não há indício de que a resposta esteja atrás de credencial.
- Aprofundou um único serviço por muito tempo sem ter varrido em largura os outros (seção 3).
- Ignorou um `403`/`401`/`302`/porta filtrada porque "não dava" — isso é vetor, não parede.

Quando reconhecer o sinal: pare, volte ao topo da árvore (3.1) e desça com disciplina.

---

## 6. Critério de saída

A skill termina quando um destes vereditos está registrado, com o inventário (seção 7) atualizado:

- **Progresso real**: um artefato novo entrou no inventário e abriu pelo menos um dos quatro ramos
  do loop (seção 4). Documente qual.
- **Beco**: um ramo específico (um serviço, um exploit) foi descartado com evidência — não "não
  consegui", e sim "testei X, Y, Z e a resposta foi sempre a mesma por este motivo".
- **Travamento legítimo** (raro): todos os artefatos conhecidos passaram pelo loop sem abrir ramo, a
  árvore da seção 3 foi percorrida inteira, e a base local de writeups não trouxe precedente. Só aqui vale
  escalar para o usuário — e com o inventário em mãos, não de mãos vazias.

---

## 7. Inventário vivo (modelo)

Mantenha isto atualizado durante o engajamento; é o que impede o travamento.

```
# Inventário — <alvo>
## Hosts / interfaces
<ip>  <hostname/vhost>  <interface/sub-rede>  <como alcançado>
## Portas / serviços (externo e interno)
<host:porta>  <serviço versão>  <auth?>  <enumerado com cred? s/n>
## Credenciais / segredos
<usuário>:<senha/hash>  <origem>  <onde já testei>  <onde falta testar>
## Arquivos / loot
<caminho>  <o que contém>  <já explorado? s/n>
## Becos (descartados com evidência)
<vetor>  <por que não cede>
## Próximos passos abertos
<ramo da árvore ainda não percorrido>
```

---

## 8. Fluxo resumido

1. Travou? Não conclua nada ainda.
2. Topo da árvore (3.1): reenumerar com o contexto que você não tinha antes.
3. Reusar tudo que já tem (3.2); abrir superfície interna (3.3); varrer loot (3.4).
4. Nada cedeu? Trocar de classe de vetor (3.5) e consultar precedente (3.6).
5. A cada artefato novo, rodar o loop da seção 4 e atualizar o inventário (seção 7).
6. Só declare travamento legítimo pelos critérios da seção 6.

---

## 9. Armadilhas e erros comuns

- **Enumerar uma vez e nunca mais.** A enumeração inicial é a mais fraca que você vai fazer: sem
  credencial, sem contexto. Reenumere a cada degrau.
- **Guardar credencial sem avaliar reúso.** Priorize combinações plausíveis e
  autorizadas; registre onde foi testada e por que parou.
- **Confundir parede com vetor.** `403`/porta filtrada/redirect é informação, não fim de linha.
- **Aprofundar em vez de alargar.** Travou = varra largura primeiro; o beco atual pode não ser o
  caminho.
- **Declarar "travado" sem inventário.** Sem o registro da seção 7 não dá para provar que a árvore
  foi percorrida — e quase sempre não foi.

---

## 10. Próxima skill

- Vetor de elevação local (cron, serviço, SUID, token): `privesc-linux` ou `privesc-windows`.
- Porta em loopback ou sub-rede interna: `pivoting-tunneling`.
- Credencial com reúso plausível em escopo, ou acesso confirmado a outro host: `post-exploitation`;
  em domínio Windows (Kerberos, spraying, ACL): `active-directory`.
- Vetor web: `web-exploitation`, `jwt-pentest` ou `web-api-authorization`.
- Versão exata conhecida: `cve-watch`. Código ou binário: `code-understanding`,
  `static-analysis-triage` ou `fuzzing`.
- Travamento legítimo: escale ao operador com o inventário. Objetivo atingido: `report-retest`.

---

## 11. Referências

- [HackTricks — Pentesting Methodology](https://book.hacktricks.xyz/generic-methodologies-and-resources/pentesting-methodology)
- [PTES — Technical Guidelines](http://www.pentest-standard.org/index.php/PTES_Technical_Guidelines)
- [SecLists — wordlists de contexto](https://github.com/danielmiessler/SecLists)
- [GTFOBins](https://gtfobins.github.io/) e [LOLBAS](https://lolbas-project.github.io/) — reúso de binários legítimos
- Base local de writeups, quando `docs/environment.md` indicar uma — precedentes documentados (ramo 3.6).
