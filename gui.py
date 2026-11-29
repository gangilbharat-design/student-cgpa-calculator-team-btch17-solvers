# ==============================================================================
# gui.py  -  Tkinter user interface (UI design, all features)
# Who wrote which class:
#   LoginFrame, MainFrame, App, styles ........ Bharat Gangil   (S26CSEU0593)
#   CoursesTab ................................ Shresth Verma   (S26CSEU0571)
#   SolverTab, WhatIfTab ...................... Rohan Gupta     (S26CSEU0590)
#   DashboardTab, ReportTab ................... Bhupen Kumar    (S26CSEU0576)
#   (models.py + tests/ ....................... Kanishk Gaurav Tiwari (S26CSEU0573))
# ==============================================================================
"""Screens: Login -> [Dashboard | Courses | Target Solver | What-If | Report].

Every user mistake is shown in the status bar (no crash, no pop-up spam).
"""
import math
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import auth
import charts
import report
import solver
import storage
from models import (GRADE_SCALE, Course, ValidationError, classify_cgpa,
                    score_to_grade, MAX_SEMESTERS)

# ---- colour palette ----
NAVY, BLUE, BG, WHITE = "#0F172A", "#2563EB", "#F1F5F9", "#FFFFFF"
MUTED, GREEN, RED, AMBER = "#64748B", "#15803D", "#B91C1C", "#B45309"
FONT, FONT_B = ("Segoe UI", 10), ("Segoe UI", 10, "bold")


def setup_styles(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=WHITE)
    style.configure("TLabel", background=BG, foreground=NAVY, font=FONT)
    style.configure("Card.TLabel", background=WHITE, foreground=NAVY, font=FONT)
    style.configure("Muted.TLabel", background=WHITE, foreground=MUTED, font=("Segoe UI", 9))
    style.configure("H1.TLabel", background=WHITE, foreground=NAVY, font=("Segoe UI", 16, "bold"))
    style.configure("H2.TLabel", background=WHITE, foreground=NAVY, font=("Segoe UI", 12, "bold"))
    style.configure("Big.TLabel", background=WHITE, foreground=BLUE, font=("Segoe UI", 26, "bold"))
    style.configure("TButton", font=FONT_B, padding=6)
    style.configure("Accent.TButton", background=BLUE, foreground="white")
    style.map("Accent.TButton", background=[("active", "#1D4ED8")])
    style.configure("Danger.TButton", background="#DC2626", foreground="white")
    style.map("Danger.TButton", background=[("active", "#B91C1C")])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", font=FONT_B, padding=(16, 8))
    style.configure("Treeview", rowheight=26, font=FONT, background=WHITE, fieldbackground=WHITE)
    style.configure("Treeview.Heading", font=FONT_B, background="#E2E8F0")
    style.configure("TEntry", padding=4)


def card(parent, **kw):
    return ttk.Frame(parent, style="Card.TFrame", padding=kw.pop("padding", 14), **kw)


def label(parent, text, style="Card.TLabel", **kw):
    return ttk.Label(parent, text=text, style=style, **kw)


def write_text(widget, lines):
    """Fill a read-only Text widget. `lines` = [(text, tag_or_None), ...]."""
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    for text, tag in lines:
        widget.insert("end", text + "\n", tag or ())
    widget.configure(state="disabled")


def make_text(parent, height=8):
    box = tk.Text(parent, height=height, wrap="word", font=FONT, bg="#F8FAFC",
                  relief="flat", padx=10, pady=8, state="disabled")
    box.tag_configure("good", foreground=GREEN, font=FONT_B)
    box.tag_configure("bad", foreground=RED, font=FONT_B)
    box.tag_configure("warn", foreground=AMBER, font=FONT_B)
    box.tag_configure("head", foreground=BLUE, font=("Segoe UI", 11, "bold"))
    return box


