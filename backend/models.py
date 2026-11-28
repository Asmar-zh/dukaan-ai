import datetime
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from database import Base

class Retailer(Base):
    __tablename__ = "retailers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    inventory = relationship("RetailerInventory", back_populates="retailer")

class Supplier(Base):
    __tablename__ = "suppliers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    catalog = relationship("SupplierCatalog", back_populates="supplier")

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False)
    unit = Column(String, nullable=False)

class RetailerInventory(Base):
    __tablename__ = "retailer_inventory"
    id = Column(Integer, primary_key=True, index=True)
    retailer_id = Column(Integer, ForeignKey("retailers.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    current_stock = Column(Integer, default=0)
    low_stock_threshold = Column(Integer, default=10)
    retailer = relationship("Retailer", back_populates="inventory")
    product = relationship("Product")

class SupplierCatalog(Base):
    __tablename__ = "supplier_catalog"
    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    wholesale_price = Column(Float, nullable=False)
    available_stock = Column(Integer, default=0)
    min_order_quantity = Column(Integer, default=1)
    packaging = Column(String, default="Standard Pack")
    supplier = relationship("Supplier", back_populates="catalog")
    product = relationship("Product")

class QuoteRequest(Base):
    __tablename__ = "quote_requests"
    id = Column(Integer, primary_key=True, index=True)
    retailer_id = Column(Integer, ForeignKey("retailers.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    target_supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)
    requested_quantity = Column(Integer, nullable=False)
    status = Column(String, default="OPEN")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    product = relationship("Product")
    retailer = relationship("Retailer")
    quotes = relationship("SupplierQuote", back_populates="quote_request")

class SupplierQuote(Base):
    __tablename__ = "supplier_quotes"
    id = Column(Integer, primary_key=True, index=True)
    quote_request_id = Column(Integer, ForeignKey("quote_requests.id"))
    supplier_id = Column(Integer, ForeignKey("suppliers.id"))
    offered_price_per_unit = Column(Float, nullable=False)
    min_order_quantity = Column(Integer, default=1)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    quote_request = relationship("QuoteRequest", back_populates="quotes")
    supplier = relationship("Supplier")
