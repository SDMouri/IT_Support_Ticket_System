import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import {
  BarChart3,
  ChevronRight,
  CircleUserRound,
  LayoutDashboard,
  LogOut,
  Plus,
  Search,
  Settings,
  Ticket,
  Users,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import './App.css'

type Role = 'Employee' | 'IT Support Agent' | 'Admin'

type Actor = {
  id: number
  username: string
  role: Role
  is_active: boolean
}

type TicketDTO = {
  id: number
  ticket_key: string
  title: string
  description: string
  category_name: string
  priority: 'Low' | 'Medium' | 'High' | 'Critical'
  status: string
  created_by_username: string
  assigned_to_username: string | null
  updated_at: string
}

type CategoryDTO = {
  id: number
  name: string
  is_active: boolean
}

type TicketDetailDTO = {
  ticket: TicketDTO & {
    category_id: number
    resolution_note: string | null
    created_at: string
    closed_at: string | null
  }
  comments: Array<{
    id: number
    author_username: string
    body: string
    is_internal: boolean
    created_at: string
  }>
  history: Array<{
    id: number
    changed_by_username: string
    field_name: string
    old_value: string | null
    new_value: string | null
    changed_at: string
  }>
}

type ClassificationSuggestion = { category: string; rationale: string }
type PrioritySuggestion = { priority: TicketDTO['priority']; rationale: string }
type TicketPage = 'dashboard' | 'tickets' | 'users' | 'categories'

type DashboardDTO = {
  total: number
  by_status: Record<string, number>
  by_priority: Record<string, number>
}

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('mouridesk_token')
  return fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  }).then(async (response) => {
    const data = await response.json().catch(() => ({}))
    if (!response.ok) throw new Error(data.detail || 'Request failed')
    return data as T
  })
}

function Login({ onLogin }: { onLogin: (actor: Actor) => void }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const result = await api<{ access_token: string; actor: Actor }>('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      })
      localStorage.setItem('mouridesk_token', result.access_token)
      localStorage.setItem('mouridesk_actor', JSON.stringify(result.actor))
      onLogin(result.actor)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login-shell">
      <section className="login-brand">
        <div className="brand-mark"><span>M</span></div>
        <div>
          <strong>MOURI TECH</strong>
          <small>IT Service Desk</small>
        </div>
      </section>
      <section className="login-card">
        <div className="login-card-head">
          <p>Welcome to MouriDesk</p>
          <h1>Sign in to continue</h1>
        </div>
        <form onSubmit={submit}>
          <label>Username
            <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Enter username" required />
          </label>
          <label>Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter password" required />
          </label>
          {error && <div className="error-banner">{error}</div>}
          <button className="primary-button" disabled={loading} type="submit">
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  )
}

function StatusBadge({ status }: { status: string }) {
  const key = status.toLowerCase().replaceAll(' ', '-')
  return <span className={`status-badge ${key}`}>{status}</span>
}

function PriorityBadge({ priority }: { priority: string }) {
  return <span className={`priority-badge ${priority.toLowerCase()}`}>{priority}</span>
}

