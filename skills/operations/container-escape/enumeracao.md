# Enumeração: contêiner, capacidades, montagens, sockets, dispositivos, namespaces e kernel

Abra nos passos 2 e 3 do fluxo. Tudo aqui é leitura de `/proc` e do sistema de arquivos do contêiner: nenhum comando cria, monta ou escreve. Gates, limites e vereditos estão em "Regras e limites" do `SKILL.md`; cada condição achada nasce `suspeita` (regra 2). Fontes das afirmações: "Referências" do `SKILL.md`.

**Estado de verificação (2026-11-30).** **Executado**, só sobre cópias locais descartáveis escritas por mim (um `status`, um `mountinfo` e um `cgroup` de fixture), sem runtime: (a) `grep -E '^(CapEff|CapBnd|Seccomp|NoNewPrivs):'` devolveu as quatro linhas; (b) `capsh --decode=` sobre o valor `0x00000000a80425fb` devolveu uma lista de 14 capacidades sem `cap_sys_admin`, e sobre `0x000001ffffffffff` devolveu a lista completa, com `cap_sys_admin`; (c) os dois filtros `awk` da seção 3 devolveram, na fixture, as colunas e as linhas esperadas; (d) o `grep` do cgroup da seção 1 casou `docker-` na fixture. **Conferido** o `--help` do `capsh` (opção `--decode`). `Não verificado`: o comportamento dentro de um contêiner real, os nomes de socket de cada runtime, a saída de `find`, `readlink` e `uname`. A fixture mostra o que as linhas devolveram, não como um runtime preenche esses arquivos.

## 1. É contêiner? (passo 2)

```bash
ls -la /.dockerenv 2>/dev/null
cat /proc/1/cgroup /proc/self/cgroup
```

Procure `docker`, `containerd`, `crio`, `libpod` ou `kubepods` no caminho do cgroup. Um sinal só é indício; confirme com o outro. Sem nenhum, descarte a fuga e passe a `privesc-linux`.

```bash
grep -E 'docker|kubepods|containerd|crio|libpod' /proc/1/cgroup
```

## 2. Capacidades e seccomp

```bash
grep -E '^(CapEff|CapBnd|Seccomp|NoNewPrivs):' /proc/self/status
# decodifique o valor de CapEff (hexadecimal); capsh pode não existir no contêiner
capsh --decode=VALOR_CAPEFF
```

`CapEff` é o conjunto efetivo e `CapBnd` o limite; `Seccomp: 2` é filtro ligado e `0` é desligado (página de status do processo). Sem `capsh`, decodifique o bit à mão pela lista de capacidades da página capabilities(7), em outra máquina. Lista completa com `cap_sys_admin`, seccomp `0` e discos em `/dev` é a combinação que a documentação do Docker descreve para o modo privilegiado; `cap_sys_admin` ausente do efetivo descarta o ramo do dispositivo (`SKILL.md`, vereditos).

## 3. Montagens e sockets de runtime

```bash
# ponto de montagem, raiz dentro do sistema de arquivos de origem, tipo e origem
awk '{for(i=7;i<=NF;i++) if($i=="-"){print $5, $4, $(i+1), $(i+2); break}}' /proc/self/mountinfo
# só as montagens cuja origem é dispositivo de bloco (candidatas a volume ou bind do nó)
awk '{for(i=7;i<=NF;i++) if($i=="-"){ if($(i+2) ~ /^\/dev\//) print $5, $(i+1), $(i+2); break}}' /proc/self/mountinfo
# sockets de runtime nos diretórios usuais, sem descer além de dois níveis
find /run /var/run -maxdepth 2 -type s 2>/dev/null
```

O filtro pula os campos opcionais (o separador é o `-`), por isso não usa posição fixa depois do quinto campo. Na fixture, a raiz do contêiner apareceu como `overlay` e as montagens de `/host` e `/data` como `ext4 /dev/sda1`. Procure nos sockets os nomes `docker.sock`, `containerd.sock`, `crio.sock` e `podman.sock`, e qualquer socket montado de fora; os caminhos de cada runtime estão `não verificado`. Um socket que existe mas dá `Permission denied` ao usuário atual é controle presente.

## 4. Dispositivos

```bash
ls /dev | head -50
cat /proc/partitions
```

Disco de bloco visível em `/dev` só importa com `cap_sys_admin` efetiva (seção 2). Se houver discos, anote os nomes; não monte nada aqui.

## 5. Namespaces e PID 1

```bash
cat /proc/1/comm
ls /proc | grep -cE '^[0-9]+$'
readlink /proc/1/ns/mnt /proc/self/ns/mnt /proc/1/ns/pid /proc/self/ns/pid
```

Dois processos estão no mesmo namespace quando o identificador do link é o mesmo (namespaces(7)); como o PID 1 visto de dentro de um contêiner sem namespace de PID do host já é o do próprio contêiner, a igualdade sozinha não prova nada. Indício de PID do host: `comm` do PID 1 é o init do nó (`systemd`, por exemplo) e a contagem de processos é a do nó, com o agente do orquestrador entre eles. É `suspeita` até a seção 3 de [tecnicas-por-condicao.md](tecnicas-por-condicao.md).

## 6. cgroup e kernel

```bash
# tipo cgroup (v1, com controladores) ou cgroup2, e se a montagem é rw ou ro
grep -E ' - cgroup2? ' /proc/self/mountinfo
uname -r
```

`uname -r` é só a versão; o veredito de CVE de kernel não nasce daqui (regra 7).

## 7. Registro

Uma linha por condição achada no `log.md`: condição, fonte (arquivo e linha lida), estado `suspeita`, ramo candidato. O que a enumeração descarta (sem socket, sem capacidade, sem montagem de bloco) entra como `descartada` com a saída.
