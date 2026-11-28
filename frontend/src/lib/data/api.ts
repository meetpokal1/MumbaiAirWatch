import type {
  Manifest,
  KpiMetrics,
  EpisodeSummaryItem,
  DailyCompletenessDataset,
  EpisodeDetail,
} from '@/types'

// Cache container for static data
interface DataCache {
  manifest?: Manifest
  kpiMetrics?: KpiMetrics
  episodesSummary?: EpisodeSummaryItem[]
  dailyCompleteness?: DailyCompletenessDataset
  episodes: Map<string, EpisodeDetail>
}

const cache: DataCache = {
  episodes: new Map(),
}

// Ensure base URL ends with a single slash
const BASE_PATH = import.meta.env.BASE_URL.endsWith('/')
  ? import.meta.env.BASE_URL
  : `${import.meta.env.BASE_URL}/`

async function fetchJson<T>(relativePath: string): Promise<T> {
  const cleanPath = relativePath.startsWith('/') ? relativePath.slice(1) : relativePath
  const fullUrl = `${BASE_PATH}data/${cleanPath}`
  
  try {
    const res = await fetch(fullUrl)
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}: Failed to load asset from ${fullUrl}`)
    }
    return (await res.json()) as T
  } catch (err: any) {
    console.error(`[DataService] Error fetching ${fullUrl}:`, err)
    throw new Error(`Failed to load ${cleanPath}: ${err.message || 'Network error'}`)
  }
}

export async function getManifest(): Promise<Manifest> {
  if (!cache.manifest) {
    cache.manifest = await fetchJson<Manifest>('manifest.json')
  }
  return cache.manifest
}

export async function getKpiMetrics(): Promise<KpiMetrics> {
  if (!cache.kpiMetrics) {
    cache.kpiMetrics = await fetchJson<KpiMetrics>('kpi_metrics.json')
  }
  return cache.kpiMetrics
}

export async function getEpisodesSummary(): Promise<EpisodeSummaryItem[]> {
  if (!cache.episodesSummary) {
    cache.episodesSummary = await fetchJson<EpisodeSummaryItem[]>('episodes_summary.json')
  }
  return cache.episodesSummary
}

export async function getDailyCompleteness(): Promise<DailyCompletenessDataset> {
  if (!cache.dailyCompleteness) {
    cache.dailyCompleteness = await fetchJson<DailyCompletenessDataset>('daily_completeness.json')
  }
  return cache.dailyCompleteness
}

export async function getEpisodeDetail(episodeId: string): Promise<EpisodeDetail> {
  if (!cache.episodes.has(episodeId)) {
    const detail = await fetchJson<EpisodeDetail>(`episodes/${episodeId}.json`)
    cache.episodes.set(episodeId, detail)
  }
  return cache.episodes.get(episodeId)!
}
