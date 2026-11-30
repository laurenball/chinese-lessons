#!/bin/bash
# Installs two background jobs (launchd):
#   com.chinese.server — keeps the Chinese lesson page running at http://localhost:8643
#   com.chinese.check  — every 30 min: makes today's lesson, shows the reminder
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-$(command -v python3)}"  # setup.sh passes the Python it found
LA="$HOME/Library/LaunchAgents"
mkdir -p "$LA" "$DIR/data"

cat > "$LA/com.chinese.server.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.chinese.server</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$DIR/app/server.py</string></array>
  <key>WorkingDirectory</key><string>$DIR/app</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$DIR/data/server.log</string>
  <key>StandardErrorPath</key><string>$DIR/data/server.log</string>
</dict></plist>
PLIST

cat > "$LA/com.chinese.check.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.chinese.check</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$DIR/app/check.py</string></array>
  <key>WorkingDirectory</key><string>$DIR/app</string>
  <key>StartInterval</key><integer>1800</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DIR/data/check.log</string>
  <key>StandardErrorPath</key><string>$DIR/data/check.log</string>
</dict></plist>
PLIST

for j in server check; do
  launchctl bootout "gui/$(id -u)/com.chinese.$j" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$LA/com.chinese.$j.plist"
done
echo "Installed. Page: http://localhost:8643"
