#!/usr/bin/env bash
# Runs every time the codespace starts (including after it was stopped).
# A stopped codespace loses its virtual network, like a building after a power
# cut. If a lab was in progress, rebuild it and restore the student's saved work.
set -u
cd "${CCNA_HOME:-$(pwd)}" || exit 0
sudo mkdir -p /run/netns /run/netlab
sudo ln -sf "$(pwd)/scripts/labctl.sh" /usr/local/bin/labctl
sudo ln -sf "$(pwd)/scripts/net.sh"    /usr/local/bin/net
for t in bench disklab pcsec pcday; do sudo ln -sf "$(pwd)/scripts/$t.py" /usr/local/bin/$t; done
sudo service cron start >/dev/null 2>&1 || true

if [ -f "$HOME/.aplus/current-lab" ]; then
  lab="$(cat "$HOME/.aplus/current-lab")"
  echo "Restoring lab $lab after restart..."
  bash scripts/labctl.sh resume >/tmp/aplus-resume.log 2>&1 \
    && echo "Lab $lab restored (details: /tmp/aplus-resume.log)." \
    || echo "Could not restore lab $lab automatically. Run: labctl resume"
fi
exit 0
