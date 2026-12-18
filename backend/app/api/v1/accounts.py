from base64 import b64encode, urlsafe_b64encode
from collections import defaultdict, deque
from datetime import timedelta
from hashlib import sha256, scrypt
import hmac
from io import BytesIO
import re
import secrets
from threading import Lock
import time
from typing import Annotated, Literal
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_actor, get_transactional_session, AuthenticatedActor
from app.models import Merchant, User, MerchantSettings
from app.models.workspace import accounts, sessions, oauth
from app.db.base import utc_now
from app.services.common import audit_log

DB = Annotated[Session, Depends(get_transactional_session)]
Actor = Annotated[AuthenticatedActor, Depends(get_current_actor)]
router = APIRouter(tags=["accounts"])
attempts = defaultdict(deque)
guard = Lock()


def throttle(request):
    with guard:
        now = time.monotonic()
        hits = attempts[request.client.host]
        while hits and hits[0] < now-60:
            hits.popleft()
        if len(hits) >= 15:
            raise HTTPException(429, "Too many attempts. Try again shortly.")
        hits.append(now)


def derive(password, salt):
    return scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=3,
                  maxmem=67108864, dklen=32).hex()


def hashed(password):
    salt = secrets.token_hex(16)
    return salt + "." + derive(password, salt)


def matches(password, digest):
    salt, value = (digest or ('00'*16+'.')).split('.')
    return hmac.compare_digest(derive(password, salt), value)


def fingerprint(token):
    return sha256(token.encode()).hexdigest()


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    email: str = Field(max_length=254)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def email_key(cls, v):
        key = v.strip().casefold()
        if not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", key) or key.endswith(".invalid"):
            raise ValueError("Enter a valid email")
        return key


class Profile(Input):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1,max_length=160)
    shop: str = Field(min_length=1,max_length=160)
    phone: str = Field(default="",pattern=r"^(\+?[0-9 ()-]{7,24})?$")
    address: str = Field(default="",max_length=500)
    category: str = Field(default="",max_length=80)
    nature: str = Field(default="",max_length=100)
    city: str = Field(default="",max_length=100)
    gstin: str = Field(default="",pattern="^([0-9A-Z]{15})?$")
    language: Literal["English","Hindi","Kannada"]="English"
    notify: bool = True
    voice: bool = False
    goal: str = Field(default="",max_length=180)


class Registration(Credentials):
    profile: Profile


class Password(Input):
    current: str = Field(max_length=128)
    password: str = Field(min_length=10,max_length=128)


def issue(db, uid):
    token = "owner_"+secrets.token_urlsafe(40)
    db.execute(sessions.delete().where(sessions.c.expires<=utc_now()))
    db.execute(sessions.insert().values(digest=fingerprint(token), user_id=uid,
                                       expires=utc_now()+timedelta(hours=8)))
    return dict(access_token=token,expires_in=28800)


def create_owner(db, email, profile, password=None, google_id=None):
    if db.scalar(select(User.id).where(User.email==email)):
        raise HTTPException(409,"Email already registered. Sign in instead.")
    m = Merchant(name=profile.shop,owner_name=profile.name,phone=profile.phone,address=profile.address,
                 default_language=profile.language,email=email)
    db.add(m)
    db.flush()
    user=User(merchant_id=m.id,display_name=profile.name,email=email,role="owner")
    db.add_all([user,MerchantSettings(merchant_id=m.id,default_language=profile.language,
                                     notifications_enabled=profile.notify)])
    db.flush()
    try:
        db.execute(accounts.insert().values(user_id=user.id,email=email,password_hash=password,
                                            google_id=google_id,profile=profile.model_dump()))
    except IntegrityError:
        raise HTTPException(409,"Email already registered. Sign in instead.") from None
    db.add(audit_log(merchant_id=m.id,actor_type="user",actor_user_id=user.id,
                     action="account.created",entity_type="user",entity_id=user.id))
    return issue(db,user.id)


@router.post("/auth/register",status_code=201)
def register(data: Registration, request: Request, db: DB):
    throttle(request)
    if not re.fullmatch(r"\+?[0-9]{7,15}",data.profile.phone):
        raise HTTPException(422,"Enter 7 to 15 phone digits.")
    if not data.password.strip():
        raise HTTPException(422,"Choose a password with non-space characters.")
    return create_owner(db,data.email,data.profile,hashed(data.password))


@router.post("/auth/login")
def login(data: Credentials, request: Request, db: DB):
    throttle(request)
    account=db.execute(select(accounts).where(accounts.c.email==data.email)).first()
    if not matches(data.password,account.password_hash if account else None):
        raise HTTPException(401,"Invalid sign-in details")
    if not db.scalar(select(User.id).join(Merchant,User.merchant_id==Merchant.id).where(
            User.id==account.user_id,User.is_active,Merchant.is_active)):
        raise HTTPException(401,"Invalid sign-in details")
    return issue(db,account.user_id)


