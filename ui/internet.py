"""The switch "Internet" of the open run, on its page (harness/internet_switch.py does it)."""

from __future__ import annotations

import time

from harness import internet_switch
from harness.power import VmPaths

from .life import WindowError


def _on_a_mac(run) -> internet_switch.State:
    """How the internet of a run on a Mac stands. As on Windows, "off" is said only when the filter
    that runs has answered with this very switching, or when none runs."""
    from harness.sandbox_world import filter_answer

    try:
        choice = internet_switch.wanted(run)
    except ValueError:
        return internet_switch.State("not confirmed", True, None, False, internet_switch._UNREADABLE)
    since = choice.changes[-1][0] if choice.changes else None
    runs, said = filter_answer(run)
    if runs is False:
        words = "" if choice.on else internet_switch._FROM_NEXT
        return internet_switch.State("on" if choice.on else "off", choice.on, since, False, words)
    if said == (choice.on, choice.id) or (choice.on and said is None and since is None):
        words = "" if choice.on else internet_switch._OFF
        return internet_switch.State("on" if choice.on else "off", choice.on, since, True, words)
    if since is not None and 0 <= time.time() - since < internet_switch.SETTLE_SECONDS:
        words = internet_switch._WAITS.format("on" if choice.on else "off")
        return internet_switch.State("switching", choice.on, since, True, words)
    words = internet_switch._unconfirmed(choice.on)
    return internet_switch.State("not confirmed", choice.on, since, True, words)


def _switch_on_a_mac(run, on: bool) -> internet_switch.State:
    from harness.sandbox_world import carry_switch

    internet_switch.remember(run, on)
    carry_switch(run)
    end = time.monotonic() + internet_switch.ANSWER_SECONDS
    while (found := _on_a_mac(run)).state == "switching" and time.monotonic() < end:
        time.sleep(0.1)
    return found


ROUTE = "/api/internet"
_NONE = {"has": False, "state": "on", "on": True, "since": None, "carried": False, "words": ""}


def _places(life):
    if life.mode.live and life.s.world == "sandbox":
        from harness.sandbox_paths import root

        return life.s.data_dir.parent, root(life.s.data_dir.parent)
    vm = VmPaths.for_life(life.s) if life.mode.live else None
    return life.s.data_dir.parent, vm and vm.root


def read(life) -> dict:
    run, machine = _places(life)
    if machine is None:
        return _NONE
    if life.s.world == "sandbox":
        return {"has": True, **_on_a_mac(run).as_dict()}
    return {"has": True, **internet_switch.state(run, machine).as_dict()}


def change(life, body: dict) -> dict:
    run, machine = _places(life)
    if machine is None:
        raise WindowError("This run has no computer of its own, so there is no internet to switch.")
    if body.keys() != {"on"} or type(body["on"]) is not bool:
        raise WindowError("The internet switch needs an explicit on or off choice.")
    if life.s.world == "sandbox":
        return {"has": True, **_switch_on_a_mac(run, body["on"]).as_dict()}
    try:
        found = internet_switch.switch(run, machine, body["on"])
    except internet_switch.SwitchError as error:
        raise WindowError(str(error)) from None
    return {"has": True, **found.as_dict()}
