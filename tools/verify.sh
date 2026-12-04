#!/usr/bin/env bash
# Ponto único de verificação do catálogo: validação, cartões, testes e links dos agentes.
set -eu
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 tools/skill_framework.py validate
python3 tools/card_check.py
python3 tools/card_eval.py
python3 -m unittest discover -s tests -q
python3 tools/skill_framework.py check
echo "OK: catálogo verificado"
