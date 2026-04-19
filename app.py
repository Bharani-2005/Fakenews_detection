import streamlit as st
import sqlite3
import pickle
import hashlib
import time

# ===============================
# PAGE CONFIG
# ===============================
st.set_page_config(page_title="Fake News Detector", page_icon="📰", layout="centered")

# ===============================
# LOAD MODEL
# ===============================
model = pickle.load(open("model.pkl", "rb"))
vectorizer = pickle.load(open("vector.pkl", "rb"))

# ===============================
# DATABASE SETUP
# ===============================
conn = sqlite3.connect("users.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    news_text TEXT,
    result TEXT,
    confidence REAL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

# ===============================
# PASSWORD HASHING
# ===============================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ===============================
# USER FUNCTIONS
# ===============================
def signup(username, password):
    try:
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, hash_password(password))
        )
        conn.commit()
        return True
    except:
        return False

def login(username, password):
    if username == "admin" and password == "admin123":
        return (0, "admin", "admin")
    cursor.execute(
        "SELECT * FROM users WHERE username=? AND password=?",
        (username, hash_password(password))
    )
    return cursor.fetchone()

# ===============================
# NEWS PREDICTION FUNCTION
# ===============================
def predict_news(text):
    vector_input = vectorizer.transform([text])
    prediction = model.predict(vector_input)
    confidence = model.decision_function(vector_input)
    return prediction[0], abs(confidence[0])

# ===============================
# SESSION STATE
# ===============================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

# ===============================
# CUSTOM CSS (Attractive UI)
# ===============================
st.markdown("""
<style>
.big-title {
    text-align: center;
    font-size: 40px;
    color: #FF4B4B;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="big-title">📰 Fake News Detection System</div>', unsafe_allow_html=True)
st.markdown("---")

# ===============================
# IF NOT LOGGED IN
# ===============================
if not st.session_state.logged_in:

    menu = st.sidebar.selectbox("Menu", ["Login", "Signup"])

    if menu == "Signup":
        st.subheader("Create New Account")

        new_user = st.text_input("Username")
        new_pass = st.text_input("Password", type="password")

        if st.button("Signup"):
            if signup(new_user, new_pass):
                st.success("Account Created Successfully! Please Login.")
            else:
                st.error("Username already exists!")

    elif menu == "Login":
        st.subheader("Login to Your Account")

        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            user = login(username, password)

            if user:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.success("Login Successful!")
                st.rerun()  # ✅ FIXED ISSUE
            else:
                st.error("Invalid Username or Password")

# ===============================
# AFTER LOGIN (DASHBOARD)
# ===============================
else:

    st.sidebar.success(f"Logged in as {st.session_state.username}")

    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()

    # Admin Dashboard
    if st.session_state.username == "admin":
        st.subheader("🔐 Admin Dashboard")
        
        cursor.execute("""
            SELECT username, news_text, result, confidence, timestamp 
            FROM history 
            ORDER BY timestamp DESC
        """)
        history = cursor.fetchall()
        
        if history:
            st.write("### User Detection History")
            for record in history:
                with st.expander(f"{record[0]} - {record[4]}"):
                    st.write(f"**Result:** {record[2]}")
                    st.write(f"**Confidence:** {record[3]:.2f}")
                    st.write(f"**News Text:** {record[1][:200]}...")
        else:
            st.info("No history available yet.")
    
    # Regular User Dashboard
    else:
        st.subheader("Enter News Article Below")

        news_text = st.text_area("Paste News Content Here")

        if st.button("Detect News"):

            if news_text.strip() == "":
                st.warning("Please enter some news text.")
            else:
                result, confidence = predict_news(news_text)
                result_text = "Fake News" if result == 1 else "Real News"
                
                cursor.execute(
                    "INSERT INTO history (username, news_text, result, confidence) VALUES (?, ?, ?, ?)",
                    (st.session_state.username, news_text, result_text, confidence)
                )
                conn.commit()

                if result == 1:
                    st.error("📰 Fake News Detected!")
                    st.markdown("""
                    <style>
                    @keyframes fall {
                        to { transform: translateY(100vh); }
                    }
                    .emoji-rain {
                        position: fixed;
                        top: -50px;
                        font-size: 30px;
                        animation: fall 3s linear infinite;
                        pointer-events: none;
                        z-index: 9999;
                    }
                    </style>
                    <div class="emoji-rain" style="left: 10%;">😢</div>
                    <div class="emoji-rain" style="left: 25%; animation-delay: 0.5s;">😞</div>
                    <div class="emoji-rain" style="left: 40%; animation-delay: 1s;">😔</div>
                    <div class="emoji-rain" style="left: 55%; animation-delay: 1.5s;">😟</div>
                    <div class="emoji-rain" style="left: 70%; animation-delay: 0.8s;">😥</div>
                    <div class="emoji-rain" style="left: 85%; animation-delay: 1.2s;">😭</div>
                    """, unsafe_allow_html=True)
                else:
                    st.success("📰 Real News Detected!")
                    st.balloons()

                st.info(f"Confidence Score: {confidence:.2f}")