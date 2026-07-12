import type { CsvImportReport, CsvPreviewResponse } from '@meridian/shared/types'
import { CSV_TARGET_FIELDS } from '@meridian/shared/types'
import { useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { Select } from '../../components/ui/Select'
import * as api from '../../lib/api'

interface CsvImportPanelProps {
  accountId: number
}

type Stage = 'upload' | 'mapping' | 'result'

export function CsvImportPanel({ accountId }: CsvImportPanelProps) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const [stage, setStage] = useState<Stage>('upload')
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<CsvPreviewResponse | null>(null)
  const [mapping, setMapping] = useState<Record<string, string>>({})
  const [report, setReport] = useState<CsvImportReport | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  async function handleFileChosen(chosen: File) {
    setFile(chosen)
    setError(null)
    setBusy(true)
    try {
      const result = await api.previewCsv(chosen)
      setPreview(result)
      // suggested_mapping is source-header -> target-field; invert to target -> source for the form.
      const inverted: Record<string, string> = {}
      for (const [header, target] of Object.entries(result.suggested_mapping)) {
        inverted[target] = header
      }
      setMapping(inverted)
      setStage('mapping')
    } catch {
      setError(t('portfolio.saveError'))
    } finally {
      setBusy(false)
    }
  }

  async function runImport(dryRun: boolean) {
    if (!file) return
    setBusy(true)
    setError(null)
    try {
      // The mapping the API expects is source-header -> target-field (reverse of the form's).
      const apiMapping: Record<string, string> = {}
      for (const [target, header] of Object.entries(mapping)) {
        if (header) apiMapping[header] = target
      }
      const result = await api.importCsv(accountId, file, apiMapping, dryRun)
      setReport(result)
      setStage('result')
      if (!dryRun) {
        void queryClient.invalidateQueries({ queryKey: ['positions'] })
        void queryClient.invalidateQueries({ queryKey: ['transactions'] })
        void queryClient.invalidateQueries({ queryKey: ['portfolios'] })
      }
    } catch {
      setError(t('portfolio.saveError'))
    } finally {
      setBusy(false)
    }
  }

  function reset() {
    setStage('upload')
    setFile(null)
    setPreview(null)
    setMapping({})
    setReport(null)
    setError(null)
  }

  return (
    <Card>
      <h3 className="mb-1 text-base font-semibold text-text">{t('csvImport.title')}</h3>

      {stage === 'upload' && (
        <div className="mt-3 flex flex-col gap-3">
          <h4 className="text-sm font-semibold text-text">{t('csvImport.step1Title')}</h4>
          <p className="text-sm text-text-muted">{t('csvImport.step1Body')}</p>
          <div className="flex flex-wrap items-center gap-3">
            <a href={api.csvTemplateUrl()} download>
              <Button variant="secondary" size="sm">
                {t('csvImport.downloadTemplate')}
              </Button>
            </a>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv"
              className="hidden"
              aria-label={t('csvImport.chooseFile')}
              onChange={(e) => {
                const chosen = e.target.files?.[0]
                if (chosen) void handleFileChosen(chosen)
              }}
            />
            <Button size="sm" disabled={busy} onClick={() => fileInputRef.current?.click()}>
              {t('csvImport.chooseFile')}
            </Button>
          </div>
        </div>
      )}

      {stage === 'mapping' && preview && (
        <div className="mt-3 flex flex-col gap-4">
          <h4 className="text-sm font-semibold text-text">{t('csvImport.step2Title')}</h4>
          <p className="text-sm text-text-muted">{t('csvImport.step2Body')}</p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {CSV_TARGET_FIELDS.map((field) => (
              <Select
                key={field}
                label={t(`csvImport.field_${field}`)}
                value={mapping[field] ?? ''}
                onChange={(e) => setMapping((m) => ({ ...m, [field]: e.target.value }))}
              >
                <option value="">{t('csvImport.unmapped')}</option>
                {preview.headers.map((header) => (
                  <option key={header} value={header}>
                    {header}
                  </option>
                ))}
              </Select>
            ))}
          </div>
          <div className="flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => void runImport(true)} disabled={busy}>
              {t('csvImport.validateAction')}
            </Button>
            <Button onClick={() => void runImport(false)} disabled={busy}>
              {t('csvImport.importAction')}
            </Button>
            <Button variant="ghost" onClick={reset}>
              {t('csvImport.backToUpload')}
            </Button>
          </div>
        </div>
      )}

      {stage === 'result' && report && (
        <div className="mt-3 flex flex-col gap-4">
          <h4 className="text-sm font-semibold text-text">{t('csvImport.step3Title')}</h4>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success">
              {t(
                report.accepted_count === 1
                  ? 'csvImport.rowsAccepted'
                  : 'csvImport.rowsAccepted_other',
                {
                  count: report.accepted_count,
                },
              )}
            </Badge>
            {report.rejected_count > 0 && (
              <Badge variant="danger">
                {t(
                  report.rejected_count === 1
                    ? 'csvImport.rowsRejected'
                    : 'csvImport.rowsRejected_other',
                  { count: report.rejected_count },
                )}
              </Badge>
            )}
            {!report.dry_run && <Badge variant="accent">{t('csvImport.importSuccess')}</Badge>}
          </div>

          {report.rows.some((row) => !row.accepted) && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="text-text-muted">
                    <th className="py-1 pr-3">{t('csvImport.rowNumber')}</th>
                    <th className="py-1">{t('csvImport.reason')}</th>
                  </tr>
                </thead>
                <tbody>
                  {report.rows
                    .filter((row) => !row.accepted)
                    .map((row) => (
                      <tr key={row.row_number} className="border-t border-border">
                        <td className="py-1.5 pr-3">{row.row_number}</td>
                        <td className="py-1.5 text-danger">{row.reason_message}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          )}

          {report.dry_run && (
            <Button onClick={() => void runImport(false)} disabled={busy}>
              {t('csvImport.importAction')}
            </Button>
          )}
          <Button variant="ghost" onClick={reset}>
            {t('csvImport.backToUpload')}
          </Button>
        </div>
      )}

      {error && <p className="mt-3 text-sm text-danger">{error}</p>}
    </Card>
  )
}
