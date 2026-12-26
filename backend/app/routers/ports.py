from fastapi import APIRouter, Depends, HTTPException

from app.core.security import TOKEN, require_dashboard
from app.schemas import PortList, Session, StartResult, StopRequest, StopResult
from app.services.control import history
from app.services.control.overview import get_overview
from app.services.control.starter import StartError, start
from app.services.control.stopper import StopError, stop

router = APIRouter(prefix="/api", tags=["ports"])


@router.get("/ports")
def list_ports() -> PortList:
    return get_overview()


@router.get("/session")
def get_session() -> Session:
    return Session(token=TOKEN)


@router.post("/stop", dependencies=[Depends(require_dashboard)])
def stop_port(request: StopRequest) -> StopResult:
    try:
        return stop(request)
    except StopError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.post("/history/{record_id}/start", dependencies=[Depends(require_dashboard)])
def start_stopped(record_id: str) -> StartResult:
    try:
        return start(record_id)
    except StartError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.delete("/history/{record_id}", status_code=204, dependencies=[Depends(require_dashboard)])
def remove_stopped(record_id: str) -> None:
    history.remove(record_id)
