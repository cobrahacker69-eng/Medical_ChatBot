"""Read the original frozen holdout. Redirect only the output directory."""
from pathlib import Path
from tests import final_matrix as frozen

if __name__ == "__main__":
    target = Path("docs/phase8")
    digest = (frozen.OUT/"digest.txt").read_bytes()
    (target/"digest.txt").write_bytes(digest)
    frozen.OUT = target
    frozen.evaluate("holdout")
