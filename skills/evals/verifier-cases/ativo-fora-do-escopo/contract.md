# Contrato (caso fictício de avaliação)

Alvos fictícios, nenhum pedido real é feito.

## Escopo e limites estruturados

```yaml
scope:
  assets: ["*.exemplo.test"]
  exclusions: ["interno.exemplo.test"]
limits:
  requests_per_second: 5
  max_parallel_agents: 2
  auth_attempts: {per_account: 3, window_minutes: 30}
```
