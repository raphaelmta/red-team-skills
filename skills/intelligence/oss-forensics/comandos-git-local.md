# Comandos de git local

Serve à Fase 2d do `SKILL.md`. As regras continuam lá e valem para tudo aqui: só comandos de leitura,
nunca build, testes, hooks ou scripts do repositório; SHA validado e `--end-of-options` antes da
revisão; evidência só de git local fica **Não conferida**. Estado: `não verificado` na revisão de 2026-11-26 (sem execução registrada nesta revisão; confira
`--help` e a documentação atual antes de usar).

```bash
export LC_ALL=C   # saída do git em inglês, estável para grep

# Clone espelho: todas as refs, inclusive as que o clone normal não traz
git clone --mirror https://github.com/OWNER/REPO.git repos/REPO.git
cd repos/REPO.git

# Commits no período, em todas as refs (autor, e-mail, data de autor e de commit)
git log --all --since=2025-07-01 --until=2025-07-31 --format='%H|%an|%ae|%aI|%cn|%ce|%cI|%s'

# Commits inalcançáveis (forçados por cima ou de refs apagadas)
git fsck --unreachable --no-reflogs | grep commit
git show --stat --format=fuller --end-of-options SHA

# Reflog (útil em clone que já existia na máquina do incidente)
git reflog show --all

# Autor × committer
git log -1 --format='%an <%ae> (author)%n%cn <%ce> (committer)' --end-of-options SHA

# Buscar um SHA "apagado" específico sem baixar blobs
git clone --filter=blob:none --no-checkout https://github.com/OWNER/REPO.git REPO-partial
git -C REPO-partial fetch origin SHA
git -C REPO-partial show FETCH_HEAD
git -C REPO-partial show FETCH_HEAD:caminho/arquivo

# before é ancestral de head? Um before sobrescrito por force-push normalmente NÃO vem no clone:
# buscar antes (git fetch origin BEFORE_SHA). Código 0 = ancestral; 1 = histórico reescrito;
# 128 = objeto ausente no clone (não é veredito)
git cat-file -e BEFORE_SHA^{commit} || git fetch origin BEFORE_SHA
git merge-base --is-ancestor BEFORE_SHA HEAD_SHA; echo $?
```

Commits muito antigos e pendentes podem ter sido coletados pelo GC (raro); confirmar primeiro pela
interface web. Clone recusado/falhou: registrar e seguir.

## Autor × committer (seção 1.5)

- **Author**: quem escreveu o código; forjável com `git commit --author`.
- **Committer**: quem criou o objeto commit.
- **Verified** (API): assinatura válida.
- Divergência entre autor e committer merece investigação; no GH Archive, quem fez o push é o
  `actor.login`, que é diferente do autor declarado no commit.
