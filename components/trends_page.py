import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from typing import Dict
from utils.database import get_records_for_patient, get_patient

def render_trends_page(patient_id: str, user: Dict):
    st.header(f"📈 Patient Trends")
    
    patient = get_patient(patient_id)
    records_df = get_records_for_patient(patient_id)
    
    if not patient:
        st.error("Patient not found.")
        return
    
    if records_df.empty:
        st.warning(f"No assessment data available for patient {patient['patient_name']} ({patient_id})")
        return
    
    render_patient_header(patient, records_df)
    
    st.markdown("---")
    
    render_risk_score_trend(records_df)
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        render_vital_signs_trends(records_df)
    
    with col2:
        render_lab_values_trends(records_df)
    
    st.markdown("---")
    
    render_detailed_records_table(records_df)

def render_patient_header(patient: Dict, records_df: pd.DataFrame):
    latest_record = records_df.iloc[-1]
    risk_score = latest_record['risk_score']
    risk_category = latest_record['risk_category']
    
    risk_colors = {
        'Low': '#28a745',
        'Moderate': '#ffc107',
        'High': '#fd7e14',
        'Critical': '#dc3545',
        'Unknown': '#6c757d'
    }
    
    color = risk_colors.get(risk_category, '#6c757d')
    
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    
    with col1:
        st.markdown(f"""
        <div style="background-color: white; padding: 1rem; border-radius: 8px; 
                    border-left: 4px solid {color};">
            <h3 style="margin: 0; color: #1e3a5f;">{patient['patient_name']}</h3>
            <p style="margin: 0.25rem 0; color: #6c757d;">
                <strong>ID:</strong> {patient['patient_id']} | 
                <strong>Age:</strong> {patient['age']} | 
                <strong>Gender:</strong> {patient['gender']}
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.metric("Total Assessments", len(records_df))
    
    with col3:
        st.metric("Current Risk", f"{risk_score:.0f}%")
    
    with col4:
        st.metric("Risk Category", risk_category)

def render_risk_score_trend(records_df: pd.DataFrame):
    st.subheader("Risk Score Over Time")
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=records_df['timestamp'],
        y=records_df['risk_score'],
        mode='lines+markers',
        name='Risk Score',
        line=dict(color='#2c5f8d', width=3),
        marker=dict(size=8, color=records_df['risk_score'], 
                   colorscale=[[0, '#28a745'], [0.25, '#ffc107'], 
                             [0.5, '#fd7e14'], [1, '#dc3545']],
                   showscale=True,
                   colorbar=dict(title="Risk %"))
    ))
    
    fig.add_hline(y=25, line_dash="dot", line_color="green", 
                 annotation_text="Low", annotation_position="right")
    fig.add_hline(y=50, line_dash="dot", line_color="orange", 
                 annotation_text="Moderate", annotation_position="right")
    fig.add_hline(y=75, line_dash="dot", line_color="red", 
                 annotation_text="High", annotation_position="right")
    
    fig.add_hrect(y0=75, y1=100, fillcolor="red", opacity=0.1, line_width=0)
    fig.add_hrect(y0=50, y1=75, fillcolor="orange", opacity=0.1, line_width=0)
    fig.add_hrect(y0=25, y1=50, fillcolor="yellow", opacity=0.1, line_width=0)
    fig.add_hrect(y0=0, y1=25, fillcolor="green", opacity=0.1, line_width=0)
    
    fig.update_layout(
        xaxis_title="Time",
        yaxis_title="Risk Score (%)",
        yaxis=dict(range=[0, 100]),
        height=400,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)

def render_vital_signs_trends(records_df: pd.DataFrame):
    st.subheader("Vital Signs Trends")
    
    vital_sign = st.selectbox(
        "Select Vital Sign",
        ['Temperature', 'Heart Rate', 'Respiratory Rate', 'Systolic BP', 'Diastolic BP'],
        key="vital_sign_selector"
    )
    
    vital_mapping = {
        'Temperature': ('temperature', '°C', 36.1, 37.2),
        'Heart Rate': ('heart_rate', 'bpm', 60, 100),
        'Respiratory Rate': ('respiratory_rate', '/min', 12, 20),
        'Systolic BP': ('systolic_bp', 'mmHg', 90, 140),
        'Diastolic BP': ('diastolic_bp', 'mmHg', 60, 90)
    }
    
    column, unit, normal_low, normal_high = vital_mapping[vital_sign]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=records_df['timestamp'],
        y=records_df[column],
        mode='lines+markers',
        name=vital_sign,
        line=dict(color='#2c5f8d', width=2),
        marker=dict(size=6)
    ))
    
    fig.add_hline(y=normal_low, line_dash="dash", line_color="green",
                 annotation_text=f"Normal Low: {normal_low}", 
                 annotation_position="right")
    fig.add_hline(y=normal_high, line_dash="dash", line_color="green",
                 annotation_text=f"Normal High: {normal_high}", 
                 annotation_position="right")
    
    fig.add_hrect(y0=normal_low, y1=normal_high, fillcolor="green", 
                 opacity=0.1, line_width=0)
    
    fig.update_layout(
        title=f"{vital_sign} Trend",
        xaxis_title="Time",
        yaxis_title=f"{vital_sign} ({unit})",
        height=350,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)

def render_lab_values_trends(records_df: pd.DataFrame):
    st.subheader("Laboratory Values Trends")
    
    lab_value = st.selectbox(
        "Select Lab Value",
        ['WBC Count', 'Lactate'],
        key="lab_value_selector"
    )
    
    lab_mapping = {
        'WBC Count': ('wbc_count', '×10³/μL', 4.5, 11.0),
        'Lactate': ('lactate', 'mmol/L', 0.5, 2.2)
    }
    
    column, unit, normal_low, normal_high = lab_mapping[lab_value]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=records_df['timestamp'],
        y=records_df[column],
        mode='lines+markers',
        name=lab_value,
        line=dict(color='#fd7e14', width=2),
        marker=dict(size=6)
    ))
    
    fig.add_hline(y=normal_low, line_dash="dash", line_color="green",
                 annotation_text=f"Normal Low: {normal_low}", 
                 annotation_position="right")
    fig.add_hline(y=normal_high, line_dash="dash", line_color="green",
                 annotation_text=f"Normal High: {normal_high}", 
                 annotation_position="right")
    
    fig.add_hrect(y0=normal_low, y1=normal_high, fillcolor="green", 
                 opacity=0.1, line_width=0)
    
    fig.update_layout(
        title=f"{lab_value} Trend",
        xaxis_title="Time",
        yaxis_title=f"{lab_value} ({unit})",
        height=350,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)

def render_detailed_records_table(records_df: pd.DataFrame):
    st.subheader("Detailed Assessment Records")
    
    display_df = records_df[[
        'timestamp', 'temperature', 'heart_rate', 'respiratory_rate',
        'systolic_bp', 'diastolic_bp', 'wbc_count', 'lactate', 
        'risk_score', 'risk_category'
    ]].copy()
    
    display_df['timestamp'] = display_df['timestamp'].apply(lambda x: x.strftime('%Y-%m-%d %H:%M:%S') if hasattr(x, 'strftime') else str(x))
    display_df = display_df.sort_values(by='timestamp', ascending=False)
    
    display_df.columns = [
        'Time', 'Temp (°C)', 'HR (bpm)', 'RR (/min)',
        'SBP (mmHg)', 'DBP (mmHg)', 'WBC (×10³/μL)', 'Lactate (mmol/L)',
        'Risk Score (%)', 'Risk Category'
    ]
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    csv_data = display_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Trend Data (CSV)",
        data=csv_data,
        file_name=f"patient_trends_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )
