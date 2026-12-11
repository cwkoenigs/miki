#!/bin/sh
# The agent for the end-to-end test: Claude Code on Haiku. miki runs it in the wiki repo, through
# MIKI_AGENT, with the request as its one argument. MIKI_TEST_CALLS, when set, counts the calls.
[ -n "$MIKI_TEST_CALLS" ] && printf '%s\n' "$1" >> "$MIKI_TEST_CALLS"
exec claude -p "$1" --model haiku --permission-mode acceptEdits --allowedTools Read,Glob,Grep,Edit,Write
