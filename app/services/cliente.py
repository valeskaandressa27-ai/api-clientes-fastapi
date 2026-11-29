"""Regras de negócio de clientes com isolamento por empresa."""
from sqlalchemy.orm import Session
from app.core.exceptions import ClienteNaoEncontradoError, CpfDuplicadoError, EmailDuplicadoError
from app.models.cliente import Cliente
from app.repositories.cliente import ClienteRepository
from app.schemas.cliente import ClienteCreate, ClienteUpdate

class ClienteService:
    def __init__(self, db: Session, empresa_id: int) -> None:
        self.repo = ClienteRepository(db, empresa_id)

    def criar_cliente(self, dados: ClienteCreate) -> Cliente:
        if self.repo.buscar_por_email(dados.email): raise EmailDuplicadoError("já existe um cliente com este e-mail nesta empresa")
        if self.repo.buscar_por_cpf(dados.cpf): raise CpfDuplicadoError("já existe um cliente com este CPF nesta empresa")
        return self.repo.criar(dados)

    def obter_cliente(self, cliente_id: int) -> Cliente:
        cliente = self.repo.buscar_por_id(cliente_id)
        if cliente is None: raise ClienteNaoEncontradoError(f"cliente com id {cliente_id} não encontrado")
        return cliente

    def listar_clientes(self, pagina: int, tamanho_pagina: int, nome: str | None = None, email: str | None = None):
        return self.repo.listar(pagina, tamanho_pagina, nome, email)

    def atualizar_cliente(self, cliente_id: int, dados: ClienteUpdate) -> Cliente:
        cliente = self.obter_cliente(cliente_id)
        if self.repo.buscar_por_email(dados.email, excluir_id=cliente_id): raise EmailDuplicadoError("já existe um cliente com este e-mail nesta empresa")
        if self.repo.buscar_por_cpf(dados.cpf, excluir_id=cliente_id): raise CpfDuplicadoError("já existe um cliente com este CPF nesta empresa")
        return self.repo.atualizar(cliente, dados)

    def excluir_cliente(self, cliente_id: int) -> None:
        self.repo.excluir(self.obter_cliente(cliente_id))
