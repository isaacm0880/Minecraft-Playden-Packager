# Receiver recovery — issues #73 and #74

This is a focused physical check of build `recovery-1` on
`feat/ps5-network-transfer`. It is not a release audit. Hardware acceptance is
pending; no PS5 was contacted while implementing or running host tests.

Maintainer evidence before this change: disconnecting the PS5 during transfer
reported failure, retained local output and did not freeze the GUI. After
reconnection, pairing on TCP 9026 returned `ConnectionRefusedError [Errno 111]`.
Payload Manager showed an unidentified `payload.elf`. This does not establish
which process ran the receiver, whether it returned, or why its listener closed.
Do not treat a generic name as receiver identity or terminate it on that basis.

## Implementation and remaining uncertainty

The data loop previously returned on a non-EINTR select failure. Session error
and cleanup logging could also block on the loader's stdout stream after network
loss. These are confirmed source-level recovery hazards, not a proven diagnosis
of the physical refusal. Now both select loops back off and retry; optional loader
output is nonblocking. Checked socket timeouts and monotonic I/O deadlines bound
stalled/trickling clients before cleanup releases the session and clears busy.
The independent authenticated control listener still refuses Stop while busy.

The original one-hour lifetime is preserved, including allowing the active
connection to finish before expiry. Expiry returns normally, closes both
listeners, clears credentials and releases ownership; it is not an indefinite
credential extension. Pairing expiry, attempt limits, authentication, stop leases
and package verification/publication rules are unchanged.

Updated receivers hold a nonblocking exclusive lock on
`/data/playden-packager-receiver.lock` before creating listeners. All updated
instances use this same file even with different data/control ports. The file is
empty and deliberately remains after exit; the OS lock is released by close or
process exit. Never delete it as a recovery action: unlinking a held lock inode
would undermine duplicate prevention. An invalid/symlinked/misowned lock fails
startup safely. Older receivers do not implement this lock; occupied receiver
ports still prevent deployment. An unreachable or unidentified service is never
force-stopped.

