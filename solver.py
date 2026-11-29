# ==============================================================================
# solver.py  -  Target solver, what-if and planning algorithms (Feature F4, Activity 5)
# Owner: Rohan Gupta (S26CSEU0590)
# ==============================================================================
"""All the 'reverse' mathematics of the project.

Normal flow : marks -> grade -> SGPA.
Reverse flow: wanted SGPA -> grade points needed in future courses -> marks.
"""
import itertools
from dataclasses import dataclass

from models import (GRADE_SCALE, CA_MAX, ESE_MAX, ValidationError,
                    grade_to_point, min_score_for_grade, parse_number)

EPS = 1e-9                     # tolerance for floating-point comparison
MAX_COMBO_COURSES = 6          # 7 grades ** 6 courses = 117,649 combinations


@dataclass
class SolverResult:
    """What the target solver found (a small record type)."""
    status: str            # "achievable", "secured" or "impossible"
    required_avg_gp: float
    max_possible: float
    min_grade: str
    min_score: float
    message: str


def solve_target(current_points, current_credits, upcoming_credits, target):
    """Find the average grade point needed in the upcoming credits.

    Formula:  (current_points + needed * upcoming) / (current + upcoming) = target
              needed = (target * (current + upcoming) - current_points) / upcoming
    """
    target = parse_number(target, "Target", 0, 10)
    upcoming_credits = parse_number(upcoming_credits, "Upcoming credits", 1, 60, whole=True)

    total_credits = current_credits + upcoming_credits
    required_points = target * total_credits
    required_avg = (required_points - current_points) / upcoming_credits
    max_possible = (current_points + 10.0 * upcoming_credits) / total_credits

    # ---- Decision tree (Activity 5) ----
    if required_avg > 10.0 + EPS:                       # impossible branch
        return SolverResult(
            "impossible", required_avg, max_possible, "-", 0.0,
            f"Not possible. You would need an average of {required_avg:.2f} grade "
            f"points (maximum is 10). The best you can reach is {max_possible:.2f}.")
    if required_avg <= EPS:                             # already secured branch
        return SolverResult(
            "secured", max(required_avg, 0.0), max_possible, "F", 0.0,
            f"Target already secured. Even a pass-or-fail result keeps you at or "
            f"above {target:.2f}.")
    # achievable branch: lowest grade whose grade point is enough on average
    letter, lower = "O", 90.0
    for low, grade, point in reversed(GRADE_SCALE):
        if point + EPS >= required_avg:
            letter, lower = grade, low
            break
    return SolverResult(
        "achievable", required_avg, max_possible, letter, lower,
        f"Achievable. Average {required_avg:.2f} grade points needed, i.e. at "
        f"least grade '{letter}' (score of {lower:.0f}+ out of 100) in every "
        f"upcoming course.")


def best_combination(required_points, credits_list):
    """Most realistic grade combination that reaches `required_points`.

    Brute force over every grade combination (itertools.product). Among the
    combinations that meet the requirement we prefer the one where
      1) the highest grade needed is as LOW as possible,
      2) grades are as EVEN as possible (small spread),
      3) the total points are as small as possible.
    Returns a list of letters, or None when the target is impossible.
    """
    if not credits_list or len(credits_list) > MAX_COMBO_COURSES:
        raise ValidationError(
            f"Enter between 1 and {MAX_COMBO_COURSES} upcoming courses.")
    letters = [g for _, g, _ in GRADE_SCALE]
    points = [p for _, _, p in GRADE_SCALE]
    best, best_key = None, None
    for combo in itertools.product(range(len(letters)), repeat=len(credits_list)):
        gps = [points[i] for i in combo]
        total = sum(cr * gp for cr, gp in zip(credits_list, gps))
        if total + EPS < required_points:
            continue
        key = (max(gps), max(gps) - min(gps), total)
        if best_key is None or key < best_key:
            best, best_key = combo, key
    if best is None:
        return None
    return [letters[i] for i in best]


def parse_credit_list(text):
    """'4, 4, 2' -> [4, 4, 2]. Raises ValidationError for bad input."""
    parts = [p for p in text.replace(";", ",").split(",") if p.strip()]
    if not parts:
        raise ValidationError("Enter credits like 4, 4, 2.")
    return [parse_number(p, "Credit", 1, 6, whole=True) for p in parts]


def plan_for_target(student, target, credits_list):
    """Full plan: needed grade points + the cheapest grade combination."""
    credits_list = list(credits_list)
    result = solve_target(student.total_points, student.total_credits,
                          sum(credits_list), target)
    combo = None
    if result.status != "impossible":
        needed = float(target) * (student.total_credits + sum(credits_list))
        needed -= student.total_points
        combo = best_combination(max(needed, 0.0), credits_list)
    return result, combo


def ese_needed_for_grade(ca_marks, letter):
    """ESE marks (out of 40) needed to reach `letter` with the given CA marks.

    Returns (status, marks): status is 'impossible', 'already' or 'needed'.
    """
    ca_marks = parse_number(ca_marks, "CA marks", 0, CA_MAX)
    need = min_score_for_grade(letter) - ca_marks
    if need > ESE_MAX + EPS:
        return "impossible", need
    if need <= 0:
        return "already", 0.0
    return "needed", need


def ese_table(ca_marks):
    """For one CA score, list the ESE marks needed for every letter grade."""
    rows = []
    for _, letter, point in GRADE_SCALE:
        status, marks = ese_needed_for_grade(ca_marks, letter)
        rows.append((letter, point, status, marks))
    return rows


def projected_cgpa(current_points, current_credits, planned):
    """What-if: CGPA after planned = [(credits, letter), ...] are added."""
    points, credits = current_points, current_credits
    for cr, letter in planned:
        points += cr * grade_to_point(letter)
        credits += cr
    return points / credits if credits else 0.0


def semesters_needed(current_points, current_credits, credits_per_sem,
                     avg_gp, target, limit=12):
    """How many more semesters at `avg_gp` are needed to lift CGPA to `target`?

    Returns a number, 0 if already there, or None if it can never be reached
    (average grade point below the target).
    """
    if current_credits and current_points / current_credits >= target - EPS:
        return 0
    if avg_gp <= target + EPS and avg_gp < 10:
        return None
    points, credits = current_points, current_credits
    for n in range(1, limit + 1):
        points += credits_per_sem * avg_gp
        credits += credits_per_sem
        if points / credits >= target - EPS:
            return n
    return None


def risk_level(required_avg_gp):
    """Turn a required average into an easy label."""
    if required_avg_gp > 10:
        return "Impossible"
    elif required_avg_gp >= 9:
        return "Very hard"
    elif required_avg_gp >= 8:
        return "Hard"
    elif required_avg_gp >= 6:
        return "Moderate"
    return "Easy"
