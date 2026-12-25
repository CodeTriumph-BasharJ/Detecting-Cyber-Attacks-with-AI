import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes, Navigate } from 'react-router'

// Lightweight stand-ins — we just want to verify routing, not full page logic
vi.mock('@/app/pages/Login', () => ({ default: () => <div>Login Page</div> }))
vi.mock('@/app/pages/ThreatMap', () => ({ default: () => <div>Threat Map Page</div> }))
vi.mock('@/app/pages/ReasoningDashboard', () => ({ default: () => <div>Reasoning Dashboard Page</div> }))
vi.mock('@/app/pages/AdminPanel', () => ({ default: () => <div>Admin Panel Page</div> }))
vi.mock('@/app/services/api')

import Login from '@/app/pages/Login'
import ThreatMap from '@/app/pages/ThreatMap'
import ReasoningDashboard from '@/app/pages/ReasoningDashboard'
import AdminPanel from '@/app/pages/AdminPanel'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  return localStorage.getItem('aciro_user') ? <>{children}</> : <Navigate to="/login" replace />
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const raw = localStorage.getItem('aciro_user')
  if (!raw) return <Navigate to="/login" replace />
  const user = JSON.parse(raw)
  return user.role === 'admin' ? <>{children}</> : <Navigate to="/" replace />
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<ProtectedRoute><ThreatMap /></ProtectedRoute>} />
        <Route path="/reasoning/:id" element={<ProtectedRoute><ReasoningDashboard /></ProtectedRoute>} />
        <Route path="/admin" element={<AdminRoute><AdminPanel /></AdminRoute>} />
      </Routes>
    </MemoryRouter>
  )
}

beforeEach(() => localStorage.clear())

test('unauthenticated user is redirected to login from /', () => {
  renderAt('/')
  expect(screen.getByText('Login Page')).toBeInTheDocument()
})

test('unauthenticated user is redirected to login from /admin', () => {
  renderAt('/admin')
  expect(screen.getByText('Login Page')).toBeInTheDocument()
})

test('authenticated user can access threat map', () => {
  localStorage.setItem('aciro_user', JSON.stringify({ username: 'user', role: 'regular' }))
  renderAt('/')
  expect(screen.getByText('Threat Map Page')).toBeInTheDocument()
})

test('authenticated user can access reasoning dashboard', () => {
  localStorage.setItem('aciro_user', JSON.stringify({ username: 'user', role: 'regular' }))
  renderAt('/reasoning/INC-001')
  expect(screen.getByText('Reasoning Dashboard Page')).toBeInTheDocument()
})

test('admin user can access admin panel', () => {
  localStorage.setItem('aciro_user', JSON.stringify({ username: 'admin', role: 'admin' }))
  renderAt('/admin')
  expect(screen.getByText('Admin Panel Page')).toBeInTheDocument()
})

test('non-admin user is redirected away from /admin', () => {
  localStorage.setItem('aciro_user', JSON.stringify({ username: 'user', role: 'regular' }))
  renderAt('/admin')
  expect(screen.getByText('Threat Map Page')).toBeInTheDocument()
})

test('/login route renders the login page', () => {
  renderAt('/login')
  expect(screen.getByText('Login Page')).toBeInTheDocument()
})
