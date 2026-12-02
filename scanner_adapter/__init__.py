"""Standalone 4-step set-locked Pokémon TCG card recognition pipeline.

Isolated as an independent client package (``scanner_adapter``) communicating
with the Digital Card Vault backend exclusively over documented HTTP REST
endpoints so ``HanClinto/CollectorVision`` (GNU AGPL-3.0) remains strictly
outside the backend process boundary.
"""

from __future__ import annotations

from .pipeline import (
    ALL_SETS,
    DEFAULT_MIN_SHARPNESS,
    DEFAULT_MIN_VISUAL_CONFIDENCE,
    DEFAULT_REQUIRED_FRAMES,
    DEWARPED_SIZE,
    CatalogCandidate,
    FrameObservation,
    PipelineDecision,
    PipelineStatus,
    SetLockedScannerPipeline,
    StreamState,
    VisualMatch,
    cosine_similarity,
    is_frame_sharp,
    parse_collector_number,
)

__all__ = [
    "ALL_SETS",
    "CatalogCandidate",
    "DEFAULT_MIN_SHARPNESS",
    "DEFAULT_MIN_VISUAL_CONFIDENCE",
    "DEFAULT_REQUIRED_FRAMES",
    "DEWARPED_SIZE",
    "FrameObservation",
    "PipelineDecision",
    "PipelineStatus",
    "SetLockedScannerPipeline",
    "StreamState",
    "VisualMatch",
    "cosine_similarity",
    "is_frame_sharp",
    "parse_collector_number",
]
