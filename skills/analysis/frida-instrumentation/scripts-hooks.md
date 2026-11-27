# Scripts de hook: sink-watch, readArgv e ingest

Serve aos passos 4.5 (confirmar sinks), 4.6 (correlação entrada → sink) e 4.8 (seeds) do [SKILL.md](SKILL.md). As armadilhas de atribuição de 4.5 e os critérios de evidência da seção 6 ficam no `SKILL.md`: leia-os antes de interpretar a saída. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado: scripts escritos na API da Frida 17 e **não verificado** por execução nesta revisão (2026-11-26).

## sink-watch.js (4.5)

Script que observa uma lista de sinks, com chamador e pilha:

```javascript
// sink-watch.js: edite a lista com as funções do achado
const SINKS = ['system', 'popen', 'execve', 'execv', 'posix_spawn', 'memcpy', 'strcpy', 'sprintf'];
const mainMod = Process.mainModule;
const counts = {};
const unresolved = [];
// aceita 'fn' ou {fn:'SSL_write', module:'libssl.so.3'} (resolução com escopo de módulo)
function resolve(s) {
  const fn = typeof s === 'string' ? s : s.fn;
  if (typeof s !== 'string') {
    const m = Process.findModuleByName(s.module);
    return m ? m.findExportByName(fn) : null;
  }
  return Module.findGlobalExportByName(fn);
}
SINKS.forEach(s => {
  const name = typeof s === 'string' ? s : s.fn;
  const addr = resolve(s);
  if (addr === null) { unresolved.push(name); return; }
  Interceptor.attach(addr, {
    onEnter(args) {
      counts[name] = (counts[name] || 0) + 1;
      if (counts[name] > 500) return;                       // teto por sink, para não inundar
      const bt = Thread.backtrace(this.context, Backtracer.ACCURATE).map(DebugSymbol.fromAddress);
      const callerMod = Process.findModuleByAddress(this.returnAddress);
      send({
        category: 'sink', fn: name,
        arg0: (name === 'memcpy' ? null : (function () { try { return args[0].readUtf8String(); } catch (e) { return null; } })()),
        caller_module: callerMod ? callerMod.name : null,
        caller_offset: callerMod ? this.returnAddress.sub(callerMod.base).toString() : null,
        on_stack_main: bt.some(f => f.moduleName === mainMod.name),   // só o binário principal
        bt_modules: bt.map(f => f.moduleName),   // para filtrar bibliotecas do diretório do projeto (ver abaixo)
        bt: bt.map(String)
      });
    }
  });
});
send({ category: '_meta', unresolved: unresolved });
```

O script cobre atribuição só pelo binário principal (`on_stack_main`). Para admitir também bibliotecas do
próprio projeto (callbacks de plugin, codecs via `dlopen`) sem admitir bibliotecas do sistema, compare o
`path` do módulo (`Process.findModuleByName(nome).path`) com o diretório do binário
(`Process.mainModule.path`) e marque o evento ao filtrar `bt_modules` no pós-processamento.

Resolução de cada sink: export global (ou `{fn, module}` para escopo de módulo); se falhar, tente
`DebugSymbol.fromName(nome)` e confira `.address.isNull()` (nome desconhecido pode voltar endereço NULL,
não `null`; rescata wrappers internos do projeto em alvo com símbolos) ou `frida-trace -a MOD!OFFSET` para função não
exportada. Liste o que não resolveu: sink não resolvido é desconhecido, não "não disparou".

Para execução de comandos e carga dinâmica, inclua `system`, `popen`, família `exec*`, `posix_spawn` e
`dlopen`, `dlmopen`, `android_dlopen_ext`: registre argv resolvido e o chamador. Isso também enumera
bibliotecas/plugins carregados em execução que a tabela de imports estática não mostra.

## readArgv: argv de execve/execv (4.5)

Argv de `execve`/`execv` (`args[1]` é um array de ponteiros terminado em NULL), hook em `onEnter`:

```javascript
function readArgv(p) {                         // p = args[1]
  const out = [];
  for (let i = 0; i < 64; i++) {               // teto de 64 argumentos
    const q = p.add(i * Process.pointerSize).readPointer();
    if (q.isNull()) return out;
    try { out.push(q.readUtf8String()); } catch (e) { out.push('<ilegível>'); }
  }
  out.push('<truncado>');
  return out;
}
// dentro do onEnter de execve/execv: send({category:'exec', fn:name, argv: readArgv(args[1])});
```

## ingest.js (4.6, 4.8)

2. Emita o conteúdo recebido: guarde o ponteiro do buffer no `onEnter` e leia no `onLeave`, quando o buffer já
   foi preenchido e o retorno dá o tamanho:

```javascript
// ingest.js: read/recv/recvfrom (buf = args[1]); retorno = bytes lidos
const seen = {};                                  // contador por função
['read', 'recv', 'recvfrom'].forEach(name => {
  const addr = Module.findGlobalExportByName(name);
  if (addr === null) { send({category: '_meta', unresolved: name}); return; }
  Interceptor.attach(addr, {
    onEnter(args) { this.buf = args[1]; },
    onLeave(ret) {
      const n = ret.toInt32();
      if (n <= 0) return;
      seen[name] = (seen[name] || 0) + 1;
      if (seen[name] > 2048) {                    // teto por função: sinalize, nunca silencie
        if (seen[name] === 2049) send({category: '_meta', cap_hit: name});
        return;
      }
      send({category: 'ingest', fn: name, n: n, truncated: n > 8192},
           this.buf.readByteArray(Math.min(n, 8192)));   // 8 KiB por buffer
    }
  });
});
```
