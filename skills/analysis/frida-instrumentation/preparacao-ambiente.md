# Preparação do ambiente, com reversão, e falhas de execução

Serve ao passo 3 do [SKILL.md](SKILL.md) e ao diagnóstico de sessão que falha. A exigência do item de
contrato, do registro no `log.md` e da reversão antes de sair fica no `SKILL.md`. Estado: comandos `não
verificado` por execução.

Cada alteração abaixo vem com o comando que a desfaz. Anote no `log.md` o valor anterior no momento em
que alterar.

## Linux: `ptrace_scope`

| Valor | Significado | O que funciona |
|---|---|---|
| 0 | Qualquer processo do mesmo usuário | Spawn e attach |
| 1 (padrão comum) | Só descendentes, ou quem o alvo autorizar | Spawn; attach só como root |
| 2 | Só administrador | Spawn e attach só como root |
| 3 | ptrace desligado até o próximo boot | Nada: o valor não pode ser baixado; use outra VM de laboratório |

Prefira o que não altera o host: spawn, ou attach como root dentro da VM de laboratório. Se for preciso
baixar o valor, altere e anexe no mesmo subshell, com a restauração armada:

```bash
(
  original=$(cat /proc/sys/kernel/yama/ptrace_scope)
  [ "$original" = 3 ] && { echo "ptrace_scope=3: não dá para baixar"; exit 1; }
  trap 'sudo sysctl -w kernel.yama.ptrace_scope="$original"' EXIT     # restauração
  sudo sysctl -w kernel.yama.ptrace_scope=0
  frida -p <PID> -l hook.js
)
cat /proc/sys/kernel/yama/ptrace_scope      # confirme que voltou ao valor original
```

## macOS

- Processos do mesmo usuário sem hardened runtime: attach funciona sem mexer em nada.
- Binário com hardened runtime e sem o entitlement `get-task-allow` (a maioria dos apps distribuídos)
  recusa attach: use build de debug, ou uma cópia reassinada com `get-task-allow`. Entitlements atuais:
  `codesign -d --entitlements - <binário>`.
- Processos do sistema: bloqueados mesmo para root enquanto o SIP estiver ativo. Desligar o SIP reduz a
  segurança da máquina inteira: só em VM de pesquisa dedicada. Antes: `csrutil status` (anote). Desligar e
  religar se fazem no modo de recuperação: `csrutil disable --without debug` e, ao terminar,
  `csrutil enable`.
- A arquitetura do `frida-server` e do cliente precisa casar com a do alvo.

## frida-server em alvo remoto ou device

O `frida-server` é arquivo e processo criados no alvo: entram no `log.md` e saem no fim.

```bash
# no alvo: escutar só em localhost
./frida-server -l 127.0.0.1:27042 &
# no host: túnel e uso
ssh -L 27042:127.0.0.1:27042 <usuário>@<host-do-escopo>
frida-ps -H 127.0.0.1
# remoção, no alvo
pkill frida-server; rm ./frida-server
```

Android por USB:

```bash
adb push frida-server /data/local/tmp/ && adb shell chmod 755 /data/local/tmp/frida-server
adb shell su -c '/data/local/tmp/frida-server &'           # device de teste com root
# remoção
adb shell su -c 'pkill frida-server'; adb shell rm /data/local/tmp/frida-server
```

Escutar em `0.0.0.0` expõe a todos na rede um serviço que executa código no alvo; só em rede de
laboratório isolada. Versões recentes do `frida-server` têm opções de token e de certificado: confira em
`frida-server --help` e use se existirem; sem elas, o canal não tem autenticação.

SELinux matando o `frida-server` no Android: prefira rodar a partir de `/data/local/tmp` como root. Se
for preciso o modo permissivo, é alteração do device:

```bash
adb shell su -c getenforce          # anote (Enforcing)
adb shell su -c 'setenforce 0'
# ... sessão ...
adb shell su -c 'setenforce 1'      # restauração; confirme com getenforce
```

## Falhas de execução

| Sintoma | Causa provável e saída |
|---|---|
| `ptrace denied` / "Unable to access process" (Linux) | `ptrace_scope` 1 ou mais e attach sem privilégio: use spawn, anexe como root na VM, ou o subshell acima |
| Erro de `task_for_pid` (macOS) | Processo do sistema ou hardened runtime: build de debug ou cópia reassinada |
| `unable to connect to remote frida-server` | Servidor parado, ou escutando só em localhost sem túnel: confira o processo e abra o túnel SSH |
| `failed to enumerate processes: timeout` | Filtro entre host e alvo, ou versões diferentes de cliente e servidor |
| Saída vazia | Nada hookado disparou na janela: confira o registro de não resolvidos e aumente o tempo |
| `ProcessNotRespondingError` ou fim de fluxo prematuro na injeção | Sandbox ou contêiner do host bloqueando ptrace: rode na VM de laboratório |
| `frida-server` morre ao iniciar (Android) | SELinux ou arquitetura errada: confira `adb shell getprop ro.product.cpu.abi` |
| `Java is not defined` / `ObjC is not defined` | Bridge ausente na via de carga usada: carregue pelo REPL do `frida-tools`, ou empacote o agente com a bridge |
