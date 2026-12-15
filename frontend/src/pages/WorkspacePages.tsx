import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import {
  FiActivity,
  FiArrowUpRight,
  FiCheck,
  FiClock,
  FiFileText,
  FiShield,
  FiUploadCloud,
  FiUser,
} from 'react-icons/fi'
import { Button, Card } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { ApiError, getContracts, getHealth, uploadContract } from '../lib/api'
import { getTier } from '../lib/tiers'

function PageTitle({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return (
    <div className="mb-8">
      <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600 dark:text-indigo-300">
        {eyebrow}
      </p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight">{title}</h1>
      <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">{description}</p>
    </div>
  )
}

function LoadError({ message }: { message: string }) {
  return (
    <Card>
      <p className="font-semibold text-rose-600">Could not load this view</p>
      <p className="mt-2 text-sm text-slate-500">{message}</p>
    </Card>
  )
}

export function DashboardPage() {
  const { data: contracts = [], isLoading, error } = useQuery({
    queryKey: ['contracts'],
    queryFn: () => getContracts(0, 500),
  })

  if (error) return <LoadError message={error.message} />

  const scores = contracts
    .map((contract) => contract.overall_score)
    .filter((score): score is number => typeof score === 'number')
  const averageScore = scores.length
    ? (scores.reduce((total, score) => total + score, 0) / scores.length).toFixed(2)
    : '0.00'
  const needsReview = contracts.filter((contract) =>
    contract.clauses?.some((clause) =>
      clause.risk_level === 'high',
    ),
  ).length

  const metrics = [
    { label: 'Contracts analyzed', value: isLoading ? '—' : contracts.length, icon: FiFileText },
    { label: 'Average risk score', value: isLoading ? '—' : averageScore, icon: FiActivity },
    { label: 'Need review', value: isLoading ? '—' : needsReview, icon: FiShield },
  ]

  return (
    <>
      <PageTitle
        eyebrow="Workspace"
        title="Dashboard"
        description="A live overview of your analyzed contract portfolio."
      />
      <div className="grid gap-4 sm:grid-cols-3">
        {metrics.map(({ label, value, icon: Icon }) => (
          <Card key={label}>
            <div className="flex items-start justify-between">
              <p className="text-sm text-slate-500 dark:text-slate-400">{label}</p>
              <span className="rounded-xl bg-indigo-50 p-2 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">
                <Icon />
              </span>
            </div>
            <p className="mt-5 text-3xl font-bold">{value}</p>
          </Card>
        ))}
      </div>
      <Card className="mt-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold">Recent contracts</h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Reports are loaded directly from the API.
            </p>
          </div>
          <Link to="/upload">
            <Button size="sm">
              Upload Contract <FiArrowUpRight />
            </Button>
          </Link>
        </div>
        {contracts.length ? (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {contracts.slice(0, 5).map((contract) => {
              const tier = getTier(
                contract.clauses.find((clause) => clause.risk_level)?.risk_level,
              )
              return (
                <Link
                  key={contract.id}
                  to={`/contracts/${contract.id}`}
                  className="flex flex-wrap items-center justify-between gap-3 py-4 first:pt-0 last:pb-0"
                >
                  <span>
                    <span className="block font-semibold">{contract.filename}</span>
                    <span className="mt-1 block text-xs text-slate-500">
                      {contract.contract_type || 'Contract'} · {contract.clauses.length} clauses
                    </span>
                  </span>
                  <span className="flex items-center gap-3">
                    <span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${tier.className}`}>
                      {tier.label}
                    </span>
                    <span className="font-semibold">{contract.overall_score?.toFixed(2) ?? '—'}</span>
                  </span>
                </Link>
              )
            })}
          </div>
        ) : (
          <p className="rounded-xl bg-slate-50 p-5 text-sm text-slate-500 dark:bg-slate-900">
            {isLoading ? 'Loading contracts…' : 'No contracts yet. Upload a PDF to get started.'}
          </p>
        )}
      </Card>
    </>
  )
}

const analysisStages = [
  'Validate PDF',
  'Extract text',
  'Screen document',
  'Segment clauses',
  'Classify risks',
  'Build report',
]

function formatFileSize(size: number) {
  return size < 1024 * 1024
    ? `${(size / 1024).toFixed(0)} KB`
    : `${(size / 1024 / 1024).toFixed(2)} MB`
}

export function UploadPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const inputRef = useRef<HTMLInputElement>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [rejectionReason, setRejectionReason] = useState<string | null>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [stage, setStage] = useState(-1)
  const mutation = useMutation({
    mutationFn: uploadContract,
    onSuccess: async (contract) => {
      await queryClient.invalidateQueries({ queryKey: ['contracts'] })
      setStage(analysisStages.length)
      if (contract.status === 'rejected') {
        const reason = contract.rejection_reason || 'This document was not accepted as a contract.'
        setRejectionReason(reason)
        toast.error(reason)
        return
      }
      toast.success('Contract analyzed successfully.')
      navigate(`/contracts/${contract.id}`)
    },
    onError: (error) => {
      setStage(-1)
      toast.error(
        error instanceof ApiError && error.status === 429
          ? 'Upload limit reached — try again in a few minutes.'
          : error.message,
      )
    },
  })
  useEffect(() => {
    if (!mutation.isPending) return
    const timer = window.setInterval(
      () => setStage((current) => Math.min(current + 1, analysisStages.length - 1)),
      450,
    )
    return () => window.clearInterval(timer)
  }, [mutation.isPending])

  const chooseFile = (file?: File) => {
    if (!file) return
    const name = file.name.toLowerCase()
    if (
      file.type !== 'application/pdf'
      && file.type !== 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
      && !name.endsWith('.pdf')
      && !name.endsWith('.docx')
    ) {
      toast.error('Please select a PDF or DOCX file.')
      return
    }
    setRejectionReason(null)
    setSelectedFile(file)
    setStage(-1)
  }

  const submit = () => {
    if (!selectedFile || mutation.isPending) return
    setStage(0)
    mutation.mutate(selectedFile)
  }

  return (
    <>
      <PageTitle
        eyebrow="Analysis"
        title="Upload a contract"
        description="Add a PDF or DOCX to extract clauses, score risks, and create a report."
      />
      <Card>
        <div
          onDragOver={(event) => {
            event.preventDefault()
            setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(event) => {
            event.preventDefault()
            setIsDragging(false)
            chooseFile(event.dataTransfer.files[0])
          }}
          className={`rounded-2xl border-2 border-dashed p-8 text-center transition sm:p-14 ${
            isDragging
              ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/30'
              : 'border-slate-300 dark:border-slate-700'
          }`}
        >
          <span className="mx-auto grid size-14 place-items-center rounded-2xl bg-indigo-100 text-2xl text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
            <FiUploadCloud />
          </span>
          <h2 className="mt-5 text-lg font-bold">Drop your PDF or DOCX here</h2>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          or browse your device · PDF or DOCX · max 10 MB
          </p>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className="sr-only"
            onChange={(event) => chooseFile(event.target.files?.[0])}
          />
          <Button
            variant="outline"
            className="mt-5"
            onClick={() => inputRef.current?.click()}
          >
            Choose PDF or DOCX
          </Button>
          {selectedFile && (
            <p className="mt-4 text-sm font-medium">
              {selectedFile.name} · {formatFileSize(selectedFile.size)}
            </p>
          )}
        </div>
        {rejectionReason && (
          <div className="mt-6 rounded-2xl border border-rose-200 bg-rose-50 p-5 dark:border-rose-900 dark:bg-rose-950/30">
            <p className="font-semibold text-rose-700 dark:text-rose-300">Document rejected</p>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{rejectionReason}</p>
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => {
                setRejectionReason(null)
                setSelectedFile(null)
                inputRef.current?.click()
              }}
            >
              Try another document
            </Button>
          </div>
        )}
        {stage >= 0 && (
          <ol className="mt-7 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {analysisStages.map((label, index) => {
              const complete = stage > index
              const active = stage === index
              return (
                <li
                  key={label}
                  className={`flex items-center gap-3 rounded-xl border p-3 text-sm ${
                    complete || active
                      ? 'border-indigo-200 bg-indigo-50 dark:border-indigo-900 dark:bg-indigo-950/30'
                      : 'border-slate-200 dark:border-slate-800'
                  }`}
                >
                  <span className="grid size-7 place-items-center rounded-full bg-white text-xs font-bold text-indigo-700 dark:bg-slate-900 dark:text-indigo-300">
                    {complete ? <FiCheck /> : index + 1}
                  </span>
                  {label}
                  {active && <span className="ml-auto text-xs text-indigo-600">In progress</span>}
                </li>
              )
            })}
          </ol>
        )}
        <div className="mt-6 flex justify-end">
          <Button
            size="lg"
            disabled={!selectedFile}
            isLoading={mutation.isPending}
            onClick={submit}
          >
            Analyze PDF
          </Button>
        </div>
      </Card>
    </>
  )
}

export function HistoryPage() {
  const { data: contracts = [], isLoading, error } = useQuery({
    queryKey: ['contracts'],
    queryFn: () => getContracts(0, 500),
  })
  if (error) return <LoadError message={error.message} />

  return (
    <>
      <PageTitle
        eyebrow="Workspace"
        title="Contract history"
        description="Browse saved analysis reports and reopen a contract at any time."
      />
      <Card className="overflow-x-auto">
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading history…</p>
        ) : contracts.length ? (
          <table className="w-full min-w-[600px] text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="pb-4 font-semibold">Contract</th>
                <th className="pb-4 font-semibold">Type</th>
                <th className="pb-4 font-semibold">Score</th>
                <th className="pb-4 font-semibold">Clauses</th>
                <th className="pb-4 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {contracts.map((contract) => (
                <tr key={contract.id}>
                  <td className="py-4 pr-3">
                    <Link className="font-semibold text-indigo-700 hover:underline dark:text-indigo-300" to={`/contracts/${contract.id}`}>
                      {contract.filename}
                    </Link>
                  </td>
                  <td className="py-4 pr-3">{contract.contract_type || '—'}</td>
                  <td className="py-4 pr-3">{contract.overall_score?.toFixed(2) ?? '—'}</td>
                  <td className="py-4 pr-3">{contract.clauses.length}</td>
                  <td className="py-4 capitalize">{contract.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-sm text-slate-500">No saved reports yet.</p>
        )}
      </Card>
    </>
  )
}

export function ProfilePage() {
  const { user, token } = useAuth()
  const { data: health, isLoading, error } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
  })

  return (
    <>
      <PageTitle
        eyebrow="Account"
        title="Profile"
        description="Your demo workspace identity and API connection status."
      />
      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <span className="grid size-12 place-items-center rounded-2xl bg-indigo-100 text-xl text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
            <FiUser />
          </span>
          <h2 className="mt-5 text-lg font-bold">{user?.name || 'Guest'}</h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{user?.email || 'Not signed in'}</p>
          <p className="mt-5 text-xs text-slate-500">Authentication: demo session</p>
          <p className="mt-1 font-mono text-xs text-slate-500">
            Token: {token ? '••••••••••••' : 'Not available'}
          </p>
        </Card>
        <Card>
          <span className="grid size-12 place-items-center rounded-2xl bg-emerald-100 text-xl text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
            <FiActivity />
          </span>
          <h2 className="mt-5 text-lg font-bold">API connection</h2>
          {isLoading ? (
            <p className="mt-2 text-sm text-slate-500">Checking service health…</p>
          ) : error ? (
            <p className="mt-2 text-sm text-rose-600">{error.message}</p>
          ) : (
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Status: <strong className="capitalize">{health?.status}</strong>
              <br />
              Classifier: <strong>{health?.classifier}</strong>
            </p>
          )}
        </Card>
      </div>
      <p className="mt-5 flex items-center gap-2 text-xs text-slate-500">
        <FiClock /> Demo profile details are local to this session.
      </p>
    </>
  )
}
