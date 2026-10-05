# Handoff

## Hidden station and lifecycle repair, 2026-10-05

Follow-up: independent verification found that a stopped stdout reader could
block the session deadline. The regression was reproduced on the initial runtime
with a valid 60061-byte request and live owner/child after 9.016 seconds despite a
3-second deadline. Session output now uses bounded messages, a nonblocking queue
and raw daemon writes; job teardown does not depend on delivery. The same regression
passes, including owner, child, parent and desktop absence. Final receipts may be
undeliverable to a stopped reader; output draining is capped at 250 ms after cleanup.
All seven lifecycle tests pass after this repair; the stalled-reader case completed
with owner exit 0 and absence proof at 3.391 seconds. The native DLL is unchanged.

Native ABI 2 binds each desktop to its real current window station instead of
hardcoding WinSta0. Python fallback reporting and launch use the same rule.
The cheap CLI now supports a bounded JSON-lines session that owns one generated
desktop, creates suspended children, assigns their native job before resume,
retains process handles for exit-code queries and terminates descendants before
desktop closure. No station switch, existing ACL change or visible fallback was
added. This does not prove restricted AppContainer initialization or browser UI.

Local evidence: MSVC 19.51 native build passed; all six real-process lifecycle
tests passed; eight native bridge tests passed and one non-Windows case skipped.
Six existing CLI tests and eight existing headless multi-agent tests also passed.
The lifecycle tests cover station/desktop startup acknowledgment, executable
hash and process lineage, natural exit code 0, EOF, timeout, explicit closure,
foreign-desktop rejection and a descendant surviving its parent before cleanup.
The former tests checked a launch PID but did not prove child code executed.
See `docs/features/managed-headless-session.md` for the protocol and bounds.

This task is prepared on its isolated branch for parent review and integration.
No new release, default-branch push, browser capture or AppContainer success is
claimed by this handoff. The installed primary environment remains unchanged.

## Native Windows runtime and resilient transport

The Windows package now contains a C++ DLL that owns named desktop handles for
the lifetime of the server process and performs quiet process creation with
optional GUI-readiness waiting. A separate GUI-subsystem C++ supervisor proxies
stdio byte-for-byte and performs bounded child restart without creating a console
window. Installer registration prefers that supervisor when packaged and keeps
the existing `pythonw.exe` route as the explicit fallback. The independent
`lowlevel-computer-use-cheap` entry point remains available whether or not MCP is
running.

Focused evidence on Windows: the native build succeeded with MSVC 19.51; six
native bridge tests passed with one expected non-Windows branch skipped; eight
headless multi-agent tests passed; and the live native round trip created,
reopened, launched on, and closed a named desktop without a terminal window.
The new `native_backend_status` tool reports the loaded DLL, active backend, ABI,
or exact fallback reason.

## Repository ownership links

The canonical repository, homepage, Pages metadata, release-download links, and
Electron documentation/changelog URLs now use
`Ding-Ding-Projects/lowlevel-computer-use-mcp`. The Pages site is
`https://ding-ding-projects.github.io/lowlevel-computer-use-mcp/`. The Windows
installer links use the verified `automation-31156143884-1` release asset.

The Electron `appId` remains unchanged because it is installed application
identity rather than a repository link.

The pulled `main` checkout now contains multi-agent headless desktop APIs,
quiet child-process launch helpers, automatic AutoHotkey installation in the GUI
installer, a trusted-LAN Streamable HTTP API with command/file transfer routes,
and an Electron Material 3 manual client under `electron/`. The client can
explicitly host the retired compatibility API, save named remote computers, and
route later tool calls to one of those saved connections; ordinary local calls
use the Cheap Version.

The current Electron pass also adds a
native inline Quick launch app browser with a visible Browse button, a complete tool catalog, independent
tab-search regex state, a full-history changelog, persistent tab groups with
reviewable bulk-close actions, a public catalog-backed release code name, and
quiet runtime repair for the Electron binary cache. This pass adds a persisted
Memory page with Git-backed local revisions and append-only restores, a Tool runner file-transfer card with bounded send/receive and user-controlled saves, and a per-target appearance editor with typography controls and presets. The next verification pass
should run the Windows-only headless desktop tests and a second-computer LAN
check. Static Python compilation and model tests do not prove those runtime
boundaries.

## Current task: make Cheap Version primary and retire legacy HTTP startup

Implemented in the working tree:

- The Cheap Version is the primary local tool route and exposes only registered
  MCP tool functions; transport endpoints such as `/health` are not callable
  through its CLI catalog.
- The installer removes the retired `lowlevel-computer-use-http` entries from
  Claude, Codex, and OpenCode configuration before registering quiet `pythonw`
  compatibility stdio entries.
- The old persistent HTTP/logon launcher is retired by default. `install-startup`
  refuses unless `--legacy-http` is explicitly supplied; the GUI offers cleanup,
  not a new logon service.
- The Electron Tool runner uses the Cheap Version for local calls. Its LAN API
  controls are labelled as explicit compatibility transport and no longer offer
  logon installation.
- The hidden GUI entry point uses the same Cheap Version implementation, and the
  installer now imports the shared hidden-command helper correctly.
- Feature, API, README, roadmap, and handoff documentation describe the new
  default and the explicit compatibility boundary.

Verification so far:

- Python unit suite: 43 tests ran, with 42 passed and one expected non-Windows
  branch skipped; the new Cheap Version catalog and retired-startup tests are
  included.
- `compileall`, `git diff --check`, `uv lock --check`, and `uv build` passed.
- Electron contract verification and the packaged Squirrel.Windows installer
  check passed.
- Live user-profile migration is verified: the `lowlevel-computer-use-http` entry
  was removed from Claude, Codex, and OpenCode; `LowLevelComputerUseMCP` was
  removed from Task Scheduler; and no Startup-folder launcher remains.
- The installed `venv-primary` environment runs the Cheap Version catalog without
  `health` or `api_execute`, returns a real `get_screen_size` result, and has the
  MCP dependency bounded to the compatible `<2.0.0` API range.
- A real `pythonw.exe -m lowlevel_computer_use_mcp.server --help` launch exited
  successfully with zero matching top-level windows from the Cheap Version
  window enumeration. No non-Cheap Python process remains with `--http`.
- `npm run check` passed. The package produced the Windows Squirrel installer
  under `electron/dist/squirrel-windows/`.
- The first Ubuntu release test exposed a missing `tkinter` runtime dependency;
  `.github/workflows/ci-release.yml` now installs `python3-tk` before the locked
  test environment is synchronized, so the installer migration tests exercise
  the same GUI import path on both operating systems.

## Remote handoff

- This file ships in the integration commit. Issue #1 and Discussion #2 are the
  rolling sources
  for its exact pushed hash, Actions run, release, Pages, and wiki evidence.
- GitHub Pages is enabled for Actions after the first deployment attempt found
  no configured Pages site; the corrected deployment run is being monitored.
- Remote CI/release state is recorded as running, failed, or verified in the
  issue and Discussion rather than predicted here.
- The final audit found no stash entries. The main checkout retains its unrelated
  `software/docker.exe` modification; it is outside this task and was not staged.
