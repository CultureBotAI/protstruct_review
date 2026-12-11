# Earlier installed-package checkpoint sources

These exact helper sources produced the earlier canary04 packaging checkpoint,
before the nonregular-input corrections in issues #1961 and #1962. The smoke
copy matches the executed external `acceptance.py`; the hook matches the
canary04 source distribution. SHA256SUMS pins both. Copies were preserved
retrospectively on 2026-12-09; their existence does not itself prove chronology.
Original invocation, build/install receipts and failed checks remain in the
canonical Task8385 evidence and external canary directory.

Canary04 wheel SHA-256:
`0a43ea4f9227b978e4f056d6ec36ff28e4fbfa1e9182b4174ce3f03734d1b4e2`.
Canary04 sdist SHA-256:
`1d24ca0eea0d424351f54c727b8e710824b14db69aa7d4e15c03d3164302c9b6`.

These are archival source bytes, not supported entry points or the final beta
artifact. Use the current helpers under `scripts/adhoc` for new checks. Final
release acceptance must bind the corrected, actually piloted installed surface.
No native structural calculation was performed by these acceptance helpers.
