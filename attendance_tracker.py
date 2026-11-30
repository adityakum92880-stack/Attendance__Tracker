"""
Smart Attendance Tracker and Shortage Alert System
Course : Computational Thinking and Programming (2026CSAE100)

What this program does:
  - stores subjects and daily attendance in CSV files
  - calculates attendance percentage for every subject
  - finds subjects with attendance shortage (rule-based alert)
  - tells how many classes to attend (or how many can be skipped)
  - shows a simple text bar chart and an overall summary
  - saves a report in a text file
"""

import csv
import os
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent

# ---------------------------------------------------------------
# Constants (settings of the program)
# ---------------------------------------------------------------
SUBJECTS_FILE = BASE / "subjects.csv"
ATTENDANCE_FILE = BASE / "attendance.csv"
REPORT_FILE = BASE / "attendance_report.txt"

DEFAULT_REQUIRED = 75      # minimum attendance percentage
WARNING_MARGIN = 5         # up to 5% above the minimum is the warning zone
VALID_STATUS = {"P", "A"}  # P = Present, A = Absent (a set)


# ---------------------------------------------------------------
# Part 1: File handling
# ---------------------------------------------------------------
def load_subjects():
    """Read subjects.csv and return a dictionary {code: name}."""
    subjects = {}
    if not os.path.exists(SUBJECTS_FILE):
        return subjects
    try:
        with open(SUBJECTS_FILE, newline="") as file:
            reader = csv.reader(file)
            next(reader, None)              # skip the header line
            for row in reader:
                if len(row) == 2:
                    code, name = row[0].strip().upper(), " ".join(row[1].split())
                    if code and name:
                        subjects[code] = name
    except OSError:
        print("Problem: could not read", SUBJECTS_FILE)
    return subjects


def save_subjects(subjects):
    """Write the subjects dictionary to subjects.csv."""
    try:
        with open(SUBJECTS_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["code", "name"])
            for code, name in subjects.items():
                writer.writerow([code, name])
    except OSError:
        print("Problem: could not save", SUBJECTS_FILE)


def load_attendance():
    """Read attendance.csv and return a list of tuples (date, code, status)."""
    records = []
    seen = set()
    if not os.path.exists(ATTENDANCE_FILE):
        return records
    try:
        with open(ATTENDANCE_FILE, newline="") as file:
            reader = csv.reader(file)
            next(reader, None)
            for row in reader:
                if len(row) != 3:
                    continue
                date, code, status = parse_date(row[0]), row[1].strip().upper(), row[2].strip().upper()
                if date is None or not code or status not in VALID_STATUS or (date, code) in seen:
                    continue
                seen.add((date, code))
                records.append((date, code, status))
    except OSError:
        print("Problem: could not read", ATTENDANCE_FILE)
    return records


def save_attendance(records):
    """Write the list of attendance records to attendance.csv."""
    try:
        with open(ATTENDANCE_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["date", "code", "status"])
            for record in records:
                writer.writerow(record)
    except OSError:
        print("Problem: could not save", ATTENDANCE_FILE)


# ---------------------------------------------------------------
# Part 2: Input checking
# ---------------------------------------------------------------
def parse_date(text):
    """Return the date as DD-MM-YYYY if it is a real date, otherwise None."""
    try:
        date_object = datetime.strptime(text.strip(), "%d-%m-%Y")
        return date_object.strftime("%d-%m-%Y")
    except ValueError:
        return None


def ask_int(message, low, high):
    """Keep asking until the user types a whole number between low and high."""
    while True:
        try:
            number = int(input(message))
            if low <= number <= high:
                return number
            print("Please enter a number from", low, "to", high)
        except ValueError:
            print("Invalid input. Please type a whole number.")


# ---------------------------------------------------------------
# Part 3: Adding subjects and marking attendance
# ---------------------------------------------------------------
def add_subject(subjects, code, name):
    """Add a new subject. Returns (True/False, message)."""
    code = code.strip().upper()
    name = " ".join(name.strip().split())
    if code == "" or name == "":
        return False, "Subject code and name cannot be empty."
    if "," in code or "," in name:
        return False, "Please do not use commas in the code or name."
    if code in subjects:
        return False, "Subject code " + code + " already exists."
    subjects[code] = name
    return True, "Subject " + code + " added."


