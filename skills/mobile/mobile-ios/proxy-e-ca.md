# Proxy, CA e tráfego (iOS)

Serve ao passo 8 do `SKILL.md`. O gate (registrar cada alteração com a remoção) está lá; as remoções
estão em `restauracao-do-device.md`. Estado: `não verificado` em 2026-11-27 (exige device).

## Proxy e CA

1. No device de teste: Ajustes → Wi-Fi → a rede → Configurar Proxy → Manual, com IP do host e porta.
2. Baixe o certificado da CA do proxy pelo Safari e instale o perfil: Ajustes → Geral → VPN e
   Gerenciamento de Dispositivos.
3. Ative a confiança: Ajustes → Geral → Sobre → Ajustes de Confiança de Certificados → confiança total
   para a CA. Sem este passo o iOS não confia na CA e o sintoma é igual ao de pinning.

São três alterações (proxy, perfil, confiança): registre as três.

## Tráfego não aparece

1. Confirme a confiança total da CA (passo 3 acima).
2. Confirme o proxy abrindo um site HTTPS no Safari do device e vendo-o no proxy.
3. Só então trate como pinning. Atalho, com o `objection` anexado ao app:

```
ios sslpinning disable
```

Cobre as implementações comuns (NSURLSession e `SecTrust`, bibliotecas populares de rede e de pinning).
Se não cobrir a do app, o hook específico é de `frida-instrumentation` (seção "Hooks Java e
Objective-C"). Reconfirme o tráfego no proxy depois do bypass e registre qual bypass estava ativo em cada
captura.

## App que ignora o proxy do sistema

Frameworks com pilha de rede própria não leem a configuração de proxy. Use um perfil de VPN no device de
teste apontando para o host, ou faça do host o gateway de uma rede Wi-Fi de laboratório dedicada ao
device, com o proxy em modo transparente. As duas são alterações: registre e remova
(`restauracao-do-device.md`). Envenenamento ARP fica fora, pela regra do `SKILL.md`.
