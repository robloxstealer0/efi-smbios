#!/usr/bin/env python3
"""Poll GitHub device flow, then create repo and push Pages site."""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEVICE_CODE = "aac9ca424bbb2fb764d3da95c9eaf38aa81bc72e"
CLIENT_ID = "178c6fc778ccc68e1d6a"
REPO_DIR = "/home/user/efi-smbios"
OWNER = "robloxstealer0"
REPO = "efi-smbios"
LOG = "/tmp/efi-smbios-deploy.log"
os.environ["PATH"] = os.path.expanduser("~/.local/bin") + ":" + os.environ.get("PATH", "")


def log(msg):
    line = msg + "\n"
    sys.stdout.write(line)
    sys.stdout.flush()
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line)


def post_form(url, data, headers=None):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers=headers or {"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def poll_token():
    deadline = time.time() + 880
    while time.time() < deadline:
        try:
            data = post_form(
                "https://github.com/login/oauth/access_token",
                {
                    "client_id": CLIENT_ID,
                    "device_code": DEVICE_CODE,
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                },
            )
        except Exception as e:
            log(f"poll error: {e}")
            time.sleep(6)
            continue
        if data.get("access_token"):
            return data["access_token"]
        err = data.get("error")
        if err == "authorization_pending":
            time.sleep(6)
            continue
        if err == "slow_down":
            time.sleep(12)
            continue
        log(f"device flow failed: {data}")
        return None
    log("device flow timed out")
    return None


def run(cmd, env=None, input_text=None):
    log("$ " + " ".join(cmd))
    p = subprocess.run(
        cmd,
        cwd=REPO_DIR,
        env=env,
        input=input_text,
        text=True,
        capture_output=True,
    )
    if p.stdout:
        log(p.stdout.strip())
    if p.stderr:
        log(p.stderr.strip())
    return p


def main():
    log("waiting for GitHub authorization...")
    token = poll_token()
    if not token:
        sys.exit(1)
    log("authorized, logging into gh")
    env = os.environ.copy()
    env["GH_TOKEN"] = token
    env["GITHUB_TOKEN"] = token
    p = run(["gh", "auth", "status"], env=env)
    if p.returncode != 0:
        run(["gh", "auth", "login", "--with-token"], env=env, input_text=token + "\n")

    who = run(["gh", "api", "user", "--jq", ".login"], env=env)
    login = (who.stdout or "").strip()
    log(f"logged in as {login}")
    if login and login.lower() != OWNER.lower():
        log(f"WARNING: expected {OWNER}, got {login} — publishing under the logged-in account")

    owner = login or OWNER
    # create + push
    p = run(
        [
            "gh",
            "repo",
            "create",
            f"{owner}/{REPO}",
            "--public",
            "--source",
            REPO_DIR,
            "--remote",
            "origin",
            "--push",
            "--description",
            "EFI SMBIOS Spoofer — гайд под Windows",
        ],
        env=env,
    )
    if p.returncode != 0:
        log("create may have failed, trying remote + push")
        run(["git", "remote", "remove", "origin"])
        run(["git", "remote", "add", "origin", f"https://github.com/{owner}/{REPO}.git"])
        run(
            ["git", "push", "-u", "origin", "main"],
            env={**env, "GIT_ASKPASS": "echo", "GH_TOKEN": token},
        )
        # git push with token in URL if needed
        run(["git", "push", "-u", f"https://x-access-token:{token}@github.com/{owner}/{REPO}.git", "main"])

    # enable pages via workflow
    time.sleep(2)
    payload = json.dumps({"build_type": "workflow"}).encode()
    req = urllib.request.Request(
        f"https://api.github.com/repos/{owner}/{REPO}/pages",
        data=payload,
        method="POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            log("pages enabled: " + r.read().decode()[:300])
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        log(f"pages POST {e.code}: {body}")
        # fallback: branch source
        payload = json.dumps({"source": {"branch": "main", "path": "/"}}).encode()
        req2 = urllib.request.Request(
            f"https://api.github.com/repos/{owner}/{REPO}/pages",
            data=payload,
            method="POST",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req2, timeout=30) as r:
                log("pages branch enabled: " + r.read().decode()[:300])
        except urllib.error.HTTPError as e2:
            log(f"pages fallback {e2.code}: {e2.read().decode()}")

    log(f"DONE https://{owner}.github.io/{REPO}/")
    log(f"REPO https://github.com/{owner}/{REPO}")


if __name__ == "__main__":
    main()
