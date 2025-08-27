import os
import jwt
from datetime import datetime, timedelta
from typing import Dict, Optional
from pydantic import ValidationError
import jwt
# from app.core.config import settings
from schemas import  TokenBase, TokenUser, UserTokenData
from models import User


SECRET_KEY = "sakodokaodka"
TOKEN_TYPE = "bearer"
JWT_SUBJECT = "access"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440
REFRESH_TOKEN_EXPIRE_DAYS = 1


def create_token(
    content: Dict[str, str],
    secret_key: str,
    expires_delta: timedelta,
) -> str:
    """
    Generates a JWT token with expiration time.
    """
    to_encode = content.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update(TokenBase(exp=expire, sub=JWT_SUBJECT).model_dump())

    return jwt.encode(to_encode, secret_key, algorithm=ALGORITHM)

def create_token_for_user(user: User) -> UserTokenData:
    """
    Generates access and refresh tokens for a user.
    """
    user_data = user.model_dump()

    access_token = create_token(
        content=user_data,
        secret_key=SECRET_KEY,
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    refresh_token = create_token(
        content={"id": user.id},  # Refresh token only stores user ID
        secret_key=SECRET_KEY,
        expires_delta=timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )

    return UserTokenData(access_token=access_token, refresh_token=refresh_token)

def get_user_from_token(token: str) -> Optional[TokenUser]:
    """
    Decodes a JWT token and verifies its claims.
    """
    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        # Validate claims
        if decoded.get("sub") != JWT_SUBJECT:
            return None  # Invalid subject

        return TokenUser(**decoded)

    except jwt.ExpiredSignatureError:
        return None  # Token has expired
    except jwt.InvalidTokenError:
        return None  # Invalid token

def validate_token(token: str) -> bool:
    """
    Checks if a token is valid and not expired.
    """
    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        exp = decoded.get("exp")

        if exp and datetime.utcfromtimestamp(exp) < datetime.utcnow():
            return False  # Token is expired

        return True  # Token is valid

    except jwt.ExpiredSignatureError:
        return False  # Token expired
    except jwt.InvalidTokenError:
        return False  # Token invalid