export interface Repository {
  name: string
  owner?: string | null
  url: string
  description?: string | null
  language?: string | null
  stars: number
  forks: number
  avatar?: string | null
  size?: number
  license?: string | null
  open_issues?: number
}

export interface GithubProfile {
  avatar_url: string
  name?: string | null
  username: string
  followers: number
  following: number
  public_repos: number
  profile_url: string
  bio?: string | null
  company?: string | null
  location?: string | null
  blog?: string | null
  total_stars: number
  total_forks: number
  languages: Record<string, number>
  top_language: string | null
  top_repositories: Repository[]
  repositories_analyzed: number
  original_repositories: number
  forked_repositories: number
  archived_repositories: number
  unclassified_repositories: number
  fetched_at: string
  metric_notes: string[]
}

export interface Badge { icon: string; name: string; desc?: string }
export interface TrendingUser { username: string; avatar: string; profile_url: string }
export interface ContributionDay { date: string; contributionCount: number }
export interface ContributionWeek { contributionDays: ContributionDay[] }
export interface ContributionCalendar { totalContributions: number; weeks: ContributionWeek[] }
export interface ContributionsResponse {
  username: string
  calendar: ContributionCalendar
  period_start: string
  period_end: string
  badges: Badge[]
}
