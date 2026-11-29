# ==============================================================================
# charts.py  -  Simple charts drawn on a tkinter Canvas (Feature F5, Activity 7)
# Owner: Bhupen Kumar (S26CSEU0576)
# ==============================================================================
"""Bar and line charts without any external library (works on every laptop)."""

PALETTE = {"bg": "#FFFFFF", "axis": "#94A3B8", "text": "#1E293B",
           "bar": "#2563EB", "bar2": "#F59E0B", "line": "#0F766E", "grid": "#E2E8F0"}


def _size(canvas):
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    if width < 50:                      # window not drawn yet
        width = int(canvas["width"])
        height = int(canvas["height"])
    return width, height


def draw_bar_chart(canvas, labels, values, title, y_max=None, color=None, fmt="{:.1f}"):
    """Vertical bar chart with value labels."""
    canvas.delete("all")
    width, height = _size(canvas)
    left, right, top, bottom = 46, 16, 36, 34
    canvas.create_text(width / 2, 16, text=title, fill=PALETTE["text"],
                       font=("Segoe UI", 11, "bold"))
    if not values:
        canvas.create_text(width / 2, height / 2, text="No data yet",
                           fill=PALETTE["axis"], font=("Segoe UI", 11))
        return
    y_max = y_max or max(max(values), 1) * 1.15
    plot_w, plot_h = width - left - right, height - top - bottom
    for step in range(5):                           # horizontal grid lines
        y = top + plot_h - plot_h * step / 4
        canvas.create_line(left, y, width - right, y, fill=PALETTE["grid"])
        canvas.create_text(left - 6, y, text=f"{y_max * step / 4:.1f}".rstrip("0").rstrip("."), anchor="e",
                           fill=PALETTE["axis"], font=("Segoe UI", 8))
    slot = plot_w / len(values)
    bar_w = min(slot * 0.6, 60)
    for i, (label, value) in enumerate(zip(labels, values)):
        x0 = left + slot * i + (slot - bar_w) / 2
        y0 = top + plot_h - plot_h * value / y_max
        canvas.create_rectangle(x0, y0, x0 + bar_w, top + plot_h,
                                fill=color or PALETTE["bar"], outline="")
        canvas.create_text(x0 + bar_w / 2, y0 - 8, text=fmt.format(value),
                           fill=PALETTE["text"], font=("Segoe UI", 8, "bold"))
        canvas.create_text(x0 + bar_w / 2, height - bottom + 14, text=str(label)[:9],
                           fill=PALETTE["text"], font=("Segoe UI", 8))


def draw_line_chart(canvas, points, title, y_max=10.0):
    """Line chart of (x_label, value) pairs - used for the SGPA trend."""
    canvas.delete("all")
    width, height = _size(canvas)
    left, right, top, bottom = 46, 20, 36, 34
    canvas.create_text(width / 2, 16, text=title, fill=PALETTE["text"],
                       font=("Segoe UI", 11, "bold"))
    if not points:
        canvas.create_text(width / 2, height / 2, text="No data yet",
                           fill=PALETTE["axis"], font=("Segoe UI", 11))
        return
    plot_w, plot_h = width - left - right, height - top - bottom
    for step in range(5):
        y = top + plot_h - plot_h * step / 4
        canvas.create_line(left, y, width - right, y, fill=PALETTE["grid"])
        canvas.create_text(left - 6, y, text=f"{y_max * step / 4:.1f}", anchor="e",
                           fill=PALETTE["axis"], font=("Segoe UI", 8))
    count = len(points)
    coords = []
    for i, (label, value) in enumerate(points):
        x = left + plot_w * (i + 0.5) / count
        y = top + plot_h - plot_h * value / y_max
        coords.append((x, y))
        canvas.create_text(x, height - bottom + 14, text=f"Sem {label}",
                           fill=PALETTE["text"], font=("Segoe UI", 8))
    for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
        canvas.create_line(x1, y1, x2, y2, fill=PALETTE["line"], width=3)
    for (x, y), (_, value) in zip(coords, points):
        canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill=PALETTE["line"], outline="white", width=2)
        canvas.create_text(x, y - 14, text=f"{value:.2f}", fill=PALETTE["text"],
                           font=("Segoe UI", 9, "bold"))


def draw_ca_ese_chart(canvas, courses, title="CA % vs ESE % by course"):
    """Grouped bars: CA percentage (blue) next to ESE percentage (orange)."""
    canvas.delete("all")
    width, height = _size(canvas)
    left, right, top, bottom = 46, 16, 44, 34
    canvas.create_text(width / 2, 16, text=title, fill=PALETTE["text"],
                       font=("Segoe UI", 11, "bold"))
    if not courses:
        canvas.create_text(width / 2, height / 2, text="No data yet",
                           fill=PALETTE["axis"], font=("Segoe UI", 11))
        return
    plot_w, plot_h = width - left - right, height - top - bottom
    for step in range(5):
        y = top + plot_h - plot_h * step / 4
        canvas.create_line(left, y, width - right, y, fill=PALETTE["grid"])
        canvas.create_text(left - 6, y, text=f"{25 * step}%", anchor="e",
                           fill=PALETTE["axis"], font=("Segoe UI", 8))
    canvas.create_rectangle(width - 150, 26, width - 140, 36, fill=PALETTE["bar"], outline="")
    canvas.create_text(width - 136, 31, text="CA", anchor="w", font=("Segoe UI", 8))
    canvas.create_rectangle(width - 100, 26, width - 90, 36, fill=PALETTE["bar2"], outline="")
    canvas.create_text(width - 86, 31, text="ESE", anchor="w", font=("Segoe UI", 8))
    slot = plot_w / len(courses)
    bar_w = min(slot * 0.32, 30)
    for i, course in enumerate(courses):
        ca_pct = course.ca / 60 * 100
        ese_pct = course.ese / 40 * 100
        base_x = left + slot * i + slot / 2
        for offset, pct, col in ((-bar_w, ca_pct, PALETTE["bar"]), (0, ese_pct, PALETTE["bar2"])):
            y0 = top + plot_h - plot_h * pct / 100
            canvas.create_rectangle(base_x + offset, y0, base_x + offset + bar_w,
                                    top + plot_h, fill=col, outline="")
        canvas.create_text(base_x, height - bottom + 14, text=course.code[-7:],
                           fill=PALETTE["text"], font=("Segoe UI", 8))
