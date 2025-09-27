from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Customer:
    """Modelo para representar un cliente"""
    CustomerID: int
    FirstName: str
    LastName: str
    Email: str
    Phone: Optional[str] = None
    City: Optional[str] = None
    Country: Optional[str] = None

@dataclass
class Product:
    """Modelo para representar un producto"""
    ProductID: int
    ProductName: str
    Category: Optional[str] = None
    Price: float = 0.0
    Stock: int = 0

@dataclass
class Order:
    """Modelo para representar una orden"""
    OrderID: int
    CustomerID: int
    OrderDate: str  # Mantenemos como string para simplificar
    Status: str

@dataclass
class OrderDetail:
    """Modelo para representar detalle de orden"""
    OrderID: int
    ProductID: int
    Quantity: int
    TotalPrice: float

@dataclass
class ProcessedOrderDetail:
    """Modelo para detalle de orden procesado (con precio unitario)"""
    OrderID: int
    ProductID: int
    Quantity: int
    UnitPrice: float
    TotalPrice: float