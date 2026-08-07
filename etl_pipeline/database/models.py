"""
Database Models Module
======================
Data Engineering Concept: Relational Database Schema & Object-Relational Mapping (ORM)
--------------------------------------------------------------------------------------
Relational databases structure data into tables with predefined schemas, column data types,
and integrity constraints (Primary Keys & Foreign Keys):

1. Primary Key (PK): Uniquely identifies each record in a table (e.g., `customer_id`).
   Enforces uniqueness and creates a primary index for high-speed lookups.

2. Foreign Key (FK): Establishes a link between tables (e.g., `orders.customer_id` references `customers.customer_id`).
   Enforces referential integrity, ensuring orders cannot exist for ghost customers.

3. Object-Relational Mapping (ORM): SQLAlchemy allows us to define database tables as standard Python classes.
   This abstracts SQL queries into Python code while maintaining static schema enforcement.
"""

from datetime import datetime, date
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Numeric, Date, DateTime, ForeignKey, Index
)
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Customer(Base):
    """
    Represents the `customers` database table.
    Stores clean master record information for buyers.
    """
    __tablename__ = "customers"

    customer_id = Column(Integer, primary_key=True, autoincrement=False, comment="Unique Customer Identifier")
    name = Column(String(100), nullable=False, comment="Full customer name")
    email = Column(String(150), nullable=False, unique=True, comment="Validated email address")
    join_date = Column(Date, nullable=False, comment="Date when customer created their account")
    city = Column(String(100), nullable=False, comment="Customer city location")
    created_at = Column(DateTime, server_default=func.now(), nullable=False, comment="Record insertion timestamp")

    # Relationship mapping to Orders
    orders = relationship("Order", back_populates="customer", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Customer(id={self.customer_id}, name='{self.name}', email='{self.email}')>"


class Product(Base):
    """
    Represents the `products` database table.
    Stores product catalog information and unit prices.
    """
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, autoincrement=False, comment="Unique Product Identifier")
    product_name = Column(String(150), nullable=False, comment="Name of the product")
    category = Column(String(100), nullable=False, comment="Product category classification")
    unit_price = Column(Numeric(10, 2), nullable=False, comment="Price per unit in USD")
    created_at = Column(DateTime, server_default=func.now(), nullable=False, comment="Record insertion timestamp")

    # Relationship mapping to Orders
    orders = relationship("Order", back_populates="product", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Product(id={self.product_id}, name='{self.product_name}', price={self.unit_price})>"


class Order(Base):
    """
    Represents the `orders` database table.
    Stores daily transaction records linking customers and products.
    """
    __tablename__ = "orders"

    order_id = Column(Integer, primary_key=True, autoincrement=False, comment="Unique Order Identifier")
    customer_id = Column(Integer, ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False, comment="Number of units purchased")
    unit_price = Column(Numeric(10, 2), nullable=False, comment="Unit price at time of purchase")
    total_price = Column(Numeric(10, 2), nullable=False, comment="Calculated: quantity * unit_price")
    order_date = Column(Date, nullable=False, index=True, comment="Transaction date")
    order_month = Column(String(7), nullable=False, index=True, comment="Calculated partition key: YYYY-MM")
    status = Column(String(50), nullable=False, default="COMPLETED", comment="Order status (e.g. COMPLETED, PENDING)")
    created_at = Column(DateTime, server_default=func.now(), nullable=False, comment="Record insertion timestamp")

    # Relationships
    customer = relationship("Customer", back_populates="orders")
    product = relationship("Product", back_populates="orders")

    __table_args__ = (
        Index("idx_orders_customer_date", "customer_id", "order_date"),
    )

    def __repr__(self) -> str:
        return f"<Order(id={self.order_id}, customer_id={self.customer_id}, total=${self.total_price})>"
