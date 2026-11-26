"""Registration and email-verification HTTP endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import get_auth_repository, get_email_sender
from app.auth.email import EmailDeliveryError, EmailSender
from app.auth.repository import AuthenticationRepository, AuthenticationStorageError
from app.auth.schemas import (
    GenericAcceptedResponse,
    RegistrationRequest,
    VerificationRequest,
    VerificationResponse,
)
from app.auth.service import InvalidEmailError, RegistrationService
from app.auth.security import PasswordPolicyError, token_verifier
from app.auth.service import utc_now_naive


router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


@router.post(
    "/register",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=GenericAcceptedResponse,
)
def register(
    request: RegistrationRequest,
    repository: AuthenticationRepository = Depends(get_auth_repository),
    email_sender: EmailSender = Depends(get_email_sender),
) -> GenericAcceptedResponse:
    service = RegistrationService(repository, email_sender)
    try:
        service.register(request.email, request.password.get_secret_value())
    except InvalidEmailError:
        raise HTTPException(status_code=422, detail="Invalid email address.") from None
    except PasswordPolicyError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except EmailDeliveryError:
        raise HTTPException(
            status_code=503,
            detail="Registration email is temporarily unavailable.",
        ) from None
    except AuthenticationStorageError:
        raise HTTPException(
            status_code=503,
            detail="Registration is temporarily unavailable.",
        ) from None

    return GenericAcceptedResponse(
        message="If registration can continue, check your email for next steps."
    )


@router.post("/email/verify", response_model=VerificationResponse)
def verify_email(
    request: VerificationRequest,
    repository: AuthenticationRepository = Depends(get_auth_repository),
) -> VerificationResponse:
    try:
        verified = repository.consume_verification(
            token_verifier(request.token.get_secret_value()), utc_now_naive()
        )
    except AuthenticationStorageError:
        raise HTTPException(
            status_code=503,
            detail="Email verification is temporarily unavailable.",
        ) from None
    if not verified:
        raise HTTPException(
            status_code=400,
            detail="Verification token is invalid or expired.",
        )
    return VerificationResponse(status="verified")
