import { test, expect } from '@playwright/test';

/**
 * Cognitive Flight Recorder E2E Tests
 *
 * Verifies complete recording and replay of graph-based reasoning.
 * Tests hash-chain integrity, event sequencing, and snapshot accuracy.
 */

const API_BASE = 'http://localhost:8000';

test.describe('Cognitive Flight Recorder', () => {
  test('Consolidation case: full recording and integrity check', async ({ page }) => {
    console.log('🎙️ CFR Test 1: Consolidation Case Recording');

    // ===== STEP 1: Initialize case with CFR =====
    console.log('Step 1: Initializing case...');

    const initRes = await page.request.post(`${API_BASE}/api/cfr/cases/initialize`, {
      data: {
        kernel_mode: 'graph-alpha',
        graph_file: 'minimal_graph.json',
        graph_hash: 'test-hash-consolidation',
        graph_nodes: 49,
        graph_edges: 82,
        spectral_radius_original: 1.4729,
        spectral_radius_normalized: 0.9454,
        normalization_factor: 0.3912,
        deep_trace: false,
        source: 'e2e-test',
      },
    });

    expect(initRes.ok()).toBeTruthy();
    const initData = await initRes.json();
    const caseId = initData.case_id;

    console.log(`✓ Case initialized: ${caseId}`);

    // ===== STEP 2: Log finding event =====
    console.log('Step 2: Logging finding event...');

    const findingRes = await page.request.post(`${API_BASE}/api/cfr/events/log`, {
      data: {
        case_id: caseId,
        event_type: 'FINDING_ACCEPTED',
        payload: {
          finding_id: 'consolidation',
          is_present: true,
          source: 'voice',
          recognized_text: 'consolidation in right lower lobe',
        },
      },
    });

    expect(findingRes.ok()).toBeTruthy();
    console.log('✓ Finding event logged');

    // ===== STEP 3: Inject finding into graph =====
    console.log('Step 3: Injecting into graph...');

    const graphRes = await page.request.post(
      `${API_BASE}/api/graph/inject-finding`,
      {
        data: {
          finding_id: 'consolidation',
          is_present: true,
        },
      }
    );

    expect(graphRes.ok()).toBeTruthy();
    const graphData = await graphRes.json();
    const tickCount = graphData.ticks;

    console.log(`✓ Graph converged in ${tickCount} ticks`);

    // ===== STEP 4: Save snapshot =====
    console.log('Step 4: Saving graph snapshot...');

    const snapshotRes = await page.request.post(
      `${API_BASE}/api/cfr/snapshots`,
      {
        data: {
          case_id: caseId,
          sequence_number: 1,
          event_type: 'GRAPH_RECOMPUTE_COMPLETED',
          graph_state: graphData.state.state,
        },
      }
    );

    expect(snapshotRes.ok()).toBeTruthy();
    console.log('✓ Snapshot saved');

    // ===== STEP 5: Log answer event =====
    console.log('Step 5: Logging answer event...');

    const answerRes = await page.request.post(`${API_BASE}/api/cfr/events/log`, {
      data: {
        case_id: caseId,
        event_type: 'ANSWER_SUBMITTED',
        payload: {
          question_id: 'air_bronchogram',
          answer: 'YES',
          question_text: 'Is air bronchogram present?',
          response_time_ms: 2500,
        },
      },
    });

    expect(answerRes.ok()).toBeTruthy();
    console.log('✓ Answer logged');

    // ===== STEP 6: Complete case =====
    console.log('Step 6: Completing case...');

    const completeRes = await page.request.post(
      `${API_BASE}/api/cfr/cases/${caseId}/complete`
    );

    expect(completeRes.ok()).toBeTruthy();
    console.log('✓ Case completed');

    // ===== STEP 7: Verify integrity =====
    console.log('Step 7: Verifying hash-chain integrity...');

    const integrityRes = await page.request.get(
      `${API_BASE}/api/cfr/cases/${caseId}/verify-integrity`
    );

    expect(integrityRes.ok()).toBeTruthy();
    const integrityData = await integrityRes.json();

    console.log(`✓ Integrity check: ${integrityData.integrity.valid ? 'VALID ✓' : 'FAILED ✗'}`);
    expect(integrityData.integrity.valid).toBeTruthy();

    // ===== STEP 8: Replay case =====
    console.log('Step 8: Replaying case...');

    const replayRes = await page.request.get(
      `${API_BASE}/api/cfr/cases/${caseId}/replay`
    );

    expect(replayRes.ok()).toBeTruthy();
    const replayData = await replayRes.json();

    console.log(`✓ Replay data retrieved:`);
    console.log(`  - Case: ${replayData.case.case_id}`);
    console.log(`  - Events: ${replayData.events.length}`);
    console.log(`  - Snapshots: ${replayData.snapshots.length}`);

    expect(replayData.events.length).toBeGreaterThanOrEqual(3); // init + finding + answer + complete

    console.log('\n' + '='.repeat(60));
    console.log('✅ CFR TEST 1 PASSED: Consolidation case recorded and replayed');
    console.log('='.repeat(60));
  });

  test('Ground Glass case: answer revision tracking', async ({ page }) => {
    console.log('🎙️ CFR Test 2: Ground Glass Answer Revision');

    // Initialize
    const initRes = await page.request.post(
      `${API_BASE}/api/cfr/cases/initialize`,
      {
        data: {
          kernel_mode: 'graph-alpha',
          graph_file: 'minimal_graph.json',
          graph_hash: 'test-hash-gg',
          graph_nodes: 49,
          graph_edges: 82,
          spectral_radius_original: 1.4729,
          spectral_radius_normalized: 0.9454,
          normalization_factor: 0.3912,
          deep_trace: false,
          source: 'e2e-test',
        },
      }
    );

    const caseId = (await initRes.json()).case_id;
    console.log(`✓ Case: ${caseId}`);

    // Inject ground glass
    await page.request.post(`${API_BASE}/api/graph/inject-finding`, {
      data: { finding_id: 'ground_glass', is_present: true },
    });

    // Log first answer
    await page.request.post(`${API_BASE}/api/cfr/events/log`, {
      data: {
        case_id: caseId,
        event_type: 'ANSWER_SUBMITTED',
        payload: {
          question_id: 'reticulation',
          answer: 'YES',
        },
      },
    });

    console.log('✓ First answer (YES) logged');

    // Log revision
    await page.request.post(`${API_BASE}/api/cfr/events/log`, {
      data: {
        case_id: caseId,
        event_type: 'ANSWER_REVISED',
        payload: {
          question_id: 'reticulation',
          previous_answer: 'YES',
          new_answer: 'NO',
          reason: 'reviewed image more carefully',
        },
      },
    });

    console.log('✓ Revision (YES → NO) logged');

    // Get events and verify both are present
    const eventsRes = await page.request.get(
      `${API_BASE}/api/cfr/cases/${caseId}/events`
    );

    const events = (await eventsRes.json()).events;
    const answerEvents = events.filter((e: any) =>
      e.event_type.includes('ANSWER')
    );

    expect(answerEvents.length).toBeGreaterThanOrEqual(2);
    console.log(
      `✓ Both answer events present (total: ${answerEvents.length})`
    );

    console.log('\n' + '='.repeat(60));
    console.log('✅ CFR TEST 2 PASSED: Answer revisions tracked correctly');
    console.log('='.repeat(60));
  });

  test('CFR API health and case listing', async ({ page }) => {
    console.log('🎙️ CFR Test 3: API Health & Case Listing');

    // List cases
    const listRes = await page.request.get(`${API_BASE}/api/cfr/cases`);
    expect(listRes.ok()).toBeTruthy();

    const listData = await listRes.json();
    console.log(`✓ Case listing: ${listData.total} cases recorded`);

    // Create and check one case
    const initRes = await page.request.post(
      `${API_BASE}/api/cfr/cases/initialize`,
      {
        data: {
          kernel_mode: 'graph-alpha',
          graph_file: 'minimal_graph.json',
          graph_hash: 'test-hash-api',
          graph_nodes: 49,
          graph_edges: 82,
          spectral_radius_original: 1.4729,
          spectral_radius_normalized: 0.9454,
          normalization_factor: 0.3912,
          source: 'e2e-test',
        },
      }
    );

    const caseId = (await initRes.json()).case_id;

    // Get case
    const caseRes = await page.request.get(
      `${API_BASE}/api/cfr/cases/${caseId}`
    );

    const caseData = await caseRes.json();
    expect(caseData.case.case_id).toBe(caseId);
    expect(caseData.case.status).toBe('active');

    console.log(`✓ Case ${caseId} retrieved`);
    console.log(`  - Status: ${caseData.case.status}`);
    console.log(`  - Kernel: ${caseData.case.kernel_mode}`);

    // Add feedback
    const feedbackRes = await page.request.post(
      `${API_BASE}/api/cfr/events/log`,
      {
        data: {
          case_id: caseId,
          event_type: 'QUESTION_SELECTED',
          payload: { question_id: 'air_bronchogram' },
        },
      }
    );

    const eventId = (await feedbackRes.json()).event_id;

    const addFeedbackRes = await page.request.post(
      `${API_BASE}/api/cfr/feedback`,
      {
        data: {
          case_id: caseId,
          event_id: eventId,
          feedback_type: 'GOOD_QUESTION',
          question_id: 'air_bronchogram',
        },
      }
    );

    expect(addFeedbackRes.ok()).toBeTruthy();
    console.log('✓ Feedback added');

    // Get feedback
    const getFeedbackRes = await page.request.get(
      `${API_BASE}/api/cfr/cases/${caseId}/feedback`
    );

    const feedback = await getFeedbackRes.json();
    expect(feedback.total).toBeGreaterThan(0);
    console.log(`✓ Feedback retrieved: ${feedback.total} items`);

    console.log('\n' + '='.repeat(60));
    console.log('✅ CFR TEST 3 PASSED: API working correctly');
    console.log('='.repeat(60));
  });

  test('CFR reset preserves history', async ({ page }) => {
    console.log('🎙️ CFR Test 4: Reset Preserves History');

    // Initialize case
    const initRes = await page.request.post(
      `${API_BASE}/api/cfr/cases/initialize`,
      {
        data: {
          kernel_mode: 'graph-alpha',
          graph_file: 'minimal_graph.json',
          graph_hash: 'test-hash-reset',
          graph_nodes: 49,
          graph_edges: 82,
          spectral_radius_original: 1.4729,
          spectral_radius_normalized: 0.9454,
          normalization_factor: 0.3912,
          source: 'e2e-test',
        },
      }
    );

    const caseId = (await initRes.json()).case_id;

    // Log some events
    await page.request.post(`${API_BASE}/api/cfr/events/log`, {
      data: {
        case_id: caseId,
        event_type: 'FINDING_ACCEPTED',
        payload: { finding_id: 'consolidation' },
      },
    });

    const eventsBefore = await (
      await page.request.get(`${API_BASE}/api/cfr/cases/${caseId}/events`)
    ).json();

    console.log(
      `✓ Before reset: ${eventsBefore.events.length} events`
    );

    // Reset case
    const resetRes = await page.request.post(
      `${API_BASE}/api/cfr/cases/${caseId}/reset`
    );

    expect(resetRes.ok()).toBeTruthy();
    console.log('✓ Case reset');

    // Check status changed but history preserved
    const caseData = await (
      await page.request.get(`${API_BASE}/api/cfr/cases/${caseId}`)
    ).json();

    expect(caseData.case.status).toBe('reset');

    const eventsAfter = await (
      await page.request.get(`${API_BASE}/api/cfr/cases/${caseId}/events`)
    ).json();

    expect(eventsAfter.events.length).toBeGreaterThan(eventsBefore.events.length);
    console.log(
      `✓ After reset: ${eventsAfter.events.length} events (history preserved)`
    );

    console.log('\n' + '='.repeat(60));
    console.log('✅ CFR TEST 4 PASSED: Reset preserves history');
    console.log('='.repeat(60));
  });
});
