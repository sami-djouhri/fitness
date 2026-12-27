"""Seite je Satz bei einseitigen Uebungen (links/rechts).

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-22

Einseitige Uebungen wurden bisher als ein Satz ohne Seite erfasst; eine
Dysbalance zwischen links und rechts liess sich damit nicht sehen. Alte Zeilen
bleiben NULL (beidseitig oder nicht getrennt erfasst).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0018"
down_revision: Union[str, None] = "0017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("workout_set") as b:
        b.add_column(sa.Column("seite", sa.String(6), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workout_set") as b:
        b.drop_column("seite")
