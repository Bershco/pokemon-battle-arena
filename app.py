import subprocess
import sys
from pathlib import Path


def main():
    target = Path(__file__).resolve().parent / "streamlit_app.py"
    raise SystemExit(
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", str(target)],
            check=False,
        ).returncode
    )


if __name__ == "__main__":
    main()
