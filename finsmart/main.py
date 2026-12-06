"""Entry point aplikasi desktop FinSmart."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from finsmart.app import create_application


def main() -> int:
    """Menjalankan aplikasi desktop."""
    return create_application().run()


if __name__ == "__main__":
    raise SystemExit(main())
