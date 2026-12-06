import sqlalchemy as sa
from alembic import op

revision = "0001_library"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if context_is_legacy(bind):
        raise RuntimeError(
            "Existing tables detected. Follow the legacy upgrade steps in README.md."
        )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String, nullable=False, unique=True),
        sa.Column("password_hash", sa.String, nullable=False),
    )
    op.create_table(
        "books",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("author", sa.String, nullable=False),
        sa.Column("book_status", sa.Enum("AVAILABLE", "RENTED", name="bookstatus"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id")),
    )
    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_conversations_user_id", "conversations", ["user_id"])


def context_is_legacy(bind):
    inspector = sa.inspect(bind)
    return any(inspector.has_table(table) for table in ("users", "books", "conversations"))


def downgrade():
    op.drop_table("conversations")
    op.drop_table("books")
    op.drop_table("users")
    sa.Enum(name="bookstatus").drop(op.get_bind(), checkfirst=True)
