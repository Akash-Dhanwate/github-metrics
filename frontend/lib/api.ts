const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "")
const CACHE_TTL_MS = 60_000
const MAX_CACHE_ITEMS = 50

type CacheEntry<T> = { expiresAt: number; promise?: Promise<T>; value?: T }
const getCache = new Map<string, CacheEntry<unknown>>()

export async function apiGet<T>(path: string, ttlMs = CACHE_TTL_MS): Promise<T> {
  const cached = getCache.get(path) as CacheEntry<T> | undefined
  if (cached?.promise) return cached.promise
  if (cached && cached.expiresAt > Date.now() && cached.value !== undefined) return cached.value

  const entry: CacheEntry<T> = { expiresAt: 0 }
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 90_000)
  const promise = (async () => {
    try {
      const response = await fetch(`${API_URL}${path}`, { signal: controller.signal })
      const body = await response.json().catch(() => null)
      if (!response.ok) {
        throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${response.status}). Please retry.`)
      }
      if (!body || typeof body !== "object" || "error" in body) {
        throw new Error("The server returned an invalid response.")
      }
      if (path.startsWith("/github_analytics/")) {
        const counts = ["followers", "following", "public_repos", "total_stars", "total_forks", "repositories_analyzed", "original_repositories", "forked_repositories", "archived_repositories", "unclassified_repositories"]
        if (typeof body.username !== "string" || typeof body.avatar_url !== "string"
          || typeof body.profile_url !== "string" || typeof body.fetched_at !== "string"
          || Number.isNaN(Date.parse(body.fetched_at))
          || counts.some(key => !Number.isInteger(body[key]) || body[key] < 0)
          || !body.languages || typeof body.languages !== "object" || Array.isArray(body.languages)
          || Object.values(body.languages).some(value => !Number.isInteger(value) || Number(value) < 0)
          || !(body.top_language === null || typeof body.top_language === "string")
          || !Array.isArray(body.top_repositories) || !Array.isArray(body.metric_notes)) {
          throw new Error("The server returned incomplete profile data. Please retry.")
        }
      }
      return body as T
    } catch (error) {
      if (controller.signal.aborted) throw new Error("The request timed out. Please retry.")
      if (error instanceof TypeError) throw new Error("Cannot reach the analytics server. Please retry.")
      throw error
    } finally { clearTimeout(timeout) }
  })()
  entry.promise = promise
  getCache.set(path, entry)
  while (getCache.size > MAX_CACHE_ITEMS) getCache.delete(getCache.keys().next().value!)
  try {
    const value = await promise
    if (getCache.get(path) === entry) getCache.set(path, { value, expiresAt: Date.now() + ttlMs })
    return value
  } catch (error) {
    if (getCache.get(path) === entry) getCache.delete(path)
    throw error
  }
}
