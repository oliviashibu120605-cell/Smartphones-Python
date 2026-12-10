import io
import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="Student Performance Analytics and Management System", layout="wide")
st.title("Student Performance Analytics and Management System")

DB = "student_performance.db"



def load_data():
    d = pd.read_csv("StudentPerformanceFactors.csv")
    raw_missing = d.isna().sum()
    for c in d.columns:
        if d[c].isna().any():
            if d[c].dtype == "object" or str(d[c].dtype).startswith("str"):
                d[c] = d[c].fillna(d[c].mode()[0])
            else:
                d[c] = d[c].fillna(d[c].median())
    d["Study_Efficiency"] = (d.Exam_Score / d.Hours_Studied.replace(0, np.nan)).round(2)
    d["Performance_Category"] = np.where(d.Exam_Score >= 90, "Excellent",
                                 np.where(d.Exam_Score >= 60, "Good", "Needs Improvement"))
    return d, raw_missing


df, raw_missing = load_data()


def conn():
    return sqlite3.connect(DB)


def setup_db():
    c = conn()
    c.execute("""CREATE TABLE IF NOT EXISTS student (
        Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        Gender TEXT, Age INTEGER, Hours_Studied INTEGER, Attendance INTEGER,
        Parental_Involvement TEXT, Access_to_Resources TEXT, Motivation_Level TEXT,
        Exam_Score INTEGER)""")
    count = c.execute("SELECT COUNT(*) FROM student").fetchone()[0]
    if count == 0:
        rows = df[["Gender", "Hours_Studied", "Attendance", "Parental_Involvement",
                   "Access_to_Resources", "Motivation_Level", "Exam_Score"]]
        c.executemany("""INSERT INTO student
            (Gender, Hours_Studied, Attendance, Parental_Involvement, Access_to_Resources, Motivation_Level, Exam_Score)
            VALUES (?, ?, ?, ?, ?, ?, ?)""", [tuple(r) for r in rows.itertuples(index=False)])
        c.commit()
    c.close()


def read_students(sid=None):
    c = conn()
    if sid is None:
        d = pd.read_sql_query("SELECT * FROM student", c)
    else:
        d = pd.read_sql_query("SELECT * FROM student WHERE Student_ID = ?", c, params=(sid,))
    c.close()
    return d


setup_db()

tab1, tab2, tab3 = st.tabs(["1. Data Analysis", "2. Dashboard", "3. Database"])

with tab1:
    st.header("First 10 students")
    st.dataframe(df.head(10))

    st.header("Dataset info")
    buf = io.StringIO()
    df.info(buf=buf)
    st.text(buf.getvalue())

    st.header("Missing values")
    c1, c2 = st.columns(2)
    c1.write("Before handling")
    c1.dataframe(raw_missing[raw_missing > 0].rename("Missing"))
    c2.write("After handling (text columns filled with mode, numbers with median)")
    c2.dataframe(df.isna().sum().rename("Missing"))

    st.header("Exam score statistics (NumPy)")
    scores = df.Exam_Score.to_numpy()
    hours = df.Hours_Studied.to_numpy()
    a, b, c, d = st.columns(4)
    a.metric("Mean", round(float(np.mean(scores)), 2))
    b.metric("Median", float(np.median(scores)))
    c.metric("Std deviation", round(float(np.std(scores)), 2))
    d.metric("Students above 80", int(np.sum(scores > 80)))
    e, f = st.columns(2)
    e.metric("Min hours studied", int(np.min(hours)))
    f.metric("Max hours studied", int(np.max(hours)))

    st.header("New columns")
    st.dataframe(df[["Hours_Studied", "Exam_Score", "Study_Efficiency", "Performance_Category"]].head(10))