def mark_attendance(subjects, records, date_text, code, status):
    """Add one attendance record. Returns (True/False, message)."""
    code = code.strip().upper()
    status = status.strip().upper()
    date_text = parse_date(date_text)

    if date_text is None:
        return False, "Invalid date. Use DD-MM-YYYY (for example 05-08-2026)."
    if code not in subjects:
        return False, "Subject code " + code + " not found."
    if status not in VALID_STATUS:
        return False, "Status must be P (present) or A (absent)."

    # conflict detection: same subject cannot be marked twice on one date
    for old_date, old_code, old_status in records:
        if old_date == date_text and old_code == code:
            return False, code + " is already marked on " + date_text + "."

    records.append((date_text, code, status))
    return True, "Marked " + code + " as " + status + " on " + date_text + "."


# ---------------------------------------------------------------
# Part 4: Calculations (the computational part)
# ---------------------------------------------------------------
def calculate_percentage(attended, held):
    """Attendance percentage. Returns 0.0 if no class is held yet."""
    if held == 0:
        return 0.0
    return round(attended * 100 / held, 2)


def classes_needed(attended, held, required):
    """
    Minimum number of classes to attend continuously to reach 'required' %.
    Solves (attended + x) / (held + x) >= required / 100 for x
    using whole numbers only, so there is no rounding error.
    """
    top = required * held - 100 * attended
    bottom = 100 - required
    if top <= 0:
        return 0
    return (top + bottom - 1) // bottom      # rounds up


def classes_can_skip(attended, held, required):
    """
    Maximum number of classes that can be missed and still stay at or
    above 'required' %. Solves attended / (held + y) >= required / 100.
    """
    extra = (100 * attended - required * held) // required
    if extra < 0:
        return 0
    return extra


def get_status(attended, held, required):
    """Give the status of a subject: SAFE, WARNING, SHORTAGE or NO DATA."""
    if held == 0:
        return "NO DATA"
    if attended * 100 < required * held:
        return "SHORTAGE"
    if attended * 100 < min(100, required + WARNING_MARGIN) * held:
        return "WARNING"
    return "SAFE"


def make_advice(attended, held, required, status):
    """Return a short rule-based advice sentence."""
    if status == "NO DATA":
        return "No classes recorded yet."
    if status == "SHORTAGE":
        needed = classes_needed(attended, held, required)
        return "Attend the next " + str(needed) + " classes without a break to reach " + str(required) + "%."
    skip = classes_can_skip(attended, held, required)
    if skip == 0:
        return "You are at the limit. Do not miss the next class."
    return "You can miss up to " + str(skip) + " more class(es) and stay at " + str(required) + "% or above."


# EL6: Object modeling. NamedEntity is the base class; Subject inherits it.
class NamedEntity:
    def __init__(self, code, name):
        self.code = code
        self.name = name

    def label(self):
        return f"{self.code} - {self.name}"


class Subject(NamedEntity):
    def __init__(self, code, name):
        super().__init__(code, name)
        self.__held = 0
        self.__attended = 0

    @property
    def held(self):
        return self.__held

    @property
    def attended(self):
        return self.__attended

    def record(self, status):
        if status == "P":
            self.__held += 1
            self.__attended += 1
        elif status == "A":
            self.__held += 1
        elif status == "S":
            pass  # EL5: no class; no state change
        else:
            raise ValueError("Invalid attendance status")

    def percentage(self):
        return calculate_percentage(self.attended, self.held)


def count_attendance(subjects, records):
    """Count classes held and attended for every subject. {code: [held, attended]}"""
    # EL7: dictionary lookup and one pass through the records.
    objects = {code: Subject(code, name) for code, name in subjects.items()}
    for date_text, code, status in records:
        if code not in objects or status not in VALID_STATUS:
            continue
        objects[code].record(status)
    return {code: [obj.held, obj.attended] for code, obj in objects.items()}


def analyse(subjects, records, required):
    """Build a list of dictionaries, one for every subject."""
    counts = count_attendance(subjects, records)
    rows = []
    for code, name in subjects.items():
        held = counts[code][0]
        attended = counts[code][1]
        status = get_status(attended, held, required)
        row = {
            "code": code,
            "name": name,
            "held": held,
            "attended": attended,
            "percent": calculate_percentage(attended, held),
            "status": status,
            "advice": make_advice(attended, held, required, status),
        }
        rows.append(row)
    return rows


def get_percent(row):
    """Helper used for sorting and for finding best / worst subject."""
    return row["attended"] / row["held"] if row["held"] else -1


