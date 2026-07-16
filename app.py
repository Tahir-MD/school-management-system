"""
AL HABIB Public School Thul - School Management System
Main Streamlit application.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date

from database import init_db, get_connection, hash_password, run_query
import auth

st.set_page_config(
    page_title="AL HABIB Public School Thul",
    page_icon="🎓",
    layout="wide"
)

init_db()

# ---------------------------------------------------------------------------
# Shared styling
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        color: #0B3D91;
        margin-bottom: 0;
    }
    .sub-header {
        color: #555;
        margin-top: 0;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Login screen
# ---------------------------------------------------------------------------
def show_login():
    st.markdown('<p class="main-header">AL HABIB Public School Thul</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">School Management System</p>', unsafe_allow_html=True)
    st.divider()

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Log In", width='stretch', type="primary"):
            success, message = auth.login(username, password)
            if success:
                st.rerun()
            else:
                st.error(message)

    with col2:
        st.info(
            "Default administrator account\n\n"
            "Username: admin\n\n"
            "Password: admin123\n\n"
            "Please change this password after your first login."
        )


# ---------------------------------------------------------------------------
# Admin pages
# ---------------------------------------------------------------------------
def admin_dashboard():
    st.subheader("Dashboard Overview")
    conn = get_connection()
    students_count = conn.execute("SELECT COUNT(*) c FROM students").fetchone()["c"]
    teachers_count = conn.execute("SELECT COUNT(*) c FROM teachers").fetchone()["c"]
    classes_count = conn.execute("SELECT COUNT(*) c FROM classes").fetchone()["c"]
    unpaid_fees = conn.execute("SELECT COUNT(*) c FROM fees WHERE status = 'Unpaid'").fetchone()["c"]
    conn.close()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Students", students_count)
    col2.metric("Total Teachers", teachers_count)
    col3.metric("Total Classes", classes_count)
    col4.metric("Unpaid Fee Records", unpaid_fees)


def admin_manage_teachers():
    st.subheader("Manage Teachers")

    with st.expander("Add a New Teacher"):
        with st.form("add_teacher_form", clear_on_submit=True):
            name = st.text_input("Full Name")
            subject = st.text_input("Subject Taught")
            contact = st.text_input("Contact Number")
            joining_date = st.date_input("Joining Date", value=date.today())
            username = st.text_input("Login Username for this Teacher")
            password = st.text_input("Login Password for this Teacher", type="password")
            submitted = st.form_submit_button("Add Teacher")

            if submitted:
                if not name or not username or not password:
                    st.error("Full name, username, and password are required.")
                else:
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            "INSERT INTO teachers (name, subject, contact, joining_date) VALUES (?, ?, ?, ?)",
                            (name, subject, contact, str(joining_date))
                        )
                        teacher_id = cur.lastrowid
                        cur.execute(
                            "INSERT INTO users (username, password_hash, role, full_name, linked_id, created_on) VALUES (?, ?, ?, ?, ?, ?)",
                            (username, hash_password(password), "teacher", name, teacher_id, datetime.now().isoformat())
                        )
                        cur.execute("UPDATE teachers SET user_id = ? WHERE id = ?", (cur.lastrowid, teacher_id))
                        conn.commit()
                        st.success(f"Teacher {name} was added successfully.")
                    except Exception as e:
                        st.error(f"Could not add teacher. This username may already be taken. Details: {e}")
                    finally:
                        conn.close()

    conn = get_connection()
    teachers = pd.read_sql_query("SELECT id, name, subject, contact, joining_date FROM teachers", conn)
    conn.close()
    st.dataframe(teachers, width='stretch', hide_index=True)

    if not teachers.empty:
        st.markdown("**Remove a Teacher**")
        teacher_to_remove = st.selectbox(
            "Select a teacher to remove",
            options=teachers["id"],
            format_func=lambda x: teachers.loc[teachers["id"] == x, "name"].values[0]
        )
        if st.button("Remove Selected Teacher"):
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("DELETE FROM teachers WHERE id = ?", (int(teacher_to_remove),))
            cur.execute("DELETE FROM users WHERE role = 'teacher' AND linked_id = ?", (int(teacher_to_remove),))
            conn.commit()
            conn.close()
            st.success("Teacher removed.")
            st.rerun()


def admin_manage_classes():
    st.subheader("Manage Classes")

    conn = get_connection()
    teachers = pd.read_sql_query("SELECT id, name FROM teachers", conn)
    conn.close()

    with st.expander("Add a New Class"):
        with st.form("add_class_form", clear_on_submit=True):
            class_name = st.text_input("Class Name, for example Grade 9")
            section = st.text_input("Section, for example A")
            teacher_options = ["None"] + teachers["name"].tolist() if not teachers.empty else ["None"]
            class_teacher = st.selectbox("Class Teacher", options=teacher_options)
            submitted = st.form_submit_button("Add Class")

            if submitted:
                if not class_name or not section:
                    st.error("Class name and section are required.")
                else:
                    teacher_id = None
                    if class_teacher != "None":
                        teacher_id = int(teachers.loc[teachers["name"] == class_teacher, "id"].values[0])
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            "INSERT INTO classes (class_name, section, class_teacher_id) VALUES (?, ?, ?)",
                            (class_name, section, teacher_id)
                        )
                        conn.commit()
                        st.success(f"Class {class_name} {section} was added successfully.")
                    except Exception as e:
                        st.error(f"Could not add class. This class and section may already exist. Details: {e}")
                    finally:
                        conn.close()

    conn = get_connection()
    classes = pd.read_sql_query("""
        SELECT c.id, c.class_name, c.section, t.name as class_teacher
        FROM classes c
        LEFT JOIN teachers t ON c.class_teacher_id = t.id
    """, conn)
    conn.close()
    st.dataframe(classes, width='stretch', hide_index=True)


def admin_manage_students():
    st.subheader("Manage Students")

    conn = get_connection()
    classes = pd.read_sql_query("SELECT DISTINCT class_name, section FROM classes", conn)
    conn.close()

    with st.expander("Add a New Student"):
        with st.form("add_student_form", clear_on_submit=True):
            name = st.text_input("Full Name")
            roll_number = st.text_input("Roll Number")
            if not classes.empty:
                class_choice = st.selectbox(
                    "Class and Section",
                    options=[f"{r.class_name} - {r.section}" for r in classes.itertuples()]
                )
            else:
                class_choice = None
                st.warning("Please add a class first under Manage Classes.")
            parent_contact = st.text_input("Parent Contact Number")
            admission_date = st.date_input("Admission Date", value=date.today())
            username = st.text_input("Login Username for this Student")
            password = st.text_input("Login Password for this Student", type="password")
            submitted = st.form_submit_button("Add Student")

            if submitted:
                if not name or not roll_number or not username or not password or class_choice is None:
                    st.error("All fields are required, including a class.")
                else:
                    class_name, section = [p.strip() for p in class_choice.split(" - ")]
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            "INSERT INTO students (name, roll_number, class_name, section, parent_contact, admission_date) VALUES (?, ?, ?, ?, ?, ?)",
                            (name, roll_number, class_name, section, parent_contact, str(admission_date))
                        )
                        student_id = cur.lastrowid
                        cur.execute(
                            "INSERT INTO users (username, password_hash, role, full_name, linked_id, created_on) VALUES (?, ?, ?, ?, ?, ?)",
                            (username, hash_password(password), "student", name, student_id, datetime.now().isoformat())
                        )
                        user_id = cur.lastrowid
                        cur.execute("UPDATE students SET user_id = ? WHERE id = ?", (user_id, student_id))
                        conn.commit()
                        st.success(f"Student {name} was added successfully.")
                    except Exception as e:
                        st.error(f"Could not add student. This roll number or username may already be taken. Details: {e}")
                    finally:
                        conn.close()

    conn = get_connection()
    students = pd.read_sql_query(
        "SELECT id, name, roll_number, class_name, section, parent_contact, admission_date FROM students", conn
    )
    conn.close()
    st.dataframe(students, width='stretch', hide_index=True)

    if not students.empty:
        st.markdown("**Remove a Student**")
        student_to_remove = st.selectbox(
            "Select a student to remove",
            options=students["id"],
            format_func=lambda x: students.loc[students["id"] == x, "name"].values[0]
        )
        if st.button("Remove Selected Student"):
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("DELETE FROM students WHERE id = ?", (int(student_to_remove),))
            cur.execute("DELETE FROM users WHERE role = 'student' AND linked_id = ?", (int(student_to_remove),))
            conn.commit()
            conn.close()
            st.success("Student removed.")
            st.rerun()


def admin_manage_fees():
    st.subheader("Fees Management")

    conn = get_connection()
    students = pd.read_sql_query("SELECT id, name, roll_number, class_name, section FROM students", conn)
    conn.close()

    if students.empty:
        st.warning("Please add students first under Manage Students.")
        return

    with st.expander("Add or Update a Fee Record"):
        with st.form("add_fee_form", clear_on_submit=True):
            student_choice = st.selectbox(
                "Student",
                options=students["id"],
                format_func=lambda x: f"{students.loc[students['id']==x, 'name'].values[0]} (Roll {students.loc[students['id']==x, 'roll_number'].values[0]})"
            )
            month = st.text_input("Month, for example July 2026")
            amount = st.number_input("Amount", min_value=0.0, step=100.0)
            status = st.selectbox("Status", options=["Unpaid", "Paid"])
            paid_date = st.date_input("Paid Date, only relevant if status is Paid", value=date.today())
            submitted = st.form_submit_button("Save Fee Record")

            if submitted:
                if not month:
                    st.error("Please enter the month for this fee record.")
                else:
                    conn = get_connection()
                    cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO fees (student_id, month, amount, status, paid_date) VALUES (?, ?, ?, ?, ?)",
                        (int(student_choice), month, amount, status, str(paid_date) if status == "Paid" else None)
                    )
                    conn.commit()
                    conn.close()
                    st.success("Fee record saved.")

    conn = get_connection()
    fees = pd.read_sql_query("""
        SELECT f.id, s.name as student_name, s.roll_number, s.class_name, s.section,
               f.month, f.amount, f.status, f.paid_date
        FROM fees f
        JOIN students s ON f.student_id = s.id
        ORDER BY f.id DESC
    """, conn)
    conn.close()
    st.dataframe(fees, width='stretch', hide_index=True)


def admin_manage_timetable():
    st.subheader("Timetable Management")

    conn = get_connection()
    classes = pd.read_sql_query("SELECT DISTINCT class_name, section FROM classes", conn)
    teachers = pd.read_sql_query("SELECT id, name FROM teachers", conn)
    conn.close()

    if classes.empty:
        st.warning("Please add classes first under Manage Classes.")
        return

    with st.expander("Add a Timetable Entry"):
        with st.form("add_timetable_form", clear_on_submit=True):
            class_choice = st.selectbox(
                "Class and Section",
                options=[f"{r.class_name} - {r.section}" for r in classes.itertuples()]
            )
            day = st.selectbox("Day", options=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"])
            time_slot = st.text_input("Time Slot, for example 9:00 to 9:45")
            subject = st.text_input("Subject")
            teacher_options = ["None"] + teachers["name"].tolist() if not teachers.empty else ["None"]
            teacher_choice = st.selectbox("Teacher", options=teacher_options)
            submitted = st.form_submit_button("Add Entry")

            if submitted:
                if not time_slot or not subject:
                    st.error("Time slot and subject are required.")
                else:
                    class_name, section = [p.strip() for p in class_choice.split(" - ")]
                    teacher_id = None
                    if teacher_choice != "None":
                        teacher_id = int(teachers.loc[teachers["name"] == teacher_choice, "id"].values[0])
                    conn = get_connection()
                    cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO timetable (class_name, section, day, time_slot, subject, teacher_id) VALUES (?, ?, ?, ?, ?, ?)",
                        (class_name, section, day, time_slot, subject, teacher_id)
                    )
                    conn.commit()
                    conn.close()
                    st.success("Timetable entry added.")

    conn = get_connection()
    timetable = pd.read_sql_query("""
        SELECT tt.id, tt.class_name, tt.section, tt.day, tt.time_slot, tt.subject, t.name as teacher_name
        FROM timetable tt
        LEFT JOIN teachers t ON tt.teacher_id = t.id
        ORDER BY tt.class_name, tt.section,
        CASE tt.day
            WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
            WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 END
    """, conn)
    conn.close()
    st.dataframe(timetable, width='stretch', hide_index=True)


def admin_view_attendance_grades():
    st.subheader("Attendance and Grades Overview")

    tab1, tab2 = st.tabs(["Attendance Records", "Grade Records"])

    with tab1:
        conn = get_connection()
        attendance = pd.read_sql_query("""
            SELECT a.id, s.name as student_name, s.roll_number, s.class_name, s.section,
                   a.date, a.status, a.marked_by
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            ORDER BY a.date DESC
        """, conn)
        conn.close()
        st.dataframe(attendance, width='stretch', hide_index=True)

    with tab2:
        conn = get_connection()
        grades = pd.read_sql_query("""
            SELECT g.id, s.name as student_name, s.roll_number, s.class_name, s.section,
                   g.subject, g.exam_type, g.marks_obtained, g.total_marks, g.term, g.entered_by
            FROM grades g
            JOIN students s ON g.student_id = s.id
            ORDER BY g.id DESC
        """, conn)
        conn.close()
        st.dataframe(grades, width='stretch', hide_index=True)


def admin_panel():
    st.markdown('<p class="main-header">AL HABIB Public School Thul</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Administrator Panel</p>', unsafe_allow_html=True)
    st.divider()

    page = st.sidebar.radio(
        "Navigate",
        [
            "Dashboard", "Manage Teachers", "Manage Students", "Manage Classes",
            "Fees Management", "Timetable Management", "Attendance and Grades Overview"
        ]
    )

    if page == "Dashboard":
        admin_dashboard()
    elif page == "Manage Teachers":
        admin_manage_teachers()
    elif page == "Manage Students":
        admin_manage_students()
    elif page == "Manage Classes":
        admin_manage_classes()
    elif page == "Fees Management":
        admin_manage_fees()
    elif page == "Timetable Management":
        admin_manage_timetable()
    elif page == "Attendance and Grades Overview":
        admin_view_attendance_grades()


# ---------------------------------------------------------------------------
# Teacher pages
# ---------------------------------------------------------------------------
def teacher_my_classes():
    st.subheader("My Classes")
    teacher_id = st.session_state["linked_id"]
    conn = get_connection()
    classes = pd.read_sql_query(
        "SELECT class_name, section FROM classes WHERE class_teacher_id = ?", conn, params=(teacher_id,)
    )
    conn.close()
    if classes.empty:
        st.info("You are not currently assigned as a class teacher for any class. You can still mark attendance and enter grades for any class using the other pages.")
    else:
        st.dataframe(classes, width='stretch', hide_index=True)


def teacher_mark_attendance():
    st.subheader("Mark Attendance")

    conn = get_connection()
    classes = pd.read_sql_query("SELECT DISTINCT class_name, section FROM classes", conn)
    conn.close()

    if classes.empty:
        st.warning("No classes have been set up yet. Please contact the administrator.")
        return

    class_choice = st.selectbox(
        "Select Class and Section",
        options=[f"{r.class_name} - {r.section}" for r in classes.itertuples()]
    )
    attendance_date = st.date_input("Date", value=date.today())
    class_name, section = [p.strip() for p in class_choice.split(" - ")]

    conn = get_connection()
    students = pd.read_sql_query(
        "SELECT id, name, roll_number FROM students WHERE class_name = ? AND section = ?",
        conn, params=(class_name, section)
    )
    conn.close()

    if students.empty:
        st.info("No students found in this class and section.")
        return

    st.markdown(f"Marking attendance for {class_name} {section} on {attendance_date}")
    statuses = {}
    for row in students.itertuples():
        statuses[row.id] = st.selectbox(
            f"{row.name} (Roll {row.roll_number})",
            options=["Present", "Absent", "Leave"],
            key=f"att_{row.id}_{attendance_date}"
        )

    if st.button("Save Attendance"):
        conn = get_connection()
        cur = conn.cursor()
        for student_id, status in statuses.items():
            cur.execute(
                "INSERT INTO attendance (student_id, date, status, marked_by) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(student_id, date) DO UPDATE SET status = excluded.status, marked_by = excluded.marked_by",
                (student_id, str(attendance_date), status, st.session_state["full_name"])
            )
        conn.commit()
        conn.close()
        st.success("Attendance saved successfully.")


def teacher_enter_grades():
    st.subheader("Enter Grades")

    conn = get_connection()
    classes = pd.read_sql_query("SELECT DISTINCT class_name, section FROM classes", conn)
    conn.close()

    if classes.empty:
        st.warning("No classes have been set up yet. Please contact the administrator.")
        return

    class_choice = st.selectbox(
        "Select Class and Section",
        options=[f"{r.class_name} - {r.section}" for r in classes.itertuples()]
    )
    class_name, section = [p.strip() for p in class_choice.split(" - ")]

    conn = get_connection()
    students = pd.read_sql_query(
        "SELECT id, name, roll_number FROM students WHERE class_name = ? AND section = ?",
        conn, params=(class_name, section)
    )
    conn.close()

    if students.empty:
        st.info("No students found in this class and section.")
        return

    with st.form("grade_form"):
        student_choice = st.selectbox(
            "Student",
            options=students["id"],
            format_func=lambda x: f"{students.loc[students['id']==x, 'name'].values[0]} (Roll {students.loc[students['id']==x, 'roll_number'].values[0]})"
        )
        subject = st.text_input("Subject")
        exam_type = st.selectbox("Exam Type", options=["Class Test", "Mid Term", "Final Term", "Assignment"])
        term = st.text_input("Term, for example Fall 2026")
        marks_obtained = st.number_input("Marks Obtained", min_value=0.0, step=1.0)
        total_marks = st.number_input("Total Marks", min_value=1.0, step=1.0, value=100.0)
        submitted = st.form_submit_button("Save Grade")

        if submitted:
            if not subject:
                st.error("Please enter a subject.")
            else:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO grades (student_id, subject, exam_type, marks_obtained, total_marks, term, entered_by) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (int(student_choice), subject, exam_type, marks_obtained, total_marks, term, st.session_state["full_name"])
                )
                conn.commit()
                conn.close()
                st.success("Grade saved successfully.")


def teacher_view_timetable():
    st.subheader("My Timetable")
    teacher_id = st.session_state["linked_id"]
    conn = get_connection()
    timetable = pd.read_sql_query("""
        SELECT class_name, section, day, time_slot, subject
        FROM timetable
        WHERE teacher_id = ?
        ORDER BY
        CASE day
            WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
            WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 END
    """, conn, params=(teacher_id,))
    conn.close()

    if timetable.empty:
        st.info("No timetable entries have been assigned to you yet.")
    else:
        st.dataframe(timetable, width='stretch', hide_index=True)


def teacher_panel():
    st.markdown('<p class="main-header">AL HABIB Public School Thul</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-header">Teacher Panel, welcome {st.session_state["full_name"]}</p>', unsafe_allow_html=True)
    st.divider()

    page = st.sidebar.radio(
        "Navigate",
        ["My Classes", "Mark Attendance", "Enter Grades", "My Timetable"]
    )

    if page == "My Classes":
        teacher_my_classes()
    elif page == "Mark Attendance":
        teacher_mark_attendance()
    elif page == "Enter Grades":
        teacher_enter_grades()
    elif page == "My Timetable":
        teacher_view_timetable()


# ---------------------------------------------------------------------------
# Student pages
# ---------------------------------------------------------------------------
def get_student_record():
    student_id = st.session_state["linked_id"]
    conn = get_connection()
    student = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    conn.close()
    return student


def student_my_attendance():
    st.subheader("My Attendance")
    student = get_student_record()
    conn = get_connection()
    attendance = pd.read_sql_query(
        "SELECT date, status FROM attendance WHERE student_id = ? ORDER BY date DESC",
        conn, params=(student["id"],)
    )
    conn.close()

    if attendance.empty:
        st.info("No attendance records found yet.")
    else:
        present_count = (attendance["status"] == "Present").sum()
        total_count = len(attendance)
        percentage = round((present_count / total_count) * 100, 1) if total_count else 0
        st.metric("Overall Attendance", f"{percentage}%")
        st.dataframe(attendance, width='stretch', hide_index=True)


def student_my_grades():
    st.subheader("My Grades")
    student = get_student_record()
    conn = get_connection()
    grades = pd.read_sql_query(
        "SELECT subject, exam_type, marks_obtained, total_marks, term FROM grades WHERE student_id = ? ORDER BY id DESC",
        conn, params=(student["id"],)
    )
    conn.close()

    if grades.empty:
        st.info("No grade records found yet.")
    else:
        st.dataframe(grades, width='stretch', hide_index=True)


def student_my_fees():
    st.subheader("My Fees")
    student = get_student_record()
    conn = get_connection()
    fees = pd.read_sql_query(
        "SELECT month, amount, status, paid_date FROM fees WHERE student_id = ? ORDER BY id DESC",
        conn, params=(student["id"],)
    )
    conn.close()

    if fees.empty:
        st.info("No fee records found yet.")
    else:
        st.dataframe(fees, width='stretch', hide_index=True)


def student_my_timetable():
    st.subheader("My Timetable")
    student = get_student_record()
    conn = get_connection()
    timetable = pd.read_sql_query("""
        SELECT tt.day, tt.time_slot, tt.subject, t.name as teacher_name
        FROM timetable tt
        LEFT JOIN teachers t ON tt.teacher_id = t.id
        WHERE tt.class_name = ? AND tt.section = ?
        ORDER BY
        CASE tt.day
            WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
            WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 END
    """, conn, params=(student["class_name"], student["section"]))
    conn.close()

    if timetable.empty:
        st.info("No timetable has been set up for your class yet.")
    else:
        st.dataframe(timetable, width='stretch', hide_index=True)


def student_panel():
    st.markdown('<p class="main-header">AL HABIB Public School Thul</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-header">Student Panel, welcome {st.session_state["full_name"]}</p>', unsafe_allow_html=True)
    st.divider()

    page = st.sidebar.radio(
        "Navigate",
        ["My Attendance", "My Grades", "My Fees", "My Timetable"]
    )

    if page == "My Attendance":
        student_my_attendance()
    elif page == "My Grades":
        student_my_grades()
    elif page == "My Fees":
        student_my_fees()
    elif page == "My Timetable":
        student_my_timetable()


# ---------------------------------------------------------------------------
# Main routing
# ---------------------------------------------------------------------------
def main():
    if not auth.is_logged_in():
        show_login()
        return

    st.sidebar.markdown(f"Logged in as **{st.session_state['full_name']}**")
    st.sidebar.markdown(f"Role: {st.session_state['role'].capitalize()}")
    if st.sidebar.button("Log Out"):
        auth.logout()
        st.rerun()
    st.sidebar.divider()

    role = st.session_state["role"]
    if role == "admin":
        admin_panel()
    elif role == "teacher":
        teacher_panel()
    elif role == "student":
        student_panel()


if __name__ == "__main__":
    main()
