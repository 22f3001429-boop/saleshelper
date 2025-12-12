# generate_sample_data.py
import pandas as pd
import datetime as dt

# -----------------------------------------------------------------------------
# Hardcoded realistic retail catalog (40 products, 5 categories)
# -----------------------------------------------------------------------------
PRODUCTS = [
    # Apparel
    {"product_id": "A001", "product_name": "Classic Cotton T-Shirt", "category": "Apparel", "unit_price": 9.99},
    {"product_id": "A002", "product_name": "Denim Jeans Slim Fit", "category": "Apparel", "unit_price": 29.99},
    {"product_id": "A003", "product_name": "Hooded Sweatshirt", "category": "Apparel", "unit_price": 34.99},
    {"product_id": "A004", "product_name": "Summer Polo Shirt", "category": "Apparel", "unit_price": 19.99},
    {"product_id": "A005", "product_name": "Running Shorts", "category": "Apparel", "unit_price": 14.99},
    {"product_id": "A006", "product_name": "Baseball Cap Adjustable", "category": "Apparel", "unit_price": 12.49},
    {"product_id": "A007", "product_name": "Crew Socks 3-Pack", "category": "Apparel", "unit_price": 6.99},
    {"product_id": "A008", "product_name": "Winter Jacket Padded", "category": "Apparel", "unit_price": 49.99},

    # Kitchen & Dining
    {"product_id": "K001", "product_name": "Insulated Water Bottle 1L", "category": "Kitchen", "unit_price": 18.99},
    {"product_id": "K002", "product_name": "Non-Stick Frying Pan 28cm", "category": "Kitchen", "unit_price": 25.50},
    {"product_id": "K003", "product_name": "Ceramic Coffee Mug 350ml", "category": "Kitchen", "unit_price": 7.99},
    {"product_id": "K004", "product_name": "Microwave Safe Glass Bowl Set", "category": "Kitchen", "unit_price": 22.50},
    {"product_id": "K005", "product_name": "Chef Knife Stainless Steel", "category": "Kitchen", "unit_price": 32.99},
    {"product_id": "K006", "product_name": "Bamboo Cutting Board", "category": "Kitchen", "unit_price": 15.99},
    {"product_id": "K007", "product_name": "Stainless Steel Lunch Box", "category": "Kitchen", "unit_price": 19.99},
    {"product_id": "K008", "product_name": "Silicone Spatula Set 5-Piece", "category": "Kitchen", "unit_price": 12.99},

    # Electronics
    {"product_id": "E001", "product_name": "Wireless Earbuds X200", "category": "Electronics", "unit_price": 39.99},
    {"product_id": "E002", "product_name": "Bluetooth Speaker Mini", "category": "Electronics", "unit_price": 27.99},
    {"product_id": "E003", "product_name": "Smart Watch Active 2", "category": "Electronics", "unit_price": 69.99},
    {"product_id": "E004", "product_name": "Gaming Keyboard RGB", "category": "Electronics", "unit_price": 45.50},
    {"product_id": "E005", "product_name": "Noise Cancelling Headphones", "category": "Electronics", "unit_price": 79.99},
    {"product_id": "E006", "product_name": "LED Desk Lamp Adjustable", "category": "Electronics", "unit_price": 24.99},
    {"product_id": "E007", "product_name": "USB-C Power Bank 10000mAh", "category": "Electronics", "unit_price": 32.50},
    {"product_id": "E008", "product_name": "Wireless Mouse Ergonomic", "category": "Electronics", "unit_price": 18.99},

    # Sports & Outdoors
    {"product_id": "S001", "product_name": "Yoga Mat Non-Slip 6mm", "category": "Sports", "unit_price": 22.99},
    {"product_id": "S002", "product_name": "Running Shoes AirFlex", "category": "Sports", "unit_price": 59.99},
    {"product_id": "S003", "product_name": "Gym Duffle Bag 40L", "category": "Sports", "unit_price": 39.50},
    {"product_id": "S004", "product_name": "Fitness Resistance Bands Set", "category": "Sports", "unit_price": 19.50},
    {"product_id": "S005", "product_name": "Smart Jump Rope Digital", "category": "Sports", "unit_price": 25.99},
    {"product_id": "S006", "product_name": "Cycling Helmet Pro", "category": "Sports", "unit_price": 44.99},
    {"product_id": "S007", "product_name": "Foam Roller 45cm", "category": "Sports", "unit_price": 17.99},
    {"product_id": "S008", "product_name": "Adjustable Dumbbell Pair 10kg", "category": "Sports", "unit_price": 79.99},

    # Home & Decor
    {"product_id": "H001", "product_name": "Scented Candle Set 4-Pack", "category": "Home", "unit_price": 16.99},
    {"product_id": "H002", "product_name": "Decorative Wall Clock", "category": "Home", "unit_price": 29.99},
    {"product_id": "H003", "product_name": "Cotton Cushion Cover Set", "category": "Home", "unit_price": 14.99},
    {"product_id": "H004", "product_name": "LED String Lights 10m", "category": "Home", "unit_price": 11.99},
    {"product_id": "H005", "product_name": "Wooden Picture Frame 8x10", "category": "Home", "unit_price": 13.50},
    {"product_id": "H006", "product_name": "Foldable Storage Box Set", "category": "Home", "unit_price": 19.99},
    {"product_id": "H007", "product_name": "Indoor Potted Plant Decor", "category": "Home", "unit_price": 22.50},
    {"product_id": "H008", "product_name": "Floor Lamp Modern Style", "category": "Home", "unit_price": 45.00},
]

