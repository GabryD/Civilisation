from __future__ import annotations

import pytest

from civilisation.agents.genealogy import GenealogyGraph


def test_genealogy_descendant_count():
    g = GenealogyGraph()
    g.register_founder(1)
    g.register_birth(2, [1], 1)
    g.register_birth(3, [2], 1)
    assert g.descendant_count(1) == 2
    assert g.generation(3) == 2


def test_genealogy_death():
    g = GenealogyGraph()
    g.register_founder(1)
    g.register_birth(2, [1], 1)
    g.register_death(2)
    assert g.living_descendants(1) == 0
    assert g.descendant_count(1) == 1
