# Student Academic Diagnostic & Target CGPA Calculator
Course 2026CSAE100 - Computational Thinking and Programming, Bennett University (Batch 17 / S9)

A Tkinter desktop app: login, multi-semester course records (60:40 CA:ESE scheme),
SGPA/CGPA, diagnostic insights, reverse target solver, what-if planner, charts, report export.

## Run
    python main.py                       # Python 3.8+, no extra packages (Linux: sudo apt install python3-tk)
    python -m unittest discover -s tests -v   # 40 tests

## Files and owners
| File | Feature | Owner |
|---|---|---|
| auth.py | F1 Login / register | Bharat Gangil |
| storage.py | F2 Files, CSV, search, sort | Shresth Verma |
| models.py | F3 Grade engine, classes | Kanishk Gaurav Tiwari |
| solver.py | F4 Target solver, what-if | Rohan Gupta |
| report.py, charts.py | F5 Insights, charts, report | Bhupen Kumar |
| gui.py | UI (see header for class owners) | all |
| tests/test_app.py | Testing | Kanishk Gaurav Tiwari |

Grade scale: O 90+, A+ 80, A 70, B+ 60, B 50, C 40, F below 40.
User data is saved in the `data/` folder (ignored by git).
