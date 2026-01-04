'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useSelector } from 'react-redux'
import type { RootState } from '@/lib/store'
import { logout } from '@/lib/store/slices/authSlice'
import { useDispatch } from 'react-redux'
import type { AppDispatch } from '@/lib/store'

export default function DashboardPage() {
  const router = useRouter()
  const dispatch = useDispatch<AppDispatch>()
  const { user, isAuthenticated } = useSelector((state: RootState) => state.auth)

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/auth/login')
    }
  }, [isAuthenticated, router])

  const handleLogout = () => {
    dispatch(logout())
    router.push('/')
  }

  if (!isAuthenticated) {
    return null
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="max-w-6xl mx-auto">
        <div className="bg-white rounded-lg shadow-xl p-8">
          <div className="flex justify-between items-center mb-6">
            <h1 className="text-3xl font-bold text-gray-800">
              Welcome to NeuroSupport
            </h1>
            <button
              onClick={handleLogout}
              className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
            >
              Logout
            </button>
          </div>

          <div className="space-y-4">
            <div className="p-4 bg-gray-50 rounded-lg">
              <h2 className="text-xl font-semibold text-gray-700 mb-2">User Information</h2>
              <p className="text-gray-600">
                <strong>Email:</strong> {user?.email || 'Loading...'}
              </p>
              <p className="text-gray-600">
                <strong>Name:</strong> {user?.first_name} {user?.last_name}
              </p>
              <p className="text-gray-600">
                <strong>Role:</strong> {user?.role || 'N/A'}
              </p>
            </div>

            <div className="p-4 bg-blue-50 rounded-lg">
              <h2 className="text-xl font-semibold text-gray-700 mb-2">Dashboard</h2>
              <p className="text-gray-600">
                This is your dashboard. More features coming soon!
              </p>
            </div>
          </div>
        </div>
      </div>
    </main>
  )
}

