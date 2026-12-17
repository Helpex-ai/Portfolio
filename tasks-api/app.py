import hashlib, hmac, os, secrets
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///tasks.db"))

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    salt: Mapped[str]
    password_hash: Mapped[str]
    token_hash: Mapped[str | None] = mapped_column(index=True)

class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str]
    done: Mapped[bool] = mapped_column(default=False)

Base.metadata.create_all(engine)
app = FastAPI(title="Tasks API")

class Credentials(BaseModel):
    name: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False

def db():
    with Session(engine) as s:
        yield s

def hash_password(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()

def sha(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

bearer = HTTPBearer()

def current_user(auth: HTTPAuthorizationCredentials = Depends(bearer), s: Session = Depends(db)) -> User:
    token = auth.credentials
    user = s.scalar(select(User).where(User.token_hash == sha(token)))
    if not user:
        raise HTTPException(401, "Invalid token")
    return user

@app.post("/register", status_code=201)
def register(c: Credentials, s: Session = Depends(db)):
    salt = secrets.token_hex(16)
    s.add(User(name=c.name, salt=salt, password_hash=hash_password(c.password, salt)))
    try:
        s.commit()
    except IntegrityError:
        raise HTTPException(409, "Name is taken")
    return {"name": c.name}

@app.post("/login")
def login(c: Credentials, s: Session = Depends(db)):
    user = s.scalar(select(User).where(User.name == c.name))
    if not user or not hmac.compare_digest(user.password_hash, hash_password(c.password, user.salt)):
        raise HTTPException(401, "Wrong name or password")
    token = secrets.token_urlsafe(32)
    user.token_hash = sha(token)
    s.commit()
    return {"token": token}

def view(t: Task):
    return {"id": t.id, "title": t.title, "done": t.done}

def own_task(task_id: int, user: User = Depends(current_user), s: Session = Depends(db)) -> int:
    t = s.get(Task, task_id)
    if not t or t.owner_id != user.id:
        raise HTTPException(404, "Task not found")
    return task_id

@app.get("/tasks")
def list_tasks(limit: int = 50, offset: int = 0, user: User = Depends(current_user), s: Session = Depends(db)):
    q = select(Task).where(Task.owner_id == user.id).order_by(Task.id)
    return [view(t) for t in s.scalars(q.limit(min(max(limit, 0), 100)).offset(max(offset, 0)))]

@app.post("/tasks", status_code=201)
def create(data: TaskIn, user: User = Depends(current_user), s: Session = Depends(db)):
    t = Task(owner_id=user.id, **data.model_dump())
    s.add(t); s.commit()
    return view(t)

@app.put("/tasks/{task_id}")
def update(data: TaskIn, task_id: int = Depends(own_task), s: Session = Depends(db)):
    t = s.get(Task, task_id)
    t.title, t.done = data.title, data.done
    s.commit()
    return view(t)

@app.delete("/tasks/{task_id}", status_code=204)
def delete(task_id: int = Depends(own_task), s: Session = Depends(db)):
    s.delete(s.get(Task, task_id)); s.commit()
