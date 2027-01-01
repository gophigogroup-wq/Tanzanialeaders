from typing import Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

import models
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Tanzania Leaders API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://tanzanialeaders.co.tz",
        "https://www.tanzanialeaders.co.tz",
        "http://localhost:3000",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserCreate(BaseModel):
    institution_code: str = "TRA"
    full_name: str
    email: EmailStr
    employee_id: str
    role: models.RoleLevel = models.RoleLevel.STAFF
    department_id: Optional[int] = None
    region: Optional[str] = None
    district: Optional[str] = None


class BroadcastCreate(BaseModel):
    sender_id: int
    title: str
    body: Optional[str] = None
    broadcast_type: models.BroadcastType = models.BroadcastType.MESSAGE
    target_role: Optional[models.RoleLevel] = None
    target_department_id: Optional[int] = None
    target_region: Optional[str] = None
    live_room_url: Optional[str] = None


@app.get("/")
def health_check():
    return {"status": "online", "service": "tanzanialeaders.co.tz API"}


@app.post("/seed/tra")
def seed_tra_demo(db: Session = Depends(get_db)):
    tra = db.query(models.Institution).filter_by(code="TRA").first()
    if tra:
        return {"message": "TRA tayari ipo kwenye database."}

    tra = models.Institution(name="Tanzania Revenue Authority", code="TRA")
    db.add(tra)
    db.commit()
    db.refresh(tra)

    depts = [
        models.Department(name="Domestic Revenue Department", code="DRD", institution_id=tra.id),
        models.Department(name="Customs and Excise", code="CUSTOMS", institution_id=tra.id),
        models.Department(name="ICT Department", code="ICT", institution_id=tra.id),
    ]
    db.add_all(depts)
    db.commit()
    for d in depts:
        db.refresh(d)

    drd_id = depts[0].id
    customs_id = depts[1].id

    sample_users = [
        models.User(
            full_name="Kamishna Mkuu (CG)",
            email="cg@tra.go.tz",
            employee_id="TRA-0001",
            role=models.RoleLevel.COMMISSIONER_GENERAL,
            region="Dar es Salaam",
            institution_id=tra.id,
        ),
        models.User(
            full_name="Kamishna wa Kodi za Ndani",
            email="c_drd@tra.go.tz",
            employee_id="TRA-0002",
            role=models.RoleLevel.COMMISSIONER,
            department_id=drd_id,
            region="Dar es Salaam",
            institution_id=tra.id,
        ),
        models.User(
            full_name="Kamishna wa Forodha",
            email="c_customs@tra.go.tz",
            employee_id="TRA-0003",
            role=models.RoleLevel.COMMISSIONER,
            department_id=customs_id,
            region="Dar es Salaam",
            institution_id=tra.id,
        ),
        models.User(
            full_name="Meneja wa Mkoa - Kigoma",
            email="rm_kigoma@tra.go.tz",
            employee_id="TRA-0101",
            role=models.RoleLevel.REGIONAL_MANAGER,
            department_id=drd_id,
            region="Kigoma",
            institution_id=tra.id,
        ),
        models.User(
            full_name="Meneja wa Wilaya - Buhigwe",
            email="dm_buhigwe@tra.go.tz",
            employee_id="TRA-0201",
            role=models.RoleLevel.DISTRICT_MANAGER,
            department_id=drd_id,
            region="Kigoma",
            district="Buhigwe",
            institution_id=tra.id,
        ),
    ]
    db.add_all(sample_users)
    db.commit()
    return {"message": "TRA na watumiaji wa majaribio wameingizwa kikamilifu."}


@app.get("/departments")
def list_departments(institution_code: str = "TRA", db: Session = Depends(get_db)):
    inst = db.query(models.Institution).filter_by(code=institution_code.upper()).first()
    if not inst:
        return []
    return db.query(models.Department).filter_by(institution_id=inst.id).all()


