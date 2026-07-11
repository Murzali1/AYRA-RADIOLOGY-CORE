/**
 * AYRA API Client
 *
 * Handles communication with backend /analyze endpoint.
 * Returns CoreState directly.
 */

// Browser-compatible API URL detection
const API_BASE_URL = (typeof window !== 'undefined' && window.__API_URL__)
  || 'http://localhost:8000';

export class AyraApiClient {
  /**
   * Call backend /analyze endpoint
   * @param {string} inputText - Clinical description in Russian
   * @returns {Promise<{success: boolean, coreState: Object}>}
   */
  static async analyze(inputText) {
    try {
      const response = await fetch(`${API_BASE_URL}/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          input_text: inputText,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();

      if (!data.success) {
        throw new Error(data.message || 'Analysis failed');
      }

      return data;
    } catch (error) {
      console.error('[AyraApiClient] Error:', error);
      throw error;
    }
  }

  /**
   * Check backend health
   * @returns {Promise<boolean>}
   */
  static async health() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      return response.ok;
    } catch (error) {
      return false;
    }
  }
}
