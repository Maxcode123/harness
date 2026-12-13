#!/bin/sh
# Harness points core.hooksPath at a directory of links to this script for the commands
# it runs, so it stands in for every git hook. It runs the repository's own hook of the
# same name, if there is one, and for commit-msg then adds harness's co-author trailer.
set -e

# Harness's core.hooksPath override is the last GIT_CONFIG_COUNT entry. Dropping it lets
# git name the repository's own hooks directory, and gives the repository's hook the
# config it would have without harness.
GIT_CONFIG_COUNT=$((GIT_CONFIG_COUNT - 1))
export GIT_CONFIG_COUNT

name=$(basename "$0")
own_hook="$(git rev-parse --git-path hooks)/$name"
if [ -x "$own_hook" ] && ! [ "$own_hook" -ef "$0" ]; then
    "$own_hook" "$@"
fi

if [ "$name" = commit-msg ]; then
    git interpret-trailers --in-place --if-exists addIfDifferent \
        --trailer "$HARNESS_CO_AUTHOR" "$1"
fi
