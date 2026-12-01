// Phụ trách: Vũ Quốc Khánh – Trang tổng quan Barber (dữ liệu mẫu, Sprint 2)
import { useEffect, useState } from "react";
import { barberDashboardMock } from "../../mocks/barberDashboard";
import { LineIcon } from "../../components/Header";
import client from "../../api/client";

const cardStyle = {
  background: "var(--bg-card)",
  border: "1px solid var(--gold-border)",
  borderRadius: "var(--radius-lg)",
  padding: "20px 24px",
  boxShadow: "var(--shadow-card)",
};

const th = { textAlign: "left", padding: "10px 12px", color: "var(--text-muted)", fontSize: "13px" };
const td = { padding: "12px", borderTop: "1px solid var(--border-subtle)", color: "var(--text-primary)" };

function StatCard({ icon, label, value }) {
  return (
    <div style={{ ...cardStyle, flex: 1, minWidth: "200px" }}>
      <div style={{ color: "var(--color-navy)", lineHeight: 0 }}>{icon}</div>
      <div style={{ color: "var(--text-secondary)", fontSize: "14px", marginTop: "8px" }}>{label}</div>
      <div style={{ fontSize: "28px", fontWeight: 800, color: "var(--text-primary)" }}>{value}</div>
    </div>
  );
}

export default function BarberDashboard() {
  const [todayAppointments, setTodayAppointments] = useState(barberDashboardMock.todayAppointments);
  const [weeklyCustomers, setWeeklyCustomers] = useState(barberDashboardMock.weeklyCustomers);
  const [averageRating, setAverageRating] = useState(barberDashboardMock.averageRating);
  const [upcomingAppointments, setUpcomingAppointments] = useState(barberDashboardMock.upcomingAppointments);

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const [appointmentsRes, profileRes] = await Promise.all([
          client.get("/barber/appointments", { params: { limit: 100 } }),
          client.get("/barber/profile"),
        ]);
        const items = appointmentsRes?.data?.items || appointmentsRes?.items || [];
        const today = new Date().toISOString().slice(0, 10);
        const todayItems = items.filter((a) => a.date === today);
        setTodayAppointments(todayItems.map((a) => ({
          id: a.appointment_id,
          time: a.time,
          customer: a.customer_name,
          service: a.service_name,
          status: a.status,
        })));
        setUpcomingAppointments(items
          .filter((a) => a.date >= today)
          .slice(0, 6)
          .map((a) => ({
            id: a.appointment_id,
            date: a.date.split("-").reverse().join("/"),
            time: a.time,
            customer: a.customer_name,
            service: a.service_name,
          })));
        setWeeklyCustomers(items.filter((a) => a.status === "completed").length);
        setAverageRating(profileRes?.data?.rating || profileRes?.rating || 0);
      } catch {
        // Giữ dữ liệu mẫu khi backend chưa chạy.
      }
    };
    loadDashboard();
  }, []);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      <h1 style={{ fontSize: "22px", fontWeight: 800, color: "var(--text-primary)" }}>
        Tổng quan công việc
      </h1>

      {/* 3 thẻ thống kê */}
      <div style={{ display: "flex", gap: "16px", flexWrap: "wrap" }}>
        <StatCard icon={<LineIcon name="calendar" size={24} />} label="Lịch hẹn hôm nay" value={todayAppointments.length} />
        <StatCard icon={<LineIcon name="users" size={24} />} label="Lượt khách trong tuần" value={weeklyCustomers} />
        <StatCard icon={<LineIcon name="star" size={24} />} label="Điểm đánh giá trung bình" value={averageRating.toFixed(1)} />
      </div>

      {/* Lịch hẹn hôm nay */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: "17px", fontWeight: 700, marginBottom: "12px", color: "var(--text-primary)" }}>
          Lịch hẹn hôm nay
        </h2>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={th}>Giờ</th>
                <th style={th}>Khách hàng</th>
                <th style={th}>Dịch vụ</th>
                <th style={th}>Trạng thái</th>
              </tr>
            </thead>
            <tbody>
              {todayAppointments.map((a) => (
                <tr key={a.id}>
                  <td style={td}>{a.time}</td>
                  <td style={td}>{a.customer}</td>
                  <td style={td}>{a.service}</td>
                  <td style={td}>
                    <span className={`badge ${a.status === "confirmed" ? "badge-confirmed" : "badge-pending"}`}>
                      {a.status === "confirmed" ? "Đã xác nhận" : "Chờ xác nhận"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Lịch hẹn sắp tới */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: "17px", fontWeight: 700, marginBottom: "12px", color: "var(--text-primary)" }}>
          Lịch hẹn sắp tới
        </h2>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={th}>Ngày</th>
                <th style={th}>Giờ</th>
                <th style={th}>Khách hàng</th>
                <th style={th}>Dịch vụ</th>
              </tr>
            </thead>
            <tbody>
              {upcomingAppointments.map((a) => (
                <tr key={a.id}>
                  <td style={td}>{a.date}</td>
                  <td style={td}>{a.time}</td>
                  <td style={td}>{a.customer}</td>
                  <td style={td}>{a.service}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}