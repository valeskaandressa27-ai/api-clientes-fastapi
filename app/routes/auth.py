import hashlib, logging, secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.database.session import get_db
from app.models.empresa import Empresa
from app.models.usuario import Usuario, TokenAcesso
from app.security import COOKIE_NAME, SESSION_MAX_AGE_SECONDS, autenticar_credenciais, criar_cookie_sessao, exigir_admin, exigir_usuario, hash_senha
from app.services.email import enviar_email

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])

class LoginRequest(BaseModel):
    username: EmailStr
    password: str = Field(min_length=1, max_length=1024)
class EmailRequest(BaseModel):
    email: EmailStr
class ResetRequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    senha: str = Field(min_length=12, max_length=128)
class ConviteRequest(BaseModel):
    email: EmailStr
    nome: str = Field(min_length=2, max_length=120)
class CadastroPublicoRequest(BaseModel):
    empresa: str = Field(min_length=2, max_length=160)
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=12, max_length=128)
class CadastroConviteRequest(ResetRequest):
    nome: str = Field(min_length=2, max_length=120)

def _novo_token(db: Session, email: str, finalidade: str, minutos: int, empresa_id: int | None = None) -> str:
    token = secrets.token_urlsafe(32)
    db.add(TokenAcesso(empresa_id=empresa_id, email=email, token_hash=hashlib.sha256(token.encode()).hexdigest(),
        finalidade=finalidade, expira_em=datetime.now(timezone.utc)+timedelta(minutes=minutos)))
    db.commit()
    return token

def _consumir_token(db: Session, token: str, finalidade: str) -> TokenAcesso:
    digest = hashlib.sha256(token.encode()).hexdigest()
    registro = db.scalar(select(TokenAcesso).where(TokenAcesso.token_hash == digest,
        TokenAcesso.finalidade == finalidade, TokenAcesso.usado_em.is_(None)).with_for_update())
    agora = datetime.now(timezone.utc)
    if not registro or registro.expira_em.replace(tzinfo=timezone.utc) <= agora:
        raise HTTPException(status_code=400, detail="Link inválido ou expirado. Solicite um novo.")
    registro.usado_em = agora
    return registro

@router.post("/login")
def login(dados: LoginRequest, response: Response, db: Session = Depends(get_db)):
    cfg = get_settings()
    if not cfg.auth_secret: raise HTTPException(status_code=503, detail="Autenticação ainda não configurada no servidor.")
    usuario = autenticar_credenciais(db, dados.username, dados.password)
    if not usuario: raise HTTPException(status_code=401, detail="E-mail ou senha inválidos.")
    response.set_cookie(key=COOKIE_NAME, value=criar_cookie_sessao(usuario), max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True, secure=cfg.is_production, samesite="strict", path="/")
    return {"message": "Autenticado com sucesso."}

@router.get("/me")
def me(payload: Annotated[dict, Depends(exigir_usuario)]):
    return {"authenticated": True, "role": payload["role"], "email": payload["sub"], "empresa_id": payload["empresa_id"]}

@router.post("/logout")
def logout(response: Response):
    cfg = get_settings()
    response.delete_cookie(key=COOKIE_NAME, path="/", httponly=True, secure=cfg.is_production, samesite="strict")
    return {"message": "Sessão encerrada."}

