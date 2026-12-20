export function normalizeUsername(value: string): string {
  const username = value.trim().replace(/^@/, "").toLowerCase()
  if (!/^[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?$/.test(username) || username.includes("--")) {
    throw new Error("Enter a valid GitHub username (1–39 letters, digits or single hyphens).")
  }
  return username
}

export function topLanguage(languages: Record<string, number>): string {
  return Object.entries(languages).sort(([a, x], [b, y]) => y - x || a.localeCompare(b))[0]?.[0] || "N/A"
}

export function languageDistribution(languages: Record<string, number>) {
  const entries = Object.entries(languages).sort(([a, x], [b, y]) => y - x || a.localeCompare(b))
  const visible = entries.slice(0, 7).map(([name, value]) => ({ name, value }))
  const other = entries.slice(7).reduce((sum, [, count]) => sum + count, 0)
  if (other) visible.push({ name: "Other", value: other })
  return visible
}

export function safeExternalUrl(value: string | null | undefined): string | undefined {
  if (!value) return undefined
  try {
    const url = new URL(value.includes("://") ? value : `https://${value}`)
    return ["https:", "http:"].includes(url.protocol) ? url.href : undefined
  } catch { return undefined }
}

export function parseHistory(saved: string | null): string[] {
  try {
    const value: unknown = JSON.parse(saved || "[]")
    if (!Array.isArray(value)) return []
    return [...new Set(value.filter((item): item is string => typeof item === "string")
      .flatMap(item => { try { return [normalizeUsername(item)] } catch { return [] } }))].slice(0, 5)
  } catch { return [] }
}

export function toCsv(rows: (string | number | null | undefined)[][]): string {
  return rows.map(row => row.map(value => {
    let text = String(value ?? "")
    // Prevent exported user-controlled text from being interpreted as a spreadsheet formula.
    if (typeof value === "string" && /^[\s]*[=+@-]/.test(text)) text = `'${text}`
    return `"${text.replaceAll('"', '""')}"`
  }).join(",")).join("\r\n")
}
