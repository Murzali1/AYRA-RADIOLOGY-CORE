// AYRA Living Cognitive Sphere — Dense Neural Core
// Implements a unified, breathing cognitive organism
// NOT scattered particles, NOT flying nodes, but a LIVING BRAIN-LIKE STRUCTURE

const THREE = window.THREE;
if (!THREE) {
  console.error('THREE.js not loaded. Waiting for CDN...');
}

class LivingCognitiveSphere {
  constructor(container, onNodeCrystallized = null) {
    this.container = container;
    this.scene = null;
    this.camera = null;
    this.renderer = null;

    // Core structure
    this.nodes = new Map(); // id -> { position, velocity, activation, mesh, neighbors }
    this.connections = []; // Array of { sourceId, targetId, mesh, activation }
    this.nodesMesh = null; // InstancedMesh or BufferGeometry for all nodes at once
    this.connectionsMesh = null; // LineSegments for all connections

    // Physics simulation
    this.physicsEnabled = true;
    this.sphereRadius = 15; // Core sphere containment radius
    this.nodeDensity = 6000; // Total nodes in the core - balance between density and performance

    // Animation state
    this.time = 0;
    this.breathing = { phase: 0, speed: 0.0015, minScale: 0.97, maxScale: 1.03 };
    this.activationMap = new Map(); // nodeId -> { intensity, duration, startTime }

    // Thinking sequence
    this.crystallizing = null;
    this.onNodeCrystallized = onNodeCrystallized;

    // Groups
    this.coreGroup = new THREE.Group();
    this.activationGroup = new THREE.Group();
    this.waveGroup = new THREE.Group();

    this.init();
    this.animate();
  }

  init() {
    console.log('Initializing AYRA cognitive core...');

    // Scene
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0a0e27);
    this.scene.fog = new THREE.Fog(0x0a0e27, 120, 300); // Softer fog to keep core visible

    // Camera
    const width = this.container.clientWidth || 800;
    const height = this.container.clientHeight || 600;
    console.log('Container size:', width, height);

    if (width === 0 || height === 0) {
      throw new Error(`Container has invalid size: ${width}x${height}`);
    }

