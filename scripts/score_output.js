// Scores one answer per item. Continuous 0-5 criteria so different answers
// stop collapsing onto the same total (the old 1-5 integers did).
const W = { relevance: 0.3, accuracy: 0.4, conciseness: 0.2, format_compliance: 0.1 };
const STOP = ['the','a','an','and','or','but','if','then','else','when','at','from','by','for','with','about','into','through','during','before','after','above','below','to','of','in','is','are','was','were','be','been','being','have','has','had','having','do','does','did','doing','i','you','he','she','it','we','they','what','which','who','whom','this','that','these','those','am','can','could','should','would','may','might','must','shall'];
const toks = (value) => new Set(((value || '').toLowerCase().match(/[a-z0-9']+/g) || []).filter((w) => !STOP.includes(w)));
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

return $input.all().map((entry) => {
  const item = entry.json;
  const output = (item.output || '').trim();
  const input = item.input_text || '';

  if (!output) {
    const zero = { relevance: 0, accuracy: 0, conciseness: 0, format_compliance: 0 };
    return { json: { ...item, status: 'failed', score: item.error_code ? null : { criteria: zero, total: 0, total_raw: 0, max_total: 20, breakdown: { relevance: 'no output produced', accuracy: 'no output produced', conciseness: 'no output produced', format_compliance: 'no output produced' } } } };
  }

  const outT = toks(output);
  const inT = toks(input);
  const shared = [...outT].filter((w) => inT.has(w));
  const coverage = inT.size > 0 ? shared.length / inT.size : 0;
  const outLen = output.split(/\s+/).filter(Boolean).length;
  const inLen = input.split(/\s+/).filter(Boolean).length;

  // relevance: how much of the question's content the answer actually covers
  const relevance = inT.size === 0 ? 3 : 5 * Math.min(1, coverage / 0.8);

  // conciseness: length against an absolute band sized to the question, not a
  // raw ratio (a one-line question no longer forces every real answer to 1/5)
  const minWords = clamp(inLen * 3, 12, 40);
  const maxWords = clamp(inLen * 20, 60, 200);
  let conciseness;
  if (outLen < minWords) conciseness = 5 * (0.4 + 0.6 * (outLen / minWords));
  else if (outLen <= maxWords) conciseness = 5;
  else conciseness = 5 * clamp(1 - (outLen - maxWords) / maxWords, 0.2, 1);

  // accuracy: grounding + adequate length, minus hedging and meta-commentary
  const low = output.toLowerCase();
  const hedge = ["i don't know", 'i cannot', 'unsure', 'not sure', 'as an ai'];
  const meta = ['the user is asking', 'the user wants', 'i need to understand', 'to provide a structured', 'here are a few possibilities', 'could you clarify', 'what specific aspect'];
  let accuracy = 2.5 + 2 * coverage;
  if (outLen >= 12 && outLen <= 200) accuracy += 0.5;
  if (hedge.some((p) => low.includes(p))) accuracy -= 1.5;
  if (meta.some((p) => low.includes(p))) accuracy -= 1.5;
  accuracy = clamp(accuracy, 0, 5);

  const hasBullets = /^\s*[-*\u2022]|\d+\.\s/m.test(output);
  const hasSections = /^[A-Z][A-Za-z ]{3,}:\s*$/m.test(output);
  const hasParagraphs = output.split('\n\n').length >= 2;
  const hasNumbered = /\d+\.\s/.test(output);
  const structure = [hasBullets, hasSections, hasParagraphs, hasNumbered].filter(Boolean).length;
  const format = Math.min(5, structure + 1);

  // weights sum to 1 over 0-5 criteria, scaled x4 so the total really is /20
  const totalRaw = 4 * (relevance * W.relevance + accuracy * W.accuracy + conciseness * W.conciseness + format * W.format_compliance);
  const failed = Boolean(item.error_code);
  const score = failed ? null : {
    criteria: {
      relevance: Math.round(relevance * 100) / 100,
      accuracy: Math.round(accuracy * 100) / 100,
      conciseness: Math.round(conciseness * 100) / 100,
      format_compliance: format,
    },
    total: Math.round(totalRaw * 100) / 100,
    total_raw: Math.round(totalRaw * 1000000) / 1000000,
    max_total: 20,
    breakdown: {
      relevance: shared.length + ' of ' + inT.size + ' question terms covered',
      accuracy: coverage.toFixed(2) + ' grounding' + (meta.some((p) => low.includes(p)) ? ', penalised for meta-commentary' : '') + (hedge.some((p) => low.includes(p)) ? ', penalised for hedging' : ''),
      conciseness: outLen + ' words (target ' + minWords + '-' + maxWords + ' for a ' + inLen + '-word question)',
      format_compliance: 'structure detected: ' + [hasBullets ? 'bullets' : '', hasSections ? 'sections' : '', hasParagraphs ? 'paragraphs' : '', hasNumbered ? 'numbered list' : ''].filter(Boolean).join(', '),
    },
  };
  return { json: { ...item, status: failed ? 'failed' : 'ok', score } };
});
