# Comandos da GitHub API e recuperação de commits por SHA

Serve ao passo 5 do `SKILL.md`. As regras (domínios permitidos, origem das URLs, formato de SHA, segredo
de terceiro) estão lá. Estado: `não verificado` em 2026-11-27 (`gh` e `trufflehog` não instalados no
sistema de conferência; respostas da API não exercitadas).

```bash
# Metadados do commit, autor × committer e assinatura (serve para commit fora de qualquer branch)
gh api repos/OWNER/REPO/commits/SHA \
  --jq '{sha, author: .commit.author, committer: .commit.committer,
         verified: .commit.verification.verified, message: .commit.message,
         files: [.files[].filename]}'
# sem gh: curl -s https://api.github.com/repos/OWNER/REPO/commits/SHA | jq '<mesmo filtro>'

# Commit como patch
curl -sL -o SHA.patch https://github.com/OWNER/REPO/commit/SHA.patch
gh api -H "Accept: application/vnd.github.patch" repos/OWNER/REPO/commits/SHA > SHA.patch

# Existe? 200 = acessível; 404 = SHA incompleto, repositório apagado, privado ou transferido
curl -s -o /dev/null -w "%{http_code}\n" https://api.github.com/repos/OWNER/REPO/commits/SHA

# Histórico reescrito? "diverged" ou "behind" = BEFORE não é ancestral de HEAD
gh api repos/OWNER/REPO/compare/BEFORE...HEAD --jq .status

# PR, issue, tag, branch, release, forks
gh api repos/OWNER/REPO/pulls/N --jq '{number, title, state, merged}'
gh api repos/OWNER/REPO/issues/N --jq '{number, title, state}'
gh api repos/OWNER/REPO/git/ref/tags/TAG --jq '{ref, sha: .object.sha}'
gh api repos/OWNER/REPO/branches/BRANCH --jq '{name, sha: .commit.sha}'
gh api repos/OWNER/REPO/releases/tags/TAG --jq '{tag_name, name}'
gh api --paginate repos/OWNER/REPO/forks --jq '.[].full_name'
```

Lote de SHAs (arquivo `shas.txt` com `owner/repo sha` por linha, vindos de evidência registrada):

```bash
while read -r repo sha; do
  [[ "$sha" =~ ^[0-9a-fA-F]{7,64}$ ]] || { echo "SHA inválido: $sha" >&2; continue; }
  [[ "$repo" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || { echo "repo inválido: $repo" >&2; continue; }
  curl -sL -o "${sha:0:12}.patch" "https://github.com/$repo/commit/$sha.patch"
  sleep 1
done < shas.txt
```

## Limite de taxa

Sem autenticação: 60 requisições por hora; autenticado: 5.000. Os cabeçalhos `x-ratelimit-remaining` e
`x-ratelimit-reset` (timestamp Unix) dizem quanto resta e quando volta. Ao estourar, espere o reset; se a
interface web bloquear, reduza a frequência e use a API ou o `git fetch` do SHA.

## Segredos em commits recuperados

```bash
trufflehog filesystem SHA.patch --no-verification --json
```

Arquivos em que costumam aparecer: `.env*`, arquivos de configuração de aplicação, `docker-compose.y*ml`.
Registre tipo do segredo, arquivo, SHA e a janela de exposição (do push ao force-push); o valor entra
redigido.
