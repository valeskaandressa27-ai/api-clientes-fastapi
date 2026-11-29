"""Rotas REST de clientes; todas isoladas pela empresa da sessão."""
from typing import Annotated
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.cliente import ClienteCreate, ClienteListResponse, ClienteResponse, ClienteUpdate, ErroResponse
from app.security import exigir_usuario
from app.services.cliente import ClienteService

router = APIRouter(prefix="/api/clientes", tags=["Clientes"])

@router.post("", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED, summary="Criar um novo cliente",
             responses={409: {"model": ErroResponse, "description": "E-mail ou CPF já cadastrado nesta empresa"}})
def criar_cliente(dados: ClienteCreate, usuario: Annotated[dict, Depends(exigir_usuario)], db: Session = Depends(get_db)):
    return ClienteResponse.model_validate(ClienteService(db, usuario["empresa_id"]).criar_cliente(dados))

@router.get("", response_model=ClienteListResponse, summary="Listar clientes da empresa autenticada")
def listar_clientes(usuario: Annotated[dict, Depends(exigir_usuario)],
    pagina: int = Query(default=1, ge=1), tamanho_pagina: int = Query(default=10, ge=1, le=100),
    nome: str | None = Query(default=None), email: str | None = Query(default=None), db: Session = Depends(get_db)):
    itens, total = ClienteService(db, usuario["empresa_id"]).listar_clientes(pagina, tamanho_pagina, nome, email)
    return ClienteListResponse(total=total, pagina=pagina, tamanho_pagina=tamanho_pagina,
                               itens=[ClienteResponse.model_validate(item) for item in itens])

@router.get("/{cliente_id}", response_model=ClienteResponse, summary="Buscar cliente da empresa")
def buscar_cliente(cliente_id: int, usuario: Annotated[dict, Depends(exigir_usuario)], db: Session = Depends(get_db)):
    return ClienteResponse.model_validate(ClienteService(db, usuario["empresa_id"]).obter_cliente(cliente_id))

@router.put("/{cliente_id}", response_model=ClienteResponse, summary="Atualizar cliente da empresa")
def atualizar_cliente(cliente_id: int, dados: ClienteUpdate, usuario: Annotated[dict, Depends(exigir_usuario)], db: Session = Depends(get_db)):
    return ClienteResponse.model_validate(ClienteService(db, usuario["empresa_id"]).atualizar_cliente(cliente_id, dados))

@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir cliente da empresa")
def excluir_cliente(cliente_id: int, usuario: Annotated[dict, Depends(exigir_usuario)], db: Session = Depends(get_db)) -> None:
    ClienteService(db, usuario["empresa_id"]).excluir_cliente(cliente_id)
