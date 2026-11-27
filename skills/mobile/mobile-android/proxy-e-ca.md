# Proxy, CA e tráfego (Android)

Serve aos passos 6 e 7 do `SKILL.md`. Os gates (registro de cada alteração, exceção do MITM de rede)
estão lá. Estado: `não verificado` em 2026-11-27, exceto `openssl x509 -subject_hash_old` (conferido).
Cada alteração abaixo tem a remoção em `restauracao-do-device.md`.

## Proxy

No device de teste: Wi-Fi → rede → Proxy manual → IP do host e porta do proxy. Ou, por adb:

```bash
adb shell settings put global http_proxy <ip-do-host>:8080
```

## Certificado da CA

Exporte a CA do proxy em DER (no Burp: configurações do Proxy → importar/exportar certificado da CA) e
converta para o nome que o Android espera:

```bash
openssl x509 -inform DER -in cacert.der -out cacert.pem
HASH=$(openssl x509 -inform PEM -subject_hash_old -in cacert.pem | head -1)
cp cacert.pem "${HASH}.0"
```

## Onde instalar, por versão

| Android | CA de usuário | CA de sistema |
|---|---|---|
| até 6 | apps confiam | não é preciso |
| 7 a 13 | só se o `network_security_config` do app permitir ou o app for debuggable | push em `/system/etc/security/cacerts/` |
| 14 em diante | idem | o armazenamento de sistema passou para o módulo Conscrypt (`/apex/com.android.conscrypt/cacerts`); o push em `/system` não tem efeito |

Android 7 a 13, emulador `-writable-system` ou device de teste com root:

```bash
adb root && adb remount
adb push "${HASH}.0" /system/etc/security/cacerts/
adb shell chmod 644 /system/etc/security/cacerts/${HASH}.0
adb reboot
```

Em emulador a partir da API 29 o `remount` pode exigir antes `adb shell avbctl disable-verification` e um
reboot. Para Android 14 em diante, a forma conservadora é usar um AVD até a API 33 para a interceptação;
montar a CA sobre o diretório do APEX depende de procedimento por versão que não foi conferido aqui.

## Tráfego não aparece

1. Confirme a CA: no device, Configurações → Segurança → Credenciais confiáveis → Sistema.
2. Confirme o proxy com um navegador no device.
3. Só então trate como pinning. Atalho:

```bash
objection -g <pacote> explore
# no prompt:
android sslpinning disable
```

O `objection` roda sobre Frida e precisa do `frida-server` no device. Se o atalho não cobrir a
implementação do app, o hook específico é de `frida-instrumentation`.

## App que ignora o proxy do sistema

Frameworks que abrem socket próprio não leem a configuração de proxy. Redirecione no próprio device de
teste (root), com o proxy do host em modo transparente/invisível:

```bash
adb shell su -c "iptables -t nat -A OUTPUT -p tcp --dport 443 -j DNAT --to-destination <ip-do-host>:8080"
# remoção:
adb shell su -c "iptables -t nat -D OUTPUT -p tcp --dport 443 -j DNAT --to-destination <ip-do-host>:8080"
```

A regra afeta só o device de teste. Registre-a no `log.md` ao criar.

## MITM de rede (exceção)

Só nas condições da regra do `SKILL.md`: técnica nomeada no contrato, rede de laboratório com todos os
hosts sob seu controle, um único IP alvo.

```bash
sudo bettercap -iface <iface-do-laboratório> \
  -eval "set arp.spoof.targets <ip-do-device-de-teste>; set arp.spoof.fullduplex false; arp.spoof on"
# ao terminar, no prompt do bettercap (restaura as tabelas ARP):
arp.spoof off
```

Nunca deixe `arp.spoof.targets` vazio: sem alvo o módulo envenena a sub-rede inteira.
