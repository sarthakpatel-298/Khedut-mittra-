from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.models import District, FarmerProfile, FarmPlot, User
from app.db.session import get_db
from app.services.units import from_hectares, to_hectares

router = APIRouter(tags=["Auth & Profile"])


class RegisterReq(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_lang: str = Field(default="gu", pattern="^(en|hi|gu)$")
    district_id: Optional[int] = None
    village: Optional[str] = Field(default=None, max_length=120)


class LoginReq(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfilePatchReq(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_lang: Optional[str] = Field(default=None, pattern="^(en|hi|gu)$")
    preferred_area_unit: Optional[str] = Field(
        default=None, pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$"
    )
    preferred_price_unit: Optional[str] = Field(default=None, pattern="^(quintal|man_20kg)$")
    district_id: Optional[int] = None
    taluka: Optional[str] = Field(default=None, max_length=80)
    village: Optional[str] = Field(default=None, max_length=120)
    farming_experience_years: Optional[int] = Field(default=None, ge=0, le=90)
    primary_crops: Optional[list[str]] = None


class FarmCreateReq(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    district_id: int
    taluka: Optional[str] = Field(default=None, max_length=80)
    village: Optional[str] = Field(default=None, max_length=80)
    area_value: float = Field(gt=0, le=5000)
    area_unit: str = Field(default="bigha_saurashtra", pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$")
    soil_type: str = Field(
        pattern="^(medium_black|deep_black|sandy_loam|clay_loam|alluvial|saline|red)$"
    )
    water_source: str = Field(default="borewell", pattern="^(rainfed|canal|borewell|well|drip)$")
    water_availability: str = Field(pattern="^(low|medium|high)$")


def _ensure_profile(db: Session, u: User) -> FarmerProfile:
    if u.profile:
        return u.profile
    prof = FarmerProfile(
        user_id=u.id,
        district_id=u.district_id,
        preferred_lang=u.preferred_lang,
        preferred_area_unit=u.preferred_area_unit,
        preferred_price_unit=u.preferred_price_unit,
    )
    db.add(prof)
    db.commit()
    db.refresh(prof)
    return prof


def _serialize_user(u: User) -> dict:
    p = u.profile
    return {
        "id": u.id,
        "full_name": u.full_name,
        "email": u.email,
        "phone": u.phone,
        "preferred_lang": u.preferred_lang,
        "preferred_area_unit": u.preferred_area_unit,
        "preferred_price_unit": u.preferred_price_unit,
        "district_id": p.district_id if p and p.district_id else u.district_id,
        "taluka": p.taluka if p else None,
        "village": p.village if p else None,
        "farming_experience_years": p.farming_experience_years if p else None,
        "primary_crops": p.primary_crops if p else [],
        "role": u.role,
    }


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterReq, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    if payload.district_id and not db.query(District).filter(District.id == payload.district_id).first():
        raise HTTPException(status_code=400, detail="Invalid district selected.")

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        preferred_lang=payload.preferred_lang,
        district_id=payload.district_id,
    )
    db.add(user)
    db.flush()
    db.add(
        FarmerProfile(
            user_id=user.id,
            district_id=payload.district_id,
            village=payload.village.strip() if payload.village else None,
            preferred_lang=payload.preferred_lang,
        )
    )
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.role)
    return envelope(
        {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)},
        data_source=DataSource.USER_INPUT,
        lang=user.preferred_lang,
    )


@router.post("/auth/login")
def login(payload: LoginReq, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    _ensure_profile(db, user)
    token = create_access_token(user.id, user.role)
    return envelope(
        {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)},
        data_source=DataSource.USER_INPUT,
        lang=user.preferred_lang,
    )


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _ensure_profile(db, user)
    return envelope(_serialize_user(user), data_source=DataSource.USER_INPUT, lang=user.preferred_lang)


@router.patch("/profile")
def update_profile(
    payload: ProfilePatchReq,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    if "district_id" in data and data["district_id"] is not None:
        if not db.query(District).filter(District.id == data["district_id"]).first():
            raise HTTPException(status_code=400, detail="Invalid district selected.")

    prof = _ensure_profile(db, user)
    for k in ("full_name", "phone", "preferred_lang", "preferred_area_unit", "preferred_price_unit", "district_id"):
        if k in data:
            setattr(user, k, data[k])
    for k in ("district_id", "taluka", "village", "farming_experience_years", "primary_crops", "preferred_lang", "preferred_area_unit", "preferred_price_unit"):
        if k in data:
            setattr(prof, k, data[k])

    db.commit()
    db.refresh(user)
    return envelope(_serialize_user(user), data_source=DataSource.USER_INPUT, lang=user.preferred_lang)


def _list_plots(user: User, db: Session):
    plots = db.query(FarmPlot).filter(FarmPlot.owner_id == user.id).order_by(FarmPlot.created_at.desc()).all()
    return [
        {
            "id": f.id,
            "name": f.name,
            "district_id": f.district_id,
            "taluka": f.taluka,
            "village": f.village,
            "area_hectares": round(f.area_hectares, 3),
            "area_acres": round(from_hectares(f.area_hectares, "acre"), 2),
            "area_bigha_saurashtra": round(from_hectares(f.area_hectares, "bigha_saurashtra"), 2),
            "soil_type": f.soil_type,
            "water_source": f.water_source,
            "water_availability": f.water_availability,
        }
        for f in plots
    ]


@router.get("/farms")
@router.get("/farm-plots")
def list_farms(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return envelope(_list_plots(user, db), data_source=DataSource.USER_INPUT, lang=user.preferred_lang)


@router.post("/farms", status_code=status.HTTP_201_CREATED)
@router.post("/farm-plots", status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreateReq,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dist = db.query(District).filter(District.id == payload.district_id).first()
    if not dist:
        raise HTTPException(status_code=400, detail="Invalid district selected.")
    area_ha = to_hectares(payload.area_value, payload.area_unit)
    plot = FarmPlot(
        owner_id=user.id,
        name=payload.name.strip(),
        district_id=dist.id,
        taluka=payload.taluka,
        village=payload.village,
        latitude=dist.center_lat,
        longitude=dist.center_lng,
        area_hectares=area_ha,
        soil_type=payload.soil_type,
        water_source=payload.water_source,
        water_availability=payload.water_availability,
    )
    db.add(plot)
    db.commit()
    db.refresh(plot)
    return envelope(
        {
            "id": plot.id,
            "name": plot.name,
            "district_id": plot.district_id,
            "area_hectares": round(plot.area_hectares, 3),
            "soil_type": plot.soil_type,
            "water_availability": plot.water_availability,
        },
        data_source=DataSource.USER_INPUT,
        lang=user.preferred_lang,
    )


@router.delete("/farms/{farm_id}")
@router.delete("/farm-plots/{farm_id}")
def delete_farm(
    farm_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plot = db.query(FarmPlot).filter(FarmPlot.id == farm_id, FarmPlot.owner_id == user.id).first()
    if not plot:
        raise HTTPException(status_code=404, detail="Farm plot not found.")
    db.delete(plot)
    db.commit()
    return envelope({"deleted": True, "id": farm_id}, data_source=DataSource.USER_INPUT)
