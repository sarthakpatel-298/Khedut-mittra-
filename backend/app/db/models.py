from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    preferred_lang: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    preferred_area_unit: Mapped[str] = mapped_column(String(24), default="bigha_saurashtra", nullable=False)
    preferred_price_unit: Mapped[str] = mapped_column(String(16), default="man_20kg", nullable=False)
    district_id: Mapped[Optional[int]] = mapped_column(ForeignKey("districts.id"), nullable=True)
    role: Mapped[str] = mapped_column(String(20), default="farmer", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    profile: Mapped[Optional[FarmerProfile]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    farm_plots: Mapped[list[FarmPlot]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    district_id: Mapped[Optional[int]] = mapped_column(ForeignKey("districts.id"), nullable=True)
    taluka: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    village: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    farming_experience_years: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    primary_crops: Mapped[list[str]] = mapped_column(JSON, default=list)
    preferred_lang: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    preferred_area_unit: Mapped[str] = mapped_column(String(24), default="bigha_saurashtra", nullable=False)
    preferred_price_unit: Mapped[str] = mapped_column(String(16), default="man_20kg", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    user: Mapped[User] = relationship(back_populates="profile")


class District(Base):
    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    state_code: Mapped[str] = mapped_column(String(8), default="GJ", nullable=False)
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(120), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(120), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    agro_climatic_zone: Mapped[str] = mapped_column(String(80), nullable=False)
    avg_rainfall_mm: Mapped[float] = mapped_column(Float, default=650.0, nullable=False)


class FarmPlot(Base):
    __tablename__ = "farm_plots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), nullable=False)
    taluka: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    village: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    area_hectares: Mapped[float] = mapped_column(Float, nullable=False)
    soil_type: Mapped[str] = mapped_column(String(32), nullable=False)
    water_source: Mapped[str] = mapped_column(String(32), default="borewell", nullable=False)
    water_availability: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    owner: Mapped[User] = relationship(back_populates="farm_plots")
    district: Mapped[District] = relationship()


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(48), unique=True, index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(120), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    duration_days_min: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_days_max: Mapped[int] = mapped_column(Integer, nullable=False)
    primary_seasons: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    msp_inr_quintal: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    msp_year: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    source_tag: Mapped[str] = mapped_column(String(32), default="VERIFIED_STATIC")

    profile: Mapped[Optional[CropProfile]] = relationship(back_populates="crop", uselist=False)


class CropProfile(Base):
    __tablename__ = "crop_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), unique=True, nullable=False)
    region: Mapped[str] = mapped_column(String(64), default="Saurashtra", nullable=False)
    suitable_soils: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    water_need_mm_min: Mapped[int] = mapped_column(Integer, nullable=False)
    water_need_mm_max: Mapped[int] = mapped_column(Integer, nullable=False)
    water_tier: Mapped[str] = mapped_column(String(16), nullable=False)
    temp_min_c: Mapped[float] = mapped_column(Float, nullable=False)
    temp_max_c: Mapped[float] = mapped_column(Float, nullable=False)
    est_cost_per_ha_low: Mapped[float] = mapped_column(Float, nullable=False)
    est_cost_per_ha_high: Mapped[float] = mapped_column(Float, nullable=False)
    est_yield_qtl_per_ha_low: Mapped[float] = mapped_column(Float, nullable=False)
    est_yield_qtl_per_ha_high: Mapped[float] = mapped_column(Float, nullable=False)
    sowing_window_en: Mapped[str] = mapped_column(String(80), nullable=False)
    sowing_window_gu: Mapped[str] = mapped_column(String(120), nullable=False)
    sowing_window_hi: Mapped[str] = mapped_column(String(120), nullable=False)
    advisory_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    data_source: Mapped[str] = mapped_column(String(32), default="VERIFIED_STATIC")

    crop: Mapped[Crop] = relationship(back_populates="profile")


class CropRecommendationLog(Base):
    __tablename__ = "crop_recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    recommendations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Mandi(Base):
    __tablename__ = "mandis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(160), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(160), nullable=False)
    taluka: Mapped[str] = mapped_column(String(80), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    market_fee_pct: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    commission_pct: Mapped[float] = mapped_column(Float, default=1.5, nullable=False)
    handling_inr_per_qtl: Mapped[float] = mapped_column(Float, default=35.0, nullable=False)
    operating_days: Mapped[list[str]] = mapped_column(JSON, default=list)
    is_enam_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    district: Mapped[District] = relationship()


class MarketPrice(Base):
    __tablename__ = "market_prices"
    __table_args__ = (
        UniqueConstraint("mandi_id", "crop_id", "variety", "price_date", name="uq_market_crop_var_date"),
        Index("ix_market_prices_lookup", "crop_id", "mandi_id", "price_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mandi_id: Mapped[int] = mapped_column(ForeignKey("mandis.id", ondelete="CASCADE"), nullable=False)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    variety: Mapped[str] = mapped_column(String(64), default="Standard", nullable=False)
    price_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    min_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    max_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    modal_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    arrivals_tonnes: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    data_source: Mapped[str] = mapped_column(String(32), default="DEMO_SNAPSHOT", nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class PricePrediction(Base):
    __tablename__ = "price_predictions"
    __table_args__ = (
        Index("ix_price_predictions_lookup", "crop_id", "mandi_id", "target_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mandi_id: Mapped[int] = mapped_column(ForeignKey("mandis.id", ondelete="CASCADE"), nullable=False)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    forecast_generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_modal_inr: Mapped[float] = mapped_column(Float, nullable=False)
    lower_bound_inr: Mapped[float] = mapped_column(Float, nullable=False)
    upper_bound_inr: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    validation_mae: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    validation_smape: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class StorageFacility(Base):
    __tablename__ = "storage_facilities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(180), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(180), nullable=False)
    facility_type: Mapped[str] = mapped_column(String(32), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    capacity_mt: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_inr_per_qtl_month: Mapped[float] = mapped_column(Float, nullable=False)
    suitable_crops: Mapped[list[str]] = mapped_column(JSON, default=list)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    verified_source: Mapped[str] = mapped_column(String(64), default="DEMO_SNAPSHOT")


class Buyer(Base):
    __tablename__ = "buyers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(180), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(180), nullable=False)
    buyer_type: Mapped[str] = mapped_column(String(32), nullable=False)
    crops_bought: Mapped[list[str]] = mapped_column(JSON, default=list)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    verified_status: Mapped[str] = mapped_column(String(32), default="demo")
    notes_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Disease(Base):
    __tablename__ = "diseases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), index=True, nullable=False)
    model_class_label: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(160), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(160), nullable=False)
    pathogen_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity_default: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    symptoms_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    prevention_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    organic_remedies_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    chemical_guidance_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    when_to_consult_kvk_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    reference_source: Mapped[str] = mapped_column(String(160), default="ICAR / JAU Verified Advisory")


class CropDiseaseRecord(Base):
    __tablename__ = "crop_disease_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), nullable=False)
    image_storage_key: Mapped[str] = mapped_column(String(120), nullable=False)
    predicted_disease_id: Mapped[Optional[int]] = mapped_column(ForeignKey("diseases.id"), nullable=True)
    top_k_predictions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    user_feedback: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class FarmPlan(Base):
    __tablename__ = "farm_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    farm_id: Mapped[Optional[str]] = mapped_column(ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    season: Mapped[str] = mapped_column(String(16), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    area_hectares: Mapped[float] = mapped_column(Float, nullable=False)
    expected_yield_qtl_per_ha: Mapped[float] = mapped_column(Float, nullable=False)
    expected_price_inr_per_qtl: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    is_scenario: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    expenses: Mapped[list[FarmExpense]] = relationship(back_populates="plan", cascade="all, delete-orphan")
    revenues: Mapped[list[FarmRevenue]] = relationship(back_populates="plan", cascade="all, delete-orphan")
    crop: Mapped[Crop] = relationship()


class FarmExpense(Base):
    __tablename__ = "farm_expenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    farm_plan_id: Mapped[str] = mapped_column(ForeignKey("farm_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    quantity_note: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    plan: Mapped[FarmPlan] = relationship(back_populates="expenses")


class FarmRevenue(Base):
    __tablename__ = "farm_revenues"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    farm_plan_id: Mapped[str] = mapped_column(ForeignKey("farm_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    sale_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    quantity_qtl: Mapped[float] = mapped_column(Float, nullable=False)
    price_per_qtl_inr: Mapped[float] = mapped_column(Float, nullable=False)
    gross_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    deductions_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    net_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    mandi_id: Mapped[Optional[int]] = mapped_column(ForeignKey("mandis.id", ondelete="SET NULL"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    plan: Mapped[FarmPlan] = relationship(back_populates="revenues")


class WeatherObservation(Base):
    __tablename__ = "weather_observations"
    __table_args__ = (
        UniqueConstraint("district_id", "obs_date", "is_forecast", name="uq_weather_dist_date_fc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="CASCADE"), index=True, nullable=False)
    obs_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    temp_min_c: Mapped[float] = mapped_column(Float, nullable=False)
    temp_max_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_pct: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_mm: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    wind_kmph: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rain_probability_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    weather_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    data_source: Mapped[str] = mapped_column(String(32), default="LIVE_API", nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class WeatherAlert(Base):
    __tablename__ = "weather_alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="CASCADE"), index=True, nullable=False)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    alert_type: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    metric: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    title_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    message_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    action_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    source_tag: Mapped[str] = mapped_column(String(32), default="LIVE_API", nullable=False)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    farm_plan_id: Mapped[Optional[str]] = mapped_column(ForeignKey("farm_plans.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="custom", nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class FarmerResource(Base):
    __tablename__ = "farmer_resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[Optional[int]] = mapped_column(ForeignKey("districts.id"), index=True, nullable=True)
    resource_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(180), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(200), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(200), nullable=False)
    description_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    eligibility_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    documents_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    official_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_tag: Mapped[str] = mapped_column(String(32), default="VERIFIED_STATIC", nullable=False)
    last_verified_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)


class GovernmentScheme(Base):
    __tablename__ = "government_schemes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(24), default="central", nullable=False)  # gujarat | central
    category: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # subsidy | income_support | insurance | credit
    name_en: Mapped[str] = mapped_column(String(180), nullable=False)
    name_gu: Mapped[str] = mapped_column(String(200), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(200), nullable=False)
    description_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    benefit_summary_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    eligibility_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    documents_i18n: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    official_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_tag: Mapped[str] = mapped_column(String(32), default="VERIFIED_STATIC", nullable=False)
    last_verified_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_name: Mapped[str] = mapped_column(String(80), nullable=False)
    source_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    records_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_upserted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


# Backwards-compatible Python class aliases so existing imports continue working cleanly
Farm = FarmPlot
MandiPrice = MarketPrice
PriceForecast = PricePrediction
DiseaseScan = CropDiseaseRecord
ExpenseEntry = FarmExpense
RevenueEntry = FarmRevenue
RiskAlert = WeatherAlert
Resource = FarmerResource
