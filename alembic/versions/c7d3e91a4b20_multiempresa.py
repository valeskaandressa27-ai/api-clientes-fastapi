from alembic import op
import sqlalchemy as sa

revision = "c7d3e91a4b20"
down_revision = "8b2f1a6c9d10"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("empresas"):
        op.create_table(
            "empresas",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("nome", sa.String(160), nullable=False),
            sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )

    # Preserve any pre-existing single-tenant records under one legacy company.
    legacy_users = bind.execute(sa.text("SELECT COUNT(*) FROM usuarios")).scalar_one()
    legacy_clients = bind.execute(sa.text("SELECT COUNT(*) FROM clientes")).scalar_one()
    legacy_company_id = None
    if legacy_users or legacy_clients:
        legacy_company_id = bind.execute(
            sa.text("INSERT INTO empresas (nome) VALUES (:nome) RETURNING id"),
            {"nome": "Empresa existente"},
        ).scalar_one()

    for table in ("usuarios", "clientes"):
        inspector = sa.inspect(bind)
        cols = {c["name"] for c in inspector.get_columns(table)}
        if "empresa_id" not in cols:
            op.add_column(table, sa.Column("empresa_id", sa.Integer(), nullable=True))
        if legacy_company_id is not None:
            bind.execute(sa.text(f"UPDATE {table} SET empresa_id = :empresa_id WHERE empresa_id IS NULL"),
                         {"empresa_id": legacy_company_id})
        op.alter_column(table, "empresa_id", existing_type=sa.Integer(), nullable=False)
        inspector = sa.inspect(bind)
        fks = {fk["name"] for fk in inspector.get_foreign_keys(table)}
        fk_name = f"fk_{table}_empresa_id_empresas"
        if fk_name not in fks:
            op.create_foreign_key(fk_name, table, "empresas", ["empresa_id"], ["id"], ondelete="CASCADE")

    # Add tenant lookup indexes for authenticated request scoping.\n    op.create_index("ix_usuarios_empresa_id", "usuarios", ["empresa_id"], unique=False)\n    op.create_index("ix_clientes_empresa_id", "clientes", ["empresa_id"], unique=False)\n    op.create_index("ix_tokens_acesso_empresa_id", "tokens_acesso", ["empresa_id"], unique=False)\n\n    # Remove global client uniqueness and replace it with tenant-scoped uniqueness.
    inspector = sa.inspect(bind)
    for index in inspector.get_indexes("clientes"):
        if index.get("unique") and index.get("column_names") in (["email"], ["cpf"]):
            op.drop_index(index["name"], table_name="clientes")
    op.create_index("ix_clientes_empresa_email", "clientes", ["empresa_id", "email"], unique=True)
    op.create_index("ix_clientes_empresa_cpf", "clientes", ["empresa_id", "cpf"], unique=True)

    inspector = sa.inspect(bind)
    token_cols = {c["name"] for c in inspector.get_columns("tokens_acesso")}
    if "empresa_id" not in token_cols:
        op.add_column("tokens_acesso", sa.Column("empresa_id", sa.Integer(), nullable=True))
        op.create_foreign_key("fk_tokens_acesso_empresa_id_empresas", "tokens_acesso", "empresas",
                              ["empresa_id"], ["id"], ondelete="CASCADE")

def downgrade():
    op.drop_constraint("fk_tokens_acesso_empresa_id_empresas", "tokens_acesso", type_="foreignkey")
    op.drop_column("tokens_acesso", "empresa_id")
    op.drop_index("ix_tokens_acesso_empresa_id", table_name="tokens_acesso")\n    op.drop_index("ix_clientes_empresa_id", table_name="clientes")\n    op.drop_index("ix_usuarios_empresa_id", table_name="usuarios")\n    op.drop_index("ix_clientes_empresa_cpf", table_name="clientes")
    op.drop_index("ix_clientes_empresa_email", table_name="clientes")
    op.create_index("ix_clientes_email", "clientes", ["email"], unique=True)
    op.create_index("ix_clientes_cpf", "clientes", ["cpf"], unique=True)
    for table in ("clientes", "usuarios"):
        op.drop_constraint(f"fk_{table}_empresa_id_empresas", table, type_="foreignkey")
        op.drop_column(table, "empresa_id")
    op.drop_table("empresas")