function AppShell({ actor, onLogout }: { actor: Actor; onLogout: () => void }) {
  const [page, setPage] = useState<TicketPage>('dashboard')
  const [dashboard, setDashboard] = useState<DashboardDTO | null>(null)
  const [tickets, setTickets] = useState<TicketDTO[]>([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [showTicketForm, setShowTicketForm] = useState(false)
  const [selectedTicketId, setSelectedTicketId] = useState<number | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDashboard() {
      try {
        const [summary, ticketData] = await Promise.all([
          api<DashboardDTO>('/api/dashboard', { signal: controller.signal }),
          api<{ items: TicketDTO[]; total: number }>('/api/tickets', { signal: controller.signal }),
        ])
        setDashboard(summary)
        setTickets(ticketData.items)
        setError('')
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Failed to load data')
        }
      }
    }

    void loadDashboard()
    return () => controller.abort()
  }, [refreshKey])

  const filteredTickets = useMemo(() => {
    const needle = search.trim().toLowerCase()
    if (!needle) return tickets
    return tickets.filter((ticket) =>
      [ticket.ticket_key, ticket.title, ticket.category_name, ticket.status]
        .some((value) => value.toLowerCase().includes(needle)),
    )
  }, [search, tickets])

  const statusData = dashboard
    ? Object.entries(dashboard.by_status).map(([name, value]) => ({ name, value }))
    : []
  const priorityData = dashboard
    ? Object.entries(dashboard.by_priority).map(([name, value]) => ({ name, value }))
    : []
  const pieColors = ['#5a6ff4', '#22a06b', '#f59e0b', '#ef4444', '#8b5cf6', '#64748b', '#14b8a6']

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="wordmark">
          <div className="brand-mark"><span>M</span></div>
          <div><strong>MouriDesk</strong><small>MOURI TECH</small></div>
        </div>
        <nav>
          <button className={page === 'dashboard' ? 'active' : ''} onClick={() => setPage('dashboard')}>
            <LayoutDashboard size={18} /> Dashboard
          </button>
          <button className={page === 'tickets' ? 'active' : ''} onClick={() => setPage('tickets')}>
            <Ticket size={18} /> Tickets
          </button>
          {actor.role === 'Admin' && (
            <>
              <button className={page === 'users' ? 'active' : ''} onClick={() => setPage('users')}>
                <Users size={18} /> Users
              </button>
              <button className={page === 'categories' ? 'active' : ''} onClick={() => setPage('categories')}>
                <Settings size={18} /> Categories
              </button>
            </>
          )}
        </nav>
        <div className="sidebar-user">
          <CircleUserRound size={34} />
          <div><strong>{actor.username}</strong><small>{actor.role}</small></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <p>MouriDesk / {page}</p>
            <h1>{page === 'dashboard' ? `Good to see you, ${actor.username}` : page[0].toUpperCase() + page.slice(1)}</h1>
          </div>
          <button className="logout-button" onClick={onLogout}><LogOut size={17} /> Logout</button>
        </header>

        {error && (page === 'dashboard' || page === 'tickets') && (
          <div className="error-banner">{error}</div>
        )}

        {page === 'dashboard' && (
          <DashboardView
            actor={actor}
            dashboard={dashboard}
            statusData={statusData}
            priorityData={priorityData}
            pieColors={pieColors}
            tickets={tickets}
          />
        )}

        {page === 'tickets' && (
          selectedTicketId !== null ? (
            <TicketDetailView
              ticketId={selectedTicketId}
              actor={actor}
              onBack={() => setSelectedTicketId(null)}
              onUpdated={() => setRefreshKey((value) => value + 1)}
            />
          ) : (
            <>
              {showTicketForm && actor.role !== 'IT Support Agent' && (
                <TicketCreateForm
                  onCancel={() => setShowTicketForm(false)}
                  onCreated={(created) => {
                    setShowTicketForm(false)
                    setSelectedTicketId(created.id)
                    setRefreshKey((value) => value + 1)
                  }}
                />
              )}
              <section className="content-card">
                <div className="content-toolbar">
                  <div className="search-box"><Search size={17} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search tickets" /></div>
                  {actor.role !== 'IT Support Agent' && (
                    <button className="primary-button compact" onClick={() => setShowTicketForm((open) => !open)}>
                      <Plus size={16} /> {showTicketForm ? 'Close form' : 'New ticket'}
                    </button>
                  )}
                </div>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>Ticket</th><th>Category</th><th>Priority</th><th>Status</th><th>Updated</th><th /></tr></thead>
                    <tbody>
                      {filteredTickets.map((ticket) => (
                        <tr key={ticket.id}>
                          <td>
                            <button className="ticket-open-button" onClick={() => setSelectedTicketId(ticket.id)}>
                              <strong>{ticket.ticket_key}</strong><span>{ticket.title}</span>
                            </button>
                          </td>
                          <td>{ticket.category_name}</td>
                          <td><PriorityBadge priority={ticket.priority} /></td>
                          <td><StatusBadge status={ticket.status} /></td>
                          <td>{new Date(ticket.updated_at).toLocaleDateString()}</td>
                          <td><button className="icon-button" aria-label={`Open ${ticket.ticket_key}`} onClick={() => setSelectedTicketId(ticket.id)}><ChevronRight size={17} /></button></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {filteredTickets.length === 0 && <p className="empty-state">No matching tickets found.</p>}
                </div>
              </section>
            </>
          )
        )}

        {page === 'users' && <AdminPlaceholder title="User administration" actor={actor} endpoint="/api/users" />}
        {page === 'categories' && <AdminPlaceholder title="Category administration" actor={actor} endpoint="/api/categories" />}
      </main>
    </div>
  )
}

function DashboardView({
  actor,
  dashboard,
  statusData,
  priorityData,
  pieColors,
  tickets,
}: {
  actor: Actor
  dashboard: DashboardDTO | null
  statusData: { name: string; value: number }[]
  priorityData: { name: string; value: number }[]
  pieColors: string[]
  tickets: TicketDTO[]
}) {
  return (
    <div className="dashboard">
      <div className="metric-grid">
        <article className="metric-card"><div className="metric-icon blue"><Ticket size={20} /></div><div><span>Total tickets</span><strong>{dashboard?.total ?? 0}</strong></div></article>
        <article className="metric-card"><div className="metric-icon amber"><BarChart3 size={20} /></div><div><span>Open</span><strong>{dashboard?.by_status.Open ?? 0}</strong></div></article>
        <article className="metric-card"><div className="metric-icon green"><Settings size={20} /></div><div><span>In progress</span><strong>{dashboard?.by_status['In Progress'] ?? 0}</strong></div></article>
        <article className="metric-card"><div className="metric-icon purple"><CircleUserRound size={20} /></div><div><span>Role scope</span><strong>{actor.role === 'Employee' ? 'Mine' : 'Team'}</strong></div></article>
      </div>

      <div className="chart-grid">
        <article className="chart-card">
          <div className="card-title"><div><span>Ticket distribution</span><h2>By status</h2></div></div>
          <div className="chart-body">
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={statusData} dataKey="value" nameKey="name" innerRadius={58} outerRadius={88} paddingAngle={2}>
                  {statusData.map((_, index) => <Cell key={index} fill={pieColors[index % pieColors.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </article>
        <article className="chart-card">
          <div className="card-title"><div><span>Workload</span><h2>By priority</h2></div></div>
          <div className="chart-body">
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={priorityData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#5a6ff4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      </div>

      <article className="content-card recent-card">
        <div className="card-title"><div><span>Latest activity</span><h2>Recent tickets</h2></div></div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Ticket</th><th>Priority</th><th>Status</th><th>Assignee</th></tr></thead>
            <tbody>
              {tickets.slice(0, 5).map((ticket) => (
                <tr key={ticket.id}>
                  <td><strong>{ticket.ticket_key}</strong><span>{ticket.title}</span></td>
                  <td><PriorityBadge priority={ticket.priority} /></td>
                  <td><StatusBadge status={ticket.status} /></td>
                  <td>{ticket.assigned_to_username || 'Unassigned'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </div>
  )
}

function TicketCreateForm({
  onCancel,
  onCreated,
}: {
  onCancel: () => void
  onCreated: (ticket: TicketDTO) => void
}) {
  const [categories, setCategories] = useState<CategoryDTO[]>([])
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [categoryId, setCategoryId] = useState<number | ''>('')
  const [priority, setPriority] = useState<TicketDTO['priority']>('Medium')
  const [categorySuggestion, setCategorySuggestion] = useState<ClassificationSuggestion | null>(null)
  const [prioritySuggestion, setPrioritySuggestion] = useState<PrioritySuggestion | null>(null)
  const [busy, setBusy] = useState<'category' | 'priority' | 'submit' | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    api<CategoryDTO[]>('/api/categories', { signal: controller.signal })
      .then((items) => {
        const active = items.filter((item) => item.is_active)
        setCategories(active)
        if (active.length > 0) setCategoryId(active[0].id)
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Could not load ticket categories.')
        }
      })
    return () => controller.abort()
  }, [])

  const draftReady = title.trim().length >= 5 && description.trim().length >= 10

  async function getSuggestion(kind: 'category' | 'priority') {
    if (!draftReady) {
      setError('Enter a title of at least 5 characters and a description of at least 10 characters first.')
      return
    }
    setBusy(kind)
    setError('')
    try {
      const params = new URLSearchParams({ title: title.trim(), description: description.trim() })
      if (kind === 'category') {
        setCategorySuggestion(await api<ClassificationSuggestion>(`/api/ai/classify?${params}`, { method: 'POST' }))
      } else {
        setPrioritySuggestion(await api<PrioritySuggestion>(`/api/ai/priority?${params}`, { method: 'POST' }))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI suggestion could not be generated.')
    } finally {
      setBusy(null)
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (categoryId === '') {
      setError('Choose an active category before creating the ticket.')
      return
    }
    setBusy('submit')
    setError('')
    try {
      const ticket = await api<TicketDTO>('/api/tickets', {
        method: 'POST',
        body: JSON.stringify({
          title: title.trim(),
          description: description.trim(),
          category_id: categoryId,
          priority,
        }),
      })
      onCreated(ticket)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ticket could not be created.')
    } finally {
      setBusy(null)
    }
  }

  return (
    <section className="content-card ticket-form-card">
      <div className="card-title"><div><span>Support request</span><h2>Create a ticket</h2></div></div>
      <form className="ticket-form" onSubmit={submit}>
        {error && <div className="error-banner">{error}</div>}
        <label>Title
          <input value={title} onChange={(event) => setTitle(event.target.value)} minLength={5} maxLength={150} required />
        </label>
        <label>Description
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} minLength={10} maxLength={5000} rows={5} required />
        </label>
        <div className="ticket-form-row">
          <label>Category
            <select value={categoryId} onChange={(event) => setCategoryId(Number(event.target.value))} required disabled={!categories.length}>
              {categories.length === 0 && <option value="">Loading categories...</option>}
              {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
            </select>
          </label>
          <label>Priority
            <select value={priority} onChange={(event) => setPriority(event.target.value as TicketDTO['priority'])}>
              {(['Low', 'Medium', 'High', 'Critical'] as const).map((value) => <option key={value}>{value}</option>)}
            </select>
          </label>
        </div>
        <div className="ticket-ai-tools">
          <button type="button" className="secondary-button" disabled={!draftReady || busy !== null} onClick={() => getSuggestion('category')}>
            {busy === 'category' ? 'Analyzing category...' : 'AI suggest category'}
          </button>
          <button type="button" className="secondary-button" disabled={!draftReady || busy !== null} onClick={() => getSuggestion('priority')}>
            {busy === 'priority' ? 'Analyzing priority...' : 'AI recommend priority'}
          </button>
        </div>
        {categorySuggestion && (
          <div className="suggestion-card">
            <p><strong>AI category suggestion:</strong> {categorySuggestion.category}</p>
            <p>{categorySuggestion.rationale}</p>
            <button type="button" className="text-button" onClick={() => {
              const match = categories.find((category) => category.name === categorySuggestion.category)
              if (match) setCategoryId(match.id)
            }}>Use category suggestion</button>
          </div>
        )}
        {prioritySuggestion && (
          <div className="suggestion-card">
            <p><strong>AI priority suggestion:</strong> {prioritySuggestion.priority}</p>
            <p>{prioritySuggestion.rationale}</p>
            <button type="button" className="text-button" onClick={() => setPriority(prioritySuggestion.priority)}>Use priority suggestion</button>
          </div>
        )}
        <p className="helper-text">AI suggestions are advisory. Review and choose whether to apply them.</p>
        <div className="form-actions">
          <button type="button" className="secondary-button" onClick={onCancel}>Cancel</button>
          <button type="submit" className="primary-button" disabled={busy !== null || !categories.length}>
            {busy === 'submit' ? 'Creating...' : 'Create ticket'}
          </button>
        </div>
      </form>
    </section>
  )
}

function TicketDetailView({
  ticketId,
  actor,
  onBack,
  onUpdated,
}: {
  ticketId: number
  actor: Actor
  onBack: () => void
  onUpdated: () => void
}) {
  const [detail, setDetail] = useState<TicketDetailDTO | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [aiBusy, setAiBusy] = useState<'summary' | 'triage' | 'reply' | null>(null)
  const [summary, setSummary] = useState('')
  const [classification, setClassification] = useState<ClassificationSuggestion | null>(null)
  const [priority, setPriority] = useState<PrioritySuggestion | null>(null)
  const [replyDraft, setReplyDraft] = useState('')
  const [comment, setComment] = useState('')
  const [isInternal, setIsInternal] = useState(false)
  const [savingComment, setSavingComment] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError('')
    api<TicketDetailDTO>(`/api/tickets/${ticketId}`, { signal: controller.signal })
      .then(setDetail)
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Could not load ticket details.')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [ticketId, reloadKey])

  async function analyze(action: 'summary' | 'triage' | 'reply') {
    if (!detail) return
    setAiBusy(action)
    setError('')
    try {
      if (action === 'summary') {
        const result = await api<{ summary: string }>(`/api/tickets/${ticketId}/ai/summarize`, { method: 'POST' })
        setSummary(result.summary)
      } else if (action === 'triage') {
        const params = new URLSearchParams({
          title: detail.ticket.title,
          description: detail.ticket.description,
          ticket_id: String(ticketId),
        })
        const [categoryResult, priorityResult] = await Promise.all([
          api<ClassificationSuggestion>(`/api/ai/classify?${params}`, { method: 'POST' }),
          api<PrioritySuggestion>(`/api/ai/priority?${params}`, { method: 'POST' }),
        ])
        setClassification(categoryResult)
        setPriority(priorityResult)
      } else {
        const result = await api<{ suggested_reply: string }>(`/api/tickets/${ticketId}/ai/suggest-response`, { method: 'POST' })
        setReplyDraft(result.suggested_reply)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI analysis could not be completed.')
    } finally {
      setAiBusy(null)
    }
  }

  async function applyCategorySuggestion() {
    if (!classification) return
    setError('')
    try {
      const categories = await api<CategoryDTO[]>('/api/categories')
      const category = categories.find((item) => item.is_active && item.name === classification.category)
      if (!category) throw new Error('The suggested category is no longer active.')
      await api(`/api/tickets/${ticketId}/category?category_id=${category.id}`, { method: 'PATCH' })
      setReloadKey((value) => value + 1)
      onUpdated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not apply the category.')
    }
  }

  async function applyPrioritySuggestion() {
    if (!priority) return
    setError('')
    try {
      const params = new URLSearchParams({ priority: priority.priority })
      await api(`/api/tickets/${ticketId}/priority?${params}`, { method: 'PATCH' })
      setReloadKey((value) => value + 1)
      onUpdated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not apply the priority.')
    }
  }

  async function postComment(body: string, internal: boolean) {
    if (!body.trim()) return
    setSavingComment(true)
    setError('')
    try {
      await api(`/api/tickets/${ticketId}/comments`, {
        method: 'POST',
        body: JSON.stringify({ body: body.trim(), is_internal: internal }),
      })
      setComment('')
      setReplyDraft('')
      setIsInternal(false)
      setReloadKey((value) => value + 1)
      onUpdated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comment could not be posted.')
    } finally {
      setSavingComment(false)
    }
  }

  if (loading) return <section className="content-card"><p className="empty-state">Loading ticket...</p></section>
  if (!detail) {
    return (
      <section className="content-card ticket-detail">
        <button className="secondary-button" onClick={onBack}>Back to tickets</button>
        {error && <div className="error-banner">{error}</div>}
      </section>
    )
  }

  const ticket = detail.ticket
  const canManage = actor.role === 'Admin' || actor.role === 'IT Support Agent'

  return (
    <div className="ticket-detail-layout">
      <section className="content-card ticket-detail">
        <div className="content-toolbar detail-toolbar">
          <button className="secondary-button" onClick={onBack}>Back to tickets</button>
          <strong>{ticket.ticket_key}</strong>
        </div>
        {error && <div className="error-banner">{error}</div>}
        <div className="ticket-detail-content">
          <h2>{ticket.title}</h2>
          <div className="ticket-detail-meta">
            <span>Category: <strong>{ticket.category_name}</strong></span>
            <span>Priority: <PriorityBadge priority={ticket.priority} /></span>
            <span>Status: <StatusBadge status={ticket.status} /></span>
            <span>Created by: <strong>{ticket.created_by_username}</strong></span>
            <span>Assigned to: <strong>{ticket.assigned_to_username || 'Unassigned'}</strong></span>
            <span>Updated: <strong>{new Date(ticket.updated_at).toLocaleString()}</strong></span>
          </div>
          <h3>Description</h3>
          <p className="ticket-description">{ticket.description}</p>
          {ticket.resolution_note && <><h3>Resolution note</h3><p className="ticket-description">{ticket.resolution_note}</p></>}

          <section className="detail-section">
            <h3>Local AI assistant</h3>
            <p className="helper-text">Review AI suggestions before applying or posting them.</p>
            <div className="ticket-ai-tools">
              <button className="secondary-button" disabled={aiBusy !== null} onClick={() => analyze('summary')}>
                {aiBusy === 'summary' ? 'Summarizing...' : 'AI summarize ticket'}
              </button>
              <button className="secondary-button" disabled={aiBusy !== null} onClick={() => analyze('triage')}>
                {aiBusy === 'triage' ? 'Analyzing...' : 'AI analyze category & priority'}
              </button>
              {canManage && (
                <button className="secondary-button" disabled={aiBusy !== null} onClick={() => analyze('reply')}>
                  {aiBusy === 'reply' ? 'Drafting...' : 'AI draft reply'}
                </button>
              )}
            </div>
            {summary && <div className="suggestion-card"><strong>AI summary (review only)</strong><p>{summary}</p></div>}
            {(classification || priority) && (
              <div className="suggestion-card">
                <strong>AI triage suggestions (not applied)</strong>
                {classification && <p>Category: {classification.category} — {classification.rationale}</p>}
                {priority && <p>Priority: {priority.priority} — {priority.rationale}</p>}
                {canManage && (
                  <div className="ticket-ai-tools">
                    {classification && <button className="text-button" onClick={applyCategorySuggestion}>Apply category</button>}
                    {priority && <button className="text-button" onClick={applyPrioritySuggestion}>Apply priority</button>}
                  </div>
                )}
              </div>
            )}
            {replyDraft && (
              <div className="suggestion-card">
                <label>AI reply draft — review and edit before posting
                  <textarea rows={4} maxLength={3000} value={replyDraft} onChange={(event) => setReplyDraft(event.target.value)} />
                </label>
                <button className="primary-button compact" disabled={savingComment || !replyDraft.trim()} onClick={() => postComment(replyDraft, false)}>
                  Approve and post public reply
                </button>
              </div>
            )}
          </section>

          <section className="detail-section">
            <h3>Comments and notes</h3>
            {detail.comments.length === 0 ? <p className="helper-text">No comments yet.</p> : detail.comments.map((item) => (
              <article className="comment-card" key={item.id}>
                <div><strong>{item.author_username}</strong><span>{item.is_internal ? 'Internal note' : 'Public comment'} · {new Date(item.created_at).toLocaleString()}</span></div>
                <p>{item.body}</p>
              </article>
            ))}
            <form className="comment-form" onSubmit={(event) => {
              event.preventDefault()
              void postComment(comment, canManage && isInternal)
            }}>
              <label>Add a comment
                <textarea rows={3} maxLength={3000} value={comment} onChange={(event) => setComment(event.target.value)} required />
              </label>
              {canManage && <label className="checkbox-label"><input type="checkbox" checked={isInternal} onChange={(event) => setIsInternal(event.target.checked)} /> Internal IT note</label>}
              <button className="primary-button compact" disabled={savingComment || !comment.trim()}>{savingComment ? 'Posting...' : 'Post comment'}</button>
            </form>
          </section>

          <section className="detail-section">
            <h3>Ticket history</h3>
            {detail.history.length === 0 ? <p className="helper-text">No history recorded.</p> : (
              <ul className="history-list">
                {detail.history.map((item) => (
                  <li key={item.id}>
                    <strong>{item.field_name}</strong>: {item.old_value || '—'} → {item.new_value || '—'}
                    <span>{item.changed_by_username} · {new Date(item.changed_at).toLocaleString()}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </section>
    </div>
  )
}

function AdminPlaceholder({ title, actor, endpoint }: { title: string; actor: Actor; endpoint: string }) {
  const [items, setItems] = useState<Array<Record<string, unknown>>>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api<Array<Record<string, unknown>>>(endpoint).then(setItems).catch((err) => setError(err instanceof Error ? err.message : 'Failed'))
  }, [endpoint])

  return (
    <section className="content-card">
      <div className="card-title"><div><span>{actor.role} workspace</span><h2>{title}</h2></div></div>
      {error && <div className="error-banner">{error}</div>}
      <div className="table-wrap">
        <table>
          <thead><tr><th>Name</th><th>Status</th><th>Role</th></tr></thead>
          <tbody>
            {items.map((item, index) => (
              <tr key={String(item.id ?? index)}>
                <td><strong>{String(item.username ?? item.name ?? '-')}</strong></td>
                <td>{String(item.is_active ? 'Active' : 'Inactive')}</td>
                <td>{String(item.role ?? '-')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export default function App() {
  const [actor, setActor] = useState<Actor | null>(() => {
    const saved = localStorage.getItem('mouridesk_actor')
    return saved ? JSON.parse(saved) as Actor : null
  })

  function logout() {
    localStorage.removeItem('mouridesk_token')
    localStorage.removeItem('mouridesk_actor')
    setActor(null)
  }

  return actor ? <AppShell actor={actor} onLogout={logout} /> : <Login onLogin={setActor} />
}
