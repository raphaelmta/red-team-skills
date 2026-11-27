# Android: bibliotecas nativas, JNI, ofuscação e Flutter

Serve ao ramo Android do `SKILL.md` (passos 8.1 a 8.4). Os gates ficam no `SKILL.md`. Manifesto,
componentes, assinatura e leitura do Java decompilado são de `mobile-android`: esta página parte do que
aquela skill já extraiu, ou extrai só o necessário para chegar ao código nativo. Estado: `unzip`, `nm`,
`grep`, `xxd` e `strings` conferidos contra `--help`; `jadx` `não verificado`.

## 8.1 Bibliotecas nativas do APK

```bash
sha256sum app.apk
unzip -l app.apk 'lib/*'                       # bibliotecas por ABI
unzip -o app.apk 'lib/arm64-v8a/*' -d app_lib
sha256sum app_lib/lib/arm64-v8a/*.so
```

- ZIP terminado em `.apk` sem `AndroidManifest.xml` na raiz pode não ser APK; `.aab` é ZIP, não APK
  instalável.
- App distribuído em splits pode ter as bibliotecas nativas num split que você não tem: o inventário
  nativo é parcial e isso se declara.
- Cada `.so` segue o ramo nativo, uma ABI por vez; ABIs diferentes do mesmo nome são binários diferentes.

## 8.2 JNI

```bash
nm -D --defined-only app_lib/lib/arm64-v8a/libfoo.so | grep ' Java_'    # ligações estáticas
nm -D --defined-only app_lib/lib/arm64-v8a/libfoo.so | grep JNI_OnLoad  # registro dinâmico provável
grep -rn 'native ' <saída do decompilador>/sources | head               # declarações Java
```

A lista de declarações `native` vem do Java decompilado; se `mobile-android` já o gerou, use a saída
dela.

- Export `Java_<pacote>_<classe>_<método>` (com os escapes da convenção JNI) casa com a declaração
  `native` de mesmo nome.
- Registro dinâmico (`RegisterNatives` com tabela de nome, assinatura e ponteiro, chamado em
  `JNI_OnLoad`) não nomeia a classe no binário: atribua só quando exatamente uma declaração nativa do APK
  inteiro tem aquele par de nome e assinatura. A tabela se acha no ramo nativo pelas referências a
  `RegisterNatives` e pelas strings de assinatura (`(Ljava/lang/String;)[B`). O mapa em execução é de
  `frida-instrumentation`.
- Casamento é presença de candidato observada; nada aqui prova que a biblioteca foi carregada ou que o
  método foi chamado.

## 8.3 Ofuscação e carga dinâmica

O que procurar e como registrar:

| Sinal | Onde aparece | Registro |
|---|---|---|
| Nomes de uma ou duas letras em classes e métodos | Java decompilado | Ofuscação por renomeação; a lógica continua legível, os nomes não dizem nada |
| Arquivo de mapeamento (`mapping.txt`) recebido à parte | Fora do APK | Os nomes dele são alegação do arquivo: ninguém verificou que é deste build |
| `DexClassLoader`, `InMemoryDexClassLoader`, `PathClassLoader` com caminho calculado | Java decompilado | Código carregado em execução: o DEX analisado não é o programa inteiro |
| `Class.forName`, `getMethod`, `invoke` com string calculada | Java decompilado | Alvo da chamada desconhecido estaticamente |
| Strings decifradas por uma função antes do uso | Java ou nativo | Strings estáticas incompletas; a função de decifragem é o ponto a entender ou a observar |
| DEX ou biblioteca cifrada em `assets/`, `Application` mínima que só carrega uma biblioteca nativa | APK | Empacotador: o código real aparece só em memória; marque e passe a `frida-instrumentation` para a varredura de memória |
| Biblioteca nativa com seções de entropia alta, poucos imports e `.init_array` longo | Ramo nativo | Biblioteca empacotada ou com fluxo ofuscado: desmontar o stub não recupera o código |

Chamada virtual ou de interface não define a implementação em execução. Renomear automaticamente
identificadores ofuscados produz nomes do decompilador, não os originais.

## 8.4 Flutter

```bash
unzip -l app.apk 'lib/*/libapp.so' 'lib/*/libflutter.so'
unzip -o app.apk 'lib/arm64-v8a/libapp.so' -d fl
LC_ALL=C grep -obUaP '\xf5\xf5\xdc\xdc' fl/lib/arm64-v8a/libapp.so | cut -d: -f1   # offset do magic do snapshot Dart
xxd -s $((<offset>+20)) -l 32 fl/lib/arm64-v8a/libapp.so       # hash do snapshot: 32 caracteres hexadecimais ASCII
strings -a fl/lib/arm64-v8a/libflutter.so | grep -E 'Dart VM version|\(stable\)|\(beta\)'
```

`libapp.so` presente indica Flutter: a lógica do app está no snapshot Dart, não no DEX. O hash do
snapshot mapeia para a versão do Dart SDK por tabela externa, e é a versão que diz qual parser de
snapshot se aplica. Hashes divergentes entre registros: guarde todos. String de versão sem rótulo é
candidata. ABI com `libapp.so` sem `libflutter.so`, ou o inverso, é cobertura parcial.
