import React, { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { ExternalLink, MapPin, Phone, Search } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { DataProvenanceBadge } from "../components/DataProvenanceBadge";
import { EmptyState } from "../components/EmptyState";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";

const TYPES = [
  { value: "", label: "All Categories" },
  { value: "seed_dealer", label: "Certified Seed Suppliers" },
  { value: "fertilizer_dealer", label: "Fertilizer Suppliers" },
  { value: "equipment_rental", label: "Equipment Rentals" },
  { value: "soil_testing_lab", label: "Soil Testing Labs" },
  { value: "kvk_expert", label: "KVK & Agri Experts" },
  { value: "govt_office", label: "Govt. Agriculture Offices" },
  { value: "warehouse_cold_storage", label: "Warehouses & Cold Storage" },
  { value: "govt_scheme", label: "Govt. Schemes" },
  { value: "crop_insurance", label: "Crop Insurance" },
];

export const ResourcesPage: React.FC = () => {
  const { t, lang, districts } = useApp();
  const [type, setType] = useState("");
  const [districtId, setDistrictId] = useState<string>("");
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<any[]>([]);

  useEffect(() => {
    const params = new URLSearchParams({ lang, page_size: "100" });
    if (type) params.set("resource_type", type);
    if (districtId) params.set("district_id", districtId);
    if (search.trim()) params.set("search", search.trim());
    api.get<any[]>(`/resources?${params.toString()}`).then((r) => setItems(r.data));
  }, [type, districtId, search, lang]);

  const mappedItems = items.filter((r) => r.latitude && r.longitude);

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_resources")}
        subtitle="Find certified seed & fertilizer suppliers, soil labs, KVK centres, equipment rentals, govt offices & storage."
        source="VERIFIED_STATIC"
      />

      <div className="card p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
          <input
            className="input-field pl-10"
            placeholder={t("search_resources")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select className="input-field" value={type} onChange={(e) => setType(e.target.value)}>
          {TYPES.map((tp) => (
            <option key={tp.value} value={tp.value}>{tp.label}</option>
          ))}
        </select>
        <select className="input-field" value={districtId} onChange={(e) => setDistrictId(e.target.value)}>
          <option value="">All Gujarat / Saurashtra</option>
          {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
      </div>

      {/* Interactive Leaflet Map of Resources */}
      {mappedItems.length > 0 && (
        <div className="card p-3 h-[300px]">
          <MapContainer center={[22.28, 70.82]} zoom={7} className="h-full w-full">
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {mappedItems.map((r) => (
              <CircleMarker
                key={r.id}
                center={[r.latitude, r.longitude]}
                radius={8}
                pathOptions={{
                  color: r.is_verified ? "#1B5E20" : "#C97A2B",
                  fillOpacity: 0.85,
                }}
              >
                <Popup>
                  <strong>{r.name}</strong><br />
                  <span style={{ textTransform: "capitalize" }}>{r.resource_type.replace(/_/g, " ")}</span><br />
                  {r.source_tag === "DEMO_SNAPSHOT" ? "Demo Listing — verify directly" : "Verified Reference"}
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>
      )}

      {items.length === 0 ? (
        <EmptyState
          title={t("no_data")}
          action={
            <button onClick={() => { setType(""); setDistrictId(""); setSearch(""); }} className="btn-secondary text-xs">
              {t("clear_filters")}
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {items.map((r) => (
            <div key={r.id} className="card p-5 flex flex-col justify-between gap-3">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="rounded-full bg-earth-100 text-earth-700 px-2.5 py-0.5 text-xs font-bold capitalize">
                    {r.resource_type.replace(/_/g, " ")}
                  </span>
                  <DataProvenanceBadge source={r.source_tag} compact />
                </div>
                <h3 className="text-lg font-bold text-slate-900">{r.name}</h3>
                <p className="text-sm text-slate-600">{r.description}</p>
                {r.eligibility?.length > 0 && (
                  <div className="text-xs text-slate-700"><strong>Eligibility:</strong> {r.eligibility.join("; ")}</div>
                )}
                {r.documents?.length > 0 && (
                  <div className="text-xs text-slate-600"><strong>Documents:</strong> {r.documents.join(", ")}</div>
                )}
              </div>

              <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
                <div className="flex flex-wrap items-center gap-3">
                  {r.address && <span className="inline-flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {r.address}</span>}
                  {r.phone && (
                    <a href={`tel:${r.phone}`} className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline">
                      <Phone className="w-3.5 h-3.5" /> {r.phone}
                    </a>
                  )}
                </div>
                {r.official_url && (
                  <a href={r.official_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-lg bg-brand-50 px-3 py-1.5 font-bold text-brand-800 hover:bg-brand-100">
                    Official Portal <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
