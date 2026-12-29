"""scripts/set_password.py --remove (Step 4 group 2): an admin takes a sign-in away."""
import importlib.util
import json

from emole import config


def _script():
    path = config.PROJECT_ROOT / "scripts" / "set_password.py"
    spec = importlib.util.spec_from_file_location("set_password", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_remove_takes_a_sign_in_away_but_never_the_last_admin(tmp_path, monkeypatch, capsys):
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps({"amina": {"role": "admin", "password_hash": "x"},
                                      "tunde": {"role": "user", "password_hash": "y"}}))
    monkeypatch.setattr(config, "USERS_FILE", users_file)
    script = _script()
    users = json.loads(users_file.read_text())
    assert script.remove(users, "nobody") == 1
    assert script.remove(users, "amina") == 1                       # the only admin stays
    assert "only admin" in capsys.readouterr().out
    assert script.remove(users, "tunde") == 0
    assert set(json.loads(users_file.read_text())) == {"amina"}
