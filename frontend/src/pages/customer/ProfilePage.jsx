import { useEffect, useState } from "react";
import client from "../../api/client";
import { LineIcon } from "../../components/Header";
import ErrorState from "../../components/common/ErrorState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import { useAuth } from "../../context/AuthContext";
import "./ProfilePage.css";

const EMPTY_PROFILE = { full_name: "", phone: "", email: "" };

function validateProfile(values) {
  const errors = {};
  const fullName = values.full_name.trim();
  const phone = values.phone.trim().replace(/[\s.\-()]/g, "").replace(/^\+/, "");

  if (fullName.length < 2 || fullName.length > 100) {
    errors.full_name = "Họ tên phải có từ 2 đến 100 ký tự.";
  }
  if (!/^\d{9,15}$/.test(phone)) {
    errors.phone = "Số điện thoại cần có từ 9 đến 15 chữ số.";
  }
  return errors;
}

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [form, setForm] = useState(EMPTY_PROFILE);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState(null);
  const [saveError, setSaveError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    client
      .get("/customer/profile")
      .then((response) => {
        if (!response?.data) {
          throw new Error("Máy chủ không trả về thông tin hồ sơ.");
        }
        if (active) {
          setProfile(response.data);
          setForm({
            full_name: response.data.full_name || "",
            phone: response.data.phone || "",
            email: response.data.email || "",
          });
        }
      })
      .catch((error) => {
        if (active) {
          setLoadError({
            code: error?.code || "LOAD_PROFILE_ERROR",
            message: error?.message || "Không thể tải hồ sơ khách hàng.",
          });
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
    setFieldErrors((current) => ({ ...current, [name]: "" }));
    setSaveError("");
    setNotice("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const errors = validateProfile(form);
    setFieldErrors(errors);
    setSaveError("");
    setNotice("");
    if (Object.keys(errors).length > 0) return;

    setSaving(true);
    try {
      const response = await client.put("/customer/profile", {
        full_name: form.full_name.trim(),
        phone: form.phone.trim(),
      });
      if (!response?.data) {
        throw new Error("Máy chủ không trả về hồ sơ đã cập nhật.");
      }

      setProfile(response.data);
      setForm({
        full_name: response.data.full_name || "",
        phone: response.data.phone || "",
        email: response.data.email || "",
      });
      setUser({ ...user, full_name: response.data.full_name, phone: response.data.phone });
      setNotice(response.message || "Đã lưu thông tin hồ sơ.");
    } catch (error) {
      setSaveError(error?.message || "Không thể cập nhật hồ sơ. Vui lòng thử lại.");
    } finally {
      setSaving(false);
    }
  };

  const initials = (profile.full_name || user?.full_name || "K")
    .trim()
    .charAt(0)
    .toUpperCase();

  return (
    <div className="customer-profile-page">
      <header className="customer-profile-heading">
        <div className="customer-profile-avatar" aria-hidden="true">{initials}</div>
        <div>
          <span className="customer-profile-eyebrow">Tài khoản khách hàng</span>
          <h1>Hồ sơ của tôi</h1>
          <p>Xem và cập nhật thông tin liên hệ cơ bản.</p>
        </div>
      </header>

      {loading ? (
        <LoadingSpinner text="Đang tải hồ sơ..." />
      ) : loadError ? (
        <ErrorState
          title="Không thể tải hồ sơ"
          message={loadError.message}
          code={loadError.code}
          onRetry={() => window.location.reload()}
        />
      ) : (
        <section className="customer-profile-card" aria-labelledby="profile-form-title">
          <div className="customer-profile-card-heading">
            <div>
              <h2 id="profile-form-title">Thông tin cá nhân</h2>
              <p>Email đăng nhập không thể chỉnh sửa tại đây.</p>
            </div>
            {profile.code && <span className="customer-profile-code">{profile.code}</span>}
          </div>

          {saveError && <div className="customer-profile-alert error" role="alert">{saveError}</div>}
          {notice && <div className="customer-profile-alert success" role="status">{notice}</div>}

          <form onSubmit={handleSubmit} noValidate>
            <div className="customer-profile-fields">
              <div className="customer-profile-field">
                <label htmlFor="profile-full-name">Họ và tên</label>
                <input
                  id="profile-full-name"
                  name="full_name"
                  value={form.full_name}
                  onChange={handleChange}
                  maxLength={100}
                  autoComplete="name"
                  aria-invalid={Boolean(fieldErrors.full_name)}
                  aria-describedby={fieldErrors.full_name ? "profile-full-name-error" : undefined}
                />
                {fieldErrors.full_name && (
                  <span id="profile-full-name-error" className="customer-profile-field-error">
                    {fieldErrors.full_name}
                  </span>
                )}
              </div>

              <div className="customer-profile-field">
                <label htmlFor="profile-phone">Số điện thoại</label>
                <input
                  id="profile-phone"
                  name="phone"
                  type="tel"
                  value={form.phone}
                  onChange={handleChange}
                  autoComplete="tel"
                  aria-invalid={Boolean(fieldErrors.phone)}
                  aria-describedby={fieldErrors.phone ? "profile-phone-error" : undefined}
                />
                {fieldErrors.phone && (
                  <span id="profile-phone-error" className="customer-profile-field-error">
                    {fieldErrors.phone}
                  </span>
                )}
              </div>

              <div className="customer-profile-field">
                <label htmlFor="profile-email">Email đăng nhập</label>
                <input id="profile-email" value={form.email} readOnly />
              </div>
            </div>

            <div className="customer-profile-actions">
              <button type="submit" className="btn btn-primary" disabled={saving}>
                <LineIcon name="user" size={16} />
                {saving ? "Đang lưu..." : "Lưu thay đổi"}
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={saving}
                onClick={() => {
                  setForm({
                    full_name: profile.full_name || "",
                    phone: profile.phone || "",
                    email: profile.email || "",
                  });
                  setFieldErrors({});
                  setSaveError("");
                  setNotice("");
                }}
              >
                Hoàn tác
              </button>
            </div>
          </form>
        </section>
      )}
    </div>
  );
}
