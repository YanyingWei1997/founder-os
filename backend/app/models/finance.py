"""财务域模型：accounts / categories / transactions / receivables_payables。"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import ArchivableMixin, Base, TimestampMixin, UuidMixin


class Account(UuidMixin, TimestampMixin, ArchivableMixin, Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    # bank_card / alipay / wechat_pay / cash / credit_card / other
    book: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # company / personal
    currency: Mapped[str] = mapped_column(String(3), default="CNY", nullable=False)

    account_number: Mapped[str | None] = mapped_column(String(50))
    account_holder: Mapped[str | None] = mapped_column(String(100))

    initial_balance: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0"), nullable=False
    )
    current_balance: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0"), nullable=False
    )

    # 信用卡专属
    credit_limit: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    statement_day: Mapped[int | None] = mapped_column(Integer)  # 1-31
    due_day: Mapped[int | None] = mapped_column(Integer)

    icon: Mapped[str | None] = mapped_column(String(50))
    color: Mapped[str | None] = mapped_column(String(7))
    notes: Mapped[str | None] = mapped_column(Text)


class Category(TimestampMixin, ArchivableMixin, Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # income / expense

    # 税务与预算
    deductible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    budget_monthly: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    budget_yearly: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))

    # 视觉
    icon: Mapped[str | None] = mapped_column(String(50))
    color: Mapped[str | None] = mapped_column(String(7))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Transaction(UuidMixin, TimestampMixin, Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # income / expense / transfer
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="CNY", nullable=False)
    happened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    # 账户与分类
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id"), nullable=False, index=True
    )
    counterparty_account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"))
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), nullable=False, index=True
    )
    counterparty: Mapped[str | None] = mapped_column(String(200))

    # 关联业务
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), index=True)
    subscription_id: Mapped[int | None] = mapped_column(Integer)  # Phase 2 加表后约束
    invoice_id: Mapped[int | None] = mapped_column(Integer)
    receivable_id: Mapped[int | None] = mapped_column(ForeignKey("receivables_payables.id"))

    # 税务与报销
    tax_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    tax_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    is_reimbursable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reimbursement_status: Mapped[str] = mapped_column(
        String(20), default="none", nullable=False
    )
    # none / pending / reimbursed

    # 明细
    description: Mapped[str | None] = mapped_column(Text)
    reference_number: Mapped[str | None] = mapped_column(String(100))
    fee: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    attachments: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # 来源
    source: Mapped[str] = mapped_column(String(30), default="manual", nullable=False)
    voice_record_id: Mapped[int | None] = mapped_column(Integer)


class ReceivablePayable(UuidMixin, TimestampMixin, Base):
    __tablename__ = "receivables_payables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # receivable / payable

    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True)
    supplier_name: Mapped[str | None] = mapped_column(String(200))
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), index=True)
    contract_id: Mapped[int | None] = mapped_column(Integer)  # Phase 2 加约束
    invoice_id: Mapped[int | None] = mapped_column(Integer)

    amount_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(3), default="CNY", nullable=False)

    # 时间
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    expected_pay_date: Mapped[date | None] = mapped_column(Date)

    # 催收追踪
    reminder_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_reminder_at: Mapped[datetime | None] = mapped_column(DateTime)

    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
    # pending / overdue / partial / settled / written_off
    description: Mapped[str | None] = mapped_column(Text)
