# Privilégios do token: prova por privilégio

Serve ao passo 3 do `SKILL.md`. A carga de prova é sempre:

```cmd
cmd /c whoami /all > C:\Users\Public\pt-<id>\prova.txt
```

## SeImpersonate / SeAssignPrimaryToken

As ferramentas desta família fazem um serviço de SYSTEM autenticar num ponto controlado pelo seu processo e personificam o token recebido. Não alteram configuração; deixam o binário enviado e o arquivo de prova.

```cmd
GodPotato.exe -cmd "cmd /c whoami /all > C:\Users\Public\pt-<id>\prova.txt"
PrintSpoofer.exe -c "cmd /c whoami /all > C:\Users\Public\pt-<id>\prova.txt"
type C:\Users\Public\pt-<id>\prova.txt
```

Escolha por build, segundo a documentação de cada projeto em 2026-11-27 (faixas não verificadas em laboratório):

| Ferramenta | Depende de | Onde costuma funcionar |
|---|---|---|
| GodPotato | DCOM/RPC local, .NET no host | Windows 8 a 11, Server 2012 a 2022 |
| PrintSpoofer | Serviço Spooler em execução | Windows 10, Server 2016 e 2019 |
| JuicyPotato | CLSID válido para a build | Até Windows 10 1803 e Server 2016; não funciona de 1809 / Server 2019 em diante |
| RoguePotato, SharpEfsPotato, PrintNotifyPotato | Variações de coerção | Quando Spooler está parado ou a build fechou a técnica anterior |

Para Server 2025 e builds recentes do Windows 11, confira o README do projeto antes: a tabela pode estar atrás.

Falha de uma ferramenta é "sem resposta" para o privilégio. Antes de descartar: o serviço de que ela depende está ativo (`sc query Spooler`)? a versão do .NET confere? o antivírus removeu o binário?

## SeBackupPrivilege

Prova por leitura em modo de backup de um diretório que a ACL nega, sem copiar nada:

```cmd
dir C:\Windows\System32\config
:: esperado: acesso negado
robocopy /b /l C:\Windows\System32\config C:\Users\Public\pt-<id>\nao-criado /njh /njs
:: /l só lista; com o privilégio, a listagem dos arquivos aparece
```

Não verificado em laboratório nesta revisão. As hives em uso (`SAM`, `SYSTEM`, `SECURITY`, `SOFTWARE`) ficam abertas pelo sistema com acesso exclusivo: `robocopy /b` não as copia, e a falha não descarta o privilégio. Extraí-las (`reg save`, cópia de sombra) e processá-las é coleta de credenciais: `post-exploitation`, com o gate de "Dados e credenciais". A hive `SOFTWARE` também pode guardar senha (logon automático em `Winlogon`).

## SeRestorePrivilege e SeTakeOwnershipPrivilege

Dão escrita onde a ACL nega. Disparar é alterar: vale o gate, com original anotado.

```cmd
icacls "<objeto>" /save C:\Users\Public\pt-<id>\acl-orig.txt        :: ACL e dono antes
takeown /f "<objeto>"
icacls "<objeto>" /grant "%USERNAME%":F
:: inverso:
icacls "<pasta_pai>" /restore C:\Users\Public\pt-<id>\acl-orig.txt
icacls "<objeto>" /setowner "<dono_original>"
```

A partir da escrita, o vetor passa a ser o do objeto (binário de serviço, script de tarefa), em [vetores-servicos-tarefas.md](vetores-servicos-tarefas.md). `/restore` recebe a pasta pai do objeto salvo; devolver a posse a `TrustedInstaller` (`NT SERVICE\TrustedInstaller`) pode exigir o mesmo privilégio que você usou.

## SeDebugPrivilege

Permite abrir qualquer processo. A prova é obter um handle de um processo de SYSTEM, ou criar um processo filho dele. Despejar a memória do LSASS com esse privilégio é coleta de credenciais: `post-exploitation`.

Sem ferramenta própria para a prova, registre o privilégio `Enabled` como pré-condição presente e entregue a `post-exploitation`, que tem o gate de coleta.

## SeLoadDriverPrivilege

Carregar um driver vulnerável assinado dá execução em kernel. Altera o kernel em execução, grava chave de serviço e pode derrubar o host: trate como exploit de CVE, com o gate de [exploits-cve.md](exploits-cve.md). Sem o gate, o privilégio presente é o resultado.
