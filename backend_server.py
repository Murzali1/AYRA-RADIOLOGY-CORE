#!/usr/bin/env python3
"""
AYRA Backend Server with CoreState Integration

Provides /analyze endpoint that returns CoreState for frontend visualization.

Usage:
    cd /Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE
    python3 backend_server.py

Then test:
    curl -X POST http://localhost:8000/analyze \
      -H "Content-Type: application/json" \
      -d '{"input_text": "матовое стекло в верхней доле правого лёгкого"}'
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import json
import sys

# Import AYRA core
try:
    from ayra.core.ayra_core import diagnose
    from ayra.core.clinical_parser import ClinicalParser
except ImportError as e:
    print(f"Error importing AYRA core: {e}")
    sys.exit(1)

# Import Speech Map and Observation Frame layers
from src.core.speech_map import create_speech_map
from src.core.observation_frame import build_closed_frames

app = FastAPI(title="AYRA Backend with CoreState")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== INPUT/OUTPUT MODELS ==========

class AnalyzeRequest(BaseModel):
    """Input to /analyze endpoint"""
    input_text: str


# ========== CLAUSE-BASED PARSING ==========

def group_associated_findings(findings_list):
    """
    Group associated findings with primary findings in the same context.

    Associated findings that should attach to primary findings:
    - air_bronchogram
    - traction_bronchiectasis
    - halo_sign
    - architectural_distortion

    Primary findings (priority order):
    - consolidation, ground_glass, reticulation, honeycombing
    - nodules, cavitation, pleural_effusion, emphysema
    - tree_in_bud, air_trapping

    Returns:
    - List[{'finding': str, 'associated': [str]}]
    """
    ASSOCIATED_FINDINGS = {
        'air_bronchogram',
        'traction_bronchiectasis',
        'halo_sign',
        'architectural_distortion',
        'honeycombing'  # NEW: honeycombing can be associated with primary findings
    }

    PRIMARY_FINDINGS_PRIORITY = [
        'consolidation',
        'ground_glass',
        'reticulation',
        'honeycombing',
        'nodules',
        'cavitation',
        'pleural_effusion',
        'emphysema',
        'tree_in_bud',
        'air_trapping'
    ]

    if not findings_list:
        return []

    # Separate primary and associated findings
    primary_findings = []
    associated_findings = []

    for finding in findings_list:
        if finding in ASSOCIATED_FINDINGS:
            associated_findings.append(finding)
        else:
            primary_findings.append(finding)

    # If no primary findings, treat highest-priority associated as primary
    if not primary_findings and associated_findings:
        primary_findings = [associated_findings.pop(0)]

    # Sort primary findings by priority
    primary_findings.sort(key=lambda f: (
        PRIMARY_FINDINGS_PRIORITY.index(f)
        if f in PRIMARY_FINDINGS_PRIORITY
        else len(PRIMARY_FINDINGS_PRIORITY)
    ))

    # Group: primary finding + all associated findings from this clause
    result = []

    # Add primary finding(s) with associated findings attached
    for primary in primary_findings:
        result.append({
            'finding': primary,
            'associated': associated_findings.copy()  # All associated with this primary
        })

    # If there are multiple primary findings, only first gets associated
    # Remaining primary findings stand alone
    if len(primary_findings) > 1:
        for primary in primary_findings[1:]:
            result.append({
                'finding': primary,
                'associated': []
            })

    return result


def build_location_entity(location_dict):
    """Convert location dict to entity name.

    REGISTRY ALIGNMENT FIX:
    - Only return entity if BOTH laterality AND distribution are present
    - left + middle → lingula (left middle lobe doesn't exist in registry)
    - only laterality (no distribution) → None (left_side/right_side not in registry)
    """
    if not location_dict.get('laterality') or not location_dict.get('distribution'):
        return None  # Only laterality, no lobe → don't create entity

    laterality = location_dict['laterality']
    distribution = location_dict['distribution']

    # Special case: left + middle → lingula (anatomical correction)
    if laterality == 'left' and distribution == 'middle':
        return 'lingula'

    return f"{laterality}_{distribution}_lobe"


def generate_clinical_phrase(finding_binding):
    """
    Generate human-readable Russian clinical phrase from findingInstance.

    Input: {
        'finding': str,
        'associated_findings': [str],
        'locations': [str],
        'distributions': [str],
        'sourceClause': str
    }

    Output: "Билатеральная базально-субплевральная ретикуляция с сотовой перестройкой."
    """
    # Translation maps
    finding_names = {
        'reticulation': 'ретикуляция',
        'ground_glass': 'матовое стекло',
        'consolidation': 'консолидация',
        'honeycombing': 'сотовая перестройка',
        'nodules': 'узелки',
        'cavitation': 'кавитация',
        'pleural_effusion': 'плевральный выпот',
        'traction_bronchiectasis': 'тракционные бронхоэктазы',
        'emphysema': 'эмфизема',
        'air_trapping': 'воздушные ловушки',
    }

    dist_names = {
        'bilateral_process': 'билатеральная',
        'basal_predominance': 'базальная',
        'subpleural_distribution': 'субплевральная',
        'apical_predominance': 'апикальная',
        'diffuse_process': 'диффузная',
        'focal_process': 'фокальная',
        'peribronchovascular_distribution': 'перибронховаскулярная',
    }

    # Build phrase components
    components = []

    # Add distribution adjectives
    distributions = finding_binding.get('distributions', [])
    for dist in distributions:
        if dist in dist_names:
            components.append(dist_names[dist])

    # Add primary finding
    finding = finding_binding.get('finding', 'неизвестная находка')
    finding_name = finding_names.get(finding, finding)
    components.append(finding_name)

    # Add associated findings
    associated = finding_binding.get('associated_findings', [])
    if associated:
        associated_names = []
        for assoc in associated:
            assoc_name = finding_names.get(assoc, assoc)
            associated_names.append(assoc_name)
        # Use nominative for proper grammatical agreement
        components.append(f"и {', '.join(associated_names)}")

    # Combine into phrase
    phrase = ' '.join(components)
    phrase = phrase[0].upper() + phrase[1:] if phrase else phrase

    # Add period
    if not phrase.endswith('.'):
        phrase += '.'

    return phrase


def select_next_best_question(finding_binding):
    """
    Select ONE most informative next question based on current findings.

    Input: ClinicalThoughtUnit with finding, distributions, associated_findings
    Output: Single best question to clarify diagnosis
    """
    finding = finding_binding.get('finding', '')
    distributions = set(finding_binding.get('distributions', []))
    associated = set(finding_binding.get('associated_findings', []))

    # UIP pattern detection
    if finding == 'reticulation' and 'honeycombing' in associated:
        if 'basal_predominance' in distributions and 'subpleural_distribution' in distributions:
            # Classic UIP pattern - need to confirm traction bronchiectasis
            return "Есть ли тракционные бронхоэктазы или бронхиолоэктазы в зоне ретикуляции?"

    # Ground glass differential
    if finding == 'ground_glass':
        if 'bilateral_process' in distributions:
            return "Есть ли признаки консолидации или воздушной бронхограммы?"
        else:
            return "Есть ли в этом же регионе признаки консолидации?"

    # Nodules characterization
    if finding == 'nodules':
        return "Каковы размеры и контуры этих узелков - четкие или размытые?"

    # Consolidation
    if finding == 'consolidation':
        return "Есть ли воздушная бронхограмма внутри уплотнения?"

    # Cavitation
    if finding == 'cavitation':
        return "Есть ли внутри полости видимые стенки или утолщение стенок?"

    # Default
    if finding:
        return f"Есть ли дополнительные признаки рядом с найденной {finding_names.get(finding, finding)}?"
    else:
        return "Есть ли другие клинически значимые признаки в легких?"


def transform_to_clinical_thought_unit(finding_bindings):
    """
    Transform findingInstances into ClinicalThoughtUnit objects for reasoning.

    Input: List of findingBindings from parser
    Output: List of ClinicalThoughtUnit objects
    """
    thought_units = []

    for binding in finding_bindings:
        thought_unit = {
            'finding': binding.get('finding'),
            'associated_findings': binding.get('associated_findings', []),
            'locations': binding.get('locations', []),
            'distributions': binding.get('distributions', []),
            'source_text': binding.get('sourceClause', ''),
            'clinical_phrase': generate_clinical_phrase(binding),
            'next_question': select_next_best_question(binding),
            'diagnostic_direction': infer_diagnostic_direction(binding),
        }
        thought_units.append(thought_unit)

    return thought_units


def infer_diagnostic_direction(finding_binding):
    """
    Infer primary diagnostic direction based on finding pattern.
    """
    finding = finding_binding.get('finding', '')
    distributions = set(finding_binding.get('distributions', []))
    associated = set(finding_binding.get('associated_findings', []))

    # UIP pattern
    if finding == 'reticulation' and 'honeycombing' in associated:
        if 'basal_predominance' in distributions and 'subpleural_distribution' in distributions:
            return "Вероятно UIP паттерн / идиопатический легочный фиброз"

    # NSIP
    if finding == 'reticulation' and 'honeycombing' not in associated:
        if 'basal_predominance' in distributions:
            return "Предположительно NSIP или другая ILD"

    # Organizing pneumonia
    if finding == 'consolidation' or finding == 'ground_glass':
        if 'peribronchovascular_distribution' in distributions:
            return "Предположительно организующаяся пневмония"

    # Hypersensitivity pneumonitis
    if 'centrilobular_nodules' in finding or 'centrilobular_distribution' in distributions:
        if 'air_trapping' in associated or finding == 'emphysema':
            return "Возможна гиперчувствительная пневмонит"

    # Default
    return "Требуется дополнительное клиническое уточнение"


# Translation map for clinical descriptions
finding_names = {
    'reticulation': 'ретикуляция',
    'ground_glass': 'матовое стекло',
    'consolidation': 'консолидация',
    'honeycombing': 'сотовая перестройка',
    'nodules': 'узелки',
    'cavitation': 'кавитация',
    'pleural_effusion': 'плевральный выпот',
    'traction_bronchiectasis': 'тракционные бронхоэктазы',
    'emphysema': 'эмфизема',
    'air_trapping': 'воздушные ловушки',
    'tree_in_bud': 'паттерн дерево в почках',
    'halo_sign': 'halo sign',
    'air_bronchogram': 'воздушная бронхограмма',
}


def aggregate_findings_with_bindings(clause_results):
    """
    Aggregate clause parsing results into findingBindings and negatedBindings.

    Preserves:
    - finding → location binding
    - finding → distribution binding
    - negation context

    Returns: {
        'findingBindings': [
            {
                'finding': str,
                'locations': [str],
                'distributions': [str],
                'sourceClause': str
            }
        ],
        'negatedBindings': [
            {
                'finding': str,
                'sourceClause': str
            }
        ],
        'clauseDebug': [clause results for inspection]
    }
    """
    finding_bindings = []
    negated_bindings = []
    clause_debug = []

    for idx, clause_result in enumerate(clause_results, 1):
        # Debug info
        clause_info = {
            'clause_num': idx,
            'text': clause_result['text'],
            'findings': sorted(clause_result['findings']),
            'negated_findings': sorted(clause_result['negated_findings']),
            'location': clause_result['location'],
            'distribution': sorted(clause_result['distribution']),
            'negated': clause_result['negated']
        }
        clause_debug.append(clause_info)

        # Build locations from this clause
        # REGISTRY ALIGNMENT: Only add location entity if it exists in Universal Registry
        # Don't add left_side/right_side (not in registry)
        locations = []
        loc_entity = build_location_entity(clause_result['location'])
        if loc_entity:
            locations.append(loc_entity)

        # Convert distributions to list
        distributions = sorted(clause_result['distribution'])

        # Group associated findings with primary findings
        grouped_findings = group_associated_findings(clause_result['findings'])

        # Create bindings for grouped findings
        for finding_group in grouped_findings:
            binding = {
                'finding': finding_group['finding'],
                'associated_findings': finding_group['associated'],  # NEW: associated findings
                'locations': locations,
                'distributions': distributions,
                'sourceClause': clause_result['text']
            }
            finding_bindings.append(binding)

        # Create bindings for negated findings
        for finding in clause_result['negated_findings']:
            negated_binding = {
                'finding': finding,
                'sourceClause': clause_result['text']
            }
            negated_bindings.append(negated_binding)

    return {
        'findingBindings': finding_bindings,
        'negatedBindings': negated_bindings,
        'clauseDebug': clause_debug
    }


def split_into_field_blocks(text):
    """
    Split dictation into field blocks based on zone anchors and separator markers.

    Zone anchors: Anatomical location phrases
    - "в нижних долях обоих лёгких"
    - "в верхней доле правого лёгкого"
    - "субплеврально в базальных отделах"

    Separator markers: Phrases indicating new block
    - "и еще"
    - "также"
    - "вот еще здесь"
    - "еще здесь"
    - "дополнительно"
    - "кроме того"
    - "а также"
    - "отдельно"
    - "в другой зоне"

    Returns: List[{text, zone_anchors, separator_markers, source_text}]
    """
    import re

    # Define zone anchors (anatomical locations)
    zone_anchors = [
        r'в\s+нижн[а-я]*\s+долях?',
        r'в\s+верхн[а-я]*\s+долях?',
        r'в\s+средн[а-я]*\s+доле',
        r'субплевр[а-я]*',
        r'перибронхо[в-я]*',
        r'в\s+S\d+',
        r'апикаль',
        r'базаль',
        r'в\s+обоих\s+лёгких',
        r'в\s+обоих\s+легких',
        r'справа',
        r'слева',
        r'двусторон',
    ]

    # Define separator markers
    separator_markers = [
        r'и\s+еще',
        r'также',
        r'вот\s+еще',
        r'еще\s+здесь',
        r'дополнительно',
        r'кроме\s+того',
        r'а\s+также',
        r'отдельно',
        r'в\s+другой\s+зоне',
    ]

    # Create combined pattern that matches either zone anchor or separator
    zone_pattern = '|'.join([f'({anchor})' for anchor in zone_anchors])
    separator_pattern = '|'.join([f'({sep})' for sep in separator_markers])

    blocks = []
    current_block_text = []
    current_block_markers = {'zones': [], 'separators': []}

    # Split by periods first for cleaner blocks
    sentences = re.split(r'(?<=[.!?])\s+', text)

    for sentence in sentences:
        if not sentence.strip():
            continue

        # Check if this sentence starts with a separator marker
        lower_sent = sentence.lower()
        separator_match = re.search(separator_pattern, lower_sent, re.IGNORECASE)

        if separator_match and current_block_text:
            # Save current block and start new one
            block_text = ' '.join(current_block_text).strip()
            if block_text:
                blocks.append({
                    'text': block_text,
                    'source_text': block_text,
                    'zone_anchors': current_block_markers['zones'],
                    'separator_markers': current_block_markers['separators'],
                })

            # Start new block (skip separator marker from text)
            current_block_text = [sentence]
            current_block_markers = {'zones': [], 'separators': []}

            # Record the separator marker
            if separator_match:
                current_block_markers['separators'].append(separator_match.group(0))

        else:
            current_block_text.append(sentence)

            # Extract zone anchors and separators from this sentence
            zone_matches = re.findall(zone_pattern, lower_sent, re.IGNORECASE)
            if zone_matches:
                for match in zone_matches:
                    # match is a tuple of groups, find the non-empty one
                    for group in match:
                        if group:
                            if group not in current_block_markers['zones']:
                                current_block_markers['zones'].append(group)
                            break

            if separator_match and separator_match.group(0) not in current_block_markers['separators']:
                current_block_markers['separators'].append(separator_match.group(0))

    # Don't forget the last block
    if current_block_text:
        block_text = ' '.join(current_block_text).strip()
        if block_text:
            blocks.append({
                'text': block_text,
                'source_text': block_text,
                'zone_anchors': current_block_markers['zones'],
                'separator_markers': current_block_markers['separators'],
            })

    return blocks


def split_into_clinical_clauses(text):
    """
    Split medical text into logical clinical clauses.

    Each clause should contain:
    - A finding (or negation of a finding)
    - Optionally a location or distribution

    Separators: . , ; "а также" "при этом" "однако" "кроме того" "местами" "с участками"
    Special handling for "и" - only split if followed by clear finding/location markers
    """
    import re

    # Replace special separators with period
    text_normalized = text.replace(' а также ', '. ')
    text_normalized = text_normalized.replace(' при этом ', '. ')
    text_normalized = text_normalized.replace(' однако ', '. ')
    text_normalized = text_normalized.replace(' кроме того ', '. ')
    text_normalized = text_normalized.replace(' местами ', ', ')
    text_normalized = text_normalized.replace(' с участками ', ', ')

    # Split by period, semicolon, comma
    clauses = re.split(r'[.;,]', text_normalized)

    # Clean up clauses
    clauses = [c.strip() for c in clauses if c.strip() and len(c.strip()) > 3]

    return clauses


def parse_clause(clause_text):
    """
    Parse a single clinical clause independently.

    Returns: {
        'text': clause_text,
        'findings': set of positive findings,
        'negated_findings': set of negated findings,
        'location': location context dict,
        'distribution': set of distributions,
        'negated': True if clause negates its findings
    }
    """
    text_lower = clause_text.lower()

    result = {
        'text': clause_text,
        'findings': set(),
        'negated_findings': set(),
        'location': {},
        'distribution': set(),
        'negated': False
    }

    # Parse findings with specific negation handling for "отсутствует" pattern
    findings_check = [
        (['матов', 'стекл', 'ggo'], 'ground_glass'),
        (['консолид', 'уплотнен', 'опацифик', 'инфильтр'], 'consolidation'),
        (['ретикул', 'сетча', 'линейн'], 'reticulation'),
        (['сотов', 'медовы', 'honeycom'], 'honeycombing'),
        (['кавит', 'полост', 'абсцесс'], 'cavitation'),
        (['узел', 'узли', 'узлик'], 'nodules'),
        (['выпот', 'жидкост', 'гидротор', 'гидроторакс'], 'pleural_effusion'),  # FIX: Removed 'плевр' (too broad)
        (['тракц', 'бронхоэктаз'], 'traction_bronchiectasis'),
        (['ореол', 'halo'], 'halo_sign'),
        (['ловушк', 'ловушек', 'захвачен'], 'air_trapping'),
        (['архитект', 'искажен'], 'architectural_distortion'),
        (['эмфизем'], 'emphysema'),
        (['бронхограмм'], 'air_bronchogram'),
        (['дерев', 'tree'], 'tree_in_bud'),
    ]

    # PRIORITY 3 & PATIENT-SAFETY FIX: Check for "X не определяется/не выявляется/не визуализируется" pattern
    ne_opredelyaetsya_negated = set()
    ne_opredelyaetsya_keywords = ['не определяется', 'не определяются', 'не выявляется', 'не выявляются',
                                   'не выявлено', 'не выявлена', 'не выявлены',  # PATIENT-SAFETY: Past tense forms
                                   'не визуализируется', 'не визуализируются', 'не отмечается', 'не отмечаются']

    for keywords, finding in findings_check:
        for kw in keywords:
            if kw in text_lower:
                # Find position of this keyword
                kw_pos = text_lower.find(kw)
                if kw_pos != -1:
                    # Check nearby text AFTER keyword (within 50 chars) for negation patterns
                    nearby_text = text_lower[kw_pos:kw_pos + 50]
                    for neg_verb in ne_opredelyaetsya_keywords:
                        if neg_verb in nearby_text:
                            ne_opredelyaetsya_negated.add(finding)
                            break
                if finding in ne_opredelyaetsya_negated:
                    break

    # PRIORITY 2 FIX: Identify findings negated by "без признаков X" pattern
    bez_priznakov_negated = set()
    bez_pos = text_lower.find('без признаков')
    if bez_pos != -1:
        # Get text after "без признаков" until next delimiter
        after_bez = text_lower[bez_pos + len('без признаков'):]

        # Extract scope: stop at comma, period, semicolon, OR action verbs
        action_verbs = ['определяется', 'определяются', 'выявляется', 'выявляются', 'визуализируется', 'визуализируются', 'видны', 'выявлены', 'определены']
        scope_end = len(after_bez)

        # Check for punctuation delimiters
        for delim in [',', '.', ';']:
            delim_pos = after_bez.find(delim)
            if delim_pos != -1:
                scope_end = min(scope_end, delim_pos)

        # Check for action verbs (scope ends before them)
        for verb in action_verbs:
            verb_pos = after_bez.find(verb)
            if verb_pos != -1:
                scope_end = min(scope_end, verb_pos)

        bez_scope = after_bez[:scope_end].strip()

        # Check which findings are in this scope
        for keywords, finding in findings_check:
            for kw in keywords:
                if kw in bez_scope:
                    bez_priznakov_negated.add(finding)
                    break

    # PRIORITY 1 FIX: Check for "отсутствует/отсутствуют" pattern with specific finding
    absent_keywords = ['отсутствует', 'отсутствуют', 'отсутствовала', 'отсутствовали']

    for keywords, finding in findings_check:
        is_finding_present = any(kw in text_lower for kw in keywords)

        if is_finding_present:
            # Check negation patterns in priority order
            if finding in ne_opredelyaetsya_negated:
                # Priority 3: "X не определяется" pattern
                result['negated_findings'].add(finding)
            elif finding in bez_priznakov_negated:
                # Priority 2: "без признаков X" pattern
                result['negated_findings'].add(finding)
            else:
                # Priority 1: "X отсутствует" pattern
                is_negated_by_absent = False

                for kw in keywords:
                    if kw in text_lower:
                        # Find position of this keyword
                        kw_pos = text_lower.find(kw)
                        if kw_pos != -1:
                            # Check nearby text (within 50 chars after keyword) for "отсутствует" variants
                            nearby_text = text_lower[kw_pos:kw_pos + 50]
                            for absent_kw in absent_keywords:
                                if absent_kw in nearby_text:
                                    is_negated_by_absent = True
                                    break

                        if is_negated_by_absent:
                            break

                # Add to appropriate set
                if is_negated_by_absent:
                    result['negated_findings'].add(finding)
                else:
                    # PLEURA FALSE POSITIVE FIX: Don't activate consolidation from "плевра не уплотнена"
                    if finding == 'consolidation':
                        is_pleural_context = False
                        for kw in keywords:
                            if kw in text_lower and 'уплотнен' in kw:
                                # Check if "плевр" is near this keyword
                                kw_pos = text_lower.find(kw)
                                if kw_pos != -1:
                                    context_window = text_lower[max(0, kw_pos-30):kw_pos+30]
                                    if any(pleural_word in context_window for pleural_word in ['плевр', 'междолевая']):
                                        is_pleural_context = True
                                        break
                        if not is_pleural_context:
                            result['findings'].add(finding)
                    else:
                        result['findings'].add(finding)

    # Parse laterality
    if 'право' in text_lower or 'справа' in text_lower or 'правой' in text_lower:
        result['location']['laterality'] = 'right'
    elif 'лево' in text_lower or 'слева' in text_lower or 'левой' in text_lower:
        result['location']['laterality'] = 'left'

    # Parse distribution (lobe level)
    if 'верхн' in text_lower or 'верх' in text_lower:
        result['location']['distribution'] = 'upper'
    elif 'нижн' in text_lower or 'низ' in text_lower:
        result['location']['distribution'] = 'lower'
    elif 'средн' in text_lower:
        result['location']['distribution'] = 'middle'

    # Parse segments (S1-S10)
    import re
    seg_match = re.search(r'[sс](\d+)', text_lower, re.IGNORECASE)
    if seg_match:
        seg_num = int(seg_match.group(1))
        if 1 <= seg_num <= 10:
            if 1 <= seg_num <= 3:
                result['location']['distribution'] = 'upper'
            elif 4 <= seg_num <= 5:
                # S4-S5: Right = middle lobe, Left = lingula (middle equivalent)
                result['location']['distribution'] = 'middle'
            elif 6 <= seg_num <= 10:
                result['location']['distribution'] = 'lower'

    # Parse distribution characteristics
    dist_check = [
        (['обоих', 'двусторон'], 'bilateral_process'),  # Removed 'оба' to avoid matching inside 'дорзобазальных'
        (['односторон'], 'unilateral_process'),
        (['диффуз', 'распространен'], 'diffuse_process'),
        (['очаг', 'фокал'], 'focal_process'),
        (['пятнист', 'участк'], 'patchy_process'),
        (['субплевр', 'периферич'], 'subpleural_distribution'),
        (['перибронхо', 'центр'], 'peribronchovascular_distribution'),
        (['симметр'], 'symmetric_distribution'),
        (['асимметр'], 'asymmetric_distribution'),
        (['базал', 'нижн', 'каудал', 'основани', 'дорзобаз', 'нижнедол', 's8', 's9', 's10'], 'basal_predominance'),  # BASAL PREDOMINANCE
    ]

    for keywords, dist in dist_check:
        if any(kw in text_lower for kw in keywords):
            result['distribution'].add(dist)

    return result


class ReasoningTraceEvent(BaseModel):
    """Event in reasoning trace"""
    event: str
    entityId: Optional[str] = None
    sequenceIndex: Optional[int] = None
    data: Optional[Dict[str, Any]] = None


class ActiveEdge(BaseModel):
    """Edge between entities"""
    source: str
    target: str
    type: str
    reason: Optional[str] = None


class CoreState(BaseModel):
    """Explicit state published by cognitive core"""
    activeEntityIds: List[str]
    focalEntityIds: List[str]
    rejectedEntityIds: List[str]
    activeEdges: List[Dict[str, Any]]
    reasoningTrace: List[Dict[str, Any]]
    selectedQuestion: Optional[Dict[str, Any]] = None
    guardianEvents: List[Dict[str, Any]] = []
    metadata: Dict[str, Any]


# ========== CORE STATE BUILDER ==========

class CoreStateBuilder:
    """Transform DiagnosticResponse into CoreState"""

    DIAGNOSIS_MAP = {
        ('ground_glass', 'bilateral'): ['viral_pneumonia', 'organizing_pneumonia', 'possible_fibrosis'],
        ('ground_glass', 'unilateral'): ['focal_infection', 'localized_inflammation'],
        ('reticulation', 'bilateral'): ['uip_pattern', 'fibrosis_suspected'],
        ('honeycombing', 'bilateral'): ['advanced_fibrosis', 'uip'],
        ('consolidation', 'any'): ['pneumonia', 'aspiration'],
    }

    def build(self, diagnostic_response, pattern=None, location=None, evidence_findings=None, finding_bindings=None) -> CoreState:
        """Transform diagnostic engine output into explicit CoreState."""

        active_entities = []
        focal_entities = []
        trace = []
        trace_by_entity = {}  # Map entity → trace event for building causality
        edges = []

        # ===== STEP 1: Build ReasoningTrace with proper sequence and causality =====

        seq_counter = 0

        # Location entities first (no dependencies)
        # Use evidence_findings if available (contains combined lobe IDs), otherwise build manually
        location_entities = []
        if evidence_findings:
            # Extract location entities from evidence_findings
            # These can be: left_lower_lobe, right_upper_lobe, left_side, etc.
            lobe_keywords = ['_lobe', '_side']
            location_entities_from_evidence = [e for e in evidence_findings if any(kw in e for kw in lobe_keywords)]

            for loc_id in location_entities_from_evidence:
                if loc_id not in active_entities:
                    active_entities.append(loc_id)
                    location_entities.append(loc_id)
                    trace.append({
                        "id": f"trace_{seq_counter}",
                        "seq": seq_counter,
                        "event": "location_identified",
                        "entityId": loc_id,
                        "causedBy": [],
                        "data": {}
                    })
                    trace_by_entity[loc_id] = seq_counter
                    seq_counter += 1
                    print(f"[BUILDER] Added location entity from evidence: {loc_id}")
        else:
            # Fallback: manual construction (old code)
            if location:
                if location.get('laterality'):
                    loc_id = f"{location['laterality']}_side"
                    if loc_id not in active_entities:
                        active_entities.append(loc_id)
                        location_entities.append(loc_id)
                        trace.append({
                            "id": f"trace_{seq_counter}",
                            "seq": seq_counter,
                            "event": "location_identified",
                            "entityId": loc_id,
                            "causedBy": [],
                            "data": {}
                        })
                        trace_by_entity[loc_id] = seq_counter
                        seq_counter += 1

                if location.get('distribution'):
                    loc_id = f"{location['distribution']}_lobe"
                    if loc_id not in active_entities:
                        active_entities.append(loc_id)
                        location_entities.append(loc_id)
                        trace.append({
                            "id": f"trace_{seq_counter}",
                            "seq": seq_counter,
                            "event": "location_identified",
                            "entityId": loc_id,
                            "causedBy": [],
                            "data": {}
                        })
                        trace_by_entity[loc_id] = seq_counter
                        seq_counter += 1

        # Pattern identified (depends on location)
        if pattern and pattern not in active_entities:
            active_entities.append(pattern)
            trace.append({
                "id": f"trace_{seq_counter}",
                "seq": seq_counter,
                "event": "pattern_identified",
                "entityId": pattern,
                "causedBy": location_entities,  # Finding localized to location
                "data": {}
            })
            trace_by_entity[pattern] = seq_counter
            seq_counter += 1

        # Syndromes (depend on pattern)
        valid_syndromes = []
        if diagnostic_response.syndrome_detected:
            for syndrome in diagnostic_response.syndrome_detected:
                if syndrome not in ['detected_syndromes', 'supporting_findings', 'missing_findings',
                                   'conflicting_findings', 'pattern_identified', 'pattern_description']:
                    valid_syndromes.append(syndrome)

        if not valid_syndromes and pattern == 'ground_glass':
            valid_syndromes = ['ggo_pattern']
        elif not valid_syndromes and pattern == 'reticulation':
            valid_syndromes = ['reticular_pattern']

        for syndrome in valid_syndromes:
            if syndrome not in active_entities:
                active_entities.append(syndrome)
                trace.append({
                    "id": f"trace_{seq_counter}",
                    "seq": seq_counter,
                    "event": "syndrome_detected",
                    "entityId": syndrome,
                    "causedBy": [pattern] if pattern else [],  # Syndrome caused by pattern
                    "data": {}
                })
                trace_by_entity[syndrome] = seq_counter
                seq_counter += 1

        # Differential diagnoses (depend on pattern + syndromes)
        diagnosis_depends_on = [pattern] + valid_syndromes if pattern else valid_syndromes

        if diagnostic_response.differential:
            for idx, diff_item in enumerate(diagnostic_response.differential):
                diagnosis_id = diff_item.get("diagnosis", f"diagnosis_{idx}")
                active_entities.append(diagnosis_id)

                if idx == 0:
                    focal_entities.append(diagnosis_id)
                    trace.append({
                        "id": f"trace_{seq_counter}",
                        "seq": seq_counter,
                        "event": "differential_primary",
                        "entityId": diagnosis_id,
                        "causedBy": diagnosis_depends_on,
                        "data": {"confidence": diff_item.get("confidence", 0.5)}
                    })
                else:
                    trace.append({
                        "id": f"trace_{seq_counter}",
                        "seq": seq_counter,
                        "event": "differential_alternative",
                        "entityId": diagnosis_id,
                        "causedBy": diagnosis_depends_on,
                        "data": {"confidence": diff_item.get("confidence", 0.1)}
                    })
                trace_by_entity[diagnosis_id] = seq_counter
                seq_counter += 1
        else:
            # No differential generated, create mock
            if pattern and location:
                key = (pattern, location.get('laterality', 'any'))
                possible_diagnoses = self.DIAGNOSIS_MAP.get(key, ['possible_infection', 'requires_clinical_correlation'])

                for idx, diagnosis in enumerate(possible_diagnoses[:3]):
                    active_entities.append(diagnosis)
                    if idx == 0:
                        focal_entities.append(diagnosis)

                    trace.append({
                        "id": f"trace_{seq_counter}",
                        "seq": seq_counter,
                        "event": "differential_primary" if idx == 0 else "differential_alternative",
                        "entityId": diagnosis,
                        "causedBy": diagnosis_depends_on,
                        "data": {"confidence": 0.7 if idx == 0 else 0.3 - (idx * 0.1)}
                    })
                    trace_by_entity[diagnosis] = seq_counter
                    seq_counter += 1

        # ===== STEP 2: Build ActiveEdges from existing data =====

        # A. Location → Pattern (localizes)
        # NOTE: Disabled in favor of more precise binding edges from STEP F
        # STEP F will create these edges with proper source clause tracking
        # for loc_id in location_entities:
        #     if pattern:
        #         edges.append({
        #             "id": f"{loc_id}__localizes__{pattern}",
        #             "source": loc_id,
        #             "target": pattern,
        #             "edgeType": "localizes",
        #             "strength": 0.95,
        #             "rationale": f"{pattern} находится в {loc_id}",
        #             "sourceEventId": f"trace_{trace_by_entity.get(loc_id, 0)}"
        #         })

        # B. Pattern → Syndrome (supports/characterizes)
        for syndrome in valid_syndromes:
            if pattern:
                edges.append({
                    "id": f"{pattern}__characterizes__{syndrome}",
                    "source": pattern,
                    "target": syndrome,
                    "edgeType": "characterizes",
                    "strength": 0.85,
                    "rationale": f"{pattern} образует паттерн {syndrome}",
                    "sourceEventId": f"trace_{trace_by_entity.get(pattern, 0)}"
                })

        # C. Pattern → Primary Diagnosis (supports)
        if focal_entities and pattern:
            edges.append({
                "id": f"{pattern}__supports__{focal_entities[0]}",
                "source": pattern,
                "target": focal_entities[0],
                "edgeType": "supports",
                "strength": 0.75,
                "rationale": f"{pattern} поддерживает диагноз {focal_entities[0]}",
                "sourceEventId": f"trace_{trace_by_entity.get(pattern, 0)}"
            })

        # D. Syndrome → Primary Diagnosis (supports)
        for syndrome in valid_syndromes:
            if focal_entities:
                edges.append({
                    "id": f"{syndrome}__supports__{focal_entities[0]}",
                    "source": syndrome,
                    "target": focal_entities[0],
                    "edgeType": "supports",
                    "strength": 0.80,
                    "rationale": f"Синдром {syndrome} поддерживает диагноз {focal_entities[0]}",
                    "sourceEventId": f"trace_{trace_by_entity.get(syndrome, 0)}"
                })

        # ===== STEP 3: Assemble CoreState =====

        # ENSURE all evidence findings are in activeEntityIds
        if evidence_findings:
            for entity in evidence_findings:
                if entity not in active_entities:
                    active_entities.append(entity)
                    print(f"[BUILDER] Adding missing evidence entity: {entity}")

        unique_active = list(dict.fromkeys(active_entities))  # Remove duplicates

        print(f"[BUILDER] Final activeEntityIds: {unique_active}")

        # F. Create binding edges AFTER all entities are in active_entities
        binding_edges = []
        if finding_bindings:
            # Build set of (source, target) pairs for faster duplicate checking
            existing_pairs = set((e.get('source'), e.get('target')) for e in edges)

            for binding in finding_bindings:
                finding = binding.get('finding')
                locations = binding.get('locations', [])
                distributions = binding.get('distributions', [])
                source_clause = binding.get('sourceClause', '')

                # Create edges: location → finding (localizes)
                for loc in locations:
                    if loc in unique_active and finding in unique_active:
                        # Check if edge with same source→target already exists
                        if (loc, finding) not in existing_pairs:
                            edge_id = f"{loc}__localizes__{finding}"
                            edge = {
                                "id": edge_id,
                                "source": loc,
                                "target": finding,
                                "edgeType": "localizes",
                                "strength": 0.95,
                                "rationale": f"Локализация находится в {loc}",
                                "sourceClause": source_clause
                            }
                            edges.append(edge)
                            binding_edges.append(edge)
                            existing_pairs.add((loc, finding))

                # Create edges: distribution → finding (characterizes)
                for dist in distributions:
                    if dist in unique_active and finding in unique_active:
                        # Check if edge with same source→target already exists
                        if (dist, finding) not in existing_pairs:
                            edge_id = f"{dist}__characterizes__{finding}"
                            edge = {
                                "id": edge_id,
                                "source": dist,
                                "target": finding,
                                "edgeType": "characterizes",
                                "strength": 0.85,
                                "rationale": f"Распределение {dist} характеризует находку {finding}",
                                "sourceClause": source_clause
                            }
                            edges.append(edge)
                            binding_edges.append(edge)
                            existing_pairs.add((dist, finding))

            print(f"[BUILDER] Created {len(binding_edges)} binding edges")

        return CoreState(
            activeEntityIds=unique_active,
            focalEntityIds=focal_entities,
            rejectedEntityIds=[],
            activeEdges=edges,  # NOW POPULATED!
            reasoningTrace=trace,  # NOW WITH seq AND causedBy
            selectedQuestion=None,
            guardianEvents=[],
            metadata={
                "totalFindingsCount": len(unique_active),
                "activeSyndromeCount": len(valid_syndromes),
                "alternativeDiagnosesCount": max(0, len(unique_active) - len(focal_entities) - 2),
            }
        )


# ========== OBSERVATION FRAME BUILDER INTEGRATION ==========

def build_findings_from_closed_frames(closed_frames):
    """
    Transform Closed Frames into user-facing Findings.

    Each Closed Frame becomes one Finding for the user.
    Findings are NOT medical concepts — just structured data
    showing what was extracted from each zone.

    Returns:
        List[{
            "id": "finding_001",
            "source_frame_id": "frame_001",
            "display_name": "Finding 1",
            "source_text": "...",
            "markers": [...]
        }]
    """
    findings = []

    for idx, frame in enumerate(closed_frames, 1):
        # Extract key information from frame
        markers = frame.get("markers", [])
        source_text = frame.get("source_text", "")
        frame_id = frame.get("id", f"frame_{idx:03d}")

        # Build display name from locations + findings
        locations = []
        findings_in_frame = []

        for marker in markers:
            marker_type = marker.get("type", "UNKNOWN")
            marker_text = marker.get("text", "")

            if marker_type == "LOCATION":
                locations.append(marker_text)
            elif marker_type == "FINDING":
                findings_in_frame.append(marker_text)

        # Create display name (human-readable, no "Frame" word)
        display_parts = []
        if locations:
            display_parts.append(f"Zone: {', '.join(locations[:2])}")  # Limit to 2 locations
        if findings_in_frame:
            display_parts.append(f"Findings: {', '.join(findings_in_frame[:2])}")  # Limit to 2 findings

        display_name = " | ".join(display_parts) if display_parts else f"Finding {idx}"

        # Create Finding object
        finding = {
            "id": f"finding_{idx:03d}",
            "source_frame_id": frame_id,
            "display_name": display_name,
            "source_text": source_text,
            "marker_count": len(markers),
            "markers": markers,  # Include all markers for debugging
            "locations": [m.get("text", "") for m in markers if m.get("type") == "LOCATION"],
            "findings": [m.get("text", "") for m in markers if m.get("type") == "FINDING"],
            "modifiers": [m.get("text", "") for m in markers if m.get("type") == "MODIFIER"],
        }

        findings.append(finding)

    return findings


# ========== ENDPOINTS ==========

@app.post("/analyze")
def analyze(request: AnalyzeRequest) -> Dict[str, Any]:
    """
    Main diagnostic endpoint.

    Input: Clinical finding description in Russian
    Output: CoreState for visualization
    """

    try:
        print(f"\n{'='*80}")
        print(f"[/analyze] Request received")
        print(f"[/analyze] Input: {request.input_text}")

        # ===== SPEECH MAP LAYER (Linguistic markup) =====
        speech_map = create_speech_map(request.input_text)
        print(f"[SPEECH-MAP] markers: {len(speech_map)}")

        # ===== OBSERVATION FRAME BUILDER LAYER (Zone grouping) =====
        closed_frames = build_closed_frames(speech_map, request.input_text)
        print(f"[OBSERVATION-FRAMES] frames: {len(closed_frames)}")

        # Build user-facing Findings from Closed Frames
        findings = build_findings_from_closed_frames(closed_frames)
        print(f"[FINDINGS] user-facing findings: {len(findings)}")

        # ===== CLAUSE-BASED PARSING =====
        print(f"\n[CLAUSE-PARSER] raw: {request.input_text}")

        clauses = split_into_clinical_clauses(request.input_text)
        print(f"[CLAUSE-PARSER] clauses: {len(clauses)}")

        # Parse each clause independently
        clause_results = []
        for idx, clause in enumerate(clauses, 1):
            print(f"\n[CLAUSE-PARSER] Clause {idx}:")
            print(f"  text: {clause}")

            parsed = parse_clause(clause)
            clause_results.append(parsed)

            print(f"  findings: {parsed['findings']}")
            print(f"  negated_findings: {parsed['negated_findings']}")
            print(f"  location: {parsed['location']}")
            print(f"  distribution: {parsed['distribution']}")
            print(f"  negated: {parsed['negated']}")

        # Aggregate findings with bindings
        aggregation = aggregate_findings_with_bindings(clause_results)
        finding_bindings = aggregation['findingBindings']
        negated_bindings = aggregation['negatedBindings']
        clause_debug = aggregation['clauseDebug']

        print(f"\n[CLAUSE-AGGREGATOR] findingBindings: {len(finding_bindings)}")
        for binding in finding_bindings:
            print(f"  - {binding['finding']} → {binding['locations']} | {binding['distributions']}")

        print(f"\n[CLAUSE-AGGREGATOR] negatedBindings: {len(negated_bindings)}")
        for binding in negated_bindings:
            print(f"  - {binding['finding']}")

        # Build aggregated sets for downstream engines
        all_findings = set()
        all_locations = set()
        all_distributions = set()

        for binding in finding_bindings:
            all_findings.add(binding['finding'])
            all_locations.update(binding['locations'])
            all_distributions.update(binding['distributions'])

        patterns = all_findings
        print(f"\n[CLAUSE-PARSER] finalEntities:")
        print(f"  findings: {patterns}")
        print(f"  locations: {all_locations}")
        print(f"  distributions: {all_distributions}")

        # Use first pattern found, or None if none found (don't use default)
        pattern = list(patterns)[0] if patterns else None

        print(f"[PATTERNS] Final patterns: {patterns}")
        print(f"[PATTERNS] Using for location context: {pattern}")

        # Build location_context from clause analysis
        location_context = {}

        # Extract laterality from clauses
        text_lower = request.input_text.lower()
        if 'право' in text_lower or 'справа' in text_lower:
            location_context['laterality'] = 'right'
            print(f"[LOCATION-PARSER] laterality: RIGHT")
        elif 'лево' in text_lower or 'слева' in text_lower:
            location_context['laterality'] = 'left'
            print(f"[LOCATION-PARSER] laterality: LEFT")
        else:
            print(f"[LOCATION-PARSER] laterality: NOT FOUND")

        print(f"[LOCATION-PARSER] location_context final: {location_context}")
        print(f"[/analyze] Extracted pattern: {pattern}")
        print(f"[/analyze] Extracted location: {location_context}")

        # Step 2: Build evidence findings set from clause parsing
        evidence_findings = set(patterns)  # Start with findings from clause parsing

        # Add all locations and distributions from clauses
        evidence_findings.update(all_locations)
        evidence_findings.update(all_distributions)

        print(f"\n[/analyze] Evidence findings: {evidence_findings}")

        # Step 3: Import SyndromeEngine and DifferentialEngine directly for testing
        from ayra.core.syndrome_engine import SyndromeEngine
        from ayra.core.differential_engine import DifferentialEngine
        from ayra.core.report_engine import ReportEngine

        # Detect syndromes
        syndrome_engine = SyndromeEngine()
        syndromes = syndrome_engine.detect_syndromes(evidence_findings, location_context)
        print(f"[/analyze] Detected syndromes: {syndromes}")

        # Generate differential
        differential_engine = DifferentialEngine()
        differential_result = differential_engine.generate_differential(
            evidence_findings, syndromes or [], location_context
        )

        if isinstance(differential_result, dict):
            differential_dict = differential_result
        elif isinstance(differential_result, list):
            differential_dict = {
                "primary_candidate": differential_result[0] if differential_result else None,
                "alternative_candidates": differential_result[1:] if len(differential_result) > 1 else []
            }
        else:
            differential_dict = {}

        print(f"[/analyze] Differential: {differential_dict}")

        # Generate report
        report_engine = ReportEngine()
        report = report_engine.generate_report(
            evidence_findings,
            syndromes or [],
            differential_dict,
            location_context
        )

        # Build response object
        class SimpleResponse:
            def __init__(self):
                self.status = "ok"
                self.description = report.get("description", "") if report else ""
                self.impression = report.get("impression", "") if report else ""
                self.reasoning = report.get("reasoning", "") if report else ""
                self.differential = report.get("differential", []) if report else []
                self.syndrome_detected = list(syndromes) if syndromes else None

        response = SimpleResponse()

        print(f"[/analyze] Diagnostic status: {response.status}")
        print(f"[/analyze] Syndromes: {response.syndrome_detected}")
        print(f"[/analyze] Differentials: {len(response.differential or [])} candidates")

        # Step 4: Build CoreState (pass evidence_findings which includes combined lobe entities)
        builder = CoreStateBuilder()
        core_state = builder.build(response, pattern=pattern, location=location_context, evidence_findings=evidence_findings, finding_bindings=finding_bindings)

        print(f"[/analyze] CoreState.activeEntityIds: {core_state.activeEntityIds}")
        print(f"[/analyze] CoreState.focalEntityIds: {core_state.focalEntityIds}")
        print(f"[/analyze] CoreState.reasoningTrace events: {len(core_state.reasoningTrace)}")
        print(f"[/analyze] CoreState.activeEdges: {len(core_state.activeEdges)}")

        # Extract binding edges from activeEdges (those with sourceClause field)
        binding_edges = [e for e in core_state.activeEdges if e.get('sourceClause')]
        print(f"[/analyze] Binding edges exported: {len(binding_edges)}")

        print(f"{'='*80}\n")

        # Convert sets to lists for JSON serialization
        def serialize_findings(bindings):
            return [
                {
                    'finding': b['finding'],
                    'associated_findings': b.get('associated_findings', []),  # NEW: associated findings
                    'locations': b.get('locations', []),
                    'distributions': b.get('distributions', []),
                    'sourceClause': b.get('sourceClause', '')
                }
                for b in bindings
            ]

        def serialize_negated(bindings):
            return [
                {
                    'finding': b['finding'],
                    'sourceClause': b.get('sourceClause', '')
                }
                for b in bindings
            ]

        # Split into field blocks (NEW: explicit field block layer)
        field_blocks = split_into_field_blocks(request.input_text)

        # Transform to ClinicalThoughtUnit layer (NEW)
        clinical_thought_units = transform_to_clinical_thought_unit(finding_bindings)

        # Create simplified thought unit for API response
        thought_units_api = []
        for unit in clinical_thought_units:
            thought_units_api.append({
                'finding': unit['finding'],
                'associated_findings': unit['associated_findings'],
                'distributions': unit['distributions'],
                'clinical_phrase': unit['clinical_phrase'],
                'next_question': unit['next_question'],
                'diagnostic_direction': unit['diagnostic_direction'],
            })

        return {
            "success": True,
            "message": "Analysis complete",
            "speech_map": speech_map,  # Linguistic markup layer (debug)
            "closed_frames": closed_frames,  # Zone grouping layer (debug)
            "findings": findings,  # User-facing structured findings (technical)
            "debug": {
                "clauseDebug": clause_debug,
                "findingBindings": serialize_findings(finding_bindings),
                "negatedBindings": serialize_negated(negated_bindings),
                "bindingEdges": binding_edges
            },
            "field_blocks": field_blocks,  # Field block layer for transparency
            "coreState": core_state.dict(),
            "clinical_thought_units": thought_units_api,  # Clinical reasoning layer
        }

    except Exception as e:
        print(f"[/analyze] ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/validate-parser")
def validate_parser(request: AnalyzeRequest):
    """
    Parse protocol and return raw parser output (no AI/Synthesis).
    Used for clinical validation UI to verify parser accuracy.
    Frontend expects: findingBindings, negatedBindings, clauseDebug
    """
    text = request.input_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty input")

    try:
        # Split into clauses
        clauses = split_into_clinical_clauses(text)

        # Parse each clause
        clause_results = []
        for clause in clauses:
            clause_result = parse_clause(clause)
            clause_results.append(clause_result)

        # Aggregate findings with bindings
        aggregation = aggregate_findings_with_bindings(clause_results)

        # Format for frontend
        response = {
            "protocol": text,
            "findingBindings": aggregation['findingBindings'],
            "negatedBindings": aggregation['negatedBindings'],
            "clauseDebug": aggregation['clauseDebug']
        }

        print(f"[/validate-parser] Returning {len(aggregation['findingBindings'])} findings")
        return response
    except Exception as e:
        print(f"[/validate-parser] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/save-validation-error")
def save_validation_error(data: dict):
    """
    Save clinical validation error to validation.json.
    Doctor marks errors encountered during validation.
    """
    import os
    from pathlib import Path

    validation_file = Path('/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/validation.json')

    # Load existing errors
    errors = []
    if validation_file.exists():
        try:
            with open(validation_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if content.strip():
                    data_list = json.loads(content)
                    errors = data_list if isinstance(data_list, list) else []
        except:
            errors = []

    # Add new error
    new_error = {
        "timestamp": data.get('timestamp', ''),
        "protocol": data.get('protocol', ''),
        "parserOutput": data.get('parserOutput', {}),
        "errorType": data.get('errorType', ''),
        "doctorComment": data.get('doctorComment', ''),
        "savedAt": str(__import__('datetime').datetime.now().isoformat())
    }

    errors.append(new_error)

    # Save to file
    with open(validation_file, 'w', encoding='utf-8') as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)

    return {
        "status": "saved",
        "totalErrors": len(errors),
        "errorFile": str(validation_file)
    }


@app.get("/get-validation-history")
def get_validation_history():
    """
    Retrieve validation error history with statistics.
    """
    from pathlib import Path

    validation_file = Path('/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/validation.json')

    errors = []
    if validation_file.exists():
        try:
            with open(validation_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if content.strip():
                    data_list = json.loads(content)
                    errors = data_list if isinstance(data_list, list) else []
        except:
            errors = []

    return {
        "errors": errors,
        "totalCount": len(errors),
        "validationFile": str(validation_file)
    }


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "service": "AYRA Backend with CoreState",
        "endpoints": {
            "POST /analyze": "Main diagnostic endpoint (with CoreState)",
            "POST /validate-parser": "Parser validation only (full report testing)",
            "POST /save-validation-error": "Save clinical validation error",
            "GET /get-validation-history": "Get validation history",
            "GET /health": "Health check",
        }
    }


# ========== MAIN ==========

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*80)
    print("AYRA BACKEND SERVER — CoreState Integration")
    print("="*80)
    print("\nStarting server on http://0.0.0.0:8000")
    print("\nTest with:")
    print('  curl -X POST http://localhost:8000/analyze \\')
    print('    -H "Content-Type: application/json" \\')
    print('    -d \'{"input_text": "матовое стекло в верхней доле правого лёгкого"}\'')
    print("\n" + "="*80 + "\n")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
