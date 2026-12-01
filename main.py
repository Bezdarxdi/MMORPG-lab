import logging
import sys
from gamelab.scenarios import run_all


def setup_logging(log_file="game.log"):
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter("  %(message)s"))
    file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[console, file_handler], force=True)


def main():
    setup_logging()
    run_all()


if __name__ == "__main__":
    main()
