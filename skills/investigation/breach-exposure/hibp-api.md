# Have I Been Pwned, API v3: chamadas e conferência

Abra antes da primeira consulta do caso e ao montar a chamada. Base: `https://haveibeenpwned.com/api/v3/`. Documentação: `https://haveibeenpwned.com/API/v3`.

## Chamadas usadas

| Uso | Chamada | Observação |
|---|---|---|
| Vazamentos de um e-mail | `GET /breachedaccount/{email}` | Cabeçalhos `hibp-api-key` e `user-agent` (nome genérico do aplicativo, sem dado do caso). Por padrão devolve só o identificador de cada vazamento |
| Metadado completo na mesma chamada | `?truncateResponse=false` | Não exercitado |
| Metadado de um vazamento | `GET /breach/{name}` | Sem chave; não exercitado |
| Catálogo de vazamentos e de tipos de dado | `GET /breaches`, `GET /dataclasses` | Sem chave. Serve para obter data e tipos de dado a partir do identificador, sem enviar nada do alvo |
| Vazamentos de um domínio | `GET /breacheddomain/{domain}` | Domínio não verificado devolve 403. A verificação é conduzida pelo operador |
| Registros de infostealer | Nomes dos endpoints não conferidos | Exigem plano específico; por domínio, só existência e contagem |

Chamadas que não se fazem: busca de pastes e o serviço de verificação de senha.

## Campos de cada vazamento

| Campo | Uso | Estado |
|---|---|---|
| `Name` | Identificador estável; não é o texto para o leitor | visto na conferência |
| `Title`, `BreachDate`, `AddedDate`, `DataClasses` | Título, data do incidente, data de inclusão, tipos de dado | não exercitado |
| `IsVerified`, `IsSensitive`, `IsSpamList`, `IsStealerLog` | Marcadores usados na tabela de gravidade e na regra de vazamento sensível | não exercitado |

"Não exercitado" quer dizer: consta da documentação conhecida, mas não foi visto em resposta nesta conferência. Confirme na documentação antes da primeira consulta do caso; o que não bater vira `não verificado` e lacuna.

## Códigos de resposta

| Código | Leitura | Estado |
|---|---|---|
| 200 | Há vazamentos | executado |
| 404 | A conta não consta em nenhum vazamento | não exercitado; confirme antes de registrar "não consta" |
| 401 | Chave ausente ou inválida: `falhou` | não exercitado |
| 403 | Domínio não verificado (conferido na documentação) ou `user-agent` ausente (não exercitado): `falhou` | ver ao lado |
| 429 | Limite de taxa: espere o `retry-after` e tente uma vez; depois `falhou` | conferido na documentação |

## Conferência da ferramenta sem dado real

Chave de teste `00000000000000000000000000000000` com contas do domínio `hibp-integration-tests.com`. Só isso se usa para conferir a ferramenta.

```bash
curl -s -H 'hibp-api-key: 00000000000000000000000000000000' -H 'user-agent: verificador-de-exposicao' \
  'https://haveibeenpwned.com/api/v3/breachedaccount/account-exists@hibp-integration-tests.com'
```

## Estado de verificação

| Item | Estado | Data |
|---|---|---|
| Chamada de teste acima | executado: HTTP 200, um vazamento devolvido só com `Name` | 2026-11-25 |
| `GET /dataclasses` sem chave | executado: 200 | 2026-11-25 |
| Busca por domínio, infostealer, `truncateResponse`, `/breach/{name}`, 404 | não exercitado | 2026-11-27 |
| Se a busca por domínio devolve vazamentos marcados como sensíveis | não verificado; por isso a regra trata todo marcado como sensível | 2026-11-27 |
| Busca por telefone ou username | não vista na documentação; não se consulta | 2026-11-25 |
| Preço e planos | não vistos | 2026-11-25 |
