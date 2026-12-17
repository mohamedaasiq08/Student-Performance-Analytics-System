from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

import sqlite3

from database import create_database


app = Flask(__name__)
app.secret_key = "student_analytics_secret"

DATABASE = "students.db"


# DATABASE CONNECTION
def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# INITIALIZE DATABASE
create_database()


# GRADE CALCULATION
def calculate_grade(percentage):

    if percentage >= 90:
        return "O"
    elif percentage >= 80:
        return "A+"
    elif percentage >= 70:
        return "A"
    elif percentage >= 60:
        return "B+"
    elif percentage >= 50:
        return "B"

    return "RA"


# ---------------------------------
# HOME DASHBOARD
# ---------------------------------

@app.route("/")
def home():

    conn = get_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    total_marks = conn.execute(
        "SELECT COUNT(*) FROM marks"
    ).fetchone()[0]

    average = conn.execute("""
        SELECT
        CASE
            WHEN SUM(max_marks) > 0
            THEN ROUND(
                SUM(marks) * 100.0 / SUM(max_marks), 2
            )
            ELSE 0
        END
        FROM marks
    """).fetchone()[0]

    highest = conn.execute("""
        SELECT MAX(marks * 100.0 / max_marks)
        FROM marks
        WHERE max_marks > 0
    """).fetchone()[0] or 0

    passed = conn.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT student_id,
            SUM(marks) * 100.0 / SUM(max_marks) AS percentage
            FROM marks
            GROUP BY student_id
            HAVING percentage >= 50
        )
    """).fetchone()[0]

    students_with_marks = conn.execute("""
        SELECT COUNT(DISTINCT student_id)
        FROM marks
    """).fetchone()[0]

    pass_percentage = (
        round(passed * 100 / students_with_marks, 2)
        if students_with_marks else 0
    )

    conn.close()

    return render_template(
        "index.html",
        total_students=total_students,
        total_marks=total_marks,
        average=average,
        highest=round(highest, 2),
        pass_percentage=pass_percentage
    )


# ---------------------------------
# ADD STUDENT
# ---------------------------------

@app.route("/add_student", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        department = request.form.get("department", "").strip()

        if not name or not roll_no or not department:

            flash("Please fill all fields.", "error")

            return redirect(url_for("add_student"))

        conn = get_connection()

        try:

            conn.execute("""
                INSERT INTO students
                (name, roll_no, department)
                VALUES (?, ?, ?)
            """, (name, roll_no, department))

            conn.commit()

            flash("Student added successfully!", "success")

        except sqlite3.IntegrityError:

            flash(
                "This register number already exists in this department.",
                "error"
            )

        finally:

            conn.close()

        return redirect(url_for("add_student"))

    return render_template("add_student.html")


# ---------------------------------
# VIEW STUDENTS
# ---------------------------------

@app.route("/students")
def students():

    conn = get_connection()

    student_list = conn.execute("""
        SELECT *
        FROM students
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=student_list
    )


# ---------------------------------
# REMOVE STUDENT
# ---------------------------------

@app.route(
    "/delete_student/<int:student_id>",
    methods=["POST"]
)
def delete_student(student_id):

    conn = get_connection()

    try:

        student = conn.execute("""
            SELECT *
            FROM students
            WHERE id = ?
        """, (student_id,)).fetchone()

        if student is None:

            flash("Student not found.", "error")

            return redirect(url_for("students"))

        # Delete associated marks first
        conn.execute("""
            DELETE FROM marks
            WHERE student_id = ?
        """, (student_id,))

        # Delete student record
        conn.execute("""
            DELETE FROM students
            WHERE id = ?
        """, (student_id,))

        conn.commit()

        flash(
            f"{student['name']} was removed successfully, "
            "along with their marks.",
            "success"
        )

    except sqlite3.Error:

        conn.rollback()

        flash(
            "Unable to remove student. Please try again.",
            "error"
        )

    finally:

        conn.close()

    return redirect(url_for("students"))


# ---------------------------------
# ADD MARKS
# ---------------------------------

