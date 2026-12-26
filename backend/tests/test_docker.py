from app.schemas import Group
from app.services.integrations.docker import parse_containers


def test_containers():
    output = (
        '{"ID":"abc","Names":"shop-db-1","Image":"postgres:17",'
        '"Ports":"0.0.0.0:5433->5432/tcp, [::]:5433->5432/tcp, 0.0.0.0:8000-8001->80-81/tcp, 9000/tcp",'
        '"Labels":"com.docker.compose.project=shop,other=x"}'
    )
    entries = parse_containers(output)
    assert sorted(entry.port for entry in entries) == [5433, 8000, 8001]
    assert {entry.name for entry in entries} == {"shop / shop-db-1"}
    assert {entry.group for entry in entries} == {Group.DOCKER}
