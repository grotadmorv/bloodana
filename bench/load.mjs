import http from 'node:http'

const { requests, users, seconds } = JSON.parse(process.argv[2])
const agent = new http.Agent({ keepAlive: true, maxSockets: users * requests.length })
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

await refresh()
const times = [], end = performance.now() + seconds * 1000
let failed = 0, bytes = 0, reason = ''
const began = performance.now()
await Promise.all(Array.from({ length: users }, async () => {
  while (performance.now() < end) {
    const start = performance.now()
    try { bytes = await refresh(); times.push(performance.now() - start) } catch (error) { failed++; reason = error.message }
  }
}))
const took = (performance.now() - began) / 1000
times.sort((a, b) => a - b)
const at = (share) => +(times[Math.min(times.length - 1, Math.floor(times.length * share))] ?? NaN).toFixed(1)
console.log(JSON.stringify({ per_second: +(times.length / took).toFixed(1), refreshes: times.length, p50: at(.5), p95: at(.95), p99: at(.99), failed, reason, kb: +(bytes / 1024).toFixed(1) }))
agent.destroy()
