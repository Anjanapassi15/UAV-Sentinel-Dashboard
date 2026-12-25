"""Original dashboard plus login and flight history. pro_dashboard.py is not modified."""
import hmac
import runpy
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

page = runpy.run_path(str(Path(__file__).with_name("pro_dashboard.py")))

from nexus_api.engine import analyse
from nexus_api.main import Flight, User, db_engine, hash_pw

st.markdown("---")
st.header("NEW: PILOT ACCOUNT & FLIGHT HISTORY")

with Session(db_engine) as db:
    uid = st.session_state.get("uid")
    if not uid:
        name = st.text_input("Username (3-50 characters)")
        pw = st.text_input("Password (at least 8 characters)", type="password")
        c1, c2 = st.columns(2)
        login, register = c1.button("Login"), c2.button("Create account")
        if register:
            if not 3 <= len(name) <= 50 or len(pw) < 8:
                st.error("Check the username and password length.")
            else:
                db.add(User(username=name, password=hash_pw(pw)))
                try:
                    db.commit()
                    st.success("Account created. Now press Login.")
                except IntegrityError:
                    st.error("Username already taken.")
        if login:
            user = db.scalar(select(User).where(User.username == name))
            if user and hmac.compare_digest(hash_pw(pw, bytes.fromhex(user.password.split(":")[0])), user.password):
                st.session_state.uid = user.id
                st.rerun()
            else:
                st.error("Wrong username or password.")
    else:
        if st.button("Logout"):
            del st.session_state.uid
            st.rerun()
        log = page.get("uploaded_file")
        if not log:
            st.info("Upload a .bin or .csv log in the sidebar to save it here.")
        elif st.button("Save this flight to history"):
            key = page.get("profile_key", "").split("_")[0].lower()
            try:
                report = analyse(log.name, log.getvalue(), key if key in ("light", "medium", "heavy") else "light")
                db.add(Flight(user_id=uid, filename=log.name[:255], report=report))
                db.commit()
                st.success("Flight saved.")
            except Exception as e:
                st.error(f"Could not read log: {e}")

        flights = list(db.scalars(select(Flight).where(Flight.user_id == uid).order_by(Flight.id)))
        if flights:
            table = pd.DataFrame([{"Flight": f.id, "File": f.filename, "Health": f.report["health"],
                                   "Verdict": f.report["verdict"]} for f in flights])
            st.table(table)
            st.subheader("Health trend")
            st.line_chart(table.set_index("Flight")["Health"])
        else:
            st.write("No saved flights yet.")
