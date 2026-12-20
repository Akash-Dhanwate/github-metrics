"use client"

import { Download, Printer } from "lucide-react"
import type { GithubProfile } from "@/lib/types"
import { toCsv } from "@/lib/metrics"

export default function ExportStats({ data }: { data: GithubProfile }) {
  function download(content: string, extension: string, type: string) {
    const url = URL.createObjectURL(new Blob([content], { type }))
    const link = document.createElement("a")
    link.href = url
    link.download = `${data.username}-github-stats.${extension}`
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  function csv() {
    download(toCsv([
      ["metric", "value"], ["username", data.username], ["assembled_at", data.fetched_at],
      ["repositories_analyzed", data.repositories_analyzed], ["original_repositories", data.original_repositories],
      ["forked_repositories", data.forked_repositories], ["archived_repositories", data.archived_repositories],
      ["total_stars", data.total_stars], ["total_forks", data.total_forks],
      ["top_primary_language_original_repos", data.top_language],
      ...Object.entries(data.languages).map(([language, count]) => [`primary_language_repository_count:${language}`, count]),
      ...data.metric_notes.map(note => ["methodology", note]),
    ]), "csv", "text/csv;charset=utf-8")
  }
  const style = "inline-flex items-center justify-center gap-2 rounded-md border border-[#30363d] bg-[#21262d] px-4 py-2 text-sm font-semibold text-white hover:bg-[#30363d]"
  return (
    <div className="flex flex-wrap gap-3 print:hidden">
      <button onClick={() => download(JSON.stringify(data, null, 2), "json", "application/json")} className={style}><Download className="h-4 w-4" />JSON</button>
      <button onClick={csv} className={style}><Download className="h-4 w-4" />CSV</button>
      <button onClick={() => window.print()} className={style}><Printer className="h-4 w-4" />Print / save PDF</button>
    </div>
  )
}