The receiver requests `playden-recv` in both thread entry points through
`SYS_thr_set_name(-1, ...)`. Its public loader log includes PID, naming errno and
build. The installed SDK successfully links this call. The
[loader's raw upload handler](https://github.com/ps5-payload-dev/elfldr/blob/master/socksrv.c)
defaults to `payload.elf`; its
[process-name setter](https://github.com/ps5-payload-dev/elfldr/blob/master/elfldr.c)
uses the thread-name syscall. Changing the ELF's filename alone therefore does
not name a raw upload. Payload Manager display, truncation/caching, and loaders
that execute inside another process remain hardware-dependent. No kernel memory
patching, process search, PID signalling or name-based killing was added. If the
name remains generic, record the loader/firmware and naming errno rather than
claiming identification.

## Build to use

The local development artifact is
`build/receiver-recovery-73-74/minecraft_playden_receiver.elf` (207984 bytes).
SHA-256:

```text
937fa04d2320dc893b9ef7f7ca618a4ebc9451e45ae6ccc87a667124d45a0a5c
```

`SHA256SUMS` and `build-info.json` alongside it record source hashes, the base
commit, dirty working tree, local SDK location and build options. This is a local
SDK build, not a published or release-manifest-bound distribution. The same ELF
is at `ps5/receiver/minecraft_playden_receiver.elf`. Neither build deploys it.

Launch the GUI from this checkout with `.venv/bin/python -m minecraft_playden.gui`.
Select the ELF above under **Transfer advanced options**, check the PS5 address,
and use the already-running loader (normally 9021), data port 9025 and control
port 9026. Use one existing valid local package large enough to interrupt during
Sending. Choose fresh destination names for retries; retain local output.

## Targeted physical procedure

1. **Identify the updated receiver.** With the console online, click **Start
   Receiver**. Expect authenticated Running and build `recovery-1`. Check Payload
   Manager for `playden-recv` and record its PID plus loader/firmware. Refresh
   repeatedly, including during a transfer, and confirm the name does not revert
   when the control thread runs. A notification containing the requested name
   alone is not proof that Payload Manager accepted it.
2. **Interrupt during Sending.** Start sending the local package, disconnect
   the PS5's LAN for at least 20 seconds, and interact with the window while it
   fails. Expect a responsive GUI, failure/Unknown status, disabled Send/Stop
   until authenticated refresh, and retained local output. The uncommitted
   destination must not appear as a completed import. Reconnect using the same
   PS5 IP and click **Refresh status**. Expect the same authenticated session to
   become idle/ready after cleanup; pairing again should not be necessary. Send
   again under a fresh name and confirm one successful publication receipt.
3. **Restart without reboot.** While idle, click **Stop Receiver**. Expect
   Stopped only after acknowledgement and refusal from both listener ports.
   Click **Start Receiver** again. Expect a fresh authenticated session/code,
   build `recovery-1`, and one active receiver, without restarting the PS5 or
   loader. Repeat once after another interrupted send. If both ports refuse but
   the old loader stream remains connected, Start must recheck the ports and
   recover rather than permanently blocking on that stale stream.
4. **Refuse duplicates safely.** While the updated receiver is idle, submit
   the same unpatched ELF once more using the loader's normal manual deployment
   tool. Expect the second payload to return with `ownership lock unavailable`,
   without a new pairing notification or listener. The first GUI session must
   still authenticate and send. Do not stop other payloads to make this pass.
   A second upload is intentionally not a restart command. Host tests also
   cover this lock with different ports and during an active stage.
5. **Redisplay without renewal.** After Stop, launch the unpatched ELF manually
   and use **Show pairing code on PS5** before pairing. Expect a console-only
   notification and a blank GUI code field. An immediate repeat is rate-limited.
   Enter the displayed code once and Pair; another redisplay request must be
   rejected after consumption. On a separate fresh launch, let the five-minute
   code expire; redisplay must refuse it. Use the authenticated owner to Stop
   when available; expiry never grants an unauthenticated stop or renewal.
6. **Normal close.** With an authenticated idle receiver and keep-running
   unchecked, close the GUI. Expect a responsive shutdown wait followed by app
   exit and receiver return. Start a new session, select **Keep receiver running
   when closing the app**, and close; it should remain running. For cleanup,
   retain another authenticated controller or pair with an unused valid code;
   otherwise the original one-hour lifetime remains the recovery boundary.
   Finally, close a paired GUI while the PS5 is disconnected: its worker wait
   should be cancelled after eight seconds (plus bounded socket/local cleanup),
   without claiming a confirmed stop. Reconnect and inspect before retrying.

If refusal on 9026 recurs, record the elapsed time since startup (especially the
one-hour boundary), whether 9025 also refuses, GUI status/error text, and Payload
Manager's exact name/PID. Capture the public `receiver_identity` and cleanup
lines through an external loader console if available. Do not include pairing
codes, credentials or private startup data in reports. A changed DHCP address
requires using the new address; binding remains restricted to the selected
private IPv4 interface. Do not kill an unidentified `payload.elf` or clear the
ownership lock. A lost publication receipt still requires inspecting the import
folder before retrying; it does not establish that COMMIT failed.

## Focused automated coverage

`tests/test_receiver_recovery.py` exercises EOF/reset/idle/trickle cleanup,
continued authenticated control, full/closed loader output, transient errors in
both listener loops, Stop/redeploy, stale identity rejection, lock symlinks,
original session expiry and code redisplay limits. Existing receiver tests now
expect duplicate refusal while preserving the original transfer's stage. GUI
regressions cover refused endpoint details, retaining uncertain loader streams,
worker-based exit on success/refusal/busy, the keep-running preference and
console-only redisplay. No physical result is inferred from host tests.


Local validation: the focused receiver, transfer and GUI run passed 309 tests
with one skip; the additional stale-live-loader redeployment regression passed
separately. Fifteen recovery/duplicate tests passed with address and undefined
behaviour sanitizers. Type checking passed for the three changed Python modules,
and the final local PS5 SDK build passed with warnings treated as errors. These
results do not establish PS5 firmware or loader compatibility.
