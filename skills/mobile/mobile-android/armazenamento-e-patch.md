# Armazenamento local e patch do app (Android)

Serve aos passos 9 e 10 do `SKILL.md`. O que pode ser copiado e guardado vem de "Dados e credenciais" do
contrato; a regra sobre reinstalação está no `SKILL.md`. Estado: `não verificado` em 2026-11-27 (exige
device), exceto `sqlite3` e `keytool` (conferidos).

## Sandbox do app

`/data/data/<pacote>/`:

| Caminho | Conteúdo |
|---|---|
| `shared_prefs/*.xml` | preferências: tokens, flags, sessões |
| `databases/*.db` | SQLite: dados do usuário, cache, tokens |
| `files/`, `cache/` | arquivos do app, respostas temporárias |
| `app_webview/` | cookies e local storage de WebView |

```bash
# app debuggable, sem root:
adb shell run-as <pacote> ls -la /data/data/<pacote>/shared_prefs/ /data/data/<pacote>/databases/
adb exec-out run-as <pacote> cat /data/data/<pacote>/databases/app.db > app.db
# com root:
adb root && adb pull /data/data/<pacote>/ ./sandbox/
sqlite3 app.db '.tables'
sqlite3 app.db '.schema'
```

Leia o esquema e selecione só as colunas que respondem à hipótese; não despeje tabelas inteiras no
registro.

Armazenamento externo:

```bash
adb shell ls -la /sdcard/Android/data/<pacote>/
```

## Backup

```bash
adb backup -f data.ab -noapk <pacote>        # confirme o prompt no device
java -jar abe.jar unpack data.ab data.tar
tar tf data.tar
```

Funciona só em algumas combinações de versão do Android, target SDK e política do app; registre as
versões e o resultado.

## Keystore

```bash
objection -g <pacote> explore
# no prompt:
android keystore list
```

## Recompilar e reassinar (passo 10)

Antes: copie os dados do app (bloco do sandbox acima) e registre no `log.md` que o app original será
desinstalado. A assinatura nova não substitui a original: `adb install -r` falha com
`INSTALL_FAILED_UPDATE_INCOMPATIBLE`, e desinstalar apaga os dados do app (irreversível para eles).

```bash
apktool b base_apktool -o patched.apk
zipalign -v -p 4 patched.apk aligned.apk
keytool -genkeypair -v -keystore lab.keystore -alias lab -keyalg RSA -keysize 2048 \
  -validity 365 -storepass <senha-do-lab> -keypass <senha-do-lab> -dname "CN=lab"
apksigner sign --ks lab.keystore --ks-key-alias lab --out signed.apk aligned.apk
apksigner verify signed.apk
adb uninstall <pacote>            # apaga os dados do app
adb install signed.apk
```

Com splits, reassine todos com a mesma chave e instale com `adb install-multiple`. Ao fim do teste,
desinstale o app reassinado e reinstale o original (`restauracao-do-device.md`).
