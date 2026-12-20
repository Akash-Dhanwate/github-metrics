import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"
import RepoInsights from "../components/ui/RepoInsights"
import ContributionGraph from "../components/dashboard/ContributionGraph"
import type { Repository } from "../lib/types"

const { apiGet } = vi.hoisted(() => ({ apiGet: vi.fn() }))
vi.mock("@/lib/api", () => ({ apiGet }))
afterEach(() => { cleanup(); apiGet.mockReset() })
const repos: Repository[] = ["alpha", "beta"].map(name => ({ name, stars: 1, forks: 0, url: `https://github.com/test/${name}` }))

describe("repository details", () => {
  it("loads initial details and ignores an older selection's response", async () => {
    let resolveAlpha!: (repo: Repository) => void
    apiGet.mockImplementation((path: string) => path.endsWith("alpha")
      ? new Promise(resolve => { resolveAlpha = resolve })
      : Promise.resolve({ ...repos[1], license: "MIT", size: 1024 }))
    render(<RepoInsights username="test" repositories={repos} />)
    await waitFor(() => expect(apiGet).toHaveBeenCalledWith("/repo/test/alpha", expect.any(Number)))
    fireEvent.click(screen.getByRole("button", { name: "beta" }))
    await screen.findByText("MIT")
    await act(async () => resolveAlpha({ ...repos[0], license: "Apache", size: 200 }))
    expect(screen.queryByText("Apache")).toBeNull()
    expect(screen.getByText("MIT")).toBeTruthy()
  })
  it("shows failures instead of claiming missing fields mean no license", async () => {
    apiGet.mockRejectedValue(new Error("GitHub unavailable"))
    render(<RepoInsights username="test" repositories={repos} />)
    expect(await screen.findByText("GitHub unavailable")).toBeTruthy()
    expect(screen.queryByText("No license reported")).toBeNull()
  })
})

it("shows contribution errors rather than a zero count", () => {
  render(<ContributionGraph data={null} loading={false} error="Quota exhausted" />)
  expect(screen.getByText("Quota exhausted")).toBeTruthy()
  expect(screen.queryByText("Total contributions")).toBeNull()
})

it("aligns a partial contribution week with the actual weekday", () => {
  render(<ContributionGraph loading={false} data={{ username: 'test', period_start: '2026-01-01', period_end: '2026-01-01', badges: [], calendar: {
    totalContributions: 3, weeks: [{ contributionDays: [{ date: '2026-01-01', contributionCount: 3 }] }],
  } }} />)
  const thursday = screen.getByRole('img', { name: '3 contributions on 2026-01-01' })
  expect(Array.from(thursday.parentElement!.children).indexOf(thursday)).toBe(4)
})
