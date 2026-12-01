// Phụ trách: Lương Trọng Đạt - Customer Module
// Route: /profile (Hồ sơ khách hàng, đặc quyền thành viên & quản lý tài khoản - đồng bộ API /customer/profile & Design System Barber Pole)
import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import client from "../../api/client";
import { changePassword } from "../../api/authApi";
import { useAuth } from "../../context/AuthContext";
import { formatDateVn, formatVnd } from "../admin/adminApi";
import { LineIcon } from "../../components/Header";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import ErrorState from "../../components/common/ErrorState";

const STORAGE_KEY = "barberhub_customer_profiles_v1";

const INITIAL_PROFILES = [
  {
    id: 4,
    code: "USR-004",
    username: "giahuy",
    full_name: "Hoàng Gia Huy",
    email: "giahuy@gmail.com",
    phone: "0987654321",
    avatar: "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=240&auto=format&fit=crop&q=80",
    birthday: "1995-08-15",
    address: "24 Hàng Bạc, Hoàn Kiếm, Hà Nội",
    role: "customer",
    tier: "VIP",
    status: "active",
    created_at: "2026-10-02",
    stats: {
      cut_count: 1,
      total_bookings: 4,
      total_spent: 250000,
      fav_barber: "Nguyễn Hoàng Nam",
      reviews_sent: 1,
    },
  },
  {
    id: 5,
    code: "USR-005",
    username: "quangvinh",
    full_name: "Đặng Quang Vinh",
    email: "quangvinh@gmail.com",
    phone: "0978123456",
    avatar: "https://images.unsplash.com/photo-1570295999919-56ceb5ecca61?w=240&auto=format&fit=crop&q=80",
    birthday: "1996-03-22",
    address: "18 Tràng Tiền, Hoàn Kiếm, Hà Nội",
    role: "customer",
    tier: "Thân Thiết",
    status: "active",
    created_at: "2026-10-08",
    stats: {
      cut_count: 1,
      total_bookings: 1,
      total_spent: 450000,
      fav_barber: "Lê Minh Tuấn",
      reviews_sent: 1,
    },
  },
];

const DEMO_ACCOUNT_OPTIONS = [
  { id: 4, label: "Hoàng Gia Huy (USR-004 • VIP)" },
  { id: 5, label: "Đặng Quang Vinh (USR-005 • Thân Thiết)" },
];

const TIER_BENEFITS = [
  {
    icon: "star",
    title: "Giảm 10% Trọn Đời",
    desc: "Tự động áp dụng chiết khấu cho mọi hóa đơn dịch vụ cắt, uốn và spa.",
    tiers: ["VIP"],
    unlockHint: "Dành cho hạng VIP",
  },
  {
    icon: "clock",
    title: "Ưu Tiên Giữ Ghế Đúng Giờ",
    desc: "Được phục vụ đúng khung giờ đã đặt, hạn chế tối đa thời gian chờ đợi.",
    tiers: ["VIP", "Thân Thiết"],
    unlockHint: "Mở khóa từ hạng Thân Thiết",
  },
  {
    icon: "scissors",
    title: "Menu Đồ Uống & Khăn Lạnh Miễn Phí",
    desc: "Thưởng thức trà sen, cà phê rang xay và khăn lạnh thảo mộc khi ghé salon.",
    tiers: ["VIP", "Thân Thiết", "Mới"],
    unlockHint: "Áp dụng mọi thành viên",
  },
  {
    icon: "receipt",
    title: "Voucher Sinh Nhật 200.000 đ",
    desc: "Tặng phiếu trải nghiệm dịch vụ uốn hoặc nhuộm trong tháng sinh nhật.",
    tiers: ["VIP", "Thân Thiết"],
    unlockHint: "Mở khóa từ hạng Thân Thiết",
  },
];

function readLocalProfiles() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(INITIAL_PROFILES));
      return structuredClone(INITIAL_PROFILES);
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : structuredClone(INITIAL_PROFILES);
  } catch {
    return structuredClone(INITIAL_PROFILES);
  }
}

function writeLocalProfiles(profiles) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(profiles));
  } catch {
    // Ignore storage quota errors
  }
}

function upsertLocalProfile(profile) {
  const list = readLocalProfiles();
  const idx = list.findIndex((c) => c.id === profile.id);
  if (idx >= 0) {
    list[idx] = { ...list[idx], ...profile };
  } else {
    list.push(profile);
  }
  writeLocalProfiles(list);
}

function isNetworkOrUnavailable(err) {
  return !err || err.code === "NETWORK_ERROR" || err.code === "UNKNOWN_ERROR";
}

function extractApiError(err, fallback = "Đã xảy ra lỗi, vui lòng thử lại.") {
  if (!err) return fallback;
  if (typeof err === "string") return err;
  if (err.detail?.error?.message) return err.detail.error.message;
  if (err.detail?.message) return err.detail.message;
  if (err.message) return err.message;
  return fallback;
}

