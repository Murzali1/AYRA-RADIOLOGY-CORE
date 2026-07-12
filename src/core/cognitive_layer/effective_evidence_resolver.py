"""Effective Evidence Resolution Layer (Phase 4B Part 1)

Merges evidence from multiple sources (parser, session answers, future AI, etc.)
into unified EffectiveEvidenceState without modifying GraphState or engines.

Provides extensible framework for adding new evidence sources.
"""

from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from src.core.cognitive_layer.types import (
    EffectiveEvidenceState,
    EffectiveEvidenceContribution,
    EffectiveEvidenceSource,
    EvidencePolarity,
    NodeType,
)


@dataclass
class EffectiveEvidenceResolverConfig:
    """Configuration for effective evidence resolution (Phase 4B Part 1)

    All coefficients externalized to avoid magic numbers.
    """
    # Agreement multipliers
    agreement_activation_boost: float = 0.15  # Add to activation when sources agree
    agreement_confidence_boost: float = 0.10  # Add to confidence when sources agree

    # Disagreement handling
    disagreement_polarity_strategy: str = "session"  # "session", "parser", "weighted_vote"
    disagreement_activation_penalty: float = 0.15  # Subtract from activation
    disagreement_confidence_penalty: float = 0.20  # Subtract from confidence

    # UNKNOWN handling (from session)
    unknown_confidence_penalty: float = 0.15  # Subtract when session is UNKNOWN

    # Source weighting (prior trust levels)
    source_weights: Dict[EffectiveEvidenceSource, float] = field(default_factory=lambda: {
        EffectiveEvidenceSource.PARSER: 0.8,  # CT analysis is high-confidence
        EffectiveEvidenceSource.SESSION: 0.9,  # Doctor answers are highest trust
        EffectiveEvidenceSource.EXTERNAL_AI: 0.6,  # AI predictions lower trust
        EffectiveEvidenceSource.PRIOR_STUDY: 0.7,  # Prior studies medium trust
        EffectiveEvidenceSource.LABORATORY: 0.75,  # Lab results medium-high
        EffectiveEvidenceSource.GENERIC: 0.5,  # Generic source lowest
    })

    # Activation clamping
    min_activation: float = 0.0
    max_activation: float = 1.0


