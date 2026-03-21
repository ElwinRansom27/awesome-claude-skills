#!/usr/bin/env bash
# validate-fix.sh — Run available validation checks after a UI fix is applied.
# Usage: ./validate-fix.sh [project-root]
#
# Detects and runs lint, typecheck, and build commands based on project config.
# Returns structured pass/fail output for the subagent to report on.

set -euo pipefail

PROJECT_ROOT="${1:-.}"
cd "$PROJECT_ROOT"

STATUS=0
RESULTS=""

log_result() {
  local check="$1"
  local passed="$2"
  local detail="${3:-}"
  if [ "$passed" = "true" ]; then
    RESULTS="${RESULTS}\n  ✓ ${check}: passed"
  else
    RESULTS="${RESULTS}\n  ✗ ${check}: failed${detail:+ — $detail}"
    STATUS=1
  fi
}

# Check for .ui-fixes.yml config
if [ -f ".ui-fixes.yml" ]; then
  echo "Found .ui-fixes.yml config"
fi

# Detect package manager
if [ -f "bun.lockb" ]; then
  PM="bun"
elif [ -f "pnpm-lock.yaml" ]; then
  PM="pnpm"
elif [ -f "yarn.lock" ]; then
  PM="yarn"
elif [ -f "package-lock.json" ] || [ -f "package.json" ]; then
  PM="npm"
else
  PM=""
fi

# Lint check
if [ -n "$PM" ] && [ -f "package.json" ]; then
  if grep -q '"lint"' package.json 2>/dev/null; then
    echo "Running lint..."
    if $PM run lint 2>&1; then
      log_result "lint" "true"
    else
      log_result "lint" "false" "see output above"
    fi
  else
    log_result "lint" "true" "no lint script found, skipped"
  fi
fi

# TypeScript check
if [ -f "tsconfig.json" ] && command -v npx &>/dev/null; then
  echo "Running typecheck..."
  if npx tsc --noEmit 2>&1; then
    log_result "typecheck" "true"
  else
    log_result "typecheck" "false" "see output above"
  fi
fi

# Build check
if [ -n "$PM" ] && [ -f "package.json" ]; then
  if grep -q '"build"' package.json 2>/dev/null; then
    echo "Running build..."
    if $PM run build 2>&1; then
      log_result "build" "true"
    else
      log_result "build" "false" "see output above"
    fi
  fi
fi

echo ""
echo "=== Validation Results ==="
echo -e "$RESULTS"
echo ""

if [ "$STATUS" -eq 0 ]; then
  echo "All checks passed."
else
  echo "Some checks failed. Review output above."
fi

exit $STATUS
