#!/bin/bash
# Stages the normal upload plus the M15 bars (before 2025-12-01) from 3_keep_local.
# Nothing from 4_SEALED_do_not_send is ever copied. Double-click to run.
cd "$(dirname "$0")" || exit 1
exec /bin/bash ./2_collect_for_upload.command --also-local M15
