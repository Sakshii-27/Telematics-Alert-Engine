from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..schemas.rules import (
    AlertRuleCreate,
    AlertRuleUpdate,
    AlertRuleResponse
)
from ..models.rules import AlertRule

router = APIRouter()


@router.get("/api/v1/rules", response_model=List[AlertRuleResponse])
def get_all_rules(db: Session = Depends(get_db)):
    rules = db.query(AlertRule).all()
    return rules


@router.get("/api/v1/rules/{rule_id}", response_model=AlertRuleResponse)
def get_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.post("/api/v1/rules", response_model=AlertRuleResponse)
def create_rule(rule: AlertRuleCreate, db: Session = Depends(get_db)):
    # Normalize vehicle_type to lowercase for case-insensitive matching
    vehicle_type = rule.vehicle_type.lower() if rule.vehicle_type else None

    db_rule = AlertRule(
        name=rule.name,
        vehicle_type=vehicle_type,
        rule_type=rule.rule_type,
        telemetry_field=rule.telemetry_field,
        operator=rule.operator,
        threshold=rule.threshold,
        window_seconds=rule.window_seconds,
        is_active=rule.is_active
    )
    db.add(db_rule)
    db.commit()
    db.refresh(db_rule)
    return db_rule


@router.put("/api/v1/rules/{rule_id}", response_model=AlertRuleResponse)
def update_rule(rule_id: int, rule: AlertRuleUpdate, db: Session = Depends(get_db)):
    db_rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not db_rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    update_data = rule.model_dump(exclude_unset=True)

    # Normalize vehicle_type to lowercase if provided
    if "vehicle_type" in update_data and update_data["vehicle_type"]:
        update_data["vehicle_type"] = update_data["vehicle_type"].lower()

    for key, value in update_data.items():
        setattr(db_rule, key, value)

    db.commit()
    db.refresh(db_rule)
    return db_rule


@router.delete("/api/v1/rules/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    db_rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not db_rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    db.delete(db_rule)
    db.commit()
    return {"message": "Rule deleted successfully"}