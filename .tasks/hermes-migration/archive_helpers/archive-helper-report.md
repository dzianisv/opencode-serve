# Hermes archive helper handoff

The existing full archive is reported verified by the parent. The board delta has **not** been run. Do not run it until the parent has stopped all writers and proved SQLite consistency. This helper never deletes the source.

## Board delta: start only after the parent gate

The parent must first stop all board/gateway watchers and prove no SQLite connections remain and the WAL is zero or that the database plus WAL/SHM is a consistent capture. The helper does **not** establish SQLite consistency or quiesce services. Keep writers stopped throughout scanning, archive creation, verification and the parent's final full-source comparison.

From the laptop, in `/Users/engineer/workspace/agents-serve`:

```bash
umask 077
mkdir -p -m 700 "$HOME/.local/state/hermes-archive"
nohup bash .tasks/hermes-migration/archive_helpers/run-on-ci.sh --ci-board-delta > "$HOME/.local/state/hermes-archive/board-delta-$(date +%Y%m%d-%H%M%S)-$$.log" 2>&1 < /dev/null &
```

Fixed selection: root `.hermes` header, required root `kanban.db`, optional root `kanban.db-wal` and `kanban.db-shm`, and required recursive `.openclaw-kanban-wake`. No other root entry is selected. The required database must be a regular file and wake state must be a directory; optional sidecars, when present, must be regular files. GNU tar reads the original source directly and preserves its actual numeric ownership, including UID/GID 1002 where applicable. No source-side DB copy is made. This is a **delta**, not a replacement for the full archive or a claim that unrelated source files are unchanged.

Final guarded delta output on `root@169.58.222.249`: `/var/backups/hermes/dev-1/hermes-native-board-20261116-final.tar.bz2.age`. The first verified delta without `-final` remains intact as a prior snapshot; an uncoordinated gateway restart changed metadata afterward. A temporary systemd start guard now protects the final cutover. Output cannot overwrite the full archive or an existing delta. `BOARD_EVIDENCE_DIR` identifies that run's private manifests. Combine the verified delta with the original manifest and compare the entire current source; do not ignore unrelated changes.

Keep the laptop and connection alive. The dedicated agent key expires after **90 minutes** and its agent is killed on exit; source scanning, archive creation and the post-scan use separate SSH connections. If a later connection starts after expiry, the job fails closed. An interrupted/failed job keeps the encrypted partial and evidence and refuses to overwrite it; inspect and decide manually what to do. Do not treat a partial as verified.

Full archive: `/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age` on `root@169.58.222.249` (`openclaw-lxd-3`). The original CI target ran low on disk and is no longer used. Private `run-*` directories alongside the archive contain mode-600 manifests and diagnostics, including sensitive filenames; don't publish them. The job's safe output ends with `VERIFIED` plus totals and encrypted archive SHA-256 only after all checks succeed. Independently check the log, exit status and digest before any deletion; this helper does not authorize deletion.

## Method and gates

- A private forwarded SSH agent holds the existing laptop key for 90 minutes. The backup-host-to-source connection pins the existing laptop `known_hosts` entry for `109.123.252.30` and explicitly disables further agent forwarding. No private SSH key is copied to either server. Backup-host root must be trusted with forwarded-agent access for the job's lifetime.
- CI makes a native age identity in its own mode-700 `/run/hermes-archive-*` directory (confirmed tmpfs), mode 600. The output is encrypted to both the laptop SSH public key and this temporary identity. CI decrypts and verifies with the temporary identity, then normally unlinks the temporary directory on exit. SIGKILL, host crash, or power loss can leave it until tmpfs cleanup; inspect only this job's own directory if interrupted. The encrypted archive remains decryptable with the laptop SSH key. The preflight tests dual-recipient encryption and temporary-identity decryption, **not** laptop-key decryption of the CI archive.
- Full mode streams the entire `.hermes` tree without excludes. Board mode uses GNU tar positional `--no-recursion` for the root header, then `--recursion` for the fixed selected paths. Python compresses ordered 8 MiB chunks into concatenated standard bzip2 members using at most two workers on the source. CI encrypts the stream. Tar and age must both succeed. GNU tar uses POSIX format, numeric owners, ACL/xattr/SELinux options, and `--atime-preserve=system`.
- A source pre-scan hashes each regular-file path and rejects unsupported types such as Unix sockets before starting tar. Post-scan checks paths, types, ownership, mode, size, mtime, ctime, inode/link identity and xattrs. Verification decrypts/authenticates, decompresses every bzip2 member, rejects unsafe or duplicate paths, checks every regular-file digest, hardlinks, symlinks, device numbers and available stored metadata/xattrs, and requires all manifest entries. The source is not locked: metadata comparisons cannot rule out every possible race. Keep writers stopped through verification.
- **Limitations:** POSIX ACL xattrs deliberately fail the scan rather than claim unverified ACLs. Access times are not compared; symlink reads can change them. Some filesystem-specific xattr encodings may fail closed. Creation/birth time, filesystem flags, sparse allocation, and full restore fidelity are not verified. Thus `VERIFIED` is not proof that every possible filesystem metadata attribute was preserved. Do not delete the source until these limitations are accepted or separately resolved and recovery is tested.
- The selected backup host has a 20 GiB free-space floor; output is additionally capped at free space at archive start minus that reserve. Manifest writes check the same floor. The estimate of 6.5 GiB is not a guarantee. Other workloads can consume disk concurrently. Fresh parent preflight found 67,235,672,064 available bytes on the selected host; recheck before running. Receiver/verification runs at nice 10. Output already present causes a safe refusal. Tar child environments remove TAR_OPTIONS; the hostile --remove-files regression fixture passed without deleting its source.
- Laptop fallback is implemented with a 3 GiB floor at `~/.local/state/hermes-archive/hermes-20261115.tar.bz2.age`, but the source-to-laptop link is about 1 MiB/s even with remote compression. CI is preferred.

