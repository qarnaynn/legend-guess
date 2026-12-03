const ALLOWED: [string, RegExp][] = [
  ['POST', /^auth\/(register|login|logout|forgot|reset)$/],
  ['GET', /^auth\/me$/],
  ['POST', /^account\/(username|password)$/],
  ['POST', /^games$/],
  ['GET', /^games\/(current|[a-f0-9]{32})$/],
  ['POST', /^games\/[a-f0-9]{32}\/(ask|guess|hint)$/],
  ['GET', /^leaderboard$/],
  ['GET', /^setup$/],
  ['POST', /^setup\/(test-key|test-email|save)$/],
]

export default defineEventHandler((event) => {
  const path = getRouterParam(event, 'path') || ''
  const method = event.method.toUpperCase()
  if (!ALLOWED.some(([verb, pattern]) => verb === method && pattern.test(path))) {
    throw createError({ statusCode: 404, statusMessage: 'Not found' })
  }
  const query = getRequestURL(event).search
  return proxyRequest(event, `${useRuntimeConfig().apiUrl}/api/${path}${query}`)
})
