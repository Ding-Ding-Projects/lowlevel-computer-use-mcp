# Continuation handoff

Objective: correct hidden desktop station binding and retain an owned desktop
through bounded child execution. The isolated repair is ready for parent review,
not yet integrated or pushed. No release was requested in this lane.

Native ABI 2 and Python fallback use the actual station. The new cheap CLI session
owns one generated desktop and a kill-on-close native job, attaches suspended
children before resuming, reports retained-handle process exit status and cleans
up on EOF, timeout, close or invalid input. Existing desktop ACLs and the shared
process station are unchanged. The primary installation was not overwritten.

Verification: MSVC native build, six genuine lifecycle tests, eight native bridge
tests passed; one non-Windows test skipped on Windows. Browser runtime behavior
also remains separate from the six CLI and eight existing headless tests that
passed. Browser runtime behavior
and zero-capability AppContainer operations still require independent evidence.
The initial launcher PID may identify a virtual-environment redirector; child
receipts bind the actual process to its parent and named desktop.

Next: review the source and matching ABI-2 packaged DLL, integrate through the
parent's branch ownership, push and verify the remote reference. Then coordinate
the pinned application tests and browser verification using the supported session
protocol in docs/features/managed-headless-session.md. Do not claim those downstream
results from the tooling test verdict. No cleanup or deletion is authorized here.