    this.camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000);
    this.camera.position.z = 50;

    // Renderer
    try {
      this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
      this.renderer.setSize(width, height);
      this.renderer.setPixelRatio(window.devicePixelRatio);
      this.renderer.shadowMap.enabled = true;
      this.container.appendChild(this.renderer.domElement);
      console.log('Renderer created and attached');
    } catch (e) {
      console.error('Renderer init error:', e);
      throw new Error('WebGL renderer failed: ' + e.message);
    }

    // Lighting
    this.setupLighting();

    // Create the dense neural core
    this.createDenseCore();

    // Add groups to scene
    this.scene.add(this.coreGroup);
    this.scene.add(this.activationGroup);
    this.scene.add(this.waveGroup);

    // Handle resize
    window.addEventListener('resize', () => this.onWindowResize());
  }

  setupLighting() {
    // Brighter ambient
    const ambient = new THREE.AmbientLight(0xffffff, 0.5);
    this.scene.add(ambient);

    // Strong cyan rim light
    const light1 = new THREE.PointLight(0x06d4ff, 1.0, 150);
    light1.position.set(40, 35, 40);
    this.scene.add(light1);

    // Purple rim light
    const light2 = new THREE.PointLight(0x9d4edd, 0.7, 130);
    light2.position.set(-35, -25, 30);
    this.scene.add(light2);

    // White directional for overall shape
    const directional = new THREE.DirectionalLight(0xffffff, 0.4);
    directional.position.set(20, 30, 40);
    this.scene.add(directional);
  }

  createDenseCore() {
    console.log('Creating dense neural core with', this.nodeDensity, 'nodes...');

    // Generate volumetric sphere distribution
    const nodePositions = this.generateSphericalDistribution(this.nodeDensity, this.sphereRadius);

    // Create geometry for nodes
    const nodeGeometry = new THREE.BufferGeometry();
    const positions = new Float32Array(nodePositions.flat());
    const colors = new Float32Array(nodePositions.length * 3);
    const sizes = new Float32Array(nodePositions.length);

    // Color and size based on distance from center
    for (let i = 0; i < nodePositions.length; i++) {
      const pos = nodePositions[i];
      const dist = Math.sqrt(pos[0] * pos[0] + pos[1] * pos[1] + pos[2] * pos[2]);
      const distRatio = dist / this.sphereRadius;

      // Store node
      const nodeId = `node_${i}`;
      this.nodes.set(nodeId, {
        id: nodeId,
        position: new THREE.Vector3(...pos),
        basePosition: new THREE.Vector3(...pos),
        velocity: new THREE.Vector3(0, 0, 0),
        activation: 0,
        neighbors: [],
        mesh: null,
      });

      // Strong gradient: bright cyan center → vibrant purple edges
      const t = distRatio;
      // Center: bright cyan (0.06, 0.71, 0.83) → (0, 1, 1)
      // Edge: vibrant purple (0.5, 0.2, 0.98) → (0.7, 0.1, 1)
      const r = THREE.MathUtils.lerp(0.0, 0.7, t);
      const g = THREE.MathUtils.lerp(1.0, 0.1, t);
      const b = THREE.MathUtils.lerp(1.0, 1.0, t);
      colors[i * 3] = r;
      colors[i * 3 + 1] = g;
      colors[i * 3 + 2] = b;

      // Brighter nodes: larger point sizes
      sizes[i] = 1.2 + distRatio * 0.6;
    }

    nodeGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    nodeGeometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    nodeGeometry.setAttribute('size', new THREE.BufferAttribute(sizes, 1));

    // Enhanced material for nodes - brighter, more visible
    const nodeMaterial = new THREE.PointsMaterial({
      size: 0.8,
      sizeAttenuation: true,
      vertexColors: true,
      transparent: true,
      opacity: 0.95,
      map: this.createNodeTexture(),
      depthWrite: false,
      fog: false, // Disable fog for nodes to keep them bright
    });

    this.nodesMesh = new THREE.Points(nodeGeometry, nodeMaterial);
    this.coreGroup.add(this.nodesMesh);

    // Create neighbor-based connections
    this.createNeighborConnections();

    // Update connection geometry
    this.updateConnectionGeometry();
  }

  generateSphericalDistribution(count, radius) {
    const positions = [];

    // Use Fibonacci sphere for even distribution
    for (let i = 0; i < count; i++) {
      const goldenAngle = Math.PI * (3 - Math.sqrt(5)); // ~2.39996 radians
      const y = 1 - (i / (count - 1)) * 2; // -1 to 1
      const radiusAtY = Math.sqrt(1 - y * y);

      const theta = goldenAngle * i;
      const x = Math.cos(theta) * radiusAtY;
      const z = Math.sin(theta) * radiusAtY;

      // Add slight random jitter for organic feel
      const jitter = 0.3;
      const jitterX = (Math.random() - 0.5) * jitter;
      const jitterY = (Math.random() - 0.5) * jitter;
      const jitterZ = (Math.random() - 0.5) * jitter;

      positions.push([
        (x + jitterX) * radius,
        (y + jitterY) * radius,
        (z + jitterZ) * radius,
      ]);
    }

    return positions;
  }

  createNeighborConnections() {
    console.log('Creating neighbor-based connections...');

    const nodeArray = Array.from(this.nodes.values());
    const connectionSet = new Set(); // To avoid duplicates

    // For each node, find K nearest neighbors
    const K = 7; // Each node connects to 7 nearest neighbors

    for (let i = 0; i < nodeArray.length; i++) {
      const node = nodeArray[i];
      const pos = node.position;

      // Find K nearest neighbors
      const distances = nodeArray
        .map((other, idx) => ({
          node: other,
          idx: idx,
          dist: pos.distanceTo(other.position),
        }))
        .filter((d) => d.idx !== i)
        .sort((a, b) => a.dist - b.dist)
        .slice(0, K);

      for (const { node: neighbor } of distances) {
        const key = [node.id, neighbor.id].sort().join('-');
        if (!connectionSet.has(key)) {
          connectionSet.add(key);
          node.neighbors.push(neighbor.id);
          this.connections.push({
            sourceId: node.id,
            targetId: neighbor.id,
            activation: 0,
            baseActivation: 0.15, // Slightly higher base glow
          });
        }
      }
    }

    console.log('Created', this.connections.length, 'connections');
  }

  createNodeTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 64;
    canvas.height = 64;

    const ctx = canvas.getContext('2d');
    const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    gradient.addColorStop(0, 'rgba(255, 255, 255, 1)');
    gradient.addColorStop(0.6, 'rgba(255, 255, 255, 0.4)');
    gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');

    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 64, 64);

    return new THREE.CanvasTexture(canvas);
  }

  updateConnectionGeometry() {
    // Clear old connections
    if (this.connectionsMesh) {
      this.coreGroup.remove(this.connectionsMesh);
    }

    const positions = [];
    const colors = [];

    for (const conn of this.connections) {
      const source = this.nodes.get(conn.sourceId);
      const target = this.nodes.get(conn.targetId);

      if (!source || !target) continue;

      positions.push(source.position.x, source.position.y, source.position.z);
      positions.push(target.position.x, target.position.y, target.position.z);

      // Color based on activation - bright cyan by default
      const activation = conn.activation || 0.1;
      const strength = THREE.MathUtils.lerp(0.4, 1, activation);

      // Bright cyan for connections (0.06, 0.184, 0.824) with high strength
      colors.push(0.06 * strength, 0.7 * strength, 1.0 * strength);
      colors.push(0.06 * strength, 0.7 * strength, 1.0 * strength);
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(positions), 3));
    geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(colors), 3));

    const material = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.65, // Much higher opacity for visibility
      depthWrite: false,
      linewidth: 2,
      fog: false, // Disable fog for connections
    });

    this.connectionsMesh = new THREE.LineSegments(geometry, material);
    this.coreGroup.add(this.connectionsMesh);
  }

  updatePhysics() {
    if (!this.physicsEnabled) return;

    const dt = 0.016; // ~60fps
    const damping = 0.95;

    for (const node of this.nodes.values()) {
      // Spring force back to base position
      const spring = node.position.clone().sub(node.basePosition);
      const springForce = spring.multiplyScalar(-0.05); // Soft restoring force

      // Add velocity
      node.velocity.add(springForce);
      node.velocity.multiplyScalar(damping);

      // Apply velocity
      node.position.add(node.velocity.clone().multiplyScalar(dt));

      // Soft spherical constraint
      const dist = node.position.length();
      if (dist > this.sphereRadius) {
        node.position.normalize().multiplyScalar(this.sphereRadius * 0.98);
      }

      // Add subtle procedural noise for micro-vibration
      const noiseScale = 0.02;
      node.position.x += (Math.random() - 0.5) * noiseScale;
      node.position.y += (Math.random() - 0.5) * noiseScale;
      node.position.z += (Math.random() - 0.5) * noiseScale;
    }

    this.updateConnectionGeometry();
  }

  updateBreathing() {
    this.breathing.phase += this.breathing.speed;
    const scale = THREE.MathUtils.lerp(
      this.breathing.minScale,
      this.breathing.maxScale,
      Math.sin(this.breathing.phase) * 0.5 + 0.5
    );

    this.coreGroup.scale.setScalar(scale);
  }

  updateActivation() {
    // Update node activations
    for (const [nodeId, activation] of this.activationMap) {
      const now = this.time;
      const elapsed = now - activation.startTime;
      const duration = activation.duration;

      if (elapsed > duration) {
        this.activationMap.delete(nodeId);
        continue;
      }

      // Decay activation over time
      activation.intensity = activation.targetIntensity * (1 - elapsed / duration);

      // Propagate to neighbors
      const node = this.nodes.get(nodeId);
      if (node) {
        for (const neighborId of node.neighbors) {
          if (!this.activationMap.has(neighborId)) {
            this.activationMap.set(neighborId, {
              targetIntensity: activation.intensity * 0.6,
              intensity: activation.intensity * 0.6,
              duration: duration * 0.8,
              startTime: now,
            });
          }
        }
      }
    }

    // Update node colors based on activation
    const positionAttr = this.nodesMesh.geometry.getAttribute('position');
    const colorAttr = this.nodesMesh.geometry.getAttribute('color');

    for (let i = 0; i < this.nodes.size; i++) {
      const nodeId = `node_${i}`;
      const activation = this.activationMap.get(nodeId) || { intensity: 0 };

      // Get base color and enhance with activation
      const pos = [positionAttr.array[i * 3], positionAttr.array[i * 3 + 1], positionAttr.array[i * 3 + 2]];
      const dist = Math.sqrt(pos[0] * pos[0] + pos[1] * pos[1] + pos[2] * pos[2]);
      const distRatio = dist / this.sphereRadius;

      const baseR = THREE.MathUtils.lerp(0.06, 0.4, distRatio);
      const baseG = THREE.MathUtils.lerp(0.71, 0.2, distRatio);
      const baseB = THREE.MathUtils.lerp(0.83, 0.98, distRatio);

      // Enhance with activation (brighten towards white/cyan)
      const act = activation.intensity || 0;
      colorAttr.array[i * 3] = baseR + (1 - baseR) * act;
      colorAttr.array[i * 3 + 1] = baseG + (1 - baseG) * act;
      colorAttr.array[i * 3 + 2] = baseB + (1 - baseB) * act;
    }

    colorAttr.needsUpdate = true;
  }

  activateRegion(centerNodeId, radius = 3) {
    const centerNode = this.nodes.get(centerNodeId);
    if (!centerNode) return;

    // BFS to find nodes within radius hops
    const visited = new Set();
    const queue = [{ nodeId: centerNodeId, depth: 0 }];

    while (queue.length > 0) {
      const { nodeId, depth } = queue.shift();
      if (visited.has(nodeId)) continue;
      visited.add(nodeId);

      if (depth >= radius) continue;

      const node = this.nodes.get(nodeId);
      if (node) {
        // Activate this node
        this.activationMap.set(nodeId, {
          targetIntensity: 1 - depth / radius * 0.3,
          intensity: 1 - depth / radius * 0.3,
          duration: 3000,
          startTime: this.time,
        });

        // Queue neighbors
        for (const neighborId of node.neighbors) {
          if (!visited.has(neighborId)) {
            queue.push({ nodeId: neighborId, depth: depth + 1 });
          }
        }
      }
    }
  }

  // Compatibility method for app.js
  activateNode(nodeId, position = null) {
    return this.beginThinkingSequence(nodeId, position);
  }

  beginThinkingSequence(nodeId, position = null) {
    if (this.crystallizing) return;

    this.crystallizing = {
      id: nodeId,
      startTime: this.time,
      duration: 1500,
    };

    // Activate the region around this finding
    this.activateRegion(nodeId, 4);

    console.log('Beginning thinking sequence for:', nodeId);
  }

  completeThinkingSequence() {
    if (this.crystallizing && this.onNodeCrystallized) {
      this.onNodeCrystallized(this.crystallizing.id);
      console.log('Thought stabilized:', this.crystallizing.id);
    }
    this.crystallizing = null;
  }

  updateCrystallization() {
    if (!this.crystallizing) return;

    const elapsed = this.time - this.crystallizing.startTime;
    if (elapsed > this.crystallizing.duration) {
      this.completeThinkingSequence();
    }
  }

  animate = () => {
    requestAnimationFrame(this.animate);

    this.time = Date.now();

    this.updatePhysics();
    this.updateBreathing();
    this.updateActivation();
    this.updateCrystallization();

    this.renderer.render(this.scene, this.camera);
  };

  onWindowResize() {
    const width = this.container.clientWidth;
    const height = this.container.clientHeight;

    if (width > 0 && height > 0) {
      this.camera.aspect = width / height;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(width, height);
    }
  }

  dispose() {
    if (this.renderer) {
      this.renderer.dispose();
    }
  }
}

// Export for ES6 modules
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { LivingCognitiveSphere };
}
export { LivingCognitiveSphere };
