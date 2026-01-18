#!/usr/bin/env python3
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional, Set, Tuple

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white

# -------------------------
# Settings
# -------------------------
YEAR = 2026
OUTFILE = "2026_planner_full_hyperlinked.pdf"
ACCENT = HexColor("#595e48")  # user color
FRAME_COLOR = ACCENT
OUTER_BAND = 2 * mm
LIGHT_ACCENT = HexColor("#8f947c")
BLEED = 0  # points
SEAM_OVERLAP = 0  # points

PAGE_W, PAGE_H = A4
ML, MR, MT, MB = 14 * mm, 14 * mm, 14 * mm, 14 * mm

FONT = "Helvetica"
FONT_B = "Helvetica-Bold"

# Layout tuning
TAB_W = 10 * mm
TAB_H = 10 * mm
TAB_GAP = -0.5 * mm  # slight overlap for stacked tabs

# -------------------------
# Data helpers
# -------------------------
@dataclass(frozen=True)
class PageRef:
    bookmark: str

def daterange_year(year: int) -> List[date]:
    d = date(year, 1, 1)
    out: List[date] = []
    while d.year == year:
        out.append(d)
        d += timedelta(days=1)
    return out

def monday_of_week(d: date) -> date:
    return d - timedelta(days=d.weekday())  # Monday=0

def week_key(monday: date) -> str:
    # Monday date uniquely identifies the week page
    return f"WEEK_{monday.isoformat()}"

def day_key(d: date) -> str:
    return f"DAY_{d.isoformat()}"

def month_key(m: int) -> str:
    return f"MONTH_{m:02d}"

def diary_key(d: date) -> str:
    return f"DIARY_{d.isoformat()}"

def safe_link_rect(c: canvas.Canvas, x: float, y: float, w: float, h: float, dest: str):
    c.linkRect("", dest, (x, y, x + w, y + h), relative=0, thickness=0)

# -------------------------
# UI primitives
# -------------------------
def set_title(c: canvas.Canvas, title: str, subtitle: str | None = None):
    c.setFillColor(ACCENT)
    c.setFont(FONT_B, 20)
    c.drawString(ML, PAGE_H - MT - 8, title)
    if subtitle:
        c.setFont(FONT, 11)
        c.drawString(ML, PAGE_H - MT - 30, subtitle)
    c.setFillColor(black)

def footer(c: canvas.Canvas, page_num: int):
    c.setFont(FONT, 9)
    c.setFillColor(ACCENT)
    c.drawRightString(PAGE_W - MR, MB - 5, str(page_num))
    c.setFillColor(black)

def draw_tabs(c: canvas.Canvas, refs: Dict[str, PageRef]):
    """
    Right-side clickable tabs shown on every page.
    """
    frame_pad = OUTER_BAND + 3 * mm
    band_w = (ML - frame_pad) - OUTER_BAND
    x = PAGE_W - OUTER_BAND - band_w
    top = PAGE_H - MT - 40
    top_shadow_h = 1.0 * mm

    # Primary tabs (compact)
    primary_all = [
        ("Year", "YEAR"),
        ("Months", "MONTHS"),
        ("Weeks", "WEEKS"),
        ("Days", "DAYS"),
        ("Diary", "DIARY"),
        ("Notes", "NOTES"),
    ]
    primary = [(label, key) for label, key in primary_all if key in refs]

    tab_positions = []
    y = top
    for label, key in primary:
        tab_positions.append((y, label, key, ACCENT))
        y -= (TAB_H + TAB_GAP)

    # Month mini-tabs (Jan–Dec)
    if "MONTHS" in refs:
        y -= 0.5
        months = [(calendar.month_abbr[m], month_key(m)) for m in range(1, 13)]
    else:
        months = []
    for label, mkey in months:
        tab_positions.append((y, label, mkey, LIGHT_ACCENT))
        y -= (TAB_H + TAB_GAP)

    c.setFont(FONT, 7.5)
    topmost_y = tab_positions[0][0] if tab_positions else None
    for y, label, key, fill in reversed(tab_positions):
        is_topmost = (y == topmost_y)
        # subtle shadow
        if not is_topmost:
            c.setFillColor(HexColor("#4a4a40"))
            c.roundRect(x + 1, y - TAB_H - 1, band_w, TAB_H, 3, stroke=0, fill=1)

        c.setFillColor(fill)
        c.setStrokeColor(black)
        c.setLineWidth(0.6)
        c.roundRect(x, y - TAB_H, band_w, TAB_H, 3, stroke=1, fill=1)

        # top shadow band to give depth
        if not is_topmost:
            c.setFillColor(HexColor("#4a4a40"))
            c.roundRect(x + 1, y - top_shadow_h, band_w - 2, top_shadow_h, 2, stroke=0, fill=1)

        c.setFillColor(white)
        c.saveState()
        c.translate(x + band_w / 2, y - TAB_H / 2)
        c.rotate(90)
        c.drawCentredString(0, -3, label)
        c.restoreState()
        c.setFillColor(black)
        if key in refs:
            safe_link_rect(c, x, y - TAB_H, band_w, TAB_H, refs[key].bookmark)

