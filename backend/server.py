from fastapi import FastAPI, APIRouter, HTTPException, Request, BackgroundTasks
from fastapi.responses import RedirectResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from decimal import Decimal
import httpx

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="IoT Components E-commerce API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# SSLCommerz Configuration (Demo credentials)
SSLCOMMERZ_STORE_ID = "demo_store_id"
SSLCOMMERZ_STORE_PASSWORD = "demo_store_password"
SSLCOMMERZ_SANDBOX = True
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")

# Models
class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    price: float
    image_url: str
    category: str
    specifications: Dict[str, Any] = {}
    stock_quantity: int = 100
    tags: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CartItem(BaseModel):
    product_id: str
    quantity: int
    price: float

class Cart(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    items: List[CartItem] = []
    total_amount: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PaymentRequest(BaseModel):
    amount: float
    currency: str = "BDT"
    customer_name: str
    customer_email: str
    customer_phone: str
    customer_address: str
    cart_id: str

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cart_id: str
    customer_name: str
    customer_email: str
    customer_phone: str
    customer_address: str
    total_amount: float
    payment_status: str = "pending"
    transaction_id: Optional[str] = None
    items: List[CartItem] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Initialize sample products
async def init_sample_products():
    """Initialize sample IoT products if not exists"""
    existing_products = await db.products.count_documents({})
    if existing_products == 0:
        sample_products = [
            {
                "name": "Arduino Uno R3 Original",
                "description": "The most popular Arduino board with ATmega328P microcontroller. Perfect for beginners and prototyping.",
                "price": 5120.0,
                "image_url": "https://images.unsplash.com/photo-1518373714866-3f1478910cc0?w=400&h=300&fit=crop",
                "category": "microcontrollers",
                "specifications": {
                    "microcontroller": "ATmega328P",
                    "voltage": "5V",
                    "digital_pins": 14,
                    "analog_pins": 6,
                    "memory": "32KB Flash"
                },
                "tags": ["arduino", "microcontroller", "beginner-friendly"]
            },
            {
                "name": "ESP32 Development Board",
                "description": "WiFi and Bluetooth enabled microcontroller perfect for IoT projects with dual-core processor.",
                "price": 900.0,
                "image_url": "https://images.unsplash.com/photo-1581091226825-a6a2a5aee158?w=400&h=300&fit=crop",
                "category": "microcontrollers",
                "specifications": {
                    "wifi": "802.11 b/g/n",
                    "bluetooth": "v4.2 BR/EDR and BLE",
                    "processor": "Dual-core Tensilica LX6",
                    "memory": "520KB SRAM"
                },
                "tags": ["esp32", "wifi", "bluetooth", "iot"]
            },
            {
                "name": "Arduino Nano",
                "description": "Compact Arduino board based on ATmega328P, perfect for space-constrained projects.",
                "price": 389.0,
                "image_url": "https://images.unsplash.com/photo-1555952494-efd681c7e3f9?w=400&h=300&fit=crop",
                "category": "microcontrollers",
                "specifications": {
                    "microcontroller": "ATmega328P",
                    "voltage": "5V",
                    "size": "18x45mm",
                    "pins": 30
                },
                "tags": ["arduino", "compact", "nano"]
            },
            {
                "name": "MQ-2 Gas Sensor",
                "description": "Detects LPG, smoke, alcohol, propane, hydrogen, methane and other combustible gases.",
                "price": 110.0,
                "image_url": "https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=400&h=300&fit=crop",
                "category": "sensors",
                "specifications": {
                    "detection_range": "200-10000ppm",
                    "voltage": "5V",
                    "interface": "Analog/Digital",
                    "size": "32x20mm"
                },
                "tags": ["gas", "sensor", "safety", "detection"]
            },
            {
                "name": "DHT22 Temperature & Humidity Sensor",
                "description": "High precision digital temperature and humidity sensor with calibrated output.",
                "price": 95.0,
                "image_url": "https://images.unsplash.com/photo-1545259741-2ea3ebf61fa4?w=400&h=300&fit=crop",
                "category": "sensors",
                "specifications": {
                    "temperature_range": "-40 to 80°C",
                    "humidity_range": "0-100% RH",
                    "accuracy": "±0.5°C, ±1% RH",
                    "voltage": "3.3-6V"
                },
                "tags": ["temperature", "humidity", "sensor", "precision"]
            },
            {
                "name": "Sound Detection Sensor",
                "description": "Microphone sensor module for sound detection with both analog and digital outputs.",
                "price": 73.0,
                "image_url": "https://images.unsplash.com/photo-1590736969955-71cc94901144?w=400&h=300&fit=crop",
                "category": "sensors",
                "specifications": {
                    "sensitivity": "Adjustable",
                    "voltage": "3.3-5V",
                    "outputs": "Analog + Digital",
                    "detection": "Sound intensity"
                },
                "tags": ["sound", "audio", "sensor", "detection"]
            },
            {
                "name": "Raspberry Pi Camera Module V2",
                "description": "8MP camera module with 1080p video recording capability for Raspberry Pi projects.",
                "price": 3900.0,
                "image_url": "https://images.unsplash.com/photo-1606986628253-b0cc3d31de7c?w=400&h=300&fit=crop",
                "category": "cameras",
                "specifications": {
                    "resolution": "8 Megapixels",
                    "video": "1080p30, 720p60, 480p90",
                    "interface": "CSI-2",
                    "size": "25x24x9mm"
                },
                "tags": ["camera", "raspberry-pi", "video", "photography"]
            },
            {
                "name": "TTGO T-Display ESP32",
                "description": "ESP32 with built-in 1.14 inch color TFT display, perfect for IoT dashboard projects.",
                "price": 2720.0,
                "image_url": "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400&h=300&fit=crop",
                "category": "displays",
                "specifications": {
                    "display": "1.14 inch TFT",
                    "resolution": "135x240 pixels",
                    "wifi": "802.11 b/g/n",
                    "bluetooth": "v4.2"
                },
                "tags": ["esp32", "display", "tft", "dashboard"]
            },
            {
                "name": "16x2 LCD Display",
                "description": "Standard 16x2 character LCD display with I2C interface for easy connection.",
                "price": 180.0,
                "image_url": "https://images.unsplash.com/photo-1558618047-3c8c76ca7d13?w=400&h=300&fit=crop",
                "category": "displays",
                "specifications": {
                    "characters": "16x2",
                    "interface": "I2C",
                    "voltage": "5V",
                    "backlight": "Blue/Green"
                },
                "tags": ["lcd", "display", "character", "i2c"]
            },
            {
                "name": "Servo Motor SG90",
                "description": "Micro servo motor with 180-degree rotation, perfect for robotics and automation projects.",
                "price": 120.0,
                "image_url": "https://images.unsplash.com/photo-1581092334651-ddf26d9a09d0?w=400&h=300&fit=crop",
                "category": "actuators",
                "specifications": {
                    "rotation": "180 degrees",
                    "torque": "1.8 kg/cm",
                    "voltage": "4.8-6V",
                    "control": "PWM"
                },
                "tags": ["servo", "motor", "robotics", "automation"]
            },
            {
                "name": "HC-SR04 Ultrasonic Sensor",
                "description": "Ultrasonic distance sensor with 2cm-400cm range, perfect for obstacle detection.",
                "price": 85.0,
                "image_url": "https://images.unsplash.com/photo-1593642532454-e138e28a63f4?w=400&h=300&fit=crop",
                "category": "sensors",
                "specifications": {
                    "range": "2cm - 400cm",
                    "accuracy": "3mm",
                    "voltage": "5V",
                    "frequency": "40kHz"
                },
                "tags": ["ultrasonic", "distance", "sensor", "obstacle"]
            },
            {
                "name": "Breadboard 830 Points",
                "description": "Standard half-size breadboard for prototyping electronic circuits without soldering.",
                "price": 150.0,
                "image_url": "https://images.unsplash.com/photo-1581092334651-ddf26d9a09d0?w=400&h=300&fit=crop",
                "category": "accessories",
                "specifications": {
                    "tie_points": "830",
                    "size": "165x55x10mm",
                    "material": "ABS plastic",
                    "color": "White"
                },
                "tags": ["breadboard", "prototyping", "solderless", "circuit"]
            }
        ]
        
        for product_data in sample_products:
            product = Product(**product_data)
            await db.products.insert_one(product.dict())

# API Routes
@api_router.get("/")
async def root():
    return {"message": "IoT Components E-commerce API"}

@api_router.get("/products", response_model=List[Product])
async def get_products(category: Optional[str] = None, search: Optional[str] = None):
    query = {}
    if category:
        query["category"] = category
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [search.lower()]}}
        ]
    
    products = await db.products.find(query).to_list(length=None)
    return [Product(**product) for product in products]

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**product)

