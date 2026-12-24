import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import App from './App'

describe('MouriDesk login', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it('renders the role-aware sign-in screen', () => {
    render(<App />)
    expect(screen.getByText('Welcome to MouriDesk')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })
})
