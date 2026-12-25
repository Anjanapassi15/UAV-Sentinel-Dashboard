"""Flight log analysis for the API. Uses only values present in the log."""
import io, os, tempfile
import numpy as np
import pandas as pd
from pymavlink import mavutil

PROFILES = {  # same limits as pro_dashboard.py
    "light":  {"rms_limit": 30.0, "v_floor": 14.8, "ekf_thresh": 0.05},
    "medium": {"rms_limit": 45.0, "v_floor": 22.2, "ekf_thresh": 0.08},
    "heavy":  {"rms_limit": 60.0, "v_floor": 44.4, "ekf_thresh": 0.12},
}

def read_bin(data: bytes) -> pd.DataFrame:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
        f.write(data)
    rows, log = [], None
    try:
        log = mavutil.mavlink_connection(f.name)
        while (m := log.recv_match(type=["ATT", "BAT", "VIBE"])) is not None:
            kind = m.get_type()
            if kind == "ATT":
                rows.append({"Cmd_Roll": m.DesRoll, "Resp_Roll": m.Roll})
            elif kind == "BAT":
                rows.append({"Volt": m.Volt})
            else:
                rows.append({"VibeX": m.VibeX, "VibeY": m.VibeY, "VibeZ": m.VibeZ})
    finally:
        if log:
            log.close()
        os.remove(f.name)
    return pd.DataFrame(rows)

def analyse(filename: str, data: bytes, profile: str = "light") -> dict:
    name = filename.lower()
    if name.endswith(".bin"):
        df = read_bin(data)
    elif name.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(data))
    else:
        raise ValueError("Only .bin or .csv files are supported")
    cfg = PROFILES[profile]
    df = df.apply(pd.to_numeric, errors="coerce")
    scores, metrics = {}, {}

    if {"VibeX", "VibeY", "VibeZ"} <= set(df):
        v = df[["VibeX", "VibeY", "VibeZ"]].dropna()
        if len(v):
            p95 = float(np.percentile(np.sqrt((v**2).sum(axis=1)), 95))
            metrics["vibe_p95"] = round(p95, 2)
            scores["mechanical"] = (np.clip(100 - p95 / cfg["rms_limit"] * 50, 0, 100), 0.35)
    if "Volt" in df and df["Volt"].notna().any():
        vmin = float(df["Volt"].min())
        metrics["volt_min"] = round(vmin, 2)
        scores["electrical"] = (np.clip(100 - max(0, cfg["v_floor"] - vmin) * 40, 0, 100), 0.25)
    if {"Cmd_Roll", "Resp_Roll"} <= set(df):
        c = df[["Cmd_Roll", "Resp_Roll"]].dropna()
        if len(c) > 1 and c.std().min() > 0:
            r = float(c.corr().iloc[0, 1])
            metrics["roll_correlation"] = round(r, 3)
            scores["control"] = (np.clip(r, 0, 1) * 100, 0.20)
    if "EKF_Innov" in df and df["EKF_Innov"].notna().any():
        e = float(np.percentile(df["EKF_Innov"].dropna(), 95))
        metrics["ekf_p95"] = round(e, 4)
        scores["navigation"] = (np.clip(100 - e / cfg["ekf_thresh"] * 100, 0, 100), 0.20)

    health, verdict = None, "INSUFFICIENT_DATA"
    if {"mechanical", "electrical"} <= set(scores):
        total = sum(w for _, w in scores.values())
        health = round(float(sum(s * w for s, w in scores.values()) / total), 1)
        verdict = "FLY" if health > 85 else "CAUTION" if health > 65 else "GROUND"
    return {"health": health, "verdict": verdict, "metrics": metrics,
            "checks_used": sorted(scores), "rows": len(df)}
