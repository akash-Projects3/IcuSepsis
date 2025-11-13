import streamlit as st
import bcrypt
from datetime import datetime
from typing import Optional, Dict
from utils.database import (
    create_user, 
    get_user_by_username, 
    update_user_last_login
)

class AuthManager:
    def __init__(self):
        pass
    
    def _hash_password(self, password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def register_user(self, username: str, password: str, full_name: str, role: str = "Clinician") -> tuple[bool, str]:
        if len(password) < 6:
            return False, "Password must be at least 6 characters"
        
        password_hash = self._hash_password(password)
        success = create_user(username, password_hash, full_name, role)
        
        if success:
            return True, "Registration successful"
        else:
            return False, "Username already exists"
    
    def authenticate(self, username: str, password: str) -> tuple[bool, Optional[Dict]]:
        user_data = get_user_by_username(username)
        
        if not user_data:
            return False, None
        
        password_hash = user_data["password_hash"].encode('utf-8')
        
        if bcrypt.checkpw(password.encode('utf-8'), password_hash):
            update_user_last_login(username)
            
            return True, {
                "id": user_data["id"],
                "username": username,
                "full_name": user_data["full_name"],
                "role": user_data["role"]
            }
        
        return False, None
    
    def is_authenticated(self) -> bool:
        return st.session_state.get('authenticated', False)
    
    def get_current_user(self) -> Optional[Dict]:
        return st.session_state.get('user', None)
    
    def logout(self):
        st.session_state.authenticated = False
        st.session_state.user = None
        if 'patient_data' in st.session_state:
            del st.session_state.patient_data
        if 'current_patient_id' in st.session_state:
            del st.session_state.current_patient_id
        if 'sepsis_model' in st.session_state:
            del st.session_state.sepsis_model


def render_login_page():
    st.markdown("""
        <style>
        .login-container {
            max-width: 500px;
            margin: 0 auto;
            padding: 2rem;
        }
        .login-header {
            text-align: center;
            color: #1e3a5f;
            margin-bottom: 2rem;
        }
        .medical-icon {
            font-size: 4rem;
            text-align: center;
            margin-bottom: 1rem;
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="medical-icon">🏥</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="login-header">ICU Sepsis Risk Prediction System</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #666; margin-bottom: 2rem;">Secure Clinical Access Portal</p>', unsafe_allow_html=True)
    
    auth_manager = AuthManager()
    
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        st.subheader("Healthcare Professional Login")
        
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submit = st.form_submit_button("Login", type="primary", use_container_width=True)
            
            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    success, user_data = auth_manager.authenticate(username, password)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.user = user_data
                        st.success(f"Welcome back, {user_data['full_name']}!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password")
        
        st.info("💡 Demo credentials - Username: `demo` | Password: `demo123`")
    
    with tab2:
        st.subheader("Register New Account")
        
        with st.form("register_form"):
            new_username = st.text_input("Username", placeholder="Choose a username")
            new_full_name = st.text_input("Full Name", placeholder="Dr. Jane Smith")
            new_role = st.selectbox("Role", ["Clinician", "Nurse", "Resident", "Admin"])
            new_password = st.text_input("Password", type="password", placeholder="Minimum 6 characters")
            new_password_confirm = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
            register = st.form_submit_button("Register", type="primary", use_container_width=True)
            
            if register:
                if not all([new_username, new_full_name, new_password, new_password_confirm]):
                    st.error("Please fill in all fields")
                elif new_password != new_password_confirm:
                    st.error("Passwords do not match")
                else:
                    success, message = auth_manager.register_user(
                        new_username, new_password, new_full_name, new_role
                    )
                    if success:
                        st.success(message + " - You can now login!")
                    else:
                        st.error(message)
    
    st.markdown("---")
    st.markdown("""
    <p style="text-align: center; color: #999; font-size: 0.85rem;">
    ⚠️ MEDICAL DISCLAIMER: This application is for educational and research purposes only.<br>
    Not a substitute for professional medical judgment.
    </p>
    """, unsafe_allow_html=True)


def create_demo_user():
    """Create demo user if it doesn't exist."""
    auth_manager = AuthManager()
    existing_user = get_user_by_username("demo")
    if not existing_user:
        auth_manager.register_user("demo", "demo123", "Dr. Demo User", "Clinician")
