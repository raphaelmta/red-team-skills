# DCSync, tickets forjados, trusts e persistência de domínio

Serve aos passos 11 a 13 do `SKILL.md`.

## DCSync

Requer `DS-Replication-Get-Changes` e `DS-Replication-Get-Changes-All` na raiz do domínio. Não altera o DC; extrai segredo, e por isso depende de "Dados e credenciais".

Prova mínima, uma conta nomeada no contrato:

```bash
secretsdump.py -just-dc-user '<conta_autorizada>' corp.local/<user>:'<senha>'@<dc>
# Windows: mimikatz  lsadump::dcsync /domain:corp.local /user:<conta_autorizada>
```

Replicar o `krbtgt` prova o comprometimento do domínio e deixa em suas mãos um segredo que só a rotação dupla invalida: peça só se o contrato disser, e registre a pendência.

Dump completo — irreversível no sentido do contrato (dump completo de base de credenciais), só com item nominal:

```bash
secretsdump.py -just-dc-ntlm corp.local/<user>:'<senha>'@<dc> -outputfile ntds-<id>
```

A saída contém o hash de todos os usuários: cifre em repouso, limite o tempo de guarda ao que o contrato diz e registre o descarte. Para medir qualidade de senhas, o cliente pode preferir fazer a extração ele mesmo.

Se o direito de replicação foi concedido por você (ACE escrita na raiz), remova a ACE logo após a prova; o comando está em [acl-delegation.md](acl-delegation.md).

## Silver e golden ticket

Forjar ticket não altera o domínio, mas o arquivo `.ccache` ou `.kirbi` é credencial: apague ao fim e registre.

```bash
# Silver: chave da conta de serviço ou de máquina; acesso só àquele serviço
ticketer.py -nthash <hash_do_servico> -domain-sid <SID> -domain corp.local -spn 'cifs/<host>.corp.local' <usuario_existente>
# Golden: chave do krbtgt
ticketer.py -aesKey <krbtgt_aes256> -domain-sid <SID> -domain corp.local <usuario_existente>
```

Não executado contra alvo nesta revisão. DCs atualizados validam o PAC com mais rigor (usuário precisa existir, RID coerente) e domínios sem RC4 recusam ticket feito com `-nthash`: use a chave AES e um usuário real, e trate recusa como "sem resposta" até conferir essas duas causas.

O golden ticket raramente acrescenta prova ao DCSync que o tornou possível. Usar o ticket (pass-the-ticket) é de `post-exploitation`.

## Trusts

Leia tipo, direção e atributos antes (comando em [enumeracao.md](enumeracao.md)) e confirme que o domínio vizinho está em "Ativos e contas em escopo": um trust alcançável não é um trust autorizado.

Filho para raiz, na mesma floresta (não há filtragem de SID entre domínios da floresta):

```bash
ticketer.py -aesKey <krbtgt_do_filho_aes256> -domain-sid <SID_do_filho> -domain filho.corp.local \
  -extra-sid <SID_da_raiz>-519 <usuario_existente>
```

`raiseChild.py` automatiza a sequência inteira, incluindo replicar o `krbtgt` do filho e extrair credenciais da raiz. É conveniente e largo: cada extração que ele faz precisa caber em "Dados e credenciais". Prefira os passos manuais quando o contrato autoriza menos que isso.

Entre florestas, a filtragem de SID costuma bloquear o `-extra-sid`. O que resta avaliar por leitura: principais de uma floresta em grupos da outra, e contas com a mesma senha nos dois lados (validar isso é reúso, de `post-exploitation`).

## Persistência de domínio

Só com item nominal em "Persistência e modificações". Cada mecanismo é um acesso real ao domínio do cliente enquanto existir.

| Mecanismo | O que fica | Remoção |
|---|---|---|
| ACE de replicação para conta controlada | Capacidade de DCSync | `dacledit.py -action remove` com os mesmos argumentos da escrita; confira com `-action read` |
| ACE em `AdminSDHolder` | O SDProp recopia a ACE para os grupos protegidos a cada ciclo (cerca de 60 minutos) | Remover a ACE do `AdminSDHolder` **e** dos objetos protegidos para os quais já foi copiada; anote a ACE exata ao criar |
| Golden ticket | Acesso enquanto o `krbtgt` não for rotacionado duas vezes | Não há remoção do seu lado: pendência para o cliente |
| Senha de DSRM, Skeleton Key | Alteram o DC | Não use como prova; registre a possibilidade |

Não plante o que não sabe remover com a conta que terá no fim do engajamento.
