import { useCallback, useEffect, useState } from 'react'
import { systemApi } from '../services/api'

export function useHealthCheck() {
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await systemApi.getHealth()
      setHealth(data)
    } catch (err) {
      setError(err.message || 'Unable to connect to FactoryFlow backend')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  return { health, loading, error, refresh }
}
