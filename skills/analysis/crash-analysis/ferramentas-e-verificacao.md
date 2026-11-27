# Ferramentas e estado de verificação

Consulta para instalar as ferramentas da skill e saber o que foi conferido em cada uma.

| Ferramenta | Uso |
|---|---|
| `gcc` / `clang` com `-fsanitize=address -g -O1` | Reproduzir e obter o relatório do sanitizer |
| `gdb` | Inspeção, breakpoints com `commands`, watchpoints, core dump |
| `rr` | Gravar a execução e depurar para trás (`rr record`, `rr replay`, `rr pack`) |
| `gcc --coverage` + `gcov` | Quais linhas executaram |
| `-finstrument-functions` + `addr2line` | Trace de entrada e saída de funções |
| `readelf`, `file` | Identidade do binário e do core dump |
| `clang-format` | Legibilidade de código com macros expandidas |

Instalação típica (Debian/Ubuntu): `apt install gdb rr gcc clang clang-format`. `gcov` vem com o `gcc`.

## Requisitos do rr

Linux, com acesso a contadores de desempenho do processador e `kernel.perf_event_paranoid <= 1`. Em x86_64
é o caso comum; o suporte a aarch64 existe em versões recentes e fica `não verificado` aqui. Muitas VMs em
nuvem e contêineres não expõem os contadores: a gravação falha com "Unsupported kernel or missing
capabilities".

Baixar `perf_event_paranoid` é alteração de host. Faça com o valor anterior guardado e restaure ao fim:

```bash
antes=$(cat /proc/sys/kernel/perf_event_paranoid)        # anote no log.md
echo 1 | sudo tee /proc/sys/kernel/perf_event_paranoid
# ... gravação ...
echo "$antes" | sudo tee /proc/sys/kernel/perf_event_paranoid   # restauração
```

## Estado de verificação (2026-11-26, mantido em 2026-11-27)

- `conferido` (opções batem com `--help`, sem execução contra alvo), em Kali Rolling: `gdb` 18.1,
  `gcc`/`gcov` 16.2.0, `clang` 21.1.8, `addr2line` e `readelf` (binutils 2.47.50), `docker` 28.5.2,
  `curl` 8.22.0, `git` 2.53.0.
- `não instalado` no sistema de conferência: `rr`, `clang-format`, `cmake`.
- `não verificado`: todo comando de `rr`; as flags de `rr` em contêiner; builds e execuções de alvo; a
  gravação forçada de cobertura com `__gcov_dump`; o roteiro de core dump e de binário sem fonte; o
  suporte de `rr` a aarch64.

Em outro sistema ou versão, confira `--help` antes de usar.
