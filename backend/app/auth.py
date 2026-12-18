"""Google ログイン（OAuth）と、ログインの状態の持ち方。

流れ：
  1. 画面の「Google でログイン」→ GET /api/auth/login
     → Google の同意画面へ送る（あとで戻ってくるための合言葉 state を、短い Cookie に入れておく）
  2. Google から GET /api/auth/callback?code=... に戻ってくる
     → code を Google に渡してトークンをもらい、そのトークンでメールアドレスを聞く
  3. メールアドレスから、名簿の人を決める
     → 決まれば、ログイン済みの印（JWT）を httpOnly の Cookie に入れる
     → まだ結びついていないメールアドレスなら、「あなたは名簿のだれですか」を選んでもらう

パスワードは扱いません。Cookie は httpOnly（JavaScript から読めない）にしているので、
画面の側のコードから合言葉を盗まれることがありません。

Google の値（クライアント ID など）が入っていないあいだは、手元用のログイン
（名簿から選ぶだけ）に切り替わります。ai.py の rule と同じ考え方で、
設定がそろっていなくても、画面の流れを最後まで試せるようにするためのものです。
本番では Google の値が入るので、手元用のログインは自動的に閉じます。
"""

from __future__ import annotations

import datetime as dt
import secrets
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Member
from app.schemas import MemberResponse

# Google の住所（https://accounts.google.com/.well-known/openid-configuration で確かめたもの）
GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

SESSION_COOKIE = "session"
STATE_COOKIE = "oauth_state"
# ログインしたままにする長さ
SESSION_HOURS = 12

router = APIRouter(prefix="/api/auth")


class MeResponse(BaseModel):
    """いまログインしている人。member が空のときは、名簿のだれかに結びつける操作が要る"""

    member: MemberResponse | None
    email: str
    # google：Google ログイン / dev：手元用のログイン
    auth_mode: str
    # member が空のときに、選べる名簿の人（まだだれにも結びついていない人）
    candidates: list[MemberResponse] = []


class DevLoginRequest(BaseModel):
    member_id: int


class BindRequest(BaseModel):
    member_id: int


# ---- ログインの印（JWT）を作る・読む ----


def _cookie_secure() -> bool:
    """本番（https）では、暗号化された通信のときだけ Cookie を送るようにする"""
    return settings.google_redirect_uri.startswith("https://")


def _require_jwt_secret() -> str:
    if not settings.jwt_secret:
        raise HTTPException(
            status_code=500,
            detail="JWT_SECRET が設定されていません（backend/.env に入れてください）",
        )
    return settings.jwt_secret


def issue_session(response: Response, member_id: int | None, email: str, mode: str) -> None:
    """ログインの印を作って、httpOnly の Cookie に入れる。

    member_id が空のときは、「メールアドレスは確かめたが、まだ名簿のだれかに結びついていない」状態です。
    """
    payload = {
        "sub": str(member_id) if member_id is not None else "",
        "email": email,
        "mode": mode,
        "exp": dt.datetime.now(dt.UTC) + dt.timedelta(hours=SESSION_HOURS),
    }
    token = jwt.encode(payload, _require_jwt_secret(), algorithm="HS256")
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=_cookie_secure(),
        samesite="lax",
        max_age=SESSION_HOURS * 3600,
        path="/",
    )


def read_session(token: str | None) -> dict | None:
    """Cookie のログインの印を読む。無い・壊れている・期限切れなら None"""
    if not token or not settings.jwt_secret:
        return None
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


# ---- API から使う「いまログインしている人」 ----


def current_member(
    db: Session = Depends(get_db),
    session: str | None = Cookie(default=None),
) -> Member:
    """ログインしている人を返す。ログインしていなければ 401。

    以前はヘッダー X-Member-Id で見る人を決めていましたが、だれでも書き換えられたため、
    httpOnly の Cookie に入れた JWT に差し替えました。
    """
    payload = read_session(session)
    if payload is None or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="ログインしてください")
    member = db.get(Member, int(payload["sub"]))
    if member is None:
        raise HTTPException(status_code=401, detail="その人は名簿にいません")
    return member


# ---- Google とやりとりする ----


def _fetch_email(code: str) -> str:
    """Google から受け取った code を、メールアドレスに換える"""
    with httpx.Client(timeout=10) as client:
        token_res = client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if token_res.status_code != 200:
            raise HTTPException(status_code=400, detail="Google からトークンを受け取れませんでした")
        access_token = token_res.json().get("access_token", "")

        user_res = client.get(
            GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}
        )
        if user_res.status_code != 200:
            raise HTTPException(status_code=400, detail="Google からユーザー情報を取れませんでした")
        info = user_res.json()

    email = str(info.get("email") or "").strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="メールアドレスを取れませんでした")
    if info.get("email_verified") is False:
        raise HTTPException(status_code=403, detail="確認されていないメールアドレスです")
    return email


def _may_bind(email: str) -> bool:
    """まだ名簿に結びついていないメールアドレスが、自分の行を選んでよいか"""
    return email in settings.allowed_email_list


# ---- API ----


