# ==============================================================================
# tests/test_app.py  -  Automated test cases (Testing section of the project file)
# Owner: Kanishk Gaurav Tiwari (S26CSEU0573), helped by all members
# Run:  python -m unittest discover -s tests -v
# ==============================================================================
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auth
import report
import solver
import storage
from models import (Course, Student, ValidationError, classify_cgpa,
                    parse_number, score_to_grade)


def sample_student():
    s = Student("tester", "Test User")
    storage.load_sample_data(s)
    return s


class TestGrades(unittest.TestCase):
    def test_boundaries(self):                      # T1
        for score, grade in ((100, "O"), (90, "O"), (89.99, "A+"), (80, "A+"), (79.5, "A"),
                             (70, "A"), (60, "B+"), (50, "B"), (40, "C"), (39.9, "F"), (0, "F")):
            self.assertEqual(score_to_grade(score)[0], grade, score)

    def test_gap_bug_fixed(self):                   # old code returned wrong grade for 89.95
        self.assertEqual(score_to_grade(89.95)[0], "A+")

    def test_out_of_range(self):
        for bad in (-1, 100.1):
            with self.assertRaises(ValidationError):
                score_to_grade(bad)


class TestValidation(unittest.TestCase):
    def test_letters_for_number(self):              # T2
        with self.assertRaises(ValidationError):
            parse_number("abc", "CA", 0, 60)

    def test_empty(self):                           # T3
        with self.assertRaises(ValidationError):
            parse_number("   ", "CA", 0, 60)

    def test_nan_and_range(self):
        for bad in ("nan", "61", "-1"):
            with self.assertRaises(ValidationError):
                parse_number(bad, "CA", 0, 60)

    def test_decimal_credits_rejected(self):
        with self.assertRaises(ValidationError):
            parse_number("3.5", "Credits", 1, 6, whole=True)

    def test_course_rules(self):
        with self.assertRaises(ValidationError):
            Course("", "Name", 4, 30, 20)
        with self.assertRaises(ValidationError):
            Course("X1", "Name", 4, 61, 20)
        with self.assertRaises(ValidationError):
            Course("X1", "Name", 9, 30, 20)


class TestCGPA(unittest.TestCase):
    def test_sgpa_sample(self):                     # T4: hand calculation
        # (4*9 + 4*8 + 4*7 + 2*10 + 4*7) / 18 = 144 / 18 = 8.0
        s = sample_student()
        self.assertAlmostEqual(s.cgpa, 8.0, places=6)
        self.assertEqual(s.total_credits, 18)

    def test_two_semesters(self):
        s = sample_student()
        s.add_course(Course("2026XX1", "Next", 4, 60, 40, semester=2))   # 10 gp
        self.assertAlmostEqual(s.cgpa, (144 + 40) / 22, places=6)
        self.assertEqual(len(s.all_semesters()), 2)

    def test_duplicates(self):
        s = sample_student()
        with self.assertRaises(ValidationError):
            s.add_course(Course("2026CSAE100", "Again", 4, 30, 20, 1))

    def test_edit_and_delete(self):
        s = sample_student()
        s.replace_course("2026CSAE100", 1, Course("2026CSAE100", "CTP", 4, 60, 40, 1))
        self.assertEqual(s.find("2026CSAE100", 1).grade, "O")
        s.remove_course("2026CSAE100", 1)
        self.assertIsNone(s.find("2026CSAE100", 1))
        with self.assertRaises(ValidationError):
            s.remove_course("NOPE", 1)

    def test_empty_student(self):
        self.assertEqual(Student("x").cgpa, 0.0)

    def test_classify(self):
        self.assertEqual(classify_cgpa(9.4), "Outstanding")
        self.assertEqual(classify_cgpa(4.0), "Needs improvement")


