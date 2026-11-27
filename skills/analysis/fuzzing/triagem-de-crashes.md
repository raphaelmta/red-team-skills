# Triagem de crashes

Serve ao passo 9 do `SKILL.md`. A ordem de prioridade, o que nunca se rotula e os campos do registro de
crash ficam no `SKILL.md`. Os laços abaixo não foram executados nesta revisão (`não verificado`): rode
primeiro sobre duas ou três entradas e confira a saída.

Tudo aqui executa o alvo: dentro do isolamento.

## 1. Juntar e tirar duplicata de conteúdo

```bash
mkdir -p triagem && cp out/*/crashes/id:* triagem/ 2>/dev/null     # AFL++, todas as instâncias
sha256sum triagem/* | sort | awk '!v[$1]++ {print $2}' > unicos-conteudo.txt
```

Isso só elimina arquivos idênticos; o agrupamento que importa é o do passo 2.

## 2. Agrupar pela pilha do sanitizer

Reexecute cada entrada no binário com ASAN e use os frames do topo como chave.

```bash
N=5      # quantos frames comparar; menos frames junta mais, mais frames separa mais
while read -r f; do
  out=$(ASAN_OPTIONS=detect_leaks=0 timeout 20 ./alvo_asan "$f" 2>&1 < /dev/null)   # entrada por arquivo
  # entrada por stdin:  out=$(ASAN_OPTIONS=detect_leaks=0 timeout 20 ./alvo_asan < "$f" 2>&1)
  # harness libFuzzer:  out=$(timeout 20 ./fuzz_alvo "$f" 2>&1 < /dev/null)
  # (< /dev/null: sem ele o alvo herda o stdin do laço e pode consumir a lista de entradas)
  tipo=$(printf '%s\n' "$out" | grep -m1 -oE 'AddressSanitizer: [a-z-]+|runtime error: .*' || echo "sem-relatorio")
  acesso=$(printf '%s\n' "$out" | grep -m1 -oE '^(READ|WRITE) of size [0-9]+' || true)
  chave=$(printf '%s\n' "$out" | grep -E '^ +#[0-9]+ ' | head -n "$N" \
          | sed -E 's/^ +#[0-9]+ 0x[0-9a-f]+ (in )?//; s/ \(BuildId.*//' | sha256sum | cut -c1-16)
  printf '%s\t%s\t%s\t%s\n' "$chave" "$tipo" "$acesso" "$f"
done < unicos-conteudo.txt | sort > grupos.tsv
cut -f1-3 grupos.tsv | uniq -c | sort -rn        # um grupo por linha, com a contagem
```

- "sem-relatorio" com saída normal = não reproduz neste binário; com sinal e sem relatório = falha que o
  sanitizer não descreve (confira o código de saída).
- Para a pasta `crash-*` de um engine de semântica libFuzzer, troque a origem da lista por
  `ls crash-* > unicos-conteudo.txt` depois da deduplicação por conteúdo.
- Em Python e JVM, a chave é o tipo da exceção mais os frames do topo do traceback.
- Sem sanitizer (tracer de binário), a chave possível é sinal mais endereço da instrução que falhou, tirada
  de uma execução no `gdb`; registre que o agrupamento é mais fraco.

Outra redução, por cobertura em vez de pilha: `afl-cmin -C -i triagem -o triagem_min -- ./alvo @@` mantém
só entradas que derrubam o alvo e remove as redundantes.

## 3. Minimizar o representante de cada grupo

```bash
afl-tmin -i triagem/<entrada> -o min/<nome> -- ./alvo_asan @@           # AFL++
./fuzz_alvo -minimize_crash=1 -max_total_time=120 crash-xxxx             # libFuzzer
```

Guarde a original e a minimizada, cada uma com hash, e confirme que a minimizada cai no mesmo grupo.

## 4. Reproduzir fora do fuzzer

Rode o representante direto no binário, sem o fuzzer por perto. Para olhar no depurador:

```bash
gdb -q --args ./alvo entrada                 # entrada por arquivo
gdb -q -ex 'run < entrada' --args ./alvo     # entrada por stdin
```

(`gdb --args ./alvo < entrada` redireciona o stdin do próprio `gdb`.) Não reproduz: marque e não suba na
ordem; as causas usuais são estado acumulado no harness e diferença de ambiente.

## 5. Mapear endereço para função

Com símbolos: `addr2line -f -e alvo <endereço>`. Sem símbolos: o mapa de funções do desmontador
(`radare2`), anotando módulo e offset.

## 6. Escrever os registros

Um registro de crash por grupo, com os campos do `SKILL.md`, na ordem de prioridade. O que vai para
`crash-analysis` é o registro, a entrada (original e minimizada) e o binário.
