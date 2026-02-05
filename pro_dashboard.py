import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

# ===================== PAGE SETUP =====================
st.set_page_config(
    page_title="UAV Sentinel | Engineering Diagnostics",
    layout="wide",
    page_icon="🛸"
)

# ===================== UI STYLING =====================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(rgba(0,0,0,0.78), rgba(0,0,0,0.78)),
                url("https://images.unsplash.com/photo-1508614589041-895b88991e3e?q=80&w=2000");
    background-size: cover;
    background-attachment: fixed;
}
[data-testid="stSidebar"] {
    background-color: rgba(10,15,25,0.95);
    border-right: 1px solid #00fbff;
}

/* FIX 1: White box text made Dark/Black for visibility */
div[data-testid="stFileUploader"] section {
    background-color: #ffffff !important;
    border-radius: 10px;
    padding: 20px !important;
    transition: all 0.3s ease; 
}

/* CURSOR HIGHLIGHT: Uploader Box */
div[data-testid="stFileUploader"] section:hover {
    border: 2px solid #00fbff !important;
    box-shadow: 0 0 15px rgba(0, 251, 255, 0.4);
}

div[data-testid="stFileUploader"] section [data-testid="stMarkdownContainer"] p, 
div[data-testid="stFileUploader"] section span,
div[data-testid="stFileUploader"] section small {
    color: #000000 !important;
    font-weight: 800 !important;
    opacity: 1 !important;
}
div[data-testid="stFileUploader"] button {
    color: #000000 !important;
    border: 2px solid #000000 !important;
    font-weight: 800 !important;
}

/* FIX 2: Tester Tools Button styling - SOLID WHITE & HIGHLIGHT */
div.stButton > button {
    color: #ffffff !important;
    font-weight: 700 !important;
    background-color: rgba(0, 251, 255, 0.15) !important;
    border: 1px solid #00fbff !important;
    transition: all 0.3s ease;
}

div.stButton > button:hover {
    background-color: #00fbff !important;
    color: #000000 !important;
    box-shadow: 0 0 20px #00fbff;
}

[data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] label {
    color: #ffffff !important;
}
.stMarkdown, h1, h2, h3, h4, label, span {
    color: #ffffff !important;
    font-weight: 500;
}

/* CURSOR HIGHLIGHT: Metric Cards */
div[data-testid="stMetric"] {
    background: rgba(20,30,50,0.9);
    border: 1px solid #00fbff;
    border-radius: 14px;
    padding: 14px;
    transition: transform 0.3s ease, box-shadow 0.3s ease;
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 0 15px #00fbff;
}