def draw_frame(c: canvas.Canvas):
    c.saveState()
    frame_pad = OUTER_BAND + 3 * mm
    inner_left = ML - frame_pad
    inner_right = PAGE_W - MR + frame_pad
    inner_bottom = MB - frame_pad
    inner_top = PAGE_H - MT + frame_pad

    # Lighter band between outer band and frame line
    c.setFillColor(LIGHT_ACCENT)
    c.rect(OUTER_BAND, OUTER_BAND,
           PAGE_W - 2 * OUTER_BAND,
           PAGE_H - 2 * OUTER_BAND,
           stroke=0, fill=1)

    # Inner page area (white)
    c.setFillColor(white)
    c.rect(inner_left, inner_bottom,
           inner_right - inner_left,
           inner_top - inner_bottom,
           stroke=0, fill=1)

    # Outer band near page edge
    c.setFillColor(ACCENT)
    c.rect(-BLEED, -BLEED, OUTER_BAND + BLEED, PAGE_H + 2 * BLEED, stroke=0, fill=1)
    c.rect(PAGE_W - OUTER_BAND, -BLEED, OUTER_BAND + BLEED, PAGE_H + 2 * BLEED, stroke=0, fill=1)
    c.rect(-BLEED, PAGE_H - OUTER_BAND, PAGE_W + 2 * BLEED, OUTER_BAND + BLEED, stroke=0, fill=1)
    c.rect(-BLEED, -BLEED, PAGE_W + 2 * BLEED, OUTER_BAND + BLEED, stroke=0, fill=1)

    c.setLineWidth(0.6)
    c.setStrokeColor(FRAME_COLOR)
    c.rect(inner_left, inner_bottom,
           inner_right - inner_left,
           inner_top - inner_bottom,
           stroke=1, fill=0)
    c.restoreState()

