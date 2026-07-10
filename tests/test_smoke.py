def test_settings_defaults():
    from agent_runtime.config import settings

    assert settings.task_queue == "agent-runtime"
    assert settings.sandbox_timeout_s == 30
