"""财务域服务：账户、分类、交易、应收应付。"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select

from app.core.database import session_scope
from app.models import Account, Category, ReceivablePayable, Transaction
from app.services._common import model_to_dict, models_to_list


# ---- Accounts ----


def list_accounts(*, book: str | None = None, include_archived: bool = False) -> list[dict]:
    with session_scope() as s:
        stmt = select(Account).order_by(Account.book, Account.name)
        if not include_archived:
            stmt = stmt.where(Account.archived.is_(False))
        if book:
            stmt = stmt.where(Account.book == book)
        return models_to_list(s.scalars(stmt).all())


def create_account(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        payload = _clean_account_data(data)
        initial = Decimal(str(payload.get("initial_balance", "0")))
        payload.setdefault("current_balance", initial)
        a = Account(**payload)
        s.add(a)
        s.flush()
        return model_to_dict(a)


def _clean_account_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at", "archived_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Categories ----


def list_categories(type_: str | None = None) -> list[dict]:
    with session_scope() as s:
        stmt = (
            select(Category)
            .where(Category.archived.is_(False))
            .order_by(Category.type, Category.sort_order, Category.name)
        )
        if type_:
            stmt = stmt.where(Category.type == type_)
        return models_to_list(s.scalars(stmt).all())


def create_category(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        c = Category(**{k: v for k, v in data.items() if v is not None})
        s.add(c)
        s.flush()
        return model_to_dict(c)


# ---- Transactions ----


def list_transactions(
    *,
    type_: str | None = None,
    account_id: int | None = None,
    category_id: int | None = None,
    project_id: int | None = None,
    customer_id: int | None = None,
    book: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 200,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(Transaction).order_by(Transaction.happened_at.desc()).limit(limit)
        if type_:
            stmt = stmt.where(Transaction.type == type_)
        if account_id:
            stmt = stmt.where(Transaction.account_id == account_id)
        if category_id:
            stmt = stmt.where(Transaction.category_id == category_id)
        if project_id:
            stmt = stmt.where(Transaction.project_id == project_id)
        if customer_id:
            stmt = stmt.where(Transaction.customer_id == customer_id)
        if book:
            stmt = stmt.where(Transaction.account_id.in_(
                select(Account.id).where(Account.book == book)
            ))
        if date_from:
            stmt = stmt.where(Transaction.happened_at >= datetime.fromisoformat(date_from))
        if date_to:
            stmt = stmt.where(Transaction.happened_at <= datetime.fromisoformat(date_to))
        return models_to_list(s.scalars(stmt).all())


def create_transaction(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        payload = _clean_transaction_data(data)
        if isinstance(payload.get("happened_at"), str):
            payload["happened_at"] = datetime.fromisoformat(
                payload["happened_at"].replace("Z", "+00:00")
            )
        t = Transaction(**payload)
        s.add(t)
        s.flush()

        # 更新账户余额
        account = s.get(Account, t.account_id)
        if account is not None:
            amount = Decimal(str(t.amount))
            if t.type == "income":
                account.current_balance += amount
            elif t.type == "expense":
                account.current_balance -= amount
            elif t.type == "transfer":
                account.current_balance -= amount
                if t.counterparty_account_id:
                    other = s.get(Account, t.counterparty_account_id)
                    if other is not None:
                        other.current_balance += amount

        return model_to_dict(t)


def _clean_transaction_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Receivables / Payables ----


def list_receivables(*, type_: str | None = None, status: str | None = None) -> list[dict]:
    with session_scope() as s:
        stmt = select(ReceivablePayable).order_by(ReceivablePayable.due_date)
        if type_:
            stmt = stmt.where(ReceivablePayable.type == type_)
        if status:
            stmt = stmt.where(ReceivablePayable.status == status)
        return models_to_list(s.scalars(stmt).all())


def create_receivable(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        payload = _clean_receivable_data(data)
        r = ReceivablePayable(**payload)
        s.add(r)
        s.flush()
        return model_to_dict(r)


def _clean_receivable_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Dashboard 统计 ----


def get_monthly_summary(year: int, month: int) -> dict:
    from calendar import monthrange

    start = datetime(year, month, 1)
    end_day = monthrange(year, month)[1]
    end = datetime(year, month, end_day, 23, 59, 59)

    with session_scope() as s:
        income = s.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.type == "income",
                Transaction.happened_at >= start,
                Transaction.happened_at <= end,
            )
        )
        expense = s.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.type == "expense",
                Transaction.happened_at >= start,
                Transaction.happened_at <= end,
            )
        )
        receivable_total = s.scalar(
            select(func.coalesce(func.sum(
                ReceivablePayable.amount_total - ReceivablePayable.amount_paid
            ), 0)).where(
                ReceivablePayable.type == "receivable",
                ReceivablePayable.status.in_(["pending", "overdue", "partial"]),
            )
        )

        return {
            "year": year,
            "month": month,
            "income": str(income or 0),
            "expense": str(expense or 0),
            "profit": str(Decimal(str(income or 0)) - Decimal(str(expense or 0))),
            "receivable_pending": str(receivable_total or 0),
        }
