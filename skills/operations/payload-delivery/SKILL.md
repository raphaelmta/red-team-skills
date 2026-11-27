---
name: payload-delivery
description: >
  Planeje geração, entrega e validação de payload de teste com vetor de execução já
  provado em CTF ou red team autorizado: listener, formato e limpeza. Amostra suspeita
  vai para malware-analysis; após a sessão use post-exploitation.
---

# Payload Delivery

Planeja a cadeia gerar → escutar → entregar → executar → limpar para obter sessão num host em que já
existe um vetor de execução confirmado. Usa só frameworks públicos de teste; não desenvolve malware
nem técnica cujo propósito seja furtividade fora do escopo, dano ou disseminação.

## Quando usar e quando não usar

**Use** quando já existe vetor de execução num host em escopo (RCE, upload executável, SSH, tarefa) e
falta a sessão: formato do payload, listener, entrega, validação do callback e limpeza. Inclui
replanejar quando um controle (antivírus, egress) barrou a tentativa anterior.

| Situação | Vai para |
|---|---|
| Arquivo suspeito a classificar (o que faz, família, IOCs) | `malware-analysis` |
| Ainda não há vetor de execução, ou falta provar a execução com marcador ou comando inócuo | `web-exploitation`, `php-exploitation` ou a skill que abre o acesso |
| Sessão já obtida: impacto, credenciais, movimento lateral | `post-exploitation` |
| Elevar privilégio no host | `privesc-linux` ou `privesc-windows` |
| O callback não chega por falta de rota entre alvo e atacante | `pivoting-tunneling` |
| Escopo ou regras do exercício indefinidos | `engagement-recon` |
| Nada funcionou e não há próximo passo | `progression` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com o host nos ativos, exploração e envio de artefato em "Técnicas permitidas", e "Persistência e modificações" respondido | Pare: não se gera nem se entrega payload; volte a `engagement-recon` |
| Vetor de execução confirmado, com a request ou o comando que executa (vem da skill anterior) | Pare: volte à skill que abre o acesso |
| Perfil do alvo: SO, arquitetura, interpretadores presentes, egress, AV/EDR | Levante no passo 1, pelo vetor já existente |
| Listener aprovado: IP e porta da máquina de ataque alcançáveis pelo alvo, dentro da janela ("Provas OOB e cloud") | Sem rota: `pivoting-tunneling`. Sem aprovação: pergunte |
| Plano de limpeza escrito antes da entrega: caminho do artefato no alvo, hash, comando de remoção, como encerrar handler e servidor de entrega | Escreva antes; sem plano não entregue |

## Fluxo de decisão

1. **Perfilar o alvo** pelo vetor existente: SO, arquitetura, como o artefato vai executar (upload e execução, interpretador presente, serviço que carrega biblioteca), portas de saída liberadas, AV/EDR.
2. **Precisa de artefato?** Se há interpretador (`bash`, `python`, PowerShell) e o objetivo é só um shell, um comando de shell reversa de uma linha evita gravar arquivo: prefira. Artefato só quando o vetor exige arquivo ou o trabalho pede implante.
3. **Escolher payload, estágio e transporte** (tabela em "Procedimento"). Staged ou stageless e TCP ou HTTPS são decisões separadas.
4. **Escrever o plano de limpeza** e abrir as linhas na tabela de alterações do `log.md`: artefato (caminho, hash), servidor de entrega, handler.
5. **Gerar.** Recurso: [geracao-handler-entrega.md](geracao-handler-entrega.md). Gate: passos 1 a 4 feitos.
6. **Subir o handler antes de executar**, com o mesmo payload, `LHOST` e `LPORT` da geração. Mesmo recurso.
7. **Entregar e executar** pelo vetor já confirmado. Gate: "Persistência e modificações" cobre gravar o arquivo naquele host. Mesmo recurso.
8. **Callback chegou?** Sim: confirme o contexto (usuário, host, privilégio) e vá ao passo 10. Não: diagnostique uma hipótese por vez, nesta ordem: egress bloqueado → `LHOST`/`LPORT` ou payload do handler diferente do gerado → arquitetura → artefato removido por controle.
9. **Bloqueado por controle** (AV apagou, egress negou): registre o controle como resultado. Nova tentativa com outro formato ou transporte só se o contrato inclui teste de eficácia do controle; senão pare aqui.
10. **Limpar**: remover o artefato do alvo e conferir, encerrar o servidor de entrega; encerrar o handler, ou entregá-lo aberto e anotado à skill seguinte.
11. **Registrar o veredito** e passar adiante.

Pedido parcial ("que formato uso?", "monte o handler") executa os passos 1 a 3, ou até o 6, sem tocar o alvo.

## Regras e limites

