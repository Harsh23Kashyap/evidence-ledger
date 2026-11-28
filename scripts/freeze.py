import argparse
from pathlib import Path

from src.freeze import seal, verify

BASE = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("seal", "check"))
    arguments = parser.parse_args()
    print(seal(BASE) if arguments.action == "seal" else verify(BASE))


if __name__ == "__main__":
    main()
