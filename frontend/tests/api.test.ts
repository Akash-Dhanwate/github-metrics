import { afterEach, expect, it, vi } from "vitest"
import { apiGet } from "../lib/api"
afterEach(() => { vi.unstubAllGlobals() })

it("deduplicates requests and reports backend failure details", async () => {
  const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ total: 42 }), { status: 200 }))
  vi.stubGlobal("fetch", fetcher)
  const values = await Promise.all([apiGet('/test/dedup'), apiGet('/test/dedup')])
  expect(values).toEqual([{ total: 42 }, { total: 42 }])
  expect(fetcher).toHaveBeenCalledTimes(1)
  fetcher.mockImplementation(() => Promise.resolve(new Response(JSON.stringify({ detail: "GitHub quota reached" }), { status: 429 })))
  await expect(apiGet('/test/error')).rejects.toThrow("GitHub quota reached")
  await expect(apiGet('/test/error')).rejects.toThrow("GitHub quota reached")
  expect(fetcher).toHaveBeenCalledTimes(3)
})

it("rejects incomplete success responses instead of rendering false zero totals", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ username: "test" }), { status: 200 })))
  await expect(apiGet('/github_analytics/test')).rejects.toThrow("incomplete profile data")
})
