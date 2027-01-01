import pytest
import time_machine
from django.core.cache import cache
from django.test import override_settings

from api.users.mutations.request_reset_password import _create_reset_password_token
from users.login_throttle import MAX_ATTEMPTS, WINDOW_SECONDS
from users.tests.factories import UserFactory


pytestmark = pytest.mark.django_db


@pytest.fixture
def working_cache():
    with override_settings(
        CACHES={
            "default": {
                "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                "LOCATION": "login-throttle",
            }
        }
    ):
        cache.clear()
        yield
        cache.clear()


def _login(graphql_client, email, password):
    response = graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
                ... on LoginErrors {
                    errors {
                        email
                        password
                    }
                }
            }
        }""",
        variables={"input": {"email": email, "password": password}},
    )
    return response["data"]["login"]


def test_login(full_response_graphql_client):
    user = UserFactory(email="test@example.org", password="test")

    body, response = full_response_graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
                ... on LoginSuccess {
                    user {
                        id
                    }
                }
            }
        }""",
        variables={"input": {"email": user.email, "password": "test"}},
    )

    assert body["data"]["login"]["__typename"] == "LoginSuccess"
    assert body["data"]["login"]["user"]["id"] == str(user.id)
    assert "pythonitalia_sessionid" in response.cookies


@pytest.mark.parametrize(
    "attempt_email",
    (
        "test@example.org",
        "Test@example.org",
        "TEst@Example.org",
        "test@example.ORG",
    ),
)
def test_login_is_case_insensitive(full_response_graphql_client, attempt_email):
    user = UserFactory(email="test@example.org", password="test")

    body, response = full_response_graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
                ... on LoginSuccess {
                    user {
                        id
                    }
                }
            }
        }""",
        variables={"input": {"email": attempt_email, "password": "test"}},
    )

    assert body["data"]["login"]["__typename"] == "LoginSuccess"
    assert body["data"]["login"]["user"]["id"] == str(user.id)
    assert "pythonitalia_sessionid" in response.cookies


def test_logins_fails_with_wrong_password(graphql_client):
    user = UserFactory(email="test@example.org", password="test")

    response = graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
            }
        }""",
        variables={"input": {"email": user.email, "password": "incorrect"}},
    )

    assert response["data"]["login"]["__typename"] == "WrongEmailOrPassword"


def test_logins_fails_with_all_wrong(graphql_client):
    UserFactory(email="test@example.org", password="test")

    response = graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
            }
        }""",
        variables={"input": {"email": "random@exampl.org", "password": "incorrect"}},
    )

    assert response["data"]["login"]["__typename"] == "WrongEmailOrPassword"


def test_logins_fails_with_empty_email(graphql_client):
    UserFactory(email="test@example.org", password="test")

    response = graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
                ... on LoginErrors {
                    errors {
                        email
                        password
                    }
                }
            }
        }""",
        variables={"input": {"email": "", "password": "incorrect"}},
    )

    assert response["data"]["login"]["__typename"] == "LoginErrors"
    assert response["data"]["login"]["errors"]["email"] == ["Email is required"]
    assert response["data"]["login"]["errors"]["password"] == []


def test_logins_fails_with_invalid_email(graphql_client):
    UserFactory(email="test@example.org", password="test")

    response = graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
                ... on LoginErrors {
                    errors {
                        email
                        password
                    }
                }
            }
        }""",
        variables={"input": {"email": "not.an.email", "password": "incorrect"}},
    )

    assert response["data"]["login"]["__typename"] == "LoginErrors"
    assert response["data"]["login"]["errors"]["email"] == ["Email is not valid"]
    assert response["data"]["login"]["errors"]["password"] == []


def test_logins_fails_with_empty_password(graphql_client):
    UserFactory(email="test@example.org", password="test")

    response = graphql_client.query(
        """mutation($input: LoginInput!) {
            login(input: $input) {
                __typename
                ... on LoginErrors {
                    errors {
                        email
                        password
                    }
                }
            }
        }""",
        variables={"input": {"email": "test@test.it", "password": ""}},
    )

    assert response["data"]["login"]["__typename"] == "LoginErrors"
    assert response["data"]["login"]["errors"]["email"] == []
    assert response["data"]["login"]["errors"]["password"] == ["Password is required"]


@pytest.mark.parametrize("attempt_email", ("test@example.org", "unknown@example.org"))
def test_login_is_blocked_after_too_many_failures(
    graphql_client, working_cache, attempt_email
):
    UserFactory(email="test@example.org", password="test")
    UserFactory(email="other@example.org", password="test")

    with time_machine.travel("2027-01-01 10:00:00", tick=False) as traveller:
        for _ in range(MAX_ATTEMPTS):
            result = _login(graphql_client, attempt_email, "incorrect")
            assert result["__typename"] == "WrongEmailOrPassword"

        blocked = _login(graphql_client, attempt_email.upper(), "test")
        other_account = _login(graphql_client, "other@example.org", "test")

        traveller.shift(WINDOW_SECONDS + 1)
        after_window = _login(graphql_client, attempt_email, "incorrect")

    assert blocked["__typename"] == "LoginErrors"
    assert blocked["errors"] == {
        "email": ["Too many login attempts, please try again later"],
        "password": [],
    }
    assert other_account["__typename"] == "LoginSuccess"
    assert after_window["__typename"] == "WrongEmailOrPassword"


def test_successful_logins_do_not_use_up_attempts(graphql_client, working_cache):
    UserFactory(email="test@example.org", password="test")

    for _ in range(MAX_ATTEMPTS + 1):
        result = _login(graphql_client, "test@example.org", "test")
        assert result["__typename"] == "LoginSuccess"


def test_resetting_the_password_unblocks_login(graphql_client, working_cache):
    user = UserFactory(email="test@example.org", password="test")

    for _ in range(MAX_ATTEMPTS + 1):
        result = _login(graphql_client, user.email, "incorrect")
    assert result["__typename"] == "LoginErrors"

    graphql_client.query(
        """mutation($input: ResetPasswordInput!) {
            resetPassword(input: $input) {
                __typename
            }
        }""",
        variables={
            "input": {
                "token": _create_reset_password_token(user=user),
                "newPassword": "newpassword1",
            }
        },
    )

    result = _login(graphql_client, user.email, "newpassword1")
    assert result["__typename"] == "LoginSuccess"
