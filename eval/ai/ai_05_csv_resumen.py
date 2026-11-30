"""Utility to summarize numeric columns of a CSV file."""

import argparse
import csv
import logging
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger(__name__)


def read_csv(path: Path) -> List[Dict[str, str]]:
    """Read a CSV file into a list of dictionaries.

    Args:
        path: Path to the CSV file.

    Returns:
        A list of rows represented as dictionaries.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def summarize(rows: List[Dict[str, str]]) -> Dict[str, Dict[str, float]]:
    """Compute count, sum and average for each numeric column.

    Args:
        rows: Rows read from the CSV file.

    Returns:
        A dictionary mapping column names to their statistics.
    """
    values: Dict[str, List[float]] = defaultdict(list)
    for row in rows:
        for column, text in row.items():
            try:
                values[column].append(float(text))
            except (TypeError, ValueError):
                continue
    return {
        column: {"count": len(nums), "sum": sum(nums), "average": sum(nums) / len(nums)}
        for column, nums in values.items()
        if nums
    }


def main() -> None:
    """Entry point of the script."""
    parser = argparse.ArgumentParser(description="Summarize numeric CSV columns.")
    parser.add_argument("file", type=Path, help="Path to the CSV file")
    args = parser.parse_args()
    # Read and summarize the data
    rows = read_csv(args.file)
    for column, stats in summarize(rows).items():
        print(f"{column}: {stats}")


if __name__ == "__main__":
    main()
