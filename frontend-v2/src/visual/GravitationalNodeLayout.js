/**
 * GRAVITATIONAL NODE LAYOUT
 *
 * Организует узлы на сфере как гравитационную систему:
 * - Красная звезда в центре (диагноз)
 * - Жёлтое кольцо (синдромы вращаются)
 * - Зелёное облако (находки, вращаются вместе)
 * - Синие узлы (локализация, на периметре)
 * - Вопросы (плавают вверху)
 */

/**
 * Вычислить фиксированную базовую позицию узла
 */
export function calculateBaseNodePosition(entity, index, totalByType) {
  const type = entity.shell || entity.type || 'finding';

  switch (type) {
    case 'diagnosis':
      return getDiagnosisPosition(index);

    case 'syndrome':
      return getSyndromePosition(index, totalByType);

    case 'finding':
      return getFindingPosition(index, totalByType);

    case 'location':
      return getLocationPosition(index, totalByType);

    case 'question':
      return getQuestionPosition(index, totalByType);

    default:
      return getFindingPosition(index, totalByType);
  }
}

/**
 * СЛОЙ 0: ДИАГНОЗ (красная звезда в центре)
 * X=0, Y=0, Z=0
 */
function getDiagnosisPosition(index) {
  return {
    x: 0,
    y: 0,
    z: 0,
    origX: 0,
    origY: 0,
    origZ: 0,
    isCenter: true,
  };
}

/**
 * СЛОЙ 1: СИНДРОМЫ (жёлтые узлы)
 * Концентрированы в центральном ядре (40% узлов)
 */
function getSyndromePosition(index, total) {
  const goldenRatio = (1 + Math.sqrt(5)) / 2;
  const theta = Math.PI * 2 * (index / goldenRatio) + (Math.random() - 0.5) * 0.5;
  const phi = Math.acos(1 - 2 * (index / Math.max(total, 1))) + (Math.random() - 0.5) * 0.4;

  // 40% узлов в центре (радиус 0-10)
  // Делаем распределение концентрированным в центре
  const normalizedIndex = index / Math.max(total, 1);
  const radiusBase = Math.pow(normalizedIndex, 0.6) * 10; // Вогнутое распределение
  const radius = radiusBase + (Math.random() - 0.5) * 2; // +шум

  const x = radius * Math.sin(phi) * Math.cos(theta);
  const y = radius * Math.sin(phi) * Math.sin(theta);
  const z = radius * Math.cos(phi);

  return {
    x, y, z,
    origX: x,
    origY: y,
    origZ: z,
    rotates: true,
    rotationRadius: radius,
  };
}

/**
 * СЛОЙ 2: НАХОДКИ (зелёные узлы)
 * Средний слой (35% узлов)
 * Переход между ядром и поверхностью
 */
function getFindingPosition(index, total) {
  const goldenRatio = (1 + Math.sqrt(5)) / 2;
  const theta = Math.PI * 2 * (index / goldenRatio) + (Math.random() - 0.5) * 0.6;
  const phi = Math.acos(1 - 2 * (index / Math.max(total, 1))) + (Math.random() - 0.5) * 0.45;

  // 35% узлов в среднем слое (радиус 10-22)
  const normalizedIndex = index / Math.max(total, 1);
  const radiusBase = 10 + Math.pow(normalizedIndex, 0.7) * 12; // Распределение от центра к периферии
  const radius = radiusBase + (Math.random() - 0.5) * 3; // +шум

  const x = radius * Math.sin(phi) * Math.cos(theta);
  const y = radius * Math.sin(phi) * Math.sin(theta);
  const z = radius * Math.cos(phi);

  return {
    x, y, z,
    origX: x,
    origY: y,
    origZ: z,
    rotates: true,
    rotationRadius: radius,
  };
}

/**
 * СЛОЙ 3: ЛОКАЛИЗАЦИЯ (синие узлы)
 * Периферия, поверхность сферы (25% узлов)
 */
function getLocationPosition(index, total) {
  const goldenRatio = (1 + Math.sqrt(5)) / 2;
  const theta = Math.PI * 2 * (index / goldenRatio) + (Math.random() - 0.5) * 0.7;
  const phi = Math.acos(1 - 2 * (index / Math.max(total, 1))) + (Math.random() - 0.5) * 0.5;

  // 25% узлов на периферии (радиус 22-35)
  const normalizedIndex = index / Math.max(total, 1);
  const radiusBase = 22 + Math.pow(normalizedIndex, 0.8) * 13; // Концентрация к периферии
  const radius = radiusBase + (Math.random() - 0.5) * 3; // +шум

  const x = radius * Math.sin(phi) * Math.cos(theta);
  const y = radius * Math.sin(phi) * Math.sin(theta);
  const z = radius * Math.cos(phi);

  return {
    x, y, z,
    origX: x,
    origY: y,
    origZ: z,
    rotates: false, // Не вращается
  };
}

