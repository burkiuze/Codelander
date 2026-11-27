# Security

Codelander's guard is a seatbelt, not a sandbox. It pattern-matches commands and edits before they run; a determined process can still do damage through paths it doesn't recognize. Run untrusted agents in a container or VM.

All hooks fail open: if a hook crashes, the tool call goes ahead as if Codelander weren't installed. This is deliberate, so a bug in Codelander never blocks your work, and it means the guard must not be your only line of defence.

Codelander makes no network calls. Memory is plain JSON on your disk.

To report a bypass of the guard or the proof gate, open a private security advisory on the repository rather than a public issue. Include the exact command or edit and the hook payload if you have it.
