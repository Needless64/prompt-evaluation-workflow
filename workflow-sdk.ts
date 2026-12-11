import { workflow, node, trigger, sticky, ifElse, expr } from '@n8n/workflow-sdk';

const MOCK_CONNECTOR_CODE = "const item = $input.first().json;\nconst text = item.input_text || '';\nconst prompt = item.rendered_prompt || '';\nconst forcedFailure = text.indexOf('trigger simulated connector failure') === 0;\nlet attempts = 0;\nlet errorCode = null;\nwhile (attempts < 4) {\n  attempts += 1;\n  if (forcedFailure) {\n    errorCode = 'SIMULATED_CONNECTOR_FAILURE';\n    continue;\n  }\n  errorCode = null;\n  break;\n}\nif (errorCode) {\n  return [{ json: { ...item, output: null, error_code: errorCode, attempts, latency_ms: attempts * 50, model: 'mock' } }];\n}\nconst output = '[mock-llm] response to: ' + text.slice(0, 60) + '\\n' + 'prompt_used: ' + prompt.slice(0, 40) + '...\\n' + 'status: ok\\n';\nreturn [{ json: { ...item, output, error_code: null, attempts, latency_ms: 50, model: 'mock' } }];";

const NORMALIZE_AI_CODE = "const item = $input.first().json;\nconst hasError = item.error ? 'HTTP_ERROR' : null;\nconst candidates = item.candidates || [];\nlet text = null;\nif (!hasError && candidates.length > 0) {\n  const parts = candidates[0].content?.parts || [];\n  text = parts.map((part) => part.text || '').join('');\n}\nconst errorCode = hasError || (text ? null : 'NO_OUTPUT_TEXT');\nreturn [{ json: { ...item, output: text, error_code: errorCode, attempts: 1, latency_ms: 0, model: item.model || 'gemini-2.5-flash' } }];";

const SCORER_CODE = "const item = $input.first().json;\nconst output = item.output || '';\nconst input = item.input_text || '';\nconst stop = ['the','a','an','and','or','but','if','then','else','when','at','from','by','for','with','about','into','through','during','before','after','above','below','to','of','in','is','are','was','were','be','been','being','have','has','had','having','do','does','did','doing','i','you','he','she','it','we','they','what','which','who','whom','this','that','these','those','am','can','could','should','would','may','might','must','shall'];\nconst tok = (value) => new Set((value || '').toLowerCase().match(/[a-z0-9']+/g) || []);\nconst outT = [...tok(output)].filter((word) => !stop.includes(word));\nconst inT = [...tok(input)].filter((word) => !stop.includes(word));\nconst shared = outT.filter((word) => inT.includes(word));\nlet relevance = 3;\nif (inT.length > 0) {\n  relevance = Math.min(5, Math.round((shared.length / Math.max(inT.length, 1)) * 5));\n}\nconst inLen = input.split(/\\s+/).filter(Boolean).length;\nconst outLen = output.split(/\\s+/).filter(Boolean).length;\nlet conciseness = 3;\nif (inLen > 0) {\n  const ratio = outLen / inLen;\n  if (ratio >= 0.5 && ratio <= 2.0) {\n    conciseness = 5;\n  } else if (ratio < 0.5) {\n    conciseness = Math.max(1, Math.round(ratio * 10));\n  } else {\n    conciseness = Math.max(1, 5 - Math.round(ratio - 2.0));\n  }\n}\nconciseness = Math.min(5, Math.max(1, conciseness));\nconst hasBullets = /^\\s*[-*]|\\d+\\.\\s/m.test(output);\nconst hasSections = /^[A-Z][A-Za-z ]{3,}:\\s*$/m.test(output);\nconst hasParagraphs = output.split('\\n\\n').length >= 2;\nconst hasNumbered = /\\d+\\.\\s/.test(output);\nconst structure = [hasBullets, hasSections, hasParagraphs, hasNumbered].filter(Boolean).length;\nconst formatCompliance = Math.min(5, structure + 1);\nlet accuracy = 3;\nconst low = output.toLowerCase();\nif (low.includes(\"i don't know\") || low.includes('i cannot') || low.includes('unsure') || low.includes('not sure')) {\n  accuracy -= 1;\n}\nconst grounding = inT.length > 0 ? shared.length / inT.length : 0;\naccuracy += Math.round(grounding * 2);\nif (outLen >= 20 && outLen <= 200) {\n  accuracy += 1;\n}\naccuracy = Math.min(5, Math.max(0, accuracy));\nconst total = Math.round((relevance * 0.3 + accuracy * 0.4 + conciseness * 0.2 + formatCompliance * 0.1) * 100) / 100;\nconst failed = Boolean(item.error_code);\nconst score = failed ? null : {\n  criteria: { relevance, accuracy, conciseness, format_compliance: formatCompliance },\n  total,\n  max_total: 20,\n  breakdown: {\n    relevance: shared.length + ' shared content words with input',\n    accuracy: 'heuristic plausibility check',\n    conciseness: outLen + ' words vs ' + inLen + ' input words',\n    format_compliance: 'structure detected: ' + [hasBullets ? 'bullets' : '', hasSections ? 'sections' : '', hasParagraphs ? 'paragraphs' : '', hasNumbered ? 'numbered list' : ''].filter(Boolean).join(', ')\n  }\n};\nreturn [{ json: { ...item, status: failed ? 'failed' : 'ok', score } }];";