# ==============================================================================
# Login / Register screen   (Feature F1)
# ==============================================================================
class LoginFrame(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.container)
        self.app = app
        box = card(self, padding=30)
        box.place(relx=0.5, rely=0.5, anchor="center")
        label(box, "Student Academic Diagnostic", "H1.TLabel").grid(row=0, column=0, columnspan=2)
        label(box, "Bennett University  |  CGPA Analyzer & Target Solver", "Muted.TLabel").grid(
            row=1, column=0, columnspan=2, pady=(0, 12))
        self.tabs = ttk.Notebook(box)
        self.tabs.grid(row=2, column=0, columnspan=2)
        self.msg = ttk.Label(box, text="", style="Card.TLabel", foreground=RED, wraplength=360)
        self.msg.grid(row=3, column=0, columnspan=2, pady=(10, 0))
        self._build_signin()
        self._build_register()

    def _field(self, parent, row, text, show=None):
        label(parent, text).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 12))
        var = tk.StringVar()
        entry = ttk.Entry(parent, textvariable=var, width=28, show=show or "")
        entry.grid(row=row, column=1, pady=6)
        return var, entry

    def _build_signin(self):
        tab = card(self.tabs)
        self.tabs.add(tab, text="Sign in")
        self.u_var, u_entry = self._field(tab, 0, "Username")
        self.p_var, p_entry = self._field(tab, 1, "Password", "*")
        p_entry.bind("<Return>", lambda _e: self.do_login())
        ttk.Button(tab, text="Sign in", style="Accent.TButton",
                   command=self.do_login).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        u_entry.focus_set()

    def _build_register(self):
        tab = card(self.tabs)
        self.tabs.add(tab, text="Create account")
        self.r_name, _ = self._field(tab, 0, "Full name")
        self.r_user, _ = self._field(tab, 1, "Username")
        self.r_pass, _ = self._field(tab, 2, "Password", "*")
        self.r_conf, _ = self._field(tab, 3, "Confirm password", "*")
        ttk.Button(tab, text="Create account", style="Accent.TButton",
                   command=self.do_register).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))

    def say(self, text, good=False):
        self.msg.configure(text=text, foreground=GREEN if good else RED)

    def do_login(self):
        users = storage.load_users()
        ok, message, record = auth.login(users, self.u_var.get(), self.p_var.get())
        if not ok:
            self.say(message)
            return
        self.p_var.set("")
        self.app.open_session(record)

    def do_register(self):
        users = storage.load_users()
        ok, message = auth.register(users, self.r_user.get(), self.r_pass.get(),
                                    self.r_conf.get(), self.r_name.get())
        if ok:
            storage.save_users(users)
            self.u_var.set(self.r_user.get())
            for var in (self.r_name, self.r_user, self.r_pass, self.r_conf):
                var.set("")
            self.tabs.select(0)
        self.say(message, good=ok)


# ==============================================================================
# Dashboard tab
# ==============================================================================
class DashboardTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        top = ttk.Frame(self)
        top.pack(fill="x")
        self.stats = {}
        for i, (key, title) in enumerate((("cgpa", "CGPA"), ("credits", "Total credits"),
                                          ("courses", "Courses"), ("band", "Performance band"))):
            box = card(top)
            box.grid(row=0, column=i, padx=6, sticky="nsew")
            top.columnconfigure(i, weight=1)
            label(box, title, "Muted.TLabel").pack(anchor="w")
            value = label(box, "-", "Big.TLabel")
            value.pack(anchor="w")
            self.stats[key] = value
        mid = ttk.Frame(self)
        mid.pack(fill="both", expand=True, pady=10)
        mid.columnconfigure((0, 1), weight=1)
        mid.rowconfigure(0, weight=1)
        self.trend = tk.Canvas(mid, width=420, height=250, bg=WHITE, highlightthickness=0)
        self.trend.grid(row=0, column=0, padx=6, sticky="nsew")
        self.dist = tk.Canvas(mid, width=420, height=250, bg=WHITE, highlightthickness=0)
        self.dist.grid(row=0, column=1, padx=6, sticky="nsew")
        for canvas in (self.trend, self.dist):
            canvas.bind("<Configure>", lambda _e: self.refresh())
        box = card(self)
        box.pack(fill="x", padx=6)
        label(box, "What your data says", "H2.TLabel").pack(anchor="w")
        self.notes = make_text(box, height=7)
        self.notes.pack(fill="x", pady=(6, 0))

    def refresh(self):
        student = self.app.student
        if student is None:
            return
        self.stats["cgpa"].configure(text=f"{student.cgpa:.2f}")
        self.stats["credits"].configure(text=str(student.total_credits))
        self.stats["courses"].configure(text=str(len(student.courses)))
        self.stats["band"].configure(
            text=classify_cgpa(student.cgpa) if student.courses else "-",
            font=("Segoe UI", 15, "bold"))
        charts.draw_line_chart(self.trend, report.semester_trend(student), "SGPA by semester")
        counts = report.grade_distribution(student.courses)
        charts.draw_bar_chart(self.dist, list(counts), list(counts.values()),
                              "Grade distribution", y_max=4 * math.ceil((max(counts.values()) + 0.5) / 4),
                              color="#7C3AED", fmt="{:.0f}")
        write_text(self.notes, [(f"{i}. {n}", "bad" if n.startswith("FAILED") else None)
                                for i, n in enumerate(report.build_insights(student), 1)])


