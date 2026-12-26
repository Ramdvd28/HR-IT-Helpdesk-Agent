from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SelfLookup(Strict):
    employee_id: Literal["E001"]


class Ticket(Strict):
    category: Literal["vpn", "password", "device"]


class Confirmation(Strict):
    token: str = Field(pattern=r"^[a-f0-9]{32}$")


class Balance(Strict):
    days: int = Field(ge=0, le=365)


class Department(Strict):
    department: Literal["Engineering", "Finance", "Operations"]


class Receipt(Strict):
    ticket: int = Field(gt=0)


DESCRIPTIONS = {
    "vpn": "Unable to connect to VPN",
    "password": "Password reset assistance",
    "device": "Laptop support requested",
}
TOOLS = {
    "get_leave_balance": (SelfLookup, Balance),
    "get_employee_department": (SelfLookup, Department),
    "prepare_ticket": (Ticket, Confirmation),
    "create_ticket": (Confirmation, Receipt),
}
