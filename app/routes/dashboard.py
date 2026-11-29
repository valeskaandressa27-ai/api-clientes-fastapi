"""Dashboard com métricas isoladas por empresa."""
from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.dashboard import DashboardResumo
from app.security import exigir_usuario
from app.services.dashboard import DashboardService
router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])
@router.get("/resumo", response_model=DashboardResumo, summary="Obter métricas da empresa autenticada")
def obter_resumo(usuario: Annotated[dict, Depends(exigir_usuario)], db: Session = Depends(get_db)) -> DashboardResumo:
    return DashboardService(db, usuario["empresa_id"]).obter_resumo()