function getTierBadgeClass(tier) {
  const norm = (tier || "").toLowerCase();
  if (norm.includes("vip")) return "badge-gold";
  if (norm.includes("thân")) return "badge-info";
  return "badge-neutral";
}

function validateProfileForm(data) {
  const errors = {};
  const fullName = (data.full_name || "").trim();
  if (!fullName) {
    errors.full_name = "Vui lòng nhập họ và tên.";
  } else if (fullName.length < 2 || fullName.length > 100) {
    errors.full_name = "Họ và tên phải từ 2 đến 100 ký tự.";
  }

  const rawPhone = (data.phone || "").trim();
  const digits = rawPhone.replace(/[\s.\-()]/g, "").replace(/^\+/, "");
  if (!rawPhone) {
    errors.phone = "Vui lòng nhập số điện thoại.";
  } else if (!/^\d{9,15}$/.test(digits)) {
    errors.phone = "Số điện thoại không hợp lệ (cần từ 9 đến 15 chữ số).";
  }

  const birthday = (data.birthday || "").trim();
  if (birthday) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(birthday)) {
      errors.birthday = "Ngày sinh phải đúng định dạng YYYY-MM-DD.";
    } else {
      const parsed = new Date(`${birthday}T00:00:00`);
      const today = new Date();
      today.setHours(23, 59, 59, 999);
      if (Number.isNaN(parsed.getTime()) || parsed > today) {
        errors.birthday = "Ngày sinh không hợp lệ hoặc lớn hơn ngày hiện tại.";
      }
    }
  }

  const address = (data.address || "").trim();
  if (address.length > 255) {
    errors.address = "Địa chỉ tối đa 255 ký tự.";
  }

  const avatar = (data.avatar || "").trim();
  if (avatar) {
    if (avatar.length > 500) {
      errors.avatar = "URL ảnh đại diện tối đa 500 ký tự.";
    } else if (!/^(https?:\/\/|\/)/i.test(avatar)) {
      errors.avatar = "URL ảnh đại diện phải bắt đầu bằng http://, https:// hoặc /.";
    }
  }

  return errors;
}

function validatePasswordForm(data) {
  const errors = {};
  if (!data.oldPass) {
    errors.oldPass = "Vui lòng nhập mật khẩu hiện tại.";
  }
  if (!data.newPass) {
    errors.newPass = "Vui lòng nhập mật khẩu mới.";
  } else if (data.newPass.length < 6) {
    errors.newPass = "Mật khẩu mới phải có ít nhất 6 ký tự.";
  } else if (data.oldPass && data.newPass === data.oldPass) {
    errors.newPass = "Mật khẩu mới không được trùng mật khẩu hiện tại.";
  }

  if (!data.confirmPass) {
    errors.confirmPass = "Vui lòng xác nhận mật khẩu mới.";
  } else if (data.newPass !== data.confirmPass) {
    errors.confirmPass = "Xác nhận mật khẩu mới không trùng khớp.";
  }
  return errors;
}

function toFormState(profile) {
  return {
    full_name: profile?.full_name || "",
    phone: profile?.phone || "",
    email: profile?.email || "",
    birthday: profile?.birthday || "",
    address: profile?.address || "",
    avatar: profile?.avatar || "",
  };
}

