import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import client from "../../api/client";

export default function ReviewPage() {
  const [ratingFilter, setRatingFilter] = useState("all");
  const [userRating, setUserRating] = useState(5);
  const [selectedAppointmentId, setSelectedAppointmentId] = useState("");
  const [commentText, setCommentText] = useState("");
  const [toastMessage, setToastMessage] = useState(null);
  const [reviewsList, setReviewsList] = useState([]);
  const [completedBookings, setCompletedBookings] = useState([]);
  const [reviewSummary, setReviewSummary] = useState({
    average_rating: 0,
    total_reviews: 0,
    breakdown: {},
  });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [loadError, setLoadError] = useState("");

  const loadReviewData = useCallback(async () => {
    setLoading(true);
    setLoadError("");
    try {
      const [reviewsRes, bookingsRes, myReviewsRes] = await Promise.all([
        client.get("/customer/reviews", { params: { limit: 100 } }),
        client.get("/customer/bookings", { params: { status: "completed", limit: 100 } }),
        client.get("/customer/reviews", { params: { mine_only: true, limit: 100 } }),
      ]);
      const items = reviewsRes?.data?.items || [];
      const reviewedIds = new Set(
        (myReviewsRes?.data?.items || []).map((review) => Number(review.appointment_id))
      );
      const eligibleBookings = (bookingsRes?.data?.items || []).filter(
        (booking) => booking.status === "completed" && !reviewedIds.has(Number(booking.id))
      );

      setReviewsList(items.map((review) => ({
        id: `rev-${review.id}`,
        author: review.customer_name || "Khách hàng",
        tier: review.customer_tier || "Khách hàng",
        tierBadge: review.customer_tier === "VIP" ? "gold" : review.customer_tier === "Thân Thiết" ? "blue" : "neutral",
        date: review.created_at ? review.created_at.slice(0, 10).split("-").reverse().join("/") : "Vừa xong",
        stars: review.rating,
        service: review.service_name || "Dịch vụ BarberHub",
        barber: review.barber_name || "BarberHub",
        comment: review.comment || "",
        verified: review.verified || false,
      })));
      setReviewSummary(reviewsRes?.data?.summary || {
        average_rating: 0,
        total_reviews: 0,
        breakdown: {},
      });
      setCompletedBookings(eligibleBookings);
      setSelectedAppointmentId((current) =>
        eligibleBookings.some((booking) => String(booking.id) === current)
          ? current
          : String(eligibleBookings[0]?.id || "")
      );
    } catch (err) {
      setLoadError(err?.message || "Không thể tải dữ liệu đánh giá.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReviewData();
  }, [loadReviewData]);

  const showToast = (msg) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3000);
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    if (!selectedAppointmentId) {
      showToast("Bạn cần có lịch đã hoàn thành và chưa được đánh giá.");
      return;
    }
    if (commentText.trim().length < 3) {
      showToast("Nội dung đánh giá cần có ít nhất 3 ký tự.");
      return;
    }

    setSubmitting(true);
    try {
      await client.post("/customer/reviews", {
        appointment_id: Number(selectedAppointmentId),
        rating: userRating,
        comment: commentText.trim(),
      });
      setCommentText("");
      showToast("Cảm ơn bạn đã gửi đánh giá trải nghiệm tại BarberHub!");
      await loadReviewData();
    } catch (err) {
      showToast(err?.message || "Không thể gửi đánh giá.");
    } finally {
      setSubmitting(false);
    }
  };

  const filteredReviews = reviewsList.filter((r) => {
    if (ratingFilter === "all") return true;
    return r.stars === parseInt(ratingFilter, 10);
  });

  return (
    <div className="cust-reviews-wrap">
      <style>{`
        .cust-reviews-wrap {
          max-width: 1240px;
          margin: 0 auto;
          padding: 32px 20px 64px;
          color: var(--text-primary);
          font-family: 'Plus Jakarta Sans', sans-serif;
          position: relative;
        }

        .cust-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-end;
          flex-wrap: wrap;
          gap: 16px;
          border-bottom: 1px solid var(--border-medium);
          padding-bottom: 24px;
          margin-bottom: 32px;
        }
        .cust-header-tag {
          font-size: 11px;
          font-weight: 800;
          text-transform: uppercase;
          letter-spacing: 0.1em;
          color: #dc2626;
          display: block;
          margin-bottom: 4px;
        }
        .cust-header-title {
          font-size: 32px;
          font-weight: 900;
          color: #1f2937;
          letter-spacing: -0.02em;
        }
        .cust-header-sub {
          font-size: 14px;
          color: #6b7280;
          margin-top: 4px;
        }

        /* Toast */
        .cust-toast {
          position: fixed;
          bottom: 28px;
          right: 28px;
          z-index: 999;
          background: #ffffff;
          border: 1px solid #10b981;
          color: #059669;
          padding: 12px 20px;
          border-radius: 14px;
          font-size: 13px;
          font-weight: 700;
          display: flex;
          align-items: center;
          gap: 8px;
          box-shadow: 0 10px 30px rgba(0, 0, 0, 0.12);
          animation: slideUp 0.3s ease;
        }
        @keyframes slideUp {
          from { transform: translateY(20px); opacity: 0; }
          to { transform: translateY(0); opacity: 1; }
        }

        /* Summary Header Box */
        .cust-summary-hero {
          background: #ffffff;
          border: 1px solid #e7e5e4;
          border-radius: 28px;
          padding: 36px;
          display: grid;
          grid-template-columns: 1fr;
          gap: 36px;
          margin-bottom: 48px;
          box-shadow: 0 4px 20px -4px rgba(15, 23, 42, 0.08);
        }
        @media (min-width: 768px) {
          .cust-summary-hero {
            grid-template-columns: 240px 1fr;
            align-items: center;
          }
        }
        .cust-score-box {
          text-align: center;
          border-right: none;
          padding-right: 0;
        }
        @media (min-width: 768px) {
          .cust-score-box {
            border-right: 1px solid #e7e5e4;
            padding-right: 36px;
          }
        }
        .cust-score-big {
          font-size: 56px;
          font-weight: 900;
          color: #1d4ed8;
          line-height: 1;
          margin-bottom: 8px;
        }
        .cust-score-stars {
          color: var(--color-gold);
          font-size: 18px;
          margin-bottom: 6px;
        }
        .cust-score-count {
          font-size: 12px;
          color: #6b7280;
        }

        /* Progress Bars */
        .cust-bars-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }
        .cust-bar-row {
          display: flex;
          align-items: center;
          gap: 12px;
          font-size: 12px;
        }
        .cust-bar-lbl {
          width: 50px;
          color: #6b7280;
          font-weight: 700;
        }
        .cust-bar-track {
          flex: 1;
          height: 8px;
          background: #f3ede0;
          border-radius: 9999px;
          overflow: hidden;
        }
        .cust-bar-fill {
          height: 100%;
          background: linear-gradient(90deg, #b91c1c, #ef4444);
          border-radius: 9999px;
        }
        .cust-bar-pct {
          width: 36px;
          text-align: right;
          color: #6b7280;
          font-weight: 700;
        }

        /* Two Column Main */
        .cust-two-col {
          display: grid;
          grid-template-columns: 1fr;
          gap: 36px;
        }
        @media (min-width: 992px) {
          .cust-two-col {
            grid-template-columns: 420px 1fr;
          }
        }

        /* Review Form Box */
        .cust-form-box {
          background: #ffffff;
          border: 1px solid #e7e5e4;
          border-radius: 24px;
          padding: 28px;
          height: fit-content;
          box-shadow: 0 4px 16px -4px rgba(15, 23, 42, 0.08);
        }
        .cust-form-title {
          font-size: 18px;
          font-weight: 800;
          color: #1f2937;
          margin-bottom: 4px;
        }
        .cust-form-sub {
          font-size: 12px;
          color: #6b7280;
          margin-bottom: 20px;
        }
        .cust-field {
          margin-bottom: 16px;
        }
        .cust-label {
          display: block;
          font-size: 11px;
          font-weight: 800;
          color: #6b7280;
          text-transform: uppercase;
          margin-bottom: 6px;
        }
        .cust-select, .cust-textarea {
          width: 100%;
          padding: 12px 14px;
          background: #ffffff;
          border: 1px solid #d6d3d1;
          border-radius: 12px;
          color: #1f2937;
          font-size: 13px;
          outline: none;
          box-sizing: border-box;
          font-family: inherit;
        }
        .cust-select:focus, .cust-textarea:focus {
          border-color: #dc2626;
        }
        .cust-textarea {
          resize: vertical;
          min-height: 100px;
        }
        .cust-star-picker {
          display: flex;
          gap: 8px;
          font-size: 24px;
          cursor: pointer;
        }
        .cust-star-opt {
          color: #d1d5db;
          transition: color 0.15s ease;
        }
        .cust-star-opt.active {
          color: #dc2626;
        }
        .cust-btn-primary {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          width: 100%;
          padding: 13px;
          background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
          color: var(--text-primary);
          font-weight: 800;
          font-size: 13px;
          border-radius: 12px;
          border: none;
          cursor: pointer;
          box-shadow: 0 4px 18px rgba(220, 38, 38, 0.3);
          transition: all 0.2s ease;
        }
        .cust-btn-primary:hover {
          background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
          transform: translateY(-2px);
        }

        /* Filter Pills */
        .cust-pills-row {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-bottom: 24px;
        }
        .cust-pill-btn {
          padding: 8px 16px;
          background: #ffffff;
          border: 1px solid #d6d3d1;
          border-radius: 9999px;
          color: #4b5563;
          font-size: 12px;
          font-weight: 700;
          cursor: pointer;
          transition: all 0.2s ease;
        }
        .cust-pill-btn:hover {
          color: #1d4ed8;
          background: #eff6ff;
          border-color: #dc2626;
        }
        .cust-pill-btn.active {
          background: #dc2626;
          border-color: #dc2626;
          color: var(--text-primary);
          font-weight: 800;
        }

        /* Review Cards List */
        .cust-reviews-list {
          display: flex;
          flex-direction: column;
          gap: 18px;
        }
        .cust-rev-card {
          background: #ffffff;
          border: 1px solid #e7e5e4;
          border-radius: 20px;
          padding: 24px;
          transition: all 0.25s ease;
          box-shadow: 0 4px 16px -4px rgba(15, 23, 42, 0.08);
        }
        .cust-rev-card:hover {
          border-color: rgba(220, 38, 38, 0.5);
          box-shadow: 0 10px 24px -4px rgba(15, 23, 42, 0.14);
        }
        .cust-rev-top {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 12px;
        }
        .cust-rev-author-box {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .cust-rev-author {
          font-size: 15px;
          font-weight: 800;
          color: #1f2937;
        }
        .cust-rev-tier-badge {
          font-size: 10px;
          font-weight: 800;
          padding: 2px 8px;
          border-radius: 9999px;
        }
        .cust-rev-tier-badge.gold {
          background: var(--color-bg);
          color: var(--color-gold);
          border: 1px solid var(--color-gold);
        }
        .cust-rev-tier-badge.blue {
          background: rgba(59, 130, 246, 0.15);
          color: #2563eb;
          border: 1px solid rgba(59, 130, 246, 0.4);
        }
        .cust-rev-tier-badge.neutral {
          background: #f3f4f6;
          color: #4b5563;
          border: 1px solid #e5e7eb;
        }
        .cust-rev-date {
          font-size: 11px;
          color: #6b7280;
        }
        .cust-rev-meta-sub {
          font-size: 12px;
          color: #1d4ed8;
          margin-bottom: 10px;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .cust-rev-comment {
          font-size: 13px;
          color: #4b5563;
          line-height: 1.65;
          margin-bottom: 12px;
        }
        .cust-rev-verified {
          font-size: 11px;
          color: #10b981;
          font-weight: 700;
          display: flex;
          align-items: center;
          gap: 4px;
        }
      `}</style>

      {toastMessage && (
        <div className="cust-toast">
          <span>✓</span>
          <span>{toastMessage}</span>
        </div>
      )}

      <div className="cust-header">
        <div>
          <span className="cust-header-tag">Cảm Nhận Thực Tế</span>
          <h1 className="cust-header-title">Đánh Giá & Trải Nghiệm Khách Hàng</h1>
          <p className="cust-header-sub">Lắng nghe ý kiến đóng góp chân thực từ những quý ông đã đồng hành cùng BarberHub.</p>
        </div>
        <Link to="/booking/service" className="cust-btn-primary" style={{ width: "auto" }}>
          <span>✂️</span>
          <span>Đặt Lịch Trải Nghiệm</span>
        </Link>
      </div>

      <div className="cust-summary-hero">
        <div className="cust-score-box">
          <div className="cust-score-big">{Number(reviewSummary.average_rating || 0).toFixed(1)}</div>
          <div className="cust-score-stars">
            {"★".repeat(Math.round(reviewSummary.average_rating || 0))}
            {"☆".repeat(5 - Math.round(reviewSummary.average_rating || 0))}
          </div>
          <div className="cust-score-count">{reviewSummary.total_reviews} đánh giá xác thực</div>
        </div>

        <div className="cust-bars-list">
          {[5, 4, 3, 2, 1].map((star) => {
            const count = reviewSummary.breakdown?.[String(star)] || 0;
            const percentage = reviewSummary.total_reviews
              ? Math.round((count / reviewSummary.total_reviews) * 100)
              : 0;
            return (
              <div className="cust-bar-row" key={star}>
                <span className="cust-bar-lbl">{star} sao</span>
                <div className="cust-bar-track">
                  <div className="cust-bar-fill" style={{ width: `${percentage}%` }}></div>
                </div>
                <span className="cust-bar-pct">{percentage}%</span>
              </div>
            );
          })}
        </div>
      </div>

      <div className="cust-two-col">
        <div className="cust-form-box">
          <h3 className="cust-form-title">Gửi Đánh Giá Của Bạn</h3>
          <p className="cust-form-sub">Chia sẻ cảm nhận sau khi hoàn thành dịch vụ tại salon.</p>
          {loadError && <p className="cust-form-sub" role="alert">{loadError}</p>}

          <form onSubmit={handleReviewSubmit}>
            <div className="cust-field">
              <label className="cust-label" htmlFor="review-appointment">Lịch đã hoàn thành</label>
              <select
                id="review-appointment"
                value={selectedAppointmentId}
                onChange={(e) => setSelectedAppointmentId(e.target.value)}
                className="cust-select"
                required
                disabled={loading || completedBookings.length === 0}
              >
                <option value="">
                  {loading ? "Đang tải lịch hoàn thành..." : "Chọn lịch chưa đánh giá"}
                </option>
                {completedBookings.map((booking) => (
                  <option value={booking.id} key={booking.id}>
                    {booking.service_name} - {booking.barber_name} ({booking.date} {booking.time})
                  </option>
                ))}
              </select>
            </div>
            {!loading && completedBookings.length === 0 && (
              <p className="cust-form-sub">
                Bạn chưa có lịch hoàn thành chưa được đánh giá.
              </p>
            )}

            <div className="cust-field">
              <label className="cust-label">Chấm điểm chất lượng</label>
              <div className="cust-star-picker">
                {[1, 2, 3, 4, 5].map((st) => (
                  <span
                    key={st}
                    onClick={() => setUserRating(st)}
                    className={`cust-star-opt ${st <= userRating ? "active" : ""}`}
                  >
                    ★
                  </span>
                ))}
              </div>
            </div>

            <div className="cust-field">
              <label className="cust-label">Cảm nhận chi tiết</label>
              <textarea
                placeholder="Độ êm ái khi cắt, độ bền của phom tóc, thái độ phục vụ..."
                value={commentText}
                onChange={(e) => setCommentText(e.target.value)}
                className="cust-textarea"
                minLength={3}
                required
              />
            </div>

            <button
              type="submit"
              className="cust-btn-primary"
              disabled={loading || submitting || completedBookings.length === 0}
            >
              <span>⭐</span>
              <span>{submitting ? "Đang gửi..." : "Gửi Đánh Giá Ngay"}</span>
            </button>
          </form>
        </div>

        <div>
          <div className="cust-pills-row">
            <button
              onClick={() => setRatingFilter("all")}
              className={`cust-pill-btn ${ratingFilter === "all" ? "active" : ""}`}
            >
              Tất Cả ({reviewSummary.total_reviews})
            </button>
            {[5, 4, 3, 2, 1].map((star) => (
              <button
                key={star}
                onClick={() => setRatingFilter(String(star))}
                className={`cust-pill-btn ${ratingFilter === String(star) ? "active" : ""}`}
              >
                {star} Sao ({reviewSummary.breakdown?.[String(star)] || 0})
              </button>
            ))}
          </div>

          <div className="cust-reviews-list">
            {loading ? <p className="cust-form-sub">Đang tải đánh giá...</p> : filteredReviews.length === 0 ? (
              <p className="cust-form-sub">
                {loadError || "Chưa có đánh giá nào phù hợp."}
              </p>
            ) : filteredReviews.map((r) => (
              <div key={r.id} className="cust-rev-card">
                <div className="cust-rev-top">
                  <div className="cust-rev-author-box">
                    <span className="cust-rev-author">{r.author}</span>
                    <span className={`cust-rev-tier-badge ${r.tierBadge}`}>{r.tier}</span>
                  </div>
                  <span className="cust-rev-date">{r.date}</span>
                </div>

                <div className="cust-rev-meta-sub">
                  <span>{"★".repeat(r.stars)}</span>
                  <span style={{ color: "#64748b" }}>•</span>
                  <span>{r.service}</span>
                  <span style={{ color: "#64748b" }}>•</span>
                  <span style={{ color: "var(--text-primary)" }}>{r.barber}</span>
                </div>

                <p className="cust-rev-comment">"{r.comment}"</p>

                {r.verified && (
                  <div className="cust-rev-verified">
                    <span>✓</span>
                    <span>Đã xác thực sử dụng dịch vụ tại salon</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