# -------------------------
# Pages
# -------------------------
def page_index(c: canvas.Canvas, page_num: int, refs: Dict[str, PageRef]):
    c.bookmarkPage(refs["INDEX"].bookmark)
    set_title(c, f"{YEAR} Planner", "Hyperlinked • Monday start • 24-hour daily pages (00–24)")

    # Quick navigation blocks
    x0 = ML
    y0 = PAGE_H - MT - 80
    box_w = (PAGE_W - ML - MR - 20) / 2
    box_h = 38

    nav = [
        ("Yearly View", "YEAR"),
        ("Monthly View", "MONTHS"),
        ("Weekly View", "WEEKS"),
        ("Daily View", "DAYS"),
        ("Diary View", "DIARY"),
        ("Notes View", "NOTES"),
    ]

    c.setFont(FONT_B, 12)
    c.setFillColor(ACCENT)
    c.drawString(x0, y0, "Jump to")
    c.setFillColor(black)

    c.setFont(FONT, 11)
    y = y0 - 22
    for i, (label, key) in enumerate(nav):
        xx = x0 + (i % 2) * (box_w + 20)
        yy = y - (i // 2) * (box_h + 14)
        c.setFillColor(HexColor("#eef0ea"))
        c.roundRect(xx, yy - box_h, box_w, box_h, 10, stroke=0, fill=1)
        c.setFillColor(black)
        c.drawString(xx + 14, yy - 22, label)
        if key in refs:
            safe_link_rect(c, xx, yy - box_h, box_w, box_h, refs[key].bookmark)

    # Month grid links
    c.setFont(FONT_B, 12)
    c.setFillColor(ACCENT)
    c.drawString(ML, MB + 120, "Months")
    c.setFillColor(black)

    c.setFont(FONT, 11)
    start_y = MB + 100
    col_w = (PAGE_W - ML - MR) / 3
    row_h = 18
    for i in range(12):
        m = i + 1
        col = i % 3
        row = i // 3
        xx = ML + col * col_w
        yy = start_y - row * row_h
        label = calendar.month_name[m]
        c.drawString(xx, yy, label)
        safe_link_rect(c, xx, yy - 2, 120, 14, refs[month_key(m)].bookmark)

    draw_tabs(c, refs)
    footer(c, page_num)

def page_year(c: canvas.Canvas, page_num: int, refs: Dict[str, PageRef]):
    draw_frame(c)
    c.bookmarkPage(refs["YEAR"].bookmark)
    set_title(c, f"{YEAR} Yearly View", "12-month overview • tap a month tab to jump")

    # 12 mini calendars in a grid (Monday start)
    cal = calendar.Calendar(firstweekday=calendar.MONDAY)
    is_landscape = PAGE_W > PAGE_H
    if is_landscape:
        cols, rows = 4, 3
        pad = 1.5 * mm
        max_box_h = (PAGE_H - MT - MB - 24*mm - pad*(rows-1)) / rows
        max_box_w = (PAGE_W - ML - MR - pad*(cols-1)) / cols
        box_h = min(max_box_h, max_box_w)
        box_w = box_h
        total_w = cols * box_w + pad * (cols - 1)
        x0 = ML + ((PAGE_W - ML - MR) - total_w) / 2
        total_h = rows * box_h + pad * (rows - 1)
        y0 = MB + ((PAGE_H - MT - MB) - total_h) / 2 + (total_h - box_h)
    else:
        cols, rows = 3, 4
        pad = 6 * mm
        box_w = (PAGE_W - ML - MR - pad*(cols-1)) / cols
        box_h = (PAGE_H - MT - MB - 70*mm - pad*(rows-1)) / rows
        x0 = ML
        y0 = PAGE_H - MT - 60*mm

    for i in range(12):
        m = i + 1
        col = i % cols
        row = i // cols
        x = x0 + col * (box_w + pad)
        y = y0 - row * (box_h + pad)

        # month title
        c.setFillColor(ACCENT)
        c.setFont(FONT_B, 10)
        c.drawString(x + 4, y + box_h - 12, calendar.month_abbr[m])
        c.setFillColor(black)

        # outline
        c.setLineWidth(0.6)
        c.rect(x, y, box_w, box_h, stroke=1, fill=0)

        # clickable whole mini-calendar -> month page
        if month_key(m) in refs:
            safe_link_rect(c, x, y, box_w, box_h, refs[month_key(m)].bookmark)

        # mini grid
        weeks = cal.monthdayscalendar(YEAR, m)
        rows = len(weeks)
        header_y = y + box_h - 24
        grid_top = header_y - 6  # top of day grid (header row above)
        grid_bottom = y
        cell_w = box_w / 7
        cell_h = (grid_top - grid_bottom) / rows
        # header row
        c.setFont(FONT, 6.8)
        dow = ["M","T","W","T","F","S","S"]
        for j, dn in enumerate(dow):
            c.drawCentredString(x + j*cell_w + cell_w/2, header_y, dn)
        # grid lines (box the dates)
        c.setLineWidth(0.3)
        for r in range(rows):
            yy = grid_top - r * cell_h
            c.line(x, yy, x + box_w, yy)
        for j in range(8):
            xx = x + j * cell_w
            c.line(xx, grid_top, xx, grid_bottom)
        c.setLineWidth(0.6)
        # days
        for r, wk in enumerate(weeks):
            for j, day in enumerate(wk):
                if day == 0: 
                    continue
                cx = x + j * cell_w + cell_w / 2
                cy = grid_top - (r + 1) * cell_h + (cell_h - 6) / 2
                c.drawCentredString(cx, cy, str(day))

    draw_tabs(c, refs)
    footer(c, page_num)

def page_month(c: canvas.Canvas, page_num: int, m: int, refs: Dict[str, PageRef], day_refs: Optional[Dict[date, PageRef]]):
    draw_frame(c)
    c.bookmarkPage(refs[month_key(m)].bookmark)

    set_title(c, f"{calendar.month_name[m]} {YEAR}", "Monthly View • click a date to open its daily page")

    # back links row
    y_nav = PAGE_H - MT - 44
    c.setFont(FONT, 10)
    c.setFillColor(ACCENT)
    if "YEAR" in refs:
        c.drawString(ML, y_nav, "Year")
        safe_link_rect(c, ML, y_nav-2, 35, 14, refs["YEAR"].bookmark)
    c.setFillColor(black)

    # Calendar grid (Monday start)
    cal = calendar.Calendar(firstweekday=calendar.MONDAY)
    weeks = cal.monthdatescalendar(YEAR, m)

    grid_left = ML
    grid_top = PAGE_H - MT - 80
    grid_w = PAGE_W - ML - MR - (TAB_W + 6)  # leave space for tabs
    grid_h = 120 * mm

    cols = 7
    rows = len(weeks) + 1
    cw = grid_w / cols
    ch = grid_h / rows

    # day headers
    c.setFont(FONT_B, 10)
    c.setFillColor(ACCENT)
    for i, dn in enumerate(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]):
        c.drawString(grid_left + i*cw + 4, grid_top + 4, dn)
    c.setFillColor(black)

    c.setLineWidth(0.6)
    for r in range(rows+1):
        y = grid_top - r*ch
        c.line(grid_left, y, grid_left + grid_w, y)
    for i in range(cols+1):
        x = grid_left + i*cw
        c.line(x, grid_top, x, grid_top - rows*ch)

    c.setFont(FONT, 10)
    for r, week in enumerate(weeks, start=1):
        for i, d in enumerate(week):
            x = grid_left + i*cw
            y = grid_top - r*ch
            in_month = (d.month == m and d.year == YEAR)
            if not in_month:
                c.setFillColor(HexColor("#9aa08b"))
            else:
                c.setFillColor(black)
            c.drawString(x + 4, y + ch - 14, str(d.day))
            c.setFillColor(black)
            if in_month and day_refs and d in day_refs:
                safe_link_rect(c, x+1, y+1, cw-2, ch-2, day_refs[d].bookmark)

    # Monthly notes / goals section (simple, clean)
    box_title_y = grid_top - rows*ch - 18
    is_landscape = PAGE_W > PAGE_H
    box_h = 70 * mm
    box_w = grid_w - 4 if is_landscape else grid_w
    title_pad = 4 * mm
    box_y = box_title_y - title_pad
    c.setFillColor(ACCENT)
    c.setFont(FONT_B, 12)
    c.drawString(ML, box_title_y, "MONTH FOCUS")
    c.setFillColor(black)

    c.setLineWidth(0.6)
    if is_landscape:
        box_x = ML + 2
        min_bottom = MB + 24
        if box_y - box_h < min_bottom:
            box_h = box_y - min_bottom
    else:
        box_x = ML
    c.rect(box_x, box_y - box_h, box_w, box_h, stroke=1, fill=0)
    c.setLineWidth(0.3)
    yy = box_y - 12
    while yy > box_y - box_h + 10:
        c.line(box_x + 6, yy, box_x + box_w - 6, yy)
        yy -= 12

    draw_tabs(c, refs)
    footer(c, page_num)

