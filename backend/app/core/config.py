import os

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # ======================================
    # Application configuration
    # ======================================

    APP_NAME: str = "Medical Record Continuity System"
    APP_VERSION: str = "1.0.0"

    APP_ENV: Literal[
        "development",
        "testing",
        "production",
    ] = "development"

    DEBUG: bool = False

    # ======================================
    # Database configuration
    # ======================================

    DB_HOST: str = "localhost"
    DB_PORT: int = Field(default=3306, ge=1, le=65535)
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: SecretStr

    # ======================================
    # Frontend configuration
    # ======================================

    FRONTEND_URL: str = "http://localhost:5173"

    # ======================================
    # OTP configuration
    # ======================================

    OTP_SECRET_KEY: SecretStr

    OTP_LENGTH: int = Field(
        default=6,
        ge=6,
        le=8,
    )

    OTP_EXPIRY_MINUTES: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    OTP_MAX_ATTEMPTS: int = Field(
        default=5,
        ge=1,
        le=5,
    )

    OTP_RESEND_COOLDOWN_SECONDS: int = Field(
        default=60,
        ge=30,
        le=300,
    )

    OTP_SIMULATION_ENABLED: bool = False

    # ======================================
    # Session configuration
    # ======================================

    PATIENT_SESSION_HOURS: int = Field(
        default=24,
        ge=1,
        le=24,
    )

    DOCTOR_SESSION_HOURS: int = Field(
        default=8,
        ge=1,
        le=12,
    )

    SESSION_TOKEN_BYTES: int = Field(
        default=32,
        ge=32,
        le=64,
    )

    # ======================================
    # Patient access configuration
    # ======================================

    PATIENT_ACCESS_MINUTES: int = Field(
        default=30,
        ge=5,
        le=60,
    )

    ALLOW_DOB_AUTHENTICATION: bool = False

    # ======================================
    # Cookie configuration
    # ======================================

    SESSION_COOKIE_NAME: str = "mrc_session"
    CSRF_COOKIE_NAME: str = "mrc_csrf"

    COOKIE_SECURE: bool = True

    COOKIE_SAMESITE: Literal[
        "lax",
        "strict",
        "none",
    ] = "lax"

    COOKIE_PATH: Literal["/"] = "/"

    # ======================================
    # CSRF configuration
    # ======================================

    CSRF_HEADER_NAME: str = "X-CSRF-Token"

    CSRF_TOKEN_BYTES: int = Field(
        default=32,
        ge=32,
        le=64,
    )

    # ======================================
    # Environment configuration
    # ======================================

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    # ======================================
    # Secret validation
    # ======================================

    @field_validator("OTP_SECRET_KEY")
    @classmethod
    def validate_otp_secret(
        cls,
        value: SecretStr,
    ) -> SecretStr:

        secret = value.get_secret_value()

        if len(secret) != 64:
            raise ValueError(
                "OTP_SECRET_KEY must contain exactly "
                "64 hexadecimal characters."
            )

        try:
            secret_bytes = bytes.fromhex(secret)
        except ValueError:
            raise ValueError(
                "OTP_SECRET_KEY must be a valid "
                "hexadecimal secret."
            ) from None

        if len(secret_bytes) != 32:
            raise ValueError(
                "OTP_SECRET_KEY must represent 32 bytes."
            )

        return value

    # ======================================
    # Security configuration validation
    # ======================================

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":

        if self.SESSION_COOKIE_NAME == self.CSRF_COOKIE_NAME:
            raise ValueError(
                "Session and CSRF cookie names must differ."
            )

        if self.COOKIE_SAMESITE == "none":
            if not self.COOKIE_SECURE:
                raise ValueError(
                    "SameSite=None requires secure cookies."
                )

        if self.APP_ENV == "production":

            if self.DEBUG:
                raise ValueError(
                    "DEBUG must be disabled in production."
                )

            if not self.COOKIE_SECURE:
                raise ValueError(
                    "Secure cookies are required in production."
                )

            if self.OTP_SIMULATION_ENABLED:
                raise ValueError(
                    "OTP simulation is prohibited in production."
                )

            if self.ALLOW_DOB_AUTHENTICATION:
                raise ValueError(
                    "DOB authentication is prohibited in production."
                )

            if not self.FRONTEND_URL.startswith("https://"):
                raise ValueError(
                    "Production frontend URL must use HTTPS."
                )

        return self

    # ======================================
    # Database connection URL
    # ======================================

    @property
    def database_url(self) -> URL:

        return URL.create(
            drivername="mysql+pymysql",
            username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(),
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
            query={"charset": "utf8mb4"},
        )

    # ======================================
    # Environment helper properties
    # ======================================

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"

    @property
    def is_testing(self) -> bool:
        return self.APP_ENV == "testing"

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"



@lru_cache
def get_settings() -> Settings:

    environment_file = os.environ.get(
        "MRC_ENV_FILE",
        ".env",
    )

    allowed_files = {
        ".env",
        ".env.test",
    }

    if environment_file not in allowed_files:

        raise RuntimeError(
            "Unsupported environment configuration file."
        )

    selected_file = BASE_DIR / environment_file

    if not selected_file.is_file():

        raise RuntimeError(
            f"Configuration file not found: "
            f"{environment_file}"
        )

    configuration = Settings(
        _env_file=selected_file
    )

    if environment_file == ".env.test":

        if (
            configuration.APP_ENV != "testing"
            or configuration.DB_NAME
            != "medical_record_continuity_test"
            or configuration.DB_USER != "medical_test"
            or configuration.DB_HOST
            not in ("localhost", "127.0.0.1")
        ):

            raise RuntimeError(
                "Unsafe test database configuration."
            )

    elif configuration.APP_ENV == "testing":

        raise RuntimeError(
            "Testing requires the .env.test file."
        )

    return configuration


settings = get_settings()
