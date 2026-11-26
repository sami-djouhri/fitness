"""Geraete, ueber die entschieden ist (neu im Katalog erkennen).

Revision ID: 0016
Revises: 0015
Create Date: 2026-11-22

Owner 2026-11-22: kommt ein Geraet in den Katalog, soll die App einmal
nachfragen, statt es still als fehlend zu fuehren. Wer schon eingerichtet
hat, hat ueber den heutigen Katalog entschieden: alle heutigen Geraete
gelten als gesehen, nach der Migration ist also nichts neu.
"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0016"
down_revision: Union[str, None] = "0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Stand des Katalogs am 2026-11-22 (services/ausruestung.py ohne IMMER_VORHANDEN),
# hier eingefroren: eine Migration darf nicht vom Code von morgen abhaengen.
HEUTE = [
    "kurzhantel", "klimmzugstange", "band", "kettlebell", "bank", "schraegbank",
    "dip_barren", "schlingentrainer", "rucksack", "gewichtsweste", "dipguertel",
    "ab_rad", "springseil", "faszienrolle", "langhantel", "rack", "kabelzug",
    "latzug", "beinpresse", "beinstrecker", "beinbeuger", "rudermaschine_kabel",
    "wadenmaschine", "butterfly", "beinheben_station", "hyperextension",
    "laufband", "ergometer", "rudergeraet", "crosstrainer",
]


def upgrade() -> None:
    with op.batch_alter_table("nutzerprofil") as b:
        b.add_column(sa.Column("geraete_gesehen_json", sa.Text(), nullable=True))
    op.get_bind().execute(
        sa.text("UPDATE nutzerprofil SET geraete_gesehen_json = :g WHERE eingerichtet = 1"),
        {"g": json.dumps(sorted(HEUTE))},
    )


def downgrade() -> None:
    with op.batch_alter_table("nutzerprofil") as b:
        b.drop_column("geraete_gesehen_json")
