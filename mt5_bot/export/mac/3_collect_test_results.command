#!/bin/bash
# Collects only the Strategy Tester test results (folder mt5bot_bench) for upload.
# Quick: it does not touch the large export. Double-click this file.
cd "$(dirname "$0")" || exit 1
exec ./2_collect_for_upload.command --bench-only
