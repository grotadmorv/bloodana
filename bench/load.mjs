import http from 'node:http'

const { requests, users, seconds, trace, every = 0 } = JSON.parse(process.argv[2])
const agent = new http.Agent({ keepAlive: true, maxSockets: users * Math.min(6, requests.length) })
const send = ({ url, method = 'GET', headers = {}, body }) => new Promise((resolve, reject) => {
  const call = http.request(url, { method, headers, agent }, (answer) => {
    let size = 0
    answer.on('data', (part) => { size += part.length })
    answer.on('end', () => answer.statusCode === 200 ? resolve(size) : reject(new Error(`${url}: ${answer.statusCode}`)))
  })
  call.on('error', reject)
  call.end(body)
})
const refresh = async () => (await Promise.all(requests.map(send))).reduce((a, b) => a + b, 0)
const rest = (until) => until > performance.now() ? new Promise((done) => setTimeout(done, until - performance.now())) : null

await refresh()
const times = [], points = [], end = performance.now() + seconds * 1000
let failed = 0, bytes = 0, reason = ''
const began = performance.now()
await Promise.all(Array.from({ length: users }, async (_, number) => {
  let next = began + every * number / users
  await rest(next)
  while (performance.now() < end) {
    const start = performance.now()
    next = Math.max(next + every, start)
    try { bytes = await refresh(); times.push(performance.now() - start); points.push([+((start - began) / 1000).toFixed(3), Math.round(performance.now() - start)]) } catch (error) { failed++; reason = error.message }
    await rest(Math.min(next, end))
  }
}))
const took = (performance.now() - began) / 1000
times.sort((a, b) => a - b)
const at = (share) => +(times[Math.min(times.length - 1, Math.floor(times.length * share))] ?? NaN).toFixed(1)
console.log(JSON.stringify({ per_second: +(times.length / took).toFixed(1), refreshes: times.length, p50: at(.5), p95: at(.95), p99: at(.99), failed, reason, kb: +(bytes / 1024).toFixed(1), ...(trace && { trace: points }) }))
agent.destroy()
