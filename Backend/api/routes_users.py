# Predator System - API Users Routes
# Version 1.0.0

from fastapi import APIRouter, Response
from datetime import datetime
from typing import List, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

router = APIRouter()

@router.get("/")
async def list_users(limit: int = Query(100),
                     offset: int = Query(0)):
    """
    List all users
    
    Args:
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        User list
    """
    db = sessionmanager.get_db()
    
    users = db.query(models.DeviceUser).limit(limit).offset(offset).all()
    db.close()
    
    return [
        {
            "user_id": u.user_id,
            "username": u.username,
            "email": u.email,
            "role": u.role,
            "created": u.created.isoformat()
        }
        for u in users
    ]

@router.get("/{user_id}")
async def get_user(user_id: str):
    """
    Get user by ID
    
    Args:
        user_id: User ID
        
    Returns:
        User details
    """
    db = sessionmanager.get_db()
    user = db.query(models.DeviceUser).filter(models.DeviceUser.user_id == user_id).first()
    db.close()
    
    if not user:
        return {"status": "not_found", "error": "User not found"}
    
    return {
        "user_id": user.user_id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "created": user.created.isoformat()
    }
