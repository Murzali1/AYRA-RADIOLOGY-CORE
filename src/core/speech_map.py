# src/core/speech_map.py
"""
Speech Map — лингвистическая карта диктовки врача.

Это ТОЛЬКО разметка структуры речи.
НЕ клинический анализ.
НЕ медицинские решения.

SEPARATOR — только маркер переходного слова, не решение о блоке.
CONNECTOR — только соединительное слово, не решение о связи.
FINDING — просто находка, не разделяется на главную/вторичную.

Все решения принимает Observation Builder.
"""

from dataclasses import dataclass
from typing import List
import re


@dataclass
class Marker:
    """Один лингвистический маркер"""
    type: str              # LOCATION, ACTION, FINDING и т.д.
    text: str              # Исходный текст маркера
    position: int          # Позиция в исходном тексте

    def to_dict(self):
        return {
            "type": self.type,
            "text": self.text,
            "position": self.position
        }


class SpeechMap:
    """Лингвистическая разметка диктовки врача"""

    # LOCATION: где
    LOCATION_PATTERNS = [
        # Доли с разными падежами
        r'в\s+верхн(?:ей|их)?\s+доле\b',
        r'в\s+нижн(?:ей|их)?\s+доле\b',
        r'в\s+средн(?:ей)?\s+доле\b',
        r'в\s+верхн(?:ей|их)?\s+долях?\b',
        r'в\s+нижн(?:ей|их)?\s+долях?\b',

        # Сегменты
        r'в\s+[sS]\d+\b',

        # Анатомические позиции
        r'субплеврально\b',
        r'перибронховаскулярно\b',
        r'парамедиастинально\b',
        r'паратрахеально\b',
        r'в\s+апикальных?\s+отделах?\b',
        r'в\s+базальных?\s+отделах?\b',
        r'на\s+периферии\b',
        r'в\s+центре\s+лёгкого\b',

        # Латеральность
        r'справа\b',
        r'слева\b',
        r'двусторонне\b',
        r'билатерально\b',

        # Лёгкие
        r'в\s+правом?\s+лёгком?\b',
        r'в\s+левом?\s+лёгком?\b',
        r'обоих?\s+лёгких?\b',
    ]

    # ACTION: что врач делает
    ACTION_PATTERNS = [
        r'определяется\b',
        r'выявляется\b',
        r'визуализируется\b',
        r'видно\b',
        r'видны\b',
        r'отмечается\b',
        r'имеются?\b',
        r'прослеживается\b',
        r'регистрируется\b',
        r'наблюдается\b',
        r'сохраняется\b',
    ]

    # FINDING: что обнаружено (без разделения на типы)
    FINDING_PATTERNS = [
        # Составные термины (сначала, чтобы имели приоритет)
        r'участок[и]?\s+матов(?:ого|ой)\s+стекла\b',
        r'сотов(?:ая|ой|ую|ых)\s+перестройк(?:а|и|ой|ы|е)\b',
        r'сотовид(?:ная|ной|ную|ных)\s+перестройк(?:а|и|ой|ы|е)\b',
        r'тракционн(?:ый|ые|ых|ого|ой|ом|ыми|ым)\s+бронхоэктаз(?:ы|ов|е)?\b',
        r'воздушн(?:ая|ой|ую|ые|ых)\s+ловушк(?:a|и)\b',
        r'интерстициальное\s+утолщение\b',

        # Простые термины
        r'ретикуляция\b',
        r'матов(?:ое|ой|ого|ую|ый|ая|ого|ой|ом|ыми)?\s+стекло\b',
        r'перестройк(?:a|и|ой|ы|е|ой)\b',
        r'консолидация\b',
        r'уплотнение\b',
        r'эмфизема\b',
        r'узел\b',
        r'очаг\b',
        r'инфильтрат\b',
        r'плотность\b',
        r'ателектаз\b',
        r'бронхиэктаз(?:ы|е|ами)?\b',
        r'бронхоэктаз(?:ы|е|ами)?\b',
        r'тракционн(?:ый|ые|ых|ого|ой|ом|ыми|ым)?\b',
        r'дилатация\b',
        r'солидн(?:ый|ые|ого|ой|ом|ыми|ых)?\b',
        r'honeycombing\b',
    ]

    # MODIFIER: как выглядит
    MODIFIER_PATTERNS = [
        r'размером? (?:до |около )?[\d.,]+ см\b',
        r'[\d.,]+ мм\b',
        r'крупные?\b',
        r'мелкие?\b',
        r'малые?\b',
        r'микро-\w+\b',
        r'диффузно\b',
        r'диффузная\b',
        r'локально\b',
        r'локальная\b',
        r'множественные?\b',
        r'рассеянные?\b',
        r'сливающиеся?\b',
        r'фокальные?\b',
        r'фокусные?\b',
        r'выраженная?\b',
        r'слабо выраженная?\b',
        r'умеренно выраженная?\b',
        r'ярко выраженная?\b',
        r'явная?\b',
        r'явно\b',
    ]

    # CONNECTOR: просто соединительное слово
    CONNECTOR_PATTERNS = [
        r'\bс\b',
        r'\bи\b',
        r'на фоне\b',
        r'вместе с\b',
        r'сопровождается\b',
        r'сочетается с\b',
        r'без\b',
    ]

    # NEGATION: отрицание
    NEGATION_PATTERNS = [
        r'не определяется\b',
        r'не выявлено\b',
        r'не выявляется\b',
        r'не видно\b',
        r'отсутствует\b',
        r'отсутствуют\b',
        r'нет\b',
        r'без признаков\b',
    ]

    # SEPARATOR: просто переходное слово
    SEPARATOR_PATTERNS = [
        r'и еще\b',
        r'еще здесь\b',
        r'вот еще\b',
        r'также\b',
        r'кроме того\b',
        r'дополнительно\b',
        r'отдельно\b',
        r'далее\b',
        r'помимо этого\b',
    ]

    def __init__(self):
        self.compiled_patterns = self._compile_patterns()

    def _compile_patterns(self):
        """Компилирует регулярные выражения"""
        return {
            'LOCATION': [re.compile(p, re.IGNORECASE) for p in self.LOCATION_PATTERNS],
            'ACTION': [re.compile(p, re.IGNORECASE) for p in self.ACTION_PATTERNS],
            'FINDING': [re.compile(p, re.IGNORECASE) for p in self.FINDING_PATTERNS],
            'MODIFIER': [re.compile(p, re.IGNORECASE) for p in self.MODIFIER_PATTERNS],
            'CONNECTOR': [re.compile(p, re.IGNORECASE) for p in self.CONNECTOR_PATTERNS],
            'NEGATION': [re.compile(p, re.IGNORECASE) for p in self.NEGATION_PATTERNS],
            'SEPARATOR': [re.compile(p, re.IGNORECASE) for p in self.SEPARATOR_PATTERNS],
        }

    def map_speech(self, text: str) -> List[Marker]:
        """Разбивает текст на лингвистические маркеры"""
        markers = []
        pos = 0
        remaining_text = text

        while pos < len(text):
            # Пропускаем пробелы
            while pos < len(text) and text[pos].isspace():
                pos += 1
                remaining_text = text[pos:]

            if pos >= len(text):
                break

            matched = False
            best_match = None
            best_marker_type = None
            best_marker_length = 0

            # Приоритет: более специфичные первыми
            priority_order = [
                'NEGATION',
                'SEPARATOR',
                'CONNECTOR',
                'FINDING',
                'ACTION',
                'LOCATION',
                'MODIFIER',
            ]

            for marker_type in priority_order:
                for pattern in self.compiled_patterns[marker_type]:
                    match = pattern.match(remaining_text)
                    if match:
                        match_length = len(match.group(0))
                        if match_length > best_marker_length:
                            best_match = match
                            best_marker_type = marker_type
                            best_marker_length = match_length
                            matched = True
                            break

            if matched and best_match:
                marker_text = best_match.group(0)
                markers.append(Marker(
                    type=best_marker_type,
                    text=marker_text,
                    position=pos
                ))
                pos += len(marker_text)
                remaining_text = text[pos:]
            else:
                # Неклассифицированный фрагмент
                word_match = re.match(r'\S+', remaining_text)
                if word_match:
                    word = word_match.group(0)
                    markers.append(Marker(
                        type='UNKNOWN',
                        text=word,
                        position=pos
                    ))
                    pos += len(word)
                    remaining_text = text[pos:]
                else:
                    pos += 1
                    remaining_text = text[pos:]

            # Конец предложения
            if pos < len(text) and text[pos] == '.':
                markers.append(Marker(
                    type='END',
                    text='.',
                    position=pos
                ))
                pos += 1
                remaining_text = text[pos:]

        return markers


def create_speech_map(text: str) -> List[dict]:
    """Public API для создания Speech Map"""
    speech_map = SpeechMap()
    markers = speech_map.map_speech(text)
    return [marker.to_dict() for marker in markers]
