"""Bounded evolutionary search over allow-listed hypothesis data."""

from .engine import EvolutionConfig, Hypothesis, EvolutionResult, evolve
from .dual_line import DualLineConfig, DualLineResult, EvolutionLine, evolve_dual_lines
from .meta_project import ResearchProject, ExchangePacket, CollaborationResult, collaborate_projects
from .genetics import Gene, Genome, LineageLedger, reproduce, reproduce_generation

__all__ = [
    "EvolutionConfig", "Hypothesis", "EvolutionResult", "evolve",
    "DualLineConfig", "DualLineResult", "EvolutionLine", "evolve_dual_lines",
    "ResearchProject", "ExchangePacket", "CollaborationResult", "collaborate_projects",
    "Gene", "Genome", "LineageLedger", "reproduce", "reproduce_generation",
]
