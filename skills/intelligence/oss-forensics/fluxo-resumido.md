# Fluxo resumido da investigação

Serve à seção 6 do `SKILL.md`: o diagrama das fases 0 a 6 da seção 4, com os dois laços (pedido de
evidência e revisão de hipótese) e seus limites.

```
0. Pré-requisitos: bq autenticado (ou ausência declarada), pasta da investigação
        ↓
1. Pergunta: repos, atores, datas, URLs → linha do tempo / atribuição / intenção / impacto
        ↓
2. Coleta (paralela, cada frente na sua raia):
   a) GH Archive: dry-run → teto de bytes → linhas → EVD com tabela exata
   b) GitHub API: commits por SHA, .patch, compare, PR/issue/tag/branch/forks
   c) Wayback: available + CDX → snapshots (timestamp, digest)
   d) git local: clone --mirror, log --all, fsck --unreachable, reflog, autor × committer
   e) [se houver relatório] IOCs → viram alvos de a–d
        ↓
3. Evidência suficiente? ── não ──► pedido-evidencia-NNN (≤3) ──► volta à 2 (frente pedida)
        │ sim
        ▼
   hipotese-NNN (toda afirmação com [EVD-NNN])
        ↓
4. Verificação: reconsulta na fonte, discriminante, tri-state, corroboração
        ↓
5. Checagem: citações / validade / nenhuma falha / consistência
        ├── rejeitada ──► refutação ──► hipótese revisada (≤3) ──► 5
        ▼ aceita
6. Relatório forense (Verificadas × Não conferidas explícitas)
```
