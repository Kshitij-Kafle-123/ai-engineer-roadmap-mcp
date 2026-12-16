"""Shared, transport-independent data models."""

from typing import Literal

from pydantic import BaseModel, Field


class ProjectContext(BaseModel):
    description: str = Field(min_length=1, max_length=8000)
    experience_level: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    constraints: list[str] = Field(default_factory=list, max_length=30)
    technologies: list[str] = Field(default_factory=list, max_length=30)


class Recommendation(BaseModel):
    recommendation: str
    reasoning: list[str]
    trade_offs: list[str]
    assumptions: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