def page_week(c: canvas.Canvas, page_num: int, monday: date, refs: Dict[str, PageRef], day_refs: Optional[Dict[date, PageRef]]):
    draw_frame(c)
    wk_bm = refs[week_key(monday)].bookmark
    c.bookmarkPage(wk_bm)

    # week range
    sunday = monday + timedelta(days=6)
    title = f"Week of {monday.strftime('%d %b %Y')} – {sunday.strftime('%d %b %Y')}"
    set_title(c, title, "Weekly Overview • click a day header to open daily page")

    # navigation
    y_nav = PAGE_H - MT - 44
    c.setFont(FONT, 10)
    c.setFillColor(ACCENT)
    if "WEEKS" in refs:
        c.drawString(ML, y_nav, "Weeks")
        safe_link_rect(c, ML, y_nav-2, 45, 14, refs["WEEKS"].bookmark)
    c.setFillColor(black)

    # 7 day boxes (Mon–Sun) + notes column
    left = ML
    top = PAGE_H - MT - 80
    w = PAGE_W - ML - MR - (TAB_W + 6)
    h = 150 * mm

    col_gap = 8
    day_box_w = (w - col_gap) / 2
    notes_w = day_box_w

    # day grid: 2 columns (Mon-Thu) and (Fri-Sun) stacked
    # We'll do 4 rows left, 3 rows left + a small priorities area
    c.setLineWidth(0.6)

    # Draw day boxes (stacked)
    row_h = h / 4
    days = [monday + timedelta(days=i) for i in range(7)]

    # Left column (Mon–Thu)
    for i in range(4):
        d = days[i]
        x = left
        y = top - (i+1)*row_h
        c.rect(x, y, day_box_w, row_h, stroke=1, fill=0)

        c.setFillColor(ACCENT)
        c.setFont(FONT_B, 10)
        hdr = d.strftime("%a %d")
        c.drawString(x+6, y + row_h - 14, hdr)
        c.setFillColor(black)
        if day_refs and d in day_refs:
            safe_link_rect(c, x, y + row_h - 18, 70, 16, day_refs[d].bookmark)

        # faint lines
        c.setLineWidth(0.3)
        yy = y + row_h - 24
        while yy > y + 10:
            c.line(x+6, yy, x + day_box_w - 6, yy)
            yy -= 12
        c.setLineWidth(0.6)

    # Right column (Fri–Sun) + priorities under
    rx = left + day_box_w + col_gap
    ry_top = top
    r_row_h = h / 4
    for j in range(3):
        d = days[4+j]
        y = ry_top - (j+1)*r_row_h
        c.rect(rx, y, notes_w, r_row_h, stroke=1, fill=0)

        c.setFillColor(ACCENT)
        c.setFont(FONT_B, 10)
        hdr = d.strftime("%a %d")
        c.drawString(rx+6, y + r_row_h - 14, hdr)
        c.setFillColor(black)
        if day_refs and d in day_refs:
            safe_link_rect(c, rx, y + r_row_h - 18, 70, 16, day_refs[d].bookmark)

        c.setLineWidth(0.3)
        yy = y + r_row_h - 24
        while yy > y + 10:
            c.line(rx+6, yy, rx + notes_w - 6, yy)
            yy -= 12
        c.setLineWidth(0.6)

    # Bottom-right: weekly priorities / tasks
    y_pri = ry_top - 4*r_row_h
    c.rect(rx, y_pri, notes_w, r_row_h, stroke=1, fill=0)
    c.setFillColor(ACCENT)
    c.setFont(FONT_B, 10)
    c.drawString(rx+6, y_pri + r_row_h - 14, "Weekly Focus")
    c.setFillColor(black)
    c.setLineWidth(0.3)
    yy = y_pri + r_row_h - 24
    while yy > y_pri + 10:
        c.line(rx+6, yy, rx + notes_w - 6, yy)
        yy -= 12
    c.setLineWidth(0.6)

    draw_tabs(c, refs)
    footer(c, page_num)

