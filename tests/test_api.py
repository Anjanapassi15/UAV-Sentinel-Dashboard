import os, struct, tempfile
os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp()
from fastapi.testclient import TestClient
from nexus_api.engine import analyse
from nexus_api.main import app

client = TestClient(app)
CSV = b"VibeX,VibeY,VibeZ,Volt\n5,5,5,16.0\n6,5,4,15.9\n"

def token(name):
    creds = {"username": name, "password": "password123"}
    client.post("/register", data=creds)
    return {"Authorization": "Bearer " + client.post("/login", data=creds).json()["access_token"]}

def test_upload_and_history_are_private():
    a, b = token("alice"), token("bobby")
    r = client.post("/flights", headers=a, files={"file": ("f.csv", CSV)})
    assert r.status_code == 201 and r.json()["verdict"] == "FLY"
    assert len(client.get("/flights", headers=a).json()) == 1
    assert client.get(f"/flights/{r.json()['id']}", headers=b).status_code == 404
    assert client.get("/flights").status_code == 401

def test_missing_data_is_not_invented():
    assert analyse("f.csv", b"Volt\n16\n")["verdict"] == "INSUFFICIENT_DATA"

def test_binary_log():
    def fmt(t, name, f, cols, size):
        return b"\xa3\x95\x80" + struct.pack("<BB4s16s64s", t, size, name, f, cols)
    log = fmt(128, b"FMT", b"BBnNZ", b"Type,Length,Name,Format,Columns", 89)
    log += fmt(1, b"BAT", b"Qf", b"TimeUS,Volt", 15)
    log += fmt(2, b"VIBE", b"Qfff", b"TimeUS,VibeX,VibeY,VibeZ", 23)
    log += b"\xa3\x95\x01" + struct.pack("<Qf", 1, 16.0)
    log += b"\xa3\x95\x02" + struct.pack("<Qfff", 2, 5, 5, 5)
    assert analyse("f.bin", log)["checks_used"] == ["electrical", "mechanical"]
