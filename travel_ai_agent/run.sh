#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -r requirements.txt -q
if [ ! -f .env ]; then
  echo "Creating .env from .env.example - please add your API keys."
  cp .env.example .env
fi
python -m app.main
