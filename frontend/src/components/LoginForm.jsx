import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { homePathFor, login, saveToken } from "../api/authApi";
import "./LoginForm.css";
import "./AuthStates.css";

/**
 * Form đăng nhập BarberHub (kết nối backend FastAPI + MySQL qua api/authApi.js)
 *
 * Tính năng:
 *  1. Validate từng ô: Email, Mật khẩu (>= 6 ký tự), nút hiện/ẩn mật khẩu.
 *  2. Gọi authApi.login() (POST /api/v1/auth/login) + lưu JWT access_token và thông tin user (không lưu mật khẩu).
 *  3. Trạng thái loading (spinner + khóa form chống bấm nhiều lần), lỗi máy chủ có nút Thử lại.
 *  4. Khóa tạm 30 giây sau 3 lần sai email/mật khẩu liên tiếp; báo rõ khi tài khoản bị khóa (ACCOUNT_LOCKED).
 *  5. Điều hướng theo vai trò (admin -> /admin, barber -> /barber, customer -> /) hoặc trang trước đó (location.state.from).
 *  6. Có liên kết sang Quên mật khẩu (/forgot-password) và Đăng ký (/register).
 */

const MAX_ATTEMPTS = 3;
const LOCK_SECONDS = 30;
const MIN_PASSWORD_LEN = 6;
const EMAIL_RE = /^[\w.+-]+@[\w-]+\.[\w.-]+$/;

// ---------- Logic (tách riêng để dễ kiểm thử) ----------
export function validateEmail(email) {
  if (!email.trim()) return "Vui lòng nhập email.";
  if (!EMAIL_RE.test(email.trim())) return "Email không đúng định dạng.";
  return "";
}

export function validatePassword(password) {
  if (!password) return "Vui lòng nhập mật khẩu.";
  if (password.length < MIN_PASSWORD_LEN)
    return `Mật khẩu phải có ít nhất ${MIN_PASSWORD_LEN} ký tự.`;
  return "";
}

export function getRoleHomePath(role) {
  return homePathFor({ role });
}

function resolveRedirectPath(fromPath, user) {
  const defaultPath = homePathFor(user);
  if (!fromPath || typeof fromPath !== "string") return defaultPath;
  if (fromPath === "/login" || fromPath === "/register" || fromPath === "/forgot-password") {
    return defaultPath;
  }
  const role = user?.role || "customer";
  if (fromPath.startsWith("/admin") && role !== "admin") return defaultPath;
  if (fromPath.startsWith("/barber") && role !== "barber" && role !== "admin") {
    return defaultPath;
  }
  return fromPath;
}

