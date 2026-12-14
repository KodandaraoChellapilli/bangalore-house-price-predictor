const fallbackKnowledge: Array<{ pattern: RegExp; response: string }> = [
  {
    pattern: /rental yield/i,
    response:
      'Rental yield = annual rent / property price x 100. In Bangalore, gross yields often sit around 3% to 5% depending on micro-location, demand, and tenant profile.',
  },
  {
    pattern: /roi|return on investment/i,
    response:
      'For property ROI, combine rental cash flow + appreciation. Compare this against loan cost, maintenance, vacancy, and opportunity cost before deciding.',
  },
  {
    pattern: /emi/i,
    response:
      'EMI is your fixed monthly loan payment. It includes principal + interest. A common safety rule is to keep total EMIs under 35% to 40% of monthly net income.',
  },
  {
    pattern: /whitefield/i,
    response:
      'Whitefield remains one of Bangalore\'s strongest corridors due to tech employment, metro expansion, and rental demand. Micro-market and exact project quality still matter a lot.',
  },
  {
    pattern: /buy or rent/i,
    response:
      'Buy if you plan to stay long term and can comfortably handle down payment + EMI. Rent if flexibility matters more and ownership costs would stretch your finances.',
  },
]

const defaultFallback =
  'I can still help you with Bangalore real estate insights, but live AI is currently limited. Share your budget, preferred area, and timeline, and I will suggest practical options.'

const fallbackOpeners = [
  'Great question.',
  'That is a smart thing to evaluate.',
  'Happy to help with that.',
  'Let us break this down simply.',
]

const pickFallbackOpener = (query: string) => {
  let hash = 0
  for (const char of query.toLowerCase()) {
    hash = (hash + char.charCodeAt(0)) % fallbackOpeners.length
  }
  return fallbackOpeners[hash]
}

const buildFallbackResponse = (query: string) => {
  const matched = fallbackKnowledge.find((item) => item.pattern.test(query))
  if (matched) {
    return `${pickFallbackOpener(query)} ${matched.response}`
  }
  return `${pickFallbackOpener(query)} ${defaultFallback}`
}

export const getAssistantReply = async (query: string): Promise<{ reply: string; mode: string }> => {
  // Keep client-side assistant keyless to avoid exposing secrets.
  // If needed, route this through a secure backend proxy in production.
  return { reply: buildFallbackResponse(query), mode: 'fallback' }
}
