# Column + Table: only for the link table · ForeignKey: the link to another table
# CheckConstraint / Index: table-level rules, used in __table_args__
from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, Table, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):  # the parent of every model — "classes that inherit me are tables"
    pass  # nothing to add; Base.metadata (the list of all tables) comes with it


class Rate(Base):  # inherits Base -> this class is a TABLE
    __tablename__ = "rate"  # the table's name in SQL (required on every model)

    code: Mapped[str] = mapped_column(primary_key=True)  # 3-letter code, e.g. "EUR" — the row's id
    # a plain column: float -> NOT NULL number; no rules, so no mapped_column()
    inr_per_unit: Mapped[float]


# MANY-to-MANY link table: one row per (subscriber, currency) pair — just 2 foreign keys, so Table(), not a class
watch = Table(
    "watch",  # the table's name in SQL
    Base.metadata,  # register it in Base's list of tables, so create_all() creates it too
    Column(
        "subscriber_id", ForeignKey("subscriber.id", ondelete="CASCADE"), primary_key=True
    ),  # -> subscriber.id
    Column("code", ForeignKey("rate.code", ondelete="CASCADE"), primary_key=True),  # -> rate.code
    UniqueConstraint("subscriber_id", "code"),  # the same pair can't repeat
)  # both columns are the primary key together: the same pair can't be stored twice


class Subscriber(Base):  # inherits Base -> this class is a TABLE
    __tablename__ = "subscriber"  # the table's name in SQL

    id: Mapped[int] = mapped_column(primary_key=True)  # integer PK -> numbers itself 1, 2, 3…
    email: Mapped[str] = mapped_column(unique=True)  # UNIQUE: the DB refuses duplicates
    # ONE subscriber -> MANY conversions. NOT a column: a Python list, filled from conversion.subscriber_id
    conversions: Mapped[list["Conversion"]] = relationship(
        back_populates="subscriber",  # the matching relationship on the other side: Conversion.subscriber
        cascade="all, delete-orphan",  # delete a subscriber -> their conversions go too
    )
    # MANY subscribers <-> MANY rates. secondary=watch: "go THROUGH the watch table to find the rates"
    watchlist: Mapped[list["Rate"]] = relationship(secondary=watch)


class Conversion(Base):  # inherits Base -> this class is a TABLE
    __tablename__ = "conversion"  # the table's name in SQL
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="amount_positive"),  # DB refuses ₹0 or negative
        Index(
            "ix_conversion_subscriber_code", "subscriber_id", "to_code"
        ),  # fast: Shruti's EUR conversions
    )

    id: Mapped[int] = mapped_column(primary_key=True)  # numbers itself 1, 2, 3…
    amount_inr: Mapped[float]  # NOT NULL number
    # NOT NULL text — the currency we converted to, e.g. "EUR"
    to_code: Mapped[str]
    # NOT NULL number — the result
    converted: Mapped[float]
    # the FOREIGN KEY lives on the MANY side: which subscriber did this conversion
    subscriber_id: Mapped[int | None] = (
        mapped_column(  # | None -> may be empty (an anonymous conversion)
            ForeignKey(
                "subscriber.id", ondelete="CASCADE"
            )  # points at subscriber.id; subscriber deleted -> row deleted
        )
    )
    # the Python side of the same link: conversion.subscriber -> ONE Subscriber object
    subscriber: Mapped["Subscriber | None"] = relationship(back_populates="conversions")
