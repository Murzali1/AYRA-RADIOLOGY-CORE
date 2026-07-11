import React, { useEffect, useRef, useState } from 'react';
import { useThree, useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY, TOTAL_ENTITIES } from '../visual/universalEntityRegistry';
import { UNIVERSAL_EDGE_REGISTRY } from '../visual/universalEdgeRegistry';
import { activateUniversalEntities, validateUniversalRegistry, detectReasoningStage } from '../visual/universalActivationEngine';
import {
  SHELL_GRAVITY_WEIGHTS,
  getEdgeVisibilityForStage,
  STAGE_1_IMAGE_EXPLORATION,
  STAGE_2_PATTERN_CHARACTERIZATION,
  STAGE_3_SYNDROME_RECOGNITION,
  STAGE_4_DIFFERENTIAL_DIAGNOSIS,
} from '../visual/visualizationStages';
import { MeshRegistry } from '../visual/MeshRegistry';
import { runForensicAudit } from '../visual/RegistryForensics';

/**
 * COGNITIVE CORE — Belief State Visualization
 *
 * FINAL PRINCIPLE: The sphere visualizes the reorganization of belief.
 *
 * Not numbers. Not percentages. Not confidence scores.
 *
 * When evidence arrives, the cognitive TOPOLOGY reorganizes.
 * - Nodes don't brighten (that's a number)
 * - Connections don't strengthen (that's a metric)
 *
 * Instead:
 * - The entire local field restructures around new conviction
 * - Dominant hypotheses become gravitational centers
 * - Inactive branches fade into irrelevance
 * - Nearby nodes are drawn toward confident explanations
 * - The sphere shows belief settling into patterns
 *
 * The physician witnesses: "The network is CONVERGING on understanding."
 *
 * Not: "UIP confidence increased from 25% to 90%"
 * But: "The cognitive field reorganized. UIP became the gravitational center. Everything nearby aligned around it. Unused paths darkened."
 *
 * This is not an animation engine.
 * This is a topological belief visualizer.
 */

