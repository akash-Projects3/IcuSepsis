import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, Optional
from utils.database import create_patient, get_patient, get_all_patients, update_patient, has_permission

def render_patient_management_page(user: Dict):
    st.header("👥 Patient Management")
    
    if not has_permission(user['role'], 'add_patient'):
        st.warning("You don't have permission to manage patients.")
        return
    
    tab1, tab2 = st.tabs(["➕ Add New Patient", "📋 Patient List"])
    
    with tab1:
        render_add_patient_form(user)
    
    with tab2:
        render_patient_list(user)

def render_add_patient_form(user: Dict):
    st.subheader("Add New Patient")
    
    col1, col2 = st.columns(2)
    
    with col1:
        patient_id = st.text_input(
            "Patient ID *",
            placeholder="e.g., ICU-2024-001",
            help="Unique identifier for the patient"
        )
        
        patient_name = st.text_input(
            "Patient Name *",
            placeholder="Enter full name"
        )
    
    with col2:
        age = st.number_input(
            "Age (years) *",
            min_value=0,
            max_value=120,
            value=65,
            step=1
        )
        
        gender = st.selectbox(
            "Gender *",
            options=["Male", "Female", "Other"]
        )
    
    if st.button("➕ Add Patient", type="primary", use_container_width=True):
        if not patient_id or not patient_name:
            st.error("Please fill in all required fields (marked with *)")
            return
        
        success = create_patient(
            patient_id=patient_id,
            patient_name=patient_name,
            age=age,
            gender=gender,
            created_by=user['id']
        )
        
        if success:
            st.success(f"✅ Patient {patient_name} (ID: {patient_id}) added successfully!")
            st.rerun()
        else:
            st.error(f"❌ Patient ID {patient_id} already exists. Please use a different ID.")

def render_patient_list(user: Dict):
    st.subheader("All Patients")
    
    if st.session_state.get('edit_patient'):
        render_edit_patient_form(user)
        return
    
    patients = get_all_patients()
    
    if not patients:
        st.info("No patients registered yet. Add a new patient to get started.")
        return
    
    df = pd.DataFrame(patients)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Patients", len(patients))
    with col2:
        critical_count = len([p for p in patients if p.get('latest_risk_category') == 'Critical'])
        st.metric("Critical Risk", critical_count)
    with col3:
        high_count = len([p for p in patients if p.get('latest_risk_category') == 'High'])
        st.metric("High Risk", high_count)
    
    st.markdown("---")
    
    for patient in patients:
        with st.container():
            render_patient_card(patient, user)

def render_patient_card(patient: Dict, user: Dict):
    risk_category = patient.get('latest_risk_category', 'Unknown')
    risk_score = patient.get('latest_risk_score')
    
    if risk_score is None:
        risk_score = 0
        risk_category = 'Unknown'
    
    risk_colors = {
        'Low': '#28a745',
        'Moderate': '#ffc107',
        'High': '#fd7e14',
        'Critical': '#dc3545',
        'Unknown': '#6c757d'
    }
    
    risk_icons = {
        'Low': '🟢',
        'Moderate': '🟡',
        'High': '🟠',
        'Critical': '🔴',
        'Unknown': '⚪'
    }
    
    color = risk_colors.get(risk_category, '#6c757d')
    icon = risk_icons.get(risk_category, '⚪')
    
    st.markdown(f"""
    <div style="background-color: white; padding: 1rem; border-radius: 8px; 
                border-left: 4px solid {color}; margin-bottom: 1rem; 
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h3 style="margin: 0; color: #1e3a5f;">{icon} {patient['patient_name']}</h3>
                <p style="margin: 0.25rem 0; color: #6c757d;">
                    <strong>ID:</strong> {patient['patient_id']} | 
                    <strong>Age:</strong> {patient['age']} | 
                    <strong>Gender:</strong> {patient['gender']}
                </p>
                <p style="margin: 0.25rem 0; color: #6c757d;">
                    <strong>Assessments:</strong> {patient.get('record_count', 0)} | 
                    <strong>Last:</strong> {patient.get('last_assessment', 'Never')[:19] if patient.get('last_assessment') else 'Never'}
                </p>
            </div>
            <div style="text-align: center; min-width: 120px;">
                <div style="font-size: 2rem; font-weight: bold; color: {color};">
                    {risk_score:.0f}%
                </div>
                <div style="color: {color}; font-weight: 600;">
                    {risk_category}
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button(f"📊 View Details", key=f"view_{patient['patient_id']}"):
            st.session_state.selected_patient = patient['patient_id']
            st.session_state.page = "Patient Details"
            st.rerun()
    with col2:
        if has_permission(user['role'], 'update_patient'):
            if st.button(f"✏️ Edit", key=f"edit_{patient['patient_id']}"):
                st.session_state.edit_patient = patient['patient_id']
                st.rerun()

def render_edit_patient_form(user: Dict):
    st.subheader("✏️ Edit Patient")
    
    patient_id = st.session_state.edit_patient
    patient = get_patient(patient_id)
    
    if not patient:
        st.error("Patient not found")
        if st.button("← Back to List", key="edit_back_btn"):
            del st.session_state.edit_patient
            st.rerun()
        return
    
    st.info(f"Editing: **{patient['patient_name']}** (ID: {patient_id})")
    
    col1, col2 = st.columns(2)
    
    with col1:
        new_name = st.text_input(
            "Patient Name *",
            value=patient['patient_name'],
            placeholder="Enter full name",
            key=f"edit_name_{patient_id}"
        )
    
    with col2:
        new_age = st.number_input(
            "Age (years) *",
            min_value=0,
            max_value=120,
            value=patient['age'],
            step=1,
            key=f"edit_age_{patient_id}"
        )
    
    new_gender = st.selectbox(
        "Gender *",
        options=["Male", "Female", "Other"],
        index=["Male", "Female", "Other"].index(patient['gender']) if patient['gender'] in ["Male", "Female", "Other"] else 0,
        key=f"edit_gender_{patient_id}"
    )
    
    col_save, col_cancel = st.columns(2)
    
    with col_save:
        if st.button("💾 Save Changes", type="primary", use_container_width=True, key=f"edit_save_{patient_id}"):
            if not new_name:
                st.error("Patient name is required")
            else:
                success = update_patient(
                    patient_id=patient_id,
                    patient_name=new_name,
                    age=new_age,
                    gender=new_gender
                )
                
                if success:
                    st.success(f"✅ Patient {new_name} updated successfully!")
                    del st.session_state.edit_patient
                    st.rerun()
                else:
                    st.error("Failed to update patient")
    
    with col_cancel:
        if st.button("❌ Cancel", use_container_width=True, key=f"edit_cancel_{patient_id}"):
            del st.session_state.edit_patient
            st.rerun()

def render_patient_selector(user: Dict) -> Optional[str]:
    patients = get_all_patients()
    
    if not patients:
        st.warning("No patients available. Please add a patient first.")
        return None
    
    patient_options = {f"{p['patient_name']} ({p['patient_id']})": p['patient_id'] 
                       for p in patients}
    
    selected = st.selectbox(
        "Select Patient",
        options=list(patient_options.keys())
    )
    
    return patient_options[selected] if selected else None
