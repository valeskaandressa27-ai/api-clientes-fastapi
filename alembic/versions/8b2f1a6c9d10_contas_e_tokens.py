from alembic import op
import sqlalchemy as sa
revision = "8b2f1a6c9d10"
down_revision = "f65cc1642801"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("usuarios", sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nome", sa.String(120), nullable=False), sa.Column("email", sa.String(255), nullable=False),
        sa.Column("senha_hash", sa.String(255), nullable=False), sa.Column("papel", sa.String(20), nullable=False, server_default="usuario"),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)
    op.create_table("tokens_acesso", sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(255), nullable=False), sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("finalidade", sa.String(20), nullable=False), sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_tokens_acesso_email", "tokens_acesso", ["email"])
    op.create_index("ix_tokens_acesso_token_hash", "tokens_acesso", ["token_hash"], unique=True)
def downgrade():
    op.drop_index("ix_tokens_acesso_token_hash", table_name="tokens_acesso")
    op.drop_index("ix_tokens_acesso_email", table_name="tokens_acesso"); op.drop_table("tokens_acesso")
    op.drop_index("ix_usuarios_email", table_name="usuarios"); op.drop_table("usuarios")
