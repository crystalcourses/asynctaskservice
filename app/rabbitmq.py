import json
import os
import time
import pika

QUEUE_NAME = os.getenv("RABBITMQ_QUEUE", "tasks")
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")


def get_connection():
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    params = pika.ConnectionParameters(host=RABBITMQ_HOST, credentials=credentials, heartbeat=60)
    return pika.BlockingConnection(params)


def publish_task(task_id: str) -> None:
    conn = None
    channel = None
    for _ in range(20):
        try:
            conn = get_connection()
            channel = conn.channel()
            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            body = json.dumps({"task_id": task_id}).encode("utf-8")
            channel.basic_publish(
                exchange="",
                routing_key=QUEUE_NAME,
                body=body,
                properties=pika.BasicProperties(delivery_mode=2),
            )
            return
        except Exception:
            time.sleep(1)
        finally:
            try:
                if channel:
                    channel.close()
            except Exception:
                pass
            try:
                if conn:
                    conn.close()
            except Exception:
                pass
    raise RuntimeError("Failed to publish task")


def consume_tasks(handler) -> None:
    while True:
        try:
            conn = get_connection()
            channel = conn.channel()
            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            channel.basic_qos(prefetch_count=1)

            def _callback(ch, method, properties, body):
                try:
                    handler(body)
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                except Exception:
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

            channel.basic_consume(queue=QUEUE_NAME, on_message_callback=_callback)
            channel.start_consuming()
        except Exception:
            time.sleep(2)
        finally:
            try:
                conn.close()
            except Exception:
                pass