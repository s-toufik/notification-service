import pytest

from notification_service.domain.exception.target_not_allowed_exception import (
    TargetNotAllowedException,
)
from notification_service.domain.model.channel.email_channel import EmailChannel
from notification_service.domain.model.channel.slack_channel import SlackChannel
from tests.support.notifications import SLACK


def test_no_target_means_the_default_one() -> None:
    assert SLACK.target_for(None) == "#homelab"


def test_an_allowed_target_is_kept() -> None:
    assert SLACK.target_for("#alerts") == "#alerts"


def test_a_target_outside_the_allowed_list_is_refused() -> None:
    with pytest.raises(TargetNotAllowedException, match="may not post to #random"):
        SLACK.target_for("#random")


def test_a_target_slack_cannot_reach_is_refused() -> None:
    open_channel = SlackChannel(name="slack")

    assert open_channel.target_for("C0123456789") == "C0123456789"
    with pytest.raises(TargetNotAllowedException, match="cannot reach"):
        open_channel.target_for("you@example.com")


def test_a_channel_without_a_default_needs_a_target() -> None:
    with pytest.raises(TargetNotAllowedException, match="needs a target"):
        SlackChannel(name="slack").target_for(None)


def test_a_default_outside_the_allowed_list_is_a_configuration_error() -> None:
    with pytest.raises(ValueError, match="default target"):
        SlackChannel(name="slack", default_target="#a", allowed_targets=frozenset({"#b"}))


def test_an_email_channel_allows_listed_addresses_and_whole_domains() -> None:
    email = EmailChannel(
        name="email",
        default_target="you@example.com",
        allowed_targets=frozenset({"you@example.com", "@team.example.org"}),
    )

    assert email.target_for(None) == "you@example.com"
    assert email.target_for("Ops@Team.Example.org") == "Ops@Team.Example.org"
    with pytest.raises(TargetNotAllowedException, match="may not post to them@elsewhere.org"):
        email.target_for("them@elsewhere.org")
    with pytest.raises(TargetNotAllowedException, match="cannot reach"):
        email.target_for("#alerts")


def test_an_email_allowance_is_an_address_or_a_domain() -> None:
    with pytest.raises(ValueError, match="cannot be allowed"):
        EmailChannel(name="email", allowed_targets=frozenset({"example.com"}))
