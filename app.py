from flask import Flask, render_template, request, redirect, flash
import sqlite3

from database import create_database

app = Flask(__name__)
app.secret_key = "student_analytics_secret"


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect("students.db")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# ADD STUDENT
@app.route("/add_student", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        department = request.form.get("department", "").strip()

        if not name or not roll_no or not department:
            flash("Please fill in all student details!")
            return redirect("/add_student")

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO students
                (name, roll_no, department)
                VALUES (?, ?, ?)
            """, (name, roll_no, department))

            conn.commit()
            flash("Student added successfully!")

        except sqlite3.IntegrityError:
            flash(
                "This register number already exists "
                "in this department!"
            )

        finally:
            conn.close()

        return redirect("/students")

    return render_template("add_student.html")


# VIEW STUDENTS
@app.route("/students")
def students():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, roll_no, department
        FROM students
        ORDER BY department, roll_no
    """)

    data = cursor.fetchall()
    conn.close()

    return render_template("students.html", students=data)


# ADD MARKS
@app.route("/add_marks", methods=["GET", "POST"])
def add_marks():

    conn = get_db()

    if request.method == "POST":

        try:
            student_id = int(request.form.get("student_id", ""))
            subject = request.form.get("subject", "").strip()
            marks = float(request.form.get("marks", ""))
            max_marks = float(request.form.get("max_marks", ""))

            if (
                not subject
                or max_marks <= 0
                or marks < 0
                or marks > max_marks
            ):
                flash("Please enter valid marks!")
                return redirect("/add_marks")

            # CHECK WHETHER STUDENT EXISTS
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM students WHERE id = ?",
                (student_id,)
            )

            if cursor.fetchone() is None:
                flash("Selected student does not exist!")
                return redirect("/add_marks")

            # INSERT MARKS
            conn.execute("""
                INSERT INTO marks
                (student_id, subject, marks, max_marks)
                VALUES (?, ?, ?, ?)
            """, (student_id, subject, marks, max_marks))

            conn.commit()

            flash("Marks added successfully!")

        except (ValueError, sqlite3.IntegrityError):
            flash("Invalid student or marks details!")

        finally:
            conn.close()

        return redirect("/students")

    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, roll_no, department
        FROM students
        ORDER BY department, roll_no
    """)

    student_data = cursor.fetchall()

    conn.close()

    return render_template(
        "add_marks.html",
        students=student_data
    )


# VIEW ALL STUDENT MARKS
@app.route("/view_marks")
def view_marks():

    conn = get_db()
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            students.name,
            students.roll_no,
            students.department,
            marks.subject,
            marks.marks,
            marks.max_marks
        FROM marks
        INNER JOIN students
        ON marks.student_id = students.id
        ORDER BY
            students.department,
            students.roll_no,
            marks.subject
    """)

    all_marks = cursor.fetchall()

    conn.close()

    return render_template(
        "view_marks.html",
        all_marks=all_marks
    )


# RUN APPLICATION
if __name__ == "__main__":

    create_database()

    app.run(debug=True)