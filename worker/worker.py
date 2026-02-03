import json
import random
import time
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import SessionLocal, engine
from app.models import Task
from app.rabbitmq import consume_tasks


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


def process_task(task_id: str) -> None:
    db: Session = SessionLocal()
    try:
        task_uuid = UUID(task_id)
        task = db.query(Task).filter(Task.id == task_uuid).first()
        if not task:
            return

        task.status = "processing"
        db.commit()

        time.sleep(random.randint(2, 5))

        task.result = f"processed: {task.payload}"
        task.status = "done"
        db.commit()
    except Exception:
        try:
            task_uuid = UUID(task_id)
            task = db.query(Task).filter(Task.id == task_uuid).first()
            if task:
                task.status = "failed"
                db.commit()
        finally:
            pass
    finally:
        db.close()


def handle_message(body: bytes) -> None:
    data = json.loads(body.decode("utf-8"))
    task_id = data.get("task_id")
    if not task_id:
        return
    process_task(task_id)


def main() -> None:
    wait_for_db()
    consume_tasks(handle_message)


if __name__ == "__main__":
    main()