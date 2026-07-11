# src/core/cognitive_core/activation_mapper.py
"""
Activation Mapper — первый модуль Cognitive Core.

Превращает Finding markers в активации узлов ядра.

Это ТОЛЬКО маппинг текста на узлы.
НЕ диагностика.
НЕ выбор вопроса.
НЕ propagation.

Входные данные: Finding (из API response)
Выходные данные: Активированные узлы (node_id, activation)
"""

from typing import List, Dict, Any, Optional
import re


class ActivationMapper:
    """Маппирует Finding на узлы Cognitive Core"""

    # Словарь маппинга FINDINGS → node_id
    FINDING_MAPPING = {
        # Ground Glass (разные падежи)
        'матовое стекло': 'ground_glass',
        'матовой стекло': 'ground_glass',
        'матового стекла': 'ground_glass',
        'участок матового стекла': 'ground_glass',
        'участок матовой стекла': 'ground_glass',
        'участок матовго стекла': 'ground_glass',

        # Honeycombing (только основной вариант для избежания ложных срабатываний)
        'сотовая перестройка': 'honeycombing',
        'сотовой перестройкой': 'honeycombing',

        # Reticulation
        'ретикуляция': 'reticulation',

        # Traction Bronchiectasis (разные падежи)
        'тракционный бронхоэктаз': 'traction_bronchiectasis',
        'тракционные бронхоэктазы': 'traction_bronchiectasis',
        'тракционной бронхоэктаз': 'traction_bronchiectasis',
        'тракционными бронхоэктазами': 'traction_bronchiectasis',
        'тракционная бронхоэктазия': 'traction_bronchiectasis',
        'тракционные': 'traction_bronchiectasis',
        'бронхоэктаза': 'traction_bronchiectasis',
        'бронхоэктазы': 'traction_bronchiectasis',
        'бронхоэктазами': 'traction_bronchiectasis',

        # Pulmonary Nodule
        'солидный узел размером 20 мм': 'pulmonary_nodule',
        'солидный узел размером 15 мм': 'pulmonary_nodule',
        'солидный узел размером 10 мм': 'pulmonary_nodule',
        'полусолидный узел размером 15 мм': 'pulmonary_nodule',
        'узел': 'pulmonary_nodule',
        'солидный узел': 'pulmonary_nodule',
        'полусолидный узел': 'pulmonary_nodule',
        'солидный': 'pulmonary_nodule',
        'твёрдый узел': 'pulmonary_nodule',

        # Consolidation (разные падежи)
        'консолидация': 'consolidation',
        'консолидативные изменения': 'consolidation',
        'консолидативные': 'consolidation',
        'консолидативной': 'consolidation',

        # Air Trapping
        'воздушная ловушка': 'air_trapping',
        'воздушные ловушки': 'air_trapping',
        'воздушные пробки': 'air_trapping',

        # Air Bronchogram
        'воздушная бронхограмма': 'air_bronchogram',
        'воздушная бронхография': 'air_bronchogram',
        'бронхограмма': 'air_bronchogram',
        'воздушный бронхограмм': 'air_bronchogram',

        # Emphysema (разные падежи)
        'эмфизема': 'emphysema',
        'эмфизема': 'emphysema',
        'эмфизем': 'emphysema',

        # Cavitation (разные падежи) - более specific чтобы избежать ложных срабатываний
        'полость': 'cavitation',
        'полости': 'cavitation',
        'каверна': 'cavitation',
        'кавернозная': 'cavitation',
        'кавитация': 'cavitation',

        # Pleural Effusion (разные падежи) - только явные комбинации
        'плевральный выпот': 'pleural_effusion',
        'плевральная жидкость': 'pleural_effusion',
        'плевральной жидкость': 'pleural_effusion',
        'выпот плевральный': 'pleural_effusion',

        # Tree in Bud
        'дерево в почках': 'tree_in_bud',
        'дерево на почке': 'tree_in_bud',
        'симптом дерева на почке': 'tree_in_bud',
        'симптом дерева в почках': 'tree_in_bud',
        'tree-in-bud': 'tree_in_bud',
        'tree in bud': 'tree_in_bud',

        # Architectural Distortion (разные падежи)
        'архитектурная деформация': 'architectural_distortion',
        'архитектурной деформация': 'architectural_distortion',
        'деформация архитектуры': 'architectural_distortion',

        # Atelectasis (разные падежи)
        'ателектаз': 'atelectasis',
        'ателектаза': 'atelectasis',
        'ателектазы': 'atelectasis',

        # Reverse Halo
        'обратный halo': 'reverse_halo',
        'обратный ореол': 'reverse_halo',
        'reverse halo': 'reverse_halo',

        # Centrilobular Nodules
        'центролобулярные узелки': 'centrilobular_nodules',
        'центролобулярный узелок': 'centrilobular_nodules',
        'центролобулярные': 'centrilobular_nodules',

        # Mosaic Attenuation (разные падежи)
        'мозаичная вентиляция': 'mosaic_attenuation',
        'мозаичная плотность': 'mosaic_attenuation',
        'мозаичная': 'mosaic_attenuation',
    }

    # Словарь маппинга LOCATIONS → node_id
    # ПОРЯДОК ВАЖЕН: более специфичные ДОЛЖНЫ быть раньше менее специфичных!
    LOCATION_MAPPING = {
        # === СПЕЦИФИЧНЫЕ КОМБИНАЦИИ (проверять в первую очередь) ===

        # Right Upper Lobe (специфичные комбинации)
        'в верхней доле справа': 'right_upper_lobe',
        'в верхней доле правого': 'right_upper_lobe',
        'верхняя доля справа': 'right_upper_lobe',
        'верхней доле справа': 'right_upper_lobe',
        'верхней доле правого': 'right_upper_lobe',

        # Right Upper Lobe (когда приходит отдельно "верхней доле" и "справа")
        'верхней доле справа': 'right_upper_lobe',
        'верхней доле': 'right_upper_lobe',
        'верхняя доля': 'right_upper_lobe',
        'в верхней доле': 'right_upper_lobe',

        # Right Lower Lobe
        'в нижней доле справа': 'right_lower_lobe',
        'нижней доле справа': 'right_lower_lobe',
        'нижняя доля справа': 'right_lower_lobe',

        # Left Lower Lobe
        'в нижней доле слева': 'left_lower_lobe',
        'нижней доле слева': 'left_lower_lobe',
        'нижняя доля слева': 'left_lower_lobe',

        # Left Upper Lobe (специфичные комбинации)
        'в верхней доле слева': 'left_upper_lobe',
        'в верхней доле левого': 'left_upper_lobe',
        'верхняя доля слева': 'left_upper_lobe',
        'верхней доле слева': 'left_upper_lobe',
        'верхней доле левого': 'left_upper_lobe',

        # Bilateral Lower Lobes (специфичные)
        'в нижних долях обоих лёгких': 'bilateral_lower_lobes',
        'нижних долях обоих лёгких': 'bilateral_lower_lobes',
        'нижние доли обоих лёгких': 'bilateral_lower_lobes',

        # S6 комбинации (специфичные)
        'в S6 слева': 'left_s6',
        'S6 слева': 'left_s6',
        'в S6 справа': 'right_s6',
        'S6 справа': 'right_s6',

        # Subpleural Distribution
        'субплеврально': 'subpleural_distribution',
        'субплевральные отделы': 'subpleural_distribution',
        'в субплевральных отделах': 'subpleural_distribution',

        # Peribronchovascular Distribution
        'перибронховаскулярно': 'peribronchovascular_distribution',
        'перибронховаскулярное': 'peribronchovascular_distribution',
        'перибронховаскулярной': 'peribronchovascular_distribution',
        'перибронховаскулярной зоне': 'peribronchovascular_distribution',
        'перибронховаскулярное распределение': 'peribronchovascular_distribution',

        # Bilateral Lower Lobes (additional combinations)
        'в обеих нижних долях': 'bilateral_lower_lobes',
        'обеих нижних долях': 'bilateral_lower_lobes',
        'обеих нижних': 'bilateral_lower_lobes',
        'в обеих нижних': 'bilateral_lower_lobes',

        # Bilateral Upper Lobes
        'верхние доли': 'bilateral_upper_lobes',
        'верхних долях': 'bilateral_upper_lobes',
        'верхние доли обоих лёгких': 'bilateral_upper_lobes',
        'в обеих верхних': 'bilateral_upper_lobes',
        'обоих верхних': 'bilateral_upper_lobes',

        # === МЕНЕЕ СПЕЦИФИЧНЫЕ (проверять после) ===

        # Right Lung (общее)
        'правое лёгкое': 'right_lung',
        'в правом лёгком': 'right_lung',

        # Left Lung (общее)
        'левое лёгкое': 'left_lung',
        'в левом лёгком': 'left_lung',

        # Lower lobes (без bilateral)
        'нижние доли': 'bilateral_lower_lobes',
        'нижних долях': 'bilateral_lower_lobes',
        'нижние доли обоих лёгких': 'bilateral_lower_lobes',

        # === САМЫЕ ОБЩИЕ (проверять в последнюю очередь) ===
        'справа': 'right_lung',
        'слева': 'left_lung',
        'в S6': 'left_s6',
    }

    # Словарь маппинга MODIFIERS → node_id
    MODIFIER_MAPPING = {
        # Sizes (разные варианты)
        'размером 12 мм': 'size_12mm',
        'размером 10 мм': 'size_10mm',
        'размером 15 мм': 'size_15mm',
        'размером 8 мм': 'size_8mm',
        'размером 20 мм': 'size_20mm',
        '12 мм': 'size_12mm',
        '10 мм': 'size_10mm',
        '15 мм': 'size_15mm',
        '8 мм': 'size_8mm',
        '20 мм': 'size_20mm',
        '20mm': 'size_20mm',
        '10mm': 'size_10mm',
        '15mm': 'size_15mm',
        '8mm': 'size_8mm',

        # Distribution (разные варианты)
        'множественные': 'multifocal',
        'мультифокальные': 'multifocal',
        'рассеянные': 'scattered',

        # Spiculation (разные падежи)
        'спикуляции': 'spiculation',
        'спикулы': 'spiculation',
        'спикулярные': 'spiculation',

        # Calcification (разные падежи)
        'кальцинаты': 'calcification',
        'кальцинация': 'calcification',
        'кальцинированные': 'calcification',

        # Density types
        'жир': 'fat_density',
        'жировой': 'fat_density',

        # Solid Density
        'солидный': 'solid_density',
        'твёрдый': 'solid_density',
        'плотный': 'solid_density',

        # Subsolid Density
        'субсолидный': 'subsolid_density',
        'полусолидный': 'part_solid_density',
        'частично солидный': 'part_solid_density',
    }

    def __init__(self):
        pass

    def map_finding_to_activations(self, finding: Dict[str, Any]) -> Dict[str, Any]:
        """
        Маппирует один Finding на активированные узлы.

        Аргументы:
            finding: Объект Finding из API response findings[]

        Возвращает:
            {
                "finding_id": "finding_001",
                "source_text": "...",
                "activated_nodes": [
                    {
                        "node_id": "ground_glass",
                        "node_type": "finding",
                        "source_text": "участок матового стекла",
                        "activation": 1.0
                    },
                    ...
                ],
                "raw_finding": {...}
            }
        """

        finding_id = finding.get("id", "unknown")
        source_text = finding.get("source_text", "")
        locations = finding.get("locations", [])
        findings = finding.get("findings", [])
        modifiers = finding.get("modifiers", [])

        activated_nodes = []
        processed_node_ids = set()  # Избежать дублей

        # === ОБРАБОТКА КОМБИНАЦИЙ LOCATIONS ===
        # Если есть компоненты (верхней доле + справа), комбинируем их
        locations_lower = [loc.lower().strip() for loc in locations]
        combined_text = " ".join(locations_lower)

        # Проверяем комбинированные location patterns
        if "верхней доле" in combined_text and "справа" in combined_text:
            if "right_upper_lobe" not in processed_node_ids:
                activated_nodes.append({
                    "node_id": "right_upper_lobe",
                    "node_type": "location",
                    "source_text": " + ".join(locations),
                    "activation": 1.0
                })
                processed_node_ids.add("right_upper_lobe")
        elif "верхней доле" in combined_text and "слева" in combined_text:
            if "left_upper_lobe" not in processed_node_ids:
                activated_nodes.append({
                    "node_id": "left_upper_lobe",
                    "node_type": "location",
                    "source_text": " + ".join(locations),
                    "activation": 1.0
                })
                processed_node_ids.add("left_upper_lobe")
        elif "s6" in combined_text and "слева" in combined_text:
            if "left_s6" not in processed_node_ids:
                activated_nodes.append({
                    "node_id": "left_s6",
                    "node_type": "location",
                    "source_text": " + ".join(locations),
                    "activation": 1.0
                })
                processed_node_ids.add("left_s6")
        elif "s6" in combined_text and "справа" in combined_text:
            if "right_s6" not in processed_node_ids:
                activated_nodes.append({
                    "node_id": "right_s6",
                    "node_type": "location",
                    "source_text": " + ".join(locations),
                    "activation": 1.0
                })
                processed_node_ids.add("right_s6")

        # === МАППИНГ FINDINGS ===
        for finding_text in findings:
            finding_lower = finding_text.lower().strip()

            # Точный матч
            node_id = self.FINDING_MAPPING.get(finding_lower)

            if node_id and node_id not in processed_node_ids:
                activated_nodes.append({
                    "node_id": node_id,
                    "node_type": "finding",
                    "source_text": finding_text,
                    "activation": 1.0
                })
                processed_node_ids.add(node_id)
                # Также ищем размер в composite findings (e.g., "солидный узел размером 20 мм")
                size_match = re.search(r'размером\s+(\d+)\s+мм', finding_lower)
                if size_match:
                    size_mm = size_match.group(1)
                    size_node_id = f'size_{size_mm}mm'
                    if size_node_id in ['size_8mm', 'size_10mm', 'size_12mm', 'size_15mm', 'size_20mm'] and size_node_id not in processed_node_ids:
                        activated_nodes.append({
                            "node_id": size_node_id,
                            "node_type": "modifier",
                            "source_text": f'размером {size_mm} мм',
                            "activation": 1.0
                        })
                        processed_node_ids.add(size_node_id)
                continue

            # Подстроковый поиск (сортируем по длине ключа от длинных к коротким)
            sorted_keys = sorted(self.FINDING_MAPPING.items(), key=lambda x: len(x[0]), reverse=True)
            for key, value in sorted_keys:
                if key in finding_lower and value not in processed_node_ids:
                    activated_nodes.append({
                        "node_id": value,
                        "node_type": "finding",
                        "source_text": finding_text,
                        "activation": 1.0
                    })
                    processed_node_ids.add(value)
                    # Также ищем размер в composite findings
                    size_match = re.search(r'размером\s+(\d+)\s+мм', finding_lower)
                    if size_match:
                        size_mm = size_match.group(1)
                        size_node_id = f'size_{size_mm}mm'
                        if size_node_id in ['size_8mm', 'size_10mm', 'size_12mm', 'size_15mm', 'size_20mm'] and size_node_id not in processed_node_ids:
                            activated_nodes.append({
                                "node_id": size_node_id,
                                "node_type": "modifier",
                                "source_text": f'размером {size_mm} мм',
                                "activation": 1.0
                            })
                            processed_node_ids.add(size_node_id)
                    break

        # === МАППИНГ LOCATIONS ===
        for location_text in locations:
            location_lower = location_text.lower().strip()

            # Точный матч
            node_id = self.LOCATION_MAPPING.get(location_lower)

            if node_id and node_id not in processed_node_ids:
                activated_nodes.append({
                    "node_id": node_id,
                    "node_type": "location",
                    "source_text": location_text,
                    "activation": 1.0
                })
                processed_node_ids.add(node_id)
                continue

            # Подстроковый поиск (сортируем по длине ключа от длинных к коротким)
            sorted_keys = sorted(self.LOCATION_MAPPING.items(), key=lambda x: len(x[0]), reverse=True)
            for key, value in sorted_keys:
                if key in location_lower and value not in processed_node_ids:
                    activated_nodes.append({
                        "node_id": value,
                        "node_type": "location",
                        "source_text": location_text,
                        "activation": 1.0
                    })
                    processed_node_ids.add(value)
                    break

        # === МАППИНГ MODIFIERS ===
        for modifier_text in modifiers:
            modifier_lower = modifier_text.lower().strip()

            # Точный матч
            node_id = self.MODIFIER_MAPPING.get(modifier_lower)

            if node_id and node_id not in processed_node_ids:
                activated_nodes.append({
                    "node_id": node_id,
                    "node_type": "modifier",
                    "source_text": modifier_text,
                    "activation": 1.0
                })
                processed_node_ids.add(node_id)
                continue

            # Подстроковый поиск (сортируем по длине ключа от длинных к коротким)
            sorted_keys = sorted(self.MODIFIER_MAPPING.items(), key=lambda x: len(x[0]), reverse=True)
            for key, value in sorted_keys:
                if key in modifier_lower and value not in processed_node_ids:
                    activated_nodes.append({
                        "node_id": value,
                        "node_type": "modifier",
                        "source_text": modifier_text,
                        "activation": 1.0
                    })
                    processed_node_ids.add(value)
                    break

        return {
            "finding_id": finding_id,
            "source_text": source_text,
            "activated_nodes": activated_nodes,
            "raw_finding": finding
        }


def map_finding_to_activations(finding: Dict[str, Any]) -> Dict[str, Any]:
    """
    Public API для маппинга Finding на активации узлов.

    Аргументы:
        finding: Объект Finding из API response

    Возвращает:
        Активированные узлы с node_id и activation values
    """
    mapper = ActivationMapper()
    return mapper.map_finding_to_activations(finding)
