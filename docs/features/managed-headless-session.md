# Managed hidden desktop sessions

Use `lowlevel-computer-use-cheap session --timeout 300` when a sequence of tool
calls must retain a hidden desktop and its children. The one-shot CLI remains
available, but exiting that process releases its desktop handles. Creating a
desktop in one short-lived process is not a persistent lifecycle guarantee.

The session creates one unique desktop in its actual current window station.
Both native and Python launch paths use the verified station name instead of
assuming `WinSta0`. They do not switch the shared server's station, reveal the
desktop, change existing ACLs, or fall back to `Default`. Native ABI 2 is required
for managed sessions; rebuild the DLL together with the Python package. The
Python fallback supports ordinary station-correct launches but does not claim
managed job ownership.

## Protocol and lifecycle

The session writes a one-line `ready` JSON event containing the generated desktop,
its full station-qualified name, owner PID and timeout. Keep stdin open. Send one
UTF-8 JSON object per line and read each reply before proceeding:

```json
{"id":1,"tool":"launch_on_headless_desktop","arguments":{"command":"\"C:\\Tools\\application.exe\" --isolated-profile \"C:\\Temp\\owned-profile\""}}
{"id":2,"tool":"list_headless_windows","arguments":{}}
{"id":3,"tool":"headless_process_status","arguments":{"pid":1234}}
{"id":4,"tool":"close","arguments":{}}
```

Use the real returned PID for status. An exited process includes its kernel exit
code; a running process reports `exited: false` and `exit_code: null`. The native
owner retains process handles, so a recycled PID cannot change that result.
Launch replies also contain available PID/creation-time/executable identity.
A launcher may create a descendant with another PID. Verify that ancestry plus
the intended child's own startup acknowledgment instead of pretending the
initial PID proves application readiness. Application output must go to an
explicit task-owned location; the native launcher does not capture stdout.

Every managed launch starts suspended, joins an unnamed native job configured
with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, then resumes. Descendants stay in that
job even after the original process exits. EOF, explicit close, invalid input,
or the deadline terminates the owned job, checks that its active-process count
reaches zero, and releases the desktop. The terminal `cleanup` event states the
reason, closure result and child teardown verdict. Abrupt owner termination also
closes the job handle and requests child termination, but cannot emit a receipt.
The client must independently verify absence in that case.

Only the generated desktop and native-owned process handles are addressable.
Other tools continue to use the existing targeted tool route. There is no HTTP
listener. Bounds are 1 to 3600 seconds, 65536 bytes per request, a 64-message
input queue, 10000 requests and 256 launched root processes per session. All
responses are limited to 65536 bytes and use a 16-message nonblocking output queue
plus one in-flight write. A dedicated raw-output thread prevents a stopped reader
from blocking the lifecycle thread or interpreter shutdown. Output queue overflow
stops the session and starts cleanup. Final output draining is limited to 250 ms
after cleanup; an unresponsive peer can lose the final receipt and must verify
process and desktop absence independently.
Launch readiness waits and final job teardown are separately bounded; final cleanup can
take up to five seconds after the session stops accepting requests. Do not put
credentials in commands or protocol records. A session is an ownership and
lifetime mechanism, not a security sandbox for the launched application.

## Verification and limits

`tests/test_headless_session.py` runs genuine children with station, desktop,
PID, creation time, executable hash and startup/output receipts. It checks EOF,
timeout, explicit close, natural exit code, foreign-desktop rejection and a
surviving descendant. The stalled-reader regression fills stdout with a valid 60061-byte
request, then checks owner, child, launch parent and desktop absence without
resuming output reads. It failed against the previous synchronous output path and
passes against the bounded asynchronous path. `tests/test_native_win32_bridge.py`
checks the native bridge contract and live create/launch/close route. Build locally with
`pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/build-native.ps1`.

These checks do not prove browser pixels, accessibility, application behavior or
AppContainer initialization. A service station can execute an ordinary child
while a restricted child still fails to initialize. Report that separately.

Related: [feature index](README.md), [project overview](../../README.md).
