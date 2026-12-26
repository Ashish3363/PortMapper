from app.schemas import PortList
from app.services.control import history
from app.services.scanning.scanner import scan


def get_overview() -> PortList:
    """Everything the dashboard shows: the running ports and what was stopped."""
    overview = scan()
    overview.history = history.not_running(overview.ports)
    return overview
