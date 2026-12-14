import { fireEvent, render, screen } from '@testing-library/react'
import PredictionForm from './PredictionForm'

describe('PredictionForm', () => {
  it('validates square feet and location before submit', async () => {
    const onPredict = vi.fn().mockResolvedValue(undefined)
    render(
      <PredictionForm
        locations={['whitefield', 'indira nagar']}
        locationsLoading={false}
        predicting={false}
        onPredict={onPredict}
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: /predict property price/i }))
    expect(screen.getByText(/valid square feet/i)).toBeInTheDocument()
    expect(onPredict).not.toHaveBeenCalled()
  })

  it('submits valid payload', async () => {
    const onPredict = vi.fn().mockResolvedValue(undefined)
    render(
      <PredictionForm
        locations={['whitefield', 'indira nagar']}
        locationsLoading={false}
        predicting={false}
        onPredict={onPredict}
      />,
    )

    fireEvent.change(screen.getByLabelText(/Area \(Square Feet\)/i), { target: { value: '1200' } })
    fireEvent.change(screen.getByLabelText(/Location/i), { target: { value: 'whitefield' } })
    fireEvent.click(screen.getByRole('button', { name: /predict property price/i }))

    expect(onPredict).toHaveBeenCalledWith({
      total_sqft: 1200,
      bhk: 2,
      bath: 2,
      location: 'whitefield',
    })
  })
})
