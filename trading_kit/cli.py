import shutil, sys
from pathlib import Path


def main():
    if sys.argv[1:] != ["setup"]:
        sys.exit("Usage: trading-kit setup")
    dest = Path.home() / ".claude" / "skills" / "trading-kit"
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(Path(__file__).parent / "skill", dest,
                    ignore=shutil.ignore_patterns("__pycache__"))
    print(f"Installed {dest}")
