import axios from 'axios'

const api = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 10000,
})

export const getHealth = () => api.get('/health').then(r => r.data)
export const getStats  = () => api.get('/stats').then(r => r.data)

export const searchProducts = (q, style, color, limit = 20) =>
  api.get('/products/search', { params: { q, style: style || undefined, color: color || undefined, limit } }).then(r => r.data)

export const getProduct      = (id) => api.get(`/products/${id}`).then(r => r.data)
export const getSimilar      = (id, limit = 8) => api.get(`/products/${id}/similar`, { params: { limit } }).then(r => r.data)
export const getOutfits      = (id) => api.get(`/products/${id}/outfits`).then(r => r.data)
export const getRetailers    = (id) => api.get(`/products/${id}/retailers`).then(r => r.data)
export const getPriceHistory = (id) => api.get(`/products/${id}/price-history`).then(r => r.data)
export const getBestPrice    = (id) => api.get(`/products/${id}/best-price`).then(r => r.data)

export const getByStyle = (slug, limit = 24) => api.get(`/products/by-style/${slug}`, { params: { limit } }).then(r => r.data)
export const getByColor = (slug, limit = 24) => api.get(`/products/by-color/${slug}`, { params: { limit } }).then(r => r.data)

export const listAdapters  = () => api.get('/ingest/adapters').then(r => r.data)
export const runIngestion  = (adapter) => api.post(`/ingest/run/${adapter}`).then(r => r.data)
