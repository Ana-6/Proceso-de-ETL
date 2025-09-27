"""
Sistema de Análisis de Ventas
"""

import pandas as pd
import psycopg2
from sqlalchemy import create_engine
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SimpleETL:
    def __init__(self):
        self.db_config = {
            'host': 'localhost',
            'port': '5433',
            'database': 'sales_analysis',
            'user': 'postgres',
            'password': 'ana123'
        }
        
        self.connection_string = f"postgresql+psycopg2://{self.db_config['user']}:{self.db_config['password']}@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        
        self.engine = None
        self.conn = None
        self.stats = {}
    
    def connect_db(self):
        try:
            self.engine = create_engine(self.connection_string)
            
            self.conn = psycopg2.connect(**self.db_config)
            
            logger.info(" Conectado a PostgreSQL correctamente")
            return True
        except Exception as e:
            logger.error(f"❌ Error conectando a PostgreSQL: {e}")
            return False
    
    def create_tables(self):
        try:
            cursor = self.conn.cursor()
            
            cursor.execute('DROP TABLE IF EXISTS order_details CASCADE')
            cursor.execute('DROP TABLE IF EXISTS orders CASCADE')
            cursor.execute('DROP TABLE IF EXISTS products CASCADE')
            cursor.execute('DROP TABLE IF EXISTS customers CASCADE')
            
            cursor.execute('''
                CREATE TABLE customers (
                    customerid SERIAL PRIMARY KEY,
                    firstname TEXT NOT NULL,
                    lastname TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT,
                    city TEXT,
                    country TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE products (
                    productid SERIAL PRIMARY KEY,
                    productname TEXT NOT NULL,
                    category TEXT,
                    price DECIMAL(10,2) NOT NULL,
                    stock INTEGER NOT NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE orders (
                    orderid SERIAL PRIMARY KEY,
                    customerid INTEGER NOT NULL,
                    orderdate TEXT NOT NULL,
                    status TEXT,
                    FOREIGN KEY (customerid) REFERENCES customers(customerid)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE order_details (
                    orderdetailid SERIAL PRIMARY KEY,
                    orderid INTEGER NOT NULL,
                    productid INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    unitprice DECIMAL(10,2) NOT NULL,
                    totalprice DECIMAL(10,2) NOT NULL,
                    FOREIGN KEY (orderid) REFERENCES orders(orderid),
                    FOREIGN KEY (productid) REFERENCES products(productid)
                )
            ''')
            
            self.conn.commit()
            logger.info(" Tablas creadas correctamente en PostgreSQL")
            return True
        except Exception as e:
            logger.error(f"❌ Error creando tablas: {e}")
            return False
    
    def extract_data(self):
        print(" EXTRACCIÓN DE DATOS DESDE CSV")
        print("="*50)
        
        try:
            customers_df = pd.read_csv('data/customers.csv')
            products_df = pd.read_csv('data/products.csv')
            orders_df = pd.read_csv('data/orders.csv')
            details_df = pd.read_csv('data/order_details.csv')
            
            print(f" Clientes: {len(customers_df):,} registros")
            print(f" Productos: {len(products_df):,} registros")
            print(f" Órdenes: {len(orders_df):,} registros")
            print(f" Detalles: {len(details_df):,} registros")
        
            print("\n MUESTRA DE DATOS ORIGINALES:")
            print("Clientes:", customers_df[['CustomerID', 'FirstName', 'Email']].head(2).to_string(index=False))
            print("\nProductos:", products_df[['ProductID', 'ProductName', 'Price']].head(2).to_string(index=False))
            
            return customers_df, products_df, orders_df, details_df
            
        except Exception as e:
            print(f"❌ Error en extracción: {e}")
            return None, None, None, None
    
    def transform_data(self, customers_df, products_df, orders_df, details_df):
        print("\n TRANSFORMACIÓN DE DATOS")
        print("="*50)
        
        customers_df.columns = customers_df.columns.str.lower()
        products_df.columns = products_df.columns.str.lower()
        orders_df.columns = orders_df.columns.str.lower()
        details_df.columns = details_df.columns.str.lower()
        
        customers_clean = customers_df.drop_duplicates('customerid')
        customers_clean = customers_clean.drop_duplicates('email')
        customers_clean['email'] = customers_clean['email'].str.lower().str.strip()
        
        products_clean = products_df.drop_duplicates('productid')
        products_clean = products_clean[products_clean['price'] >= 0]
        
        orders_clean = orders_df.drop_duplicates('orderid')
        valid_customer_ids = set(customers_clean['customerid'])
        orders_clean = orders_clean[orders_clean['customerid'].isin(valid_customer_ids)]
        
        details_clean = details_df.copy()
        valid_order_ids = set(orders_clean['orderid'])
        valid_product_ids = set(products_clean['productid'])
        
        details_clean = details_clean[details_clean['orderid'].isin(valid_order_ids)]
        details_clean = details_clean[details_clean['productid'].isin(valid_product_ids)]
        
        product_prices = products_clean.set_index('productid')['price'].to_dict()
        details_clean['unitprice'] = details_clean['productid'].map(product_prices)
        details_clean['totalprice'] = details_clean['quantity'] * details_clean['unitprice']
        details_clean['totalprice'] = details_clean['totalprice'].round(2)
        
        print(" Clientes limpios:", len(customers_clean))
        print(" Productos limpios:", len(products_clean))
        print(" Órdenes limpias (con clientes válidos):", len(orders_clean))
        print(" Detalles con totalprice calculado (con órdenes y productos válidos):", len(details_clean))
        
        orphan_orders = len(orders_df) - len(orders_clean)
        orphan_details = len(details_df) - len(details_clean)
        print(f" Órdenes huérfanas filtradas: {orphan_orders}")
        print(f" Detalles huérfanos filtrados: {orphan_details}")
        
        print("\n VERIFICACIÓN CÁLCULO TOTALPRICE:")
        sample = details_clean.head(3)[['orderid', 'productid', 'quantity', 'unitprice', 'totalprice']]
        print(sample.to_string(index=False))
        
        return customers_clean, products_clean, orders_clean, details_clean
    
    def load_data(self, customers_df, products_df, orders_df, details_df):
        """Cargar datos en PostgreSQL"""
        print("\n CARGA DE DATOS EN POSTGRESQL")
        print("="*50)
        
        try:
            customers_df.columns = customers_df.columns.str.lower()
            products_df.columns = products_df.columns.str.lower()
            orders_df.columns = orders_df.columns.str.lower()
            details_df.columns = details_df.columns.str.lower()
            
            customers_df.to_sql('customers', self.engine, if_exists='append', index=False)
            print(f" Clientes cargados: {len(customers_df):,}")
            
            products_df.to_sql('products', self.engine, if_exists='append', index=False)
            print(f" Productos cargados: {len(products_df):,}")
            
            orders_df.to_sql('orders', self.engine, if_exists='append', index=False)
            print(f" Órdenes cargadas: {len(orders_df):,}")
            
            details_columns = ['orderid', 'productid', 'quantity', 'unitprice', 'totalprice']
            details_df[details_columns].to_sql(
                'order_details', self.engine, if_exists='append', index=False
            )
            print(f" Detalles cargados: {len(details_df):,}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error en carga: {e}")
            return False
    
    def generate_report(self):
        """Generar reporte final"""
        print("\n REPORTE FINAL")
        print("="*60)
        
        cursor = self.conn.cursor()
        
        tables = ['customers', 'products', 'orders', 'order_details']
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f" {table}: {count:,} registros")
        
        print("\n VERIFICACIÓN FINAL DE TOTALPRICE:")
        cursor.execute("""
            SELECT orderid, productid, quantity, unitprice, totalprice, 
                   (quantity * unitprice) as calculado,
                   CASE WHEN ABS(totalprice - (quantity * unitprice)) < 0.01 THEN '✅' ELSE '❌' END as verificado
            FROM order_details 
            LIMIT 10
        """)
        
        print(f"{'orderid':>8} {'productid':>10} {'qty':>4} {'unitprice':>10} {'totalprice':>12} {'verificado':>12}")
        print("-" * 70)
        for row in cursor.fetchall():
            print(f"{row[0]:>8} {row[1]:>10} {row[2]:>4} {row[3]:>10.2f} {row[4]:>12.2f} {row[6]:>12}")
        
        print("\n VALIDACIÓN DE INTEGRIDAD REFERENCIAL:")
        cursor.execute("""
            SELECT COUNT(*) FROM orders o 
            WHERE NOT EXISTS (SELECT 1 FROM customers c WHERE c.customerid = o.customerid)
        """)
        orphan_orders = cursor.fetchone()[0]
        print(f"Órdenes huérfanas: {orphan_orders} {'✅' if orphan_orders == 0 else '❌'}")
        
        cursor.execute("""
            SELECT COUNT(*) FROM order_details od 
            WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.orderid = od.orderid)
        """)
        orphan_details = cursor.fetchone()[0]
        print(f"Detalles huérfanos: {orphan_details} {'✅' if orphan_details == 0 else '❌'}")
        
        cursor.execute("""
            SELECT COUNT(*) FROM order_details od 
            WHERE NOT EXISTS (SELECT 1 FROM products p WHERE p.productid = od.productid)
        """)
        orphan_products = cursor.fetchone()[0]
        print(f"Detalles con productos inválidos: {orphan_products} {'✅' if orphan_products == 0 else '❌'}")
    
    def run_etl(self):
        """Ejecutar proceso ETL completo"""
        print("INICIANDO SISTEMA ETL COMPLETO CON POSTGRESQL")
        print("="*60)
        
        if not self.connect_db():
            return False
        
        if not self.create_tables():
            return False
        
        customers_df, products_df, orders_df, details_df = self.extract_data()
        if customers_df is None:
            return False
        
        customers_clean, products_clean, orders_clean, details_clean = self.transform_data(
            customers_df, products_df, orders_df, details_df
        )
        
        if not self.load_data(customers_clean, products_clean, orders_clean, details_clean):
            return False
        
        self.generate_report()
        
        print("\n SISTEMA ETL COMPLETADO EXITOSAMENTE!")
        print("="*60)
        
        if self.conn:
            self.conn.close()
        return True

if __name__ == "__main__":
    etl = SimpleETL()
    success = etl.run_etl()
    
    if success:
        print("\n ¡ENTREGA COMPLETA!")
    else:
        print("\n❌ Error en el proceso ETL")