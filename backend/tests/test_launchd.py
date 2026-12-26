from app.services.integrations.launchd import parse_service, restart_hint

OUTPUT = "PID\tStatus\tLabel\n1333\t0\tsh.brew.postgresql@17\n-\t0\tcom.example.idle\n50\t0\tcom.apple.x\n"


def test_finds_service_by_pid():
    assert parse_service(OUTPUT, 1333) == "sh.brew.postgresql@17"
    assert parse_service(OUTPUT, 133) is None


def test_macos_services_are_ignored():
    assert parse_service(OUTPUT, 50) is None


def test_restart_hint_for_homebrew():
    assert restart_hint("sh.brew.postgresql@17").endswith("brew services start postgresql@17")
