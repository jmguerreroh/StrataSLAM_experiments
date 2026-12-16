#!/usr/bin/env bash
# Fetches the pinned StrataSLAM (the submodule, tag v0.9.2) and applies the experiment options to it. Running it again
# does nothing once the patch is in.
set -euo pipefail
cd "$(dirname "$0")"
git submodule update --init StrataSLAM
if git -C StrataSLAM apply --reverse --check ../patches/experiment_options.patch 2>/dev/null; then
  echo "patches/experiment_options.patch is already applied"
else
  git -C StrataSLAM apply ../patches/experiment_options.patch
  echo "patches/experiment_options.patch applied to StrataSLAM $(git -C StrataSLAM describe --tags)"
fi
