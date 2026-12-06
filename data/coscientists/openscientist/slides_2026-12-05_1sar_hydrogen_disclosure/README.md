# 1SAR hydrogen disclosure — content amendment, 2026-12-05

This is a targeted, **content-only amendment** to the authoritative repository
deck package [`slides_2026-11-06`](../slides_2026-11-06/README.md). Insert slide
`S20h` immediately after its historical `S20` when assembling a current deck.
The original package, its source revision
`f3cfad326f28ddbf652dcdb0c5858443bee6e413`, and its figures remain unchanged.

`slides.md` supplies the downstream results-slide disclosure required by
[#1104](https://github.com/CultureBotAI/protstruct_review/issues/1104). It covers
retained REFMAC diagnostics on the packaged Round-4 model, not a new refinement
result. `evidence.json` records the exact retained source paths, hashes and
written-atom populations used by the slide. These sources exist at repository
revision `d6fe2440d434747276eb7b328235d2605ecb637c`; the two execution commits in
that file identify the historical native attempts, not this amendment's date.

The settled policy is **Keep defaults, disclose**: `MAKE HYDR All / HOUT No`
(`MAKE HOUT No` in the full keyword form). Riding hydrogens contribute to the
structure-factor calculation. The retained output **PDB** has no H/D rows, while
the companion **mmCIF** contains H rows. Neither written-atom census proves the
exact internal active scatterer population. Attempts 03 and 04 remain diagnostic
and scientifically unadmitted; no comparison or scientific gate is promoted.

Run the narrow retained-byte/source check, without native tools or rendering:

```bash
uv run --locked --extra benchmark -- python scripts/test_slides_2026_12_05_disclosure.py
```

The check is committed with the amendment. It hashes each distinct output,
recounts PDB element fields and mmCIF atom-site rows, checks the retained policy
and unadmitted status, and verifies that the slide carries those limitations.
It does not infer internal scatterers or produce a new scientific measurement.

The original package names XMechBay / Claude Slides as the intended rendering
workflow. **A current rendered or hosted destination is unverified.** This
amendment supplies repository slide source only; it is not an HTML deck, rendered
presentation, external publication, or claim that an external deck was updated.
No new figure is needed. When these diagnostics appear in a later results view,
carry the PDB/mmCIF/internal-scatterer distinction and unadmitted status with them.

The wider study, calibration-independence audit and development-tier coverage
remain outside this amendment. It does not change the original deck's framing,
audience, duration or closing-priority questions.
