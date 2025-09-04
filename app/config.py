# app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    VERIFY_TOKEN: str
    WHATSAPP_TOKEN: str | None = None
    PHONE_NUMBER_ID: str | None = None
    GRAPH_URL: str = "https://graph.facebook.com/v20.0"
    
    # Configuración Redis (para sesiones temporales)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str | None = None
    
    # PostgreSQL (para datos persistentes de usuarios)
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "chat_bot_amstel_db"
    DB_USER: str = "sebas"
    DB_PASSWORD: str = "369369"
    
    # Configuración del concurso
    USER_TIMEOUT_MINUTES: int = 1  # Timeout de inactividad en minutos
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    class Config:
        env_file = ".env"

settings = Settings()
