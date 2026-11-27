# Ferramentas de pegada digital: comandos e conferência

Abra ao escolher e montar o comando. Em outro sistema ou versão, confira com `command -v` e `--help` antes de usar.

## `sherlock` 0.16.0 (username)

```bash
sherlock --print-found --timeout <s> --site <plataforma> <username>
```

- `--site <nome>` limita a uma plataforma; repita para cada plataforma da prévia. Sem `--site`, varre todas as que conhece.
- `--csv` ou `--output <arquivo>` guarda o resultado na pasta do caso.
- Não use `--nsfw`. `--tor`, `--unique-tor` e `--proxy` só com registro na prévia aprovada.

## `maigret` 0.6.7 (username)

```bash
maigret --no-recursion --site <plataforma> --timeout <s> <username>
```

- Sem `--no-recursion` ela segue outros identificadores extraídos das páginas, fora do caso.
- `--site <nome>` ou `--top-sites <n>` limitam o alcance.
- Não use `--cloudflare-bypass`, `--permute`, `--use-disabled-sites`, `--with-domains` nem `--ai` (envia o resultado a um serviço de terceiros).
- `--no-extracting`, para desligar a extração de dados das páginas: `não verificado` nesta versão. Até conferir, apague da saída o que ela extrair sobre outros identificadores antes de gravar.
- Filtro por categoria de site (`--tags`): `não verificado`.

## `holehe` 1.61 (e-mail, só em `exposicao` pedida pelo titular)

```bash
holehe -NP --only-used <e-mail>
```

- `-NP` desliga a tentativa de recuperação de senha. Sem ela, os sites enviam e-mail ao titular.
- Não foi confirmado que os demais módulos não notificam o titular; por isso não roda em e-mail de terceiro.
- Classe `agregador`: o e-mail é testado em cadastros de terceiros.

## `phoneinfoga` 2.11.0 (telefone)

```bash
phoneinfoga scan -n <E.164> -D numverify -D googlesearch -D ovh -D googlecse
```

- Com os quatro `-D` sobra só o scanner `local`, que é offline.
- `numverify`, `ovh` e `googlecse` enviam o número a terceiros e pedem chave (`não verificado`); `googlesearch` só gera consultas de busca. `serve` não é usado.

## Estado de verificação

| Ferramenta | Origem | Estado | Data |
|---|---|---|---|
| `sherlock` 0.16.0 | pacote da distribuição | conferido: `--version` e `--help` lidos; nenhuma execução contra identificador | 2026-11-25, reconferido em 2026-11-26 |
| `maigret` 0.6.7 | PyPI, via `pipx` | conferido: `--version` e `--help` lidos; recursão ligada por padrão | 2026-11-25, 2026-11-26 |
| `holehe` 1.61 | PyPI, via `pipx` | conferido: `--help` lido | 2026-11-25, 2026-11-26 |
| `phoneinfoga` 2.11.0 | release oficial, SHA-256 conferido contra o arquivo de somas | conferido: `version`, `--help`, `scan --help` e `scanners` lidos | 2026-11-25, 2026-11-26 |
| Sites que cada ferramenta consulta hoje, taxa de falso positivo, se algum site avisa o dono do perfil | — | não verificado | 2026-11-27 |
