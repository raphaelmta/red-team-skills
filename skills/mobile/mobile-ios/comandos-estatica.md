# Comandos da análise estática (iOS)

Serve aos passos 2 a 4 do `SKILL.md`. A ordem (`cryptid` antes de strings e cabeçalhos) e a regra de
escopo para hosts e chaves estão lá. Estado em 2026-11-27: `unzip`, `sha256sum`, `file`, `strings`,
`nm`, `plistlib`, `llvm-otool` conferidos contra `--help`; `plutil`, `codesign`, `otool`, `ldid`,
`class-dump`, `plistutil` `não verificado`.

## Abrir e identificar o binário (passo 2)

```bash
sha256sum app.ipa
mkdir ipa_out && unzip -q app.ipa -d ipa_out
APP=$(find ipa_out/Payload -maxdepth 1 -name '*.app' | head -1)
EXE=$(python3 -I -c 'import plistlib,sys; print(plistlib.load(open(sys.argv[1],"rb"))["CFBundleExecutable"])' "$APP/Info.plist")
APPBIN="$APP/$EXE"
file "$APPBIN"; sha256sum "$APPBIN"
ls "$APP/Frameworks" "$APP/PlugIns" 2>/dev/null
```

O nome do executável vem de `CFBundleExecutable`; pode ser diferente do nome da pasta `.app`.

## O binário está cifrado? (passo 3)

```bash
otool -l "$APPBIN" | grep -A4 LC_ENCRYPTION_INFO          # macOS
llvm-otool -l "$APPBIN" | grep -A4 LC_ENCRYPTION_INFO     # Linux
```

`cryptid 1`: o segmento de código está cifrado; `strings`, `class-dump` e desmontagem sobre ele não
rendem. `cryptid 0`: build de desenvolvimento, distribuição interna ou IPA já decifrado. Em binário
universal, confira cada fatia.

## Info.plist (passo 4)

```bash
plutil -p "$APP/Info.plist"                                # macOS
plistutil -i "$APP/Info.plist" -o -                        # Linux
python3 -I -c 'import plistlib,sys,pprint; pprint.pprint(plistlib.load(open(sys.argv[1],"rb")))' "$APP/Info.plist"
```

Property list de app é quase sempre binária: `cat` não serve.

## Entitlements e assinatura

```bash
codesign -d --entitlements :- "$APP"       # macOS
codesign -dvvv "$APP"                      # identidade, TeamID, flags
ldid -e "$APPBIN"                          # Linux ou device
```

## Strings, símbolos e cabeçalhos (só com `cryptid 0`)

```bash
strings -a -n 6 "$APPBIN" | grep -iE 'https?://|api[_-]?key|secret|token|password|bearer' | sort -u
strings -a -n 6 "$APPBIN" | grep -oiE 'https?://[a-z0-9.-]+' | sort -u > hosts.txt
class-dump -H -o headers/ "$APPBIN"
nm "$APPBIN" | head
```

`hosts.txt` é a entrada da classificação de escopo (passo 6): marque cada linha como em escopo, terceiro
ou desconhecido antes de qualquer uso. Repita a busca de strings nos binários de `Frameworks/`.