class TestSolver(unittest.TestCase):
    def test_achievable(self):                      # T5
        r = solver.solve_target(144, 18, 4, 8.1)
        self.assertEqual(r.status, "achievable")
        self.assertAlmostEqual(r.required_avg_gp, (8.1 * 22 - 144) / 4)
        self.assertEqual(r.min_grade, "A+")

    def test_impossible(self):                      # T6
        r = solver.solve_target(144, 18, 2, 9.9)
        self.assertEqual(r.status, "impossible")
        self.assertAlmostEqual(r.max_possible, (144 + 20) / 20)

    def test_secured(self):
        self.assertEqual(solver.solve_target(144, 18, 2, 5.0).status, "secured")

    def test_exact_ten(self):
        self.assertEqual(solver.solve_target(0, 0, 4, 10).min_grade, "O")

    def test_bad_inputs(self):
        for target, credits in (("abc", 4), (11, 4), (8, 0), (8, "x"), ("", 4)):
            with self.assertRaises(ValidationError):
                solver.solve_target(144, 18, credits, target)

    def test_combination(self):
        self.assertEqual(solver.best_combination(30, [4, 4, 2]), ["C", "C", "C"])
        self.assertIsNone(solver.best_combination(101, [4, 4, 2]))

    def test_ese_calculator(self):
        self.assertEqual(solver.ese_needed_for_grade(48, "A+")[0], "needed")
        self.assertAlmostEqual(solver.ese_needed_for_grade(48, "A+")[1], 32)
        self.assertEqual(solver.ese_needed_for_grade(48, "O")[0], "impossible")
        self.assertEqual(solver.ese_needed_for_grade(55, "B")[0], "already")

    def test_credit_list_parser(self):
        self.assertEqual(solver.parse_credit_list("4, 4;2"), [4, 4, 2])
        with self.assertRaises(ValidationError):
            solver.parse_credit_list(" , ")

    def test_projection_and_semesters(self):
        self.assertAlmostEqual(solver.projected_cgpa(144, 18, [(4, "O")]), 184 / 22)
        self.assertEqual(solver.semesters_needed(144, 18, 22, 9, 8.0), 0)
        self.assertIsNone(solver.semesters_needed(144, 18, 22, 7, 8.5))
        self.assertEqual(solver.semesters_needed(144, 18, 22, 9.5, 9.0), 2)


class TestAuth(unittest.TestCase):
    def setUp(self):
        auth.reset_attempts()
        self.users = {}

    def test_register_and_login(self):              # T7
        ok, _ = auth.register(self.users, "bharat_01", "secret12", "secret12", "Bharat")
        self.assertTrue(ok)
        self.assertNotIn("secret12", str(self.users))        # never stored in plain text
        self.assertTrue(auth.login(self.users, "BHARAT_01", "secret12")[0])

    def test_register_rules(self):
        cases = (("ab", "secret12", "secret12", "N"), ("good_name", "ab1", "ab1", "N"),
                 ("good_name", "allletters", "allletters", "N"), ("good_name", "secret12", "other123", "N"),
                 ("good_name", "secret12", "secret12", " "), ("bad name!", "secret12", "secret12", "N"))
        for user, pw, conf, name in cases:
            self.assertFalse(auth.register({}, user, pw, conf, name)[0], user)

    def test_duplicate_user(self):
        auth.register(self.users, "rohan", "secret12", "secret12", "R")
        self.assertFalse(auth.register(self.users, "ROHAN", "secret12", "secret12", "R")[0])

    def test_lockout(self):                         # T8
        auth.register(self.users, "kanishk", "secret12", "secret12", "K")
        for _ in range(3):
            self.assertFalse(auth.login(self.users, "kanishk", "wrong")[0])
        self.assertFalse(auth.login(self.users, "kanishk", "secret12")[0])

    def test_unknown_and_empty(self):
        self.assertFalse(auth.login(self.users, "ghost", "x")[0])
        self.assertFalse(auth.login(self.users, "", "")[0])

    def test_change_password(self):
        auth.register(self.users, "shresth", "secret12", "secret12", "S")
        self.assertFalse(auth.change_password(self.users, "shresth", "bad", "newpass1", "newpass1")[0])
        auth.reset_attempts()
        self.assertTrue(auth.change_password(self.users, "shresth", "secret12", "newpass1", "newpass1")[0])
        self.assertTrue(auth.login(self.users, "shresth", "newpass1")[0])


