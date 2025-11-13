import streamlit as st
import plotly.graph_objects as go
from typing import Dict
from datetime import datetime
from utils.risk_calculator import get_risk_category

def render_risk_result_page(patient_data: Dict):
    st.header("🎯 Risk Assessment Result")
    
    if not patient_data:
        st.warning("No risk assessment data available.")
        return
    
    render_risk_score_display(patient_data)
    
    st.markdown("---")
    
    render_clinical_recommendations(patient_data)
    
    st.markdown("---")
    
    render_vital_signs_summary(patient_data)

def render_risk_score_display(patient_data: Dict):
    risk_score = patient_data.get('risk_score', 0)
    risk_category = patient_data.get('risk_category', 'Unknown')
    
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
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=risk_score,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Sepsis Risk Score", 'font': {'size': 24}},
            number={'suffix': "%", 'font': {'size': 48}},
            gauge={
                'axis': {'range': [None, 100], 'tickwidth': 2, 'tickcolor': "darkgray"},
                'bar': {'color': color, 'thickness': 0.75},
                'bgcolor': "white",
                'borderwidth': 2,
                'bordercolor': "gray",
                'steps': [
                    {'range': [0, 25], 'color': '#d4edda'},
                    {'range': [25, 50], 'color': '#fff3cd'},
                    {'range': [50, 75], 'color': '#ffeeba'},
                    {'range': [75, 100], 'color': '#f8d7da'}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 6},
                    'thickness': 0.85,
                    'value': 75
                }
            }
        ))
        
        fig.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=60, b=20),
            paper_bgcolor="white",
            font={'color': "#1e3a5f", 'family': "Arial"}
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, {color}22 0%, {color}44 100%);
                    padding: 2rem; border-radius: 12px; text-align: center;
                    border: 3px solid {color}; margin-top: 2rem;">
            <div style="font-size: 4rem; margin-bottom: 0.5rem;">{icon}</div>
            <div style="font-size: 2rem; font-weight: bold; color: {color}; margin-bottom: 0.5rem;">
                {risk_category}
            </div>
            <div style="font-size: 1.1rem; color: #1e3a5f; font-weight: 600;">
                Risk Level
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        urgency = get_intervention_urgency(risk_score)
        st.info(f"**Intervention Urgency:** {urgency}")

def get_intervention_urgency(risk_score: float) -> str:
    """Get intervention urgency based on risk score."""
    if risk_score >= 75:
        return "Immediate (< 1 hour)"
    elif risk_score >= 50:
        return "Urgent (1-4 hours)"
    elif risk_score >= 25:
        return "Standard (4-24 hours)"
    else:
        return "Routine monitoring"

def get_recommendations(patient_data: Dict) -> Dict:
    """Get clinical recommendations based on patient data and risk."""
    risk_score = patient_data.get('risk_score', 0)
    recommendations = {'immediate': [], 'monitoring': [], 'investigations': []}
    
    if risk_score >= 75:
        recommendations['immediate'] = [
            "Activate sepsis protocol immediately",
            "Start broad-spectrum antibiotics within 1 hour",
            "Obtain blood cultures before antibiotics",
            "Begin aggressive fluid resuscitation",
            "Consider ICU admission"
        ]
        recommendations['monitoring'] = [
            "Continuous vital signs monitoring",
            "Hourly urine output measurement",
            "Serial lactate measurements"
        ]
        recommendations['investigations'] = [
            "Complete blood count", "Comprehensive metabolic panel",
            "Procalcitonin level", "Imaging as indicated"
        ]
    elif risk_score >= 50:
        recommendations['immediate'] = [
            "Increase monitoring frequency",
            "Review for source of infection",
            "Consider empiric antibiotics"
        ]
        recommendations['monitoring'] = [
            "Vital signs every 2 hours",
            "Monitor for clinical deterioration"
        ]
        recommendations['investigations'] = [
            "Blood cultures if not already done",
            "Basic metabolic panel", "Lactate level"
        ]
    elif risk_score >= 25:
        recommendations['immediate'] = [
            "Enhanced surveillance",
            "Review patient history and exam"
        ]
        recommendations['monitoring'] = [
            "Vital signs every 4 hours",
            "Monitor trend in clinical parameters"
        ]
    
    return recommendations

def render_clinical_recommendations(patient_data: Dict):
    st.subheader("📋 Clinical Recommendations")
    
    recommendations = get_recommendations(patient_data)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Immediate Actions")
        for rec in recommendations.get('immediate', []):
            st.markdown(f"- {rec}")
    
    with col2:
        st.markdown("### Monitoring")
        for rec in recommendations.get('monitoring', []):
            st.markdown(f"- {rec}")
    
    if recommendations.get('investigations'):
        st.markdown("### Recommended Investigations")
        for rec in recommendations['investigations']:
            st.markdown(f"- {rec}")

def render_vital_signs_summary(patient_data: Dict):
    st.subheader("📊 Vital Signs Summary")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Temperature",
            f"{patient_data.get('temperature', 0):.1f}°C",
            delta=f"{patient_data.get('temperature', 37) - 37:.1f}",
            delta_color="inverse" if abs(patient_data.get('temperature', 37) - 37) > 1 else "off"
        )
        st.metric(
            "Heart Rate",
            f"{patient_data.get('heart_rate', 0)} bpm"
        )
    
    with col2:
        st.metric(
            "Respiratory Rate",
            f"{patient_data.get('respiratory_rate', 0)} /min"
        )
        st.metric(
            "Blood Pressure",
            f"{patient_data.get('systolic_bp', 0)}/{patient_data.get('diastolic_bp', 0)} mmHg"
        )
    
    with col3:
        st.metric(
            "WBC Count",
            f"{patient_data.get('wbc_count', 0):.1f} ×10³/μL"
        )
        st.metric(
            "Lactate",
            f"{patient_data.get('lactate', 0):.1f} mmol/L"
        )
    
    with col4:
        patient_id = patient_data.get('patient_id', 'Unknown')
        timestamp = patient_data.get('timestamp', datetime.now())
        
        st.info(f"**Patient ID:** {patient_id}")
        st.info(f"**Assessment Time:** {timestamp.strftime('%Y-%m-%d %H:%M:%S') if hasattr(timestamp, 'strftime') else str(timestamp)}")
