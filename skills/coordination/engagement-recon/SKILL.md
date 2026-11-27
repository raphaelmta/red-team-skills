---
name: engagement-recon
description: >
  Prepare o início de um pentest autorizado quando ainda faltam escopo, caminho de
  rede, mapa inicial ou modelo de ameaças. Não acione para uma técnica já definida
  em ativos autorizados: reúso de credencial vai para post-exploitation, spraying
  de domínio para active-directory e trabalho travado para progression.
---

# Preparação, reconhecimento e modelagem de ameaças

O resultado desta skill é um mapa inicial de ativos e hipóteses priorizadas, com
limites de execução explícitos. O agente executa as ferramentas no ambiente onde elas estão
instaladas (a própria máquina, ou o que `docs/environment.md` indicar), registra evidência no formato de `docs/engagement-contract.md` e
entrega o mapa à skill técnica adequada.

## Quando usar e quando não usar

**Use** no início de um engajamento técnico autorizado, quando ainda falta pelo menos um destes: contrato preenchido, caminho de rede do Kali até o alvo, mapa inicial de ativos ou hipóteses priorizadas.

| Não use quando | Vai para |
|---|---|
| A técnica já está definida em ativo autorizado e mapeado | A skill da técnica (`web-exploitation`, `web-api-authorization`, `active-directory`…) |
| Há credencial obtida e a pergunta é onde reusá-la | `post-exploitation` |
| O pedido é password spraying de domínio | `active-directory` |
| A enumeração já foi feita e o trabalho travou | `progression` |
| Produto e versão já são conhecidos e falta escolher a CVE | `cve-watch` |
| O alvo é pessoa ou empresa, não infraestrutura | `investigation-intake` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Autorização e objetivo do engajamento (em CTF, o regulamento da plataforma e o alvo da máquina) | Pare e peça: sem autorização não há primeira requisição |
| Campos de `docs/engagement-contract.md`: ativos, exclusões, janela, limites, contato, condições de parada | Registre a lacuna e peça o campo; siga só com passos que já cabem no escopo conhecido (seção 1) |
| Identificador do alvo (IP, domínio, aplicação ou OVA do lab) | Peça; não descubra alvo varrendo fora do escopo |
| Ambiente de execução com as ferramentas da seção 3 e rota de rede até o alvo (seção 2) | Peça ao operador; sem ele, faça só o preparo documental (seções 1 e 4) |

## 1. Antes da primeira requisição

1. Preencha objetivo, ativos, exclusões, janela, limites de taxa e autenticação,
   dados permitidos, contato e condições de parada em `docs/engagement-contract.md`.
2. Diferencie claramente laboratório/CTF de ambiente de cliente. Não extrapole o
   regulamento do CTF para terceiros ou serviços alcançados por pivot/SSRF.
3. Se um campo essencial à ação estiver indefinido, registre a lacuna. Continue
   apenas com passos que já caibam no escopo conhecido.
4. Abra um inventário de hosts, interfaces, serviços, tecnologias, credenciais de
   teste e hipóteses; cada atualização tem horário e fonte.

## 2. Caminho de rede até o alvo

Vale para qualquer máquina de ataque: um Kali local, uma VM, um contêiner ou outro
Linux. Se o projeto tem `docs/environment.md`, ele diz onde as ferramentas rodam
aqui e quais atalhos existem para VPN e laboratório; sem esse arquivo, as
ferramentas rodam na própria máquina e as checagens abaixo bastam.

| Cenário | Pré-checagem | Próximo passo |
|---|---|---|
| Alvo atrás de VPN (plataforma de CTF, cliente) | A VPN autorizada está de pé: interface `tun`/`wg` com IP e `ip route get <alvo>` saindo por ela | Subir somente o perfil autorizado; uma VPN por vez |
| Alvo público em escopo | Sem VPN por padrão; `curl -s ifconfig.me` mostra a origem | Confirmar que essa origem é permitida pelo contrato |
| Laboratório local ou rede isolada (VM importada, rede interna) | A máquina de ataque tem interface no mesmo segmento do alvo | Descobrir o alvo só dentro desse segmento |

