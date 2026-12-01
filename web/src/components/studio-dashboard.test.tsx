import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { StudioHome, StudioJob } from '../api'
import { mmss, shortVoice, slotText, stepState, Studio, styleStatus } from '../pages/Studio'

afterEach(() => vi.restoreAllMocks())

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

const JOB: StudioJob = {
  id: 'j1', topic: 'Cheap eats near UI', count: 3, style: 'listicle', status: 'running', step: 'render', created: 1795800000,
  finished: null, cost_usd: 0.01, error: '', trigger: 'schedule', progress: { scripts: 3, voiced: 3, rendered: 2, total: 3 },
}
const HOME: StudioHome = {
  stats: { ready: 1, posted_week: 1, made_week: 2, seconds_week: 151, days: ['Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Mon', 'Tue'].map((day, i) => ({ day, date: `2026-11-2${i}`, count: i === 6 ? 2 : 0 })) },
  jobs: [JOB],
  videos: [
    { id: 'j0/nasi', job_id: 'j0', name: 'nasi', title: 'Nasi padang under Rp15k', caption: 'Makan kenyang.', hashtags: ['#anakkos', '#fyp'],
      voice: 'id-ID-ArdiNeural', seconds: 22, style: 'pov', video: true, created: 1795800000, posted_at: null, error: '' },
    { id: 'j0/indomie', job_id: 'j0', name: 'indomie', title: '3 am indomie', caption: 'Rasa mana?', hashtags: [],
      voice: 'id-ID-GadisNeural', seconds: 19, style: 'pov', video: true, created: 1795800000, posted_at: 1795900000, error: '' },
  ],
  styles: [
    { id: 'listicle', name: 'Listicle', builtin: true, status: 'ready', examples: [] },
    { id: 'pov', name: 'POV', builtin: true, status: 'ready', examples: [] },
    { id: 'kos', name: 'Kos tours', builtin: false, status: 'waiting', examples: [{ id: 'ex-1', status: 'waiting', error: '', seconds: null }] },
  ],
  schedule: { tz: 'Asia/Jakarta', slots: [{ days: [0, 3], time: '09:00', count: 3, topic: '', style: 'pov' }] },
  busy: 'j1',
}

function mockApi(calls: { url: string; method: string; body?: any }[]) {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input), method = init?.method ?? 'GET'
    let body: any
    try { body = init?.body ? JSON.parse(String(init.body)) : undefined } catch { body = init?.body }
    calls.push({ url, method, body })
    if (url === '/api/studio') return json(HOME)
    if (url === '/api/studio/jobs') return json({ ...JOB, id: 'j2', status: 'queued' }, 201)
    if (url.startsWith('/api/studio/styles/kos/learn')) return json({ ...HOME.styles[2], status: 'queued', guide: '' })
    if (url.startsWith('/api/studio/styles/kos')) return json({ ...HOME.styles[2], guide: '# Kos\n- Length: 20 s' })
    return json({})
  })
}

const renderPage = () => render(<MemoryRouter><Studio /></MemoryRouter>)

describe('studio dashboard', () => {
  it('formats times, voices, slots and job steps', () => {
    expect(mmss(151)).toBe('2:31')
    expect(mmss(null)).toBe('0:00')
    expect(shortVoice('id-ID-ArdiNeural')).toBe('id-ID-Ardi')
    expect(slotText(HOME.schedule.slots[0])).toBe('Mon, Thu 09:00 · 3 videos')
    expect(stepState(JOB, 'scripts')).toEqual({ look: 'done', text: '3/3' })
    expect(stepState(JOB, 'render')).toEqual({ look: 'now', text: '2/3' })
    expect(stepState(JOB, 'cards').look).toBe('todo')
    expect(stepState({ ...JOB, status: 'done', step: '' }, 'cards').look).toBe('done')
    expect(styleStatus(HOME.styles[2])).toBe('ready to read')
  })

  it('shows stats, the running job, ready videos with their voice, and the schedule', async () => {
    const calls: { url: string; method: string; body?: any }[] = []
    mockApi(calls)
    renderPage()
    expect(await screen.findByText('Nasi padang under Rp15k')).toBeInTheDocument()
    const stats = screen.getByRole('region', { name: 'This week' })
    expect(within(stats).getByText('2:31')).toBeInTheDocument()
    expect(within(stats).getByRole('img', { name: /Tue 2/ })).toBeInTheDocument()
    const job = screen.getByRole('region', { name: 'Job: Cheap eats near UI' })
    expect(within(job).getByText(/Render 2\/3/)).toBeInTheDocument()
    expect(screen.getByText('id-ID-Ardi')).toBeInTheDocument()
    expect(screen.queryByText('3 am indomie')).not.toBeInTheDocument()   // posted: not in Ready
    expect(screen.getByText(/Mon, Thu 09:00 · 3 videos \(Asia\/Jakarta\)/)).toBeInTheDocument()
    await userEvent.click(within(job).getByRole('button', { name: 'Stop' }))
    expect(calls.some((c) => c.url === '/api/studio/jobs/j1/stop' && c.method === 'POST')).toBe(true)
  })

  it('makes videos from a topic, count and style', async () => {
    const calls: { url: string; method: string; body?: any }[] = []
    mockApi(calls)
    renderPage()
    await screen.findByText('Nasi padang under Rp15k')
    const make = screen.getByRole('button', { name: 'Make' })
    expect(make).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Topic'), 'kos murah dekat UI')
    await userEvent.click(screen.getByRole('button', { name: 'Fewer' }))
    await userEvent.selectOptions(screen.getByRole('combobox'), 'pov')
    await userEvent.click(make)
    expect(calls.find((c) => c.url === '/api/studio/jobs')?.body).toEqual({ topic: 'kos murah dekat UI', count: 2, style: 'pov' })
  })

  it('opens a learned style, shows its guide and asks to write the guide', async () => {
    const calls: { url: string; method: string; body?: any }[] = []
    mockApi(calls)
    renderPage()
    await userEvent.click(await screen.findByRole('button', { name: /Kos tours/ }))
    expect(await screen.findByText(/- Length: 20 s/)).toBeInTheDocument()
    expect(screen.getByLabelText('TikTok link')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Write the guide' }))
    expect(calls.some((c) => c.url === '/api/studio/styles/kos/learn' && c.method === 'POST')).toBe(true)
  })
})
