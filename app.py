import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from typing import Dict
import time

# Import custom modules
from models.sepsis_model import SepsisPredictor
from utils.data_processing import validate_patient_data, normalize_vitals
from utils.risk_calculator import calculate_risk_score, get_risk_category
from components.patient_input import render_patient_input_form
from components.dashboard import render_patient_dashboard
from components.alerts import render_alert_system
from components.patient_management import render_patient_management_page, render_patient_selector
from components.admin_tools import render_admin_tools_page
from components.comprehensive_dashboard import render_comprehensive_dashboard
from components.risk_result import render_risk_result_page
from components.trends_page import render_trends_page
from utils.auth import AuthManager, render_login_page, create_demo_user
from utils.database import (
    init_database, 
    insert_patient_record, 
    get_all_patient_records_for_user,
    get_patient_count,
    get_total_record_count,
    has_permission,
    get_patient,
    create_patient,
    get_all_patients
)

# Page configuration
st.set_page_config(
    page_title="ICU Sepsis Risk Monitor",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for medical-themed styling
st.markdown("""
<style>
    /* Main container styling */
    .main {
        background-color: #f0f4f8;
    }
    
    /* Header styling */
    h1, h2, h3 {
        color: #1e3a5f;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    
    /* Medical card styling */
    .stMetric {
        background-color: white;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #2c5f8d;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Alert styling */
    .element-container .stAlert {
        border-radius: 8px;
        border-left: 4px solid;
    }
    
    /* Button styling */
    .stButton>button {
        border-radius: 6px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(44, 95, 141, 0.3);
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #e3eaf2;
    }
    
    /* Input field styling */
    .stTextInput>div>div>input, .stNumberInput>div>div>input {
        border-radius: 6px;
        border: 2px solid #d1dce6;
    }
    
    .stTextInput>div>div>input:focus, .stNumberInput>div>div>input:focus {
        border-color: #2c5f8d;
        box-shadow: 0 0 0 2px rgba(44, 95, 141, 0.1);
    }
    
    /* User info badge */
    .user-badge {
        background: linear-gradient(135deg, #2c5f8d 0%, #4a7ba7 100%);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        display: inline-block;
        margin: 0.5rem 0;
        font-weight: 600;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    /* Critical alert enhancement */
    .stAlert[data-baseweb="notification"] {
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.9; }
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'patient_data' not in st.session_state:
    st.session_state.patient_data = pd.DataFrame()
if 'current_patient_id' not in st.session_state:
    st.session_state.current_patient_id = None
if 'selected_patient' not in st.session_state:
    st.session_state.selected_patient = None
if 'page' not in st.session_state:
    st.session_state.page = "Dashboard"
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'db_initialized' not in st.session_state:
    st.session_state.db_initialized = False

# Initialize sepsis model (lazy loading to avoid conflicts)
if 'sepsis_model' not in st.session_state:
    st.session_state.sepsis_model = SepsisPredictor()

# Initialize database and create demo user on first run
if not st.session_state.db_initialized:
    try:
        init_database()
        create_demo_user()
        st.session_state.db_initialized = True
    except Exception as e:
        st.error(f"Database initialization error: {e}")

def load_patient_data_from_db(user_id: int):
    """Load patient data from database for the current user."""
    try:
        df = get_all_patient_records_for_user(user_id)
        return df
    except Exception as e:
        st.error(f"Error loading patient data: {e}")
        return pd.DataFrame()

def main():
    auth_manager = AuthManager()
    
    # Check authentication
    if not auth_manager.is_authenticated():
        render_login_page()
        return
    
    # Get current user and ensure it exists
    user = auth_manager.get_current_user()
    
    if not user:
        st.error("User session error. Please log in again.")
        auth_manager.logout()
        st.rerun()
        return
    
    # Load patient data from database on first access
    if 'patient_data' not in st.session_state or st.session_state.patient_data.empty:
        st.session_state.patient_data = load_patient_data_from_db(user['id'])
    
    role_icons = {
        'Admin': '👑',
        'Clinician': '👩‍⚕️',
        'Nurse': '🧑‍🔬',
        'Resident': '🧑‍🏫'
    }
    
    role_icon = role_icons.get(user['role'], '👤')
    
    st.sidebar.markdown(f"""
    <div class="user-badge">
        {role_icon} {user['full_name']}<br>
        <small>{user['role']}</small>
    </div>
    """, unsafe_allow_html=True)
    
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        auth_manager.logout()
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # Medical disclaimer
    st.markdown("""
    ⚠️ **MEDICAL DISCLAIMER**: This application is for educational and research purposes only. 
    It should not be used as a substitute for professional medical judgment or diagnosis. 
    Always consult qualified healthcare professionals for patient care decisions.
    """)
    
    st.title("🏥 ICU Sepsis Risk Prediction System")
    st.markdown("Real-time patient monitoring and sepsis risk assessment")
    
    # Role-based navigation
    st.sidebar.title("Navigation")
    
    available_pages = get_available_pages(user['role'])
    
    if 'page' not in st.session_state or st.session_state.page not in available_pages:
        st.session_state.page = available_pages[0]
    
    page = st.sidebar.radio(
        "Select Page",
        available_pages,
        index=available_pages.index(st.session_state.page) if st.session_state.page in available_pages else 0
    )
    
    st.session_state.page = page
    
    # Render selected page
    if page == "Dashboard":
        render_comprehensive_dashboard(user)
    elif page == "Patient Management":
        render_patient_management_page(user)
    elif page == "Record Vitals":
        render_record_vitals_page(user)
    elif page == "Patient Trends":
        render_patient_trends_page(user)
    elif page == "Historical Analysis":
        render_historical_page()
    elif page == "Admin Tools":
        render_admin_tools_page(user)
    elif page == "System Status":
        render_system_status_page()

def get_available_pages(role: str) -> list:
    """Get available pages based on user role."""
    base_pages = ["Dashboard"]
    
    if role == "Admin":
        return base_pages + ["Patient Management", "Record Vitals", "Patient Trends", 
                            "Historical Analysis", "Admin Tools", "System Status"]
    elif role == "Clinician":
        return base_pages + ["Patient Management", "Record Vitals", "Patient Trends", 
                            "Historical Analysis", "System Status"]
    elif role == "Nurse":
        return base_pages + ["Record Vitals", "Patient Trends", "System Status"]
    elif role == "Resident":
        return base_pages + ["Patient Trends", "Historical Analysis"]
    else:
        return base_pages

def render_record_vitals_page(user: Dict):
    st.header("📝 Record Patient Vital Signs")
    
    if not has_permission(user['role'], 'record_vitals'):
        st.error("🚫 Access Denied: You don't have permission to record vitals")
        return
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Select Patient")
        patient_id = render_patient_selector(user)
        
        if patient_id:
            patient = get_patient(patient_id)
            if patient:
                st.info(f"Recording vitals for: **{patient['patient_name']}** (ID: {patient_id})")
                
                st.session_state.current_patient_id = patient_id
                
                # Render patient input form
                patient_data = render_patient_input_form()
                
                if patient_data and st.button("💾 Submit Vital Signs", type="primary", use_container_width=True):
                    # Validate data
                    validation_result = validate_patient_data(patient_data)
                    
                    if validation_result['valid']:
                        # Add timestamp and patient ID
                        patient_data['timestamp'] = datetime.now()
                        patient_data['patient_id'] = patient_id
                        
                        # Get patient age and gender from patients table
                        patient_data['age'] = patient['age']
                        patient_data['gender'] = patient['gender']
                        
                        # Calculate risk score
                        risk_score = st.session_state.sepsis_model.predict_risk(patient_data)
                        patient_data['risk_score'] = risk_score
                        patient_data['risk_category'] = get_risk_category(risk_score)
                        
                        # Save to database
                        try:
                            insert_patient_record(patient_data, user['id'])
                            
                            # Update session state
                            st.session_state.patient_data = load_patient_data_from_db(user['id'])
                            
                            st.success(f"✅ Vital signs recorded successfully! Risk Score: {risk_score:.1f}%")
                            
                            # Show immediate risk assessment
                            render_risk_result_page(patient_data)
                            
                        except Exception as e:
                            st.error(f"Error saving patient data: {e}")
                            return
                    else:
                        st.error("❌ Data validation failed:")
                        for error in validation_result['errors']:
                            st.error(f"• {error}")
    
    with col2:
        st.subheader("Quick Reference")
        st.markdown("""
        **Normal Vital Sign Ranges:**
        - Temperature: 36.1-37.2°C
        - Heart Rate: 60-100 bpm
        - Respiratory Rate: 12-20 breaths/min
        - Systolic BP: 90-140 mmHg
        - Diastolic BP: 60-90 mmHg
        - WBC Count: 4.5-11.0 × 10³/μL
        - Lactate: 0.5-2.2 mmol/L
        """)

def render_patient_trends_page(user: Dict):
    st.header("📈 Patient Trends")
    
    if not has_permission(user['role'], 'view_patient'):
        st.error("🚫 Access Denied: You don't have permission to view patient trends")
        return
    
    if st.session_state.selected_patient:
        patient_id = st.session_state.selected_patient
    else:
        patient_id = render_patient_selector(user)
    
    if patient_id:
        render_trends_page(patient_id, user)

def render_immediate_risk_assessment(patient_data):
    st.subheader("🎯 Immediate Risk Assessment")
    
    col1, col2, col3 = st.columns(3)
    
    risk_score = patient_data['risk_score']
    risk_category = patient_data['risk_category']
    
    with col1:
        # Risk score gauge
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = risk_score,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Sepsis Risk Score"},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 25], 'color': "lightgreen"},
                    {'range': [25, 50], 'color': "yellow"},
                    {'range': [50, 75], 'color': "orange"},
                    {'range': [75, 100], 'color': "red"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 75
                }
            }
        ))
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.metric("Risk Category", risk_category)
        st.metric("Patient ID", patient_data['patient_id'])
        st.metric("Assessment Time", patient_data['timestamp'].strftime("%H:%M:%S"))
    
    with col3:
        # Alert system
        render_alert_system(patient_data)

def render_dashboard_page():
    st.header("📊 Patient Risk Dashboard")
    
    if st.session_state.patient_data.empty:
        st.warning("No patient data available. Please input patient data first.")
        return
    
    # Patient selector
    patients = st.session_state.patient_data['patient_id'].unique()
    selected_patient = st.selectbox("Select Patient", patients)
    
    if selected_patient:
        patient_records = st.session_state.patient_data[
            st.session_state.patient_data['patient_id'] == selected_patient
        ].sort_values('timestamp')
        
        render_patient_dashboard(patient_records)

def render_historical_page():
    st.header("📈 Historical Risk Analysis")
    
    if st.session_state.patient_data.empty:
        st.warning("No historical data available.")
        return
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        # Filters
        st.subheader("Filters")
        patients = st.multiselect(
            "Select Patients",
            st.session_state.patient_data['patient_id'].unique(),
            default=st.session_state.patient_data['patient_id'].unique()
        )
        
        time_range = st.slider(
            "Time Range (hours)",
            min_value=1,
            max_value=24,
            value=12
        )
    
    with col1:
        if patients:
            # Filter data
            filtered_data = st.session_state.patient_data[
                st.session_state.patient_data['patient_id'].isin(patients)
            ]
            
            # Time series plot
            fig = px.line(
                filtered_data,
                x='timestamp',
                y='risk_score',
                color='patient_id',
                title='Risk Score Trends Over Time'
            )
            fig.add_hline(y=75, line_dash="dash", line_color="red", 
                         annotation_text="High Risk Threshold")
            st.plotly_chart(fig, use_container_width=True)
            
            # Risk distribution
            fig2 = px.histogram(
                filtered_data,
                x='risk_category',
                title='Risk Category Distribution'
            )
            st.plotly_chart(fig2, use_container_width=True)

def render_system_status_page():
    st.header("⚙️ System Status")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Model Information")
        st.info(f"Model Type: {st.session_state.sepsis_model.model_type}")
        st.info(f"Model Status: {'Active' if st.session_state.sepsis_model.is_loaded else 'Not Loaded'}")
        
        # Get stats from database
        user = st.session_state.user
        if user:
            total_patients = get_patient_count(user['id'])
            total_records = get_total_record_count(user['id'])
            st.info(f"Total Patients Monitored: {total_patients}")
            st.info(f"Total Records: {total_records}")
    
    with col2:
        st.subheader("Data Quality")
        if not st.session_state.patient_data.empty:
            # Calculate data quality metrics
            complete_records = st.session_state.patient_data.dropna().shape[0]
            total_records = st.session_state.patient_data.shape[0]
            completeness = (complete_records / total_records) * 100 if total_records > 0 else 0
            
            st.metric("Data Completeness", f"{completeness:.1f}%")
            st.metric("Recent Records (Last Hour)", 
                     len(st.session_state.patient_data[
                         st.session_state.patient_data['timestamp'] > 
                         datetime.now() - timedelta(hours=1)
                     ]))
        else:
            st.warning("No data available for quality analysis")
    
    # Data export
    st.subheader("Data Export")
    if not st.session_state.patient_data.empty:
        csv_data = st.session_state.patient_data.to_csv(index=False)
        st.download_button(
            label="📥 Download Patient Data (CSV)",
            data=csv_data,
            file_name=f"sepsis_monitoring_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

if __name__ == "__main__":
    main()
