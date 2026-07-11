/**
 * useGraphEngineVoiceIntegration Hook
 *
 * Integrates voice input parsing with graph engine.
 * When findings are recognized, automatically sends them to graph engine
 * if Graph Alpha mode is enabled.
 *
 * Usage:
 *   const { sendFindingToGraph } = useGraphEngineVoiceIntegration(kernelMode);
 *   sendFindingToGraph('ground_glass'); // Send to graph if in alpha mode
 */

import { useState, useCallback } from 'react';
import { injectFinding } from '../api/graphEngine';

export function useGraphEngineVoiceIntegration(kernelMode) {
  const [isSending, setIsSending] = useState(false);
  const [lastError, setLastError] = useState(null);

  /**
   * Send a single finding to the graph engine.
   * Only sends if kernelMode is 'graph-alpha'.
   *
   * @param {string} findingId - Finding identifier (e.g., 'ground_glass')
   * @param {boolean} isPresent - Whether finding is present (default: true)
   * @returns {Promise<Object>} Graph state or null if not in alpha mode
   */
  const sendFindingToGraph = useCallback(
    async (findingId, isPresent = true) => {
      // Only send if in Graph Alpha mode
      if (kernelMode !== 'graph-alpha') {
        console.log(
          `[useGraphEngineVoiceIntegration] Skipping graph injection (mode: ${kernelMode})`
        );
        return null;
      }

      setIsSending(true);
      setLastError(null);

      try {
        console.log(
          `[useGraphEngineVoiceIntegration] Sending to graph: ${findingId} (present: ${isPresent})`
        );

        const response = await injectFinding(findingId, isPresent);

        if (response.status === 'success') {
          console.log(
            `[useGraphEngineVoiceIntegration] Finding injected - converged in ${response.ticks} ticks`
          );

          return response.state.state;
        } else {
          const error = 'Graph injection failed';
          setLastError(error);
          console.error('[useGraphEngineVoiceIntegration]', error);
          return null;
        }
      } catch (err) {
        const errorMsg = err instanceof Error ? err.message : String(err);
        setLastError(errorMsg);
        console.error('[useGraphEngineVoiceIntegration]', errorMsg);
        return null;
      } finally {
        setIsSending(false);
      }
    },
    [kernelMode]
  );

  /**
   * Send multiple findings to the graph engine.
   * Sends each finding sequentially.
   *
   * @param {string[]} findingIds - Array of finding identifiers
   * @returns {Promise<Object>} Final graph state
   */
  const sendFindingsToGraph = useCallback(
    async (findingIds) => {
      if (kernelMode !== 'graph-alpha' || !findingIds || findingIds.length === 0) {
        return null;
      }

      let finalState = null;

      for (const findingId of findingIds) {
        const state = await sendFindingToGraph(findingId);
        if (state) {
          finalState = state;
        }
      }

      return finalState;
    },
    [kernelMode, sendFindingToGraph]
  );

  return {
    sendFindingToGraph,
    sendFindingsToGraph,
    isSending,
    lastError,
    isGraphAlphaMode: kernelMode === 'graph-alpha',
  };
}