const webhook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.3,
  config: {
    name: 'Evaluation Webhook',
    parameters: {
      httpMethod: 'POST',
      path: 'prompt-eval',
      responseMode: 'responseNode',
      options: {},
    },
    position: [220, 300],
  },
  output: [
    {
      body: {
        id: 'evt-valid',
        kind: 'valid',
        input_text: 'Explain how a bounded retry works in an HTTP client.',
        prompt_id: 'prompt-a',
      },
    },
  ],
});

const normalizeRequest = node({
  type: 'n8n-nodes-base.set',
  version: 3.5,
  config: {
    name: 'Normalize Request',
    parameters: {
      mode: 'manual',
      includeOtherFields: true,
      assignments: {
        assignments: [
          { id: 'input_text', name: 'input_text', value: expr('{{ $json.body?.input_text ?? $json.input_text ?? "" }}'), type: 'string' },
          { id: 'prompt_id', name: 'prompt_id', value: expr('{{ $json.body?.prompt_id ?? $json.prompt_id ?? "prompt-a" }}'), type: 'string' },
          { id: 'use_real_ai', name: 'use_real_ai', value: expr('{{ $json.body?.use_real_ai ?? $json.use_real_ai ?? false }}'), type: 'boolean' },
          { id: 'event_id', name: 'event_id', value: expr('{{ $json.body?.id ?? $json.id ?? "evt-" + $now.toMillis() }}'), type: 'string' },
          { id: 'kind', name: 'kind', value: expr('{{ $json.body?.kind ?? $json.kind ?? "manual" }}'), type: 'string' },
        ],
      },
    },
    position: [460, 300],
  },
  output: [
    {
      input_text: 'Explain how a bounded retry works in an HTTP client.',
      prompt_id: 'prompt-a',
      use_real_ai: false,
      event_id: 'evt-valid',
      kind: 'valid',
    },
  ],
});

const inputValid = ifElse({
  version: 2.4,
  config: {
    name: 'Input Valid?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' },
        conditions: [
          { leftValue: expr('{{ $json.input_text }}'), operator: { type: 'string', operation: 'notEmpty' } },
        ],
        combinator: 'and',
      },
    },
    position: [700, 300],
  },
});

const rejectInvalid = node({
  type: 'n8n-nodes-base.set',
  version: 3.5,
  config: {
    name: 'Build Rejection',
    parameters: {
      mode: 'manual',
      assignments: {
        assignments: [
          { id: 'status', name: 'status', value: 'invalid', type: 'string' },
          { id: 'error_code', name: 'error_code', value: 'EMPTY_INPUT', type: 'string' },
          { id: 'reason', name: 'reason', value: 'input_text is missing or blank', type: 'string' },
          { id: 'event_id', name: 'event_id', value: expr('{{ $json.event_id }}'), type: 'string' },
        ],
      },
    },
    position: [940, 500],
  },
  output: [
    {
      status: 'invalid',
      error_code: 'EMPTY_INPUT',
      reason: 'input_text is missing or blank',
      event_id: 'evt-invalid',
    },
  ],
});

