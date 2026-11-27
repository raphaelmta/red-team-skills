# Conferência local de dígitos verificadores

Abra ao conferir um CPF ou CNPJ. Rode localmente; site de validação enviaria o identificador para fora.

Os dois usam módulo 11: soma dos caracteres pelos pesos, resto da divisão por 11, dígito 0 se o resto for menor que 2 e 11 menos o resto nos demais casos. No CNPJ, o valor de cada caractere é o código ASCII menos 48: dígitos valem de 0 a 9 e letras maiúsculas de 17 (A) a 42 (Z). Os dois dígitos verificadores são sempre numéricos. Pontuação é ignorada; letra em CPF e caractere fora de `0-9A-Z` em CNPJ reprovam, em vez de serem descartados.

```python
def dv(base, pesos):
    r = sum((ord(c) - 48) * p for c, p in zip(base, pesos)) % 11
    return "0" if r < 2 else str(11 - r)

def cpf_ok(cpf):
    d = "".join(c for c in cpf if c.isalnum())
    if len(d) != 11 or not (d.isascii() and d.isdigit()) or d == d[0] * 11:
        return False
    d1 = dv(d[:9], range(10, 1, -1))
    return d[9:] == d1 + dv(d[:9] + d1, range(11, 1, -1))

def cnpj_ok(cnpj):
    d = "".join(c for c in cnpj.upper() if c.isalnum())
    if len(d) != 14 or not d.isascii() or not d[12:].isdigit() or d == d[0] * 14:
        return False
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = dv(d[:12], p1)
    return d[12:] == d1 + dv(d[:12] + d1, [6] + p1)

def cnpj_tem_letras(cnpj):
    return any(c.isalpha() for c in cnpj)
```

## Como ler o resultado

| Entrada | Resultado | Ação |
|---|---|---|
| CPF | `cpf_ok` falso | Pare e peça o número correto |
| CNPJ só com dígitos | `cnpj_ok` falso | Pare e peça o número correto |
| CNPJ com letras | `cnpj_ok` verdadeiro | Siga; registre "CNPJ alfanumérico: conferência não verificada" |
| CNPJ com letras | `cnpj_ok` falso | Não pare: registre a lacuna, confirme a grafia com o solicitante e siga com o número como recebido |

## Estado de verificação

| Item | Estado | Data |
|---|---|---|
| `cpf_ok` e `cnpj_ok` com CNPJ numérico | executado: números gerados na hora e não gravados; um CNPJ de companhia aberta | 2026-11-25, 2026-11-27 |
| `cnpj_ok` com letras | executado contra um exemplo público do formato (`12.ABC.345/01DE-35`), que passou | 2026-11-27 |
| Código acima, contra implementação independente | executado: 20.000 CPFs e 40.000 CNPJs (numéricos e com letras) gerados na hora e não gravados; dígito trocado, letra em CPF, tamanho errado e sequência repetida reprovam | 2026-11-27 |
| Regra oficial do CNPJ alfanumérico (valor das letras, data de início da emissão) | não verificado: a documentação da Receita não foi lida nesta revisão | 2026-11-27 |
