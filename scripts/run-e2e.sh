#!/bin/bash
set -e
echo "Running E2E tests..."
cd /home/ws-recruit
uv run pytest tests/e2e/ -v --tb=short
echo "E2E tests complete."