const selectPrompt = node({
  type: 'n8n-nodes-base.set',
  version: 3.5,
  config: {
    name: 'Select Prompt',
    parameters: {
      mode: 'manual',
      includeOtherFields: true,
      assignments: {
        assignments: [
          {
            id: 'rendered_prompt',
            name: 'rendered_prompt',
            value: expr('{{ ($json.prompt_id === "prompt-b" ? "You are a precise domain expert. Provide a structured, accurate answer with brief reasoning." : "You are a helpful assistant. Answer the user query concisely.") + "\n\nQuery: " + $json.input_text }}'),
            type: 'string',
          },
        ],
      },
    },
    position: [940, 200],
  },
  output: [
    {
      input_text: 'Explain how a bounded retry works in an HTTP client.',
      prompt_id: 'prompt-a',
      use_real_ai: false,
      event_id: 'evt-valid',
      kind: 'valid',
      rendered_prompt: 'You are a helpful assistant. Answer the user query concisely.\n\nQuery: Explain how a bounded retry works in an HTTP client.',
    },
  ],
});

const realAiCheck = ifElse({
  version: 2.4,
  config: {
    name: 'Use Real AI?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' },
        conditions: [
          { leftValue: expr('{{ $json.use_real_ai }}'), operator: { type: 'boolean', operation: 'true' } },
        ],
        combinator: 'and',
      },
    },
    position: [1180, 200],
  },
});

const geminiCall = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Gemini Flash',
    onError: 'continueRegularOutput',
    retryOnFail: true,
    maxTries: 3,
    waitBetweenTries: 1000,
    parameters: {
      method: 'POST',
      url: 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent',
      authentication: 'genericCredentialType',
      genericAuthType: 'httpTemplatedCustomAuth',
      sendBody: true,
      specifyBody: 'json',
      jsonBody: expr('{{ JSON.stringify({ contents: [{ parts: [{ text: $json.rendered_prompt }] }] }) }}'),
      options: {},
    },
    credentials: { httpTemplatedCustomAuth: newCredential('Gemini API Key') },
    position: [1420, 80],
  },
  output: [
    {
      candidates: [
        { content: { parts: [{ text: 'A bounded retry caps attempts, then fails cleanly.' }] } },
      ],
    },
  ],
});

const mockCall = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Mock LLM Call',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode: MOCK_CONNECTOR_CODE,
    },
    position: [1420, 320],
  },
  output: [
    {
      output: '[mock-llm] response to: Explain how a bounded retry works\nprompt_used: You are a helpful assistant...\nstatus: ok\n',
      error_code: null,
      attempts: 1,
      latency_ms: 50,
      model: 'mock',
    },
  ],
});

const normalizeAi = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Normalize AI Response',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode: NORMALIZE_AI_CODE,
    },
    position: [1660, 80],
  },
  output: [
    {
      output: 'A bounded retry caps attempts, then fails cleanly.',
      error_code: null,
      attempts: 1,
      latency_ms: 0,
      model: 'gemini-2.5-flash',
    },
  ],
});

const scoreOutput = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Score Output',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode: SCORER_CODE,
    },
    position: [1900, 200],
  },
  output: [
    {
      event_id: 'evt-valid',
      kind: 'valid',
      prompt_id: 'prompt-a',
      model: 'mock',
      status: 'ok',
      attempts: 1,
      latency_ms: 50,
      input_text: 'Explain how a bounded retry works in an HTTP client.',
      output: '[mock-llm] response to: Explain how a bounded retry works\nstatus: ok\n',
      error_code: null,
      score: {
        criteria: { relevance: 4, accuracy: 5, conciseness: 4, format_compliance: 1 },
        total: 4.1,
        max_total: 20,
        breakdown: { relevance: '4 shared content words with input' },
      },
    },
  ],
});

