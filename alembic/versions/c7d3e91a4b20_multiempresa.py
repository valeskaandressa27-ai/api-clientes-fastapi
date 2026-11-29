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

    # Add tenant columns before creating indexes or foreign keys.
    for table in ("usuarios", "clientes", "tokens_acesso"):
        inspector = sa.inspect(bind)
        columns = {column["name"] for column in inspector.get_columns(table)}
        if "empresa_id" not in columns:
            op.add_column(table, sa.Column("empresa_id", sa.Integer(), nullable=True))

    # Preserve legacy rows under one company, including outstanding tokens.
    legacy_rows = bind.execute(sa.text("""
        SELECT
          (SELECT COUNT(*) FROM usuarios WHERE empresa_id IS NULL) +
          (SELECT COUNT(*) FROM clientes WHERE empresa_id IS NULL) +
          (SELECT COUNT(*) FROM tokens_acesso WHERE empresa_id IS NULL)
    """)).scalar_one()

    legacy_company_id = None
    if legacy_rows:
        legacy_company_id = bind.execute(
            sa.text("INSERT INTO empresas (nome) VALUES (:nome) RETURNING id"),
            {"nome": "Empresa existente"},
        ).scalar_one()

        bind.execute(
            sa.text("UPDATE usuarios SET empresa_id = :empresa_id WHERE empresa_id IS NULL"),
            {"empresa_id": legacy_company_id},
        )
        bind.execute(
            sa.text("UPDATE clientes SET empresa_id = :empresa_id WHERE empresa_id IS NULL"),
            {"empresa_id": legacy_company_id},
        )
        # Tokens are scoped to their matching user when possible.
        bind.execute(sa.text("""
            UPDATE tokens_acesso AS token
            SET empresa_id = usuario.empresa_id
            FROM usuarios AS usuario
            WHERE token.empresa_id IS NULL AND lower(token.email) = lower(usuario.email)
        """))
        bind.execute(
            sa.text("UPDATE tokens_acesso SET empresa_id = :empresa_id WHERE empresa_id IS NULL"),
            {"empresa_id": legacy_company_id},
        )

    # Existing users and customers must always belong to a company.
    for table in ("usuarios", "clientes"):
        op.alter_column(table, "empresa_id", existing_type=sa.Integer(), nullable=False)

    # Tokens can remain nullable for compatibility with tokens created before
    # tenant association; new application code always writes empresa_id.
    for table in ("usuarios", "clientes", "tokens_acesso"):
        inspector = sa.inspect(bind)
        foreign_keys = {fk.get("name") for fk in inspector.get_foreign_keys(table)}
        fk_name = f"fk_{table}_empresa_id_empresas"
        if fk_name not in foreign_keys:
            op.create_foreign_key(
                fk_name, table, "empresas", ["empresa_id"], ["id"], ondelete="CASCADE"
            )

    # Tenant lookup indexes. Check first so the migration is safe to resume.
    for table in ("usuarios", "clientes", "tokens_acesso"):
        index_name = f"ix_{table}_empresa_id"
        inspector = sa.inspect(bind)
        if not inspector.has_index(table, index_name):
            op.create_index(index_name, table, ["empresa_id"], unique=False)

    # Replace global customer uniqueness with company-scoped uniqueness.
    inspector = sa.inspect(bind)
    for index in inspector.get_indexes("clientes"):
        if index.get("unique") and index.get("column_names") in (["email"], ["cpf"]):
            op.drop_index(index["name"], table_name="clientes")

    inspector = sa.inspect(bind)
    if not inspector.has_index("clientes", "ix_clientes_empresa_email"):
        op.create_index("ix_clientes_empresa_email", "clientes", ["empresa_id", "email"], unique=True)
    if not inspector.has_index("clientes", "ix_clientes_empresa_cpf"):
        op.create_index("ix_clientes_empresa_cpf", "clientes", ["empresa_id", "cpf"], unique=True)


def downgrade():
    op.drop_index("ix_tokens_acesso_empresa_id", table_name="tokens_acesso")
    op.drop_index("ix_clientes_empresa_id", table_name="clientes")
    op.drop_index("ix_usuarios_empresa_id", table_name="usuarios")
    op.drop_index("ix_clientes_empresa_cpf", table_name="clientes")
    op.drop_index("ix_clientes_empresa_email", table_name="clientes")
    op.create_index("ix_clientes_email", "clientes", ["email"], unique=True)
    op.create_index("ix_clientes_cpf", "clientes", ["cpf"], unique=True)

    for table in ("tokens_acesso", "clientes", "usuarios"):
        op.drop_constraint(f"fk_{table}_empresa_id_empresas", table, type_="foreignkey")
        op.drop_column(table, "empresa_id")
    op.drop_table("empresas")
