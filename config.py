from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Carrega as variáveis do arquivo .env
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    ADO_ORG: str
    ADO_PROJECT: str
    ADO_PAT: str

    # O delay (em segundos) que o scheduler vai esperar
    VALIDATION_DELAY_SECONDS: int = 300  # Padrão de 5 min se não estiver no .env


# Cria uma instância única que será usada por todo o app
settings = Settings()