def page_daily(
    c: canvas.Canvas,
    page_num: int,
    d: date,
    refs: Dict[str, PageRef],
    day_refs: Dict[date, PageRef],
):
    draw_frame(c)
    bm = day_refs[d].bookmark
    c.bookmarkPage(bm)

    # Simple full-date header
    header_y = PAGE_H - MT - 18
    c.setFont(FONT_B, 12)
    c.setFillColor(ACCENT)
    c.drawString(ML, header_y, d.strftime("%A, %d %B %Y"))
    c.setFillColor(black)

    # Columns
    left_x = ML
    right_x = PAGE_W - MR - (TAB_W + 6)
    col_gap = 6 * mm
    sched_w = (right_x - left_x - col_gap) * 0.64
    side_w = (right_x - left_x - col_gap) - sched_w

    sched_x = left_x
    side_x = left_x + sched_w + col_gap

    schedule_top = PAGE_H - MT - 50
    schedule_bottom = MB + 16
    if PAGE_W > PAGE_H:
        schedule_top = PAGE_H - MT - 42
        schedule_bottom = MB + 22

    # Schedule (full height)
    c.setFillColor(black)
    c.setFont(FONT_B, 9)
    c.drawString(sched_x, schedule_top + 8, "Schedule")

    c.setLineWidth(0.6)
    c.setFont(FONT, 8)
    line_h = (schedule_top - schedule_bottom) / 24
    yy = schedule_top
    label_w = 30
    line_start = sched_x + label_w + 4
    short_len = (sched_w - (line_start - sched_x)) * 0.88
    for h in range(0, 24):
        # main hour line
        c.setFillColor(black)
        c.line(line_start, yy, sched_x + sched_w, yy)
        # label and centered light line between hour lines
        mid_y = yy - (line_h / 2)
        c.setFillColor(HexColor("#7d7f72"))
        c.drawRightString(sched_x + label_w, mid_y - 2.5, f"{h:02d}:00")
        c.setLineWidth(0.4)
        c.setStrokeColor(HexColor("#c5c7bd"))
        short_x0 = line_start + ((sched_w - (line_start - sched_x)) - short_len) / 2
        c.line(short_x0, mid_y, short_x0 + short_len, mid_y)
        c.setLineWidth(0.6)
        c.setStrokeColor(black)
        yy -= line_h
    c.line(line_start, schedule_bottom, sched_x + sched_w, schedule_bottom)

    # Right column sections
    section_gap = 8
    title_gap = 5
    line_gap = 12
    sy = schedule_top + 14
    if PAGE_W > PAGE_H:
        line_gap = 10
        sy = schedule_top + 10

    def draw_section(title: str, lines: int, checkbox: bool = False):
        nonlocal sy
        c.setFont(FONT_B, 9)
        c.setFillColor(black)
        c.drawString(side_x, sy, title)
        c.setLineWidth(0.6)
        c.line(side_x, sy - title_gap, side_x + side_w, sy - title_gap)
        c.setFont(FONT, 9)
        y = sy - title_gap - 10
        for _ in range(lines):
            if checkbox:
                c.rect(side_x, y - 3, 6, 6, stroke=1, fill=0)
                c.line(side_x + 10, y - 3, side_x + side_w, y - 3)
            else:
                c.line(side_x, y - 3, side_x + side_w, y - 3)
            y -= line_gap
        sy = y - section_gap

    draw_section("Priorities", 3, checkbox=False)
    draw_section("Habits", 3, checkbox=False)
    draw_section("Tasks", 8 if PAGE_W <= PAGE_H else 6, checkbox=True)

    # Notes grid fills remaining space
    notes_top = sy + line_gap - 14
    notes_bottom = schedule_bottom
    if notes_top - notes_bottom > 20:
        c.setFont(FONT_B, 9)
        c.drawString(side_x, notes_top, "Notes")
        grid_top = notes_top - title_gap - 10
        grid_bottom = notes_bottom + 2
        c.setLineWidth(0.3)
        cell = 6 * mm
        max_rows = int((notes_top - notes_bottom) / cell)
        max_cols = int((side_w - 4) / cell)
        rows = max(1, min(27, max_rows))
        cols = max(1, min(10, max_cols))
        grid_h = cell * rows
        grid_w = cell * cols
        grid_x = side_x + 2
        grid_y = grid_bottom
        grid_top = grid_y + grid_h
        y = grid_y
        while y <= grid_top:
            c.line(grid_x, y, grid_x + grid_w, y)
            y += cell
        x = grid_x
        while x <= grid_x + grid_w:
            c.line(x, grid_y, x, grid_y + grid_h)
            x += cell

    draw_tabs(c, refs)
    footer(c, page_num)

