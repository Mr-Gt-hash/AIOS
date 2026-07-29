from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Dict, Any
from app.core.security import get_current_user, create_access_token, RoleChecker, UserTokenData
from app.employees.factory import employee_factory
from app.employees.schemas import TaskInput, ExecutionResult

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


@router.post("/auth/login", response_model=LoginResponse, tags=["Authentication"])
async def login(login_data: LoginRequest):
    if login_data.username == "admin" and login_data.password in ["admin123", "password"]:
        token = create_access_token({"sub": "usr-admin-01", "username": "admin", "roles": ["admin", "ceo"]})
        return LoginResponse(
            access_token=token,
            user={"id": "usr-admin-01", "username": "admin", "roles": ["admin", "ceo"]},
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials. Default dev credentials: admin / admin123",
    )


@router.get("/health", tags=["System Health"])
async def health_check():
    return {
        "status": "healthy",
        "system": "AIOS Core Engine",
        "version": "1.0.0-phase3",
        "active_ai_employees": len(employee_factory.list_employees()),
    }


@router.get("/employees/roster", tags=["AI Employees"])
async def list_roster(user: UserTokenData = Depends(get_current_user)):
    """List metadata for all 12 registered AI Employees."""
    return {"roster": employee_factory.list_employees()}


@router.post("/employees/{employee_id}/execute", response_model=ExecutionResult, tags=["AI Employees"])
async def execute_employee_task(
    employee_id: str,
    task_input: TaskInput,
    user: UserTokenData = Depends(get_current_user),
):
    """
    Dynamically execute operational task delegated to any AI Employee (1 through 12).
    Accepts employee IDs (e.g. 'emp-01-ceo', 'emp-02-manager') or short aliases ('ceo', 'youtube', 'sales').
    """
    try:
        result = await employee_factory.execute_task(employee_id, task_input)
        return result
    except KeyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
