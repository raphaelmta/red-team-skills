# Ferramentas e estado de verificação

Consulta para instalar as ferramentas de cada ramo e saber o que foi conferido em cada uma.

| Ferramenta | Uso principal |
|---|---|
| `file`, `sha256sum`, `xxd`, `strings`, `grep -obUaP` | Identidade, magic, offsets de assinaturas |
| `readelf`, `objdump`, `objcopy`, `nm`, `c++filt` (binutils) | Cabeçalhos ELF e PE, imports, notas, seções, desmontagem, extração de seção |
| radare2 (`r2`, `rabin2`, `radiff2`) | Funções, referências, grafo de chamadas, strings, Mach-O universal, diff |
| Ghidra (`analyzeHeadless`, interface gráfica) | Auto-análise, decompilação, Version Tracking |
| `pefile` (Python) | Imports e carga tardia, imphash, TLS, load config de PE |
| `go version -m`, `cargo audit bin` | Metadados de build Go; dependências Rust embutidas |
| `@electron/asar`, `@electron/fuses` | Extrair `app.asar`; ler fuses do Electron |
| `ilspycmd` | Decompilar assemblies .NET, inclusive dentro de single-file |
| `pyinstxtractor`, `pycdc`/`pycdas` | Extrair PyInstaller; decompilar e desmontar `.pyc` |
| `jadx`, `unzip` | Declarações `native` e inventário de bibliotecas de APK |
| `binwalk` (versão 3), `unblob` | Firmware: regiões, entropia, extração |
| `tshark`, `wasm2wat` | Capturas gravadas; WebAssembly para texto |

## Instalação

Feita antes, com rede; a análise roda depois, sem rede.

```bash
pip3 install pefile
dotnet tool install --global ilspycmd              # exige .NET SDK
git clone https://github.com/extremecoders-re/pyinstxtractor
git clone https://github.com/zrax/pycdc && (cd pycdc && cmake . && make)
npm install --global @electron/asar @electron/fuses    # instala os comandos asar e electron-fuses
```

Os recursos mostram as ferramentas de Electron com `npx`, que baixa o pacote na hora se ele não estiver
instalado: dentro do isolamento sem rede, só funciona depois da instalação acima.

Os `grep` desta skill pressupõem GNU grep. Em sistema onde `grep` é outra implementação, chame o binário
GNU pelo caminho completo.

## Estado de verificação (2026-11-26, mantido em 2026-11-27)

- `conferido` (opções batem com a ajuda, sem execução sobre artefato), em Kali Rolling: radare2 6.0.5
  (`r2`, `rabin2`, `radiff2` e os comandos internos usados), binutils 2.47.50 (`readelf`, `objdump`,
  `objcopy`, `nm`, `strings`), GNU grep 3.12, `xxd`, `unzip` 6.00, `binwalk` 2.4.3 e a versão 3.1.0
  (empacotada lá como `binwalk3`; `-E`, `-e`, `-M` e `--directory` existem nas duas), `wasm2wat` 1.0.42,
  `tshark` 4.6.9, `pefile` 2024.8.26 (atributos).
- `não instalado` no sistema de conferência: Ghidra (`analyzeHeadless`), `jadx`, `ilspycmd`, `unblob`,
  `pyinstxtractor`, `pycdc`/`pycdas`, `go`, `cargo`.
- `não verificado`: os anteriores; `@electron/asar` e `@electron/fuses`; `extract-ikconfig`; tudo de
  Mach-O e PE sobre artefato real; os marcadores de Bun e Deno contra versões atuais dos empacotadores; as
  saídas sobre qualquer artefato. Trechos marcados como testados registram execução de revisão anterior,
  não repetida.

Em outro sistema ou versão, confira `--help` antes de usar.
