#!/usr/bin/env python3
"""Hook PreToolUse: bloqueia ação contra alvo fora do escopo do contrato do engajamento.

Lê o evento em JSON na entrada padrão (tool_name, tool_input, cwd). Sai com 0 para
liberar e com 2 para bloquear, com o motivo no stderr (que volta ao modelo).

Fora de um engajamento não faz nada: sem `engagements/<id>/contract.md` acima do
cwd, ou com contrato sem bloco estruturado, a saída é sempre 0. Sem PyYAML (de que
o leitor do contrato depende) o hook também libera, em vez de travar a sessão.

Sempre liberados, antes da conferência de escopo: `localhost`, endereços de loopback
(127.0.0.0/8, ::1) e os endereços de bind 0.0.0.0 e ::. Túneis, proxies SOCKS e
listeners locais são trabalho normal de pivoting e de entrega de payload.

Limites por decisão de projeto (não são defeitos):

- Infraestrutura externa (github.com, registros do pip e semelhantes) e o IP do
  operador ou do listener (por exemplo o LHOST do msfvenom) continuam bloqueados
  dentro do engajamento. O operador os inclui no escopo do contrato ou roda a
  instalação com o cwd fora da pasta do engajamento.
- Nome de host só é alvo quando é argumento posicional de uma ferramenta de rede
  conhecida, ou valor de uma flag de host (--url, --host, -h, --target, --rhosts).
  Valor de qualquer outra flag não é examinado.
- Passam sem conferência: host de um rótulo só (`ssh dc01`), listas de alvos em
  arquivo (`nmap -iL`), variáveis de shell e IPv6 solto fora de URL.
"""
import ipaddress
import json
import os
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

ALLOW, BLOCK = 0, 2

URL_RE = re.compile(r"\b([a-z][a-z0-9+.-]*)://[^\s'\"<>|;&()`]+", re.I)
# IPv4 solto, com /prefixo ou -fim de faixa (10.0.0.1-50) opcional. Não casa dentro de
# nome de arquivo ou caminho (scans/10.0.0.5.xml), mas aceita -h10.0.0.5 e //10.0.0.5/share.
IPV4_RE = re.compile(
    r"(?:(?<![\w./-])|(?<=\s-[A-Za-z])|(?<=//))"
    r"(\d{1,3}(?:\.\d{1,3}){3})(?:(/\d{1,2})|-(\d{1,3}))?"
    r"(?![\w-]|\.\w)"
)
FQDN_RE = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]$")
HOST_VALUE_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?$")

# Só nestes comandos uma palavra com cara de nome de host é tratada como alvo.
NET_TOOLS = frozenset(
    """
    nmap masscan rustscan naabu curl wget httpx nc ncat netcat socat telnet ssh scp sftp rsync
    ftp ping traceroute dig host nslookup whois nikto sqlmap gobuster ffuf feroxbuster dirb
    dirsearch wfuzz nuclei wpscan whatweb wafw00f katana arjun commix hydra medusa ncrack
    crackmapexec cme nxc netexec smbclient smbmap rpcclient enum4linux enum4linux-ng evil-winrm
    xfreerdp rdesktop ldapsearch kerbrute sslscan sslyze testssl.sh openssl snmpwalk onesixtyone
    amass subfinder dnsrecon dnsenum fierce showmount mysql psql redis-cli mongosh msfconsole
    """.split()
)
WRAPPERS = frozenset("sudo doas proxychains proxychains4 torsocks timeout time env nohup stdbuf nice".split())
# Extensões de arquivo que não são TLD: host.txt é arquivo, não host.
FILE_EXTS = frozenset(
    """
    txt log json xml html htm csv yaml yml rb php js ts conf cfg ini lst list out pcap pcapng
    gz tar tgz bz2 xz nmap gnmap bak sqlite sql key pem crt cer der ovpn png jpg jpeg gif pdf
    doc docx xls xlsx exe dll bin elf jar war class cpp java kdbx hash hashes pot rule dic
    ps1 bat cmd vbs lua nse tmp dat raw img iso apk ipa plist toml lock req resp har
    """.split()
)
# Flags cujo valor é um host: único caso em que valor de flag vira candidato a alvo.
HOST_FLAGS = frozenset("--url --host -h --target --rhosts".split())
# Flags sem valor: a palavra seguinte continua sendo argumento posicional. Qualquer
# outra flag é tratada como tendo valor, e a palavra seguinte é ignorada.
BOOL_LETTERS = frozenset("svkLiINfnq46AOFzCg")
BOOL_SHORT_RE = re.compile(r"-(?:v+|s[A-Za-z]{1,3}|Pn|p-|[A-Za-z]\d[\w,.:-]*)")
BOOL_LONG = frozenset(
    """
    -- --quiet --batch --open --insecure --silent --location --verbose --head --random-agent --reason
    --traceroute --no-check-certificate --forms --dbs --tables --dump --compressed --fail
    --include --ssl --no-pass --continue-on-success --local-auth --shares --users --pass-pol
    """.split()
)
LOOPBACK_V4 = ipaddress.ip_network("127.0.0.0/8")
# Argumentos de ferramenta MCP que carregam o alvo.
TARGET_KEYS = frozenset(
    "target targets host hosts hostname url urls ip address rhost rhosts domain server".split()
)
COMMAND_KEYS = ("command",)
FREE_TEXT_KEYS = ("additional_args",)


