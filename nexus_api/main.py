import hashlib, hmac, os, secrets
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base

from .engine import analyse

SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
MAX_BYTES = 50 * 1024 * 1024
db_engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///nexus_api.db"))
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(200), nullable=False)

class Flight(Base):
    __tablename__ = "flights"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    created = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    report = Column(JSON, nullable=False)

Base.metadata.create_all(db_engine)
app = FastAPI(title="Nexus UAV Sentinel API")
oauth = OAuth2PasswordBearer(tokenUrl="login")

def get_db():
    with Session(db_engine) as s:
        yield s

def hash_pw(pw: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    return salt.hex() + ":" + hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def current_user(token: str = Depends(oauth), db: Session = Depends(get_db)) -> User:
    try:
        uid = int(jwt.decode(token, SECRET, algorithms=["HS256"])["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Invalid or expired token")
    user = db.get(User, uid)
    if not user:
        raise HTTPException(401, "Unknown user")
    return user

def as_dict(f: Flight) -> dict:
    return {"id": f.id, "filename": f.filename, "created": f.created.isoformat(), **f.report}

@app.post("/register", status_code=201)
def register(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    if len(form.password) < 8 or not 3 <= len(form.username) <= 50:
        raise HTTPException(422, "Username 3-50 characters, password at least 8")
    db.add(User(username=form.username, password=hash_pw(form.password)))
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Username already taken")
    return {"username": form.username}

@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.username == form.username))
    if not u or not hmac.compare_digest(hash_pw(form.password, bytes.fromhex(u.password.split(":")[0])), u.password):
        raise HTTPException(401, "Wrong username or password")
    exp = datetime.now(timezone.utc) + timedelta(hours=2)
    return {"access_token": jwt.encode({"sub": str(u.id), "exp": exp}, SECRET, algorithm="HS256"),
            "token_type": "bearer"}

@app.post("/flights", status_code=201)
def upload(file: UploadFile = File(...), profile: Literal["light", "medium", "heavy"] = "light",
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 50 MB")
    try:
        report = analyse(file.filename or "", data, profile)
    except Exception as e:
        raise HTTPException(400, f"Could not read log: {e}")
    flight = Flight(user_id=user.id, filename=(file.filename or "log")[:255], report=report)
    db.add(flight)
    db.commit()
    return as_dict(flight)

@app.get("/flights")
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Flight).where(Flight.user_id == user.id).order_by(Flight.id.desc())
    return [as_dict(f) for f in db.scalars(q)]

@app.get("/flights/{flight_id}")
def one(flight_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = db.get(Flight, flight_id)
    if not f or f.user_id != user.id:
        raise HTTPException(404, "Flight not found")
    return as_dict(f)
