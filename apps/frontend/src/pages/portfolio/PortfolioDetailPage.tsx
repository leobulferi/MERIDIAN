import type {
  Account,
  AssetClass,
  InstrumentSearchResult,
  Language,
  Position,
  TransactionType,
} from '@meridian/shared/types'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { InstrumentAutocomplete } from '../../components/InstrumentAutocomplete'
import { ProvenanceBadge } from '../../components/ProvenanceBadge'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { EmptyState } from '../../components/ui/EmptyState'
import { ErrorState } from '../../components/ui/ErrorState'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { Select } from '../../components/ui/Select'
import { Skeleton } from '../../components/ui/Skeleton'
import { ApiError } from '../../lib/api'
import { formatDate, formatNumber } from '../../lib/format'
import {
  useAccountsQuery,
  useCreateAccountMutation,
  useCreateInstrumentMutation,
  useCreatePositionMutation,
  useCreateTransactionMutation,
  useDeletePortfolioMutation,
  useDeletePositionMutation,
  usePortfolioQuery,
  usePositionsQuery,
  useSearchInstruments,
  useTransactionsQuery,
  useUpdatePositionMutation,
} from '../../lib/queries'
import { CsvImportPanel } from './CsvImportPanel'
import { DecisionsSection } from './DecisionsSection'
import { PortfolioAnalysisSection } from './PortfolioAnalysisSection'

const TRANSACTION_TYPES: TransactionType[] = [
  'buy',
  'sell',
  'dividend',
  'fee',
  'deposit',
  'withdrawal',
]
const ASSET_CLASSES: AssetClass[] = [
  'equity',
  'etf',
  'bond',
  'fund',
  'crypto',
  'cash',
  'commodity',
  'other',
]
const INSTRUMENT_REQUIRED: TransactionType[] = ['buy', 'sell']

function capabilityBadgeVariant(status: string): 'success' | 'warning' | 'neutral' {
  if (status === 'full') return 'success'
  if (status === 'partial') return 'warning'
  return 'neutral'
}

