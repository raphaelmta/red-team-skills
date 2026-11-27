# Comandos de git local

Serve ao passo 7 do `SKILL.md`. As regras estão lá: só leitura, nada do repositório é executado, SHA
validado e passado depois de `--end-of-options`, item só de git local fica Não conferida. Estado:
opções do `git` conferidas contra `--help` em 2026-11-27; nada executado contra repositório de terceiro.

```bash
export LC_ALL=C   # saída do git em inglês, estável para grep

# Clone espelho: todas as refs, inclusive refs/pull/*
git clone --mirror https://github.com/OWNER/REPO.git repos/REPO.git

# Commits no período, em todas as refs
git -C repos/REPO.git log --all --since=2025-07-01 --until=2025-07-31 \
  --format='%H|%an|%ae|%aI|%cn|%ce|%cI|%s'

# Autor × committer de um commit
git -C repos/REPO.git log -1 --format='%an <%ae> (author)%n%cn <%ce> (committer)' --end-of-options SHA
git -C repos/REPO.git show --stat --format=fuller --end-of-options SHA

# Buscar um SHA que não está em nenhuma ref, sem baixar blobs
git clone --filter=blob:none --no-checkout https://github.com/OWNER/REPO.git REPO-partial
git -C REPO-partial fetch origin SHA
git -C REPO-partial show --stat FETCH_HEAD
git -C REPO-partial show FETCH_HEAD:caminho/arquivo

# BEFORE é ancestral de HEAD_SHA? 0 = ancestral; 1 = histórico reescrito; 128 = objeto ausente (não é veredito)
git -C REPO-partial cat-file -e 'BEFORE_SHA^{commit}' || git -C REPO-partial fetch origin BEFORE_SHA
git -C REPO-partial merge-base --is-ancestor BEFORE_SHA HEAD_SHA; echo $?
```

Só em clone que já existia antes do incidente (cópia de um mantenedor, cache de CI): ali o reflog e os
objetos inalcançáveis guardam o estado anterior. Um clone feito agora não os recebe do servidor.

```bash
git -C <clone-antigo> reflog show --all
git -C <clone-antigo> fsck --unreachable --no-reflogs | grep commit
```

Autor é quem o commit declara, e é forjável; committer é quem criou o objeto; `verified` na API indica
assinatura válida. Quem fez o push é o `actor.login` do GH Archive, que pode não ser nenhum dos dois.
