# src/core/observation_frame.py
"""
Observation Frame Builder — группировка маркеров Speech Map в Closed Frames.

Это ТОЛЬКО группировка маркеров по зонам.
НЕ клинический анализ.
НЕ медицинские решения.

Правила группировки:
1. Новый Frame открывается при первом значимом маркере (не UNKNOWN)
2. Frame закрывается при END
3. SEPARATOR + LOCATION → закрыть предыдущий, начать новый
4. Конец входа без END → закрыть с ready_reason = END_OF_INPUT
5. Все маркеры сохраняются как есть
6. UNKNOWN маркеры не удалять
7. Никакой клинической интерпретации
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from uuid import uuid4


@dataclass
class ClosedFrame:
    """Закрытый (завершённый) Frame для обработки"""
    id: str
    state: str = "CLOSED"
    markers: List[Dict] = field(default_factory=list)
    source_text: str = ""
    metadata: Dict = field(default_factory=dict)

    def to_dict(self):
        return {
            "id": self.id,
            "state": self.state,
            "markers": self.markers,
            "source_text": self.source_text,
            "metadata": self.metadata
        }


class ObservationFrameBuilder:
    """Группирует маркеры Speech Map в независимые Closed Frames"""

    def __init__(self):
        self.frames: List[ClosedFrame] = []
        self.current_frame_markers: List[Dict] = []
        self.current_frame_id: str = ""
        self.frame_counter: int = 0

    def build_closed_frames(self, speech_map: List[Dict], full_text: str = "") -> List[Dict]:
        """
        Преобразует Speech Map в Closed Frames.

        Аргументы:
            speech_map: List маркеров из Speech Map
            full_text: Исходный текст для reference

        Возвращает:
            List Closed Frames в dict формате
        """
        self.frames = []
        self.current_frame_markers = []
        self.current_frame_id = ""
        self.frame_counter = 0

        if not speech_map:
            return []

        prev_was_separator = False
        prev_separator_marker = None

        for i, marker in enumerate(speech_map):
            marker_type = marker.get("type")
            marker_text = marker.get("text", "")

            # SEPARATOR маркер — флаг для следующего маркера
            if marker_type == "SEPARATOR":
                prev_was_separator = True
                prev_separator_marker = marker
                continue

            # LOCATION после SEPARATOR → закрыть текущий, начать новый
            if prev_was_separator and marker_type == "LOCATION":
                # Закрыть текущий Frame если есть маркеры
                if self.current_frame_markers:
                    self._close_frame("SEPARATOR_LOCATION")

                # Начать новый Frame
                self._start_new_frame()
                self.current_frame_markers.append(marker)
                prev_was_separator = False
                prev_separator_marker = None
                continue

            # Если был SEPARATOR но не LOCATION, просто продолжить текущий Frame
            # (SEPARATOR маркер не включаем в маркеры Frame)
            prev_was_separator = False
            prev_separator_marker = None

            # END маркер → закрыть Frame
            if marker_type == "END":
                if self.current_frame_markers:
                    self._close_frame("END")
                self._start_new_frame()  # Готово к новому Frame после END
                continue

            # Первый значимый маркер (не UNKNOWN, не SEPARATOR, не END)
            if not self.current_frame_id and marker_type != "UNKNOWN":
                self._start_new_frame()

            # Добавить маркер в текущий Frame
            if self.current_frame_id:
                self.current_frame_markers.append(marker)

        # Закрыть последний Frame если есть маркеры
        if self.current_frame_markers:
            self._close_frame("END_OF_INPUT")

        return [frame.to_dict() for frame in self.frames]

    def _start_new_frame(self):
        """Начать новый Frame"""
        self.frame_counter += 1
        self.current_frame_id = f"frame_{self.frame_counter:03d}"
        self.current_frame_markers = []

    def _close_frame(self, ready_reason: str):
        """Закрыть текущий Frame и сохранить его"""
        if not self.current_frame_id:
            return

        # Собрать текст Frame из маркеров
        frame_text = " ".join(m.get("text", "") for m in self.current_frame_markers)

        # Подсчитать типы маркеров
        marker_types_count = {}
        for marker in self.current_frame_markers:
            mtype = marker.get("type", "UNKNOWN")
            marker_types_count[mtype] = marker_types_count.get(mtype, 0) + 1

        # Создать Closed Frame
        frame = ClosedFrame(
            id=self.current_frame_id,
            state="CLOSED",
            markers=self.current_frame_markers,
            source_text=frame_text,
            metadata={
                "marker_count": len(self.current_frame_markers),
                "marker_types": marker_types_count,
                "ready_reason": ready_reason
            }
        )

        self.frames.append(frame)
        self.current_frame_id = ""
        self.current_frame_markers = []


def build_closed_frames(speech_map: List[Dict], full_text: str = "") -> List[Dict]:
    """
    Public API для создания Closed Frames из Speech Map.

    Аргументы:
        speech_map: List маркеров из Speech Map
        full_text: Исходный текст (опционально)

    Возвращает:
        List Closed Frames
    """
    builder = ObservationFrameBuilder()
    return builder.build_closed_frames(speech_map, full_text)
