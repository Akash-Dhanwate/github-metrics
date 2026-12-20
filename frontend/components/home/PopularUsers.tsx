"use client"

import Image from "next/image"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Users } from "lucide-react"
import { apiGet } from "@/lib/api"
import type { TrendingUser } from "@/lib/types"

export default function PopularUsers() {
  const router = useRouter()
  const [users, setUsers] = useState<TrendingUser[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false

    async function fetchTrending() {
      try {
        const data = await apiGet<{ users?: TrendingUser[] }>("/trending/users", 5 * 60_000)
        if (!cancelled) setUsers(data.users || [])
      } catch (err) {
        console.error(err)
        if (!cancelled) { setUsers([]); setError(err instanceof Error ? err.message : "Popular accounts unavailable") }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    fetchTrending()

    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section className="rounded-lg border border-[#30363d] bg-[#161b22] p-5">
      <div className="mb-4 flex items-center gap-2">
        <Users className="h-5 w-5 text-[#3fb950]" />
        <h2 className="text-lg font-semibold text-[#e6edf3]">Popular accounts</h2>
      </div>
      {loading ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((item) => (
            <div key={item} className="h-20 animate-pulse rounded-lg bg-[#21262d]" />
          ))}
        </div>
      ) : error ? <p role="status" className="text-sm text-[#8b949e]">{error}</p> : users.length === 0 ? <p className="text-sm text-[#8b949e]">No matching accounts.</p> : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {users.map((user) => (
            <button
              key={user.username}
              onClick={() => router.push(`/dashboard/${user.username}`)}
              className="rounded-lg border border-[#30363d] bg-[#0d1117] p-4 text-left transition hover:border-[#58a6ff] hover:bg-[#161b22]"
            >
              <div className="flex items-center gap-3">
                <Image unoptimized width={40} height={40} src={user.avatar} alt={user.username} className="h-10 w-10 rounded-full border border-[#30363d] object-cover" />
                <div className="min-w-0">
                  <p className="truncate font-semibold text-[#e6edf3]">@{user.username}</p>
                  <p className="truncate text-xs text-[#8b949e]">Popular by follower count</p>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </section>
  )
}
