# Smart contract: classes de falha

Abra no passo 3 do fluxo, na classe da função. Cada bloco traz o sinal no código, a hipótese e o que o teste de [prova-em-fork.md](prova-em-fork.md) mede. Os trechos de Solidity são esboços escritos para esta skill e **não verificados** (nenhum compilador estava instalado em 2026-11-30); ajuste nomes e tipos ao contrato real. A prova obedece aos gates do corpo da skill, no passo 7 do fluxo.

## Reentrância

- **Sinal:** chamada externa (`call`, `transfer`, `send`, chamada a outro contrato, retorno de token com gancho) antes de a variável de saldo ou de estado ser atualizada; função sem trava de reentrância.
- **Hipótese:** "se um contrato atacante chama `sacar` e, ao receber ether, chama `sacar` de novo antes de o saldo zerar, o saldo do cofre cai mais que o depósito do atacante".
- **Mede:** saldo do cofre e do atacante antes e depois; o controle é um saque normal sem o contrato atacante.
- **Variantes:** reentrância entre funções (a segunda lê o estado que a primeira ainda não atualizou), entre contratos e por gancho de token. A ordem verificar-efeito-interação está na documentação do Solidity citada em Referências.

```solidity
// Esboço do atacante (não verificado). O contrato alvo e a interface são do teste.
interface ICofre { function depositar() external payable; function sacar() external; }
contract Atacante {
    ICofre immutable cofre;
    uint256 public voltas;
    constructor(address c) { cofre = ICofre(c); }
    function atacar() external payable { cofre.depositar{value: msg.value}(); cofre.sacar(); }
    receive() external payable { if (voltas < 3 && address(cofre).balance >= msg.value) { voltas++; cofre.sacar(); } }
}
```

O `voltas < 3` é o corte da própria prova: ela mostra o mecanismo sem esvaziar o saldo do fork. Mudar esse número é decisão registrada.

## Controle de acesso

- **Sinal:** função que muda dono, parâmetro, implementação ou envia fundos sem modificador; `initialize` chamável por qualquer um; autorização por `tx.origin`; papel concedido sem checar quem concede.
- **Hipótese:** "um endereço sem papel chama `F` e o dono (ou o parâmetro) passa de A para B".
- **Mede:** valor da variável de papel ou parâmetro antes e depois, lida por função de leitura; o controle é a mesma chamada falhando para o endereço sem papel quando a função tem proteção equivalente.
- **`tx.origin`:** a prova é um contrato intermediário que o dono é levado a chamar; no fork, o teste faz o dono de teste chamar o intermediário. O motivo está na documentação citada em Referências.

## Contabilidade

- **Sinal:** divisão inteira em cálculo de ações ou juros; saldo guardado em variável e também lido de `balanceOf`; token com taxa na transferência; total de ações zerado ou muito pequeno; arredondamento a favor do usuário.
- **Hipótese em forma de invariante:** "a soma dos saldos internos é igual ao total registrado" ou "o valor por ação nunca diminui depois de um depósito". A hipótese é a violação, com os números do teste.
- **Mede:** invariante antes, depois, e o ganho do atacante contra a perda dos outros depositantes de teste.
- **Variante comum:** o primeiro depositante e uma doação direta ao contrato mudam o preço da ação para quem entra depois. Contas de depositantes de teste são endereços novos do fork.

## Oráculos e preço

- **Sinal:** preço lido da reserva de um par de liquidez no mesmo bloco; preço sem verificar atualização nem intervalo; mesma fonte usada para emprestar e para liquidar.
- **Hipótese:** "uma troca grande no par, no mesmo bloco, move o preço lido por `F` e permite emprestar mais que a garantia".
- **Mede:** preço que o contrato lê antes e depois da troca no fork; valor emprestado contra a garantia. O par, o token e o oráculo são lidos do bloco fixo e simulados no fork; nada é testado na implantação real.
- **Controle:** o mesmo empréstimo sem a troca, com a recusa esperada.

## Assinaturas

- **Sinal:** função que aceita assinatura e executa uma ação; sem nonce guardado como usado; sem identificador da rede e do contrato no que se assina; mensagem sem o destinatário ou o valor.
- **Hipótese:** "a mesma assinatura válida, apresentada duas vezes (ou em outro contrato), executa a ação duas vezes".
- **Mede:** efeito da primeira e da segunda chamada, com a mesma assinatura gerada por chave de teste do próprio teste. O padrão EIP-712 descreve o domínio e diz que não traz proteção contra repetição: ela é da aplicação (Referências).
- **Chave:** a chave que assina é gerada para o teste; assinatura de usuário real não se usa.

## Upgrade e proxy

- **Sinal:** `initialize` sem trava de inicialização única; implementação sem `_disableInitializers` no construtor; `delegatecall` ou `selfdestruct` na implementação; variáveis de estado reordenadas entre versões; `delegatecall` para endereço escolhido por quem chama.
- **Hipótese:** "um endereço sem papel chama `initialize` na implementação (ou no proxy) e passa a ser dono".
- **Mede:** dono antes e depois, lido no proxy. O guia citado em Referências lista cada um desses pontos como risco; a prova mostra se existe no contrato em escopo.
- **Layout:** compare a ordem e o tipo das variáveis entre a versão implantada e a nova; diferença é achado de configuração, e a prova é a leitura de um valor trocado de lugar após a atualização simulada no fork.

## Aritmética

- **Sinal:** bloco `unchecked`, conversão para tipo menor, divisão antes da multiplicação, compilador anterior ao 0.8.
- **Hipótese:** "a entrada V estoura (ou trunca) e o saldo calculado passa de A para B".
- **Mede:** valor calculado com a entrada V e com um valor honesto. Nas versões 0.8 em diante, o estouro fora de `unchecked` reverte; o ponto de risco é o bloco explícito (documentação citada em Referências).
