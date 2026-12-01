// Phụ trách: Thiều Tiến Dũng
import { createContext, useContext, useEffect, useState } from "react";

const AuthContext = createContext(null);

function sanitizeUser(raw) {
  if (!raw || typeof raw !== "object") return null;
  const { password: _removed, ...safeUser } = raw;
  return safeUser;
}

export function AuthProvider({ children }) {
  const [user, setUserState] = useState(() => {
    try {
      const savedUser = localStorage.getItem("auth_user");
      return savedUser ? sanitizeUser(JSON.parse(savedUser)) : null;
    } catch {
      return null;
    }
  });

  const setUser = (nextUser) => {
    setUserState((prev) => {
      const resolved = typeof nextUser === "function" ? nextUser(prev) : nextUser;
      return sanitizeUser(resolved);
    });
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("auth_user");
    setUserState(null);
  };

  useEffect(() => {
    if (user) {
      localStorage.setItem("auth_user", JSON.stringify(sanitizeUser(user)));
    } else {
      localStorage.removeItem("auth_user");
    }
  }, [user]);

  return (
    <AuthContext.Provider value={{ user, setUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
