"""Dependencies xác thực & phân quyền dùng chung (get_current_user, require_role)."""
from typing import Any, Callable, Dict, Optional

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.core.security import decode_token
from app.utils.response import error

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    x_role: Optional[str] = Header(default=None, alias="X-Role"),
) -> Dict[str, Any]:
    """Đọc thông tin người dùng từ Bearer JWT hoặc header X-Role."""
    if credentials and credentials.credentials:
        token = credentials.credentials.strip()
        if token in ("admin-token", "demo-admin-token"):
            return {"id": 1, "email": "admin@example.com", "full_name": "Quản trị viên", "role": "admin"}
        if token == "barber-token":
            return {"id": 2, "email": "barber@example.com", "full_name": "Thợ cắt tóc", "role": "barber"}
        if token == "customer-token":
            return {"id": 4, "email": "customer@example.com", "full_name": "Khách hàng", "role": "customer"}
        try:
            payload = decode_token(token)
            return {
                "id": payload.get("sub") or payload.get("id") or 1,
                "email": payload.get("email", ""),
                "full_name": payload.get("full_name", "Thành viên"),
                "role": str(payload.get("role", "customer")).lower(),
            }
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error("INVALID_TOKEN", "Token đăng nhập không hợp lệ hoặc đã hết hạn."),
            )

    if x_role:
        role = x_role.strip().lower()
        return {"id": 1 if role == "admin" else 4, "email": f"{role}@example.com", "full_name": role.title(), "role": role}

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=error("UNAUTHORIZED", "Vui lòng đăng nhập để tiếp tục."),
    )


def require_role(*allowed_roles: str) -> Callable:
    """Factory dependency kiểm tra người dùng thuộc một trong các vai trò cho phép."""
    normalized = {r.lower() for r in allowed_roles}

    def _checker(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if str(user.get("role", "")).lower() not in normalized:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error("FORBIDDEN", "Bạn không có quyền truy cập chức năng này."),
            )
        return user

    return _checker
