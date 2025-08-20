function parseChartRequest(prompt) {
  const lowerPrompt = prompt.toLowerCase();
  console.log('Lower prompt:', lowerPrompt);
  
  // Detect time period
  let period = 'ltm'; // default to LTM
  if (lowerPrompt.includes('historical') || lowerPrompt.includes('history')) {
    period = 'historical';
  } else if (lowerPrompt.includes('quarterly') || lowerPrompt.includes('quarter')) {
    period = 'quarterly';
  } else if (lowerPrompt.includes('annual') || lowerPrompt.includes('yearly')) {
    period = 'annual';
  } else if (lowerPrompt.match(/\d+\s*year/)) {
    // If mentions number of years, treat as annual historical
    period = 'annual';
    console.log('Matched year pattern!');
  }
  
  console.log('Detected period:', period);
  return period;
}

// Test
const prompt = 'AAPL last 10 year revenue bar chart';
const result = parseChartRequest(prompt);
console.log('Final result:', result);
