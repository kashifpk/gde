from gde.settings import get_settings


def test_testing_mode():
    settings = get_settings()

    assert settings.environment == "testing"
    assert settings.db_name == "gde_test"