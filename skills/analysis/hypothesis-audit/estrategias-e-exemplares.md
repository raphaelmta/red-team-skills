# Estratégias de revisão: direções e exemplares CVE

Perguntas detalhadas de cada estratégia da tabela do `SKILL.md` e casos reais como molde.

Estado (2026-11-27): as descrições dos casos são resumos `não verificado` contra o advisory de cada CVE; confira no registro oficial antes de citar um deles em relatório.

**Direções por estratégia e exemplares** (use o exemplar como molde hipótese → ferramenta → veredito):

- **Geral**: em que confia (entradas, retornos de callees, estado global)? O que ocorre em **cada**
  caminho de erro (vazamento, estado inconsistente, divulgação)? Há conversão implícita ou truncamento? O
  erro é simétrico ao sucesso (alocou e não liberou, travou e não destravou)? O que o chamador teria de
  violar? Exemplos: CVE-2022-0995 (watch_queue): `nr_pages` é checado com o valor original, mas
  `order_base_2(nr_pages)` gera índice de alocação maior se não for potência de 2: valor checado diferente do
  usado. CVE-2022-1016 (nft_do_chain): `struct nft_regs` na pilha não zerada, regras leem memória não
  inicializada; premissa falsa "registradores são definidos antes do uso".
- **Entrada**: formato esperado e efeito de entrada malformada? Tamanhos validados **antes** de
  alocar/copiar? Off-by-one em aritmética de ponteiro? Overflow/truncamento em cálculo de tamanho? Tamanho
  checado é o usado? Exemplo: CVE-2023-0179 (nftables payload): `offset` validado contra o header VLAN, mas
  o `memcpy` o usa relativo aos dados do pacote, outra base.
- **Concorrência**: que estado compartilhado, sob qual lock? Janela entre soltar e readquirir? Check-then-act
  atômico (TOCTOU)? Refcount simétrico? Chamada concorrente consigo mesma? Memory order correta? Exemplo:
  CVE-2022-2602 (io_uring vs unix GC): o GC solta o lock do socket entre scan e close; o io_uring instala
  nova referência ao mesmo arquivo e o GC o fecha: use-after-free.
- **Memória**: quem é dono da alocação, transferência clara? Liberação pareada em todo caminho (erro
  incluso)? Referência sobrevive ao objeto? Falha de alocação deixa inicialização parcial? Exemplo:
  CVE-2024-1086 (nf_tables verdict): erro libera a referência em `nft_verdict_destroy()` e cai num segundo
  destroy no chamador: double-free (bind/unbind assimétrico no erro).
- **Autenticação e privilégio**: bypass por caminho alternativo? Caminho de erro mantém as propriedades do de sucesso?
  Transições validadas? Checagem no objeto certo? Contexto de autorização muda entre checagem e uso? Exemplo:
  CVE-2022-0185: `legacy_parse_param()` alcançável com `CAP_SYS_ADMIN` em user namespace não-init; escopo da
  capability não corresponde ao impacto (heap do kernel). Premissa falsa: "CAP_SYS_ADMIN implica confiável". Em aplicação web: "se o handler confere só que há sessão, e não que o
  objeto pertence ao usuário da sessão, o ID de outro usuário devolve os dados dele" → regra para handler que
  busca por ID sem filtro de dono.
- **Cripto**: algoritmo adequado (MD5 para integridade, ECB para cifrar)? Chave zerada após uso? Comparação
  em tempo constante? RNG apropriado (PRNG × CSPRNG)? IV/nonce único (reuso no GCM)? Padding oracle (CBC)?
  Exemplo: `memcmp(stored_hash, computed_hash, 32)` curto-circuita; hipótese "se não é em tempo constante, há
  oráculo de timing" → regra Semgrep para `memcmp` sobre hash/chave/token; correção `CRYPTO_memcmp()`.
- **Aliasing**: a otimização assume memória aliasada gravável? Quem é dono das páginas? Origem somente-leitura
  (page cache, mapeamento) tratada como gravável? `src = dst` contorna copy-on-write? Páginas compartilhadas
  com outro processo? Exemplos: CVE-2026-31431 (CopyFail): `algif_aead.c` faz `req->src = req->dst`; com
  páginas de `splice()` isso aliasa o page cache em scatterlist gravável e `authencesn` escreve 4 bytes de
  scratch por ele. CVE-2026-43284 + CVE-2026-43500 (DirtyFrag): mesmo padrão em xfrm-ESP e AF_RXRPC (membro
  `frag` do `sk_buff`). Três subsistemas, uma classe: uma varredura de "página do page cache aliasada em
  buffer gravável" acharia os três.
- **Inteiros**: overflow na multiplicação que dimensiona a alocação? Truncamento ao estreitar o tipo? Comparação
  com sinal antes de uso sem sinal? Modele no Z3 (recurso de menu de ferramentas).
