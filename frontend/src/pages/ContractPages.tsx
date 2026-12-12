import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { FiArrowLeft, FiChevronDown, FiDownload, FiExternalLink, FiFileText, FiX } from 'react-icons/fi'
import { Badge, Card } from '../components/ui'
import { getContractReport, getDownloadUrl, getRiskCategories } from '../lib/api'
import { getTier } from '../lib/tiers'
import type { Clause, RiskLevel } from '../types/api'

const levels: RiskLevel[] = ['high', 'medium', 'low']

function ContractError({ message }: { message: string }) {
  return (
    <Card>
      <p className="font-semibold text-rose-600">Could not load contract</p>
      <p className="mt-2 text-sm text-slate-500">{message}</p>
      <Link to="/history" className="mt-4 inline-flex items-center gap-2 text-sm text-indigo-600">
        <FiArrowLeft /> Back to history
      </Link>
    </Card>
  )
}

function RiskGauge({ score, level }: { score: number; level?: string | null }) {
  const tier = getTier(level)
  const boundedScore = Math.min(1, Math.max(0, score))
  return (
    <div className="flex flex-col items-center">
      <div
        className="grid size-40 place-items-center rounded-full"
        style={{
          background: `conic-gradient(#4f46e5 ${boundedScore * 360}deg, rgb(226 232 240) ${boundedScore * 360}deg)`,
        }}
        role="img"
        aria-label={`Overall risk score ${score.toFixed(2)} of 1`}
      >
        <div className="grid size-32 place-items-center rounded-full bg-white text-center dark:bg-slate-950">
          <span>
            <strong className="block text-3xl">{score.toFixed(2)}</strong>
            <span className="text-xs text-slate-500">of 1</span>
          </span>
        </div>
      </div>
      <span className={`mt-4 rounded-full border px-3 py-1 text-xs font-semibold ${tier.className}`}>
        {tier.label} risk
      </span>
    </div>
  )
}

