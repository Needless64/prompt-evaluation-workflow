const scoreOutput = (output, inputText) => {
  const stop = new Set(["the","a","an","and","or","but","if","then","else","when","at","from","by","for","with","about","into","through","during","before","after","above","below","to","of","in","is","are","was","were","be","been","being","have","has","had","having","do","does","did","doing","i","you","he","she","it","we","they","what","which","who","whom","this","that","these","those","am","can","could","should","would","may","might","must","shall"]);
  const tok = (t) => new Set((t||"").toLowerCase().match(/[a-zA-Z0-9']+/g) || []);
  const outT = tok(output).filter(x => !stop.has(x));
  const inT = tok(inputText).filter(x => !stop.has(x));
  let relevance = 3;
  if (inT.size) { const o = [...outT].filter(x => inT.has(x)).length / Math.max(inT.size,1); relevance = Math.min(5, Math.round(o*5)) || 3; }
  const inLen = inputText.split(" ").length || 1;
  const outLen = output.split(" ").length || 0;
  let conciseness = 3;
  if (inLen > 0) { const r = outLen/inLen; conciseness = (r>=0.5&&r<=2.0)?5:(r<0.5?Math.max(1,Math.round(r*10)):Math.max(1,5-Math.round(r-2.0))); }
  const hasBullets = /^\s*[-*•]|\d+\.\s/.test(output);
  const hasSections = /^[A-Z][A-Za-z ]{3,}:\s*$/m.test(output);
  const hasParagraphs = output.split("\n\n").length >= 2;
  const hasNumbered = /\d+\.\s/.test(output);
  const struct = [hasBullets,hasSections,hasParagraphs,hasNumbered].filter(Boolean).length;
  const formatCompliance = Math.min(5,Math.max(1,struct+1));
  let accuracy = 3;
  const low = output.toLowerCase();
  if (low.includes("i don't know")||low.includes("i cannot")||low.includes("unsure")||low.includes("not sure")) accuracy -= 1;
  const inK = tok(inputText).filter(x => !stop.has(x));
  if (inK.size) { const h = [...tok(low)].filter(x => inK.has(x)).length / Math.max(inK.size,1); accuracy += Math.round(h*2); }
  if (outLen>=20&&outLen<=200) accuracy += 1;
  accuracy = Math.min(5,Math.max(0,accuracy));
  const w = {relevance:0.3,accuracy:0.4,conciseness:0.2,format_compliance:0.1};
  const total = Math.round((relevance*w.relevance+accuracy*w.accuracy+conciseness*w.conciseness+formatCompliance*w.format_compliance)*100)/100;
  return {criteria:{relevance,accuracy,conciseness,format_compliance},total,20,breakdown:{relevance:`${[...outT].filter(x=>inT.has(x)).length} shared content words`,accuracy:"heuristic plausibility check",conciseness:`${outLen} words vs ${inLen} input words`,format_compliance:"structure detected: "+[hasBullets?"bullets":"",hasSections?"sections":"",hasParagraphs?"paragraphs":"",hasNumbered?"numbered list":""].filter(Boolean).join(", ")||"plain text"}};
};