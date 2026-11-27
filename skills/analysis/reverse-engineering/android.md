# Android: APK, código, JNI, assinatura e Flutter

Serve à seção 8 do `SKILL.md`. Os gates e as proibições também estão no `SKILL.md`. Estado (2026-11-26): `unzip`, `nm`, `grep`, `xxd` e `strings` `conferido` contra `--help` em Kali Rolling; `apktool`, `jadx` e `apksigner` `não verificado` (`não instalado` lá). Em outra versão, confira `--help`.

## 8. Android

### 8.1 Inventário e manifesto

```bash
sha256sum app.apk
unzip -l app.apk | grep -E 'AndroidManifest.xml|classes.*\.dex|lib/|assets/|META-INF/'
apktool d app.apk -s -o app_res        # manifesto e recursos decodificados, sem smali
```

- ZIP terminado em `.apk` sem `AndroidManifest.xml` na raiz pode não ser APK. `.aab` é ZIP, não APK
  instalável; APK com splits exigidos (`android:requiredSplitTypes`, `isSplitRequired`) pode ter
  bibliotecas nativas em splits que você não tem: inventário nativo parcial.
- Componentes (activity, alias, service, receiver, provider): `exported` só é fato quando está
  literal no manifesto; o padrão depende do targetSdk e de intent-filters (API 31+ exige
  declaração). Permissão de componente herda a da `<application>` quando não declarada, exceto
  `activity-alias` sem permissão. `readPermission`/`writePermission` de provider tratam à parte.
- Referências a recurso/placeholder no manifesto não estão expandidas.

**Gate:** hash do APK, inventário, componentes com `exported`/permissão (literal ou desconhecido)
e splits exigidos anotados.

### 8.2 Código

```bash
jadx -d app_src app.apk                       # Java decompilado + recursos
jadx -d app_src --show-bad-code app.apk       # inclui código decompilado de forma inconsistente
```

Java decompilado é representação derivada. Referências de entrada recuperadas são relações
estáticas: reflexão, carga dinâmica (`DexClassLoader`) e chamadas não resolvidas ficam
desconhecidas; invoke virtual/interface não define a implementação em execução. Com `mapping.txt`
de R8/ProGuard, os nomes vindos dele são **alegações do arquivo**, não observações do APK (ninguém
verificou que o mapping é deste build).
**Gate:** classes/métodos relevantes com referências de
entrada, e os pontos de reflexão/carga dinâmica marcados como desconhecidos.

### 8.3 JNI

```bash
unzip -o app.apk 'lib/arm64-v8a/*' -d app_lib
nm -D --defined-only app_lib/lib/arm64-v8a/libfoo.so | grep ' Java_'   # bindings estáticos
grep -rn 'native ' app_src/sources | head                              # declarações Java
```

Export `Java_<pacote>_<classe>_<método>` (com escapes UTF-16) casa com a declaração `native`.
Registro dinâmico (`RegisterNatives` com tabela `JNINativeMethod`) não nomeia a classe: atribua só
quando exatamente uma declaração nativa do APK inteiro tem aquele par (nome, descritor). Casamento
= presença de candidato observada; nada aqui prova carga da biblioteca ou invocação. Biblioteca
nativa vai para a seção 4.
**Gate:** cada `native` com status casado / ambíguo / desconhecido e ABI.

### 8.4 Assinatura

```bash
apksigner verify --verbose --print-certs app.apk     # esquemas v1/v2/v3 e certificados
unzip -l app.apk 'META-INF/*'                        # .SF/.RSA/.DSA/.EC (v1)
```

Separe **identidade declarada** de **verificação**: SHA-256 do certificado identifica bytes, não
autenticidade; digest declarado batendo com os bytes atuais não é verificação de assinatura
(quem altera o APK pode recalcular). Linhagem de rotação v3 é o que o APK *declara*. v1 apenas
não distingue "assinado só com v1" de "bloco v2/v3 removido". Signatário v1 diferente do
signatário do bloco v2/v3 é notável. v4 fica em arquivo irmão `.apk.idsig`.
**Gate:** esquemas
presentes e SHA-256 de cada certificado anotados como identidade declarada.

### 8.5 Flutter

```bash
unzip -l app.apk 'lib/*/libapp.so' 'lib/*/libflutter.so'
unzip -o app.apk 'lib/arm64-v8a/libapp.so' -d fl
LC_ALL=C grep -obUaP '\xf5\xf5\xdc\xdc' fl/lib/arm64-v8a/libapp.so | cut -d: -f1   # offset do magic Dart
xxd -s $((<offset>+20)) -l 32 fl/lib/arm64-v8a/libapp.so       # hash do snapshot: 32 hex ASCII (md5)
strings -a fl/lib/arm64-v8a/libflutter.so | grep -E 'Dart VM version|\(stable\)|\(beta\)'
```

`libapp.so` presente = Flutter. O hash do snapshot mapeia para a versão do Dart SDK por um
dataset externo, e é a versão que torna aplicável um parser de snapshot específico. Hashes
divergentes entre registros: guarde todos, não escolha. String de versão sem rótulo é candidata.
ABI com `libapp.so` sem `libflutter.so` (ou o inverso) é cobertura parcial.
**Gate:** hash do
snapshot (ou candidatos) e versão Dart (ou `null`) por ABI.
