# seed.py
"""
Seed de dados para o projeto Nutri Store API.

O que ele faz:
- (Opcional) limpa TODAS as tabelas (TRUNCATE + RESTART IDENTITY + CASCADE)
- cria categorias, produtos, lotes (inclui lotes vencidos e a vencer)
- cria clientes
- cria alguns pedidos e roda o fluxo:
  - PENDING (não confirma)
  - CONFIRMED (reserva FEFO)
  - SHIPPED (reserva FEFO + baixa/fulfill)

Como rodar:
  python seed.py --reset
  python seed.py --no-reset
"""

from __future__ import annotations

import argparse
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

# Importa engine / SessionLocal do seu projeto
from app.core.db import SessionLocal

# Importa models
from app.models.category import Category
from app.models.product import Product
from app.models.batch import Batch
from app.models.customer import Customer
from app.models.order import Order
from app.models.order_item import OrderItem

# Importa serviços (para gerar allocations/movements consistentes)
from app.services.inventory import reserve_stock_fefo, fulfill_order


def load_env_if_needed() -> None:
    """Carrega .env simples (sem dependências), se existir e DATABASE_URL não estiver setada."""
    if os.getenv("DATABASE_URL"):
        return

    env_path = Path(".env")
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and not os.getenv(k):
            os.environ[k] = v


def reset_db(db: Session) -> None:
    """
    Apaga tudo e reinicia IDs (PostgreSQL), mas só trunca tabelas que existem.
    """
    tables = [
        "inventory_movements",
        "order_allocations",
        "order_items",
        "orders",
        "customers",
        "batches",
        "products",
        "categories",
    ]

    existing = set(
        r[0]
        for r in db.execute(
            text("""
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
            """)
        ).all()
    )

    to_truncate = [t for t in tables if t in existing]
    if not to_truncate:
        db.commit()
        return

    sql = f"TRUNCATE TABLE {', '.join(to_truncate)} RESTART IDENTITY CASCADE;"
    db.execute(text(sql))
    db.commit()


def create_categories(db: Session) -> dict[str, Category]:
    cats = [
        Category(name="Performance"),
        Category(name="Saúde & Bem-estar"),
        Category(name="Chás & Fitoterápicos"),
    ]
    db.add_all(cats)
    db.commit()
    for c in cats:
        db.refresh(c)

    return {c.name: c for c in cats}


def create_products(db: Session, cats: dict[str, Category]) -> dict[str, Product]:
    products = [
        Product(
            sku="CREATINA-300G",
            name="Creatina Monohidratada 300g",
            brand="BioStack",
            unit="g",
            category_id=cats["Performance"].id,
            active=True,
        ),
        Product(
            sku="WHEY-CONC-900G",
            name="Whey Protein Concentrado 900g",
            brand="VitaForge",
            unit="g",
            category_id=cats["Performance"].id,
            active=True,
        ),
        Product(
            sku="OMEGA3-120CPS",
            name="Ômega 3 120 cápsulas",
            brand="NaturaCore",
            unit="caps",
            category_id=cats["Saúde & Bem-estar"].id,
            active=True,
        ),
        Product(
            sku="MULTI-AZ-60CPS",
            name="Multivitamínico A-Z 60 cápsulas",
            brand="NaturaCore",
            unit="caps",
            category_id=cats["Saúde & Bem-estar"].id,
            active=True,
        ),
        Product(
            sku="CHA-VERDE-100G",
            name="Chá Verde 100g",
            brand="HerbalWay",
            unit="g",
            category_id=cats["Chás & Fitoterápicos"].id,
            active=True,
        ),
        Product(
            sku="MAGNESIO-90CPS",
            name="Magnésio Quelato 90 cápsulas",
            brand="NaturaCore",
            unit="caps",
            category_id=cats["Saúde & Bem-estar"].id,
            active=True,
        ),
        Product(
            sku="COLAGENO-300G",
            name="Colágeno Hidrolisado 300g",
            brand="VitaForge",
            unit="g",
            category_id=cats["Saúde & Bem-estar"].id,
            active=True,
        ),
        Product(
            sku="ZMA-90CPS",
            name="ZMA 90 cápsulas",
            brand="BioStack",
            unit="caps",
            category_id=cats["Performance"].id,
            active=True,
        ),
        Product(
            sku="PRE-TREINO-250G",
            name="Pré-treino 250g",
            brand="BioStack",
            unit="g",
            category_id=cats["Performance"].id,
            active=True,
        ),
        Product(
            sku="PROBIOTICO-30CPS",
            name="Probiótico 30 cápsulas",
            brand="NaturaCore",
            unit="caps",
            category_id=cats["Saúde & Bem-estar"].id,
            active=True,
        ),
    ]

    db.add_all(products)
    db.commit()
    for p in products:
        db.refresh(p)

    return {p.sku: p for p in products}


