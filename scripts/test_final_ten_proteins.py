"""Check the editable slides and claim-level provenance without rendering."""

import csv
from hashlib import sha256
import sys
from pathlib import Path
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent / "adhoc"))
import ten_protein_claims_2026_12_20 as talk  # noqa: E402


class TestFinalTalk(unittest.TestCase):
    def test_export_and_sources(self):
        *_, claims = talk.material()
        csv_path = talk.EDITION / "claims.csv"
        self.assertEqual(csv_path.read_bytes(), talk.as_csv(claims).encode())
        with csv_path.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 67)
        self.assertEqual({r["protein"] for r in rows},
                         set("1SAR 7R2H 6Q01 2VXN 5KXV 3ZOJ 5XS6 6F1O 6ZWY 7OYN".split())
                         | {"Six selected controls"})
        cache = {}
        for r in rows:
            self.assertTrue(all(r.values()))
            for ref, digest in zip(r["sources"].split(" | "), r["sha256_in_source_order"].split(" | "), strict=True):
                path, loc = ref.split(" ", 1)
                self.assertTrue(loc)
                if path not in cache:
                    cache[path] = sha256((talk.ROOT / path).read_bytes()).hexdigest()
                self.assertEqual(digest, cache[path])

    def test_publication_files(self):
        for filename, value in {
            "presentation.pptx": "48bf289b342db2d29bc82ac8eb1f9b721df469f014ea119ab41705c14df539c2",
            "presentation.pdf": "cb4d5b2d666efcffc67d636cf1041656ad63f8b2f09ed0df1b71d3791dec7565",
            "overview.png": "5e625d59fa7bba0856de7a0dc4f30a648d4581759285683773239d5a043a03e7",
            "notes.md": "c473ffefbf5cec79232be460a57a2aae9ceedf7efa1d272d58ba88cca42084d8",
        }.items():
            self.assertEqual(sha256((talk.EDITION / filename).read_bytes()).hexdigest(), value)

    def test_case_numbers_and_native_notes(self):
        cases = talk.material()[2]
        with ZipFile(talk.EDITION / "presentation.pptx") as archive:
            def text(path):
                return " ".join(e.text or "" for e in ElementTree.fromstring(archive.read(path)).iter()
                                if e.tag.endswith("}t"))

            for i in range(1, 15):
                self.assertGreater(len(text(f"ppt/notesSlides/notesSlide{i}.xml")), 80)
            self.assertNotIn("ppt/slides/slide15.xml", archive.namelist())
            self.assertIn("1SAR", text("ppt/slides/slide1.xml"))
            self.assertIn("0.4191", text("ppt/slides/slide2.xml"))
            self.assertIn("0.2116", text("ppt/slides/slide3.xml"))
            for i, case in enumerate(cases, 8):
                page = text(f"ppt/slides/slide{i}.xml").replace("−", "-")
                self.assertIn(case["pdb_id"], page)
                for stage in ("start", "end"):
                    self.assertIn(f"{case[stage + '_rmsd']:.4f} Å", page)
                    self.assertIn(f"{case['n_' + stage]} pairs", page)
                for offset in case["score_deltas"].values():
                    self.assertIn(f"{offset:+.4f}", page)


if __name__ == "__main__":
    unittest.main()
