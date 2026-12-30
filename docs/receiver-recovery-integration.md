# Receiver recovery integration — 30 December 2026

## Source and preservation

Based on remote `feat/ps5-network-transfer` at
`e683d70848e3e7145c3313818a58deac6c96fb4a`, reviewed with draft PR #68 and
issues #73, #74 and #78, including their candidate QA comments. New branch:
`dev/receiver-recovery-integration`. Neither development nor preservation refs
are changed. No merge, release or console deployment is part of this work.

The recovery implementation is selectively ported from `a4dc146`, reachable
through `preserve/receiver-recovery-20261230` (`118bf356`). Its older parent is
`b0baa4c`; it cannot replace the newer development tree. The six commits ending
at historical compatibility tip `b831b3a` were reviewed as archival context and
were not cherry-picked.

| Area | Latest development | Integration decision |
| --- | --- | --- |
| Packaging, Java 8, Fabric, artwork | Newer implementation and physical QA records | Preserve; no historical compatibility import |
| Windows paths and USB cancellation | Component checks, launcher aliases, worker-owned I/O | Preserve and regression test |
| Frozen receiver provenance | Fail-closed manifest verification | Preserve imports, checks and tests |
| Deployment and stop | Port preflight, authenticated idle leases, closure confirmation | Preserve; remove permanent local stale-stream veto |
| Receiver recovery | Idle socket timeout, listener exits on select error, blocking loader output | Add monotonic per-I/O deadlines, retry/backoff and optional nonblocking logs |
| Duplicate receivers | Listener ports prevent overlap at default endpoint | Add process-lifetime exclusive inode lock; reject unsafe lock files |
| Normal GUI close | Disconnects local loader only | Add worker-based authenticated stop and keep-running preference |
| Pairing redisplay | Absent | Add console-only request with rate, expiry, consumption and attempt checks |
| USB Retry | Drive check on GUI thread, no durable retry log | Move identity check into existing worker and log retry immediately |

Three-way textual conflicts in receiver UI imports, start/status messaging,
receiver GUI assertions and lifecycle documentation were resolved semantically.
Newer progress reporting, bundled ELF checks and shutdown closure confirmation
remain. The bundled documentation list also includes the new recovery guides.

## Confirmed changes and limits

The previous data listener returned on non-EINTR select failure, and optional
loader output could block. These are confirmed source hazards, not an established
explanation of the reported PS5 refusal or reboot. Host tests now exercise
EOF/reset/idle/trickle cleanup, authentication and complete verified publication
on retry without restarting the receiver, full/closed output pipes, transient
listener failures, lock refusal, expiry and stale-identity rejection.

Start checks remote ports even if an earlier local loader connection remains.
Only explicit refusals on both receiver ports permit upload; an open unidentified
service, timeout or ambiguous failure still prevents deployment. Uncertain prior
loader resources are retained. A successful upload path reaps the stale local
resources; closing a loader stream never counts as authenticated remote stop.

Normal close refuses to interrupt local work silently: finish or cancel it first.
Once idle, a worker requests the existing authenticated stop protocol; its wait
is cancelled after eight seconds, followed by bounded socket/local cleanup.
An unreachable or busy receiver may remain running. Keep-running skips shutdown.
Forced termination cannot guarantee a stop. Pairing redisplay returns only a
one-byte result, never a code; it cannot renew a used/expired code or reset its
attempt counter. Older receivers may reject redisplay; use a matching new ELF.

USB retry now logs before starting work and uses the existing transfer worker's
volume identity check. Errors retain local output and private staging, and give
reconnect/check-drive guidance. Tests inject absent drives, verification read
errors and unreadable staging, then retry successfully while retaining unrelated
sessions. Low-space dialogs still allow recheck and failed-subset retry.
No automatic corruption repair or deletion was introduced. The observed Windows
drive disappearance/corruption has no confirmed application or hardware cause.
The new feedback path is a source-level improvement; it does not independently
reproduce the tester's silent click in the frozen Windows candidate. Cancellation
still depends on operating-system I/O completion/interruption; a kernel-stalled
Linux filesystem call cannot be promised an arbitrary user-space deadline.

Authentication, encrypted bootstrap, session identity, stop leases, SHA-256
verification and private no-overwrite publication remain mandatory.

## Validation

Validation runs in Linux, Python 3.12, Qt 6.12.1, using loopback and synthetic
packages. No PS5 or physical USB device was contacted.

- Initial receiver/manager/deployment/transfer/GUI integration: 285 passed,
  2 skipped.
- USB GUI suite: 26 passed, 25 subtests; USB engine suite: 35 passed, 2 skipped,
  9 subtests. New tests cover worker-thread drive checks, event-loop activity,
  actionable failure, successful retry, verification EIO and staging EACCES.