@api_router.get("/categories")
async def get_categories():
    categories = await db.products.distinct("category")
    return {"categories": categories}

@api_router.post("/cart", response_model=Cart)
async def create_cart():
    cart = Cart()
    await db.carts.insert_one(cart.dict())
    return cart

@api_router.get("/cart/{cart_id}", response_model=Cart)
async def get_cart(cart_id: str):
    cart = await db.carts.find_one({"id": cart_id})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    return Cart(**cart)

@api_router.post("/cart/{cart_id}/items")
async def add_to_cart(cart_id: str, product_id: str, quantity: int = 1):
    # Get product
    product = await db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Get cart
    cart = await db.carts.find_one({"id": cart_id})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    cart_obj = Cart(**cart)
    
    # Check if item already exists
    existing_item = None
    for item in cart_obj.items:
        if item.product_id == product_id:
            existing_item = item
            break
    
    if existing_item:
        existing_item.quantity += quantity
    else:
        new_item = CartItem(
            product_id=product_id,
            quantity=quantity,
            price=product["price"]
        )
        cart_obj.items.append(new_item)
    
    # Recalculate total
    cart_obj.total_amount = sum(item.quantity * item.price for item in cart_obj.items)
    
    # Update cart in database
    await db.carts.update_one(
        {"id": cart_id},
        {"$set": cart_obj.dict()}
    )
    
    return {"message": "Item added to cart", "cart": cart_obj}

