#!/usr/bin/env python3
"""Generate once through the pinned UI and secure the resulting local download.

Only public fingerprints and nonsecret status leave this process. Browser command
output and OpenSSL stderr are always captured, including on failure.
"""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import threading
import time


PRIVATE = Path.home() / ".local/state/hermes-migration-app-key-rotation-20261116"
METADATA = PRIVATE / "new-key-metadata.json"
DOWNLOADS = Path.home() / "Downloads"


def save_metadata(data):
    temp = PRIVATE / "new-key-metadata.json.pending"
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as out:
        json.dump(data, out, indent=2)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, METADATA)


def public_fingerprint(path):
    check = subprocess.run(
        ["openssl", "pkey", "-in", str(path), "-check", "-noout"],
        capture_output=True, timeout=15,
    )
    if check.returncode:
        raise RuntimeError("downloaded_key_validation_failed")
    public = subprocess.run(
        ["openssl", "pkey", "-in", str(path), "-pubout", "-outform", "DER"],
        capture_output=True, timeout=15,
    )
    if public.returncode or not public.stdout:
        raise RuntimeError("public_fingerprint_derivation_failed")
    digest = hashlib.sha256(public.stdout).digest()
    return digest.hex(), base64.b64encode(digest).decode("ascii")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=["software-engineer", "reviewer"])
    parser.add_argument("ref")
    args = parser.parse_args()
    os.umask(0o077)
    os.chmod(PRIVATE, 0o700)
    data = json.loads(METADATA.read_text())
    if not all(a["app_id_verified"] and a["old_key_card_verified"] for a in data["apps"]):
        raise RuntimeError("both_app_identities_must_be_verified")
    app = next(a for a in data["apps"] if a["role"] == args.role)
    destination = Path(app["intended_file_path"])
    if destination.exists() or destination.is_symlink():
        raise RuntimeError("refusing_to_overwrite_destination")
    if app.get("generation_attempted"):
        raise RuntimeError("generation_already_attempted_reconcile_without_retry")
    baseline = {p.name for p in DOWNLOADS.iterdir()}
    app["generation_attempted"] = True
    app["generation_attempted_unix"] = time.time()
    data["status"] = "generation_in_progress"
    save_metadata(data)

    # Move the browser's completed file immediately, independently of CLI latency.
    result = {}

    def secure_download():
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            candidates = [p for p in DOWNLOADS.glob("*.pem")
                          if p.name not in baseline
                          and p.name.startswith(app["expected_slug"] + ".")]
            if len(candidates) > 1:
                result["error"] = "multiple_matching_downloads_reconcile_without_generation"
                return
            if candidates:
                source = candidates[0]
                try:
                    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
                    try:
                        info = os.fstat(fd)
                        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_size == 0:
                            raise RuntimeError("download_not_owned_nonempty_regular_file")
                        os.fchmod(fd, 0o600)
                        os.link(source, destination, follow_symlinks=False)
                        if destination.stat().st_ino != info.st_ino:
                            raise RuntimeError("download_changed_during_move")
                        source.unlink()
                    finally:
                        os.close(fd)
                    result["download_name"] = source.name
                    result["bytes"] = info.st_size
                    result["file_path"] = str(destination)
                    result["mode"] = oct(stat.S_IMODE(destination.stat().st_mode))
                    return
                except Exception:
                    result["error"] = "secure_download_move_failed"
                    return
            time.sleep(0.1)
        result["error"] = "download_not_found_no_generation_retry"

    watcher = threading.Thread(target=secure_download, daemon=True)
    watcher.start()
    command = ["npx", "-y", "@vibebrowser/cli", "--remote", os.environ["VIBE_REMOTE"],
               "--page-id", str(data["task_tab_target_id"]), "--json", "click", args.ref]
    try:
        clicked = subprocess.run(command, capture_output=True, timeout=60)
        app["generation_cli_returncode"] = clicked.returncode
    except subprocess.TimeoutExpired:
        app["generation_cli_timed_out"] = True
    watcher.join(timeout=95)
    app["download_capture"] = result
    if "file_path" in result:
        app["file_path"] = result["file_path"]
        hex_digest, b64_digest = public_fingerprint(destination)
        if b64_digest == app["expected_old_public_sha256_base64"]:
            raise RuntimeError("replacement_matches_old_key_unexpectedly")
        app["new_public_sha256_hex"] = hex_digest
        app["new_public_sha256_base64"] = b64_digest
        app["new_fingerprint"] = "SHA256:" + b64_digest
        app["local_key_validated"] = True
        data["keys_generated"] = sum(bool(a.get("local_key_validated")) for a in data["apps"])
        data["status"] = "downloads_captured_pending_ui_fingerprint_confirmation"
    else:
        data["status"] = "generation_attempt_requires_reconciliation"
    save_metadata(data)
    print(json.dumps({"role":args.role,"download_secured":"file_path" in result,
                      "public_fingerprint":app.get("new_fingerprint"),
                      "error":result.get("error"),"generation_must_not_be_repeated":True}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Never render exception messages/tracebacks: subprocess arguments or
        # browser output may include credentials. No secret content is logged.
        print(json.dumps({"ok":False,"error_type":type(error).__name__,
                          "reconcile_metadata_and_downloads_before_any_retry":True}))
        raise SystemExit(1)
