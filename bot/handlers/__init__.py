from aiogram import Router

from .start import router as start_router
from .bosses import router as bosses_router
from .subscribe import router as subscribe_router
from .records import router as records_router
from .players import router as players_router
from .groups import router as groups_router
from .link import router as link_router

__all__ = [
    "start_router",
    "bosses_router",
    "subscribe_router",
    "records_router",
    "players_router",
    "groups_router",
    "link_router",
]