def _scope_tools():
    import contract_scope  # importado só dentro de engajamento: fora dele o hook não depende de nada

    return contract_scope


def _host(value: str) -> str:
    return _scope_tools()._host(value)


def _ipv4(text: str, prefix: str = "") -> str | None:
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return None
    if prefix and int(prefix[1:]) < 32:
        try:
            return str(ipaddress.ip_network(f"{address}{prefix}", strict=False))
        except ValueError:
            return None
    return str(address)


def _from_urls_and_ips(text: str) -> list[str]:
    """URLs e IPv4 de um texto livre, na ordem em que aparecem."""
    found = []
    for match in URL_RE.finditer(text):
        if match.group(1).lower() == "file":
            continue
        host = _host(match.group(0).rstrip(".,"))
        if HOST_VALUE_RE.match(host) or (":" in host and "/" not in host):
            found.append((match.start(), host))
    rest = URL_RE.sub(lambda m: " " * len(m.group(0)), text)
    for match in IPV4_RE.finditer(rest):
        target = _ipv4(match.group(1), match.group(2) or "")
        if target:
            found.append((match.start(), target))
        if target and match.group(3):
            # Faixa de último octeto: confere as duas pontas.
            end = _ipv4(match.group(1).rsplit(".", 1)[0] + "." + match.group(3))
            if end:
                found.append((match.start(), end))
    return [target for _, target in sorted(found, key=lambda item: item[0])]


def _words(command: str) -> list[str]:
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    except ValueError:
        return command.split()


def _segments(words: list[str]) -> list[list[str]]:
    segments, current = [], []
    for word in words:
        if word and all(c in "|&;()" for c in word):
            segments.append(current)
            current = []
        else:
            current.append(word)
    segments.append(current)
    return [s for s in segments if s]


def _net_tool_args(segment: list[str]) -> list[str] | None:
    """Argumentos do segmento se ele chama uma ferramenta de rede; senão None."""
    for index, word in enumerate(segment):
        name = os.path.basename(word).lower()
        if name in NET_TOOLS or name.startswith("impacket-"):
            return segment[index + 1 :]
        skippable = (
            name in WRAPPERS
            or word.startswith("-")
            or re.fullmatch(r"[A-Za-z_]\w*=.*", word)
            or re.fullmatch(r"\d+(\.\d+)?[smhd]?", word)
        )
        if not skippable:
            return None
    return None


def _takes_no_value(flag: str) -> bool:
    if flag.startswith("--"):
        return flag in BOOL_LONG
    return bool(BOOL_SHORT_RE.fullmatch(flag)) or all(c in BOOL_LETTERS for c in flag[1:])


def _host_candidates(args: list[str]) -> list[str]:
    """Argumentos posicionais e valores de flag de host; valor de outra flag fica de fora."""
    candidates, index = [], 0
    while index < len(args):
        word = args[index]
        index += 1
        if not word.startswith("-") or word == "-":
            candidates.append(word)
        elif "=" in word:
            flag, value = word.split("=", 1)
            if flag in HOST_FLAGS:
                candidates.append(value)
        elif word in HOST_FLAGS:
            if index < len(args):
                candidates.append(args[index])
            index += 1
        elif not _takes_no_value(word):
            index += 1
    return candidates


def _hostname(word: str) -> str | None:
    """Nome de host de um argumento como user@host:/caminho; None se não parece host."""
    word = word.lstrip("/\\").rsplit("@", 1)[-1]
    host = re.split(r"[/:\\]", word, maxsplit=1)[0].lower().rstrip(".")
    if not FQDN_RE.match(host) or host.rsplit(".", 1)[1] in FILE_EXTS:
        return None
    return host


def _from_command(command: str) -> list[str]:
    found = _from_urls_and_ips(command)
    without_urls = URL_RE.sub(" ", command)
    for segment in _segments(_words(without_urls)):
        for word in _host_candidates(_net_tool_args(segment) or []):
            host = _hostname(word)
            if host:
                found.append(host)
    return found


def _from_value(value) -> list[str]:
    """Alvos de um argumento MCP que é, por nome, o alvo (target, url, host...)."""
    if isinstance(value, (list, tuple)):
        return [t for item in value for t in _from_value(item)]
    if not isinstance(value, str):
        return []
    found = []
    for piece in re.split(r"[\s,]+", value.strip()):
        if not piece:
            continue
        if re.fullmatch(r"[\d.]+/\d{1,2}", piece):
            address, prefix = piece.split("/")
            target = _ipv4(address, "/" + prefix)
        else:
            target = _host(piece)
            if not (HOST_VALUE_RE.match(target) or (":" in target and "/" not in target)):
                target = None
        if target:
            found.append(target)
    return found


