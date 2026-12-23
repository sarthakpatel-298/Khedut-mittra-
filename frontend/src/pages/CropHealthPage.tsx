import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Cpu,
  History,
  Phone,
  ShieldAlert,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { SelectField } from "../components/InputField";
import { EmptyState } from "../components/EmptyState";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";

export const CropHealthPage: React.FC = () => {
  const { t, lang, crops, user } = useApp();
  const [cropSlug, setCropSlug] = useState("maize");
  const [experimentalAll, setExperimentalAll] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [library, setLibrary] = useState<any[]>([]);
  const [safetyList, setSafetyList] = useState<string[]>([]);
  const [modelMeta, setModelMeta] = useState<{ loaded: boolean; version: string; classes: number }>({
    loaded: false,
    version: "",
    classes: 0,
  });
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<any>(`/crop-health/diseases?crop_slug=${cropSlug}&lang=${lang}`).then((res) => {
      setLibrary(res.data.diseases || []);
      setSafetyList(res.data.safety_guidance || []);
      setModelMeta({
        loaded: Boolean(res.data.model_loaded),
        version: res.data.model_version || "",
        classes: res.data.num_model_classes || 0,
      });
    });
  }, [cropSlug, lang]);

  const loadHistory = () => {
    if (!user) {
      setHistory([]);
      return;
    }
    api.get<any[]>(`/crop-health/history?lang=${lang}`).then((res) => setHistory(res.data || [])).catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, [user, lang]);

  const onFileChange = (f: File | null) => {
    setFile(f);
    setAnalysis(null);
    setError(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(f ? URL.createObjectURL(f) : null);
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a clear leaf photo first.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("File exceeds 5 MB limit. Choose a smaller photo.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("crop_slug", cropSlug);
      fd.append("experimental_all_classes", String(experimentalAll));
      fd.append("lang", lang);
      const res = await api.post<any>("/crop-health/analyze", fd);
      setAnalysis(res.data);
      loadHistory();
    } catch (err: any) {
      setError(err.message || "Photo upload failed.");
    } finally {
      setLoading(false);
    }
  };

  const sendFeedback = async (scanId: string, feedback: "helpful" | "incorrect") => {
    if (!user) return;
    await api.post(`/crop-health/scans/${scanId}/feedback`, { feedback });
    loadHistory();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_health")}
        subtitle="Upload a crop leaf photo for quality diagnostics, pretrained ONNX screening, and verified prevention guidance."
        source={modelMeta.loaded ? "MODEL_ESTIMATE" : "VERIFIED_STATIC"}
        modelVersion={modelMeta.version}
      />

      {/* Model Coverage Banner */}
      <div className="rounded-2xl bg-brand-50 border border-brand-200 p-4 flex items-start gap-3 text-xs sm:text-sm text-brand-900">
        <Cpu className="w-5 h-5 shrink-0 mt-0.5 text-brand-700" />
        <div>
          <strong>Model Active:</strong>{" "}
          {modelMeta.loaded ? (
            <>
              <code>{modelMeta.version}</code> ({modelMeta.classes} PlantVillage classes, CPU ONNX Runtime).{" "}
              Directly supports <strong>Maize (Corn)</strong> among our 8 Gujarat core crops. For Groundnut, Cotton, Wheat, Cumin, Castor, Bajra & Paddy, we honestly avoid forced false labels and show verified symptom guides + KVK referral.
            </>
          ) : (
            "Preview mode — automated ONNX weights are not mounted locally."
          )}
        </div>
      </div>

      {/* Upload & Preview Form */}
      <form onSubmit={submit} className="card p-5 sm:p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
          <div className="space-y-4">
            <SelectField
              label={t("crop")}
              value={cropSlug}
              onChange={(e) => setCropSlug(e.target.value)}
              options={crops.map((c) => ({
                value: c.slug,
                label: `${c.name}${c.slug === "maize" ? " (ONNX Supported)" : " (Guide Only)"}`,
              }))}
              helperText="Select Maize for direct PlantVillage ONNX screening."
            />

            <label className="flex items-start gap-2.5 text-xs text-slate-600 cursor-pointer rounded-xl bg-canvas p-3 border border-slate-200">
              <input
                type="checkbox"
                checked={experimentalAll}
                onChange={(e) => setExperimentalAll(e.target.checked)}
                className="mt-0.5 rounded border-slate-300 text-brand-700 focus:ring-brand-600"
              />
              <span>
                <strong>Experimental 38-Class Mode:</strong> Run raw PlantVillage classifier on any leaf (e.g., tomato, potato, pepper, grape, apple). <em>Not validated on Gujarat field crops.</em>
              </span>
            </label>

            <div>
              <label className="label-text">{t("upload_leaf")}</label>
              <label className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-brand-300 bg-brand-50/40 p-6 cursor-pointer hover:bg-brand-50 transition-colors">
                <Camera className="w-8 h-8 text-brand-700 mb-2" />
                <span className="text-sm font-semibold text-brand-800 text-center">
                  {file ? `${file.name} (${(file.size / 1024).toFixed(0)} KB)` : "Tap to choose JPEG, PNG, or WEBP (max 5 MB)"}
                </span>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="sr-only"
                  onChange={(e) => onFileChange(e.target.files?.[0] || null)}
                />
              </label>
            </div>

            {error && <div className="rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-700">{error}</div>}
            <button type="submit" disabled={loading || !file} className="btn-primary w-full sm:w-auto">
              {loading ? t("loading") : t("analyze_photo")}
            </button>
          </div>

          <div className="rounded-2xl bg-canvas border border-slate-200 min-h-[240px] flex items-center justify-center overflow-hidden p-3">
            {previewUrl ? (
              <img src={previewUrl} alt="Selected crop leaf" className="max-h-72 rounded-xl object-contain" />
            ) : (
              <p className="text-sm text-slate-500 text-center px-4">
                Photograph a single affected leaf in bright daylight against a plain background. EXIF/GPS metadata is stripped automatically.
              </p>
            )}
          </div>
        </div>
      </form>

      {/* Analysis Result Card */}
      {analysis && (
        <section className="card p-5 space-y-4 border-l-4 border-l-brand-700">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-bold text-slate-900">Screening Result — {analysis.crop_name}</h2>
            <span
              className={`rounded-full px-3 py-1 text-xs font-bold uppercase ${
                analysis.status === "possible_match"
                  ? "bg-indigo-100 text-indigo-900"
                  : analysis.status === "uncertain"
                  ? "bg-amber-100 text-amber-900"
                  : "bg-slate-100 text-slate-800"
              }`}
            >
              {analysis.status.replace(/_/g, " ")}
            </span>
          </div>

          <p className="text-sm text-slate-700">{analysis.advisory_message}</p>

          {/* Top-3 Predictions */}
          {analysis.top_k_predictions?.length > 0 && (
            <div className="space-y-2 rounded-xl bg-canvas p-4 border border-slate-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">
                Top Model Scores (Possible Visual Matches — NOT Certain Diagnosis)
              </div>
              {analysis.top_k_predictions.map((p: any, i: number) => (
                <div key={p.label} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span className={i === 0 ? "font-bold text-slate-900" : "text-slate-600"}>{p.label}</span>
                    <span className="font-bold text-brand-800">{p.confidence_pct}%</span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden">
                    <div className={`h-full rounded-full ${i === 0 ? "bg-brand-700" : "bg-slate-400"}`} style={{ width: `${Math.min(100, p.confidence_pct)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Image Quality Diagnostics */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            <div className="rounded-xl bg-canvas p-3">
              <div className="text-xs text-slate-500">Resolution</div>
              <div className="font-bold text-slate-900">{analysis.image_quality.width}×{analysis.image_quality.height}</div>
            </div>
            <div className="rounded-xl bg-canvas p-3">
              <div className="text-xs text-slate-500">Foliage Ratio</div>
              <div className="font-bold text-slate-900">{analysis.image_quality.foliage_ratio_pct}%</div>
            </div>
            <div className="rounded-xl bg-canvas p-3">
              <div className="text-xs text-slate-500">Brightness</div>
              <div className="font-bold text-slate-900">{analysis.image_quality.brightness_mean}</div>
            </div>
            <div className="rounded-xl bg-canvas p-3">
              <div className="text-xs text-slate-500">Sharpness</div>
              <div className="font-bold text-slate-900">{analysis.image_quality.sharpness_score}</div>
            </div>
          </div>

          {analysis.image_quality.warnings?.length > 0 && (
            <div className="rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-800 space-y-1">
              {analysis.image_quality.warnings.map((w: string, i: number) => (
                <div key={i} className="flex items-center gap-2"><AlertTriangle className="w-4 h-4 shrink-0" /><span>{w}</span></div>
              ))}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t text-xs font-semibold text-brand-800">
            <span className="inline-flex items-center gap-1.5"><Phone className="w-4 h-4" /> Expert Verification: {analysis.kvk_referral}</span>
            {analysis.saved_to_history && <span className="text-slate-500">Saved to your disease record history.</span>}
          </div>
        </section>
      )}

      {/* Pesticide Safety & Label Compliance Card */}
      {safetyList.length > 0 && (
        <section className="card p-5 bg-amber-50/60 border border-amber-200 space-y-2">
          <h2 className="text-base font-bold text-amber-900 flex items-center gap-2">
            <ShieldAlert className="w-5 h-5" /> {t("pesticide_safety")}
          </h2>
          <ul className="list-disc pl-5 text-xs sm:text-sm text-amber-900 space-y-1">
            {safetyList.map((item, i) => <li key={i}>{item}</li>)}
          </ul>
        </section>
      )}

      {/* Verified Disease Library */}
      <section>
        <h2 className="text-lg font-bold text-slate-900 mb-3">
          Verified Common Diseases & Prevention Guide
        </h2>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {library.map((d) => (
            <div key={d.slug} className="card p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-lg font-bold text-slate-900">{d.name}</h3>
                  <div className="text-xs text-slate-500 mt-0.5 capitalize">
                    {d.crop_name} · {d.pathogen_type} · Severity: {d.severity}
                  </div>
                </div>
                <span className="rounded-full bg-brand-50 border border-brand-200 px-2.5 py-0.5 text-xs font-semibold text-brand-800">
                  {d.model_supported ? "ONNX Class" : "Guide Only"}
                </span>
              </div>

              <div className="text-sm space-y-2">
                <div>
                  <div className="font-semibold text-slate-800">{t("symptoms")}:</div>
                  <ul className="list-disc pl-5 text-slate-600 space-y-0.5">
                    {d.symptoms.map((s: string, i: number) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-brand-800 flex items-center gap-1">
                    <CheckCircle2 className="w-4 h-4" /> {t("prevention")}:
                  </div>
                  <ul className="list-disc pl-5 text-slate-600 space-y-0.5">
                    {d.prevention.map((s: string, i: number) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-earth-700">{t("organic_remedies")}:</div>
                  <ul className="list-disc pl-5 text-slate-600 space-y-0.5">
                    {d.organic_remedies.map((s: string, i: number) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-2.5 text-xs text-amber-900">
                  {d.chemical_guidance.join(" ")}
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Previous Saved Disease Records */}
      <section className="card p-5 space-y-3">
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <History className="w-5 h-5 text-brand-700" /> {t("saved_scans")}
        </h2>
        {!user ? (
          <EmptyState
            title="Sign in to save & review scan history"
            description={`Your uploaded disease records and feedback are saved privately to your farmer account. ${t("demo_login_hint")}`}
          />
        ) : history.length === 0 ? (
          <EmptyState title="No saved scans yet" description="Upload a leaf photo above to create your first record." />
        ) : (
          <div className="divide-y border rounded-xl overflow-hidden">
            {history.map((h) => (
              <div key={h.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm">
                <div>
                  <div className="font-bold text-slate-900">
                    {h.crop_name} · <span className="uppercase text-xs text-brand-700">{h.status.replace(/_/g, " ")}</span>
                  </div>
                  <div className="text-xs text-slate-500">
                    {h.created_at.slice(0, 10)} · {h.top_k_predictions?.[0] ? `${h.top_k_predictions[0].label} (${h.top_k_predictions[0].confidence_pct}%)` : "No ML class emitted"}
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => sendFeedback(h.id, "helpful")}
                    className={`rounded-lg p-1.5 border ${h.user_feedback === "helpful" ? "bg-brand-100 border-brand-500 text-brand-800" : "border-slate-200 text-slate-500"}`}
                    title="Mark helpful"
                  >
                    <ThumbsUp className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => sendFeedback(h.id, "incorrect")}
                    className={`rounded-lg p-1.5 border ${h.user_feedback === "incorrect" ? "bg-red-100 border-red-400 text-red-700" : "border-slate-200 text-slate-500"}`}
                    title="Mark incorrect"
                  >
                    <ThumbsDown className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
