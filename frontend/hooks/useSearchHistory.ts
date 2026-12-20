"use client"

import { useMemo, useSyncExternalStore } from "react"
import { parseHistory } from "@/lib/metrics"

const key = "searchHistory"
function subscribe(notify: () => void) {
  window.addEventListener("storage", notify)
  window.addEventListener("search-history-updated", notify)
  return () => {
    window.removeEventListener("storage", notify)
    window.removeEventListener("search-history-updated", notify)
  }
}
function snapshot() {
  try { return localStorage.getItem(key) } catch { return null }
}
const serverSnapshot = () => null

export function useSearchHistory() {
  const saved = useSyncExternalStore(subscribe, snapshot, serverSnapshot)
  const history = useMemo(() => parseHistory(saved), [saved])
  function remember(username: string) {
    try {
      const next = [username, ...parseHistory(snapshot()).filter(value => value !== username)].slice(0, 5)
      localStorage.setItem(key, JSON.stringify(next))
      window.dispatchEvent(new Event("search-history-updated"))
    } catch { /* Storage is optional; navigation must still succeed. */ }
  }
  return { history, remember }
}
