import cv2
import numpy as np

from tableextract.grid import erase_rules, gap_columns, grid_lines


def _sheet(column_rules):
    """A white page with 5 ruled rows, letter-high strokes and 2 text columns."""
    page = np.full((600, 1400), 255, np.uint8)
    for y in range(100, 601, 80):
        cv2.line(page, (50, y), (1350, y), 0, 2)
    if column_rules:
        for x in (50, 700, 1350):
            cv2.line(page, (x, 100), (x, 580), 0, 2)
    for y in range(125, 560, 80):
        for x in (100, 110, 120, 1200, 1210, 1220):
            cv2.line(page, (x, y), (x, y + 26), 0, 3)
    return page


def _binary(page):
    return cv2.threshold(page, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]


def test_letter_strokes_are_not_column_rules():
    _, col_xs = grid_lines(_binary(_sheet(column_rules=True)))
    assert len(col_xs) == 3
    assert grid_lines(_binary(_sheet(column_rules=False))) == ([], [])


def test_erase_rules_keeps_the_text():
    page = _sheet(column_rules=True)
    clean = erase_rules(page, _binary(page))
    assert clean[100, 400] == 255
    assert clean[300, 700] == 255
    assert clean[135, 100] == 0


def test_gap_columns_after_erasing_row_rules():
    page = _sheet(column_rules=False)
    clean = erase_rules(page, _binary(page))
    inner = [x for x in gap_columns(_binary(clean), [100, 580]) if 130 < x < 1190]
    assert len(inner) == 1
