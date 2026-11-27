# Ambiente e ferramentas (Android)

Serve à preparação do host e do device de teste, antes do passo 3 do `SKILL.md`. As regras (device de
teste, registro de alterações) estão lá.

## Ferramentas

| Ferramenta | Uso |
|---|---|
| `adb` | ponte com o device: install, pull/push, shell, logcat, forward, `am`, `pm` |
| `apktool` | decodificar para smali e manifesto legível; recompilar |
| `jadx` / `jadx-gui` | DEX para Java aproximado; busca de strings e usos |
| `apksigner`, `keytool`, `zipalign` | verificar assinatura; alinhar e reassinar após patch |
| `aapt` / `aapt2` | `dump badging` e `dump xmltree` sem desempacotar |
| `objection` | atalhos sobre Frida (pinning, keystore); hooks próprios em `frida-instrumentation` |
| `drozer` | enumeração e chamada de componentes e providers |
| MobSF | triagem estática automatizada |
| Burp Suite ou mitmproxy | proxy de interceptação |
| `sqlite3` | ler bancos extraídos |

## Estado de verificação por ferramenta (2026-11-27)

- Conferido contra `--help`, sem execução contra alvo, em Kali Rolling: `keytool` (OpenJDK 25.0.5;
  `-printcert -jarfile`, `-genkeypair`), `openssl` 3.6.5 (`x509 -subject_hash_old`), `sqlite3` 3.53.4,
  `strings` (binutils 2.47.50), `docker run` 28.5.2, `pipx` 1.15.0. Os pacotes `apktool`, `jadx`, `adb` e
  `android-sdk-build-tools` existem no repositório da distribuição.
- Não instalado no sistema de conferência: `adb`, `apktool`, `jadx`, `apksigner`, `zipalign`, `aapt`,
  `frida`, `objection`, `drozer`, MobSF, `bettercap`, `sdkmanager`, `avdmanager`, `emulator`, `abe.jar`.
- `não verificado`: todos os comandos dessas ferramentas e tudo que exige device (`am`, `pm`, `content`,
  `run-as`, `logcat`, `remount`, CA de sistema no Android 14).

## Instalação

```bash
sudo apt install -y apktool jadx adb android-sdk-build-tools   # nomes variam por distribuição
pipx install objection
# MobSF em container; fixe a tag da versão que for usar e registre-a (não use :latest em relatório)
docker run -it --rm -p 127.0.0.1:8000:8000 opensecurity/mobile-security-framework-mobsf:<tag>
```

## Emulador ou device físico

| Opção | A favor | Contra |
|---|---|---|
| Emulador AVD com imagem `google_apis` | `adb root`, descartável, snapshot antes do teste | sem alguns sensores; app pode detectar emulador |
| Device físico de teste com root | hardware real | detecção de root; restauração mais trabalhosa |

Imagem `google_apis_playstore` não permite `adb root`. Para instalar CA de sistema sem contornos, prefira
uma imagem até a API 33 (ver `proxy-e-ca.md`).

```bash
sdkmanager --list | grep system-images
sdkmanager "system-images;android-33;google_apis;x86_64"
avdmanager create avd -n pentest -k "system-images;android-33;google_apis;x86_64"
emulator -avd pentest -writable-system
```

Tire um snapshot do AVD antes de alterar qualquer coisa: restaurar o snapshot é a remoção mais simples.

## Root e adb

```bash
adb devices
adb root                 # emulador google_apis ou device de teste com root
adb shell id             # uid=0 quando root
adb shell su -c id       # device com su sob demanda
adb shell run-as <pacote> id   # sem root, só em app debuggable
```

## Obter o APK do device de teste

```bash
adb shell pm list packages | grep -i <termo>
adb shell pm path <pacote>                   # lista base.apk e cada split
adb pull <caminho-de-cada-apk> .
sha256sum *.apk
```

Apps modernos vêm em base e splits: puxe todos, senão código e recursos ficam de fora.