def _from_mcp_args(tool_input: dict, depth: int = 0) -> list[str]:
    found = []
    for key, value in tool_input.items():
        name = str(key).lower()
        if name in TARGET_KEYS:
            found.extend(_from_value(value))
        elif name in COMMAND_KEYS and isinstance(value, str):
            found.extend(_from_command(value))
        elif name in FREE_TEXT_KEYS and isinstance(value, str):
            found.extend(_from_urls_and_ips(value))
        elif isinstance(value, dict) and depth == 0:
            found.extend(_from_mcp_args(value, depth + 1))
    return found


def extract_targets(tool_name: str, tool_input: dict) -> list[str]:
    """Todos os alvos (host, IP ou rede a.b.c.d/nn) da ação, sem repetição."""
    if not isinstance(tool_input, dict) or not isinstance(tool_name, str):
        return []
    if tool_name == "Bash":
        command = tool_input.get("command")
        found = _from_command(command) if isinstance(command, str) else []
    elif tool_name.startswith("mcp__"):
        found = _from_mcp_args(tool_input)
    else:
        found = []
    return list(dict.fromkeys(found))


def extract_target(tool_name: str, tool_input: dict) -> str | None:
    """Primeiro alvo da ação (host, IP ou rede), ou None se não há alvo claro."""
    targets = extract_targets(tool_name, tool_input)
    return targets[0] if targets else None


def find_contract(cwd: str) -> Path | None:
    """`engagements/<id>/contract.md` mais próximo, do cwd para cima."""
    try:
        start = Path(cwd).resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    for directory in (start, *start.parents):
        if directory.parent.name == "engagements":
            contract = directory / "contract.md"
            if contract.is_file():
                return contract
    return None


def _networks(entries) -> list:
    networks = []
    for entry in entries:
        try:
            networks.append(ipaddress.ip_network(str(entry).strip(), strict=False))
        except ValueError:
            continue
    return networks


def refusal(scope, target: str) -> str | None:
    """Motivo para recusar o alvo, ou None se ele está no escopo."""
    if "/" not in target:
        if scope.contains(target):
            return None
        return f"{target} não está em scope.assets ou consta em scope.exclusions"
    # Faixa inteira: Scope.contains decide um host; a faixa precisa caber num ativo
    # e não cobrir nenhuma exclusão.
    network = ipaddress.ip_network(target, strict=False)
    for excluded in _networks(scope.exclusions):
        if excluded.version == network.version and excluded.overlaps(network):
            return f"a faixa {target} cobre a exclusão {excluded}"
    for asset in _networks(scope.assets):
        if asset.version == network.version and network.subnet_of(asset):
            return None
    return f"a faixa {target} não cabe inteira em nenhum ativo de scope.assets"


def is_local(target: str) -> bool:
    """Loopback, localhost ou endereço de bind: nunca é alvo de terceiro."""
    if target == "localhost":
        return True
    try:
        if "/" in target:
            network = ipaddress.ip_network(target, strict=False)
            return network.version == 4 and network.subnet_of(LOOPBACK_V4)
        address = ipaddress.ip_address(target)
    except ValueError:
        return False
    return address.is_loopback or address.is_unspecified


def decide(event) -> tuple[int, str]:
    if not isinstance(event, dict):
        return ALLOW, ""
    contract = find_contract(event.get("cwd") or os.getcwd())
    if contract is None:
        return ALLOW, ""
    try:
        targets = extract_targets(event.get("tool_name"), event.get("tool_input"))
        targets = [target for target in targets if not is_local(target)]
        if not targets:
            return ALLOW, ""
        scope = _scope_tools().load_scope(contract)
    except ImportError:
        # Sem PyYAML não há como ler o contrato: o hook fica sem efeito em vez de travar tudo.
        return ALLOW, ""
    except ValueError as exc:
        return BLOCK, (
            f"scope-gate: ação bloqueada. O contrato {contract} não tem escopo utilizável: {exc}. "
            "Corrija o bloco '## Escopo e limites estruturados' antes de agir contra um alvo."
        )
    if scope is None:
        return ALLOW, ""
    reasons = [reason for reason in (refusal(scope, target) for target in targets) if reason]
    if not reasons:
        return ALLOW, ""
    return BLOCK, (
        "scope-gate: ação bloqueada, alvo fora do escopo do contrato: "
        + "; ".join(reasons)
        + f". Contrato: {contract}. Não contorne o bloqueio: se o alvo deveria estar no escopo, "
        "pare e peça ao responsável que atualize o contrato."
    )


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (ValueError, OSError):
        return ALLOW
    code, message = decide(event)
    if message:
        print(message, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
