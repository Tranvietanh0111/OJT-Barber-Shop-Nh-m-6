// Lịch làm việc Barber & Xem khung giờ trống theo ngày (/schedule)
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { appointmentsApi, barbersApi, formatDateVn } from "../admin/adminApi";
import { getTodayIso, saveBookingDraft, TIME_SLOTS } from "./bookingStore";
import "./booking.css";

export default function ScheduleCalendarPage() {
  const navigate = useNavigate();
  const [date, setDate] = useState(getTodayIso());
  const [barbers, setBarbers] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [selectedBarber, setSelectedBarber] = useState("all");

  useEffect(() => {
    let active = true;
    Promise.all([barbersApi.list(), appointmentsApi.list()])
      .then(([bbRes, appRes]) => {
        if (!active) return;
        setBarbers((bbRes.items || []).filter((b) => b.status !== "inactive"));
        setAppointments(appRes.items || []);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const visibleBarbers = useMemo(() => {
    if (selectedBarber === "all") return barbers;
    return barbers.filter((b) => b.full_name === selectedBarber);
  }, [barbers, selectedBarber]);

  const getBookedSlots = (barberName) => {
    const set = new Set();
    for (const a of appointments) {
      if (
        a.barber_name === barberName &&
        a.date === date &&
        a.status !== "cancelled" &&
        a.status !== "rejected"
      ) {
        set.add(a.time);
      }
    }
    return set;
  };

  const handleBookSlot = (barber, slot) => {
    saveBookingDraft({
      barber_id: barber.id,
      barber_name: barber.full_name,
      barber_specialty: barber.specialty,
      date,
      time: slot,
    });
    navigate("/booking/service");
  };

  return (
    <div className="bk-page">
      <div className="bk-hero">
        <span className="bk-hero-tag">Tra cứu lịch trực BarberHub</span>
        <h1 className="bk-hero-title">Lịch làm việc & Khung giờ trống</h1>
        <p className="bk-hero-sub">
          Xem lịch trực của từng Barber theo ngày và nhấn trực tiếp vào khung giờ trống để đặt lịch ngay.
        </p>
      </div>

      <div className="bk-panel" style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="bk-form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="sch-date">Chọn ngày xem lịch</label>
            <input
              id="sch-date"
              type="date"
              className="bk-input"
              value={date}
              onChange={(e) => setDate(e.target.value)}
            />
          </div>
          <div className="bk-form-group" style={{ marginBottom: 0, minWidth: 220 }}>
            <label htmlFor="sch-barber">Lọc theo Barber</label>
            <select
              id="sch-barber"
              className="bk-input"
              value={selectedBarber}
              onChange={(e) => setSelectedBarber(e.target.value)}
            >
              <option value="all">Tất cả Barber ({barbers.length})</option>
              {barbers.map((b) => (
                <option key={b.id} value={b.full_name}>
                  {b.full_name} ({b.shift})
                </option>
              ))}
            </select>
          </div>
          <div className="bk-meta" style={{ paddingBottom: 10 }}>
            Ngày đang xem: <strong>{formatDateVn(date)}</strong>
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gap: 18 }}>
        {visibleBarbers.map((barber) => {
          const booked = getBookedSlots(barber.full_name);
          const isOff = barber.status === "off";
          return (
            <div key={barber.id} className="bk-panel">
              <div className="bk-card-top" style={{ marginBottom: 12 }}>
                <div>
                  <h3 className="bk-card-title" style={{ margin: 0 }}>
                    {barber.full_name}
                  </h3>
                  <p className="bk-card-desc">
                    {barber.specialty} • Ca làm việc: <strong>{barber.shift}</strong>
                  </p>
                </div>
                <span className={`bk-cat-badge ${isOff ? "bk-status-busy" : "bk-status-ready"}`}>
                  {isOff ? "Nghỉ phép" : `Còn ${TIME_SLOTS.length - booked.size} khung trống`}
                </span>
              </div>

              {isOff ? (
                <p className="bk-card-desc">Barber tạm nghỉ trong ngày này. Vui lòng chọn Barber khác.</p>
              ) : (
                <div className="bk-slots-grid">
                  {TIME_SLOTS.map((slot) => {
                    const isBooked = booked.has(slot);
                    return (
                      <button
                        key={slot}
                        type="button"
                        disabled={isBooked}
                        className="bk-slot-btn"
                        onClick={() => handleBookSlot(barber, slot)}
                        title={isBooked ? "Đã có khách đặt" : `Đặt lịch với ${barber.full_name} lúc ${slot}`}
                      >
                        {slot}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
