# Armazenamento local e Keychain (iOS)

Serve ao passo 10 do `SKILL.md`. O que pode ser copiado e guardado vem de "Dados e credenciais" do
contrato; a regra sobre o Keychain (só os itens do app) está no `SKILL.md`. Estado: `não verificado` em
2026-11-27 (exige device), exceto `scp` e `sqlite3` (conferidos).

## Onde o app guarda dado

Container de dados: `/var/mobile/Containers/Data/Application/<UUID>/` (o `env` do `objection` mostra o
caminho).

| Local | Caminho no container | Como ler |
|---|---|---|
| NSUserDefaults | `Library/Preferences/<bundle id>.plist` | `ios nsuserdefaults get` |
| Core Data, SQLite | `Documents/*.sqlite`, `Library/Application Support/*.sqlite` | copiar e abrir com `sqlite3` |
| Keychain | banco do sistema, fora do container | `ios keychain dump` pelo processo do app |
| Cookies | `Library/Cookies/*.binarycookies` | `ios cookies get` |
| Cache de rede | `Library/Caches/<bundle id>/Cache.db` | copiar e abrir com `sqlite3` |
| Arquivos | `Documents/`, `tmp/`, `Library/Caches/` | listar e copiar |
| Outros plists | `Library/Preferences/`, `Library/` | `ios plist cat <caminho>` |

## Pelo objection

```
ios keychain dump
ios nsuserdefaults get
ios cookies get
ios plist cat Library/Preferences/<bundle id>.plist
file download "Library/Application Support/db.sqlite" ./db.sqlite
```

`ios keychain dump` mostra, por item visível ao app, o valor e a classe de acessibilidade. Classes que
pesam no veredito: `Always` (obsoleta, legível com o device bloqueado), `AfterFirstUnlock` para segredo
de sessão de longa vida, e qualquer classe sem `ThisDeviceOnly` para segredo que não deveria migrar em
backup.

## Por SSH (device com jailbreak)

```bash
scp -P 2222 -r "root@127.0.0.1:/var/mobile/Containers/Data/Application/<UUID>/" ./container/
sqlite3 ./container/Documents/db.sqlite '.tables'
sqlite3 ./container/Documents/db.sqlite '.schema'
```

Copie só o container do app alvo. Leia o esquema e selecione as colunas que respondem à hipótese; não
despeje tabelas inteiras no registro.

## Logs

Com o device conectado, o console do sistema (Console no macOS, `idevicesyslog` no Linux) mostra o que o
app registra; procure tokens e dados pessoais durante login e operações sensíveis.
