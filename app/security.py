import hashlib, hmac, secrets
from typing import Any
from fastapi import HTTPException, Request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.empresa import Empresa
from app.models.usuario import Usuario

COOKIE_NAME = "cm_admin_session"
SESSION_MAX_AGE_SECONDS = 8 * 60 * 60
PBKDF2_ITERATIONS = 600_000

def hash_senha(senha: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, PBKDF2_ITERATIONS)
    return "pbkdf2_sha256$" + str(PBKDF2_ITERATIONS) + "$" + salt.hex() + "$" + digest.hex()

def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        algoritmo, iteracoes, salt_hex, digest_hex = senha_hash.split("$", 3)
        if algoritmo != "pbkdf2_sha256": return False
        calculado = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt_hex), int(iteracoes))
        return hmac.compare_digest(calculado.hex(), digest_hex)
    except (ValueError, TypeError): return False

def _serializer():
    secret = get_settings().auth_secret
    if not secret: raise HTTPException(status_code=503, detail="Autenticação ainda não configurada no servidor.")
    return URLSafeTimedSerializer(secret, salt="customer-management-session")

def autenticar_credenciais(db: Session, email: str, password: str) -> Usuario | None:
    cfg = get_settings(); normalized = email.strip().lower()
    usuario = db.scalar(select(Usuario).where(Usuario.email == normalized))
    if usuario is None and cfg.admin_username and cfg.admin_password and cfg.auth_secret:
        if hmac.compare_digest(normalized, cfg.admin_username.strip().lower()) and hmac.compare_digest(password, cfg.admin_password):
            empresa = Empresa(nome="Empresa administradora")
            db.add(empresa); db.flush()
            usuario = Usuario(empresa_id=empresa.id, nome="Administradora", email=normalized,
                senha_hash=hash_senha(password), papel="admin", ativo=True)
            db.add(usuario); db.commit(); db.refresh(usuario)
    if usuario and usuario.ativo and verificar_senha(password, usuario.senha_hash): return usuario
    return None

def criar_cookie_sessao(usuario: Usuario) -> str:
    return _serializer().dumps({"sub": usuario.email, "role": usuario.papel, "empresa_id": usuario.empresa_id})

def validar_sessao(request: Request) -> dict[str, Any]:
    token = request.cookies.get(COOKIE_NAME)
    if not token: raise HTTPException(status_code=401, detail="Autenticação necessária.")
    try: payload = _serializer().loads(token, max_age=SESSION_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired): raise HTTPException(status_code=401, detail="Sessão inválida ou expirada.") from None
    if not isinstance(payload, dict) or not payload.get("sub") or not isinstance(payload.get("empresa_id"), int):
        raise HTTPException(status_code=401, detail="Sessão inválida.")
    return payload

def exigir_admin(request: Request) -> dict[str, Any]:
    payload = validar_sessao(request)
    if payload.get("role") != "admin": raise HTTPException(status_code=403, detail="Acesso restrito ao administrador da empresa.")
    return payload

def exigir_usuario(request: Request) -> dict[str, Any]:
    return validar_sessao(request)
