"""
Authentication helpers for AL HABIB Public School Thul Management System.
"""

import streamlit as st
from database import get_connection, hash_password


def login(username: str, password: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cur.fetchone()
    conn.close()

    if user is None:
        return False, "No account found with this username."

    if user["password_hash"] != hash_password(password):
        return False, "Incorrect password."

    st.session_state["logged_in"] = True
    st.session_state["user_id"] = user["id"]
    st.session_state["username"] = user["username"]
    st.session_state["role"] = user["role"]
    st.session_state["full_name"] = user["full_name"]
    st.session_state["linked_id"] = user["linked_id"]
    return True, "Login successful."


def logout():
    for key in ["logged_in", "user_id", "username", "role", "full_name", "linked_id"]:
        if key in st.session_state:
            del st.session_state[key]


def is_logged_in() -> bool:
    return st.session_state.get("logged_in", False)


def current_role():
    return st.session_state.get("role", None)


def require_login():
    if not is_logged_in():
        st.warning("Please log in to continue.")
        st.stop()