def create_batches(db: Session, products: dict[str, Product]) -> None:
    today = date.today()

    def add_batch(
        sku: str,
        batch_code: str,
        days_to_expire: int,
        qty: int,
        received_days_ago: int,
        supplier: str,
    ):
        exp = today + timedelta(days=days_to_expire)
        received = today - timedelta(days=received_days_ago)
        p = products[sku]
        b = Batch(
            product_id=p.id,
            batch_code=batch_code,
            expiry_date=exp,
            received_at=received,
            qty_total=qty,
            qty_available=qty,  # segurança
            supplier_name=supplier,
        )
        db.add(b)

    # Creatina (produto 1 no seu exemplo): 3 lotes (um vence antes)
    add_batch("CREATINA-300G", "LOT-CT-2025-01", 40, 25, 5, "Fornecedor C")
    add_batch("CREATINA-300G", "LOT-CT-2025-02", 140, 60, 3, "Fornecedor D")
    add_batch("CREATINA-300G", "LOT-CT-2024-OLD", -10, 10, 120, "Fornecedor Antigo")  # vencido (relatório)

    # Whey: 2 lotes
    add_batch("WHEY-CONC-900G", "LOT-WH-2025-01", 60, 40, 10, "Fornecedor A")
    add_batch("WHEY-CONC-900G", "LOT-WH-2025-02", 200, 80, 20, "Fornecedor B")

    # Ômega 3: 2 lotes
    add_batch("OMEGA3-120CPS", "LOT-OM-2025-01", 25, 30, 15, "Fornecedor Saúde")
    add_batch("OMEGA3-120CPS", "LOT-OM-2025-02", 180, 60, 25, "Fornecedor Saúde")

    # Multivitamínico: 1 lote
    add_batch("MULTI-AZ-60CPS", "LOT-MV-2025-01", 90, 70, 8, "Fornecedor Farma")

    # Chá Verde: 1 lote (perto de vencer)
    add_batch("CHA-VERDE-100G", "LOT-CV-2025-01", 12, 35, 30, "Fornecedor Herbal")

    # Magnésio: 1 lote
    add_batch("MAGNESIO-90CPS", "LOT-MG-2025-01", 120, 55, 12, "Fornecedor Farma")

    # Colágeno: 1 lote
    add_batch("COLAGENO-300G", "LOT-CL-2025-01", 160, 45, 18, "Fornecedor Nutri")

    # ZMA: 1 lote
    add_batch("ZMA-90CPS", "LOT-ZM-2025-01", 75, 50, 7, "Fornecedor Performance")

    # Pré-treino: 1 lote
    add_batch("PRE-TREINO-250G", "LOT-PT-2025-01", 110, 40, 6, "Fornecedor Performance")

    # Probiótico: 1 lote
    add_batch("PROBIOTICO-30CPS", "LOT-PB-2025-01", 45, 25, 9, "Fornecedor Saúde")

    db.commit()


def create_customers(db: Session) -> dict[str, Customer]:
    customers = [
        Customer(name="Leonardo Guilhon", email="leo@email.com", cpf="00000000000"),
        Customer(name="Mariana Souza", email="mariana@email.com", cpf="11111111111"),
        Customer(name="Carlos Ferreira", email="carlos@email.com", cpf="22222222222"),
    ]
    db.add_all(customers)
    db.commit()
    for c in customers:
        db.refresh(c)
    return {c.email: c for c in customers}


def create_orders_and_run_flow(db: Session, customers: dict[str, Customer], products: dict[str, Product]) -> None:
    """
    Cria 3 pedidos:
    - Pedido A: PENDING
    - Pedido B: CONFIRMED (reserva FEFO)
    - Pedido C: SHIPPED (reserva + fulfill)
    """
    # Pedido A (PENDING)
    order_a = Order(customer_id=customers["leo@email.com"].id, status="PENDING", total_amount=0)
    item_a1 = OrderItem(
        product_id=products["CREATINA-300G"].id,
        qty=2,
        unit_price=89.90,
        subtotal=179.80,
    )
    order_a.items.append(item_a1)
    order_a.total_amount = float(item_a1.subtotal)
    db.add(order_a)
    db.commit()
    db.refresh(order_a)

    # Pedido B (vai virar CONFIRMED) - força pegar de FEFO se necessário
    order_b = Order(customer_id=customers["mariana@email.com"].id, status="PENDING", total_amount=0)
    item_b1 = OrderItem(
        product_id=products["CREATINA-300G"].id,
        qty=40,  # vai pegar 25 do lote mais perto + 15 do próximo
        unit_price=84.90,
        subtotal=40 * 84.90,
    )
    order_b.items.append(item_b1)
    order_b.total_amount = float(item_b1.subtotal)
    db.add(order_b)
    db.commit()
    db.refresh(order_b)

    # Recarrega com items antes de confirmar
    reserve_stock_fefo(db, order_b)

    # Pedido C (vai virar SHIPPED)
    order_c = Order(customer_id=customers["carlos@email.com"].id, status="PENDING", total_amount=0)
    item_c1 = OrderItem(
        product_id=products["WHEY-CONC-900G"].id,
        qty=1,
        unit_price=149.90,
        subtotal=149.90,
    )
    item_c2 = OrderItem(
        product_id=products["OMEGA3-120CPS"].id,
        qty=2,
        unit_price=59.90,
        subtotal=119.80,
    )
    order_c.items.extend([item_c1, item_c2])
    order_c.total_amount = float(item_c1.subtotal) + float(item_c2.subtotal)
    db.add(order_c)
    db.commit()
    db.refresh(order_c)

    reserve_stock_fefo(db, order_c)
    fulfill_order(db, order_c)


def main() -> None:
    load_env_if_needed()

    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", dest="reset", action="store_true", help="Limpa todas as tabelas antes de semear")
    parser.add_argument("--no-reset", dest="reset", action="store_false", help="Não limpa as tabelas antes de semear")
    parser.set_defaults(reset=True)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.reset:
            reset_db(db)

        cats = create_categories(db)
        prods = create_products(db, cats)
        create_batches(db, prods)
        custs = create_customers(db)
        create_orders_and_run_flow(db, custs, prods)

        print("✅ Seed concluído com sucesso!")
        print("- Categorias, Produtos, Lotes, Clientes e Pedidos criados.")
        print("- Há pedidos em PENDING, CONFIRMED e SHIPPED para testar.")
        print("- Teste relatórios em: /inventory/expired, /inventory/expiring, /reports/stock-summary")

    finally:
        db.close()


if __name__ == "__main__":
    main()
