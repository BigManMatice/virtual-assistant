"""User model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel

if TYPE_CHECKING:
    from nova.models.approval import Approval
    from nova.models.mission import Mission


class User(BaseModel):
    """System user — owner and authority."""

    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    locale: Mapped[str] = mapped_column(String(10), default="nl", nullable=False)  # Dutch/English
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    missions: Mapped[list[Mission]] = relationship(
        "Mission", back_populates="requester", cascade="all, delete-orphan"
    )
    approvals: Mapped[list[Approval]] = relationship(
        "Approval", back_populates="decided_by_user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username})>"
