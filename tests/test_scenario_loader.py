from civilisation.config import PROJECT_ROOT
from civilisation.scenario.loader import load_scenario, scenario_to_dict, save_scenario


def test_scenario_loader_fields():
    path = PROJECT_ROOT / "scenarios" / "examples" / "ten_civs_comparison.json"
    config = load_scenario(path)
    assert len(config.civilizations) == 10
    assert config.video.overlay_style == "youtube"


def test_save_scenario(tmp_path):
    path = PROJECT_ROOT / "scenarios" / "examples" / "adam_and_eve.json"
    config = load_scenario(path)
    out = tmp_path / "saved.json"
    save_scenario(config, out)
    reloaded = load_scenario(out)
    assert reloaded.name == config.name
    assert reloaded.world.seed == config.world.seed


def test_scenario_to_dict_has_video():
    path = PROJECT_ROOT / "scenarios" / "examples" / "ww2_germany.json"
    config = load_scenario(path)
    d = scenario_to_dict(config)
    assert d["video"]["camera_mode"] == "auto"