div[data-testid="stMetricValue"] > div {
    color: #ffffff !important;
    font-size: 28px !important;
    font-weight: 800 !important;
}
div[data-testid="stMetricLabel"] > div {
    color: #00fbff !important;
    text-transform: uppercase;
}
.report-card {
    background: rgba(255,255,255,0.08);
    border-left: 6px solid #00fbff;
    padding: 20px;
    border-radius: 12px;
}
hr { border-top: 1px solid rgba(255,255,255,0.2); }
</style>
""", unsafe_allow_html=True)

# ===================== DATA PROCESSING =====================
@st.cache_data
def analyze_telemetry(file):
    # Always write comments in English
    df = pd.read_csv(file)
    df['Alt_Diff'] = df['Alt'].diff().fillna(0)
    def flight_phase(row):
        if row['Alt'] < 1.5: return "Ground/Taxi"
        elif row['Alt_Diff'] > 0.4: return "Climb"
        elif row['Alt_Diff'] < -0.4: return "Descent"
        else: return "Cruise"
    df['Phase'] = df.apply(flight_phase, axis=1)
    df['Vibe_RMS'] = np.sqrt(df['VibeX']**2 + df['VibeY']**2 + df['VibeZ']**2)
    return df

# ===================== SIDEBAR =====================
with st.sidebar:
    st.markdown("## 🛰️ Command Center")
    uploaded_file = st.file_uploader("Upload UAV Telemetry (CSV)", type=["csv"])
    
    st.markdown("---")
    st.markdown("### 🛠️ Tester Tools")
    load_sample = st.button("🚀 Load Sample Data")
    
    st.markdown("---")
    vibe_limit = st.slider("Vibration Threshold (RMS)", 5, 100, 30)
    volt_limit = st.slider("Minimum Safe Voltage (V)", 10.0, 25.0, 16.0)

# ===================== DATA INITIALIZATION =====================
df = None

if uploaded_file is not None:
    df = analyze_telemetry(uploaded_file)
elif load_sample:
    sample_data = {
        'Lat': [28.61, 28.614, 28.615, 28.616], 'Lng': [77.20, 77.21, 77.22, 77.23],
        'Alt': [0.0, 50.5, 120.2, 0.0], 'Volt': [24.8, 22.5, 14.8, 14.2],
        'VibeX': [1.0, 5.2, 65.8, 2.1], 'VibeY': [0.9, 4.8, 55.2, 1.8], 'VibeZ': [1.1, 6.1, 78.4, 2.4]
    }
    df = pd.DataFrame(sample_data)
    df['Alt_Diff'] = df['Alt'].diff().fillna(0)
    df['Phase'] = ["Ground/Taxi", "Climb", "Cruise", "Descent"]
    df['Vibe_RMS'] = np.sqrt(df['VibeX']**2 + df['VibeY']**2 + df['VibeZ']**2)

# ===================== HEADER =====================
st.markdown("<h1 style='text-align:center; color:#00fbff; text-shadow:0 0 12px #00fbff;'>🛸 UAV SENTINEL — ENGINEERING DIAGNOSTIC HUB</h1>", unsafe_allow_html=True)

# ===================== MISSION OVERVIEW =====================
st.markdown("""
<div style="background:rgba(0,251,255,0.08); border:1px solid #00fbff; padding:18px; border-radius:14px; margin-bottom:20px;">
<h3 style="color:#00fbff; margin:0;">Mission Overview</h3>
<p style="margin:5px 0 0 0;">Post-flight engineering analysis of propulsion stress and flight envelope stability.</p>
</div>
""", unsafe_allow_html=True)

# ===================== KPI & GRAPHS SECTION =====================
if df is not None:
    scrub = st.select_slider("Mission Playback Window", options=list(range(len(df))), value=(0, len(df)-1))
    m_df = df.iloc[scrub[0]:scrub[1]+1]

    st.markdown("### 📊 Mission Health Indicators")
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Telemetry Points", len(m_df))
    with c2: st.metric("Peak Altitude", f"{round(m_df['Alt'].max(), 1)} m")
    with c3: st.metric("Mean Vibration", round(m_df['Vibe_RMS'].mean(), 2))
    with c4:
        status = "OPTIMAL" if m_df['Vibe_RMS'].mean() < vibe_limit else "DEGRADED"
        st.metric("Overall Health", status)

    st.markdown("---")
    
    col_map, col_rep = st.columns([2,1])
    with col_map:
        st.subheader("🌐 Spatial Flight Trajectory")
        fig = px.scatter_3d(m_df, x="Lat", y="Lng", z="Alt", color="Phase", template="plotly_dark",
                             color_discrete_map={"Climb": "#00ff00", "Cruise": "#00fbff", "Descent": "#ffaa00", "Ground/Taxi": "#888888"})
        
        # FIX: Legend text color made WHITE for visibility
        fig.update_layout(
            legend_font_color="white",
            margin=dict(l=0,r=0,b=0,t=0), 
            paper_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_rep:
        st.subheader("⚙️ Health Report")
        st.markdown('<div class="report-card">', unsafe_allow_html=True)
        peak_v = m_df["Vibe_RMS"].max()
        min_v = m_df["Volt"].min()
        st.markdown(f"• **Resonance Peak:** {round(peak_v,2)} RMS.")
        st.markdown(f"• **Voltage Floor:** {min_v} V.")
        st.markdown("<hr>", unsafe_allow_html=True)
        if peak_v > vibe_limit: st.error("**Mechanical Alert:** High resonance.")
        if min_v < volt_limit: st.warning(f"**Power Alert:** Voltage below {volt_limit}V.")
        if peak_v <= vibe_limit and min_v >= volt_limit: st.success("✅ Systems Nominal.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("### 📈 Telemetry Signal Analysis")
    t1, t2 = st.tabs(["Battery Voltage", "Vibration Envelope"])
    with t1:
        st.plotly_chart(px.line(m_df, y="Volt", template="plotly_dark").update_traces(line_color="#00fbff"), use_container_width=True)
    with t2:
        st.plotly_chart(px.area(m_df, y="Vibe_RMS", template="plotly_dark").update_traces(line_color="#ff4b4b"), use_container_width=True)

else:
    st.info("👋 Welcome! Please upload a CSV file or click 'Load Sample Data' in the sidebar to begin.")
    st.markdown("### 📊 Mission Health Indicators")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Telemetry Points", "0")
    c2.metric("Peak Altitude", "0 m")
    c3.metric("Mean Vibration", "0")
    c4.metric("Overall Health", "WAITING")
    
    st.markdown("---")
    st.warning("Upload telemetry data to visualize the flight trajectory and engineering reports.")

st.markdown("<p style='text-align:center; opacity:0.6; font-size:14px; margin-top:30px;'>UAV Sentinel • Internal Build v6.0</p>", unsafe_allow_html=True)
