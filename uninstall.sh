#!/bin/bash
for j in server check; do
  launchctl bootout "gui/$(id -u)/com.chinese.$j" 2>/dev/null || true
  rm -f "$HOME/Library/LaunchAgents/com.chinese.$j.plist"
done
echo "Background jobs removed (your lessons and words in data/ are kept)."
