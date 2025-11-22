#!/usr/bin/env python3
import os
import sys
import json
import subprocess
import urllib.request
import urllib.error
import urllib.parse
import argparse

# --- Configuration ---
# These can be set via args or environment variables
# GITHUB_TOKEN
# GITEA_TOKEN
# GITEA_URL (e.g., https://gitea.your-domain.com)
# GITEA_ORG (The organization to mirror to)

def log(msg):
    print(f"[Bulk Mirror] {msg}")

def make_request(url, headers, data=None, method='GET'):
    if data:
        data = json.dumps(data).encode('utf-8')
    
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            # Some endpoints might return 204 No Content
            if response.status == 204:
                return None, None
            return json.loads(response.read().decode('utf-8')), None
    except urllib.error.HTTPError as e:
        return None, e

def inject_auth(url, user, token):
    """
    Injects username and token into the URL for HTTP/HTTPS authentication.
    Handles both http:// and https:// schemes correctly.
    """
    parsed = urllib.parse.urlparse(url)
    
    safe_user = urllib.parse.quote(user, safe='')
    safe_token = urllib.parse.quote(token, safe='')
    
    # Extract host part (everything after optional @)
    host_part = parsed.netloc.split('@')[-1]
    
    new_netloc = f"{safe_user}:{safe_token}@{host_part}"
    
    new_parts = parsed._replace(netloc=new_netloc)
    return urllib.parse.urlunparse(new_parts)

def get_github_user(token):
    """
    Fetches the authenticated GitHub username.
    """
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    data, err = make_request("https://api.github.com/user", headers)
    if err:
        log(f"Error fetching GitHub user: {err}")
        return None
    return data.get('login')

def get_gitea_user(base_url, token):
    """
    Fetches the authenticated Gitea username.
    """
    headers = {
        "Authorization": f"token {token}",
        "Content-Type": "application/json"
    }
    data, err = make_request(f"{base_url}/api/v1/user", headers)
    if err:
        log(f"Error fetching Gitea user: {err}")
        return None
    # Gitea API usually returns 'login' or 'username'
    return data.get('login') or data.get('username')

def get_github_repos(token, fetch_type='all'):
    """
    Fetches all repositories for the authenticated user.
    Follows pagination.
    """
    repos = []
    page = 1
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    base_url = "https://api.github.com/user/repos"
    
    while True:
        url = f"{base_url}?page={page}&per_page=100&type={fetch_type}"
        log(f"Fetching GitHub repos page {page}...")
        data, err = make_request(url, headers)
        
        if err:
            log(f"Error fetching GitHub repositories: {err}")
            sys.exit(1)

        if not data:
            break
            
        repos.extend(data)
        if len(data) < 100:
            break
        page += 1
        
    return repos

def ensure_gitea_repo(base_url, token, org_name, repo_name):
    """
    Creates the repository in Gitea if it doesn't exist.
    Targeting an Organization.
    """
    headers = {
        "Authorization": f"token {token}",
        "Content-Type": "application/json"
    }
    
    # API Endpoint for creating a repo in an organization
    url = f"{base_url}/api/v1/orgs/{org_name}/repos"
    
    payload = {
        "name": repo_name,
        "private": True, # Defaulting to private for backups
        "description": f"Mirror of {repo_name} from GitHub"
    }
    
    data, err = make_request(url, headers, data=payload, method='POST')
    
    if err:
        if err.code == 409:
            # 409 Conflict means repository already exists
            pass
        elif err.code == 422:
             # Sometimes 422 is returned for existing objects in some versions
             pass
        else:
            log(f"Failed to create repository {repo_name} in {org_name}: {err}")
            # We continue, because maybe it exists but API response was weird, 
            # or we'll fail at push stage.
            return False
    else:
        log(f"Created new Gitea repository: {org_name}/{repo_name}")
        
    return True

def mirror_repo(source_url, target_url, repo_name, temp_dir):
    repo_dir = os.path.join(temp_dir, repo_name + ".git")
    
    # Environment to disable interactive prompts
    git_env = os.environ.copy()
    git_env["GIT_TERMINAL_PROMPT"] = "0"
    
    # Clean existing
    if os.path.exists(repo_dir):
        subprocess.run(["rm", "-rf", repo_dir])
        
    os.makedirs(temp_dir, exist_ok=True)
    
    log(f"[{repo_name}] Cloning from GitHub...")
    # Clone mirror
    cmd_clone = ["git", "clone", "--mirror", source_url, repo_dir]
    res = subprocess.run(cmd_clone, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=git_env)
    if res.returncode != 0:
        log(f"[{repo_name}] Clone failed: {res.stderr.decode()}")
        return False

    log(f"[{repo_name}] Pushing to Gitea...")
    # Push mirror
    cmd_push = ["git", "push", "--mirror", target_url]
    res = subprocess.run(cmd_push, cwd=repo_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=git_env)
    if res.returncode != 0:
        log(f"[{repo_name}] Push failed: {res.stderr.decode()}")
        return False
        
    # Cleanup
    subprocess.run(["rm", "-rf", repo_dir])
    log(f"[{repo_name}] Success.")
    return True

def main():
    parser = argparse.ArgumentParser(description="Bulk mirror GitHub repos to Gitea")
    parser.add_argument("--github-token", required=True, help="GitHub Personal Access Token")
    parser.add_argument("--gitea-token", required=True, help="Gitea Access Token")
    parser.add_argument("--gitea-url", required=True, help="Gitea Instance URL (e.g. https://gitea.your-domain.com)")
    parser.add_argument("--gitea-org", required=True, help="Target Gitea Organization")
    parser.add_argument("--temp-dir", default="/tmp/git-mirror", help="Temporary directory for cloning")
    
    args = parser.parse_args()
    
    # 1. Get GitHub User
    log("Authenticating with GitHub...")
    github_user = get_github_user(args.github_token)
    if not github_user:
        log("Failed to authenticate with GitHub. Check your token.")
        sys.exit(1)
    log(f"Authenticated as GitHub user: {github_user}")

    # 2. Get Gitea User
    log("Authenticating with Gitea...")
    gl_base = args.gitea_url.rstrip("/")
    gitea_user = get_gitea_user(gl_base, args.gitea_token)
    if not gitea_user:
        log("Failed to authenticate with Gitea. Check your token and URL.")
        sys.exit(1)
    log(f"Authenticated as Gitea user: {gitea_user}")

    # 3. Get GitHub Repos
    log("Fetching GitHub repositories...")
    repos = get_github_repos(args.github_token)
    log(f"Found {len(repos)} repositories.")
    
    if len(repos) == 0:
        log("Warning: No repositories found. Please check your GitHub Token permissions.")
        log("- Classic Token: Ensure 'repo' scope is checked.")
        log("- Fine-grained Token: Ensure 'All repositories' (or specific ones) are selected.")
    
    # 4. Iterate
    for repo in repos:
        name = repo['name']
        clone_url = repo['clone_url'] # https://github.com/user/repo.git
        
        # Inject auth into clone URL
        auth_clone_url = inject_auth(clone_url, github_user, args.github_token)
        
        # Construct Target URL
        target_repo_url = f"{gl_base}/{args.gitea_org}/{name}.git"
        
        # Inject auth into target URL
        auth_target_url = inject_auth(target_repo_url, gitea_user, args.gitea_token)
        
        log(f"Processing {name}...")
        
        # Ensure repo exists in Gitea
        ensure_gitea_repo(gl_base, args.gitea_token, args.gitea_org, name)
        
        # Mirror
        mirror_repo(auth_clone_url, auth_target_url, name, args.temp_dir)

if __name__ == "__main__":
    main()
