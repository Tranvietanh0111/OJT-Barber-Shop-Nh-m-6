// Phụ trách: Trần Việt Anh – API client dùng chung (Sprint 2 chuẩn bị & Sprint 3 tích hợp)
import axios from "axios";

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 10000,
});

// Request Interceptor: Tự động gán JWT Bearer Token nếu có
client.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response Interceptor: Chuẩn hóa phản hồi và xử lý lỗi tập trung
client.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response;
      const reqUrl = error.config?.url || "";

      // Khi token hết hạn hoặc không hợp lệ (401) ở các API khác ngoài /auth/login
      if (status === 401 && !reqUrl.includes("/auth/login")) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("auth_user");
      }

      // Chuẩn hóa lỗi từ FastAPI (hỗ trợ cả data.error và data.detail.error của HTTPException)
      const nestedError = data?.error || data?.detail?.error;
      if (nestedError && typeof nestedError === "object") {
        return Promise.reject({
          code: nestedError.code || `HTTP_${status}`,
          message: nestedError.message || "Đã xảy ra lỗi từ phía máy chủ.",
        });
      }

      let fallbackMessage = data?.message;
      if (!fallbackMessage && typeof data?.detail === "string") {
        fallbackMessage = data.detail;
      } else if (!fallbackMessage && Array.isArray(data?.detail) && data.detail.length > 0) {
        fallbackMessage = data.detail[0]?.msg || "Dữ liệu gửi lên không hợp lệ.";
      }

      return Promise.reject({
        code: `HTTP_${status}`,
        message: fallbackMessage || "Đã xảy ra lỗi từ phía máy chủ.",
      });
    } else if (error.request) {
      // Không nhận được phản hồi từ máy chủ (mất mạng hoặc server chưa bật)
      return Promise.reject({
        code: "NETWORK_ERROR",
        message: "Không thể kết nối đến máy chủ. Vui lòng kiểm tra lại đường truyền mạng.",
      });
    }

    return Promise.reject({
      code: "UNKNOWN_ERROR",
      message: error.message || "Đã xảy ra lỗi không xác định.",
    });
  }
);

export default client;
