'use client'

import { Provider } from 'react-redux'
import { useMemo } from 'react'
import { makeStore } from '@/lib/store'

let store: ReturnType<typeof makeStore> | undefined

function initializeStore() {
  const _store = store ?? makeStore()
  if (typeof window === 'undefined') return _store
  if (!store) store = _store
  return _store
}

export function Providers({ children }: { children: React.ReactNode }) {
  const store = useMemo(() => initializeStore(), [])
  return <Provider store={store}>{children}</Provider>
}