@router.post("/register", status_code=201)
def register(dados: CadastroPublicoRequest, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    if db.scalar(select(Usuario.id).where(Usuario.email == email)):
        raise HTTPException(status_code=409, detail="Já existe uma conta com este e-mail.")
    empresa = Empresa(nome=dados.empresa.strip())
    try:
        db.add(empresa); db.flush()
        usuario = Usuario(empresa_id=empresa.id, nome=dados.nome.strip(), email=email,
            senha_hash=hash_senha(dados.senha), papel="admin", ativo=True)
        db.add(usuario); db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Não foi possível concluir o cadastro. Verifique se o e-mail já está em uso.") from None
    return {"message": "Empresa cadastrada. Você já pode entrar com seu e-mail e senha."}

@router.post("/forgot-password")
def forgot_password(dados: EmailRequest, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    usuario = db.scalar(select(Usuario).where(Usuario.email == email, Usuario.ativo.is_(True)))
    cfg = get_settings()
    if not all((cfg.smtp_host, cfg.smtp_user, cfg.smtp_password, cfg.smtp_from)):
        raise HTTPException(status_code=503, detail="Serviço de e-mail ainda não configurado no servidor.")
    if not usuario and cfg.admin_username and email == cfg.admin_username.strip().lower() and cfg.admin_password:
        empresa = Empresa(nome="Empresa administradora"); db.add(empresa); db.flush()
        usuario = Usuario(empresa_id=empresa.id, nome="Administradora", email=email,
            senha_hash=hash_senha(cfg.admin_password), papel="admin", ativo=True)
        db.add(usuario); db.commit()
    if usuario:
        recente = db.scalar(select(TokenAcesso).where(TokenAcesso.email == email, TokenAcesso.finalidade == "reset",
            TokenAcesso.criado_em >= datetime.now(timezone.utc) - timedelta(minutes=3)))
        if not recente:
            token = _novo_token(db, email, "reset", 30, usuario.empresa_id)
            link = cfg.app_base_url.rstrip("/") + "/redefinir-senha?token=" + token
            enviar_email(email, "Recuperação de senha - Customer Management",
                "O link para redefinir sua senha expira em 30 minutos e só pode ser usado uma vez:\n\n" + link)
    return {"message": "Se o e-mail estiver cadastrado, você receberá instruções para recuperar o acesso."}

@router.post("/reset-password")
def reset_password(dados: ResetRequest, db: Session = Depends(get_db)):
    registro = _consumir_token(db, dados.token, "reset")
    usuario = db.scalar(select(Usuario).where(Usuario.email == registro.email, Usuario.empresa_id == registro.empresa_id))
    if not usuario: raise HTTPException(status_code=400, detail="Solicitação inválida.")
    usuario.senha_hash = hash_senha(dados.senha); db.commit()
    return {"message": "Senha alterada. Faça login com a nova senha."}

@router.post("/invitations", status_code=202)
def convidar_usuario(dados: ConviteRequest, sessao: Annotated[dict, Depends(exigir_admin)], db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    if db.scalar(select(Usuario.id).where(Usuario.email == email)):
        raise HTTPException(status_code=409, detail="Já existe uma conta com esse e-mail.")
    cfg = get_settings()
    if not all((cfg.smtp_host, cfg.smtp_user, cfg.smtp_password, cfg.smtp_from)):
        raise HTTPException(status_code=503, detail="Serviço de e-mail ainda não configurado no servidor.")
    token = _novo_token(db, email, "invite", 1440, sessao["empresa_id"])
    link = cfg.app_base_url.rstrip("/") + "/cadastro?token=" + token
    enviar_email(email, "Convite de acesso - Customer Management",
        "Olá, " + dados.nome + ". Seu convite expira em 24 horas e só pode ser usado uma vez:\n\n" + link)
    return {"message": "Convite enviado."}

@router.post("/register-invitation", status_code=201)
def register_invitation(dados: CadastroConviteRequest, db: Session = Depends(get_db)):
    registro = _consumir_token(db, dados.token, "invite")
    if not registro.empresa_id: raise HTTPException(status_code=400, detail="Convite inválido.")
    if db.scalar(select(Usuario.id).where(Usuario.email == registro.email)):
        raise HTTPException(status_code=409, detail="Já existe uma conta com esse e-mail.")
    db.add(Usuario(empresa_id=registro.empresa_id, nome=dados.nome.strip(), email=registro.email,
        senha_hash=hash_senha(dados.senha), papel="usuario", ativo=True))
    db.commit()
    return {"message": "Cadastro concluído. Agora você pode entrar."}
