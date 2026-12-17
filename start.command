#!/bin/zsh
# Double-click: pulls today's jobs from GitHub, starts the auto-fill server, opens the dashboard.
cd "$(dirname "$0")"
git pull --rebase --autostash -q 2>/dev/null || echo "git pull skipped"
if ! curl -s -o /dev/null http://127.0.0.1:8765/; then
  nohup python3 autofill_server.py >> autofill.log 2>&1 &
  sleep 2
fi
open http://127.0.0.1:8765/