@router.post("/auth/logout")
def logout(actor: Actor,db: DB,request: Request):
    token=request.headers['authorization'].split()[-1]
    db.execute(delete(sessions).where(sessions.c.digest==fingerprint(token)))
    return {"signed_out":True}


def account_for(db,actor):
    return db.execute(select(accounts).where(accounts.c.user_id==actor.user.id)).first()


def owner(actor):
    if actor.user.role!='owner':
        raise HTTPException(403,"Owner access required")


def audit(db,actor,action,entity="user",key=None):
    db.add(audit_log(merchant_id=actor.merchant_id, actor_type="user",actor_user_id=actor.user.id,
                     action=action,entity_type=entity,entity_id=key or actor.user.id))


@router.post("/auth/password")
def password(data: Password, actor: Actor, db: DB,request: Request):
    throttle(request)
    account=account_for(db,actor)
    if not account or not matches(data.current,account.password_hash) or not data.password.strip():
        raise HTTPException(403,"Check your password")
    result=db.execute(update(accounts).where(accounts.c.user_id==actor.user.id,
        accounts.c.password_hash==account.password_hash).values(password_hash=hashed(data.password)))
    if result.rowcount!=1:
        raise HTTPException(409,"Sign in again")
    db.execute(delete(sessions).where(sessions.c.user_id==actor.user.id))
    audit(db,actor,"password.changed")
    return issue(db,actor.user.id)


@router.get("/profile")
def profile(actor: Actor,db: DB):
    a=account_for(db,actor)
    m=actor.merchant
    values=a.profile if a else Profile(name=actor.user.display_name,shop=m.name,address=m.address or "",phone=m.phone or "",notify=m.settings.notifications_enabled if m.settings else True,
        language=m.default_language).model_dump()
    return dict(**values,email=actor.user.email,demo=actor.user.email.endswith("@arthos-demo.invalid"),
                password_enabled=bool(a and a.password_hash))


def save(db,actor,data):
    a=account_for(db,actor)
    if a:
        db.execute(update(accounts).where(accounts.c.user_id==actor.user.id).values(profile=data))
    else:
        db.execute(accounts.insert().values(user_id=actor.user.id,email=actor.user.email,profile=data))


@router.patch("/profile")
def edit_profile(data: Profile,actor: Actor,db: DB):
    owner(actor)
    m=actor.merchant
    m.name,m.owner_name,m.address,m.phone,m.default_language=data.shop,data.name,data.address,data.phone,data.language
    actor.user.display_name=data.name
    if m.settings:
        m.settings.default_language=data.language
        m.settings.notifications_enabled=data.notify
    previous=account_for(db,actor)
    save(db,actor,dict(**data.model_dump(),avatar=previous.profile.get("avatar") if previous else None))
    audit(db,actor,"profile.saved")
    return profile(actor,db)


@router.post("/profile/avatar")
async def avatar(request: Request,actor: Actor,db: DB):
    owner(actor)
    mime=request.headers.get("content-type")
    value=None
    if mime!="application/x-remove":
        if mime not in {"image/png","image/jpeg","image/webp"}:
            raise HTTPException(415,"Choose PNG, JPEG or WebP")
        data=bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>2000000:
                raise HTTPException(413,"Image exceeds 2 MB")
            data.extend(chunk)
        try:
            with Image.open(BytesIO(data)) as image:
                if image.width*image.height>12000000 or Image.MIME[image.format]!=mime:
                    raise ValueError
                buf=BytesIO()
                ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"),(256,256)).save(buf,"JPEG",quality=85)
                value="data:image/jpeg;base64,"+b64encode(buf.getvalue()).decode()
        except Exception:
            raise HTTPException(422,"Invalid picture") from None
    values=profile(actor,db)
    for k in ("email","demo","password_enabled"):
        values.pop(k)
    save(db,actor,{**values,"avatar":value})
    audit(db,actor,"avatar.saved")
    return {"avatar":value}


def configured(config):
    return bool(config.google_client_id and config.google_client_id.strip()
                and config.google_client_secret and config.google_client_secret.get_secret_value().strip()
                and config.google_redirect_uri and config.google_redirect_uri.strip())


@router.get("/auth/google")
def google_config(request: Request):
    return {"enabled":configured(request.app.state.settings)}


@router.post("/auth/google/start")
def start_google(request: Request, db: DB):
    throttle(request)
    c=request.app.state.settings
    if not configured(c):
        raise HTTPException(503,"Google sign-in needs configuration")
    state,nonce,proof=(secrets.token_urlsafe(48) for _ in range(3))
    challenge=urlsafe_b64encode(sha256(proof.encode()).digest()).decode().rstrip("=")
    db.execute(oauth.delete().where(oauth.c.expires<utc_now()))
    db.execute(oauth.insert().values(state=fingerprint(state),nonce=nonce,proof=fingerprint(proof),
                                     expires=utc_now()+timedelta(minutes=5)))
    params=dict(client_id=c.google_client_id,redirect_uri=c.google_redirect_uri,response_type="code",
                prompt="select_account",scope="openid email profile",nonce=nonce,state=state,code_challenge=challenge,code_challenge_method="S256")
    return dict(url="https://accounts.google.com/o/oauth2/v2/auth?"+urlencode(params),state=state,proof=proof)


