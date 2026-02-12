import streamlit as st
import sqlite3
import pandas as pd
import requests
from datetime import datetime

# =========================================
# CONFIG
# =========================================
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "phi3:latest"

# =========================================
# PAGE CONFIG
# =========================================
st.set_page_config(
    page_title="Vistula SQL Assistant",
    page_icon="🎓",
    layout="wide"
)

# =========================================
# SESSION STATE
# =========================================
if "history" not in st.session_state:
    st.session_state.history = []

# =========================================
# THEME
# =========================================
st.markdown("""
<style>
.main { background-color: #F4F6F9; }

.card {
    background-color: white;
    padding: 25px;
    border-radius: 15px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    margin-bottom: 25px;
}

.sql-box {
    background-color: #0F172A;
    color: #00FF88;
    padding: 18px;
    border-radius: 12px;
    font-family: monospace;
    font-size: 14px;
    white-space: pre-wrap;
}

.badge {
    background-color: #C6A75E;
    color: white;
    padding: 6px 14px;
    border-radius: 20px;
    font-weight: bold;
}

.stButton>button {
    background-color: #002B5B;
    color: white;
    border-radius: 8px;
    height: 3em;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# =========================================
# SIDEBAR
# =========================================
st.sidebar.title("📜 Query History")

if st.session_state.history:

    if st.sidebar.button("🗑 Clear History"):
        st.session_state.history = []
        st.rerun()

    for i, item in enumerate(st.session_state.history[:10], 1):
        with st.sidebar.expander(f"{i}. {item['question']}"):
            st.code(item["sql"], language="sql")
            st.caption(item["time"])
else:
    st.sidebar.caption("No queries yet.")

# =========================================
# HEADER
# =========================================
st.title("Vistula SQL Assistant")
st.caption("AI-Powered Natural Language Database Assistant")
st.markdown("---")

# =========================================
# DATABASE
# =========================================
def get_connection():
    return sqlite3.connect("student.db")

# =========================================
# PROMPT
# =========================================
BASE_PROMPT = """
You are a SQLite generator.

Table: STUDENT
Columns:
NAME TEXT
CLASS TEXT
SECTION TEXT
MARKS INTEGER
PHONE TEXT

Rules:
Return ONLY SQL.
No explanation.
No markdown.
One statement only.
Always end with semicolon.
"""

# =========================================
# SQL CLEANER (FIXED)
# =========================================
def clean_sql_output(raw_sql: str):
    if not raw_sql:
        return ""

    text = raw_sql.strip()
    text = text.replace("```sql", "").replace("```", "")

    lines = [l.strip() for l in text.splitlines() if l.strip()]

    for line in lines:
        upper = line.upper()
        if upper.startswith(("SELECT", "INSERT", "UPDATE", "DELETE")):
            if not line.endswith(";"):
                line += ";"
            return line

    return ""

# =========================================
# SAFETY CHECK
# =========================================
def is_safe_sql(sql: str):
    if not sql:
        return False

    sql_upper = sql.upper()

    forbidden = [
        "DROP", "ALTER", "TRUNCATE",
        "ATTACH", "DETACH", "PRAGMA",
        "CREATE DATABASE"
    ]

    if sql.count(";") > 1:
        return False

    return not any(word in sql_upper for word in forbidden)

# =========================================
# GENERATE SQL
# =========================================
def generate_sql(user_input):
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": BASE_PROMPT + "\nUser: " + user_input,
                "stream": False,
                "options": {"temperature": 0}
            },
            timeout=90
        )

        response.raise_for_status()
        raw = response.json().get("response", "")
        return clean_sql_output(raw)

    except Exception as e:
        return f"ERROR: {str(e)}"

# =========================================
# MAIN LAYOUT
# =========================================
left, right = st.columns([2, 1])

# =========================================
# LEFT (CHAT)
# =========================================
with left:

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.subheader("Natural Language to SQL")

    user_input = st.text_input("Enter your request")

    if st.button("Generate SQL"):

        if not user_input.strip():
            st.warning("Please enter a request.")

        else:
            with st.spinner("Thinking..."):
                sql_query = generate_sql(user_input)

            if sql_query.startswith("ERROR"):
                st.error(sql_query)

            elif not sql_query:
                st.error("Model returned empty SQL.")

            elif not is_safe_sql(sql_query):
                st.error("Unsafe SQL blocked.")

            else:
                st.success("SQL Generated Successfully")

                crud = sql_query.split()[0].upper()

                st.session_state.history.insert(0, {
                    "question": user_input,
                    "sql": sql_query,
                    "time": datetime.now().strftime("%H:%M:%S")
                })

                st.markdown(f"<span class='badge'>{crud}</span>", unsafe_allow_html=True)
                st.markdown(f"<div class='sql-box'>{sql_query}</div>", unsafe_allow_html=True)

                try:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute(sql_query)

                    if crud == "SELECT":
                        rows = cursor.fetchall()
                        if rows:
                            df = pd.DataFrame(rows, columns=["NAME","CLASS","SECTION","MARKS","PHONE"])
                            st.dataframe(df, use_container_width=True)
                        else:
                            st.info("No records found.")
                    else:
                        conn.commit()
                        st.success("Database Updated Successfully")

                    conn.close()

                except Exception as e:
                    st.error(f"Execution Error: {e}")

    st.markdown("</div>", unsafe_allow_html=True)

# =========================================
# RIGHT (ANALYTICS)
# =========================================
with right:

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.subheader("Analytics")

    try:
        conn = get_connection()
        df = pd.read_sql_query("SELECT * FROM STUDENT", conn)
        conn.close()

        if not df.empty:
            st.metric("Total Students", len(df))
            st.metric("Average Marks", round(df["MARKS"].mean(), 2))
            st.metric("Students With Phone", df["PHONE"].notna().sum())

            top = df.sort_values("MARKS", ascending=False).iloc[0]["NAME"]
            st.metric("Top Student", top)

            st.subheader("Class Performance")
            st.bar_chart(df.groupby("CLASS")["MARKS"].mean())

        else:
            st.info("No data available.")

    except:
        st.warning("Database not initialized.")

    st.markdown("</div>", unsafe_allow_html=True)

# =========================================
# FOOTER
# =========================================
st.markdown("---")
st.caption("Vistula University | AI Database Assistant | 2026")
