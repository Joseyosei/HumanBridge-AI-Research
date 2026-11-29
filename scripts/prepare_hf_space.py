"""Assemble the exact Space upload folder without uploading or accessing credentials."""
from pathlib import Path
import shutil
import subprocess
import tempfile

PIN = "16419a2ef7b98611f58c9df07477d00e5ad61d5f"
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".hf-stage09"
SOURCE = ROOT / "huggingface" / "stage09"

def main():
    if DEST.exists():
        raise SystemExit("Output .hf-stage09 already exists. Rename or remove only that generated folder and retry.")
    with tempfile.TemporaryDirectory(prefix="hb-source-") as tmp:
        repo = Path(tmp) / "upstream"
        repo.mkdir()
        def git(*args):
            subprocess.run(["git", "-C", str(repo), *args], check=True)
        git("init", "-q")
        git("fetch", "--depth=1", "https://github.com/NVIDIA/personaplex.git", PIN)
        actual = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "FETCH_HEAD"], text=True).strip()
        if actual != PIN:
            raise RuntimeError("Upstream revision mismatch.")
        git("checkout", "FETCH_HEAD", "--", "moshi/moshi", "LICENSE-MIT", "moshi/LICENSE.audiocraft", "moshi/LICENSE.moshi")
        # Prepare in a temporary directory; only publish after successful assembly.
        staging = Path(tmp) / "space"
        shutil.copytree(SOURCE, staging, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copytree(repo / "moshi/moshi", staging / "moshi")
        notices = staging / "third_party_licenses"
        notices.mkdir()
        for path in ("LICENSE-MIT", "moshi/LICENSE.audiocraft", "moshi/LICENSE.moshi"):
            shutil.copy2(repo / path, notices / Path(path).name)
        shutil.copytree(staging, DEST)
    print("Prepared .hf-stage09. No secrets, model weights or participant data uploaded.")

if __name__ == "__main__":
    main()
