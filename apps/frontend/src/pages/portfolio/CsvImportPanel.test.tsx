import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import * as api from '../../lib/api'
import { renderWithProviders } from '../../test/renderWithProviders'
import { CsvImportPanel } from './CsvImportPanel'

const PREVIEW = {
  headers: ['Date', 'Type', 'Amount', 'Currency'],
  sample_rows: [{ Date: '2026-01-01', Type: 'deposit', Amount: '100', Currency: 'EUR' }],
  suggested_mapping: {
    Date: 'transacted_at',
    Type: 'type',
    Amount: 'amount',
    Currency: 'currency',
  },
  row_count: 1,
}

const DRY_RUN_REPORT = {
  dry_run: true,
  total_rows: 1,
  accepted_count: 1,
  rejected_count: 0,
  rows: [{ row_number: 1, accepted: true, reason_code: null, reason_message: null, raw_row: {} }],
}

const COMMIT_REPORT = { ...DRY_RUN_REPORT, dry_run: false }

function makeCsvFile() {
  return new File(['Date,Type,Amount,Currency\n2026-01-01,deposit,100,EUR\n'], 'import.csv', {
    type: 'text/csv',
  })
}

describe('CsvImportPanel', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('starts on the upload stage', () => {
    renderWithProviders(<CsvImportPanel accountId={1} />)
    expect(screen.getByRole('button', { name: 'Scarica modello' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Scegli file CSV' })).toBeInTheDocument()
  })

  it('moves to the mapping stage with a pre-filled suggested mapping after choosing a file', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'previewCsv').mockResolvedValue(PREVIEW)

    renderWithProviders(<CsvImportPanel accountId={1} />)

    const input = screen.getByLabelText('Scegli file CSV', { selector: 'input' })
    await user.upload(input, makeCsvFile())

    await waitFor(() => expect(screen.getByText('2. Associa le colonne')).toBeInTheDocument())
    // The "Data" (transacted_at) field select should default to the suggested "Date" header.
    const dateSelect = screen.getByLabelText('Data') as HTMLSelectElement
    expect(dateSelect.value).toBe('Date')
  })

  it('validates (dry run) then imports, showing accepted/rejected counts', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'previewCsv').mockResolvedValue(PREVIEW)
    const importSpy = vi
      .spyOn(api, 'importCsv')
      .mockResolvedValueOnce(DRY_RUN_REPORT)
      .mockResolvedValueOnce(COMMIT_REPORT)

    renderWithProviders(<CsvImportPanel accountId={1} />)
    const input = screen.getByLabelText('Scegli file CSV', { selector: 'input' })
    await user.upload(input, makeCsvFile())
    await waitFor(() => expect(screen.getByText('2. Associa le colonne')).toBeInTheDocument())

    await user.click(
      screen.getByRole('button', { name: 'Valida (nessuna modifica salvata ancora)' }),
    )

    await waitFor(() => expect(screen.getByText('1 riga accettata')).toBeInTheDocument())
    expect(importSpy).toHaveBeenLastCalledWith(1, expect.any(File), expect.any(Object), true)

    await user.click(screen.getByRole('button', { name: 'Importa' }))

    await waitFor(() => expect(screen.getByText('Importazione completata.')).toBeInTheDocument())
    expect(importSpy).toHaveBeenLastCalledWith(1, expect.any(File), expect.any(Object), false)
  })

  it('shows rejection reasons for rows that failed validation', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'previewCsv').mockResolvedValue(PREVIEW)
    vi.spyOn(api, 'importCsv').mockResolvedValue({
      dry_run: true,
      total_rows: 1,
      accepted_count: 0,
      rejected_count: 1,
      rows: [
        {
          row_number: 1,
          accepted: false,
          reason_code: 'invalid_row',
          reason_message: 'Unknown transaction type.',
          raw_row: {},
        },
      ],
    })

    renderWithProviders(<CsvImportPanel accountId={1} />)
    const input = screen.getByLabelText('Scegli file CSV', { selector: 'input' })
    await user.upload(input, makeCsvFile())
    await waitFor(() => expect(screen.getByText('2. Associa le colonne')).toBeInTheDocument())

    await user.click(
      screen.getByRole('button', { name: 'Valida (nessuna modifica salvata ancora)' }),
    )

    await waitFor(() => expect(screen.getByText('1 riga rifiutata')).toBeInTheDocument())
    expect(screen.getByText('Unknown transaction type.')).toBeInTheDocument()
  })
})
