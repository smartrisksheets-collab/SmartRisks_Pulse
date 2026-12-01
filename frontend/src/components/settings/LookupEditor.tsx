// src/components/settings/LookupEditor.tsx

import { Fragment, useState } from "react";
import { useLookups } from "../../hooks/useLookups";
import type { LookupPatchResult } from "../../hooks/useLookups";
import { checkUsage } from "../../services/lookups";
import type { LookupPatch, LookupListKey } from "../../services/lookups";
import UnsavedBanner from "./UnsavedBanner";
import { useAuthStore } from "../../store/authStore";
import { useToast } from "../../hooks/useToast";
import { validateEmail } from "../../utils/validation";

// Module-level constants — not inside component body
const HARD_BLOCK = new Set(['risk_owner']);
const SOFT_WARN  = new Set(['category', 'treatment', 'incident_category', 'incident_severity']);

const LOOKUP_KEYS: LookupListKey[] = [
  "category",
  "treatment",
  "risk_owner",
  "business_unit",
  "incident_category",
  "incident_severity",
];

const LOOKUP_LABELS: Record<string, string> = {
  category:          "Category",
  treatment:         "Treatment",
  risk_owner:        "Dept/Risk Owner",
  business_unit:     "Business Unit",
  incident_category: "Incident Category",
  incident_severity: "Incident Severity",
};

type LocalLookups = Record<string, string[]>;
type CategoryMap = Record<string, string[]>;
type EmailMap = Record<string, string>;

function usageText(risks: number, incidents: number): string {
  const parts: string[] = [];
  if (risks > 0) parts.push(`${risks} risk${risks !== 1 ? "s" : ""}`);
  if (incidents > 0) parts.push(`${incidents} incident${incidents !== 1 ? "s" : ""}`);
  return parts.join(" and ");
}

function copyMap(map: CategoryMap): CategoryMap {
  return Object.fromEntries(Object.entries(map).map(([k, v]) => [k, [...v]]));
}

function mapsEqual(a: CategoryMap, b: CategoryMap): boolean {
  const ka = Object.keys(a).sort();
  const kb = Object.keys(b).sort();
  if (ka.length !== kb.length || ka.some((k, i) => k !== kb[i])) return false;
  return ka.every((k) => {
    const va = [...a[k]].sort();
    const vb = [...(b[k] ?? [])].sort();
    return va.length === vb.length && va.every((v, i) => v === vb[i]);
  });
}

function pruneMap(map: CategoryMap, incidentCats: string[], riskCats: string[]): CategoryMap {
  const out: CategoryMap = {};
  Object.entries(map).forEach(([k, v]) => {
    if (incidentCats.includes(k)) out[k] = v.filter((c) => riskCats.includes(c));
  });
  return out;
}

function emailsEqual(a: EmailMap, b: EmailMap, owners: string[]): boolean {
  return owners.every((o) => (a[o] ?? "").trim() === (b[o] ?? "").trim());
}

function pruneEmails(emails: EmailMap, owners: string[]): EmailMap {
  const out: EmailMap = {};
  owners.forEach((o) => { out[o] = (emails[o] ?? "").trim(); });
  return out;
}

function ownerEmailId(index: number): string {
  return `owner-email-${index}`;
}

/** Owners whose typed email is not a valid address. Blank is allowed (no email). */
function invalidOwnerEmails(emails: EmailMap, owners: string[]): EmailMap {
  const bad: EmailMap = {};
  owners.forEach((o) => {
    const v = (emails[o] ?? "").trim();
    if (v && validateEmail(v)) bad[o] = "Enter a valid email, for example name@company.com.";
  });
  return bad;
}

