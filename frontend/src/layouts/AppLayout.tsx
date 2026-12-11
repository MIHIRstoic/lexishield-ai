import type { PropsWithChildren } from 'react'
import { Footer, Navbar, Sidebar } from '../components/shell'

export default function AppLayout({ children }: PropsWithChildren) {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-8 px-4 py-8 sm:px-6">
        <Sidebar />
        <main className="min-w-0 flex-1">{children}</main>
      </div>
      <div className="mx-auto w-full max-w-7xl px-4 sm:px-6">
        <Footer />
      </div>
    </div>
  )
}
