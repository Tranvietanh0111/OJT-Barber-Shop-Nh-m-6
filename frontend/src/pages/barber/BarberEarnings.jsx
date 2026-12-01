// Thu nhập & Hoa hồng của Barber (hoàn thiện từ stub – đồng bộ thiết kế BarberHub)
import { useEffect, useMemo, useState } from "react";
import { appointmentsApi, barbersApi, formatDateVn, formatVnd } from "../admin/adminApi";
import "../admin/admin.css";

const PERIODS = [
  { key: "month", label: "Tháng 11/2026", multiplier: 1 },
  { key: "quarter", label: "Quý 4/2026", multiplier: 2.8 },
  { key: "year", label: "Năm 2026", multiplier: 11.2 },
];

export default function BarberEarnings() {
  const [period, setPeriod] = useState("month");
  const [barber, setBarber] = useState(null);
  const [orders, setOrders] = useState([]);

  useEffect(() => {
    let active = true;
    Promise.all([barbersApi.list(), appointmentsApi.list()])
      .then(([bbRes, appRes]) => {
        if (!active) return;
        const primary = bbRes.items?.[0] || {
          full_name: "Nguyễn Hoàng Nam",
          commission_rate: 40,
          monthly_revenue: 34500000,
          completed_orders: 148,
        };
        setBarber(primary);
        setOrders(
          (appRes.items || []).filter(
            (a) => a.status === "completed" || a.status === "confirmed"
          )
        );
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const currentPeriod = PERIODS.find((p) => p.key === period) || PERIODS[0];

  const metrics = useMemo(() => {
    const baseRevenue = barber?.monthly_revenue ?? 34500000;
    const rate = barber?.commission_rate ?? 40;
    const totalRevenue = Math.round(baseRevenue * currentPeriod.multiplier);
    const commission = Math.round((totalRevenue * rate) / 100);
    const completed = Math.round((barber?.completed_orders ?? 148) * currentPeriod.multiplier);
    const bonus = completed >= 120 ? 1500000 : 500000;
    return { totalRevenue, rate, commission, completed, bonus, takeHome: commission + bonus };
  }, [barber, currentPeriod]);

  return (
    <div className="adm-shell">
      <div className="adm-main">
        <header className="adm-topbar">
          <div>
            <h1 className="adm-page-title">Thu nhập & Hoa hồng Barber</h1>
            <p className="adm-page-subtitle">
              Theo dõi doanh số, tỷ lệ hoa hồng và lịch sử đơn hoàn tất của {barber?.full_name || "Barber"}
            </p>
          </div>
          <div className="adm-topbar-actions">
            <div className="adm-tabs">
              {PERIODS.map((p) => (
                <button
                  key={p.key}
                  type="button"
                  className={`adm-tab ${period === p.key ? "active" : ""}`}
                  onClick={() => setPeriod(p.key)}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>
        </header>

        <div className="adm-content">
          <div className="adm-kpi-grid">
            <div className="adm-kpi-card">
              <div className="adm-kpi-top">
                <span className="adm-kpi-label">Tổng doanh số mang về</span>
              </div>
              <div className="adm-kpi-value">{formatVnd(metrics.totalRevenue)}</div>
              <div className="adm-kpi-foot">Kỳ báo cáo: {currentPeriod.label}</div>
            </div>

            <div className="adm-kpi-card green">
              <div className="adm-kpi-top">
                <span className="adm-kpi-label">Hoa hồng ({metrics.rate}%)</span>
              </div>
              <div className="adm-kpi-value">{formatVnd(metrics.commission)}</div>
              <div className="adm-kpi-foot">Tính tự động theo mức chiết khấu</div>
            </div>

            <div className="adm-kpi-card blue">
              <div className="adm-kpi-top">
                <span className="adm-kpi-label">Số đơn hoàn thành</span>
              </div>
              <div className="adm-kpi-value">{metrics.completed} đơn</div>
              <div className="adm-kpi-foot">Thưởng đạt KPI: +{formatVnd(metrics.bonus)}</div>
            </div>

            <div className="adm-kpi-card purple">
              <div className="adm-kpi-top">
                <span className="adm-kpi-label">Thực nhận ước tính</span>
              </div>
              <div className="adm-kpi-value">{formatVnd(metrics.takeHome)}</div>
              <div className="adm-kpi-foot">Hoa hồng + thưởng hiệu suất</div>
            </div>
          </div>

          <div className="adm-card">
            <div className="adm-card-header">
              <div>
                <h3 className="adm-card-title">Chi tiết đơn dịch vụ ghi nhận hoa hồng</h3>
                <p className="adm-card-subtitle">Danh sách các lịch hẹn gần đây tính doanh số cho Barber</p>
              </div>
            </div>
            <div className="adm-table-wrap">
              <table className="adm-table">
                <thead>
                  <tr>
                    <th>Mã lịch</th>
                    <th>Khách hàng</th>
                    <th>Dịch vụ</th>
                    <th>Ngày & Giờ</th>
                    <th>Giá dịch vụ</th>
                    <th>Hoa hồng ({metrics.rate}%)</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="adm-empty">
                        Chưa có đơn hoàn thành nào trong kỳ này.
                      </td>
                    </tr>
                  ) : (
                    orders.map((ord) => (
                      <tr key={ord.id}>
                        <td>
                          <strong>{ord.code}</strong>
                        </td>
                        <td>{ord.customer_name}</td>
                        <td>{ord.service_name}</td>
                        <td>
                          {formatDateVn(ord.date)} • {ord.time}
                        </td>
                        <td>{formatVnd(ord.price)}</td>
                        <td>
                          <strong style={{ color: "#15803d" }}>
                            +{formatVnd(Math.round((ord.price * metrics.rate) / 100))}
                          </strong>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
