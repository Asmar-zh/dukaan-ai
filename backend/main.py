from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from database import get_db, engine, SessionLocal, Base
import models

app = FastAPI(title="DukaanAI API")


@app.on_event("startup")
def seed_if_empty():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        empty = db.query(models.Retailer).first() is None
    finally:
        db.close()
    if empty:
        from seed import seed
        seed()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CatalogUpdate(BaseModel):
    wholesale_price: Optional[float] = None
    available_stock: Optional[int] = None
    min_order_quantity: Optional[int] = None

class QuoteRequestCreate(BaseModel):
    retailer_id: int
    product_id: int
    requested_quantity: int
    target_supplier_id: Optional[int] = None

class QuoteSubmit(BaseModel):
    supplier_id: int
    offered_price_per_unit: float
    min_order_quantity: int = 1
    notes: Optional[str] = None

# Retailer endpoints
@app.get("/api/retailer/inventory")
def get_retailer_inventory(retailer_id: int = 1, db: Session = Depends(get_db)):
    items = db.query(models.RetailerInventory).filter(models.RetailerInventory.retailer_id == retailer_id).all()
    return [{
        "inventory_id": i.id,
        "product_id": i.product_id,
        "product_name": i.product.name,
        "category": i.product.category,
        "current_stock": i.current_stock,
        "unit": i.product.unit,
        "is_low_stock": i.current_stock <= i.low_stock_threshold
    } for i in items]

@app.get("/api/retailer/inventory/low-stock")
def get_low_stock(retailer_id: int = 1, db: Session = Depends(get_db)):
    items = db.query(models.RetailerInventory).filter(
        models.RetailerInventory.retailer_id == retailer_id,
        models.RetailerInventory.current_stock <= models.RetailerInventory.low_stock_threshold
    ).all()
    return [{
        "product_id": i.product_id,
        "product_name": i.product.name,
        "current_stock": i.current_stock,
        "low_stock_threshold": i.low_stock_threshold,
        "unit": i.product.unit
    } for i in items]

@app.get("/api/retailer/suppliers/search")
def search_suppliers(query: str, quantity: int = 1, db: Session = Depends(get_db)):
    products = db.query(models.Product).filter(models.Product.name.ilike(f"%{query}%")).all()
    if not products:
        return []
    prod_ids = [p.id for p in products]
    catalogs = db.query(models.SupplierCatalog).filter(models.SupplierCatalog.product_id.in_(prod_ids)).all()
    results = []
    for c in catalogs:
        results.append({
            "supplier_id": c.supplier_id,
            "supplier_name": c.supplier.name,
            "product_id": c.product_id,
            "product_name": c.product.name,
            "unit": c.product.unit,
            "wholesale_price": c.wholesale_price,
            "available_stock": c.available_stock,
            "min_order_quantity": c.min_order_quantity,
            "packaging": c.packaging,
            "can_fulfill_quantity": c.available_stock >= quantity and quantity >= c.min_order_quantity
        })
    results.sort(key=lambda x: x["wholesale_price"])
    return results

@app.post("/api/retailer/quote-requests")
def create_quote_request(req: QuoteRequestCreate, db: Session = Depends(get_db)):
    quote_req = models.QuoteRequest(**req.dict())
    db.add(quote_req)
    db.commit()
    db.refresh(quote_req)
    return {"message": "Quote request created", "request_id": quote_req.id}

@app.get("/api/retailer/quotes")
def get_retailer_quotes(retailer_id: int = 1, db: Session = Depends(get_db)):
    requests = db.query(models.QuoteRequest).filter(models.QuoteRequest.retailer_id == retailer_id).all()
    out = []
    for r in requests:
        for q in r.quotes:
            out.append({
                "quote_id": q.id,
                "request_id": r.id,
                "product_name": r.product.name,
                "requested_quantity": r.requested_quantity,
                "supplier_name": q.supplier.name,
                "offered_price_per_unit": q.offered_price_per_unit,
                "min_order_quantity": q.min_order_quantity,
                "notes": q.notes,
                "created_at": q.created_at.isoformat()
            })
    return out

# Supplier endpoints
@app.get("/api/supplier/catalog")
def get_supplier_catalog(supplier_id: int = 1, db: Session = Depends(get_db)):
    items = db.query(models.SupplierCatalog).filter(models.SupplierCatalog.supplier_id == supplier_id).all()
    return [{
        "item_id": i.id,
        "product_id": i.product_id,
        "product_name": i.product.name,
        "category": i.product.category,
        "wholesale_price": i.wholesale_price,
        "available_stock": i.available_stock,
        "min_order_quantity": i.min_order_quantity,
        "packaging": i.packaging,
        "unit": i.product.unit
    } for i in items]

@app.patch("/api/supplier/catalog/{item_id}")
def update_catalog_item(item_id: int, update: CatalogUpdate, db: Session = Depends(get_db)):
    item = db.query(models.SupplierCatalog).filter(models.SupplierCatalog.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Catalog item not found")
    if update.wholesale_price is not None:
        item.wholesale_price = update.wholesale_price
    if update.available_stock is not None:
        item.available_stock = update.available_stock
    if update.min_order_quantity is not None:
        item.min_order_quantity = update.min_order_quantity
    db.commit()
    return {"message": "Catalog item updated successfully", "item_id": item.id}

@app.get("/api/supplier/quote-requests")
def get_supplier_quote_requests(supplier_id: int = 1, db: Session = Depends(get_db)):
    reqs = db.query(models.QuoteRequest).filter(
        (models.QuoteRequest.target_supplier_id == supplier_id) | (models.QuoteRequest.target_supplier_id == None)
    ).all()
    return [{
        "request_id": r.id,
        "retailer_name": r.retailer.name,
        "product_id": r.product_id,
        "product_name": r.product.name,
        "requested_quantity": r.requested_quantity,
        "status": r.status,
        "created_at": r.created_at.isoformat()
    } for r in reqs]

@app.post("/api/supplier/quote-requests/{request_id}/quote")
def submit_quote(request_id: int, payload: QuoteSubmit, db: Session = Depends(get_db)):
    req = db.query(models.QuoteRequest).filter(models.QuoteRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Quote request not found")
    quote = models.SupplierQuote(
        quote_request_id=request_id,
        supplier_id=payload.supplier_id,
        offered_price_per_unit=payload.offered_price_per_unit,
        min_order_quantity=payload.min_order_quantity,
        notes=payload.notes
    )
    req.status = "RESPONDED"
    db.add(quote)
    db.commit()
    return {"message": "Quote submitted successfully", "quote_id": quote.id}
