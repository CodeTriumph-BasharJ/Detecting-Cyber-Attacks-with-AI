import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import Login from '@/app/pages/Login'

// mock useNavigate so we can assert it was called
const mockNavigate = vi.fn()
vi.mock('react-router', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-router')>()
  return { ...actual, useNavigate: () => mockNavigate }
})

beforeEach(() => {
  localStorage.clear()
  mockNavigate.mockReset()
})

function renderLogin() {
  return render(
    <MemoryRouter>
      <Login />
    </MemoryRouter>
  )
}

test('renders username and password fields', () => {
  renderLogin()
  expect(screen.getByLabelText(/username/i)).toBeInTheDocument()
  expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
})

test('logs in as admin with correct credentials', async () => {
  renderLogin()
  await userEvent.type(screen.getByLabelText(/username/i), 'admin')
  await userEvent.type(screen.getByLabelText(/password/i), 'admin123')
  await userEvent.click(screen.getByRole('button', { name: /login/i }))

  const stored = JSON.parse(localStorage.getItem('aciro_user') ?? '{}')
  expect(stored.username).toBe('admin')
  expect(stored.role).toBe('admin')
  expect(mockNavigate).toHaveBeenCalledWith('/')
})

test('logs in as regular user with correct credentials', async () => {
  renderLogin()
  await userEvent.type(screen.getByLabelText(/username/i), 'user')
  await userEvent.type(screen.getByLabelText(/password/i), 'user123')
  await userEvent.click(screen.getByRole('button', { name: /login/i }))

  const stored = JSON.parse(localStorage.getItem('aciro_user') ?? '{}')
  expect(stored.username).toBe('user')
  expect(stored.role).toBe('regular')
  expect(mockNavigate).toHaveBeenCalledWith('/')
})

test('does not navigate on wrong credentials', async () => {
  renderLogin()
  await userEvent.type(screen.getByLabelText(/username/i), 'admin')
  await userEvent.type(screen.getByLabelText(/password/i), 'wrongpassword')
  await userEvent.click(screen.getByRole('button', { name: /login/i }))

  expect(localStorage.getItem('aciro_user')).toBeNull()
  expect(mockNavigate).not.toHaveBeenCalled()
})