@api_router.delete("/cart/{cart_id}/items/{product_id}")
async def remove_from_cart(cart_id: str, product_id: str):
    cart = await db.carts.find_one({"id": cart_id})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    cart_obj = Cart(**cart)
    cart_obj.items = [item for item in cart_obj.items if item.product_id != product_id]
    cart_obj.total_amount = sum(item.quantity * item.price for item in cart_obj.items)
    
    await db.carts.update_one(
        {"id": cart_id},
        {"$set": cart_obj.dict()}
    )
    
    return {"message": "Item removed from cart", "cart": cart_obj}

@api_router.post("/payment/initiate")
async def initiate_payment(payment_request: PaymentRequest):
    try:
        # Get cart details
        cart = await db.carts.find_one({"id": payment_request.cart_id})
        if not cart:
            raise HTTPException(status_code=404, detail="Cart not found")
        
        cart_obj = Cart(**cart)
        
        # Create order
        order = Order(
            cart_id=payment_request.cart_id,
            customer_name=payment_request.customer_name,
            customer_email=payment_request.customer_email,
            customer_phone=payment_request.customer_phone,
            customer_address=payment_request.customer_address,
            total_amount=cart_obj.total_amount,
            items=cart_obj.items
        )
        
        # Store order
        await db.orders.insert_one(order.dict())
        
        # For demo purposes, simulate SSLCommerz response
        if SSLCOMMERZ_SANDBOX:
            demo_response = {
                "success": True,
                "session_key": f"demo_session_{order.id}",
                "gateway_url": f"{BASE_URL}/api/payment/demo-gateway?order_id={order.id}",
                "order_id": order.id
            }
            return demo_response
        
        # Real SSLCommerz integration would go here
        return {"success": False, "message": "Real SSLCommerz integration not configured"}
        
    except Exception as e:
        logging.error(f"Payment initiation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Payment initiation failed")

@api_router.get("/payment/demo-gateway")
async def demo_payment_gateway(order_id: str, request: Request):
    # Demo payment gateway page
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Demo Payment Gateway</title>
        <style>
            body {{ font-family: Arial, sans-serif; padding: 20px; background: #1a1a1a; color: white; }}
            .container {{ max-width: 400px; margin: 0 auto; background: #2d2d2d; padding: 20px; border-radius: 10px; }}
            button {{ background: #00ff88; color: black; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; margin: 10px; }}
            button:hover {{ background: #00cc6a; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Demo Payment Gateway</h2>
            <p>Order ID: {order_id}</p>
            <p>This is a demo payment gateway. Click below to simulate payment:</p>
            <button onclick="simulatePayment('success')">Simulate Success</button>
            <button onclick="simulatePayment('failed')">Simulate Failure</button>
        </div>
        <script>
            function simulatePayment(status) {{
                const baseUrl = window.location.origin;
                if (status === 'success') {{
                    window.location.href = baseUrl + '/payment/success?order_id={order_id}&status=VALID';
                }} else {{
                    window.location.href = baseUrl + '/payment/failed?order_id={order_id}&status=FAILED';
                }}
            }}
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@api_router.post("/payment/webhook")
async def payment_webhook(request: Request):
    # Demo webhook handler
    form_data = await request.form()
    payment_data = dict(form_data)
    
    order_id = payment_data.get("order_id")
    status = payment_data.get("status")
    
    if order_id and status:
        # Update order status
        payment_status = "completed" if status == "VALID" else "failed"
        await db.orders.update_one(
            {"id": order_id},
            {"$set": {
                "payment_status": payment_status,
                "transaction_id": payment_data.get("tran_id", f"demo_txn_{order_id}")
            }}
        )
    
    return {"status": "success"}

@api_router.get("/orders/{order_id}", response_model=Order)
async def get_order(order_id: str):
    order = await db.orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return Order(**order)

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    await init_sample_products()
    logger.info("Sample products initialized")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

from fastapi.responses import HTMLResponse