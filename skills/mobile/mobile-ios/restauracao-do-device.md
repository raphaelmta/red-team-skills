# Restauração do device de teste (iOS)

Serve ao passo 12 do `SKILL.md`. Percorra o `log.md` do engajamento: cada alteração registrada tem aqui
a remoção. Anote a confirmação de cada uma. Estado: `não verificado` em 2026-11-27 (exige device).

| Alteração | Remoção | Como confirmar |
|---|---|---|
| Confiança total da CA | Ajustes → Geral → Sobre → Ajustes de Confiança de Certificados → desativar | a chave da CA está desligada |
| Perfil da CA | Ajustes → Geral → VPN e Gerenciamento de Dispositivos → o perfil → Remover | o perfil não aparece na lista |
| Proxy do Wi-Fi | Ajustes → Wi-Fi → a rede → Configurar Proxy → Desativado | Safari navega sem o proxy do host ligado |
| Perfil de VPN ou rede de laboratório | remover o perfil; esquecer a rede | não constam em Ajustes |
| App reassinado com gadget | apagar o app e reinstalar o original pela via de distribuição do engajamento | bundle instalado sem `FridaGadget.dylib`; versão e assinatura originais |
| Dados do app apagados ao reinstalar | não há: registre como `irreversível`; refaça o login com a conta de teste se o contrato pedir | — |
| `frida-server` em execução | `ssh ... 'killall frida-server'` | `frida-ps -U` falha em conectar |
| Pacotes instalados pelo gerenciador do jailbreak (Frida, OpenSSH, utilitários) | remover pelo mesmo gerenciador, se não faziam parte do estado inicial | lista de pacotes igual à anotada no início |
| Túnel `iproxy` no host | encerrar o processo | porta local livre |
| Senha SSH do device trocada | fica trocada; registre onde a nova está guardada | — |
| Arquivos copiados para o device | apagar por SSH | `ls` do caminho |

O jailbreak em si é estado do laboratório: se foi aplicado para este engajamento, registre e siga o que
o contrato diz sobre devolver o device ao estado de fábrica.

No host: apague ou guarde conforme "Dados e credenciais" o IPA original e o decifrado, o diretório
extraído, os cabeçalhos, o container copiado, os bancos e as capturas do proxy.
