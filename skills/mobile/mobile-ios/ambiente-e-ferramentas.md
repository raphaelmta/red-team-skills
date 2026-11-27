# Ambiente e ferramentas (iOS)

Serve à preparação do host e do device de teste e ao passo 5 do `SKILL.md` (decifrar). As regras
(device de teste, credencial, item do contrato para decifrar) estão lá.

## Ferramentas

| Ferramenta | Uso |
|---|---|
| `unzip` / `zip` | abrir e reempacotar o IPA |
| `plutil` (macOS), `plistutil`, `plistlib` (Python) | ler property lists binárias |
| `otool` / `nm` (macOS), `llvm-otool` / `llvm-nm` (Linux) | load commands, bibliotecas, símbolos |
| `codesign -d` (macOS), `ldid -e` | entitlements e identidade da assinatura |
| `class-dump` | cabeçalhos Objective-C do Mach-O |
| `objection` | atalhos sobre Frida: armazenamento, Keychain, pinning, observação de métodos |
| `frida`, `frida-ps` | motor de instrumentação; uso direto em `frida-instrumentation` |
| `ipatool` | baixar o IPA da loja com uma conta (só com item no contrato) |
| `bagbak`, `frida-ios-dump` | extrair o app decifrado de um device com jailbreak |
| `ssh`, `scp`, `iproxy` | shell e cópia pelo cabo USB |
| `sqlite3` | ler bancos extraídos |

## Estado de verificação por ferramenta (2026-11-27)

- Conferido contra `--help`, sem execução contra alvo, em Kali Rolling: `unzip` 6.00, `sha256sum`
  (coreutils 9.10), `file` 5.47, `strings` e `nm` (binutils 2.47.50), `python3` 3.14.10 (`-I`,
  `plistlib.load`), `ssh -p` e `scp -P -r` (OpenSSH 10.6p1), `sqlite3` 3.53.4, `pipx` 1.15.0,
  `llvm-otool -l` e `llvm-nm` (LLVM 22.1.8; lá os binários têm sufixo de versão, como `llvm-otool-22`).
- Não instalado no sistema de conferência: `plistutil`, `frida`, `objection`, `class-dump`, `ipatool`,
  `bagbak`, `frida-ios-dump`, `iproxy`, `ios-deploy`, `ldid`, `swift-demangle`.
- `não verificado`: essas ferramentas, as de macOS (`plutil`, `codesign`, `otool`) e tudo que exige
  device. Em particular: a opção do `objection` para escolher o processo (`--gadget` nas versões antigas,
  `--name` nas recentes), `ios-deploy` com `.ipa`, e `frida-ios-dump` com a versão atual do Frida (o
  projeto é antigo; prefira `bagbak` e confira).

## Instalação no host

```bash
pipx install frida-tools        # frida, frida-ps, frida-trace
pipx install objection
# ipatool, bagbak, class-dump: pelos releases de cada projeto
```

No device com jailbreak, pelo gerenciador de pacotes do jailbreak: repositório do Frida
(`https://build.frida.re`) para o `frida-server`, e OpenSSH. Registre cada pacote instalado no `log.md`.

## Jailbreak ou gadget

| Cenário | O que permite | Limite |
|---|---|---|
| Device de teste com jailbreak | `frida-server` como root, SSH, decifrar o binário, ler o container, hooks sem reempacotar | depende de jailbreak disponível para a versão do iOS; o próprio jailbreak altera o ambiente |
| Sem jailbreak, IPA decifrado reassinado com gadget | hooks no processo do app | sem acesso fora do sandbox; perfil gratuito expira em 7 dias e limita entitlements |

Reassinar com gadget (IPA já decifrado):

```bash
objection patchipa --source app.ipa --codesign-signature <identidade-de-assinatura>
# instale o IPA resultante no device de teste pela ferramenta de sideload que usar e registre no log.md
```

O app reassinado é uma alteração no device: a remoção está em `restauracao-do-device.md`.

## SSH e frida-server por USB

```bash
iproxy 2222 22 &                     # encaminha a 2222 local para a 22 do device; encerre ao fim
ssh -p 2222 root@127.0.0.1           # credencial configurada para o device de teste
ssh -p 2222 root@127.0.0.1 'nohup frida-server >/dev/null 2>&1 &'
frida-ps -Uai                        # apps instalados e bundle ids, por USB
```

## Decifrar o binário (passo 5)

Só com item no contrato. Com o app instalado e aberto no device com jailbreak:

```bash
bagbak <bundle id>                   # gera o IPA decifrado no host
sha256sum <ipa-decifrado>
```

Confira `cryptid 0` no resultado (`comandos-estatica.md`) e registre os dois hashes: o IPA original e o
decifrado são artefatos distintos.
