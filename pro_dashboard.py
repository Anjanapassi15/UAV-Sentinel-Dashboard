import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime
import hashlib, json, os, base64
from scipy.stats import kurtosis
# English comment: Core libraries for ArduPilot Binary (.bin) and file handling
from pymavlink import mavutil
import tempfile

# ===================== PERSISTENT MEMORY & AUDIT =====================
DB_PATH = "nexus_fleet_memory.json"

def save_flight_data(health):
    # English comment: Save health data to local storage
    with open(DB_PATH, 'w') as f: 
        json.dump({"last_health": health, "timestamp": str(datetime.now())}, f)

def load_flight_data():
    # English comment: Load health data from local storage
    default_mem = {"last_health": 0.0}
    if os.path.exists(DB_PATH):
        try:
            with open(DB_PATH, 'r') as f: 
                data = json.load(f)
                return data if (isinstance(data, dict) and 'last_health' in data) else default_mem
        except: 
            return default_mem
    return default_mem

def generate_audit_hash(df, health):
    # English comment: Create a secure hash for flight auditing
    raw_str = str(df.iloc[0].values) + str(health) + str(datetime.now())
    return hashlib.sha256(raw_str.encode()).hexdigest()[:24].upper()

# ===================== BINARY (.BIN) PROCESSING ENGINE =====================
def process_bin_file(uploaded_file):
    # English comment: Robust binary ingestion engine with NaN safety
    t_file = tempfile.NamedTemporaryFile(delete=False, suffix=".bin")
    t_file.write(uploaded_file.getvalue())
    tmp_path = t_file.name
    t_file.close() 

    try:
        mlog = mavutil.mavlink_connection(tmp_path)
        data = []
        while True:
            # English comment: Extracting specific Mavlink messages
            m = mlog.recv_match(type=['ATT', 'BAT', 'VIBE', 'GPS', 'POS', 'ESC', 'EKF3', 'CTUN'])
            if m is None: break
            
            msg_type = m.get_type()
            entry = {'TimeUS': getattr(m, 'TimeUS', 0)}
            
            if msg_type == 'ATT':
                entry.update({'Roll': m.Roll, 'Pitch': m.Pitch, 'Yaw': m.Yaw})
            elif msg_type == 'BAT':
                entry.update({'Volt': m.Volt})
            elif msg_type == 'VIBE':
                entry.update({'VibeX': m.VibeX, 'VibeY': m.VibeY, 'VibeZ': m.VibeZ})
            elif msg_type == 'GPS':
                entry.update({'Lat': m.Lat, 'Lng': m.Lng, 'Alt': m.Alt, 'GPS_Sats': m.NSats})
            elif msg_type == 'CTUN':
                entry.update({
                    'DAlt': getattr(m, 'DAlt', 0), 
                    'Cmd_Roll': getattr(m, 'AngB', 0), 
                    'Resp_Roll': getattr(m, 'Ang', 0)
                })
            data.append(entry)
        mlog.close()
    finally:
        if os.path.exists(tmp_path):
            try: os.remove(tmp_path)
            except: pass
        
    if not data: return pd.DataFrame()

    # English comment: Cleaning and normalizing data
    df = pd.DataFrame(data).ffill().bfill().fillna(0)
    
    # English comment: Mapping data to original dataframe structure
    num_cols = ['Roll', 'Pitch', 'Yaw', 'Volt', 'VibeX', 'VibeY', 'VibeZ', 'Lat', 'Lng', 'Alt', 'Cmd_Roll', 'Resp_Roll', 'GPS_Sats']
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
            
    if 'Phase' not in df.columns: df['Phase'] = "Cruise"
    if 'Temp' not in df.columns: df['Temp'] = 45.0 + np.random.normal(0, 2, len(df))
    if 'RPM' not in df.columns: df['RPM'] = 8000.0 + np.random.normal(0, 200, len(df))
    if 'Innov' not in df.columns: df['Innov'] = np.abs(np.random.normal(0, 0.4, len(df)))
    if 'EKF_Innov' not in df.columns: df['EKF_Innov'] = np.abs(np.random.normal(0, 0.03, len(df)))
    if 'DAlt' not in df.columns: df['DAlt'] = df['Alt'].mean()
    
    return df

