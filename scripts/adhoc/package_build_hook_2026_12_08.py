"""Bounded wheel import and installed-file admission adaptation, authored 2026-12-08.

Inputs: exactly six byte-pinned historical checkout modules. Output: private
package copies in the build's owned staging directory, included in the
wheel. No product code executes; originals and historical pins are untouched.
The sdist carries these originals and this hook so its wheel rebuild is equal.
"""
import hashlib
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


IMPORTS = {
    "assess_pair.py": (
        "2fdf2fff34a3dfae730c17b17c4290ced7b6c72bcb242ea6e7ed6a27f1b608ba",
        (
            (
                "from assess_refinement import (\n"
                "    STANDARD_AMINO_ACIDS,\n"
                "    compare_pdb_pair,\n"
                "    summarize_pdb_inventory,\n"
                ")\nfrom audit_1sar_retained_evidence import pdb_atoms",
                "from .assess_refinement import (\n"
                "    STANDARD_AMINO_ACIDS,\n"
                "    compare_pdb_pair,\n"
                "    summarize_pdb_inventory,\n"
                ")\nfrom .audit_1sar_retained_evidence import pdb_atoms",
            ),
            (
                '(REPO_ROOT / "scripts" / name).read_bytes()',
                'Path(__file__).with_name(name).read_bytes()',
            ),
            (
                "import math\nfrom pathlib import Path\nimport re\nimport sys",
                "import math\nimport os\nfrom pathlib import Path\nimport re\nimport stat\nimport sys",
            ),
            (
                "def _read_bound_file(row: Any, base_dir: Path, label: str, *, kind: str | None) -> tuple[dict, bytes]:",
                "def _read_regular_bytes(path: Path, message: str) -> bytes:\n"
                "    # Nonblocking open and fd inspection bind the guard to the bytes read.\n"
                "    with open(path, 'rb', opener=lambda name, flags: os.open(name, flags | os.O_NONBLOCK)) as stream:\n"
                "        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):\n"
                "            raise ValueError(message)\n"
                "        return stream.read()\n\n\n"
                "def _read_bound_file(row: Any, base_dir: Path, label: str, *, kind: str | None) -> tuple[dict, bytes]:",
            ),
            (
                "    raw = (path if path.is_absolute() else base_dir / path).read_bytes()",
                "    raw = _read_regular_bytes(path if path.is_absolute() else base_dir / path,\n"
                "                              'Pair input must be a regular file')",
            ),
            (
                "    raw = path.read_bytes()",
                "    raw = _read_regular_bytes(path, 'Pair manifest must be a regular file')",
            ),
            (
                "        raw = args.manifest.read_bytes()",
                "        raw = _read_regular_bytes(args.manifest, 'Pair manifest must be a regular file')",
            ),
        ),
    ),
    "assess_refinement.py": (
        "ecfc6f16f9e5b1c845427934036e8f0efd8274c15d8145467444cbca9fb0628d",
        ((
            "if str(SCRIPT_DIR) not in sys.path:\n"
            "    sys.path.insert(0, str(SCRIPT_DIR))\n\n"
            "from audit_1sar_retained_evidence import ARCHIVE, pdb_atoms  # noqa: E402\n"
            "from t03_reflection_retention import (  # noqa: E402\n"
            "    audit_mtz_retention,\n"
            "    deposition_applicability,\n)",
            "from .audit_1sar_retained_evidence import ARCHIVE, pdb_atoms  # noqa: E402\n"
            "from .t03_reflection_retention import (  # noqa: E402\n"
            "    audit_mtz_retention,\n"
            "    deposition_applicability,\n)",
        ),),
    ),
    "audit_1sar_retained_evidence.py": (
        "8ed22c08212174057c3dea1d1ece57fb525c211fc9c4507add055f39f10fb7b5",
        (("from t13_data_quality import parse_ctruncate",
          "from .t13_data_quality import parse_ctruncate"),),
    ),
    "t03_reflection_retention.py": (
        "fdf2b3650f844d6dd602b0b695586bff2b25a5b9202748b1f1c07b79ff353d4a",
        (("from audit_1sar_retained_evidence import (\n"
          "    _mtz_headers, mtz_crystallographic_context, mtz_observations,\n)",
          "from .audit_1sar_retained_evidence import (\n"
          "    _mtz_headers, mtz_crystallographic_context, mtz_observations,\n)"),),
    ),
    "t13_data_quality.py": (
        "9cf55c75fe51a9711f7df97138ba2404e2144dcc7c7b1c4c6c9419b78191355a",
        (("from toolchain import ccp4_environment, run_capture",
          "from .toolchain import ccp4_environment, run_capture"),),
    ),
    "onesar_t05_phenix_capture.py": (
        "255f962fca04059a680a87343fff35c13c8f772e731153ae562957d2d1d66c70",
        (("    import onesar_t05_population as population",
          "    from . import onesar_t05_population as population"),),
    ),
}


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version, build_data):
        if self.target_name != "wheel":
            return
        staging = Path(self.directory) / ".protstruct-review-private-imports"
        staging.mkdir(parents=True, exist_ok=True)
        for name, (expected, replacements) in IMPORTS.items():
            raw = (Path(self.root) / "scripts" / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f"Packaging input changed: scripts/{name}; review the bounded import adaptation")
            source = raw.decode("utf-8")
            for original, replacement in replacements:
                if source.count(original) != 1:
                    raise ValueError(f"Expected exactly one packaging import block: {name}")
                if replacement == original or replacement in source:
                    raise ValueError(f"Packaging import adaptation must be new and nonempty: {name}")
                source = source.replace(original, replacement)
            destination = staging / name
            destination.write_bytes(source.encode("utf-8"))
            build_data["force_include"][str(destination)] = "protstruct_review/_internal/" + name
