from parser import safe, save, unique

def test_unique():
    assert len(unique([[{"id": 1}], [{"id": 1}, {"id": 2}]])) == 2

def test_save_escapes_formulas(tmp_path):
    save([{"title": "=1+1"}], tmp_path / "j.csv")
    assert "'=1+1" in (tmp_path / "j.csv").read_text(encoding="utf-8")
    assert safe("Dev") == "Dev"
