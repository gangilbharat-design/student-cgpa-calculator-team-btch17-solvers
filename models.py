# ==============================================================================
# models.py  -  Grade engine + OOP classes (Activity 6, Feature F3)
# Owner: Kanishk Gaurav Tiwari (S26CSEU0573)
# Course: Computational Thinking and Programming (2026CSAE100), Bennett University
# ==============================================================================
"""Core objects of the project: Course, Semester and Student.

Grade scale (Bennett 10-point scale) is stored as a list of TUPLES because it
never changes (Activity 4: immutable data -> tuple).
"""

# (lower bound of score, letter grade, grade point) - highest first.
# Every score from 0 to 100 matches exactly ONE row (bug fix: the old version
# used ranges such as 80.0-89.9, so a score like 89.95 fell in a gap).
GRADE_SCALE = (
    (90.0, "O", 10.0),
    (80.0, "A+", 9.0),
    (70.0, "A", 8.0),
    (60.0, "B+", 7.0),
    (50.0, "B", 6.0),
    (40.0, "C", 5.0),
    (0.0, "F", 0.0),
)

CA_MAX = 60.0     # Continuous Assessment marks
ESE_MAX = 40.0    # End Semester Examination marks
MAX_CREDITS = 6
MAX_SEMESTERS = 8


class ValidationError(ValueError):
    """Raised when the user types something that is not a valid value."""


def score_to_grade(total_score):
    """Return (letter, grade_point) for a score out of 100.

    Decision structure (Activity 5): walk down the scale until the score is
    at least the lower bound of a row.
    """
    if total_score < 0 or total_score > 100:
        raise ValidationError("Total score must be between 0 and 100.")
    for lower, letter, point in GRADE_SCALE:
        if total_score >= lower:
            return letter, point
    return "F", 0.0          # unreachable, kept as a safe default


def grade_to_point(letter):
    """Return the grade point of a letter grade, e.g. 'A+' -> 9.0."""
    for _, grade, point in GRADE_SCALE:
        if grade == letter:
            return point
    raise ValidationError(f"Unknown grade '{letter}'.")


def min_score_for_grade(letter):
    """Lowest total score (out of 100) that earns the given letter grade."""
    for lower, grade, _ in GRADE_SCALE:
        if grade == letter:
            return lower
    raise ValidationError(f"Unknown grade '{letter}'.")


def parse_number(text, name, low, high, whole=False):
    """Convert text typed by the user into a number inside [low, high].

    Handles: empty text, letters, symbols, out-of-range values.
    Raises ValidationError with a friendly message (never crashes the GUI).
    """
    text = str(text).strip()
    if text == "":
        raise ValidationError(f"{name} cannot be empty.")
    try:
        value = int(text) if whole else float(text)
    except ValueError:
        kind = "a whole number" if whole else "a number"
        raise ValidationError(f"{name} must be {kind}, not '{text}'.")
    if value != value:                       # NaN check ("nan" is accepted by float)
        raise ValidationError(f"{name} must be a real number.")
    if not low <= value <= high:
        raise ValidationError(f"{name} must be between {low} and {high}.")
    return value


class Course:
    """One subject in one semester (Activity 6: a main object of the project)."""

    def __init__(self, code, name, credits, ca, ese, semester=1):
        code = str(code).strip().upper()
        name = str(name).strip()
        if not code:
            raise ValidationError("Course code cannot be empty.")
        if not name:
            raise ValidationError("Course name cannot be empty.")
        self.code = code
        self.name = name
        self.credits = parse_number(credits, "Credits", 1, MAX_CREDITS, whole=True)
        self.ca = parse_number(ca, "CA marks", 0, CA_MAX)
        self.ese = parse_number(ese, "ESE marks", 0, ESE_MAX)
        self.semester = parse_number(semester, "Semester", 1, MAX_SEMESTERS, whole=True)

    # ---- calculated values (properties: always up to date) ----
    @property
    def total(self):
        return round(self.ca + self.ese, 2)

    @property
    def grade(self):
        return score_to_grade(self.total)[0]

    @property
    def grade_point(self):
        return score_to_grade(self.total)[1]

    @property
    def weighted_points(self):
        """credits x grade point - the quantity that SGPA/CGPA add up."""
        return self.credits * self.grade_point

    @property
    def passed(self):
        return self.grade != "F"

    def to_dict(self):
        return {"code": self.code, "name": self.name, "credits": self.credits,
                "ca": self.ca, "ese": self.ese, "semester": self.semester}

    @classmethod
    def from_dict(cls, data):
        return cls(data["code"], data["name"], data["credits"],
                   data["ca"], data["ese"], data.get("semester", 1))

    def __repr__(self):
        return f"Course({self.code}, {self.total}/100, {self.grade})"


