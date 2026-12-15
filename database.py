import sqlite3

DATABASE = "students.db"


def create_database():

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # Temporarily disable foreign key checks for migration
    cursor.execute("PRAGMA foreign_keys = OFF")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_no TEXT NOT NULL,
            department TEXT NOT NULL,
            UNIQUE(roll_no, department)
        )
    """)

    # Check whether the existing students table needs migration
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = 'students'
    """)

    if cursor.fetchone():

        cursor.execute("PRAGMA table_info(students)")
        columns = cursor.fetchall()

        # Find whether roll_no has an individual UNIQUE constraint
        cursor.execute("PRAGMA index_list(students)")
        indexes = cursor.fetchall()

        individual_unique = False

        for index in indexes:
            if index[2] == 1:
                index_name = index[1]

                cursor.execute(
                    f'PRAGMA index_info("{index_name}")'
                )

                index_columns = [
                    row[2] for row in cursor.fetchall()
                ]

                if index_columns == ["roll_no"]:
                    individual_unique = True

        if individual_unique:

            print("Updating existing students database...")

            cursor.execute("""
                CREATE TABLE students_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    roll_no TEXT NOT NULL,
                    department TEXT NOT NULL,
                    UNIQUE(roll_no, department)
                )
            """)

            cursor.execute("""
                INSERT INTO students_new
                (id, name, roll_no, department)
                SELECT id, name, roll_no, department
                FROM students
            """)

            cursor.execute("DROP TABLE students")

            cursor.execute("""
                ALTER TABLE students_new RENAME TO students
            """)

            print("Student database updated successfully!")

    # Create marks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            marks REAL NOT NULL,
            max_marks REAL NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    conn.commit()

    cursor.execute("PRAGMA foreign_keys = ON")

    conn.close()

    print("Database ready!")


if __name__ == "__main__":
    create_database()