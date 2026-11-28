from database import engine, SessionLocal, Base
from models import Retailer, Supplier, Product, RetailerInventory, SupplierCatalog

def seed():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    retailer = Retailer(name="Sharma Kirana Store", phone="+919876543210")
    supplier_a = Supplier(name="ABC Distributors", phone="+919123456780")
    supplier_b = Supplier(name="XYZ Wholesale", phone="+919123456781")
    db.add_all([retailer, supplier_a, supplier_b])
    db.commit()

    products_data = [
        ("Parle-G Biscuit 250g", "Biscuits", "packets"),
        ("Britannia Good Day 200g", "Biscuits", "packets"),
        ("Tata Salt 1kg", "Groceries", "packets"),
        ("Aashirvaad Shudh Chakki Atta 5kg", "Flour", "bags"),
        ("Fortune Sunlite Sunflower Oil 1L", "Edible Oil", "pouches"),
        ("Maggi 2-Minute Noodles 70g", "Instant Food", "packets"),
        ("Amul Butter 100g", "Dairy", "packs"),
        ("Dettol Original Soap 75g", "Personal Care", "bars"),
        ("Colgate Strong Teeth Toothpaste 100g", "Personal Care", "tubes"),
        ("Surf Excel Quick Wash Detergent 1kg", "Household", "packs"),
        ("Rin Detergent Bar 250g", "Household", "bars"),
        ("Red Label Tea 250g", "Beverages", "packs"),
        ("Bru Instant Coffee 50g", "Beverages", "jars"),
        ("Haldiram Bhujia Sev 150g", "Snacks", "packets"),
        ("Lay's Classic Salted Chips 50g", "Snacks", "packets"),
        ("Kurkure Masala Munch 90g", "Snacks", "packets"),
        ("Madhur Pure Sugar 1kg", "Groceries", "bags"),
        ("Everest Turmeric Powder 100g", "Spices", "packets"),
        ("MDH Garam Masala 100g", "Spices", "boxes"),
        ("Tata Sampann Toor Dal 1kg", "Pulses", "bags")
    ]

    prods = [Product(name=n, category=c, unit=u) for n, c, u in products_data]
    db.add_all(prods)
    db.commit()

    for p in prods:
        curr_stock = 4 if "Parle-G" in p.name or "Oil" in p.name or "Salt" in p.name else 25
        db.add(RetailerInventory(
            retailer_id=retailer.id,
            product_id=p.id,
            current_stock=curr_stock,
            low_stock_threshold=10
        ))

        p_rate = 5.0 if "Parle-G" in p.name else 50.0
        db.add(SupplierCatalog(
            supplier_id=supplier_a.id,
            product_id=p.id,
            wholesale_price=p_rate,
            available_stock=500,
            min_order_quantity=10,
            packaging="Carton of 24"
        ))
        db.add(SupplierCatalog(
            supplier_id=supplier_b.id,
            product_id=p.id,
            wholesale_price=p_rate + 0.5,
            available_stock=300,
            min_order_quantity=5,
            packaging="Single Pack"
        ))
    db.commit()
    db.close()
    print("Database seeded successfully with Sharma Kirana Store and suppliers.")

if __name__ == "__main__":
    seed()
