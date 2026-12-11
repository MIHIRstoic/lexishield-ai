import { useNavigate } from 'react-router-dom'
import { FiArrowUpRight, FiFileText, FiShield, FiTarget } from 'react-icons/fi'
import { Badge, Button, Card } from '../components/ui'
import { Footer, Navbar } from '../components/shell'

const features = [
  {
    icon: FiFileText,
    title: 'Smart Clause Detection',
    description:
      'Find important terms and obligations across your agreements with clear, clause-level analysis.',
  },
  {
    icon: FiShield,
    title: 'Risk Scoring',
    description:
      'See a consistent risk score for each clause and understand which terms need attention first.',
  },
  {
    icon: FiTarget,
    title: 'Actionable Insights',
    description:
      'Get plain-English explanations, supporting evidence, and practical recommendations.',
  },
]

export default function HomePage() {
  const navigate = useNavigate()

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 sm:px-6">
        <section className="relative overflow-hidden py-20 text-center sm:py-28">
          <div className="pointer-events-none absolute left-1/2 top-14 -z-10 size-80 -translate-x-1/2 rounded-full bg-indigo-400/20 blur-3xl" />
          <Badge>Enterprise Legal AI v4.0</Badge>
          <h1 className="mx-auto mt-7 max-w-4xl text-4xl font-extrabold tracking-tight sm:text-6xl">
            <span className="gradient-text">
              AI-Powered Contract Analysis &amp; Risk Detection
            </span>
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 text-slate-600 dark:text-slate-300">
            Review contracts with confidence. LexiShield AI identifies important clauses,
            scores potential risks, and explains complex terms in plain English so your team
            can make informed decisions faster.
          </p>
          <div className="mt-9 flex flex-wrap justify-center gap-3">
            <Button size="lg" onClick={() => navigate('/upload')}>
              Analyze a Contract <FiArrowUpRight />
            </Button>
            <Button variant="outline" size="lg" onClick={() => navigate('/dashboard')}>
              Explore Dashboard
            </Button>
          </div>
        </section>

        <section className="grid gap-5 pb-20 md:grid-cols-3">
          {features.map(({ icon: Icon, title, description }) => (
            <Card key={title} className="group transition hover:-translate-y-1 hover:shadow-lg">
              <span className="grid size-12 place-items-center rounded-2xl bg-indigo-100 text-xl text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                <Icon />
              </span>
              <h2 className="mt-5 text-lg font-bold">{title}</h2>
              <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">
                {description}
              </p>
            </Card>
          ))}
        </section>
      </main>
      <div className="mx-auto w-full max-w-7xl px-4 sm:px-6">
        <Footer />
      </div>
    </div>
  )
}
