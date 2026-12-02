import { useEffect, useState } from "react";
import { barberApi } from "../api/modules";

function mapBookableBarber(barber) {
  const rawStatus = String(barber.status || "").trim().toLowerCase();
  const status = ["available", "active", "sẵn sàng"].includes(rawStatus)
    ? "available"
    : ["busy", "đang phục vụ", "đang bận"].includes(rawStatus)
      ? "busy"
      : null;

  if (!status) return null;

  return {
    ...barber,
    id: barber.barber_id,
    status,
    specialty: Array.isArray(barber.specialties)
      ? barber.specialties.join(", ")
      : barber.specialties || "",
    experience_years: barber.experience || 0,
    completed_orders: barber.completed_cuts || 0,
  };
}

export default function useBookableBarbers() {
  const [barbers, setBarbers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    barberApi
      .list({ limit: 100 })
      .then((response) => {
        if (!active) return;
        const items = Array.isArray(response?.items) ? response.items : [];
        setBarbers(items.map(mapBookableBarber).filter(Boolean));
      })
      .catch((err) => {
        if (active) setError(err?.message || "Không thể tải danh sách Barber.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  return { barbers, loading, error };
}
