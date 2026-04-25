import pytest

from pac_simulator.generator import list_templates, render, render_template


@pytest.mark.parametrize("category", ["pac", "noise"])
def test_all_templates_render(category):
    names = list_templates(category)
    assert names, f"no templates found for {category}"
    for name in names:
        d = render_template(category, name, seed=123)
        assert d.subject.strip(), f"{name}: empty subject"
        assert d.body.strip(), f"{name}: empty body"
        assert d.category == category
        assert d.template_name == name


@pytest.mark.parametrize("category", ["pac", "noise"])
def test_render_random(category):
    d = render(category, seed=7)
    assert d.subject and d.body
    assert d.category == category


def test_subjects_distinct_with_different_seeds():
    a = render_template("pac", "declaration_pac", seed=1)
    b = render_template("pac", "declaration_pac", seed=2)
    assert a.body != b.body  # different Faker output