export function ContractPage() {
  const { id = '' } = useParams()
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [expandedClause, setExpandedClause] = useState<string | null>(null)
  const { data: contract, isLoading, error } = useQuery({
    queryKey: ['contract', id],
    queryFn: () => getContractReport(id),
    enabled: Boolean(id),
  })

  if (isLoading) return <p className="text-sm text-slate-500">Loading report…</p>
  if (error || !contract) return <ContractError message={error?.message || 'Contract was not found.'} />

  const tierCounts: Record<RiskLevel, number> = { high: 0, medium: 0, low: 0 }
  contract.clauses.forEach((clause) => {
    if (clause.risk_level) tierCounts[clause.risk_level] += 1
  })
  const overallLevel =
    levels.find((level) => tierCounts[level] > 0) || 'low'
  const overallScore = contract.overall_score ?? 0
  const categoryOptions = Array.from(new Set(contract.clauses.map((clause) => clause.clause_type).filter(Boolean))) as string[]
  const filteredClauses = contract.clauses.filter((clause) => {
    const categoryMatches = categoryFilter === 'all' || clause.clause_type === categoryFilter
    const severityMatches = severityFilter === 'all' || clause.risk_level === severityFilter
    return categoryMatches && severityMatches
  })
  const distribution = levels.map((level) => ({ level, count: tierCounts[level] }))

  return (
    <>
      <Link to="/history" className="mb-5 inline-flex items-center gap-2 text-sm text-slate-500 hover:text-indigo-600">
        <FiArrowLeft /> All contracts
      </Link>
      <div className="mb-7 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600 dark:text-indigo-300">
            Analysis report
          </p>
          <h1 className="mt-2 break-all text-3xl font-bold tracking-tight">{contract.filename}</h1>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            {contract.contract_type || 'Contract'} · {contract.page_count ?? '—'} pages · {contract.domain || 'Domain pending'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge>{contract.classifier_used || 'Analysis complete'}</Badge>
          <a
            href={getDownloadUrl(contract.id)}
            download
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <FiDownload /> Download
          </a>
        </div>
      </div>

      {contract.status === 'rejected' ? (
        <Card>
          <h2 className="font-bold">Document not accepted</h2>
          <p className="mt-2 text-sm text-slate-500">
            This document did not meet the supported legal-domain threshold.
          </p>
        </Card>
      ) : (
        <>
          <div className="grid gap-5 md:grid-cols-[minmax(220px,0.8fr)_1.2fr]">
            <Card className="grid place-items-center">
              <RiskGauge score={overallScore} level={overallLevel} />
            </Card>
            <Card>
              <h2 className="mb-5 text-lg font-bold">Clause risk tiers</h2>
              <div className="grid grid-cols-2 gap-3">
                {levels.map((level) => {
                  const tier = getTier(level)
                  return (
                    <div key={level} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                      <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${tier.className}`}>
                        {tier.label}
                      </span>
                      <p className="mt-3 text-2xl font-bold">{tierCounts[level]}</p>
                      <p className="text-xs text-slate-500">clauses</p>
                    </div>
                  )
                })}
              </div>
              <div className="mt-5 grid gap-2 text-sm sm:grid-cols-2">
                <p><span className="text-slate-500">Domain:</span> {contract.domain || '—'}</p>
                <p><span className="text-slate-500">Classifier:</span> {contract.classifier_used || '—'}</p>
              </div>
            </Card>
          </div>

          {contract.missing_protections?.length ? (
            <Card className="mt-6">
              <h2 className="font-bold">Missing protections</h2>
              <div className="mt-3 flex flex-wrap gap-2">
                {contract.missing_protections.map((category) => (
                  <Badge key={category}>{category.replaceAll('_', ' ')}</Badge>
                ))}
              </div>
            </Card>
          ) : null}

          <Card className="mt-6">
            <h2 className="mb-4 text-lg font-bold">Risk distribution</h2>
            <div className="space-y-3">
              {distribution.map(({ level, count }) => {
                const tier = getTier(level)
                const width = contract.clauses.length ? (count / contract.clauses.length) * 100 : 0
                return (
                  <div key={level} className="grid grid-cols-[70px_1fr_30px] items-center gap-3 text-sm">
                    <span className="font-medium">{tier.label}</span>
                    <div className="h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                      <div className="h-full rounded-full bg-current" style={{ width: `${width}%`, color: level === 'high' ? '#e11d48' : level === 'medium' ? '#d97706' : '#059669' }} />
                    </div>
                    <span className="text-right text-slate-500">{count}</span>
                  </div>
                )
              })}
            </div>
          </Card>

          <Card className="mt-6 overflow-x-auto">
            <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold">Analyzed clauses</h2>
                <p className="mt-1 text-sm text-slate-500">{filteredClauses.length} of {contract.clauses.length} clauses</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Filter by category"
                  value={categoryFilter}
                  onChange={(event) => setCategoryFilter(event.target.value)}
                  className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  <option value="all">All categories</option>
                  {categoryOptions.map((category) => (
                    <option key={category} value={category}>{category.replaceAll('_', ' ')}</option>
                  ))}
                </select>
                <select
                  aria-label="Filter by severity"
                  value={severityFilter}
                  onChange={(event) => setSeverityFilter(event.target.value)}
                  className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  <option value="all">All severity</option>
                  {levels.map((level) => <option key={level} value={level}>{getTier(level).label}</option>)}
                </select>
                {(categoryFilter !== 'all' || severityFilter !== 'all') && (
                  <button
                    type="button"
                    onClick={() => { setCategoryFilter('all'); setSeverityFilter('all') }}
                    className="inline-flex items-center gap-1 rounded-xl px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                  >
                    <FiX /> Clear
                  </button>
                )}
              </div>
            </div>
            {contract.clauses.length ? (
              <table className="w-full min-w-[700px] text-left text-sm">
                <thead className="text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="pb-3">Clause</th>
                    <th className="pb-3">Category</th>
                    <th className="pb-3">Confidence</th>
                    <th className="pb-3">Risk score</th>
                    <th className="pb-3">Level</th>
                    <th className="pb-3" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {filteredClauses.map((clause) => {
                    const tier = getTier(clause.risk_level)
                    const clauseKey = String(clause.id ?? clause.clause_id)
                    const expanded = expandedClause === clauseKey
                    return (
                      <>
                      <tr key={clauseKey}>
                        <td className="py-4 pr-3">
                          <span className="font-semibold">
                            {clause.clause_number ? `${clause.clause_number}. ` : ''}
                            {clause.heading || 'Clause'}
                          </span>
                          <span className="mt-1 block max-w-xl truncate text-xs text-slate-500">{clause.text}</span>
                        </td>
                        <td className="py-4 pr-3">{clause.clause_type?.replaceAll('_', ' ') || 'Unclassified'}</td>
                        <td className="py-4 pr-3">{clause.confidence == null ? '—' : `${(clause.confidence * 100).toFixed(0)}%`}</td>
                        <td className="py-4 pr-3">{clause.risk_score?.toFixed(2) ?? '—'}</td>
                        <td className="py-4 pr-3">
                          <span className={`rounded-full border px-2 py-1 text-xs font-semibold ${tier.className}`}>
                            {tier.label}
                          </span>
                        </td>
                        <td className="py-4">
                          <button
                            type="button"
                            aria-expanded={expanded}
                            aria-label={`${expanded ? 'Collapse' : 'Expand'} ${clause.heading || 'clause'} details`}
                            onClick={() => setExpandedClause(expanded ? null : clauseKey)}
                            className="inline-flex items-center gap-1 text-indigo-600 hover:text-indigo-800 dark:text-indigo-300"
                          >
                            <FiChevronDown className={expanded ? 'rotate-180 transition-transform' : 'transition-transform'} />
                          </button>
                        </td>
                      </tr>
                      {expanded && (
                        <tr key={`${clauseKey}-expanded`}>
                          <td colSpan={6} className="bg-slate-50 px-4 py-4 dark:bg-slate-900/60">
                            <p className="whitespace-pre-wrap text-sm leading-6 text-slate-700 dark:text-slate-200">{clause.text}</p>
                            {clause.risks.length ? (
                              <div className="mt-3 space-y-2">
                                {clause.risks.map((risk, index) => (
                                  <div key={risk.id ?? index} className="rounded-lg border border-slate-200 p-3 text-sm dark:border-slate-800">
                                    {risk.rule_id && <span className="mr-2 font-mono text-xs text-indigo-600 dark:text-indigo-300">{risk.rule_id}</span>}
                                    <strong>{risk.risk_type}</strong>
                                    {risk.reason && <p className="mt-1 text-slate-600 dark:text-slate-300">{risk.reason}</p>}
                                    {risk.recommendation && <p className="mt-1"><strong>Suggested action:</strong> {risk.recommendation}</p>}
                                  </div>
                                ))}
                              </div>
                            ) : null}
                            <Link
                              to={`/contracts/${contract.id}/clauses/${clause.id}`}
                              className="mt-3 inline-flex items-center gap-1 text-sm text-indigo-600"
                            >
                              <FiExternalLink /> View clause page
                            </Link>
                          </td>
                        </tr>
                      )}
                      </>
                    )
                  })}
                </tbody>
              </table>
            ) : (
              <p className="text-sm text-slate-500">No clauses were saved for this report.</p>
            )}
          </Card>
        </>
      )}
    </>
  )
}

function highlightEvidence(text: string, evidence?: string | null) {
  if (!evidence) return text
  const index = text.toLowerCase().indexOf(evidence.toLowerCase())
  if (index < 0) return text
  return (
    <>
      {text.slice(0, index)}
      <mark className="rounded bg-amber-200 px-0.5 text-slate-900 dark:bg-amber-400">
        {text.slice(index, index + evidence.length)}
      </mark>
      {text.slice(index + evidence.length)}
    </>
  )
}

export function ClausePage() {
  const { id = '', clauseId = '' } = useParams()
  const { data: contract, isLoading, error } = useQuery({
    queryKey: ['contract', id],
    queryFn: () => getContractReport(id),
    enabled: Boolean(id),
  })
  const { data: categories = [] } = useQuery({
    queryKey: ['risk-categories'],
    queryFn: getRiskCategories,
  })
  if (isLoading) return <p className="text-sm text-slate-500">Loading clause…</p>
  if (error || !contract) return <ContractError message={error?.message || 'Contract was not found.'} />

  const clause: Clause | undefined = contract.clauses.find(
    (item) => String(item.id ?? item.clause_id) === clauseId,
  )
  if (!clause) return <ContractError message="Clause was not found in this report." />
  const firstEvidence = clause.risks.find((risk) => risk.evidence)?.evidence
  const tier = getTier(clause.risk_level)
  const category = categories.find((item) => item.key === clause.clause_type)
  const signals =
    clause.signals?.length
      ? clause.signals
      : category?.keywords.filter((keyword) => clause.text.toLowerCase().includes(keyword)) || []
  const explanation =
    clause.explanation ||
    (category
      ? `${category.explanation} Confidence ${((clause.confidence || 0) * 100).toFixed(0)}%. Severity ${category.level}. ${
          signals.length
            ? `Evidence: ${signals.join(' + ')}.`
            : 'No keyword evidence; relying on classifier score.'
        }`
      : 'No explanation was saved for this clause.')
  const alternatives =
    clause.alternatives?.length
      ? clause.alternatives
      : categories
          .filter((item) => item.key !== clause.clause_type && item.key !== 'other')
          .map((item) => {
            const matches = item.keywords.filter((keyword) =>
              clause.text.toLowerCase().includes(keyword),
            )
            return {
              label: item.label,
              score: Math.min(1, matches.length / Math.sqrt(Math.max(1, item.keywords.length))),
            }
          })
          .sort((left, right) => right.score - left.score)
          .slice(0, 3)

  return (
    <>
      <Link to={`/contracts/${contract.id}`} className="mb-5 inline-flex items-center gap-2 text-sm text-slate-500 hover:text-indigo-600">
        <FiArrowLeft /> Back to report
      </Link>
      <div className="mb-7">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600 dark:text-indigo-300">
          Clause {clause.clause_number || clause.id}
        </p>
        <h1 className="mt-2 text-3xl font-bold">{clause.heading || clause.clause_type || 'Clause details'}</h1>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${tier.className}`}>
            {tier.label} · {clause.risk_score?.toFixed(2) ?? '—'}
          </span>
          <span className="text-sm text-slate-500">
            Confidence {clause.confidence == null ? '—' : `${(clause.confidence * 100).toFixed(0)}%`}
          </span>
        </div>
      </div>
      <div className="grid gap-5">
        <Card>
          <h2 className="mb-3 flex items-center gap-2 font-bold">
            <FiFileText /> Clause text
          </h2>
          <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700 dark:text-slate-200">
            {highlightEvidence(clause.text, firstEvidence)}
          </p>
          {firstEvidence && (
            <p className="mt-4 text-xs text-slate-500">
              Highlighted text is evidence referenced by the risk analysis.
            </p>
          )}
        </Card>
        <div className="grid gap-5 md:grid-cols-2">
          <Card>
            <h2 className="font-bold">Analysis explanation</h2>
            <p className="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-300">
              {explanation}
            </p>
            <h3 className="mt-5 text-sm font-semibold">Matched signals</h3>
            <div className="mt-2 flex flex-wrap gap-2">
              {signals.length ? (
                signals.map((signal, index) => <Badge key={`${signal}-${index}`}>{signal}</Badge>)
              ) : (
                <span className="text-sm text-slate-500">No keyword signals recorded.</span>
              )}
            </div>
          </Card>
          <Card>
            <h2 className="font-bold">Alternative categories</h2>
            <ul className="mt-3 space-y-2">
              {alternatives.map((alternative, index) => (
                <li key={`${alternative.label}-${index}`} className="flex justify-between gap-3 text-sm">
                  <span>{alternative.label}</span>
                  <span className="text-slate-500">{(alternative.score * 100).toFixed(0)}%</span>
                </li>
              ))}
              {!alternatives.length && (
                <li className="text-sm text-slate-500">No alternatives available.</li>
              )}
            </ul>
          </Card>
        </div>
        <Card>
          <h2 className="mb-4 font-bold">Risk findings</h2>
          {clause.risks.length ? (
            <div className="space-y-3">
              {clause.risks.map((risk, index) => (
                <div key={risk.id ?? index} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-semibold">{risk.risk_type}</h3>
                    <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${getTier(risk.risk_level).className}`}>
                      {getTier(risk.risk_level).label}
                    </span>
                  </div>
                  {risk.reason && <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{risk.reason}</p>}
                  {risk.recommendation && (
                    <p className="mt-2 text-sm"><strong>Suggested action:</strong> {risk.recommendation}</p>
                  )}
                  {risk.evidence && <blockquote className="mt-3 border-l-2 border-indigo-400 pl-3 text-xs text-slate-500">“{risk.evidence}”</blockquote>}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No separate risk findings were generated.</p>
          )}
        </Card>
      </div>
    </>
  )
}
