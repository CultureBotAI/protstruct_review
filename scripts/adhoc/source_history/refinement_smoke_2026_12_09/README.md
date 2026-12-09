# Installed refinement smoke: source before #1966 and #1967

The file refinement_package_smoke_before_1966_1967.py.source is an exact retrospective copy of:

    scripts/adhoc/refinement_package_smoke_2026_12_08.py

SHA-256:

    8b9e86fcbaa002069cd953738576eba87799ba6c76c2316d35aadd75af475c98

PRIMARY preserved and compared this copy after the owned Task 8421 Phase A test-first run and before the Phase B corrections for issues #1966 and #1967. The original helper accepted protected destinations too late and did not validate the retained producer-header field set. The preserved source reproduces those missing checks; it is not the corrected entry point.

The test-first test source had SHA-256:

    1cfbbdd67cb8ce03e30ad6509f63ff61fd1e02982cdca6fc102eab5ddae4b2ed

Canonical execution evidence is retained under .orchestration/evidence/8385-three-milestone-execution/pilot8421-phaseA. PRIMARY recorded five test methods, twelve intended assertion failures, two passing positives and no setup errors. The test-first run and this preservation step involved no native scientific execution.

This archive preserves source bytes. Its copy time and digest alone do not prove chronology. The original test-first logs and coordination records supply the recorded sequence. Do not overwrite this old source when using the corrected helper.
