# Archive code review — STOPPED

Stopped on explicit user instruction. Review incomplete; no production approval. No further remote calls or operations after the stop.

Reviewed helper SHA-256: `efbeed32241a5e677e0e8fa3e91f2c2a415217b6d6366465221c97905b3c5d45`.

## Confirmed P1

`hermes_archive.py:180–184`: tar inherits `TAR_OPTIONS`. A disposable CI fixture with `TAR_OPTIONS=--remove-files` returned compression exit **0** and deleted both its fixture file and `.hermes` directory. This violates the helper's source-preservation guarantee if that environment option is present.

Resolved on explicit resume: parent removed `TAR_OPTIONS` from the child environment and reran the hostile fixture on the prior CI host. Result: `tar_options_regression_exit=0 source_preserved=true archive_payload_exact=true`. No real source was accessed or deleted.

## Tests completed before stop

- Actual helper self-test passed on disposable CI fixtures: hashes, links, xattr, corruption, unsafe path, restored-mtime mutation, socket rejection and prefix receipt.
- Existing-output protection and initial/live disk-reserve rejection passed.
- A real POSIX ACL fixture was rejected during prescan as required.
- Local dual-recipient fixture confirmed the documented permanent SSH-key prefix proof, including the expected nonzero truncated-decrypt exit.
- Python compile and shell syntax checks passed.

No real Hermes source reads, service changes, channel sends, production archive, migration or deletion were performed by this review. Temporary test fixtures were cleaned up before the stop.
