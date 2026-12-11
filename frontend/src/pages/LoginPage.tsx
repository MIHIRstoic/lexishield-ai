import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { FiLock, FiMail, FiShield } from 'react-icons/fi'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { Button, Card, Input } from '../components/ui'
import { MOCK_TOKEN, MOCK_USER, useAuth } from '../context/AuthContext'

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
})
type LoginValues = z.infer<typeof loginSchema>

export default function LoginPage() {
  const { signIn } = useAuth()
  const navigate = useNavigate()
  const [isLoading, setIsLoading] = useState(false)
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: MOCK_USER.email, password: MOCK_TOKEN },
  })

  const onSubmit = async ({ email, password }: LoginValues) => {
    setIsLoading(true)
    try {
      if (await signIn(email, password)) navigate('/dashboard')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center px-4 py-12">
      <Card className="w-full max-w-md p-8">
        <Link to="/" className="mb-8 inline-flex items-center gap-2 font-extrabold">
          <span className="grid size-10 place-items-center rounded-xl bg-indigo-600 text-white">
            <FiShield />
          </span>
          LexiShield AI
        </Link>
        <h1 className="text-2xl font-bold">Welcome back</h1>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Sign in to review your contract workspace.
        </p>
        <form className="mt-7 space-y-5" onSubmit={handleSubmit(onSubmit)} noValidate>
          <label className="block space-y-2 text-sm font-medium">
            Email address
            <Input
              type="email"
              autoComplete="email"
              icon={<FiMail />}
              error={errors.email?.message}
              {...register('email')}
            />
          </label>
          <label className="block space-y-2 text-sm font-medium">
            Password
            <Input
              type="password"
              autoComplete="current-password"
              icon={<FiLock />}
              error={errors.password?.message}
              {...register('password')}
            />
          </label>
          <Button type="submit" className="w-full" size="lg" isLoading={isLoading}>
            Sign In
          </Button>
        </form>
        <p className="mt-5 text-xs text-slate-500 dark:text-slate-400">
          Demo access is prefilled for Alex Rivera.
        </p>
      </Card>
    </main>
  )
}
