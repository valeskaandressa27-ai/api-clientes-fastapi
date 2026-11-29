"""Métricas do dashboard limitadas à empresa autenticada."""
from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.cliente import Cliente
from app.schemas.dashboard import CadastrosPorMes, DashboardResumo
from app.schemas.cliente import ClienteResponse

MESES_HISTORICO = 6
LIMITE_CLIENTES_RECENTES = 5

class DashboardService:
    def __init__(self, db: Session, empresa_id: int) -> None:
        self.db = db
        self.empresa_id = empresa_id

    def obter_resumo(self) -> DashboardResumo:
        agora = datetime.now(timezone.utc)
        base = Cliente.empresa_id == self.empresa_id
        total = self.db.scalar(select(func.count(Cliente.id)).where(base)) or 0
        novos_7 = self.db.scalar(select(func.count(Cliente.id)).where(base, Cliente.created_at >= agora - timedelta(days=7))) or 0
        novos_30 = self.db.scalar(select(func.count(Cliente.id)).where(base, Cliente.created_at >= agora - timedelta(days=30))) or 0
        meses = self._calcular_cadastros_por_mes(agora)
        recentes = list(self.db.execute(select(Cliente).where(base).order_by(Cliente.created_at.desc()).limit(LIMITE_CLIENTES_RECENTES)).scalars())
        return DashboardResumo(total_clientes=total, novos_ultimos_7_dias=novos_7, novos_ultimos_30_dias=novos_30,
            cadastros_por_mes=meses, clientes_recentes=[ClienteResponse.model_validate(c) for c in recentes])

    def _calcular_cadastros_por_mes(self, agora: datetime) -> list[CadastrosPorMes]:
        meses=[]; cursor=agora.replace(day=1)
        for _ in range(MESES_HISTORICO):
            meses.append(cursor.strftime("%Y-%m"))
            ano=cursor.year-(1 if cursor.month==1 else 0); mes=12 if cursor.month==1 else cursor.month-1
            cursor=cursor.replace(year=ano, month=mes)
        meses.reverse()
        limite=agora.replace(day=1)-timedelta(days=30*(MESES_HISTORICO-1))
        datas=self.db.execute(select(Cliente.created_at).where(Cliente.empresa_id==self.empresa_id, Cliente.created_at>=limite)).scalars()
        contagem={mes:0 for mes in meses}
        for data in datas:
            chave=data.strftime("%Y-%m")
            if chave in contagem: contagem[chave]+=1
        return [CadastrosPorMes(mes=mes, quantidade=contagem[mes]) for mes in meses]
