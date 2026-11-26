"""Request and response shapes for registration and email verification."""

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class RegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: SecretStr


class VerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: SecretStr


class GenericAcceptedResponse(BaseModel):
    message: str


class VerificationResponse(BaseModel):
    status: str
