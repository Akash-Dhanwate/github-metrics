"use client"

import { Activity, CalendarDays } from "lucide-react"
import StatsCard from "@/components/ui/StatsCard"
import type { ContributionDay, ContributionWeek, ContributionsResponse } from "@/lib/types"

export default function ContributionGraph({ data, loading, error }: { data: ContributionsResponse | null; loading: boolean; error?: string | null }) {
  if (loading) {
    return (
      <section className="rounded-lg border border-[#30363d] bg-[#161b22] p-5">
        <div className="animate-pulse space-y-5">
          <div className="h-5 w-44 rounded bg-[#21262d]" />
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="h-24 rounded bg-[#21262d]" />
            <div className="h-24 rounded bg-[#21262d]" />
          </div>
          <div className="h-36 rounded bg-[#21262d]" />
        </div>
      </section>
    )
  }

  const contributionData = data?.calendar

  if (!contributionData) {
    return (
      <section className="rounded-lg border border-[#30363d] bg-[#161b22] p-5">
        <h2 className="font-semibold text-[#e6edf3]">Contribution Activity</h2>
        <p className="mt-2 text-sm text-[#8b949e]">{error || "No contribution data available."}</p>
      </section>
    )
  }

  const days = ["", "Mon", "", "Wed", "", "Fri", ""]

  return (
    <section className="rounded-lg border border-[#30363d] bg-[#161b22] p-5">
      <div className="flex flex-col gap-5">
        <div>
          <h2 className="text-lg font-semibold text-[#e6edf3]">Contribution Activity</h2>
          <p className="mt-1 text-sm text-[#8b949e]">{data?.period_start} to {data?.period_end} · GitHub-reported contributions, not just commits.</p>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <StatsCard title="Total contributions" value={contributionData.totalContributions} icon={Activity} />
          <StatsCard title="Period" value={`${data?.period_start} – ${data?.period_end}`} icon={CalendarDays} />
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs text-[#8b949e]">
          <span>Less</span>
          <span className="h-3.5 w-3.5 rounded-sm bg-[#21262d]" />
          <span className="h-3.5 w-3.5 rounded-sm bg-[#0e4429]" />
          <span className="h-3.5 w-3.5 rounded-sm bg-[#006d32]" />
          <span className="h-3.5 w-3.5 rounded-sm bg-[#26a641]" />
          <span className="h-3.5 w-3.5 rounded-sm bg-[#39d353]" />
          <span>More</span>
        </div>

        <div className="overflow-x-auto pb-2">
          <div className="inline-flex gap-1">
            <div className="mr-2 flex flex-col gap-1 pt-0.5">
              {days.map((day, index) => (
                <div key={`${day}-${index}`} className="h-3.5 text-[10px] leading-none text-[#8b949e]">
                  {day}
                </div>
              ))}
            </div>

            {contributionData.weeks.map((week: ContributionWeek, index: number) => (
              <div key={index} className="flex flex-col gap-1">
                {Array.from({ length: 7 }, (_, weekday) => week.contributionDays.find(day => new Date(`${day.date}T00:00:00Z`).getUTCDay() === weekday)).map((day: ContributionDay | undefined, weekday) => {
                  if (!day) return <div key={`empty-${weekday}`} aria-hidden="true" className="h-3.5 w-3.5" />
                  const count = day.contributionCount
                  let color = "bg-[#21262d]"
                  if (count > 0) color = "bg-[#0e4429]"
                  if (count > 5) color = "bg-[#006d32]"
                  if (count > 10) color = "bg-[#26a641]"
                  if (count > 20) color = "bg-[#39d353]"

                  return (
                    <div
                      key={day.date}
                      role="img"
                      tabIndex={0}
                      aria-label={`${count} contributions on ${day.date}`}
                      title={`${count} contributions on ${day.date}`}
                      className={`h-3.5 w-3.5 rounded-sm ${color} transition hover:ring-2 hover:ring-[#58a6ff]`}
                    />
                  )
                })}
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
