import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { FiArrowLeft, FiExternalLink, FiFileText } from 'react-icons/fi'
import { Badge, Card } from '../components/ui'
import { getContractReport, getRiskCategories } from '../lib/api'
import { getTier } from '../lib/tiers'
import type { Clause, RiskLevel } from '../types/api'

const levels: RiskLevel[] = ['critical', 'high', 'medium', 'low']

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
  const boundedScore = Math.min(100, Math.max(0, score))
  return (
    <div className="flex flex-col items-center">
      <div
        className="grid size-40 place-items-center rounded-full"
        style={{
          background: `conic-gradient(#4f46e5 ${boundedScore * 3.6}deg, rgb(226 232 240) ${boundedScore * 3.6}deg)`,
        }}
        role="img"
        aria-label={`Overall risk score ${score.toFixed(1)} out of 100`}
      >
        <div className="grid size-32 place-items-center rounded-full bg-white text-center dark:bg-slate-950">
          <span>
            <strong className="block text-3xl">{score.toFixed(1)}</strong>
            <span className="text-xs text-slate-500">out of 100</span>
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
  const { data: contract, isLoading, error } = useQuery({
    queryKey: ['contract', id],
    queryFn: () => getContractReport(id),
    enabled: Boolean(id),
  })

  if (isLoading) return <p className="text-sm text-slate-500">Loading report…</p>
  if (error || !contract) return <ContractError message={error?.message || 'Contract was not found.'} />

  const tierCounts: Record<RiskLevel, number> = { critical: 0, high: 0, medium: 0, low: 0 }
  contract.clauses.forEach((clause) => {
    if (clause.risk_level) tierCounts[clause.risk_level] += 1
  })
  const overallLevel =
    levels.find((level) => tierCounts[level] > 0) || 'low'
  const overallScore = contract.overall_score ?? 0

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
        <Badge>{contract.classifier_used || 'Analysis complete'}</Badge>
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

          <Card className="mt-6 overflow-x-auto">
            <h2 className="mb-5 text-lg font-bold">Analyzed clauses</h2>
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
                  {contract.clauses.map((clause) => {
                    const tier = getTier(clause.risk_level)
                    return (
                      <tr key={clause.id}>
                        <td className="py-4 pr-3">
                          <span className="font-semibold">
                            {clause.clause_number ? `${clause.clause_number}. ` : ''}
                            {clause.heading || 'Clause'}
                          </span>
                          <span className="mt-1 block max-w-xl truncate text-xs text-slate-500">{clause.text}</span>
                        </td>
                        <td className="py-4 pr-3">{clause.clause_type?.replaceAll('_', ' ') || 'Unclassified'}</td>
                        <td className="py-4 pr-3">{clause.confidence == null ? '—' : `${(clause.confidence * 100).toFixed(0)}%`}</td>
                        <td className="py-4 pr-3">{clause.risk_score?.toFixed(1) ?? '—'}</td>
                        <td className="py-4 pr-3">
                          <span className={`rounded-full border px-2 py-1 text-xs font-semibold ${tier.className}`}>
                            {tier.label}
                          </span>
                        </td>
                        <td className="py-4">
                          <Link
                            aria-label={`View ${clause.heading || 'clause'} details`}
                            className="text-indigo-600 hover:text-indigo-800 dark:text-indigo-300"
                            to={`/contracts/${contract.id}/clauses/${clause.id}`}
                          >
                            <FiExternalLink />
                          </Link>
                        </td>
                      </tr>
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
            {tier.label} · {clause.risk_score?.toFixed(1) ?? '—'}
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