@app.route("/add_marks", methods=["GET", "POST"])
def add_marks():

    conn = get_connection()

    if request.method == "POST":

        student_id = request.form.get("student_id")
        subject = request.form.get("subject", "").strip()

        try:

            marks = float(request.form.get("marks", ""))
            max_marks = float(request.form.get("max_marks", ""))

            if not student_id or not subject:
                raise ValueError

            if (
                max_marks <= 0
                or marks < 0
                or marks > max_marks
            ):
                raise ValueError

            student = conn.execute("""
                SELECT id
                FROM students
                WHERE id = ?
            """, (student_id,)).fetchone()

            if student is None:
                raise ValueError

            conn.execute("""
                INSERT INTO marks
                (student_id, subject, marks, max_marks)
                VALUES (?, ?, ?, ?)
            """, (student_id, subject, marks, max_marks))

            conn.commit()

            flash("Marks added successfully!", "success")

        except (ValueError, TypeError):

            flash("Please enter valid student and marks details.", "error")

        except sqlite3.Error:

            conn.rollback()

            flash("Unable to save marks.", "error")

        finally:

            conn.close()

        return redirect(url_for("add_marks"))

    student_list = conn.execute("""
        SELECT *
        FROM students
        ORDER BY name
    """).fetchall()

    conn.close()

    return render_template(
        "add_marks.html",
        students=student_list
    )


# ---------------------------------
# VIEW MARKS
# ---------------------------------

@app.route("/view_marks")
def view_marks():

    conn = get_connection()

    marks_list = conn.execute("""
        SELECT
            marks.id,
            students.name,
            students.roll_no,
            students.department,
            marks.subject,
            marks.marks,
            marks.max_marks,

            ROUND(
                marks.marks * 100.0 / marks.max_marks,
                2
            ) AS percentage

        FROM marks

        JOIN students
        ON marks.student_id = students.id

        ORDER BY students.name, marks.subject

    """).fetchall()

    conn.close()

    return render_template(
        "view_marks.html",
        marks=marks_list
    )


# ---------------------------------
# ADVANCED ANALYTICS
# ---------------------------------

@app.route("/analytics")
def analytics():

    conn = get_connection()

    # OVERALL STATISTICS

    stats = conn.execute("""
        SELECT
            COUNT(*) AS total_records,

            ROUND(
                CASE
                    WHEN SUM(max_marks) > 0
                    THEN SUM(marks) * 100.0 / SUM(max_marks)
                    ELSE 0
                END, 2
            ) AS average

        FROM marks
    """).fetchone()


    # SUBJECT-WISE PERFORMANCE

    subject_data = conn.execute("""
        SELECT
            subject,

            ROUND(
                AVG(marks * 100.0 / max_marks),
                2
            ) AS average

        FROM marks

        WHERE max_marks > 0

        GROUP BY subject

        ORDER BY subject
    """).fetchall()


    # STUDENT RANKINGS

    ranking_data = conn.execute("""
        SELECT
            students.id,
            students.name,
            students.roll_no,
            students.department,

            ROUND(
                SUM(marks.marks) * 100.0 /
                SUM(marks.max_marks),
                2
            ) AS percentage

        FROM students

        JOIN marks
        ON students.id = marks.student_id

        GROUP BY students.id

        HAVING SUM(marks.max_marks) > 0

        ORDER BY percentage DESC, students.name ASC

    """).fetchall()


    rankings = []

    for position, student in enumerate(
        ranking_data, start=1
    ):

        student_dict = dict(student)

        student_dict["rank"] = position

        student_dict["grade"] = calculate_grade(
            student_dict["percentage"]
        )

        rankings.append(student_dict)


    # GRADE DISTRIBUTION

    grade_data = {}

    for student in ranking_data:

        grade = calculate_grade(student["percentage"])

        grade_data[grade] = grade_data.get(grade, 0) + 1


    # STUDENT LIST FOR COMPARISON

    students_list = conn.execute("""
        SELECT id, name, roll_no, department
        FROM students
        ORDER BY name
    """).fetchall()


    # SELECTED STUDENTS

    selected_ids = request.args.getlist(
        "student_id",
        type=int
    )

    selected_ids = list(dict.fromkeys(selected_ids))[:5]


    # STUDENT COMPARISON

    comparison = []

    if selected_ids:

        placeholders = ",".join(
            "?" for _ in selected_ids
        )

        comparison = conn.execute(f"""
            SELECT
                students.name,
                students.roll_no,

                ROUND(
                    SUM(marks.marks) * 100.0 /
                    SUM(marks.max_marks),
                    2
                ) AS percentage

            FROM students

            JOIN marks
            ON students.id = marks.student_id

            WHERE students.id IN ({placeholders})

            GROUP BY students.id

            HAVING SUM(marks.max_marks) > 0

        """, selected_ids).fetchall()


    conn.close()

    return render_template(
        "analytics.html",
        stats=stats,
        subjects=subject_data,
        rankings=rankings,
        grade_data=grade_data,
        students=students_list,
        comparison=comparison,
        selected_ids=selected_ids
    )


# ---------------------------------
# RUN APPLICATION
# ---------------------------------

if __name__ == "__main__":

    app.run(debug=True)