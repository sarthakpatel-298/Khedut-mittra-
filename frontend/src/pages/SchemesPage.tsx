import React, { useEffect, useState } from "react";
import {
  CalendarCheck,
  CheckCircle2,
  ExternalLink,
  FileText,
  Landmark,
  ListChecks,
  Search,
  ShieldAlert,
} from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { DataProvenanceBadge } from "../components/DataProvenanceBadge";
import { EmptyState } from "../components/EmptyState";
import { LoadingState } from "../components/LoadingState";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";

export const SchemesPage: React.FC = () => {
  const { t, lang } = useApp();
  const [items, setItems] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [scope, setScope] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({ lang, page_size: "50" });
    if (scope) params.set("scope", scope);
    if (category) params.set("category", category);
    if (search.trim()) params.set("search", search.trim());

    api
      .get<any[]>(`/schemes?${params.toString()}`)
      .then((res) => setItems(res.data || []))
      .catch((e: any) => setError(e.message || "Could not load government schemes."))
      .finally(() => setLoading(false));
  }, [lang, scope, category, search]);

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_schemes")}
        subtitle="Searchable directory of verified Gujarat & Government of India subsidies, insurance, income support & credit schemes."
        source="VERIFIED_STATIC"
      />

      {/* Non-Promise Official Eligibility Disclaimer */}
      <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 flex items-start gap-3 text-xs sm:text-sm text-amber-900">
        <ShieldAlert className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
        <div>
          <strong>Important Notice:</strong> KhedutMitra AI provides summarized reference guidance only. We <strong>do not promise eligibility or financial assistance</strong>. Final eligibility, benefit amounts, deadlines, and approval strictly depend on official government rules and verification on <strong>.gov.in</strong> portals.
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
          <input
            className="input-field pl-10"
            placeholder={t("search_schemes")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select className="input-field" value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="">All Scopes (Gujarat & Central)</option>
          <option value="gujarat">Gujarat State Schemes</option>
          <option value="central">Central Govt. Schemes</option>
        </select>
        <select className="input-field" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Categories</option>
          <option value="subsidy">Subsidy / Equipment</option>
          <option value="income_support">Income Support</option>
          <option value="insurance">Crop Insurance</option>
          <option value="credit">Agricultural Credit</option>
        </select>
      </div>

      {loading ? (
        <LoadingState message={t("loading")} />
      ) : error ? (
        <div className="card p-6 text-red-700 text-sm">{error}</div>
      ) : items.length === 0 ? (
        <EmptyState
          title={t("no_data")}
          action={
            <button onClick={() => { setSearch(""); setScope(""); setCategory(""); }} className="btn-secondary text-xs">
              {t("clear_filters")}
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {items.map((s) => (
            <article key={s.id} className="card p-6 flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="rounded-full bg-brand-50 border border-brand-200 px-3 py-0.5 text-xs font-bold text-brand-800 capitalize">
                      {s.scope} · {s.category.replace("_", " ")}
                    </span>
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
                      <CalendarCheck className="w-3.5 h-3.5" /> {t("verified_on")}: {s.last_verified_date || "—"}
                    </span>
                  </div>
                  <DataProvenanceBadge source={s.source_tag} compact />
                </div>

                <h2 className="text-xl font-bold text-slate-900 flex items-start gap-2">
                  <Landmark className="w-5 h-5 text-brand-700 shrink-0 mt-1" />
                  <span>{s.name}</span>
                </h2>

                <div className="text-sm text-slate-600 leading-relaxed">
                  <strong className="text-slate-800">{t("scheme_purpose")}:</strong> {s.description}
                </div>

                {s.benefit_summary && (
                  <div className="rounded-xl bg-brand-50/70 border border-brand-200 p-3 text-sm text-brand-900">
                    <strong>{t("scheme_benefits")}:</strong> {s.benefit_summary}
                  </div>
                )}

                {s.eligibility?.length > 0 && (
                  <div className="text-xs sm:text-sm">
                    <div className="font-bold text-brand-800 flex items-center gap-1.5 mb-1">
                      <CheckCircle2 className="w-4 h-4" /> {t("scheme_eligibility")}
                    </div>
                    <ul className="list-disc pl-5 text-slate-700 space-y-0.5">
                      {s.eligibility.map((item: string, i: number) => <li key={i}>{item}</li>)}
                    </ul>
                  </div>
                )}

                {s.documents?.length > 0 && (
                  <div className="text-xs sm:text-sm text-slate-700">
                    <div className="font-bold text-slate-800 flex items-center gap-1.5 mb-1.5">
                      <FileText className="w-4 h-4 text-slate-500" /> {t("scheme_documents")}
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {s.documents.map((doc: string, i: number) => (
                        <span key={i} className="rounded-lg bg-slate-100 border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700">
                          {doc}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {s.application_steps?.length > 0 && (
                  <div className="rounded-xl bg-canvas border border-slate-200 p-3.5 text-xs sm:text-sm">
                    <div className="font-bold text-slate-900 flex items-center gap-1.5 mb-1.5">
                      <ListChecks className="w-4 h-4 text-brand-700" /> {t("scheme_steps")}
                    </div>
                    <ol className="list-decimal pl-5 text-slate-700 space-y-1">
                      {s.application_steps.map((step: string, i: number) => <li key={i}>{step}</li>)}
                    </ol>
                  </div>
                )}
              </div>

              <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                <span className="text-[11px] text-slate-500 max-w-xs">
                  Verify active window & official rules before applying.
                </span>
                {s.official_url && (
                  <a
                    href={s.official_url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-primary text-xs py-2.5"
                  >
                    {t("official_portal")} <ExternalLink className="w-4 h-4" />
                  </a>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