Antes de usar shell reversa, confirme que o alvo alcança o IP escolhido como
`LHOST` (o da interface que fala com o alvo). Se a máquina de ataque é controlada
à distância, não confunda o IP de administração dela com `LHOST`.

## 3. Reconhecimento em camadas

Comece por dados já fornecidos e observação passiva; depois faça enumeração ativa
limitada pelo contrato. Registre também resultados negativos e limitações de rede.

1. **Identidade do ativo:** IP, hostname, domínio, ambiente e responsável em escopo.
2. **Superfície:** portas/serviços e versões observadas; para web, caminhos, vhosts,
   endpoints, autenticação e funções expostas; para domínio, controladores e trusts.
3. **Contexto:** tecnologia, configuração aparente e privilégios disponíveis.
4. **Confiança:** diferencie banner observado, versão inferida e versão confirmada.
5. **Mudança de contexto:** nova credencial, host ou interface exige uma nova
   enumeração **restrita ao que esse contexto abriu**, sem refazer scans iguais.

Use `nmap`, `curl`, `whatweb`, `dig` e ferramentas da skill específica conforme
o alvo. Verifique opções na versão instalada antes de executar um comando
invasivo. Fuzzing e brute force são último recurso e seguem os
limites do contrato.

## 4. Modelagem de ameaças

Para cada ativo, anote: valor para o objetivo, entrada controlável, fronteira de
confiança, identidade exigida, controle observado, impacto possível e incerteza.
Priorize uma hipótese pelo **caminho plausível e pela prova segura disponível**,
não só pela severidade de uma CVE ou pelo número de ferramentas que a mencionam.

```text
Ativo: <host/app>
Superfície observada: <serviço, porta, endpoint>
Identidade atual: <anônimo, usuário de teste, foothold>
Hipótese: <entrada -> controle -> efeito possível>
Evidência inicial: <comando/saída, horário>
Teste mínimo permitido: <uma ação e limite>
Critério de parada: <sucesso, falha, lockout, instabilidade>
Próxima skill: <nome e por quê>
```

## 5. Critério de saída

A skill termina quando existem, registrados no formato de `docs/engagement-contract.md`:

- o contrato preenchido, ou a lacuna anotada campo a campo;
- o caminho de rede confirmado (cenário da seção 2, rota e IP do Kali usados);
- o inventário de ativos, com horário e fonte por entrada;
- o bloco da seção 4 preenchido para cada hipótese priorizada;
- um veredito:
  - **Pronto para validação:** ativo em escopo, hipótese concreta, evidência inicial,
    teste mínimo e limite definidos.
  - **Superfície mapeada, sem hipótese:** inventário preservado, modelagem ainda aberta.
  - **Bloqueado por escopo:** o ativo ou técnica indefinidos não foram testados; a
    decisão está registrada.

## 6. Próxima skill

- **Pronto para validação:** `cve-watch` (produto e versão conhecidos),
  `web-exploitation`, `web-api-authorization`, `active-directory` ou outra skill
  específica do serviço. Entregue o registro, o inventário e os limites restantes.
- **Superfície mapeada, sem hipótese:** volte à modelagem (seção 4); `progression`
  ajuda quando a enumeração já foi suficiente e o próximo passo não está claro.
- **Bloqueado por escopo:** nenhuma; peça esclarecimento sobre o limite concreto.

## Referências

- `docs/environment.md` (opcional) — onde as ferramentas rodam e atalhos de rede nesta instalação.
- `docs/engagement-contract.md` — regras de abordagem e evidência.
- `docs/skill-routing.md` — escolha e passagem entre disciplinas.

> **Estado de verificação (2026-11-26).** `conferido` (opções batem com `--help`, sem execução contra alvo) em Kali Rolling: `nmap` 7.991, `curl` 8.22.0 (`-s`), `whatweb` 0.6.4, `dig` 9.20.30, `ip` (iproute2 7.3.0; `ip route get`). `não verificado`: o serviço externo `ifconfig.me` e qualquer resultado contra alvo. Em outro sistema ou versão, confira `--help` antes de usar.
