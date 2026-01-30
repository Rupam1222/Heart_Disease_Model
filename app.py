# ===============================
# Heart Disease Streamlit App (FINAL FIXED VERSION)
# Pages: Login/Register, Prediction, Dashboard, Database
# ===============================

import streamlit as st
import pandas as pd
import numpy as np
import sqlite3
import pickle
from datetime import datetime
import plotly.express as px

# -------------------------------
# Page Configuration
# -------------------------------
st.set_page_config(
    page_title="Heart Disease Prediction App",
    page_icon="❤️",
    layout="wide"
)

# -------------------------------
# Load Preprocessor & Model
# -------------------------------
@st.cache_resource
def load_preprocessor():
    with open("preprocessor.pkl", "rb") as f:
        return pickle.load(f)

@st.cache_resource
def load_model():
    with open("model.pkl", "rb") as f:
        return pickle.load(f)

preprocessor = load_preprocessor()
model = load_model()

# -------------------------------
# Database Connection
# -------------------------------
conn = sqlite3.connect("cardio_app.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    age INTEGER,
    gender TEXT,
    cholesterol TEXT,
    blood_pressure TEXT,
    body_fitness TEXT,
    cardio_prediction TEXT,
    created_at TEXT
)
""")
conn.commit()

# -------------------------------
# Authentication Functions
# -------------------------------
def register_user(username, password):
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        return True
    except:
        return False


def login_user(username, password):
    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    return cursor.fetchone()


def is_admin(username):
    return username.lower() == "admin"

# -------------------------------
# UI Helper
# -------------------------------
def center_title(title):
    st.markdown(f"<h1 style='text-align:center;color:#E74C3C;'>{title}</h1>", unsafe_allow_html=True)

# -------------------------------
# Login / Register Page
# -------------------------------
def auth_page():
    center_title("❤️ Heart Disease Prediction System")
    st.markdown("---")

    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        st.subheader("Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            user = login_user(username, password)
            if user:
                st.session_state["user"] = username
                st.session_state["role"] = "admin" if is_admin(username) else "user"
                st.success("Login successful")
                st.rerun()
            else:
                st.error("Invalid credentials")

    with tab2:
        st.subheader("Register")
        new_user = st.text_input("New Username")
        new_pass = st.text_input("New Password", type="password")

        if st.button("Register"):
            if register_user(new_user, new_pass):
                st.success("Registration successful! Please login.")
            else:
                st.error("Username already exists")

# -------------------------------
# Prediction Page (FIXED)
# -------------------------------
def prediction_page():
    center_title("🩺 Heart Disease Prediction")

    col1, col2, col3 = st.columns(3)

    with col1:
        age = st.number_input("Age", 18, 100, 45)
        height = st.number_input("Height (cm)", 120, 220, 165)
        weight = st.number_input("Weight (kg)", 30, 200, 70)
        gender = st.selectbox("Gender", ["Male", "Female"])

    with col2:
        cholesterol = st.selectbox("Cholesterol", ["normal", "above_normal", "very_high"])
        gluc = st.selectbox("Glucose", ["normal", "above_normal", "very_high"])
        blood_pressure = st.selectbox("Blood Pressure", ["normal", "prehypertension", "hypertension", "elevated"])

    with col3:
        smoke = st.selectbox("Smoking", ["yes", "no"])
        alco = st.selectbox("Alcohol", ["yes", "no"])
        physical_active = st.selectbox("Physically Active", ["yes", "no"])
        body_fitness = st.selectbox("Body Fitness", ["healthy_weight", "overweight","underWeight", "obesity"])

    if st.button("Predict"):
        input_df = pd.DataFrame([{ 
            "age": age,
            "height": height,
            "weight": weight,
            "gender": gender,
            "cholesterol": cholesterol,
            "gluc": gluc,
            "smoke": smoke,
            "alco": alco,
            "physical_active": physical_active,
            "blood_pressure": blood_pressure,
            "body_fitness": body_fitness
        }])

        processed = preprocessor.transform(input_df)

        # Probability-based prediction
        prob = model.predict_proba(processed)[0][1]
        threshold = 0.5
        prediction = "Yes" if prob >= threshold else "No"

        st.metric("Cardio Risk Probability", f"{prob*100:.2f}%")
        st.success(f"Cardio Disease Prediction: **{prediction}**")

        cursor.execute(
            "INSERT INTO predictions VALUES (NULL,?,?,?,?,?,?,?,?)",
            (
                st.session_state["user"], age, gender, cholesterol,
                blood_pressure, body_fitness, prediction,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )
        conn.commit()

# -------------------------------
# User Dashboard Page
# -------------------------------
def dashboard_page():
    center_title("📊 Advanced Dashboard")

    df = pd.read_sql("SELECT * FROM predictions WHERE username=?", conn, params=(st.session_state['user'],))
    if df.empty:
        st.info("No predictions available")
        return

    kpi1, kpi2, kpi3 = st.columns(3)
    kpi1.metric("Total Predictions", len(df))
    kpi2.metric("High Risk (Yes)", int((df['cardio_prediction'] == 'Yes').sum()))
    kpi3.metric("Low Risk (No)", int((df['cardio_prediction'] == 'No').sum()))

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        fig1 = px.pie(df, names="cardio_prediction", title="Prediction Distribution")
        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        fig2 = px.histogram(df, x="age", color="cardio_prediction", title="Age vs Prediction", nbins=20)
        st.plotly_chart(fig2, use_container_width=True)

# -------------------------------
# Admin Dashboard Page
# -------------------------------
def admin_dashboard():
    center_title("🛡️ Admin Panel – All Users Data")

    df = pd.read_sql("SELECT * FROM predictions", conn)
    if df.empty:
        st.info("No prediction records found")
        return

    k1, k2, k3 = st.columns(3)
    k1.metric("Total Users", df['username'].nunique())
    k2.metric("Total Predictions", len(df))
    k3.metric("High Risk Cases", int((df['cardio_prediction'] == 'Yes').sum()))

    st.markdown("---")

    st.subheader("All Prediction Records")
    st.dataframe(df, use_container_width=True)

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Full Data", csv, "all_predictions.csv", "text/csv")

# -------------------------------
# Database Page
# -------------------------------
def database_page():
    center_title("🗄️ Prediction Records")

    # Admin sees all records, user sees only their own
    if st.session_state.get("role") == "admin":
        df = pd.read_sql(
            "SELECT username, age, gender, cholesterol, blood_pressure, body_fitness, cardio_prediction, created_at FROM predictions",
            conn
        )
    else:
        df = pd.read_sql(
            "SELECT age, gender, cholesterol, blood_pressure, body_fitness, cardio_prediction, created_at FROM predictions WHERE username=?",
            conn,
            params=(st.session_state["user"],)
        )

    if df.empty:
        st.warning("No prediction records found yet. Please make a prediction first.")
        return

    st.dataframe(df, use_container_width=True)

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Predictions", csv, "predictions.csv", "text/csv")

# -------------------------------
# Main Controller
# -------------------------------
def main():
    if "user" not in st.session_state:
        auth_page()
    else:
        st.sidebar.success(f"Logged in as {st.session_state['user']}")

        st.sidebar.markdown("---")
        if st.sidebar.button("🚪 Logout"):
            del st.session_state["user"]
            st.rerun()
        page = st.sidebar.radio("Navigation", ["Prediction", "Dashboard", "Database"] if st.session_state['role']=='user' else ["Admin Dashboard"])

        if st.session_state['role'] == 'user':
            if page == "Prediction":
                prediction_page()
            elif page == "Dashboard":
                dashboard_page()
            elif page == "Database":
                database_page()
        else:
            admin_dashboard()
            database_page()
        


if __name__ == "__main__":
    main()


