# Predator System - API Groups Routes
# Version 1.0.0

from fastapi import APIRouter, Response
from datetime import datetime
from typing import List, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

router = APIRouter()

@router.get("/")
async def list_groups(limit: int = Query(100),
                      offset: int = Query(0)):
    """
    List all groups
    
    Args:
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        Group list
    """
    db = sessionmanager.get_db()
    
    groups = db.query(models.DeviceGroup).limit(limit).offset(offset).all()
    db.close()
    
    return [
        {
            "group_id": g.group_id,
            "name": g.name,
            "description": g.description,
            "created": g.created.isoformat()
        }
        for g in groups
    ]

@router.get("/{group_id}")
async def get_group(group_id: str):
    """
    Get group by ID
    
    Args:
        group_id: Group ID
        
    Returns:
        Group details
    """
    db = sessionmanager.get_db()
    group = db.query(models.DeviceGroup).filter(models.DeviceGroup.group_id == group_id).first()
    db.close()
    
    if not group:
        return {"status": "not_found", "error": "Group not found"}
    
    return {
        "group_id": group.group_id,
        "name": group.name,
        "description": group.description,
        "created": group.created.isoformat()
    }
