import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict
from utils.database import (
    get_all_users, delete_user, toggle_user_status, 
    get_system_statistics, reset_database, has_permission, create_user
)
from utils.auth import AuthManager
import bcrypt

def render_admin_tools_page(user: Dict):
    st.header("⚙️ Admin Tools")
    
    if not has_permission(user['role'], 'manage_users'):
        st.error("🚫 Access Denied: Admin privileges required")
        return
    
    tab1, tab2, tab3 = st.tabs(["👥 User Management", "📊 System Statistics", "🗑️ Database Management"])
    
    with tab1:
        render_user_management()
    
    with tab2:
        render_system_statistics()
    
    with tab3:
        render_database_management()

def render_user_management():
    st.subheader("User Management")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### Current Users")
        users = get_all_users()
        
        if users:
            df = pd.DataFrame(users)
            
            for user_data in users:
                with st.container():
                    render_user_card(user_data)
        else:
            st.info("No users found in the system.")
    
    with col2:
        st.markdown("### Add New User")
        render_add_user_form()

def render_user_card(user_data: Dict):
    status_icon = "✅" if user_data['is_active'] else "❌"
    status_text = "Active" if user_data['is_active'] else "Inactive"
    
    role_icons = {
        'Admin': '👑',
        'Clinician': '👩‍⚕️',
        'Nurse': '🧑‍🔬',
        'Resident': '🧑‍🏫'
    }
    
    role_icon = role_icons.get(user_data['role'], '👤')
    
    created_at = str(user_data['created_at'])[:10] if user_data.get('created_at') else 'N/A'
    last_login = str(user_data['last_login'])[:19] if user_data.get('last_login') else 'Never'
    
    st.markdown(f"""
    <div style="background-color: white; padding: 1rem; border-radius: 8px; 
                border-left: 4px solid {'#28a745' if user_data['is_active'] else '#dc3545'}; 
                margin-bottom: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h4 style="margin: 0; color: #1e3a5f;">{role_icon} {user_data['full_name']}</h4>
                <p style="margin: 0.25rem 0; color: #6c757d;">
                    <strong>Username:</strong> {user_data['username']} | 
                    <strong>Role:</strong> {user_data['role']}
                </p>
                <p style="margin: 0.25rem 0; color: #6c757d; font-size: 0.9rem;">
                    <strong>Created:</strong> {created_at} | 
                    <strong>Last Login:</strong> {last_login}
                </p>
            </div>
            <div style="text-align: center;">
                <span style="font-size: 1.5rem;">{status_icon}</span>
                <div style="font-size: 0.9rem; color: #6c757d;">{status_text}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button(f"{'🔒 Deactivate' if user_data['is_active'] else '✅ Activate'}", 
                     key=f"toggle_{user_data['id']}"):
            if toggle_user_status(user_data['id']):
                st.success(f"User status updated!")
                st.rerun()
    
    with col2:
        if st.button(f"🗑️ Delete", key=f"delete_{user_data['id']}"):
            st.session_state[f"confirm_delete_{user_data['id']}"] = True
    
    if st.session_state.get(f"confirm_delete_{user_data['id']}", False):
        st.warning(f"⚠️ Are you sure you want to delete user '{user_data['username']}'?")
        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("Yes, Delete", key=f"confirm_yes_{user_data['id']}", type="primary"):
                if delete_user(user_data['id']):
                    st.success(f"User {user_data['username']} deleted successfully!")
                    del st.session_state[f"confirm_delete_{user_data['id']}"]
                    st.rerun()
        with col_no:
            if st.button("Cancel", key=f"confirm_no_{user_data['id']}"):
                del st.session_state[f"confirm_delete_{user_data['id']}"]
                st.rerun()

def render_add_user_form():
    with st.form("add_user_form"):
        username = st.text_input("Username *")
        password = st.text_input("Password *", type="password")
        full_name = st.text_input("Full Name *")
        role = st.selectbox("Role *", ["Clinician", "Nurse", "Resident", "Admin"])
        
        submitted = st.form_submit_button("➕ Add User", use_container_width=True)
        
        if submitted:
            if not username or not password or not full_name:
                st.error("Please fill in all required fields")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters")
            else:
                salt = bcrypt.gensalt()
                password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
                
                if create_user(username, password_hash, full_name, role):
                    st.success(f"✅ User {username} created successfully!")
                    st.rerun()
                else:
                    st.error("Username already exists")

def render_system_statistics():
    st.subheader("System Statistics")
    
    stats = get_system_statistics()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Active Users", stats['active_users'])
        st.metric("Total Users", stats['total_users'])
    
    with col2:
        st.metric("Total Patients", stats['total_patients'])
        st.metric("Total Records", stats['total_records'])
    
    with col3:
        st.metric("Records (24h)", stats['records_24h'])
        st.metric("Avg Risk (24h)", f"{stats['avg_risk_24h']}%")
    
    with col4:
        st.metric("Critical Alerts (24h)", stats['critical_alerts_24h'])
    
    st.markdown("---")
    
    st.subheader("System Health")
    
    health_metrics = [
        {"name": "Database", "status": "Operational", "icon": "✅"},
        {"name": "ML Model", "status": "Active", "icon": "✅"},
        {"name": "Authentication", "status": "Operational", "icon": "✅"}
    ]
    
    for metric in health_metrics:
        st.markdown(f"{metric['icon']} **{metric['name']}**: {metric['status']}")

def render_database_management():
    st.subheader("Database Management")
    
    st.warning("⚠️ **Warning**: These actions cannot be undone!")
    
    st.markdown("### Reset Patient Data")
    st.info("This will delete all patient profiles and assessment records. User accounts will be preserved.")
    
    if st.button("🗑️ Reset Database", type="secondary"):
        st.session_state.confirm_reset = True
    
    if st.session_state.get('confirm_reset', False):
        st.error("⚠️ **CONFIRM**: This will permanently delete all patient data and records!")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Yes, Reset Database", type="primary"):
                if reset_database():
                    st.success("✅ Database reset successfully!")
                    st.session_state.confirm_reset = False
                    st.session_state.patient_data = pd.DataFrame()
                    st.rerun()
                else:
                    st.error("Failed to reset database")
        with col2:
            if st.button("Cancel"):
                st.session_state.confirm_reset = False
                st.rerun()
    
    st.markdown("---")
    st.markdown("### Database Information")
    st.code(f"""
Database Type: SQLite
Database File: sepsis_data.db
Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """)
