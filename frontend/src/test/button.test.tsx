import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Button } from '@/app/components/ui/button'

test('renders button with text', () => {
  render(<Button>Click me</Button>)
  expect(screen.getByRole('button', { name: 'Click me' })).toBeInTheDocument()
})

test('calls onClick when clicked', async () => {
  const handler = vi.fn()
  render(<Button onClick={handler}>Click me</Button>)
  await userEvent.click(screen.getByRole('button'))
  expect(handler).toHaveBeenCalledOnce()
})

test('is disabled when disabled prop is set', () => {
  render(<Button disabled>Click me</Button>)
  expect(screen.getByRole('button')).toBeDisabled()
})
