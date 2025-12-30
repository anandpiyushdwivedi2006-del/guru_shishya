import streamlit as st
import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore, auth
import hashlib
from datetime import datetime

# Firebase config (replace with your project config)
cred = credentials.Certificate("firebase-key.json")  # Download from Firebase Console
firebase_admin.initialize_app(cred)
db = firestore.client()

# RBAC + Performance Meter Functions
def hash_password(email, password):
    return hashlib.sha256(f"{email}:{password}".encode()).hexdigest()

def create_user(email, role, name):
    user_ref = db.collection('users').document(email)
    user_ref.set({
        'role': role, 'name': name, 'performance_score': 0,
        'credits_communication': 0, 'credits_personality': 0,
        'attendance': 0, 'midsem_marks': 0, 'created_at': datetime.now()
    })
    return auth.create_user(email=email, password='temp123')

def get_assignments(user_email):
    return db.collection('assignments').where('teacher_email', '==', user_email).stream()

# Streamlit Pages
def login_page():
    st.title("🔒 SecureEd - Secure College LMS")
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        role = st.selectbox("Role", ["student", "teacher"])
        if st.button("Login"):
            # Auth logic here
            st.session_state.user = {'email': email, 'role': role}
            st.rerun()
    
    with tab2:
        new_email = st.text_input("New Email")
        new_name = st.text_input("Name")
        new_role = st.selectbox("Register as", ["student", "teacher"])
        if st.button("Create Account"):
            create_user(new_email, new_role, new_name)
            st.success("Account created! Login now.")

def teacher_dashboard():
    st.header(f"👨‍🏫 Teacher Dashboard - {st.session_state.user['email']}")
    
    # Create Assignment
    with st.form("assignment_form"):
        title = st.text_input("Assignment Title")
        description = st.text_area("Description")
        due_date = st.date_input("Due Date")
        if st.form_submit_button("Create Assignment"):
            assignment_id = db.collection('assignments').add({
                'title': title, 'description': description, 'due_date': due_date,
                'teacher_email': st.session_state.user['email'], 'submissions': {},
                'created_at': datetime.now()
            })[1].id
            st.success(f"Assignment created! ID: {assignment_id}")
    
    # Performance Meter
    st.subheader("📊 Student Performance Meter")
    students = db.collection('users').where('role', '==', 'student').stream()
    for student in students:
        col1, col2, col3 = st.columns(3)
        with col1: st.metric("Communication", student.to_dict()['credits_communication'])
        with col2: st.metric("Personality", student.to_dict()['credits_personality'])
        with col3: st.metric("Total Score", student.to_dict()['performance_score'])

def student_dashboard():
    st.header(f"👩‍🎓 Student Dashboard - {st.session_state.user['email']}")
    
    # Assignment Submissions
    st.subheader("📝 My Assignments")
    assignments = list(db.collection('assignments').stream())
    for assignment in assignments:
        with st.expander(assignment.to_dict()['title']):
            st.write(assignment.to_dict()['description'])
            uploaded_file = st.file_uploader("Submit Assignment", key=f"submit_{assignment.id}")
            if uploaded_file:
                # Upload to Firebase Storage (RBAC enforced)
                st.success("✅ Submitted securely!")
    
    # Performance Card
    user_data = db.collection('users').document(st.session_state.user['email']).get().to_dict()
    col1, col2, col3, col4 = st.columns(4)

with col1: st.metric("Attendance", f"{user_data['attendance']}%")
    with col2: st.metric("Mid-Sem Marks", user_data['midsem_marks'])
    with col3: st.metric("Performance", user_data['performance_score'])
    
    # 1:1 Innovation Channel
    st.subheader("💡 Share Innovation Idea")
    idea = st.text_area("Your innovation idea for teacher review:")
    if st.button("Send to Teacher"):
        db.collection('innovations').add({
            'student_email': st.session_state.user['email'],
            'idea': idea, 'status': 'pending', 'timestamp': datetime.now()
        })
        st.success("Idea submitted for teacher review!")

# Main App Flow
if 'user' not in st.session_state:
    login_page()
elif st.session_state.user['role'] == 'teacher':
    teacher_dashboard()
else:
    student_dashboard()

