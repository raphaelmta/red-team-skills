# Firmware

Serve à seção 9 do `SKILL.md`. Os gates e as proibições também estão no `SKILL.md`. Estado (2026-11-26): `-E`, `-e`, `-M` e `--directory` `conferido` contra o `--help` de `binwalk` 2.4.3 e de `binwalk3` 3.1.0 em Kali Rolling (lá a v3 tem esse nome); `unblob` (`não instalado` lá), `modinfo` e `extract-ikconfig` `não verificado`. Em outra versão, confira `--help`.

## 9. Firmware

```bash
sha256sum fw.bin
binwalk fw.bin                          # regiões por assinatura
binwalk -E fw.bin                       # entropia (não combina com -e)
binwalk -e --directory ./bw_out fw.bin  # extração; -M para recursão
unblob --show-external-dependencies     # extratores faltando
unblob -e ./ub_out --report ub.json fw.bin
modinfo ./rootfs/lib/modules/x.ko       # módulo de kernel extraído
scripts/extract-ikconfig vmlinux        # .config do kernel (só se CONFIG_IKCONFIG)
```

- Assinatura e "confiança" do binwalk não provam partição válida, cifragem ou comportamento; o
  binwalk pode trocar tamanhos desconhecidos pela próxima assinatura ou EOF.
- Filhos descomprimidos não têm faixa de byte original nem endereço de execução conhecidos.
- Extração "completa" só significa que os chunks reportados cobrem a entrada; chunks
  desconhecidos/cifrados, intervalos sem chunk e extratores ausentes deixam cobertura **parcial**.
  Inventário vazio não prova extração completa de entrada não vazia.
- Reexecute numa pasta de saída nova para preservar a evidência anterior.
- Escolha os ELF extraídos (ex.: `usr/bin/<daemon>`) e siga a seção 4 neles.
- Módulo de kernel comprimido (gzip/xz/zstd): descomprima para outro arquivo antes. Config de
  kernel ausente pode só significar build sem `CONFIG_IKCONFIG`.
- Imagem TE de UEFI (`VZ`): não trate como PE; é trabalho de toolchain de firmware.

**Gate:** mapa de regiões e extração com hash de entrada e dos filhos usados, lacunas (chunks
desconhecidos, extratores ausentes) listadas, ELFs escolhidos encaminhados à seção 4.