def page_diary(c: canvas.Canvas, page_num: int, d: date, refs: Dict[str, PageRef], day_refs: Optional[Dict[date, PageRef]], diary_refs: Dict[date, PageRef]):
    draw_frame(c)
    c.bookmarkPage(diary_refs[d].bookmark)

    set_title(c, d.strftime("%A · %d %B %Y"), "Diary")

    # Navigation row
    nav_y = PAGE_H - MT - 44
    c.setFont(FONT, 10)
    c.setFillColor(ACCENT)
    if day_refs and d in day_refs:
        c.drawString(ML, nav_y, "Daily")
        safe_link_rect(c, ML, nav_y - 2, 45, 14, day_refs[d].bookmark)
    c.setFillColor(black)

    # Lined area
    left = ML
    right = PAGE_W - MR - (TAB_W + 6)
    top = PAGE_H - MT - 70
    bottom = MB + 20

    c.setLineWidth(0.3)
    if PAGE_W > PAGE_H:
        gap = 18 * mm
        mid_x = (left + right) / 2
        left_end = mid_x - gap / 2
        right_start = mid_x + gap / 2
        y = top
        while y > bottom:
            c.line(left, y, left_end, y)
            c.line(right_start, y, right, y)
            y -= 12
    else:
        y = top
        while y > bottom:
            c.line(left, y, right, y)
            y -= 12

    draw_tabs(c, refs)
    footer(c, page_num)

