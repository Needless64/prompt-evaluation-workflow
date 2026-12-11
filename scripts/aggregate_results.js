// Runs once per request with every scored item, and builds the combined reply.
const items = $input.all().map((entry) => entry.json);
const results = items.map((item) => ({
  prompt_id: item.prompt_id || null,
  status: item.status || 'failed',
  model: item.model || 'mock',
  score: item.score || null,
  raw: item.output || null,
  attempts: item.attempts || 0,
  latency_ms: item.latency_ms || 0,
  error_code: item.error_code || null,
}));

const scoreOf = (pid) => {
  const hit = results.find((r) => r.prompt_id === pid);
  return hit && hit.score ? hit.score : null;
};
const a = scoreOf('prompt-a');
const b = scoreOf('prompt-b');
const totalOf = (s) => (s ? s.total : null);

// Decide A vs B on full precision first, then criterion by criterion, then by
// which answer actually says more inside its length band. Never declare a tie
// just because two weighted totals rounded to the same 2 decimals.
let winner = 'no_result';
let decided_by = 'none';
let margin = null;
const words = (s) => ((s || '').match(/\S+/g) || []).length;

if (a && b) {
  const ra = typeof a.total_raw === 'number' ? a.total_raw : a.total;
  const rb = typeof b.total_raw === 'number' ? b.total_raw : b.total;
  margin = Math.round(Math.abs(ra - rb) * 100) / 100;
  if (ra !== rb) {
    winner = rb > ra ? 'prompt-b' : 'prompt-a';
    decided_by = 'score';
  } else {
    const order = ['accuracy', 'relevance', 'conciseness', 'format_compliance'];
    for (const key of order) {
      const va = a.criteria ? a.criteria[key] : null;
      const vb = b.criteria ? b.criteria[key] : null;
      if (va !== vb) {
        winner = vb > va ? 'prompt-b' : 'prompt-a';
        decided_by = 'criteria:' + key;
        break;
      }
    }
    if (winner === 'no_result') {
      const wa = words(results.find((r) => r.prompt_id === 'prompt-a').raw);
      const wb = words(results.find((r) => r.prompt_id === 'prompt-b').raw);
      if (wa !== wb) {
        winner = wb > wa ? 'prompt-b' : 'prompt-a';
        decided_by = 'completeness';
      } else {
        winner = 'tie';
        decided_by = 'identical';
      }
    }
  }
} else if (a) {
  winner = 'prompt-a';
} else if (b) {
  winner = 'prompt-b';
}

const allOk = results.length > 0 && results.every((r) => r.status === 'ok');
return [{
  json: {
    event_id: items[0] ? items[0].event_id : null,
    status: allOk ? 'ok' : 'partial',
    winner,
    decided_by,
    margin,
    totals: { 'prompt-a': totalOf(a), 'prompt-b': totalOf(b) },
    results,
    _source: items[0] ? items[0]._source : null,
  },
}];
