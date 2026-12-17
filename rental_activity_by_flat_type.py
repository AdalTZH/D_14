import csv
from collections import Counter
from pathlib import Path


DATA = Path(__file__).resolve().parent / "data"
STOCK_COLUMNS = {
    "1-ROOM": "1room_sold",
    "2-ROOM": "2room_sold",
    "3-ROOM": "3room_sold",
    "4-ROOM": "4room_sold",
    "5-ROOM": "5room_sold",
    "EXECUTIVE": "exec_sold",
}
CORE_TYPES = ("3-ROOM", "4-ROOM", "5-ROOM")
QUARTER = "2026Q3"
YEAR_START = "2025Q4"


def main():
    quarter_approvals = Counter()
    year_approvals = Counter()
    with (DATA / "cleaned" / "rental_approvals.csv").open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if YEAR_START <= row["quarter"] <= QUARTER:
                year_approvals[row["flat_type"]] += 1
            if row["quarter"] == QUARTER:
                quarter_approvals[row["flat_type"]] += 1

    sold_flats = Counter()
    with (DATA / "HDBBlockLocationsOneMap.csv").open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            for flat_type, column in STOCK_COLUMNS.items():
                sold_flats[flat_type] += int(row[column])

    print(f"Recorded whole-flat rental approvals for {QUARTER} and {YEAR_START} to {QUARTER}")
    print(f"{'Flat type':<17} {'Qtr approvals':>14} {'Qtr share':>10} "
          f"{'12-mo approvals':>16} {'12-mo share':>12} {'Sold flats':>11} {'12-mo per 1,000':>16}")
    quarter_total = sum(quarter_approvals.values())
    year_total = sum(year_approvals.values())
    groups = [(flat_type, (flat_type,)) for flat_type, _ in year_approvals.most_common()]
    groups.append(("3-5 rooms", CORE_TYPES))
    groups.append(("1-2 rooms + exec", ("1-ROOM", "2-ROOM", "EXECUTIVE")))
    for label, flat_types in groups:
        quarter_count = sum(quarter_approvals[flat_type] for flat_type in flat_types)
        year_count = sum(year_approvals[flat_type] for flat_type in flat_types)
        stock = sum(sold_flats[flat_type] for flat_type in flat_types)
        rate = f"{1_000 * year_count / stock:.1f}" if stock else "n/a"
        print(f"{label:<17} {quarter_count:>14,} {quarter_count / quarter_total:>10.1%} "
              f"{year_count:>16,} {year_count / year_total:>12.1%} {stock:>11,} {rate:>16}")

    print(f"\nTotal recorded approvals: {quarter_total:,} in {QUARTER}, {year_total:,} across 12 months.")
    print("The stock denominator counts sold flats in the block file. "
          "Demand per available rental would require listing counts by flat type.")


if __name__ == "__main__":
    main()
