import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { reduceAll } from '../state/reducer'
import type { RunEvent } from '../state/types'
import { ApprovalCard, MediaStrip } from './RunParts'

afterEach(() => vi.restoreAllMocks())
const base = { run_id: 'r', t: 1 }
const ev = (seq: number, type: string, more: Record<string, unknown> = {}) => ({ ...base, seq, type, ...more }) as unknown as RunEvent

describe('media and ask-you stops (M12)', () => {
  it('groups images a worker writes into one thread item and skips text files', () => {
    const r = reduceAll([
      ev(1, 'run_started', { task: 'x', title: 'x' }),
      ev(2, 'file_written', { agent: 'designer', path: 'characters/a.png' }),
      ev(3, 'file_written', { agent: 'designer', path: 'characters/b.png' }),
      ev(4, 'file_written', { agent: 'designer', path: 'characters/a.png' }),
      ev(5, 'file_written', { agent: 'designer', path: 'notes.md' }),
      ev(6, 'file_written', { agent: 'builder', path: 'videos/v.mp4' }),
    ], 'r')
    const media = r.thread.filter((i) => i.kind === 'media')
    expect(media).toEqual([
      { kind: 'media', seq: 2, agent: 'designer', paths: ['characters/a.png', 'characters/b.png'] },
      { kind: 'media', seq: 6, agent: 'builder', paths: ['videos/v.mp4'] },
    ])
  })

  it('shows thumbnails that open the file viewer', () => {
    render(<MemoryRouter><MediaStrip runId="r" agent="designer" paths={['characters/a.png', 'videos/v.mp4']} /></MemoryRouter>)
    expect(screen.getByText(/made 2 images/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open characters/a.png' })).toHaveAttribute('href', '/runs/r/files/characters/a.png')
  })

  it('asks you with the question and pictures, and sends Go', async () => {
    const r = reduceAll([
      ev(1, 'run_started', { task: 'x', title: 'x' }),
      ev(2, 'approval_requested', { approval_id: 'ap_1', agent: 'orchestrator', tool: 'ask_user', catalog_id: 'you', preview: '',
        question: 'Pick a story. I recommend #1.', files: ['ideas/1.png'], recommendation: '#1' }),
    ], 'r')
    expect(r.announcements.at(-1)?.text).toBe('The orchestrator asks you: Pick a story. I recommend #1.')
    const calls: string[] = []
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => { calls.push(String(input)); return new Response('{}', { headers: { 'content-type': 'application/json' } }) })
    render(<MemoryRouter><ApprovalCard ap={r.approvals.ap_1} run={r} /></MemoryRouter>)
    expect(screen.getByRole('group', { name: /asks you: Pick a story/ })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open ideas/1.png' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Go' }))
    expect(calls.some((u) => u.includes('/approvals/ap_1') || u.includes('ap_1'))).toBe(true)
  })
})