def make_bar(percent):
    """Text bar of 20 characters. Each '#' is 5 percent."""
    filled = int(percent // 5)
    return "#" * filled + "-" * (20 - filled)


def what_if(attended, held, will_attend, will_miss):
    """Predict the percentage after some more classes."""
    new_attended = attended + will_attend
    new_held = held + will_attend + will_miss
    return calculate_percentage(new_attended, new_held)


# ---------------------------------------------------------------
# Part 5: Displaying results and report
# ---------------------------------------------------------------
def print_summary(rows):
    print()
    print("Code   Subject                                  Held  Attended  Percent  Status")
    print("-" * 82)
    for row in rows:
        print(f"{row['code']:<6} {row['name'][:38]:<40} {row['held']:>4}  {row['attended']:>8}  "
              f"{row['percent']:>6.2f}%  {row['status']}")


def print_alerts(rows, required):
    ranked = sorted(rows, key=get_percent)      # lowest attendance first
    found = False
    print()
    print("Alerts (minimum required = " + str(required) + "%)")
    print("-" * 72)
    for rank, row in enumerate(ranked, start=1):
        if row["status"] == "SHORTAGE" or row["status"] == "WARNING":
            found = True
            print(f"{rank}. [{row['status']}] {row['name']} - {row['percent']}%")
            print("    " + row["advice"])
    if not found:
        print("No recorded subject has a shortage or warning; unrecorded subjects remain unknown.")


def print_chart(rows):
    print()
    print("Attendance chart (each # = 5%)")
    print("-" * 72)
    for row in rows:
        print(f"{row['code']:<6} |{make_bar(row['percent'])}| {row['percent']:.2f}%")


def overall_summary(rows):
    """Return total held, total attended, overall percent, best row, worst row."""
    total_held = 0
    total_attended = 0
    rows_with_data = []
    for row in rows:
        total_held += row["held"]
        total_attended += row["attended"]
        if row["held"] > 0:
            rows_with_data.append(row)
    overall = calculate_percentage(total_attended, total_held)
    if len(rows_with_data) == 0:
        return total_held, total_attended, overall, None, None
    best = max(rows_with_data, key=get_percent)
    worst = min(rows_with_data, key=get_percent)
    return total_held, total_attended, overall, best, worst


def print_overall(rows):
    held, attended, overall, best, worst = overall_summary(rows)
    print()
    print("Overall summary")
    print("-" * 72)
    print("Total classes held     :", held)
    print("Total classes attended :", attended)
    print("Overall attendance     :", str(overall) + "%")
    if best is not None:
        print("Best subject           :", best["name"], "(" + str(best["percent"]) + "%)")
        print("Weakest subject        :", worst["name"], "(" + str(worst["percent"]) + "%)")
    else:
        print("No attendance recorded yet.")


def generate_report(rows, required):
    """Write the full report to a text file. Returns True if saved."""
    held, attended, overall, best, worst = overall_summary(rows)
    try:
        with open(REPORT_FILE, "w") as file:
            file.write("ATTENDANCE REPORT\n")
            file.write("Generated on: " + datetime.now().strftime("%d-%m-%Y %H:%M") + "\n")
            file.write("Minimum required attendance: " + str(required) + "%\n")
            file.write("=" * 60 + "\n")
            for row in rows:
                file.write(row["code"] + " - " + row["name"] + "\n")
                file.write("  Held: " + str(row["held"]) + ", Attended: " + str(row["attended"])
                           + ", Percentage: " + str(row["percent"]) + "%\n")
                file.write("  Status: " + row["status"] + "\n")
                file.write("  Advice: " + row["advice"] + "\n\n")
            file.write("=" * 60 + "\n")
            file.write("Overall attendance: " + str(overall) + "% (" + str(attended) + "/" + str(held) + ")\n")
            if best is not None:
                file.write("Best subject   : " + best["name"] + "\n")
                file.write("Weakest subject: " + worst["name"] + "\n")
        return True
    except OSError:
        return False


# ---------------------------------------------------------------
# Part 6: Menu functions
# ---------------------------------------------------------------
def menu_add_subject(subjects):
    code = input("Enter subject code (example CTP): ")
    name = input("Enter subject name: ")
    ok, message = add_subject(subjects, code, name)
    print(message)
    if ok:
        save_subjects(subjects)


def menu_mark_day(subjects, records):
    """Mark attendance for all subjects of one day."""
    if len(subjects) == 0:
        print("Add at least one subject first.")
        return
    date_text = input("Enter date (DD-MM-YYYY): ")
    if parse_date(date_text) is None:
        print("Invalid date. Use DD-MM-YYYY (for example 05-08-2026).")
        return
    print("For each subject type P (present), A (absent) or S (no class / skip).")
    for code, name in subjects.items():
        while True:
            answer = input("  " + code + " - " + name + " [P/A/S]: ").strip().upper()
            if answer == "S":
                break
            ok, message = mark_attendance(subjects, records, date_text, code, answer)
            print("  " + message)
            if ok or "already marked" in message:
                break
    save_attendance(records)


def menu_required(required):
    new_value = ask_int("Enter new minimum attendance % (1 to 99): ", 1, 99)
    print("Minimum attendance is now " + str(new_value) + "%.")
    return new_value


def menu_what_if(subjects, records, required):
    code = input("Enter subject code: ").strip().upper()
    if code not in subjects:
        print("Subject code " + code + " not found.")
        return
    counts = count_attendance(subjects, records)
    held = counts[code][0]
    attended = counts[code][1]
    print("Current: " + str(attended) + "/" + str(held) + " = " + str(calculate_percentage(attended, held)) + "%")
    will_attend = ask_int("How many more classes will you attend? ", 0, 500)
    will_miss = ask_int("How many more classes will you miss?   ", 0, 500)
    result = what_if(attended, held, will_attend, will_miss)
    print("Predicted attendance: " + str(result) + "%")
    if will_attend + will_miss > 0 and (attended + will_attend) * 100 < required * (held + will_attend + will_miss):
        print("Warning: this will be below the required " + str(required) + "%.")


# EL4: string slicing, methods and search; EL6: membership/enumerate.
def search_subjects(subjects):
    query = input("Search code or subject name: ").strip().lower()
    if not query:
        print("Enter a non-empty search term.")
        return
    matches = [(code, name) for code, name in subjects.items()
               if query in code.lower() or query in name.lower()]
    for number, (code, name) in enumerate(matches, 1):
        print(f"{number}. {code} - {name[:38]}")
    if not matches:
        print("No matches.")


# EL7: integrated collection processing and data interpretation.
def print_insights(rows, required):
    print_summary(rows)
    print_chart(rows)
    print_overall(rows)
    groups = {status: set() for status in ("SAFE", "WARNING", "SHORTAGE", "NO DATA")}
    for row in rows:
        groups[row["status"]].add(row["code"])
    print("Status distribution:")
    for status, codes in groups.items():
        print(f"{status}: {len(codes)} | {', '.join(sorted(codes)) or '-'}")
    risk = groups["SHORTAGE"] | groups["WARNING"]
    print("Subjects needing attention:", ", ".join(sorted(risk)) or "None")
    # EL6: zip pairs labels and values from the same ordered rows.
    valid = [row for row in rows if row["held"]]
    codes = [row["code"] for row in valid]
    gaps = [round(row["percent"] - required, 2) for row in valid]
    for code, gap in zip(codes, gaps):
        print(f"{code}: {gap:+.2f} percentage points from target")
    print_alerts(rows, required)


def show_menu():
    print()
    print("========= SMART ATTENDANCE TRACKER =========")
    print("1. Add a subject")
    print("2. Mark attendance for a day")
    print("3. View subject-wise summary")
    print("4. Shortage alerts and advice")
    print("5. Attendance chart")
    print("6. Overall summary")
    print("7. Generate report file")
    print("8. Change minimum attendance %")
    print("9. What-if planner")
    print("10. Search subjects")
    print("11. Data interpretation dashboard")
    print("0. Exit")


def main():
    subjects = load_subjects()
    records = load_attendance()
    required = DEFAULT_REQUIRED

    while True:
        show_menu()
        choice = ask_int("Enter your choice: ", 0, 11)

        if choice == 0:
            print("Thank you. Goodbye!")
            break
        elif choice == 1:
            menu_add_subject(subjects)
        elif choice == 2:
            menu_mark_day(subjects, records)
        elif choice in (3, 4, 5, 6, 7, 9, 10, 11) and len(subjects) == 0:
            print("No subjects found. Please add a subject first (option 1).")
        elif choice == 3:
            print_summary(analyse(subjects, records, required))
        elif choice == 4:
            print_alerts(analyse(subjects, records, required), required)
        elif choice == 5:
            print_chart(analyse(subjects, records, required))
        elif choice == 6:
            print_overall(analyse(subjects, records, required))
        elif choice == 7:
            if generate_report(analyse(subjects, records, required), required):
                print("Report saved in " + str(REPORT_FILE))
            else:
                print("Could not save the report.")
        elif choice == 8:
            required = menu_required(required)
        elif choice == 9:
            menu_what_if(subjects, records, required)
        elif choice == 10:
            search_subjects(subjects)
        elif choice == 11:
            print_insights(analyse(subjects, records, required), required)


if __name__ == "__main__":
    main()
