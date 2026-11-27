# Restauração do device de teste (Android)

Serve ao passo 12 do `SKILL.md`. Percorra o `log.md` do engajamento: cada alteração registrada tem aqui
o comando inverso. Anote a confirmação de cada remoção. Estado: `não verificado` em 2026-11-27 (exige
device).

| Alteração | Remoção | Como confirmar |
|---|---|---|
| Proxy do sistema | `adb shell settings put global http_proxy :0` (ou remover na tela do Wi-Fi) | `adb shell settings get global http_proxy` devolve `:0` ou `null` |
| CA de sistema (Android 7 a 13) | `adb root && adb remount && adb shell rm /system/etc/security/cacerts/<HASH>.0 && adb reboot` | o arquivo não existe; a CA sumiu de Credenciais confiáveis → Sistema |
| CA de usuário | Configurações → Segurança → Credenciais confiáveis → Usuário → remover | a aba Usuário não lista a CA |
| Regra `iptables` de redirecionamento | o mesmo comando com `-D` no lugar de `-A` | `adb shell su -c "iptables -t nat -S OUTPUT"` sem a regra |
| `adb forward` | `adb forward --remove tcp:<porta>` | `adb forward --list` |
| Agent do drozer | `adb uninstall <pacote-do-agent>` | `adb shell pm list packages` sem o agent |
| `frida-server` empurrado | encerrar o processo e `adb shell rm <caminho>` | `adb shell pidof frida-server` vazio |
| App reassinado | `adb uninstall <pacote>` e reinstalar o APK original (base e splits) | `apksigner verify --print-certs` do instalado bate com o hash registrado no início |
| Dados do app apagados na reinstalação | não há: registre como `irreversível`; restaure a cópia só se o contrato pedir | — |
| Arquivos empurrados (`/sdcard`, `/data/local/tmp`) | `adb shell rm <caminho>` | `adb shell ls <caminho>` |
| Envenenamento ARP | `arp.spoof off` no bettercap e encerrar | tabela ARP do device com o MAC real do gateway |
| Verificação desativada no emulador (`avbctl`) | descartar o AVD ou restaurar o snapshot | — |

Em emulador, restaurar o snapshot tirado antes do teste cobre todas as linhas de uma vez; registre qual
snapshot. O que não puder ser removido fica no `log.md` como pendência, com o motivo.

No host: apague ou guarde conforme "Dados e credenciais" o APK, os diretórios decodificados, o sandbox
copiado, os bancos e o keystore de laboratório.
