# Python empacotado

Serve à seção 7 do `SKILL.md` (PyInstaller e `.pyc`). Os gates e as proibições também estão no `SKILL.md`. Estado (2026-11-26): `grep` e `xxd` `conferido` contra `--help` em Kali Rolling; `pyinstxtractor`, `pycdc` e `pycdas` `não verificado` (`não instalado` lá). Em outra versão, confira `--help`.

## 7. Python empacotado (PyInstaller e `.pyc`)

```bash
LC_ALL=C grep -obUaPz 'MEI\x0c\x0b\x0a\x0b\x0e' app.exe | tr '\0' '\n' | cut -d: -f1   # offset do cookie
python3 pyinstxtractor.py app.exe                   # cria app.exe_extracted/
sha256sum app.exe app.exe_extracted/*.pyc
xxd -l 16 app.exe_extracted/main.pyc                # magic (versão) + flags/mtime/hash PEP 552
./pycdas main.pyc > main.dis                         # disassembly
./pycdc main.pyc > main.py                           # decompilação (pode falhar/ficar parcial)
python3.X -c 'import dis,marshal,sys; f=open(sys.argv[1],"rb"); f.seek(16); dis.dis(marshal.load(f))' main.pyc
```

- O **CArchive é a camada de aplicação**; o bootloader é só o prefixo nativo.
- Rode o `pyinstxtractor` com a **mesma versão de Python** do executável (o PYZ é unmarshalled);
  a linha `dis/marshal` também só funciona com o interpretador da versão do magic (3.7+ tem
  cabeçalho de 16 bytes).
- Entradas tipo `o` do CArchive são **opções de runtime** (metadado, não arquivo); tipo `d` são
  dependências de multipackage em outro executável que não foi aberto.
- O extrator reconstrói o cabeçalho dos `.pyc`: esses bytes são **derivados**, registre.
- PYZ cifrado: o conteúdo sai como está, não decifrado.
- Cabeçalho decodificado não prova que o `.py` correspondente existe; decompilação é inferência
  e completa não significa semântica completa.

**Gate:** CArchive extraído com hash, versão do Python pelo magic, entradas `o`/`d` e PYZ cifrado
registrados, decompilações rotuladas como inferência.