def resolve_effective_evidence(
    parser_activation: Optional[float],
    parser_confidence: Optional[float],
    session_evidence: Optional[EffectiveEvidenceContribution],
    node_id: str,
    node_type: NodeType,
    config: Optional[EffectiveEvidenceResolverConfig] = None,
    current_iteration: int = 0,
) -> EffectiveEvidenceState:
    """Resolve effective evidence from multiple sources (Phase 4B Part 1)

    Merges parser features with session-answered checks into unified view.
    Extensible to future sources (AI, prior studies, lab results).

    Args:
        parser_activation: CT parser activation (0.0–1.0) or None if no parser data
        parser_confidence: CT parser confidence (0.0–1.0) or None
        session_evidence: Session-local evidence from answered check or None
        node_id: Knowledge node ID
        node_type: Type of node (FEATURE, PATTERN, etc.)
        config: Resolution configuration (uses defaults if None)
        current_iteration: Current reasoning iteration

    Returns:
        EffectiveEvidenceState with merged polarity, activation, confidence
    """
    if config is None:
        config = EffectiveEvidenceResolverConfig()

    sources = []
    conflicts_present = False
    dominant_source = None

    # Case 1: Parser only
    if parser_activation is not None and session_evidence is None:
        effective_polarity = _polarity_from_activation(parser_activation)
        effective_activation = parser_activation
        effective_confidence = parser_confidence or 0.5

        sources.append(EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.PARSER,
            activation=parser_activation,
            confidence=effective_confidence,
            polarity=effective_polarity,
            updated_iteration=current_iteration,
        ))
        dominant_source = EffectiveEvidenceSource.PARSER

    # Case 2: Session only
    elif parser_activation is None and session_evidence is not None:
        effective_polarity = session_evidence.polarity
        # Handle both SessionEvidenceState (has .confidence) and EffectiveEvidenceContribution (has .activation)
        session_activation = getattr(session_evidence, 'activation', None) or session_evidence.confidence
        effective_activation = session_activation
        effective_confidence = session_evidence.confidence

        # Wrap in EffectiveEvidenceContribution if needed
        if isinstance(session_evidence, EffectiveEvidenceContribution):
            sources.append(session_evidence)
        else:
            sources.append(EffectiveEvidenceContribution(
                source=EffectiveEvidenceSource.SESSION,
                activation=session_activation,
                confidence=session_evidence.confidence,
                polarity=session_evidence.polarity,
                updated_iteration=session_evidence.updated_iteration,
            ))
        dominant_source = EffectiveEvidenceSource.SESSION

    # Case 3: Both parser and session
    elif parser_activation is not None and session_evidence is not None:
        parser_polarity = _polarity_from_activation(parser_activation)
        session_polarity = session_evidence.polarity

        # Add both contributions
        parser_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.PARSER,
            activation=parser_activation,
            confidence=parser_confidence or 0.5,
            polarity=parser_polarity,
            updated_iteration=current_iteration,
        )
        sources.append(parser_contrib)

        # Wrap session in EffectiveEvidenceContribution if needed
        if isinstance(session_evidence, EffectiveEvidenceContribution):
            sources.append(session_evidence)
        else:
            session_activation = getattr(session_evidence, 'activation', None) or session_evidence.confidence
            sources.append(EffectiveEvidenceContribution(
                source=EffectiveEvidenceSource.SESSION,
                activation=session_activation,
                confidence=session_evidence.confidence,
                polarity=session_evidence.polarity,
                updated_iteration=session_evidence.updated_iteration,
            ))

        # Determine merged state based on agreement
        if session_polarity == EvidencePolarity.UNKNOWN:
            # Session is uncertain: use parser but lower confidence
            effective_polarity = parser_polarity
            effective_activation = parser_activation
            effective_confidence = (parser_confidence or 0.5) - config.unknown_confidence_penalty
            conflicts_present = False

        elif session_polarity == parser_polarity:
            # Agreement: boost both activation and confidence
            effective_polarity = parser_polarity
            effective_activation = min(
                parser_activation + config.agreement_activation_boost,
                config.max_activation
            )
            effective_confidence = min(
                max(parser_confidence or 0.5, session_evidence.confidence)
                + config.agreement_confidence_boost,
                1.0
            )
            conflicts_present = False
            # Session takes precedence (higher trust)
            dominant_source = EffectiveEvidenceSource.SESSION

        else:
            # Disagreement: use strategy to resolve
            effective_polarity = _resolve_polarity_conflict(
                parser_polarity,
                session_polarity,
                config.disagreement_polarity_strategy,
            )
            # Reduce activation and confidence due to conflict
            session_activation = getattr(session_evidence, 'activation', None) or session_evidence.confidence
            effective_activation = max(
                max(parser_activation, session_activation)
                - config.disagreement_activation_penalty,
                config.min_activation
            )
            effective_confidence = max(
                max(parser_confidence or 0.5, session_evidence.confidence)
                - config.disagreement_confidence_penalty,
                config.min_activation
            )
            conflicts_present = True
            # Session takes precedence in conflict
            dominant_source = EffectiveEvidenceSource.SESSION

        # Clamp to valid range
        effective_confidence = max(config.min_activation, min(effective_confidence, 1.0))

    # Case 4: Neither parser nor session (no evidence)
    else:
        effective_polarity = EvidencePolarity.UNKNOWN
        effective_activation = 0.0
        effective_confidence = 0.0
        conflicts_present = False

    # Build result
    return EffectiveEvidenceState(
        node_id=node_id,
        node_type=node_type,
        effective_polarity=effective_polarity,
        effective_activation=effective_activation,
        effective_confidence=effective_confidence,
        sources=tuple(sources),
        dominant_source=dominant_source,
        conflicts_present=conflicts_present,
        built_iteration=current_iteration,
    )


def _polarity_from_activation(activation: float) -> EvidencePolarity:
    """Determine polarity from activation value (Phase 4B Part 1)

    Convention:
    - activation > 0.5: PRESENT
    - activation < 0.5: ABSENT
    - activation == 0: UNKNOWN/ABSENT (context-dependent)
    """
    if activation > 0.5:
        return EvidencePolarity.PRESENT
    elif activation < 0.5:
        return EvidencePolarity.ABSENT
    else:
        return EvidencePolarity.UNKNOWN


def _resolve_polarity_conflict(
    parser_polarity: EvidencePolarity,
    session_polarity: EvidencePolarity,
    strategy: str,
) -> EvidencePolarity:
    """Resolve conflicting polarities from parser and session (Phase 4B Part 1)

    Args:
        parser_polarity: Parser's polarity assessment
        session_polarity: Session/doctor's polarity assessment
        strategy: Resolution strategy ("session", "parser", "weighted_vote")

    Returns:
        Resolved polarity
    """
    if strategy == "session":
        # Doctor's assessment takes precedence
        return session_polarity

    elif strategy == "parser":
        # Parser assessment takes precedence (unusual, typically session preferred)
        return parser_polarity

    elif strategy == "weighted_vote":
        # Session weights higher (0.9 vs 0.8), so effectively same as "session"
        return session_polarity

    else:
        # Default to session
        return session_polarity
