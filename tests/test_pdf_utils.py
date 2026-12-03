"""Column splitting on real word positions copied from the BAM PDFs (no invented values)."""

from sources.pdf_utils import parse_label, split_row, split_row_aligned


def _words(spec):
    return [{"text": t, "x0": x0, "x1": x1} for t, x0, x1 in spec]


# Deposit accounts by locality, Dec. 2024, folio 6, page 49: the "Total" row.
# Adjacent columns are only ~2 pt apart, like thousands groups.
TOTAL_2024 = _words([
    ("715", 26.0, 38.0), ("Total", 85.0, 104.0),
    ("32", 168.0, 176.0), ("960", 177.0, 189.0), ("922", 191.0, 203.0),
    ("1", 205.0, 209.0), ("035", 211.0, 223.0), ("179", 224.0, 236.0), ("533", 238.0, 250.0),
    ("2", 257.0, 261.0), ("420", 263.0, 275.0), ("117", 277.0, 288.0),
    ("206", 296.0, 307.0), ("412", 309.0, 321.0), ("537", 323.0, 334.0),
    ("96", 358.0, 365.0), ("873", 367.0, 379.0),
    ("11", 386.0, 394.0), ("082", 396.0, 408.0), ("103", 410.0, 422.0),
    ("95", 445.0, 453.0), ("024", 455.0, 466.0),
    ("32", 473.0, 481.0), ("848", 483.0, 495.0), ("287", 496.0, 508.0),
    ("4", 534.0, 538.0), ("958", 540.0, 552.0),
    ("1", 564.0, 568.0), ("377", 570.0, 581.0), ("173", 583.0, 595.0),
    ("5", 619.0, 623.0), ("332", 625.0, 636.0),
    ("3", 650.0, 654.0), ("352", 656.0, 667.0), ("393", 669.0, 681.0),
    ("35", 691.0, 699.0), ("583", 701.0, 712.0), ("226", 714.0, 726.0),
    ("1", 725.0, 729.0), ("290", 731.0, 743.0), ("252", 745.0, 757.0), ("026", 759.0, 770.0),
])
EDGES_2024 = [203.0, 249.0, 286.0, 335.0, 377.0, 422.0, 466.0, 508.0, 551.0, 595.0, 636.0, 681.0, 726.0, 770.0]


def test_aligned_split_total_row():
    label, values = split_row_aligned(TOTAL_2024, EDGES_2024)
    assert parse_label(label) == ("715", "Total")
    assert values[0] == 32_960_922 and values[1] == 1_035_179_533
    assert values[12] == 35_583_226 and values[13] == 1_290_252_026
    # the 6 segments add up to the total column (number of accounts)
    assert sum(values[0:12:2]) == values[12]


# Branches by locality, Dec. 2025, page 2: Casablanca.
CASA_2025 = _words([
    ("780", 37.4, 54.1), ("CASABLANCA", 69.0, 136.2),
    ("1", 331.2, 336.8), ("050", 339.6, 356.2),
    ("446", 410.1, 426.8), ("804", 429.6, 446.3), ("079", 449.1, 465.8),
    ("791", 512.9, 529.5), ("640", 532.3, 549.0), ("475", 551.8, 568.4),
])


def test_split_branches_row():
    label, values = split_row(CASA_2025, [346.8, 437.0, 543.8], max_dist=50)
    assert parse_label(label) == ("780", "CASABLANCA")
    assert values == [1050, 446_804_079, 791_640_475]
