import Link from 'next/link'

export default function Home() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-8">
      <div className="max-w-4xl w-full bg-white rounded-lg shadow-xl p-8">
        <h1 className="text-4xl font-bold text-gray-800 mb-4 text-center">
          Welcome to NeuroSupport
        </h1>
        <p className="text-lg text-gray-600 mb-8 text-center">
          AI-driven mental health support platform
        </p>
        <div className="flex gap-4 justify-center">
          <Link
            href="/auth/login"
            className="px-6 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
          >
            Login
          </Link>
          <Link
            href="/auth/register"
            className="px-6 py-3 bg-calm-600 text-white rounded-lg hover:bg-calm-700 transition-colors"
          >
            Register
          </Link>
        </div>
      </div>
    </main>
  )
}