@app.get("/users")
def list_users(
    institution_code: Optional[str] = None,
    role: Optional[models.RoleLevel] = None,
    department_id: Optional[int] = None,
    region: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.User)
    if institution_code:
        inst = db.query(models.Institution).filter_by(code=institution_code.upper()).first()
        if inst:
            query = query.filter(models.User.institution_id == inst.id)
    if role:
        query = query.filter(models.User.role == role)
    if department_id:
        query = query.filter(models.User.department_id == department_id)
    if region:
        query = query.filter(models.User.region == region)
    return query.all()


@app.post("/users")
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    inst = db.query(models.Institution).filter_by(code=payload.institution_code.upper()).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Taasisi haijapatikana. Endesha /seed/tra kwanza.")

    if db.query(models.User).filter_by(email=payload.email).first():
        raise HTTPException(status_code=400, detail="Barua pepe hii tayari imesajiliwa.")

    if db.query(models.User).filter_by(employee_id=payload.employee_id).first():
        raise HTTPException(status_code=400, detail="Namba hii ya ajira tayari ipo.")

    if payload.department_id is not None:
        dept = db.query(models.Department).filter_by(id=payload.department_id, institution_id=inst.id).first()
        if not dept:
            raise HTTPException(status_code=404, detail="Idara iliyochaguliwa haipo kwenye taasisi hii.")

    user = models.User(
        full_name=payload.full_name,
        email=payload.email,
        employee_id=payload.employee_id,
        role=payload.role,
        department_id=payload.department_id,
        region=payload.region,
        district=payload.district,
        institution_id=inst.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/broadcasts")
def create_broadcast(payload: BroadcastCreate, db: Session = Depends(get_db)):
    sender = db.query(models.User).filter_by(id=payload.sender_id).first()
    if not sender:
        raise HTTPException(status_code=404, detail="Mtumaji hajapatikana.")

    target_dept = payload.target_department_id
    if sender.role == models.RoleLevel.COMMISSIONER and sender.department_id:
        if target_dept and target_dept != sender.department_id:
            raise HTTPException(status_code=403, detail="Huna ruhusa ya kutuma kwa idara nyingine.")
        target_dept = sender.department_id

    broadcast = models.Broadcast(
        sender_id=sender.id,
        institution_id=sender.institution_id,
        title=payload.title,
        body=payload.body,
        broadcast_type=payload.broadcast_type,
        live_room_url=payload.live_room_url,
        is_live=(payload.broadcast_type == models.BroadcastType.LIVE_VIDEO),
        target_role=payload.target_role,
        target_department_id=target_dept,
        target_region=payload.target_region,
    )
    db.add(broadcast)
    db.commit()
    db.refresh(broadcast)

    recipients_query = db.query(models.User).filter_by(institution_id=sender.institution_id)
    if broadcast.target_role:
        recipients_query = recipients_query.filter(models.User.role == broadcast.target_role)
    if broadcast.target_department_id:
        recipients_query = recipients_query.filter(models.User.department_id == broadcast.target_department_id)
    if broadcast.target_region:
        recipients_query = recipients_query.filter(models.User.region == broadcast.target_region)

    return {
        "broadcast_id": broadcast.id,
        "title": broadcast.title,
        "target_recipients_count": recipients_query.count(),
        "is_live": broadcast.is_live,
    }


@app.get("/feed/{user_id}")
def get_user_feed(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Mtumiaji hajapatikana.")

    all_inst_broadcasts = (
        db.query(models.Broadcast)
        .filter_by(institution_id=user.institution_id)
        .order_by(models.Broadcast.created_at.desc())
        .all()
    )

    visible = []
    for b in all_inst_broadcasts:
        role_ok = (b.target_role is None) or (b.target_role == user.role)
        dept_ok = (b.target_department_id is None) or (b.target_department_id == user.department_id)
        region_ok = (b.target_region is None) or (b.target_region == user.region)
        if role_ok and dept_ok and region_ok:
            visible.append(b)

    return visible
