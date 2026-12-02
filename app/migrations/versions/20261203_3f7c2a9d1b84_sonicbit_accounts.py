"""sonicbit accounts

Accounts now belong to SonicBit instead of Seedr. Seedr tokens can't sign in to SonicBit,
so existing accounts are removed and users log in again.

Revision ID: 3f7c2a9d1b84
Revises: 8d4b6f1a2c93
Create Date: 2026-12-03 01:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "3f7c2a9d1b84"
down_revision: str | Sequence[str] | None = "8d4b6f1a2c93"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE settings SET default_account_id = NULL")
    op.execute("DELETE FROM accounts")
    with op.batch_alter_table("accounts") as batch_op:
        batch_op.drop_constraint("uq_accounts_seedr_account_chat", type_="unique")
        batch_op.alter_column(
            "seedr_account_id",
            new_column_name="sonicbit_account_id",
            existing_type=sa.String(255),
            existing_nullable=False,
        )
        batch_op.drop_column("invites_remaining")
    # Separate batch: SQLite's table copy drops a constraint on a column renamed in the same batch.
    with op.batch_alter_table("accounts") as batch_op:
        batch_op.create_unique_constraint("uq_accounts_sonicbit_account_chat", ["sonicbit_account_id", "chat_id"])


def downgrade() -> None:
    op.execute("UPDATE settings SET default_account_id = NULL")
    op.execute("DELETE FROM accounts")
    with op.batch_alter_table("accounts") as batch_op:
        batch_op.drop_constraint("uq_accounts_sonicbit_account_chat", type_="unique")
        batch_op.add_column(sa.Column("invites_remaining", sa.Integer(), nullable=False, server_default="0"))
        batch_op.alter_column(
            "sonicbit_account_id",
            new_column_name="seedr_account_id",
            existing_type=sa.String(255),
            existing_nullable=False,
        )
    with op.batch_alter_table("accounts") as batch_op:
        batch_op.create_unique_constraint("uq_accounts_seedr_account_chat", ["seedr_account_id", "chat_id"])