# -----------------------------------------------------------------------------
# Hardcoded realistic sales data — 90 days of transactions
# -----------------------------------------------------------------------------
def generate_sales_data():
    start_date = dt.date.today() - dt.timedelta(days=90)
    data = []
    for day_offset in range(90):
        date = start_date + dt.timedelta(days=day_offset)
        for p in PRODUCTS:
            # category-based realistic sales pattern
            if p["category"] == "Apparel":
                qty_sold = 25 + (day_offset % 5) * 2
            elif p["category"] == "Kitchen":
                qty_sold = 15 + (day_offset % 7)
            elif p["category"] == "Electronics":
                qty_sold = 8 + (day_offset % 4)
            elif p["category"] == "Sports":
                qty_sold = 10 + (day_offset % 6)
            else:  # Home
                qty_sold = 12 + (day_offset % 3)
            
            # Simulate weekend boost
            if date.weekday() in [5, 6]:  # Saturday/Sunday
                qty_sold = int(qty_sold * 1.5)

            data.append({
                "date": date,
                "product_id": p["product_id"],
                "product_name": p["product_name"],
                "category": p["category"],
                "company": "YourCo",
                "qty_sold": qty_sold,
                "unit_price": p["unit_price"]
            })
    df = pd.DataFrame(data)
    df.to_csv("sales_data.csv", index=False)
    print(f"✅ Generated realistic sales_data.csv with {len(df)} rows.")


# -----------------------------------------------------------------------------
# Hardcoded realistic stock data — fixed warehouse allocations
# -----------------------------------------------------------------------------
def generate_stock_data():
    warehouses = ["Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata"]
    stock = []
    for i, p in enumerate(PRODUCTS):
        stock_qty = 500 if p["category"] == "Apparel" else (
            350 if p["category"] == "Kitchen" else (
                200 if p["category"] == "Electronics" else (
                    300 if p["category"] == "Sports" else 250
                )
            )
        )
        stock.append({
            "product_id": p["product_id"],
            "product_name": p["product_name"],
            "stock_qty": stock_qty,
            "warehouse": warehouses[i % len(warehouses)],
            "reorder_point": int(stock_qty * 0.25)
        })
    df = pd.DataFrame(stock)
    df.to_csv("stock_data.csv", index=False)
    print(f"✅ Generated realistic stock_data.csv with {len(df)} products.")


# -----------------------------------------------------------------------------
# Hardcoded realistic customer list
# -----------------------------------------------------------------------------
def generate_customer_data():
    customers = [
        {"name": "Riya Sharma", "email": "riya.sharma@gmail.com"},
        {"name": "Aditya Verma", "email": "aditya.verma@yahoo.com"},
        {"name": "Aarav Patel", "email": "aarav.patel@outlook.com"},
        {"name": "Meera Iyer", "email": "meera.iyer@gmail.com"},
        {"name": "Sanya Kapoor", "email": "sanya.kapoor@outlook.com"},
        {"name": "Vikram Singh", "email": "vikram.singh@gmail.com"},
        {"name": "Priya Reddy", "email": "priya.reddy@yahoo.com"},
        {"name": "Rohit Mehta", "email": "rohit.mehta@gmail.com"},
        {"name": "Ananya Das", "email": "ananya.das@outlook.com"},
        {"name": "Karan Nair", "email": "karan.nair@gmail.com"},
    ]
    # Duplicate realistic variations
    df = pd.DataFrame(customers * 20)  # 200 customers total
    df.to_csv("customer_details.csv", index=False)
    print(f"✅ Generated realistic customer_details.csv with {len(df)} rows.")


# -----------------------------------------------------------------------------
# Main Execution
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    generate_sales_data()
    generate_stock_data()
    generate_customer_data()
    print("\n🎉 All realistic CSVs created successfully for CrewAI project!")