- **Só host nomeado.** Payload e handler são gerados para um host do contrato; nada é entregue por canal que alcance outros (compartilhamento amplo, e-mail, página pública).
- **Prova de execução não é daqui.** Marcador de upload ou comando inócuo é da skill que achou o vetor; esta skill começa com o vetor provado e não deixa webshell como "entrega".
- **Quem cria remove.** Artefato no alvo, entrada de cache de download, tarefa ou serviço criado para executar, servidor de entrega e handler entram no `log.md` quando criados e saem antes da passagem. Permanência só com motivo e prazo escritos.
- **Sem persistência.** Tarefa agendada, serviço ou chave de inicialização para reexecutar o payload é persistência: exige item nominal em "Persistência e modificações" e é trabalho de `post-exploitation`.
- **Migrar de processo é injeção em processo alheio.** Só com injeção em "Técnicas permitidas"; anote processo de origem e destino. Pode derrubar o processo de destino: não migre para processo de serviço crítico.
- **Evasão mede o controle, não o contorna por contornar.** Sem item no contrato sobre teste de AV/EDR, o bloqueio encerra o ramo. Encoder do gerador não é evasão. Com o item, a mudança é de técnica de carregamento, e o resultado de cada tentativa (bloqueada ou não, por qual produto e versão, em que data) é o achado.
- **Porta e protocolo do listener** são os aprovados; listener exposto além do necessário (todas as interfaces, sem janela) é superfície sua. Encerre ao fim.
- **Pare** quando a sessão basta para a prova, ao primeiro sinal de instabilidade do alvo, ou no fim da janela.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Plano feito, nada entregue (pedido parcial ou gate faltando) | Planejado | `suspeita` para "o vetor dá sessão", com o que falta |
| Artefato entregue ou comando disparado, aguardando ou diagnosticando callback | Em diagnóstico | `em validação` |
| Handler recebeu a conexão e um comando roda no contexto esperado | Sessão obtida | `confirmada`, com usuário, host e privilégio |
| Controle identificado bloqueou (artefato removido, conexão negada), com a evidência do bloqueio | Bloqueado por controle | `descartada` para aquele formato e transporte; o controle entra como resultado positivo |
| Sem callback e nenhuma hipótese do passo 8 confirmada; ferramenta falhou ao gerar; janela acabou | Sem resposta | `inconclusiva`, com as hipóteses já eliminadas |

**Estado de verificação (2026-11-27).** `msfvenom`/`msfconsole`, `impacket-smbserver`, `python3 -m http.server`, `wget` e `socat` conferidos contra `--help` e listagens em 2026-11-26, sem gerar artefato. `não verificado`: nomes stageless e opções de escuta acrescentados em 2026-11-27, Sliver, `certutil`, `pwncat-cs`, callback. Detalhe em [ferramentas-verificacao.md](ferramentas-verificacao.md).

## Procedimento: o que decide

### Payload, estágio e transporte

| Contexto de execução | Formato |
|---|---|
| Interpretador disponível e objetivo é shell | Comando de uma linha, sem artefato |
| Windows, executável | `exe` |
| Windows, carregado por serviço ou aplicação | `dll` |
| Windows com PowerShell e sem gravar executável | script `psh` |
| Linux, executável | `elf` |
| Carregador próprio | `raw` (shellcode) |

- **Staged × stageless é o nome do payload, não o transporte.** No Metasploit a barra separa estágios (`meterpreter/reverse_tcp`: stager pequeno que baixa o resto do handler) e o sublinhado indica artefato completo (`meterpreter_reverse_tcp`). O mesmo vale para `shell/reverse_tcp` e `shell_reverse_tcp`.
- **Escolha stageless** quando a rede é instável, há proxy ou inspeção no caminho, ou o listener é um `nc` simples (staged só fala com o handler do framework). **Staged** só quando o vetor limita o tamanho do que se entrega.
- **TCP × HTTPS** depende do egress observado no passo 1: use a porta e o protocolo que saem. HTTPS atravessa proxy; não é escolha de "parecer normal".
- **Shell simples × implante**: shell cru basta para provar e para CTF; implante (Meterpreter, Sliver) só quando a etapa seguinte precisa de transferência de arquivo, túnel ou token.
- **`LHOST`** é o endereço da interface por onde o alvo alcança a máquina de ataque (em VPN, o da interface de túnel), não o da rede local. Handler e artefato usam exatamente o mesmo payload: staged contra handler stageless não conecta.

### Diagnóstico sem callback

| Hipótese | Como testar sem trocar o resto |
|---|---|
| Egress | Pelo vetor, um pedido simples do alvo à porta do listener (`curl`, `nc -z`, `Test-NetConnection`); nada chega = egress ou rota |
| Parâmetros | Comparar payload, `LHOST` e `LPORT` do artefato com os do handler |
| Arquitetura | Conferir a do processo que executa, não só a do SO |
| Controle | O artefato ainda existe no caminho? Há evento do AV? |

## Critério de saída

- O `log.md` tem: hash do artefato, payload e formato, `LHOST`/`LPORT`, método de entrega, caminho no alvo, horário, e o veredito com estado.
- O servidor de entrega foi encerrado; o handler foi encerrado ou entregue aberto e anotado.
- O artefato foi removido do alvo e a remoção conferida (listar o caminho); permanência registrada com motivo e prazo.
- **Pedido parcial**: basta o plano (perfil, payload, estágio, transporte, limpeza) registrado como planejado; nenhuma linha de alteração aberta.
- Saia antes no fim da janela, em instabilidade do alvo ou quando a sessão já provou o que o contrato pede.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Sessão obtida | `post-exploitation` | Sessão, contexto de usuário, handler aberto anotado, alterações pendentes |
| Sessão de usuário comum e a pergunta é elevar | `privesc-linux` ou `privesc-windows` | O mesmo |
| Sem callback por falta de rota | `pivoting-tunneling` | Teste de egress feito e resultado |
| Bloqueado por controle, sem alternativa no escopo | `report-retest` | Evidência do bloqueio |
| O vetor deixou de executar ou nunca executou | `web-exploitation` ou a skill do vetor | O que foi tentado |
| Trabalho travado | `progression` | Hipóteses eliminadas |

## Recursos

- [geracao-handler-entrega.md](geracao-handler-entrega.md) — abra nos passos 5 a 7 e 10: comandos de geração, handler, entrega, estabilização e remoção, por SO.
- [ferramentas-verificacao.md](ferramentas-verificacao.md) — abra para escolher ferramenta e para o estado de verificação por opção.

## Referências

Consultadas em 2026-11-26.

- [Metasploit, msfvenom](https://docs.metasploit.com/docs/using-metasploit/basics/how-to-use-msfvenom.html)
- [Sliver, documentação](https://sliver.sh/docs)
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
