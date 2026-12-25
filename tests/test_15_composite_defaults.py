"""Composite mode defaults: new sources are Premultiplied Alpha, saved sources keep their mode.

``spout-capture-saved`` holds three Spout2 Capture sources as earlier plugin versions and this one
save them: ``OLD_DEFAULT`` left at the old default (no mode saved), ``OLD_DEFAULT_MODE`` with Default
chosen, and ``NEW_DEFAULT`` saved by this version at the new default (no mode, settings version 2).
"""
from harness import paths

OPAQUE, DEFAULT, PREMULTIPLIED = 1, 3, 4


def _mode(client, name):
    return client.call("GetInputSettings", {"inputName": name})["inputSettings"].get("compositemode")


def test_new_source_defaults_to_premultiplied(scene, artifacts):
    defaults = scene.call("GetInputDefaultSettings", {"inputKind": paths.RECEIVER_KIND})["defaultInputSettings"]
    artifacts.value("defaults", defaults)
    assert defaults["compositemode"] == PREMULTIPLIED
    scene.create_receiver("RX_DEFAULTS")
    assert _mode(scene, "RX_DEFAULTS") is None, "a new source should follow the default, not store a mode"


def test_saved_sources_keep_their_mode(obs_manager, artifacts):
    client = obs_manager.get(paths.DEFAULT_PROFILE, fresh=True, collection=paths.SAVED_CAPTURE_COLLECTION)
    try:
        modes = {n: _mode(client, n) for n in ("OLD_DEFAULT", "OLD_DEFAULT_MODE", "NEW_DEFAULT")}
        artifacts.value("modes", modes)
        assert modes["OLD_DEFAULT"] == OPAQUE, "a source saved at the old default must stay Opaque"
        assert modes["OLD_DEFAULT_MODE"] == DEFAULT
        assert modes["NEW_DEFAULT"] in (None, PREMULTIPLIED)

        # Switching away saves the collection with this version and switching back loads that save.
        for name in (paths.SCENE_COLLECTION, paths.SAVED_CAPTURE_COLLECTION):
            client.call("SetCurrentSceneCollection", {"sceneCollectionName": name})
            assert client.wait(lambda: client.call("GetSceneCollectionList")["currentSceneCollectionName"] == name,
                               timeout=10.0), f"OBS did not switch to scene collection {name}"
        reloaded = {n: _mode(client, n) for n in modes}
        artifacts.value("modes after save and reload", reloaded)
        assert reloaded == modes
    finally:
        obs_manager.stop()
