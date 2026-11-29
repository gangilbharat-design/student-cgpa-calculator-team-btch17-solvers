# ==============================================================================
# report.py  -  Insights, data storytelling and report export (Feature F5, Activity 7)
# Owner: Bhupen Kumar (S26CSEU0576)
# ==============================================================================
"""Turns raw numbers into sentences a student can act on."""
import datetime

from models import GRADE_SCALE, classify_cgpa


def grade_distribution(courses):
    """{'O': 1, 'A+': 2, ...} in scale order (zeros included for the chart)."""
    counts = {grade: 0 for _, grade, _ in GRADE_SCALE}
    for course in courses:
        counts[course.grade] += 1
    return counts


def semester_trend(student):
    """[(semester_number, sgpa), ...] used for the line chart."""
    return [(s.number, round(s.sgpa, 2)) for s in student.all_semesters()]


def cgpa_without(student, course):
    """CGPA if one course were removed (to measure its impact)."""
    credits = student.total_credits - course.credits
    if credits <= 0:
        return 0.0
    return (student.total_points - course.weighted_points) / credits


def impact_ranking(student):
    """Courses ordered by how much they change the CGPA (negative = drags down)."""
    ranking = []
    for course in student.courses:
        ranking.append((course, student.cgpa - cgpa_without(student, course)))
    return sorted(ranking, key=lambda pair: pair[1])


def ca_ese_profile(course):
    """Compare performance in CA and ESE as percentages."""
    ca_pct = course.ca / 60.0 * 100
    ese_pct = course.ese / 40.0 * 100
    return ca_pct, ese_pct, ese_pct - ca_pct


def build_insights(student):
    """Return a list of plain-English findings (Activity 7: data storytelling)."""
    if not student.courses:
        return ["No courses yet. Add your marks to see insights."]
    notes = []
    courses = student.courses
    best = max(courses, key=lambda c: c.grade_point)
    worst = min(courses, key=lambda c: c.grade_point)
    notes.append(f"Overall CGPA is {student.cgpa:.2f} ({classify_cgpa(student.cgpa)}) "
                 f"over {student.total_credits} credits.")
    notes.append(f"Strongest course: {best.code} {best.name} "
                 f"({best.grade}, {best.total:.0f}/100).")
    if worst is not best:
        notes.append(f"Weakest course: {worst.code} {worst.name} "
                     f"({worst.grade}, {worst.total:.0f}/100).")

    failed = [c for c in courses if not c.passed]
    if failed:
        notes.append("FAILED: " + ", ".join(c.code for c in failed) +
                     ". These need a re-exam to earn credits.")

    # biggest drag on CGPA
    ranking = impact_ranking(student)
    drag_course, drag = ranking[0]
    if drag < -0.05:
        notes.append(f"{drag_course.code} lowers your CGPA by {abs(drag):.2f}. "
                     f"Improving it gives the biggest gain.")

    # CA versus ESE habits
    ca_gaps = [ca_ese_profile(c)[2] for c in courses]
    avg_gap = sum(ca_gaps) / len(ca_gaps)
    if avg_gap < -8:
        notes.append(f"Your ESE percentage is on average {abs(avg_gap):.0f} points "
                     f"lower than your CA percentage: revise more before end-sem exams.")
    elif avg_gap > 8:
        notes.append("You score better in ESE than in CA: keep up with assignments "
                     "and quizzes during the semester.")
    else:
        notes.append("CA and ESE performance are balanced.")

    # semester trend
    trend = semester_trend(student)
    if len(trend) >= 2:
        change = trend[-1][1] - trend[-2][1]
        if change > 0.05:
            notes.append(f"SGPA improved by {change:.2f} in the latest semester.")
        elif change < -0.05:
            notes.append(f"SGPA dropped by {abs(change):.2f} in the latest semester.")
        else:
            notes.append("SGPA is steady across the last two semesters.")
    return notes


def build_text_report(student):
    """Complete printable report as one string."""
    line = "=" * 78
    out = [line, "  BENNETT UNIVERSITY - ACADEMIC DIAGNOSTIC REPORT", line,
           f"Student : {student.full_name} ({student.username})",
           f"Date    : {datetime.date.today():%d %B %Y}", ""]
    for sem in student.all_semesters():
        out.append(f"--- Semester {sem.number} ---")
        out.append(f"{'Code':<13}{'Course':<34}{'Cr':>3}{'CA':>6}{'ESE':>6}"
                   f"{'Total':>7}{'Gr':>4}{'GP':>6}")
        for c in sem.courses:
            out.append(f"{c.code:<13}{c.name[:32]:<34}{c.credits:>3}{c.ca:>6.1f}"
                       f"{c.ese:>6.1f}{c.total:>7.1f}{c.grade:>4}{c.grade_point:>6.1f}")
        out.append(f"SGPA = {sem.points:.1f} / {sem.credits} = {sem.sgpa:.2f}")
        out.append("")
    out.append(f"CGPA = {student.total_points:.1f} / {student.total_credits} "
               f"= {student.cgpa:.2f}   [{classify_cgpa(student.cgpa)}]")
    out.append("")
    out.append("Grade distribution: " + "  ".join(
        f"{g}:{n}" for g, n in grade_distribution(student.courses).items() if n))
    out.append("")
    out.append("Insights")
    for i, note in enumerate(build_insights(student), start=1):
        out.append(f" {i}. {note}")
    out.append(line)
    return "\n".join(out)


def export_text_report(student, path):
    """Save the report to a .txt file."""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(build_text_report(student))
