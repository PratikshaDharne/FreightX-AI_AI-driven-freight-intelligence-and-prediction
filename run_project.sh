#!/usr/bin/env bash
# FreightX AI: start the backend (it also serves the website at http://127.0.0.1:8010)
cd "$(dirname "$0")"
python -m Database.init_db && python -m uvicorn Backend.main:app --host 127.0.0.1 --port 8010
