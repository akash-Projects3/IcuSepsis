import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from typing import Dict
from utils.database import get_all_patients, has_permission

def render_comprehensive_dashboard(user: Dict):
    st.header("📊 Patient Dashboard")
    
    if not has_permission(user['role'], 'view_all_patients'):
        st.warning("You don't have permission to view all patients.")
        return
    
    patients = get_all_patients()
    
    if not patients:
        st.info("No patients available. Add patients to start monitoring.")
        return
    
    render_dashboard_overview(patients)
    
    st.markdown("---")
    
    render_risk_distribution(patients)
    
    st.markdown("---")
    
    render_all_patients_list(patients, user)

def render_dashboard_overview(patients: list):
    st.subheader("Overview")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    total = len(patients)
    critical = len([p for p in patients if p.get('latest_risk_category') == 'Critical'])
    high = len([p for p in patients if p.get('latest_risk_category') == 'High'])
    moderate = len([p for p in patients if p.get('latest_risk_category') == 'Moderate'])
    low = len([p for p in patients if p.get('latest_risk_category') == 'Low'])
    
    with col1:
        st.metric("Total Patients", total, help="Total number of registered patients")
    
    with col2:
        st.metric("🔴 Critical", critical, 
                 delta=f"{(critical/total*100):.1f}%" if total > 0 else "0%",
                 delta_color="inverse")
    
    with col3:
        st.metric("🟠 High Risk", high,
                 delta=f"{(high/total*100):.1f}%" if total > 0 else "0%",
                 delta_color="inverse")
    
    with col4:
        st.metric("🟡 Moderate", moderate,
                 delta=f"{(moderate/total*100):.1f}%" if total > 0 else "0%")
    
    with col5:
        st.metric("🟢 Low Risk", low,
                 delta=f"{(low/total*100):.1f}%" if total > 0 else "0%",
                 delta_color="normal")

