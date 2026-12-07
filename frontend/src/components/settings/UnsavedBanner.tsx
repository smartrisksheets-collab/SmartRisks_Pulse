// src/components/settings/UnsavedBanner.tsx

interface Props {
  onSave: () => void;
  saving: boolean;
  error?: string;
}

export default function UnsavedBanner({ onSave, saving, error }: Props) {
  return (
    <div className="unsaved-banner">
      <div>
        <span className="unsaved-banner-text">You have unsaved changes</span>
        {error && <span className="unsaved-banner-error" role="alert">{error}</span>}
      </div>
      <button className="btn btn-primary btn-compact" type="button" onClick={onSave} disabled={saving}>
        {saving ? "Saving…" : "Save now"}
      </button>
    </div>
  );
}