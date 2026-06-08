import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import ProductCard from '../components/ProductCard'
import Spinner from '../components/Spinner'
import { getStats, getByStyle } from '../api/client'

const STYLE_PILLS = [
  { slug: 'old-money',       label: 'Old Money' },
  { slug: 'luxury',          label: 'Luxury' },
  { slug: 'minimalist',      label: 'Minimalist' },
  { slug: 'business-casual', label: 'Business Casual' },
  { slug: 'formal',          label: 'Formal' },
  { slug: 'streetwear',      label: 'Streetwear' },
]

export default function Home() {
  const [query, setQuery]       = useState('')
  const [stats, setStats]       = useState(null)
  const [featured, setFeatured] = useState([])
  const [loading, setLoading]   = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    Promise.all([
      getStats().catch(() => null),
      getByStyle('old-money', 8).catch(() => []),
    ]).then(([s, f]) => {
      setStats(s)
      setFeatured(Array.isArray(f) ? f : [])
    }).finally(() => setLoading(false))
  }, [])

  function handleSearch(e) {
    e.preventDefault()
    if (query.trim()) navigate(`/search?q=${encodeURIComponent(query.trim())}`)
  }

  return (
    <>
      {/* ── Hero ── */}
      <section className="hero">
        <p className="hero__eyebrow">Fashion Intelligence Platform</p>
        <h1 className="hero__title">
          Discover. Compare.<br /><em>Style with Intelligence.</em>
        </h1>
        <p className="hero__sub">
          Search millions of products across top retailers, compare prices in real time,
          and unlock AI-powered outfit recommendations.
        </p>

        <form className="hero__search" onSubmit={handleSearch}>
          <div className="search-bar">
            <input
              type="text"
              placeholder="Search products, brands, styles…"
              value={query}
              onChange={e => setQuery(e.target.value)}
              autoFocus
            />
            <button type="submit">Search</button>
          </div>
        </form>

        <div className="hero__pills">
          {STYLE_PILLS.map(p => (
            <Link key={p.slug} to={`/browse?style=${p.slug}`} className="hero__pill">
              {p.label}
            </Link>
          ))}
        </div>
      </section>

      {/* ── Stats bar ── */}
      {stats && (
        <div className="stats-bar">
          <div className="stats-bar__inner">
            <div className="stat">
              <div className="stat__value">{stats.products.toLocaleString()}</div>
              <div className="stat__label">Products</div>
            </div>
            <div className="stat">
              <div className="stat__value">{stats.brands.toLocaleString()}</div>
              <div className="stat__label">Brands</div>
            </div>
            <div className="stat">
              <div className="stat__value">{stats.retailers.toLocaleString()}</div>
              <div className="stat__label">Retailers</div>
            </div>
            <div className="stat">
              <div className="stat__value">{stats.style_tags.toLocaleString()}</div>
              <div className="stat__label">Style Tags</div>
            </div>
          </div>
        </div>
      )}

      {/* ── Featured products ── */}
      <div className="container">
        <div className="home-section">
          <div className="home-section__header">
            <h2 className="home-section__title">Old Money Essentials</h2>
            <Link to="/browse?style=old-money" className="home-section__link">View all →</Link>
          </div>

          {loading ? (
            <Spinner />
          ) : featured.length > 0 ? (
            <div className="product-grid">
              {featured.map(p => <ProductCard key={p.id} product={p} />)}
            </div>
          ) : (
            <div className="empty-state">
              <div className="empty-state__icon">👔</div>
              <div className="empty-state__title">No products yet</div>
              <p style={{ fontSize: '.875rem', marginBottom: '1rem' }}>
                Run an ingestion to populate the platform.
              </p>
              <Link to="/search" className="btn btn--gold">Go to Search</Link>
            </div>
          )}
        </div>

        {/* ── Quick browse by style ── */}
        <div className="home-section" style={{ borderTop: '1px solid var(--border)', paddingTop: '2.5rem' }}>
          <div className="home-section__header">
            <h2 className="home-section__title">Browse by Style</h2>
            <Link to="/browse" className="home-section__link">All styles →</Link>
          </div>
          <div style={{ display: 'flex', gap: '.75rem', flexWrap: 'wrap' }}>
            {STYLE_PILLS.map(p => (
              <Link
                key={p.slug}
                to={`/browse?style=${p.slug}`}
                className="btn btn--outline"
              >
                {p.label}
              </Link>
            ))}
          </div>
        </div>
      </div>
    </>
  )
}
