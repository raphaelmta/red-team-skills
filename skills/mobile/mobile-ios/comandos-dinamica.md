# Comandos da análise dinâmica (iOS)

Serve ao passo 9 do `SKILL.md`. Use contas e dados de teste. Estado: `não verificado` em 2026-11-27
(exige device). A opção do `objection` que escolhe o processo muda entre versões (`--gadget` nas antigas,
`--name` nas recentes): confira `objection --help`.

## Attach

```bash
frida-ps -Uai                                   # bundle id e nome do processo
objection --gadget "<bundle id>" explore
```

## Reconhecimento no REPL

```
env                                              # diretórios do app (Bundle, Documents, Library, tmp)
ios info binary                                  # PIE, ARC, canary, cifragem em runtime
ios bundles list_frameworks
ios hooking search classes <palavra>
ios hooking list class_methods <Classe>
```

## Observar e forçar métodos

```
ios hooking watch method "-[Classe metodo:]" --dump-args --dump-backtrace --dump-return
ios hooking set return_value "-[Classe isValid]" false
```

`watch` observa argumentos, retorno e pilha de um método Objective-C; `set return_value` força um caminho.
Para Swift, funções nativas ou correlação entre entrada e sink na mesma sessão, o trabalho é de
`frida-instrumentation` (seções "Hooks Java e Objective-C" e "O que a observação prova").

Forçar retorno muda o comportamento do app só enquanto a sessão dura; encerre a sessão para desfazer.

## Detecção de jailbreak

```
ios jailbreak disable
```

Neutraliza as checagens comuns (caminhos de arquivos do jailbreak, escrita fora do sandbox, URL schemes
de gerenciadores de pacote). Checagem própria do app: observe o método que decide e force o retorno, ou
passe o hook de `fileExistsAtPath:`, `stat` e `access` para `frida-instrumentation`.

## URL schemes e Universal Links

No device de teste, abra o esquema pelo Safari ou por uma nota com o link, com o handler observado:

```
ios hooking watch method "-[AppDelegate application:openURL:options:]" --dump-args
```

Em app com cenas, o handler é `scene:openURLContexts:` no delegate da cena; para Universal Links,
`application:continueUserActivity:restorationHandler:` ou `scene:continueUserActivity:`. Confira nos
cabeçalhos qual o app implementa. O disparo conta quando o dado controlado aparece no argumento do
handler e chega a um sink (WebView, requisição, ação).

## Pasteboard

```
ios pasteboard monitor
```
