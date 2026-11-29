"""Acesso aos clientes limitado à empresa autenticada."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.cliente import Cliente
from app.schemas.cliente import ClienteCreate, ClienteUpdate

class ClienteRepository:
    def __init__(self, db: Session, empresa_id: int) -> None:
        self.db = db
        self.empresa_id = empresa_id

    def criar(self, dados: ClienteCreate) -> Cliente:
        cliente = Cliente(empresa_id=self.empresa_id, **dados.model_dump())
        self.db.add(cliente); self.db.commit(); self.db.refresh(cliente)
        return cliente

    def buscar_por_id(self, cliente_id: int) -> Cliente | None:
        return self.db.scalar(select(Cliente).where(Cliente.id == cliente_id, Cliente.empresa_id == self.empresa_id))

    def buscar_por_email(self, email: str, excluir_id: int | None = None) -> Cliente | None:
        stmt = select(Cliente).where(Cliente.empresa_id == self.empresa_id, Cliente.email == email)
        if excluir_id is not None: stmt = stmt.where(Cliente.id != excluir_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def buscar_por_cpf(self, cpf: str, excluir_id: int | None = None) -> Cliente | None:
        stmt = select(Cliente).where(Cliente.empresa_id == self.empresa_id, Cliente.cpf == cpf)
        if excluir_id is not None: stmt = stmt.where(Cliente.id != excluir_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def listar(self, pagina: int, tamanho_pagina: int, nome: str | None = None, email: str | None = None) -> tuple[list[Cliente], int]:
        filtros = [Cliente.empresa_id == self.empresa_id]
        if nome: filtros.append(Cliente.nome.ilike(f"%{nome}%"))
        if email: filtros.append(Cliente.email.ilike(f"%{email}%"))
        total = self.db.scalar(select(func.count()).select_from(Cliente).where(*filtros)) or 0
        stmt = select(Cliente).where(*filtros).order_by(Cliente.id).offset((pagina - 1) * tamanho_pagina).limit(tamanho_pagina)
        return list(self.db.execute(stmt).scalars().all()), total

    def atualizar(self, cliente: Cliente, dados: ClienteUpdate) -> Cliente:
        for campo, valor in dados.model_dump().items(): setattr(cliente, campo, valor)
        self.db.commit(); self.db.refresh(cliente)
        return cliente

    def excluir(self, cliente: Cliente) -> None:
        self.db.delete(cliente); self.db.commit()
