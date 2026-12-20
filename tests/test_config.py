import pytest
from pydantic import ValidationError

from app.config import Settings


@pytest.mark.parametrize("token", ["", "   "])
def test_empty_token_is_rejected(token):
    with pytest.raises(ValidationError, match="BOT_TOKEN"):
        Settings(_env_file=None, bot_token=token)


def test_token_is_stripped_and_masked():
    settings = Settings(_env_file=None, bot_token=" 123:secret ")
    assert settings.bot_token.get_secret_value() == "123:secret"
    assert "secret" not in repr(settings)
