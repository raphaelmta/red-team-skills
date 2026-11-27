# Scripts de hook nativo: sinks, argv, ingestão e sementes

Serve aos passos 5 e 6 do [SKILL.md](SKILL.md) e à colheita de sementes. O que cada observação prova e os
níveis de atribuição ficam no `SKILL.md`: leia antes de interpretar a saída.

Estado: scripts escritos na API da Frida 17, `não verificado` por execução. Rode primeiro contra um
programa de teste seu.

Todos os scripts emitem uma linha JSON por evento com `console.log`, que a CLI grava no arquivo de `-o`
sem depender de como ela exibe mensagens `send()`. Quem usa os bindings pode trocar `emit` por `send`.

## Sinks, com chamador e pilha

Cada sink diz em qual argumento está o dado: em `strcpy`, `strcat` e `sprintf` o primeiro argumento é o
destino, e o que interessa é o segundo; em `posix_spawn` o caminho é o segundo e o argv é o quinto.

```javascript
// sinks.js: edite a lista com as funções do achado
function emit(o) { console.log(JSON.stringify(o)); }
const SINKS = [
  { fn: 'system', str: 0 }, { fn: 'popen', str: 0 }, { fn: 'dlopen', str: 0 },
  { fn: 'execve', str: 0, argv: 1 }, { fn: 'execv', str: 0, argv: 1 },
  { fn: 'posix_spawn', str: 1, argv: 4 },
  { fn: 'strcpy', str: 1 }, { fn: 'strcat', str: 1 }, { fn: 'sprintf', str: 1 },
  { fn: 'memcpy', len: 2 }
  // escopo de módulo: { fn: 'SSL_write', module: 'libssl.so.3', len: 2 }
];
const mainMod = Process.mainModule;
const counts = {}, unresolved = [];
function rstr(p) { try { return p.isNull() ? null : p.readUtf8String(); } catch (e) { return null; } }
function readArgv(p) {                       // vetor de ponteiros terminado em NULL
  const out = [];
  try {
    for (let i = 0; i < 64; i++) {           // teto de 64 argumentos
      const q = p.add(i * Process.pointerSize).readPointer();
      if (q.isNull()) return out;
      out.push(rstr(q) || '<ilegível>');
    }
    out.push('<truncado>');
  } catch (e) { out.push('<erro de leitura>'); }
  return out;
}
function resolve(s) {
  if (s.module) { const m = Process.findModuleByName(s.module); return m ? m.findExportByName(s.fn) : null; }
  return Module.findGlobalExportByName(s.fn);
}
SINKS.forEach(s => {
  const addr = resolve(s);
  if (addr === null) { unresolved.push(s.fn); return; }
  Interceptor.attach(addr, {
    onEnter(args) {                           // entrada: exec* não retorna em caso de sucesso
      counts[s.fn] = (counts[s.fn] || 0) + 1;
      if (counts[s.fn] > 500) { if (counts[s.fn] === 501) emit({ category: '_meta', cap_hit: s.fn }); return; }
      const raw = Thread.backtrace(this.context, Backtracer.ACCURATE);
      const bt = raw.map(DebugSymbol.fromAddress);
      const cm = Process.findModuleByAddress(this.returnAddress);
      emit({
        category: 'sink', fn: s.fn,
        data: s.str !== undefined ? rstr(args[s.str]) : null,
        len: s.len !== undefined ? args[s.len].toUInt32() : null,
        argv: s.argv !== undefined ? readArgv(args[s.argv]) : null,
        caller_module: cm ? cm.name : null,
        caller_offset: cm ? this.returnAddress.sub(cm.base).toString() : null,
        target_on_stack: bt.some(f => f.moduleName === mainMod.name),
        bt_modules: bt.map(f => f.moduleName), bt: bt.map(String), bt_depth: raw.length
      });
    }
  });
});
emit({ category: '_meta', unresolved: unresolved, main: mainMod.path });
```

