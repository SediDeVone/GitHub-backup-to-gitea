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

# Ensure working directory exists
mkdir -p "$WORK_DIR"

echo "Starting mirror process for $REPO_NAME..."

if [ -d "$REPO_DIR" ]; then
    echo "Directory $REPO_DIR exists. Cleaning up to ensure fresh clone..."
    rm -rf "$REPO_DIR"
fi

# 1. Clone the source repository as a mirror (bare repository)
echo "Cloning from source..."
git clone --mirror "$SOURCE_URL" "$REPO_DIR"

cd "$REPO_DIR"

# 2. Push to the target repository
echo "Pushing to target..."
git push --mirror "$TARGET_URL"

# 3. Cleanup
echo "Cleaning up..."
cd ..
rm -rf "$REPO_DIR"

echo "Mirror complete!"
