from scripts.verify_candidate_probes import (
    ABSTENTION_CONTROLS,
    LANGUAGE_CONTROLS,
    main,
)
from src.languages import language_evidence


def test_exported_probe_suite_passes():
    main()


def test_language_examples_abstain_or_supply_the_documented_signal():
    assert {language_evidence(text) for text in LANGUAGE_CONTROLS.values()} == {
        *LANGUAGE_CONTROLS
    }
    assert all(language_evidence(text) is None for text in ABSTENTION_CONTROLS)
