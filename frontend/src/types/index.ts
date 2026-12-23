export type Lang = "en" | "gu" | "hi";
export type AreaUnit = "bigha_saurashtra" | "bigha_standard" | "acre" | "hectare";
export type PriceUnit = "man_20kg" | "quintal";

export type DataSourceType =
  | "LIVE_API"
  | "CACHED_LIVE"
  | "VERIFIED_STATIC"
  | "DEMO_SNAPSHOT"
  | "MODEL_ESTIMATE"
  | "USER_INPUT";

export interface ResponseMeta {
  data_source: DataSourceType;
  as_of: string;
  is_simulated: boolean;
  model_version?: string | null;
  lang: string;
  note?: string | null;
}

export interface ApiEnvelope<T> {
  data: T;
  meta: ResponseMeta;
}

export interface District {
  id: number;
  slug: string;
  region: string;
  name: string;
  name_en: string;
  name_gu: string;
  name_hi: string;
  center_lat: number;
  center_lng: number;
  agro_climatic_zone: string;
  avg_rainfall_mm: number;
}

export interface CropItem {
  id: number;
  slug: string;
  name: string;
  name_en: string;
  name_gu: string;
  name_hi: string;
  category: string;
  duration_days_min: number;
  duration_days_max: number;
  primary_seasons: string[];
  msp_inr_quintal: number | null;
  msp_year: string | null;
}

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  preferred_lang: Lang;
  preferred_area_unit: AreaUnit;
  preferred_price_unit: PriceUnit;
  district_id?: number | null;
  role: string;
}

export interface MandiItem {
  id: number;
  external_code: string;
  district_id: number;
  district_name: string;
  name: string;
  taluka: string;
  latitude: number;
  longitude: number;
  market_fee_pct: number;
  commission_pct: number;
  handling_inr_per_qtl: number;
  is_enam_enabled: boolean;
  contact_phone?: string | null;
}