export default function ProfilePage() {
  const auth = useAuth();
  const user = auth?.user || null;
  const setUser = auth?.setUser;

  const token = typeof window !== "undefined" ? localStorage.getItem("access_token") || "" : "";
  const isNonCustomerRole = Boolean(user?.role && user.role !== "customer");
  const isMockToken = token === "demo-token";
  const hasRealJwt = Boolean(
    token &&
      !isMockToken &&
      !["demo-customer-token", "customer-token", "demo-admin-token", "admin-token", "demo-barber-token", "barber-token"].includes(token)
  );
  const canCallCustomerApi = !isNonCustomerRole && !isMockToken;

  const [selectedCustomerId, setSelectedCustomerId] = useState(4);
  const [currentClient, setCurrentClient] = useState(() => INITIAL_PROFILES[0]);
  const [formData, setFormData] = useState(() => toFormState(INITIAL_PROFILES[0]));
  const [formErrors, setFormErrors] = useState({});
  const [avatarFailed, setAvatarFailed] = useState(false);

  const [passData, setPassData] = useState({ oldPass: "", newPass: "", confirmPass: "" });
  const [passErrors, setPassErrors] = useState({});
  const [showPasswords, setShowPasswords] = useState(false);

  const [loading, setLoading] = useState(true);
  const [savingInfo, setSavingInfo] = useState(false);
  const [loadError, setLoadError] = useState(null);
  const [saveError, setSaveError] = useState("");
  const [dataMode, setDataMode] = useState("api"); // "api" | "local"
  const [toastMessage, setToastMessage] = useState(null);

  const toastTimerRef = useRef(null);

  const showToast = useCallback((msg) => {
    setToastMessage(msg);
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setToastMessage(null), 3500);
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const loadProfile = useCallback(
    async (customerId) => {
      setLoading(true);
      setLoadError(null);
      setSaveError("");
      setFormErrors({});
      setAvatarFailed(false);

      const applyLocalFallback = () => {
        const localList = readLocalProfiles();
        const found = localList.find((c) => c.id === customerId) || localList[0];
        setCurrentClient(found);
        setFormData(toFormState(found));
        setDataMode("local");
      };

      if (!canCallCustomerApi) {
        applyLocalFallback();
        setLoading(false);
        return;
      }

      try {
        const headers = { "X-Role": "customer" };
        if (!hasRealJwt) {
          headers["X-Customer-Id"] = String(customerId);
        }
        const res = await client.get("/customer/profile", { headers });
        const profile = res?.data;
        if (!profile) {
          throw new Error("Không nhận được dữ liệu hồ sơ từ máy chủ.");
        }
        setCurrentClient(profile);
        setFormData(toFormState(profile));
        setDataMode("api");
        upsertLocalProfile(profile);
      } catch (err) {
        if (isNetworkOrUnavailable(err)) {
          applyLocalFallback();
        } else {
          setLoadError({
            code: err?.code || "LOAD_PROFILE_ERROR",
            message: extractApiError(err, "Không thể tải hồ sơ khách hàng."),
          });
        }
      } finally {
        setLoading(false);
      }
    },
    [canCallCustomerApi, hasRealJwt]
  );

  useEffect(() => {
    loadProfile(selectedCustomerId);
  }, [loadProfile, selectedCustomerId]);

  const handleAccountSwitch = (e) => {
    const nextId = Number(e.target.value);
    setSelectedCustomerId(nextId);
    const option = DEMO_ACCOUNT_OPTIONS.find((item) => item.id === nextId);
    if (option) {
      showToast(`Đang chuyển sang hồ sơ: ${option.label}`);
    }
  };

  const handleFieldChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
    if (field === "avatar") setAvatarFailed(false);
    setSaveError("");
    if (formErrors[field]) {
      setFormErrors((prev) => ({ ...prev, [field]: "" }));
    }
  };

  const handleSaveInfo = async (e) => {
    e.preventDefault();
    setSaveError("");

    const errors = validateProfileForm(formData);
    setFormErrors(errors);
    if (Object.keys(errors).length > 0) {
      return;
    }

    const payload = {
      full_name: formData.full_name.trim(),
      phone: formData.phone.trim(),
      avatar: formData.avatar.trim(),
      birthday: formData.birthday.trim(),
      address: formData.address.trim(),
    };

    const applyLocalSave = () => {
      const list = readLocalProfiles();
      const duplicate = list.find(
        (c) => c.id !== currentClient.id && (c.phone || "").trim() === payload.phone
      );
      if (duplicate) {
        const msg = "Số điện thoại này đã được tài khoản khác sử dụng.";
        setFormErrors((prev) => ({ ...prev, phone: msg }));
        setSaveError(msg);
        return false;
      }
      const updated = { ...currentClient, ...payload };
      upsertLocalProfile(updated);
      setCurrentClient(updated);
      setFormData(toFormState(updated));
      setDataMode("local");
      return updated;
    };

    setSavingInfo(true);
    try {
      let updatedProfile = null;

      if (canCallCustomerApi) {
        const headers = { "X-Role": "customer" };
        if (!hasRealJwt) {
          headers["X-Customer-Id"] = String(selectedCustomerId);
        }
        const res = await client.put("/customer/profile", payload, { headers });
        updatedProfile = res?.data;
        if (updatedProfile) {
          setCurrentClient(updatedProfile);
          setFormData(toFormState(updatedProfile));
          setDataMode("api");
          upsertLocalProfile(updatedProfile);
          showToast(res?.message || "Cập nhật thông tin tài khoản thành công!");
        }
      } else {
        updatedProfile = applyLocalSave();
        if (updatedProfile) {
          showToast("Đã lưu thay đổi hồ sơ (dữ liệu cục bộ).");
        }
      }

      if (updatedProfile && user?.role === "customer" && setUser) {
        setUser({
          ...user,
          full_name: updatedProfile.full_name,
          phone: updatedProfile.phone,
        });
      }
    } catch (err) {
      if (isNetworkOrUnavailable(err)) {
        const updatedProfile = applyLocalSave();
        if (updatedProfile) {
          if (user?.role === "customer" && setUser) {
            setUser({
              ...user,
              full_name: updatedProfile.full_name,
              phone: updatedProfile.phone,
            });
          }
          showToast("Máy chủ chưa phản hồi — đã lưu hồ sơ vào bộ nhớ cục bộ.");
        }
      } else {
        const msg = extractApiError(err, "Không thể cập nhật thông tin tài khoản.");
        if (err?.code === "PHONE_ALREADY_EXISTS") {
          setFormErrors((prev) => ({ ...prev, phone: msg }));
        }
        setSaveError(msg);
      }
    } finally {
      setSavingInfo(false);
    }
  };

  const handlePassChange = (field, value) => {
    setPassData((prev) => ({ ...prev, [field]: value }));
    if (passErrors[field]) {
      setPassErrors((prev) => ({ ...prev, [field]: "" }));
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    const errors = validatePasswordForm(passData);
    setPassErrors(errors);
    if (Object.keys(errors).length > 0) {
      return;
    }

    if (!hasRealJwt) {
      showToast("Tài khoản demo không hỗ trợ lưu mật khẩu mới. Hãy đăng nhập bằng tài khoản thật.");
      return;
    }

    try {
      const result = await changePassword(passData.oldPass, passData.newPass);
      setPassData({ oldPass: "", newPass: "", confirmPass: "" });
      setPassErrors({});
      showToast(result.message || "Đổi mật khẩu thành công.");
    } catch (err) {
      const message = err?.message || "Không thể đổi mật khẩu.";
      setPassErrors((prev) => ({
        ...prev,
        oldPass: err?.code === "INVALID_OLD_PASSWORD" ? message : "",
        newPass: err?.code === "PASSWORD_REUSED" ? message : "",
      }));
      showToast(message);
    }
  };

  const stats = currentClient?.stats || {};
  const displayAvatar = !avatarFailed && (formData.avatar || currentClient?.avatar);
  const avatarInitial = ((currentClient?.full_name || "K").trim().split(/\s+/).pop() || "K")[0].toUpperCase();

  return (
    <div className="cust-profile-wrap">
      <style>{`
        .cust-profile-wrap {
          max-width: 1240px;
          margin: 0 auto;
          padding: 32px 20px 64px;
          color: var(--text-primary);
          font-family: var(--font-body);
          position: relative;
        }

        .cust-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-end;
          flex-wrap: wrap;
          gap: 16px;
          border-bottom: 1px solid var(--border-subtle);
          padding-bottom: 24px;
          margin-bottom: 28px;
        }
        .cust-header-tag {
          font-size: 11px;
          font-weight: 800;
          text-transform: uppercase;
          letter-spacing: 0.1em;
          color: var(--color-accent);
          display: block;
          margin-bottom: 4px;
        }
        .cust-header-title {
          font-size: 32px;
          font-weight: 900;
          color: var(--text-primary);
          letter-spacing: -0.02em;
        }
        .cust-header-controls {
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 10px;
        }
        .cust-mode-pill {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 6px 12px;
          border-radius: 9999px;
          font-size: 12px;
          font-weight: 700;
          background: var(--bg-surface);
          border: 1px solid var(--border-medium);
          color: var(--color-navy);
        }
        .cust-mode-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: var(--status-completed-text);
        }
        .cust-mode-dot.local {
          background: var(--status-pending-text);
        }
        .cust-account-selector {
          background: var(--bg-input);
          border: 1px solid var(--border-medium);
          border-radius: 12px;
          padding: 8px 14px;
          color: var(--color-navy);
          font-size: 13px;
          font-weight: 700;
          outline: none;
          cursor: pointer;
        }
        .cust-account-selector:focus {
          border-color: var(--color-accent);
        }

        .cust-role-notice {
          display: flex;
          justify-content: space-between;
          align-items: center;
          flex-wrap: wrap;
          gap: 12px;
          padding: 14px 18px;
          border-radius: 16px;
          background: var(--color-info-bg);
          border: 1px solid var(--border-medium);
          color: var(--color-navy);
          font-size: 13px;
          font-weight: 600;
          margin-bottom: 24px;
        }

        .cust-toast {
          position: fixed;
          bottom: 28px;
          right: 28px;
          z-index: 999;
          background: var(--bg-surface);
          border: 1px solid var(--status-completed-text);
          color: var(--status-completed-text);
          padding: 12px 20px;
          border-radius: 14px;
          font-size: 13px;
          font-weight: 700;
          display: flex;
          align-items: center;
          gap: 8px;
          box-shadow: var(--shadow-lg);
          animation: slideUp 0.25s ease;
        }
        @keyframes slideUp {
          from { transform: translateY(16px); opacity: 0; }
          to { transform: translateY(0); opacity: 1; }
        }

        /* Hero Profile Card */
        .cust-profile-hero {
          background: linear-gradient(135deg, var(--color-bg) 0%, var(--color-info-bg) 52%, var(--color-alert-bg) 100%);
          border: 1px solid var(--border-medium);
          border-radius: 24px;
          padding: 32px;
          display: grid;
          grid-template-columns: 1fr;
          gap: 28px;
          margin-bottom: 36px;
          box-shadow: var(--shadow-card);
        }
        @media (min-width: 992px) {
          .cust-profile-hero {
            grid-template-columns: 1.1fr 1fr;
            align-items: center;
          }
        }
        .cust-user-meta-left {
          display: flex;
          align-items: center;
          gap: 20px;
          flex-wrap: wrap;
        }
        .cust-user-avatar {
          width: 96px;
          height: 96px;
          border-radius: 22px;
          object-fit: cover;
          border: 3px solid var(--color-accent);
          box-shadow: var(--shadow-card);
          flex-shrink: 0;
        }
        .cust-user-avatar-fallback {
          width: 96px;
          height: 96px;
          border-radius: 22px;
          background: linear-gradient(135deg, var(--color-navy), var(--color-navy-light));
          color: var(--color-text-on-dark);
          font-size: 36px;
          font-weight: 900;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 3px solid var(--color-accent);
          flex-shrink: 0;
        }
        .cust-user-badges {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
          margin-bottom: 8px;
        }
        .cust-user-name {
          font-size: 24px;
          font-weight: 900;
          color: var(--text-primary);
          margin-bottom: 4px;
        }
        .cust-user-sub {
          font-size: 13px;
          color: var(--text-secondary);
        }
        .cust-user-joined {
          font-size: 12px;
          color: var(--text-muted);
          margin-top: 4px;
        }

        /* 4 Stats Grid */
        .cust-stats-box {
          display: grid;
          grid-template-columns: repeat(2, 1fr);
          gap: 14px;
        }
        @media (max-width: 480px) {
          .cust-stats-box {
            grid-template-columns: 1fr;
          }
        }
        .cust-stat-card {
          background: var(--bg-surface);
          border: 1px solid var(--border-subtle);
          border-radius: 16px;
          padding: 16px;
          box-shadow: var(--shadow-card);
        }
        .cust-stat-label {
          font-size: 11px;
          color: var(--text-muted);
          text-transform: uppercase;
          font-weight: 700;
          margin-bottom: 4px;
        }
        .cust-stat-value {
          font-size: 19px;
          font-weight: 900;
          color: var(--color-navy);
        }

        /* Content Sections Grid */
        .cust-profile-grid {
          display: grid;
          grid-template-columns: 1fr;
          gap: 32px;
        }
        @media (min-width: 992px) {
          .cust-profile-grid {
            grid-template-columns: 1.3fr 1fr;
          }
        }
        .cust-card-box {
          background: var(--bg-surface);
          border: 1px solid var(--border-subtle);
          border-radius: 20px;
          padding: 28px;
          margin-bottom: 28px;
          box-shadow: var(--shadow-card);
        }
        .cust-card-box-header {
          border-bottom: 1px solid var(--border-subtle);
          padding-bottom: 14px;
          margin-bottom: 22px;
        }
        .cust-card-box-title {
          font-size: 18px;
          font-weight: 800;
          color: var(--text-primary);
        }

        /* Forms */
        .cust-form-group {
          margin-bottom: 16px;
        }
        .cust-label {
          display: block;
          font-size: 11px;
          font-weight: 800;
          color: var(--text-muted);
          text-transform: uppercase;
          margin-bottom: 6px;
        }
        .cust-input {
          width: 100%;
          padding: 11px 14px;
          background: var(--bg-input);
          border: 1px solid var(--border-medium);
          border-radius: 12px;
          color: var(--text-primary);
          font-size: 14px;
          outline: none;
          transition: border-color 0.2s ease, box-shadow 0.2s ease;
          box-sizing: border-box;
        }
        .cust-input:focus {
          border-color: var(--color-accent);
          box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.1);
        }
        .cust-input[readonly],
        .cust-input:disabled {
          background: var(--color-sidebar-bg);
          color: var(--text-muted);
          cursor: not-allowed;
        }
        .cust-input.is-invalid {
          border-color: var(--color-accent);
        }
        .cust-field-err {
          font-size: 12px;
          color: var(--color-accent);
          font-weight: 600;
          margin-top: 5px;
        }
        .cust-field-hint {
          font-size: 11px;
          color: var(--text-muted);
          margin-top: 4px;
        }
        .cust-form-row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 16px;
        }
        @media (max-width: 640px) {
          .cust-form-row {
            grid-template-columns: 1fr;
            gap: 0;
          }
        }
        .cust-alert-error {
          padding: 12px 14px;
          border-radius: 12px;
          background: var(--danger-bg);
          color: var(--danger);
          border: 1px solid rgba(185, 28, 28, 0.25);
          font-size: 13px;
          font-weight: 600;
          margin-bottom: 16px;
        }

        .cust-btn-primary {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          padding: 11px 22px;
          background: linear-gradient(135deg, var(--color-accent) 0%, var(--brand-red-dark) 100%);
          color: #ffffff;
          font-weight: 800;
          font-size: 13px;
          border-radius: 12px;
          text-decoration: none;
          box-shadow: var(--gold-glow);
          transition: all 0.2s ease;
          border: none;
          cursor: pointer;
        }
        .cust-btn-primary:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: var(--shadow-lg);
        }
        .cust-btn-primary:disabled {
          opacity: 0.65;
          cursor: not-allowed;
        }
        .cust-btn-secondary {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          padding: 11px 22px;
          background: var(--color-info-bg);
          color: var(--color-navy);
          border: 1px solid var(--border-medium);
          font-weight: 700;
          font-size: 13px;
          border-radius: 12px;
          text-decoration: none;
          transition: all 0.2s ease;
          cursor: pointer;
        }
        .cust-btn-secondary:hover {
          background: var(--bg-surface);
          border-color: var(--color-accent);
          color: var(--color-navy);
        }

        /* Benefits List */
        .cust-benefit-row {
          display: flex;
          align-items: flex-start;
          gap: 12px;
          padding: 14px 16px;
          background: var(--color-bg);
          border: 1px solid var(--border-subtle);
          border-radius: 16px;
          margin-bottom: 12px;
        }
        .cust-benefit-row.locked {
          opacity: 0.65;
          background: var(--color-sidebar-bg);
        }
        .cust-benefit-icon {
          width: 36px;
          height: 36px;
          border-radius: 10px;
          background: var(--color-info-bg);
          color: var(--color-navy);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .cust-benefit-head {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          flex-wrap: wrap;
          margin-bottom: 4px;
        }
        .cust-benefit-title {
          font-size: 14px;
          font-weight: 800;
          color: var(--text-primary);
        }
        .cust-benefit-status {
          font-size: 10px;
          font-weight: 800;
          padding: 2px 8px;
          border-radius: 9999px;
        }
        .cust-benefit-status.unlocked {
          background: var(--status-completed-bg);
          color: var(--status-completed-text);
        }
        .cust-benefit-status.locked {
          background: var(--bg-surface);
          color: var(--text-muted);
          border: 1px solid var(--border-medium);
        }
        .cust-benefit-desc {
          font-size: 12px;
          color: var(--text-secondary);
          line-height: 1.5;
        }
        .cust-quick-links {
          margin-top: 20px;
          padding-top: 18px;
          border-top: 1px solid var(--border-subtle);
          display: flex;
          flex-wrap: wrap;
          gap: 10px;
        }
      `}</style>

      {toastMessage && (
        <div className="cust-toast" role="status">
          <span>✓</span>
          <span>{toastMessage}</span>
        </div>
      )}

      {/* HEADER */}
      <div className="cust-header">
        <div>
          <span className="cust-header-tag">Tài Khoản & Đặc Quyền</span>
          <h1 className="cust-header-title">Hồ Sơ Khách Hàng BarberHub</h1>
        </div>

        <div className="cust-header-controls">
          <span className="cust-mode-pill" title="Nguồn dữ liệu hồ sơ">
            <span className={`cust-mode-dot ${dataMode === "local" ? "local" : ""}`} />
            {dataMode === "api" ? "API FastAPI" : "Dữ liệu cục bộ"}
          </span>

          {!hasRealJwt && (
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <label htmlFor="demo-account-select" style={{ fontSize: "12px", color: "var(--text-muted)", fontWeight: 700 }}>
                Hồ sơ mẫu:
              </label>
              <select
                id="demo-account-select"
                value={selectedCustomerId}
                onChange={handleAccountSwitch}
                className="cust-account-selector"
              >
                {DEMO_ACCOUNT_OPTIONS.map((acc) => (
                  <option key={acc.id} value={acc.id}>
                    {acc.label}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {isNonCustomerRole && (
        <div className="cust-role-notice">
          <span>
            Bạn đang đăng nhập với vai trò <strong>{user.role.toUpperCase()}</strong> ({user.full_name || user.email}). Trang này đang hiển thị chế độ xem trước hồ sơ khách hàng.
          </span>
          <Link to={user.role === "admin" ? "/admin" : "/barber/profile"} className="cust-btn-secondary" style={{ minHeight: "36px", padding: "6px 14px" }}>
            Về cổng {user.role === "admin" ? "Quản trị" : "Barber"} →
          </Link>
        </div>
      )}

      {loading ? (
        <LoadingSpinner text="Đang tải hồ sơ khách hàng..." />
      ) : loadError ? (
        <ErrorState
          title="Không thể tải hồ sơ khách hàng"
          message={loadError.message}
          code={loadError.code}
          onRetry={() => loadProfile(selectedCustomerId)}
        />
      ) : (
        <>
          {/* HERO PROFILE CARD */}
          <div className="cust-profile-hero">
            <div className="cust-user-meta-left">
              {displayAvatar ? (
                <img
                  src={displayAvatar}
                  alt={currentClient.full_name}
                  className="cust-user-avatar"
                  onError={() => setAvatarFailed(true)}
                />
              ) : (
                <div className="cust-user-avatar-fallback" aria-label={currentClient.full_name}>
                  {avatarInitial}
                </div>
              )}
              <div>
                <div className="cust-user-badges">
                  <span className={`badge ${getTierBadgeClass(currentClient.tier)}`}>
                    ★ Hạng: {currentClient.tier || "Mới"}
                  </span>
                  {currentClient.code && (
                    <span className="badge badge-neutral">{currentClient.code}</span>
                  )}
                  <span className={`badge ${currentClient.status === "locked" ? "badge-danger" : "badge-success"}`}>
                    {currentClient.status === "locked" ? "Tạm khóa" : "Hoạt động"}
                  </span>
                </div>
                <h2 className="cust-user-name">{currentClient.full_name}</h2>
                <p className="cust-user-sub">
                  {currentClient.phone} • {currentClient.email}
                </p>
                {currentClient.created_at && (
                  <p className="cust-user-joined">
                    Thành viên từ: {formatDateVn(currentClient.created_at)}
                  </p>
                )}
              </div>
            </div>

            <div className="cust-stats-box">
              <div className="cust-stat-card">
                <div className="cust-stat-label">Số Lần Cắt</div>
                <div className="cust-stat-value">{stats.cut_count ?? 0} lần</div>
              </div>
              <div className="cust-stat-card">
                <div className="cust-stat-label">Tổng Chi Tiêu</div>
                <div className="cust-stat-value">{formatVnd(stats.total_spent ?? 0)}</div>
              </div>
              <div className="cust-stat-card">
                <div className="cust-stat-label">Barber Ruột</div>
                <div className="cust-stat-value" style={{ fontSize: "16px" }}>
                  {stats.fav_barber || "Chưa có"}
                </div>
              </div>
              <div className="cust-stat-card">
                <div className="cust-stat-label">Đánh Giá Gửi Đi</div>
                <div className="cust-stat-value">{stats.reviews_sent ?? 0} phản hồi</div>
              </div>
            </div>
          </div>

          {/* MAIN TWO-COLUMN SECTION */}
          <div className="cust-profile-grid">
            {/* Left Column */}
            <div>
              <div className="cust-card-box">
                <div className="cust-card-box-header">
                  <h3 className="cust-card-box-title">Thông Tin Cá Nhân & Liên Hệ</h3>
                </div>

                {saveError && <div className="cust-alert-error" role="alert">{saveError}</div>}

                <form onSubmit={handleSaveInfo} noValidate>
                  <div className="cust-form-row">
                    <div className="cust-form-group">
                      <label className="cust-label" htmlFor="prof-fullname">Họ và tên *</label>
                      <input
                        id="prof-fullname"
                        type="text"
                        value={formData.full_name}
                        onChange={(e) => handleFieldChange("full_name", e.target.value)}
                        className={`cust-input ${formErrors.full_name ? "is-invalid" : ""}`}
                        required
                      />
                      {formErrors.full_name && <div className="cust-field-err">{formErrors.full_name}</div>}
                    </div>

                    <div className="cust-form-group">
                      <label className="cust-label" htmlFor="prof-phone">Số điện thoại *</label>
                      <input
                        id="prof-phone"
                        type="tel"
                        value={formData.phone}
                        onChange={(e) => handleFieldChange("phone", e.target.value)}
                        className={`cust-input ${formErrors.phone ? "is-invalid" : ""}`}
                        required
                      />
                      {formErrors.phone && <div className="cust-field-err">{formErrors.phone}</div>}
                    </div>
                  </div>

                  <div className="cust-form-row">
                    <div className="cust-form-group">
                      <label className="cust-label" htmlFor="prof-email">Email đăng ký</label>
                      <input
                        id="prof-email"
                        type="email"
                        value={formData.email}
                        className="cust-input"
                        readOnly
                        title="Email tài khoản dùng để đăng nhập và không thay đổi tại đây"
                      />
                      <div className="cust-field-hint">Email tài khoản cố định theo định danh đăng nhập.</div>
                    </div>

                    <div className="cust-form-group">
                      <label className="cust-label" htmlFor="prof-birthday">Ngày sinh</label>
                      <input
                        id="prof-birthday"
                        type="date"
                        value={formData.birthday}
                        onChange={(e) => handleFieldChange("birthday", e.target.value)}
                        className={`cust-input ${formErrors.birthday ? "is-invalid" : ""}`}
                      />
                      {formErrors.birthday && <div className="cust-field-err">{formErrors.birthday}</div>}
                    </div>
                  </div>

                  <div className="cust-form-group">
                    <label className="cust-label" htmlFor="prof-address">Địa chỉ</label>
                    <input
                      id="prof-address"
                      type="text"
                      value={formData.address}
                      onChange={(e) => handleFieldChange("address", e.target.value)}
                      className={`cust-input ${formErrors.address ? "is-invalid" : ""}`}
                      placeholder="VD: 24 Hàng Bạc, Hoàn Kiếm, Hà Nội"
                    />
                    {formErrors.address && <div className="cust-field-err">{formErrors.address}</div>}
                  </div>

                  <div className="cust-form-group">
                    <label className="cust-label" htmlFor="prof-avatar">URL ảnh đại diện</label>
                    <input
                      id="prof-avatar"
                      type="url"
                      value={formData.avatar}
                      onChange={(e) => handleFieldChange("avatar", e.target.value)}
                      className={`cust-input ${formErrors.avatar ? "is-invalid" : ""}`}
                      placeholder="https://..."
                    />
                    {formErrors.avatar && <div className="cust-field-err">{formErrors.avatar}</div>}
                  </div>

                  <div style={{ marginTop: "22px", display: "flex", gap: "10px", flexWrap: "wrap" }}>
                    <button type="submit" className="cust-btn-primary" disabled={savingInfo}>
                      <LineIcon name="user" size={16} />
                      <span>{savingInfo ? "Đang lưu..." : "Lưu Thay Đổi"}</span>
                    </button>
                    <button
                      type="button"
                      className="cust-btn-secondary"
                      disabled={savingInfo}
                      onClick={() => {
                        setFormData(toFormState(currentClient));
                        setFormErrors({});
                        setSaveError("");
                        setAvatarFailed(false);
                      }}
                    >
                      Hoàn tác
                    </button>
                  </div>
                </form>
              </div>

              {/* Form đổi mật khẩu */}
              <div className="cust-card-box">
                <div className="cust-card-box-header">
                  <h3 className="cust-card-box-title">Đổi Mật Khẩu Đăng Nhập</h3>
                </div>

                <form onSubmit={handleChangePassword} noValidate>
                  <div className="cust-form-group">
                    <label className="cust-label" htmlFor="pass-old">Mật khẩu hiện tại</label>
                    <input
                      id="pass-old"
                      type={showPasswords ? "text" : "password"}
                      placeholder="••••••••"
                      value={passData.oldPass}
                      onChange={(e) => handlePassChange("oldPass", e.target.value)}
                      className={`cust-input ${passErrors.oldPass ? "is-invalid" : ""}`}
                    />
                    {passErrors.oldPass && <div className="cust-field-err">{passErrors.oldPass}</div>}
                  </div>

                  <div className="cust-form-row">
                    <div className="cust-form-group">
                      <label className="cust-label" htmlFor="pass-new">Mật khẩu mới</label>
                      <input
                        id="pass-new"
                        type={showPasswords ? "text" : "password"}
                        placeholder="Ít nhất 6 ký tự"
                        value={passData.newPass}
                        onChange={(e) => handlePassChange("newPass", e.target.value)}
                        className={`cust-input ${passErrors.newPass ? "is-invalid" : ""}`}
                      />
                      {passErrors.newPass && <div className="cust-field-err">{passErrors.newPass}</div>}
                    </div>
                    <div className="cust-form-group">
                      <label className="cust-label" htmlFor="pass-confirm">Xác nhận mật khẩu</label>
                      <input
                        id="pass-confirm"
                        type={showPasswords ? "text" : "password"}
                        placeholder="Nhập lại mật khẩu mới"
                        value={passData.confirmPass}
                        onChange={(e) => handlePassChange("confirmPass", e.target.value)}
                        className={`cust-input ${passErrors.confirmPass ? "is-invalid" : ""}`}
                      />
                      {passErrors.confirmPass && <div className="cust-field-err">{passErrors.confirmPass}</div>}
                    </div>
                  </div>

                  <label style={{ display: "inline-flex", alignItems: "center", gap: "8px", fontSize: "13px", color: "var(--text-secondary)", cursor: "pointer", marginBottom: "16px" }}>
                    <input
                      type="checkbox"
                      checked={showPasswords}
                      onChange={(e) => setShowPasswords(e.target.checked)}
                      style={{ minHeight: "auto" }}
                    />
                    Hiện mật khẩu
                  </label>

                  <div>
                    <button type="submit" className="cust-btn-primary">
                      <LineIcon name="shield" size={16} />
                      <span>Cập Nhật Mật Khẩu</span>
                    </button>
                  </div>
                </form>
              </div>
            </div>

            {/* Right Column: Đặc quyền & Điều hướng nhanh */}
            <div>
              <div className="cust-card-box">
                <div className="cust-card-box-header">
                  <h3 className="cust-card-box-title">
                    Đặc Quyền Thành Viên ({currentClient.tier || "Mới"})
                  </h3>
                </div>

                <div>
                  {TIER_BENEFITS.map((item) => {
                    const unlocked = item.tiers.includes(currentClient.tier || "Mới");
                    return (
                      <div key={item.title} className={`cust-benefit-row ${unlocked ? "" : "locked"}`}>
                        <div className="cust-benefit-icon">
                          <LineIcon name={item.icon} size={18} />
                        </div>
                        <div style={{ flex: 1 }}>
                          <div className="cust-benefit-head">
                            <h4 className="cust-benefit-title">{item.title}</h4>
                            <span className={`cust-benefit-status ${unlocked ? "unlocked" : "locked"}`}>
                              {unlocked ? "Đang áp dụng" : item.unlockHint}
                            </span>
                          </div>
                          <p className="cust-benefit-desc">{item.desc}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="cust-quick-links">
                  <Link to="/my-bookings" className="cust-btn-primary" style={{ flex: 1 }}>
                    <LineIcon name="calendar" size={16} />
                    <span>Lịch Hẹn Của Tôi</span>
                  </Link>
                  <Link to="/my-invoices" className="cust-btn-secondary" style={{ flex: 1 }}>
                    <LineIcon name="receipt" size={16} />
                    <span>Xem Hóa Đơn</span>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
