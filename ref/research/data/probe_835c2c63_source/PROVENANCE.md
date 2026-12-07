# Probe build-source closure for the T05 observer

The 28 files listed in `SOURCE_SHA256SUMS` are unchanged upstream files from
`rlabduke/probe`, commit `835c2c63dd14b8c30599900b07c2296925cc933c`, copied from the
existing local standalone source checkout. The closure contains 12 C files,
12 headers, `Makefile`, `CMakeLists.txt`, `LICENSE.txt` and `README.probe.txt`.
The source is licensed under Apache License 2.0; retain the upstream licence and
attribution in those files. No Git directory, object files, executable, PHENIX
installation content or Reduce dictionary is included.

`SOURCE_SHA256SUMS` binds every upstream file in this closure. The installed
PHENIX Probe source closure was compared separately and all 28 corresponding
files matched byte-for-byte. This does not establish equality of the standalone
and PHENIX executables; those installed binaries differ. It does not establish
an independent oracle.

The observer modification is kept separately in
`scripts/adhoc/onesar_probe_observer_v1.c` and the source transformation/build
entry point in `scripts/onesar_probe_observer.py`. The upstream files here remain
unchanged. Builds use a fresh separate output directory and record source,
patch/include, compiler, arguments and executable hashes. Neither installed
Probe binary is replaced or modified.

The associated result-free plan is
`ref/research/1sar_t05_native_capture_plan_2026-12-06.md`. Instrumented observations
are accepted only after complete trace validation and byte-equal stock/observer
contact or count output for identical arguments and input. They are not an
attestation of installed-binary internals.
