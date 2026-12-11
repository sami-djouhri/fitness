"""Core domain primitives: errors, enums, helpers."""

from __future__ import annotations

import enum


class DomainError(Exception):
    """Raised for business-rule violations."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class Category(str, enum.Enum):
    BRUST = "Brust"
    RUECKEN = "Rücken"
    SCHULTERN = "Schultern"
    ARME = "Arme"
    BEINE = "Beine"
    RUMPF = "Rumpf"
    CARDIO = "Cardio"
    DEHNUNG = "Dehnung"
    MOBILITAET = "Mobilität"


class Equipment(str, enum.Enum):
    LANGHANTEL = "Langhantel"
    KURZHANTEL = "Kurzhantel"
    KABELZUG = "Kabelzug"
    MASCHINE = "Maschine"
    KOERPERGEWICHT = "Körpergewicht"
    BAND = "Band"
    KETTLEBELL = "Kettlebell"
