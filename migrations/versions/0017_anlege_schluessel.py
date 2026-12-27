"""Anlege-Schluessel an Training und Satz (wiederholtes Anlegen trifft dieselbe Zeile).

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-13

Kommt ein POST beim Dienst an und reisst nur die Antwort ab, schickte die App
denselben Satz oder dasselbe Training ein zweites Mal, und Volumen und
Bestleistung zaehlten doppelt. Der Client schickt seither eine Kennung je
Auftrag mit, eindeutig je Konto. Alte Zeilen bleiben ohne Kennung (NULL ist in
einem eindeutigen Index nicht gleich NULL).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0017"
down_revision: Union[str, None] = "0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for tabelle in ("workout", "workout_set"):
        with op.batch_alter_table(tabelle) as b:
            b.add_column(sa.Column("anlege_schluessel", sa.String(64), nullable=True))
        op.create_index(
            f"uq_{tabelle}_anlege_schluessel", tabelle,
            ["owner_sub", "anlege_schluessel"], unique=True,
        )


def downgrade() -> None:
    for tabelle in ("workout", "workout_set"):
        op.drop_index(f"uq_{tabelle}_anlege_schluessel", table_name=tabelle)
        with op.batch_alter_table(tabelle) as b:
            b.drop_column("anlege_schluessel")