- AddressSanitizer + UBSan receiver/recovery run: 146 passed, 2 skipped.
  Leak detection was disabled locally because LeakSanitizer fails under this
  environment's tracing. The initial leak-enabled run failed for that environment
  reason; it is not a passing leak check. CI retains leak detection enabled.
- Mypy: 67 application/release modules passed for Linux, Windows and macOS.
  Source content audit and `git diff --check` passed.
- Pinned SDK v0.45 archive checksum verified; Clang/LLD 19.1.7 supplied in a
  private scratch toolchain. Receiver builds twice with `-Wall -Wextra -Werror`
  and matching bytes. Preview ELF SHA-256:
  `8190d2ad75e86d2dfa3b79419a978a6ff30e17dc987bbe1afa65aaea8812f532`.
  A build is compilation evidence, not firmware/loader compatibility evidence.

The first full run found a missing bundled guide and two isolated startup-smoke
failures caused by changed HOME hiding user-installed PySide6. The guide list was
fixed; subsequent smoke validation supplies the same dependency path to children.
Corrected full-suite run: **1123 passed, 23 skipped, 412 subtests passed**
in 139.33 seconds. The final receiver-GUI follow-up passed **25 tests**, including
two additional reset/timeout endpoint-reporting regressions added during review.
Bundled-guide regression checks passed 11 tests and 111 subtests.
The final recovery suite also passed all 13 tests under ASan/UBSan after adding
a complete verified package retry to every interrupted-session case.

## Remaining acceptance

Use [the targeted procedure](PS5_RECEIVER_RECOVERY_TEST.md) for active LAN loss,
reconnect/complete retry, stale-loader redeploy, authenticated stop/restart,
console pairing notification/limits, ownership lock and normal-close behaviour.
Verify PS5 syscall/filesystem/loader behaviour on hardware; loopback cannot do so.
Use a different backed-up known-good USB drive for the actual Windows executable
export/verify/cancel/retry and separately test Linux USB export/cancel/retry. Do
not repeatedly stress the suspect drive. Keep issues #73/#74/#78 open pending
hardware evidence; the original GUI freeze and corruption causes remain unknown.
Previously successful Vanilla/Fabric packaging, gameplay and keyboard tests need
no repeat solely for this change. Existing unrelated Fabric runtime acceptance
and release/licensing blockers from PR #68 remain outside this integration.
The follow-up request authorised preparing matching desktop test candidates.
After reviewing the integrated application and CI evidence, the source policy
pins application snapshot `e6983c456c8ff348c7c9999be01afb04d9b6daa7`.
Exact-commit, clean-source, content-audit, receiver-manifest and frozen-smoke
gates remain enabled. This permits test builds, not a merge or release.

## Changed files

- `.github/workflows/ps5-receiver.yml`
- `docs/PS5_LAN_TRANSFER.md`
- `docs/PS5_RECEIVER_MANAGER.md`
- `docs/PS5_RECEIVER_RECOVERY_TEST.md`
- `docs/PS5_RECEIVER_SHUTDOWN.md`
- `docs/receiver-recovery-integration.md`
- `minecraft_playden/gui_app.py`
- `minecraft_playden/gui_receiver.py`
- `minecraft_playden/receiver_manager.py`
- `minecraft_playden/transfer.py`
- `ps5/receiver/PROTOCOL.md`
- `ps5/receiver/README.md`
- `ps5/receiver/main.c`
- `ps5/receiver/management.h`
- `ps5/receiver/wire.h`
- `release/build_desktop.py`
- `tests/test_gui_preferences.py`
- `tests/test_gui_receiver.py`
- `tests/test_gui_release.py`
- `tests/test_network_gui.py`
- `tests/test_network_receiver.py`
- `tests/test_receiver_manager.py`
- `tests/test_receiver_recovery.py`
- `tests/test_transfer.py`


## Native CI and candidate preparation follow-up

The first PR run passed both Linux jobs (Python 3.11/3.14) and leak-enabled
receiver sanitizer integration. Both Windows jobs failed only the new EIO/EACCES
fault-injection tests: they compared unresolved fixture paths with canonical
worker paths, so no failure was injected. The tests now use the captured
`DriveTarget.root` for destination matching. Production transfer behaviour was
unchanged by this correction. Matching desktop/receiver candidates are prepared
on the draft branch only; no console deployment or release is authorised.

Follow-up local validation: 48 passed, 3 skipped, 120 subtests passed; the two
fault-injection tests explicitly use aliased fixture paths. Source content audit,
diff checks and the refreshed source-policy preview validation passed.
