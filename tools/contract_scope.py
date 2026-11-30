#!/usr/bin/env python3
"""Lê o bloco estruturado do contrato: escopo, exclusões e limites numéricos."""
import ipaddress
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import yaml

HEADING = "## Escopo e limites estruturados"
PLACEHOLDER = "PREENCHER"
BLOCK_RE = re.compile(r"```yaml[ \t]*\n(.*?)\n```", re.S)


def _host(asset: str) -> str:
    text = str(asset).strip().lower()
    try:
        ipaddress.ip_address(text)
        return text
    except ValueError:
        pass
    try:
        parsed = urlparse(text if "://" in text else "//" + text)
        return parsed.hostname or text
    except ValueError:
        return text


def _matches(host: str, entry: str) -> bool:
    entry = str(entry).strip().lower()
    try:
        network = ipaddress.ip_network(entry, strict=False)
    except ValueError:
        network = None
    if network is not None:
        try:
            return ipaddress.ip_address(host) in network
        except ValueError:
            return False
    if entry.startswith("*."):
        return host.endswith(entry[1:]) and len(host) > len(entry) - 1
    return host == entry


@dataclass(frozen=True)
class Scope:
    assets: tuple
    exclusions: tuple
    requests_per_second: int
    max_parallel_agents: int
    auth_per_account: int

    def contains(self, asset: str) -> bool:
        host = _host(asset)
        if any(_matches(host, e) for e in self.exclusions):
            return False
        return any(_matches(host, a) for a in self.assets)


def _int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"bloco estruturado: {name} deve ser inteiro >= 1")
    return value


def _text_list(value, name):
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise ValueError(f"bloco estruturado: {name} deve ser lista de textos")
    return tuple(value)


def load_scope(contract: Path):
    """Devolve Scope, ou None se o contrato ou o bloco não existe; ValueError se inválido."""
    try:
        text = Path(contract).read_text(encoding="utf-8")
    except OSError:
        return None
    if HEADING not in text:
        return None
    section = text.split(HEADING, 1)[1]
    nxt = re.search(r"^## ", section, re.M)
    if nxt:
        section = section[: nxt.start()]
    match = BLOCK_RE.search(section)
    if not match:
        return None
    if PLACEHOLDER in match.group(1):
        raise ValueError(
            "bloco estruturado: preencha o bloco do modelo (troque cada PREENCHER por valor do contrato) antes de usá-lo"
        )
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise ValueError(f"bloco estruturado: YAML inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("bloco estruturado: deve ser um mapa com scope e limits")
    try:
        scope, limits = data["scope"], data["limits"]
        assets = _text_list(scope["assets"], "scope.assets")
        exclusions = _text_list(scope.get("exclusions", []), "scope.exclusions")
        rps = _int(limits["requests_per_second"], "limits.requests_per_second")
        agents = _int(limits["max_parallel_agents"], "limits.max_parallel_agents")
        per_account = _int(limits["auth_attempts"]["per_account"], "limits.auth_attempts.per_account")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"bloco estruturado: chave ausente ou inválida: {exc}") from exc
    if not assets:
        raise ValueError("bloco estruturado: scope.assets está vazio")
    return Scope(assets, exclusions, rps, agents, per_account)


def split_budget(total: int, agents: int) -> list:
    """Divide total em cotas inteiras >= 1; soma == total; tamanho min(total, agents)."""
    count = min(total, agents)
    if count <= 0:
        return []
    base, extra = divmod(total, count)
    return [base + 1 if i < extra else base for i in range(count)]
