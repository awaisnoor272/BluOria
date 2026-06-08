import { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import ProductCard from '../components/ProductCard'
import Spinner from '../components/Spinner'
import PriceHistory from '../components/PriceHistory'
import { getGradient } from '../components/ProductCard'
import {
  getProduct, getSimilar, getOutfits,
  getRetailers, getPriceHistory, getBestPrice,
} from '../api/client'

function Tags({ items, cls }) {
  if (!items?.length) return null
  return (
    <>
      {items.map(t => (
        <span key={t} className={`tag tag--${cls}`}>{t}</span>
      ))}
    </>
  )
}

function Avail({ status }) {
  const cls = status === 'in_stock' ? 'in_stock' : status === 'out_of_stock' ? 'out_of_stock' : 'unknown'
  const label = status === 'in_stock' ? 'In Stock' : status === 'out_of_stock' ? 'Out of Stock' : 'Unknown'
  return <span className={`avail avail--${cls}`}>{label}</span>
}

export default function Product() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [product,  setProduct]  = useState(null)
  const [similar,  setSimilar]  = useState([])
  const [outfits,  setOutfits]  = useState([])
  const [retailers,setRetailers]= useState([])
  const [history,  setHistory]  = useState([])
  const [bestPrice,setBestPrice]= useState(null)
  const [loading,  setLoading]  = useState(true)
  const [error,    setError]    = useState(null)

  useEffect(() => {
    setLoading(true)
    setError(null)
    setProduct(null)

    getProduct(id)
      .then(p => {
        setProduct(p)
        // Parallel secondary calls — failures are soft (empty array / null)
        return Promise.allSettled([
          getSimilar(id),
          getOutfits(id),
          getRetailers(id),
          getPriceHistory(id),
          getBestPrice(id),
        ])
      })
      .then(([sim, out, ret, hist, bp]) => {
        if (sim.status  === 'fulfilled') setSimilar(sim.value   ?? [])
        if (out.status  === 'fulfilled') setOutfits(out.value   ?? [])
        if (ret.status  === 'fulfilled') setRetailers(ret.value ?? [])
        if (hist.status === 'fulfilled') setHistory(hist.value  ?? [])
        if (bp.status   === 'fulfilled') setBestPrice(bp.value  ?? null)
      })
      .catch(err => {
        if (err?.response?.status === 404) setError('Product not found.')
        else setError('Failed to load product. Is the API running?')
      })
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <Spinner />

  if (error) {
    return (
      <div className="container section">
        <div className="error-state">
          <div className="error-state__icon">⚠️</div>
          <div className="error-state__title">{error}</div>
          <button className="btn btn--outline" style={{ marginTop: '1rem' }} onClick={() => navigate(-1)}>
            ← Go back
          </button>
        </div>
      </div>
    )
  }

  if (!product) return null

  return (
    <>
      {/* ── Product hero ── */}
      <div className="pd-hero">
        <div className="container">
          <Link to={-1} className="pd-back">← Back</Link>

          <div className="pd-top">
            <h1 className="pd-name">{product.name}</h1>
            {product.brand && (
              <span className="pd-brand-badge">{product.brand}</span>
            )}
          </div>

          <div className="pd-meta">
            {product.category && <span className="tag tag--color">{product.category}</span>}
            {product.gender   && <span className="tag tag--gender">{product.gender}</span>}
          </div>

          {product.description && (
            <p className="pd-desc">{product.description}</p>
          )}

          {/* Tags */}
          <div className="pd-tags">
            <Tags items={product.colors}     cls="color" />
            <Tags items={product.materials}  cls="material" />
            <Tags items={product.style_tags} cls="style" />
            <Tags items={product.seasons}    cls="season" />
            <Tags items={product.occasions}  cls="occasion" />
          </div>
        </div>
      </div>

      {/* ── Main grid ── */}
      <div className="container">
        <div className="pd-grid">

          {/* ── Left column: outfit + similar ── */}
          <div className="pd-main">
            {/* Outfit recommendations */}
            {outfits.length > 0 && (
              <div>
                <p className="section-label">Complete the Look</p>
                <div className="outfit-row">
                  {outfits.map(item => (
                    <Link
                      key={item.product_id}
                      to={`/product/${item.product_id}`}
                      className="outfit-chip"
                    >
                      <div
                        className="outfit-chip__img"
                        style={{ background: getGradient(null) }}
                      >
                        <span className="outfit-chip__initial">{item.name?.[0] ?? '?'}</span>
                      </div>
                      <div className="outfit-chip__name" title={item.name}>{item.name}</div>
                      <div className="outfit-chip__rel">{item.rel_type.replace('_', ' ')}</div>
                    </Link>
                  ))}
                </div>
              </div>
            )}

            {/* Price history */}
            <div className="card">
              <div className="card__header">
                <span className="card__header-title">Price History</span>
                <span style={{ fontSize: '.72rem', color: 'var(--text-3)' }}>
                  {history.length} observations
                </span>
              </div>
              <div className="card__body">
                <PriceHistory data={history} />
              </div>
            </div>

            {/* Similar products */}
            {similar.length > 0 && (
              <div>
                <p className="section-label">Similar Products</p>
                <div className="product-grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(175px, 1fr))' }}>
                  {similar.map(p => <ProductCard key={p.id} product={p} />)}
                </div>
              </div>
            )}
          </div>

          {/* ── Right column: pricing ── */}
          <div className="pd-side">
            {/* Best price */}
            {bestPrice && (
              <div className="best-price-card">
                <div className="best-price-card__label">Best Available Price</div>
                <div className="best-price-card__price">
                  {bestPrice.effective_price.toFixed(2)} {bestPrice.currency}
                </div>
                <div className="best-price-card__retailer">at {bestPrice.retailer}</div>
                {bestPrice.product_url && (
                  <a
                    href={bestPrice.product_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="best-price-card__link"
                  >
                    View at retailer ↗
                  </a>
                )}
              </div>
            )}

            {/* Retailer comparison */}
            <div className="card">
              <div className="card__header">
                <span className="card__header-title">Retailer Comparison</span>
                <span style={{ fontSize: '.72rem', color: 'var(--text-3)' }}>
                  {retailers.length} store{retailers.length !== 1 ? 's' : ''}
                </span>
              </div>
              <div style={{ overflowX: 'auto' }}>
                {retailers.length === 0 ? (
                  <div className="card__body" style={{ color: 'var(--text-3)', fontSize: '.85rem' }}>
                    No listings yet.
                  </div>
                ) : (
                  <table className="rtable">
                    <thead>
                      <tr>
                        <th>Retailer</th>
                        <th>Price</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {retailers.map(r => (
                        <tr key={r.id}>
                          <td>
                            <div className="rtable__name">{r.retailer}</div>
                            {r.product_url && (
                              <a href={r.product_url} target="_blank" rel="noopener noreferrer" className="rtable__link">
                                View ↗
                              </a>
                            )}
                          </td>
                          <td>
                            {r.sale_price != null ? (
                              <>
                                <span className="rtable__price rtable__sale">
                                  {r.sale_price.toFixed(2)} {r.currency}
                                </span>
                                <span className="rtable__orig">
                                  {r.current_price?.toFixed(2)}
                                </span>
                              </>
                            ) : r.current_price != null ? (
                              <span className="rtable__price">
                                {r.current_price.toFixed(2)} {r.currency}
                              </span>
                            ) : (
                              <span style={{ color: 'var(--text-3)' }}>—</span>
                            )}
                          </td>
                          <td><Avail status={r.availability} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>

            {/* Listings from ProductDetail (sizes summary) */}
            {product.listings?.length > 0 && (
              <div className="card">
                <div className="card__header">
                  <span className="card__header-title">Available At</span>
                </div>
                <div className="card__body" style={{ display: 'flex', flexDirection: 'column', gap: '.6rem' }}>
                  {product.listings.map(l => (
                    <div key={l.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '.85rem' }}>
                      <span style={{ fontWeight: 500 }}>{l.retailer}</span>
                      <Avail status={l.availability} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  )
}