## Preparation tests

Run from the repository root:

```bash
bash .tasks/hermes-migration/archive_helpers/run-on-ci.sh --ci-preflight
bash .tasks/hermes-migration/archive_helpers/run-on-ci.sh --ci-self-test
```

The board-mode Linux fixture passed on the backup host under `/run`: GNU tar and manifest had exactly 7 selected entries with WAL/SHM and 5 without them; neighboring files stayed out. It checked root/DB ownership UID/GID 1002, mode and xattrs, wake cursor content, missing required paths, corruption, source changes and hostile `TAR_OPTIONS=--remove-files` without removing fixture data. The original full-mode fixture also passed on Linux and the laptop. These are fixture results only; the production delta and its permanent-key proof are **not yet verified**.

## Independent permanent-key proof after VERIFIED

The verified receipt includes `archive_sha256`, `compressed_plaintext_prefix_bytes` and `compressed_plaintext_prefix_sha256`. The last two describe up to the first MiB of decrypted **compressed** bytes during the fully authenticated CI verification, not file contents. To prove that the laptop SSH identity decrypts the exact real artifact, first compare `sha256sum` of the CI archive to the receipt. Then copy only the first 2 MiB of ciphertext over SSH and compare its ciphertext SHA-256 on both ends. Decrypt that prefix locally with `/opt/homebrew/bin/age -d -i ~/.ssh/id_ed25519`; hash exactly the receipt's prefix byte count of its stdout and compare to the receipt. Keep plaintext in memory, not a file. The commands below use the full archive path; replace it with the board delta path for a delta proof.

Example for a real archive larger than 2 MiB (set `N` and `EXPECTED` to the receipt values; the SSH public key is never needed in this step):

```bash
ssh root@169.58.222.249 'sha256sum /var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age'
ssh root@169.58.222.249 'head -c 2097152 /var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age | sha256sum'
export N=1048576 EXPECTED='<compressed_plaintext_prefix_sha256 from VERIFIED>'
set -o pipefail
ssh root@169.58.222.249 'head -c 2097152 /var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age' | python3 -c 'import hashlib,os,subprocess,sys; c=sys.stdin.buffer.read(); n=int(os.environ["N"]); p=subprocess.run(["/opt/homebrew/bin/age","-d","-i",os.path.expanduser("~/.ssh/id_ed25519")],input=c,capture_output=True); h=hashlib.sha256(p.stdout[:n]).hexdigest(); print("ciphertext_prefix_sha256="+hashlib.sha256(c).hexdigest()); print("compressed_plaintext_prefix_sha256="+h); sys.exit(0 if len(c)==2097152 and len(p.stdout)>=n and h==os.environ["EXPECTED"] else 1)'
```

Confirm both ciphertext prefix hashes match and the whole-file hash equals the receipt. The truncated local age command is expected to return nonzero internally: this prefix test is **not** an independent authentication of the complete archive. The matching plaintext prefix proves the laptop key can unwrap this archive's file key; full authentication and file verification are the preceding CI checks. Do not use this proof if the archive changed between checks. A local 3 MiB fixture confirmed this truncated-prefix method with the laptop SSH identity; the production artifact has not been tested.
