"""Pydantic response models for the API (input validation + OpenAPI docs)."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ListingOut(BaseModel):
    id: str
    retailer: str
    product_url: Optional[str] = None
    availability: str
    current_price: Optional[float] = None
    sale_price: Optional[float] = None
    currency: str


class ProductSummary(BaseModel):
    id: str
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    gender: Optional[str] = None
    score: Optional[float] = None


class ProductDetail(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    brand: Optional[str] = None
    category: Optional[str] = None
    gender: Optional[str] = None
    colors: list[str] = []
    materials: list[str] = []
    style_tags: list[str] = []
    seasons: list[str] = []
    occasions: list[str] = []
    listings: list[ListingOut] = []


class PricePoint(BaseModel):
    captured_at: datetime
    retailer: str
    price: Optional[float] = None
    sale_price: Optional[float] = None
    currency: str
    availability: str


class BestPrice(BaseModel):
    product_id: str
    retailer: str
    effective_price: float
    currency: str
    product_url: Optional[str] = None


class OutfitItem(BaseModel):
    product_id: str
    name: str
    rel_type: str
    weight: float
    confidence: float


class IngestResult(BaseModel):
    run_id: str
    fetched: int
    raw_stored: int
    new_products: int
    new_listings: int
    errors: int
