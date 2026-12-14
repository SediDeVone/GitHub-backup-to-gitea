# GitHub to Gitea Mirror Backup

This project provides a solution to backup/mirror a GitHub repository to a self-hosted Gitea instance. It is designed to be used with automation tools like [n8n](https://n8n.io/).

## Overview

The core logic is encapsulated in `mirror.sh`, which performs a fresh `git clone --bare` from the source and `git push --prune` of all branches (`refs/heads/*`) and tags (`refs/tags/*`) to the destination. This ensures that all branches and tags are perfectly synced while avoiding GitHub's read-only `refs/pull/*` refs that Gitea rejects.

## Usage

### Script Usage

```bash
./mirror.sh <SOURCE_URL_WITH_AUTH> <TARGET_URL_WITH_AUTH>
```

**Example:**

```bash
./mirror.sh "https://github_user:github_token@github.com/org/repo.git" "https://gitea_token@gitea.example.com/org/repo.git"
```

> **Note:** For private repositories, you must include the username and Personal Access Token (PAT) in the URL.

## Bulk Mirroring (Recommended)

For users with multiple repositories (e.g., ~50), use `bulk_mirror.py`. This script automatically fetches all repositories from your GitHub account and mirrors them to a specified Gitea Organization.

### Features
*   **Auto-Discovery:** Fetches all repositories from the authenticated GitHub user.
*   **Auto-Creation:** Creates the repository in Gitea if it doesn't exist.
*   **Dependency-Free:** Written in standard Python 3 (no `pip install` required).

### Usage

```bash
python3 bulk_mirror.py \
  --github-token "YOUR_GITHUB_PAT" \
  --gitea-token "YOUR_GITEA_TOKEN" \
  --gitea-url "https://gitea.example.com" \
  --gitea-org "backup-org"
```

### n8n Integration (Bulk)

1.  **Trigger: Schedule** (Daily)
2.  **Action: Execute Command**
    *   **Command:**
        ```bash
        python3 /path/to/bulk_mirror.py \
          --github-token "$GITHUB_TOKEN" \
          --gitea-token "$GITEA_TOKEN" \
          --gitea-url "https://gitea.your-domain.com" \
          --gitea-org "my-backups"
        ```

## Single Repository Mirror

The `mirror.sh` script is useful for single repository mirroring or custom workflows.

## Requirements

*   `git` must be installed in the environment where the script runs (the n8n container usually has git installed, or you can install it via a custom Docker image).
*   Network access to both GitHub and the self-hosted Gitea instance.
## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