function OwnerEmailsCard({ owners, emails, errors, onChange }: {
  owners: string[];
  emails: EmailMap;
  errors: EmailMap;
  onChange: (owner: string, value: string) => void;
}) {
  const withEmail = owners.filter((o) => (emails[o] ?? "").trim()).length;
  return (
    <div className="tax-card">
      <div className="tax-card-hd">
        <span className="tax-card-hd-title">Owner Emails</span>
        <span className="tiny muted">{withEmail} of {owners.length} set</span>
      </div>
      <div className="tax-card-bd">
        <p className="muted small cat-map-intro">
          Pulse emails an owner when one of their risks or incidents needs action. Owners without an email
          are flagged to the risk team instead.
        </p>
        {owners.length === 0 && <p className="tiny muted">Add owners above first.</p>}
        {owners.map((o, i) => (
          <div key={o} className="cat-map-row">
            <div className="cat-map-name">{o}</div>
            <div>
              <div className="tax-add-row">
                <input
                  id={ownerEmailId(i)}
                  type="email"
                  placeholder="name@company.com"
                  aria-label={`Email for ${o}`}
                  aria-invalid={errors[o] ? true : undefined}
                  className={errors[o] ? "invalid" : undefined}
                  value={emails[o] ?? ""}
                  onChange={(e) => onChange(o, e.target.value)}
                />
              </div>
              {errors[o] && <p className="tax-field-error">{errors[o]}</p>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function CategoryMapCard({ incidentCategories, riskCategories, map, onChange }: {
  incidentCategories: string[];
  riskCategories: string[];
  map: CategoryMap;
  onChange: (next: CategoryMap) => void;
}) {
  const explicitCount = incidentCategories.filter((c) => Object.prototype.hasOwnProperty.call(map, c)).length;

  function toggle(inc: string, rc: string, selected: string[]) {
    const next = selected.includes(rc) ? selected.filter((c) => c !== rc) : [...selected, rc];
    onChange({ ...map, [inc]: next });
  }

  function reset(inc: string) {
    const next = { ...map };
    delete next[inc];
    onChange(next);
  }

  return (
    <div className="tax-card">
      <div className="tax-card-hd">
        <span className="tax-card-hd-title">Incident to Risk Category Mapping</span>
        <span className="tiny muted">{explicitCount} set manually</span>
      </div>
      <div className="tax-card-bd">
        <p className="muted small cat-map-intro">
          Choose which risk categories cover each incident category. The dashboard uses this to tell a real
          register gap apart from a naming difference. Rows left on automatic match a risk category with the same name.
        </p>
        {incidentCategories.map((inc) => {
          const explicit = Object.prototype.hasOwnProperty.call(map, inc);
          const auto = riskCategories.filter((c) => c.trim().toLowerCase() === inc.trim().toLowerCase()).slice(0, 1);
          const selected = explicit ? map[inc] : auto;
          return (
            <div key={inc} className="cat-map-row">
              <div className="cat-map-name">{inc}</div>
              <div className="cat-map-chips">
                {riskCategories.map((rc) => {
                  const on = selected.includes(rc);
                  return (
                    <button
                      key={rc}
                      type="button"
                      className={`cat-map-chip${on ? " on" : ""}`}
                      aria-pressed={on}
                      onClick={() => toggle(inc, rc, selected)}
                    >
                      {rc}
                    </button>
                  );
                })}
              </div>
              <div className="cat-map-state">
                {explicit
                  ? selected.length === 0 && <span className="cat-map-gap">Not covered by any risk category</span>
                  : <span className="tiny muted">{auto.length ? "Automatic, same-name match" : "Automatic, no same-name match"}</span>}
                {explicit && (
                  <button type="button" className="cat-map-reset" onClick={() => reset(inc)}>
                    Reset to automatic
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// Inner component — receives lookups as prop, initializes state once via lazy initializer.
// No useEffect needed. Mounted only after outer gate confirms lookups is non-null.
function LookupEditorContent({ lookups, patch, visibleKeys }: {
  lookups: import("../../services/lookups").Lookups;
  patch: (updates: LookupPatch) => Promise<LookupPatchResult>;
  visibleKeys: Array<keyof LookupPatch>;
}) {
  const [local, setLocal] = useState<LocalLookups>(() => {
    const seed: LocalLookups = {};
    LOOKUP_KEYS.forEach((k) => { seed[k] = [...(lookups[k] ?? [])]; });
    return seed;
  });
  const [localMap, setLocalMap]     = useState<CategoryMap>(() => copyMap(lookups.incident_category_map ?? {}));
  const [localEmails, setLocalEmails] = useState<EmailMap>(() => ({ ...(lookups.risk_owner_emails ?? {}) }));
  const [addInputs, setAddInputs]   = useState<Record<string, string>>({});
  const [saving, setSaving]         = useState(false);
  const [msg, setMsg]               = useState("");
  const [msgOk, setMsgOk]           = useState(false);
  const [emailErrors, setEmailErrors] = useState<EmailMap>({});
  const toast = useToast();

  const showMap = visibleKeys.includes("incident_category");
  const showEmails = visibleKeys.includes("risk_owner");
  const owners = local.risk_owner ?? [];

  const listsDirty = LOOKUP_KEYS.some((k) => {
    const a = local[k] ?? [];
    const b = lookups[k] ?? [];
    return a.length !== b.length || a.some((v, i) => v !== b[i]);
  });
  const isDirty = listsDirty
    || (showMap && !mapsEqual(localMap, lookups.incident_category_map ?? {}))
    || (showEmails && !emailsEqual(localEmails, lookups.risk_owner_emails ?? {}, owners));
  const [checking, setChecking]     = useState<string | null>(null);
  const [blockModal, setBlockModal] = useState<{ value: string; risks: number; incidents: number } | null>(null);
  const [warnModal, setWarnModal]   = useState<{ key: string; index: number; value: string; count: number } | null>(null);

  function removeChip(key: string, index: number) {
    setLocal((prev) => ({ ...prev, [key]: prev[key].filter((_, i) => i !== index) }));
  }

  async function handleChipDelete(key: string, index: number) {
    const val = local[key][index];
    if (!HARD_BLOCK.has(key) && !SOFT_WARN.has(key)) {
      removeChip(key, index);
      return;
    }
    setChecking(`${key}-${index}`);
    try {
      const result = await checkUsage(key, val);
      if (result.count === 0) {
        removeChip(key, index);
      } else if (HARD_BLOCK.has(key)) {
        setBlockModal({ value: val, risks: result.risks, incidents: result.incidents });
      } else {
        setWarnModal({ key, index, value: val, count: result.count });
      }
    } catch {
      removeChip(key, index);
    } finally {
      setChecking(null);
    }
  }

  function setAddInput(key: string, value: string) {
    setAddInputs((prev) => ({ ...prev, [key]: value }));
  }

  function addChip(key: string) {
    const val = (addInputs[key] ?? "").trim();
    if (!val) return;
    if (local[key]?.some(v => v.toLowerCase() === val.toLowerCase())) {
      setAddInputs((prev) => ({ ...prev, [key]: "" }));
      return;
    }
    setLocal((prev) => ({ ...prev, [key]: [...(prev[key] ?? []), val] }));
    setAddInputs((prev) => ({ ...prev, [key]: "" }));
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>, key: string) {
    if (e.key === "Enter") {
      e.preventDefault();
      addChip(key);
    }
  }

  function setOwnerEmail(owner: string, value: string) {
    setLocalEmails((prev) => ({ ...prev, [owner]: value }));
    setEmailErrors((prev) => {
      if (!prev[owner]) return prev;
      const next = { ...prev };
      delete next[owner];
      return next;
    });
  }

  function showError(text: string) {
    setMsg(text);
    setMsgOk(false);
    toast(text, "error");
  }

  async function handleSave() {
    // Check owner emails here first, so the problem shows next to the field, in the
    // banner and as a toast, wherever the user clicked Save from.
    if (showEmails) {
      const bad = invalidOwnerEmails(localEmails, owners);
      setEmailErrors(bad);
      const names = Object.keys(bad);
      if (names.length > 0) {
        showError(`Not saved. Fix the email for: ${names.join("; ")}.`);
        const field = document.getElementById(ownerEmailId(owners.indexOf(names[0])));
        field?.scrollIntoView({ behavior: "smooth", block: "center" });
        field?.focus({ preventScroll: true });
        return;
      }
    }
    setSaving(true);
    setMsg("");
    const payload: LookupPatch = {};
    LOOKUP_KEYS.forEach((k) => {
      payload[k] = local[k] ?? [];
    });
    if (showMap) {
      payload.incident_category_map = pruneMap(localMap, local.incident_category ?? [], local.category ?? []);
    }
    if (showEmails) {
      payload.risk_owner_emails = pruneEmails(localEmails, owners);
    }
    const { data: result, error: saveError } = await patch(payload);
    setSaving(false);
    if (result) {
      setLocal((prev) => {
        const next = { ...prev };
        LOOKUP_KEYS.forEach((k) => { next[k] = [...(result[k] ?? [])]; });
        return next;
      });
      setLocalMap(copyMap(result.incident_category_map ?? {}));
      setLocalEmails({ ...(result.risk_owner_emails ?? {}) });
      setEmailErrors({});
      setMsg("Configuration saved.");
      setMsgOk(true);
      toast("Configuration saved.", "success");
    } else {
      showError(`Not saved. ${saveError ?? "Please try again."}`);
    }
  }

  return (
    <div className="settings-section">
      {isDirty && <UnsavedBanner onSave={handleSave} saving={saving} error={msgOk ? undefined : msg || undefined} />}

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div>
          <div className="settings-title">Risk Configuration</div>
          <p className="muted small">
            Manage dropdown values used across Risk Register, Incidents, and forms.
          </p>
        </div>
      </div>

      <div style={{ marginTop: 16, display: "grid", gap: 14 }}>
        {visibleKeys.map((key) => (
          <Fragment key={key}>
          {key === "incident_category" && (
            <div className="tax-section-divider"><span>Incident Configuration</span></div>
          )}
          <div className="tax-card">
            <div className="tax-card-hd">
              <span className="tax-card-hd-title">{LOOKUP_LABELS[key]}</span>
              <span className="tiny muted">{(local[key] ?? []).length} values</span>
            </div>
            <div className="tax-card-bd">
              <div className="tax-chips">
                {(local[key] ?? []).map((val, i) => (
                  <span key={`${key}-${i}`} className="tax-chip">
                    {val}
                    <button
                      className="tax-chip-del"
                      type="button"
                      onClick={() => handleChipDelete(key, i)}
                      disabled={checking === `${key}-${i}`}
                      aria-label={`Remove ${val}`}
                    >
                      {checking === `${key}-${i}` ? "…" : "×"}
                    </button>
                  </span>
                ))}
              </div>
              <div className="tax-add-row">
                <input
                  type="text"
                  placeholder={`Add to ${LOOKUP_LABELS[key]}…`}
                  value={addInputs[key] ?? ""}
                  onChange={(e) => setAddInput(key, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(e, key)}
                />
                <button
                  className="btn btn-primary"
                  type="button"
                  onClick={() => addChip(key)}
                  style={{ padding: "8px 14px" }}
                >
                  Add
                </button>
              </div>
            </div>
          </div>
          {key === "risk_owner" && (
            <OwnerEmailsCard owners={owners} emails={localEmails} errors={emailErrors} onChange={setOwnerEmail} />
          )}
          </Fragment>
        ))}
        {showMap && (
          <CategoryMapCard
            incidentCategories={local.incident_category ?? []}
            riskCategories={local.category ?? []}
            map={localMap}
            onChange={setLocalMap}
          />
        )}
      </div>

      {msg && (
        <p className={`tax-save-msg ${msgOk ? "ok" : "error"}`} role={msgOk ? "status" : "alert"}>
          {msg}
        </p>
      )}

      {/* Hard block modal — risk_owner tied to risks or incidents */}
      {blockModal && (
        <div className="srs-confirm-backdrop" onClick={() => setBlockModal(null)}>
          <div className="srs-confirm" onClick={(e) => e.stopPropagation()}>
            <div className="srs-confirm-hd">Cannot delete "{blockModal.value}"</div>
            <div className="srs-confirm-bd">
              This owner is assigned to <strong>{usageText(blockModal.risks, blockModal.incidents)}</strong>.
              Reassign or remove those first, then delete this owner.
            </div>
            <div className="srs-confirm-ft">
              <button className="btn btn-primary btn-compact" type="button" onClick={() => setBlockModal(null)}>
                Got it
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Soft warn modal — category, treatment, incident fields */}
      {warnModal && (
        <div className="srs-confirm-backdrop" onClick={() => setWarnModal(null)}>
          <div className="srs-confirm" onClick={(e) => e.stopPropagation()}>
            <div className="srs-confirm-hd">This value is in use</div>
            <div className="srs-confirm-bd">
              "{warnModal.value}" is currently assigned to <strong>{warnModal.count} record{warnModal.count !== 1 ? "s" : ""}</strong>.
              Deleting it will set those records to unclassified. This cannot be undone without manual reassignment.
            </div>
            <div className="srs-confirm-ft">
              <button className="btn btn-secondary btn-compact" type="button" onClick={() => setWarnModal(null)}>
                Cancel
              </button>
              <button className="btn btn-danger btn-compact" type="button" onClick={() => {
                removeChip(warnModal.key, warnModal.index);
                setWarnModal(null);
              }}>
                Delete Anyway
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="settings-actions" style={{ marginTop: 16 }}>
        <button className="btn btn-primary" type="button" onClick={handleSave} disabled={saving}>
          {saving ? "Saving…" : "Save Configuration"}
        </button>
      </div>
    </div>
  );
}

// Outer gate — ensures LookupEditorContent only mounts when lookups is non-null.
export default function LookupEditor() {
  const { lookups, loading, error, patchWithError } = useLookups();
  const modules     = useAuthStore(s => s.claims?.modules ?? []);
  const hasIncident = modules.includes('incident');

  const INCIDENT_KEYS = new Set<LookupListKey>(['incident_category', 'incident_severity']);
  const visibleKeys   = LOOKUP_KEYS.filter(k => hasIncident || !INCIDENT_KEYS.has(k));

  if (loading) return <p className="muted small">Loading configuration…</p>;
  if (error) return <p style={{ color: "#ef4444", fontSize: 13 }}>{error}</p>;
  if (!lookups) return null;
  return (
    <LookupEditorContent
      key={lookups.updated_at ?? 'init'}
      lookups={lookups}
      patch={patchWithError}
      visibleKeys={visibleKeys}
    />
  );
}