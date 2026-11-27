# Contrato de engajamento e evidência

Preencha este contrato antes de executar ações no alvo. Em CTF, o regulamento da plataforma e o alvo da máquina fazem o papel de autorização. Um campo desconhecido não autoriza ampliar o teste: registre a lacuna e continue somente com ações já cobertas.

## Regras de abordagem

| Campo | Valor do engajamento |
|---|---|
| Identificador e objetivo | `<id e objetivo mensurável>` |
| Ativos e contas em escopo | `<IPs, domínios, aplicações, usuários de teste>` |
| Exclusões e terceiros | `<alvos proibidos e dependências fora do escopo>` |
| Janela e fuso | `<início, fim, fuso>` |
| Modalidade | `<CTF/lab, pentest, red team>` |
| Técnicas permitidas | `<enumeração, fuzzing, autenticação, exploração, persistência etc.>` |
| Limite de taxa | `<requisições/segundo, threads, horário de scans>` |
| Tentativas de autenticação | `<contas permitidas, máximo por conta/janela, margem de lockout>` |
| Dados e credenciais | `<o que pode ser lido, armazenado e por quanto tempo; cifragem e descarte>` |
| Persistência e modificações | `<permitidas? quais? plano de rollback>` |
| Provas OOB e cloud | `<listener aprovado; endpoints internos/metadata em escopo?>` |
| Contato de deconfliction | `<canal e responsável>` |
| Condições de parada | `<lockout, instabilidade, acesso a terceiro, objetivo atingido, horário>` |
| Relatório e reteste | `<destino, prazo, regra de severidade, janela de reteste>` |

**Regra de execução:** antes de uma ação, confirme alvo, técnica, janela e limite aplicáveis. Se a ação puder afetar contas, disponibilidade, dados ou configuração, use o menor experimento que responde à hipótese. Pare no limite acordado, no primeiro sinal de instabilidade ou quando a prova já for suficiente. Registre a decisão e o rollback.

## Registro de evidência por hipótese

Use uma entrada por hipótese. Não transforme um sinal de scanner em vulnerabilidade confirmada sem validação.

```text
ID / hipótese:
Alvo e por que está no escopo:
Fonte da hipótese (scan, código, CVE, observação):
Estado: suspeita | em validação | confirmada | descartada | inconclusiva
Horário e fuso:
Ação / comando / pedido HTTP (dados sensíveis redigidos):
Saída relevante / caminho do artefato / hash:
Observado (fato diretamente visto):
Inferido (explicação provável e sua base):
Desconhecido / limite da prova:
Impacto demonstrado, sem extrapolar:
Artefatos criados ou alterações no alvo:
Rollback e confirmação da restauração:
Próximo teste ou skill responsável:
```

**Passagem entre skills:** entregue o registro, o inventário de ativos e os limites restantes. A skill seguinte não repete enumeração já concluída e não herda uma hipótese como fato. Ao chegar ao relatório, cada achado confirmado deve apontar para as entradas e artefatos que sustentam seus passos e impacto.