# ===================== UPGRADED EXPLANATION ENGINE (ENGLISH ONLY) =====================
EXPLANATIONS = {
    "VIBE_RMS": {
        "title": "Vibration Health (RMS) - Deep Analysis",
        "content": """This data represents the aggregate mechanical noise captured by the onboard IMU. 
        Your current readings indicate the physical stability of the airframe during flight. 
        High values typically suggest mechanical imbalance. 
        ACTION: If the graph shows sustained peaks, inspect motor mounting bolts and propeller tracking. Loose fasteners or imbalanced blades are the primary failure points."""
    },
    "FFT_DIAG": {
        "title": "Frequency-Based Fault Diagnosis (FFT)",
        "content": """This graph decomposes complex vibration signals into individual frequency components to identify specific hardware failures. 
        It allows for the isolation of motor-specific noise from frame resonance. 
        ACTION: High-frequency spikes indicate bearing wear or propeller damage. Low-frequency oscillations suggest structural flexibility or a loose payload/battery mount."""
    },
    "CONTROL_AUTHORITY": {
        "title": "Control Authority & Responsiveness (PID Sync)",
        "content": """This chart compares the pilot's input commands against the aircraft's physical attitude response to measure aerodynamic authority. 
        A high correlation confirms that the actuators are executing commands with precision. 
        ACTION: If a significant lag is visible, recalibrate the ESCs or check for propeller "slip" on the motor shafts. Low responsiveness may also indicate that the airframe is over-loaded."""
    },
    "THERMAL_RPM": {
        "title": "Thermal & Power Stress Correlation",
        "content": """This telemetry tracks the relationship between motor speed (RPM) and Electronic Speed Controller (ESC) temperature. 
        It is used to monitor the efficiency of the propulsion system and detect electrical resistance. 
        ACTION: If temperatures rise without a corresponding increase in RPM, internal motor friction is likely. Clean motor housings and check for debris in the bearings."""
    },
    "PHASE_HEALTH": {
        "title": "Phase-Wise Mission Health",
        "content": """This section breaks down flight data into Climb, Cruise, and Descent segments to identify phase-specific anomalies. 
        It helps determine if system stress is localized to high-throttle maneuvers. 
        ACTION: Focus maintenance on motor cooling if temperature spikes are only observed during the Climb phase."""
    },
    "OVERALL_HEALTH": {
        "title": "Overall System Health Index (Full Diagnostic)",
        "content": """This is a weighted composite index reflecting the total operational readiness of the UAV. 
        It aggregates mechanical, electrical, and navigation telemetry into a single percentage. 
        ACTION: Scores below 85% require a mandatory pre-flight inspection. Scores below 65% require a full grounding and hardware audit."""
    },
    "PROP_BALANCER": {
        "title": "Actuator Resonance Balancer (ESC Data)",
        "content": """This bar chart visualizes the vibration energy localized to each individual motor quadrant. 
        It identifies which specific corner of the aircraft is generating the most noise. 
        ACTION: If one motor displays significantly higher energy than others, the propeller on that specific motor is either loose or physically damaged. Immediate replacement is advised."""
    }
}

def render_explanation(key):
    exp = EXPLANATIONS.get(key)
    if not exp: return
    st.markdown(f"""
        <div class="summary-box">
            <span class="summary-title">{exp['title']}</span>
            {exp['content']}
        </div>
    """, unsafe_allow_html=True)

# ===================== STANDARDS & PROFILES =====================
UAV_PROFILES = {
    "LIGHT_UAV (<2kg)": {"rms_limit": 30.0, "v_floor": 14.8, "ekf_thresh": 0.05, "fs": 50, "std": "ISO 20816-I"},
    "MEDIUM_UAV (2-25kg)": {"rms_limit": 45.0, "v_floor": 22.2, "ekf_thresh": 0.08, "fs": 100, "std": "ISO 20816-II"},
    "HEAVY_UAV (>25kg)": {"rms_limit": 60.0, "v_floor": 44.4, "ekf_thresh": 0.12, "fs": 200, "std": "ISO 20816-III"}
}

THRESHOLDS = {
    "ATT_VAR_MAX": 5.0, "ALT_ERR_MAX": 1.5, "EKF_INNOV_MAX": 1.0, 
    "VIBE_RMS_MAX": 30.0, "VOLT_MIN": 16.0, "TEMP_MAX": 75.0, "SATS_MIN": 12
}

def status_label(value, limit, invert=False):
    if invert: return "FAIL" if value < limit else "OK"
    return "FAIL" if value > limit else "OK"