export default function CognitiveCore() {
  const { scene, camera, gl } = useThree();
  const groupRef = useRef(new THREE.Group());
  const nodesRef = useRef(null);
  const connectionsRef = useRef(null);
  const timeRef = useRef(0);
  const breathingRef = useRef({ phase: 0, minScale: 0.97, maxScale: 1.03 });
  const raycasterRef = useRef(new THREE.Raycaster());
  const mouseRef = useRef(new THREE.Vector2());
  const [showRegistryIndices, setShowRegistryIndices] = useState(false);
  const indexLabelsRef = useRef(null);

  // Track target activation values
  const targetActivationRef = useRef({});

  // Current animated activation values (smoothly interpolated)
  const currentActivationRef = useRef({});

  // Node position state: nodes can drift toward conviction centers
  const nodePositionsRef = useRef({});

  // Track current reasoning stage
  const currentStageRef = useRef(STAGE_1_IMAGE_EXPLORATION);
  const previousStageRef = useRef(STAGE_1_IMAGE_EXPLORATION);

  // Track input entities for stage detection
  const currentInputEntitiesRef = useRef([]);

  const [activationState, setActivationState] = useState({
    nodeActivation: {},
    edgeActivation: {},
    activeEntities: [],
    activatedByShell: {},
  });

  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [proofMode, setProofMode] = useState(false);
  const activatedEntitiesRef = useRef(new Set());
  const activatedNodeScreenPositionsRef = useRef({}); // Maps entityId -> { x, y } screen position
  const [recentlyActivated, setRecentlyActivated] = useState([]);

  const [currentStage, setCurrentStage] = useState(STAGE_1_IMAGE_EXPLORATION);

  // Validate registry on mount
  useEffect(() => {
    // Run basic validation
    const validation = validateUniversalRegistry();
    if (!validation.valid) {
      console.error('[CORE] Registry validation failed!');
    }

    // Run comprehensive forensic audit
    const forensics = runForensicAudit();
    if (!forensics.valid) {
      console.error('[CORE] Registry forensics failed - visualization may be unsafe');
    }
  }, []);

  // Listen for registry index toggle
  useEffect(() => {
    const handleToggleIndices = (e) => {
      setShowRegistryIndices(prev => !prev);
    };

    window.addEventListener('toggleRegistryIndices', handleToggleIndices);
    return () => window.removeEventListener('toggleRegistryIndices', handleToggleIndices);
  }, []);

  // Handle mouse click for node selection (inspector mode)
  useEffect(() => {
    const handleMouseClick = (event) => {
      if (!nodesRef.current) return;

      // Get mouse position
      const rect = gl.domElement.getBoundingClientRect();
      mouseRef.current.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      mouseRef.current.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

      // Raycast to find intersected nodes
      raycasterRef.current.setFromCamera(mouseRef.current, camera);
      const intersects = raycasterRef.current.intersectObject(nodesRef.current);

      if (intersects.length > 0) {
        // Get the first intersection point index
        const intersection = intersects[0];
        // The intersection point index tells us which node was clicked
        // For Points geometry, we need to find the closest point
        const pointIndex = intersection.index;

        if (pointIndex !== undefined && pointIndex < TOTAL_ENTITIES) {
          const entity = UNIVERSAL_ENTITY_REGISTRY.byIndex[pointIndex];
          if (entity) {
            setSelectedNodeId(entity.id);
            console.log(`[CLICK] Selected: ${entity.id}`);
            window.dispatchEvent(
              new CustomEvent('proofModeSelectNode', {
                detail: { entityId: entity.id, nodePositionsRef },
              })
            );
            window.dispatchEvent(
              new CustomEvent('inspectorSelectNode', {
                detail: { entityId: entity.id },
              })
            );
          }
        }
      } else {
        setSelectedNodeId(null);
      }
    };

    gl.domElement.addEventListener('click', handleMouseClick);
    return () => gl.domElement.removeEventListener('click', handleMouseClick);
  }, [gl, camera]);

  // Listen for graph state updates
  useEffect(() => {
    console.log('[CORE-SETUP] Event listener attached for diagnosticsUpdate');
    window.__eventListenerSetup = true;

    let updateCount = 0;
    const handleUpdate = (e) => {
      try {
        window.__handleUpdateFired = true;
        console.log('[CORE-HANDLE-UPDATE] FIRED!');
        updateCount++;
        const entityIds = e.detail.entities || [];
        console.log(`[CORE-EVENT] #${updateCount}: ${entityIds.join(',')} | targetActivation before: ${Object.keys(targetActivationRef.current).length} keys`);
        window.__coreHandleUpdateCalled = (window.__coreHandleUpdateCalled || 0) + 1;
        window.__coreLastEntityIds = entityIds;
      window.__lastCoreUpdate = { updateCount, entityIds, detail: e.detail, timestamp: Date.now() };
      window.__coreUpdateCount = updateCount;

      // Store input entities for stage detection
      currentInputEntitiesRef.current = entityIds;

      if (entityIds.length === 0) {
        console.log('[CORE] ❌ Empty entities - CLEARING all activation');
        setActivationState({
          nodeActivation: {},
          edgeActivation: {},
          activeEntities: [],
          activatedByShell: {},
        });
        targetActivationRef.current = {};
        currentActivationRef.current = {};
        activatedEntitiesRef.current.clear();
        currentStageRef.current = STAGE_1_IMAGE_EXPLORATION;
        setCurrentStage(STAGE_1_IMAGE_EXPLORATION);
        window.__activatedEntityIds = [];
        window.__activationTimestamp = Date.now();
        return;
      }

      console.log('[CORE] ✅ Received entities:', entityIds);

      // Track which entities were directly activated by parser
      activatedEntitiesRef.current.clear();
      for (const entityId of entityIds) {
        activatedEntitiesRef.current.add(entityId);
        console.log('[CORE] Added to activatedEntitiesRef:', entityId);
      }
      console.log('[CORE] activatedEntitiesRef now contains:', Array.from(activatedEntitiesRef.current));

      // Update recently activated for labels display
      setRecentlyActivated(entityIds);

      // Store activated entities in window for EntityLabels to pick up
      window.__activatedEntityIds = entityIds;
      window.__activationTimestamp = Date.now();
      window.__coreHandledUpdate = true;

      // Also provide a getter function
      window.getActivatedEntities = () => entityIds;

      console.log('[CORE] Window activated entities set:', entityIds);

      // Also dispatch event for EntityLabels component with timestamp
      window.dispatchEvent(new CustomEvent('entitiesActivated', {
        detail: {
          entities: entityIds,
          timestamp: Date.now(),
        },
      }));

      // Compute new belief state
      const state = activateUniversalEntities(entityIds);

      const nodeActivationKeys = Object.keys(state.nodeActivation).length;
      console.log(`[CORE-ACTIVATE] nodeActivation: ${nodeActivationKeys} keys, max: ${
        nodeActivationKeys > 0 ? Math.max(...Object.values(state.nodeActivation)).toFixed(3) : 'N/A'
      }`);

      // Detect reasoning stage based on clinical completeness
      const detectedStage = detectReasoningStage(state, entityIds);
      previousStageRef.current = currentStageRef.current;
      currentStageRef.current = detectedStage;
      setCurrentStage(detectedStage);

      setActivationState(state);

      // Set target activation (topology will reorganize toward this)
      targetActivationRef.current = state.nodeActivation;
      console.log(`[CORE-TARGET] targetActivationRef set to ${Object.keys(targetActivationRef.current).length} keys`);

      // DEBUG: export activation for inspection
      window.__lastActivationState = state;
      window.__targetActivation = state.nodeActivation;

      // Broadcast activation state for inspector
      window.dispatchEvent(new CustomEvent('inspectorActivationUpdate', {
        detail: { activationState: state.nodeActivation },
      }));

      console.log('[CORE] Cognitive field reorganizing...');
      } catch (err) {
        console.error('[CORE-HANDLE-UPDATE ERROR]', err);
        window.__handleUpdateError = err.message;
      }
    };

    console.log('[CORE-SETUP] handleUpdate defined?', typeof handleUpdate === 'function');
    console.log('[CORE-SETUP] handleUpdate:', handleUpdate);

    window.addEventListener('diagnosticsUpdate', handleUpdate);
    window.__cognitiveListenerAttached = true;
    window.__handleUpdateFunction = handleUpdate;
    console.log('[CORE-SETUP] diagnosticsUpdate listener attached');

    return () => {
      window.removeEventListener('diagnosticsUpdate', handleUpdate);
      window.__cognitiveListenerAttached = false;
      console.log('[CORE-CLEANUP] diagnosticsUpdate listener removed');
    };
  }, []);

  useEffect(() => {
    camera.position.z = 45;
    camera.lookAt(0, 0, 0);

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
    scene.add(ambientLight);

    const light1 = new THREE.PointLight(0x06d4ff, 1.0, 150);
    light1.position.set(40, 35, 40);
    scene.add(light1);

    const light2 = new THREE.PointLight(0x9d4edd, 0.7, 130);
    light2.position.set(-35, -25, 30);
    scene.add(light2);

    // Create nodes geometry
    const nodePositions = new Float32Array(TOTAL_ENTITIES * 3);
    const nodeColors = new Float32Array(TOTAL_ENTITIES * 3);
    const nodeSizes = new Float32Array(TOTAL_ENTITIES);

    for (let i = 0; i < TOTAL_ENTITIES; i++) {
      const entity = UNIVERSAL_ENTITY_REGISTRY.byIndex[i];
      const [x, y, z] = entity.position;

      nodePositions[i * 3] = x;
      nodePositions[i * 3 + 1] = y;
      nodePositions[i * 3 + 2] = z;

      // Initialize node position tracking
      nodePositionsRef.current[entity.id] = { x, y, z, origX: x, origY: y, origZ: z };

      // All nodes: white color, FIXED size
      nodeColors[i * 3] = 1.0;
      nodeColors[i * 3 + 1] = 1.0;
      nodeColors[i * 3 + 2] = 1.0;
      nodeSizes[i] = 3.0;
    }

    const nodeGeometry = new THREE.BufferGeometry();
    nodeGeometry.setAttribute('position', new THREE.BufferAttribute(nodePositions, 3));
    nodeGeometry.setAttribute('color', new THREE.BufferAttribute(nodeColors, 3));
    nodeGeometry.setAttribute('size', new THREE.BufferAttribute(nodeSizes, 1));

    const nodeMaterial = new THREE.PointsMaterial({
      size: 2.0,
      sizeAttenuation: true,
      vertexColors: true,
      transparent: true,
      opacity: 1.0,
      depthWrite: false,
      fog: false,
      map: createNodeTexture(),
    });

    const nodes3D = new THREE.Points(nodeGeometry, nodeMaterial);
    nodesRef.current = nodes3D;
    groupRef.current.add(nodes3D);

    // Register mesh with inspector
    MeshRegistry.setPoints(nodes3D);

    // Create edges
    const connectionPositions = new Float32Array(UNIVERSAL_EDGE_REGISTRY.length * 6);
    const connectionColors = new Float32Array(UNIVERSAL_EDGE_REGISTRY.length * 6);

    for (let i = 0; i < UNIVERSAL_EDGE_REGISTRY.length; i++) {
      const edge = UNIVERSAL_EDGE_REGISTRY[i];
      const sourceEntity = UNIVERSAL_ENTITY_REGISTRY.byId[edge.source];
      const targetEntity = UNIVERSAL_ENTITY_REGISTRY.byId[edge.target];

      if (!sourceEntity || !targetEntity) continue;

      const [sx, sy, sz] = sourceEntity.position;
      const [tx, ty, tz] = targetEntity.position;

      connectionPositions[i * 6] = sx;
      connectionPositions[i * 6 + 1] = sy;
      connectionPositions[i * 6 + 2] = sz;
      connectionPositions[i * 6 + 3] = tx;
      connectionPositions[i * 6 + 4] = ty;
      connectionPositions[i * 6 + 5] = tz;

      // All connections: white
      connectionColors[i * 6] = 1.0;
      connectionColors[i * 6 + 1] = 1.0;
      connectionColors[i * 6 + 2] = 1.0;
      connectionColors[i * 6 + 3] = 1.0;
      connectionColors[i * 6 + 4] = 1.0;
      connectionColors[i * 6 + 5] = 1.0;
    }

    const connectionGeometry = new THREE.BufferGeometry();
    connectionGeometry.setAttribute('position', new THREE.BufferAttribute(connectionPositions, 3));
    connectionGeometry.setAttribute('color', new THREE.BufferAttribute(connectionColors, 3));

    const connectionMaterial = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.4,
      depthWrite: false,
      fog: false,
      linewidth: 2, // Попытка увеличить толщину (может не работать везде)
    });

    const connections3D = new THREE.LineSegments(connectionGeometry, connectionMaterial);
    connectionsRef.current = connections3D;
    groupRef.current.add(connections3D);

    // Register mesh with inspector
    MeshRegistry.setConnections(connections3D);

    scene.add(groupRef.current);

    return () => {
      scene.remove(groupRef.current);
    };
  }, [scene, camera]);

  // Main animation loop - STAGED BELIEF STATE REORGANIZATION
  useFrame((state, delta) => {
    timeRef.current += delta;

    // Broadcast camera and node positions for EntityLabels
    window.dispatchEvent(new CustomEvent('cognitiveStateUpdate', {
      detail: {
        camera: state.camera,
        renderer: gl,
        nodePositions: nodePositionsRef.current,
        activatedNodePositions: activatedNodeScreenPositionsRef.current,
      },
    }));

    const stage = currentStageRef.current;
    const gravityWeights = SHELL_GRAVITY_WEIGHTS[stage] || SHELL_GRAVITY_WEIGHTS[STAGE_1_IMAGE_EXPLORATION];

    // STEP 1: Smooth interpolation of activation toward target
    const interpolationSpeed = 4.0; // How quickly belief updates
    const targetActivation = targetActivationRef.current;
    const currentActivation = currentActivationRef.current;

    let activationCount = 0;
    let maxActivation = 0;
    for (const entityId in targetActivation) {
      const target = targetActivation[entityId];
      const current = currentActivation[entityId] || 0;
      currentActivation[entityId] = current + (target - current) * Math.min(delta * interpolationSpeed, 1.0);
      activationCount++;
      maxActivation = Math.max(maxActivation, currentActivation[entityId]);
    }

    if (activationCount > 0 && timeRef.current % 1.0 < 0.016) {
      console.log(`[FRAME] Target nodes: ${activationCount}, Max activation: ${maxActivation.toFixed(3)}`);
    }

    // STEP 2: STAGE-AWARE GRAVITY
    // Nodes drift toward or away from center based on:
    // 1. Their shell
    // 2. Current reasoning stage
    // 3. Their activation level
    const nodePositions = nodePositionsRef.current;

    for (const entityId in nodePositions) {
      const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
      if (!entity) continue;

      const pos = nodePositions[entityId];
      const activation = currentActivation[entityId] || 0;
      const shellWeight = gravityWeights[entity.shell] || 0;

      // Stage-aware gravity: shells with high weight drift toward center (0,0,0)
      const gravityStrength = shellWeight * 0.015;
      pos.x += (0 - pos.x) * gravityStrength;
      pos.y += (0 - pos.y) * gravityStrength;
      pos.z += (0 - pos.z) * gravityStrength;

      // High-conviction nodes stay tight to their origin
      if (activation > 0.3) {
        pos.x += (pos.origX - pos.x) * 0.02;
        pos.y += (pos.origY - pos.y) * 0.02;
        pos.z += (pos.origZ - pos.z) * 0.02;
      } else if (activation < 0.1) {
        // Low conviction = subtle drift (jitter fades into darkness)
        pos.x += (Math.random() - 0.5) * 0.005;
        pos.y += (Math.random() - 0.5) * 0.005;
        pos.z += (Math.random() - 0.5) * 0.005;
      }
    }

    // STEP 3: Update node colors and visibility based on conviction
    if (nodesRef.current && nodesRef.current.geometry) {
      const colorAttr = nodesRef.current.geometry.getAttribute('color');
      const sizeAttr = nodesRef.current.geometry.getAttribute('size');
      const posAttr = nodesRef.current.geometry.getAttribute('position');

      // Find all neighbors of selected node
      const selectedNeighbors = new Set();
      if (selectedNodeId) {
        for (const edge of UNIVERSAL_EDGE_REGISTRY) {
          if (edge.source === selectedNodeId) selectedNeighbors.add(edge.target);
          if (edge.target === selectedNodeId) selectedNeighbors.add(edge.source);
        }
      }

      // Log activated entities once every 10 frames
      if (Math.floor(timeRef.current * 60) % 10 === 0) {
        console.log('[CORE-FRAME] activatedEntitiesRef size:', activatedEntitiesRef.current.size, 'entities:', Array.from(activatedEntitiesRef.current));
      }

      for (let i = 0; i < TOTAL_ENTITIES; i++) {
        const entity = UNIVERSAL_ENTITY_REGISTRY.byIndex[i];
        const conviction = currentActivation[entity.id] || 0;
        const pos = nodePositions[entity.id];
        const isActivated = activatedEntitiesRef.current.has(entity.id);

        // Update position in buffer
        posAttr.setXYZ(i, pos.x, pos.y, pos.z);

        // Determine node color
        let r, g, b;

        // ACTIVATED NODES: BRIGHT RED and 2x larger
        if (isActivated) {
          r = 1.0; g = 0.1; b = 0.1; // BRIGHT RED (slightly lighter for visibility)
          // Save position of activated red node for EntityLabels
          activatedNodeScreenPositionsRef.current[entity.id] = { ...pos };
        }
        // PROOF MODE: All nodes visible with smart coloring
        else if (proofMode && selectedNodeId) {
          // Selected node = bright cyan
          if (entity.id === selectedNodeId) {
            r = 0.0; g = 1.0; b = 1.0;
          }
          // Neighbor nodes = bright green
          else if (selectedNeighbors.has(entity.id)) {
            r = 0.0; g = 1.0; b = 0.5;
          }
          // Unrelated nodes = dim gray
          else {
            const dimFactor = 0.2;
            r = dimFactor; g = dimFactor; b = dimFactor;
          }
        }
        // Normal mode: conviction-based brightness
        else {
          const baseR = 1.0, baseG = 1.0, baseB = 1.0;
          if (conviction > 0.05) {
            r = baseR; g = baseG; b = baseB;
          } else {
            const dimFactor = Math.max(0.1, conviction);
            r = baseR * dimFactor; g = baseG * dimFactor; b = baseB * dimFactor;
          }
        }

        colorAttr.setXYZ(i, r, g, b);

        // ACTIVATED NODES: 2x larger
        if (isActivated) {
          sizeAttr.setX(i, 3.0 * 2.0); // 2x increase from base 3.0
        } else {
          sizeAttr.setX(i, 3.0); // Normal size
        }
      }
      posAttr.needsUpdate = true;
      colorAttr.needsUpdate = true;
      sizeAttr.needsUpdate = true;
    }

    // STEP 4: STAGE-AWARE EDGE VISIBILITY AND POSITION SYNC
    // Which edges are visible depends on the reasoning stage
    if (connectionsRef.current && connectionsRef.current.geometry) {
      const colorAttr = connectionsRef.current.geometry.getAttribute('color');
      const posAttr = connectionsRef.current.geometry.getAttribute('position');

      for (let i = 0; i < UNIVERSAL_EDGE_REGISTRY.length; i++) {
        const edge = UNIVERSAL_EDGE_REGISTRY[i];
        const sourceEntity = UNIVERSAL_ENTITY_REGISTRY.byId[edge.source];
        const targetEntity = UNIVERSAL_ENTITY_REGISTRY.byId[edge.target];

        if (!sourceEntity || !targetEntity) continue;

        const sourcePos = nodePositionsRef.current[edge.source];
        const targetPos = nodePositionsRef.current[edge.target];

        if (!sourcePos || !targetPos) continue;

        // CRITICAL: Update edge positions to match current node positions
        posAttr.setXYZ(i * 2, sourcePos.x, sourcePos.y, sourcePos.z);
        posAttr.setXYZ(i * 2 + 1, targetPos.x, targetPos.y, targetPos.z);

        const sourceConviction = currentActivation[edge.source] || 0;
        const targetConviction = currentActivation[edge.target] || 0;

        // Edge strength = flow between two believed nodes
        const edgeStrength = Math.min(sourceConviction, targetConviction) * edge.weight;

        // Stage-aware visibility multiplier
        const stageVisibility = getEdgeVisibilityForStage(
          sourceEntity.shell,
          targetEntity.shell,
          stage
        );

        // Final edge brightness = belief flow × stage visibility (white only)
        const brightness = edgeStrength * stageVisibility;
        const dimmedBrightness = Math.max(0.1, brightness);

        // Check if edge connects to activated or selected node
        let r = dimmedBrightness;
        let g = dimmedBrightness;
        let b = dimmedBrightness;

        const sourceActivated = activatedEntitiesRef.current.has(edge.source);
        const targetActivated = activatedEntitiesRef.current.has(edge.target);

        // ACTIVATED EDGES: RED and bright (visual indicator of user input)
        if (sourceActivated || targetActivated) {
          r = 1.0;
          g = 0.0;
          b = 0.0;
        }
        // SELECTED EDGES: also RED
        else if (selectedNodeId && (edge.source === selectedNodeId || edge.target === selectedNodeId)) {
          r = 1.0;
          g = 0.0;
          b = 0.0;
        }

        colorAttr.setXYZ(i * 2, r, g, b);
        colorAttr.setXYZ(i * 2 + 1, r, g, b);
      }
      posAttr.needsUpdate = true;
      colorAttr.needsUpdate = true;
    }

    // STEP 5: Sphere breathing, rotation, and node pulsation

    // 1. SLOW ROTATION: Create continuous gentle spin
    groupRef.current.rotation.y += 0.002; // 0.0015–0.0025 range
    groupRef.current.rotation.x += 0.0004; // 0.0003–0.0006 range

    // 2. SOFT BREATHING: Entire structure expands/contracts smoothly (2.5% amplitude)
    const breathingTime = timeRef.current * 0.6; // Breathing frequency
    const breathingScale = 1.0 + Math.sin(breathingTime) * 0.025; // 1 ± 2.5%
    groupRef.current.scale.setScalar(breathingScale);

    // 3. GENTLE NODE PULSATION: Active nodes pulse in brightness (not position)
    // This is handled in the node color update above (Step 3), but enhance active nodes
    if (nodesRef.current && nodesRef.current.geometry) {
      const colorAttr = nodesRef.current.geometry.getAttribute('color');
      const sizeAttr = nodesRef.current.geometry.getAttribute('size');

      let needsColorUpdate = false;
      for (let i = 0; i < colorAttr.count; i++) {
        const entityId = Object.keys(nodePositionsRef.current)[i];
        if (!entityId) continue;

        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        if (!entity) continue;

        const isActivated = activatedEntitiesRef.current.has(entityId);

        // For activated nodes: add soft pulsation to size (no coordinate change)
        if (isActivated) {
          const pulseTime = timeRef.current * 1.5; // Pulsation frequency
          const pulseFactor = 1.0 + Math.sin(pulseTime) * 0.15; // 1 ± 15% size variation
          sizeAttr.setX(i, 3.0 * 2.0 * pulseFactor); // Base 3.0, 2x for active, then pulse
          needsColorUpdate = true;
        }
      }

      if (needsColorUpdate) {
        sizeAttr.needsUpdate = true;
      }
    }

    // STEP 6: Broadcast full state for node labels overlay
    // This must happen every frame so labels follow nodes as they rotate/drift
    // activeRedNodes: nodes that are BOTH activated AND have activation >= 0.75 (strict rule)
    const activeRedNodes = Array.from(activatedEntitiesRef.current).filter(
      (entityId) => (currentActivationRef.current[entityId] || 0) >= 0.75
    );

    // DEBUG: Log activeRedNodes generation every 60 frames
    if (timeRef.current % 3.0 < 0.016) {
      console.log('[BROADCAST-RED] activeRedNodes:', {
        count: activeRedNodes.length,
        activated: activatedEntitiesRef.current.size,
        redNodeIds: activeRedNodes.slice(0, 3),
        sample: activeRedNodes.length > 0 ? activeRedNodes[0] + '=' + (currentActivationRef.current[activeRedNodes[0]] || 0).toFixed(3) : 'NONE',
      });
    }

    const activationKeys = Object.keys(currentActivationRef.current).length;
    const targetKeys = Object.keys(targetActivationRef.current).length;

    // CRITICAL: Log activation state for debugging
    if (timeRef.current % 2.0 < 0.016 || (activationKeys === 0 && targetKeys > 0)) {
      console.log('[BROADCAST]', {
        time: timeRef.current.toFixed(2),
        target: targetKeys,
        current: activationKeys,
        maxCurrent: activationKeys > 0 ? Math.max(...Object.values(currentActivationRef.current)).toFixed(3) : 'NONE',
        maxTarget: targetKeys > 0 ? Math.max(...Object.values(targetActivationRef.current)).toFixed(3) : 'NONE',
      });
    }

    window.dispatchEvent(new CustomEvent('cognitiveStateUpdate', {
      detail: {
        camera,
        renderer: gl,
        nodePositions: nodePositionsRef.current,
        activatedNodePositions: activatedNodeScreenPositionsRef.current,
        currentActivation: Object.freeze({...currentActivationRef.current}),
        groupMatrix: groupRef.current.matrixWorld,
        activeRedNodes,
      },
    }));
  });

  // Export cascade debug state
  window.__coreDebugState = {
    updateCount: window.__coreUpdateCount || 0,
    targetKeys: Object.keys(targetActivationRef.current).length,
    currentKeys: Object.keys(currentActivationRef.current).length,
    lastActivationState: window.__lastActivationState || {},
  };

  // Debug: Show cascade and question candidates
  if (window.__lastActivationState) {
    const state = window.__lastActivationState;
    const cascaded = state.activeEntities || [];

    // Extract question nodes from cascaded entities
    const questionNodes = cascaded.filter(id => {
      const entity = UNIVERSAL_ENTITY_REGISTRY.byId[id];
      return entity && entity.type === 'question';
    });

    const questionActivations = {};
    for (const qId of questionNodes) {
      questionActivations[qId] = (state.nodeActivation[qId] || 0).toFixed(3);
    }

    window.__cascadeDebug = {
      inputEntities: state.activeEntities.filter(id => {
        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[id];
        return entity && (entity.type === 'finding' || entity.type === 'location');
      }),
      cascadedTotal: cascaded.length,
      questionCandidates: questionNodes.length,
      questionActivations,
      cascadeSteps: state.cascadeHistory.length,
    };
  }

  return null;
}

function createNodeTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 64;
  canvas.height = 64;

  const ctx = canvas.getContext('2d');
  ctx.fillStyle = 'rgba(0, 0, 0, 0)';
  ctx.fillRect(0, 0, 64, 64);

  // Draw sharp white circle
  ctx.fillStyle = 'rgba(255, 255, 255, 1)';
  ctx.beginPath();
  ctx.arc(32, 32, 28, 0, Math.PI * 2);
  ctx.fill();

  return new THREE.CanvasTexture(canvas);
}
