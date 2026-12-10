# Task 8427 review-source preservation

This directory retrospectively preserves the new inline code that produced the standard-library comparisons and aggregate hashes reported in `reports/8427-installed-refinement-receipt-review.md`. The code was executed through read-only shell/Python tool calls during the review, before these source files were created. It did not come from an existing retained `scripts/adhoc` helper. The omission of source preservation before reporting was identified by PRIMARY after the review report was written.

The eight top-level archives retain the executed shell command text, including the quoted Python heredoc. Archives 01 and 08 were recovered from the original command strings still held in session memory; 02–07 were copied verbatim from the original tool-call source in this review's conversation. Their original command strings had no terminal newline; the archives preserve that state. No logic, path, expected value or formatting was cleaned up. No reconstruction discrepancy was identified from the retained tool calls, but the archive creation time and new digest do not independently attest which source bytes existed at the original execution time.

| Archive | Original operation and outcome |
| --- | --- |
| `01-receipt-tree-manifests.command.sh.source` | Before/after directory manifests. The second original invocation detected expected concurrent gate additions in the canonical directory; the three external receipt-tree aggregates stayed identical. |
| `02-receipt-shape-discovery.command.sh.source` | Read JSON shapes and SDK event structure; list actual filenames when initially guessed report/receipt names were absent. |
| `03-report-labels-initial-incomplete.command.sh.source` | Initial inspection stopped with `FileNotFoundError` on a guessed CLI `stdout.txt` filename after printing three API call receipts. It did not reach its report-label loop and is preserved as incomplete, not a passing check. |
| `04-report-labels-corrected-discovery.command.sh.source` | Discover actual `.bin` CLI stream names and read historical/capture labels and claims. |
| `05-receipt-comparisons.command.sh.source` | Read all four routes; compare persisted copies, current pinned bytes, snapshots, API/CLI and cross-environment reports, refusals and SDK responses. Original output reported no issues. |
| `06-archive-header-and-capture-claims.command.sh.source` | Read retained ZIP member bytes and raw header lines; compare recorded identities and inspect capture claims. |
| `07-source-pair-and-resource-checks.command.sh.source` | Compare manifest/implementation bytes, inspect pair identities/counts and current resource modes. |
| `08-original-evidence-tree-manifests.command.sh.source` | Repeat the manifest calculation over the explicit original canonical evidence allowlist, excluding the concurrent gate additions; original output matched the initial aggregates. |

The delegated artifact/install reviewer separately preserved its one new inline inspection at `parity/artifact-install-parity-inspection.sh.source`, with its own retrospective note in `parity/README.md`. Its historical source was recovered from that reviewer's original tool call. The report also used ordinary read-only `cat`, `ls`, `find`, `rg` and `shasum` commands; these were direct inspections, not unretained custom helpers.

The original tool-call outputs remain the evidence for what these commands printed. This preservation step did not rerun any inspection, aggregate calculation, receipt comparison, product import, test, build or native command. Only the newly retained source/README files were hashed for `SHA256SUMS`. Do not interpret this source archive as new validation, runtime-image attestation or a retroactive contemporaneous source pin.

This directory is outside the frozen integration worktree and outside the independently running gate's inputs. PRIMARY still needs to add the exact historical source archives and provenance notes to a suitable `scripts/adhoc/source_history/` location on the same integration branch in the later reviewed final publication delta. This preservation alone does not satisfy that committed-source publication obligation. No product/gate source was edited, and the third documentation draft remains held.