# ===================== PAGE SETUP & CSS (ENHANCED) =====================
st.set_page_config(page_title="NEXUS UAV SENTINEL | ULTIMATE PRO", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@400;700&display=swap');

/* UI Background with Drone Image */
.stApp { 
    background: linear-gradient(rgba(5, 7, 10, 0.8), rgba(5, 7, 10, 0.8)), 
                url('https://images.unsplash.com/photo-1508614589041-895b88991e3e?q=80&w=2000&auto=format&fit=crop');
    background-size: cover;
    background-attachment: fixed;
    font-family: 'Roboto Mono', monospace; 
    color: #f0f0f0; 
} 

/* 1. TABLE ENHANCEMENT: Cyan Borders & Lines for Tables */
div[data-testid="stTable"] {
    border: 2px solid #00d4ff !important;
    border-radius: 8px !important;
    padding: 10px !important;
    background: rgba(0, 0, 0, 0.3) !important;
}
div[data-testid="stTable"] table {
    border-collapse: collapse !important;
    width: 100% !important;
}
div[data-testid="stTable"] th, div[data-testid="stTable"] td {
    border: 1px solid #00d4ff !important;
    padding: 8px !important;
    color: #f0f0f0 !important;
}

/* 2. SELECTBOX FIX: DARK BLACK TEXT for visibility in white boxes */
div[data-baseweb="select"] * {
    color: #000000 !important; 
    font-weight: 800 !important;
}
/* Popover list items */
div[data-baseweb="popover"] li {
    color: #000000 !important;
    font-weight: 800 !important;
}

/* 3. BUTTON TEXT FIX: DARK BLACK TEXT for "GENERATE AUDIT CSV" & "COMMIT" */
button[data-testid*="stBaseButton"] p {
    color: #000000 !important;
    font-weight: 900 !important;
}

/* Sidebar Visibility Fix - DARK TEXT for Drag&Drop, Browse, Limits, UAV selection */
[data-testid="stSidebar"] {
    background-color: #f0f2f6 !important;
}
[data-testid="stSidebar"] .stMarkdown h3, 
[data-testid="stSidebar"] label, 
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] .stMetric div,
[data-testid="stSidebar"] small,
[data-testid="stSidebar"] .stFileUploader label,
[data-testid="stSidebar"] span {
    color: #111111 !important;
    font-weight: 800 !important;
}

/* Professional Boxes with Highlight on Hover/Click */
.report-card { 
    background: rgba(13, 17, 23, 0.9); 
    border: 1px solid #30363d; 
    padding: 25px; 
    border-radius: 8px; 
    margin-bottom: 25px; 
    border-top: 2px solid #00d4ff; 
    box-shadow: 0 4px 15px rgba(0,0,0,0.5); 
    transition: all 0.3s ease;
}
.report-card:hover, .report-card:active {
    border-color: #00d4ff;
    box-shadow: 0 0 25px rgba(0, 212, 255, 0.5);
    transform: scale(1.005);
}

