# Corpus e dicionário

Serve ao passo 5 do `SKILL.md`. O gate (corpus roda sem crash imediato e exercita o caminho feliz) fica
no `SKILL.md`.

## De onde tirar as sementes

Em ordem de valor:

1. **Do domínio**: arquivos de exemplo, casos de teste do projeto, tráfego real capturado. Para um
   serviço em execução sem amostras, a colheita por hooks de leitura é de `frida-instrumentation`.
2. **Escritas à mão**, quando não há amostra: uma entrada válida mínima por variante do formato e por
   comando do protocolo, mais os casos de fronteira (vazia, um byte, tamanhos no limite de campos de
   comprimento).
3. **Do binário**, quando não há fonte: `strings alvo` para palavras-chave de protocolo, extensões e
   delimitadores. Se a entrada é do tipo `COMANDO:DADOS`, uma semente por comando achado.

Poucas sementes pequenas e válidas rendem mais do que muitas grandes. Entrada aleatória só serve quando o
alvo não tem formato.

## Minimizar

```bash
afl-cmin -i seeds -o seeds_min -- ./alvo @@          # reduz o conjunto preservando cobertura
afl-tmin -i seed_grande -o seed_menor -- ./alvo @@   # reduz uma entrada
./fuzz_alvo -merge=1 corpus_min corpus_velho         # libFuzzer
```

## Dicionário

Arquivo no formato AFL, `nome="valor"`, uma entrada por linha, com os tokens que o parser compara:
constantes mágicas, palavras de protocolo, chaves de `switch`, literais de formato. Tire-os do fonte ou
das strings do binário.

```bash
afl-fuzz -x tokens.dict ...      # AFL++
./fuzz_alvo -dict=tokens.dict    # libFuzzer
```

Sem dicionário, rode sem ele e ligue o CmpLog.

## Registrar

Origem do corpus, número de sementes depois de minimizar, dicionário usado e de onde saíram os tokens.