@router.get("/login")
def login(response: Response) -> RedirectResponse:
    """Google の同意画面へ送る"""
    if not settings.google_login_enabled:
        raise HTTPException(status_code=400, detail="Google ログインは設定されていません")

    state = secrets.token_urlsafe(24)
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    redirect = RedirectResponse(f"{GOOGLE_AUTHORIZE_URL}?{urlencode(params)}", status_code=307)
    # 戻ってきたときに、同じ人からの続きかどうかを確かめるための合言葉
    redirect.set_cookie(
        STATE_COOKIE,
        state,
        httponly=True,
        secure=_cookie_secure(),
        samesite="lax",
        max_age=600,
        path="/",
    )
    return redirect


@router.get("/callback")
def callback(
    request: Request,
    code: str = "",
    state: str = "",
    db: Session = Depends(get_db),
    oauth_state: str | None = Cookie(default=None),
) -> RedirectResponse:
    """Google から戻ってきたところ"""
    if not settings.google_login_enabled:
        raise HTTPException(status_code=400, detail="Google ログインは設定されていません")
    if not code:
        raise HTTPException(status_code=400, detail="Google から code が届きませんでした")
    # 合言葉が合わないものは、別のサイトから仕掛けられたログインの可能性があるので受け付けない。
    # バイト列で比べるのは、compare_digest が ASCII 以外の文字で例外になるため
    if (
        not state
        or not oauth_state
        or not secrets.compare_digest(state.encode("utf-8"), oauth_state.encode("utf-8"))
    ):
        raise HTTPException(status_code=400, detail="ログインの途中で情報が合わなくなりました")

    email = _fetch_email(code)
    member = db.scalars(select(Member).where(Member.email == email)).first()

    if member is None and not _may_bind(email):
        raise HTTPException(status_code=403, detail="このメールアドレスは、まだ使えません")

    redirect = RedirectResponse("/", status_code=303)
    issue_session(redirect, member.id if member else None, email, "google")
    redirect.delete_cookie(STATE_COOKIE, path="/")
    return redirect


@router.get("/dev-members", response_model=list[MemberResponse])
def dev_members(db: Session = Depends(get_db)) -> list[Member]:
    """手元用のログインで選ぶための名簿。Google の値が入っていないときだけ返す"""
    if settings.google_login_enabled:
        raise HTTPException(status_code=404, detail="手元用のログインは使えません")
    return list(db.scalars(select(Member).order_by(Member.id)))


@router.post("/dev-login", response_model=MeResponse)
def dev_login(
    payload: DevLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> MeResponse:
    """手元用のログイン。Google の値が入っていないときだけ使える"""
    if settings.google_login_enabled:
        raise HTTPException(status_code=404, detail="手元用のログインは使えません")
    member = db.get(Member, payload.member_id)
    if member is None:
        raise HTTPException(status_code=400, detail="その人は名簿にいません")

    issue_session(response, member.id, member.email or "", "dev")
    return MeResponse(
        member=MemberResponse.model_validate(member), email=member.email or "", auth_mode="dev"
    )


@router.post("/bind", response_model=MeResponse)
def bind(
    payload: BindRequest,
    response: Response,
    db: Session = Depends(get_db),
    session: str | None = Cookie(default=None),
) -> MeResponse:
    """初めてログインした人が、名簿の自分の行にメールアドレスを結びつける"""
    claims = read_session(session)
    if claims is None:
        raise HTTPException(status_code=401, detail="ログインしてください")
    if claims.get("sub"):
        raise HTTPException(status_code=400, detail="すでに名簿の人と結びついています")

    email = str(claims.get("email") or "")
    if not _may_bind(email):
        raise HTTPException(status_code=403, detail="このメールアドレスは、まだ使えません")

    member = db.get(Member, payload.member_id)
    if member is None:
        raise HTTPException(status_code=400, detail="その人は名簿にいません")
    if member.email:
        raise HTTPException(status_code=409, detail="その人には、別のアドレスが結びついています")

    member.email = email
    db.commit()
    db.refresh(member)

    issue_session(response, member.id, email, str(claims.get("mode") or "google"))
    return MeResponse(
        member=MemberResponse.model_validate(member), email=email, auth_mode="google"
    )


@router.get("/me", response_model=MeResponse)
def me(db: Session = Depends(get_db), session: str | None = Cookie(default=None)) -> MeResponse:
    """いまログインしている人。画面が開いたときに呼ぶ"""
    claims = read_session(session)
    if claims is None:
        raise HTTPException(status_code=401, detail="ログインしてください")

    email = str(claims.get("email") or "")
    mode = str(claims.get("mode") or "google")
    sub = claims.get("sub")

    if sub:
        member = db.get(Member, int(sub))
        if member is None:
            raise HTTPException(status_code=401, detail="その人は名簿にいません")
        return MeResponse(
            member=MemberResponse.model_validate(member), email=email, auth_mode=mode
        )

    # まだ名簿のだれかに結びついていない。まだ空いている人を候補として返す
    free = db.scalars(select(Member).where(Member.email.is_(None)).order_by(Member.id))
    return MeResponse(
        member=None,
        email=email,
        auth_mode=mode,
        candidates=[MemberResponse.model_validate(m) for m in free],
    )


@router.get("/config")
def auth_config() -> dict[str, bool]:
    """画面が、どのログインの出し方をすればよいかを知るためのもの"""
    return {"google_login_enabled": settings.google_login_enabled}


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")
