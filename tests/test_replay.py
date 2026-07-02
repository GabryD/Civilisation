import pytest

from civilisation.engine.save_load import ReplayStore, TickSnapshot


def test_replay_save_load(tmp_path):
    store = ReplayStore()
    store.add(TickSnapshot(1, 1.0, [(10.0, 20.0)], [100], 5.0, 6.0))
    store.add(TickSnapshot(2, 2.0, [(11.0, 21.0)], [105], 5.5, 6.5))
    path = tmp_path / "replay.bin"
    store.save(path)
    loaded = ReplayStore.load(path)
    assert len(loaded) == 2
    assert loaded.snapshots[0].civ_populations == [100]
