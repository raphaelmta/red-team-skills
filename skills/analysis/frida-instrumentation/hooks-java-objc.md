# Hooks Java (Android) e Objective-C (iOS, macOS)

Serve ao passo 5 do [SKILL.md](SKILL.md) quando o ponto a observar é um método de app. As regras de
device de teste, de alteração registrada e do que a observação prova ficam no `SKILL.md`.

Estado: moldes escritos para a Frida 17 com as bridges fornecidas pela CLI do `frida-tools`; `não
verificado` por execução. Teste num app seu antes.

## Sessão

```bash
frida-ps -Uai                                   # identificadores dos apps instalados
frida -U -f com.exemplo.app -l hook.js -o run.log      # spawn pelo identificador (hooks desde o início)
frida -U -p <PID> -l hook.js -o run.log                # attach ao processo já aberto
frida -U -F -l hook.js                                 # app em primeiro plano
```

Todo script começa conferindo a bridge:

```javascript
function emit(o) { console.log(JSON.stringify(o)); }
if (typeof Java === 'undefined' || !Java.available) emit({ category: '_meta', bridge: 'Java ausente' });
// iOS/macOS: if (typeof ObjC === 'undefined' || !ObjC.available) emit({category:'_meta', bridge:'ObjC ausente'});
```

## Java: observar um método

Classe, método e tipos dos parâmetros vêm da leitura estática (em `jadx`, a assinatura completa).

```javascript
Java.perform(() => {
  const Signer = Java.use('com.exemplo.crypto.Signer');
  // sobrecarga explícita: tipos Java por extenso; '[B' é byte[]
  const m = Signer.sign.overload('java.lang.String', '[B');
  m.implementation = function (key, payload) {
    const ret = m.call(this, key, payload);                 // chama o original
    emit({ category: 'java', method: 'Signer.sign', key: key,
           payload_hex: bytesHex(payload), ret_hex: bytesHex(ret), stack: stack() });
    return ret;                                             // devolve o mesmo retorno
  };
});
function bytesHex(a) { if (a === null) return null; let s = ''; for (let i = 0; i < a.length; i++) s += ('0' + (a[i] & 0xff).toString(16)).slice(-2); return s; }
function stack() {
  const Log = Java.use('android.util.Log'), Ex = Java.use('java.lang.Exception');
  return Log.getStackTraceString(Ex.$new());
}
```

- Não sabe as sobrecargas: `Signer.sign.overloads.forEach(o => emit({sig: o.argumentTypes.map(t => t.className)}))`.
- Construtor: `Classe.$init.overload(...)`. Campo de instância: `this.campo.value`.
- Classe carregada por outro class loader (plugin, `DexClassLoader`): `Java.use` falha com classe não
  encontrada. Percorra `Java.enumerateClassLoaders` e use `Java.ClassFactory.get(loader).use(nome)`.
- Classe que só carrega depois: em spawn, o hook instalado cedo demais não a encontra. Instale dentro de
  um hook do ponto que a carrega, ou reanexe quando a tela estiver aberta.
- Instâncias vivas: `Java.choose('pacote.Classe', { onMatch(o) { ... }, onComplete() {} })`.
- Listar classes de um pacote: `Java.enumerateLoadedClasses({ onMatch(n) { if (n.startsWith('com.exemplo.')) emit({cls: n}); }, onComplete() {} })`.
- Método `native`: o hook Java observa a fronteira; a implementação nativa se acha pelo mapa JNI de
  [hooks-por-objetivo.md](hooks-por-objetivo.md).

## Objective-C: observar um método

```javascript
const cls = ObjC.classes.SignerService;                     // nome da classe, do class-dump ou das strings
const meth = cls['- signData:withKey:'];                    // '-' instância, '+' classe
Interceptor.attach(meth.implementation, {
  onEnter(args) {                                           // args[0]=self, args[1]=_cmd, args[2..]=parâmetros
    const data = new ObjC.Object(args[2]);                  // NSData
    emit({ category: 'objc', method: '-[SignerService signData:withKey:]',
           data_len: data.length(), key: new ObjC.Object(args[3]).toString(),
           bt: Thread.backtrace(this.context, Backtracer.ACCURATE).map(DebugSymbol.fromAddress).map(String) });
  },
  onLeave(ret) { if (!ret.isNull()) emit({ category: 'objc', ret: new ObjC.Object(ret).toString() }); }
});
```

- Achar métodos por padrão: `new ApiResolver('objc').enumerateMatches('-[*Signer* *]')` devolve nome e
  endereço de cada um.
- Argumento que não é objeto (inteiro, ponteiro C, bloco) não se embrulha em `ObjC.Object`: leia como
  `NativePointer` ou com `toInt32()`.
- Métodos de classe Swift pura não passam por `objc_msgSend`: ache o símbolo com
  `frida-trace -i '*NomeDoMetodo*'` ou `DebugSymbol`, e hooke como função nativa.

## Bypass de pinning e de detecção de root ou jailbreak

Só em device de teste, com o item de modificações do contrato. É alteração de comportamento: anote no
`log.md` qual checagem foi desligada; a reversão é encerrar a sessão. O tráfego visto depois do bypass
não é o do app íntegro, e o resultado diz isso.

O caminho é o mesmo dos hooks acima: achar na leitura estática o método que decide e trocar a decisão.
Pontos usuais:

| Plataforma | Onde a decisão acontece | Hook |
|---|---|---|
| Android, OkHttp | `okhttp3.CertificatePinner.check` (sobrecargas com `List` e com `Certificate[]`) | `implementation` que retorna sem lançar exceção |
| Android, plataforma | `com.android.org.conscrypt.TrustManagerImpl.verifyChain` | `implementation` que devolve a cadeia recebida |
| Android, `X509TrustManager` próprio do app | `checkServerTrusted` da classe do app | `implementation` vazia |
| Android, pinning em biblioteca nativa | `SSL_CTX_set_custom_verify` / `SSL_get_verify_result` na biblioteca TLS embutida | `Interceptor` nativo; em biblioteca stripped, o offset vem de `reverse-engineering` |
| iOS e macOS | `SecTrustEvaluateWithError` (Security.framework) | `Interceptor.replace` por função que devolve verdadeiro e zera o erro |
| Root ou jailbreak | O método do app que devolve o booleano; por baixo, `java.io.File.exists` ou `access`/`stat` nos caminhos conhecidos | Trocar o retorno do método do app é mais estreito do que mexer em `File.exists` para o processo todo |

Exemplo do primeiro:

```javascript
Java.perform(() => {
  const CP = Java.use('okhttp3.CertificatePinner');
  CP.check.overloads.forEach(o => {
    o.implementation = function () { emit({ category: 'bypass', what: 'CertificatePinner.check', host: String(arguments[0]) }); };
  });
});
```

Classe ofuscada muda de nome a cada build: o nome real sai da leitura do APK, não de uma lista fixa. Se
nenhum hook disparar, o pinning está em outro lugar; não conclua que não há pinning.
