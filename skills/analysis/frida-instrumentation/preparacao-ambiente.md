# Preparação do ambiente e falhas de execução

Serve à seção 3 do [SKILL.md](SKILL.md) (preparar Linux, macOS e `frida-server` remoto antes do attach/spawn) e à tabela de falhas da seção 8. As regras de restauração do `ptrace_scope`, de isolamento e do canal não autenticado também estão no `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado (2026-11-26): comandos **não verificado** (Frida `não instalado` no sistema de conferência; macOS e Android fora dele).

## Linux: `ptrace_scope`

`kernel.yama.ptrace_scope` decide quem pode fazer ptrace em quem:

| Valor | Significado |
|---|---|
| 0 | clássico: qualquer processo do mesmo UID |
| 1 | padrão na maioria das distros: só filhos/alvos explícitos |
| 2 | só admin |
| 3 | ptrace desabilitado |

Se o attach a um processo seu exigir baixar a restrição, faça a mudança e o
attach no mesmo subshell. O `trap` restaura o valor original também quando o
Frida termina com erro ou você interrompe a sessão:

```bash
(
  original_scope=$(cat /proc/sys/kernel/yama/ptrace_scope)
  trap 'sudo sysctl -w kernel.yama.ptrace_scope="$original_scope"' EXIT
  sudo sysctl -w kernel.yama.ptrace_scope=0
  frida -p <PID> -l hook.js
)
```

Se `original_scope` era `2`, a restauração deve escrever `2`, não `1`.
Registre o valor anterior e o posterior na evidência da sessão.

Spawn de binário executável por você não exige isso.

## macOS

- Processos do mesmo UID: `task_for_pid` funciona sem mexer em SIP.
- Processos de sistema/Apple-signed: bloqueados mesmo como root; é preciso desabilitar SIP parcialmente
  (`csrutil disable --without debug`), o que reduz muito a segurança: use VM de pesquisa dedicada.
- Binários com hardened runtime e `get-task-allow=false` (maioria dos apps da App Store) rejeitam attach:
  use build de debug ou reassine com entitlements `get-task-allow=true`. Ver entitlements atuais:
  `codesign -d --entitlements - <binário>`.
- Frida 17 tem build arm64 nativo; frida-server Intel em Apple Silicon falha (arquitetura precisa casar).

## frida-server remoto

No alvo:

```bash
./frida-server -l 0.0.0.0:27042 &
```

O `-l 0.0.0.0:27042` é crítico: os builds padrão escutam só em `127.0.0.1`, inalcançável de outro host.
O frida-server não tem autenticação na frente: trate o canal como não autenticado. Em rede compartilhada,
prefira túnel SSH:

```bash
# no alvo: escutar só em localhost
./frida-server -l 127.0.0.1:27042 &
# no host:
ssh -L 27042:127.0.0.1:27042 usuario@10.10.20.1
frida-ps -H 127.0.0.1
```

No Android, frida-server morto por SELinux: `setenforce 0` durante a pesquisa ou rotule o binário.

## Falhas de execução

| Sintoma | Causa provável |
|---|---|
| `ptrace denied` (Linux) | `kernel.yama.ptrace_scope` ≥ 1: baixe com `sysctl`, anexe como dono do processo ou use spawn |
| `task_for_pid` (macOS) | processo de sistema ou hardened runtime: SIP desabilitado ou binário assinado com `get-task-allow` |
| `unable to connect to remote frida-server` | alvo fora do ar ou frida-server escutando só em localhost: relance com `-l 0.0.0.0:27042` ou use túnel SSH na 27042 |
| `failed to enumerate processes: timeout` | filtro/firewall entre host e alvo |
| saída vazia | script não hookou nada que disparou na janela: aumente o tempo e confira erros |
| `Error sending credentials` / `ProcessNotRespondingError: unexpected early end-of-stream` | sandbox ou contêiner do host bloqueando a injeção: teste fora dele, com autorização |
| frida-server morto pelo SELinux (Android) | `setenforce 0` durante a pesquisa ou rotular o binário |
| frida-server Intel em Apple Silicon / arquitetura trocada | casar arquitetura de host e alvo |
