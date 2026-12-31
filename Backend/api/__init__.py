# Predator System - API Routes
# Version 1.0.0

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules
from Backend.api.routers import (
    health_router,
    devices_router,
    logs_router,
    config_router,
    status_router,
    groups_router,
    users_router,
    routes
)

# API version
API_VERSION = "v1"
