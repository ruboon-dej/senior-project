#!/bin/bash
source "$(conda info --base)/etc/profile.d/conda.sh"
ROOT="$HOME/Documents/senior-project"
trap 'kill 0' EXIT
(conda activate mt5 && cd "$ROOT/backend" && uvicorn tts_service:app --port 8001) &
(conda activate sign && cd "$ROOT/backend" && uvicorn main:app --reload) &
(cd "$ROOT/frontend" && npm run dev) &
wait
