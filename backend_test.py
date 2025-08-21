#!/usr/bin/env python3
"""
Backend API Testing for IoT E-commerce Platform
Tests all backend endpoints to ensure proper functionality
"""

import requests
import json
import sys
from typing import Dict, Any, Optional
import time

# Configuration
BACKEND_URL = "https://iot-shop-future.preview.emergentagent.com/api"
TIMEOUT = 30

class IoTBackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = TIMEOUT
        self.test_results = []
        self.cart_id = None
        self.sample_product_id = None
        
    def log_test(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "response_data": response_data
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {details}")
        
    def test_products_api(self):
        """Test GET /api/products endpoint"""
        print("\n=== Testing Products API ===")
        
        try:
            response = self.session.get(f"{BACKEND_URL}/products")
            
            if response.status_code == 200:
                products = response.json()
                
                if isinstance(products, list) and len(products) > 0:
                    # Store first product ID for later tests
                    self.sample_product_id = products[0].get('id')
                    
                    # Check for expected Bangladesh pricing
                    arduino_found = False
                    esp32_found = False
                    
                    for product in products:
                        if "Arduino Uno" in product.get('name', ''):
                            arduino_found = True
                            if product.get('price') == 5120.0:
                                self.log_test("Products API - Arduino Uno Pricing", True, 
                                            f"Arduino Uno correctly priced at ৳{product['price']}")
                            else:
                                self.log_test("Products API - Arduino Uno Pricing", False, 
                                            f"Arduino Uno price mismatch: expected ৳5120, got ৳{product.get('price')}")
                        
                        if "ESP32 Development Board" in product.get('name', ''):
                            esp32_found = True
                            if product.get('price') == 900.0:
                                self.log_test("Products API - ESP32 Pricing", True, 
                                            f"ESP32 Development Board correctly priced at ৳{product['price']}")
                            else:
                                self.log_test("Products API - ESP32 Pricing", False, 
                                            f"ESP32 Development Board price mismatch: expected ৳900, got ৳{product.get('price')}")
                    
                    if not arduino_found:
                        self.log_test("Products API - Arduino Uno Availability", False, "Arduino Uno not found in products")
                    if not esp32_found:
                        self.log_test("Products API - ESP32 Availability", False, "ESP32 Development Board not found in products")
                    
                    self.log_test("Products API - Basic Functionality", True, 
                                f"Retrieved {len(products)} products successfully")
                else:
                    self.log_test("Products API - Basic Functionality", False, 
                                "No products returned or invalid response format")
            else:
                self.log_test("Products API - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Products API - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_categories_api(self):
        """Test GET /api/categories endpoint"""
        print("\n=== Testing Categories API ===")
        
        try:
            response = self.session.get(f"{BACKEND_URL}/categories")
            
            if response.status_code == 200:
                data = response.json()
                categories = data.get('categories', [])
                
                expected_categories = ['microcontrollers', 'sensors', 'cameras', 'displays', 'actuators', 'accessories']
                
                if isinstance(categories, list) and len(categories) > 0:
                    found_categories = set(categories)
                    expected_set = set(expected_categories)
                    
                    if expected_set.issubset(found_categories):
                        self.log_test("Categories API - Expected Categories", True, 
                                    f"All expected categories found: {categories}")
                    else:
                        missing = expected_set - found_categories
                        self.log_test("Categories API - Expected Categories", False, 
                                    f"Missing categories: {missing}. Found: {categories}")
                    
                    self.log_test("Categories API - Basic Functionality", True, 
                                f"Retrieved {len(categories)} categories successfully")
                else:
                    self.log_test("Categories API - Basic Functionality", False, 
                                "No categories returned or invalid response format")
            else:
                self.log_test("Categories API - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Categories API - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_product_detail_api(self):
        """Test GET /api/products/{product_id} endpoint"""
        print("\n=== Testing Product Detail API ===")
        
        if not self.sample_product_id:
            self.log_test("Product Detail API - Basic Functionality", False, 
                        "No sample product ID available for testing")
            return
        
        try:
            response = self.session.get(f"{BACKEND_URL}/products/{self.sample_product_id}")
            
            if response.status_code == 200:
                product = response.json()
                
                required_fields = ['id', 'name', 'description', 'price', 'category']
                missing_fields = [field for field in required_fields if field not in product]
                
                if not missing_fields:
                    self.log_test("Product Detail API - Basic Functionality", True, 
                                f"Product details retrieved successfully for ID: {self.sample_product_id}")
                    self.log_test("Product Detail API - Required Fields", True, 
                                f"All required fields present: {required_fields}")
                else:
                    self.log_test("Product Detail API - Required Fields", False, 
                                f"Missing required fields: {missing_fields}")
            else:
                self.log_test("Product Detail API - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Product Detail API - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_cart_creation(self):
        """Test POST /api/cart endpoint"""
        print("\n=== Testing Cart Creation ===")
        
        try:
            response = self.session.post(f"{BACKEND_URL}/cart")
            
            if response.status_code == 200:
                cart = response.json()
                
                if 'id' in cart and 'items' in cart and 'total_amount' in cart:
                    self.cart_id = cart['id']
                    self.log_test("Cart Creation - Basic Functionality", True, 
                                f"Cart created successfully with ID: {self.cart_id}")
                    
                    if cart['total_amount'] == 0.0 and len(cart['items']) == 0:
                        self.log_test("Cart Creation - Initial State", True, 
                                    "Cart initialized with empty items and zero total")
                    else:
                        self.log_test("Cart Creation - Initial State", False, 
                                    f"Cart not properly initialized: total={cart['total_amount']}, items={len(cart['items'])}")
                else:
                    self.log_test("Cart Creation - Basic Functionality", False, 
                                "Cart response missing required fields")
            else:
                self.log_test("Cart Creation - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Cart Creation - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_add_to_cart(self):
        """Test POST /api/cart/{cart_id}/items endpoint"""
        print("\n=== Testing Add to Cart ===")
        
        if not self.cart_id:
            self.log_test("Add to Cart - Basic Functionality", False, 
                        "No cart ID available for testing")
            return
            
        if not self.sample_product_id:
            self.log_test("Add to Cart - Basic Functionality", False, 
                        "No sample product ID available for testing")
            return
        
        try:
            # Add item to cart
            params = {
                'product_id': self.sample_product_id,
                'quantity': 2
            }
            response = self.session.post(f"{BACKEND_URL}/cart/{self.cart_id}/items", params=params)
            
            if response.status_code == 200:
                result = response.json()
                
                if 'message' in result and 'cart' in result:
                    cart = result['cart']
                    
                    if len(cart['items']) > 0:
                        item = cart['items'][0]
                        if (item['product_id'] == self.sample_product_id and 
                            item['quantity'] == 2 and 
                            cart['total_amount'] > 0):
                            self.log_test("Add to Cart - Basic Functionality", True, 
                                        f"Item added successfully: quantity={item['quantity']}, total=৳{cart['total_amount']}")
                        else:
                            self.log_test("Add to Cart - Basic Functionality", False, 
                                        f"Item not added correctly: {item}")
                    else:
                        self.log_test("Add to Cart - Basic Functionality", False, 
                                    "No items found in cart after adding")
                else:
                    self.log_test("Add to Cart - Basic Functionality", False, 
                                "Invalid response format")
            else:
                self.log_test("Add to Cart - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Add to Cart - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_get_cart(self):
        """Test GET /api/cart/{cart_id} endpoint"""
        print("\n=== Testing Get Cart ===")
        
        if not self.cart_id:
            self.log_test("Get Cart - Basic Functionality", False, 
                        "No cart ID available for testing")
            return
        
        try:
            response = self.session.get(f"{BACKEND_URL}/cart/{self.cart_id}")
            
            if response.status_code == 200:
                cart = response.json()
                
                required_fields = ['id', 'items', 'total_amount']
                missing_fields = [field for field in required_fields if field not in cart]
                
                if not missing_fields:
                    self.log_test("Get Cart - Basic Functionality", True, 
                                f"Cart retrieved successfully: {len(cart['items'])} items, total=৳{cart['total_amount']}")
                else:
                    self.log_test("Get Cart - Basic Functionality", False, 
                                f"Missing required fields: {missing_fields}")
            else:
                self.log_test("Get Cart - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get Cart - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_remove_from_cart(self):
        """Test DELETE /api/cart/{cart_id}/items/{product_id} endpoint"""
        print("\n=== Testing Remove from Cart ===")
        
        if not self.cart_id:
            self.log_test("Remove from Cart - Basic Functionality", False, 
                        "No cart ID available for testing")
            return
            
        if not self.sample_product_id:
            self.log_test("Remove from Cart - Basic Functionality", False, 
                        "No sample product ID available for testing")
            return
        
        try:
            response = self.session.delete(f"{BACKEND_URL}/cart/{self.cart_id}/items/{self.sample_product_id}")
            
            if response.status_code == 200:
                result = response.json()
                
                if 'message' in result and 'cart' in result:
                    cart = result['cart']
                    
                    # Check if item was removed
                    remaining_items = [item for item in cart['items'] if item['product_id'] == self.sample_product_id]
                    
                    if len(remaining_items) == 0:
                        self.log_test("Remove from Cart - Basic Functionality", True, 
                                    f"Item removed successfully: {len(cart['items'])} items remaining, total=৳{cart['total_amount']}")
                    else:
                        self.log_test("Remove from Cart - Basic Functionality", False, 
                                    "Item was not removed from cart")
                else:
                    self.log_test("Remove from Cart - Basic Functionality", False, 
                                "Invalid response format")
            else:
                self.log_test("Remove from Cart - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Remove from Cart - Basic Functionality", False, f"Exception: {str(e)}")
    
    def test_payment_initiation(self):
        """Test POST /api/payment/initiate endpoint"""
        print("\n=== Testing Payment Initiation ===")
        
        if not self.cart_id:
            self.log_test("Payment Initiation - Basic Functionality", False, 
                        "No cart ID available for testing")
            return
        
        # First, add an item back to cart for payment testing
        if self.sample_product_id:
            try:
                params = {'product_id': self.sample_product_id, 'quantity': 1}
                self.session.post(f"{BACKEND_URL}/cart/{self.cart_id}/items", params=params)
            except:
                pass  # Continue with payment test even if add fails
        
        try:
            payment_data = {
                "amount": 1000.0,
                "currency": "BDT",
                "customer_name": "Ahmed Rahman",
                "customer_email": "ahmed.rahman@example.com",
                "customer_phone": "+8801712345678",
                "customer_address": "123 Dhanmondi, Dhaka, Bangladesh",
                "cart_id": self.cart_id
            }
            
            response = self.session.post(f"{BACKEND_URL}/payment/initiate", json=payment_data)
            
            if response.status_code == 200:
                result = response.json()
                
                if 'success' in result and result['success']:
                    required_fields = ['session_key', 'gateway_url', 'order_id']
                    missing_fields = [field for field in required_fields if field not in result]
                    
                    if not missing_fields:
                        self.log_test("Payment Initiation - Basic Functionality", True, 
                                    f"Payment initiated successfully: order_id={result['order_id']}")
                        self.log_test("Payment Initiation - SSLCommerz Demo Integration", True, 
                                    f"Demo gateway URL generated: {result['gateway_url']}")
                    else:
                        self.log_test("Payment Initiation - Basic Functionality", False, 
                                    f"Missing required fields: {missing_fields}")
                else:
                    self.log_test("Payment Initiation - Basic Functionality", False, 
                                f"Payment initiation failed: {result}")
            else:
                self.log_test("Payment Initiation - Basic Functionality", False, 
                            f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Payment Initiation - Basic Functionality", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend tests"""
        print(f"🚀 Starting IoT E-commerce Backend API Tests")
        print(f"Backend URL: {BACKEND_URL}")
        print("=" * 60)
        
        # Test in logical order
        self.test_products_api()
        self.test_categories_api()
        self.test_product_detail_api()
        self.test_cart_creation()
        self.test_add_to_cart()
        self.test_get_cart()
        self.test_remove_from_cart()
        self.test_payment_initiation()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result['success'])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        if total - passed > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test']}: {result['details']}")
        
        return passed == total

if __name__ == "__main__":
    tester = IoTBackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)