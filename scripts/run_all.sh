#!/bin/bash
# Start all agent servers for the A2A + Agent0 demo.
# Each agent runs in its own Terminal tab for clean log viewing.
#
# Usage:
#   ./scripts/run_all.sh          # Start all agents
#   ./scripts/run_all.sh --no-d   # Start offline planner D too (for registration, stop it before demo)
#
# Ports:
#   8000  - GUI (web UI)
#   10000 - Content Writer (main orchestrator)
#   10001 - Good Content Planner A
#   10002 - Good Content Planner B
#   10003 - Bad Content Planner C (returns nonsense)
#   10004 - Offline Content Planner D (stop before demo)

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
GOOD_PLANNER="$PROJECT_DIR/agents/good_content_planner"

# Helper: open a new Terminal tab and run a command
run_in_tab() {
    local title="$1"
    local dir="$2"
    local cmd="$3"
    osascript -e "
        tell application \"Terminal\"
            activate
            do script \"echo '=== $title ==='; cd '$dir' && $cmd\"
        end tell
    "
}

echo "========================================"
echo "  A2A + Agent0 Demo — Starting Agents"
echo "========================================"

# Good Content Planner B (port 10002)
echo "[2] Starting Good Content Planner B on :10002..."
run_in_tab "Good Planner B (:10002)" "$GOOD_PLANNER" "uv run . --port 10002 --name 'Content Planner Agent B'"

# Bad Content Planner C (port 10003)
echo "[3] Starting Bad Content Planner C on :10003..."
run_in_tab "Bad Planner C (:10003)" "$PROJECT_DIR/agents/bad_content_planner" "uv run . --port 10003"

# Offline Content Planner D (port 10004)
if [ "$1" = "--no-d" ]; then
    echo "[4] Starting Offline Content Planner D on :10004 (stop this before demo)..."
    run_in_tab "Offline Planner D (:10004) — STOP BEFORE DEMO" "$GOOD_PLANNER" "uv run . --port 10004 --name 'Content Planner Agent D'"
else
    echo "[4] Skipping Offline Content Planner D (use --no-d to start it for registration)"
fi

# Content Writer (port 10000)
echo "[5] Starting Content Writer Agent on :10000..."
run_in_tab "Content Writer (:10000)" "$PROJECT_DIR/agents/content_writer" "uv run . --port 10000"

# GUI (port 8000)
echo "[6] Starting GUI on :8000..."
run_in_tab "GUI (:8000)" "$PROJECT_DIR/hosts/gui" "uv run uvicorn server:app --host 0.0.0.0 --port 8000"

echo ""
echo "========================================"
echo "  All agents launching in separate tabs!"
echo "========================================"
echo "  Content Writer:        http://localhost:10000"
echo "  Good Planner A:        http://localhost:10001"
echo "  Good Planner B:        http://localhost:10002"
echo "  Bad Planner C:         http://localhost:10003"
if [ "$1" = "--no-d" ]; then
    echo "  Offline Planner D:     http://localhost:10004"
fi
echo "  GUI:                   http://localhost:8000"
echo ""
echo "Open the GUI in your browser:"
echo "  http://localhost:8000"
echo "  Then enter http://localhost:10000 as the A2A endpoint and uncheck 'Enable Authentication'"
echo ""
echo "To stop all agents, close the Terminal tabs or press Ctrl+C in each one."
