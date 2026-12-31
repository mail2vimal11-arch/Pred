# Predator System - Database Models
# Version 1.0.0

import os

# Default SQLite database path
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "databases", "predator.db")
DB_PATH = DEFAULT_DB_PATH
DB_URL = f"sqlite:///{DB_PATH}"

__version__ = "1.0.0"
__author__ = "Predator Systems Team"
# Core data structures for device and log management

from sqlalchemy import Column, String, Integer, Float, Text, DateTime, Enum as SQLAlchemyEnum
from sqlalchemy.ext.declarative import declarative_base

# Create base model
Base = declarative_base()

# Device Types (Platform)
class DeviceType(SQLAlchemyEnum):
    ANDROID = "android"
    IOS = "ios"
    WINDOWS = "windows"
    LINUX = "linux"
    MACOS = "macos"
    UNKNOWN = "unknown"

# Log Types
class LogType(Enum):
    HEARTBEAT = "heartbeat"
    GEO = "geo"
    KEYS = "keys"
    AUDIO = "audio"
    CONTACTS = "contacts"
    APPS = "apps"
    FILES = "files"
    MESSAGES = "messages"
    WEB = "web"
    NETWORK = "network"
    CONFIG = "config"
    STATUS = "status"
    UNKNOWN = "unknown"

# Device Status
class DeviceStatus(Enum):
    ACTIVE = "active"
    IDLE = "idle"
    SLEEP = "sleep"
    EJECT = "eject"
    UNKNOWN = "unknown"

class DatabaseConfig:
    """Database configuration for Predator System"""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self.Base = None
        self.BATCH_SIZE = 1000
        self.TIMEOUT = 120

    def init_database(self, db_url: str = "sqlite:///predator.db"):
        """Initialize database connection"""
        from Backend.databases import sessionmanager
        sessionmanager.DB_URL = db_url
        sessionmanager.init_db()
        self.engine = sessionmanager.engine
        self.SessionLocal = sessionmanager.SessionLocal
        self.Base = sessionmanager.Base

    def get_session(self):
        """Get a database session"""
        return self.SessionLocal()

# Device Model
class Device:
    """Mobile Agent Device Model"""
    
    def __init__(self, device_id: str = None, alias: str = None, 
                 platform: DeviceType = DeviceType.UNKNOWN,
                 version: str = None, model: str = None,
                 os_version: str = None, battery: float = None,
                 last_seen: datetime = None, status: DeviceStatus = DeviceStatus.UNKNOWN,
                 config: str = None, group: str = None, user: str = None,
                 ip: str = None, location: str = None):
        
        self.device_id = device_id or str(uuid.uuid4())
        self.alias = alias
        self.platform = platform
        self.version = version
        self.model = model
        self.os_version = os_version
        self.battery = battery
        self.last_seen = last_seen or datetime.utcnow()
        self.status = status
        self.config = config
        self.group = group
        self.user = user
        self.ip = ip
        self.location = location

    def __repr__(self):
        return f"Device(id={self.device_id[:8]}..., alias={self.alias}, platform={self.platform.value})"

# Device Log Model  
class DeviceLog:
    """Device Log Entry Model"""
    
    def __init__(self, device_id: str, log_type: LogType, 
                 timestamp: datetime = None, payload: str = None,
                 config: str = None, size: int = None):
        
        self.log_id = str(uuid.uuid4())
        self.device_id = device_id
        self.log_type = log_type
        self.timestamp = timestamp or datetime.utcnow()
        self.payload = payload
        self.config = config
        self.size = size

    def __repr__(self):
        return f"DeviceLog(id={self.log_id[:8]}..., type={self.log_type.value}, device={self.device_id[:8]}...)"

# Device Config Model
class DeviceConfig:
    """Device Configuration Model"""
    
    def __init__(self, device_id: str, config_type: str, 
                 key: str, value: str, timestamp: datetime = None):
        
        self.config_id = str(uuid.uuid4())
        self.device_id = device_id
        self.config_type = config_type  # "push", "pull", "module"
        self.key = key
        self.value = value
        self.timestamp = timestamp or datetime.utcnow()

    def __repr__(self):
        return f"DeviceConfig(id={self.config_id[:8]}..., device={self.device_id[:8]}..., type={self.config_type})"

# Device Status Model
class DeviceStatus:
    """Device Status Model"""
    
    def __init__(self, device_id: str, status: DeviceStatus, 
                 last_change: datetime = None, config: str = None):
        
        self.status_id = str(uuid.uuid4())
        self.device_id = device_id
        self.status = status
        self.last_change = last_change or datetime.utcnow()
        self.config = config

    def __repr__(self):
        return f"DeviceStatus(id={self.status_id[:8]}..., device={self.device_id[:8]}..., status={self.status.value})"

# Device Group Model
class DeviceGroup:
    """Device Group Model"""
    
    def __init__(self, group_id: str, name: str, 
                 devices: list = None, config: str = None):
        
        self.group_id = group_id or str(uuid.uuid4())
        self.name = name
        self.devices = devices or []
        self.config = config

    def __repr__(self):
        return f"DeviceGroup(id={self.group_id[:8]}..., name={self.name}, devices={len(self.devices)})"

# Device User Model
class DeviceUser:
    """Device User Model"""
    
    def __init__(self, user_id: str, device_id: str, 
                 username: str, email: str, role: str = "operator",
                 permissions: list = None, last_login: datetime = None):
        
        self.user_id = user_id or str(uuid.uuid4())
        self.device_id = device_id
        self.username = username
        self.email = email
        self.role = role
        self.permissions = permissions or []
        self.last_login = last_login or datetime.utcnow()

    def __repr__(self):
        return f"DeviceUser(id={self.user_id[:8]}..., user={self.username}, device={self.device_id[:8]}...)"

# Type Aliases for convenience
Device = Device
DeviceLog = DeviceLog
DeviceConfig = DeviceConfig
DeviceStatus = DeviceStatus
DeviceGroup = DeviceGroup
DeviceUser = DeviceUser
LogType = LogType
