# Predator System - Databases
# Version 1.0.0

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules - export from models
from Backend.databases.models import (
    Device,
    DeviceLog,
    DeviceConfig,
    DeviceStatus,
    DeviceGroup,
    DeviceUser,
    LogType,
    DatabaseConfig
)

# Session manager
from Backend.databases.sessionmanager import (
    init_db,
    get_db,
    get_session
)

# Export all
__all__ = [
    "Device", "DeviceLog", "DeviceConfig", "DeviceStatus", "DeviceGroup", "DeviceUser",
    "LogType", "DatabaseConfig",
    "init_db", "get_db", "get_session"
]