with tab2:
    st.header("Dashboard")
    f1, f2, f3, f4 = st.columns(4)
    gender = f1.multiselect("Gender", sorted(df.Gender.unique()), default=sorted(df.Gender.unique()))
    parental = f2.multiselect("Parental involvement", sorted(df.Parental_Involvement.unique()),
                              default=sorted(df.Parental_Involvement.unique()))
    access = f3.multiselect("Access to resources", sorted(df.Access_to_Resources.unique()),
                            default=sorted(df.Access_to_Resources.unique()))
    motivation = f4.multiselect("Motivation level", sorted(df.Motivation_Level.unique()),
                                default=sorted(df.Motivation_Level.unique()))

    fdf = df[df.Gender.isin(gender) & df.Parental_Involvement.isin(parental)
             & df.Access_to_Resources.isin(access) & df.Motivation_Level.isin(motivation)]

    if fdf.empty:
        st.warning("No students match these filters.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Students", len(fdf))
        m2.metric("Average exam score", round(fdf.Exam_Score.mean(), 2))
        m3.metric("Average attendance", round(fdf.Attendance.mean(), 2))
        m4.metric("Average study hours", round(fdf.Hours_Studied.mean(), 2))

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Average score by gender")
            fig, ax = plt.subplots()
            fdf.groupby("Gender").Exam_Score.mean().plot(kind="bar", ax=ax)
            ax.set_ylabel("Average exam score")
            st.pyplot(fig)
        with col2:
            st.subheader("Performance categories")
            fig, ax = plt.subplots()
            fdf.Performance_Category.value_counts().plot(kind="pie", autopct="%1.1f%%", ax=ax)
            ax.set_ylabel("")
            st.pyplot(fig)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Exam score distribution")
            fig, ax = plt.subplots()
            ax.hist(fdf.Exam_Score, bins=20, color="purple")
            ax.set_xlabel("Exam score")
            ax.set_ylabel("Students")
            st.pyplot(fig)
        with col2:
            st.subheader("Hours studied vs exam score")
            fig, ax = plt.subplots()
            ax.scatter(fdf.Hours_Studied, fdf.Exam_Score, alpha=0.4)
            ax.set_xlabel("Hours studied")
            ax.set_ylabel("Exam score")
            st.pyplot(fig)

        st.subheader("Average exam score by parental involvement")
        summary = fdf.groupby("Parental_Involvement").Exam_Score.agg(["count", "mean"]).round(2)
        summary.columns = ["Students", "Average exam score"]
        st.dataframe(summary)

        st.download_button("Download filtered records as CSV", fdf.to_csv(index=False).encode("utf-8"),
                           "filtered_students.csv", "text/csv")

with tab3:
    st.header("Student database")
    LEVELS = ["Low", "Medium", "High"]

    st.subheader("Create student")
    c1, c2, c3, c4, c5 = st.columns(5)
    g = c1.selectbox("Gender", ["Male", "Female"], key="cg")
    age = c2.number_input("Age", 10, 60, 18, key="ca")
    hrs = c3.number_input("Hours studied", 0, 100, 10, key="ch")
    att = c4.number_input("Attendance", 0, 100, 80, key="cat")
    sc = c5.number_input("Exam score", 0, 100, 65, key="cs")
    if st.button("Add student"):
        c = conn()
        cur = c.execute("""INSERT INTO student (Gender, Age, Hours_Studied, Attendance, Exam_Score)
                           VALUES (?, ?, ?, ?, ?)""", (g, int(age), int(hrs), int(att), int(sc)))
        c.commit()
        new_id = cur.lastrowid
        c.close()
        st.success(f"Student added with ID {new_id}")
        st.dataframe(read_students(new_id))

    st.subheader("Search student by ID")
    sid = st.number_input("Student ID", 1, step=1, key="sid")
    if st.button("Search"):
        r = read_students(int(sid))
        if r.empty:
            st.warning("Student not found.")
        else:
            st.dataframe(r)

    st.subheader("Update student")
    uid = st.number_input("Student ID to update", 1, step=1, key="uid")
    rec = read_students(int(uid))
    if rec.empty:
        st.info("No student with this ID.")
    else:
        row = rec.iloc[0]
        c1, c2, c3, c4, c5 = st.columns(5)
        ug = c1.selectbox("Gender", ["Male", "Female"], index=0 if row.Gender == "Male" else 1, key=f"ug{uid}")
        uage = c2.number_input("Age", 10, 60, int(row.Age) if pd.notna(row.Age) else 18, key=f"uage{uid}")
        uh = c3.number_input("Hours studied", 0, 100, int(row.Hours_Studied), key=f"uh{uid}")
        ua = c4.number_input("Attendance", 0, 100, int(row.Attendance), key=f"ua{uid}")
        us = c5.number_input("Exam score", 0, 100, int(row.Exam_Score), key=f"us{uid}")
        if st.button("Update student"):
            c = conn()
            c.execute("""UPDATE student SET Gender = ?, Age = ?, Hours_Studied = ?, Attendance = ?, Exam_Score = ?
                         WHERE Student_ID = ?""", (ug, int(uage), int(uh), int(ua), int(us), int(uid)))
            c.commit()
            c.close()
            st.success("Student updated")
            st.dataframe(read_students(int(uid)))

    st.subheader("Delete student")
    did = st.number_input("Student ID to delete", 1, step=1, key="did")
    if st.button("Delete student"):
        c = conn()
        cur = c.execute("DELETE FROM student WHERE Student_ID = ?", (int(did),))
        c.commit()
        c.close()
        if cur.rowcount:
            st.success(f"Student {int(did)} deleted")
        else:
            st.warning("Student not found.")

    st.subheader("All students")
    all_students = read_students()
    st.write(f"Total records: {len(all_students)}")
    st.dataframe(all_students)