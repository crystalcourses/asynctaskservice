from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/taskdb"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_queue: str = "tasks"

    class Config:
        env_file = ".env"


settings = Settings()