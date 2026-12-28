from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StringConstraints

from app.core.dependencies import CurrentUser, Database, unauthorized
from app.services import auth

router = APIRouter(prefix="/auth", tags=["회원"])
NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Password = Annotated[str, StringConstraints(pattern=r"\S")]


class Credentials(BaseModel):
    username: NonBlank
    password: Password


class Registration(Credentials):
    nickname: NonBlank


class Member(BaseModel):
    nickname: str
    role: Literal["fan", "manager"]


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


@router.post("/register", status_code=201, response_model=Member,
             responses={409: {"description": "아이디 중복"}})
def register(body: Registration, db: Database) -> dict:
    member = auth.register(db, body.username, body.password, body.nickname)
    if member is None:
        raise HTTPException(409, "이미 사용 중인 아이디입니다.")
    return member


@router.post("/login", response_model=Token,
             responses={401: {"description": "아이디 또는 비밀번호 불일치"}})
def login(body: Credentials, db: Database) -> Token:
    token = auth.login(db, body.username, body.password)
    if token is None:
        raise unauthorized("아이디 또는 비밀번호가 올바르지 않습니다.")
    return Token(access_token=token)


@router.get("/me", response_model=Member, responses={401: {"description": "인증 실패"}})
def me(user: CurrentUser) -> dict:
    return user
