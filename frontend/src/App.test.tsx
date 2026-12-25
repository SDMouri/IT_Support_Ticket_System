import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

describe('MouriDesk login', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('renders the role-aware sign-in screen', () => {
    render(<App />)
    expect(screen.getByText('Welcome to MouriDesk')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })

  it('creates a ticket after an explicit AI category suggestion is accepted', async () => {
    const actor = { id: 1, username: 'employee1', role: 'Employee', is_active: true }
    const createdTicket = {
      id: 17,
      ticket_key: 'TKT-0017',
      title: 'Cannot connect to VPN',
      description: 'The VPN client disconnects whenever I sign in.',
      category_id: 1,
      category_name: 'Network',
      priority: 'Medium',
      status: 'Open',
      created_by: 1,
      created_by_username: 'employee1',
      assigned_to: null,
      assigned_to_username: null,
      resolution_note: null,
      created_at: '2026-12-24T10:00:00Z',
      updated_at: '2026-12-24T10:00:00Z',
      resolved_at: null,
      closed_at: null,
    }
    const response = (body: unknown, status = 200) => Promise.resolve({
      ok: status < 400,
      json: async () => body,
    })
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = new URL(String(input))
      if (url.pathname === '/api/dashboard') {
        return response({ total: 0, by_status: {}, by_priority: {} })
      }
      if (url.pathname === '/api/tickets' && init?.method === 'POST') return response(createdTicket, 201)
      if (url.pathname === '/api/tickets') return response({ items: [], total: 0 })
      if (url.pathname === '/api/categories') return response([{ id: 1, name: 'Network', is_active: true }])
      if (url.pathname === '/api/ai/classify') return response({ category: 'Network', rationale: 'Connectivity issue.' })
      if (url.pathname === '/api/tickets/17') return response({ ticket: createdTicket, comments: [], history: [] })
      return response({ detail: 'Unexpected request.' }, 404)
    })

    vi.stubGlobal('fetch', fetchMock)
    localStorage.setItem('mouridesk_token', 'test-token')
    localStorage.setItem('mouridesk_actor', JSON.stringify(actor))
    render(<App />)

    fireEvent.click(screen.getByRole('button', { name: 'Tickets' }))
    fireEvent.click(screen.getByRole('button', { name: 'New ticket' }))
    fireEvent.change(screen.getByLabelText('Title'), { target: { value: 'Cannot connect to VPN' } })
    fireEvent.change(screen.getByLabelText('Description'), { target: { value: 'The VPN client disconnects whenever I sign in.' } })
    await screen.findByRole('option', { name: 'Network' })

    fireEvent.click(screen.getByRole('button', { name: 'AI suggest category' }))
    expect(await screen.findByText('Connectivity issue.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Use category suggestion' }))
    fireEvent.click(screen.getByRole('button', { name: 'Create ticket' }))

    expect(await screen.findByRole('heading', { name: 'Cannot connect to VPN' })).toBeInTheDocument()
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        'http://127.0.0.1:8000/api/tickets',
        expect.objectContaining({ method: 'POST' }),
      )
    })
  })
})