- `target_on_stack` cobre só o binário principal. Para contar bibliotecas do próprio projeto, compare no
  pós-processamento o caminho de cada módulo de `bt_modules` (`Process.findModuleByName(nome).path`) com o
  diretório do binário; bibliotecas do sistema não contam.
- `caller_offset` com símbolos de debug vira linha: `addr2line -f -e ./app 0x<offset>`.
- Sink que não resolve como export: tente `DebugSymbol.fromName(nome)` e confira `.address.isNull()`, ou
  `frida-trace -a MODULO!OFFSET` para função não exportada. O que não resolver fica em `unresolved`.
- Nomes que compartilham endereço (em algumas libc, `memcpy` e `memmove`) são hookados uma vez: credite o
  evento aos dois.
- Para carga dinâmica, acrescente `dlmopen` e `android_dlopen_ext` com `str: 0`; a lista de bibliotecas
  carregadas em execução mostra o que a tabela de imports não mostra.

## Ingestão: o que o alvo recebeu

O ponteiro do buffer é guardado na entrada e lido na saída, quando já foi preenchido e o retorno dá o
tamanho.

```javascript
// ingest.js
function emit(o) { console.log(JSON.stringify(o)); }
function hex(ab) { return Array.from(new Uint8Array(ab), b => ('0' + b.toString(16)).slice(-2)).join(''); }
function txt(ab) { return Array.from(new Uint8Array(ab), b => (b >= 32 && b < 127) ? String.fromCharCode(b) : '.').join(''); }
// buf = índice do argumento com o buffer; o tamanho lido é o retorno
const INGEST = [ { fn: 'read', buf: 1 }, { fn: 'recv', buf: 1 }, { fn: 'recvfrom', buf: 1 }, { fn: 'SSL_read', buf: 1 } ];
const seen = {};
INGEST.forEach(s => {
  const addr = Module.findGlobalExportByName(s.fn);
  if (addr === null) { emit({ category: '_meta', unresolved: s.fn }); return; }
  Interceptor.attach(addr, {
    onEnter(args) { this.buf = args[s.buf]; },
    onLeave(ret) {
      const n = ret.toInt32();
      if (n <= 0) return;
      seen[s.fn] = (seen[s.fn] || 0) + 1;
      if (seen[s.fn] > 2048) { if (seen[s.fn] === 2049) emit({ category: '_meta', cap_hit: s.fn }); return; }
      const ab = this.buf.readByteArray(Math.min(n, 8192));          // teto de 8 KiB por buffer
      const cm = Process.findModuleByAddress(this.returnAddress);
      emit({ category: 'ingest', fn: s.fn, n: n, truncated: n > 8192,
             caller_module: cm ? cm.name : null, text: txt(ab), hex: hex(ab) });
    }
  });
});
```

Outras funções de leitura têm o tamanho em outro lugar e pedem um hook próprio no mesmo molde: `fread`
(buffer no primeiro argumento, retorno em itens), `fgets` (buffer no primeiro, tamanho pelo terminador),
`getline` (ponteiro para o ponteiro do buffer no primeiro, retorno em bytes).

## Correlação entrada → sink

Carregue os dois scripts na mesma sessão (`-l sinks.js -l ingest.js`) e, depois da execução, procure no
log cada trecho de 8 ou mais caracteres imprimíveis do campo `text` dos eventos `ingest` dentro de `data`
e `argv` dos eventos `sink`:

```bash
grep -F '"category":"sink"' run.log | grep -F -- '<trecho recebido>'
```

## Sementes: um arquivo por conteúdo único

```bash
python3 -I - run.log seeds/ <<'EOF'
import sys, json, hashlib, os, re
log, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for line in open(log, errors='replace'):
    m = re.search(r'\{"category":"ingest".*\}', line)
    if not m: continue
    try: ev = json.loads(m.group(0))
    except ValueError: continue
    data = bytes.fromhex(ev['hex'])
    open(os.path.join(out, hashlib.sha256(data).hexdigest()[:16]), 'wb').write(data)
EOF
```

O diretório resultante é o corpus inicial; eventos com `truncated` são entradas cortadas no teto.
