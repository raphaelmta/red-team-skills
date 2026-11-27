# Trace de funções com -finstrument-functions

Serve à seção 4.5 do `SKILL.md`: o hook em C, como compilar o alvo com ele e como traduzir endereços em
nomes de função. O que registrar e o gate continuam no `SKILL.md`.

Um hook mínimo para `-finstrument-functions`, com um log
por thread. Testado localmente com `gcc`:
```c
/* trace_hook.c */
#include <stdio.h>
#include <unistd.h>
#include <sys/syscall.h>
static __thread FILE *f; static __thread int depth;
__attribute__((no_instrument_function)) static FILE *lf(void){
  if(!f){ char n[64]; snprintf(n,sizeof n,"trace_%ld.log",(long)syscall(SYS_gettid));
          f=fopen(n,"w"); if(f) setvbuf(f,NULL,_IOLBF,0);} return f; }
__attribute__((no_instrument_function)) void __cyg_profile_func_enter(void *fn, void *cs){
  FILE *o=lf(); if(o) fprintf(o,"%*sENTRY %p\n",depth,"",fn); depth++; }
__attribute__((no_instrument_function)) void __cyg_profile_func_exit(void *fn, void *cs){
  depth--; FILE *o=lf(); if(o) fprintf(o,"%*sEXIT  %p\n",depth,"",fn); }
```
Compile o alvo com `-finstrument-functions -g` e linke o hook junto (no build real, acrescente
`trace_hook.c` aos fontes ou ao `LDFLAGS`/libs). Use `-no-pie` para os endereços do log baterem com os do
binário (com PIE, subtraia a base de carga):
```bash
gcc -g -O0 -no-pie -finstrument-functions -o alvo_trace alvo.c trace_hook.c
./alvo_trace <args>             # gera trace_<tid>.log (um por thread)
for a in $(awk '{print $2}' trace_*.log | sort -u); do addr2line -f -e alvo_trace "$a" | head -1; done
```
Se o hook ficar fora do build (biblioteca separada), linke com `-ldl -lpthread` se necessário. Recorde
que as funções do próprio hook precisam de `no_instrument_function`, como acima, para não recursarem.
