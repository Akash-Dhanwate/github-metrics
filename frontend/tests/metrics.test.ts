import { describe, expect, it } from "vitest"
import { languageDistribution, normalizeUsername, parseHistory, safeExternalUrl, toCsv, topLanguage } from "../lib/metrics"

describe("metric and input correctness", () => {
  it("ranks by frequency instead of insertion order", () => {
    expect(topLanguage({ JavaScript: 1, Python: 9 })).toBe("Python")
    expect(topLanguage({})).toBe("N/A")
  })
  it("preserves the entire language distribution", () => {
    const input = Object.fromEntries(Array.from({ length: 10 }, (_, i) => [`Language${i}`, i + 1]))
    const result = languageDistribution(input)
    expect(result.at(-1)?.name).toBe("Other")
    expect(result.reduce((n, row) => n + row.value, 0)).toBe(55)
  })
  it("normalizes valid usernames and rejects URL injection", () => {
    expect(normalizeUsername(" @Octocat ")).toBe("octocat")
    for (const name of ["a/b", "a?x=1", "a--b", "-abc", "a".repeat(40)]) expect(() => normalizeUsername(name)).toThrow()
  })
  it("tolerates malformed storage and removes invalid entries", () => {
    expect(parseHistory('{}')).toEqual([])
    expect(parseHistory('broken')).toEqual([])
    expect(parseHistory('["Octocat", 5, "a/b", "octocat"]')).toEqual(["octocat"])
  })
  it("only links to web addresses", () => {
    expect(safeExternalUrl("example.com")).toBe("https://example.com/")
    expect(safeExternalUrl("javascript://alert(1)")).toBeUndefined()
  })
  it("quotes CSV and prevents formula interpretation", () => {
    expect(toCsv([["a,b", 'a"b', "=SUM(A1)", 3]])).toBe('"a,b","a""b","\'=SUM(A1)","3"')
  })
})
