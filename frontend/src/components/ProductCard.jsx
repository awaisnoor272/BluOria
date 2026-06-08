import { Link } from 'react-router-dom'

const GRADIENTS = {
  shirts:      'linear-gradient(160deg, #C9DFF0, #88BDD8)',
  blazers:     'linear-gradient(160deg, #1B244A, #2E3F70)',
  trousers:    'linear-gradient(160deg, #7A7D85, #AEB1B8)',
  loafers:     'linear-gradient(160deg, #4A2A12, #7B5030)',
  outerwear:   'linear-gradient(160deg, #B8A882, #978660)',
  tops:        'linear-gradient(160deg, #E8D8B8, #D4C090)',
  accessories: 'linear-gradient(160deg, #2A2A2A, #484848)',
  footwear:    'linear-gradient(160deg, #7A5510, #B88A28)',
  default:     'linear-gradient(160deg, #C4972A, #8B6914)',
}

export function getGradient(category) {
  if (!category) return GRADIENTS.default
  return GRADIENTS[category.toLowerCase()] ?? GRADIENTS.default
}

export default function ProductCard({ product }) {
  const gradient = getGradient(product.category)

  return (
    <Link to={`/product/${product.id}`} className="product-card">
      <div className="product-card__img" style={{ background: gradient }}>
        <span className="product-card__initial">{product.name?.[0] ?? '?'}</span>
      </div>
      <div className="product-card__body">
        <h3 className="product-card__name" title={product.name}>{product.name}</h3>
        <div className="product-card__meta">
          {product.brand && <span className="product-card__brand">{product.brand}</span>}
          {product.brand && product.category && <span className="product-card__dot" />}
          {product.category && <span className="product-card__cat">{product.category}</span>}
        </div>
        {product.score != null && (
          <div className="product-card__score">
            Match score: {(product.score * 100).toFixed(0)}%
          </div>
        )}
      </div>
    </Link>
  )
}
