# Comandos da análise estática (Android)

Serve ao passo 3 do `SKILL.md`. A regra de escopo para hosts e chaves achados e a de componente exposto
estão lá. Estado: `não verificado` em 2026-11-27 (ferramentas não instaladas no sistema de conferência).

## Desempacotar

```bash
apktool d base.apk -o base_apktool          # smali, AndroidManifest.xml legível, recursos
jadx base.apk -d base_jadx                  # Java aproximado, para ler lógica
jadx --deobf base.apk -d base_jadx_deobf    # renomeia identificadores ofuscados (melhor esforço)
aapt dump badging base.apk                  # pacote, SDKs e permissões sem desempacotar
aapt dump xmltree base.apk AndroidManifest.xml
```

## Manifesto

```bash
M=base_apktool/AndroidManifest.xml
grep -nE 'package=|minSdkVersion|targetSdkVersion' "$M" base_apktool/apktool.yml
grep -nE 'android:(debuggable|allowBackup|usesCleartextTraffic|networkSecurityConfig)' "$M"
grep -nE '<(activity|activity-alias|service|receiver|provider)\b' "$M"      # confira exported e permission de cada um
grep -nE 'android:exported="true"' "$M"
grep -nE '<data [^>]*android:(scheme|host|path)' "$M"                        # deep links
grep -nE 'android:protectionLevel' "$M"
cat base_apktool/res/xml/network_security_config.xml 2>/dev/null
```

No `network_security_config`: `cleartextTrafficPermitted="true"`, `<certificates src="user"/>` dentro de
`trust-anchors` e `<pin-set>`.

Componente com `intent-filter` e sem `android:exported`: anote como exposição implícita, com o target SDK,
e confirme no device de teste:

```bash
adb shell dumpsys package <pacote> | grep -A3 -i '<nome-do-componente>'
```

## Segredos e endpoints

```bash
grep -rniE 'api[_-]?key|secret|passw|token|bearer|authorization|AKIA[0-9A-Z]{16}|-----BEGIN' base_jadx/ base_apktool/
grep -rhoiE 'https?://[a-z0-9.-]+' base_jadx/sources/ | sort -u > hosts.txt
strings -n 8 base_apktool/lib/arm64-v8a/*.so | grep -iE 'http|key|secret|token'
```

`hosts.txt` é a entrada da classificação de escopo (passo 4): marque cada linha como em escopo, terceiro
ou desconhecido antes de qualquer uso.

Chamadas a procurar no jadx: `Cipher.getInstance`, `SecretKeySpec`, `IvParameterSpec`,
`setJavaScriptEnabled`, `addJavascriptInterface`, `setAllowFileAccess`, `loadUrl`.

## Assinatura

```bash
apksigner verify --verbose --print-certs base.apk     # esquemas presentes e SHA-256 do certificado
keytool -printcert -jarfile base.apk                  # alternativa
```

Certificado de debug indica build de teste.

## Triagem automatizada

Com o MobSF no ar (instalação em `ambiente-e-ferramentas.md`), envie o APK pela interface web em
`127.0.0.1:8000`. O relatório cruza manifesto, permissões, componentes, segredos e trackers; tem falsos
positivos e omissões.
