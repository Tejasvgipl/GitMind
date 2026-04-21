import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.auth_service import hash_password


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/generate_password_hash.py <password>")
        raise SystemExit(1)

    print(hash_password(sys.argv[1]))


if __name__ == "__main__":
    main()