# ==============================================================================
# Courses tab (Feature F2): add / edit / delete / search / sort / import / export
# ==============================================================================
class CoursesTab(ttk.Frame):
    COLUMNS = (("sem", "Sem", 45), ("code", "Code", 105), ("name", "Course name", 190),
               ("cr", "Credits", 60), ("ca", "CA /60", 65), ("ese", "ESE /40", 70),
               ("total", "Total", 65), ("grade", "Grade", 55), ("gp", "GP", 50))

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        self.editing = None            # (code, semester) of the row loaded in the form
        self._build_form()
        self._build_table()

    # ---- left: entry form ----
    def _build_form(self):
        form = card(self, padding=16)
        form.pack(side="left", fill="y", padx=(0, 10))
        label(form, "Course details", "H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.vars = {k: tk.StringVar() for k in ("sem", "code", "name", "cr", "ca", "ese")}
        self.vars["sem"].set("1")
        self.vars["cr"].set("4")
        rows = (("Semester (1-8)", "sem", "spin_sem"), ("Course code", "code", None),
                ("Course name", "name", None), ("Credits (1-6)", "cr", "spin_cr"),
                ("CA marks (0-60)", "ca", None), ("ESE marks (0-40)", "ese", None))
        for i, (text, key, kind) in enumerate(rows, start=1):
            label(form, text).grid(row=i, column=0, sticky="w", pady=5, padx=(0, 10))
            if kind == "spin_sem":
                w = ttk.Spinbox(form, from_=1, to=MAX_SEMESTERS, textvariable=self.vars[key], width=24)
            elif kind == "spin_cr":
                w = ttk.Spinbox(form, from_=1, to=6, textvariable=self.vars[key], width=24)
            else:
                w = ttk.Entry(form, textvariable=self.vars[key], width=26)
            w.grid(row=i, column=1, pady=5)
            self.vars[key].trace_add("write", lambda *_: self.update_preview())
        self.preview = ttk.Label(form, text="Total: -", style="H2.TLabel", foreground=BLUE)
        self.preview.grid(row=7, column=0, columnspan=2, pady=10, sticky="w")
        for r, (text, style, cmd) in enumerate((
                ("Add course", "Accent.TButton", self.add),
                ("Update selected", "TButton", self.update_selected),
                ("Delete selected", "Danger.TButton", self.delete_selected),
                ("Clear form", "TButton", self.clear_form)), start=8):
            ttk.Button(form, text=text, style=style, command=cmd).grid(
                row=r, column=0, columnspan=2, sticky="ew", pady=3)

    # ---- right: toolbar + table ----
    def _build_table(self):
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True)
        bar = card(right, padding=8)
        bar.pack(fill="x", pady=(0, 8))
        self.search_var = tk.StringVar()
        self.sem_filter = tk.StringVar(value="All")
        self.sort_var = tk.StringVar(value="Code")
        self.desc_var = tk.BooleanVar(value=False)
        label(bar, "Search").pack(side="left")
        ttk.Entry(bar, textvariable=self.search_var, width=16).pack(side="left", padx=(4, 10))
        label(bar, "Semester").pack(side="left")
        ttk.Combobox(bar, textvariable=self.sem_filter, width=5, state="readonly",
                     values=["All"] + [str(n) for n in range(1, MAX_SEMESTERS + 1)]).pack(side="left", padx=(4, 10))
        label(bar, "Sort by").pack(side="left")
        ttk.Combobox(bar, textvariable=self.sort_var, width=11, state="readonly",
                     values=list(storage.SORT_KEYS)).pack(side="left", padx=(4, 6))
        ttk.Checkbutton(bar, text="Descending", variable=self.desc_var).pack(side="left")
        for var in (self.search_var, self.sem_filter, self.sort_var, self.desc_var):
            var.trace_add("write", lambda *_: self.refresh())

        holder = card(right, padding=4)
        holder.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(holder, columns=[c[0] for c in self.COLUMNS], show="headings")
        for key, title, width in self.COLUMNS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w" if key == "name" else "center")
        scroll = ttk.Scrollbar(holder, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.tag_configure("fail", background="#FEE2E2")
        self.tree.tag_configure("top", background="#DCFCE7")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        tools = ttk.Frame(right)
        tools.pack(fill="x", pady=(8, 0))
        for text, cmd in (("Load sample data", self.load_sample), ("Import CSV", self.import_csv),
                          ("Export CSV", self.export_csv)):
            ttk.Button(tools, text=text, command=cmd).pack(side="left", padx=(0, 6))
        self.count = ttk.Label(tools, text="")
        self.count.pack(side="right")

    # ---- helpers ----
    def read_form(self):
        v = {k: var.get() for k, var in self.vars.items()}
        return Course(v["code"], v["name"], v["cr"], v["ca"], v["ese"], v["sem"])

    def update_preview(self):
        try:
            ca = float(self.vars["ca"].get())
            ese = float(self.vars["ese"].get())
            letter, point = score_to_grade(ca + ese)
            self.preview.configure(text=f"Total {ca + ese:.1f}/100  ->  {letter} ({point:.0f})")
        except (ValueError, ValidationError):
            self.preview.configure(text="Total: -")

    def clear_form(self):
        self.editing = None
        for key in ("code", "name", "ca", "ese"):
            self.vars[key].set("")
        self.tree.selection_remove(self.tree.selection())

    def on_select(self, _event):
        picked = self.tree.selection()
        if not picked:
            return
        code, sem = picked[0].rsplit("|", 1)
        course = self.app.student.find(code, int(sem))
        if course:
            self.editing = (course.code, course.semester)
            for key, value in (("sem", course.semester), ("code", course.code), ("name", course.name),
                               ("cr", course.credits), ("ca", course.ca), ("ese", course.ese)):
                self.vars[key].set(str(value))

    # ---- actions ----
    def add(self):
        try:
            course = self.read_form()
            self.app.student.add_course(course)
        except ValidationError as err:
            return self.app.say(str(err), error=True)
        self.app.save_and_refresh(f"Added {course.code}: {course.grade} ({course.total:.1f}/100).")
        self.clear_form()

    def update_selected(self):
        if self.editing is None:
            return self.app.say("Click a course in the table first, then press Update.", error=True)
        try:
            new = self.read_form()
            self.app.student.replace_course(self.editing[0], self.editing[1], new)
        except ValidationError as err:
            return self.app.say(str(err), error=True)
        self.editing = (new.code, new.semester)
        self.app.save_and_refresh(f"Updated {new.code}.")

    def delete_selected(self):
        if self.editing is None:
            return self.app.say("Click a course in the table first, then press Delete.", error=True)
        code, sem = self.editing
        if not messagebox.askyesno("Delete course", f"Delete {code} from semester {sem}?"):
            return
        try:
            self.app.student.remove_course(code, sem)
        except ValidationError as err:
            return self.app.say(str(err), error=True)
        self.clear_form()
        self.app.save_and_refresh(f"Deleted {code}.")

    def load_sample(self):
        added = storage.load_sample_data(self.app.student)
        self.app.save_and_refresh(f"Loaded {added} sample course(s)." if added else
                                  "Sample courses are already present.", error=not added)

    def import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        added, problems = storage.import_csv(self.app.student, path)
        text = f"Imported {added} course(s)."
        if problems:
            text += f" {len(problems)} problem(s): {problems[0]}"
        self.app.save_and_refresh(text, error=bool(problems))

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if path:
            count = storage.export_csv(self.app.student, path)
            self.app.say(f"Exported {count} course(s) to {path}")

    def refresh(self):
        student = self.app.student
        if student is None:
            return
        sem_text = self.sem_filter.get()
        rows = storage.filter_by_semester(student.courses, 0 if sem_text == "All" else int(sem_text))
        rows = storage.search_courses(rows, self.search_var.get())
        rows = storage.sort_courses(rows, self.sort_var.get(), self.desc_var.get())
        self.tree.delete(*self.tree.get_children())
        for c in rows:
            tag = "fail" if not c.passed else ("top" if c.grade in ("O", "A+") else "")
            self.tree.insert("", "end", iid=f"{c.code}|{c.semester}", tags=(tag,), values=(
                c.semester, c.code, c.name, c.credits, f"{c.ca:.1f}", f"{c.ese:.1f}",
                f"{c.total:.1f}", c.grade, f"{c.grade_point:.0f}"))
        self.count.configure(text=f"{len(rows)} of {len(student.courses)} course(s) shown")


# ==============================================================================
# Target Solver tab (Feature F4)
# ==============================================================================
class SolverTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        left = card(self, padding=16)
        left.pack(side="left", fill="y", padx=(0, 10))
        label(left, "Reverse CGPA target solver", "H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        label(left, "Which CGPA do you want, and what credits are left?", "Muted.TLabel").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.standing = label(left, "")
        self.standing.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.target = tk.StringVar(value="8.5")
        self.credits = tk.StringVar(value="4, 4, 2")
        label(left, "Target CGPA (0-10)").grid(row=3, column=0, sticky="w", pady=5)
        ttk.Entry(left, textvariable=self.target, width=14).grid(row=3, column=1, pady=5)
        label(left, "Upcoming credits\n(one number per course)").grid(row=4, column=0, sticky="w", pady=5)
        ttk.Entry(left, textvariable=self.credits, width=14).grid(row=4, column=1, pady=5)
        ttk.Button(left, text="Solve", style="Accent.TButton", command=self.solve).grid(
            row=5, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.result = make_text(left, height=12)
        self.result.configure(width=46)
        self.result.grid(row=6, column=0, columnspan=2, pady=(12, 0))

        right = card(self, padding=16)
        right.pack(side="left", fill="both", expand=True)
        label(right, "End-sem calculator: marks needed in ESE", "H2.TLabel").pack(anchor="w")
        label(right, "Type your CA marks (out of 60) to see the ESE marks (out of 40) needed per grade.",
              "Muted.TLabel").pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(right, style="Card.TFrame")
        row.pack(anchor="w")
        self.ca = tk.StringVar(value="48")
        ttk.Entry(row, textvariable=self.ca, width=10).pack(side="left")
        ttk.Button(row, text="Calculate", command=self.calc_ese).pack(side="left", padx=8)
        self.table = ttk.Treeview(right, columns=("grade", "gp", "need", "verdict"), show="headings", height=8)
        for key, title, width in (("grade", "Target grade", 100), ("gp", "Grade point", 100),
                                  ("need", "ESE marks needed", 140), ("verdict", "Verdict", 180)):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor="center")
        self.table.tag_configure("no", foreground=RED)
        self.table.tag_configure("yes", foreground=GREEN)
        self.table.pack(fill="x", pady=10)
        self.ese_msg = label(right, "", "Muted.TLabel")
        self.ese_msg.pack(anchor="w")
        self.calc_ese()

    def solve(self):
        student = self.app.student
        if student.total_credits == 0:
            return self.app.say("Add at least one course before using the solver.", error=True)
        try:
            credits = solver.parse_credit_list(self.credits.get())
            result, combo = solver.plan_for_target(student, self.target.get(), credits)
        except ValidationError as err:
            return self.app.say(str(err), error=True)
        tag = {"achievable": "good", "secured": "good", "impossible": "bad"}[result.status]
        lines = [(result.status.upper(), tag), (result.message, None), ("", None),
                 (f"Difficulty: {solver.risk_level(result.required_avg_gp)}", "warn")]
        if combo:
            lines.append(("Cheapest realistic plan:", "head"))
            lines += [(f"   {cr}-credit course  ->  {g}", None) for cr, g in zip(credits, combo)]
        self.app.say(f"Solver finished: {result.status}.")
        write_text(self.result, lines)

    def calc_ese(self):
        self.table.delete(*self.table.get_children())
        try:
            rows = solver.ese_table(self.ca.get())
        except ValidationError as err:
            self.ese_msg.configure(text=str(err), foreground=RED)
            return
        for letter, point, status, marks in rows:
            if status == "impossible":
                need, verdict, tag = "-", "Not reachable", "no"
            elif status == "already":
                need, verdict, tag = "0", "Already secured by CA", "yes"
            else:
                need, verdict, tag = f"{marks:.1f}", f"Score {marks:.1f}+ / 40 in ESE", "yes"
            self.table.insert("", "end", values=(letter, f"{point:.0f}", need, verdict), tags=(tag,))
        self.ese_msg.configure(text="Grade F is below 40/100 in total.", foreground=MUTED)

    def refresh(self):
        s = self.app.student
        if s is not None:
            self.standing.configure(
                text=f"Current: {s.total_points:.0f} points / {s.total_credits} credits = CGPA {s.cgpa:.2f}")


# ==============================================================================
# What-If tab (Feature F4, second half)
# ==============================================================================
class WhatIfTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        self.planned = []                 # [(credits, grade_letter), ...]
        left = card(self, padding=16)
        left.pack(side="left", fill="y", padx=(0, 10))
        label(left, "What-if: plan next courses", "H2.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
        self.cr = tk.StringVar(value="4")
        self.gr = tk.StringVar(value="A")
        ttk.Spinbox(left, from_=1, to=6, width=4, textvariable=self.cr).grid(row=1, column=0, pady=10)
        ttk.Combobox(left, textvariable=self.gr, width=5, state="readonly",
                     values=[g for _, g, _ in GRADE_SCALE]).grid(row=1, column=1, padx=6)
        ttk.Button(left, text="Add to plan", command=self.add_planned).grid(row=1, column=2)
        self.listbox = tk.Listbox(left, height=8, font=FONT, relief="flat", bg="#F8FAFC")
        self.listbox.grid(row=2, column=0, columnspan=3, sticky="ew")
        ttk.Button(left, text="Remove last", command=self.remove_last).grid(row=3, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Button(left, text="Clear plan", command=self.clear_plan).grid(row=3, column=2, sticky="ew", pady=6)
        self.out = make_text(left, height=6)
        self.out.configure(width=40)
        self.out.grid(row=4, column=0, columnspan=3, pady=(8, 0))

        right = card(self, padding=16)
        right.pack(side="left", fill="both", expand=True)
        label(right, "How many semesters to reach a CGPA?", "H2.TLabel").pack(anchor="w")
        grid = ttk.Frame(right, style="Card.TFrame")
        grid.pack(anchor="w", pady=10)
        self.t_cgpa = tk.StringVar(value="8.5")
        self.t_cps = tk.StringVar(value="22")
        self.t_avg = tk.StringVar(value="9")
        for i, (text, var) in enumerate((("Target CGPA", self.t_cgpa), ("Credits per semester", self.t_cps),
                                         ("Your average grade point", self.t_avg))):
            label(grid, text).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))
            ttk.Entry(grid, textvariable=var, width=10).grid(row=i, column=1)
        ttk.Button(right, text="Estimate", style="Accent.TButton", command=self.estimate).pack(anchor="w")
        self.canvas = tk.Canvas(right, width=420, height=230, bg=WHITE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=10)
        self.answer = label(right, "", "H2.TLabel")
        self.answer.pack(anchor="w")

    def add_planned(self):
        try:
            cr = solver.parse_number(self.cr.get(), "Credits", 1, 6, whole=True)
        except ValidationError as err:
            return self.app.say(str(err), error=True)
        if len(self.planned) >= 10:
            return self.app.say("Plan is limited to 10 courses.", error=True)
        self.planned.append((cr, self.gr.get()))
        self.show_plan()

    def remove_last(self):
        if self.planned:
            self.planned.pop()
        self.show_plan()

    def clear_plan(self):
        self.planned.clear()
        self.show_plan()

    def show_plan(self):
        self.listbox.delete(0, "end")
        for cr, grade in self.planned:
            self.listbox.insert("end", f"  {cr} credits  ->  grade {grade}")
        s = self.app.student
        if s is None:
            return
        new = solver.projected_cgpa(s.total_points, s.total_credits, self.planned)
        diff = new - s.cgpa
        tag = "good" if diff >= 0 else "bad"
        write_text(self.out, [(f"Current CGPA:   {s.cgpa:.2f}", None),
                              (f"Projected CGPA: {new:.2f}", "head"),
                              (f"Change: {diff:+.2f}", tag)])

    def estimate(self):
        s = self.app.student
        try:
            target = solver.parse_number(self.t_cgpa.get(), "Target CGPA", 0, 10)
            per_sem = solver.parse_number(self.t_cps.get(), "Credits per semester", 1, 40, whole=True)
            avg = solver.parse_number(self.t_avg.get(), "Average grade point", 0, 10)
        except ValidationError as err:
            return self.app.say(str(err), error=True)
        need = solver.semesters_needed(s.total_points, s.total_credits, per_sem, avg, target)
        if need == 0:
            self.answer.configure(text="You are already at or above that CGPA.", foreground=GREEN)
        elif need is None:
            self.answer.configure(text="Not reachable with that average grade point.", foreground=RED)
        else:
            self.answer.configure(text=f"About {need} semester(s) at average GP {avg:.1f}.", foreground=GREEN)
        # chart of projected CGPA for the next 6 semesters
        points, credits, bars = s.total_points, s.total_credits, []
        for n in range(1, 7):
            points += per_sem * avg
            credits += per_sem
            bars.append((f"+{n}", points / credits))
        charts.draw_bar_chart(self.canvas, [b[0] for b in bars], [b[1] for b in bars],
                              "Projected CGPA after next semesters", y_max=10, fmt="{:.2f}")

    def refresh(self):
        self.show_plan()


# ==============================================================================
# Report tab (Feature F5)
# ==============================================================================
class ReportTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        left = ttk.Frame(self)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.chart1 = tk.Canvas(left, width=460, height=240, bg=WHITE, highlightthickness=0)
        self.chart1.pack(fill="both", expand=True, pady=(0, 8))
        self.chart2 = tk.Canvas(left, width=460, height=240, bg=WHITE, highlightthickness=0)
        self.chart2.pack(fill="both", expand=True)
        for canvas in (self.chart1, self.chart2):
            canvas.bind("<Configure>", lambda _e: self.refresh())
        right = card(self, padding=14)
        right.pack(side="left", fill="both", expand=True)
        label(right, "Printable report", "H2.TLabel").pack(anchor="w")
        self.text = tk.Text(right, font=("Consolas", 9), wrap="none", bg="#F8FAFC", relief="flat",
                            state="disabled", width=70)
        self.text.pack(fill="both", expand=True, pady=8)
        ttk.Button(right, text="Save report as .txt", style="Accent.TButton",
                   command=self.save).pack(anchor="e")

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")],
                                            initialfile=f"report_{self.app.student.username}.txt")
        if path:
            report.export_text_report(self.app.student, path)
            self.app.say(f"Report saved to {path}")

    def refresh(self):
        s = self.app.student
        if s is None:
            return
        charts.draw_ca_ese_chart(self.chart1, s.courses)
        ranking = report.impact_ranking(s)          # sorted: biggest drag first
        charts.draw_bar_chart(self.chart2, [c.code[-7:] for c, _ in ranking],
                              [c.grade_point for c, _ in ranking],
                              "Grade points by course (biggest CGPA drag first)", y_max=10,
                              color="#0F766E", fmt="{:.0f}")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", report.build_text_report(s))
        self.text.configure(state="disabled")


# ==============================================================================
# Main application window
# ==============================================================================
class MainFrame(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.container)
        self.app = app
        header = tk.Frame(self, bg=NAVY, padx=16, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="Academic Diagnostic & Target CGPA Calculator", bg=NAVY, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(side="left")
        ttk.Button(header, text="Log out", command=app.logout).pack(side="right")
        ttk.Button(header, text="Change password", command=self.change_password).pack(side="right", padx=8)
        self.who = tk.Label(header, text="", bg=NAVY, fg="#CBD5E1", font=FONT)
        self.who.pack(side="right", padx=12)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabs = [("Dashboard", DashboardTab(self.notebook, app)),
                     ("Courses", CoursesTab(self.notebook, app)),
                     ("Target Solver", SolverTab(self.notebook, app)),
                     ("What-If", WhatIfTab(self.notebook, app)),
                     ("Report", ReportTab(self.notebook, app))]
        for title, tab in self.tabs:
            self.notebook.add(tab, text=title)
        self.notebook.bind("<<NotebookTabChanged>>", lambda _e: self.refresh_all())

    def refresh_all(self):
        s = self.app.student
        if s is not None:
            self.who.configure(text=f"{s.full_name}  |  CGPA {s.cgpa:.2f}")
        for _, tab in self.tabs:
            tab.refresh()

    def change_password(self):
        win = tk.Toplevel(self)
        win.title("Change password")
        win.resizable(False, False)
        body = card(win, padding=20)
        body.pack()
        vars_ = [tk.StringVar() for _ in range(3)]
        for i, text in enumerate(("Old password", "New password", "Confirm new")):
            label(body, text).grid(row=i, column=0, sticky="w", pady=5, padx=(0, 10))
            ttk.Entry(body, textvariable=vars_[i], show="*", width=24).grid(row=i, column=1)
        note = label(body, "", "Muted.TLabel")
        note.grid(row=4, column=0, columnspan=2)

        def apply():
            users = storage.load_users()
            ok, message = auth.change_password(users, self.app.record["username"],
                                               vars_[0].get(), vars_[1].get(), vars_[2].get())
            if ok:
                storage.save_users(users)
                win.destroy()
                self.app.say(message)
            else:
                note.configure(text=message, foreground=RED)
        ttk.Button(body, text="Save", style="Accent.TButton", command=apply).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Student Academic Diagnostic & Target CGPA Calculator  -  Bennett University")
        self.geometry("1180x760")
        self.minsize(1000, 680)
        self.configure(bg=BG)
        setup_styles(self)
        self.student = None
        self.record = None
        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.status = tk.Label(self, text="Ready.", anchor="w", bg="#E2E8F0", fg=NAVY,
                               font=FONT, padx=12, pady=4)
        self.status.pack(fill="x", side="bottom")
        self.current = None
        self.show(LoginFrame(self))

    def show(self, frame):
        if self.current is not None:
            self.current.destroy()
        self.current = frame
        frame.pack(fill="both", expand=True)

    def say(self, text, error=False):
        self.status.configure(text=("  ! " if error else "  OK  ") + text, fg=RED if error else GREEN)

    def open_session(self, record):
        self.record = record
        self.student = storage.load_student(record["username"], record["full_name"])
        self.show(MainFrame(self))
        self.current.refresh_all()
        self.say(f"Signed in as {record['full_name']}.")

    def logout(self):
        self.student = None
        self.record = None
        self.show(LoginFrame(self))
        self.say("Signed out.")

    def save_and_refresh(self, message, error=False):
        storage.save_student(self.student)
        self.current.refresh_all()
        self.say(message, error=error)
