# Comandos da GitHub API e recuperação de commits por SHA

Serve à Fase 2b do `SKILL.md`. A raia (só `github.com`, `api.github.com`, `raw.githubusercontent.com`),
a regra de escopo para segredos de terceiros e o que registrar continuam no `SKILL.md`. Estado: `não verificado` na revisão de 2026-11-26 (sem execução registrada nesta revisão; confira
`--help` e a documentação atual antes de usar).

```bash
# Metadados do commit + autor × committer + assinatura (funciona para commit "apagado")
gh api repos/OWNER/REPO/commits/SHA \
  --jq '{sha, author: .commit.author, committer: .commit.committer,
         verified: .commit.verification.verified, message: .commit.message,
         files: [.files[].filename]}'
# sem gh autenticado: curl -s https://api.github.com/repos/OWNER/REPO/commits/SHA | jq '<mesmo filtro>'

# Commit como patch (sobrevive a force-push; também aceita SHA curto de 4+ hex se for único)
curl -sL -o SHA.patch https://github.com/OWNER/REPO/commit/SHA.patch
gh api -H "Accept: application/vnd.github.patch" repos/OWNER/REPO/commits/SHA > SHA.patch

# Existe? 200 = acessível; 404 = SHA incompleto, repo apagado, privado ou transferido
curl -s -o /dev/null -w "%{http_code}\n" https://api.github.com/repos/OWNER/REPO/commits/SHA

# Histórico reescrito? status "diverged" ou "behind" = before não é ancestral de head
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
  curl -sL -o "${sha:0:8}.patch" "https://github.com/$repo/commit/$sha.patch"
  sleep 0.5
done < shas.txt
```

Espace as requisições (~0,5 s) e acompanhe `x-ratelimit-remaining`; ao estourar, esperar até o
`x-ratelimit-reset` (timestamp Unix) e recuar exponencialmente. Em 404:
tentar o mesmo SHA nos forks. Em bloqueio do WAF na interface web: reduzir a frequência, usar a API
ou o `git fetch` (2d).

## Segredos em commits recuperados

**Segredos em commits recuperados.** Arquivos mais prováveis: `.env*`, `config.{js,py,json}`,
`docker-compose.y*ml`, `application.{properties,yml}`, `hardhat.config.js`. Categorias de maior
impacto: PATs do GitHub, credenciais AWS, strings de conexão MongoDB, chaves de API (Stripe, Twilio,
SendGrid).

```bash
trufflehog filesystem SHA.patch --no-verification --json
```

A verificação do TruffleHog (padrão) faz login no provedor com o segredo encontrado; usar segredo de
terceiro só dentro do escopo autorizado do trabalho.

## Limite de taxa e autenticação (seção 2.2)

- Sem autenticação: 60 requisições/hora. Autenticado: 5.000/hora. Cabeçalhos
  `x-ratelimit-remaining` e `x-ratelimit-reset` dizem quanto resta.
- `gh api` faz requisições autenticadas (`gh auth login`); para acesso anônimo, `curl` em `api.github.com`.
- Se a API limitar a taxa: siga com as outras fontes e registre a limitação no relatório.
