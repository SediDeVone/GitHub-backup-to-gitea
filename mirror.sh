#!/bin/bash

# Usage: ./mirror.sh <SOURCE_REPO_URL> <TARGET_REPO_URL> [TEMP_DIR]
# Example: ./mirror.sh https://user:token@github.com/user/repo.git https://token@gitea.com/org/repo.git

set -e

SOURCE_URL="$1"
TARGET_URL="$2"
WORK_DIR="${3:-/tmp/git-mirror}"

if [ -z "$SOURCE_URL" ] || [ -z "$TARGET_URL" ]; then
    echo "Usage: $0 <SOURCE_REPO_URL> <TARGET_REPO_URL> [TEMP_DIR]"
    exit 1
fi

REPO_NAME=$(basename "$SOURCE_URL")
REPO_DIR="$WORK_DIR/$REPO_NAME"

mkdir -p "$WORK_DIR"

echo "Starting mirror process for $REPO_NAME..."

if [ -d "$REPO_DIR" ]; then
    echo "Directory $REPO_DIR exists. Cleaning up to ensure fresh clone..."
    rm -rf "$REPO_DIR"
fi

echo "Cloning from source..."
git clone --bare "$SOURCE_URL" "$REPO_DIR"

cd "$REPO_DIR"

if [ -z "$(git for-each-ref refs/heads refs/tags)" ]; then
    echo "Repository has no branches or tags; skipping push."
else
    echo "Pushing to target..."
    git push --prune "$TARGET_URL" '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*'
fi

echo "Cleaning up..."
cd ..
rm -rf "$REPO_DIR"

echo "Mirror complete!"
