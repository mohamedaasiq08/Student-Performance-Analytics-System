import sqlite3

DATABASE = "students.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_database():
    conn = sqlite3.connect(DATABASE)
    conn.execute("PRAGMA foreign_keys = OFF")

    try:
        conn.execute("BEGIN")

        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

        if "students" not in tables:
            conn.execute("""
                CREATE TABLE students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    roll_no TEXT NOT NULL,
                    department TEXT NOT NULL,
                    UNIQUE(roll_no, department)
                )
            """)

        if "marks" not in tables:
            conn.execute("""
                CREATE TABLE marks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    subject TEXT NOT NULL,
                    marks REAL NOT NULL,
                    max_marks REAL NOT NULL,
                    FOREIGN KEY(student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE
                )
            """)

        else:
            # Check whether old schema has UNIQUE(roll_no) alone.
            indexes = conn.execute(
                "PRAGMA index_list(students)"
            ).fetchall()

            single_roll_unique = False
            composite_unique = False

            for index in indexes:
                if index[2]:
                    columns = [
                        row[2] for row in conn.execute(
                            f"PRAGMA index_info('{index[1]}')"
                        )
                    ]

                    if columns == ["roll_no"]:
                        single_roll_unique = True

                    if columns == ["roll_no", "department"]:
                        composite_unique = True

            if single_roll_unique and not composite_unique:
                conn.execute("""
                    CREATE TABLE students_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        roll_no TEXT NOT NULL,
                        department TEXT NOT NULL,
                        UNIQUE(roll_no, department)
                    )
                """)

                conn.execute("""
                    INSERT INTO students_new
                    (id, name, roll_no, department)
                    SELECT id, name, roll_no, department
                    FROM students
                """)

                conn.execute("""
                    CREATE TABLE marks_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        student_id INTEGER NOT NULL,
                        subject TEXT NOT NULL,
                        marks REAL NOT NULL,
                        max_marks REAL NOT NULL,
                        FOREIGN KEY(student_id)
                        REFERENCES students_new(id)
                        ON DELETE CASCADE
                    )
                """)

                if "marks" in tables:
                    conn.execute("""
                        INSERT INTO marks_new
                        (id, student_id, subject, marks, max_marks)
                        SELECT id, student_id, subject, marks, max_marks
                        FROM marks
                    """)

                    conn.execute("DROP TABLE marks")

                conn.execute("DROP TABLE students")
                conn.execute(
                    "ALTER TABLE students_new RENAME TO students"
                )
                conn.execute(
                    "ALTER TABLE marks_new RENAME TO marks"
                )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.close()


if __name__ == "__main__":
    create_database()
    print("Database initialized successfully!")