def render_risk_distribution(patients: list):
    st.subheader("Risk Distribution")
    
    col1, col2 = st.columns(2)
    
    with col1:
        risk_counts = {}
        for p in patients:
            category = p.get('latest_risk_category', 'Unknown')
            risk_counts[category] = risk_counts.get(category, 0) + 1
        
        colors_map = {
            'Low': '#28a745',
            'Moderate': '#ffc107',
            'High': '#fd7e14',
            'Critical': '#dc3545',
            'Unknown': '#6c757d'
        }
        
        fig = go.Figure(data=[go.Pie(
            labels=list(risk_counts.keys()),
            values=list(risk_counts.values()),
            marker=dict(colors=[colors_map.get(k, '#6c757d') for k in risk_counts.keys()]),
            hole=.3
        )])
        
        fig.update_layout(
            title="Risk Category Distribution",
            height=300
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        avg_risk_scores = [p.get('latest_risk_score', 0) for p in patients if p.get('latest_risk_score')]
        
        if avg_risk_scores:
            fig = go.Figure(data=[go.Histogram(
                x=avg_risk_scores,
                nbinsx=20,
                marker_color='#2c5f8d'
            )])
            
            fig.update_layout(
                title="Risk Score Distribution",
                xaxis_title="Risk Score (%)",
                yaxis_title="Number of Patients",
                height=300
            )
            
            st.plotly_chart(fig, use_container_width=True)

def render_all_patients_list(patients: list, user: Dict):
    st.subheader("All Patients")
    
    filter_col1, filter_col2 = st.columns([2, 1])
    
    with filter_col1:
        search = st.text_input("🔍 Search by name or ID", placeholder="Type to search...")
    
    with filter_col2:
        risk_filter = st.multiselect(
            "Filter by Risk",
            options=['Critical', 'High', 'Moderate', 'Low', 'Unknown'],
            default=['Critical', 'High', 'Moderate', 'Low', 'Unknown']
        )
    
    filtered_patients = patients
    
    if search:
        filtered_patients = [p for p in filtered_patients 
                           if search.lower() in p['patient_name'].lower() 
                           or search.lower() in p['patient_id'].lower()]
    
    if risk_filter:
        filtered_patients = [p for p in filtered_patients 
                           if p.get('latest_risk_category', 'Unknown') in risk_filter]
    
    if not filtered_patients:
        st.info("No patients match the current filters.")
        return
    
    filtered_patients = sorted(
        filtered_patients,
        key=lambda x: (
            {'Critical': 0, 'High': 1, 'Moderate': 2, 'Low': 3, 'Unknown': 4}.get(
                x.get('latest_risk_category', 'Unknown'), 4
            ),
            -(x.get('latest_risk_score', 0))
        )
    )
    
    for patient in filtered_patients:
        render_patient_dashboard_card(patient, user)

def render_patient_dashboard_card(patient: Dict, user: Dict):
    risk_category = patient.get('latest_risk_category', 'Unknown')
    risk_score = patient.get('latest_risk_score', 0)
    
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
    
    pulse_animation = ""
    if risk_category in ['Critical', 'High']:
        pulse_animation = "animation: pulse 2s infinite;"
    
    st.markdown(f"""
    <div style="background-color: white; padding: 1.25rem; border-radius: 10px; 
                border-left: 6px solid {color}; margin-bottom: 1rem; 
                box-shadow: 0 3px 6px rgba(0,0,0,0.15); {pulse_animation}">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="flex: 1;">
                <h3 style="margin: 0; color: #1e3a5f; font-size: 1.3rem;">{icon} {patient['patient_name']}</h3>
                <div style="margin: 0.5rem 0;">
                    <span style="background-color: #e9ecef; padding: 0.25rem 0.5rem; border-radius: 4px; 
                                 margin-right: 0.5rem; font-size: 0.9rem;">
                        <strong>ID:</strong> {patient['patient_id']}
                    </span>
                    <span style="background-color: #e9ecef; padding: 0.25rem 0.5rem; border-radius: 4px; 
                                 margin-right: 0.5rem; font-size: 0.9rem;">
                        <strong>Age:</strong> {patient['age']}
                    </span>
                    <span style="background-color: #e9ecef; padding: 0.25rem 0.5rem; border-radius: 4px; 
                                 font-size: 0.9rem;">
                        <strong>Gender:</strong> {patient['gender']}
                    </span>
                </div>
                <p style="margin: 0.5rem 0; color: #6c757d; font-size: 0.95rem;">
                    <strong>Total Assessments:</strong> {patient.get('record_count', 0)} | 
                    <strong>Last Assessment:</strong> {patient.get('last_assessment', 'Never')[:19] if patient.get('last_assessment') else 'Never'}
                </p>
            </div>
            <div style="text-align: center; min-width: 140px; 
                        background: linear-gradient(135deg, {color}22 0%, {color}44 100%);
                        padding: 1rem; border-radius: 8px;">
                <div style="font-size: 2.5rem; font-weight: bold; color: {color};">
                    {risk_score:.0f}%
                </div>
                <div style="color: {color}; font-weight: 700; font-size: 1.1rem; margin-top: 0.25rem;">
                    {risk_category} Risk
                </div>
            </div>
        </div>
    </div>
    
    <style>
    @keyframes pulse {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.95; transform: scale(1.005); }}
    }}
    </style>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        if st.button(f"📊 View Trends", key=f"trends_{patient['patient_id']}", use_container_width=True):
            st.session_state.selected_patient = patient['patient_id']
            st.session_state.page = "Patient Trends"
            st.rerun()
    
    with col2:
        if st.button(f"📝 Record Vitals", key=f"record_{patient['patient_id']}", use_container_width=True):
            if has_permission(user['role'], 'record_vitals'):
                st.session_state.selected_patient = patient['patient_id']
                st.session_state.page = "Record Vitals"
                st.rerun()
    
    with col3:
        if st.button(f"📋 Full Details", key=f"details_{patient['patient_id']}", use_container_width=True):
            st.session_state.selected_patient = patient['patient_id']
            st.session_state.page = "Patient Details"
            st.rerun()
    
    st.markdown("---")