/** Search-or-create instrument picker, used by the transaction form for BUY/SELL rows. */
function InstrumentPicker({
  selectedId,
  onSelect,
}: {
  selectedId: number | null
  onSelect: (id: number | null, label: string) => void
}) {
  const { t } = useTranslation()
  const [query, setQuery] = useState('')
  const [newAssetClass, setNewAssetClass] = useState<AssetClass>('equity')
  const [newTicker, setNewTicker] = useState('')
  const searchQuery = useSearchInstruments(query)
  const createInstrumentMutation = useCreateInstrumentMutation()

  const showResults = query.trim().length >= 2 && !selectedId
  const showCreateNew = showResults && (searchQuery.data?.items.length ?? 0) === 0

  return (
    <div className="flex flex-col gap-2 sm:col-span-3">
      <Input
        label={t('portfolio.instrumentName')}
        hint={t('portfolio.searchInstrument')}
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          onSelect(null, '')
        }}
      />
      {selectedId && (
        <Badge variant="accent" className="w-fit">
          {query}
        </Badge>
      )}
      {showResults && searchQuery.data && searchQuery.data.items.length > 0 && (
        <ul className="flex flex-col gap-1 rounded-control border border-border p-2">
          {searchQuery.data.items.map((instrument) => (
            <li key={instrument.id}>
              <button
                type="button"
                className="w-full rounded-control px-2 py-1 text-left text-sm text-text hover:bg-surface-hover"
                onClick={() => {
                  setQuery(instrument.name)
                  onSelect(instrument.id, instrument.name)
                }}
              >
                {instrument.name}{' '}
                <span className="text-text-muted">({instrument.asset_class})</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {showCreateNew && (
        <div className="flex flex-wrap items-end gap-2 rounded-control border border-dashed border-border p-2">
          <Select
            label={t('portfolio.assetClassLabel')}
            value={newAssetClass}
            onChange={(e) => setNewAssetClass(e.target.value as AssetClass)}
          >
            {ASSET_CLASSES.map((ac) => (
              <option key={ac} value={ac}>
                {t(`onboarding.fields.assetClass_${ac}`)}
              </option>
            ))}
          </Select>
          <Input
            label={t('portfolio.ticker')}
            value={newTicker}
            onChange={(e) => setNewTicker(e.target.value)}
          />
          <Button
            variant="secondary"
            size="sm"
            disabled={createInstrumentMutation.isPending || !query.trim()}
            onClick={() =>
              createInstrumentMutation.mutate(
                {
                  name: query.trim(),
                  asset_class: newAssetClass,
                  ticker: newTicker.trim() || undefined,
                },
                { onSuccess: (instrument) => onSelect(instrument.id, instrument.name) },
              )
            }
          >
            {t('portfolio.newInstrument')}
          </Button>
        </div>
      )}
    </div>
  )
}

export function PortfolioDetailPage() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const navigate = useNavigate()
  const params = useParams<{ id: string }>()
  const portfolioId = Number(params.id)

  const portfolioQuery = usePortfolioQuery(portfolioId)
  const accountsQuery = useAccountsQuery(portfolioId)
  const positionsQuery = usePositionsQuery({ portfolioId })
  const transactionsQuery = useTransactionsQuery({ portfolioId })
  const createAccountMutation = useCreateAccountMutation(portfolioId)
  const createPositionMutation = useCreatePositionMutation()
  const updatePositionMutation = useUpdatePositionMutation()
  const deletePositionMutation = useDeletePositionMutation()
  const createTransactionMutation = useCreateTransactionMutation()
  const deletePortfolioMutation = useDeletePortfolioMutation()

  const [accountName, setAccountName] = useState('')
  const [accountBroker, setAccountBroker] = useState('')
  const [accountCurrency, setAccountCurrency] = useState('EUR')
  const [selectedAccountId, setSelectedAccountId] = useState<number | null>(null)

  const [posSelected, setPosSelected] = useState<InstrumentSearchResult | null>(null)
  const [posCurrentValue, setPosCurrentValue] = useState('')
  const [posTotalCost, setPosTotalCost] = useState('')
  const [posManualQuantity, setPosManualQuantity] = useState('')
  const [posNeedsManualQuantity, setPosNeedsManualQuantity] = useState(false)
  const [posError, setPosError] = useState<string | null>(null)

  const [editingPosition, setEditingPosition] = useState<Position | null>(null)
  const [editAccountId, setEditAccountId] = useState<number | null>(null)
  const [editCurrentValue, setEditCurrentValue] = useState('')
  const [editTotalCost, setEditTotalCost] = useState('')
  const [editManualQuantity, setEditManualQuantity] = useState('')
  const [editNeedsManualQuantity, setEditNeedsManualQuantity] = useState(false)
  const [editError, setEditError] = useState<string | null>(null)

  const [txType, setTxType] = useState<TransactionType>('deposit')
  const [txInstrumentId, setTxInstrumentId] = useState<number | null>(null)
  const [txQuantity, setTxQuantity] = useState('')
  const [txPrice, setTxPrice] = useState('')
  const [txAmount, setTxAmount] = useState('')
  const [txFees, setTxFees] = useState('0')
  const [txDate, setTxDate] = useState(new Date().toISOString().slice(0, 10))
  const [txError, setTxError] = useState<string | null>(null)

  const accounts = accountsQuery.data ?? []
  const activeAccountId = selectedAccountId ?? accounts[0]?.id ?? null
  const activeAccount = accounts.find((a) => a.id === activeAccountId) ?? null

  if (Number.isNaN(portfolioId)) {
    return <ErrorState title={t('settings.loadError')} />
  }

  function handleCreateAccount() {
    if (!accountName.trim()) return
    createAccountMutation.mutate(
      {
        name: accountName.trim(),
        broker: accountBroker.trim() || undefined,
        currency: accountCurrency,
      },
      {
        onSuccess: () => {
          setAccountName('')
          setAccountBroker('')
        },
      },
    )
  }

  function handleCreatePosition() {
    setPosError(null)
    if (!activeAccountId || !posSelected) return
    const currentValue = Number(posCurrentValue)
    if (!currentValue || currentValue <= 0) return
    const totalCost = posTotalCost.trim() ? Number(posTotalCost) : undefined
    const quantity =
      posNeedsManualQuantity && posManualQuantity.trim() ? Number(posManualQuantity) : undefined

    createPositionMutation.mutate(
      {
        account_id: activeAccountId,
        instrument_name: posSelected.name,
        asset_class: posSelected.asset_class as AssetClass,
        exchange: posSelected.exchange ?? undefined,
        ticker: posSelected.symbol,
        current_value: currentValue,
        total_cost: totalCost,
        quantity,
        currency: activeAccount?.currency ?? 'EUR',
      },
      {
        onSuccess: () => {
          setPosSelected(null)
          setPosCurrentValue('')
          setPosTotalCost('')
          setPosManualQuantity('')
          setPosNeedsManualQuantity(false)
        },
        onError: (error) => {
          if (
            error instanceof ApiError &&
            error.code === 'no_live_price_manual_quantity_required'
          ) {
            setPosNeedsManualQuantity(true)
            setPosError(t('portfolio.noLivePriceManualQuantity'))
          } else {
            setPosError(t('portfolio.saveError'))
          }
        },
      },
    )
  }

  function startEditPosition(position: Position) {
    const impliedTotalCost = position.quantity * position.avg_cost
    setEditingPosition(position)
    setEditAccountId(position.account_id)
    setEditCurrentValue(String(position.valuation.market_value ?? impliedTotalCost))
    setEditTotalCost(String(impliedTotalCost))
    setEditManualQuantity(String(position.quantity))
    setEditNeedsManualQuantity(false)
    setEditError(null)
  }

  function cancelEditPosition() {
    setEditingPosition(null)
    setEditError(null)
  }

  function handleUpdatePosition() {
    if (!editingPosition) return
    setEditError(null)
    const currentValue = Number(editCurrentValue)
    if (!currentValue || currentValue <= 0) return
    const totalCost = editTotalCost.trim() ? Number(editTotalCost) : undefined
    const quantity =
      editNeedsManualQuantity && editManualQuantity.trim() ? Number(editManualQuantity) : undefined

    updatePositionMutation.mutate(
      {
        positionId: editingPosition.id,
        payload: {
          account_id: editAccountId ?? undefined,
          current_value: currentValue,
          total_cost: totalCost,
          quantity,
          currency: editingPosition.currency,
        },
      },
      {
        onSuccess: () => {
          setEditingPosition(null)
        },
        onError: (error) => {
          if (
            error instanceof ApiError &&
            error.code === 'no_live_price_manual_quantity_required'
          ) {
            setEditNeedsManualQuantity(true)
            setEditError(t('portfolio.noLivePriceManualQuantity'))
          } else {
            setEditError(t('portfolio.saveError'))
          }
        },
      },
    )
  }

  function handleDeletePosition(position: Position) {
    if (!window.confirm(t('portfolio.deletePositionConfirm'))) return
    deletePositionMutation.mutate(position.id)
  }

  function handleCreateTransaction() {
    setTxError(null)
    if (!activeAccountId) return
    const needsInstrument = INSTRUMENT_REQUIRED.includes(txType)
    if (needsInstrument && !txInstrumentId) return

    createTransactionMutation.mutate(
      {
        account_id: activeAccountId,
        instrument_id: needsInstrument ? txInstrumentId : undefined,
        type: txType,
        quantity: needsInstrument ? Number(txQuantity) || undefined : undefined,
        price: needsInstrument ? Number(txPrice) || undefined : undefined,
        amount: needsInstrument ? undefined : Number(txAmount) || undefined,
        fees: Number(txFees) || 0,
        currency: activeAccount?.currency ?? 'EUR',
        transacted_at: txDate,
      },
      {
        onSuccess: () => {
          setTxAmount('')
          setTxQuantity('')
          setTxPrice('')
          setTxFees('0')
          setTxInstrumentId(null)
        },
        onError: () => setTxError(t('portfolio.saveError')),
      },
    )
  }

  function handleDeletePortfolio() {
    if (!portfolioQuery.data) return
    if (portfolioQuery.data.is_demo) return
    if (!window.confirm(t('portfolio.deleteConfirm'))) return
    deletePortfolioMutation.mutate(portfolioId, { onSuccess: () => navigate('/portfolio') })
  }

  return (
    <>
      <Link to="/portfolio" className="mb-4 inline-block text-sm text-accent-soft">
        &larr; {t('portfolio.detailBack')}
      </Link>

      {portfolioQuery.isLoading && <Skeleton className="h-10 w-64" />}
      {portfolioQuery.isError && <ErrorState title={t('settings.loadError')} />}

      {portfolioQuery.data && (
        <PageHeader
          title={portfolioQuery.data.name}
          description={portfolioQuery.data.base_currency}
          actions={
            <div className="flex items-center gap-2">
              {portfolioQuery.data.is_demo && <Badge variant="accent">{t('badges.demo')}</Badge>}
              <Button
                variant="secondary"
                size="sm"
                onClick={handleDeletePortfolio}
                disabled={portfolioQuery.data.is_demo || deletePortfolioMutation.isPending}
                title={portfolioQuery.data.is_demo ? t('portfolio.deleteDemoBlocked') : undefined}
              >
                {t('portfolio.deleteAction')}
              </Button>
            </div>
          }
        />
      )}

      {/* Accounts */}
      <Card className="mb-6">
        <h2 className="mb-3 text-base font-semibold text-text">{t('portfolio.accountsTitle')}</h2>

        {accountsQuery.isLoading && <Skeleton className="h-10 w-full" />}

        {accounts.length === 0 && !accountsQuery.isLoading && (
          <EmptyState
            title={t('portfolio.accountsEmptyTitle')}
            description={t('portfolio.accountsEmptyBody')}
          />
        )}

        {accounts.length > 0 && (
          <div className="mb-4 flex flex-wrap gap-2">
            {accounts.map((account) => (
              <button
                key={account.id}
                type="button"
                onClick={() => setSelectedAccountId(account.id)}
                className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                  activeAccountId === account.id
                    ? 'border-accent/30 bg-accent/15 text-accent-soft'
                    : 'border-border bg-surface text-text-muted hover:bg-surface-hover'
                }`}
              >
                {account.name}
              </button>
            ))}
          </div>
        )}

        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <Input
              label={t('portfolio.addAccount')}
              placeholder={t('portfolio.accountNamePlaceholder')}
              value={accountName}
              onChange={(e) => setAccountName(e.target.value)}
            />
          </div>
          <div className="flex-1">
            <Input
              label={t('portfolio.accountBroker')}
              hint={t('portfolio.accountBrokerHint')}
              value={accountBroker}
              onChange={(e) => setAccountBroker(e.target.value)}
            />
          </div>
          <Select
            label={t('portfolio.accountCurrency')}
            value={accountCurrency}
            onChange={(e) => setAccountCurrency(e.target.value)}
          >
            {['EUR', 'USD', 'GBP', 'CHF'].map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </Select>
          <Button
            onClick={handleCreateAccount}
            disabled={createAccountMutation.isPending || !accountName.trim()}
          >
            {t('common.add')}
          </Button>
        </div>
      </Card>

      {/* Positions */}
      <Card className="mb-6">
        <h2 className="mb-3 text-base font-semibold text-text">{t('portfolio.positionsTitle')}</h2>

        {positionsQuery.data && positionsQuery.data.items.length === 0 && (
          <EmptyState
            title={t('portfolio.positionsEmptyTitle')}
            description={t('portfolio.positionsEmptyBody')}
          />
        )}

        {positionsQuery.data && positionsQuery.data.items.length > 0 && (
          <div className="mb-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-text-muted">
                  <th className="py-1 pr-3">{t('portfolio.instrumentName')}</th>
                  <th className="py-1 pr-3">{t('portfolio.assetClassLabel')}</th>
                  <th className="py-1 pr-3">{t('portfolio.quantity')}</th>
                  <th className="py-1 pr-3">{t('portfolio.avgCost')}</th>
                  <th className="py-1 pr-3">{t('provenance.marketValue')}</th>
                  <th className="py-1 pr-3">{t('provenance.unrealizedPnl')}</th>
                  <th className="py-1 pr-3">{t('provenance.freshness')}</th>
                  <th className="py-1">{t('portfolio.positionActions')}</th>
                </tr>
              </thead>
              <tbody>
                {positionsQuery.data.items.map((position) => (
                  <tr key={position.id} className="border-t border-border">
                    <td className="py-1.5 pr-3">{position.instrument.name}</td>
                    <td className="py-1.5 pr-3">
                      <Badge
                        variant={capabilityBadgeVariant(position.instrument.capability_status)}
                      >
                        {t(`portfolio.capability_${position.instrument.capability_status}`)}
                      </Badge>
                    </td>
                    <td className="py-1.5 pr-3">{formatNumber(position.quantity, language)}</td>
                    <td className="py-1.5 pr-3">
                      {formatNumber(position.avg_cost, language, { maximumFractionDigits: 2 })}
                    </td>
                    <td className="py-1.5 pr-3">
                      {position.valuation.market_value !== null ? (
                        formatNumber(position.valuation.market_value, language, {
                          maximumFractionDigits: 2,
                        })
                      ) : (
                        <span
                          className="text-text-faint"
                          title={
                            position.valuation.not_computable_reason
                              ? t(
                                  `provenance.notComputableReason_${position.valuation.not_computable_reason.split(':')[0]}`,
                                )
                              : undefined
                          }
                        >
                          {t('provenance.notComputable')}
                        </span>
                      )}
                    </td>
                    <td className="py-1.5 pr-3">
                      {position.valuation.unrealized_pnl !== null
                        ? formatNumber(position.valuation.unrealized_pnl, language, {
                            maximumFractionDigits: 2,
                            signDisplay: 'always',
                          })
                        : '—'}
                    </td>
                    <td className="py-1.5 pr-3">
                      {position.valuation.provenance ? (
                        <ProvenanceBadge freshness={position.valuation.provenance.freshness} />
                      ) : (
                        '—'
                      )}
                    </td>
                    <td className="py-1.5">
                      <div className="flex gap-1">
                        <Button
                          variant="ghost"
                          size="sm"
                          className="px-2"
                          onClick={() => startEditPosition(position)}
                          aria-label={t('portfolio.editPosition')}
                        >
                          {t('common.edit')}
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="px-2 text-danger hover:text-danger"
                          onClick={() => handleDeletePosition(position)}
                          disabled={deletePositionMutation.isPending}
                          aria-label={t('portfolio.deletePosition')}
                        >
                          {t('common.delete')}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeAccountId && (
          <div className="border-t border-border pt-4">
            <h3 className="mb-2 text-sm font-semibold text-text">{t('portfolio.addPosition')}</h3>
            <p className="mb-3 text-xs text-text-muted">{t('portfolio.addPositionHint')}</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <InstrumentAutocomplete
                label={t('portfolio.instrumentName')}
                hint={t('portfolio.searchInstrument')}
                selected={posSelected}
                onSelect={(result) => {
                  setPosSelected(result)
                  setPosNeedsManualQuantity(false)
                  setPosError(null)
                }}
                onClear={() => setPosSelected(null)}
              />
              <Input
                type="number"
                label={t('portfolio.currentValue')}
                hint={t('portfolio.currentValueHint')}
                value={posCurrentValue}
                onChange={(e) => setPosCurrentValue(e.target.value)}
              />
              <Input
                type="number"
                label={t('portfolio.totalPurchaseCostOptional')}
                hint={
                  posTotalCost.trim()
                    ? t('portfolio.totalPurchaseCostHintFilled')
                    : t('portfolio.totalPurchaseCostHintEmpty')
                }
                value={posTotalCost}
                onChange={(e) => setPosTotalCost(e.target.value)}
              />
              {posNeedsManualQuantity && (
                <Input
                  type="number"
                  label={t('portfolio.manualQuantity')}
                  hint={t('portfolio.manualQuantityHint')}
                  value={posManualQuantity}
                  onChange={(e) => setPosManualQuantity(e.target.value)}
                />
              )}
            </div>
            {posError && <p className="mt-2 text-sm text-danger">{posError}</p>}
            <Button
              className="mt-3"
              onClick={handleCreatePosition}
              disabled={
                createPositionMutation.isPending ||
                !posSelected ||
                !posCurrentValue ||
                (posNeedsManualQuantity && !posManualQuantity)
              }
            >
              {t('common.add')}
            </Button>
          </div>
        )}

        {editingPosition && (
          <div className="mt-4 border-t border-border pt-4">
            <h3 className="mb-2 text-sm font-semibold text-text">
              {t('portfolio.editPosition')}: {editingPosition.instrument.name}
            </h3>
            <p className="mb-3 text-xs text-text-muted">{t('portfolio.editPositionHint')}</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Select
                label={t('portfolio.account')}
                value={editAccountId ?? ''}
                onChange={(e) => setEditAccountId(Number(e.target.value))}
              >
                {accounts.map((account: Account) => (
                  <option key={account.id} value={account.id}>
                    {account.name}
                  </option>
                ))}
              </Select>
              <Input
                type="number"
                label={t('portfolio.currentValue')}
                hint={t('portfolio.currentValueHint')}
                value={editCurrentValue}
                onChange={(e) => setEditCurrentValue(e.target.value)}
              />
              <Input
                type="number"
                label={t('portfolio.totalPurchaseCostOptional')}
                hint={
                  editTotalCost.trim()
                    ? t('portfolio.totalPurchaseCostHintFilled')
                    : t('portfolio.totalPurchaseCostHintEmpty')
                }
                value={editTotalCost}
                onChange={(e) => setEditTotalCost(e.target.value)}
              />
              {editNeedsManualQuantity && (
                <Input
                  type="number"
                  label={t('portfolio.manualQuantity')}
                  hint={t('portfolio.manualQuantityHint')}
                  value={editManualQuantity}
                  onChange={(e) => setEditManualQuantity(e.target.value)}
                />
              )}
            </div>
            {editError && <p className="mt-2 text-sm text-danger">{editError}</p>}
            <div className="mt-3 flex gap-2">
              <Button
                onClick={handleUpdatePosition}
                disabled={
                  updatePositionMutation.isPending ||
                  !editCurrentValue ||
                  (editNeedsManualQuantity && !editManualQuantity)
                }
              >
                {t('common.save')}
              </Button>
              <Button variant="secondary" onClick={cancelEditPosition}>
                {t('common.cancel')}
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Decisions + Analysis (Phase 4) */}
      <DecisionsSection portfolioId={portfolioId} />
      <PortfolioAnalysisSection portfolioId={portfolioId} />

      {/* Transactions */}
      <Card className="mb-6">
        <h2 className="mb-3 text-base font-semibold text-text">
          {t('portfolio.transactionsTitle')}
        </h2>

        {transactionsQuery.data && transactionsQuery.data.items.length === 0 && (
          <EmptyState title={t('portfolio.transactionsEmptyTitle')} />
        )}

        {transactionsQuery.data && transactionsQuery.data.items.length > 0 && (
          <div className="mb-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-text-muted">
                  <th className="py-1 pr-3">{t('portfolio.date')}</th>
                  <th className="py-1 pr-3">{t('portfolio.type')}</th>
                  <th className="py-1 pr-3">{t('portfolio.instrumentName')}</th>
                  <th className="py-1">{t('portfolio.amount')}</th>
                </tr>
              </thead>
              <tbody>
                {transactionsQuery.data.items.map((txn) => (
                  <tr key={txn.id} className="border-t border-border">
                    <td className="py-1.5 pr-3">
                      {formatDate(txn.transacted_at, language, { dateStyle: 'medium' })}
                    </td>
                    <td className="py-1.5 pr-3">{t(`portfolio.txType_${txn.type}`)}</td>
                    <td className="py-1.5 pr-3">{txn.instrument_name ?? '—'}</td>
                    <td className="py-1.5">
                      {formatNumber(txn.amount, language, { maximumFractionDigits: 2 })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeAccountId && (
          <div className="border-t border-border pt-4">
            <h3 className="mb-2 text-sm font-semibold text-text">
              {t('portfolio.logTransaction')}
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Select
                label={t('portfolio.type')}
                value={txType}
                onChange={(e) => {
                  setTxType(e.target.value as TransactionType)
                  setTxInstrumentId(null)
                }}
              >
                {TRANSACTION_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {t(`portfolio.txType_${type}`)}
                  </option>
                ))}
              </Select>
              <Input
                type="date"
                label={t('portfolio.date')}
                value={txDate}
                onChange={(e) => setTxDate(e.target.value)}
              />
              <Input
                type="number"
                label={t('portfolio.fees')}
                value={txFees}
                onChange={(e) => setTxFees(e.target.value)}
              />

              {INSTRUMENT_REQUIRED.includes(txType) && (
                <>
                  <InstrumentPicker
                    selectedId={txInstrumentId}
                    onSelect={(id) => setTxInstrumentId(id)}
                  />
                  <Input
                    type="number"
                    label={t('portfolio.quantity')}
                    value={txQuantity}
                    onChange={(e) => setTxQuantity(e.target.value)}
                  />
                  <Input
                    type="number"
                    label={t('portfolio.price')}
                    value={txPrice}
                    onChange={(e) => setTxPrice(e.target.value)}
                  />
                </>
              )}

              {!INSTRUMENT_REQUIRED.includes(txType) && (
                <Input
                  type="number"
                  label={t('portfolio.amount')}
                  value={txAmount}
                  onChange={(e) => setTxAmount(e.target.value)}
                />
              )}
            </div>
            {txError && <p className="mt-2 text-sm text-danger">{txError}</p>}
            <Button
              className="mt-3"
              onClick={handleCreateTransaction}
              disabled={
                createTransactionMutation.isPending ||
                (INSTRUMENT_REQUIRED.includes(txType) && !txInstrumentId)
              }
            >
              {t('common.add')}
            </Button>
          </div>
        )}
      </Card>

      {activeAccountId && <CsvImportPanel accountId={activeAccountId} />}
    </>
  )
}
