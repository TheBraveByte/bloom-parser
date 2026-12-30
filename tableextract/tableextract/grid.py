"""OpenCV helpers: skew correction and ruled-grid line detection."""

import cv2
import numpy as np


def cluster(positions, tol):
    """Merge 1-D positions within tol of each other into their means."""
    out = []
    for p in sorted(positions):
        if out and p - out[-1][-1] <= tol:
            out[-1].append(p)
        else:
            out.append([p])
    return [int(np.mean(g)) for g in out]


def deskew(gray):
    """Estimate page skew from the minAreaRect over ink pixels and rotate."""
    inv = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    pts = cv2.findNonZero(inv)
    if pts is None:
        return gray
    angle = cv2.minAreaRect(pts)[2]
    if angle > 45:
        angle -= 90
    if abs(angle) < 0.1 or abs(angle) > 5:
        return gray
    h, w = gray.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(gray, m, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=255)


def grid_lines(binary):
    """Return (row_ys, col_xs) grid boundaries, or ([], []) without a usable
    ruled grid. Columns come from vertical-line segment contours since
    financial tables often rule only part of a column's height."""
    h, w = binary.shape
    horiz = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, w // 25), 1)))
    vert = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(15, h // 60))))
    row_ys = cluster(np.where(horiz.sum(axis=1) > 255 * w * 0.15)[0], tol=4)
    # A column rule spans most of a row. Strokes of letters such as "l" don't.
    gaps = np.diff(row_ys)
    min_len = max(h * 0.015, 0.6 * np.median(gaps)) if len(gaps) else h * 0.04
    segs = []
    for c in cv2.findContours(vert, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, cw, ch = cv2.boundingRect(c)
        if ch >= min_len and cw <= w * 0.02:
            segs.append(x + cw // 2)
    col_xs = cluster(segs, tol=6)
    if len(row_ys) < 2 or len(col_xs) < 2:
        return [], []
    return row_ys, col_xs


def erase_rules(gray, binary):
    """Return gray with long ruled lines painted out. Tesseract reads a page
    crossed by table borders badly, and the grid is already known by then."""
    h, w = binary.shape
    mask = np.zeros_like(binary)
    for size in ((max(40, w // 25), 1), (1, max(40, h // 20))):
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, size)
        mask |= cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    out = gray.copy()
    out[cv2.dilate(mask, np.ones((5, 5), np.uint8)) > 0] = 255
    return out


def gap_columns(binary, row_ys):
    """Fallback for tables without column rules: column boundaries from vertical
    whitespace gaps in the word-pixel projection inside the table body. Pass a
    binary without row rules, or they fill every gap."""
    top, bot = row_ys[0], row_ys[-1]
    filled = binary[top:bot, :].sum(axis=0) > 0
    min_gap = max(8, binary.shape[1] // 75)
    gaps, run = [], 0
    for x, f in enumerate(filled):
        if f:
            if run >= min_gap:
                gaps.append(x - run // 2)
            run = 0
        else:
            run += 1
    return cluster(gaps, tol=6)
