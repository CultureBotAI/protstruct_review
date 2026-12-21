"""Export the ten-protein talk and claim table, 2026-12-20.

Input is the checked historical selection from ten_protein_claims_2026_12_20.
Write a fresh editable deck, PDF, notes, claim CSV and review contact sheet.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

from ten_protein_claims_2026_12_20 import METHODS, material, as_csv

INK = "142F42"
BLUE = INK
TEAL = "03675B"
RUST = "AD450D"
LIGHT = "D4E5E7"
PAPER = "FAFBF9"
WHITE = "FFFFFF"
ACCENT = "8AE0CB"
MUTED = INK
W = 40 / 3
H = 7.5


def box(slide, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *(Inches(i) for i in (x, y, w, h)))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(color)
    shape.line.fill.background()
    shape.shadow.inherit = False


def label(slide, x, y, w, h, text, size=20, color=INK, bold=False, right=False, wrap=False):
    obj = slide.shapes.add_textbox(*(Inches(i) for i in (x, y, w, h)))
    frame = obj.text_frame
    frame.word_wrap = wrap
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.margin_left = frame.margin_right = frame.margin_bottom = frame.margin_top = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    par = frame.paragraphs[0]
    par.alignment = PP_ALIGN.RIGHT if right else PP_ALIGN.LEFT
    par.space_after = par.space_before = Pt(0)
    run = par.add_run()
    run.text = str(text)
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def start(deck, section, title, subtitle):
    s = deck.slides.add_slide(deck.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = RGBColor.from_string(PAPER)
    label(s, .63, .32, 10, .33, section.upper(), 17, TEAL, True)
    label(s, 11.2, .32, 1.48, .33, f"{len(deck.slides):02d} / 14", 17, MUTED, right=True)
    label(s, .61, .82, 12.05, .64, title, 31, INK, True)
    label(s, .64, 1.58, 12.1, .57, subtitle, 19, MUTED, wrap=True)
    return s


def foot(s, copy):
    box(s, .64, 6.17, 12, .025, TEAL)
    label(s, .64, 6.35, 12, .79, copy, 20, INK, True, wrap=True)


def grid(s, columns, rows, positions, top=2.42, step=.67, size=20):
    for j, values in enumerate([columns] + rows):
        y = top + j * step
        if j:
            box(s, .64, y - .055, 12, .015, LIGHT)
        for i, val in enumerate(values):
            x, w = positions[i], positions[i + 1] - positions[i] - .12
            color = MUTED if not j else INK
            if j and str(val).startswith(("+", "−")):
                color = RUST if str(val).startswith("+") else TEAL
            label(s, x, y, w, step - .1, val, size if j else 17,
                  color, i == 0 or j == 0, right=i > 0)


def signed(value):
    return f"{value:+.4f}".replace("-", "−")


def case_page(deck, p, r):
    pid = r["pdb_id"]
    caption = {
        "5KXV": "Both comparisons use 162 Cα pairs. A small final distance coincides with three lower R-free scores.",
        "3ZOJ": "The backbone nearly returned to the deposited positions. The diffraction scores tell a different story.",
        "5XS6": "The 0.87 Å enrollment value differs from the 0.90 Å limit in the final model. The original run lost its cached input MTZ.",
        "6F1O": "This example has the smallest matched set in the series. Even the direction of the fit difference depends on the method.",
        "6ZWY": "The three methods agree on the direction of the change. Its size depends on the scoring convention.",
        "7OYN": "The comparison covers matched backbone positions. It cannot establish the local fit of ligands or solvent.",
    }
    s = start(deck, f"Agent recovery    /    {pid}    /    {r['d_min']:.2f} Å at enrollment",
              p["title"], caption[pid])
    label(s, .65, 2.48, 5.7, .45, "Raw Cα RMSD to deposit", 21, BLUE, True)
    label(s, 6.94, 2.48, 5.75, .45, "ΔR-free, final minus deposit", 21, BLUE, True)
    for i, (key, name) in enumerate([("start", "Perturbed"), ("end", "Agent final")]):
        y = 3.24 + 1.18 * i
        label(s, .66, y, 3.65, .45, f"{name}  ·  {r['n_' + key]} pairs", 18)
        value = r[key + "_rmsd"]
        label(s, 4.21, y, 1.97, .45, f"{value:.4f} Å", 21, INK, True, right=True)
        box(s, .66, y + .58, 5.52, .19, LIGHT)
        box(s, .66, y + .58, 5.52 * value / .30, .19, BLUE)
    label(s, .66, 5.37, 5.68, .40, "0 to 0.30 Å, unmasked Cα pairs", 17, MUTED)
    mid = 10.41
    box(s, mid, 3.12, .023, 2.08, MUTED)
    for i, (method, v) in enumerate(zip(METHODS, r["score_deltas"].values(), strict=True)):
        y = 3.21 + .73 * i
        label(s, 6.94, y, 2.1, .41, method, 18)
        length = 1.31 * abs(v) / .025
        c = RUST if v > 0 else TEAL
        box(s, mid - length if v < 0 else mid + .023, y + .09, length, .24, c)
        label(s, 11.25, y, 1.40, .41, signed(v), 19, c, True, True)
    label(s, 6.94, 5.37, 5.76, .40, "Negative values favor the final model.", 17, MUTED)
    foot(s, p["takeaway"])


def compose(pilot):
    pages, raw, cases, claims = material(pilot)
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(W), Inches(H)
    notes = []

    def note(text, sources=()):
        source_text = "\n".join(f"{r['path']}  {r['locator']}  {r['sha256']}" for r in sources)
        content = (text + "\n\n" + source_text).strip()
        deck.slides[-1].notes_slide.notes_text_frame.text = content
        notes.append(f"## Slide {len(deck.slides)}\n\n{content}\n")

    if not pilot:
        s = deck.slides.add_slide(deck.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor.from_string(INK)
        label(s, .76, .60, 11.8, .42, "CRYSTALLOGRAPHY    /    TEN PROTEIN EXAMPLES", 17, ACCENT, True)
        label(s, .73, 1.54, 12, .91, "What changed during refinement?", 43, WHITE, True)
        label(s, .77, 2.72, 11.65, 1.02, "Ribonuclease Sa (1SAR) and nine comparisons show why a smaller distance to the deposit can coexist with a higher R-free.", 25, WHITE, wrap=True)
        box(s, .78, 4.48, 11.73, .026, ACCENT)
        for i, (title, sub) in enumerate([("01   Movement", "Which atoms moved?"),
                                           ("02   Fit", "Which data were scored?"),
                                           ("03   Recovery", "How close to the deposit?")]):
            x = .78 + i * 4.02
            label(s, x, 4.96, 3.98, .6, title, 22, ACCENT, True)
            label(s, x, 5.70, 3.97, .52, sub, 18, WHITE)
        note("These ten historical examples illustrate three different comparisons. The deposited structure serves as a reference and can itself contain errors. The sample was selected for contrast.")
        geo = raw["1SAR-START-R4-coordinates-inventory"][0]["readouts"]
        a = geo["raw_ca_rmsd"]
        n = a["denominator"]["atom_count"]
        water = geo["water_inventory"]
        s = start(deck, "Movement    /    1SAR    /    Ribonuclease Sa", "The backbone moved about 0.42 Å",
                  f"The starting model and the packaged Round 4 model share {n} Cα positions across chains A and B.")
        for i, (value, name, detail) in enumerate([
            (f"{a['value']:.4f} Å", "Raw RMSD", "Coordinates as recorded"),
            (f"{geo['aligned_ca_rmsd']['value']:.4f} Å", "Fitted RMSD", "One fit across both chains"),
            (f"{water['START']['value']} to {water['R4']['value']}", "Water records", "Starting model to Round 4")]):
            x = .65 + 4.14 * i
            label(s, x, 2.85, 3.75, .47, name, 20, MUTED)
            label(s, x, 3.52, 3.84, .92, value, 37, BLUE, True)
            label(s, x, 4.82, 3.84, .6, detail, 17, INK, wrap=True)
        foot(s, "Alignment changes the distance very little. Local density would tell us which water sites have support.")
        note(pages[1]["notes"], pages[1]["sources"])
        hist = raw["1SAR-historical-fit-trajectory"][0]["stages"]
        s = start(deck, "Fit    /    1SAR    /    Archived PHENIX reports", "Most of the reported R-free drop came by Round 4",
                  "The archive packages Round 4 as the final model. It also contains coordinates for Rounds 5 and 6.")
        for i, stage in enumerate(("START", "R4", "R5", "R6")):
            y = 2.60 + i * .77
            v = hist[stage]["readouts"]["r_free"]["value"]
            label(s, .67, y, 1.32, .50, stage, 19, INK, True)
            box(s, 2.07, y + .06, 8.70 * v / .40, .36, BLUE if i == 0 else TEAL)
            label(s, 11.0, y, 1.62, .50, f"{v:.4f}", 21, INK, True, True)
        label(s, 2.07, 5.56, 10.5, .35, "The reports give fractions. We cannot verify the same free set across stages.", 17, MUTED)
        foot(s, "The log describes a seventh round. Its missing coordinates prevent the same comparison.")
        note(pages[2]["notes"].split("The lower band")[0].strip(), pages[2]["sources"][:1])
        pilot_data = raw["1SAR-pilot-T03-retention"][0]["readout"]["audit"]
        s = start(deck, "Fit    /    1SAR    /    Separate reporting pilot", "Eleven work reflections became ineligible",
                  "A one-cycle PHENIX job on the same starting structure changed which reflections could be scored.")
        rows = []
        for key, title in [("raw", "All rows"), ("eligible", "Eligible reflections"), ("work", "Work"), ("free", "Free")]:
            x, y = [pilot_data[j][key + "_rows"] for j in ("input", "output")]
            rows.append([title, f"{x:,}", f"{y:,}", f"{y - x:+d}".replace("-", "−") if x != y else "0"])
        grid(s, ["Population", "Input", "Output", "Change"], rows, [.65, 5.54, 8.0, 10.44, 12.7])
        foot(s, "An unchanged free count cannot establish identical membership. Compare reflection identities before interpreting fit.")
        note(pages[3]["notes"], pages[3]["sources"])
        s = start(deck, "Recovery    /    Round 4 protocol controls", "Two close recoveries gave different fit verdicts",
                  "Each Cα distance uses the deposit as reference. The historical recovery rule also considered the three R-free offsets.")
        rows = []
        offsets = []
        for key in ("7R2H", "6Q01"):
            c = raw[key + "-Round4-recovery"][0]
            states = c["states"]
            x, y = [states[k]["raw_unmasked_ca_rmsd"] for k in ("perturbed", "recovered")]
            fit = states["recovered"]["fit"]
            rows.append([key, f"{x['denominator']['atom_count']} / {y['denominator']['atom_count']}",
                         f"{x['value']:.4f}", f"{y['value']:.4f}",
                         "Met" if c["historical_recovery_success"] else "Missed"])
            offsets.append([key, *[signed(fit[m]["value"]) for m in ("phenix", "gemmi", "refmac")]])
        grid(s, ["Control", "Pairs", "Perturbed (Å)", "Recovered (Å)", "Rule"], rows,
             [.65, 2.76, 4.73, 7.36, 10.14, 12.73], top=2.30, step=.56)
        grid(s, ["ΔR-free vs deposit", "PHENIX", "Gemmi", "REFMAC ISOT"], offsets,
             [.65, 4.1, 6.9, 9.4, 12.73], top=4.21, step=.56)
        foot(s, "Only 6Q01 exceeded all three historical degradation thresholds. Both controls carried a data warning.")
        note(pages[4]["notes"] + "\n\n" + pages[5]["notes"], pages[4]["sources"] + pages[5]["sources"])
        s = start(deck, "Fit    /    2VXN    /    Scoring conventions", "The REFMAC convention flips the sign of ΔR-free",
                  "Each method scored the deposit and the same Round 9 null-refined model.")
        grid(s, ["Scoring method", "Deposit", "Null model", "ΔR-free"],
             [[r["label"], r["value"].split()[0], r["value"].split()[2],
               r["value"].split()[-1].rstrip(")").replace("-", "−")] for r in pages[6]["rows"]],
             [.65, 5.1, 7.4, 10.0, 12.72])
        foot(s, "Isotropic scoring favored the null model. Anisotropic scoring favored the deposit. Both conventions scored the same pair of models.")
        note(pages[6]["notes"], pages[6]["sources"])
        s = start(deck, "Recovery    /    Six selected agent recoveries", "All six moved closer to the deposit. Fit varied.",
                  "Two raw Cα distances to the deposit are shown in Å. Each ΔR-free is the agent final minus the deposit.")
        grid(s, ["PDB", "Perturbed", "Final", "PHENIX", "Gemmi", "REFMAC ISOT"],
             [[r["pdb_id"], f"{r['start_rmsd']:.4f}", f"{r['end_rmsd']:.4f}",
               *[signed(v) for v in r["score_deltas"].values()]] for r in cases],
             [.65, 1.88, 4.0, 5.72, 7.85, 9.86, 12.75], step=.51, size=18)
        foot(s, "Four final models scored lower than their deposits on all three measures. For 3ZOJ all three were higher. For 6F1O the signs differed.")
        note("The six were selected from 22 development controls to illustrate different outcomes. Negative offsets favor the final model. Comparisons use separate atom sets. See the individual case slides for counts and the evidence table for source records.")
    for p, case in zip(pages if pilot else pages[7:-1], cases, strict=True):
        case_page(deck, p, case)
        note(p["notes"], p["sources"])
    if not pilot:
        s = start(deck, "What the ten examples establish", "What would make a stronger refinement claim?",
                  "The examples separate coordinate changes, recovery of a reference structure and agreement with diffraction data.")
        for i, (topic, action) in enumerate([
            ("Coordinates", "Name the starting and final models. Count the shared atoms and show how alignment affects the answer."),
            ("Diffraction fit", "Match the reflection sets. Keep each scoring convention visible, especially when the signs disagree."),
            ("Generalization", "Test a prospectively selected cohort. Six illustrative recoveries cannot estimate a success rate.")]):
            y = 2.56 + i * 1.13
            label(s, .65, y, 3.11, .86, topic, 22, TEAL, True)
            label(s, 3.9, y, 8.72, .86, action, 20, INK, wrap=True)
        foot(s, "In these examples, a model can return to nearly the same backbone positions and still fit the data worse.")
        note("Use 3ZOJ as the counterexample and 2VXN for scoring sensitivity. The companion claim table links slide numbers to evidence, denominators and limitations.")
    return deck, claims, notes


def export(output, pilot):
    deck, claims, notes = compose(pilot)
    output.mkdir()
    path = output / "presentation.pptx"
    deck.save(path)
    (output / "claims.csv").write_text(as_csv(claims))
    (output / "notes.md").write_text("# Refinement assessment\n\n" + "\n".join(notes))
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        subprocess.run(["soffice", "-env:UserInstallation=" + (temp / "profile").as_uri(),
                        "--headless", "--convert-to", "pdf", "--outdir", str(output), str(path)],
                       check=True, timeout=120)
        pdf = output / "presentation.pdf"
        subprocess.run(["pdftoppm", "-scale-to", "600", "-png", str(pdf), str(temp / "slide")],
                       check=True, timeout=90)
        files = sorted(temp.glob("slide-*.png"))
        if len(files) != len(notes) or len(Presentation(path).slides) != len(notes):
            raise ValueError("Page count changed")
        cols = 1 if pilot else 2
        sheet = Image.new("RGB", (cols * 612, ((len(files) + cols - 1) // cols) * 350), "#BACBCC")
        for i, file in enumerate(files):
            with Image.open(file) as tile:
                sheet.paste(tile, (6 + (i % cols) * 612, 6 + i // cols * 350))
        sheet.save(output / "overview.png")
    print(len(notes), "slides and", len(claims), "claims")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        export(args.output.resolve(), args.pilot)
    else:
        print(len(compose(args.pilot)[0].slides), "slides planned")
