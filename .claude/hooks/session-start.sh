#!/bin/bash
set -euo pipefail

# Only run in remote (Claude Code on the web) environments
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

# Ensure the validate-fix script is executable
SKILL_DIR="$CLAUDE_PROJECT_DIR/skills/ui-fixes-subagent"
if [ -d "$SKILL_DIR" ]; then
  chmod +x "$SKILL_DIR/scripts/validate-fix.sh" 2>/dev/null || true
fi

# Export the skill path so the agent can discover it
echo "export UI_FIXES_SKILL_DIR=\"$SKILL_DIR\"" >> "$CLAUDE_ENV_FILE"