def page_notes(c: canvas.Canvas, page_num: int, refs: Dict[str, PageRef], n: int, total: int):
    draw_frame(c)
    # Notes section bookmark only on first notes page
    if n == 1:
        c.bookmarkPage(refs["NOTES"].bookmark)

    set_title(c, "Notes", f"Lined pages • {n}/{total}")

    # Lined area
    left = ML
    right = PAGE_W - MR - (TAB_W + 6)
    top = PAGE_H - MT - 70
    bottom = MB + 20

    c.setLineWidth(0.3)
    if PAGE_W > PAGE_H:
        gap = 18 * mm
        mid_x = (left + right) / 2
        left_end = mid_x - gap / 2
        right_start = mid_x + gap / 2
        y = top
        while y > bottom:
            c.line(left, y, left_end, y)
            c.line(right_start, y, right, y)
            y -= 12
    else:
        y = top
        while y > bottom:
            c.line(left, y, right, y)
            y -= 12

    # Nav
    c.setFont(FONT, 10)
    c.setFillColor(ACCENT)
    c.setFillColor(black)

    draw_tabs(c, refs)
    footer(c, page_num)

# -------------------------
# Build planner
# -------------------------
def set_theme(accent_hex: str, light_hex: Optional[str] = None):
    global ACCENT, FRAME_COLOR, LIGHT_ACCENT
    ACCENT = HexColor(accent_hex)
    FRAME_COLOR = ACCENT
    if light_hex:
        LIGHT_ACCENT = HexColor(light_hex)

def set_page_size(orientation: str):
    global PAGE_W, PAGE_H
    if orientation == "landscape":
        PAGE_W, PAGE_H = landscape(A4)
    else:
        PAGE_W, PAGE_H = A4

def build_planner(
    output_path: str,
    year: int,
    accent_hex: str,
    light_hex: Optional[str],
    include_sections: Set[str],
    orientation: str = "portrait",
):
    global YEAR
    YEAR = year
    set_theme(accent_hex, light_hex)
    set_page_size(orientation)

    all_days = daterange_year(YEAR)

    # Weekly pages: all Mondays that appear in the year (including the week containing Jan 1)
    first_monday = monday_of_week(all_days[0])
    last_monday = monday_of_week(all_days[-1])
    mondays: List[date] = []
    d = first_monday
    while d <= last_monday:
        mondays.append(d)
        d += timedelta(days=7)

    # References (bookmarks)
    refs: Dict[str, PageRef] = {}
    if "YEAR" in include_sections:
        refs["YEAR"] = PageRef("YEAR")
    if "MONTHS" in include_sections:
        refs["MONTHS"] = PageRef("MONTHS")
        for m in range(1, 13):
            refs[month_key(m)] = PageRef(month_key(m))
    if "WEEKS" in include_sections:
        refs["WEEKS"] = PageRef("WEEKS")
        for m in mondays:
            refs[week_key(m)] = PageRef(week_key(m))
    if "DAYS" in include_sections:
        refs["DAYS"] = PageRef("DAYS")
    if "DIARY" in include_sections:
        refs["DIARY"] = PageRef("DIARY")
    if "NOTES" in include_sections:
        refs["NOTES"] = PageRef("NOTES")

    day_refs: Optional[Dict[date, PageRef]] = None
    if "DAYS" in include_sections:
        day_refs = {d: PageRef(day_key(d)) for d in all_days}
    diary_refs: Optional[Dict[date, PageRef]] = None
    if "DIARY" in include_sections:
        diary_refs = {d: PageRef(diary_key(d)) for d in all_days}

    c = canvas.Canvas(output_path, pagesize=(PAGE_W, PAGE_H))
    c.setTitle(f"{YEAR} Planner")

    page_num = 1

    # YEAR
    if "YEAR" in include_sections:
        page_year(c, page_num, refs)
        c.showPage(); page_num += 1

    # 12 MONTHS
    if "MONTHS" in include_sections:
        for m in range(1, 13):
            if m == 1 and "MONTHS" in refs:
                c.bookmarkPage(refs["MONTHS"].bookmark)
            page_month(c, page_num, m, refs, day_refs)
            c.showPage(); page_num += 1

    # ALL WEEKS
    if "WEEKS" in include_sections:
        weeks_bookmarked = False
        for mon in mondays:
            # only include weeks that touch the target year (so week of Dec 29, 2025 is still useful for Jan 1–4)
            week_days = [mon + timedelta(days=i) for i in range(7)]
            if not any(d.year == YEAR for d in week_days):
                continue

            local_day_refs: Optional[Dict[date, PageRef]] = None
            if day_refs:
                # Ensure day_refs exist for the year; for out-of-year days, link to nearest in-year day (simple fallback)
                local_day_refs = {}
                for dday in week_days:
                    if dday.year == YEAR:
                        local_day_refs[dday] = day_refs[dday]
                    else:
                        local_day_refs[dday] = day_refs[all_days[0]] if dday < all_days[0] else day_refs[all_days[-1]]

            if not weeks_bookmarked and "WEEKS" in refs:
                c.bookmarkPage(refs["WEEKS"].bookmark)
                weeks_bookmarked = True

            page_week(c, page_num, mon, refs, local_day_refs)
            c.showPage(); page_num += 1

    # ALL DAYS
    if day_refs:
        for dday in all_days:
            if dday == all_days[0] and "DAYS" in refs:
                c.bookmarkPage(refs["DAYS"].bookmark)
            page_daily(c, page_num, dday, refs, day_refs)
            c.showPage(); page_num += 1

    # ALL DIARY PAGES
    if diary_refs:
        for dday in all_days:
            if dday == all_days[0] and "DIARY" in refs:
                c.bookmarkPage(refs["DIARY"].bookmark)
            page_diary(c, page_num, dday, refs, day_refs, diary_refs)
            c.showPage(); page_num += 1

    # NOTES (add e.g. 40 pages; change if you want)
    if "NOTES" in include_sections:
        notes_pages = 40
        for i in range(1, notes_pages + 1):
            page_notes(c, page_num, refs, i, notes_pages)
            c.showPage(); page_num += 1

    c.save()
    print(f"Created: {output_path}")

