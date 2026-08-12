from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database import get_db
from ..schemas.alert import AlertResponse, AlertStatusUpdate, AlertStatus
from ..models.alert import Alert

router = APIRouter()


@router.get("/api/v1/alerts", response_model=List[AlertResponse])
def get_alerts(
    vehicle_id: Optional[str] = Query(None),
    status: Optional[AlertStatus] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Alert)

    if vehicle_id:
        query = query.filter(Alert.vehicle_id == vehicle_id)
    if status:
        query = query.filter(Alert.status == status)

    return query.order_by(Alert.triggered_at.desc()).all()


@router.get("/api/v1/alerts/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/api/v1/alerts/{alert_id}/status", response_model=AlertResponse)
def update_alert_status(alert_id: int, update: AlertStatusUpdate, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = update.status
    db.commit()
    db.refresh(alert)
    return alert