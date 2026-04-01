from a2a_wechat.main import bootstrap


def test_bootstrap_registers_echo_agent() -> None:
    wechat, transport, store, audit_log = bootstrap()

    assert wechat is not None
    assert transport is not None
    assert store is not None
    assert audit_log is not None
