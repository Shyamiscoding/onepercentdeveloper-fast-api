from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Rate(Base):
    __tablename__ = "rate"

    code: Mapped[str] = mapped_column(primary_key=True)  # 3-letter code, e.g. "EUR"
    inr_per_unit: Mapped[float]
