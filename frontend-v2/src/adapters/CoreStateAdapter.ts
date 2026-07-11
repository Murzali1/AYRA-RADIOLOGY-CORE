/**
 * CORE STATE ADAPTER — Pure Format Transformation
 *
 * CRITICAL PRINCIPLE:
 * Adapter does NOT think.
 * Adapter does NOT reconstruct.
 * Adapter does NOT invent.
 *
 * INPUT: CoreState (complete state published by the cognitive core)
 * OUTPUT: VisualState (format optimized for sphere visualization)
 *
 * Transformation only. No logic.
 *
 * ---
 *
 * Why this matters:
 * If adapter tries to reconstruct reasoningTrace from differential,
 * then when core changes structure, adapter breaks AND hides bugs.
 *
 * If adapter receives explicit reasoningTrace from core,
 * then adapter is just a format transcoder (safe, predictable, testable).
 *
 * ---
 *
 * Core State Adapter must be "transparent glass" literally:
 * It transforms but does not interpret.
 */

import { CoreState, VisualState } from './CoreState';

export class CoreStateAdapter {
  /**
   * Transform CoreState into VisualState.
   *
   * This is a pure transformation.
   * No clinical logic.
   * No reconstruction.
   * No guessing.
   *
   * If something is missing from CoreState, it's MISSING FROM VISUALIZATION.
   * That's correct behavior — it means core didn't compute it.
   */
  static adapt(coreState: CoreState): VisualState {
    // Save to window for diagnostics
    (window as any).__lastCoreState = coreState;

    console.log('[ADAPTER] 🔍 CoreState structure received:');
    console.log('[ADAPTER]    activeEntityIds:', coreState.activeEntityIds);
    console.log('[ADAPTER]    focalEntityIds:', coreState.focalEntityIds);
    console.log('[ADAPTER]    rejectedEntityIds:', coreState.rejectedEntityIds);
    console.log('[ADAPTER]    activeEdges length:', coreState.activeEdges?.length);
    console.log('[ADAPTER]    selectedQuestion:', coreState.selectedQuestion);
    console.log('[ADAPTER] ℹ️  Saved to window.__lastCoreState');

    // ========== NODES ==========
    // Simply transform active entity list
    if (!Array.isArray(coreState.activeEntityIds)) {
      console.error('[ADAPTER] ❌ FATAL: activeEntityIds is not an array!');
      console.error('[ADAPTER]    Type:', typeof coreState.activeEntityIds);
      console.error('[ADAPTER]    Value:', coreState.activeEntityIds);
      throw new Error(`activeEntityIds is not an array: ${typeof coreState.activeEntityIds}`);
    }

    const activeNodes = coreState.activeEntityIds.map((entityId) => ({
      entityId,
      isFocal: (coreState.focalEntityIds || []).includes(entityId),
      isRejected: false, // Active nodes are NOT rejected
    }));

    // Add rejected nodes (visualized as fading)
    const rejectedNodes = (coreState.rejectedEntityIds || []).map((entityId) => ({
      entityId,
      isFocal: false,
      isRejected: true,
    }));

    // ========== EDGES ==========
    // Transform edges as-is from core
    if (!Array.isArray(coreState.activeEdges)) {
      console.error('[ADAPTER] ❌ FATAL: activeEdges is not an array!');
      throw new Error(`activeEdges is not an array: ${typeof coreState.activeEdges}`);
    }

    const edges = coreState.activeEdges.map((edge) => ({
      source: edge.source,
      target: edge.target,
      type: edge.type || edge.edgeType, // Handle both 'type' and 'edgeType'
    }));

    // ========== QUESTION ==========
    // Transform question if present
    const question = coreState.selectedQuestion
      ? {
          entityId: coreState.selectedQuestion.entityId,
          targetFeature: coreState.selectedQuestion.targetFeature,
          birthDelayMs: 500, // Visual timing, not clinical
        }
      : undefined;

    // ========== REASONING TIMELINE ==========
    // Pass through core's reasoning trace unchanged
    if (!Array.isArray(coreState.reasoningTrace)) {
      console.error('[ADAPTER] ❌ FATAL: reasoningTrace is not an array!');
      throw new Error(`reasoningTrace is not an array: ${typeof coreState.reasoningTrace}`);
    }
    const reasoningTimeline = coreState.reasoningTrace;

    // ========== GUARDIAN ALERTS ==========
    // Transform guardian events for display
    const guardianAlerts = (coreState.guardianEvents || []).map((event) => ({
      type: event.type,
      message: event.reason,
    }));

    console.log('[ADAPTER] ✅ Transformation successful:');
    console.log('[ADAPTER]    activeNodes count:', activeNodes.length);
    console.log('[ADAPTER]    edges count:', edges.length);
    console.log('[ADAPTER]    reasoningTimeline count:', reasoningTimeline.length);

    // ========== ASSEMBLE VISUAL STATE ==========
    return {
      activeNodes: [...activeNodes, ...rejectedNodes],
      edges,
      question,
      reasoningTimeline,
      guardianAlerts,
    };
  }

  /**
   * Validate that VisualState was correctly transformed from CoreState.
   * Does NOT validate clinical meaning (that's core's job).
   * Only validates structural integrity.
   */
  static validate(visualState: VisualState): {
    valid: boolean;
    issues: string[];
  } {
    try {
      const issues: string[] = [];

      if (!visualState) {
        issues.push('visualState is null or undefined');
        return { valid: false, issues };
      }

      if (!Array.isArray(visualState.activeNodes)) {
        issues.push('activeNodes must be array');
      }

      if (!Array.isArray(visualState.edges)) {
        issues.push('edges must be array');
      }

      if (!Array.isArray(visualState.reasoningTimeline)) {
        issues.push('reasoningTimeline must be array');
      }

      // Early exit if critical arrays are missing
      if (issues.length > 0) {
        console.error('[ADAPTER] ❌ Validation: Critical arrays missing:', issues);
        return { valid: false, issues };
      }

      // Validate that edges reference existing nodes
      const nodeIds = new Set(
        (visualState.activeNodes || []).map((n) => n?.entityId).filter(Boolean)
      );

      for (const edge of visualState.edges || []) {
        if (!edge) continue;
        if (!nodeIds.has(edge.source)) {
          issues.push(
            `Edge source ${edge.source} does not reference active node`
          );
        }
        if (!nodeIds.has(edge.target)) {
          issues.push(
            `Edge target ${edge.target} does not reference active node`
          );
        }
      }

      // Validate question reference if present
      if (visualState.question) {
        if (!nodeIds.has(visualState.question.entityId)) {
          issues.push(
            `Question entity ${visualState.question.entityId} not in active nodes`
          );
        }
      }

      return {
        valid: issues.length === 0,
        issues,
      };
    } catch (error) {
      console.error('[ADAPTER] ❌ Validation exception:', error);
      return {
        valid: false,
        issues: [`Validation exception: ${error.message}`],
      };
    }
  }
}
