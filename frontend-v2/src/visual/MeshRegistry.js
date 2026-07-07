/**
 * MESH REGISTRY
 *
 * Global reference store for Three.js mesh objects.
 * Allows inspector to access renderedmeshes without prop drilling.
 */

export const MeshRegistry = {
  points: null,
  connections: null,

  setPoints(mesh) {
    this.points = mesh;
    console.log('[MESH_REGISTRY] Points mesh registered:', mesh?.uuid);
  },

  setConnections(mesh) {
    this.connections = mesh;
    console.log('[MESH_REGISTRY] Connections mesh registered:', mesh?.uuid);
  },

  getPoints() {
    return this.points;
  },

  getConnections() {
    return this.connections;
  },
};
