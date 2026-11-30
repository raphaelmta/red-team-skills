# Smart contract: prova em fork local

Abra nos passos 5 a 7 e 10 do fluxo. Os limites (rede pública, leitura, taxa, chaves) estão no corpo da skill, em Regras e limites, e valem para todos os comandos daqui.

## Estado de verificação (2026-11-30)

| Item | Estado |
|---|---|
| Nenhum comando foi executado: `forge`, `anvil` e `solc` não estavam instalados na máquina | **executado**: nenhum |
| `forge test --fork-url` e `--fork-block-number`; `anvil --fork-url` e `--fork-block-number`; `vm.deal`; cache em `~/.foundry/cache/rpc/<chain>/<block>/` | **conferido** na documentação oficial do Foundry, 2026-11-30 |
| `--match-test`, `-vvv`, `vm.prank` (a documentação lida diz que fixa o `msg.sender` da próxima chamada), `vm.startPrank`, `vm.expectRevert`, `--host`, `--port`, `cast call`, `vm.envAddress` | **não verificado**: confira `--help` e a documentação antes de usar |
| Os esboços de Solidity, deste arquivo e de [classes-de-falha.md](classes-de-falha.md) | **não verificado**: não foram compilados |

A documentação lida não informa o endereço nem a porta padrão do `anvil`; confira com `--help` antes de apontar qualquer cliente.

## 1. Preparar o ambiente de teste

Crie o projeto de prova fora do repositório do cliente, para não alterar o que foi entregue. O RPC fica numa variável de ambiente (gate de credencial do endpoint); o bloco é o anotado no passo 5.

```bash
mkdir -p "$ENG/prova-sc" && cd "$ENG/prova-sc"      # ENG = engagements/<id>
export RPC_URL='<endpoint nomeado em "Provas OOB e cloud">'
export BLOCO=<número do bloco anotado>
# Copie o código do alvo em src/ e o teste em test/. Remova ao fim: rm -rf "$ENG/prova-sc"
```

## 2. Controle e prova, em dois comandos separados

O controle roda primeiro e deve passar sem o efeito. O corte é manual: um teste por comando (`--match-test`), para que as leituras ao RPC fiquem dentro do "Limite de taxa" do passo 5; repita o bloco anotado, nunca outro.

```bash
# Controle: caminho honesto, sem a falha
forge test --fork-url "$RPC_URL" --fork-block-number "$BLOCO" --match-test testControle -vvv
```

```bash
# Prova: só depois de o controle passar
forge test --fork-url "$RPC_URL" --fork-block-number "$BLOCO" --match-test testProva -vvv
```

Sem endereço implantado (só fonte), tire `--fork-url` e `--fork-block-number`: o teste implanta o contrato no EVM local. Nada é enviado a rede. Saída que repita a URL do RPC é redigida antes de guardar.

## 3. Modelo de teste: antes, depois e controle

O esboço lê o estado, executa só o que um endereço sem privilégio faz e lê de novo. `vm.deal` dá ether ao atacante de teste (cheatcode listado no registro); o alvo é o endereço do bloco fixo.

```solidity
// Esboço (não verificado). ALVO e ICofre são do contrato em escopo.
import "forge-std/Test.sol";
contract ProvaCofre is Test {
    address constant ALVO = address(0);   // preencha com o endereço nomeado no contrato
    address atacante = address(0xA11CE);  // endereço novo, sem privilégio

    function testControle() public {
        vm.deal(atacante, 1 ether);
        uint256 antes = ALVO.balance;
        vm.prank(atacante);
        ICofre(ALVO).depositar{value: 1 ether}();
        vm.prank(atacante);
        ICofre(ALVO).sacar(); // saque honesto, na conta de teste
        assertEq(ALVO.balance, antes); // sem efeito além do próprio depósito
    }

    function testProva() public {
        vm.deal(atacante, 1 ether);
        uint256 antes = ALVO.balance;
        emit log_named_uint("saldo do alvo antes", antes);
        // ... chamada do atacante da classe, de classes-de-falha.md ...
        emit log_named_uint("saldo do alvo depois", ALVO.balance);
        assertLt(ALVO.balance, antes); // a hipótese: o alvo perdeu mais que o depósito
    }
}
```

Registre no `log.md`: bloco, hash ou versão do código, as duas linhas `log_named_uint`, os cheatcodes usados e o comando exato, sem a URL.

## 4. Fork interativo (opcional)

Para inspecionar estado com um cliente de leitura. O `anvil` sobe o fork local; o RPC real só é lido por ele. O cliente aponta para o endereço local do `anvil` e **nunca** para o RPC real com um comando de escrita.

```bash
anvil --fork-url "$RPC_URL" --fork-block-number "$BLOCO"   # confira --host e --port com --help
# Inverso: encerre o processo (Ctrl+C no terminal, ou kill do PID anotado)
```

Leitura de estado no fork (`cast call`, não verificado) vai para o endereço local. Não use `cast send`, `forge script --broadcast` nem qualquer comando de escrita: o gate de rede pública os proíbe, e a prova está nos testes da seção 2.

## 5. Desmonte (passo 10)

Cada item criado tem o inverso ao lado; todos entram em "Alterações no alvo".

| Criado | Inverso |
|---|---|
| Projeto de prova | `rm -rf "$ENG/prova-sc"` |
| Processo do `anvil` | Encerrar o PID anotado |
| Cache de leituras do RPC, no diretório do bloco usado | `rm -rf ~/.foundry/cache/rpc/<chain>/<block>` (o cache é da máquina: remova só o bloco desta prova) |
| Variáveis de ambiente | `unset RPC_URL BLOCO` |

Depois de rodar o inverso, confira que o diretório sumiu e que não há processo `anvil` ativo; o resultado vai ao registro.
