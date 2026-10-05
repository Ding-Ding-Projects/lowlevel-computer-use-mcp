# Continuation handoff

Objective: correct hidden desktop station binding and retain an owned desktop
through bounded child execution. The isolated repair is ready for parent review,
not yet integrated or pushed. No release was requested in this lane.

Native ABI 2 and Python fallback use the actual station. The new cheap CLI session
owns one generated desktop and a kill-on-close native job, attaches suspended
children before resuming, reports retained-handle process exit status and cleans
up on EOF, timeout, close or invalid input. Existing desktop ACLs and the shared
process station are unchanged. The primary installation was not overwritten.

Follow-up: a stopped stdout reader was proven to block the original session
deadline. Bounded asynchronous output now leaves teardown independent of pipe
delivery, with a 250 ms final drain cap. The real stopped-reader regression was
red on the prior runtime and green after repair, including process and desktop
absence. All seven lifecycle tests pass; the native bridge, CLI and other
headless tests remain the unchanged prior baseline. The native DLL is unchanged.
Browser runtime behavior and zero-capability
AppContainer operations still require independent evidence.
The initial launcher PID may identify a virtual-environment redirector; child
receipts bind the actual process to its parent and named desktop.

Next: review the source and matching ABI-2 packaged DLL, integrate through the
parent's branch ownership, push and verify the remote reference. Then coordinate
the pinned application tests and browser verification using the supported session
protocol in docs/features/managed-headless-session.md. Do not claim those downstream
results from the tooling test verdict. No cleanup or deletion is authorized here.
