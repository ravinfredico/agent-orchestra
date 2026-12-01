import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, STUDIO_CHANGED, type StudioHome, type StudioJob, type StudioSlot, type StudioStyle, type StudioVideo } from '../api'
import { MenuButton } from '../components/Shell'
import { postText } from './TeamStudio'

type Filter = 'ready' | 'posted' | 'all'
const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const STEPS: { key: 'scripts' | 'voice' | 'render' | 'cards'; label: string }[] = [
  { key: 'scripts', label: 'Scripts' }, { key: 'voice', label: 'Voice' }, { key: 'render', label: 'Render' }, { key: 'cards', label: 'Cards' },
]
const ACTIVE = new Set(['queued', 'running'])

export const mmss = (s: number | null | undefined) => {
  const t = Math.round(s ?? 0)
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`
}
const day = (t: number) => new Date(t * 1000).toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' })
/** "id-ID-ArdiNeural" -> "id-ID-Ardi" */
export const shortVoice = (v: string) => v.replace(/Neural$/, '')

/** How far a job got, step by step: done, now, or not yet. */
export function stepState(job: StudioJob, step: (typeof STEPS)[number]['key']): { look: 'done' | 'now' | 'todo'; text: string } {
  const p = job.progress, order = STEPS.map((s) => s.key)
  const at = job.status === 'done' ? 4 : job.step ? order.indexOf(job.step) : (p.scripts ? 1 : 0)
  const i = order.indexOf(step)
  const count = step === 'scripts' ? `${p.scripts}/${job.count}` : step === 'voice' ? `${p.voiced}/${p.total}` : step === 'render' ? `${p.rendered}/${p.total}` : ''
  const look = i < at ? 'done' : i === at && job.status === 'running' ? 'now' : 'todo'
  return { look, text: count }
}

/** M11 Studio dashboard (DESIGN.md T5, canvas M11-Studio-Dashboard): make videos from a topic in a style. */
export function Studio() {
  const [home, setHome] = useState<StudioHome | null>(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState<Filter>('ready')
  const [copied, setCopied] = useState('')
  const [openStyle, setOpenStyle] = useState<string | null>(null)

  const load = useCallback(() => api.studioHome().then((h) => { setHome(h); setError('') }).catch((e) => setError((e as Error).message)), [])
  useEffect(() => { load() }, [load])
  useEffect(() => { document.title = 'Studio · ChaCha PA' }, [])
  const busy = !!home && (home.jobs.some((j) => ACTIVE.has(j.status)) || home.styles.some((s) => s.status === 'queued' || s.status === 'learning'))
  useEffect(() => {
    const id = window.setInterval(load, busy ? 2000 : 15000)
    return () => window.clearInterval(id)
  }, [busy, load])
  const changed = () => { load(); window.dispatchEvent(new Event(STUDIO_CHANGED)) }
  const act = async (fn: () => Promise<unknown>) => { try { await fn(); changed() } catch (e) { setError((e as Error).message) } }

  const videos = home?.videos ?? []
  const ready = videos.filter((v) => v.video && !v.posted_at)
  const posted = videos.filter((v) => v.posted_at)
  const shown = filter === 'ready' ? ready : filter === 'posted' ? posted : videos
  const live = home?.jobs.filter((j) => ACTIVE.has(j.status) || ['failed', 'interrupted'].includes(j.status)).slice(0, 3) ?? []
  const slots = home?.schedule.slots ?? []
  const copy = async (v: StudioVideo) => {
    try { await navigator.clipboard.writeText(postText(v)); setCopied(v.id) } catch { setError('Copy failed. Select the caption and copy it by hand.') }
  }

  return (
    <div className="studio-page">
      <header className="run-header">
        <MenuButton />
        <h1>Studio</h1>
        {slots[0] && <span className="muted studio-sched">{slotText(slots[0])}</span>}
        <span className="studio-note muted">You post by hand. Nothing is uploaded.</span>
      </header>
      <div className="studio-body">
        {error && <p className="form-error" role="alert">{error}</p>}
        <MakeBox styles={home?.styles ?? []} onMake={(t, n, s) => act(() => api.makeVideos(t, n, s))} />

        {home && <Stats home={home} />}

        {live.map((j) => (
          <section key={j.id} className={`job-row job-${j.status}`} aria-label={`Job: ${j.topic}`}>
            <div className="job-what">
              <b>{j.topic}</b>
              <span className="muted">{j.status === 'queued' ? 'Waiting for the one before it' : j.status === 'running' ? `Started ${time(j.created)} · ${j.trigger === 'schedule' ? 'scheduled' : 'you asked'}` : j.error}</span>
            </div>
            <ol className="job-steps" aria-label="Steps">
              {STEPS.map((s) => {
                const st = stepState(j, s.key)
                return <li key={s.key} className={`job-step job-step-${st.look}`}><span className={`dot ${st.look === 'done' ? 'dot-pass' : st.look === 'now' ? 'dot-check' : 'dot-border'}`} aria-hidden />{s.label} {st.text}<span className="visually-hidden">{st.look === 'done' ? ', done' : st.look === 'now' ? ', working' : ''}</span></li>
              })}
            </ol>
            {ACTIVE.has(j.status)
              ? <button type="button" className="btn btn-sm" onClick={() => act(() => api.stopJob(j.id))}>Stop</button>
              : <button type="button" className="btn btn-sm btn-primary" onClick={() => act(() => api.retryJob(j.id))}>Retry</button>}
          </section>
        ))}

        <div className="connectors" role="group" aria-label="Show">
          <button type="button" className="chip" aria-pressed={filter === 'ready'} onClick={() => setFilter('ready')}>Ready · {ready.length}</button>
          <button type="button" className="chip" aria-pressed={filter === 'posted'} onClick={() => setFilter('posted')}>Posted · {posted.length}</button>
          <button type="button" className="chip" aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>All · {videos.length}</button>
        </div>
        {home && videos.length === 0 && (
          <div className="studio-empty">
            <b>No videos yet</b>
            <span className="muted">Type a topic above and press Make. Three videos take a few minutes on a small server and cost one cheap Claude call.</span>
          </div>
        )}
        {videos.length > 0 && shown.length === 0 && <p className="muted">{filter === 'posted' ? 'Nothing marked posted yet.' : 'Everything is posted.'}</p>}
        <ul className="studio-grid">
          {shown.map((v) => {
            const url = `/api/studio/videos/${v.job_id}/${encodeURIComponent(v.name)}.mp4`
            return (
              <li key={v.id} className="studio-card">
                <div className="studio-top">
                  {v.video
                    ? <video className="studio-video" src={url} controls preload="metadata" playsInline aria-label={`${v.title}, video`} />
                    : <div className="studio-video studio-video-missing"><span>No video</span><small>{v.error || 'not rendered yet'}</small></div>}
                  <div className="studio-text">
                    <b>{v.title}</b>
                    <span className="muted studio-when">{v.seconds ? `${mmss(v.seconds)} · ` : ''}{day(v.created)}{v.posted_at ? ` · posted ${day(v.posted_at)}` : ''}</span>
                    <span className="voice-chip">{shortVoice(v.voice)}</span>
                    {v.caption && <p>{v.caption}</p>}
                    {v.hashtags.length > 0 && <span className="muted">{v.hashtags.join(' ')}</span>}
                  </div>
                </div>
                <div className="studio-actions">
                  <button type="button" className="btn btn-sm" onClick={() => copy(v)} aria-live="polite">{copied === v.id ? 'Copied' : 'Copy caption'}</button>
                  {v.video && <a className="btn btn-sm" href={url} download={`${v.name}.mp4`}>Download</a>}
                  {v.posted_at
                    ? <button type="button" className="btn btn-sm btn-ghost" onClick={() => act(() => api.studioPosted(v.job_id, v.name, false))}>Undo posted</button>
                    : v.video && <button type="button" className="btn btn-sm btn-primary" onClick={() => act(() => api.studioPosted(v.job_id, v.name, true))}>Mark posted</button>}
                </div>
              </li>
            )
          })}
        </ul>

        {home && <StylesPanel styles={home.styles} open={openStyle} setOpen={setOpenStyle} onChange={changed} onError={setError} />}
        {home && <ScheduleBox schedule={home.schedule} styles={home.styles} onSaved={changed} onError={setError} />}
      </div>
    </div>
  )
}

const time = (t: number) => new Date(t * 1000).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
export const slotText = (s: StudioSlot) => `${s.days.map((d) => DAYS[d]).join(', ')} ${s.time} · ${s.count} video${s.count === 1 ? '' : 's'}`

function MakeBox({ styles, onMake }: { styles: StudioStyle[]; onMake: (topic: string, count: number, style: string) => Promise<void> }) {
  const [topic, setTopic] = useState('')
  const [count, setCount] = useState(3)
  const [style, setStyle] = useState('listicle')
  const [sending, setSending] = useState(false)
  const usable = styles.filter((s) => s.status === 'ready')
  const go = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!topic.trim() || sending) return
    setSending(true)
    try { await onMake(topic.trim(), count, style); setTopic('') } finally { setSending(false) }
  }
  return (
    <form className="make-box" onSubmit={go} aria-label="Make videos">
      <label className="make-topic">
        <span className="visually-hidden">Topic</span>
        <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Make videos about…" maxLength={300} />
      </label>
      <div className="make-row">
        <span className="chip make-count" role="group" aria-label="How many videos">
          <button type="button" aria-label="Fewer" onClick={() => setCount((c) => Math.max(1, c - 1))} disabled={count <= 1}>−</button>
          <span aria-live="polite">{count} video{count === 1 ? '' : 's'}</span>
          <button type="button" aria-label="More" onClick={() => setCount((c) => Math.min(6, c + 1))} disabled={count >= 6}>+</button>
        </span>
        <label className="chip make-style">
          <span>Style:</span>
          <select value={style} onChange={(e) => setStyle(e.target.value)}>
            {usable.map((s) => <option key={s.id} value={s.id}>{s.name}{s.builtin ? '' : ` · ${s.examples.length} example${s.examples.length === 1 ? '' : 's'}`}</option>)}
          </select>
        </label>
        <span className="chip make-fixed">Voice: picked per script</span>
        <span className="muted make-cost">1 cheap Claude call for scripts · voice and render are free</span>
        <button type="submit" className="btn btn-primary" disabled={!topic.trim() || sending}>{sending ? 'Starting…' : 'Make'}</button>
      </div>
    </form>
  )
}

function Stats({ home }: { home: StudioHome }) {
  const s = home.stats
  const max = Math.max(1, ...s.days.map((d) => d.count))
  return (
    <section className="studio-stats" aria-label="This week">
      <div className="stat-tile"><b>{s.ready}</b><span>Ready to post</span></div>
      <div className="stat-tile"><b>{s.posted_week}</b><span>Posted this week</span></div>
      <div className="stat-tile"><b>{s.made_week}</b><span>Made this week</span></div>
      <div className="stat-tile"><b>{mmss(s.seconds_week)}</b><span>Minutes rendered</span></div>
      <div className="stat-tile stat-week" role="img" aria-label={`Videos made per day, last 7 days: ${s.days.map((d) => `${d.day} ${d.count}`).join(', ')}`}>
        <div className="week-bars" aria-hidden>
          {s.days.map((d) => <span key={d.date} className={`week-bar${d.count ? ' week-bar-on' : ''}`} style={{ height: d.count ? `${Math.max(8, (d.count / max) * 40)}px` : '3px' }} title={`${d.day}: ${d.count}`} />)}
        </div>
        <div className="week-days" aria-hidden>{s.days.map((d) => <span key={d.date}>{d.day[0]}</span>)}</div>
      </div>
    </section>
  )
}

function StylesPanel({ styles, open, setOpen, onChange, onError }: {
  styles: StudioStyle[]; open: string | null; setOpen: (id: string | null) => void; onChange: () => void; onError: (m: string) => void
}) {
  const [name, setName] = useState('')
  const mine = styles.filter((s) => !s.builtin)
  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return
    try { const s = await api.newStyle(name.trim()); setName(''); setOpen(s.id); onChange() } catch (err) { onError((err as Error).message) }
  }
  return (
    <section className="styles-panel" aria-labelledby="styles-h">
      <h2 id="styles-h" className="studio-h">Styles from examples</h2>
      <p className="muted studio-hint">Upload 1 to 3 videos you like. Each is read once: ffmpeg finds the cuts, a small local model writes the transcript, and one cheap Claude call writes a guide. It copies structure and pacing, never words, audio or footage. Built-in: {styles.filter((s) => s.builtin).map((s) => s.name).join(' · ')}.</p>
      <div className="style-list">
        {mine.map((s) => (
          <button key={s.id} type="button" className="chip" aria-expanded={open === s.id} onClick={() => setOpen(open === s.id ? null : s.id)}>
            {s.name}<span className="muted"> · {styleStatus(s)}</span>
          </button>
        ))}
        <form onSubmit={create} className="style-new">
          <label><span className="visually-hidden">New style name</span><input value={name} onChange={(e) => setName(e.target.value)} placeholder="New style, e.g. Kos room tours" maxLength={60} /></label>
          <button type="submit" className="btn btn-sm" disabled={!name.trim()}>Add style</button>
        </form>
      </div>
      {open && mine.some((s) => s.id === open) && <StyleEditor id={open} summary={mine.find((s) => s.id === open)!} onChange={onChange} onError={onError} />}
    </section>
  )
}

export const styleStatus = (s: StudioStyle) => ({
  ready: 'ready', empty: 'add an example', waiting: 'ready to read', queued: 'waiting', learning: 'reading…', failed: 'failed',
} as Record<string, string>)[s.status] ?? s.status

function StyleEditor({ id, summary, onChange, onError }: { id: string; summary: StudioStyle; onChange: () => void; onError: (m: string) => void }) {
  const [style, setStyle] = useState<StudioStyle | null>(null)
  const [link, setLink] = useState('')
  const [editing, setEditing] = useState<string | null>(null)
  const [working, setWorking] = useState('')
  const file = useRef<HTMLInputElement>(null)
  const status = summary.status
  useEffect(() => { api.studioStyle(id).then(setStyle).catch((e) => onError((e as Error).message)) }, [id, status, summary.examples.length, onError])
  const run = async (what: string, fn: () => Promise<StudioStyle>) => {
    setWorking(what)
    try { setStyle(await fn()); onChange() } catch (e) { onError((e as Error).message) } finally { setWorking('') }
  }
  if (!style) return null
  const full = style.examples.length >= 3
  return (
    <div className="style-editor">
      <div className="style-examples">
        <b>{style.name}</b>
        <ul className="example-tiles" aria-label="Example videos">
          {style.examples.map((e, i) => (
            <li key={e.id} className={`example-tile example-${e.status}`}>
              <span>Example {i + 1}</span>
              <small>{e.seconds ? mmss(e.seconds) : e.status === 'failed' ? 'unreadable' : e.status}</small>
              <button type="button" className="btn btn-sm btn-ghost" aria-label={`Remove example ${i + 1}`} onClick={() => run('remove', () => api.removeExample(id, e.id))}>Remove</button>
            </li>
          ))}
        </ul>
        {!full && (
          <div className="example-add">
            <input ref={file} type="file" accept="video/mp4,video/quicktime,video/webm" className="visually-hidden" id={`up-${id}`}
              onChange={(e) => { const f = e.target.files?.[0]; if (f) run('upload', () => api.uploadExample(id, f)); e.target.value = '' }} />
            <label htmlFor={`up-${id}`} className="btn btn-sm">{working === 'upload' ? 'Uploading…' : 'Upload mp4'}</label>
            <form className="example-link" onSubmit={(e) => { e.preventDefault(); if (link.trim()) run('link', () => api.exampleFromLink(id, link.trim())).then(() => setLink('')) }}>
              <label><span className="visually-hidden">TikTok link</span><input value={link} onChange={(e) => setLink(e.target.value)} placeholder="or paste a TikTok link" /></label>
              <button type="submit" className="btn btn-sm" disabled={!link.trim() || working === 'link'}>{working === 'link' ? 'Getting it…' : 'Add'}</button>
            </form>
          </div>
        )}
        {style.error && <p className="form-error" role="alert">{style.error}</p>}
        {style.examples.some((e) => e.status === 'waiting') && (
          <button type="button" className="btn btn-sm btn-primary" disabled={status === 'queued' || status === 'learning'} onClick={() => run('learn', () => api.learnStyle(id))}>
            {status === 'queued' || status === 'learning' ? 'Reading the examples…' : 'Write the guide'}
          </button>
        )}
      </div>
      <div className="style-guide">
        <span className="studio-h-sm">The guide it follows (style.md)</span>
        {editing === null
          ? <>
              <pre className="guide-text">{style.guide || 'No guide yet. Add an example and press "Write the guide", or write one yourself.'}</pre>
              <button type="button" className="btn btn-sm" onClick={() => setEditing(style.guide || '# ' + style.name + '\n- Length: \n- Hook: \n- Beats: \n- Pace: \n- Captions: \n- Voice: \n- Ending: ')}>Edit guide</button>
            </>
          : <>
              <label><span className="visually-hidden">Style guide</span><textarea className="guide-edit" value={editing} onChange={(e) => setEditing(e.target.value)} rows={9} /></label>
              <div className="studio-actions-row">
                <button type="button" className="btn btn-sm btn-primary" onClick={() => run('guide', () => api.saveGuide(id, editing)).then(() => setEditing(null))}>Save guide</button>
                <button type="button" className="btn btn-sm btn-ghost" onClick={() => setEditing(null)}>Cancel</button>
              </div>
            </>}
      </div>
    </div>
  )
}

function ScheduleBox({ schedule, styles, onSaved, onError }: {
  schedule: StudioHome['schedule']; styles: StudioStyle[]; onSaved: () => void; onError: (m: string) => void
}) {
  const [editing, setEditing] = useState(false)
  const [tz, setTz] = useState(schedule.tz === 'UTC' ? Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC' : schedule.tz)
  const [slots, setSlots] = useState<StudioSlot[]>(schedule.slots)
  const set = (i: number, patch: Partial<StudioSlot>) => setSlots((xs) => xs.map((s, j) => (j === i ? { ...s, ...patch } : s)))
  const save = async () => {
    try { await api.saveSchedule(tz, slots); setEditing(false); onSaved() } catch (e) { onError((e as Error).message) }
  }
  return (
    <section className="schedule-box" aria-labelledby="sched-h">
      <h2 id="sched-h" className="studio-h">Schedule</h2>
      {!editing && (
        <div className="sched-row">
          <span>{schedule.slots.length ? schedule.slots.map(slotText).join(' · ') + ` (${schedule.tz})` : 'No schedule. Videos are made only when you press Make.'}</span>
          <button type="button" className="btn btn-sm" onClick={() => { setSlots(schedule.slots); setEditing(true) }}>Edit</button>
        </div>
      )}
      {editing && (
        <div className="sched-edit">
          <label className="field-inline">Time zone <input value={tz} onChange={(e) => setTz(e.target.value)} /></label>
          {slots.map((s, i) => (
            <fieldset key={i} className="sched-slot">
              <legend className="visually-hidden">Slot {i + 1}</legend>
              <div className="sched-days" role="group" aria-label="Days">
                {DAYS.map((d, k) => <button key={d} type="button" className="chip" aria-pressed={s.days.includes(k)} onClick={() => set(i, { days: s.days.includes(k) ? s.days.filter((x) => x !== k) : [...s.days, k].sort() })}>{d}</button>)}
              </div>
              <label className="field-inline">Time <input type="time" value={s.time} onChange={(e) => set(i, { time: e.target.value })} /></label>
              <label className="field-inline">Videos <input type="number" min={1} max={6} value={s.count} onChange={(e) => set(i, { count: Number(e.target.value) })} /></label>
              <label className="field-inline">Style <select value={s.style} onChange={(e) => set(i, { style: e.target.value })}>{styles.filter((x) => x.status === 'ready').map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
              <label className="field-inline sched-topic">Topic <input value={s.topic} onChange={(e) => set(i, { topic: e.target.value })} placeholder="empty: new angles on recent videos" /></label>
              <button type="button" className="btn btn-sm btn-ghost" onClick={() => setSlots((xs) => xs.filter((_, j) => j !== i))}>Remove</button>
            </fieldset>
          ))}
          <div className="studio-actions-row">
            {slots.length < 6 && <button type="button" className="btn btn-sm" onClick={() => setSlots((xs) => [...xs, { days: [0, 3], time: '09:00', count: 3, topic: '', style: 'listicle' }])}>+ Add a time</button>}
            <button type="button" className="btn btn-sm btn-primary" onClick={save}>Save schedule</button>
            <button type="button" className="btn btn-sm btn-ghost" onClick={() => setEditing(false)}>Cancel</button>
          </div>
          <p className="muted studio-hint">Each slot spends one cheap Claude call. Leave it off when you don't need videos.</p>
        </div>
      )}
      <p className="muted studio-hint">Team videos stay in each team's Studio tab. <Link to="/teams/new">Make a video team</Link> for research-heavy work.</p>
    </section>
  )
}