class Semester:
    """A group of courses taken in the same semester."""

    def __init__(self, number, courses=None):
        self.number = number
        self.courses = list(courses or [])

    @property
    def credits(self):
        return sum(c.credits for c in self.courses)

    @property
    def points(self):
        return sum(c.weighted_points for c in self.courses)

    @property
    def sgpa(self):
        """SGPA = total (credits x grade point) / total credits."""
        if self.credits == 0:
            return 0.0
        return self.points / self.credits

    @property
    def earned_credits(self):
        """Credits of courses that were passed (F earns no credits)."""
        return sum(c.credits for c in self.courses if c.passed)


class Student:
    """A logged-in user and all of their academic records."""

    def __init__(self, username, full_name="", courses=None):
        self.username = username
        self.full_name = full_name or username
        self.courses = list(courses or [])

    # ---------- course management (used by Feature F2) ----------
    def find(self, code, semester):
        """Linear search for a course; returns None when it does not exist."""
        for course in self.courses:
            if course.code == code.strip().upper() and course.semester == semester:
                return course
        return None

    def add_course(self, course):
        if self.find(course.code, course.semester):
            raise ValidationError(
                f"{course.code} already exists in semester {course.semester}.")
        self.courses.append(course)

    def replace_course(self, old_code, old_semester, new_course):
        old = self.find(old_code, old_semester)
        if old is None:
            raise ValidationError("Course to edit was not found.")
        clash = self.find(new_course.code, new_course.semester)
        if clash is not None and clash is not old:
            raise ValidationError(
                f"{new_course.code} already exists in semester {new_course.semester}.")
        self.courses[self.courses.index(old)] = new_course

    def remove_course(self, code, semester):
        course = self.find(code, semester)
        if course is None:
            raise ValidationError("Course not found.")
        self.courses.remove(course)

    # ---------- derived data ----------
    def semester_numbers(self):
        return sorted({c.semester for c in self.courses})

    def semester(self, number):
        return Semester(number, [c for c in self.courses if c.semester == number])

    def all_semesters(self):
        return [self.semester(n) for n in self.semester_numbers()]

    @property
    def total_credits(self):
        return sum(c.credits for c in self.courses)

    @property
    def total_points(self):
        return sum(c.weighted_points for c in self.courses)

    @property
    def cgpa(self):
        """CGPA = all (credits x grade point) over all credits, every semester."""
        if self.total_credits == 0:
            return 0.0
        return self.total_points / self.total_credits

    def to_dict(self):
        return {"username": self.username, "full_name": self.full_name,
                "courses": [c.to_dict() for c in self.courses]}

    @classmethod
    def from_dict(cls, data):
        courses = []
        for item in data.get("courses", []):
            try:
                courses.append(Course.from_dict(item))
            except (ValidationError, KeyError):
                continue                  # skip damaged rows instead of crashing
        return cls(data["username"], data.get("full_name", ""), courses)


def classify_cgpa(cgpa):
    """Plain-language band for a CGPA value (if-elif-else ladder)."""
    if cgpa >= 9.0:
        return "Outstanding"
    elif cgpa >= 8.0:
        return "Excellent"
    elif cgpa >= 7.0:
        return "Very Good"
    elif cgpa >= 6.0:
        return "Good"
    elif cgpa >= 5.0:
        return "Satisfactory"
    return "Needs improvement"