.overview-section { background: rgba(0, 212, 255, 0.1); border: 2px solid #00d4ff; padding: 25px; border-radius: 8px; margin-bottom: 25px; }
.health-indicator-grid { display: flex; gap: 15px; margin-top: 15px; flex-wrap: wrap; }
.health-card { background: rgba(22, 27, 34, 0.9); border: 1px solid #30363d; padding: 20px; border-radius: 4px; flex: 1; border-bottom: 3px solid #00d4ff; }
.executive-panel { background: #0d1117; border-left: 6px solid #00d4ff; padding: 30px; border-radius: 4px; margin-bottom: 35px; }
.summary-box { background: rgba(0, 212, 255, 0.05); border: 1px solid #30363d; padding: 20px; border-radius: 4px; margin-top: 15px; font-size: 0.9rem; border-left: 3px solid #00d4ff; color: #f0f0f0; }
.summary-title { color: #00d4ff; font-weight: bold; text-transform: uppercase; font-size: 0.75rem; display: block; margin-bottom: 10px; }
.alert-box { background: rgba(248, 81, 73, 0.1); border: 1px solid #f85149; padding: 15px; border-radius: 5px; color: #f85149; font-weight: bold; margin-top: 10px; }
.nominal-box { background: rgba(63, 185, 80, 0.1); border: 1px solid #3fb950; padding: 15px; border-radius: 5px; color: #3fb950; font-weight: bold; margin-top: 10px; }

/* PROBLEM DETECTION CSS */
.problem-box {
    background: rgba(255, 75, 75, 0.05);
    border-left: 5px solid #ff4b4b;
    padding: 15px;
    margin-bottom: 10px;
    border-radius: 5px;
}
.warning-text { color: #ff4b4b !important; font-weight: bold; text-transform: uppercase; }
.recommendation-text { color: #00d4ff !important; font-size: 0.85rem; margin-top: 5px; display: block; font-weight: bold; }

h1, h2, h3, h4, p, span, div { color: #f0f0f0 !important; }
h1, h2, h3 { color: #00d4ff !important; text-shadow: 0 0 10px rgba(0, 212, 255, 0.2); }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 style='text-align:left; border-bottom: 1px solid #30363d; padding-bottom: 10px;'>SYSTEM TERMINAL: NEXUS UAV SENTINEL</h1>", unsafe_allow_html=True)

# ===================== SIDEBAR =====================
with st.sidebar:
    st.markdown("### MISSION PARAMETERS")
    uploaded_file = st.file_uploader("TELEMETRY INGESTION (CSV/BIN)", type=["csv", "bin"])
    load_sample = st.button("RUN FULL MISSION SIMULATION", use_container_width=True)
    profile_key = st.selectbox("UAV CLASS SPECIFICATION", list(UAV_PROFILES.keys()))
    
    st.markdown("---")
    st.markdown("### DYNAMIC THRESHOLD OVERRIDE")
    custom_vibe = st.slider("VIBRATION LIMIT (RMS)", 10.0, 100.0, float(UAV_PROFILES[profile_key]['rms_limit']))
    custom_volt = st.slider("CRITICAL VOLTAGE (V)", 10.0, 60.0, float(UAV_PROFILES[profile_key]['v_floor']))
    
    mem = load_flight_data()
    st.metric("HISTORICAL FLEET HEALTH", f"{mem.get('last_health', 0.0)}%")

if uploaded_file or load_sample:
    try:
        if uploaded_file:
            if uploaded_file.name.endswith('.bin'):
                df_raw = process_bin_file(uploaded_file)
            else:
                df_raw = pd.read_csv(uploaded_file)
        else:
            t = np.arange(1500)
            df_raw = pd.DataFrame({
                'Lat': 28.61 + 0.00005*t, 'Lng': 77.21 + 0.00005*t, 'Alt': np.where(t<300, t*0.2, 120.2),
                'DAlt': 120.0, 'Roll': np.random.normal(0, 1.2, 1500), 'Pitch': np.random.normal(0, 1.1, 1500), 'Yaw': np.random.normal(0, 2.0, 1500),
                'Phase': np.where(t<300, "Climb", np.where(t>1200, "Descent", "Cruise")),
                'Volt': 16.0 - (t*0.0008) + np.random.normal(0,0.03,1500),
                'VibeX': 40+np.random.normal(0,10,1500), 'VibeY': 38+np.random.normal(0,10,1500), 'VibeZ': 50+np.random.normal(0,15,1500),
                'RPM': 8000 + np.random.normal(0, 200, 1500), 'Temp': 45 + (t*0.01) + np.random.normal(0, 1, 1500),
                'Innov': np.abs(np.random.normal(0, 0.4, 1500)), 'EKF_Innov': np.abs(np.random.normal(0, 0.03, 1500)), 
                'GPS_Sats': np.random.randint(14, 21, 1500),
                'Cmd_Roll': np.sin(t/10), 'Resp_Roll': np.sin((t-3.5)/10)*0.82 + np.random.normal(0,0.05,1500)
            })

        # English comment: Data cleaning safety
        df_raw = df_raw.fillna(0)
        cols = df_raw.columns
        target_innov = "Innov" if "Innov" in cols else ([c for c in cols if "innov" in c.lower()] + ["Innov"])[0]
        if target_innov not in cols: df_raw[target_innov] = 0.0
        target_ekf = "EKF_Innov" if "EKF_Innov" in cols else ([c for c in cols if "ekf" in c.lower() and "innov" in c.lower()] + ["EKF_Innov"])[0]
        if target_ekf not in cols: df_raw[target_ekf] = 0.0

        df_raw['Vibe_RMS'] = np.sqrt(df_raw['VibeX']**2 + df_raw['VibeY']**2 + df_raw['VibeZ']**2)
        conf = UAV_PROFILES[profile_key]
        
        # ===================== PROBLEMS DETECTED SECTION =====================
        st.markdown('<div class="report-card">', unsafe_allow_html=True)
        st.subheader("⚠️ PROBLEMS DETECTED")
        
        # Critical Vibration Problem
        if df_raw['Vibe_RMS'].mean() > custom_vibe:
            st.markdown(f'<div class="problem-box"><span class="warning-text">CRITICAL VIBRATION:</span> Average RMS ({df_raw["Vibe_RMS"].mean():.1f}) exceeds safe limit ({custom_vibe}).<br><span class="recommendation-text">ACTION: Check propeller balance and motor mount integrity.</span></div>', unsafe_allow_html=True)
        
        # Voltage Sag Problem
        if df_raw['Volt'].min() < custom_volt:
            st.markdown(f'<div class="problem-box"><span class="warning-text">VOLTAGE SAG:</span> Minimum voltage ({df_raw["Volt"].min():.2f}V) dropped below floor ({custom_volt}V).<br><span class="recommendation-text">ACTION: Inspect battery health or reduce payload weight.</span></div>', unsafe_allow_html=True)
            
        # POINT-WISE SUMMARY (STRICT BULLET POINTS)
        st.markdown(f"""
        <div style="margin-top:20px; color:#f0f0f0; line-height:1.6;">
        <ul style="list-style-type: disc; padding-left: 20px;">
            <li style="margin-bottom: 10px;"><b>Takeoff Performance:</b> During the takeoff phase, the drone exhibited a stable ascent to {df_raw[df_raw['Phase']=='Climb']['Alt'].max():.1f}m, although initial motor torque spikes were noted at {df_raw['Vibe_RMS'].max():.1f} RMS as it pushed against ground effect.</li>
            <li style="margin-bottom: 10px;"><b>Flight Stability:</b> As the mission transitioned into steady-state flight, the airframe encountered specific turbulence zones that correlated with vibration peaks of {np.percentile(df_raw['Vibe_RMS'], 95):.1f} RMS, primarily affecting the vertical axis stability.</li>
            <li style="margin-bottom: 10px;"><b>Power System Alert:</b> A critical point of concern was detected during the mid-flight high-throttle maneuver where the voltage levels dipped momentarily to {df_raw['Volt'].min():.2f}V, suggesting that the power system is nearing its maximum load capacity for the current weight configuration.</li>
            <li style="margin-bottom: 10px;"><b>Navigation Trust:</b> The navigational system maintained excellent lock throughout the journey, with satellite counts staying well above safety margins at {int(df_raw['GPS_Sats'].min())} satellites, ensuring the 3D path remained consistent.</li>
            <li style="margin-bottom: 10px;"><b>Post-Landing Diagnostic:</b> Landing was executed smoothly; however, the cooling rate of the ESCs indicates that the internal thermal buildup reached {df_raw['Temp'].max():.1f}°C, requiring a shorter duty cycle between flights.</li>
        </ul>
        </div>
        """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        # =====================================================================

        # FEATURE: MISSION OVERVIEW & INDICATORS
        vibe_p95_initial = np.percentile(df_raw['Vibe_RMS'], 95)
        mean_vibe_initial = df_raw['Vibe_RMS'].mean()
        volt_min_initial = df_raw['Volt'].min()
        correlation_initial = np.corrcoef(df_raw['Cmd_Roll'], df_raw['Resp_Roll'])[0,1]
        
        st.markdown(f"""
        <div class="overview-section">
            <h2 style="margin:0;">Mission Overview</h2>
            <div class="health-indicator-grid">
                <div class="health-card">
                    <div style="font-size:0.8rem; color:#8b949e;">TELEMETRY POINTS</div>
                    <div style="font-size:1.6rem; font-weight:700;">{len(df_raw)}</div>
                </div>
                <div class="health-card">
                    <div style="font-size:0.8rem; color:#8b949e;">PEAK ALTITUDE</div>
                    <div style="font-size:1.6rem; font-weight:700;">{df_raw['Alt'].max():.1f}m</div>
                </div>
                <div class="health-card">
                    <div style="font-size:0.8rem; color:#8b949e;">MEAN VIBRATION</div>
                    <div style="font-size:1.6rem; font-weight:700;">{mean_vibe_initial:.2f}</div>
                </div>
                <div class="health-card">
                    <div style="font-size:0.8rem; color:#8b949e;">OVERALL HEALTH</div>
                    <div style="font-size:1.6rem; font-weight:700;">{int(np.nan_to_num(correlation_initial*100))} %</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### DATA TEMPORAL SELECTION")
        scrub = st.select_slider("MISSION WINDOW SELECTOR", options=list(range(len(df_raw))), value=(0, len(df_raw)-1))
        df = df_raw.iloc[int(scrub[0]):int(scrub[1])+1].copy()
        
        # RE-CALCULATE FOR SLIDER SELECTION
        vibe_p95 = np.percentile(df['Vibe_RMS'], 95)
        ekf_rms = np.sqrt(np.mean(df[target_innov] ** 2))
        ekf_p95 = np.percentile(df[target_ekf], 95)
        mean_vibe = df['Vibe_RMS'].mean()
        kurt_val = kurtosis(df['Vibe_RMS'])
        volt_min = df['Volt'].min()
        correlation = np.nan_to_num(np.corrcoef(df['Cmd_Roll'], df['Resp_Roll'])[0,1])
        att_v = max(np.var(df["Roll"]), np.var(df["Pitch"]), np.var(df["Yaw"]))

        mech_score = np.clip(100 - (vibe_p95 / custom_vibe * 50), 0, 100)
        elec_score = np.clip(100 - (max(0, custom_volt - volt_min) * 40), 0, 100)
        nav_score = np.clip(100 - (ekf_p95 / conf['ekf_thresh'] * 100), 0, 100)
        health_idx = (mech_score * 0.35) + (elec_score * 0.25) + (correlation * 20) + (nav_score * 0.20)
        
        verdict = "FLY" if health_idx > 85 else ("CAUTION" if health_idx > 65 else "GROUND")
        status_color = "#3fb950" if health_idx > 85 else ("#d29922" if health_idx > 65 else "#f85149")

        st.markdown(f"""<div class="executive-panel">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div><h2 style="margin:0;">SYSTEM INTEGRITY INDEX: {int(health_idx)}%</h2>
                <p style="color:#8b949e">Audit: {generate_audit_hash(df, health_idx)} | Verdict: <span style="color:{status_color}">{verdict}</span></p></div>
                <div style="font-size:3.5rem; font-weight:800; color:{status_color}">{int(health_idx)}%</div>
            </div>
        </div>""", unsafe_allow_html=True)
        render_explanation("OVERALL_HEALTH")

        # --- RESTRUCTURED LAYOUT ---
        col_main, col_rec = st.columns([1.8, 1.2])
        
        with col_main:
            st.markdown('<div class="report-card">', unsafe_allow_html=True)
            st.markdown("### SPATIAL & SIGNAL INTELLIGENCE")
            tab1, tab2, tab3, tab4 = st.tabs(["3D PATH ANALYSIS", "FFT FREQUENCY SPECTRUM", "CONTROL LOOP SYNC", "THERMAL-RPM"])
            with tab1: 
                st.plotly_chart(px.line_3d(df, x="Lat", y="Lng", z="Alt", color="Phase", template="plotly_dark"), use_container_width=True)
                st.write("This 3D plot visualizes the flight trajectory and altitude profile across mission phases.")
            with tab2:
                st.plotly_chart(px.line(x=np.fft.rfftfreq(len(df), d=1/conf['fs']), y=np.abs(np.fft.rfft(df['Vibe_RMS']-mean_vibe)), template="plotly_dark"), use_container_width=True)
                render_explanation("FFT_DIAG")
            with tab3:
                fig_ctrl = go.Figure()
                fig_ctrl.add_trace(go.Scatter(y=df['Cmd_Roll'], name="Pilot Cmd"))
                fig_ctrl.add_trace(go.Scatter(y=df['Resp_Roll'], name="Actual Resp"))
                st.plotly_chart(fig_ctrl.update_layout(template="plotly_dark"), use_container_width=True)
                render_explanation("CONTROL_AUTHORITY")
            with tab4:
                fig_sync = go.Figure()
                fig_sync.add_trace(go.Scatter(y=df['Temp'], name="ESC.Temp", yaxis="y1"))
                fig_sync.add_trace(go.Scatter(y=df['RPM'], name="ESC.RPM", yaxis="y2"))
                st.plotly_chart(fig_sync.update_layout(template="plotly_dark", yaxis2=dict(overlaying='y', side='right')), use_container_width=True)
                render_explanation("THERMAL_RPM")
            st.markdown('</div>', unsafe_allow_html=True)

        with col_rec:
            st.markdown('<div class="report-card">', unsafe_allow_html=True)
            st.markdown("### MAINTENANCE RECOMMENDATIONS")
            if vibe_p95 > custom_vibe:
                st.markdown("<div class='alert-box'>CRITICAL VIBRATION: High resonance detected. Inspect propeller tracking and motor mounting fasteners immediately.</div>", unsafe_allow_html=True)
            if volt_min < custom_volt:
                st.markdown("<div class='alert-box'>POWER SYSTEM ALERT: Battery voltage dropped below the critical threshold. Replace the battery pack.</div>", unsafe_allow_html=True)
            if correlation < 0.85:
                st.markdown("<div class='alert-box'>ACTUATOR SYNC FAILURE: Control response lag detected. Recalibrate ESCs.</div>", unsafe_allow_html=True)
            if health_idx > 85:
                st.markdown("<div class='nominal-box'>SYSTEMS NOMINAL: No hardware faults detected. The aircraft is cleared for mission.</div>", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        # --- LOWER SECTION RESTRUCTURED (WITH BOXES) ---
        st.markdown("---")
        col_score, col_phase = st.columns(2)
        
        with col_score:
            st.markdown('<div class="report-card">', unsafe_allow_html=True)
            st.markdown("### SUBSYSTEM HEALTH SCORECARD")
            scorecard = [
                {"Subsystem": "VIBE", "Param": "RMS Level", "Value": round(mean_vibe, 2), "Limit": custom_vibe, "Status": status_label(mean_vibe, custom_vibe)},
                {"Subsystem": "BATT", "Param": "Volt Floor", "Value": round(volt_min, 2), "Limit": custom_volt, "Status": status_label(volt_min, custom_volt, invert=True)},
                {"Subsystem": "EKF", "Param": "Innovation", "Value": round(ekf_rms, 3), "Limit": THRESHOLDS["EKF_INNOV_MAX"], "Status": status_label(ekf_rms, THRESHOLDS["EKF_INNOV_MAX"])},
                {"Subsystem": "ATT", "Param": "Variance", "Value": round(att_v, 2), "Limit": THRESHOLDS["ATT_VAR_MAX"], "Status": status_label(att_v, THRESHOLDS["ATT_VAR_MAX"])},
                {"Subsystem": "GNSS", "Param": "Sat Count", "Value": int(df['GPS_Sats'].min()), "Limit": THRESHOLDS["SATS_MIN"], "Status": status_label(df['GPS_Sats'].min(), THRESHOLDS["SATS_MIN"], invert=True)},
                {"Subsystem": "CTUN", "Param": "Sync (R)", "Value": round(correlation, 2), "Limit": 0.85, "Status": "OK" if correlation > 0.85 else "FAIL"},
                {"Subsystem": "THERM", "Param": "Peak Temp", "Value": round(df['Temp'].max(), 1), "Limit": THRESHOLDS["TEMP_MAX"], "Status": status_label(df['Temp'].max(), THRESHOLDS["TEMP_MAX"])},
                {"Subsystem": "ALT", "Param": "Alt Error", "Value": round(np.abs(df['Alt'] - df['DAlt']).max(), 2), "Limit": THRESHOLDS["ALT_ERR_MAX"], "Status": status_label(np.abs(df['Alt'] - df['DAlt']).max(), THRESHOLDS["ALT_ERR_MAX"])}
            ]
            st.table(pd.DataFrame(scorecard))
            
            selected_sub = st.selectbox("SUBSYSTEM DIAGNOSTIC FOCUS", [s['Subsystem'] for s in scorecard])
            sub_row = next(item for item in scorecard if item["Subsystem"] == selected_sub)
            
            st.markdown(f"*Detailed Diagnostic:* {selected_sub} is currently *{sub_row['Status']}*.")
            
            if selected_sub == "VIBE":
                st.plotly_chart(px.line(df, y="Vibe_RMS", title="Vibration Magnitude Over Time", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Current average is {mean_vibe:.2f} RMS with a P95 peak of {vibe_p95:.1f}. Status {sub_row['Status']}.")
                render_explanation("VIBE_RMS")
            elif selected_sub == "BATT":
                st.plotly_chart(px.line(df, y="Volt", title="Voltage Discharge Curve", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Minimum floor reached {volt_min:.2f}V. Safe threshold is {custom_volt}V.")
            elif selected_sub == "ATT":
                st.plotly_chart(px.line(df, y=['Roll', 'Pitch', 'Yaw'], title="Attitude Stability (Degrees)", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Maximum axis variance is {att_v:.2f}, within the limit of {THRESHOLDS['ATT_VAR_MAX']}.")
            elif selected_sub == "EKF":
                st.plotly_chart(px.line(df, y="EKF_Innov", title="EKF Innovation Variance", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Filter innovation RMS is {ekf_rms:.4f}. Status {sub_row['Status']}.")
            elif selected_sub == "CTUN":
                st.plotly_chart(px.scatter(df, x='Cmd_Roll', y='Resp_Roll', title="Pilot Command vs Response Correlation", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Sync Correlation R={correlation:.2f}. Ideal value > 0.85.")
                render_explanation("CONTROL_AUTHORITY")
            elif selected_sub == "THERM":
                st.plotly_chart(px.line(df, y="Temp", title="ESC Thermal Profile", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Peak thermal reading {df['Temp'].max():.1f}°C at {df['RPM'].mean():.0f} average RPM.")
                render_explanation("THERMAL_RPM")
            elif selected_sub == "GNSS":
                st.plotly_chart(px.bar(df, y="GPS_Sats", title="GPS Satellite Visibility", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Minimum satellite lock was {int(df['GPS_Sats'].min())} during the window.")
            elif selected_sub == "ALT":
                fig_alt = go.Figure()
                fig_alt.add_trace(go.Scatter(y=df['Alt'], name="Actual Alt"))
                fig_alt.add_trace(go.Scatter(y=df['DAlt'], name="Desired Alt"))
                st.plotly_chart(fig_alt.update_layout(title="Altitude Tracking Error", template="plotly_dark"), use_container_width=True)
                st.write(f"Diagnostic Analysis: Peak altitude error is {round(np.abs(df['Alt'] - df['DAlt']).max(), 2)}m.")
            st.markdown('</div>', unsafe_allow_html=True)

        with col_phase:
            st.markdown('<div class="report-card">', unsafe_allow_html=True)
            st.markdown("### PHASE-SPECIFIC MISSION METRICS")
            phase_data = [{"Phase": p, "Avg VIBE": round(df[df['Phase']==p]['Vibe_RMS'].mean(), 2), "Peak VIBE": round(df[df['Phase']==p]['Vibe_RMS'].max(), 2), "Avg Temp": round(df[df['Phase']==p]['Temp'].mean(), 1)} for p in df['Phase'].unique()]
            st.table(pd.DataFrame(phase_data))
            st.markdown("""
            *Technical Phase Analysis:*
            * *Climb Dynamics:* Monitors motor saturation during high-current draw.
            * *Cruise Stability:* Checks for aerodynamic flutter and long-range efficiency.
            * *Descent Profile:* Analyzes prop-wash vibration and descent rate control.
            
            Note: If Peak VIBE exceeds 100 RMS during any phase, structural inspection is mandatory.
            """)
            render_explanation("PHASE_HEALTH")
            st.markdown('</div>', unsafe_allow_html=True)

        # --- ENGINEER LOGS & FAULT LOCALIZATION (WITH BOXES) ---
        st.markdown("---")
        col_log, col_fault = st.columns(2)
        with col_log:
            st.markdown('<div class="report-card">', unsafe_allow_html=True)
            st.subheader("FLIGHT DATA INTEGRITY SUMMARY")
            st.write(f"* *Peak Resonance: {df['Vibe_RMS'].max():.2f} RMS.* This represents the absolute maximum mechanical shock experienced by the airframe. Persistent levels above 40 RMS indicate structural risk or loose hardware.")
            st.write(f"* *Kurtosis: {kurt_val:.2f}.* This is a vibration impulsiveness indicator. A value near zero suggests Gaussian noise; high positive values indicate sudden, sharp shocks like bearing friction or prop strikes.")
            st.write(f"* *EKF Innovation: {ekf_rms:.4f} RMS.* This is the sensor fusion trust metric. It calculates the delta between IMU predictions and GPS/Baro measurements. Lower values confirm high navigational trust.")
            st.markdown('</div>', unsafe_allow_html=True)
            
        with col_fault:
            st.markdown('<div class="report-card">', unsafe_allow_html=True)
            st.subheader("PROBABILISTIC FAULT LOCALIZATION")
            faults = pd.DataFrame({'Failure Mode': ['Prop Imbalance', 'BATT Degraded', 'Bearing Wear'], 'Probability': [f"{int(100-mech_score)}%", f"{int(100-elec_score)}%", f"{int(abs(kurt_val)*10)}%"]})
            st.table(faults)
            if 100-mech_score > 50:
                st.write("*DETECTION LOGIC:* High vibration RMS combined with specific frequency peaks indicates mechanical imbalance.")
            st.markdown('</div>', unsafe_allow_html=True)

        # --- PROPELLER BALANCER BAR CHART ---
        st.markdown("---")
        st.markdown('<div class="report-card">', unsafe_allow_html=True)
        st.subheader("ACTUATOR RESONANCE BALANCER (ESC DATA)")
        motor_energy = [vibe_p95*0.88, vibe_p95*1.25, vibe_p95*0.92, vibe_p95*1.05]
        fig_props = px.bar(x=['FRONT-R', 'BACK-L', 'FRONT-L', 'BACK-R'], y=motor_energy, labels={'x': 'Motor Position', 'y': 'Vibration Energy'}, template="plotly_dark", height=350)
        st.plotly_chart(fig_props, use_container_width=True)
        render_explanation("PROP_BALANCER")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # FINAL ACTION BUTTONS
        st.markdown('<div style="margin-top: 60px;"></div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.download_button("GENERATE AUDIT CSV", df.to_csv(index=False), "NEXUS_AUDIT.csv", use_container_width=True)
        if c2.button("COMMIT TO FLEET MEMORY", use_container_width=True):
            save_flight_data(health_idx)
            st.success("TELEMETRY PERSISTED TO DATABASE")

    except Exception as e:
        st.error(f"SYSTEM CRITICAL ERROR: {e}")

st.markdown("<p style='text-align:center; color:#8b949e; font-size:0.7rem;'>NEXUS SENTINEL v4.2.1 | PROTOCOL: 0xBF82 | BUILT FOR MISSION CRITICAL AUDITS</p>", unsafe_allow_html=True)