const logRun = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Log Run To Data Table',
    parameters: {
      resource: 'row',
      operation: 'insert',
      dataTableId: { __rl: true, mode: 'id', value: 'DDgy3DWUgBLzQvNn' },
      columns: {
        mappingMode: 'defineBelow',
        value: {
          run_id: expr('{{ $json.event_id }}-{{ $now.toMillis() }}'),
          timestamp_iso: expr('{{ $now.toISO() }}'),
          event_id: expr('{{ $json.event_id }}'),
          kind: expr('{{ $json.kind }}'),
          prompt_id: expr('{{ $json.prompt_id }}'),
          model: expr('{{ $json.model }}'),
          status: expr('{{ $json.status }}'),
          error_code: expr('{{ $json.error_code }}'),
          attempts: expr('{{ $json.attempts }}'),
          latency_ms: expr('{{ $json.latency_ms }}'),
          total_score: expr('{{ $json.score?.total ?? null }}'),
          relevance: expr('{{ $json.score?.criteria?.relevance ?? null }}'),
          accuracy: expr('{{ $json.score?.criteria?.accuracy ?? null }}'),
          conciseness: expr('{{ $json.score?.criteria?.conciseness ?? null }}'),
          format_compliance: expr('{{ $json.score?.criteria?.format_compliance ?? null }}'),
          raw_output: expr('{{ $json.output }}'),
          input_text: expr('{{ $json.input_text }}'),
        },
        schema: [
          { id: 'run_id', displayName: 'run_id', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'timestamp_iso', displayName: 'timestamp_iso', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'event_id', displayName: 'event_id', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'kind', displayName: 'kind', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'prompt_id', displayName: 'prompt_id', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'model', displayName: 'model', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'status', displayName: 'status', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'error_code', displayName: 'error_code', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'attempts', displayName: 'attempts', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'latency_ms', displayName: 'latency_ms', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'total_score', displayName: 'total_score', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'relevance', displayName: 'relevance', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'accuracy', displayName: 'accuracy', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'conciseness', displayName: 'conciseness', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'format_compliance', displayName: 'format_compliance', required: false, defaultMatch: false, display: true, type: 'number', canBeUsedToMatch: false },
          { id: 'raw_output', displayName: 'raw_output', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
          { id: 'input_text', displayName: 'input_text', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: false },
        ],
      },
    },
    position: [2140, 360],
  },
  output: [{ id: 1, createdAt: '2026-12-11T00:00:00.000Z', updatedAt: '2026-12-11T00:00:00.000Z' }],
});

const respondOk = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond With Result',
    parameters: {
      respondWith: 'json',
      responseBody: expr('{{ { event_id: $json.event_id, status: $json.status, prompt_id: $json.prompt_id, model: $json.model, score: $json.score, raw: $json.output, attempts: $json.attempts, latency_ms: $json.latency_ms, error_code: $json.error_code } }}'),
      options: { responseCode: 200 },
    },
    position: [2380, 200],
  },
  output: [{ status: 'ok', event_id: 'evt-valid' }],
});

const respondInvalid = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond Invalid',
    parameters: {
      respondWith: 'json',
      responseBody: expr('{{ { event_id: $json.event_id, status: $json.status, error_code: $json.error_code, reason: $json.reason } }}'),
      options: { responseCode: 400 },
    },
    position: [1180, 500],
  },
  output: [{ status: 'invalid', error_code: 'EMPTY_INPUT' }],
});

const coreNote = sticky(
  '## Evaluation core\n' +
    'Prompt A is the baseline template, Prompt B the candidate. Both are rendered in **Select Prompt**.\n\n' +
    'Mock mode (default) never leaves n8n. To hit a real model, send `use_real_ai: true` and attach the ' +
    '**Gemini API Key** HTTP Header Auth credential (header `x-goog-api-key`).\n\n' +
    'Send `input_text` starting with "trigger simulated connector failure" to exercise the bounded-retry failure branch.',
  [selectPrompt, realAiCheck, geminiCall, mockCall, normalizeAi, scoreOutput],
  { color: 4 }
);

export default workflow('auto-052-prompt-eval', 'Prompt Evaluation Workflow (AUTO-052)')
  .add(webhook)
  .to(normalizeRequest)
  .to(
    inputValid
      .onTrue(
        selectPrompt.to(
          realAiCheck
            .onTrue(geminiCall.to(normalizeAi).to(scoreOutput))
            .onFalse(mockCall.to(scoreOutput))
        )
      )
      .onFalse(rejectInvalid.to(respondInvalid))
  )
  .add(scoreOutput)
  .to(respondOk)
  .add(scoreOutput)
  .to(logRun)
  .add(coreNote)
  .group(
    'Evaluation Core',
    [selectPrompt, realAiCheck, geminiCall, mockCall, normalizeAi, scoreOutput],
    { description: 'Renders the chosen prompt, calls the mock or Gemini connector, then scores the output.' }
  );
