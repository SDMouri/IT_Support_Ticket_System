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
  const [page, setPage] = useState<'dashboard' | 'tickets' | 'users' | 'categories'>('dashboard')
  const [dashboard, setDashboard] = useState<DashboardDTO | null>(null)
  const [tickets, setTickets] = useState<TicketDTO[]>([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      api<DashboardDTO>('/api/dashboard'),
      api<{ items: TicketDTO[]; total: number }>('/api/tickets'),
    ]).then(([summary, ticketData]) => {
      setDashboard(summary)
      setTickets(ticketData.items)
    }).catch((err) => setError(err instanceof Error ? err.message : 'Failed to load data'))
  }, [])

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
          <section className="content-card">
            <div className="content-toolbar">
              <div className="search-box"><Search size={17} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search tickets" /></div>
              {actor.role !== 'IT Support Agent' && <button className="primary-button compact"><Plus size={16} /> New ticket</button>}
            </div>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Ticket</th><th>Category</th><th>Priority</th><th>Status</th><th>Updated</th><th /></tr></thead>
                <tbody>
                  {filteredTickets.map((ticket) => (
                    <tr key={ticket.id}>
                      <td><strong>{ticket.ticket_key}</strong><span>{ticket.title}</span></td>
                      <td>{ticket.category_name}</td>
                      <td><PriorityBadge priority={ticket.priority} /></td>
                      <td><StatusBadge status={ticket.status} /></td>
                      <td>{new Date(ticket.updated_at).toLocaleDateString()}</td>
                      <td><ChevronRight size={17} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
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
