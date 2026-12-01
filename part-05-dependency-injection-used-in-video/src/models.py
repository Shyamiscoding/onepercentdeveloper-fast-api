from sqlmodel import Field, SQLModel


class Rate(SQLModel, table=True):
    code: str = Field(primary_key=True)  # 3-letter code, e.g. "EUR"
    inr_per_unit: float
