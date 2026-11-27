# Comandos da análise dinâmica e de IPC (Android)

Serve ao passo 8 do `SKILL.md`. Use contas e dados de teste; dispare um componente por vez e registre o
comando e o efeito. Estado: `não verificado` em 2026-11-27 (exige device). `<pacote>` é o pacote do app.

## Logcat

```bash
adb logcat --pid=$(adb shell pidof <pacote>)      # só o processo do app
adb logcat | grep -i <pacote>
```

Procure tokens, respostas de API e stack traces em claro.

## Componentes expostos por `am`

```bash
adb shell am start -n <pacote>/.admin.AdminActivity --es chave valor       # activity
adb shell am broadcast -n <pacote>/.ResetReceiver -a <ACAO> --es user teste  # receiver
adb shell am start-service -n <pacote>/.SyncService                        # service
```

`-n` restringe a entrega ao componente do app alvo; broadcast sem `-n` nem pacote vai a todos os apps
do device.

## Deep links

```bash
adb shell am start -W -a android.intent.action.VIEW \
  -d "<scheme>://<host>/<path>?next=https://<host-de-teste-seu>" <pacote>
```

O destino de `next=` é um host seu, em escopo como listener de prova.

## drozer

O agent é um app instalado no device: registre a instalação e o forward no `log.md`.

```bash
adb install drozer-agent.apk          # remoção: adb uninstall com.withsecure.dz
adb forward tcp:31415 tcp:31415       # remoção: adb forward --remove tcp:31415
drozer console connect
```

```text
run app.package.info -a <pacote>
run app.package.attacksurface <pacote>
run app.activity.info -a <pacote>
run app.activity.start --component <pacote> <pacote>.AdminActivity
run app.service.info -a <pacote>
run app.broadcast.info -a <pacote>
run app.provider.info -a <pacote>
run app.provider.finduri <pacote>
run app.provider.query content://<autoridade>/<tabela>
run scanner.provider.injection -a <pacote>
run scanner.provider.traversal -a <pacote>
```

Os módulos `scanner.*` com `-a <pacote>` ficam no app alvo; sem `-a` varrem todos os apps do device.
O nome do pacote do agent varia por versão: confira com `adb shell pm list packages | grep -i dz`.

## Providers sem drozer

```bash
adb shell content query --uri content://<autoridade>/<tabela>
adb shell content query --uri content://<autoridade>/<tabela> --where "id='1' OR '1'='1'"
```

Use só leitura (`query`). `content insert`, `update` e `delete` mudam dados do app: só com registro da
linha original no `log.md` e a operação inversa escrita.