def build():
    include_sections = {"YEAR", "MONTHS", "WEEKS", "DAYS", "DIARY", "NOTES"}
    build_planner(OUTFILE, YEAR, "#595e48", "#8f947c", include_sections, "portrait")

def build_sample(
    output_path: str,
    year: int,
    accent_hex: str,
    light_hex: Optional[str],
    include_sections: Set[str],
    orientation: str = "portrait",
):
    global YEAR
    YEAR = year
    set_theme(accent_hex, light_hex)
    set_page_size(orientation)

    all_days = daterange_year(YEAR)
    first_day = all_days[0]
    first_monday = monday_of_week(first_day)

    refs: Dict[str, PageRef] = {}
    if "YEAR" in include_sections:
        refs["YEAR"] = PageRef("YEAR")
    if "MONTHS" in include_sections:
        refs["MONTHS"] = PageRef("MONTHS")
        refs[month_key(1)] = PageRef(month_key(1))
    if "WEEKS" in include_sections:
        refs["WEEKS"] = PageRef("WEEKS")
        refs[week_key(first_monday)] = PageRef(week_key(first_monday))
    if "DAYS" in include_sections:
        refs["DAYS"] = PageRef("DAYS")
        refs[day_key(first_day)] = PageRef(day_key(first_day))
    if "DIARY" in include_sections:
        refs["DIARY"] = PageRef("DIARY")
        refs[diary_key(first_day)] = PageRef(diary_key(first_day))
    if "NOTES" in include_sections:
        refs["NOTES"] = PageRef("NOTES")

    day_refs: Optional[Dict[date, PageRef]] = None
    if "DAYS" in include_sections:
        day_refs = {first_day: PageRef(day_key(first_day))}

    diary_refs: Optional[Dict[date, PageRef]] = None
    if "DIARY" in include_sections:
        diary_refs = {first_day: PageRef(diary_key(first_day))}

    c = canvas.Canvas(output_path, pagesize=(PAGE_W, PAGE_H))
    c.setTitle(f"{YEAR} Planner Sample")
    page_num = 1

    if "YEAR" in include_sections:
        page_year(c, page_num, refs)
        c.showPage(); page_num += 1

    if "MONTHS" in include_sections:
        c.bookmarkPage(refs["MONTHS"].bookmark)
        page_month(c, page_num, 1, refs, day_refs)
        c.showPage(); page_num += 1

    if "WEEKS" in include_sections:
        if "WEEKS" in refs:
            c.bookmarkPage(refs["WEEKS"].bookmark)
        page_week(c, page_num, first_monday, refs, day_refs)
        c.showPage(); page_num += 1

    if day_refs:
        if "DAYS" in refs:
            c.bookmarkPage(refs["DAYS"].bookmark)
        page_daily(c, page_num, first_day, refs, day_refs)
        c.showPage(); page_num += 1

    if diary_refs:
        if "DIARY" in refs:
            c.bookmarkPage(refs["DIARY"].bookmark)
        page_diary(c, page_num, first_day, refs, day_refs, diary_refs)
        c.showPage(); page_num += 1

    if "NOTES" in include_sections:
        page_notes(c, page_num, refs, 1, 1)
        c.showPage(); page_num += 1

    c.save()

if __name__ == "__main__":
    build()
