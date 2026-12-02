// Đặt lịch hẹn – Bước 2: Chọn Barber (Khách vãng lai)
import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { formatVnd } from "../admin/adminApi";
import useBookableBarbers from "../../hooks/useBookableBarbers";
import { getBookingDraft, saveBookingDraft } from "./bookingStore";
import "./booking.css";

export default function SelectBarberPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [draft] = useState(() => getBookingDraft());
  const { barbers, loading, error } = useBookableBarbers();
  const [selectedId, setSelectedId] = useState(draft.barber_id || "");

  useEffect(() => {
    if (loading || error) return;

    const barberId = searchParams.get("barberId");
    const barberName = searchParams.get("barber")?.trim().toLowerCase();
    const match =
      barbers.find((barber) => String(barber.id) === barberId) ||
      barbers.find((barber) => barberName && barber.full_name.toLowerCase().includes(barberName)) ||
      barbers.find((barber) => String(barber.id) === String(draft.barber_id));

    setSelectedId(match?.id || "");
    if (match) {
      saveBookingDraft({
        barber_id: match.id,
        barber_name: match.full_name,
        barber_specialty: match.specialty,
      });
    } else if (draft.barber_id || draft.barber_name) {
      saveBookingDraft({ barber_id: null, barber_name: "", barber_specialty: "" });
    }
  }, [barbers, draft.barber_id, draft.barber_name, error, loading, searchParams]);

  const handleSelectBarber = (barber) => {
    setSelectedId(barber.id);
    saveBookingDraft({
      barber_id: barber.id,
      barber_name: barber.full_name,
      barber_specialty: barber.specialty,
    });
  };

  const handleContinue = () => {
    if (!selectedBarber) return;
    if (!draft.service_name) {
      navigate("/booking/service");
    } else {
      navigate("/booking/slot");
    }
  };

  const selectedBarber = barbers.find((barber) => String(barber.id) === String(selectedId));

  return (
    <div className="bk-page">
      <div className="bk-hero">
        <span className="bk-hero-tag">
          {draft.service_name ? `Dịch vụ: ${draft.service_name} • ${formatVnd(draft.price)}` : "Đặt lịch nhanh • Không cần đăng nhập"}
        </span>
        <h1 className="bk-hero-title">Bước 2: Chọn Barber</h1>
        <p className="bk-hero-sub">Chọn thợ cắt tóc yêu thích hoặc để tiệm sắp xếp Barber sẵn sàng gần nhất.</p>
      </div>

      <div className="bk-stepper">
        <Link to="/booking/service" className="bk-step done">
          <span className="bk-step-num">✓</span> Chọn dịch vụ
        </Link>
        <div className="bk-step active">
          <span className="bk-step-num">2</span> Chọn Barber
        </div>
        <div className="bk-step">
          <span className="bk-step-num">3</span> Chọn ngày & giờ
        </div>
        <div className="bk-step">
          <span className="bk-step-num">4</span> Xác nhận
        </div>
      </div>

      {loading ? (
        <div className="bk-panel" style={{ textAlign: "center", color: "#64748b" }}>
          Đang tải danh sách Barber...
        </div>
      ) : error ? (
        <div className="bk-panel" role="alert" style={{ textAlign: "center", color: "#b91c1c" }}>
          {error}
        </div>
      ) : barbers.length === 0 ? (
        <div className="bk-panel" style={{ textAlign: "center", color: "#64748b" }}>
          Hiện chưa có Barber sẵn sàng nhận lịch.
        </div>
      ) : (
        <div className="bk-grid">
          {barbers.map((barber) => {
            const isSelected = String(selectedId) === String(barber.id);
            const isReady = barber.status === "available";
            return (
              <div
                key={barber.id}
                className={`bk-card ${isSelected ? "selected" : ""}`}
                onClick={() => handleSelectBarber(barber)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => e.key === "Enter" && handleSelectBarber(barber)}
              >
                <div>
                  <div className="bk-card-top">
                    <span className={`bk-cat-badge ${isReady ? "bk-status-ready" : "bk-status-busy"}`}>
                      {isReady ? "Sẵn sàng" : "Đang phục vụ"}
                    </span>
                    <span className="bk-meta">⭐ {barber.rating ?? 4.9}</span>
                  </div>
                  <h3 className="bk-card-title">{barber.full_name}</h3>
                  <p className="bk-card-desc">{barber.specialty}</p>
                </div>
                <div className="bk-card-foot">
                  <span className="bk-meta">Kinh nghiệm: {barber.experience_years} năm</span>
                  <span className="bk-meta">Đã phục vụ: {barber.completed_orders} lượt</span>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <div className="bk-actions-bar">
        <Link to="/booking/service" className="bk-btn bk-btn-outline">
          ← Quay lại chọn dịch vụ
        </Link>
        <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
          {selectedBarber && (
            <span className="bk-meta">
              Barber đã chọn: <strong>{selectedBarber.full_name}</strong>
            </span>
          )}
          <button
            type="button"
            className="bk-btn bk-btn-primary"
            disabled={!selectedBarber}
            onClick={handleContinue}
          >
            {draft.service_name ? "Tiếp tục: Chọn ngày & giờ →" : "Tiếp tục: Chọn dịch vụ →"}
          </button>
        </div>
      </div>
    </div>
  );
}
