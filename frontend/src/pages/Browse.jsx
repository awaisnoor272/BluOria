import { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import ProductCard from '../components/ProductCard'
import Spinner from '../components/Spinner'
import { getByStyle, getByColor } from '../api/client'

const STYLES = [
  { slug: 'old-money',       name: 'Old Money',       icon: '🏛️' },
  { slug: 'luxury',          name: 'Luxury',           icon: '✨' },
  { slug: 'formal',          name: 'Formal',           icon: '🎩' },
  { slug: 'business-casual', name: 'Business Casual',  icon: '💼' },
  { slug: 'smart-casual',    name: 'Smart Casual',     icon: '👔' },
  { slug: 'streetwear',      name: 'Streetwear',       icon: '🧢' },
  { slug: 'minimalist',      name: 'Minimalist',       icon: '⬜' },
]

const COLORS = [
  { slug: 'white', name: 'White',  hex: '#F5F5F5' },
  { slug: 'navy',  name: 'Navy',   hex: '#1B244A' },
  { slug: 'grey',  name: 'Grey',   hex: '#8A8D91' },
  { slug: 'brown', name: 'Brown',  hex: '#5A3A22' },
  { slug: 'beige', name: 'Beige',  hex: '#D4C5A9' },
  { slug: 'black', name: 'Black',  hex: '#1A1A1A' },
  { slug: 'cream', name: 'Cream',  hex: '#F5F0D0' },
]

export default function Browse() {
  const [params, setParams] = useSearchParams()
  const tab      = params.get('tab')   ?? 'style'
  const selected = params.get('style') ?? params.get('color') ?? ''

  const [products, setProducts] = useState([])
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState(null)

  useEffect(() => {
    const styleParam = params.get('style')
    const colorParam = params.get('color')
    const active     = styleParam ?? colorParam ?? ''

    if (!active) { setProducts([]); return }

    setLoading(true)
    setError(null)
    const fetch = styleParam ? getByStyle(styleParam) : getByColor(colorParam)
    fetch
      .then(data => setProducts(Array.isArray(data) ? data : []))
      .catch(() => setError('Could not load products.'))
      .finally(() => setLoading(false))
  }, [params])

  function setTab(t) {
    setParams({ tab: t })
    setProducts([])
  }

  function selectStyle(slug) {
    setParams({ tab: 'style', style: slug })
  }

  function selectColor(slug) {
    setParams({ tab: 'color', color: slug })
  }

  const activeStyle = params.get('style') ?? ''
  const activeColor = params.get('color') ?? ''

  const selectedLabel =
    tab === 'style'
      ? STYLES.find(s => s.slug === activeStyle)?.name
      : COLORS.find(c => c.slug === activeColor)?.name

  return (
    <>
      {/* Hero */}
      <div className="browse-hero">
        <h1>Browse the Collection</h1>
        <p>Discover products by style aesthetic or color palette.</p>
      </div>

      <div className="container section">
        {/* Tabs */}
        <div className="browse-tabs">
          <button
            className={`browse-tab ${tab === 'style' ? 'active' : ''}`}
            onClick={() => setTab('style')}
          >
            Browse by Style
          </button>
          <button
            className={`browse-tab ${tab === 'color' ? 'active' : ''}`}
            onClick={() => setTab('color')}
          >
            Browse by Color
          </button>
        </div>

        {/* Style grid */}
        {tab === 'style' && (
          <div className="style-grid">
            {STYLES.map(s => (
              <button
                key={s.slug}
                className={`style-card ${activeStyle === s.slug ? 'active' : ''}`}
                onClick={() => selectStyle(s.slug)}
              >
                <span className="style-card__icon">{s.icon}</span>
                <span className="style-card__name">{s.name}</span>
              </button>
            ))}
          </div>
        )}

        {/* Color swatches */}
        {tab === 'color' && (
          <div className="color-row">
            {COLORS.map(c => (
              <div
                key={c.slug}
                className={`color-swatch ${activeColor === c.slug ? 'active' : ''}`}
                onClick={() => selectColor(c.slug)}
                role="button"
                tabIndex={0}
                onKeyDown={e => e.key === 'Enter' && selectColor(c.slug)}
                aria-label={c.name}
              >
                <div className="color-swatch__dot" style={{ background: c.hex }} />
                <span className="color-swatch__name">{c.name}</span>
              </div>
            ))}
          </div>
        )}

        {/* Results */}
        {(activeStyle || activeColor) && (
          <div className="browse-results">
            <h2 className="browse-results__heading">
              {selectedLabel ? (
                <>{tab === 'style' ? 'Style:' : 'Color:'} <span>{selectedLabel}</span></>
              ) : 'Results'}
            </h2>

            {loading && <Spinner />}

            {error && (
              <div className="error-state">
                <div className="error-state__icon">⚠️</div>
                <div className="error-state__title">{error}</div>
              </div>
            )}

            {!loading && !error && products.length === 0 && (
              <div className="empty-state">
                <div className="empty-state__icon">🔎</div>
                <div className="empty-state__title">No products found</div>
                <p style={{ fontSize: '.875rem' }}>Try a different selection.</p>
              </div>
            )}

            {!loading && products.length > 0 && (
              <>
                <p className="results-count" style={{ marginBottom: '1.25rem' }}>
                  {products.length} product{products.length !== 1 ? 's' : ''}
                </p>
                <div className="product-grid">
                  {products.map(p => <ProductCard key={p.id} product={p} />)}
                </div>
              </>
            )}
          </div>
        )}

        {/* Placeholder when nothing selected */}
        {!activeStyle && !activeColor && !loading && (
          <div className="empty-state" style={{ paddingTop: '2rem' }}>
            <div className="empty-state__icon">{tab === 'style' ? '🎨' : '🎨'}</div>
            <div className="empty-state__title">
              {tab === 'style' ? 'Select a style to explore' : 'Select a color to explore'}
            </div>
          </div>
        )}
      </div>
    </>
  )
}
