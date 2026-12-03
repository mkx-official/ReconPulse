import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))            # CLI package: recon/
sys.path.insert(0, str(ROOT / "backend"))  # API package: app/
