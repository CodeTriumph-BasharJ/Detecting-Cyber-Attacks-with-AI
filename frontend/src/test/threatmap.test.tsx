import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import ThreatMap from '@/app/pages/ThreatMap'
import * as api from '@/app/services/api'
import type { Incident } from '@/app/types/api'

vi.mock('@/app/services/api')

const mockIncidents: Incident[] = [
  {
    incident_id: 'INC-001',
    attack_type: 'BRUTE_FORCE',
    summary: 'Database attack detected on prod server',
    timestamp: '2024-01-01T10:00:00Z',
    iocs: [{ type: 'IP', value: '192.168.1.1' }],
    affected_assets: [],
  },
  {
    incident_id: 'INC-002',
    attack_type: 'DATA_EXFILTRATION',
    summary: 'Suspicious email campaign targeting finance team',
    timestamp: '2024-01-02T12:00:00Z',
    iocs: [{ type: 'DOMAIN', value: 'evil.example.com' }],
    affected_assets: [],
  },
]

beforeEach(() => {
  vi.mocked(api.getIncidents).mockResolvedValue(mockIncidents)
})

function renderThreatMap() {
  return render(
    <MemoryRouter>
      <ThreatMap />
    </MemoryRouter>
  )
}

test('renders incident cards after loading', async () => {
  renderThreatMap()
  await waitFor(() => {
    expect(screen.getByText('INC-001')).toBeInTheDocument()
    expect(screen.getByText('INC-002')).toBeInTheDocument()
  })
})

test('shows loading state initially', () => {
  // Never resolves — keeps component in loading state
  vi.mocked(api.getIncidents).mockReturnValue(new Promise(() => {}))
  renderThreatMap()
  expect(screen.getByText(/loading/i)).toBeInTheDocument()
})

test('filters incidents by summary text', async () => {
  renderThreatMap()
  await waitFor(() => screen.getByText('INC-001'))

  await userEvent.type(
    screen.getByLabelText(/security analysis query/i),
    'prod server'
  )

  expect(screen.getByText('INC-001')).toBeInTheDocument()
  expect(screen.queryByText('INC-002')).not.toBeInTheDocument()
})

test('searches incidents by id', async () => {
  renderThreatMap()
  await waitFor(() => screen.getByText('INC-001'))

  await userEvent.type(
    screen.getByLabelText(/security analysis query/i),
    'INC-002'
  )

  expect(screen.queryByText('INC-001')).not.toBeInTheDocument()
  expect(screen.getByText('INC-002')).toBeInTheDocument()
})

test('searches incidents by attack type', async () => {
  renderThreatMap()
  await waitFor(() => screen.getByText('INC-001'))

  await userEvent.type(
    screen.getByLabelText(/security analysis query/i),
    'data_exfiltration'
  )

  expect(screen.queryByText('INC-001')).not.toBeInTheDocument()
  expect(screen.getByText('INC-002')).toBeInTheDocument()
})

test('shows empty state when no incidents match search', async () => {
  renderThreatMap()
  await waitFor(() => screen.getByText('INC-001'))

  await userEvent.type(
    screen.getByLabelText(/security analysis query/i),
    'nomatch-xyz'
  )

  expect(screen.queryByText('INC-001')).not.toBeInTheDocument()
  expect(screen.queryByText('INC-002')).not.toBeInTheDocument()
})
