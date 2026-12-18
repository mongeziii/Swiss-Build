"""Authentication (PBKDF2 + signed expiring tokens), RBAC and audit helpers. Stdlib only."""
import base64, hashlib, hmac, json, os, time
from datetime import datetime
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from .config import get_settings
from .database import get_db
from .models import Employee, AuditLog

TOKEN_TTL = 8 * 3600

# role -> permissions. Least privilege: the auditor can read logs but not business content.
ROLE_PERMISSIONS = {
    "director": {"dashboard", "ai", "reports", "documents", "documents_confidential", "automation",
                 "approvals", "audit", "settings", "projects", "m365", "mcp", "business_data"},
    "manager": {"dashboard", "ai", "reports", "documents", "automation", "projects", "m365", "mcp", "business_data"},
    "staff": {"dashboard", "documents"},
    "auditor": {"dashboard", "audit"},
}


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_b64, _ = stored.split("$")
        return hmac.compare_digest(hash_password(password, base64.b64decode(salt_b64)), stored)
    except Exception:
        return False


def _sign(data: bytes) -> str:
    key = get_settings().secret_key.encode()
    return base64.urlsafe_b64encode(hmac.new(key, data, hashlib.sha256).digest()).decode()


def create_token(employee_id: int, role: str) -> str:
    payload = base64.urlsafe_b64encode(json.dumps({"sub": employee_id, "role": role, "exp": time.time() + TOKEN_TTL}).encode()).decode()
    return f"{payload}.{_sign(payload.encode())}"


def decode_token(token: str) -> dict:
    try:
        payload, sig = token.split(".")
        if not hmac.compare_digest(sig, _sign(payload.encode())):
            raise ValueError("bad signature")
        data = json.loads(base64.urlsafe_b64decode(payload.encode()))
        if data["exp"] < time.time():
            raise ValueError("expired")
        return data
    except Exception:
        raise HTTPException(401, "Invalid or expired token")


def audit(db: Session, actor: str, action: str, resource: str = "", outcome: str = "ok", detail: str = ""):
    db.add(AuditLog(actor=actor, action=action, resource=resource, outcome=outcome, detail=detail[:2000]))
    db.commit()


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> Employee:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing bearer token")
    data = decode_token(authorization[7:])
    user = db.get(Employee, data["sub"])
    if not user or not user.active:
        raise HTTPException(401, "Unknown or inactive user")
    return user


def require(permission: str):
    """FastAPI dependency factory enforcing a permission; denials are audited."""
    def dep(user: Employee = Depends(current_user), db: Session = Depends(get_db)) -> Employee:
        if permission not in ROLE_PERMISSIONS.get(user.role, set()):
            audit(db, user.email, "access_denied", permission, "denied")
            raise HTTPException(403, f"Role '{user.role}' lacks permission '{permission}'")
        return user
    return dep


def can_view_classification(role: str, classification: str) -> bool:
    if classification == "confidential":
        return "documents_confidential" in ROLE_PERMISSIONS.get(role, set())
    return "documents" in ROLE_PERMISSIONS.get(role, set())
