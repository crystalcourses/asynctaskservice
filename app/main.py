from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from uuid import UUID
import time

from app.db import get_db, engine
from app.models import Base, Task
from app.schemas import TaskCreate, TaskCreated, TaskStatusResponse
from app.rabbitmq import publish_task

app = FastAPI()


def wait_for_db(max_tries: int = 30, delay: float = 1.0) -> None:
    last_error = None
    for _ in range(max_tries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as e:
            last_error = e
            time.sleep(delay)
    raise last_error


@app.on_event("startup")
def startup() -> None:
    wait_for_db()
    Base.metadata.create_all(bind=engine)


@app.post("/tasks", response_model=TaskCreated)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    new_task = Task(payload=task.payload, status="pending")
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    publish_task(str(new_task.id))
    return {"task_id": str(new_task.id)}


@app.get("/tasks/{task_id}", response_model=TaskStatusResponse)
def get_task_status(task_id: str, db: Session = Depends(get_db)):
    try:
        task_uuid = UUID(task_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid task_id")

    task = db.query(Task).filter(Task.id == task_uuid).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return {"task_id": str(task.id), "status": task.status, "result": task.result}


@app.get("/health")
def health():
    return {"status": "ok"}