import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { afterEach, expect, it, vi } from "vitest"
import SearchBar from "../components/ui/SearchBar"
import ComparePage from "../app/compare/page"
import type { GithubProfile } from "../lib/types"

const { apiGet, push } = vi.hoisted(() => ({ apiGet: vi.fn(), push: vi.fn() }))
vi.mock("@/lib/api", () => ({ apiGet }))
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }))
afterEach(() => { cleanup(); apiGet.mockReset(); push.mockReset(); localStorage.clear() })

function profile(username: string): GithubProfile {
  return { username, avatar_url: 'https://example.com/avatar', profile_url: `https://github.com/${username}`,
    followers: 0, following: 0, public_repos: 0, total_stars: 0, total_forks: 0, languages: {},
    top_language: null, top_repositories: [], repositories_analyzed: 0, original_repositories: 0,
    forked_repositories: 0, archived_repositories: 0, unclassified_repositories: 0,
    fetched_at: '2026-01-01T00:00:00Z', metric_notes: [] }
}

it("navigates after a successful search even when history cannot be saved", async () => {
  apiGet.mockResolvedValue({ username: 'octocat' })
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('Storage blocked') })
  render(<SearchBar />)
  fireEvent.change(screen.getByLabelText('GitHub username'), { target: { value: '@Octocat' } })
  fireEvent.click(screen.getByRole('button', { name: 'Analyze' }))
  await waitFor(() => expect(push).toHaveBeenCalledWith('/dashboard/octocat'))
})

it("keeps comparison loading states independent", async () => {
  const resolve: Record<string, (value: GithubProfile) => void> = {}
  apiGet.mockImplementation((path: string) => new Promise(done => { resolve[path] = done }))
  render(<ComparePage />)
  fireEvent.change(screen.getByLabelText('First user'), { target: { value: 'alpha' } })
  fireEvent.change(screen.getByLabelText('Second user'), { target: { value: 'beta' } })
  const buttons = screen.getAllByRole('button', { name: 'Load' }) as HTMLButtonElement[]
  fireEvent.click(buttons[0])
  fireEvent.click(buttons[1])
  expect(buttons[0].disabled).toBe(true)
  expect(buttons[1].disabled).toBe(true)
  await act(async () => resolve['/github_analytics/beta'](profile('beta')))
  expect(buttons[0].disabled).toBe(true)
  expect(buttons[1].disabled).toBe(false)
  await act(async () => resolve['/github_analytics/alpha'](profile('alpha')))
  expect(buttons[0].disabled).toBe(false)
})