class Callback(Input):
    language: Literal["English","Hindi","Kannada"] = "English"
    code:str=Field(min_length=1,max_length=4096)
    state:str=Field(max_length=128)
    proof:str=Field(max_length=128)


@router.post("/auth/google/finish")
def finish_google(data: Callback,request: Request,db: DB):
    from google.oauth2.id_token import verify_oauth2_token
    from google.auth.transport.requests import Request as GoogleRequest
    throttle(request)
    c=request.app.state.settings
    if not configured(c):
        raise HTTPException(503,"Google sign-in needs configuration")
    # Consume before network I/O, including for denied or invalid exchanges.
    with request.app.state.session_factory.begin() as store:
        attempt = store.execute(oauth.delete().where(
            oauth.c.state == fingerprint(data.state), oauth.c.proof == fingerprint(data.proof),
            oauth.c.expires > utc_now()).returning(oauth.c.nonce)).first()
    if not attempt:
        raise HTTPException(400,"Invalid sign-in attempt")
    try:
        response=httpx.post("https://oauth2.googleapis.com/token",timeout=10,data=dict(
            code=data.code,client_id=c.google_client_id,client_secret=c.google_client_secret.get_secret_value(),
            redirect_uri=c.google_redirect_uri,code_verifier=data.proof,grant_type="authorization_code"))
        claims=verify_oauth2_token(response.raise_for_status().json()["id_token"],GoogleRequest(),c.google_client_id)
        if claims["nonce"]!=attempt.nonce or claims["email_verified"] is not True or not claims["sub"]:
            raise ValueError
        email=claims["email"].strip().casefold()
        if not isinstance(claims["sub"], str) or len(claims["sub"]) > 255:
            raise ValueError
        if len(email) > 254 or Credentials.email_key(email) != email:
            raise ValueError
    except Exception:
        raise HTTPException(401,"Google sign-in failed") from None
    uid=db.scalar(select(accounts.c.user_id).where(accounts.c.google_id==claims["sub"]))
    if uid:
        if not db.scalar(select(User.id).join(Merchant,User.merchant_id==Merchant.id).where(
                User.id==uid,User.is_active,Merchant.is_active)):
            raise HTTPException(401,"Google sign-in failed")
        return issue(db,uid)
    account = db.execute(select(accounts).where(accounts.c.email == email)).first()
    if account:
        if account.google_id or not account.password_hash:
            raise HTTPException(409, "Use the original sign-in method for this email.")
        # A verified email alone cannot grant access. Bind the pending subject
        # to this exact password account and a separate one-time secret.
        ticket = secrets.token_urlsafe(48)
        db.execute(oauth.insert().values(
            state=fingerprint("link:" + ticket), nonce=claims["sub"],
            proof=link_binding(account), expires=utc_now() + timedelta(minutes=5)))
        return dict(link_ticket=ticket, email=email)
    name = str(claims.get("name") or "").strip() or email
    profile = Profile(name=name[:160], shop="My business", language=data.language)
    return dict(**create_owner(db, email, profile, google_id=claims["sub"]), onboarding=True)


def link_binding(account):
    return fingerprint(f"owner:{account.user_id}:{account.email}:{account.password_hash}")


class LinkGoogle(Credentials):
    ticket: str = Field(min_length=64, max_length=64)


@router.post("/auth/google/link")
def link_google(data: LinkGoogle, request: Request, db: DB):
    throttle(request)
    account = db.execute(select(accounts).where(accounts.c.email == data.email)).first()
    if not matches(data.password, account.password_hash if account else None):
        raise HTTPException(401, "Invalid sign-in details")
    user = db.scalar(select(User).join(Merchant, User.merchant_id == Merchant.id).where(
        User.id == account.user_id, User.is_active, Merchant.is_active, User.email == account.email))
    if not user or account.google_id or not configured(request.app.state.settings):
        raise HTTPException(400, "Invalid sign-in attempt")
    pending = db.execute(oauth.delete().where(
        oauth.c.state == fingerprint("link:" + data.ticket),
        oauth.c.proof == link_binding(account), oauth.c.expires > utc_now()
    ).returning(oauth.c.nonce)).first()
    if not pending:
        raise HTTPException(400, "Invalid sign-in attempt")
    try:
        changed = db.execute(update(accounts).where(
            accounts.c.user_id == user.id, accounts.c.google_id.is_(None),
            accounts.c.password_hash == account.password_hash
        ).values(google_id=pending.nonce))
    except IntegrityError:
        raise HTTPException(409, "Use the original sign-in method for this email.") from None
    if changed.rowcount != 1:
        raise HTTPException(400, "Invalid sign-in attempt")
    db.add(audit_log(merchant_id=user.merchant_id, actor_type="user", actor_user_id=user.id,
                     action="account.google_linked", entity_type="user", entity_id=user.id))
    return issue(db, user.id)
