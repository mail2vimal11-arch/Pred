# Shared Constants - Predator System
# Version 1.0.0

# Protocol Constants
PROTOCOL_VERSION = "1.0.0"
PROTOCOL_PREFIX = "PREDATOR"

# API Constants
API_VERSION = "v1"
API_PREFIX = "/api"
HEARTBEAT_INTERVAL = 30  # seconds
HEARTBEAT_TIMEOUT = 120  # seconds

# Database Constants
DB_PREFIX = "predator"
DB_VERSION = 1

# Encryption Constants
ENCRYPTION_ALGORITHM = "AES-256-GCM"
ENCRYPTION_KEY_SIZE = 32  # 256 bits
ENCRYPTION_NONCE_SIZE = 12  # 96 bits

# Module Constants
MODULE_KEY = "heartbeat"  # Used for module registration
MODULE_TIMEOUT = 300  # 5 minutes
MODULE_MAX_LOGS = 1000  # Per session

# Network Constants
NETWORK_BUFFER_SIZE = 4096
NETWORK_TIMEOUT = 60

# Device Constants
DEVICE_IDLE_TIMEOUT = 3600  # 1 hour
DEVICE_MAX_NAME_LEN = 50