// ---------- Component ----------
export default function LoginForm() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setUser } = useAuth();
  const redirectTimer = useRef(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState({ email: "", password: "" });
  const [banner, setBanner] = useState({ type: "", text: "", canRetry: false });
  const [loading, setLoading] = useState(false);
  const [failedAttempts, setFailedAttempts] = useState(0);
  const [lockLeft, setLockLeft] = useState(0);

  const locked = lockLeft > 0;
  const disabled = locked || loading;

  // Dọn timer chuyển trang khi rời khỏi component
  useEffect(() => () => clearTimeout(redirectTimer.current), []);

  // Đếm ngược khi bị khóa tạm sau 3 lần sai
  useEffect(() => {
    if (lockLeft <= 0) return;
    const timer = setTimeout(() => setLockLeft((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [lockLeft]);

  useEffect(() => {
    if (locked) {
      setBanner({
        type: "error",
        text: `Quá nhiều lần thử sai. Thử lại sau ${lockLeft} giây.`,
        canRetry: false,
      });
    } else if (failedAttempts >= MAX_ATTEMPTS) {
      setFailedAttempts(0);
      setBanner({ type: "", text: "", canRetry: false });
    }
  }, [lockLeft]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleChange = (field, value) => {
    if (field === "email") setEmail(value);
    else setPassword(value);
    setErrors((prev) => ({ ...prev, [field]: "" }));
    if (!locked && !loading) setBanner({ type: "", text: "", canRetry: false });
  };

  const performLogin = async () => {
    if (locked || loading) return;

    setLoading(true);
    setBanner({ type: "loading", text: "Đang xác thực tài khoản...", canRetry: false });

    try {
      const data = await login(email, password);
      const token = data?.access_token;
      const rawUser = data?.user || {};
      const safeUser = {
        id: rawUser.id,
        email: rawUser.email || email.trim().toLowerCase(),
        full_name: rawUser.full_name || rawUser.email || "Thành viên",
        phone: rawUser.phone || "",
        role: (rawUser.role || "customer").toLowerCase(),
      };

      if (token) saveToken(token);
      setUser(safeUser);
      setFailedAttempts(0);
      setBanner({ type: "success", text: "Đăng nhập thành công!", canRetry: false });

      const targetPath = resolveRedirectPath(location.state?.from, safeUser);
      redirectTimer.current = setTimeout(
        () => navigate(targetPath, { replace: true }),
        350
      );
    } catch (err) {
      const code = err?.code || "UNKNOWN_ERROR";
      if (code === "INVALID_CREDENTIALS") {
        const attempts = failedAttempts + 1;
        setFailedAttempts(attempts);
        if (attempts >= MAX_ATTEMPTS) {
          setLockLeft(LOCK_SECONDS);
        } else {
          setBanner({
            type: "error",
            text: `Email hoặc mật khẩu không đúng. Bạn còn ${
              MAX_ATTEMPTS - attempts
            } lần thử.`,
            canRetry: false,
          });
        }
      } else if (code === "ACCOUNT_LOCKED") {
        setBanner({
          type: "error",
          text: err.message || "Tài khoản của bạn đang bị tạm khóa.",
          canRetry: false,
        });
      } else {
        setBanner({
          type: "error",
          text: err.message || "Không thể đăng nhập lúc này. Vui lòng thử lại.",
          canRetry: true,
        });
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (disabled) return;

    const emailErr = validateEmail(email);
    const passErr = validatePassword(password);
    setErrors({ email: emailErr, password: passErr });

    if (emailErr || passErr) {
      setBanner({
        type: "error",
        text: "Vui lòng kiểm tra lại thông tin đã nhập.",
        canRetry: false,
      });
      return;
    }

    performLogin();
  };

  return (
    <div className="login-page">
      <form
        className="login-card"
        onSubmit={handleSubmit}
        noValidate
        aria-busy={loading}
      >
        <h1>Đăng nhập</h1>
        <p className="login-subtitle">Chào mừng bạn quay lại</p>

        {banner.text && (
          <div
            className={`login-banner ${banner.type}`}
            role={banner.type === "error" ? "alert" : "status"}
          >
            {banner.type === "loading" && (
              <span className="banner-spinner" aria-hidden="true" />
            )}
            <span>{banner.text}</span>
            {banner.canRetry && (
              <button
                type="button"
                className="banner-retry"
                onClick={performLogin}
              >
                Thử lại
              </button>
            )}
          </div>
        )}

        <label htmlFor="email">Email</label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          value={email}
          placeholder="ten@example.com"
          className={errors.email ? "input-error" : ""}
          onChange={(e) => handleChange("email", e.target.value)}
          aria-invalid={!!errors.email}
          disabled={disabled}
        />
        <span className="field-error">{errors.email}</span>

        <label htmlFor="password">Mật khẩu</label>
        <input
          id="password"
          type={showPassword ? "text" : "password"}
          autoComplete="current-password"
          value={password}
          placeholder="••••••"
          className={errors.password ? "input-error" : ""}
          onChange={(e) => handleChange("password", e.target.value)}
          aria-invalid={!!errors.password}
          disabled={disabled}
        />
        <span className="field-error">{errors.password}</span>

        <div className="login-options">
          <label className="show-password">
            <input
              type="checkbox"
              checked={showPassword}
              onChange={(e) => setShowPassword(e.target.checked)}
              disabled={loading}
            />
            Hiện mật khẩu
          </label>
          <Link to="/forgot-password" className="login-forgot">
            Quên mật khẩu?
          </Link>
        </div>

        <button
          type="submit"
          className="login-btn btn-loading"
          disabled={disabled}
        >
          {loading && <span className="btn-spinner" aria-hidden="true" />}
          {loading
            ? "Đang đăng nhập..."
            : locked
            ? `Thử lại sau ${lockLeft}s`
            : "Đăng nhập"}
        </button>

        <p className="login-links">
          Chưa có tài khoản? <Link to="/register">Đăng ký ngay</Link>
        </p>

        <p className="login-demo">
          Tài khoản mẫu (mật khẩu 123456): admin@example.com · barber@example.com · customer@example.com
        </p>
      </form>
    </div>
  );
}