class TestStorage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = (storage.DATA_DIR, storage.USERS_FILE)
        storage.DATA_DIR = self.tmp.name
        storage.USERS_FILE = os.path.join(self.tmp.name, "users.json")

    def tearDown(self):
        storage.DATA_DIR, storage.USERS_FILE = self.old
        self.tmp.cleanup()

    def test_save_and_load(self):                   # T9
        s = sample_student()
        storage.save_student(s)
        again = storage.load_student("tester")
        self.assertEqual(len(again.courses), 5)
        self.assertAlmostEqual(again.cgpa, s.cgpa)

    def test_corrupted_file(self):                  # T10
        with open(storage.student_path("tester"), "w") as handle:
            handle.write("{ this is not json")
        self.assertEqual(storage.load_student("tester").courses, [])
        self.assertTrue(any(n.endswith(".bad") for n in os.listdir(self.tmp.name)))

    def test_csv_round_trip(self):
        s = sample_student()
        path = os.path.join(self.tmp.name, "out.csv")
        self.assertEqual(storage.export_csv(s, path), 5)
        fresh = Student("t2")
        added, problems = storage.import_csv(fresh, path)
        self.assertEqual((added, problems), (5, []))

    def test_csv_bad_rows(self):
        path = os.path.join(self.tmp.name, "bad.csv")
        with open(path, "w") as handle:
            handle.write("semester,code,name,credits,ca,ese\n1,A1,Ok,4,30,20\n1,A2,Bad,4,99,20\n1,,NoCode,4,3,2\n")
        added, problems = storage.import_csv(Student("t3"), path)
        self.assertEqual(added, 1)
        self.assertEqual(len(problems), 2)

    def test_csv_wrong_columns_and_missing_file(self):
        path = os.path.join(self.tmp.name, "wrong.csv")
        with open(path, "w") as handle:
            handle.write("a,b\n1,2\n")
        self.assertEqual(storage.import_csv(Student("t"), path)[0], 0)
        self.assertEqual(storage.import_csv(Student("t"), "nope.csv")[0], 0)

    def test_search_sort_filter(self):
        s = sample_student()
        self.assertEqual(len(storage.search_courses(s.courses, "digital")), 1)
        self.assertEqual(len(storage.search_courses(s.courses, "")), 5)
        self.assertEqual(storage.sort_courses(s.courses, "Total", True)[0].code, "2026FSWD100")
        self.assertEqual(len(storage.filter_by_semester(s.courses, 2)), 0)

    def test_dict_faster_than_list(self):
        list_time, dict_time = storage.compare_search_speed(5000)
        self.assertLess(dict_time, list_time)


class TestReport(unittest.TestCase):
    def test_distribution(self):
        counts = report.grade_distribution(sample_student().courses)
        self.assertEqual((counts["O"], counts["A+"], counts["A"], counts["B+"]), (1, 1, 1, 2))

    def test_insights_and_text(self):
        s = sample_student()
        notes = report.build_insights(s)
        self.assertTrue(any("Strongest" in n for n in notes))
        text = report.build_text_report(s)
        self.assertIn("CGPA = 144.0 / 18 = 8.00", text)

    def test_empty_student_insights(self):
        self.assertEqual(len(report.build_insights(Student("x"))), 1)

    def test_failed_course_flagged(self):
        s = sample_student()
        s.add_course(Course("FAIL1", "Hard", 4, 10, 10, 1))
        self.assertTrue(any(n.startswith("FAILED") for n in report.build_insights(s)))


if __name__ == "__main__":
    unittest.main()
