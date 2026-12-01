"""Portable, additive role definitions for exact SENF predicate signatures."""
import hashlib
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Symbol = Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_]*$")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class RoleDefinition(StrictModel):
    name: Symbol
    definition: Text


class RoleEntry(StrictModel):
    predicate: Symbol
    arity: int = Field(ge=1)
    roles: list[RoleDefinition]
    limits: Text

    @model_validator(mode="after")
    def validate_ordered_roles(self):
        names = [role.name for role in self.roles]
        if len(names) != self.arity or len(set(names)) != len(names):
            raise ValueError("Each filler needs a distinct role in argument order.")
        if any(name.lower().startswith("arg") and name[3:].isdigit() for name in names):
            raise ValueError("Positional names do not describe filler meaning.")
        return self


class ProposalOrigin(StrictModel):
    model: Text
    evidence_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    instructions_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    reason: Text
    base_registry_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class RoleRegistry(StrictModel):
    version: Literal[1]
    entries: list[RoleEntry] = Field(min_length=1)
    proposal: ProposalOrigin | None = None

    def extend(self, inherited):
        mapping = dict(inherited)
        for entry in self.entries:
            key = (entry.predicate, entry.arity)
            if key in mapping:
                raise ValueError(f"Existing role mapping for {entry.predicate}/{entry.arity}")
            mapping[key] = tuple(role.name for role in entry.roles)
        return mapping


def load_registry(path: Path):
    data = path.read_bytes()
    return RoleRegistry.model_validate_json(data), hashlib.sha256(data).hexdigest()
