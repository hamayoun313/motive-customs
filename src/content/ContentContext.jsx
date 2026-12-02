import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { fetchSiteContent } from '../api'
import { DEFAULT_PAGES, mergePages } from './defaults'

const ContentContext = createContext(null)

export function ContentProvider({ children }) {
  const [pages, setPages] = useState(DEFAULT_PAGES)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    fetchSiteContent()
      .then((data) => {
        if (!cancelled) setPages(mergePages(data.pages))
      })
      .catch(() => {
        if (!cancelled) setPages(DEFAULT_PAGES)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [])

  const value = useMemo(() => ({
    pages,
    loading,
    site: pages.site,
    home: pages.home,
    services: pages.services,
    about: pages.about,
    contact: pages.contact,
    shop: pages.shop,
    quote: pages.quote,
    customise: pages.customise,
    refresh: async () => {
      const data = await fetchSiteContent()
      const next = mergePages(data.pages)
      setPages(next)
      return next
    },
  }), [pages, loading])

  return (
    <ContentContext.Provider value={value}>
      {children}
    </ContentContext.Provider>
  )
}

export function useSiteContent() {
  const ctx = useContext(ContentContext)
  if (!ctx) throw new Error('useSiteContent outside ContentProvider')
  return ctx
}
