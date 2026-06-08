import { useState, useEffect, useCallback } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import ProductCard from '../components/ProductCard'
import Spinner from '../components/Spinner'
import { searchProducts } from '../api/client'

const STYLES = [
  { value: '', label: 'All Styles' },
  { value: 'old-money',       label: 'Old Money' },
  { value: 'luxury',          label: 'Luxury' },
  { value: 'formal',          label: 'Formal' },
  { value: 'business-casual', label: 'Business Casual' },
  { value: 'smart-casual',    label: 'Smart Casual' },
  { value: 'streetwear',      label: 'Streetwear' },
  { value: 'minimalist',      label: 'Minimalist' },
]
const COLORS = [
  { value: '', label: 'All Colors' },
  { value: 'white', label: 'White' },
  { value: 'navy',  label: 'Navy' },
  { value: 'grey',  label: 'Grey' },
  { value: 'brown', label: 'Brown' },
  { value: 'beige', label: 'Beige' },
  { value: 'black', label: 'Black' },
  { value: 'cream', label: 'Cream' },
]

export default function Search() {
  const [params, setParams] = useSearchParams()
  const [input,  setInput]  = useState(params.get('q') ?? '')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState(null)
  const [searched, setSearched] = useState(false)

  const q     = params.get('q')     ?? ''
  const style = params.get('style') ?? ''
  const color = params.get('color') ?? ''

  const doSearch = useCallback(async (qv, sv, cv) => {
    if (!qv.trim()) return
    setLoading(true)
    setError(null)
    try {
      const data = await searchProducts(qv.trim(), sv, cv)
      setResults(Array.isArray(data) ? data : [])
      setSearched(true)
    } catch {
      setError('Search failed. Make sure the API is running.')
      setResults([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    setInput(q)
    if (q) doSearch(q, style, color)
  }, [q, style, color]) // eslint-disable-line react-hooks/exhaustive-deps

  function handleSubmit(e) {
    e.preventDefault()
    const next = new URLSearchParams(params)
    if (input.trim()) { next.set('q', input.trim()) } else { next.delete('q') }
    next.delete('style'); next.delete('color')
    setParams(next)
  }

  function setFilter(key, val) {
    const next = new URLSearchParams(params)
    if (val) { next.set(key, val) } else { next.delete(key) }
    setParams(next)
  }

  return (
    <>
      {/* ── Sticky controls ── */}
      <div className="search-controls">
        <div className="search-controls__inner">
          <form className="search-bar" style={{ flex: 1 }} onSubmit={handleSubmit}>
            <input
              type="text"
              placeholder="Search products, brands, styles…"
              value={input}
              onChange={e => setInput(e.target.value)}
            />
            <button type="submit">Search</button>
          </form>
          <div className="search-filters">
            <select
              className="select"
              value={style}
              onChange={e => setFilter('style', e.target.value)}
            >
              {STYLES.map(s => <option key={s.value} value={s.value}>{s.label}</option>)}
            </select>
            <select
              className="select"
              value={color}
              onChange={e => setFilter('color', e.target.value)}
            >
              {COLORS.map(c => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
          </div>
        </div>
      </div>

      <div className="container section">
        {/* ── Before first search ── */}
        {!q && !searched && (
          <div className="search-empty">
            <div className="search-empty__icon">🔍</div>
            <h2 className="search-empty__title">Start exploring</h2>
            <p>Type a product name, brand, or style above to search the catalogue.</p>
            <div style={{ marginTop: '1.5rem', display: 'flex', gap: '.5rem', justifyContent: 'center', flexWrap: 'wrap' }}>
              {['white shirt', 'blazer', 'loafers', 'trench coat'].map(s => (
                <button
                  key={s}
                  className="btn btn--outline btn--sm"
                  onClick={() => { setInput(s); setParams({ q: s }) }}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* ── Loading ── */}
        {loading && <Spinner />}

        {/* ── Error ── */}
        {error && (
          <div className="error-state">
            <div className="error-state__icon">⚠️</div>
            <div className="error-state__title">{error}</div>
          </div>
        )}

        {/* ── Results ── */}
        {!loading && !error && searched && (
          <>
            <div className="results-header">
              <p className="results-count">
                {results.length === 0
                  ? `No results for "${q}"`
                  : `${results.length} result${results.length !== 1 ? 's' : ''} for "${q}"`}
                {style && <> · style: <strong>{style}</strong></>}
                {color && <> · color: <strong>{color}</strong></>}
              </p>
              {(style || color) && (
                <button className="btn btn--outline btn--sm" onClick={() => setParams({ q })}>
                  Clear filters
                </button>
              )}
            </div>

            {results.length > 0 ? (
              <div className="product-grid">
                {results.map(p => <ProductCard key={p.id} product={p} />)}
              </div>
            ) : (
              <div className="empty-state">
                <div className="empty-state__icon">🕵️</div>
                <div className="empty-state__title">No products found</div>
                <p style={{ fontSize: '.875rem', marginBottom: '1rem' }}>
                  Try a different keyword or{' '}
                  <Link to="/browse" style={{ color: 'var(--gold)' }}>browse by style</Link>.
                </p>
              </div>
            )}
          </>
        )}
      </div>
    </>
  )
}