/**
 * СЛОЙ 4: ВОПРОСЫ (голубые узлы)
 * Плавающие элементы в верхней части
 * Рассеяны нерегулярно
 */
function getQuestionPosition(index, total) {
  const goldenRatio = (1 + Math.sqrt(5)) / 2;
  const theta = Math.PI * 2 * (index / goldenRatio) + (Math.random() - 0.5) * 1.2;

  // Верхняя половина с кластеризацией
  const normalizedIndex = index / Math.max(total, 1);
  // Создаём кластеры - некоторые узлы группируются вверху
  const clusterBias = Math.sin(normalizedIndex * Math.PI * 3) * 0.3 + 0.5; // Кластеры
  const phiNorm = normalizedIndex * 0.4 + clusterBias * 0.2;
  const phi = Math.acos(1 - 2 * Math.min(phiNorm, 0.5)) * 0.5 + (Math.random() - 0.5) * 0.4;

  // Радиус с органичным разбросом
  const radiusBase = 30 + normalizedIndex * 20;
  const radius = radiusBase + (Math.random() - 0.5) * 5;

  const x = radius * Math.sin(phi) * Math.cos(theta);
  const y = radius * Math.sin(phi) * Math.sin(theta);
  const z = radius * Math.cos(phi);

  return {
    x, y, z,
    origX: x,
    origY: y,
    origZ: z,
    floats: true,
    floatAmplitude: 3,
  };
}

/**
 * Обновить позицию узла с учётом времени (вращение всей сферы)
 * @param basePos - базовая позиция
 * @param time - время в секундах
 * @returns обновлённая позиция
 */
export function updateNodePositionByTime(basePos, time) {
  // Период вращения: 30 секунд (1 оборот всей сферы)
  const rotationPeriod = 30;
  const rotationAngle = (time / rotationPeriod) * Math.PI * 2;

  // ВСЕ узлы вращаются одинаково - сфера крутится как единое целое
  // Вращение вокруг горизонтальной оси Y (слева-направо)
  const cos = Math.cos(rotationAngle);
  const sin = Math.sin(rotationAngle);

  // Применяем горизонтальное вращение (вокруг оси Y)
  let x = basePos.origX * cos + basePos.origZ * sin;
  let y = basePos.origY;
  let z = -basePos.origX * sin + basePos.origZ * cos;

  // Наклоняем ось на 30 градусов от вертикали
  // Вращение вокруг оси X на 30 градусов
  const tiltAngle = 30 * (Math.PI / 180);
  const cosTilt = Math.cos(tiltAngle);
  const sinTilt = Math.sin(tiltAngle);

  return {
    x: x,
    y: y * cosTilt - z * sinTilt,
    z: y * sinTilt + z * cosTilt,
  };
}

/**
 * Вычислить размер узла в зависимости от активации
 * @param entityId - ID сущности
 * @param activation - уровень активации (0-1)
 * @param isFocal - является ли это главным диагнозом
 * @returns размер узла
 */
export function computeNodeSize(entityId, activation, isFocal, entity) {
  const baseSize = 3.0;

  // Красная звезда (диагноз) растет при активации
  if (entity && (entity.shell === 'diagnosis' || entity.type === 'diagnosis')) {
    if (isFocal && activation > 0.5) {
      return baseSize + (activation * 3); // Растёт от 3 до 6
    }
    return baseSize;
  }

  // Остальные узлы: нормальный размер
  return baseSize;
}

/**
 * Визуальное описание структуры
 */
export const GRAVITATIONAL_STRUCTURE = {
  description: 'Гравитационная система: красная звезда в центре, всё вращается вокруг неё',
  layers: [
    {
      level: 0,
      name: 'Диагноз',
      types: ['diagnosis'],
      color: 'red',
      position: 'Центр (0,0,0)',
      behavior: 'Статичен в центре, растет при активации',
    },
    {
      level: 1,
      name: 'Синдромы',
      types: ['syndrome'],
      color: 'yellow',
      position: 'Кольцо, радиус 14',
      behavior: 'Вращаются вокруг диагноза (1 оборот в 30 сек)',
    },
    {
      level: 2,
      name: 'Находки',
      types: ['finding'],
      color: 'green',
      position: 'Облако, радиус 22-28',
      behavior: 'Вращаются вместе с синдромами',
    },
    {
      level: 3,
      name: 'Локализация',
      types: ['location'],
      color: 'blue',
      position: 'Периметр, радиус 32',
      behavior: 'Статичны (не вращаются)',
    },
    {
      level: 4,
      name: 'Вопросы',
      types: ['question'],
      color: 'cyan',
      position: 'Вверху, Z: -38 до -44',
      behavior: 'Плавают вверху',
    },
  ],
};
