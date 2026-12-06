import sqlalchemy as sa
from alembic import op

revision = "0002_loan_actions"
down_revision = "0001_library"
branch_labels = None
depends_on = None


def upgrade():
    conversations = sa.inspect(op.get_bind()).has_table("conversations")
    if not conversations:
        op.create_table(
            "conversations",
            sa.Column("id", sa.Uuid, primary_key=True),
            sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
            sa.Column("title", sa.String(120), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
        )
        op.create_index("ix_conversations_user_id", "conversations", ["user_id"])

    op.create_table(
        "loan_actions",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("book_id", sa.Integer, sa.ForeignKey("books.id"), nullable=False),
        sa.Column("action", sa.String(10), nullable=False),
        sa.Column("message", sa.String, nullable=False),
        sa.Column("success", sa.Boolean, nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )


def downgrade():
    op.drop_table("loan_actions")
