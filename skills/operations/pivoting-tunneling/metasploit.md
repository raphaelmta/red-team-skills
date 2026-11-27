# Metasploit: rota, SOCKS e encaminhamento por sessão Meterpreter

Serve ao passo 5 do `SKILL.md` quando já existe sessão Meterpreter. Nada é enviado ao pivô além do que a sessão já tem.

## Rota para os módulos do framework

```
msf6 > use post/multi/manage/autoroute
msf6 > set SESSION <id>
msf6 > set CMD add
msf6 > set SUBNET <rede_em_escopo>
msf6 > set NETMASK <máscara>
msf6 > run
msf6 > route print
```

Com `CMD autoadd` o módulo acrescenta todas as redes que a sessão enxerga, inclusive as que não estão em escopo: use `add` com a rede nomeada. O script antigo `run autoroute -s …` dentro da sessão ainda existe e avisa que foi substituído por este módulo.

Remover:

```
msf6 > route remove <rede> <máscara> <id_da_sessão>
msf6 > route flush          # remove todas
```

## SOCKS para ferramentas externas

```
msf6 > use auxiliary/server/socks_proxy
msf6 > set SRVHOST 127.0.0.1
msf6 > set SRVPORT 1080
msf6 > set VERSION 5
msf6 > run -j
msf6 > jobs
```

`SRVHOST` vem como `0.0.0.0` por padrão: mude para `127.0.0.1`. O proxy usa as rotas acrescentadas acima; sem rota, nada sai pela sessão. Uso com `proxychains4` como em qualquer SOCKS.

Parar: `jobs -k <id>`.

## Uma porta

```
meterpreter > portfwd add -L 127.0.0.1 -l 13389 -p 3389 -r <ip_interno>
meterpreter > portfwd list
meterpreter > portfwd delete -l 13389 -p 3389 -r <ip_interno>
meterpreter > portfwd flush
```

Para o loopback do pivô, `-r 127.0.0.1`. Sem `-L`, a escuta local pode abrir em todas as interfaces da máquina de ataque, conforme a versão: informe sempre.

## Limites

- Só TCP de conexão completa, como qualquer SOCKS. Módulos de varredura do framework (`auxiliary/scanner/portscan/tcp`) usam as rotas direto e respeitam `THREADS`; ajuste ao limite de taxa.
- Tudo depende da sessão: se ela cair, rotas e encaminhamentos somem, e o teste em curso fica sem resposta.
- A sessão Meterpreter em si (processo, eventual persistência do payload) é alteração registrada por quem a abriu.
